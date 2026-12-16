"""Bounded engine telemetry shared by live execution and isolated simulation."""
from collections import Counter, deque
from collections.abc import Mapping
import math
from threading import Lock


# Do not serialize input text, pixels, model output buffers or raw command parameters.
_FIELDS = frozenset("""
    skipped matched input_port elapsed_ms milliseconds actual_wait_ms used_fallback fallback_reason
    cancelled source_node source_port target_node target_port terminated_by loop_key count duration
    skipped_by_group_condition skipped_by_parameter_source skipped_by_loop_deadline warning
    absorbed_loop simulated action_kind action_count index iteration status
    role node_type queue_ms duration_ms recognition_ms capture_ms crop_ms inference_ms
    code severity primary secondary suppressed member_index advice source_revision
    action_ms wait_ms stream_id frame_id captured_ms frame_age_ms method result stage
    direction dx dy displacement_px confirmed score threshold age_ms cache_hit inference_hit
    source generation width height dpi coord_space dip_to_px operator hits progress reason
    effective negated output_port held_ms ocr_length first_frame_id change_ratio changed mode
    scene_id branch_id revision priority retry_count trigger_id phase observed_ms next_allowed_ms streak
    rule_id incident_id event_seq action recovery_result attempts effective_ms verification pending_action frame_origin hard_deadline
    call_id parent_session_id child_session_id workflow_id workflow_revision workflow_name node_path
    started_ms remaining_ms attempt stubbed child_state verified key value previous advanced checkpoint_id progress_seq
""".split())


def _safe_fields(raw):
    fields = {}
    for key in _FIELDS & raw.keys():
        v = raw[key]
        if isinstance(v, str):
            fields[key] = v[:256]
        elif v is None or type(v) in (int, bool) or (type(v) is float and math.isfinite(v)):
            fields[key] = v
    return fields


def _details(raw):
    fields = _safe_fields(raw)
    if isinstance(raw.get("rules"),(tuple,list)):
        fields["rules"] = [x[:80] for x in raw["rules"][:32] if isinstance(x,str)]
    if isinstance(raw.get("call_stack"),(list,tuple)):
        fields["call_stack"] = [str(k)[:64] for k in raw["call_stack"][:9]]
    if "scene_id" in fields:
        for key,size in (("point",2),("box",4)):
            value = raw.get(key)
            if isinstance(value,(tuple,list)) and len(value)==size and all(type(v) is int for v in value):
                fields[key] = list(value)
    if isinstance(raw.get("candidates"),(tuple,list)):
        fields["candidates"] = [_safe_fields(c) for c in raw["candidates"][:32] if isinstance(c,Mapping)]
    members = raw.get("members")
    if isinstance(members, (list, tuple)):
        fields["members"] = [{**_safe_fields(m), **_safe_fields(m.get("details", {}))}
                             for m in members[:32] if isinstance(m, Mapping) and isinstance(m.get("details", {}), Mapping)]
    return fields


class Trace:
    def __init__(self, capacity=4096):
        self.lock = Lock()
        self.events = deque(maxlen=capacity)
        self.cursor = 0

    def observe(self, event, recording_id=None):
        if not event.script_name:
            return
        item = {"name": event.script_name, "session_id": event.session_id, "kind": event.kind,
                "state": event.state, "node_id": event.node_id, "card_id": event.card_id,
                "time": event.timestamp, "message": str(event.message or "")[:768],
                "seq": event.seq, "t_ms": event.t_ms, "invocation_id": event.invocation_id,
                "recording_id": recording_id, "details": _details(event.details)}
        with self.lock:
            self.cursor += 1
            self.events.append({"cursor": self.cursor, **item})
        return item

    def select(self, name, session_id="", after=0):
        with self.lock:
            cursor = self.cursor
            dropped = cursor - len(self.events)
            rows = [e for e in self.events if e["cursor"] > after and e["name"] == name
                    and (not session_id or e["session_id"] == session_id)]
        return rows, cursor, dropped

    def page(self, name, session_id="", after=0, limit=100, kind="", node_id=""):
        if not 1 <= limit <= 200 or after < 0:
            raise ValueError("limit 应为 1 至 200，after 应为非负整数。")
        rows, cursor, dropped = self.select(name, session_id, after)
        matches = [r for r in rows if (not kind or r["kind"] == kind)
                   and (not node_id or str(r["node_id"]) == node_id)]
        more = len(matches) > limit
        rows = matches[:limit]
        return {"name": name, "session_id": session_id, "events": rows, "has_more": more,
                "next_cursor": rows[-1]["cursor"] if more else cursor, "truncated": after < dropped,
                "cursor_reset": after > cursor, "capacity": self.events.maxlen}

    def report(self, name, session_id=""):
        rows, cursor, dropped = self.select(name, session_id)
        if not session_id:
            session_id = next((r["session_id"] for r in reversed(rows) if r["session_id"]), "")
            rows = [e for e in rows if e["session_id"] == session_id]
        if not rows or not session_id:
            raise ValueError("本次编辑器会话没有匹配的运行记录，请先查询日志或运行工作流。")
        nodes = {}
        branches = Counter()
        errors = []
        state = rows[0]["state"]
        for row in rows:
            node, kind, d = row["node_id"], row["kind"], row["details"]
            if kind in ("error", "warning"):
                errors.append({k: row[k] for k in ("kind", "node_id", "card_id", "message")})
            if kind in ("state", "error"):
                state = row["state"]
            if kind == "edge_traversed":
                branches[(d.get("source_node"), d.get("source_port"), d.get("target_node"), d.get("target_port"))] += 1
            if node is None:
                continue
            info = nodes.setdefault(str(node), {"card_id": row["card_id"], "started": 0, "visits": 0,
                                                 "skipped": 0, "elapsed_ms": 0, "hits": 0, "misses": 0,
                                                 "fallbacks": 0, "last": {}})
            if kind == "node_started":
                info["started"] += 1
            elif kind == "node_elapsed":
                info["elapsed_ms"] += int(d.get("elapsed_ms") or 0)
            elif kind == "node_finished":
                if d.get("skipped") or d.get("cancelled"):
                    info["skipped"] += 1
                    continue
                info["visits"] += 1
                info["last"] = d
                info["hits"] += d.get("matched") is True
                info["misses"] += d.get("matched") is False
                info["fallbacks"] += bool(d.get("used_fallback"))
        return {"name": name, "session_id": session_id, "state": state, "cursor": cursor,
                "truncated": bool(dropped and rows[0]["state"] != "VALIDATING"),
                "duration_ms": max(0, round(1000 * (rows[-1]["time"] - rows[0]["time"]))),
                "nodes": nodes, "errors": errors[-25:],
                "branches": [{"from": a, "port": port, "to": b, "input": target, "count": count}
                             for (a, port, b, target), count in branches.items()]}
