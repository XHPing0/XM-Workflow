"""Node drag previews, merge highlighting, commit and group bounds."""
from __future__ import annotations

import time
from PySide6.QtCore import QPointF


class NodeDrag:
    def _begin_node_drag(self, itemId, sceneX, sceneY):
        scene = self._scene
        if scene is None or bool(getattr(scene, 'engine_locked', False)):
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        self._node_drag_active_id = int(itemId)
        self._drag_press_scene_pos = QPointF(float(sceneX), float(sceneY))

        selected = []
        try:
            selected = [n for n in scene.nodes.values() if n.isSelected()]
        except Exception:
            selected = []
        if node not in selected:
            selected = [node]
        self._drag_node_origins = {int(n.node_id): QPointF(n.pos()) for n in selected}
        self._node_preview_positions = dict(self._drag_node_origins)
        try:
            scene.dragging_node = node
            scene.dragging_multi = len(selected) > 1
            scene.multi_drag_origins = {n: QPointF(n.pos()) for n in selected}
        except Exception:
            pass
        self._drag_nodes = [n for n in selected if n is not None]
        self._merge_target_node = None
        self._merge_highlight_last = 0.0
        self._last_node_drag_delta = None

        self._drag_groups = []
        self._drag_group_origins = {}
        self._drag_extra_member_origins = {}
        self._drag_extra_group_origins = {}
        self._drag_drop_target_group = None
        try:
            groups_map = getattr(scene, 'groups', {}) or {}
            self._drag_groups = [g for g in groups_map.values() if g.isSelected()]
        except Exception:
            self._drag_groups = []
        if self._drag_groups:
            try:
                self._drag_group_origins = {
                    str(g.group_id): QPointF(g.pos()) for g in self._drag_groups
                }
            except Exception:
                self._drag_group_origins = {}
            try:
                for g in self._drag_groups:
                    fn = getattr(g, '_all_descendant_node_ids', None)
                    member_ids = fn() if callable(fn) else set(getattr(g, 'child_node_ids', set()) or set())
                    for nid in member_ids:
                        try:
                            nid = int(nid)
                        except Exception:
                            continue
                        if nid in self._drag_node_origins or nid in self._drag_extra_member_origins:
                            continue
                        n = scene.nodes.get(nid)
                        if n is not None:
                            self._drag_extra_member_origins[nid] = QPointF(n.pos())

                    stack = [g]
                    seen_groups = set(self._drag_group_origins)
                    while stack:
                        cur = stack.pop()
                        for cid in (getattr(cur, 'child_group_ids', set()) or set()):
                            try:
                                cid = str(cid)
                            except Exception:
                                continue
                            if cid in seen_groups:
                                continue
                            seen_groups.add(cid)
                            cg = scene.groups.get(cid)
                            if cg is not None:
                                self._drag_extra_group_origins[cid] = QPointF(cg.pos())
                                stack.append(cg)
            except Exception:
                pass

        try:
            for n in self._drag_nodes:
                row = self._node_model._index_for_id(int(n.node_id))
                if row >= 0:
                    self._node_model._emit_data_changed(row, 'dragging')
        except Exception:
            pass
        try:
            scene._drag_drop_target_node = None
        except Exception:
            pass

        self._node_drag_affected_edges = []
        self._node_drag_affected_edge_rows = []
        moved_ids = set(self._drag_node_origins) | set(self._drag_extra_member_origins)
        try:
            for edge in list(getattr(scene, 'edges', []) or []):
                try:
                    start_id = int(edge.start_port.node.node_id)
                    end_id = int(edge.end_port.node.node_id)
                except Exception:
                    continue
                if start_id in moved_ids or end_id in moved_ids:
                    self._node_drag_affected_edges.append(edge)
                    self._node_drag_affected_edge_rows.append(
                        self._edge_model._index_for_id(id(edge))
                    )
        except Exception:
            pass

    def _update_node_drag(self, itemId, sceneX, sceneY):
        if self._node_drag_active_id is None or int(itemId) != int(self._node_drag_active_id):
            return
        if self._drag_press_scene_pos is None:
            return
        delta = QPointF(float(sceneX), float(sceneY)) - self._drag_press_scene_pos
        last_delta = self._last_node_drag_delta

        eps = max(0.25, 2.0 / max(float(self._zoom), 1e-6))
        if last_delta is None and abs(delta.x()) < eps and abs(delta.y()) < eps:
            return
        if last_delta is not None and abs(delta.x() - last_delta.x()) < eps and abs(delta.y() - last_delta.y()) < eps:
            return
        self._last_node_drag_delta = QPointF(delta)

        if not bool(getattr(self._bridge, '_drag_active', False)) and (
            abs(delta.x()) > 1.0 or abs(delta.y()) > 1.0
        ):
            try:
                self._bridge._drag_active = True
                self._bridge.dragStateChanged.emit()
            except Exception:
                pass

        self._edge_model.begin_drag_update()
        for node_id, origin in self._drag_node_origins.items():
            self._node_preview_positions[node_id] = origin + delta
            self._node_model.touch_position(node_id)

        for node_id, origin in self._drag_extra_member_origins.items():
            self._node_preview_positions[node_id] = origin + delta
            self._node_model.touch_position(node_id)
        for gid in self._drag_group_origins:
            self._group_preview_positions[gid] = delta
            try:
                row = self._group_model._index_for_id(str(gid))
                if row >= 0:
                    self._group_model._emit_data_changed(row, 'x')
                    self._group_model._emit_data_changed(row, 'y')
            except Exception:
                pass
        for gid in self._drag_extra_group_origins:
            self._group_preview_positions[gid] = delta
            self._group_model.touch_group(str(gid))
        edge_rows = self._node_drag_affected_edge_rows
        for edge, row in zip(self._node_drag_affected_edges, edge_rows):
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
        self._update_merge_highlight()

    def _update_merge_highlight(self):

        scene = self._scene
        if scene is None:
            return
        now = time.monotonic()
        if now - self._merge_highlight_last < self._MERGE_HIGHLIGHT_INTERVAL:
            return
        self._merge_highlight_last = now
        try:
            if hasattr(scene, 'update_drag_drop_highlight'):
                scene.update_drag_drop_highlight(self._drag_nodes, self._node_preview_positions, include_group=True)
        except Exception:
            pass
        self._sync_merge_target_emission()
        self._sync_group_drop_emission()

    def _sync_group_drop_emission(self):

        scene = self._scene
        try:
            target = getattr(scene, '_drag_drop_target_group', None) if scene is not None else None
        except Exception:
            target = None
        if target is self._drag_drop_target_group:
            return
        prev = self._drag_drop_target_group
        self._drag_drop_target_group = target
        for g in (prev, target):
            if g is None:
                continue
            try:
                row = self._group_model._index_for_id(str(g.group_id))
            except Exception:
                continue
            if row >= 0:
                try:
                    self._group_model._emit_data_changed(row, 'dropTarget')
                except Exception:
                    pass

    def _sync_merge_target_emission(self):

        scene = self._scene
        try:
            target = getattr(scene, '_drag_drop_target_node', None) if scene is not None else None
        except Exception:
            target = None
        if target is self._merge_target_node:
            return
        prev = self._merge_target_node
        self._merge_target_node = target
        for n in (prev, target):
            if n is None:
                continue
            try:
                row = self._node_model._index_for_id(int(n.node_id))
            except Exception:
                continue
            if row >= 0:
                try:
                    self._node_model._emit_data_changed(row, 'mergeTarget')
                except Exception:
                    pass

    def _end_node_drag(self, itemId):
        scene = self._scene
        dragged = []
        for node_id, pos in list(self._node_preview_positions.items()):
            try:
                node = scene.nodes.get(int(node_id)) if scene is not None else None
                if node is not None:
                    node.setPos(QPointF(pos))
                    dragged.append(node)
            except Exception:
                pass

        try:
            if scene is not None:
                for gid, off in list(self._group_preview_positions.items()):
                    origin = self._drag_group_origins.get(str(gid))
                    if origin is None:
                        origin = self._drag_extra_group_origins.get(str(gid))
                    if origin is None:
                        continue
                    g2 = scene.groups.get(str(gid))
                    if g2 is not None:
                        g2.setPos(origin + off)
                    self._group_preview_positions.pop(str(gid), None)
                for gid in set(self._drag_group_origins) | set(self._drag_extra_group_origins):
                    g2 = scene.groups.get(str(gid))
                    if g2 is None:
                        continue
                    try:
                        if hasattr(scene, 'notify_group_moved'):
                            scene.notify_group_moved(g2)
                    except Exception:
                        pass
                    try:
                        g2._recompute_bounds()
                    except Exception:
                        pass
                    try:
                        row = self._group_model._index_for_id(str(gid))
                        if row >= 0:
                            self._group_model._emit_data_changed(row, role_names=['x', 'y'])
                            self._group_model._emit_data_changed(row, 'width')
                            self._group_model._emit_data_changed(row, 'height')
                    except Exception:
                        pass
        except Exception:
            pass
        self._drag_groups = []
        self._drag_group_origins = {}
        self._drag_extra_member_origins = {}
        self._drag_extra_group_origins = {}

        user_dragged = [n for n in self._drag_nodes if n is not None]
        try:
            if scene is not None and len(user_dragged) == 1:
                node = user_dragged[0]
                name = str(getattr(getattr(node, 'spec', None), 'name', "") or "")
                recognition = {'颜色', '图片', 'OCR'}
                actions = {'系统', '键盘', '鼠标', '延迟'}
                try:
                    target = scene.find_merge_target_node([node])
                except Exception:
                    target = None
                if target is not None and name in recognition:
                    if str(getattr(target.spec, 'name', "")) == '组合':
                        scene.merge_recognition_into_composite(target, node)
                    else:
                        scene.merge_recognition_nodes(node, target)
                elif target is not None and name in actions:
                    if str(getattr(target.spec, 'name', "")) == '顺序':
                        scene.merge_action_into_composite(target, node)
                    else:
                        scene.merge_action_nodes(node, target)
        except Exception:
            pass
        try:
            if scene is not None and user_dragged and hasattr(scene, 'finalize_drag_drop'):
                scene.finalize_drag_drop(user_dragged)
        except Exception:
            pass

        try:
            if scene is not None:
                scene._drag_drop_target_node = None
        except Exception:
            pass
        self._sync_merge_target_emission()
        self._sync_group_drop_emission()

        try:
            if scene is not None and user_dragged:
                for n in user_dragged:
                    try:
                        groups = scene.find_groups_of_node(int(n.node_id))
                    except Exception:
                        groups = []
                    for g in groups:
                        try:
                            g._recompute_bounds()
                        except Exception:
                            pass
                try:
                    row = self._group_model._index_for_id(str(g.group_id))
                    if row >= 0:
                        self._group_model._emit_data_changed(row, role_names=['x', 'y'])
                        self._group_model._emit_data_changed(row, 'width')
                        self._group_model._emit_data_changed(row, 'height')
                except Exception:
                    pass
        except Exception:
            pass

        try:
            if scene is not None and dragged:
                moved_ids = {int(n.node_id) for n in dragged if getattr(n, 'node_id', None) is not None}
                self._recompute_groups_for_node_ids(scene, moved_ids)
        except Exception:
            pass

        try:
            for n in self._drag_nodes:
                row = self._node_model._index_for_id(int(n.node_id))
                if row >= 0:
                    self._node_model._emit_data_changed(row, 'dragging')
        except Exception:
            pass
        self._drag_nodes = []
        self._node_drag_active_id = None
        self._last_node_drag_delta = None
        self._node_preview_positions = {}
        self._drag_node_origins = {}

        self._node_drag_affected_edges = []
        self._node_drag_affected_edge_rows = []
        self._drag_press_scene_pos = None
        try:
            if scene is not None:
                scene.dragging_node = None
                scene.dragging_multi = False
                scene.multi_drag_origins = {}
        except Exception:
            pass
        try:
            self._bridge._drag_active = False
            self._bridge.dragStateChanged.emit()
        except Exception:
            pass
        try:
            # 拖完可能刚把卡片拖进/拖出某个编组: 重算一次"跟着选中编组抬起来"的
            # 集合, 并通知画布 —— 否则那张卡片的层序要等到下次改选中才更新。
            self._node_model.touch_selections()
        except Exception:
            pass
        self._request_full_refresh()

    def _recompute_groups_for_node_ids(self, scene, node_ids):

        recomputed = set()
        for nid in node_ids:
            try:
                groups = scene.find_groups_of_node(int(nid))
            except Exception:
                groups = []
            for g in groups:
                if g is None or id(g) in recomputed:
                    continue
                recomputed.add(id(g))
                try:
                    g._recompute_bounds()
                except Exception:
                    pass
                try:
                    if hasattr(scene, 'notify_group_moved'):
                        scene.notify_group_moved(g)
                except Exception:
                    pass
