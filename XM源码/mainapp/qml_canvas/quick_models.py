"""Qt list models for the live graph. Each keeps a stable ID-to-row index."""
from __future__ import annotations

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPointF, QRectF, Qt
from PySide6.QtGui import QColor
from .quick_geometry import (
    _scene_relation_maps, edge_curve, edge_endpoints, group_color, group_fill, info_rows,
    member_rows, node_signature, node_size, node_visible, port_direction, port_rows,
    scene_position,
)
from .quick_style import (
    color_hex, current_theme_name, icon_palette, icon_source, node_icon_key, selection_border,
    wire_color,
)


class _SceneListModel(QAbstractListModel):
    def __init__(self, scene, view, parent=None):
        super().__init__(parent)
        self._scene = scene
        self._view = view
        self._items = []
        self._ids = []
        self._role_names = {}
        self._roles_by_name = {}
        self._roles_by_index = {}
        self._id_to_row = {}
        self._last_refresh_token = -1
        self._relation_nodes = {}
        self._relation_edges = set()
        self._diag = None

        self._drag_frame = 0
        self._build_role_table()

    def begin_drag_update(self):
        self._drag_frame += 1
        if self._drag_frame > 0x7FFFFFFF:
            self._drag_frame = 1

    def _update_relations(self):

        try:
            token = self._last_refresh_token
            view = self._view
            shared = getattr(view, '_rel_scan_cache', None) if view is not None else None
            if shared is not None and shared[0] == token:
                rel_nodes, rel_edges = shared[1], shared[2]
            else:
                rel_nodes, rel_edges = _scene_relation_maps(self._scene)
                if view is not None:
                    try:
                        view._rel_scan_cache = (token, rel_nodes, rel_edges)
                    except Exception:
                        pass
        except Exception:
            rel_nodes, rel_edges = {}, set()
        try:
            self._relation_nodes = rel_nodes
            self._relation_edges = rel_edges
        except Exception:
            pass

    def _emit_related_changed(self):
        for row in range(len(self._ids)):
            self._emit_data_changed(row, 'related')

    def roleNames(self):
        return dict(self._role_names)

    def _build_role_table(self):
        names = getattr(self, '_ROLE_NAMES', ())
        self._roles_by_name = {}
        self._roles_by_index = {}
        base = int(Qt.UserRole) + 1
        for i, n in enumerate(names):
            r = base + i
            self._roles_by_name[n] = r
            self._role_names[r] = n.encode('utf-8')
            self._roles_by_index[r] = n
            setattr(self, '_ROLE_' + n, r)

    def _index_for_id(self, item_id):
        return self._id_to_row.get(item_id, -1)

    def _rebuild_id_to_row(self):
        self._id_to_row = {iid: i for i, iid in enumerate(self._ids)}

    def _emit_data_changed(self, row, role_name=None, role_names=None):
        _diag = self._diag
        if _diag is not None:
            _diag._n_data += 1
        if row < 0 or row >= len(self._ids):
            return
        idx = self.index(row, 0)
        if role_names is not None:
            roles = []
            for n in role_names:
                r = self._roles_by_name.get(n)
                if r is not None:
                    roles.append(r)
            if roles:
                self.dataChanged.emit(idx, idx, roles)
            else:
                self.dataChanged.emit(idx, idx)
            return
        if role_name is None:
            self.dataChanged.emit(idx, idx)
        else:
            r = self._roles_by_name.get(role_name)
            if r is None:
                self.dataChanged.emit(idx, idx)
            else:
                self.dataChanged.emit(idx, idx, [r])

    def _emit_rows_inserted(self, first, last):
        if last < first:
            return
        try:
            self.rowsInserted.emit(self.index(first, 0), first, last)
        except Exception:
            pass

    def _emit_rows_removed(self, first, last):
        if last < first:
            return
        try:
            self.rowsRemoved.emit(self.index(first, 0), first, last)
        except Exception:
            pass

    def _reset_all(self):
        self.beginResetModel()
        self._items = []
        self._ids = []
        self._id_to_row = {}
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self._ids)

    def _role_value(self, item, role_name):
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = int(index.row())
        if row < 0 or row >= len(self._items):
            return None
        item = self._items[row]
        if role == Qt.DisplayRole:
            return self._role_value(item, None)
        name = self._roles_by_index.get(role)
        if name is None:
            return None
        return self._role_value(item, name)


class NodeListModel(_SceneListModel):
    _ROLE_NAMES = (
        'itemId', 'x', 'y', 'width', 'height', 'title', 'cardId',
        'specName', 'iconSource', 'iconColor', 'selected', 'lowDetail', 'running',
        'inputs', 'outputs', 'rows', 'members', 'annotation', 'visible',
        'related', 'snapPort', 'mergeTarget', 'dragging',
        # 「抬到最上层」: 选中的卡片, 以及**被选中编组里的全部卡片** (见 card 的 z)。
        "raised",
        "fusionFace",
    )

    def __init__(self, scene, view, parent=None):
        super().__init__(scene, view, parent)
        self._icon_cache = {}
        self._snap_ports = {}
        # 被选中编组(含嵌套)里的卡片 id: 它们要跟着编组一起抬到最上层。
        self._raised_nodes = set()

    def _collect_items(self):
        out = []
        scene = self._scene
        if scene is None:
            return out
        for nid, node in list(getattr(scene, 'nodes', {}).items()):
            try:
                out.append((int(nid), node))
            except Exception:
                continue
        out.sort(key=lambda x: x[0])
        return out

    def refresh_from_scene(self, token: int):
        if token == self._last_refresh_token:
            return
        self._last_refresh_token = token
        self._update_relations()
        current = self._collect_items()
        current_ids = [t[0] for t in current]
        prev_ids = list(self._ids)
        sig_cache = getattr(self, '_data_sigs', None)
        if sig_cache is None:
            self._data_sigs = {}
            sig_cache = self._data_sigs
        if current_ids == prev_ids:
            self._items = [t[1] for t in current]

            for i, (nid, node) in enumerate(current):
                sig = node_signature(node)
                if sig_cache.get(nid) != sig:
                    sig_cache[nid] = sig
                    self._emit_data_changed(i)
            return
        sig_cache.clear()
        new_set = set(current_ids)
        removed = []
        i = 0
        while i < len(self._ids):
            if self._ids[i] not in new_set:
                removed.append(i)
                i += 1
            else:
                i += 1
        for ridx in reversed(removed):
            self.beginRemoveRows(QModelIndex(), ridx, ridx)
            del self._ids[ridx]
            del self._items[ridx]
            self.endRemoveRows()
        for idx_after_removal, (nid, node) in enumerate(current):
            try:
                cur = self._ids.index(nid)
            except ValueError:
                sig_cache[nid] = node_signature(node)
                self.beginInsertRows(QModelIndex(), idx_after_removal, idx_after_removal)
                self._ids.insert(idx_after_removal, nid)
                self._items.insert(idx_after_removal, node)
                self.endInsertRows()
            else:
                self._items[cur] = node
                self._emit_data_changed(cur)
        self._rebuild_id_to_row()

    def _collect_raised_node_ids(self):
        """被选中编组(连同嵌套子编组)里的**全部卡片** id。

        选中一张卡片时它会被抬到最上层 (NodeCard.qml 的 z); 选中一个编组时,
        编组外框和它里面的卡片要一起抬上去 —— 否则框在最上层、卡片还在下面,
        被别的卡片压住的样子很怪。
        """
        out = set()
        scene = self._scene
        if scene is None:
            return out
        for group in list(getattr(scene, "groups", {}).values()):
            try:
                if not group.isSelected():
                    continue
            except Exception:
                continue
            try:
                fn = getattr(group, "_all_descendant_node_ids", None)
                ids = fn() if callable(fn) else set(getattr(group, "child_node_ids", set()) or set())
            except Exception:
                ids = set(getattr(group, "child_node_ids", set()) or set())
            for nid in ids:
                try:
                    out.add(int(nid))
                except Exception:
                    continue
        return out

    def _update_relations(self):
        super()._update_relations()
        try:
            self._raised_nodes = self._collect_raised_node_ids()
        except Exception:
            self._raised_nodes = set()

    def _role_value(self, node, role_name):
        if role_name == "fusionFace":
            return getattr(node, "_fusion_visual", {})
        if role_name in (None, 'itemId'):
            try:
                return int(getattr(node, 'node_id', 0) or 0)
            except Exception:
                return 0
        if role_name == 'x':
            try:
                node_id = int(getattr(node, 'node_id', 0) or 0)
                preview = getattr(self._view, '_node_preview_positions', {}).get(node_id)
                return float(preview.x()) if preview is not None else float(scene_position(node).x())
            except Exception:
                return 0.0
        if role_name == 'y':
            try:
                node_id = int(getattr(node, 'node_id', 0) or 0)
                preview = getattr(self._view, '_node_preview_positions', {}).get(node_id)
                return float(preview.y()) if preview is not None else float(scene_position(node).y())
            except Exception:
                return 0.0
        if role_name == 'width':
            try:
                return node_size(node)[0]
            except Exception:
                return 0.0
        if role_name == 'height':
            try:
                return node_size(node)[1]
            except Exception:
                return 0.0
        if role_name == 'title':
            try:
                et = node.effective_title()
                if et:
                    return str(et)
            except Exception:
                pass
            dn = str(getattr(node, '_display_name', "") or "")
            if not dn:
                dn = str(getattr(getattr(node, 'spec', None), 'name', "") or "")
            return dn
        if role_name == 'cardId':
            try:
                return str(getattr(node, 'card_id', "") or "")
            except Exception:
                return ""
        if role_name == 'specName':
            try:
                return str(getattr(getattr(node, 'spec', None), 'name', "") or "")
            except Exception:
                return ""
        if role_name == 'iconSource':
            if getattr(node, "_fusion_rect", None):
                from .fusion_graph import glyph
                return glyph(node.spec.name)
            key = node_icon_key(node)
            if not key:
                return ""
            cached = self._icon_cache.get(key)
            if cached is None:
                cached = icon_source(key)
                self._icon_cache[key] = cached
            return cached
        if role_name == 'iconColor':

            key = node_icon_key(node)
            if not key:
                return ""
            try:
                return icon_palette(key, current_theme_name())[1]
            except Exception:
                return ""
        if role_name == 'selected':
            try:
                return bool(node.isSelected())
            except Exception:
                return False
        if role_name == 'lowDetail':
            try:
                return bool(getattr(self._scene, 'low_detail', False))
            except Exception:
                return False
        if role_name == 'running':
            try:
                plan_ids = {str(v) for v in (getattr(self._scene, '_running_plan_node_ids', None) or set())}
                card_ids = {str(v) for v in (getattr(self._scene, '_running_plan_card_ids', None) or set())}
                return str(getattr(node, 'node_id', 0) or 0) in plan_ids or str(getattr(node, 'card_id', "") or "") in card_ids
            except Exception:
                return False
        if role_name == 'inputs':
            return port_rows(node, 'input')
        if role_name == 'outputs':
            return port_rows(node, 'output')
        if role_name == 'rows':
            return info_rows(node)
        if role_name == 'members':
            return member_rows(node)
        if role_name == 'annotation':
            return str(getattr(node, '_annotation', "") or "")
        if role_name == 'visible':
            try:
                return node_visible(node)
            except Exception:
                return True
        if role_name == 'related':
            try:
                return bool(self._relation_nodes.get(int(getattr(node, 'node_id', 0) or 0), False))
            except Exception:
                return False
        if role_name == 'snapPort':
            try:
                return self._snap_ports.get(int(getattr(node, 'node_id', 0) or 0), -1)
            except Exception:
                return -1
        if role_name == 'mergeTarget':
            try:
                return bool(getattr(self._scene, '_drag_drop_target_node', None) is node)
            except Exception:
                return False
        if role_name == 'dragging':
            try:
                active = getattr(self._view, '_node_drag_active_id', None)
                return active is not None and int(active) == int(getattr(node, 'node_id', 0))
            except Exception:
                return False
        if role_name == "raised":
            # 选中的卡片自己抬起来; 被选中编组里的卡片也跟着抬 (与编组外框一起)。
            try:
                if node.isSelected():
                    return True
            except Exception:
                pass
            try:
                return int(getattr(node, "node_id", 0) or 0) in getattr(self, "_raised_nodes", set())
            except Exception:
                return False
        return None

    def touch_position(self, item_id):
        row = self._index_for_id(int(item_id))
        if row >= 0:
            self._emit_data_changed(row, role_names=['x', 'y'])

    def touch_selections(self):
        self._update_relations()
        for r in range(len(self._ids)):
            # 一次把三样都通知到 (选中态 / 关联高亮 / 抬到最上层)。
            self._emit_data_changed(r, role_names=['selected', 'related', "raised"])

    def set_snap_ports(self, port_map):

        try:
            changed = set(self._snap_ports) | set(port_map or {})
            self._snap_ports = {int(k): int(v) for k, v in (port_map or {}).items()}
            for node_id in changed:
                row = self._index_for_id(int(node_id))
                if row >= 0:
                    self._emit_data_changed(row, 'snapPort')
        except Exception:
            pass


class EdgeListModel(_SceneListModel):
    _ROLE_NAMES = (
        'itemId', 'startX', 'startY', 'endX', 'endY',
        'c1x', 'c1y', 'c2x', 'c2y',
        'color', 'selected', 'active', 'visible', 'straight',
    )

    def _collect_items(self):
        out = []
        scene = self._scene
        if scene is None:
            return out
        for edge in list(getattr(scene, 'edges', []) or []):
            try:
                eid = id(edge)
                out.append((eid, edge))
            except Exception:
                continue
        return out

    def refresh_from_scene(self, token: int):
        if token == self._last_refresh_token:
            return
        self._last_refresh_token = token
        self._update_relations()
        current = self._collect_items()
        current_ids = [t[0] for t in current]
        prev_ids = list(self._ids)
        if current_ids == prev_ids:
            self._items = [t[1] for t in current]
            return
        new_set = set(current_ids)
        i = 0
        while i < len(self._ids):
            if self._ids[i] not in new_set:
                self.beginRemoveRows(QModelIndex(), i, i)
                del self._ids[i]
                del self._items[i]
                self.endRemoveRows()
            else:
                i += 1
        for idx_new, (eid, edge) in enumerate(current):
            try:
                cur = self._ids.index(eid)
            except ValueError:
                self.beginInsertRows(QModelIndex(), idx_new, idx_new)
                self._ids.insert(idx_new, eid)
                self._items.insert(idx_new, edge)
                self.endInsertRows()
            else:
                self._items[cur] = edge
                self._emit_data_changed(cur)
        self._rebuild_id_to_row()

    def _edge_straight_mode(self):
        try:
            return bool(getattr(self._scene, 'edge_straight', False))
        except Exception:
            return False

    def _grid_step(self):
        try:
            v = getattr(self._scene, 'grid_step', 20)
            return float(v if v else 20)
        except Exception:
            return 20.0

    def _compute_edge_geometry(self, edge, frame=None):

        if frame is None:
            frame = self._drag_frame
        try:
            p1, p2 = edge_endpoints(edge)
        except Exception:
            p1 = QPointF(0.0, 0.0)
            p2 = QPointF(0.0, 0.0)
        try:
            previews = getattr(self._view, '_node_preview_positions', {}) or {}
            start_node = getattr(getattr(edge, 'start_port', None), 'node', None)
            end_node = getattr(getattr(edge, 'end_port', None), 'node', None)
            start_id = int(getattr(start_node, 'node_id', 0) or 0)
            end_id = int(getattr(end_node, 'node_id', 0) or 0)

            start_overridden = bool(getattr(edge, '_port_pos_override', {}).get(getattr(edge, 'start_port', None)))
            end_overridden = bool(getattr(edge, '_port_pos_override', {}).get(getattr(edge, 'end_port', None)))

            child_node_ids = getattr(self._view, '_group_drag_child_node_ids', None) or set()
            top_collapsed = bool(getattr(getattr(self._scene, '_group_drag_target', None), '_collapsed', False))
            start_needs_delta = (not start_overridden) or (
                start_overridden and start_id in child_node_ids and not top_collapsed
            )
            end_needs_delta = (not end_overridden) or (
                end_overridden and end_id in child_node_ids and not top_collapsed
            )
            if start_id in previews and start_needs_delta:
                base = scene_position(start_node)
                delta = previews[start_id] - base
                p1 = p1 + delta
            if end_id in previews and end_needs_delta:
                base = scene_position(end_node)
                delta = previews[end_id] - base
                p2 = p2 + delta
        except Exception:
            pass
        panels=self._view.port_panels
        if panels and panels.active:
            p1=panels.anchor(edge.start_port,p1)
            p2=panels.anchor(edge.end_port,p2)
        start_sign = port_direction(getattr(edge, 'start_port', None), 1.0)
        ep = getattr(edge, 'end_port', None)
        end_sign = -start_sign
        if ep is not None:
            end_sign = port_direction(ep, -start_sign)
            if start_sign == end_sign:
                end_sign = -start_sign
        extras = edge_curve(
            p1, p2, start_sign, end_sign,
            grid_step=self._grid_step(),
            straight=self._edge_straight_mode(),
        )
        name = ""
        try:
            sp = getattr(edge, 'start_port', None)
            name = getattr(sp, 'name', "") if sp is not None else ""
            color = wire_color(str(name or ""), selection_border())
        except Exception:
            color = selection_border()

        try:
            if hasattr(edge, 'isVisible') and callable(edge.isVisible):
                visible = bool(edge.isVisible())
            else:
                visible = True
        except Exception:
            visible = True

        try:
            straight = bool(extras.get('straight', False))
        except Exception:
            straight = False
        if self._view._fusion:
            from .fusion_graph import bundled, connection_style
            color = connection_style(p1, p2, name, extras)
            if visible and bundled(edge) and not edge.isSelected():
                tools = getattr(self._view, "_af_connections", None)
                visible = bool(tools and (tools.directionActive or tools.highlights(edge)))
        return {
            'startX': float(p1.x()),
            'startY': float(p1.y()),
            'endX': float(p2.x()),
            'endY': float(p2.y()),
            'c1x': float(extras["c1x"]),
            'c1y': float(extras["c1y"]),
            'c2x': float(extras["c2x"]),
            'c2y': float(extras["c2y"]),
            'straight': straight,
            'visible': visible,
            'color': str(color),
        }

    def _role_value(self, edge, role_name):
        if role_name in (None, 'itemId'):
            try:
                return int(id(edge))
            except Exception:
                return 0
        if role_name in ('startX', 'startY', 'endX', 'endY', 'c1x', 'c1y', 'c2x', 'c2y'):
            frame = self._drag_frame
            cache = getattr(edge, '_geom_cache', None)
            if cache is not None and cache[0] == frame:
                p1, p2, c1x, c1y, c2x, c2y = cache[1], cache[2], cache[3], cache[4], cache[5], cache[6]
            else:
                geom = self._compute_edge_geometry(edge, frame)
                if geom is None:
                    return 0.0
                p1 = QPointF(geom['startX'], geom['startY'])
                p2 = QPointF(geom['endX'], geom['endY'])
                c1x = geom['c1x']
                c1y = geom['c1y']
                c2x = geom['c2x']
                c2y = geom['c2y']
                try:
                    edge._geom_cache = (frame, p1, p2, c1x, c1y, c2x, c2y)
                except Exception:
                    pass
            if role_name == 'startX':
                return float(p1.x())
            if role_name == 'startY':
                return float(p1.y())
            if role_name == 'endX':
                return float(p2.x())
            if role_name == 'endY':
                return float(p2.y())
            if role_name == 'c1x':
                return c1x
            if role_name == 'c1y':
                return c1y
            if role_name == 'c2x':
                return c2x
            if role_name == 'c2y':
                return c2y
        if role_name == 'color':
            try:
                sp = getattr(edge, 'start_port', None)
                name = ""
                if sp is not None:
                    name = getattr(sp, 'name', "") or ""
                return wire_color(str(name), selection_border())
            except Exception:
                return selection_border()
        if role_name == 'selected':
            try:
                return bool(edge.isSelected())
            except Exception:
                return False
        if role_name == 'active':
            try:
                active = set(getattr(self._scene, '_last_flow_edges', None) or set())
                return bool(getattr(self._scene, '_engine_animation_active', False)) and edge in active
            except Exception:
                return False
        if role_name == 'visible':
            try:
                if hasattr(edge, 'isVisible') and callable(edge.isVisible):
                    return bool(edge.isVisible())
            except Exception:
                pass
            return True
        if role_name == 'straight':
            try:
                return self._edge_straight_mode()
            except Exception:
                return False
        return None

    _GEOMETRY_ROLE_NAMES = ('startX', 'startY', 'endX', 'endY', 'c1x', 'c1y', 'c2x', 'c2y')

    def _emit_data_changed(self, row, role_name=None, role_names=None):

        if 0 <= row < len(self._items):
            should_invalidate_geom = (
                role_name is None
                or (role_names is not None and any(
                    n in self._GEOMETRY_ROLE_NAMES for n in role_names
                ))
            )
            if should_invalidate_geom:
                try:
                    edge = self._items[row]
                    if edge is not None:
                        if hasattr(edge, '_geom_cache'):
                            del edge._geom_cache
                        if hasattr(edge, '_af_geom'):
                            del edge._af_geom
                except Exception:
                    pass
        super()._emit_data_changed(row, role_name, role_names)

    def touch_edge(self, edge_or_id):
        row = -1
        try:
            eid = int(edge_or_id)
            row = self._id_to_row.get(eid, -1)
            if row < 0:

                pass
        except Exception:
            e = edge_or_id
            if e is not None:
                row = self._id_to_row.get(id(e), -1)
                if row < 0:
                    for i, it in enumerate(self._items):
                        if it is e:
                            row = i
                            break
        if row >= 0:
            self._emit_data_changed(row, role_names=list(self._GEOMETRY_ROLE_NAMES))

    def touch_selections(self):
        self._update_relations()
        for r in range(len(self._ids)):
            self._emit_data_changed(r, 'selected')


class GroupListModel(_SceneListModel):
    _ROLE_NAMES = (
        'itemId', 'x', 'y', 'width', 'height', 'name',
        'color', 'textColor', 'selected', 'collapsed', 'portAnchors',
        'dropTarget', 'lowDetail',
    )

    def _collect_items(self):
        out = []
        scene = self._scene
        if scene is None:
            return out
        groups = getattr(scene, 'groups', None) or {}
        for gid, g in list(groups.items()):
            try:
                out.append((str(gid), g))
            except Exception:
                continue
        return out

    def refresh_from_scene(self, token: int):
        if token == self._last_refresh_token:
            return
        self._last_refresh_token = token
        current = self._collect_items()
        current_ids = [t[0] for t in current]
        prev_ids = list(self._ids)
        if current_ids == prev_ids:
            self._items = [t[1] for t in current]
            return
        new_set = set(current_ids)
        i = 0
        while i < len(self._ids):
            if self._ids[i] not in new_set:
                self.beginRemoveRows(QModelIndex(), i, i)
                del self._ids[i]
                del self._items[i]
                self.endRemoveRows()
            else:
                i += 1
        for idx_new, (gid, g) in enumerate(current):
            try:
                cur = self._ids.index(gid)
            except ValueError:
                self.beginInsertRows(QModelIndex(), idx_new, idx_new)
                self._ids.insert(idx_new, gid)
                self._items.insert(idx_new, g)
                self.endInsertRows()
            else:
                self._items[cur] = g
                self._emit_data_changed(cur)
        self._rebuild_id_to_row()

    def _role_value(self, group, role_name):
        if role_name in (None, 'itemId'):
            try:
                return str(getattr(group, 'group_id', ""))
            except Exception:
                return ""
        actual_rect = QRectF(0.0, 0.0, 0.0, 0.0)
        try:
            if hasattr(group, 'mapRectToScene'):
                r = getattr(group, '_rect', None)
                if r is not None:
                    actual_rect = group.mapRectToScene(QRectF(r))
        except Exception:
            pass
        rect = actual_rect

        try:
            gid = str(getattr(group, 'group_id', ""))
            preview = getattr(self._view, '_group_preview_positions', {}).get(gid)
            if preview is not None:
                rect = QRectF(
                    float(actual_rect.x()) + float(preview.x()),
                    float(actual_rect.y()) + float(preview.y()),
                    float(actual_rect.width()),
                    float(actual_rect.height()),
                )
        except Exception:
            pass
        if role_name == 'x':
            return float(rect.x())
        if role_name == 'y':
            return float(rect.y())
        if role_name == 'width':
            return float(rect.width())
        if role_name == 'height':
            return float(rect.height())
        if role_name == 'name':
            return str(getattr(group, 'name', "") or "")
        if role_name == 'color':
            return group_color(group)
        if role_name == 'textColor':
            return group_fill(group)
        if role_name == 'selected':
            try:
                return bool(group.isSelected())
            except Exception:
                return False
        if role_name == 'dropTarget':
            try:
                return bool(getattr(self._view, '_drag_drop_target_group', None) is group)
            except Exception:
                return False
        if role_name == 'collapsed':
            try:
                fn = getattr(group, 'is_collapsed', None)
                if fn is not None and callable(fn):
                    return bool(fn())
            except Exception:
                pass
            return bool(getattr(group, '_collapsed', False))
        if role_name == 'lowDetail':
            try:
                return bool(getattr(self._scene, 'low_detail', False))
            except Exception:
                return False
        if role_name == 'portAnchors':

            try:
                collapsed = bool(getattr(group, '_collapsed', False))
                anchors = getattr(group, '_collapsed_port_anchors', None) or []
                if not collapsed or not anchors:
                    return []
                out = []

                rx = float(actual_rect.x())
                ry = float(actual_rect.y())
                for port, idx, color in anchors:
                    try:
                        sp = group._collapsed_anchor_scene_pos(idx, len(anchors))
                        col = QColor(color) if color is not None else QColor('#3B82F6')
                        if not col.isValid():
                            col = QColor('#3B82F6')
                        out.append({
                            'x': float(sp.x()) - rx,
                            'y': float(sp.y()) - ry,
                            'color': color_hex(col),
                        })
                    except Exception:
                        continue
                return out
            except Exception:
                return []
        return None

    def touch_group(self, group_id):
        row = self._index_for_id(str(group_id))
        if row >= 0:
            self._emit_data_changed(row, role_names=['x', 'y', 'width', 'height', 'selected'])
