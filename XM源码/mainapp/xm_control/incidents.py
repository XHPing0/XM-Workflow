"""Bounded local metadata. No pixels, audio, action arguments, or model responses."""
from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import json
import math
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from threading import Condition,Thread

from .documents import _regular

STATES = {"pending","logged","waiting","stopped","recovering","recovered","cancelled"}
MAX_ROWS = 256
MAX_BYTES = 4*1024*1024
FIELDS = set("""
    incident_id session_id name source_revision workflow_id created_at t_ms effective_ms event_seq rule_id
    rules reason action status hits node_id invocation_id scene_id frame_id stream_id last_progress progress
    checkpoint_id call_stack sequence recent last_action pending_action attempts recovery_result
    recording_id evidence verification verified_frame handler_id session_state hard_deadline frame_origin
    code advice severity member_index
""".split())


def clean(row):
    if not isinstance(row,dict) or row.get("status") not in STATES:
        raise ValueError("异常状态无效")
    for key in ("incident_id","session_id","recording_id"):
        if key=="recording_id" and not row.get(key):
            continue
        if not re.fullmatch("[0-9a-f]{32}",row[key]):
            raise ValueError("异常编号无效")
    if any(not math.isfinite(row[k]) or row[k]<0 or row[k]>253402214400 for k in ("t_ms","created_at")):
        raise ValueError("异常时间无效")
    for key in ("name","source_revision","reason","rule_id","action"):
        if not isinstance(row.get(key),str):
            raise ValueError("异常条目缺少有效字段")
    if (type(row.get("attempts"))!=int or type(row.get("event_seq"))!=int or
            not isinstance(row.get("verification",""),str) or not isinstance(row.get("evidence",""),str) or
            row.get("session_state") not in (None,"FAILED","STOPPED","COMPLETED")):
        raise ValueError("异常处理状态无效")
    for key in ("rules","call_stack","sequence"):
        if not isinstance(row.get(key),list) or not all(isinstance(s,str) for s in row[key]):
            raise ValueError("异常上下文无效")
    if not isinstance(row.get("hits"),list) or not all(isinstance(h,dict) and
            {"rule_id","unit","threshold","value"}<=h.keys() and isinstance(h["rule_id"],str) for h in row["hits"]):
        raise ValueError("异常规则无效")
    progress = row.get("last_progress")
    action = row.get("last_action")
    if ((progress is not None and (not isinstance(progress,dict) or not {"key","value"}<=progress.keys())) or
            (action is not None and (not isinstance(action,dict) or not isinstance(action.get("target",""),str)))):
        raise ValueError("异常进展无效")
    return {k:v for k,v in row.items() if k in FIELDS}


def evidence(item):
    if item is None:
        return "not_recording"
    if item.info.get("reason")=="RESOURCE_LIMIT" or item.reason=="RESOURCE_LIMIT":
        return "quota_exhausted"
    if item.info.get("status")=="failed":
        return "recording_failed"
    if item.done.is_set():
        return "playback_available" if item.info.get("frames") else "no_frames"
    return "recording"


class Journal:
    def __init__(self,root):
        self.root = Path(root)
        self.path = self.root/".xm-incidents-v1.json"
        self.items = OrderedDict()
        self.cv = Condition()
        self.closing = False
        self.pending = False
        self.error = ""
        self.thread = None
        self.changed = 0
        self.read_only = False
        try:
            if self.check():
                saved = json.loads(self.path.read_text("utf-8"))
                if saved.get("schema")!=1 or len(saved["items"])>MAX_ROWS:
                    raise ValueError("不支持的异常索引")
                for item in saved["items"]:
                    data = clean(item)
                    if data["status"] in ("pending","recovering"):
                        data.update(status="cancelled",recovery_result="interrupted")
                    self.items[data["incident_id"]] = data
        except (TypeError,ValueError,OSError,KeyError,AttributeError,RecursionError,OverflowError):
            self.items.clear()
            self.read_only = True
            self.error = "无法读写原异常索引，本轮异常仅保存在内存。"

    def check(self):
        if not _regular(self.root,folder=True):
            raise ValueError("工作流目录不可用")
        if not _regular(self.path):
            return False
        state = self.path.stat()
        if state.st_nlink!=1 or state.st_size>MAX_BYTES:
            raise ValueError("异常索引链接或大小无效")
        return True

    def observe(self,event,item=None):
        if event.kind=="state" and event.state in ("FAILED","STOPPED","COMPLETED"):
            with self.cv:
                found = False
                for row in self.items.values():
                    if row["session_id"]==event.session_id:
                        row["session_state"] = event.state
                        found = True
                if found:
                    self.queue()
            return
        if event.kind in ("node_failed","diagnostic.release") and event.details.get("code") and event.session_id:
            from mainapp.script_engine.diagnostics import ERRORS
            d=event.details
            if d["code"] not in ERRORS or not re.fullmatch("[0-9a-f]{32}",event.session_id):
                return
            reason,advice=ERRORS[d["code"]]
            row=clean(dict(incident_id=d["incident_id"], session_id=event.session_id,
                           name=event.script_name, source_revision=d.get("source_revision",""),
                           created_at=event.timestamp, t_ms=event.t_ms or 0, event_seq=event.seq or 0,
                           rule_id="node_failure", rules=["node_failure"], hits=[], attempts=0,
                           node_id=event.node_id, invocation_id=event.invocation_id,
                           member_index=d.get("member_index"), severity="error", code=d["code"], reason=reason, advice=advice, action="log",
                           status="logged", sequence=[], call_stack=list(d.get("call_stack",[])),
                           evidence="not_recording"))
        elif not event.kind.startswith("watchdog.") or "incident_id" not in event.details:
            return
        else:
            row = clean(dict(event.details))
        key = row["incident_id"]
        with self.cv:
            prior = self.items.get(key)
            if prior:
                row.update(recording_id=prior.get("recording_id"),evidence=prior.get("evidence"))
                if "session_state" in prior:
                    row["session_state"] = prior["session_state"]
            elif item and item.session.session_id==event.session_id:
                if not item.stopped.is_set():
                    row.update(recording_id=item.key,evidence=evidence(item))
                else:
                    why = evidence(item)
                    row.update(evidence=why if why in ("quota_exhausted","recording_failed") else "recording_stopped")
            self.items[key] = row
            while len(self.items)>MAX_ROWS:
                self.items.popitem(last=False)
            self.queue()

    def sealed(self,item):
        if not item or not item.done.is_set():
            return
        with self.cv:
            for row in self.items.values():
                if row.get("recording_id")==item.key and row["evidence"]=="recording":
                    row.update(evidence=evidence(item))
                    self.queue()

    def queue(self):
        self.changed += 1
        if self.closing or self.read_only:
            return
        self.pending = True
        if self.thread is None:
            self.thread = Thread(target=self._write,name="xm-incident-index",daemon=True)
            self.thread.start()
        self.cv.notify_all()

    def _write(self):
        while True:
            with self.cv:
                self.cv.wait_for(lambda:self.closing or self.pending)
                if not self.pending:
                    return
                if not self.closing:
                    self.cv.wait(.05)
                batch = [dict(item) for item in self.items.values()]
                self.pending = False
            temp = None
            try:
                self.check()
                chunks,size = [],64
                for row in reversed(batch):
                    chunk = json.dumps(row,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode("utf-8")
                    if size+len(chunk)>MAX_BYTES:
                        break
                    chunks.append(chunk)
                    size += len(chunk)+1
                with NamedTemporaryFile("wb",dir=self.root,prefix=".xm-incident-",suffix=".tmp",delete=False) as f:
                    temp = Path(f.name)
                    f.write(b'{"schema":1,"items":['+b",".join(reversed(chunks))+b"]}")
                temp.replace(self.path)
                self.error = ""
            except (OSError,TypeError,ValueError):
                self.error = "异常索引写入失败，当前仍可查看内存中的记录。"
            finally:
                if temp:
                    try:
                        temp.unlink(missing_ok=True)
                    except OSError:
                        pass

    def close(self):
        with self.cv:
            self.closing = True
            self.cv.notify_all()
        if self.thread:
            self.thread.join(2)

    def query(self,session_id=None,recording_id=None,rule_id=None,status=None,incident_id=None,
              created_from=None,created_to=None,cursor=0,limit=50,*,library=None):
        if type(cursor)!=int or cursor<0 or type(limit)!=int or not 1<=limit<=200:
            raise ValueError("cursor 须非负，limit 需为 1 至 200")
        if status and status not in STATES:
            raise ValueError("异常状态无效")
        if created_from is not None and created_to is not None and created_to<=created_from:
            raise ValueError("起止日期顺序无效")
        with self.cv:
            rows = [v for v in reversed(self.items.values()) if
                    (not session_id or v["session_id"]==session_id) and
                    (not recording_id or v.get("recording_id")==recording_id) and
                    (not rule_id or rule_id in v["rules"]) and
                    (not status or status==v["status"]) and
                    (not incident_id or incident_id==v["incident_id"]) and
                    (created_from is None or v["created_at"]>=created_from) and
                    (created_to is None or v["created_at"]<created_to)]
            batch = deepcopy(rows[cursor:cursor+limit])
        checked = {}
        for row in batch:
            actions = ["diagnose"]
            key = row.get("recording_id")
            if library and key and row["evidence"]=="playback_available":
                # Check availability in the selected history library. A directory switch is reversible.
                if key not in checked:
                    try:
                        library.path(key)
                        checked[key] = True
                    except (OSError,ValueError):
                        checked[key] = False
                if not checked[key]:
                    row["evidence"] = "recording_unavailable"
            if key and row.get("evidence")=="playback_available":
                actions.append("timeline")
            if row["status"] in ("pending","waiting","recovering") and not row.get("session_state"):
                actions.append("check_session")
            row["next_actions"] = actions
        return dict(incidents=batch,total=len(rows),next_cursor=cursor+limit if cursor+limit<len(rows) else None,
                    limit=limit,retention=MAX_ROWS,warning=self.error)
