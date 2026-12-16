"""窗口尺寸、预览缩放、主题和布局。"""
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication
from mainapp.zujian.lang_table import t as L
from .widgets import _ArrowComboBox, _COMBO_POPUP_ITEM_PAD_H, _COMBO_POPUP_ITEM_PAD_V


class ImagePreview:
    def _apply_shot_mode_ui(self):

        mode = self._shot_mode()
        is_single = (mode == '单张截图')
        is_yolo = (mode == 'YOLO模型')

        shot_visible = not is_yolo
        is_batch = (mode == '批量截图')
        for w in (
            getattr(self, 'screenshot_btn', None),
            getattr(self, '_batch_row_container', None),
            getattr(self, 'img_range_edit', None),
            getattr(self, 'image_names_edit', None),
            getattr(self, 'preview_lab', None),
            getattr(self, 'preview_frame', None),
            getattr(self, 'batch_frame', None),
        ):
            try:
                if w is not None:
                    w.setVisible(shot_visible)
            except Exception:
                pass
        for lab in list(getattr(self, '_shot_row_labels', []) or []):
            try:
                lab.setVisible(shot_visible)
            except Exception:
                pass

        # 进度行只在**批量截图**里出现: 单张截图根本不产生进度, 常显一行
        # 「准备中… 0%」会让用户以为是坏掉的控件 (现场就是这么问的)。
        # 批量模式下的三种状态: 未开始 ->「准备中…」; 进行中 -> 阶段/张数 + 忙碌条;
        # 结束 -> 由 _on_batch_capture_finished 隐藏并清零。
        try:
            self._progress_container.setVisible(bool(is_batch))
        except Exception:
            pass
        try:
            _batch_running = bool(getattr(self, '_batch_running', False))
        except Exception:
            _batch_running = False
        if not is_batch:
            try:
                self.progress_bar.setValue(0)
            except Exception:
                pass
            try:
                self.progress_label.setText("")
            except Exception:
                pass
        elif not _batch_running:
            # 批量模式但还没开始: 给一句「准备中…」, 而不是一条空白进度条
            try:
                if not str(self.progress_label.text() or "").strip():
                    self.progress_label.setText(L('dlg_img_preparing'))
            except Exception:
                pass

        for w in (getattr(self, '_rec_range_label', None),
                  getattr(self, 'rec_range_edit', None),
                  getattr(self, 'pick_range_btn', None)):
            try:
                if w is not None:
                    w.setVisible(True)
            except Exception:
                pass
        try:
            self.pick_range_btn.setEnabled(True)
        except Exception:
            pass

        try:
            self.whole_window_btn.setVisible(bool(is_yolo))
        except Exception:
            pass
        try:
            self._update_whole_window_btn_state()
        except Exception:
            pass

        try:
            self._align_row_right_edges()
        except Exception:
            pass
        try:
            self.rec_range_edit.setToolTip(
                L('dlg_img_yolo_range_tip') if is_yolo else "")
        except Exception:
            pass

        try:
            for w in (
                getattr(self, 'batch_threshold_input', None),
                getattr(self, 'batch_duration_edit', None),
                getattr(self, 'batch_start_btn', None),
            ):
                if w is None:
                    continue
                w.setEnabled(not is_single)
        except Exception:
            pass
        try:
            eff = getattr(self, '_batch_row_opacity', None)
            if eff is not None:
                eff.setOpacity(0.45 if is_single else 1.0)
        except Exception:
            pass

        try:
            self.screenshot_btn.setEnabled(True)
        except Exception:
            pass
        try:
            eff2 = getattr(self, '_screenshot_btn_opacity', None)
            if eff2 is not None:
                eff2.setOpacity(1.0)
        except Exception:
            pass

        try:
            self.engine_group.setVisible(is_yolo)
        except Exception:
            pass
        try:
            self.yolo_widget.setVisible(True)
            self.yolo_widget.setEnabled(is_yolo)
        except Exception:
            pass

        try:
            self._apply_mode_sizing(is_yolo)
        except Exception:
            pass

    def _apply_mode_sizing(self, is_yolo: bool):

        gw = int(getattr(self, '_design_group_w', 0) or 0)
        dw = int(getattr(self, '_design_dialog_w', 0) or 0)
        for name in ('shot_group', 'settings_group', 'data_group'):
            w = getattr(self, name, None)
            try:
                if w is not None and gw > 0:
                    w.setMinimumWidth(0 if is_yolo else int(gw))
            except Exception:
                pass
        try:
            if dw > 0:
                self.setMinimumWidth(0 if is_yolo else int(dw))
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._fit_dialog_size)
        except Exception:
            pass

    def _fit_dialog_size(self):

        try:
            if not self.isVisible():
                return
        except Exception:
            return
        try:
            hint = self.sizeHint()
            minh = self.minimumSizeHint()
        except Exception:
            return
        try:
            w = int(self.width())
            h = int(self.height())
            tw = min(int(minh.width()), w)
            th = max(int(minh.height()), min(int(hint.height()), h))
            if tw < w or th < h:
                self.resize(int(tw), int(th))
        except Exception:
            pass

    def _on_post_show_init(self):

        try:
            try:
                self._update_preview_placeholder_geometry()
            except Exception:
                pass
            try:
                self._align_row_right_edges()
            except Exception:
                pass
            try:
                self._update_whole_window_btn_state()
            except Exception:
                pass
            try:
                self._refresh_previews_after_show()
            except Exception:
                pass
            try:

                self._fit_dialog_size()
            except Exception:
                pass
        finally:
            try:
                self.setUpdatesEnabled(True)
            except Exception:
                pass

    def _align_row_right_edges(self):

        cw = int(getattr(self, '_preview_content_w', 0) or 0)
        if cw <= 0:
            return
        for name in ('_top_row_container', '_batch_row_container'):
            w = getattr(self, name, None)
            if w is None:
                continue

            try:
                need = int(w.minimumSizeHint().width())
            except Exception:
                need = 0
            try:
                w.setMaximumWidth(max(int(cw), int(need)))
            except Exception:
                pass

    def _preview_viewport_size(self):
        scroll = getattr(self, 'preview_scroll', None)
        if scroll is None:
            return 0, 0
        try:
            vp = scroll.viewport()
        except Exception:
            vp = None
        w = 0
        h = 0
        try:
            if vp is not None:
                w = int(vp.width() or 0)
                h = int(vp.height() or 0)
        except Exception:
            w = 0
            h = 0
        if w <= 0 or h <= 0:
            try:
                w = int(scroll.width() or 0)
                h = int(scroll.height() or 0)
            except Exception:
                w = 0
                h = 0
        return max(1, int(w)), max(1, int(h))

    def _batch_viewport_size(self):
        scroll = getattr(self, 'batch_scroll', None)
        if scroll is None:
            return 0, 0
        try:
            vp = scroll.viewport()
        except Exception:
            vp = None
        w = 0
        h = 0
        try:
            if vp is not None:
                w = int(vp.width() or 0)
                h = int(vp.height() or 0)
        except Exception:
            w = 0
            h = 0
        if w <= 0 or h <= 0:
            try:
                w = int(scroll.width() or 0)
                h = int(scroll.height() or 0)
            except Exception:
                w = 0
                h = 0
        return max(1, int(w)), max(1, int(h))

    def _refresh_previews_after_show(self):
        self._refresh_single_preview_scaled()
        self._refresh_batch_preview_scaled()

    def _refresh_single_preview_scaled(self):
        lab = getattr(self, 'preview_label', None)
        if lab is None:
            return
        try:
            is_ph = bool(lab.property('placeholder'))
        except Exception:
            is_ph = False
        if is_ph:
            return
        pm = getattr(self, '_preview_source_pixmap', None)
        if pm is None:
            return
        self._apply_preview_pixmap(pm)

    def _calc_batch_thumb_side(self, cols: int):
        cols = int(cols or 0)
        if cols <= 0:
            cols = 3
        grid = getattr(self, 'batch_grid', None)
        m = grid.contentsMargins() if grid is not None else None
        spacing = 0
        try:
            spacing = int(grid.spacing() or 0) if grid is not None else 0
        except Exception:
            spacing = 0
        ml = int(m.left()) if m is not None else 0
        mr = int(m.right()) if m is not None else 0
        w, _h = self._batch_viewport_size()
        avail = int(w) - int(ml) - int(mr) - int(spacing) * max(0, int(cols) - 1)
        side = int(avail // cols) if cols > 0 else 48
        side = max(32, min(80, int(side)))
        return int(side)

    def _refresh_batch_preview_scaled(self):
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._recalc_batch_canvas_size()
        except Exception:
            pass

    def _update_preview_placeholder_geometry(self):
        lab = getattr(self, 'preview_label', None)
        scroll = getattr(self, 'preview_scroll', None)
        if lab is None or scroll is None:
            return
        try:
            is_ph = bool(lab.property('placeholder'))
        except Exception:
            is_ph = False
        if not is_ph:
            return
        vp = None
        try:
            vp = scroll.viewport()
        except Exception:
            vp = None
        if vp is None:
            return
        try:
            lab.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        try:
            lab.setWordWrap(True)
        except Exception:
            pass
        try:
            sz = vp.size()
            w = int(sz.width() or 0)
            h = int(sz.height() or 0)
        except Exception:
            w = 0
            h = 0
        w = max(1, w)
        h = max(1, h)
        try:
            lab.setMinimumSize(w, h)
            lab.resize(w, h)
        except Exception:
            pass

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, '_theme_apply_pending', False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, '_theme_apply_running', False):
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
            if ('background: #2a2a2a' in ss) or ('#2a2a2a' in ss):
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
            popup_bg = '#2a2a2a'
            popup_border = '#6a6a6a'
            popup_text = '#dddddd'
            popup_hover_bg = '#5a4d3d'
            popup_hover_text = '#dddddd'
            combo_bg = '#1f1f1f'
            combo_border = 'rgba(255, 255, 255, 80)'
            combo_border_hover = 'rgba(255, 255, 255, 120)'
            combo_border_focus = 'rgba(255, 255, 255, 140)'
            combo_drop_hover = 'rgba(255, 255, 255, 18)'
            combo_arrow = QColor(221, 221, 221)
            preview_bg = '#1f1f1f'
            batch_canvas_bg = '#2a2a2a'
            batch_cell_bg = '#2a2a2a'
            frame_border = '#6a6a6a'
            selected_border = '#ff0000'
            sb_handle = 'rgba(255, 255, 255, 60)'
            sb_handle_hover = 'rgba(255, 255, 255, 84)'
            group_ss = (
                'QGroupBox { border: 1px solid #8f8f8f; border-radius: 4px; margin-top: 10px; }QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 6px; }'
            )
        else:
            popup_bg = '#ffffff'
            popup_border = '#bfc5ce'
            popup_text = '#232629'
            popup_hover_bg = '#eaf3ff'
            popup_hover_text = '#232629'
            combo_bg = '#ffffff'
            combo_border = '#bfc5ce'
            combo_border_hover = '#9aa3b2'
            combo_border_focus = '#9aa3b2'
            combo_drop_hover = 'rgba(15, 23, 42, 8)'
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            preview_bg = '#e5e7eb'
            batch_canvas_bg = '#e5e7eb'
            batch_cell_bg = '#d8dde3'
            frame_border = '#bfc5ce'
            selected_border = '#ff0000'
            sb_handle = 'rgba(15, 23, 42, 40)'
            sb_handle_hover = 'rgba(15, 23, 42, 64)'
            group_ss = (
                'QGroupBox { border: 1px solid #bfc5ce; border-radius: 4px; margin-top: 10px; }QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 6px; }'
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text, preview_bg, batch_canvas_bg, batch_cell_bg)
        if getattr(self, '_last_theme_key', None) == theme_key:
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
            "QComboBox QAbstractItemView::item {"
            f" padding: {_COMBO_POPUP_ITEM_PAD_V}px {_COMBO_POPUP_ITEM_PAD_H}px; }}"
            f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QMenu {{ background: {popup_bg}; color: {popup_text}; border: 1px solid {popup_border}; }}"
            "QMenu::item { padding: 5px 22px; }"
            f"QMenu::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            "QFrame#PreviewFrameSingle { border: none; background: transparent; }"
            "QFrame#PreviewFrameBatch { border: none; background: transparent; }"
            f"QFrame#BatchPreviewCanvas {{ background: {batch_canvas_bg}; }}"
            f"QFrame#BatchCell {{ border: 1px solid {frame_border}; border-radius: 2px; background: {batch_cell_bg}; }}"
            f"QFrame#BatchCell[empty=\"true\"] {{ background: {batch_cell_bg}; }}"
            f"QFrame#BatchCell[selected=\"true\"] {{ border: 2px solid {selected_border}; }}"
            f"QLabel#SingleImage {{ border: 1px solid {frame_border}; border-radius: 2px; background: {preview_bg}; }}"
            "QLabel#SingleImage[placeholder=\"true\"] { padding: 6px; }"
            f"QLabel#SingleImage[selected=\"true\"] {{ border: 2px solid {selected_border}; }}"
            "QScrollArea { background: transparent; }"
            f"QScrollArea#BatchPreviewScroll > QWidget > QWidget {{ background: {batch_canvas_bg}; }}"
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

                    cb.use_stylesheet_arrow = False
                    cb.set_arrow_color(combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.preview_scroll.viewport().setStyleSheet(f"background: {preview_bg};")
        except Exception:
            pass
        try:
            self.batch_scroll.viewport().setStyleSheet(f"background: {batch_canvas_bg};")
        except Exception:
            pass
