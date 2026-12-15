"""Evidence window for one root, with independent hard and effective clocks."""
from __future__ import annotations

from collections import Counter,deque
from hashlib import sha256
from math import ceil

from . import watchdog_rules as cfg


def action_signature(kind,params,packet,path,target=None):
    # Group by semantic input, including the source of a resolved target. Never persist key text or typed values.
    source = getattr(packet,"source_node",None)
    anchor = path.rpartition("/")[0]+"/"+str(source) if source else str(params.get("移动坐标",""))
    data = (kind,params.get("执行方式"),params.get("按键类型"),params.get("按键"),params.get("操作类型"),
            params.get("录制路径"),params.get("输入模式"),target or anchor)
    return kind+"-"+sha256(repr(data).encode("utf-8")).hexdigest()[:12]


def allows(rule,path,workflow,scene):
    return all(not rule.get(k) or value in rule[k] for k,value in
               (("node_ids",path),("workflow_ids",workflow),("scene_ids",scene)))


def specificity(rule):
    return sum(bool(rule.get(k)) for k in cfg.SCOPES)


def observed_scene(s):
    return {k:s[k] for k in ("scene_id","stream_id","frame_id","revision","branch_id") if s.get(k) is not None}

class Detector:
    """The same metrics are used by native invocations and the deterministic test clock."""
    def __init__(self,settings):
        self.rules = sorted(cfg.effective(settings["watchdog"]),key=specificity,reverse=True)
        self.wall = self.elapsed = self.task = 0.0
        self.last_progress = self.last_scene = 0.0
        self.serial = 0
        self.scene = {}
        self.paused = False
        self.unavailable_at = None
        self.window_invalid = False
        self.running = {}
        self.failed = Counter()
        self.cycles = deque(maxlen=128)
        self.steps = deque(maxlen=64)
        self.last_path = self.workflow = self.node = ""
        self.iterations = self.same = 0
        self.target = self.previous = ""
        self.action_rule = None
        self.action_loop = False
        self.operation = {}
        self.frame = {}
        self.active_alarms = set()
        self.trends = {}
        self.loop = False

    def advance(self,ms,paused=None):
        ms = max(self.wall,ms)
        delta = ms-self.wall
        self.wall = ms
        if not self.paused:
            self.elapsed += delta
            active = [n for n in self.running.values() if n["kind"]!="调用"]
            if not active or any(not n["wait"] for n in active):
                self.task += delta
            else:
                self.task += min(delta,max(0,self.elapsed-min(n["wait"] for n in active)))
        if paused is not None:
            self.paused = paused

    def select(self,key,path=None,workflow=None):
        return next((r for r in self.rules if r["rule_id"]==key and
                     allows(r,path or self.last_path,workflow or self.workflow,self.scene.get("scene_id"))),None)

    def begin(self,invocation,path,workflow,kind,params,*,bounded=False):
        self.last_path,self.workflow,self.loop = path,workflow,bounded
        wait = 0
        if kind in ("延迟","稳定","场景","变化","组合"):
            span = params.get("timeout_ms",0)
            if kind=="延迟":
                if params.get("延迟模式")=="随机延迟":
                    span = params.get("抖动最大值",0)
                else:
                    span = params.get("时长",0)
                if not isinstance(span,(int,float)):
                    span = 0
            if kind=="变化" and params.get("超时模式")=="限时":
                span = int(params.get("超时秒数",0) or 0)*1000
            if not span and kind in ("场景","稳定","组合"):
                span = 15000 if kind=="场景" else 5000
            if span:
                wait = self.elapsed+span+50
        self.running[invocation] = dict(node=path,workflow=workflow,kind=kind,start=self.elapsed,wait=wait,
                                        bounded=bool(bounded))
        if kind not in ("延迟","稳定","中转"):
            self.iterations = self.iterations+1 if self.node==path else 1
            self.node = path
        self.steps.append(dict(node=path,kind=kind,t_ms=round(self.wall,1)))

    def progress(self,serial):
        if serial<=self.serial:
            return
        self.serial = serial
        self.last_progress = self.task
        self.last_scene = self.elapsed
        self.reset_sequence()

    def reset_sequence(self):
        self.action_rule = None
        self.same = self.iterations = 0
        self.failed.clear()
        self.cycles.clear()
        self.active_alarms.clear()
        self.previous = self.node = ""

    def enter_scene(self,data):
        current = observed_scene(data)
        name = current.get("scene_id")
        if name and name!=self.scene.get("scene_id"):
            self.last_scene = self.elapsed
            self.cycles.append(name)
        if name:
            self.scene = current
        if data.get("frame_id") is not None:
            self.frame = observed_scene(data)

    def sent(self,kind,path,workflow,params,packet,invocation=None):
        self.last_path,self.workflow = path,workflow
        rule = self.action_rule = self.select("repeated_action")
        self.action_loop = self.running.get(invocation,{}).get("bounded",self.loop)
        named = (rule or {}).get("target")
        signature = action_signature(kind,params,packet,path,named)
        target = named or signature
        key = self.scene.get("scene_id"),signature,kind,id(rule)
        self.same = (self.same+1 if key==self.previous else 1) if rule else 0
        self.previous = key
        self.target = target
        self.operation = dict(target=target,node_id=path,action_kind=kind,scene_id=key[0],
                              t_ms=round(self.wall,1),invocation_id=invocation,confirmed=False)
        self.steps.append(dict(self.operation))

    def capture(self,ok):
        if ok:
            self.unavailable_at = None
        elif self.unavailable_at is None:
            self.unavailable_at = self.elapsed

    def recognize(self,path,matched,available=True):
        if not available:
            self.capture(False)
            return
        self.capture(True)
        if self.select("recognition_failed",path):
            self.failed[path] = 0 if matched else self.failed[path]+1

    def performance(self,ms):
        rule = self.select("performance")
        if not rule:
            return
        window = rule.get("window",50)
        minimum = rule.get("min_samples",min(window,20))
        key = id(rule)
        data = self.trends.setdefault(key,dict(samples=deque(maxlen=window),over=0,p95_ms=None))
        samples = data["samples"]
        samples.append(float(ms))
        if len(samples)>=minimum:
            p95 = sorted(samples)[ceil(.95*len(samples))-1]
            data["p95_ms"] = round(p95,3)
            data["over"] = data["over"]+1 if p95>rule["threshold"] else 0

    def values(self):
        trend = self.trends.get(id(self.select("performance")),{})
        seq = list(self.cycles)
        visits = 0
        if len(seq)>=2:
            pair = seq[-2:]
            while 2*(visits+1)<=len(seq) and seq[-2*(visits+1):]==pair*(visits+1):
                visits += 1
        return dict(repeated_action=self.same,repeated_node=self.iterations,scene_cycle=visits,
                    scene_stay=max(0,round(self.elapsed-self.last_scene)) if self.scene else 0,
                    no_progress=round(self.task-self.last_progress),recognition_failed=self.failed.get(self.last_path,0),
                    window_invalid=int(self.window_invalid),
                    capture_unavailable=0 if self.unavailable_at is None else round(self.elapsed-self.unavailable_at),
                    performance=trend.get("p95_ms"),over_windows=trend.get("over",0),
                    performance_samples=len(trend.get("samples",[])),workflow_timeout=int(self.wall))

    def alarms(self,*,forced=(),defer_action=False):
        counters = self.values()
        hits = []
        def add(rule,value,path):
            key = rule["rule_id"]
            bounded = self.action_loop if key=="repeated_action" else self.loop
            if key in ("scene_cycle","repeated_node","repeated_action") and bounded and rule["ignore_bounded_loops"]:
                return
            hits.append(dict(rule_id=key,threshold=rule["threshold"],value=value,
                             node_id=path,response=rule["response"],unit=rule["unit"]))
        for key in cfg.RULES:
            if key in ("call_timeout","node_timeout"):
                for n in self.running.values():
                    if (key=="call_timeout")!=(n["kind"]=="调用"):
                        continue
                    r = self.select(key,n["node"],n["workflow"])
                    value = round(self.elapsed-n["start"])
                    if r and value>=r["threshold"]:
                        add(r,value,n["node"])
                        break
                continue
            if key=="repeated_action":
                # Parallel readers must not change the writer's rule, scope, or action path.
                r = self.action_rule
                if not defer_action and r and self.same>=r["threshold"]:
                    add(r,self.same,self.operation["node_id"])
                continue
            r = self.select(key)
            value = counters.get(key)
            if not r or value is None:
                continue
            if key=="performance":
                if counters["over_windows"]>=r.get("consecutive",3):
                    add(r,value,self.last_path)
            elif value>=r["threshold"]:
                add(r,value,self.last_path)
        for key in forced:
            if any(h["rule_id"]==key for h in hits):
                continue
            r = self.select(key)
            if r:
                add(r,counters.get(key),self.last_path)
            elif key=="window_invalid":
                add(dict(rule_id=key,unit="次",threshold=1,response="pause"),1,self.last_path)
        current = {(h["rule_id"],h["node_id"] if h["rule_id"] in ("recognition_failed","repeated_node","node_timeout","call_timeout") else "") for h in hits}
        changed = bool(current-self.active_alarms)
        self.active_alarms = current
        return hits if changed else []

    def status(self):
        return dict(effective_ms=round(self.elapsed),task_ms=round(self.task),wall_ms=round(self.wall),
                    counters=self.values(),scene=dict(self.scene),last_operation=dict(self.operation),
                    scene_sequence=list(self.cycles)[-16:],node_id=self.last_path,progress_seq=self.serial,
                    active_nodes=[{**n,"elapsed_ms":round(self.elapsed-n["start"])}
                                  for n in list(self.running.values())[:64]])
