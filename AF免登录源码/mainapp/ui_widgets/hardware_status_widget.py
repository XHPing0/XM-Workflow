import base64 as _afb
_afk = b'\xd4\x94p~y\xd5\xae\x9e\xc9\xb0juz\xb2Ze\x19\xfb\xf49\x87[]\x01'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv













from PySide6.QtCore import Qt, QPoint, QTimer, Signal
from PySide6.QtGui import QCursor, QFontMetrics
from PySide6.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
    QWidget,
)


_xb3ed = 200


class _x1b46:
    

    def __init__(self, text: str, global_pos: QPoint):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._container.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._container.setAttribute(Qt.WA_NoMousePropagation, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)
        self._label.setWordWrap(False)
        self._label.setStyleSheet(
            _afd('hdgRHBy5juXpkAgUGdk9F3aOml29ey9mtvVYTEzggr77hFJZWoBoVTXbxgqycmYh9PcfEhanlL7qhS5BSoFtXjnbhFjjPzRvs65QRgmtjq/9wBJOWpI4CmufkUuqKTxlveEDRFnt3ubykEoXFcA+AGvB1Aj3I31yu/gZGln266aNhStGQZJ6A3aVgBT0Midk7rRBTgmhleM=')
        )
        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(Qt.GlobalColor.black if hasattr(Qt.GlobalColor, _afd('tvgRHRI=')) else Qt.black)
        try:
            from PySide6.QtGui import QColor
            shadow.setColor(QColor(0, 0, 0, 80))
        except Exception:
            pass
        self._container.setGraphicsEffect(shadow)

        try:
            fm = QFontMetrics(self._label.font())
            lines = str(text or "").split(_afd('3g=='))
            max_w = 0
            for line in lines:
                w = int(fm.boundingRect(line).width())
                if w > max_w:
                    max_w = w
            label_w = max_w + 28 + 2 + 6
            self._label.setFixedWidth(int(label_w))
        except Exception:
            pass

        self._container.adjustSize()
        self._container.move(QPoint(int(global_pos.x()) - 12, int(global_pos.y()) - 12))
        self._container.show()

    def move_to(self, global_pos: QPoint):
        try:
            self._container.move(QPoint(int(global_pos.x()) - 12, int(global_pos.y()) - 12))
        except Exception:
            pass

    def destroy(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass

    def set_text(self, text: str):
        try:
            self._label.setText(str(text or ""))
        except Exception:
            return
        try:
            fm = QFontMetrics(self._label.font())
            lines = str(text or "").split(_afd('3g=='))
            max_w = 0
            for line in lines:
                w = int(fm.boundingRect(line).width())
                if w > max_w:
                    max_w = w
            label_w = max_w + 28 + 2 + 6
            self._label.setFixedWidth(int(label_w))
            self._container.adjustSize()
        except Exception:
            pass


class HardwareStatusWidget(QWidget):
    









    redetect_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hovered = False
        self._popup = None
        self._last_text = ""
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._on_hide_timer_timeout)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_StyledBackground, False)

        self._label = QLabel("", self)
        try:
            f = self._label.font()
            f.setPointSize(9)
            self._label.setFont(f)
        except Exception:
            pass
        from PySide6.QtWidgets import QHBoxLayout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._label)
        self.setMouseTracking(True)
        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._last_text = ""

    def sizeHint(self):
        try:
            fm = QFontMetrics(self._label.font())
            w = int(fm.boundingRect(self._last_text or "").width()) + 8
            h = self._label.sizeHint().height()
            from PySide6.QtCore import QSize
            return QSize(max(w, 80), h)
        except Exception:
            return super().sizeHint()

    def set_info(self, info):
        
        if info is None:
            text = ""
        else:
            try:
                text = info.summary_text()
            except Exception:
                text = ""
        self._last_text = text
        try:
            self._label.setText(text)
        except Exception:
            pass
        try:
            self._label.adjustSize()
            self.adjustSize()
        except Exception:
            pass
        if self._popup is not None:
            try:
                tt = info.tooltip_text() if (info is not None and info.is_valid()) else _afd('MzXcmsJjSD1JVt/+ngr3SzfV')
                self._popup.set_text(tt)
            except Exception:
                pass

    def _show_popup(self):
        info = None
        try:
            from mainapp.zujian.hardware_detect import get_cached_hardware_info
            info = get_cached_hardware_info()
        except Exception:
            info = None
        text = info.tooltip_text() if (info is not None and info.is_valid()) else _afd('MzXcmsJjSD1JVt/+ngr3SzfV')
        gp = self.mapToGlobal(QPoint(self.width(), self.height() // 2))
        if self._popup is None:
            self._popup = _x1b46(text, gp)
        else:
            self._popup.move_to(gp)
            self._popup.set_text(text)

    def _destroy_popup(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            except Exception:
                pass
            self._popup = None

    def _on_hide_timer_timeout(self):
        if self._hovered:
            return
        try:
            local_pos = self.mapFromGlobal(QCursor.pos())
            if self.rect().contains(local_pos):
                return
        except Exception:
            pass
        self._destroy_popup()

    def enterEvent(self, event):
        self._hovered = True
        try:
            self._hide_timer.stop()
        except Exception:
            pass
        self._show_popup()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        try:
            self._hide_timer.start(_xb3ed)
        except Exception:
            self._destroy_popup()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        if not self._hovered:
            self._hovered = True
            try:
                self._hide_timer.stop()
            except Exception:
                pass
            self._show_popup()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            try:
                self._hide_timer.stop()
            except Exception:
                pass
            self._destroy_popup()
            self.set_info(None)
            try:
                self.redetect_requested.emit()
            except Exception:
                pass
        super().mousePressEvent(event)
