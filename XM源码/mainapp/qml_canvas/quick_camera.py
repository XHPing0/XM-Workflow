"""Scene transforms, viewport fitting, detail thresholds, zoom and pan."""
from __future__ import annotations

import math
from PySide6.QtCore import QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QTransform
from .quick_geometry import group_bounds
from .quick_style import SCALE_BASE


class CanvasCamera:
    def scene(self):
        return self._scene

    def setScene(self, scene):
        self._scene = scene
        try:
            scene._quick_view = self
        except Exception:
            pass

    def viewport(self):
        return self

    def transform(self):
        return QTransform(self._zoom, 0.0, 0.0, self._zoom, self._panX, self._panY)

    def resetTransform(self):

        self._zoom = SCALE_BASE
        self._panX = float(self.width()) * 0.5
        self._panY = float(self.height()) * 0.5
        self._transform = self.transform()
        self._sync_bridge_transform()
        self._sync_low_detail_mode()

    def scale(self, sx, sy=None):
        try:
            factor = float(sx)
        except Exception:
            factor = 1.0
        self._apply_zoom_at(factor, float(self.width()) * 0.5, float(self.height()) * 0.5)

    def translate(self, dx, dy):
        try:
            self._panX += float(dx) * self._zoom
            self._panY += float(dy) * self._zoom
        except Exception:
            return
        self._transform = self.transform()
        self._sync_bridge_transform()

    def rotate(self, angle):
        return

    def _sync_transform_from_matrix(self):
        self._transform = self.transform()
        self._sync_bridge_transform()

    def _sync_bridge_transform(self):
        try:
            b = self._bridge
            zoom_changed = abs(float(self._zoom) - float(b._zoom)) > 1e-12
            b._zoom = float(self._zoom)
            b._panX = float(self._panX)
            b._panY = float(self._panY)

            b._emit_property('transformChanged')
            if zoom_changed:
                b._emit_property('zoomChanged')
        except Exception:
            pass

    def mapToScene(self, view_point):
        try:
            return QPointF(
                (float(view_point.x()) - self._panX) / max(self._zoom, 1e-9),
                (float(view_point.y()) - self._panY) / max(self._zoom, 1e-9),
            )
        except Exception:
            return QPointF(0.0, 0.0)

    def mapFromScene(self, scene_point):
        try:
            return QPointF(
                float(scene_point.x()) * self._zoom + self._panX,
                float(scene_point.y()) * self._zoom + self._panY,
            )
        except Exception:
            return QPointF(0.0, 0.0)

    def itemsBounding(self):
        rect = QRectF()
        scene = self._scene
        if scene is None:
            return rect
        try:
            if hasattr(scene, 'itemsBoundingRect'):
                rect = scene.itemsBoundingRect()
        except Exception:
            rect = QRectF()
        if rect.isNull() or rect.isEmpty():
            try:
                values = []
                for n in list(getattr(scene, 'nodes', {}).values() or []):
                    try:
                        values.append(n.sceneBoundingRect())
                    except Exception:
                        pass
                for e in list(getattr(scene, 'edges', []) or []):
                    try:
                        bb = e.boundingRect()
                        values.append(bb)
                    except Exception:
                        pass
                for g in list(getattr(scene, 'groups', {}).values() or []):
                    try:
                        values.append(group_bounds(g))
                    except Exception:
                        pass
                if values:
                    rect = values[0]
                    for r in values[1:]:
                        rect = rect.united(r)
            except Exception:
                pass
        return rect

    def fit_fusion(self, left=320, top=20, right=400, bottom=100):
        """Frame the visible graph inside the space between floating panels."""
        self._do_full_refresh()
        width, height = self.width() - left - right, self.height() - top - bottom
        if width < 16 or height < 16:
            return
        bounds = QRectF()
        for node in self._scene.nodes.values():
            if node.isVisible():
                rect = node.sceneBoundingRect()
                if getattr(node,"_fusion_panel",None):
                    rect.adjust(0,-52,0,0)
                bounds = bounds.united(rect)
        for group in self._scene.groups.values():
            if group.isVisible():
                bounds = bounds.united(group_bounds(group))
        if bounds.isEmpty():
            return
        bounds = bounds.adjusted(-14, -14, 14, 14)
        self._zoom = max(0.05 * SCALE_BASE, min(SCALE_BASE,
                         width / bounds.width(), height / bounds.height()))
        self.centerOn(bounds.center() + QPointF((right - left) / 2, (bottom - top) / 2) / self._zoom)
        self._sync_low_detail_mode()
        self._refresh_edges()

    def fitInView(self, rect, mode=Qt.IgnoreAspectRatio):
        try:
            r = QRectF(rect)
        except Exception:
            return
        vp = self.size()
        if vp.width() <= 0 or vp.height() <= 0:
            return
        if r.width() <= 0 or r.height() <= 0:
            return
        sx_v = vp.width() / r.width()
        sy_v = vp.height() / r.height()
        if mode == Qt.KeepAspectRatio:
            f = min(sx_v, sy_v)
        elif mode == Qt.KeepAspectRatioByExpanding:
            f = max(sx_v, sy_v)
        else:
            f = min(sx_v, sy_v)
        try:
            self._zoom = float(f)
            self._panX = float(vp.width()) * 0.5 - float(r.center().x()) * self._zoom
            self._panY = float(vp.height()) * 0.5 - float(r.center().y()) * self._zoom
            self._transform = self.transform()
            self._sync_bridge_transform()
        except Exception:
            pass
        self._sync_low_detail_mode()

    def centerOn(self, point_or_x, y=None):
        try:
            if isinstance(point_or_x, (int, float)):
                cx = float(point_or_x)
                cy = float(y) if y is not None else 0.0
                sp = QPointF(cx, cy)
            else:
                sp = QPointF(point_or_x)
        except Exception:
            return
        try:
            self._panX = float(self.width()) * 0.5 - float(sp.x()) * self._zoom
            self._panY = float(self.height()) * 0.5 - float(sp.y()) * self._zoom
            self._transform = self.transform()
            self._sync_bridge_transform()
        except Exception:
            pass

    def _current_view_scale(self):
        try:
            return float(self._zoom)
        except Exception:
            return 1.0

    def _sync_low_detail_mode(self):
        try:

            on = bool((float(self._zoom) + 1e-9) < float(self._low_detail_threshold))
        except Exception:
            on = False
        changed = False
        try:
            s = self._scene
            if s is not None and hasattr(s, 'set_low_detail'):
                prev = bool(getattr(s, 'low_detail', False))
                if prev != on:
                    s.set_low_detail(on)
                    changed = True
        except Exception:
            pass
        if changed:
            self._refresh_low_detail_models(on)
        try:
            cb = getattr(self, '_on_scale_changed', None)
            if cb is not None:
                cb(float(self._zoom))
        except Exception:
            pass

    def _refresh_low_detail_models(self, on: bool):

        try:
            nm = getattr(self, '_node_model', None)
            if nm is not None:
                for row in range(len(getattr(nm, '_ids', []) or [])):
                    nm._emit_data_changed(row, 'lowDetail')
        except Exception:
            pass
        try:
            gm = getattr(self, '_group_model', None)
            if gm is not None:
                for row in range(len(getattr(gm, '_ids', []) or [])):
                    gm._emit_data_changed(row, 'lowDetail')
        except Exception:
            pass

    def _apply_zoom_at(self, factor, viewX, viewY):
        try:
            factor = float(factor)
        except Exception:
            factor = 1.0
        old_zoom = max(float(self._zoom), 1e-9)

        new_zoom = max(0.05 * SCALE_BASE, min(10.0 * SCALE_BASE, old_zoom * factor))
        scene_x = (float(viewX) - self._panX) / old_zoom
        scene_y = (float(viewY) - self._panY) / old_zoom
        self._zoom = new_zoom
        self._panX = float(viewX) - scene_x * new_zoom
        self._panY = float(viewY) - scene_y * new_zoom
        self._transform = self.transform()
        self._sync_bridge_transform()
        self._sync_low_detail_mode()

    def _wheel_step_zoom(self, steps):

        step = 0.05 * SCALE_BASE
        z = max(float(self._zoom), 1e-9)
        ratio = z / step
        if abs(ratio - round(ratio)) < 1e-6:
            new_zoom = z + step * steps
        else:
            if steps > 0:
                new_zoom = math.ceil(ratio) * step
            else:
                new_zoom = math.floor(ratio) * step
        return max(0.05 * SCALE_BASE, min(10.0 * SCALE_BASE, new_zoom))

    def _apply_wheel_zoom(self, steps, viewX, viewY):
        try:
            steps = float(steps)
        except Exception:
            steps = 1.0
        if not steps:
            return

        timer = getattr(self, '_wheel_flush_timer', None)
        pending = float(getattr(self, '_wheel_pending_steps', 0.0) or 0.0)
        if timer is None or (not timer.isActive() and pending == 0.0):
            if timer is None:
                try:
                    timer = QTimer(self)
                    timer.setSingleShot(True)
                    timer.setInterval(0)
                    timer.timeout.connect(self._flush_wheel_zoom)
                    self._wheel_flush_timer = timer
                except Exception:
                    timer = None
            if timer is not None:
                self._wheel_pending_steps = steps
                self._wheel_pending_x = float(viewX)
                self._wheel_pending_y = float(viewY)
                self._flush_wheel_zoom()
                return
        self._wheel_pending_steps = pending + steps
        self._wheel_pending_x = float(viewX)
        self._wheel_pending_y = float(viewY)
        try:
            if timer is not None and not timer.isActive():
                timer.start()
        except Exception:
            self._flush_wheel_zoom()

    def _flush_wheel_zoom(self):
        steps = float(getattr(self, '_wheel_pending_steps', 0.0) or 0.0)
        viewX = float(getattr(self, '_wheel_pending_x', 0.0) or 0.0)
        viewY = float(getattr(self, '_wheel_pending_y', 0.0) or 0.0)
        self._wheel_pending_steps = 0.0
        if not steps:
            return
        old_zoom = max(float(self._zoom), 1e-9)
        new_zoom = self._wheel_step_zoom(steps)
        scene_x = (viewX - self._panX) / old_zoom
        scene_y = (viewY - self._panY) / old_zoom
        self._zoom = new_zoom
        self._panX = viewX - scene_x * new_zoom
        self._panY = viewY - scene_y * new_zoom
        self._transform = self.transform()
        self._sync_bridge_transform()
        self._sync_low_detail_mode()

    def _begin_pan(self, viewX, viewY):
        self._pan_active = True
        self._pan_last = QPointF(float(viewX), float(viewY))
        try:
            b = self._bridge
            if b is not None and not b._pan_active:
                b._pan_active = True
                b.panStateChanged.emit()
        except Exception:
            pass

    def _update_pan(self, viewX, viewY):
        if not self._pan_active or self._pan_last is None:
            self._pan_last = QPointF(float(viewX), float(viewY))
            return
        try:
            dx = float(viewX) - float(self._pan_last.x())
            dy = float(viewY) - float(self._pan_last.y())
        except Exception:
            dx = dy = 0.0
        self._pan_last = QPointF(float(viewX), float(viewY))
        try:
            z = max(self._zoom, 1e-6)
            self.translate(dx / z, dy / z)
        except Exception:
            pass

    def _end_pan(self):
        self._pan_active = False
        self._pan_last = None
        try:
            b = self._bridge
            if b is not None and b._pan_active:
                b._pan_active = False
                b.panStateChanged.emit()
        except Exception:
            pass
