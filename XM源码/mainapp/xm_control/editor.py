"""Local, explicitly enumerated operations on the running XM editor."""
from __future__ import annotations

import os
import threading

from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtWidgets import QMenu, QToolButton

from mainapp.zujian import run_prechecks
from diaoyong.server_config import APP_VERSION
from . import channel, documents
from .canvas import Canvas
from .stepping import StepGate
from .trace import Trace
from .performance import Performance
from .performance_panel import PerformancePanel
from .vision import Vision
from .recording_control import Recordings


def external_actions(graph):
    """Identify capabilities of the saved graph, including embedded actions."""
    types = set()
    for node in graph["nodes"]:
        kind = node["type"]
        params = node.get("params", {})
        if kind == "启停":
            if params.get("启停控制", "热键控制") != "直接启动":
                types.add("热键")
        elif kind == "顺序":
            types.update(params.get("成员", []))
        else:
            types.add(kind)
    return sorted(types - {"延迟","中转","调用","返回","进度"})


class Controls(QObject):
    def __init__(self, window, *, execution=True):
        super().__init__(window)
        self.window = window
        self.canvas = Canvas(window)
        self.root = self.canvas.root
        self.root.mkdir(parents=True, exist_ok=True)
        self.manager = window._engine_manager
        self.execution = execution
        self._lock = threading.Lock()
        self.sessions = {}
        self.trace = Trace()
        from .incidents import Journal
        self.incidents = Journal(self.root)
        from .run_overview import RunIndex
        self.overview = RunIndex()
        self.center = None
        self.performance = Performance()
        self.perf_panel = None
        self.runs = {}
        self.gate = None
        self.gate_session = ""
        self.scope_rights = (False,False,False)
        self.deadline = QTimer(self)
        self.deadline.setTimerType(Qt.PreciseTimer)
        self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(self._timeout)
        self.timed_run = None
        self.listener = channel.Listener(self.root, self.dispatch, self)
        self.button = QToolButton(window.status)
        self.button.setObjectName("xmMcpStatus")
        self.button.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(self.button)
        self.enabled = menu.addAction("允许本机 MCP 连接画布")
        self.enabled.setCheckable(True)
        self.enabled.setChecked(True)
        self.visual = menu.addAction("本次允许 MCP 观察目标窗口（标题、截图与识别）")
        self.visual.setCheckable(True)
        self.vision = Vision(self)
        self.recordings = Recordings(self, menu)
        self.manager.interactive_debug = True
        self.manager.subscribe(self.observe)
        self.release_target = menu.addAction("释放目标窗口并清空临时画面")
        self.release_target.triggered.connect(self._release)
        self.external = menu.addAction("本次允许 MCP 运行含外部操作的工作流")
        self.external.setCheckable(True)
        self.external.setEnabled(execution)
        self.enabled.toggled.connect(self._refresh)
        self.visual.toggled.connect(self._refresh)
        self.external.toggled.connect(self._refresh)
        self.button.setMenu(menu)
        window.status.addPermanentWidget(self.button)
        self.center_button = QToolButton(window.status)
        self.center_button.setText("运行中心")
        self.center_button.setToolTip("查看会话、调试卡片、排查耗时与异常、打开历史回放")
        self.center_button.clicked.connect(self.show_center)
        window.status.addPermanentWidget(self.center_button)
        from .call_panel import install
        install(self)
        self.indicator = QTimer(self)
        self.indicator.timeout.connect(self._pause_indicator)
        self.indicator.start(250)
        self._refresh()

    def show_center(self):
        from .center import RunCenter
        if self.center is None:
            self.center = RunCenter(self)
        self.center.show()
        self.center.raise_()

    def show_performance(self, session_id="", window_ms=None):
        if self.perf_panel is None:
            self.perf_panel = PerformancePanel(self.window, self.performance)
        if session_id:
            self.perf_panel.select_run(session_id, window_ms)
        self.perf_panel.show()
        self.perf_panel.raise_()

    def _release(self):
        self.vision.reset()
        self._refresh()

    def _refresh(self):
        self.scope_rights = (self.enabled.isChecked(),self.visual.isChecked(),self.external.isChecked())
        if not self.enabled.isChecked():
            self.external.setChecked(False)
            self.recordings.replay.revoke()
            self.visual.setChecked(False)
            text = "MCP 已暂停"
        elif self.external.isChecked():
            text = "MCP · 可运行"
        else:
            text = "MCP · 编排"
        self.external.setEnabled(self.execution and self.enabled.isChecked())
        self.visual.setEnabled(self.execution and self.enabled.isChecked())
        if not self.vision.allowed:
            self.vision.reset()
        self.recordings.refresh()
        target = self.vision.targets.item
        self.release_target.setEnabled(bool(target))
        if self.vision.allowed:
            text += " · 已绑定" if target else " · 可观察"
        self.button.setText(text)
        self.button.setToolTip("观察授权允许向智能体返回目标窗口画面。外部操作单独授权，退出后重置。"
                               + (f" 当前目标 PID {target['pid']}，{target['title'][:70]}" if target else ""))

    def _pause_indicator(self):
        if self.incidents.changed!=getattr(self,"_last_notified",0):
            self._last_notified = self.incidents.changed
            rows = self.incidents.query(limit=1)["incidents"]
            if rows:
                from .watchdog_panel import STATES
                row = rows[0]
                self.window.status.showMessage(f"监护　{row['reason']}　{STATES[row['status']]}　详见任务中的异常记录",12000)
                self.incident_action.setText(f"异常记录与回放（{len(self.incidents.items)}）…")
        if self.gate is None:
            return
        state = self.gate.snapshot()
        if state["waiting"]:
            self.window.status.showMessage("MCP 断点暂停，等待卡片 " + ", ".join(state["waiting"]) +
                                           "。可单步、继续或停止。", 600)

    def observe(self, event):
        if not event.script_name:
            return
        with self._lock:
            if event.kind == "state" and event.state == "ARMED":
                self.sessions[event.script_name] = ""
            elif event.session_id:
                self.sessions[event.script_name] = event.session_id
        item = self.recordings.active
        rid = item.key if item and item.session.session_id == event.session_id and not item.stopped.is_set() else None
        row = self.trace.observe(event, rid)
        self.performance.observe(event)
        self.recordings.observe(event)
        self.incidents.observe(event,item)
        self.overview.observe(row, self.manager)

    def status(self):
        shell = getattr(self.window, "fusion", None)
        workspace = {"page": "classic"}
        if shell is not None and self.enabled.isChecked():
            page = ("editor", "run", "tools")[shell.tab()]
            workspace = {"page": page, "module": shell.page_id()}
            if shell.page_id() == "run":
                workspace.update(session_id=shell.center.data.get("session_id"),
                                 following_live=shell.center.live,
                                 position_ms=shell.center.tracks.position)
            elif shell.selected_data():
                workspace.update(session_id=shell.selected_data().get("session_id"))
        return {"workspace": workspace, "connected": True, "protocol": channel.PROTOCOL, "pid": os.getpid(), "version": APP_VERSION,
                "debugging": self.execution,
                "vision": self.vision.status(),
                "recording": self.recordings.status() if self.enabled.isChecked() else None,
                "enabled": self.enabled.isChecked(), "execution": self.execution,
                "external_actions": self.external.isChecked(),
                "active": list(self.manager.active_scripts()) if self.enabled.isChecked() else [],
                "canvas": self.canvas.snapshot(False) if self.enabled.isChecked() else None}

    def run_status(self, name):
        documents.validate_name(name)
        with self._lock:
            session_id = self.sessions.get(name, "")
        active = self.manager.is_active(name)
        run = self.runs.get(session_id, {})
        debug = self.gate.snapshot() if self.gate is not None and self.gate_session == session_id else None
        if debug and not active:
            debug["paused"] = False
        session = self.manager.session_by_id(session_id)
        summary = session.group.summary() if session else {}
        return {**summary,"name":name,"session_id":session_id,"state":self.manager.state(name),
                "active":active,"debug":debug,"timed_out":bool(run.get("timed_out") or summary.get("timed_out"))}

    def watchdog_status(self,session_id):
        session = self.manager.session_by_id(session_id)
        if not session:
            raise ValueError("SESSION_MISMATCH 会话已变化，请核对运行编号")
        from mainapp.script_engine.watchdog import Watched
        if isinstance(session.control,Watched):
            return session.control.status()
        return dict(enabled=False,state="disabled",session_id=session_id,rules=[],
                    progress=session.group.summary()["progress"],incident_id=None)

    def list_incidents(self,**kwargs):
        self.incidents.sealed(self.recordings.active)
        return self.incidents.query(library=self.recordings.library,**kwargs)

    def list_triggers(self,session_id,name=""):
        from mainapp.script_engine import trigger_rules
        session = self.manager.session_by_id(session_id)
        if not session or name and session.plan.script_name!=name:
            raise ValueError("SESSION_MISMATCH 会话已变化，请刷新状态")
        plan = session.plan
        rows = (session.control.listing() if session.control else
                trigger_rules.describe(plan.settings,plan.workflow_id,allowed=False))
        return dict(triggers=[dict(r,source_name=plan.script_name,session_id=session_id,
                                   revision=plan.revision) for r in rows])

    def run(self,name,revision,breakpoints=None,run_timeout_ms=0,observe_target="",inputs=None,
            enabled_triggers=None):
        if not self.execution:
            raise ValueError("源码编辑模式不支持运行，请启动便携版。")
        if self.vision.recording:
            raise ValueError("请先结束示范，再启动工作流。")
        if observe_target:
            self.vision.authorize(observe_target)
            self.vision.targets.check(observe_target)
        self.canvas.require_idle()
        doc = documents.read(self.root, name)
        doc.check(revision)
        if not doc.canonical:
            raise ValueError("请先将工作流另存为同名 .af。")
        if self.canvas.name == name and not self.window._workflow_matches_saved(name):
            raise ValueError("当前画布有未保存的改动，请先核对。")
        self.canvas._check_cache(name)
        from mainapp.script_engine.compiler import compile_workflow
        from mainapp.script_engine.dependencies import traverse
        plan = compile_workflow(doc.graph,name,str(doc.path.parent),_revision=doc.revision)
        from mainapp.script_engine import trigger_rules,watchdog_rules
        from mainapp.script_engine.supervision import verify_window
        listeners = trigger_rules.enabled(plan.settings)
        target = None
        if listeners or enabled_triggers or watchdog_rules.window_required(plan.settings):
            wanted = [r["trigger_id"] for r in listeners]
            if sorted(enabled_triggers or [])!=sorted(wanted):
                raise ValueError("启动前请核对 enabled_triggers　"+"、".join(wanted))
            if not observe_target:
                raise ValueError("窗口监护和全局触发器需要本次观察授权的 target_id")
            target = dict(self.vision.targets.item)
            verify_window(plan.settings.get("monitor_target",{}),target)
        def authorized(writing):
            connection,visual,external = self.scope_rights
            return (connection and (not writing or external) and
                    (not target or visual and observe_target==self.vision.targets.target_id))
        gate = StepGate(doc.graph,breakpoints or [],plan=plan)
        if not 0 <= run_timeout_ms <= 600000:
            raise ValueError("运行时限应在 0 至 600000 毫秒。")
        direct = any(n["type"] == "启停" and n.get("params", {}).get("启停控制") == "直接启动"
                     for n in doc.graph["nodes"])
        if not direct and (breakpoints or run_timeout_ms):
            raise ValueError("断点和自动限时只支持直接启动模式。")
        graphs = [doc.graph]
        for _,sub in traverse(plan):
            if sub.script_name in self.window.script_dirty:
                self.canvas._check_cache(sub.script_name)
            graphs.append(sub.snapshot)
        actions = sorted({action for graph in graphs for action in external_actions(graph)})
        if actions and not self.external.isChecked():
            raise ValueError("此工作流含外部操作（" + "、".join(actions) +
                             "）。请在 XM 状态栏的 MCP 菜单中开启本次运行授权。")
        issues = [problem for graph in graphs for problem in run_prechecks.collect_all_problems(graph)]
        blocking, pending = run_prechecks.split_problems(issues)
        if blocking:
            raise ValueError(run_prechecks.format_problems(blocking, "zh_CN"))
        elevation = [problem for graph in graphs for problem in run_prechecks.collect_elevation_problems(graph)]
        if elevation:
            raise ValueError(run_prechecks.format_elevation_problems(elevation, "zh_CN"))
        self.window._engine_lock_canvas(True)
        try:
            session = self.manager.run_script(doc.graph,name,str(doc.path.parent),before_node=gate.before_node,
                                              prepared=plan,inputs=inputs,hard_ms=run_timeout_ms,
                                              target=target,authorized=authorized)
        except Exception:
            self.window._engine_lock_canvas(False)
            raise
        if session is not None:
            sid = session.session_id
            self.deadline.stop()
            self.gate, self.gate_session = gate, sid
            self.runs[sid] = {"revision": revision, "timed_out": False}
            if len(self.runs) > 128:
                del self.runs[next(iter(self.runs))]
            if run_timeout_ms:
                self.timed_run = name, sid
                self.deadline.start(run_timeout_ms)
        self.window._refresh_run_buttons()
        result = self.run_status(name)
        result.update(revision=revision, session_id=session.session_id if session else "",
                      armed=session is None, external_actions=actions,
                      enabled_triggers=[r["trigger_id"] for r in listeners],
                      warnings=[run_prechecks.format_window_pending(pending, "zh_CN")] if pending else [])
        return result

    def _timeout(self):
        name, session_id = self.timed_run
        current = self.run_status(name)
        if current["session_id"] == session_id and current["active"]:
            try:
                self.runs[session_id]["timed_out"] = self.manager.stop_script(name, expected_session_id=session_id)
            except ValueError:
                return  # The old timer has no authority over a subsequent run.

    def debug_control(self,name,session_id,action,node_ids,invocation_id=None):
        current = self.run_status(name)
        if (not session_id or not current["active"] or not self.gate or current["session_id"] != session_id
                or session_id != self.gate_session):
            raise ValueError("该会话没有可调试的 MCP 直接启动任务。")
        if current.get("needs_user"):
            raise ValueError("监护正在等待人工接管，请先核对现场并停止本次任务。")
        return {"name":name,"session_id":session_id,"debug":self.gate.control(action,node_ids,invocation_id)}

    def report(self, name, session_id=""):
        result = self.trace.report(name, session_id)
        result.update(self.runs.get(result["session_id"], {}))
        session = self.manager.session_by_id(result["session_id"])
        if session:
            result.update(session.group.summary())
        return result

    def stop(self, name, session_id=""):
        current = self.run_status(name)
        if session_id and current["session_id"] != session_id:
            raise ValueError("运行会话已变化，未停止其他会话。")
        requested = self.manager.stop_script(name, expected_session_id=session_id or None)
        return {**self.run_status(name), "stop_requested": requested}

    def dispatch(self, method, **args):
        if not self.enabled.isChecked() and method not in ("status", "stop"):
            raise ValueError("当前编辑器已暂停 MCP 连接，请检查 XM 菜单中的 MCP 权限。")
        operations = {"status": self.status, "open": self.canvas.open, "canvas": self.canvas.snapshot,
                      "focus": self.canvas.focus, "image": self.canvas.image, "edit": self.canvas.edit,
                      "undo": self.canvas.undo, "save": self.canvas.save, "commit": self.canvas.commit,
                      "run": self.run, "stop": self.stop, "run_status": self.run_status,
                      "run_overview": lambda **kw: self.overview.read(self, **kw),
                      "list_triggers": self.list_triggers,
                      "logs": self.trace.page, "report": self.report, "debug_control": self.debug_control,
                      "watchdog_status": self.watchdog_status, "list_incidents": self.list_incidents,
                      "performance_status": self.performance.status, "performance_report": self.performance.report,
                      "recording_start": self.recordings.start_mcp, "recording_stop": self.recordings.stop_mcp,
                      "recording_pulse": self.recordings.pulse, "list_recordings": self.recordings.library.catalog,
                      "get_timeline": self.recordings.replay.get_timeline,
                      "history_detail": self.recordings.replay.detail,
                      "get_recording_frame": self.recordings.replay.get_frame,
                      "history_poll": self.recordings.replay.poll,
                      "export_clip": self.recordings.replay.export,
                      "vision": self.vision.dispatch}
        if method not in operations:
            raise ValueError("不支持的编辑器操作。")
        return operations[method](**args)

    def close(self):
        if self.center:
            self.center.shutdown()
        if self.perf_panel:
            self.perf_panel.shutdown()
        self.recordings.close()
        self.incidents.sealed(self.recordings.active)
        self.incidents.close()
        self.vision.close()
        self.deadline.stop()
        self.indicator.stop()
        self.manager.unsubscribe(self.observe)
        self.manager.interactive_debug = False
        self.listener.close()


def install(window, *, execution=True):
    """An occupied library must not prevent normal use of the standalone GUI."""
    try:
        controls = Controls(window, execution=execution)
    except (OSError, RuntimeError) as exc:
        window.status.showMessage(f"MCP 未连接，{exc}", 12000)
        return None
    window._xm_controls = controls
    return controls
