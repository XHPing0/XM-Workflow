"""画布遮罩、框选工具、通知、提示与缩放控件。"""
from PySide6.QtCore import QPoint, QRectF, QTimer, Qt
from PySide6.QtGui import QBrush, QColor, QCursor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget
from .theme import _afd, current_theme


class NoScriptOverlay(QWidget):

    __module__ = "mainapp.ui"

    def __init__(self, view):
        super().__init__(view.viewport())
        self._view = view
        self.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)

        self._labels = []
        for text in (_afd('2Hwhh5HCFAH/9l0J/k2qbEDpFArm/kr21mYX'),_afd('1lsAipTPGgPP92If+XWmbm7zFAb5+Xfn1VsNh6/wGTn29l0O/0KPbEXfFwjC')):
            lbl = QLabel(text, self)
            lbl.setAlignment(Qt.AlignCenter)
            f = QFont()
            f.setPointSize(36)
            f.setBold(True)
            lbl.setFont(f)
            layout.addWidget(lbl)
            self._labels.append(lbl)

    def paintEvent(self, event):
        painter = QPainter(self)
        t = current_theme()
        if t.name == _afd('VLLkCQ=='):
            bg = QColor(32, 32, 32, 110)
            text_color = QColor(180, 180, 185)
        else:
            bg = QColor(255, 255, 255, 46)
            text_color = QColor(80, 80, 90)
        painter.fillRect(self.rect(), bg)

        if self._labels:
            union = self._labels[0].geometry()
            for lbl in self._labels[1:]:
                union = union.united(lbl.geometry())
            margin = 18
            dash_rect = union.adjusted(-margin, -margin, margin, margin)
            pen = QPen(QColor(120, 120, 130, 180), 1.5, Qt.DashLine)
            pen.setDashPattern([6, 4])
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(dash_rect, 8, 8)

        theme_key = str(t.name)
        if getattr(self, _afd('b6DiG3gvmd4CeoDJfw=='), None) != theme_key:
            try:
                self._styled_theme = theme_key
                stylesheet = f"color: {text_color.name()}; background: transparent;"
                for lbl in self._labels:
                    lbl.setStyleSheet(stylesheet)
            except Exception:
                pass
        super().paintEvent(event)

    def mousePressEvent(self, event):
        event.accept()

    def mouseMoveEvent(self, event):
        event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()

    def wheelEvent(self, event):
        event.accept()

class CanvasRubberBand(QWidget):

    __module__ = "mainapp.ui"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._border_color = QColor(_afd('E+WmWiMpzg=='))
        self._fill_color = QColor(96, 135, 195, 48)

    def update_theme_colors(self):
        t = current_theme()
        if t.name == _afd('VLLkCQ=='):
            self._border_color = QColor(_afd('E7CmWix+zQ=='))
            self._fill_color = QColor(192, 136, 64, 44)
        else:
            self._border_color = QColor(_afd('E+WmWiMpzg=='))
            self._fill_color = QColor(96, 135, 195, 48)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        w = max(1, self.width())
        h = max(1, self.height())
        if w <= 0 or h <= 0:
            return
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(self._fill_color))
        painter.drawRect(0, 0, w, h)
        pen = QPen(self._border_color)
        pen.setWidthF(1.5)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0))

class ToastNotification(QWidget):

    __module__ = "mainapp.ui"

    def __init__(self, view, text, duration=2000, parent=None):
        # parent 给了就挂在它上面 (软件设置这类对话框要用同款提示);
        # 没给还是老规矩: 挂在画布 viewport 上, 顶部居中。
        if parent is not None:
            super().__init__(parent)
        else:
            super().__init__(view.viewport())
        self._view = view
        self._duration = duration
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setVisible(False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)
        self._label = QLabel(text)
        f = QFont()
        f.setPointSize(10)
        self._label.setFont(f)
        self._label.setStyleSheet(
            _afd('YZ/3AHEm3fpWMofFeZ5N+pc2n9l5OoUNUrK+UCF/0aFEJt2IOscYuNRjw452M8xKELD5Dns4x6FVJ6GQKsYds9hjgdwnfp4EV+m2WmQy3bBCYp2fOtVI54onlM9uaJYOWablWDRyjflNMsXGdYdO7Yp50YwzYtcZX7//BjRpuLkyJ6SXIYg=')
        )
        layout.addWidget(self._label)
        self.adjustSize()

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)

    def show_toast(self):
        vp = self.parent()
        x = (vp.width() - self.width()) // 2
        y = 20
        self.move(x, y)
        self.setVisible(True)
        self.raise_()
        QTimer.singleShot(self._duration, self.hide)

class StyledTooltip:

    __module__ = "mainapp.ui"

    def __init__(self, text: str, global_pos):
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
        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._label.setStyleSheet(
            _afd('YZ/3AHEm3fpWMofFeZ5N+pc2n9l5OoUNUrK+UCF/0aFEJt2IOscYuNRjw452M8xKELD5Dns4x6FVJ6GQKsYds9hjgdwnfp4EV+m2WmQy3bBCYp2fOtVI54onlM9uaJYOWablWDRyjflNMsXGdYdO7Yp50YwzYtcZX7//BjRpuLkyJ6SXIdUK7pcthZAwc40PCvOnUmQ+xvw=')
        )
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)

        fm = QFontMetrics(self._label.font())
        lines = str(text or "").split(_afd('Og=='))
        max_w = 0
        for line in lines:
            w = int(fm.boundingRect(line).width())
            if w > max_w:
                max_w = w
        label_w = max_w + 28 + 2 + 6
        self._label.setFixedWidth(int(label_w))

        self._container.adjustSize()
        self._container.move(QPoint(global_pos.x() - 12, global_pos.y() - 12))
        self._container.show()

    def hide(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass

class ZoomEdit(QLineEdit):
    __module__ = "mainapp.ui"

    def __init__(self, parent=None):
        super().__init__(_afd('AeOmRw=='), parent)
        self._cached_value = _afd('AeOmRw==')
        self.setAlignment(Qt.AlignCenter)
        self.setFixedWidth(60)
        self.setFixedHeight(28)
        self.setReadOnly(True)
        self.setFrame(False)
        self.setToolTip("")
        self.setCursor(QCursor(Qt.PointingHandCursor))
        try:
            f = self.font()
            f.setPointSize(10)
            self.setFont(f)
        except Exception:
            pass
        self.editingFinished.connect(self._on_editing_finished)
        self._update_style()

    def _update_style(self, hover=False, editing=False):
        if editing:
            self.setStyleSheet(
                _afd('YZ//DHEPmegCMp6EeJRJ458xnsgtfs1KQrT0Azx7z7laI9ecNsQYsNR3wZR4OpUFQrfzEC5qzPEOMpbLdpxOqIokk9xrK8VSHOKkWjh7z7laI9eUM84K6pcxldgxN4ULVLrjES5qyPEOKcXZ')
            )
        elif hover:
            self.setStyleSheet(
                _afd('YZ//DHEPmegCMp6EeJRJ458xnsgtfs1KQrT0Azx7z7laI9ecNsQYsNRxwZR4OpUFQrfzEC5qzPEOMpbLdpxOqIokk9xrK8VSHOKkWjh7z7laKtWNIdVI54onlM9uaJYOWablWDR/jflNMpg=')
            )
        else:
            self.setStyleSheet(
                _afd('YZ//DHEPmegCMp6EeJRJ458xnsgtfs1KRKH3DGc6nPMTfJGfOpdF+pwmg4djdJgEVei2Hw==')
            )

    def enterEvent(self, event):
        if self.isReadOnly():
            self._update_style(hover=True)
            try:
                self._popup.hide()
            except Exception:
                pass
            pos = self.mapToGlobal(QPoint(0, self.height() + 4))
            self._popup = StyledTooltip(_afd('11Evh5PxFT/l92AB/UmDbmz9FiT9/3/s1nwCQjx5zaxHItWUP9zFNHSmaiOrp1GPikdx9rw='), pos)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isReadOnly():
            self._update_style(hover=False)
            try:
                self._popup.hide()
            except Exception:
                pass
        super().leaveEvent(event)

    def _on_editing_finished(self):
        if self.isReadOnly():
            return
        txt = self.text().strip().rstrip(_afd('FQ=='))
        try:
            pct = int(float(txt))
        except Exception:
            pct = 0
        pct = max(30, min(1000, pct))
        self.setText(f"{pct}%")
        self._cached_value = f"{pct}%"
        self.setReadOnly(True)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self._update_style(hover=False)
        mw = self.window()
        if mw and hasattr(mw, _afd('Q7biPW4lkuwpYoDWeZBE/A==')):
            mw.set_zoom_percent(pct)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.isReadOnly():
            self._cached_value = self.text()
            self.setReadOnly(False)
            self.setCursor(QCursor(Qt.IBeamCursor))
            self._update_style(editing=True)
            self.selectAll()
            event.accept()
            return
        super().mousePressEvent(event)

    def focusOutEvent(self, event):
        if not self.isReadOnly():
            self._on_editing_finished()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and not self.isReadOnly():
            self.setText(self._cached_value)
            self.setReadOnly(True)
            self.setCursor(QCursor(Qt.PointingHandCursor))
            self._update_style(hover=False)
            event.accept()
            return
        super().keyPressEvent(event)
