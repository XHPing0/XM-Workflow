"""Scene probes use only a supplied immutable frame, both live and in the editor."""
from __future__ import annotations

from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from mainapp.script_engine import telemetry
from mainapp.script_engine.cancellation import CancelledError
from mainapp.script_engine.scenes import combine, Selector, validate_scene
from mainapp.script_engine.services import recognition as native
from . import documents
from .frames import safe_template
from .probe import Probe, _region


class View:
    """The same crop API for frame-hub snapshots and user-authorized MCP frames."""
    def __init__(self,snapshot):
        self.snapshot = snapshot
        self.frame_id = snapshot.frame_id
        self.source = snapshot.source
        self.rect = [0,0,*snapshot.descriptor.rect[2:]]

    def crop(self,rect):
        return self.snapshot.crop(rect)

    def metadata(self):
        return self.snapshot.info(True)


def _local(root, directory, ref):
    value = Path(ref)
    if not value.is_absolute():
        value = (root if value.parts[:1]==(".xm-assets",) else directory)/value
    return safe_template(root,str(value))


def model(root,directory,ref):
    from mainapp.zujian import yolo_dataset as yd
    if not isinstance(ref,str) or not ref or ref.startswith(("/", "\\")) or ".." in Path(ref).parts:
        raise ValueError("YOLO 模型需要已注册的本机引用")
    base = Path(yd.models_root())
    choices = (directory/"YOLO模型",base)
    ref_path = Path(ref)
    if not ref_path.is_absolute():
        candidates = [folder/f for folder in choices for f in (ref_path,ref_path/"model.onnx")]

    else:
        candidates = [ref_path]
    for path in candidates:
        folder = next((d for d in choices if d.is_absolute() and path.is_relative_to(d)),None)
        if not folder or path.suffix.lower()!=".onnx" or any(":" in p or p.rstrip(" .")!=p
                                                             for p in path.relative_to(folder).parts):
            continue
        if not documents._regular(folder,folder=True):
            continue
        if not all(documents._regular(p,folder=True) for p in path.parents if p!=folder and p.is_relative_to(folder)):
            continue
        if documents._regular(path):
            return path
    raise ValueError("找不到工作流或本机模型库内的 ONNX 模型")


def is_yolo(item):
    p = item["params"]
    return item["type"]=="YOLO" or "YOLO模型" in (p.get("截图模式"),p.get("识别引擎"))


def resources(scene,directory):
    directory = Path(directory)
    paths = set()
    for item in scene["recognizers"]:
        p = item["params"]
        if is_yolo(item):
            paths.add(model(directory.parent,directory,p["YOLO模型"]))
        elif item["type"]=="图片":
            for row in p["图片列表"]:
                paths.add(_local(directory.parent,directory,row["saved_path"]))
    for ref in scene.get("assets",[]):
        if not any(is_yolo(item) and item["params"].get("YOLO模型")==ref for item in scene["recognizers"]):
            paths.add(_local(directory.parent,directory,ref))
    return tuple(sorted(paths))


def _detect(frame,p,directory,roi):
    path = model(directory.parent,directory,p.get("YOLO模型"))
    outcome = native._yolo_match_region({**p,"YOLO模型":str(path)},
                                        SimpleNamespace(script_dir=str(directory)),frame.crop(roi))
    if not isinstance(outcome,dict) or outcome.get("error"):
        raise ValueError(str((outcome or {}).get("error","YOLO 识别失败")))
    hit = next(iter(outcome.get("hits",())),None)
    box = point = None
    if hit:
        x,y,w,h = map(int,hit["rect"])
        box = [x+roi[0],y+roi[1],w,h]
        point = [box[0]+w//2,box[1]+h//2]
    return dict(matched=bool(hit)!=bool(p.get("反向判断")),box=box,point=point,
                score=hit.get("score") if hit else None,threshold=hit.get("threshold") if hit else None)


def one(probe, frame, item, directory, cache, branch):
    kind,p = item["type"],dict(item["params"])
    p.pop("目标窗口",None)
    p.update({"正则点击":False,"绑定目标窗口":False})
    roi = _region(frame,p)
    if is_yolo(item) and not roi:
        if frame.rect!=[0,0,frame.metadata().get("width"),frame.metadata().get("height")]:
            raise ValueError("请指定授权画面内的 YOLO 识别范围")
        roi = frame.rect
    scope = telemetry.active.get()
    if scope and getattr(scope,"snapshot",None) is not None:
        if not roi and kind=="颜色":
            coords = native._parse_coords(p.get("坐标",""))
            if coords:
                x,y = coords[0]
                roi = [x,y,1,1]
        if roi:
            scope.roi = tuple(roi)
            scope.emit("frame",**scope.frame,roi=list(roi),branch_id=branch)
    if is_yolo(item):
        return _detect(frame,p,directory,roi)
    if kind=="图片":
        p["图片列表"] = [{**row,"saved_path":str(_local(directory.parent,directory,row["saved_path"]))}
                       for row in p["图片列表"]]
    # The native color primitive must not request another frame from the ambient session.
    token = telemetry.active.set(None)
    try:
        data = probe.test(frame,kind,p,annotate=False,cache=cache)
    finally:
        telemetry.active.reset(token)
    best = data.get("best_hit") or data.get("best_candidate") or {}
    return dict(matched=data["matched"],point=data.get("point"),box=data.get("hit_rect") or best.get("rect"),
                score=best.get("score"),threshold=best.get("threshold"),roi=roi,
                ocr_length=len(data["text"]) if kind=="OCR" else None)


def evaluate(frame,definitions,check,probe=None):
    """A single round. Missing evidence is never a negative or an inverted match."""
    results, cache = {},{}
    for branch,(scene,path) in definitions.items():
        check()
        started = perf_counter()
        members = []
        try:
            directory = Path(path)
            profile = scene.get("target_profile",{})
            meta = frame.metadata()
            if any(meta.get(k)!=v for k,v in profile.items()):
                raise ValueError("画面尺寸或 DPI 与场景要求不符")
            probe = probe or Probe(directory.parent)
            resources(scene,directory)
            for item in scene["recognizers"]:
                check()
                try:
                    member = one(probe,frame,item,directory,cache,branch)
                except CancelledError:
                    raise
                except Exception as exc:
                    member = dict(matched=None,error=str(exc)[:180])
                members.append(member)
            result = combine(scene,members)
            if result["matched"] is None:
                result["error"] = next((m["error"] for m in members if "error" in m),"条件无法判定")
        except CancelledError:
            raise
        except Exception as exc:
            result = dict(matched=None,error=str(exc)[:180],members=members)
        result.update(revision=scene["revision"],elapsed_ms=round((perf_counter()-started)*1000,3))
        results[branch] = result
    check()
    return results


def test_once(root, frame, candidates, cancel, probe=None):
    def check():
        if cancel.is_set():
            raise CancelledError("本次场景测试已取消")
    rows,defs = [],{}
    for candidate in candidates:
        opts = dict(candidate)
        scene = opts.pop("definition")
        name = opts.pop("name",None)
        if name:
            documents.validate_name(name)
        key = validate_scene(scene)
        row = {**opts,"scene_id":key}
        rows.append(row)
        if row.get("enabled",True):
            defs[row["branch_id"]] = (scene,str(root/(name or "_draft")))
    selector = Selector(dict(candidates=rows,on_no_match="unknown"))
    result = selector.tick(frame.frame_id,0,evaluate(frame,defs,check,probe),frame.metadata().get("stream_id"))
    return dict(result,mode="single_frame",simulated=False,external_actions_executed=False,
                needs_more_frames=result["status"]=="wait",**{"frame_age_ms":frame.metadata().get("age_ms")})
