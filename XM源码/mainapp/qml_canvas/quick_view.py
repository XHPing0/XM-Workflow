"""QML entry point, signal bridge and Qt event handlers for the editor."""
from __future__ import annotations

import os
from PySide6.QtCore import Property, QEvent, QObject, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QTransform
from PySide6.QtQuickWidgets import QQuickWidget
from .quick_camera import CanvasCamera
from .quick_commands import CanvasCommands
from .quick_connections import CanvasConnections
# The connection tools wrap _xf8f7 on this module. Resolve that name here at draw time.
from .quick_geometry import _xf8f7, self_connection
from .quick_group_drag import GroupDrag
from .quick_menus import CanvasMenus
from .quick_models import EdgeListModel, GroupListModel, NodeListModel
from .quick_node_drag import NodeDrag
from .quick_overlays import CanvasOverlays
from .quick_refresh import CanvasRefresh
from .quick_style import QML_DIR, SCALE_BASE, current_theme_name, icon_source

# Python's isolated Windows runtime does not add the Qt bin directory to
# the QML plugin loader's search path. Load the matching packaged dependency
# by absolute path, without changing PATH or searching the working directory.
if os.name == "nt":
    import ctypes
    import PySide6
    _shapes_path = os.path.join(os.path.dirname(PySide6.__file__), "Qt6QuickShapes.dll")
    if os.path.isfile(_shapes_path):
        _qt_shapes = ctypes.WinDLL(_shapes_path)


class CanvasBridge(QObject):
    nodeModelChanged = Signal()
    edgeModelChanged = Signal()
    groupModelChanged = Signal()
    transformChanged = Signal()

    zoomChanged = Signal()
    themeChanged = Signal()
    gridChanged = Signal()
    engineLockChanged = Signal()
    pendingEdgeChanged = Signal()
    portPanelsChanged = Signal()

    @Property("QVariantList",notify=portPanelsChanged)
    def portPanels(self):
        panels=self._view.port_panels
        return list(panels.active) if panels else []

    @Slot(int)
    def togglePorts(self,node_id):
        if self._view.port_panels:
            self._view.port_panels.toggle(node_id)
    requestedContextMenu = Signal('QVariant')
    requestedGroupMenu = Signal('QVariant', 'QVariant')
    requestedCanvasMenu = Signal('QVariant')
    overlayTextRequested = Signal(str, int)
    highlightToast = Signal(str)
    requestResize = Signal()
    dragStateChanged = Signal()

    panStateChanged = Signal()

    breathNeedChanged = Signal()

    edgePaintDataChanged = Signal()

    runtimeStateChanged = Signal()

    uiFontScaleChanged = Signal()

    def __init__(self, view):
        super().__init__()
        self._view = view
        self._zoom = 1.0
        self._panX = 0.0
        self._panY = 0.0
        self._theme = current_theme_name()
        self._gridEnabled = True
        self._gridStep = 20.0

        self._lowDetailThreshold = SCALE_BASE * 0.8
        self._engineLocked = False
        self._pending_edge = {}
        self._node_model = None
        self._edge_model = None
        self._group_model = None
        self._drag_active = False
        self._pan_active = False
        self._breath_need_count = 0
        self._uiFontScale = 1.0

    def set_models(self, node_model, edge_model, group_model):
        self._node_model = node_model
        self._edge_model = edge_model
        self._group_model = group_model

        try:
            if edge_model is not None:
                edge_model.rowsInserted.connect(self._emit_edge_model_changed)
                edge_model.rowsRemoved.connect(self._emit_edge_model_changed)
                edge_model.modelReset.connect(self._emit_edge_model_changed)
        except Exception:
            pass

    def _emit_edge_model_changed(self, *args, **kwargs):
        try:
            self.edgeModelChanged.emit()
        except Exception:
            pass

    def _emit_property(self, sig_name):
        try:
            sig = getattr(self, sig_name)
            sig.emit()
        except Exception:
            pass

    @Property(QObject, notify=nodeModelChanged)
    def nodeModel(self):
        return self._node_model

    @Property(QObject, notify=edgeModelChanged)
    def edgeModel(self):
        return self._edge_model

    @Property(QObject, notify=groupModelChanged)
    def groupModel(self):
        return self._group_model

    def _get_runtime_active(self):

        try:
            scene = getattr(self._view, '_scene', None)
            return bool(getattr(scene, '_engine_animation_active', False))
        except Exception:
            return False

    runtimeActive = Property(bool, _get_runtime_active, notify=runtimeStateChanged)

    @Slot(result='QVariant')
    def runtimeEdges(self):

        try:
            scene = getattr(self._view, '_scene', None)
            if scene is None:
                return []
            if not bool(getattr(scene, '_engine_animation_active', False)):
                return []
            plan_ids = {str(v) for v in (getattr(scene, '_running_plan_node_ids', None) or set())}
            if not plan_ids:
                return []
            edge_model = getattr(self._view, '_edge_model', None)
            if edge_model is None:
                return []
            out = []
            for edge in list(getattr(edge_model, '_items', []) or []):
                try:
                    sp = getattr(edge, 'start_port', None)
                    ep = getattr(edge, 'end_port', None)
                except Exception:
                    sp = ep = None
                if sp is None or ep is None:
                    continue
                try:
                    sp_nid = str(getattr(getattr(sp, 'node', None), 'node_id', "") or "")
                    ep_nid = str(getattr(getattr(ep, 'node', None), 'node_id', "") or "")
                except Exception:
                    sp_nid = ep_nid = ""
                if not ((sp_nid and sp_nid in plan_ids) or (ep_nid and ep_nid in plan_ids)):
                    continue
                try:
                    geom = edge_model._compute_edge_geometry(edge)
                except Exception:
                    geom = None
                if geom is None or not geom.get('visible', True):
                    continue
                out.append(_xf8f7(edge, geom))
            return out
        except Exception:
            return []

    def _get_zoom(self):
        return self._zoom

    def _set_zoom(self, value):
        try:
            v = float(value)
        except Exception:
            v = 1.0
        if abs(v - self._zoom) < 1e-9:
            return
        self._zoom = v

        self._emit_property('zoomChanged')
        self._emit_property('transformChanged')

    zoom = Property(float, _get_zoom, _set_zoom, notify=zoomChanged)

    def _get_panX(self):
        return self._panX

    def _set_panX(self, value):
        try:
            v = float(value)
        except Exception:
            v = 0.0
        if abs(v - self._panX) < 1e-9:
            return
        self._panX = v
        self._emit_property('transformChanged')

    panX = Property(float, _get_panX, _set_panX, notify=transformChanged)

    def _get_panY(self):
        return self._panY

    def _set_panY(self, value):
        try:
            v = float(value)
        except Exception:
            v = 0.0
        if abs(v - self._panY) < 1e-9:
            return
        self._panY = v
        self._emit_property('transformChanged')

    panY = Property(float, _get_panY, _set_panY, notify=transformChanged)

    def _get_theme(self):
        return self._theme

    def _set_theme(self, value):
        s = str(value or 'light')
        if s == self._theme:
            return
        self._theme = s
        self._emit_property('themeChanged')

    theme = Property(str, _get_theme, _set_theme, notify=themeChanged)

    def _get_grid_enabled(self):
        return bool(self._gridEnabled)

    def _set_grid_enabled(self, value):
        b = bool(value)
        if b == self._gridEnabled:
            return
        self._gridEnabled = b
        self._emit_property('gridChanged')

    gridEnabled = Property(bool, _get_grid_enabled, _set_grid_enabled, notify=gridChanged)

    def _get_low_detail_threshold(self):
        return float(self._lowDetailThreshold)

    def _set_low_detail_threshold(self, value):
        try:
            v = float(value)
        except Exception:
            v = SCALE_BASE * 0.8
        if abs(v - self._lowDetailThreshold) < 1e-9:
            return
        self._lowDetailThreshold = v
        self._emit_property('gridChanged')

    lowDetailThreshold = Property(float, _get_low_detail_threshold, _set_low_detail_threshold, notify=gridChanged)

    def _get_grid_step(self):
        return float(self._gridStep)

    def _set_grid_step(self, value):
        try:
            v = float(value)
        except Exception:
            v = 20.0
        if abs(v - self._gridStep) < 1e-9:
            return
        self._gridStep = v
        self._emit_property('gridChanged')

    gridStep = Property(float, _get_grid_step, _set_grid_step, notify=gridChanged)

    def _get_ui_font_scale(self):
        return float(self._uiFontScale)

    def _set_ui_font_scale(self, value):
        try:
            v = float(value)
        except Exception:
            v = 1.0
        if not (0.5 <= v <= 2.0):
            v = 1.0
        if abs(v - self._uiFontScale) < 1e-6:
            return
        self._uiFontScale = v
        self._emit_property('uiFontScaleChanged')

    uiFontScale = Property(float, _get_ui_font_scale, _set_ui_font_scale, notify=uiFontScaleChanged)

    def _get_engine_locked(self):
        return bool(self._engineLocked)

    def _set_engine_locked(self, value):
        b = bool(value)
        if b == self._engineLocked:
            return
        self._engineLocked = b
        self._emit_property('engineLockChanged')

    engineLocked = Property(bool, _get_engine_locked, _set_engine_locked, notify=engineLockChanged)

    def _get_pending_edge(self):
        return self._pending_edge

    def _set_pending_edge(self, value):
        if value is None:
            self._pending_edge = {}
        elif isinstance(value, dict):
            self._pending_edge = value
        else:
            return
        self._emit_property('pendingEdgeChanged')

    pendingEdge = Property('QVariant', _get_pending_edge, _set_pending_edge, notify=pendingEdgeChanged)

    def _get_drag_active(self):
        return bool(self._drag_active)

    def _set_drag_active(self, value):
        b = bool(value)
        if b == self._drag_active:
            return
        self._drag_active = b
        try:
            self.dragStateChanged.emit()
        except Exception:
            pass

    dragActive = Property(bool, _get_drag_active, _set_drag_active, notify=dragStateChanged)

    def _get_pan_active(self):
        return bool(self._pan_active)

    def _set_pan_active(self, value):
        b = bool(value)
        if b == self._pan_active:
            return
        self._pan_active = b
        try:
            self.panStateChanged.emit()
        except Exception:
            pass

    panActive = Property(bool, _get_pan_active, _set_pan_active, notify=panStateChanged)

    def _get_breath_need_count(self):
        return self._breath_need_count

    breathNeedCount = Property(int, _get_breath_need_count, notify=breathNeedChanged)

    @Slot()
    def addBreathNeed(self):

        try:
            self._breath_need_count += 1
            self.breathNeedChanged.emit()
        except Exception:
            pass

    @Slot()
    def removeBreathNeed(self):

        try:
            if self._breath_need_count > 0:
                self._breath_need_count -= 1
                self.breathNeedChanged.emit()
        except Exception:
            pass

    @Slot()
    def refresh(self):
        v = self._view
        if v is None:
            return
        try:
            v._do_full_refresh()
        except Exception:
            pass

    @Slot(float, float, float)
    def zoomAt(self, factor, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._apply_zoom_at(float(factor), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float, float)
    def wheelZoom(self, steps, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._apply_wheel_zoom(float(steps), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float)
    def beginPan(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._begin_pan(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float)
    def updatePan(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._update_pan(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot()
    def endPan(self):
        v = self._view
        if v is None:
            return
        try:
            v._end_pan()
        except Exception:
            pass

    @Slot(int, float, float)
    def beginNodeDrag(self, itemId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._begin_node_drag(int(itemId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, float, float)
    def updateNodeDrag(self, itemId, viewDx, viewDy):
        v = self._view
        if v is None:
            return
        try:
            v._update_node_drag(int(itemId), float(viewDx), float(viewDy))
        except Exception:
            pass

    @Slot(int)
    def endNodeDrag(self, itemId):
        v = self._view
        if v is None:
            return
        try:
            v._end_node_drag(int(itemId))
        except Exception:
            pass

    @Slot(int, float, float)
    def showNodeMenu(self, itemId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_node_menu(int(itemId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, int, float, float)
    def showMemberMenu(self, nodeId, memberIndex, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_member_menu(int(nodeId), int(memberIndex), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(str, float, float)
    def showGroupMenu(self, groupId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_group_menu(str(groupId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float)
    def showCanvasMenu(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_canvas_menu(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, str, int)
    def beginConnection(self, nodeId, portType, portIndex):
        v = self._view
        if v is None:
            return
        try:
            v._begin_connection(int(nodeId), str(portType), int(portIndex))
        except Exception:
            pass

    @Slot(float, float)
    def updateConnection(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._update_connection(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int)
    def finishConnection(self, targetNodeId):
        v = self._view
        if v is None:
            return
        try:
            v._finish_connection(int(targetNodeId))
        except Exception:
            pass

    @Slot(int, str, int)
    def clearPortEdges(self, nodeId, portType, portIndex):
        v = self._view
        if v is None:
            return
        try:
            v._clear_port_edges(int(nodeId), str(portType), int(portIndex))
        except Exception:
            pass

    @Slot(str, float, float, int)
    def selectAt(self, itemId, sceneX, sceneY, modifiers):
        v = self._view
        if v is None:
            return
        try:
            v._select_item_or_point(str(itemId), float(sceneX), float(sceneY), int(modifiers))
        except Exception:
            pass

    @Slot(float, float, float, float)
    def selectInRect(self, viewX1, viewY1, viewX2, viewY2):
        v = self._view
        if v is None:
            return
        try:
            v._select_in_rect(float(viewX1), float(viewY1), float(viewX2), float(viewY2))
        except Exception:
            pass

    @Slot(str)
    def toggleGroup(self, groupId):
        v = self._view
        if v is None:
            return
        try:
            v._toggle_group(str(groupId))
        except Exception:
            pass

    @Slot(str, float, float)
    def beginGroupDrag(self, groupId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._begin_group_drag(str(groupId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(str, float, float)
    def updateGroupDrag(self, groupId, viewDx, viewDy):
        v = self._view
        if v is None:
            return
        try:
            v._update_group_drag(str(groupId), float(viewDx), float(viewDy))
        except Exception:
            pass

    @Slot()
    def endGroupDrag(self):
        v = self._view
        if v is None:
            return
        try:
            v._end_group_drag()
        except Exception:
            pass

    @Slot(str, int, float, float)
    def resizeGroup(self, groupId, handleIndex, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._resize_group(str(groupId), int(handleIndex), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot()
    def deleteSelection(self):
        v = self._view
        if v is None:
            return
        try:
            v._delete_selection()
        except Exception:
            pass

    @Slot()
    def copySelection(self):
        v = self._view
        if v is None:
            return
        try:
            v._copy_selection()
        except Exception:
            pass

    @Slot()
    def pasteFromClipboard(self):
        v = self._view
        if v is None:
            return
        try:
            v._paste_from_clipboard()
        except Exception:
            pass

    @Slot()
    def selectAll(self):
        v = self._view
        if v is None:
            return
        try:
            v._select_all()
        except Exception:
            pass

    @Slot(float, float)
    def createGroup(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._create_group_at(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot()
    def ungroupSelected(self):
        v = self._view
        if v is None:
            return
        try:
            v._ungroup_selected()
        except Exception:
            pass

    @Slot(str)
    def keyAction(self, name):
        v = self._view
        if v is None:
            return
        try:
            v._key_action(str(name or ""))
        except Exception:
            pass

    @Slot(int, str, int)
    def cycleInfo(self, nodeId, key, step):
        v = self._view
        if v is None:
            return
        try:
            v._cycle_node_info(int(nodeId), str(key), int(step))
        except Exception:
            pass

    @Slot(int, 'QVariant', 'QVariant')
    def openNodeEditor(self, nodeId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._open_node_editor(int(nodeId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, int, 'QVariant', 'QVariant')
    def openMemberEditor(self, nodeId, memberIndex, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._open_member_editor(int(nodeId), int(memberIndex), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(str, int, 'QVariant', int)
    def notifyToast(self, text, duration, _unused, _unused2):
        try:
            self.highlightToast.emit(str(text or ""))
        except Exception:
            pass

    @Slot(str, result='QVariant')
    def allEdges(self, mode='all'):

        view = self._view
        if view is None:
            return []
        edge_model = getattr(view, '_edge_model', None)
        if edge_model is None:
            return []
        try:
            previews = getattr(view, '_node_preview_positions', None) or {}
        except Exception:
            previews = {}

        try:
            if getattr(view, '_node_drag_active_id', None) is not None:
                affected = list(getattr(view, '_node_drag_affected_edges', None) or [])
            elif getattr(view, '_group_drag_active_id', None) is not None:
                affected = list(getattr(view, '_group_drag_affected_edges', None) or [])
            else:
                affected = []
        except Exception:
            affected = []

        if mode == 'affected':

            out = []
            for edge in affected:
                try:
                    geom = edge_model._compute_edge_geometry(edge)
                    try:
                        edge._af_geom = geom
                    except Exception:
                        pass
                except Exception:
                    geom = None
                if geom is None or not geom.get('visible', True):
                    continue
                out.append(_xf8f7(edge, geom))
            return out

        if mode == 'static' and affected:
            affected_ids = set(id(e) for e in affected)
        else:
            affected_ids = None
        out = []
        try:
            items = list(getattr(edge_model, '_items', []) or [])
        except Exception:
            items = []
        for edge in items:
            if mode == 'top' and not self_connection(edge):

                continue
            if affected_ids is not None and id(edge) in affected_ids:

                continue
            geom = None
            try:
                if previews:

                    start_node = getattr(getattr(edge, 'start_port', None), 'node', None)
                    end_node = getattr(getattr(edge, 'end_port', None), 'node', None)
                    start_id = int(getattr(start_node, 'node_id', 0) or 0)
                    end_id = int(getattr(end_node, 'node_id', 0) or 0)
                    if start_id in previews or end_id in previews:
                        geom = edge_model._compute_edge_geometry(edge)
                        try:
                            edge._af_geom = geom
                        except Exception:
                            pass
                    else:
                        geom = getattr(edge, '_af_geom', None)
                else:
                    geom = getattr(edge, '_af_geom', None)
            except Exception:
                geom = None
            if geom is None:
                try:
                    geom = edge_model._compute_edge_geometry(edge)
                    try:
                        edge._af_geom = geom
                    except Exception:
                        pass
                except Exception:
                    continue
            if not geom.get('visible', True):
                continue
            out.append(_xf8f7(edge, geom))
        return out

class _CardDropFilter(QObject):
    def __init__(self, view):
        super().__init__(view)
        self._view = view

    def eventFilter(self, watched, event):
        try:
            t = event.type()
        except Exception:
            return False
        if t == QEvent.DragEnter:
            try:
                md = event.mimeData()
                if md is not None and md.hasFormat('application/x-af-spec'):
                    if self._view._drop_allowed():
                        event.acceptProposedAction()
                        self._view._drop_pulse_active = True
                    else:
                        try:
                            event.ignore()
                        except Exception:
                            pass
                    return True
            except Exception:
                pass
        if t == QEvent.DragMove:
            try:
                md = event.mimeData()
                if md is not None and md.hasFormat('application/x-af-spec'):
                    if self._view._drop_allowed():
                        event.acceptProposedAction()
                        return True
                    try:
                        event.ignore()
                    except Exception:
                        pass
                    return True
            except Exception:
                pass
        if t == QEvent.DragLeave:
            try:
                self._view._drop_pulse_active = False
            except Exception:
                pass
        if t == QEvent.Drop:
            try:
                md = event.mimeData()
                if md is not None and md.hasFormat('application/x-af-spec'):
                    self._view._drop_pulse_active = False
                    if not self._view._drop_allowed():
                        try:
                            event.ignore()
                        except Exception:
                            pass
                        return True
                    data = bytes(md.data('application/x-af-spec')).decode('utf-8', errors='ignore')
                    try:
                        pos = event.pos()
                    except Exception:
                        pos = None
                    self._view._handle_drop(data, pos)
                    event.acceptProposedAction()
                    return True
            except Exception:
                pass
        return False

class QuickGraphView(
    QQuickWidget, CanvasCamera, CanvasRefresh, CanvasOverlays, NodeDrag,
    GroupDrag, CanvasCommands, CanvasMenus, CanvasConnections,
):
    _toast_classes_inited = False

    _MERGE_HIGHLIGHT_INTERVAL = 0.04

    def __init__(self, scene):
        super().__init__()
        self._fusion = False
        self.port_panels = None
        self.fusion_dots = True
        self._scene = scene
        try:
            scene._quick_view = self
        except Exception:
            pass
        self._node_model = NodeListModel(scene, self)
        self._edge_model = EdgeListModel(scene, self)
        self._group_model = GroupListModel(scene, self)
        self._bridge = CanvasBridge(self)
        self._bridge.set_models(self._node_model, self._edge_model, self._group_model)

        self._zoom = SCALE_BASE
        self._panX = 0.0
        self._panY = 0.0
        self._transform = QTransform()
        self._on_scale_changed = None
        self._on_scale_changed = None

        self._low_detail_threshold = SCALE_BASE * 0.8
        self._sync_bridge_transform()
        self._box_rubber_band = None
        self._box_origin = None
        self._box_from_right = False
        self._box_start_scene = None
        self._suppress_next_context_menu = False
        self._drop_pulse_active = False
        self._drag_start_time = None
        self._log_lines = []
        self._log_max_lines = 200
        self._log_visible_lines = 4
        self._log_preferred_lines = 4
        self._overlay_enabled = False
        self._overlay_h = 100
        self._pan_active = False
        self._pan_last = None
        self._wheel_pending_steps = 0
        self._wheel_anchor_view_pos = None
        self._node_drag_active_id = None
        self._last_node_drag_delta = None
        self._node_preview_positions = {}
        self._drag_node_origins = {}

        self._drag_nodes = []
        self._merge_target_node = None

        self._drag_drop_target_group = None

        self._merge_highlight_last = 0.0
        self._group_drag_active_id = None
        self._group_resize_active_handle = -1
        self._drag_node_orig_pos = None
        self._drag_press_view_pos = None
        self._group_drag_orig_pos = None
        self._group_drag_press_view_pos = None
        self._group_drag_orig_press_pos = None

        self._group_preview_positions = {}
        self._group_drag_committed = False

        self._group_drag_affected_edges = []
        self._last_group_drag_delta = None
        self._connection_active = False
        self._connect_snap_port = None
        self._pending_start_port = None
        self._cycle_info_index = 0
        self._empty_overlay = None
        self._toast = None
        self._theme_poll_timer = None
        self._scene_poll_timer = None
        self._raf_timer = None
        self._ov_log = None
        self._ov_win = None
        self.overlay = None
        self._refresh_token = 0
        self._last_refresh_at = 0.0
        self._runtime_signature = None

        self._idle_ticks = 0
        self._last_refresh_token = 0

        self._hotkey_map = {}
        self.refresh_hotkeys()
        self._view_initialized = False
        self._rendering_prewarmed = False
        self._scene_dirty_callback = getattr(scene, '_dirty_callback', None)
        try:
            scene._dirty_callback = self._on_scene_dirty
            scene.selectionChanged.connect(self._on_scene_selection_changed)
        except Exception:
            pass
        self._setup_overlay()
        self._setup_empty_overlay()
        self._setup_toast()
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        try:
            self.setUpdateBehavior(QQuickWidget.NoPartialUpdate)
        except Exception:
            pass
        self._setup_qml()
        self._setup_timers()

        # 只看门狗: 每秒一次, 判断"上一拍是不是卡了很久", 卡了就重开场景节拍。
        # 这一条**不是诊断**, 是画布自己的保命逻辑 —— 主线程被别的活占住之后,
        # 场景节拍可能停在半路, 靠它把重绘拉回来。
        #
        # 2026-10: 卡顿取证埋点与 %TEMP% 里那份旧的卡顿记录**已按要求全部删除**
        # —— 现场问题已定位并解决, 软件不再在后台写任何诊断日志。
        try:
            self._perf_diag_timer = QTimer(self)
            self._perf_diag_timer.setInterval(1000)
            self._perf_diag_timer.timeout.connect(self._perf_diag_tick)
            self._perf_diag_timer.start()
            self._perf_last = None
        except Exception:
            pass
        self._drag_receiver = _CardDropFilter(self)
        try:
            qml_root = self.rootObject()
            if qml_root is not None:
                qml_root.installEventFilter(self._drag_receiver)
        except Exception:
            pass
        try:
            self.setAcceptDrops(True)
        except Exception:
            pass
        try:
            self.setFocusPolicy(Qt.StrongFocus)
        except Exception:
            pass
        try:
            self._scene_poll_timer = QTimer(self)
            self._scene_poll_timer.setInterval(50)
            self._scene_poll_timer.timeout.connect(self._scene_tick)
            self._scene_poll_timer.start()
        except Exception:
            pass
        try:
            self._theme_poll_timer = QTimer(self)
            self._theme_poll_timer.setInterval(800)
            self._theme_poll_timer.timeout.connect(self._refresh_theme_state)
            self._theme_poll_timer.start()
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._prewarm_rendering)
        except Exception:
            pass

    def _prewarm_rendering(self):
        if self._rendering_prewarmed:
            return
        self._rendering_prewarmed = True
        try:
            from mainapp.ui import _resolve_ui_font_family
            _resolve_ui_font_family()
        except Exception:
            pass
        for key in (
            'module_power', 'module_logic', 'module_record', 'module_image',
            'module_ocr', 'module_color', 'module_delay', 'module_system',
            'module_keyboard', 'module_mouse', 'module_composite', 'module_sequence',
            'module_change',
        ):
            try:
                self._node_model._icon_cache[key] = icon_source(key)
            except Exception:
                pass
        try:
            self._do_full_refresh()
            self.update()
        except Exception:
            pass

    def _setup_qml(self):
        qml_path = os.path.join(QML_DIR, 'Canvas.qml')
        try:
            ctx = self.rootContext()
            if ctx is not None:
                ctx.setContextProperty('canvasBridge', self._bridge)
        except Exception:
            pass
        try:
            self.setSource(_qml_url(qml_path))
        except Exception:
            pass

    def _setup_timers(self):
        try:
            self._raf_timer = QTimer(self)
            self._raf_timer.setSingleShot(True)
            self._raf_timer.setInterval(0)
            self._raf_timer.timeout.connect(self._do_raf_step)
        except Exception:
            pass

    def resetCachedContent(self):
        try:
            super().resetCachedContent()
        except Exception:
            pass
        try:
            self._refresh_theme_state()
        except Exception:
            pass

    def resizeEvent(self, event):
        try:
            super().resizeEvent(event)
        except Exception:
            pass
        try:
            if not self._view_initialized and self.width() > 0 and self.height() > 0:
                self._view_initialized = True
                self.resetTransform()
        except Exception:
            pass
        try:
            self.update_overlay_geometry()
        except Exception:
            pass
        try:
            if self._empty_overlay is not None and self._empty_overlay.isVisible():
                self._empty_overlay.setGeometry(self.rect())
        except Exception:
            pass

    def showEvent(self, event):
        try:
            super().showEvent(event)
        except Exception:
            pass
        try:
            self._do_full_refresh()
        except Exception:
            pass

    def keyPressEvent(self, event):
        try:
            scene = self._scene
            if scene is not None and bool(getattr(scene, 'engine_locked', False)):
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            from mainapp.script_engine.hotkeys import hotkeys_enabled
            if not hotkeys_enabled():
                try:
                    super().keyPressEvent(event)
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            action = self._match_hotkey(event)
            if action is not None:
                self._dispatch_hotkey_action(action, event)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            key = int(event.key())
            if key in (int(Qt.Key_Up), int(Qt.Key_Down), int(Qt.Key_Left), int(Qt.Key_Right)):
                step = 10.0 if self._event_has_shift(event) else 1.0
                dx = dy = 0.0
                if key == int(Qt.Key_Up):
                    dy = -step
                elif key == int(Qt.Key_Down):
                    dy = step
                elif key == int(Qt.Key_Left):
                    dx = -step
                elif key == int(Qt.Key_Right):
                    dx = step
                self._nudge_selection(dx, dy)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            super().keyPressEvent(event)
        except Exception:
            pass

    def dragEnterEvent(self, event):
        if not self._drop_allowed():
            try:
                event.ignore()
            except Exception:
                pass
            return
        try:
            md = event.mimeData()
            if md is not None and md.hasFormat('application/x-af-spec'):
                try:
                    event.acceptProposedAction()
                except Exception:
                    event.accept()
                self._drop_pulse_active = True
                return
        except Exception:
            pass
        try:
            super().dragEnterEvent(event)
        except Exception:
            pass

    def dragMoveEvent(self, event):
        if not self._drop_allowed():
            try:
                event.ignore()
            except Exception:
                pass
            return
        try:
            md = event.mimeData()
            if md is not None and md.hasFormat('application/x-af-spec'):
                try:
                    event.acceptProposedAction()
                except Exception:
                    event.accept()
                return
        except Exception:
            pass
        try:
            super().dragMoveEvent(event)
        except Exception:
            pass

    def dragLeaveEvent(self, event):
        try:
            self._drop_pulse_active = False
        except Exception:
            pass
        try:
            super().dragLeaveEvent(event)
        except Exception:
            pass

    def dropEvent(self, event):
        if not self._drop_allowed():
            try:
                event.ignore()
            except Exception:
                pass
            return
        try:
            md = event.mimeData()
            if md is not None and md.hasFormat('application/x-af-spec'):
                try:
                    data = bytes(md.data('application/x-af-spec')).decode('utf-8', errors='ignore')
                except Exception:
                    data = ""
                try:
                    pos = event.pos()
                except Exception:
                    pos = None
                self._handle_drop(data, pos)
                try:
                    event.acceptProposedAction()
                except Exception:
                    event.accept()
                self._drop_pulse_active = False
                return
        except Exception:
            pass
        try:
            super().dropEvent(event)
        except Exception:
            pass


def _qml_url(path):
    from PySide6.QtCore import QUrl
    return QUrl.fromLocalFile(path)

__all__ = [
    'CanvasBridge',
    'QuickGraphView',
]
