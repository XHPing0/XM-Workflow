"""Read-only live guard and bounded local incident summaries."""
from typing import Literal
from mcp.types import CallToolResult
from . import live_tools
from .results import response,failure


def xm_watchdog_status(session_id: str) -> CallToolResult:
    """查看本轮生效的监护规则、预算、有效时间、最后进度、计数、当前异常和等待状态。不会恢复或发送输入。"""
    try:
        if not session_id:
            raise ValueError("请提供运行会话编号")
        return response(live_tools.call("watchdog_status",session_id=session_id))
    except (OSError,ValueError,RuntimeError,TimeoutError) as exc:
        return failure(exc)


def xm_list_incidents(session_id: str | None = None,recording_id: str | None = None,
                      rule_id: str | None = None,status: Literal["pending","logged","waiting","stopped",
                      "recovering","recovered","cancelled"] | None = None,incident_id: str | None = None,
                      created_from: float | None = None,created_to: float | None = None,
                      cursor: int = 0,limit: int = 50) -> CallToolResult:
    """在已连接编辑器的当前工作流库中查询监护异常与证据引用。时间戳为 Unix 秒，左闭右开。
    默认 50 条，最多 200。按 t_ms 和 event_seq 定位记录。没有图像时查看 evidence，不会补拍或自动授权。
    """
    try:
        return response(live_tools.call("list_incidents",**locals()))
    except (OSError,ValueError,RuntimeError,TimeoutError) as exc:
        return failure(exc)
