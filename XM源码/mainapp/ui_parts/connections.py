"""旧画布的边、端口和流动标记。"""
from PySide6.QtCore import QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QCursor, QPainter, QPainterPath, QPainterPathStroker, QPen
from PySide6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsPathItem
from mainapp.zujian.lang_table import t as L
from .catalog import _extra_flow, _semantic_color
from .theme import _afd, current_theme


class EdgeItem(QGraphicsPathItem):
    __module__ = "mainapp.ui"
    HANDLE_SCALE = 1.15
    HANDLE_MIN = 70.0
    HANDLE_MAX = 200.0

    def __init__(self, start_port, end_port=None):
        super().__init__()
        self.setZValue(-2)
        self.start_port = start_port
        self.end_port = end_port
        self.branch_index = 0
        self._shape_cache = None

        self.params = {}

        self._cached_path_length = 0.0

        self._port_pos_override = {}

        self._runtime_highlight = False
        self.traversal_particles = []
        self.flow_particles = []
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, False)
        self.setVisible(True)
        self.update_path()

    def _port_dir_sign(self, port, default_sign: float):
        t = getattr(port, _afd('QLzkFks+hPET'), None)
        if t == _afd('X6biEmE+'):
            return 1.0
        if t == _afd('Wb3mF2A='):
            return -1.0
        return float(default_sign)

    def _build_comfyui_path(self, p1: QPointF, p2: QPointF, start_dir_sign: float, end_dir_sign: float):
        dx = float(p2.x() - p1.x())
        dy = float(p2.y() - p1.y())
        abs_dx = abs(dx)
        def clamp(v, lo, hi):
            if v < lo:
                return lo
            if v > hi:
                return hi
            return v

        signed_forward = dx * float(start_dir_sign)
        band = 90.0
        t = clamp((band - signed_forward) / (2.0 * band), 0.0, 1.0)
        t = t * t * (3.0 - 2.0 * t)

        base_fwd = clamp(abs_dx * 0.5, 65.0, 220.0)
        base_rev = clamp(abs_dx * 0.32, 70.0, 145.0)
        base = base_fwd * (1.0 - t) + base_rev * t
        extra = (14.0 + clamp(abs_dx * 0.05, 0.0, 18.0)) * t
        handle = clamp((base + extra) * float(self.HANDLE_SCALE), float(self.HANDLE_MIN), float(self.HANDLE_MAX))

        tilt = dy * 0.18
        tilt = clamp(tilt, -42.0, 42.0)
        c1 = QPointF(p1.x() + start_dir_sign * handle, p1.y() + tilt)
        c2 = QPointF(p2.x() + end_dir_sign * handle, p2.y() - tilt)

        if signed_forward < -60.0 and abs(dy) < 40.0:
            c1 = QPointF(c1.x(), c1.y() - 5.0)
            c2 = QPointF(c2.x(), c2.y() - 5.0)
        path = QPainterPath()
        path.moveTo(p1)
        path.cubicTo(c1, c2, p2)
        return path

    def _build_straight_path(self, p1: QPointF, p2: QPointF, start_dir_sign: float, end_dir_sign: float):
        grid_step = 20.0
        try:
            sc = self.scene()
            if sc is not None:
                grid_step = float(getattr(sc, _afd('V6H/Bks5ieQG'), 20) or 20)
        except Exception:
            grid_step = 20.0
        handle = max(3.0, grid_step * 0.45)
        dy = float(p2.y() - p1.y())
        h1 = QPointF(p1.x() + start_dir_sign * handle, p1.y())
        h2 = QPointF(p2.x() + end_dir_sign * handle, p2.y())

        if (p2.x() - p1.x()) * start_dir_sign < -40.0 and abs(dy) < 40.0:
            h1 = QPointF(h1.x(), h1.y() - 5.0)
            h2 = QPointF(h2.x(), h2.y() - 5.0)
        path = QPainterPath()
        path.moveTo(p1)
        path.lineTo(h1)
        path.lineTo(h2)
        path.lineTo(p2)
        return path

    def _build_path(self, p1: QPointF, p2: QPointF, start_dir_sign: float, end_dir_sign: float):
        use_straight = False
        try:
            use_straight = bool(getattr(self.scene(), _afd('VbfxB0s5ifMXe4LMbg=='), False))
        except Exception:
            use_straight = False
        if use_straight:
            return self._build_straight_path(p1, p2, start_dir_sign, end_dir_sign)
        return self._build_comfyui_path(p1, p2, start_dir_sign, end_dir_sign)

    def set_end_port(self, end_port):
        self.end_port = end_port
        self.update_path()

    def set_runtime_highlight(self, on: bool) -> None:

        return

    def mouseDoubleClickEvent(self, event):

        try:
            ep = getattr(self, _afd('Vb3yPWQlj/U='), None)
            sp = getattr(self, _afd('Q6f3EGAVje4EZg=='), None)
            if ep is not None and sp is not None and str(getattr(ep, _afd('XrL7Bw=='), "") or "") == _afd('1W08hZrl'):
                if _extra_flow(getattr(sp, 'name', '')) or str(getattr(sp, _afd('XrL7Bw=='), "") or "") in {_afd('1VQsh5vp'), _afd('1n41h5zT'), _afd('2GcJh5zT'), "超时", "采集失败"}:
                    scene = self.scene()
                    if scene is not None and hasattr(scene, _afd('b7zmB3oVke4ZYrrXf4Fe4ZYkgg==')):
                        try:
                            event.accept()
                        except Exception:
                            pass

                        from PySide6.QtCore import QTimer
                        QTimer.singleShot(0, lambda: scene._open_loop_settings(self, is_new=False))
                        return
        except Exception:
            pass
        super().mouseDoubleClickEvent(event)

    def push_traversal_particle(self, duration: float = 1.0) -> None:

        return

    def set_branch_index(self, idx):
        self.branch_index = max(1, int(idx))
        try:
            if self.end_port and hasattr(self.end_port, _afd('XrzyBw==')):
                self.end_port.node.update_branch_from_input()
        except Exception:
            pass

    def is_return_edge(self):
        return False

    def _effective_port_pos(self, port):

        if port is None:
            return None
        fn = None
        try:
            fn = self._port_pos_override.get(port)
        except Exception:
            fn = None
        if fn is not None:
            try:
                p = fn(port)
                if p is not None:
                    return QPointF(p)
            except Exception:
                pass
        try:
            return port.scenePos()
        except Exception:
            return None

    def set_port_pos_override(self, port, fn):

        try:
            if fn is None:
                self._port_pos_override.pop(port, None)
            else:
                self._port_pos_override[port] = fn
        except Exception:
            pass
        try:
            print(f"[EdgeItem.set_port_pos_override] edge={id(self)} port={port.name if port else None} "
                  f"fn_set={fn is not None}")
        except Exception:
            pass
        self.update_path()

    def update_path(self):
        if self.start_port is None:
            return
        p1 = self._effective_port_pos(self.start_port)
        p2 = self._effective_port_pos(self.end_port) if self.end_port else p1
        if p1 is None:
            return
        if p2 is None:
            p2 = p1
        start_dir_sign = self._port_dir_sign(self.start_port, 1.0)
        if self.end_port is not None:
            end_dir_sign = self._port_dir_sign(self.end_port, -start_dir_sign)
        else:
            end_dir_sign = -start_dir_sign
        if start_dir_sign == end_dir_sign:
            end_dir_sign = -start_dir_sign
        try:
            self.prepareGeometryChange()
        except Exception:
            pass
        new_path = self._build_path(p1, p2, start_dir_sign, end_dir_sign)
        self.setPath(new_path)
        self._shape_cache = None
        try:
            self._cached_path_length = float(new_path.length())
        except Exception:
            self._cached_path_length = 0.0

    def update_path_to(self, p2):
        if self.start_port is None:
            return
        p1 = self._effective_port_pos(self.start_port)
        if p1 is None:
            return
        start_dir_sign = self._port_dir_sign(self.start_port, 1.0)
        end_dir_sign = -start_dir_sign
        try:
            self.prepareGeometryChange()
        except Exception:
            pass
        new_path = self._build_path(p1, p2, start_dir_sign, end_dir_sign)
        self.setPath(new_path)
        self._shape_cache = None
        try:
            self._cached_path_length = float(new_path.length())
        except Exception:
            self._cached_path_length = 0.0

    def paint(self, painter, option, widget):
        if self.start_port is None:
            return
        path = self.path()
        if path is None or path.isEmpty():
            return

        base = None
        try:
            base = _semantic_color(getattr(self.start_port, _afd('XrL7Bw=='), None))
        except Exception:
            base = None
        if base is None:
            base = QColor(current_theme().selection_border)
        else:
            base = QColor(base)

        try:
            low_detail = bool(getattr(self.scene(), _afd('XLzhPXAvieAffg=='), False))
        except Exception:
            low_detail = False

        w = 1.0 if low_detail else 1.2

        main = QColor(base)
        main.setAlpha(220 if low_detail else 235)

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        pen_main = QPen(main, w)
        pen_main.setJoinStyle(Qt.RoundJoin)
        pen_main.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_main)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        if self.end_port is None:
            end_pt = path.pointAtPercent(1.0)
            r = 3.0
            painter.setPen(QPen(main, 1.0))
            painter.setBrush(QBrush(main))
            painter.drawEllipse(QRectF(end_pt.x() - r, end_pt.y() - r, r * 2.0, r * 2.0))

        painter.restore()

    def hoverEnterEvent(self, event):
        s = self.scene()
        if getattr(s, _afd('WaDJEnUkk+gYdQ=='), False) or getattr(s, _afd('XLzhPXAvieAffg=='), False):
            return
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        super().hoverLeaveEvent(event)

    def itemChange(self, change, value):
        return super().itemChange(change, value)

    def shape(self):
        path = self.path()
        if path is None or path.isEmpty():
            return QPainterPath()
        try:
            key = (path.elementCount(), int(self.isSelected()))
            if self._shape_cache is not None and isinstance(self._shape_cache, tuple) and self._shape_cache[0] == key:
                return QPainterPath(self._shape_cache[1])
        except Exception:
            key = None
        w = 10.0
        if self.isSelected():
            w = 13.0
        stroker = QPainterPathStroker()
        stroker.setWidth(w)
        stroker.setCapStyle(Qt.RoundCap)
        stroker.setJoinStyle(Qt.RoundJoin)
        shp = stroker.createStroke(path)
        try:
            self._shape_cache = (key, QPainterPath(shp))
        except Exception:
            self._shape_cache = None
        return shp

class PortItem(QGraphicsEllipseItem):
    __module__ = "mainapp.ui"

    def __init__(self, node, name, port_type):
        super().__init__(-3, -3, 6, 6)
        self.node = node
        self.name = name
        self.port_type = port_type
        self.edges = []
        self.branch_id = None
        self.hovered = False
        self.pulse_active = False
        self.pulse_phase = 0.0
        self._has_return_connection_flag = False
        self._has_connection_flag = False
        self._color_base = None
        self._brush_fill = None
        self._brush_disconnected = None
        self._brush_return = QBrush(QColor(255, 0, 0))
        self._pen_idle = None
        self._pen_fill = None
        self._pen_theme = None
        self._connect_hover = False
        self._setup_visuals()
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemSendsScenePositionChanges, True)
        self._apply_visual_state()

    def _setup_visuals(self):
        t = current_theme()
        base = _semantic_color(self.name)
        if base is None:
            if self.port_type == _afd('Wb3mF2A='):
                base = QColor(t.input_port_fill)
            else:
                base = QColor(t.output_port_fill)
        base_c = QColor(base)
        self._color_base = base_c
        self._brush_fill = QBrush(base_c)
        self._brush_disconnected = QBrush(Qt.NoBrush)
        self._pen_idle = QPen(base_c, 1.4)
        self._pen_fill = QPen(base_c, 1.4)
        self._pen_theme = t.name
        self.setBrush(self._brush_disconnected)
        self.setPen(self._pen_idle)

    def _apply_visual_state(self):
        try:
            connected = bool(self.edges)
        except Exception:
            connected = False
        if connected != self._has_connection_flag:
            self._has_connection_flag = connected

        if self._has_return_connection_flag:
            desired_brush = self._brush_return
            desired_pen = self._pen_fill or self._pen_idle
        elif self.hovered and self._has_connection_flag:
            desired_brush = self._brush_disconnected
            desired_pen = self._pen_idle
        elif self.hovered or self._connect_hover or self._has_connection_flag:
            desired_brush = self._brush_fill
            desired_pen = self._pen_fill or self._pen_idle
        else:
            desired_brush = self._brush_disconnected
            desired_pen = self._pen_idle
        try:
            if self.brush() != desired_brush:
                self.setBrush(desired_brush)
        except Exception:
            self.setBrush(desired_brush)
        try:
            if self.pen() != desired_pen:
                self.setPen(desired_pen)
        except Exception:
            pass

    def recalc_connection_state(self):
        self._apply_visual_state()
        self.update()

    def recalc_return_connection(self):
        has = False
        if has != self._has_return_connection_flag:
            self._has_return_connection_flag = has
            self._apply_visual_state()
            self.update()
        return has

    def hoverEnterEvent(self, event):
        if getattr(self.scene(), _afd('WaDJEnUkk+gYdQ=='), False) or getattr(self.scene(), _afd('XLzhPXAvieAffg=='), False):
            return
        self.hovered = True
        try:

            if hasattr(self.node, _afd('b7fzEWA4kvgpc4vKdapa54g2gQ==')):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        try:
            s = self.scene()
            if s is not None and hasattr(s, _afd('b7v5FHE4mOUpYorWboY=')):
                s._hovered_ports.add(self)
            if s is not None and hasattr(s, _afd('Vb3lF2YvouAYe4j7bpxH7Yo=')):
                s.ensure_anim_timer()
        except Exception:
            pass
        self._apply_visual_state()
        self.update()

    def hoverLeaveEvent(self, event):
        self.hovered = False
        try:
            s = self.scene()
            if s is not None and hasattr(s, _afd('b7v5FHE4mOUpYorWboY=')):
                s._hovered_ports.discard(self)
        except Exception:
            pass
        self._apply_visual_state()
        self.update()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemScenePositionHasChanged:
            for e in self.edges:
                e.update_path()
        return super().itemChange(change, value)

    def paint(self, painter, option, widget):
        t = current_theme()
        if self._pen_theme != t.name:
            self._setup_visuals()
            self._apply_visual_state()
        super().paint(painter, option, widget)

    def contextMenuEvent(self, event):

        scene = self.scene()
        try:
            if scene is not None and bool(getattr(scene, _afd('Vb3xC3ovou0ZcY7Bfg=='), False)):
                try:
                    event.accept()
                except Exception:
                    pass
                try:
                    vw = None
                    try:
                        if hasattr(scene, _afd('RrrzFWc=')):
                            vw = scene.views()[0] if scene.views() else None
                    except Exception:
                        vw = None
                    if vw is not None and hasattr(vw, _afd('Q7v5FUs+kuAFZg==')):
                        vw.show_toast(L(_afd('U6XJEGEkk+gYdbrIdZZB7Zw=')), duration=1500)
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            if str(getattr(self, _afd('XrL7Bw=='), "") or "") == _afd('1W08hZrl'):
                from PySide6.QtWidgets import QMenu
                m = QMenu()
                act = QAction(L(_afd('XLz5Eks+lPUadw==')), m)
                act.triggered.connect(
                    lambda *_: QTimer.singleShot(
                        0, lambda: scene._open_loop_settings(None, is_new=False, node=self.node)))
                m.addAction(act)
                m.exec(QCursor.pos())
                event.accept()
                return
        except Exception:
            pass
        if hasattr(scene, _afd('Q7b6B3c+lPcTTYbIf5RY14gsg8kcf5MNVaA=')):
            scene.selective_clear_port_edges(self)
        elif hasattr(scene, _afd('U7/zA2YVje4EZrrBfpJP+w==')):
            scene.clear_port_edges(self)
        event.accept()

    def shape(self):
        if self.port_type == _afd('Wb3mF2A='):
            path = QPainterPath()
            path.addEllipse(QRectF(-6, -6, 12, 12))
            return path
        return super().shape()

class FlowMarquee:

    __module__ = "mainapp.ui"

    def __init__(self, scene: _afd('d6H3EnwZnuQYdw==')) -> None:
        self.scene = scene
        self._active = False

    def start(self) -> bool:
        self._active = True
        return True

    def stop(self) -> None:
        self._active = False
        try:
            for e in list(getattr(self.scene, _afd('VbfxB2c='), []) or []):
                try:
                    e.flow_particles = []
                except Exception:
                    pass
                try:
                    e.traversal_particles = []
                except Exception:
                    pass
                try:
                    e.update()
                except Exception:
                    pass
            for n in list((getattr(self.scene, _afd('XrzyB2c='), {}) or {}).values()):
                try:
                    n.perimeter_particles = []
                except Exception:
                    pass
                try:
                    n.update()
                except Exception:
                    pass
        except Exception:
            pass

    def tick(self) -> None:

        return

    def is_active(self) -> bool:
        return bool(self._active)
