"""Pick visible QML connections and highlight their direct relationships."""
from PySide6.QtCore import QObject, QPointF, Qt, Slot, Signal, Property, QEvent
from PySide6.QtGui import QPainterPath, QPainterPathStroker
from PySide6.QtWidgets import QApplication, QWidget, QDialog


def port_label(port):
    node = port.node
    view = getattr(node.scene(), '_quick_view', None)
    label = port.name
    if view is not None:
        direction = 'inputs' if port.port_type == 'input' else 'outputs'
        values = view._node_model._role_value(node, direction)
        for item, (_, candidate) in zip(values, getattr(node, direction)):
            if candidate is port:
                label = item.get('label') or item.get('name') or label
                break
    return f'{node.card_id or node.node_id} · {label}'


def hit_edge(view, point):
    candidates = []
    tolerance = 6 / max(view._zoom, 0.01)
    for edge in reversed(view._scene.edges):
        geom = view._edge_model._compute_edge_geometry(edge)
        if not geom or not geom.get('visible', True):
            continue
        path = QPainterPath(QPointF(geom['startX'], geom['startY']))
        if geom.get('straight'):
            path.lineTo(geom['c1x'], geom['c1y'])
            path.lineTo(geom['c2x'], geom['c2y'])
            path.lineTo(geom['endX'], geom['endY'])
        else:
            path.cubicTo(geom['c1x'], geom['c1y'], geom['c2x'], geom['c2y'], geom['endX'], geom['endY'])
        if path.controlPointRect().adjusted(-tolerance, -tolerance, tolerance, tolerance).contains(point):
            candidates.append((edge, path))
    stroker = QPainterPathStroker()
    stroker.setCapStyle(Qt.RoundCap)
    for width in (2, 6, 12):
        stroker.setWidth(width / max(view._zoom, 0.01))
        for edge, path in candidates:
            if stroker.createStroke(path).contains(point):
                return edge
    return None


class ConnectionTools(QObject):
    stateChanged = Signal()

    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.port = None
        self.edge = None
        self._direction = False
        self._alt_combination = False
        self.focus_edges = set()
        app = QApplication.instance()
        app.installEventFilter(self)
        app.aboutToQuit.connect(self.detach)
        view.destroyed.connect(self.detach)

    @Slot()
    def detach(self):
        # A global filter can receive events while its QQuickWidget is being torn down.
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)

    @Property(bool, notify=stateChanged)
    def directionActive(self):
        return self._direction

    @Property(str, notify=stateChanged)
    def description(self):
        edges = self.view._scene.edges
        edge = self.edge if self.edge in edges else next((e for e in edges if e.isSelected()), None)
        if edge is None:
            return ''
        return port_label(edge.start_port) + '  →  ' + port_label(edge.end_port)

    @Slot(bool)
    def setDirection(self, active):
        if self._direction != active:
            self._direction = active
            self.refresh()

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind not in (QEvent.ApplicationDeactivate, QEvent.WindowDeactivate, QEvent.Hide,
                        QEvent.Close, QEvent.Show, QEvent.KeyPress, QEvent.KeyRelease):
            return False
        owner = self.view.window()
        if kind in (QEvent.ApplicationDeactivate, QEvent.WindowDeactivate, QEvent.Hide, QEvent.Close):
            if kind == QEvent.ApplicationDeactivate or watched in (owner, self.view, self.view.quickWindow()):
                self.setDirection(False)
                self._alt_combination = False
                self.cancelConnection()
        elif kind == QEvent.Show and isinstance(watched, QDialog) and watched.isModal():
            self.setDirection(False)
        elif kind in (QEvent.KeyPress, QEvent.KeyRelease):
            if kind == QEvent.KeyRelease and event.key() == Qt.Key_Alt and not event.isAutoRepeat():
                self._alt_combination = False
                self.setDirection(False)
            elif kind == QEvent.KeyPress and not event.isAutoRepeat():
                belongs = (watched in (self.view, self.view.quickWindow()) or
                           isinstance(watched, QWidget) and watched.window() is owner)
                if not belongs or QApplication.activeModalWidget() is not None:
                    return False
                if event.key() == Qt.Key_Escape and self.view._scene.pending_edge is not None:
                    self.cancelConnection()
                    return True
                modifiers = event.modifiers()
                if (event.key() == Qt.Key_Alt and not self._alt_combination
                        and not modifiers & (Qt.ControlModifier | Qt.ShiftModifier | Qt.MetaModifier)):
                    self.setDirection(True)
                elif self._direction:
                    self._alt_combination = True
                    self.setDirection(False)
        return False

    @Slot()
    def cancelConnection(self):
        view = self.view
        if view._scene.pending_edge is None and view._pending_start_port is None:
            return
        view._connect_snap_port = None
        view._finish_connection(-1)

    def refresh(self):
        view = self.view
        self.focus_edges = {e for e in view._scene.edges if e.isSelected() or self.highlights(e)}
        for row in range(len(view._node_model._ids)):
            view._node_model._emit_data_changed(row, role_names=['related', 'inputs', 'outputs'])
        view._refresh_edges()
        self.stateChanged.emit()

    def highlights(self, edge):
        if self.view._scene.engine_locked:
            return False
        if edge is self.edge:
            return True
        if self.port:
            nid, direction, index = self.port
            node = self.view._scene.nodes.get(nid)
            ports = getattr(node, 'inputs' if direction == 'input' else 'outputs', [])
            if 0 <= index < len(ports):
                return edge in ports[index][1].edges
        return False

    @Slot(str, str, int, bool)
    def hoverPort(self, node_id, direction, index, entered):
        try:
            port = (int(node_id), direction, index)
        except ValueError:
            return
        if direction not in ('input', 'output'):
            return
        previous = (self.port, self.edge)
        if entered and not self.view._scene.engine_locked:
            self.port, self.edge = port, None
        elif self.port == port:
            self.port = None
        if previous != (self.port, self.edge):
            self.refresh()

    @Slot(float, float)
    def hoverAt(self, x, y):
        edge = None if self.view._scene.engine_locked else hit_edge(self.view, QPointF(x, y))
        if self.edge is not edge or self.port is not None:
            self.edge, self.port = edge, None
            self.refresh()

    @Slot()
    def clearLine(self):
        if self.edge is not None:
            self.edge = None
            self.refresh()

    @Slot(str)
    def clearNode(self, node_id):
        if self.port and str(self.port[0]) == node_id:
            self.port = None
            self.refresh()


def install_editor():
    from mainapp import ui
    from mainapp.qml_canvas import quick_view as quick
    if getattr(quick.QuickGraphView, '_af_connection_interaction', False):
        return
    setup = quick.QuickGraphView._setup_qml
    select = quick.QuickGraphView._select_item_or_point
    delete = quick.QuickGraphView._delete_selection
    paint = quick._xf8f7
    role = quick.NodeListModel._role_value

    def setup_qml(self):
        self._af_connections = ConnectionTools(self)
        self.setMouseTracking(True)
        self.rootContext().setContextProperty('afConnectionTools', self._af_connections)
        self._scene.selectionChanged.connect(self._af_connections.refresh)
        setup(self)

    def select_item(self, item_id, x, y, modifiers):
        if not str(item_id or '').strip():
            point = QPointF(x, y)
            # Node bodies/ports keep their existing click behavior.
            over_node = False
            for candidate in self._scene.items(point):
                while candidate is not None:
                    if isinstance(candidate, ui.NodeItem):
                        over_node = True
                        break
                    candidate = candidate.parentItem()
                if over_node:
                    break
            edge = None if over_node else hit_edge(self, point)
            if edge is not None:
                additive = int(modifiers) & int((Qt.ControlModifier | Qt.ShiftModifier).value)
                if not additive:
                    self._scene.clearSelection()
                edge.setSelected(not edge.isSelected() if additive else True)
                self._refresh_edges()
                self.update_mouse_status()
                return
        select(self, item_id, x, y, modifiers)

    def delete_selection(self):
        if self._scene.engine_locked:
            return
        selected = self._scene.selectedItems()
        if selected and all(isinstance(item, ui.EdgeItem) for item in selected):
            for edge in selected:
                self._scene.delete_edge(edge)
            self._af_connections.clearLine()
            self._request_full_refresh()
            return
        delete(self)

    def paint_edge(edge, geometry):
        data = paint(edge, geometry)
        scene = edge.scene()
        view = getattr(scene, '_quick_view', None)
        tools = getattr(view, '_af_connections', None)
        data['sourceLabel'] = port_label(edge.start_port)
        data['targetLabel'] = port_label(edge.end_port)
        data['sourceHidden'] = not edge.start_port.node.isVisible()
        data['targetHidden'] = not edge.end_port.node.isVisible()
        data['sourceColor'] = ui._semantic_color(edge.start_port.name).name() if ui._semantic_color(edge.start_port.name) else data['color']
        data['targetColor'] = ui._semantic_color(edge.end_port.name).name() if ui._semantic_color(edge.end_port.name) else data['color']
        if edge.isSelected():
            data['color'] = ui.current_theme().selection_border.name()
            data['emphasis'] = True
        elif tools and tools.highlights(edge):
            data['color'] = '#22d3ee' if ui.current_theme().name == 'dark' else '#0891b2'
            data['emphasis'] = True
        data['traceFocus'] = bool(data.get('emphasis'))
        return data

    def node_role(self, node, name):
        tools = getattr(self._view, '_af_connections', None)
        value = role(self, node, name)
        if name in ('inputs', 'outputs') and tools:
            ports = getattr(node, name)
            return [dict(item, trace=bool(port.edges) and (tools.directionActive or any(e in tools.focus_edges for e in port.edges)))
                    for item, (_, port) in zip(value, ports)]
        if name == 'related' and tools and not self._scene.engine_locked:
            edge = tools.edge
            if edge in self._scene.edges and node in (edge.start_port.node, edge.end_port.node):
                return True
        return value

    quick.QuickGraphView._setup_qml = setup_qml
    quick.QuickGraphView._select_item_or_point = select_item
    quick.QuickGraphView._delete_selection = delete_selection
    quick._xf8f7 = paint_edge
    quick.NodeListModel._role_value = node_role
    quick.QuickGraphView._af_connection_interaction = True
