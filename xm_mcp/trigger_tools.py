"""Read native root triggers from a frozen running session or from the saved library."""
from mcp.types import CallToolResult
from . import workflow,live_tools
from .results import page,response,failure
from mainapp.script_engine import project,trigger_rules
from mainapp.xm_control import documents


def xm_list_triggers(name: str | None = None,session_id: str | None = None,enabled_only: bool = False,
                     cursor: int = 0,limit: int = 50) -> CallToolResult:
    """列出全局触发器。session_id 查询本次冻结配置、实时状态、授权、次数、最近命中与冷却。
    未传 session_id 时按已保存的 name 或整个工作流库查询。授权为 null 表示尚未运行，不能据此启动。
    """
    try:
        rows = []
        unreadable = []
        if session_id:
            data = live_tools.call("list_triggers",session_id=session_id,name=name or "")
            rows = data["triggers"]
        else:
            root = workflow.library()
            if name:
                doc = documents.read(root,name)
                entries = [project.Entry(name,doc.graph,doc.path.parent,doc.revision)]
            else:
                catalog = project.Project(root).scan()
                entries = catalog.entries
                unreadable = catalog.failed
            for entry in entries:
                for row in trigger_rules.describe(entry.settings,entry.id):
                    rows.append(dict(row,source_name=entry.name,revision=entry.revision))
        if enabled_only:
            rows = [r for r in rows if r["enabled"]]
        items,more = page(rows,cursor,limit)
        return response(dict(triggers=items,total=len(rows),next_cursor=more,unreadable=unreadable[:100]))
    except (ValueError,OSError,RuntimeError,KeyError,TypeError,AttributeError) as exc:
        return failure(exc)
