from __future__ import annotations
import base64 as _afb
_afk = b'C\rr\x13\xd1e[\x07#)9\xf7\xbf\xe2|\x9e^>\x9a\xb5`\xce2x'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import threading
from typing import Any, Optional, Tuple

from mainapp.script_engine import telemetry
from mainapp.script_engine.cancellation import CancelledError
from mainapp.script_engine.framehub import Unavailable
from mainapp.script_engine.values import CoordinateSpace

from .base import NodeExecutionError, ResourceMissingError


_x62c0 = threading.Lock()
_x35e7 = False
_x3a12 = None
_xa16b = None


def _x3172():
    global _x35e7, _x3a12, _xa16b
    if _x35e7:
        return
    with _x62c0:
        if _x35e7:
            return
        try:
            from PySide6.QtCore import QRect
            from PySide6.QtGui import QImage
            _x3a12 = QRect
            _xa16b = QImage
        except Exception as exc:
            raise NodeExecutionError(f"PySide6 Qt types unavailable: {exc}") from exc
        _x35e7 = True


class WindowCapture:
    def __init__(self, *, use_wgc: bool = True, use_gdi: bool = True) -> None:
        self._use_wgc = bool(use_wgc)
        self._use_gdi = bool(use_gdi)
        self._lock = threading.Lock()

    def capture_window(self, hwnd: int):
        hwnd_i = self._coerce_hwnd(hwnd)
        if hwnd_i <= 0:
            raise Unavailable("窗口采集失败，窗口句柄无效。")
        from mainapp.worker.capture import wgc_capture
        methods = []
        if self._use_wgc:
            methods.append(("WGC", wgc_capture.capture_window))
        if self._use_gdi:
            methods.append(("GDI", wgc_capture._capture_via_gdi_window))
        failures = []
        for name, grab in methods:
            try:
                img = grab(hwnd_i)
                if img is None or img.isNull():
                    failures.append(name + " 无图像")
                    continue
            except CancelledError:
                raise
            except Exception as exc:
                failures.append(name + " " + type(exc).__name__)
                continue
            if failures:
                telemetry.fallback("capture", methods[0][0], name)
            return img
        raise Unavailable("窗口采集失败。" + (" / ".join(failures) or "未启用采集后端。"))

    def capture_window_client(self, hwnd: int):
        """Do not use the legacy image preview cache as evidence after a capture failure."""
        from mainapp.xm_control import targets
        hwnd_i = self._coerce_hwnd(hwnd)
        if hwnd_i <= 0:
            raise Unavailable("窗口采集失败，窗口句柄无效。")
        before = self.get_client_rect_screen(hwnd_i)
        if not before or before.isEmpty():
            raise Unavailable("窗口采集失败，无法获取有效客户区。")

        def verify():
            if before != self.get_client_rect_screen(hwnd_i):
                raise Unavailable("截图期间窗口已移动或缩放，请重试。")

        try:
            img, _ = targets.grab_client(hwnd_i, (before.width(), before.height()), verify=verify,
                                         use_wgc=self._use_wgc, use_print=self._use_gdi)
        except ValueError as exc:
            raise Unavailable("窗口采集失败。" + str(exc)) from exc
        return img

    def capture_screen_region(self, x: int, y: int, width: int, height: int):
        rect = self._make_rect(int(x), int(y), int(width), int(height))
        if rect is None:
            raise Unavailable("截图区域无效，请重新框选。")
        try:
            from mainapp.worker.shibiecesi import image_test
            image = image_test._grab_region_image(rect)
        except CancelledError:
            raise
        except Exception as exc:
            raise Unavailable("屏幕截图失败，请检查采集权限及区域。") from exc
        if image is None or image.isNull() or image.size() != rect.size():
            raise Unavailable("屏幕截图失败或尺寸不符，请检查识别区域。")
        return image

    def get_client_rect_screen(self, hwnd: int):
        hwnd_i = self._coerce_hwnd(hwnd)
        if hwnd_i <= 0:
            return None
        return self._client_rect_screen(hwnd_i)

    @staticmethod
    def _coerce_hwnd(hwnd: Any) -> int:
        try:
            return int(hwnd or 0)
        except Exception:
            return 0

    @staticmethod
    def _make_rect(x: int, y: int, width: int, height: int):
        if int(width) <= 0 or int(height) <= 0:
            return None
        _x3172()
        try:
            return _x3a12(int(x), int(y), int(width), int(height))
        except Exception:
            return None

    def _client_rect_screen(self, hwnd: int):
        try:
            from mainapp.worker.shibiecesi import image_test, ocr_test
        except Exception:
            return None
        try:
            fn = getattr(image_test, _afd('HGoXZ44GN25GR02ozYcf6gFN+ccFq1w='), None) \
                or getattr(ocr_test, _afd('HGoXZ44GN25GR02ozYcf6gFN+ccFq1w='), None)
            if not callable(fn):
                return None
            return fn(int(hwnd))
        except Exception as exc:
            raise NodeExecutionError(f"client rect lookup failed: {exc}") from exc


def grab_region_image(x: int, y: int, width: int, height: int):
    cap = WindowCapture()
    return cap.capture_screen_region(int(x), int(y), int(width), int(height))


def resolve_client_rect_screen(hwnd: int):
    cap = WindowCapture()
    return cap.get_client_rect_screen(int(hwnd))


def capture_window_client_image(hwnd: int):
    cap = WindowCapture()
    return cap.capture_window_client(int(hwnd))


def _import_image_test():
    try:
        from mainapp.worker.shibiecesi import image_test
    except Exception as exc:
        raise NodeExecutionError(f"image_test unavailable: {exc}") from exc
    return image_test


def _import_ocr_test():
    try:
        from mainapp.worker.shibiecesi import ocr_test
    except Exception as exc:
        raise NodeExecutionError(f"ocr_test unavailable: {exc}") from exc
    return ocr_test


def _import_color_test():
    try:
        from mainapp.worker.shibiecesi import color_test
    except Exception as exc:
        raise NodeExecutionError(f"color_test unavailable: {exc}") from exc
    return color_test


def parse_text_rect(text: Any) -> Optional[Tuple[int, int, int, int]]:
    s = str(text or "").strip()
    if not s:
        return None
    s = s.replace(_afd('rLH+'), _afd('bw=='))
    parts = [p.strip() for p in s.split(_afd('bw==')) if p.strip()]
    if len(parts) < 4:
        return None
    try:
        x = int(float(parts[0]))
        y = int(float(parts[1]))
        w = int(float(parts[2]))
        h = int(float(parts[3]))
    except Exception:
        return None
    if w <= 0 or h <= 0:
        return None
    return (x, y, w, h)


def to_point(x: int, y: int, space: str = CoordinateSpace.SCREEN):
    from mainapp.script_engine.values import PointValue
    return PointValue(space, int(x), int(y))


def to_rect(x: int, y: int, width: int, height: int, space: str = CoordinateSpace.SCREEN):
    from mainapp.script_engine.values import RectValue
    return RectValue(space, int(x), int(y), int(width), int(height))
