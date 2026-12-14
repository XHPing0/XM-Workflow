# -*- coding: utf-8 -*-

















from __future__ import annotations
import base64 as _afb
_afk = b'O.\xd8W`\x0cu\xf2P\xfa\xf7\xbd\x9e\xb9/\xe5\x1b\xac\\T\x9aY\x98.'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import math
import os

import cv2
import numpy as np

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QCursor,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QGraphicsEllipseItem,
    QGraphicsPathItem,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
)





def _x8f3a(cx: float, cy: float, outer: float, inner: float) -> QPolygonF:
    
    import math
    pts = []
    for i in range(10):
        r = outer if i % 2 == 0 else inner
        ang = math.pi / 2 + i * math.pi / 5.0
        pts.append(QPointF(cx + r * math.cos(ang), cy - r * math.sin(ang)))
    return QPolygonF(pts)


def _xf693() -> QCursor:
    
    pm = QPixmap(28, 28)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    pen = QPen(QColor(0, 0, 0), 4.5, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(4, 24), QPointF(17, 11))
    pen = QPen(QColor(255, 255, 255), 2.0, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(4, 24), QPointF(17, 11))

    star = _x8f3a(17.5, 9.0, 7.0, 3.2)
    p.setBrush(QColor(255, 255, 255))
    p.setPen(QPen(QColor(0, 0, 0), 1.4))
    p.drawPolygon(star)
    p.end()
    return QCursor(pm, hotX=17, hotY=10)


def _xa214(size: int = 12, zoom: float = 1.0) -> QCursor:
    






    try:
        z = max(0.05, float(zoom or 1.0))
    except Exception:
        z = 1.0
    d = max(4, min(128, int(round(int(size) * z))))
    side = d + 8
    pm = QPixmap(side, side)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    cx = cy = side // 2
    p.setPen(QPen(QColor(0, 0, 0), 2.0))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(cx - d / 2.0, cy - d / 2.0, d, d)
    p.setPen(QPen(QColor(255, 255, 255), 1.0))
    p.drawEllipse(cx - d / 2.0 - 1, cy - d / 2.0 - 1, d + 2, d + 2)

    p.setPen(QPen(QColor(255, 0, 0), 1.6))
    p.drawLine(cx - 4, cy, cx + 4, cy)
    p.drawLine(cx, cy - 4, cx, cy + 4)
    p.end()
    return QCursor(pm, hotX=cx, hotY=cy)


class _x0542(QGraphicsView):
    

    def __init__(self, owner, parent=None):
        super().__init__(parent)
        self._owner = owner
        self._panning = False
        self._pan_last = None
        try:
            self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        except Exception:
            pass
        try:
            self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
            self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        except Exception:
            pass
        try:
            self.setFrameShape(QGraphicsView.NoFrame)
        except Exception:
            pass
        self.setMouseTracking(True)


        self._brush_ring = QGraphicsEllipseItem()
        self._brush_ring_white = QGraphicsEllipseItem()
        try:
            _pen = QPen(QColor(20, 20, 20), 2.0)
            _pen.setCosmetic(True)
            self._brush_ring.setPen(_pen)
            self._brush_ring.setZValue(20)
            self._brush_ring.setVisible(False)
            _pen_w = QPen(QColor(255, 255, 255), 1.0)
            _pen_w.setCosmetic(True)
            self._brush_ring_white.setPen(_pen_w)
            self._brush_ring_white.setZValue(19)
            self._brush_ring_white.setVisible(False)
        except Exception:
            pass

    def set_brush_ring(self, x: float, y: float, diameter: float) -> None:
        try:
            d = max(2.0, float(diameter))
            self._brush_ring.setRect(x - d / 2.0, y - d / 2.0, d, d)
            self._brush_ring_white.setRect(
                x - d / 2.0 - 1.0, y - d / 2.0 - 1.0, d + 2.0, d + 2.0)
            self._brush_ring.setVisible(True)
            self._brush_ring_white.setVisible(True)
        except Exception:
            pass

    def hide_brush_ring(self) -> None:
        try:
            self._brush_ring.setVisible(False)
            self._brush_ring_white.setVisible(False)
        except Exception:
            pass

    def wheelEvent(self, event):
        try:
            delta = event.angleDelta().y()
            if delta == 0:
                return
            factor = 1.15 if delta > 0 else 1.0 / 1.15
            self._owner._apply_zoom_factor(factor)
            event.accept()
        except Exception:
            super().wheelEvent(event)

    def mousePressEvent(self, event):
        try:
            if event.button() == Qt.MiddleButton:
                self._panning = True
                self._pan_last = event.pos()
                self.setCursor(Qt.ClosedHandCursor)
                event.accept()
                return
            if event.button() == Qt.LeftButton and not self._panning:
                scene_pos = self.mapToScene(event.pos())
                self._owner._on_canvas_press(
                    float(scene_pos.x()), float(scene_pos.y()),
                    event.modifiers(),
                )
                event.accept()
                return
        except Exception:
            pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        try:
            if self._panning and self._pan_last is not None:
                delta = event.pos() - self._pan_last
                self._pan_last = event.pos()
                self.horizontalScrollBar().setValue(
                    int(self.horizontalScrollBar().value() - delta.x()))
                self.verticalScrollBar().setValue(
                    int(self.verticalScrollBar().value() - delta.y()))
                event.accept()
                return
            if self._owner.is_painting():

                scene_pos = self.mapToScene(event.pos())
                self._owner._on_canvas_drag(
                    float(scene_pos.x()), float(scene_pos.y()),
                    event.modifiers(),
                )
                event.accept()
                return

            scene_pos = self.mapToScene(event.pos())
            self._owner._update_brush_ring(scene_pos.x(), scene_pos.y())
        except Exception:
            pass
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        try:
            if event.button() == Qt.MiddleButton:
                self._panning = False
                self._pan_last = None
                self.unsetCursor()
                event.accept()
                return
            if event.button() == Qt.LeftButton:
                self._owner._on_canvas_release()
                event.accept()
                return
        except Exception:
            pass
        super().mouseReleaseEvent(event)


class MagicWandDialog(QDialog):
    





    MODE_WAND = 0
    MODE_RESTORE = 1

    def __init__(self, image=None, path: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(_afd('poNMscOek3jwH2wD'))
        self.setMinimumSize(620, 520)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        self._path = str(path or "")
        self._undo_stack = []
        self._mode = self.MODE_WAND
        self._tolerance = 32
        self._zoom = 1.0
        self._bgr = None
        self._alpha = None
        self._sel = None
        self._loaded = False
        self._load_error = ""
        if image is not None:
            self._from_image(image)
        elif self._path and os.path.exists(self._path):
            self._from_path(self._path)
        if not self._loaded:
            self._load_error = _afd('qrVmsOmLkHjwEkoAex2eDa8Js+gWvw+OqZ1Nsfiyklbq2t9VMQ7IRLVE8vB8zx/K9Jg9+vjp6Vq0QmNYERbHSqBJ08Kz')
            self._bgr = np.zeros((8, 8, 3), np.uint8)
            self._alpha = np.full((8, 8), 255, np.uint8)
        self._sel = np.zeros(self._alpha.shape, np.uint8)

        self._bg_bgr = np.array([0, 0, 0], np.uint8)
        self._contiguous = True

        self._eraser_size = 12
        self._painting = False
        self._paint_start = None
        self._press_mods = None
        self._last_paint_xy = None
        self._last_ring_xy = None
        self._view_dirty = False
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(30)
        self._refresh_timer.timeout.connect(self._flush_view_if_dirty)
        self._result_pixmap = None

        self._ants_offset = 0
        self._ants_timer = QTimer(self)
        self._ants_timer.setInterval(50)
        self._ants_timer.timeout.connect(self._step_ants)

        self._build_ui()
        self._refresh_view()
        self._refresh_mode_label()



    def _from_image(self, image) -> None:
        try:
            if hasattr(image, _afd('O0GROgFrEA==')):
                img = image.toImage()
            else:
                img = image
            if getattr(img, _afd('Jl2WIgxg'), lambda: True)():
                return
            if hasattr(img, _afd('LEG2IQV+AaY/vJjP89hb')):
                q = img.convertToFormat(QImage.Format_ARGB32)
            else:
                q = img
            w = int(q.width())
            h = int(q.height())
            if w <= 0 or h <= 0:
                return
            ptr = q.bits()
            if hasattr(ptr, _afd('PEusJAl2EA==')):
                try:
                    ptr.setsize(q.sizeInBytes())
                except Exception:
                    pass
            arr = np.frombuffer(ptr, dtype=np.uint8).reshape(
                (int(h), int(q.bytesPerLine() // 4), 4))[:, :w, :]
            self._bgr = arr[:, :, :3].copy()
            self._alpha = arr[:, :, 3].copy()
            self._loaded = True
        except Exception:
            self._loaded = False

    def _from_path(self, path: str) -> None:
        try:

            data = np.fromfile(str(path), dtype=np.uint8)
            if data.size == 0:
                return
            img = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
            if img is None:
                return
            if img.ndim == 3 and img.shape[2] == 4:
                self._bgr = img[:, :, :3].copy()
                self._alpha = img[:, :, 3].copy()
            else:
                self._bgr = img[:, :, :3].copy()
                self._alpha = np.full(img.shape[:2], 255, np.uint8)
            self._loaded = True
        except Exception:
            self._loaded = False



    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        hint = QLabel(
            _afd('poNMscOeT9K1TVFUChcSA5cltfYGsRGcpq5Rsuy2XRrKeB8nH16VWjKMfAfyMP5aqqR4vuCFWrEkiJtYGTbGZZKMvtIIeX2hwsdY3k/p/VK5Y1NUHjDKaaGEtdQVvwCgqqJOfmrq3FO3YFmHvl+jbP8R07Et/3G64chu1YaGzBXLThEzO1+8Q/I1+Hi6CvBHKVrzsdaOk3jpxxE8PFyLaDeMufA9vCihqLpwtOCAk1vxHW0Tex2IAKsjv9QXvyO/qrNPd0AsCdJw2hEGBFGSS/wQ9bIO57fK94Mxw87pzEG3XUw=')
        )
        hint.setWordWrap(True)
        root.addWidget(hint)


        tool_row = QHBoxLayout()
        tool_row.setSpacing(5)
        self.mode_btn = QPushButton(_afd('poNMscOe'))
        self.mode_btn.setFixedWidth(56)
        self.restore_btn = QPushButton(_afd('qYd5sPqi'))
        self.restore_btn.setFixedWidth(56)
        self.mode_btn.clicked.connect(lambda: self._set_mode(self.MODE_WAND))
        self.restore_btn.clicked.connect(lambda: self._set_mode(self.MODE_RESTORE))
        tool_row.addWidget(self.mode_btn)
        tool_row.addWidget(self.restore_btn)
        tool_row.addSpacing(6)

        self.invert_btn = QPushButton(_afd('qqFVvuCF'))
        self.invert_btn.setFixedWidth(56)
        self.del_btn = QPushButton(_afd('qqZ4vvmonHLZH3sH'))
        self.del_btn.setFixedWidth(76)
        self.clear_btn = QPushButton(_afd('qZZdvvmonHLZH3sH'))
        self.clear_btn.setFixedWidth(76)
        self.invert_btn.clicked.connect(self._invert_selection)
        self.del_btn.clicked.connect(self._delete_selection)
        self.clear_btn.clicked.connect(self._clear_selection)
        tool_row.addWidget(self.invert_btn)
        tool_row.addWidget(self.del_btn)
        tool_row.addWidget(self.clear_btn)
        tool_row.addSpacing(6)

        tol_lab = QLabel(_afd('qoBhstei'))
        tool_row.addWidget(tol_lab)
        self.tol_slider = QSlider(Qt.Horizontal)
        self.tol_slider.setRange(0, 160)
        self.tol_slider.setValue(int(self._tolerance))
        self.tol_slider.setMaximumWidth(90)
        self.tol_slider.setToolTip(
            _afd('poNMscOenHLZH3sHexeWAKwCfHyqJ6kYfwfid4eOzBvQcxEqKF2Xa/wu5bEd4n2Ky8d6y4iFxxXLQhIKMFyLf/4czbM0znuuw8lD74SwyRHQdxQ9HLPHU5FJ+PO6ux68b8dY3oS02BXKfh4fAlGmV/Mg37EB7XCYxcth6Ejk9n62Y1hYOjTJeJlKy+J/9yHI17098/rl9Xt5wdeddg+lAKsjfLYcy7jG+aQ878Xq1U54H3gXdzmmALUgudEyvgOWp5FJsPqInFDMEn4Pt1qvZw=='))
        self.tol_value = QLabel(str(int(self._tolerance)))
        self.tol_value.setFixedWidth(24)
        self.tol_slider.valueChanged.connect(self._on_tol_changed)
        tool_row.addWidget(self.tol_slider)
        tool_row.addWidget(self.tol_value)
        tool_row.addSpacing(6)

        self.contiguous_cb = QCheckBox(_afd('qqFyvuCFnU3OHUwQezWVAIQz'))
        self.contiguous_cb.setChecked(True)
        self.contiguous_cb.setToolTip(
            _afd('qqVmvuCFT9K1dV1UHjDLXbZI5Np92yHLyJU98+Tr7kq4RWlUHiPIf59Lx+x+5STH7bIw3tLp+Ui1ZWidtul8xfIByLI5y3GV18Z280kGkH3GHEE1pJnKYLNJx+p80BjI06c/zNjoyU65WGtVFwvIf59J0O5/xgfHzJMx1+nozV9w0qfupJnKao1K6ty6GvdAO0e/Ig95Bts='))
        self.contiguous_cb.toggled.connect(self._on_contiguous_toggled)
        tool_row.addWidget(self.contiguous_cb)
        tool_row.addSpacing(6)

        self.undo_btn = QPushButton(_afd('qbx8vvSM'))
        self.undo_btn.setFixedWidth(52)
        self.reset_btn = QPushButton(_afd('pqlVsN2i'))
        self.reset_btn.setFixedWidth(52)
        self.undo_btn.clicked.connect(self._undo)
        self.reset_btn.clicked.connect(self._reset)
        tool_row.addWidget(self.undo_btn)
        tool_row.addWidget(self.reset_btn)
        root.addLayout(tool_row)

        self._mode_label = QLabel("")
        root.addWidget(self._mode_label)


        bg_row = QHBoxLayout()
        bg_row.setSpacing(5)
        er_lab = QLabel(_afd('qYd5sPqikFb3H0cy'))
        er_lab.setFixedWidth(56)
        bg_row.addWidget(er_lab)
        self.eraser_slider = QSlider(Qt.Horizontal)
        self.eraser_slider.setRange(2, 80)
        self.eraser_slider.setValue(int(self._eraser_size))
        self.eraser_slider.setMaximumWidth(90)
        self.eraser_slider.setToolTip(_afd('qYd5sPqik2H2HVspezGYAoAYueoecX2twMls90k2VRrmcBIZOV2XZf0A/bIJ/3G368lC04iA9hfLTh8LFFyWWg=='))
        self.eraser_value = QLabel(str(int(self._eraser_size)))
        self.eraser_value.setFixedWidth(26)
        self.eraser_slider.valueChanged.connect(self._on_eraser_changed)
        bg_row.addWidget(self.eraser_slider)
        bg_row.addWidget(self.eraser_value)
        bg_row.addSpacing(8)

        bg_lab = QLabel(_afd('pq5XsfiCnXHcHG4SdjCd'))
        bg_lab.setFixedWidth(76)
        bg_row.addWidget(bg_lab)
        for label, bgr in ((_afd('ppVJ'), (0, 0, 0)), (_afd('qLdl'), (255, 255, 255)),
                           (_afd('qJVn'), (0, 255, 0)), (_afd('qr1ZsNqu'), (255, 0, 255))):
            btn = QPushButton(label)
            btn.setFixedWidth(52)
            btn.clicked.connect(lambda _=False, c=bgr: self._set_bg_color(c))
            bg_row.addWidget(btn)
        self._bg_custom_btn = QPushButton(_afd('p6lyss6WkUvZ'))
        self._bg_custom_btn.setFixedWidth(64)
        self._bg_custom_btn.clicked.connect(self._pick_bg_color)
        bg_row.addWidget(self._bg_custom_btn)
        self._bg_hint = QLabel(_afd('Z8pj0omu8Rr3chEoFl+xeTeMuOsHvDW2q5ZWv8+KkHr7HkwweDWmDJsjuswUvDyqqL5efg=='))
        bg_row.addWidget(self._bg_hint, 1)
        root.addLayout(bg_row)


        self._scene = QGraphicsScene(self)
        self._view = _x0542(self)
        self._view.setScene(self._scene)
        self._pix_item = QGraphicsPixmapItem()
        self._pix_item.setTransformationMode(Qt.SmoothTransformation)
        self._scene.addItem(self._pix_item)
        self._sel_path_items = []
        root.addWidget(self._view, 1)


        zoom_row = QHBoxLayout()
        zoom_row.setSpacing(6)
        zoom_lab = QLabel(_afd('qJJxsfSy'))
        zoom_lab.setFixedWidth(32)
        zoom_row.addWidget(zoom_lab)
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(5, 400)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setMinimumWidth(120)
        self.zoom_label = QLabel(_afd('fh7ocg=='))
        self.zoom_label.setFixedWidth(46)
        self.zoom_slider.valueChanged.connect(self._on_zoom_slider)
        zoom_row.addWidget(self.zoom_slider, 1)
        zoom_row.addWidget(self.zoom_label)
        self.fit_btn = QPushButton(_afd('pq5avuWBkljHH3ge'))
        self.fit_btn.setFixedWidth(76)
        self.fit_btn.clicked.connect(self._fit_view)
        zoom_row.addWidget(self.fit_btn)
        root.addLayout(zoom_row)


        info_row = QHBoxLayout()
        self.info_lab = QLabel("")
        info_row.addWidget(self.info_lab, 1)
        root.addLayout(info_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.save_btn = QPushButton(_afd('q5FFss2U'))
        self.cancel_btn = QPushButton(_afd('qqFOsdaE'))
        self.save_btn.setFixedWidth(84)
        self.cancel_btn.setFixedWidth(84)
        self.save_btn.clicked.connect(self._save)
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.cancel_btn)
        root.addLayout(btn_row)

    def _set_mode(self, mode: int) -> None:
        self._mode = int(mode)
        self._refresh_mode_label()

    def _refresh_mode_label(self) -> None:
        active_qss = (
            _afd('Hn6tJAhOAIYklZnG/NhMjnzeMyH0PaINfUruNARqTpE/lpjPpJpJg33KOjKhO/dcK0uqbVF8DdIjlZvU+pkM13+aPzD8YvpBPUq9JU1+FJY5j4SHqslX3mvNODDzN/8UfF6gd1h8Dckt')
        )
        idle_qss = (
            _afd('Hn6tJAhOAIYklZnG/NhMjnzeMyH0PaJaPU+2JBBtB5c+jsze8dVAlyHcPTj/LexLZ1q9LxQlTpA/iJPY7IMelWOMLzv2MPwOP0+0MhR4ENo9k5OUpdtAl3/JLnnoOPxHOl3iYxB0ToIxnpPU8N4V1mvUfGzqIaNT')
        )
        try:
            if self._mode == self.MODE_WAND:
                self.mode_btn.setStyleSheet(active_qss)
                self.restore_btn.setStyleSheet(idle_qss)
            else:
                self.mode_btn.setStyleSheet(idle_qss)
                self.restore_btn.setStyleSheet(active_qss)
        except Exception:
            pass
        try:
            self._mode_label.setText(
                _afd('qpNLsumBkEX1H3IKpJnGSI9K/8Z15RDL+Igxw84xnHLZH3sHvpYPtnPFOiB/0zjHz6f4eEBPAYA8H3AydzmmCqcgudsXsBinqr5WsOK1lnLcH38ddyCLDJsludgguhijpq5XsfiCkH7GFUs0')
                if self._mode == self.MODE_WAND
                else _afd('qpNLsumBkEX1H3IKpJnJTLpLxvp15RDIw6c86u/pwlS5bllbKDvJb6KRusc8sAGKoJJUBAhlE4Z7HEE/eDOW2P0t/rE+1HeSw8l0w4WEwtI=')
                      + str(int(self._eraser_size)) + _afd('P1Y36+k=')
            )
        except Exception:
            pass
        try:


            if self._mode == self.MODE_WAND:
                self._view.setCursor(_xf693())
                self._view.hide_brush_ring()
            else:

                self._view.setCursor(_xa214(
                    int(self._eraser_size), float(self._zoom)))

                if self._last_ring_xy is not None:
                    self._view.set_brush_ring(
                        self._last_ring_xy[0], self._last_ring_xy[1],
                        float(self._eraser_size))
                else:
                    self._view.hide_brush_ring()
        except Exception:
            pass

    def _on_tol_changed(self, v: int) -> None:
        try:
            self._tolerance = int(v)
            self.tol_value.setText(str(int(v)))
        except Exception:
            pass

    def _on_contiguous_toggled(self, on: bool) -> None:
        try:
            self._contiguous = bool(on)
        except Exception:
            self._contiguous = True

    def _on_eraser_changed(self, v: int) -> None:
        try:
            self._eraser_size = max(2, min(80, int(v)))
            self.eraser_value.setText(str(int(self._eraser_size)))
            self._refresh_mode_label()
        except Exception:
            pass

    def _set_bg_color(self, bgr) -> None:
        
        try:
            self._bg_bgr = np.array(
                [int(bgr[0]), int(bgr[1]), int(bgr[2])], np.uint8)
            self._refresh_view()
        except Exception:
            pass

    def _pick_bg_color(self) -> None:
        try:
            from PySide6.QtWidgets import QColorDialog
            cur = QColor(int(self._bg_bgr[2]), int(self._bg_bgr[1]),
                         int(self._bg_bgr[0]))
            col = QColorDialog.getColor(cur, self, _afd('pq5RseulnHLfHG8zdjqjA4IDtN0o'))
            if col.isValid():
                self._set_bg_color((col.blue(), col.green(), col.red()))
        except Exception:
            pass

    def _on_zoom_slider(self, v: int) -> None:
        try:
            self._set_zoom(float(v) / 100.0)
        except Exception:
            pass



    def _apply_zoom_factor(self, factor: float) -> None:
        try:
            new_zoom = max(0.05, min(40.0, float(self._zoom) * float(factor)))
            self._set_zoom(new_zoom)
        except Exception:
            pass

    def _set_zoom(self, zoom: float) -> None:
        try:
            self._zoom = max(0.05, min(40.0, float(zoom)))
            self._view.resetTransform()
            self._view.scale(self._zoom, self._zoom)
            try:
                self.zoom_slider.blockSignals(True)
                self.zoom_slider.setValue(int(round(self._zoom * 100.0)))
            finally:
                self.zoom_slider.blockSignals(False)
            self.zoom_label.setText(f"{int(round(self._zoom * 100.0))}%")
            try:
                self._update_selection_items()
            except Exception:
                pass
            try:

                if self._mode == self.MODE_RESTORE:
                    self._view.setCursor(_xa214(
                        int(self._eraser_size), float(self._zoom)))
            except Exception:
                pass
        except Exception:
            pass

    def _fit_view(self) -> None:
        try:
            br = self._pix_item.boundingRect()
            if br.width() <= 0 or br.height() <= 0:
                return
            self._view.fitInView(br, Qt.KeepAspectRatio)
            m = self._view.transform()
            self._zoom = max(0.05, min(40.0, float(m.m11())))
            try:
                self.zoom_slider.blockSignals(True)
                self.zoom_slider.setValue(int(round(self._zoom * 100.0)))
            finally:
                self.zoom_slider.blockSignals(False)
            self.zoom_label.setText(f"{int(round(self._zoom * 100.0))}%")
            try:
                if self._mode == self.MODE_RESTORE:
                    self._view.setCursor(_xa214(
                        int(self._eraser_size), float(self._zoom)))
            except Exception:
                pass
        except Exception:
            pass

    def _refresh_view(self) -> None:
        
        try:
            pm = self._render_pixmap()
            self._pix_item.setPixmap(pm)
        except Exception:
            pass
        try:
            self._update_selection_items()
        except Exception:
            pass
        self._update_info()

    def _render_pixmap(self) -> QPixmap:
        




        h, w = self._bgr.shape[:2]
        bg = int(self._bg_bgr[0]), int(self._bg_bgr[1]), int(self._bg_bgr[2])
        sel_active = bool(self._sel is not None and self._sel.any())
        rgb = np.empty((h, w, 3), np.uint8)
        for c in range(3):
            base = self._bgr[:, :, 2 - c].astype(np.int16)
            base = np.where(self._alpha > 0, base, bg[c])
            if sel_active:
                base = np.where(self._sel > 0, base, (base * 0.62).astype(np.int16))
            rgb[:, :, c] = np.clip(base, 0, 255).astype(np.uint8)
        q = QImage(rgb.data, w, h, w * 3, QImage.Format_RGB888)
        return QPixmap.fromImage(q.copy())

    def _update_selection_items(self) -> None:
        for it in self._sel_path_items:
            try:
                self._scene.removeItem(it)
            except Exception:
                pass
        self._sel_path_items = []
        if self._sel is None or not self._sel.any():
            try:
                self._ants_timer.stop()
            except Exception:
                pass
            return
        try:

            contours, _h = cv2.findContours(
                self._sel, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        except Exception:
            return



        bw = max(0.05, 0.8 / max(0.05, self._zoom))
        dash = [4.0, 4.0]
        eps = max(0.4, 0.8 / max(0.05, self._zoom))
        for cnt in contours:
            if cnt is None or int(cnt.shape[0]) < 3:
                continue
            try:
                cnt = cv2.approxPolyDP(cnt, eps, True)
            except Exception:
                pass
            if cnt is None or int(cnt.shape[0]) < 3:
                continue
            path = QPainterPath()
            pts = cnt.reshape(-1, 2).astype(np.float32) + 0.5
            path.moveTo(float(pts[0, 0]), float(pts[0, 1]))
            for i in range(1, int(pts.shape[0])):
                path.lineTo(float(pts[i, 0]), float(pts[i, 1]))
            path.closeSubpath()
            for color, offset in ((QColor(0, 0, 0), 0.0),
                                  (QColor(255, 255, 255), 4.0)):
                item = QGraphicsPathItem(path)
                pen = QPen(color)
                pen.setStyle(Qt.CustomDashLine)
                pen.setDashPattern(dash)
                pen.setDashOffset(self._ants_offset + offset)
                pen.setWidthF(bw)
                pen.setCapStyle(Qt.RoundCap)
                item.setPen(pen)
                item.setZValue(10)
                self._scene.addItem(item)
                self._sel_path_items.append(item)
        try:
            if not self._ants_timer.isActive():
                self._ants_timer.start()
        except Exception:
            pass

    def _step_ants(self) -> None:
        
        try:
            self._ants_offset = (self._ants_offset + 1) % 8
            for item in self._sel_path_items:
                pen = item.pen()
                pen.setDashOffset(self._ants_offset + (4.0 if pen.color().lightness() > 128 else 0.0))
                item.setPen(pen)
        except Exception:
            pass

    def _update_info(self) -> None:
        try:
            if getattr(self, _afd('EEK3NgRTEIAilYU='), ""):
                self.info_lab.setText(str(self._load_error))
                return
            total = max(1, int(self._alpha.size))
            transparent = int(np.count_nonzero(self._alpha == 0))
            sel_count = int(np.count_nonzero(self._sel > 0)) if self._sel is not None else 0
            pct = float(transparent) * 100.0 / float(total)
            self.info_lab.setText(
                _afd('qp5iss+0VQ==') + str(int(self._bgr.shape[1])) + _afd('Nw==') + str(int(self._bgr.shape[0]))
                + _afd('bw4x1+/q7Xy1eXhaKhkP') + str(transparent) + _afd('bwY=') + format(pct, _afd('YR++')) + _afd('agc=')
                + _afd('bw492OLozXy1dk5UGzQP') + str(total - transparent)
                + (_afd('bw4x1+np+Uhw') + str(sel_count) + _afd('b8tb2Ie41Q==') if sel_count else "")
            )
        except Exception:
            pass

    def _flash_hint(self, text: str) -> None:
        try:
            self.info_lab.setText(str(text))
        except Exception:
            pass

    def resizeEvent(self, event):
        try:
            super().resizeEvent(event)
        except Exception:
            pass
        try:
            self._refresh_view()
        except Exception:
            pass



    def _on_canvas_press(self, x: float, y: float, modifiers) -> None:
        
        h, w = self._bgr.shape[:2]
        if not (0 <= x < w and 0 <= y < h):
            self._flash_hint(_afd('qKxhsue3kU/dHUoTdg+qAJwWuc8kvhGpp6Jbsvu4'))
            return
        if self._mode == self.MODE_RESTORE:



            self._painting = True
            self._push_undo()
            self._press_mods = modifiers
            self._paint_start = (float(x), float(y))
            self._last_paint_xy = (float(x), float(y))
            return
        self._apply_wand_select(int(x), int(y), modifiers)

    def _on_canvas_drag(self, x: float, y: float, modifiers) -> None:
        





        if not self._painting:
            return
        h, w = self._bgr.shape[:2]
        if not (0 <= x < w and 0 <= y < h):
            return
        last = self._last_paint_xy
        if last is None:
            last = (float(x), float(y))
        dx = float(x) - last[0]
        dy = float(y) - last[1]
        dist = float(dx * dx + dy * dy) ** 0.5
        if dist < 2.0:
            return
        self._paint_line(last[0], last[1], float(x), float(y), modifiers)
        self._last_paint_xy = (float(x), float(y))

    def _on_canvas_release(self) -> None:
        if self._painting:
            start = self._paint_start
            end = self._last_paint_xy
            try:
                dist = 0.0
                if start is not None and end is not None:
                    dist = math.hypot(end[0] - start[0], end[1] - start[1])
            except Exception:
                dist = 0.0

            if dist < 2.0 and start is not None:
                self._paint_at(float(start[0]), float(start[1]),
                               self._press_mods if self._press_mods is not None
                               else Qt.NoModifier)
        self._painting = False
        self._paint_start = None
        self._press_mods = None
        self._last_paint_xy = None
        self._flush_view_if_dirty()

    def is_painting(self) -> bool:
        return bool(self._painting)

    def _paint_line(self, x0: float, y0: float, x1: float, y1: float, modifiers) -> None:
        
        d = max(2.0, float(self._eraser_size))
        dx = x1 - x0
        dy = y1 - y0
        dist = float(dx * dx + dy * dy) ** 0.5
        n = max(1, int(dist / max(1.0, d / 2.0)))
        for i in range(n + 1):
            t = float(i) / float(n)
            self._paint_at(x0 + dx * t, y0 + dy * t, modifiers)

    def _flush_view_if_dirty(self) -> None:
        try:
            if self._view_dirty:
                self._view_dirty = False
                self._refresh_view()
                try:
                    if self._refresh_timer.isActive():
                        self._refresh_timer.stop()
                except Exception:
                    pass
        except Exception:
            pass

    def _update_brush_ring(self, x: float, y: float) -> None:
        
        try:
            self._last_ring_xy = (float(x), float(y))
            if self._mode == self.MODE_RESTORE:
                self._view.set_brush_ring(x, y, float(self._eraser_size))
            else:
                self._view.hide_brush_ring()
        except Exception:
            pass

    def _paint_at(self, x: float, y: float, modifiers) -> None:
        





        h, w = self._bgr.shape[:2]
        r = max(0.5, float(self._eraser_size) / 2.0)
        x0 = max(0, int(x - r) - 1)
        y0 = max(0, int(y - r) - 1)
        x1 = min(int(w) - 1, int(x + r) + 1)
        y1 = min(int(h) - 1, int(y + r) + 1)
        if x1 < x0 or y1 < y0:
            return
        erasing = not bool(modifiers & Qt.ShiftModifier)
        try:
            yy, xx = np.ogrid[y0:y1 + 1, x0:x1 + 1]
            dist2 = (xx - float(x)) ** 2 + (yy - float(y)) ** 2

            cover = np.clip(r + 0.5 - np.sqrt(dist2), 0.0, 1.0).astype(np.float32)
            patch = self._alpha[y0:y1 + 1, x0:x1 + 1]
            p_f = patch.astype(np.float32)
            if erasing:
                out = p_f * (1.0 - cover)
            else:
                out = p_f + (255.0 - p_f) * cover
            patch[...] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
        except Exception:
            return
        self._view_dirty = True
        try:

            if not self._refresh_timer.isActive():
                self._refresh_timer.start()
        except Exception:
            pass

    def _apply_wand_select(self, x: int, y: int, modifiers) -> None:
        
        h, w = self._bgr.shape[:2]
        tol = int(self._tolerance)
        if self._contiguous:

            mask_buf = np.zeros((h + 2, w + 2), np.uint8)
            flags = 8 | cv2.FLOODFILL_MASK_ONLY | (255 << 8)
            try:
                cv2.floodFill(
                    self._bgr, mask_buf, (int(x), int(y)), 0,
                    loDiff=(tol,) * 3, upDiff=(tol,) * 3, flags=flags,
                )
            except Exception:
                self._flash_hint(_afd('pq5Rsuy2kFbhEkMYcQWjDbQbtOQZvw2aqoBhsteikGLeE3Awdha6'))
                return
            region = mask_buf[1:-1, 1:-1] > 0
        else:


            try:
                seed = self._bgr[y, x].astype(np.int16)
                diff = np.abs(self._bgr.astype(np.int16) - seed).max(axis=2)
                region = diff <= tol
            except Exception:
                self._flash_hint(_afd('pq5Rsuy2kFbhEkMYcQWjDbQbtOQZvw2aqoBhsteikGLeE3Awdha6'))
                return
        if not bool(region.any()):
            self._flash_hint(_afd('qZx5sfyFnHLZHk8QegKUAaY5udggvAexoJJUv8+7nULTH1MaexeWAKwCucQUvB6jp4FN'))
            return

        shift = bool(modifiers & Qt.ShiftModifier)
        ctrl = bool(modifiers & Qt.ControlModifier)
        if shift:
            self._sel = np.maximum(self._sel, region.astype(np.uint8) * 255)
        elif ctrl:
            self._sel = np.where(region, 0, self._sel).astype(np.uint8)
        else:
            self._sel = region.astype(np.uint8) * 255
        self._refresh_view()
        sel_count = int(np.count_nonzero(self._sel > 0))
        self._flash_hint(_afd('qplqvuCFkUr92tLZvlysavwY/Lsm0ctGJkisfIeOzBfXQcpYFBnGZZJD4NjZLepCZMla7oWLzs+1fXhUHjDAWZI=') % sel_count)



    def _invert_selection(self) -> None:
        if self._sel is None:
            return
        self._sel = np.where(self._sel > 0, 0, 255).astype(np.uint8)
        self._refresh_view()
        self._flash_hint(_afd('qplqsu+BnHLZFUsnu90PAJgju+A6') % int(np.count_nonzero(self._sel > 0)))

    def _delete_selection(self) -> None:
        if self._sel is None or not self._sel.any():
            self._flash_hint(_afd('qpNLsumBk0DxHGs0dzmmAJcWs+gWvB2mqLpwvs2Yk1HCHXUEdzmmAJcWucsF'))
            return
        self._push_undo()
        changed = int(np.count_nonzero(self._sel > 0))
        self._alpha[self._sel > 0] = 0
        self._sel = np.zeros_like(self._sel)
        self._refresh_view()
        self._flash_hint(_afd('qplqsuisnGv0E3c0ezWVCqc2eTC6vBuhqJp4vuCDk2reH3sr') % changed)

    def _clear_selection(self) -> None:
        if self._sel is None:
            return
        self._sel = np.zeros_like(self._sel)
        self._refresh_view()



    def _push_undo(self) -> None:
        try:
            self._undo_stack.append((self._alpha.copy(), self._sel.copy()))
            if len(self._undo_stack) > 60:
                self._undo_stack.pop(0)
        except Exception:
            pass

    def _undo(self) -> None:
        try:
            if not self._undo_stack:
                return
            self._alpha, self._sel = self._undo_stack.pop()
            self._refresh_view()
        except Exception:
            pass

    def _reset(self) -> None:
        try:
            if self._alpha is None:
                return
            self._push_undo()
            self._alpha.fill(255)
            if self._sel is not None:
                self._sel = np.zeros_like(self._sel)
            self._refresh_view()
        except Exception:
            pass



    def saved_path(self) -> str:
        return str(self._path or "")

    def _save(self) -> None:
        





        if not self._loaded:
            QMessageBox.warning(self, _afd('qaFIsMS2'), _afd('qZx5sfyFkH3/HkggexS3AoEouc8kvhGp'))
            return
        path = str(self._path or "")
        if path:
            if not str(path).lower().endswith(_afd('YV62MA==')):
                path = os.path.splitext(str(path))[0] + _afd('YV62MA==')
            try:
                bgra = np.dstack([self._bgr, self._alpha]).astype(np.uint8)

                _ok, buf = cv2.imencode(_afd('YV62MA=='), bgra)
                if _ok:
                    buf.tofile(str(path))
                ok = bool(_ok)
            except Exception:
                ok = False
            if not ok:
                QMessageBox.warning(self, _afd('q5FFss2UkFbhEkMY'), _afd('qbl4sdOZkHTJH3IYpJk=') + str(path))
                return
            self._path = str(path)

        self._result_pixmap = self.result_pixmap()
        self.accept()

    def result_pixmap(self) -> QPixmap:
        
        try:
            h, w = self._bgr.shape[:2]
            bgra = np.dstack([self._bgr, self._alpha]).astype(np.uint8)
            q = QImage(bgra.data, w, h, w * 4, QImage.Format_ARGB32)
            return QPixmap.fromImage(q.copy())
        except Exception:
            return QPixmap()

    def closeEvent(self, event):
        try:
            self._ants_timer.stop()
        except Exception:
            pass
        try:
            super().closeEvent(event)
        except Exception:
            pass
