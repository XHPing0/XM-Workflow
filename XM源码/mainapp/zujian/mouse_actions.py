import base64 as _afb
_afk = b'\x0eN\xe3\x0c\x98C\x08\x1e>\xda\x15\xe8]\xa5([\x80U\x91\xd6\xba0\xbf\xba'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from PySide6.QtCore import Qt, QPoint, QEvent, QTimer, QStandardPaths
from PySide6.QtGui import QColor, QIntValidator, QPainter, QPalette, QPolygon
from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.window_target_selector import WindowTargetSelector
from mainapp.zujian.hardware_detect import (
    compute_default_smooth_speed,
    get_smooth_speed_max,
)
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev

from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QMessageBox,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
    QWidget,
)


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


class MouseActionsSettingsDialog(QDialog):
    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._key_combo_opacity = None
        self._delay_opacity = None
        self._delay_jitter_slider_opacity = None
        self._delay_jitter_edit_opacity = None
        self._hold_opacity = None
        self._gcd_opacity = None
        self._coord_opacity = None
        self._pick_coord_opacity = None
        self._param_in_opacity = None
        self._move_mode_opacity = None
        self._move_smooth_opacity = None
        self._move_smooth_value_opacity = None
        self._move_random_traj_opacity = None
        self._rand_offset_x_min_opacity = None
        self._rand_offset_x_max_opacity = None
        self._rand_offset_y_min_opacity = None
        self._rand_offset_y_max_opacity = None
        self._pan_opacity = None
        self._pan_px_le_opacity = None
        self._jitter_px_le_opacity = None
        self._jitter_opacity = None
        self._pan_mode_opacity = None
        self._pan_speed_opacity = None
        self._inject_mode_opacity = None
        self._last_inject_mode_choice = None
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None
        self._pick_session = None
        self._loading = False
        self._delay_jitter_syncing = False

        self._base_title = L(_afd('aiKEU/UsfW1bhWGBKclN'))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)


        target_group = QGroupBox(L(_afd('aiKEU+wienlbrkqfNMtMNPc=')))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 8, 8, 8)
        target_layout.setSpacing(6)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=[_afd('6elY6RLr7YOuPLVv')],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.btn_pick_coord,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group, 0)

        group = QGroupBox(L(_afd('aiKEU/UsfW1bhWaNKdFBNecm')))
        group_layout = QVBoxLayout()
        group_layout.setContentsMargins(8, 8, 8, 8)
        group_layout.setSpacing(8)

        content_w = 420
        group_w = content_w + 16
        dialog_w = group_w + 16
        try:
            group.setFixedWidth(group_w)
            self.setFixedWidth(dialog_w)
        except Exception:
            pass

        top_grid = QGridLayout()
        top_grid.setContentsMargins(0, 0, 0, 0)
        top_grid.setHorizontalSpacing(4)
        top_grid.setVerticalSpacing(8)

        self.input_mode_combo = _ArrowComboBox()
        self.input_mode_combo.addItems([lv(x) for x in [_afd('68du6Rfz7rafP6ln'), _afd('695t6Rfz7rafP6ln')]])

        self.exec_mode_combo = _ArrowComboBox()
        self.exec_mode_combo.addItems([lv(x) for x in [_afd('68N26R/4'), _afd('68Fv6R/4'), _afd('6MJq6CXM'), _afd('6NNd6STD'), _afd('6elY6RLr'), _afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')]])

        self.key_combo = _ArrowComboBox()


        self.key_combo.addItems([lv(x) for x in [
            _afd('6/lF5Qzt'), _afd('68FQ5Qzt'), _afd('6vZO5Qzt'), _afd('68du5CfY4YqQ'), _afd('695t5RjD4YqQ'), _afd('6vZp6iPZ4KOQ'), _afd('6vZo6iPZ4KOQ'),
            _afd('TTqRYLOmv7jXTrs='), _afd('TTqRYLOmh63XTrs='), _afd('XSaKauxo7amYM4FG'), _afd('XSaKauxo7ZGNM4FG'),
            _afd('TyKXJ330rveqdA=='), _afd('TyKXJ33Mu/eqdA=='),
        ]])

        self.inject_mode_combo = _ArrowComboBox()
        self.inject_mode_combo.addItems([lv(x) for x in [_afd('6NdN5RjZ4YqQM6lI'), _afd('Rgen5THy7ZSW'), _afd('6fN06hLD4bePP59A'), _afd('5td56hPc4bePP59A')]])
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
            self._inject_mode_opacity = QGraphicsOpacityEffect(self.inject_mode_combo)
            self._inject_mode_opacity.setOpacity(1.0)
            self.inject_mode_combo.setGraphicsEffect(self._inject_mode_opacity)
        except Exception:
            self._inject_mode_opacity = None

        label_w = 56
        combo_w = 110
        gap_w = 22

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

        add_row(0, 0, L(_afd('aiKEU/UsfW1bhXyGLdBcBO069bM=')), self.input_mode_combo)
        add_row(0, 1, L(_afd('aiKEU/UsfW1bhXCQOMZ3Nu8x9A==')), self.exec_mode_combo)
        add_row(1, 0, L(_afd('aiKEU/UsfW1bhX6NJA==')), self.key_combo)
        add_row(1, 1, L(_afd('aiKEU/UsfW1bhXyGN8BLL984/rLf')), self.inject_mode_combo)
        add_row(2, 0, L("dlg_bg_mode"), self.bg_mode_combo)

        top_grid.setColumnMinimumWidth(2, gap_w)
        top_grid.setColumnStretch(2, 1)
        group_layout.addLayout(top_grid)

        delay_row = QHBoxLayout()
        delay_row.setContentsMargins(0, 0, 0, 0)
        delay_row.setSpacing(6)

        delay_lab = QLabel(L(_afd('aiKEU/UsfW1bhXGNMcRRBPMw5aLTXtg=')))
        try:
            delay_lab.setFixedWidth(label_w)
        except Exception:
            pass
        self.delay_le = QLineEdit()
        try:
            self.delay_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAsFNN+Es')))
        except Exception:
            pass
        try:
            self.delay_le.setValidator(QIntValidator(0, 10**9, self.delay_le))
        except Exception:
            pass
        try:
            self._delay_opacity = QGraphicsOpacityEffect(self.delay_le)
            self._delay_opacity.setOpacity(1.0)
            self.delay_le.setGraphicsEffect(self._delay_opacity)
        except Exception:
            self._delay_opacity = None

        self.hold_le = QLineEdit()
        try:
            self.hold_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAs1HN+Q=')))
        except Exception:
            pass
        try:
            self.hold_le.setValidator(QIntValidator(0, 10**9, self.hold_le))
        except Exception:
            pass
        try:
            self._hold_opacity = QGraphicsOpacityEffect(self.hold_le)
            self._hold_opacity.setOpacity(1.0)
            self.hold_le.setGraphicsEffect(self._hold_opacity)
        except Exception:
            self._hold_opacity = None

        self.gcd_le = QLineEdit()
        try:
            self.gcd_le.setPlaceholderText(_afd('SQ2nYes='))
        except Exception:
            pass
        try:
            self.gcd_le.setValidator(QIntValidator(0, 10**9, self.gcd_le))
        except Exception:
            pass
        try:
            self._gcd_opacity = QGraphicsOpacityEffect(self.gcd_le)
            self._gcd_opacity.setOpacity(1.0)
            self.gcd_le.setGraphicsEffect(self._gcd_opacity)
        except Exception:
            self._gcd_opacity = None

        self.btn_pick_coord = QPushButton(L(_afd('aiKEU/UsfW1bhXKNKfpLNO8n9Q==')))
        try:
            self._pick_coord_opacity = QGraphicsOpacityEffect(self.btn_pick_coord)
            self._pick_coord_opacity.setOpacity(1.0)
            self.btn_pick_coord.setGraphicsEffect(self._pick_coord_opacity)
        except Exception:
            self._pick_coord_opacity = None

        try:
            self.delay_le.setFixedWidth(76)
            self.hold_le.setFixedWidth(76)
            self.gcd_le.setFixedWidth(76)
            self.btn_pick_coord.setFixedWidth(80)
        except Exception:
            pass

        delay_row.addWidget(delay_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        delay_row.addWidget(self.delay_le, 0)
        delay_row.addWidget(self.hold_le, 0)
        delay_row.addWidget(self.gcd_le, 0)
        delay_row.addStretch(1)
        delay_row.addWidget(self.btn_pick_coord, 0)
        group_layout.addLayout(delay_row)

        delay_jitter_row = QHBoxLayout()
        delay_jitter_row.setContentsMargins(0, 0, 0, 0)
        delay_jitter_row.setSpacing(6)
        delay_jitter_lab = QLabel(L(_afd('aiKEU/UsfW1bhXGNMcRRBOo85aLfQg==')))
        try:
            delay_jitter_lab.setFixedWidth(label_w)
        except Exception:
            pass
        self.delay_jitter_slider = QSlider(Qt.Horizontal)
        try:
            self.delay_jitter_slider.setRange(0, 500)
        except Exception:
            pass
        self.delay_jitter_le = QLineEdit()
        try:
            self.delay_jitter_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAs9BL/Qw4w==')))
        except Exception:
            pass
        try:
            self.delay_jitter_le.setValidator(QIntValidator(0, 500, self.delay_jitter_le))
        except Exception:
            pass
        try:
            self.delay_jitter_le.setFixedWidth(76)
        except Exception:
            pass
        try:
            self._delay_jitter_slider_opacity = QGraphicsOpacityEffect(self.delay_jitter_slider)
            self._delay_jitter_slider_opacity.setOpacity(1.0)
            self.delay_jitter_slider.setGraphicsEffect(self._delay_jitter_slider_opacity)
        except Exception:
            self._delay_jitter_slider_opacity = None
        try:
            self._delay_jitter_edit_opacity = QGraphicsOpacityEffect(self.delay_jitter_le)
            self._delay_jitter_edit_opacity.setOpacity(1.0)
            self.delay_jitter_le.setGraphicsEffect(self._delay_jitter_edit_opacity)
        except Exception:
            self._delay_jitter_edit_opacity = None
        delay_jitter_row.addWidget(delay_jitter_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        delay_jitter_row.addWidget(self.delay_jitter_slider, 1)
        delay_jitter_row.addWidget(self.delay_jitter_le, 0)
        group_layout.addLayout(delay_jitter_row)


        self.pan_mode_combo = _ArrowComboBox()
        self.pan_mode_combo.addItems([lv(x) for x in [_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')]])
        try:
            self.pan_mode_combo.setCurrentText(lv(_afd('6/dQ6iPS77mFP59A')))
        except Exception:
            pass
        try:
            self._pan_mode_opacity = QGraphicsOpacityEffect(self.pan_mode_combo)
            self._pan_mode_opacity.setOpacity(1.0)
            self.pan_mode_combo.setGraphicsEffect(self._pan_mode_opacity)
        except Exception:
            self._pan_mode_opacity = None
        self.pan_mode_row = QWidget()
        pm_lay = QHBoxLayout()
        pm_lay.setContentsMargins(0, 0, 0, 0)
        pm_lay.setSpacing(8)
        try:
            self.pan_mode_combo.setFixedWidth(120)
        except Exception:
            pass
        pm_lab = QLabel(L(_afd('aiKEU/UsfW1bhWWJM/pFNOQw')))
        try:
            pm_lab.setFixedWidth(60)
        except Exception:
            pass
        pm_lay.addWidget(pm_lab, 0)
        pm_lay.addWidget(self.pan_mode_combo, 0)
        pm_lay.addStretch(1)
        self.pan_mode_row.setLayout(pm_lay)
        try:
            self.pan_mode_combo.currentTextChanged.connect(self._on_pan_mode_changed)
        except Exception:
            pass



        self.pan_hold_row = QWidget()
        ph_lay = QHBoxLayout()
        ph_lay.setContentsMargins(0, 0, 0, 0)
        ph_lay.setSpacing(8)
        ph_lab = QLabel(L(_afd('aiKEU/UsfW1bhWWJM/pANOwxzrrbUtrW')))
        try:
            ph_lab.setFixedWidth(60)
        except Exception:
            pass
        self.hold_lmb_cb = QCheckBox(L(_afd('aiKEU/UsfW1bhX2HMcF3N+03')))
        self.hold_rmb_cb = QCheckBox(L(_afd('aiKEU/UsfW1bhX2HMcF3Ke03')))
        try:
            self._hold_lmb_opacity = QGraphicsOpacityEffect(self.hold_lmb_cb)
            self._hold_lmb_opacity.setOpacity(1.0)
            self.hold_lmb_cb.setGraphicsEffect(self._hold_lmb_opacity)
        except Exception:
            self._hold_lmb_opacity = None
        try:
            self._hold_rmb_opacity = QGraphicsOpacityEffect(self.hold_rmb_cb)
            self._hold_rmb_opacity.setOpacity(1.0)
            self.hold_rmb_cb.setGraphicsEffect(self._hold_rmb_opacity)
        except Exception:
            self._hold_rmb_opacity = None
        ph_lay.addWidget(ph_lab, 0)
        ph_lay.addWidget(self.hold_lmb_cb, 0)
        ph_lay.addWidget(self.hold_rmb_cb, 0)
        ph_lay.addStretch(1)
        self.pan_hold_row.setLayout(ph_lay)

        def _on_hold_key_toggled(_=None):

            try:
                self._update_enabled_states()
            except Exception:
                pass
            mark_dirty(self)

        self.hold_lmb_cb.toggled.connect(_on_hold_key_toggled)
        self.hold_rmb_cb.toggled.connect(_on_hold_key_toggled)




        self.pan_amp_row, self.pan_amp_le, self.pan_amp_unit = self._build_int_input_row(
            L(_afd('aiKEU/UsfW1bhWWJM/pYIw==')), -20000, 20000, _afd('fjY='), default=0
        )

        self.jitter_row, self.jitter_le, self.jitter_unit = self._build_int_input_row(
            L(_afd('aiKEU/UsfW1bhX+BKdFNKd8l6Q==')), 0, 20000, _afd('fjY='), default=0
        )


        _smooth_speed_max = int(get_smooth_speed_max())
        _smooth_speed_default = int(compute_default_smooth_speed())
        self.pan_speed_row, self.pan_speed_slider, self.pan_speed_value = self._build_slider_row(L(_afd('aiKEU/UsfW1bhWWJM/pbK+Uw9Q==')), 1, _smooth_speed_max, L(_afd('aiKEU/UsfW1bhWaYLg==')))
        try:
            self.pan_speed_slider.setValue(int(_smooth_speed_default))
        except Exception:
            pass

        try:
            self._pan_opacity = QGraphicsOpacityEffect(self.pan_amp_le)
            self._pan_opacity.setOpacity(1.0)
            self.pan_amp_le.setGraphicsEffect(self._pan_opacity)
        except Exception:
            self._pan_opacity = None
        try:
            self._pan_px_le_opacity = QGraphicsOpacityEffect(self.pan_amp_le)
            self._pan_px_le_opacity.setOpacity(1.0)
            self.pan_amp_le.setGraphicsEffect(self._pan_px_le_opacity)
        except Exception:
            self._pan_px_le_opacity = None
        try:
            self._jitter_opacity = QGraphicsOpacityEffect(self.jitter_le)
            self._jitter_opacity.setOpacity(1.0)
            self.jitter_le.setGraphicsEffect(self._jitter_opacity)
        except Exception:
            self._jitter_opacity = None
        try:
            self._jitter_px_le_opacity = QGraphicsOpacityEffect(self.jitter_le)
            self._jitter_px_le_opacity.setOpacity(1.0)
            self.jitter_le.setGraphicsEffect(self._jitter_px_le_opacity)
        except Exception:
            self._jitter_px_le_opacity = None
        try:
            self._pan_speed_opacity = QGraphicsOpacityEffect(self.pan_speed_slider)
            self._pan_speed_opacity.setOpacity(1.0)
            self.pan_speed_slider.setGraphicsEffect(self._pan_speed_opacity)
        except Exception:
            self._pan_speed_opacity = None
        try:
            self._key_combo_opacity = QGraphicsOpacityEffect(self.key_combo)
            self._key_combo_opacity.setOpacity(1.0)
            self.key_combo.setGraphicsEffect(self._key_combo_opacity)
        except Exception:
            self._key_combo_opacity = None

        group_layout.addWidget(self.pan_mode_row)
        group_layout.addWidget(self.pan_hold_row)
        group_layout.addWidget(self.pan_amp_row)
        group_layout.addWidget(self.jitter_row)
        group_layout.addWidget(self.pan_speed_row)


        group_layout.addWidget(self.pan_speed_row)

        group.setLayout(group_layout)
        root.addWidget(group, 0)

        self.data_group = QGroupBox(L(_afd('aiKEU/UsfW1bhXaHMtdMBPA047fXQw==')))
        data_layout = QVBoxLayout()
        data_layout.setContentsMargins(8, 8, 8, 8)
        data_layout.setSpacing(8)

        coord_row = QHBoxLayout()
        coord_row.setContentsMargins(0, 0, 0, 0)
        coord_row.setSpacing(6)
        coord_lab = QLabel(L(_afd('aiKEU/UsfW1bhXiHK8B3OO8647I=')))
        try:
            coord_lab.setFixedWidth(label_w)
        except Exception:
            pass
        self.move_coord_le = QLineEdit()
        try:
            self.move_coord_le.setPlaceholderText(_afd('dmLDdQ=='))
        except Exception:
            pass
        try:
            self._coord_opacity = QGraphicsOpacityEffect(self.move_coord_le)
            self._coord_opacity.setOpacity(1.0)
            self.move_coord_le.setGraphicsEffect(self._coord_opacity)
        except Exception:
            self._coord_opacity = None
        try:
            self.move_coord_le.setFixedWidth(245)
        except Exception:
            pass
        self.param_in_cb = QCheckBox(L(_afd('aiKEU+0wbUFOu2eJMA==')))
        try:
            self._param_in_opacity = QGraphicsOpacityEffect(self.param_in_cb)
            self._param_in_opacity.setOpacity(1.0)
            self.param_in_cb.setGraphicsEffect(self._param_in_opacity)
        except Exception:
            self._param_in_opacity = None
        coord_row.addWidget(coord_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        coord_row.addWidget(self.move_coord_le, 0)
        coord_row.addWidget(self.param_in_cb, 0)
        coord_row.addStretch(1)
        data_layout.addLayout(coord_row)

        self.move_mode_combo = _ArrowComboBox()
        self.move_mode_combo.addItems([lv(x) for x in [_afd('59lJ6xbz'), _afd('6/dQ6iPS')]])
        try:
            self.move_mode_combo.setCurrentText(lv(_afd('59lJ6xbz')))
        except Exception:
            pass
        try:
            self._move_mode_opacity = QGraphicsOpacityEffect(self.move_mode_combo)
            self._move_mode_opacity.setOpacity(1.0)
            self.move_mode_combo.setGraphicsEffect(self._move_mode_opacity)
        except Exception:
            self._move_mode_opacity = None
        try:
            self.move_mode_combo.setFixedWidth(120)
        except Exception:
            pass
        try:
            self.move_mode_combo.currentTextChanged.connect(self._on_move_mode_changed)
        except Exception:
            pass

        self.move_smooth_slider = QSlider(Qt.Horizontal)
        try:
            self.move_smooth_slider.setRange(1, int(_smooth_speed_max))
        except Exception:
            pass
        try:
            self.move_smooth_slider.setValue(int(_smooth_speed_default))
        except Exception:
            pass
        try:
            self._move_smooth_opacity = QGraphicsOpacityEffect(self.move_smooth_slider)
            self._move_smooth_opacity.setOpacity(1.0)
            self.move_smooth_slider.setGraphicsEffect(self._move_smooth_opacity)
        except Exception:
            self._move_smooth_opacity = None

        self.move_smooth_value = QLabel(f"{int(_smooth_speed_default)}{L('dlg_mouse_sps')}", self)
        try:
            self.move_smooth_value.setFixedWidth(96)
            self.move_smooth_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        except Exception:
            pass
        try:
            self._move_smooth_value_opacity = QGraphicsOpacityEffect(self.move_smooth_value)
            self._move_smooth_value_opacity.setOpacity(1.0)
            self.move_smooth_value.setGraphicsEffect(self._move_smooth_value_opacity)
        except Exception:
            self._move_smooth_value_opacity = None

        self.move_random_traj_cb = QCheckBox(L(_afd('aiKEU/UsfW1bhWeJM8FHNt8h47fQ')))
        try:
            self._move_random_traj_opacity = QGraphicsOpacityEffect(self.move_random_traj_cb)
            self._move_random_traj_opacity.setOpacity(1.0)
            self.move_random_traj_cb.setGraphicsEffect(self._move_random_traj_opacity)
        except Exception:
            self._move_random_traj_opacity = None

        move_mode_row = QHBoxLayout()
        move_mode_row.setContentsMargins(0, 0, 0, 0)
        move_mode_row.setSpacing(6)
        move_mode_lab = QLabel(L(_afd('aiKEU/UsfW1bhXiHK8B3Nu8x9A==')))
        try:
            move_mode_lab.setFixedWidth(label_w)
        except Exception:
            pass
        move_mode_row.addWidget(move_mode_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        move_mode_row.addWidget(self.move_mode_combo, 0)
        move_mode_row.addWidget(self.move_smooth_slider, 1)
        move_mode_row.addWidget(self.move_smooth_value, 0)
        move_mode_row.addWidget(self.move_random_traj_cb, 0)
        data_layout.addLayout(move_mode_row)


        offset_x_row = QHBoxLayout()
        offset_x_row.setContentsMargins(0, 0, 0, 0)
        offset_x_row.setSpacing(6)
        offset_x_lab = QLabel(L(_afd('aiKEU/UsfW1bhXqOO9ZNL98t')))
        try:
            offset_x_lab.setFixedWidth(label_w)
        except Exception:
            pass

        self.rand_offset_x_min_le = QLineEdit()
        try:
            self.rand_offset_x_min_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAspOPd8tzrvTXg==')))
        except Exception:
            pass
        try:
            self.rand_offset_x_min_le.setValidator(QIntValidator(0, 10**9, self.rand_offset_x_min_le))
        except Exception:
            pass
        try:
            self._rand_offset_x_min_opacity = QGraphicsOpacityEffect(self.rand_offset_x_min_le)
            self._rand_offset_x_min_opacity.setOpacity(1.0)
            self.rand_offset_x_min_le.setGraphicsEffect(self._rand_offset_x_min_opacity)
        except Exception:
            self._rand_offset_x_min_opacity = None

        self.rand_offset_x_max_le = QLineEdit()
        try:
            self.rand_offset_x_max_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAspOPd8tzrvbSA==')))
        except Exception:
            pass
        try:
            self.rand_offset_x_max_le.setValidator(QIntValidator(0, 10**9, self.rand_offset_x_max_le))
        except Exception:
            pass
        try:
            self._rand_offset_x_max_opacity = QGraphicsOpacityEffect(self.rand_offset_x_max_le)
            self._rand_offset_x_max_opacity.setOpacity(1.0)
            self.rand_offset_x_max_le.setGraphicsEffect(self._rand_offset_x_max_opacity)
        except Exception:
            self._rand_offset_x_max_opacity = None

        try:
            self.rand_offset_x_min_le.setFixedWidth(120)
            self.rand_offset_x_max_le.setFixedWidth(120)
        except Exception:
            pass

        offset_x_row.addWidget(offset_x_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        offset_x_row.addWidget(self.rand_offset_x_min_le, 0)
        offset_x_row.addWidget(self.rand_offset_x_max_le, 0)
        offset_x_row.addStretch(1)
        data_layout.addLayout(offset_x_row)

        offset_y_row = QHBoxLayout()
        offset_y_row.setContentsMargins(0, 0, 0, 0)
        offset_y_row.setSpacing(6)
        offset_y_lab = QLabel(L(_afd('aiKEU/UsfW1bhXqOO9ZNL98s')))
        try:
            offset_y_lab.setFixedWidth(label_w)
        except Exception:
            pass

        self.rand_offset_y_min_le = QLineEdit()
        try:
            self.rand_offset_y_min_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAspOPd8szrvTXg==')))
        except Exception:
            pass
        try:
            self.rand_offset_y_min_le.setValidator(QIntValidator(0, 10**9, self.rand_offset_y_min_le))
        except Exception:
            pass
        try:
            self._rand_offset_y_min_opacity = QGraphicsOpacityEffect(self.rand_offset_y_min_le)
            self._rand_offset_y_min_opacity.setOpacity(1.0)
            self.rand_offset_y_min_le.setGraphicsEffect(self._rand_offset_y_min_opacity)
        except Exception:
            self._rand_offset_y_min_opacity = None

        self.rand_offset_y_max_le = QLineEdit()
        try:
            self.rand_offset_y_max_le.setPlaceholderText(L(_afd('aiKEU/UsfW1bhWWAAspOPd8szrvbSA==')))
        except Exception:
            pass
        try:
            self.rand_offset_y_max_le.setValidator(QIntValidator(0, 10**9, self.rand_offset_y_max_le))
        except Exception:
            pass
        try:
            self._rand_offset_y_max_opacity = QGraphicsOpacityEffect(self.rand_offset_y_max_le)
            self._rand_offset_y_max_opacity.setOpacity(1.0)
            self.rand_offset_y_max_le.setGraphicsEffect(self._rand_offset_y_max_opacity)
        except Exception:
            self._rand_offset_y_max_opacity = None

        try:
            self.rand_offset_y_min_le.setFixedWidth(120)
            self.rand_offset_y_max_le.setFixedWidth(120)
        except Exception:
            pass

        offset_y_row.addWidget(offset_y_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        offset_y_row.addWidget(self.rand_offset_y_min_le, 0)
        offset_y_row.addWidget(self.rand_offset_y_max_le, 0)
        offset_y_row.addStretch(1)
        data_layout.addLayout(offset_y_row)

        self.data_group.setLayout(data_layout)
        try:
            self.data_group.setFixedWidth(group_w)
            self.data_group.setFixedHeight(218)
        except Exception:
            pass
        root.addWidget(self.data_group, 0)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)
        from .post_wait import PostWait
        self.post_wait = PostWait(self)
        btn_row.addWidget(self.post_wait)
        btn_row.addStretch(1)
        self.btn_exec_test = QPushButton(L(_afd('aiKEU/UsfW1bhXCQOMZ3L+Um5Q==')))
        self.btn_apply = QPushButton(L(_afd('bDqNU/kzeHJH')))
        self.btn_close = QPushButton(L(_afd('bDqNU/svZ21b')))
        try:
            self.btn_exec_test.setFixedWidth(88)
        except Exception:
            pass
        btn_row.addWidget(self.btn_exec_test, 0)
        btn_row.addWidget(self.btn_apply, 0)
        btn_row.addWidget(self.btn_close, 0)
        root.addLayout(btn_row)

        self.setLayout(root)

        self.input_mode_combo.currentTextChanged.connect(self._on_input_mode_changed)
        self.exec_mode_combo.currentTextChanged.connect(self._on_exec_mode_changed)
        self.key_combo.currentTextChanged.connect(self._on_key_changed)
        self.inject_mode_combo.currentTextChanged.connect(lambda _: mark_dirty(self))
        try:
            self.bg_mode_combo.currentIndexChanged.connect(lambda _: mark_dirty(self))
        except Exception:
            pass
        self.delay_le.textChanged.connect(lambda _: mark_dirty(self))
        self.delay_jitter_slider.valueChanged.connect(self._on_delay_jitter_slider_changed)
        self.delay_jitter_le.textChanged.connect(self._on_delay_jitter_text_changed)
        self.hold_le.textChanged.connect(lambda _: mark_dirty(self))
        self.gcd_le.textChanged.connect(lambda _: mark_dirty(self))
        self.move_coord_le.textChanged.connect(lambda _: mark_dirty(self))
        self.rand_offset_x_min_le.textChanged.connect(lambda _: mark_dirty(self))
        self.rand_offset_x_max_le.textChanged.connect(lambda _: mark_dirty(self))
        self.rand_offset_y_min_le.textChanged.connect(lambda _: mark_dirty(self))
        self.rand_offset_y_max_le.textChanged.connect(lambda _: mark_dirty(self))
        self.param_in_cb.toggled.connect(self._on_param_in_toggled)
        self.btn_pick_coord.clicked.connect(self._start_pick_coord)
        self.btn_apply.clicked.connect(self.apply_to_node)
        self.btn_apply.clicked.connect(lambda: mark_clean(self))
        self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        self.btn_exec_test.clicked.connect(self._open_exec_test)
        self.btn_close.clicked.connect(self.close)



        def _on_move_smooth_changed(v):
            try:
                self.move_smooth_value.setText(f"{int(v)}{L('dlg_mouse_sps')}")
            except Exception:
                pass
            mark_dirty(self)

        self.move_smooth_slider.valueChanged.connect(_on_move_smooth_changed)
        self.move_random_traj_cb.toggled.connect(lambda _=None: mark_dirty(self))

        if node_item is not None:
            self.set_node_item(node_item)
        self._update_enabled_states()

        setup_dialog_behavior(self, self._save_to_node)
        try:
            self._apply_theme_now()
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
            theme_ev = getattr(QEvent, _afd('WiaGYf0AYH9QvXA='), None)
            if t in {QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, theme_ev}:
                self._request_theme_apply()
        except Exception:
            pass
        super().changeEvent(event)

    def _build_slider_row(self, title: str, vmin: int, vmax: int, suffix: str):
        row = QWidget()
        lay = QHBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        lab = QLabel(title)
        try:
            lab.setFixedWidth(60)
        except Exception:
            pass

        slider = QSlider(Qt.Horizontal, row)
        try:
            slider.setRange(int(vmin), int(vmax))
        except Exception:
            pass

        value_lab = QLabel(_afd('Pg==') + suffix, row)
        try:
            value_lab.setFixedWidth(96)
            value_lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        except Exception:
            pass

        def on_change(v):
            try:
                value_lab.setText(f"{int(v)}{suffix}")
            except Exception:
                pass
            mark_dirty(self)

        slider.valueChanged.connect(on_change)

        lay.addWidget(lab, 0)
        lay.addWidget(slider, 1)
        lay.addWidget(value_lab, 0)
        row.setLayout(lay)
        return row, slider, value_lab

    def _build_int_input_row(self, title: str, vmin: int, vmax: int, suffix: str, default: int = 0):
        


        row = QWidget()
        lay = QHBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        lab = QLabel(title)
        try:
            lab.setFixedWidth(60)
        except Exception:
            pass

        spin = QSpinBox(row)
        try:
            spin.setRange(int(vmin), int(vmax))
            spin.setValue(int(default))
            spin.setSingleStep(1)
            spin.setFixedWidth(110)
        except Exception:
            pass

        unit = QLabel(suffix, row)
        try:
            unit.setFixedWidth(28)
            unit.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        except Exception:
            pass

        def on_change(v):
            mark_dirty(self)

        try:
            spin.valueChanged.connect(on_change)
        except Exception:
            pass

        lay.addWidget(lab, 0)
        lay.addWidget(spin, 1)
        lay.addWidget(unit, 0)
        row.setLayout(lay)
        return row, spin, unit

    def _on_pan_mode_changed(self, _=None):
        try:
            self._update_enabled_states()
        except Exception:
            pass
        mark_dirty(self)

    _INJECT_MODE_FRONT_OPTIONS = [_afd('6NdN5RjZ4YqQM6lI'), _afd('Rgen5THy7ZSW'), _afd('6fN06hLD4bePP59A'), _afd('5td56hPc4bePP59A')]
    _INJECT_MODE_BACK_OPTIONS = [_afd('6NdN5RjZ4YqQM6lI'), _afd('5td56hPc4bePP59A')]

    def _set_inject_mode_options_for_input_mode(self, input_mode: str, *, default_fallback: str = _afd('6NdN5RjZ4YqQM6lI')):
        




        try:
            if str(input_mode) == _afd('695t6Rfz7rafP6ln'):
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

    def _set_enabled_with_opacity(self, widget, enabled: bool, opacity_eff):
        try:
            widget.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            if hasattr(widget, _afd('fSuXXv0ibFFQtmw=')):
                widget.setReadOnly(not bool(enabled))
        except Exception:
            pass
        try:
            if opacity_eff is not None:
                opacity_eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _set_param_line_edit_enabled(self, le: QLineEdit, enabled: bool, opacity_eff, default_text: str):
        prev_enabled = True
        try:
            prev_enabled = bool(le.isEnabled())
        except Exception:
            prev_enabled = True
        if bool(prev_enabled) and not bool(enabled):
            try:
                prev_block = bool(le.blockSignals(True))
            except Exception:
                prev_block = False
            try:
                le.setText("")
            except Exception:
                pass
            finally:
                try:
                    le.blockSignals(bool(prev_block))
                except Exception:
                    pass
        self._set_enabled_with_opacity(le, bool(enabled), opacity_eff)

    def _update_enabled_states(self):
        try:
            input_mode = lv_rev(str(self.input_mode_combo.currentText() or ""), [_afd('68du6Rfz7rafP6ln'), _afd('695t6Rfz7rafP6ln')])
        except Exception:
            input_mode = ""
        try:
            exec_mode = lv_rev(str(self.exec_mode_combo.currentText() or ""), [_afd('68N26R/4'), _afd('68Fv6R/4'), _afd('6MJq6CXM'), _afd('6NNd6STD'), _afd('6elY6RLr'), _afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')])
        except Exception:
            exec_mode = ""
        try:
            key = lv_rev(str(self.key_combo.currentText() or ""), [_afd('6/lF5Qzt'), _afd('68FQ5Qzt'), _afd('6vZO5Qzt'), _afd('68du5CfY4YqQ'), _afd('695t5RjD4YqQ'), _afd('6vZp6iPZ4KOQ'), _afd('6vZo6iPZ4KOQ')])
        except Exception:
            key = ""
        sliders_disabled_modes = {_afd('68N26R/4'), _afd('68Fv6R/4'), _afd('6MJq6CXM'), _afd('6NNd6STD'), _afd('6elY6RLr')}
        key_delay_disabled_modes = {_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')}

        key_combo_disabled_modes = {_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6'), _afd('6elY6RLr')}


        self._set_inject_mode_options_for_input_mode(input_mode)
        try:
            # 后台注入模式只在「输入模式 = 后台模式」时可选 (其余时候灰掉, 但看得见)
            self.bg_mode_combo.setEnabled(bool(str(input_mode) == _afd('695t6Rfz7rafP6ln')))
        except Exception:
            pass


        if str(input_mode) != _afd('695t6Rfz7rafP6ln'):
            try:
                cur_inject = lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS)
            except Exception:
                cur_inject = ""
            if cur_inject in {_afd('6NdN5RjZ4YqQM6lI'), _afd('Rgen5THy7ZSW'), _afd('6fN06hLD4bePP59A'), _afd('5td56hPc4bePP59A')}:
                self._last_inject_mode_choice = cur_inject





        try:
            pan_hold_mode = exec_mode in (_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')) and bool(
                self.hold_lmb_cb.isChecked() or self.hold_rmb_cb.isChecked())
        except Exception:
            pan_hold_mode = False
        if pan_hold_mode:
            try:
                if str(input_mode) == _afd('695t6Rfz7rafP6ln'):
                    opts = [_afd('6NdN5RjZ4YqQM6lI'), _afd('5td56hPc4bePP59A')]
                else:
                    opts = [_afd('6NdN5RjZ4YqQM6lI'), _afd('6fN06hLD4bePP59A'), _afd('5td56hPc4bePP59A')]
                cur_inj = lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS)
                disp = [lv(x) for x in opts]
                cur_items = [str(self.inject_mode_combo.itemText(int(i))) for i in range(int(self.inject_mode_combo.count()))]
                if list(disp) != cur_items:
                    self.inject_mode_combo.blockSignals(True)
                    try:
                        self.inject_mode_combo.clear()
                        self.inject_mode_combo.addItems(list(disp))
                        idx = self.inject_mode_combo.findText(lv(cur_inj)) if cur_inj else -1
                        if idx < 0:
                            idx = self.inject_mode_combo.findText(lv(_afd('6NdN5RjZ4YqQM6lI')))
                        if idx < 0 and self.inject_mode_combo.count() > 0:
                            idx = 0
                        if idx >= 0:
                            self.inject_mode_combo.setCurrentIndex(int(idx))
                    finally:
                        self.inject_mode_combo.blockSignals(False)
            except Exception:
                pass

        sliders_enabled = exec_mode not in sliders_disabled_modes
        key_delay_enabled = exec_mode not in key_delay_disabled_modes
        key_combo_enabled = exec_mode not in key_combo_disabled_modes
        hold_enabled = (exec_mode in {_afd('68N26R/4'), _afd('68Fv6R/4')}) and (key not in {_afd('6vZp6iPZ4KOQ'), _afd('6vZo6iPZ4KOQ')})
        coord_key_enabled = (key in {_afd('6/lF5Qzt'), _afd('68FQ5Qzt')}) or (exec_mode == _afd('6elY6RLr'))
        coord_enabled = True
        try:
            coord_enabled = not bool(self.param_in_cb.isChecked())
        except Exception:
            coord_enabled = True
        coord_disabled_modes = {_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6'), _afd('6NNd6STD')}
        coord_enabled = coord_enabled and (exec_mode not in coord_disabled_modes)
        coord_enabled = coord_enabled and coord_key_enabled
        rand_enabled = coord_key_enabled and (exec_mode not in coord_disabled_modes)



        pan_motion_enabled = exec_mode in {_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')}
        pan_mode_text = ""
        try:
            pan_mode_text = lv_rev(str(self.pan_mode_combo.currentText() or ""), [_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')])
        except Exception:
            pan_mode_text = ""
        pan_speed_enabled = pan_motion_enabled and (pan_mode_text == _afd('6/dQ6iPS77mFP59A'))



        inject_mode_locked_modes: set = set()
        inject_mode_locked = exec_mode in inject_mode_locked_modes

        inject_mode_back = str(input_mode) == _afd('695t6Rfz7rafP6ln')
        if inject_mode_locked or inject_mode_back:
            try:
                self.inject_mode_combo.blockSignals(True)
                if lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS) != _afd('6NdN5RjZ4YqQM6lI'):
                    self.inject_mode_combo.setCurrentText(lv(_afd('6NdN5RjZ4YqQM6lI')))
            except Exception:
                pass
            finally:
                try:
                    self.inject_mode_combo.blockSignals(False)
                except Exception:
                    pass
        inject_mode_enabled = (not inject_mode_locked) and (not inject_mode_back)
        self._set_enabled_with_opacity(self.inject_mode_combo, inject_mode_enabled, self._inject_mode_opacity)

        self._set_enabled_with_opacity(self.pan_mode_combo, pan_motion_enabled, self._pan_mode_opacity)
        self._set_enabled_with_opacity(self.pan_hold_row, pan_motion_enabled, None)
        self._set_enabled_with_opacity(self.hold_lmb_cb, pan_motion_enabled, self._hold_lmb_opacity)
        self._set_enabled_with_opacity(self.hold_rmb_cb, pan_motion_enabled, self._hold_rmb_opacity)
        self._set_enabled_with_opacity(self.pan_amp_le, pan_motion_enabled, self._pan_opacity)
        self._set_enabled_with_opacity(self.jitter_le, pan_motion_enabled, self._jitter_opacity)
        self._set_enabled_with_opacity(self.pan_speed_slider, pan_speed_enabled, self._pan_speed_opacity)

        self._set_enabled_with_opacity(self.key_combo, key_combo_enabled, self._key_combo_opacity)
        self._set_param_line_edit_enabled(self.delay_le, key_delay_enabled, self._delay_opacity, _afd('Pg=='))
        self._set_enabled_with_opacity(self.delay_jitter_slider, key_delay_enabled, self._delay_jitter_slider_opacity)
        self._set_enabled_with_opacity(self.delay_jitter_le, key_delay_enabled, self._delay_jitter_edit_opacity)
        self._set_param_line_edit_enabled(self.hold_le, hold_enabled, self._hold_opacity, _afd('P34='))
        self._set_param_line_edit_enabled(self.gcd_le, key_delay_enabled, self._gcd_opacity, _afd('Pg=='))
        self._set_enabled_with_opacity(self.param_in_cb, coord_key_enabled, self._param_in_opacity)
        self._set_enabled_with_opacity(self.move_coord_le, coord_enabled, self._coord_opacity)
        self._set_enabled_with_opacity(self.btn_pick_coord, coord_enabled, self._pick_coord_opacity)
        self._set_enabled_with_opacity(self.rand_offset_x_min_le, rand_enabled, self._rand_offset_x_min_opacity)
        self._set_enabled_with_opacity(self.rand_offset_x_max_le, rand_enabled, self._rand_offset_x_max_opacity)
        self._set_enabled_with_opacity(self.rand_offset_y_min_le, rand_enabled, self._rand_offset_y_min_opacity)
        self._set_enabled_with_opacity(self.rand_offset_y_max_le, rand_enabled, self._rand_offset_y_max_opacity)




        try:
            _bnd = int(self.target_selector.bound_hwnd() or 0) > 0
        except Exception:
            _bnd = False
        try:
            _ph = _afd('dmLDdbhr7bCcPJ1fuCmScg==') if _bnd else _afd('dmLDdbhr7a+xP6x9dA==')
            if str(self.move_coord_le.placeholderText() or "") != _ph:
                self.move_coord_le.setPlaceholderText(_ph)
        except Exception:
            pass


        try:
            move_mode_text = lv_rev(str(self.move_mode_combo.currentText() or ""), [_afd('59lJ6xbz'), _afd('6/dQ6iPS')])
        except Exception:
            move_mode_text = ""
        move_mode_enabled = bool(rand_enabled)
        move_smooth_enabled = move_mode_enabled and (str(move_mode_text) == _afd('6/dQ6iPS'))
        move_random_traj_enabled = move_smooth_enabled
        self._set_enabled_with_opacity(self.move_mode_combo, move_mode_enabled, self._move_mode_opacity)
        self._set_enabled_with_opacity(self.move_smooth_slider, move_smooth_enabled, self._move_smooth_opacity)
        self._set_enabled_with_opacity(self.move_smooth_value, move_smooth_enabled, self._move_smooth_value_opacity)
        self._set_enabled_with_opacity(self.move_random_traj_cb, move_random_traj_enabled, self._move_random_traj_opacity)

        try:
            self.layout().activate()
            self.adjustSize()
        except Exception:
            pass

    def _on_exec_mode_changed(self, _=None):

        try:
            mode = lv_rev(str(self.exec_mode_combo.currentText() or ""), [_afd('68N26R/4'), _afd('68Fv6R/4'), _afd('6MJq6CXM'), _afd('6NNd6STD'), _afd('6elY6RLr'), _afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')])
        except Exception:
            mode = ""
        if str(mode) == _afd('6NNd6STD'):
            try:
                if self.move_coord_le.text():
                    self.move_coord_le.blockSignals(True)
                    try:
                        self.move_coord_le.setText("")
                    finally:
                        self.move_coord_le.blockSignals(False)
            except Exception:
                try:
                    self.move_coord_le.setText("")
                except Exception:
                    pass

        if str(mode) not in (_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')):
            try:
                if self.hold_lmb_cb.isChecked() or self.hold_rmb_cb.isChecked():
                    self.hold_lmb_cb.blockSignals(True)
                    self.hold_rmb_cb.blockSignals(True)
                    try:
                        self.hold_lmb_cb.setChecked(False)
                        self.hold_rmb_cb.setChecked(False)
                    finally:
                        self.hold_lmb_cb.blockSignals(False)
                        self.hold_rmb_cb.blockSignals(False)
            except Exception:
                pass
        self._update_enabled_states()
        mark_dirty(self)

    def _on_key_changed(self, _=None):
        self._update_enabled_states()
        mark_dirty(self)

    def _on_param_in_toggled(self, _=None):
        self._update_enabled_states()
        mark_dirty(self)

    def _on_move_mode_changed(self, _=None):
        
        self._update_enabled_states()
        mark_dirty(self)

    def apply_to_node(self):
        self._save_to_node()


    def _on_delay_jitter_slider_changed(self, v: int):
        if bool(getattr(self, _afd('USqGYPk6V3RXrmGNL/pbIu42+Ljd'), False)):
            return
        vv = 0
        try:
            vv = int(v)
        except Exception:
            vv = 0
        vv = max(0, min(500, int(vv)))
        self._delay_jitter_syncing = True
        try:
            if str(self.delay_jitter_le.text() or "") != str(int(vv)):
                self.delay_jitter_le.setText(str(int(vv)))
        except Exception:
            pass
        self._delay_jitter_syncing = False
        mark_dirty(self)

    def _on_delay_jitter_text_changed(self, _t: str):
        if bool(getattr(self, _afd('USqGYPk6V3RXrmGNL/pbIu42+Ljd'), False)):
            return
        raw = ""
        try:
            raw = str(self.delay_jitter_le.text() or "").strip()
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

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, _afd('UTqLafUmV39OqnmRAtVNNeQ8/7E='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('UTqLafUmV39OqnmRAtddNe48/7E='), False):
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
            if (_afd('bC+AZ/8xZ2tQvi/IfpdJaeFn8A==') in ss) or (_afd('LXyCPvlxaQ==') in ss):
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
            popup_bg = _afd('LXyCPvlxaQ==')
            popup_border = _afd('LXiCOvl1aQ==')
            popup_text = _afd('LSqHaPwnbA==')
            popup_hover_bg = _afd('LXuCOPxwbA==')
            popup_hover_text = _afd('LSqHaPwnbA==')
            combo_bg = _afd('LX+FPf5ybg==')
            combo_border = _afd('fCmBbbBxPSsS+ifdaIkIabVgvfaCAJY=')
            combo_border_hover = _afd('fCmBbbBxPSsS+ifdaIkIabVgvfaLAo+T')
            combo_border_focus = _afd('fCmBbbBxPSsS+ifdaIkIabVgvfaLBI+T')
            combo_drop_hover = _afd('fCmBbbBxPSsS+ifdaIkIabVgvfaLCJY=')
            combo_arrow = QColor(221, 221, 221)
            sb_handle = _afd('fCmBbbBxPSsS+ifdaIkIabVgvfaMAJY=')
            sb_handle_hover = _afd('fCmBbbBxPSsS+ifdaIkIabVgvfaCBJY=')
            group_ss = (
                _afd('XwmRY+0zSnFG+m7IP8paP+Unq/aLQMeafSGPZfxjKyZY4nPQO54IOe8n9bPIHc3baieWf6JjPG5G4TWFPNdPMu545bnKCp+LPj6bN7g+WVlMtWCYH8pQYboh+KLWVZ/BLj2WbvssZmpMtXnFMtdBPOk7q/bXUc3dZyDYLOs2an1RtGGaMskFK+8m+KLTX9GALjqMfLgvbXhK4TWEOMNcYaBt4a6BEM/baiqKYv95KC4e7GWQZoVV')
            )
        else:
            popup_bg = _afd('LSiFav4lbg==')
            popup_border = _afd('LSyFb60gbQ==')
            popup_text = _afd('LXzQPq5xMQ==')
            popup_hover_bg = _afd('LSuCaqslbg==')
            popup_hover_text = _afd('LXzQPq5xMQ==')
            combo_bg = _afd('LSiFav4lbg==')
            combo_border = _afd('LSyFb60gbQ==')
            combo_border_hover = _afd('LXeCbashOg==')
            combo_border_focus = _afd('LXeCbashOg==')
            combo_drop_hover = _afd('fCmBbbByPTIe6CbEfZEad6BtuA==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            sb_handle = _afd('fCmBbbByPTIe6CbEfZEad6Bhof8=')
            sb_handle_hover = _afd('fCmBbbByPTIe6CbEfZEad6Bjpf8=')
            group_ss = (
                _afd('XwmRY+0zSnFG+m7IP8paP+Unq/aLQMeafSGPZfxjK3xYuSCLOJ4IOe8n9bPIHc3baieWf6JjPG5G4TWFPNdPMu545bnKCp+LPj6bN7g+WVlMtWCYH8pQYboh+KLWVZ/BLj2WbvssZmpMtXnFMtdBPOk7q/bXUc3dZyDYLOs2an1RtGGaMskFK+8m+KLTX9GALjqMfLgvbXhK4TWEOMNcYaBt4a6BEM/baiqKYv95KC4e7GWQZoVV')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('USKCf+wcfHZbt3C3NsBR'), None) == theme_key:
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
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    # 皮肤里已经带了箭头图片, 关掉自绘避免双箭头
                    cb.use_stylesheet_arrow = bool(_skin_applied)
                    cb.set_arrow_color(None if _skin_applied else combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            sess = getattr(self, _afd('UT6Kb/Mce3tNqXyHMw=='), None)
            if sess is not None:
                try:
                    sess.stop()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._pick_session = None
        except Exception:
            pass
        super().closeEvent(event)

    def _start_pick_coord(self):
        try:
            old = getattr(self, _afd('UT6Kb/Mce3tNqXyHMw=='), None)
            if old is not None:
                try:
                    old.stop()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            bound_hwnd = int(self.target_selector.bound_hwnd() or 0)
        except Exception:
            bound_hwnd = 0

        try:
            from mainapp.quseqi.fangdaqi import start_color_picker
        except Exception:
            return

        def _on_picked(p):
            try:
                pos = getattr(p, _afd('fiGQ'), None)
                if pos is None:
                    return
                self.move_coord_le.setText(f"{int(pos.x())}, {int(pos.y())}")
                try:
                    self.raise_()
                    self.activateWindow()
                except Exception:
                    pass
            except Exception:
                pass

        def _on_canceled():
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        try:
            self._pick_session = start_color_picker(on_picked=_on_picked, on_canceled=_on_canceled, magnifier_style=_afd('aTyKaA=='), bound_hwnd=bound_hwnd)
        except Exception:
            self._pick_session = None

    def _has_position_data(self):
        
        try:
            if str(self.move_coord_le.text() or "").strip():
                return True
        except Exception:
            pass
        return False

    def _clear_position_controls(self):
        
        try:
            self.move_coord_le.setText("")
        except Exception:
            pass

    def set_node_item(self, node_item):
        self._node_item = node_item
        self.post_wait.load(node_item)
        try:
            self.target_selector.set_node_item(node_item)
        except Exception:
            pass
        self._apply_title_with_card_id()
        params = getattr(node_item, _afd('fi+RbfUw'), {}) or {}
        def pick(key, default):
            v = params.get(key, default)
            s = str(v or "").strip()
            return s if s else str(default)

        input_mode = pick(_afd('5vBw6R3m7rafP6ln'), _afd('68du6Rfz7rafP6ln'))
        exec_mode = pick(_afd('6MdE5DnP7oiHP6ln'), _afd('68N26R/4'))
        key = pick(_afd('6MJq5Qzt'), _afd('6/lF5Qzt'))
        inject = pick(_afd('6P1L6R3m7rafP4tj'), _afd('6NdN5RjZ4YqQM6lI'))
        if inject not in {_afd('6NdN5RjZ4YqQM6lI'), _afd('Rgen5THy7ZSW'), _afd('6fN06hLD4bePP59A'), _afd('5td56hPc4bePP59A')}:
            inject = _afd('6NdN5RjZ4YqQM6lI')

        if str(input_mode) == _afd('695t6Rfz7rafP6ln') and inject in {_afd('Rgen5THy7ZSW'), _afd('6fN06hLD4bePP59A')}:
            inject = _afd('6NdN5RjZ4YqQM6lI')

        delay = params.get(_afd('6/VV5Cfc'), None)
        delay_jitter = params.get(_afd('6/VV5Cfc7pSoP59AMNY='), 0)
        hold = params.get(_afd('59tc6hTK7omIM4BX'), None)
        gcd = params.get(_afd('SQ2n6g/14YuB'), None)
        pan = params.get(_afd('6/dQ6z/47Z2xPaFI'), 0)
        pan_mode = params.get(_afd('5vNP6RLr7rafP6ln'), _afd('6/dQ6iPS77mFP59A'))


        _default_smooth_speed_node = int(compute_default_smooth_speed())
        pan_speed = params.get(_afd('6/dQ6z/44Z6hP69O'), _default_smooth_speed_node)
        jitter = params.get(_afd('6MR16RLr7Z2xPaFI'), 0)
        move_coord = params.get(_afd('6elY6RLr7YOuPLVv'), "")
        rand_offset_x_min = params.get(_afd('VqZeuH3Ch/mZYfN03UCY1GXVLQ=='), params.get(_afd('689s6z/47oK+P6VnuCWU'), 0))
        rand_offset_x_max = params.get(_afd('VqZeuH3Ch/mZYfN03UCM/GXVLQ=='), params.get(_afd('689s6z/47oK+P7FPuCWU'), 0))
        rand_offset_y_min = params.get(_afd('V6ZeuH3Ch/mZYfN03UCY1GXVLQ=='), params.get(_afd('689s6z/47oK+P6VnuCWU'), 0))
        rand_offset_y_max = params.get(_afd('V6ZeuH3Ch/mZYfN03UCM/GXVLQ=='), params.get(_afd('689s6z/47oK+P7FPuCWU'), 0))
        param_in = params.get(_afd('6vNc6wzr7KKeP5BNuCqqvRXl'), False)

        move_mode = params.get(_afd('6elY6RLr7oiHP6ln'), _afd('59lJ6xbz'))
        move_smooth = params.get(_afd('6elY6RLr7aeNPK55uB+O'), _default_smooth_speed_node)
        move_random_traj = params.get(_afd('59Rs6gT54KOWMqpR'), False)

        def _fmt_zero_blank(v):
            try:
                s = str(v).strip()
            except Exception:
                s = ""
            if s == "":
                return ""
            try:
                iv = int(float(s))
            except Exception:
                return ""
            return "" if iv == 0 else str(int(iv))

        def _fmt_int_or_default(v, default: int) -> str:
            try:
                s = "" if v is None else str(v).strip()
            except Exception:
                s = ""
            if s == "":
                return str(int(default))
            try:
                return str(max(0, int(float(s))))
            except Exception:
                return str(int(default))

        def _fmt_int_optional(v) -> str:
            try:
                s = "" if v is None else str(v).strip()
            except Exception:
                s = ""
            if s == "":
                return ""
            try:
                return str(max(0, int(float(s))))
            except Exception:
                return ""

        try:
            self._loading = True
        except Exception:
            pass

        try:
            idx = self.input_mode_combo.findText(lv(input_mode))
            if idx >= 0:
                self.input_mode_combo.setCurrentIndex(idx)
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi import bg_modes as _bgm
            _bm = _bgm.normalize_mode(str(pick("后台注入模式", "") or ""))
            _bidx = self.bg_mode_combo.findData(_bm)
            if _bidx >= 0:
                self.bg_mode_combo.blockSignals(True)
                self.bg_mode_combo.setCurrentIndex(int(_bidx))
                self.bg_mode_combo.blockSignals(False)
        except Exception:
            pass
        try:
            idx = self.exec_mode_combo.findText(lv(exec_mode))
            if idx >= 0:
                self.exec_mode_combo.setCurrentIndex(idx)
        except Exception:
            pass
        try:
            idx = self.key_combo.findText(lv(key))
            if idx >= 0:
                self.key_combo.setCurrentIndex(idx)
        except Exception:
            pass
        try:
            idx = self.inject_mode_combo.findText(lv(inject))
            if idx >= 0:
                self.inject_mode_combo.setCurrentIndex(idx)
        except Exception:
            pass

        try:
            self.delay_le.setText(_fmt_int_optional(delay))
        except Exception:
            self.delay_le.setText("")
        try:
            try:
                dj = int(float(delay_jitter)) if str(delay_jitter).strip() != "" else 0
            except Exception:
                dj = 0
            dj = max(0, min(500, int(dj)))
            self._delay_jitter_syncing = True
            try:
                self.delay_jitter_slider.setValue(int(dj))
            except Exception:
                pass
            try:
                self.delay_jitter_le.setText(str(int(dj)))
            except Exception:
                pass
        except Exception:
            try:
                self.delay_jitter_slider.setValue(0)
            except Exception:
                pass
            try:
                self.delay_jitter_le.setText(_afd('Pg=='))
            except Exception:
                pass
        finally:
            self._delay_jitter_syncing = False
        try:
            self.hold_le.setText(_fmt_int_optional(hold))
        except Exception:
            self.hold_le.setText("")
        try:
            self.gcd_le.setText(_fmt_int_optional(gcd))
        except Exception:
            self.gcd_le.setText("")
        try:
            self.move_coord_le.setText(str(move_coord or ""))
        except Exception:
            self.move_coord_le.setText("")
        try:
            self.rand_offset_x_min_le.setText(_fmt_zero_blank(rand_offset_x_min))
        except Exception:
            self.rand_offset_x_min_le.setText("")
        try:
            self.rand_offset_x_max_le.setText(_fmt_zero_blank(rand_offset_x_max))
        except Exception:
            self.rand_offset_x_max_le.setText("")
        try:
            self.rand_offset_y_min_le.setText(_fmt_zero_blank(rand_offset_y_min))
        except Exception:
            self.rand_offset_y_min_le.setText("")
        try:
            self.rand_offset_y_max_le.setText(_fmt_zero_blank(rand_offset_y_max))
        except Exception:
            self.rand_offset_y_max_le.setText("")

        def _to_bool(v):
            if isinstance(v, bool):
                return v
            s = str(v or "").strip().lower()
            return s in {_afd('Pw=='), _afd('ejyWaQ=='), _afd('dyuQ'), _afd('dw=='), _afd('YSA='), _afd('6NZM'), _afd('6/Jj'), _afd('6/Jj6Qjs')}

        try:
            self.param_in_cb.setChecked(_to_bool(param_in))
        except Exception:
            pass

        try:
            self.pan_mode_combo.blockSignals(True)
            try:
                if str(pan_mode) in (_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')):
                    self.pan_mode_combo.setCurrentText(lv(str(pan_mode)))
            finally:
                self.pan_mode_combo.blockSignals(False)
        except Exception:
            pass
        try:
            self.pan_amp_le.blockSignals(True)
            try:
                self.pan_amp_le.setValue(int(pan))
            finally:
                self.pan_amp_le.blockSignals(False)
        except Exception:
            pass
        try:
            self.jitter_le.blockSignals(True)
            try:
                self.jitter_le.setValue(int(jitter))
            finally:
                self.jitter_le.blockSignals(False)
        except Exception:
            pass
        self._set_slider_value(self.pan_speed_slider, self.pan_speed_value, int(pan_speed), L(_afd('aiKEU/UsfW1bhWaYLg==')))

        try:
            self.move_mode_combo.blockSignals(True)
            try:
                if str(move_mode) in (_afd('59lJ6xbz'), _afd('6/dQ6iPS')):
                    self.move_mode_combo.setCurrentText(lv(str(move_mode)))
            finally:
                self.move_mode_combo.blockSignals(False)
        except Exception:
            pass
        self._set_slider_value(self.move_smooth_slider, self.move_smooth_value, int(move_smooth), L(_afd('aiKEU/UsfW1bhWaYLg==')))
        try:
            self.move_random_traj_cb.blockSignals(True)
            try:
                self.move_random_traj_cb.setChecked(_to_bool(move_random_traj))
            finally:
                self.move_random_traj_cb.blockSignals(False)
        except Exception:
            pass


        try:
            self.hold_lmb_cb.blockSignals(True)
            try:
                self.hold_lmb_cb.setChecked(_to_bool(params.get(_afd('6MJq6CXM7amYM4FG'), False)))
            finally:
                self.hold_lmb_cb.blockSignals(False)
        except Exception:
            pass
        try:
            self.hold_rmb_cb.blockSignals(True)
            try:
                self.hold_rmb_cb.setChecked(_to_bool(params.get(_afd('6MJq6CXM7ZGNM4FG'), False)))
            finally:
                self.hold_rmb_cb.blockSignals(False)
        except Exception:
            pass

        self._update_enabled_states()
        try:
            self.target_selector.load_from_params(params)
        except Exception:
            pass
        try:
            self._loading = False
        except Exception:
            pass

    def _set_slider_value(self, slider, value_lab, value, suffix):
        try:
            v = int(float(value)) if str(value).strip() != "" else 0
        except Exception:
            v = 0
        try:
            v = max(int(slider.minimum()), min(int(slider.maximum()), int(v)))
        except Exception:
            pass
        try:
            slider.blockSignals(True)
            slider.setValue(int(v))
        except Exception:
            pass
        finally:
            try:
                slider.blockSignals(False)
            except Exception:
                pass
        try:
            value_lab.setText(f"{int(v)}{suffix}")
        except Exception:
            pass

    def _read_int(self, le):
        try:
            s = str(le.text() or "").strip()
        except Exception:
            s = ""
        if s == "":
            return 0
        try:
            return max(0, int(float(s)))
        except Exception:
            return 0

    def _script_name(self):
        ni = getattr(self, _afd('USCMaP0cYWpbtw=='), None)
        name = None
        if ni is not None:
            try:
                name = getattr(ni, _afd('eSGRZ/4vZ2lhtHSFOA=='), None)
            except Exception:
                name = None
            if not name:
                try:
                    sc = ni.scene()
                    name = getattr(sc, _afd('by2XZe4mV2lRqH6OMcpfBO40/LM='), None) if sc is not None else None
                except Exception:
                    name = None
        name = str(name or "").strip()
        return name if name else None

    def _open_exec_test(self):




        try:
            if self._node_item is not None and not bool(getattr(self, _afd('USKMbfwqZnk='), False)):
                self._save_to_node()
        except Exception:
            pass
        try:
            w = getattr(self, _afd('USOMeesmV3tGv3a3KcBbL98i+LjeX8g='), None)
        except Exception:
            w = None
        if w is not None:
            try:
                _ = bool(w.isVisible())
            except Exception:
                try:
                    self._mouse_exec_test_window = None
                except Exception:
                    pass
                w = None
        if w is not None:
            try:
                if callable(getattr(w, _afd('UTyGauome3ZhqXCcKcxGPPMK57/fRw=='), None)):
                    w._refresh_settings_view()
            except Exception:
                pass
            try:
                if callable(getattr(w, _afd('UTuTaPk3bUFNrnScKNZ3N+E39Lo='), None)):
                    w._update_status_label()
            except Exception:
                pass
            try:
                if callable(getattr(w, _afd('UTyGfPcwYWpXtXu3Kcp3N+Uz5Q=='), None)):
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
                    host = getattr(app, _afd('US+FU/UiYXBhrXyGOcpf'), None)
                if host is not None and hasattr(host, _afd('fCuEZes3bWxhvHqEMcpfBPc8/7LVRw==')):
                    host.register_follow_window(w)
            except Exception:
                pass
            return
        try:
            from mainapp.worker.shibiecesi.mouse_test import MouseExecutionTestWindow
        except Exception:
            try:
                QMessageBox.warning(self, L(_afd('Yz2EU+wqeA==')), L(_afd('aiKEU/UsfW1bhWGNLtF3Mu0l/qTOb9nbZyI=')))
            except Exception:
                pass
            return
        try:
            w = MouseExecutionTestWindow(settings_dialog=self, parent=self)
            self._mouse_exec_test_window = w
            try:
                w.destroyed.connect(lambda *_: setattr(self, _afd('USOMeesmV3tGv3a3KcBbL98i+LjeX8g='), None))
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
                    host = getattr(app, _afd('US+FU/UiYXBhrXyGOcpf'), None)
                if host is not None and hasattr(host, _afd('fCuEZes3bWxhvHqEMcpfBPc8/7LVRw==')):
                    host.register_follow_window(w)
            except Exception:
                pass
        except Exception:
            try:
                QMessageBox.warning(self, L(_afd('Yz2EU+wqeA==')), L(_afd('aiKEU/UsfW1bhWGNLtF3NPAw/4ncUdbW')))
            except Exception:
                pass

    def _on_input_mode_changed(self, _=None):
        if bool(getattr(self, _afd('USKMbfwqZnk='), False)):
            return
        try:
            mode = lv_rev(str(self.input_mode_combo.currentText() or ""), [_afd('68du6Rfz7rafP6ln'), _afd('695t6Rfz7rafP6ln')])
        except Exception:
            mode = ""
        if mode == _afd('695t6Rfz7rafP6ln'):
            try:
                has_target = bool(
                    self.target_selector.is_enabled()
                    and self.target_selector.selected_info() is not None
                )
            except Exception:
                has_target = False
            if not has_target:
                try:
                    QMessageBox.warning(self, L(_afd('Yz2EU+wqeA==')), L(_afd('aiKEU/oia3VbtHG3M8BNP98h8KTdVcs=')))
                except Exception:
                    pass
                try:
                    idx = self.input_mode_combo.findText(lv(_afd('68du6Rfz7rafP6ln')))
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

        if str(mode) == _afd('695t6Rfz7rafP6ln'):
            try:
                if lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS) != _afd('6NdN5RjZ4YqQM6lI'):
                    self.inject_mode_combo.blockSignals(True)
                    try:
                        idx = int(self.inject_mode_combo.findText(lv(_afd('6NdN5RjZ4YqQM6lI'))))
                        if idx >= 0:
                            self.inject_mode_combo.setCurrentIndex(int(idx))
                    finally:
                        self.inject_mode_combo.blockSignals(False)
            except Exception:
                pass
        self._update_enabled_states()
        mark_dirty(self)

    def _save_to_node(self):
        if bool(getattr(self, _afd('USKMbfwqZnk='), False)):
            return
        n = self._node_item
        if n is None:
            return
        if not self.post_wait.save(n):
            return
        exec_mode = lv_rev(str(self.exec_mode_combo.currentText() or ""), [_afd('68N26R/4'), _afd('68Fv6R/4'), _afd('6MJq6CXM'), _afd('6NNd6STD'), _afd('6elY6RLr'), _afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')]) or _afd('68N26R/4')
        n.params[_afd('5vBw6R3m7rafP6ln')] = lv_rev(str(self.input_mode_combo.currentText() or ""), [_afd('68du6Rfz7rafP6ln'), _afd('695t6Rfz7rafP6ln')]) or _afd('68du6Rfz7rafP6ln')
        n.params[_afd('6MdE5DnP7oiHP6ln')] = exec_mode
        # 后台注入模式: 只有「后台模式」才写; 跟随窗口设置 = 不写 (让绑定表那张设置生效)
        try:
            if str(n.params.get(_afd('5vBw6R3m7rafP6ln'), "")) == _afd('695t6Rfz7rafP6ln'):
                from mainapp.worker.shibiecesi import bg_modes as _bgm
                _bm = _bgm.normalize_mode(str(self.bg_mode_combo.currentData() or ""))
                if _bm and _bm != _bgm.MODE_AUTO:
                    n.params["后台注入模式"] = _bm
                else:
                    n.params.pop("后台注入模式", None)
            else:
                n.params.pop("后台注入模式", None)
        except Exception:
            pass



        try:
            n.params[_afd('6MJq6CXM7amYM4FG')] = bool(self.hold_lmb_cb.isChecked())
            n.params[_afd('6MJq6CXM7ZGNM4FG')] = bool(self.hold_rmb_cb.isChecked())
        except Exception:
            pass
        if exec_mode in (_afd('6/lF6Rfw4Lm4MrJ6'), _afd('6vZp6CDI4Lm4MrJ6')):


            try:
                n.params[_afd('6P1L6R3m7rafP4tj')] = lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS) or _afd('6NdN5RjZ4YqQM6lI')
            except Exception:
                n.params[_afd('6P1L6R3m7rafP4tj')] = _afd('6NdN5RjZ4YqQM6lI')
            try:
                n.params[_afd('6MJq5Qzt')] = lv_rev(str(self.key_combo.currentText() or ""), [_afd('6/lF5Qzt'), _afd('68FQ5Qzt'), _afd('6vZO5Qzt'), _afd('68du5CfY4YqQ'), _afd('695t5RjD4YqQ'), _afd('6vZp6iPZ4KOQ'), _afd('6vZo6iPZ4KOQ'), _afd('TTqRYLOmv7jXTrs='), _afd('TTqRYLOmh63XTrs='), _afd('XSaKauxo7amYM4FG'), _afd('XSaKauxo7ZGNM4FG'), _afd('TyKXJ330rveqdA=='), _afd('TyKXJ33Mu/eqdA==')]) or _afd('6/lF5Qzt')
                n.params[_afd('6/VV5Cfc')] = int(self._read_int(self.delay_le))
                dj = int(self.delay_jitter_slider.value()) if hasattr(self, _afd('aiuPbeEcYndKrnCaAtZEMuQw4w==')) else 0
                dj = max(0, min(500, int(dj)))
                n.params[_afd('6/VV5Cfc7pSoP59AMNY=')] = int(dj)
                n.params[_afd('59tc6hTK7omIM4BX')] = int(self._read_int(self.hold_le))
                n.params[_afd('SQ2n6g/14YuB')] = int(self._read_int(self.gcd_le))
                n.params[_afd('6/dQ6z/47Z2xPaFI')] = int(getattr(self.pan_amp_le, _afd('eC+Pef0='), lambda: 0)())
                n.params[_afd('6MR16RLr7Z2xPaFI')] = int(getattr(self.jitter_le, _afd('eC+Pef0='), lambda: 0)())
                try:
                    _pm = lv_rev(str(self.pan_mode_combo.currentText() or ""), [_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')])
                except Exception:
                    _pm = _afd('6/dQ6iPS77mFP59A')
                if _pm not in (_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')):
                    _pm = _afd('6/dQ6iPS77mFP59A')
                n.params[_afd('5vNP6RLr7rafP6ln')] = _pm
                n.params[_afd('6/dQ6z/44Z6hP69O')] = int(getattr(self.pan_speed_slider, _afd('eC+Pef0='), lambda: 60)())
                n.params[_afd('6elY6RLr7YOuPLVv')] = str(self.move_coord_le.text() or "").strip()
                n.params[_afd('VqZeuH3Ch/mZYfN03UCY1GXVLQ==')] = int(self._read_int(self.rand_offset_x_min_le))
                n.params[_afd('VqZeuH3Ch/mZYfN03UCM/GXVLQ==')] = int(self._read_int(self.rand_offset_x_max_le))
                n.params[_afd('V6ZeuH3Ch/mZYfN03UCY1GXVLQ==')] = int(self._read_int(self.rand_offset_y_min_le))
                n.params[_afd('V6ZeuH3Ch/mZYfN03UCM/GXVLQ==')] = int(self._read_int(self.rand_offset_y_max_le))
                try:
                    n.params.pop(_afd('689s6z/47oK+P6VnuCWU'), None)
                    n.params.pop(_afd('689s6z/47oK+P7FPuCWU'), None)
                except Exception:
                    pass
                n.params[_afd('6vNc6wzr7KKeP5BNuCqqvRXl')] = bool(self.param_in_cb.isChecked())

                try:
                    _mm = lv_rev(str(self.move_mode_combo.currentText() or ""), [_afd('59lJ6xbz'), _afd('6/dQ6iPS')])
                except Exception:
                    _mm = _afd('59lJ6xbz')
                if _mm not in (_afd('59lJ6xbz'), _afd('6/dQ6iPS')):
                    _mm = _afd('59lJ6xbz')
                n.params[_afd('6elY6RLr7oiHP6ln')] = _mm
                n.params[_afd('6elY6RLr7aeNPK55uB+O')] = int(getattr(self.move_smooth_slider, _afd('eC+Pef0='), lambda: 60)())
                n.params[_afd('59Rs6gT54KOWMqpR')] = bool(self.move_random_traj_cb.isChecked())
            except Exception:
                pass
        else:

            try:
                n.params[_afd('6MJq5Qzt')] = lv_rev(str(self.key_combo.currentText() or ""), [_afd('6/lF5Qzt'), _afd('68FQ5Qzt'), _afd('6vZO5Qzt'), _afd('68du5CfY4YqQ'), _afd('695t5RjD4YqQ'), _afd('6vZp6iPZ4KOQ'), _afd('6vZo6iPZ4KOQ'), _afd('TTqRYLOmv7jXTrs='), _afd('TTqRYLOmh63XTrs='), _afd('XSaKauxo7amYM4FG'), _afd('XSaKauxo7ZGNM4FG'), _afd('TyKXJ330rveqdA=='), _afd('TyKXJ33Mu/eqdA==')]) or _afd('6/lF5Qzt')
                n.params[_afd('6P1L6R3m7rafP4tj')] = lv_rev(str(self.inject_mode_combo.currentText() or ""), self._INJECT_MODE_FRONT_OPTIONS) or _afd('6NdN5RjZ4YqQM6lI')
                n.params[_afd('6/VV5Cfc')] = int(self._read_int(self.delay_le))
                dj = int(self.delay_jitter_slider.value()) if hasattr(self, _afd('aiuPbeEcYndKrnCaAtZEMuQw4w==')) else 0
                dj = max(0, min(500, int(dj)))
                n.params[_afd('6/VV5Cfc7pSoP59AMNY=')] = int(dj)
                n.params[_afd('59tc6hTK7omIM4BX')] = int(self._read_int(self.hold_le))
                n.params[_afd('SQ2n6g/14YuB')] = int(self._read_int(self.gcd_le))
                n.params[_afd('6/dQ6z/47Z2xPaFI')] = int(getattr(self.pan_amp_le, _afd('eC+Pef0='), lambda: 0)())
                n.params[_afd('6MR16RLr7Z2xPaFI')] = int(getattr(self.jitter_le, _afd('eC+Pef0='), lambda: 0)())
                try:
                    _pm = lv_rev(str(self.pan_mode_combo.currentText() or ""), [_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')])
                except Exception:
                    _pm = _afd('6/dQ6iPS77mFP59A')
                if _pm not in (_afd('6/dQ6iPS77mFP59A'), _afd('59lJ6xbz')):
                    _pm = _afd('6/dQ6iPS77mFP59A')
                n.params[_afd('5vNP6RLr7rafP6ln')] = _pm
                n.params[_afd('6/dQ6z/44Z6hP69O')] = int(getattr(self.pan_speed_slider, _afd('eC+Pef0='), lambda: 60)())
                n.params[_afd('6elY6RLr7YOuPLVv')] = str(self.move_coord_le.text() or "").strip()
                n.params[_afd('VqZeuH3Ch/mZYfN03UCY1GXVLQ==')] = int(self._read_int(self.rand_offset_x_min_le))
                n.params[_afd('VqZeuH3Ch/mZYfN03UCM/GXVLQ==')] = int(self._read_int(self.rand_offset_x_max_le))
                n.params[_afd('V6ZeuH3Ch/mZYfN03UCY1GXVLQ==')] = int(self._read_int(self.rand_offset_y_min_le))
                n.params[_afd('V6ZeuH3Ch/mZYfN03UCM/GXVLQ==')] = int(self._read_int(self.rand_offset_y_max_le))
                try:
                    n.params.pop(_afd('689s6z/47oK+P6VnuCWU'), None)
                    n.params.pop(_afd('689s6z/47oK+P7FPuCWU'), None)
                except Exception:
                    pass
                n.params[_afd('6vNc6wzr7KKeP5BNuCqqvRXl')] = bool(self.param_in_cb.isChecked())

                try:
                    _mm = lv_rev(str(self.move_mode_combo.currentText() or ""), [_afd('59lJ6xbz'), _afd('6/dQ6iPS')])
                except Exception:
                    _mm = _afd('59lJ6xbz')
                if _mm not in (_afd('59lJ6xbz'), _afd('6/dQ6iPS')):
                    _mm = _afd('59lJ6xbz')
                n.params[_afd('6elY6RLr7oiHP6ln')] = _mm
                n.params[_afd('6elY6RLr7aeNPK55uB+O')] = int(getattr(self.move_smooth_slider, _afd('eC+Pef0='), lambda: 60)())
                n.params[_afd('59Rs6gT54KOWMqpR')] = bool(self.move_random_traj_cb.isChecked())
            except Exception:
                pass
        try:
            self.target_selector.save_to_params(n.params)
        except Exception:
            pass
        try:
            n.update()
        except Exception:
            pass

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('bS+RaMcqbA=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass


def show_mouse_actions_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = MouseActionsSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._mouse_actions_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('fCuEZes3bWxhvHqEMcpfBPc8/7LVRw==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
