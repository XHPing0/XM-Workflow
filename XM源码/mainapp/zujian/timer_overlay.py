












from __future__ import annotations
import base64 as _afb
_afk = b'\xc4\xa1\xe3\x04\t\xbd\xf14\xee~@??CV\xc6\x16O\x85\x93Q\x9a\x19?'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import math
import sys
import time
from typing import Any, Callable, Mapping, Optional

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QLabel, QWidget

try:
    import ctypes as _ctypes
except Exception:
    _ctypes = None


_xb3ae = (_afd('IRZF4LE3'), _afd('IBlO4LE3'), _afd('IS5Q4LE3'), _afd('IRZF4LEQ'), _afd('IgxA4LEQ'), _afd('IS5Q4LEQ'), _afd('IRZF4LE2'), _afd('IBlO4LE2'), _afd('IS5Q4LE2'))

_x235d = _afd('55CFNj2OwQ==')
_xab55 = _afd('58eFYm/blw==')
_xbc04 = _afd('58eFYm/blw==')
_xb7d9 = 24
_xb3ab = 8
_xaf80 = 20


def _xc02c(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{sec:02d}"
    return f"{m:02d}:{sec:02d}"


def _x235a(value: Any, lo: int, hi: int, default: int) -> int:

    if value is None:
        return default
    s = str(value).strip()
    if not s:
        return default
    try:
        v = int(float(s))
    except Exception:
        v = default
    return max(lo, min(hi, v))


def _x3ba9(raw: Any, fallback: str) -> str:
    try:
        c = QColor(str(raw or ""))
        if c.isValid():
            return c.name()
    except Exception:
        pass
    return str(fallback or _x235d)


def _x2bb0() -> QRect:
    
    try:
        screens = QGuiApplication.screens()
        if screens:
            geo = screens[0].geometry()
            for s in screens[1:]:
                geo = geo.united(s.geometry())
            if geo.width() > 0 and geo.height() > 0:
                return geo
    except Exception:
        pass
    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None:
            scr = app.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                if g.width() > 0:
                    return g
    except Exception:
        pass
    return QRect(0, 0, 1920, 1080)


def _clamp_point(x: int, y: int, w: int, h: int) -> tuple[int, int]:
    
    geo = _x2bb0()
    x = max(geo.x(), min(x, geo.x() + max(0, geo.width() - w)))
    y = max(geo.y(), min(y, geo.y() + max(0, geo.height() - h)))
    return int(x), int(y)


def _x6cf7() -> int:
    try:
        return int(sys.getwindowsversion().build)
    except Exception:
        return 0


def _xbc01(widget: QWidget, config: Mapping[str, Any]) -> None:
    





    if widget is None:
        return
    cfg = dict(config or {})
    alpha = _x235a(cfg.get(_afd('LCJv4pASGLRhmNix2vnw'), 80), 0, 100, 80)
    try:
        need_translucent = alpha < 100
        widget.setAttribute(Qt.WA_TranslucentBackground, need_translucent)
        if need_translucent:
            widget.setAutoFillBackground(False)
        else:

            bg = QColor(_x3ba9(cfg.get(_afd('LCJv4pASGJZylsmN'), _x235d), _x235d))
            pal = widget.palette()
            pal.setColor(widget.backgroundRole(), bg)
            widget.setPalette(pal)
            widget.setAutoFillBackground(True)
    except Exception:
        pass


def _xb7d6(widget: QWidget) -> None:
    





    if widget is None or _ctypes is None:
        return
    try:
        hwnd = int(widget.winId())
        GWL_EXSTYLE = -20
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_LAYERED = 0x00080000
        user32 = _ctypes.windll.user32
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_TRANSPARENT | WS_EX_LAYERED)
    except Exception:
        pass


def _x1f2f(widget: QWidget, radius: int = _xb3ab) -> None:
    




    if widget is None:
        return
    try:
        if bool(widget.testAttribute(Qt.WA_TranslucentBackground)):
            return
        hwnd = int(widget.winId())
    except Exception:
        return
    if _ctypes is None:
        return
    try:
        if _x6cf7() >= 22000:

            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            _ctypes.windll.dwmapi.DwmSetWindowAttribute(
                _ctypes.c_void_p(hwnd), DWMWA_WINDOW_CORNER_PREFERENCE,
                _ctypes.byref(_ctypes.c_int(DWMWCP_ROUND)),
                _ctypes.sizeof(_ctypes.c_int),
            )
            return
    except Exception:
        pass
    try:

        gdi32 = _ctypes.windll.gdi32
        user32 = _ctypes.windll.user32
        w = max(1, widget.width())
        h = max(1, widget.height())
        hrgn = gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, max(2, radius * 2), max(2, radius * 2))
        if hrgn:
            user32.SetWindowRgn(hwnd, hrgn, True)
    except Exception:
        pass


def resolve_timer_position(config: Mapping[str, Any], w: int, h: int) -> tuple[int, int]:
    
    cfg = dict(config or {})
    if str(cfg.get(_afd('IRBs4bAoFYljmf2R'), "") or "") == _afd('LCZJ4acnFY1nmv2y2P74'):
        try:
            x = int(float(str(cfg.get(_afd('IBxu47QTqQ=='), "") or "")))
            y = int(float(str(cfg.get(_afd('IBxu47QTqA=='), "") or "")))
            return _clamp_point(x, y, w, h)
        except Exception:
            pass
    pos = str(cfg.get(_afd('IRBs4bAoFYljmf2R'), _afd('IgxA4LEQ')) or _afd('IgxA4LEQ'))
    if pos not in _xb3ae:
        pos = _afd('IgxA4LEQ')
    geo = _x2bb0()
    col = pos[0]
    row = pos[1] if len(pos) >= 2 else _afd('IBlO')
    if col == _afd('IRZF'):
        x = geo.x() + _xb7d9
    elif col == _afd('IS5Q'):
        x = geo.x() + geo.width() - w - _xb7d9
    else:
        x = geo.x() + (geo.width() - w) // 2
    if row == _afd('IBlp'):
        y = geo.y() + _xb7d9
    elif row == _afd('IBlo'):
        y = geo.y() + geo.height() - h - _xb7d9
    else:
        y = geo.y() + (geo.height() - h) // 2
    return _clamp_point(x, y, w, h)


class _xaf83(QWidget):
    




    def __init__(self, config: Mapping[str, Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        cfg = dict(config or {})

        self._bg = QColor(_x3ba9(cfg.get(_afd('LCJv4pASGJZylsmN'), _x235d), _x235d))
        alpha = _x235a(cfg.get(_afd('LCJv4pASGLRhmNix2vnw'), 80), 0, 100, 80)
        self._bg.setAlpha(int(255 * alpha / 100.0))

        self._fg = QColor(_x3ba9(cfg.get(_afd('IQx04LQuGJZylsmN'), _xab55), _xab55))
        self._border = QColor(_x3ba9(cfg.get(_afd('LB9a4qg7GJZylsmN'), _xbc04), _xbc04))

        self._border.setAlpha(self._bg.alpha())
        self._border_w = _x235a(cfg.get(_afd('LB9a4qg7FoZ5mfu5'), 3), 0, _xaf80, 3)

        weight = QFont.Weight.Bold if str(cfg.get(_afd('IQx04LQuFoZ5mfu5'), _afd('IStD47sq')) or _afd('IStD47sq')) == _afd('IStD47sq') else QFont.Weight.Normal

        w = _x235a(cfg.get(_afd('IQVE4bkyFJpT'), 200), 80, 4000, 200)
        h = _x235a(cfg.get(_afd('IQVE4bkyGJ92'), 60), 40, 2000, 60)
        self.setFixedSize(w, h)

        self._label = QLabel(self)
        self._label.setAlignment(Qt.AlignCenter)
        self._label.setStyleSheet(f"background: transparent; color: {self._fg.name()}; border: none;")
        self._label.setGeometry(0, 0, w, h)
        self._font = QFont()
        self._font.setWeight(weight)
        self._font.setPixelSize(max(14, int(h * 0.5)))
        self._label.setFont(self._font)

    def set_text(self, text: str) -> None:
        try:
            self._label.setText(text)
        except Exception:
            pass

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            r = self.rect()
            if self._border_w > 0 and self._bg.alpha() < 255:
                inset = max(1, self._border_w // 2)
                r = r.adjusted(inset, inset, -inset, -inset)
            pen = QPen(self._border, max(1, self._border_w)) if self._border_w > 0 else Qt.NoPen
            p.setPen(pen)
            p.setBrush(self._bg)
            p.drawRoundedRect(r, _xb3ab, _xb3ab)
        finally:
            p.end()


class TimerOverlayWindow(QWidget):
    




    def __init__(self, config: Mapping[str, Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._config = dict(config or {})
        self._mode = str(self._config.get(_afd('LA9C4p4LF6JXm/yw'), _afd('ISFx7KccF6NY')) or _afd('ISFx7KccF6NY'))
        try:
            self._total = max(0.0, float(str(self._config.get(_afd('LA9C4p4LF6NYl9WA'), 0) or 0)))
        except Exception:
            self._total = 0.0
        self._started_at = None
        self._last_shown_sec = None
        self._beep_lead = _x235a(self._config.get(_afd('Ii5z460HGKtdmM+v2srbIbHd'), 0), 0, 3600, 0)
        self._beep_enabled = bool(self._config.get(_afd('Ii5z460HGKtdmNKS2cnz'), False))
        self._beep_file = str(self._config.get(_afd('Ii5z460HGKtdmNa42/jg'), "") or "")

        flags = (
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowDoesNotAcceptFocus
        )
        try:
            self.setWindowFlags(flags)
        except Exception:
            pass
        self.setWindowTitle(_afd('LA9C4p4LFK1G'))
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)




        _xbc01(self, config)

        self._face = _xaf83(config, self)
        self.setFixedSize(self._face.size())

        self._tick = QTimer(self)
        self._tick.setInterval(100)
        self._tick.timeout.connect(self._on_tick)

        x, y = resolve_timer_position(self._config, self.width(), self.height())
        self.move(x, y)

    def start(self) -> _afd('kMiOYXvyh1GcEiFGaCo4onk4'):
        self._started_at = time.monotonic()
        self._face.set_text(_xc02c(0.0))

        try:
            from mainapp.script_engine.services.audio import warm_up
            warm_up(self._beep_file if self._beep_enabled else "")
        except Exception:
            pass
        self.show()
        self.raise_()
        self._tick.start()
        return self

    def showEvent(self, event) -> None:
        super().showEvent(event)
        try:

            _x1f2f(self)
        except Exception:
            pass
        try:

            _xb7d6(self)
        except Exception:
            pass

    def _on_tick(self) -> None:
        if self._started_at is None:
            self._started_at = time.monotonic()
        elapsed = max(0.0, time.monotonic() - self._started_at)
        if self._mode == _afd('ISFx7KccF6NY'):
            remaining = max(0.0, self._total - elapsed)
            shown = remaining
            done = remaining <= 0
        else:
            shown = min(elapsed, self._total)
            done = shown >= self._total
        self._face.set_text(_xc02c(shown))



        if self._beep_enabled and self._total > 0:
            remaining_until_end = max(0.0, self._total - elapsed)
            sec = int(round(remaining_until_end))
            if sec != self._last_shown_sec:
                self._last_shown_sec = sec
                if 1 <= sec <= self._beep_lead:
                    try:
                        from mainapp.script_engine.services.audio import play_hint_sound
                        play_hint_sound(self._beep_file)
                    except Exception:
                        pass
        if done:
            self.close()

    def closeEvent(self, event) -> None:
        global _x2785
        try:
            if _x2785 is self:
                _x2785 = None
        except Exception:
            pass
        return super().closeEvent(event)


class TimerBuilderWindow(QWidget):
    






    def __init__(self, config: Mapping[str, Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.on_position_changed: Optional[Callable[[int, int], Any]] = None
        self._drag_offset = None
        self._dragging = False

        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        try:
            self.setWindowFlags(flags)
        except Exception:
            pass
        self.setWindowTitle(_afd('LA9C4p4LFK1GVqahu6btfPL3KLo='))
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

        self._face: Optional[_xaf83] = None
        _xbc01(self, config)
        self.update_config(config)

    def showEvent(self, event) -> None:
        super().showEvent(event)

        try:
            _x1f2f(self)
        except Exception:
            pass

    def update_config(self, config: Mapping[str, Any]) -> None:




        old = self._face
        try:
            _xbc01(self, config)
            face = _xaf83(config, self)
        except Exception:
            return
        self._face = face
        try:
            face.setMouseTracking(True)
            face.raise_()
        except Exception:
            pass
        try:
            face.set_text(_afd('9JHZNDk='))
        except Exception:
            pass
        self.setFixedSize(face.size())
        if old is not None:
            try:
                old.deleteLater()
            except Exception:
                pass

        try:
            x, y = _clamp_point(self.x(), self.y(), self.width(), self.height())
            self.move(x, y)
        except Exception:
            pass


    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = True
            try:
                self._drag_offset = event.globalPosition().toPoint() - self.pos()
            except Exception:
                self._drag_offset = None
        return super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging and self._drag_offset is not None:
            try:
                g = event.globalPosition().toPoint()
                x, y = _clamp_point(g.x() - self._drag_offset.x(), g.y() - self._drag_offset.y(),
                                    self.width(), self.height())
                self.move(x, y)
            except Exception:
                pass
            self._notify_position()
        return super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._dragging:
            self._dragging = False
            self._drag_offset = None
            self._notify_position()
        return super().mouseReleaseEvent(event)

    def _notify_position(self) -> None:
        try:
            cb = self.on_position_changed
            if cb is not None:
                cb(int(self.x()), int(self.y()))
        except Exception:
            pass

    def closeEvent(self, event) -> None:
        try:
            if self._face is not None:
                self._face.deleteLater()
                self._face = None
        except Exception:
            pass
        return super().closeEvent(event)




_x2785 = None


def show_timer_overlay(config: Mapping[str, Any]) -> None:
    
    global _x2785
    hide_timer_overlay()
    try:
        win = TimerOverlayWindow(config)
    except Exception:
        return
    try:
        win.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    _x2785 = win
    try:
        win.start()
    except Exception:
        try:
            win.close()
        except Exception:
            pass


def hide_timer_overlay() -> None:
    
    global _x2785
    win = _x2785
    _x2785 = None
    if win is None:
        return
    try:
        win.close()
    except Exception:
        pass
