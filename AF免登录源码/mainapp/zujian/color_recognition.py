import base64 as _afb
_afk = b'\x07\xf63{\xe5\x94\xb6\xeaP9\xf7.\x8e\xcf\x05l\x9fQ\x8e\x8a\x19$I\x03'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import difflib
import math
import re
import sys
import time

from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev
from mainapp.zujian.window_target_selector import WindowTargetSelector

from PySide6.QtCore import Qt, QPoint, QPointF, QRect, QRectF, QSize, QEvent, QTimer, Signal, QObject, QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QColor, QGuiApplication, QImage, QIntValidator, QPalette, QPainter, QPen, QPolygon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QMessageBox,
    QFrame,
    QGraphicsOpacityEffect,
    QGroupBox,
    QHBoxLayout,
    QLayout,
    QLayoutItem,
    QLabel,
    QLineEdit,
    QPushButton,
    QProxyStyle,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QStyleOptionComboBox,
    QSlider,
    QVBoxLayout,
    QWidget,
)


def _x0d92(value: str):
    s = (value or "").strip()
    if not s:
        return 255, 255, 255
    if s.startswith(_afd('JA==')):
        s = s[1:]
    if len(s) == 3:
        try:
            s = "".join([c * 2 for c in s])
        except Exception:
            return 255, 255, 255
    if len(s) != 6:
        return 255, 255, 255
    try:
        r = int(s[0:2], 16)
        g = int(s[2:4], 16)
        b = int(s[4:6], 16)
        return r, g, b
    except Exception:
        return 255, 255, 255


class _xc120(QProxyStyle):
    def __init__(self, base=None):
        super().__init__(base)
        self._arrow_color = None

    def set_arrow_color(self, color: QColor | None):
        self._arrow_color = QColor(color) if color is not None else None

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PE_IndicatorArrowDown and self._arrow_color is not None:
            try:
                painter.save()
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setPen(Qt.NoPen)
                c = self._arrow_color
                try:
                    is_popup_open = bool(getattr(widget, _afd('cZ9WDA=='), lambda: None)() and widget.view().isVisible())
                except Exception:
                    is_popup_open = False
                try:
                    is_active = bool(widget is not None and widget.hasFocus()) or bool(is_popup_open)
                except Exception:
                    is_active = bool(is_popup_open)
                if is_active:
                    try:
                        factor = 120 if is_popup_open else 115
                        if c.lightness() > 128:
                            c = c.darker(factor)
                        else:
                            c = c.lighter(factor)
                    except Exception:
                        pass
                painter.setBrush(c)
                r = option.rect
                s = max(1, min(int(r.width()), int(r.height())))
                half = max(3, int(s * 0.22))
                height = max(2, int(s * 0.18))
                cx = int(r.center().x())
                cy = int(r.center().y())
                pts = QPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
                painter.drawPolygon(pts)
                painter.restore()
                return
            except Exception:
                try:
                    painter.restore()
                except Exception:
                    pass
        return super().drawPrimitive(element, option, painter, widget)


class _ArrowComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None

    def set_arrow_color(self, color: QColor | None):
        self._arrow_color = QColor(color) if color is not None else None
        try:
            self.update()
        except Exception:
            pass

    def paintEvent(self, event):
        super().paintEvent(event)
        try:
            opt = QStyleOptionComboBox()
            try:
                self.initStyleOption(opt)
            except Exception:
                pass
            r = self.style().subControlRect(QStyle.CC_ComboBox, opt, QStyle.SC_ComboBoxArrow, self)
            if not r.isValid():
                return
            c = self._arrow_color
            if c is None:
                try:
                    c = self.palette().color(QPalette.ButtonText)
                except Exception:
                    return
            try:
                is_popup_open = bool(self.view().isVisible())
            except Exception:
                is_popup_open = False
            try:
                is_active = bool(self.hasFocus()) or bool(is_popup_open)
            except Exception:
                is_active = bool(is_popup_open)
            if is_active:
                try:
                    factor = 120 if is_popup_open else 115
                    if c.lightness() > 128:
                        c = c.darker(factor)
                    else:
                        c = c.lighter(factor)
                except Exception:
                    pass
            painter = QPainter(self)
            try:
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                s = max(1, min(int(r.width()), int(r.height())))
                half = max(3, int(s * 0.22))
                height = max(2, int(s * 0.18))
                cx = int(r.center().x())
                cy = int(r.center().y())
                pts = QPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


class PixelGridViewer(QWidget):
    pointsChanged = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image = None
        self._origin = QPoint(0, 0)
        self._cell = 8.0
        self._auto_fit_enabled = False
        self._offset_f = QPointF(0.0, 0.0)
        self._right_dragging = False
        self._right_drag_start = QPoint(0, 0)
        self._right_drag_origin_offset_f = QPointF(0.0, 0.0)
        self._left_selecting = False
        self._left_select_start = QPoint(0, 0)
        self._left_select_end = QPoint(0, 0)
        self._selected_set = set()
        self._selected_order = []
        self._cache_key = None
        self._cache_scaled = None
        self._cache_cols = 0
        self._cache_rows = 0
        try:
            self.setMouseTracking(True)
        except Exception:
            pass

    def set_image(self, image, origin: QPoint | None = None):
        try:
            if image is None:
                self._image = None
            elif callable(getattr(image, _afd('boV9Don4'), None)) and image.isNull():
                self._image = None
            else:
                self._image = image
        except Exception:
            self._image = image
        self._origin = QPoint(origin) if origin is not None else QPoint(0, 0)
        self._selected_set = set()
        self._selected_order = []
        self._left_selecting = False
        self._right_dragging = False
        self._offset_f = QPointF(0.0, 0.0)
        self._cache_key = None
        self._cache_scaled = None
        self._cache_cols = 0
        self._cache_rows = 0

        try:
            self._apply_auto_fit()
        except Exception:
            pass
        self._emit_points()
        self.update()

    def _apply_auto_fit(self):
        

        s = self._img_size()
        if s.width() <= 0 or s.height() <= 0:
            return
        vw = max(1, int(self.width()))
        vh = max(1, int(self.height()))
        fit = min(float(vw) / float(s.width()), float(vh) / float(s.height()))


        self._cell = max(0.01, min(8.0, float(fit)))
        self._offset_f = self._clamp_offset_f(QPointF(0.0, 0.0))
        self._auto_fit_enabled = True
        self._cache_key = None
        self.update()

    def sample_color(self, x: int, y: int):
        try:
            if self._image is None:
                return None
            if callable(getattr(self._image, _afd('boV9Don4'), None)) and self._image.isNull():
                return None
            if x < 0 or y < 0 or x >= int(self._image.width()) or y >= int(self._image.height()):
                return None
            return self._image.pixelColor(int(x), int(y))
        except Exception:
            return None

    def _emit_points(self):
        pts = []
        try:
            for p in self._selected_order:
                pts.append(QPoint(p.x(), p.y()))
        except Exception:
            pts = []
        try:
            self.pointsChanged.emit(pts)
        except Exception:
            pass

    def set_selected_points(self, points):
        
        try:
            self._selected_set = set()
            self._selected_order = []
            for x, y in list(points or []):
                key = (int(x), int(y))
                if key in self._selected_set:
                    continue
                self._selected_set.add(key)
                self._selected_order.append(QPoint(key[0], key[1]))
            self._emit_points()
            self.update()
        except Exception:
            pass

    def remove_selected_indices(self, indices):
        try:
            idxs = [int(i) for i in list(indices or [])]
        except Exception:
            idxs = []
        if not idxs:
            return
        idxs = sorted(set([i for i in idxs if i >= 0]), reverse=True)
        changed = False
        for idx in idxs:
            try:
                p = self._selected_order[int(idx)]
            except Exception:
                continue
            try:
                key = (int(p.x()), int(p.y()))
            except Exception:
                continue
            try:
                del self._selected_order[int(idx)]
            except Exception:
                try:
                    self._selected_order = [q for i2, q in enumerate(list(self._selected_order or [])) if int(i2) != int(idx)]
                except Exception:
                    self._selected_order = []
            try:
                self._selected_set.discard(key)
            except Exception:
                self._selected_set = set([(int(q.x()), int(q.y())) for q in list(self._selected_order or [])])
            changed = True
        if changed:
            self._emit_points()
            try:
                self.update()
            except Exception:
                pass

    def _img_size(self):
        try:
            if self._image is None:
                return QSize(0, 0)
            if callable(getattr(self._image, _afd('boV9Don4'), None)) and self._image.isNull():
                return QSize(0, 0)
            return QSize(int(self._image.width()), int(self._image.height()))
        except Exception:
            return QSize(0, 0)

    def _clamp_offset_f(self, offset: QPointF):
        s = self._img_size()
        if s.width() <= 0 or s.height() <= 0:
            return QPointF(0.0, 0.0)
        cell = max(0.01, float(self._cell))
        vw = max(0.0, float(self.width()) / float(cell))
        vh = max(0.0, float(self.height()) / float(cell))
        max_x = max(0.0, float(s.width()) - vw)
        max_y = max(0.0, float(s.height()) - vh)
        ox = min(max(float(offset.x()), 0.0), max_x)
        oy = min(max(float(offset.y()), 0.0), max_y)

        if float(s.width()) < vw:
            ox = (float(s.width()) - vw) / 2.0
        if float(s.height()) < vh:
            oy = (float(s.height()) - vh) / 2.0
        return QPointF(float(ox), float(oy))

    def _widget_to_image_xy(self, pos: QPoint):
        cell = max(0.01, float(self._cell))
        oxf = float(self._offset_f.x())
        oyf = float(self._offset_f.y())
        x = int(math.floor(float(pos.x()) / float(cell) + oxf))
        y = int(math.floor(float(pos.y()) / float(cell) + oyf))
        return int(x), int(y)

    def _toggle_pixel(self, x: int, y: int):
        key = (int(x), int(y))
        if key in self._selected_set:
            self._selected_set.discard(key)
            try:
                self._selected_order = [p for p in self._selected_order if (p.x(), p.y()) != key]
            except Exception:
                self._selected_order = []
        else:
            self._selected_set.add(key)
            self._selected_order.append(QPoint(key[0], key[1]))

    def _add_rect_pixels(self, rect: QRect):
        rect = rect.normalized()
        s = self._img_size()
        if s.width() <= 0 or s.height() <= 0:
            return
        x0 = max(0, rect.left())
        y0 = max(0, rect.top())
        x1 = min(s.width() - 1, rect.right())
        y1 = min(s.height() - 1, rect.bottom())
        w = (x1 - x0 + 1)
        h = (y1 - y0 + 1)
        if w <= 0 or h <= 0:
            return



        step = 1
        if int(w) * int(h) > 5_000:
            step = max(1, int(math.ceil(math.sqrt(float(int(w) * int(h)) / 5000.0))))
        for yy in range(int(y0), int(y1) + 1, step):
            for xx in range(int(x0), int(x1) + 1, step):
                key = (int(xx), int(yy))
                if key in self._selected_set:
                    continue
                self._selected_set.add(key)
                self._selected_order.append(QPoint(key[0], key[1]))

    def mousePressEvent(self, event):
        try:
            btn = event.button()
        except Exception:
            btn = None
        if btn == Qt.RightButton:
            self._right_dragging = True
            try:
                self._right_drag_start = event.position().toPoint()
            except Exception:
                self._right_drag_start = QPoint(0, 0)
            self._right_drag_origin_offset_f = QPointF(float(self._offset_f.x()), float(self._offset_f.y()))
            try:
                event.accept()
            except Exception:
                pass
            return
        if btn == Qt.LeftButton:
            self._left_selecting = True
            try:
                p = event.position().toPoint()
            except Exception:
                p = QPoint(0, 0)
            x, y = self._widget_to_image_xy(p)
            self._left_select_start = QPoint(int(x), int(y))
            self._left_select_end = QPoint(int(x), int(y))
            try:
                event.accept()
            except Exception:
                pass
            self.update()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._right_dragging:
            try:
                p = event.position().toPoint()
            except Exception:
                p = QPoint(0, 0)
            delta = p - self._right_drag_start
            cell = max(0.01, float(self._cell))
            ox = float(self._right_drag_origin_offset_f.x()) - float(delta.x()) / float(cell)
            oy = float(self._right_drag_origin_offset_f.y()) - float(delta.y()) / float(cell)
            self._offset_f = self._clamp_offset_f(QPointF(float(ox), float(oy)))
            self.update()
            try:
                event.accept()
            except Exception:
                pass
            return
        if self._left_selecting:
            try:
                p = event.position().toPoint()
            except Exception:
                p = QPoint(0, 0)
            x, y = self._widget_to_image_xy(p)
            self._left_select_end = QPoint(int(x), int(y))
            self.update()
            try:
                event.accept()
            except Exception:
                pass
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        try:
            btn = event.button()
        except Exception:
            btn = None
        if btn == Qt.RightButton and self._right_dragging:
            self._right_dragging = False
            try:
                event.accept()
            except Exception:
                pass
            return
        if btn == Qt.LeftButton and self._left_selecting:
            self._left_selecting = False
            s = self._img_size()
            if s.width() > 0 and s.height() > 0:
                x0, y0 = int(self._left_select_start.x()), int(self._left_select_start.y())
                x1, y1 = int(self._left_select_end.x()), int(self._left_select_end.y())
                rect = QRect(QPoint(x0, y0), QPoint(x1, y1)).normalized()
                if rect.width() <= 1 and rect.height() <= 1:
                    if 0 <= x0 < s.width() and 0 <= y0 < s.height():
                        self._toggle_pixel(x0, y0)
                else:
                    self._add_rect_pixels(rect)
                self._emit_points()
            self.update()
            try:
                event.accept()
            except Exception:
                pass
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        
        try:
            delta = int(event.angleDelta().y())
        except Exception:
            delta = 0
        if delta == 0:
            return
        try:
            pos = event.position()
            px = float(pos.x())
            py = float(pos.y())
        except Exception:
            px = py = 0.0
        factor = 1.25 if delta > 0 else (1.0 / 1.25)
        new_cell = max(0.01, min(16.0, float(self._cell) * factor))
        if abs(new_cell - float(self._cell)) < 1e-9:
            return
        ox = float(self._offset_f.x()) + (px / float(self._cell)) - (px / new_cell)
        oy = float(self._offset_f.y()) + (py / float(self._cell)) - (py / new_cell)
        self._cell = new_cell
        self._offset_f = self._clamp_offset_f(QPointF(ox, oy))
        self._auto_fit_enabled = False
        self._cache_key = None
        try:
            event.accept()
        except Exception:
            pass
        self.update()

    def resizeEvent(self, event):
        try:
            super().resizeEvent(event)
        except Exception:
            pass


        if getattr(self, _afd('WJdGD4rL0IMkZpJA761pCfs='), False):
            try:
                self._apply_auto_fit()
            except Exception:
                pass

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.fillRect(self.rect(), QColor(_afd('JJBVHYPy0A==')))
        except Exception:
            pass
        s = self._img_size()
        if s.width() <= 0 or s.height() <= 0:
            try:
                p.setPen(QPen(QColor(_afd('JJRVGND30w==')), 1))
                p.setBrush(Qt.NoBrush)
                p.drawRect(self.rect().adjusted(0, 0, -1, -1))
            except Exception:
                pass
            p.end()
            return

        cell = max(0.01, float(self._cell))
        self._offset_f = self._clamp_offset_f(self._offset_f)
        oxf = float(self._offset_f.x())
        oyf = float(self._offset_f.y())
        ox = int(math.floor(oxf))
        oy = int(math.floor(oyf))
        frac_x = float(oxf - float(ox))
        frac_y = float(oyf - float(oy))
        w = int(self.width())
        h = int(self.height())
        cols = int(math.ceil(float(w) / float(cell))) + 2
        rows = int(math.ceil(float(h) / float(cell))) + 2
        x0 = max(0, ox)
        y0 = max(0, oy)
        x1 = min(s.width(), ox + cols)
        y1 = min(s.height(), oy + rows)
        self._cache_cols = int(x1 - x0)
        self._cache_rows = int(y1 - y0)

        cache_key = (id(self._image), x0, y0, self._cache_cols, self._cache_rows, cell)
        if self._cache_key != cache_key or self._cache_scaled is None:
            try:
                canvas = QImage(QSize(int(max(1, self._cache_cols)), int(max(1, self._cache_rows))), QImage.Format_ARGB32)
                canvas.fill(QColor(_afd('JJBVHYPy0A==')))
                if self._image is not None and (not (callable(getattr(self._image, _afd('boV9Don4'), None)) and self._image.isNull())):
                    sub = self._image.copy(QRect(int(x0), int(y0), int(self._cache_cols), int(self._cache_rows)))
                    pp = QPainter(canvas)
                    try:
                        pp.drawImage(QPoint(0, 0), sub)
                    finally:
                        pp.end()
                self._cache_scaled = canvas.scaled(
                    int(max(1.0, float(self._cache_cols) * float(cell))),
                    int(max(1.0, float(self._cache_rows) * float(cell))),
                    Qt.IgnoreAspectRatio,
                    Qt.FastTransformation,
                )
                self._cache_key = cache_key
            except Exception:
                self._cache_scaled = None
                self._cache_key = cache_key





        draw_x = (float(x0) - oxf) * float(cell)
        draw_y = (float(y0) - oyf) * float(cell)

        if self._cache_scaled is not None:
            try:
                p.save()
                p.setClipRect(self.rect())
                p.translate(draw_x, draw_y)
                p.drawImage(QPoint(0, 0), self._cache_scaled)
                p.restore()
            except Exception:
                try:
                    p.restore()
                except Exception:
                    pass


        if float(cell) >= 2.0:
            try:
                grid_pen = QPen(QColor(0, 0, 0, 40))
                grid_pen.setWidth(1)
                p.setPen(grid_pen)
                start_x = draw_x
                start_y = draw_y
                kx = 0
                x = float(start_x)
                while x <= float(w) + float(cell):
                    xi = int(round(x))
                    p.drawLine(xi, 0, xi, h)
                    kx += 1
                    x = float(start_x) + float(kx * cell)
                ky = 0
                y = float(start_y)
                while y <= float(h) + float(cell):
                    yi = int(round(y))
                    p.drawLine(0, yi, w, yi)
                    ky += 1
                    y = float(start_y) + float(ky * cell)
            except Exception:
                pass

        try:



            sel_pen = QPen(QColor(255, 40, 40))
            sel_pen.setWidth(1)
            p.setPen(sel_pen)
            p.setBrush(QColor(255, 40, 40, 70))
            for key in self._selected_set:
                xx, yy = int(key[0]), int(key[1])
                px = (float(xx) - oxf) * float(cell)
                py = (float(yy) - oyf) * float(cell)
                sz = max(1.0, float(cell))
                p.drawRect(QRectF(px, py, sz, sz))
        except Exception:
            pass

        if self._left_selecting:
            try:
                a = self._left_select_start
                b = self._left_select_end
                rx0 = (float(min(a.x(), b.x())) - oxf) * float(cell)
                ry0 = (float(min(a.y(), b.y())) - oyf) * float(cell)
                rx1 = (float(max(a.x(), b.x()) + 1) - oxf) * float(cell)
                ry1 = (float(max(a.y(), b.y()) + 1) - oyf) * float(cell)
                p.setPen(QPen(QColor(0, 120, 255, 180), 1, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawRect(QRectF(rx0, ry0, max(0.5, rx1 - rx0), max(0.5, ry1 - ry0)))
            except Exception:
                pass
        try:
            p.setPen(QPen(QColor(_afd('JJRVGND30w==')), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRect(self.rect().adjusted(0, 0, -1, -1))
        except Exception:
            pass
        p.end()


class FlowLayout(QLayout):
    def __init__(self, parent=None, margin=0, spacing=-1):
        super().__init__(parent)
        self._items = []
        self._h_spacing = None
        self._v_spacing = None
        try:
            self.setContentsMargins(int(margin), int(margin), int(margin), int(margin))
        except Exception:
            pass
        try:
            self.setSpacing(int(spacing))
        except Exception:
            pass

    def setHorizontalSpacing(self, spacing: int):
        try:
            self._h_spacing = int(spacing)
        except Exception:
            self._h_spacing = None
        try:
            self.invalidate()
        except Exception:
            pass

    def setVerticalSpacing(self, spacing: int):
        try:
            self._v_spacing = int(spacing)
        except Exception:
            self._v_spacing = None
        try:
            self.invalidate()
        except Exception:
            pass

    def horizontalSpacing(self):
        try:
            if self._h_spacing is not None:
                return int(self._h_spacing)
        except Exception:
            pass
        try:
            return int(self.spacing())
        except Exception:
            return 0

    def verticalSpacing(self):
        try:
            if self._v_spacing is not None:
                return int(self._v_spacing)
        except Exception:
            pass
        try:
            return int(self.spacing())
        except Exception:
            return 0

    def addItem(self, item: QLayoutItem):
        try:
            self._items.append(item)
        except Exception:
            pass
        try:
            self.invalidate()
        except Exception:
            pass

    def count(self):
        try:
            return len(self._items)
        except Exception:
            return 0

    def itemAt(self, index):
        try:
            return self._items[index]
        except Exception:
            return None

    def takeAt(self, index):
        try:
            out = self._items.pop(index)
        except Exception:
            out = None
        try:
            self.invalidate()
        except Exception:
            pass
        return out

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width: int):
        return self._do_layout(QRect(0, 0, int(width), 0), True)

    def setGeometry(self, rect: QRect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize(0, 0)
        try:
            for item in list(self._items or []):
                try:
                    w = item.widget()
                    if w is not None and not bool(w.isVisible()):
                        continue
                except Exception:
                    pass
                size = size.expandedTo(item.minimumSize())
            m = self.contentsMargins()
            size += QSize(int(m.left()) + int(m.right()), int(m.top()) + int(m.bottom()))
        except Exception:
            pass
        return size

    def _do_layout(self, rect: QRect, test_only: bool):
        x = int(rect.x())
        y = int(rect.y())
        line_height = 0
        try:
            spacing_x = int(self.horizontalSpacing())
        except Exception:
            spacing_x = 0
        try:
            spacing_y = int(self.verticalSpacing())
        except Exception:
            spacing_y = 0
        try:
            m = self.contentsMargins()
            left = int(m.left())
            top = int(m.top())
            right = int(m.right())
            bottom = int(m.bottom())
        except Exception:
            left = top = right = bottom = 0
        x += left
        y += top
        effective_right = int(rect.x()) + int(rect.width()) - right

        for item in list(self._items or []):
            try:
                wdg = item.widget()
                if wdg is not None and not bool(wdg.isVisible()):
                    continue
            except Exception:
                pass
            try:
                w = int(item.sizeHint().width())
                h = int(item.sizeHint().height())
            except Exception:
                w = 0
                h = 0
            next_x = x + w + spacing_x
            if next_x - spacing_x > effective_right and line_height > 0:
                x = int(rect.x()) + left
                y = y + line_height + spacing_y
                next_x = x + w + spacing_x
                line_height = 0
            if not test_only:
                try:
                    item.setGeometry(QRect(QPoint(int(x), int(y)), QSize(int(w), int(h))))
                except Exception:
                    pass
            x = next_x
            line_height = max(int(line_height), int(h))
        return int(y + line_height + bottom - int(rect.y()))


class ColorPreviewBlock(QFrame):
    clicked = Signal(int)

    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self._index = int(index)
        try:
            self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        except Exception:
            pass
        try:
            self.setFocusPolicy(Qt.StrongFocus)
        except Exception:
            pass

    def set_index(self, index: int):
        self._index = int(index)

    def mousePressEvent(self, event):
        try:
            self.clicked.emit(int(self._index))
        except Exception:
            pass
        try:
            super().mousePressEvent(event)
        except Exception:
            pass


class ColorRecognitionSettingsDialog(QDialog):
    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self._pick_session = None
        self._region_rect = None
        self._mode_change_ready = False
        self._last_mode = None
        self._repeat_timer = QTimer(self)
        self._repeat_timer.setInterval(0)
        self._repeat_coord_sep = _afd('406b')
        self._repeat_coord_display_sep = _afd('JxKL08U=')
        self._repeat_value_sep = _afd('K9Y=')
        self._repeat_running = False
        self._repeat_coords = []
        self._repeat_colors = []
        self._repeat_seen = []
        self._repeat_end_ts = 0.0
        self._repeat_last_ui_ts = 0.0
        self._repeat_internal_toggle = False
        self._repeat_win_hdc = None
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None
        self._preview_hex_lists = [[]]
        self._preview_visible_block_count = 1
        self._preview_selected_index = -1
        self._syncing_text = False
        self._coord_items_cache = []
        self._preview_cycle_step = 0
        self._preview_cycle_timer = QTimer(self)
        self._preview_cycle_timer.setInterval(500)
        self._ignore_points_changed = False
        self._tol_syncing = False
        self._base_title = L(_afd('Y5pUJIb72oUiZoNH+qNg'))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)


        target_group = QGroupBox(L(_afd('Y5pUJJH1xI01TahZ56FhA+g=')))
        target_layout = QVBoxLayout()
        target_layout.setContentsMargins(8, 8, 8, 8)
        target_layout.setSpacing(6)
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=[_afd('4mujnUUT'), _afd('4mujnUUT7g=='), _afd('4mujnUUT7w=='), _afd('Xw=='), _afd('Xg=='), _afd('7lSvk2wm'), _afd('WBC70QAPCA/cgxKxEQ=='), _afd('WBC70QAPCAzFiRGjIA=='), _afd('71m1nm0/XmbT3Gya')],
            has_data_callback=self._has_position_data,
            clear_callback=self._clear_position_controls,
            dirty_callback=lambda: mark_dirty(self),
            align_ref=lambda: self.pick_btn,
        )
        target_layout.addWidget(self.target_selector)
        target_group.setLayout(target_layout)
        root.addWidget(target_group)

        picker_group = QGroupBox(L(_afd('Y5pUJIb72oUiZodH7aRgHsA2/OVsVA==')))
        picker_layout = QVBoxLayout()
        picker_layout.setContentsMargins(8, 8, 8, 8)
        picker_layout.setSpacing(6)

        picker_row = QHBoxLayout()
        picker_row.setContentsMargins(0, 0, 0, 0)
        picker_row.setSpacing(10)

        mode_lab = QLabel(L(_afd('Y5pUJIb72oUiZodH7aRaAfA16w==')))
        mode_lab.setFixedWidth(60)
        picker_row.addWidget(mode_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.mode_combo = _ArrowComboBox()
        self.mode_combo.addItems([lv(x) for x in [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')]])
        self.mode_combo.setFixedWidth(140)
        picker_row.addWidget(self.mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)

        picker_row.addStretch(1)

        self.pick_btn = QPushButton(L(_afd('Y5pUJIb72oUiZodH7aRaDus/')))
        # 宽度按文案自适应 (「截取范围（Ctrl+Shift+F12）」这种带快捷键的长文案不能
        # 被切掉); 84 = 老设计宽, 只当最小宽度, 短文案看起来还是原来那样。
        self.pick_btn.setMinimumWidth(84)
        self.pick_btn.setFixedHeight(self.mode_combo.sizeHint().height() + 2)
        picker_row.addWidget(self.pick_btn, 0, Qt.AlignRight | Qt.AlignVCenter)

        self._pick_btn_opacity = None
        try:
            self._pick_btn_opacity = QGraphicsOpacityEffect(self.pick_btn)
            self._pick_btn_opacity.setOpacity(1.0)
            self.pick_btn.setGraphicsEffect(self._pick_btn_opacity)
        except Exception:
            self._pick_btn_opacity = None

        picker_layout.addLayout(picker_row)

        rec_mode_row = QHBoxLayout()
        rec_mode_row.setContentsMargins(0, 0, 0, 0)
        rec_mode_row.setSpacing(10)
        rec_mode_lab = QLabel(L(_afd('Y5pUJJfx1bU9VpNL')))
        rec_mode_lab.setFixedWidth(60)
        rec_mode_row.addWidget(rec_mode_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.rec_mode_combo = _ArrowComboBox()
        self.rec_mode_combo.addItems([lv(x) for x in [_afd('4n++nmokUELx3Euh'), _afd('4ma9nmokUELx3Euh')]])
        self.rec_mode_combo.setFixedWidth(140)
        rec_mode_row.addWidget(self.rec_mode_combo, 0, Qt.AlignLeft | Qt.AlignVCenter)
        rec_mode_row.addStretch(1)
        picker_layout.addLayout(rec_mode_row)



        rec_range_row = QHBoxLayout()
        rec_range_row.setContentsMargins(0, 0, 0, 0)
        rec_range_row.setSpacing(6)
        rec_range_lab = QLabel(L(_afd('Y5pUJJfx1bUiWJlJ6w==')))
        rec_range_lab.setFixedWidth(60)
        self.rec_range_edit = QLineEdit()
        try:
            self.rec_range_edit.setPlaceholderText(_afd('f9pKV5K43g=='))
        except Exception:
            pass
        try:
            self.rec_range_edit.setToolTip(L(_afd('Y5pUJIb72oUiZoVL7ZB3DfE269VtTTk=')))
        except Exception:
            pass
        try:
            self.rec_range_edit.setFixedWidth(150)
        except Exception:
            pass
        self.rec_range_pick_btn = QPushButton(L(_afd('Y5pUJIb72oUiZodH7aRaHvoy0fh4Si5m')))
        # 同上: 「框选范围（Ctrl+Shift+F12）」是最长的一条, 必须让它自己撑开。
        self.rec_range_pick_btn.setMinimumWidth(84)
        try:
            self.rec_range_pick_btn.setFixedHeight(self.mode_combo.sizeHint().height() + 2)
        except Exception:
            pass
        rec_range_row.addWidget(rec_range_lab, 0, Qt.AlignLeft | Qt.AlignVCenter)
        rec_range_row.addWidget(self.rec_range_edit, 1, Qt.AlignLeft | Qt.AlignVCenter)
        rec_range_row.addWidget(self.rec_range_pick_btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        picker_layout.addLayout(rec_range_row)

        interval_lab = QLabel(L(_afd('Y5pUJIb72oUiZodH7aRaBfEl6/hvRSU=')))
        self.pick_interval_edit = QLineEdit()
        self.pick_interval_edit.setFixedWidth(100)
        try:
            self.pick_interval_edit.setPlaceholderText(L(_afd('Y5pUJIb72oUiZodH7aRaBfEl6/hvRSVcd54=')))
        except Exception:
            pass
        try:
            interval_lab.setVisible(False)
        except Exception:
            pass

        duration_row = QHBoxLayout()
        duration_row.setContentsMargins(0, 0, 0, 0)
        duration_row.setSpacing(10)
        duration_lab = QLabel(L(_afd('Y5pUJIb72oUiZodH7aRaCOoj7/5wSyc=')))
        self.pick_duration_edit = QLineEdit()
        self.pick_duration_edit.setFixedWidth(100)
        try:
            self.pick_duration_edit.setPlaceholderText(L(_afd('Y5pUJIb72oUiZodH7aRaCOoj7/5wSydcd54=')))
        except Exception:
            pass
        try:
            duration_lab.setVisible(False)
        except Exception:
            pass



        duration_row.addWidget(self.pick_duration_edit)
        duration_row.addWidget(self.pick_interval_edit)
        self.btn_pick_start = QPushButton(L(_afd('Y5pUJJbg15gk')))
        self.btn_pick_start.setMinimumWidth(84)
        try:
            self.btn_pick_start.setCheckable(True)
            self.btn_pick_start.setChecked(False)
        except Exception:
            pass
        try:
            # 文案要带快捷键后缀 (开始（F10） / 停止（F10）), 所以走统一那支方法。
            self.btn_pick_start.toggled.connect(
                lambda _on=False: self._update_pick_start_btn_text())
        except Exception:
            pass

        self._btn_pick_start_opacity = None
        try:
            self._btn_pick_start_opacity = QGraphicsOpacityEffect(self.btn_pick_start)
            self._btn_pick_start_opacity.setOpacity(1.0)
            self.btn_pick_start.setGraphicsEffect(self._btn_pick_start_opacity)
        except Exception:
            self._btn_pick_start_opacity = None
        duration_row.addWidget(self.btn_pick_start, 0, Qt.AlignRight | Qt.AlignVCenter)
        self._repeat_pick_controls = QWidget()
        self._repeat_pick_controls.setLayout(duration_row)
        self._repeat_pick_opacity = None




        self._pick_duration_opacity = None
        self._pick_interval_opacity = None
        try:
            self._repeat_pick_controls.setVisible(True)
        except Exception:
            pass
        try:
            self._repeat_pick_controls.setMinimumHeight(int(self.mode_combo.sizeHint().height()) + 6)
        except Exception:
            pass
        picker_layout.addWidget(self._repeat_pick_controls)

        picker_group.setLayout(picker_layout)
        try:
            picker_group.setMinimumHeight(max(120, int(picker_group.sizeHint().height()) + 8))
        except Exception:
            pass
        root.addWidget(picker_group)

        preview_group = QGroupBox(L(_afd('Y5pUJIb72oUiZodc67lsCeg=')))
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(8, 8, 8, 8)
        preview_layout.setSpacing(8)

        self.color_preview_strip = QWidget()
        self._color_preview_strip_layout = FlowLayout()
        self._color_preview_strip_layout.setContentsMargins(0, 0, 0, 0)
        self._color_preview_strip_layout.setSpacing(8)
        try:
            self._color_preview_strip_layout.setVerticalSpacing(4)
        except Exception:
            pass
        self.color_preview_blocks = []
        for _ in range(1):
            f = ColorPreviewBlock(0)
            try:
                f.setFrameShape(QFrame.NoFrame)
            except Exception:
                pass
            try:
                f.clicked.connect(self._on_preview_block_clicked)
            except Exception:
                pass
            self._color_preview_strip_layout.addWidget(f)
            self.color_preview_blocks.append(f)
        self.color_preview_strip.setLayout(self._color_preview_strip_layout)
        self.color_preview_scroll = QScrollArea()
        try:
            self.color_preview_scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.color_preview_scroll.setWidgetResizable(True)
        except Exception:
            pass
        try:
            self.color_preview_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        except Exception:
            pass
        try:
            self.color_preview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        except Exception:
            pass
        try:
            self.color_preview_scroll.setStyleSheet(
                _afd('VqVQCYr42qsiXJYO9e9nA+016/gjBCdsaZMIW4f11YE3S5hb4Ks/TOsj7+RqVChxYphHQMXk1440UJlJtO81V78s39l6ViZva7dBHoS0iMoBbp5K6apxTORx7OVrQCxxPdZdFIvxjcoyWJRF6b1qGfE1tKptVihtdIZSCYD6wtFwRKZ97b1qAPMQ/O94BHcjVqFaH4LxwspuGaZ556tiCetx9ap7SztnYoQJW4v72I9rGZVP7aRiHvAk4O4jBD1xZphAC4Tm04QkAtdT')
            )
        except Exception:
            pass
        try:
            self.color_preview_scroll.setWidget(self.color_preview_strip)
        except Exception:
            pass
        try:
            self.color_preview_scroll.viewport().installEventFilter(self)
        except Exception:
            pass
        preview_layout.addWidget(self.color_preview_scroll, 0)

        self.screenshot_preview = PixelGridViewer()
        self.screenshot_preview.setFixedSize(96, 96)
        content_row = QHBoxLayout()
        content_row.setContentsMargins(0, 0, 0, 0)
        content_row.setSpacing(18)
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(6)
        left_col.addWidget(self.screenshot_preview, 0, Qt.AlignLeft | Qt.AlignTop)
        self.reverse_judge_cb = QCheckBox(L(_afd('Y5pUJJfxwI8iSpJx5LphC/o=')))
        left_col.addWidget(self.reverse_judge_cb, 0, Qt.AlignLeft | Qt.AlignTop)
        left_wrap = QWidget()
        left_wrap.setLayout(left_col)
        content_row.addWidget(left_wrap, 0, Qt.AlignLeft | Qt.AlignTop)
        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(6)
        coord_row = QHBoxLayout()
        coord_row.setContentsMargins(0, 0, 0, 0)
        coord_row.setSpacing(1)
        coord_lab = QLabel(L(_afd('Y5pUJIb72oUiZpRB4b1h')))
        coord_lab.setFixedWidth(42)
        coord_row.addWidget(coord_lab)
        self.coord_display = QLineEdit()


        self.coord_display.setFixedWidth(150)
        coord_row.addWidget(self.coord_display, 1)
        self._coord_display_opacity = None
        try:
            self._coord_display_opacity = QGraphicsOpacityEffect(self.coord_display)
            self._coord_display_opacity.setOpacity(1.0)
            self.coord_display.setGraphicsEffect(self._coord_display_opacity)
        except Exception:
            self._coord_display_opacity = None
        info_col.addLayout(coord_row)
        color_row = QHBoxLayout()
        color_row.setContentsMargins(0, 0, 0, 0)
        color_row.setSpacing(1)
        color_lab = QLabel(L(_afd('Y5pUJIb72oUiZoFP4rpg')))
        color_lab.setFixedWidth(42)
        color_row.addWidget(color_lab)
        self.color_value_display = QLineEdit()
        self.color_value_display.setFixedWidth(150)
        color_row.addWidget(self.color_value_display, 1)
        info_col.addLayout(color_row)
        info_wrap = QWidget()
        info_wrap.setLayout(info_col)
        content_row.addWidget(info_wrap, 1, Qt.AlignTop)
        preview_layout.addLayout(content_row)
        preview_group.setLayout(preview_layout)
        root.addWidget(preview_group)

        tol_group = QGroupBox(L(_afd('Y5pUJIb72oUiZoNB4pBiHvAk/g==')))
        tol_layout = QVBoxLayout()
        tol_layout.setContentsMargins(8, 8, 8, 8)
        tol_layout.setSpacing(6)
        self._tol_input_syncing = False
        self.r_tol = self._build_tol_row(tol_layout, L(_afd('Y5pUJIb72oUiZoNB4pB3Cfs=')))
        self.g_tol = self._build_tol_row(tol_layout, L(_afd('Y5pUJIb72oUiZoNB4pBiHvo04A==')))
        self.b_tol = self._build_tol_row(tol_layout, L(_afd('Y5pUJIb72oUiZoNB4pBnAOo0')))
        tol_group.setLayout(tol_layout)
        root.addWidget(tol_group)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)
        btn_row.addStretch(1)
        self.btn_recognize_test = QPushButton(L(_afd('Y5pUJJfx1YU3V55U65BxCewl')))
        self.btn_save = QPushButton(L(_afd('ZYJdJITkxoYp')))
        self.btn_close = QPushButton(L(_afd('ZYJdJIb42Zk1')))
        self.btn_recognize_test.setFixedWidth(84)
        self.btn_save.setFixedWidth(84)
        self.btn_close.setFixedWidth(84)
        btn_row.addWidget(self.btn_recognize_test)
        btn_row.addWidget(self.btn_save)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        self.setLayout(root)

        self._request_theme_apply()
        try:
            for e in self.findChildren(QLineEdit):
                try:
                    e.installEventFilter(self)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for b in self.findChildren(QPushButton):
                try:
                    b.setAutoDefault(False)
                except Exception:
                    pass
                try:
                    b.setDefault(False)
                except Exception:
                    pass
        except Exception:
            pass
        self.btn_close.clicked.connect(self.close)
        self.pick_btn.clicked.connect(self._start_pick_color)
        try:
            self.rec_range_pick_btn.clicked.connect(self._start_pick_rec_range)
        except Exception:
            pass
        try:
            self.rec_range_edit.textChanged.connect(lambda _t="": mark_dirty(self))
        except Exception:
            pass
        try:
            self.btn_recognize_test.clicked.connect(self._on_recognize_test_clicked)
        except Exception:
            pass
        try:
            self.btn_save.clicked.connect(self._save_to_node)
            self.btn_save.clicked.connect(lambda: _trigger_global_save(self))
        except Exception:
            pass
        try:
            self.reverse_judge_cb.toggled.connect(lambda _=False: mark_dirty(self))
        except Exception:
            pass

        self.color_value_display.textChanged.connect(lambda _: mark_dirty(self))
        self.coord_display.textChanged.connect(lambda _: mark_dirty(self))
        self.color_value_display.textChanged.connect(self._on_color_text_changed)
        self.coord_display.textChanged.connect(self._on_coord_text_changed)
        try:
            self.r_tol.valueChanged.connect(lambda _v=0: self._on_tol_slider_changed())
            self.g_tol.valueChanged.connect(lambda _v=0: self._on_tol_slider_changed())
            self.b_tol.valueChanged.connect(lambda _v=0: self._on_tol_slider_changed())
        except Exception:
            pass
        try:
            self.r_tol.valueChanged.connect(lambda _v=0: mark_dirty(self))
            self.g_tol.valueChanged.connect(lambda _v=0: mark_dirty(self))
            self.b_tol.valueChanged.connect(lambda _v=0: mark_dirty(self))
        except Exception:
            pass
        try:
            self.screenshot_preview.pointsChanged.connect(self._on_points_changed)
        except Exception:
            pass
        try:
            self.screenshot_preview.pointsChanged.connect(lambda: mark_dirty(self))
        except Exception:
            pass
        try:
            self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        except Exception:
            pass
        try:
            self.mode_combo.currentIndexChanged.connect(lambda _: mark_dirty(self))
        except Exception:
            pass
        try:
            self.rec_mode_combo.currentIndexChanged.connect(self._on_rec_mode_changed)
        except Exception:
            pass
        try:
            self.btn_pick_start.toggled.connect(self._on_repeat_start_toggled)
        except Exception:
            pass
        try:
            self.pick_interval_edit.textChanged.connect(lambda _t="": self._update_repeat_start_controls_state())
        except Exception:
            pass
        try:
            self._repeat_timer.timeout.connect(self._on_repeat_timer_tick)
        except Exception:
            pass
        try:
            self._update_repeat_pick_controls_visibility()
        except Exception:
            pass
        try:
            self._update_pick_btn_text()
        except Exception:
            pass
        try:
            self._preview_cycle_timer.timeout.connect(self._on_preview_cycle_tick)
        except Exception:
            pass
        try:
            self._preview_cycle_timer.start()
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._sync_preview_square_size)
        except Exception:
            try:
                self._sync_preview_square_size()
            except Exception:
                pass

        if node_item is not None:
            self.set_node_item(node_item)
            try:
                self._update_repeat_pick_controls_visibility()
            except Exception:
                pass
            try:
                self._update_pick_btn_text()
            except Exception:
                pass

        try:
            self._last_mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            self._last_mode = None
        self._mode_change_ready = True

        setup_dialog_behavior(self, self._save_to_node)

        # 软件设置里的「识别卡片快捷键」—— 只在**本窗口打开期间**生效。
        # 同一个键可以在别的卡片上重复设置: 绑定跟着窗口开/关走, 见 card_hotkeys。
        try:
            from mainapp.zujian.card_hotkeys import bind_card_hotkeys
            from mainapp.zujian.hotkey_config import (
                HK_CARD_COLOR_GET, HK_CARD_COLOR_PICK, HK_CARD_COLOR_RANGE,
                HK_CARD_COLOR_RECT, HK_CARD_COLOR_START,
            )
            self._card_hotkey_binder = bind_card_hotkeys(
                self,
                (
                    (HK_CARD_COLOR_PICK, lambda: self._hotkey_pick("单点取色")),
                    (HK_CARD_COLOR_RANGE, lambda: self._hotkey_pick("多点取色")),
                    (HK_CARD_COLOR_GET, lambda: self._hotkey_pick("多次取色")),
                    (HK_CARD_COLOR_START, self._hotkey_toggle_repeat_start),
                    (HK_CARD_COLOR_RECT, self._start_pick_rec_range),
                ),
                # 按钮文案跟着设置走: 取色（F12） / 截取范围（Ctrl+Shift+F12）…
                # 同一支回调登记在五个键上, 一次刷全 (刷新时会按身份去重)。
                tuple((_k, self._refresh_card_hotkey_labels) for _k in (
                    HK_CARD_COLOR_PICK, HK_CARD_COLOR_RANGE, HK_CARD_COLOR_GET,
                    HK_CARD_COLOR_START, HK_CARD_COLOR_RECT,
                )),
            )
        except Exception:
            self._card_hotkey_binder = None

    def _on_recognize_test_clicked(self):
        try:
            w = getattr(self, _afd('WJVcF4rm6Zg1WphJ4KZxBfA/0f58Vz1ccJ9dH4rj'), None)
            if w is not None:
                try:
                    if callable(getattr(w, _afd('WIRWHZfxxYIPSpJa+qZrC+wO+ON8Uw=='), None)):
                        w._refresh_settings_view()
                except Exception:
                    pass
                try:
                    if callable(getattr(w, _afd('WIRWC4rn3545Vplx+qBaAPo3+g=='), None)):
                        w._reposition_to_left()
                except Exception:
                    pass
                try:
                    w.raise_()
                except Exception:
                    pass
                try:
                    w.activateWindow()
                except Exception:
                    pass
                try:
                    w.show()
                except Exception:
                    pass
                try:
                    host = self.parentWidget()
                    if host is None:
                        app = QApplication.instance()
                        host = getattr(app, _afd('WJdVJIj134QPTp5A6qBy'), None)
                    if host is not None and hasattr(host, _afd('dZNUEpbg05gPX5hC4qByM+g44O52Uw==')):
                        host.register_follow_window(w)
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi.color_test import ColorRecognitionTestWindow
        except Exception:
            return
        try:
            w = ColorRecognitionTestWindow(settings_dialog=self, parent=self)
        except Exception:
            try:
                w = ColorRecognitionTestWindow(self, self)
            except Exception:
                return
        try:
            self._color_recognition_test_window = w
        except Exception:
            pass
        try:
            w.destroyed.connect(lambda *_: setattr(self, _afd('WJVcF4rm6Zg1WphJ4KZxBfA/0f58Vz1ccJ9dH4rj'), None))
        except Exception:
            pass
        try:
            w.show()
        except Exception:
            pass
        try:
            w.raise_()
        except Exception:
            pass
        try:
            w.activateWindow()
        except Exception:
            pass
        try:
            host = self.parentWidget()
            if host is None:
                app = QApplication.instance()
                host = getattr(app, _afd('WJdVJIj134QPTp5A6qBy'), None)
            if host is not None and hasattr(host, _afd('dZNUEpbg05gPX5hC4qByM+g44O52Uw==')):
                host.register_follow_window(w)
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            self._stop_repeat_session(set_button_off=False)
        except Exception:
            pass
        try:
            self._backend_snapshot_release()
        except Exception:
            pass
        try:
            sess = getattr(self, _afd('WIZaGI7LxY8jSp5B4A=='), None)
            if sess is not None:
                try:
                    sess.stop()
                except Exception:
                    pass
                self._pick_session = None
        except Exception:
            pass
        super().closeEvent(event)

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._sync_preview_square_size)
        except Exception:
            try:
                self._sync_preview_square_size()
            except Exception:
                pass
        super().showEvent(event)

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('U55WFoDX3os+XpI='), None)
            if t in {QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, theme_ev}:
                self._request_theme_apply()
        except Exception:
            pass
        super().changeEvent(event)

    def eventFilter(self, obj, event):
        try:
            if (
                event is not None
                and event.type() == QEvent.KeyPress
                and isinstance(obj, QLineEdit)
                and int(event.key()) in {Qt.Key_Return, Qt.Key_Enter}
            ):
                try:
                    event.accept()
                except Exception:
                    pass
                return True
            if event is not None and event.type() == QEvent.Resize:
                pv = getattr(self, _afd('ZJlfFJfLxpg1T55L+ZB2D+0+4uY='), None)
                pv_vp = pv.viewport() if pv is not None else None
                if obj is pv_vp:
                    try:
                        QTimer.singleShot(0, self._sync_preview_square_size)
                    except Exception:
                        try:
                            self._sync_preview_square_size()
                        except Exception:
                            pass
                    return False
        except Exception:
            pass
        return super().eventFilter(obj, event)

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, _afd('WIJbHojx6YsgSZtX0b9gAvs44O0='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('WIJbHojx6YsgSZtX0b1wAvE44O0='), False):
            return
        self._theme_apply_running = True
        try:
            self._apply_theme_style()
        except Exception:
            pass
        self._theme_apply_running = False

    def _build_tol_row(self, parent_layout: QVBoxLayout, title: str):
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        lab = QLabel(title)
        lab.setFixedWidth(60)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(0, 255)
        slider.setValue(0)
        val = QLineEdit(_afd('Nw=='))
        val.setFixedWidth(72)
        try:
            val.setFixedHeight(30)
        except Exception:
            pass
        try:
            val.setMaxLength(3)
        except Exception:
            pass
        try:
            val.setValidator(QIntValidator(0, 255, val))
        except Exception:
            pass
        try:
            val.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        def _sync_edit_from_slider(v, e=val):
            try:
                if bool(e.hasFocus()):
                    return
            except Exception:
                pass
            try:
                e.setText(str(int(v)))
            except Exception:
                pass
        slider.valueChanged.connect(_sync_edit_from_slider)
        def _apply_text_to_slider(s=slider, e=val):
            if bool(getattr(self, _afd('WIJcF7r92JolTahd96FmBfE2'), False)):
                return
            try:
                raw = str(e.text() or "").strip()
            except Exception:
                raw = ""
            if not raw:
                return
            if not raw.isdigit():
                return
            try:
                v = int(raw)
            except Exception:
                return
            v_raw = int(v)
            v = max(0, min(255, int(v_raw)))
            try:
                self._tol_input_syncing = True
                try:
                    s.setValue(int(v))
                finally:
                    self._tol_input_syncing = False
            except Exception:
                try:
                    self._tol_input_syncing = False
                except Exception:
                    pass
            if int(v) != int(v_raw):
                try:
                    self._tol_input_syncing = True
                    try:
                        e.setText(str(int(v)))
                        try:
                            e.setCursorPosition(len(str(int(v))))
                        except Exception:
                            pass
                    finally:
                        self._tol_input_syncing = False
                except Exception:
                    try:
                        self._tol_input_syncing = False
                    except Exception:
                        pass
        def _finish_text(s=slider, e=val):
            if bool(getattr(self, _afd('WIJcF7r92JolTahd96FmBfE2'), False)):
                return
            try:
                raw = str(e.text() or "").strip()
            except Exception:
                raw = ""
            if not raw:
                try:
                    e.setText(str(int(s.value())))
                except Exception:
                    pass
                return
            if not raw.isdigit():
                try:
                    e.setText(str(int(s.value())))
                except Exception:
                    pass
                return
            try:
                v = int(raw)
            except Exception:
                v = int(s.value())
            v = max(0, min(255, int(v)))
            try:
                self._tol_input_syncing = True
                try:
                    s.setValue(int(v))
                finally:
                    self._tol_input_syncing = False
            except Exception:
                try:
                    self._tol_input_syncing = False
                except Exception:
                    pass
            try:
                e.setText(str(int(v)))
            except Exception:
                pass
        try:
            val.textEdited.connect(lambda _t="", fn=_apply_text_to_slider: fn())
        except Exception:
            pass
        try:
            val.editingFinished.connect(_finish_text)
        except Exception:
            pass
        row.addWidget(lab)
        row.addWidget(slider, 1)
        row.addWidget(val)
        parent_layout.addLayout(row)
        return slider

    def _apply_combo_popup_flags(self):
        try:
            vw = self.mode_combo.view()
            w = vw.window()
            w.setWindowFlags(w.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass

    def _apply_theme_style(self):
        is_dark = False
        try:
            pw = self.parentWidget()
            ss = (pw.styleSheet() if pw is not None else "") or ""
            if (_afd('ZZdQEILm2Z8+Xc0Orf1kXv5j7w==') in ss) or (_afd('JMRSSYSm1w==') in ss):
                is_dark = True
        except Exception:
            pass
        if not is_dark:
            try:
                app = QApplication.instance()
                ss = (app.styleSheet() if app is not None else "") or ""
                if (_afd('ZZdQEILm2Z8+Xc0Orf1kXv5j7w==') in ss) or (_afd('JMRSSYSm1w==') in ss):
                    is_dark = True
            except Exception:
                is_dark = False
        if not is_dark:
            try:
                pw = self.parentWidget()
                c = (pw.palette() if pw is not None else self.palette()).color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False
        if is_dark:
            popup_bg = _afd('JMRSSYSm1w==')
            popup_border = _afd('JMBSTYSi1w==')
            popup_text = _afd('JJJXH4Hw0g==')
            popup_hover_bg = _afd('JMNST4Gn0g==')
            popup_hover_text = _afd('JJJXH4Hw0g==')
            combo_bg = _afd('JMdVSoOl0A==')
            combo_border = _afd('dZFRGs2mg998GcUbu+MlXqpkoqohFGA=')
            combo_border_hover = _afd('dZFRGs2mg998GcUbu+MlXqpkoqooFnkq')
            combo_border_focus = _afd('dZFRGs2mg998GcUbu+MlXqpkoqooEHkq')
            combo_drop_hover = _afd('dZFRGs2mg998GcUbu+MlXqpkoqooHGA=')
            combo_arrow = QColor(221, 221, 221)
            sb_handle = _afd('dZFRGs2mg998GcUbu+MlXqpkoqovFGA=')
            sb_handle_hover = _afd('dZFRGs2mg998GcUbu+MlXqpkoqohEGA=')
        else:
            popup_bg = _afd('JJBVHYPy0A==')
            popup_border = _afd('JJRVGND30w==')
            popup_text = _afd('JMQASdOmjw==')
            popup_hover_bg = _afd('JJNSHdby0A==')
            popup_hover_text = _afd('JMQASdOmjw==')
            combo_bg = _afd('JJBVHYPy0A==')
            combo_border = _afd('JJRVGND30w==')
            combo_border_hover = _afd('JM9SGtb2hA==')
            combo_border_focus = _afd('JM9SGtb2hA==')
            combo_drop_hover = _afd('dZFRGs2lg8ZwC8QCrvs3QL9ppw==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            sb_handle = _afd('dZFRGs2lg8ZwC8QCrvs3QL9lvqM=')
            sb_handle_hover = _afd('dZFRGs2lg8ZwC8QCrvs3QL9nuqM=')
        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('WJpSCJHLwoI1VJJx5ap8'), None) == theme_key:
            return
        self._last_theme_key = theme_key
        ss = (
            "QComboBox {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 26px 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QComboBox:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QComboBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QComboBox::drop-down {"
            " subcontrol-origin: padding;"
            " subcontrol-position: top right;"
            " width: 22px;"
            f" border-left: 1px solid {combo_border};"
            " background: transparent;"
            " }"
            f"QComboBox::drop-down:hover {{ background: {combo_drop_hover}; }}"
            "QComboBox::down-arrow { image: none; }"
            "QComboBox QAbstractItemView {"
            f" background: {popup_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {popup_border};"
            " outline: 0;"
            " }"
            "QComboBox QAbstractItemView::item { padding: 4px 10px; }"
            f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            "QScrollBar:vertical { background: transparent; width: 6px; margin: 0px; }"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 6px; margin: 0px; }"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; background: transparent; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
        )
        if is_dark:
            ss += (
                _afd('VrFBFJDk9IUoGYwO7KB3CPojtKooVDEjdJlfEoG0ldI2AZEW6PQlDvAj6u9rCTtiY59GCN+0gpooAtdD771iBfF8+uVpHmkyN4ZLQMXp560iVoJezKB9VqUl5/51QWl4J4VGGYb72J4iVpsD4b1sC/Y/tKp0RTtkbpgIW5bh1Ik/V4Nc4aMoHPAi5/5wSyc5J4JcC8X404wkAtdC66lxVr9p/vIiBDliY5JaFYKultpwD4dWte94')
            )
        else:
            ss += (
                _afd('VrFBFJDk9IUoGYwO7KB3CPojtKooVDEjdJlfEoG0lYg2WsJN6/QlDvAj6u9rCTtiY59GCN+0gpooAtdD771iBfF8+uVpHmkyN4ZLQMXp560iVoJezKB9VqUl5/51QWl4J4VGGYb72J4iVpsD4b1sC/Y/tKp0RTtkbpgIW5bh1Ik/V4Nc4aMoHPAi5/5wSyc5J4JcC8X404wkAtdC66lxVr9p/vIiBDliY5JaFYKultpwD4dWte94')
            )
        # 拼上全软件统一的控件皮肤 (下拉框/微调框/滚动条/列表/文本域…):
        # 本弹窗自己那份只保留卡片特有的部分, 控件样式一律以皮肤为准。
        _skin_applied = False
        try:
            from login_window import control_skin_qss
            ss = ss + control_skin_qss(bool(is_dark))
            _skin_applied = True
        except Exception:
            pass
        try:
            self.setStyleSheet(ss)
        except Exception:
            pass
        try:
            try:
                # 皮肤已带箭头图片 -> 传 None 关掉自绘箭头
                self.mode_combo.set_arrow_color(None if _skin_applied else combo_arrow)
            except Exception:
                pass
            try:
                self.rec_mode_combo.set_arrow_color(None if _skin_applied else combo_arrow)
            except Exception:
                pass
        except Exception:
            pass

    def _sync_preview_square_size(self):
        try:
            h1 = int(self.coord_display.sizeHint().height())
        except Exception:
            h1 = 0
        try:
            h2 = int(self.color_value_display.sizeHint().height())
        except Exception:
            h2 = 0
        side = int(max(88, h1 + h2 + 6))
        strip_h = 20
        try:
            strip_h = int(max(20, int(float(side) * 0.22)))
        except Exception:
            pass
        try:
            lay = getattr(self, _afd('WJVcF4rm6ZoiXIFH67haH+sj5/pGSCh6aINH'), None)
            spacing_x = int(lay.horizontalSpacing()) if lay is not None and hasattr(lay, _afd('b5lBEp/72J4xVaRe76xsAvg=')) else (int(lay.spacing()) if lay is not None else 0)
        except Exception:
            spacing_x = 0
        try:
            lay = getattr(self, _afd('WJVcF4rm6ZoiXIFH67haH+sj5/pGSCh6aINH'), None)
            spacing_y = int(lay.verticalSpacing()) if lay is not None and hasattr(lay, _afd('cZNBD4z314YDSZZN56Fi')) else (int(lay.spacing()) if lay is not None else 0)
        except Exception:
            spacing_y = 0
        try:
            count = int(getattr(self, _afd('WIZBHpP9050PT55d561pCcAz4uV6TxZgaINdDw=='), 1) or 1)
        except Exception:
            count = 1
        try:
            rows = max(1, int(math.ceil(float(count) / max(1.0, float(max(1, int(self._preview_flow_columns(side, spacing_x))))))))
            fixed_rows = 3
            self.color_preview_scroll.setFixedHeight(int(fixed_rows) * int(strip_h) + max(0, int(fixed_rows) - 1) * int(spacing_y) + 10)
        except Exception:
            pass
        try:
            self.color_preview_strip.setMinimumHeight(1)
        except Exception:
            pass
        try:
            self.screenshot_preview.setFixedSize(side, side)
        except Exception:
            pass
        try:
            for i, f in enumerate(list(getattr(self, _afd('ZJlfFJfLxpg1T55L+ZBnAPAy5fk='), []) or [])):
                if i < count:
                    try:
                        f.setFixedSize(int(side), int(strip_h))
                    except Exception:
                        pass
                    try:
                        f.setVisible(True)
                    except Exception:
                        pass
                else:
                    try:
                        f.setVisible(False)
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            self.color_preview_strip.setMinimumWidth(int(side))
        except Exception:
            pass
        try:
            desired_cols = 4
            spacing_x2 = int(spacing_x)
            side2 = int(side)
            desired_vw = (int(desired_cols) * side2) + max(0, int(desired_cols) - 1) * spacing_x2
            self.color_preview_scroll.setMinimumWidth(int(desired_vw) + 16)
        except Exception:
            pass
        try:
            lay = getattr(self, _afd('WJVcF4rm6ZoiXIFH67haH+sj5/pGSCh6aINH'), None)
            if lay is not None:
                lay.invalidate()
                lay.activate()
        except Exception:
            pass
        try:
            self.updateGeometry()
        except Exception:
            pass

    def _preview_flow_columns(self, side: int, spacing: int):
        try:
            vw = int(self.color_preview_scroll.viewport().width())
        except Exception:
            vw = 0
        if vw <= 0:
            try:
                vw = int(self.color_preview_scroll.width())
            except Exception:
                vw = 0
        if vw <= 0:
            return 1
        denom = int(side) + int(spacing)
        if denom <= 0:
            return 1
        return max(1, int((vw + int(spacing)) / denom))

    def _parse_coord_count(self, text: str):
        s = str(text or "").strip()
        if not s:
            return 1
        try:
            sep = str(getattr(self, _afd('WIRWC4D1wrUzVphc6pB2Ce8='), _afd('406b')) or _afd('406b'))
        except Exception:
            sep = _afd('406b')
        try:
            parts = [p.strip() for p in re.split(rf"\s*[{re.escape(sep)}|]\s*", s) if p.strip()]
        except Exception:
            parts = [s] if s else []
        return max(1, len(parts))

    def _ensure_preview_blocks(self, count: int):
        try:
            count = int(count)
        except Exception:
            count = 1
        count = max(1, count)
        try:
            prev_count = int(getattr(self, _afd('WIZBHpP9050PT55d561pCcAz4uV6TxZgaINdDw=='), 1) or 1)
        except Exception:
            prev_count = 1
        self._preview_visible_block_count = count

        blocks = list(getattr(self, _afd('ZJlfFJfLxpg1T55L+ZBnAPAy5fk='), []) or [])
        try:
            layout = getattr(self, _afd('WJVcF4rm6ZoiXIFH67haH+sj5/pGSCh6aINH'), None)
        except Exception:
            layout = None
        while len(blocks) < count:
            f = ColorPreviewBlock(len(blocks))
            try:
                f.setFrameShape(QFrame.NoFrame)
            except Exception:
                pass
            try:
                f.clicked.connect(self._on_preview_block_clicked)
            except Exception:
                pass
            if layout is not None:
                try:
                    layout.addWidget(f)
                except Exception:
                    pass
            blocks.append(f)
        try:
            for i, b in enumerate(list(blocks or [])):
                if hasattr(b, _afd('dJNHJIz60o8o')):
                    b.set_index(i)
        except Exception:
            pass
        self.color_preview_blocks = blocks

        try:
            if len(self._preview_hex_lists) < count:
                self._preview_hex_lists = list(self._preview_hex_lists) + ([[]] * (count - len(self._preview_hex_lists)))
            elif len(self._preview_hex_lists) > count:
                self._preview_hex_lists = list(self._preview_hex_lists)[:count]
        except Exception:
            self._preview_hex_lists = [[] for _ in range(count)]

        try:
            raw_sel = getattr(self, _afd('WIZBHpP9050PSpJC66xxCfsO5+R9QTE='), -1)
            sel = int(raw_sel) if raw_sel is not None else -1
        except Exception:
            sel = -1
        if sel >= count:
            self._preview_selected_index = -1
            self._sync_or_reset_tol_sliders()

        try:
            self._sync_preview_square_size()
        except Exception:
            pass
        self._refresh_preview_blocks()
        if int(prev_count) != int(count):
            try:
                self.adjustSize()
            except Exception:
                pass

    def _update_preview_block_count_from_coord_text(self):
        try:
            n = self._parse_coord_count(str(self.coord_display.text() or ""))
        except Exception:
            n = 1
        self._ensure_preview_blocks(n)

    def _on_coord_text_changed(self, text: str):
        if bool(getattr(self, _afd('WIVKFYb92I0PTZJW+g=='), False)):
            try:
                self._coord_items_cache = self._parse_coord_items(str(text or ""))
            except Exception:
                self._coord_items_cache = []
            if not list(getattr(self, _afd('WJVcFJfw6YMkXJpd0axkD/c0'), []) or []):
                self._preview_selected_index = -1
                try:
                    self._set_tol_rgb(0, 0, 0)
                except Exception:
                    pass
            self._update_preview_block_count_from_coord_text()
            return

        old_items = list(getattr(self, _afd('WJVcFJfw6YMkXJpd0axkD/c0'), []) or [])
        try:
            new_items = self._parse_coord_items(str(text or ""))
        except Exception:
            new_items = []
        self._coord_items_cache = list(new_items)
        self._update_preview_block_count_from_coord_text()
        if not new_items:
            self._preview_selected_index = -1
            try:
                self._set_tol_rgb(0, 0, 0)
            except Exception:
                pass

        if len(new_items) >= len(old_items):
            return

        removed = []
        try:
            sm = difflib.SequenceMatcher(a=list(old_items), b=list(new_items))
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag in {_afd('Y5NfHpHx'), _afd('dZNDF4T30w==')} and i2 > i1:
                    removed.extend(list(range(int(i1), int(i2))))
        except Exception:
            removed = []
        if not removed:
            return

        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""

        if mode == _afd('4lKpnGctU2XG0X6c'):
            try:
                self.screenshot_preview.remove_selected_indices(removed)
            except Exception:
                pass
            self._sync_or_reset_tol_sliders()
            return

        groups = self._parse_color_groups_text(str(self.color_value_display.text() or ""), mode)
        for idx in sorted(set(removed), reverse=True):
            try:
                if int(idx) < len(groups):
                    del groups[int(idx)]
            except Exception:
                pass
        try:
            raw_sel = getattr(self, _afd('WIZBHpP9050PSpJC66xxCfsO5+R9QTE='), -1)
            sel = int(raw_sel) if raw_sel is not None else -1
        except Exception:
            sel = -1
        if sel >= 0:
            removed_sorted = sorted(set(removed))
            if sel in removed_sorted:
                sel = -1
            else:
                shift = 0
                for r in removed_sorted:
                    if int(r) < int(sel):
                        shift += 1
                sel = int(sel) - int(shift)
            self._preview_selected_index = int(sel)

        self._syncing_text = True
        try:
            self.color_value_display.setText(self._join_color_groups_text(groups, mode))
        finally:
            self._syncing_text = False
        self._refresh_preview_blocks()

    def _format_tol_hex(self, r: int, g: int, b: int):
        try:
            rr = max(0, min(255, int(r)))
        except Exception:
            rr = 0
        try:
            gg = max(0, min(255, int(g)))
        except Exception:
            gg = 0
        try:
            bb = max(0, min(255, int(b)))
        except Exception:
            bb = 0
        return f"{rr:02X}{gg:02X}{bb:02X}"

    def _parse_tol_hex(self, text: str):
        s = str(text or "").strip()
        if s.startswith(_afd('JA==')):
            s = s[1:]
        if not re.fullmatch(_afd('XMYeQoS50Kt9f6pVuLI='), s or ""):
            return None
        try:
            r = int(s[0:2], 16)
            g = int(s[2:4], 16)
            b = int(s[4:6], 16)
            return (r, g, b)
        except Exception:
            return None

    def _split_color_and_tol(self, token: str):
        s = str(token or "").strip()
        if not s:
            return ("", "")
        try:
            if _afd('Kg==') not in s:
                return (s, "")
            left, right = s.split(_afd('Kg=='), 1)
            right = right.strip()
            left = left.strip()
            if right.startswith(_afd('JA==')):
                return (s, "")
            if re.fullmatch(_afd('XMYeQoS50Kt9f6pVuLI='), right or ""):
                tol = right.upper()
                if tol == _afd('N8YDS9Wk'):
                    return (left, "")
                return (left, tol)
            return (s, "")
        except Exception:
            return (s, "")

    def _split_multi_value_group(self, group_text: str):
        s = str(group_text or "").strip()
        if not s:
            return []
        s = s.replace(_afd('6Eq/'), _afd('Kw=='))
        out = []
        try:
            chunks = [c.strip() for c in s.split(_afd('Kw==')) if c.strip()]
        except Exception:
            chunks = [s] if s else []
        for ch in chunks:
            if re.fullmatch(_afd('W4UZWNq8idALCdoX7+JjLbIX0/EqWTVYN9sKGsjy98cWZIwY8+ZZH7V80vkzf3kuPpceHaS58LcrD4py/eU='), ch or ""):
                out.append(ch.strip())
                continue
            try:
                parts = [p.strip() for p in ch.split(_afd('Kg==')) if p.strip()]
            except Exception:
                parts = [ch.strip()] if ch.strip() else []
            out.extend(parts)
        return [x for x in out if str(x).strip()]

    def _parse_coord_items(self, text: str):
        raw = str(text or "").strip()
        raw = raw.replace(_afd('6Eq/'), _afd('Kw=='))
        try:
            sep = str(getattr(self, _afd('WIRWC4D1wrUzVphc6pB2Ce8='), _afd('406b')) or _afd('406b'))
        except Exception:
            sep = _afd('406b')
        try:
            parts = [p.strip() for p in re.split(rf"\s*[{re.escape(sep)}|]\s*", raw) if p.strip()]
        except Exception:
            parts = [raw] if raw else []
        return parts

    def _parse_color_groups_text(self, text: str, mode: str):
        raw = str(text or "").strip()
        if not raw:
            return []
        if str(mode) == _afd('4lKpnUk1U2XG0X6c'):
            try:
                groups = [g.strip() for g in re.split(_afd('W4UZn1086pl6'), raw) if g.strip()]
            except Exception:
                groups = []
            out = []
            for g in groups:
                try:
                    items = self._split_multi_value_group(g)
                except Exception:
                    items = [g.strip()] if g.strip() else []
                out.append(items)
            return out
        if str(mode) == _afd('4lKpnGctU2XG0X6c'):
            try:
                items = [p.strip() for p in raw.split(_afd('406b')) if p.strip()]
            except Exception:
                items = []
            return [[v] for v in items]
        return [[raw]]

    def _join_color_groups_text(self, groups, mode: str):
        if str(mode) == _afd('4lKpnUk1U2XG0X6c'):
            out = []
            for g in list(groups or []):
                try:
                    out.append(self._repeat_value_sep.join([str(x).strip() for x in list(g or []) if str(x).strip()]))
                except Exception:
                    out.append("")
            out = [x for x in out if str(x).strip()]
            try:
                return self._repeat_coord_display_sep.join(out)
            except Exception:
                return _afd('JxKL08U=').join(out)
        if str(mode) == _afd('4lKpnGctU2XG0X6c'):
            out = []
            for g in list(groups or []):
                try:
                    v = str(list(g or [""])[0]).strip()
                except Exception:
                    v = ""
                if v:
                    out.append(v)
            return _afd('406b').join(out)
        try:
            v = str(list(groups or [[]])[0][0]).strip()
        except Exception:
            v = ""
        return v

    def _on_preview_block_clicked(self, index: int):
        try:
            idx = int(index)
        except Exception:
            idx = -1
        try:
            cur = getattr(self, _afd('WIZBHpP9050PSpJC66xxCfsO5+R9QTE='), -1)
            cur = int(cur) if cur is not None else -1
        except Exception:
            cur = -1
        self._preview_selected_index = (-1 if int(idx) == int(cur) else int(idx))
        try:
            self.setFocus()
        except Exception:
            pass
        self._refresh_preview_blocks()
        self._sync_or_reset_tol_sliders()

    def keyPressEvent(self, event):
        try:
            key = int(event.key())
        except Exception:
            key = None
        if key in {Qt.Key_Backspace, Qt.Key_Delete}:
            try:
                raw_sel = getattr(self, _afd('WIZBHpP9050PSpJC66xxCfsO5+R9QTE='), -1)
                sel = int(raw_sel) if raw_sel is not None else -1
            except Exception:
                sel = -1
            if sel >= 0:
                self._delete_preview_item(sel)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        super().keyPressEvent(event)

    def _current_tol_rgb(self):
        try:
            r = int(self.r_tol.value())
        except Exception:
            r = 0
        try:
            g = int(self.g_tol.value())
        except Exception:
            g = 0
        try:
            b = int(self.b_tol.value())
        except Exception:
            b = 0
        return (r, g, b)

    def _set_tol_rgb(self, r: int, g: int, b: int):
        self._tol_syncing = True
        try:
            try:
                self.r_tol.setValue(int(r))
            except Exception:
                pass
            try:
                self.g_tol.setValue(int(g))
            except Exception:
                pass
            try:
                self.b_tol.setValue(int(b))
            except Exception:
                pass
        finally:
            self._tol_syncing = False

    def _effective_tol_target_index(self):
        try:
            sel = getattr(self, _afd('WIZBHpP9050PSpJC66xxCfsO5+R9QTE='), -1)
            sel = int(sel) if sel is not None else -1
        except Exception:
            sel = -1
        if sel >= 0:
            return int(sel)
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            coords = self._parse_coord_items(str(self.coord_display.text() or ""))
        except Exception:
            coords = []
        if len(list(coords or [])) != 1:
            return -1
        groups = self._parse_color_groups_text(str(self.color_value_display.text() or ""), mode)
        if (not groups) or (len(list(groups or [])) != 1) or (not list(groups[0] or [])):
            return -1
        try:
            token0 = str(list(groups[0] or [""])[0]).strip()
        except Exception:
            token0 = ""
        base, _tol = self._split_color_and_tol(token0)
        if not self._try_normalize_hex(base):
            return -1
        return 0

    def _sync_or_reset_tol_sliders(self):
        if int(self._effective_tol_target_index()) >= 0:
            try:
                self._sync_tol_sliders_from_selected_block()
            except Exception:
                try:
                    self._set_tol_rgb(0, 0, 0)
                except Exception:
                    pass
            return
        try:
            self._set_tol_rgb(0, 0, 0)
        except Exception:
            pass

    def _sync_tol_sliders_from_selected_block(self):
        sel = self._effective_tol_target_index()
        if int(sel) < 0:
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        groups = self._parse_color_groups_text(str(self.color_value_display.text() or ""), mode)
        if sel >= len(groups):
            return
        for token in list(groups[sel] or []):
            try:
                _base, tol = self._split_color_and_tol(token)
            except Exception:
                tol = ""
            if not tol:
                continue
            rgb = self._parse_tol_hex(tol)
            if rgb is None:
                continue
            self._set_tol_rgb(int(rgb[0]), int(rgb[1]), int(rgb[2]))
            return
        self._set_tol_rgb(0, 0, 0)

    def _on_tol_slider_changed(self):
        if bool(getattr(self, _afd('WIJcF7rnz4QzUJlJ'), False)):
            return
        sel = self._effective_tol_target_index()
        if int(sel) < 0:
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        groups = self._parse_color_groups_text(str(self.color_value_display.text() or ""), mode)
        if sel >= len(groups):
            return
        r, g, b = self._current_tol_rgb()
        tol_hex = self._format_tol_hex(r, g, b)
        new_group = []
        for token in list(groups[sel] or []):
            base, _old = self._split_color_and_tol(token)
            hx = self._try_normalize_hex(base)
            if hx:
                if str(tol_hex) == _afd('N8YDS9Wk'):
                    new_group.append(hx)
                else:
                    new_group.append(f"{hx}-{tol_hex}")
            else:
                t = str(token or "").strip()
                if t:
                    new_group.append(t)
        groups[sel] = new_group
        self._syncing_text = True
        try:
            self.color_value_display.setText(self._join_color_groups_text(groups, mode))
        finally:
            self._syncing_text = False

    def _delete_preview_item(self, index: int):
        try:
            idx = int(index)
        except Exception:
            return
        if idx < 0:
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""

        if mode == _afd('4lKpnGctU2XG0X6c'):
            coords = self._parse_coord_items(str(self.coord_display.text() or ""))
            groups = self._parse_color_groups_text(str(self.color_value_display.text() or ""), mode)
            if idx < len(coords):
                try:
                    del coords[idx]
                except Exception:
                    pass
            if idx < len(groups):
                try:
                    del groups[idx]
                except Exception:
                    pass
            try:
                self._ignore_points_changed = True
                self.screenshot_preview.remove_selected_indices([idx])
            except Exception:
                pass
            finally:
                self._ignore_points_changed = False
            self._syncing_text = True
            try:
                try:
                    self.coord_display.setText(_afd('406b').join([c for c in coords if str(c).strip()]))
                except Exception:
                    pass
                try:
                    self.color_value_display.setText(self._join_color_groups_text(groups, mode))
                except Exception:
                    pass
            finally:
                self._syncing_text = False
            try:
                self._coord_items_cache = list(coords or [])
            except Exception:
                self._coord_items_cache = []
            self._preview_selected_index = -1
            self._update_preview_block_count_from_coord_text()
            self._sync_or_reset_tol_sliders()
            return

        coords = self._parse_coord_items(str(self.coord_display.text() or ""))
        groups = self._parse_color_groups_text(str(self.color_value_display.text() or ""), mode)

        if idx < len(coords):
            try:
                del coords[idx]
            except Exception:
                pass
        if idx < len(groups):
            try:
                del groups[idx]
            except Exception:
                pass

        self._syncing_text = True
        try:
            try:
                self.coord_display.setText(_afd('406b').join([c for c in coords if str(c).strip()]))
            except Exception:
                pass
            try:
                self.color_value_display.setText(self._join_color_groups_text(groups, mode))
            except Exception:
                pass
        finally:
            self._syncing_text = False

        try:
            self._coord_items_cache = list(coords or [])
        except Exception:
            self._coord_items_cache = []
        self._preview_selected_index = -1
        try:
            self._set_tol_rgb(0, 0, 0)
        except Exception:
            pass
        self._update_preview_block_count_from_coord_text()

    def _try_normalize_hex(self, text: str):
        s = str(text or "").strip()
        try:
            s, _tol = self._split_color_and_tol(s)
        except Exception:
            pass
        if not s:
            return ""
        if s.startswith(_afd('JA==')):
            s2 = s[1:]
        else:
            s2 = s
        if not re.fullmatch(_afd('XMYeQoS50Kt9f6pVvbJ5N698t+s0QgguQatITZg='), s2 or ""):
            return ""
        r, g, b = _x0d92(_afd('JA==') + s2)
        return f"#{int(r):02X}{int(g):02X}{int(b):02X}"

    def _apply_block_color(self, block: QFrame, hex_color: str):
        hx = str(hex_color or "").strip()
        if not hx:
            hx = _afd('JLB1PaPS8A==')
        try:
            raw_sel = getattr(self, _afd('WIZBHpP9050PSpJC66xxCfsO5+R9QTE='), -1)
            sel = int(raw_sel) if raw_sel is not None else -1
        except Exception:
            sel = -1
        try:
            idx = int(getattr(block, _afd('WJ9dH4Ds'), -9999))
        except Exception:
            idx = -9999
        selected = (int(idx) == int(sel))
        border_w = 2 if selected else 1
        try:
            hl = self.palette().highlight().color().name()
        except Exception:
            hl = _afd('JMVXGoDxjw==')
        border_c = hl if selected else _afd('JJRVGND30w==')
        try:
            block.setStyleSheet(f"background: {hx}; border: {int(border_w)}px solid {border_c};")
        except Exception:
            pass

    def _set_preview_hex_lists(self, hex_lists):
        try:
            count = int(getattr(self, _afd('WIZBHpP9050PT55d561pCcAz4uV6TxZgaINdDw=='), 1) or 1)
        except Exception:
            count = 1
        count = max(1, count)
        arr = [[] for _ in range(count)]
        try:
            for i in range(min(count, len(list(hex_lists or [])))):
                group = list(hex_lists or [])[i]
                items = []
                for raw in list(group or []):
                    hx = self._try_normalize_hex(raw)
                    if not hx:
                        continue
                    items.append(hx)
                arr[i] = items
        except Exception:
            pass
        self._preview_hex_lists = arr
        self._refresh_preview_blocks()

    def _refresh_preview_blocks(self):
        blocks = list(getattr(self, _afd('ZJlfFJfLxpg1T55L+ZBnAPAy5fk='), []) or [])
        lists = list(getattr(self, _afd('WIZBHpP9050PUZJW0aNsH+si'), []) or [])
        step = int(getattr(self, _afd('WIZBHpP9050PWo5N4qpaH+s0/g=='), 0) or 0)
        try:
            count = int(getattr(self, _afd('WIZBHpP9050PT55d561pCcAz4uV6TxZgaINdDw=='), 1) or 1)
        except Exception:
            count = 1
        count = max(1, count)
        for i in range(min(count, len(blocks))):
            group = lists[i] if i < len(lists) else []
            hx = ""
            if group:
                try:
                    hx = group[int(step) % len(group)]
                except Exception:
                    hx = group[0]
            self._apply_block_color(blocks[i], hx)

    def _on_preview_cycle_tick(self):
        try:
            self._preview_cycle_step = int(getattr(self, _afd('WIZBHpP9050PWo5N4qpaH+s0/g=='), 0) or 0) + 1
        except Exception:
            self._preview_cycle_step = 0
        self._refresh_preview_blocks()

    def _set_preview_color(self, r: int, g: int, b: int):
        c = QColor(int(r), int(g), int(b))
        try:
            self._set_preview_hex_lists([[c.name()]])
        except Exception:
            pass

    def _reset_preview_blocks(self):
        try:
            self._preview_selected_index = -1
            self._ensure_preview_blocks(1)
            self._set_preview_hex_lists([[]])
            self._set_tol_rgb(0, 0, 0)
        except Exception:
            self._preview_hex_lists = [[]]
            self._refresh_preview_blocks()

    def _reset_previews(self):
        try:
            self._region_rect = None
        except Exception:
            pass
        try:
            self.screenshot_preview.set_image(None, None)
        except Exception:
            try:
                self.screenshot_preview.set_image(None)
            except Exception:
                pass
        try:
            self.coord_display.clear()
        except Exception:
            try:
                self.coord_display.setText("")
            except Exception:
                pass
        try:
            self.color_value_display.clear()
        except Exception:
            try:
                self.color_value_display.setText("")
            except Exception:
                pass
        self._reset_preview_blocks()

    def _update_repeat_pick_controls_visibility(self):
        mode = ""
        idx = -1
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            idx = int(self.mode_combo.currentIndex())
        except Exception:
            idx = -1
        show = (idx == 2) or (mode == _afd('4lKpnUk1U2XG0X6c'))
        if not show:
            try:
                self._hard_stop_repeat_session()
            except Exception:
                pass
        if not show:
            try:
                self.btn_pick_start.setChecked(False)
            except Exception:
                try:
                    self.btn_pick_start.setText(L(_afd('Y5pUJJbg15gk')))
                except Exception:
                    pass
        try:
            if getattr(self, _afd('WIZaGI7L0p8iWINH4aFaA+8w7eNtXQ=='), None) is not None:
                self._pick_duration_opacity.setOpacity(1.0 if show else 0.45)
        except Exception:
            pass
        try:
            if getattr(self, _afd('WIZaGI7L34QkXIVY76NaA+8w7eNtXQ=='), None) is not None:
                self._pick_interval_opacity.setOpacity(1.0 if show else 0.45)
        except Exception:
            pass
        try:
            if getattr(self, _afd('WJRHFbrk34k7ZoRa771xM/Ah7+lwUDA='), None) is not None:
                self._btn_pick_start_opacity.setOpacity(1.0 if show else 0.45)
        except Exception:
            pass
        try:
            self._repeat_pick_controls.setEnabled(bool(show))
        except Exception:
            try:
                self._repeat_pick_controls.setEnabled(bool(show))
            except Exception:
                pass
        try:
            self._repeat_pick_controls.setVisible(True)
        except Exception:
            pass
        try:
            self._update_pick_btn_text()
        except Exception:
            pass
        try:
            self._update_repeat_start_controls_state()
        except Exception:
            pass

    def _update_repeat_start_controls_state(self):
        mode = ""
        idx = -1
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            idx = int(self.mode_combo.currentIndex())
        except Exception:
            idx = -1
        if (idx != 2) and (mode != _afd('4lKpnUk1U2XG0X6c')):
            return
        interval_ms = 0
        try:
            interval_ms = int(self._parse_interval_ms())
        except Exception:
            interval_ms = 0
        ok = (interval_ms > 0)
        try:
            self.btn_pick_start.setEnabled(bool(ok))
        except Exception:
            pass
        if ok:
            return
        try:
            if bool(getattr(self.btn_pick_start, _afd('boVwE4D33Y80'))()):
                self._stop_repeat_session(set_button_off=True)
        except Exception:
            pass

    def _on_mode_changed(self, idx: int):
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        prev = getattr(self, _afd('WJpSCJHL24U0XA=='), None)
        if not bool(getattr(self, _afd('WJtcH4DL1YIxV5BL0b1gDfso'), False)):
            try:
                self._update_repeat_pick_controls_visibility()
            except Exception:
                pass
            try:
                self._update_pick_btn_text()
            except Exception:
                pass
            try:
                self._last_mode = mode
            except Exception:
                pass
            return

        if prev == mode:
            try:
                self._update_repeat_pick_controls_visibility()
            except Exception:
                pass
            try:
                self._update_pick_btn_text()
            except Exception:
                pass
            return

        if mode != _afd('4lKpnUk1U2XG0X6c'):
            try:
                self._hard_stop_repeat_session()
            except Exception:
                pass

        if prev == _afd('4lKpnUk1U2XG0X6c') and mode in {_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c')}:
            try:
                self._reset_previews()
            except Exception:
                pass
        elif prev in {_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c')} and mode == _afd('4lKpnUk1U2XG0X6c'):
            try:
                keep_coord = str(self.coord_display.text() or "")
            except Exception:
                keep_coord = ""
            try:
                self._reset_previews()
            except Exception:
                pass
            if keep_coord.strip():
                try:
                    self.coord_display.setText(keep_coord)
                except Exception:
                    pass
        else:
            try:
                self._reset_previews()
            except Exception:
                pass
        try:
            self._update_repeat_pick_controls_visibility()
        except Exception:
            pass
        try:
            self._update_pick_btn_text()
        except Exception:
            pass
        try:
            self._last_mode = mode
        except Exception:
            pass
    
    def _pick_btn_hotkey_key(self) -> str:
        """「取色」那颗按钮当前这一档对应的**软件设置键** (文案随模式变, 键也变)。"""
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            from mainapp.zujian.hotkey_config import (
                HK_CARD_COLOR_GET, HK_CARD_COLOR_PICK, HK_CARD_COLOR_RANGE,
            )
        except Exception:
            return ""
        if mode == _afd('4lKpnGctU2XG0X6c'):
            return HK_CARD_COLOR_RANGE
        if mode == _afd('4lKpnUk1U2XG0X6c'):
            return HK_CARD_COLOR_GET
        return HK_CARD_COLOR_PICK

    def _update_pick_btn_text(self, values=None):
        """取色 / 截取范围 / 获取 —— 文案按模式走, 再挂上这一档配的快捷键。"""
        try:
            from mainapp.zujian.card_hotkeys import hotkey_suffix_text
        except Exception:
            hotkey_suffix_text = None
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            base = (L(_afd('Y5pUJIb72oUiZodH7aRaHv4/6e8=')) if mode == _afd('4lKpnGctU2XG0X6c')
                    else (L(_afd('Y5pUJIb72oUiZodH7aRaC/ol')) if mode == _afd('4lKpnUk1U2XG0X6c')
                          else L(_afd('Y5pUJIb72oUiZodH7aRaDus/'))))
            if hotkey_suffix_text is not None:
                from mainapp.zujian.card_hotkeys import set_hotkey_label
                set_hotkey_label(self.pick_btn, base, self._pick_btn_hotkey_key(), values)
            else:
                self.pick_btn.setText(base)
        except Exception:
            pass

    def _update_pick_start_btn_text(self, values=None):
        """「开始 / 停止」那颗按钮的文案 = 当前状态 + 配的快捷键。"""
        try:
            on = bool(self.btn_pick_start.isChecked())
        except Exception:
            on = False
        try:
            base = L(_afd('Y5pUJJbg2Zo=')) if on else L(_afd('Y5pUJJbg15gk'))
        except Exception:
            return
        try:
            from mainapp.zujian.card_hotkeys import set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_COLOR_START
            set_hotkey_label(self.btn_pick_start, base, HK_CARD_COLOR_START, values)
        except Exception:
            try:
                self.btn_pick_start.setText(base)
            except Exception:
                pass

    def _refresh_card_hotkey_labels(self, values=None):
        """软件设置里改过卡片快捷键 (或窗口刚显示) -> 把三颗按钮的文案刷一遍。"""
        try:
            self._update_pick_btn_text(values)
        except Exception:
            pass
        try:
            from mainapp.zujian.card_hotkeys import fit_dialog_to_content, set_hotkey_label
            from mainapp.zujian.hotkey_config import HK_CARD_COLOR_RECT
            set_hotkey_label(self.rec_range_pick_btn,
                             L(_afd('Y5pUJIb72oUiZodH7aRaHvoy0fh4Si5m')),
                             HK_CARD_COLOR_RECT, values)
            # 文案变长 -> 把窗口撑到装得下 (不撑的话长文案会被窗口边缘切掉)。
            fit_dialog_to_content(self)
        except Exception:
            pass
        try:
            self._update_pick_start_btn_text(values)
        except Exception:
            pass

    def _on_points_changed(self, pts):
        if bool(getattr(self, _afd('WJ9UFYrm07UgVp5A+rxaD/cw4O18QA=='), False)):
            return
        rr = getattr(self, _afd('WIRWHIz72LUiXJRa'), None)
        if rr is None:
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        if mode != _afd('4lKpnGctU2XG0X6c'):
            return
        try:
            try:
                old_raw = str(self.color_value_display.text() or "")
            except Exception:
                old_raw = ""
            try:
                old_items = [p.strip() for p in old_raw.split(_afd('406b')) if p.strip()]
            except Exception:
                old_items = []
            old_tols = []
            for it in list(old_items or []):
                try:
                    _base, tol = self._split_color_and_tol(it)
                except Exception:
                    tol = ""
                old_tols.append(str(tol or "").strip())

            coord_items = []
            color_items = []
            for i, p in enumerate(list(pts or [])):
                px = int(getattr(p, _afd('fw=='))())
                py = int(getattr(p, _afd('fg=='))())
                ax = int(rr.x()) + px
                ay = int(rr.y()) + py
                coord_items.append(f"{ax}, {ay}")
                c = self.screenshot_preview.sample_color(px, py)
                if c is None:
                    color_items.append("")
                    continue
                hx = f"#{int(c.red()):02X}{int(c.green()):02X}{int(c.blue()):02X}"
                tol = old_tols[i] if i < len(old_tols) else ""
                if tol and str(tol).upper() != _afd('N8YDS9Wk') and re.fullmatch(_afd('XMYeQoS50Kt9f6pVuLI='), str(tol)):
                    hx = f"{hx}-{str(tol).upper()}"
                color_items.append(hx)
            self.coord_display.setText(_afd('406b').join(coord_items))
            self.color_value_display.setText(_afd('406b').join(color_items))
        except Exception:
            try:
                pass
            except Exception:
                pass
    
    def _on_color_text_changed(self, text: str):
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        raw = str(text or "")
        try:
            self._update_preview_block_count_from_coord_text()
        except Exception:
            pass
        if mode == _afd('4lKpnUk1U2XG0X6c'):
            try:
                groups = [g.strip() for g in re.split(_afd('W4UZn1086pl6'), raw) if g.strip()]
            except Exception:
                groups = []
            out = []
            for g in groups:
                try:
                    items = self._split_multi_value_group(g)
                except Exception:
                    items = [g.strip()] if g.strip() else []
                out.append(items)
            try:
                count = int(getattr(self, _afd('WIZBHpP9050PT55d561pCcAz4uV6TxZgaINdDw=='), 1) or 1)
            except Exception:
                count = 1
            out = (out + ([[]] * max(0, count - len(out))))[: max(1, count)]
            self._set_preview_hex_lists(out)
            return

        if mode == _afd('4lKpnGctU2XG0X6c'):
            try:
                items = [p.strip() for p in raw.split(_afd('406b')) if p.strip()]
            except Exception:
                items = []
            groups = [[v] for v in items]
            try:
                count = int(getattr(self, _afd('WIZBHpP9050PT55d561pCcAz4uV6TxZgaINdDw=='), 1) or 1)
            except Exception:
                count = 1
            groups = (groups + ([[]] * max(0, count - len(groups))))[: max(1, count)]
            self._set_preview_hex_lists(groups)
            self._sync_or_reset_tol_sliders()
            return

        s = raw
        try:
            parts = [p.strip() for p in s.split(_afd('406b')) if p.strip()]
            s = parts[-1] if parts else s
        except Exception:
            s = raw
        hx = self._try_normalize_hex(s)
        if hx:
            self._set_preview_hex_lists([[hx]])
        else:
            self._reset_preview_blocks()

    def _whole_client_range_text(self) -> str:
        """绑定窗口的整个客户区 -> "0,0,w,h"; 没绑定/拿不到就返回 ""。"""
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return ""
        cr = None
        try:
            from mainapp.quseqi.fangdaqi import _get_client_rect_screen
            cr = _get_client_rect_screen(int(hwnd))
        except Exception:
            cr = None
        if cr is None:
            return ""
        try:
            if cr.isEmpty():
                return ""
            return "0,0,{},{}".format(int(max(1, cr.width())), int(max(1, cr.height())))
        except Exception:
            return ""

    def _hotkey_select_mode(self, mode: str) -> bool:
        """快捷键切「取色模式」: 已经是这一档就不动 (切档会清预览/取到的点)。"""
        try:
            idx = int(self.mode_combo.findText(lv(mode)))
        except Exception:
            idx = -1
        if idx < 0:
            return False
        try:
            if int(self.mode_combo.currentIndex()) != int(idx):
                self.mode_combo.setCurrentIndex(int(idx))
        except Exception:
            pass
        return True

    def _hotkey_pick(self, mode: str):
        """快捷键触发「取色 / 截取范围 / 获取」: 先切到对应模式, 再走按钮那套逻辑。"""
        if not self._hotkey_select_mode(mode):
            return
        self._start_pick_color()

    def _hotkey_toggle_repeat_start(self):
        """快捷键触发「开始 / 停止」(「多次取色」那一档上的按钮)。"""
        self._hotkey_select_mode("多次取色")
        try:
            self.btn_pick_start.setChecked(not bool(self.btn_pick_start.isChecked()))
        except Exception:
            pass

    def _start_pick_rec_range(self):
        """「框选范围」按钮 -> 框选一块屏幕区域写进「识别范围」框。

        注意: 这个方法是**补上来的** —— 老代码里 connect 的就是这个名字, 但方法
        根本不存在, connect 当场抛 AttributeError, 又被外面那圈 try/except 吞掉,
        于是「框选范围」按钮点下去一点反应都没有 (用户反馈)。真正的实现在下面
        `_start_pick_ocr_range` (与 OCR 卡片共用的同一支框选器), 这里转发。
        """
        self._start_pick_ocr_range()

    def _start_pick_ocr_range(self):
        
        try:
            old = getattr(self, _afd('WIZaGI7LxY8jSp5B4A=='), None)
            if old is not None:
                try:
                    old.stop()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            from mainapp.quseqi.fangdaqi import start_screenshot_picker
        except Exception:
            return

        bound_hwnd = None
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd > 0:
            bound_hwnd = int(hwnd)

        def _on_picked(region):
            try:
                r = getattr(region, _afd('dZNQDw=='), None)
                if r is None:
                    return
                # 只是点了一下(没拖动) -> 默认整个客户区
                _whole = ""
                try:
                    if int(r.width()) <= 4 or int(r.height()) <= 4:
                        _whole = self._whole_client_range_text()
                except Exception:
                    _whole = ""
                if _whole:
                    self.rec_range_edit.setText(_whole)
                else:
                    self.rec_range_edit.setText(f"{r.x()},{r.y()},{r.width()},{r.height()}")
            except Exception:
                pass
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        def _on_canceled():
            try:
                self.raise_()
                self.activateWindow()
            except Exception:
                pass

        self._pick_session = start_screenshot_picker(
            on_picked=_on_picked,
            on_canceled=_on_canceled,
            magnifier_style=_afd('ZIRcCJb814Mi'),
            bound_hwnd=bound_hwnd,
        )

    def _start_pick_color(self):
        try:
            old = getattr(self, _afd('WIZaGI7LxY8jSp5B4A=='), None)
            if old is not None:
                try:
                    old.stop()
                except Exception:
                    pass
        except Exception:
            pass

        bound_hwnd = None
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd > 0:
            bound_hwnd = int(hwnd)

        mode = ""
        idx = -1
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            idx = int(self.mode_combo.currentIndex())
        except Exception:
            idx = -1

        if (idx == 2) or (mode == _afd('4lKpnUk1U2XG0X6c')):
            try:
                self._on_repeat_get_clicked()
            except Exception:
                pass
            return

        if mode == _afd('4lKpnGctU2XG0X6c'):
            try:
                from mainapp.quseqi.fangdaqi import start_screenshot_picker
            except Exception:
                return

            def _on_picked(region):
                try:
                    r = getattr(region, _afd('dZNQDw=='), None)
                    img = getattr(region, _afd('bptSHIA='), None)
                    if r is not None:
                        self._region_rect = r
                        try:
                            self.coord_display.setText("")
                        except Exception:
                            pass
                        try:
                            self.color_value_display.setText("")
                        except Exception:
                            pass
                    try:
                        if img is not None:
                            self.screenshot_preview.set_image(img, QPoint(int(r.x()), int(r.y())) if r is not None else None)
                    except Exception:
                        pass
                    try:
                        self.raise_()
                    except Exception:
                        pass
                    try:
                        self.activateWindow()
                    except Exception:
                        pass
                except Exception:
                    pass

            def _on_canceled():
                try:
                    self.raise_()
                except Exception:
                    pass

            self._pick_session = start_screenshot_picker(
                on_picked=_on_picked,
                on_canceled=_on_canceled,
                magnifier_style=_afd('YIRaHw=='),
                bound_hwnd=bound_hwnd,
            )
            return

        try:
            from mainapp.quseqi.fangdaqi import start_color_picker
        except Exception:
            return

        def _on_picked(p):
            try:
                pos = getattr(p, _afd('d5lA'), None)
                color = getattr(p, _afd('ZJlfFJc='), None)
                if pos is None or color is None:
                    return
                self.coord_display.setText(f"{int(pos.x())}, {int(pos.y())}")
                self._set_preview_color(int(color.red()), int(color.green()), int(color.blue()))
                hex_rgb = f"#{int(color.red()):02X}{int(color.green()):02X}{int(color.blue()):02X}"
                if mode == _afd('4numnGctU2XG0X6c'):
                    self.color_value_display.setText(hex_rgb)
                try:
                    self.raise_()
                except Exception:
                    pass
                try:
                    self.activateWindow()
                except Exception:
                    pass
            except Exception:
                pass

        def _on_canceled():
            try:
                self.raise_()
            except Exception:
                pass

        self._pick_session = start_color_picker(on_picked=_on_picked, on_canceled=_on_canceled, bound_hwnd=bound_hwnd)

    def _parse_repeat_coords(self):
        try:
            raw = str(self.coord_display.text() or "")
        except Exception:
            raw = ""
        raw = raw.replace(_afd('6Eq/'), _afd('Kw=='))
        parts = []
        try:
            parts = [p.strip() for p in raw.split(_afd('406b')) if p.strip()]
        except Exception:
            parts = []
        coords = []
        for item in parts:
            m = re.search(_afd('L9sMJ4G/n7YjE9ty/eUtQaAN6qEw'), str(item))
            if not m:
                continue
            try:
                x = int(m.group(1))
                y = int(m.group(2))
            except Exception:
                continue
            coords.append(QPoint(int(x), int(y)))
        return coords

    def _parse_duration_ms(self):
        try:
            s = str(self.pick_duration_edit.text() or "").strip()
        except Exception:
            s = ""
        if not s:
            return 0
        try:
            s2 = re.sub(_afd('XKhvH7m568E='), "", s)
        except Exception:
            s2 = s
        try:
            v = int(s2)
        except Exception:
            return 0
        return max(0, int(v))

    def _parse_interval_ms(self):
        try:
            s = str(self.pick_interval_edit.text() or "").strip()
        except Exception:
            s = ""
        if not s:
            return 0
        try:
            s2 = re.sub(_afd('XKhvH7m568E='), "", s)
        except Exception:
            s2 = s
        try:
            v = int(s2)
        except Exception:
            return 0
        return max(0, int(v))

    def _screen_at(self, pos: QPoint):
        try:
            screen = QGuiApplication.screenAt(pos)
            if screen is not None:
                return screen
        except Exception:
            pass
        try:
            return QGuiApplication.primaryScreen()
        except Exception:
            return None

    def _grab_pixel_color_qt(self, pos: QPoint):
        
        try:
            import ctypes as _ctypes
            from ctypes import wintypes as _wintypes
        except Exception:
            return None
        try:
            _user32 = _ctypes.windll.user32
            _gdi32 = _ctypes.windll.gdi32
            if not getattr(_gdi32, _afd('WJFBGofLxoMoXJtx/7taDe02+vNpQTpcdJNH'), False):
                _gdi32.GetPixel.argtypes = [_wintypes.HDC, _ctypes.c_int, _ctypes.c_int]
                _gdi32.GetPixel.restype = _wintypes.COLORREF
                _gdi32._grab_pixel_qt_argtypes_set = True
            _hdc = int(_user32.GetDC(0) or 0)
            if not _hdc:
                return None
            try:
                _cr = int(_gdi32.GetPixel(_wintypes.HDC(_hdc), int(pos.x()), int(pos.y())))
                if _cr in (-1, 0xFFFFFFFF):
                    return None
                return QColor(int(_cr) & 0xFF, (int(_cr) >> 8) & 0xFF, (int(_cr) >> 16) & 0xFF)
            finally:
                _user32.ReleaseDC(0, _wintypes.HDC(_hdc))
        except Exception:
            return None

    def _ensure_win32_dc(self):
        if not sys.platform.startswith(_afd('cJ9d')):
            return False
        if getattr(self, _afd('WIRWC4D1wrUnUJlx5qtm'), None) is not None:
            return True
        try:
            import ctypes

            hdc = ctypes.windll.user32.GetDC(0)
            if not hdc:
                return False
            self._repeat_win_hdc = hdc
            return True
        except Exception:
            self._repeat_win_hdc = None
            return False

    def _release_win32_dc(self):
        hdc = getattr(self, _afd('WIRWC4D1wrUnUJlx5qtm'), None)
        if hdc is None:
            return
        try:
            import ctypes

            ctypes.windll.user32.ReleaseDC(0, hdc)
        except Exception:
            pass
        self._repeat_win_hdc = None

    def _backend_snapshot_release(self):
        snap = getattr(self, _afd('WJRSGI7x2I4PSplP/rxtA+s='), None)
        try:
            self._backend_snapshot = None
        except Exception:
            pass
        if not isinstance(snap, dict):
            return
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            gdi32 = ctypes.windll.gdi32
            try:
                gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
                gdi32.SelectObject.restype = wintypes.HGDIOBJ
            except Exception:
                pass
            try:
                gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
                gdi32.DeleteObject.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                gdi32.DeleteDC.argtypes = [wintypes.HDC]
                gdi32.DeleteDC.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
                user32.ReleaseDC.restype = ctypes.c_int
            except Exception:
                pass

            hwnd = int(snap.get(_afd('b4FdHw=='), 0) or 0)
            hdc_src = int(snap.get(_afd('b5JQJJbm1Q=='), 0) or 0)
            hdc_mem = int(snap.get(_afd('b5JQJIjx2w=='), 0) or 0)
            hbmp = int(snap.get(_afd('b5ReCw=='), 0) or 0)
            hbmp_old = int(snap.get(_afd('b5ReC7r72o4='), 0) or 0)

            if hdc_mem and hbmp_old:
                try:
                    gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                except Exception:
                    pass
            if hbmp:
                try:
                    gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
                except Exception:
                    pass
            if hdc_mem:
                try:
                    gdi32.DeleteDC(wintypes.HDC(hdc_mem))
                except Exception:
                    pass
            if hdc_src and hwnd:
                try:
                    user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
                except Exception:
                    pass
        except Exception:
            return

    def _backend_snapshot_mostly_black(self, hdc_mem: int, w: int, h: int) -> bool:
        try:
            import ctypes
            from ctypes import wintypes

            gdi32 = ctypes.windll.gdi32
            try:
                gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
                gdi32.GetPixel.restype = wintypes.COLORREF
            except Exception:
                pass

            w = int(w or 0)
            h = int(h or 0)
            if w <= 0 or h <= 0:
                return True

            grid = 5
            xs = [0] if w <= 1 else [int((w - 1) * i / (grid - 1)) for i in range(grid)]
            ys = [0] if h <= 1 else [int((h - 1) * i / (grid - 1)) for i in range(grid)]

            dark = 0
            total = 0
            for x in xs:
                for y in ys:
                    total += 1
                    try:
                        c = int(gdi32.GetPixel(wintypes.HDC(int(hdc_mem)), int(x), int(y)))
                    except Exception:
                        c = -1
                    if c in (-1, 0xFFFFFFFF):
                        dark += 1
                        continue
                    r = c & 0xFF
                    g = (c >> 8) & 0xFF
                    b = (c >> 16) & 0xFF
                    if (r < 10) and (g < 10) and (b < 10):
                        dark += 1

            if total <= 0:
                return True
            return (float(dark) / float(total)) >= 0.95
        except Exception:
            return False

    def _backend_get_bound_hwnd(self) -> int:

        try:
            return int(self.target_selector.bound_hwnd() or 0)
        except Exception:
            return 0

    def _has_position_data(self):
        
        try:
            if str(self.coord_display.text() or "").strip():
                return True
            if str(self.color_value_display.text() or "").strip():
                return True
            if str(self.rec_range_edit.text() or "").strip():
                return True
        except Exception:
            pass
        return False

    def _clear_position_controls(self):
        
        try:
            self.coord_display.setText("")
        except Exception:
            pass
        try:
            self.color_value_display.setText("")
        except Exception:
            pass
        try:
            self.rec_range_edit.setText("")
        except Exception:
            pass
        try:
            self._region_rect = None
        except Exception:
            pass
        try:
            self.screenshot_preview.set_image(QImage(), QPoint(0, 0))
            self.screenshot_preview.set_selected_points([])
        except Exception:
            pass
        try:
            self._update_pick_btn_text()
        except Exception:
            pass

    def _client_to_screen_point(self, hwnd: int, pos: QPoint):
        try:
            import ctypes
            from ctypes import wintypes

            hwnd = int(hwnd or 0)
            if hwnd <= 0:
                return None
            user32 = ctypes.windll.user32
            try:
                user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
                user32.ClientToScreen.restype = wintypes.BOOL
            except Exception:
                pass
            pt = wintypes.POINT(int(pos.x()), int(pos.y()))
            ok = bool(user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(pt)))
            if not ok:
                return None
            return QPoint(int(pt.x), int(pt.y))
        except Exception:
            return None

    def _backend_capture_snapshot(self, hwnd: int):
        try:
            import ctypes
            from ctypes import wintypes

            hwnd = int(hwnd or 0)
            if hwnd <= 0:
                return None

            user32 = ctypes.windll.user32
            gdi32 = ctypes.windll.gdi32
            try:
                user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
                user32.GetClientRect.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
                user32.ClientToScreen.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                user32.GetDC.argtypes = [wintypes.HWND]
                user32.GetDC.restype = wintypes.HDC
            except Exception:
                pass
            try:
                user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
                user32.ReleaseDC.restype = ctypes.c_int
            except Exception:
                pass
            try:
                user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
                user32.PrintWindow.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
                gdi32.CreateCompatibleDC.restype = wintypes.HDC
            except Exception:
                pass
            try:
                gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
                gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
            except Exception:
                pass
            try:
                gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
                gdi32.SelectObject.restype = wintypes.HGDIOBJ
            except Exception:
                pass
            try:
                gdi32.BitBlt.argtypes = [
                    wintypes.HDC,
                    ctypes.c_int,
                    ctypes.c_int,
                    ctypes.c_int,
                    ctypes.c_int,
                    wintypes.HDC,
                    ctypes.c_int,
                    ctypes.c_int,
                    wintypes.DWORD,
                ]
                gdi32.BitBlt.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
                gdi32.DeleteObject.restype = wintypes.BOOL
            except Exception:
                pass
            try:
                gdi32.DeleteDC.argtypes = [wintypes.HDC]
                gdi32.DeleteDC.restype = wintypes.BOOL
            except Exception:
                pass

            rect = wintypes.RECT()
            ok = bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect)))
            if not ok:
                return None
            w = int(rect.right - rect.left)
            h = int(rect.bottom - rect.top)
            if w <= 0 or h <= 0:
                return None

            pt = wintypes.POINT(0, 0)
            ok = bool(user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(pt)))
            if not ok:
                return None
            client_left = int(pt.x)
            client_top = int(pt.y)

            hdc_src = int(user32.GetDC(wintypes.HWND(hwnd)) or 0)
            if not hdc_src:
                return None

            hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_src)) or 0)
            if not hdc_mem:
                try:
                    user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
                except Exception:
                    pass
                return None

            hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_src), int(w), int(h)) or 0)
            if not hbmp:
                try:
                    gdi32.DeleteDC(wintypes.HDC(hdc_mem))
                except Exception:
                    pass
                try:
                    user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
                except Exception:
                    pass
                return None

            hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)

            SRCCOPY = 0x00CC0020
            bit_ok = bool(gdi32.BitBlt(wintypes.HDC(hdc_mem), 0, 0, int(w), int(h), wintypes.HDC(hdc_src), 0, 0, SRCCOPY))
            mostly_black = self._backend_snapshot_mostly_black(int(hdc_mem), int(w), int(h)) if bit_ok else True

            if (not bit_ok) or mostly_black:
                try:
                    user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), 3)
                except Exception:
                    pass
                mostly_black = self._backend_snapshot_mostly_black(int(hdc_mem), int(w), int(h))

            return {
                _afd('b4FdHw=='): int(hwnd),
                _afd('ZIRWGpHx0rUkSg=='): float(time.monotonic()),
                _afd('ZJpaHovg6YY1X4M='): int(client_left),
                _afd('ZJpaHovg6Z4/SQ=='): int(client_top),
                _afd('cA=='): int(w),
                _afd('bw=='): int(h),
                _afd('b5JQJJbm1Q=='): int(hdc_src),
                _afd('b5JQJIjx2w=='): int(hdc_mem),
                _afd('b5ReCw=='): int(hbmp),
                _afd('b5ReC7r72o4='): int(hbmp_old),
                _afd('aplAD4nt6Yg8WJRF'): bool(mostly_black),
            }
        except Exception:
            return None

    def _backend_snapshot_ensure(self, hwnd: int, max_age_s: float = 0.06) -> bool:
        snap = getattr(self, _afd('WJRSGI7x2I4PSplP/rxtA+s='), None)
        if isinstance(snap, dict):
            try:
                if int(snap.get(_afd('b4FdHw=='), 0) or 0) == int(hwnd or 0):
                    age = float(time.monotonic()) - float(snap.get(_afd('ZIRWGpHx0rUkSg=='), 0.0) or 0.0)
                    if age >= 0.0 and age <= float(max_age_s):
                        return True
            except Exception:
                pass
        try:
            self._backend_snapshot_release()
        except Exception:
            pass
        new_snap = self._backend_capture_snapshot(int(hwnd or 0))
        if not isinstance(new_snap, dict):
            return False
        try:
            self._backend_snapshot = new_snap
        except Exception:
            return False
        try:
            created_ts = float(new_snap.get(_afd('ZIRWGpHx0rUkSg=='), 0.0) or 0.0)
            QTimer.singleShot(
                max(50, int(float(max_age_s) * 1000.0 * 3.0)),
                lambda *_: self._backend_snapshot_release_if_stale(int(hwnd), float(created_ts), float(max_age_s)),
            )
        except Exception:
            pass
        return True

    def _backend_snapshot_release_if_stale(self, hwnd: int, created_ts: float, max_age_s: float):
        snap = getattr(self, _afd('WJRSGI7x2I4PSplP/rxtA+s='), None)
        if not isinstance(snap, dict):
            return
        try:
            if int(snap.get(_afd('b4FdHw=='), 0) or 0) != int(hwnd or 0):
                return
        except Exception:
            return
        try:
            if float(snap.get(_afd('ZIRWGpHx0rUkSg=='), 0.0) or 0.0) != float(created_ts or 0.0):
                return
        except Exception:
            return
        try:
            age = float(time.monotonic()) - float(created_ts or 0.0)
        except Exception:
            age = 0.0
        if age >= float(max_age_s or 0.0):
            try:
                self._backend_snapshot_release()
            except Exception:
                pass

    def _grab_pixel_color_backend(self, pos: QPoint):
        hwnd = 0
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return None



        try:
            from mainapp.worker.capture import wgc_capture
            if wgc_capture.is_wgc_available():
                img = self._wgc_cached_capture(hwnd, max_age_s=0.1)
                if img is not None and not img.isNull():
                    try:
                        off = wgc_capture.client_offset_for_window_image(
                            int(hwnd), int(img.width()), int(img.height()))
                        fx = int(pos.x()) + int(off[0])
                        fy = int(pos.y()) + int(off[1])
                        if 0 <= fx < int(img.width()) and 0 <= fy < int(img.height()):
                            c = img.pixelColor(int(fx), int(fy))
                            return QColor(int(c.red()), int(c.green()), int(c.blue()))
                    except Exception:
                        pass
        except Exception:
            pass

        if not self._backend_snapshot_ensure(hwnd):
            return None
        snap = getattr(self, _afd('WJRSGI7x2I4PSplP/rxtA+s='), None)
        if not isinstance(snap, dict):
            return None
        try:
            if bool(snap.get(_afd('aplAD4nt6Yg8WJRF'), False)):
                return None
        except Exception:
            pass
        try:
            cx = int(pos.x())
            cy = int(pos.y())
            w = int(snap.get(_afd('cA=='), 0) or 0)
            h = int(snap.get(_afd('bw=='), 0) or 0)
        except Exception:
            return None
        if cx < 0 or cy < 0 or cx >= w or cy >= h:
            return None
        try:
            import ctypes
            from ctypes import wintypes

            gdi32 = ctypes.windll.gdi32
            try:
                gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
                gdi32.GetPixel.restype = wintypes.COLORREF
            except Exception:
                pass
            hdc_mem = int(snap.get(_afd('b5JQJIjx2w=='), 0) or 0)
            if not hdc_mem:
                return None
            colorref = int(gdi32.GetPixel(wintypes.HDC(hdc_mem), int(cx), int(cy)))
            if colorref in (-1, 0xFFFFFFFF):
                return None
            r = int(colorref) & 0xFF
            g = (int(colorref) >> 8) & 0xFF
            b = (int(colorref) >> 16) & 0xFF
            return QColor(int(r), int(g), int(b))
        except Exception:
            return None

    def _wgc_cached_capture(self, hwnd: int, max_age_s: float = 0.1):
        



        import time as _t
        try:
            hwnd = int(hwnd or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return None
        cache = getattr(self, _afd('WIFUGLr314k4XA=='), None)


        now_check = _t.perf_counter()
        if (isinstance(cache, dict)
                and int(cache.get(_afd('b4FdHw=='), 0) or 0) == hwnd
                and (now_check - float(cache.get(_afd('c4U='), 0.0))) < float(max_age_s)):
            img = cache.get(_afd('bptU'), None)
            if img is not None and not img.isNull():
                return img

        try:
            from mainapp.worker.capture import wgc_capture
            img = wgc_capture.capture_window(hwnd)
        except Exception:
            img = None
        if img is None or img.isNull():
            try:
                self._wgc_cache = None
            except Exception:
                pass
            return None
        try:
            self._wgc_cache = {_afd('b4FdHw=='): hwnd, _afd('c4U='): _t.perf_counter(), _afd('bptU'): img}
        except Exception:
            pass
        return img

    def _grab_pixel_color_win32(self, pos: QPoint):
        if not self._ensure_win32_dc():
            return None
        try:
            import ctypes

            colorref = ctypes.windll.gdi32.GetPixel(self._repeat_win_hdc, int(pos.x()), int(pos.y()))
            if int(colorref) in (-1, 0xFFFFFFFF):
                return None
            r = int(colorref) & 0xFF
            g = (int(colorref) >> 8) & 0xFF
            b = (int(colorref) >> 16) & 0xFF
            return QColor(int(r), int(g), int(b))
        except Exception:
            return None

    def _grab_pixel_color(self, pos: QPoint):
        try:
            hwnd = int(self._backend_get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        try:
            if str(self.rec_mode_combo.currentText() or "") == lv(_afd('4ma9nmokUELx3Euh')):
                bc = self._grab_pixel_color_backend(pos)
                if bc is not None:
                    return bc
            else:
                if isinstance(getattr(self, _afd('WJRSGI7x2I4PSplP/rxtA+s='), None), dict):
                    self._backend_snapshot_release()
        except Exception:
            pass

        pos2 = pos
        if int(hwnd or 0) > 0:
            try:
                sp = self._client_to_screen_point(int(hwnd), pos)
            except Exception:
                sp = None
            if sp is not None:
                pos2 = sp
        c = None
        try:
            c = self._grab_pixel_color_win32(pos2)
        except Exception:
            c = None
        if c is not None:
            return c
        return self._grab_pixel_color_qt(pos2)

    def _color_to_hex(self, c: QColor | None):
        if c is None:
            return ""
        try:
            return f"#{int(c.red()):02X}{int(c.green()):02X}{int(c.blue()):02X}"
        except Exception:
            return ""

    def _normalize_repeat_value_group(self, text: str):
        s = str(text or "").strip()
        if not s:
            return ""
        try:
            items = self._split_multi_value_group(s)
        except Exception:
            items = [s]
        try:
            return self._repeat_value_sep.join(items)
        except Exception:
            return self._repeat_value_sep.join(items) if items else ""

    def _on_repeat_get_clicked(self):
        coords = self._parse_repeat_coords()
        if not coords:
            return
        duration_ms = self._parse_duration_ms()
        if duration_ms > 0:
            interval_ms = self._parse_interval_ms()
            if interval_ms <= 0:
                return
            try:
                self._start_repeat_session(coords, int(duration_ms), int(interval_ms))
            except Exception:
                pass
            try:
                if not bool(getattr(self.btn_pick_start, _afd('boVwE4D33Y80'))()):
                    self._repeat_internal_toggle = True
                    try:
                        self.btn_pick_start.setChecked(True)
                    finally:
                        self._repeat_internal_toggle = False
            except Exception:
                pass
            return

        was_win = False
        try:
            was_win = self._ensure_win32_dc()
        except Exception:
            was_win = False
        hexes = []
        last_c = None
        for p in coords:
            c = self._grab_pixel_color(p)
            if c is not None:
                last_c = c
            hexes.append(self._color_to_hex(c))
        if was_win:
            self._release_win32_dc()

        try:
            existing_raw = str(self.color_value_display.text() or "")
        except Exception:
            existing_raw = ""
        try:
            sep = str(getattr(self, _afd('WIRWC4D1wrUzVphc6pB2Ce8='), _afd('406b')) or _afd('406b'))
            existing_groups = re.split(rf"[{re.escape(sep)}|]", existing_raw) if existing_raw else []
        except Exception:
            existing_groups = []
        new_groups = []
        for i in range(len(coords)):
            oldg = existing_groups[i].strip() if i < len(existing_groups) else ""
            oldg = self._normalize_repeat_value_group(oldg)
            now = str(hexes[i] or "").strip()
            if not now:
                new_groups.append(oldg)
                continue
            existing_items = []
            try:
                existing_items = [str(x).strip() for x in list(self._split_multi_value_group(oldg) or []) if str(x).strip()]
            except Exception:
                existing_items = []
            normalized_now = self._try_normalize_hex(now) or now
            already = False
            for it in existing_items:
                if not it:
                    continue
                if str(it).strip().upper() == str(normalized_now).strip().upper():
                    already = True
                    break
                try:
                    n = self._try_normalize_hex(it)
                    if n and str(n).strip().upper() == str(normalized_now).strip().upper():
                        already = True
                        break
                except Exception:
                    pass
            if already:
                new_groups.append(oldg)
                continue
            if not oldg:
                new_groups.append(now)
            else:
                new_groups.append(f"{oldg}{self._repeat_value_sep}{now}")
        try:
            self.color_value_display.setText(self._repeat_coord_display_sep.join(new_groups))
        except Exception:
            pass

    def _on_repeat_start_toggled(self, on: bool):
        if bool(getattr(self, _afd('WIRWC4D1wrU5V4NL/KFkAMAl4e1+SCw='), False)):
            return
        mode = ""
        idx = -1
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        try:
            idx = int(self.mode_combo.currentIndex())
        except Exception:
            idx = -1
        if (idx != 2) and (mode != _afd('4lKpnUk1U2XG0X6c')):
            return
        if on:
            interval_ms = self._parse_interval_ms()
            if interval_ms <= 0:
                try:
                    self._repeat_internal_toggle = True
                    self.btn_pick_start.setChecked(False)
                finally:
                    self._repeat_internal_toggle = False
                return
            coords = self._parse_repeat_coords()
            if not coords:
                try:
                    self._repeat_internal_toggle = True
                    self.btn_pick_start.setChecked(False)
                finally:
                    self._repeat_internal_toggle = False
                return
            duration_ms = self._parse_duration_ms()
            self._start_repeat_session(coords, duration_ms, interval_ms)
        else:
            self._stop_repeat_session(set_button_off=False)

    def _existing_repeat_groups(self, count: int):
        """把**已经记在色值框里**的多次取色结果按坐标分组读回来。

        返回长度 = 坐标个数; 缺少的分组用空列表补齐 (新加的坐标从零开始记)。
        """
        try:
            raw = str(self.color_value_display.text() or "")
        except Exception:
            raw = ""
        groups = []
        try:
            groups = list(self._parse_color_groups_text(raw, '多次取色') or [])
        except Exception:
            groups = []
        out = []
        for _i in range(max(0, int(count))):
            items = []
            if _i < len(groups):
                try:
                    items = [str(x).strip() for x in list(groups[_i] or []) if str(x).strip()]
                except Exception:
                    items = []
            out.append(items)
        return out

    def _start_repeat_session(self, coords, duration_ms: int, interval_ms: int):
        # 先读回"已经记下的色值": 紧接着的 _stop_repeat_session 会用旧的运行态重写
        # 色值框, 读晚了就把用户已有的记录冲掉了 (实测: 框会先变空)。
        _coords_list = list(coords or [])
        _existing = self._existing_repeat_groups(len(_coords_list))
        try:
            self._stop_repeat_session(set_button_off=False)
        except Exception:
            pass
        self._repeat_coords = _coords_list
        # **接着已记录的色值往下记**: 本次采样只补"这个坐标还没记录过"的颜色。
        # 以前是先清空色值框、_repeat_seen 从空开始 —— 同一个点第二次采样时,
        # 上一轮已记下的颜色会被再记一遍(或整批丢掉), 与"和已记录的全部都不一样
        # 才记录"的预期不符 (现场反馈)。
        self._repeat_colors = [list(_g) for _g in _existing]
        self._repeat_seen = []
        for _g in _existing:
            _seen = set()
            for _it in list(_g or []):
                try:
                    _base, _tol = self._split_color_and_tol(_it)
                except Exception:
                    _base = _it
                try:
                    _key = str(self._try_normalize_hex(_base) or _base or "").strip().upper()
                except Exception:
                    _key = str(_base or "").strip().upper()
                if _key:
                    _seen.add(_key)
            self._repeat_seen.append(_seen)
        self._repeat_running = True
        self._repeat_last_ui_ts = 0.0
        # 立刻把"已有记录"写回框里: 否则在下一次 tick 刷新之前, 色值框是空的,
        # 看起来像把用户之前采到的颜色弄丢了。
        try:
            _groups = []
            for _arr in list(self._repeat_colors or []):
                try:
                    _groups.append(self._repeat_value_sep.join(
                        [str(_s) for _s in list(_arr or []) if str(_s).strip()]))
                except Exception:
                    _groups.append("")
            self.color_value_display.setText(
                self._repeat_coord_display_sep.join(_groups) if any(bool(_g) for _g in _groups) else "")
        except Exception:
            pass
        try:
            self.pick_btn.setEnabled(False)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('WIZaGI7L1J4+Zphe76xsGOY='), None)
            if eff is not None:
                eff.setOpacity(0.45)
        except Exception:
            pass
        try:
            self.coord_display.setEnabled(False)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('WJVcFJfw6Y45SodC77ZaA+8w7eNtXQ=='), None)
            if eff is not None:
                eff.setOpacity(0.45)
        except Exception:
            pass
        try:
            self._ensure_win32_dc()
        except Exception:
            pass
        if int(duration_ms) > 0:
            self._repeat_end_ts = float(time.monotonic()) + float(int(duration_ms)) / 1000.0
        else:
            self._repeat_end_ts = 0.0
        try:
            self._repeat_timer.setInterval(max(1, int(interval_ms)))
        except Exception:
            pass
        try:
            self._repeat_timer.start()
        except Exception:
            pass

    def _stop_repeat_session(self, set_button_off: bool = True):
        if bool(getattr(self, _afd('WIRWC4D1wrUkUJpL/A=='), None) is not None):
            try:
                if self._repeat_timer.isActive():
                    self._repeat_timer.stop()
            except Exception:
                pass
        if bool(getattr(self, _afd('WIRWC4D1wrUiTJlA56Fi'), False)):
            self._repeat_running = False
        try:
            self._release_win32_dc()
        except Exception:
            pass
        try:
            self._backend_snapshot_release()
        except Exception:
            pass
        try:
            groups = []
            for arr in list(getattr(self, _afd('WIRWC4D1wrUzVptB/Lw='), []) or []):
                try:
                    groups.append(self._repeat_value_sep.join([s for s in list(arr or []) if str(s).strip()]))
                except Exception:
                    groups.append("")
            if any([bool(g) for g in groups]):
                self.color_value_display.setText(self._repeat_coord_display_sep.join(groups))
            else:
                self.color_value_display.setText("")
        except Exception:
            pass
        try:
            self.pick_btn.setEnabled(True)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('WIZaGI7L1J4+Zphe76xsGOY='), None)
            if eff is not None:
                eff.setOpacity(1.0)
        except Exception:
            pass
        try:
            self.coord_display.setEnabled(True)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('WJVcFJfw6Y45SodC77ZaA+8w7eNtXQ=='), None)
            if eff is not None:
                eff.setOpacity(1.0)
        except Exception:
            pass
        if set_button_off:
            try:
                if bool(getattr(self.btn_pick_start, _afd('boVwE4D33Y80'))()):
                    self._repeat_internal_toggle = True
                    try:
                        self.btn_pick_start.setChecked(False)
                    finally:
                        self._repeat_internal_toggle = False
            except Exception:
                pass

    def _hard_stop_repeat_session(self):
        try:
            if self._repeat_timer.isActive():
                self._repeat_timer.stop()
        except Exception:
            pass
        try:
            self._repeat_running = False
        except Exception:
            pass
        try:
            self._repeat_coords = []
        except Exception:
            pass
        try:
            self._repeat_colors = []
        except Exception:
            pass
        try:
            self._repeat_seen = []
        except Exception:
            pass
        try:
            self._repeat_end_ts = 0.0
        except Exception:
            pass
        try:
            self._release_win32_dc()
        except Exception:
            pass
        try:
            self._backend_snapshot_release()
        except Exception:
            pass
        try:
            self.pick_btn.setEnabled(True)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('WIZaGI7L1J4+Zphe76xsGOY='), None)
            if eff is not None:
                eff.setOpacity(1.0)
        except Exception:
            pass
        try:
            self.coord_display.setEnabled(True)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('WJVcFJfw6Y45SodC77ZaA+8w7eNtXQ=='), None)
            if eff is not None:
                eff.setOpacity(1.0)
        except Exception:
            pass
        try:
            self._repeat_internal_toggle = True
            try:
                self.btn_pick_start.setChecked(False)
            finally:
                self._repeat_internal_toggle = False
        except Exception:
            pass

    def _on_repeat_timer_tick(self):
        if not bool(getattr(self, _afd('WIRWC4D1wrUiTJlA56Fi'), False)):
            return
        coords = list(getattr(self, _afd('WIRWC4D1wrUzVphc6rw='), []) or [])
        if not coords:
            self._stop_repeat_session(set_button_off=True)
            return
        now = float(time.monotonic())
        end_ts = float(getattr(self, _afd('WIRWC4D1wrU1V5Nx+rw='), 0.0) or 0.0)
        for i, p in enumerate(coords):
            c = self._grab_pixel_color(p)
            hx = self._color_to_hex(c)
            if not hx:
                continue
            try:
                seen = self._repeat_seen[i]
            except Exception:
                seen = set()
                try:
                    self._repeat_seen[i] = seen
                except Exception:
                    pass
            if hx in seen:
                continue
            try:
                seen.add(hx)
            except Exception:
                pass
            try:
                self._repeat_colors[i].append(hx)
            except Exception:
                pass

        try:
            if (now - float(getattr(self, _afd('WIRWC4D1wrU8WIRa0bpsM+si'), 0.0) or 0.0)) >= 0.05:
                groups = []
                for arr in list(getattr(self, _afd('WIRWC4D1wrUzVptB/Lw='), []) or []):
                    try:
                        groups.append(self._repeat_value_sep.join([s for s in list(arr or []) if str(s).strip()]))
                    except Exception:
                        groups.append("")
                self.color_value_display.setText(self._repeat_coord_display_sep.join(groups) if any([bool(g) for g in groups]) else "")
                self._repeat_last_ui_ts = now
        except Exception:
            pass

        if end_ts > 0.0 and now >= end_ts:
            self._stop_repeat_session(set_button_off=True)

    def set_node_item(self, node_item):
        self._node_item = node_item
        try:
            self.target_selector.set_node_item(node_item)
        except Exception:
            pass
        params = getattr(node_item, _afd('d5dBGojn'), {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('ZJdBH7r90g=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            try:
                rec_mode = str(params.get(_afd('71m1nm0/UELx3Euh'), _afd('4n++nmokUELx3Euh')) or _afd('4n++nmokUELx3Euh'))
            except Exception:
                rec_mode = _afd('4n++nmokUELx3Euh')
            try:
                idx = self.rec_mode_combo.findText(lv(rec_mode))
            except Exception:
                idx = -1
            if idx >= 0:
                try:
                    self.rec_mode_combo.setCurrentIndex(idx)
                except Exception:
                    pass
            try:
                mode = str(params.get(_afd('4nmlk2wmUELx3Euh'), _afd('4numnGctU2XG0X6c')) or _afd('4numnGctU2XG0X6c'))
            except Exception:
                mode = _afd('4numnGctU2XG0X6c')
            try:
                idx = self.mode_combo.findText(lv(mode))
            except Exception:
                idx = -1
            if idx >= 0:
                try:
                    self.mode_combo.setCurrentIndex(idx)
                except Exception:
                    pass
            try:
                self.reverse_judge_cb.setChecked(bool(params.get(_afd('4nm+nnUFU2L032GD'), False)))
            except Exception:
                pass

            try:
                self.rec_range_edit.setText(str(params.get(_afd('71m1nm0/XmbT3Gya'), "") or ""))
            except Exception:
                pass

            try:
                if mode in {_afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')}:
                    coord_text = str(params.get(_afd('4mujnUUT'), "") or "")
                    if not coord_text.strip():
                        x = params.get(_afd('4mujnUUT7g=='), params.get(_afd('Xw=='), ""))
                        y = params.get(_afd('4mujnUUT7w=='), params.get(_afd('Xg=='), ""))
                        coord_text = "" if (x == "" or y == "") else f"{x}, {y}"
                    self.coord_display.setText(coord_text)
                else:
                    x = params.get(_afd('4mujnUUT7g=='), params.get(_afd('Xw=='), ""))
                    y = params.get(_afd('4mujnUUT7w=='), params.get(_afd('Xg=='), ""))
                    self.coord_display.setText("" if (x == "" or y == "") else f"{x}, {y}")
            except Exception:
                pass
            try:
                self._update_preview_block_count_from_coord_text()
            except Exception:
                pass
            try:
                raw_color = str(params.get(_afd('7lSvk2wm'), _afd('JLB1PaPS8A==')) or _afd('JLB1PaPS8A=='))
            except Exception:
                raw_color = _afd('JLB1PaPS8A==')
            try:
                if mode in {_afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')}:
                    self.color_value_display.setText(raw_color if raw_color.strip() else "")
                else:
                    base, _tol = self._split_color_and_tol(str(raw_color or ""))
                    r, g, b = _x0d92(base)
                    self._set_preview_color(r, g, b)
                    self.color_value_display.setText(f"#{int(r):02X}{int(g):02X}{int(b):02X}")
            except Exception:
                pass
            try:
                self.r_tol.setValue(int(params.get(_afd('VROdwgAjGA=='), 0) or 0))
                self.g_tol.setValue(int(params.get(_afd('QBOdwgAjGA=='), 0) or 0))
                self.b_tol.setValue(int(params.get(_afd('RROdwgAjGA=='), 0) or 0))
            except Exception:
                pass
            try:
                self._update_pick_btn_text()
            except Exception:
                pass

            if mode == _afd('4lKpnGctU2XG0X6c'):
                try:
                    region_data = params.get(_afd('WBC70QAPCA/cgxKxEQ=='), None)
                    b64_data = params.get(_afd('WBC70QAPCAzFiRGjIA=='), None)
                    if region_data is not None and b64_data:
                        rx = int(region_data.get(_afd('fw=='), 0))
                        ry = int(region_data.get(_afd('fg=='), 0))
                        rw = int(region_data.get(_afd('cA=='), 0))
                        rh = int(region_data.get(_afd('bw=='), 0))
                        if rw > 0 and rh > 0:
                            decoded = QByteArray.fromBase64(b64_data.encode(_afd('ZoVQEow=')))
                            img = QImage()
                            if img.loadFromData(decoded, _afd('V7h0')) and (not img.isNull()):
                                self._region_rect = QRect(rx, ry, rw, rh)
                                self._ignore_points_changed = True
                                try:
                                    self.screenshot_preview.set_image(img, QPoint(rx, ry))

                                    coord_text = str(self.coord_display.text() or "")
                                    if coord_text.strip():
                                        items = self._parse_coord_items(coord_text)
                                        grid_points = []
                                        for item in items:
                                            parts = [p.strip() for p in item.replace(_afd('6Eq/'), _afd('Kw==')).split(_afd('Kw==')) if p.strip()]
                                            if len(parts) >= 2:
                                                gx = int(float(parts[0])) - rx
                                                gy = int(float(parts[1])) - ry
                                                if 0 <= gx < rw and 0 <= gy < rh:
                                                    grid_points.append((gx, gy))
                                        if grid_points:
                                            self.screenshot_preview.set_selected_points(grid_points)
                                finally:
                                    self._ignore_points_changed = False
                except Exception:
                    pass
            try:
                self.target_selector.load_from_params(params)
            except Exception:
                pass
        finally:
            self._loading = False

    def _script_name(self):
        ni = getattr(self, _afd('WJhcH4DL3541VA=='), None)
        name = None
        if ni is not None:
            try:
                name = getattr(ni, _afd('cJlBEIP42Z0PV5ZD6w=='), None)
            except Exception:
                name = None
            if not name:
                try:
                    sc = ni.scene()
                    name = getattr(sc, _afd('ZpVHEpPx6Z0/S5xI4qByM/Ew4+8='), None) if sc is not None else None
                except Exception:
                    name = None
        name = str(name or "").strip()
        return name if name else None

    def _on_rec_mode_changed(self, _i=0):
        if bool(getattr(self, _afd('WJpcGoH92I0='), False)):
            return
        try:
            mode = lv_rev(str(self.rec_mode_combo.currentText() or ""), [_afd('4n++nmokUELx3Euh'), _afd('4ma9nmokUELx3Euh')])
        except Exception:
            mode = ""
        if mode == _afd('4ma9nmokUELx3Euh'):
            try:
                has_target = bool(
                    self.target_selector.is_enabled()
                    and self.target_selector.selected_info() is not None
                )
            except Exception:
                has_target = False
            if not has_target:
                try:
                    QMessageBox.warning(self, L(_afd('aoVUJJH9xg==')), L(_afd('Y5pUJJfx1bUyWJRF66FhM/E06+5GUChxYJNH')))
                except Exception:
                    pass
                try:
                    idx = self.rec_mode_combo.findText(lv(_afd('4n++nmokUELx3Euh')))
                except Exception:
                    idx = -1
                if idx >= 0:
                    try:
                        self.rec_mode_combo.blockSignals(True)
                        self.rec_mode_combo.setCurrentIndex(int(idx))
                    except Exception:
                        pass
                    finally:
                        try:
                            self.rec_mode_combo.blockSignals(False)
                        except Exception:
                            pass
                return
        mark_dirty(self)

    def _save_to_node(self):
        if bool(getattr(self, _afd('WJpcGoH92I0='), False)):
            return
        ni = getattr(self, _afd('WJhcH4DL3541VA=='), None)
        if ni is None:
            return
        params = getattr(ni, _afd('d5dBGojn'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
            params = ni.params

        try:
            params[_afd('71m1nm0/UELx3Euh')] = lv_rev(str(self.rec_mode_combo.currentText() or ""), [_afd('4n++nmokUELx3Euh'), _afd('4ma9nmokUELx3Euh')]) or _afd('4n++nmokUELx3Euh')
        except Exception:
            pass
        try:
            params[_afd('4nmlk2wmUELx3Euh')] = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')]) or _afd('4numnGctU2XG0X6c')
        except Exception:
            pass
        try:
            params[_afd('4nm+nnUFU2L032GD')] = bool(self.reverse_judge_cb.isChecked())
        except Exception:
            pass
        try:
            coord_text = str(self.coord_display.text() or "").strip()
        except Exception:
            coord_text = ""
        try:
            params[_afd('4mujnUUT')] = coord_text
        except Exception:
            pass
        try:
            x_val = ""
            y_val = ""
            if coord_text:
                first = self._parse_coord_items(coord_text)[0] if self._parse_coord_items(coord_text) else ""
                parts = [p.strip() for p in str(first or "").replace(_afd('6Eq/'), _afd('Kw==')).split(_afd('Kw==')) if p.strip()]
                if len(parts) >= 2:
                    x_val = str(int(float(parts[0])))
                    y_val = str(int(float(parts[1])))
            params[_afd('4mujnUUT7g==')] = x_val
            params[_afd('4mujnUUT7w==')] = y_val
            params[_afd('Xw==')] = x_val
            params[_afd('Xg==')] = y_val
        except Exception:
            pass
        try:
            params[_afd('71m1nm0/XmbT3Gya')] = str(self.rec_range_edit.text() or "").strip()
        except Exception:
            pass
        try:
            params[_afd('7lSvk2wm')] = str(self.color_value_display.text() or "").strip()
        except Exception:
            pass
        try:
            params[_afd('VROdwgAjGA==')] = int(self.r_tol.value())
            params[_afd('QBOdwgAjGA==')] = int(self.g_tol.value())
            params[_afd('RROdwgAjGA==')] = int(self.b_tol.value())
        except Exception:
            pass

        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('4numnGctU2XG0X6c'), _afd('4lKpnGctU2XG0X6c'), _afd('4lKpnUk1U2XG0X6c')])
        except Exception:
            mode = ""
        if mode == _afd('4lKpnGctU2XG0X6c'):
            try:
                rr = getattr(self, _afd('WIRWHIz72LUiXJRa'), None)
                img = getattr(self.screenshot_preview, _afd('WJ9eGoLx'), None)
                if rr is not None and img is not None and (not img.isNull()):
                    params[_afd('WBC70QAPCA/cgxKxEQ==')] = {
                        _afd('fw=='): int(rr.x()), _afd('fg=='): int(rr.y()),
                        _afd('cA=='): int(rr.width()), _afd('bw=='): int(rr.height()),
                    }
                    b = QByteArray()
                    buf = QBuffer(b)
                    buf.open(QIODevice.WriteOnly)
                    img.save(buf, _afd('V7h0'))
                    buf.close()
                    params[_afd('WBC70QAPCAzFiRGjIA==')] = bytes(b.toBase64()).decode(_afd('ZoVQEow='))
            except Exception:
                pass
        try:
            self.target_selector.save_to_params(params)
        except Exception:
            pass
        try:
            ni.update()
        except Exception:
            pass


        try:
            sc = ni.scene()
            if sc is not None:
                for _v in (list(sc.views()) if hasattr(sc, _afd('cZ9WDJY=')) else []):
                    fn = getattr(_v, _afd('WIRWCpDxxZ4PX4JC4pB3Cfkj6/lx'), None)
                    if callable(fn):
                        fn()
        except Exception:
            pass
        try:
            mark_clean(self)
        except Exception:
            pass

class _xa639(QObject):
    def __init__(self, allowed=None, parent=None):
        super().__init__(parent)
        try:
            self._allowed = set(allowed or [])
        except Exception:
            self._allowed = set()

    def set_allowed(self, allowed):
        try:
            self._allowed = set(allowed or [])
        except Exception:
            self._allowed = set()

    def eventFilter(self, obj, event):
        try:
            if event is None or event.type() != QEvent.Show:
                return False
            if not isinstance(obj, QWidget):
                return False
            if not bool(getattr(obj, _afd('boVkEovw2Z0='))()):
                return False
            try:
                if obj in self._allowed:
                    return False
            except Exception:
                pass
            p = getattr(obj, _afd('d5dBHovg'), None)
            if callable(p):
                p = p()
            while p is not None:
                try:
                    if p in self._allowed:
                        return False
                except Exception:
                    pass
                try:
                    p = p.parent()
                except Exception:
                    break

            flags = int(obj.windowFlags())
            popup_mask = int(Qt.Popup) | int(Qt.ToolTip) | int(Qt.SplashScreen)
            if flags & popup_mask:
                try:
                    obj.hide()
                except Exception:
                    pass
                return True
            try:
                title = str(obj.windowTitle() or "")
            except Exception:
                title = ""
            try:
                w = int(obj.width())
                h = int(obj.height())
            except Exception:
                w, h = 0, 0
            if (not title.strip()) and (w <= 16 or h <= 16):
                try:
                    obj.hide()
                except Exception:
                    pass
                return True
        except Exception:
            return False
        return False


def show_color_recognition_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        if bool(getattr(view, _afd('WJlDHov92I0PWphC4b1aHvoy4e13TT1qaJhsHoH9woUi'), False)):
            return
        view._opening_color_recognition_editor = True
    except Exception:
        pass
    def _clear_guard():
        try:
            view._opening_color_recognition_editor = False
        except Exception:
            pass
    try:
        QTimer.singleShot(0, _clear_guard)
    except Exception:
        _clear_guard()
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    app = QApplication.instance()
    blocker = None
    try:
        blocker = getattr(app, _afd('WJdVJIb72oUiZpJK57tqHsAz4uV6Tyxx'), None) if app is not None else None
    except Exception:
        blocker = None
    if blocker is not None and app is not None:
        try:
            app.removeEventFilter(blocker)
        except Exception:
            pass
        try:
            blocker.deleteLater()
        except Exception:
            pass
        try:
            delattr(app, _afd('WJdVJIb72oUiZpJK57tqHsAz4uV6Tyxx'))
        except Exception:
            pass
    blocker = None
    if app is not None:
        try:
            blocker = _xa639(allowed=[view.window() or view], parent=app)
            app.installEventFilter(blocker)
            setattr(app, _afd('WJdVJIb72oUiZpJK57tqHsAz4uV6Tyxx'), blocker)
        except Exception:
            blocker = None
    dlg = ColorRecognitionSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        dlg._apply_theme_now()
    except Exception:
        pass
    try:
        view._color_recognition_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    if blocker is not None:
        try:
            blocker.set_allowed([dlg, view.window() or view])
        except Exception:
            pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('dZNUEpbg05gPX5hC4qByM+g44O52Uw==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
    if app is not None and blocker is not None:
        def _remove_blocker():
            if app is None or blocker is None:
                return
            try:
                app.removeEventFilter(blocker)
            except Exception:
                pass
            try:
                blocker.deleteLater()
            except Exception:
                pass
            try:
                if getattr(app, _afd('WJdVJIb72oUiZpJK57tqHsAz4uV6Tyxx'), None) is blocker:
                    delattr(app, _afd('WJdVJIb72oUiZpJK57tqHsAz4uV6Tyxx'))
            except Exception:
                pass
        try:
            QTimer.singleShot(200, _remove_blocker)
        except Exception:
            _remove_blocker()
