"""Resolve a frozen call graph before any execution. Names are for display only."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from collections import defaultdict
from types import MappingProxyType

from . import contracts as spec
from .errors import GraphCompileError
from .project import Project, workflow_id, fingerprint


def graph_id(name,graph):
    try:
        return workflow_id(name,graph)
    except (AttributeError,TypeError,KeyError,ValueError):
        return ""


def environment(snapshot,name,directory,settings,project,chain):
    project = project or Project(Path(directory).parent if directory else None)
    identity = graph_id(name,snapshot)
    chain = (*chain,(identity,name))
    if len(chain)>9 or any(key==identity for key,_ in chain[:-1]):
        reason = "调用嵌套超过 8 层" if len(chain)>9 else "检测到循环调用"
        raise ValueError(reason+"　"+" → ".join(title for _,title in chain))
    if settings.get("modules") is not None:
        project.mount(settings,directory)
    return project,chain


def direct(graph):
    starts = [n for n in graph.get("nodes",[]) if isinstance(n,dict) and n.get("type")=="启停"]
    return len(starts)==1 and starts[0].get("params",{}).get("启停控制")=="直接启动"


def links(graph):
    for node in graph.get("nodes",[]):
        if isinstance(node,dict) and node.get("type")=="调用":
            yield str(node["id"]),node.get("params",{})
    from . import trigger_rules
    yield from trigger_rules.links(graph.get("settings",{}))


def walk(graph,root,*,prefix="",project=None,seen=(),directory=""):
    """Traverse only reachable references, including nested references for white-box checks."""
    project = project or Project(root)
    old = project.embedded
    project.embedded = dict(old)
    try:
        project.mount(graph.get("settings",{}),directory)
        for key,p in links(graph):
            target = p.get("workflow_id")
            if not target or target in seen or len(seen)>=8:
                raise ValueError(f"调用 {prefix}{key} 循环、引用缺失或深度超过 8")
            item = project.resolve(target)
            path = prefix+key
            yield path,item
            yield from walk(item.graph,root,prefix=path+"/",project=project,seen=(*seen,target),directory=item.directory)
    finally:
        project.embedded = old


def writes(kind,params):
    if kind=="顺序":
        details = params.get("成员设置",[])
        return any(writes(k,details[i] if i<len(details) else {}) for i,k in enumerate(params.get("成员",[])))
    return kind in spec.WRITES or (kind in ("图片","OCR","变化","颜色") and bool(params.get("正则点击")))


def write_effect(graph):
    return any(writes(n["type"],n.get("params",{})) for n in graph.get("nodes",[]))


def preflight_assets(graph,directory):
    """Reject missing dependencies even when a branch would not be taken in a test."""
    from mainapp.xm_control.scene_probe import resources
    for node in graph.get("nodes",[]):
        name,p = node["type"],node.get("params",{})
        checks = [(name,p)]
        if name in ("组合","顺序"):
            checks = list(zip(p.get("成员",[]),p.get("成员设置",[])))
        for kind,params in checks:
            if kind=="图片":
                if not params.get("图片列表") and not params.get("YOLO模型"):
                    raise ValueError(f"节点 {node['id']} 缺少模板或模型")
                resources({"recognizers":[{"type":"图片","params":params}]},directory)
            elif kind=="变化" and params.get("侦测类型") in ("图片","YOLO"):
                for cond in ("基础条件","目标条件"):
                    block = params.get(cond)
                    if block and (block.get("图片列表") or block.get("YOLO模型")):
                        resources({"recognizers":[{"type":params["侦测类型"],"params":block}]},directory)


def _load(item,project,chain):
    from .compiler import compile_workflow
    from mainapp.xm_control.scene_probe import resources
    if not direct(item.graph):
        raise ValueError(f"「{item.name}」需要唯一的直接启动入口，子工作流不注册热键")
    if any(item.id==k for k,_ in chain):
        raise ValueError("循环调用　"+" → ".join([n for _,n in chain]+[item.name]))
    if len(chain)>8:
        raise ValueError("调用嵌套超过 8 层　"+" → ".join([n for _,n in chain]+[item.name]))
    cache = (item.id,item.revision)
    if cache not in project.plans:
        project.compiled += 1
        if project.compiled>128:
            raise ValueError("引用工作流超过 128 份")
        old = project.embedded
        project.embedded = dict(old)
        try:
            preflight_assets(item.graph,item.directory)
            plan = compile_workflow(item.graph,item.name,str(item.directory),_project=project,
                                    _chain=chain,_revision=item.revision)
            for definitions in plan.scene_refs.values():
                for scene,directory in definitions.values():
                    resources(scene,directory)
        except GraphCompileError as exc:
            raise ValueError(f"「{item.name}」" + "，".join(x.message for x in exc.issues[:8])) from exc
        finally:
            project.embedded = old
        project.plans[cache] = plan
    plan = project.plans[cache]
    if len(chain)+plan.depth>8:
        raise ValueError(f"调用 {item.name} 嵌套超过 8 层")
    return plan


def resolve(snapshot,nodes,edges,settings,project,chain,directory='',scene_refs=None):
    signature = spec.contract(settings)
    locals_ = {k:v["type"] for k,v in spec.schema(signature,"inputs").items()}
    checkpoints,children,outputs = {},{},{}
    returns = []
    for key,node in nodes.items():
        kind,p = node.node_type,node.params
        try:
            if kind=="调用":
                spec.call_options(p)
                if any(p["workflow_id"]==v for v,_ in chain):
                    dest = next(n for v,n in chain if p["workflow_id"]==v)
                    raise ValueError("循环调用　"+" → ".join([n for _,n in chain]+[dest]))
                item = project.resolve(p["workflow_id"])
                if p.get("revision",item.revision)!=item.revision:
                    raise ValueError(f"REVISION_CONFLICT「{item.name}」版本已变化")
                plan = _load(item,project,chain)
                children[key] = plan
                target = spec.contract(plan.settings)
                if p.get("retries") and plan.writes:
                    raise ValueError("子流程含外部动作，不能自动重试。请在确认结果后显式编排")
                if set(p.get("results",[]))-set(target.get("results",[])):
                    raise ValueError(f"results 引用了「{item.name}」未声明的业务结果")
                fields = spec.schema(target,"outputs")
                for name,alias in p.get("outputs",{}).items():
                    if name not in fields:
                        raise ValueError(f"outputs.{name} 不在「{item.name}」的输出声明中")
                    field = fields[name]["type"]
                    if alias in locals_ and locals_[alias]!=field:
                        raise ValueError(f"outputs.{name} 类型与变量 {alias} 不符")
                    locals_[alias] = field
                    outputs.setdefault(alias,set()).add(key)
            if kind=="返回":
                returns.append(key)
            if kind=="进度":
                spec.progress_options(p)
                if p.get("checkpoint_id"):
                    checkpoint = p["checkpoint_id"]
                    if checkpoint in checkpoints:
                        raise ValueError(f"检查点 {checkpoint} 重复")
                    checkpoints[checkpoint] = key
        except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,ImportError) as exc:
            raise ValueError(f"节点 {key}（{kind}）{exc}") from exc

    if (signature.get("outputs") or signature.get("results")) and not returns:
        raise ValueError("入口声明了输出或业务结果，请在结束位置添加返回卡")
    from . import trigger_rules,watchdog_rules
    definitions = trigger_rules.validate(settings,checkpoints)
    if "watchdog" in settings:
        definitions.update(watchdog_rules.validate(settings,checkpoints))
        watchdog_rules.validate_scope(settings,nodes,children,chain[-1][0],scene_refs or {})
    monitor_refs = {k:(deepcopy(v),str(directory or "")) for k,v in definitions.items()}
    if monitor_refs:
        from mainapp.xm_control.scene_probe import resources
        for scene,where in monitor_refs.values():
            resources(scene,Path(where))
    # Only the root schedules listeners. Resolve all handler edges for cycle, asset and authorization checks.
    ids = {chain[-1][0]}
    for child in children.values():
        ids.add(child.workflow_id)
        ids.update(p.workflow_id for key,p in traverse(child) if not any(s.startswith("tg_") or s==watchdog_rules.HANDLER for s in key.split("/")))
    for row in settings.get("triggers",[]):
        missing = set(row.get("workflow_ids",()))-ids
        if missing:
            raise ValueError(f"触发器 {row['trigger_id']} 的作用范围不在当前调用树内 {sorted(missing)}")
    for key,p in trigger_rules.links(settings):
        try:
            target_id = p["workflow_id"]
            if any(target_id==v for v,_ in chain):
                dest = next(n for v,n in chain if target_id==v)
                raise ValueError("循环调用　"+" → ".join([n for _,n in chain]+[dest]))
            item = project.resolve(target_id)
            if p.get("revision",item.revision)!=item.revision:
                raise ValueError(f"REVISION_CONFLICT「{item.name}」版本已变化")
            handler = _load(item,project,chain)
            target = spec.contract(handler.settings)
            spec.resolve(p.get("inputs",{}),spec.schema(target,"inputs"),"inputs")
            if p.get("result","") not in (target.get("results") or [""]):
                raise ValueError("请指定处理器约定的成功业务结果")
            if key in children:
                raise ValueError("处理器编号重复")
            if key==watchdog_rules.HANDLER and handler.writes and settings["watchdog"]["recovery"].get("attempts",1)>1:
                raise ValueError("包含外部动作的恢复流程不能自动重试")
            children[key] = handler
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            raise ValueError(f"处理器 {key} {exc}") from exc
    incoming = defaultdict(list)
    if children or returns or any(n.params.get("bindings") for n in nodes.values()):
        for edge in edges:
            if not edge.is_loop_back:
                incoming[edge.target_node].append(edge.source_node)
        # Limit available aliases to upstream calls. A failed call clears them at runtime.
        given = set(spec.schema(signature,"inputs"))
        for key,node in nodes.items():
            p,kind = node.params,node.node_type
            if kind not in ("调用","返回") and not p.get("bindings"):
                continue
            ancestors = set()
            todo = list(incoming[key])
            while todo:
                v = todo.pop()
                if v not in ancestors:
                    ancestors.add(v)
                    todo.extend(incoming[v])
            available = {k:t for k,t in locals_.items() if k in given or outputs.get(k,set()) & ancestors}
            try:
                if kind=="调用":
                    target = spec.contract(children[key].settings)
                    spec.resolve(p.get("inputs",{}),spec.schema(target,"inputs"),"inputs",symbols=available)
                elif kind=="返回":
                    spec.validate_return(p,signature,available)
                spec.bind(node,None,available)
            except ValueError as exc:
                raise ValueError(f"节点 {key}（{kind}）{exc}") from exc
    return dict(children=MappingProxyType(children),checkpoints=MappingProxyType(checkpoints),
                monitor_refs=MappingProxyType(monitor_refs),
                depth=max((1+c.depth for c in children.values()),default=0),
                writes=write_effect(snapshot) or any(c.writes for c in children.values()))


def describe(plan):
    return dict(workflow_id=plan.workflow_id,name=plan.script_name,revision=plan.revision,
                **spec.metadata(spec.contract(plan.settings)),depth=plan.depth,writes=plan.writes,
                dependencies=[dict(node_id=key,workflow_id=p.workflow_id,name=p.script_name,revision=p.revision)
                              for key,p in plan.children.items()])


def traverse(plan,path=""):
    for key,child in plan.children.items():
        yield path+key,child
        yield from traverse(child,path+key+"/")


def copy_settings(settings,kind,params):
    result = {}
    if settings.get("contract"):
        result["contract"] = deepcopy(settings["contract"])
    if kind=="调用":
        by_id = {m["graph"]["settings"]["workflow_id"]:m for m in settings.get("modules",[])}
        used,todo = {},[params.get("workflow_id")]
        while todo:
            key = todo.pop()
            if key in by_id and key not in used:
                used[key] = by_id[key]
                todo.extend(r.get("workflow_id") for _,r in links(by_id[key]["graph"]))
        if used:
            result["modules"] = deepcopy(list(used.values()))
    return result


def paste_settings(scene,values):
    if not values:
        return
    spec.strict(values,{"contract","modules"},"剪贴板依赖")
    settings = deepcopy(getattr(scene,"workflow_settings",{}))
    if values.get("contract") and not settings.get("contract"):
        spec.contract(values)
        settings["contract"] = values["contract"]
    if values.get("modules"):
        current = Project(None)
        current.mount(settings,None)
        current.mount(values,None)
        for module in values["modules"]:
            if module not in settings.get("modules",[]):
                settings.setdefault("modules",[]).append(module)
    scene.workflow_settings = settings
