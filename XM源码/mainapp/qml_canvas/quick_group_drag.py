"""Group collapse, movement of descendants, multi-selection and resize."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF


class GroupDrag:
    def _toggle_group(self, groupId):
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None:
            return
        try:
            fn = getattr(group, 'toggle_collapsed', None)
            if callable(fn):
                fn()
        except Exception:
            pass
        try:
            row = self._group_model._index_for_id(str(groupId))
            if row >= 0:
                self._group_model._emit_data_changed(row, 'collapsed')
                self._group_model._emit_data_changed(row, 'height')
                self._group_model._emit_data_changed(row, 'y')
        except Exception:
            pass
        self._request_full_refresh()

    def _begin_group_drag(self, groupId, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None:
            return
        try:
            self._group_drag_orig_pos = QPointF(group.pos())
        except Exception:
            self._group_drag_orig_pos = QPointF(0.0, 0.0)

        self._group_drag_press_view_pos = QPointF(float(viewX), float(viewY))
        self._group_drag_orig_press_pos = QPointF(float(viewX), float(viewY))
        self._group_drag_active_id = str(groupId)
        self._group_drag_committed = False
        self._last_group_drag_delta = None

        self._group_drag_affected_edges = []
        self._group_drag_affected_edge_rows = []
        self._group_drag_moved_node_ids = set()

        self._group_drag_child_node_ids = set()
        self._group_drag_child_group_ids = []
        self._group_drag_group_row = self._group_model._index_for_id(str(groupId))
        try:

            descendant_ids = set()
            try:
                fn = getattr(group, '_all_descendant_node_ids', None)
                descendant_ids = fn() if callable(fn) else set(getattr(group, 'child_node_ids', set()) or set())
            except Exception:
                descendant_ids = set(getattr(group, 'child_node_ids', set()) or set())
            for nid in descendant_ids:
                try:
                    self._group_drag_moved_node_ids.add(int(nid))
                except Exception:
                    continue

            stack = [group]
            seen = {str(groupId)}
            while stack:
                cur = stack.pop()
                for cid in (getattr(cur, 'child_group_ids', set()) or []):
                    try:
                        cid = str(cid)
                    except Exception:
                        continue
                    if cid in seen:
                        continue
                    seen.add(cid)
                    cg = scene.groups.get(cid)
                    if cg is not None:
                        self._group_drag_child_group_ids.append(cid)
                        stack.append(cg)

            # 多选时: **其它被选中的编组**(连同它们的后代) 和 **被选中的卡片**
            # 也一起走 —— 用户框选/多选了几个编组后拖其中一个, 期望的是整组一起
            # 移动, 而不是只动被按住的那一个。必须赶在下面算 rows / origins 之前。
            self._collect_group_drag_partners(scene, group)
            self._group_drag_moved_node_rows = [
                self._node_model._index_for_id(nid)
                for nid in self._group_drag_moved_node_ids
            ]
            self._group_drag_child_group_rows = [
                self._group_model._index_for_id(cid)
                for cid in self._group_drag_child_group_ids
            ]

            for cid in self._group_drag_child_group_ids:
                try:
                    cg = scene.groups.get(cid)
                    if cg is not None:
                        fn = getattr(cg, '_all_descendant_node_ids', None)
                        for nid in (fn() if callable(fn) else set(getattr(cg, 'child_node_ids', set()) or set())):
                            try:
                                self._group_drag_child_node_ids.add(int(nid))
                            except Exception:
                                continue
                except Exception:
                    continue
            for edge in list(getattr(scene, 'edges', []) or []):
                try:
                    sn = int(edge.start_port.node.node_id)
                    en = int(edge.end_port.node.node_id)
                except Exception:
                    continue
                if sn in self._group_drag_moved_node_ids or en in self._group_drag_moved_node_ids:
                    self._group_drag_affected_edges.append(edge)
                    self._group_drag_affected_edge_rows.append(
                        self._edge_model._index_for_id(id(edge))
                    )
        except Exception:
            pass
        try:
            scene._group_drag_target = group
            origins = {}
            for nid in list(self._group_drag_moved_node_ids):
                try:
                    n = scene.nodes.get(int(nid))
                    if n is not None:
                        origins[id(n)] = QPointF(n.scenePos())
                except Exception:
                    pass
            for child_group_id in list(self._group_drag_child_group_ids):
                try:
                    child_group = scene.groups.get(str(child_group_id))
                    if child_group is not None:
                        origins[id(child_group)] = QPointF(child_group.scenePos())
                except Exception:
                    pass
            scene._group_drag_origins = origins
        except Exception:
            pass

    def _collect_group_drag_partners(self, scene, group):
        """把"别的选中项"并进这一次编组拖动 (编组多选时整组一起走)。

        收集三样东西 (都写进 _begin_group_drag 已经建好的那几个集合里, 后面的
        预览/提交逻辑就不用改):
          * 其它被选中的编组 -> _group_drag_child_group_ids (按"跟着走的编组"处理);
          * 这些编组 + 被拖动编组的全部后代卡片 -> _group_drag_moved_node_ids;
          * 单独被选中的卡片 (不在上面任何编组里) -> 同上 (集合去重, 不会走两倍)。

        被拖动编组的**祖先编组**要排掉: 祖先若也被选中, 它会连这个编组一起带走,
        再加进来这个编组就会走两倍距离。
        """
        moved_nodes = self._group_drag_moved_node_ids
        child_groups = self._group_drag_child_group_ids
        child_groups_set = set()
        for _gid in list(child_groups):
            try:
                child_groups_set.add(str(_gid))
            except Exception:
                continue
        groups_map = getattr(scene, "groups", {}) or {}
        try:
            main_id = str(getattr(group, "group_id", ""))
        except Exception:
            main_id = ""

        def _collect_group_ids(root):
            out, seen, stack = [], {str(getattr(root, "group_id", ""))}, [root]
            while stack:
                cur = stack.pop()
                for cid in (getattr(cur, "child_group_ids", set()) or set()):
                    try:
                        cid = str(cid)
                    except Exception:
                        continue
                    if cid in seen:
                        continue
                    seen.add(cid)
                    g = groups_map.get(cid)
                    if g is not None:
                        out.append(cid)
                        stack.append(g)
            return out

        def _collect_node_ids(root):
            ids = set()
            try:
                fn = getattr(root, "_all_descendant_node_ids", None)
                ids = fn() if callable(fn) else set(getattr(root, "child_node_ids", set()) or set())
            except Exception:
                ids = set(getattr(root, "child_node_ids", set()) or set())
            out = set()
            for nid in ids:
                try:
                    out.add(int(nid))
                except Exception:
                    continue
            return out

        def _is_ancestor_of_main(cand_id):
            """cand 是不是被拖动编组的(间接)祖先 —— 是的话不能并进来。"""
            seen, stack = set(), [str(cand_id)]
            while stack:
                cur = stack.pop()
                if cur in seen:
                    continue
                seen.add(cur)
                g = groups_map.get(cur)
                if g is None:
                    continue
                for cid in (getattr(g, "child_group_ids", set()) or set()):
                    try:
                        cid = str(cid)
                    except Exception:
                        continue
                    if cid == main_id:
                        return True
                    stack.append(cid)
            return False

        try:
            selected_groups = [g for g in list(groups_map.values()) if g.isSelected()]
        except Exception:
            selected_groups = []
        for g in selected_groups:
            if g is group:
                continue
            try:
                gid = str(getattr(g, "group_id", ""))
            except Exception:
                continue
            if not gid or gid in child_groups_set:
                continue
            if main_id and _is_ancestor_of_main(gid):
                continue
            child_groups_set.add(gid)
            child_groups.append(gid)
            for sub_id in _collect_group_ids(g):
                if sub_id in child_groups_set:
                    continue
                child_groups_set.add(sub_id)
                child_groups.append(sub_id)
            for nid in _collect_node_ids(g):
                moved_nodes.add(nid)

        try:
            selected_nodes = [n for n in list(getattr(scene, "nodes", {}).values()) if n.isSelected()]
        except Exception:
            selected_nodes = []
        for n in selected_nodes:
            try:
                moved_nodes.add(int(n.node_id))
            except Exception:
                continue

    def _update_group_drag(self, groupId, viewDx, viewDy):
        if self._group_drag_active_id is None or str(groupId) != str(self._group_drag_active_id):
            return
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None or self._group_drag_orig_pos is None:
            return
        try:
            dx = float(viewDx) - float(self._group_drag_orig_press_pos.x())
            dy = float(viewDy) - float(self._group_drag_orig_press_pos.y())
        except Exception:
            dx = dy = 0.0

        last = self._last_group_drag_delta
        eps = max(0.25, 2.0 / max(float(self._zoom), 1e-6))
        if last is not None and abs(dx - last.x()) < eps and abs(dy - last.y()) < eps:
            return

        if not bool(getattr(self._bridge, '_drag_active', False)) and (
            abs(dx) > 1.0 or abs(dy) > 1.0
        ):
            try:
                self._bridge._drag_active = True
                self._bridge.dragStateChanged.emit()
            except Exception:
                pass
        self._last_group_drag_delta = QPointF(dx, dy)

        self._edge_model.begin_drag_update()

        new_pos = QPointF(
            float(self._group_drag_orig_pos.x()) + dx,
            float(self._group_drag_orig_pos.y()) + dy,
        )
        try:
            group.setPos(new_pos)
        except Exception:
            pass

        try:
            origins = getattr(scene, '_group_drag_origins', {}) or {}
            delta = QPointF(dx, dy)

            for nid in list(self._group_drag_moved_node_ids):
                try:
                    n = scene.nodes.get(int(nid))
                    if n is None:
                        continue
                    base = origins.get(id(n))
                    if base is None:
                        base = QPointF(n.scenePos())
                    self._node_preview_positions[int(nid)] = QPointF(
                        float(base.x()) + float(delta.x()),
                        float(base.y()) + float(delta.y()),
                    )
                except Exception:
                    pass

            for gid in list(self._group_drag_child_group_ids):
                try:
                    if scene.groups.get(str(gid)) is None:
                        continue
                    self._group_preview_positions[str(gid)] = QPointF(
                        float(delta.x()), float(delta.y())
                    )
                except Exception:
                    pass
        except Exception:
            pass
        try:
            row = self._group_drag_group_row
            if row is not None and row >= 0:
                self._group_model._emit_data_changed(row, 'x')
                self._group_model._emit_data_changed(row, 'y')
                self._group_model._emit_data_changed(row, 'width')
                self._group_model._emit_data_changed(row, 'height')
        except Exception:
            pass

        for nid in self._group_drag_moved_node_ids:
            self._node_model.touch_position(nid)
        for cid in self._group_drag_child_group_ids:
            self._group_model.touch_group(cid)
        edge_rows = self._group_drag_affected_edge_rows
        for edge, row in zip(self._group_drag_affected_edges, edge_rows):
            try:
                if row is not None and row >= 0:
                    self._edge_model._emit_data_changed(
                        row, role_names=list(self._edge_model._GEOMETRY_ROLE_NAMES)
                    )
                else:
                    self._edge_model.touch_edge(edge)
            except Exception:
                pass

        try:
            self._bridge.edgePaintDataChanged.emit()
        except Exception:
            pass

    def _end_group_drag(self):
        scene = self._scene
        active_id = self._group_drag_active_id
        group = None
        if active_id is not None and scene is not None:
            try:
                group = scene.groups.get(str(active_id))
            except Exception:
                group = None

        try:
            if scene is not None and getattr(scene, '_group_drag_target', None) is not None:
                scene._group_drag_target = None
        except Exception:
            pass
        committed_nodes = []

        try:
            drag_origins = dict(getattr(scene, '_group_drag_origins', {}) or {})
        except Exception:
            drag_origins = {}
        if group is not None and not self._group_drag_committed:
            try:
                for nid in list(self._group_drag_moved_node_ids):
                    try:
                        n = scene.nodes.get(int(nid))
                        if n is None:
                            continue
                        preview = self._node_preview_positions.get(int(nid))
                        if preview is None:
                            continue
                        n.setPos(QPointF(float(preview.x()), float(preview.y())))
                        committed_nodes.append(n)
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for gid in list(self._group_drag_child_group_ids):
                    try:
                        g2 = scene.groups.get(str(gid))
                        if g2 is None:
                            continue
                        delta = self._group_preview_positions.get(str(gid))
                        if delta is None:
                            continue
                        origin = drag_origins.get(id(g2))
                        if origin is None:
                            origin = QPointF(g2.scenePos())
                        g2.setPos(QPointF(float(origin.x()) + float(delta.x()),
                                           float(origin.y()) + float(delta.y())))
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for nid in list(self._group_drag_moved_node_ids):
                    self._node_preview_positions.pop(int(nid), None)
            except Exception:
                pass
            try:
                for gid in list(self._group_drag_child_group_ids):
                    self._group_preview_positions.pop(str(gid), None)
            except Exception:
                pass
            self._group_drag_committed = True
            try:
                if hasattr(scene, 'notify_group_moved'):
                    scene.notify_group_moved(group)
            except Exception:
                pass
            try:
                if group is not None and hasattr(group, '_recompute_bounds'):
                    group._recompute_bounds()
            except Exception:
                pass

            for gid in list(self._group_drag_child_group_ids):
                try:
                    g2 = scene.groups.get(str(gid))
                    if g2 is not None and hasattr(g2, '_recompute_bounds'):
                        g2._recompute_bounds()
                except Exception:
                    pass
            # 一起被拖走的编组同样要通知它们的父编组重新贴合 (只通知被按住的那个
            # 不够: 多选拖动时其它编组也在动, 它们的外框/父框都得跟着重算)。
            try:
                for gid in list(self._group_drag_child_group_ids):
                    g2 = scene.groups.get(str(gid))
                    if g2 is not None and hasattr(scene, "notify_group_moved"):
                        scene.notify_group_moved(g2)
            except Exception:
                pass
            for nid in list(self._group_drag_moved_node_ids):
                try:
                    self._node_model.touch_position(int(nid))
                except Exception:
                    pass
            for gid in list(self._group_drag_child_group_ids):
                try:
                    self._group_model.touch_group(str(gid))
                except Exception:
                    pass
            for edge in list(getattr(scene, 'edges', []) or []):
                try:
                    sn = int(edge.start_port.node.node_id)
                    en = int(edge.end_port.node.node_id)
                    if sn in self._group_drag_moved_node_ids or en in self._group_drag_moved_node_ids:
                        self._edge_model.touch_edge(edge)
                except Exception:
                    pass
        if active_id is not None:
            try:
                row = self._group_model._index_for_id(str(active_id))
                if row >= 0:
                    self._group_model._emit_data_changed(row, 'x')
                    self._group_model._emit_data_changed(row, 'y')
                    self._group_model._emit_data_changed(row, 'width')
                    self._group_model._emit_data_changed(row, 'height')
            except Exception:
                pass
        self._group_drag_active_id = None
        try:
            self._group_drag_orig_pos = None
        except Exception:
            pass
        try:
            self._group_drag_press_view_pos = None
            self._group_drag_orig_press_pos = None
        except Exception:
            pass
        self._group_drag_affected_edges = []
        self._group_drag_affected_edge_rows = []
        self._group_drag_moved_node_ids = set()
        self._group_drag_child_node_ids = set()
        self._group_drag_child_group_ids = []
        self._last_group_drag_delta = None
        try:
            if scene is not None:
                scene._group_drag_origins = {}
        except Exception:
            pass
        try:
            self._bridge._drag_active = False
            self._bridge.dragStateChanged.emit()
        except Exception:
            pass
        self._request_full_refresh()

    def _resize_group(self, groupId, handleIndex, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None:
            return
        try:
            local_pt = group.mapFromScene(self.mapToScene(QPointF(float(viewX), float(viewY))))
        except Exception:
            return
        try:
            rect = QRectF(getattr(group, '_rect', QRectF(0, 0, 100, 100)))
            start_rect = QRectF(rect)
            new_rect = QRectF(start_rect)
            pad = 10
            header_h = 30
            min_w = max(80, getattr(group, 'MIN_WIDTH', 80))
            min_h = max(60, getattr(group, 'MIN_HEIGHT', 60))
            x = float(local_pt.x())
            y = float(local_pt.y())
            idx = int(handleIndex)
            if idx in (0, 6, 7):
                new_rect.setLeft(min(start_rect.right() - min_w, x))
            if idx in (2, 3, 4):
                new_rect.setRight(max(start_rect.left() + min_w, x))
            if idx in (0, 1, 2):
                new_rect.setTop(min(start_rect.bottom() - min_h, y))
            if idx in (4, 5, 6):
                new_rect.setBottom(max(start_rect.top() + min_h, y))
            try:
                group.prepareGeometryChange()
            except Exception:
                pass
            try:
                setattr(group, '_rect', QRectF(new_rect))
                setattr(group, '_manual_rect', QRectF(new_rect))
            except Exception:
                pass
            try:
                group.update()
            except Exception:
                pass
        except Exception:
            pass
        try:
            row = self._group_model._index_for_id(str(groupId))
            if row >= 0:
                self._group_model._emit_data_changed(row, 'x')
                self._group_model._emit_data_changed(row, 'y')
                self._group_model._emit_data_changed(row, 'width')
                self._group_model._emit_data_changed(row, 'height')
        except Exception:
            pass
