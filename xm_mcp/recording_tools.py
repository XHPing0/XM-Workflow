"""Scoped recording and read-only history clients. No permission toggles, file paths or game controls."""
from __future__ import annotations

import json
from threading import Event, Lock, Thread
from typing import Literal

from mcp.types import CallToolResult, TextContent
from pydantic import Field
from typing import Annotated

from . import live_tools

_pulses = {}
_lock = Lock()


def respond(method, **data):
    try:
        result = live_tools.call(method, **data)
    except (ValueError, ConnectionError, TimeoutError) as exc:
        try:
            error = json.loads(str(exc))
            if not isinstance(error, dict) or "code" not in error:
                raise ValueError
        except ValueError:
            code = "TIMEOUT" if isinstance(exc, TimeoutError) else "INVALID_ARGUMENT"
            if isinstance(exc, ConnectionError):
                code = "NOT_FOUND"
            if "暂停 MCP" in str(exc):
                code = "PERMISSION_DENIED"
            error = dict(code=code, message=str(exc), retryable=code=="TIMEOUT",
                         next_action="请先检查编辑器、会话和授权状态")
        return CallToolResult(isError=True, structuredContent=error,
                              content=[TextContent(type="text", text=json.dumps(error, ensure_ascii=False))])
    return CallToolResult(structuredContent=result,
                          content=[TextContent(type="text", text=json.dumps(result, ensure_ascii=False))])


def _lease(sid, rid, end):
    try:
        while not end.wait(4):
            try:
                status = live_tools.call("recording_pulse", timeout_ms=2000, session_id=sid, recording_id=rid)
                if not status["active"]:
                    break
            except (ConnectionError, ValueError, TimeoutError):
                break
    finally:
        with _lock:
            if _pulses.get(rid) is end:
                del _pulses[rid]


def xm_recording_start(session_id: str, target_id: str, mode: Literal["manual", "full", "ring", "incident"],
                       fps: Annotated[int, Field(ge=1, le=60)] = 10, ring_seconds: int = 30,
                       pre_seconds: int = 20, post_seconds: int = 5, keep_evidence: bool = False,
                       redactions: list[list[int]] | None = None, region: list[int] | None = None,
                       quality: int = 85, quota_bytes: int = 5368709120) -> CallToolResult:
    """录制运行会话中已绑定的目标。需编辑器单独授权观察与录制。默认无声音、无键入内容。
    mode 选 manual 手动、full 随会话、ring 循环、incident 异常。遮挡区与范围是客户区 [x,y,宽,高]。
    相同请求返回原编号。异步编码，请用 xm_editor_status 或 xm_list_recordings 查询。断开后停止采集。
    """
    reply = respond("recording_start", **locals())
    if not reply.isError:
        rid = reply.structuredContent["recording_id"]
        with _lock:
            if rid not in _pulses:
                _pulses[rid] = end = Event()
                Thread(target=_lease, args=(session_id, rid, end), name="xm-record-lease", daemon=True).start()
    return reply


def xm_recording_stop(session_id: str, recording_id: str, save_tail: bool | None = None) -> CallToolResult:
    """停止本会话授权的录制并异步封存。重复停止安全，不停止工作流。
    save_tail 省略时异常模式只保留标记范围，其余保存尾段。false 会放弃未标记范围，需用户明确要求。
    """
    reply = respond("recording_stop", session_id=session_id, recording_id=recording_id, save_tail=save_tail)
    if not reply.isError:
        with _lock:
            if recording_id in _pulses:
                _pulses[recording_id].set()
    return reply


def xm_list_recordings(session_id: str | None = None,
                       status: Literal["recording", "finalizing", "ready", "partial", "failed"] | None = None,
                       has_incident: bool | None = None, cursor: int = 0, limit: int = 50) -> CallToolResult:
    """按会话、状态、是否有异常筛选本机录制摘要。每页 1 至 200 项。不返回图像、路径或识别文字。"""
    return respond("list_recordings", **locals())
