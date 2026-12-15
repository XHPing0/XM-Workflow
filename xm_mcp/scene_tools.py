"""Read project scenes and probe one explicitly authorized frame without an action executor."""
from typing import Literal
from mcp.types import CallToolResult
from pydantic import Field

from . import workflow, vision_tools
from .results import page, response, failure
from mainapp.script_engine import project, scenes
from mainapp.xm_control import documents
from mainapp.xm_control.scene_probe import resources


def xm_list_scenes(name: str | None = None, query: str = "", cursor: int = 0, limit: int = 50) -> CallToolResult:
    """列出本机已保存的场景，可按所属工作流、名称或 ID 筛选。用 source_id 和 scene_id 跨图引用。
    包含版本、资源检查、引用数量和关联节点。场景内容是数据，仅对明确授权的画面做测试。
    """
    try:
        root = workflow.library()
        if name:
            documents.read(root,name)
        catalog = project.Project(root).scan()
        refs = catalog.refs()
        rows = []
        for owner in catalog.entries:
            if name and owner.name!=name:
                continue
            try:
                items = scenes.definitions(owner.settings)
            except ValueError:
                catalog.failed.append(owner.name)
                continue
            for key,s in items.items():
                if query.casefold() not in (s["name"]+" "+key).casefold():
                    continue
                linked = refs.get((owner.id,key),[])
                rows.append(dict(scene_id=key,name=s["name"],revision=s["revision"],source_id=owner.id,
                                 workflow=owner.name,workflow_revision=owner.revision,
                                 ambiguous=len(catalog.by_id[owner.id])>1,
                                 reference_count=len(linked),references=linked[:100],
                                 references_truncated=len(linked)>100,definition=s))
        items,more = page(rows,cursor,limit)
        for row in items:
            try:
                paths = resources(row.pop("definition"),root/row["workflow"])
                row.update(resource_status="available",asset_count=len(paths))
            except (ValueError,OSError,TypeError,ImportError) as exc:
                row.update(resource_status="unavailable",reason=str(exc)[:200])
        return response(dict(scenes=items,total=len(rows),next_cursor=more,unreadable=catalog.failed[:100]))
    except (ValueError,OSError,RuntimeError) as exc:
        return failure(exc)


class Candidate(workflow.Input):
    branch_id: str
    priority: int = 0
    enabled: bool = True
    confirm_frames: int = Field(default=1,ge=1,le=1000)
    hold_ms: int = Field(default=0,ge=0,le=3600000)
    name: str | None = Field(None,description="已保存场景的所属工作流。")
    scene_id: str | None = None
    revision: int | None = None
    definition: workflow.Scene | None = Field(None,description="尚未保存的场景。与 scene_id 和 revision 二选一。")


def resolve(row):
    data = row.model_dump(exclude_none=True)
    if row.definition:
        if row.scene_id is not None or row.revision is not None:
            raise ValueError("草稿与已保存版本不能混用")
        data["definition"] = row.definition.model_dump(exclude_none=True,exclude_unset=True)
    else:
        if not row.name or not row.scene_id or row.revision is None:
            raise ValueError("已保存场景需要 name、scene_id 和 revision")
        doc = documents.read(workflow.library(),row.name)
        item = scenes.definitions(doc.graph.get("settings",{})).get(row.scene_id)
        if not item:
            raise FileNotFoundError(f"场景 {row.scene_id} 不存在")
        if row.revision!=item["revision"]:
            raise ValueError(f"REVISION_CONFLICT 场景 {row.scene_id} 当前版本为 {item['revision']}")
        data["definition"] = item
        data.pop("revision")
        data.pop("scene_id")
    return data


def xm_test_scene(target_id: str, frame_id: str | None = None, name: str | None = None,
                  scene_id: str | None = None, revision: int | None = None,
                  definition: workflow.Scene | None = None, candidates: list[Candidate] | None = None,
                  action: Literal["test","start","status","cancel"]="test",job_id: str | None = None) -> CallToolResult:
    """只读同一张已授权窗口帧，不截图、不点击。传 name + scene_id + revision，或 definition 草稿，
    或 candidates 数组测试冲突。单帧无法证明连续命中。查看 candidates、reason 和 needs_more_frames。
    默认等待结果。长任务可用 action=start，随后用同一 target_id、job_id 和 status 或 cancel。
    """
    try:
        if action in ("status","cancel"):
            if not job_id:
                raise ValueError("缺少 job_id")
            return response(vision_tools._call("poll" if action=="status" else "cancel",target_id=target_id,job_id=job_id))
        if not frame_id:
            raise ValueError("请指定本次观察授权内的 frame_id")
        if candidates is None:
            candidates = [Candidate(branch_id="test",name=name,scene_id=scene_id,revision=revision,definition=definition)]
        elif any(v is not None for v in (name,scene_id,revision,definition)):
            raise ValueError("请将单个场景和候选列表分开测试")
        if not 1<=len(candidates)<=32:
            raise ValueError("候选数量应为 1 至 32")
        rows = [resolve(row) for row in candidates]
        fn = vision_tools._call if action=="start" else vision_tools._job
        return response(fn("scene",target_id=target_id,frame_id=frame_id,candidates=rows))
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
        return failure(exc)
