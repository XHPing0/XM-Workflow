"""识别模式、模型、识别测试与结果输出。"""
import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QListWidgetItem, QMessageBox
from mainapp.zujian.dialog_behavior import mark_dirty
from mainapp.zujian.lang_table import t as L, v as lv, v_rev as lv_rev


class ImageOptions:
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

    def _on_img_range_text_changed(self, text=""):

        self._clear_img_range_error()

    def _highlight_img_range_error(self):

        try:
            self.img_range_edit.setStyleSheet('border: 2px solid #e74c3c;')
        except Exception:
            pass

    def _clear_img_range_error(self):

        try:
            self.img_range_edit.setStyleSheet("")
        except Exception:
            pass

    def _on_apply_clicked(self):
        try:
            self._save_images_to_disk()
        except Exception:
            pass
        self._save_to_node()

    def _on_recognize_test_clicked(self):

        try:
            w = getattr(self, '_image_recognition_test_window', None)
            if w is not None:
                try:
                    if callable(getattr(w, '_refresh_settings_view', None)):
                        w._refresh_settings_view()
                except Exception:
                    pass
                try:
                    if callable(getattr(w, '_reposition_to_left', None)):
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
                        host = getattr(app, '_af_main_window', None)
                    if host is not None and hasattr(host, 'register_follow_window'):
                        host.register_follow_window(w)
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi.image_test import ImageRecognitionTestWindow
        except Exception:
            return
        try:
            w = ImageRecognitionTestWindow(settings_dialog=self, parent=self)
        except Exception:
            try:
                w = ImageRecognitionTestWindow(self, self)
            except Exception:
                return
        try:
            self._image_recognition_test_window = w
        except Exception:
            pass
        try:
            w.destroyed.connect(lambda *_: setattr(self, '_image_recognition_test_window', None))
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
                host = getattr(app, '_af_main_window', None)
            if host is not None and hasattr(host, 'register_follow_window'):
                host.register_follow_window(w)
        except Exception:
            pass

    def _yolo_engine_on(self) -> bool:

        try:
            return self._shot_mode() == 'YOLO模型'
        except Exception:
            return False

    def _apply_engine_ui(self):

        yolo_on = self._yolo_engine_on()
        try:
            self.yolo_widget.setEnabled(yolo_on)
        except Exception:
            pass
        template_widgets = (
            getattr(self, 'tolerance_slider', None),
            getattr(self, 'tolerance_input', None),
            getattr(self, 'img_range_edit', None),
            getattr(self, 'image_names_edit', None),
            getattr(self, 'preview_frame', None),
            getattr(self, 'batch_frame', None),
            getattr(self, 'screenshot_btn', None),
        )
        for w in template_widgets:
            try:
                if w is not None:
                    w.setEnabled(not yolo_on)
            except Exception:
                pass

    def _refresh_yolo_models(self, select: str = ""):

        try:
            from mainapp.zujian import yolo_dataset as _yd
            try:
                _yd.autoregister_trained_models()
            except Exception:
                pass
            models = _yd.list_models(include_scanned=True)
        except Exception:
            models = []
        combo = getattr(self, 'yolo_model_combo', None)
        if combo is None:
            return
        want = str(select or "")
        combo.blockSignals(True)
        combo.clear()
        if not models:
            combo.addItem(L('yl_use_none'), "")
        else:
            for m in models:
                meta = m.get('meta') or {}
                classes = meta.get('classes') or []
                _label = '{} · {}类'.format(m.get('name'), len(classes))
                combo.addItem(_label, str(m.get('name')))
                try:

                    combo.setItemData(combo.count() - 1,
                                      '{}\n{}'.format(_label,
                                                       str(m.get('dir') or "")),
                                      Qt.ToolTipRole)
                except Exception:
                    pass

        if want and combo.findData(want) < 0:
            try:
                from mainapp.zujian import yolo_dataset as _yd2
                resolved = _yd2.resolve_model_reference(want)
            except Exception:
                resolved = None
            if resolved:
                base = os.path.basename(os.path.dirname(str(resolved))) or want
                combo.addItem(str(base), want)
                try:
                    combo.setItemData(combo.count() - 1, str(resolved),
                                      Qt.ToolTipRole)
                except Exception:
                    pass
        combo.blockSignals(False)
        if want:
            idx = combo.findData(want)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self._on_yolo_model_changed()

    def _on_yolo_model_browse(self):

        start = ""
        try:
            cur = str(self.yolo_model_combo.currentData() or "")
        except Exception:
            cur = ""
        if cur:
            try:
                from mainapp.zujian import yolo_dataset as _yd
                p = _yd.resolve_model_reference(cur)
                if p:
                    start = os.path.dirname(str(p))
            except Exception:
                start = ""
        try:
            path, _sel = QFileDialog.getOpenFileName(
                self, L('dlg_img_yolo_browse'), start,
                'YOLO ONNX (*.onnx);;所有文件 (*)')
        except Exception:
            return
        if not path:
            return
        picked = ""
        try:
            from mainapp.zujian import yolo_dataset as _yd
            m = _yd.import_model_path(str(path))
            if m:
                picked = str(m.get('name') or "")
        except Exception:
            picked = ""
        if not picked:
            try:
                QMessageBox.warning(self, L('msg_tip'),
                                    L('dlg_img_yolo_import_fail').format(err=path))
            except Exception:
                pass
            return
        self._refresh_yolo_models(select=picked)
        try:
            mark_dirty(self)
        except Exception:
            pass

    def _on_yolo_model_changed(self, *_a):

        lst = getattr(self, 'yolo_class_list', None)
        if lst is None:
            return
        classes: list = []
        name = ""
        try:
            name = str(self.yolo_model_combo.currentData() or "")
        except Exception:
            name = ""
        if name:
            try:
                from mainapp.zujian import yolo_dataset as _yd
                meta = _yd.load_model_meta(name)
                raw = meta.get('classes') or []
                if isinstance(raw, list):
                    classes = [str(c) for c in raw]
            except Exception:
                classes = []
        lst.blockSignals(True)
        lst.clear()
        for c in classes:
            it = QListWidgetItem(c)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked)
            lst.addItem(it)
        lst.blockSignals(False)
        try:
            if not classes:
                self.yolo_class_label.setText(L('dlg_img_yolo_any'))
            else:
                self.yolo_class_label.setText(L('dlg_img_yolo_classes'))
        except Exception:
            pass

    def _yolo_selected_classes(self) -> list:
        lst = getattr(self, 'yolo_class_list', None)
        out = []
        if lst is None:
            return out
        for i in range(lst.count()):
            it = lst.item(i)
            if it.checkState() == Qt.Checked:
                out.append(it.text())
        return out

    def _yolo_selected_class_ids(self):

        names = self._yolo_selected_classes()
        if not names:
            return None
        try:
            name = str(self.yolo_model_combo.currentData() or "")
            from mainapp.zujian import yolo_dataset as _yd
            meta = _yd.load_model_meta(name)
            classes = [str(c) for c in (meta.get('classes') or [])]
        except Exception:
            classes = []
        ids = []
        for n in names:
            if n in classes:
                ids.append(classes.index(n))
        return ids or None

    def _on_mode_changed(self, _=None):
        if bool(getattr(self, '_loading', False)):
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), ['前台模式', '后台模式'])
        except Exception:
            mode = ""
        if mode == '后台模式':
            try:
                has_target = bool(
                    self.target_selector.is_enabled()
                    and self.target_selector.selected_info() is not None
                )
            except Exception:
                has_target = False
            if not has_target:
                try:
                    QMessageBox.warning(self, L('msg_tip'), L('dlg_img_backend_need_target'))
                except Exception:
                    pass
                try:
                    idx = self.mode_combo.findText(lv('前台模式'))
                except Exception:
                    idx = -1
                if idx >= 0:
                    try:
                        self.mode_combo.blockSignals(True)
                        self.mode_combo.setCurrentIndex(int(idx))
                    except Exception:
                        pass
                    finally:
                        try:
                            self.mode_combo.blockSignals(False)
                        except Exception:
                            pass
                return
        mark_dirty(self)

    def _on_shot_mode_changed(self, _text: str = ""):

        if getattr(self, '_loading', False):
            self._apply_shot_mode_ui()
            return
        if bool(getattr(self, '_batch_running', False)):
            try:
                QMessageBox.information(self, L('msg_tip'), L('dlg_img_batch_running'))
            except Exception:
                pass
            cur = '单张截图'
            try:
                if bool(getattr(self, '_batch_active', False)):
                    cur = '批量截图'
            except Exception:
                cur = '单张截图'
            try:
                self.shot_mode_combo.blockSignals(True)
                idx = self.shot_mode_combo.findText(lv(cur))
                if idx >= 0:
                    self.shot_mode_combo.setCurrentIndex(int(idx))
            except Exception:
                pass
            finally:
                try:
                    self.shot_mode_combo.blockSignals(False)
                except Exception:
                    pass
            return
        self._apply_shot_mode_ui()
        mark_dirty(self)

    def _shot_mode(self) -> str:

        try:
            mode = lv_rev(str(self.shot_mode_combo.currentText() or ""),
                          ['单张截图', '批量截图', 'YOLO模型'])
        except Exception:
            mode = '单张截图'
        return mode if mode in ('单张截图', '批量截图', 'YOLO模型') else '单张截图'

    def yolo_display_options(self) -> dict:

        def _on(attr: str, default: bool) -> bool:
            w = getattr(self, attr, None)
            try:
                return bool(w.isChecked()) if w is not None else bool(default)
            except Exception:
                return bool(default)

        return {
            'box': _on('yolo_show_box_cb', True),
            'name': _on('yolo_show_name_cb', True),
            'conf': _on('yolo_show_conf_cb', True),
            'all': _on('yolo_show_all_cb', True),
            'overlay': _on('yolo_overlay_cb', False),
        }

    def _update_data_transfer_ui(self):
        try:
            enabled = bool(self.data_transfer_cb.isChecked())
        except Exception:
            enabled = False
        try:
            self.data_transfer_options.setVisible(True)
        except Exception:
            pass
        try:
            self.data_transfer_options.setEnabled(bool(enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, '_data_transfer_options_opacity', None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(enabled) else 0.45)
        except Exception:
            pass

    def _on_data_transfer_toggled(self, _checked=False):
        self._update_data_transfer_ui()
        mark_dirty(self)
