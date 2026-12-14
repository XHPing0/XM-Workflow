"""A dedicated, non-activating Windows surface outside the visible desktop for capture tests."""
from pathlib import Path
import ctypes as ct
from ctypes import wintypes as wt
import os
import struct
import sys

os.environ["QT_QPA_PLATFORM"] = "windows"
os.environ["QT_SCALE_FACTOR_ROUNDING_POLICY"] = "PassThrough"

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QFont, QImage
from PySide6.QtWidgets import QApplication, QWidget


class Sample(QWidget):
    def __init__(self, folder, title):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle(title)
        self.folder = folder
        self.state = "READY"
        self.resize(430, 240)
        self.move(min(s.geometry().left() for s in QApplication.screens()) - 1600, 0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(20)

    def check(self):
        if (self.folder / "quit_target").exists():
            QApplication.quit()
        for state in ("READY", "WAIT", "TINT", "RESIZE"):
            path = self.folder / state
            if path.exists():
                self.state = state
                if state == "RESIZE":
                    self.resize(480, 240)
                self.repaint()
                path.unlink()

    def surface(self):
        image = QImage(self.size() * self.devicePixelRatioF(), QImage.Format_RGB32)
        with QPainter(image) as p:
            p.fillRect(0, 0, 1000, 1000, QColor("#f4f5f6"))
            color = {"READY": "#2345BE", "WAIT": "#D34C37", "TINT": "#2848BE"}
            p.fillRect(110, 70, 140, 60, QColor(color.get(self.state, "#2345BE")))
            p.setPen(QColor("white"))
            font = QFont("Arial")
            font.setPixelSize(28)
            p.setFont(font)
            p.drawText(124, 111, "WAIT" if self.state == "WAIT" else "READY")
        return image

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.scale(1 / self.devicePixelRatioF(), 1 / self.devicePixelRatioF())
            p.drawImage(0, 0, self.surface())

    def nativeEvent(self, event_type, message):
        # Off-desktop windows can be culled by DWM. Also implement WM_PRINTCLIENT.
        msg = wt.MSG.from_address(int(message))
        if msg.message in (0x317, 0x318) and msg.wParam:
            image = self.surface()
            w, h = image.width(), image.height()
            info = struct.pack("<IiiHH6I", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
            ct.windll.gdi32.SetDIBitsToDevice(wt.HDC(msg.wParam), 0, 0, w, h, 0, 0, 0, h,
                                             bytes(image.constBits()), info, 0)
            return True, 0
        return super().nativeEvent(event_type, message)


if __name__ == "__main__":
    app = QApplication([])
    folder = Path(sys.argv[1])
    sample = Sample(folder, sys.argv[2])
    sample.show()
    QTimer.singleShot(200, lambda: (folder / "target_ready").touch())
    QTimer.singleShot(120000, app.quit)
    sys.exit(app.exec())
