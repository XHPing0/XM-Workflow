import base64 as _afb
_afk = b'_\xdf"\x9c\x19GQ\xa2\xaaT\x11\xfc\x1f\xb8,|4\x19\xa0Bu\x81\x12\xb8'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev
from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save

from PySide6.QtCore import Qt, QPoint, QEvent, QTimer
from PySide6.QtGui import QColor, QPainter, QPalette, QPolygon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGroupBox,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
    QScrollArea,
    QWidget,
    QComboBox,
)


# 名字里自带 '+' 的键 (小键盘加号): 按键文本按 '+' 切时会把它切开,
# 先占位再切, 切完还原 (与 keyboard_actions / 执行侧同一套规则)。
_PLUS_NAMED_KEYS = ('Num+',)
_PLUS_KEY_TOKEN = '\x01numadd\x01'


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

    def paintEvent(self, event):
        super().paintEvent(event)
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


class StartStopModuleSettingsDialog(QDialog):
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
        self._mode_field = None
        self._mode_field_opacity = None
        self._hotkey_field = None
        self._hotkey_field_opacity = None

        self._base_title = L(_afd('O7NFw2syP/3ePWWQeg=='))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        group = QGroupBox(L(_afd('O7NFw2syP/3ePWWQeg==')))
        group_layout = QVBoxLayout()
        group_layout.setContentsMargins(8, 8, 8, 8)
        group_layout.setSpacing(8)

        content_w = 420
        label_w = 60
        combo_w = 130
        key_display_w = 130
        field_gap = 12

        self.control_combo = _ArrowComboBox()
        self.control_combo.addItems([lv(x) for x in [_afd('uESWepfitDIFsZtU'), _afd('uFyPdY3ptywNsZlK')]])
        self.control_combo.setFixedWidth(combo_w)

        self.mode_combo = _ArrowComboBox()
        self.mode_combo.addItems([lv(x) for x in [_afd('uVOreKTI'), _afd('uF2beZ78')]])
        self.mode_combo.setFixedWidth(combo_w)

        self.hotkey_combo = _ArrowComboBox()
        self.hotkey_combo.addItems([lv(x) for x in [_afd('umiEdY3p'), _afd('ulCRdY3p'), _afd('u2ePdY3p'), _afd('ulaveKfguDYE'), _afd('uk+seKfguDYE'), _afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')]])
        self.hotkey_combo.setFixedWidth(combo_w)

        self.key_display = QLineEdit()
        try:
            self.key_display.setReadOnly(True)
        except Exception:
            pass
        try:
            self.key_display.setFixedWidth(key_display_w)
        except Exception:
            pass

        def build_field(title: str, w: QWidget, *, fixed_w: int):
            field = QWidget()
            r = QHBoxLayout()
            r.setContentsMargins(0, 0, 0, 0)
            r.setSpacing(6)
            lab = QLabel(title)
            lab.setFixedWidth(label_w)
            r.addWidget(lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
            r.addWidget(w, 0, Qt.AlignLeft | Qt.AlignVCenter)
            field.setLayout(r)
            try:
                field.setFixedWidth(int(fixed_w))
            except Exception:
                pass
            return field

        combo_field_w = int(label_w + combo_w + 6)
        key_field_w = int(label_w + key_display_w + 6)

        control_field = build_field(L(_afd('O7NFw2syP/3JO3+IbddAI1h4wicZ')), self.control_combo, fixed_w=combo_field_w)
        self._mode_field = build_field(L(_afd('O7NFw2syP/3HO3WZQNRNHlF1')), self.mode_combo, fixed_w=combo_field_w)
        self._hotkey_field = build_field(L(_afd('O7NFw2syP/3CO2WXesFzEFV7xS4=')), self.hotkey_combo, fixed_w=combo_field_w)
        key_field = build_field(L(_afd('O7NFw2syP/3BMWijc9lOGVg=')), self.key_display, fixed_w=key_field_w)

        row1_w = QWidget()
        row1 = QHBoxLayout()
        row1.setContentsMargins(0, 0, 0, 0)
        row1.setSpacing(field_gap)
        row1.addWidget(control_field, 0, Qt.AlignLeft | Qt.AlignVCenter)
        row1.addWidget(self._mode_field, 0, Qt.AlignLeft | Qt.AlignVCenter)
        row1.addStretch(1)
        row1_w.setLayout(row1)
        group_layout.addWidget(row1_w, 0)

        row2_w = QWidget()
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(field_gap)
        row2.addWidget(self._hotkey_field, 0, Qt.AlignLeft | Qt.AlignVCenter)
        row2.addWidget(key_field, 0, Qt.AlignLeft | Qt.AlignVCenter)
        row2.addStretch(1)
        row2_w.setLayout(row2)
        group_layout.addWidget(row2_w, 0)

        try:
            self._mode_field_opacity = QGraphicsOpacityEffect(self._mode_field)
            self._mode_field_opacity.setOpacity(1.0)
            self._mode_field.setGraphicsEffect(self._mode_field_opacity)
        except Exception:
            self._mode_field_opacity = None

        try:
            self._hotkey_field_opacity = QGraphicsOpacityEffect(self._hotkey_field)
            self._hotkey_field_opacity.setOpacity(1.0)
            self._hotkey_field.setGraphicsEffect(self._hotkey_field_opacity)
        except Exception:
            self._hotkey_field_opacity = None

        self._key_display_opacity = None
        try:
            self._key_display_opacity = QGraphicsOpacityEffect(self.key_display)
            self._key_display_opacity.setOpacity(1.0)
            self.key_display.setGraphicsEffect(self._key_display_opacity)
        except Exception:
            self._key_display_opacity = None

        self._keyboard_widget = self._build_keyboard_area()

        self._keyboard_opacity = None
        try:
            self._keyboard_opacity = QGraphicsOpacityEffect(self._keyboard_widget)
            self._keyboard_opacity.setOpacity(1.0)
            self._keyboard_widget.setGraphicsEffect(self._keyboard_opacity)
        except Exception:
            self._keyboard_opacity = None

        group_layout.addWidget(self._keyboard_widget, 0)
        group.setLayout(group_layout)

        # 108 键键盘要能**完整显示**: 原来窗口固定 420 宽, 键盘被塞进滚动区里
        # 只能横向拖着看。这里按键盘的实际需求宽度把窗口撑开; 只有当屏幕确实
        # 装不下时才回落 (此时至少占满屏幕可用宽度, 仍可滚动查看)。
        try:
            _kb_inner = self._keyboard_widget.widget()
            _kb_need = int(_kb_inner.sizeHint().width()) if _kb_inner is not None else 0
        except Exception:
            _kb_need = 0
        if int(_kb_need) > 0:
            # +12: 滚动区/容器的左右边距, 保证最后一列不被滚动条槽位压住
            content_w = max(int(content_w), int(_kb_need) + 12)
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
        root.addWidget(group)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)
        from .interface_editor import edit_contract
        self.interface_button = QPushButton("输入与返回")
        self.interface_button.setAutoDefault(False)
        self.interface_button.clicked.connect(lambda: edit_contract(self,self._node_item))
        btn_row.addWidget(self.interface_button)
        btn_row.addStretch(1)
        self.btn_apply = QPushButton(L(_afd('PatMw3g3Ic7T')))
        self.btn_apply.setFixedWidth(72)
        self.btn_close = QPushButton(L(_afd('PatMw3orPtHP')))
        self.btn_close.setFixedWidth(72)
        btn_row.addWidget(self.btn_apply, 0, Qt.AlignRight | Qt.AlignVCenter)
        btn_row.addWidget(self.btn_close, 0, Qt.AlignRight | Qt.AlignVCenter)
        root.addLayout(btn_row)

        self.setLayout(root)

        self.btn_apply.clicked.connect(self._on_apply_clicked)
        self.btn_apply.clicked.connect(lambda: mark_clean(self))
        self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        self.btn_close.clicked.connect(self.close)

        self.control_combo.currentTextChanged.connect(self._on_control_changed)
        self.mode_combo.currentTextChanged.connect(lambda _: mark_dirty(self))
        self.hotkey_combo.currentTextChanged.connect(self._on_hotkey_changed)

        if node_item is not None:
            self.set_node_item(node_item)
        self._request_theme_apply()
        self._update_control_ui()
        self._update_hotkey_ui()
        setup_dialog_behavior(self, self._save_to_node)

    def set_node_item(self, node_item):
        self._node_item = node_item
        params = getattr(node_item, _afd('L75Q/XQ0'), {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('PL5Q+EYuNQ=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(L(_afd('O7NFw2syP/3ePWWQeudKEUA=')).format(card_id=card_id))
        except Exception:
            pass

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            ctrl = str(params.get(_afd('uk+NeZjbtywNsZlK'), _afd('uESWepfitDIFsZtU')) or _afd('uESWepfitDIFsZtU'))
            idx = self.control_combo.findText(lv(ctrl))
            if idx >= 0:
                self.control_combo.setCurrentIndex(idx)

            mode = str(params.get(_afd('uk+NeZjbtwoLsa1z'), _afd('uF2beZ78')) or _afd('uF2beZ78'))
            idx = self.mode_combo.findText(lv(mode))
            if idx >= 0:
                self.mode_combo.setCurrentIndex(idx)

            hk = str(params.get(_afd('uk+NeZjbtiEHvYVS'), _afd('umiEdY3p')) or _afd('umiEdY3p'))
            idx = self.hotkey_combo.findText(lv(hk))
            if idx >= 0:
                self.hotkey_combo.setCurrentIndex(idx)

            raw_keys = str(params.get(_afd('uk+NeZjbty4jvYVS'), "") or "")
            self._set_selected_keys(self._parse_keys_text(raw_keys), save=False)
        finally:
            self._loading = False
        self._update_control_ui()
        self._update_hotkey_ui()

    def _save_to_node(self):
        if bool(getattr(self, _afd('ALNN/X0uP8U='), False)):
            return
        ni = getattr(self, _afd('ALFN+HwYONbPOQ=='), None)
        if ni is None:
            return
        params = getattr(ni, _afd('L75Q/XQ0'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
            params = ni.params

        try:
            ctrl = lv_rev(str(self.control_combo.currentText() or ""), [_afd('uESWepfitDIFsZtU'), _afd('uFyPdY3ptywNsZlK')]) or _afd('uESWepfitDIFsZtU')
        except Exception:
            ctrl = _afd('uESWepfitDIFsZtU')
        try:
            hk = lv_rev(str(self.hotkey_combo.currentText() or ""), [_afd('umiEdY3p'), _afd('ulCRdY3p'), _afd('u2ePdY3p'), _afd('ulaveKfguDYE'), _afd('uk+seKfguDYE'), _afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')])
        except Exception:
            hk = ""
        is_kb = hk in {_afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')}

        try:
            params[_afd('uk+NeZjbtywNsZlK')] = ctrl
        except Exception:
            pass
        if ctrl == _afd('uESWepfitDIFsZtU'):
            try:
                params.pop(_afd('uk+NeZjbtwoLsa1z'), None)
                params.pop(_afd('uk+NeZjbtiEHvYVS'), None)
                params.pop(_afd('uk+NeZjbty4jvYVS'), None)
            except Exception:
                pass
        else:
            try:
                params[_afd('uk+NeZjbtwoLsa1z')] = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('uVOreKTI'), _afd('uF2beZ78')]) or _afd('uF2beZ78')
            except Exception:
                pass
            try:
                params[_afd('uk+NeZjbtiEHvYVS')] = hk
            except Exception:
                pass
            if is_kb and bool(getattr(self.key_display, _afd('Nqxn8nglPcfO'), lambda: True)()):
                try:
                    params[_afd('uk+NeZjbty4jvYVS')] = self._keys_to_text(self._selected_keys)
                except Exception:
                    pass
            else:
                try:
                    params.pop(_afd('uk+NeZjbty4jvYVS'), None)
                except Exception:
                    pass
        try:
            ni.update()
        except Exception:
            pass

    def _on_apply_clicked(self):
        self._save_to_node()
        mark_clean(self)

    def _on_control_changed(self, _=None):
        self._update_control_ui()
        mark_dirty(self)

    def _on_hotkey_changed(self, _=None):
        self._update_hotkey_ui()
        mark_dirty(self)

    def _set_enabled_with_opacity(self, w: QWidget, enabled: bool, eff: QGraphicsOpacityEffect | None):
        try:
            w.setEnabled(bool(enabled))
        except Exception:
            pass
        if eff is not None:
            try:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
            except Exception:
                pass

    def _update_control_ui(self):
        try:
            direct = lv_rev(str(self.control_combo.currentText() or ""), [_afd('uESWepfitDIFsZtU'), _afd('uFyPdY3ptywNsZlK')]) == _afd('uESWepfitDIFsZtU')
        except Exception:
            direct = False
        enabled = not bool(direct)
        if getattr(self, _afd('ALJN+HwYN8vPOHU='), None) is not None:
            self._set_enabled_with_opacity(self._mode_field, enabled, self._mode_field_opacity)
        if getattr(self, _afd('ALdN6HIiKP3MPXSQew=='), None) is not None:
            self._set_enabled_with_opacity(self._hotkey_field, enabled, self._hotkey_field_opacity)
        self._set_enabled_with_opacity(self.key_display, enabled, self._key_display_opacity)
        self._set_enabled_with_opacity(self._keyboard_widget, enabled, self._keyboard_opacity)
        if enabled:
            self._update_hotkey_ui()

    def _update_hotkey_ui(self):
        try:
            direct = lv_rev(str(self.control_combo.currentText() or ""), [_afd('uESWepfitDIFsZtU'), _afd('uFyPdY3ptywNsZlK')]) == _afd('uESWepfitDIFsZtU')
        except Exception:
            direct = False
        if direct:
            return
        try:
            hk = lv_rev(str(self.hotkey_combo.currentText() or ""), [_afd('umiEdY3p'), _afd('ulCRdY3p'), _afd('u2ePdY3p'), _afd('ulaveKfguDYE'), _afd('uk+seKfguDYE'), _afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')])
        except Exception:
            hk = ""
        is_mouse = hk in {_afd('umiEdY3p'), _afd('ulCRdY3p'), _afd('u2ePdY3p'), _afd('ulaveKfguDYE'), _afd('uk+seKfguDYE')}
        is_kb = hk in {_afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')}
        self._set_enabled_with_opacity(self.key_display, bool(is_kb), self._key_display_opacity)
        self._set_enabled_with_opacity(self._keyboard_widget, bool(is_kb), self._keyboard_opacity)
        if not is_kb:
            return

        if hk == _afd('tkuMe4LftC8/vYVS') and len(self._selected_keys) > 1:
            self._set_selected_keys(self._selected_keys[:1], save=True)

    def _parse_keys_text(self, text: str):
        # 小键盘加号 (Num+) 名字里自带 '+': 先占位再切, 否则回填会变成 Num
        s = str(text or "").strip()
        if not s:
            return []
        for _nm in _PLUS_NAMED_KEYS:
            if _nm in s:
                s = s.replace(_nm, _PLUS_KEY_TOKEN)
        parts = [p.strip() for p in s.split(_afd('dA==')) if p.strip()]
        return [p.replace(_PLUS_KEY_TOKEN, 'Num+') for p in parts]

    def _keys_to_text(self, keys):
        ks = [str(k) for k in list(keys or []) if str(k).strip()]
        return _afd('dA==').join(ks)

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

        title = QLabel(L(_afd('O7NFw2syP/3BMWiecNleGGttyTYZ5A==')))
        v.addWidget(title, 0, Qt.AlignLeft | Qt.AlignVCenter)

        gap = int(getattr(self, _afd('ALRAw34mIQ=='), 4))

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
        function_row.addWidget(self._make_key_button(_afd('GqxB'), 1), 0)
        function_row.addSpacing(gap * 3)
        for k in [_afd('Ge4='), _afd('Ge0='), _afd('Gew='), _afd('Ges=')]:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addSpacing(gap * 3)
        for k in [_afd('Geo='), _afd('Gek='), _afd('Geg='), _afd('Gec=')]:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addSpacing(gap * 3)
        for k in [_afd('GeY='), _afd('Ge4S'), _afd('Ge4T'), _afd('Ge4Q')]:
            function_row.addWidget(self._make_key_button(k, 1), 0)
        function_row.addSpacing(gap * 3)
        for k in [_afd('D61Wz3o='), _afd('DLxQ0HI='), _afd('D75X73w=')]:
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
                    (_afd('Pw=='), 1),
                    (_afd('bg=='), 1),
                    (_afd('bQ=='), 1),
                    (_afd('bA=='), 1),
                    (_afd('aw=='), 1),
                    (_afd('ag=='), 1),
                    (_afd('aQ=='), 1),
                    (_afd('aA=='), 1),
                    (_afd('Zw=='), 1),
                    (_afd('Zg=='), 1),
                    (_afd('bw=='), 1),
                    (_afd('cg=='), 1),
                    (_afd('Yg=='), 1),
                    (_afd('Hb5B92o3MMHP'), 2.4),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    (_afd('C75A'), 2),
                    (_afd('Dg=='), 1),
                    (_afd('CA=='), 1),
                    (_afd('Gg=='), 1),
                    (_afd('DQ=='), 1),
                    (_afd('Cw=='), 1),
                    (_afd('Bg=='), 1),
                    (_afd('Cg=='), 1),
                    (_afd('Fg=='), 1),
                    (_afd('EA=='), 1),
                    (_afd('Dw=='), 1),
                    (_afd('BA=='), 1),
                    (_afd('Ag=='), 1),
                    (_afd('Aw=='), 2),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    (_afd('HL5S7w=='), 2),
                    (_afd('Hg=='), 1),
                    (_afd('DA=='), 1),
                    (_afd('Gw=='), 1),
                    (_afd('GQ=='), 1),
                    (_afd('GA=='), 1),
                    (_afd('Fw=='), 1),
                    (_afd('FQ=='), 1),
                    (_afd('FA=='), 1),
                    (_afd('Ew=='), 1),
                    (_afd('ZA=='), 1),
                    (_afd('eA=='), 1),
                    (_afd('GrFW+Ws='), 3),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    (_afd('DLdL+m0='), 3),
                    (_afd('BQ=='), 1),
                    (_afd('Bw=='), 1),
                    (_afd('HA=='), 1),
                    (_afd('CQ=='), 1),
                    (_afd('HQ=='), 1),
                    (_afd('EQ=='), 1),
                    (_afd('Eg=='), 1),
                    (_afd('cw=='), 1),
                    (_afd('cQ=='), 1),
                    (_afd('cA=='), 1),
                    (_afd('DLdL+m0='), 3),
                ]
            )
        )
        main_v.addLayout(
            row_def(
                [
                    (_afd('HKtQ8A=='), 2),
                    (_afd('CLZM'), 2),
                    (_afd('HrNW'), 2),
                    (_afd('DK9D/3w='), 7),
                    (_afd('HrNW'), 2),
                    (_afd('CLZM'), 2),
                    (_afd('ErpM6Q=='), 2),
                    (_afd('HKtQ8A=='), 2),
                ]
            )
        )
        main.setLayout(main_v)
        body.addWidget(main, 0)

        nav = QWidget()
        nav_v = QVBoxLayout()
        nav_v.setContentsMargins(0, 0, 0, 0)
        nav_v.setSpacing(gap)
        nav_v.addLayout(row_def([(_afd('FrFR'), 1), (_afd('F7BP+Q=='), 1), (_afd('D7h37A=='), 1)], spacing=gap))
        nav_v.addLayout(row_def([(_afd('G7pO'), 1), (_afd('GrFG'), 1), (_afd('D7hm8g=='), 1)], spacing=gap))
        nav_v.addSpacing(gap * 2)

        arrows = QGridLayout()
        arrows.setContentsMargins(0, 0, 0, 0)
        arrows.setHorizontalSpacing(gap)
        arrows.setVerticalSpacing(gap)
        arrows.addWidget(self._make_placeholder_key(1, 1), 0, 0)
        arrows.addWidget(self._make_key_button(_afd('vVmz'), 1), 0, 1)
        arrows.addWidget(self._make_placeholder_key(1, 1), 0, 2)
        arrows.addWidget(self._make_key_button(_afd('vVmy'), 1), 1, 0)
        arrows.addWidget(self._make_key_button(_afd('vVmx'), 1), 1, 1)
        arrows.addWidget(self._make_key_button(_afd('vVmw'), 1), 1, 2)
        nav_v.addLayout(arrows)
        nav.setLayout(nav_v)
        body.addWidget(nav, 0)

        num = QWidget()
        num_v = QGridLayout()
        num_v.setContentsMargins(0, 0, 0, 0)
        num_v.setHorizontalSpacing(gap)
        num_v.setVerticalSpacing(gap)

        num_v.addWidget(self._make_key_button(_afd('EapPllUoMsk='), 1, key_name=_afd('EapP0HYkOg==')), 0, 0)
        num_v.addWidget(self._make_key_button(_afd('cA=='), 1, key_name=_afd('EapPsw==')), 0, 1)
        num_v.addWidget(self._make_key_button(_afd('dQ=='), 1, key_name=_afd('EapPtg==')), 0, 2)
        num_v.addWidget(self._make_key_button(_afd('cg=='), 1, key_name=_afd('EapPsQ==')), 0, 3)

        num_v.addWidget(self._make_key_button(_afd('aA=='), 1, key_name=_afd('EapPqw==')), 1, 0)
        num_v.addWidget(self._make_key_button(_afd('Zw=='), 1, key_name=_afd('EapPpA==')), 1, 1)
        num_v.addWidget(self._make_key_button(_afd('Zg=='), 1, key_name=_afd('EapPpQ==')), 1, 2)
        num_v.addWidget(self._make_key_button(_afd('dA=='), 1, height_units=2, key_name=_afd('EapPtw==')), 1, 3, 2, 1)

        num_v.addWidget(self._make_key_button(_afd('aw=='), 1, key_name=_afd('EapPqA==')), 2, 0)
        num_v.addWidget(self._make_key_button(_afd('ag=='), 1, key_name=_afd('EapPqQ==')), 2, 1)
        num_v.addWidget(self._make_key_button(_afd('aQ=='), 1, key_name=_afd('EapPqg==')), 2, 2)

        num_v.addWidget(self._make_key_button(_afd('bg=='), 1, key_name=_afd('EapPrQ==')), 3, 0)
        num_v.addWidget(self._make_key_button(_afd('bQ=='), 1, key_name=_afd('EapPrg==')), 3, 1)
        num_v.addWidget(self._make_key_button(_afd('bA=='), 1, key_name=_afd('EapPrw==')), 3, 2)
        num_v.addWidget(self._make_key_button(_afd('EapPllwpJcfY'), 1, height_units=2, key_name=_afd('EapP2XczNNA=')), 3, 3, 2, 1)

        num_v.addWidget(self._make_key_button(_afd('bw=='), 2, key_name=_afd('EapPrA==')), 4, 0, 1, 2)
        num_v.addWidget(self._make_key_button(_afd('cQ=='), 1, key_name=_afd('EapPsg==')), 4, 2)

        num.setLayout(num_v)
        body.addWidget(num, 0)
        body.addStretch(1)

        v.addLayout(body)
        w.setLayout(v)
        return w

    def _make_placeholder_key(self, width_units: float, height_units: float):
        ph = QWidget()
        unit_w = int(getattr(self, _afd('ALRAw2wpONb1Iw=='), 34))
        unit_h = int(getattr(self, _afd('ALRAw2wpONb1PA=='), 30))
        gap = int(getattr(self, _afd('ALRAw34mIQ=='), 4))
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
        unit_w = int(getattr(self, _afd('ALRAw2wpONb1Iw=='), 34))
        unit_h = int(getattr(self, _afd('ALRAw2wpONb1PA=='), 30))
        gap = int(getattr(self, _afd('ALRAw34mIQ=='), 4))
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
            btn.setStyleSheet(_afd('L75G+HApNpiKZGGEP4pcBA8='))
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
            is_dark = getattr(self, _afd('ALRAw3A0DsbLJno='), None)
            if is_dark is None:
                try:
                    app = QApplication.instance()
                    ss = (app.styleSheet() if app is not None else "") or ""
                    if (_afd('Pb5B9341PtfEMCvcPIpNTlUrwQ==') in ss) or (_afd('fO1Drnh1MA==') in ss):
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
                        _afd('L75G+HApNpiKZGGEP4pcBA85wiMW6nXKMKpM+DQkPs7FJivcbd9OHRwglm5VsCSNc/8QqSlrcZaafSrcfddeGFFrmmJE8WqYLLBO9X1nI8XINTnFKZQMTQIsjGJHtCKUf+4UrDB8ccHFOH6OJZgPGQF8lycXug==')
                    )
                else:
                    btn.setStyleSheet(_afd('L75G+HApNpiKZGGEP4pcBA85wiMW6nXKMKpM+DQkPs7FJivcPNxOGVV/xXlV433KO7pQpjl2IdqKJ36QdtwMXwIpwXcT4Ck='))
            else:
                btn.setStyleSheet(_afd('L75G+HApNpiKZGGEP4pcBA8='))
        except Exception:
            pass

    def _toggle_key(self, key: str):
        if not str(key).strip():
            return
        try:
            hk = lv_rev(str(self.hotkey_combo.currentText() or ""), [_afd('umiEdY3p'), _afd('ulCRdY3p'), _afd('u2ePdY3p'), _afd('ulaveKfguDYE'), _afd('uk+seKfguDYE'), _afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')])
        except Exception:
            hk = ""
        if hk not in {_afd('tkuMe4LftC8/vYVS'), _afd('tkuMe4LfthkusYF09iyC')}:
            return
        key_type = _afd('ulK3eKHHty4jvYVS') if hk == _afd('tkuMe4LftC8/vYVS') else _afd('uGSmeYnPty4jvYVS')
        if key_type == _afd('ulK3eKHHty4jvYVS'):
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
        try:
            self.key_display.setText(self._keys_to_text(self._selected_keys))
        except Exception:
            pass

        sel_set = set(self._selected_keys)
        for key_id, btns in list(self._key_buttons.items()):
            is_sel = str(key_id) in sel_set
            for b in list(btns or []):
                self._apply_key_button_visual(b, selected=is_sel)
        if save:
            mark_dirty(self)

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        super().showEvent(event)

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('C7dH8XwEOcPEM3Q='), None)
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
        if getattr(self, _afd('AKtK+XQiDsPaJH2FQMhJElBwziU='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('AKtK+XQiDsPaJH2FQMpZElpwziU='), False):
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
            pw = self.parentWidget()
            ss = (pw.styleSheet() if pw is not None else "") or ""
            if (_afd('Pb5B9341PtfEMCvcPIpNTlUrwQ==') in ss) or (_afd('fO1Drnh1MA==') in ss):
                is_dark = True
        except Exception:
            pass
        if not is_dark:
            try:
                app = QApplication.instance()
                ss = (app.styleSheet() if app is not None else "") or ""
                if (_afd('Pb5B9341PtfEMCvcPIpNTlUrwQ==') in ss) or (_afd('fO1Drnh1MA==') in ss):
                    is_dark = True
            except Exception:
                is_dark = False
        if not is_dark:
            try:
                pw = self.parentWidget()
                c = (pw.palette() if pw is not None else self.palette()).color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        if is_dark:
            popup_bg = _afd('fO1Drnh1MA==')
            popup_border = _afd('fOlDqnhxMA==')
            popup_text = _afd('fLtG+H0jNQ==')
            popup_hover_bg = _afd('fOpDqH10NQ==')
            popup_hover_text = _afd('fLtG+H0jNQ==')
            combo_bg = _afd('fO5ErX92Nw==')
            combo_border = _afd('LbhA/TF1ZJeGdCPJKpQMTgEsjGJNsTs=')
            combo_border_hover = _afd('LbhA/TF1ZJeGdCPJKpQMTgEsjGJEsyKR')
            combo_border_focus = _afd('LbhA/TF1ZJeGdCPJKpQMTgEsjGJEtSKR')
            combo_drop_hover = _afd('LbhA/TF1ZJeGdCPJKpQMTgEsjGJEuTs=')
            combo_arrow = QColor(221, 221, 221)
            sb_handle = _afd('LbhA/TF1ZJeGdCPJKpQMTgEsjGJDsTs=')
            sb_handle_hover = _afd('LbhA/TF1ZJeGdCPJKpQMTgEsjGJNtTs=')
            group_ss = (
                _afd('DphQ82w3E83SdGrcfddeGFFrmmJE8WqYLLBO9X1ncprMbHfEeYMMHltrxCcHrGDZO7ZX7yNnZdLSbzGRfspLFVo01C0FuzKJb69apzk6AOXYO2SMXddURg5tyTYZ5DLDf6xX/nooP9bYO33RcMpFG113mmIY4GDfNrEZvGoyM8HFOmWOcNQBDFtqyTYc7nyCf6tN7DkrNMTebzGQet5YRhQh0DpOoWLZO7tL8n59cZKKYmGEJJhR')
            )
        else:
            popup_bg = _afd('fLlE+n8hNw==')
            popup_border = _afd('fL1E/ywkNA==')
            popup_text = _afd('fO0Rri91aA==')
            popup_hover_bg = _afd('fLpD+iohNw==')
            popup_hover_text = _afd('fO0Rri91aA==')
            combo_bg = _afd('fLlE+n8hNw==')
            combo_border = _afd('fL1E/ywkNA==')
            combo_border_hover = _afd('fOZD/SolYw==')
            combo_border_focus = _afd('fOZD/SolYw==')
            combo_drop_hover = _afd('LbhA/TF2ZI6KZiLQP4weUBQhiQ==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            sb_handle = _afd('LbhA/TF2ZI6KZiLQP4weUBQtkGs=')
            sb_handle_hover = _afd('LbhA/TF2ZI6KZiLQP4weUBQvlGs=')
            group_ss = (
                _afd('DphQ82w3E83SdGrcfddeGFFrmmJE8WqYLLBO9X1ncsDMNySfeoMMHltrxCcHrGDZO7ZX7yNnZdLSbzGRfspLFVo01C0FuzKJb69apzk6AOXYO2SMXddURg5tyTYZ5DLDf6xX/nooP9bYO33RcMpFG113mmIY4GDfNrEZvGoyM8HFOmWOcNQBDFtqyTYc7nyCf6tN7DkrNMTebzGQet5YRhQh0DpOoWLZO7tL8n59cZKKYmGEJJhR')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('ALND720YJcrPOXSjdN1V'), None) == theme_key:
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
                    cb.set_arrow_color(combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._set_selected_keys(list(getattr(self, _afd('AKxH8HwkJcfOC3qZZss='), []) or []), save=False)
        except Exception:
            pass


def show_start_stop_module_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = StartStopModuleSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        dlg._apply_theme_now()
    except Exception:
        pass
    try:
        view._start_stop_module_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('LbpF9WozNND1Mn6Qc9dbI0NwziYa9g==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
