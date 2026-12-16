"""Local overview projection. Only read committed, masked playback samples.

This reader has no capture or control API. It does not relax timeline._ready
for exports, evidence, external clients, or any other history consumer.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from hashlib import sha256
from bisect import bisect_left
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

MAX_POINTS = 3600
MAX_EVENTS = 4096


@dataclass
class Snapshot:
    data: dict
    key: str = ""
    start: float = 0
    end: float = 0
    frames: list = field(default_factory=list)
    events: list = field(default_factory=list)
    period: float = 0
    roi: tuple = ()
    truncated: bool = False

    def __post_init__(self):
        self.times = [p[0] for p in self.frames]

    def index(self, stamp):
        if not self.frames:
            return None
        i = bisect_left(self.times, stamp)
        if i == len(self.frames) or i and stamp-self.times[i-1] <= self.times[i]-stamp:
            i -= 1
        return i if abs(stamp - self.times[i]) <= max(self.period, 1) else None

    def image_at(self, stamp):
        i = self.index(stamp)
        return self.frames[i] if i is not None else None


def event_track(row):
    track = row.get("track")
    if track:
        return track
    kind = row["kind"]
    if kind.startswith("action."):
        return "action"
    if kind.startswith("watchdog.") or kind in ("node_failed","diagnostic.fallback","diagnostic.release"):
        return "incident"
    if kind.startswith(("recognition.", "scene.", "stability.")) or kind == "condition_evaluated":
        return "recognition"
    return "workflow"


def active_key(controls, sid):
    recording = controls.recordings.active
    if recording and recording.session.session_id == sid:
        return recording.key
    return ""


def load(controls, sid, name, previous=None, follow_manual=True):
    """Runs on a worker, no Qt widget reads. Never follow a different workflow."""
    recording = controls.recordings.active
    manual = recording and not recording.session.plan
    if not sid and follow_manual and manual and not recording.done.is_set():
        sid = recording.session.session_id
    if manual and sid == recording.session.session_id:
        data = dict(session_id=sid, name=recording.info["name"], recording=recording.summary(),
                    active=False, manual=True)
    else:
        sessions = controls.overview.available()
        if not sid and name and not any(item["name"] == name for item in sessions):
            return Snapshot(dict(sessions=sessions, active=False))
        data = controls.overview.read(controls, session_id=sid, name="" if sid else name, limit=100)
        sid = data.get("session_id")
    if not sid:
        return Snapshot(data)

    if not recording or recording.session.session_id != sid:
        events = [r for r in controls.trace.select(data["name"], sid)[0]
                  if r.get("t_ms") is not None and r["kind"] != "frame"]
        events.sort(key=lambda r: r["t_ms"])
        return Snapshot(data, start=events[0]["t_ms"] if events else 0,
                        end=events[-1]["t_ms"] if events else 0, events=events)

    # Pinned sessions may only read their own current recording. Never probe
    # the file system for older videos. Those require explicit local selection.
    library, key = recording.library, recording.key
    if not recording.ready.is_set():
        return Snapshot(data)
    with library.open(key) as (db, info):
        if info.get("session_id") != sid:
            raise ValueError("录制与会话不匹配")
        # A file can be trimmed while a ring recorder runs. Rows are reopened
        # by immutable identity when decoding. Never keep a read transaction
        # across paints, decoding or sampling.
        tag = (key, info["end_ms"], info["frames"], info["status"])
        if previous is not None and getattr(previous, "tag", None) == tag:
            # Share only immutable lists. data must reflect running controls.
            result = Snapshot(data, key, previous.start, previous.end, previous.frames,
                              previous.events, previous.period, previous.roi, previous.truncated)
            result.tag = tag
            return result
        points = db.execute("select t,id,stream,frame from events where track='video' "
                            "order by t desc limit ?", (MAX_POINTS+1,)).fetchall()
        clipped = len(points) > MAX_POINTS
        points = list(reversed(points[:MAX_POINTS]))
        start = points[0][0] if points else info["start_ms"]
        end = max(info["end_ms"], points[-1][0] if points else start)
        rows = db.execute("select data from events where t>=? and t<=? and "
                          "track not in ('video','audio','transcript','performance') and kind!='frame' "
                          "order by t desc,id desc limit ?", (start, end, MAX_EVENTS+1)).fetchall()
        settings = info["settings"]
    events = [json.loads(r[0]) for r in reversed(rows[:MAX_EVENTS])]
    result = Snapshot(data, key, start, end, points, events, 1000 / max(1, settings["fps"]),
                      tuple(settings["region"]), clipped or len(rows) > MAX_EVENTS)
    result.tag = tag
    return result


def decode(library, key, sid, point, small=False):
    """Release the SQLite reader before hashing, JPEG decode and scaling."""
    timestamp, rowid, stream, frame = point
    with library.open(key) as (db, info):
        if info["session_id"] != sid:
            raise ValueError("录制与会话不匹配")
        pair = db.execute("select media,digest from events where id=? and t=? and track='video' "
                          "and stream is ? and frame is ?", (rowid, timestamp, stream, frame)).fetchone()
    if not pair or not pair[0] or sha256(pair[0]).hexdigest() != pair[1]:
        return QImage()
    image = QImage.fromData(pair[0])
    if image.isNull() or image.width() * image.height() > 32_000_000:
        return QImage()
    if small:
        return image.scaled(132, 70, Qt.KeepAspectRatio, Qt.FastTransformation)
    image.setText("xm_encoding","png" if pair[0].startswith(b"\x89PNG") else "jpeg")
    return image
