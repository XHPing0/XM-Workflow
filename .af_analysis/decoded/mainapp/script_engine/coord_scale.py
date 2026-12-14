




































from __future__ import annotations
import base64 as _afb
_afk = b'6\x8c\xa5E\xac\xee\xff\x8b+\x85Om\x88\xf0{O\xa3\xcfkf$o\xf4p'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import math
import threading
from typing import Any, Dict, List, Sequence, Tuple

_lock = threading.Lock()
_x2bec = 1.0
_x8f1a = 1.0
_active = False


def _x6cbb(v: float) -> int:
    
    return int(math.floor(float(v) + 0.5))



_x6890 = frozenset({'mouse_move', 'mouse_down', 'mouse_up'})


def set_scale(scale_x: float, scale_y: float) -> None:
    
    global _x2bec, _x8f1a, _active
    sx = float(scale_x)
    sy = float(scale_y)
    if not (sx > 0.0 and sy > 0.0):
        return
    with _lock:
        _x2bec = sx
        _x8f1a = sy

        _active = abs(sx - 1.0) > 1e-6 or abs(sy - 1.0) > 1e-6


def clear() -> None:
    
    global _x2bec, _x8f1a, _active
    with _lock:
        _x2bec = 1.0
        _x8f1a = 1.0
        _active = False


def is_active() -> bool:
    with _lock:
        return bool(_active)


def current_scale() -> Tuple[float, float]:
    with _lock:
        return (_x2bec, _x8f1a)


def scale_point(x: int, y: int) -> Tuple[int, int]:
    
    with _lock:
        sx = _x2bec
        sy = _x8f1a
        on = _active
    if not on:
        return int(x), int(y)
    return _x6cbb(float(x) * sx), _x6cbb(float(y) * sy)


def scale_rect(x: int, y: int, w: int, h: int) -> Tuple[int, int, int, int]:
    




    with _lock:
        sx = _x2bec
        sy = _x8f1a
        on = _active
    if not on:
        return int(x), int(y), int(w), int(h)
    x1 = _x6cbb(float(x) * sx)
    y1 = _x6cbb(float(y) * sy)
    x2 = _x6cbb(float(x + w) * sx)
    y2 = _x6cbb(float(y + h) * sy)
    return x1, y1, max(1, x2 - x1), max(1, y2 - y1)


def to_author_size(w: int, h: int) -> Tuple[int, int]:
    
    with _lock:
        sx = _x2bec
        sy = _x8f1a
        on = _active
    if not on:
        return int(w), int(h)
    return max(1, _x6cbb(float(w) / sx)), max(1, _x6cbb(float(h) / sy))


def to_user_size(w: int, h: int) -> Tuple[int, int]:
    
    with _lock:
        sx = _x2bec
        sy = _x8f1a
        on = _active
    if not on:
        return int(w), int(h)
    return max(1, _x6cbb(float(w) * sx)), max(1, _x6cbb(float(h) * sy))


def _x3017(img, tw: int, th: int):
    



    try:
        import numpy as np
        import cv2
        from PySide6.QtGui import QImage
        src = img
        if src.format() != QImage.Format_ARGB32:
            src = src.convertTo(QImage.Format_ARGB32)
        h, w = src.height(), src.width()
        if w <= 0 or h <= 0:
            return None
        buf = src.constBits()
        try:
            raw = buf.tobytes()
        except Exception:
            raw = bytes(buf)
        if len(raw) < src.sizeInBytes():
            return None
        arr = np.frombuffer(raw, dtype=np.uint8, count=src.sizeInBytes())
        arr = arr[: h * src.bytesPerLine()].reshape(h, src.bytesPerLine())[:, : w * 4]
        out = cv2.resize(np.ascontiguousarray(arr), (tw, th),
                         interpolation=cv2.INTER_LANCZOS4)
        out2 = np.ascontiguousarray(out)
        qimg = QImage(out2.tobytes(), tw, th, tw * 4, QImage.Format_ARGB32)
        qimg._af_keepalive = out2
        return qimg
    except Exception:
        return None


def scale_qimage_to_author(img) -> Any:
    





    if img is None:
        return img
    try:
        if getattr(img, 'isNull', lambda: True)():
            return img
        w = int(img.width())
        h = int(img.height())
    except Exception:
        return img
    tw, th = to_author_size(w, h)
    if (tw, th) == (w, h):
        return img
    scaled = _x3017(img, tw, th)
    if scaled is not None:
        return scaled
    try:
        from PySide6.QtCore import Qt
        return img.scaled(tw, th,
                          Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    except Exception:
        return img


def scale_recording_events(events: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    
    with _lock:
        on = _active
    if not on:
        return list(events)
    out: List[Dict[str, Any]] = []
    for ev in events:
        if not isinstance(ev, dict):
            continue
        item = dict(ev)
        if str(item.get('type', "")) in _x6890:
            try:
                x, y = scale_point(int(item.get('x', 0) or 0),
                                   int(item.get('y', 0) or 0))
                item['x'] = x
                item['y'] = y
            except Exception:
                pass
        out.append(item)
    return out
