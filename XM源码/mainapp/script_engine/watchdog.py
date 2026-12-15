"""Root-session monitoring, incident aggregation and bounded native recovery."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from threading import Thread,current_thread
from time import monotonic,time
from uuid import uuid4

from . import telemetry,watchdog_rules as config
from .call_state import minimum,remaining,expire_if_due
from .cancellation import CancelledError
from .supervision import Supervisor,needs_focus
from .watch_evidence import Detector,observed_scene

LABELS = {"repeated_action":"重复操作同一目标，任务进度没有变化",
          "scene_cycle":"页面反复切换，任务进度没有变化",
          "repeated_node":"反复进入相同节点，任务进度没有变化",
          "window_invalid":"目标窗口已关闭或绑定已失效，已禁止输入",
          "capture_unavailable":"连续采集失败，无法确认游戏画面",
          "no_progress":"任务长时间没有有效进展","scene_stay":"长时间停留在同一场景",
          "recognition_failed":"必需目标连续识别失败","performance":"多次采样的 P95 超出配置时间",
          "node_timeout":"节点执行超时","call_timeout":"子工作流执行超时","workflow_timeout":"会话超过运行时限"}
PRIORITY = {"log":0,"recover":1,"pause":2,"stop":3}
RECOGNITION = ("图片","颜色","变化","场景","稳定","组合","OCR")


class Watched(Supervisor):
    def __init__(self,root):
        super().__init__(root)
        self.policy = self.settings["watchdog"]
        self.detector = Detector(self.settings)
        self.records = deque(maxlen=128)
        self.incident_count = 0
        self.expired = False
        self.current = None
        self.worker_clock = None
        self.virtual_time = self.virtual and getattr(self.services,"virtual_time",False)
        self.sample = {}
        self.last_sample_frame = None
        self.manual_pause = False
        self.runs = 0
        self.next_attempt = 0
        self.last_fault = ""
        self.last_capture = 0
        self.closed_at = None
        self.post_wait = None

    def enter(self,session):
        super().enter(session)
        if not session.parent and not self.virtual_time:
            self.worker_clock = Thread(target=self._poll,name="xm-watchdog-"+session.session_id[:8],daemon=True)
            self.worker_clock.start()

    def leave(self,session):
        if not session.parent:
            self.closed_at = self.now()
            self.reader.cancel("end")
            if self.worker_clock and self.worker_clock is not current_thread():
                self.worker_clock.join(1)
            with self.cv:
                self.advance()
                self.detector.running.clear()
                if self.current and self.current["status"] in ("pending","recovering"):
                    self.current.update(status="cancelled",recovery_result="cancelled")
        super().leave(session)

    def advance(self):
        paused = self.paused() or self.busy is not None or bool(self.needs_user) or self.manual_pause
        ms = self.detector.wall if self.virtual_time else (self.closed_at or self.now())
        self.detector.advance(ms,paused)
        return paused

    def status(self):
        with self.cv:
            meter = self.detector
            snapshot = meter.status()
            limit = meter.select("workflow_timeout")
            budgets = {"session_ms":remaining(self.root.deadline),
                       "watchdog_ms":max(0,round(limit["threshold"]-meter.wall)) if limit else None}
            for n in snapshot["active_nodes"]:
                key = "call_timeout" if n["kind"]=="调用" else "node_timeout"
                rule = meter.select(key,n["node"],n["workflow"])
                n["rule_remaining_ms"] = max(0,rule["threshold"]-n["elapsed_ms"]) if rule else None
                n["hard_remaining_ms"] = remaining(n.pop("deadline",None))
                n["remaining_ms"] = minimum(n["rule_remaining_ms"],n["hard_remaining_ms"])
            result = dict(enabled=True,state="ended" if self.closed else "waiting" if self.needs_user else
                          "handling" if self.busy else "paused" if self.paused() else "watching",
                          rules=deepcopy(meter.rules),budgets=budgets,incident_id=self.current and self.current["incident_id"],
                          last_incident_id=self.records[-1]["incident_id"] if self.records else None,
                          incident_count=self.incident_count,last_failure=self.last_fault,watch_window=bool(self.source),
                          recoveries=self.runs,next_recovery_ms=self.next_attempt,**snapshot)
        with self.root.group.lock:
            result.update(progress=dict(self.root.group.progress),last_progress=deepcopy(self.root.group.last_progress))
        return dict(session_id=self.root.session_id,workflow_id=self.root.plan.workflow_id,**result)

    def summary(self):
        result = super().summary()
        with self.cv:
            result["watchdog"] = dict(enabled=True,incident_count=self.incident_count,
                                      incident_id=self.current and self.current["incident_id"],
                                      effective_ms=round(self.detector.elapsed))
            if self.virtual:
                result.update(incidents=deepcopy(list(self.records)),incidents_truncated=self.incident_count>len(self.records))
        if self.virtual:
            result["watchdog"] = self.status()
        return result

    def next_frame(self):
        from .framehub import Unavailable
        try:
            frame = super().next_frame()
        except Unavailable as exc:
            self.reader.throw_if_cancelled()
            try:
                self.check_target()
            except Exception as problem:
                self.window_failure(str(problem))
                raise CancelledError("window_invalid") from problem
            with self.cv:
                if not self.detector.select("capture_unavailable"):
                    raise
                first = self.detector.unavailable_at is None
                self.last_fault = str(exc)[:160]
                self.detector.capture(False)
                self.capture_pending = True
                # A missing frame breaks a streak even if the same popup returns.
                for state in self.arbiter.states.values():
                    state.streak = 0
                self.ready.set()
                self.cv.notify_all()
            if first:
                self.root._emit("trigger.unavailable",details={"reason":self.last_fault})
            self.assess()
            self.reader.wait(.05)
            return None
        if frame is not None:
            with self.cv:
                self.detector.capture(True)
                self.detector.frame = observed_scene(frame.info())
        return frame

    def _poll(self):
        while not self.closed and not self.reader.wait(.04) and not self.root._token.is_cancelled:
            try:
                if self.source is not None:
                    self.check_target()
            except Exception as exc:
                self.window_failure(str(exc))
                return
            if self.source and not self.live and self.now()-self.last_capture>300:
                self.last_capture = self.now()
                try:
                    frame,_ = self.root.framehub.get(self.source,token=self.reader,max_age_ms=120)
                    with self.cv:
                        self.detector.capture(True)
                        self.detector.frame = observed_scene(frame.info())
                except CancelledError:
                    return
                except Exception:
                    with self.cv:
                        self.detector.capture(False)
            try:
                self.assess()
            except Exception as exc:
                self.manual("监护异常，已拦截后续操作　"+str(exc)[:140])
                return

    def window_failure(self,error):
        with self.cv:
            self.last_fault = str(error)[:160]
            self.detector.window_invalid = True
            if self.recovery:
                self.recovery.cancel("window_invalid")
        self.assess(forced=("window_invalid",))
        if not self.needs_user and not self.current:
            self.manual(LABELS["window_invalid"])

    def _witness(self,path,data):
        # Only supplied by the inert simulation service, never accepted on a live session.
        with self.cv:
            d = self.detector
            if data["t_ms"]<d.wall:
                raise ValueError("监护模拟时间不能倒退")
            self.manual_pause = data.get("paused",self.manual_pause)
            d.advance(data["t_ms"],self.manual_pause or self.busy is not None)
            # Clock, cancellation and missing receipts remain meaningful on a repeated observation.
            if data.get("frame_id") is not None:
                stream = data.get("stream_id","simulation")
                number = data["frame_id"]
                if self.last_sample_frame and self.last_sample_frame[0]==stream and number<=self.last_sample_frame[1]:
                    data = {k:v for k,v in data.items() if k not in ("scene_id","required_hit","scenes","verify","frame_id")}
                else:
                    if self.last_sample_frame and self.last_sample_frame[0]!=stream:
                        d.cycles.clear()
                        d.failed.clear()
                        d.scene = {}
                    self.last_sample_frame = (stream,number)
            self.sample = dict(data)
            if data.get("window_invalid"):
                d.window_invalid = True
            if "capture_ok" in data:
                d.capture(data["capture_ok"])
            if "scene_id" in data:
                d.enter_scene(data)
                if not data.get("ack_missing"):
                    self.pending = None
            if "required_hit" in data:
                d.recognize(path,data["required_hit"])
            if "latency_ms" in data:
                d.performance(data["latency_ms"])
            if data.get("ack_missing"):
                self.uncertain = True
        self.assess(forced=("window_invalid",) if d.window_invalid else ())

    def boundary(self,session,node,token,begin=False,finish=None):
        super().boundary(session,node,token,begin,finish)
        if session.handler_role or not (begin or finish is not None):
            return
        scope = telemetry.active.get()
        path = session.path+node.node_id
        kind = node.node_type
        with self.cv:
            self.advance()
            d = self.detector
            if begin:
                bounded = any((l.head==node.node_id or node.node_id in l.body_nodes) and l.settings
                              for l in session.plan.loop_specs.values())
                d.begin(scope.id,path,session.plan.workflow_id,kind,node.params,bounded=bounded)
                limit = session.deadline
                if kind=="调用":
                    now = monotonic()
                    limit = minimum(limit,now+node.params.get("timeout_ms",30000)/1000)
                    child = session.plan.children.get(node.node_id)
                    if child and child.settings.get("timeout_ms"):
                        limit = min(limit,now+child.settings["timeout_ms"]/1000)
                d.running[scope.id]["deadline"] = limit
            if finish is not None:
                d.last_path,d.workflow = path,session.plan.workflow_id
                if scope.frame:
                    d.frame = observed_scene(scope.frame)
                    d.capture(True)
                details = finish.details
                if not finish.skipped and kind in RECOGNITION:
                    available = not details.get("error") and details.get("status") not in ("unavailable","error")
                    d.recognize(path,bool(finish.matched),available)
                    if kind=="场景" and finish.matched:
                        d.enter_scene(details)
                        if d.operation:
                            d.operation["confirmed"] = True
                if kind=="进度" and details.get("advanced"):
                    d.progress(details["progress_seq"])
                    if d.operation:
                        d.operation["confirmed"] = True
                span = d.running.get(scope.id)
                if span and not self.virtual_time:
                    d.performance(d.elapsed-span["start"])
        if begin and self.virtual and hasattr(self.services,'watch_at'):
            for item in self.services.watch_at(path):
                self._witness(path,item)
                self.wait(session,token)
        self.assess()
        if finish is not None:
            self.end_invocation(scope.id)
        self.wait(session,token)

    def delay_budget(self,ident,milliseconds):
        # Delay budget affects no_progress only. The node and root deadlines keep running.
        with self.cv:
            entry = self.detector.running.get(ident)
            if entry:
                self.advance()
                entry["wait"] = self.detector.elapsed+milliseconds+50 if milliseconds>0 else 0

    def end_invocation(self,ident):
        with self.cv:
            self.detector.running.pop(ident,None)
            if self.post_wait==ident:
                self.post_wait = None
                self.cv.notify_all()

    def confirmed(self,scope,report,params):
        with self.cv:
            if self.post_wait!=scope.id:
                return
            if report.get("status")=="completed" and (params.get("target_node") or
                    params.get("mode","change_then_stable") in ("change","change_then_stable")):
                self.pending = None
                self.detector.operation["confirmed"] = True
            if scope.frame:
                self.detector.frame = observed_scene(scope.frame)
                self.detector.operation["frame"] = self.detector.frame
            self.delay_budget(scope.id,0)
            self.post_wait = None
            self.cv.notify_all()
        self.assess()

    def before_write(self,session,request,kind,params,target,packet,epoch):
        if not session.handler_role:
            with self.cv:
                while self.post_wait is not None:
                    request.token.throw_if_cancelled()
                    self.cv.wait(.015)
            self.assess()
            self.wait(session,request.token)
        super().before_write(session,request,kind,params,target,packet,epoch)

    def acquire(self,session,request,kind,params,target,packet,epoch):
        if self.detector.window_invalid or (self.post_wait and not session.handler_role):
            return False
        allowed = super().acquire(session,request,kind,params,target,packet,epoch)
        if not allowed and self.source and self.failure:
            try:
                self.check_target()
            except Exception as exc:
                self.window_failure(str(exc))
        return allowed

    def release(self,session,request,kind,params,target,packet,ok):
        with self.cv:
            super().release(session,request,kind,params,target,packet,ok)
            if not session.handler_role and ok:
                self.advance()
                scope = telemetry.active.get()
                self.detector.sent(kind,session.path+request.node.node_id,session.plan.workflow_id,params,packet,scope.id)
                if kind in ("键盘","鼠标") and request.node.params.get("post_wait"):
                    self.post_wait = scope.id
                    self.delay_budget(scope.id,request.node.params["post_wait"].get("timeout_ms",5000))
                elif scope.frame:
                    self.detector.operation["frame"] = observed_scene(scope.frame)
        if not session.handler_role and ok:
            self.assess()

    def hard_timeout(self):
        # The session owns this deadline. Record it even during a pause, but never start recovery.
        self.assess(expired=True)

    def assess(self,forced=(),*,expired=False):
        if not expired and expire_if_due(self.root):
            return
        with self.cv:
            if self.closed or self.expired or self.root._token.is_cancelled or (self.root._restart and not expired):
                return
            paused = self.advance()
            d = self.detector
            if paused and not forced and not expired:
                hard = d.select("workflow_timeout")
                if not hard or d.wall<hard["threshold"]:
                    return
            alerts = d.alarms(forced=forced,defer_action=bool(self.post_wait))
            if expired:
                self.expired = True
                limit = max(0,round((self.root.deadline-self.root.started)*1000))
                alerts = [dict(rule_id="workflow_timeout",threshold=limit,value=round(self.now()),
                               node_id=d.last_path,response="stop",unit="毫秒",reason="hard_deadline"),
                          *(a for a in alerts if a["rule_id"]!="workflow_timeout")]
            if not alerts:
                return
            primary = max(alerts,key=lambda r:PRIORITY[r["response"]])
            action = primary["response"]
            if d.window_invalid and not expired:
                primary = next((r for r in alerts if r["rule_id"]=="window_invalid"),primary)
                action = "stop" if action=="stop" else "pause"
            if self.current:
                record = self.current
                if expired:
                    record["hits"] = [a for a in record["hits"] if a["rule_id"]!="workflow_timeout"]
                    record["rules"] = [k for k in record["rules"] if k!="workflow_timeout"]
                found = set(record["rules"])
                for alert in alerts:
                    if alert["rule_id"] not in found:
                        record["rules"].append(alert["rule_id"])
                        record["hits"].append(alert)
                update = True
            else:
                update = False
                name = primary["rule_id"]
                group = self.root.group
                scope = telemetry.active.get()
                path = primary.get("node_id") or d.last_path
                exact = scope is not None and scope.session.path+str(scope.node.node_id)==path
                candidates = [k for k,v in d.running.items() if v["node"]==path]
                invocation = scope.id if exact else (candidates[0] if len(candidates)==1 else None)
                frame = observed_scene(scope.frame) if exact and scope.frame else d.frame
                origin = "node" if exact and scope.frame else "context" if frame else "missing"
                if name=="repeated_action":
                    invocation = d.operation.get("invocation_id")
                    if d.operation.get("frame"):
                        frame = d.operation["frame"]
                        origin = "node"
                with group.lock:
                    progress = dict(group.progress)
                    latest = deepcopy(group.last_progress)
                    checkpoint = group.current_checkpoint
                    stack = [x["node_path"] for x in list(group.active.values())[:8]]
                ident = uuid4().hex
                # Snapshot stable IDs and numbers only. No screenshot, key text or arbitrary parameters.
                record = dict(incident_id=ident,session_id=self.root.session_id,name=self.root.plan.script_name,
                    source_revision=self.root.plan.revision,workflow_id=self.root.plan.workflow_id,created_at=time(),
                    t_ms=self.now(),effective_ms=round(d.elapsed),rule_id=name,rules=[a["rule_id"] for a in alerts],
                    reason=LABELS[name],action=action,status="logged" if action=="log" else "pending",
                    hits=alerts,node_id=path,invocation_id=invocation,frame_origin=origin,
                    scene_id=d.scene.get("scene_id"),frame_id=frame.get("frame_id"),stream_id=frame.get("stream_id"),
                    last_progress=latest,progress=progress,checkpoint_id=checkpoint,call_stack=stack,
                    sequence=list(d.cycles)[-12:],recent=list(d.steps)[-10:],last_action=dict(d.operation),
                    pending_action=bool(self.pending or self.uncertain),attempts=0,recovery_result="not_requested",
                    recording_id=None,evidence="not_recording")
                self.records.append(record)
                self.incident_count += 1
                if action!="log" and not expired:
                    self.current = record
                    if self.busy is not None:
                        if self.recovery:
                            self.recovery.cancel("watchdog")
                        self.needs_user = record["reason"]
                        record.update(status="waiting",recovery_result="interrupted_handler")
                    else:
                        self.busy = dict(trigger_id=config.HANDLER,priority=1000000)
                        self.pause_at = monotonic()
                        self.epoch += 1
                        self.last_accepted = d.scene.get("scene_id")
                        self.recovery = self.root._token.child()
                        self.recovery.handler_role = config.HANDLER
                        self.cv.notify_all()
            if expired:
                record.update(status="stopped",hard_deadline=True)
                if record["recovery_result"]=="running":
                    record["recovery_result"] = "timeout"
        if expired:
            self.notify("updated" if update else "incident",record)
            return
        if update:
            self.notify("updated",record)
            if action=="stop":
                self.root.stop()
            return
        self.notify("incident",record)
        if action=="log" or record["status"]=="waiting":
            if action=="stop":
                self.root.stop()
            return
        if not self.root.reserve_recovery():
            with self.cv:
                self.recovery.cancel("session_ended")
                self.recovery.detach()
                self.busy = self.recovery = None
                self.cv.notify_all()
            return
        self.worker = Thread(target=self.respond,args=(record,self.recovery,self.sample),
                             name="xm-incident-"+record["incident_id"][:8],daemon=True)
        self.worker.start()

    def notify(self,phase,record):
        with self.cv:
            snapshot = deepcopy(record)
        stamp = self.root._emit("watchdog."+phase,details=snapshot)
        if phase=="incident" and stamp:
            record["event_seq"] = stamp[0]
            record["t_ms"] = stamp[1]

    def changed(self,record,phase,**changes):
        with self.cv:
            if self.expired:
                return
            record.update(changes)
        self.notify(phase,record)

    def respond(self,record,token,item):
        did_restore = False
        try:
            rule = self.policy.get("recovery",{})
            deadline = minimum(self.pause_at+rule.get("timeout_ms",15000)/1000,self.root.deadline)
            with self.cv:
                while self.writer:
                    token.throw_if_cancelled()
                    if monotonic()>=deadline:
                        self.uncertain = True
                        raise TimeoutError("输入尚未完成，需确认外部动作")
                    self.cv.wait(.01)
            self.release_inputs()
            token.throw_if_cancelled()
            if record["action"]=="stop":
                self.changed(record,"resolved",status="stopped")
                self.root.stop()
                return
            if record["action"]!="recover":
                self.changed(record,"waiting",status="waiting")
                self.manual(record["reason"])
                return
            self.recover(rule,record,token,item,deadline)
            did_restore = True
        except CancelledError:
            if expire_if_due(self.root):
                return
            if self.root._token.is_cancelled:
                self.changed(record,"cancelled",status="cancelled",recovery_result="cancelled")
            else:
                self.changed(record,"waiting",status="waiting",recovery_result="cancelled")
                self.manual(record["reason"])
        except Exception as exc:
            if expire_if_due(self.root):
                return
            reason = str(exc)[:180]
            self.changed(record,"waiting",status="waiting",recovery_result="timeout" if isinstance(exc,TimeoutError) else "failed",
                         verification=reason,pending_action=bool(self.pending or self.uncertain))
            self.manual(record["reason"]+"　"+reason)
        finally:
            with self.cv:
                self.advance()
                if did_restore:
                    self.current = None
                    # A verified recovery clears the loop, never the business progress clock.
                    ongoing = {key for key in self.detector.active_alarms if key[0]=="no_progress"}
                    self.detector.reset_sequence()
                    self.detector.active_alarms.update(ongoing)
                    self.detector.last_scene = self.detector.elapsed
            self._release_handler(token)

    def recover(self,rule,record,token,item,deadline):
        if self.runs>=rule.get("max_runs",1) or self.detector.wall<self.next_attempt:
            raise ValueError("已达到恢复上限或仍在冷却")
        handler = self.root.plan.children[config.HANDLER]
        if self.pending or self.uncertain:
            raise ValueError("外部动作结果待确认，不重试")
        if self.paused() or self.manual_pause or self.detector.window_invalid or self.needs_user:
            raise ValueError("暂停或目标不可用")
        self.runs += 1
        self.next_attempt = self.detector.wall+rule.get("cooldown_ms",30000)
        for i in range(rule.get("attempts",1)):
            token.throw_if_cancelled()
            self.check_target(writing=handler.writes,foreground=needs_focus(handler))
            if self.virtual:
                if (item.get("frame_id") is None or not item.get("scenes",{}).get(rule["scene_id"])
                        or item.get("age_ms",0)>rule.get("max_age_ms",500)):
                    raise ValueError("没有有效的恢复前置证据")
            else:
                frame,_ = self.root.framehub.get(self.source,after_ns=self.root.framehub.after_action(),token=token)
                hit = self.evaluate(frame,[rule["scene_id"]],token).get(rule["scene_id"])
                if hit is not True or frame.info()["age_ms"]>rule.get("max_age_ms",500):
                    raise ValueError("恢复前置场景未确认")
            if monotonic()>=deadline:
                raise TimeoutError("恢复超时")
            self.changed(record,"recovery",status="recovering",attempts=i+1,handler_id=handler.workflow_id,
                         recovery_result="running")
            try:
                self.run_handler({**rule,"name":"监护恢复"},handler,deadline,role="recovery")
                break
            except ValueError as exc:
                if monotonic()>=deadline:
                    raise TimeoutError("恢复超时") from exc
                if i+1>=rule.get("attempts",1) or handler.writes:
                    raise
                token.wait(min(.15,max(0,deadline-monotonic())))
        evidence = self.verify(rule,item,deadline)
        self.resume(rule,evidence)
        with self.cv:
            self.detector.enter_scene(evidence)
        self.changed(record,"verified",status="recovered",recovery_result="verified",verification="新帧已确认",
                     verified_frame=evidence)
