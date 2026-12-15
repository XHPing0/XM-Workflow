"""Launch XM from the shipped Python modules in a single local Qt process."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback


HOME = Path(__file__).resolve().parent
CHECK = sys.argv[1:] == ["--self-test"]
LOG = HOME / ("XM自检日志.txt" if CHECK else "XM启动日志.txt")
PRODUCT = "XM工作流编辑器"


def record(message):
    LOG.write_text(time.strftime("%Y-%m-%d %H:%M:%S") + "  " + message + "\n", encoding="utf-8")


def single_instance():
    """Return a local activation channel or signal the existing window and exit."""
    from PySide6.QtCore import QLockFile
    from PySide6.QtNetwork import QLocalServer, QLocalSocket

    scope = os.path.normcase(str(HOME)) + "|" + tempfile.gettempdir()
    key = "XM-" + hashlib.sha256(scope.encode("utf-8")).hexdigest()[:28]
    guard = QLockFile(str(Path(tempfile.gettempdir()) / (key + ".lock")))
    guard.setStaleLockTime(0)
    for _ in range(50):
        if guard.tryLock(0):
            server = QLocalServer()
            server.setSocketOptions(QLocalServer.UserAccessOption)
            if not server.listen(key):
                raise RuntimeError(server.errorString())
            return guard, server
        client = QLocalSocket()
        client.connectToServer(key)
        if client.waitForConnected(150):
            client.disconnectFromServer()
            return None
        time.sleep(.1)
    raise RuntimeError("已有编辑器未就绪，请稍后再试。")


def main():
    if CHECK:
        os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QMainWindow

    app = QApplication([sys.argv[0]])
    app.setApplicationName(PRODUCT)
    from diaoyong.server_config import APP_VERSION
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(HOME / "icons/软件图标.ico")))
    if not CHECK:
        instance = single_instance()
        if instance is None:
            return 0

    from mainapp.ui import MainWindow
    from mainapp.script_engine import pathfinding_turn
    from hotkey_capture import install_hotkey_capture
    from yolo_parallel import install_yolo_parallel
    pathfinding_turn.install_engine()
    install_hotkey_capture()
    install_yolo_parallel()

    class XMWindow(MainWindow):
        def _on_engine_event(self, event):
            controls = getattr(self, "_xm_controls", None)
            if (controls is not None and event.kind == "error" and event.state == "FAILED"
                    and event.session_id in controls.runs):
                # A modal error would stall an unattended debug pass. Keep the
                # message visible and let the normal final state unlock the UI.
                self.status.showMessage(f"MCP 运行失败：{event.message}", 12000)
                return
            super()._on_engine_event(event)

        def dispose(self):
            # Unload QML while the linked Python scene and models are still valid.
            from PySide6.QtCore import QEvent, QUrl
            self.view._af_connections.detach()
            self.view.setSource(QUrl())
            self.deleteLater()
            app.sendPostedEvents(self, QEvent.DeferredDelete)
            app._af_main_window = None

        # The standalone editor does not need the account announcement dialog.
        def showEvent(self, event):
            QMainWindow.showEvent(self, event)
            if not CHECK and not hasattr(self, "_driver_indicator_timer"):
                self._driver_indicator_timer = QTimer(self)
                self._driver_indicator_timer.timeout.connect(self._refresh_driver_status_indicator)
                self._driver_indicator_timer.start(1000)

        def _cleanup_orphan_dirs_on_startup(self):
            # Unsaved or empty folders can belong to another editing session.
            pass

    if CHECK:
        from startup_test import verify
        record(verify(app, XMWindow))
        return 0

    window = XMWindow()
    if window.view.rootObject() is None or window.view.errors():
        raise RuntimeError(f"QML 画布加载失败 {window.view.errors()}")
    window.setWindowTitle(f"{PRODUCT} v{APP_VERSION}")
    if getattr(window, "_tray", None):
        window._tray.setToolTip(window.windowTitle())
    guard, server = instance

    def activate():
        while server.hasPendingConnections():
            server.nextPendingConnection().deleteLater()
        if window.isMinimized():
            window.showNormal()
        window._show_from_tray()

    server.newConnection.connect(activate)
    from mainapp.xm_control.editor import install
    controls = install(window)
    shell = None
    if controls is not None and os.getenv("XM_CLASSIC_UI") != "1":
        from mainapp.xm_control.fusion_shell import FusionShell
        shell = FusionShell(controls)
    window.show()
    if server.hasPendingConnections():
        activate()
    record(f"启动成功，主窗口和 QML 画布已加载，PID {os.getpid()}。")
    try:
        return app.exec()
    finally:
        if shell is not None:
            shell.shutdown()
        if controls is not None:
            controls.close()
        server.close()
        window.dispose()
        guard.unlock()


if __name__ == "__main__":
    # pythonw has no console streams. Native startup exceptions go to the log.
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = sys.stderr
    try:
        sys.exit(main())
    except Exception:
        record(traceback.format_exc())
        if not CHECK:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"启动失败，请查看 {LOG}", PRODUCT, 16)
        sys.exit(1)
