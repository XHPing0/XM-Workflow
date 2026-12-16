"""主窗口装配、事件入口、窗口生命周期和退出。"""
import os
import shutil
import weakref
from PySide6.QtCore import QEvent, QFileSystemWatcher, QPoint, QPointF, QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QLabel, QMainWindow, QMessageBox, QSplitter, QVBoxLayout,
)
from mainapp.zujian.lang_table import t as L
from .catalog import ComponentLibraryWidget
from .connections import EdgeItem
from .devices import WindowDevices
from .engine_events import EngineEvents
from .execution import Execution
from .graph_scene import GraphScene
from .library import MiddleControlsWidget, WorkflowLibraryWidget
from .run_manager import RunManager
from .run_visuals import RunVisuals
from .selection import WindowSelection
from .theme import _afd
from .toolbar import WindowToolbar
from .window_settings import WindowSettings
from .workflow_manager import WorkflowManager
from .workflow_storage import WorkflowStorage


class MainWindow(
    WindowSettings,
    WorkflowStorage,
    WorkflowManager,
    RunManager,
    RunVisuals,
    EngineEvents,
    Execution,
    WindowToolbar,
    WindowSelection,
    WindowDevices,
    QMainWindow,
):
    __module__ = "mainapp.ui"

    def __init__(self):
        super().__init__()
        app = QApplication.instance()
        ver = app.applicationVersion() if app else ""

        self.setWindowTitle(L(_afd('RLriDnE=')) + (f" v{ver}" if ver else ""))
        self.resize(1600, 900)
        self.scene = GraphScene()
        self.scene._dirty_callback = self._mark_dirty
        from mainapp.qml_canvas.quick_view import QuickGraphView
        self.view = QuickGraphView(self.scene)
        self.comp_library = ComponentLibraryWidget(self.scene)
        self.script_list = WorkflowLibraryWidget(self.scene, self)
        left_splitter = QSplitter(Qt.Vertical)
        left_top = QFrame()
        left_top.setObjectName(_afd('Y7b1Fn0lk9EXfIDI'))
        lt_layout = QVBoxLayout()
        lt_layout.setContentsMargins(6, 6, 6, 6)
        lt_layout.addWidget(self.comp_library)
        left_top.setLayout(lt_layout)
        left_mid = QFrame()
        left_mid.setObjectName(_afd('Y7b1Fn0lk9EXfIDI'))
        lm_layout = QVBoxLayout()
        lm_layout.setContentsMargins(6, 6, 6, 6)
        self.middle_controls = MiddleControlsWidget()
        try:
            b = self.middle_controls.buttons.get(_afd('13kBh5vpGjrn90s+'))
            if b is not None:
                b.clicked.connect(self.on_window_bind)
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get(_afd('1loFh5jPGTnMV73h'))
            if b is not None:
                b.clicked.connect(self.on_pack_to_exe)
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get(_afd('aZzaLfzkUGbNkQ=='))
            if b is not None:
                b.clicked.connect(self.on_yolo_train)
        except Exception:
            pass
        lm_layout.addWidget(self.middle_controls)
        left_mid.setLayout(lm_layout)
        left_bottom = QFrame()
        left_bottom.setObjectName(_afd('Y7b1Fn0lk9EXfIDI'))
        lb_layout = QVBoxLayout()
        lb_layout.setContentsMargins(6, 6, 6, 6)
        lb_layout.addWidget(self.script_list)
        left_bottom.setLayout(lb_layout)
        left_splitter.addWidget(left_top)
        left_splitter.addWidget(left_mid)
        left_splitter.addWidget(left_bottom)
        left_splitter.setHandleWidth(2)
        left_splitter.setSizes([300, 168, 240])

        center_frame = QFrame()
        center_frame.setObjectName(_afd('Y7b1Fn0lk9EXfIDI'))
        cf_layout = QVBoxLayout()
        cf_layout.setContentsMargins(6, 6, 6, 6)
        cf_layout.addWidget(self.view)
        center_frame.setLayout(cf_layout)

        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.addWidget(left_splitter)
        main_splitter.addWidget(center_frame)
        main_splitter.setHandleWidth(2)
        main_splitter.setSizes([80, 1500])
        main_splitter.setStretchFactor(1, 1)
        self.setCentralWidget(main_splitter)
        self.scripts = {}
        self.script_dirty = set()
        self.script_on_disk = set()
        self.active_script = None
        self.build_toolbar()
        try:
            self.act_grid.setChecked(True)
            self.on_toggle_grid(True)
        except Exception:
            pass
        self.status = self.statusBar()
        try:
            self.status.setSizeGripEnabled(False)
        except Exception:
            pass
        self.editing_label = QLabel(self._ui_text(_afd('Q6f3FmE5ou8ZTZbHaJxa/A==')))
        try:
            f = QFont()
            f.setPointSize(9)
            self.editing_label.setFont(f)
        except Exception:
            pass
        self.status.addPermanentWidget(self.editing_label, 1)

        self.hardware_status = None
        try:
            from mainapp.ui_widgets.hardware_status_widget import HardwareStatusWidget
            hw = HardwareStatusWidget(self.status)
            try:
                hw.setToolTip("")
            except Exception:
                pass
            self.status.addPermanentWidget(hw)
            self.hardware_status = hw
            try:
                hw.redetect_requested.connect(self._on_hardware_redetect_requested)
            except Exception:
                pass
        except Exception:
            self.hardware_status = None

        try:
            if self.hardware_status is not None:
                from mainapp.zujian import app_settings
                _s = app_settings.load_settings()
                self.hardware_status.setVisible(bool(_s.get(_afd('1ksohbDwGiDa9l4S/kqLbnns'), True)))
        except Exception:
            pass

        try:
            from mainapp.zujian.hardware_detect import get_hardware_info
            _info = get_hardware_info()
            if self.hardware_status is not None:
                self.hardware_status.set_info(_info)
        except Exception:
            pass

        self._driver_indicator = None
        try:
            from mainapp.ui_widgets.driver_status_indicator import DriverStatusIndicator
            ind = DriverStatusIndicator(self.status)
            try:
                ind.setToolTip("")
            except Exception:
                pass
            self.status.addPermanentWidget(ind)
            self._driver_indicator = ind
            ind.refresh()
        except Exception:
            self._driver_indicator = None
        self._binding_status_txt = self._ui_text(_afd('Q6f3FmE5ovYffIHLbapI540tlQ=='))
        try:
            self._refresh_status_text()
        except Exception:
            pass
        self.apply_theme(False)
        try:
            os.makedirs(self.default_workflow_dir(), exist_ok=True)
        except Exception:
            pass

        self._settings_timer = QTimer(self)
        self._settings_timer.setSingleShot(True)
        self._settings_timer.setInterval(400)
        self._settings_timer.timeout.connect(self._write_settings_ini)
        self._settings_applied = False
        try:
            self._apply_saved_settings()
        except Exception:
            pass
        # 运行中"盘上的脚本文件被换掉了"的检测表: {脚本名: (mtime, size)}
        self._script_signatures = {}
        # 上一次看到的脚本目录内容, 给定时兜底扫描比对用
        self._last_disk_scan = None
        self._workflow_fs_watcher = QFileSystemWatcher(self)
        try:
            self._workflow_fs_watcher.addPath(self.default_workflow_dir())
        except Exception:
            pass
        try:
            self._workflow_fs_watcher.directoryChanged.connect(self._on_workflow_root_dir_changed)
        except Exception:
            pass
        # 定时兜底: 文件监视在 Windows 上对被**整个复制进来**的文件夹并不可靠(有时只报
        # 一次、有时干脆不报), 现场表现就是"从外面复制脚本进目录, 列表不自动刷新, 得重启
        # 软件"。这里每秒轻量扫一次目录名, 和上次不一样才真正走同步 —— 名字没变时几乎零开销。
        try:
            self._fs_poll_timer = QTimer(self)
            self._fs_poll_timer.setInterval(1000)
            self._fs_poll_timer.timeout.connect(self._poll_workflow_dir)
            self._fs_poll_timer.start()
        except Exception:
            self._fs_poll_timer = None
        try:
            def _initial_sync():
                try:
                    self._sync_scripts_from_disk()
                finally:
                    try:
                        self._last_disk_scan = set(self._disk_script_names() or set())
                    except Exception:
                        pass
            QTimer.singleShot(0, _initial_sync)
        except Exception:
            pass
        try:
            QTimer.singleShot(500, self, self._cleanup_orphan_dirs_on_startup)
        except Exception:
            pass
        self._logi_driver_init_started = False

        QTimer.singleShot(0, lambda: self.view.set_empty_overlay_visible(self.active_script is None))
        self._follow_windows = {}
        self._follow_updating = False

        from PySide6.QtCore import QEasingCurve, QVariantAnimation
        self._new_btn_glow_anim = QVariantAnimation(self)
        self._new_btn_glow_anim.setDuration(1800)
        self._new_btn_glow_anim.setLoopCount(-1)
        self._new_btn_glow_anim.setEasingCurve(QEasingCurve.InOutSine)

        self._new_btn_glow_anim.setKeyValues([(0.0, 0.0), (0.5, 1.0), (1.0, 0.0)])
        self._new_btn_glow_anim.valueChanged.connect(self._on_new_btn_glow_tick)

        try:
            app = QApplication.instance()
            if app is not None:
                app._af_main_window = self
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get(_afd('2GwGirXG'))
            if b is not None:
                try:
                    if b.receivers("2clicked()"):
                        b.clicked.disconnect()
                except Exception:
                    pass
                b.clicked.connect(self.on_run_script)
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get(_afd('1VIKhLno'))
            if b is not None:
                try:
                    if b.receivers("2clicked()"):
                        b.clicked.disconnect()
                except Exception:
                    pass
                b.clicked.connect(self.on_stop_script)
        except Exception:
            pass

        from mainapp.script_engine import EngineManager, EngineEvent, SessionState
        from mainapp.script_engine.signals import EngineSignalBridge
        from mainapp.script_engine.errors import GraphCompileError
        self._engine_session_state = SessionState
        self._engine_graph_compile_error_cls = GraphCompileError
        self._engine_manager = EngineManager(workers=8)

        try:
            from mainapp.script_engine import coord_scale
            coord_scale.clear()
        except Exception:
            pass

        try:
            self._engine_manager.pre_start_check = self._engine_pre_start_check
        except Exception:
            pass
        self._engine_bridge = EngineSignalBridge(self)
        try:
            self._engine_bridge.attach(self._engine_manager)
        except Exception:
            pass
        try:
            self._engine_bridge.event_received.connect(self._on_engine_event)
        except Exception:
            pass
        self._engine_subscribed = True

        try:
            from mainapp.script_engine.services.audio import warm_up
            warm_up()
        except Exception:
            pass

        try:
            self._engine_state_watchdog = QTimer(self)
            self._engine_state_watchdog.setInterval(1500)
            self._engine_state_watchdog.timeout.connect(self._engine_watchdog_tick)
            self._engine_state_watchdog.start()
        except Exception:
            pass

        self._suppress_hk_start = False
        self._suppress_hk_stop = False
        self._engine_tree_marks: dict[str, str] = {}

        self._engine_runtime_active_scripts: set[str] = set()
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

        self._tray_quit_requested = False
        self._setup_tray()

    def _setup_tray(self):

        try:
            from PySide6.QtWidgets import QSystemTrayIcon, QMenu
            from PySide6.QtGui import QAction
            if not QSystemTrayIcon.isSystemTrayAvailable():
                self._tray = None
                return
            tray = QSystemTrayIcon(self.windowIcon(), self)
            tray.setToolTip(self.windowTitle())
            menu = QMenu()
            act_show = QAction(_afd('1ksohbDwGivh92oH'), menu)
            act_show.triggered.connect(self._show_from_tray)
            act_quit = QAction(_afd('2VMWh5Pw'), menu)
            act_quit.triggered.connect(self._quit_from_tray)
            menu.addAction(act_show)
            menu.addSeparator()
            menu.addAction(act_quit)
            tray.setContextMenu(menu)
            tray.activated.connect(self._on_tray_activated)
            tray.show()
            self._tray = tray
        except Exception:
            self._tray = None

    def _on_tray_activated(self, reason):
        try:
            from PySide6.QtWidgets import QSystemTrayIcon
            if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
                self._show_from_tray()
        except Exception:
            pass

    def _show_from_tray(self):
        try:
            app = QApplication.instance()
            if app is not None:

                app.setQuitOnLastWindowClosed(True)
            self.show()
            self.raise_()
            self.activateWindow()
        except Exception:
            pass

    def _hide_to_tray(self):

        try:
            app = QApplication.instance()
            if app is not None:
                app.setQuitOnLastWindowClosed(False)
            self.hide()
        except Exception:
            pass

    def _quit_from_tray(self):

        try:

            self._tray_quit_requested = True
            if not self.close():
                self._tray_quit_requested = False
                return
            app = QApplication.instance()
            if app is not None:
                app.quit()
        except Exception:
            pass

    def register_follow_window(self, w):
        if w is None or w is self:
            return
        try:
            key = int(id(w))
        except Exception:
            return
        try:
            off = w.pos() - self.pos()
        except Exception:
            off = QPoint(0, 0)
        try:
            ref = weakref.ref(w, lambda *_args, _k=key: self._follow_windows.pop(_k, None))
        except Exception:
            ref = None
        self._follow_windows[key] = {_afd('Qrbw'): ref, _afd('X7H8'): (None if ref is not None else w), _afd('X7XwEXE+'): off}
        try:
            w.installEventFilter(self)
        except Exception:
            pass
        try:
            w.destroyed.connect(lambda *_args, _k=key: self._follow_windows.pop(_k, None))
        except Exception:
            pass

    def _sync_follow_windows(self):
        if bool(getattr(self, _afd('b7X5Dnglit4DYoHFbpxE7w=='), False)):
            return
        try:
            self._follow_updating = True
            base = self.pos()
            for k, data in list(getattr(self, _afd('b7X5Dnglit4Be4vAdYJZ'), {}).items()):
                try:
                    ref = data.get(_afd('Qrbw'))
                    w = ref() if ref is not None else data.get(_afd('X7H8'))
                except Exception:
                    w = None
                if w is None:
                    try:
                        self._follow_windows.pop(k, None)
                    except Exception:
                        pass
                    continue
                try:
                    if not bool(w.isVisible()):
                        continue
                except Exception:
                    continue
                try:
                    w.move(base + (data.get(_afd('X7XwEXE+')) or QPoint(0, 0)))
                except Exception:
                    pass
        finally:
            try:
                self._follow_updating = False
            except Exception:
                pass

    def _notify_follow_windows_theme_changed(self, is_dark):

        try:
            for k, data in list(getattr(self, _afd('b7X5Dnglit4Be4vAdYJZ'), {}).items()):
                try:
                    ref = data.get(_afd('Qrbw'))
                    w = ref() if ref is not None else data.get(_afd('X7H8'))
                except Exception:
                    w = None
                if w is None:
                    continue
                try:
                    if not bool(w.isVisible()):
                        continue
                except Exception:
                    continue

                try:
                    if hasattr(w, _afd('b7/3EWAViekTf4D7cZBT')):
                        w._last_theme_key = None
                except Exception:
                    pass

                try:
                    fn = getattr(w, _afd('b7LmEngzovUed4jBRZtF/w=='), None)
                    if callable(fn):
                        try:
                            fn()
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass

    def moveEvent(self, event):
        super().moveEvent(event)
        try:
            self._sync_follow_windows()
        except Exception:
            pass

        if self._settings_remember_geometry():
            self._schedule_settings_save()

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self._settings_remember_geometry():
            self._schedule_settings_save()

    def _settings_remember_geometry(self) -> bool:

        try:
            s = getattr(self, _afd('b6D3FHEuovITZpHNdJJZ'), None) or {}
            return bool(s.get(_afd('2H0mhqnFGivh92oH/kinb0Xt'), True))
        except Exception:
            return True

    def eventFilter(self, obj, event):
        try:
            et = event.type() if event is not None else None
        except Exception:
            et = None
        if et in (QEvent.Move, QEvent.Show):
            try:
                k = int(id(obj))
                data = self._follow_windows.get(k)
            except Exception:
                data = None
            if data is not None and (not bool(getattr(self, _afd('b7X5Dnglit4DYoHFbpxE7w=='), False))):
                try:
                    data[_afd('X7XwEXE+')] = obj.pos() - self.pos()
                except Exception:
                    pass
        elif et == QEvent.Close:
            try:
                self._follow_windows.pop(int(id(obj)), None)
            except Exception:
                pass
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        super().showEvent(event)

        try:
            QTimer.singleShot(50, self._refresh_driver_status_indicator)
        except Exception:
            pass

        try:
            if not hasattr(self, _afd('b7fkC2Ivj94ffIHNeZRe54ochdQuf4U=')) or self._driver_indicator_timer is None:
                t = QTimer(self)
                t.setInterval(1000)
                t.timeout.connect(self._refresh_driver_status_indicator)
                t.start()
                self._driver_indicator_timer = t
        except Exception:
            pass

    def _ask_close_action(self):

        try:
            from mainapp.zujian import app_settings
            s = app_settings.load_settings()
            if bool(s.get(_afd('1VYli4PnGivh92oH8luabEXMGD3K/HzD'), False)):
                return _afd('Vav/Fg==') if str(s.get(_afd('1VYli4PnGivh92oH806yYFbnFDfr/kr2'), _afd('1k8Wh6TFGA3g920U/Hyyb2Pb'))) == _afd('2VMWh5Pw') else _afd('RKH3Gw==')
        except Exception:
            pass
        from PySide6.QtWidgets import QCheckBox
        box = QMessageBox(self)
        box.setWindowTitle(L(_afd('U7/lPXU5lt4Ce5HIfw==')))
        box.setText(L(_afd('U7/lPXU5lt4Cd53Q')))
        box.setIcon(QMessageBox.Question)
        btn_exit = box.addButton(L(_afd('U7/lPXEylPU=')), QMessageBox.AcceptRole)
        btn_tray = box.addButton(L(_afd('U7/lPWAlovUEc5w=')), QMessageBox.ActionRole)
        box.addButton(L(_afd('Uqf4PXcrk+ITfg==')), QMessageBox.RejectRole)
        cb = QCheckBox(L(_afd('U7/lPWYvkOQbcIDW')))
        box.setCheckBox(cb)
        box.exec()
        clicked = box.clickedButton()
        if clicked == btn_exit:
            action = _afd('Vav/Fg==')
        elif clicked == btn_tray:
            action = _afd('RKH3Gw==')
        else:
            return _afd('U7L4AXEm')
        try:
            if cb.isChecked():
                from mainapp.zujian import app_settings
                s = app_settings.load_settings()
                s[_afd('1VYli4PnGivh92oH806yYFbnFDfr/kr2')] = _afd('2VMWh5Pw') if action == _afd('Vav/Fg==') else _afd('1k8Wh6TFGA3g920U/Hyyb2Pb')
                s[_afd('1VYli4PnGivh92oH8luabEXMGD3K/HzD')] = True
                app_settings.save_settings(s)
                # 关键: 关窗时还会走 _save_settings_now -> _collect_settings,
                # 而它是从 **启动时的内存快照** _saved_settings 拼的。不同步的话,
                # 刚记住的"退出"会被这份旧快照原样盖回"不记住",
                # 于是下次开机点关闭又弹窗 (选"最小化到托盘"时不退出进程,
                # 没有这次回写, 所以只有"退出"这一支会丢)。
                try:
                    self._saved_settings = dict(s)
                except Exception:
                    pass
        except Exception:
            pass
        return action

    def closeEvent(self, event):
        shell=getattr(self,"fusion",None)
        if shell is not None and not shell.verify_editor():
            event.ignore()
            return

        if not getattr(self, _afd('b6fkA20VjPQfZrrWf4Rf7Ys3lNk='), False):
            try:
                from mainapp.zujian import app_settings
                _ask = bool(app_settings.load_settings().get(_afd('1VYli4PnGivh92oH/GKcbnfTFhn5'), True))
            except Exception:
                _ask = True
            if _ask:
                _choice = self._ask_close_action()
                if _choice == _afd('RKH3Gw=='):
                    self._hide_to_tray()
                    event.ignore()
                    return
                if _choice == _afd('U7L4AXEm'):
                    event.ignore()
                    return
        if getattr(self, "fusion", None) and not self.fusion.can_leave():
            event.ignore()
            return
        dialog = getattr(self, '_af_yolo_workbench', None)
        if dialog is not None and dialog._running_pages():
            if not dialog._closing_guard():
                event.ignore()
                return
            dialog.done(QDialog.Rejected)

        try:
            self._save_settings_now()
        except Exception:
            pass
        try:
            self.shutdown_engine()
        except Exception:
            pass
        worker = getattr(self, _afd('b6b4C3o5ieAafrrTdYdB7Yo='), None)
        if worker is not None and worker.isRunning():
            event.ignore()
            return
        for key, data in list(self._follow_windows.items()):
            try:
                ref = data.get(_afd('Qrbw'))
                w = ref() if ref is not None else data.get(_afd('X7H8'))
            except Exception:
                w = None
            if w is None:
                continue
            try:
                visible = bool(w.isVisible())
            except Exception:
                visible = False
            if not visible:
                continue
            try:
                w.close()
            except Exception:
                pass
            try:
                if bool(w.isVisible()):
                    event.ignore()
                    return
            except Exception:
                pass

        try:
            from PySide6.QtWidgets import QApplication as _QApp
            for _w in list(_QApp.topLevelWidgets()):
                if _w is self or _w is None:
                    continue
                try:
                    if bool(_w.isVisible()):
                        _w.close()
                except Exception:
                    pass
                try:
                    if bool(_w.isVisible()):
                        _w.hide()
                        _w.deleteLater()
                except Exception:
                    pass
        except Exception:
            pass

        # 只列"真的有没保存的改动"的脚本: 光看脏标记会把只是被打开过、内容其实和盘上
        # 一模一样的脚本也算进去, 用户没动过任何东西却被问"要不要保存"(现场问题)。
        unsaved = self._collect_unsaved_scripts()
        if not unsaved:
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self._cleanup_temp_and_exit(event)
            return

        names_text = _afd('Og==').join(f"  • {n}" for n in unsaved)
        msg = QMessageBox(self)
        msg.setWindowTitle(L(_afd('RbrJB2wjid4VfYvCc4dH')))
        msg.setText(L(_afd('RbrJF3o5nPcTdrrIc4Ze154uhQ==')).format(names=names_text))
        msg.setInformativeText(L(_afd('RbrJB2wjid4XYY4=')))
        msg.setIcon(QMessageBox.Warning)
        save_btn = msg.addButton(L(_afd('RbrJEXU8mN4XfIH7f41D/A==')), QMessageBox.AcceptRole)
        discard_btn = msg.addButton(L(_afd('RbrJBn05nuAEdg==')), QMessageBox.DestructiveRole)
        cancel_btn = msg.addButton(L(_afd('Uqf4PXcrk+ITfg==')), QMessageBox.RejectRole)
        msg.setDefaultButton(save_btn)
        msg.exec()

        clicked = msg.clickedButton()
        if clicked == save_btn:
            for name in unsaved:
                try:
                    if name == self.active_script:
                        self._do_save(name)
                    else:
                        prev = self.active_script
                        self.edit_script(name)
                        self._do_save(name)
                        if prev and prev != name:
                            self.edit_script(prev)
                except Exception:
                    pass
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self._cleanup_temp_and_exit(event)
        elif clicked == discard_btn:
            for name in unsaved:
                if name in self.script_on_disk:
                    self._discard_script_changes(name)
                else:
                    self._discard_script(name)
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self._cleanup_temp_and_exit(event)
        else:
            event.ignore()

    def _cleanup_temp_and_exit(self, event):

        base = self.default_workflow_dir()
        temp_dir = os.path.join(base, _afd('b6fzD2Q='))
        if os.path.isdir(temp_dir):
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass
        event.accept()

    def _prompt_save_before_leave(self, name: str) -> str:

        msg = QMessageBox(self)
        msg.setWindowTitle(L(_afd('RbrJF3o5nPcTdrrQc4FG7Q==')))
        msg.setText(L(_afd('RbrJF3o5nPcTdrrXeYdD+Iwcl9A3')).format(name=name))
        msg.setInformativeText(L(_afd('RbrJEWMjieIeTYTXcQ==')))
        msg.setIcon(QMessageBox.Warning)
        save_btn = msg.addButton(L(_afd('Q7LgBw==')), QMessageBox.AcceptRole)
        discard_btn = msg.addButton(L(_afd('RbrJBn05nuAEdg==')), QMessageBox.DestructiveRole)
        cancel_btn = msg.addButton(L(_afd('Uqf4PXcrk+ITfg==')), QMessageBox.RejectRole)
        msg.setDefaultButton(save_btn)
        msg.exec()
        clicked = msg.clickedButton()
        if clicked == save_btn:
            return _afd('Q7LgBw==')
        elif clicked == discard_btn:
            return _afd('VLrlAXU4mQ==')
        return _afd('U7L4AXEm')

    def _discard_script_changes(self, name: str):

        self.script_dirty.discard(name)
        try:
            self._load_workflow_from_disk_if_needed(name)
        except Exception:
            pass

    def _discard_script(self, name: str):

        script_dir = self._script_dir(name)
        if os.path.isdir(script_dir):
            try:
                shutil.rmtree(script_dir, ignore_errors=True)
            except Exception:
                pass
        self.script_dirty.discard(name)
        self.script_on_disk.discard(name)
        self.scripts.pop(name, None)

        if self.active_script == name:
            self.active_script = None
            self.scene.clear_graph()
        self._remove_script_item(name)

    def _protected_workflow_subdirs(self) -> set:

        names = {_afd('Sbz6DfzkUGbNkQ==')}
        try:
            base = os.path.normcase(os.path.normpath(self.default_workflow_dir()))
            from mainapp.zujian import yolo_dataset
            root = os.path.normpath(yolo_dataset.yolo_root())
            if os.path.normcase(os.path.dirname(root)) == base:
                names.add(os.path.normcase(os.path.basename(root)))
        except Exception:
            pass
        return names

    def _dir_has_any_file(self, path: str) -> bool:

        try:
            for _root, _dirs, files in os.walk(path):
                if files:
                    return True
        except Exception:
            return True
        return False

    def _cleanup_orphan_dirs_on_startup(self):

        base = self.default_workflow_dir()
        if not os.path.isdir(base):
            return
        try:
            protected = self._protected_workflow_subdirs()
        except Exception:
            protected = {_afd('Sbz6DfzkUGbNkQ==')}
        try:
            for name in os.listdir(base):
                script_dir = os.path.join(base, name)
                if not os.path.isdir(script_dir):
                    continue
                if name.startswith(_afd('bw==')):
                    continue
                if os.path.normcase(str(name or "").strip()) in protected:
                    continue

                if self._dir_has_any_file(script_dir):
                    continue
                nn = str(name or "").strip()
                has_af = os.path.isfile(os.path.join(script_dir, _afd('R7zkCXImkvZYc4M='))) or \
                         os.path.isfile(os.path.join(script_dir, f"{nn}.af"))
                if not has_af:
                    try:
                        has_af = any(f.lower().endswith(_afd('HrLw')) for f in os.listdir(script_dir))
                    except Exception:
                        has_af = False
                has_json = os.path.isfile(os.path.join(script_dir, _afd('R7zkCXImkvZYeJbLdA==')))
                if not has_af and not has_json:
                    shutil.rmtree(script_dir, ignore_errors=True)
        except Exception:
            pass

    def populate_demo(self):
        a = self.scene.add_node(_afd('fLz3BjQDkOARdw=='), QPointF(50, 80))
        b = self.scene.add_node(_afd('c5/fMjQemPkC'), QPointF(50, 240))
        c = self.scene.add_node(_afd('e4D3D2QmmPM='), QPointF(360, 160))
        d = self.scene.add_node(_afd('ZpLTQlAvnu4Sdw=='), QPointF(680, 160))
        e = self.scene.add_node(_afd('Y7LgBzQDkOARdw=='), QPointF(960, 160))
        if a and c:
            ao = a.outputs[0][1]
            ci = None
            for name, p in c.inputs:
                if name == _afd('XLLiB3o+'):
                    ci = p
            if ci:
                edge = EdgeItem(ao, ci)
                self.scene.addItem(edge)
                self.scene.edges.append(edge)
                ao.edges.append(edge)
                ci.edges.append(edge)
        if c and d:
            co = None
            for name, p in c.outputs:
                if name == _afd('XLLiB3o+'):
                    co = p
            di = None
            for name, p in d.inputs:
                if name == _afd('XLLiB3o+'):
                    di = p
            if co and di:
                edge = EdgeItem(co, di)
                self.scene.addItem(edge)
                self.scene.edges.append(edge)
                co.edges.append(edge)
                di.edges.append(edge)
        if d and e:
            do = d.outputs[0][1]
            ei = e.inputs[0][1]
            edge = EdgeItem(do, ei)
            self.scene.addItem(edge)
            self.scene.edges.append(edge)
            do.edges.append(edge)
            ei.edges.append(edge)
