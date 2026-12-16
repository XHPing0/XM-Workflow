"""Video and event recording. Capture, encoding and persistence never run on the Qt thread."""
from __future__ import annotations

from collections import deque
from hashlib import sha256
import json
from secrets import token_hex
import sqlite3
from threading import Condition, Event, Thread
import time

from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QPainter

from mainapp.script_engine import telemetry
from mainapp.script_engine.framehub import Unavailable
from .history import Archive, HistoryError, public
from .trace import _details

RAW_BUDGET = 128 * 1024**2
MAX_JOBS = 1024


def workflow_snapshot(session):
    """Retain structure, identifiers, numerical thresholds and hashes. Omit text inputs and paths."""
    if not session.plan:
        return {"nodes": [], "edges": []}
    from mainapp.script_engine.dependencies import traverse
    nodes,edges,revisions = [],[],{}
    for path,plan in [("",session.plan),*((p+"/",sub) for p,sub in traverse(session.plan))]:
        revisions[path] = getattr(plan,"revision","")
        for node in plan.nodes.values():
            params = json.dumps(dict(node.params),ensure_ascii=False,sort_keys=True,default=str).encode()
            visible = {k:v for k,v in node.params.items()
                       if (type(v) in (int,float,bool) and k not in ("按键","文本","键码")) or
                       k in ("识别模式","识图模式","识别范围","判定方向","侦测类型","operator") and
                       isinstance(v,str) and len(v)<=128}
            nodes.append(dict(id=path+str(node.node_id),type=node.node_type,card_id=node.card_id,params=visible,
                              params_sha256=sha256(params).hexdigest()))
        edges.extend(dict(start=path+str(node),port=port,end=path+str(to),target=name)
                     for (node,port),destinations in plan.control_out.items() for to,name in destinations)
    return dict(nodes=nodes,edges=edges,revisions=revisions)


def encode(image, roi, settings, evidence=False):
    """Mask before encoding. Never store unmasked evidence overlapping a redaction."""
    if image.isNull():
        raise ValueError("无效画面")
    rect = QRect(*roi)
    if not QRect(*settings["region"]).contains(rect):
        return None, "outside_region"
    masked = [QRect(*mask).intersected(rect) for mask in settings["redactions"]]
    masked = [mask for mask in masked if not mask.isEmpty()]
    if masked and evidence:
        return None, "redacted"
    if masked:
        image = image.copy()
        painter = QPainter(image)
        try:
            for mask in masked:
                painter.fillRect(mask.translated(-rect.x(), -rect.y()), Qt.black)
        finally:
            painter.end()
    out = QBuffer()
    out.open(QIODevice.WriteOnly)
    # PNG's compression level affects file size and CPU use, never pixel values.
    png=evidence or settings.get("lossless",False)
    if not image.save(out, "PNG" if png else "JPEG", 90 if png else settings["quality"]):
        raise ValueError("编码失败")
    return bytes(out.data()), "masked" if masked else "retained"


def describe(event):
    details = _details(event.details)
    for key in ("roi", "input_size", "origin", "box", "point", "click_point", "target_rect"):
        val = event.details.get(key)
        if isinstance(val, (list, tuple)) and len(val) in (2, 4) and all(type(n) is int for n in val):
            details[key] = list(val)
    center = event.details.get("matched_result_center")
    if center is not None and hasattr(center, "x") and hasattr(center, "y"):
        details["point"] = [int(center.x), int(center.y)]
    kind = event.kind
    track = ("recognition" if kind.startswith(("stability.","scene.")) or kind in
             ("frame", "recognition.end", "condition_evaluated", "combination.sample")
             else "action" if kind.startswith("action.") else "trigger" if kind.startswith("trigger.")
             else "performance" if kind == "node_timing" else "workflow")
    return dict(kind=kind,track=track,node_id=event.node_id or event.details.get("node_id"),seq=event.seq,t_ms=event.t_ms,
                **({"incident_id":details["incident_id"]} if details.get("incident_id") else {}),
                invocation_id=event.invocation_id, stream_id=details.get("stream_id"),
                frame_id=details.get("frame_id"), details=details)


class Recorder:
    def __init__(self, library, session, source, settings, revision=None, owner="local"):
        self.library, self.session, self.source, self.settings = library, session, source, settings
        self.owner = owner
        self.key = token_hex(16)
        self.epoch = session.clock.start
        self.start_ms = self.now()
        self.snapshot = workflow_snapshot(session)
        revision = revision or getattr(session.plan,"revision","") or sha256(json.dumps(self.snapshot, sort_keys=True).encode()).hexdigest()
        self.info = dict(recording_id=self.key, session_id=session.session_id, schema_version=1,
                         created_at=time.time(), source_revision=revision, settings=settings,
                         mode=settings["mode"], start_ms=self.start_ms, end_ms=self.start_ms,
                         capture_start_ms=self.start_ms, name=session.plan.script_name if session.plan else "本地示范",
                         target_size=list(source.rect[2:]), dpi=source.dpi, status="recording", frames=0,
                         incidents=0, dropped_frames=0, protected=False, truncated=False,
                         redacted=bool(settings["redactions"]), audio=False)
        self.lock = Condition()
        self.stopped, self.done, self.ready = Event(), Event(), Event()
        self.queue = deque()
        self.pending_bytes = self.dropped = self.lost_events = self.samples = 0
        self.first_frame_ms = None
        self.save_tail = settings["mode"] != "incident"
        self.reason, self.end_ms = "", self.start_ms
        self.audio_active, self.audio_thread = False, None
        self.writer = Thread(target=self._write, name="xm-record-writer", daemon=True)
        self.reader = Thread(target=self._read, name="xm-record-reader", daemon=True)

    def now(self):
        return round((time.perf_counter_ns() - self.epoch)/1e6, 3)

    def summary(self):
        with self.lock:
            return {**public(self.info), "dropped_frames": self.dropped, "lost_events": self.lost_events,
                    "queue_bytes": self.pending_bytes, "active": not self.done.is_set(),
                    "samples": self.samples, "first_frame_ms": self.first_frame_ms,
                    "microphone": self.audio_active, "audio_error": self.info.get("audio_error")}

    def start(self, *, capture=True):
        self.writer.start()
        if capture:
            self.reader.start()
            if self.owner == "local" and self.settings.get("microphone") is True:
                from .narration import record
                self.audio_thread = Thread(target=record, args=(self,), name="xm-local-narration", daemon=True)
                self.audio_thread.start()
        return self.key

    def enqueue(self, row, image=None):
        size = len(image) if isinstance(image,bytes) else image.sizeInBytes() if image is not None else 0
        with self.lock:
            if self.stopped.is_set():
                return False
            if size and (self.pending_bytes+size > RAW_BUDGET or len(self.queue) >= MAX_JOBS-64):
                if row["track"] == "video":
                    self._gap(row["t_ms"], "queue_full")
                    return False
                if row["track"] == "audio":
                    self.lost_events += 1
                    self.info["audio_error"] = "audio_overload"
                    return False
                image, size = None, 0
                row["evidence"] = "queue_full"
            if len(self.queue) >= MAX_JOBS:
                if row["track"] != "incident":
                    self.lost_events += 1
                    return False
                _, _, removed = self.queue.popleft()
                self.pending_bytes -= removed
                self.lost_events += 1
            self.pending_bytes += size
            self.queue.append((row, image, size))
            self.lock.notify()
            return True

    def _gap(self, stamp, reason, count=1):
        with self.lock:
            if self.stopped.is_set():
                return
            self.dropped += count
            if self.queue and self.queue[-1][0]["track"] == "gap":
                prior = self.queue[-1][0]
                prior.update(count=prior["count"]+count, end_ms=stamp)
            else:
                self.enqueue(dict(track="gap", t_ms=stamp, end_ms=stamp, kind=reason, count=count))

    def mark(self, reason="manual", when=None, incident_id=None):
        key = incident_id or token_hex(12)
        seq, stamp = self.session.clock.stamp()
        row = dict(t_ms=stamp if when is None else when, seq=seq, incident_id=key, track="incident", kind=reason)
        return key if self.enqueue(row) else None

    def gesture(self, step, offset):
        if self.stopped.is_set():
            return
        seq, _ = self.session.clock.stamp()
        data = {**step, "start": step["start"]+offset, "end": step["end"]+offset}
        if "path" in step:
            data["path"] = [[t+offset, xy] for t, xy in step["path"]]
        key = "key" in data
        if not key:
            region = QRect(*self.settings["region"])
            masks = [QRect(*r) for r in self.settings["redactions"]]
            points = [data[k] for k in ("point", "end_point") if k in data]
            points.extend(p for _, p in data.get("path", []))
            if any(not region.contains(*p) or any(mask.contains(*p) for mask in masks) for p in points):
                return
        kind = "key" if key else "move" if data.get("move") else "drag" if data.get("path") else "click"
        self.enqueue(dict(t_ms=data["start"], end_ms=data["end"], seq=seq, track="keyboard" if key else "mouse",
                          kind=kind, gesture=data, details={"point": data.get("point")}))

    def observe(self, event):
        if event.session_id != self.session.session_id or self.stopped.is_set() or event.t_ms is None:
            return
        row = describe(event)
        evidence = None
        if event.kind == "frame":
            scope = telemetry.active.get()
            frame = getattr(scope, "snapshot", None)
            row["evidence"] = "disabled"
            if self.settings["keep_evidence"]:
                row["evidence"] = "wrong_source"
                if (frame is not None and frame.descriptor.key == self.source.key and frame.captured_ms >= self.start_ms and
                        frame.descriptor.signature == self.source.signature and
                        frame.descriptor.rect == self.source.rect and frame.descriptor.dpi == self.source.dpi
                        and frame.stream_id == row["stream_id"] and frame.frame_id == row["frame_id"]):
                    row["roi"] = list(scope.roi)
                    evidence = getattr(scope, "recognition_input", None)
                    if evidence is None:
                        evidence = frame.crop(scope.roi)
        if row["track"] == "action" and row["details"].get("click_point"):
            x, y = row["details"]["click_point"]
            left, top, w, h = self.source.rect
            if left <= x < left+w and top <= y < top+h:
                row["details"].update(click_point=[x-left, y-top], coord_space="client")
            else:
                row["details"].pop("click_point", None)
        self.enqueue(row, evidence)
        if event.kind in ("node_failed", "diagnostic.release", "watchdog.incident") or event.details.get("reason") == "timeout":
            self.mark(event.kind, when=event.t_ms, incident_id=event.details.get("incident_id"))
        if event.kind == "state" and event.state in ("STOPPING", "STOPPED", "FAILED", "COMPLETED"):
            self.stop(reason="" if event.state == "COMPLETED" else "failed" if event.state == "FAILED" else "stopped")

    def sample(self, frame):
        roi = self.settings["region"]
        row = dict(t_ms=frame.captured_ms, kind="sample", track="video", roi=roi, **frame.info())
        image = frame.crop(roi)
        with self.lock:
            accepted = self.enqueue(row, image)
            if accepted:
                self.samples += 1
                if self.first_frame_ms is None:
                    self.first_frame_ms = max(0, round(self.now()-self.start_ms, 3))
            return accepted

    def _read(self):
        self.ready.wait()
        if self.stopped.is_set():
            return
        step = 1000/self.settings["fps"]
        due, last = self.now(), None
        try:
            while not self.stopped.wait(max(0, due-self.now())/1000):
                start = self.now()
                missed = int((start-due)//step)
                if missed:
                    self._gap(due, "source_slow", missed)
                due += (missed+1)*step
                frame, _ = self.session.framehub.get(self.source, newer=last, max_age_ms=step)
                if self.stopped.is_set():
                    break
                if frame.captured_ms >= self.start_ms:
                    self.sample(frame)
                last = frame
        except (Unavailable, ValueError, OSError, RuntimeError):
            self.stop(reason="frame_unavailable")
        except Exception:
            self.stop(reason="capture_error")

    def stop(self, save_tail=None, *, reason=""):
        if save_tail is not None and type(save_tail) is not bool:
            raise HistoryError("INVALID_ARGUMENT", "save_tail 应为布尔值。")
        with self.lock:
            if not self.stopped.is_set():
                self.end_ms, self.reason = self.now(), reason
                if save_tail is not None:
                    self.save_tail = save_tail
                self.info["status"] = "finalizing"
                self.stopped.set()
                self.lock.notify_all()
        return self.summary()

    def _write(self):
        archive = None
        try:
            archive = Archive(self.library, self.info, self.snapshot)
            self.ready.set()
            while True:
                with self.lock:
                    self.lock.wait_for(lambda: self.queue or self.stopped.is_set())
                    if not self.queue:
                        break
                    row, image, size = self.queue.popleft()
                    self.pending_bytes -= size
                media = None
                if isinstance(image,bytes) and row["track"] == "audio":
                    media = image
                    self.info["audio"] = True
                elif image is not None:
                    evidence = row["track"] != "video"
                    media, state = encode(image, row["roi"], self.settings, evidence)
                    row["evidence" if evidence else "media"] = state
                archive.append(row, media)
            archive.finish(self.end_ms, self.save_tail, self.reason or ("event_overload" if self.lost_events else ""),
                           self.dropped)
        except Exception as exc:
            code = exc.data["code"] if isinstance(exc, HistoryError) else (
                "RESOURCE_LIMIT" if getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL else "storage_error")
            self.stop(reason=code)
            if archive and not archive.closed:
                try:
                    archive.db.rollback()
                    archive.finish(self.end_ms, self.save_tail, code, self.dropped)
                except Exception:
                    archive.close()
            self.info.update(status="partial" if self.info["frames"] else "failed", reason=code)
        finally:
            with self.lock:
                self.queue.clear()
                self.pending_bytes = 0
            if self.session.plan is None and self.reader.ident is not None:
                self.session.framehub.close()
            self.ready.set()
            self.done.set()
