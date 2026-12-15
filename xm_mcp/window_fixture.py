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
    if os.environ.get("XM_TEST_UI_EVIDENCE") == "1":
        from PySide6.QtGui import QFont, QFontDatabase
        font = QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
        app.setFont(QFont(QFontDatabase.applicationFontFamilies(font)[0], 10))
    app.setApplicationName("XM 临时测试")
    storage = folder / "isolated"
    storage.mkdir(exist_ok=True)
    with isolated_window(app, Window, storage=storage) as (window, root):
        bridge = Controls(window)
        assert bridge.root.is_relative_to(root)
        window._xm_controls = bridge
        shell=None
        if os.getenv("XM_TEST_FUSION")=="1":
            from mainapp.xm_control.fusion_shell import FusionShell
            shell=FusionShell(bridge)
            window.resize(1280,720)
            # FramelessWindowHint hides a window that is already on screen. Relayout
            # before reporting state so the rail sees the real viewport width.
            window.show()
            app.processEvents()
            assert shell.deck.width()==1280 and shell.isVisible()
        def no_input(*args,**kwargs):
            (folder/"unexpected_input").touch()
            raise RuntimeError("隔离测试禁止发送输入")
        for method in ("execute_action","execute_system","play_recording"):
            setattr(bridge.manager._services,method,no_input)

        def recording_only():
            from mainapp.script_engine.services import shared
            from mainapp.script_engine.services.base import ActionOutcome
            from mainapp.script_engine import telemetry


            def inert(kind,params,env,token,packet=None):
                token.throw_if_cancelled()
                caller = telemetry.active.get()
                path = caller.session.path+caller.node.node_id
                with (folder/"action_requests").open("a",encoding="utf-8") as output:
                    output.write(path+"\n")
                shared.sent(packet,{},kind)
                return ActionOutcome(None,{"simulated":True})
            bridge.manager._services.execute_action = inert

        def run_local_daily():
            from mainapp.xm_control import documents
            from mainapp.script_engine.compiler import compile_workflow
            doc = documents.read(bridge.root,"每日流程")
            plan = compile_workflow(doc.graph,doc.name,str(doc.path.parent),_revision=doc.revision)
            bridge.recordings.local(bridge.vision.targets,"next",mode="ring",fps=10,ring_seconds=30,keep_evidence=True)
            session = bridge.manager.run_script(doc.graph,doc.name,str(doc.path.parent),prepared=plan,
                                                target=bridge.vision.targets.item,hard_ms=30000)
            bridge.runs[session.session_id] = {"revision":doc.revision}

        def verify_policy():
            from mainapp.script_engine import watchdog_rules
            from mainapp.xm_control.watchdog_panel import Policy,PolicyRule
            graph = bridge.window.scene.serialize()
            old = graph["settings"]["watchdog"]
            dialog = Policy(bridge,graph)
            new = dialog.read()["watchdog"]
            assert watchdog_rules.effective(old)==watchdog_rules.effective(new)
            assert old["recovery"]["handler"]["workflow_id"]==new["recovery"]["handler"]["workflow_id"]
            assert old["recovery"]["checkpoint_id"]==new["recovery"]["checkpoint_id"]
            rule = PolicyRule(dialog,dict(rule_id="performance",window=4))
            assert rule.read()["min_samples"]==4
            rule.perf["window"].setValue(3)
            assert rule.read()["min_samples"]==3
            other = PolicyRule(dialog,old["rules"][0])
            assert other.read()["workflow_ids"]==["sort"]
            assert other.read()["target"]=="整理按钮"
            assert bridge.window.scene.serialize()==graph
            dialog.deleteLater()

        def center():
            bridge.center_button.click()
            panel = bridge.center
            assert panel.isVisible()
            if panel.pending:
                panel.pending.result(timeout=2)
            panel.refresh()
            return panel

        def evidence(panel, name):
            if os.environ.get("XM_TEST_UI_EVIDENCE") == "1":
                path = BASE/"dist"/("center-"+name+".png")
                assert panel.grab().save(str(path))

        def center_fault():
            panel = center()
            panel.render(bridge.overview.read(bridge))
            assert panel.data["active"] and panel.data["needs_user"]
            assert not panel.commands["resume"].isEnabled() and panel.commands["stop"].isEnabled()
            assert panel.values[0][0].text() == "待人工接管"
            panel.tabs.setCurrentIndex(2)
            assert panel.table.rowCount() >= 3
            evidence(panel, "watch")
            panel.tabs.setCurrentIndex(3)
            panel.table.selectRow(0)
            assert panel.row()["rule_id"] == "repeated_action"
            assert not panel.play.isEnabled() and panel.locate.isEnabled()
            assert "封存" in panel.play.toolTip()
            assert not panel.isModal()
            evidence(panel, "manual")

        def center_history():
            from unittest.mock import patch
            from mainapp.xm_control.targets import Targets
            panel = center()
            panel.render(bridge.overview.read(bridge, window_ms=0, limit=100))
            assert panel.data["state"] == "COMPLETED" and not panel.commands["stop"].isEnabled()
            panel.tabs.setCurrentIndex(1)
            assert panel.table.rowCount() >= 3
            panel.table.selectRow(0)
            panel.perf.click()
            assert bridge.perf_panel.run.currentData() == panel.data["session_id"]
            assert bridge.perf_panel.range.currentData() == panel.period.currentData()
            bridge.perf_panel.hide()
            evidence(panel, "performance")
            panel.tabs.setCurrentIndex(0)
            index = next(i for i, (_, row, _) in enumerate(panel.rows)
                         if row.get("recording_id") and row["kind"] == "node_finished" and "/" in str(row["node_id"]))
            panel.table.selectRow(index)
            panel.locate.click()
            assert bridge.canvas.selection() == [int(panel.row()["node_id"].partition("/")[0])], panel.note.text()
            evidence(panel, "events")
            panel.resize(785, 550)
            evidence(panel, "compact")
            panel.resize(1010, 670)
            with patch.object(Targets,"list_windows",side_effect=AssertionError("历史不应枚举窗口")):
                panel.history.click()
                history = bridge.recordings.panel
                assert history.tabs.currentIndex() == 1
                assert history.rows and all(r["session_id"] == panel.data["session_id"] for r in history.rows)
                assert "已保护" in history.usage.text()
                history.hide()
                panel.play.click()
                bridge._expected = dict(panel.row())
            panel.hide()

        def check_history():
            expected = bridge._expected
            player = bridge.recordings.panel.history.players[expected["recording_id"]]
            assert player.selection["seq"] == expected["seq"]
            assert player.selection["node_id"] == expected["node_id"]
            player.seek_event(dict(expected,seq=-1))
            assert "未保留" in player.details.toPlainText()
            player.close()

        def center_blank():
            panel = center()
            assert panel.empty.isVisible() and not panel.commands["stop"].isEnabled()
            assert panel.follow.isChecked() and not panel.rows
            panel.hide()

        def center_step():
            panel = center()
            panel.render(bridge.overview.read(bridge))
            assert panel.data["debug"]["waiting"] == ["2"]
            assert not panel.commands["step_out"].isEnabled()
            panel.locate.click()
            assert bridge.canvas.selection() == [2], panel.note.text()
            panel.calls.click()
            assert bridge.calls_panel.picker.currentData() == panel.data["session_id"]
            bridge.calls_panel.hide()
            panel.commands["step_into"].click()
            panel.hide()

        def center_resume():
            panel = center()
            panel.render(bridge.overview.read(bridge))
            assert panel.data["debug"]["waiting"] == ["3"]
            panel.commands["resume"].click()
            panel.hide()

        def center_pin():
            panel = center()
            panel.render(bridge.overview.read(bridge))
            panel.follow.setChecked(False)
            bridge._pinned_sid = panel.picker.currentData()
            assert bridge._pinned_sid
            panel.perf.click()

        def center_prior():
            from mainapp.xm_control.run_overview import control_run
            panel = bridge.center
            sid = bridge._pinned_sid
            assert panel.data["session_id"] == sid and panel.picker.currentData() == sid
            assert not panel.data["active"] and not panel.commands["stop"].isEnabled()
            assert not panel.calls.isEnabled()
            panel.tabs.setCurrentIndex(1)
            panel.table.selectRow(0)
            panel.locate.click()
            assert "版本不一致" in panel.note.text(), panel.note.text()
            panel.perf.click()
            assert bridge.perf_panel.run.currentData() == sid
            assert not bridge.perf_panel.payload or bridge.perf_panel.payload["status"]["session_id"] == sid
            bridge.perf_panel.hide()
            for action in (lambda: bridge.manager.stop_script(panel.data["name"], expected_session_id=sid),
                           lambda: control_run(bridge.manager, sid, "stop")):
                try:
                    action()
                except ValueError as exc:
                    assert "SESSION_MISMATCH" in str(exc)
                else:
                    raise AssertionError("stale session control was accepted")
            panel.follow.setChecked(True)
            panel.hide()

        def center_local():
            from mainapp.xm_control import documents
            doc = documents.read(bridge.root, "运行中心测试")
            session = bridge.manager.run_script(doc.graph,doc.name,str(doc.path.parent))
            assert session.is_active
            bridge.show_center()
            panel = bridge.center
            panel.render(bridge.overview.read(bridge, session.session_id))
            assert panel.commands["pause"].isEnabled()
            panel.commands["pause"].click()

        def center_stop():
            panel = center()
            panel.render(bridge.overview.read(bridge))
            assert panel.commands["stop"].isEnabled()
            panel.commands["stop"].click()
            panel.hide()

        def incidents():
            from mainapp.xm_control.watchdog_panel import open_incidents
            open_incidents(bridge)
            browser = bridge.incident_panel
            assert browser.play.isEnabled()
            browser.jump()

        def pause_metrics():
            from mainapp.xm_control.performance_panel import PerformancePanel
            panel = bridge._test_performance = PerformancePanel(window,bridge.performance)
            sid = bridge.performance.available()[0][0]
            panel.render(panel.read(sid,0))
            assert "GPU" in panel.summary.text() and panel.payload["status"]["gpu_pct"] is None
            assert len(panel.payload["report"]["items"])==1
            panel.pause.setChecked(True)

        def export_metrics():
            from unittest.mock import patch
            from PySide6.QtWidgets import QFileDialog
            panel = bridge._test_performance
            panel.refresh()
            assert len(panel.payload["report"]["items"])==1
            panel.pause.setChecked(False)
            panel.refresh()
            panel.pending.result(timeout=3)
            panel.refresh()
            assert len(panel.payload["report"]["items"])==2
            path = str(folder/"统计.json")
            with patch.object(QFileDialog,"getSaveFileName",return_value=(path,"JSON")):
                panel.export()
            panel.shutdown()
            panel.deleteLater()

        def check_incident():
            row = bridge.incident_panel.current()
            played = bridge.recordings.panel.history.players[row["recording_id"]]
            assert played.picture is not None
            assert played.selection["incident_id"]==row["incident_id"]
            assert played.selection["seq"]==row["event_seq"]
            assert played.table.currentRow()>=0
            assert played.filtered[played.offset+played.table.currentRow()]["seq"]==row["event_seq"]
            assert played.table.item(played.table.currentRow(),1).text()=="监护异常"
            played.node.setText("missing")
            played.details_tabs.setCurrentIndex(1)
            played.seek_incident(row)
            assert played.details_tabs.currentIndex()==0 and not played.node.text()
            assert played.filtered[played.offset+played.table.currentRow()]["seq"]==row["event_seq"]
            assert played.info["source_revision"]==row["source_revision"]
            assert "/" in row["node_id"] and any(str(n["id"])==row["node_id"] for n in played.snapshot["nodes"])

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

        def history_read():
            bridge.recordings.show()
            panel = bridge.recordings.panel
            panel.tabs.setCurrentIndex(1)
            panel.reload_history()
            panel.table.selectRow(0)
            panel.history.read.setChecked(True)
            panel.history.play()

        def playback_check():
            panel = bridge.recordings.panel.history
            player = panel.players[panel.key]
            assert player.picture is not None
            player.seek(1010)
            player.step(1)
            assert player.position == 1100
            player.step(-1)
            assert player.position == 1000
            player.jump_node(1)
            assert player.position == 2000
            player.jump_incident(1)
            assert player.position == 4400
            for index in range(4):
                player.speed.setCurrentIndex(index)
                player.toggle()
                player.tick()
                player.pause()
            player.node.setText("2")
            player.overlay.setChecked(True)
            player.native.setChecked(True)
            assert player.graph.isReadOnly() and player.details.isReadOnly()

        def check():
            if (folder / "quit").exists():
                app.exit(0)
            if (folder / "watch_run").exists() and bridge.manager.is_active("临时变化"):
                (folder / "watch_run").unlink()
                (folder / "WAIT").touch()
            for name, action in (("fusion_run", lambda:shell.switch(1)),
                                 ("fusion_fold", lambda:shell.center.toggle()),
                                 ("fusion_debug", lambda:shell.visit("debug")),
                                 ("fusion_tools", lambda:shell.switch(2)),
                                 ("fusion_prefs", lambda:shell.navigate("mcp")),
                                 ("fusion_draft", lambda:shell.pages.currentWidget().fields["点阵背景"].click()),
                                 ("fusion_disconnect", lambda:shell.pages.currentWidget().live["enabled"].click()),
                                 ("pause", lambda: bridge.enabled.setChecked(False)),
                                 ("resume", lambda: bridge.enabled.setChecked(True)),
                                 ("inert_actions",recording_only),
                                 ("daily_local",run_local_daily),
                                 ("verify_policy",verify_policy),
                                 ("center_blank",center_blank),
                                 ("center_step",center_step),
                                 ("center_resume",center_resume),
                                 ("center_pin",center_pin),
                                 ("center_prior",center_prior),
                                 ("center_local",center_local),
                                 ("center_stop",center_stop),
                                 ("center_fault",center_fault),
                                 ("center_history",center_history),
                                 ("center_checked",check_history),
                                 ("incident_browser",incidents),
                                 ("incident_check",check_incident),
                                 ("pause_metrics",pause_metrics),
                                 ("export_metrics",export_metrics),
                                 ("observe", lambda: bridge.visual.setChecked(True)),
                                 ("allow_record", lambda: bridge.recordings.grant.setChecked(True)),
                                 ("deny_record", lambda: bridge.recordings.grant.setChecked(False)),
                                 ("record_panel", lambda: bridge.recordings.show()),
                                 ("history_read", history_read),
                                 ("check_playback", playback_check),
                                 ("history_export", lambda: bridge.recordings.panel.history.write.setChecked(True)),
                                 ("history_revoke", lambda: bridge.recordings.panel.history.read.setChecked(False)),
                                 ("demo_archive", lambda: bridge.vision.demo.archive.setChecked(True)),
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
            if shell:
                shell.shutdown()
            bridge.close()


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))
