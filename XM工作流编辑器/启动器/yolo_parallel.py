"""Keep one modeless YOLO workbench alive while the canvas remains editable."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
from shiboken6 import isValid


def configure_dialog(dialog):
    visible = dialog.isVisible()
    state = dialog.windowState()
    # Remove the visible dialog from Qt's modal stack before changing modality.
    if visible:
        dialog.hide()
    dialog.setModal(False)
    dialog.setWindowModality(Qt.NonModal)
    dialog.setWindowFlag(Qt.WindowMinimizeButtonHint, True)
    dialog.setAttribute(Qt.WA_DeleteOnClose, True)
    if visible:
        dialog.setWindowState(state)
        dialog.show()


def remember_dialog(main_window, dialog):
    main_window._af_yolo_workbench = dialog

    def release(*_):
        if getattr(main_window, '_af_yolo_workbench', None) is dialog:
            main_window._af_yolo_workbench = None
            main_window._refresh_run_buttons()

    dialog.finished.connect(release)
    dialog.destroyed.connect(release)


def open_workbench(self):
    from mainapp.zujian.yolo_workbench import YoloWorkbenchDialog
    try:
        dialog = getattr(self, '_af_yolo_workbench', None)
        if dialog is None or not isValid(dialog):
            dialog = YoloWorkbenchDialog(self)
            remember_dialog(self, dialog)
            self.register_follow_window(dialog)
            self._refresh_run_buttons()
        dialog.showNormal()
        dialog.raise_()
        dialog.activateWindow()
    except Exception:
        import traceback
        traceback.print_exc()
        QMessageBox.warning(self, '提示', '无法打开 YOLO 工作台，请查看错误日志。')


def quit_from_tray(self):
    self._tray_quit_requested = True
    if self.close():
        QApplication.instance().quit()
    else:
        self._tray_quit_requested = False


def install_yolo_parallel(main_window=None):
    from mainapp.ui import MainWindow
    from mainapp.zujian.yolo_workbench import YoloWorkbenchDialog

    if not getattr(MainWindow, '_af_yolo_parallel_installed', False):
        original_init = YoloWorkbenchDialog.__init__

        def init(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            configure_dialog(self)

        old_open = MainWindow.on_yolo_train
        old_quit = MainWindow._quit_from_tray
        old_refresh = MainWindow._refresh_run_buttons
        old_close = MainWindow.closeEvent

        def close_event(self, event):
            dialog = getattr(self, '_af_yolo_workbench', None)
            if dialog is None or not isValid(dialog) or not dialog._running_pages():
                return old_close(self, event)
            from mainapp.zujian import app_settings
            exiting = getattr(self, '_tray_quit_requested', False)
            try:
                ask = app_settings.load_settings().get('关闭窗口时提示', True)
            except Exception:
                ask = True
            if not exiting and ask:
                choice = self._ask_close_action()
                if choice == 'tray':
                    self._hide_to_tray()
                    event.ignore()
                    return
                if choice == 'cancel':
                    event.ignore()
                    return
            # Check training before shutdown_engine or the visible-window sweep.
            if not dialog._closing_guard():
                event.ignore()
                return
            dialog.done(QDialog.Rejected)
            self._tray_quit_requested = True
            try:
                old_close(self, event)
            finally:
                self._tray_quit_requested = exiting

        def refresh(self):
            old_refresh(self)
            dialog = getattr(self, '_af_yolo_workbench', None)
            if dialog is not None and isValid(dialog):
                for button in self.middle_controls.buttons.values():
                    if 'YOLO' in button.text().upper():
                        button.setEnabled(True)

        YoloWorkbenchDialog.__init__ = init
        MainWindow.on_yolo_train = open_workbench
        MainWindow._quit_from_tray = quit_from_tray
        MainWindow._refresh_run_buttons = refresh
        MainWindow.closeEvent = close_event
        MainWindow._af_yolo_parallel_installed = True

        # Existing Qt connections retain the old bound methods after class patching.
        for window in QApplication.instance().topLevelWidgets():
            if not isinstance(window, MainWindow):
                continue
            for button in window.middle_controls.buttons.values():
                if 'YOLO' in button.text().upper():
                    button.clicked.disconnect(old_open.__get__(window, MainWindow))
                    button.clicked.connect(window.on_yolo_train)
            tray = getattr(window, '_tray', None)
            if tray is not None and tray.contextMenu() is not None:
                for action in tray.contextMenu().actions():
                    if action.text() == '退出':
                        action.triggered.disconnect(old_quit.__get__(window, MainWindow))
                        action.triggered.connect(window._quit_from_tray)

    if main_window is not None:
        for dialog in QApplication.instance().topLevelWidgets():
            if isinstance(dialog, YoloWorkbenchDialog) and dialog.mw is main_window:
                configure_dialog(dialog)
                if getattr(main_window, '_af_yolo_workbench', None) is not dialog:
                    remember_dialog(main_window, dialog)
                    main_window.register_follow_window(dialog)
        main_window._refresh_run_buttons()
