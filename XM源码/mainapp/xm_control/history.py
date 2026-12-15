"""Local indexed history. SQLite commits a sampled image and its index as one unit."""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from threading import RLock
import time

from .documents import _regular

APP = 0x584D5201
SCHEMA = 1
GIB = 1024 ** 3
MODES = ("manual", "full", "ring", "incident")
STATES = ("recording", "finalizing", "ready", "partial", "failed")


class HistoryError(ValueError):
    def __init__(self, code, message, next_action="请核对参数后重试", *, retryable=False, **details):
        self.data = dict(code=code, message=message, next_action=next_action, retryable=retryable, **details)
        super().__init__(json.dumps(self.data, ensure_ascii=False, separators=(",", ":")))


def options(size, *, mode="manual", fps=10, ring_seconds=30, pre_seconds=20, post_seconds=5,
            quota_bytes=5*GIB, quality=85, keep_evidence=False, redactions=None, region=None,
            auto_clean=False, lossless=False):
    from .frames import box
    if mode not in MODES:
        raise HistoryError("INVALID_ARGUMENT", "录制模式无效。")
    for key, value, lo, hi in (("fps", fps, 1, 60), ("quality", quality, 20, 100),
                               ("ring_seconds", ring_seconds, 1, 86400), ("pre_seconds", pre_seconds, 0, 86400),
                               ("post_seconds", post_seconds, 0, 3600), ("quota_bytes", quota_bytes, 1, 512*GIB)):
        if type(value) is not int or not lo <= value <= hi:
            raise HistoryError("INVALID_ARGUMENT", f"{key} 应为 {lo} 到 {hi} 之间的整数。")
    if pre_seconds > ring_seconds:
        raise HistoryError("INVALID_ARGUMENT", "pre_seconds 不能超过 ring_seconds。")
    if any(type(flag) is not bool for flag in (keep_evidence,auto_clean,lossless)):
        raise HistoryError("INVALID_ARGUMENT", "证据、无损录制和清理选项应为布尔值。")
    if redactions is None:
        redactions = []
    if not isinstance(redactions, list) or len(redactions) > 32:
        raise HistoryError("INVALID_ARGUMENT", "最多可设置 32 个遮挡区。")
    try:
        region = box(region, [0, 0, *size])
        masks = [box(r, region) for r in redactions]
    except ValueError as exc:
        raise HistoryError("INVALID_ARGUMENT", str(exc)) from exc
    return dict(mode=mode, fps=fps, quality=quality, lossless=lossless, ring_seconds=ring_seconds, pre_seconds=pre_seconds,
                post_seconds=post_seconds, quota_bytes=quota_bytes, keep_evidence=keep_evidence,
                redactions=masks, region=region, auto_clean=auto_clean)


def public(info):
    keys = ("recording_id", "session_id", "schema_version", "created_at", "name", "source_revision",
            "start_ms", "end_ms", "mode", "status", "frames", "dropped_frames", "incidents", "reason",
            "bytes", "protected", "redacted", "truncated", "audio", "has_transcript")
    row={key: info[key] for key in keys if key in info}
    row["lossless"] = bool(info.get("settings",{}).get("lossless"))
    return row


def _json(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _check_key(key):
    if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{32}", key):
        raise HistoryError("NOT_FOUND", "找不到指定记录。", "请先查询历史列表")


def read_info(db):
    if db.execute("pragma application_id").fetchone()[0] != APP:
        raise HistoryError("NOT_FOUND", "此文件不是可识别的 XM 历史记录。")
    raw = db.execute("select data from meta where name='manifest' and length(data)<131072").fetchone()
    if not raw:
        raise HistoryError("FRAME_UNAVAILABLE", "历史索引损坏。")
    data = json.loads(raw[0])
    if data.get("schema_version") != SCHEMA or data.get("status") not in STATES:
        raise HistoryError("FRAME_UNAVAILABLE", "历史版本不受支持，请检查编辑器版本。")
    return data


def put_info(db, info):
    db.execute("insert or replace into meta values('manifest',?)", (_json(info),))


def recount(db, info):
    count, first, last = db.execute(
        "select count(*),min(t),max(t) from events where track='video'").fetchone()
    info["audio"] = bool(db.execute("select 1 from events where track='audio' limit 1").fetchone())
    info.update(frames=count, incidents=db.execute("select count(*) from pins").fetchone()[0],
                start_ms=first if first is not None else info["start_ms"],
                end_ms=max(info["end_ms"], last or 0))


class Library:
    def __init__(self, root):
        self.root = Path(root)
        self.lock = RLock()
        self.busy = set()

    def path(self, key, *, new=False):
        _check_key(key)
        if new:
            self.root.mkdir(exist_ok=True)
        if not _regular(self.root, folder=True):
            raise HistoryError("NOT_FOUND", "尚无历史记录。")
        path = self.root / (key + ".xmr")
        if _regular(path):
            if new:
                raise HistoryError("REVISION_CONFLICT", "录制编号已存在。")
            if path.stat().st_nlink != 1:
                raise HistoryError("PERMISSION_DENIED", "拒绝读取硬链接。")
        elif not new:
            raise HistoryError("NOT_FOUND", "历史记录已被删除。")
        for suffix in ("-journal", "-wal", "-shm"):
            extra = path.with_name(path.name+suffix)
            if _regular(extra) and extra.stat().st_nlink != 1:
                raise HistoryError("PERMISSION_DENIED", "记录临时文件无效。")
        return path

    @contextmanager
    def open(self, key, write=False):
        path = self.path(key)
        db = sqlite3.connect(path.resolve().as_uri() + ("?mode=rw" if write else "?mode=ro"),
                             uri=True, timeout=.1)
        try:
            db.execute("pragma trusted_schema=off")
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100 * 1024**2)
            info = read_info(db)
            if info["recording_id"] != key:
                raise HistoryError("NOT_FOUND", "记录标识不一致。")
            yield db, info
            if write:
                db.commit()
        finally:
            db.close()

    def catalog(self, *, session_id=None, status=None, has_incident=None, cursor=0, limit=50,
                query="", source_revision="", created_from=None, created_to=None, mode=""):
        if not (type(cursor) is int and cursor >= 0 and type(limit) is int and 1 <= limit <= 200):
            raise HistoryError("INVALID_ARGUMENT", "cursor 不能为负，limit 需在 1 至 200。")
        if status and status not in STATES:
            raise HistoryError("INVALID_ARGUMENT", "录制状态无效。")
        items = []
        for key, size in self.sizes().items():
            try:
                with self.open(key) as (_, info):
                    row = public(info)
            except (ValueError, sqlite3.Error, OSError, KeyError, TypeError, AttributeError):
                row = dict(recording_id=key, status="failed", reason="invalid_index", protected=True)
            if session_id and row.get("session_id") != session_id or status and row["status"] != status:
                continue
            if mode and row.get("mode")!=mode:
                continue
            if has_incident is not None and bool(row.get("incidents")) != has_incident:
                continue
            if query and query.casefold() not in str(row.get("name", "")).casefold():
                continue
            if source_revision and not str(row.get("source_revision", "")).startswith(source_revision):
                continue
            if created_from is not None and row.get("created_at", 0) < created_from:
                continue
            if created_to is not None and row.get("created_at", 0) >= created_to:
                continue
            items.append({**row, "bytes": size})
        items.sort(key=lambda i: (i.get("created_at", 0), i["recording_id"]), reverse=True)
        return dict(recordings=items[cursor:cursor+limit],
                    total_bytes=sum(r["bytes"] for r in items),
                    protected_count=sum(1 for r in items if r.get("protected")),
                    next_cursor=cursor+limit if cursor+limit < len(items) else None, total=len(items))

    def sizes(self):
        if not _regular(self.root, folder=True):
            return {}
        result = {}
        for path in self.root.glob("*.xmr"):
            try:
                if path == self.path(path.stem):
                    result[path.stem] = path.stat().st_size
            except (ValueError, OSError):
                continue
        return result

    def recover(self):
        # Only on editor startup. SQLite rolls back an interrupted transaction.
        for key in self.sizes():
            try:
                with self.lock:
                    if key in self.busy:
                        continue
                    with self.open(key, write=True) as (db, info):
                        if info["status"] in ("recording", "finalizing"):
                            info.update(status="partial", reason="interrupted", truncated=True)
                            recount(db, info)
                            put_info(db, info)
            except (ValueError, OSError, sqlite3.Error, KeyError, TypeError, AttributeError):
                continue

    def change(self, key, *, protect=None, remove=False):
        with self.lock:
            if key in self.busy:
                raise HistoryError("REVISION_CONFLICT", "记录正在写入或导出。")
            with self.open(key, write=not remove) as (db, info):
                if info["status"] in ("recording", "finalizing"):
                    raise HistoryError("REVISION_CONFLICT", "请先停止并等待封存。")
                if remove and info.get("protected"):
                    raise HistoryError("PERMISSION_DENIED", "请先取消记录保护。")
                if protect is not None:
                    info.update(protected=bool(protect))
                    put_info(db, info)
            if remove:
                self.path(key).unlink()

    def allowance(self, key, quota, clean, required=131072):
        with self.lock:
            sizes = self.sizes()
            free = quota - sum(s for k, s in sizes.items() if k != key)
            if free < required and clean:
                for row in reversed(self.catalog(limit=200)["recordings"]):
                    other = row["recording_id"]
                    if (other == key or other in self.busy or row.get("protected") or
                            row.get("status") not in ("ready", "partial")):
                        continue
                    self.change(other, remove=True)
                    free += sizes[other]
                    if free >= required:
                        break
            if free < required:
                raise HistoryError("RESOURCE_LIMIT", "录制磁盘配额不足。", "请在历史管理中清理或提高配额")
            return free


class Archive:
    """Owned by the encoder thread. Never wait on a reader or save an unbounded raw stream."""
    def __init__(self, library, info, snapshot):
        self.library, self.info = library, info
        self.opts = info["settings"]
        self.key = info["recording_id"]
        self.closed = False
        self.last_commit = self.last_trim = -1
        self.max_time = info["start_ms"]
        with library.lock:
            self.space = library.allowance(self.key, self.opts["quota_bytes"], self.opts["auto_clean"])
            self.path = library.path(self.key, new=True)
            self.path.touch(exist_ok=False)
            library.busy.add(self.key)
        try:
            self.db = sqlite3.connect(self.path, timeout=.3)
            self.db.execute("pragma trusted_schema=off")
            self.db.execute("pragma secure_delete=on")
            self.db.execute("pragma auto_vacuum=incremental")
            self.db.execute("pragma cache_size=-4096")
            self.db.execute(f"pragma application_id={APP}")
            self._limit()
            self.db.executescript("""
                create table meta(name text primary key,data text) without rowid;
                create table events(id integer primary key, t real not null, seq integer,
                    track text not null, kind text not null, stream text, frame integer,
                    node text, invocation text, data text not null, media blob, digest text);
                create index timeline on events(t,id);
                create index by_seq on events(seq);
                create index by_frame on events(stream,frame,track);
                create index by_track on events(track,t);
                create table pins(id text primary key, start real, end real, t real, reason text);
            """)
            self.db.execute("insert into meta values('workflow',?)", (_json(snapshot),))
            self.flush()
        except BaseException:
            if hasattr(self, "db"):
                self.db.close()
            with library.lock:
                library.busy.discard(self.key)
                self.path.unlink(missing_ok=True)
            raise

    def _limit(self):
        self.page = self.db.execute("pragma page_size").fetchone()[0]
        self.db.execute(f"pragma max_page_count={int(self.space // self.page)}")

    def flush(self):
        put_info(self.db, self.info)
        self.db.commit()
        self.last_commit = self.max_time

    def trim(self, before):
        self.db.execute("""delete from events where t < ? and track != 'incident' and
            not exists(select 1 from pins where events.t>=pins.start and events.t<pins.end)""", (before,))
        self.last_trim = self.max_time

    def append(self, row, media=None):
        t = row["t_ms"]
        self.max_time = max(t, self.max_time)
        self.info["end_ms"] = self.max_time
        if row["track"] == "gap":
            self.info["dropped_frames"] += row["count"]
        if (self.opts["mode"] in ("ring", "incident") and self.max_time-self.last_trim >= 1000):
            self.trim(self.max_time - self.opts["ring_seconds"]*1000)
        if media is not None:
            pages = self.db.execute("pragma page_count").fetchone()[0]
            free = self.db.execute("pragma freelist_count").fetchone()[0]
            need = (pages-free+8)*self.page+len(media)
            if need > self.space:
                self.flush()
                self.space = self.library.allowance(self.key, self.opts["quota_bytes"],
                                                     self.opts["auto_clean"], need)
                self._limit()
        if row["track"] == "incident":
            start = max(self.info["capture_start_ms"], t - self.opts["pre_seconds"] * 1000)
            end = t + self.opts["post_seconds"] * 1000
            if start > t-self.opts["pre_seconds"]*1000:
                self.info["truncated"] = True
            self.db.execute("insert or ignore into pins values(?,?,?,?,?)",
                            (row["incident_id"], start, end, t, row["kind"]))
            self.info["incidents"] += 1
        self.db.execute("insert into events(t,seq,track,kind,stream,frame,node,invocation,data,media,digest) "
                        "values(?,?,?,?,?,?,?,?,?,?,?)",
                        (t, row.get("seq"), row["track"], row["kind"], row.get("stream_id"),
                         row.get("frame_id"), row.get("node_id"), row.get("invocation_id"),
                         _json(row), media, sha256(media).hexdigest() if media else None))
        if row["track"] == "video":
            self.info["frames"] += 1
        if self.max_time-self.last_commit >= 500 or row["track"] == "incident":
            self.flush()

    def finish(self, end_ms, save_tail, reason="", dropped=0):
        if self.closed:
            return
        try:
            self.max_time = max(end_ms, self.max_time)
            if self.opts["mode"] in ("ring", "incident"):
                self.trim(self.max_time - self.opts["ring_seconds"]*1000 if save_tail else float("inf"))
            elif not save_tail:
                self.trim(float("inf"))
            if self.db.execute("select 1 from pins where end>? limit 1", (self.max_time,)).fetchone():
                self.info.update(truncated=True, tail_truncated=True)
            recount(self.db, self.info)
            self.info.update(end_ms=self.max_time, dropped_frames=dropped, reason=reason,
                             status="partial" if reason or dropped else "ready")
            if not self.info["frames"] and reason:
                self.info["status"] = "failed"
            self.flush()
            # Return unused pages after closing a cyclic buffer.
            self.db.execute("pragma incremental_vacuum")
            self.db.commit()
        finally:
            self.close()

    def close(self):
        if not self.closed:
            self.closed = True
            self.db.close()
            with self.library.lock:
                self.library.busy.discard(self.key)
