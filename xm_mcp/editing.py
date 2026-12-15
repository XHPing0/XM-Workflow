"""Apply typed, atomic edits to an existing XM graph without regenerating its identities."""
from __future__ import annotations

from collections import Counter
import re
from copy import deepcopy
from graphlib import CycleError, TopologicalSorter
from typing import Any

from pydantic import Field

from .workflow import Edge, Graph, Input, Node, Scene, RuntimeSettings, fresh_id, initialize_nodes, validate_graph
from .whitebox import inspect_graph
from mainapp.xm_control.documents import Document, fingerprint


class NodeEdit(Input):
    id: int = Field(gt=0)
    params: dict[str, Any] = Field(default_factory=dict, description="按顶层字段合并，数组和嵌套对象整项替换。")
    unset_params: list[str] = Field(default_factory=list)
    display_name: str | None = None
    annotation: str | None = None
    x: float | None = None
    y: float | None = None


class SceneChange(Input):
    scene_id: str
    expected_revision: int = Field(ge=0,description="新增传 0，替换或删除传当前场景版本。")
    value: Scene | None = Field(description="替换时版本加一，显式传 null 表示删除。")


class Patch(Input):
    settings: RuntimeSettings | None = Field(None,description="工作流设置，按显式顶层字段合并。contract 和 modules 整项替换。")
    scene_changes: list[SceneChange] = Field(default_factory=list,max_length=512)
    update_nodes: list[NodeEdit] = Field(default_factory=list)
    add_nodes: list[Node] = Field(default_factory=list)
    remove_nodes: list[int] = Field(default_factory=list, description="同时移除关联连线和编组中的对应引用。")
    remove_edges: list[Edge] = Field(default_factory=list, description="按两端节点和端口精确匹配。")
    add_edges: list[Edge] = Field(default_factory=list)
    relayout: bool = Field(default=False, description="为所有节点重新排版，已编组时请手动指定坐标。")


def edge_key(edge):
    return tuple((edge[k]["node"], edge[k]["port"]) for k in ("from", "to"))


def _check_groups(graph):
    ids = {node["id"] for node in graph["nodes"]}
    groups = graph.get("groups", [])
    by_id = {g["id"]: g for g in groups}
    if len(by_id) != len(groups):
        raise ValueError("编组 ID 重复。")
    children = {}
    for gid, group in by_id.items():
        if set(group.get("child_node_ids", [])) - ids:
            raise ValueError(f"编组 {gid} 引用了不存在的节点。")
        children[gid] = set(group.get("child_group_ids", []))
        if children[gid] - by_id.keys() or (group.get("parent_group_id") and group["parent_group_id"] not in by_id):
            raise ValueError(f"编组 {gid} 引用了不存在的编组。")
    try:
        TopologicalSorter(children).prepare()
    except CycleError:
        raise ValueError("画布编组存在循环引用。") from None


def check_existing(name: str, graph: dict, *, relayout=False) -> list[str]:
    """Validate the engine portion. Preserve editor metadata and extension fields as-is."""
    fingerprint(graph)
    core = Graph.model_validate({
        "nodes": [{k: v for k, v in node.items() if k in Node.model_fields} for node in graph["nodes"]],
        "edges": [{k: v for k, v in edge.items() if k in ("from", "to", "params")} for edge in graph["edges"]],
    }).model_dump(by_alias=True)
    core["settings"] = deepcopy(graph.get("settings",{}))
    _check_groups(graph)
    if relayout:
        if graph.get("groups"):
            raise ValueError("已有画布编组，请直接指定节点坐标，避免移出编组。")
        for n in core["nodes"]:
            n["x"] = n["y"] = None
    warnings = validate_graph(name, core, layout=relayout)
    if relayout:
        for original, positioned in zip(graph["nodes"], core["nodes"]):
            original.update(x=positioned["x"], y=positioned["y"])
    return warnings


def analyze(name: str, graph: dict) -> dict:
    try:
        warnings = check_existing(name, graph)
        errors = []
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        errors, warnings = str(exc).splitlines(), []
    nodes = graph["nodes"]
    return {"valid": not errors, "errors": errors, "warnings": warnings, "whitebox": inspect_graph(graph),
            "nodes": len(nodes), "edges": len(graph["edges"]),
            "types": dict(Counter(str(n.get("type", "?")) for n in nodes if isinstance(n, dict)))}


def describe(doc: Document) -> dict:
    return {"name": doc.name, "revision": doc.revision, "file": str(doc.path),
            "canonical": doc.canonical, "analysis": analyze(doc.name, doc.graph), "graph": doc.graph}


def _apply_node(node, edit: NodeEdit, ids):
    p = node.setdefault("params", {})
    if set(edit.unset_params) & edit.params.keys():
        raise ValueError("同一个参数不能同时修改和删除。")
    original = list(p.get("成员", []))
    previous_negate = dict(zip(p.get("成员ID", []), p.get("negate", [])))
    for key in edit.unset_params:
        if key not in p:
            raise ValueError(f"节点 {edit.id} 没有参数「{key}」。")
        p.pop(key)
    p.update(deepcopy(edit.params))
    if node["type"] in ("组合", "顺序") and original != p.get("成员", []):
        # Existing positions keep their identities when possible. A reorder requires
        # explicit aligned arrays so that files and member ports stay associated.
        members = p.get("成员", [])
        if not isinstance(members, list) or "成员设置" not in edit.params:
            raise ValueError("调整成员时请同时提供成员与成员设置数组。")
        if original != members[:len(original)] and not {"成员ID", "成员显示", "成员批注"} <= edit.params.keys():
            raise ValueError("重排或删除成员时请同步传入成员ID、显示、批注并核对端口。")
        for field in ("成员ID", "成员显示", "成员批注"):
            if field not in edit.params:
                values = p.setdefault(field, [])
                values.extend(fresh_id(ids) if field == "成员ID" else "" for _ in range(len(members) - len(values)))
    if node["type"] == "组合" and "negate" in p and "negate" not in edit.params and previous_negate:
        p["negate"] = [previous_negate.get(item, False) for item in p.get("成员ID", [])]
    if (edit.x is None) != (edit.y is None):
        raise ValueError("移动节点时请同时指定 x 和 y。")
    for key in ("display_name", "annotation", "x", "y"):
        value = getattr(edit, key)
        if value is not None:
            node[key] = value.strip() if isinstance(value, str) else value


def apply_patch(name: str, source: dict, patch: Patch) -> tuple[dict, list[str]]:
    graph = deepcopy(source)
    if patch.settings is not None:
        from mainapp.script_engine.project import workflow_id
        settings = graph.setdefault("settings",{})
        settings.update(patch.settings.model_dump(exclude_unset=True,exclude_none=True))
        if "capture_default" in patch.settings.model_fields_set and patch.settings.capture_default is None:
            settings.pop("capture_default",None)
        settings.setdefault("workflow_id",workflow_id(name,source))
    if patch.scene_changes:
        from mainapp.script_engine import scenes
        from mainapp.script_engine.project import check_versions, workflow_id
        current = source.get("settings",{})
        items = scenes.definitions(current)
        seen = set()
        for change in patch.scene_changes:
            key = change.scene_id
            if key in seen or change.expected_revision!=items.get(key,{}).get("revision",0):
                raise ValueError(f"REVISION_CONFLICT 场景 {key} 重复或版本已变化")
            seen.add(key)
            if change.value is None:
                if key not in items:
                    raise ValueError(f"未找到场景 {key}")
                del items[key]
            else:
                if change.value.scene_id!=key:
                    raise ValueError("请保持 scene_id 不变，复制时使用新 ID")
                items[key] = change.value.model_dump(exclude_none=True,exclude_unset=True)
        graph.setdefault("settings",{})["scenes"] = list(items.values())
        graph["settings"].setdefault("workflow_id",workflow_id(name,source))
        check_versions(current,graph["settings"])
    nodes, edges = graph["nodes"], graph["edges"]
    by_id = {n["id"]: n for n in nodes}
    if len(nodes) != len(by_id):
        raise ValueError("原图节点 ID 重复，请先在编辑器中核对。")
    targets = patch.remove_nodes + [e.id for e in patch.update_nodes]
    if len(set(targets)) != len(targets) or set(targets) - by_id.keys():
        raise ValueError("待改节点不存在或重复操作同一节点。")
    if any(n.id in by_id for n in patch.add_nodes):
        raise ValueError("新增节点 ID 必须与原图不同。")
    for edge in patch.remove_edges:
        key = edge_key(edge.model_dump(by_alias=True))
        found = next((e for e in edges if edge_key(e) == key), None)
        if found is None:
            raise ValueError(f"未找到连线 {key}。")
        edges.remove(found)
    removed = set(patch.remove_nodes)
    if removed:
        nodes[:] = [n for n in nodes if n["id"] not in removed]
        edges[:] = [e for e in edges if not any(node in removed for node, _ in edge_key(e))]
        for group in graph.get("groups", []):
            if "child_node_ids" in group:
                group["child_node_ids"] = [i for i in group["child_node_ids"] if i not in removed]

    ids = {v for n in source["nodes"] for v in (n.get("card_id"), *n.get("params", {}).get("成员ID", []))}
    for edit in patch.update_nodes:
        node = by_id[edit.id]
        previous = node["params"].get("成员ID", [])
        _apply_node(node, edit, ids)
        if node["type"] in ("场景","调用"):
            from mainapp.script_engine.scenes import ports
            from mainapp.script_engine.contracts import result_ports
            remaining = set((ports if node["type"]=="场景" else result_ports)(node["params"]))
            lost = [edge_key(e) for e in edges if e["from"]["node"]==edit.id and e["from"]["port"] not in remaining]
            if lost:
                raise ValueError(f"节点 {edit.id} 移除分支会断开连线 {lost}，请先用 remove_edges 明确移除")
        current = node["params"].get("成员ID", [])
        if previous and previous != current:
            for edge in edges:
                for endpoint in (edge["from"], edge["to"]):
                    if endpoint["node"] != edit.id:
                        continue
                    member = re.fullmatch(r"#(\d+) (参数|条件)", endpoint["port"])
                    if not member:
                        continue
                    i = int(member[1]) - 1
                    if not 0 <= i < len(previous) or previous[i] not in current:
                        raise ValueError(f"节点 {edit.id} 的 {endpoint['port']} 仍有连线，请先明确移除连线。")
                    endpoint["port"] = f"#{current.index(previous[i])+1} {member[2]}"
    new = [n.model_dump() for n in patch.add_nodes]
    initialize_nodes(name, new, ids)
    right = max((n.get("x", 0) for n in nodes), default=-340)
    for node in new:
        if (node["x"] is None) != (node["y"] is None):
            raise ValueError("新增节点请同时提供 x、y 或同时省略。")
        if node["x"] is None:
            right += 340.0
            node.update(x=right, y=0.0)
        else:
            right = max(right, node["x"])
        nodes.append(node)
    for edge in patch.add_edges:
        data = edge.model_dump(by_alias=True)
        if not data["params"]:
            data.pop("params")
        edges.append(data)

    all_ids = [v for n in nodes for v in (n.get("card_id"), *n.get("params", {}).get("成员ID", [])) if v]
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("存在重复的卡片或成员标识。")
    warnings = check_existing(name, graph, relayout=patch.relayout)
    return graph, warnings


def difference(before: dict, after: dict) -> dict:
    old = {n["id"]: n for n in before["nodes"]}
    new = {n["id"]: n for n in after["nodes"]}
    a, b = (Counter(fingerprint(e) for e in graph["edges"]) for graph in (before, after))
    delta = {}
    changes_in_settings = sorted(k for k in before.get("settings",{}).keys()|after.get("settings",{}).keys()
                                 if before.get("settings",{}).get(k)!=after.get("settings",{}).get(k))
    if changes_in_settings:
        delta["settings"] = changes_in_settings
    if "triggers" in changes_in_settings:
        def label(g):
            return {r["trigger_id"]:r for r in g.get("settings",{}).get("triggers",[])}
        first,second = label(before),label(after)
        delta["triggers"] = dict(added=sorted(second.keys()-first.keys()),removed=sorted(first.keys()-second.keys()),
            updated=sorted(i for i in first.keys()&second.keys() if first[i]!=second[i]),
            enabled=[k for k,r in second.items() if r.get("enabled")],apply="next_session")
    if "watchdog" in changes_in_settings:
        from mainapp.script_engine import watchdog_rules
        cfg = after.get("settings",{}).get("watchdog",{})
        delta["watchdog"] = dict(enabled=bool(cfg.get("enabled")),apply="next_session",
            watch_window=watchdog_rules.window_required(after.get("settings",{})),
            rules=watchdog_rules.effective(cfg),recovery=deepcopy(cfg.get("recovery")))
    if before.get("settings",{}).get("scenes",[]) != after.get("settings",{}).get("scenes",[]):
        from .workflow import library
        from mainapp.script_engine.project import changes, Project, workflow_id
        keys = changes(before.get("settings",{}),after.get("settings",{}))
        project = Project(library())
        refs = project.refs()
        owner = workflow_id(str(next(iter(old.values()),{}).get("workflow","")),before)
        delta.update(scenes=keys, affected={key:refs.get((owner,key),[]) for key in keys},
                     unreadable=project.failed)
    return {**delta, "added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
            "updated": sorted(i for i in old.keys() & new.keys() if fingerprint(old[i]) != fingerprint(new[i])),
            "added_edges": sum((b - a).values()), "removed_edges": sum((a - b).values())}
