"""模板命名、相似度、选择、增删和资源操作。"""
import os
import secrets
import sys
from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import QMenu
from mainapp.zujian.dialog_behavior import mark_dirty
from mainapp.zujian.lang_table import t as L
from .widgets import _x52ac, _xeb53


class ImageTemplates:
    def _active_workflow_name(self) -> str:
        ni = getattr(self, '_node_item', None)
        name = None
        if ni is not None:
            try:
                name = getattr(ni, 'workflow_name', None)
            except Exception:
                name = None
            if not name:
                try:
                    sc = ni.scene()
                    name = getattr(sc, 'active_workflow_name', None) if sc is not None else None
                except Exception:
                    name = None
        name = str(name or "").strip()
        return name if name else '未命名工作流'

    def _image_store_dir(self) -> str:
        return ""

    def _ensure_batch_image_store_dir(self) -> str:
        return ""

    def _effective_image_store_dir(self) -> str:
        return ""

    def _generate_af_basename(self) -> str:
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        return 'AF_' + "".join(secrets.choice(alphabet) for _ in range(6))

    def _sanitize_file_base(self, s: str) -> str:
        t = str(s or "").strip()
        if not t:
            return self._generate_af_basename()
        for ch in '<>:"/\\|?*':
            t = t.replace(ch, '_')
        t = t.strip().strip('.')
        return t if t else self._generate_af_basename()

    def _parse_name_tokens(self, raw: str):
        return [p.strip() for p in str(raw or "").split(',') if p.strip()]

    def _split_name_similarity(self, name: str):
        s = str(name or "").strip()
        if not s:
            return "", 100
        if '-' not in s:
            return s, 100
        base, tail = s.rsplit('-', 1)
        tail = tail.strip()
        if tail.isdigit():
            try:
                v = int(tail)
            except Exception:
                v = 0
            return base.strip(), max(0, min(100, v))
        return s, 100

    def _make_unique_name_with_similarity(self, base: str, sim: int, exclude_index: int | None = None):
        b = str(base or "").strip()
        if not b:
            b = 'img'
        sim = max(0, min(100, int(sim)))
        existing = set()
        for i, it in enumerate(list(getattr(self, '_images', []) or [])):
            if exclude_index is not None and int(i) == int(exclude_index):
                continue
            n = str(it.get('name', "") or "").strip()
            if n:
                existing.add(n)
        if sim <= 0:
            if b not in existing:
                return b
            k = 2
            while True:
                cand = f"{b}_{k}"
                if cand not in existing:
                    return cand
                k += 1
        cand0 = f"{b}-{sim}"
        if cand0 not in existing:
            return cand0
        k = 2
        while True:
            cand = f"{b}_{k}-{sim}"
            if cand not in existing:
                return cand
            k += 1

    def _sync_names_edit_from_images(self):
        try:
            self._names_sync_lock = True
            names = [str(it.get('name', "") or "") for it in list(getattr(self, '_images', []) or [])]
            names = [n for n in names if n.strip()]
            try:
                self.image_names_edit.setText(', '.join(names))
            except Exception:
                pass
        finally:
            self._names_sync_lock = False

    def _sync_similarity_slider_from_selected(self):
        imgs = list(getattr(self, '_images', []) or [])
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        sel = {i for i in sel if 0 <= i < len(imgs)}

        legacy = getattr(self, '_selected_index', None)
        if not sel and legacy is not None:
            try:
                li = int(legacy)
                if 0 <= li < len(imgs):
                    sel = {li}
            except Exception:
                pass
        try:
            self._similarity_sync_lock = True
            if not imgs or not sel:
                self.tolerance_slider.setValue(90)
                self.tolerance_input.setValue(90)
                self.tolerance_slider.setEnabled(False)
                self.tolerance_input.setEnabled(False)
                return
            self.tolerance_slider.setEnabled(True)
            self.tolerance_input.setEnabled(True)
            sims = []
            for i in sel:
                try:
                    _, s = self._split_name_similarity(str(imgs[i].get('name', "") or ""))
                    imgs[i]['similarity'] = int(s)
                    sims.append(int(s))
                except Exception:
                    pass
            sim = min(sims) if sims else 100
            self.tolerance_slider.setValue(int(sim))
            self.tolerance_input.setValue(int(sim))
            self._images = imgs
        except Exception:
            pass
        finally:
            try:
                self._similarity_sync_lock = False
            except Exception:
                pass

    def _on_similarity_spin_changed(self, v: int):

        if getattr(self, '_similarity_sync_lock', False):
            return
        v = max(0, min(100, int(v)))
        try:
            self.tolerance_slider.setValue(int(v))
        except Exception:
            pass

    def _on_similarity_changed(self, v):
        mark_dirty(self)
        sim = max(0, min(100, int(v)))
        try:
            self.tolerance_input.setValue(int(sim))
        except Exception:
            pass
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        if not sel:
            legacy = getattr(self, '_selected_index', None)
            if legacy is not None:
                try:
                    sel = {int(legacy)}
                except Exception:
                    sel = set()
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs or not sel:
            return
        if getattr(self, '_similarity_sync_lock', False):
            return
        for idx in list(sel):
            if idx < 0 or idx >= len(imgs):
                continue
            cur_name = str(imgs[idx].get('name', "") or "")
            base, _ = self._split_name_similarity(cur_name)
            new_name = self._make_unique_name_with_similarity(base, sim, exclude_index=idx)
            try:
                imgs[idx]['name'] = new_name
                imgs[idx]['similarity'] = int(sim)
            except Exception:
                continue
        self._images = imgs
        self._sync_names_edit_from_images()

    def _ensure_unique_name(self, desired: str, exclude_index: int | None = None):
        base = str(desired or "").strip()
        if not base:
            base = 'img'
        existing = set()
        for i, it in enumerate(list(getattr(self, '_images', []) or [])):
            if exclude_index is not None and int(i) == int(exclude_index):
                continue
            n = str(it.get('name', "") or "").strip()
            if n:
                existing.add(n)
        if base not in existing:
            return base
        k = 2
        while True:
            cand = f"{base}_{k}"
            if cand not in existing:
                return cand
            k += 1

    def _next_image_name(self):
        items = self._parse_name_tokens(self.image_names_edit.text() if hasattr(self, 'image_names_edit') else "")
        cur_len = len(list(getattr(self, '_images', []) or []))
        if len(items) > cur_len:
            return self._ensure_unique_name(items[cur_len])
        existing = {str(it.get('name', "") or "") for it in list(getattr(self, '_images', []) or [])}
        while True:
            cand = self._generate_af_basename()
            if cand not in existing:
                return cand

    def _clear_batch_canvas(self):
        layout = getattr(self, 'batch_grid', None)
        if layout is None:
            return
        while layout.count():
            it = layout.takeAt(0)
            w = it.widget() if it is not None else None
            if w is not None:
                try:
                    w.setParent(None)
                except Exception:
                    pass
                try:
                    w.deleteLater()
                except Exception:
                    pass
        self._batch_cells = []

    def _recalc_batch_canvas_size(self):

        canvas = getattr(self, 'batch_canvas', None)
        grid = getattr(self, 'batch_grid', None)
        scroll = getattr(self, 'batch_scroll', None)
        if canvas is None or grid is None or scroll is None:
            return
        try:
            viewport_w = int(scroll.viewport().width() or 0)
        except Exception:
            viewport_w = 0
        try:
            viewport_h = int(scroll.viewport().height() or 0)
        except Exception:
            viewport_h = 0

        cell_count = len(getattr(self, '_batch_cells', []) or [])
        if cell_count <= 0:
            total_w = int(viewport_w) if viewport_w > 0 else 0
            total_h = int(viewport_h) if viewport_h > 0 else 0
            try:
                canvas.setMinimumSize(int(total_w), int(total_h))
            except Exception:
                pass
            try:
                if total_w > 0:
                    canvas.setMaximumSize(16777215, 16777215)
            except Exception:
                pass
            try:
                if total_w > 0:
                    canvas.resize(int(total_w), canvas.height() if canvas.height() > 0 else int(total_h))
            except Exception:
                pass
            return

        side = int(getattr(self, '_thumb_side', 60) or 60)
        cols = 3
        rows = max(1, (int(cell_count) + cols - 1) // cols)
        m = grid.contentsMargins()
        spacing = int(grid.spacing() or 0)
        total_w = int(m.left()) + int(m.right()) + cols * side + spacing * (cols - 1)
        total_h = int(m.top()) + int(m.bottom()) + rows * side + spacing * (rows - 1)
        if viewport_w > 0:
            total_w = max(total_w, viewport_w)
        try:
            canvas.setMinimumSize(int(total_w), int(total_h))
        except Exception:
            pass
        try:
            canvas.setMaximumSize(int(total_w), 16777215)
        except Exception:
            pass
        try:
            canvas.resize(int(total_w), int(total_h))
        except Exception:
            pass

    def _rebuild_batch_canvas(self):
        layout = getattr(self, 'batch_grid', None)
        if layout is None:
            return

        imgs_all = list(getattr(self, '_images', []) or [])
        batch_imgs = [it for it in imgs_all if str(it.get('subfolder', "") or "") == '批量截图']
        cur_signature = (len(batch_imgs), tuple(id(it) for it in batch_imgs))
        prev_signature = getattr(self, '_batch_canvas_signature', None)
        prev_cell_count = len(getattr(self, '_batch_cells', []) or [])
        if prev_signature == cur_signature and prev_cell_count == len(batch_imgs):
            try:
                self._refresh_batch_cell_selection()
            except Exception:
                pass
            try:
                self._recalc_batch_canvas_size()
            except Exception:
                pass
            return
        self._batch_canvas_signature = cur_signature
        self._clear_batch_canvas()
        if not batch_imgs:
            try:
                self._recalc_batch_canvas_size()
            except Exception:
                pass
            return
        side = int(getattr(self, '_thumb_side', 50) or 50)
        cols = 3

        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        self._batch_cells = []
        for slot, it in enumerate(batch_imgs):
            real_idx = imgs_all.index(it)
            cell = _x52ac(slot, self, side=side, parent=self.batch_canvas)
            cell.set_image_index(int(real_idx))
            pm = it.get('pixmap', None)
            cell.set_pixmap(pm)
            cell.set_selected(int(real_idx) in sel)
            try:
                cell.clicked.connect(self._on_batch_cell_clicked)
            except Exception:
                pass
            row = slot // cols
            col = slot % cols
            layout.addWidget(cell, row, col, Qt.AlignLeft | Qt.AlignTop)
            self._batch_cells.append(cell)
        try:
            self._recalc_batch_canvas_size()
        except Exception:
            pass

    def _refresh_batch_cell_selection(self):

        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        for cell in list(getattr(self, '_batch_cells', []) or []):
            try:
                real_idx = int(cell.image_index())
            except Exception:
                continue
            try:
                cell.set_selected(real_idx in sel)
            except Exception:
                pass

    def _on_batch_cell_clicked(self, real_idx: int):

        try:
            real_idx = int(real_idx)
        except Exception:
            return
        imgs_all = list(getattr(self, '_images', []) or [])
        batch_imgs = [it for it in imgs_all if str(it.get('subfolder', "") or "") == '批量截图']
        if not batch_imgs:
            return
        try:
            target_item = imgs_all[real_idx]
        except Exception:
            return
        if str(target_item.get('subfolder', "") or "") != '批量截图':
            return
        self._select_only(int(real_idx))

    def _set_single_preview(self, idx: int | None):
        imgs = list(getattr(self, '_images', []) or [])
        if idx is None or idx < 0 or idx >= len(imgs):
            try:
                self.preview_label.setPixmap(QPixmap())
                self.preview_label.setText(L('dlg_img_no_preview'))
                self.preview_label.set_image_index(None)
            except Exception:
                pass
            try:
                self.preview_label.setProperty('placeholder', True)
            except Exception:
                pass
            try:
                self.preview_label.setProperty('selected', False)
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
            try:
                pv = getattr(self, 'preview_scroll', None)
                vp = pv.viewport() if pv is not None else None
                sz = vp.size() if vp is not None else None
                w = int(sz.width() or 0) if sz is not None else 0
                h = int(sz.height() or 0) if sz is not None else 0
                w = max(1, w)
                h = max(1, h)
                self.preview_label.setMinimumSize(w, h)
                self.preview_label.resize(w, h)
            except Exception:
                pass
            try:
                self._update_preview_placeholder_geometry()
            except Exception:
                pass
            try:
                self.preview_label.style().unpolish(self.preview_label)
                self.preview_label.style().polish(self.preview_label)
            except Exception:
                pass
            return
        pm = imgs[idx].get('pixmap', None)
        if pm is not None:
            try:
                self.preview_label.setText("")
            except Exception:
                pass
            try:
                self.preview_label.setProperty('placeholder', False)
            except Exception:
                pass
            try:
                self.preview_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            except Exception:
                pass
            self._apply_preview_pixmap(pm)
        try:
            self.preview_label.set_image_index(int(idx))
            self.preview_label.setProperty('selected', bool(getattr(self, '_selected_index', None) == idx))
        except Exception:
            pass
        try:
            self.preview_label.style().unpolish(self.preview_label)
            self.preview_label.style().polish(self.preview_label)
        except Exception:
            pass

    def _select_image(self, idx: int | None):

        if idx is None:
            self._selected_indices = set()
            self._selected_index = None
            imgs = list(getattr(self, '_images', []) or [])
            disp = getattr(self, '_display_index', None)
            try:
                disp = int(disp) if disp is not None else 0
            except Exception:
                disp = 0
            disp = max(0, min(len(imgs) - 1, disp)) if imgs else None
            self._display_index = disp
            self._set_single_preview(disp)
            try:
                self._rebuild_batch_canvas()
            except Exception:
                pass
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
            return
        self._select_only(int(idx))

    def _select_only(self, idx: int):
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            self._selected_indices = set()
            self._selected_index = None
            self._display_index = None
            self._set_single_preview(None)
            try:
                self._rebuild_batch_canvas()
            except Exception:
                pass
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
            return
        try:
            idx = int(idx)
        except Exception:
            idx = 0
        idx = max(0, min(len(imgs) - 1, idx))
        self._selected_indices = {idx}
        self._selected_index = idx
        self._display_index = idx
        self._set_single_preview(idx)
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _toggle_image_selection(self, idx: int):
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        try:
            idx = int(idx)
        except Exception:
            return
        if idx < 0 or idx >= len(imgs):
            return
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel = set()
        if idx in sel:
            sel.discard(idx)
        else:
            sel.add(idx)
        self._selected_indices = sel

        if len(sel) == 1:
            self._selected_index = next(iter(sel))
        elif len(sel) == 0:
            self._selected_index = None
        else:
            self._selected_index = None

        self._display_index = idx
        self._set_single_preview(idx)
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _select_all_images(self):
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            self._selected_indices = set()
            self._selected_index = None
            self._display_index = None
            self._set_single_preview(None)
        else:
            self._selected_indices = set(range(len(imgs)))
            self._selected_index = None
            self._display_index = len(imgs) - 1
            self._set_single_preview(self._display_index)
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _on_batch_cell_right_clicked(self, idx: int, global_pos):

        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        try:
            idx = int(idx)
        except Exception:
            return
        if idx < 0 or idx >= len(imgs):
            return
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                      if 0 <= int(i) < len(imgs))
        except Exception:
            sel = set()
        if idx not in sel:
            sel.add(int(idx))
            self._selected_indices = sel
            self._selected_index = int(idx)
            try:
                self._display_index = int(idx)
            except Exception:
                pass
            try:
                self._set_single_preview(int(idx))
            except Exception:
                pass
            try:
                self._rebuild_batch_canvas()
            except Exception:
                pass
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
        self._show_image_context_menu(None, global_pos)

    def _select_image_by_label(self, label):
        try:
            idx = label.image_index()
        except Exception:
            idx = None
        if idx is None and label is getattr(self, 'preview_label', None):
            try:
                idx = self.preview_label.image_index()
            except Exception:
                idx = None
        if idx is None:
            return
        try:
            idx = int(idx)
        except Exception:
            return

        cur = set()
        try:
            cur = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            cur = set()
        if len(cur) == 1 and int(next(iter(cur))) == idx:
            self._select_image(None)
            return
        self._select_only(idx)

    def _delete_image(self, idx: int):
        imgs = list(getattr(self, '_images', []) or [])
        if idx < 0 or idx >= len(imgs):
            return
        try:
            imgs.pop(int(idx))
        except Exception:
            return
        self._images = imgs
        sel = getattr(self, '_selected_index', None)
        if sel is not None:
            try:
                sel = int(sel)
            except Exception:
                sel = None
        if sel is not None:
            if sel == idx:
                sel = min(idx, len(imgs) - 1) if imgs else None
            elif sel > idx:
                sel = sel - 1
        self._selected_index = sel

        sel_multi = set()
        try:
            sel_multi = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set()))
        except Exception:
            sel_multi = set()
        if idx in sel_multi:
            sel_multi.discard(idx)
        sel_multi = {i - 1 if i > idx else i for i in sel_multi}
        sel_multi = {i for i in sel_multi if 0 <= i < len(imgs)}
        self._selected_indices = sel_multi
        if sel_multi and self._selected_index is None and len(sel_multi) == 1:
            self._selected_index = next(iter(sel_multi))
        disp = getattr(self, '_display_index', None)
        if disp is not None:
            try:
                disp = int(disp)
            except Exception:
                disp = None
        if disp is not None:
            if disp == idx:
                disp = min(idx, len(imgs) - 1) if imgs else None
            elif disp > idx:
                disp = disp - 1
        self._display_index = disp
        self._sync_names_edit_from_images()
        if not imgs:
            self._display_index = None
            self._selected_index = None
            self._selected_indices = set()
            self._set_single_preview(None)
            self._rebuild_batch_canvas()
            try:
                self._sync_similarity_slider_from_selected()
            except Exception:
                pass
            return
        if sel is not None:
            self._select_image(sel)
            return
        if self._display_index is None:
            self._display_index = 0
        self._set_single_preview(int(self._display_index))
        self._rebuild_batch_canvas()
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _delete_selected_images(self):

        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        sel = set()
        try:
            sel = set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                      if 0 <= int(i) < len(imgs))
        except Exception:
            sel = set()
        if not sel:
            disp = getattr(self, '_display_index', None)
            if disp is not None:
                try:
                    di = int(disp)
                    if 0 <= di < len(imgs):
                        sel = {di}
                except Exception:
                    pass
        if not sel:
            return
        for idx in sorted(sel, reverse=True):
            self._delete_image(int(idx))

    def _rename_image(self, idx: int, new_name: str):
        imgs = list(getattr(self, '_images', []) or [])
        if idx < 0 or idx >= len(imgs):
            return
        fixed = self._ensure_unique_name(new_name, exclude_index=int(idx))
        try:
            imgs[int(idx)]['name'] = fixed
        except Exception:
            return
        self._images = imgs
        self._sync_names_edit_from_images()
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass

    def _show_image_context_menu(self, label, global_pos):

        idx = None
        if label is not None:
            try:
                idx = label.image_index()
            except Exception:
                idx = None
            if idx is None and label is getattr(self, 'preview_label', None):
                try:
                    idx = self.preview_label.image_index()
                except Exception:
                    idx = None
        imgs = list(getattr(self, '_images', []) or [])
        sel_count = 0
        try:
            sel_count = len(set(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                                if 0 <= int(i) < len(imgs)))
        except Exception:
            sel_count = 0
        if idx is None and sel_count == 0:
            return
        target_idx = None
        if idx is not None and 0 <= int(idx) < len(imgs):
            target_idx = int(idx)
        elif sel_count == 1:
            try:
                only = next(iter(int(i) for i in list(getattr(self, '_selected_indices', set()) or set())
                                 if 0 <= int(i) < len(imgs)))
                target_idx = int(only)
            except Exception:
                target_idx = None
        menu = QMenu(self)
        act_select_all = None
        if sel_count < len(imgs):
            act_select_all = menu.addAction(L('dlg_img_select_all').format(count=len(imgs)))
        act_del_selected = None
        if sel_count > 0:
            act_del_selected = menu.addAction(L('dlg_img_delete_selected').format(count=sel_count))
        elif idx is not None and 0 <= int(idx) < len(imgs):
            act_del_selected = menu.addAction(L('dlg_img_delete'))
        act_rename = None
        if idx is not None and 0 <= int(idx) < len(imgs):
            act_rename = menu.addAction(L('dlg_rename_title'))
        act_open_folder = None
        if target_idx is not None and 0 <= int(target_idx) < len(imgs):
            act_open_folder = menu.addAction(L('dlg_img_open_folder'))
        act_wand = None
        if target_idx is not None and 0 <= int(target_idx) < len(imgs):
            act_wand = menu.addAction(L('dlg_img_magic_wand'))
        chosen = menu.exec(global_pos)
        if chosen is None:
            return
        if chosen == act_select_all:
            self._select_all_images()
            return
        if chosen == act_del_selected:
            if sel_count > 0:
                self._delete_selected_images()
            elif idx is not None:
                self._delete_image(int(idx))
            return
        if chosen == act_rename and idx is not None and 0 <= int(idx) < len(imgs):
            cur = str(imgs[int(idx)].get('name', "") or "")
            from mainapp.zujian.dialog_behavior import ask_rename
            val, ok = ask_rename(self, L('dlg_rename_title'), L('dlg_img_name_label'), text=cur)
            if ok:
                self._rename_image(int(idx), str(val or ""))
            return
        if chosen == act_open_folder and target_idx is not None:
            self._open_image_in_explorer(int(target_idx), global_pos)
            return
        if chosen == act_wand and target_idx is not None:
            self._open_magic_wand(int(target_idx))

    def _image_is_saved(self, item) -> bool:
        try:
            sp = str((item or {}).get('saved_path', "") or "").strip()
        except Exception:
            sp = ""
        if not sp:
            return False
        try:
            return bool(os.path.exists(sp))
        except Exception:
            return False

    def _open_image_in_explorer(self, idx: int, global_pos):
        imgs = list(getattr(self, '_images', []) or [])
        try:
            idx = int(idx)
        except Exception:
            return
        if idx < 0 or idx >= len(imgs):
            return
        item = imgs[idx]
        if not self._image_is_saved(item):
            try:
                self._show_annotation_tooltip(L('dlg_img_not_saved'), global_pos)
            except Exception:
                pass
            return
        sp = ""
        try:
            sp = str(item.get('saved_path', "") or "").strip()
        except Exception:
            sp = ""
        if not sp:
            try:
                self._show_annotation_tooltip(L('dlg_img_not_saved'), global_pos)
            except Exception:
                pass
            return
        try:
            folder = os.path.dirname(sp)
        except Exception:
            folder = ""
        if not folder or not os.path.isdir(folder):
            return
        try:
            if sys.platform.startswith('win'):
                try:
                    os.startfile(folder)
                except Exception:
                    try:
                        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
                    except Exception:
                        pass
            else:
                try:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
                except Exception:
                    pass
        except Exception:
            pass

    def _open_magic_wand(self, idx: int):

        try:
            idx = int(idx)
        except Exception:
            return
        imgs = list(getattr(self, '_images', []) or [])
        if idx < 0 or idx >= len(imgs):
            return
        item = imgs[idx]
        try:
            from mainapp.zujian.magic_wand import MagicWandDialog
        except Exception as e:
            try:
                self._show_annotation_tooltip(f"魔棒抠图模块不可用: {e}", None)
            except Exception:
                pass
            return
        path = str(item.get('saved_path', "") or "").strip()
        src = item.get('pixmap', None)
        dlg = None
        if path and os.path.exists(path):
            try:
                dlg = MagicWandDialog(path=path, parent=self)
            except Exception:
                dlg = None
        if dlg is None and src is not None:
            try:
                dlg = MagicWandDialog(image=src, parent=self)
            except Exception:
                dlg = None
        if dlg is None:
            try:
                self._show_annotation_tooltip('当前模板无可编辑的图片', None)
            except Exception:
                pass
            return
        try:
            ok = bool(dlg.exec())
        except Exception:
            ok = False
        if not ok:
            return

        try:
            rp = dlg.result_pixmap()
            if rp is not None and not rp.isNull():
                item['pixmap'] = rp
        except Exception:
            pass
        self._images = imgs
        try:
            self._set_single_preview(idx)
        except Exception:
            pass
        try:
            self._rebuild_batch_canvas()
        except Exception:
            pass
        try:
            mark_dirty(self)
        except Exception:
            pass

    def _show_annotation_tooltip(self, text: str, global_pos):
        try:
            old = getattr(self, '_annotation_tooltip', None)
            if old is not None:
                try:
                    old.destroy()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            tip = _xeb53(str(text or ""), global_pos)
        except Exception:
            return
        try:
            self._annotation_tooltip = tip
        except Exception:
            pass
        try:
            QTimer.singleShot(2200, lambda t=tip: t.destroy())
        except Exception:
            pass

    def _on_image_names_text_changed(self, text: str):
        if getattr(self, '_names_sync_lock', False):
            return
        mark_dirty(self)
        try:
            self._pending_names_text = str(text or "")
        except Exception:
            self._pending_names_text = ""
        try:
            self._names_debounce_timer.start()
        except Exception:
            self._apply_pending_names_text()

    def _apply_pending_names_text(self):
        if getattr(self, '_names_sync_lock', False):
            return
        tokens = self._parse_name_tokens(getattr(self, '_pending_names_text', "") or "")
        imgs = list(getattr(self, '_images', []) or [])
        if not imgs:
            return
        name_to_indices = {}
        for i, it in enumerate(imgs):
            n = str(it.get('name', "") or "")
            name_to_indices.setdefault(n, []).append(i)
        used = set()
        new_imgs = []
        for t in tokens:
            if t in name_to_indices and name_to_indices[t]:
                cand_i = None
                for i in list(name_to_indices[t]):
                    if i not in used:
                        cand_i = i
                        break
                if cand_i is None:
                    continue
                used.add(cand_i)
                new_imgs.append(imgs[cand_i])
        if not new_imgs:
            self._images = []
            self._selected_index = None
            self._selected_indices = set()
            self._display_index = None
            self._sync_names_edit_from_images()
            self._select_image(None)
            return
        old_selected_name = None
        old_display_name = None
        try:
            sel = getattr(self, '_selected_index', None)
            if sel is not None and 0 <= int(sel) < len(imgs):
                old_selected_name = str(imgs[int(sel)].get('name', "") or "")
        except Exception:
            old_selected_name = None
        try:
            disp = getattr(self, '_display_index', None)
            if disp is not None and 0 <= int(disp) < len(imgs):
                old_display_name = str(imgs[int(disp)].get('name', "") or "")
        except Exception:
            old_display_name = None
        self._images = new_imgs
        self._sync_names_edit_from_images()
        new_sel = None
        if old_selected_name:
            for i, it in enumerate(new_imgs):
                if str(it.get('name', "") or "") == old_selected_name:
                    new_sel = i
                    break
        new_disp = None
        if old_display_name:
            for i, it in enumerate(new_imgs):
                if str(it.get('name', "") or "") == old_display_name:
                    new_disp = i
                    break
        if new_sel is not None:
            self._select_image(new_sel)
            return
        self._selected_index = None
        self._selected_indices = set()
        self._display_index = new_disp if new_disp is not None else 0
        self._set_single_preview(int(self._display_index))
        self._rebuild_batch_canvas()
        try:
            self._sync_similarity_slider_from_selected()
        except Exception:
            pass
