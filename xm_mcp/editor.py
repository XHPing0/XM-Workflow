"""Optional editing-only entry point using XM's own MainWindow and QML canvas."""
import argparse
from pathlib import Path
import sys

from PySide6.QtGui import QIcon
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "XM源码"))
from mainapp.ui import MainWindow
from mainapp.script_engine.hotkeys import GlobalInputMonitor


class Editor(MainWindow):
    """Only author workflows. Keep the portable app's preferences and temp files intact."""

    # Skip the startup announcements and polling of external device drivers.
    showEvent = QMainWindow.showEvent

    def _setup_tray(self):
        self._tray = None

    def _apply_master_hotkeys(self):
        pass

    def _cleanup_orphan_dirs_on_startup(self):
        pass

    def _cleanup_temp_and_exit(self, event):
        event.accept()

    def _ask_close_action(self):
        return "exit"

    def _write_settings_ini(self):
        pass

    def _run_manager_ensure(self):
        return None

    def _refresh_run_buttons(self):
        super()._refresh_run_buttons()
        for key in ("运行", "停止", "打包为EXE", "YOLO训练"):
            button = self.middle_controls.buttons.get(key)
            if button is not None:
                button.setEnabled(False)
                button.setToolTip("源码编辑窗口仅用于编排和保存工作流")

    def on_run_script(self, *args):
        self.status.showMessage("源码编辑窗口不执行工作流。", 4000)

    def _engine_pre_start_check(self, *args):
        return False

    def select_document(self, name):
        self._sync_scripts_from_disk()
        if name not in self._disk_script_names():
            self.status.showMessage(f"未找到工作流「{name}」，请从左侧列表选择。", 8000)
            return
        self.edit_script(name)
        tree = self.script_list.tree
        for i in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(i)
            if item.text(0) == name:
                tree.setCurrentItem(item)
                break


def main():
    parser = argparse.ArgumentParser(description="使用 XM 仓库的画布查看和编辑工作流")
    parser.add_argument("--open", default="")
    args = parser.parse_args()
    app = QApplication([sys.argv[0]])
    app.setApplicationName("XM 工作流编辑器")
    from diaoyong.server_config import APP_VERSION
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(QIcon(str(ROOT / "XM工作流编辑器/icons/软件图标.ico")))
    # EngineManager normally registers a global input listener at construction.
    GlobalInputMonitor.start = lambda self: None
    window = Editor()
    if window.view.rootObject() is None:
        QMessageBox.critical(None, "XM", "无法加载 XM 的 QML 画布，请检查 PySide6 和源码目录。")
        return 1
    window.setWindowTitle(f"XM 工作流编辑器 v{APP_VERSION} · 源码编辑模式")
    from mainapp.xm_control.editor import install
    controls = install(window, execution=False)
    window.show()
    if args.open:
        QTimer.singleShot(150, lambda: window.select_document(args.open))
    try:
        return app.exec()
    finally:
        if controls is not None:
            controls.close()


if __name__ == "__main__":
    sys.exit(main())
