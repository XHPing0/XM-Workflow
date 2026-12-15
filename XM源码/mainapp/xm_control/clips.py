"""Build a self-contained, time-bounded .xmr clip with no live input or external uploads."""
from __future__ import annotations

from hashlib import file_digest, sha256
import json
import time
from secrets import token_hex
from threading import Event

from .history import Archive, HistoryError, Library
from .timeline import _range, _ready


def export_clip(library, recording_id, start_ms, end_ms, *, include_events=True, include_evidence=False,
                cancel=None, authorized=lambda: True, narration=False):
    cancel = cancel or Event()

    def check():
        if cancel.is_set():
            raise HistoryError("CANCELLED", "导出已取消。")
        if not authorized():
            raise HistoryError("PERMISSION_DENIED", "导出授权已撤回。")

    check()
    if not include_events and include_evidence:
        raise HistoryError("INVALID_ARGUMENT", "证据需保留对应事件。")
    if type(include_events) is not bool or type(include_evidence) is not bool:
        raise HistoryError("INVALID_ARGUMENT", "请使用布尔值选择导出内容。")
    with library.lock:
        if recording_id in library.busy:
            raise HistoryError("REVISION_CONFLICT", "录制正在写入或导出。")
        src = library.path(recording_id)
        library.busy.add(recording_id)
    key = token_hex(16)
    stage = src.parent / (".clip-" + key)
    dest = stage / (key + ".xmr")
    archive, created = None, False
    try:
        with library.open(recording_id) as (db, info):
            _ready(info)
            start, end = _range(start_ms, end_ms, info, export=True)
            free = library.allowance(key, info["settings"]["quota_bytes"], False)
            meta = dict(info, recording_id=key, source_recording_id=recording_id, is_export=True,
                        created_at=time.time(), capture_start_ms=start, start_ms=start, end_ms=start,
                        status="finalizing", protected=True,
                        frames=0, dropped_frames=0, incidents=0, audio=False, has_transcript=False,
                        settings={**info["settings"], "mode": "manual", "quota_bytes": free, "auto_clean": False,
                                  "keep_evidence": include_evidence}, mode="manual", reason="", bytes=0)
            workflow = {}
            if include_events:
                item = db.execute("select data from meta where name='workflow'").fetchone()
                if item:
                    workflow = json.loads(item[0])
            stage.mkdir()
            created = True
            archive = Archive(Library(stage), meta, workflow)
            lost = 0
            for raw, data, digest in db.execute("select data,media,digest from events "
                    "where t>=? and t<? order by t,seq,id", (start, end)):
                check()
                row = json.loads(raw)
                if not start <= row["t_ms"] < end:
                    raise HistoryError("FRAME_UNAVAILABLE", "时间索引损坏。")
                track = row["track"]
                if track in ("audio", "transcript"):
                    if not narration or row.get("end_ms", end+1) > end:
                        continue
                    if track == "transcript":
                        meta["has_transcript"] = True
                if not include_events and track not in ("video", "gap"):
                    continue
                if track == "gap":
                    lost += row.get("count", 1)
                if "end_ms" in row:
                    row["end_ms"] = min(end, row["end_ms"])
                if track == "mouse" and row.get("gesture"):
                    step = row["gesture"]
                    if step.get("start", start) < start or step.get("end", end-1) >= end:
                        continue
                if track not in ("video","audio") and not include_evidence:
                    data = None
                    if "evidence" in row:
                        row["evidence"] = "excluded"
                capture = row.get("captured_ms", row.get("details", {}).get("captured_ms", row["t_ms"]))
                if data and not start <= capture < end:
                    if track == "video":
                        continue
                    data = None
                    row["evidence"] = "outside_clip"
                if data and sha256(data).hexdigest() != digest:
                    lost += 1
                    data = None
                    if track == "video":
                        row = dict(track="gap", t_ms=row["t_ms"], count=1, kind="corrupt_media")
                    else:
                        row["evidence"] = "corrupt_media"
                archive.append(row, data)
            archive.finish(end, True, "source_partial" if info["status"] != "ready" else "", lost)
        check()
        with dest.open("rb") as handle:
            digest = file_digest(handle, "sha256").hexdigest()
        with library.lock:
            check()
            path = library.path(key, new=True)
            # Same volume, generated path, no replacement of an existing clip.
            dest.rename(path)
        return dict(export_id=key, recording_id=recording_id, status="ready", sha256=digest,
                    frames=meta["frames"], bytes=path.stat().st_size, start_ms=start, end_ms=end,
                    dropped_frames=lost, partial=meta["status"] != "ready", redacted=info.get("redacted", False))
    finally:
        if archive:
            archive.close()
        with library.lock:
            library.busy.discard(recording_id)
        if created:
            for suffix in ("", "-journal", "-wal", "-shm"):
                dest.with_name(dest.name+suffix).unlink(missing_ok=True)
            stage.rmdir()
