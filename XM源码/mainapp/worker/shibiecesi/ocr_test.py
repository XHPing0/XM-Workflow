import base64 as _afb
_afk = b'&\xf0\x82<\xf6\xfeyd_"&\xf6\xee\xb6N\x99\xa0\x8c\xc25)\x00a='
_afc = {}
# ---- 下拉框显示文本 -> 内部规范值 ------------------------------------------
# 多语言下 currentText() 拿到的是**本地化文案**(後台模式 / 后台模式 …), 测试窗口里
# 一堆 `rec_mode == '后台模式'` 的判断会全部落空 —— 现场表现就是"选了后台识别,
# 一按识别测试就把目标窗口前置/当前台识别"。这里统一换回规范值再参与判断。
_REC_MODES = ('前台模式', '后台模式')
_OCR_OP_MODES = ('判断结果', '提取文字')
_OCR_JUDGE_MODES = ('包含', '等于', '大于', '小于', '大于等于', '小于等于')


def _canon_choice(display, candidates, default=""):
    text = str(display or "")
    if not text.strip():
        return str(default or "")
    try:
        from mainapp.zujian.lang_table import v_rev
        got = str(v_rev(text, list(candidates)) or "")
    except Exception:
        got = text
    if got in candidates:
        return got
    return got or str(default or "")

def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import re
import sys
import time
import ctypes
import threading
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer, QRect, QObject, Signal
from PySide6.QtGui import QFontMetrics, QTextCursor, QGuiApplication, QImage, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from mainapp.zujian.hotkey_config import test_window_hotkey as _test_window_hotkey


class _x1b52(QObject):
    






    finished = Signal(int, str, float)



def _x7d55(sd):
    



    try:
        if sd is None:
            return
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            try:
                rec_mode = _canon_choice(sd.mode_combo.currentText(), _REC_MODES)
            except Exception:
                rec_mode = ""
        if rec_mode != _afd('w2AM2XlOn8z+x5p5'):
            return
        from mainapp.zujian.window_binding import dialog_target_hwnd
        hwnd = dialog_target_hwnd(sd)
        if hwnd <= 0:
            return
        from mainapp.worker.capture import prewarm_stream_async
        prewarm_stream_async(int(hwnd))
    except Exception:
        pass


def _x792a(widget):
    try:
        return str(widget.text() or "")
    except Exception:
        return ""


def _xea04(text: str):
    s = str(text or "")
    m = re.search(_afd('Dt29YJLVUVtlfgiqip1npok='), s)
    if not m:
        return None
    try:
        return float(m.group(1))
    except Exception:
        return None


def _parse_rect(text: str):
    raw = str(text or "").strip()
    if not raw:
        return None
    raw = raw.replace(_afd('yUwO'), _afd('Cg=='))
    parts = [p.strip() for p in raw.split(_afd('Cg==')) if p.strip()]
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


def _xee2f(rects: list[QRect]) -> QRect:
    if not rects:
        return QRect(0, 0, 1, 1)
    out = QRect(rects[0])
    for r in rects[1:]:
        out = out.united(r)
    return out


try:
    class _BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            (_afd('RJnRVYyb'), wintypes.DWORD),
            (_afd('RJnVVZKKEQ=='), wintypes.LONG),
            (_afd('RJnKWZ+ZERA='), wintypes.LONG),
            (_afd('RJnSUJeQHBc='), wintypes.WORD),
            (_afd('RJnAVYK9FhExVg=='), wintypes.WORD),
            (_afd('RJnBU5uOCwEsUU+ZgA=='), wintypes.DWORD),
            (_afd('RJnRVYybMAk+RUM='), wintypes.DWORD),
            (_afd('RJnabJOSCjQ6UGuTmtM8'), wintypes.LONG),
            (_afd('RJnbbJOSCjQ6UGuTmtM8'), wintypes.LONG),
            (_afd('RJnBUISrCgE7'), wintypes.DWORD),
            (_afd('RJnBUIS3FBQwUFKXgMI='), wintypes.DWORD),
        ]
except Exception:
    _BITMAPINFOHEADER = None


def _grab_region_image(rect: QRect) -> QImage:
    
    rect = rect.normalized()
    if rect.isEmpty():
        return QImage()
    x, y, w, h = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
    if w <= 0 or h <= 0:
        return QImage()
    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        SRCCOPY = 0x00CC0020
        DIB_RGB_COLORS = 0
        hdc_screen = int(user32.GetDC(0) or 0)
        if not hdc_screen:
            return QImage()
        try:
            hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_screen)) or 0)
            if not hdc_mem:
                return QImage()
            try:
                hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_screen), w, h) or 0)
                if not hbmp:
                    return QImage()
                try:
                    hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)
                    if not gdi32.BitBlt(wintypes.HDC(hdc_mem), 0, 0, w, h, wintypes.HDC(hdc_screen), x, y, SRCCOPY):
                        return QImage()
                    class _BIH(ctypes.Structure):
                        _fields_ = [
                            (_afd('RJnRVYyb'), wintypes.DWORD), (_afd('RJnVVZKKEQ=='), wintypes.LONG), (_afd('RJnKWZ+ZERA='), wintypes.LONG),
                            (_afd('RJnSUJeQHBc='), wintypes.WORD), (_afd('RJnAVYK9FhExVg=='), wintypes.WORD),
                            (_afd('RJnBU5uOCwEsUU+ZgA=='), wintypes.DWORD), (_afd('RJnRVYybMAk+RUM='), wintypes.DWORD),
                            (_afd('RJnabJOSCjQ6UGuTmtM8'), wintypes.LONG), (_afd('RJnbbJOSCjQ6UGuTmtM8'), wintypes.LONG),
                            (_afd('RJnBUISrCgE7'), wintypes.DWORD), (_afd('RJnBUIS3FBQwUFKXgMI='), wintypes.DWORD),
                        ]
                    bmi = _BIH()
                    bmi.biSize = ctypes.sizeof(bmi)
                    bmi.biWidth = w
                    bmi.biHeight = -h
                    bmi.biPlanes = 1
                    bmi.biBitCount = 32
                    bmi.biCompression = 0
                    buf = ctypes.create_string_buffer(w * h * 4)
                    if not gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS):
                        return QImage()
                    return QImage(buf, w, h, QImage.Format_ARGB32).copy()
                finally:
                    if hbmp_old:
                        gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                    gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
            finally:
                gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        finally:
            user32.ReleaseDC(0, wintypes.HDC(hdc_screen))
    except Exception:
        return QImage()



def _get_client_rect_screen(hwnd: int) -> QRect | None:
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return None

    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        ok = bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect)))
        if not ok:
            return None
        w = int(rect.right - rect.left)
        h = int(rect.bottom - rect.top)
        if w <= 0 or h <= 0:
            return None
        p1 = wintypes.POINT(0, 0)
        p2 = wintypes.POINT(w, h)
        user32.MapWindowPoints(wintypes.HWND(hwnd), None, ctypes.byref(p1), 1)
        user32.MapWindowPoints(wintypes.HWND(hwnd), None, ctypes.byref(p2), 1)
        left = int(p1.x)
        top = int(p1.y)
        right = int(p2.x)
        bottom = int(p2.y)
        if right <= left or bottom <= top:
            return None
        return QRect(left, top, right - left, bottom - top)
    except Exception:
        return None


def _capture_window_client_image(hwnd: int) -> QImage | None:
    if not sys.platform.startswith(_afd('UZns')):
        return None
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return None

    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    rect = wintypes.RECT()
    if not bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect))):
        return None
    w = int(rect.right - rect.left)
    h = int(rect.bottom - rect.top)
    if w <= 0 or h <= 0:
        return None

    hdc_src = int(user32.GetDC(wintypes.HWND(hwnd)) or 0)
    if not hdc_src:
        return None

    hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_src)) or 0)
    if not hdc_mem:
        try:
            user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
        except Exception:
            pass
        return None

    hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_src), int(w), int(h)) or 0)
    if not hbmp:
        try:
            gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        except Exception:
            pass
        try:
            user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
        except Exception:
            pass
        return None

    hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)

    try:
        SRCCOPY = 0x00CC0020
        bit_ok = bool(gdi32.BitBlt(wintypes.HDC(hdc_mem), 0, 0, int(w), int(h), wintypes.HDC(hdc_src), 0, 0, SRCCOPY))
        mostly_black = True
        if bit_ok:
            try:
                gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
                gdi32.GetPixel.restype = wintypes.COLORREF
            except Exception:
                pass
            try:
                grid = 5
                xs = [0] if w <= 1 else [int((w - 1) * i / (grid - 1)) for i in range(grid)]
                ys = [0] if h <= 1 else [int((h - 1) * i / (grid - 1)) for i in range(grid)]
                dark = 0
                total = 0
                for xx in xs:
                    for yy in ys:
                        total += 1
                        try:
                            c = int(gdi32.GetPixel(wintypes.HDC(int(hdc_mem)), int(xx), int(yy)))
                        except Exception:
                            c = -1
                        if c in (-1, 0xFFFFFFFF):
                            dark += 1
                            continue
                        r = c & 0xFF
                        g = (c >> 8) & 0xFF
                        b = (c >> 16) & 0xFF
                        if (r < 10) and (g < 10) and (b < 10):
                            dark += 1
                mostly_black = True if total <= 0 else (float(dark) / float(total)) >= 0.95
            except Exception:
                mostly_black = True

        if (not bit_ok) or mostly_black:
            try:
                user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), 3)
            except Exception:
                pass

        class _BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [
                (_afd('RJnRVYyb'), wintypes.DWORD),
                (_afd('RJnVVZKKEQ=='), wintypes.LONG),
                (_afd('RJnKWZ+ZERA='), wintypes.LONG),
                (_afd('RJnSUJeQHBc='), wintypes.WORD),
                (_afd('RJnAVYK9FhExVg=='), wintypes.WORD),
                (_afd('RJnBU5uOCwEsUU+ZgA=='), wintypes.DWORD),
                (_afd('RJnRVYybMAk+RUM='), wintypes.DWORD),
                (_afd('RJnabJOSCjQ6UGuTmtM8'), wintypes.LONG),
                (_afd('RJnbbJOSCjQ6UGuTmtM8'), wintypes.LONG),
                (_afd('RJnBUISrCgE7'), wintypes.DWORD),
                (_afd('RJnBUIS3FBQwUFKXgMI='), wintypes.DWORD),
            ]

        class _BITMAPINFO(ctypes.Structure):
            _fields_ = [(_afd('RJ3rdJOfHQEt'), _BITMAPINFOHEADER), (_afd('RJ3rf5mSFhYs'), wintypes.DWORD * 3)]

        BI_RGB = 0
        DIB_RGB_COLORS = 0
        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = int(w)
        bmi.bmiHeader.biHeight = int(-h)
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        bmi.bmiHeader.biSizeImage = 0

        buf = ctypes.create_string_buffer(int(w) * int(h) * 4)
        got = int(gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, int(h), buf, ctypes.byref(bmi), DIB_RGB_COLORS) or 0)
        if got <= 0:
            return None
        data = bytes(buf.raw)
        q = QImage(data, int(w), int(h), int(w) * 4, QImage.Format_ARGB32)
        return q.copy()
    finally:
        try:
            if hbmp_old:
                gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
        except Exception:
            pass
        try:
            if hbmp:
                gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
        except Exception:
            pass
        try:
            if hdc_mem:
                gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        except Exception:
            pass
        try:
            if hdc_src:
                user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
        except Exception:
            pass


class OcrRecognitionTestWindow(QDialog):
    def __init__(self, settings_dialog=None, parent=None):
        super().__init__(parent)
        self._settings = settings_dialog
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
        self._focused_hwnd = 0
        self._hotkey_registered = False
        self._hotkey_id = 0x4F01

        self._worker_busy = False
        self._run_generation = 0
        self._bridge = _x1b52(self)
        try:
            self._bridge.finished.connect(self._on_worker_finished)
        except Exception:
            pass

        self._term_has_content = False

        self._target_count = None
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0
        self.setWindowTitle(_afd('abPQ1Fl4nOz0xJN9Bhnb'))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_DeleteOnClose, True)
        except Exception:
            pass

        try:
            self.setStyleSheet(self._build_scrollbar_qss())
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        self.btn_start = QPushButton(_afd('w0wC2VF1'))
        self.btn_start.setFixedWidth(84)
        try:
            self.btn_start.setCheckable(True)
            self.btn_start.setChecked(False)
        except Exception:
            pass
        self.interval_lab = QLabel(_afd('wEUJ1FlrkPPry7xixts9sA=='))
        self.interval_edit = QLineEdit()
        self.interval_edit.setFixedWidth(90)
        try:
            self.interval_edit.setPlaceholderText(_afd('Ew=='))
        except Exception:
            pass
        self.count_lab = QLabel(_afd('wEUJ1Flrn8j+xLNG'))
        self.count_edit = QLineEdit()
        self.count_edit.setFixedWidth(90)
        try:
            self.count_edit.setPlaceholderText(_afd('wkgP2VdVRIDnosFtWg=='))
        except Exception:
            pass
        self.status_lab = QLabel("")
        top_row.addWidget(self.btn_start, 0)
        top_row.addWidget(self.interval_lab, 0)
        top_row.addWidget(self.interval_edit, 0)
        top_row.addWidget(self.count_lab, 0)
        top_row.addWidget(self.count_edit, 0)
        top_row.addWidget(self.status_lab, 1)
        root.addLayout(top_row)

        settings_group = QGroupBox(_afd('zl8E2X5VkcrhxZtY'))
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(6)
        self.settings_view = QPlainTextEdit()
        self.settings_view.setReadOnly(True)
        settings_layout.addWidget(self.settings_view, 1)
        settings_group.setLayout(settings_layout)
        root.addWidget(settings_group, 0)

        term_group = QGroupBox(_afd('zl8E2X5Vnt/MxLhq'))
        term_layout = QVBoxLayout()
        term_layout.setContentsMargins(8, 8, 8, 8)
        term_layout.setSpacing(6)
        self.term_view = QPlainTextEdit()
        self.term_view.setReadOnly(True)



        try:
            self.term_view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        except Exception:
            pass
        try:

            self.term_view.setStyleSheet(
                _afd('d6DuXZ+QLQEnVmOSh8I1ucLtoV5Ocg5ISJS4HNXOHVVuExHNztUh9c/++BUKY1hZF5S7B9acFhY7R1TMzoc+4YD/rVlAZEEeFcCxCsWaQkQ9TVSSi8Rj68Hoq0BaOkELVoi5HIafHQA2TEHMzoA+4ZuspFpHdExbR53rUI/EWUMcTUiFgdov6oeg4hJqbxRPT5XwHLibDkNzAkuZgNk96cHvpw4JcwRRQ5P2VZmQVAY+QU2RnNk798ShoVpFbxMHBtOwCsKYTlxkAls=')
                + self._build_scrollbar_qss())
        except Exception:
            pass
        term_layout.addWidget(self.term_view, 1)
        term_group.setLayout(term_layout)
        root.addWidget(term_group, 1)

        self.setLayout(root)

        self._timer = QTimer(self)
        self._timer.setInterval(5)
        self._timer.timeout.connect(self._on_tick)
        try:
            self._timer.setSingleShot(True)
        except Exception:
            pass

        self.btn_start.toggled.connect(self._on_start_toggled)
        try:
            self.btn_start.toggled.connect(lambda on: self.btn_start.setText(_afd('w3Ee2ltc') if on else _afd('w0wC2VF1')))
        except Exception:
            pass
        try:
            self.interval_edit.textChanged.connect(lambda _t="": self._on_interval_changed())
        except Exception:
            pass

        try:
            self.resize(430, 560)
        except Exception:
            pass

        try:
            self.interval_edit.setText(str(int(self._load_initial_interval_ms())))
        except Exception:
            pass
        try:
            self.count_edit.setText(_afd('FMA='))
        except Exception:
            pass
        self._refresh_settings_view()
        self._reposition_to_left()




        try:
            QTimer.singleShot(0, lambda: _x7d55(self._settings))
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            self._reflow_separator_lines()
        except Exception:
            pass

    def _build_scrollbar_qss(self):
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if (_afd('RJHhV5GMFhExRhzWzYQvq8G+ow==') in ss) or (_afd('BcLjDpfMGA==') in ss):
                is_dark = True
        except Exception:
            is_dark = False
        if not is_dark:
            try:
                c = self.palette().color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        if is_dark:
            sb_handle = _afd('VJfgXd7MTFFzAhTD25puq5W57hUfMEg=')
            sb_handle_hover = _afd('VJfgXd7MTFFzAhTD25puq5W57hURNEg=')
        else:
            sb_handle = _afd('VJfgXd7PTEh/EBXazoJ8tYC48hw=')
            sb_handle_hover = _afd('VJfgXd7PTEh/EBXazoJ8tYC69hw=')

        return (
            "QScrollBar:vertical { background: transparent; width: 6px; margin: 0px; }"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 6px; margin: 0px; }"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; background: transparent; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
        )

    def showEvent(self, event):
        try:
            self._reposition_to_left()
        except Exception:
            pass
        try:
            self._ensure_hotkey_registered()
        except Exception:
            pass
        super().showEvent(event)

    def closeEvent(self, event):
        try:
            self._ensure_hotkey_unregistered()
        except Exception:
            pass
        try:
            self._stop()
        except Exception:
            pass
        try:
            self._reset_state(clear_views=True)
        except Exception:
            pass
        super().closeEvent(event)

    def nativeEvent(self, event_type, message):
        if not sys.platform.startswith(_afd('UZns')):
            return super().nativeEvent(event_type, message)
        try:
            import ctypes
            from ctypes import wintypes
        except Exception:
            return super().nativeEvent(event_type, message)
        try:
            WM_HOTKEY = 0x0312
            msg = wintypes.MSG.from_address(int(message))
            if int(msg.message) == int(WM_HOTKEY) and int(msg.wParam) == int(self._hotkey_id):
                try:
                    self._on_hotkey_toggle()
                except Exception:
                    pass
                return True, 0
        except Exception:
            return super().nativeEvent(event_type, message)
        return super().nativeEvent(event_type, message)

    def _ensure_hotkey_registered(self):
        if self._hotkey_registered:
            return
        if not sys.platform.startswith(_afd('UZns')):
            return
        try:
            import ctypes
        except Exception:
            return
        try:
            user32 = ctypes.windll.user32
        except Exception:
            return
        try:
            hwnd = int(self.winId() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return
        MOD_NOREPEAT = 0x4000

        _hk_mods, _hk_vk, _hk_display = _test_window_hotkey()
        try:
            ok = bool(user32.RegisterHotKey(int(hwnd), int(self._hotkey_id), int(MOD_NOREPEAT | _hk_mods), int(_hk_vk)))
        except Exception:
            ok = False
        self._hotkey_registered = bool(ok)
        if self._hotkey_registered:
            try:
                self._append_term(f"已注册热键: {_hk_display} (启停)")
            except Exception:
                pass
        else:
            try:
                self._append_term(f"注册热键失败: {_hk_display}")
            except Exception:
                pass

    def _ensure_hotkey_unregistered(self):
        if not self._hotkey_registered:
            return
        if not sys.platform.startswith(_afd('UZns')):
            self._hotkey_registered = False
            return
        try:
            import ctypes
        except Exception:
            self._hotkey_registered = False
            return
        try:
            user32 = ctypes.windll.user32
        except Exception:
            self._hotkey_registered = False
            return
        try:
            hwnd = int(self.winId() or 0)
        except Exception:
            hwnd = 0
        try:
            if hwnd > 0:
                user32.UnregisterHotKey(int(hwnd), int(self._hotkey_id))
        except Exception:
            pass
        self._hotkey_registered = False
        try:
            _hk_display = _test_window_hotkey()[2]
        except Exception:
            _hk_display = _afd('YME=')
        try:
            self._append_term(f"已注销热键: {_hk_display}")
        except Exception:
            pass

    def _on_hotkey_toggle(self):
        try:
            if self.btn_start.isCheckable():
                self.btn_start.toggle()
                return
        except Exception:
            pass
        if self._running:
            self._stop()
        else:
            self._start()

    def _reset_state(self, clear_views: bool = False):
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
        self._focused_hwnd = 0
        try:
            if self.btn_start.isChecked():
                self.btn_start.setChecked(False)
        except Exception:
            pass
        try:
            if clear_views:
                self.settings_view.clear()
        except Exception:
            pass
        try:
            if clear_views:
                self.term_view.clear()
                self._term_has_content = False
        except Exception:
            pass
        try:
            self.status_lab.setText("")
        except Exception:
            pass

    def _reposition_to_left(self):
        parent = self._settings if isinstance(self._settings, QWidget) else self.parent()
        if parent is None:
            return
        try:
            pg = parent.frameGeometry()
        except Exception:
            try:
                pg = parent.geometry()
            except Exception:
                return
        try:
            w = int(self.frameGeometry().width() or self.width())
        except Exception:
            w = int(self.width())
        try:
            gap = 10
            x = int(pg.x()) - int(w) - gap
            y = int(pg.y())
            self.move(int(x), int(y))
        except Exception:
            pass

    def _on_start_toggled(self, on: bool):
        if bool(on):
            self._start()
        else:
            self._stop()

    def _start(self):
        if self._running:
            return
        self._running = True
        self._start_ts = time.time()
        self._tick_index = 0
        self._focused_hwnd = 0
        self._target_count = self._parse_test_count()
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0

        self._run_generation = int(self._run_generation) + 1
        self._worker_busy = False
        self.term_view.clear()
        self._refresh_settings_view()
        self._append_term(_afd('w0wC2VF1kcvZx65dCAPFcQ8Z'))


        try:
            _sd_p = self._settings
            _hwnd_p = 0
            if _sd_p is not None:
                try:
                    _rec_mode_for_prewarm = ""
                    try:
                        _rec_mode_for_prewarm = _canon_choice(_sd_p.rec_mode_combo.currentText(), _REC_MODES)
                    except Exception:
                        try:
                            _rec_mode_for_prewarm = _canon_choice(_sd_p.mode_combo.currentText(), _REC_MODES)
                        except Exception:
                            _rec_mode_for_prewarm = ""
                    if _rec_mode_for_prewarm == _afd('w2AM2XlOn8z+x5p5'):
                        from mainapp.zujian.window_binding import dialog_target_hwnd
                        _hwnd_p = dialog_target_hwnd(_sd_p)
                except Exception:
                    _hwnd_p = 0
            if int(_hwnd_p) > 0:
                from mainapp.worker.capture import wgc_capture as _wgc_mod

                def _prewarm(_h=int(_hwnd_p)):
                    try:
                        _wgc_mod.ensure_stream_ready(int(_h), timeout_s=1.5)
                    except Exception:
                        pass

                threading.Thread(target=_prewarm, daemon=True).start()
        except Exception:
            pass
        try:
            self._focus_bound_window_on_start()
        except Exception:
            pass
        try:
            if self._settings is not None and callable(getattr(self._settings, _afd('eYPhVJOaDAg6fUmVnOk5+NLht0U='), None)):
                self._settings._schedule_ocr_warmup()
        except Exception:
            pass
        try:
            interval_ms = self._parse_test_interval_ms()
            self._timer.setInterval(int(interval_ms))
        except Exception:
            pass
        try:
            if self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        try:
            self._timer.start(0)
        except Exception:
            try:
                QTimer.singleShot(0, self._on_tick)
            except Exception:
                pass
        self._update_status_label()

    def _stop(self):
        if not self._running:
            try:
                if self._timer.isActive():
                    self._timer.stop()
            except Exception:
                pass
            return
        self._running = False
        try:
            if self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        try:
            btn = getattr(self, _afd('RITsY4WKGBYr'), None)
        except Exception:
            btn = None
        if btn is not None:
            try:
                if btn.isCheckable():
                    prev_block = bool(btn.blockSignals(True))
                    try:
                        btn.setChecked(False)
                    finally:
                        btn.blockSignals(bool(prev_block))
                btn.setText(_afd('w0wC2VF1'))
            except Exception:
                pass
        self._append_term(_afd('w3Ee2ltckcvZx65dCAPFcQ8Z'))
        try:
            total = int(self._stat_total)
        except Exception:
            total = 0
        try:
            succ = int(self._stat_success)
        except Exception:
            succ = 0
        try:
            fail = int(self._stat_fail)
        except Exception:
            fail = max(0, int(total) - int(succ))
        try:
            interval_ms = int(self._timer.interval())
        except Exception:
            interval_ms = int(self._parse_test_interval_ms())
        try:
            avg_ms = 0.0 if total <= 0 else (float(self._stat_cost_s) * 1000.0 / float(total))
        except Exception:
            avg_ms = 0.0
        try:
            self._append_term(self._separator_line())
            self._append_term(_afd('wEUJ1Flrn9XYxKZN'))
            self._append_term(f"总次数: {total}")
            self._append_term(f"成功: {succ}")
            self._append_term(f"失败: {fail}")
            self._append_term(f"间隔: {interval_ms}ms")
            self._append_term(f"平均执行时长: {avg_ms:.3f}ms")
        except Exception:
            pass
        try:
            self._scroll_to_bottom()
        except Exception:
            pass
        self._update_status_label()

    def _separator_line(self):
        try:
            w = int(self.term_view.viewport().width())
        except Exception:
            w = 0
        if w <= 0:
            return _afd('Cw==') * 60
        try:
            fm = QFontMetrics(self.term_view.font())



            try:
                margin = max(0, int(self.term_view.document().documentMargin())) * 2
            except Exception:
                margin = 0
            avail = max(1, w - margin)
            lo, hi = 20, 400
            best = 20
            while lo <= hi:
                mid = (lo + hi) // 2
                try:
                    line_w = int(fm.horizontalAdvance(_afd('Cw==') * mid))
                except Exception:
                    line_w = mid * 7
                if line_w <= avail:
                    best = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            return _afd('Cw==') * best
        except Exception:
            return _afd('Cw==') * 60

    def _reflow_separator_lines(self):
        try:
            text = str(self.term_view.toPlainText() or "")
        except Exception:
            return
        if not text.strip():
            return
        try:
            new_sep = str(self._separator_line() or "")
        except Exception:
            return
        if not new_sep:
            return

        try:
            sb = self.term_view.verticalScrollBar()
        except Exception:
            sb = None
        try:
            at_bottom = bool(sb is not None) and (int(sb.value()) >= int(sb.maximum()) - 1)
        except Exception:
            at_bottom = False
        try:
            ratio = 0.0 if (sb is None) else (float(sb.value()) / float(max(1, sb.maximum())))
        except Exception:
            ratio = 0.0

        changed = False
        lines = text.splitlines()
        for i, line in enumerate(lines):
            s = str(line or "")
            if len(s) >= 10 and (set(s) <= {_afd('Cw==')}):
                if s != new_sep:
                    lines[i] = new_sep
                    changed = True
        if not changed:
            return
        try:
            self.term_view.setPlainText(_afd('LA==').join(lines))
        except Exception:
            return
        if sb is None:
            return
        if at_bottom:
            try:
                self._scroll_to_bottom()
            except Exception:
                pass
            return
        try:
            sb.setValue(int(ratio * float(sb.maximum())))
        except Exception:
            pass

    def _scroll_to_bottom(self):
        c = self.term_view.textCursor()
        c.movePosition(QTextCursor.End)
        self.term_view.setTextCursor(c)
        try:
            self.term_view.ensureCursorVisible()
        except Exception:
            pass

    def _append_term(self, text: str):
        s = str(text or "")
        if not s:
            return
        try:
            self.term_view.appendPlainText(s)
        except Exception:
            pass

    def _update_status_label(self):
        try:
            self.status_lab.setText("")
        except Exception:
            pass

    def _load_initial_interval_ms(self):
        return 5

    def _parse_test_interval_ms(self):
        try:
            s = _x792a(getattr(self, _afd('T572WYSIGAgAR0Kfmg=='), None)).strip()
            if not s:
                return 5
            s2 = re.sub(_afd('fa7eWKrTJE8='), "", s)
            v = int(s2)
            return max(0, int(v))
        except Exception:
            return 5

    def _parse_test_count(self):
        try:
            s = _x792a(getattr(self, _afd('RZ/3UoKhHAA2Vg=='), None)).strip()
        except Exception:
            s = ""
        if not s:
            return None
        try:
            s2 = re.sub(_afd('fa7eWKrTJE8='), "", s)
            v = int(s2) if s2 else 0
        except Exception:
            return None
        v = int(v)
        if v <= 0:
            return None
        return int(v)

    def _request_stop(self):
        try:
            btn = getattr(self, _afd('RITsY4WKGBYr'), None)
        except Exception:
            btn = None
        if btn is not None:
            try:
                if btn.isCheckable():
                    prev_block = bool(btn.blockSignals(True))
                    try:
                        btn.setChecked(False)
                    finally:
                        btn.blockSignals(bool(prev_block))
                    try:
                        btn.setText(_afd('w0wC2VF1'))
                    except Exception:
                        pass
            except Exception:
                pass
        self._stop()

    def _on_interval_changed(self):
        try:
            interval_ms = int(self._parse_test_interval_ms())
        except Exception:
            interval_ms = 200
        try:
            self._timer.setInterval(int(interval_ms))
        except Exception:
            pass
        try:
            self._refresh_settings_view()
        except Exception:
            pass

    def _refresh_settings_view(self):
        s = self._build_settings_text()
        try:
            self.settings_view.setPlainText(s)
        except Exception:
            pass

    def _build_settings_text(self):
        sd = self._settings
        if sd is None:
            return ""

        op_mode = ""
        judge_mode = ""
        reverse = False
        rec_mode = ""
        use_param = False
        rng = ""
        text = ""
        bound_hwnd = ""

        try:
            op_mode = _canon_choice(sd.op_mode_combo.currentText(), _OCR_OP_MODES)
        except Exception:
            op_mode = ""
        try:
            judge_mode = _canon_choice(sd.judge_mode_combo.currentText(), _OCR_JUDGE_MODES)
        except Exception:
            judge_mode = ""
        try:
            reverse = bool(sd.reverse_judge_cb.isChecked())
        except Exception:
            reverse = False
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        try:
            use_param = bool(sd.use_param_cb.isChecked())
        except Exception:
            use_param = False
        try:
            rng = str(sd.range_edit.text() or "")
        except Exception:
            rng = ""
        try:
            text = str(sd.text_edit.text() or "")
        except Exception:
            text = ""

        if str(rec_mode) == _afd('w2AM2XlOn8z+x5p5'):
            try:
                from mainapp.zujian.window_binding import dialog_target_hwnd
            except Exception:
                dialog_target_hwnd = None
            if dialog_target_hwnd is not None:
                try:
                    bound_hwnd = str(dialog_target_hwnd(sd))
                except Exception:
                    bound_hwnd = ""

        try:
            interval_ms = str(int(self._parse_test_interval_ms()))
        except Exception:
            interval_ms = ""
        lines = []
        lines.append(f"识别模式: {rec_mode}")
        lines.append(f"操作模式: {op_mode}")
        if op_mode in {_afd('w3gm2mBTnt/MxLhq')}:
            lines.append(f"判断模式: {judge_mode}")
            lines.append(f"反向判断: {'是' if reverse else '否'}")
            lines.append(f"识别文本: {text}")
        lines.append(f"使用传入参数: {'是' if use_param else '否'}")
        lines.append(f"识别范围: {rng}")
        if bound_hwnd:
            lines.append(f"绑定窗口: {bound_hwnd}")
        lines.append(f"测试间隔: {interval_ms}ms")
        return _afd('LA==').join(lines)

    def _on_tick(self):
        if not bool(self._running):
            return
        if bool(self._worker_busy):

            try:
                self._timer.start(int(self._timer.interval()))
            except Exception:
                pass
            return
        self._tick_index += 1
        if self._tick_index % 8 == 1:
            self._refresh_settings_view()
            self._update_status_label()

        inputs = self._collect_recognition_inputs()
        gen = int(self._run_generation)
        self._worker_busy = True

        def _worker():
            t0 = time.perf_counter()
            try:
                result = self._execute_recognition(inputs)
            except Exception as e:
                result = f"识别异常: {type(e).__name__}: {e}"
            cost_s = max(0.0, time.perf_counter() - t0)
            try:
                self._bridge.finished.emit(gen, str(result), float(cost_s))
            except Exception:
                pass

        try:
            threading.Thread(target=_worker, daemon=True).start()
        except Exception:

            self._worker_busy = False
            t0 = time.perf_counter()
            try:
                result = str(self._execute_recognition(inputs))
            except Exception as e:
                result = f"识别异常: {type(e).__name__}: {e}"
            self._on_worker_finished(gen, result, max(0.0, time.perf_counter() - t0))

    def _on_worker_finished(self, gen: int, result: str, cost_s: float):
        
        self._worker_busy = False
        try:
            if int(gen) != int(self._run_generation) or not bool(self._running):

                return
        except Exception:
            return
        try:
            self._stat_total += 1
        except Exception:
            pass
        try:
            self._stat_cost_s += max(0.0, float(cost_s))
        except Exception:
            pass
        try:
            head = str(result or "").splitlines()[0].strip()
        except Exception:
            head = ""
        ok = (_afd('z3AY1El5') in head) and (_afd('w1Qz1EJb') not in head)
        try:
            if ok:
                self._stat_success += 1
            else:
                self._stat_fail += 1
        except Exception:
            pass



        try:
            if self._term_has_content:
                self._append_term(self._separator_line())
            self._append_term(result)
            self._term_has_content = True
        except Exception:
            pass
        try:
            if self._target_count is not None and int(self._tick_index) >= int(self._target_count):
                self._request_stop()
                return
        except Exception:
            pass
        try:
            if bool(self._running) and (self._target_count is None or int(self._tick_index) < int(self._target_count)):
                self._timer.start(int(self._timer.interval()))
        except Exception:
            pass

    def _collect_recognition_inputs(self):
        





        sd = self._settings
        if sd is None:
            return None
        inp = {}
        try:
            inp[_afd('SYDdUZmaHA==')] = _canon_choice(sd.op_mode_combo.currentText(), _OCR_OP_MODES)
        except Exception:
            inp[_afd('SYDdUZmaHA==')] = ""
        try:
            inp[_afd('TIXmW5OhFAs7Rw==')] = _canon_choice(sd.judge_mode_combo.currentText(), _OCR_JUDGE_MODES)
        except Exception:
            inp[_afd('TIXmW5OhFAs7Rw==')] = ""
        try:
            inp[_afd('VJX0WYSNHA==')] = bool(sd.reverse_judge_cb.isChecked())
        except Exception:
            inp[_afd('VJX0WYSNHA==')] = False
        try:
            inp[_afd('VJXhY5uRHQE=')] = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            inp[_afd('VJXhY5uRHQE=')] = ""
        try:
            inp[_afd('U4PnY4afCwUy')] = bool(sd.use_param_cb.isChecked())
        except Exception:
            inp[_afd('U4PnY4afCwUy')] = False
        try:
            inp[_afd('VJ7lY4KbARA=')] = str(sd.range_edit.text() or "")
        except Exception:
            inp[_afd('VJ7lY4KbARA=')] = ""
        try:
            inp[_afd('UpHwW5OKJhA6WlI=')] = str(sd.text_edit.text() or "").strip()
        except Exception:
            inp[_afd('UpHwW5OKJhA6WlI=')] = ""
        bound_hwnd = 0
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd
        except Exception:
            dialog_target_hwnd = None
        if dialog_target_hwnd is not None:
            try:
                bound_hwnd = int(dialog_target_hwnd(sd) or 0)
            except Exception:
                bound_hwnd = 0
        inp[_afd('RJ/3UpKhERMxRg==')] = int(bound_hwnd or 0)
        return inp

    def _execute_recognition(self, inp):
        
        sd = self._settings
        if sd is None or inp is None:
            return _afd('wGwo201vnMrFyohICQvgfgobJ7qK')

        op_mode = str(inp.get(_afd('SYDdUZmaHA==')) or "")
        judge_mode = str(inp.get(_afd('TIXmW5OhFAs7Rw==')) or "")
        reverse = bool(inp.get(_afd('VJX0WYSNHA==')))
        rec_mode = str(inp.get(_afd('VJXhY5uRHQE=')) or "")
        use_param = bool(inp.get(_afd('U4PnY4afCwUy')))
        rng_text = str(inp.get(_afd('VJ7lY4KbARA=')) or "")
        target_text = str(inp.get(_afd('UpHwW5OKJhA6WlI=')) or "")
        bound_hwnd = int(inp.get(_afd('RJ/3UpKhERMxRg==')) or 0)

        if use_param:
            return _afd('w00R2X9znPTwxbJeDDbSfR0zJaGB5N2dw3Un2Xl8n/HvwKZrAQrCfxUHKpq858uqwGci2kVrn+vPxphtBgnecQEAJ7qr5vSN')

        r = _parse_rect(rng_text)
        if r is None:
            return _afd('zl8E2X5Vkejcx71CCg70fgk2')

        rect = None
        if str(rec_mode) == _afd('w2AM2XlOn8z+x5p5'):
            if int(bound_hwnd or 0) <= 0:
                return _afd('w2AM2XlOn8z+x5p5ByrOfCUEJY645c+nwVoV2Xld')
            x, y, w, h = r
            rect = QRect(int(x), int(y), int(w), int(h))
        else:
            x, y, w, h = r
            if int(bound_hwnd or 0) > 0:
                client_rect = _get_client_rect_screen(int(bound_hwnd))
                if client_rect is None or client_rect.isEmpty():
                    return _afd('wGci2kVrkerox6lgCQ3ffA4WJZ++5e6ew14g2n5JnOjl')
                rect = QRect(int(client_rect.left() + x), int(client_rect.top() + y), int(w), int(h))
                try:
                    clip = QRect(int(client_rect.left()), int(client_rect.top()), int(client_rect.width()), int(client_rect.height()))
                    rect = rect.intersected(clip)
                except Exception:
                    pass
            else:
                rect = QRect(int(x), int(y), int(w), int(h))

        if rect is None or rect.isEmpty():
            return _afd('zl8E2X5Vkejcx71CCCHufzUE')

        img = None
        if str(rec_mode) == _afd('w2AM2XlOn8z+x5p5') and int(bound_hwnd or 0) > 0:


            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                img = capture_client_region(int(bound_hwnd), int(x), int(y), int(w), int(h))
            except Exception:
                img = None
            if (img is None
                    or getattr(img, _afd('T4PMSZqS'), lambda: True)()):



                try:
                    from mainapp.worker.capture import wgc_capture as _wg
                    img = _wg.capture_window_client(
                        int(bound_hwnd), QRect(int(x), int(y), int(w), int(h)))
                except Exception:
                    img = None
            if (img is None
                    or getattr(img, _afd('T4PMSZqS'), lambda: True)()):

                client_img = None
                try:
                    client_img = _capture_window_client_image(int(bound_hwnd))
                except Exception:
                    client_img = None
                if client_img is not None and (not client_img.isNull()):
                    try:
                        clip = QRect(0, 0, int(client_img.width()), int(client_img.height()))
                        want = QRect(int(x), int(y), int(w), int(h)).intersected(clip)
                        if want.isValid() and (not want.isEmpty()):
                            img = client_img.copy(want)
                    except Exception:
                        img = None
        if img is None:
            if str(rec_mode) == _afd('w2AM2XlOn8z+x5p5'):
                return _afd('w2AM2XlOn+z1x71ICxL/cRQp')
            img = _grab_region_image(rect)
        if img is None:
            return _afd('wHgo2W1AnMDuypJT')
        try:
            if callable(getattr(img, _afd('T4PMSZqS'), None)) and img.isNull():
                return _afd('wHgo2W1AndzlxY9M')
        except Exception:
            pass

        text = ""
        try:
            if callable(getattr(sd, _afd('eYL3UqmRGhYATUipn98j+Mfp'), None)):
                text = sd._run_ocr_on_qimage(img)
            else:
                return _afd('zl4820tQns7Ix6lVCQr0fBAd4npqUkHbr1dqnXoY7925kbM=')
        except Exception as e:
            return f"OCR 执行失败: {e}"

        ts = time.strftime(_afd('A7i4GbvEXDc='), time.localtime())

        if op_mode in {_afd('wH8S2Xlon/LYx4th'), _afd('wH8S2Xlon/LYxLpa')}:
            head = f"{ts}  提取文字  ✓"
            body = text if str(text or "").strip() else _afd('Dhcrht8=')
            return head + _afd('LA==') + body

        raw_ok = False
        detail = ""

        if judge_mode in {_afd('w3wH2WZV'), _afd('wV0L2Exw')}:
            a = str(text or "")
            b = str(target_text or "")
            if judge_mode == _afd('w3wH2WZV'):
                raw_ok = bool(b) and (b in a)
                detail = f"包含: {raw_ok}\n目标: {b}\n识别: {a}"
            else:
                raw_ok = (a.strip() == b.strip())
                detail = f"等于: {raw_ok}\n目标: {b}\n识别: {a}"
        else:
            va = _xea04(text)
            vb = _xea04(target_text)
            if va is None or vb is None:
                raw_ok = False
                detail = f"数值比较失败\n目标: {target_text}\n识别: {text}"
            else:
                if judge_mode == _afd('w1Ql2Exw'):
                    raw_ok = va > vb
                elif judge_mode == _afd('w0AN2Exw'):
                    raw_ok = va < vb
                elif judge_mode == _afd('w1Ql2ExwnsnWxpx4'):
                    raw_ok = va >= vb
                elif judge_mode == _afd('w0AN2ExwnsnWxpx4'):
                    raw_ok = va <= vb
                else:
                    raw_ok = False
                detail = f"{judge_mode}: {raw_ok}\n目标: {vb}\n识别: {va}\n原文:\n{text}"

        ok = (not raw_ok) if reverse else bool(raw_ok)
        mark = _afd('xGwR') if ok else _afd('xGwV')
        head = f"{ts}  {'通过' if ok else '失败'} {mark}"
        if reverse:
            head += f"  (原始:{'通过' if raw_ok else '失败'} 反向)"
        return head + _afd('LA==') + detail

    def _focus_bound_window_on_start(self):
        sd = self._settings
        if sd is None:
            return
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        if str(rec_mode) == _afd('w2AM2XlOn8z+x5p5'):
            return
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd, bring_window_to_front
        except Exception:
            return
        try:
            hwnd = dialog_target_hwnd(sd)
        except Exception:
            hwnd = 0
        if int(hwnd or 0) <= 0:
            return
        try:
            if int(self._focused_hwnd or 0) == int(hwnd):
                return
        except Exception:
            pass
        try:
            bring_window_to_front(int(hwnd))
        except Exception:
            return
        self._focused_hwnd = int(hwnd)
