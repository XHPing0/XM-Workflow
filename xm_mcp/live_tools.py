"""MCP client for one XM window on the same Windows account and library."""
from base64 import b64decode
from contextvars import ContextVar
import time
from typing import Any, Literal

from mcp.server.fastmcp import Image

from . import workflow
from .editing import Patch, apply_patch, check_existing, difference
from .whitebox import ProgramUse, inspect_graph, require_program_uses
from mainapp.xm_control import channel, documents


cancellation = ContextVar("xm_cancellation", default=None)


def cancelled():
    token = cancellation.get()
    return token is not None and token.is_set()


def call(method, **args):
    return channel.request(workflow.library(), method, **args)


def xm_editor_status() -> dict[str, Any]:
    """查看本机 XM 窗口连接、当前画布、运行中名称以及外部操作授权状态。v3.1 的 workspace 只读同步当前模块、是否有待应用修改和运行中心会话、回看位置。回看不会改变工作流执行位置。"""
    try:
        return call("status")
    except ConnectionError as exc:
        return {"connected": False, "message": str(exc)}


def xm_open_workflow(name: str) -> dict[str, Any]:
    """在 XM 中打开已保存的工作流。不会丢弃未保存内容，也不会启动它。"""
    return call("open", name=name)


def xm_get_canvas() -> dict[str, Any]:
    """读取真实画布、选区、缩放、未保存状态、canvas_revision 和磁盘 revision。"""
    result = call("canvas")
    if result.get("graph"):
        result["whitebox"] = inspect_graph(result["graph"])
    return result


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


def xm_edit_canvas(name: str, canvas_revision: str, patch: Patch, apply: bool = False,
                   program_uses: list[ProgramUse] | None = None) -> dict[str, Any]:
    """在当前画布增删卡片及连线、调整参数、批注和位置。默认预览，apply=true 仅改画布，不写磁盘。"""
    before = current(name, canvas_revision)
    graph, warnings = apply_patch(name, before, patch)
    result = {"name": name, "canvas_revision": canvas_revision, "saved": False, "compiled": True,
              "applied": apply, "warnings": warnings, "changes": difference(before, graph)}
    if apply:
        result["whitebox"] = require_program_uses(graph, program_uses)
        result.update(call("edit", name=name, canvas_revision=canvas_revision, graph=graph))
    else:
        result.update(graph=graph, whitebox=inspect_graph(graph))
    return result


def xm_undo_canvas(name: str, canvas_revision: str) -> dict[str, Any]:
    """撤销最近一次未保存的 MCP 画布编辑。已有后续手动编辑时拒绝撤销。"""
    return call("undo", name=name, canvas_revision=canvas_revision)


def xm_save_canvas(name: str, canvas_revision: str, revision: str,
                   program_uses: list[ProgramUse] | None = None) -> dict[str, Any]:
    """明确要求保存时使用。核对画布和磁盘两个版本，原生编译后备份写入。新画布 revision 为空串。"""
    graph = current(name, canvas_revision)
    warnings = check_existing(name, graph)
    review = require_program_uses(graph, program_uses)
    result = call("save", name=name, canvas_revision=canvas_revision, revision=revision)
    return {**result, "warnings": warnings, "whitebox": review}


def xm_run_status(name: str) -> dict[str, Any]:
    """查询指定工作流当前状态、活动标志及会话标识。ARMED 表示等待热键。"""
    return call("run_status", name=name)


def xm_run_workflow(name: str, revision: str, wait_ms: int = 0, breakpoints: list[int | str] | None = None,
                    run_timeout_ms: int = 0,inputs: dict[str,Any] | None = None,
                    target_id: str = "",enabled_triggers: list[str] | None = None) -> dict[str, Any]:
    """仅在用户要求实际执行时启动已保存的指定版本。遵守热键模式和本机授权。

    wait_ms 仅观察（0 到 10000）。直接启动可设 breakpoints 节点列表和 run_timeout_ms 硬时限
    （0 不限，最长 600000）。inputs 按入口声明填写，子流程断点如 2/3。在 debug.entries 查看执行编号。
    有启用的全局触发器时需先核对 xm_list_triggers，传实际授权的 target_id 和本版本启用的触发器 ID 列表 enabled_triggers。
    启用窗口监护或配置恢复时也需 target_id。遇到 needs_user 请先核对 xm_watchdog_status 和事故，勿代替用户确认。
    """
    return start_run(name,revision,wait_ms,breakpoints,run_timeout_ms,observe_target=target_id,
                     inputs=inputs,enabled_triggers=enabled_triggers)


def start_run(name,revision,wait_ms=0,breakpoints=None,run_timeout_ms=0,observe_target="",inputs=None,enabled_triggers=None):
    if not 0 <= wait_ms <= 10000:
        raise ValueError("wait_ms 应在 0 到 10000 之间。")
    doc = documents.read(workflow.library(), name, revision)
    warnings = check_existing(name, doc.graph)
    options = {}
    if enabled_triggers is not None:
        options["enabled_triggers"] = enabled_triggers
    if inputs is not None:
        options["inputs"] = inputs
    if observe_target:
        options["observe_target"] = observe_target
    if breakpoints:
        options["breakpoints"] = breakpoints
    if run_timeout_ms:
        options["run_timeout_ms"] = run_timeout_ms
    if cancelled():
        raise RuntimeError("请求已取消。")
    result = call("run", name=name, revision=revision, timeout_ms=60000, **options)
    result["warnings"].extend(warnings)
    deadline = time.monotonic() + wait_ms / 1000
    while result["active"] and not result["armed"] and time.monotonic() < deadline and not cancelled():
        time.sleep(min(0.05, max(0, deadline - time.monotonic())))
        state = xm_run_status(name)
        if state["session_id"] != result["session_id"]:
            raise ValueError("已有其他会话启动，请重新确认最新运行状态。")
        result.update(state)
        if (state.get("debug") or {}).get("waiting"):
            break
    return result


def xm_stop_workflow(name: str, session_id: str = "") -> dict[str, Any]:
    """停止指定工作流或取消热键等待。已知 session_id 时传入，避免误停后续运行。"""
    return call("stop", name=name, session_id=session_id)


def xm_run_logs(name: str, session_id: str = "", after: int = 0, limit: int = 100,
                kind: str = "", node_id: str = "") -> dict[str, Any]:
    """读取本次编辑器内存日志。用 session_id 限定会话，after 传上次 next_cursor，limit 为 1 至 200。

    可筛选 node_id 或 kind，如 error、state、node_finished、edge_traversed、node_elapsed。
    """
    return call("logs", name=name, session_id=session_id, after=after, limit=limit, kind=kind, node_id=node_id)


def xm_debug_control(name: str,session_id: str,
                     action: Literal["pause","resume","step","step_into","step_over","step_out","breakpoints"],
                     node_ids: list[int | str] | None = None, invocation_id: str | None = None) -> dict[str,Any]:
    """控制同次运行，指定 debug.entries 里的 invocation_id 防止误操作。支持进入、跨过、跳出及更新断点。

    动作执行中不会强制打断。等待超过 120 秒将取消会话，暂停期间计时仍继续。
    """
    return call("debug_control",name=name,session_id=session_id,action=action,node_ids=node_ids or [],
                invocation_id=invocation_id)
