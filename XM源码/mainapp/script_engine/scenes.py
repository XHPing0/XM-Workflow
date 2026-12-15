"""Scene definitions and deterministic single-winner selection. No input services."""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Mapping

from .combination import Combination, validate as validate_group

PORTS = ("未知画面", "超时", "采集失败")
LIMITS = {"poll_ms": (10,60000,200), "timeout_ms": (1,86400000,15000),
          "cooldown_ms": (0,86400000,0)}
BRANCH = {"priority": (-1000000,1000000,0), "confirm_frames": (1,1000,1), "hold_ms": (0,3600000,0)}
KINDS = ("颜色","图片","OCR","YOLO")
SCENE_KEYS = {"scene_id","name","revision","target_profile","recognizers","assets","operator","min_hits","negate"}
ID_PATTERN = r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}"


def identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(ID_PATTERN, value):
        raise ValueError(f"{label} 需要 1 至 64 位字母、数字、中文、下划线或短横线")
    return value


def bounded(params, key, spec):
    lo,hi,default = spec
    x = params.get(key, default)
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError(f"{key} 应为 {lo} 到 {hi} 的整数")
    return x


def strict(data, keys, label):
    if not isinstance(data, Mapping):
        raise ValueError(f"{label} 必须是对象")
    extra = set(data)-set(keys)
    if extra:
        raise ValueError(f"{label} 包含未知字段 {sorted(extra,key=str)}")


def port(key):
    return "场景·"+key


def ports(params):
    rows = params.get("candidates")
    ids = [r.get("branch_id") for r in rows[:32] if isinstance(r,Mapping)] if isinstance(rows,list) else []
    return tuple(dict.fromkeys(port(i) for i in ids if isinstance(i,str) and re.fullmatch(ID_PATTERN,i))) + PORTS


def validate(params):
    for key, spec in LIMITS.items():
        bounded(params,key,spec)
    if params.get("on_no_match","wait") not in ("wait","unknown"):
        raise ValueError("on_no_match 应为 wait 或 unknown")
    if params.get("tie_breaker","list_order") != "list_order":
        raise ValueError("tie_breaker 仅支持 list_order")
    if params.get("识别模式","前台模式") not in ("前台模式","后台模式"):
        raise ValueError("识别模式无效")
    rows = params.get("candidates")
    if not isinstance(rows,list) or not 1 <= len(rows) <= 32:
        raise ValueError("candidates 需要 1 至 32 个候选")
    seen = set()
    for i,r in enumerate(rows):
        where = f"candidates[{i}]"
        strict(r, {"branch_id","scene_id","source_id","revision","enabled","label",*BRANCH},where)
        key = identifier(r.get("branch_id"),where+".branch_id")
        identifier(r.get("scene_id"),where+".scene_id")
        if not isinstance(r.get("label",""),str) or len(r.get("label",""))>80:
            raise ValueError(f"{where}.label 最多 80 个字符")
        if key in seen:
            raise ValueError(f"{where}.branch_id 重复 {key}")
        seen.add(key)
        if "source_id" in r:
            identifier(r["source_id"],where+".source_id")
        if "revision" in r:
            bounded(r,"revision",(1,2147483647,1))
        if type(r.get("enabled",True)) is not bool:
            raise ValueError(f"{where}.enabled 需要布尔值")
        for k,spec in BRANCH.items():
            bounded(r,k,spec)
    if not any(r.get("enabled",True) for r in rows):
        raise ValueError("candidates 至少启用一个候选")


def validate_scene(s):
    strict(s,SCENE_KEYS,"scene")
    key = identifier(s.get("scene_id"),"scene_id")
    if not isinstance(s.get("name"),str) or not 1 <= len(s["name"].strip()) <= 80:
        raise ValueError(f"场景 {key} 需要 1 至 80 个字符的名称")
    bounded(s,"revision",(1,2147483647,None))
    profile = s.get("target_profile",{})
    strict(profile,{"width","height","dpi"}, "target_profile")
    for field in profile:
        bounded(profile,field,(1,65535,None))
    assets = s.get("assets",[])
    if not isinstance(assets,list) or len(assets)>256 or not all(isinstance(a,str) and 0<len(a)<=1024 for a in assets):
        raise ValueError(f"场景 {key} assets 应列出本机素材引用")
    rows = s.get("recognizers")
    if not isinstance(rows,list) or not 1 <= len(rows) <= 32:
        raise ValueError(f"场景 {key} recognizers 需要 1 至 32 个条件")
    validate_group(s,len(rows))
    if s.get("operator") == "sequence":
        raise ValueError("同帧场景不能使用跨帧顺序组合，请用后续场景卡")
    for i, rec in enumerate(rows):
        where = f"场景 {key} recognizers[{i}]"
        strict(rec,{"type","params"},where)
        kind,p = rec.get("type"),rec.get("params")
        if kind not in KINDS or not isinstance(p,dict):
            raise ValueError(f"{where} 仅支持独立的图片、颜色、OCR、YOLO 条件")
        if p.get("使用传入参数") or any(p.get(k) == "屏幕" for k in ("识别范围坐标系","图片范围坐标系")):
            raise ValueError(f"{where} 请使用固定客户区坐标")
        yolo = kind=="YOLO" or "YOLO模型" in (p.get("截图模式"),p.get("识别引擎"))
        if kind=="颜色" and (not p.get("颜色") or not (p.get("坐标") or p.get("识别范围"))):
            raise ValueError(f"{where} 缺少颜色或取色位置")
        if kind=="OCR" and (not p.get("识别文本") or p.get("操作模式")=="提取文字"):
            raise ValueError(f"{where} OCR 需使用文本判断")
        if kind in ("OCR","图片") and not yolo and not p.get("识别范围"):
            raise ValueError(f"{where} 缺少识别范围")
        if yolo and not p.get("YOLO模型"):
            raise ValueError(f"{where} 缺少 YOLO模型")
        if kind=="图片" and not yolo:
            items = p.get("图片列表")
            if not isinstance(items,list) or not items or not all(
                    isinstance(item,dict) and isinstance(item.get("saved_path"),str) and item["saved_path"]
                    for item in items):
                raise ValueError(f"{where} 图片列表缺少模板路径")
    return key


def definitions(settings):
    rows = settings.get("scenes",[])
    if "workflow_id" in settings:
        identifier(settings["workflow_id"],"workflow_id")
    if not isinstance(rows,list) or len(rows)>512:
        raise ValueError("settings.scenes 应为最多 512 个场景的数组")
    items = {}
    for item in rows:
        key = validate_scene(item)
        if key in items:
            raise ValueError(f"场景 {key} 重复")
        items[key] = deepcopy(item)
    return items


def from_card(key, name, kind, params, revision=1):
    result = dict(scene_id=key,name=name,revision=revision,assets=[],target_profile={},recognizers=[])
    if kind == "组合":
        kinds = params.get("成员",[])
        values = params.get("成员设置",[])
        if len(kinds)!=len(values):
            raise ValueError("组合成员设置不完整")
        for field in ("operator","min_hits","negate"):
            if field in params:
                result[field] = deepcopy(params[field])
    else:
        kinds,values = [kind],[params]
    for node_type,p in zip(kinds,values):
        p = deepcopy(p)
        for field in list(p):
            if field in {"目标窗口","绑定目标窗口","循环设置","post_wait"} or "点击" in field:
                p.pop(field)
        result["recognizers"].append(dict(type=node_type,params=p))
        if node_type in ("图片","YOLO"):
            result["assets"].extend(t["saved_path"] for t in p.get("图片列表",[]) if t.get("saved_path"))
            if p.get("YOLO模型"):
                result["assets"].append(p["YOLO模型"])
    validate_scene(result)
    return result


def combine(scene, members):
    decision = Combination(scene,len(members)).step([r.get("matched") for r in members],1,0)
    best = next((m for m,hit in zip(members,decision["effective"]) if hit and m.get("matched")), {})
    return dict(matched=decision["matched"], members=members, point=best.get("point"),
                box=best.get("box"),score=best.get("score"), threshold=best.get("threshold"))


class Selector:
    """Keep confirmation history per stable branch. A pending higher layer masks lower ones."""
    def __init__(self, params):
        validate(params)
        self.params = params
        self.rows = sorted((r for r in params["candidates"] if r.get("enabled",True)),
                           key=lambda r: -r.get("priority",0))
        self.timeout = params.get("timeout_ms",15000)
        self.interval = params.get("poll_ms",200)
        self.stream = self.last = self.now = None
        self.counts = {}
        self.report = {}

    def reset(self):
        self.counts.clear()
        self.last = None

    def finish(self, status, t, reason, **more):
        out = dict(status=status,elapsed_ms=round(t,3),reason=reason,matched=status=="matched",
                   output_port={"timeout":"超时","unknown":"未知画面","unavailable":"采集失败"}.get(status),
                   retry_count=0,**more)
        if status == "matched":
            out["output_port"] = port(out["branch_id"])
        self.report = out
        return out

    def tick(self, frame, t, observations, stream="virtual", *, valid=True, cooldown=False):
        if self.now is not None and t < self.now:
            raise ValueError("场景时间倒退")
        self.now = t
        if t>=self.timeout:
            return self.finish("timeout",t,"deadline")
        if self.stream != stream:
            self.reset()
            self.stream = stream
        base = dict(stream_id=stream,frame_id=frame,candidates=[])
        if not valid or frame is None:
            self.reset()
            return self.finish("unavailable",t,"invalid_frame",**base)
        if self.last == frame or type(frame) is int and type(self.last) is int and frame < self.last:
            return self.finish("wait",t,"duplicate",**base)
        self.last = frame
        winner = None
        for row in self.rows:
            key = row["branch_id"]
            raw = observations.get(key)
            if isinstance(raw,Mapping):
                data = {k:v for k,v in raw.items() if k in ("matched","box","point","score","threshold",
                                                            "elapsed_ms","revision","error","members")}
            else:
                data = {"matched":raw}
            hit = data.get("matched")
            count,since = self.counts.get(key,(0,t))
            if hit is True:
                count += 1
                self.counts[key] = (count,since)
            else:
                count,since = 0,t
                self.counts.pop(key,None)
            confirmed = count>=row.get("confirm_frames",1) and t-since>=row.get("hold_ms",0)
            reason = "confirmed" if confirmed else "confirming" if hit else "not_matched"
            if type(hit) is not bool:
                reason = "unavailable"
            if winner and hit is True:
                reason = "lower_priority" if winner["priority"]>row.get("priority",0) else "later_in_list"
            item = dict(data, branch_id=key,scene_id=row["scene_id"],priority=row.get("priority",0),
                        confirmed=count,held_ms=round(t-since,3),reason=reason)
            base["candidates"].append(item)
            if not winner and hit is not False:
                winner = item
        if winner:
            reason = winner["reason"]
            if reason=="unavailable":
                return self.finish("unavailable",t,"recognizer_unavailable",**base)
            if reason=="confirming" or cooldown:
                return self.finish("wait",t,"cooldown" if cooldown else "confirming",**base)
            fields = {k:winner[k] for k in ("scene_id","branch_id","revision","confirmed","point","box",
                                             "threshold","score") if k in winner}
            tie = any(item["reason"]=="later_in_list" for item in base["candidates"])
            return self.finish("matched",t,"list_order" if tie else "priority",**fields,**base)
        return self.finish("unknown" if self.params.get("on_no_match")=="unknown" else "wait",
                           t,"no_match",**base)


def paste(scene, candidates, values):
    """A pasted card carries only its own local definitions. Never reinterpret a collision."""
    from hashlib import sha256
    import json
    available = definitions({"scenes":values})
    settings = deepcopy(getattr(scene,"workflow_settings",{}))
    current = definitions(settings)
    for row in candidates:
        if row.get("source_id"):
            continue
        old = row.get("scene_id")
        value = available.get(old)
        if not value:
            if old in current:
                raise ValueError(f"原场景 {old} 缺失，拒绝错误重连")
            continue
        key = old
        if key in current and current[key]!=value:
            key = "copy_"+sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:20]
            value = dict(value,scene_id=key)
            if key in current and current[key]!=value:
                raise ValueError("场景副本标识重复")
        row["scene_id"] = key
        current[key] = value
    if len(current)>512:
        raise ValueError("场景库已满")
    if current:
        settings["scenes"] = list(current.values())
        scene.workflow_settings = settings
