"""Editor-side guard for scoped visual tools. Polling keeps the Qt event loop responsive."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import partial
from threading import Event
from secrets import token_urlsafe
import time

from PySide6.QtCore import QTimer

from mainapp.script_engine.framehub import FrameHub
from mainapp.script_engine.services.shared import window_source
from . import frames, targets
from .demonstration import Demonstration
from .probe import Probe


def _capture(hub, item, size, dpi, rect, previous=None):
    if previous is not None:
        region = frames.box(rect, previous.rect)
        frame = previous
        info = {**frame.metadata(), "cache_hit": True}
    else:
        region = frames.box(rect, [0, 0, *size])
        source = window_source(item, expected_size=size, expected_dpi=dpi)
        snap, hit = hub.get(source)
        info = snap.info(hit)
        info["frame_number"] = info.pop("frame_id")
        frame = frames.Frame(snap.crop(region), region, snap.source, info=info)
    view=frame.image if region==frame.rect else frame.crop(region)
    result = {**frames.preview(view,region), **info, "frame_id": frame.frame_id,
              "frame_rect":list(frame.rect),
              "source": frame.source, "client_size": size, "dpi": dpi, "timestamp_ms": frame.timestamp_ms,
              "expires_in_s": max(0, int(frames.LIFETIME - (time.monotonic()-frame.created)))}
    return frame, result


class Vision:
    def __init__(self, controls):
        self.controls = controls
        self.root = controls.root
        self.targets = targets.Targets()
        self.frames = frames.FrameCache()
        self.hub = FrameHub()
        self.probe = Probe(self.root)
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="xm-vision")
        self.job = None
        self.demo = None
        self.timer = QTimer(controls)
        self.timer.timeout.connect(self.cleanup)
        self.timer.start(10000)

    def status(self):
        return {"available": self.controls.execution, "enabled": self.allowed,
                "bound": bool(self.targets.item), "busy": bool(self.job),
                "frame_sharing": True, "capture": self.hub.status(),
                "demo": self.demo.state if self.demo else None}

    @property
    def allowed(self):
        return (self.controls.execution and self.controls.enabled.isChecked()
                and self.controls.visual.isChecked())

    @property
    def recording(self):
        return self.demo and self.demo.state in ("requested", "recording")

    def cleanup(self):
        self.frames.trim()
        if self.job and time.monotonic() > self.job["deadline"]:
            self._cancel_job()
        if self.demo and time.monotonic() > self.demo.deadline + frames.LIFETIME:
            self._forget_demo()

    def _forget_demo(self):
        if self.demo:
            self.demo.stop(discard=True)
            self.demo.deleteLater()
            self.demo = None

    def _cancel_job(self):
        if self.job:
            self.job["cancel"].set()
            self.job["future"].cancel()
            self.job = None

    def reset(self):
        self.controls.recordings.revoke()
        self._forget_demo()
        self._cancel_job()
        self.targets = targets.Targets()
        self.hub.close()
        self.hub = FrameHub()
        self.frames = frames.FrameCache()
        self.probe = Probe(self.root)

    def close(self):
        self.timer.stop()
        self.reset()
        self.pool.shutdown(wait=False, cancel_futures=True)

    def authorize(self, target_id):
        if not self.allowed:
            raise ValueError("请在便携版状态栏 MCP 菜单勾选本次允许观察目标窗口。")
        if not self.targets.item or self.targets.target_id != target_id:
            raise ValueError("目标绑定失效，请重新枚举并绑定。")

    def dispatch(self, operation, target_id="", **args):
        if not self.allowed:
            raise ValueError("请在便携版状态栏 MCP 菜单勾选本次允许观察目标窗口。")
        self.cleanup()
        if operation == "windows":
            return self.targets.list_windows(**args)
        if operation == "templates":
            return frames.templates(self.root, **args)
        if operation == "bind":
            if self.recording:
                raise ValueError("请先结束当前示范。")
            if self.job:
                raise ValueError("请等待当前观察操作完成或释放原目标。")
            result = self.targets.bind(**args)
            self.controls.recordings.revoke()
            self._forget_demo()
            self.hub.close()
            self.hub = FrameHub()
            self.frames = frames.FrameCache()
            self.controls._refresh()
            return result
        self.authorize(target_id)
        if operation == "release":
            self.reset()
            self.controls._refresh()
            return {"released": True}
        if operation == "poll":
            return self.poll(**args)
        if operation == "cancel":
            if self.job and self.job["id"] == args["job_id"]:
                self._cancel_job()
            return {"cancelled": True}
        self.targets.check(target_id)
        if operation=="capture_settings":
            from mainapp.script_engine.capture_profile import normalize
            entry=self.controls.window.scene.workflow_settings.get("capture_default")
            if not entry:
                raise ValueError("当前工作流未设置默认窗口。")
            selected=normalize(entry)
            if any(selected[k]!=self.targets.item[k] for k in ("hwnd","pid","title","class_name")):
                raise ValueError("工作流默认窗口与当前授权目标不一致。")
            return {"capture_default":selected}
        if operation == "sample":
            return frames.sample(self.frames.get(args["frame_id"]), args["points"])
        if operation == "demo":
            return self.demonstrate(target_id, **args)
        if operation == "steps":
            if not self.demo or self.demo.demo_id != args["demo_id"] or self.demo.state != "finished":
                raise ValueError("请先完成本次示范。")
            return {"steps": self.demo.steps, "binding": self.targets.binding()}
        if self.job:
            raise ValueError("上一次截图或识别尚未完成，请稍后重试。")
        cancel = Event()
        task, save = self._prepare(operation, target_id, cancel=cancel, **args)
        key = token_urlsafe(16)
        self.job = {"id": key, "operation": operation, "future": self.pool.submit(task),
                    "save": save, "deadline": time.monotonic() + 60, "cancel": cancel}
        return {"job_id": key}

    def _prepare(self, operation, target_id, *, cancel, **args):
        if operation == "scene":
            from .scene_probe import test_once
            return partial(test_once,self.root,self.frames.get(args["frame_id"]),args["candidates"],cancel,self.probe), False
        if operation == "capture":
            previous = self.frames.get(args["frame_id"]) if args.get("frame_id") is not None else None
            item=self.targets.item
            if args.get("profile") is not None:
                from mainapp.script_engine.capture_profile import normalize,rectangle
                selected=normalize(args["profile"])
                conf=selected["xm_capture"]
                if (any(selected[k]!=item[k] for k in ("hwnd","pid","title","class_name")) or
                        self.targets.size!=conf["size"] or self.targets.dpi!=conf["dpi"]):
                    raise ValueError("工作流窗口或缩放与当前授权目标不一致，请重新绑定。")
                rectangle(args.get("rect"),conf["region"])
                item=selected
            return partial(_capture, self.hub, item, self.targets.size, self.targets.dpi,
                           args.get("rect"), previous), False
        if operation == "compare":
            return partial(frames.compare, self.frames.get(args["before_id"]), self.frames.get(args["after_id"]),
                           args.get("rect"), args["tolerance"]), False
        if operation == "crop":
            if type(args.get("apply")) is not bool:
                raise ValueError("请明确预览或保存模板。")
            return partial(frames.crop_template, self.frames.get(args["frame_id"]), args["rect"],
                           args["name"], args["threshold"]), args["apply"]
        if operation in ("test", "tune", "benchmark"):
            kind, params = args["card_type"], args["params"]
            bound=params.get("目标窗口")
            if (params.get("窗口来源")=="工作流" or params.get("范围来源")=="跟随捕获"
                    or (isinstance(bound,dict) and "xm_capture" in bound and params.get("绑定目标窗口"))):
                from mainapp.script_engine.capture_profile import resolve
                settings=getattr(self.controls.window.scene,"workflow_settings",{})
                if params.get("绑定目标窗口") and isinstance(bound,dict) and "xm_capture" in bound:
                    settings={"capture_default":params["目标窗口"]}
                params=resolve(kind,params,settings)
            if params.get("绑定目标窗口"):
                selected = params.get("目标窗口", {})
                if not isinstance(selected,dict) or selected.get("hwnd") != self.targets.item["hwnd"] or any(
                        selected.get(k) and selected[k] != self.targets.item[k] for k in ("pid", "class_name", "title")):
                    raise ValueError("卡片绑定的目标与截图窗口不一致。")
                profile=selected.get("xm_capture")
                if profile and (profile["size"]!=self.targets.size or profile["dpi"]!=self.targets.dpi):
                    raise ValueError("捕获尺寸或 DPI 已变化，请重新绑定。")
            if operation == "test":
                return partial(self.probe.test, self.frames.get(args["frame_id"]), kind, params), False
            samples = [self.frames.get(key) for key in args["frame_ids"]]
            if operation == "benchmark":
                return partial(self.probe.benchmark, samples, kind, params, args["warmup"], args["iterations"],
                               args.get("expected"), cancel), False
            return partial(self.probe.tune, samples, args["expected"], kind, params, args.get("candidates")), False
        raise ValueError("不支持的观察操作。")

    def poll(self, job_id):
        job = self.job
        if not job or job["id"] != job_id:
            raise ValueError("观察任务已过期或取消。")
        self.targets.check(self.targets.target_id)
        if not job["future"].done():
            return {"pending": True}
        self.job = None
        output = job["future"].result()
        if job["operation"] == "capture":
            frame, result = output
            if not result["cache_hit"]:
                self.frames.add(frame)
            return result
        if job["operation"] == "crop":
            result, raw = output
            return frames.save_template(self.root, result, raw) if job["save"] else result
        return output

    def demonstrate(self, target_id, action, demo_id="", seconds=30):
        if action == "request":
            if type(seconds) is not int or not 5 <= seconds <= 120:
                raise ValueError("示范时长应为 5 到 120 秒。")
            if self.demo and self.demo.state != "cancelled":
                raise ValueError("已有示范，请先查看或丢弃它。")
            self.controls.canvas.require_idle()
            self.targets.check(target_id)
            self._forget_demo()
            self.demo = Demonstration(self.controls.window, self.targets, seconds, self.controls.manager.active_scripts,
                                      service=self.controls.recordings)
            self.demo.show()
        elif not self.demo or self.demo.demo_id != demo_id:
            raise ValueError("无效的示范编号。")
        elif action == "finish" and self.demo.state == "recording":
            self.demo.stop()
        elif action == "discard":
            self._forget_demo()
            return {"state": "discarded"}
        elif action != "status":
            raise ValueError("请检查示范状态与操作。")
        return self.demo.status()
