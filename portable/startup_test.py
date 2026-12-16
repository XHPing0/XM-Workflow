"""Isolated XM startup, document and delay self-test. Call in a fresh process."""
from contextlib import ExitStack, chdir, contextmanager, nullcontext
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch

from PySide6.QtCore import QStandardPaths, QTimer
from PySide6.QtWidgets import QMessageBox


def _require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _check_document(window, root):
    window.script_list.add_new_workflow()
    name = window.active_script
    _require(name, "新建工作流失败")
    path = Path(window._workflow_file_path(name)).resolve()
    _require(path.is_relative_to(root) and not path.exists(), "自测目录异常")
    window.scene.deserialize({
        "nodes": [
            {"id": 1, "workflow": name, "type": "启停", "card_id": "T001",
             "x": 0, "y": 0, "params": {"启停控制": "直接启动"}},
            {"id": 2, "workflow": name, "type": "延迟", "card_id": "T002",
             "x": 340, "y": 0, "params": {"延迟模式": "固定延迟", "时长": 30}},
        ],
        "edges": [{"from": {"node": 1, "port": "启动"}, "to": {"node": 2, "port": "入口"}}],
    })
    original = window.scene.serialize(workflow_name=name)
    window._do_save(name)
    _require(path.is_file() and window._snapshot_matches_af(original, str(path)), "保存或回读 .af 失败")

    # Drop the scene and cache, then exercise the library's actual scanner and loader.
    window.clear_active_script()
    window.scripts.pop(name, None)
    window._remove_script_item(name)
    window._sync_scripts_from_disk()
    tree = window.script_list.tree
    _require(tree.topLevelItemCount() == 1 and tree.topLevelItem(0).text(0) == name,
             "工作流列表未识别自测文件")
    tree.setCurrentItem(tree.topLevelItem(0))
    window.script_list.on_item_clicked(tree.currentItem(), 0)
    restored = window.scene.serialize(workflow_name=name)
    _require(window.active_script == name and window._data_equal(original, restored)
             and window._workflow_matches_saved(name), "重新打开 .af 后内容不一致")
    _require([n["type"] for n in restored["nodes"]] == ["启停", "延迟"]
             and len(restored["edges"]) == 1, "自测图节点或连线不符")


def _check_run(app, window):
    events = []
    window._engine_manager.subscribe(events.append)
    run = window.fusion.bar.run if hasattr(window, "fusion") else window.middle_controls.buttons["运行"]
    _require(run.isEnabled(), "运行按钮不可用")
    run.click()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        app.processEvents()
        if any(e.state in ("COMPLETED", "FAILED", "STOPPED") for e in events):
            break
        time.sleep(0.005)
    app.processEvents()
    _require(any(e.state == "COMPLETED" for e in events),
             f"自测工作流未完成，末尾事件 {[(e.kind, e.state, e.message) for e in events[-4:]]}")
    delays = [e.details.get("milliseconds") for e in events
              if e.kind == "node_finished" and str(e.node_id) == "2" and not e.details.get("skipped")]
    _require(delays == [30], f"延迟节点执行结果异常 {delays}")


@contextmanager
def isolated_window(app, window_class, *, storage=None, show=True):
    """Isolate document storage, settings, drivers, global input, tray and audio."""
    from PySide6.QtGui import QFont, QFontDatabase
    from mainapp.script_engine.hotkeys import GlobalInputMonitor
    from mainapp.script_engine.services import audio
    from mainapp.ui_widgets.driver_status_indicator import DriverStatusIndicator
    from mainapp.zujian import app_settings, hardware_detect, sound_effects, window_target_store

    if app.platformName() == "offscreen" and not QFontDatabase.families():
        # Windows' offscreen platform doesn't enumerate the installed fonts.
        for font in ("msyh.ttc", "msyhbd.ttc", "simsun.ttc", "arial.ttf"):
            path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / font
            if path.is_file():
                QFontDatabase.addApplicationFont(str(path))
        if "Microsoft YaHei" in QFontDatabase.families():
            app.setFont(QFont("Microsoft YaHei", 9))

    def inactive(*args, **kwargs):
        return None

    def unexpected_dialog(parent, title, message, *args, **kwargs):
        raise RuntimeError(f"自测出现意外对话框 {title} {message}")

    # A separate test process may keep graphics-driver cache handles open until it
    # exits. In that case the parent owns and cleans up its temporary directory.
    owner = TemporaryDirectory(prefix="xm-startup-") if storage is None else nullcontext(storage)
    with owner as folder, ExitStack() as stack:
        root = Path(folder).resolve()
        stack.enter_context(chdir(root))
        stack.enter_context(patch.dict(os.environ, {k: str(root) for k in
                            ("TEMP", "TMP", "APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE")}))
        stack.enter_context(patch.object(QStandardPaths, "writableLocation", staticmethod(lambda kind: str(root))))
        stack.enter_context(patch.object(app_settings, "settings_path", lambda: str(root / "settings.ini")))
        stack.enter_context(patch.object(window_target_store, "load_window_bindings", lambda: []))
        for obj, key in ((GlobalInputMonitor, "start"), (audio, "warm_up"),
                         (sound_effects, "play_cue"), (DriverStatusIndicator, "refresh"),
                         (hardware_detect, "get_hardware_info"), (hardware_detect, "get_cached_hardware_info"),
                         (window_class, "_setup_tray"), (window_class, "_run_manager_ensure")):
            stack.enter_context(patch.object(obj, key, inactive))
        for key in ("warning", "critical", "information", "question"):
            stack.enter_context(patch.object(QMessageBox, key, staticmethod(unexpected_dialog)))
        _require(Path(window_class.default_workflow_dir(None)).resolve().is_relative_to(root),
                 "自测未能隔离工作流目录")
        window = window_class()
        try:
            if show:
                window.show()
                app.processEvents()
            _require((not show or window.isVisible()) and window.view.rootObject() is not None and not window.view.errors(),
                     f"主窗口或 QML 画布加载失败 {window.view.errors()}")
            yield window, root
        finally:
            if window.isVisible():
                window.shutdown_engine()
            window.dispose()


def verify(app, window_class) -> str:
    """Verify the supplied XM window on the Qt main thread, without personal data."""
    with isolated_window(app, window_class, show=False) as (window, root):
        from mainapp.xm_control.editor import Controls
        controls = Controls(window)
        from mainapp.xm_control.fusion_shell import FusionShell
        window._xm_controls = controls
        shell = FusionShell(controls)
        window.show()
        app.processEvents()
        try:
            _require(shell.isVisible() and shell.editor.isVisible(), "编排页未显示")
            shell.bar.tabs[2].click()
            _require(shell.tools.isVisible() and len(shell.tools.cards) == 6 and
                     all(not card.art.isNull() for card in shell.tools.cards.values()), "工具箱或插图未加载")
            from mainapp import ui
            from mainapp.xm_control import fusion_dialogs
            assets = Path(fusion_dialogs.__file__).with_name("assets")
            from PySide6.QtGui import QImageReader
            for name in ("ui-check","ui-down","ui-up"):
                _require(QImageReader(str(assets/(name+".svg"))).canRead(), f"缺少 {name} 图标")
            _require(set(ui.NODE_SPECS) <= shell.editor.library.cards.keys(),"卡片库缺少入口")
            shell.tools.launch("mcp")
            app.processEvents()
            _require(controls.status()["workspace"].get("section")=="mcp", "未打开权限设置")
            _require(not shell.pages.currentWidget().live["external"].isChecked(),"外部操作必须默认关闭")
            shell.back()
            _require(shell.page_id()=="tools","返回工具箱失败")
            shell.bar.tabs[0].click()
            _check_document(window, root)
            flows = shell.open("library")
            app.processEvents()
            _require(shell.page_id()=="editor" and flows.isVisible() and window.view.isVisible()
                     and window.active_script in flows.items,"工作流侧栏或编排画布未加载")
            shell.editor.library.select(0)
            _require(not controls.status()["vision"]["enabled"] and not controls.status()["external_actions"],
                     "窗口观察和外部动作应默认关闭")
            _require(controls.status()["canvas"]["nodes"] == 2, "MCP 未能读取画布")
            _check_run(app, window)
            _require(controls.run_status(window.active_script)["state"] == "COMPLETED", "MCP 未读到运行结果")
            shell.bar.tabs[1].click()
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline and shell.center.data.get("state") != "COMPLETED":
                app.processEvents()
                time.sleep(.01)
            _require(shell.center.isVisible() and shell.center.data.get("state") == "COMPLETED",
                     "集成运行中心未收到完成事件")
            _require(controls.status()["workspace"]["page"] == "run", "MCP 工作区未同步")
            shell.center.collapse.click()
            _require(controls.status()["workspace"]["navigation_collapsed"],"运行中心侧栏无法折叠")
            shell.center.expand.click()
            controls.show_center()
            center = controls.center
            center.render(controls.overview.read(controls))
            _require(center.data.get("state") == "COMPLETED" and center.table.rowCount() > 0,
                     "运行中心未收到结束事件")
            _require(not center.commands["stop"].isEnabled(), "已完成的运行仍可停止")
            center.hide()
            controls.show_performance()
            panel = controls.perf_panel
            sid = controls.run_status(window.active_script)["session_id"]
            panel.render(panel.read(sid, 0))
            _require(panel.table.rowCount() == 1 and panel.save.isEnabled(), "性能面板没有收到延迟样本")
            panel.pause.setChecked(True)
            panel.hide()
        finally:
            shell.shutdown()
            controls.close()
        # Exercise quick exit with startup callbacks still pending.
        window._tray_quit_requested = True
        watchdog = QTimer()
        watchdog.timeout.connect(lambda: app.exit(2))
        watchdog.start(5000)
        QTimer.singleShot(10, window.close)
        _require(app.exec() == 0 and not window.isVisible(), "主窗口未正常退出")
        watchdog.stop()
    return f"XM v{app.applicationVersion()} 编排、运行中心、工具箱、MCP 权限与 QML 画布正常，临时 .af 保存、重新加载、30 毫秒延迟执行和关窗成功（COMPLETED）。"
