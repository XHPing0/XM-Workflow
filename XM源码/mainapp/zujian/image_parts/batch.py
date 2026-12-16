"""批量采集任务、快捷键、进度和缩略图刷新。"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QMessageBox
from mainapp.zujian.lang_table import t as L
from .widgets import _x52ac


class BatchCapture:
    def _on_batch_start_toggled(self, on: bool):
        if on:
            self._start_batch_capture()
        else:
            self._stop_batch_capture()

    def _hotkey_toggle_batch_capture(self):
        """快捷键触发「开始 / 停止」(批量截图那颗按钮): 直接翻按钮, 走它原来的分支。"""
        try:
            self.batch_start_btn.setChecked(not bool(self.batch_start_btn.isChecked()))
        except Exception:
            pass

    def _update_batch_start_btn_text(self, values=None):
        """「开始 / 停止」那颗按钮的文案 = 当前状态 + 配的快捷键。"""
        try:
            on = bool(self.batch_start_btn.isChecked())
        except Exception:
            on = False
        try:
            base = L('dlg_stop') if on else L('dlg_start')
        except Exception:
            return
        try:
            # 文案与最小宽度一起上: 只 setText 的话布局会把按钮压扁, 长文案被切掉。
            from mainapp.zujian.card_hotkeys import set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_IMG_START
            set_hotkey_label(self.batch_start_btn, base, HK_CARD_IMG_START, values)
        except Exception:
            try:
                self.batch_start_btn.setText(base)
            except Exception:
                pass

    def _refresh_card_hotkey_labels(self, values=None):
        """软件设置里改过图片卡片的快捷键 -> 三颗按钮的文案 + 行宽跟着刷。"""
        try:
            from mainapp.zujian.card_hotkeys import set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_IMG_RANGE, HK_CARD_IMG_SHOT
            set_hotkey_label(self.pick_range_btn,
                             L('dlg_range'), HK_CARD_IMG_RANGE, values)
            set_hotkey_label(self.screenshot_btn,
                             L('dlg_img_screenshot'), HK_CARD_IMG_SHOT, values)
        except Exception:
            pass
        try:
            self._update_batch_start_btn_text(values)
        except Exception:
            pass
        # 文案变长 -> 那两行容器的宽度上限要重新算一次 (原来卡在 content_w,
        # 长文案会被右边缘切掉; _align_row_right_edges 会按 minimumSizeHint 放宽),
        # 窗口本身也要跟着撑开。
        try:
            self._align_row_right_edges()
        except Exception:
            pass
        try:
            from mainapp.zujian.card_hotkeys import fit_dialog_to_content
            fit_dialog_to_content(self)
        except Exception:
            pass

    def _start_batch_capture(self):
        if getattr(self, '_batch_running', False):
            return

        try:
            if isinstance(getattr(self, '_images', None), list) and self._images:
                kept = [it for it in self._images if str(it.get('subfolder', "") or "") != '批量截图']
                if len(kept) != len(self._images):
                    self._images = kept
                    self._selected_index = None
                    self._selected_indices = set()
                    self._display_index = 0 if kept else None
                    try:
                        self._sync_names_edit_from_images()
                    except Exception:
                        pass
                    try:
                        self._rebuild_batch_canvas()
                    except Exception:
                        pass
                    try:
                        if kept:
                            self._set_single_preview(0)
                        else:
                            self._set_single_preview(None)
                    except Exception:
                        pass
        except Exception:
            pass

        img_range_text = self.img_range_edit.text() if hasattr(self, 'img_range_edit') else ""
        if self._parse_rect(img_range_text) is None:
            self._highlight_img_range_error()
            try:
                self.img_range_edit.setToolTip(L('dlg_img_fill_range_first'))
            except Exception:
                pass
            try:
                self.batch_start_btn.setChecked(False)
            except Exception:
                pass
            try:
                self.img_range_edit.setFocus()
            except Exception:
                pass
            return
        self._clear_img_range_error()

        threshold_pct = 10
        try:
            threshold_pct = int(self.batch_threshold_input.value())
        except Exception:
            threshold_pct = 10
        if threshold_pct < 1:
            threshold_pct = 1
        elif threshold_pct > 50:
            threshold_pct = 50
        change_threshold = float(threshold_pct) / 100.0

        duration_sec = 0
        try:
            dur_text = str(self.batch_duration_edit.text() or "").strip()
            if dur_text:
                duration_sec = max(1, int(dur_text))
        except Exception:
            duration_sec = 0
        timed_mode = duration_sec > 0

        if timed_mode and duration_sec > 120:
            try:
                box = QMessageBox(self)
                box.setWindowTitle(L('dlg_img_confirm'))
                box.setIcon(QMessageBox.Question)
                box.setText(L('dlg_img_long_duration').format(sec=duration_sec))
                yes_btn = box.addButton(L('btn_ok'), QMessageBox.AcceptRole)
                no_btn = box.addButton(L('btn_cancel'), QMessageBox.RejectRole)
                box.setDefaultButton(no_btn)
                box.exec()
                ans = box.clickedButton()
                proceed = (ans == yes_btn)
            except Exception:
                proceed = True
            if not proceed:
                try:
                    self.batch_start_btn.setChecked(False)
                except Exception:
                    pass
                return
        if not bool(getattr(self, '_batch_active', False)):
            try:
                self._images = []
                self._selected_indices = set()
                self._selected_index = None
                self._display_index = None
            except Exception:
                pass
            try:
                self._sync_names_edit_from_images()
            except Exception:
                pass
            try:
                self._set_single_preview(None)
            except Exception:
                pass
            try:
                self._clear_batch_canvas()
            except Exception:
                pass
        self._batch_active = True
        self._batch_running = True
        self._batch_timed_mode = bool(timed_mode)
        self._batch_duration_sec = int(duration_sec)

        try:
            self.progress_bar.setRange(0, 0)
            if timed_mode:
                self.progress_label.setText(L('dlg_img_capturing_timed').format(sec=duration_sec))
            else:
                self.progress_label.setText(L('dlg_img_capturing_manual'))
            self._progress_container.setVisible(True)
        except Exception:
            pass

        try:
            from mainapp.worker.batch_capture import BatchCaptureThread
            from PySide6.QtCore import QThread
        except Exception:
            self.progress_label.setText(L('dlg_img_thread_unavailable'))
            try:
                self.batch_start_btn.setChecked(False)
            except Exception:
                pass
            return
        r = self._parse_rect(img_range_text)
        img_x, img_y, img_w, img_h = (r if r else (0, 0, 0, 0))
        try:
            hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        client_w, client_h = 0, 0
        if hwnd > 0:
            try:
                cr = self._get_client_rect_screen(hwnd)
                if cr is not None and not cr.isEmpty():
                    client_w = int(cr.width())
                    client_h = int(cr.height())
            except Exception:
                pass
        try:
            self._batch_worker_thread = QThread(self)
            self._batch_worker = BatchCaptureThread()
            self._batch_worker.moveToThread(self._batch_worker_thread)
            self._batch_worker.frame_captured.connect(self._on_batch_frame_captured)
            self._batch_worker.capture_finished.connect(self._on_batch_capture_finished)
            try:
                self._batch_worker.progress_changed.connect(self._on_batch_progress)
            except Exception:
                pass
            try:
                self._batch_worker_thread.started.connect(self._batch_worker.run_capture)
            except Exception:
                _worker_ref = self._batch_worker
                self._batch_worker_thread.started.connect(
                    lambda w=_worker_ref: w.run_capture()
                )
            self._batch_worker.configure(
                img_x, img_y, img_w, img_h, hwnd, client_w, client_h,
                change_threshold,
                80,
                int(duration_sec),
            )
            self._batch_worker_thread.start()
        except Exception:
            self._batch_worker_thread = None
            self._batch_worker = None

        try:
            self._batch_ui_refresh_timer.start()
        except Exception:
            pass

    def _stop_batch_capture(self):
        self._batch_running = False

        try:
            worker = getattr(self, '_batch_worker', None)
            if worker is not None:
                worker.stop()
        except Exception:
            pass
        try:
            thread = getattr(self, '_batch_worker_thread', None)
            if thread is not None and thread.isRunning():
                thread.quit()
                thread.wait(1000)
        except Exception:
            pass
        try:
            worker = getattr(self, '_batch_worker', None)
            if worker is not None:
                try:
                    worker.frame_captured.disconnect()
                except Exception:
                    pass
                try:
                    worker.capture_finished.disconnect()
                except Exception:
                    pass
                try:
                    worker.progress_changed.disconnect()
                except Exception:
                    pass
                try:
                    worker.capture_progress.disconnect()
                except Exception:
                    pass
        except Exception:
            pass
        self._batch_worker = None
        self._batch_worker_thread = None

        try:
            self._batch_ui_refresh_timer.stop()
        except Exception:
            pass
        try:
            self._batch_frames_since_ui = 0
        except Exception:
            pass
        try:
            self._batch_timed_mode = False
        except Exception:
            pass
        try:
            self._batch_duration_sec = 0
        except Exception:
            pass
        try:
            if hasattr(self, 'batch_start_btn') and self.batch_start_btn.isChecked():
                self.batch_start_btn.setChecked(False)
        except Exception:
            pass

        try:
            self._progress_container.setVisible(False)
        except Exception:
            pass
        try:
            self.progress_bar.setValue(0)
        except Exception:
            pass
        try:
            self.progress_label.setText("")
        except Exception:
            pass

        try:
            self._on_batch_ui_refresh()
        except Exception:
            pass

    def _on_batch_ui_refresh(self):

        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        try:
            self._batch_frames_since_ui = 0
        except Exception:
            pass
        self._sync_names_edit_from_images()

        try:
            self._display_index = len(imgs) - 1
        except Exception:
            pass
        try:
            self._set_single_preview(self._display_index if self._display_index is not None else 0)
        except Exception:
            pass
        self._append_batch_cells()

    def _append_batch_cells(self):

        layout = getattr(self, 'batch_grid', None)
        if layout is None:
            return
        imgs_all = list(getattr(self, '_images', []) or [])
        batch_imgs = [it for it in imgs_all if str(it.get('subfolder', "") or "") == '批量截图']
        if not batch_imgs:
            return
        cells = list(getattr(self, '_batch_cells', []) or [])
        existing = len(cells)
        if existing >= len(batch_imgs):
            return
        cols = 3
        side = int(getattr(self, '_thumb_side', 50) or 50)
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        for slot in range(existing, len(batch_imgs)):
            it = batch_imgs[slot]
            try:
                real_idx = imgs_all.index(it)
            except Exception:
                continue
            cell = _x52ac(slot, self, side=side, parent=self.batch_canvas)
            cell.set_image_index(int(real_idx))
            try:
                cell.set_pixmap(it.get('pixmap', None))
            except Exception:
                pass
            try:
                cell.set_selected(int(real_idx) in sel)
            except Exception:
                pass
            try:
                cell.clicked.connect(self._on_batch_cell_clicked)
            except Exception:
                pass
            row = slot // cols
            col = slot % cols
            try:
                layout.addWidget(cell, row, col, Qt.AlignLeft | Qt.AlignTop)
            except Exception:
                pass
            cells.append(cell)
        self._batch_cells = cells
        try:
            self._batch_canvas_signature = (len(batch_imgs), tuple(id(it) for it in batch_imgs))
        except Exception:
            pass
        try:
            self._recalc_batch_canvas_size()
        except Exception:
            pass

    def _on_batch_frame_captured(self, frame_index: int, qimage):

        try:
            pm = QPixmap.fromImage(qimage)
        except Exception:
            return
        if pm.isNull():
            return
        name = self._next_image_name()
        file_base = ""
        try:
            file_base = str(name or "").split('-', 1)[0].strip()
        except Exception:
            file_base = ""
        if not file_base:
            file_base = self._generate_af_basename()
        try:
            self._images.append({'name': str(name), 'pixmap': pm, 'file_base': file_base, 'subfolder': '批量截图'})
        except Exception:
            self._images = [{'name': str(name), 'pixmap': pm, 'file_base': file_base, 'subfolder': '批量截图'}]
        self._batch_frames_since_ui += 1

    def _on_batch_capture_finished(self, total_frames: int):

        self._stop_batch_capture()

    def _on_batch_progress(self, current: int, total: int = 0, phase: str = ""):

        try:
            if not bool(getattr(self, '_batch_running', False)):
                return
        except Exception:
            pass
        try:
            self.progress_bar.setRange(0, 0)
        except Exception:
            pass
        try:
            if phase:
                self.progress_label.setText(L('dlg_img_captured_phase').format(phase=phase, count=int(current)))
            else:
                self.progress_label.setText(L('dlg_img_captured_count').format(count=int(current)))
        except Exception:
            pass
