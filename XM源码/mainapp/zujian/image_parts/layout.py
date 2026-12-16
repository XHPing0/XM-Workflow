"""窗口选择、截图范围、预览、输出配置和控件信号。"""
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFrame, QGraphicsOpacityEffect, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QProgressBar, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)
from mainapp.zujian.dialog_behavior import _trigger_global_save, mark_clean, mark_dirty
from mainapp.zujian.lang_table import t as L, v as lv
from mainapp.zujian.window_target_selector import WindowTargetSelector
from .widgets import _ArrowComboBox, _xf7d4


class ImageForm:
    def _build_window_selector(self, root):
        target_group = QGroupBox(L('dlg_target_window'))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 8, 8, 8)
        target_layout.setSpacing(6)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=['识别范围', '图片范围', '图片列表'],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.screenshot_btn,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group)

        try:
            self.target_selector.checkbox.toggled.connect(
                lambda _=False: self._update_whole_window_btn_state())
            self.target_selector.combo.currentIndexChanged.connect(
                lambda _=0: self._update_whole_window_btn_state())
        except Exception:
            pass

    def _build_capture_controls(self, shot_layout, content_w):
        self._top_mode_row = QHBoxLayout()
        self._top_mode_row.setContentsMargins(0, 0, 0, 0)
        self._top_mode_row.setSpacing(6)
        mode_lab = QLabel(L('dlg_img_shot_mode'))
        mode_lab.setFixedWidth(60)
        self.shot_mode_combo = _ArrowComboBox()
        self.shot_mode_combo.addItems([lv(x) for x in ['单张截图', '批量截图', 'YOLO模型']])
        self.shot_mode_combo.setFixedWidth(120)
        try:
            self.shot_mode_combo.setToolTip(L('dlg_img_shot_mode_yolo_tip'))
        except Exception:
            pass
        self._top_mode_row.addWidget(mode_lab)
        self._top_mode_row.addWidget(self.shot_mode_combo)

        self.whole_window_btn = QPushButton(L('yl_cap_region_full'))
        self.whole_window_btn.setFixedWidth(72)
        self.whole_window_btn.setFixedHeight(28)
        try:
            self.whole_window_btn.setToolTip(L('dlg_img_whole_window_tip'))
        except Exception:
            pass
        self.pick_range_btn = QPushButton(L('dlg_range'))
        # 宽度按文案自适应: 挂上快捷键后缀以后是「范围（Ctrl+Shift+F12）」这种长
        # 文案, 固定 72 会被切掉; 72 = 老设计宽, 只当最小宽度。
        self.pick_range_btn.setMinimumWidth(72)
        self.pick_range_btn.setFixedHeight(28)
        self.screenshot_btn = QPushButton(L('dlg_img_screenshot'))
        self.screenshot_btn.setMinimumWidth(72)
        self.screenshot_btn.setFixedHeight(28)

        self._top_mode_row.addStretch(1)
        self._top_mode_row.addWidget(self.whole_window_btn)
        self._top_mode_row.addWidget(self.pick_range_btn)
        self._top_mode_row.addWidget(self.screenshot_btn)

        self._top_row_container = QWidget()
        _top_row_wrap = QHBoxLayout()
        _top_row_wrap.setContentsMargins(0, 0, 0, 0)
        _top_row_wrap.setSpacing(0)
        _top_row_wrap.addLayout(self._top_mode_row)
        self._top_row_container.setLayout(_top_row_wrap)
        try:
            self._top_row_container.setMaximumWidth(int(content_w))
        except Exception:
            pass
        shot_layout.addWidget(self._top_row_container)

    def _build_batch_progress(self, shot_layout, batch_row):
        self.batch_start_btn = QPushButton(L('dlg_start'))
        try:
            self.batch_start_btn.setCheckable(True)
        except Exception:
            pass
        try:
            self.batch_start_btn.setMinimumWidth(72)
        except Exception:
            pass
        try:
            # 文案要带快捷键后缀 (开始（F10） / 停止（F10）), 所以走统一那支方法。
            self.batch_start_btn.toggled.connect(
                lambda _on=False: self._update_batch_start_btn_text())
        except Exception:
            pass

        batch_row.addWidget(self.batch_start_btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        shot_layout.addWidget(self._batch_row_container)

        self._progress_container = QWidget()
        progress_row = QHBoxLayout(self._progress_container)
        progress_row.setContentsMargins(0, 0, 0, 0)
        progress_row.setSpacing(6)
        self.progress_label = QLabel(L('dlg_img_preparing'))
        try:
            self.progress_label.setFixedWidth(96)
        except Exception:
            pass
        progress_row.addWidget(self.progress_label, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.progress_bar = QProgressBar()
        try:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self.progress_bar.setFixedHeight(16)
            self.progress_bar.setTextVisible(True)
        except Exception:
            pass
        progress_row.addWidget(self.progress_bar, 1)
        try:
            self._progress_container.setVisible(False)
        except Exception:
            pass
        shot_layout.addWidget(self._progress_container)

    def _build_range_fields(self, shot_layout, content_w):
        rec_row = QHBoxLayout()
        rec_row.setContentsMargins(0, 0, 0, 0)
        rec_row.setSpacing(6)
        rec_lab = QLabel(L('dlg_rec_range'))
        rec_lab.setFixedWidth(60)
        self.rec_range_edit = QLineEdit()
        try:
            self.rec_range_edit.setPlaceholderText('x,y,w,h')
        except Exception:
            pass
        rec_row.addWidget(rec_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        try:
            self.rec_range_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        rec_row.addWidget(self.rec_range_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        rec_row.addStretch(1)
        shot_layout.addLayout(rec_row)

        self._rec_range_label = rec_lab
        self._shot_row_labels = []

        img_row = QHBoxLayout()
        img_row.setContentsMargins(0, 0, 0, 0)
        img_row.setSpacing(6)
        img_lab = QLabel(L('dlg_img_range'))
        img_lab.setFixedWidth(60)
        self.img_range_edit = QLineEdit()
        try:
            self.img_range_edit.setPlaceholderText('x,y,w,h')
        except Exception:
            pass
        img_row.addWidget(img_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        try:
            self.img_range_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        img_row.addWidget(self.img_range_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        img_row.addStretch(1)
        shot_layout.addLayout(img_row)
        self._shot_row_labels.append(img_lab)

        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(6)
        name_lab = QLabel(L('dlg_img_name'))
        name_lab.setFixedWidth(60)
        self.image_names_edit = QLineEdit()
        try:
            self.image_names_edit.setPlaceholderText(L('dlg_img_names_ph'))
        except Exception:
            pass
        name_row.addWidget(name_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        try:
            self.image_names_edit.setFixedWidth(content_w - 66)
        except Exception:
            pass
        name_row.addWidget(self.image_names_edit, 0, Qt.AlignLeft | Qt.AlignVCenter)
        name_row.addStretch(1)
        shot_layout.addLayout(name_row)
        self._shot_row_labels.append(name_lab)

    def _build_previews(self, shot_layout, preview_panel_w, preview_panel_h):
        preview_lab = QLabel(L('dlg_img_preview'))
        self.preview_lab = preview_lab
        shot_layout.addWidget(preview_lab, 0, Qt.AlignLeft)
        preview_row = QHBoxLayout()
        preview_row.setContentsMargins(0, 0, 0, 0)
        preview_row.setSpacing(8)

        self.preview_frame = QFrame()
        self.preview_frame.setObjectName('PreviewFrameSingle')
        try:
            self.preview_frame.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(6, 6, 6, 6)
        preview_layout.setSpacing(0)
        self.preview_label = _xf7d4(self, image_index=None, object_name='SingleImage')
        self.preview_label.setText(L('dlg_img_no_preview'))
        try:
            self.preview_label.setProperty('placeholder', True)
        except Exception:
            pass
        try:
            self.preview_label.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        try:
            self.preview_label.setWordWrap(True)
        except Exception:
            pass
        self.preview_scroll = QScrollArea()
        try:
            self.preview_scroll.setWidgetResizable(False)
            self.preview_scroll.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        except Exception:
            pass
        try:
            self.preview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.preview_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        except Exception:
            pass
        try:
            self.preview_scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.preview_scroll.setFixedSize(preview_panel_w - 12, preview_panel_h - 12)
        except Exception:
            pass
        self.preview_label.setMinimumSize(1, 1)
        self.preview_scroll.setWidget(self.preview_label)
        try:
            self.preview_scroll.viewport().installEventFilter(self)
        except Exception:
            pass
        preview_layout.addWidget(self.preview_scroll)
        self.preview_frame.setLayout(preview_layout)
        self.preview_frame.setFixedSize(preview_panel_w, preview_panel_h)
        preview_row.addWidget(self.preview_frame, 0, Qt.AlignLeft)
        try:
            QTimer.singleShot(0, self._update_preview_placeholder_geometry)
        except Exception:
            pass

        self._batch_panel_w = int(preview_panel_w)
        self._batch_panel_h = int(preview_panel_h)

        self.batch_frame = QFrame()
        self.batch_frame.setObjectName('PreviewFrameBatch')
        try:
            self.batch_frame.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass

        batch_layout = QVBoxLayout()
        batch_layout.setContentsMargins(6, 6, 6, 6)
        batch_layout.setSpacing(0)

        self.batch_scroll = QScrollArea()
        self.batch_scroll.setObjectName('BatchPreviewScroll')
        try:
            self.batch_scroll.setWidgetResizable(True)
            self.batch_scroll.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        except Exception:
            pass
        try:
            self.batch_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.batch_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        except Exception:
            pass
        try:
            self.batch_scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.batch_scroll.setFixedSize(preview_panel_w - 12, preview_panel_h - 12)
        except Exception:
            pass

        self.batch_canvas = QFrame()
        self.batch_canvas.setObjectName('BatchPreviewCanvas')
        self.batch_grid = QGridLayout()
        self.batch_grid.setContentsMargins(6, 6, 6, 6)
        self.batch_grid.setSpacing(6)
        self.batch_canvas.setLayout(self.batch_grid)
        try:
            self.batch_scroll.setWidgetResizable(False)
        except Exception:
            pass
        self.batch_scroll.setWidget(self.batch_canvas)
        try:
            self.batch_canvas.installEventFilter(self)
        except Exception:
            pass
        try:
            self.batch_scroll.viewport().installEventFilter(self)
        except Exception:
            pass
        batch_layout.addWidget(self.batch_scroll)
        self.batch_frame.setLayout(batch_layout)
        self.batch_frame.setFixedSize(preview_panel_w, preview_panel_h)

        preview_row.addWidget(self.batch_frame, 0, Qt.AlignLeft)
        preview_row.addStretch(1)

        shot_layout.addLayout(preview_row)

    def _build_yolo_classes(self, root, engine_group, engine_layout, yl):
        yclass_row = QHBoxLayout()
        yclass_row.setSpacing(6)
        self.yolo_class_list = QListWidget()
        self.yolo_class_list.setSelectionMode(QAbstractItemView.NoSelection)
        self.yolo_class_list.setMaximumHeight(96)
        try:
            self.yolo_class_list.setMinimumWidth(150)
        except Exception:
            pass
        self.yolo_class_label = QLabel(L('dlg_img_yolo_any'))
        self.yolo_class_label.setWordWrap(True)
        yclass_row.addWidget(self.yolo_class_list, 1)
        yclass_row.addWidget(self.yolo_class_label)
        yclass_row.setAlignment(self.yolo_class_label, Qt.AlignTop)
        yl.addRow(L('dlg_img_yolo_classes'), yclass_row)

        self.yolo_show_box_cb = QCheckBox(L('dlg_img_yolo_show_box'))
        self.yolo_show_name_cb = QCheckBox(L('dlg_img_yolo_show_name'))
        self.yolo_show_conf_cb = QCheckBox(L('dlg_img_yolo_show_conf'))
        self.yolo_show_all_cb = QCheckBox(L('dlg_img_yolo_show_all'))
        self.yolo_overlay_cb = QCheckBox(L('dlg_img_yolo_overlay'))
        try:
            self.yolo_overlay_cb.setToolTip(L('dlg_img_yolo_overlay_tip'))
        except Exception:
            pass

        for _cb, _on in ((self.yolo_show_box_cb, True),
                         (self.yolo_show_name_cb, True),
                         (self.yolo_show_conf_cb, True),
                         (self.yolo_show_all_cb, True),
                         (self.yolo_overlay_cb, True)):
            try:
                _cb.setChecked(bool(_on))
            except Exception:
                pass
        show_row = QHBoxLayout()
        show_row.setSpacing(10)
        for _cb in (self.yolo_show_box_cb, self.yolo_show_name_cb,
                    self.yolo_show_conf_cb):
            show_row.addWidget(_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        show_row.addStretch(1)
        yl.addRow(L('dlg_img_yolo_display'), show_row)
        show_row2 = QHBoxLayout()
        show_row2.setSpacing(10)
        for _cb in (self.yolo_show_all_cb, self.yolo_overlay_cb):
            show_row2.addWidget(_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        show_row2.addStretch(1)
        yl.addRow("", show_row2)
        engine_layout.addWidget(self.yolo_widget)
        engine_group.setLayout(engine_layout)
        try:

            engine_group.setSizePolicy(QSizePolicy.Preferred,
                                       QSizePolicy.Maximum)
        except Exception:
            pass
        self.engine_group = engine_group
        root.addWidget(engine_group)

    def _build_outputs(self, root, group_w):
        data_group = QGroupBox(L('dlg_img_data_group'))
        try:
            data_group.setMinimumWidth(group_w)
        except Exception:
            pass
        self.data_group = data_group
        data_layout = QVBoxLayout()
        data_layout.setContentsMargins(8, 8, 8, 8)
        data_layout.setSpacing(6)

        self.data_transfer_cb = QCheckBox(L('dlg_param_transfer'))
        data_layout.addWidget(self.data_transfer_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.data_transfer_options = QWidget()
        opt_layout = QHBoxLayout()
        opt_layout.setContentsMargins(18, 0, 0, 0)
        opt_layout.setSpacing(10)
        self.transfer_rec_range_cb = QCheckBox(L('dlg_rec_range'))
        self.transfer_result_img_range_cb = QCheckBox(L('dlg_img_result_range'))
        self.transfer_result_img_center_cb = QCheckBox(L('dlg_img_result_center'))
        opt_layout.addWidget(self.transfer_rec_range_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addWidget(self.transfer_result_img_range_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addWidget(self.transfer_result_img_center_cb, 0, Qt.AlignLeft | Qt.AlignVCenter)
        opt_layout.addStretch(1)
        self.data_transfer_options.setLayout(opt_layout)
        self._data_transfer_options_opacity = None
        try:
            self._data_transfer_options_opacity = QGraphicsOpacityEffect(self.data_transfer_options)
            self._data_transfer_options_opacity.setOpacity(1.0)
            self.data_transfer_options.setGraphicsEffect(self._data_transfer_options_opacity)
        except Exception:
            self._data_transfer_options_opacity = None
        data_layout.addWidget(self.data_transfer_options, 0)

        data_group.setLayout(data_layout)
        root.addWidget(data_group)

        # ---- 正则点击: 识别命中后自动在结果中心点一下 (可选注入通道) ----------
        self.regex_group = QGroupBox(L('dlg_regex_click_group'))
        try:
            self.regex_group.setMinimumWidth(group_w)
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
        regex_opt = QGridLayout()
        regex_opt.setContentsMargins(18, 0, 0, 0)
        regex_opt.setHorizontalSpacing(8)
        regex_opt.setVerticalSpacing(6)
        self.regex_input_mode_combo = _ArrowComboBox()
        self.regex_input_mode_combo.addItems([lv(x) for x in ['前台模式', '后台模式']])
        self.regex_input_mode_combo.setFixedWidth(130)
        self.regex_inject_combo = _ArrowComboBox()
        self.regex_inject_combo.addItems([lv(x) for x in ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']])
        self.regex_inject_combo.setFixedWidth(130)
        self.regex_in_lab = QLabel(L('dlg_key_input_mode'))
        self.regex_in_lab.setFixedWidth(60)
        self.regex_inject_lab = QLabel(L('dlg_key_inject_mode'))
        self.regex_inject_lab.setFixedWidth(60)
        regex_opt.addWidget(self.regex_in_lab, 0, 0, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.addWidget(self.regex_input_mode_combo, 0, 1, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.addWidget(self.regex_inject_lab, 0, 2, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.addWidget(self.regex_inject_combo, 0, 3, 1, 1, Qt.AlignLeft | Qt.AlignVCenter)
        regex_opt.setColumnStretch(4, 1)
        self.regex_options.setLayout(regex_opt)
        self._regex_options_opacity = None
        try:
            self._regex_options_opacity = QGraphicsOpacityEffect(self.regex_options)
            self._regex_options_opacity.setOpacity(1.0)
            self.regex_options.setGraphicsEffect(self._regex_options_opacity)
        except Exception:
            self._regex_options_opacity = None
        regex_layout.addWidget(self.regex_options, 0)
        self.regex_group.setLayout(regex_layout)
        root.addWidget(self.regex_group)

        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(6)
        action_row.addStretch(1)
        self.btn_recognize_test = QPushButton(L('dlg_recognize_test'))
        self.btn_apply = QPushButton(L('btn_apply'))
        self.btn_close = QPushButton(L('btn_close'))
        self.btn_recognize_test.setFixedWidth(84)
        self.btn_apply.setFixedWidth(84)
        self.btn_close.setFixedWidth(84)
        action_row.addWidget(self.btn_recognize_test)
        action_row.addWidget(self.btn_apply)
        action_row.addWidget(self.btn_close)
        root.addLayout(action_row)

        self.setLayout(root)

    def _connect_controls(self):
        try:
            for e in self.findChildren(QLineEdit):
                try:
                    e.installEventFilter(self)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for b in self.findChildren(QPushButton):
                try:
                    b.setAutoDefault(False)
                except Exception:
                    pass
                try:
                    b.setDefault(False)
                except Exception:
                    pass
        except Exception:
            pass

        self.pick_range_btn.clicked.connect(self._start_pick_rec_range)
        self.whole_window_btn.clicked.connect(self._on_whole_window_clicked)
        self.screenshot_btn.clicked.connect(self._start_pick_img_range)
        self.btn_close.clicked.connect(self.close)
        try:
            self.btn_apply.clicked.connect(self._on_apply_clicked)
            self.btn_apply.clicked.connect(lambda: mark_clean(self))
            self.btn_apply.clicked.connect(lambda: _trigger_global_save(self))
        except Exception:
            pass
        try:
            self.btn_recognize_test.clicked.connect(self._on_recognize_test_clicked)
        except Exception:
            pass

        try:
            self.btn_yolo_refresh.clicked.connect(self._refresh_yolo_models)
        except Exception:
            pass
        try:
            self.btn_yolo_browse.clicked.connect(self._on_yolo_model_browse)
        except Exception:
            pass
        try:
            self.yolo_model_combo.currentIndexChanged.connect(
                self._on_yolo_model_changed)
        except Exception:
            pass
        try:
            self.yolo_conf_spin.valueChanged.connect(lambda _v: mark_dirty(self))
        except Exception:
            pass

        for _show_cb in (getattr(self, 'yolo_show_box_cb', None),
                         getattr(self, 'yolo_show_name_cb', None),
                         getattr(self, 'yolo_show_conf_cb', None),
                         getattr(self, 'yolo_show_all_cb', None),
                         getattr(self, 'yolo_overlay_cb', None)):
            try:
                if _show_cb is not None:
                    _show_cb.toggled.connect(lambda _=False: mark_dirty(self))
            except Exception:
                pass
        self._refresh_yolo_models()
        self._apply_engine_ui()
        try:
            self.batch_start_btn.toggled.connect(self._on_batch_start_toggled)
        except Exception:
            pass
        try:
            self.image_names_edit.textChanged.connect(self._on_image_names_text_changed)
        except Exception:
            pass
        try:
            self.img_range_edit.textChanged.connect(self._on_img_range_text_changed)
        except Exception:
            pass
        self.rec_range_edit.textChanged.connect(lambda _: mark_dirty(self))
        self.img_range_edit.textChanged.connect(lambda _: mark_dirty(self))
        try:
            self.batch_threshold_input.valueChanged.connect(lambda _v=0: mark_dirty(self))
        except Exception:
            pass
        try:
            self.batch_duration_edit.textChanged.connect(lambda _: mark_dirty(self))
        except Exception:
            pass
        try:
            self.shot_mode_combo.currentTextChanged.connect(self._on_shot_mode_changed)
        except Exception:
            pass

        self._screenshot_btn_opacity = None
        self._batch_row_opacity = None
        try:
            self._screenshot_btn_opacity = QGraphicsOpacityEffect(self.screenshot_btn)
            self._screenshot_btn_opacity.setOpacity(1.0)
            self.screenshot_btn.setGraphicsEffect(self._screenshot_btn_opacity)
        except Exception:
            self._screenshot_btn_opacity = None
        try:
            self._batch_row_opacity = QGraphicsOpacityEffect(self._batch_row_container)
            self._batch_row_opacity.setOpacity(1.0)
            self._batch_row_container.setGraphicsEffect(self._batch_row_opacity)
        except Exception:
            self._batch_row_opacity = None
        self._apply_shot_mode_ui()
        try:
            self.data_transfer_cb.toggled.connect(self._on_data_transfer_toggled)
        except Exception:
            pass
        try:
            self.reverse_judge_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.mode_combo.currentTextChanged.connect(self._on_mode_changed)
        except Exception:
            pass
        try:
            self.transfer_rec_range_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.transfer_result_img_range_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.transfer_result_img_center_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass
        try:
            self.regex_click_cb.toggled.connect(self._on_regex_click_toggled)
        except Exception:
            pass
        try:
            self.regex_input_mode_combo.currentTextChanged.connect(
                lambda _=None: self._on_regex_input_mode_changed())
        except Exception:
            pass
        try:
            self.regex_inject_combo.currentTextChanged.connect(lambda _=None: mark_dirty(self))
        except Exception:
            pass
