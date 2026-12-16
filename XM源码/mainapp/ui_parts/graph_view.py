"""经典画布视图、拖放和快捷键。"""
try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
except Exception:
    QOpenGLWidget = None
import time
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, QTimer, Qt
from PySide6.QtGui import QAction, QCursor, QFont, QPainter, QSurfaceFormat, QTextOption, QWheelEvent
from PySide6.QtWidgets import (
    QFrame, QGraphicsView, QHBoxLayout, QLabel, QMenu, QPlainTextEdit, QSizePolicy, QWidget,
)
from mainapp.group_frame import GroupFrameItem
from mainapp.zujian.lang_table import t as L
from .connections import EdgeItem, PortItem
from .node_item import NodeItem
from .overlays import CanvasRubberBand, NoScriptOverlay, ToastNotification
from .theme import _afd, _xcf31


class GraphView(QGraphicsView):
    __module__ = "mainapp.ui"

    def __init__(self, scene):
        super().__init__(scene)
        try:
            if QOpenGLWidget is not None:
                glw = QOpenGLWidget()
                try:
                    fmt = QSurfaceFormat()
                    fmt.setSamples(8)
                    glw.setFormat(fmt)
                except Exception:
                    pass
                self.setViewport(glw)
        except Exception:
            pass
        try:
            self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform | QPainter.HighQualityAntialiasing)
        except Exception:
            self.setRenderHint(QPainter.Antialiasing)
        self.setViewportUpdateMode(QGraphicsView.MinimalViewportUpdate)
        try:
            self.setOptimizationFlags(
                QGraphicsView.DontSavePainterState |
                QGraphicsView.DontAdjustForAntialiasing
            )
        except Exception:
            pass
        self.setCacheMode(QGraphicsView.CacheBackground)
        self.setTransformationAnchor(QGraphicsView.AnchorViewCenter)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAcceptDrops(True)
        self._drag_start_time = None
        self.pan = False
        self.last_mouse = None
        self._box_rubber_band = None
        self._box_origin = None
        self._box_from_right = False
        self._box_start_scene = None
        self._box_press_global = None

        self._suppress_next_context_menu = False
        self._overlay_enabled = False
        self.overlay = QWidget(self.viewport())
        self.overlay.setObjectName(_afd('crziFnsnsvcTYInFYw=='))
        self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        ov_layout = QHBoxLayout()
        ov_layout.setContentsMargins(10, 10, 10, 8)
        ov_layout.setSpacing(9)
        self.ov_win = QLabel(self._ui_text(_afd('Q6f3FmE5ovYffIHLbapI540tlQ==')))
        self.ov_win.setObjectName(_afd('f6XzEHgrhM0XcIDI'))
        self.ov_log = QPlainTextEdit()
        self.ov_log.setObjectName(_afd('f6XzEHgrhM0ZdQ=='))
        self.ov_log.setReadOnly(True)
        self.ov_log.setMaximumBlockCount(200)
        self.ov_log.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ov_log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ov_log.setFrameShape(QFrame.NoFrame)
        try:
            self.ov_log.document().setDocumentMargin(2)
        except Exception:
            pass
        try:
            self.ov_log.setWordWrapMode(QTextOption.NoWrap)
        except Exception:
            pass
        self.drop_pulse_active = False
        self.ov_log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._log_lines = []
        self._log_max_lines = 200
        self._log_visible_lines = 4
        self._log_preferred_lines = 4
        f = QFont()
        f.setPointSize(9)
        self.ov_win.setFont(f)
        self.ov_log.setFont(f)
        ov_layout.addWidget(self.ov_win, 0, Qt.AlignLeft | Qt.AlignVCenter)
        ov_layout.addStretch(1)
        ov_layout.addWidget(self.ov_log, 1, Qt.AlignRight | Qt.AlignVCenter)
        self.overlay.setLayout(ov_layout)
        self._overlay_h = 100
        self.update_overlay_geometry()
        try:
            self.overlay.raise_()
        except Exception:
            pass
        try:
            self.overlay.hide()
        except Exception:
            pass
        self.scene().selectionChanged.connect(self.update_mouse_status)
        self._connect_snap_port = None
        self._low_detail_threshold = 0.80
        self._pan_low_detail_active = False
        self._on_scale_changed = None
        self._wheel_pending_steps = 0
        self._wheel_anchor_view_pos = None
        self._wheel_zoom_timer = QTimer(self)
        self._wheel_zoom_timer.setSingleShot(True)
        self._wheel_zoom_timer.setInterval(16)
        self._wheel_zoom_timer.timeout.connect(self._apply_pending_wheel_zoom)
        self._wheel_finalize_timer = QTimer(self)
        self._wheel_finalize_timer.setSingleShot(True)
        self._wheel_finalize_timer.setInterval(90)
        self._wheel_finalize_timer.timeout.connect(self._finalize_wheel_zoom)
        try:
            QTimer.singleShot(0, self._sync_low_detail_mode)
        except Exception:
            pass

        self._empty_overlay = NoScriptOverlay(self)
        self._empty_overlay.setVisible(False)

        self._toast = None

    def _sync_low_detail_mode(self):
        try:
            scale = self._current_view_scale()
        except Exception:
            scale = 1.0
        try:
            on = bool(float(scale) < float(self._low_detail_threshold))
        except Exception:
            on = False
        try:
            s = self.scene()
            if s is not None and hasattr(s, _afd('Q7biPXglit4Sd5HFc5k=')):
                s.set_low_detail(on)
        except Exception:
            pass
        try:
            self._notify_scale_changed()
        except Exception:
            pass

    def _notify_scale_changed(self):
        cb = getattr(self, _afd('b7z4PWcpnO0TTYbMe5tN7Zw='), None)
        if cb is None:
            return
        try:
            scale = float(self._current_view_scale())
        except Exception:
            scale = 1.0
        cb(scale)

    def _current_view_scale(self):
        try:
            return float(self.transform().m11())
        except Exception:
            return 1.0

    def _apply_pending_wheel_zoom(self):
        try:
            steps = int(getattr(self, _afd('b6T+B3EmovETfIHNdJJ1+4wmgc4='), 0) or 0)
        except Exception:
            steps = 0
        try:
            self._wheel_pending_steps = 0
        except Exception:
            pass
        if steps == 0:
            return
        try:
            cur = float(self._current_view_scale())
        except Exception:
            cur = 1.0
        if cur <= 0:
            cur = 1.0
        step_scale = 0.05

        snapped = round(cur / step_scale) * step_scale
        want = snapped + float(steps) * float(step_scale)
        want = max(0.05, min(10.00, want))
        apply_factor = float(want) / float(cur)
        if abs(apply_factor - 1.0) > 1e-6:
            ap = None
            try:
                posf = getattr(self, _afd('b6T+B3EmouAYcY3LaKpc4Z00rs0saQ=='), None)
                if posf is not None:
                    ap = posf.toPoint()
            except Exception:
                ap = None
            if ap is None:
                try:
                    ap = self.viewport().rect().center()
                except Exception:
                    ap = QPoint(0, 0)
            try:
                if not self.viewport().rect().contains(ap):
                    ap = self.viewport().rect().center()
            except Exception:
                pass
            before = self.mapToScene(ap)
            self.scale(apply_factor, apply_factor)
            after = self.mapToScene(ap)
            try:
                delta = after - before
                self.translate(delta.x(), delta.y())
            except Exception:
                pass
        try:
            self._sync_low_detail_mode()
        except Exception:
            pass
        try:
            more = int(getattr(self, _afd('b6T+B3EmovETfIHNdJJ1+4wmgc4='), 0) or 0)
        except Exception:
            more = 0
        if more != 0:
            try:
                if not self._wheel_zoom_timer.isActive():
                    self._wheel_zoom_timer.start()
            except Exception:
                pass

    def _finalize_wheel_zoom(self):
        try:
            self._apply_pending_wheel_zoom()
        except Exception:
            pass
        try:
            self._sync_low_detail_mode()
        except Exception:
            pass

    def _snap_radius_scene(self):
        scale = self._current_view_scale()
        if scale <= 0:
            scale = 1.0
        return 14.0 / scale

    def _set_connect_snap_port(self, port):
        if port is self._connect_snap_port:
            return
        if self._connect_snap_port is not None:
            try:
                self._connect_snap_port.pulse_active = False
                self._connect_snap_port._connect_hover = False
                self._connect_snap_port._apply_visual_state()
                self._connect_snap_port.update()
            except Exception:
                pass
        self._connect_snap_port = port
        if self._connect_snap_port is not None:
            try:
                self._connect_snap_port.pulse_active = True
                self._connect_snap_port._connect_hover = True
                self._connect_snap_port._apply_visual_state()
                self._connect_snap_port.update()
                s = self.scene()
                if s is not None and hasattr(s, _afd('Vb3lF2YvouAYe4j7bpxH7Yo=')):
                    s.ensure_anim_timer()
            except Exception:
                pass

    def _clear_connect_snap_port(self):
        self._set_connect_snap_port(None)

    def _pick_connect_snap_port(self, scene_pos):
        scene = self.scene()
        sp = getattr(scene, _afd('QLb4Bn0kmt4FZoTWbqpa54o3'), None)
        if sp is None:
            return None
        radius = self._snap_radius_scene()
        nearest = None
        nd = 1e18
        try:
            cands = scene.iter_input_ports_near(scene_pos, radius)
        except Exception:
            cands = None
        if cands is None:
            try:
                cands = []
                for node in scene.nodes.values():
                    for _, p in node.inputs:
                        cands.append(p)
            except Exception:
                cands = []
        for p in cands:
            ok, _reason = scene._can_connect_ports(sp, p)
            if not ok:
                continue
            pp = p.scenePos()
            dx = pp.x() - scene_pos.x()
            dy = pp.y() - scene_pos.y()
            d = (dx * dx + dy * dy) ** 0.5
            if d <= radius and d < nd:
                nd = d
                nearest = p
        return nearest

    def append_mouse_log(self, msg):
        self._log_lines.append(msg)
        if len(self._log_lines) > self._log_max_lines:
            self._log_lines = self._log_lines[-self._log_max_lines:]
        if not self._overlay_enabled:
            return
        self.ov_log.setPlainText(_afd('Og==').join(self._log_lines[-self._log_visible_lines:]))

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        try:
            steps = int(delta / 120)
        except Exception:
            steps = 0
        if steps == 0:
            if delta > 0:
                steps = 1
            elif delta < 0:
                steps = -1
        if steps != 0:
            try:
                self._wheel_anchor_view_pos = event.position()
            except Exception:
                self._wheel_anchor_view_pos = None
            try:
                self._wheel_pending_steps = int(getattr(self, _afd('b6T+B3EmovETfIHNdJJ1+4wmgc4='), 0) or 0) + int(steps)
            except Exception:
                try:
                    self._wheel_pending_steps = int(steps)
                except Exception:
                    self._wheel_pending_steps = 0
            try:
                if not self._wheel_zoom_timer.isActive():
                    self._wheel_zoom_timer.start()
            except Exception:
                pass
            try:
                self._wheel_finalize_timer.start()
            except Exception:
                pass
        try:
            event.accept()
        except Exception:
            pass

    def mousePressEvent(self, event):
        try:
            scene = self.scene()
            if scene is not None and getattr(scene, _afd('Vb3xC3ovou0ZcY7Bfg=='), False):

                if event.button() == Qt.LeftButton:
                    self.pan = True
                    self.last_mouse = event.position()
                    try:
                        self.viewport().setCursor(Qt.ClosedHandCursor)
                    except Exception:
                        pass
                    event.accept()
                    return
                super().mousePressEvent(event)
                return
        except Exception:
            pass
        if event.button() == Qt.RightButton:
            pos = self.mapToScene(event.position().toPoint())
            raw_items = self.scene().items(pos)
            items = self._filter_outer_group_items(raw_items, pos)
            for it in items:
                if isinstance(it, PortItem):
                    self.scene().selective_clear_port_edges(it)
                    self.append_mouse_log(f"清空端口连线：{it.node.spec.name}")
                    event.accept()
                    return
            for it in items:
                if isinstance(it, NodeItem):
                    super().mousePressEvent(event)
                    return
            for it in items:
                if isinstance(it, GroupFrameItem):
                    try:
                        if hasattr(it, _afd('U7z4FnEyicwTfJDhbJBE/A==')):
                            it.contextMenuEvent(event)
                            event.accept()
                            return
                    except Exception:
                        pass
            try:
                self._box_origin = event.position().toPoint()
                self._box_start_scene = pos
                try:
                    self._box_press_global = event.globalPosition().toPoint()
                except Exception:
                    self._box_press_global = QCursor.pos()
                self._box_rubber_band = CanvasRubberBand(self.viewport())
                self._box_rubber_band.update_theme_colors()
                self._box_rubber_band.setGeometry(QRect(self._box_origin, QSize()))
                self._box_rubber_band.show()
                self._box_from_right = True
                self.append_mouse_log(_afd('1Vwli4DkGyDw+2Ut/2WFbXnf'))
            except Exception:
                pass
            event.accept()
            return
        elif event.button() == Qt.LeftButton:
            pos = self.mapToScene(event.position().toPoint())
            raw_items = self.scene().items(pos)
            items = self._filter_outer_group_items(raw_items, pos)
            for it in items:
                if isinstance(it, PortItem):
                    self.scene().start_connection(it)
                    self.append_mouse_log(f"启停连接：{it.node.spec.name}")
                    event.accept()
                    return
            if len(items) == 0:
                if event.modifiers() & Qt.ShiftModifier:
                    self._box_origin = event.position().toPoint()
                    self._box_rubber_band = CanvasRubberBand(self.viewport())
                    self._box_rubber_band.update_theme_colors()
                    self._box_rubber_band.setGeometry(QRect(self._box_origin, QSize()))
                    self._box_rubber_band.show()
                    self._box_from_right = False
                    self.append_mouse_log(_afd('1nIQi5TDGBHZ92Q4'))
                else:
                    try:
                        if self.scene().selectedItems():
                            self.scene().clearSelection()
                            self.append_mouse_log(_afd('1msTi43uFAH/9l0J'))
                    except Exception:
                        pass
                    self.pan = True
                    self.last_mouse = event.position()
                    self._pan_low_detail_active = False
                    self.setCursor(Qt.ClosedHandCursor)

                    try:
                        self.viewport().setCursor(Qt.ClosedHandCursor)
                    except Exception:
                        pass
                    self.append_mouse_log(_afd('1lgAh57iGhXN910n/2WFbXnf'))
                    try:
                        if hasattr(self.scene(), _afd('Q7biPWQrk+8ffII=')):
                            self.scene().set_panning(True)
                    except Exception:
                        pass
                    try:
                        self.overlay.raise_()
                    except Exception:
                        pass
                event.accept()
                return
        super().mousePressEvent(event)

    def _show_canvas_context_menu(self, event, scene_pos):
        m = QMenu(self)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        a_new = QAction(L(_afd('U6XJDHE9ouYEfZDU')), m)
        a_new.triggered.connect(lambda: self.scene().create_empty_group(scene_pos))
        m.addAction(a_new)
        m.addSeparator()
        a_select_all = QAction(L(_afd('U6XJEXEmmOICTYTIdg==')), m)
        a_select_all.setShortcut(_xcf31(_afd('11A7i4DkGATe+2Ut'), _afd('c6fkDj8L')))
        a_select_all.triggered.connect(lambda: self._select_all_items())
        m.addAction(a_select_all)
        try:
            m.exec(QCursor.pos())
        except Exception:
            pass

    def _show_canvas_context_menu_at(self, global_pos):
        m = QMenu(self)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        scene_pos = self._box_start_scene
        if scene_pos is None:
            try:
                scene_pos = self.mapToScene(self.viewport().mapFromGlobal(global_pos))
            except Exception:
                scene_pos = None
        a_new = QAction(L(_afd('U6XJDHE9ouYEfZDU')), m)
        if scene_pos is not None:
            a_new.triggered.connect(lambda: self.scene().create_empty_group(scene_pos))
        else:
            a_new.setEnabled(False)
        m.addAction(a_new)
        m.addSeparator()
        a_select_all = QAction(L(_afd('U6XJEXEmmOICTYTIdg==')), m)
        a_select_all.setShortcut(_xcf31(_afd('11A7i4DkGATe+2Ut'), _afd('c6fkDj8L')))
        a_select_all.triggered.connect(lambda: self._select_all_items())
        m.addAction(a_select_all)
        try:
            m.exec(global_pos)
        except Exception:
            pass

    def _select_all_items(self):
        try:
            for it in self.scene().items():
                if isinstance(it, (NodeItem, EdgeItem, GroupFrameItem)):
                    it.setSelected(True)
        except Exception:
            pass

    def _filter_outer_group_items(self, items, scene_pos):

        if not items:
            return items
        out = []
        for it in items:
            if isinstance(it, GroupFrameItem):
                try:
                    local_pos = it.mapFromScene(QPointF(scene_pos))
                    if not it.shape().contains(local_pos):

                        continue
                except Exception:
                    pass
            out.append(it)
        return out

    def mouseMoveEvent(self, event):
        if self.pan and self.last_mouse is not None:
            delta = event.position() - self.last_mouse
            self.last_mouse = event.position()
            try:
                if (not self._pan_low_detail_active) and (abs(float(delta.x())) > 2.0 or abs(float(delta.y())) > 2.0):
                    s = self.scene()
                    if s is not None and hasattr(s, _afd('Q7biPXglit4Sd5HFc5k=')):
                        s.set_low_detail(True)
                    self._pan_low_detail_active = True
            except Exception:
                pass
            h = self.horizontalScrollBar()
            v = self.verticalScrollBar()
            h.setValue(h.value() - int(delta.x()))
            v.setValue(v.value() - int(delta.y()))
            event.accept()
            return
        if self._box_rubber_band is not None and self._box_origin is not None:
            cur = event.position().toPoint()
            rect = QRect(self._box_origin, cur).normalized()
            self._box_rubber_band.setGeometry(rect)
            event.accept()
            return
        pos = self.mapToScene(event.position().toPoint())
        if self.scene().pending_start_port is not None:
            snap = self._pick_connect_snap_port(pos)
            self._set_connect_snap_port(snap)
            if snap is not None:
                self.scene().update_pending_edge(snap.scenePos())
            else:
                self.scene().update_pending_edge(pos)
        else:
            self._clear_connect_snap_port()
            self.scene().update_pending_edge(pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.pan:
            self.pan = False
            self.setCursor(Qt.ArrowCursor)

            try:
                self.viewport().setCursor(Qt.ArrowCursor)
            except Exception:
                pass
            self.append_mouse_log(_afd('1lgAh57iGhXN910n/k2HYEXv'))
            try:
                if hasattr(self.scene(), _afd('Q7biPWQrk+8ffII=')):
                    self.scene().set_panning(False)
            except Exception:
                pass
            try:
                if self._pan_low_detail_active:
                    self._sync_low_detail_mode()
            except Exception:
                pass
            self._pan_low_detail_active = False
            try:
                self.overlay.raise_()
            except Exception:
                pass
            try:
                self.resetCachedContent()
            except Exception:
                pass
            event.accept()
            return
        if event.button() == Qt.LeftButton and self._box_rubber_band is not None and not self._box_from_right:
            rect = self._box_rubber_band.geometry()
            self._box_rubber_band.hide()
            self._box_rubber_band.deleteLater()
            self._box_rubber_band = None
            self._box_origin = None
            self._box_from_right = False
            if rect.width() > 4 or rect.height() > 4:
                self.scene().clearSelection()
                top_left = self.mapToScene(rect.topLeft())
                bottom_right = self.mapToScene(rect.bottomRight())
                scene_rect = QRectF(top_left, bottom_right).normalized()
                for it in self.scene().items(scene_rect, Qt.IntersectsItemShape):
                    if isinstance(it, (NodeItem, EdgeItem, GroupFrameItem)):
                        it.setSelected(True)
                sel = self.scene().selectedItems()
                nodes = sum(1 for i in sel if isinstance(i, NodeItem))
                edges = sum(1 for i in sel if isinstance(i, EdgeItem))
                self.append_mouse_log(f"框选中转：选中卡片{nodes} 个，连线{edges} 条")
            else:
                self.append_mouse_log(_afd('1nIQi5TDGA7g9FMs'))
            event.accept()
            return
        if event.button() == Qt.RightButton and self._box_rubber_band is not None and self._box_from_right:
            rect = self._box_rubber_band.geometry()
            self._box_rubber_band.hide()
            self._box_rubber_band.deleteLater()
            self._box_rubber_band = None
            press_global = self._box_press_global
            self._box_origin = None
            self._box_from_right = False
            self._box_press_global = None
            if rect.width() > 4 or rect.height() > 4:

                self._suppress_next_context_menu = True
                self.scene().clearSelection()
                top_left = self.mapToScene(rect.topLeft())
                bottom_right = self.mapToScene(rect.bottomRight())
                scene_rect = QRectF(top_left, bottom_right).normalized()
                for it in self.scene().items(scene_rect, Qt.IntersectsItemShape):
                    if isinstance(it, (NodeItem, EdgeItem, GroupFrameItem)):
                        it.setSelected(True)
                sel = self.scene().selectedItems()
                nodes = sum(1 for i in sel if isinstance(i, NodeItem))
                edges = sum(1 for i in sel if isinstance(i, EdgeItem))
                self.append_mouse_log(f"右键框选中转：选中卡片{nodes} 个，连线{edges} 条")
            else:
                try:
                    self._show_canvas_context_menu_at(press_global)
                except Exception:
                    pass
                self.append_mouse_log(_afd('1Vwli4DkFQ7q92gx'))
            event.accept()
            return
        if event.button() == Qt.LeftButton:
            pos = self.mapToScene(event.position().toPoint())
            items = self.scene().items(pos)
            for it in items:
                if isinstance(it, PortItem):
                    startp = self.scene().pending_start_port
                    ok = self.scene().finish_connection(it)
                    self._clear_connect_snap_port()
                    if startp:
                        if ok:
                            self.append_mouse_log(f"完成连接：{startp.node.spec.name} → {it.node.spec.name}")
                        else:
                            reason = self.scene()._last_connection_reason or _afd('2GwIhJrvFSPd9G42/U63')
                            self.append_mouse_log(f"连接被拒绝：{reason}")
                    event.accept()
                    return
            startp = self.scene().pending_start_port
            if startp:
                snap = self._connect_snap_port
                if snap is None:
                    snap = self._pick_connect_snap_port(pos)
                if snap is not None:
                    ok = self.scene().finish_connection(snap)
                    self._clear_connect_snap_port()
                    if ok:
                        self.append_mouse_log(f"完成连接：{startp.node.spec.name} → {snap.node.spec.name}")
                    else:
                        reason = self.scene()._last_connection_reason or _afd('2GwIhJrvFSPd9G42/U63')
                        self.append_mouse_log(f"连接被拒绝：{reason}")
                    event.accept()
                    return
            had_pending = (self.scene().pending_edge is not None and self.scene().pending_start_port is not None)
            self.scene().finish_connection(None)
            self._clear_connect_snap_port()
            if had_pending:
                self.append_mouse_log(_afd('1VwAhKLCFT7o9GsB'))
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):

        if self._suppress_next_context_menu:
            self._suppress_next_context_menu = False
            try:
                event.accept()
            except Exception:
                pass
            return
        super().contextMenuEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_overlay_geometry()
        self._update_empty_overlay()

    def _update_empty_overlay(self):
        r = self.viewport().rect()
        self._empty_overlay.setGeometry(r)

    def set_empty_overlay_visible(self, visible: bool):
        if visible and not self._empty_overlay.isVisible():
            self.resetTransform()
            self.centerOn(0, 0)
        self._empty_overlay.setVisible(visible)

    def show_toast(self, text, duration=2000):
        if self._toast is None:
            self._toast = ToastNotification(self, text, duration)
        else:
            self._toast._label.setText(text)
            self._toast._duration = duration
            self._toast.adjustSize()
        self._toast.show_toast()

    def update_overlay_geometry(self):
        if not self._overlay_enabled:
            return
        r = self.viewport().rect()
        h = min(self._overlay_h, max(60, int(r.height() * 0.26)))
        self.overlay.setGeometry(0, r.height() - h, r.width(), h)
        lh = self.ov_log.fontMetrics().lineSpacing()
        avail = max(28, h - 14)
        visible_raw = max(3, int(avail / lh))
        self._log_visible_lines = min(self._log_preferred_lines, visible_raw)
        try:
            docm = int(self.ov_log.document().documentMargin())
        except Exception:
            docm = 2
        fw = int(self.ov_log.frameWidth())
        self.ov_log.setFixedHeight(self._log_visible_lines * lh + docm * 2 + fw * 2 + 2)
        self.ov_log.setPlainText(_afd('Og==').join(self._log_lines[-self._log_visible_lines:]))

    def dragEnterEvent(self, event):
        md = event.mimeData()
        if md.hasFormat(_afd('UaPmDn0pnPUffYuLYthL7tUwgdgg')):
            event.acceptProposedAction()
            self.drop_pulse_active = True
            self.viewport().update()
            self._drag_start_time = time.time()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        md = event.mimeData()
        if md.hasFormat(_afd('UaPmDn0pnPUffYuLYthL7tUwgdgg')):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        if self.drop_pulse_active:
            self.drop_pulse_active = False
            self.viewport().update()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        md = event.mimeData()
        if md.hasFormat(_afd('UaPmDn0pnPUffYuLYthL7tUwgdgg')):

            event.acceptProposedAction()
            self.drop_pulse_active = False
            self.viewport().update()

            data = md.data(_afd('UaPmDn0pnPUffYuLYthL7tUwgdgg'))
            try:
                spec_name = bytes(data).decode(_afd('RafwTyw='))
            except Exception:
                spec_name = str(data)
            if self.scene().active_workflow_name:
                pos = self.mapToScene(event.pos())

                try:
                    vp_rect = self.viewport().rect()
                    tl = self.mapToScene(vp_rect.topLeft())
                    br = self.mapToScene(vp_rect.bottomRight())
                    visible_rect = QRectF(tl, br)
                    node_w = 200.0
                    node_h = 260.0
                    margin = 10.0
                    clamped_x = max(visible_rect.left() + margin,
                                    min(pos.x(), visible_rect.right() - node_w - margin))
                    clamped_y = max(visible_rect.top() + margin,
                                    min(pos.y(), visible_rect.bottom() - node_h - margin))
                    pos = QPointF(clamped_x, clamped_y)
                except Exception:
                    pass
                self.scene().add_node(spec_name, pos, self.scene().active_workflow_name)
            self._drag_start_time = None
        else:
            super().dropEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)

    def suggest_center_position(self):
        base = self.mapToScene(self.viewport().rect().center())
        center = base + QPointF(-72, -54)
        scene = self.scene()
        cand = [QPointF(0, 0), QPointF(-36, -24), QPointF(24, -24), QPointF(-36, 24), QPointF(24, 24), QPointF(-60, 0), QPointF(60, 0), QPointF(0, -60), QPointF(0, 60)]
        def overlaps(p):
            for n in scene.nodes.values():
                nc = n.mapToScene(n.boundingRect().center())
                dx = abs(p.x() - nc.x())
                dy = abs(p.y() - nc.y())
                if dx < 80 and dy < 50:
                    return True
            return False
        for off in cand:
            p = center + off
            if not overlaps(p):
                return p
        return center

    def update_mouse_status(self):
        sel = self.scene().selectedItems()
        if not sel:
            self.append_mouse_log(_afd('2W82hLTNEj3s9HkO83WjbEDu'))
            return
        if len(sel) == 1:
            it = sel[0]
            if isinstance(it, NodeItem):
                self.append_mouse_log(f"选中卡片：{it.spec.name}")
            elif isinstance(it, EdgeItem):
                a = it.start_port.node.spec.name if it.start_port else _afd('Dw==')
                b = it.end_port.node.spec.name if it.end_port else _afd('Dw==')
                self.append_mouse_log(f"选中连线：{a} → {b}")
            else:
                self.append_mouse_log(_afd('2W82hLTNEj3s+2Ut/k2HYVn6'))
        else:
            nodes = sum(1 for i in sel if isinstance(i, NodeItem))
            edges = sum(1 for i in sel if isinstance(i, EdgeItem))
            self.append_mouse_log(f"选中卡片{nodes} 个，连线{edges} 条")

    def keyPressEvent(self, event):

        try:
            if getattr(self.scene(), _afd('Vb3xC3ovou0ZcY7Bfg=='), False):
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
            mods = event.modifiers()
            if (mods & Qt.ControlModifier) and event.key() == Qt.Key_G:
                if mods & Qt.ShiftModifier:
                    cnt = self.scene().ungroup_selected()
                    self.append_mouse_log(f"解组：{cnt} 个组")
                    try:
                        if cnt > 0:
                            self.show_toast(L(_afd('U6XJF3otj+4DYoDA')).format(count=cnt), duration=1500)
                    except Exception:
                        pass
                else:
                    grp = self.scene().create_group_from_selection()
                    if grp is not None:
                        self.append_mouse_log(f"新建组：{grp.name}")
                        try:
                            self.show_toast(L(_afd('U6XJBWYliPEpcZfBe4FP7A==')).format(name=grp.name), duration=1500)
                        except Exception:
                            pass
                    else:
                        try:
                            self.show_toast(L(_afd('U6XJBWYliPEpdIzWaYE=')), duration=1500)
                        except Exception:
                            pass
                event.accept()
                return
            if event.key() == Qt.Key_F2:
                for it in self.scene().selectedItems():
                    if isinstance(it, GroupFrameItem):
                        try:
                            it.begin_rename(self)
                        except Exception:
                            pass
                        event.accept()
                        return
            if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
                step = 10.0 if (mods & Qt.ShiftModifier) else 1.0
                dx, dy = 0.0, 0.0
                if event.key() == Qt.Key_Up:
                    dy = -step
                elif event.key() == Qt.Key_Down:
                    dy = step
                elif event.key() == Qt.Key_Left:
                    dx = -step
                elif event.key() == Qt.Key_Right:
                    dx = step
                consumed = False
                for it in self.scene().selectedItems():
                    if isinstance(it, GroupFrameItem):
                        try:
                            it.nudge(dx, dy)
                            consumed = True
                        except Exception:
                            pass
                if consumed:
                    event.accept()
                    return
            if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
                sel = self.scene().selectedItems()
                nodes = sum(1 for i in sel if isinstance(i, NodeItem))
                edges = sum(1 for i in sel if isinstance(i, EdgeItem))
                groups = sum(1 for i in sel if isinstance(i, GroupFrameItem))
                self.scene().remove_selected()
                self.append_mouse_log(f"删除：卡片{nodes} 个，连线{edges} 条，组{groups} 个")
                event.accept()
                return
        except Exception:
            pass
        super().keyPressEvent(event)
