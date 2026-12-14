import base64 as _afb
_afk = b'\xf2\xcd\xddRj\x9bU\x1a\\w\xc1\x1b\\\x10\xa4\xcb\x98\x93\xcbl\xb7\n\xa1M'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv











from mainapp.zujian.lang_table import t as L

import ctypes
import ctypes.wintypes as wt

from PySide6.QtCore import Qt, QRect, QTimer, QPoint
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QFontMetrics, QPolygon
from PySide6.QtWidgets import QWidget, QApplication





_xb46f = None
def _xb2ea():
    global _xb46f
    if _xb46f is None:
        _xb46f = ctypes.windll.user32
    return _xb46f


def _xac19(hwnd: int):
    try:
        HWND_TOPMOST = -1
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOACTIVATE = 0x0010
        _xb2ea().SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_TOPMOST),
                          0, 0, 0, 0,
                          SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    except Exception:
        pass


def _xb044(hwnd: int):
    try:
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_TOOLWINDOW = 0x00000080
        cur = int(_xb2ea().GetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE) or 0)
        want = int(cur) | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW
        if want != cur:
            _xb2ea().SetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE, want)
    except Exception:
        pass





class RecordingOverlay(QWidget):
    

    def __init__(self):
        super().__init__(None)

        flags = (
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        try:
            self.setWindowFlags(flags)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_TranslucentBackground, True)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_NoSystemBackground, True)
        except Exception:
            pass


        self._state = _afd('mqS5Ng/1')
        self._target_rect: tuple = (0, 0, 1920, 1080)
        self._countdown_value: int = 0
        self._countdown_total: int = 3
        self._countdown_text: str = ""
        self._duration_ms: int = 0
        self._event_count: int = 0
        self._target_label: str = L(_afd('lqG6DRj+NkUvFLN+OX77rPT8qQ3b'))
        self._event_rate: float = 0.0

        self._hotkey_hint: str = (
            f"Ctrl+Shift+F1 {L('dlg_stop')} / F2 {L('dlg_rec_pause')} / F3 {L('btn_cancel')}"
        )





        self._move_type: str = ""


        self._blink_on = True
        self._blink_timer = None


        self._update_timer = QTimer(self)
        self._update_timer.setInterval(200)
        self._update_timer.timeout.connect(self._on_update)


        self._border_color = QColor(239, 68, 68)
        self._badge_color = QColor(75, 85, 99)
        self._text_color = QColor(255, 255, 255)


    def set_hotkey_hint(self, text: str):
        
        try:
            self._hotkey_hint = str(text or "").strip() or self._hotkey_hint
            self.update()
        except Exception:
            pass

    def set_state(self, state: str):
        
        self._state = state
        if state == _afd('gKi+PRj/PHQ7'):
            self._border_color = QColor(239, 68, 68)
            self._badge_color = QColor(37, 99, 235)
            self._update_timer.start()
        elif state == _afd('gqyoIQ//'):
            self._border_color = QColor(245, 158, 11)
            self._badge_color = QColor(29, 78, 216)
            self._blink_on = True
            self._update_timer.start()
        elif state == _afd('kaKoPB7/Om0y'):
            self._border_color = QColor(34, 197, 94)
            self._badge_color = QColor(22, 163, 74)
            self._blink_on = True
            self._update_timer.start()
        else:
            self._update_timer.stop()
            self._move_type = ""
        self.update()

    def set_target_rect(self, rect):
        
        self._target_rect = tuple(rect) if rect else (0, 0, 1920, 1080)
        self._relayout()

    def set_countdown(self, value: int, total: int = 3):
        
        self._countdown_value = int(value)
        self._countdown_total = int(total)
        if value <= 0:
            self._countdown_text = ""
        elif value == 1:
            self._countdown_text = _afd('tYL8')
        else:
            self._countdown_text = str(value)
        self.update()

    def set_info(self, duration_ms: int, event_count: int, target_label: str = ""):
        self._duration_ms = int(duration_ms)
        self._event_count = int(event_count)
        if target_label:
            self._target_label = target_label
        self.update()

    def set_event_rate(self, rate: float):
        self._event_rate = float(rate)
        self.update()

    def set_move_type(self, move_type: str):
        


        v = str(move_type or "").strip()
        if v not in ("", _afd('k6+uPQbuIX8='), _afd('gKixMx7yI38=')):
            v = ""
        if v != self._move_type:
            self._move_type = v
            self.update()

    def show_overlay(self):
        self._relayout()
        self.show()
        self.raise_()

        try:
            hwnd = int(self.winId() or 0)
            if hwnd > 0:
                _xac19(hwnd)
                _xb044(hwnd)
        except Exception:
            pass
        self.update()

    def hide_overlay(self):
        try:
            self.hide()
        except Exception:
            pass
        self._update_timer.stop()


    def _relayout(self):
        








        if not self._target_rect:
            return
        try:
            l, t, r, b = (int(v) for v in self._target_rect)
        except Exception:
            return
        if r <= l or b <= t:
            return

        vx, vy, vw, vh = 0, 0, 1920, 1080
        try:
            import ctypes
            from ctypes import wintypes
            u32 = ctypes.windll.user32
            vx = int(u32.GetSystemMetrics(76))
            vy = int(u32.GetSystemMetrics(77))
            vw = int(u32.GetSystemMetrics(78))
            vh = int(u32.GetSystemMetrics(79))
        except Exception:
            pass
        if vw <= 0 or vh <= 0:
            vx, vy, vw, vh = 0, 0, 1920, 1080

        if l < vx:
            l = vx
        if t < vy:
            t = vy
        if r > vx + vw:
            r = vx + vw
        if b > vy + vh:
            b = vy + vh
        if r <= l or b <= t:
            return

        try:
            scr = QApplication.primaryScreen()
            dpr = float(scr.devicePixelRatio() or 1.0) if scr is not None else 1.0
        except Exception:
            pass
        if dpr <= 0:
            dpr = 1.0
        x = int(round((l - vx) / dpr))
        y = int(round((t - vy) / dpr))
        w = max(1, int(round((r - l) / dpr)))
        h = max(1, int(round((b - t) / dpr)))
        if w < 1 or h < 1:
            return
        try:
            self.setGeometry(x, y, w, h)
        except Exception:
            pass

    def _on_blink(self):
        self._blink_on = not self._blink_on
        self.update()

    def _on_update(self):

        self.update()


    def paintEvent(self, _event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            self._paint_border(p)
            if self._countdown_text:
                self._paint_countdown(p)
            self._paint_badge(p)
        finally:
            try:
                p.end()
            except Exception:
                pass

    def _paint_border(self, p: QPainter):
        rect = self.rect()
        color = QColor(self._border_color)
        if self._state == _afd('gKi+PRj/PHQ7') and not self._blink_on:

            color = QColor(120, 30, 30, 200)

        corner_len = 28
        corner_w = 6






        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(color))
        w = rect.width()
        h = rect.height()

        p.drawPolygon(QPolygon([
            QPoint(0, 0),
            QPoint(corner_len, 0),
            QPoint(corner_len, corner_w),
            QPoint(corner_w, corner_w),
            QPoint(corner_w, corner_len),
            QPoint(0, corner_len),
        ]))

        p.drawPolygon(QPolygon([
            QPoint(w, 0),
            QPoint(w - corner_len, 0),
            QPoint(w - corner_len, corner_w),
            QPoint(w - corner_w, corner_w),
            QPoint(w - corner_w, corner_len),
            QPoint(w, corner_len),
        ]))

        p.drawPolygon(QPolygon([
            QPoint(0, h),
            QPoint(corner_len, h),
            QPoint(corner_len, h - corner_w),
            QPoint(corner_w, h - corner_w),
            QPoint(corner_w, h - corner_len),
            QPoint(0, h - corner_len),
        ]))

        p.drawPolygon(QPolygon([
            QPoint(w, h),
            QPoint(w - corner_len, h),
            QPoint(w - corner_len, h - corner_w),
            QPoint(w - corner_w, h - corner_w),
            QPoint(w - corner_w, h - corner_len),
            QPoint(w, h - corner_len),
        ]))

        if self._target_label:
            label_rect = rect.adjusted(2, 2, -2, -2)
            self._paint_label_pill(p, self._target_label, label_rect, top=True)

    def _paint_label_pill(self, p: QPainter, text: str, rect, top: bool = True):
        try:
            f = QFont()
            f.setPointSize(10)
            f.setBold(True)
            p.setFont(f)
            fm = QFontMetrics(f)
            tw = fm.horizontalAdvance(text) + 18
            th = fm.height() + 8
            if top:
                x = rect.center().x() - tw // 2
                y = rect.top() + 2
            else:
                x = rect.center().x() - tw // 2
                y = rect.bottom() - th - 2
            pill = QRect(x, y, tw, th)

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 170))
            p.drawRoundedRect(pill, 6, 6)
            p.setPen(QColor(255, 255, 255))
            p.drawText(pill, Qt.AlignCenter, text)
        except Exception:
            pass

    def _paint_countdown(self, p: QPainter):
        rect = self.rect()
        text = self._countdown_text


        bg_diameter = 280
        cx = rect.center().x()
        cy = rect.center().y()
        bg = QRect(cx - bg_diameter // 2, cy - bg_diameter // 2, bg_diameter, bg_diameter)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 130))
        p.drawEllipse(bg)

        f = QFont()
        f.setPointSize(160 if len(text) <= 1 else 110)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 240))
        p.drawText(bg, Qt.AlignCenter, text)

    def _paint_badge(self, p: QPainter):
        
        rect = self.rect()



        badge_w = 300
        badge_h = 84
        margin = 16
        b = QRect(
            rect.right() - badge_w - margin,
            rect.bottom() - badge_h - margin,
            badge_w,
            badge_h,
        )

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 180))
        p.drawRoundedRect(b, 10, 10)

        dot_r = 7
        dot_x = b.left() + 14
        dot_y = b.top() + 20
        dot_color = QColor(239, 68, 68) if self._state == _afd('gKi+PRj/PHQ7') else (
            QColor(253, 224, 71) if self._state == _afd('gqyoIQ//') else QColor(120, 220, 120)
        )
        if self._state == _afd('gKi+PRj/PHQ7') and not self._blink_on:
            dot_color = QColor(127, 29, 29)
        p.setBrush(dot_color)
        p.setPen(QColor(255, 255, 255, 60))
        p.drawEllipse(QPoint(dot_x, dot_y), dot_r, dot_r)

        f1 = QFont()
        f1.setPointSize(10)
        f1.setBold(True)
        p.setFont(f1)
        p.setPen(QColor(255, 255, 255))
        if self._state == _afd('gKi+PRj/PHQ7'):
            state_text = _afd('oIie')
        elif self._state == _afd('gqyoIQ//'):
            state_text = _afd('ooyIAS8=')
        elif self._state == _afd('kaKoPB7/Om0y'):
            state_text = _afd('oIicFjM=')
        else:
            state_text = _afd('u4mRFw==')
        p.drawText(QRect(b.left() + 28, b.top() + 8, 90, 22),
                   Qt.AlignLeft | Qt.AlignVCenter, state_text)

        f2 = QFont(_afd('saKzIQX3NGk='))
        f2.setPointSize(13)
        f2.setBold(True)
        p.setFont(f2)
        secs = self._duration_ms / 1000.0
        h = int(secs // 3600)
        m = int((secs % 3600) // 60)
        s = int(secs % 60)
        ms_part = int((secs - int(secs)) * 10)
        time_text = f"{h:02d}:{m:02d}:{s:02d}.{ms_part}"

        p.drawText(QRect(b.left() + 110, b.top() + 6, badge_w - 124, 28),
                   Qt.AlignRight | Qt.AlignVCenter, time_text)

        f3 = QFont()
        f3.setPointSize(10)
        p.setFont(f3)
        info_text = L(_afd('lqG6DRj+NkU5AaR1KE/HpO39vw==')).format(n=self._event_count)
        p.drawText(QRect(b.left() + 14, b.top() + 40, badge_w - 80, 20),
                   Qt.AlignLeft | Qt.AlignVCenter, info_text)

        f4 = QFont()
        f4.setPointSize(8)
        p.setFont(f4)
        p.setPen(QColor(200, 210, 220))
        hint_text = self._hotkey_hint
        p.drawText(QRect(b.left() + 14, b.top() + 64, badge_w - 28, 16),
                   Qt.AlignLeft | Qt.AlignVCenter, hint_text)

        self._paint_move_type_chip(p, b, row_y=b.top() + 41)

    def _paint_move_type_chip(self, p: QPainter, badge_rect: QRect, row_y=None):
        




        if not self._move_type:
            return
        if self._state not in (_afd('gKi+PRj/PHQ7'), _afd('gqyoIQ//')):
            return
        is_abs = (self._move_type == _afd('k6+uPQbuIX8='))
        text = L(_afd('lqG6DRj+NkUxGLd+A3HGuPf/vhjS')) if is_abs else L(_afd('lqG6DRj+NkUxGLd+A2LBp/nnohrS'))

        chip_color = QColor(34, 197, 94, 220) if is_abs else QColor(245, 158, 11, 220)
        try:
            f = QFont()
            f.setPointSize(9)
            f.setBold(True)
            p.setFont(f)
            fm = QFontMetrics(f)
            tw = fm.horizontalAdvance(text) + 14
            th = fm.height() + 4
        except Exception:
            tw, th = 50, 18
        margin = 8
        if row_y is None:
            y = badge_rect.top() + margin
        else:
            y = int(row_y)
        chip = QRect(
            badge_rect.right() - tw - margin,
            y,
            tw,
            th,
        )
        p.setPen(Qt.NoPen)
        p.setBrush(chip_color)
        p.drawRoundedRect(chip, 4, 4)
        p.setPen(QColor(255, 255, 255))
        p.drawText(chip, Qt.AlignCenter, text)





_xb715: _afd('oKi+PRj/PHQ7OLd+LnzFsrjv6yLYZMQ=') = None


def get_recording_overlay() -> RecordingOverlay:
    global _xb715
    if _xb715 is None:
        _xb715 = RecordingOverlay()
    return _xb715



