import base64 as _afb
_afk = b'\xfd2|l\x1d\x0c?-\x03q%\xf1\xbe\xfb\xe79%\x1f\xab$\xd3BO\xe0'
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
from PySide6.QtGui import QColor, QFont, QImage, QPalette, QPainter, QPolygon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QGraphicsOpacityEffect,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
    QWidget,
)


_GLOBAL_OCR_ENGINE = None
_x9694 = None
_x2f3b = False


def _load_ocr_engine_unsafe():
    



    try:
        import sys
        from pathlib import Path

        base_dir = Path(__file__).resolve().parents[1]
        rapidocr_py = base_dir / _afd('sVse') / _afd('r1MMBXlDfH8uQgvFkM4=') / _afd('jUsIBHJi')
        if rapidocr_py.exists():
            rapidocr_py_str = str(rapidocr_py)
            if rapidocr_py_str not in sys.path:
                sys.path.insert(0, rapidocr_py_str)
    except Exception:
        pass

    try:
        from rapidocr import RapidOCR
    except Exception as e:
        raise RuntimeError(
            L(_afd('mV4bM3JvTXJqHFWezI+4X0R2x0G3'))
        ) from e

    try:
        engine = RapidOCR(
            params={
                _afd('ul4TDnxgEVhwFHqS0og='): False,
                _afd('ul4TDnxgEUBiCXqC15+CZkl6xQ=='): 1280,
                _afd('ul4TDnxgEUFsFnqd242CVQ=='): _afd('ilMOAnRiWA=='),
            }
        )
    except Exception as e:
        raise RuntimeError(
            L(_afd('mV4bM3JvTXJqH0yF4Z2GUEl6zw=='))
        ) from e
    return engine


def preload_ocr_engine_global() -> bool:
    




    global _GLOBAL_OCR_ENGINE, _x9694
    if _GLOBAL_OCR_ENGINE is not None:
        return True
    if _x9694 is None:
        try:
            import threading
            _x9694 = threading.Lock()
        except Exception:
            _x9694 = None
    lock = _x9694
    if lock is not None:
        try:
            lock.__enter__()
        except Exception:
            pass
    try:
        if _GLOBAL_OCR_ENGINE is not None:
            return True
        try:
            engine = _load_ocr_engine_unsafe()
            _GLOBAL_OCR_ENGINE = engine
            return True
        except Exception:
            return False
    finally:
        if lock is not None:
            try:
                lock.__exit__(None, None, None)
            except Exception:
                pass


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


class OcrRecognitionSettingsDialog(QDialog):
    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self._pick_session = None
        self._ocr_engine = None
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None

        self._base_title = L(_afd('mV4bM3JvTXJ3GFGd2w=='))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        content_w = 360


        target_group = QGroupBox(L(_afd('mV4bM2ltTUpmBXqG15WDVlI=')))
        try:
            target_group.setFixedWidth(content_w + 16)
        except Exception:
            pass
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 8, 8, 8)
        target_layout.setSpacing(6)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=[_afd('FZ36iZWn16GAlL5F'), _afd('FZ36iZWn2buEl7ld')],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.range_edit,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group)

        group = QGroupBox(L(_afd('mV4bM29pXHJwFFGF15WASg==')))
        group_layout = QVBoxLayout()
        group_layout.setContentsMargins(8, 8, 8, 8)
        group_layout.setSpacing(8)

        pair_row = QHBoxLayout()
        pair_row.setContentsMargins(0, 0, 0, 0)
        pair_row.setSpacing(10)

        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(6)

        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(0, 0, 0, 0)
        mode_row.setSpacing(6)
        mode_lab = QLabel(L(_afd('mV4bM29pXHJuHkGU')))
        mode_lab.setFixedWidth(60)
        self.rec_mode_combo = _ArrowComboBox()
        self.rec_mode_combo.addItems([lv(x) for x in [_afd('GLvxiZK82YWilJl+'), _afd('GKLyiZK82YWilJl+')]])
        self.rec_mode_combo.setFixedWidth(130)
        mode_row.addWidget(mode_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        mode_row.addWidget(self.rec_mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        mode_row.addStretch(1)
        left_col.addLayout(mode_row)

        type_row = QHBoxLayout()
        type_row.setContentsMargins(0, 0, 0, 0)
        type_row.setSpacing(6)
        type_lab = QLabel(L(_afd('mV4bM3JvTXJsAXqc0Z+C')))
        type_lab.setFixedWidth(60)
        self.op_mode_combo = _ArrowComboBox()
        self.op_mode_combo.addItems([lv(x) for x in [_afd('GLrYiouh2JaQl7tt'), _afd('G73siZKa2buElIhm')]])
        self.op_mode_combo.setFixedWidth(130)
        type_row.addWidget(type_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        type_row.addWidget(self.op_mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        type_row.addStretch(1)
        left_col.addLayout(type_row)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(6)
        self.btn_recognize = QPushButton(L(_afd('mV4bM3JvTXJhHl2uzZ6LXEZr')))
        self.btn_recognize_test = QPushButton(L(_afd('mV4bM29pXEJkH0yL26STXFZr')))
        self.btn_recognize_test.setFixedWidth(72)
        try:
            rf = QFont()
            rf.setFamily(_afd('sFsfHnJ/UEt3UXyQ9p6O'))
            rf.setPointSize(12)
            rf.setBold(True)
            self.btn_recognize.setFont(rf)
        except Exception:
            pass
        right_col.addWidget(self.btn_recognize, 0, Qt.AlignLeft | Qt.AlignTop)

        self._btn_recognize_opacity = None
        try:
            self._btn_recognize_opacity = QGraphicsOpacityEffect(self.btn_recognize)
            self._btn_recognize_opacity.setOpacity(1.0)
            self.btn_recognize.setGraphicsEffect(self._btn_recognize_opacity)
        except Exception:
            self._btn_recognize_opacity = None

        pair_row.addLayout(left_col, 1)
        pair_row.addLayout(right_col, 0)
        pair_row.addStretch(1)
        group_layout.addLayout(pair_row)

        try:
            # 原来是 setFixedWidth —— 「框选识别」按钮挂上快捷键后缀以后文案会变宽
            # (框选识别（Ctrl+Shift+F12）), 固定宽会把它切掉。改成最小宽度: 短文案
            # 时窗口还是 392, 长了就跟着长 (fit_dialog_to_content 负责撑窗口)。
            group.setMinimumWidth(content_w + 16)
            self.setMinimumWidth(content_w + 32)
            self._design_content_w = int(content_w)
        except Exception:
            pass

        judge_row = QHBoxLayout()
        judge_row.setContentsMargins(0, 0, 0, 0)
        judge_row.setSpacing(6)
        judge_lab = QLabel(L(_afd('mV4bM3JvTXJpBEGW26SKVkF6')))
        judge_lab.setFixedWidth(60)
        self.judge_mode_combo = _ArrowComboBox()
        self.judge_mode_combo.addItems([lv(x) for x in [_afd('GL75iY2n'), _afd('Gp/1iKeC'), _afd('GJbbiKeC'), _afd('GILziKeC'), _afd('GJbbiKeC2ICKlZ9/'), _afd('GILziKeC2ICKlZ9/')]])
        self.judge_mode_combo.setFixedWidth(130)
        self.reverse_judge_cb = QCheckBox(L(_afd('mV4bM29pSUhxAkCu1I6DXkA=')))
        judge_row.addWidget(judge_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        judge_row.addWidget(self.judge_mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        judge_row.addWidget(self.reverse_judge_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        judge_row.addStretch(1)
        group_layout.addLayout(judge_row)

        range_row = QHBoxLayout()
        range_row.setContentsMargins(0, 0, 0, 0)
        range_row.setSpacing(6)
        range_lab = QLabel(L(_afd('mV4bM29pXHJxEEuW2w==')))
        range_lab.setFixedWidth(60)
        self.range_edit = QLineEdit()
        try:
            self.range_edit.setPlaceholderText(_afd('hR4FQGogVw=='))
        except Exception:
            pass
        try:
            self.range_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        range_row.addWidget(range_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        range_row.addWidget(self.range_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        range_row.addStretch(1)
        group_layout.addLayout(range_row)

        text_row = QHBoxLayout()
        text_row.setContentsMargins(0, 0, 0, 0)
        text_row.setSpacing(6)
        text_lab = QLabel(L(_afd('mV4bM3JvTXJxFEauyp6fTQ==')))
        text_lab.setFixedWidth(60)
        self.text_edit = QLineEdit()
        try:
            self.text_edit.setPlaceholderText(L(_afd('mV4bM3JvTXJxFEauyp6fTXpvww==')))
        except Exception:
            pass
        try:
            self.text_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        text_row.addWidget(text_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        text_row.addWidget(self.text_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        text_row.addStretch(1)
        group_layout.addLayout(text_row)

        group.setLayout(group_layout)
        root.addWidget(group)

        param_group = QGroupBox(L(_afd('mV4bM3JvTXJzEFeQ06SAS0pq2w==')))
        try:
            param_group.setFixedWidth(content_w + 16)
        except Exception:
            pass
        param_layout = QVBoxLayout()
        param_layout.setContentsMargins(8, 8, 8, 8)
        param_layout.setSpacing(6)

        self.use_param_cb = QCheckBox(L(_afd('mV4bM2h/WnJzEFeQ0w==')))
        param_layout.addWidget(self.use_param_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.param_transfer_cb = QCheckBox(L(_afd('mV4bM21tTUxuLlGD35WUX0Bt')))
        param_layout.addWidget(self.param_transfer_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.param_transfer_options = QWidget()
        opt_layout = QHBoxLayout()
        opt_layout.setContentsMargins(18, 0, 0, 0)
        opt_layout.setSpacing(10)
        self.param_out_rec_range_cb = QCheckBox(L(_afd('mV4bM29pXHJxEEuW2w==')))
        self.param_out_range_center_cb = QCheckBox(L(_afd('mV4bM3JvTXJxEEuW26SEXEtrzlY=')))
        self.param_out_result_text_cb = QCheckBox(L(_afd('mV4bM3JvTXJxFFaE0o+4TUBn3w==')))
        opt_layout.addWidget(self.param_out_rec_range_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addWidget(self.param_out_range_center_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addWidget(self.param_out_result_text_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addStretch(1)
        self.param_transfer_options.setLayout(opt_layout)
        self._param_transfer_options_opacity = None
        try:
            self._param_transfer_options_opacity = QGraphicsOpacityEffect(self.param_transfer_options)
            self._param_transfer_options_opacity.setOpacity(1.0)
            self.param_transfer_options.setGraphicsEffect(self._param_transfer_options_opacity)
        except Exception:
            self._param_transfer_options_opacity = None
        param_layout.addWidget(self.param_transfer_options, 0)

        param_group.setLayout(param_layout)
        root.addWidget(param_group)

        # ---- 正则点击: 识别命中后自动在结果中心点一下 (可选注入通道) ----------
        regex_group = QGroupBox(L('dlg_regex_click_group'))
        self.regex_group = regex_group
        try:
            regex_group.setFixedWidth(content_w + 16)
        except Exception:
            pass
        regex_layout = QVBoxLayout()
        regex_layout.setContentsMargins(8, 8, 8, 8)
        regex_layout.setSpacing(6)

        self.regex_click_cb = QCheckBox(L('dlg_regex_click'))
        try:
            self.regex_click_cb.setToolTip(L('dlg_regex_click_tip'))
        except Exception:
            pass
        regex_layout.addWidget(self.regex_click_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.regex_options = QWidget()
        regex_opt = QVBoxLayout()
        regex_opt.setContentsMargins(18, 0, 0, 0)
        regex_opt.setSpacing(6)
        regex_in_row = QHBoxLayout()
        regex_in_row.setContentsMargins(0, 0, 0, 0)
        regex_in_row.setSpacing(6)
        self.regex_in_lab = QLabel(L('dlg_key_input_mode'))
        self.regex_in_lab.setFixedWidth(60)
        self.regex_input_mode_combo = _ArrowComboBox()
        self.regex_input_mode_combo.addItems([lv(x) for x in ['前台模式', '后台模式']])
        self.regex_input_mode_combo.setFixedWidth(130)
        regex_in_row.addWidget(self.regex_in_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        regex_in_row.addWidget(self.regex_input_mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        regex_in_row.addStretch(1)
        regex_opt.addLayout(regex_in_row)
        regex_inj_row = QHBoxLayout()
        regex_inj_row.setContentsMargins(0, 0, 0, 0)
        regex_inj_row.setSpacing(6)
        self.regex_inject_lab = QLabel(L('dlg_key_inject_mode'))
        self.regex_inject_lab.setFixedWidth(60)
        self.regex_inject_combo = _ArrowComboBox()
        self.regex_inject_combo.addItems([lv(x) for x in ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']])
        self.regex_inject_combo.setFixedWidth(130)
        regex_inj_row.addWidget(self.regex_inject_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        regex_inj_row.addWidget(self.regex_inject_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        regex_inj_row.addStretch(1)
        regex_opt.addLayout(regex_inj_row)
        self.regex_options.setLayout(regex_opt)
        self._regex_options_opacity = None
        try:
            self._regex_options_opacity = QGraphicsOpacityEffect(self.regex_options)
            self._regex_options_opacity.setOpacity(1.0)
            self.regex_options.setGraphicsEffect(self._regex_options_opacity)
        except Exception:
            self._regex_options_opacity = None
        regex_layout.addWidget(self.regex_options, 0)

        regex_group.setLayout(regex_layout)
        root.addWidget(regex_group)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(6)
        bottom_row.addStretch(1)
        self.btn_apply = QPushButton(L(_afd('n0YSM3x8T0F6')))
        self.btn_apply.setFixedWidth(72)
        self.btn_close = QPushButton(L(_afd('n0YSM35gUF5m')))
        self.btn_close.setFixedWidth(72)
        bottom_row.addWidget(self.btn_recognize_test, 0, Qt.AlignRight | Qt.AlignVCenter)
        bottom_row.addWidget(self.btn_apply, 0, Qt.AlignRight | Qt.AlignVCenter)
        bottom_row.addWidget(self.btn_close, 0, Qt.AlignRight | Qt.AlignVCenter)
        root.addLayout(bottom_row)

        self.setLayout(root)

        self.btn_recognize.clicked.connect(self._on_recognize_clicked)
        self.btn_recognize_test.clicked.connect(self._on_recognize_test_clicked)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        self.btn_apply.clicked.connect(lambda: mark_clean(self))
        self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        self.btn_close.clicked.connect(self.close)
        self.op_mode_combo.currentTextChanged.connect(self._on_op_mode_changed)
        self.judge_mode_combo.currentTextChanged.connect(lambda _: mark_dirty(self))
        self.rec_mode_combo.currentTextChanged.connect(self._on_rec_mode_changed)
        self.range_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.text_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.reverse_judge_cb.toggled.connect(lambda _=False: mark_dirty(self))
        self.use_param_cb.toggled.connect(self._on_use_param_toggled)
        self.param_transfer_cb.toggled.connect(self._on_param_transfer_toggled)
        self.param_out_rec_range_cb.toggled.connect(lambda _=False: mark_dirty(self))
        self.param_out_range_center_cb.toggled.connect(lambda _=False: mark_dirty(self))
        self.param_out_result_text_cb.toggled.connect(lambda _=False: mark_dirty(self))
        self.regex_click_cb.toggled.connect(self._on_regex_click_toggled)
        self.regex_input_mode_combo.currentTextChanged.connect(
            lambda _=None: self._on_regex_input_mode_changed())
        self.regex_inject_combo.currentTextChanged.connect(lambda _=None: mark_dirty(self))

        if node_item is not None:
            self.set_node_item(node_item)
        self._request_theme_apply()
        self._schedule_ocr_warmup()

        self._range_opacity = None
        try:
            self._range_opacity = QGraphicsOpacityEffect(self.range_edit)
            self._range_opacity.setOpacity(1.0)
            self.range_edit.setGraphicsEffect(self._range_opacity)
        except Exception:
            self._range_opacity = None
        self._judge_mode_opacity = None
        try:
            self._judge_mode_opacity = QGraphicsOpacityEffect(self.judge_mode_combo)
            self._judge_mode_opacity.setOpacity(1.0)
            self.judge_mode_combo.setGraphicsEffect(self._judge_mode_opacity)
        except Exception:
            self._judge_mode_opacity = None
        self._reverse_judge_opacity = None
        try:
            self._reverse_judge_opacity = QGraphicsOpacityEffect(self.reverse_judge_cb)
            self._reverse_judge_opacity.setOpacity(1.0)
            self.reverse_judge_cb.setGraphicsEffect(self._reverse_judge_opacity)
        except Exception:
            self._reverse_judge_opacity = None
        self._text_opacity = None
        try:
            self._text_opacity = QGraphicsOpacityEffect(self.text_edit)
            self._text_opacity.setOpacity(1.0)
            self.text_edit.setGraphicsEffect(self._text_opacity)
        except Exception:
            self._text_opacity = None
        self._update_param_transfer_ui()
        self._update_range_input_ui()
        self._update_operation_mode_ui()
        self._update_regex_click_ui()
        setup_dialog_behavior(self, self._save_to_node)

        # 软件设置里的「识别卡片快捷键」—— 只在**本窗口打开期间**生效
        # (绑定跟着窗口开/关走, 见 mainapp/zujian/card_hotkeys.py)。
        try:
            from mainapp.zujian.card_hotkeys import bind_card_hotkeys
            from mainapp.zujian.hotkey_config import HK_CARD_OCR_RECT
            self._card_hotkey_binder = bind_card_hotkeys(
                self,
                ((HK_CARD_OCR_RECT, self._on_recognize_clicked),),
                # 「框选识别」按钮上直接显示配的键: 框选识别（F12）。
                ((HK_CARD_OCR_RECT, self._refresh_card_hotkey_labels),),
            )
        except Exception:
            self._card_hotkey_binder = None

    # ---- 正则点击 ---------------------------------------------------------
    def _regex_input_mode(self) -> str:
        try:
            return lv_rev(str(self.regex_input_mode_combo.currentText() or ""),
                          ['前台模式', '后台模式']) or '前台模式'
        except Exception:
            return '前台模式'

    def _regex_inject_mode(self) -> str:
        try:
            return lv_rev(str(self.regex_inject_combo.currentText() or ""),
                          ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']) or '普通键鼠'
        except Exception:
            return '普通键鼠'

    def _set_regex_inject_options_for_input_mode(self, input_mode: str):
        # 和键盘/鼠标卡片同一条规矩: 后台输入只走普通键鼠通道。
        options = (['普通键鼠'] if str(input_mode) == '后台模式'
                   else ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动'])
        try:
            cur = str(self.regex_inject_combo.currentText() or "")
        except Exception:
            cur = ""
        try:
            self.regex_inject_combo.blockSignals(True)
            try:
                self.regex_inject_combo.clear()
                self.regex_inject_combo.addItems([lv(x) for x in options])
                idx = self.regex_inject_combo.findText(cur)
                if idx < 0:
                    idx = self.regex_inject_combo.findText(lv('普通键鼠'))
                if idx < 0 and self.regex_inject_combo.count() > 0:
                    idx = 0
                if idx >= 0:
                    self.regex_inject_combo.setCurrentIndex(int(idx))
            finally:
                self.regex_inject_combo.blockSignals(False)
        except Exception:
            pass

    def _on_regex_input_mode_changed(self):
        self._set_regex_inject_options_for_input_mode(self._regex_input_mode())
        mark_dirty(self)

    def _on_regex_click_toggled(self, _checked=False):
        self._update_regex_click_ui()
        mark_dirty(self)

    def _update_regex_click_ui(self):
        try:
            enabled = bool(self.regex_click_cb.isChecked())
        except Exception:
            enabled = False
        self._set_regex_inject_options_for_input_mode(self._regex_input_mode())
        try:
            self.regex_options.setVisible(True)
            self.regex_options.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, '_regex_options_opacity', None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def set_node_item(self, node_item):
        self._node_item = node_item
        try:
            self.target_selector.set_node_item(node_item)
        except Exception:
            pass
        params = getattr(node_item, _afd('jVMODXB/'), {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('nlMOCEJlWw=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            op_mode = str(params.get(_afd('G6HxiKCQ2YWilJl+'), _afd('GLrYiouh2JaQl7tt')) or _afd('GLrYiouh2JaQl7tt'))
            idx = self.op_mode_combo.findText(lv(op_mode))
            if idx >= 0:
                self.op_mode_combo.setCurrentIndex(idx)

            judge_mode = str(params.get(_afd('GLrYiouh2YWilJl+'), _afd('Gp/1iKeC')) or _afd('Gp/1iKeC'))
            idx = self.judge_mode_combo.findText(lv(judge_mode))
            if idx >= 0:
                self.judge_mode_combo.setCurrentIndex(idx)

            rec_mode = str(params.get(_afd('FZ36iZWn2YWilJl+'), _afd('GLvxiZK82YWilJl+')) or _afd('GLvxiZK82YWilJl+'))
            idx = self.rec_mode_combo.findText(lv(rec_mode))
            if idx >= 0:
                self.rec_mode_combo.setCurrentIndex(idx)

            try:
                self.reverse_judge_cb.setChecked(bool(params.get(_afd('GL3xiY2d2qWnl7Nc'), False)))
            except Exception:
                pass
            try:
                self.use_param_cb.setChecked(bool(params.get(_afd('GY/Di4mk25GjlKBUW3Rl37Cv'), False)))
            except Exception:
                pass
            if bool(getattr(self, _afd('iEEZM21tTUxuLkaT'), None) and self.use_param_cb.isChecked()):
                try:
                    self.range_edit.setText("")
                except Exception:
                    pass
            else:
                try:
                    self.range_edit.setText(str(params.get(_afd('FZ36iZWn16GAlL5F'), "") or ""))
                except Exception:
                    pass
            try:
                self.text_edit.setText(str(params.get(_afd('FZ36iZWn2buEl7ld'), "") or ""))
            except Exception:
                pass
            try:
                self.param_transfer_cb.setChecked(bool(params.get(_afd('GL3+ioi825GjlKJL'), False)))
            except Exception:
                pass
            try:
                self.param_out_rec_range_cb.setChecked(bool(params.get(_afd('GY7chKOf14KFlK1aVndk3L6r'), False)))
            except Exception:
                pass
            try:
                self.param_out_range_center_cb.setChecked(bool(params.get(_afd('GY7chKOf16GAlL5FWkNK3Jqc'), False)))
            except Exception:
                pass
            try:
                self.param_out_result_text_cb.setChecked(bool(params.get(_afd('GY7chKOf2JaQl7ttWG1g37mz'), False)))
            except Exception:
                pass
            try:
                self.regex_click_cb.setChecked(bool(params.get('正则点击', False)))
            except Exception:
                pass
            try:
                _idx = self.regex_input_mode_combo.findText(
                    lv(str(params.get('正则点击输入模式', '前台模式') or '前台模式')))
                if _idx >= 0:
                    self.regex_input_mode_combo.setCurrentIndex(int(_idx))
            except Exception:
                pass
            try:
                self._set_regex_inject_options_for_input_mode(self._regex_input_mode())
                _idx = self.regex_inject_combo.findText(
                    lv(str(params.get('正则点击注入模型', '普通键鼠') or '普通键鼠')))
                if _idx >= 0:
                    self.regex_inject_combo.setCurrentIndex(int(_idx))
            except Exception:
                pass
            self._update_param_transfer_ui()
            self._update_range_input_ui()
            self._update_operation_mode_ui()
            self._update_regex_click_ui()
            try:
                self.target_selector.load_from_params(params)
            except Exception:
                pass
        finally:
            self._loading = False

    def _script_name(self):
        ni = getattr(self, _afd('olwTCHhTVllmHA=='), None)
        name = None
        if ni is not None:
            try:
                name = getattr(ni, _afd('il0OB3tgUFpcH0Sc2w=='), None)
            except Exception:
                name = None
            if not name:
                try:
                    sc = ni.scene()
                    name = getattr(sc, _afd('nFEIBWtpYFpsA06X0pSQZkt+xkE='), None) if sc is not None else None
                except Exception:
                    name = None
        name = str(name or "").strip()
        return name if name else None

    def _backend_get_bound_hwnd(self) -> int:

        try:
            return int(self.target_selector.bound_hwnd() or 0)
        except Exception:
            return 0

    def _has_position_data(self):
        
        try:
            if str(self.range_edit.text() or "").strip():
                return True
            if str(self.text_edit.text() or "").strip():
                return True
        except Exception:
            pass
        return False

    def _clear_position_controls(self):
        
        try:
            self.range_edit.setText("")
        except Exception:
            pass
        try:
            self.text_edit.setText("")
        except Exception:
            pass

    def _on_rec_mode_changed(self, _=None):
        if bool(getattr(self, _afd('ol4TDXllUUo='), False)):
            return
        try:
            mode = lv_rev(str(self.rec_mode_combo.currentText() or ""), [_afd('GLvxiZK82YWilJl+'), _afd('GKLyiZK82YWilJl+')])
        except Exception:
            mode = ""
        if mode == _afd('GKLyiZK82YWilJl+'):
            try:
                has_target = bool(
                    self.target_selector.is_enabled()
                    and self.target_selector.selected_info() is not None
                )
            except Exception:
                has_target = False
            if not has_target:
                try:
                    QMessageBox.warning(self, L(_afd('kEEbM2llTw==')), L(_afd('mV4bM29pXHJhEEaa25WDZkt6zkCMNi6SmlcI')))
                except Exception:
                    pass
                try:
                    idx = self.rec_mode_combo.findText(lv(_afd('GLvxiZK82YWilJl+')))
                except Exception:
                    idx = -1
                if idx >= 0:
                    try:
                        self.rec_mode_combo.blockSignals(True)
                        self.rec_mode_combo.setCurrentIndex(int(idx))
                    except Exception:
                        pass
                    finally:
                        try:
                            self.rec_mode_combo.blockSignals(False)
                        except Exception:
                            pass
                return
        mark_dirty(self)

    def _save_to_node(self):
        if bool(getattr(self, _afd('ol4TDXllUUo='), False)):
            return
        ni = getattr(self, _afd('olwTCHhTVllmHA=='), None)
        if ni is None:
            return
        params = getattr(ni, _afd('jVMODXB/'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
            params = ni.params

        try:
            params[_afd('G6HxiKCQ2YWilJl+')] = lv_rev(str(self.op_mode_combo.currentText() or ""), [_afd('GLrYiouh2JaQl7tt'), _afd('G73siZKa2buElIhm')]) or _afd('GLrYiouh2JaQl7tt')
        except Exception:
            pass
        try:
            params[_afd('GLrYiouh2YWilJl+')] = lv_rev(str(self.judge_mode_combo.currentText() or ""), [_afd('GL75iY2n'), _afd('Gp/1iKeC'), _afd('GJbbiKeC'), _afd('GILziKeC'), _afd('GJbbiKeC2ICKlZ9/'), _afd('GILziKeC2ICKlZ9/')]) or _afd('Gp/1iKeC')
        except Exception:
            pass
        try:
            params[_afd('GL3xiY2d2qWnl7Nc')] = bool(self.reverse_judge_cb.isChecked())
        except Exception:
            pass
        try:
            params[_afd('FZ36iZWn2YWilJl+')] = lv_rev(str(self.rec_mode_combo.currentText() or ""), [_afd('GLvxiZK82YWilJl+'), _afd('GKLyiZK82YWilJl+')]) or _afd('GLvxiZK82YWilJl+')
        except Exception:
            pass
        try:
            params[_afd('FZ36iZWn16GAlL5F')] = str(self.range_edit.text() or "")
        except Exception:
            pass
        try:
            mode = lv_rev(str(self.op_mode_combo.currentText() or ""), [_afd('GLrYiouh2JaQl7tt'), _afd('G73siZKa2buElIhm')])
            is_extract = mode in {_afd('G73siZKa2buElIhm'), _afd('G73siZKa2buEl7ld')}
        except Exception:
            is_extract = False
        try:
            params[_afd('FZ36iZWn2buEl7ld')] = "" if bool(is_extract) else str(self.text_edit.text() or "")
        except Exception:
            pass
        try:
            params[_afd('GY/Di4mk25GjlKBUW3Rl37Cv')] = bool(self.use_param_cb.isChecked())
        except Exception:
            pass
        try:
            params[_afd('GL3+ioi825GjlKJL')] = bool(self.param_transfer_cb.isChecked())
        except Exception:
            pass
        try:
            params[_afd('GY7chKOf14KFlK1aVndk3L6r')] = bool(self.param_out_rec_range_cb.isChecked())
        except Exception:
            pass
        try:
            params[_afd('GY7chKOf16GAlL5FWkNK3Jqc')] = bool(self.param_out_range_center_cb.isChecked())
        except Exception:
            pass
        try:
            params[_afd('GY7chKOf2JaQl7ttWG1g37mz')] = bool(self.param_out_result_text_cb.isChecked())
        except Exception:
            pass
        # 正则点击: 命中即在识别范围中心点一下 (执行侧走鼠标单击那条路)
        try:
            params['正则点击'] = bool(self.regex_click_cb.isChecked())
        except Exception:
            pass
        try:
            params['正则点击输入模式'] = self._regex_input_mode()
        except Exception:
            pass
        try:
            params['正则点击注入模型'] = self._regex_inject_mode()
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

    def _update_param_transfer_ui(self):
        try:
            enabled = bool(self.param_transfer_cb.isChecked())
        except Exception:
            enabled = False
        try:
            self.param_transfer_options.setVisible(True)
        except Exception:
            pass
        try:
            self.param_transfer_options.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('okIdHnxhYFlxEEuC2J6VZkpv3028LDy/kkIdD3R4Rg=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _update_range_input_ui(self):
        try:
            enabled = not bool(self.use_param_cb.isChecked())
        except Exception:
            enabled = True
        try:
            self.range_edit.setReadOnly(not bool(enabled))
            self.range_edit.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('okAdAnppYEJzEEaYyoI='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _update_operation_mode_ui(self):
        try:
            mode = lv_rev(str(self.op_mode_combo.currentText() or ""), [_afd('GLrYiouh2JaQl7tt'), _afd('G73siZKa2buElIhm')])
            is_extract = mode in {_afd('G73siZKa2buElIhm'), _afd('G73siZKa2buEl7ld')}
        except Exception:
            is_extract = False
        enabled = not bool(is_extract)
        try:
            self.judge_mode_combo.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            self.reverse_judge_cb.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('olgJCHppYEBsFUCu0YuGWkxr0g=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('okAZGnh+TEhcG1CV2Z64VlV+yE2nOw=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass
        try:
            self.text_edit.setEnabled(bool(enabled))
            if bool(is_extract):
                self.text_edit.setText("")
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('okYZFGlTUF1iEkyFxw=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _on_op_mode_changed(self, _=None):
        self._update_operation_mode_ui()
        mark_dirty(self)

    def _on_param_transfer_toggled(self, _checked=False):
        self._update_param_transfer_ui()
        mark_dirty(self)

    def _on_use_param_toggled(self, _checked=False):
        if bool(getattr(self, _afd('ol4TDXllUUo='), False)):
            self._update_range_input_ui()
            return
        self._loading = True
        try:
            try:
                if bool(self.use_param_cb.isChecked()):
                    self.range_edit.setText("")
            except Exception:
                pass
        finally:
            self._loading = False
        self._update_range_input_ui()
        mark_dirty(self)

    def _postprocess_ocr_texts(self, txt_list):
        try:
            parts = [str(t) for t in list(txt_list or [])]
        except Exception:
            parts = [str(txt_list)] if txt_list is not None else []

        normalized = []
        for s in parts:
            s = str(s or "")
            s = s.replace(_afd('HrL8'), _afd('3Q=='))
            s = s.replace(_afd('Eo7w'), _afd('0Q==')).replace(_afd('HrL+'), _afd('0w=='))
            s = s.strip()
            if not s:
                continue
            normalized.append(s)
        return normalized

    def _on_recognize_clicked(self):
        mark_dirty(self)
        self._start_pick_ocr_range()

    def _on_recognize_test_clicked(self):
        try:
            w = getattr(self, _afd('ol0fHkJ+Wk5sFkuYypKIV3przlenHTiJk1YTGw=='), None)
            if w is not None:
                try:
                    if callable(getattr(w, _afd('okAZCm9pTEVcAkCFypKJXlZA3U22NQ=='), None)):
                        w._refresh_settings_view()
                except Exception:
                    pass
                try:
                    if callable(getattr(w, _afd('okAZHHJ/VllqHkuuypS4VUB53w=='), None)):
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
                        host = getattr(app, _afd('olMaM3BtVkNcBkyf2pSQ'), None)
                    if host is not None and hasattr(host, _afd('j1cbBW54Wl9cF0qd0pSQZlJ2xUC8NQ==')):
                        host.register_follow_window(w)
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi.ocr_test import OcrRecognitionTestWindow
        except Exception:
            return
        try:
            w = OcrRecognitionTestWindow(settings_dialog=self, parent=self)
        except Exception:
            try:
                w = OcrRecognitionTestWindow(self, self)
            except Exception:
                return
        try:
            self._ocr_recognition_test_window = w
        except Exception:
            pass
        try:
            w.destroyed.connect(lambda *_: setattr(self, _afd('ol0fHkJ+Wk5sFkuYypKIV3przlenHTiJk1YTGw=='), None))
        except Exception:
            pass
        try:
            w.show()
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
            host = self.parentWidget()
            if host is None:
                app = QApplication.instance()
                host = getattr(app, _afd('olMaM3BtVkNcBkyf2pSQ'), None)
            if host is not None and hasattr(host, _afd('j1cbBW54Wl9cF0qd0pSQZlJ2xUC8NQ==')):
                host.register_follow_window(w)
        except Exception:
            pass

    def _on_apply_clicked(self):
        self._save_to_node()

    def _stop_pick_session(self):
        try:
            old = getattr(self, _afd('okIVD3ZTTEhwAkye0A=='), None)
            if old is None:
                return
            try:
                old.stop()
            except Exception:
                pass
        finally:
            try:
                self._pick_session = None
            except Exception:
                pass

    def _whole_client_range_text(self) -> str:
        """绑定窗口的整个客户区 -> "0,0,w,h"; 没绑定/拿不到就返回 ""。"""
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return ""
        cr = None
        try:
            from mainapp.quseqi.fangdaqi import _get_client_rect_screen
            cr = _get_client_rect_screen(int(hwnd))
        except Exception:
            cr = None
        if cr is None:
            return ""
        try:
            if cr.isEmpty():
                return ""
            return "0,0,{},{}".format(int(max(1, cr.width())), int(max(1, cr.height())))
        except Exception:
            return ""

    def _start_pick_ocr_range(self):
        self._stop_pick_session()
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return

        bound_hwnd = None
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd > 0:
            bound_hwnd = int(hwnd)

        def _on_picked(region):
            r = None
            img = None
            try:
                r = getattr(region, _afd('j1cfGA=='), None)
                img = getattr(region, _afd('lF8dC3g='), None)
            except Exception:
                r = None
                img = None

            _whole = ""
            if r is not None:
                # 只是点了一下(没拖动) -> 默认整个客户区, 不拿 1x1 的截图跑自动识别
                try:
                    if int(r.width()) <= 4 or int(r.height()) <= 4:
                        _whole = self._whole_client_range_text()
                except Exception:
                    _whole = ""
                try:
                    if _whole:
                        self.range_edit.setText(_whole)
                    else:
                        self.range_edit.setText(f"{r.x()},{r.y()},{r.width()},{r.height()}")
                except Exception:
                    pass
            if _whole:
                img = None

            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

            try:
                mode = lv_rev(str(self.op_mode_combo.currentText() or ""), [_afd('GLrYiouh2JaQl7tt'), _afd('G73siZKa2buElIhm')])
                is_extract = mode in {_afd('G73siZKa2buElIhm'), _afd('G73siZKa2buEl7ld')}
            except Exception:
                is_extract = False
            if bool(is_extract):
                return

            if img is not None and isinstance(img, QImage) and (not img.isNull()):
                self.setCursor(Qt.WaitCursor)
                try:
                    try:
                        self.btn_recognize.setEnabled(False)
                    except Exception:
                        pass
                    try:
                        eff = getattr(self, _afd('olAIAkJ+Wk5sFkuYxJ64VlV+yE2nOw=='), None)
                        if eff is not None:
                            eff.setOpacity(0.45)
                    except Exception:
                        pass
                    try:
                        QApplication.processEvents()
                    except Exception:
                        pass
                    text = self._run_ocr_on_qimage(img)
                    try:
                        self.text_edit.setText(text)
                    except Exception:
                        pass
                except Exception as e:
                    try:
                        QMessageBox.warning(self, L(_afd('mV4bM3JvTXJlEEyd258=')), f"\n{e}")
                    except Exception:
                        pass
                finally:
                    try:
                        self.unsetCursor()
                    except Exception:
                        pass
                    try:
                        self.btn_recognize.setEnabled(True)
                    except Exception:
                        pass
                    try:
                        eff = getattr(self, _afd('olAIAkJ+Wk5sFkuYxJ64VlV+yE2nOw=='), None)
                        if eff is not None:
                            eff.setOpacity(1.0)
                    except Exception:
                        pass

        def _on_canceled():
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        self._pick_session = start_screenshot_picker(
            on_picked=_on_picked,
            on_canceled=_on_canceled,
            magnifier_style=_afd('nkATH25kXkRx'),
            bound_hwnd=bound_hwnd,
        )

    def _ensure_ocr_engine(self):
        global _GLOBAL_OCR_ENGINE, _x9694
        if getattr(self, _afd('ol0fHkJpUUpqH0A='), None) is not None:
            return self._ocr_engine
        if _GLOBAL_OCR_ENGINE is not None:
            self._ocr_engine = _GLOBAL_OCR_ENGINE
            return self._ocr_engine

        if _x9694 is None:
            try:
                import threading

                _x9694 = threading.Lock()
            except Exception:
                _x9694 = None

        lock = _x9694
        if lock is not None:
            lock.__enter__()
        try:
            if _GLOBAL_OCR_ENGINE is not None:
                self._ocr_engine = _GLOBAL_OCR_ENGINE
                return self._ocr_engine

            engine = _load_ocr_engine_unsafe()
            _GLOBAL_OCR_ENGINE = engine
            self._ocr_engine = engine
            return self._ocr_engine
        finally:
            if lock is not None:
                lock.__exit__(None, None, None)

    def _schedule_ocr_warmup(self):
        global _GLOBAL_OCR_ENGINE, _x2f3b
        if _GLOBAL_OCR_ENGINE is not None:
            return
        if _x2f3b:
            return
        _x2f3b = True

        try:
            import threading
        except Exception:
            return

        def _warmup():
            try:
                engine = self._ensure_ocr_engine()
            except Exception:
                return

            try:
                import numpy as np
                import cv2

                img = np.full((64, 256, 3), 255, dtype=np.uint8)
                cv2.putText(
                    img,
                    _afd('qnMuIUhc'),
                    (6, 46),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.3,
                    (0, 0, 0),
                    2,
                    cv2.LINE_AA,
                )
            except Exception:
                img = None

            if img is None:
                return

            try:
                engine(img, use_det=False)
            except Exception:
                try:
                    engine(img)
                except Exception:
                    pass

        threading.Thread(target=_warmup, daemon=True).start()

    def _qimage_to_bgr(self, img: QImage):
        try:
            import numpy as np
        except Exception as e:
            raise RuntimeError(L(_afd('mV4bM3JvTXJuGFaC15WAZktqxlSq'))) from e

        try:
            import cv2
        except Exception as e:
            raise RuntimeError(L(_afd('mV4bM3JvTXJuGFaC15WAZkpvzkqwNA=='))) from e

        if img.isNull():
            return None

        q = img
        try:
            q = img.convertToFormat(QImage.Format_RGBA8888)
        except Exception:
            pass

        w = int(q.width())
        h = int(q.height())
        if w <= 0 or h <= 0:
            return None

        ptr = q.bits()
        try:
            ptr.setsize(q.sizeInBytes())
        except Exception:
            try:
                ptr.setsize(h * q.bytesPerLine())
            except Exception:
                pass

        arr = np.frombuffer(ptr, dtype=np.uint8)
        arr = arr.reshape((h, int(q.bytesPerLine() // 4), 4))
        arr = arr[:, :w, :]
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
        return bgr

    def _run_ocr_on_qimage(self, img: QImage) -> str:
        bgr = self._qimage_to_bgr(img)
        if bgr is None:
            return ""

        try:
            import cv2
        except Exception:
            cv2 = None

        if cv2 is not None:
            try:
                h, w = bgr.shape[:2]
                max_side = max(int(h), int(w))
                target = 1400
                if max_side > target:
                    scale = float(target) / float(max_side)
                    nw = max(1, int(round(float(w) * scale)))
                    nh = max(1, int(round(float(h) * scale)))
                    bgr = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA)
            except Exception:
                pass

        engine = self._ensure_ocr_engine()
        res = None
        try:
            res = engine(bgr, use_det=False)
        except Exception:
            res = None
        if res is None or not getattr(res, _afd('iUoIHw=='), None):
            res = engine(bgr)

        txts = None
        try:
            txts = getattr(res, _afd('iUoIHw=='), None)
        except Exception:
            txts = None

        if not txts:
            return ""
        try:
            fixed = self._postprocess_ocr_texts(txts)
            if fixed:
                return _afd('9w==').join([str(t) for t in fixed if str(t).strip()])
            return _afd('9w==').join([str(t) for t in list(txts) if str(t).strip()])
        except Exception:
            return str(txts)

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._sync_recognize_button_size)
        except Exception:
            try:
                self._sync_recognize_button_size()
            except Exception:
                pass
        super().showEvent(event)

    def _refresh_card_hotkey_labels(self, values=None):
        """软件设置里改过「框选识别」的键 -> 按钮文案 + 尺寸跟着刷。"""
        try:
            from mainapp.zujian.card_hotkeys import set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_OCR_RECT
            set_hotkey_label(self.btn_recognize,
                             L(_afd('mV4bM3JvTXJhHl2uzZ6LXEZr')), HK_CARD_OCR_RECT, values)
        except Exception:
            pass
        try:
            self._sync_recognize_button_size()
        except Exception:
            pass
        try:
            from mainapp.zujian.card_hotkeys import fit_dialog_to_content
            base = int(getattr(self, '_design_content_w', 360)) + 32
            fit_dialog_to_content(self, base)
        except Exception:
            pass

    def _sync_recognize_button_size(self):
        try:
            h1 = int(self.rec_mode_combo.sizeHint().height())
        except Exception:
            h1 = 0
        try:
            h2 = int(self.op_mode_combo.sizeHint().height())
        except Exception:
            h2 = 0
        if h1 <= 0:
            h1 = 26
        if h2 <= 0:
            h2 = 26
        spacing = 6
        try:
            spacing = int(self.contentsMargins().top() * 0 + 6)
        except Exception:
            spacing = 6
        side = int(h1) + int(spacing) + int(h2)
        try:
            fm = self.btn_recognize.fontMetrics()
        except Exception:
            fm = None
        text_h = 0
        if fm is not None:
            try:
                text_h = int(fm.height())
            except Exception:
                text_h = 0
        if text_h > 0:
            min_side = int(text_h) * 2 + 16
            if side < min_side:
                side = min_side
        # 高度照旧 = 左边两个下拉框加起来的高度 (老设计: 一颗方按钮贴齐它们);
        # **宽度改成按文案自适应** —— 挂上快捷键后缀以后一行会变成
        # 「框选识别（Ctrl+Shift+F12）」, 再按正方形切就会被截断。
        need_w = int(side)
        if fm is not None:
            try:
                text = str(self.btn_recognize.text() or "")
                longest = 0
                for _line in text.split("\n"):
                    longest = max(longest, int(fm.horizontalAdvance(_line)))
                if longest > 0:
                    need_w = max(need_w, int(longest) + 24)
            except Exception:
                need_w = int(side)
        try:
            self.btn_recognize.setFixedHeight(int(side))
        except Exception:
            pass
        try:
            self.btn_recognize.setMinimumWidth(int(need_w))
            self.btn_recognize.setMaximumWidth(int(need_w))
        except Exception:
            try:
                self.btn_recognize.resize(int(need_w), int(side))
            except Exception:
                pass

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('qVoZAXhPV0xtFkA='), None)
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
        if getattr(self, _afd('okYUCXBpYExzAUmI4YuCV0F2xUM='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('okYUCXBpYExzAUmI4YmSV0t2xUM='), False):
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
            if (_afd('n1MfB3p+UFhtFR/RncmGC0Qtyg==') in ss) or (_afd('3gAdXnw+Xg==') in ss):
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
            popup_bg = _afd('3gAdXnw+Xg==')
            popup_border = _afd('3gQdWnw6Xg==')
            popup_text = _afd('3lYYCHloWw==')
            popup_hover_bg = _afd('3gcdWHk/Ww==')
            popup_hover_text = _afd('3lYYCHloWw==')
            combo_bg = _afd('3gMaXXs9WQ==')
            combo_border = _afd('j1UeDTU+ChgvURfEi9fHCxAqhwTrcmY=')
            combo_border_hover = _afd('j1UeDTU+ChgvURfEi9fHCxAqhwTicH/J')
            combo_border_focus = _afd('j1UeDTU+ChgvURfEi9fHCxAqhwTidn/J')
            combo_drop_hover = _afd('j1UeDTU+ChgvURfEi9fHCxAqhwTiemY=')
            combo_arrow = QColor(221, 221, 221)
            group_ss = (
                _afd('rHUOA2h8fUJ7UV7R3JSVXUBtkQTiMjfAjl0QBXksHBVlSUPJ2MDHW0ptz0Ghbz2BmVsJHycsC117SgWc34mAUEsy30ujeG/RzUIEVz1xbmpxHlCB/JSfAx9rwlC/J2+b3UEJDn5jUVlxHknc0YmOXkxxkQS+Iz2HlFxHTG55XU5sH1GD0ZfKSUpswlC6LSHa3UYTHD1gWkt3SgWd252TAwUn21zoYj+BmVYVAno2Hx0jR1WJhdua')
            )
        else:
            popup_bg = _afd('3lQaCntqWQ==')
            popup_border = _afd('3lAaDyhvWg==')
            popup_text = _afd('3gBPXis+Bg==')
            popup_hover_bg = _afd('3lcdCi5qWQ==')
            popup_hover_text = _afd('3gBPXis+Bg==')
            combo_bg = _afd('3lQaCntqWQ==')
            combo_border = _afd('3lAaDyhvWg==')
            combo_border_hover = _afd('3gsdDS5uDQ==')
            combo_border_focus = _afd('3gsdDS5uDQ==')
            combo_drop_hover = _afd('j1UeDTU9CgEjQxbdns/VFQUngg==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            group_ss = (
                _afd('rHUOA2h8fUJ7UV7R3JSVXUBtkQTiMjfAjl0QBXksHE9lEhCS28DHW0ptz0Ghbz2BmVsJHycsC117SgWc34mAUEsy30ujeG/RzUIEVz1xbmpxHlCB/JSfAx9rwlC/J2+b3UEJDn5jUVlxHknc0YmOXkxxkQS+Iz2HlFxHTG55XU5sH1GD0ZfKSUpswlC6LSHa3UYTHD1gWkt3SgWd252TAwUn21zoYj+BmVYVAno2Hx0jR1WJhdua')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('ol4dH2lTS0VmHECu1Z6e'), None) == theme_key:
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


def show_ocr_recognition_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = OcrRecognitionSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._ocr_recognition_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('j1cbBW54Wl9cF0qd0pSQZlJ2xUC8NQ==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
