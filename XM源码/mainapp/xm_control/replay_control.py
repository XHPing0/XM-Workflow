"""Per-record, in-memory history permissions and bounded background jobs."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from secrets import token_hex
from threading import Event
from time import monotonic

from .clips import export_clip
from .history import HistoryError
from .timeline import preview, timeline


class ReplayControl:
    def __init__(self, service):
        self.service = service
        self.permissions = {"image": {}, "export": {}}
        self.workers = ThreadPoolExecutor(max_workers=2, thread_name_prefix="xm-history")
        self.jobs = {}

    def grant(self, recording_id, scope, allow):
        bucket = self.permissions[scope]
        old = bucket.pop(recording_id, None)
        if old is not None:
            old.set()
        if allow:
            self.service.library.path(recording_id)
            bucket[recording_id] = Event()

    def revoke(self, recording_id=None):
        for scope, entries in self.permissions.items():
            for key in list(entries):
                if recording_id is None or key == recording_id:
                    self.grant(key, scope, False)
        for job in self.jobs.values():
            if recording_id is None or job["key"] == recording_id:
                job["cancel"].set()

    def _start(self, key, fn, permission=None, cancel=None, purpose="read"):
        self.trim()
        if len(self.jobs) >= 12:
            raise HistoryError("RESOURCE_LIMIT", "历史任务已满，请先完成或取消现有查询。")
        jid = token_hex(16)
        future = self.workers.submit(fn)
        self.jobs[jid] = dict(key=key, purpose=purpose, future=future, permission=permission,
                              cancel=cancel or Event(), started=monotonic())
        return {"job_id": jid, "recording_id": key, "status": "running"}

    def trim(self):
        for jid, item in list(self.jobs.items()):
            if monotonic()-item["started"] > (1800 if item["purpose"] == "export" else 90):
                item["cancel"].set()
                item["future"].cancel()
                self.jobs.pop(jid)

    def poll(self, job_id, cancel=False, *, recording_id=None, purpose="read"):
        self.trim()
        item = self.jobs.get(job_id)
        if (not item or item["purpose"] != purpose or
                recording_id is not None and recording_id != item["key"]):
            raise HistoryError("NOT_FOUND", "该历史任务不存在或已经结束。")
        data = dict(job_id=job_id, recording_id=item["key"])
        future = item["future"]
        if cancel and not future.done():
            item["cancel"].set()
            future.cancel()
            return {**data, "status": "cancelling"}
        if item["permission"] is not None and item["permission"].is_set():
            self.jobs.pop(job_id)
            raise HistoryError("PERMISSION_DENIED", "该记录的授权已撤回。")
        if not future.done():
            return {**data, "status": "running"}
        self.jobs.pop(job_id)
        if item["cancel"].is_set() and (future.cancelled() or future.exception() is not None):
            raise HistoryError("CANCELLED", "该历史任务已取消。")
        try:
            return {**data, "status": "ready", **future.result()}
        except HistoryError:
            raise
        except Exception as exc:
            raise HistoryError("FRAME_UNAVAILABLE", "读取或生成片段失败，请检查本地磁盘和记录完整性。") from exc

    def get_timeline(self, recording_id, **args):
        permission = self.permissions["image"].get(recording_id)
        query = partial(timeline, self.service.library, recording_id, detailed=permission is not None, **args)
        return self._start(recording_id, query, permission)

    def detail(self, recording_id, query, **args):
        from .timeline import context
        permission = self.permissions["image"].get(recording_id)
        if permission is None:
            raise HistoryError("PERMISSION_DENIED","尚未授权此记录的画面、字幕和事件详情。")
        if query == "transcript":
            fn = partial(timeline,self.service.library,recording_id,detailed=True,tracks=["transcript"],**args)
        elif query == "context":
            fn = partial(context,self.service.library,recording_id,**args)
        elif query == "key_frames":
            fn = partial(timeline,self.service.library,recording_id,detailed=True,
                         kinds=["frame","click","drag","key","action.end","manual","watchdog.incident",
                                "stability.passed","scene.enter"],**args)
        else:
            raise HistoryError("INVALID_ARGUMENT","未知的历史查询。")
        return self._start(recording_id,fn,permission)

    def get_frame(self, recording_id, **args):
        permission = self.permissions["image"].get(recording_id)
        if permission is None:
            raise HistoryError("PERMISSION_DENIED", "此记录尚未授权读取画面。", "请用户在本地历史中单独授权")
        return self._start(recording_id, partial(preview, self.service.library, recording_id, **args), permission)

    def export(self, recording_id, action="start", job_id=None, **args):
        if action in ("status", "cancel"):
            return self.poll(job_id, cancel=action=="cancel", recording_id=recording_id, purpose="export")
        if action != "start" or job_id or args.get("start_ms") is None or args.get("end_ms") is None:
            raise HistoryError("INVALID_ARGUMENT", "开始导出需要时间区间。查询和取消需要任务编号。")
        if set(args) - {"start_ms","end_ms","include_events","include_evidence"}:
            raise HistoryError("INVALID_ARGUMENT", "导出选项无效。音频只能由本机用户选择。")
        permission = self.permissions["export"].get(recording_id)
        if permission is None:
            raise HistoryError("PERMISSION_DENIED", "此记录尚未授权导出。", "请用户在本地历史中单独授权")
        cancel = Event()
        task = partial(export_clip, self.service.library, recording_id,
                       authorized=lambda: not permission.is_set(), cancel=cancel, **args)
        return self._start(recording_id, task, permission, cancel, "export")

    def close(self):
        self.revoke()
        self.workers.shutdown(wait=False, cancel_futures=True)
