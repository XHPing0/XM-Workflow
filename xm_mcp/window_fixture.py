"""Exercise a real isolated XM main window in a second process (source or portable)."""
import os
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
if os.environ.get("XM_TEST_SOURCE") == "1" or not (Path(sys.executable).parent / "xm_app.py").is_file():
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
    storage = folder / "isolated"
    storage.mkdir()
    with isolated_window(app, Window, storage=storage) as (window, root):
        bridge = Controls(window)
        assert bridge.root.is_relative_to(root)
        window._xm_controls = bridge
        def mark_on_run():
            (folder / "watch_run").touch()

        def demo_input():
            # Only simulated button edges on the temporary dialog. No system input.
            from mainapp.xm_control import demonstration
            demonstration._sample = lambda hwnd: (None, [])
            dialog = bridge.vision.demo
            dialog.start.click()
            dialog.insert.click()
            gesture = dialog.gesture
            for ms, buttons in ((100, []), (140, ["左键"]), (210, [])):
                step = gesture.tick(ms, [120, 80], buttons)
                if step:
                    dialog.append(step)

        def check():
            if (folder / "quit").exists():
                app.exit(0)
            if (folder / "watch_run").exists() and bridge.manager.is_active("临时变化"):
                (folder / "watch_run").unlink()
                (folder / "WAIT").touch()
            for name, action in (("pause", lambda: bridge.enabled.setChecked(False)),
                                 ("resume", lambda: bridge.enabled.setChecked(True)),
                                 ("observe", lambda: bridge.visual.setChecked(True)),
                                 ("allow_record", lambda: bridge.recordings.grant.setChecked(True)),
                                 ("deny_record", lambda: bridge.recordings.grant.setChecked(False)),
                                 ("record_panel", lambda: bridge.recordings.show()),
                                 ("revoke", lambda: bridge.visual.setChecked(False)),
                                 ("demo_input", demo_input),
                                 ("change_during_run", mark_on_run),
                                 ("enable_recognition", lambda: bridge.external.setChecked(True)),
                                 ("disable_recognition", lambda: bridge.external.setChecked(False)),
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
