"""Session-bound views. A vanished run must never silently select a different live run."""
from PySide6.QtCore import QTimer
from .fusion_kit import Board
from .fusion_capture import Job
from .run_overview import control_run, gate_for


def current_session(controls, sid):
    session = controls.manager.session_by_id(sid) if sid else None
    gate = gate_for(session) if session and session.is_active else None
    return session, gate


def snapshots(plan):
    if not plan:
        return {}
    from mainapp.script_engine.dependencies import traverse
    return {"":plan.snapshot, **{path: child.snapshot for path, child in traverse(plan)}}


class SessionBoard(Board):
    def __init__(self, shell, sid="", interval=450):
        super().__init__(shell)
        self.sid = sid
        self.name = self.controls.canvas.name
        self.session_data = {}
        self.job = Job(self)
        self.timer = QTimer(self, interval=interval)
        self.timer.timeout.connect(self.refresh)
        self.serial = 0
        self.pending = False
        self.active = False
        self.invocation = None
        self.graphs = {}

    def activate(self, visible):
        self.active = visible
        self.serial += 1
        if visible:
            self.timer.start()
            self.refresh()
        else:
            self.timer.stop()
            # A parked page must not expose controls for an old session on re-entry.
            self.session_data={}

    def shutdown(self):
        super().shutdown()
        self.job.close()

    def command(self, action):
        try:
            ident = self.invocation if action.startswith("step") else None
            result = control_run(self.controls.manager, self.sid, action, invocation_id=ident)
            if action != "stop":
                self.session_data["debug"] = result
            self.restart()
            return True
        except (ValueError, RuntimeError) as exc:
            self.info(exc)
            self.restart()
            return False

    def restart(self):
        self.serial += 1
        self.refresh()

    def request(self):
        return ()

    def refresh(self):
        if not self.active or self.job.closed:
            return
        if self.job.future:
            self.pending = True
            return
        stamp = self.serial
        self.pending = False
        def complete(result, error):
            if not self.active or self.disposed:
                return
            if stamp != self.serial:
                self.refresh()
                return
            if error:
                self.session_data = {}
                self.empty(error)
            else:
                self.session_data, payload, graphs = result
                self.sid = self.session_data.get("session_id") or self.sid
                if graphs:
                    self.graphs = graphs
                self.render(payload)
            self.shell.refresh()
            if self.pending:
                self.refresh()
        self.job.submit(self.read, complete, self.controls, self.sid, self.name, not self.graphs, *self.request())

    @classmethod
    def read(cls, controls, sid, name, need_graph, *args):
        if not sid and not name:
            raise ValueError("请先打开工作流，或在运行概览中选择会话。")
        data = controls.overview.read(controls, session_id=sid, name="" if sid else name, limit=50)
        sid = data["session_id"]
        session, gate = current_session(controls, sid)
        graphs = snapshots(session.plan) if need_graph and session else {}
        return data, cls.collect(controls, data, gate, *args), graphs

    def lookup(self, key):
        path, _, node = str(key or "").rpartition("/")
        return next((n for n in self.graphs.get(path, {}).get("nodes", ())
                     if str(n.get("id")) == node), {})
