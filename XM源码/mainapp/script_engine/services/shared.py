"""Map a live card's coordinates onto a session snapshot. Never fall back from a window to the desktop."""
from __future__ import annotations

import os
from dataclasses import replace

from .. import telemetry
from ..framehub import Source, Round, Unavailable


def enabled():
    scope = telemetry.active.get()
    return (scope is not None and hasattr(scope.session, "framehub") and
            os.environ.get("XM_FRAME_SHARING", "1") != "0")


def window_source(item, mode="后台模式", *, capture=None, expected_size=None, expected_dpi=None):
    from mainapp.xm_control import targets
    item = dict(item)
    current = targets._same_window(item)
    rect = tuple(current["client_rect"])
    dpi = current["dpi"]
    if ((expected_size is not None and list(rect[2:]) != list(expected_size)) or
            (expected_dpi is not None and dpi != expected_dpi)):
        raise Unavailable("窗口大小或 DPI 已变化，请重新绑定。")

    def check():
        try:
            now = targets._same_window(item)
        except ValueError as exc:
            raise Unavailable(str(exc)) from exc
        if tuple(now["client_rect"]) != rect or now["dpi"] != dpi:
            raise Unavailable("目标窗口已移动或缩放，旧坐标失效。")

    profile=item.get("xm_capture") or {}
    backend=profile.get("preferred","") if mode=="后台模式" else ""

    def grab(preferred=""):
        if mode == "后台模式":
            try:
                return targets.grab(item,list(rect[2:]),dpi,preferred=backend or preferred)
            except ValueError as exc:
                raise Unavailable(str(exc)) from exc
        return _front(capture, rect, item["hwnd"])

    key=(item["hwnd"],mode,backend) if backend else (item["hwnd"],mode)
    return Source(key, (item["pid"], item["class_name"], item["title"]),
                  rect, dpi, "client", grab, check, grab_with_hint=grab if mode == "后台模式" else None)


def _front(capture, rect, hwnd):
    from mainapp.worker.capture import occlusion
    alt, info = occlusion.capture_region_avoiding_self(
        rect, target_hwnd=hwnd, client_xywh=rect if hwnd else None)
    if info.get("occluded"):
        if not hwnd or alt is None or alt.isNull():
            raise Unavailable("识别范围被 XM 窗口挡住，无法取得有效帧。")
        telemetry.fallback("capture", "screen", "window")
        return alt, "window_occluded"
    return capture.capture_screen_region(*rect), "screen"


def resolve(mode, hwnd, capture):
    if hwnd:
        from mainapp.zujian import window_binding as wb
        item = dict(hwnd=hwnd, pid=wb._x9550(hwnd), class_name=wb._xcdde(hwnd),
                    title=wb._x2df7(hwnd).strip(), process_path="")
        try:
            return window_source(item, mode, capture=capture)
        except ValueError as exc:
            raise Unavailable(str(exc)) from exc
    if mode == "后台模式":
        raise Unavailable("后台采集需要绑定可见的目标窗口。")
    import ctypes
    user = ctypes.windll.user32
    rect = tuple(user.GetSystemMetrics(i) for i in (76, 77, 78, 79))
    return Source((0, mode), ("screen",), rect, 96, "screen",
                  lambda: (capture.capture_screen_region(*rect), "screen"))


def region(capture, mode, hwnd, x, y, w, h, screen=None, *, defer=False):
    scope = telemetry.active.get()
    if getattr(scope, "round", None) is None:
        scope.round = Round()
    params=getattr(getattr(scope,"node",None),"params",{})
    item=params.get("目标窗口") if params.get("绑定目标窗口") else None
    profile=item.get("xm_capture") if hasattr(item,"get") and item.get("hwnd")==hwnd else None
    key=(int(hwnd or 0),mode,profile.get("preferred","") if profile else "")
    if getattr(scope, "source_key", None) != key or getattr(scope, "source_round", None) is not scope.round:
        if profile:
            try:
                scope.source=window_source(item,mode,capture=capture,expected_size=profile["size"],expected_dpi=profile["dpi"])
            except (OSError,ValueError) as exc:
                raise Unavailable(str(exc)) from exc
        else:
            scope.source = resolve(mode, key[0], capture)
        scope.source_key, scope.source_round = key, scope.round
    source = scope.source
    frame, hit = scope.round.get(scope.session.framehub, source, getattr(scope, "token", None))
    ox, oy = source.rect[:2]
    if screen is not None:
        x, y = screen.x - ox, screen.y - oy
    elif not hwnd:
        x, y = x - ox, y - oy
    roi = tuple(map(int, (x, y, w, h)))
    if not hwnd and scope.node.node_type == "图片":
        from mainapp.worker.capture import occlusion
        occluders = occlusion.find_occluders((x + ox, y + oy, w, h), 0)
        if occluders.get("self"):
            raise Unavailable("识别区域被 XM 遮挡，请移开或绑定目标窗口。")
    if profile:
        from ..capture_profile import rectangle
        try:
            rectangle(roi,profile["region"])
        except ValueError as exc:
            raise Unavailable(str(exc)) from exc
    image = frame.crop(roi)
    scope.roi = roi
    if getattr(scope, "snapshot", None) is not frame:
        scope.snapshot = frame
        scope.frame = {**frame.info(hit), "roi": list(roi)}
        scope.pending_image = True
    if not defer:
        publish(image)
    return image


def publish(image):
    """Publish the actual input after scale conversion, without copying it into telemetry."""
    scope = telemetry.active.get()
    if not getattr(scope, "pending_image", False):
        return
    scope.pending_image = False
    scope.recognition_input = image
    try:
        scope.frame["input_size"] = [image.width(), image.height()]
        scope.emit("frame", **scope.frame)
    finally:
        scope.recognition_input = None


def inference(model, image, preprocess, options, fn):
    scope = telemetry.active.get()
    frame = getattr(scope, "snapshot", None)
    if frame is None:
        return fn()
    value, hit = frame.infer(scope.roi, model, (image.width(), image.height()), preprocess, options, fn)
    scope.frame["inference_hit"] = hit
    return value


def evidence(outcome):
    scope = telemetry.active.get()
    info = getattr(scope, "frame", None)
    details = dict(outcome.details)
    # A missing frame can itself be the failure, including with sharing disabled.
    # Composite members use a third state so their parent can combine evidence.
    if details.get("error") and getattr(scope, "role", None) != "member":
        raise Unavailable(details.get("rect_error_message") or str(details["error"]))
    if not info:
        return outcome
    details.update(info)
    details["status"] = "error" if details.get("error") else "matched" if outcome.matched else "not_matched"
    scope.emit("recognition.end", result=details["status"], matched=outcome.matched,
               **{k: details[k] for k in ("roi", "input_size", "stream_id", "frame_id", "captured_ms",
                   "box", "score", "threshold", "matched_result_center", "ocr_length", "coord_space")
                   if k in details})
    packet = replace(outcome.packet, metadata={**outcome.packet.metadata, **info})
    return replace(outcome, packet=packet, details=details)


def validate(packet, env):
    scope = telemetry.active.get()
    stream = packet.metadata.get("stream_id") if packet else None
    if stream and scope is not None:
        scope.session.framehub.validate(stream, env.bound_hwnd())


def sent(packet=None, details=None, kind=None):
    scope = telemetry.active.get()
    if scope is not None and hasattr(scope.session, "framehub"):
        scope.session.framehub.after_action()
        meta = packet.metadata if packet else {}
        screen_point = (details or {}).get("screen_point")
        point = [int(screen_point.x), int(screen_point.y)] if screen_point is not None else None
        scope.emit("action.end", result="sent", action_kind=kind or scope.node.node_type,
                   click_point=point, coord_space="screen" if point else None,
                   stream_id=meta.get("stream_id"), frame_id=meta.get("frame_id"))
