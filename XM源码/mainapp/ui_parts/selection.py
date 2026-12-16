"""卡片查找、定位、对齐、排列与缩放。"""
from PySide6.QtCore import QPointF, Qt
from mainapp.group_frame import GroupFrameItem
from .node_item import NodeItem
from .theme import _afd


class WindowSelection:
    # ── 工具栏「ID/名称搜索」 ─────────────────────────────────────────────
    # 匹配/排序/回车循环都在 mainapp.zujian.card_search 里 (纯逻辑, 可离线自检);
    # 这里只负责: 拿画布上的卡片 -> 定位 -> 选中。
    def _card_search_state(self):
        _afd('1UgIiqnsGD/c9WsL/WGCb2LHFjf1/Hfr1k8sQjytUS2SqmVCtlTNHFCmeQ2ljUGMuV5z2a5x3Wf9rQEclxCiOB3zQFTDmhLmpjUe8jasUg6QvkRNmUjCP0ukXRGnonePjHO0S/fKfw==')
        walker = getattr(self, "_card_search_walker", None)
        if walker is None:
            try:
                from mainapp.zujian.card_search import CardSearchWalker
                walker = CardSearchWalker()
            except Exception:
                walker = None
            try:
                self._card_search_walker = walker
            except Exception:
                pass
        return walker

    def _card_search_visible_items(self):
        _afd('1W4Fh53HGhXN910n/k2gb2LH25eml1aNuVS2STStQReRqWGOMNUCbkriFzTQ/0vq2FcMhIjm3a5W9FcF/Gmjb2z4FAXA/GDc2GwCh4/UGijM+kQMMxaqCvJJ0Z1jOtdKEPNx3oKtRgWSq3pMvHTCC0WlYSF5OhDWpjQt5vLWdGnxuAATqxKwDNh30Vn+lxDWpjYZ1TRiGhXN910n/k2gbmD9Fhn5/H/6EPDOOkwS1KGTgGlBinjPJW9J0Z1jOtdKEPO+i6/SFS/S92oP+XWmb0TVFgbH+XfnHPNz7buuRiSflWhBi0jPGHVq3Z2nonmPvXJx65OuRQGep1JBlXfOMHamfQSqn3qOiF1w7IavRw6VkmeuOtUKqNhj0Z0=')
        try:
            scene = self.view._scene
        except Exception:
            return []
        out = []
        try:
            out.extend(list(getattr(scene, _afd('XrzyB2c='), {}).values()))
        except Exception:
            pass
        try:
            out.extend(list(getattr(scene, _afd('V6H5F2Q5'), {}).values()))
        except Exception:
            pass
        return [it for it in out if it is not None]

    def _card_search_toast(self, key, *args):
        try:
            text = self._ui_text(key)
            if args:
                text = str(text).format(*args)
            self.view.show_toast(text, duration=1800)
        except Exception:
            pass

    def on_card_search_changed(self, _text=""):
        _afd('2G0Fh5HvGyDw92Mh/1uTbEDDFDLbINeOiHFw7J2saiaerX5BoFMGqB/YRVvNvx/dgzYe0vPmUWXOkgAYuhC7NRz7XFjOuxDjtzAW4A==')
        walker = self._card_search_state()
        if walker is not None:
            try:
                walker.reset()
            except Exception:
                pass
        self._card_search_jump(announce=False)

    def on_card_search_next(self):
        _afd('1UgIiqnsx6GTgmlAonXOM0WlbhirtVVKHe22iqP5GTn99l0k/0mKqNCmeQ2moGKPq01zxqBjxqGQn0dAoHPMF12rXh9jN8lK1GgYhbjmGTn291kE/0mqbV/IEj3B')
        self._card_search_jump(announce=True)

    def _card_search_jump(self, announce=True):
        try:
            query = str(self.card_search_edit.text() or "")
        except Exception:
            query = ""
        hits = []
        try:
            from mainapp.zujian.card_search import find_items
            hits = find_items(self._card_search_visible_items(), query)
        except Exception:
            hits = []
        if not hits:
            # 打字打一半没命中是常态, 不打扰; 敲了回车还没找到才提示一下。
            if announce and query.strip():
                self._card_search_toast("toolbar_search_none", query.strip())
            return
        walker = self._card_search_state()
        try:
            index = walker.next(query, hits) if walker is not None else 0
        except Exception:
            index = 0
        if index < 0 or index >= len(hits):
            index = 0
        self._locate_item(hits[index])

    def _locate_item(self, item):
        _afd('1lkchqzKGD3W92gF/XytbnDVFQXD/k/A128Aha/OGzrs920U8lKsbXfgFQXu82De1Wogi5TDGTnb90snOt3NJXGnSgqnoHmPrHtx9q+vRQKSqm9DmEzPJnunST2nonxD01MU')
        view = getattr(self, _afd('RrrzFQ=='), None)
        if item is None or view is None:
            return
        is_group = hasattr(item, "group_id")
        try:
            if is_group:
                # 编组走 group_id (字符串)。这里**不能**借 view._select_item_or_point:
                # 它先按 int(item_id) 找卡片, 纯数字的编组编号会先撞上同号的卡片。
                scene = getattr(view, "_scene", None)
                if scene is not None:
                    scene.clearSelection()
                item.setSelected(True)
                view._node_model.touch_selections()
                view._edge_model.touch_selections()
                for row in range(len(view._group_model._ids)):
                    view._group_model._emit_data_changed(row, _afd('Q7b6B3c+mOU='))
                view.update_mouse_status()
            else:
                # 与画布点击同一套: 清空选择 + 通知两个模型刷新选中态。
                view._select_item_or_point(str(int(getattr(item, _afd('XrzyB0sjmQ=='), 0) or 0)), 0.0, 0.0, 0)
        except Exception:
            try:
                scene = getattr(view, "_scene", None)
                if scene is not None:
                    scene.clearSelection()
                item.setSelected(True)
            except Exception:
                pass
        try:
            view.centerOn(item.sceneBoundingRect().center())
        except Exception:
            try:
                pos = item.pos()
                view.centerOn(pos.x(), pos.y())
            except Exception:
                pass

    def _selected_nodes(self):
        try:
            sels = self.scene.selectedItems()
        except Exception:
            sels = []
        out = []
        for it in list(sels or []):
            if isinstance(it, NodeItem):
                out.append(it)
        return out

    def _group_all_node_ids(self, group):
        _afd('128Aha/O1WTmuQARlhCPHx3uYVr/jBDRtPp/5ZitZwWTl01NmV3PBVmkeDpjc5OJsFE=')
        try:
            fn = getattr(group, "_all_descendant_node_ids", None)
            ids = fn() if callable(fn) else set(getattr(group, _afd('U7v/DnAVk+4Sd7rNfoY='), set()) or set())
        except Exception:
            ids = set(getattr(group, _afd('U7v/DnAVk+4Sd7rNfoY='), set()) or set())
        out = set()
        for nid in ids:
            try:
                out.add(int(nid))
            except Exception:
                continue
        return out

    def _group_all_group_ids(self, group):
        _afd('128Aha/OFAb691Ao/1C9b2LHFDjr83TC1X4GhajcGjryMs1AonjPGFOrdhemrUZD01MU')
        groups = getattr(self.scene, _afd('V6H5F2Q5'), {}) or {}
        out = []
        seen = {str(getattr(group, "group_id", ""))}
        stack = [group]
        while stack:
            cur = stack.pop()
            for cid in (getattr(cur, _afd('U7v/DnAVmvMZZ5X7c5FZ'), set()) or set()):
                try:
                    cid = str(cid)
                except Exception:
                    continue
                if cid in seen:
                    continue
                seen.add(cid)
                g = groups.get(cid)
                if g is not None:
                    out.append(g)
                    stack.append(g)
        return out

    def _group_contains_node(self, group, node) -> bool:
        try:
            return int(getattr(node, _afd('XrzyB0sjmQ=='), 0) or 0) in self._group_all_node_ids(group)
        except Exception:
            return False

    def _group_contains_group(self, outer, inner) -> bool:
        try:
            inner_id = str(getattr(inner, "group_id", ""))
        except Exception:
            return False
        if not inner_id:
            return False
        for g in self._group_all_group_ids(outer):
            if str(getattr(g, "group_id", "")) == inner_id:
                return True
        return False

    def _selected_items(self):
        _afd('2VMfhqznGhvyOM9Bl1TNAX9j2p2kpmGNi1e8SDhqGDjA92ww82yOqh30Q1r4lR/ImzUJ8vDyV2j2mwEctxKWHh/4dVj7vBD3sDsj0jatZwWQmnVBi23JCHpJ+51jOtdKEPO2hJ/cGAveMsqE/1qTYUXT0ZJj/Hn41VsBi5f3Gw3/+lo9/k2AYWPFFC3L/Vn9Ctm2QjRq3aFWMsWEMNXNNG6kSjmqnXuNqldz77WtdAaepXpDh3XNNG6kSjmnoneChWR+16Rm3WXOnw0npxCsBRDEW1j0qxDEpzcu4vLmXGXLnwIDodUCbWjlFDXa/kvw2HE9hbPxGTnS9EkFM84gqNhj0Z1jOtdKEPm2h6HGGCTh9X8g/1i6b0TVFgbH/2fm10MQQjyvUwKepXpDh3XPLG6mQD+kpmGNi1d+16RjHgH0GMWEOtUKqNhj')
        try:
            sels = self.scene.selectedItems()
        except Exception:
            sels = []
        groups = []
        nodes = []
        for it in list(sels or []):
            if isinstance(it, GroupFrameItem):
                groups.append(it)
            elif isinstance(it, NodeItem):
                nodes.append(it)
        top_groups = []
        for g in groups:
            if any(other is not g and self._group_contains_group(other, g) for other in groups):
                continue
            top_groups.append(g)
        out = list(top_groups)
        for n in nodes:
            if any(self._group_contains_node(g, n) for g in top_groups):
                continue
            out.append(n)
        return out

    def _groups_of_node_item(self, node):
        _afd('2GwPh6jqGAzX9Wwj/W6ebnbmFzTD/0b010kShajcGjryMs1CqFTMFHGmQQyks02CkXu/gZTI')
        out = []
        try:
            nid = int(getattr(node, _afd('XrzyB0sjmQ=='), 0) or 0)
        except Exception:
            return out
        try:
            for g in list((getattr(self.scene, _afd('V6H5F2Q5'), {}) or {}).values()):
                if nid in (getattr(g, _afd('U7v/DnAVk+4Sd7rNfoY='), set()) or set()):
                    out.append(g)
        except Exception:
            pass
        return out

    def _move_item_tree(self, item, dx: float, dy: float):
        _afd('1l8fQjwuha1WdpyNOhKNMx3JWVn7mhLWkDYbw/PDemf+hAEcmhGSIh//Z1r4nhTqstmcQjRq3aFWMsVDpmPNM3x50VjnjBHLtvO9Qv3NcWjrsAAhshypIB3OUFrKnddBEDYj7vHvamTbggIYjBKRDBz7cVX2rRLTgzQx2TSofRWUknGE/W6SbVf6FDrj/kr/1mE3h5vS0aGSqmhDjl3DD3WkXypvENdKEPO2QjRqGA7c+2U+/WqPbVzVFAzB/Uv812gSi5PHGxfG+lEQ/2Wis9imfBykk3BQEDYZyPHAVWTYkQ0jsBCdOdRjFBPA/H7q1WIIhY7OGj3g9V4g83Knbm7zGQn3/2fi01MUaDRq3aFWMsWE')
        try:
            dx = float(dx)
            dy = float(dy)
        except Exception:
            return
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return
        delta = QPointF(dx, dy)
        if isinstance(item, GroupFrameItem):
            moved_groups = [item] + self._group_all_group_ids(item)
            for nid in self._group_all_node_ids(item):
                n = (getattr(self.scene, _afd('XrzyB2c='), {}) or {}).get(nid)
                if n is None:
                    continue
                try:
                    n.setPos(n.pos() + delta)
                except Exception:
                    pass
            for g in moved_groups:
                try:
                    g.setPos(g.pos() + delta)
                except Exception:
                    pass
            for g in moved_groups:
                try:
                    if hasattr(self.scene, "notify_group_moved"):
                        self.scene.notify_group_moved(g)
                except Exception:
                    pass
            return
        try:
            item.setPos(item.pos() + delta)
        except Exception:
            pass
        for g in self._groups_of_node_item(item):
            try:
                g._recompute_bounds()
            except Exception:
                pass

    def _align_items(self, mode: str):
        nodes = self._selected_items()
        if len(nodes) <= 0:
            return
        rects = []
        for n in list(nodes):
            try:
                rects.append(n.sceneBoundingRect())
            except Exception:
                pass
        if not rects:
            return
        try:
            left = min(r.left() for r in rects)
            right = max(r.right() for r in rects)
            top = min(r.top() for r in rects)
            bottom = max(r.bottom() for r in rects)
        except Exception:
            return
        cx = (left + right) * 0.5
        cy = (top + bottom) * 0.5
        for n in list(nodes):
            try:
                r = n.sceneBoundingRect()
            except Exception:
                continue
            dx = 0.0
            dy = 0.0
            if mode == _afd('XLbwFg=='):
                dx = float(left - r.left())
            elif mode == _afd('QrrxCmA='):
                dx = float(right - r.right())
            elif mode == _afd('RrDzDGAvjw=='):
                dy = float(cy - r.center().y())
            elif mode == _afd('RLzm'):
                dy = float(top - r.top())
            elif mode == _afd('UrziFnsn'):
                dy = float(bottom - r.bottom())
            elif mode == _afd('WLDzDGAvjw=='):
                dx = float(cx - r.center().x())
            else:
                continue
            try:
                self._move_item_tree(n, dx, dy)
            except Exception:
                pass

        self._mark_dirty()
        try:
            v = getattr(self, _afd('RrrzFQ=='), None)
            if v is not None and hasattr(v, _afd('b6HzE2EvjvUpdJDIdqpY7Z4xlM4r')):
                v._request_full_refresh()
        except Exception:
            pass

    def on_align_left(self):
        self._align_items(_afd('XLbwFg=='))

    def on_align_right(self):
        self._align_items(_afd('QrrxCmA='))

    def on_align_vcenter(self):
        self._align_items(_afd('RrDzDGAvjw=='))

    def on_align_top(self):
        self._align_items(_afd('RLzm'))

    def on_align_bottom(self):
        self._align_items(_afd('UrziFnsn'))

    def on_align_hcenter(self):
        self._align_items(_afd('WLDzDGAvjw=='))

    def _arrange_items(self, mode: str):
        items = self._selected_items()
        if len(items) <= 1:
            return
        # 一律按**场景外框**排: 卡片的 pos 就是它的左上角, 编组的 pos 却不是
        # (外框的 _rect 原点在标题上方, y 是负的) —— 混着用 pos 排会让编组
        # 跟卡片差出半个标题的高度, 看起来就是"没对齐"。
        entries = []
        for it in list(items):
            try:
                entries.append((it, it.sceneBoundingRect()))
            except Exception:
                continue
        if len(entries) <= 1:
            return
        if mode == _afd('WA=='):
            try:
                entries.sort(key=lambda t: (float(t[1].x()), float(t[1].y())))
            except Exception:
                pass
            try:
                ys = [float(r.y()) for _it, r in entries]
                ys.sort()
                y = ys[len(ys) // 2] if ys else 0.0
            except Exception:
                y = 0.0
            try:
                x = min(float(r.x()) for _it, r in entries)
            except Exception:
                x = 0.0
            gap = 28.0
            for it, r in entries:
                try:
                    self._move_item_tree(it, float(x) - float(r.x()), float(y) - float(r.y()))
                except Exception:
                    pass
                x += max(60.0, float(r.width())) + gap
        elif mode == _afd('Rg=='):
            try:
                entries.sort(key=lambda t: (float(t[1].y()), float(t[1].x())))
            except Exception:
                pass
            try:
                xs = [float(r.x()) for _it, r in entries]
                xs.sort()
                x = xs[len(xs) // 2] if xs else 0.0
            except Exception:
                x = 0.0
            try:
                y = min(float(r.y()) for _it, r in entries)
            except Exception:
                y = 0.0
            gap = 22.0
            for it, r in entries:
                try:
                    self._move_item_tree(it, float(x) - float(r.x()), float(y) - float(r.y()))
                except Exception:
                    pass
                y += max(60.0, float(r.height())) + gap
        self._mark_dirty()
        try:
            v = getattr(self, _afd('RrrzFQ=='), None)
            if v is not None and hasattr(v, _afd('b6HzE2EvjvUpdJDIdqpY7Z4xlM4r')):
                v._request_full_refresh()
        except Exception:
            pass

    def on_arrange_h(self):
        self._arrange_items(_afd('WA=='))

    def on_arrange_v(self):
        self._arrange_items(_afd('Rg=='))

    def on_toggle_edge_straight(self, checked: bool):

        try:
            if hasattr(self.scene, _afd('Q7biPXEumuQpYZHWe5xN4Iw=')):
                self.scene.set_edge_straight(bool(checked))
            else:
                self.scene.edge_straight = bool(checked)
        except Exception:
            pass

        try:
            view = getattr(self, _afd('RrrzFQ=='), None)
            if view is not None and hasattr(view, _afd('b6HzBGYvjukpd4HDf4Y=')):
                view._refresh_edges()
        except Exception:
            pass

        self._save_settings_now()

    def on_view_scale_changed(self, scale):

        try:
            from mainapp.qml_canvas.quick_view import SCALE_BASE

            _base = float(SCALE_BASE or 1.0)
        except Exception:
            _base = 1.0
        try:
            pct = int(round(float(scale) / _base * 100.0))
        except Exception:
            pct = 100
        if pct <= 0:
            pct = 1
        try:
            if hasattr(self, _afd('Srz5D0smnOMTfg==')) and self.zoom_label is not None:
                txt = f"{pct}%"
                self.zoom_label.setText(txt)
                self.zoom_label._cached_value = txt
        except Exception:
            pass

    def set_zoom_percent(self, pct):
        try:
            factor = max(0.05, min(10.00, float(pct) / 100.0))
            self.view.resetTransform()
            self.view.scale(factor, factor)
            if hasattr(self.view, _afd('b6DvDHcVke4BTYHBbpRD5Kcuntkm')):
                self.view._sync_low_detail_mode()
        except Exception:
            pass

    def fit_graph_to_view(self):
        rect = self.scene.itemsBoundingRect()
        if rect.isNull():
            return
        rect = rect.adjusted(-60, -60, 60, 60)
        viewport_size = self.view.viewport().size()
        if viewport_size.width() > 0 and viewport_size.height() > 0:
            scale_x = viewport_size.width() / rect.width()
            scale_y = viewport_size.height() / rect.height()
            fit_scale = min(scale_x, scale_y)
            if fit_scale >= 1.0:
                self.view.resetTransform()
                self.view.scale(1.0, 1.0)
            else:
                self.view.fitInView(rect, Qt.KeepAspectRatio)
        else:
            self.view.fitInView(rect, Qt.KeepAspectRatio)
        self.view.centerOn(rect.center())
        try:
            if hasattr(self.view, _afd('b6DvDHcVke4BTYHBbpRD5Kcuntkm')):
                self.view._sync_low_detail_mode()
        except Exception:
            pass
