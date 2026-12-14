"""Run the native scheduler with synthetic observations and inert action services."""
from __future__ import annotations

from collections import Counter, deque
import random
from tempfile import TemporaryDirectory
from threading import Event, Lock
from typing import Any

from pydantic import Field

from .whitebox import inspect_graph
from .workflow import Graph, Input, compile_workflow, prepare
from mainapp.script_engine import DefaultNodeExecutor, EventEmitter, ScriptSession
from mainapp.script_engine.services import recognition
from mainapp.script_engine.services.base import ActionOutcome, RecognitionOutcome, RuntimeEnvironment
from mainapp.script_engine.values import ParameterPacket, PointValue, RectValue, TextValue
from mainapp.xm_control.trace import Trace


class Observation(Input):
    matched: bool | None = Field(None, description="图片、颜色或变化的最终判定。OCR 可只给 text。")
    text: str | None = Field(None, max_length=4096, description="模拟 OCR 返回的文字。")
    rect: list[int] | None = Field(None, min_length=4, max_length=4, description="图片命中框 [x,y,宽,高]。")
    point: list[int] | None = Field(None, min_length=2, max_length=2, description="图片命中点 [x,y]。")


Samples = dict[str, list[Observation]]


class SimulatedServices:
    """Every external service terminates here. No hardware, screen or OS fallback."""

    def __init__(self, samples: Samples):
        self.samples = samples
        self.calls = Counter()
        self.actions = deque(maxlen=200)
        self.action_count = 0
        self.lock = Lock()
        self.missing = set()

    def recognize(self, kind, params, env, token, packet=None, *, node_id=""):
        token.throw_if_cancelled()
        with self.lock:
            series = self.samples.get(node_id, [])
            index = self.calls[node_id]
            self.calls[node_id] += 1
            if not series:
                # Composite workers poll concurrently. Surface missing data in the
                # final report even when a condition or a negative branch is valid.
                self.missing.add(node_id)
                return RecognitionOutcome(False, ParameterPacket.empty(), {"simulated": True})
            sample = series[min(index, len(series) - 1)]
        fields, details = {}, {"simulated": True}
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


def simulate(name: str, graph: dict, samples: Samples, timeout_ms: int) -> dict:
    if not 100 <= timeout_ms <= 30000:
        raise ValueError("模拟时限应在 100 到 30000 毫秒之间。")
    plan = compile_workflow(graph, name, "")
    service = SimulatedServices(samples)
    emitter, trace, finished = EventEmitter(), Trace(), Event()
    emitter.subscribe(trace.observe)

    def terminal(event):
        if event.kind == "state" and event.state in ("COMPLETED", "STOPPED", "FAILED"):
            finished.set()

    emitter.subscribe(terminal)
    with TemporaryDirectory(prefix="xm-sim-") as scratch:
        env = RuntimeEnvironment(name, scratch, random=random.Random(158))
        session = ScriptSession(plan, DefaultNodeExecutor(service), env, emitter)
        session.start()
        timed_out = not session.wait(timeout_ms / 1000)
        if timed_out:
            session.stop()
        if not finished.wait(2):
            raise TimeoutError("模拟未能在时限内退出，请检查循环与条件依赖。")
        report = trace.report(name, session.session_id)
    report.update(mode="simulate", timed_out=timed_out, external_actions_executed=False,
                  observations=dict(service.calls), missing_samples=sorted(service.missing),
                  actions=list(service.actions), action_count=service.action_count)
    return report


def xm_simulate_workflow(name: str, graph: Graph, samples: Samples | None = None,
                         timeout_ms: int = 5000) -> dict[str, Any]:
    """在内存中用 XM 引擎试跑一张新图，不保存、不操作真实设备。延迟和循环用实际时间。

    samples 按节点编号设置，如 {"2":[{"text":"等待"},{"text":"就绪"}],"4#1":[{"matched":true}]}。
    同节点用完后重复最后一项。图片、颜色、变化传最终 matched，模拟结果不能证明实机识别成功。
    """
    data, warnings = prepare(name, graph)
    report = simulate(name, data, samples or {}, timeout_ms)
    passed = (report["state"] == "COMPLETED" and not report["timed_out"] and not report["missing_samples"]
              and not report["truncated"])
    return {"passed": passed, "warnings": warnings, "report": report, "whitebox": inspect_graph(data)}
