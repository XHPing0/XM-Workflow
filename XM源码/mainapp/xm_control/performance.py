"""Bounded, session-scoped runtime measurements shared by Qt and MCP."""
from collections import defaultdict, deque, OrderedDict
from math import ceil, isfinite
import os
from threading import Lock
import time

STAGES = ("queue_ms", "capture_ms", "crop_ms", "inference_ms", "recognition_ms", "action_ms", "wait_ms")
SORT_KEYS = ("p95_ms", "total_ms", "max_ms", "calls", "error_rate")
END = {"COMPLETED", "FAILED", "STOPPED"}


def statistics(values):
    data = sorted(v for v in values if type(v) in (int, float) and isfinite(v) and v >= 0)
    n = len(data)
    return {"samples": n, "avg_ms": round(sum(data)/n, 4) if n else None,
            "p50_ms": round(data[ceil(.5*n)-1], 4) if n else None,
            "p95_ms": round(data[ceil(.95*n)-1], 4) if n else None,
            "max_ms": round(data[-1], 4) if n else None,
            "total_ms": round(sum(data), 4) if n else None}


def summarize(key, samples):
    route, node, kind, role = key
    good = [s for s in samples if not (s["error"] or s.get("skipped") or s.get("cancelled"))]
    decided = [s for s in good if type(s.get("matched")) is bool]
    errors = sum(s["error"] for s in samples)
    stages = {stage: statistics(s.get(stage) for s in good) for stage in STAGES
              if any(s.get(stage) is not None for s in good)}
    return {"path": route, "node_id": node, "node_type": kind, "role": role, "calls": len(samples),
            **statistics(s.get("duration_ms") for s in good), "decidable": len(decided),
            "hit_rate": sum(s["matched"] for s in decided)/len(decided) if decided else None,
            "errors": errors, "error_rate": errors/len(samples), "stages": stages,
            "slowest_invocation_id": max(good, key=lambda s: s.get("duration_ms") or 0).get("invocation_id") if good else None,
            "slowest_queue_invocation_id": max((r for r in good if r.get("queue_ms") is not None),
                key=lambda s:s["queue_ms"],default={}).get("invocation_id")}


def process_rss():
    try:
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("rss", ctypes.c_size_t), ("rest", ctypes.c_size_t * 6)]
        counters = Counters()
        counters.size = ctypes.sizeof(counters)
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), counters.size):
            return counters.rss
    except (AttributeError, OSError):
        pass
    return None


class Performance:
    """A bounded ring per run. Only scalar insertion on worker threads."""
    def __init__(self, capacity=8192, sessions=12):
        self.lock = Lock()
        self.capacity, self.sessions = capacity, sessions
        self.runs = OrderedDict()
        self.cpu = None
        self.cpu_at = time.monotonic(), time.process_time()
        self.enabled = True

    def observe(self, event):
        if not self.enabled or not event.session_id or event.kind not in (
                "node_started", "node_finished", "node_failed", "condition_evaluated", "state", "frame"):
            return
        d = event.details
        stamp = time.monotonic()
        sample = None
        if event.kind not in ("state", "node_started"):
            sample = {k: d[k] for k in (*STAGES, "duration_ms", "matched", "skipped", "cancelled", "frame_id",
                                       "stream_id", "role", "node_type", "call_path", "dropped", "generation",
                                       "cache_hit", "inference_hit", "captured_ms", "width", "height", "dpi",
                                       "age_ms", "source", "coord_space") if k in d}
            sample.update(node_id=str(event.node_id), invocation_id=event.invocation_id, at=stamp,
                          frame_only=event.kind == "frame", error=bool(event.kind == "node_failed" or
                          d.get("error") or d.get("status") in ("error", "unavailable")))
            if "/" in sample["node_id"] and not sample.get("call_path"):
                sample["call_path"] = sample["node_id"].rpartition("/")[0]
        with self.lock:
            sid = event.session_id
            if sid not in self.runs:
                if len(self.runs) >= self.sessions:
                    expired = next((k for k,v in self.runs.items() if v["state"] in END), next(iter(self.runs)))
                    del self.runs[expired]
                self.runs[sid] = dict(name=event.script_name, session_id=sid, start=stamp, end=None, state=event.state,
                                      rows=deque(maxlen=self.capacity), dropped=0, active=set())
            run = self.runs[sid]
            run["state"] = event.state
            if event.kind == "state" and event.state in END:
                run["end"] = stamp
                run["active"].clear()
            if event.kind == "node_started":
                run["active"].add(event.invocation_id)
            if sample is not None:
                if not sample["frame_only"]:
                    run["active"].discard(event.invocation_id)
                run["dropped"] += int(len(run["rows"]) == self.capacity)
                run["rows"].append(sample)

    def available(self):
        with self.lock:
            return [(k, v["name"], v["state"]) for k, v in reversed(self.runs.items())]

    def snapshot(self, session_id, window_ms, *, bounds=False):
        if type(window_ms) is not int or not 0 <= window_ms <= 86400000:
            raise ValueError("window_ms 应为 0（本次运行）或 1 到 86400000 毫秒。")
        with self.lock:
            if session_id not in self.runs:
                raise ValueError("未找到性能记录，会话不存在、已淘汰或未启用监控。")
            run = self.runs[session_id]
            end = run["end"] or time.monotonic()
            start = max(run["start"], end-window_ms/1000) if window_ms else run["start"]
            rows = tuple(run["rows"])
            truncated = bool(run["dropped"] and rows and start <= rows[0]["at"])
            meta = {k:run[k] for k in ("session_id","name","state","dropped")}
            if bounds:
                meta["start"],meta["end"] = start,end
            meta.update(active_invocations=len(run["active"]), truncated=truncated, capacity=self.capacity,
                        window_ms=window_ms, elapsed_ms=round((end-run["start"])*1000, 3))
        return meta, [s for s in rows if s["at"] >= start], end-start

    def status(self, session_id, window_ms=10000):
        return self.describe(*self.snapshot(session_id, window_ms))

    def describe(self, meta, rows, seconds):
        now, cpu = time.monotonic(), time.process_time()
        with self.lock:
            delta = now-self.cpu_at[0]
            if delta >= .2:
                self.cpu = round(100 * (cpu-self.cpu_at[1]) / (delta*(os.cpu_count() or 1)), 2)
                self.cpu_at = now, cpu
            percent = self.cpu
        frames = {(s.get("stream_id"), s["frame_id"]) for s in rows if s.get("frame_id") is not None}
        completed = sum(1 for s in rows if not s["frame_only"] and s.get("recognition_ms") is not None)
        samples = [s for s in rows if s["frame_only"]]
        last = samples[-1] if samples else {}
        return {**meta, "unique_frames": len(frames), "fps": round(len(frames)/seconds, 2) if frames and seconds else None,
                "latest_frame": {k: last[k] for k in ("stream_id", "frame_id", "generation", "source",
                    "captured_ms", "width", "height", "dpi", "cache_hit", "coord_space") if k in last} or None,
                "latest_frame_age_ms": (round((now-last["at"])*1000 + last["age_ms"], 3)
                                        if "age_ms" in last else None),
                "frame_reuses": sum(bool(s.get("cache_hit")) for s in samples),
                "recognition_hz": round(completed/seconds, 2) if seconds else None,
                "process_cpu_pct": percent, "rss_bytes": process_rss(), "gpu_pct": None,
                "gpu_note": "未启用 GPU 计数器", "retained": len(rows),
                "sample_ms": round(seconds*1000, 3)}

    def report(self, session_id, window_ms=0, node_id=None, sort_by="p95_ms", cursor=0, limit=50):
        if sort_by not in SORT_KEYS or type(cursor) is not int or cursor < 0 or type(limit) is not int or not 1 <= limit <= 200:
            raise ValueError("请检查指标名、非负游标与分页大小（1 至 200）。")
        meta, rows, _ = self.snapshot(session_id, window_ms)
        return self.aggregate(meta,rows,node_id,sort_by,cursor,limit)

    @staticmethod
    def aggregate(meta,rows,node_id=None,sort_by="p95_ms",cursor=0,limit=200):
        groups = defaultdict(list)
        for s in rows:
            if s["frame_only"] or (node_id is not None and str(node_id) != s["node_id"]):
                continue
            key = (s.get("call_path", ""), s["node_id"], s.get("node_type", ""), s.get("role", "flow"))
            groups[key].append(s)
        result = [summarize(k, v) for k, v in groups.items()]
        result.sort(key=lambda r: (r[sort_by] is None, -(r[sort_by] or 0), r["node_id"], r["role"]))
        more = cursor + limit < len(result)
        return {**meta, "unit": "ms", "sort_by": sort_by, "total": len(result),
                "items": result[cursor:cursor+limit], "has_more": more,
                "next_cursor": cursor+limit if more else None}
