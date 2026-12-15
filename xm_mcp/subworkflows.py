"""Summaries of callable saved workflows. Never run or arm during discovery."""
from mcp.types import CallToolResult

from . import workflow
from .results import response,failure,page
from mainapp.script_engine import contracts,dependencies,project
from mainapp.script_engine.errors import GraphCompileError
from mainapp.xm_control import documents


def describe(doc,catalog=None):
    catalog = catalog or project.Project(doc.path.parent.parent)
    details = dict(name=doc.name,revision=doc.revision,callable=False,dependencies=[],diagnostics=[])
    try:
        key = project.workflow_id(doc.name,doc.graph)
        details["workflow_id"] = key
        details.update(contracts.metadata(contracts.contract(doc.graph.get("settings",{}))))
        if len(catalog.scan().by_id.get(key,[]))>1:
            raise ValueError("标识冲突，请将副本重新另存为新工作流")
        plan = workflow.compile_workflow(doc.graph,doc.name,str(doc.path.parent),_revision=doc.revision)
        details.update(dependencies.describe(plan))
        if not dependencies.direct(doc.graph):
            raise ValueError("子工作流需要直接启动，不能等待热键")
        dependencies.preflight_assets(doc.graph,doc.path.parent)
        details["callable"] = True
    except GraphCompileError as exc:
        details["diagnostics"] = [issue.message for issue in exc.issues[:30]]
    except (ValueError,TypeError,KeyError,OSError,ImportError,AttributeError) as exc:
        details["diagnostics"] = [str(exc)[:512]]
    return details


def xm_list_subworkflows(name: str | None = None,query: str = "",cursor: int = 0,limit: int = 50) -> CallToolResult:
    """枚举工作流库内已保存的调用目标、稳定 ID、版本、输入输出、业务结果、依赖和不可调用原因。
    name 限定一个工作流。query 按名称或 ID 筛选。不会运行、复制或注册热键。
    """
    try:
        root = workflow.library()
        catalog = project.Project(root).scan()
        if name:
            documents.read(root,name)
        entries = [e for e in catalog.entries if (not name or e.name==name)
                   and query.casefold() in (e.name+" "+e.id).casefold()]
        selected,more = page(entries,cursor,limit)
        rows = [describe(documents.read(root,e.name,e.revision),catalog) for e in selected]
        return response(dict(subworkflows=rows,total=len(entries),next_cursor=more,unreadable=catalog.failed[:100]))
    except (ValueError,OSError,TypeError) as exc:
        return failure(exc)
