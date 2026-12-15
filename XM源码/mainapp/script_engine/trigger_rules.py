"""Root-scoped trigger configuration and pure frame arbitration."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass

from . import scenes, contracts

LIMITS = dict(priority=(-1000000,1000000,0),interval_ms=(20,60000,250),
              confirm_frames=(1,1000,2),timeout_ms=(1,3600000,15000),
              max_age_ms=(10,60000,500),cooldown_ms=(0,86400000,10000),
              max_runs=(1,10000,1))
TRIGGER = {"trigger_id","name","enabled","mode","scene_id","workflow_ids","repeat",
           "handler","resume","resume_scene_id","checkpoint_id",*LIMITS}


def key(row):
    return "tg_"+row["trigger_id"]


def links(settings):
    from . import watchdog_rules
    yield from watchdog_rules.links(settings)
    for row in settings.get("triggers",[]):
        if row.get("handler") is not None:
            yield key(row),row["handler"]


def enabled(settings):
    return [r for r in settings.get("triggers",[]) if r.get("enabled")]


def check_target(settings):
    target = settings.get("monitor_target",{})
    scenes.strict(target,{"title","class_name","process_name","capture_mode"},"监视窗口")
    if target.get("capture_mode","后台模式") not in ("后台模式","前台模式"):
        raise ValueError("监视窗口 capture_mode 需要前台模式或后台模式")
    for name in ("title","class_name","process_name"):
        if not isinstance(target.get(name,""),str) or len(target.get(name,""))>512:
            raise ValueError(f"监视窗口 {name} 需要最多 512 字的文本")


def check_handler(p):
    scenes.strict(p,{"workflow_id","revision","inputs","result"},"处理器")
    contracts.call_options({k:v for k,v in p.items() if k!="result"})
    if p.get("result"):
        scenes.identifier(p["result"],"处理成功的业务结果")


def validate(settings,checkpoints):
    check_target(settings)
    rows = settings.get("triggers",[])
    if not isinstance(rows,list) or len(rows)>32:
        raise ValueError("settings.triggers 应为至多 32 条触发器")
    seen,definitions = set(),scenes.definitions(settings) if rows else {}
    for i,p in enumerate(rows):
        try:
            scenes.strict(p,TRIGGER,"触发器")
            tid = scenes.identifier(p.get("trigger_id"),"trigger_id")
            if tid in seen:
                raise ValueError("trigger_id 重复")
            seen.add(tid)
            if not isinstance(p.get("name"),str) or not 1<=len(p["name"].strip())<=80:
                raise ValueError("名称应为 1 至 80 字")
            if type(p.get("enabled",False))!=bool:
                raise ValueError("enabled 应为布尔值")
            mode,repeat = p.get("mode","observe"),p.get("repeat","once")
            if mode not in ("observe","handle","pause","stop"):
                raise ValueError("mode 应为 observe、handle、pause 或 stop")
            if repeat not in ("once","edge","continuous"):
                raise ValueError("repeat 应为 once、edge 或 continuous")
            for field,limits in LIMITS.items():
                scenes.bounded(p,field,limits)
            if repeat!="once" and "max_runs" not in p:
                raise ValueError("重复触发需指定 max_runs 上限")
            if repeat=="continuous" and p.get("cooldown_ms",10000)<p.get("interval_ms",250):
                raise ValueError("持续命中需要至少一个采样间隔的冷却")
            if repeat=="once" and p.get("max_runs",1)!=1:
                raise ValueError("单次触发的 max_runs 只能为 1")
            contracts.names(p.get("workflow_ids",[]),"workflow_ids")
            if p.get("scene_id") not in definitions:
                raise ValueError(f"触发场景 {p.get('scene_id')} 未定义")
            if mode=="handle":
                check_handler(p.get("handler"))
                resume = p.get("resume","manual")
                if resume not in ("manual","same_scene","checkpoint"):
                    raise ValueError("resume 应为 manual、same_scene 或 checkpoint")
                if resume!="manual" and p.get("resume_scene_id") not in definitions:
                    raise ValueError("自动恢复需要明确的验证场景 resume_scene_id")
                if resume=="checkpoint" and p.get("checkpoint_id") not in checkpoints:
                    raise ValueError("checkpoint_id 需要根工作流的进度检查点")
                if resume!="checkpoint" and p.get("checkpoint_id"):
                    raise ValueError("只有检查点恢复支持 checkpoint_id")
            elif any(k in p for k in ("handler","resume","resume_scene_id","checkpoint_id")):
                raise ValueError("只有暂停处理模式能配置处理器和恢复策略")
        except (AttributeError,KeyError,ValueError,TypeError) as exc:
            raise ValueError(f"triggers[{i}] {exc}") from exc
    return {name:definitions[name] for row in rows for name in (row["scene_id"],row.get("resume_scene_id")) if name}


@dataclass
class State:
    count: int = 0
    streak: int = 0
    latched: bool = False
    due: float = 0
    last_hit: float | None = None
    next_allowed: float = 0
    status: str = "listening"
    last_frame: tuple | None = None


class Arbiter:
    """Observation has no side effects. Only the selected and accepted task consumes a run."""
    def __init__(self,settings):
        self.rows = sorted(enabled(settings),key=lambda r:-r.get("priority",0))
        self.states = {r["trigger_id"]:State() for r in self.rows}
        self.history = deque(maxlen=256)
        self.events = 0

    def add(self,row,event,t,**data):
        self.events += 1
        item = dict(trigger_id=row["trigger_id"],phase=event,observed_ms=round(t,3),**data)
        self.history.append(item)
        return item

    def accept(self,row,t):
        st = self.states[row["trigger_id"]]
        st.count += 1
        st.streak = 0
        st.next_allowed = t+row.get("cooldown_ms",10000)
        st.status = "accepted"
        st.latched = row.get("repeat","once")!="continuous"
        return self.add(row,"accepted",t,count=st.count,next_allowed_ms=st.next_allowed)

    def sample(self,t,values,stream_id,frame_id,active,*,paused=False,busy=None,age_ms=0):
        choices,events = [],[]
        confirming = False
        for row in self.rows:
            k = row["trigger_id"]
            st = self.states[k]
            # Capture IDs increase within a stream. Old replies cannot provide another confirmation.
            if t<st.due or (st.last_frame and st.last_frame[0]==stream_id and frame_id<=st.last_frame[1]):
                if st.status=="candidate" and row.get("mode","observe")!="observe":
                    confirming = True
                continue
            if st.last_frame and st.last_frame[0]!=stream_id:
                st.streak = 0
            st.due = t+row.get("interval_ms",250)
            st.last_frame = stream_id,frame_id
            hit = values.get(row["scene_id"])
            scope = row.get("workflow_ids")
            if scope and not set(scope).intersection(active):
                st.streak,st.status = 0,"outside_scope"
                continue
            info = dict(stream_id=stream_id,frame_id=frame_id,scene_id=row["scene_id"])
            if hit is not True or age_ms>row.get("max_age_ms",500):
                st.streak = 0
                state = "stale_frame" if age_ms>row.get("max_age_ms",500) else "unavailable" if hit is not False else "clear"
                if state=="clear":
                    st.latched = False
                if st.status!=state:
                    events.append(self.add(row,state,t,**info))
                st.status = state
                continue
            st.last_hit = t
            st.streak = min(st.streak+1,row.get("confirm_frames",2))
            if st.streak<row.get("confirm_frames",2):
                st.status = "candidate"
                if row.get("mode","observe")!="observe":
                    confirming = True
                events.append(self.add(row,"candidate",t,streak=st.streak,**info))
                continue
            reason = ""
            if busy is not None and row["trigger_id"]==busy["trigger_id"]:
                reason = "self_suppressed"
            elif st.count>=row.get("max_runs",1):
                reason = "limit"
            elif st.latched:
                reason = "still_visible"
            elif t<st.next_allowed:
                reason = "cooldown"
                st.latched = row.get("repeat")!="continuous"
            elif row.get("mode","observe")!="observe":
                if paused:
                    reason = "user_paused"
                elif busy is not None and not (row.get("mode")=="stop" and row.get("priority",0)>busy.get("priority",0)):
                    reason = "merged"
                elif confirming:
                    reason = "higher_confirming"
                elif choices:
                    reason = "lower_priority"
            if reason:
                if reason!=st.status:
                    events.append(self.add(row,"dropped",t,reason=reason,**info))
                st.status = reason
                continue
            st.status = "confirmed"
            events.append(self.add(row,"confirmed",t,**info))
            if row.get("mode","observe")=="observe":
                events.append(self.accept(row,t))
                st.status = "observed"
            else:
                choices.append(row)
        return (choices[0] if choices else None),events


def describe(settings,owner,arbiter=None,*,allowed=None):
    result = []
    for row in settings.get("triggers",[]):
        info = deepcopy(row)
        if "handler" in info:
            info["handler"].pop("inputs",None)
        state = arbiter.states.get(row["trigger_id"]) if arbiter else None
        result.append(dict({"enabled":False,"priority":0,"mode":"observe","repeat":"once","workflow_ids":[],
                            **{k:r[2] for k,r in LIMITS.items()}},**info,source_id=owner,
                           target=deepcopy(settings.get("monitor_target",{})),authorized=allowed,
                           status=state.status if state else "inactive" if row.get("enabled") else "disabled",
                           count=state.count if state else 0,last_hit_ms=state.last_hit if state else None,
                           next_allowed_ms=state.next_allowed if state else None))
    return result
