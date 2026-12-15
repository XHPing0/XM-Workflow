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
    storage.mkdir(exist_ok=True)
    with isolated_window(app, Window, storage=storage) as (window, root):
        bridge = Controls(window)
        assert bridge.root.is_relative_to(root)
        window._xm_controls = bridge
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
            for name, action in (("pause", lambda: bridge.enabled.setChecked(False)),
                                 ("resume", lambda: bridge.enabled.setChecked(True)),
                                 ("inert_actions",recording_only),
                                 ("daily_local",run_local_daily),
                                 ("verify_policy",verify_policy),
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
            bridge.close()


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))
