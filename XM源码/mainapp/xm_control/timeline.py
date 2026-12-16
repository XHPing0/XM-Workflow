"""Read-only history access. Imports no action service, engine executor or live window capture."""
from __future__ import annotations

from hashlib import sha256
import json
import math
import sqlite3

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen

from .history import HistoryError, public


def _missing(reason, **details):
    raise HistoryError("FRAME_UNAVAILABLE", "指定的原始画面不可用。", "请在时间线查看缺口或另选普通回放帧",
                       reason=reason, **details)


def _range(start_ms, end_ms, info, *, export=False):
    start = start_ms if start_ms is not None else 0
    end = end_ms if end_ms is not None else math.floor(info["end_ms"])+1
    if (not all(type(v) in (float, int) and math.isfinite(v) for v in (start, end)) or
            start < 0 or end <= start or
            export and (start < math.floor(info["start_ms"]) or end > math.ceil(info["end_ms"])+1)):
        raise HistoryError("INVALID_ARGUMENT", "请指定记录范围内非空的左闭右开时间区间。")
    return start, end


def _ready(info):
    if info["status"] in ("recording", "finalizing"):
        raise HistoryError("REVISION_CONFLICT", "正在写入或封存。", "请等待录制完成", retryable=True)


def _entry(raw, detailed):
    data = json.loads(raw)
    keys = ("seq", "track", "kind", "t_ms", "node_id", "invocation_id", "stream_id", "frame_id",
            "captured_ms", "generation", "incident_id", "count", "end_ms", "evidence", "media")
    row = {k: data[k] for k in keys if k in data}
    details = data.get("details", {})
    if detailed:
        for k in ("roi", "origin", "dpi", "width", "height", "label", "input_size", "subtitles", "gesture"):
            if k in data:
                row[k] = data[k]
        row["details"] = details
    else:
        row["details"] = {k: details[k] for k in ("matched", "status", "result", "duration_ms", "node_type",
                                               "skipped","reason","role","output_port","incident_id","rule_id","rules",
                                               "phase","trigger_id","checkpoint_id","call_id","call_stack","frame_origin",
                                               "code","severity","advice","stage","primary","secondary","suppressed","member_index",
                                               "recovery_result","attempts","action","event_seq") if k in details}
    return row


def timeline(library, recording_id, *, start_ms=None, end_ms=None, node_id=None, invocation_id=None,
             kinds=None, tracks=None, cursor=0, limit=50, detailed=False):
    if not (type(cursor) is int and cursor >= 0 and type(limit) is int and 1 <= limit <= 200):
        raise HistoryError("INVALID_ARGUMENT", "游标应为非负整数，每页 1 到 200 条。")
    with library.open(recording_id) as (db, info):
        _ready(info)
        start, end = _range(start_ms, end_ms, info)
        where, params = ["t>=?", "t<?"], [start, end]
        for field, value in (("node", node_id), ("invocation", invocation_id)):
            if value is not None:
                where.append(field + "=?")
                params.append(str(value))
        for field, choices in (("kind", kinds), ("track", tracks)):
            if choices:
                if (not isinstance(choices, list) or len(choices) > 64 or
                        any(not isinstance(k, str) or len(k) > 80 for k in choices)):
                    raise HistoryError("INVALID_ARGUMENT", "过滤条件应为最多 64 个短名称。")
                where.append(field+" in ("+",".join(["?"]*len(choices))+")")
                params.extend(choices)
        query = ("select id,data from events where " + " and ".join(where)
                 + " order by t,seq,id limit ? offset ?")
        rows = [dict(row_id=i, **_entry(raw, detailed)) for i, raw in
                db.execute(query, (*params, limit+1, cursor))]
        return {**public(info), "events": rows[:limit], "next_cursor": cursor+limit if len(rows)>limit else None,
                "interval": [start, end], "detailed": detailed}


def _select(db, source, event_seq, frame_id, stream_id, t_ms):
    evidence = source == "evidence"
    if (source not in ("playback", "evidence") or (frame_id is None) != (stream_id is None) or
            sum(v is not None for v in (event_seq, frame_id, t_ms)) != 1):
        raise HistoryError("INVALID_ARGUMENT", "仅可指定事件编号、流与帧号或时间点中的一种。")
    if t_ms is not None and (type(t_ms) not in (int, float) or not math.isfinite(t_ms) or t_ms < 0):
        raise HistoryError("INVALID_ARGUMENT", "时间点必须为非负数。")
    event = {}
    if event_seq is not None:
        result = db.execute("select data from events where seq=? order by id limit 1", (event_seq,)).fetchone()
        if not result:
            _missing("event_not_retained", event_seq=event_seq)
        event = json.loads(result[0])
        frame_id, stream_id = event.get("frame_id"), event.get("stream_id")
        t_ms = event.get("captured_ms", event.get("details", {}).get("captured_ms", event["t_ms"]))
        if evidence and event.get("kind","").startswith("watchdog.") and (
                event.get("details",{}).get("frame_origin")!="node" or not event.get("invocation_id")):
            _missing("no_node_evidence",event_seq=event_seq)
        if evidence and (frame_id is None or not stream_id):
            _missing("no_frame_reference", event_seq=event_seq)
    sql = "select id,t,data from events where " + ("kind='frame'" if evidence else "track='video'")
    row = None
    if frame_id is not None and stream_id:
        args = [stream_id, frame_id]
        extra = ""
        if evidence and event.get("invocation_id"):
            extra = " and invocation=?"
            args.append(event["invocation_id"])
        if evidence and event.get("kind") == "frame":
            extra += " and seq=?"
            args.append(event_seq)
        matches = db.execute(sql + " and stream=? and frame=?" + extra + " order by id limit 2", args).fetchall()
        if len(matches) > 1 and evidence:
            _missing("ambiguous_crop_select_event")
        if matches:
            row = matches[0]
        elif evidence or event_seq is None:
            _missing("evidence_not_retained" if evidence else "frame_not_retained")
    exact = bool(row)
    if row is None and t_ms is not None:
        if evidence:
            hits = db.execute(sql + " and t=? limit 2", (t_ms,)).fetchall()
            if len(hits) != 1:
                _missing("no_unique_evidence_at_time")
            row, exact = hits[0], True
        else:
            previous = db.execute(sql + " and t<=? order by t desc,id desc limit 1", (t_ms,)).fetchone()
            following = db.execute(sql + " and t>=? order by t,id limit 1", (t_ms,)).fetchone()
            row = min((r for r in (previous, following) if r), key=lambda r: abs(r[1]-t_ms), default=None)
            exact = bool(row and row[1] == t_ms and not event)
    if not row:
        _missing("no_media")
    return row, event, exact, t_ms


def annotation_rect(coords, roi, w, h):
    x, y, rw, rh = roi
    sx, sy = w/rw, h/rh
    px, py, pw, ph = coords
    return QRectF((px-x)*sx, (py-y)*sy, pw*sx, ph*sy)


def annotate(image, roi, details):
    result = image.copy()
    painter = QPainter(result)
    try:
        for key, color in (("roi", "#ffc752"), ("box", "#34e189"),
                           ("point", "#34e189"), ("click_point", "#ff685c")):
            data = details.get(key)
            if not isinstance(data, list) or len(data) not in (2,4):
                continue
            painter.setPen(QPen(QColor(color), 2))
            if len(data) == 2:
                data = [data[0]-5, data[1]-5, 10, 10]
                painter.drawEllipse(annotation_rect(data, roi, image.width(), image.height()))
            else:
                painter.drawRect(annotation_rect(data, roi, image.width(), image.height()))
    finally:
        painter.end()
    return result


def recording_frame(library, recording_id, *, source="playback", event_seq=None, frame_id=None,
                    stream_id=None, t_ms=None, overlay=False):
    with library.open(recording_id) as (db, info):
        _ready(info)
        if t_ms is not None and t_ms > info["end_ms"]:
            _missing("outside_recording")
        row, event, exact, requested = _select(db, source, event_seq, frame_id, stream_id, t_ms)
        ident, stamp, raw = row
        entry = json.loads(raw)
        data, digest = db.execute("select media,digest from events where id=?", (ident,)).fetchone()
        if not data:
            _missing(entry.get("evidence", "not_retained"))
        if sha256(data).hexdigest() != digest:
            _missing("corrupt_media")
        image = QImage.fromData(data)
        if image.isNull() or image.width() * image.height() > 32_000_000:
            _missing("invalid_image")
        roi = entry["roi"]
        details = (event or entry).get("details", {})
        if not details.get("box") and entry.get("invocation_id"):
            more = db.execute("select data from events where stream=? and frame=? and invocation=? "
                              "and kind='recognition.end' limit 1", (entry.get("stream_id"),
                              entry.get("frame_id"), entry["invocation_id"])).fetchone()
            if more:
                details = {**json.loads(more[0]).get("details", {}), **details}
        if overlay:
            image = annotate(image, roi, details)
        actual = entry.get("captured_ms", entry.get("details", {}).get("captured_ms", stamp))
        encoding = "png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "jpeg" if data.startswith(b"\xff\xd8") else "unknown"
        original_size = list(roi[2:]) == [image.width(),image.height()]
        result = dict(recording_id=recording_id, source=source, actual_ms=actual, event_ms=stamp,
                      encoding=encoding, native_size=original_size,
                      lossless=bool(encoding=="png" and original_size and not overlay),
                      event_seq=event_seq, frame_id=entry.get("frame_id"), stream_id=entry.get("stream_id"),
                      requested_ms=requested, exact=exact, delta_ms=round(actual-requested, 3)
                      if requested is not None else None, rect=roi, input_size=[image.width(), image.height()],
                      client_size=info["target_size"], dpi=info["dpi"], redacted=info["redacted"],
                      sha256=digest, overlay=overlay, annotations=details, read_only=True)
        return image, result


def preferred_frame(library, image, meta):
    """Substitute only a unique lossless sample of the same source, time identity and crop."""
    if (meta.get("lossless") or meta.get("redacted") or meta.get("overlay") or not meta.get("stream_id")
            or meta.get("frame_id") is None or meta.get("source")!="playback"):
        return image,meta
    try:
        sample,detail=recording_frame(library,meta["recording_id"],source="evidence",
                                      stream_id=meta["stream_id"],frame_id=meta["frame_id"])
    except HistoryError:
        return image,meta
    if detail["lossless"] and detail["rect"]==meta["rect"]:
        return sample,detail
    return image,meta


def preview(library, recording_id, **kwargs):
    from .frames import preview as make_preview
    image, details = recording_frame(library, recording_id, **kwargs)
    picture = make_preview(image, details["rect"])
    return {**picture, **details}


def track_index(library, recording_id):
    with library.open(recording_id) as (db, info):
        _ready(info)
        points = list(db.execute("select t,frame,stream from events where track='video' order by t,id"))
        records = [dict(row_id=i, **_entry(raw, True)) for i, raw in db.execute(
            "select id,data from events where track not in ('video','audio') order by t,seq,id limit 50001")]
        truncated = len(records)>50000
        if truncated:
            # Preserve the latest pinned incidents and their original workflow events at the same time.
            # Keep the rest accessible through the paginated history API.
            retained = {r["row_id"]:r for r in records[:50000]}
            for i,raw in db.execute("""select id,data from events where t in
                    (select t from events where track='incident' order by t desc,id desc limit 256)
                    and (track='incident' or kind='watchdog.incident') order by t desc,id desc limit 512"""):
                if i not in retained:
                    retained[i] = dict(row_id=i,**_entry(raw,True))
            records = sorted(retained.values(),key=lambda r:(r["t_ms"],r.get("seq") or 0,r["row_id"]))
        if info.get("audio"):
            # Quantize to the width of the strip without materializing audio blobs.
            step = max(1, (info["end_ms"]-info["start_ms"])/4000)
            info["audio_marks"] = [t for (t,) in db.execute(
                "select min(t) from events where track='audio' group by cast((t-?)/? as integer) limit 4001",
                (info["start_ms"],step))]
        if info.get("has_transcript"):
            from .narration import captions
            info["cues"] = captions(db)
        snapshot = db.execute("select data from meta where name='workflow'").fetchone()
        return info, points, records, json.loads(snapshot[0]) if snapshot else {}, truncated


def context(library, recording_id, *, event_seq, before_ms=2000, after_ms=2000, cursor=0, limit=50):
    if any(type(n) is not int or not 0 <= n <= 60000 for n in (before_ms,after_ms)):
        raise HistoryError("INVALID_ARGUMENT","动作前后范围应在 0 至 60000 毫秒之间。")
    with library.open(recording_id) as (db, info):
        _ready(info)
        selected = db.execute("select t,data from events where seq=? limit 1",(event_seq,)).fetchone()
        if not selected:
            raise HistoryError("NOT_FOUND","未找到对应事件。")
        stamp, raw = selected
    result = timeline(library, recording_id, start_ms=max(0,stamp-before_ms), end_ms=stamp+after_ms+.001,
                      detailed=True, cursor=cursor,limit=limit,
                      tracks=["video","action","mouse","keyboard","workflow","recognition","incident","marker","gap"])
    with library.open(recording_id) as (db, info):
        cues = []
        for (payload,) in db.execute("select data from events where track='transcript' and t<=? order by t desc limit 10000",
                                    (stamp+after_ms,)):
            row = json.loads(payload)["subtitles"]
            if row["end_ms"] > stamp-before_ms:
                cues.append(row)
                if len(cues) >= 200:
                    break
    return {**result, "selected": _entry(raw, True), "subtitles": cues[::-1],
            "subtitles_truncated": len(cues)==200, "requires_review": True}
