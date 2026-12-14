import base64 as _afb
_afk = b'~z\x9a\x88\xe1\xd6_T\xe8F2oAg\xabe\xa9\x99\x13\x13?uj9'
_afc = {}
# ---- 下拉框显示文本 -> 内部规范值 ------------------------------------------
# 多语言下 currentText() 拿到的是**本地化文案**(後台模式 / 后台模式 …), 测试窗口里
# 一堆 `rec_mode == '后台模式'` 的判断会全部落空 —— 现场表现就是"选了后台识别,
# 一按识别测试就把目标窗口前置/当前台识别"。这里统一换回规范值再参与判断。
_REC_MODES = ('前台模式', '后台模式')
_COLOR_MODES = ('单点取色', '多点取色', '多次取色')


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

from PySide6.QtCore import Qt, QPoint, QRect, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QTextCursor
from PySide6.QtWidgets import (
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



def _x3de6(sd):
    



    try:
        if sd is None:
            return
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            try:
                rec_mode = _canon_choice(sd.mode_combo.currentText(), _COLOR_MODES)
            except Exception:
                rec_mode = ""
        if rec_mode != _afd('m+oUbW5mufxJo47g'):
            return
        from mainapp.zujian.window_binding import dialog_target_hwnd
        hwnd = dialog_target_hwnd(sd)
        if hwnd <= 0:
            return
        from mainapp.worker.capture import prewarm_stream_async
        prewarm_stream_async(int(hwnd))
    except Exception:
        pass


def _xd68d(text: str):
    s = str(text or "").strip()
    if not s:
        raise ValueError(_afd('Gxfq/Jj2PDuEKUA='))
    if s.startswith(_afd('XQ==')):
        s = s[1:]
    if re.fullmatch(_afd('JUq3sYD7ORXFAG8Ucho='), s or ""):
        r = int(s[0] * 2, 16)
        g = int(s[1] * 2, 16)
        b = int(s[2] * 2, 16)
        return (r, g, b)
    if re.fullmatch(_afd('JUq3sYD7ORXFAG8Udxo='), s or ""):
        r = int(s[0:2], 16)
        g = int(s[2:4], 16)
        b = int(s[4:6], 16)
        return (r, g, b)
    raise ValueError(_afd('FxTs6Y2/O3SLKV4AMw=='))


def _xc645(widget):
    try:
        return str(widget.text() or "")
    except Exception:
        return ""


class ColorRecognitionTestWindow(QDialog):
    def __init__(self, settings_dialog=None, parent=None):
        super().__init__(parent)
        self._settings = settings_dialog
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
        self._focused_hwnd = 0
        self._hotkey_registered = False
        self._hotkey_id = 0x4301

        self._term_has_content = False
        self._target_count = None
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0

        self.setWindowTitle(_afd('l9gGYGhkt/tuo7rEp9IgjQYM'))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_DeleteOnClose, True)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        self.btn_start = QPushButton(_afd('m8YabUZd'))
        self.btn_start.setFixedWidth(84)
        try:
            self.btn_start.setCheckable(True)
            self.btn_start.setChecked(False)
        except Exception:
            pass
        self.interval_lab = QLabel(_afd('mM8RYE5DtsNcr6j7aQrYTA=='))
        self.interval_edit = QLineEdit()
        self.interval_edit.setFixedWidth(90)
        try:
            self.interval_edit.setPlaceholderText(_afd('Sw=='))
        except Exception:
            pass
        self.count_lab = QLabel(_afd('mM8RYE5DufhJoKff'))
        self.count_edit = QLineEdit()
        self.count_edit.setFixedWidth(90)
        try:
            self.count_edit.setPlaceholderText(_afd('msIXbUB9YrBQxtX09Q=='))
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

        settings_group = QGroupBox(_afd('ltUcbWl9t/pWoY/B'))
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(6)
        self.settings_view = QPlainTextEdit()
        self.settings_view.setReadOnly(True)
        settings_layout.addWidget(self.settings_view, 1)
        settings_group.setLayout(settings_layout)
        root.addWidget(settings_group, 0)

        term_group = QGroupBox(_afd('ltUcbWl9uO97oKzz'))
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
                _afd('Lyr26Yi4CzGQMncLKBPQRcv4cHhYBwVMEB6gqMLmO2XZdwVUYQTECcbrKTMcFlNdTx6js8G0MCaMI0BVYVbbHYnqfH9WEUoaTUqpvtKyZHSKKUALJBWGF8j9emZMT0oPDgKhqJG3OzCBKFVVYVHbHZK5dXxRAUdfHxfz5Jjsf3OrKVwcLgvKFo61MzR8Gh9LFx/oqK+zKHPEZl8ALwjYFcj6digfBg9VGxnu4Y64cjaJJVkIMwjeC820cHxTGhgDXlmovtWwaGzTZk8='))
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
            self.btn_start.toggled.connect(lambda on: self.btn_start.setText(_afd('m/sGbkx0') if on else _afd('m8YabUZd')))
        except Exception:
            pass
        try:
            self.interval_edit.textChanged.connect(lambda _t="": self._on_interval_changed())
        except Exception:
            pass

        try:
            self.resize(380, 520)
        except Exception:
            pass

        try:
            self.interval_edit.setText(str(int(self._load_initial_interval_ms())))
        except Exception:
            pass
        try:
            self.count_edit.setText(_afd('TEo='))
        except Exception:
            pass
        self._refresh_settings_view()
        self._reposition_to_left()



        try:
            QTimer.singleShot(0, lambda: _x3de6(self._settings))
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            self._reflow_separator_lines()
        except Exception:
            pass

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
        if not sys.platform.startswith(_afd('CRP0')):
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
        if not sys.platform.startswith(_afd('CRP0')):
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
        if not sys.platform.startswith(_afd('CRP0')):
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
            _hk_display = _afd('OEs=')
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
        self.term_view.clear()
        self._term_has_content = False
        self._refresh_settings_view()
        self._append_term(_afd('m8YabUZdt/tuo7rEp9IgjQYM'))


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
                            _rec_mode_for_prewarm = _canon_choice(_sd_p.mode_combo.currentText(), _COLOR_MODES)
                        except Exception:
                            _rec_mode_for_prewarm = ""
                    if _rec_mode_for_prewarm == _afd('m+oUbW5mufxJo47g'):
                        from mainapp.zujian.window_binding import dialog_target_hwnd
                        _hwnd_p = dialog_target_hwnd(_sd_p)
                except Exception:
                    _hwnd_p = 0
            if int(_hwnd_p) > 0:
                from mainapp.worker.capture import wgc_capture
                wgc_capture.ensure_stream_ready(int(_hwnd_p), timeout_s=1.5)
        except Exception:
            pass
        try:
            self._focus_bound_window_on_start()
        except Exception:
            pass
        try:
            if self._settings is not None and callable(getattr(self._settings, _afd('IR/0+5SkOgufL1xcczjPBg=='), None)):
                self._settings._ensure_win32_dc()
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
            btn = getattr(self, _afd('HA7015KiPiac'), None)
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
                btn.setText(_afd('m8YabUZd'))
            except Exception:
                pass
        try:
            if self._settings is not None and callable(getattr(self._settings, _afd('IQj/5IS3LDG3MVsBclX0Aco='), None)):
                self._settings._release_win32_dc()
        except Exception:
            pass
        self._append_term(_afd('m/sGbkx0t/tuo7rEp9IgjQYM'))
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
            self._append_term(_afd('mM8RYE5DueVvoLLU'))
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
            return _afd('Uw==') * 60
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
                    line_w = int(fm.horizontalAdvance(_afd('Uw==') * mid))
                except Exception:
                    line_w = mid * 7
                if line_w <= avail:
                    best = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            return _afd('Uw==') * best
        except Exception:
            return _afd('Uw==') * 60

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
            if len(s) >= 10 and (set(s) <= {_afd('Uw==')}):
                if s != new_sep:
                    lines[i] = new_sep
                    changed = True
        if not changed:
            return
        try:
            self.term_view.setPlainText(_afd('dA==').join(lines))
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
        try:
            self.term_view.moveCursor(QTextCursor.End)
        except Exception:
            pass
        try:
            self.term_view.ensureCursorVisible()
        except Exception:
            pass

    def _load_initial_interval_ms(self):
        sd = self._settings
        if sd is None:
            return 5
        try:
            edit = getattr(sd, _afd('DhP5476/MSCNNEQOLTjOAcDt'), None)
            s = _xc645(edit).strip()
            if not s:
                return 5
            s2 = re.sub(_afd('JSTG7L37An8='), "", s)
            v = int(s2)
            return max(0, int(v))
        except Exception:
            return 5

    def _parse_test_interval_ms(self):
        try:
            s = _xc645(getattr(self, _afd('FxTu7ZOgPji3I1YGNQ=='), None)).strip()
            if not s:
                return 5
            s2 = re.sub(_afd('JSTG7L37An8='), "", s)
            v = int(s2)
            return max(0, int(v))
        except Exception:
            return 5

    def _parse_test_count(self):
        try:
            s = _xc645(getattr(self, _afd('HRXv5pWJOjCBMg=='), None)).strip()
        except Exception:
            s = ""
        if not s:
            return None
        try:
            s2 = re.sub(_afd('JSTG7L37An8='), "", s)
            v = int(s2) if s2 else 0
        except Exception:
            return None
        v = int(v)
        if v <= 0:
            return None
        return int(v)

    def _request_stop(self):
        try:
            btn = getattr(self, _afd('HA7015KiPiac'), None)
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
                        btn.setText(_afd('m8YabUZd'))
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

    def _append_term(self, text: str):
        try:
            self.term_view.appendPlainText(str(text))
        except Exception:
            return
        try:
            if int(self.term_view.blockCount()) > 800:
                cur = self.term_view.toPlainText()
                lines = cur.splitlines()[-600:]
                self.term_view.setPlainText(_afd('dA==').join(lines))
                try:
                    self.term_view.moveCursor(QTextCursor.End)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if bool(self._running):
                self._scroll_to_bottom()
        except Exception:
            pass

    def _update_status_label(self):
        try:
            self.status_lab.setText("")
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
        mode = ""
        rec_mode = ""
        reverse = False
        coord = ""
        color = ""
        r_tol = ""
        g_tol = ""
        b_tol = ""
        try:
            mode = _canon_choice(sd.mode_combo.currentText(), _COLOR_MODES)
        except Exception:
            mode = ""
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        try:
            reverse = bool(sd.reverse_judge_cb.isChecked())
        except Exception:
            reverse = False
        try:
            coord = str(sd.coord_display.text() or "")
        except Exception:
            coord = ""
        try:
            color = str(sd.color_value_display.text() or "")
        except Exception:
            color = ""
        try:
            rec_range = str(sd.rec_range_edit.text() or "") if hasattr(sd, _afd('DB/515O3MTONGVcLKBM=')) else ""
        except Exception:
            rec_range = ""
        try:
            r_tol = str(int(sd.r_tol.value()))
        except Exception:
            r_tol = ""
        try:
            g_tol = str(int(sd.g_tol.value()))
        except Exception:
            g_tol = ""
        try:
            b_tol = str(int(sd.b_tol.value()))
        except Exception:
            b_tol = ""
        try:
            interval_ms = str(int(self._parse_test_interval_ms()))
        except Exception:
            interval_ms = ""
        lines = []
        lines.append(f"识别模式: {rec_mode}")
        lines.append(f"取色模式: {mode}")
        lines.append(f"反向判断: {'是' if reverse else '否'}")
        lines.append(f"坐标: {coord}")
        lines.append(f"识别范围: {rec_range} (设置后按坐标相对位置匹配)")
        lines.append(f"色值: {color}")
        lines.append(f"容差: R={r_tol} G={g_tol} B={b_tol}")
        lines.append(f"测试间隔: {interval_ms}ms")
        return _afd('dA==').join(lines)

    def _on_tick(self):
        if not bool(self._running):
            return
        self._tick_index += 1
        if self._tick_index % 8 == 1:
            self._refresh_settings_view()
            self._update_status_label()
        result, cost_s = self._run_recognition_once_measured()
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
        ok = (_afd('l/oAYF5R') in head) and (_afd('m94rYFVz') not in head)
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
        except Exception:
            pass
        try:
            if bool(self._running) and (self._target_count is None or int(self._tick_index) < int(self._target_count)):
                self._timer.start(int(self._timer.interval()))
        except Exception:
            pass

    def _run_recognition_once_measured(self) -> tuple[str, float]:
        t0 = time.perf_counter()
        try:
            result = self._run_recognition_once()
        finally:
            t1 = time.perf_counter()
        return (str(result), max(0.0, float(t1) - float(t0)))

    def _run_recognition_once(self):
        sd = self._settings
        if sd is None:
            return _afd('mOYwb1pHuvpyrpzRptoFggMO9pyc')
        try:
            mode = _canon_choice(sd.mode_combo.currentText(), _COLOR_MODES)
        except Exception:
            mode = ""
        try:
            reverse = bool(sd.reverse_judge_cb.isChecked())
        except Exception:
            reverse = False
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""

        try:
            coord_text = str(sd.coord_display.text() or "")
        except Exception:
            coord_text = ""
        try:
            color_text = str(sd.color_value_display.text() or "")
        except Exception:
            color_text = ""
        try:
            base_tol = (int(sd.r_tol.value()), int(sd.g_tol.value()), int(sd.b_tol.value()))
        except Exception:
            base_tol = (0, 0, 0)

        coords = self._parse_coords(coord_text, sd)
        groups = self._parse_color_groups(color_text, mode, sd)



        range_rect = None
        try:
            rec_range_text = str(sd.rec_range_edit.text() or "") if hasattr(sd, _afd('DB/515O3MTONGVcLKBM=')) else ""
        except Exception:
            rec_range_text = ""
        if str(rec_range_text or "").strip():
            raw = str(rec_range_text).replace(_afd('kcYW'), _afd('Ug=='))
            parts = [p.strip() for p in raw.split(_afd('Ug==')) if p.strip()]
            if len(parts) >= 4:
                try:
                    rx = int(float(parts[0]))
                    ry = int(float(parts[1]))
                    rw = int(float(parts[2]))
                    rh = int(float(parts[3]))
                    if rw > 0 and rh > 0:
                        range_rect = (rx, ry, rw, rh)
                except Exception:
                    range_rect = None
        if range_rect is not None:
            return self._run_recognition_in_range(range_rect, coords, groups, base_tol, reverse, rec_mode, sd)

        if not coords:
            return _afd('m+cKbkFRu+xSoZvV')
        if not groups:
            return _afd('lvMobWFqu+xSoZvV')

        per_point = []
        overall = True

        n = max(len(coords), len(groups))
        for i in range(n):
            p = coords[i] if i < len(coords) else None
            g = groups[i] if i < len(groups) else []
            ok, info = self._match_one_point(p, g, base_tol, sd)
            per_point.append(info)
            overall = bool(overall and ok)

        raw_overall = overall
        if reverse:
            overall = not overall

        ts = time.strftime(_afd('WzKgrazsegc='), time.localtime())
        mark = _afd('nOYJ') if overall else _afd('nOYN')
        head = f"{ts}  {'通过' if overall else '失败'} {mark}"
        if reverse:
            head += f"  (原始:{'通过' if raw_overall else '失败'} 反向)"
        return head + _afd('dA==') + _afd('dA==').join(per_point)

    def _capture_range_image(self, sd, x: int, y: int, w: int, h: int, rec_mode: str):
        

        hwnd = 0
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd
            hwnd = int(dialog_target_hwnd(sd) or 0)
        except Exception:
            hwnd = 0
        img = None
        if rec_mode == _afd('m+oUbW5mufxJo47g') and hwnd > 0:
            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                img = capture_client_region(int(hwnd), int(x), int(y), int(w), int(h))
            except Exception:
                img = None
            if img is None or (hasattr(img, _afd('FwnU/Y26')) and img.isNull()):
                try:
                    from mainapp.worker.shibiecesi import image_test
                    client_img = image_test._capture_window_client_image(int(hwnd))
                    if client_img is not None and (not client_img.isNull()):
                        off_x = off_y = 0
                        try:
                            if image_test._is_capture_full_window_image(
                                    int(hwnd), int(client_img.width()), int(client_img.height())):
                                off = image_test._client_to_window_offset(
                                    int(hwnd), int(client_img.width()), int(client_img.height())) or (0, 0)
                                off_x, off_y = int(off[0]), int(off[1])
                        except Exception:
                            pass
                        clip = QRect(0, 0, int(client_img.width()), int(client_img.height()))
                        want = QRect(int(x) + off_x, int(y) + off_y, int(w), int(h)).intersected(clip)
                        if want.isValid() and not want.isEmpty():
                            img = client_img.copy(want)
                except Exception:
                    img = None
        if img is None:
            sx, sy = int(x), int(y)
            if hwnd > 0:
                try:
                    from mainapp.worker.shibiecesi import image_test
                    cr = image_test._get_client_rect_screen(int(hwnd))
                    if cr is not None:
                        sx = int(cr.x()) + int(x)
                        sy = int(cr.y()) + int(y)
                except Exception:
                    pass
            try:
                from mainapp.script_engine.services.capture import WindowCapture
                img = WindowCapture().capture_screen_region(int(sx), int(sy), int(w), int(h))
            except Exception:
                img = None
        return img

    def _run_recognition_in_range(self, rect, coords, groups, base_tol, reverse, rec_mode, sd):
        






        x, y, w, h = rect
        img = self._capture_range_image(sd, int(x), int(y), int(w), int(h), rec_mode)
        if img is None or (hasattr(img, _afd('FwnU/Y26')) and img.isNull()):
            return _afd('lvYZbXpiudxCo6nRpMMajR08')
        try:
            from mainapp.script_engine.services.recognition import (
                _local_qimage_to_bgr,
                _scan_bgr_for_color,
                _scan_range_pattern,
            )
        except Exception:
            return _afd('lvYZbXpit/tuo7rEp88KgDQO96uykOWWme4y')
        bgr = _local_qimage_to_bgr(img)
        if bgr is None:
            return _afd('lvYZbXpiudxCo6nRqdoHgyQ79reOnd6c')
        if not any(list(g or []) for g in (groups or [])):
            return _afd('lvMobWFqu+xSoZvV')

        rel_points = []
        if coords:
            ax0 = int(coords[0].x())
            ay0 = int(coords[0].y())
            rel_points = [(int(p.x()) - ax0, int(p.y()) - ay0) for p in coords]
        hit = _scan_range_pattern(bgr, rel_points, groups, base_tol)
        if hit is None and not rel_points:
            tokens = []
            for g in list(groups or []):
                for tok in list(g or []):
                    if str(tok).strip():
                        tokens.append(str(tok).strip())
            single = _scan_bgr_for_color(bgr, tokens, base_tol)
            if single is not None:
                px, py, rgb, norm = single
                hit = ((int(px), int(py)), [(int(px), int(py), rgb, norm)])
        raw = hit is not None
        overall = (not raw) if reverse else raw
        ts = time.strftime(_afd('WzKgrazsegc='), time.localtime())
        mark = _afd('nOYJ') if overall else _afd('nOYN')
        head = f"{ts}  {'通过' if overall else '失败'} {mark}  范围:({x},{y},{w},{h})"
        if reverse:
            head += f"  (原始:{'通过' if raw else '失败'} 反向)"
        if hit is not None:
            anchor, hits = hit
            lines = [head, f"锚点(第1个色点): ({int(x) + int(anchor[0])},{int(y) + int(anchor[1])})"]
            for i, (px, py, rgb, norm) in enumerate(hits):
                actual_hex = f"#{int(rgb[0]):02X}{int(rgb[1]):02X}{int(rgb[2]):02X}"
                lines.append(f"色点{i + 1}: ({int(x) + int(px)},{int(y) + int(py)})  实际:{actual_hex}  期望:{norm or '(未命中)'}")
            return _afd('dA==').join(lines)
        if reverse:
            return head + _afd('dJIWCwRN67Fuw9Tz64Ei20wRo/a63YO61pITOgZU5rNz/tfA+IMW6E4kvTMXkOW0m+oLsghWxbxXwRs=')
        return head + _afd('dJIWCwRN67Fuw9Tz64Ei20wRo/a63YO61pITOgZU5rNz/tfA+IMW6E4kvQ==')

    def _focus_bound_window_on_start(self):
        sd = self._settings
        if sd is None:
            return
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        if str(rec_mode) == _afd('m+oUbW5mufxJo47g'):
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

    def _parse_coords(self, text: str, sd):
        raw = str(text or "").strip()
        if not raw:
            return []
        items = []
        try:
            if callable(getattr(sd, _afd('IQr7+pKzADeHKUALHg7fAMTq'), None)):
                items = sd._parse_coord_items(raw)
            else:
                items = [p.strip() for p in re.split(_afd('Igmw0wVu9yi1GkFF'), raw) if p.strip()]
        except Exception:
            items = []
        coords = []
        for it in list(items or []):
            m = re.search(_afd('Vlel1IX9dgibbB4zMk2DSJbFdzgW'), str(it))
            if not m:
                continue
            try:
                x = int(m.group(1))
                y = int(m.group(2))
            except Exception:
                continue
            coords.append(QPoint(int(x), int(y)))
        return coords

    def _parse_color_groups(self, text: str, mode: str, sd):
        raw = str(text or "").strip()
        if not raw:
            return []
        try:
            if callable(getattr(sd, _afd('IQr7+pKzADeHKl0dHgDZCtzpYExLEBJN'), None)):
                groups = sd._parse_color_groups_text(raw, mode)
            else:
                if str(mode) == _afd('m94Ab2Nvutt+rrvd'):
                    groups = [[p.strip()] for p in raw.split(_afd('msIy')) if p.strip()]
                elif str(mode) == _afd('m94Abk13utt+rrvd'):
                    groups = []
                    for g in [p.strip() for p in raw.split(_afd('msIy')) if p.strip()]:
                        groups.append([x.strip() for x in g.split(_afd('Ug==')) if x.strip()])
                else:
                    groups = [[raw]]
        except Exception:
            groups = []
        if str(mode) == _afd('m/cPb2Nvutt+rrvd') and groups:
            try:
                first = str(list(groups[0] or [""])[0] or "").strip()
            except Exception:
                first = ""
            if first:
                try:
                    if callable(getattr(sd, _afd('IQnq5IiiADmdKkYGHhHKCdz8THRNGh9J'), None)):
                        items = sd._split_multi_value_group(first)
                    else:
                        items = [x.strip() for x in first.replace(_afd('kcYW'), _afd('Ug==')).split(_afd('Ug==')) if x.strip()]
                except Exception:
                    items = [first]
                groups = [items]
        out = []
        for g in list(groups or []):
            arr = []
            for tok in list(g or []):
                s = str(tok or "").strip()
                if s:
                    arr.append(s)
            out.append(arr)
        return out

    def _match_one_point(self, p: QPoint | None, tokens, base_tol, sd):
        if p is None:
            return (False, _afd('m+cKbkFRuOhSo5be'))
        try:
            c = sd._grab_pixel_color(p) if callable(getattr(sd, _afd('IR3o6YOJLz2QI14wIgjHCts='), None)) else None
        except Exception:
            c = None
        if c is None:
            actual_hex = ""
            actual_rgb = None
        else:
            try:
                actual_hex = f"#{int(c.red()):02X}{int(c.green()):02X}{int(c.blue()):02X}"
            except Exception:
                actual_hex = ""
            try:
                actual_rgb = (int(c.red()), int(c.green()), int(c.blue()))
            except Exception:
                actual_rgb = None

        if not tokens:
            return (False, f"{int(p.x())},{int(p.y())}  实际:{actual_hex}  期望:(空)")

        candidates = []
        ok_any = False
        for t in list(tokens or []):
            ok, data = self._match_token(actual_rgb, str(t), base_tol, sd)
            try:
                if bool(ok):
                    ok_any = True
            except Exception:
                pass
            candidates.append(data)

        def _score(d):
            try:
                dr = d.get(_afd('Ggg='), None)
                dg = d.get(_afd('Gh0='), None)
                db = d.get(_afd('Ghg='), None)
                if dr is None or dg is None or db is None:
                    return None
                return int(dr) + int(dg) + int(db)
            except Exception:
                return None

        chosen = None
        ok_list = []
        valid_list = []
        for d in list(candidates or []):
            try:
                if bool(d.get(_afd('CBv24YU='), False)):
                    valid_list.append(d)
            except Exception:
                pass
            try:
                if bool(d.get(_afd('ERE='), False)):
                    ok_list.append(d)
            except Exception:
                pass

        best_score = None
        pool = ok_list if ok_any else valid_list
        for d in list(pool or []):
            sc = _score(d)
            if sc is None:
                chosen = d
                break
            if best_score is None or int(sc) < int(best_score):
                best_score = int(sc)
                chosen = d
        if chosen is None and candidates:
            chosen = candidates[0]

        if chosen is None:
            return (ok_any, f"{int(p.x())},{int(p.y())}  实际:{actual_hex}  差值:(无)")

        try:
            if not bool(chosen.get(_afd('CBv24YU='), False)):
                return (ok_any, f"{int(p.x())},{int(p.y())}  实际:{actual_hex}  差值:(无)")
        except Exception:
            pass

        try:
            dr = chosen.get(_afd('Ggg='), None)
            dg = chosen.get(_afd('Gh0='), None)
            db = chosen.get(_afd('Ghg='), None)
        except Exception:
            dr = dg = db = None
        diff_text = _afd('VpwNKMg=')
        if dr is not None and dg is not None and db is not None:
            diff_text = f"{int(dr)},{int(dg)},{int(db)}"

        if ok_any:
            hit = []
            for d in list(ok_list or []):
                try:
                    v = str(d.get(_afd('EBXo5Q=='), "") or "").strip()
                except Exception:
                    v = ""
                if v:
                    hit.append(v)
            try:
                seen = set()
                hit = [x for x in hit if not (x in seen or seen.add(x))]
            except Exception:
                pass
            hit_text = _afd('Ug==').join(hit) if hit else str(chosen.get(_afd('EBXo5Q=='), "") or "").strip()
            return (True, f"{int(p.x())},{int(p.y())}  实际:{actual_hex}  命中:{hit_text}  差值:{diff_text}")

        return (False, f"{int(p.x())},{int(p.y())}  实际:{actual_hex}  差值:{diff_text}")

    def _match_token(self, actual_rgb, token: str, base_tol, sd):
        s = str(token or "").strip()
        if not s:
            return (
                False,
                {
                    _afd('DBvt'): "",
                    _afd('EBXo5Q=='): "",
                    _afd('ChX2'): base_tol,
                    _afd('Ggg='): None,
                    _afd('Gh0='): None,
                    _afd('Ghg='): None,
                    _afd('ERE='): False,
                    _afd('CBv24YU='): False,
                },
            )
        try:
            if callable(getattr(sd, _afd('IQnq5IiiADeHKl0dHgbFAfbtfH8='), None)):
                base, tol_hex = sd._split_color_and_tol(s)
            else:
                if _afd('Uw==') in s:
                    base, tol_hex = s.split(_afd('Uw=='), 1)
                    base, tol_hex = base.strip(), tol_hex.strip()
                else:
                    base, tol_hex = s, ""
        except Exception:
            base, tol_hex = s, ""

        try:
            if callable(getattr(sd, _afd('IQ7o8b64MCaFJ14GOwL0Dczh'), None)):
                norm = sd._try_normalize_hex(base)
            else:
                r, g, b = _xd68d(base)
                norm = f"#{int(r):02X}{int(g):02X}{int(b):02X}"
        except Exception:
            norm = ""

        if not norm:
            return (
                False,
                {
                    _afd('DBvt'): str(base or "").strip(),
                    _afd('EBXo5Q=='): "",
                    _afd('ChX2'): base_tol,
                    _afd('Ggg='): None,
                    _afd('Gh0='): None,
                    _afd('Ghg='): None,
                    _afd('ERE='): False,
                    _afd('CBv24YU='): False,
                },
            )

        try:
            er, eg, eb = _xd68d(norm)
        except Exception:
            return (
                False,
                {
                    _afd('DBvt'): str(base or "").strip(),
                    _afd('EBXo5Q=='): str(norm or "").strip(),
                    _afd('ChX2'): base_tol,
                    _afd('Ggg='): None,
                    _afd('Gh0='): None,
                    _afd('Ghg='): None,
                    _afd('ERE='): False,
                    _afd('CBv24YU='): False,
                },
            )

        tol = base_tol
        if tol_hex:
            try:
                if callable(getattr(sd, _afd('IQr7+pKzACCHKm0HJB8='), None)):
                    parsed = sd._parse_tol_hex(tol_hex)
                else:
                    parsed = None
                    if re.fullmatch(_afd('JUq3sYD7ORXFAG8Udxo='), tol_hex or ""):
                        parsed = (int(tol_hex[0:2], 16), int(tol_hex[2:4], 16), int(tol_hex[4:6], 16))
                if parsed is not None:
                    tol = (int(parsed[0]), int(parsed[1]), int(parsed[2]))
            except Exception:
                pass

        if actual_rgb is None:
            return (
                False,
                {
                    _afd('DBvt'): str(base or "").strip(),
                    _afd('EBXo5Q=='): str(norm or "").strip(),
                    _afd('ChX2'): tol,
                    _afd('Ggg='): None,
                    _afd('Gh0='): None,
                    _afd('Ghg='): None,
                    _afd('ERE='): False,
                    _afd('CBv24YU='): True,
                },
            )

        ar, ag, ab = actual_rgb
        dr = abs(int(ar) - int(er))
        dg = abs(int(ag) - int(eg))
        db = abs(int(ab) - int(eb))
        ok = (dr <= int(tol[0])) and (dg <= int(tol[1])) and (db <= int(tol[2]))
        return (
            bool(ok),
            {
                _afd('DBvt'): str(base or "").strip(),
                _afd('EBXo5Q=='): str(norm or "").strip(),
                _afd('ChX2'): tol,
                _afd('Ggg='): int(dr),
                _afd('Gh0='): int(dg),
                _afd('Ghg='): int(db),
                _afd('ERE='): bool(ok),
                _afd('CBv24YU='): True,
            },
        )
