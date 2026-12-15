"""Run the native scheduler with synthetic observations and inert action services."""
from __future__ import annotations

from collections import Counter, deque
import random
from tempfile import TemporaryDirectory
from threading import Event, Lock
from typing import Any, Literal

from pydantic import Field

from .whitebox import inspect_graph
from .workflow import Graph, Input, compile_workflow, prepare
from mainapp.script_engine import DefaultNodeExecutor, EventEmitter, ScriptSession
from mainapp.script_engine import detection
from mainapp.script_engine.services import recognition
from mainapp.script_engine.services.base import ActionOutcome, RecognitionOutcome, RuntimeEnvironment
from mainapp.script_engine.values import ParameterPacket, PointValue, RectValue, TextValue
from mainapp.xm_control.trace import Trace


class SceneObservation(Input):
    matched: bool | None
    box: list[int] | None = Field(None,min_length=4,max_length=4)
    point: list[int] | None = Field(None,min_length=2,max_length=2)
    score: float | None = None


class Observation(Input):
    scenes: dict[str,bool | SceneObservation | None] | None = Field(None,description="按分支 ID 提供同帧场景结果，null 表示无法判定。")
    matched: bool | None = Field(None, description="图片、颜色或变化的最终判定。OCR 可只给 text。")
    text: str | None = Field(None, max_length=4096, description="模拟 OCR 返回的文字。")
    rect: list[int] | None = Field(None, min_length=4, max_length=4, description="图片命中框 [x,y,宽,高]。")
    point: list[int] | None = Field(None, min_length=2, max_length=2, description="命中点或方向侦测的目标中心 [x,y]。")
    frame_id: int | str | None = Field(None, description="源帧号，同一帧不重复计数。")
    t_ms: int | None = Field(None, ge=0, description="从样本起点开始的毫秒。")
    valid: bool = Field(True, description="无效帧不会触发反向命中。")
    change_ratio: float | None = Field(None, ge=0, le=1, description="变化像素占比，比较基线或上一有效帧。")
    target_visible: bool | None = Field(None, description="同帧目标条件是否成立。")
    paused: bool = Field(False, description="暂停样本会清除本次稳定计数。")
    stream_id: str | None = Field(None, max_length=128, description="重绑或缩放时换用新流编号。")
    visible: bool | None = Field(None, description="方向目标丢失请传 false。")


Samples = dict[str, list[Observation]]


class VerifiedFrame(Input):
    frame_id: int = Field(ge=0)
    stream_id: str | None = None
    t_ms: int = Field(ge=0)
    scenes: dict[str,bool | None]


class TriggerEvent(VerifiedFrame):
    before_node: str = Field(min_length=1,max_length=600,description="完整路径，如 2 或 2/3。")
    visit: int = Field(default=1,ge=1)
    paused: bool = False
    age_ms: int = Field(default=0,ge=0)
    verify: VerifiedFrame | None = None


class WatchdogEvent(Input):
    before_node: str = Field(min_length=1,max_length=640)
    visit: int = Field(default=1,ge=1)
    t_ms: int = Field(ge=0)
    paused: bool | None = None
    scene_id: str | None = Field(None,max_length=64)
    frame_id: int | None = Field(None,ge=0)
    stream_id: str | None = Field(None,max_length=128)
    window_invalid: bool = False
    capture_ok: bool | None = None
    required_hit: bool | None = None
    latency_ms: float | None = Field(None,ge=0)
    ack_missing: bool = False
    scenes: dict[str,bool | None] = Field(default_factory=dict)
    age_ms: int = Field(default=0,ge=0)
    verify: VerifiedFrame | None = None


class SimulatedServices:
    """Every external service terminates here. No hardware, screen or OS fallback."""

    simulation_only = True

    def __init__(self,samples: Samples,stubs=None,trigger_events=None,watchdog_events=None):
        self.virtual_time = bool(watchdog_events)
        self.watch = {}
        self.watch_visits = Counter()
        for obj in watchdog_events or ():
            row = obj.model_dump(exclude_none=True)
            key = row.pop("before_node"),row.pop("visit")
            self.watch.setdefault(key,[]).append(row)
        self.triggers = {}
        self.visits = Counter()
        for obj in trigger_events or ():
            item = obj.model_dump(exclude_none=True)
            path = item.pop("before_node")
            visit = item.pop("visit",1)
            group = self.triggers.setdefault((path,visit),[])
            if group and item["t_ms"]<group[-1]["t_ms"]:
                raise ValueError("trigger_events 须按时间排序")
            group.append(item)
        self.stubs = stubs or {}
        self.stub_indices = Counter()
        self.stubbed = []
        self.samples = samples
        self.calls = Counter()
        self.actions = deque(maxlen=200)
        self.action_count = 0
        self.lock = Lock()
        self.missing = set()
        self.evidence = deque(maxlen=200)
        self.combinations = deque(maxlen=200)
        self.stability_results = deque(maxlen=200)
        self.scene_results = deque(maxlen=200)
        self.scene_now,self.scene_until = {},{}

    def watch_at(self,path):
        with self.lock:
            self.watch_visits[path] += 1
            return tuple(self.watch.pop((path,self.watch_visits[path]),()))

    def events_at(self,path):
        with self.lock:
            self.visits[path] += 1
            return tuple(self.triggers.pop((path,self.visits[path]),()))

    def stub_call(self,path):
        if path not in self.stubs:
            return None
        with self.lock:
            index = self.stub_indices[path]
            self.stub_indices[path] += 1
            if index>=len(self.stubs[path]):
                self.missing.add(path)
                return {"status":"failed","reason":"stub_exhausted"}
            reply = self.stubs[path][index]
            self.stubbed.append(dict(node_id=path,index=index,status=reply.status))
            return reply.model_dump()

    @staticmethod
    def qualify(node_id):
        from mainapp.script_engine import telemetry
        scope = telemetry.active.get()
        return getattr(getattr(scope,"session",None),"path","")+str(node_id)

    def scene_samples(self,node_id,interval):
        node_id = self.qualify(node_id)
        series = self.samples.get(node_id,[])
        start = self.calls[node_id]
        if start >= len(series):
            self.missing.add(node_id)
        for idx in range(start,len(series)):
            sample = series[idx]
            if sample.scenes is None and sample.valid and not sample.paused:
                self.missing.add(node_id)
            self.calls[node_id] += 1
            stamp = sample.t_ms if sample.t_ms is not None else idx*interval
            self.scene_now[node_id] = stamp
            yield {"frame":sample.frame_id if sample.frame_id is not None else idx+1,
                   "time":stamp,"valid":sample.valid,"paused":sample.paused,"stream":sample.stream_id or "virtual",
                   "scenes":{key:val.model_dump(exclude_none=True) if isinstance(val,SceneObservation) else val
                             for key,val in (sample.scenes or {}).items()}}

    def stability_samples(self, node_id, params):
        from mainapp.script_engine.stability import Sample
        node_id = self.qualify(node_id)
        series = self.samples.get(node_id, [])
        start = self.calls[node_id]
        if start >= len(series):
            self.missing.add(node_id)
        for index in range(start, len(series)):
            item = series[index]
            self.calls[node_id] += 1
            yield Sample(item.frame_id if item.frame_id is not None else index+1,
                         item.t_ms if item.t_ms is not None else index*params.get("interval_ms",100),
                         item.stream_id, item.valid, item.change_ratio, item.target_visible, paused=item.paused)

    def combo_frame(self, node_id, kinds, number, interval):
        node_id = self.qualify(node_id)
        with self.lock:
            samples = []
            more = False
            for i in range(len(kinds)):
                key = f"{node_id}#{i+1}"
                series = self.samples.get(key, [])
                index = self.calls[key] - 1
                if 0 <= index < len(series):
                    samples.append(series[index])
                    more |= index + 1 < len(series)
            times = {s.t_ms for s in samples if s.t_ms is not None}
            frames = {s.frame_id for s in samples if s.frame_id is not None}
            if len(times) > 1 or len(frames) > 1:
                raise ValueError(f"节点 {node_id} 同轮样本的时间和帧号应一致")
            return next(iter(frames), number), next(iter(times), (number - 1) * interval), more

    def _direction(self, params, node_id, series, index, token):
        state = detection.detector()
        track = state.direction
        first_time = series[min(index, len(series) - 1)].t_ms or 0
        grouped = detection.as_member() is not None
        if grouped:
            first_time = series[0].t_ms or 0
        matched = False
        for i in range(index, len(series)):
            token.throw_if_cancelled()
            sample = series[i]
            if sample.valid and not sample.point and sample.visible is not False:
                self.missing.add(node_id)
                return RecognitionOutcome(False, ParameterPacket.empty(), {"simulated": True, "status": "unavailable"})
            elapsed = ((sample.t_ms - first_time) if sample.t_ms is not None else
                       (i-index) * params.get("轮询间隔ms", 200))
            if elapsed < 0:
                raise ValueError(f"节点 {node_id} 样本时间倒退")
            if params.get("超时模式") == "限时" and elapsed >= params["超时秒数"] * 1000:
                break
            if i > index:
                self.calls[node_id] += 1
            if not sample.valid and grouped:
                state.direction = detection.Direction()
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {"simulated": True, "status": "unavailable"})
            if getattr(state, "stream", sample.stream_id) != sample.stream_id:
                state.direction = track = detection.Direction()
            state.stream = sample.stream_id
            point = sample.point if sample.valid and sample.visible is not False else None
            matched = track.step(point, params.get("判定方向", "向右"), params.get("最小位移px", 4),
                                 params.get("确认帧数", 3), sample.frame_id if sample.frame_id is not None else i+1)
            if grouped:
                state.pending = not matched and i + 1 < len(series)
                break
            if matched:
                break
        else:
            if index >= len(series):
                self.missing.add(node_id)
                return RecognitionOutcome(False, ParameterPacket.empty(), {"simulated": True, "status": "unavailable"})
        packet, info = track.result(params, matched, "screen", elapsed_ms=elapsed)
        info["simulated"] = True
        info["stream_id"] = series[min(index, len(series)-1)].stream_id
        self.evidence.append({"node_id": node_id, **info})
        return RecognitionOutcome(matched, packet, info)

    def recognize(self, kind, params, env, token, packet=None, *, node_id=""):
        node_id = self.qualify(node_id)
        token.throw_if_cancelled()
        with self.lock:
            series = self.samples.get(node_id, [])
            index = self.calls[node_id]
            self.calls[node_id] += 1
            if not series:
                # Composite workers poll concurrently. Surface missing data in the
                # final report even when a condition or a negative branch is valid.
                self.missing.add(node_id)
                return RecognitionOutcome(False, ParameterPacket.empty(), {"simulated": True, "status": "unavailable"})
            sample = series[min(index, len(series) - 1)]
            if kind == "变化" and params.get("侦测模式") == "方向侦测" and (
                    params.get("输出中心坐标") or sample.point or sample.matched is None):
                return self._direction(params, node_id, series, index, token)
        if not sample.valid:
            if detection.as_member() is not None:
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {"simulated": True, "status": "unavailable", "stream_id": sample.stream_id})
            raise ValueError(f"节点 {node_id} 识别帧不可用")
        fields, details = {}, {"simulated": True, "stream_id": sample.stream_id, "frame_id": sample.frame_id}
        matched = sample.matched
        area = None
        if kind in ("OCR", "图片"):
            if params.get("使用传入参数") and packet:
                area = next((v for v in packet.fields.values() if isinstance(v, RectValue)), None)
            elif params.get("识别范围"):
                area = RectValue("screen", *recognition.parse_text_rect(params["识别范围"]))
            if area and params.get("参数传出") and (params.get("传输识别范围") or params.get("传出识别范围")):
                fields["recognition_rect"] = area
        center = None
        if kind == "OCR":
            if sample.text is None and matched is None:
                raise ValueError(f"节点 {node_id} 请提供 text 或 matched。")
            if matched is None:
                raw = recognition._x3a21(params.get("操作模式", "判断结果"), params.get("判断模式", "等于"),
                                         sample.text, params)["matched"]
                matched = bool(raw) != bool(params.get("反向判断"))
            if area:
                center = PointValue(area.space, area.x + area.width // 2, area.y + area.height // 2)
            if params.get("参数传出"):
                if params.get("传输范围中心") and center:
                    fields["range_center"] = center
                if params.get("传输结果文本"):
                    if sample.text is None:
                        raise ValueError(f"节点 {node_id} 传输文字需要提供 text。")
                    fields["text"] = TextValue(sample.text)
        elif kind == "图片" and matched:
            if params.get("传出结果图片范围") and not sample.rect:
                raise ValueError(f"节点 {node_id} 传出图片范围需要命中框 rect。")
            if sample.rect:
                x, y, width, height = sample.rect
                if width <= 0 or height <= 0:
                    raise ValueError("模拟图片命中框宽高必须为正。")
                center = PointValue("screen", x + width // 2, y + height // 2)
                if params.get("参数传出") and params.get("传出结果图片范围"):
                    fields["matched_image_rect"] = RectValue("screen", *sample.rect)
            if sample.point:
                center = PointValue("screen", *sample.point)
            if params.get("传出结果图片中心位置") or params.get("正则点击"):
                if center is None:
                    raise ValueError(f"节点 {node_id} 需要模拟命中点 point 或命中框 rect。")
                if params.get("参数传出") and params.get("传出结果图片中心位置"):
                    fields["matched_image_center"] = center
        if matched is None:
            raise ValueError(f"节点 {node_id} 缺少模拟判定 matched。")
        if center:
            details["matched_result_center"] = center
        return RecognitionOutcome(matched, ParameterPacket(fields=fields), details)

    def _record(self, kind, token):
        token.throw_if_cancelled()
        with self.lock:
            self.action_count += 1
            self.actions.append(kind)
        return ActionOutcome(None, {"simulated": True, "action_kind": kind})

    def execute_action(self, kind, params, env, token, packet=None):
        return self._record(kind, token)

    def execute_system(self, params, env, token):
        return self._record("系统", token)

    def play_recording(self, params, env, token):
        return self._record("录制", token)

    def release_session_inputs(self, session_id):
        pass


class CallStub(Input):
    status: Literal["completed","timeout","failed"]
    outputs: dict[str,Any] = Field(default_factory=dict)
    result: str = ""


def simulate(name: str, graph: dict, samples: Samples, timeout_ms: int, *, inputs=None, stubs=None,trigger_events=None,watchdog_events=None) -> dict:
    if not 100 <= timeout_ms <= 30000:
        raise ValueError("模拟时限应在 100 到 30000 毫秒之间。")
    from .workflow import project_needed, library
    plan = compile_workflow(graph, name, str(library()/name) if project_needed(graph) else "")
    if trigger_events and len(trigger_events)>5000:
        raise ValueError("触发器模拟最多 5000 帧")
    if watchdog_events and len(watchdog_events)>5000:
        raise ValueError("监护模拟最多 5000 个事件")
    service = SimulatedServices(samples,stubs,trigger_events,watchdog_events)
    emitter, trace, finished = EventEmitter(), Trace(), Event()
    emitter.subscribe(trace.observe)

    def terminal(event):
        if event.kind == "state" and event.state in ("COMPLETED", "STOPPED", "FAILED"):
            finished.set()

    emitter.subscribe(terminal)
    with TemporaryDirectory(prefix="xm-sim-") as scratch:
        env = RuntimeEnvironment(name, scratch, random=random.Random(158))
        session = ScriptSession(plan, DefaultNodeExecutor(service), env, emitter,inputs=inputs)
        session.start()
        timed_out = not session.wait(timeout_ms / 1000)
        if timed_out:
            session.stop()
        if not finished.wait(2):
            raise TimeoutError("模拟未能在时限内退出，请检查循环与条件依赖。")
        report = trace.report(name, session.session_id)
    report.update(session.group.summary())
    if session.control:
        report.update(triggers=session.control.listing())
    report["unused_events"] = sum(len(x) for group in (service.triggers,service.watch) for x in group.values())
    report.update(mode="simulate",timed_out=timed_out or session.group.timed_out,external_actions_executed=False,
                  stubbed_calls=service.stubbed,
                  observations=dict(service.calls), missing_samples=sorted(service.missing),
                  actions=list(service.actions), action_count=service.action_count,
                  evidence=list(service.evidence), combinations=list(service.combinations),
                  stability=list(service.stability_results),scenes=list(service.scene_results))
    return report


def xm_simulate_workflow(name: str, graph: Graph, samples: Samples | None = None,
                         timeout_ms: int = 5000,inputs: dict[str,Any] | None = None,
                         call_stubs: dict[str,list[CallStub]] | None = None,
                         trigger_events: list[TriggerEvent] | None = None,
                         watchdog_events: list[WatchdogEvent] | None = None) -> dict[str, Any]:
    """在内存中用 XM 引擎试跑一张新图，不保存、不操作真实设备。延迟和循环用实际时间。

    samples 按节点编号设置，如 {"2":[{"text":"等待"},{"text":"就绪"}],"4#1":[{"matched":true}]}。
    布尔样本用完后重复末项。方向侦测输出坐标需连续传 point，可附 frame_id、t_ms，消失传 visible=false。
    组合成员每轮同步取样，支持 valid、stream_id 和虚拟时间。combinations 列出成员结果、确认进度与出口。
    稳定及后置等待按节点提供 frame_id、t_ms、change_ratio、target_visible，首帧为基线。查看 report.stability。
    多场景请给同帧结果，例如 {"2":[{"t_ms":0,"scenes":{"b_net":true,"b_reward":true}}]}。看 report.scenes。
    inputs 提供入口输入。子图样本按 2/3 等完整路径指定。call_stubs 如 {"2":[{"status":"completed","outputs":{"count":3}}]}。
    trigger_events 在指定节点执行前按虚拟时间注入同帧场景，verify 提供处理完成后的新帧。场景键用 scene_id。
    watchdog_events 可指定 before_node、t_ms、window_invalid、paused、required_hit、ack_missing 或验证帧。
    图片、颜色、变化仍可传最终 matched，模拟结果不能证明实机识别成功。
    """
    data, warnings = prepare(name, graph)
    report = simulate(name,data,samples or {},timeout_ms,inputs=inputs,stubs=call_stubs,
                      trigger_events=trigger_events,watchdog_events=watchdog_events)
    passed = (report["state"] == "COMPLETED" and not report["timed_out"] and not report["missing_samples"]
              and not report["truncated"] and not report.get("unused_events"))
    return {"passed": passed, "warnings": warnings, "report": report, "whitebox": inspect_graph(data)}
