"""MCP client for one XM window on the same Windows account and library."""
from base64 import b64decode
import time
from typing import Any

from mcp.server.fastmcp import Image

from . import workflow
from .editing import Patch, apply_patch, check_existing, difference
from mainapp.xm_control import channel, documents


def call(method, **args):
    return channel.request(workflow.library(), method, **args)


def xm_editor_status() -> dict[str, Any]:
    """查看本机 XM 窗口连接、当前画布、运行中名称以及外部操作授权状态。"""
    try:
        return call("status")
    except ConnectionError as exc:
        return {"connected": False, "message": str(exc)}


def xm_open_workflow(name: str) -> dict[str, Any]:
    """在 XM 中打开已保存的工作流。不会丢弃未保存内容，也不会启动它。"""
    return call("open", name=name)


def xm_get_canvas() -> dict[str, Any]:
    """读取真实画布、选区、缩放、未保存状态、canvas_revision 和磁盘 revision。"""
    return call("canvas")


def xm_canvas_preview() -> Image:
    """读取当前 XM 画布的 PNG 预览，只包含画布控件，不采集桌面或其他窗口。"""
    return Image(data=b64decode(call("image")["png"]), format="png")


def xm_focus_canvas(name: str, node_ids: list[int], zoom_percent: int | None = None) -> dict[str, Any]:
    """选中并定位节点。空列表适配全图，也可指定 5 至 1000 的缩放百分比。"""
    return call("focus", name=name, node_ids=node_ids, zoom_percent=zoom_percent)


def current(name, canvas_revision):
    snapshot = xm_get_canvas()
    if not snapshot["graph"] or snapshot["name"] != name or snapshot["canvas_revision"] != canvas_revision:
        raise ValueError("当前画布或版本已变化，请先调用 xm_get_canvas。")
    return snapshot["graph"]


def xm_edit_canvas(name: str, canvas_revision: str, patch: Patch, apply: bool = False) -> dict[str, Any]:
    """在当前画布增删卡片及连线、调整参数、批注和位置。默认预览，apply=true 仅改画布，不写磁盘。"""
    before = current(name, canvas_revision)
    graph, warnings = apply_patch(name, before, patch)
    result = {"name": name, "canvas_revision": canvas_revision, "saved": False, "compiled": True,
              "applied": apply, "warnings": warnings, "changes": difference(before, graph)}
    if apply:
        result.update(call("edit", name=name, canvas_revision=canvas_revision, graph=graph))
    else:
        result["graph"] = graph
    return result


def xm_undo_canvas(name: str, canvas_revision: str) -> dict[str, Any]:
    """撤销最近一次未保存的 MCP 画布编辑。已有后续手动编辑时拒绝撤销。"""
    return call("undo", name=name, canvas_revision=canvas_revision)


def xm_save_canvas(name: str, canvas_revision: str, revision: str) -> dict[str, Any]:
    """明确要求保存时使用。核对画布和磁盘两个版本，原生编译后备份写入。新画布 revision 为空串。"""
    graph = current(name, canvas_revision)
    warnings = check_existing(name, graph)
    result = call("save", name=name, canvas_revision=canvas_revision, revision=revision)
    return {**result, "warnings": warnings}


def xm_run_status(name: str) -> dict[str, Any]:
    """查询指定工作流当前状态、活动标志及会话标识。ARMED 表示等待热键。"""
    return call("run_status", name=name)


def xm_run_workflow(name: str, revision: str, wait_ms: int = 0) -> dict[str, Any]:
    """仅在用户要求实际执行时启动已保存的指定版本。遵守热键模式和本机授权。

    wait_ms 为可选观察时长（0 到 10000）。观察结束不会自动停止，仍活动时可继续查询或停止。
    """
    if not 0 <= wait_ms <= 10000:
        raise ValueError("wait_ms 应在 0 到 10000 之间。")
    doc = documents.read(workflow.library(), name, revision)
    warnings = check_existing(name, doc.graph)
    result = call("run", name=name, revision=revision, timeout_ms=60000)
    result["warnings"].extend(warnings)
    deadline = time.monotonic() + wait_ms / 1000
    while result["active"] and not result["armed"] and time.monotonic() < deadline:
        time.sleep(min(0.05, max(0, deadline - time.monotonic())))
        state = xm_run_status(name)
        if state["session_id"] != result["session_id"]:
            raise ValueError("已有其他会话启动，请重新确认最新运行状态。")
        result.update(state)
    return result


def xm_stop_workflow(name: str, session_id: str = "") -> dict[str, Any]:
    """停止指定工作流或取消热键等待。已知 session_id 时传入，避免误停后续运行。"""
    return call("stop", name=name, session_id=session_id)
