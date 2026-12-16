"""Port hit testing, wire snapping, connection drag and disconnection."""
from __future__ import annotations

import math
from PySide6.QtCore import QPointF, QTimer
from PySide6.QtGui import QAction, QCursor
from PySide6.QtWidgets import QMenu
from mainapp.zujian.lang_table import t as L
from .quick_geometry import edge_curve, port_direction
from .quick_style import selection_border, wire_color


class CanvasConnections:
    def _begin_connection(self, nodeId, portType, portIndex):
        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(nodeId))
        if node is None:
            return
        ports = node.inputs if portType == 'input' else node.outputs
        if int(portIndex) < 0 or int(portIndex) >= len(ports):
            return
        try:
            _, port = ports[int(portIndex)]
        except Exception:
            return
        if self._fusion and (scene.engine_locked or port.port_type!="output"):
            return
        try:
            scene.start_connection(port)
        except Exception:
            pass
        self._pending_start_port = port
        self._connect_snap_port = None
        self._apply_snap_port(None)

    def _update_connection(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            snap = None
            radius = 14.0 / max(self._zoom, 1e-6)
            sp_obj = getattr(scene, 'pending_start_port', None)
            if sp_obj is not None and self._fusion and self.port_panels:
                snap,over_panel=self.port_panels.drag(sp_obj,QPointF(viewX,viewY))
            else:
                over_panel=False
            if sp_obj is not None and not over_panel:
                cands = []
                try:
                    fn = getattr(scene, 'iter_input_ports_near', None)
                    if callable(fn):
                        cands = list(fn(sp, radius)) or []
                except Exception:
                    cands = []
                if not cands:
                    for n in list((getattr(scene, 'nodes', {}) or {}).values()):
                        try:
                            for _, p in (getattr(n, 'inputs', []) or []):
                                cands.append(p)
                        except Exception:
                            pass
                best = None
                nd = 1e18
                for p in cands:
                    if self._fusion and p.name in getattr(p.node,"_fusion_panel",{}):
                        continue
                    try:
                        ok, _r = scene._can_connect_ports(sp_obj, p)
                    except Exception:
                        ok = False
                    if not ok:
                        continue
                    try:
                        pp = p.scenePos()
                        dx = float(pp.x()) - float(sp.x())
                        dy = float(pp.y()) - float(sp.y())
                        d = math.sqrt(dx * dx + dy * dy)
                        if d <= radius and d < nd:
                            nd = d
                            best = p
                    except Exception:
                        continue
                snap = best
            try:
                if snap is not None:
                    endpoint=self.port_panels.anchor(snap,snap.scenePos()) if self.port_panels else snap.scenePos()
                    scene.update_pending_edge(endpoint)
                    self._connect_snap_port = snap
                else:
                    scene.update_pending_edge(sp)
                    self._connect_snap_port = None
            except Exception:
                pass
        except Exception:
            pass

        snap_scene_pos = None
        try:
            if snap is not None:
                snap_scene_pos = endpoint
        except Exception:
            snap_scene_pos = None
        self._update_pending_edge_bridge(
            sp,
            snapped=snap is not None,
            snap_pos=snap_scene_pos,
        )
        self._apply_snap_port(snap)

    def _apply_snap_port(self, snap):

        new = {}
        if snap is not None:
            try:
                node = getattr(snap, 'node', None)
                if node is not None:
                    nid = int(getattr(node, 'node_id', 0) or 0)
                    idx = -1
                    for i, (_, p) in enumerate(list(getattr(node, 'inputs', []) or [])):
                        if p is snap:
                            idx = i
                            break
                    if idx >= 0:
                        new[nid] = idx
            except Exception:
                new = {}
        try:
            self._node_model.set_snap_ports(new)
        except Exception:
            pass

    def _finish_connection(self, targetNodeId):
        scene = self._scene
        if scene is None:
            return
        target = None
        if int(targetNodeId) >= 0:
            try:
                target_node = scene.nodes.get(int(targetNodeId))
                if target_node is not None:
                    try:
                        for _, p in target_node.inputs:
                            target = p
                            break
                    except Exception:
                        target = None
            except Exception:
                pass
        if target is None and self._connect_snap_port is not None:
            target = self._connect_snap_port
        try:
            ok = scene.finish_connection(target)
        except Exception:
            ok = False
        try:
            sp_obj = getattr(scene, 'pending_start_port', None)
            if ok:
                try:
                    self.append_mouse_log(L('cv_connect_done'))
                except Exception:
                    pass
            else:
                reason = getattr(scene, '_last_connection_reason', None) or '?'
                try:
                    self.append_mouse_log(L('cv_connect_rejected').format(reason=reason))
                except Exception:
                    pass
        except Exception:
            pass
        self._pending_start_port = None
        self._connect_snap_port = None
        if self.port_panels:
            self.port_panels.finished()
        self._update_pending_edge_bridge(QPointF(0.0, 0.0), active=False)
        self._apply_snap_port(None)
        self._request_full_refresh()

    def _clear_port_edges(self, node_id, port_type, port_index):
        scene = self._scene
        if scene is None:
            return
        try:
            node = scene.nodes.get(int(node_id))
            ports = node.inputs if str(port_type) == 'input' else node.outputs
            port = ports[int(port_index)][1]
        except Exception:
            return

        try:
            if str(getattr(port, 'name', "") or "") == '循环':
                m = QMenu(self)
                act = QAction(L('loop_title'), m)
                act.triggered.connect(
                    lambda *_: QTimer.singleShot(
                        0, lambda: scene._open_loop_settings(None, is_new=False, node=node)))
                m.addAction(act)
                m.exec(QCursor.pos())
                self._request_full_refresh()
                return
        except Exception:
            pass
        try:
            if hasattr(scene, 'selective_clear_port_edges'):
                scene.selective_clear_port_edges(port)
            elif hasattr(scene, 'clear_port_edges'):
                scene.clear_port_edges(port)
        except Exception:
            pass
        self._request_full_refresh()

    def _clear_port_edges_via_pending(self):
        scene = self._scene
        if scene is None:
            return
        try:
            port = self._pending_start_port
        except Exception:
            port = None
        if port is None:
            return
        try:
            if hasattr(scene, 'clear_port_edges'):
                scene.clear_port_edges(port)
        except Exception:
            pass
        self._pending_start_port = None
        self._connect_snap_port = None
        self._update_pending_edge_bridge(QPointF(0.0, 0.0), active=False)
        self._apply_snap_port(None)
        self._request_full_refresh()

    def _update_pending_edge_bridge(self, scene_pos, active=True, snapped=False, snap_pos=None):
        bridge = self._bridge
        scene = self._scene
        if scene is None:
            return
        pe = getattr(scene, 'pending_edge', None)
        if pe is None or not active:
            try:
                bridge._pending_edge = {}
                bridge._emit_property('pendingEdgeChanged')
            except Exception:
                pass
            return
        try:
            sp = pe.start_port
        except Exception:
            sp = None
        if sp is None:
            try:
                bridge._pending_edge = {}
                bridge._emit_property('pendingEdgeChanged')
            except Exception:
                pass
            return
        try:
            start = sp.scenePos()
            if self.port_panels:
                start=self.port_panels.anchor(sp,start)
        except Exception:
            start = QPointF(0.0, 0.0)

        try:
            if snapped and snap_pos is not None:
                end = QPointF(float(snap_pos.x()), float(snap_pos.y()))
            else:
                end = scene_pos
        except Exception:
            end = scene_pos
        try:
            start_sign = port_direction(sp, 1.0)
            end_sign = -start_sign
            extras = edge_curve(
                QPointF(start), QPointF(end), start_sign, end_sign,
                grid_step=float(getattr(scene, 'grid_step', 20) or 20),
                straight=bool(getattr(scene, 'edge_straight', False)),
            )
        except Exception:
            extras = {'c1x': 0.0, 'c1y': 0.0, 'c2x': 0.0, 'c2y': 0.0, 'straight': False}
        name = ""
        try:
            name = getattr(sp, 'name', "") or ""
        except Exception:
            name = ""
        try:
            if self._fusion:
                from .fusion_graph import connection_style
                color = connection_style(start, end, name, extras)
            else:
                color = wire_color(str(name), selection_border())
            bridge._pending_edge = {
                'startX': float(start.x()),
                'startY': float(start.y()),
                'endX': float(end.x()),
                'endY': float(end.y()),
                'c1x': float(extras['c1x']),
                'c1y': float(extras['c1y']),
                'c2x': float(extras['c2x']),
                'c2y': float(extras['c2y']),
                'color': color,
                'straight': bool(extras['straight']),
                'snapped': bool(snapped) and active,
            }
            bridge._emit_property('pendingEdgeChanged')
        except Exception:
            pass
