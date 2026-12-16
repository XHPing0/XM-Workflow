"""工作流场景、节点构造、动画与图的序列化。"""
import copy
import math
import secrets
import string
from PySide6.QtCore import QPoint, QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QBrush, QColor, QPainter
from PySide6.QtWidgets import QGraphicsScene
from mainapp.group_frame import GroupFrameItem
from .catalog import NODE_SPECS, _xd787
from .connections import EdgeItem
from .node_item import NodeItem
from .scene_assets import SceneAssets
from .scene_connections import SceneConnections
from .scene_groups import SceneGroups
from .scene_merge import SceneMerge
from .theme import _afd, current_theme


class GraphScene(SceneAssets, SceneMerge, SceneConnections, SceneGroups, QGraphicsScene):
    __module__ = "mainapp.ui"

    def __init__(self):
        super().__init__()
        self.setBackgroundBrush(QBrush(current_theme().scene_bg))
        self.setSceneRect(QRectF(-100000, -100000, 200000, 200000))
        try:
            self.setItemIndexMethod(QGraphicsScene.BspTreeIndex)
        except Exception:
            pass
        self.nodes = {}
        self.edges = []
        self.next_id = 1
        self.used_card_ids = set()
        self.pending_edge = None
        self.pending_start_port = None
        self.active_workflow_name = None
        self.grid_enabled = True
        self.grid_step = 40
        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(40)
        self.anim_timer.timeout.connect(self.tick_anim)
        self.pulse_phase = 0.0
        self.engine_locked = False

        self.groups = {}
        self.used_group_ids = set()
        self.next_group_id = 1
        self._group_drag_target = None
        self._group_drag_origins = {}
        self._hovered_groups = set()
        self._selected_groups = set()
        try:
            self.selectionChanged.connect(self.on_selection_changed)
        except Exception:
            pass
        self._last_active_nodes = set()
        self._last_active_ports = set()

        self._last_flow_edges = set()
        self._hovered_nodes = set()
        self._hovered_ports = set()
        self._selected_nodes = set()
        self._last_connection_reason = None
        self._dirty_callback = None
        self.dragging_node = None
        self._drag_recognition_targets = set()
        self.dragging_multi = False
        self.multi_drag_origins = {}
        self._drag_drop_target_group = None
        self._drag_drop_target_excluded_ids = set()

        self._drag_drop_target_node = None
        self._fast_place_counters = {}
        self.is_panning = False
        self.low_detail = False
        self.edge_straight = False
        self._input_port_bin_size = 220.0
        self._input_port_bins = {}
        self._input_port_bins_ready = False
        self._recompute_suspend = 0

        self.last_saved_card_folders: dict[str, str] = {}
        self._last_saved_workflow_name: str = ""

        self.pending_card_deletions: dict[str, dict] = {}

        self.flow_controller: _afd('dr/5FVkrj/ADd4CEZtVk55Ym') = None

        self._engine_animation_active: bool = False

        self._running_plan_node_ids: set[str] = set()
        self._running_plan_card_ids: set[str] = set()

    def views(self):
        quick_view = getattr(self, _afd('b6LjC3chovcfd5I='), None)
        if quick_view is not None:
            return [quick_view]
        return super().views()

    def generate_card_id(self):
        chars = string.ascii_uppercase + string.digits
        for _ in range(200):
            cid = ''.join(secrets.choice(chars) for _ in range(4))
            if cid not in self.used_card_ids:
                self.used_card_ids.add(cid)
                return cid
        raise RuntimeError(_afd('1kQ2hKffGhXp9G00/2GFbEDDFDDi/X7teZc='))

    def _iter_nodes_for_overlap_check(self, workflow_name=None):
        wf = ""
        try:
            wf = str(workflow_name or "").strip()
        except Exception:
            wf = ""
        if not wf:
            try:
                wf = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "").strip()
            except Exception:
                wf = ""
        for n in list(getattr(self, _afd('XrzyB2c='), {}).values()):
            if wf:
                try:
                    n_wf = str(getattr(n, _afd('R7zkCXImkvYpfITJfw=='), "") or "").strip()
                except Exception:
                    n_wf = ""
                if n_wf != wf:
                    continue
            yield n

    def _find_non_overlapping_node_pos(self, node, desired_pos, workflow_name=None):
        fusion = getattr(getattr(self, "_quick_view", None), "_fusion", False)
        if fusion:
            from mainapp.qml_canvas.fusion_graph import placement_rect
        try:
            br = placement_rect(node) if fusion else node.boundingRect()
            w = float(br.width())
            h = float(br.height())
        except Exception:
            w = 160.0
            h = 100.0

        try:
            x0 = float(desired_pos.x())
            y0 = float(desired_pos.y())
        except Exception:
            x0 = 0.0
            y0 = 0.0

        pad = 12.0
        occupied = []
        for other in self._iter_nodes_for_overlap_check(workflow_name):
            try:
                rr = other.mapRectToScene(placement_rect(other)) if fusion else other.sceneBoundingRect()
                occupied.append(rr.adjusted(-pad, -pad, pad, pad))
            except RuntimeError:
                continue

        def overlaps(px, py):
            r = QRectF(px, py, w, h)
            return any(r.intersects(rr) for rr in occupied)

        if not overlaps(x0, y0):
            return QPointF(x0, y0)

        try:
            step = float(getattr(self, _afd('V6H/Bks5ieQG'), 40) or 40)
        except Exception:
            step = 40.0
        step = max(12.0, min(80.0, step))

        max_r = 60
        for r in range(1, max_r + 1):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if (abs(dx) != r) and (abs(dy) != r):
                        continue
                    px = x0 + float(dx) * step
                    py = y0 + float(dy) * step
                    if not overlaps(px, py):
                        return QPointF(px, py)
        return QPointF(x0, y0)

    def _get_fast_place_position(self, workflow_name, view):
        wf = str(workflow_name or _afd('b7fzBHU/kfUp'))
        count = self._fast_place_counters.get(wf, 0)
        self._fast_place_counters[wf] = count + 1
        try:
            vp_rect = view.viewport().rect()
            tl = view.mapToScene(QPoint(0, 0))
            br = view.mapToScene(QPoint(vp_rect.width(), 0))
            visible_w = abs(br.x() - tl.x())
        except Exception:
            tl = QPointF(0, 0)
            visible_w = 800
        step_x = 180.0
        step_y = 130.0
        if getattr(view, "_fusion", False):
            from mainapp.qml_canvas.fusion_graph import WIDTH, TILE, CAPTION
            step_x, step_y = WIDTH + 84, TILE + CAPTION + 50
        cols = max(1, int(visible_w // step_x))
        col = count % cols
        row = count // cols
        return QPointF(tl.x() + col * step_x + 10, tl.y() + row * step_y + 10)

    def set_edge_straight(self, on: bool):
        self.edge_straight = bool(on)
        try:
            for e in list(getattr(self, _afd('VbfxB2c='), []) or []):
                try:
                    e.update_path()
                    e.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            pe = getattr(self, _afd('QLb4Bn0kmt4TdoLB'), None)
            if pe is not None and hasattr(pe, _afd('RaPyA2AvovEXZo0=')):
                pe.update_path()
        except Exception:
            pass

    def set_panning(self, on: bool):
        self.is_panning = bool(on)
        if not self.is_panning:
            return
        try:
            for it in list(getattr(self, _afd('b7v5FHE4mOUpfIrAf4Y='), set()) or []):
                try:
                    it.hovered = False
                    it.update()
                except Exception:
                    pass
            try:
                self._hovered_nodes = set()
            except Exception:
                pass
            try:
                self._hovered_ports = set()
            except Exception:
                pass
            for n in list(getattr(self, _afd('XrzyB2c='), {}).values()):
                try:
                    for _, p in list(getattr(n, _afd('Wb3mF2A5'), []) or []):
                        if getattr(p, _afd('WLzgB2YvmQ=='), False):
                            p.hovered = False
                            p.update()
                    for _, p in list(getattr(n, _afd('X6biEmE+jg=='), []) or []):
                        if getattr(p, _afd('WLzgB2YvmQ=='), False):
                            p.hovered = False
                            p.update()
                except Exception:
                    pass
        except Exception:
            pass

    def set_low_detail(self, on: bool):
        on = bool(on)
        if bool(getattr(self, _afd('XLzhPXAvieAffg=='), False)) == on:
            return
        self.low_detail = on
        try:
            if self.anim_timer.isActive():
                self.anim_timer.stop()
        except Exception:
            pass
        try:
            self.pulse_phase = 0.0
        except Exception:
            pass
        try:
            for n in list(getattr(self, _afd('b7v5FHE4mOUpfIrAf4Y='), set()) or []):
                try:
                    n.hovered = False
                    n.pulse_active = False
                    n.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._hovered_nodes = set()
            self._hovered_ports = set()
            self._last_active_nodes = set()
            self._last_active_ports = set()
            if hasattr(self, _afd('b7/3EWAVm+0ZZbrBfpJP+w==')):
                self._last_flow_edges = set()
        except Exception:
            pass
        try:
            for n in list(getattr(self, _afd('XrzyB2c='), {}).values()):
                try:
                    if hasattr(n, _afd('Q7biPXglit4Sd5HFc5k=')):
                        n.set_low_detail(on)
                except Exception:
                    pass
                try:
                    for _, p in list(getattr(n, _afd('Wb3mF2A5'), []) or []):
                        p.pulse_active = False
                        p.hovered = False
                        p.update()
                    for _, p in list(getattr(n, _afd('X6biEmE+jg=='), []) or []):
                        p.pulse_active = False
                        p.hovered = False
                        p.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for g in list(getattr(self, _afd('V6H5F2Q5'), {}).values()):
                try:
                    if hasattr(g, _afd('Q7biPXglit4Sd5HFc5k=')):
                        g.set_low_detail(on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.update()
        except Exception:
            pass

    def add_node(self, spec_name, pos, workflow_name=None, initial_params=None, card_id=None, display_name=None):
        spec = NODE_SPECS.get(spec_name)
        if not spec:
            return None
        node = NodeItem(self.next_id, spec)
        self.next_id += 1

        saved_cid = str(card_id or "").strip() if card_id else ""
        if saved_cid:
            node.card_id = saved_cid
            try:
                self.used_card_ids.add(saved_cid)
            except Exception:
                pass
        else:
            node.card_id = self.generate_card_id()

        saved_dn = str(display_name or "").strip() if display_name else ""
        if saved_dn:
            node._display_name = saved_dn
            try:
                node.title_item.setText(node.effective_title())
            except Exception:
                pass
        node.setPos(pos)
        node.workflow_name = workflow_name
        try:
            if isinstance(initial_params, dict) and initial_params:
                try:
                    node.params.update(dict(initial_params))
                except Exception:
                    try:
                        node.params = dict(initial_params)
                    except Exception:
                        pass
        except Exception:
            pass
        if node.spec.name in ("组合","顺序") and node.params.get("成员"):
            node.set_composition_titles(node.params["成员"])
        elif node.spec.name in ("场景","调用") or node.params.get("post_wait"):
            node.build_ports()
        self.addItem(node)
        if isinstance(initial_params, dict) and initial_params:
            try:
                node.update()
            except Exception:
                pass
        try:
            node.setPos(self._find_non_overlapping_node_pos(node, pos, workflow_name))
        except Exception:
            pass
        self.nodes[node.node_id] = node
        try:
            node.refresh_loop_param_label()
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()
        if spec_name in (_afd('1UgohZ3N'), _afd('1VwOh5jc')):
            try:
                from mainapp.zujian.image_recognition import (
                    ensure_card_image_storage,
                    card_folder_name,
                )
                ensure_card_image_storage(node)
                try:
                    node.params[_afd('1UgohZ3NGCzu92cM/1i6bm7EFQb1/1PT')] = card_folder_name(node)
                except Exception:
                    pass
            except Exception:
                pass
        elif spec_name == _afd('1W4Dh5z8'):
            try:
                from mainapp.zujian.draft_jslz import card_draft_dir_for

                try:
                    d = card_draft_dir_for(node)
                except Exception:
                    d = ""
            except Exception:
                pass

        try:
            if (spec_name in {_afd('1UgohZ3N'), _afd('1W4Dh5z8'), _afd('1VwOh5jc')}
                    and hasattr(self, _afd('QLb4Bn0kmt4Vc5fARZFP5J03mNItaQ=='))
                    and node.card_id in self.pending_card_deletions):
                del self.pending_card_deletions[node.card_id]
        except Exception:
            pass
        return node

    def set_grid_enabled(self, enabled):
        self.grid_enabled = enabled
        self.update()

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        if not self.grid_enabled:
            return
        t = current_theme()
        if t.name == _afd('VLLkCQ=='):
            bg = t.scene_bg
            r = min(bg.red() + 28, 255)
            g = min(bg.green() + 28, 255)
            b = min(bg.blue() + 28, 255)
            col = QColor(r, g, b, 110)
        else:
            c = t.port_border
            col = QColor(c.red(), c.green(), c.blue(), 90)
        painter.save()

        sx = 1.0
        try:
            sx = max(0.0001, abs(painter.worldTransform().m11()))
        except Exception:
            sx = 1.0
        step = max(4.0, float(self.grid_step))
        if step * sx >= 7.0:
            r = 1.1 / sx
            col.setAlpha(max(50, int(col.alpha() * 0.75)))

            base = step
            s = base
            nx = int(rect.width() / s) + 1
            ny = int(rect.height() / s) + 1
            if nx * ny > 3600:
                s = base * 2
                nx = int(rect.width() / s) + 1
                ny = int(rect.height() / s) + 1
            if nx * ny > 3600:
                s = base * 4
                nx = int(rect.width() / s) + 1
                ny = int(rect.height() / s) + 1
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(Qt.NoPen)
            painter.setBrush(col)
            x = int(rect.left() // s) * s
            while x <= rect.right():
                y = int(rect.top() // s) * s
                while y <= rect.bottom():
                    painter.drawEllipse(QRectF(x - r, y - r, r * 2.0, r * 2.0))
                    y += s
                x += s
        painter.restore()

    def ensure_anim_timer(self):
        if getattr(self, _afd('XLzhPXAvieAffg=='), False):
            try:
                if self.anim_timer.isActive():
                    self.anim_timer.stop()
            except Exception:
                pass
            return
        if not self.anim_timer.isActive():
            self.anim_timer.start()

    def tick_anim(self):
        if getattr(self, _afd('XLzhPXAvieAffg=='), False):
            try:
                if self.anim_timer.isActive():
                    self.anim_timer.stop()
            except Exception:
                pass
            try:
                self._last_active_nodes.clear()
                self._last_active_ports.clear()
                if hasattr(self, _afd('b7/3EWAVm+0ZZbrBfpJP+w==')):
                    self._last_flow_edges.clear()
            except Exception:
                pass
            return

        try:
            fc = getattr(self, _afd('Vr/5FUspku8CYIrIdpBY'), None)
            if fc is not None:
                fc.tick()
        except Exception:
            pass

        engine_flow_active = bool(getattr(self, _afd('b7b4BX0kmN4XfIzJe4FD55YckN43c4EP'), False))

        if engine_flow_active:
            try:
                engine_flow_active = bool(getattr(self, _afd('b7b4BX0kmN4QforTRZBE6ZovlNk='), True))
            except Exception:
                pass
        flow_edges = set()
        if engine_flow_active:
            try:
                plan_ids = set(getattr(self, _afd('b6HjDHojk+YpYonFdKpE55wmrtQnaQ=='), set()) or set())
            except Exception:
                plan_ids = set()
            if plan_ids:
                for e in list(getattr(self, _afd('VbfxB2c='), []) or []):
                    try:
                        sp = getattr(e, _afd('Q6f3EGAVje4EZg=='), None)
                        ep = getattr(e, _afd('Vb3yPWQlj/U='), None)
                    except Exception:
                        sp = ep = None
                    if sp is None or ep is None:
                        continue
                    try:
                        sp_nid = str(getattr(getattr(sp, _afd('XrzyBw=='), None), _afd('XrzyB0sjmQ=='), "") or "")
                        ep_nid = str(getattr(getattr(ep, _afd('XrzyBw=='), None), _afd('XrzyB0sjmQ=='), "") or "")
                    except Exception:
                        sp_nid = ep_nid = ""
                    if (sp_nid and sp_nid in plan_ids) or (ep_nid and ep_nid in plan_ids):
                        flow_edges.add(e)

        active_nodes = set()
        try:
            hovered_ports = set(getattr(self, _afd('b7v5FHE4mOUpYorWboY='), set()) or [])
        except Exception:
            hovered_ports = set()
        active_ports = set(hovered_ports)

        try:
            extra_nodes = set(self._drag_recognition_targets)
        except Exception:
            extra_nodes = set()
        try:
            extra_nodes.update({n for n in set(getattr(self, _afd('b7v5FHE4mOUpfIrAf4Y='), set()) or []) if getattr(n, _afd('b7fkA3MVj+QVfYLKc4FD55YcgcgvaZI='), False)})
        except Exception:
            pass
        try:
            hovered_nodes = set(getattr(self, _afd('b7v5FHE4mOUpfIrAf4Y='), set()) or [])
        except Exception:
            hovered_nodes = set()

        pulse_nodes = set(extra_nodes) | set(active_nodes) | set(hovered_nodes)

        any_active = bool(active_ports) or bool(pulse_nodes) or bool(flow_edges)

        for p in list(self._last_active_ports - active_ports):
            try:
                p.pulse_active = False
                p.update()
            except Exception:
                pass

        for n in list(self._last_active_nodes - pulse_nodes):
            try:
                n.pulse_active = False
                n.update()
            except Exception:
                pass
        for n in list(pulse_nodes):
            try:
                if not getattr(n, _afd('QKb6EXEVnOICe5PB'), False):
                    n.pulse_active = True
                    n.update()
            except Exception:
                pass

        if any_active:
            self.pulse_phase = (self.pulse_phase + 0.18) % (math.pi * 2.0)

            for e in list(flow_edges):
                try:
                    e.update()
                except Exception:
                    pass
            for p in list(active_ports):
                try:
                    p.pulse_active = True
                    p.update()
                except Exception:
                    pass
            for n in list(pulse_nodes):
                try:
                    n.update()
                except Exception:
                    pass

            self._last_active_ports = set(active_ports)
            self._last_active_nodes = set(pulse_nodes)
            try:
                self._last_flow_edges = set(flow_edges)
            except Exception:
                pass
        else:
            if self.anim_timer.isActive():
                self.anim_timer.stop()
            self._last_active_nodes.clear()
            self._last_active_ports.clear()
            try:
                self._last_flow_edges.clear()
            except AttributeError:
                pass

    def on_selection_changed(self):
        try:
            sels = self.selectedItems()
        except Exception:
            sels = []
        try:
            self._selected_nodes = {it for it in sels if isinstance(it, NodeItem)}
            self._selected_groups = {it for it in sels if isinstance(it, GroupFrameItem)}
        except Exception:
            self._selected_nodes = set()
            self._selected_groups = set()
        if any(isinstance(it, NodeItem) for it in sels):
            self.ensure_anim_timer()
        self._raise_selected_node()

    def _raise_selected_node(self):

        try:
            sels = [it for it in self.selectedItems() if isinstance(it, NodeItem)]
            if len(sels) == 1:
                for n in self.nodes.values():
                    n.setZValue(0)
                sels[0].setZValue(100)
        except Exception:
            pass

    def workflow_ownership(self):
        """当前画布上每张卡片/每个编组"属于哪个脚本"的快照(另存为/导出临时改归属后还原用)。"""
        out = {"nodes": {}, "groups": {}}
        try:
            for nid, n in (self.nodes or {}).items():
                try:
                    out["nodes"][nid] = getattr(n, _afd('R7zkCXImkvYpfITJfw=='), None)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for gid, g in (self.groups or {}).items():
                try:
                    out["groups"][gid] = getattr(g, _afd('R7zkCXImkvYpfITJfw=='), None)
                except Exception:
                    pass
        except Exception:
            pass
        return out

    def restore_workflow_ownership(self, snap):
        """把 workflow_ownership() 的快照还原回画布。"""
        if not isinstance(snap, dict):
            return
        try:
            for nid, wf in (snap.get("nodes") or {}).items():
                n = (self.nodes or {}).get(nid)
                if n is not None:
                    try:
                        n.workflow_name = wf
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            for gid, wf in (snap.get("groups") or {}).items():
                g = (self.groups or {}).get(gid)
                if g is not None:
                    try:
                        g.workflow_name = wf
                    except Exception:
                        pass
        except Exception:
            pass

    def retarget_workflow(self, name):
        """把画布上的卡片**和编组**一起改归到 name 这个脚本名下。

        凡是"这个场景现在代表哪个脚本了"的地方 (切换/打开脚本、另存为、重命名) 都必须
        走这里, 少改一样就出事: 序列化是按 workflow 字段筛的, 编组字段一旦落在旧名字上,
        下一次保存就会把编组整组漏掉 —— 用户看到的是"编组没了"(卡片还在)。
        """
        name = str(name or "").strip()
        for g in list((self.groups or {}).values()):
            try:
                g.workflow_name = name
            except Exception:
                pass
        for node in list((self.nodes or {}).values()):
            try:
                node.workflow_name = name
            except Exception:
                pass

    def serialize(self, workflow_name=None):
        data = {_afd('XrzyB2c='): [], _afd('VbfxB2c='): [], _afd('V6H5F2Q5'): [], _afd('Q7biFn0kmvI='): {}}
        data["settings"] = copy.deepcopy(getattr(self,"workflow_settings",{}))
        included_ids = set()

        for node_id, node in self.nodes.items():
            if workflow_name is None or node.workflow_name == workflow_name:
                node_params = copy.deepcopy(node.params)

                try:
                    rows = list(getattr(node, _afd('U7z7Ens5lPUffYv7aJpd+w=='), []) or [])
                    if rows:
                        node_params[_afd('1lsGh4XSGwjP9FYM')] = [
                            str(getattr(r, _afd('b7L4DHs+nPUffYs='), "") or "").strip()
                            for r in rows
                        ]
                except Exception:
                    pass
                data[_afd('XrzyB2c=')].append({
                    _afd('Wbc='): node_id,
                    _afd('RKrmBw=='): node.spec.name,
                    _afd('SA=='): node.pos().x(),
                    _afd('SQ=='): node.pos().y(),
                    _afd('QLLkA3k5'): node_params,
                    _afd('R7zkCXImkvY='): node.workflow_name,
                    _afd('U7LkBksjmQ=='): str(getattr(node, _afd('U7LkBksjmQ=='), "") or ""),
                    _afd('VLrlEngrhN4Yc4jB'): str(getattr(node, _afd('b7f/EWQmnPgpfITJfw=='), "") or ""),
                    _afd('Ub34DWAriegZfA=='): str(getattr(node, _afd('b7L4DHs+nPUffYs='), "") or ""),
                })
                included_ids.add(node_id)
        for e in self.edges:
            a = e.start_port.node.node_id
            b = e.end_port.node.node_id
            if (not included_ids) or (a in included_ids and b in included_ids):
                entry = {
                    _afd('VqH5Dw=='): {_afd('XrzyBw=='): a, _afd('QLzkFg=='): e.start_port.name},
                    _afd('RLw='): {_afd('XrzyBw=='): b, _afd('QLzkFg=='): e.end_port.name},
                }

                try:
                    if getattr(e, _afd('QLLkA3k5'), None):
                        entry[_afd('QLLkA3k5')] = copy.deepcopy(dict(e.params))
                except Exception:
                    pass
                data[_afd('VbfxB2c=')].append(entry)
        try:
            # 编组的归属判断要**宽**: 只认 gw 会把字段过期(复制脚本目录 / 另存为后没跟着
            # 改)的编组整组丢掉 —— 卡片照旧在, 编组却没了, 现场就是"新脚本没有编组了"。
            # 组里只要还有属于本脚本的卡片, 就说明这个组就是本脚本的。
            member_ids = set()
            for _nid, _n in (self.nodes or {}).items():
                try:
                    if workflow_name is None or getattr(_n, _afd('R7zkCXImkvYpfITJfw=='), None) == workflow_name:
                        member_ids.add(int(_nid))
                except Exception:
                    continue
            for gid, g in (self.groups or {}).items():
                gw = getattr(g, _afd('R7zkCXImkvYpfITJfw=='), None)
                owns_node = False
                try:
                    owns_node = bool(set(g.child_node_ids or set()) & member_ids)
                except Exception:
                    owns_node = False
                if workflow_name is None or gw is None or gw == workflow_name or owns_node:
                    try:
                        ser = g.serialize()
                    except Exception:
                        ser = None
                    if ser is not None:
                        data[_afd('V6H5F2Q5')].append(ser)
        except Exception:
            pass
        return data

    def clear_graph(self):
        self.workflow_settings = {}
        # 清空前后要自己补一次脏通知（见函数末尾）：卡片是直接用 QGraphicsScene.removeItem
        # 摘掉的，不像 delete_edge / remove_selected 那样会发脏标记。
        try:
            had_content = bool(self.edges) or bool(self.nodes) or bool(self.groups)
        except Exception:
            had_content = True
        for e in list(self.edges):
            self.delete_edge(e)
        for node in list(self.nodes.values()):
            self.removeItem(node)
        self.nodes.clear()
        try:
            for g in list(self.groups.values()):
                try:
                    self.removeItem(g)
                except Exception:
                    pass
            self.groups.clear()
            self.used_group_ids.clear()
            self._selected_groups.clear()
            self._hovered_groups.clear()
            self._group_drag_target = None
            self._group_drag_origins = {}
        except Exception:
            pass
        try:
            wf = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "")
            if wf:
                self._fast_place_counters[wf] = 0
        except Exception:
            pass
        self.used_card_ids.clear()
        # 清空必须补一次脏通知: 卡片是直接用 QGraphicsScene.removeItem 摘掉的, 不像
        # delete_edge / remove_selected 那样会发脏标记。画布侧空闲时的刷新是**节流**的
        # (quick_view._scene_tick: 没有脏标记时每 10 拍, 即 500ms 才强制刷一次),
        # 所以一条连线都没有的脚本被清空时没人通知 —— 卡片模型要等下一次兜底刷新才
        # 更新, 现场表现为「取消选中脚本后卡片还赖在画布上, 过一会儿才消失」。
        if had_content:
            try:
                if self._dirty_callback:
                    self._dirty_callback()
            except Exception:
                pass

    def deserialize(self, data):
        self.clear_graph()
        if isinstance(data.get("settings"),dict):
            self.workflow_settings = copy.deepcopy(data["settings"])
        id_to_node = {}

        for n in data.get(_afd('XrzyB2c='), []):
            spec = NODE_SPECS.get(n.get(_afd('RKrmBw==')))
            if not spec:
                continue
            node = NodeItem(n.get(_afd('Wbc='), self.next_id), spec)
            self.next_id = max(self.next_id, node.node_id + 1)
            node.setPos(QPointF(float(n.get(_afd('SA=='), 0)), float(n.get(_afd('SQ=='), 0))))
            node.params = dict(n.get(_afd('QLLkA3k5'), {}))
            if node.spec.name in ("场景","调用") or node.params.get("post_wait"):
                node.build_ports()
            try:
                node.refresh_loop_param_label()
            except Exception:
                pass
            node.workflow_name = n.get(_afd('R7zkCXImkvY='))
            try:
                if getattr(node.spec, _afd('XrL7Bw=='), "") in {_afd('12gSh4TC'), _afd('2XIsh67F')}:
                    node.set_composition_titles(node.params.get(_afd('1lsGh4XS'), []))
            except Exception:
                pass

            try:
                member_annos = list(node.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                rows = list(getattr(node, _afd('U7z7Ens5lPUffYv7aJpd+w=='), []) or [])
                for i, row in enumerate(rows):
                    if i < len(member_annos):
                        row._annotation = str(member_annos[i] or "").strip()
            except Exception:
                pass
            self.addItem(node)
            self.nodes[node.node_id] = node

            saved_id = str(n.get(_afd('U7LkBksjmQ=='), "") or "").strip()
            if saved_id and saved_id not in self.used_card_ids:
                node.card_id = saved_id
                self.used_card_ids.add(saved_id)
            else:
                node.card_id = self.generate_card_id()

            saved_dn = str(n.get(_afd('VLrlEngrhN4Yc4jB'), "") or "").strip()
            if saved_dn:
                node._display_name = saved_dn
                node.title_item.setText(node.effective_title())

            node._annotation = str(n.get(_afd('Ub34DWAriegZfA=='), "") or "").strip()
            id_to_node[node.node_id] = node
        for e in data.get(_afd('VbfxB2c='), []):
            f = e.get(_afd('VqH5Dw=='), {})
            t = e.get(_afd('RLw='), {})
            fn = id_to_node.get(f.get(_afd('XrzyBw==')))
            tn = id_to_node.get(t.get(_afd('XrzyBw==')))
            if not fn or not tn:
                continue

            def pick(pairs, want):
                want_s = str(want or "")
                want_base = _xd787(want_s)
                found_first_base = None
                for nm, pp in list(pairs or []):
                    if nm == want_s:
                        return pp
                    if found_first_base is None and _xd787(nm) == want_base:
                        found_first_base = pp
                return found_first_base

            def pick_output(node, saved_name):
                out_pairs = getattr(node, _afd('X6biEmE+jg=='), []) or []
                p = pick(out_pairs, saved_name)
                return p

            def pick_input(node, saved_name):
                in_pairs = getattr(node, _afd('Wb3mF2A5'), []) or []
                p = pick(in_pairs, saved_name)
                return p

            fp = pick_output(fn, f.get(_afd('QLzkFg==')))
            tp = pick_input(tn, t.get(_afd('QLzkFg==')))
            if fp and tp:
                edge = EdgeItem(fp, tp)

                try:
                    _ep = e.get(_afd('QLLkA3k5'))
                    if isinstance(_ep, dict) and _ep:
                        edge.params = dict(_ep)
                except Exception:
                    pass
                self.addItem(edge)
                edge.update_path()
                self.edges.append(edge)
                fp.edges.append(edge)
                tp.edges.append(edge)
                try:
                    if hasattr(fp, _afd('Qrb1A3gpovMTZpDWdKpJ55YtlN43c5gE')):
                        fp.recalc_return_connection()
                    if hasattr(tp, _afd('Qrb1A3gpovMTZpDWdKpJ55YtlN43c5gE')):
                        tp.recalc_return_connection()
                    if hasattr(fp, _afd('Qrb1A3gpouIZfIvBeYFD55YcgskibpI=')):
                        fp.recalc_connection_state()
                    if hasattr(tp, _afd('Qrb1A3gpouIZfIvBeYFD55YcgskibpI=')):
                        tp.recalc_connection_state()
                except Exception:
                    pass
        try:
            group_specs = list(data.get(_afd('V6H5F2Q5'), []) or [])
            id_to_group = {}
            for gd in group_specs:
                try:
                    gid = str(gd.get(_afd('Wbc='), "") or "").strip() or self.generate_group_id()
                except Exception:
                    gid = self.generate_group_id()
                if not gid:
                    continue
                if gid in self.used_group_ids:
                    gid = self.generate_group_id()
                if not gid:
                    continue
                self.used_group_ids.add(gid)
                try:
                    gname = str(gd.get(_afd('XrL7Bw=='), "") or "").strip() or f"组 {gid}"
                except Exception:
                    gname = f"组 {gid}"
                try:
                    gcolor = QColor(str(gd.get(_afd('U7z6DWY='), "") or current_theme().selection_border.name()))
                    if not gcolor.isValid():
                        gcolor = current_theme().selection_border
                except Exception:
                    gcolor = current_theme().selection_border
                try:
                    grp = GroupFrameItem(self, gid, gname, gcolor, gd.get(_afd('R7zkCXImkvY=')))
                except Exception:
                    continue
                try:
                    if _afd('WaDJBnEsnPQaZrrHdZlF+g==') in gd:
                        grp._is_default_color = bool(gd.get(_afd('WaDJBnEsnPQaZrrHdZlF+g==')))
                except Exception:
                    pass
                try:
                    grp._saved_collapsed = bool(gd.get(_afd('U7z6DnU6juQS')))
                except Exception:
                    grp._saved_collapsed = False
                try:
                    grp.child_node_ids = {int(x) for x in (gd.get(_afd('U7v/DnAVk+4Sd7rNfoY='), []) or []) if x is not None}
                except Exception:
                    grp.child_node_ids = set()
                try:
                    grp.child_group_ids = {str(x) for x in (gd.get(_afd('U7v/DnAVmvMZZ5X7c5FZ'), []) or []) if x}
                except Exception:
                    grp.child_group_ids = set()
                try:
                    grp.parent_group_id = gd.get(_afd('QLLkB3o+ouYEfZDURZxO')) or None
                except Exception:
                    grp.parent_group_id = None
                try:
                    mr = gd.get(_afd('XbL4F3UmovMTcZE='))
                    if mr and isinstance(mr, (list, tuple)) and len(mr) == 4:
                        grp._manual_rect = QRectF(float(mr[0]), float(mr[1]), float(mr[2]), float(mr[3]))

                        grp._rect = QRectF(grp._manual_rect)
                except Exception:
                    pass
                try:
                    x = float(gd.get(_afd('SA=='), 0))
                    y = float(gd.get(_afd('SQ=='), 0))
                    grp.setPos(QPointF(x, y))
                except Exception:
                    pass
                self.addItem(grp)
                self.groups[grp.group_id] = grp
                id_to_group[grp.group_id] = grp
            for gd in group_specs:
                gid = str(gd.get(_afd('Wbc='), "") or "")
                grp = self.groups.get(gid)
                if grp is None:
                    continue
                for parent_id in (gd.get(_afd('QLLkB3o+ouYEfZDURZxO')),):
                    if parent_id and parent_id in self.groups:
                        grp.parent_group_id = parent_id
            for grp in list(self.groups.values()):
                try:
                    grp._recompute_bounds()
                except Exception:
                    pass
                try:
                    grp.update()
                except Exception:
                    pass
                try:
                    if getattr(grp, _afd('b6D3FHEuouIZfonFaoZP7A=='), False):
                        grp.toggle_collapsed()
                except Exception:
                    pass
        except Exception:
            pass
