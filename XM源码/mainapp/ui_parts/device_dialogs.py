"""设备相关对话框和后台任务。"""
from PySide6.QtCore import QPointF, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QSizePolicy,
    QVBoxLayout, QWidget,
)
from mainapp.zujian.lang_table import t as L
from .theme import _afd


class _xbf3b(QWidget):

    __module__ = "mainapp.ui"
    TICK_MS = 80
    CYCLE_TICKS = 32

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self.setMinimumHeight(16)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def start(self):
        self._timer.start(self.TICK_MS)
        self.update()

    def stop(self):
        self._timer.stop()

    def _on_tick(self):
        self._phase = (self._phase + 1) % self.CYCLE_TICKS
        self.update()

    def paintEvent(self, _):
        if not self._timer.isActive():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()
        cy = h / 2.0
        margin_x = 2.0
        track_left = margin_x
        track_right = w - margin_x
        line_thickness = 1.5

        p.setPen(QPen(QColor(0, 100, 140, 120), line_thickness))
        p.drawLine(QPointF(track_left, cy), QPointF(track_right, cy))

        cap_pen = QPen(QColor(0, 180, 220, 200), 1.0)
        p.setPen(cap_pen)
        cap_h = 6
        p.drawLine(QPointF(track_left, cy - cap_h / 2), QPointF(track_left, cy + cap_h / 2))
        p.drawLine(QPointF(track_right, cy - cap_h / 2), QPointF(track_right, cy + cap_h / 2))

        track_w = track_right - track_left
        beam_w = track_w * 0.30
        t = self._phase / float(self.CYCLE_TICKS)
        cx = track_left - beam_w + t * (track_w + beam_w * 2)
        beam_left = cx
        beam_right = cx + beam_w

        p.setPen(QPen(QColor(100, 220, 255, 50), line_thickness + 6))
        p.drawLine(QPointF(beam_left, cy), QPointF(beam_right, cy))

        grad = QLinearGradient(QPointF(beam_left, 0), QPointF(beam_right, 0))
        grad.setColorAt(0.0, QColor(0, 160, 220, 0))
        grad.setColorAt(0.5, QColor(150, 240, 255, 255))
        grad.setColorAt(1.0, QColor(0, 160, 220, 0))
        p.setPen(QPen(QBrush(grad), line_thickness))
        p.drawLine(QPointF(beam_left, cy), QPointF(beam_right, cy))

class _xb6e5(QDialog):

    __module__ = "mainapp.ui"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(L(_afd('RbrJF3ojk/ICc4nIRZ1D7Kc3mMkvfw==')))
        self.setModal(True)
        self.setWindowFlags(
            Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._build_ui()
        self._elapsed = 0
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.timeout.connect(self._tick_elapsed)

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addStretch(1)

        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addStretch(1)

        card = QFrame()
        card.setObjectName(_afd('Zb3/DGc+nO0aUYTWfg=='))
        card.setFixedSize(540, 220)
        card.setStyleSheet(
            _afd('YZXkA3kv3tQYe4vXbpRG5Lsig9ljYdcIUbD9BWYliO8SKMXVdpxE7Zkxls8ifp4PXqe+GiVwza1Wa9SeKtkK8Mp5wZFjY8VQAf+2EWAljbtGMsaUfscYu85v0c43dYdQAfO1UiJ7zrNEO96EeJpY7J0xy51yao9KQ7z6C3Bqj+YUc82UNtUYuchv0Y92L9tKAuOmSy9qn+4EdoDWN4dL7JE2godjK8caSOi2Hw==')
        )
        glow = QGraphicsDropShadowEffect(card)
        glow.setBlurRadius(28)
        glow.setColor(QColor(0, 200, 255, 180))
        glow.setOffset(0, 0)
        card.setGraphicsEffect(glow)

        cl = QVBoxLayout(card)
        cl.setContentsMargins(32, 26, 32, 24)
        cl.setSpacing(10)

        title = QLabel(L(_afd('RbrJF3ojk/ICc4nIc5tN15AqlQ==')))
        title.setAlignment(Qt.AlignCenter)
        title_font = QFont(_afd('c7z4EXsmnPI='))
        title_font.setStyleHint(QFont.Monospace)
        title_font.setPointSize(15)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(
            _afd('U7z6DWZw3aISJoOXfJMR6pkgmtoxdYIEVOm2FmYrk/IGc5fBdIER5J03hdgxN4QaUbD/DHNw3bIGat4=')
        )
        title_glow = QGraphicsDropShadowEffect(title)
        title_glow.setBlurRadius(10)
        title_glow.setColor(QColor(0, 220, 255, 200))
        title_glow.setOffset(0, 0)
        title.setGraphicsEffect(title_glow)
        cl.addWidget(title)

        subtitle = QLabel(L(_afd('RbrJF3ojk/ICc4nIRZ5P7Ygcgskqdps=')))
        subtitle.setAlignment(Qt.AlignCenter)
        warn_font = QFont()
        warn_font.setPointSize(11)
        warn_font.setBold(True)
        subtitle.setFont(warn_font)
        subtitle.setStyleSheet(
            _afd('U7z6DWZw3aIQdIecLJcR6pkgmtoxdYIEVOm2FmYrk/IGc5fBdIER5J03hdgxN4QaUbD/DHNw3bMGat4=')
        )
        cl.addWidget(subtitle)

        cl.addSpacing(8)

        self._bar = _xbf3b()
        self._bar.setFixedHeight(16)
        cl.addWidget(self._bar)

        self._status_label = QLabel(L(_afd('RbrJB3grjfITdrrCd4E=')).format(m=0, s=0))
        self._status_label.setAlignment(Qt.AlignCenter)
        status_font = QFont(_afd('c7z4EXsmnPI='))
        status_font.setStyleHint(QFont.Monospace)
        status_font.setPointSize(10)
        self._status_label.setFont(status_font)
        self._status_label.setStyleSheet(
            _afd('U7z6DWZw3fMRcISMK8capNhxwY1vOsVfBf+2UyN61LoUc4bPfYdF/ZYny503aJYEQ6P3EHEkibo=')
        )
        cl.addWidget(self._status_label)

        h.addWidget(card)
        h.addStretch(1)
        outer.addLayout(h)
        outer.addStretch(1)

    def start(self):
        self._bar.start()
        self._elapsed_timer.start(1000)
        self.show()
        QApplication.processEvents()

    def stop(self):
        self._stopped = True
        self._bar.stop()
        self._elapsed_timer.stop()

    def _tick_elapsed(self):
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self._status_label.setText(L(_afd('RbrJB3grjfITdrrCd4E=')).format(m=m, s=s))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            event.ignore()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        event.ignore()

    def paintEvent(self, _):
        if getattr(self, _afd('b6DiDWQ6mOU='), False):
            return
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 170))

    def showEvent(self, event):
        super().showEvent(event)
        parent = self.parent()
        if parent is not None:
            try:
                self.setGeometry(parent.geometry())
            except Exception:
                pass

class _xe5ed(QThread):
    __module__ = "mainapp.ui"
    finished_with_result = Signal(int, str)

    def __init__(self, script, elevate, main_window, parent=None):
        super().__init__(parent)
        self._script = script
        self._elevate = elevate
        self._main_window = main_window

    def run(self):
        try:
            mw = self._main_window
            if mw is not None and hasattr(mw, _afd('b6HjDEs6kvYTYJbMf5lG')):
                code, out = mw._run_powershell(self._script, elevate=self._elevate)
            else:
                code, out = 1, _afd('1kQ2hKffFTH19XEMOqVF/50xotUmdps=')
        except Exception as e:
            code, out = 1, str(e)
        try:
            self.finished_with_result.emit(int(code or 0), str(out or ""))
        except Exception:
            pass
