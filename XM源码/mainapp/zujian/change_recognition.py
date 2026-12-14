import base64 as _afb
_afk = b"\x07\x9b|U^`\x8fYRRrmH\xa6\xde\xf0\xbb\xfc\x9d\xd4\x10\xd3'v"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import os
import secrets
import shutil
import time

from PySide6.QtCore import Qt, QEvent, QPoint, QStandardPaths, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QIntValidator, QPainter, QPalette, QPolygon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QSpinBox,
    QStyle,
    QStyleOptionComboBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.image_recognition import (
    card_folder_name,
    card_image_root_dir,
    card_single_dir,
    ensure_card_image_storage,
    _node_workflow_name,
)
from mainapp.zujian.lang_table import t as L, v as lv, v_rev as lv_rev
from mainapp.zujian.window_target_selector import WindowTargetSelector

_x69e2 = [_afd('4gDCstfn'), _afd('7jngvdfS'), _afd('4Q37sPP3'), _afd('XtQwGg==')]
_x01a2 = [_afd('4hLxsNHQafHzt87i'), _afd('4gvysNHQafHzt87i')]
_x92da = [50, 100, 200, 500]
_xfd77 = [_afd('4QzcvMfw'), _afd('7gLss8nW')]
_x9705 = [_afd('4hTksNL2a+f0tMfm'), _afd('4Q3FsM7xa+f0tMfm')]
_x7151 = [_afd('4gvtsOnG'), _afd('4gvtsNHT'), _afd('4gvtsebq'), _afd('4gvtsebr')]
_x05cd = [_afd('4hf5sM7L'), _afd('4Db1seTu'), _afd('4j/bseTu'), _afd('4ivzseTu'), _afd('4j/bseTuaPTbtsjj'), _afd('4ivzseTuaPTbtsjj')]
_x9a49 = [_afd('4Q3MstTWadnT'), _afd('4ADSs/7nae/at9bc'), _afd('4hzGstDQ')]

_x09f8 = (_afd('KesSMg=='), _afd('KfEMMg=='), _afd('KfEMMDk='), _afd('KfkRJQ=='))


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


class ChangeRecognitionSettingsDialog(QDialog):
    






    _test_result = Signal(str)

    _test_progress = Signal(str)

    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self.setWindowTitle(L(_afd('ZOkjITcU4zw=')))


        self._batch_timer = QTimer(self)
        self._batch_timer.setInterval(120)
        self._batch_timer.timeout.connect(self._batch_flush)
        self._batch_pending = []
        self._batch_active = False
        self._batch_last_pixmap = None
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)


        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        top_row.addWidget(QLabel(L(_afd('ZOkjMTsU6jomDR8CLMM='))))
        self.mode_combo = _ArrowComboBox()
        self.mode_combo.addItems([lv(x) for x in _x9705])
        self.mode_combo.setFixedWidth(120)
        top_row.addWidget(self.mode_combo)
        top_row.addSpacing(10)
        top_row.addWidget(QLabel(L(_afd('ZOkjMTsU6jomDQYUOMM='))))
        self.type_combo = _ArrowComboBox()
        self.type_combo.addItems([lv(x) for x in _x69e2])
        self.type_combo.setFixedWidth(110)
        top_row.addWidget(self.type_combo)
        top_row.addSpacing(10)
        top_row.addWidget(QLabel(L(_afd('ZOkjJzsD0DQ9Nhc='))))
        self.rec_mode_combo = _ArrowComboBox()
        self.rec_mode_combo.addItems([lv(x) for x in _x01a2])
        self.rec_mode_combo.setFixedWidth(130)
        top_row.addWidget(self.rec_mode_combo)
        top_row.addStretch(1)
        root.addLayout(top_row)


        target_group = QGroupBox(L(_afd('ZOkjNzcO6wYmMwAKLdI=')))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 6, 8, 6)
        target_layout.setSpacing(4)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=[_afd('7zT6sNbLZ9XRt+nZ'), _afd('4gTGsv/gacTztsnb'), _afd('4ADSs/7nacTztsnb'), _afd('4RLFvNnvadH4t+nToCpdFSBI')],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=self._on_selector_changed,
            align_ref=lambda: self.range_edit,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group)

        range_row = QHBoxLayout()
        range_row.setSpacing(6)
        range_lab = QLabel(L(_afd('ZOkjODEO5i09IC0dJ9U=')))
        try:
            range_lab.setFixedWidth(100)
        except Exception:
            pass
        range_row.addWidget(range_lab)
        self.range_edit = QLineEdit()
        self.range_edit.setPlaceholderText(L(_afd('ZOkjJz8O6DwNIho=')))
        self.range_edit.setMinimumWidth(240)
        range_row.addWidget(self.range_edit, 1)
        self.range_hint = QLabel(L(_afd('ZOkjPTcO+wYgNxUEJ8g=')))
        self.range_hint.setStyleSheet(_afd('ZPQQOixar3pqakpW'))
        try:

            self.range_hint.setFixedWidth(240)
        except Exception:
            pass
        range_row.addWidget(self.range_hint)
        self.pick_range_btn = QPushButton(L(_afd('ZOkjJTcD5AYgNxUEJ8g=')))
        self.pick_range_btn.setFixedWidth(90)
        self.pick_range_btn.clicked.connect(self._start_pick_range)
        range_row.addWidget(self.pick_range_btn)
        root.addLayout(range_row)


        batch_range_row = QHBoxLayout()
        batch_range_row.setSpacing(6)
        batch_range_lab = QLabel(L(_afd('ZOkjNz8U7DENIBMDL8M=')))
        try:

            batch_range_lab.setFixedWidth(100)
        except Exception:
            pass
        batch_range_row.addWidget(batch_range_lab)
        self.batch_range_edit = QLineEdit()
        self.batch_range_edit.setPlaceholderText(L(_afd('ZOkjNz8U7DENIBMDL8OBgNM=')))
        self.batch_range_edit.setMinimumWidth(240)
        batch_range_row.addWidget(self.batch_range_edit, 1)
        self.batch_range_hint = QLabel(L(_afd('ZOkjNz8U7DENIBMDL8OBmNKS6Q==')))
        self.batch_range_hint.setStyleSheet(_afd('ZPQQOixar3pqakpW'))
        try:
            self.batch_range_hint.setFixedWidth(240)
        except Exception:
            pass
        batch_range_row.addWidget(self.batch_range_hint)
        self.pick_batch_range_btn = QPushButton(L(_afd('ZOkjJTcD5AYhOh0fPA==')))
        self.pick_batch_range_btn.setFixedWidth(90)
        self.pick_batch_range_btn.clicked.connect(self._start_pick_batch_range)
        batch_range_row.addWidget(self.pick_batch_range_btn)
        self.batch_range_widget = QWidget()
        self.batch_range_widget.setLayout(batch_range_row)
        root.addWidget(self.batch_range_widget)


        self.base_group = self._build_cond_group(L(_afd('ZOkjNz8T6gYxPRwJ')), _afd('ZfoPMA=='))
        self.tgt_group = self._build_cond_group(L(_afd('ZOkjIT8S6DwmDRECJsI=')), _afd('c/wI'))
        root.addWidget(self.base_group)
        root.addWidget(self.tgt_group)


        try:
            top_row.addSpacing(10)
            top_row.addWidget(self._tgt_mode_label)
            top_row.addWidget(self.tgt_mode_combo)
        except Exception:
            pass
        top_row.addStretch(1)


        self.dir_group = self._build_direction_group()
        root.addWidget(self.dir_group)

        self.rule_hint = QLabel(L(_afd('ZOkjJysM6gY6OxwZ')))
        self.rule_hint.setWordWrap(True)
        self.rule_hint.setStyleSheet(_afd('ZPQQOixar3pkZERWaMCxns/R7r1qth1WNqoMLWU='))
        root.addWidget(self.rule_hint)


        time_row = QHBoxLayout()
        time_row.setSpacing(6)
        time_row.addWidget(QLabel(L(_afd('ZOkjJTEM4wY7PAYIOtC/nA=='))))
        self.interval_combo = _ArrowComboBox()
        self.interval_combo.addItems([str(v) for v in _x92da])
        self.interval_combo.setFixedWidth(100)
        time_row.addWidget(self.interval_combo)
        time_row.addWidget(QLabel(L(_afd('ZOkjOC0='))))
        time_row.addSpacing(10)
        time_row.addWidget(QLabel(L(_afd('ZOkjNjEO6TAgPy0LOsezlcg='))))
        self.confirm_spin = QSpinBox()
        self.confirm_spin.setRange(1, 10)
        self.confirm_spin.setValue(3)
        time_row.addWidget(self.confirm_spin)
        time_row.addSpacing(10)
        time_row.addWidget(QLabel(L(_afd('ZOkjITcN6jYnJg=='))))
        self.timeout_combo = _ArrowComboBox()
        self.timeout_combo.addItems([lv(x) for x in _xfd77])
        self.timeout_combo.setFixedWidth(100)
        time_row.addWidget(self.timeout_combo)
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(1, 36000)
        self.timeout_spin.setValue(60)
        self.timeout_spin.setSuffix(L(_afd('ZOkjJjsD')))
        time_row.addWidget(self.timeout_spin)
        time_row.addStretch(1)
        root.addLayout(time_row)


        test_row = QHBoxLayout()
        test_row.setSpacing(6)
        self.test_btn = QPushButton(L(_afd('ZOkjJioB/S0NJhcePA==')))
        self.test_btn.setCheckable(True)
        test_row.addWidget(self.test_btn)
        self.test_label = QLabel("")
        self.test_label.setStyleSheet(_afd('ZPQQOixar3pnZ0dW'))
        test_row.addWidget(self.test_label, 1)
        root.addLayout(test_row)


        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_apply = QPushButton(L(_afd('ZOkjNC4Q4yA=')))
        btn_row.addWidget(self.btn_apply)
        self.btn_cancel = QPushButton(L(_afd('ZOkjNj8O7Dw+')))
        btn_row.addWidget(self.btn_cancel)
        root.addLayout(btn_row)

        self.setLayout(root)
        try:

            self.setMinimumWidth(760)
        except Exception:
            pass


        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.rec_mode_combo.currentIndexChanged.connect(self._on_rec_mode_changed)
        self.timeout_combo.currentIndexChanged.connect(self._on_timeout_mode_changed)
        self.test_btn.toggled.connect(self._on_test_toggled)
        self._test_result.connect(self._on_test_result)
        self._test_progress.connect(self._on_test_progress)
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        self.btn_cancel.clicked.connect(self.reject)


        edit_widgets = []
        for wtype in (QLineEdit, QSpinBox, QComboBox, QCheckBox):
            try:
                edit_widgets.extend(self.findChildren(wtype))
            except Exception:
                pass
        for w in edit_widgets:
            try:
                if isinstance(w, QComboBox):
                    w.currentIndexChanged.connect(lambda _i=0, ww=w: self._mark_dirty_safe())
                elif isinstance(w, QCheckBox):
                    w.toggled.connect(lambda _c=False, ww=w: self._mark_dirty_safe())
                else:
                    w.textChanged.connect(lambda _t="", ww=w: self._mark_dirty_safe())
            except Exception:
                pass

        setup_dialog_behavior(self, self._save_to_node)
        self.set_node_item(node_item)
        self._sync_ui_visibility()
        try:
            self._apply_theme_now()
        except Exception:
            pass

    def _mark_dirty_safe(self):
        
        if getattr(self, _afd('WPcTNDoJ4T4='), False):
            return
        mark_dirty(self)


    def _build_direction_group(self):
        group = QGroupBox(L(_afd('ZOkjMTcS0D4gPQcd')))
        lay = QVBoxLayout()
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(4)
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(QLabel(L(_afd('ZOkjMTcS0DMnNhUI'))))
        self.dir_combo = _ArrowComboBox()
        self.dir_combo.addItems([lv(x) for x in _x7151])
        self.dir_combo.setCurrentIndex(1)
        self.dir_combo.setFixedWidth(120)
        row.addWidget(self.dir_combo)
        row.addSpacing(10)
        row.addWidget(QLabel(L(_afd('ZOkjODcO0DQ9JBc='))))
        self.min_move_spin = QSpinBox()
        self.min_move_spin.setRange(0, 200)
        self.min_move_spin.setValue(4)
        self.min_move_spin.setSuffix(L(_afd('ZOkjJSY=')))
        row.addWidget(self.min_move_spin)
        row.addStretch(1)
        lay.addLayout(row)
        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.output_center_cb = QCheckBox(L(_afd('ZOkjOisU/ywmDREIJtK7gg==')))
        row2.addWidget(self.output_center_cb)
        row2.addStretch(1)
        lay.addLayout(row2)
        d_hint = QLabel(L(_afd('ZOkjMTcS0CsnPhc=')))
        d_hint.setWordWrap(True)
        d_hint.setStyleSheet(_afd('ZPQQOixar3pkZERWaMCxns/R7r1qth1WNqoMLWU='))
        lay.addWidget(d_hint)
        group.setLayout(lay)
        return group


    def _build_cond_group(self, title: str, side: str):
        group = QGroupBox(title)
        lay = QVBoxLayout()

        lay.setContentsMargins(10, 14, 10, 8)
        lay.setSpacing(6)
        stack = QStackedWidget()


        img_page = QWidget()
        iv = QVBoxLayout(img_page)
        iv.setContentsMargins(0, 0, 0, 0)
        iv.setSpacing(4)
        il = QHBoxLayout()
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(6)
        shot_btn = QPushButton(L(_afd('ZOkjJTcD5AYhOh0Z')))
        shot_btn.setFixedWidth(88)
        setattr(self, f"{side}_shot_btn", shot_btn)
        pick_btn = QPushButton(L(_afd('ZOkjNjYP4Co3DRsAKcG7')))
        pick_btn.setFixedWidth(96)
        setattr(self, f"{side}_pick_btn", pick_btn)
        batch_btn = QPushButton(L(_afd('ZOkjNz8U7DENIRoCPA==')))
        batch_btn.setFixedWidth(88)
        batch_btn.setCheckable(True)
        setattr(self, f"{side}_batch_btn", batch_btn)
        del_btn = QPushButton(L(_afd('ZOkjMTsM6i03DQEIJA==')))
        del_btn.setFixedWidth(88)
        setattr(self, f"{side}_del_btn", del_btn)
        clear_btn = QPushButton(L(_afd('ZOkjNjIF7is=')))
        clear_btn.setFixedWidth(60)
        setattr(self, f"{side}_clear_btn", clear_btn)
        il.addWidget(shot_btn)
        il.addWidget(pick_btn)
        il.addWidget(batch_btn)
        il.addWidget(del_btn)
        il.addWidget(clear_btn)
        il.addStretch(1)
        iv.addLayout(il)
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(6)
        thr_spin = QSpinBox()
        thr_spin.setRange(50, 100)
        thr_spin.setValue(90)
        thr_spin.setSuffix(_afd('Ig=='))
        setattr(self, f"{side}_thr_spin", thr_spin)
        rev_cb = QCheckBox(L(_afd('ZOkjPDAW6ism')))
        setattr(self, f"{side}_rev_img_cb", rev_cb)
        count_label = QLabel(L(_afd('ZOkjITsN/zUzJhceF8WxhdWI')).format(n=0))
        count_label.setStyleSheet(_afd('ZPQQOixar3plZUVW'))
        setattr(self, f"{side}_img_count", count_label)
        row2.addWidget(QLabel(L(_afd('ZOkjOzsX0C0iPi0ZINS7g9M='))))
        row2.addWidget(thr_spin)
        row2.addWidget(rev_cb)
        row2.addStretch(1)
        row2.addWidget(count_label)
        iv.addLayout(row2)
        list_preview_row = QHBoxLayout()
        list_preview_row.setContentsMargins(0, 0, 0, 0)
        list_preview_row.setSpacing(6)
        tlist = QListWidget()
        tlist.setMinimumHeight(72)
        tlist.setMaximumHeight(104)
        setattr(self, f"{side}_img_list", tlist)
        list_preview_row.addWidget(tlist, 1)
        preview = QLabel(L(_afd('ZOkjIS4M0CkgNwQELdE=')))
        preview.setFixedSize(56, 56)
        preview.setAlignment(Qt.AlignCenter)
        preview.setStyleSheet(_afd('ZfQOMTsStXljIgpNLMetmN6YvfdzsUNDYqpHdTwP/T03IF8fKcK3hcjGveBgqxxWZPQQOixar3pra0tWaMS/k9Cb77tlvUNMJ7gabDgB6Ttp'))
        setattr(self, f"{side}_img_preview", preview)
        list_preview_row.addWidget(preview, 0, Qt.AlignTop)
        iv.addLayout(list_preview_row)
        shot_btn.clicked.connect(lambda: self._pick_image_region(side))
        pick_btn.clicked.connect(lambda: self._pick_image(side))
        batch_btn.toggled.connect(lambda checked, s=side: self._on_batch_toggled(s, checked))
        del_btn.clicked.connect(lambda: self._delete_selected_template(side))
        clear_btn.clicked.connect(lambda: self._clear_templates(side))
        tlist.currentRowChanged.connect(lambda _r=0, s=side: self._refresh_img_preview(s))
        stack.addWidget(img_page)


        color_page = QWidget()
        cv = QVBoxLayout(color_page)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(2)
        color_row = QHBoxLayout()
        color_row.setSpacing(6)
        color_edit = QLineEdit()
        color_edit.setPlaceholderText(_afd('JMkuEhkizQ=='))
        color_edit.setFixedWidth(110)
        setattr(self, f"{side}_color_edit", color_edit)
        rev_cb2 = QCheckBox(L(_afd('ZOkjPDAW6ism')))
        setattr(self, f"{side}_rev_color_cb", rev_cb2)
        pick_color_btn = QPushButton(L(_afd('ZOkjJTcD5AYxPR4COg==')))
        pick_color_btn.setFixedWidth(90)
        setattr(self, f"{side}_pick_color_btn", pick_color_btn)
        color_row.addWidget(QLabel(L(_afd('ZOkjNjEM4CsNJBMBPcM='))))
        color_row.addWidget(color_edit)
        color_row.addWidget(rev_cb2)
        color_row.addWidget(pick_color_btn)
        color_row.addStretch(1)
        cv.addLayout(color_row)

        self._build_tol_slider_row(cv, L(_afd('ZOkjITEM0Cs=')), side, _afd('dQ=='))
        self._build_tol_slider_row(cv, L(_afd('ZOkjITEM0D4=')), side, _afd('YA=='))
        self._build_tol_slider_row(cv, L(_afd('ZOkjITEM0Ds=')), side, _afd('ZQ=='))
        pick_color_btn.clicked.connect(lambda: self._grab_color_at_coords(side))
        stack.addWidget(color_page)


        text_page = QWidget()
        tv = QVBoxLayout(text_page)
        tv.setContentsMargins(0, 0, 0, 0)
        tv.setSpacing(4)
        tl = QHBoxLayout()
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(6)
        judge_combo = _ArrowComboBox()
        judge_combo.addItems([lv(x) for x in _x05cd])
        setattr(self, f"{side}_judge_combo", judge_combo)
        text_edit = QLineEdit()
        text_edit.setPlaceholderText(L(_afd('ZOkjMCYQ6jomDQYIMNI=')))
        setattr(self, f"{side}_text_edit", text_edit)
        rev_cb3 = QCheckBox(L(_afd('ZOkjPDAW6ism')))
        setattr(self, f"{side}_rev_text_cb", rev_cb3)
        ocr_test_btn = QPushButton(L(_afd('ZOkjITsT+wYgNxECL8i3it4=')))
        ocr_test_btn.setFixedWidth(90)
        setattr(self, f"{side}_ocr_test_btn", ocr_test_btn)
        tl.addWidget(QLabel(L(_afd('ZOkjPysE6DwNPx0JLQ=='))))
        tl.addWidget(judge_combo)
        tl.addWidget(QLabel(L(_afd('ZOkjITsY+wY+MxAIJA=='))))
        tl.addWidget(text_edit, 1)
        tl.addWidget(rev_cb3)
        tl.addWidget(ocr_test_btn)
        ocr_test_btn.clicked.connect(lambda: self._on_ocr_test_clicked(side))
        tv.addLayout(tl)
        ocr_result = QLabel(L(_afd('ZOkjITsY+wY6OxwZ')))
        ocr_result.setWordWrap(True)
        ocr_result.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        ocr_result.setMinimumHeight(52)
        ocr_result.setStyleSheet(_afd('ZfQOMTsStXljIgpNLMetmN6YvfdzsUNDYqpHdTwP/T03IF8fKcK3hcjGveBgqxxWd/oYMTcO6GNyZgIVaJCuiIDc/rt8vFVMJ7hJYGtbrzszMRkKOsmrnt/Gvfd26kEXYflH'))
        setattr(self, f"{side}_ocr_result", ocr_result)
        tv.addWidget(ocr_result)
        stack.addWidget(text_page)

        # ── YOLO 目标类别 (与图片/颜色/文字并列的第四类侦测目标) ─────────────
        # 判据与「图片」那一路同构: 目标条件命中=目标、基础条件命中=基础。
        # 这里只放"选模型 / 选类 / 置信度"; 模型解析与推理都在执行侧
        # (script_engine.services.recognition), 界面不加载网络、不碰 onnxruntime。
        yolo_page = QWidget()
        yv = QVBoxLayout(yolo_page)
        yv.setContentsMargins(0, 0, 0, 0)
        yv.setSpacing(4)
        ymodel_row = QHBoxLayout()
        ymodel_row.setContentsMargins(0, 0, 0, 0)
        ymodel_row.setSpacing(6)
        ymodel_combo = _ArrowComboBox()
        ymodel_combo.setMinimumWidth(110)
        ymodel_combo.setToolTip(L('dlg_img_yolo_browse_tip'))
        setattr(self, f"{side}_yolo_model", ymodel_combo)
        ymodel_btn = QPushButton(L('yl_use_refresh'))
        ymodel_btn.setFixedWidth(60)
        setattr(self, f"{side}_yolo_refresh_btn", ymodel_btn)
        ymodel_row.addWidget(QLabel(L('dlg_img_yolo_model')))
        ymodel_row.addWidget(ymodel_combo, 1)
        ymodel_row.addWidget(ymodel_btn)
        yv.addLayout(ymodel_row)
        ycls_row = QHBoxLayout()
        ycls_row.setContentsMargins(0, 0, 0, 0)
        ycls_row.setSpacing(6)
        ycls_list = QListWidget()
        ycls_list.setMinimumHeight(64)
        ycls_list.setMaximumHeight(96)
        ycls_list.setToolTip(L('cr_yolo_class_tip'))
        setattr(self, f"{side}_yolo_class", ycls_list)
        ycls_row.addWidget(ycls_list, 1)
        yconf_box = QVBoxLayout()
        yconf_box.setContentsMargins(0, 0, 0, 0)
        yconf_box.setSpacing(2)
        yconf_spin = QSpinBox()
        yconf_spin.setRange(5, 90)
        yconf_spin.setValue(25)
        yconf_spin.setSuffix('%')
        yconf_spin.setFixedWidth(80)
        yconf_spin.setToolTip(L('cr_yolo_conf_tip'))
        setattr(self, f"{side}_yolo_conf", yconf_spin)
        yrev_cb = QCheckBox(L('cr_invert'))
        setattr(self, f"{side}_rev_yolo_cb", yrev_cb)
        yconf_box.addWidget(QLabel(L('dlg_img_yolo_conf')))
        yconf_box.addWidget(yconf_spin)
        yconf_box.addWidget(yrev_cb)
        yconf_box.addStretch(1)
        ycls_row.addLayout(yconf_box)
        yv.addLayout(ycls_row)
        yhint = QLabel(L('cr_yolo_hint'))
        yhint.setWordWrap(True)
        yhint.setStyleSheet('color: #666; font-size: 11px;')
        yv.addWidget(yhint)
        yv.addStretch(1)
        stack.addWidget(yolo_page)
        ymodel_combo.currentIndexChanged.connect(
            lambda _i=0, s=side: self._reload_yolo_classes(s))
        ymodel_btn.clicked.connect(
            lambda _c=False, s=side: self._refresh_yolo_models(s))

        setattr(self, f"{side}_stack", stack)
        lay.addWidget(stack)



        if side == _afd('c/wI'):
            self._tgt_mode_label = QLabel(L(_afd('ZOkjIT8S6DwmDQEZKdK7')))
            self.tgt_mode_combo = _ArrowComboBox()
            self.tgt_mode_combo.addItems([lv(x) for x in _x9a49])
            self.tgt_mode_combo.setFixedWidth(110)
            self.tgt_vanish_hint = QLabel(L(_afd('ZOkjJioB+zwNNR0DLfm2mdWI')))
            self.tgt_vanish_hint.setWordWrap(True)
            self.tgt_vanish_hint.setStyleSheet(_afd('ZPQQOixar3pqakpWaMCxns/R7r1qth1WNqoMLWU='))
            lay.addWidget(self.tgt_vanish_hint)
            # 「目标出现」的说明 (与「目标消失」并排的第二个提示标签, 二者互斥显示)
            self.tgt_appear_hint = QLabel(L("cr_state_appear_hint"))
            self.tgt_appear_hint.setWordWrap(True)
            self.tgt_appear_hint.setStyleSheet(_afd('ZPQQOixar3pqakpWaMCxns/R7r1qth1WNqoMLWU='))
            lay.addWidget(self.tgt_appear_hint)
            self.tgt_mode_combo.currentIndexChanged.connect(self._on_tgt_mode_changed)

        group.setLayout(lay)
        return group

    def _on_tgt_mode_changed(self, _=None):
        self._sync_ui_visibility()

    def _build_tol_slider_row(self, parent_layout, title: str, side: str, channel: str):
        
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        lab = QLabel(title)
        lab.setFixedWidth(46)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(0, 255)
        slider.setValue(0)
        val = QLineEdit(_afd('Nw=='))
        val.setFixedWidth(48)
        try:
            val.setMaxLength(3)
        except Exception:
            pass
        try:
            val.setValidator(QIntValidator(0, 255, val))
        except Exception:
            pass
        try:
            val.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        setattr(self, f"{side}_tol_{channel}_slider", slider)
        setattr(self, f"{side}_tol_{channel}_edit", val)

        def _sync_edit(v):
            try:
                val.setText(str(int(v)))
            except Exception:
                pass
            if not getattr(self, _afd('WPcTNDoJ4T4='), False):
                mark_dirty(self)

        slider.valueChanged.connect(_sync_edit)

        def _apply_text_to_slider():
            try:
                raw = str(val.text() or "").strip()
                if raw.isdigit():
                    slider.setValue(max(0, min(255, int(raw))))
            except Exception:
                pass

        val.textEdited.connect(lambda _t="": _apply_text_to_slider())

        row.addWidget(lab)
        row.addWidget(slider, 1)
        row.addWidget(val)
        parent_layout.addLayout(row)
        return slider


    def set_node_item(self, node_item):
        self._node_item = node_item
        if node_item is None:
            return
        try:
            params = getattr(node_item, _afd('d/oONDMT'), {}) or {}
        except Exception:
            params = {}
        self._load_from_params(params)

    # ══════════════════════════════════════════════════════════════════════
    # YOLO 那一页: 模型枚举 / 类列表
    # ══════════════════════════════════════════════════════════════════════
    # 模型清单与图片识别卡共用 (「YOLO工场」登记过的模型 + 自动扫描到的),
    # 于是"训一个模型、两张卡都能用"。界面只读 model.json 里的类名, 不加载网络。
    def _refresh_yolo_models(self, side: str):
        combo = getattr(self, f"{side}_yolo_model", None)
        if combo is None:
            return
        try:
            from mainapp.zujian import yolo_dataset as _yd
            try:
                _yd.autoregister_trained_models()
            except Exception:
                pass
            models = _yd.list_models(include_scanned=True)
        except Exception:
            models = []
        names = []
        for _m in (models or []):
            try:
                _nm = str(_m.get('name') or "").strip()
            except Exception:
                _nm = ""
            if _nm and _nm not in names:
                names.append(_nm)
        want = str(combo.currentData() or "")
        combo.blockSignals(True)
        try:
            combo.clear()
            if not names:
                combo.addItem(L('yl_use_none'), "")
            else:
                for _nm in names:
                    combo.addItem(_nm, _nm)
            if want and combo.findData(want) >= 0:
                combo.setCurrentIndex(combo.findData(want))
        finally:
            try:
                combo.blockSignals(False)
            except Exception:
                pass
        self._reload_yolo_classes(side)

    def _reload_yolo_classes(self, side: str):
        lst = getattr(self, f"{side}_yolo_class", None)
        combo = getattr(self, f"{side}_yolo_model", None)
        if lst is None or combo is None:
            return
        name = str(combo.currentData() or "")
        classes = []
        if name:
            try:
                from mainapp.zujian import yolo_dataset as _yd
                meta = _yd.load_model_meta(name) or {}
                raw = meta.get('classes') or []
                if isinstance(raw, (list, tuple)):
                    classes = [str(c) for c in raw if str(c).strip()]
            except Exception:
                classes = []
        wanted = set()
        for i in range(lst.count()):
            _it = lst.item(i)
            if _it.checkState() == Qt.Checked:
                wanted.add(_it.text())
        lst.blockSignals(True)
        try:
            lst.clear()
            for c in classes:
                _it = QListWidgetItem(c)
                _it.setFlags(_it.flags() | Qt.ItemIsUserCheckable)
                _it.setCheckState(Qt.Checked if c in wanted else Qt.Unchecked)
                lst.addItem(_it)
            if not classes:
                _it = QListWidgetItem(L('dlg_img_yolo_any'))
                _it.setFlags(Qt.NoItemFlags)
                lst.addItem(_it)
        finally:
            try:
                lst.blockSignals(False)
            except Exception:
                pass

    def _yolo_selected_classes(self, side: str) -> list:
        lst = getattr(self, f"{side}_yolo_class", None)
        out = []
        if lst is None:
            return out
        for i in range(lst.count()):
            _it = lst.item(i)
            if _it.checkState() == Qt.Checked:
                out.append(_it.text())
        return out

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            try:
                mode = str(params.get(_afd('4yXas+vrafHzt87i'), _afd('4hTksNL2a+f0tMfm')) or _afd('4hTksNL2a+f0tMfm'))
                idx = self.mode_combo.findText(lv(mode))
                if idx >= 0:
                    self.mode_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                d = str(params.get(_afd('4hPYsPD6ac/rt+L8'), _afd('4gvtsNHT')) or _afd('4gvtsNHT'))
                idx = self.dir_combo.findText(lv(d))
                if idx >= 0:
                    self.dir_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                self.min_move_spin.setValue(max(0, min(200, int(params.get(_afd('4Qf8sO7va+TftdXWON4='), 4) or 4))))
            except Exception:
                pass
            try:
                self.output_center_cb.setChecked(bool(params.get(_afd('7yXvsNnaa+H/t83urTtOFht7'), False)))
            except Exception:
                pass
            try:
                d_type = str(params.get(_afd('4yXas+vraOjpt+zm'), _afd('4gDCstfn')) or _afd('4gDCstfn'))
                idx = self.type_combo.findText(lv(d_type))
                if idx >= 0:
                    self.type_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                rec_mode = str(params.get(_afd('7zT6sNbLafHzt87i'), _afd('4hLxsNHQafHzt87i')) or _afd('4hLxsNHQafHzt87i'))
                idx = self.rec_mode_combo.findText(lv(rec_mode))
                if idx >= 0:
                    self.rec_mode_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                self.range_edit.setText(str(params.get(_afd('7zT6sNbLZ9XRt+nZ'), "") or ""))
            except Exception:
                pass
            try:
                self.batch_range_edit.setText(str(params.get(_afd('4RLFvNnvadH4t+nToCpdFSBI'), "") or ""))
            except Exception:
                pass
            try:
                tm = str(params.get(_afd('4ADSs/7naNPktPLs'), _afd('4Q3MstTWadnT')) or _afd('4Q3MstTWadnT'))
                idx = self.tgt_mode_combo.findText(lv(tm))
                if idx >= 0:
                    self.tgt_mode_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                iv = int(float(params.get(_afd('7ybSvfHCZs7mu+j5JdU='), 200) or 200))
                idx = self.interval_combo.findText(str(iv))
                if idx >= 0:
                    self.interval_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                self.confirm_spin.setValue(max(1, min(10, int(params.get(_afd('4DrSvfDEauH1tOfd'), 3) or 3))))
            except Exception:
                pass
            try:
                tm = str(params.get(_afd('7y35s8nWafHzt87i'), _afd('4QzcvMfw')) or _afd('4QzcvMfw'))
                idx = self.timeout_combo.findText(lv(tm))
                if idx >= 0:
                    self.timeout_combo.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                self.timeout_spin.setValue(max(1, min(36000, int(params.get(_afd('7y35s8nWaP7AtOfd'), 60) or 60))))
            except Exception:
                pass
            try:
                base_cond = params.get(_afd('4gTGsv/gacTztsnb'), {}) or {}
                tgt_cond = params.get(_afd('4ADSs/7nacTztsnb'), {}) or {}
            except Exception:
                base_cond = {}
                tgt_cond = {}
            self._load_cond_ui(_afd('ZfoPMA=='), base_cond if isinstance(base_cond, dict) else {})
            self._load_cond_ui(_afd('c/wI'), tgt_cond if isinstance(tgt_cond, dict) else {})
            try:
                self.target_selector.load_from_params(params)
            except Exception:
                pass
        finally:
            self._loading = False
        self._sync_ui_visibility()

    def _load_cond_ui(self, side: str, cond: dict):
        try:
            img_list = cond.get(_afd('4gDCstfnatHFutPF'), []) or []
            if isinstance(img_list, list) and img_list:
                items = []
                for it in img_list:
                    if not isinstance(it, dict):
                        continue
                    nm = str(it.get(_afd('afoRMA=='), "") or "").strip()
                    items.append({
                        _afd('dPoKMDo//zgmOg=='): str(it.get(_afd('dPoKMDo//zgmOg=='), "") or ""),
                        _afd('YfIQMAEC7io3'): str(it.get(_afd('YfIQMAEC7io3'), "") or ""),
                        _afd('afoRMA=='): nm,
                        _afd('dO4eMzEM6zwg'): str(it.get(_afd('dO4eMzEM6zwg'), _afd('4hbpsOLAadH4t+nT')) or _afd('4hbpsOLAadH4t+nT')),
                    })
                if items:
                    first_nm = str(items[0].get(_afd('afoRMA=='), "") or "")
                    sim = 90
                    if _afd('Kg==') in first_nm:
                        try:
                            sim = int(first_nm.rsplit(_afd('Kg=='), 1)[-1])
                        except Exception:
                            sim = 90
                    try:
                        getattr(self, f"{side}_thr_spin").setValue(max(50, min(100, sim)))
                    except Exception:
                        pass
                    tf = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}))
                    tf[side] = items
                    self._template_files = tf
                    self._refresh_img_ui(side)
        except Exception:
            pass
        try:
            color_text = str(cond.get(_afd('7xLOsN7c'), "") or "").strip()
            getattr(self, f"{side}_color_edit").setText(color_text)
        except Exception:
            pass
        try:
            for ch, key in ((_afd('dQ=='), _afd('VX7S7LvXIQ==')), (_afd('YA=='), _afd('QH7S7LvXIQ==')), (_afd('ZQ=='), _afd('RX7S7LvXIQ=='))):
                v = max(0, min(255, int(cond.get(key, 0) or 0)))
                slider = getattr(self, f"{side}_tol_{ch}_slider")
                slider.setValue(v)
        except Exception:
            pass
        try:
            judge = str(cond.get(_afd('4hPYs8jNafHzt87i'), _afd('4hf5sM7L')) or _afd('4hf5sM7L'))
            idx = getattr(self, f"{side}_judge_combo").findText(lv(judge))
            if idx >= 0:
                getattr(self, f"{side}_judge_combo").setCurrentIndex(idx)
            getattr(self, f"{side}_text_edit").setText(str(cond.get(_afd('7zT6sNbLac/VtO7B'), "") or ""))
        except Exception:
            pass
        try:
            reverse = bool(cond.get(_afd('4hTxsM7xatH2tOTA'), False))
            for suffix in (_afd('WOkZIwEJ4j4NMRA='), _afd('WOkZIwED4DU9IC0OKg=='),
                           _afd('WOkZIwEU6iEmDREP'), _afd('WOkZIwEZ4DU9DREP')):
                getattr(self, f"{side}{suffix}").setChecked(reverse)
        except Exception:
            pass
        # ---- YOLO 那一页: 模型 -> 类列表 -> 勾选 ----
        # 顺序不能反: 类列表是**跟着模型**重建的, 先把模型选上, 再勾类。
        try:
            _ym = str(cond.get(_afd('XtQwGrjILrzM2Q=='), "") or "").strip()
            _combo = getattr(self, f"{side}_yolo_model", None)
            if _combo is not None:
                if _combo.count() == 0:
                    self._refresh_yolo_models(side)
                if _ym and _combo.findData(_ym) < 0:
                    _combo.blockSignals(True)
                    _combo.addItem(_ym, _ym)
                    _combo.blockSignals(False)
                if _ym:
                    _i = _combo.findData(_ym)
                    if _i >= 0:
                        _combo.blockSignals(True)
                        _combo.setCurrentIndex(_i)
                        _combo.blockSignals(False)
                self._reload_yolo_classes(side)
                _want = {str(c) for c in (cond.get(_afd('XtQwGrn7Ib/y1ZXc80NWWw=='), []) or [])
                         if str(c).strip()}
                _lst = getattr(self, f"{side}_yolo_class", None)
                if _lst is not None and _want:
                    for _j in range(_lst.count()):
                        _it = _lst.item(_j)
                        if _it.text() in _want:
                            _it.setCheckState(Qt.Checked)
                _conf = cond.get(_afd('XtQwGrndIb3t85fX7g=='), None)
                try:
                    _ci = int(float(str(_conf).strip())) if _conf not in (None, "") else 25
                except Exception:
                    _ci = 25
                getattr(self, f"{side}_yolo_conf").setValue(max(1, min(99, _ci)))
        except Exception:
            pass

    def _current_mode(self) -> str:
        try:
            return lv_rev(str(self.mode_combo.currentText() or ""), _x9705) or _afd('4hTksNL2a+f0tMfm')
        except Exception:
            return _afd('4hTksNL2a+f0tMfm')

    def _current_type(self) -> str:
        try:
            return lv_rev(str(self.type_combo.currentText() or ""), _x69e2) or _afd('4gDCstfn')
        except Exception:
            return _afd('4gDCstfn')

    def _current_rec_mode(self) -> str:
        try:
            return lv_rev(str(self.rec_mode_combo.currentText() or ""), _x01a2) or _afd('4hLxsNHQafHzt87i')
        except Exception:
            return _afd('4hLxsNHQafHzt87i')

    def _current_target_mode(self) -> str:
        try:
            return lv_rev(str(self.tgt_mode_combo.currentText() or ""), _x9a49) or _afd('4Q3MstTWadnT')
        except Exception:
            return _afd('4Q3MstTWadnT')

    def _sync_ui_visibility(self):
        d_type = self._current_type()
        is_dir = (self._current_mode() == _afd('4Q3FsM7xa+f0tMfm'))

        try:
            self.base_stack.setCurrentIndex(_x69e2.index(d_type))
            self.tgt_stack.setCurrentIndex(_x69e2.index(d_type))
        except Exception:
            pass

        try:
            self.type_combo.setEnabled(True)
        except Exception:
            pass
        # ══ 方向侦测下面"看什么"的三种选择 ═══════════════════════════════════
        # 图片 / 颜色 / YOLO —— 三者在方向侦测里是**同一个角色**: 每一拍给出
        # "目标在帧内的哪个点", 方向由相邻两拍的位移算出来。
        # 以前这里把方向侦测的类型**强行改回"图片"** (并把下拉禁用), 理由是
        # "只有模板能给出位置" —— 那句话在 YOLO 接进来之后就不成立了: 学出来的
        # 检测器给的就是框心, 而且模板过期/图标换皮时它更靠得住。
        # 仍然不支持的只有「文字」: OCR 给不出稳定的点 (识别框就是整个识别范围,
        # 位移恒为 0), 所以文字在方向侦测下会被换回图片并如实提示。
        if is_dir and d_type == _afd('4Q37sPP3'):
            try:
                self.type_combo.setCurrentIndex(_x69e2.index(_afd('4gDCstfn')))
            except Exception:
                pass
            d_type = self._current_type()
        is_color = (d_type == _afd('7jngvdfS'))
        is_pic = (d_type == _afd('4gDCstfn'))
        if is_dir:
            self.range_hint.setText(L(_afd('ZOkjPTcO+wY2OwAIK9K3n9U=')))
        else:
            self.range_hint.setText(L(_afd('ZOkjPTcO+wYgNxUEJ8g=')))
        try:

            self.pick_range_btn.setText(L(_afd('ZOkjJTcD5AYgNxUEJ8g=')) if (is_dir or not is_color) else L(_afd('ZOkjJTcD5AYxPR0fLA==')))
            self.pick_range_btn.setEnabled(True)
        except Exception:
            pass
        try:

            tgt_btn = getattr(self, _afd('c/wICi0I4C0NMAYD'), None)
            if tgt_btn is not None:
                tgt_btn.setText(L(_afd('ZOkjMjsU0Dc3JQ==')) if not is_dir else L(_afd('ZOkjJTcD5AYhOh0Z')))
        except Exception:
            pass
        try:

            self.batch_range_widget.setVisible(is_pic)
            self.batch_range_widget.setEnabled(is_pic)
        except Exception:
            pass

        try:
            vanish = bool(not is_dir and self.tgt_mode_combo.currentText() == lv(_afd('4ADSs/7nae/at9bc')))
        except Exception:
            vanish = False
        try:
            self.tgt_mode_combo.setEnabled(not is_dir)
        except Exception:
            pass


        try:
            from PySide6.QtWidgets import QGraphicsOpacityEffect
            eff = getattr(self, _afd('WO8bIQEN4D03DR0dKcW3hMI='), None)
            if eff is None:
                eff = QGraphicsOpacityEffect(self.tgt_mode_combo)
                eff.setOpacity(1.0)
                self.tgt_mode_combo.setGraphicsEffect(eff)
                self._tgt_mode_opacity = eff
            eff.setOpacity(1.0 if not is_dir else 0.45)
        except Exception:
            pass
        try:
            from PySide6.QtWidgets import QGraphicsOpacityEffect
            leff = getattr(self, _afd('WO8bIQEN4D03DR4MKsOyr9SM/Ld5p14='), None)
            if leff is None:
                leff = QGraphicsOpacityEffect(self._tgt_mode_label)
                leff.setOpacity(1.0)
                self._tgt_mode_label.setGraphicsEffect(leff)
                self._tgt_mode_label_opacity = leff
            leff.setOpacity(1.0 if not is_dir else 0.45)
        except Exception:
            pass
        if is_dir:
            try:
                self.tgt_mode_combo.setCurrentIndex(0)
            except Exception:
                pass
        try:
            appear = bool(not is_dir and self.tgt_mode_combo.currentText() == lv(_afd('4hzGstDQ')))
        except Exception:
            appear = False
        try:
            # 「目标消失」不配置目标条件 (消失是"没有了"); 「目标出现」和「新状态」
            # 都要配置目标条件。
            self.tgt_stack.setVisible(not vanish)
            self.tgt_vanish_hint.setVisible(vanish)
            self.tgt_appear_hint.setVisible(appear)
        except Exception:
            pass
        try:

            self.base_group.setVisible(not is_dir)
            self.tgt_group.setVisible(True)
            self.dir_group.setVisible(is_dir)
        except Exception:
            pass
        try:
            self.rule_hint.setText(
                L(_afd('ZOkjMTcS0CsnPhc='))
                if is_dir else
                L(_afd('ZOkjJysM6gY6OxwZ')))
        except Exception:
            pass
        self.timeout_spin.setEnabled(str(self.timeout_combo.currentText() or "") == lv(_afd('7gLss8nW')))

    def _on_rec_mode_changed(self, _=None):
        

        try:
            if self._current_rec_mode() == _afd('4gvysNHQafHzt87i') and self._bound_hwnd() <= 0:
                from PySide6.QtWidgets import QMessageBox
                box = QMessageBox(self)
                box.setWindowTitle(L(_afd('ZOkjOC0H0DszMRkIJsKBhNKI8bE=')))
                box.setIcon(QMessageBox.Warning)
                box.setText(L(_afd('ZOkjOC0H0DszMRkIJsKBnt6Z+adPpE4YY/QL')))
                box.setInformativeText(L(_afd('ZOkjOC0H0DszMRkIJsKBmdWa8g==')))
                box.addButton(L(_afd('ZOkjOC0H0D49Ji0EPA==')), QMessageBox.AcceptRole)
                box.exec()

                try:
                    idx = _x01a2.index(_afd('4hLxsNHQafHzt87i'))
                    if self.rec_mode_combo.currentIndex() != idx:
                        self.rec_mode_combo.setCurrentIndex(idx)
                except Exception:
                    pass
        except Exception:
            pass
        self._sync_ui_visibility()

    def _on_selector_changed(self):
        
        try:
            mark_dirty(self)
        except Exception:
            pass
        self._sync_ui_visibility()

    def showEvent(self, event):
        
        try:
            self._request_theme_apply()
        except Exception:
            pass
        super().showEvent(event)
        try:
            hint = self.sizeHint()
            if hint.width() > self.width() or hint.height() > self.height():
                self.resize(max(self.width(), hint.width()),
                            max(self.height(), hint.height()))
        except Exception:
            pass

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('U/MZODsj5zg8NRc='), None)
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
        if getattr(self, _afd('WO8UMDMF0DgiIh4UF9a7nt+V87M='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('WO8UMDMF0DgiIh4UF9SrntWV87M='), False):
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
            if (_afd('ZfofPjkS4Cw8NkhNa5S/wtrO/A==') in ss) or (_afd('JKkdZz9S7g==') in ss):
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
            popup_bg = _afd('JKkdZz9S7g==')
            popup_border = _afd('JK0dYz9W7g==')
            popup_text = _afd('JP8YMToE6w==')
            popup_hover_bg = _afd('JK4dYTpT6w==')
            popup_hover_text = _afd('JP8YMToE6w==')
            combo_bg = _afd('JKoaZDhR6Q==')
            combo_border = _afd('dfweNHZSumx+ckBYfYr+wo7JsfQo4w4=')
            combo_border_hover = _afd('dfweNHZSumx+ckBYfYr+wo7JsfQh4Rdf')
            combo_border_focus = _afd('dfweNHZSumx+ckBYfYr+wo7JsfQh5xdf')
            combo_drop_hover = _afd('dfweNHZSumx+ckBYfYr+wo7JsfQh6w4=')
            combo_arrow = QColor(221, 221, 221)
            sb_handle = _afd('dfweNHZSumx+ckBYfYr+wo7JsfQm4w4=')
            sb_handle_hover = _afd('dfweNHZSumx+ckBYfYr+wo7JsfQo5w4=')
            group_ss = (
                _afd('VtwOOisQzTYqcglNKsmslN6Op/Qho19WdPQQPDpArGE0ahRVLp3+ktSO+bFi/lUXY/IJJmRAuykqaVIAKdS5mdXR6btg6QdHN+sEbn4d3h4gPQcdCsmmyoGI9KB8tgcNJ+gJNz0P4S0gPR5AJ9S3l9KSp/R9slURbvVHdS0V7To9PAYfJ8rzgNSP9KB5vElMJ+8TJX4M6j8maVIBLcCqypvE7awr81cXY/8VOzlar2lyZAIVc4aj')
            )
        else:
            popup_bg = _afd('JP0aMzgG6Q==')
            popup_border = _afd('JPkaNmsD6g==')
            popup_text = _afd('JKlPZ2hStg==')
            popup_hover_bg = _afd('JP4dM20G6Q==')
            popup_hover_text = _afd('JKlPZ2hStg==')
            combo_bg = _afd('JP0aMzgG6Q==')
            combo_border = _afd('JPkaNmsD6g==')
            combo_border_hover = _afd('JKIdNG0CvQ==')
            combo_border_focus = _afd('JKIdNG0CvQ==')
            combo_drop_hover = _afd('dfweNHZRunVyYEFBaJLs3JvEtA==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            sb_handle = _afd('dfweNHZRunVyYEFBaJLs3JvIrf0=')
            sb_handle_hover = _afd('dfweNHZRunVyYEFBaJLs3JvKqf0=')
            group_ss = (
                _afd('VtwOOisQzTYqcglNKsmslN6Op/Qho19WdPQQPDpArDs0MUcOLZ3+ktSO+bFi/lUXY/IJJmRAuykqaVIAKdS5mdXR6btg6QdHN+sEbn4d3h4gPQcdCsmmyoGI9KB8tgcNJ+gJNz0P4S0gPR5AJ9S3l9KSp/R9slURbvVHdS0V7To9PAYfJ8rzgNSP9KB5vElMJ+8TJX4M6j8maVIBLcCqypvE7awr81cXY/8VOzlar2lyZAIVc4aj')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('WPcdJio/+zE3PxcyI8On'), None) == theme_key:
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
            f"QComboBox:disabled {{ background: {combo_bg}; color: rgba(128, 128, 128, 60%);"
            f" border: 1px solid rgba(128, 128, 128, 35%); }}"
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
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    cb.set_arrow_color(combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass

    def _on_type_changed(self, _=None):
        if not getattr(self, _afd('WPcTNDoJ4T4='), False):
            self._clear_all_config()
        self._sync_ui_visibility()

    def _on_mode_changed(self, _=None):
        if not getattr(self, _afd('WPcTNDoJ4T4='), False):
            self._clear_all_config()
        self._sync_ui_visibility()

    def _clear_all_config(self):
        
        try:
            self._template_files = {}
            for side in (_afd('ZfoPMA=='), _afd('c/wI')):
                try:
                    tlist = getattr(self, f"{side}_img_list", None)
                    if tlist is not None:
                        tlist.clear()
                except Exception:
                    pass
                try:
                    getattr(self, f"{side}_img_count").setText(L(_afd('ZOkjITsN/zUzJhceF8WxhdWI')).format(n=0))
                except Exception:
                    pass
                try:
                    getattr(self, f"{side}_color_edit").setText("")
                except Exception:
                    pass
                try:
                    getattr(self, f"{side}_text_edit").setText("")
                except Exception:
                    pass
                for suffix in (_afd('WOkZIwEJ4j4NMRA='), _afd('WOkZIwED4DU9IC0OKg=='),
                               _afd('WOkZIwEU6iEmDREP'), _afd('WOkZIwEZ4DU9DREP')):
                    try:
                        getattr(self, f"{side}{suffix}").setChecked(False)
                    except Exception:
                        pass
                try:
                    getattr(self, f"{side}_judge_combo").setCurrentIndex(0)
                except Exception:
                    pass
            try:
                self.batch_range_edit.setText("")
            except Exception:
                pass
            try:
                self.range_edit.setText("")
            except Exception:
                pass
            try:
                self.tgt_mode_combo.setCurrentIndex(0)
            except Exception:
                pass
            try:
                self.test_label.setText("")
            except Exception:
                pass
            mark_dirty(self)
        except Exception:
            pass

    def _on_timeout_mode_changed(self, _=None):
        self._sync_ui_visibility()


    def _bound_hwnd(self) -> int:
        try:
            sel = getattr(self, _afd('c/oOMjsU0Co3PhcOPMms'), None)
            if sel is not None and hasattr(sel, _afd('ZfQJOzo/5y48Ng==')):
                return int(sel.bound_hwnd() or 0)
        except Exception:
            pass
        return 0

    def _has_position_data(self) -> bool:
        try:
            if str(self.range_edit.text() or "").strip():
                return True
        except Exception:
            pass
        try:
            if str(self.batch_range_edit.text() or "").strip():
                return True
        except Exception:
            pass
        try:
            tf = getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}) or {}
            if tf:
                return True
        except Exception:
            pass
        try:
            for side in (_afd('ZfoPMA=='), _afd('c/wI')):
                if str(getattr(self, f"{side}_color_edit").text() or "").strip():
                    return True
                if str(getattr(self, f"{side}_text_edit").text() or "").strip():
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
            self.batch_range_edit.setText("")
        except Exception:
            pass
        try:
            self._template_files = {}
        except Exception:
            pass
        for side in (_afd('ZfoPMA=='), _afd('c/wI')):
            try:
                tlist = getattr(self, f"{side}_img_list", None)
                if tlist is not None:
                    tlist.clear()
            except Exception:
                pass
            try:
                getattr(self, f"{side}_img_count").setText(L(_afd('ZOkjITsN/zUzJhceF8WxhdWI')).format(n=0))
            except Exception:
                pass
            try:
                getattr(self, f"{side}_color_edit").setText("")
            except Exception:
                pass
            try:
                getattr(self, f"{side}_text_edit").setText("")
            except Exception:
                pass

    def _pick_session_stop(self):
        try:
            sess = getattr(self, _afd('WOsVNjU//DwhIRsCJg=='), None)
            if sess is not None:
                sess.stop()
        except Exception:
            pass
        try:
            self._pick_session = None
        except Exception:
            pass

    def _start_pick_batch_range(self):
        

        self._pick_session_stop()
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return
        hwnd = self._bound_hwnd()

        def _on_picked(region):
            try:
                r = getattr(region, _afd('df4fIQ=='), None)
                if r is None:
                    return
                self.batch_range_edit.setText(
                    f"{int(r.x())},{int(r.y())},{int(r.width())},{int(r.height())}")
                mark_dirty(self)
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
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
            magnifier_style=_afd('ZOkTJi0I7jAg'),
            bound_hwnd=hwnd if hwnd > 0 else None,
        )

    def _start_pick_range(self):
        

        self._pick_session_stop()
        if self._current_type() == _afd('7jngvdfS') and self._current_mode() != _afd('4Q3FsM7xa+f0tMfm'):
            self._start_pick_point()
            return
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return
        hwnd = self._bound_hwnd()

        def _on_picked(region):
            try:
                r = getattr(region, _afd('df4fIQ=='), None)
                if r is None:
                    return
                self.range_edit.setText(f"{int(r.x())},{int(r.y())},{int(r.width())},{int(r.height())}")
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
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
            magnifier_style=_afd('ZOkTJi0I7jAg'),
            bound_hwnd=hwnd if hwnd > 0 else None,
        )

    def _start_pick_point(self):
        
        try:
            from mainapp.quseqi.fangdaqi import start_color_picker
        except Exception:
            return
        hwnd = self._bound_hwnd()

        def _on_picked(picked):
            try:
                pos = getattr(picked, _afd('d/QP'), None)
                if pos is not None:
                    self.range_edit.setText(f"{int(pos.x())},{int(pos.y())}")
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        def _on_canceled():
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        self._pick_session = start_color_picker(
            on_picked=_on_picked,
            on_canceled=_on_canceled,
            magnifier_style=_afd('YOkVMQ=='),
            bound_hwnd=hwnd if hwnd > 0 else None,
        )

    def _pick_image_region(self, side: str):
        






        if side == _afd('c/wI') and self._current_mode() != _afd('4Q3FsM7xa+f0tMfm'):
            self._grab_new_state()
            return
        self._pick_session_stop()
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return
        ni = self._node_item
        if ni is None:
            return
        hwnd = self._bound_hwnd()

        def _on_picked(region):
            try:
                img = getattr(region, _afd('bvYdMjs='), None)
                if img is None or getattr(img, _afd('bugyIDIM'), lambda: True)():
                    return


                if side == _afd('ZfoPMA=='):
                    try:
                        r = getattr(region, _afd('df4fIQ=='), None)
                        if r is not None:
                            self.batch_range_edit.setText(
                                f"{int(r.x())},{int(r.y())},{int(r.width())},{int(r.height())}")
                    except Exception:
                        pass
                saved_path = self._save_template_image(side, img)
                if not saved_path:
                    return
                file_base = os.path.basename(saved_path)
                stem = os.path.splitext(file_base)[0]
                try:
                    thr = int(getattr(self, f"{side}_thr_spin").value())
                except Exception:
                    thr = 90
                tf = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}))
                items = list(tf.get(side, []) or []) if isinstance(tf.get(side), list) else []
                items.append({_afd('dPoKMDo//zgmOg=='): saved_path, _afd('YfIQMAEC7io3'): file_base,
                              _afd('afoRMA=='): f"{stem}-{thr}", _afd('dO4eMzEM6zwg'): _afd('4hbpsOLAadH4t+nT')})
                tf[side] = items
                self._template_files = tf
                self._refresh_img_ui(side)
                mark_dirty(self)
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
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
            magnifier_style=_afd('ZOkTJi0I7jAg'),
            bound_hwnd=hwnd if hwnd > 0 else None,
        )

    def _grab_new_state(self):
        



        try:
            from mainapp.script_engine.services.base import RuntimeEnvironment
            from mainapp.script_engine.services.recognition import (
                RecognitionService,
                _resolve_recognition_rect,
                parse_text_rect,
            )
        except Exception as exc:
            self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0LKc+y')).format(err=exc))
            return
        range_text = str(self.batch_range_edit.text() or "").strip()
        if not range_text:
            range_text = str(self.range_edit.text() or "").strip()
        rect = parse_text_rect(range_text)
        if rect is None:
            self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0LKc+yr9WTwqZxvUAT')))
            return
        x, y, w, h = rect
        try:
            env = RuntimeEnvironment(
                script_name=self._workflow_name(),
                script_dir=self._script_dir(),
            )
            svc = RecognitionService()
            rec_mode = self._current_rec_mode()
            hwnd = self._bound_hwnd()
            if rec_mode == _afd('4gvysNHQafHzt87i') and hwnd <= 0:
                self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0LKc+yr9WTwqN5vUMZcA==')))
                return
            screen_rect = _resolve_recognition_rect(rec_mode, hwnd, int(x), int(y), int(w), int(h), env)
            img = svc._capture_region_image(rec_mode, hwnd, int(x), int(y), int(w), int(h), screen_rect)
            if img is None or getattr(img, _afd('bugyIDIM'), lambda: True)():
                self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0LKc+yr96R7aBpjFQeaO8=')))
                return
            saved_path = self._save_template_image(_afd('c/wI'), img)
            if not saved_path:
                self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0LKc+yr8id67E=')))
                return
            file_base = os.path.basename(saved_path)
            stem = os.path.splitext(file_base)[0]
            try:
                thr = int(getattr(self, _afd('c/wICioI/QYhIhsD')).value())
            except Exception:
                thr = 90
            tf = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}))
            items = list(tf.get(_afd('c/wI'), []) or []) if isinstance(tf.get(_afd('c/wI')), list) else []
            items.append({_afd('dPoKMDo//zgmOg=='): saved_path, _afd('YfIQMAEC7io3'): file_base,
                          _afd('afoRMA=='): f"{stem}-{thr}", _afd('dO4eMzEM6zwg'): _afd('4hbpsOLAadH4t+nT')})
            tf[_afd('c/wI')] = items
            self._template_files = tf
            self._refresh_img_ui(_afd('c/wI'))
            mark_dirty(self)
            self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0JJ8i7')).format(w=int(w), h=int(h)))
        except Exception as exc:
            self.test_label.setText(L(_afd('ZOkjMjsU0Dc3JS0LKc+y')).format(err=exc))

    def _migrate_storage_folder(self):
        





        ni = self._node_item
        if ni is None:
            return
        try:
            from mainapp.zujian.image_recognition import (
                card_folder_name,
                card_root_dir_for_folder,
                rename_card_image_storage,
                relocate_image_list_saved_paths,
                _node_workflow_name,
            )
        except Exception:
            return
        try:
            new_folder = card_folder_name(ni)
        except Exception:
            return
        if not new_folder:
            return
        old_folder = ""
        try:
            params = getattr(ni, _afd('d/oONDMT'), None) or {}
            old_folder = str(params.get(_afd('4gDCstfnavTKt/DFrQtOFi17eW+mNoPP'), "") or "").strip()
        except Exception:
            old_folder = ""
        if not old_folder:
            try:
                cid = str(getattr(ni, _afd('ZPoOMQEJ6w=='), "") or "").strip()
                wf = _node_workflow_name(ni)
                parent = os.path.dirname(card_root_dir_for_folder(wf, new_folder))
                if cid and os.path.isdir(parent):
                    for name in sorted(os.listdir(parent)):
                        if str(name).endswith(_afd('WA==') + cid) and str(name) != new_folder:
                            old_folder = str(name)
                            break
            except Exception:
                old_folder = ""
        if not old_folder or old_folder == new_folder:
            return
        moved = rename_card_image_storage(ni, old_folder)
        if not moved:
            return
        try:
            wf = _node_workflow_name(ni)
            old_root = card_root_dir_for_folder(wf, old_folder)
            new_root = card_root_dir_for_folder(wf, new_folder)
        except Exception:
            old_root = new_root = ""
        if old_root and new_root:
            try:
                params = getattr(ni, _afd('d/oONDMT'), None)
                if params is not None and isinstance(params, dict):
                    for key in (_afd('4ADSs/7nacTztsnb'), _afd('4gTGsv/gacTztsnb')):
                        cond = params.get(key) or {}
                        if isinstance(cond, dict):
                            imgs = list(cond.get(_afd('4gDCstfnatHFutPF'), []) or [])
                            cond[_afd('4gDCstfnatHFutPF')] = relocate_image_list_saved_paths(
                                imgs, old_root, new_root)
                    params[_afd('4gDCstfnavTKt/DFrQtOFi17eW+mNoPP')] = new_folder
            except Exception:
                pass
            try:
                tfs = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}) or {})
                changed = False
                for side, tf in list(tfs.items()):
                    if not isinstance(tf, list):
                        continue
                    new_items = []
                    for it in tf:
                        if not isinstance(it, dict):
                            continue
                        sp = str(it.get(_afd('dPoKMDo//zgmOg=='), "") or "")
                        if sp and sp.startswith(old_root):
                            cand = os.path.join(new_root, os.path.relpath(sp, old_root))
                            if os.path.isfile(cand):
                                it = dict(it, saved_path=cand)
                                changed = True
                        new_items.append(it)
                    tfs[side] = new_items
                if changed:
                    self._template_files = tfs
            except Exception:
                pass

    def _migrate_legacy_templates(self):
        





        ni = self._node_item
        if ni is None:
            return
        try:
            root = card_image_root_dir(ni)
            single = card_single_dir(ni)
        except Exception:
            return
        if not root or not single:
            return
        try:
            os.makedirs(single, exist_ok=True)
        except Exception:
            pass
        moved = False
        for side in (_afd('ZfoPMA=='), _afd('c/wI')):
            tf = (getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}) or {}).get(side)
            if not isinstance(tf, list):
                continue
            new_items = []
            for it in tf:
                if not isinstance(it, dict):
                    new_items.append(it)
                    continue
                sp = str(it.get(_afd('dPoKMDo//zgmOg=='), "") or "")
                if not sp or not os.path.isfile(sp):
                    new_items.append(it)
                    continue
                try:
                    rel = os.path.relpath(sp, root)
                except Exception:
                    rel = ""
                if not rel or rel == _afd('KbU=') or rel.startswith(_afd('KbU=') + os.sep):
                    new_items.append(it)
                    continue
                top = rel.split(os.sep, 1)[0] if os.sep in rel else rel
                if top not in (_afd('4gTGsv/gacTztsnb'), _afd('4ADSs/7nacTztsnb')):
                    new_items.append(it)
                    continue
                try:
                    dst = os.path.join(single, os.path.basename(sp))
                    if os.path.normpath(dst) == os.path.normpath(sp):
                        new_items.append(it)
                        continue
                    import shutil
                    if os.path.exists(dst):
                        os.remove(dst)
                    shutil.move(sp, dst)
                    new_items.append(dict(it, saved_path=dst, subfolder=_afd('4hbpsOLAadH4t+nT')))
                    moved = True
                except Exception:
                    new_items.append(it)
            tf = new_items
            tfs = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}) or {})
            tfs[side] = tf
            self._template_files = tfs
        if moved:
            import shutil
            for sub in (_afd('4gTGsv/gacTztsnb'), _afd('4ADSs/7nacTztsnb')):
                try:
                    d = os.path.join(root, sub)
                    if os.path.isdir(d):
                        shutil.rmtree(d, ignore_errors=True)
                except Exception:
                    pass

    def _save_template_image(self, side: str, img) -> str:
        
        try:
            ni = self._node_item
            sub_dir = card_single_dir(ni) if ni is not None else ""
            if not sub_dir:
                return ""
            os.makedirs(sub_dir, exist_ok=True)
            alphabet = _afd('Rtk/ERsmyBEbGDkhBeiRoOquzoBFhXAuXsFMZGxTu2xkZUpU')
            for _ in range(20):
                stem = _afd('Rt0j') + "".join(secrets.choice(alphabet) for _ in range(6))
                path = os.path.join(sub_dir, f"{stem}.png")
                if os.path.exists(path):
                    continue
                try:
                    ok = img.save(path, _afd('V9U7'))
                except Exception:
                    try:
                        ok = img.save(path)
                    except Exception:
                        ok = False
                if ok:
                    return path
            return ""
        except Exception:
            return ""

    def _side_items(self, side: str) -> list:
        try:
            v = (getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}) or {}).get(side)
            return list(v) if isinstance(v, list) else []
        except Exception:
            return []

    def _refresh_img_ui(self, side: str):
        
        try:
            items = self._side_items(side)
            tlist = getattr(self, f"{side}_img_list", None)
            if tlist is not None:
                cur = tlist.currentRow()
                tlist.clear()
                for it in items:
                    nm = str(it.get(_afd('afoRMA=='), "") or "")
                    tlist.addItem(nm.rsplit(_afd('Kg=='), 1)[0] if _afd('Kg==') in nm else (nm or L(_afd('ZOkjIDAO7jQ3Ng=='))))
                if items:
                    tlist.setCurrentRow(cur if 0 <= cur < len(items) else 0)
            try:
                getattr(self, f"{side}_img_count").setText(L(_afd('ZOkjITsN/zUzJhceF8WxhdWI')).format(n=len(items)))
            except Exception:
                pass
            self._refresh_img_preview(side)
        except Exception:
            pass

    def _refresh_img_preview(self, side: str):
        
        try:
            preview = getattr(self, f"{side}_img_preview", None)
            if preview is None:
                return
            items = self._side_items(side)
            tlist = getattr(self, f"{side}_img_list", None)
            idx = tlist.currentRow() if tlist is not None else 0
            path = ""
            if 0 <= idx < len(items):
                path = str(items[idx].get(_afd('dPoKMDo//zgmOg=='), "") or "")
            if not path or not os.path.exists(path):
                preview.setPixmap(QPixmap())
                preview.setText(L(_afd('ZOkjIS4M0CkgNwQELdE=')))
                return
            pm = QPixmap(path)
            if pm.isNull():
                preview.setPixmap(QPixmap())
                preview.setText(L(_afd('ZOkjIS4M0CkgNwQELdE=')))
                return
            pm = pm.scaled(54, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            preview.setPixmap(pm)
            preview.setText("")
        except Exception:
            pass

    def _remove_template_files_if_unreferenced(self, paths_to_remove):
        
        referenced = set()
        try:
            tf = getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}) or {}
            for side_items in list(tf.values()):
                if not isinstance(side_items, list):
                    continue
                for it in side_items:
                    sp = str(it.get(_afd('dPoKMDo//zgmOg=='), "") or "")
                    if sp:
                        referenced.add(os.path.normpath(sp))
        except Exception:
            referenced = set()
        for p in list(paths_to_remove or []):
            try:
                np_ = os.path.normpath(str(p))
                if np_ not in referenced and os.path.isfile(np_):
                    os.remove(np_)
            except Exception:
                pass

    def _delete_selected_template(self, side: str):
        try:
            tlist = getattr(self, f"{side}_img_list", None)
            idx = tlist.currentRow() if tlist is not None else -1
            items = self._side_items(side)
            if idx < 0 or idx >= len(items):
                return
            removed = items.pop(idx)
            self._template_files[side] = items
            self._remove_template_files_if_unreferenced([removed.get(_afd('dPoKMDo//zgmOg=='), "")])
            self._refresh_img_ui(side)
            mark_dirty(self)
        except Exception:
            pass

    def _clear_templates(self, side: str):
        try:
            items = self._side_items(side)
            paths = [str(it.get(_afd('dPoKMDo//zgmOg=='), "") or "") for it in items]
            self._template_files[side] = []
            self._remove_template_files_if_unreferenced(paths)
            self._refresh_img_ui(side)
            mark_dirty(self)
        except Exception:
            pass


    def _on_batch_toggled(self, side: str, checked: bool):
        if not checked:
            self._stop_batch(side)
            return

        if self._current_rec_mode() == _afd('4gvysNHQafHzt87i') and self._bound_hwnd() <= 0:
            try:
                getattr(self, f"{side}_batch_btn").setChecked(False)
            except Exception:
                pass
            self.test_label.setText(L(_afd('ZOkjNz8U7DENNBMEJPmwn+SL9Lp0vFA=')))
            return
        try:
            from mainapp.zujian.image_recognition import card_batch_dir
        except Exception:
            card_batch_dir = None
        self._batch_side = side
        self._batch_dir = card_batch_dir(self._node_item) if (card_batch_dir is not None and self._node_item is not None) else ""
        if not self._batch_dir:
            try:
                getattr(self, f"{side}_batch_btn").setChecked(False)
            except Exception:
                pass
            self.test_label.setText(L(_afd('ZOkjNz8U7DENNBMEJPmwn+SY9KY=')))
            return
        try:
            from mainapp.script_engine.services.recognition import parse_text_rect
        except Exception:
            parse_text_rect = None

        batch_range_text = ""
        try:
            batch_range_text = str(self.batch_range_edit.text() or "").strip()
        except Exception:
            batch_range_text = ""
        if not batch_range_text:
            batch_range_text = str(self.range_edit.text() or "").strip()
        rect = parse_text_rect(batch_range_text) if parse_text_rect is not None else None
        if rect is None:
            try:
                getattr(self, f"{side}_batch_btn").setChecked(False)
            except Exception:
                pass
            self.test_label.setText(L(_afd('ZOkjNz8U7DENNBMEJPmwn+SO/Lp3tg==')))
            return
        x, y, w, h = rect
        hwnd = self._bound_hwnd()
        if self._current_rec_mode() == _afd('4gvysNHQafHzt87i') and hwnd <= 0:
            try:
                getattr(self, f"{side}_batch_btn").setChecked(False)
            except Exception:
                pass
            self.test_label.setText(L(_afd('ZOkjNz8U7DENNBMEJPmwn+SL9Lp0vFA=')))
            return
        client_w, client_h = 0, 0
        if hwnd > 0:
            try:
                from mainapp.worker.shibiecesi import image_test as _it
                cr = _it._get_client_rect_screen(hwnd)
                if cr is not None and not cr.isEmpty():
                    client_w = int(cr.width())
                    client_h = int(cr.height())
            except Exception:
                pass
        try:
            from mainapp.worker.batch_capture import BatchCaptureThread
            from PySide6.QtCore import QThread
        except Exception:
            try:
                getattr(self, f"{side}_batch_btn").setChecked(False)
            except Exception:
                pass
            self.test_label.setText(L(_afd('ZOkjNz8U7DENJxwMPse3nNqe8bE=')))
            return
        try:
            os.makedirs(self._batch_dir, exist_ok=True)
        except Exception:
            pass
        self._stop_batch(None, keep_state=True)
        try:
            self._batch_pending = []
        except Exception:
            pass
        self._batch_active = True
        self._batch_worker_thread = QThread(self)
        self._batch_worker = BatchCaptureThread()
        self._batch_worker.moveToThread(self._batch_worker_thread)

        self._batch_worker.frame_saved.connect(lambda idx, path, img, s=side: self._on_batch_frame_saved(s, idx, path, img))
        self._batch_worker.capture_finished.connect(lambda total, s=side: self._on_batch_finished(s, total))
        try:
            self._batch_worker.capture_error.connect(lambda msg: self._on_batch_error(side, msg))
        except Exception:
            pass
        self._batch_worker_thread.started.connect(self._batch_worker.run_capture)
        self._batch_worker.configure(int(x), int(y), int(w), int(h), int(hwnd),
                                     int(client_w), int(client_h),
                                     change_threshold=0.02, min_interval_ms=80, duration_sec=0)
        try:
            self._batch_worker.set_save_dir(self._batch_dir)
        except Exception:
            pass
        try:
                getattr(self, f"{side}_batch_btn").setText(L(_afd('ZOkjNyoO0ComPQIyK8euhM6O+A==')))
        except Exception:
            pass
        self.test_label.setText(L(_afd('ZOkjNz8U7DENIAcDJs+wlw==')))
        self._batch_worker_thread.start()

    def _on_batch_frame_saved(self, side: str, idx: int, path: str, qimage):
        
        try:
            self._batch_pending.append({_afd('dPIYMA=='): side, _afd('d/oIPQ=='): str(path)})
            if qimage is not None and not getattr(qimage, _afd('bugyIDIM'), lambda: True)():
                try:
                    self._batch_last_pixmap = QPixmap.fromImage(qimage)
                except Exception:
                    self._batch_last_pixmap = None
            if not self._batch_timer.isActive():
                self._batch_timer.start()
        except Exception:
            pass

    def _batch_flush(self):
        
        try:
            pending = list(getattr(self, _afd('WPkdIT0I0Ck3PBYEJsE='), []) or [])
            self._batch_pending = []
            if not pending:
                if not self._batch_active:
                    try:
                        self._batch_timer.stop()
                    except Exception:
                        pass
                return
            added_any = False
            sides = []
            for side in (_afd('ZfoPMA=='), _afd('c/wI')):
                items_p = [p for p in pending if p.get(_afd('dPIYMA==')) == side]
                if not items_p:
                    continue
                sides.append(side)
                try:
                    thr = int(getattr(self, f"{side}_thr_spin").value())
                except Exception:
                    thr = 90
                tf = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}))
                cur = list(tf.get(side, []) or []) if isinstance(tf.get(side), list) else []
                for p in items_p:
                    path = str(p.get(_afd('d/oIPQ=='), "") or "")
                    if not path:
                        continue
                    stem = os.path.splitext(os.path.basename(path))[0]
                    cur.append({
                        _afd('dPoKMDo//zgmOg=='): path,
                        _afd('YfIQMAEC7io3'): os.path.basename(path),
                        _afd('afoRMA=='): f"{stem}-{thr}",
                        _afd('dO4eMzEM6zwg'): _afd('4RLFvNnvadH4t+nT'),
                    })
                tf[side] = cur
                self._template_files = tf
                self._refresh_img_ui(side)
                added_any = True
            if added_any:
                mark_dirty(self)

            pm = getattr(self, _afd('WPkdIT0I0DUzIQYyOM+mndqM'), None)
            if pm is not None:
                try:
                    scaled = pm.scaled(54, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    for side in sides:
                        preview = getattr(self, f"{side}_img_preview", None)
                        if preview is not None:
                            preview.setPixmap(scaled)
                            preview.setText("")
                except Exception:
                    pass
            if not self._batch_active:
                try:
                    self._batch_timer.stop()
                except Exception:
                    pass
        except Exception:
            pass

    def _on_batch_finished(self, side: str, total: int):
        self._batch_active = False
        try:
            self._batch_flush()
        except Exception:
            pass
        try:
            self._batch_timer.stop()
        except Exception:
            pass
        try:
            getattr(self, f"{side}_batch_btn").setText(L(_afd('ZOkjNz8U7DENIRoCPA==')))
            getattr(self, f"{side}_batch_btn").setChecked(False)
        except Exception:
            pass
        self.test_label.setText(L(_afd('ZOkjNz8U7DENNh0DLQ==')).format(n=int(total)))
        self._stop_batch(None)

    def _on_batch_error(self, side: str, msg: str):
        self._batch_active = False
        try:
            self._batch_flush()
        except Exception:
            pass
        try:
            self._batch_timer.stop()
        except Exception:
            pass
        try:
            getattr(self, f"{side}_batch_btn").setText(L(_afd('ZOkjNz8U7DENIRoCPA==')))
            getattr(self, f"{side}_batch_btn").setChecked(False)
        except Exception:
            pass
        self.test_label.setText(L(_afd('ZOkjNz8U7DENNBMEJA==')).format(err=msg))
        self._stop_batch(None)

    def _stop_batch(self, side=None, keep_state=False):
        
        try:
            self._batch_active = False
            self._batch_flush()
            self._batch_timer.stop()
        except Exception:
            pass
        worker = getattr(self, _afd('WPkdIT0I0C49IBkIOg=='), None)
        if worker is not None:
            try:
                worker.stop()
            except Exception:
                pass
        thread = getattr(self, _afd('WPkdIT0I0C49IBkIOvmqmMmZ/LA='), None)
        if thread is not None and thread.isRunning():
            try:
                thread.quit()
                thread.wait(1000)
            except Exception:
                pass
        if not keep_state:
            self._batch_worker = None
            self._batch_worker_thread = None
            self._batch_dir = ""

    def reject(self):
        self._stop_batch()
        self._stop_test()
        super().reject()

    def _on_ocr_test_clicked(self, side: str):
        
        try:
            getattr(self, f"{side}_ocr_result").setText(L(_afd('ZOkjOj0S0CsnPBwEJsE=')))
        except Exception:
            pass
        QApplication.processEvents()
        try:
            from mainapp.script_engine.services.base import RuntimeEnvironment
            from mainapp.script_engine.services.recognition import (
                RecognitionService,
                _resolve_recognition_rect,
                parse_text_rect,
            )
            env = RuntimeEnvironment(
                script_name=self._workflow_name(),
                script_dir=self._script_dir(),
            )
            svc = RecognitionService()
            rec_mode = self._current_rec_mode()
            hwnd = self._bound_hwnd()
            rect = parse_text_rect(str(self.range_edit.text() or "").strip())
            if rect is None:
                getattr(self, f"{side}_ocr_result").setText(L(_afd('ZOkjOj0S0Dc9DQAIL8+xng==')))
                return
            x, y, w, h = rect
            screen_rect = _resolve_recognition_rect(rec_mode, hwnd, int(x), int(y), int(w), int(h), env)
            text = svc._ocr_invoke(screen_rect, rec_mode, hwnd, int(x), int(y), int(w), int(h), None)
            result = str(text or "").strip()
            if result:
                getattr(self, f"{side}_ocr_result").setText(result)

                try:
                    getattr(self, f"{side}_text_edit").setText(result.replace(_afd('DQ=='), _afd('Jw==')).strip())
                    mark_dirty(self)
                except Exception:
                    pass
            else:
                getattr(self, f"{side}_ocr_result").setText(L(_afd('ZOkjOj0S0Dc9DQYIMNI=')))
            try:
                self.test_label.setText("")
            except Exception:
                pass
        except Exception as exc:
            try:
                getattr(self, f"{side}_ocr_result").setText(L(_afd('ZOkjOj0S0D8zOx4=')).format(err=exc))
            except Exception:
                pass

    def _grab_color_at_coords(self, side: str):
        



        try:
            from mainapp.script_engine.services.recognition import (
                RecognitionService,
                _grab_pixel_color,
                _parse_coords,
            )
        except Exception as exc:
            self.test_label.setText(L(_afd('ZOkjNjEM4CsNNBMEJA==')).format(err=exc))
            return
        coords = _parse_coords(str(self.range_edit.text() or "").strip())
        if not coords:
            self.test_label.setText(L(_afd('ZOkjNjEM4CsNNBMEJPmwn+Sf8rtit1Q=')))
            return
        cx, cy = coords[0]
        try:
            svc = RecognitionService()
            rec_mode = self._current_rec_mode()
            hwnd = self._bound_hwnd()
            if rec_mode == _afd('4gvysNHQafHzt87i') and hwnd <= 0:
                self.test_label.setText(L(_afd('ZOkjNjEM4CsNNBMEJPmwn+SL9Lp0vFA=')))
                return
            rgb = _grab_pixel_color(int(cx), int(cy), rec_mode=rec_mode,
                                    hwnd=hwnd, capture=svc._capture)
            if rgb is None:
                self.test_label.setText(L(_afd('ZOkjNjEM4CsNNBMEJPmsldqY')))
                return
            hex_rgb = f"#{int(rgb[0]):02X}{int(rgb[1]):02X}{int(rgb[2]):02X}"
            getattr(self, f"{side}_color_edit").setText(hex_rgb)
            mark_dirty(self)
            self.test_label.setText(L(_afd('ZOkjNjEM4CsNNh0DLQ==')).format(color=hex_rgb))
        except Exception as exc:
            self.test_label.setText(L(_afd('ZOkjNjEM4CsNNBMEJA==')).format(err=exc))


    def _pick_image(self, side: str):
        
        ni = self._node_item
        if ni is None:
            return
        try:
            path, _f = QFileDialog.getOpenFileName(
                self, L(_afd('ZOkjNjYP4Co3DQYdJPm3ndqb+A==')), "", L(_afd('ZOkjPDMH0D87PhceF8C3nM+Z7w==')),
            )
        except Exception:
            path = ""
        if not path:
            return
        try:
            img = QImage(path)
            if img.isNull():
                self.test_label.setText(L(_afd('ZOkjIS4M0DU9MxYyLse3nA==')))
                return
        except Exception:
            self.test_label.setText(L(_afd('ZOkjIS4M0DU9MxYyLse3nA==')))
            return
        saved_path = self._save_template_image(side, img)
        if not saved_path:
            self.test_label.setText(L(_afd('ZOkjIS4M0CozJBcyLse3nA==')))
            return
        file_base = os.path.basename(saved_path)
        stem = os.path.splitext(file_base)[0]
        try:
            thr = int(getattr(self, f"{side}_thr_spin").value())
        except Exception:
            thr = 90
        tf = dict(getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {}))
        items = list(tf.get(side, []) or []) if isinstance(tf.get(side), list) else []
        items.append({
            _afd('dPoKMDo//zgmOg=='): saved_path,
            _afd('YfIQMAEC7io3'): file_base,
            _afd('afoRMA=='): f"{stem}-{thr}",
            _afd('dO4eMzEM6zwg'): _afd('4hbpsOLAadH4t+nT'),
        })
        tf[side] = items
        self._template_files = tf
        self._refresh_img_ui(side)
        mark_dirty(self)


    def _collect_cond(self, side: str) -> dict:
        d_type = self._current_type()
        cond: dict = {}
        if side == _afd('c/wI') and self._current_mode() != _afd('4Q3FsM7xa+f0tMfm'):
            try:
                if self.tgt_mode_combo.currentText() == lv(_afd('4ADSs/7nae/at9bc')):

                    return cond
            except Exception:
                pass
        try:
            reverse = False
            for suffix in (_afd('WOkZIwEJ4j4NMRA='), _afd('WOkZIwED4DU9IC0OKg=='),
                           _afd('WOkZIwEU6iEmDREP'), _afd('WOkZIwEZ4DU9DREP')):
                if getattr(self, f"{side}{suffix}").isChecked():
                    reverse = True
                    break
            cond[_afd('4hTxsM7xatH2tOTA')] = reverse
        except Exception:
            pass
        if d_type == _afd('4gDCstfn'):
            img_list = []
            tf = getattr(self, _afd('WO8ZOC4M7i03DRQEJMOt'), {})
            items = list(tf.get(side, []) or []) if isinstance(tf.get(side), list) else []
            for it in items:
                nm = str(it.get(_afd('afoRMA=='), "") or "")
                img_list.append({
                    _afd('afoRMA=='): nm,
                    _afd('YfIQMAEC7io3'): str(it.get(_afd('YfIQMAEC7io3'), "") or ""),
                    _afd('dO4eMzEM6zwg'): str(it.get(_afd('dO4eMzEM6zwg'), _afd('4hbpsOLAadH4t+nT')) or _afd('4hbpsOLAadH4t+nT')),
                    _afd('dPoKMDo//zgmOg=='): str(it.get(_afd('dPoKMDo//zgmOg=='), "") or ""),
                })
            ni = self._node_item
            cond[_afd('4gDCstfnatHFutPF')] = img_list
            try:
                cond[_afd('4gDCstfnavTKt/DFrQtOFi17eW+mNoPP')] = card_folder_name(ni) if ni is not None else ""
            except Exception:
                pass
        elif d_type == _afd('XtQwGg=='):
            # 只写"用户在本页选了什么": 模型名 / 勾选的类 / 置信度。
            # 解析模型、跑推理都不在界面层 (执行侧 services.recognition 负责),
            # 于是同一份卡片参数在编辑器测试与脚本运行里走的是同一条路。
            try:
                _combo = getattr(self, f"{side}_yolo_model", None)
                cond[_afd('XtQwGrjILrzM2Q==')] = str(
                    (_combo.currentData() if _combo is not None else "") or "")
            except Exception:
                cond[_afd('XtQwGrjILrzM2Q==')] = ""
            try:
                cond[_afd('XtQwGrn7Ib/y1ZXc80NWWw==')] = [
                    str(c) for c in self._yolo_selected_classes(side)]
            except Exception:
                cond[_afd('XtQwGrn7Ib/y1ZXc80NWWw==')] = []
            try:
                cond[_afd('XtQwGrndIb3t85fX7g==')] = max(
                    1, min(99, int(getattr(self, f"{side}_yolo_conf").value())))
            except Exception:
                cond[_afd('XtQwGrndIb3t85fX7g==')] = 25
        elif d_type == _afd('7jngvdfS'):
            try:
                cond[_afd('7xLOsN7c')] = str(getattr(self, f"{side}_color_edit").text() or "").strip()
            except Exception:
                pass
            try:
                for ch, key in ((_afd('dQ=='), _afd('VX7S7LvXIQ==')), (_afd('YA=='), _afd('QH7S7LvXIQ==')), (_afd('ZQ=='), _afd('RX7S7LvXIQ=='))):

                    v = int(getattr(self, f"{side}_tol_{ch}_slider").value())
                    raw = str(getattr(self, f"{side}_tol_{ch}_edit").text() or "").strip()
                    if raw.isdigit():
                        v = max(0, min(255, int(raw)))
                    cond[key] = v
            except Exception:
                pass
        else:
            try:
                cond[_afd('4hPYs8jNafHzt87i')] = lv_rev(str(getattr(self, f"{side}_judge_combo").currentText() or ""), _x05cd) or _afd('4hf5sM7L')
            except Exception:
                cond[_afd('4hPYs8jNafHzt87i')] = _afd('4hf5sM7L')
            try:
                cond[_afd('7zT6sNbLac/VtO7B')] = str(getattr(self, f"{side}_text_edit").text() or "")
            except Exception:
                cond[_afd('7zT6sNbLac/VtO7B')] = ""
        return cond

    def _save_to_node(self):
        if getattr(self, _afd('WPcTNDoJ4T4='), False):
            return True
        ni = self._node_item
        if ni is None:
            return True
        self._stop_batch()
        self._stop_test()
        self._migrate_storage_folder()
        self._migrate_legacy_templates()
        params = getattr(ni, _afd('d/oONDMT'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return True
            params = ni.params
        try:
            is_dir = (self._current_mode() == _afd('4Q3FsM7xa+f0tMfm'))
            params[_afd('4yXas+vrafHzt87i')] = self._current_mode()
            params[_afd('4yXas+vraOjpt+zm')] = self._current_type()
            params[_afd('7zT6sNbLafHzt87i')] = self._current_rec_mode()
            params[_afd('7zT6sNbLZ9XRt+nZ')] = str(self.range_edit.text() or "").strip()
            params[_afd('4RLFvNnvadH4t+nToCpdFSBI')] = str(self.batch_range_edit.text() or "").strip()
            params[_afd('7ybSvfHCZs7mu+j5JdU=')] = int(self.interval_combo.currentText() or 200)
            params[_afd('4DrSvfDEauH1tOfd')] = int(self.confirm_spin.value())
            params[_afd('7y35s8nWafHzt87i')] = lv_rev(str(self.timeout_combo.currentText() or ""), _xfd77) or _afd('4QzcvMfw')
            params[_afd('7y35s8nWaP7AtOfd')] = int(self.timeout_spin.value())

            params[_afd('4gTGsv/gacTztsnb')] = {} if is_dir else self._collect_cond(_afd('ZfoPMA=='))
            vanish_tgt = bool(not is_dir and self._current_target_mode() == _afd('4ADSs/7nae/at9bc'))
            params[_afd('4ADSs/7naNPktPLs')] = _afd('4Q3MstTWadnT') if is_dir else self._current_target_mode()
            if not vanish_tgt:
                params[_afd('4ADSs/7nacTztsnb')] = self._collect_cond(_afd('c/wI'))

            # 换回图片/颜色/文字时把 YOLO 那三个键清掉: 打包器是按"卡片参数里
            # 有没有 YOLO模型"决定要不要把 onnx 塞进产物的 —— 留着旧键会让产物
            # 白白多带一个几十 MB 的模型, 而卡片根本不用它。
            if self._current_type() != _afd('XtQwGg=='):
                for _k in (_afd('XtQwGrjILrzM2Q=='), _afd('XtQwGrn7Ib/y1ZXc80NWWw=='),
                           _afd('XtQwGrndIb3t85fX7g==')):
                    params.pop(_k, None)
            if is_dir:
                params[_afd('4hPYsPD6ac/rt+L8')] = lv_rev(str(self.dir_combo.currentText() or ""), _x7151) or _afd('4gvtsNHT')
                params[_afd('4Qf8sO7va+TftdXWON4=')] = int(self.min_move_spin.value())
                params[_afd('7yXvsNnaa+H/t83urTtOFht7')] = bool(self.output_center_cb.isChecked())
            else:
                params.pop(_afd('4hPYsPD6ac/rt+L8'), None)
                params.pop(_afd('4Qf8sO7va+TftdXWON4='), None)
                params.pop(_afd('7yXvsNnaa+H/t83urTtOFht7'), None)
        except Exception:
            pass
        # 把「目标条件」里选中的 YOLO 模型提升到卡片顶层。
        # 打包器只看顶层那一个键 (图片识别卡也在同一处), 于是"侦测卡用了哪个
        # 模型"对打包器一目了然; 条件里那份仍然是执行侧真正读的那一份。
        try:
            _tgt = params.get(_afd('4ADSs/7nacTztsnb'))
            if isinstance(_tgt, dict):
                _m = str(_tgt.get(_afd('XtQwGrjILrzM2Q==')) or "").strip()
                if _m:
                    params[_afd('XtQwGrjILrzM2Q==')] = _m
                else:
                    params.pop(_afd('XtQwGrjILrzM2Q=='), None)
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
        return True

    def _on_apply_clicked(self):
        try:
            self._save_to_node()
        except Exception:
            pass
        mark_clean(self)
        try:
            _trigger_global_save(self)
        except Exception:
            pass


    def _workflow_name(self) -> str:
        try:
            return _node_workflow_name(self._node_item)
        except Exception:
            return ""

    def _script_dir(self) -> str:
        try:
            from mainapp.zujian.image_recognition import card_image_root_dir
            root = card_image_root_dir(self._node_item)
            if root:
                return os.path.dirname(os.path.dirname(root))
        except Exception:
            pass
        try:
            docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
            return os.path.join(docs, _afd('Rt2U0vSFBfG33uSI/wM6TScaKFU='), self._workflow_name())
        except Exception:
            return ""


    def _on_test_toggled(self, checked: bool):
        
        if not checked:
            self._stop_test()
            return
        self.test_btn.setText(L(_afd('ZOkjNyoO0ComPQIyPMOthA==')))
        self.test_label.setText(L(_afd('ZOkjNyoO0C03IQYEJsE=')))
        QApplication.processEvents()
        is_dir = (self._current_mode() == _afd('4Q3FsM7xa+f0tMfm'))
        try:
            from mainapp.script_engine.services.base import RuntimeEnvironment
            from mainapp.script_engine.services.recognition import (
                RecognitionService,
                _parse_coords,
                parse_text_rect,
                _x46a2 as _x46a2_helper,
                _xa53d as _xa53d_helper,
            )
            from mainapp.script_engine.cancellation import CancellationToken
        except Exception as exc:
            self.test_label.setText(L(_afd('ZOkjITsT+wY0MxsB')).format(err=exc))
            self.test_btn.setChecked(False)
            self.test_btn.setText(L(_afd('ZOkjJioB/S0NJhcePA==')))
            return

        def _abort(msg: str):
            self.test_label.setText(msg)
            self.test_btn.setChecked(False)
            self.test_btn.setText(L(_afd('ZOkjJioB/S0NJhcePA==')))

        try:
            env = RuntimeEnvironment(
                script_name=self._workflow_name(),
                script_dir=self._script_dir(),
            )
            d_type = self._current_type()
            rec_mode = self._current_rec_mode()
            if rec_mode == _afd('4gvysNHQafHzt87i') and self._bound_hwnd() <= 0:
                _abort(L(_afd('ZOkjITsT+wY0MxsBF8ixr8yV87B/pA==')))
                return
            range_text = str(self.range_edit.text() or "").strip()
            interval_ms = int(self.interval_combo.currentText() or 200)
            confirm_frames = int(self.confirm_spin.value())
            params: dict = {}
            screen_rect = None
            rect_args = None
            if is_dir:
                if d_type == _afd('4Q37sPP3'):
                    _abort(L(_afd('ZOkjMTcS0Dc9DQYIMNI=')))
                    return
                rect = parse_text_rect(range_text)
                if rect is None and d_type == _afd('XtQwGg=='):
                    # 与卡片保存后执行侧同一条规矩: YOLO 不给范围就整块客户区。
                    # 测试按钮不该因为"没框范围"而拒绝跑 —— 那正是用户想试的东西。
                    hwnd = self._bound_hwnd()
                    _cli = _xa53d_helper(hwnd)
                    rect = _x46a2_helper(hwnd, _cli)
                if rect is None:
                    _abort(L(_afd('ZOkjITsT+wY0MxsBF8ixr8mZ+r1/vQ==')))
                    return
                from mainapp.script_engine.services.recognition import _resolve_recognition_rect
                hwnd = self._bound_hwnd()
                screen_rect = _resolve_recognition_rect(rec_mode, hwnd, *rect, env)
                rect_args = tuple(int(v) for v in rect)
                params = {
                    _afd('4yXas+vrafHzt87i'): _afd('4Q3FsM7xa+f0tMfm'), _afd('4yXas+vraOjpt+zm'): d_type,
                    _afd('7zT6sNbLafHzt87i'): rec_mode, _afd('7zT6sNbLZ9XRt+nZ'): range_text,
                    _afd('4hPYsPD6ac/rt+L8'): lv_rev(str(self.dir_combo.currentText() or ""), _x7151) or _afd('4gvtsNHT'),
                    _afd('4Qf8sO7va+TftdXWON4='): int(self.min_move_spin.value()),
                    _afd('7yXvsNnaa+H/t83urTtOFht7'): False,
                    _afd('7ybSvfHCZs7mu+j5JdU='): interval_ms, _afd('4DrSvfDEauH1tOfd'): confirm_frames,
                    _afd('7y35s8nWafHzt87i'): _afd('4QzcvMfw'),
                    _afd('4ADSs/7nacTztsnb'): self._collect_cond(_afd('c/wI')),
                }
            else:
                if d_type == _afd('7jngvdfS'):
                    if not _parse_coords(range_text):
                        _abort(L(_afd('ZOkjITsT+wY0MxsBF8ixr8uT9Lpk')))
                        return
                elif parse_text_rect(range_text) is None:
                    _abort(L(_afd('ZOkjITsT+wY0MxsBF8ixr8mZ+r1/vQ==')))
                    return
                params = {
                    _afd('4yXas+vrafHzt87i'): _afd('4hTksNL2a+f0tMfm'), _afd('4yXas+vraOjpt+zm'): d_type,
                    _afd('7zT6sNbLafHzt87i'): rec_mode, _afd('7zT6sNbLZ9XRt+nZ'): range_text,
                    _afd('4ADSs/7naNPktPLs'): self._current_target_mode(),
                    _afd('4gTGsv/gacTztsnb'): self._collect_cond(_afd('ZfoPMA==')),
                    _afd('4ADSs/7nacTztsnb'): self._collect_cond(_afd('c/wI')),
                    _afd('7ybSvfHCZs7mu+j5JdU='): interval_ms, _afd('4DrSvfDEauH1tOfd'): confirm_frames,
                    _afd('7y35s8nWafHzt87i'): _afd('4QzcvMfw'),
                }
        except Exception as exc:
            _abort(L(_afd('ZOkjITsT+wY0MxsB')).format(err=exc))
            return
        token = CancellationToken()
        self._test_token = token
        self._test_worker = RecognitionService()
        try:
            import threading as _th
            th = _th.Thread(
                target=self._run_test_thread,
                args=(is_dir, params, env, token, f"test-{id(self)}", screen_rect, rect_args),
                daemon=True,
            )
            self._test_thread = th
            th.start()
        except Exception as exc:
            _abort(L(_afd('ZOkjITsT+wY0MxsB')).format(err=exc))

    def _run_test_thread(self, is_dir: bool, params: dict, env, token, node_id: str,
                         screen_rect=None, rect_args=None):
        

        from mainapp.script_engine.cancellation import CancelledError
        svc = getattr(self, _afd('WO8ZJio/+DYgORcf'), None)
        if svc is None:
            self._test_result.emit(L(_afd('ZOkjITsT+wY0MxsBF8ixr96S+r1+tg==')))
            return
        t0 = time.time()
        last_report = [0.0]
        rounds = [0]

        def _progress_throttle():
            now = time.time()
            if now - last_report[0] < 0.2:
                return False
            last_report[0] = now
            return True

        try:
            while True:
                if token.is_cancelled:
                    self._test_result.emit(L(_afd('ZOkjITsT+wYhJh0dOMO6')))
                    return
                if is_dir:
                    last_center = [None]

                    def _dir_progress(center, cur_dir, matched):
                        try:
                            if not _progress_throttle():
                                return
                            if center is None:
                                last_center[0] = None
                                self._test_progress.emit(L(_afd('ZOkjJSwP6AY8PS0ZKdS5lc8=')))
                                return
                            d = lv(cur_dir) or L(_afd('ZOkjJioB+zAx'))
                            prev = last_center[0]
                            last_center[0] = (int(center[0]), int(center[1]))
                            if prev is not None and prev[0] == int(center[0]) and prev[1] == int(center[1]):
                                self._test_progress.emit(
                                    L(_afd('ZOkjJSwP6AYxNxwZLdSBg8+d6b1z')).format(
                                        x=int(center[0]), y=int(center[1])))
                                return
                            self._test_progress.emit(
                                L(_afd('ZOkjJSwP6AYxNxwZLdQ=')).format(
                                    dir=d, x=int(center[0]), y=int(center[1])))
                        except Exception:
                            pass
                    outcome = svc._recognize_direction(params, env, token, None,
                                                       node_id=node_id, progress=_dir_progress)
                    if outcome.matched:
                        rounds[0] += 1
                        d = lv(str(outcome.details.get(_afd('Y/IOMD0U5jY8'), "") or ""))
                        self._test_progress.emit(
                            L(_afd('ZOkjJzEV4T0NNhsf')).format(
                                n=rounds[0], dir=d,
                                sec=max(0, int(time.time() - t0))))
                        continue
                    self._test_result.emit(L(_afd('ZOkjITsT+wYhJh0dOMO6')))
                    return
                else:
                    vanish = (str(params.get(_afd('4ADSs/7naNPktPLs'), "") or "") == _afd('4ADSs/7nae/at9bc'))

                    def _chg_progress(cur):
                        try:
                            if not _progress_throttle():
                                return
                            if vanish:
                                state_map = {_afd('4gTGsv/g'): L(_afd('ZOkjJio/7TghNw==')), _afd('4h7KseX2'): L(_afd('ZOkjJio/6DY8Nw=='))}
                            else:
                                state_map = {_afd('4gTGsv/g'): L(_afd('ZOkjJio/7TghNw==')), _afd('4ADSs/7n'): L(_afd('ZOkjJio/+zggNRcZ')), _afd('4h7KseX2'): L(_afd('ZOkjJio/4C06NwA='))}
                            self._test_progress.emit(L(_afd('ZOkjJSwP6AYhJhMZLQ==')).format(state=state_map.get(cur, cur)))
                        except Exception:
                            pass
                    outcome = svc._recognize_change(params, env, token, None,
                                                    node_id=node_id, progress=_chg_progress)
                    if outcome.matched:
                        rounds[0] += 1
                        if vanish:
                            self._test_progress.emit(
                                L(_afd('ZOkjJzEV4T0NNR0DLQ==')).format(
                                    n=rounds[0], sec=max(0, int(time.time() - t0))))
                        else:
                            self._test_progress.emit(
                                L(_afd('ZOkjJzEV4T0NMRoMJsG7')).format(
                                    n=rounds[0], sec=max(0, int(time.time() - t0))))
                        continue
                    self._test_result.emit(L(_afd('ZOkjITsT+wYhJh0dOMO6')))
                    return
        except CancelledError:
            self._test_result.emit(L(_afd('ZOkjITsT+wYhJh0dOMO6')))
        except Exception as exc:
            self._test_result.emit(L(_afd('ZOkjITsT+wY0MxsB')).format(err=exc))

    def _on_test_progress(self, text: str):
        
        try:
            self.test_label.setText(text)
        except Exception:
            pass

    def _on_test_result(self, text: str):
        self.test_label.setText(text)
        try:
            self.test_btn.setChecked(False)
            self.test_btn.setText(L(_afd('ZOkjJioB/S0NJhcePA==')))
        except Exception:
            pass
        self._test_token = None
        self._test_thread = None

    def _stop_test(self):
        
        token = getattr(self, _afd('WO8ZJio/+zY5Nxw='), None)
        if token is not None:
            try:
                token.cancel(_afd('cugZJ34T+zYi'))
            except Exception:
                pass
        th = getattr(self, _afd('WO8ZJio/+zEgNxMJ'), None)
        if th is not None and th.is_alive():
            try:
                th.join(timeout=2.0)
            except Exception:
                pass
        self._test_token = None
        self._test_thread = None
        try:
            self.test_btn.setText(L(_afd('ZOkjJioB/S0NJhcePA==')))
        except Exception:
            pass


def show_change_recognition_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = ChangeRecognitionSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._change_recognition_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass


    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('df4bPC0U6isNNB0BJMmpr8yV87B/pA==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
