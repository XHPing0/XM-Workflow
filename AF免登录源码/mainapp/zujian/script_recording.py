import base64 as _afb
_afk = b'\x11\x99\xfb\x8b\xa4\x01\xf3\xd8S\xfbW/s \x12hU\x97d\xefdw!\x80'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv







from PySide6.QtCore import Qt, QPoint, QTimer, QTime, Signal, Slot, QElapsedTimer
from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtGui import QColor, QFont, QPainter, QPalette, QPolygon, QIcon, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QInputDialog,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QStyle,
    QStyleOptionComboBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import QByteArray

from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev

from mainapp.zujian.dialog_behavior import (
    setup_dialog_behavior,
    mark_dirty,
    mark_clean,
)
from mainapp.zujian.window_target_selector import WindowTargetSelector
from mainapp.zujian.draft_jslz import (
    encode_jslz, decode_jslz,
    sanitize_draft_name, default_draft_name,
    draft_dir_for,
    card_draft_dir_for,
    card_draft_path_for,
    cleanup_card_draft_dir,
    rename_card_draft_dir,
)











try:
    from PySide6.QtCore import QRect as _QRect
except Exception:
    _QRect = None
try:
    from mainapp.quseqi.fangdaqi import (
        _bring_window_to_front as _fangdaqi_bring_to_front,
        _clip_cursor_to_rect as _fangdaqi_clip_cursor_to_rect,
    )
    _HAS_FANGDAQI_REC = True
except Exception:
    _fangdaqi_bring_to_front = None
    _fangdaqi_clip_cursor_to_rect = None
    _HAS_FANGDAQI_REC = False


def _x1c63(hwnd: int) -> bool:
    if not _HAS_FANGDAQI_REC:
        return False
    try:
        if int(hwnd or 0) <= 0:
            return False
        _fangdaqi_bring_to_front(int(hwnd))
        return True
    except Exception:
        return False


def _clip_cursor_to_rect(rect) -> bool:
    if not _HAS_FANGDAQI_REC or _QRect is None:
        return False
    try:
        if not rect or len(rect) != 4:
            return False
        l, t, r, b = (int(v) for v in rect)
        if r <= l or b <= t:
            return False

        qr = _QRect(l, t, r - l, b - t)
        _fangdaqi_clip_cursor_to_rect(qr)
        return True
    except Exception:
        return False


def _xa111() -> bool:
    if not _HAS_FANGDAQI_REC:
        return False
    try:
        _fangdaqi_clip_cursor_to_rect(None)
        return True
    except Exception:
        return False









def _x83bc(events):
    





    try:
        pressed = set()
        for ev in (events or []):
            if not isinstance(ev, dict):
                continue
            t = str(ev.get(_afd('ZeCL7g=='), "") or "")
            button = str(ev.get(_afd('c+yP/8tv'), "") or "").strip().lower()
            if t == _afd('fPaO+MFel7cklQ=='):
                if button in (_afd('ffyd/w=='), _afd('Y/Cc49A=')):
                    pressed.add(button)
            elif t == _afd('fPaO+MFehqg='):
                if button in (_afd('ffyd/w=='), _afd('Y/Cc49A=')):
                    pressed.discard(button)
            elif t == _afd('fPaO+MFenrclnghdFkw='):
                if pressed:
                    try:
                        dx = int(ev.get(_afd('deE='), 0) or 0)
                        dy = int(ev.get(_afd('deA='), 0) or 0)
                    except Exception:
                        dx = 0
                        dy = 0
                    if dx or dy:
                        return True
    except Exception:
        return False
    return False



try:
    from mainapp.zujian.recorder_engine import (
        get_recorder_engine,
        RecorderEngine,
        RecordEvent,
    )
except Exception:
    get_recorder_engine = None
    RecorderEngine = None
    RecordEvent = None

try:
    from mainapp.zujian.recording_overlay import (
        get_recording_overlay,
        RecordingOverlay,
    )
except Exception:
    get_recording_overlay = None
    RecordingOverlay = None

try:
    from mainapp.zujian.recording_playback import (
        RecordingPlayback,
    )
except Exception:
    RecordingPlayback = None

import os
import time as _time








try:
    import winsound as _winsound
    _HAS_WINSOUND = True
except Exception:
    _winsound = None
    _HAS_WINSOUND = False

try:
    import ctypes as _ctypes_rec
    _user32_rec = _ctypes_rec.windll.user32
    _GetForegroundWindow_rec = _user32_rec.GetForegroundWindow
    _GetForegroundWindow_rec.restype = _ctypes_rec.c_void_p
    _HAS_FG_REC = True
except Exception:
    _GetForegroundWindow_rec = None
    _HAS_FG_REC = False


def _x14eb() -> int:
    
    if not _HAS_FG_REC:
        return 0
    try:
        return int(_GetForegroundWindow_rec() or 0)
    except Exception:
        return 0


def _x086a(kind: str) -> bool:
    



    if not _HAS_WINSOUND:
        return False
    spec = {
        _afd('Yu2a+dA='):  (880, 120),
        _afd('Yu2U+w=='):   (440, 200),
        _afd('YfiO+ME='):  (0,   0),
        _afd('Y/yI/slk'): (0,   0),
    }.get(str(kind or "").lower(), (660, 100))
    f, d = spec
    if f <= 0 or d <= 0:
        return False
    try:
        _winsound.Beep(int(f), int(d))
        return True
    except Exception:
        return False







class _ArrowComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None

    def set_arrow_color(self, color):
        self._arrow_color = QColor(color) if color is not None else None
        try:
            self.update()
        except Exception:
            pass

    #: 主题样式表里已经有箭头图片时置 True —— 这时不再自绘, 否则叠成两个箭头
    use_stylesheet_arrow = False

    def paintEvent(self, event):
        super().paintEvent(event)
        if getattr(self, "use_stylesheet_arrow", False):
            return
        try:
            opt = QStyleOptionComboBox()
            try:
                self.initStyleOption(opt)
            except Exception:
                pass
            r = self.style().subControlRect(QStyle.CC_ComboBox, opt, QStyle.SC_ComboBoxArrow, self)
            if not r.isValid():
                return
            c = self._arrow_color
            if c is None:
                try:
                    c = self.palette().color(QPalette.ButtonText)
                except Exception:
                    return
            try:
                is_popup_open = bool(self.view().isVisible())
            except Exception:
                is_popup_open = False
            try:
                is_active = bool(self.hasFocus()) or bool(is_popup_open)
            except Exception:
                is_active = bool(is_popup_open)
            if is_active:
                try:
                    factor = 120 if is_popup_open else 115
                    if c.lightness() > 128:
                        c = c.darker(factor)
                    else:
                        c = c.lighter(factor)
                except Exception:
                    pass
            painter = QPainter(self)
            try:
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                s = max(1, min(int(r.width()), int(r.height())))
                half = max(3, int(s * 0.22))
                height = max(2, int(s * 0.18))
                cx = int(r.center().x())
                cy = int(r.center().y())
                pts = QPolygon([
                    QPoint(cx - half, cy - max(1, height // 2)),
                    QPoint(cx + half, cy - max(1, height // 2)),
                    QPoint(cx, cy + height),
                ])
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass





class _x7b66(QWidget):
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = _afd('eP2X7g==')
        self._timer = QTimer(self)
        self._timer.setInterval(600)
        self._timer.timeout.connect(self._on_blink)
        self._on_state = True
        self.setFixedSize(14, 14)

    def set_state(self, state):
        if state not in (_afd('eP2X7g=='), _afd('Y/yY5NZlmrY0'), _afd('YfiO+MFl'), _afd('Yu2U+9Rklw==')):
            state = _afd('eP2X7g==')
        self._state = state
        self._on_state = True
        if state == _afd('Y/yY5NZlmrY0'):
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _on_blink(self):
        self._on_state = not self._on_state
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
            color_map = {
                _afd('eP2X7g=='): QColor(_afd('Mvud6JFilg==')),
                _afd('Y/yY5NZlmrY0'): QColor(_afd('Mvydv5A1xw==')) if self._on_state else QColor(_afd('Mq6dusAwlw==')),
                _afd('YfiO+MFl'): QColor(_afd('Mv/OssExkQ==')),
                _afd('Yu2U+9Rklw=='): QColor(_afd('MqjL6Z05wg==')),
            }
            border_map = {
                _afd('eP2X7g=='): QColor(_afd('MqCa6pdjwQ==')),
                _afd('Y/yY5NZlmrY0'): QColor(_afd('MqDCusYwkQ==')),
                _afd('YfiO+MFl'): QColor(_afd('MvvPvpcxyg==')),
                _afd('Yu2U+9Rklw=='): QColor(_afd('MqnPvJw0xA==')),
            }
            c = color_map.get(self._state, QColor(_afd('Mvud6JFilg==')))
            b = border_map.get(self._state, QColor(_afd('MqCa6pdjwQ==')))
            r = self.rect().adjusted(1, 1, -1, -1)
            painter.setPen(b)
            painter.setBrush(c)
            painter.drawEllipse(r)
        finally:
            try:
                painter.end()
            except Exception:
                pass





def _x0c95(name):
    
    candidates = [
        os.path.join(os.path.dirname(__file__), _afd('P7c='), _afd('P7c='), _afd('ePqU5dc='), f"{name}.svg"),
        os.path.join(os.path.dirname(__file__), _afd('P7c='), _afd('ePqU5dc='), f"{name}.svg"),
    ]
    for c in candidates:
        try:
            if os.path.isfile(c):
                with open(c, _afd('Yw=='), encoding=_afd('ZO2dppw=')) as f:
                    return f.read()
        except Exception:
            pass
    return ""


def _x043f(name, fg=QColor(_afd('MqqZs5ZnxQ==')), bg=QColor(0, 0, 0, 0), accent=None, size=18):
    tpl = _x0c95(name)
    if not tpl:
        return QPixmap()

    def _c(v):
        if v is None:
            return _afd('f/aV7g==')
        if isinstance(v, QColor):
            try:
                if v.alpha() == 0:
                    return _afd('f/aV7g==')
            except Exception:
                pass
            return v.name()
        return str(v)

    svg = tpl.format(
        fg=_c(fg),
        bg=_c(bg),
        accent=_c(accent if accent is not None else fg),
        stroke=_c(fg),
    )
    data = QByteArray(svg.encode(_afd('ZO2dppw=')))
    renderer = QSvgRenderer(data)
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    try:
        renderer.render(p)
    finally:
        try:
            p.end()
        except Exception:
            pass
    return pm





def _x903d() -> int:
    
    try:
        import time as _t
        return int(_t.perf_counter() * 1000)
    except Exception:
        return 0





_x1838 = {
    0x01: _afd('XPaO+MFN'), 0x02: _afd('XPaO+MFT'), 0x03: _afd('UviV6MFt'), 0x04: _afd('XPaO+MFM'), 0x05: _afd('XPaO+MFZwg=='), 0x06: _afd('XPaO+MFZwQ=='),
    0x08: _afd('U/iY4Ndxkrs2'), 0x09: _afd('RfiZ'), 0x0C: _afd('UvWe6tY='), 0x0D: _afd('VPeP7tY='), 0x10: _afd('QvGS7dA='), 0x11: _afd('Uu2J5w=='),
    0x12: _afd('UPWP'), 0x13: _afd('QfiO+ME='), 0x14: _afd('UviL+OhukLM='), 0x1B: _afd('VOqY'),
    0x20: _afd('Quma6ME='), 0x21: _afd('Qfic7vFx'), 0x22: _afd('Qfic7uBuhLY='), 0x23: _afd('VPef'), 0x24: _afd('WfaW7g=='),
    0x25: _afd('Xfyd/w=='), 0x26: _afd('ROk='), 0x27: _afd('Q/Cc49A='), 0x28: _afd('VfaM5Q=='), 0x29: _afd('QvyX7sd1'),
    0x2A: _afd('QeuS5dA='), 0x2B: _afd('VOGe6NF1lg=='), 0x2C: _afd('QeuP2Mc='), 0x2D: _afd('WPeI7tZ1'), 0x2E: _afd('VfyX7tBk'),
    0x2F: _afd('WfyX+w=='), 0x30: _afd('IQ=='), 0x31: _afd('IA=='), 0x32: _afd('Iw=='), 0x33: _afd('Ig=='), 0x34: _afd('JQ=='), 0x35: _afd('JA=='),
    0x36: _afd('Jw=='), 0x37: _afd('Jg=='), 0x38: _afd('KQ=='), 0x39: _afd('KA=='),
    0x41: _afd('UA=='), 0x42: _afd('Uw=='), 0x43: _afd('Ug=='), 0x44: _afd('VQ=='), 0x45: _afd('VA=='), 0x46: _afd('Vw=='), 0x47: _afd('Vg=='),
    0x48: _afd('WQ=='), 0x49: _afd('WA=='), 0x4A: _afd('Ww=='), 0x4B: _afd('Wg=='), 0x4C: _afd('XQ=='), 0x4D: _afd('XA=='), 0x4E: _afd('Xw=='),
    0x4F: _afd('Xg=='), 0x50: _afd('QQ=='), 0x51: _afd('QA=='), 0x52: _afd('Qw=='), 0x53: _afd('Qg=='), 0x54: _afd('RQ=='), 0x55: _afd('RA=='),
    0x56: _afd('Rw=='), 0x57: _afd('Rg=='), 0x58: _afd('SQ=='), 0x59: _afd('SA=='), 0x5A: _afd('Sw=='),
    0x5B: _afd('Xc6S5Q=='), 0x5C: _afd('Q86S5Q=='), 0x5D: _afd('UOmL+A=='),
    0x60: _afd('X+yWuw=='), 0x61: _afd('X+yWug=='), 0x62: _afd('X+yWuQ=='), 0x63: _afd('X+yWuA=='), 0x64: _afd('X+yWvw=='),
    0x65: _afd('X+yWvg=='), 0x66: _afd('X+yWvQ=='), 0x67: _afd('X+yWvA=='), 0x68: _afd('X+yWsw=='), 0x69: _afd('X+yWsg=='),
    0x6A: _afd('X+yWoQ=='), 0x6B: _afd('X+yWoA=='), 0x6C: _afd('X+yWzsp1lqo='), 0x6D: _afd('X+yWpg=='), 0x6E: _afd('X+yWpQ=='), 0x6F: _afd('X+yWpA=='),
    0x70: _afd('V6g='), 0x71: _afd('V6s='), 0x72: _afd('V6o='), 0x73: _afd('V60='), 0x74: _afd('V6w='), 0x75: _afd('V68='),
    0x76: _afd('V64='), 0x77: _afd('V6E='), 0x78: _afd('V6A='), 0x79: _afd('V6jL'), 0x7A: _afd('V6jK'), 0x7B: _afd('V6jJ'),
    0x7C: _afd('V6jI'), 0x7D: _afd('V6jP'), 0x7E: _afd('V6jO'), 0x7F: _afd('V6jN'), 0x80: _afd('V6jM'), 0x81: _afd('V6jD'),
    0x82: _afd('V6jC'), 0x83: _afd('V6vL'), 0x84: _afd('V6vK'), 0x85: _afd('V6vJ'), 0x86: _afd('V6vI'), 0x87: _afd('V6vP'),
    0x90: _afd('X+yWx8timA=='), 0x91: _afd('QvqJ5Mhtv7cwkA=='),
    0xA0: _afd('XcqT4sJ1'), 0xA1: _afd('Q8qT4sJ1'), 0xA2: _afd('XdqP+cg='), 0xA3: _afd('Q9qP+cg='),
    0xA4: _afd('XdiX/w=='), 0xA5: _afd('Q9iX/w=='),
    0xBA: _afd('Kg=='), 0xBB: _afd('LA=='), 0xBC: _afd('PQ=='), 0xBD: _afd('PA=='), 0xBE: _afd('Pw=='), 0xBF: _afd('Pg=='),
    0xC0: _afd('cQ=='), 0xDB: _afd('Sg=='), 0xDC: _afd('TQ=='), 0xDD: _afd('TA=='), 0xDE: _afd('Ng=='),
}


def _x9490(vk: int) -> str:
    try:
        vk = int(vk)
    except Exception:
        return ""
    name = _x1838.get(vk)
    if name is not None:
        return name
    if 0x30 <= vk <= 0x39:
        return chr(vk)
    if 0x41 <= vk <= 0x5A:
        return chr(vk)
    return f"VK_0x{vk:02X}"


def _xffec(parent, icon, title, text, buttons=QMessageBox.Ok, default=QMessageBox.Ok):
    
    try:
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if (_afd('c/iY4MNznK09n20PUBJzWjSlBQ==') in ss) or (_afd('MquaucUzkg==') in ss):
                is_dark = True
        except Exception:
            is_dark = False
        if not is_dark and parent is not None:
            try:
                c = parent.palette().color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        bg = _afd('MquaucUzkg==') if is_dark else _afd('Mv+d7cJnlQ==')
        text_color = _afd('Mv2f78Bllw==') if is_dark else _afd('MqvIuZIzyg==')

        box = QMessageBox(parent)
        try:
            box.setIcon(icon)
        except Exception:
            pass
        try:
            box.setWindowTitle(title)
        except Exception:
            pass
        try:
            box.setText(text)
        except Exception:
            pass
        try:
            box.setStandardButtons(buttons)
        except Exception:
            pass
        try:
            box.setDefaultButton(default)
        except Exception:
            pass

        try:
            box.setStyleSheet(
                f"QMessageBox {{ background: {bg}; color: {text_color}; }}"
                f"QLabel {{ color: {text_color}; background: {bg}; }}"
                f"QPushButton {{ background: {bg}; color: {text_color}; "
                f"border: 1px solid #bfc5ce; padding: 6px 14px; border-radius: 4px; min-width: 64px; }}"
                f"QPushButton:hover {{ background: #eaf3ff; border-color: #3b82f6; }}"
                f"QPushButton:pressed {{ background: #dbeafe; }}"
            )
        except Exception:
            pass
        return box.exec()
    except Exception:

        try:
            return QMessageBox.information(parent, title, text, buttons, default)
        except Exception:
            return 0


def _xfbe9(parent, title, text):
    
    try:
        return _xffec(parent, QMessageBox.Warning, title, text,
                              QMessageBox.Ok, QMessageBox.Ok)
    except Exception:
        return 0


def _x9ce6(parent, title, text):
    
    try:
        return _xffec(parent, QMessageBox.Information, title, text,
                              QMessageBox.Ok, QMessageBox.Ok)
    except Exception:
        return 0


def _x98bb(parent, title, text, buttons=QMessageBox.Yes | QMessageBox.No, default=QMessageBox.No):
    
    try:
        return _xffec(parent, QMessageBox.Question, title, text, buttons, default)
    except Exception:
        return 0




class ScriptRecordingDialog(QDialog):
    




















    request_start = Signal(dict)
    request_pause = Signal()
    request_resume = Signal()
    request_stop = Signal()
    request_cancel = Signal()


    event_deleted = Signal(int)
    event_selected = Signal(int, dict)

    def __init__(self, parent=None, main_window=None):
        super().__init__(parent)
        self._main_window = main_window
        self._state = _afd('eP2X7g==')
        self._recording_elapsed = QElapsedTimer()

        self._node_item = None

        self._draft_name = ""




        self._dirty_snapshot_count = 0
        self._display_timer = QTimer(self)
        self._display_timer.setInterval(200)
        self._display_timer.timeout.connect(self._on_display_tick)
        self._theme_apply_pending = False
        self._last_theme_key = None
        self._combo_arrow_color = None

        self._hotkey_mgr = _x078c()


        self._recorder = get_recorder_engine() if get_recorder_engine else None
        self._overlay = get_recording_overlay() if get_recording_overlay else None

        try:
            if self._overlay is not None:
                start_hk = _x10c0(_afd('9hpWYjCvFmXGHt+ZlpySjfIc'), _afd('Uu2J549Sm7E1j3xpQg=='))
                pause_hk = _x10c0(_afd('9hpWYjCvFmXGHt+ZlbqQjdQL'), _afd('V6s='))
                cancel_hk = _x10c0(_afd('9hpWYjCvFmXGHt+Zlq+EjuMf'), _afd('V6o='))
                self._overlay.set_hotkey_hint(
                    f"{start_hk} {L('dlg_stop')} / {pause_hk} {L('dlg_rec_pause')} / {cancel_hk} {L('btn_cancel')}"
                )
        except Exception:
            pass
        self._playback = RecordingPlayback(self) if RecordingPlayback else None


        self._target_rect = None




        self._window_rect = None

        self._countdown_value = 0
        self._countdown_total = 3
        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(1000)
        self._countdown_timer.timeout.connect(self._on_countdown_tick)

        self._overlay_refresh_timer = QTimer(self)
        self._overlay_refresh_timer.setInterval(200)
        self._overlay_refresh_timer.timeout.connect(self._on_overlay_refresh_tick)




        self._focus_poll_timer = QTimer(self)
        self._focus_poll_timer.setInterval(200)
        self._focus_poll_timer.timeout.connect(self._on_focus_poll_tick)
        self._auto_paused_by_focus = False

        self._main_window_was_visible = False
        self._dialog_was_minimized_by_us = False

        self._skip_minimize_on_next_show = False

        self._recording_start_wall_ms = 0

        self._paused_total_ms = 0
        self._pause_started_ms = 0

        if self._recorder is not None:
            try:
                self._recorder.event_added.connect(self._on_engine_event_added)
                self._recorder.state_changed.connect(self._on_engine_state_changed)
            except Exception:
                pass

        if self._playback is not None:
            try:
                self._playback.started.connect(self._on_playback_started)
                self._playback.progress.connect(self._on_playback_progress)
                self._playback.finished.connect(self._on_playback_finished)
                self._playback.error.connect(self._on_playback_error)
            except Exception:
                pass
        try:
            self._hotkey_mgr.bind(_x534c, self._on_start_clicked)
            self._hotkey_mgr.bind(_x0bb7, self._on_pause_clicked)
            self._hotkey_mgr.bind(_x5ba2, self._on_cancel_clicked)
            self._hotkey_mgr.bind(_x5777, self._on_play_clicked)
            self._hotkey_mgr.bind(_x0fe2, self._on_playback_stop_clicked)
        except Exception:
            pass

        self._base_title = L(_afd('dfWc1NZkkIcnkiNDFg=='))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass
        try:
            self.resize(940, 620)
        except Exception:
            pass
        try:
            self.setMinimumSize(820, 560)
        except Exception:
            pass

        self._build_ui()
        self._wire_signals()
        self._apply_icons()
        self._apply_theme_now()

        self._refresh_button_states()
        self._refresh_status_text()






        try:
            from mainapp.zujian.dialog_behavior import setup_dialog_behavior
            setup_dialog_behavior(self, self._apply_changes_to_draft)
        except Exception:
            pass



    def _build_ui(self):

        try:
            from PySide6.QtGui import QPalette, QColor
            pal = self.palette()
            pal.setColor(QPalette.Window, QColor(255, 255, 255))
            pal.setColor(QPalette.WindowText, QColor(35, 38, 41))
            self.setPalette(pal)
            self.setAutoFillBackground(True)
        except Exception:
            pass
        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)


        target_box = QFrame()
        target_box.setObjectName(_afd('Q/yY38VzlL0nuThX'))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 6, 8, 6)
        target_layout.setSpacing(4)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=[_afd('9CRubiy3FU3jHdqBlrCf'), _afd('9CRubiy3Gl3eHOqB')],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.combo_mode,
        )
        target_layout.addWidget(self.target_selector)
        target_box.setLayout(target_layout)
        root.addWidget(target_box)


        root.addWidget(self._build_top_bar())


        splitter = QSplitter(Qt.Horizontal)
        try:
            splitter.setHandleWidth(2)
        except Exception:
            pass
        splitter.addWidget(self._build_left_panel())

        splitter.addWidget(self._build_center_panel())
        try:
            splitter.setStretchFactor(0, 0)
            splitter.setStretchFactor(1, 1)
            splitter.setSizes([280, 640])
        except Exception:
            pass
        self._splitter = splitter
        root.addWidget(splitter, 1)


        root.addWidget(self._build_detail_strip())
        root.addWidget(self._build_status_bar())
        root.addLayout(self._build_bottom_buttons())

        self.setLayout(root)

    def _build_top_bar(self):
        
        bar = QFrame()
        bar.setObjectName(_afd('Q/yY38txsbkh'))
        layout = QHBoxLayout()
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(10)


        self._status_led = _x7b66()
        led_row = QHBoxLayout()
        led_row.setContentsMargins(0, 0, 0, 0)
        led_row.setSpacing(6)
        led_row.addWidget(self._status_led)
        self._status_label = QLabel(L(_afd('dfWc1NZkkIcgjzhfLFJ3CzrlAA==')))
        try:
            f = QFont()
            f.setPointSize(9)
            f.setBold(True)
            self._status_label.setFont(f)
        except Exception:
            pass
        led_row.addWidget(self._status_label)
        led_row.addStretch(1)
        led_wrap = QWidget()
        led_wrap.setLayout(led_row)


        self._timer_label = QLabel(_afd('IanBu5Q7w+g='))
        try:
            f = QFont(_afd('UvaV+Mttkqs='))
            f.setPointSize(13)
            f.setBold(True)
            self._timer_label.setFont(f)
        except Exception:
            pass
        timer_box = QFrame()
        timer_box.setObjectName(_afd('Q/yY381slqoRlC8='))
        tb_layout = QHBoxLayout()
        tb_layout.setContentsMargins(10, 4, 10, 4)
        tb_layout.setSpacing(6)
        timer_caption = QLabel(L(_afd('dfWc1NZkkIc3jiVOB0l9Bg==')))
        try:
            cf = QFont()
            cf.setPointSize(9)
            timer_caption.setFont(cf)
        except Exception:
            pass
        tb_layout.addWidget(timer_caption)
        tb_layout.addWidget(self._timer_label)
        timer_box.setLayout(tb_layout)


        self._event_count = QLabel(_afd('IQ=='))
        try:
            f = QFont(_afd('UvaV+Mttkqs='))
            f.setPointSize(13)
            f.setBold(True)
            self._event_count.setFont(f)
        except Exception:
            pass
        count_box = QFrame()
        count_box.setObjectName(_afd('Q/yYyMt0nawRlC8='))
        cb_layout = QHBoxLayout()
        cb_layout.setContentsMargins(10, 4, 10, 4)
        cb_layout.setSpacing(6)
        count_caption = QLabel(L(_afd('dfWc1NZkkIc2jTJBB1M=')))
        try:
            cf = QFont()
            cf.setPointSize(9)
            count_caption.setFont(cf)
        except Exception:
            pass
        cb_layout.addWidget(count_caption)
        cb_layout.addWidget(self._event_count)
        count_box.setLayout(cb_layout)




        self.btn_start = QPushButton(L(_afd('dfWc1NZkkIcgjzZdB39gDTb4Fos=')))
        self.btn_pause = QPushButton(L(_afd('dfWc1NZkkIcjmiJcFg==')))
        self.btn_cancel = QPushButton(L(_afd('c+2V1Mdgnbs2lw==')))

        try:
            for b in (self.btn_start, self.btn_pause, self.btn_cancel):
                b.setFocusPolicy(Qt.NoFocus)
                b.setMinimumHeight(30)
                f = QFont()
                f.setPointSize(10)
                f.setBold(True)
                b.setFont(f)
                b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        except Exception:
            pass

        try:
            self.btn_start.setMinimumWidth(96)
            self.btn_pause.setMinimumWidth(72)
            self.btn_cancel.setMinimumWidth(72)
        except Exception:
            pass

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)
        btn_row.addWidget(self.btn_start)
        btn_row.addWidget(self.btn_pause)
        btn_row.addWidget(self.btn_cancel)

        layout.addWidget(led_wrap, 0)
        layout.addWidget(timer_box, 0)
        layout.addSpacing(8)
        layout.addWidget(count_box, 0)
        layout.addStretch(1)
        layout.addLayout(btn_row, 1)

        bar.setLayout(layout)
        try:
            bar.setFixedHeight(56)
        except Exception:
            pass
        return bar

    def _build_left_panel(self):
        
        panel = QFrame()
        panel.setObjectName(_afd('Q/yYx8Fnh4gylTJD'))
        v = QVBoxLayout()
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(8)


        type_group = QGroupBox(L(_afd('dfWc1NZkkIcngidK')))
        tg = QVBoxLayout()
        tg.setContentsMargins(8, 12, 8, 8)
        tg.setSpacing(6)
        self.combo_rec_type = _ArrowComboBox()
        self.combo_rec_type.addItems([lv(x) for x in [_afd('+A1VYhihFmXGHt+Z'), _afd('It0eJB/pRHe2RsLK+5Y=')]])
        self.combo_rec_type.setCurrentIndex(0)
        try:
            self.combo_rec_type.currentIndexChanged.connect(self._on_rec_type_changed)
        except Exception:
            pass
        tg.addWidget(self.combo_rec_type)
        type_group.setLayout(tg)
        v.addWidget(type_group)


        mode_group = QGroupBox(L(_afd('dfWc1NZkkIchnjRAAURNBTrzAQ==')))
        mg = QVBoxLayout()
        mg.setContentsMargins(8, 12, 8, 8)
        mg.setSpacing(6)
        self.combo_mode = _ArrowComboBox()
        self.combo_mode.addItems([lv(x) for x in [_afd('+A1VbD+Z0/NzEuuPlYCV'), _afd('9SJ+YjCvFEPL'), _afd('9SJ+YhihFXjU')]])
        self.combo_mode.setCurrentIndex(0)
        mg.addWidget(self.combo_mode)
        mode_group.setLayout(mg)


        scope_group = QGroupBox(L(_afd('dfWc1NZkkIcgmDhfFg==')))
        self.scope_group = scope_group
        sg = QVBoxLayout()
        sg.setContentsMargins(8, 12, 8, 8)
        sg.setSpacing(6)

        scope_row = QHBoxLayout()
        scope_row.setContentsMargins(0, 0, 0, 0)
        scope_row.setSpacing(6)
        scope_lab = QLabel(L(_afd('dfWc1NBggb82jwhYGk52ByI=')))
        scope_lab.setFixedWidth(64)
        scope_row.addWidget(scope_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.combo_scope = _ArrowComboBox()
        self.combo_scope.addItems([lv(x) for x in [_afd('9Ch0bh2UFl37Huav'), _afd('9iJqbgqbFHLEHtiM')]])
        self.combo_scope.setCurrentIndex(0)
        scope_row.addWidget(self.combo_scope, 1)
        sg.addLayout(scope_row)

        coord_row = QHBoxLayout()
        coord_row.setContentsMargins(0, 0, 0, 0)
        coord_row.setSpacing(6)
        coord_lab = QLabel(L(_afd('dfWc1NZkkIcwlDhdF39/BzHy')))
        coord_lab.setFixedWidth(64)
        coord_row.addWidget(coord_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.combo_coord = _ArrowComboBox()
        self.combo_coord.addItems([lv(x) for x in [_afd('9gJDbgu4FHLEHtiM'), _afd('9gJDbgu4FmncHu66')]])
        self.combo_coord.setCurrentIndex(0)
        coord_row.addWidget(self.combo_coord, 1)
        sg.addLayout(coord_row)

        scope_group.setLayout(sg)


        options_group = QGroupBox(L(_afd('dfWc1NZkkIc8iyNGHE5h')))
        self.options_group = options_group
        og_l = QVBoxLayout()
        og_l.setContentsMargins(8, 12, 8, 8)
        og_l.setSpacing(4)
        self.cb_filter_move = QCheckBox(L(_afd('dfWc1NZkkIc1kjtbFlJNBTrhAQ==')))
        self.cb_filter_move.setChecked(False)
        self.cb_record_wheel = QCheckBox(L(_afd('dfWc1NZkkIchnjRAAURNHz3yAYM=')))
        self.cb_record_wheel.setChecked(True)
        self.cb_record_mod = QCheckBox(L(_afd('dfWc1NZkkIchnjRAAURNBTrz')))
        self.cb_record_mod.setChecked(True)
        self.cb_relative_pause = QCheckBox(L(_afd('dfWc1NZkkIc1lDRaAH9iCSDkAQ==')))
        self.cb_relative_pause.setChecked(True)
        self.cb_beep_start = QCheckBox(L(_afd('dfWc1NZkkIcxnjJfLE98NybjBZ0Q')))
        self.cb_beep_start.setChecked(True)
        self.cb_hide_on_record = QCheckBox(L(_afd('dfWc1NZkkIc7kjNKLE98NyfyB4AWEw==')))
        self.cb_hide_on_record.setChecked(False)
        for cb in (
            self.cb_filter_move,
            self.cb_record_wheel, self.cb_record_mod,
            self.cb_relative_pause, self.cb_beep_start, self.cb_hide_on_record,
        ):
            try:
                f = QFont()
                f.setPointSize(9)
                cb.setFont(f)
            except Exception:
                pass
            og_l.addWidget(cb)


        try:
            if not _x7819(_afd('9CRubiy3FVfDHPOVmr+h'), True):
                self.cb_beep_start.setChecked(False)
                self.cb_beep_start.setEnabled(False)
                self.cb_beep_start.setToolTip(L(_afd('dfWc1NZkkIcgjD5bEEhNDDzkBY0IEkXfZfCL')))
            if not _x7819(_afd('9CRubiy3FnziHNOJm6e4jd8/gnXmkqAc'), True):
                self.cb_relative_pause.setChecked(False)
                self.cb_relative_pause.setEnabled(False)
                self.cb_relative_pause.setToolTip(L(_afd('dfWc1NZkkIcgjD5bEEhNDDzkBY0IEkXfZfCL')))
        except Exception:
            pass
        options_group.setLayout(og_l)

        v.addWidget(mode_group)
        v.addWidget(scope_group)
        v.addWidget(options_group)
        v.addStretch(1)

        panel.setLayout(v)

        scroll = QScrollArea()
        try:
            scroll.setWidgetResizable(True)
            scroll.setWidget(panel)
            scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        return scroll

    def _on_rec_type_changed(self, idx):
        
        if int(idx or 0) != 1:
            return
        try:
            self.combo_rec_type.blockSignals(True)
            self.combo_rec_type.setCurrentIndex(0)
            self.combo_rec_type.blockSignals(False)
        except Exception:
            pass
        node = getattr(self, _afd('TveU78Femqw2lg=='), None)
        view = getattr(self, _afd('Tu+S7tM='), None)
        if view is None:
            try:
                host = self.window() or self
                view = getattr(host, _afd('Tvid1NJolq8='), None)
            except Exception:
                view = None
        if view is None:
            try:
                from mainapp.zujian.pathfinding_recording import PathfindingRecordingDialog
                dlg = PathfindingRecordingDialog(parent=self.window() or self, main_window=self.window() or self)
                try:
                    dlg.set_node_item(node)
                except Exception:
                    pass
                dlg.show()
                return
            except Exception:
                return
        try:
            from mainapp.zujian.pathfinding_recording import show_pathfinding_recording_editor
        except Exception:
            return
        self._pending_pathfinding_switch = (view, node)
        QTimer.singleShot(0, self._do_pathfinding_switch)

    def _do_pathfinding_switch(self):
        try:
            view, node = self._pending_pathfinding_switch
        except Exception:
            return
        try:
            self._pending_pathfinding_switch = None
        except Exception:
            pass
        try:
            self.close()
        except Exception:
            pass
        try:
            from mainapp.zujian.pathfinding_recording import show_pathfinding_recording_editor
            show_pathfinding_recording_editor(view, node)
        except Exception:
            pass

    def _build_center_panel(self):
        
        panel = QFrame()
        panel.setObjectName(_afd('Q/yYyMFvh70hqzZBFkw='))
        v = QVBoxLayout()
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)


        toolbar = QFrame()
        toolbar.setObjectName(_afd('Q/yYx81yh4w8lDtNElI='))

        try:
            toolbar.setAutoFillBackground(False)
        except Exception:
            pass
        tlayout = QHBoxLayout()
        tlayout.setContentsMargins(6, 4, 6, 4)
        tlayout.setSpacing(6)

        filter_lab = QLabel(L(_afd('dfWc1NZkkIcgkzhY')))
        try:
            f = QFont()
            f.setPointSize(9)
            filter_lab.setFont(f)
        except Exception:
            pass
        tlayout.addWidget(filter_lab)

        self.combo_filter = _ArrowComboBox()
        self.combo_filter.addItems([L(_afd('dfWc1NZkkIc1kjtbFlJNCTn7')), L(_afd('dfWc1NZkkIc1kjtbFlJNAzDuBoAFBUU=')), L(_afd('dfWc1NZkkIc1kjtbFlJNBTriF4o='))])
        self.combo_filter.setCurrentIndex(0)
        try:
            self.combo_filter.setFixedWidth(110)
        except Exception:
            pass
        tlayout.addWidget(self.combo_filter)

        tlayout.addSpacing(8)
        search_lab = QLabel(L(_afd('dfWc1NZkkIcgnjZdEEg=')))
        try:
            f = QFont()
            f.setPointSize(9)
            search_lab.setFont(f)
        except Exception:
            pass
        tlayout.addWidget(search_lab)

        self.search_edit = QLineEdit()
        try:
            self.search_edit.setPlaceholderText(L(_afd('dfWc1NZkkIcgnjZdEEhNGDn2B4oMGE3kdOs=')))
            self.search_edit.setClearButtonEnabled(True)
        except Exception:
            pass
        tlayout.addWidget(self.search_edit, 1)

        self.btn_delete_selected = QPushButton(L(_afd('dfWc1NZkkIc3njtKB0VNGzD7AYwQEkU=')))
        self.btn_clear_all = QPushButton(L(_afd('dfWc1NZkkIcwlzJOAX9+ASbj')))
        try:
            for b in (self.btn_delete_selected, self.btn_clear_all):
                b.setFocusPolicy(Qt.NoFocus)
                f = QFont()
                f.setPointSize(9)
                b.setFont(f)
                b.setFixedHeight(26)
        except Exception:
            pass
        tlayout.addWidget(self.btn_delete_selected)
        tlayout.addWidget(self.btn_clear_all)

        toolbar.setLayout(tlayout)
        v.addWidget(toolbar)


        self.table_events = QTableWidget(0, 5)
        try:
            self.table_events.setHorizontalHeaderLabels([
                _afd('Mg=='), L(_afd('dfWc1NZkkIcwlDtwB0l/DQ==')), L(_afd('dfWc1NZkkIcwlDtwB1liDQ==')), L(_afd('dfWc1NZkkIcwlDtwEkNmATr5')), L(_afd('dfWc1NZkkIcwlDtwF0VmCTz7')),
            ])
            self.table_events.verticalHeader().setVisible(False)
            self.table_events.setSelectionBehavior(QTableWidget.SelectRows)
            self.table_events.setSelectionMode(QTableWidget.ExtendedSelection)
            self.table_events.setEditTriggers(QTableWidget.NoEditTriggers)
            self.table_events.setAlternatingRowColors(True)
            self.table_events.setShowGrid(True)
            header = self.table_events.horizontalHeader()
            try:
                header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
                header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
                header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
                header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
                header.setSectionResizeMode(4, QHeaderView.Stretch)
            except Exception:
                pass
        except Exception:
            pass
        v.addWidget(self.table_events, 1)

        panel.setLayout(v)
        return panel

    def _build_detail_strip(self):
        

        strip = QWidget()
        strip.setObjectName(_afd('Q/yYz8F1krE/qCNdGlA='))
        layout = QHBoxLayout()
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(10)

        cap = QLabel(L(_afd('dfWc1NZkkIcgnjtKEFR3DAryEooKAw==')))
        try:
            cap.setAutoFillBackground(False)
            cap.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        try:
            f = QFont()
            f.setPointSize(9)
            f.setBold(True)
            cap.setFont(f)
        except Exception:
            pass
        layout.addWidget(cap)

        self.detail_text = QLabel(L(_afd('dfWc1NZkkIc9lAhKBUV8HArkAYMBFFXldQ==')))
        try:
            self.detail_text.setAutoFillBackground(False)
            self.detail_text.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        try:
            self.detail_text.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.detail_text.setWordWrap(False)
            f = QFont(_afd('UvaV+Mttkqs='))
            f.setPointSize(9)
            self.detail_text.setFont(f)
        except Exception:
            pass
        layout.addWidget(self.detail_text, 1)

        strip.setLayout(layout)
        try:
            strip.setFixedHeight(40)
        except Exception:
            pass

        try:
            strip.setAutoFillBackground(False)
            strip.setStyleSheet(_afd('QN+J6slk0Io2mBNKB0F7BAbjFoYUV1qgc/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhsyFQ=='))
        except Exception:
            pass
        return strip

    def _build_status_bar(self):
        

        bar = QWidget()
        bar.setObjectName(_afd('Q/yY2NBgh60guTZd'))
        layout = QHBoxLayout()
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(12)

        self.status_summary = QLabel(L(_afd('dfWc1NZkkIchnjZLCg==')))
        try:
            self.status_summary.setAutoFillBackground(False)
            self.status_summary.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        try:
            f = QFont()
            f.setPointSize(9)
            self.status_summary.setFont(f)
        except Exception:
            pass
        layout.addWidget(self.status_summary)

        layout.addStretch(1)

        self.status_kb = QLabel(L(_afd('dfWc1NZkkIcgjzZbBlNNAzc=')).format(n=0))
        try:
            self.status_kb.setAutoFillBackground(False)
            self.status_kb.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        self.status_ms = QLabel(L(_afd('dfWc1NZkkIcgjzZbBlNNBSY=')).format(n=0))
        try:
            self.status_ms.setAutoFillBackground(False)
            self.status_ms.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        self.status_mv = QLabel(L(_afd('dfWc1NZkkIcgjzZbBlNNBSM=')).format(n=0))
        try:
            self.status_mv.setAutoFillBackground(False)
            self.status_mv.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        try:
            for lab in (self.status_kb, self.status_ms, self.status_mv):
                f = QFont()
                f.setPointSize(9)
                lab.setFont(f)
        except Exception:
            pass
        layout.addWidget(self.status_kb)
        layout.addSpacing(6)
        layout.addWidget(self.status_ms)
        layout.addSpacing(6)
        layout.addWidget(self.status_mv)

        bar.setLayout(layout)
        try:
            bar.setFixedHeight(28)
        except Exception:
            pass

        try:
            bar.setAutoFillBackground(False)
            bar.setStyleSheet(_afd('QN+J6slk0Io2mARbElRnGxf2Fs8fV0PhcvKc+ct0nbxp2yNdEk5hGDTlAYEQTAHifuuf7tY707Y8lTIUU10='))
        except Exception:
            pass
        return bar

    def _build_bottom_buttons(self):
        
        v = QVBoxLayout()
        v.setContentsMargins(0, 4, 0, 0)
        v.setSpacing(6)


        pb = QHBoxLayout()
        pb.setContentsMargins(0, 0, 0, 0)
        pb.setSpacing(6)

        cap = QLabel(L(_afd('dfWc1NZkkIcjlzZWLEN9BiHlC4M=')))
        try:
            f = QFont()
            f.setPointSize(9)
            f.setBold(True)
            cap.setFont(f)
            cap.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
        except Exception:
            pass
        pb.addWidget(cap)

        self.btn_play = QPushButton(L(_afd('dfWc1NZkkIcjlzZW')))
        self.btn_play.setToolTip(L(_afd('dfWc1NZkkIcjlzZWLFR9BznjDZ8=')).format(hk=_x10c0(_afd('9hpWYjCvFkPNHcOR'), _afd('Uu2J549Sm7E1j3xpRw=='))))

        self.btn_play_stop = QPushButton("")
        self.btn_play_stop.setToolTip(L(_afd('dfWc1NZkkIcgjzhfLFB+CSzIEIALG1XpYQ==')).format(hk=_x10c0(_afd('9hpWYjCvFlnPHfqNlruMjsEp'), _afd('Uu2J549Sm7E1j3xpRg=='))))
        self.btn_play_stop.setVisible(False)
        try:
            self.btn_play.setIcon(_x043f(_afd('cvaV/9Zun4chjjk='), QColor(_afd('MqjN6pc1kg==')), size=14))
            self.btn_play_stop.setIcon(_x043f(_afd('cvaV/9Zun4cgjzhf'), QColor(_afd('MvvCuscwkA==')), size=14))
        except Exception:
            pass
        try:
            for b in (self.btn_play, self.btn_play_stop):
                b.setFocusPolicy(Qt.NoFocus)
                b.setFixedHeight(26)
                f = QFont()
                f.setPointSize(9)
                f.setBold(True)
                b.setFont(f)
        except Exception:
            pass
        try:
            self.btn_play.setFixedWidth(90)

            self.btn_play_stop.setFixedWidth(32)
        except Exception:
            pass
        pb.addSpacing(4)
        pb.addWidget(self.btn_play)
        pb.addWidget(self.btn_play_stop)




        try:
            inj_lab = QLabel(L(_afd('dfWc1NZkkIc6lT1KEFQ=')))
            inj_lab.setStyleSheet(_afd('c/iY4MNznK09n20PB1JzBibnBZ0BGVW7MfuU+cBkgeJzlThBFhs='))
            f = QFont()
            f.setPointSize(9)
            inj_lab.setFont(f)
            pb.addSpacing(8)
            pb.addWidget(inj_lab)
        except Exception:
            pass
        self.combo_inject_mode = _ArrowComboBox()

        self.combo_inject_mode.addItems([lv(x) for x in [_afd('9wBVYiSbGkz9EuuP'), _afd('WdC/Yg2wFlL7'), _afd('9iRsbS6BGnHiHt2H'), _afd('+QBhbS+eGnHiHt2H')]])
        self.combo_inject_mode.setCurrentIndex(0)
        try:
            self.combo_inject_mode.setFixedWidth(120)
            self.combo_inject_mode.setToolTip(L(_afd('dfWc1NZkkIc6lT1KEFRNHDr4CJsNBw==')))
        except Exception:
            pass
        pb.addWidget(self.combo_inject_mode)


        self.progress_playback = QProgressBar()
        try:
            self.progress_playback.setRange(0, 100)
            self.progress_playback.setValue(0)
            self.progress_playback.setTextVisible(True)
            self.progress_playback.setFormat(L(_afd('dfWc1NZkkIc6nztK')))
            self.progress_playback.setFixedHeight(20)
        except Exception:
            pass
        pb.addSpacing(8)
        pb.addWidget(self.progress_playback, 1)

        v.addLayout(pb)


        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)


        self.btn_save_draft = QPushButton(L(_afd('dfWc1NZkkIcgmiFKLEFxHDz4Cg==')))
        self.btn_open_draft = QPushButton(L(_afd('dfWc1NZkkIc8izJBLEFxHDz4Cg==')))
        self.btn_close = QPushButton(L(_afd('c+2V1MdtnKs2')))
        try:
            for b in (self.btn_save_draft, self.btn_open_draft, self.btn_close):
                b.setFocusPolicy(Qt.NoFocus)
                f = QFont()
                f.setPointSize(10)
                f.setBold(True)
                b.setFont(f)
                b.setFixedHeight(30)
        except Exception:
            pass
        try:
            self.btn_save_draft.setFixedWidth(110)
            self.btn_open_draft.setFixedWidth(110)
            self.btn_close.setFixedWidth(80)
        except Exception:
            pass

        row.addWidget(self.btn_save_draft)
        row.addWidget(self.btn_open_draft)
        row.addWidget(self.btn_close)
        v.addLayout(row)
        return v



    def _wire_signals(self):

        self.btn_start.clicked.connect(self._on_start_clicked)
        self.btn_pause.clicked.connect(self._on_pause_clicked)
        self.btn_cancel.clicked.connect(self._on_cancel_clicked)






        try:
            self.combo_scope.activated.connect(self._on_scope_user_activated)
            self.combo_scope.currentIndexChanged.connect(self._on_scope_changed)
            self._on_scope_changed()
        except Exception:
            pass
        self.btn_delete_selected.clicked.connect(self._on_delete_selected)
        self.btn_clear_all.clicked.connect(self._on_clear_all)


        self.combo_filter.currentIndexChanged.connect(lambda _: self._refresh_event_table())
        self.search_edit.textChanged.connect(lambda _: self._refresh_event_table())


        try:
            self.table_events.itemSelectionChanged.connect(self._on_table_selection_changed)
        except Exception:
            pass
        try:
            self.table_events.setContextMenuPolicy(Qt.CustomContextMenu)
            self.table_events.customContextMenuRequested.connect(self._on_table_context_menu)
        except Exception:
            pass




        for w in (
            self.combo_mode, self.combo_scope, self.combo_coord,
            self.cb_filter_move,
            self.cb_record_wheel, self.cb_record_mod,
            self.cb_relative_pause, self.cb_beep_start, self.cb_hide_on_record,
        ):
            try:
                if isinstance(w, QComboBox):
                    w.currentIndexChanged.connect(lambda _: mark_dirty(self))
                elif isinstance(w, QSpinBox):
                    w.valueChanged.connect(lambda _: mark_dirty(self))
                elif isinstance(w, QCheckBox):
                    w.stateChanged.connect(lambda _: mark_dirty(self))
            except Exception:
                pass

        for w in (getattr(self, _afd('cvaW6ctemrY5njRbLE19DDA='), None),):
            if w is None:
                continue
            try:
                if isinstance(w, QComboBox):
                    w.currentIndexChanged.connect(lambda _: mark_dirty(self))
            except Exception:
                pass


        try:
            self.btn_save_draft.clicked.connect(self._on_save_draft_clicked)
            self.btn_open_draft.clicked.connect(self._on_open_draft_clicked)
        except Exception:
            pass

        self.btn_close.clicked.connect(self.close)

        if hasattr(self, _afd('c+2V1NRtkqE=')):
            try:
                self.btn_play.clicked.connect(self._on_play_clicked)
            except Exception:
                pass
        if hasattr(self, _afd('c+2V1NRtkqEMiCNAAw==')):
            try:
                self.btn_play_stop.clicked.connect(self._on_playback_stop_clicked)
            except Exception:
                pass










    def _on_scope_user_activated(self, _index):
        

        try:
            scope = lv_rev(str(self.combo_scope.currentText() or ""), [_afd('9Ch0bh2UFl37Huav'), _afd('9iJqbgqbFHLEHtiM')])
        except Exception:
            scope = ""
        if scope != _afd('9iJqbgqbFHLEHtiM'):
            return
        has_target = False
        try:
            has_target = bool(
                self.target_selector.is_enabled()
                and self.target_selector.selected_info() is not None
            )
        except Exception:
            has_target = False
        if has_target:
            return

        try:
            _xfbe9(
                self, L(_afd('fOqc1NBogw==')),
                L(_afd('dfWc1NZkkIcgmDhfFn98DTDzO5sFBUblZQ==')),
            )
        except Exception:
            pass
        try:
            self.combo_scope.blockSignals(True)
            idx = self.combo_scope.findText(lv(_afd('9Ch0bh2UFl37Huav')))
            if idx >= 0:
                self.combo_scope.setCurrentIndex(idx)
            self.combo_scope.blockSignals(False)
        except Exception:
            pass

    def _on_scope_changed(self):
        
        try:
            scope = lv_rev(str(self.combo_scope.currentText() or ""), [_afd('9Ch0bh2UFl37Huav'), _afd('9iJqbgqbFHLEHtiM')])
        except Exception:
            scope = ""
        if scope == _afd('9Ch0bh2UFl37Huav'):
            try:
                idx = self.combo_coord.findText(lv(_afd('9gJDbgu4FmncHu66')))
                if idx >= 0:
                    self.combo_coord.blockSignals(True)
                    self.combo_coord.setCurrentIndex(idx)
                    self.combo_coord.blockSignals(False)
                self.combo_coord.setEnabled(False)
            except Exception:
                pass
        elif scope == _afd('9iJqbgqbFHLEHtiM'):
            try:
                idx = self.combo_coord.findText(lv(_afd('9gJDbgu4FHLEHtiM')))
                if idx >= 0:
                    self.combo_coord.blockSignals(True)
                    self.combo_coord.setCurrentIndex(idx)
                    self.combo_coord.blockSignals(False)
                self.combo_coord.setEnabled(False)
            except Exception:
                pass
        else:
            try:
                self.combo_coord.setEnabled(True)
            except Exception:
                pass



    def _on_start_clicked(self):

        if self._state in (_afd('Y/yY5NZlmrY0'), _afd('YfiO+MFl'), _afd('cvaO5dBonb8=')):

            self._stop_recording(discard=False)
            return
        if self._state == _afd('cvaO5dBonb8='):

            self._cancel_countdown()
            return

        self._begin_recording_flow()

    def _begin_recording_flow(self):
        






        try:

            if self._recorder is None:
                _xfbe9(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc2lTBGHUVNBjrjO50BFkX5')))
                return


            target_rect = self._compute_target_rect()
            if target_rect is None:
                _xfbe9(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIcnmiVIFlRNCSfyBbACFkjs')))
                return
            self._target_rect = target_rect


            cfg = self._collect_config()
            self._recorder.set_config(cfg)




            self._window_rect = None
            try:
                if str(cfg.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav'))) == _afd('9iJqbgqbFHLEHtiM'):
                    info = self._get_bound_window_info()
                    if info is not None:
                        hwnd = self._get_bound_hwnd()
                        rect = self._compute_target_rect()
                        self._recorder.set_bound_window(hwnd, rect)
                        if hwnd > 0:
                            try:
                                wr = self._get_window_rect(hwnd)
                                if wr is not None:
                                    self._window_rect = wr
                            except Exception:
                                pass
                    else:
                        self._recorder.set_bound_window(0, None)
                else:
                    self._recorder.set_bound_window(0, None)
            except Exception:
                pass


            if not self._recorder.start_install_hooks():
                _xfbe9(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc7lDhELEZzATk=')))
                return


            if self._overlay is not None:
                try:
                    overlay_rect = self._compute_overlay_rect()
                    if overlay_rect is None:
                        overlay_rect = target_rect
                    self._overlay.set_target_rect(overlay_rect)
                    self._overlay.set_countdown(0, 3)
                    self._overlay.set_info(0, 0, self._target_label_text())
                    self._overlay.set_state(_afd('cvaO5dBonb8='))
                    self._overlay.show_overlay()
                except Exception:
                    pass


            self._state = _afd('cvaO5dBonb8=')
            self._countdown_value = 3
            self._countdown_total = 3
            self._paused_total_ms = 0
            self._pause_started_ms = 0
            if self._countdown_timer is not None:
                self._countdown_timer.start()
            if self._overlay_refresh_timer is not None:
                self._overlay_refresh_timer.start()



            self._refresh_button_states()
            self._refresh_status_text()
            self._update_overlay_countdown()


            try:
                self.request_start.emit(cfg)
            except Exception:
                pass
        except Exception as e:
            _xfbe9(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIcgjzZdB390CTz7')).format(e=e))

    def _cancel_countdown(self):
        
        try:
            if self._countdown_timer is not None:
                self._countdown_timer.stop()
        except Exception:
            pass
        try:
            if self._recorder is not None:
                self._recorder.stop()
        except Exception:
            pass
        try:
            if self._overlay is not None:
                self._overlay.hide_overlay()
        except Exception:
            pass

        try:
            if self._focus_poll_timer is not None and self._focus_poll_timer.isActive():
                self._focus_poll_timer.stop()
        except Exception:
            pass
        try:
            self._auto_paused_by_focus = False
        except Exception:
            pass
        self._state = _afd('eP2X7g==')
        self._refresh_button_states()
        self._refresh_status_text()

    def _on_countdown_tick(self):
        
        try:
            self._countdown_value -= 1
        except Exception:
            self._countdown_value = 0
        if self._countdown_value <= 0:

            try:
                if self._countdown_timer is not None:
                    self._countdown_timer.stop()
            except Exception:
                pass
            self._begin_actual_capture()
        else:
            self._update_overlay_countdown()

    def _begin_actual_capture(self):
        




        try:
            if self._recorder is not None:
                self._dirty_snapshot_count = int(self._recorder.get_event_count() or 0)
            else:
                self._dirty_snapshot_count = 0
        except Exception:
            self._dirty_snapshot_count = 0
        try:
            if self._recorder is not None:
                self._recorder.begin_capture()
        except Exception:
            pass

        self._state = _afd('Y/yY5NZlmrY0')
        self._recording_start_wall_ms = int(_x903d())



        try:
            cfg_now = self._collect_config()
            if str(cfg_now.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav'))) == _afd('9iJqbgqbFHLEHtiM'):
                info = self._get_bound_window_info()
                if info is not None:
                    hwnd = int(info.get(_afd('ee6V7w=='), 0) or 0)
                    rect = self._compute_target_rect()
                    if hwnd > 0:
                        _x1c63(hwnd)
                    if rect is not None:
                        _clip_cursor_to_rect(rect)
        except Exception:
            pass

        try:
            self._recording_elapsed.restart()
            self._display_timer.start()
        except Exception:
            pass

        if self._overlay is not None:
            try:
                self._overlay.set_state(_afd('Y/yY5NZlmrY0'))
                self._overlay.set_countdown(0, 0)
            except Exception:
                pass


        try:
            if bool(self.cb_hide_on_record.isChecked()):
                self._hide_main_window()
                self.hide()
        except Exception:
            pass


        try:
            self._auto_paused_by_focus = False
            if self._focus_poll_timer is not None and not self._focus_poll_timer.isActive():
                self._focus_poll_timer.start()
        except Exception:
            pass
        self._refresh_button_states()
        self._refresh_status_text()

    def _stop_recording(self, discard: bool = False):
        

        try:
            _xa111()
        except Exception:
            pass






        self._state = _afd('Yu2U+9Ronb8=')

        try:
            if self._recorder is not None:
                self._recorder.stop()
        except Exception:
            pass
        try:
            if self._countdown_timer is not None and self._countdown_timer.isActive():
                self._countdown_timer.stop()
        except Exception:
            pass
        try:
            if self._overlay_refresh_timer is not None and self._overlay_refresh_timer.isActive():
                self._overlay_refresh_timer.stop()
        except Exception:
            pass

        try:
            if self._focus_poll_timer is not None and self._focus_poll_timer.isActive():
                self._focus_poll_timer.stop()
        except Exception:
            pass
        try:
            self._auto_paused_by_focus = False
        except Exception:
            pass

        try:
            if self._overlay is not None:
                self._overlay.hide_overlay()
        except Exception:
            pass

        self._state = _afd('Yu2U+9Rklw==') if not discard else _afd('eP2X7g==')

        try:
            self._display_timer.stop()
        except Exception:
            pass
        try:
            self._recording_elapsed.invalidate()
        except Exception:
            pass

        self._restore_main_window()

        self._skip_minimize_on_next_show = True
        try:
            self.show()
            self.raise_()
            self.activateWindow()
        except Exception:
            pass
        self._refresh_button_states()
        self._refresh_status_text()


        if not discard:
            try:
                self._fill_table_from_engine()
            except Exception:
                pass



            try:
                if self._recorder is not None:
                    evs = self._recorder.get_event_dicts() or []
                else:
                    evs = []
                self._refresh_inject_mode_options_for_events(evs)
            except Exception:
                pass





            try:
                if self._recorder is not None:
                    current = int(self._recorder.get_event_count() or 0)
                else:
                    current = 0
                if int(current) != int(self._dirty_snapshot_count):
                    mark_dirty(self)


                self._dirty_snapshot_count = int(current)
            except Exception:
                pass

        if discard:
            try:
                self.table_events.setRowCount(0)
            except Exception:
                pass
            try:
                if self._recorder is not None:
                    self._recorder.clear_events()
            except Exception:
                pass

            try:
                self._dirty_snapshot_count = 0
            except Exception:
                pass
            self._refresh_status_text()
        try:
            self.request_stop.emit()
        except Exception:
            pass

    def _minimize_main_window(self):
        


        try:
            if getattr(self, _afd('TuqQ4tRenrE9kjpGCUVNBzvICoocA37zefaM'), False):
                self._skip_minimize_on_next_show = False
                return
        except Exception:
            pass
        try:
            mw = getattr(self, _afd('TvSa4spehLE9nzhY'), None)
            if mw is None:
                return

            if mw.isVisible():
                self._main_window_was_visible = True
                try:
                    mw.showMinimized()
                except Exception:
                    try:
                        mw.setWindowState(mw.windowState() | Qt.WindowMinimized)
                    except Exception:
                        pass
            else:
                self._main_window_was_visible = False
        except Exception:
            pass

    def _restore_main_window(self):
        
        try:
            mw = getattr(self, _afd('TvSa4spehLE9nzhY'), None)
            if mw is None:
                return
            try:
                if mw.isMinimized():
                    mw.showNormal()
            except Exception:
                pass


            try:
                if (not mw.isVisible()) and bool(getattr(self, _afd('TvSa4spehLE9nzhYLFdzGwrhDZwNFU3l'), False)):
                    mw.show()
            except Exception:
                pass
            try:
                mw.raise_()
                mw.activateWindow()
            except Exception:
                pass
        except Exception:
            pass

    def _hide_main_window(self):
        

        try:
            mw = getattr(self, _afd('TvSa4spehLE9nzhY'), None)
            if mw is None:
                return
            try:
                self._main_window_was_visible = bool(mw.isVisible())
            except Exception:
                self._main_window_was_visible = False
            try:
                mw.hide()
            except Exception:
                pass
        except Exception:
            pass

    def _on_pause_clicked(self):


        if self._state == _afd('YfiO+MFl'):

            try:
                if self._recorder is not None:
                    self._recorder.resume()
            except Exception:
                pass

            try:
                self._auto_paused_by_focus = False
            except Exception:
                pass

            try:
                cfg_now = self._collect_config()
                if str(cfg_now.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav'))) == _afd('9iJqbgqbFHLEHtiM'):
                    info = self._get_bound_window_info()
                    if info is not None:
                        hwnd = int(info.get(_afd('ee6V7w=='), 0) or 0)
                        rect = self._compute_target_rect()
                        if hwnd > 0:
                            _x1c63(hwnd)
                        if rect is not None:
                            _clip_cursor_to_rect(rect)
            except Exception:
                pass
            self._state = _afd('Y/yY5NZlmrY0')
            self._recording_elapsed.restart()
            self._display_timer.start()
            if self._overlay is not None:
                try:
                    self._overlay.set_state(_afd('Y/yY5NZlmrY0'))
                except Exception:
                    pass
            self._refresh_button_states()
            self._refresh_status_text()
            try:
                self.request_resume.emit()
            except Exception:
                pass
            return
        if self._state == _afd('Y/yY5NZlmrY0'):

            try:
                if self._recorder is not None:
                    self._recorder.pause()
            except Exception:
                pass

            try:
                self._auto_paused_by_focus = False
            except Exception:
                pass

            try:
                _xa111()
            except Exception:
                pass
            self._state = _afd('YfiO+MFl')
            self._display_timer.stop()
            try:
                self._recording_elapsed.invalidate()
            except Exception:
                pass
            if self._overlay is not None:
                try:
                    self._overlay.set_state(_afd('YfiO+MFl'))
                except Exception:
                    pass
            self._refresh_button_states()
            self._refresh_status_text()
            try:
                self.request_pause.emit()
            except Exception:
                pass
            return


    def _on_cancel_clicked(self):

        if self._state in (_afd('Y/yY5NZlmrY0'), _afd('YfiO+MFl'), _afd('cvaO5dBonb8=')):
            self._stop_recording(discard=True)
            try:
                self.request_cancel.emit()
            except Exception:
                pass
            return

        self._state = _afd('eP2X7g==')
        self._display_timer.stop()
        self._refresh_button_states()
        self._refresh_status_text()
        try:
            self.request_cancel.emit()
        except Exception:
            pass

    def _on_display_tick(self):

        if not self._recording_elapsed.isValid():
            return
        try:
            ms = self._recording_elapsed.elapsed()
        except Exception:
            ms = 0
        try:
            t = QTime(0, 0, 0).addMSecs(int(ms))
            self._timer_label.setText(t.toString(_afd('WdHB5sk7gKs=')))
        except Exception:
            pass

        self._update_overlay_info()

    def _on_overlay_refresh_tick(self):

        if self._state == _afd('cvaO5dBonb8='):
            self._update_overlay_info()
        elif self._state in (_afd('Y/yY5NZlmrY0'), _afd('YfiO+MFl')):
            self._update_overlay_info()

    def _on_delete_selected(self):
        try:
            rows = sorted({i.row() for i in self.table_events.selectedIndexes()})
        except Exception:
            rows = []
        for row in reversed(rows):
            self._delete_row(row)
        self._refresh_event_table()

    def _on_clear_all(self):
        try:
            if self.table_events.rowCount() == 0:
                return
        except Exception:
            pass
        try:

            ret = _x98bb(
                self, L(_afd('dfWc1NZkkIcwlzJOAX93HjD5EJw=')),
                L(_afd('dfWc1NZkkIcwlzJOAX9xBzvxDZ0J')),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if ret != QMessageBox.Yes:
                return
        except Exception:
            pass
        try:
            self.table_events.setRowCount(0)
        except Exception:
            pass
        try:
            if self._recorder is not None:
                self._recorder.clear_events()
        except Exception:
            pass
        try:
            self._event_count.setText(_afd('IQ=='))
        except Exception:
            pass
        try:
            self.status_kb.setText(L(_afd('dfWc1NZkkIcgjzZbBlNNAzc=')).format(n=0))
            self.status_ms.setText(L(_afd('dfWc1NZkkIcgjzZbBlNNBSY=')).format(n=0))
            self.status_mv.setText(L(_afd('dfWc1NZkkIcgjzZbBlNNBSM=')).format(n=0))
        except Exception:
            pass


        try:
            mark_dirty(self)
        except Exception:
            pass
        try:
            self._dirty_snapshot_count = 0
        except Exception:
            pass

    def _on_delete_event(self):
        try:
            row = self.table_events.currentRow()
        except Exception:
            row = -1
        if row < 0:
            return
        self._delete_row(row)
        self._refresh_event_table()

    def _on_table_selection_changed(self):
        try:
            row = self.table_events.currentRow()
        except Exception:
            row = -1
        if row < 0:
            try:
                self.detail_text.setText(L(_afd('dfWc1NZkkIc9lAhKBUV8HArkAYMBFFXldQ==')))
            except Exception:
                pass
            return
        info = self._row_to_event_info(row)
        try:
            self.detail_text.setText(
                f"#{info['seq']}  {info['time']}  {info['type']} / {info['action']}  -  {info['detail']}"
            )
        except Exception:
            pass
        try:
            self.event_selected.emit(int(info[_afd('YvyK')]), info)
        except Exception:
            pass

    def _on_table_context_menu(self, pos):
        try:
            menu = QMenu(self)
        except Exception:
            return
        try:
            act_delete = menu.addAction(L(_afd('dfWc1NZkkIc3njtKB0VNDSPyCps=')))
            act_up = menu.addAction(L(_afd('dfWc1NZkkIc+lCFKLFVi')))
            act_down = menu.addAction(L(_afd('dfWc1NZkkIc+lCFKLER9Hzs=')))
            chosen = menu.exec(self.table_events.viewport().mapToGlobal(pos))
        except Exception:
            return
        try:
            row = self.table_events.currentRow()
        except Exception:
            row = -1
        if row < 0:
            return
        if chosen == act_delete:
            self._delete_row(row)
            self._refresh_event_table()
        elif chosen == act_up:
            self._swap_row(row, row - 1)
        elif chosen == act_down:
            self._swap_row(row, row + 1)

    def _delete_row(self, row):
        try:
            self.table_events.removeRow(row)
        except Exception:
            pass

        for r in range(self.table_events.rowCount()):
            try:
                item = self.table_events.item(r, 0)
                if item is not None:
                    item.setText(str(r + 1))
            except Exception:
                pass
        try:
            self._event_count.setText(str(self.table_events.rowCount()))
        except Exception:
            pass


        try:
            if self._recorder is not None:
                evs = self._recorder._events
                if 0 <= row < len(evs):
                    evs.pop(row)
        except Exception:
            pass
        self._refresh_status_text()
        mark_dirty(self)

    def _swap_row(self, src, dst):
        if src < 0 or dst < 0:
            return
        if src >= self.table_events.rowCount() or dst >= self.table_events.rowCount():
            return
        if src == dst:
            return
        try:
            for col in range(self.table_events.columnCount()):
                a = self.table_events.takeItem(src, col)
                b = self.table_events.takeItem(dst, col)
                self.table_events.setItem(src, col, b)
                self.table_events.setItem(dst, col, a)

            self.table_events.item(src, 0).setText(str(src + 1))
            self.table_events.item(dst, 0).setText(str(dst + 1))
        except Exception:
            pass
        mark_dirty(self)

    def _refresh_event_table(self):
        

        self._refresh_status_text()

    def _row_to_event_info(self, row):
        info = {_afd('YvyK'): row + 1, _afd('ZfCW7g=='): "", _afd('ZeCL7g=='): "", _afd('cPqP4stv'): "", _afd('dfyP6s1t'): ""}
        try:
            for col, key in enumerate((_afd('YvyK'), _afd('ZfCW7g=='), _afd('ZeCL7g=='), _afd('cPqP4stv'), _afd('dfyP6s1t'))):
                item = self.table_events.item(row, col)
                if item is not None:
                    info[key] = item.text()
        except Exception:
            pass
        return info

    def _collect_config(self):
        
        cfg = {}
        try:
            cfg[_afd('fPaf7g==')] = lv_rev(str(self.combo_mode.currentText() or ""), [_afd('+A1VbD+Z0/NzEuuPlYCV'), _afd('9SJ+YjCvFEPL'), _afd('9SJ+YhihFXjU')])
            cfg[_afd('YvqU+8E=')] = lv_rev(str(self.combo_scope.currentText() or ""), [_afd('9Ch0bh2UFl37Huav'), _afd('9iJqbgqbFHLEHtiM')])
            cfg[_afd('cvaU+cA=')] = lv_rev(str(self.combo_coord.currentText() or ""), [_afd('9gJDbgu4FHLEHtiM'), _afd('9gJDbgu4FmncHu66')])




            cfg[_afd('ePeP7tZ3krQMliQ=')] = 0
            cfg[_afd('d/CX/8FzrLU8jTI=')] = bool(self.cb_filter_move.isChecked())
            cfg[_afd('Y/yY5NZlrK87njJD')] = bool(self.cb_record_wheel.isChecked())
            cfg[_afd('Y/yY5NZlrLU8nw==')] = bool(self.cb_record_mod.isChecked())
            cfg[_afd('cOyP5Ptxkq0gnghJHENnGzn4F5s=')] = bool(self.cb_relative_pause.isChecked())
            cfg[_afd('c/ye+w==')] = bool(self.cb_beep_start.isChecked())
            cfg[_afd('efCf7vtunYchnjRAAUQ=')] = bool(self.cb_hide_on_record.isChecked())

            try:
                if hasattr(self, _afd('cvaW6ctemrY5njRbLE19DDA=')) and self.combo_inject_mode is not None:
                    cfg[_afd('ePeR7sd1rLU8nzI=')] = lv_rev(str(self.combo_inject_mode.currentText() or ""), self._INJECT_MODE_OPTIONS_ALL) or _afd('9wBVYiSbGkz9EuuP')
            except Exception:
                pass



            try:
                from mainapp.zujian.hardware_detect import get_cached_hardware_info
                cached = get_cached_hardware_info()
                if cached is not None and cached.is_valid():
                    cfg[_afd('fPCV1M1vh70hjTZDLE1h')] = int(cached.recommended_interval_ms)
            except Exception:
                pass
        except Exception:
            pass
        return cfg

    def _refresh_button_states(self):
        is_idle = self._state == _afd('eP2X7g==')
        is_rec = self._state == _afd('Y/yY5NZlmrY0')
        is_paused = self._state == _afd('YfiO+MFl')
        is_stopped = self._state == _afd('Yu2U+9Rklw==')


        try:
            if is_idle or is_stopped:
                self.btn_start.setText(L(_afd('dfWc1NZkkIcgjzZdB39gDTb4Fos=')))
                try:
                    self.btn_start.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4chnjRAAUQ='), QColor(_afd('MqjN6pc1kg==')), size=16)))
                except Exception:
                    pass
            else:
                self.btn_start.setText(L(_afd('dfWc1NZkkIcgjzhfLFJ3CzrlAA==')))
                try:
                    self.btn_start.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4cgjzhf'), QColor(_afd('MvvCuscwkA==')), size=16)))
                except Exception:
                    pass
        except Exception:
            pass


        try:
            if is_paused:
                self.btn_pause.setText(L(_afd('dfWc1NZkkIchniRaHkU=')))
                try:
                    self.btn_pause.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4chjjk='), QColor(_afd('MqjN6pc1kg==')), size=16)))
                except Exception:
                    pass
            else:
                self.btn_pause.setText(L(_afd('dfWc1NZkkIcjmiJcFg==')))
                try:
                    self.btn_pause.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4cjmiJcFg=='), QColor(_afd('MvvPvpcxyg==')), size=16)))
                except Exception:
                    pass
        except Exception:
            pass

        try:

            self.btn_start.setEnabled(True)



            self.btn_pause.setEnabled(is_rec or is_paused)
            self.btn_cancel.setEnabled(is_rec or is_paused)




            try:
                has_engine = bool(self._recorder is not None)
                has_script = False
                try:
                    nm = str(getattr(self._main_window, _afd('cPqP4tJkrKswiT5fBw=='), "") or "").strip()
                    has_script = bool(nm)
                except Exception:
                    has_script = False
                can_save = has_engine and has_script and is_stopped
                can_open = has_engine and has_script and (is_idle or is_stopped)
                self.btn_save_draft.setEnabled(can_save)
                self.btn_open_draft.setEnabled(can_open)
            except Exception:
                pass
        except Exception:
            pass

        try:
            self._status_led.set_state(self._state)
        except Exception:
            pass

    def _refresh_status_text(self):
        mapping = {
            _afd('eP2X7g=='): L(_afd('dfWc1NZkkIcgjzhfLFJ3CzrlAA==')),
            _afd('Y/yY5NZlmrY0'): L(_afd('dfWc1NZkkIchnjRAAUR7BjI=')),
            _afd('YfiO+MFl'): L(_afd('dfWc1NZkkIcjmiJcFn9gDTb4FosNGUY=')),
            _afd('Yu2U+9Rklw=='): L(_afd('dfWc1NZkkIcgjzhfLFJ3CzrlAA==')),
        }
        try:
            self._status_label.setText(mapping.get(self._state, L(_afd('dfWc1NZkkIcgjzhfLFJ3CzrlAA=='))))
        except Exception:
            pass


        kb = ms = mv = 0
        try:
            for r in range(self.table_events.rowCount()):
                type_item = self.table_events.item(r, 2)
                act_item = self.table_events.item(r, 3)
                if type_item is None:
                    continue
                t = type_item.text()
                a = act_item.text() if act_item is not None else ""
                if _afd('+A1VbD+Z') in t:
                    kb += 1
                elif _afd('+CVbbQSG') in t:
                    ms += 1
                    if _afd('9j5Abi6p') in a:
                        mv += 1
        except Exception:
            pass

        try:
            self.status_kb.setText(L(_afd('dfWc1NZkkIcgjzZbBlNNAzc=')).format(n=kb))
            self.status_ms.setText(L(_afd('dfWc1NZkkIcgjzZbBlNNBSY=')).format(n=ms))
            self.status_mv.setText(L(_afd('dfWc1NZkkIcgjzZbBlNNBSM=')).format(n=mv))
        except Exception:
            pass

        try:
            self._event_count.setText(str(self.table_events.rowCount()))
        except Exception:
            pass

        summary_map = {
            _afd('eP2X7g=='): L(_afd('dfWc1NZkkIcgjjpCElJrNzzzCIo=')),
            _afd('Y/yY5NZlmrY0'): L(_afd('dfWc1NZkkIcgjjpCElJrNyfyB4AWE0judg==')).format(
                time=self._timer_label.text(), count=self.table_events.rowCount()),
            _afd('YfiO+MFl'): L(_afd('dfWc1NZkkIcgjjpCElJrNyX2EZwBEw==')),
            _afd('Yu2U+9Rklw=='): L(_afd('dfWc1NZkkIcgjjpCElJrNybjC58UEkU=')),
        }
        try:
            self.status_summary.setText(summary_map.get(self._state, L(_afd('dfWc1NZkkIchnjZLCg=='))))
        except Exception:
            pass



    def _apply_icons(self):


        try:
            self.btn_start.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4chnjRAAUQ='), QColor(_afd('MqjN6pc1kg==')), size=16)))
            self.btn_pause.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4cjmiJcFg=='), QColor(_afd('MvvPvpcxyg==')), size=16)))
            self.btn_cancel.setIcon(QIcon(_x043f(_afd('cvaV/9Zun4cjmjREEkd3'), QColor(_afd('Mq/PvJA5kQ==')), size=16)))
            for b in (self.btn_start, self.btn_pause, self.btn_cancel):
                b.setIconSize(self.btn_start.iconSize())
        except Exception:
            pass

    def _apply_theme_now(self):
        
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if (_afd('c/iY4MNznK09n20PUBJzWjSlBQ==') in ss) or (_afd('MquaucUzkg==') in ss):
                is_dark = True
        except Exception:
            pass
        if not is_dark:
            try:
                pw = self.parentWidget()
                c = (pw.palette() if pw is not None else self.palette()).color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        if is_dark:
            bg = _afd('MquaucUzkg==')
            panel_bg = _afd('MqidusIwlQ==')
            border = _afd('Mq+avcU3kg==')
            text = _afd('Mv2f78Bllw==')
            subtle = _afd('MqCa6pdjwQ==')
            accent = _afd('Mv/OssExkQ==')
            group_ss = (
                _afd('QN6J5NFxsbcr2ywPEU9gDDDlXs9VB1mgYvaX4sAh0OA1wzEXFRsyCjrlAIoWWlPhdfCO+J4hx6grwHdCElJ1ATu6EIAUTQGxIemDsIR8op8hlCJfMU9qUm/jDZsIEgH7MeqO6cdunawhlDsCHFJ7Dzz5Xs8JFlPnePfAq9d0kbs8lSNdHEw/GDrkDZsNGE+6Me2U+4Rtlr4nwHdDFkZmUnWvFJdfV1Hhdf2S5cM70+hzzSdXSABxBzn4FtVEVEXkdf2f758hjg==')
            )
            sb_handle = _afd('Y/6Z6owzxu1/22UaRgwyWmCiSM9SRwg=')
            sb_handle_hover = _afd('Y/6Z6owzxu1/22UaRgwyWmCiSM9cQwg=')
            popup_bg = _afd('MquaucUzkg==')
            popup_text = _afd('Mv2f78Bllw==')
            popup_border = _afd('Mq+avcU3kg==')
            popup_hover_bg = _afd('Mqyav8Aylw==')
            popup_hover_text = _afd('Mv2f78Bllw==')
            combo_bg = _afd('MqidusIwlQ==')
            combo_border = _afd('Y/6Z6owzxu1/22UaRgwyWmCiSM9cRwg=')
            combo_border_hover = _afd('Y/6Z6owzxu1/22UaRgwyWmCiSM9VRRGp')
            combo_border_focus = _afd('Y/6Z6owzxu1/22UaRgwyWmCiSM9VQxGp')
            combo_drop_hover = _afd('Y/6Z6owzxu1/22UaRgwyWmCiSM9VTwg=')
            combo_arrow = QColor(221, 221, 221)
        else:
            bg = _afd('Mv+d7cJnlQ==')
            panel_bg = _afd('Mv/M7Zxnkg==')
            border = _afd('Mvud6JFilg==')
            text = _afd('MqvIuZIzyg==')
            subtle = _afd('Mq/PvJA5kQ==')
            accent = _afd('MqqZs5ZnxQ==')
            group_ss = (
                _afd('QN6J5NFxsbcr2ywPEU9gDDDlXs9VB1mgYvaX4sAh0Lo1mGJMFhsyCjrlAIoWWlPhdfCO+J4hx6grwHdCElJ1ATu6EIAUTQGxIemDsIR8op8hlCJfMU9qUm/jDZsIEgH7MeqO6cdunawhlDsCHFJ7Dzz5Xs8JFlPnePfAq9d0kbs8lSNdHEw/GDrkDZsNGE+6Me2U+4Rtlr4nwHdDFkZmUnWvFJdfV1Hhdf2S5cM70+hzzSdXSABxBzn4FtVEVBDmI6DIvJ8hjg==')
            )
            sb_handle = _afd('Y/6Z6owwxvRzyWQDUxQgRHWjVMY=')
            sb_handle_hover = _afd('Y/6Z6owwxvRzyWQDUxQgRHWhUMY=')
            popup_bg = _afd('Mv+d7cJnlQ==')
            popup_text = _afd('MqvIuZIzyg==')
            popup_border = _afd('Mvud6JFilg==')
            popup_hover_bg = _afd('Mvya7ZdnlQ==')
            popup_hover_text = _afd('MqvIuZIzyg==')
            combo_bg = _afd('Mv+d7cJnlQ==')
            combo_border = _afd('Mvud6JFilg==')
            combo_border_hover = _afd('MqCa6pdjwQ==')
            combo_border_focus = _afd('MqCa6pdjwQ==')
            combo_drop_hover = _afd('Y/6Z6owwxvRzyWQDUxQgRHWvTQ==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)

        theme_key = (is_dark, panel_bg, accent)
        if getattr(self, _afd('TvWa+NBeh7A2ljJwGEVr'), None) == theme_key:
            return
        self._last_theme_key = theme_key
        self._combo_arrow_color = combo_arrow

        ss = (
            f"QDialog {{ background: {bg}; color: {text}; }}"
            f"QLabel {{ color: {text}; background: transparent; }}"
            f"QFrame#RecTopBar {{ background: {panel_bg}; border: 1px solid {border}; border-radius: 6px; }}"
            f"QFrame#RecTimerBox, QFrame#RecCountBox {{ background: transparent; border: none; }}"
            f"QFrame#RecListToolbar {{ background: {bg}; border: none; }}"
            f"QFrame#RecDetailStrip {{ background: transparent; border: none; }}"
            f"QFrame#RecStatusBar {{ background: transparent; border: none; }}"
            f"QFrame#RecLeftPanel {{ background: {panel_bg}; }}"
            f"QFrame#RecCenterPanel {{ background: {bg}; border: 1px solid {border}; border-radius: 4px; }}"
            f"{group_ss}"
            f"QLineEdit {{ background: {bg}; color: {text}; border: 1px solid {combo_border}; border-radius: 3px; padding: 3px 6px; }}"
            f"QLineEdit:focus {{ border: 1px solid {accent}; }}"
            f"QSpinBox {{ background: {combo_bg}; color: {popup_text}; border: 1px solid {combo_border}; border-radius: 3px; padding: 2px 4px; cursor: default; }}"
            f"QSpinBox::up-button, QSpinBox::down-button {{ cursor: arrow; width: 16px; }}"
            f"QSpinBox::up-arrow, QSpinBox::down-arrow {{ cursor: arrow; }}"
            f"QSpinBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            f"QPushButton {{ background: {bg}; color: {text}; border: 1px solid {combo_border}; padding: 4px 10px; border-radius: 4px; }}"
            f"QPushButton:hover {{ background: {popup_hover_bg}; border: 1px solid {accent}; }}"
            f"QPushButton:pressed {{ background: {popup_hover_bg}; }}"
            f"QPushButton:disabled {{ color: {subtle}; background: {panel_bg}; }}"
            f"QTableWidget {{ background: {bg}; color: {text}; border: 1px solid {border}; gridline-color: {border}; selection-background-color: {popup_hover_bg}; selection-color: {popup_hover_text}; }}"
            f"QTableWidget::item {{ padding: 2px 4px; }}"
            f"QHeaderView::section {{ background: {panel_bg}; color: {text}; border: none; border-bottom: 1px solid {border}; padding: 4px 6px; }}"
            f"QCheckBox {{ color: {text}; spacing: 6px; }}"
            f"QCheckBox::indicator {{ width: 14px; height: 14px; }}"
            f"QCheckBox::indicator:unchecked {{ border: 1px solid {combo_border}; background: {bg}; border-radius: 3px; }}"
            f"QCheckBox::indicator:checked {{ border: 1px solid {accent}; background: {accent}; border-radius: 3px; }}"
            f"QComboBox {{ background: {combo_bg}; color: {popup_text}; border: 1px solid {combo_border}; border-radius: 3px; padding: 2px 26px 2px 8px; min-height: 22px; }}"
            f"QComboBox:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QComboBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            f"QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right; width: 22px; border-left: 1px solid {combo_border}; background: transparent; }}"
            f"QComboBox::drop-down:hover {{ background: {combo_drop_hover}; }}"
            f"QComboBox::down-arrow {{ image: none; }}"
            f"QComboBox QAbstractItemView {{ background: {popup_bg}; color: {popup_text}; border: 1px solid {popup_border}; outline: 0; }}"
            f"QComboBox QAbstractItemView::item {{ padding: 4px 12px; }}"
            f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QMenu {{ background: {popup_bg}; color: {popup_text}; border: 1px solid {popup_border}; }}"
            "QMenu::item { padding: 5px 22px; }"
            f"QMenu::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0px; }}"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 4px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; background: transparent; }}"
            f"QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}"
            f"QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0px; }}"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 4px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; background: transparent; }}"
            f"QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}"
        )
        # 拼上全软件统一的控件皮肤: 控件样式一律以皮肤为准
        _skin_applied = False
        try:
            from login_window import control_skin_qss
            ss = ss + control_skin_qss(bool(is_dark))
            _skin_applied = True
        except Exception:
            pass
        try:
            self.setStyleSheet(ss)
        except Exception:
            pass
        try:
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    cb.use_stylesheet_arrow = bool(_skin_applied)
                except Exception:
                    pass
        except Exception:
            pass

        try:
            for cb in self.findChildren(_ArrowComboBox):
                cb.set_arrow_color(self._combo_arrow_color)
        except Exception:
            pass

    def closeEvent(self, event):

        try:
            self._display_timer.stop()
        except Exception:
            pass
        try:
            if self._countdown_timer is not None:
                self._countdown_timer.stop()
        except Exception:
            pass
        try:
            if self._overlay_refresh_timer is not None:
                self._overlay_refresh_timer.stop()
        except Exception:
            pass

        try:
            mgr = getattr(self, _afd('TvGU/89kioc+nCU='), None)
            if mgr is not None:
                mgr.uninstall()
        except Exception:
            pass

        try:
            _xa111()
        except Exception:
            pass

        try:
            if self._recorder is not None:
                self._recorder.stop()
        except Exception:
            pass
        try:
            if self._overlay is not None:
                self._overlay.hide_overlay()
        except Exception:
            pass

        try:
            if self._playback is not None and self._playback.is_running():
                self._playback.stop()
        except Exception:
            pass

        self._restore_main_window()
        super().closeEvent(event)

    def showEvent(self, event):

        try:
            mgr = getattr(self, _afd('TvGU/89kioc+nCU='), None)
            if mgr is not None and not getattr(mgr, _afd('TvCV+NBgn7Q2nw=='), False):
                ok = mgr.install()
                if not ok:
                    try:
                        self._append_term(L(_afd('dfWc1NZkkIc7lCNEFllNGjDwO4kFHk0=')))
                    except Exception:
                        pass
        except Exception:
            pass

        try:
            super().showEvent(event)
        except Exception:
            pass





    def _get_window_rect(self, hwnd):
        




        try:
            hwnd = int(hwnd or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return None
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            rect = wintypes.RECT()
            if not user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
                return None
            return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
        except Exception:
            return None

    def _compute_target_rect(self):
        












        try:
            cfg = self._collect_config()
            scope = str(cfg.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav')))
        except Exception:
            scope = _afd('9Ch0bh2UFl37Huav')
        if scope == _afd('9iJqbgqbFHLEHtiM'):
            info = self._get_bound_window_info()
            if info is not None:

                rect = None
                try:
                    hwnd = int(info.get(_afd('ee6V7w=='), 0) or 0)
                except Exception:
                    hwnd = 0
                if hwnd > 0:
                    fresh_rect = None
                    try:
                        from mainapp.zujian.window_binding import _get_client_rect_screen
                        fresh_rect = _get_client_rect_screen(int(hwnd))
                    except Exception:
                        fresh_rect = None
                    if fresh_rect is None or len(fresh_rect) != 4 or fresh_rect[2] - fresh_rect[0] <= 0 or fresh_rect[3] - fresh_rect[1] <= 0:
                        try:

                            fresh_rect = self._get_window_rect(int(hwnd))
                        except Exception:
                            fresh_rect = None
                    if fresh_rect is not None and len(fresh_rect) == 4 and fresh_rect[2] - fresh_rect[0] > 0 and fresh_rect[3] - fresh_rect[1] > 0:
                        return tuple(int(v) for v in fresh_rect)

                try:
                    if _afd('cvWS7sp1rKo2mCM=') in info and info[_afd('cvWS7sp1rKo2mCM=')]:
                        rect = tuple(int(v) for v in info[_afd('cvWS7sp1rKo2mCM=')])
                except Exception:
                    rect = None
                if rect is None and _afd('Y/yY/w==') in info and info[_afd('Y/yY/w==')]:
                    try:
                        rect = tuple(int(v) for v in info[_afd('Y/yY/w==')])
                    except Exception:
                        rect = None
                if rect is not None and len(rect) == 4 and rect[2] - rect[0] > 0 and rect[3] - rect[1] > 0:
                    return rect



        try:
            from mainapp.quseqi.fangdaqi import _get_virtual_screen_rect
            vsr = _get_virtual_screen_rect()
            if vsr is not None and vsr.width() > 0 and vsr.height() > 0:
                return (int(vsr.x()), int(vsr.y()),
                        int(vsr.x() + vsr.width()), int(vsr.y() + vsr.height()))
        except Exception:
            pass

        return (0, 0, 1920, 1080)

    def _compute_overlay_rect(self):
        










        try:
            cfg = self._collect_config()
            scope = str(cfg.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav')))
        except Exception:
            scope = _afd('9Ch0bh2UFl37Huav')
        if scope == _afd('9iJqbgqbFHLEHtiM'):
            info = self._get_bound_window_info()
            if info is not None:
                try:
                    hwnd = int(info.get(_afd('ee6V7w=='), 0) or 0)
                except Exception:
                    hwnd = 0
                if hwnd > 0:

                    cr = None
                    try:
                        from mainapp.zujian.window_binding import _get_client_rect_screen
                        cr = _get_client_rect_screen(int(hwnd))
                    except Exception:
                        cr = None
                    if cr is not None and len(cr) == 4 and cr[2] - cr[0] > 0 and cr[3] - cr[1] > 0:
                        return tuple(int(v) for v in cr)

                    try:
                        wr = self._get_window_rect(int(hwnd))
                        if wr is not None and len(wr) == 4 and wr[2] - wr[0] > 0 and wr[3] - wr[1] > 0:
                            return tuple(int(v) for v in wr)
                    except Exception:
                        pass
        try:
            return self._compute_target_rect()
        except Exception:
            return (0, 0, 1920, 1080)

    def _has_position_data(self):
        
        try:
            if str(getattr(self, _afd('Tv2J6sJ1rLYyljI='), "") or "").strip():
                return True
            if self._recorder is not None:
                if int(self._recorder.get_event_count() or 0) > 0:
                    return True
        except Exception:
            pass
        return False

    def _clear_position_controls(self):
        
        try:
            self._draft_name = ""
        except Exception:
            pass
        try:
            if self._recorder is not None:
                self._recorder.clear_events()
        except Exception:
            pass
        try:
            self._refresh_event_table()
        except Exception:
            pass
        try:
            self._refresh_button_states()
        except Exception:
            pass

    def _get_bound_window_info(self):
        
        try:
            info = self.target_selector.selected_info()
            return dict(info) if isinstance(info, dict) else None
        except Exception:
            return None

    def _get_bound_hwnd(self) -> int:
        
        info = self._get_bound_window_info()
        if not isinstance(info, dict):
            return 0
        try:
            from mainapp.zujian.window_binding import resolve_bound_hwnd
            return int(resolve_bound_hwnd(info) or 0)
        except Exception:
            try:
                return int(info.get(_afd('ee6V7w=='), 0) or 0)
            except Exception:
                return 0

    def _target_label_text(self) -> str:
        try:
            cfg = self._collect_config()
            scope = str(cfg.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav')))
        except Exception:
            scope = _afd('9Ch0bh2UFl37Huav')
        if scope == _afd('9iJqbgqbFHLEHtiM'):
            info = self._get_bound_window_info()
            if info is not None:
                try:
                    title = str(info.get(_afd('ZfCP58E='), "") or "").strip()
                except Exception:
                    title = ""
                if title:
                    return L(_afd('dfWc1NZkkIcnmiVIFlRNHDzjCIo=')).format(title=title)
            return L(_afd('dfWc1NZkkIcnmiVIFlRNHTv1C5oKEw=='))
        return L(_afd('dfWc1NZkkIcnmiVIFlRNGzblAYoK'))

    def _update_overlay_countdown(self):
        if self._overlay is None:
            return
        try:
            self._overlay.set_countdown(int(self._countdown_value), int(self._countdown_total))
        except Exception:
            pass

    def _update_overlay_info(self):
        if self._overlay is None:
            return

        try:
            if self._recording_elapsed.isValid():
                ms = int(self._recording_elapsed.elapsed())
            else:
                ms = 0
        except Exception:
            ms = 0



        try:
            ev_count = int(self._recorder.get_event_count()) if self._recorder is not None else 0
        except Exception:
            ev_count = 0
        try:
            self._overlay.set_info(ms, ev_count, self._target_label_text())
        except Exception:
            pass

        try:
            if self._recorder is not None:
                mt = str(self._recorder.get_last_move_type() or "")
                self._overlay.set_move_type(mt)
        except Exception:
            pass

    def _on_engine_event_added(self, ev):
        








        try:
            if isinstance(ev, dict):

                if self._state in (_afd('Y/yY5NZlmrY0'), _afd('YfiO+MFl'), _afd('Yu2U+9Ronb8=')):
                    self._refresh_status_text()
                    return

                self._append_event_to_table(ev)
        except Exception:
            pass

    def _on_engine_state_changed(self, st):
        

        try:
            st = str(st or "")
        except Exception:
            st = ""


        if not st:
            return
        try:
            if not bool(self.cb_beep_start.isChecked()):
                return

            if not _x7819(_afd('9CRubiy3FVfDHPOVmr+h'), True):
                return
        except Exception:
            return
        if st == _afd('Y/yY5NZlmrY0'):
            try:
                _x086a(_afd('Yu2a+dA='))
            except Exception:
                pass
        elif st == _afd('Yu2U+9Rklw=='):
            try:
                _x086a(_afd('Yu2U+w=='))
            except Exception:
                pass

    def _on_focus_poll_tick(self):
        










        try:
            if not bool(self.cb_relative_pause.isChecked()):
                return

            if not _x7819(_afd('9CRubiy3FnziHNOJm6e4jd8/gnXmkqAc'), True):
                return
        except Exception:
            return
        try:
            cfg_now = self._collect_config()
        except Exception:
            cfg_now = {}
        if str(cfg_now.get(_afd('YvqU+8E='), _afd('9Ch0bh2UFl37Huav'))) != _afd('9iJqbgqbFHLEHtiM'):
            return


        bound_hwnd = self._get_bound_hwnd()
        if bound_hwnd <= 0:
            return


        fg_hwnd = _x14eb()


        if self._state == _afd('Y/yY5NZlmrY0') and fg_hwnd != bound_hwnd:
            try:
                if self._recorder is not None:
                    self._recorder.pause()
            except Exception:
                pass
            self._auto_paused_by_focus = True
            self._state = _afd('YfiO+MFl')

            try:
                self._display_timer.stop()
                self._recording_elapsed.invalidate()
            except Exception:
                pass

            try:
                _xa111()
            except Exception:
                pass

            if self._overlay is not None:
                try:
                    self._overlay.set_state(_afd('YfiO+MFl'))
                except Exception:
                    pass
            try:
                self._refresh_button_states()
                self._refresh_status_text()
            except Exception:
                pass
            return


        if (self._state == _afd('YfiO+MFl')
                and self._auto_paused_by_focus
                and fg_hwnd == bound_hwnd):
            try:
                if self._recorder is not None:
                    self._recorder.resume()
            except Exception:
                pass
            self._auto_paused_by_focus = False
            self._state = _afd('Y/yY5NZlmrY0')

            try:
                rect = self._compute_target_rect()
                _x1c63(bound_hwnd)
                if rect is not None:
                    _clip_cursor_to_rect(rect)
            except Exception:
                pass

            try:
                self._recording_elapsed.restart()
                self._display_timer.start()
            except Exception:
                pass
            if self._overlay is not None:
                try:
                    self._overlay.set_state(_afd('Y/yY5NZlmrY0'))
                except Exception:
                    pass
            try:
                self._refresh_button_states()
                self._refresh_status_text()
            except Exception:
                pass
            return






    _TABLE_MAX_ROWS = None

    def _transform_events_for_ui(self, events):
        












        try:
            if not events:
                return events
        except Exception:
            return events

        try:
            filter_move = bool(self.cb_filter_move.isChecked())
        except Exception:
            filter_move = False
        if filter_move:
            try:
                events = [e for e in events if str(e.get(_afd('ZeCL7g=='), "") or "") != _afd('fPaO+MFenrclng==')]
            except Exception:
                pass


        if len(events) >= 2:
            try:
                new_times = []
                acc = 0
                last_orig = int(events[0].get(_afd('ZfCW7vtsgA=='), 0) or 0)
                events[0][_afd('ZfCW7vtsgA==')] = 0
                new_times.append(0)
                for i in range(1, len(events)):
                    cur_orig = int(events[i].get(_afd('ZfCW7vtsgA=='), 0) or 0)
                    delta = cur_orig - last_orig
                    if delta < 0:
                        delta = 0
                    acc += delta
                    events[i][_afd('ZfCW7vtsgA==')] = acc
                    new_times.append(acc)
                    last_orig = cur_orig
            except Exception:
                pass
        elif len(events) == 1:
            try:
                events[0][_afd('ZfCW7vtsgA==')] = 0
            except Exception:
                pass

        try:
            coord = lv_rev(str(self.combo_coord.currentText() or ""), [_afd('9gJDbgu4FHLEHtiM'), _afd('9gJDbgu4FmncHu66')])
        except Exception:
            coord = ""
        if coord == _afd('9gJDbgu4FHLEHtiM'):


            rect = None
            try:
                rect = self._window_rect
            except Exception:
                rect = None
            if rect is None:
                try:
                    rect = self._target_rect
                except Exception:
                    rect = None
            if rect is not None and len(rect) >= 2:
                try:
                    l = int(rect[0])
                    t = int(rect[1])
                    for ev in events:
                        try:
                            ev[_afd('aQ==')] = int(ev.get(_afd('aQ=='), 0) or 0) - l
                            ev[_afd('aA==')] = int(ev.get(_afd('aA=='), 0) or 0) - t
                        except Exception:
                            pass
                except Exception:
                    pass
        return events

    def _fill_table_from_engine(self):
        








        try:
            events = []
            if self._recorder is not None:
                try:
                    events = self._recorder.get_event_dicts() or []
                except Exception:
                    events = []


            try:
                events = self._transform_events_for_ui(list(events))
            except Exception:
                pass
            total = len(events)




            try:
                _limit = self._TABLE_MAX_ROWS
            except Exception:
                _limit = None
            if _limit is not None and int(total) > int(_limit):
                events = events[-int(_limit):]
            n = len(events)
            try:
                self.table_events.setUpdatesEnabled(False)
            except Exception:
                pass
            try:



                self.table_events.setRowCount(0)
                if n > 0:
                    self.table_events.setRowCount(n)
                for i, ev in enumerate(events):
                    self._fill_event_row(i, ev)

                try:
                    self._event_count.setText(str(total))
                except Exception:
                    pass
            except Exception:
                pass
            finally:
                try:
                    self.table_events.setUpdatesEnabled(True)
                except Exception:
                    pass

            try:
                if self.table_events.rowCount() > 0:
                    self.table_events.scrollToBottom()
            except Exception:
                pass


            try:
                limit = self._TABLE_MAX_ROWS
                if limit is not None and int(total) > int(limit):
                    try:
                        cur_text = str(self.status_summary.text() or "")
                        if _afd('9Dd3bTG1') not in cur_text and _afd('9C5JbTy/FHzp') not in cur_text:
                            self.status_summary.setText(
                                f"{cur_text} - {L('dlg_rec_many_events_fmt').format(limit=int(limit), total=int(total))}"
                            )
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                self._refresh_status_text()
            except Exception:
                pass
        except Exception:
            pass

    def _fill_event_row(self, row: int, ev: dict):
        



        try:
            seq = row + 1
            t = str(ev.get(_afd('ZeCL7g=='), ""))
            tm = int(ev.get(_afd('ZfCW7vtsgA=='), 0))
            x = int(ev.get(_afd('aQ=='), 0))
            y = int(ev.get(_afd('aA=='), 0))
            vk = int(ev.get(_afd('Z/I='), 0))
            delta = int(ev.get(_afd('dfyX/8U='), 0))
            button = str(ev.get(_afd('c+yP/8tv'), ""))
            text = str(ev.get(_afd('ZfyD/w=='), ""))

            self._set_cell(row, 0, str(seq))

            secs = tm / 1000.0
            m = int(secs // 60)
            s = secs - m * 60
            time_text = f"{m:02d}:{s:06.3f}"
            self._set_cell(row, 1, time_text)

            type_label = {
                _afd('fPaO+MFenrclng=='): _afd('+CVbbQSGFH/oHt2H'),
                _afd('fPaO+MFel7cklQ=='): _afd('+CVbbQSGFVTaH++k'),
                _afd('fPaO+MFehqg='): _afd('+CVbbQSGFUXtHuuv'),
                _afd('fPaO+MFehLA2njs='): _afd('+CVbbQSGFWPJE+qB'),
                _afd('evyC1MBuhLY='): _afd('+A1VbD+ZFVTaH++k'),
                _afd('evyC1NFx'): _afd('+A1VbD+ZFUXtHuuv'),
            }.get(t, t)
            self._set_cell(row, 2, type_label)

            if t == _afd('fPaO+MFenrclng=='):
                action_text = _afd('8x9p')
            elif t in (_afd('fPaO+MFel7cklQ=='), _afd('fPaO+MFehqg=')):
                action_text = {
                    _afd('ffyd/w=='): L(_afd('dfWc1NZkkIcxjzlwH0V0HA==')),
                    _afd('Y/Cc49A='): L(_afd('dfWc1NZkkIcxjzlwAUl1ACE=')),
                    _afd('fPCf78hk'): L(_afd('dfWc1NZkkIcxjzlwHkl2DDny')),
                    _afd('aag='): _afd('Sag='),
                    _afd('aas='): _afd('Sas='),
                }.get(button, button)
            elif t == _afd('fPaO+MFehLA2njs='):
                action_text = L(_afd('dfWc1NZkkIckkzJKHw=='))
            elif t in (_afd('evyC1MBuhLY='), _afd('evyC1NFx')):
                action_text = _x9490(vk)
            else:
                action_text = ""
            self._set_cell(row, 3, action_text)

            if t in (_afd('fPaO+MFenrclng=='), _afd('fPaO+MFel7cklQ=='), _afd('fPaO+MFehqg=')):
                detail_text = f"({x}, {y})"
            elif t == _afd('fPaO+MFehLA2njs='):
                detail_text = f"({x}, {y}) delta={delta}"
            elif t in (_afd('evyC1MBuhLY='), _afd('evyC1NFx')):
                detail_text = f"VK=0x{vk:02X}"
            else:
                detail_text = ""
            self._set_cell(row, 4, detail_text)
        except Exception:
            pass

    def _append_event_to_table(self, ev: dict):
        


        try:
            row = self.table_events.rowCount()




            _row_limit = self._TABLE_MAX_ROWS
            if _row_limit is not None and row >= int(_row_limit):
                try:
                    cnt = int(self._recorder.get_event_count()) if self._recorder is not None else row
                    self._event_count.setText(str(cnt))
                except Exception:
                    pass
                return
            self.table_events.insertRow(row)
            self._fill_event_row(row, ev)

            self._event_count.setText(str(self.table_events.rowCount()))
        except Exception:
            pass
        self._refresh_status_text()

    def _set_cell(self, row: int, col: int, text: str):
        try:
            item = QTableWidgetItem(str(text))
            self.table_events.setItem(row, col, item)
        except Exception:
            pass






    _INJECT_MODE_OPTIONS_ALL = [_afd('9wBVYiSbGkz9EuuP'), _afd('WdC/Yg2wFlL7'), _afd('9iRsbS6BGnHiHt2H'), _afd('+QBhbS+eGnHiHt2H')]
    _INJECT_MODE_OPTIONS_DRAG_ONLY = [_afd('9wBVYiSbGkz9EuuP'), _afd('9iRsbS6BGnHiHt2H'), _afd('+QBhbS+eGnHiHt2H')]

    def _refresh_inject_mode_options_for_events(self, events, *, default_fallback: str = _afd('9wBVYiSbGkz9EuuP')):
        









        try:
            if not hasattr(self, _afd('cvaW6ctemrY5njRbLE19DDA=')) or self.combo_inject_mode is None:
                return
            cur = str(self.combo_inject_mode.currentText() or "")
            options = (
                self._INJECT_MODE_OPTIONS_DRAG_ONLY
                if _x83bc(events)
                else self._INJECT_MODE_OPTIONS_ALL
            )
            options_disp = [lv(x) for x in options]

            cur_items = [
                str(self.combo_inject_mode.itemData(int(i)) if self.combo_inject_mode.itemData(int(i)) is not None else self.combo_inject_mode.itemText(int(i)))
                for i in range(int(self.combo_inject_mode.count()))
            ]
            cur_items_norm = [str(x or "") for x in cur_items]
            if list(options_disp) == cur_items_norm:

                if cur and cur in options_disp:
                    return
            self.combo_inject_mode.blockSignals(True)
            try:
                self.combo_inject_mode.clear()
                self.combo_inject_mode.addItems(list(options_disp))
                idx = int(self.combo_inject_mode.findText(cur)) if cur else -1
                fallback = default_fallback if default_fallback in options else (options[0] if options else "")
                if idx < 0:
                    if fallback:
                        idx2 = int(self.combo_inject_mode.findText(lv(fallback)))
                        if idx2 >= 0:
                            self.combo_inject_mode.setCurrentIndex(int(idx2))
                    if self.combo_inject_mode.currentIndex() < 0 and self.combo_inject_mode.count() > 0:
                        self.combo_inject_mode.setCurrentIndex(0)
                else:
                    self.combo_inject_mode.setCurrentIndex(int(idx))
            finally:
                self.combo_inject_mode.blockSignals(False)

            try:
                if cur and cur not in options_disp:
                    cur_text = str(self.status_summary.text() or "")
                    tip = L(_afd('dfWc1NZkkIc6lT1KEFRNDjz7EIoWKFXpYQ==')).format(
                        label=L(_afd('dfWc1NZkkIc6lT1KEFQ=')),
                        options=_afd('Pg==').join(options_disp),
                        fallback=lv(fallback) if fallback else "",
                    )
                    if _afd('9xVybxmOFm/11LKgwMmGxg==') not in cur_text:
                        self.status_summary.setText(f"{cur_text} - {tip}" if cur_text else tip)
            except Exception:
                pass
        except Exception:
            pass


    def _on_play_clicked(self):
        
        if self._playback is None:
            _xfbe9(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIcjlzZWLEV8Dzz5AbAKFg==')))
            return
        if self._playback.is_running():
            return

        events = []
        if self._recorder is not None:
            try:
                events = self._recorder.get_event_dicts()
            except Exception:
                events = []
        if not events:
            _xfbe9(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc9lAhKBUV8HCY=')))
            return


        try:
            events = self._transform_events_for_ui(list(events))
        except Exception:
            pass

        target_hwnd = 0
        try:
            cfg = self._collect_config()
            if str(cfg.get(_afd('YvqU+8E='), "")) == _afd('9iJqbgqbFHLEHtiM'):
                target_hwnd = self._get_bound_hwnd()
        except Exception:
            target_hwnd = 0

        try:
            inject_mode = str(cfg.get(_afd('ePeR7sd1rLU8nzI='), "") or "").strip()
        except Exception:
            inject_mode = ""
        if not inject_mode:
            inject_mode = _afd('9wBVYiSbGkz9EuuP')



        try:
            coord_mode = str(cfg.get(_afd('cvaU+cA='), "") or "").strip()
        except Exception:
            coord_mode = ""
        if coord_mode == _afd('9gJDbgu4FHLEHtiM') and target_hwnd > 0 and events:
            try:
                win_rect = self._get_window_rect(target_hwnd)
            except Exception:
                win_rect = None
            if win_rect is not None and len(win_rect) >= 2:
                try:
                    wl = int(win_rect[0])
                    wt = int(win_rect[1])
                    for ev in events:
                        try:
                            ev[_afd('aQ==')] = int(ev.get(_afd('aQ=='), 0) or 0) + wl
                            ev[_afd('aA==')] = int(ev.get(_afd('aA=='), 0) or 0) + wt
                        except Exception:
                            pass
                except Exception:
                    pass

        self._set_playback_ui_running(True)







        loops = 1
        speed = 1.0
        try:
            from mainapp.zujian import app_settings
            s = app_settings.load_settings()
            loops = max(1, min(int(s.get(_afd('9AJlbTC/Fmb5HNmAlYyzjsAn'), 1) or 1), 999))
            speed = max(0.25, min(float(str(s.get(_afd('9AJlbTC/GljMHu2J'), _afd('IA==')) or _afd('IA=='))), 4.0))
        except Exception:
            pass
        ok = self._playback.play(
            events,
            loops=loops,
            speed=speed,
            target_hwnd=target_hwnd,
            suppress_engine=self._recorder,
            inject_mode=inject_mode,
        )
        if not ok:
            self._set_playback_ui_running(False)
            _xfbe9(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIcjlzZWLFNmCSfjO4kFHk0=')))
            return

        try:
            tip = L(_afd('dfWc1NZkkIcjlzZWLFNmCSfjAYs='))
            if target_hwnd > 0:
                tip = L(_afd('dfWc1NZkkIcjlzZWLEFxHDzhBZsBKFXhY/6e/w=='))
            self.status_summary.setText(tip)
        except Exception:
            pass

    def _on_playback_stop_clicked(self):
        if self._playback is None:
            return
        try:
            self._playback.stop()
        except Exception:
            pass

    def _on_playback_started(self, total: int):
        try:
            self.progress_playback.setRange(0, max(1, int(total)))
            self.progress_playback.setValue(0)
            self.progress_playback.setFormat(L(_afd('dfWc1NZkkIcjlzZWGk51NzP6EA==')))
        except Exception:
            pass
        try:
            self.status_summary.setText(L(_afd('dfWc1NZkkIcjlzZWGk51NzDhAYEQBA==')).format(count=total))
        except Exception:
            pass

    def _on_playback_progress(self, current: int, total: int):
        try:
            self.progress_playback.setValue(int(current))
        except Exception:
            pass

    def _on_playback_finished(self, reason: str):
        self._set_playback_ui_running(False)
        try:
            if str(reason) == _afd('cvaW+8hkh703'):
                self.status_summary.setText(L(_afd('dfWc1NZkkIcjlzZWLER9BjA=')))
                self.progress_playback.setFormat(L(_afd('dfWc1NZkkIcwlDpfH0VmDQ==')))
            elif str(reason) == _afd('Yu2U+9Rklw=='):
                self.status_summary.setText(L(_afd('dfWc1NZkkIcjlzZWLFNmByXnAYs=')))
                self.progress_playback.setFormat(L(_afd('dfWc1NZkkIcgjzhfA0V2')))
            elif str(reason) == _afd('dPSL/90='):
                self.status_summary.setText(L(_afd('dfWc1NZkkIc9lAhKBUV8HCY=')))
                self.progress_playback.setFormat(L(_afd('dfWc1NZkkIc6nztK')))
            else:
                self.status_summary.setText(L(_afd('dfWc1NZkkIcjlzZWLEZ7BjzkDIoAKEftZQ==')).format(reason=reason))
                self.progress_playback.setFormat(L(_afd('dfWc1NZkkIc1kjlGAEh3DA==')))
        except Exception:
            pass

    def _on_playback_error(self, msg: str):
        try:
            self.status_summary.setText(L(_afd('dfWc1NZkkIcjlzZWLEVgGjrlO4kJAw==')).format(msg=msg))
        except Exception:
            pass

    def _set_playback_ui_running(self, running: bool):
        try:
            self.btn_play.setVisible(not running)
            self.btn_play_stop.setVisible(running)
        except Exception:
            pass
        try:
            if hasattr(self, _afd('cvaW6ctemrY5njRbLE19DDA=')) and self.combo_inject_mode is not None:
                self.combo_inject_mode.setEnabled(not running)
        except Exception:
            pass
        if not running:
            try:
                if self._recorder is not None:
                    self._recorder.set_suppress_self(False)
            except Exception:
                pass





    def _draft_dir(self) -> str:
        



        if getattr(self, _afd('TveU78Femqw2lg=='), None) is None:
            return ""
        return card_draft_dir_for(self._node_item)

    def _draft_path_for(self, name):
        


        safe = ""
        try:
            safe = sanitize_draft_name(str(name or ""), fallback="")
        except Exception:
            safe = ""
        if not safe:
            return ""
        d = self._draft_dir()
        if not d:
            return ""
        import os as _os_dp
        return _os_dp.path.join(d, f"{safe}.jslz")

    def _save_to_node(self):
        
        ni = getattr(self, _afd('TveU78Femqw2lg=='), None)
        if ni is None:
            return
        try:
            params = getattr(ni, _afd('YfiJ6sly'), None)
        except Exception:
            params = None
        if not isinstance(params, dict):
            try:
                ni.params = {}
                params = ni.params
            except Exception:
                return
        try:
            cfg = self._collect_config()
        except Exception:
            cfg = {}
        try:
            params[_afd('9CRubiy3Gl3eHOqB')] = dict(cfg)
        except Exception:
            pass
        try:
            params[_afd('9CRubiy3FU3jHdqBlrCf')] = str(self._draft_name or "").strip()
        except Exception:
            pass
        try:
            im = str(cfg.get(_afd('ePeR7sd1rLU8nzI='), _afd('9wBVYiSbGkz9EuuP')) or _afd('9wBVYiSbGkz9EuuP'))
            params[_afd('9ypTbiGkFXDyHsmk')] = im
        except Exception:
            pass
        try:
            self.target_selector.save_to_params(params)
        except Exception:
            pass
        try:
            ni.update()
        except Exception:
            pass

    def _overwrite_draft_file(self, name) -> bool:
        



        try:
            safe = sanitize_draft_name(str(name or ""), fallback="")
        except Exception:
            safe = ""
        if not safe:
            return False
        try:
            d = self._draft_dir()
        except Exception:
            d = ""
        if not d:
            return False
        if self._recorder is None:
            return False
        try:
            events = list(self._recorder.get_event_dicts() or [])
        except Exception:
            events = []
        if not events:

            return False
        try:
            cfg = self._collect_config()
        except Exception:
            cfg = {}
        try:
            script_name = str(getattr(self._main_window, _afd('cPqP4tJkrKswiT5fBw=='), "") or "").strip()
        except Exception:
            script_name = ""
        from datetime import datetime as _dt_ow
        meta = {
            _afd('f/iW7g=='): safe,
            _afd('cuue6tBkl4cyjw=='): _dt_ow.now().isoformat(timespec=_afd('YvyY5MplgA==')),
            _afd('YvaO+cdkrKswiT5fBw=='): script_name,
            _afd('dO+e5dBekLcmlSM='): int(len(events)),
            _afd('d/aJ5sV1'): _afd('e+qX8Q=='),
            _afd('d/aJ5sV1rK42iSRGHE4='): 1,
        }
        try:
            if self._window_rect is not None and len(self._window_rect) == 4:
                meta[_afd('ZvCV78t2rKo2mCM=')] = [int(v) for v in self._window_rect]
        except Exception:
            pass
        try:
            if self._target_rect is not None and len(self._target_rect) == 4:
                meta[_afd('ZfiJ7MF1rKo2mCM=')] = [int(v) for v in self._target_rect]
        except Exception:
            pass
        try:
            raw = encode_jslz(meta, cfg, events)
        except Exception:
            return False
        try:
            import os as _os_ow
            out_path = _os_ow.path.join(d, f"{safe}.jslz")
            tmp = out_path + _afd('P+2W+w==')
            with open(tmp, _afd('Zvs=')) as f:
                f.write(raw)
            if _os_ow.path.isfile(out_path):
                try:
                    _os_ow.remove(out_path)
                except Exception:
                    pass
            _os_ow.rename(tmp, out_path)
        except Exception:
            return False
        return True

    def _apply_changes_to_draft(self):
        










        try:
            has_events = False
            try:
                if self._recorder is not None:
                    has_events = bool(self._recorder.get_event_dicts())
            except Exception:
                has_events = False
        except Exception:
            has_events = False

        if has_events:

            try:
                ok = self._on_save_draft_clicked()
            except Exception:
                ok = False
            if not ok:
                return False
            return True


        try:
            self._save_to_node()
        except Exception:
            pass
        return True

    def set_node_item(self, node_item):
        
        self._node_item = node_item
        try:
            self.target_selector.set_node_item(node_item)
        except Exception:
            pass



        if self._recorder is not None:
            try:
                self._recorder.clear_events()
            except Exception:
                pass
        try:
            self._state = _afd('eP2X7g==')
        except Exception:
            pass
        try:
            cfg = node_item.params.get(_afd('9CRubiy3Gl3eHOqB'), {}) if node_item is not None else {}
        except Exception:
            cfg = {}
        if not isinstance(cfg, dict):
            cfg = {}


        widgets_to_block = [
            self.combo_mode, self.combo_scope, self.combo_coord,
            self.cb_filter_move,
            self.cb_record_wheel, self.cb_record_mod,
            self.cb_relative_pause, self.cb_beep_start, self.cb_hide_on_record,
        ]
        if hasattr(self, _afd('cvaW6ctemrY5njRbLE19DDA=')) and self.combo_inject_mode is not None:
            widgets_to_block.append(self.combo_inject_mode)
        for w in widgets_to_block:
            try:
                w.blockSignals(True)
            except Exception:
                pass
        try:
            self._apply_config_to_ui(cfg)
            self._on_scope_changed()
            if self._recorder is not None:
                try:
                    self._recorder.set_config(self._collect_config())
                except Exception:
                    pass
        except Exception:
            pass
        finally:
            for w in widgets_to_block:
                try:
                    w.blockSignals(False)
                except Exception:
                    pass
        try:
            self._draft_name = str(node_item.params.get(_afd('9CRubiy3FU3jHdqBlrCf'), "") or "").strip() if node_item is not None else ""
        except Exception:
            self._draft_name = ""
        if self._draft_name:
            try:
                path = self._draft_path_for(self._draft_name)
            except Exception:
                path = ""
            import os as _os_set
            if path and _os_set.path.isfile(path):


                for w in widgets_to_block:
                    try:
                        w.blockSignals(True)
                    except Exception:
                        pass
                try:
                    self._load_draft_file(path, silent=True)
                finally:
                    for w in widgets_to_block:
                        try:
                            w.blockSignals(False)
                        except Exception:
                            pass
        try:
            card_id = str(getattr(node_item, _afd('cviJ7/tolw=='), "") or "").strip() if node_item is not None else ""
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass


        try:
            if self._recorder is not None:
                self._dirty_snapshot_count = int(self._recorder.get_event_count() or 0)
            else:
                self._dirty_snapshot_count = 0
        except Exception:
            self._dirty_snapshot_count = 0
        try:
            params_src = getattr(node_item, _afd('YfiJ6sly'), {}) or {}
            self.target_selector.load_from_params(params_src)
        except Exception:
            pass
        try:
            mark_clean(self)
        except Exception:
            pass
        try:
            self._refresh_button_states()
        except Exception:
            pass
        try:
            self._refresh_status_text()
        except Exception:
            pass

    def _load_draft_file(self, path, silent=False):
        
        try:
            if self._recorder is None:
                if not silent:
                    try:
                        QMessageBox.warning(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc/lDZLLE59NzD5A4YKEg==')))
                    except Exception:
                        pass
                return False
            with open(path, _afd('Y/s=')) as f:
                raw = f.read()
        except Exception as e:
            if not silent:
                try:
                    QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIchnjZLLEZ7BDDIAo4NGw==')).format(e=e))
                except Exception:
                    pass
            return False
        try:
            obj = decode_jslz(raw)
        except Exception as e:
            if not silent:
                try:
                    QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIc3njRAF0VNDjT+CA==')).format(e=e))
                except Exception:
                    pass
            return False
        events = obj.get(_afd('dO+e5dBy')) or []
        cfg = obj.get(_afd('cvaV7c1m')) or {}
        meta = obj.get(_afd('fPyP6g==')) or {}
        try:
            self._recorder.load_events(events)
        except Exception as e:
            if not silent:
                try:
                    QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIc/lDZLLEVkDTvjF7ACFkjs')).format(e=e))
                except Exception:
                    pass
            return False
        widgets_to_block = [
            self.combo_mode, self.combo_scope, self.combo_coord,
            self.cb_filter_move,
            self.cb_record_wheel, self.cb_record_mod,
            self.cb_relative_pause, self.cb_beep_start, self.cb_hide_on_record,
        ]
        if hasattr(self, _afd('cvaW6ctemrY5njRbLE19DDA=')) and self.combo_inject_mode is not None:
            widgets_to_block.append(self.combo_inject_mode)
        for w in widgets_to_block:
            try:
                w.blockSignals(True)
            except Exception:
                pass
        try:
            self._apply_config_to_ui(cfg)
            try:
                self._on_scope_changed()
            except Exception:
                pass
            try:
                self._recorder.set_config(self._collect_config())
            except Exception:
                pass
        finally:
            for w in widgets_to_block:
                w.blockSignals(False)
        try:
            self._state = _afd('Yu2U+9Rklw==')
        except Exception:
            pass
        try:
            wr = meta.get(_afd('ZvCV78t2rKo2mCM=')) if isinstance(meta, dict) else None
            if wr is not None and len(wr) == 4:
                if int(wr[2]) - int(wr[0]) > 0 and int(wr[3]) - int(wr[1]) > 0:
                    self._window_rect = tuple(int(v) for v in wr)
        except Exception:
            pass
        try:
            tr = meta.get(_afd('ZfiJ7MF1rKo2mCM=')) if isinstance(meta, dict) else None
            if tr is not None and len(tr) == 4:
                if int(tr[2]) - int(tr[0]) > 0 and int(tr[3]) - int(tr[1]) > 0:
                    self._target_rect = tuple(int(v) for v in tr)
        except Exception:
            pass
        try:
            self._fill_table_from_engine()
        except Exception:
            pass



        try:
            self._refresh_inject_mode_options_for_events(events)
        except Exception:
            pass
        try:
            self._refresh_button_states()
        except Exception:
            pass
        try:
            import os as _os_ld
            nm = _os_ld.path.basename(path)
            self.status_summary.setText(L(_afd('dfWc1NZkkIc/lDZLFkRNCTbjDYAKKEftZQ==')).format(name=nm, count=len(events)))
        except Exception:
            pass


        try:
            self._dirty_snapshot_count = int(len(events))
        except Exception:
            self._dirty_snapshot_count = 0
        try:
            mark_clean(self)
        except Exception:
            pass
        return True

    def _apply_config_to_ui(self, cfg):
        
        if not isinstance(cfg, dict):
            return
        try:
            def _set_combo_text(c, text):
                try:
                    idx2 = c.findText(str(text))
                    if idx2 >= 0:
                        c.setCurrentIndex(idx2)
                except Exception:
                    pass
            if _afd('fPaf7g==') in cfg:
                _set_combo_text(self.combo_mode, cfg[_afd('fPaf7g==')])
            if _afd('YvqU+8E=') in cfg:
                _set_combo_text(self.combo_scope, cfg[_afd('YvqU+8E=')])
            if _afd('cvaU+cA=') in cfg:
                _set_combo_text(self.combo_coord, cfg[_afd('cvaU+cA=')])
            if _afd('ePeR7sd1rLU8nzI=') in cfg and hasattr(self, _afd('cvaW6ctemrY5njRbLE19DDA=')):
                _set_combo_text(self.combo_inject_mode, cfg[_afd('ePeR7sd1rLU8nzI=')])
            def _set_check(cb, key):
                if key in cfg and cb is not None:
                    try:
                        cb.setChecked(bool(cfg[key]))
                    except Exception:
                        pass
            _set_check(self.cb_filter_move, _afd('d/CX/8FzrLU8jTI='))
            _set_check(self.cb_record_wheel, _afd('Y/yY5NZlrK87njJD'))
            _set_check(self.cb_record_mod, _afd('Y/yY5NZlrLU8nw=='))
            _set_check(self.cb_relative_pause, _afd('cOyP5Ptxkq0gnghJHENnGzn4F5s='))
            _set_check(self.cb_beep_start, _afd('c/ye+w=='))
            _set_check(self.cb_hide_on_record, _afd('efCf7vtunYchnjRAAUQ='))
        except Exception:
            pass

    def _on_save_draft_clicked(self):
        






        try:
            if self._recorder is None:
                try:
                    QMessageBox.warning(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIcgmiFKLE59NzD5A4YKEg==')))
                except Exception:
                    pass
                return False
            d = self._draft_dir()
            if not d:
                try:
                    msg = L(_afd('dfWc1NZkkIcgmiFKLE59Nzb2Fos=')) if getattr(self, _afd('TveU78Femqw2lg=='), None) is None else L(_afd('dfWc1NZkkIcgmiFKLE59Nyb0FoYUAw=='))
                    QMessageBox.warning(self, L(_afd('fOqc1NBogw==')), msg)
                except Exception:
                    pass
                return False
            try:
                events = list(self._recorder.get_event_dicts() or [])
            except Exception:
                events = []
            if not events:
                try:
                    QMessageBox.information(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIcgmiFKLE59NzDhAYEQBA==')))
                except Exception:
                    pass
                return False
            try:
                cfg = self._collect_config()
            except Exception:
                cfg = {}





            save_mode = _afd('cOqQ1Mpgnr0=')
            try:
                import os as _os_mode
                existing_path = ""
                if self._draft_name:
                    existing_path = self._draft_path_for(self._draft_name)
                if existing_path and _os_mode.path.isfile(existing_path):

                    box = QMessageBox(self)
                    box.setWindowTitle(L(_afd('dfWc1NZkkIcgmiFKLEFxHDz4CrAQHlXsdA==')))
                    box.setText(
                        L(_afd('dfWc1NZkkIcgmiFKLEFxHDz4CrAFBErfd/SP')).format(name=self._draft_name)
                    )
                    box.setIcon(QMessageBox.Question)
                    btn_new = box.addButton(L(_afd('dfWc1NZkkIcgmiFKLEFhNzvyEw==')), QMessageBox.AcceptRole)
                    btn_overwrite = box.addButton(L(_afd('dfWc1NZkkIc8jTJdBFJ7HDA=')), QMessageBox.DestructiveRole)
                    btn_cancel = box.addButton(L(_afd('c+2V1Mdgnbs2lw==')), QMessageBox.RejectRole)
                    box.setDefaultButton(btn_new)
                    box.exec()
                    clicked = box.clickedButton()
                    if clicked == btn_new:
                        save_mode = _afd('cOqQ1Mpgnr0=')
                    elif clicked == btn_overwrite:
                        save_mode = _afd('fu+e+dNzmqw2')
                    else:
                        save_mode = _afd('cviV6MFt')
            except Exception:
                save_mode = _afd('cOqQ1Mpgnr0=')

            if save_mode == _afd('cviV6MFt'):
                try:
                    self.status_summary.setText(L(_afd('dfWc1NZkkIcgmiFKLENzBjbyCIMBEw==')))
                except Exception:
                    pass
                return False

            suggested = default_draft_name()
            if save_mode == _afd('fu+e+dNzmqw2'):

                safe = sanitize_draft_name(str(self._draft_name or ""), fallback=suggested)
                if not safe:
                    return False
            else:

                try:
                    name, ok = QInputDialog.getText(
                        self, L(_afd('dfWc1NZkkIcgmiFKLEFxHDz4CrAQHlXsdA==')),
                        L(_afd('dfWc1NZkkIc6lSdaB39zCyH+C4E7GUDtdA==')),
                        text=suggested,
                    )
                except Exception:
                    name, ok = (suggested, True)
                if not ok:
                    return False
                safe = sanitize_draft_name(str(name or ""), fallback=suggested)
                if not safe:
                    return False
            import os as _os2
            out_path = _os2.path.join(d, f"{safe}.jslz")
            try:
                script_name = str(getattr(self._main_window, _afd('cPqP4tJkrKswiT5fBw=='), "") or "").strip()
            except Exception:
                script_name = ""
            from datetime import datetime as _dt2
            meta = {
                _afd('f/iW7g=='): safe,
                _afd('cuue6tBkl4cyjw=='): _dt2.now().isoformat(timespec=_afd('YvyY5MplgA==')),
                _afd('YvaO+cdkrKswiT5fBw=='): script_name,
                _afd('dO+e5dBekLcmlSM='): int(len(events)),
                _afd('d/aJ5sV1'): _afd('e+qX8Q=='),
                _afd('d/aJ5sV1rK42iSRGHE4='): 1,
            }



            try:
                if self._window_rect is not None and len(self._window_rect) == 4:
                    meta[_afd('ZvCV78t2rKo2mCM=')] = [int(v) for v in self._window_rect]
            except Exception:
                pass
            try:
                if self._target_rect is not None and len(self._target_rect) == 4:
                    meta[_afd('ZfiJ7MF1rKo2mCM=')] = [int(v) for v in self._target_rect]
            except Exception:
                pass
            try:
                raw = encode_jslz(meta, cfg, events)
            except Exception as e:
                try:
                    QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIc2lTRAF0VNDjT+CA==')).format(e=e))
                except Exception:
                    pass
                return False
            try:
                tmp = out_path + _afd('P+2W+w==')
                with open(tmp, _afd('Zvs=')) as f:
                    f.write(raw)
                if _os2.path.isfile(out_path):
                    try:
                        _os2.remove(out_path)
                    except Exception:
                        pass
                _os2.rename(tmp, out_path)
            except Exception as e:
                try:
                    QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIckiT5bFn90CTz7')).format(e=e))
                except Exception:
                    pass
                return False
            try:

                self._draft_name = str(safe or "").strip()
            except Exception:
                self._draft_name = ""


            try:
                if getattr(self, _afd('TveU78Femqw2lg=='), None) is not None:
                    self._save_to_node()
            except Exception:
                pass

            try:
                mark_clean(self)
            except Exception:
                pass
            try:
                if save_mode == _afd('fu+e+dNzmqw2'):
                    self.status_summary.setText(L(_afd('dfWc1NZkkIchnidDEkN3DArxCZs=')).format(name=safe, count=len(events)))
                else:
                    self.status_summary.setText(L(_afd('dfWc1NZkkIcgmiFKF390BSE=')).format(name=safe, count=len(events)))
            except Exception:
                pass
            return True
        except Exception as e:
            try:
                QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIcgmiFKLEZzATk=')).format(e=e))
            except Exception:
                pass
            return False

    def _on_open_draft_clicked(self):
        
        try:
            if self._recorder is None:
                try:
                    QMessageBox.warning(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc8izJBLE59NzD5A4YKEg==')))
                except Exception:
                    pass
                return
            d = self._draft_dir()
            if not d:
                try:
                    msg = L(_afd('dfWc1NZkkIc8izJBLE59Nzb2Fos=')) if getattr(self, _afd('TveU78Femqw2lg=='), None) is None else L(_afd('dfWc1NZkkIc8izJBLE59Nyb0FoYUAw=='))
                    QMessageBox.warning(self, L(_afd('fOqc1NBogw==')), msg)
                except Exception:
                    pass
                return
            import os as _os3
            if not _os3.path.isdir(d):
                try:
                    QMessageBox.information(self, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc8izJBLE59NzH+Fg==')))
                except Exception:
                    pass
                return
            try:
                path, _flt = QFileDialog.getOpenFileName(
                    self, L(_afd('dfWc1NZkkIc8izJBLEFxHDz4CrAQHlXsdA==')), d, L(_afd('dfWc1NZkkIc1kjtKLEZ7BCHyFg==')),
                )
            except Exception:
                path = ""
            if not path:
                return
            try:
                existing = int(self._recorder.get_event_count() or 0)
            except Exception:
                existing = 0
            if existing > 0:
                try:
                    ret = QMessageBox.question(
                        self, L(_afd('dfWc1NZkkIchnidDEkN3Nzb4CokNBUzfZfCP58E=')),
                        L(_afd('dfWc1NZkkIchnidDEkN3Nzb4CokNBUzfd/SP')).format(count=existing),
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.No,
                    )
                except Exception:
                    ret = QMessageBox.No
                if ret != QMessageBox.Yes:
                    return
            if self._load_draft_file(path, silent=False):
                try:
                    import os as _os_open
                    base = _os_open.path.basename(path)
                    name = _os_open.path.splitext(base)[0]
                    self._draft_name = sanitize_draft_name(name, fallback="")
                except Exception:
                    pass
        except Exception as e:
            try:
                QMessageBox.critical(self, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIc8izJBLEZzATk=')).format(e=e))
            except Exception:
                pass






def load_draft_into_node(node_item, main_window, parent=None):
    




    if node_item is None:
        return False
    mw = main_window
    if mw is None:
        try:
            mw = getattr(node_item, _afd('Yvqe5cE='), None)
            if mw is not None and hasattr(mw, _afd('Z/Ce/Nc=')):
                vw = mw.views()[0] if mw.views() else None
                if vw is not None:
                    mw = vw.window() or vw
        except Exception:
            mw = None
    if mw is None:
        return False
    try:
        script_name = str(getattr(mw, _afd('cPqP4tJkrKswiT5fBw=='), "") or "").strip()
    except Exception:
        script_name = ""
    if not script_name:
        try:
            QMessageBox.warning(parent, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc/lDZLLE59Nyb0FoYUAw==')))
        except Exception:
            pass
        return False
    try:
        d = card_draft_dir_for(node_item)
    except Exception:
        d = ""
    if not d:
        try:
            QMessageBox.warning(parent, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc/lDZLLE59NzH+Fg==')))
        except Exception:
            pass
        return False
    try:
        path, _flt = QFileDialog.getOpenFileName(
            parent, L(_afd('dfWc1NZkkIc/lDZLLEFxHDz4CrAQHlXsdA==')), d, L(_afd('dfWc1NZkkIc1kjtKLEZ7BCHyFg==')),
        )
    except Exception:
        path = ""
    if not path:
        return False
    try:
        with open(path, _afd('Y/s=')) as f:
            raw = f.read()
    except Exception as e:
        try:
            QMessageBox.critical(parent, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIchnjZLLEZ7BDDIAo4NGw==')).format(e=e))
        except Exception:
            pass
        return False
    try:
        obj = decode_jslz(raw)
    except Exception as e:
        try:
            QMessageBox.critical(parent, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIc3njRAF0VNDjT+CA==')).format(e=e))
        except Exception:
            pass
        return False
    cfg = obj.get(_afd('cvaV7c1m')) or {}
    if not isinstance(cfg, dict):
        cfg = {}
    try:
        import os as _os_lf
        base = _os_lf.path.basename(path)
        name = _os_lf.path.splitext(base)[0]
        safe_name = sanitize_draft_name(name, fallback="")
    except Exception:
        safe_name = ""
    try:
        params = getattr(node_item, _afd('YfiJ6sly'), None)
        if not isinstance(params, dict):
            try:
                node_item.params = {}
                params = node_item.params
            except Exception:
                params = None
        if not isinstance(params, dict):
            try:
                QMessageBox.critical(parent, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIcjmiVOHlNNHTvgFoYQFkPsdA==')))
            except Exception:
                pass
            return False
        params[_afd('9CRubiy3Gl3eHOqB')] = dict(cfg)
        params[_afd('9CRubiy3FU3jHdqBlrCf')] = str(safe_name or "").strip()
        try:
            im = str(cfg.get(_afd('ePeR7sd1rLU8nzI='), _afd('9wBVYiSbGkz9EuuP')) or _afd('9wBVYiSbGkz9EuuP'))
            params[_afd('9ypTbiGkFXDyHsmk')] = im
        except Exception:
            pass
    except Exception as e:
        try:
            QMessageBox.critical(parent, L(_afd('dfWc1NZkkIc2iSVAAQ==')), L(_afd('dfWc1NZkkIcjmiVOHlNNHyf+EIo7EUDpfQ==')).format(e=e))
        except Exception:
            pass
        return False
    try:
        node_item.update()
    except Exception:
        pass
    try:
        if hasattr(mw, _afd('fvek+MV3lg==')):
            mw.on_save()
    except Exception:
        pass
    try:
        QMessageBox.information(parent, L(_afd('fOqc1NBogw==')), L(_afd('dfWc1NZkkIc/lDZLFkRNDjjj')).format(name=safe_name))
    except Exception:
        pass
    return True


def show_script_recording_dialog(parent=None, main_window=None):
    
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(parent)
    except Exception:
        pass

    dlg = ScriptRecordingDialog(parent=parent, main_window=main_window)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        if main_window is not None and hasattr(main_window, _afd('Y/yc4td1lqoMnThDH09lNyL+CosLAA==')):
            main_window.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
    return dlg









try:
    import ctypes
    from ctypes import wintypes
    _HAS_WIN32 = hasattr(ctypes, _afd('ZvCV78ht')) and hasattr(ctypes.windll, _afd('ZOqe+Zcz'))
except Exception:
    _HAS_WIN32 = False
    wintypes = None



_x7f91 = 0x0312


_x534c = 0xA701
_x0bb7 = 0xA702
_x5ba2 = 0xA703

_x5777 = 0xA704
_x0fe2 = 0xA705


_x140d = {
    _x534c: _afd('9hpWYjCvFmXGHt+ZlpySjfIc'),
    _x0bb7: _afd('9hpWYjCvFmXGHt+ZlbqQjdQL'),
    _x5ba2: _afd('9hpWYjCvFmXGHt+Zlq+EjuMf'),
    _x5777: _afd('9hpWYjCvFkPNHcOR'),
    _x0fe2: _afd('9hpWYjCvFlnPHfqNlruMjsEp'),
}


def _x8c12():
    
    try:
        from mainapp.zujian import app_settings
        return dict(app_settings.load_settings())
    except Exception:
        return {}


def _x10c0(setting_key: str, fallback: str) -> str:
    
    try:
        from mainapp.zujian.hotkey_config import normalize_hotkey_text
        s = _x8c12().get(setting_key)
        norm = normalize_hotkey_text(s)
        if norm:
            return norm
    except Exception:
        pass
    return fallback


def _x7819(setting_key: str, default: bool = True) -> bool:
    



    try:
        from mainapp.zujian import app_settings
        return bool(app_settings.load_settings().get(setting_key, default))
    except Exception:
        return default



def show_script_recording_editor(view, node_item):
    
    if view is None or node_item is None:
        return None

    try:
        params = getattr(node_item, _afd('YfiJ6sly'), None) or {}
        if str(params.get(_afd('9CRubiy3FGnoHsmk'), "") or "") == _afd('It0eJB/pRHe2RsLK+5Y='):
            from mainapp.zujian.pathfinding_recording import show_pathfinding_recording_editor
            return show_pathfinding_recording_editor(view, node_item)
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    try:
        host = view.window() or view
    except Exception:
        host = view
    dlg = ScriptRecordingDialog(parent=host, main_window=host)
    try:
        dlg._view = view
    except Exception:
        pass
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        dlg._apply_theme_now()
    except Exception:
        pass
    try:
        dlg.set_node_item(node_item)
    except Exception:
        pass
    try:
        view._script_recording_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        if host is not None and hasattr(host, _afd('Y/yc4td1lqoMnThDH09lNyL+CosLAA==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
    return dlg

class _x078c(QAbstractNativeEventFilter):
    

    def __init__(self):
        super().__init__()
        self._installed = False
        self._callbacks = {}
        self._registered_ids = set()

    def bind(self, hotkey_id, callback):
        self._callbacks[hotkey_id] = callback

    def install(self):
        if self._installed:
            return True


        try:
            from mainapp.script_engine.hotkeys import hotkeys_enabled
            if not hotkeys_enabled():
                return False
        except Exception:
            pass
        if not _HAS_WIN32:
            return False
        ok = True
        try:
            settings = _x8c12()
            from mainapp.zujian.hotkey_config import hotkey_to_win32
            user32 = ctypes.windll.user32

            for hid in list(self._callbacks.keys()):
                setting_key = _x140d.get(hid)
                text = settings.get(setting_key) if setting_key else None
                reg = hotkey_to_win32(text) if text else None
                if reg is None:

                    ok = False
                    break
                mods, vk = reg
                if not user32.RegisterHotKey(None, hid, mods, vk):
                    ok = False
                    break
                self._registered_ids.add(hid)
        except Exception:
            ok = False
        if not ok:
            self._cleanup_registered()
            return False
        try:
            QApplication.instance().installNativeEventFilter(self)
        except Exception:
            self._cleanup_registered()
            return False
        self._installed = True
        return True

    def reload(self):
        



        self.uninstall()
        return self.install()

    def uninstall(self):
        if not self._installed:
            return
        self._cleanup_registered()
        try:
            QApplication.instance().removeNativeEventFilter(self)
        except Exception:
            pass
        self._installed = False

    def _cleanup_registered(self):
        if not _HAS_WIN32:
            self._registered_ids.clear()
            return
        try:
            user32 = ctypes.windll.user32
            for hid in list(self._registered_ids):
                try:
                    user32.UnregisterHotKey(None, int(hid))
                except Exception:
                    pass
        except Exception:
            pass
        self._registered_ids.clear()

    def nativeEventFilter(self, eventType, message):
        try:
            if eventType not in (b"windows_generic_MSG", b"windows_dispatcher_MSG", _afd('ZvCV78t2gIc0njlKAUlxNxjEIw=='), _afd('ZvCV78t2gIc3kiRfElRxADDlO6I3MA==')):
                return False, 0
            try:
                msg = wintypes.MSG.from_address(int(message))
            except Exception:
                return False, 0
            if int(msg.message) != _x7f91:
                return False, 0



            try:
                from mainapp.script_engine.hotkeys import hotkeys_enabled
                if not hotkeys_enabled():
                    return False, 0
            except Exception:
                pass
            try:
                hid = int(msg.wParam)
            except Exception:
                return False, 0
            cb = self._callbacks.get(hid)
            if cb is None:
                return False, 0
            try:
                cb()
            except Exception:
                pass
            return True, 0
        except Exception:
            return False, 0




