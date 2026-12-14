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


import ctypes
import sys
import threading
from ctypes import wintypes
from types import MappingProxyType
from typing import Any, Mapping, Optional, Tuple

from mainapp.script_engine.errors import ScriptEngineError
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
            return None
        if self._use_wgc:
            img = self._capture_via_wgc(hwnd_i)
            if img is not None:
                return img
        if self._use_gdi:
            img = self._capture_via_gdi_window(hwnd_i)
            if img is not None:
                return img
        return None

    def capture_window_client(self, hwnd: int):
        hwnd_i = self._coerce_hwnd(hwnd)
        if hwnd_i <= 0:
            return None
        try:
            from mainapp.worker.capture import capture_window_client as _wgc_client
        except Exception:
            _wgc_client = None
        if self._use_wgc and callable(_wgc_client):
            try:
                img = _wgc_client(hwnd_i)
                if img is not None:
                    return img
            except Exception:
                pass
        if self._use_gdi:
            try:
                from mainapp.worker.shibiecesi import image_test
                fn = getattr(image_test, '_capture_window_client_image', None)
                if callable(fn):
                    img = fn(hwnd_i)
                    if img is not None:
                        return img
            except Exception:
                pass
        return None

    def capture_screen_region(self, x: int, y: int, width: int, height: int):
        rect = self._make_rect(int(x), int(y), int(width), int(height))
        if rect is None:
            return None
        return self._grab_region_image(rect)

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

    def _capture_via_wgc(self, hwnd: int):
        try:
            from mainapp.worker.capture import capture_window
        except Exception:
            return None
        try:
            return capture_window(int(hwnd))
        except Exception as exc:
            raise NodeExecutionError(f"WGC capture failed: {exc}") from exc

    def _capture_via_gdi_window(self, hwnd: int):
        try:
            from mainapp.worker.shibiecesi import image_test
        except Exception:
            return None
        try:
            fn = getattr(image_test, '_capture_window_client_image', None)
            if not callable(fn):
                return None
            return fn(int(hwnd))
        except Exception as exc:
            raise NodeExecutionError(f"GDI window capture failed: {exc}") from exc

    def _grab_region_image(self, rect):
        if rect is None:
            return None
        try:
            from mainapp.worker.shibiecesi import image_test
        except Exception:
            return None
        try:
            fn = getattr(image_test, '_grab_region_image', None)
            if not callable(fn):
                return None
            img = fn(rect)
            if img is None:
                return None
            try:
                if img.isNull():
                    return None
            except Exception:
                return img
            return img
        except Exception as exc:
            raise NodeExecutionError(f"region capture failed: {exc}") from exc

    def _client_rect_screen(self, hwnd: int):
        try:
            from mainapp.worker.shibiecesi import image_test, ocr_test
        except Exception:
            return None
        try:
            fn = getattr(image_test, '_get_client_rect_screen', None) \
                or getattr(ocr_test, '_get_client_rect_screen', None)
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
    s = s.replace('，', ',')
    parts = [p.strip() for p in s.split(',') if p.strip()]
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