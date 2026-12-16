"""Widget overlays, status hints, the empty state and transient messages."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QTextOption
from PySide6.QtWidgets import (
    QApplication, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPlainTextEdit,
    QSizePolicy, QVBoxLayout, QWidget,
)
from mainapp.zujian.lang_table import t as L, spec_title as lspec
from .quick_style import current_theme_name


class _EmptyOverlay(QWidget):
    def __init__(self, view):
        super().__init__(view)
        self._view = view
        try:
            self.setVisible(False)
        except Exception:
            pass
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)
        self._labels = []
        for text in ('请先选中一个工作流', '或者点击「新建」创建一个工作流'):
            try:
                lbl = QLabel(text, self)
                lbl.setAlignment(Qt.AlignCenter)
                f = QFont()
                f.setPointSize(36)
                f.setBold(True)
                lbl.setFont(f)
                layout.addWidget(lbl)
                self._labels.append(lbl)
            except Exception:
                pass

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
        except Exception:
            pass
        name = current_theme_name()
        if name == 'dark':
            bg = QColor(30, 30, 35, 90)
        else:
            bg = QColor(255, 255, 255, 40)
        try:
            painter.fillRect(self.rect(), bg)
        except Exception:
            pass
        if self._labels:
            try:
                union = self._labels[0].geometry()
                for lbl in self._labels[1:]:
                    union = union.united(lbl.geometry())
            except Exception:
                union = self.rect()
            margin = 18
            try:
                dash_rect = union.adjusted(-margin, -margin, margin, margin)
                pen = QPen(QColor(120, 120, 130, 180), 1.5, Qt.DashLine)
                pen.setDashPattern([6, 4])
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(dash_rect, 8, 8)
            except Exception:
                pass
        try:
            super().paintEvent(event)
        except Exception:
            pass

    def mousePressEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass

    def mouseMoveEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass

    def mouseReleaseEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass

    def wheelEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass


class _Toast(QWidget):
    def __init__(self, view, text):
        super().__init__(view)
        self._view = view
        self._duration = 2000
        self._text = str(text or "")
        try:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setVisible(False)
        except Exception:
            pass
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)
        try:
            self._label = QLabel(self._text)
            f = QFont()
            f.setPointSize(10)
            self._label.setFont(f)
            self._label.setStyleSheet(
                'QLabel {  background: rgba(255, 248, 220, 235);  color: #5D4037;  padding: 8px 14px;  border-radius: 8px;  border: 1px solid #E8D5A3;}'
            )
            layout.addWidget(self._label)
            self.adjustSize()
        except Exception:
            pass
        try:
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(16)
            shadow.setOffset(0, 2)
            shadow.setColor(QColor(0, 0, 0, 80))
            self.setGraphicsEffect(shadow)
        except Exception:
            pass

    def show_toast(self):
        try:
            parent = self.parent()
        except Exception:
            parent = None
        try:
            if parent is not None:
                x = (parent.width() - self.width()) // 2
                y = 20
                self.move(int(x), int(y))
        except Exception:
            pass
        try:
            self.setVisible(True)
            self.raise_()
        except Exception:
            pass
        try:
            QTimer.singleShot(int(self._duration), self.hide)
        except Exception:
            pass


class CanvasOverlays:
    def _setup_overlay(self):
        try:
            self.overlay = QWidget(self)
            self.overlay.setObjectName('BottomOverlay')
            self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            layout = QHBoxLayout()
            layout.setContentsMargins(10, 10, 10, 8)
            layout.setSpacing(9)
            self._ov_win = QLabel('窗口绑定：占位')
            self._ov_win.setObjectName('OverlayLabel')
            self._ov_log = QPlainTextEdit()
            self.ov_win = self._ov_win
            self.ov_log = self._ov_log
            self._ov_log.setObjectName('OverlayLog')
            self._ov_log.setReadOnly(True)
            self._ov_log.setMaximumBlockCount(200)
            self._ov_log.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self._ov_log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self._ov_log.setFrameShape(QFrame.NoFrame)
            try:
                self._ov_log.document().setDocumentMargin(2)
            except Exception:
                pass
            try:
                self._ov_log.setWordWrapMode(QTextOption.NoWrap)
            except Exception:
                pass
            try:
                self._ov_log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            except Exception:
                pass
            f = QFont()
            f.setPointSize(9)
            self._ov_win.setFont(f)
            self._ov_log.setFont(f)
            layout.addWidget(self._ov_win, 0, Qt.AlignLeft | Qt.AlignVCenter)
            layout.addStretch(1)
            layout.addWidget(self._ov_log, 1, Qt.AlignRight | Qt.AlignVCenter)
            self.overlay.setLayout(layout)
            try:
                self.overlay.hide()
            except Exception:
                pass
        except Exception:
            self.overlay = None

    def _setup_empty_overlay(self):
        try:
            from mainapp.ui import NoScriptOverlay as _NoScriptOverlay
            self._empty_overlay = _NoScriptOverlay(self)
            try:
                self._empty_overlay.setVisible(False)
            except Exception:
                pass
        except Exception:
            try:
                self._empty_overlay = _EmptyOverlay(self)
                try:
                    self._empty_overlay.setVisible(False)
                except Exception:
                    pass
            except Exception:
                self._empty_overlay = None

    def _setup_toast(self):
        try:
            from mainapp.ui import ToastNotification as _TN
            if self._toast is None:
                self._toast = _TN(self, "")
        except Exception:
            try:
                self._toast = _Toast(self, "")
            except Exception:
                self._toast = None

    def set_empty_overlay_visible(self, visible: bool):
        try:
            if self._empty_overlay is None:
                return
            if visible:
                try:
                    self.resetTransform()
                    self.centerOn(0.0, 0.0)
                except Exception:
                    pass
                try:
                    self._empty_overlay.setGeometry(self.rect())
                except Exception:
                    pass
            self._empty_overlay.setVisible(bool(visible))
            if visible:
                try:
                    self._empty_overlay.setGeometry(self.rect())
                except Exception:
                    pass
        except Exception:
            pass
        self._sync_comp_library_locked(bool(visible))

    def _sync_comp_library_locked(self, locked: bool):

        try:
            app = QApplication.instance()
            mw = getattr(app, '_af_main_window', None)
            comp_library = getattr(mw, 'comp_library', None) if mw is not None else None
            if comp_library is not None and hasattr(comp_library, 'set_locked'):
                comp_library.set_locked(locked)
        except Exception:
            pass

    def _drop_allowed(self):
        scene = self._scene
        if scene is None:
            return False
        try:
            return bool(getattr(scene, 'active_workflow_name', None))
        except Exception:
            return False

    def show_toast(self, text, duration: int = 2000):
        if self._toast is None:
            return
        try:
            if hasattr(self._toast, '_label'):
                self._toast._label.setText(str(text))
                try:
                    self._toast._duration = int(duration)
                except Exception:
                    pass
                try:
                    self._toast.adjustSize()
                except Exception:
                    pass
                try:
                    self._toast.show_toast()
                    return
                except Exception:
                    pass
            try:
                if hasattr(self._toast, 'show_toast'):
                    self._toast.show_toast()
            except Exception:
                pass
        except Exception:
            pass

    def append_mouse_log(self, msg):
        try:
            self._log_lines.append(str(msg))
        except Exception:
            return
        if len(self._log_lines) > self._log_max_lines:
            try:
                self._log_lines = self._log_lines[-self._log_max_lines:]
            except Exception:
                pass
        if not self._overlay_enabled:
            return
        try:
            if self._ov_log is not None:
                self._ov_log.setPlainText('\n'.join(self._log_lines[-self._log_visible_lines:]))
        except Exception:
            pass

    def suggest_center_position(self):
        try:
            base = self.mapToScene(QPointF(self.size().width() / 2.0, self.size().height() / 2.0))
        except Exception:
            base = QPointF(0.0, 0.0)
        try:
            center = base + QPointF(-72.0, -54.0)
        except Exception:
            center = QPointF(0.0, 0.0)
        scene = self._scene
        cand = [
            QPointF(0.0, 0.0),
            QPointF(-36.0, -24.0),
            QPointF(24.0, -24.0),
            QPointF(-36.0, 24.0),
            QPointF(24.0, 24.0),
            QPointF(-60.0, 0.0),
            QPointF(60.0, 0.0),
            QPointF(0.0, -60.0),
            QPointF(0.0, 60.0),
        ]

        def overlaps(p):
            try:
                for n in (getattr(scene, 'nodes', {}) or {}).values():
                    try:
                        nc = n.mapToScene(n.boundingRect().center())
                    except Exception:
                        continue
                    try:
                        dx = abs(float(p.x()) - float(nc.x()))
                        dy = abs(float(p.y()) - float(nc.y()))
                        if dx < 80 and dy < 50:
                            return True
                    except Exception:
                        continue
            except Exception:
                pass
            return False

        for off in cand:
            p = center + off
            if not overlaps(p):
                return p
        return center

    def update_mouse_status(self):
        try:
            sel = self._scene.selectedItems()
        except Exception:
            sel = []
        if not sel:
            self.append_mouse_log(L('cv_mouse_none'))
            return
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        if len(sel) == 1:
            it = sel[0]
            try:
                if _NI is not None and isinstance(it, _NI):
                    self.append_mouse_log(L('cv_selected_card').format(name=lspec(str(getattr(getattr(it, 'spec', None), 'name', '?')))))
                elif _EI is not None and isinstance(it, _EI):
                    a = '?'
                    b = '?'
                    try:
                        if it.start_port is not None:
                            a = getattr(getattr(it.start_port, 'node', None), 'spec', None)
                            a = lspec(str(getattr(a, 'name', '?')))
                    except Exception:
                        pass
                    try:
                        if it.end_port is not None:
                            b = getattr(getattr(it.end_port, 'node', None), 'spec', None)
                            b = lspec(str(getattr(b, 'name', '?')))
                    except Exception:
                        pass
                    self.append_mouse_log(L('cv_selected_edge').format(a=a, b=b))
                else:
                    self.append_mouse_log(L('cv_mouse_selected'))
            except Exception:
                self.append_mouse_log(L('cv_mouse_selected'))
        else:
            nodes = 0
            edges = 0
            try:
                if _NI is not None:
                    nodes = sum(1 for i in sel if isinstance(i, _NI))
                if _EI is not None:
                    edges = sum(1 for i in sel if isinstance(i, _EI))
            except Exception:
                pass
            self.append_mouse_log(L('cv_selected_counts').format(nodes=nodes, edges=edges))

    def update_overlay_geometry(self):
        if not self._overlay_enabled:
            return
        if self.overlay is None or self._ov_log is None:
            return
        try:
            r = self.rect()
        except Exception:
            return
        try:
            h = min(int(self._overlay_h), max(60, int(r.height() * 0.26)))
            self.overlay.setGeometry(0, r.height() - h, r.width(), h)
            lh = self._ov_log.fontMetrics().lineSpacing()
            avail = max(28, h - 14)
            visible_raw = max(3, int(avail / max(lh, 1)))
            self._log_visible_lines = min(self._log_preferred_lines, visible_raw)
            try:
                docm = int(self._ov_log.document().documentMargin())
            except Exception:
                docm = 2
            try:
                fw = int(self._ov_log.frameWidth())
            except Exception:
                fw = 0
            self._ov_log.setFixedHeight(self._log_visible_lines * lh + docm * 2 + fw * 2 + 2)
            self._ov_log.setPlainText('\n'.join(self._log_lines[-self._log_visible_lines:]))
        except Exception:
            pass
