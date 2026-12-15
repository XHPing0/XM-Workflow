"""Validation and defaults for the optional root watchdog. No execution or file I/O."""
from __future__ import annotations

from copy import deepcopy
from . import contracts,scenes,trigger_rules

# Label, unit, lower/upper bound, initial threshold, default response for explicit rules.
RULES = {
    "window_invalid":("窗口失效","次",1,1,1,"pause"),
    "capture_unavailable":("持续无法采集","毫秒",1,86400000,3000,"pause"),
    "repeated_action":("反复操作同一目标","次",1,10000,8,"pause"),
    "repeated_node":("连续进入同一节点","次",2,10000,20,"pause"),
    "scene_cycle":("页面往返","轮",2,64,3,"pause"),
    "scene_stay":("场景停留","毫秒",1,86400000,120000,"pause"),
    "no_progress":("任务无进展","毫秒",1,86400000,180000,"pause"),
    "recognition_failed":("必需目标识别失败","次",1,10000,5,"pause"),
    "performance":("性能 P95 超限","毫秒",1,86400000,1000,"log"),
    "node_timeout":("节点运行超时","毫秒",1,86400000,60000,"pause"),
    "call_timeout":("子流程运行超时","毫秒",1,86400000,120000,"pause"),
    "workflow_timeout":("会话运行超时","毫秒",1,86400000,3600000,"stop"),
}
RESPONSES = {"log":"仅记录并通知","pause":"等待人工接管","stop":"终止会话","recover":"调用恢复流程"}
DEFAULTS = ("window_invalid","capture_unavailable","repeated_action","repeated_node","scene_cycle",
            "scene_stay","no_progress","performance")
SCOPES = ("workflow_ids","node_ids","scene_ids")
RULE_KEYS = {"rule_id","threshold","enabled","response","window","min_samples","consecutive",
             "ignore_bounded_loops","target",*SCOPES}
RECOVERY = {"handler","scene_id","resume","resume_scene_id","checkpoint_id","timeout_ms",
            "attempts","cooldown_ms","max_runs","max_age_ms"}
RECOVERY_LIMITS = dict(timeout_ms=(10,3600000,15000),attempts=(1,3,1),cooldown_ms=(0,86400000,30000),
                       max_runs=(1,1000,1),max_age_ms=(10,60000,500))
HANDLER = "wd_recovery"


def active(settings):
    return bool(settings.get("watchdog",{}).get("enabled",False))


def window_required(settings):
    spec = settings.get("watchdog",{})
    return bool(active(settings) and (spec.get("watch_window") or spec.get("recovery")))


def links(settings):
    if settings.get("watchdog",{}).get("recovery"):
        yield HANDLER,settings["watchdog"]["recovery"]["handler"]


def rules(config):
    if "rules" in config:
        return config["rules"]
    return [{"rule_id":key} for key in DEFAULTS]


def effective(config):
    result = []
    for row in rules(config):
        if not row.get("enabled",True):
            continue
        key = row["rule_id"]
        label,unit,_,_,count,policy = RULES[key]
        default = policy if key=="performance" else config.get("response",policy)
        result.append(dict({"threshold":count,"response":default,"label":label,"unit":unit,
                            "ignore_bounded_loops":True},**deepcopy(row)))
    return result


def validate(settings,checkpoints):
    cfg = settings.get("watchdog",{})
    scenes.strict(cfg,{"enabled","watch_window","response","rules","recovery"},"watchdog")
    for k in ("enabled","watch_window"):
        if type(cfg.get(k,False)) is not bool:
            raise ValueError(f"watchdog.{k} 应为布尔值")
    if cfg.get("response","pause") not in RESPONSES:
        raise ValueError("监护响应无效")
    rows = rules(cfg)
    if not isinstance(rows,list) or len(rows)>64:
        raise ValueError("watchdog.rules 最多 64 项")
    seen = set()
    for i,row in enumerate(rows):
        try:
            scenes.strict(row,RULE_KEYS,"rule")
            key = row.get("rule_id")
            if key not in RULES:
                raise ValueError("rule_id 不存在")
            scenes.bounded(row,"threshold",RULES[key][2:5])
            if row.get("response","log") not in RESPONSES:
                raise ValueError("响应策略无效")
            for k in ("enabled","ignore_bounded_loops"):
                if type(row.get(k,True)) is not bool:
                    raise ValueError(f"{k} 应为布尔值")
            for k in ("workflow_ids","scene_ids"):
                contracts.names(row.get(k,[]),k)
            paths = row.get("node_ids",[])
            if (not isinstance(paths,list) or len(paths)>128 or
                    not all(isinstance(k,str) and 1<=len(k)<=640 for k in paths) or len(paths)!=len(set(paths))):
                raise ValueError("node_ids 需要不同的节点路径")
            if key=="recognition_failed" and not paths:
                raise ValueError("请在 node_ids 指定必需的识别节点")
            if "target" in row:
                scenes.identifier(row["target"],"target")
            if key=="performance":
                size = scenes.bounded(row,"window",(3,2000,50))
                scenes.bounded(row,"min_samples",(3,size,min(size,20)))
                scenes.bounded(row,"consecutive",(1,50,3))
            elif {"window","min_samples","consecutive"}&set(row):
                raise ValueError("只有性能规则使用滑动采样窗口")
            signature = key,*(tuple(sorted(row.get(k,[]))) for k in SCOPES)
            if signature in seen:
                raise ValueError("规则与作用范围重复")
            seen.add(signature)
        except (ValueError,KeyError,TypeError) as exc:
            raise ValueError(f"watchdog.rules[{i}] {exc}") from exc
    if active(settings) and not effective(cfg):
        raise ValueError("请至少启用一条监护规则")
    needs = any(r["response"]=="recover" for r in effective(cfg))
    if "recovery" not in cfg:
        if needs:
            raise ValueError("监护恢复需要 recovery")
        return {}
    r = cfg["recovery"]
    scenes.strict(r,RECOVERY,"watchdog.recovery")
    trigger_rules.check_handler(r.get("handler"))
    for field,bounds in RECOVERY_LIMITS.items():
        scenes.bounded(r,field,bounds)
    if r.get("resume") not in ("same_scene","checkpoint"):
        raise ValueError("恢复方式应为 same_scene 或 checkpoint")
    if r["resume"]=="checkpoint" and r.get("checkpoint_id") not in checkpoints:
        raise ValueError("恢复需要已声明的根检查点")
    definitions = scenes.definitions(settings)
    keys = (r.get("scene_id"),r.get("resume_scene_id"))
    if any(not k or k not in definitions for k in keys):
        raise ValueError("恢复需要明确的前置场景和成功场景")
    if keys[0]==keys[1]:
        raise ValueError("恢复成功场景应与异常场景不同")
    return {k:definitions[k] for k in keys}


def validate_scope(settings,nodes,children,root_id,scene_refs):
    from .dependencies import traverse
    cfg = settings.get("watchdog",{})
    if not cfg:
        return
    ids,scene_ids,paths = {root_id},set(scenes.definitions(settings)),dict(nodes)
    scene_ids.update(s["scene_id"] for refs in scene_refs.values() for s,_ in refs.values())
    for key,child in children.items():
        if key.startswith("tg_") or key==HANDLER:
            continue
        for path,sub in ((key,child),*traverse(child,key+"/")):
            if any(k.startswith("tg_") or k==HANDLER for k in path.split("/")):
                continue
            ids.add(sub.workflow_id)
            scene_ids.update(scenes.definitions(sub.settings))
            scene_ids.update(s["scene_id"] for refs in sub.scene_refs.values() for s,_ in refs.values())
            paths.update({path+"/"+k:n for k,n in sub.nodes.items()})
    for row in rules(cfg):
        for k,allowed in (("node_ids",paths),("workflow_ids",ids),("scene_ids",scene_ids)):
            unknown = set(row.get(k,[]))-set(allowed)
            if unknown:
                raise ValueError(f"监护规则 {row['rule_id']} 引用了失效的 {k} {sorted(unknown)}")
        if row["rule_id"]=="recognition_failed":
            for path in row["node_ids"]:
                if paths[path].node_type not in ("图片","OCR","颜色","变化","场景","组合","稳定"):
                    raise ValueError(f"必需目标 {path} 需要识别卡片")
