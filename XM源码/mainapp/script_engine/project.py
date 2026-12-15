"""Read only saved native graphs from the current workflow library, by stable identity."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from typing import Mapping

from . import scenes

EDITABLE = frozenset({'scenes','workflow_id','contract','modules','timeout_ms','triggers','monitor_target','watchdog'})


def fingerprint(graph):
    from json import dumps
    return sha256(dumps(graph,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()).hexdigest()


def workflow_id(name, graph):
    value = graph.get("settings",{}).get("workflow_id")
    if value:
        return scenes.identifier(value,"workflow_id")
    # Old graphs have persistent card IDs even after renaming. Ambiguities always fail closed.
    start = next((n for n in graph["nodes"] if n.get("type")=="启停"),{})
    stable = start.get("card_id")
    identity = "card/"+str(stable) if stable else "legacy/"+name.casefold()
    return "wf_"+sha256(identity.encode("utf-8")).hexdigest()[:32]


@dataclass(frozen=True)
class Entry:
    name: str
    graph: dict
    directory: Path
    revision: str

    @property
    def id(self):
        return workflow_id(self.name,self.graph)

    @property
    def settings(self):
        return self.graph.get("settings") or {}


class Project:
    """One dependency resolution pass. Never mixes a child from the editor draft cache."""
    def __init__(self, root):
        self.root = Path(root) if root else None
        self.entries = []
        self.failed = []
        self.by_id = defaultdict(list)
        self.loaded = False
        self.embedded = {}
        self.selected = {}
        self.plans = {}
        self.compiled = 0

    def mount(self,settings,directory):
        from mainapp.xm_control.documents import validate_name
        modules = settings.get("modules",[])
        if not isinstance(modules,list) or len(modules)>128:
            raise ValueError("settings.modules 应为最多 128 个随图保存的依赖")
        seen = set()
        for module in modules:
            scenes.strict(module,{"name","graph","revision","isolated"},"模块快照")
            name,graph = module.get("name"),module.get("graph")
            validate_name(name)
            if not isinstance(graph,dict) or not isinstance(graph.get("settings",{}),dict):
                raise ValueError(f"模块 {name} 缺少图或设置")
            if not all(isinstance(graph.get(k),list) for k in ("nodes","edges")):
                raise ValueError(f"模块 {name} 缺少节点或连线")
            key = scenes.identifier(graph.get("settings",{}).get("workflow_id"),"模块 workflow_id")
            digest = fingerprint(graph)
            if module.get("revision",digest)!=digest:
                raise ValueError(f"REVISION_CONFLICT 模块 {name} 快照校验失败")
            if key in seen or key in self.embedded and self.embedded[key].graph!=graph:
                raise ValueError(f"模块 {key} 有重复或冲突版本")
            seen.add(key)
            source = Path(directory or ".")
            if module.get("isolated"):
                from .bundle import folder
                from mainapp.xm_control.documents import _regular
                source = source/folder(key)
                if source.is_absolute():
                    for entry in (source.parent,source):
                        _regular(entry,folder=True)
            self.embedded[key] = Entry(name,deepcopy(graph),source,digest)
            if len(self.embedded)>128:
                raise ValueError("嵌套模块超过 128 项")

    def scan(self):
        if self.loaded:
            return self
        if not self.root or not self.root.is_absolute():
            raise ValueError("跨工作流引用需要本机工作流库")
        from mainapp.xm_control import documents
        for row in documents.list_documents(self.root):
            name = row["name"]
            try:
                doc = documents.read(self.root,name)
                entry = Entry(name,doc.graph,doc.path.parent,doc.revision)
                self.by_id[entry.id].append(entry)
                self.entries.append(entry)
            except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError):
                self.failed.append(name)
        self.loaded = True
        return self

    def resolve(self, key):
        if key in self.embedded:
            selected = self.embedded[key]
        else:
            choices = self.scan().by_id.get(key,())
            if not choices:
                raise ValueError(f"工作流 ID {key} 不存在或读取失败")
            if len(choices)!=1:
                raise ValueError(f"工作流 ID {key} 重复，需核对 {', '.join(e.name for e in choices)}")
            selected = choices[0]
        previous = self.selected.setdefault(key,selected)
        if (previous.directory,previous.revision)!=(selected.directory,selected.revision):
            raise ValueError(f"同一运行中的工作流 {key} 存在不同来源或版本")
        return selected

    def refs(self):
        all_refs = defaultdict(list)
        for entry in self.scan().entries:
            watchdog = entry.settings.get("watchdog",{})
            rec = watchdog.get("recovery",{}) if isinstance(watchdog,Mapping) else {}
            if isinstance(rec,Mapping):
                for field in ("scene_id","resume_scene_id"):
                    if rec.get(field):
                        all_refs[entry.id,str(rec[field])].append(dict(name=entry.name,
                            node_id="wd_recovery",branch_id=field))
            rules = entry.settings.get("triggers",[])
            for rule in rules if isinstance(rules,list) else ():
                if isinstance(rule,Mapping):
                    for field in ("scene_id","resume_scene_id"):
                        if rule.get(field):
                            all_refs[entry.id,str(rule[field])].append(dict(name=entry.name,
                                node_id="tg_"+str(rule.get("trigger_id","")),branch_id=field))
            for node in entry.graph.get("nodes",[]):
                if not isinstance(node,Mapping) or node.get("type")!="场景":
                    continue
                params = node.get("params")
                rows = params.get("candidates",[]) if isinstance(params,Mapping) else []
                for row in rows if isinstance(rows,list) else ():
                    if not isinstance(row,Mapping):
                        continue
                    key = str(row.get("source_id",entry.id)),str(row.get("scene_id"))
                    all_refs[key].append(dict(name=entry.name,node_id=node.get("id"),branch_id=row.get("branch_id")))
        return all_refs


def resolve_scenes(settings, nodes, script_dir, project=None):
    """Snapshot only definitions actually needed by a node. No disk scan for local graphs."""
    local = scenes.definitions(settings)
    directory = Path(script_dir) if script_dir else None
    project = project or Project(directory.parent if directory else None)
    result = {}
    for key,node in nodes.items():
        if node.node_type != "场景":
            continue
        try:
            params = node.params
            scenes.validate(params)
            definitions = result[key] = {}
            for row in params["candidates"]:
                if not row.get("enabled",True):
                    continue
                owner,defs = directory,local
                if row.get("source_id") and row["source_id"]!=settings.get("workflow_id"):
                    doc = project.resolve(row["source_id"])
                    owner,defs = doc.directory, scenes.definitions(doc.settings)
                scene = defs.get(row["scene_id"])
                if not scene:
                    raise ValueError(f"场景 {row['scene_id']} 已失效，请重新指定，原连线保持不变")
                if row.get("revision",scene["revision"])!=scene["revision"]:
                    raise ValueError(f"REVISION_CONFLICT 场景 {row['scene_id']} 当前为版本 {scene['revision']}")
                definitions[row["branch_id"]] = (deepcopy(scene), str(owner or ""))
        except (ValueError,KeyError,TypeError) as exc:
            raise ValueError(f"节点 {key} 的场景配置无效，{exc}") from exc
    return result


def changes(before, after):
    old,new = scenes.definitions(before),scenes.definitions(after)
    return sorted(key for key in old.keys()|new.keys() if old.get(key)!=new.get(key))


def check_versions(before,after):
    old = scenes.definitions(before)
    new = scenes.definitions(after)
    for key in changes(before,after):
        if key not in new:
            continue
        expected = old.get(key,{}).get("revision",0)+1
        if new[key].get("revision")!=expected:
            raise ValueError(f"REVISION_CONFLICT 场景 {key} 必须提交版本 {expected}")
