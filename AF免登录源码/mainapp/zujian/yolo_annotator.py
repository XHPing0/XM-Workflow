














from __future__ import annotations
import base64 as _afb
_afk = b"w\xed\x1a\xf6\x03\xd4\xe0\xbf8\xe0\x1f\x91\x03\x96\x17\x0e'\xcd\x1cc\xc4P\xc2\x12"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import math
from typing import List, Optional

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import (QAction, QBrush, QColor, QFont, QImage, QPainter,
                           QPen, QPixmap)
from PySide6.QtWidgets import (
    QAbstractItemView, QColorDialog, QHBoxLayout, QInputDialog, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from mainapp.zujian.lang_table import t as L


CLASS_COLORS = (
    _afd('VKtcwkfgpA=='), _afd('VN5YzjGS1g=='), _afd('VN8otTbhpQ=='), _afd('VKsvz0bkog=='), _afd('VKwiwzaS1w=='),
    _afd('VKhZwjvt2Q=='), _afd('VNwutDuV1g=='), _afd('VKhbtDDk2A=='), _afd('VNspwDWS0Q=='), _afd('VKsjwTDl1g=='),
)

MIN_BOX_PX = 6.0
HANDLE_R = 4.5
ZOOM_MIN, ZOOM_MAX = 0.05, 12.0
RPAN_CLICK_MAX = 4.0


def class_color(cls_id: int) -> QColor:
    return QColor(CLASS_COLORS[int(cls_id) % len(CLASS_COLORS)])


class AnnotationCanvas(QWidget):
    

    boxesChanged = Signal()
    selectionChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(320, 240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._image: Optional[QImage] = None
        self._image_path = ""
        self._boxes: List[dict] = []
        self._selected = -1
        self._classes: List[str] = []
        self._class_colors: dict = {}
        self._active_class = 0

        self._scale = 1.0
        self._off_x = 0.0
        self._off_y = 0.0

        self._mode = ""
        self._press_pos = QPointF()
        self._cur_pos = QPointF()
        self._rubber = QRectF()
        self._move_start_boxes: List[dict] = []
        self._resize_handle = -1
        self._pan_start = QPointF()
        self._pan_off = (0.0, 0.0)
        self._rpan_dragged = False
        self._space_held = False

        self._preview_boxes: List[dict] = []



    def set_image(self, path: str) -> None:
        self._image_path = str(path or "")
        img = QImage()
        if self._image_path and img.load(self._image_path):
            self._image = img
        else:
            self._image = None
        self.set_boxes([])
        self.fit()

    def set_image_qimage(self, img: QImage) -> None:
        
        self._image_path = ""
        self._image = img if (img is not None and not img.isNull()) else None
        self.set_boxes([])
        self.fit()

    def image_size(self) -> tuple:
        if self._image is None:
            return (0, 0)
        return (self._image.width(), self._image.height())

    def set_classes(self, classes: List[str]) -> None:
        self._classes = [str(c) for c in classes]

    def set_class_colors(self, colors: Optional[dict]) -> None:
        
        self._class_colors = {}
        for k, v in (colors or {}).items():
            try:
                c = QColor(str(v))
                if c.isValid():
                    self._class_colors[str(k)] = c.name()
            except Exception:
                continue
        self.update()

    def class_color_for(self, cls_id: int) -> QColor:
        
        if 0 <= int(cls_id) < len(self._classes):
            name = self._classes[int(cls_id)]
            hexs = self._class_colors.get(name)
            if hexs:
                c = QColor(hexs)
                if c.isValid():
                    return c
        return class_color(cls_id)

    def set_active_class(self, idx: int) -> None:
        try:
            self._active_class = int(idx)
        except Exception:
            self._active_class = 0

    def set_boxes(self, boxes: List[dict]) -> None:
        self._boxes = []
        for b in boxes or []:
            try:
                self._boxes.append({
                    _afd('FIFp'): int(b.get(_afd('FIFp'), 0)),
                    _afd('D9w='): float(b.get(_afd('D9w='), 0)), _afd('Dtw='): float(b.get(_afd('Dtw='), 0)),
                    _afd('D98='): float(b.get(_afd('D98='), 0)), _afd('Dt8='): float(b.get(_afd('Dt8='), 0)),
                })
            except Exception:
                continue
        self._selected = -1
        self._preview_boxes = []
        self.boxesChanged.emit()
        self.selectionChanged.emit()
        self.update()

    def boxes(self) -> List[dict]:
        return [dict(b) for b in self._boxes]

    def set_preview_boxes(self, boxes: List[dict]) -> None:
        
        self._preview_boxes = []
        for b in boxes or []:
            try:
                self._preview_boxes.append({
                    _afd('FIFp'): int(b.get(_afd('FIFp'), 0)),
                    _afd('FIJ0kA=='): float(b.get(_afd('FIJ0kA=='), 0.0)),
                    _afd('D9w='): float(b.get(_afd('D9w='), 0)), _afd('Dtw='): float(b.get(_afd('Dtw='), 0)),
                    _afd('D98='): float(b.get(_afd('D98='), 0)), _afd('Dt8='): float(b.get(_afd('Dt8='), 0)),
                })
            except Exception:
                continue
        self.update()

    def selected_index(self) -> int:
        return self._selected

    def delete_selected(self) -> None:
        if 0 <= self._selected < len(self._boxes):
            self._boxes.pop(self._selected)
            self._selected = -1
            self.boxesChanged.emit()
            self.selectionChanged.emit()
            self.update()



    def fit(self) -> None:
        if self._image is None:
            self._scale = 1.0
            self._off_x = self._off_y = 0.0
            self.update()
            return
        iw, ih = self._image.width(), self._image.height()
        if iw <= 0 or ih <= 0:
            return
        margin = 12.0
        sx = max(1e-6, (self.width() - 2 * margin)) / iw
        sy = max(1e-6, (self.height() - 2 * margin)) / ih
        self._scale = max(ZOOM_MIN, min(ZOOM_MAX, min(sx, sy)))
        self._off_x = (self.width() - iw * self._scale) / 2.0
        self._off_y = (self.height() - ih * self._scale) / 2.0
        self.update()

    def _img_to_widget(self, x: float, y: float) -> QPointF:
        return QPointF(self._off_x + x * self._scale,
                       self._off_y + y * self._scale)

    def _widget_to_img(self, p: QPointF) -> QPointF:
        return QPointF((p.x() - self._off_x) / max(1e-9, self._scale),
                       (p.y() - self._off_y) / max(1e-9, self._scale))

    def _clamp_img_point(self, p: QPointF) -> QPointF:
        if self._image is None:
            return p
        return QPointF(max(0.0, min(float(self._image.width()), p.x())),
                       max(0.0, min(float(self._image.height()), p.y())))



    def _handle_positions(self, box: dict):
        x1, y1, x2, y2 = box[_afd('D9w=')], box[_afd('Dtw=')], box[_afd('D98=')], box[_afd('Dt8=')]
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        pts = [(x1, y1), (cx, y1), (x2, y1),
               (x1, cy), (x2, cy),
               (x1, y2), (cx, y2), (x2, y2)]
        return [self._img_to_widget(px, py) for px, py in pts]

    def _hit_handle(self, pos: QPointF) -> int:
        if not (0 <= self._selected < len(self._boxes)):
            return -1
        for i, hp in enumerate(self._handle_positions(self._boxes[self._selected])):
            if (pos - hp).manhattanLength() <= HANDLE_R + 3:
                return i
        return -1

    def _hit_box(self, pos: QPointF) -> int:
        ip = self._widget_to_img(pos)
        for i in range(len(self._boxes) - 1, -1, -1):
            b = self._boxes[i]
            if min(b[_afd('D9w=')], b[_afd('D98=')]) <= ip.x() <= max(b[_afd('D9w=')], b[_afd('D98=')]) \
                    and min(b[_afd('Dtw=')], b[_afd('Dt8=')]) <= ip.y() <= max(b[_afd('Dtw=')], b[_afd('Dt8=')]):
                return i
        return -1



    def mousePressEvent(self, event):
        pos = QPointF(event.position())
        if event.button() == Qt.MiddleButton or \
                (event.button() == Qt.LeftButton and self._space_held):
            self._mode = _afd('B4x0')
            self._pan_start = pos
            self._pan_off = (self._off_x, self._off_y)
            self.setCursor(Qt.ClosedHandCursor)
            return
        if event.button() == Qt.RightButton:


            self._mode = _afd('BZ17mA==')
            self._rpan_dragged = False
            self._pan_start = pos
            self._pan_off = (self._off_x, self._off_y)
            self.setCursor(Qt.ClosedHandCursor)
            return
        if self._image is None:
            return
        if event.button() == Qt.LeftButton:
            self._press_pos = pos
            self._cur_pos = pos
            h = self._hit_handle(pos)
            if h >= 0:
                self._mode = _afd('BYhpn3mx')
                self._resize_handle = h
                return
            b = self._hit_box(pos)
            if b >= 0:
                if self._selected != b:
                    self._selected = b
                    self.selectionChanged.emit()
                self._mode = _afd('GoJskw==')
                self._move_start_boxes = [dict(x) for x in self._boxes]
                self.update()
                return

            if self._selected != -1:
                self._selected = -1
                self.selectionChanged.emit()
            self._mode = _afd('E597gQ==')
            self._rubber = QRectF(pos, pos)
            self.update()

    def mouseMoveEvent(self, event):
        pos = QPointF(event.position())
        self._cur_pos = pos
        if self._mode in (_afd('B4x0'), _afd('BZ17mA==')):
            dx = pos.x() - self._pan_start.x()
            dy = pos.y() - self._pan_start.y()
            if self._mode == _afd('BZ17mA==') and not self._rpan_dragged \
                    and math.hypot(dx, dy) > RPAN_CLICK_MAX:
                self._rpan_dragged = True
            self._off_x = self._pan_off[0] + dx
            self._off_y = self._pan_off[1] + dy
            self.update()
            return
        if self._mode == _afd('E597gQ=='):
            self._rubber = QRectF(self._press_pos, pos).normalized()
            self.update()
            return
        if self._mode == _afd('GoJskw==') and 0 <= self._selected < len(self._boxes):
            ip_now = self._widget_to_img(pos)
            ip_start = self._widget_to_img(self._press_pos)
            dx = ip_now.x() - ip_start.x()
            dy = ip_now.y() - ip_start.y()
            b0 = self._move_start_boxes[self._selected]
            b = self._boxes[self._selected]
            iw, ih = float(self._image.width()), float(self._image.height())
            bw = max(b0[_afd('D9w=')], b0[_afd('D98=')]) - min(b0[_afd('D9w=')], b0[_afd('D98=')])
            bh = max(b0[_afd('Dtw=')], b0[_afd('Dt8=')]) - min(b0[_afd('Dtw=')], b0[_afd('Dt8=')])

            nx1 = b0[_afd('D9w=')] + dx
            ny1 = b0[_afd('Dtw=')] + dy
            nx1 = max(0.0, min(iw - bw, nx1))
            ny1 = max(0.0, min(ih - bh, ny1))
            b[_afd('D9w=')] = nx1
            b[_afd('Dtw=')] = ny1
            b[_afd('D98=')] = nx1 + bw
            b[_afd('Dt8=')] = ny1 + bh
            self.update()
            return
        if self._mode == _afd('BYhpn3mx') and 0 <= self._selected < len(self._boxes):
            ip = self._clamp_img_point(self._widget_to_img(pos))
            b = self._boxes[self._selected]
            h = self._resize_handle
            if h in (0, 3, 5):
                b[_afd('D9w=')] = ip.x()
            if h in (2, 4, 7):
                b[_afd('D98=')] = ip.x()
            if h in (0, 1, 2):
                b[_afd('Dtw=')] = ip.y()
            if h in (5, 6, 7):
                b[_afd('Dt8=')] = ip.y()
            self.update()
            return

        if self._image is not None:
            if self._hit_handle(pos) >= 0 or self._hit_box(pos) >= 0:
                self.setCursor(Qt.ArrowCursor)
            else:
                self.setCursor(Qt.CrossCursor)

    def mouseReleaseEvent(self, event):
        pos = QPointF(event.position())
        if self._mode in (_afd('B4x0'), _afd('BZ17mA==')):
            self._mode = ""
            self.setCursor(Qt.CrossCursor if self._image is not None
                           else Qt.ArrowCursor)
            return
        if self._mode == _afd('E597gQ=='):
            self._mode = ""
            p1 = self._clamp_img_point(self._widget_to_img(self._press_pos))
            p2 = self._clamp_img_point(self._widget_to_img(pos))
            x1, x2 = sorted((p1.x(), p2.x()))
            y1, y2 = sorted((p1.y(), p2.y()))
            if (x2 - x1) >= MIN_BOX_PX and (y2 - y1) >= MIN_BOX_PX:
                cls_id = self._active_class if self._active_class >= 0 else 0
                self._boxes.append({_afd('FIFp'): cls_id, _afd('D9w='): x1, _afd('Dtw='): y1,
                                    _afd('D98='): x2, _afd('Dt8='): y2})
                self._selected = len(self._boxes) - 1
                self.boxesChanged.emit()
                self.selectionChanged.emit()
            self._rubber = QRectF()
            self.update()
            return
        if self._mode in (_afd('GoJskw=='), _afd('BYhpn3mx')):
            was_changed = self._mode == _afd('BYhpn3mx')
            self._mode = ""
            if was_changed:

                if 0 <= self._selected < len(self._boxes):
                    b = self._boxes[self._selected]
                    x1, x2 = sorted((b[_afd('D9w=')], b[_afd('D98=')]))
                    y1, y2 = sorted((b[_afd('Dtw=')], b[_afd('Dt8=')]))
                    if (x2 - x1) < MIN_BOX_PX or (y2 - y1) < MIN_BOX_PX:
                        self._boxes.pop(self._selected)
                        self._selected = -1
                    else:
                        b.update({_afd('D9w='): x1, _afd('Dtw='): y1, _afd('D98='): x2, _afd('Dt8='): y2})
                    self.boxesChanged.emit()
                    self.selectionChanged.emit()
            else:
                self.boxesChanged.emit()
            self.update()

    def wheelEvent(self, event):
        if self._image is None:
            return
        pos = QPointF(event.position())
        old = self._widget_to_img(pos)
        delta = event.angleDelta().y()
        factor = 1.25 if delta > 0 else (1.0 / 1.25 if delta < 0 else 1.0)
        new_scale = max(ZOOM_MIN, min(ZOOM_MAX, self._scale * factor))
        if new_scale == self._scale:
            return
        self._scale = new_scale
        self._off_x = pos.x() - old.x() * self._scale
        self._off_y = pos.y() - old.y() * self._scale
        self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self._space_held = True
            return
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.delete_selected()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key_Space:
            self._space_held = False
            return
        super().keyReleaseEvent(event)

    def contextMenuEvent(self, event):
        pos = QPointF(event.scenePos() if hasattr(event, _afd('BI5/mGaEj8w='))
                      else event.pos())
        if self._mode == _afd('BZ17mA==') or self._rpan_dragged:

            self._rpan_dragged = False
            return
        self._open_context_menu(pos, event.globalPos())

    def _open_context_menu(self, pos: QPointF, global_pos):
        

        idx = self._hit_box(pos)
        if idx < 0:
            menu = QMenu(self)
            act_fit = QAction(L(_afd('DoFFlXesv9lRlA==')), menu)
            act_full = QAction(L(_afd('DoFFlXesv8VXj3LOMqYn')), menu)
            menu.addAction(act_fit)
            menu.addAction(act_full)
            chosen = menu.exec(global_pos)
            if chosen is act_fit:
                self.fit()
            elif chosen is act_full:
                if self._image is not None:
                    cx = self.width() / 2.0
                    cy = self.height() / 2.0
                    ip = self._widget_to_img(QPointF(cx, cy))
                    self._scale = 1.0
                    self._off_x = cx - ip.x() * self._scale
                    self._off_y = cy - ip.y() * self._scale
                    self.update()
            return
        self._selected = idx
        self.selectionChanged.emit()
        box = self._boxes[idx]
        menu = QMenu(self)
        change_menu = menu.addMenu(L(_afd('DoFFlXesv9xQgXH2Zsl0Yka+bw==')))
        for i, name in enumerate(self._classes):
            act = QAction(_afd('DJA6NLT0m8I=').format(i, name), change_menu)
            act.setData(i)
            change_menu.addAction(act)
        act_del = QAction(L(_afd('DoFFlXesv9tdjHrlZsl1YV8=')), menu)
        menu.addAction(act_del)
        chosen = menu.exec(global_pos)
        if chosen is None:
            return
        if chosen is act_del or chosen.parent() is None and chosen.text() == act_del.text():
            self._boxes.pop(idx)
            self._selected = -1
            self.boxesChanged.emit()
            self.selectionChanged.emit()
            self.update()
            return
        data = chosen.data()
        try:
            box[_afd('FIFp')] = int(data)
            self.boxesChanged.emit()
            self.update()
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._boxes and self._mode == "":

            if getattr(self, _afd('KIhsk3GLhtZM'), None) is None:
                self._ever_fit = True
                self.fit()



    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor(24, 26, 30))
            if self._image is not None:
                target = QRectF(self._off_x, self._off_y,
                                self._image.width() * self._scale,
                                self._image.height() * self._scale)
                painter.setRenderHint(QPainter.SmoothPixmapTransform, self._scale < 2.0)
                painter.drawImage(target, self._image)

                painter.setPen(QPen(QColor(90, 96, 104), 1))
                painter.drawRect(target)

            def _draw_box(b, color: QColor, label: str, selected: bool,
                          dashed: bool = False):
                tl = self._img_to_widget(min(b[_afd('D9w=')], b[_afd('D98=')]),
                                         min(b[_afd('Dtw=')], b[_afd('Dt8=')]))
                br = self._img_to_widget(max(b[_afd('D9w=')], b[_afd('D98=')]),
                                         max(b[_afd('Dtw=')], b[_afd('Dt8=')]))
                rect = QRectF(tl, br)
                pen = QPen(color, 2 if selected else 1.6)
                if dashed:
                    pen.setStyle(Qt.DashLine)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(rect)


                if label:
                    f = QFont(self.font())
                    f.setPointSize(8)
                    painter.setFont(f)
                    tag_h = 16.0
                    fm = painter.fontMetrics()
                    tag_w = max(40.0, fm.horizontalAdvance(label) + 8.0)
                    ty = tl.y() - tag_h - 1
                    if ty < 0:
                        ty = br.y() + 1
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(color)
                    painter.drawRect(QRectF(tl.x(), ty, tag_w, tag_h))
                    painter.setPen(QColor(255, 255, 255))
                    painter.drawText(QRectF(tl.x() + 2, ty, tag_w - 4, tag_h),
                                     Qt.AlignVCenter | Qt.AlignLeft, label)

            for b in self._preview_boxes:
                color = self.class_color_for(b.get(_afd('FIFp'), 0))
                label = _afd('DJA6jTn60JpF').format(
                    self._class_name(b.get(_afd('FIFp'), 0)), b.get(_afd('FIJ0kA=='), 0.0))
                _draw_box(b, color, label, False, dashed=True)
            for i, b in enumerate(self._boxes):
                color = self.class_color_for(b[_afd('FIFp')])
                label = _afd('DJA=').format(self._class_name(b[_afd('FIFp')]))
                _draw_box(b, color, label, i == self._selected)
            if self._selected >= 0 and self._selected < len(self._boxes):
                color = self.class_color_for(self._boxes[self._selected][_afd('FIFp')])
                painter.setPen(QPen(color, 1.4))
                painter.setBrush(color)
                for hp in self._handle_positions(self._boxes[self._selected]):
                    painter.drawRect(QRectF(hp.x() - HANDLE_R, hp.y() - HANDLE_R,
                                            HANDLE_R * 2, HANDLE_R * 2))
            if self._mode == _afd('E597gQ==') and not self._rubber.isNull():
                painter.setPen(QPen(QColor(80, 200, 255), 1.4, Qt.DashLine))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(self._rubber)
            if self._image is None:
                painter.setPen(QColor(140, 146, 154))
                painter.drawText(self.rect(), Qt.AlignCenter, L(_afd('DoFFlWK6lt5Lv3H+XP96b0Co')))
        finally:
            painter.end()

    def _class_name(self, cls_id: int) -> str:
        if 0 <= int(cls_id) < len(self._classes):
            return self._classes[int(cls_id)]
        return _afd('FIF7hXD0m8I=').format(int(cls_id))


class ClassPanelWidget(QWidget):
    

    activeClassChanged = Signal(int)
    classesChanged = Signal(list)
    classColorChanged = Signal(int, str)

    def __init__(self, parent=None,
                 can_delete=None, rename_handler=None, color_handler=None):
        

        super().__init__(parent)
        self._can_delete = can_delete
        self._rename_handler = rename_handler
        self._color_handler = color_handler
        self._colors: dict = {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.title = QLabel(L(_afd('DoFFlW+1k8xnlHblb/M=')))
        lay.addWidget(self.title)
        self.listw = QListWidget()
        self.listw.setSelectionMode(QAbstractItemView.SingleSelection)
        self.listw.setContextMenuPolicy(Qt.CustomContextMenu)
        self.listw.customContextMenuRequested.connect(self._on_context_menu)
        self.listw.currentRowChanged.connect(self._on_current_changed)
        lay.addWidget(self.listw, 1)
        row = QHBoxLayout()
        row.setSpacing(4)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(L(_afd('DoFFlW+1k8xngXv1XOZ/')))
        self.edit.returnPressed.connect(self.add_class)
        self.btn_add = QPushButton(L(_afd('DoFFlW+1k8xngXv1')))
        self.btn_add.clicked.connect(self.add_class)
        row.addWidget(self.edit, 1)
        row.addWidget(self.btn_add)
        lay.addLayout(row)
        self.hint = QLabel(L(_afd('DoFFlW+1k8xniHb/dw==')))
        self.hint.setWordWrap(True)
        lay.addWidget(self.hint)

    def set_class_colors(self, colors: Optional[dict]) -> None:
        
        self._colors = {}
        for k, v in (colors or {}).items():
            try:
                c = QColor(str(v))
                if c.isValid():
                    self._colors[str(k)] = c.name()
            except Exception:
                continue
        self._refresh_icons()

    def class_colors(self) -> dict:
        return dict(self._colors)

    def set_classes(self, classes: List[str], active: int = 0) -> None:
        self.listw.blockSignals(True)
        self.listw.clear()
        for i, name in enumerate(classes or []):
            self.listw.addItem(_afd('DJA6NLT0m8I=').format(i, name))
        self.listw.blockSignals(False)
        row = max(0, min(len(classes or []) - 1, int(active)))
        if row >= 0 and self.listw.count() > 0:
            self.listw.setCurrentRow(row)
        self._refresh_icons()

    def _refresh_icons(self):
        
        for i in range(self.listw.count()):
            name = self.listw.item(i).text().split(_afd('Vy+t1g=='), 1)[-1]
            hexs = self._colors.get(name)
            c = QColor(hexs) if hexs else None
            if c is None or not c.isValid():
                c = class_color(i)


            img = QPixmap(14, 14)
            img.fill(Qt.transparent)
            p = QPainter(img)
            p.setPen(QPen(QColor(120, 120, 120), 1))
            p.setBrush(QBrush(c))
            p.drawRect(1, 1, 12, 12)
            p.end()
            self.listw.item(i).setIcon(img)

    def active_class(self) -> int:
        return max(0, self.listw.currentRow())

    def _on_current_changed(self, row: int):
        self.activeClassChanged.emit(max(0, row))

    def add_class(self):
        name = self.edit.text().strip()
        if not name:
            return
        names = [self.listw.item(i).text().split(_afd('Vy+t1g=='), 1)[-1]
                 for i in range(self.listw.count())]
        if name in names:
            QMessageBox.information(self, L(_afd('Gp59qXe9kA==')), L(_afd('DoFFlW+1k8xnhGrh')))
            return
        names.append(name)
        self.edit.clear()
        self.set_classes(names, active=len(names) - 1)
        self.classesChanged.emit(names)

    def _on_context_menu(self, pos: QPoint):
        row = self.listw.currentRow()
        if row < 0:
            return
        menu = QMenu(self)
        act_rename = QAction(L(_afd('DoFFlW+1k8xnknr/Yvty')), menu)
        act_color = QAction(L(_afd('DoFFlW+1k8xng3D9bOQ=')), menu)
        act_del = QAction(L(_afd('DoFFlW+1k8xnhHr9ZuJy')), menu)
        menu.addAction(act_rename)
        menu.addAction(act_color)
        menu.addAction(act_del)
        chosen = menu.exec(self.listw.mapToGlobal(pos))
        if chosen is act_rename:
            if self._rename_handler is not None:
                ok, reason = self._rename_handler(row)
                if not ok:
                    QMessageBox.warning(self, L(_afd('Gp59qXe9kA==')), reason)
                return
        elif chosen is act_color:
            self._change_color(row)
            return
        elif chosen is act_del:
            if self._can_delete is not None:
                ok, reason = self._can_delete(row)
                if not ok:
                    QMessageBox.warning(self, L(_afd('Gp59qXe9kA==')), reason)
                    return
            names = [self.listw.item(i).text().split(_afd('Vy+t1g=='), 1)[-1]
                     for i in range(self.listw.count())]
            removed = names.pop(row)
            self._colors.pop(removed, None)
            self.set_classes(names, active=max(0, row - 1))
            self.classesChanged.emit(names)
            self.classColorChanged.emit(-1, "")
            return

    def _change_color(self, row: int):
        
        names = [self.listw.item(i).text().split(_afd('Vy+t1g=='), 1)[-1]
                 for i in range(self.listw.count())]
        if not (0 <= row < len(names)):
            return
        name = names[row]
        cur = self._colors.get(name)
        init = QColor(cur) if cur else class_color(row)
        c = QColorDialog.getColor(init, self, L(_afd('DoFFlW+1k8xng3D9bOQ=')))
        if not c.isValid():
            return
        if self._color_handler is not None:
            ok, reason = self._color_handler(row, c)
            if not ok:
                QMessageBox.warning(self, L(_afd('Gp59qXe9kA==')), reason)
                return
        self._colors[name] = c.name()
        self._refresh_icons()
        self.classColorChanged.emit(row, c.name())
