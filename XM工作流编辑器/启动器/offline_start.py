"""Open the existing local editor without starting the account session."""
from pathlib import Path
import importlib.util
import sys
import threading
import traceback

from PySide6.QtCore import QObject, QMetaObject, Qt, Slot, QTimer
from PySide6.QtWidgets import QApplication, QDialog


def report_status(text):
    target = Path(STATUS_PATH)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(target)


PRODUCT = "XM工作流编辑器"
VERSION = "1.0.0"


def configure_product(app, icon_path, lang_table):
    from PySide6.QtGui import QIcon
    app.setApplicationName(PRODUCT)
    app.setApplicationDisplayName(PRODUCT)
    app.setApplicationVersion(VERSION)
    app.setWindowIcon(QIcon(str(icon_path)))
    # Update display strings only. Keep .af file names and existing data paths.
    for table in getattr(lang_table, "_TEXTS", {}).values():
        for key in ("title", "ag_title", "pl_title", "ui_save_as_filter", "ui_export_filter"):
            value = table.get(key)
            if isinstance(value, str) and value.startswith("AF"):
                table[key] = "XM" + value[2:]
        if table is getattr(lang_table, "_ZH_CN", None):
            table["title"] = PRODUCT


def configure_window(window, icon):
    from PySide6.QtWidgets import QSystemTrayIcon
    title = f"{PRODUCT} v{VERSION}"
    window.setWindowIcon(icon)
    window.setWindowTitle(title)
    # The tray captures the constructor's title and icon before this window is shown.
    trays = window.findChildren(QSystemTrayIcon)
    tray = getattr(window, "_tray", None)
    if tray is not None and tray not in trays:
        trays.append(tray)
    for tray in trays:
        tray.setIcon(icon)
        tray.setToolTip(title)
        menu = tray.contextMenu()
        if menu is not None:
            for action in menu.actions():
                action.setText(action.text().replace("AF工作流编辑器", PRODUCT)
                               .replace("AF工作流", PRODUCT))


class OfflineStart(QObject):
    @Slot()
    def start(self):
        try:
            import diaoyong.huodong
            from diaoyong.auth_client import AuthClient

            def account_connection_disabled(self):
                raise RuntimeError("便携版不连接账号服务器")

            AuthClient._ensure_connected = account_connection_disabled
            diaoyong.huodong.check_huodong = lambda parent=None: None

            app = QApplication.instance()
            # Keep the original startup dialog's nested event loop alive, without modality.
            for window in app.topLevelWidgets():
                for timer in window.findChildren(QTimer):
                    timer.stop()
                window.hide()
                if isinstance(window, QDialog):
                    window.setModal(False)
                    window.setWindowModality(Qt.NonModal)

            from mainapp.zujian import app_settings

            original_load_settings = app_settings.load_settings
            portable_root = Path(sys.executable).resolve().parent / "yolo"

            def load_portable_settings():
                settings = original_load_settings()
                for key, folder, executable in (
                    ("编译环境路径", "compile_env", "python/python.exe"),
                    ("YOLO套件路径", "yolo_kit", "python.exe"),
                ):
                    candidate = portable_root / folder
                    if (candidate / executable).is_file():
                        settings[key] = str(candidate)
                return settings

            app_settings.load_settings = load_portable_settings

            from mainapp.zujian import lang_table
            configure_product(app, Path(sys.executable).resolve().parent / "icons" / "软件图标.ico", lang_table)
            from diaoyong import server_config
            server_config.软件版本号 = server_config.APP_VERSION = VERSION
            server_config.标题后缀 = ""
            if isinstance(getattr(server_config, "版本", None), dict):
                server_config.版本["version"] = VERSION
                if hasattr(server_config, "版本号转数值"):
                    server_config.版本["version_code"] = server_config.版本号转数值(VERSION)
            from mainapp.ui import MainWindow
            from mainapp.zujian import point_consume
            from mainapp.worker.shibiecesi.driver_init import initialize_all_drivers

            point_consume.consume = lambda parent, key, action_text="": (True, {})
            point_consume.show_result = lambda parent, key, data, ok=True: None

            capture_path = Path(sys.executable).resolve().parent / "启动器" / "hotkey_capture.py"
            capture_spec = importlib.util.spec_from_file_location("af_hotkey_capture", capture_path)
            capture_module = importlib.util.module_from_spec(capture_spec)
            sys.modules[capture_spec.name] = capture_module
            capture_spec.loader.exec_module(capture_module)
            capture_module.install_hotkey_capture()

            yolo_path = Path(sys.executable).resolve().parent / "启动器" / "yolo_parallel.py"
            yolo_spec = importlib.util.spec_from_file_location("af_yolo_parallel", yolo_path)
            yolo_module = importlib.util.module_from_spec(yolo_spec)
            sys.modules[yolo_spec.name] = yolo_module
            yolo_spec.loader.exec_module(yolo_module)
            yolo_module.install_yolo_parallel()

            time_path = Path(sys.executable).resolve().parent / "启动器" / "time_parameters.py"
            time_spec = importlib.util.spec_from_file_location("af_time_parameters", time_path)
            time_module = importlib.util.module_from_spec(time_spec)
            sys.modules[time_spec.name] = time_module
            time_spec.loader.exec_module(time_module)
            time_module.install_editor()

            number_path = Path(sys.executable).resolve().parent / "启动器" / "number_parameters.py"
            number_spec = importlib.util.spec_from_file_location("af_number_parameters", number_path)
            number_module = importlib.util.module_from_spec(number_spec)
            sys.modules[number_spec.name] = number_module
            number_spec.loader.exec_module(number_module)
            number_module.install_editor()

            turn_path = Path(sys.executable).resolve().parent / "启动器" / "pathfinding_turn.py"
            turn_spec = importlib.util.spec_from_file_location("af_pathfinding_turn", turn_path)
            turn_module = importlib.util.module_from_spec(turn_spec)
            sys.modules[turn_spec.name] = turn_module
            turn_spec.loader.exec_module(turn_module)
            turn_module.install_engine()

            clipboard_path = Path(sys.executable).resolve().parent / "启动器" / "workflow_clipboard.py"
            clipboard_spec = importlib.util.spec_from_file_location("af_workflow_clipboard", clipboard_path)
            clipboard_module = importlib.util.module_from_spec(clipboard_spec)
            sys.modules[clipboard_spec.name] = clipboard_module
            clipboard_spec.loader.exec_module(clipboard_module)
            clipboard_module.install_editor()

            connection_path = Path(sys.executable).resolve().parent / "启动器" / "connection_interaction.py"
            connection_spec = importlib.util.spec_from_file_location("af_connection_interaction", connection_path)
            connection_module = importlib.util.module_from_spec(connection_spec)
            sys.modules[connection_spec.name] = connection_module
            connection_spec.loader.exec_module(connection_module)
            connection_module.install_editor()

            undo_path = Path(sys.executable).resolve().parent / "启动器" / "canvas_undo.py"
            undo_spec = importlib.util.spec_from_file_location("af_canvas_undo", undo_path)
            undo_module = importlib.util.module_from_spec(undo_spec)
            sys.modules[undo_spec.name] = undo_module
            undo_spec.loader.exec_module(undo_module)
            undo_module.install_editor()

            visibility = sys.modules.get('af_startup_visibility')
            if visibility is not None:
                visibility.finish()
            app._af_offline_window = MainWindow()
            configure_window(app._af_offline_window, app.windowIcon())
            app._af_offline_window.show()
            try:
                debug_path = Path(sys.executable).resolve().parent / "启动器" / "runtime_debug.py"
                spec = importlib.util.spec_from_file_location("af_runtime_debug", debug_path)
                debug_module = importlib.util.module_from_spec(spec)
                sys.modules[spec.name] = debug_module
                spec.loader.exec_module(debug_module)
                debug_module.install_runtime_debug(app._af_offline_window)
                breakpoint_path = Path(sys.executable).resolve().parent / "启动器" / "breakpoint_debug.py"
                breakpoint_spec = importlib.util.spec_from_file_location("af_breakpoint_debug", breakpoint_path)
                breakpoint_module = importlib.util.module_from_spec(breakpoint_spec)
                sys.modules[breakpoint_spec.name] = breakpoint_module
                breakpoint_spec.loader.exec_module(breakpoint_module)
                breakpoint_module.install_editor(app._af_offline_window)
            except Exception as exc:
                from PySide6.QtWidgets import QMessageBox
                app._af_debug_startup_notice = QMessageBox(app._af_offline_window)
                app._af_debug_startup_notice.setWindowTitle("实时调试面板加载失败")
                app._af_debug_startup_notice.setIcon(QMessageBox.Warning)
                app._af_debug_startup_notice.setText(f"编辑器可以继续使用。\n{exc}")
                app._af_debug_startup_notice.setDetailedText(traceback.format_exc())
                app._af_debug_startup_notice.setModal(False)
                app._af_debug_startup_notice.show()
            threading.Thread(target=initialize_all_drivers, name="AFDriverInit", daemon=True).start()
            report_status("ready")
        except BaseException:
            report_status(traceback.format_exc())


app = QApplication.instance()
if app is None:
    raise RuntimeError("编辑器的 Qt 应用尚未初始化")
app._af_offline_start = OfflineStart()
app._af_offline_start.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_offline_start, "start", Qt.QueuedConnection)
