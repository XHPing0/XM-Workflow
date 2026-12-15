"""Version-aware operations shared by the MCP file, canvas and debug tools."""
from typing import Any

from . import workflow
from .editing import Patch, analyze, apply_patch, describe, difference
from .whitebox import ProgramUse, inspect_graph, require_program_uses
from mainapp.xm_control import channel, documents


def xm_list_workflows(query: str = "") -> dict[str, Any]:
    """列出系统文档目录中已保存的工作流。query 可按名称搜索，返回名称、大小和修改时间。"""
    items = documents.list_documents(workflow.library(), query)
    return {"count": len(items), "workflows": items}


def xm_read_workflow(name: str) -> dict[str, Any]:
    """读取磁盘 .af 的原始图、节点类型统计、校验结果和 revision。修改前先读，未保存内容须从画布读取。"""
    from . import subworkflows
    doc = documents.read(workflow.library(),name)
    info = subworkflows.describe(doc)
    return {**describe(doc),"workflow_id":info.get("workflow_id"),"dependencies":info["dependencies"],
            "reference_diagnostics":info["diagnostics"],"call":info}


def xm_workflow_history(name: str) -> dict[str, Any]:
    """列出 MCP 写入前留下的备份及当前文件版本。备份按内容去重。"""
    root = workflow.library()
    doc = documents.read(root, name)
    return {"name": name, "revision": doc.revision, "backups": documents.history(root, name)}


def save(doc: documents.Document, graph: dict, restore: str = "", *,
         program_uses: list[ProgramUse] | None = None) -> dict:
    review = require_program_uses(graph, program_uses)
    return {**_commit(doc, graph, restore), "whitebox": review}


def _commit(doc: documents.Document, graph: dict, restore: str = "") -> dict:
    root = workflow.library()
    lock = channel.guard(root)
    if not lock.tryLock(0):
        # A connected window owns the library. A timeout must never fall back to
        # writing behind its back, even if the user paused the live connection.
        return channel.request(root, "commit", name=doc.name, revision=doc.revision, graph=graph, restore=restore)
    try:
        return documents.commit(root, doc.name, doc.revision, graph, restore=restore)
    finally:
        lock.unlock()


def xm_update_workflow(name: str, revision: str, patch: Patch, apply: bool = False,
                       program_uses: list[ProgramUse] | None = None) -> dict[str, Any]:
    """按读取的 revision 修改已有工作流。默认仅预览，apply=true 备份并写回。不会运行。

    示例 {"update_nodes":[{"id":2,"params":{"时长":500},"annotation":"等半秒"}]}。
    scene_changes 按 scene_id、expected_revision 和 value 原子更新公共场景，预览 changes.affected。
    端口改动用 remove_edges 和 add_edges。未提及字段保持原样，未指定位置的新节点排在右侧。
    """
    doc = documents.read(workflow.library(), name, revision)
    graph, warnings = apply_patch(name, doc.graph, patch)
    result = {"name": name, "revision": revision, "saved": False, "compiled": True, "executed": False,
              "changes": difference(doc.graph, graph), "warnings": warnings}
    if apply:
        result.update(save(doc, graph, program_uses=program_uses))
    else:
        result.update(graph=graph, whitebox=inspect_graph(graph))
    return result


def xm_restore_workflow(name: str, revision: str, backup_revision: str, apply: bool = False,
                        program_uses: list[ProgramUse] | None = None) -> dict[str, Any]:
    """从历史版本按原始字节恢复 .af。默认预览，apply=true 时先备份当前版。不会删除文件或运行。"""
    root = workflow.library()
    doc = documents.read(root, name, revision)
    graph = documents.decode(documents.backup_bytes(root, name, backup_revision))
    result = {"name": name, "revision": revision, "saved": False, "executed": False,
              "analysis": analyze(name, graph), "changes": difference(doc.graph, graph)}
    if apply:
        result.update(save(doc, graph, backup_revision, program_uses=program_uses))
    else:
        result["graph"] = graph
    return result
