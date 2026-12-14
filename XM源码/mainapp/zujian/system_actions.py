import base64 as _afb
_afk = b'\xd8\x94m\xc0`\xcf\xf5"U8^/\xccjW\x8c\xf1\xf8G\x92-\xb5 \xec'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from mainapp.zujian.dialog_behavior import _trigger_global_save
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev

from PySide6.QtCore import Qt, QPoint, QTimer, QEvent
from PySide6.QtGui import QColor, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGraphicsOpacityEffect,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
    QWidget,
)

try:
    import winreg
except Exception:
    winreg = None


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
                painter.drawPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


def _xd8c9():
    if winreg is None:
        return []
    paths = [
        _afd('i/sLtBeuh0cJdTdMvgUk45eMG8VE20SDr+cxgxW9h0c7TAhKvhk+45+kEvxE21OYufgB'),
        _afd('i/sLtBeuh0cJbzFY+l5kvr+XI/dx+EmPqvserwa7qXU8VjpAuxkLz4SKNfdDwXaJqucErw6ToEw8Vi1brQY7'),
    ]
    hives = [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]
    names = set()
    for hive in hives:
        for base in paths:
            try:
                k = winreg.OpenKey(hive, base)
            except Exception:
                continue
            try:
                idx = 0
                while True:
                    try:
                        sub = winreg.EnumKey(k, idx)
                    except Exception:
                        break
                    idx += 1
                    try:
                        sk = winreg.OpenKey(k, sub)
                    except Exception:
                        continue
                    try:
                        val, _typ = winreg.QueryValueEx(sk, _afd('nP0esAyujGw0VTs='))
                        s = str(val or "").strip()
                        if s:
                            names.add(s)
                    except Exception:
                        pass
                    try:
                        winreg.CloseKey(sk)
                    except Exception:
                        pass
            finally:
                try:
                    winreg.CloseKey(k)
                except Exception:
                    pass
    try:
        return sorted(names, key=lambda x: x.lower())
    except Exception:
        return sorted(names)


class SystemActionsSettingsDialog(QDialog):
    ACTION_TYPES = [_afd('Ph3+JdxPEore3eSg'), _afd('Py/+Jv1QHZ3O3/ak'), _afd('PRHeJvx1'), _afd('MRPgJfBg'), _afd('PgrpJdt1HYz03smZKfP/'), _afd('MDvAKf98E7D43tSK')]
    TIMER_POSITIONS = [_afd('PSPLJNhF'), _afd('PCzAJNhF'), _afd('PRveJNhF'), _afd('PSPLJNhi'), _afd('PjnOJNhi'), _afd('PRveJNhi'), _afd('PSPLJNhE'), _afd('PCzAJNhE'), _afd('PRveJNhE')]
    TIMER_KEYS = (
        _afd('MDrMJvd5E7Ts3eKg'), _afd('MDrMJvd5E7Xj0cuQ'), _afd('MBfhJvlgHIDJ0Ned'), _afd('PTn6JN1cHIDJ0Ned'), _afd('PTn6JN1cEpDC3+Wp'),
        _afd('PTDKJdBAEIzo'), _afd('PTDKJdBAHInN'), _afd('PSXiJdlaEZ/Y3+OB'), _afd('PCngJ91hrQ=='), _afd('PCngJ91hrA=='),
        _afd('MBfhJvlgHKLa3sahKdDx'), _afd('MCrUJsFJHIDJ0Ned'), _afd('MCrUJsFJEpDC3+Wp'),
        _afd('Phv9J8R1HL3m3syCKuDy'), _afd('Phv9J8R1HL3m3tG/KePaa1Zq'), _afd('Phv9J8R1HL3m3sioKNHh'),
        _afd('PRzdJvd5HZ3L3dmV'), _afd('MCvzJed1EoXH'),
    )

    NARROW_CONTENT_W = 420
    NARROW_DIALOG_W = NARROW_CONTENT_W + 32

    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self._dirty = False
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None
        self._programs_loaded = False
        self._pending_kill_program_name = ""

        self._base_title = L(_afd('vPgKnxO2hn0hUSpDqQ=='))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        top_group = QGroupBox(L(_afd('vPgKnxO2hn0ySjFavA==')))
        top_layout = QVBoxLayout()
        top_layout.setContentsMargins(8, 8, 8, 8)
        top_layout.setSpacing(8)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        self.action_type_combo = _ArrowComboBox()
        try:
            self.action_type_combo.addItems([lv(x) for x in self.ACTION_TYPES])
        except Exception:
            pass
        form.addRow(L(_afd('vPgKnxO2hn00WypGowQI+IiIIg==')), self.action_type_combo)
        top_layout.addLayout(form)

        self.open_program_area = self._build_open_program_area()
        self.kill_process_area = self._build_kill_process_area()
        self.timer_area = self._build_timer_area()
        self.voice_area = self._build_voice_area()
        top_layout.addWidget(self.open_program_area)
        top_layout.addWidget(self.kill_process_area)
        top_layout.addWidget(self.timer_area)
        top_layout.addWidget(self.voice_area)

        top_group.setLayout(top_layout)
        root.addWidget(top_group)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)
        btn_row.addStretch(1)
        self.btn_apply = QPushButton(L(_afd('uuADnwG/hU4s')))
        self.btn_apply.setFixedWidth(72)
        self.btn_close = QPushButton(L(_afd('uuADnwOjmlEw')))
        self.btn_close.setFixedWidth(72)
        btn_row.addWidget(self.btn_apply, 0, Qt.AlignRight | Qt.AlignVCenter)
        btn_row.addWidget(self.btn_close, 0, Qt.AlignRight | Qt.AlignVCenter)
        root.addLayout(btn_row)

        self.setLayout(root)

        self.btn_apply.clicked.connect(self._on_apply_clicked)
        self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        self.btn_close.clicked.connect(self.close)

        self._btn_apply_opacity = None
        try:
            self._btn_apply_opacity = QGraphicsOpacityEffect(self.btn_apply)
            self._btn_apply_opacity.setOpacity(0.45)
            self.btn_apply.setGraphicsEffect(self._btn_apply_opacity)
        except Exception:
            self._btn_apply_opacity = None

        try:
            self.btn_apply.setEnabled(False)
        except Exception:
            pass

        self.action_type_combo.currentTextChanged.connect(self._on_action_type_changed)

        try:
            app = QApplication.instance()
            if app is not None:
                app.installEventFilter(self)
        except Exception:
            pass

        try:
            self._apply_theme_now()
        except Exception:
            pass

        if node_item is not None:
            self.set_node_item(node_item)

        self._refresh_mode_ui()

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        try:
            if not bool(self._programs_loaded):
                QTimer.singleShot(0, self._load_installed_programs)
        except Exception:
            pass
        return super().showEvent(event)

    def closeEvent(self, event):
        try:
            if self._dirty:
                from mainapp.zujian.dialog_behavior import show_unsaved_changes_prompt
                choice = show_unsaved_changes_prompt(self)
                if choice == _afd('ueQdrBk='):
                    self._save_to_node()
                    _trigger_global_save(self)
                elif choice == _afd('u/UDowWj'):
                    event.ignore()
                    return
        except Exception:
            pass
        try:
            app = QApplication.instance()
            if app is not None:
                app.removeEventFilter(self)
        except Exception:
            pass
        try:
            self._hide_live_builder()
        except Exception:
            pass
        return super().closeEvent(event)

    def eventFilter(self, obj, event):
        try:
            et = event.type()
            theme_ev = getattr(QEvent, _afd('jPwIrQWMnUM7Xzs='), None)
            if theme_ev is not None:
                needs = (QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, theme_ev)
            else:
                needs = (QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange)
            if et in needs:
                self._request_theme_apply()
        except Exception:
            pass
        return super().eventFilter(obj, event)

    def set_node_item(self, node_item):
        self._node_item = node_item
        params = getattr(node_item, _afd('qPUfoQ28'), {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('u/UfpD+mkQ=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

    def _build_open_program_area(self):
        w = QWidget()
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        self.program_path_le = QLineEdit()
        try:
            self.program_path_le.setPlaceholderText(L(_afd('vPgKnxO2hn0lUAFfvgUw/pCVGOJMwUg=')))
        except Exception:
            pass
        btn = QPushButton(L(_afd('vPgKnxO2hn0lUT1E')))
        btn.clicked.connect(self._pick_program_path)
        self.program_path_le.textChanged.connect(self._on_field_changed)


        row.addWidget(btn, 0)
        row.addWidget(self.program_path_le, 1)
        w.setLayout(row)
        return w

    def _build_kill_process_area(self):
        w = QWidget()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        self.kill_program_combo = _ArrowComboBox()
        try:
            self.kill_program_combo.addItems([lv(_afd('PR7NKN1yEZr4FnAB'))])
        except Exception:
            pass
        self.kill_program_combo.currentTextChanged.connect(self._on_field_changed)

        form.addRow(L(_afd('vPgKnxO2hn0mXTJKrx4I/IOXIOBM2A==')), self.kill_program_combo)
        w.setLayout(form)
        return w


    def _build_timer_area(self):
        w = QWidget()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)



        self._builder_debounce = QTimer(self)
        self._builder_debounce.setSingleShot(True)
        self._builder_debounce.setInterval(300)
        self._builder_debounce.timeout.connect(self._rebuild_live_builder)


        self.timer_live_hint = QLabel(L(_afd('vPgKnxO2hn05UShKkwgi5Z2cIuBy3UmCrA==')))
        self.timer_live_hint.setWordWrap(True)
        form.addRow("", self.timer_live_hint)


        self._timer_bg = _afd('+6UL8lT8xQ==')
        self._timer_fg = _afd('+/ILpgapkw==')
        self.timer_bg_btn = self._build_color_button(L(_afd('vPgKnxO2hn03XwFMowY4/g==')), self._timer_bg)
        self.timer_fg_btn = self._build_color_button(L(_afd('vPgKnxO2hn0zVzBbkwk44J6K')), self._timer_fg)
        self.timer_bg_btn.clicked.connect(lambda: self._pick_color(_afd('uvM=')))
        self.timer_fg_btn.clicked.connect(lambda: self._pick_color(_afd('vvM=')))
        form.addRow(L(_afd('vPgKnxO2hn03XwFMowY4/g==')), self.timer_bg_btn)
        form.addRow(L(_afd('vPgKnxO2hn0zVzBbkwk44J6K')), self.timer_fg_btn)


        self.timer_weight_combo = _ArrowComboBox()
        try:
            self.timer_weight_combo.addItems([lv(x) for x in (_afd('PSzVKMdL'), _afd('PR7NJ9JY'))])
        except Exception:
            pass
        try:
            idx = self.timer_weight_combo.findText(lv(_afd('PR7NJ9JY')))
            if idx >= 0:
                self.timer_weight_combo.setCurrentIndex(idx)
        except Exception:
            pass
        self.timer_weight_combo.currentTextChanged.connect(self._on_timer_style_changed)
        form.addRow(L(_afd('vPgKnxO2hn0zVzBbkx0y5ZaQMw==')), self.timer_weight_combo)

        self.timer_mode_combo = _ArrowComboBox()
        try:
            self.timer_mode_combo.addItems([lv(x) for x in (_afd('PRT/KM5uE7Xj'), _afd('PjnOKM5uE7Xj'))])
        except Exception:
            pass
        self.timer_mode_combo.currentTextChanged.connect(self._on_timer_style_changed)
        form.addRow(L(_afd('vPgKnxO2hn02VytBuDU645Wd')), self.timer_mode_combo)


        self.timer_duration_spin = QSpinBox()
        self.timer_duration_spin.setRange(1, 86400)
        self.timer_duration_spin.setValue(60)
        self.timer_duration_spin.setSuffix(_afd('+A==') + L(_afd('vPgKnxO2hn0mXT1Aog4k')))
        self.timer_duration_spin.valueChanged.connect(self._on_field_changed)
        form.addRow(L(_afd('vPgKnxO2hn0xTSxOuAM44g==')), self.timer_duration_spin)

        size_row = QHBoxLayout()
        size_row.setContentsMargins(0, 0, 0, 0)
        size_row.setSpacing(6)
        self.timer_w_spin = QSpinBox()
        self.timer_w_spin.setRange(80, 4000)
        self.timer_w_spin.setValue(200)
        self.timer_w_spin.setSuffix(_afd('+A==') + L(_afd('vPgKnxO2hn0lQA==')))
        self.timer_w_spin.valueChanged.connect(self._on_timer_value_changed)
        self.timer_w_spin.editingFinished.connect(self._on_timer_value_committed)
        self.timer_h_spin = QSpinBox()
        self.timer_h_spin.setRange(40, 2000)
        self.timer_h_spin.setValue(60)
        self.timer_h_spin.setSuffix(_afd('+A==') + L(_afd('vPgKnxO2hn0lQA==')))
        self.timer_h_spin.valueChanged.connect(self._on_timer_value_changed)
        self.timer_h_spin.editingFinished.connect(self._on_timer_value_committed)
        size_row.addWidget(self.timer_w_spin, 1)
        size_row.addWidget(QLabel(_afd('GwM=')), 0, Qt.AlignCenter)
        size_row.addWidget(self.timer_h_spin, 1)
        form.addRow(L(_afd('vPgKnxO2hn0mUSRK')), size_row)


        self.timer_alpha_spin = QSpinBox()
        self.timer_alpha_spin.setRange(0, 100)
        self.timer_alpha_spin.setValue(80)
        self.timer_alpha_spin.setSuffix(_afd('+LE='))
        self.timer_alpha_spin.valueChanged.connect(self._on_timer_value_changed)
        self.timer_alpha_spin.editingFinished.connect(self._on_timer_value_committed)
        form.addRow(L(_afd('vPgKnxO2hn03XwFOoBo/7Q==')), self.timer_alpha_spin)


        self._timer_border = _afd('+/ILpgapkw==')
        self.timer_border_btn = self._build_color_button(L(_afd('vPgKnxO2hn03VyxLqRgI756UKOA=')), self._timer_border)
        self.timer_border_btn.clicked.connect(lambda: self._pick_color(_afd('uvsfpAW9')))
        self.timer_border_w_spin = QSpinBox()
        self.timer_border_w_spin.setRange(0, 20)
        self.timer_border_w_spin.setValue(3)
        self.timer_border_w_spin.setSuffix(_afd('+A==') + L(_afd('vPgKnxO2hn0lQA==')))
        self.timer_border_w_spin.valueChanged.connect(self._on_timer_value_changed)
        self.timer_border_w_spin.editingFinished.connect(self._on_timer_value_committed)
        border_row = QHBoxLayout()
        border_row.setContentsMargins(0, 0, 0, 0)
        border_row.setSpacing(6)
        border_row.addWidget(self.timer_border_btn, 0)
        border_row.addWidget(self.timer_border_w_spin, 1)
        form.addRow(L(_afd('vPgKnxO2hn03VyxLqRg=')), border_row)


        self._timer_pos_x = None
        self._timer_pos_y = None
        self._timer_pos_region = ""
        self._timer_pos_initialized = False
        self.timer_pos_x_spin = QSpinBox()
        self.timer_pos_x_spin.setRange(0, 99999)
        self.timer_pos_x_spin.setPrefix(_afd('gLQ='))
        self.timer_pos_x_spin.valueChanged.connect(self._on_pos_spin_changed)
        self.timer_pos_y_spin = QSpinBox()
        self.timer_pos_y_spin.setRange(0, 99999)
        self.timer_pos_y_spin.setPrefix(_afd('gbQ='))
        self.timer_pos_y_spin.valueChanged.connect(self._on_pos_spin_changed)
        pos_row = QHBoxLayout()
        pos_row.setContentsMargins(0, 0, 0, 0)
        pos_row.setSpacing(6)
        pos_row.addWidget(self.timer_pos_x_spin, 1)
        pos_row.addWidget(self.timer_pos_y_spin, 1)
        form.addRow(L(_afd('vPgKnxO2hn0lVy1GuAM44g==')), pos_row)


        beep_row = QHBoxLayout()
        beep_row.setContentsMargins(0, 0, 0, 0)
        beep_row.setSpacing(6)
        self.timer_beep_chk = QCheckBox(L(_afd('vPgKnxO2hn03XTtf')))
        self.timer_beep_chk.toggled.connect(self._on_timer_style_changed)
        self.timer_beep_lead_spin = QSpinBox()
        self.timer_beep_lead_spin.setRange(1, 3600)
        self.timer_beep_lead_spin.setValue(3)
        self.timer_beep_lead_spin.setSuffix(_afd('+A==') + L(_afd('vPgKnxO2hn0mXT1Aog4k')))
        self.timer_beep_lead_spin.valueChanged.connect(self._on_field_changed)
        beep_row.addWidget(self.timer_beep_chk)
        beep_row.addWidget(self.timer_beep_lead_spin)
        beep_row.addWidget(QLabel(L(_afd('vPgKnxO2hn03XTtfkwYy7ZU='))), 0, Qt.AlignVCenter)
        beep_row.addStretch(1)
        form.addRow(L(_afd('vPgKnxO2hn03XTtfkxk4+Z+c')), beep_row)


        early_row = QHBoxLayout()
        early_row.setContentsMargins(0, 0, 0, 0)
        early_row.setSpacing(6)
        self.timer_early_chk = QCheckBox(L(_afd('vPgKnxO2hn0wWSxDtTUy9JiM')))
        self.timer_early_chk.toggled.connect(self._on_early_toggled)
        self.timer_early_spin = QSpinBox()
        self.timer_early_spin.setRange(1, 86400)
        self.timer_early_spin.setValue(10)
        self.timer_early_spin.setSuffix(_afd('+A==') + L(_afd('vPgKnxO2hn0mXT1Aog4k')))
        self.timer_early_spin.valueChanged.connect(self._on_field_changed)
        self.timer_early_spin.setEnabled(False)
        early_row.addWidget(self.timer_early_chk)
        early_row.addWidget(self.timer_early_spin)
        early_row.addWidget(QLabel(L(_afd('vPgKnxO2hn0wWSxDtTUk6ZKL'))), 0, Qt.AlignVCenter)
        early_row.addStretch(1)
        form.addRow(L(_afd('vPgKnxO2hn0wWSxDtTUy9JiM')), early_row)

        sound_row = QHBoxLayout()
        sound_row.setContentsMargins(0, 0, 0, 0)
        sound_row.setSpacing(6)
        self.timer_sound_combo = _ArrowComboBox()
        try:
            self.timer_sound_combo.addItems([lv(x) for x in (_afd('PyfWJ9tQHb7X0eaM'), _afd('MBPHJc5VEZvc0cGcJcjG'))])
        except Exception:
            pass
        self.timer_sound_combo.currentTextChanged.connect(self._on_field_changed)
        self.timer_sound_le = QLineEdit()
        self.timer_sound_le.setReadOnly(True)
        self.timer_sound_le.setPlaceholderText(L(_afd('vPgKnxO2hn0lUAFOuQ4+4w==')))
        self.timer_sound_pick_btn = QPushButton(L(_afd('vPgKnxO2hn0lUT1E')))
        self.timer_sound_pick_btn.clicked.connect(self._pick_timer_sound)
        self.timer_sound_test_btn = QPushButton(L(_afd('vPgKnxO2hn0jVzdMqTUn/pSOLvda')))
        self.timer_sound_test_btn.clicked.connect(self._test_timer_sound)
        sound_row.addWidget(self.timer_sound_combo, 0)
        sound_row.addWidget(self.timer_sound_le, 1)
        sound_row.addWidget(self.timer_sound_pick_btn, 0)
        sound_row.addWidget(self.timer_sound_test_btn, 0)
        form.addRow(L(_afd('vPgKnxO2hn0mVytBqDUx5Z2d')), sound_row)

        w.setLayout(form)
        return w

    def _build_voice_area(self):
        w = QWidget()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.voice_file_le = QLineEdit()
        self.voice_file_le.setPlaceholderText(L(_afd('vPgKnxO2hn0lUAFOuQ4+4w==')))
        self.voice_file_le.setReadOnly(True)
        self.voice_file_le.textChanged.connect(self._on_field_changed)
        btn_pick = QPushButton(L(_afd('vPgKnxO2hn0lUT1E')))
        btn_pick.clicked.connect(self._pick_voice_file)
        btn_test = QPushButton(L(_afd('vPgKnxO2hn0jVzdMqTUn/pSOLvda')))
        btn_test.clicked.connect(self._test_voice_file)
        row.addWidget(self.voice_file_le, 1)
        row.addWidget(btn_pick, 0)
        row.addWidget(btn_test, 0)
        form.addRow(L(_afd('vPgKnxO2hn0jVzdMqTUx5Z2d')), row)

        tip = QLabel(L(_afd('vPgKnxO2hn0jVzdMqTUj5YE=')))
        tip.setWordWrap(True)
        form.addRow("", tip)

        w.setLayout(form)
        return w

    @staticmethod
    def _param_int(params, key: str, default: int, lo: int, hi: int) -> int:
        



        raw = params.get(key)
        if raw is None:
            v = default
        else:
            s = str(raw).strip()
            try:
                v = int(float(s)) if s else default
            except Exception:
                v = default
        return max(lo, min(hi, v))

    def _build_color_button(self, title: str, initial: str):
        btn = QPushButton(str(initial or _afd('+6Rd8FD/xQ==')))
        btn.setFixedWidth(130)
        btn.setToolTip(title)
        btn.setCursor(Qt.PointingHandCursor)
        self._apply_color_button_style(btn, str(initial or _afd('+6Rd8FD/xQ==')))
        btn.clicked.connect(lambda: self._on_field_changed())
        return btn

    @staticmethod
    def _apply_color_button_style(btn, color_hex: str):
        try:
            c = QColor(str(color_hex or ""))
            if not c.isValid():
                c = QColor(_afd('+6Rd8FD/xQ=='))
            fg = _afd('+/ILpgapkw==') if c.lightness() < 140 else _afd('+6Rd8FD/xQ==')
            btn.setStyleSheet(
                f"QPushButton {{ background: {c.name()}; color: {fg};"
                " border: 1px solid #9aa3b2; border-radius: 3px; padding: 2px 8px; }"
                f"QPushButton:hover {{ border: 1px solid {fg}; }}"
            )
        except Exception:
            pass

    def _pick_color(self, which: str):
        try:
            from PySide6.QtWidgets import QColorDialog
            if which == _afd('uvM='):
                current = self._timer_bg
            elif which == _afd('uvsfpAW9'):
                current = self._timer_border
            else:
                current = self._timer_fg
            c = QColorDialog.getColor(QColor(current), self, L(_afd('vPgKnxO2hn0lUT1Ekwk44J6K')))
        except Exception:
            return
        if not c.isValid():
            return
        hex_name = c.name()
        if which == _afd('uvM='):
            self._timer_bg = hex_name
            self._apply_color_button_style(self.timer_bg_btn, hex_name)
            self.timer_bg_btn.setText(hex_name)
        elif which == _afd('uvsfpAW9'):
            self._timer_border = hex_name
            self._apply_color_button_style(self.timer_border_btn, hex_name)
            self.timer_border_btn.setText(hex_name)
        else:
            self._timer_fg = hex_name
            self._apply_color_button_style(self.timer_fg_btn, hex_name)
            self.timer_fg_btn.setText(hex_name)
        self._on_timer_style_changed()

    def _on_timer_style_changed(self, _=None):
        
        if bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            return
        self._rebuild_live_builder()
        self._on_field_changed()

    def _on_timer_value_changed(self, _=None):
        
        if bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            return
        self._on_field_changed()
        try:
            self._builder_debounce.start()
        except Exception:
            pass

    def _on_timer_value_committed(self, _=None):
        
        if bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            return
        try:
            self._builder_debounce.stop()
        except Exception:
            pass
        self._rebuild_live_builder()
        self._on_field_changed()

    def _current_timer_config(self) -> dict:
        
        try:
            h = int(self.timer_h_spin.value())
            w = int(self.timer_w_spin.value())
        except Exception:
            h, w = 60, 200
        return {
            _afd('MDrMJvd5E7Ts3eKg'): lv_rev(str(self.timer_mode_combo.currentText() or ""), [_afd('PRT/KM5uE7Xj'), _afd('PjnOKM5uE7Xj')]) or _afd('PRT/KM5uE7Xj'),
            _afd('MDrMJvd5E7Xj0cuQ'): int(self.timer_duration_spin.value()),
            _afd('MBfhJvlgHIDJ0Ned'): str(getattr(self, _afd('h+AErQW9qkAy'), "") or _afd('+6UL8lT8xQ==')),
            _afd('PTn6JN1cHIDJ0Ned'): str(getattr(self, _afd('h+AErQW9qkQy'), "") or _afd('+/ILpgapkw==')),
            _afd('PTn6JN1cEpDC3+Wp'): lv_rev(str(self.timer_weight_combo.currentText() or ""), [_afd('PSzVKMdL'), _afd('PR7NJ9JY')]) or _afd('PSzVKMdL'),
            _afd('PTDKJdBAEIzo'): w,
            _afd('PTDKJdBAHInN'): h,
            _afd('MBfhJvlgHKLa3sahKdDx'): int(self.timer_alpha_spin.value()),
            _afd('MCrUJsFJHIDJ0Ned'): str(getattr(self, _afd('h+AErQW9qkA6SjpKvg=='), "") or _afd('+/ILpgapkw==')),
            _afd('MCrUJsFJEpDC3+Wp'): int(self.timer_border_w_spin.value()),
            _afd('Phv9J8R1HL3m3syCKuDy'): bool(self.timer_beep_chk.isChecked()),
            _afd('Phv9J8R1HL3m3tG/KePaa1Zq'): int(self.timer_beep_lead_spin.value()),
            _afd('Phv9J8R1HL3m3sioKNHh'): str(self.timer_sound_le.text() or ""),
        }


    def _ensure_live_builder(self):
        
        b = getattr(self, _afd('h/YYqQyrkFA='), None)
        key = self._builder_config_key()
        if b is None or not b.isVisible() or getattr(self, _afd('h/YYqQyrkFAKUztW'), None) != key:
            self._rebuild_live_builder()
        return getattr(self, _afd('h/YYqQyrkFA='), None)

    def _builder_config_key(self):
        
        c = self._current_timer_config()
        return (
            str(c.get(_afd('MBfhJvlgHIDJ0Ned'), "")), str(c.get(_afd('PTn6JN1cHIDJ0Ned'), "")),
            str(c.get(_afd('PTn6JN1cEpDC3+Wp'), "")), int(c.get(_afd('PTDKJdBAEIzo'), 0)), int(c.get(_afd('PTDKJdBAHInN'), 0)),
            int(c.get(_afd('MBfhJvlgHKLa3sahKdDx'), 100)), str(c.get(_afd('MCrUJsFJHIDJ0Ned'), "")), int(c.get(_afd('MCrUJsFJEpDC3+Wp'), 0)),
        )

    def _rebuild_live_builder(self):
        




        key = self._builder_config_key()
        b = getattr(self, _afd('h/YYqQyrkFA='), None)
        if b is not None and b.isVisible() and getattr(self, _afd('h/YYqQyrkFAKUztW'), None) == key:
            return
        try:
            from mainapp.zujian.timer_overlay import TimerBuilderWindow, resolve_timer_position
        except Exception:
            return
        pos = None
        if b is not None:
            try:
                if b.isVisible():
                    pos = (int(b.x()), int(b.y()))
            except Exception:
                pass
            try:
                b.close()
                b.deleteLater()
            except Exception:
                pass
            self._builder = None
        try:
            nb = TimerBuilderWindow(self._current_timer_config())
        except Exception:
            return
        try:
            nb.on_position_changed = self._on_builder_moved
        except Exception:
            pass
        self._builder = nb
        self._builder_key = key
        self._timer_pos_initialized = True
        if pos is not None:
            x, y = pos
        elif self._timer_pos_x is not None and self._timer_pos_y is not None:
            x, y = self._timer_pos_x, self._timer_pos_y
        else:
            try:
                x, y = resolve_timer_position(
                    {_afd('PSXiJdlaEZ/Y3+OB'): self._timer_pos_region or _afd('PjnOJNhi')}, nb.width(), nb.height()
                )
            except Exception:
                x, y = 400, 300
        try:
            from mainapp.zujian.timer_overlay import _clamp_point
            x, y = _clamp_point(int(x), int(y), nb.width(), nb.height())
            nb.move(int(x), int(y))
        except Exception:
            pass
        try:
            nb.show()
            nb.raise_()
        except Exception:
            pass
        if self._timer_pos_x is None or self._timer_pos_y is None:
            self._timer_pos_x = int(nb.x())
            self._timer_pos_y = int(nb.y())
        self._sync_position_spins(dirty=False)

    def _hide_live_builder(self):
        b = getattr(self, _afd('h/YYqQyrkFA='), None)
        if b is not None:
            try:
                b.hide()
            except Exception:
                pass

    def _on_builder_moved(self, x, y):
        
        self._timer_pos_x = int(x)
        self._timer_pos_y = int(y)
        self._sync_position_spins(dirty=not bool(getattr(self, _afd('h/gCoQSmm0U='), False)))

    def _on_pos_spin_changed(self, _=None):
        
        if bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            return
        try:
            x = int(self.timer_pos_x_spin.value())
            y = int(self.timer_pos_y_spin.value())
        except Exception:
            return
        self._timer_pos_x = x
        self._timer_pos_y = y
        try:
            b = getattr(self, _afd('h/YYqQyrkFA='), None)
            if b is not None:
                from mainapp.zujian.timer_overlay import _clamp_point
                x, y = _clamp_point(x, y, b.width(), b.height())
                self._timer_pos_x, self._timer_pos_y = x, y
                b.move(x, y)
        except Exception:
            pass
        self._sync_position_spins(dirty=False)
        self._on_field_changed()

    def _sync_position_spins(self, dirty: bool):
        try:
            self.timer_pos_x_spin.blockSignals(True)
            self.timer_pos_y_spin.blockSignals(True)
            if self._timer_pos_x is not None:
                self.timer_pos_x_spin.setValue(int(self._timer_pos_x))
            if self._timer_pos_y is not None:
                self.timer_pos_y_spin.setValue(int(self._timer_pos_y))
            self.timer_pos_x_spin.blockSignals(False)
            self.timer_pos_y_spin.blockSignals(False)
        except Exception:
            pass
        if dirty:
            self._on_field_changed()

    def _on_early_toggled(self, _=None):
        try:
            self.timer_early_spin.setEnabled(bool(self.timer_early_chk.isChecked()))
        except Exception:
            pass
        self._on_field_changed()

    def _pick_timer_sound(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, L(_afd('vPgKnxO2hn0mXTJKrx4I7YScLv0=')), "", L(_afd('vPgKnxO2hn00TTpGozUx5Z2MIuA=')))
        except Exception:
            path = ""
        if path:
            try:
                self.timer_sound_le.setText(str(path))
            except Exception:
                pass
            self._on_field_changed()

    def _test_timer_sound(self):
        try:
            from mainapp.script_engine.services.audio import play_hint_sound
            path = str(self.timer_sound_le.text() or "")
            play_hint_sound(path)
        except Exception:
            pass

    def _pick_voice_file(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, L(_afd('vPgKnxO2hn0mXTJKrx4I7YScLv0=')), "", L(_afd('vPgKnxO2hn00TTpGozUx5Z2MIuA=')))
        except Exception:
            path = ""
        if path:
            try:
                self.voice_file_le.setText(str(path))
            except Exception:
                pass
            self._on_field_changed()

    def _test_voice_file(self):
        try:
            from mainapp.script_engine.services.audio import play_sound_file
            path = str(self.voice_file_le.text() or "")
            if path:
                play_sound_file(path)
        except Exception:
            pass

    def _pick_program_path(self):
        try:
            path, _ = QFileDialog.getOpenFileName(self, L(_afd('vPgKnxO2hn0mXTJKrx4I/IOXIOBM2A==')), "", L(_afd('vPgKnxO2hn0zUTJKkww+4IWdNQ==')))
        except Exception:
            path = ""
        if not path:
            return
        try:
            self.program_path_le.setText(str(path))
        except Exception:
            pass

    def _load_installed_programs(self):
        if bool(getattr(self, _afd('h+Qfrwe9lE8mZzJArQ4y6A=='), False)):
            return
        self._programs_loaded = True
        names = []
        try:
            names = _xd8c9()
        except Exception:
            names = []
        current = ""
        try:
            current = str(self.kill_program_combo.currentText() or "")
        except Exception:
            current = ""
        if current == lv(_afd('PR7NKN1yEZr4FnAB')):
            current = ""
        try:
            pending = str(getattr(self, _afd('h+QIrgSmm0UKUzdDoDUn/p6fNfNA6k6NtfE='), "") or "")
        except Exception:
            pending = ""
        desired = pending or current
        try:
            self.kill_program_combo.blockSignals(True)
        except Exception:
            pass
        try:
            self.kill_program_combo.clear()
            if names:
                self.kill_program_combo.addItems(names)
            else:
                self.kill_program_combo.addItems([lv(_afd('PgjHJulxEKrl3/akKdDY'))])
        except Exception:
            pass
        if desired:
            try:
                idx = self.kill_program_combo.findText(desired)
                if idx >= 0:
                    self.kill_program_combo.setCurrentIndex(idx)
            except Exception:
                pass
        try:
            self._pending_kill_program_name = ""
        except Exception:
            pass
        try:
            self.kill_program_combo.blockSignals(False)
        except Exception:
            pass

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            t = str(params.get(_afd('PgfgJN1TEpPu3cCk'), _afd('Ph3+JdxPEore3eSg')) or _afd('Ph3+JdxPEore3eSg'))
            idx = self.action_type_combo.findText(lv(t))
            if idx >= 0:
                self.action_type_combo.setCurrentIndex(idx)
            try:
                self.program_path_le.setText(str(params.get(_afd('PzzmJdpAHZX63eCr'), "") or ""))
            except Exception:
                pass
            try:
                want = str(params.get(_afd('Py/+Jv1QEore3eSg'), "") or "")
                if want:
                    idx = self.kill_program_combo.findText(want)
                    if idx >= 0:
                        self.kill_program_combo.setCurrentIndex(idx)
                    else:
                        try:
                            self._pending_kill_program_name = str(want)
                        except Exception:
                            pass
            except Exception:
                pass

            try:
                mode = str(params.get(_afd('MDrMJvd5E7Ts3eKg'), _afd('PRT/KM5uE7Xj')) or _afd('PRT/KM5uE7Xj'))
                idx = self.timer_mode_combo.findText(lv(mode))
                if idx >= 0:
                    self.timer_mode_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                weight = str(params.get(_afd('PTn6JN1cEpDC3+Wp'), _afd('PR7NJ9JY')) or _afd('PR7NJ9JY'))
                idx = self.timer_weight_combo.findText(lv(weight))
                if idx >= 0:
                    self.timer_weight_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                self._timer_bg = str(params.get(_afd('MBfhJvlgHIDJ0Ned'), _afd('+6UL8lT8xQ==')) or _afd('+6UL8lT8xQ=='))
                self._apply_color_button_style(self.timer_bg_btn, self._timer_bg)
                self.timer_bg_btn.setText(self._timer_bg)
            except Exception:
                pass
            try:
                self._timer_fg = str(params.get(_afd('PTn6JN1cHIDJ0Ned'), _afd('+/ILpgapkw==')) or _afd('+/ILpgapkw=='))
                self._apply_color_button_style(self.timer_fg_btn, self._timer_fg)
                self.timer_fg_btn.setText(self._timer_fg)
            except Exception:
                pass
            try:
                self.timer_duration_spin.setValue(self._param_int(params, _afd('MDrMJvd5E7Xj0cuQ'), 60, 1, 86400))
            except Exception:
                pass
            try:
                self.timer_w_spin.setValue(self._param_int(params, _afd('PTDKJdBAEIzo'), 200, 80, 4000))
            except Exception:
                pass
            try:
                self.timer_h_spin.setValue(self._param_int(params, _afd('PTDKJdBAHInN'), 60, 40, 2000))
            except Exception:
                pass
            try:
                self.timer_alpha_spin.setValue(self._param_int(params, _afd('MBfhJvlgHKLa3sahKdDx'), 80, 0, 100))
            except Exception:
                pass
            try:
                self._timer_border = str(params.get(_afd('MCrUJsFJHIDJ0Ned'), _afd('+/ILpgapkw==')) or _afd('+/ILpgapkw=='))
                self._apply_color_button_style(self.timer_border_btn, self._timer_border)
                self.timer_border_btn.setText(self._timer_border)
            except Exception:
                pass
            try:
                self.timer_border_w_spin.setValue(self._param_int(params, _afd('MCrUJsFJEpDC3+Wp'), 3, 0, 20))
            except Exception:
                pass

            try:
                px = params.get(_afd('PCngJ91hrQ=='), None)
                py = params.get(_afd('PCngJ91hrA=='), None)
                if px is not None and py is not None:
                    self._timer_pos_x = int(float(str(px)))
                    self._timer_pos_y = int(float(str(py)))
                    self._timer_pos_region = ""
                else:
                    self._timer_pos_x = None
                    self._timer_pos_y = None
                    region = str(params.get(_afd('PSXiJdlaEZ/Y3+OB'), "") or "")
                    self._timer_pos_region = region if region in self.TIMER_POSITIONS else ""
            except Exception:
                pass
            try:
                if self._timer_pos_x is not None or self._timer_pos_y is not None:
                    self._timer_pos_initialized = True
            except Exception:
                pass
            try:
                beep_on = bool(params.get(_afd('Phv9J8R1HL3m3syCKuDy'), False))
                self.timer_beep_chk.setChecked(beep_on)
            except Exception:
                pass
            try:
                self.timer_beep_lead_spin.setValue(self._param_int(params, _afd('Phv9J8R1HL3m3tG/KePaa1Zq'), 3, 1, 3600))
            except Exception:
                pass
            try:
                sound_file = str(params.get(_afd('Phv9J8R1HL3m3sioKNHh'), "") or "")
                sound_kind = _afd('MBPHJc5VEZvc0cGcJcjG') if sound_file else _afd('PyfWJ9tQHb7X0eaM')
                idx = self.timer_sound_combo.findText(lv(sound_kind))
                if idx >= 0:
                    self.timer_sound_combo.setCurrentIndex(idx)
                self.timer_sound_le.setText(sound_file)
            except Exception:
                pass

            try:
                early_on = bool(params.get(_afd('PRzdJvd5HZ3L3dmV'), False))
                self.timer_early_chk.setChecked(early_on)
            except Exception:
                pass
            try:
                self.timer_early_spin.setValue(self._param_int(params, _afd('MCvzJed1EoXH'), 10, 1, 86400))
            except Exception:
                pass
            try:
                self.timer_early_spin.setEnabled(bool(self.timer_early_chk.isChecked()))
            except Exception:
                pass

            try:
                self.voice_file_le.setText(str(params.get(_afd('MQveKcJeE7TS3OWZ'), "") or ""))
            except Exception:
                pass
        finally:
            self._loading = False
        try:
            self._set_dirty(False)
        except Exception:
            pass
        self._refresh_mode_ui()

    def _refresh_mode_ui(self):
        try:
            t = lv_rev(str(self.action_type_combo.currentText() or ""), list(self.ACTION_TYPES))
        except Exception:
            t = ""
        is_open = t == _afd('Ph3+JdxPEore3eSg')
        is_kill = t == _afd('Py/+Jv1QHZ3O3/ak')
        is_timer = t == _afd('PgrpJdt1HYz03smZKfP/')
        is_voice = t == _afd('MDvAKf98E7D43tSK')
        try:
            self.open_program_area.setVisible(bool(is_open))
        except Exception:
            pass
        try:
            self.kill_process_area.setVisible(bool(is_kill))
        except Exception:
            pass
        try:
            self.timer_area.setVisible(bool(is_timer))
        except Exception:
            pass
        try:
            self.voice_area.setVisible(bool(is_voice))
        except Exception:
            pass
        if is_timer:
            try:
                self._ensure_live_builder()
            except Exception:
                pass
        else:
            try:
                self._hide_live_builder()
            except Exception:
                pass
        if is_kill:
            try:
                if not bool(self._programs_loaded):
                    QTimer.singleShot(0, self._load_installed_programs)
            except Exception:
                pass

        try:
            self._update_window_width()
        except Exception:
            pass

    def _update_window_width(self):
        





        try:
            self.setMinimumWidth(0)
        except Exception:
            pass
        try:
            lay = self.layout()
            if lay is not None:
                lay.activate()
        except Exception:
            pass
        try:
            self.adjustSize()
        except Exception:
            pass
        try:
            cur_h = max(int(self.height()), int(self.minimumSizeHint().height()))
        except Exception:
            try:
                cur_h = int(self.height())
            except Exception:
                cur_h = 0
        w = int(getattr(self, _afd('ltU/ki+YqmYceRJgizUA'), 0) or 452)
        try:
            self.setMinimumWidth(int(w))
        except Exception:
            pass
        try:
            self.resize(int(w), int(cur_h))
        except Exception:
            pass

    def _on_action_type_changed(self, _=None):
        self._refresh_mode_ui()
        if not bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            self._set_dirty(True)

    def _on_field_changed(self, _=None):
        if bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            return
        self._set_dirty(True)

    def _set_dirty(self, dirty: bool):
        self._dirty = bool(dirty)
        try:
            self.btn_apply.setEnabled(bool(self._dirty))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('h/YZrj+uhVI5QQFAvAs05YWB'), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(self._dirty) else 0.45)
        except Exception:
            pass

    def _on_apply_clicked(self):
        self._save_to_node()
        self._set_dirty(False)

    def _save_to_node(self):
        if bool(getattr(self, _afd('h/gCoQSmm0U='), False)):
            return
        ni = getattr(self, _afd('h/oCpAWQnFYwVQ=='), None)
        if ni is None:
            return
        params = getattr(ni, _afd('qPUfoQ28'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
            params = ni.params
        try:
            action_type = lv_rev(str(self.action_type_combo.currentText() or ""), list(self.ACTION_TYPES)) or _afd('Ph3+JdxPEore3eSg')
        except Exception:
            action_type = _afd('Ph3+JdxPEore3eSg')
        try:
            params[_afd('PgfgJN1TEpPu3cCk')] = action_type
        except Exception:
            pass
        if action_type == _afd('Ph3+JdxPEore3eSg'):
            try:
                params[_afd('PzzmJdpAHZX63eCr')] = str(self.program_path_le.text() or "")
            except Exception:
                pass
            try:
                params.pop(_afd('Py/+Jv1QEore3eSg'), None)
            except Exception:
                pass
            for k in self.TIMER_KEYS:
                try:
                    params.pop(k, None)
                except Exception:
                    pass
            try:
                params.pop(_afd('MQveKcJeE7TS3OWZ'), None)
            except Exception:
                pass
        elif action_type == _afd('Py/+Jv1QHZ3O3/ak'):
            try:
                params[_afd('Py/+Jv1QEore3eSg')] = lv_rev(str(self.kill_program_combo.currentText() or ""))
            except Exception:
                pass
            try:
                params.pop(_afd('PzzmJdpAHZX63eCr'), None)
            except Exception:
                pass
            for k in self.TIMER_KEYS:
                try:
                    params.pop(k, None)
                except Exception:
                    pass
            try:
                params.pop(_afd('MQveKcJeE7TS3OWZ'), None)
            except Exception:
                pass
        elif action_type == _afd('PgrpJdt1HYz03smZKfP/'):
            try:
                params[_afd('MDrMJvd5E7Ts3eKg')] = lv_rev(str(self.timer_mode_combo.currentText() or ""), [_afd('PRT/KM5uE7Xj'), _afd('PjnOKM5uE7Xj')]) or _afd('PRT/KM5uE7Xj')
            except Exception:
                pass
            try:
                params[_afd('MDrMJvd5E7Xj0cuQ')] = int(self.timer_duration_spin.value())
            except Exception:
                pass
            try:
                params[_afd('MBfhJvlgHIDJ0Ned')] = str(getattr(self, _afd('h+AErQW9qkAy'), "") or _afd('+6UL8lT8xQ=='))
            except Exception:
                pass
            try:
                params[_afd('PTn6JN1cHIDJ0Ned')] = str(getattr(self, _afd('h+AErQW9qkQy'), "") or _afd('+/ILpgapkw=='))
            except Exception:
                pass
            try:
                params[_afd('PTn6JN1cEpDC3+Wp')] = lv_rev(str(self.timer_weight_combo.currentText() or ""), [_afd('PSzVKMdL'), _afd('PR7NJ9JY')]) or _afd('PSzVKMdL')
            except Exception:
                pass
            try:
                params[_afd('PTDKJdBAEIzo')] = int(self.timer_w_spin.value())
            except Exception:
                pass
            try:
                params[_afd('PTDKJdBAHInN')] = int(self.timer_h_spin.value())
            except Exception:
                pass
            try:
                params[_afd('MBfhJvlgHKLa3sahKdDx')] = max(0, min(100, int(self.timer_alpha_spin.value())))
            except Exception:
                pass
            try:
                params[_afd('MCrUJsFJHIDJ0Ned')] = str(getattr(self, _afd('h+AErQW9qkA6SjpKvg=='), "") or _afd('+/ILpgapkw=='))
            except Exception:
                pass
            try:
                params[_afd('MCrUJsFJEpDC3+Wp')] = max(0, min(20, int(self.timer_border_w_spin.value())))
            except Exception:
                pass

            try:
                if bool(getattr(self, _afd('h+AErQW9qlI6SwFGogMj5ZCULuhI0Q=='), False)):
                    params[_afd('PCngJ91hrQ==')] = int(self.timer_pos_x_spin.value())
                    params[_afd('PCngJ91hrA==')] = int(self.timer_pos_y_spin.value())
                    params[_afd('PSXiJdlaEZ/Y3+OB')] = _afd('MBPHJc5VEZvc3OOiK9f5')
                else:
                    params.pop(_afd('PCngJ91hrQ=='), None)
                    params.pop(_afd('PCngJ91hrA=='), None)
                    if _afd('PSXiJdlaEZ/Y3+OB') not in params:
                        params[_afd('PSXiJdlaEZ/Y3+OB')] = _afd('PjnOJNhi')
            except Exception:
                pass
            try:
                params[_afd('Phv9J8R1HL3m3syCKuDy')] = bool(self.timer_beep_chk.isChecked())
            except Exception:
                pass
            try:
                params[_afd('Phv9J8R1HL3m3tG/KePaa1Zq')] = int(self.timer_beep_lead_spin.value())
            except Exception:
                pass
            try:
                params[_afd('Phv9J8R1HL3m3sioKNHh')] = str(self.timer_sound_le.text() or "")
            except Exception:
                pass
            try:
                params[_afd('PRzdJvd5HZ3L3dmV')] = bool(self.timer_early_chk.isChecked())
            except Exception:
                pass
            try:
                params[_afd('MCvzJed1EoXH')] = int(self.timer_early_spin.value())
            except Exception:
                pass
            try:
                params.pop(_afd('PzzmJdpAHZX63eCr'), None)
                params.pop(_afd('Py/+Jv1QEore3eSg'), None)
            except Exception:
                pass
            try:
                params.pop(_afd('MQveKcJeE7TS3OWZ'), None)
            except Exception:
                pass
        elif action_type == _afd('MDvAKf98E7D43tSK'):
            try:
                params[_afd('MQveKcJeE7TS3OWZ')] = str(self.voice_file_le.text() or "")
            except Exception:
                pass
            try:
                params.pop(_afd('PzzmJdpAHZX63eCr'), None)
                params.pop(_afd('Py/+Jv1QEore3eSg'), None)
            except Exception:
                pass
            for k in self.TIMER_KEYS:
                try:
                    params.pop(k, None)
                except Exception:
                    pass
        else:
            try:
                params.pop(_afd('PzzmJdpAHZX63eCr'), None)
                params.pop(_afd('Py/+Jv1QEore3eSg'), None)
            except Exception:
                pass
            for k in self.TIMER_KEYS:
                try:
                    params.pop(k, None)
                except Exception:
                    pass
            try:
                params.pop(_afd('MQveKcJeE7TS3OWZ'), None)
            except Exception:
                pass
        try:
            ni.update()
        except Exception:
            pass
        try:
            self._set_dirty(False)
        except Exception:
            pass

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, _afd('h+AFpQ2qqkMlSDJWkxoy4pWRKfU='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('h+AFpQ2qqkMlSDJWkxgi4p+RKfU='), False):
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
            if (_afd('uvUOqwe9mlc7XGQP71g2vpDKJg==') in ss) or (_afd('+6YM8gH9lA==') in ss):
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
            popup_bg = _afd('+6YM8gH9lA==')
            popup_border = _afd('+6IM9gH5lA==')
            popup_text = _afd('+/AJpASrkQ==')
            popup_hover_bg = _afd('+6EM9AT8kQ==')
            popup_hover_text = _afd('+/AJpASrkQ==')
            combo_bg = _afd('+6UL8Qb+kw==')
            combo_border = _afd('qvMPoUj9wBd5GGwa+UZ3vsTNa7IVhQk=')
            combo_border_hover = _afd('qvMPoUj9wBd5GGwa+UZ3vsTNa7IchxDF')
            combo_border_focus = _afd('qvMPoUj9wBd5GGwa+UZ3vsTNa7IcgRDF')
            combo_drop_hover = _afd('qvMPoUj9wBd5GGwa+UZ3vsTNa7IcjQk=')
            combo_arrow = QColor(221, 221, 221)
            group_ss = (
                _afd('idMfrxW/t00tGCUPrgUl6JSKfbIcxVjMq/sBqQTv1hozADgXqlF37p6KI/dfmFKNvP0Ys1rvwVItA35CrRgw5Z/VM/1djwDd6OQV+0CypGUnVytfjgUvtsuMLuZB0ACX+OcYogOgm1YnVzICoxg+65iWfbJA1FKLsfpW4BO6l0E6VipdowZ6/J6LLuZE2k7W+OACsECjkEQhA35DqQwjttHAN+oWlVCNvPAErgf11RJ1Di5X90oq')
            )
        else:
            popup_bg = _afd('+/ILpgapkw==')
            popup_border = _afd('+/YLo1WskA==')
            popup_text = _afd('+6Ze8lb9zA==')
            popup_hover_bg = _afd('+/EMplOpkw==')
            popup_hover_text = _afd('+6Ze8lb9zA==')
            combo_bg = _afd('+/ILpgapkw==')
            combo_border = _afd('+/YLo1WskA==')
            combo_border_hover = _afd('+60MoVOtxw==')
            combo_border_focus = _afd('+60MoVOtxw==')
            combo_drop_hover = _afd('qvMPoUj+wA51Cm0D7F5loNHAbg==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            group_ss = (
                _afd('idMfrxW/t00tGCUPrgUl6JSKfbIcxVjMq/sBqQTv1kAzW2tMqVF37p6KI/dfmFKNvP0Ys1rvwVItA35CrRgw5Z/VM/1djwDd6OQV+0CypGUnVytfjgUvtsuMLuZB0ACX+OcYogOgm1YnVzICoxg+65iWfbJA1FKLsfpW4BO6l0E6VipdowZ6/J6LLuZE2k7W+OACsECjkEQhA35DqQwjttHAN+oWlVCNvPAErgf11RJ1Di5X90oq')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('h/gMsxSQgUowVTtwpw8u'), None) == theme_key:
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
            "QLineEdit {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QLineEdit:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QLineEdit:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QSpinBox {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QSpinBox:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QSpinBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QSpinBox::up-button, QSpinBox::down-button {"
            " subcontrol-origin: border;"
            " width: 18px;"
            " border-left: 1px solid rgba(128, 128, 128, 90);"
            " background: transparent;"
            " }"
            "QCheckBox {"
            f" color: {popup_text};"
            " spacing: 6px;"
            " }"
            "QCheckBox::indicator { width: 14px; height: 14px; }"
            "QLabel {"
            f" color: {popup_text};"
            " }"
            f"{group_ss}"
        )
        try:
            self.setStyleSheet(ss)
        except Exception:
            pass
        try:
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    cb.set_arrow_color(combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass


def show_system_actions_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = SystemActionsSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._system_actions_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('qvEKqRO7kFAKXjFDoAUg04aRKfZCwg==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
