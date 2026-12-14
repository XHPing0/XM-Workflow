"""Exercise a real isolated XM main window in a second process (source or portable)."""
import os
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
if not (Path(sys.executable).parent / "xm_app.py").is_file():
    sys.path[:0] = [str(BASE / "XM源码"), str(BASE / "portable")]

from PySide6.QtCore import QEvent, QTimer, QUrl
from PySide6.QtWidgets import QApplication, QMainWindow

from mainapp.ui import MainWindow
from mainapp.xm_control.editor import Controls
from startup_test import isolated_window


class Window(MainWindow):
    showEvent = QMainWindow.showEvent

    def _apply_master_hotkeys(self):
        pass

    def dispose(self):
        app = QApplication.instance()
        self.view._af_connections.detach()
        self.view.setSource(QUrl())
        self.deleteLater()
        app.sendPostedEvents(self, QEvent.DeferredDelete)
        app._af_main_window = None


def main(folder):
    app = QApplication([])
    app.setApplicationName("XM 临时测试")
    with isolated_window(app, Window) as (window, root):
        bridge = Controls(window)
        assert bridge.root.is_relative_to(root)
        window._xm_controls = bridge
        def check():
            if (folder / "quit").exists():
                app.exit(0)
            for name, action in (("pause", lambda: bridge.enabled.setChecked(False)),
                                 ("resume", lambda: bridge.enabled.setChecked(True)),
                                 ("new", window.script_list.add_new_workflow)):
                signal = folder / name
                if signal.exists():
                    action()
                    signal.unlink()
        timer = QTimer()
        timer.timeout.connect(check)
        timer.start(20)
        QTimer.singleShot(120000, lambda: app.exit(2))
        temp = folder / "path.tmp"
        temp.write_text(str(bridge.root), encoding="utf-8")
        temp.replace(folder / "ready")
        try:
            return app.exec()
        finally:
            timer.stop()
            bridge.close()


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))
