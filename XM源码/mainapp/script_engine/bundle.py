"""Package a frozen native project and only its referenced resources, without changing source graphs."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import os
import shutil
from tempfile import TemporaryDirectory

from . import dependencies,project


def folder(key):
    return Path("依赖")/sha256(key.encode()).hexdigest()[:20]


def _media(condition,directory,add):
    from mainapp.xm_control.scene_probe import is_yolo,model,_local
    from mainapp.xm_control.documents import _regular
    p = condition["params"]
    if is_yolo(condition):
        ref = p.get("YOLO模型")
        path = model(directory.parent,directory,ref)
        name = "model_"+sha256(str(path).encode()).hexdigest()[:16]
        where = Path("YOLO模型")/name
        add(path,where/"model.onnx")
        for extra in ("meta.json","model.meta.json",path.stem+".json","classes.txt","names.txt"):
            adjacent = path.parent/extra
            if _regular(adjacent):
                add(adjacent,where/extra)
        p["YOLO模型"] = name
        p.pop("图片列表",None)
        return [name]
    if condition["type"]!="图片":
        return []
    refs = []
    if not p.get("图片列表"):
        raise ValueError("缺少图片模板")
    for image in p["图片列表"]:
        path = _local(directory.parent,directory,image.get("saved_path",""))
        ref = Path("图片存储")/"依赖模板"/(sha256(path.read_bytes()).hexdigest()[:32]+path.suffix.lower())
        add(path,ref)
        image["saved_path"] = ref.as_posix()
        refs.append(ref.as_posix())
    return refs


def _graph(plan,base,files):
    from mainapp.xm_control import documents
    from mainapp.xm_control.scene_probe import resources
    from mainapp.zujian.package_builder import collect_referenced_resources
    root = Path(plan.script_dir)
    graph = deepcopy(dict(plan.snapshot))
    settings = graph.setdefault("settings",{})
    settings["workflow_id"] = plan.workflow_id
    settings.pop("modules",None)
    def add(path,rel):
        ref = base/rel
        if ref.is_absolute() or ".." in ref.parts or any(":" in part for part in ref.parts):
            raise ValueError("包内资源路径无效")
        if not documents._regular(path):
            raise ValueError(f"缺少资源 {path.name}")
        if ref in files and files[ref]!=path and files[ref].read_bytes()!=path.read_bytes():
            raise ValueError(f"包内资源重名 {ref}")
        files[ref] = path
    selected = {}
    from .trigger_rules import links
    for _,handler in links(settings):
        handler.pop("revision",None)
    def select(value,where):
        value = deepcopy(value)
        directory = Path(where)
        resources(value,directory)
        refs = []
        for rec in value["recognizers"]:
            refs += _media(rec,directory,add)
        value["assets"] = list(dict.fromkeys(refs))
        key = value["scene_id"]
        if key in selected and selected[key]!=value:
            raise ValueError(f"两个来源使用不同的场景 {key}，请先复制为独立场景")
        selected[key] = value
    for value,where in plan.monitor_refs.values():
        select(value,where)
    for node in graph["nodes"]:
        p = node.setdefault("params",{})
        kind = node["type"]
        if kind=="调用":
            p.pop("revision",None)
        if kind=="场景":
            defs = plan.scene_refs[str(node["id"])]
            for candidate in p["candidates"]:
                if not candidate.get("enabled",True):
                    continue
                select(*defs[candidate["branch_id"]])
                candidate.pop("source_id",None)
        conditions = [(kind,p)]
        if kind in ("组合","顺序"):
            conditions = list(zip(p.get("成员",[]),p.get("成员设置",[])))
        for child,params in conditions:
            if child=="图片":
                _media(dict(type=child,params=params),root,add)
            if child=="变化" and params.get("侦测类型") in ("YOLO","图片"):
                for field in ("基础条件","目标条件"):
                    if params.get(field):
                        _media(dict(type=params["侦测类型"],params=params[field]),root,add)
            if child=="录制":
                temp = {**node,"type":child,"params":params}
                found = collect_referenced_resources({"nodes":[temp]},str(root),plan.script_name,fallback=False)
                if not found:
                    raise ValueError(f"节点 {node['id']} 缺少录制资源")
                for path,rel in found:
                    add(Path(path),Path(rel))
                if params.get("录制路径"):
                    params["录制路径"] = found[0][1]
    if selected or "scenes" in settings:
        settings["scenes"] = list(selected.values())
    return graph


def prepare(plan):
    """Build the full dependency closure before the player touches its output folder."""
    files,units = {},{}
    graph = _graph(plan,Path(),files)
    for _,child in dependencies.traverse(plan):
        key = child.workflow_id
        if key in units:
            continue
        frozen = _graph(child,folder(key),files)
        units[key] = dict(name=child.script_name,graph=frozen,isolated=True,revision=project.fingerprint(frozen))
    if units:
        graph["settings"]["modules"] = list(units.values())
    return graph,[(str(src),rel.as_posix()) for rel,src in sorted(files.items())]


def standalone(plan,destination):
    """Publish a self-contained .af to a new directory only after a successful isolated compile."""
    from mainapp.xm_control.documents import MainWindow,validate_name
    from .compiler import compile_workflow
    validate_name(plan.script_name)
    destination = Path(destination)
    if destination.exists() or not destination.parent.is_dir():
        raise ValueError("请为独立工作流选择一个尚不存在的目录")
    graph,resources = prepare(plan)
    with TemporaryDirectory(dir=destination.parent,prefix=".xm-export-") as temp:
        stage = Path(temp)/plan.script_name
        stage.mkdir()
        for path,rel in resources:
            target = stage/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(path,target)
        af = stage/(plan.script_name+".af")
        af.write_bytes(MainWindow.encode_workflow(graph,encrypt=True))
        restored = MainWindow.decode_workflow(af.read_bytes())
        if restored!=graph:
            raise ValueError("导出后回读不一致")
        compile_workflow(restored,plan.script_name,str(stage))
        stage.rename(destination)
    return destination/af.name
