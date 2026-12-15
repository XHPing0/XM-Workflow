"""Lightweight transitions on UI state only. No engine or capture operation waits for a tween."""
from PySide6.QtCore import Qt, QAbstractAnimation, QEasingCurve, QVariantAnimation, QEvent
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget, QPushButton


def system_reduced():
    try:
        import ctypes
        enabled = ctypes.c_int(1)
        ok = ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)
        return bool(ok and not enabled.value)
    except (AttributeError, OSError):
        return False


class Tween(QVariantAnimation):
    """Start again at the displayed value, including on a reversal."""
    def __init__(self, owner, changed, initial=0., duration=180):
        super().__init__(owner)
        self.owner = owner
        self.ms = duration
        self.value = self.goal = float(initial)
        self.changed = changed
        self.setEasingCurve(QEasingCurve.OutCubic)
        self.valueChanged.connect(self._frame)

    def _frame(self, value):
        self.value = float(value)
        self.changed(self.value)

    def move(self, target, *, instant=False):
        target = float(target)
        if self.goal == target and self.state() == QAbstractAnimation.Running and not instant:
            return
        self.stop()
        self.goal = target
        if (instant or not self.owner.isVisible() or reduced(self.owner)
                or abs(target - self.value) < .001):
            self._frame(target)
            return
        start = self.value
        self.blockSignals(True)
        self.setDuration(self.ms)
        self.setStartValue(start)
        self.setEndValue(target)
        self.setCurrentTime(0)
        self.blockSignals(False)
        self.start()


def reduced(widget):
    return bool(widget.window().property("xmReduceMotion"))


class Reveal(QWidget):
    """A fading lightweight overlay. Never snapshot a game, duplicate a QQuick scene or block input."""
    def __init__(self, owner):
        super().__init__(owner)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setObjectName("xmReveal")
        self.amount = 0.
        self.tween = Tween(self, self.paint_at, duration=125)

    def play(self, amount, ms):
        self.tween.stop()
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.tween.ms = ms
        self.tween.value = self.amount = amount
        self.tween.move(0.)

    def paint_at(self, amount):
        self.amount = amount
        if amount < .005:
            self.hide()
        else:
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(245, 246, 250, round(self.amount * 255)))
        p.end()


def reveal(widget, ms=120, amount=.32):
    if not widget.isVisible() or reduced(widget):
        return
    if not hasattr(widget, "_xm_reveal"):
        widget._xm_reveal = Reveal(widget)
    widget._xm_reveal.play(amount, ms)


class Button(QPushButton):
    """Small hover tint and keyboard ring. Click actions are synchronous."""
    def __init__(self, *args):
        super().__init__(*args)
        self._wash = None

    def event(self, event):
        kind = event.type()
        if kind in (QEvent.Enter, QEvent.Leave, QEvent.MouseButtonPress, QEvent.MouseButtonRelease):
            if self.isEnabled() and self.isVisible():
                if self._wash is None:
                    self._wash = Tween(self, lambda _: self.update(), duration=95)
                self._wash.move(0 if kind == QEvent.Leave else 2 if kind == QEvent.MouseButtonPress else 1)
        elif kind == QEvent.Hide and getattr(self, "_wash", None):
            self._wash.move(0, instant=True)
        return super().event(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        level = self._wash.value if self._wash and self.isEnabled() else 0
        ring = self.hasFocus() and self.testAttribute(Qt.WA_KeyboardFocusChange)
        if not ring and level <= .01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#4b5edf"), 1.5) if ring else Qt.NoPen)
        p.setBrush(QColor(65, 88, 210, round(level * 13)))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 7, 7)
        p.end()
