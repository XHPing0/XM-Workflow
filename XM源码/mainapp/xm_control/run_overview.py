"""Bounded live index for the editor and MCP. Never keep a session, graph or frame alive."""
from collections import OrderedDict, deque
from threading import Lock

from .performance import END
from .stepping import StepGate


def pick(data, fields):
    return {key: data[key] for key in fields.split() if key in data}


def gate_for(session):
    gate = getattr(session.before_node, "__self__", None)
    return gate if isinstance(gate, StepGate) else None


def runtime(session):
    from mainapp.script_engine import trigger_rules
    from mainapp.script_engine.watchdog import Watched

    group, plan, control = session.group, session.plan, session.control
    with group.lock:
        result = dict(workflow_id=plan.workflow_id, revision=plan.revision,
                      progress=dict(group.progress), checkpoint_id=group.current_checkpoint,
                      last_progress=dict(group.last_progress or {}), timed_out=group.timed_out,
                      scene_id=group.last_scene.get("scene_id"),
                      calls=[pick(row, "call_id workflow_name workflow_revision node_path started_ms")
                             for row in group.active.values()])
    if control:
        result.update(pick(control.summary(), "needs_user pending_action handler pause_reason trigger_count"))
    triggers = control.listing() if control else trigger_rules.describe(plan.settings, plan.workflow_id, allowed=False)
    result["triggers"] = [pick(row, "trigger_id enabled scene_id priority mode status count last_hit_ms")
                          for row in triggers]
    if isinstance(control, Watched):
        data = control.status()
        watch = pick(data, "state incident_id incident_count recoveries budgets")
        watch["rules"] = [pick(rule, "rule_id threshold response") for rule in data["rules"]]
    else:
        watch = dict(state="disabled", rules=[])
    result["watchdog"] = watch
    return result


def event_row(row):
    item = pick(row, "seq t_ms kind state node_id invocation_id recording_id")
    item.update(pick(row["details"], "node_type duration_ms matched scene_id frame_id trigger_id "
                     "rule_id checkpoint_id call_id phase workflow_revision "
                     "code severity reason advice stage primary secondary suppressed member_index"))
    return item


def control_run(manager, session_id, action, invocation_id=None):
    session = manager.session_by_id(session_id) if session_id else None
    if not session or not session.is_active:
        raise ValueError("SESSION_MISMATCH 本次运行已结束，请重新选择会话。")
    if action == "stop":
        return manager.stop_script(session.plan.script_name, expected_session_id=session_id)
    gate = gate_for(session)
    if not gate:
        raise ValueError("本次运行没有启用单步调试。")
    if session.control and session.control.summary().get("needs_user"):
        raise ValueError("监护器正在等待人工接管，请先核对异常并停止本次任务。")
    if action not in ("pause", "resume", "step_into", "step_over", "step_out"):
        raise ValueError("未知调试操作。")
    if action.startswith("step") and invocation_id is None:
        raise ValueError("请先选择当前等待中的卡片。")
    return gate.control(action, invocation_id=invocation_id)


class RunIndex:
    def __init__(self, capacity=12, rows=128):
        self.lock = Lock()
        self.runs = OrderedDict()
        self.capacity, self.rows = capacity, rows

    def observe(self, row, manager):
        if not row or not row["session_id"] or row["state"] == "ARMED":
            return
        kind, sid = row["kind"], row["session_id"]
        if kind in ("edge_traversed", "frame"):
            return
        terminal = kind == "state" and row["state"] in END
        # Engine locks must never be acquired while holding the index lock.
        session = manager.session_by_id(sid) if terminal else None
        final = runtime(session) if session else None
        item = event_row(row)
        with self.lock:
            if sid not in self.runs:
                if len(self.runs) >= self.capacity:
                    old = next((k for k, v in self.runs.items() if v["state"] in END), next(iter(self.runs)))
                    del self.runs[old]
                self.runs[sid] = dict(name=row["name"], session_id=sid, state=row["state"],
                                      events=deque(maxlen=self.rows), nodes={}, count=0, final=None)
            run = self.runs[sid]
            if kind == "state":
                run["state"] = row["state"]
                if terminal:
                    run["nodes"].clear()
                    run["final"] = final
            ident = item.get("invocation_id")
            if ident is not None:
                if kind == "node_started" and run["state"] not in END:
                    run["nodes"][ident] = item
                elif kind in ("node_finished", "node_failed", "condition_evaluated"):
                    run["nodes"].pop(ident, None)
            run["events"].append(item)
            run["count"] += 1

    def card_states(self, name, previous):
        """Bounded, read-only view of recent top-level card events for the graph."""
        with self.lock:
            run = next((r for r in reversed(self.runs.values()) if name and r["name"] == name), None)
            if run is None:
                return None, {}
            stamp = (run["session_id"], run["count"])
            if stamp == previous:
                return stamp, {}
            rows = list(run["events"])
            finished = run["state"] in END
        states = {}
        for item in rows:
            if item.get("call_id") or not str(item.get("node_id")).isdecimal():
                continue
            nid = int(item["node_id"])
            kind = item["kind"]
            if kind == "node_started":
                states[nid] = "" if finished else "running"
            elif kind in ("node_finished", "condition_evaluated"):
                states[nid] = "ok"
            elif kind == "node_failed":
                states[nid] = "failed"
        return stamp, states

    def available(self):
        with self.lock:
            return [pick(r, "session_id name state") for r in reversed(self.runs.values())]

    def read(self, controls, session_id="", name="", window_ms=10000, limit=24):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit 必须是 1 至 100 的整数。")
        if type(window_ms) is not int or not 0 <= window_ms <= 86400000:
            raise ValueError("window_ms 必须是 0 至 86400000 的整数。")
        items = self.available()
        candidates = [r for r in items if (not name or r["name"] == name)
                      and (not session_id or r["session_id"] == session_id)]
        if not candidates:
            if session_id or name:
                raise ValueError("SESSION_MISMATCH 该会话不存在、编号与名称不符或已从运行中心淘汰。")
            return dict(sessions=[], session_id=None, active=False)
        chosen = next((r for r in candidates if r["state"] not in END), candidates[0])
        sid = chosen["session_id"]
        with self.lock:
            run = self.runs.get(sid)
            if not run:
                raise ValueError("SESSION_MISMATCH 会话已淘汰，请刷新。")
            events = list(run["events"])
            data = dict(sessions=items, session_id=sid, state=run["state"], name=run["name"],
                        nodes=list(run["nodes"].values()), event_count=run["count"],
                        events_truncated=run["count"] > limit)
            final = run["final"]
        data["events"] = sorted(events, key=lambda r: r["seq"] or 0, reverse=True)[:limit]
        session = controls.manager.session_by_id(sid)
        active = bool(session and data["state"] not in END and session.is_active)
        gate = gate_for(session) if active else None
        data.update(active=active, current=session is not None, debug=gate.snapshot() if gate else None)
        if final or session:
            data.update(final or runtime(session))
        item = controls.recordings.active
        data["recording"] = (pick(item.summary(), "recording_id status samples first_frame_ms dropped_frames "
                                  "queue_bytes lost_events active") if item and item.session.session_id == sid else None)
        report = controls.incidents.query(session_id=sid, limit=min(20, limit))
        data["incident_count"] = report["total"]
        data["incidents"] = [pick(row, "incident_id event_seq t_ms status rule_id node_id reason recording_id "
                                  "evidence frame_id source_revision") for row in report["incidents"]]
        service = controls.performance
        data.update(statistics_enabled=service.enabled, metrics=None, slow_nodes=[])
        if service.enabled and any(key == sid for key, _, _ in service.available()):
            try:
                metrics = service.status(sid, window_ms)
                slow = service.report(sid, window_ms, limit=min(limit, 20))
            except ValueError:
                return data  # Rotation during the read. Never substitute another run.
            data["metrics"] = pick(metrics, "window_ms sample_ms retained truncated elapsed_ms fps "
                                   "frame_reuses recognition_hz unique_frames")
            data["slow_nodes"] = [pick(r, "node_id node_type role calls errors avg_ms p95_ms max_ms total_ms "
                                       "slowest_invocation_id") for r in slow["items"]]
        return data
