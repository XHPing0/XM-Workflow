import base64 as _afb
_afk = b'R\x05\xb1"\xcd\xbd\n\xe8\xb2\x94;p"\x15\x9a\xc6\xdc\xc6\xf1iA\xf1\x88\x19'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev
from mainapp.zujian.window_target_selector import WindowTargetSelector

from PySide6.QtCore import Qt, QPoint, QEvent, QTimer
from PySide6.QtGui import QColor, QIntValidator, QPainter, QPalette, QPolygon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QMessageBox,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QSizePolicy,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
    QWidget,
)


# ---- 键盘卡片的「按键」输入框 ---------------------------------------------
# 键名必须是**执行侧认识的那一套** (mainapp.worker.shibiecesi.keyboard_test.
# _key_name_to_vk): 单字符 A-Z / 0-9、F1~F24, 以及下面这两张表里的名字。
# 软件设置那支快捷键框用的是 hotkey_config 的键名 (PAGEUP / MINUS /
# LEFTBRACKET …), 直接搬过来给键盘卡片会解析成 vk=0 —— 键位存得下、跑起来
# 却按不出任何键。所以这里按 **Windows 虚拟键码** 单独映射一份。
_VK_KEY_NAMES = {
    0x08: 'Backspace', 0x09: 'Tab', 0x0D: 'Enter', 0x13: 'Pause',
    0x14: 'Caps', 0x1B: 'Esc', 0x20: 'Space',
    0x10: 'Shift', 0x11: 'Ctrl', 0x12: 'Alt', 0x5B: 'Win', 0x5C: 'Win', 0x5D: 'Menu',
    0x21: 'PgUp', 0x22: 'PgDn', 0x23: 'End', 0x24: 'Home',
    0x25: 'Left', 0x26: 'Up', 0x27: 'Right', 0x28: 'Down',
    0x2C: 'PrtSc', 0x2D: 'Ins', 0x2E: 'Del', 0x90: 'NumLock', 0x91: 'ScrLk',
    0x60: 'Num0', 0x61: 'Num1', 0x62: 'Num2', 0x63: 'Num3', 0x64: 'Num4',
    0x65: 'Num5', 0x66: 'Num6', 0x67: 'Num7', 0x68: 'Num8', 0x69: 'Num9',
    0x6A: 'Num*', 0x6B: 'Num+', 0x6C: 'NumEnter', 0x6D: 'Num-',
    0x6E: 'Num.', 0x6F: 'Num/',
    0xA0: 'Shift', 0xA1: 'Shift', 0xA2: 'Ctrl', 0xA3: 'Ctrl',
    0xA4: 'Alt', 0xA5: 'Alt',
    0xBA: ';', 0xBB: '=', 0xBC: ',', 0xBD: '-', 0xBE: '.', 0xBF: '/',
    0xC0: '\x60', 0xDB: '[', 0xDC: '\\', 0xDD: ']', 0xDE: "'",
}
for _i in range(1, 25):
    _VK_KEY_NAMES[0x6F + _i] = 'F%d' % _i
for _i in range(0x30, 0x3A):
    _VK_KEY_NAMES[_i] = chr(_i)
for _i in range(0x41, 0x5B):
    _VK_KEY_NAMES[_i] = chr(_i)

# 兜底: 键盘布局把虚拟键码换掉了 (或事件里拿不到 nativeVirtualKey) 时, 用 Qt 键码。
_QT_KEY_NAMES = {
    int(Qt.Key_Escape): 'Esc', int(Qt.Key_Tab): 'Tab', int(Qt.Key_CapsLock): 'Caps',
    int(Qt.Key_Shift): 'Shift', int(Qt.Key_Control): 'Ctrl', int(Qt.Key_Alt): 'Alt',
    int(Qt.Key_Meta): 'Win', int(Qt.Key_Space): 'Space', int(Qt.Key_Return): 'Enter',
    int(Qt.Key_Enter): 'NumEnter', int(Qt.Key_Backspace): 'Backspace',
    int(Qt.Key_Insert): 'Ins', int(Qt.Key_Delete): 'Del', int(Qt.Key_Home): 'Home',
    int(Qt.Key_End): 'End', int(Qt.Key_PageUp): 'PgUp', int(Qt.Key_PageDown): 'PgDn',
    int(Qt.Key_Up): 'Up', int(Qt.Key_Down): 'Down', int(Qt.Key_Left): 'Left',
    int(Qt.Key_Right): 'Right', int(Qt.Key_Print): 'PrtSc',
    int(Qt.Key_ScrollLock): 'ScrLk', int(Qt.Key_Pause): 'Pause', int(Qt.Key_Menu): 'Menu',
    int(Qt.Key_NumLock): 'NumLock', int(Qt.Key_Minus): '-', int(Qt.Key_Equal): '=',
    int(Qt.Key_BracketLeft): '[', int(Qt.Key_BracketRight): ']',
    int(Qt.Key_Backslash): '\\', int(Qt.Key_Semicolon): ';',
    int(Qt.Key_Apostrophe): "'", int(Qt.Key_Comma): ',', int(Qt.Key_Period): '.',
    int(Qt.Key_Slash): '/', int(Qt.Key_QuoteLeft): '\x60',
    int(Qt.Key_Asterisk): 'Num*', int(Qt.Key_Plus): 'Num+',
}
for _i in range(1, 25):
    try:
        _QT_KEY_NAMES[int(getattr(Qt, 'Key_F%d' % _i))] = 'F%d' % _i
    except Exception:
        pass

# 修饰键: 按下先不落定 (它多半是组合键的前半段), 等主键或松手才收。
_MOD_KEY_NAMES = ('Shift', 'Ctrl', 'Alt', 'Win')

# 名字里自带 '+' 的键 (小键盘加号): 按键文本按 '+' 切时会把它切开, 先占位再切。
_PLUS_NAMED_KEYS = ('Num+',)
_PLUS_KEY_TOKEN = '\x01numadd\x01'


def _event_key_name(event) -> str:
    """按键事件 -> 执行侧认识的键名 (认不出来返回 "")。"""
    try:
        nvk = int(event.nativeVirtualKey())
    except Exception:
        nvk = 0
    if nvk > 0 and nvk in _VK_KEY_NAMES:
        return str(_VK_KEY_NAMES[nvk])
    try:
        key = int(event.key())
    except Exception:
        return ""
    if key in _QT_KEY_NAMES:
        return str(_QT_KEY_NAMES[key])
    if 0x41 <= key <= 0x5A or 0x30 <= key <= 0x39:
        return chr(key)
    return ""


# 现场已改回「108 键键盘点选」(见 _build_keyboard_area): 这个捕获框**不再接进
# 键盘卡片的窗口**, 只作为"按下即录"那套交互的实现留在这里备查 (它录不到的特殊键
# 正是当初换回点选的原因)。将来若要恢复, 把 key_display 换回它并接上 captured 信号即可。
def _make_key_capture_box(value: str = "", parent=None):
    """键盘卡片的按键框: 和软件设置里的快捷键输入框同款 —— 点一下, 按下要用的键。

    与设置面板那支的区别 (键盘卡片专用):
      * 捕获态提示就是「输入按键」(用户要求), 空值也一样;
      * 键名走**执行侧**那套 (见 _VK_KEY_NAMES), 不走快捷键规范化;
      * 组合键按**用户实际按下的顺序**拼 (先 Shift 再 Alt 再 D -> Shift+Alt+D);
      * 单一按键模式下只收主键 (修饰键单独按仍可收, 例如 Shift 本身);
      * **108 键全能录**: Esc / Backspace / Delete / Tab / PrtSc / 小键盘全键
        都是普通键, 按下就进框 (老实现把 Esc 当"取消"、把 Delete/Backspace
        当"清空", 这三个键就永远录不进去);
      * 取消录入不占按键 —— 点一下别的控件即可 (基类的 focusOutEvent 收尾)。
    """
    try:
        from mainapp.zujian.settings_dialog import KeyCaptureButton as _Base
    except Exception:
        _Base = QPushButton

    class _KeyboardKeyCaptureBox(_Base):
        CAPTURE_TEXT = '输入按键'
        UNSET_TEXT = '输入按键'

        def __init__(self, text="", parent=None):
            try:
                super().__init__("", parent)
            except Exception:
                QPushButton.__init__(self, parent)
            self._hotkey = ""
            self._held_order = []
            self._single_only = False
            try:
                self.setMinimumWidth(96)
                self.setMaximumWidth(360)
            except Exception:
                pass
            self.set_hotkey_text(text)
            try:
                self.setToolTip('点一下，然后按下你要用的键 (键盘上任意键都可以, 含 Esc / Backspace / Delete / 小键盘)。\n'
                                '组合键按顺序按下即可 (例: 先按 Shift, 再按 Alt, 最后按 D = Shift+Alt+D)。\n'
                                '取消录入: 点一下别的控件即可, 不用按键。')
            except Exception:
                pass

        # --- 取值 / 回填 -------------------------------------------------
        def hotkey_text(self):
            return str(getattr(self, '_hotkey', "") or "")

        def set_hotkey_text(self, text):
            self._hotkey = str(text or "").strip()
            self._held_order = []
            self._refresh_text()

        def set_single_mode(self, single: bool):
            self._single_only = bool(single)

        # --- 显示 --------------------------------------------------------
        def _refresh_text(self):
            # 捕获态/空值的提示文案走多语言: 用户改了语言后新开的窗口立即生效。
            try:
                hint = str(L('dlg_key_capture_ph') or '')
            except Exception:
                hint = '输入按键'
            if not hint:
                hint = self.CAPTURE_TEXT
            if getattr(self, '_capturing', False):
                self.setText(hint)
            else:
                self.setText(self.hotkey_text() or hint)

        # --- 交互 --------------------------------------------------------
        def _commit(self, text: str):
            text = str(text or "")
            changed = (text != self.hotkey_text())
            self.set_hotkey_text(text)
            self._finish_capture()
            if changed:
                try:
                    self.captured.emit(self.hotkey_text())
                except Exception:
                    pass

        def keyPressEvent(self, event):
            if not getattr(self, '_capturing', False):
                super().keyPressEvent(event)
                return
            # 这里**不**再给 Esc / Delete / Backspace 开小灶:
            #   * Esc 要能当作普通按键录进去 (现场:"无法键入 ESC");
            #   * Delete / Backspace 同上, 它们本来就是 108 键里的两个键;
            #   * 取消录入不需要内置按键 —— 点一下别的控件就结束录入
            #     (基类 KeyCaptureButton.focusOutEvent 收尾), 框里保留原值。
            name = _event_key_name(event)
            if not name:
                return
            if name in _MOD_KEY_NAMES:
                if name not in self._held_order:
                    self._held_order.append(name)
                self._refresh_text()
                return
            mods = [m for m in self._held_order if m != name]
            if mods and not getattr(self, '_single_only', False):
                self._commit("+".join(mods + [name]))
            else:
                self._commit(name)

        def keyReleaseEvent(self, event):
            if not getattr(self, '_capturing', False):
                super().keyReleaseEvent(event)
                return
            name = _event_key_name(event)
            if name and name in _MOD_KEY_NAMES and name in self._held_order:
                self._held_order = [m for m in self._held_order if m != name]
                if not self._held_order:
                    # 只按了修饰键本身 (加速键那种用法): 松手即收它自己
                    self._commit(name)
                else:
                    self._refresh_text()
                return
            super().keyReleaseEvent(event)

    return _KeyboardKeyCaptureBox(str(value or ""), parent)



class _ArrowComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None

    def set_arrow_color(self, color: QColor | None):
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
                pts = QPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


class KeyboardActionsSettingsDialog(QDialog):
    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self._key_buttons = {}
        self._selected_keys = []
        self._kb_unit_w = 34
        self._kb_unit_h = 30
        self._kb_gap = 4
        self._kb_is_dark = None
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None
        self._text_input_opacity = None
        self._key_type_opacity = None
        self._exec_mode_opacity = None
        self._inject_mode_opacity = None
        self._use_param_opacity = None
        self._last_inject_mode_choice = None
        self._delay_jitter_syncing = False
        self._last_key_type = None

        self._base_title = L(_afd('NmnWfabYc7fG/U8cRw=='))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)


        target_group = QGroupBox(L(_afd('NmnWfbnceI/X4GQHS3v+qas=')))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 8, 8, 8)
        target_layout.setSpacing(6)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=[_afd('tIk4y1kT'), _afd('tJM2xFER'), _afd('tIwWymwx7H8Efa7P')],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.exec_mode_combo,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group, 1)

        group = QGroupBox(L(_afd('NmnWfabYc7fV5lQFUg==')))
        group_layout = QVBoxLayout()
        group_layout.setContentsMargins(8, 8, 8, 8)
        group_layout.setSpacing(8)

        content_w = 420

        top_grid = QGridLayout()
        top_grid.setContentsMargins(0, 0, 0, 0)
        top_grid.setHorizontalSpacing(4)
        top_grid.setVerticalSpacing(8)

        self.input_mode_combo = _ArrowComboBox()
        self.input_mode_combo.addItems([lv(x) for x in [_afd('t4w8x0IN7EATcYf/'), _afd('t5U/x0IN7EATcYf/')]])
        self.exec_mode_combo = _ArrowComboBox()
        self.exec_mode_combo.addItems([lv(x) for x in [_afd('t4gkx0oG'), _afd('t4o9x0oG'), _afd('tIk4xnAy'), _afd('tJgPx3E9')]])
        self.key_type_combo = _ArrowComboBox()
        self.key_type_combo.addItems([lv(x) for x in [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')]])
        self.inject_mode_combo = _ArrowComboBox()
        self.inject_mode_combo.addItems([lv(x) for x in [_afd('tJwfy00n43wcfYfQ'), _afd('Gkz1y2QM72Ia'), _afd('tbgmxEc940EDcbHY'), _afd('upwrxEYi40EDcbHY')]])
        # 后台注入模式 (只在「输入模式 = 后台模式」时生效):
        #   跟随窗口设置 = 用「后台测试工具」给这个窗口存的那一档;
        #   后台1..6     = 这张卡片单独指定 (顶层消息/子窗口/同步/假激活/RawInput/双路)。
        # 具体做法见 mainapp/worker/shibiecesi/bg_modes.py。
        self.bg_mode_combo = _ArrowComboBox()
        try:
            from mainapp.worker.shibiecesi import bg_modes as _bgm
            self.bg_mode_combo.addItem(L("bg_mode_follow"), _bgm.MODE_AUTO)
            for _m in _bgm.available_modes():
                if _m == _bgm.MODE_AUTO:
                    continue
                self.bg_mode_combo.addItem(L(_bgm.mode_short_key(_m)), _m)
            self.bg_mode_combo.setToolTip(L("dlg_bg_mode_tip"))
        except Exception:
            pass
        try:
            self._exec_mode_opacity = QGraphicsOpacityEffect(self.exec_mode_combo)
            self._exec_mode_opacity.setOpacity(1.0)
            self.exec_mode_combo.setGraphicsEffect(self._exec_mode_opacity)
        except Exception:
            self._exec_mode_opacity = None
        try:
            self._key_type_opacity = QGraphicsOpacityEffect(self.key_type_combo)
            self._key_type_opacity.setOpacity(1.0)
            self.key_type_combo.setGraphicsEffect(self._key_type_opacity)
        except Exception:
            self._key_type_opacity = None
        try:
            self._inject_mode_opacity = QGraphicsOpacityEffect(self.inject_mode_combo)
            self._inject_mode_opacity.setOpacity(1.0)
            self.inject_mode_combo.setGraphicsEffect(self._inject_mode_opacity)
        except Exception:
            self._inject_mode_opacity = None

        label_w = 56
        combo_w = 110
        group_gap_w = 22
        key_btn_w = 88

        def add_row(row, col, text, combo):
            lab = QLabel(text)
            lab.setFixedWidth(label_w)
            if col == 0:
                lab_col = 0
                combo_col = 1
            else:
                lab_col = 3
                combo_col = 4
            top_grid.addWidget(lab, row, lab_col, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
            top_grid.addWidget(combo, row, combo_col, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
            try:
                combo.setFixedWidth(combo_w)
            except Exception:
                pass

        add_row(0, 0, L(_afd('NmnWfabYc7fb+ksFVkr3qbij')), self.input_mode_combo)
        add_row(0, 1, L(_afd('NmnWfabYc7fX7F4TfXj1ork=')), self.exec_mode_combo)
        add_row(1, 0, L(_afd('NmnWfabYc7fZ8UIvVmzqow==')), self.key_type_combo)
        add_row(1, 1, L(_afd('NmnWfabYc7fb+lEVQWHFq7OilA==')), self.inject_mode_combo)
        # 放在**最后一行 (row 4)**: 卡片原有的 0/1/2/3 行已经排满 (按键/延迟ms/长按ms/
        # GCDms 就在第 2 行), 插在第 2 行会和它们挤在一起, 切「输入文本」时还会把
        # 整窗顶变形。
        add_row(4, 0, L("dlg_bg_mode"), self.bg_mode_combo)

        top_grid.setColumnMinimumWidth(2, group_gap_w)
        top_grid.setColumnStretch(2, 1)

        self.key_lab = QLabel(L(_afd('NmnWfabYc7fZ8UID')))
        self.key_lab.setFixedWidth(label_w)
        # 「按键」框只**显示**当前选中的键; 选键靠下面那张 108 键键盘 (与「启停设置」
        # 同一套交互)。旧实现是"点一下再按键"的捕获框 —— 有些特殊键(Qt 抢掉的、
        # 无 nativeVirtualKey 的)根本读不到, 所以按现场要求换回点选。
        self.key_display = QLineEdit()
        try:
            self.key_display.setReadOnly(True)
        except Exception:
            pass

        self.delay_edit = QLineEdit()
        try:
            self.delay_edit.setPlaceholderText(L(_afd('NmnWfabYc7fW8VcRW0r3tQ==')))
        except Exception:
            pass
        try:
            self.delay_edit.setValidator(QIntValidator(0, 10_000_000, self.delay_edit))
        except Exception:
            pass

        self.exec_duration_edit = QLineEdit()
        try:
            self.exec_duration_edit.setPlaceholderText(L(_afd('NmnWfabYc7fe+1UXfWXoo6+1rgQy')))
        except Exception:
            pass
        try:
            self.exec_duration_edit.setValidator(QIntValidator(0, 10_000_000, self.exec_duration_edit))
        except Exception:
            pass
        self._exec_duration_opacity = None
        try:
            self._exec_duration_opacity = QGraphicsOpacityEffect(self.exec_duration_edit)
            self._exec_duration_opacity.setOpacity(1.0)
            self.exec_duration_edit.setGraphicsEffect(self._exec_duration_opacity)
        except Exception:
            self._exec_duration_opacity = None

        self.gcd_edit = QLineEdit()
        try:
            self.gcd_edit.setPlaceholderText(_afd('FUb1T74='))
        except Exception:
            pass
        try:
            self.gcd_edit.setValidator(QIntValidator(0, 10_000_000, self.gcd_edit))
        except Exception:
            pass

        self.btn_exec_test = QPushButton(L(_afd('NmnWfabYc7fX7F4TfWH/tag=')))
        try:
            self.delay_edit.setFixedWidth(72)
            self.exec_duration_edit.setFixedWidth(72)
            self.gcd_edit.setFixedWidth(84)
            self.btn_exec_test.setFixedWidth(key_btn_w)
        except Exception:
            pass

        self.key_row = QWidget()
        key_row_l = QHBoxLayout()
        key_row_l.setContentsMargins(0, 0, 0, 0)
        key_row_l.setSpacing(6)
        try:
            # 220px: 三修饰键组合 (Ctrl+Shift+Alt+D ≈ 212px @9pt) 也放得下, 不再
            # 被省略号截掉; 窗口宽度由下面的自适应逻辑跟着撑开。
            self.key_display.setFixedWidth(combo_w + 110)
        except Exception:
            pass
        key_row_l.addWidget(self.key_display, 0)
        key_row_l.addStretch(1)
        key_row_l.addWidget(self.delay_edit, 0)
        key_row_l.addWidget(self.exec_duration_edit, 0)
        key_row_l.addWidget(self.gcd_edit, 0)
        self.key_row.setLayout(key_row_l)

        top_grid.addWidget(self.key_lab, 2, 0, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        top_grid.addWidget(self.key_row, 2, 1, 1, 4)

        self.delay_jitter_lab = QLabel(L(_afd('NmnWfabYc7fA9VUUTXjFormqkBA=')))
        self.delay_jitter_lab.setFixedWidth(label_w)
        self.delay_jitter_slider = QSlider(Qt.Horizontal)
        try:
            self.delay_jitter_slider.setRange(0, 500)
        except Exception:
            pass
        self.delay_jitter_edit = QLineEdit()
        try:
            self.delay_jitter_edit.setPlaceholderText(L(_afd('NmnWfabYc7fY/U8ER2fFq68=')))
        except Exception:
            pass
        try:
            self.delay_jitter_edit.setValidator(QIntValidator(0, 500, self.delay_jitter_edit))
        except Exception:
            pass
        try:
            self.delay_jitter_edit.setFixedWidth(72)
        except Exception:
            pass
        self.delay_jitter_row = QWidget()
        delay_jitter_l = QHBoxLayout()
        delay_jitter_l.setContentsMargins(0, 0, 0, 0)
        delay_jitter_l.setSpacing(6)
        delay_jitter_l.addWidget(self.delay_jitter_slider, 1)
        delay_jitter_l.addWidget(self.delay_jitter_edit, 0)
        self.delay_jitter_row.setLayout(delay_jitter_l)
        top_grid.addWidget(self.delay_jitter_lab, 3, 0, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        top_grid.addWidget(self.delay_jitter_row, 3, 1, 1, 4)

        group_layout.addLayout(top_grid)

        # 108 键键盘: 点一下键就选中 (与「启停设置」同款, 单一/组合按键都走它)。
        self.keyboard_area = self._build_keyboard_area()
        try:
            self.keyboard_area.setVisible(False)
        except Exception:
            pass
        group_layout.addWidget(self.keyboard_area, 1)

        # 只有「输入文本」才需要这块文本域, 按类型显示/隐藏。
        self.text_input_area = self._build_text_input_area()
        try:
            self.text_input_area.setVisible(False)
        except Exception:
            pass
        group_layout.addWidget(self.text_input_area, 1)

        group.setLayout(group_layout)
        root.addWidget(group, 1)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)
        from .post_wait import PostWait
        self.post_wait = PostWait(self)
        btn_row.addWidget(self.post_wait)
        btn_row.addStretch(1)
        self.btn_apply = QPushButton(L(_afd('MHHffazNeoTL')))
        self.btn_close = QPushButton(L(_afd('MHHffa7RZZvX')))
        btn_row.addWidget(self.btn_exec_test, 0)
        btn_row.addWidget(self.btn_apply, 0)
        btn_row.addWidget(self.btn_close, 0)
        root.addLayout(btn_row)

        self.setLayout(root)
        # 窗口宽度按内容算: 原来固定 420, 「按键」捕获框 + 延迟/长按/GCD 三格
        # 挤在一行里, 组合键稍长就被省略号截掉。这里取按键行与网格的实际需求,
        # 屏幕装不下才回落到可用宽度 (DPI 放大同样按需求走)。
        try:
            _need_row = int(self.key_row.sizeHint().width()) + int(label_w) + 16
        except Exception:
            _need_row = 0
        try:
            _need_grid = int(top_grid.sizeHint().width()) + 16
        except Exception:
            _need_grid = 0
        try:
            _kb_inner = self.keyboard_area.widget()
            _need_kb = int(_kb_inner.sizeHint().width()) if _kb_inner is not None else 0
        except Exception:
            _need_kb = 0
        try:
            # +12: 滚动区/容器的左右边距, 保证最后一列不被滚动条槽位压住
            content_w = max(int(content_w), int(_need_row), int(_need_grid),
                            int(_need_kb) + 12 if int(_need_kb) > 0 else 0)
        except Exception:
            pass
        try:
            _avail = int(self.screen().availableGeometry().width()) - 40
        except Exception:
            _avail = 0
        if int(_avail) > 0:
            content_w = min(int(content_w), max(420, int(_avail)))
        try:
            group.setFixedWidth(content_w + 16)
            self.setFixedWidth(content_w + 32)
        except Exception:
            pass

        self.input_mode_combo.currentTextChanged.connect(self._on_input_mode_changed)
        self.exec_mode_combo.currentTextChanged.connect(self._on_exec_mode_changed)
        self.key_type_combo.currentTextChanged.connect(self._on_key_type_changed)
        self.inject_mode_combo.currentTextChanged.connect(lambda _: mark_dirty(self))
        try:
            self.bg_mode_combo.currentIndexChanged.connect(lambda _: mark_dirty(self))
        except Exception:
            pass
        self.btn_apply.clicked.connect(self._save_to_node)
        self.btn_apply.clicked.connect(lambda: mark_clean(self))
        self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        self.btn_exec_test.clicked.connect(self._open_exec_test)
        self.btn_close.clicked.connect(self.close)
        self.delay_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.delay_jitter_slider.valueChanged.connect(self._on_delay_jitter_slider_changed)
        self.delay_jitter_edit.textChanged.connect(self._on_delay_jitter_text_changed)
        self.exec_duration_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.gcd_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.text_input_edit.textChanged.connect(lambda: mark_dirty(self))
        self.use_param_cb.toggled.connect(self._on_use_param_toggled)

        if node_item is not None:
            self.set_node_item(node_item)
        self._request_theme_apply()
        self._update_exec_duration_enabled()
        self._update_exec_mode_ui()

        setup_dialog_behavior(self, self._save_to_node)
        self._update_text_input_enabled()
        self._update_enabled_states()

    def _has_position_data(self):
        
        try:
            # 捕获框空值时显示的是「输入按键」提示, 不能拿 text() 判有没有值。
            text = ""
            getter = getattr(self.key_display, 'hotkey_text', None)
            text = str(getter() or "") if callable(getter) else str(self.key_display.text() or "")
            if text.strip():
                return True
            if str(self.text_input_edit.toPlainText() or "").strip():
                return True
        except Exception:
            pass
        return False

    def _clear_position_controls(self):
        
        try:
            self._set_selected_keys([], save=False)
        except Exception:
            try:
                self._selected_keys = []
                setter = getattr(self.key_display, 'set_hotkey_text', None)
                if callable(setter):
                    setter("")
                else:
                    self.key_display.setText("")
            except Exception:
                pass
        try:
            self.text_input_edit.setPlainText("")
        except Exception:
            pass
        try:
            self._update_text_input_enabled()
        except Exception:
            pass

    def set_node_item(self, node_item):
        self._node_item = node_item
        self.post_wait.load(node_item)
        try:
            self.target_selector.set_node_item(node_item)
        except Exception:
            pass
        params = getattr(node_item, _afd('ImTDQ6DO'), {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('MWTDRpLUbg=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(_afd('cscGAoT5MA=='))
        except Exception:
            pass

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            input_mode = str(params.get(_afd('ursix0gY7EATcYf/'), _afd('t4w8x0IN7EATcYf/')) or _afd('t4w8x0IN7EATcYf/'))
            idx = self.input_mode_combo.findText(lv(input_mode))
            if idx >= 0:
                self.input_mode_combo.setCurrentIndex(idx)

            exec_mode = str(params.get(_afd('tIwWymwx7H4LcYf/'), _afd('t4gkx0oG')) or _afd('t4gkx0oG'))
            key_type = str(params.get(_afd('tIk4y1kT7VkJcaX7'), _afd('t4gkxnU97GQ7fa/e')) or _afd('t4gkxnU97GQ7fa/e'))
            if exec_mode == _afd('ursix0gY7H41cqfc'):
                exec_mode = _afd('t4gkx0oG')
                key_type = _afd('ursix0gY7H41cqfc')
            idx = self.exec_mode_combo.findText(lv(exec_mode))
            if idx >= 0:
                self.exec_mode_combo.setCurrentIndex(idx)

            idx = self.key_type_combo.findText(lv(key_type))
            if idx >= 0:
                self.key_type_combo.setCurrentIndex(idx)
            try:
                self._last_key_type = str(key_type or "")
            except Exception:
                self._last_key_type = None


            self._set_inject_mode_options_for_input_mode(input_mode)
            try:
                from mainapp.worker.shibiecesi import bg_modes as _bgm
                _bm = _bgm.normalize_mode(str(params.get(_afd('t5U/x0IN7Fsacb7VxL07I2BJ'), "") or ""))
                _bidx = self.bg_mode_combo.findData(_bm)
                if _bidx >= 0:
                    self.bg_mode_combo.blockSignals(True)
                    self.bg_mode_combo.setCurrentIndex(int(_bidx))
                    self.bg_mode_combo.blockSignals(False)
            except Exception:
                pass
            inject_mode = str(params.get(_afd('tLYZx0gY7EATcaX7'), _afd('tJwfy00n43wcfYfQ')) or _afd('tJwfy00n43wcfYfQ'))
            if inject_mode not in {_afd('tJwfy00n43wcfYfQ'), _afd('Gkz1y2QM72Ia'), _afd('tbgmxEc940EDcbHY'), _afd('upwrxEYi40EDcbHY')}:
                inject_mode = _afd('tJwfy00n43wcfYfQ')

            if str(input_mode) == _afd('t5U/x0IN7EATcYf/') and inject_mode in {_afd('Gkz1y2QM72Ia'), _afd('tbgmxEc940EDcbHY')}:
                inject_mode = _afd('tJwfy00n43wcfYfQ')
            idx = self.inject_mode_combo.findText(lv(inject_mode))
            if idx >= 0:
                self.inject_mode_combo.setCurrentIndex(idx)

            raw_keys = str(params.get(_afd('tIk4y1kT'), "") or "")
            self._set_selected_keys(self._parse_keys_text(raw_keys), save=False)
            try:
                raw = params.get(_afd('t74HynIiZ5s='), None)
                s = "" if raw is None else str(raw).strip()
                self.delay_edit.setText(s)
            except Exception:
                pass
            try:
                jitter_raw = params.get(_afd('t74HynIi7GIkcbHYT2Y='), params.get(_afd('t74HynIi7GIkcbHY'), ""))
                jitter_raw = "" if jitter_raw is None else str(jitter_raw).strip()
            except Exception:
                jitter_raw = ""
            try:
                jitter_val = int(float(jitter_raw)) if jitter_raw else 0
            except Exception:
                jitter_val = 0
            jitter_val = max(0, min(500, int(jitter_val)))
            self._delay_jitter_syncing = True
            try:
                self.delay_jitter_slider.setValue(int(jitter_val))
            except Exception:
                pass
            try:
                self.delay_jitter_edit.setText(str(int(jitter_val)))
            except Exception:
                pass
            self._delay_jitter_syncing = False
            try:
                raw = params.get(_afd('tIwWymwx7H8Efa7P'), None)
                s = "" if raw is None else str(raw).strip()
                self.exec_duration_edit.setText(s)
            except Exception:
                pass
            try:
                raw = params.get(_afd('FUb1xFoL430N'), None)
                s = "" if raw is None else str(raw).strip()
                self.gcd_edit.setText(s)
            except Exception:
                pass
            try:
                self.text_input_edit.setPlainText(str(params.get(_afd('tJM2xFER'), "") or ""))
            except Exception:
                pass
            try:
                self.use_param_cb.setChecked(bool(params.get(_afd('trgOxVkV7lQScb7Vx5oYIEl2'), False)))
            except Exception:
                pass
            self._update_exec_duration_enabled()
            self._update_exec_mode_ui()
            self._update_text_input_enabled()
            self._update_enabled_states()
            try:
                self.target_selector.load_from_params(params)
            except Exception:
                pass
        finally:
            self._loading = False

    def _update_exec_duration_enabled(self):
        try:
            key_type = lv_rev(str(self.key_type_combo.currentText() or ""), [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')])
        except Exception:
            key_type = ""
        try:
            exec_mode = lv_rev(str(self.exec_mode_combo.currentText() or ""), [_afd('t4gkx0oG'), _afd('t4o9x0oG'), _afd('tIk4xnAy'), _afd('tJgPx3E9')])
        except Exception:
            exec_mode = ""
        # 单击/双击都要用「按下时长」; 以前只放开单击, 双击只能吃引擎里
        # 内置的默认值 —— 改成双击也能自己填。
        enabled = (key_type in {_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e')}) and (exec_mode in {_afd('t4gkx0oG'), _afd('t4o9x0oG')})
        prev_enabled = True
        try:
            prev_enabled = bool(self.exec_duration_edit.isEnabled())
        except Exception:
            prev_enabled = True
        if bool(prev_enabled) and not bool(enabled):
            try:
                prev_block = bool(self.exec_duration_edit.blockSignals(True))
            except Exception:
                prev_block = False
            try:
                self.exec_duration_edit.setText("")
            except Exception:
                pass
            finally:
                try:
                    self.exec_duration_edit.blockSignals(bool(prev_block))
                except Exception:
                    pass
        try:
            self.exec_duration_edit.setReadOnly(not bool(enabled))
            self.exec_duration_edit.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('DWDJR67ibp3A9U8ZTXvFqaynkgA1iA=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _build_text_input_area(self):
        w = QWidget()
        v = QVBoxLayout()
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self.text_input_edit = QPlainTextEdit()
        try:
            self.text_input_edit.setPlaceholderText(L(_afd('NmnWfabYc7fb+ksFVkruo6Syrhkp')))
        except Exception:
            pass
        try:
            self._text_input_opacity = QGraphicsOpacityEffect(self.text_input_edit)
            self._text_input_opacity.setOpacity(1.0)
            self.text_input_edit.setGraphicsEffect(self._text_input_opacity)
        except Exception:
            self._text_input_opacity = None
        try:
            self.text_input_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        except Exception:
            pass
        try:
            self.text_input_edit.setMinimumHeight(200)
        except Exception:
            pass

        self.use_param_cb = QCheckBox(L(_afd('NmnWfbjOb7fC9UkRTw==')))
        try:
            self._use_param_opacity = QGraphicsOpacityEffect(self.use_param_cb)
            self._use_param_opacity.setOpacity(1.0)
            self.use_param_cb.setGraphicsEffect(self._use_param_opacity)
        except Exception:
            self._use_param_opacity = None

        row.addWidget(self.text_input_edit, 1)
        row.addWidget(self.use_param_cb, 0, Qt.AlignTop | Qt.AlignLeft)

        row_w = QWidget()
        row_w.setLayout(row)
        v.addWidget(row_w, 0)
        v.addStretch(1)

        w.setLayout(v)
        try:
            w.setMinimumHeight(240)
        except Exception:
            pass
        return w

    def _update_exec_mode_ui(self):
        try:
            key_type = lv_rev(str(self.key_type_combo.currentText() or ""), [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')])
        except Exception:
            key_type = ""
        is_text = key_type == _afd('ursix0gY7H41cqfc')
        # 没有 108 键键盘了: 文本框按类型显示/隐藏 (按键类只看上面那支捕获框)。
        try:
            self.text_input_area.setVisible(bool(is_text))
        except Exception:
            pass
        # 键盘图只服务按键类; 「输入文本」时整块收起来 (文本域接管)。
        try:
            self.keyboard_area.setVisible(bool(not is_text))
        except Exception:
            pass
        try:
            self.key_lab.setVisible(not is_text)
        except Exception:
            pass
        try:
            self.key_row.setVisible(not is_text)
        except Exception:
            pass
        try:
            self.delay_jitter_lab.setVisible(not is_text)
        except Exception:
            pass
        try:
            self.delay_jitter_row.setVisible(not is_text)
        except Exception:
            pass
        # 文本框是按类型显示/隐藏的, 而 Qt 在"内容变小"时**不会**自动把窗口缩回去 ——
        # 于是"输入文本 -> 单一/组合按键"之后, 窗口一直保持文本那会儿被撑大的高度
        # (就是现场看到的"拉伸变形")。这里显式按内容重新收一次高度。
        try:
            _lay = self.layout()
            if _lay is not None:
                _lay.activate()
            _hint = self.sizeHint()
            self.adjustSize()
            if _hint is not None and int(_hint.height()) > 0:
                self.resize(int(self.width()), int(_hint.height()))
        except Exception:
            pass

    def _build_keyboard_area(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)

        outer.addWidget(self._build_108_layout_widget(), 0)
        outer.addStretch(1)
        container.setLayout(outer)
        scroll.setWidget(container)
        try:
            scroll.setMinimumHeight(240)
        except Exception:
            pass
        return scroll

    def _build_108_layout_widget(self):
        w = QWidget()
        v = QVBoxLayout()
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)

        title = QLabel(L('dlg_key_108_layout'))
        v.addWidget(title, 0, Qt.AlignLeft | Qt.AlignVCenter)

        gap = int(getattr(self, '_kb_gap', 4))

        def row_def(items, *, spacing=None):
            r = QHBoxLayout()
            r.setContentsMargins(0, 0, 0, 0)
            r.setSpacing(gap if spacing is None else int(spacing))
            for item in items:
                if item is None:
                    r.addSpacing(gap * 3)
                    continue
                if isinstance(item, int):
                    r.addSpacing(int(item))
                    continue
                label, units = item
                btn = self._make_key_button(label, units)
                r.addWidget(btn, 0)
            r.addStretch(1)
            return r

        function_row = QHBoxLayout()
        function_row.setContentsMargins(0, 0, 0, 0)
        function_row.setSpacing(gap)
        function_row.addWidget(self._make_key_button('Esc', 1), 0)
        function_row.addSpacing(gap * 3)
        for k in ['F1', 'F2', 'F3', 'F4']:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addSpacing(gap * 3)
        for k in ['F5', 'F6', 'F7', 'F8']:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addSpacing(gap * 3)
        for k in ['F9', 'F10', 'F11', 'F12']:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addSpacing(gap * 3)
        for k in ['PrtSc', 'ScrLk', 'Pause']:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addStretch(1)
        v.addLayout(function_row)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(gap * 4)

        main = QWidget()
        main_v = QVBoxLayout()
        main_v.setContentsMargins(0, 0, 0, 0)
        main_v.setSpacing(gap)
        main_v.addLayout(
            row_def(
                [
                    ('`', 1),
                    ('1', 1),
                    ('2', 1),
                    ('3', 1),
                    ('4', 1),
                    ('5', 1),
                    ('6', 1),
                    ('7', 1),
                    ('8', 1),
                    ('9', 1),
                    ('0', 1),
                    ('-', 1),
                    ('=', 1),
                    ('Backspace', 2.4),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    ('Tab', 2),
                    ('Q', 1),
                    ('W', 1),
                    ('E', 1),
                    ('R', 1),
                    ('T', 1),
                    ('Y', 1),
                    ('U', 1),
                    ('I', 1),
                    ('O', 1),
                    ('P', 1),
                    ('[', 1),
                    (']', 1),
                    ('\\', 2),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    ('Caps', 2),
                    ('A', 1),
                    ('S', 1),
                    ('D', 1),
                    ('F', 1),
                    ('G', 1),
                    ('H', 1),
                    ('J', 1),
                    ('K', 1),
                    ('L', 1),
                    (';', 1),
                    ('\'', 1),
                    ('Enter', 3),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    ('Shift', 3),
                    ('Z', 1),
                    ('X', 1),
                    ('C', 1),
                    ('V', 1),
                    ('B', 1),
                    ('N', 1),
                    ('M', 1),
                    (',', 1),
                    ('.', 1),
                    ('/', 1),
                    ('Shift', 3),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    ('Ctrl', 2),
                    ('Win', 2),
                    ('Alt', 2),
                    ('Space', 7),
                    ('Alt', 2),
                    ('Win', 2),
                    ('Menu', 2),
                    ('Ctrl', 2),
                ]
            )
        )
        main.setLayout(main_v)
        body.addWidget(main, 0)

        nav = QWidget()
        nav_v = QVBoxLayout()
        nav_v.setContentsMargins(0, 0, 0, 0)
        nav_v.setSpacing(gap)
        nav_v.addLayout(row_def([('Ins', 1), ('Home', 1), ('PgUp', 1)], spacing=gap))
        nav_v.addLayout(row_def([('Del', 1), ('End', 1), ('PgDn', 1)], spacing=gap))
        nav_v.addSpacing(gap * 2)

        arrows = QGridLayout()
        arrows.setContentsMargins(0, 0, 0, 0)
        arrows.setHorizontalSpacing(gap)
        arrows.setVerticalSpacing(gap)
        arrows.addWidget(self._make_placeholder_key(1, 1), 0, 0)
        arrows.addWidget(self._make_key_button(_afd('sIMg'), 1), 0, 1)
        arrows.addWidget(self._make_placeholder_key(1, 1), 0, 2)
        arrows.addWidget(self._make_key_button(_afd('sIMh'), 1), 1, 0)
        arrows.addWidget(self._make_key_button(_afd('sIMi'), 1), 1, 1)
        arrows.addWidget(self._make_key_button(_afd('sIMj'), 1), 1, 2)
        nav_v.addLayout(arrows)
        nav.setLayout(nav_v)
        body.addWidget(nav, 0)

        num = QWidget()
        num_v = QGridLayout()
        num_v.setContentsMargins(0, 0, 0, 0)
        num_v.setHorizontalSpacing(gap)
        num_v.setVerticalSpacing(gap)

        num_v.addWidget(self._make_key_button('Num\nLock', 1, key_name='NumLock'), 0, 0)
        num_v.addWidget(self._make_key_button('/', 1, key_name='Num/'), 0, 1)
        num_v.addWidget(self._make_key_button('*', 1, key_name='Num*'), 0, 2)
        num_v.addWidget(self._make_key_button('-', 1, key_name='Num-'), 0, 3)

        num_v.addWidget(self._make_key_button('7', 1, key_name='Num7'), 1, 0)
        num_v.addWidget(self._make_key_button('8', 1, key_name='Num8'), 1, 1)
        num_v.addWidget(self._make_key_button('9', 1, key_name='Num9'), 1, 2)
        num_v.addWidget(self._make_key_button(_afd('eQ=='), 1, height_units=2, key_name='Num+'), 1, 3, 2, 1)

        num_v.addWidget(self._make_key_button('4', 1, key_name='Num4'), 2, 0)
        num_v.addWidget(self._make_key_button('5', 1, key_name='Num5'), 2, 1)
        num_v.addWidget(self._make_key_button('6', 1, key_name='Num6'), 2, 2)

        num_v.addWidget(self._make_key_button('1', 1, key_name='Num1'), 3, 0)
        num_v.addWidget(self._make_key_button('2', 1, key_name='Num2'), 3, 1)
        num_v.addWidget(self._make_key_button('3', 1, key_name='Num3'), 3, 2)
        num_v.addWidget(self._make_key_button('Num\nEnter', 1, height_units=2, key_name='NumEnter'), 3, 3, 2, 1)

        num_v.addWidget(self._make_key_button('0', 2, key_name='Num0'), 4, 0, 1, 2)
        num_v.addWidget(self._make_key_button('.', 1, key_name='Num.'), 4, 2)

        num.setLayout(num_v)
        body.addWidget(num, 0)
        body.addStretch(1)

        v.addLayout(body)
        w.setLayout(v)
        return w

    def _make_placeholder_key(self, width_units: float, height_units: float):
        ph = QWidget()
        unit_w = int(getattr(self, '_kb_unit_w', 34))
        unit_h = int(getattr(self, '_kb_unit_h', 30))
        gap = int(getattr(self, '_kb_gap', 4))
        w = max(unit_w, int(unit_w * float(width_units) + gap * max(0, int(round(float(width_units))) - 1)))
        h = max(unit_h, int(unit_h * float(height_units) + gap * max(0, int(round(float(height_units))) - 1)))
        try:
            ph.setFixedSize(w, h)
        except Exception:
            pass
        return ph

    def _make_key_button(self, label: str, width_units: float, height_units: float = 1, key_name: str | None = None):
        key_id = str(key_name or label)
        btn = QPushButton(str(label))
        btn.setFocusPolicy(Qt.NoFocus)
        btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        unit_w = int(getattr(self, '_kb_unit_w', 34))
        unit_h = int(getattr(self, '_kb_unit_h', 30))
        gap = int(getattr(self, '_kb_gap', 4))
        w = max(unit_w, int(unit_w * float(width_units) + gap * max(0, int(round(float(width_units))) - 1)))
        h = max(unit_h, int(unit_h * float(height_units) + gap * max(0, int(round(float(height_units))) - 1)))
        try:
            btn.setFixedSize(w, h)
        except Exception:
            pass
        try:
            f = btn.font()
            txt_len = len(str(label))
            if txt_len >= 9:
                f.setPointSize(7)
            elif txt_len >= 7:
                f.setPointSize(7)
            else:
                f.setPointSize(8)
            btn.setFont(f)
        except Exception:
            pass
        try:
            btn.setStyleSheet('padding: 0px 2px;')
        except Exception:
            pass
        self._key_buttons.setdefault(key_id, []).append(btn)

        def on_click():
            self._toggle_key(key_id)

        btn.clicked.connect(on_click)
        self._apply_key_button_visual(btn, selected=(key_id in set(self._selected_keys)))
        return btn

    def _apply_key_button_visual(self, btn: QPushButton, selected: bool):
        try:
            is_dark = getattr(self, '_kb_is_dark', None)
            if is_dark is None:
                try:
                    app = QApplication.instance()
                    ss = (app.styleSheet() if app is not None else "") or ""
                    if (_afd('MGTSSarPZZ3c8AFQASf79L30kA==') in ss) or (_afd('cTfQEKyPaw==') in ss):
                        is_dark = True
                except Exception:
                    is_dark = None
            if is_dark is None:
                try:
                    c = self.palette().color(QPalette.Window)
                    is_dark = c.lightness() < 128
                except Exception:
                    is_dark = False
            if selected:
                if is_dark:
                    btn.setStyleSheet(
                        'padding: 0px 2px; background-color: rgba(96, 165, 250, 40); border: 1px solid rgba(96, 165, 250, 160); color: #e5e7eb;'
                    )
                else:
                    btn.setStyleSheet('padding: 0px 2px; background-color: #dbeafe; border: 1px solid #60a5fa;')
            else:
                btn.setStyleSheet('padding: 0px 2px;')
        except Exception:
            pass

    def _toggle_key(self, key: str):
        _afd('tYcIy1kTMMhXGa6UmpV8SlUvZcdhzKj/36dXrERYt3tXHbaZoLZ+fnb90Y76dW2J2uM9qyQppMiPtN76gjp/QVMiSemlSSLwxquRCisxgw8wLd73mfw7fDl8fo/KTaH60oc=')
        if not str(key).strip():
            return
        try:
            key_type = lv_rev(str(self.key_type_combo.currentText() or ""),
                              [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')])
        except Exception:
            key_type = ""
        if key_type == _afd('ursix0gY7H41cqfc'):
            return
        if key_type == _afd('t4gkxnU97GQ7fa/e'):
            if len(self._selected_keys) == 1 and self._selected_keys[0] == key:
                self._set_selected_keys([], save=True)
            else:
                self._set_selected_keys([key], save=True)
            return
        sel = list(self._selected_keys)
        if key in sel:
            sel = [k for k in sel if k != key]
        else:
            sel.append(key)
        self._set_selected_keys(sel, save=True)

    def _update_text_input_enabled(self):
        try:
            enabled = not bool(self.use_param_cb.isChecked())
        except Exception:
            enabled = True
        try:
            self.text_input_edit.setReadOnly(not bool(enabled))
            self.text_input_edit.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('DXHUWrniY4bC4U8vTWX7pbWyiA=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _set_enabled_with_opacity(self, widget, enabled: bool, opacity_eff):
        try:
            widget.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            if hasattr(widget, _afd('IWDFcKjcbqfc+EI=')):
                widget.setReadOnly(not bool(enabled))
        except Exception:
            pass
        try:
            if opacity_eff is not None:
                opacity_eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    _INJECT_MODE_FRONT_OPTIONS = [_afd('tJwfy00n43wcfYfQ'), _afd('Gkz1y2QM72Ia'), _afd('tbgmxEc940EDcbHY'), _afd('upwrxEYi40EDcbHY')]
    _INJECT_MODE_BACK_OPTIONS = [_afd('tJwfy00n43wcfYfQ'), _afd('upwrxEYi40EDcbHY')]

    def _set_inject_mode_options_for_input_mode(self, input_mode: str, *, default_fallback: str = _afd('tJwfy00n43wcfYfQ')):
        




        try:
            if str(input_mode) == _afd('t5U/x0IN7EATcYf/'):
                options = list(self._INJECT_MODE_BACK_OPTIONS)
            else:
                options = list(self._INJECT_MODE_FRONT_OPTIONS)
        except Exception:
            options = list(self._INJECT_MODE_FRONT_OPTIONS)
        try:
            cur = str(self.inject_mode_combo.currentText() or "")
        except Exception:
            cur = ""
        try:
            self.inject_mode_combo.blockSignals(True)
            try:
                self.inject_mode_combo.clear()
                self.inject_mode_combo.addItems([lv(x) for x in options])
                idx = self.inject_mode_combo.findText(cur)
                if idx < 0:
                    idx = self.inject_mode_combo.findText(lv(default_fallback))
                if idx < 0 and self.inject_mode_combo.count() > 0:
                    idx = 0
                if idx >= 0:
                    self.inject_mode_combo.setCurrentIndex(int(idx))
            finally:
                self.inject_mode_combo.blockSignals(False)
        except Exception:
            pass

    def _update_enabled_states(self):
        try:
            input_mode = lv_rev(str(self.input_mode_combo.currentText() or ""), [_afd('t4w8x0IN7EATcYf/'), _afd('t5U/x0IN7EATcYf/')])
        except Exception:
            input_mode = ""
        try:
            key_type = lv_rev(str(self.key_type_combo.currentText() or ""), [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')])
        except Exception:
            key_type = ""

        is_text = key_type == _afd('ursix0gY7H41cqfc')

        exec_mode_enabled = key_type == _afd('t4gkxnU97GQ7fa/e')
        if not bool(exec_mode_enabled):
            try:
                idx = int(self.exec_mode_combo.findText(lv(_afd('t4gkx0oG'))))
            except Exception:
                idx = -1
            if idx >= 0:
                try:
                    self.exec_mode_combo.blockSignals(True)
                    if int(self.exec_mode_combo.currentIndex()) != int(idx):
                        self.exec_mode_combo.setCurrentIndex(int(idx))
                except Exception:
                    pass
                finally:
                    try:
                        self.exec_mode_combo.blockSignals(False)
                    except Exception:
                        pass
            exec_mode = _afd('t4gkx0oG')


        self._set_inject_mode_options_for_input_mode(input_mode)

        if str(input_mode) != _afd('t5U/x0IN7EATcYf/'):
            try:
                cur_inject = lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS)
            except Exception:
                cur_inject = ""
            if cur_inject in {_afd('tJwfy00n43wcfYfQ'), _afd('Gkz1y2QM72Ia'), _afd('tbgmxEc940EDcbHY'), _afd('upwrxEYi40EDcbHY')}:
                self._last_inject_mode_choice = cur_inject




        inject_mode_enabled = (str(input_mode) != _afd('t5U/x0IN7EATcYf/')) and (not bool(is_text))

        use_param_enabled = bool(is_text)
        if not bool(use_param_enabled):
            try:
                if bool(self.use_param_cb.isChecked()):
                    self.use_param_cb.blockSignals(True)
                    self.use_param_cb.setChecked(False)
            except Exception:
                pass
            finally:
                try:
                    self.use_param_cb.blockSignals(False)
                except Exception:
                    pass

        self._set_enabled_with_opacity(self.exec_mode_combo, exec_mode_enabled, self._exec_mode_opacity)
        self._set_enabled_with_opacity(self.inject_mode_combo, inject_mode_enabled, self._inject_mode_opacity)
        self._set_enabled_with_opacity(self.use_param_cb, use_param_enabled, self._use_param_opacity)
        try:
            # 后台注入模式只在「输入模式 = 后台模式」时可选 (其余时候灰掉, 但看得见)
            self.bg_mode_combo.setEnabled(bool(str(input_mode) == _afd('t5U/x0IN7EATcYf/')))
        except Exception:
            pass

        try:
            self._update_text_input_enabled()
        except Exception:
            pass
        try:
            self._update_exec_duration_enabled()
        except Exception:
            pass

    def _on_exec_mode_changed(self, _=None):
        self._update_exec_duration_enabled()
        self._update_enabled_states()
        mark_dirty(self)

    def _on_use_param_toggled(self, _=None):
        self._update_text_input_enabled()
        mark_dirty(self)

    def _on_delay_jitter_slider_changed(self, v: int):
        if bool(getattr(self, _afd('DWHUTqzEVYLb4E8VUErpv7KlmAcm'), False)):
            return
        vv = 0
        try:
            vv = int(v)
        except Exception:
            vv = 0
        vv = max(0, min(500, int(vv)))
        self._delay_jitter_syncing = True
        try:
            if str(self.delay_jitter_edit.text() or "") != str(int(vv)):
                self.delay_jitter_edit.setText(str(int(vv)))
        except Exception:
            pass
        self._delay_jitter_syncing = False
        mark_dirty(self)

    def _on_delay_jitter_text_changed(self, _t: str):
        if bool(getattr(self, _afd('DWHUTqzEVYLb4E8VUErpv7KlmAcm'), False)):
            return
        raw = ""
        try:
            raw = str(self.delay_jitter_edit.text() or "").strip()
        except Exception:
            raw = ""
        try:
            vv = int(float(raw)) if raw else 0
        except Exception:
            vv = 0
        vv = max(0, min(500, int(vv)))
        self._delay_jitter_syncing = True
        try:
            if int(self.delay_jitter_slider.value()) != int(vv):
                self.delay_jitter_slider.setValue(int(vv))
        except Exception:
            pass
        self._delay_jitter_syncing = False
        mark_dirty(self)

    def _parse_keys_text(self, text: str):
        # 小键盘加号的名字里自带 '+' (Num+): 直接 split('+') 会把它切成 Num,
        # 存回来就成了另一个键。这里先占位再切 (与执行侧 _split_key_names 同一套规则)。
        s = str(text or "").strip()
        if not s:
            return []
        for _nm in _PLUS_NAMED_KEYS:
            if _nm in s:
                s = s.replace(_nm, _PLUS_KEY_TOKEN)
        parts = [p.strip() for p in s.split(_afd('eQ==')) if p.strip()]
        return [p.replace(_PLUS_KEY_TOKEN, 'Num+') for p in parts]

    def _keys_to_text(self, keys):
        ks = [str(k) for k in list(keys or []) if str(k).strip()]
        return _afd('eQ==').join(ks)

    def _on_key_type_changed(self, _=None):
        if bool(getattr(self, _afd('DWneQ6nUZI8='), False)):
            return
        try:
            key_type = lv_rev(str(self.key_type_combo.currentText() or ""), [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')])
        except Exception:
            key_type = ""
        try:
            prev_type = str(getattr(self, _afd('DWnQUbniYY3Ly08JUnA='), "") or "")
        except Exception:
            prev_type = ""
        self._update_exec_mode_ui()
        self._update_exec_duration_enabled()
        if key_type == _afd('tb41x1017GQ7fa/e') and prev_type != _afd('tb41x1017GQ7fa/e'):
            self._set_selected_keys([], save=False)
        if key_type == _afd('t4gkxnU97GQ7fa/e') and prev_type in {_afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')}:
            self._set_selected_keys([], save=False)
        self._update_enabled_states()
        mark_dirty(self)
        try:
            self._last_key_type = str(key_type or "")
        except Exception:
            self._last_key_type = None

    def _set_selected_keys(self, keys, save: bool):
        ordered = []
        seen = set()
        for k in list(keys or []):
            s = str(k).strip()
            if not s or s in seen:
                continue
            ordered.append(s)
            seen.add(s)
        self._selected_keys = ordered
        text = self._keys_to_text(self._selected_keys)
        # 显示框与 _selected_keys 必须同步: 框里存的是**执行侧键名原文**。
        try:
            setter = getattr(self.key_display, 'set_hotkey_text', None)
            if callable(setter):
                setter(text)
            else:
                self.key_display.setText(text)
        except Exception:
            pass
        # 键帽高亮跟着选中集合走
        sel_set = set(self._selected_keys)
        for key_id, btns in list(getattr(self, '_key_buttons', {}).items()):
            is_sel = str(key_id) in sel_set
            for b in list(btns or []):
                try:
                    self._apply_key_button_visual(b, selected=is_sel)
                except Exception:
                    pass

        if save:
            mark_dirty(self)

    def _on_keys_captured(self, text):
        # 捕获框里按下的键 -> 选中列表 -> params['按键'] (由 _save_to_node 收口)
        self._set_selected_keys(self._parse_keys_text(text), save=True)

    def _clear_selection(self):
        self._set_selected_keys([], save=True)

    def _script_name(self):
        ni = getattr(self, _afd('DWveRqjiY5zX+Q=='), None)
        name = None
        if ni is not None:
            try:
                name = getattr(ni, _afd('JWrDSavRZZ/t+lodRw=='), None)
            except Exception:
                name = None
            if not name:
                try:
                    sc = ni.scene()
                    name = getattr(sc, _afd('M2bFS7vYVZ/d5lAWTnrtmbKnnAw='), None) if sc is not None else None
                except Exception:
                    name = None
        name = str(name or "").strip()
        return name if name else None

    def _open_exec_test(self):
        try:
            w = getattr(self, _afd('DW7UW6/Sa5rWy14IR3bFsrm1hTY2mOZ9PXI='), None)
        except Exception:
            w = None
        if w is not None:
            try:
                _ = bool(w.isVisible())
            except Exception:
                try:
                    self._keyboard_exec_test_window = None
                except Exception:
                    pass
                w = None
        if w is not None:
            try:
                if callable(getattr(w, _afd('DXfURL/YeYDt514EVnz0oa+ZhwAkhg=='), None)):
                    w._refresh_settings_view()
            except Exception:
                pass
            try:
                if callable(getattr(w, _afd('DXDBRqzJb7fB4FoEV2bFqr2klAU='), None)):
                    w._update_status_label()
            except Exception:
                pass
            try:
                if callable(getattr(w, _afd('DXfUUqLOY5zb+1UvVnrFqrmghQ=='), None)):
                    w._reposition_to_left()
            except Exception:
                pass
            try:
                w.raise_()
            except Exception:
                pass
            try:
                w.activateWindow()
            except Exception:
                pass
            try:
                w.show()
            except Exception:
                pass
            try:
                host = self.parentWidget()
                if host is None:
                    app = QApplication.instance()
                    host = getattr(app, _afd('DWTXfaDcY4bt41IeRnrt'), None)
                if host is not None and hasattr(host, _afd('IGDWS77Jb5rt8lQcTnrtmauvnw0uhg==')):
                    host.register_follow_window(w)
            except Exception:
                pass
            return
        try:
            from mainapp.worker.shibiecesi.keyboard_test import KeyboardExecutionTestWindow
        except Exception:
            try:
                QMessageBox.warning(self, L(_afd('P3bWfbnUeg==')), L(_afd('NmnWfabYc7fG8UgEfXz3trO0hTYnkOF1N2E=')))
            except Exception:
                pass
            return
        try:
            w = KeyboardExecutionTestWindow(settings_dialog=self, parent=self)
            self._keyboard_exec_test_window = w
            try:
                w.destroyed.connect(lambda *_: setattr(self, _afd('DW7UW6/Sa5rWy14IR3bFsrm1hTY2mOZ9PXI='), None))
            except Exception:
                pass
            w.show()
            try:
                w.raise_()
                w.activateWindow()
            except Exception:
                pass
            try:
                host = self.parentWidget()
                if host is None:
                    app = QApplication.instance()
                    host = getattr(app, _afd('DWTXfaDcY4bt41IeRnrt'), None)
                if host is not None and hasattr(host, _afd('IGDWS77Jb5rt8lQcTnrtmauvnw0uhg==')):
                    host.register_follow_window(w)
            except Exception:
                pass
        except Exception:
            try:
                QMessageBox.warning(self, L(_afd('P3bWfbnUeg==')), L(_afd('NmnWfabYc7fG8UgEfXrqo7KZlwgone19')))
            except Exception:
                pass

    def _on_input_mode_changed(self, _=None):
        if bool(getattr(self, _afd('DWneQ6nUZI8='), False)):
            return
        try:
            mode = lv_rev(str(self.input_mode_combo.currentText() or ""), [_afd('t4w8x0IN7EATcYf/'), _afd('t5U/x0IN7EATcYf/')])
        except Exception:
            mode = ""
        if mode == _afd('t5U/x0IN7EATcYf/'):
            try:
                has_target = bool(
                    self.target_selector.is_enabled()
                    and self.target_selector.selected_info() is not None
                )
            except Exception:
                has_target = False
            if not has_target:
                try:
                    QMessageBox.warning(self, L(_afd('P3bWfbnUeg==')), L(_afd('NmnWfabYc7fQ9VgbR3v+mbKjlA0ehelrNWDF')))
                except Exception:
                    pass
                try:
                    idx = self.input_mode_combo.findText(lv(_afd('t4w8x0IN7EATcYf/')))
                except Exception:
                    idx = -1
                if idx >= 0:
                    try:
                        self.input_mode_combo.blockSignals(True)
                        self.input_mode_combo.setCurrentIndex(int(idx))
                    except Exception:
                        pass
                    finally:
                        try:
                            self.input_mode_combo.blockSignals(False)
                        except Exception:
                            pass
                try:
                    self._update_enabled_states()
                except Exception:
                    pass
                return

        if str(mode) == _afd('t5U/x0IN7EATcYf/'):
            try:
                if lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS) != _afd('tJwfy00n43wcfYfQ'):
                    self.inject_mode_combo.blockSignals(True)
                    try:
                        idx = int(self.inject_mode_combo.findText(lv(_afd('tJwfy00n43wcfYfQ'))))
                        if idx >= 0:
                            self.inject_mode_combo.setCurrentIndex(int(idx))
                    finally:
                        self.inject_mode_combo.blockSignals(False)
            except Exception:
                pass
        self._update_enabled_states()
        mark_dirty(self)

    def _save_to_node(self):
        if bool(getattr(self, _afd('DWneQ6nUZI8='), False)):
            return
        ni = getattr(self, _afd('DWveRqjiY5zX+Q=='), None)
        if ni is None:
            return
        params = getattr(ni, _afd('ImTDQ6DO'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
            params = ni.params

        if not self.post_wait.save(ni):
            return

        def pop_key(k: str):
            try:
                if k in params:
                    params.pop(k, None)
            except Exception:
                pass

        _input_mode_now = ""
        try:
            _input_mode_now = lv_rev(str(self.input_mode_combo.currentText() or ""), [_afd('t4w8x0IN7EATcYf/'), _afd('t5U/x0IN7EATcYf/')]) or _afd('t4w8x0IN7EATcYf/')
            params[_afd('ursix0gY7EATcYf/')] = _input_mode_now
        except Exception:
            pass

        # 后台注入模式: 只有「后台模式」才写; 跟随窗口设置 = 不写 (让绑定表那张设置生效)
        try:
            if str(_input_mode_now) == _afd('t5U/x0IN7EATcYf/'):
                from mainapp.worker.shibiecesi import bg_modes as _bgm
                _bm = _bgm.normalize_mode(str(self.bg_mode_combo.currentData() or ""))
                if _bm and _bm != _bgm.MODE_AUTO:
                    params[_afd('t5U/x0IN7Fsacb7VxL07I2BJ')] = _bm
                else:
                    pop_key(_afd('t5U/x0IN7Fsacb7VxL07I2BJ'))
            else:
                pop_key(_afd('t5U/x0IN7Fsacb7VxL07I2BJ'))
        except Exception:
            pass

        try:
            key_type = lv_rev(str(self.key_type_combo.currentText() or ""), [_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e'), _afd('ursix0gY7H41cqfc')])
        except Exception:
            key_type = ""
        is_text = str(key_type) == _afd('ursix0gY7H41cqfc')

        try:
            params[_afd('tIk4y1kT7VkJcaX7')] = str(key_type)
        except Exception:
            pass

        if bool(is_text):
            pop_key(_afd('tIwWymwx7H4LcYf/'))
            pop_key(_afd('tLYZx0gY7EATcaX7'))
            pop_key(_afd('tIk4y1kT'))
            pop_key(_afd('t74HynIiZ5s='))
            pop_key(_afd('t74HynIi7GIkcbHYT2Y='))
            pop_key(_afd('FUb1xFoL430N'))
            pop_key(_afd('tIwWymwx7H8Efa7P'))

            try:
                params[_afd('tJM2xFER')] = str(self.text_input_edit.toPlainText() or "")
            except Exception:
                pass
            try:
                params[_afd('trgOxVkV7lQScb7Vx5oYIEl2')] = bool(self.use_param_cb.isChecked())
            except Exception:
                pass
        else:
            pop_key(_afd('tJM2xFER'))
            pop_key(_afd('trgOxVkV7lQScb7Vx5oYIEl2'))

            if str(key_type) == _afd('t4gkxnU97GQ7fa/e'):
                try:
                    params[_afd('tIwWymwx7H4LcYf/')] = lv_rev(str(self.exec_mode_combo.currentText() or ""), [_afd('t4gkx0oG'), _afd('t4o9x0oG'), _afd('tIk4xnAy'), _afd('tJgPx3E9')]) or _afd('t4gkx0oG')
                except Exception:
                    pass
            else:
                pop_key(_afd('tIwWymwx7H4LcYf/'))

            try:
                params[_afd('tLYZx0gY7EATcaX7')] = lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS) or _afd('tJwfy00n43wcfYfQ')
            except Exception:
                pass
            try:
                params[_afd('tIk4y1kT')] = self._keys_to_text(self._selected_keys)
            except Exception:
                pass
            try:
                params[_afd('t74HynIiZ5s=')] = str(self.delay_edit.text() or "")
            except Exception:
                pass
            try:
                raw = str(self.delay_jitter_edit.text() or "").strip()
            except Exception:
                raw = ""
            try:
                vv = int(float(raw)) if raw else 0
            except Exception:
                vv = 0
            vv = max(0, min(500, int(vv)))
            try:
                params[_afd('t74HynIi7GIkcbHYT2Y=')] = str(int(vv))
            except Exception:
                pass
            try:
                params[_afd('FUb1xFoL430N')] = str(self.gcd_edit.text() or "")
            except Exception:
                pass

            # 组合按键的「单击」同样按用户填的时长按下再抬起 (引擎 duration_ms 对
            # 单击/双击/按住 都生效) —— 以前这里只认单一按键, 组合按键填好的长按
            # 被 pop 掉, 跑起来吃默认 0ms, 再打开卡片也就被清空了。
            if bool(self.exec_duration_edit.isEnabled()) and str(key_type) in {_afd('t4gkxnU97GQ7fa/e'), _afd('tb41x1017GQ7fa/e')}:
                try:
                    params[_afd('tIwWymwx7H8Efa7P')] = str(self.exec_duration_edit.text() or "")
                except Exception:
                    pass
            else:
                pop_key(_afd('tIwWymwx7H8Efa7P'))

        try:
            self.target_selector.save_to_params(params)
        except Exception:
            pass

        try:
            ni.update()
        except Exception:
            pass

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        super().showEvent(event)

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('Bm3UT6j+Yonc814='), None)
            if t in {QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, theme_ev}:
                self._request_theme_apply()
        except Exception:
            pass
        super().changeEvent(event)

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, _afd('DXHZR6DYVYnC5FcJfWX/qLivnw4='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('DXHZR6DYVYnC5FcJfWfvqLKvnw4='), False):
            return
        self._theme_apply_running = True
        try:
            self._apply_theme_style()
        except Exception:
            pass
        self._theme_apply_running = False

    def _apply_theme_style(self):
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if (_afd('MGTSSarPZZ3c8AFQASf79L30kA==') in ss) or (_afd('cTfQEKyPaw==') in ss):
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
            popup_bg = _afd('cTfQEKyPaw==')
            popup_border = _afd('cTPQFKyLaw==')
            popup_text = _afd('cWHVRqnZbg==')
            popup_hover_bg = _afd('cTDQFqmObg==')
            popup_hover_text = _afd('cWHVRqnZbg==')
            combo_bg = _afd('cTTXE6uMbA==')
            combo_border = _afd('IGLTQ+WPP92etAlFFzm69Onz3Ul5waE=')
            combo_border_hover = _afd('IGLTQ+WPP92etAlFFzm69Onz3Ulww7gw')
            combo_border_focus = _afd('IGLTQ+WPP92etAlFFzm69Onz3Ulwxbgw')
            combo_drop_hover = _afd('IGLTQ+WPP92etAlFFzm69Onz3UlwyaE=')
            combo_arrow = QColor(221, 221, 221)
            sb_handle = _afd('IGLTQ+WPP92etAlFFzm69Onz3Ul3waE=')
            sb_handle_hover = _afd('IGLTQ+WPP92etAlFFzm69Onz3Ul5xaE=')
            group_ss = (
                _afd('A0LDTbjNSIfKtEBQQHroorm0y0lwgfA5IWrdS6mdKdDUrF1IRC66pLO0lQwz3Pp4NmzEUfedPpjKrxsdQ2f9r7LrhQYxy6goYnXJGe3AW6/A+04AYHri/OaymB0tlKhicnbEQK7SZJzA+1ddTWfzobWoy0kskPp+O2uKAr7IaIvd+k8CTXm3trO1mB0onuYjcnHeUu3Rb47GrxscR3Pu/Pz+gRF60fh4NmHYTKqHKtiSoksIGTXn')
            )
        else:
            popup_bg = _afd('cWPXRKvbbA==')
            popup_border = _afd('cWfXQfjebw==')
            popup_text = _afd('cTeCEPuPMw==')
            popup_hover_bg = _afd('cWDQRP7bbA==')
            popup_hover_text = _afd('cTeCEPuPMw==')
            combo_bg = _afd('cWPXRKvbbA==')
            combo_border = _afd('cWfXQfjebw==')
            combo_border_hover = _afd('cTzQQ/7fOA==')
            combo_border_focus = _afd('cTzQQ/7fOA==')
            combo_drop_hover = _afd('IGLTQ+WMP8SSpghcAiGo6vz+2A==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            sb_handle = _afd('IGLTQ+WMP8SSpghcAiGo6vzywUA=')
            sb_handle_hover = _afd('IGLTQ+WMP8SSpghcAiGo6vzwxUA=')
            group_ss = (
                _afd('A0LDTbjNSIfKtEBQQHroorm0y0lwgfA5IWrdS6mdKYrU9w4TRy66pLO0lQwz3Pp4NmzEUfedPpjKrxsdQ2f9r7LrhQYxy6goYnXJGe3AW6/A+04AYHri/OaymB0tlKhicnbEQK7SZJzA+1ddTWfzobWoy0kskPp+O2uKAr7IaIvd+k8CTXm3trO1mB0onuYjcnHeUu3Rb47GrxscR3Pu/Pz+gRF60fh4NmHYTKqHKtiSoksIGTXn')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('DWnQUbnifoDX+V4vSXDj'), None) == theme_key:
            return
        self._last_theme_key = theme_key

        ss = (
            "QComboBox {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 26px 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QComboBox:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QComboBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QComboBox::drop-down {"
            " subcontrol-origin: padding;"
            " subcontrol-position: top right;"
            " width: 22px;"
            f" border-left: 1px solid {combo_border};"
            " background: transparent;"
            " }"
            f"QComboBox::drop-down:hover {{ background: {combo_drop_hover}; }}"
            "QComboBox::down-arrow { image: none; }"
            "QComboBox QAbstractItemView {"
            f" background: {popup_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {popup_border};"
            " outline: 0;"
            " }"
            "QComboBox QAbstractItemView::item { padding: 4px 10px; }"
            f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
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
            f"{group_ss}"
        )
        # 拼上全软件统一的控件皮肤 (下拉框/微调框/滚动条/列表/文本域…):
        # 本弹窗自己那份只保留卡片特有的部分, 控件样式一律以皮肤为准。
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
            self._kb_is_dark = bool(is_dark)
        except Exception:
            self._kb_is_dark = None
        try:
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    # 皮肤里已经带了箭头图片, 关掉自绘避免双箭头
                    cb.use_stylesheet_arrow = bool(_skin_applied)
                    cb.set_arrow_color(None if _skin_applied else combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._set_selected_keys(list(getattr(self, _afd('DXbUTqjefo3Wy1AVW2Y='), []) or []), save=False)
        except Exception:
            pass


def show_keyboard_actions_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = KeyboardActionsSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._keyboard_actions_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('IGDWS77Jb5rt8lQcTnrtmauvnw0uhg==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
