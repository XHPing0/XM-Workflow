"""One stability state machine for live frames, pre-action baselines and virtual time."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

MODES = {"change_then_stable": "先变化后稳定", "stable": "仅等待稳定", "change": "等待变化",
         "visible": "目标连续出现", "gone_then_stable": "目标消失后稳定"}
RANGES = {"interval_ms": (10, 60000, 100), "timeout_ms": (1, 86400000, 5000),
          "pixel_threshold": (0, 254, 12), "confirm_frames": (1, 1000, 3), "hold_ms": (0, 3600000, 0)}
KEYS = {"mode","region","ignore","change_threshold","stable_threshold","target_node","识别模式",*RANGES}


def _box(rect, key):
    if (not isinstance(rect, (tuple,list)) or len(rect) != 4 or
            not all(type(v) is int and abs(v) <= 65535 for v in rect) or min(rect[2:]) <= 0):
        raise ValueError(f"{key} 必须是 [x,y,宽,高]，宽高为正整数")
    x, y, w, h = rect
    return x, y, x+w, y+h


def area(region, ignored):
    """Count the union, including overlapping masks, without allocating a pixel grid."""
    left, top, right, bottom = _box(region, "region")
    if (right-left)*(bottom-top) > 32000000:
        raise ValueError("region 不能超过 3200 万像素")
    masks = []
    if not isinstance(ignored, list) or len(ignored) > 32:
        raise ValueError("ignore 应为最多 32 个矩形")
    for i, r in enumerate(ignored):
        x,y,r,b = _box(r, f"ignore[{i}]")
        if x < left or y < top or r > right or b > bottom:
            raise ValueError(f"ignore[{i}] 应在 region 内")
        masks.append((x,y,r,b))
    remaining = (right-left)*(bottom-top)
    xs = sorted({v for m in masks for v in (m[0],m[2])})
    for a,b in zip(xs,xs[1:]):
        cursor = top
        for start,end in sorted((y,h) for x,y,w,h in masks if x <= a and w >= b):
            remaining -= (b-a)*max(0,end-max(cursor,start))
            cursor = max(cursor, end)
    if not remaining:
        raise ValueError("ignore 覆盖了全部有效区域")
    return remaining


def validate(params):
    if not isinstance(params, dict) and not hasattr(params, "get"):
        raise ValueError("等待画面稳定的设置应为对象")
    mode = params.get("mode", "change_then_stable")
    if not isinstance(mode, str) or mode not in MODES:
        raise ValueError("mode 无效")
    if params.get("识别模式", "前台模式") not in ("前台模式", "后台模式"):
        raise ValueError("识别模式无效")
    for key, (lo, hi, default) in RANGES.items():
        value = params.get(key, default)
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(f"{key} 应为 {lo} 到 {hi} 的整数")
    target = params.get("target_node")
    if target is not None and (type(target) is not int or target <= 0):
        raise ValueError("target_node 应为普通识别卡的正整数节点编号")
    if mode in ("visible", "gone_then_stable") and not target:
        raise ValueError("target_node 目标出现和消失模式需要指定同图的图片、颜色或 OCR 节点")
    changed, stable = params.get("change_threshold", .05), params.get("stable_threshold", .02)
    if (not all(type(v) in (float,int) and isfinite(v) for v in (changed,stable)) or
            not 0 < stable < changed <= 1):
        raise ValueError("change_threshold 必须大于 stable_threshold，比例范围 (0,1]")
    return area(params.get("region"), params.get("ignore", []))


def validate_node(kind, params, nodes):
    if kind == "稳定":
        opts = params
    elif kind in ("鼠标","键盘") and "post_wait" in params:
        opts = params["post_wait"]
        if not isinstance(opts, dict) or set(opts)-KEYS:
            raise ValueError("post_wait 只接受后置等待设置，窗口沿用动作卡")
    else:
        return
    validate(opts)
    if opts.get("target_node"):
        target = nodes.get(str(opts["target_node"]))
        if target is None or target.node_type not in ("颜色","图片","OCR") or target.params.get("使用传入参数"):
            raise ValueError("target_node 必须引用同图不依赖传入参数的颜色、图片或 OCR 卡")


def ratio(a, b, params):
    """Strict per-channel difference. The alpha byte never contributes."""
    import numpy as np
    from PySide6.QtGui import QImage
    def pixels(img):
        full = img.convertToFormat(QImage.Format_RGB32)
        return full, np.frombuffer(full.constBits(), np.uint8).reshape(full.height(),full.width(),4)
    left, x = pixels(a)
    right, y = pixels(b)
    if x.shape != y.shape:
        raise ValueError("画面尺寸已改变")
    cutoff = params.get("pixel_threshold",12)
    import cv2
    mask = cv2.absdiff(x, y)[:, :, :3].max(axis=2) > cutoff
    ox, oy = params["region"][:2]
    for rx, ry, w, h in params.get("ignore",[]):
        mask[ry-oy:ry-oy+h,rx-ox:rx-ox+w] = False
    return float(mask.sum()) / area(params["region"], params.get("ignore", []))


@dataclass
class Sample:
    frame_id: object
    t_ms: float
    stream_id: str | None = None
    valid: bool = True
    change_ratio: float | None = None
    target_visible: bool | None = None
    image: object = None
    paused: bool = False


class Stability:
    def __init__(self, params):
        validate(params)
        self.params = params
        self.mode = params.get("mode", "change_then_stable")
        self.need, self.hold = params.get("confirm_frames", 3), params.get("hold_ms", 0)
        self.change = params.get("change_threshold", .05)
        self.stable = params.get("stable_threshold", .02)
        self.timeout = params.get("timeout_ms",5000)
        self.first = self.last_t = self.stream = self.last_id = None
        self.rate = None
        self.status = "waiting"
        self.reset()

    def reset(self):
        self.baseline = self.previous = self.since = None
        self.count = 0
        self.changed = self.seen = False
        self.rate = None
        self.last_id = None

    def tick(self, s):
        if self.last_t is not None and s.t_ms < self.last_t:
            raise ValueError("稳定样本 t_ms 不能倒退")
        self.last_t = s.t_ms
        if s.t_ms >= self.timeout:
            return self.expire()
        if s.paused:
            self.reset()
            return "paused"
        if not s.valid:
            self.previous = self.since = None
            self.count = 0
            return "invalid"
        rebind = self.baseline is not None and self.stream != s.stream_id
        if rebind:
            self.reset()
        if self.last_id is not None and s.frame_id == self.last_id:
            return "duplicate"
        self.stream, self.last_id = s.stream_id, s.frame_id
        if self.first is None:
            self.first = s.frame_id
        target = s.target_visible
        if self.params.get("target_node") and type(target) is not bool:
            raise ValueError("带目标条件的样本需要 target_visible")
        if self.mode == "visible":
            if self.baseline is None:
                self.baseline = s
            return self.confirm(bool(target), s, s.t_ms)
        if self.baseline is None:
            self.baseline = self.previous = s
            self.seen = bool(target)
            return "rebound" if rebind else "baseline"
        previous, self.previous = self.previous, s
        if self.mode == "gone_then_stable":
            if target:
                self.seen, self.changed, self.count, self.since = True, False, 0, None
                return "visible"
            if not self.seen:
                return "not_seen"
            if not self.changed:
                self.changed = True
                return "changed"
        reference = self.baseline if self.mode in ("change", "change_then_stable") and not self.changed else previous
        if reference is None:
            return "reset"
        self.rate = s.change_ratio if s.image is None else ratio(reference.image, s.image, self.params)
        if self.rate is None or not 0 <= self.rate <= 1:
            raise ValueError("请提供 0 到 1 的 change_ratio")
        if not self.changed and self.mode in ("change", "change_then_stable"):
            if self.rate < self.change:
                return "no_change"
            self.changed = True
            if self.mode == "change_then_stable":
                return "changed"
        expected = not self.params.get("target_node") or target is (self.mode != "gone_then_stable")
        if self.mode == "change":
            if expected:
                self.status = "completed"
                return "passed"
            return "waiting_target"
        return self.confirm(self.rate < self.stable and expected, s, previous.t_ms)

    def confirm(self, ok, sample, start):
        if not ok:
            self.count = 0
            self.since = None
            return "reset"
        if self.since is None:
            self.since = start
        self.count += 1
        if self.count >= self.need and sample.t_ms-self.since >= self.hold:
            self.status = "completed"
            return "passed"
        return "confirming"

    def expire(self):
        self.status = "timeout"
        if self.mode != "stable" and self.mode != "visible" and not self.changed:
            return "no_target_change"
        return "target_timeout" if self.mode == "visible" else "unstable"

    def report(self, reason, elapsed):
        return dict(status=self.status, reason=reason, elapsed_ms=round(elapsed,3),
                    change_ratio=self.rate, confirmed=self.count, first_frame_id=self.first,
                    frame_id=self.last_id, stream_id=self.stream, mode=self.mode, changed=self.changed,
                    result=("verified" if self.params.get("target_node") else "completed")
                    if self.status == "completed" else self.status)


def virtual(samples, params, token, emit, *, before=None):
    """Virtual time is local to one activation. Exhaustion advances directly to the deadline."""
    state = Stability(params)
    first = None
    valid = False
    for i, sample in enumerate(samples):
        token.throw_if_cancelled()
        if first is None:
            first = sample.t_ms
        sample.t_ms -= first
        if before and not i and state.mode in ("change", "change_then_stable", "gone_then_stable"):
            if not sample.valid:
                state.status = "unavailable"
                return state.report("baseline_unavailable", 0)
            reason = state.tick(sample)
            emit(reason, state.report(reason, 0))
            before()
            before = None
            valid = True
            continue
        if before:
            before()
            before = None
        reason = state.tick(sample)
        valid = sample.valid
        report = state.report(reason, min(sample.t_ms, state.timeout))
        emit(reason, report)
        if state.status != "waiting":
            return report
    if not valid:
        state.status = "unavailable"
        return state.report("unavailable", state.last_t or 0)
    reason = state.expire()
    return state.report(reason, state.timeout)
