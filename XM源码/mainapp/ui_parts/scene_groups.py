"""场景分组与成员移动。"""
from PySide6.QtCore import QPointF, QRectF
from mainapp.group_frame import GroupFrameItem, generate_group_id
from mainapp.zujian.lang_table import t as L
from .node_item import NodeItem
from .theme import _afd, current_theme


class SceneGroups:
    def generate_group_id(self) -> str:
        try:
            used = set(self.used_group_ids or [])
            for ch in _afd('V5Q='):
                used.add(ch)
            gid = generate_group_id(used)
            self.used_group_ids.add(gid)
            return gid
        except Exception:
            return ""

    def _add_group_to_scene(self, group: GroupFrameItem):
        try:
            self.addItem(group)
        except Exception:
            pass
        try:
            self.groups[group.group_id] = group
        except Exception:
            pass
        try:
            self._selected_groups.add(group)
        except Exception:
            pass

    def create_empty_group(self, pos, name=None, workflow_name=None, size=None):
        try:
            gid = self.generate_group_id()
            if not gid:
                return None
            wf = workflow_name if workflow_name is not None else self.active_workflow_name
            display_name = name or L(_afd('V6HmPXAvm+ADfpH7dJRH7Q=='))
            color = current_theme().selection_border
            grp = GroupFrameItem(self, gid, display_name, color, wf)
            if size is not None:
                try:
                    w, h = float(size[0]), float(size[1])
                    grp._rect = QRectF(0, 0, max(grp.MIN_WIDTH, w), max(grp.MIN_HEIGHT, h))
                except Exception:
                    pass
            try:
                grp.setPos(QPointF(float(pos.x()), float(pos.y())))
            except Exception:
                pass
            self._add_group_to_scene(grp)
            if self._dirty_callback:
                try:
                    self._dirty_callback()
                except Exception:
                    pass
            return grp
        except Exception:
            return None

    def create_group_from_selection(self, name=None, workflow_name=None):
        node_ids = set()
        group_ids = set()
        inferred_wf = workflow_name
        for it in list(self.selectedItems()):
            if isinstance(it, GroupFrameItem):
                group_ids.add(it.group_id)
                if inferred_wf is None:
                    inferred_wf = getattr(it, _afd('R7zkCXImkvYpfITJfw=='), None)
            elif isinstance(it, NodeItem):
                node_ids.add(it.node_id)
                if inferred_wf is None:
                    inferred_wf = getattr(it, _afd('R7zkCXImkvYpfITJfw=='), None)
        if not node_ids and not group_ids:
            return None
        try:
            union = None
            for it in list(self.selectedItems()):
                if not isinstance(it, NodeItem):
                    continue
                br = it.sceneBoundingRect()
                union = br if union is None else union.united(br)
            for gid in list(group_ids):
                g = self.groups.get(gid)
                if g is None:
                    continue
                br = g.mapRectToScene(g._rect)
                union = br if union is None else union.united(br)
            if union is None:
                return None
            top_left = union.topLeft()
            grp = self.create_empty_group(
                pos=top_left,
                name=name or L(_afd('V6HmPXAvm+ADfpH7dJRH7Q==')),
                workflow_name=inferred_wf,
            )
            if grp is None:
                return None
            for nid in node_ids:
                grp.add_node(int(nid))
            for gid in group_ids:
                g = self.groups.get(gid)
                if g is not None and g is not grp:
                    grp.add_group(gid)
                    g.parent_group_id = grp.group_id
            grp._recompute_bounds()
            if self._dirty_callback:
                try:
                    self._dirty_callback()
                except Exception:
                    pass
            return grp
        except Exception:
            return None

    def ungroup_selected(self) -> int:
        cnt = 0
        try:
            for g in list(self._selected_groups):
                if isinstance(g, GroupFrameItem):
                    self.ungroup(g.group_id)
                    cnt += 1
        except Exception:
            pass
        return cnt

    def ungroup(self, group_id: str) -> bool:
        g = self.groups.get(group_id)
        if g is None:
            return False
        try:
            for parent_id in list(self.groups.keys()):
                parent = self.groups.get(parent_id)
                if parent is None or parent is g:
                    continue
                if group_id in parent.child_group_ids:
                    parent.remove_group(group_id)
        except Exception:
            pass
        try:
            g.child_node_ids.clear()
            g.child_group_ids.clear()
        except Exception:
            pass
        try:
            self.removeItem(g)
        except Exception:
            pass
        try:
            del self.groups[group_id]
        except Exception:
            pass
        try:
            self.used_group_ids.discard(group_id)
        except Exception:
            pass
        try:
            self._selected_groups.discard(g)
        except Exception:
            pass
        try:
            self._hovered_groups.discard(g)
        except Exception:
            pass
        if self._dirty_callback:
            try:
                self._dirty_callback()
            except Exception:
                pass
        return True

    def delete_group_cascade(self, group_id: str, confirm_callback=None) -> bool:
        g = self.groups.get(group_id)
        if g is None:
            return False
        node_ids = list(g.child_node_ids)
        if node_ids and confirm_callback:
            try:
                if not confirm_callback(len(node_ids)):
                    return False
            except Exception:
                pass
        for nid in node_ids:
            n = self.nodes.get(nid)
            if n is not None:
                try:
                    for _, p in list(getattr(n, _afd('Wb3mF2A5'), []) or []):
                        for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                            self.delete_edge(e)
                    for _, p in list(getattr(n, _afd('X6biEmE+jg=='), []) or []):
                        for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                            self.delete_edge(e)
                    try:
                        if n.card_id and n.card_id in self.used_card_ids:
                            self.used_card_ids.discard(n.card_id)
                    except Exception:
                        pass
                    self.removeItem(n)
                    self.nodes.pop(nid, None)
                except Exception:
                    pass
        return self.ungroup(group_id)

    def add_node_to_group(self, node_id: int, group_id: str) -> bool:
        g = self.groups.get(group_id)
        if g is None:
            return False
        n = self.nodes.get(node_id)
        if n is None:
            return False
        for other in list(self.groups.values()):
            if other is g:
                continue
            if other.parent_group_id is None and self._would_create_cycle(g, other, node_id):
                return False
        for other in list(self.groups.values()):
            if node_id in other.child_node_ids and other is not g:
                other.remove_node(node_id)
        g.add_node(node_id)
        if self._dirty_callback:
            try:
                self._dirty_callback()
            except Exception:
                pass
        return True

    def remove_node_from_group(self, node_id: int) -> bool:
        changed = False
        for g in list(self.groups.values()):
            if node_id in g.child_node_ids:
                g.remove_node(node_id)
                changed = True
        if changed and self._dirty_callback:
            try:
                self._dirty_callback()
            except Exception:
                pass
        return changed

    def _would_create_cycle(self, target_group, source_group, node_id) -> bool:
        if target_group is source_group:
            return True
        for gid in list(getattr(target_group, _afd('U7v/DnAVmvMZZ5X7c5FZ'), set()) or []):
            child = self.groups.get(gid)
            if child is None:
                continue
            if child is source_group:
                return True
            if self._would_create_cycle(child, source_group, node_id):
                return True
        return False

    def find_groups_of_node(self, node_id: int):
        out = []
        for g in list(self.groups.values()):
            if node_id in g.child_node_ids:
                out.append(g)
        return out

    def find_root_group_of_node(self, node_id: int):
        for g in list(self.groups.values()):
            if g.parent_group_id is not None:
                continue
            if node_id in g.child_node_ids:
                return g
        return None

    def _find_drop_target_group(self, dragged_nodes, preview_pos=None):

        if not dragged_nodes:
            return None
        try:
            from mainapp.group_frame import GroupFrameItem
        except Exception:
            GroupFrameItem = None

        already_in = set()
        for n in dragged_nodes:
            try:
                already_in.update(self.find_groups_of_node(int(n.node_id)))
            except Exception:
                pass

        union = None
        for n in dragged_nodes:
            try:
                nid = int(n.node_id)
                if preview_pos is not None and nid in preview_pos:
                    p = preview_pos[nid]
                    br = n.boundingRect()
                    br_scene = QRectF(
                        float(p.x()) + float(br.left()),
                        float(p.y()) + float(br.top()),
                        float(br.width()),
                        float(br.height()),
                    )
                else:
                    br_scene = n.sceneBoundingRect()
            except Exception:
                continue
            union = br_scene if union is None else union.united(br_scene)
        if union is None or union.isEmpty():
            return None
        best = None
        best_z = -1e9
        for g in list(self.groups.values()):
            if GroupFrameItem is not None and not isinstance(g, GroupFrameItem):
                continue
            try:
                gr = g.mapRectToScene(g._rect)
            except Exception:
                continue
            if not gr.intersects(union):
                continue
            if g in already_in:
                continue
            try:
                z = g.zValue()
            except Exception:
                z = 0
            if z > best_z:
                best_z = z
                best = g
        return best

    def notify_node_moved(self, node):
        try:
            nid = int(node.node_id)
        except Exception:
            return
        for g in list(self.groups.values()):
            if nid in g.child_node_ids:
                g._recompute_bounds()

    def notify_node_removed(self, node_id: int):
        try:
            nid = int(node_id)
        except Exception:
            return
        for g in list(self.groups.values()):
            if nid in g.child_node_ids:
                g.child_node_ids.discard(nid)
                g._recompute_bounds()

    def notify_group_moved(self, group):
        try:
            gid = str(group.group_id)
        except Exception:
            return
        for parent in list(self.groups.values()):
            if parent is group:
                continue
            if gid in parent.child_group_ids:
                parent._recompute_bounds()
