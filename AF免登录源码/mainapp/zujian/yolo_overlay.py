# -*- coding: utf-8 -*-



















from __future__ import annotations
import base64 as _afb
_afk = b'\x8av\xc1\xfd\xe6F\x05\xf2\xd4\x8a\n\xe7\xb1)\xabd\xe9\xafw\xa6s\x19\x9c\xe1'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from typing import Any, Optional, Tuple

from PySide6.QtCore import QRect, QTimer



_x34c9 = 2000

_overlay: Any = None
_xd5c6: Optional[QTimer] = None


def _x3d1f(data: Any, key: str, default: Any = None) -> Any:
    try:
        getter = getattr(data, _afd('7RO1'), None)
        if callable(getter):
            value = getter(key, default)
            return default if value is None else value
    except Exception:
        pass
    return default


def _x38f4(x: int, y: int, w: int, h: int,
                  img_w: int, img_h: int) -> Optional[Tuple[QRect, float, float]]:
    





    try:
        qx, qy = float(x), float(y)
        dpr = 1.0
        try:
            from mainapp.zujian.pathfinding_capturebox import _dpr_at, _phys_to_qt
            qx, qy = _phys_to_qt(float(x), float(y))
            dpr = float(_dpr_at(float(qx), float(qy)) or 1.0)
        except Exception:
            dpr = 1.0
        if dpr <= 0:
            dpr = 1.0
        lw = max(1, int(round(float(w) / dpr)))
        lh = max(1, int(round(float(h) / dpr)))
        geo = QRect(int(round(qx)), int(round(qy)), int(lw), int(lh))
        sx = (float(lw) / float(img_w)) if int(img_w or 0) > 0 else 1.0
        sy = (float(lh) / float(img_h)) if int(img_h or 0) > 0 else 1.0
        return geo, (sx if sx > 0 else 1.0), (sy if sy > 0 else 1.0)
    except Exception:
        return None


def _xd19b() -> Optional[QTimer]:
    global _xd5c6
    if _xd5c6 is None:
        try:
            _xd5c6 = QTimer()
            _xd5c6.setSingleShot(True)
            _xd5c6.setInterval(int(_x34c9))
            _xd5c6.timeout.connect(hide_yolo_overlay)
        except Exception:
            _xd5c6 = None
    return _xd5c6


def _x5b88() -> None:
    timer = _xd19b()
    if timer is None:
        return
    try:
        timer.start(int(_x34c9))
    except Exception:
        pass


def show_yolo_overlay(payload: Any) -> bool:
    









    global _overlay
    dets = _x3d1f(payload, _afd('7hO1jg=='), [])
    opts = _x3d1f(payload, _afd('5Qa1jg=='), {})
    try:
        det_list = list(dets) if isinstance(dets, (list, tuple)) else []
    except Exception:
        det_list = []

    if not det_list or not bool(_x3d1f(opts, _afd('5QCkj4onfA=='), True)):
        hide_yolo_overlay()
        return False
    rect = _x3d1f(payload, _afd('+BOiiQ=='), None)
    try:
        x, y, w, h = (int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
    except Exception:
        return False
    if w <= 0 or h <= 0:
        return False
    try:
        img_w = int(_x3d1f(payload, _afd('4xumopE='), 0) or 0)
        img_h = int(_x3d1f(payload, _afd('4xumoo4='), 0) or 0)
    except Exception:
        img_w = img_h = 0
    geo_scale = _x38f4(x, y, w, h, img_w, img_h)
    if geo_scale is None:
        return False
    geo, scale_x, scale_y = geo_scale
    if _overlay is None:
        try:
            from mainapp.worker.shibiecesi.image_test import _YoloResultOverlay
            _overlay = _YoloResultOverlay()
        except Exception:
            _overlay = None
            return False
    try:
        shown = bool(_overlay.set_result(
            geo, det_list, dict(opts or {}),
            require_exclusion=bool(_x3d1f(payload, _afd('5BOkmbkjfZG4/3mO3kc='), True)),
            scale_x=scale_x, scale_y=scale_y))
    except Exception:
        shown = False
    if shown:
        _x5b88()
    return shown


def hide_yolo_overlay() -> None:
    
    try:
        if _xd5c6 is not None:
            _xd5c6.stop()
    except Exception:
        pass
    ov = _overlay
    if ov is None:
        return
    try:
        ov.clear_result()
    except Exception:
        pass


def destroy_yolo_overlay() -> None:
    
    global _overlay, _xd5c6
    ov = _overlay
    _overlay = None
    try:
        if _xd5c6 is not None:
            _xd5c6.stop()
            _xd5c6 = None
    except Exception:
        pass
    if ov is None:
        return
    try:
        ov.hide()
        ov.deleteLater()
    except Exception:
        pass
