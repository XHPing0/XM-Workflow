"""One root listener, one optional handler, and cancellable native execution boundaries."""
from __future__ import annotations

from pathlib import Path
from threading import Condition, Event, Thread, current_thread
from time import monotonic, perf_counter_ns, sleep

from . import contracts, telemetry, trigger_rules
from .action_lane import LANE
from .cancellation import CancelledError, CancellationToken
from .call_state import minimum,expire_if_due
from .models import NodePlan


def local_time():
    scope = telemetry.active.get()
    ctrl = getattr(getattr(scope,"session",None),"control",None)
    if ctrl and not scope.session.handler_role:
        return ctrl.clock()
    return monotonic()


def wait_boundary(token):
    """Rebuild temporal evidence after a takeover, leaving the local timeout budget intact."""
    scope = telemetry.active.get()
    ctrl = getattr(getattr(scope,"session",None),"control",None)
    if ctrl and not scope.session.handler_role:
        ctrl.wait(scope.session,token)
        if scope.input_epoch!=ctrl.epoch:
            if scope.node.node_type=="顺序":
                ctrl.discard(scope.session,None,scope.input_epoch)
            scope.input_epoch = ctrl.epoch
            return True
    return False


def wait_delay(token, milliseconds, *, clock_remaining=None):
    """Count the resolved wait once, including random and time-derived sequence members."""
    scope = telemetry.active.get()
    control = getattr(getattr(scope, "session", None), "control", None)
    budget = getattr(control, "delay_budget", None)
    if budget:
        budget(scope.id, milliseconds)
    try:
        deadline = local_time() + max(0, milliseconds) / 1000
        while True:
            token.throw_if_cancelled()
            wait_boundary(token)
            left = clock_remaining() if clock_remaining is not None else deadline - local_time()
            if left <= 0:
                break
            sleep(min(.02, left))
    finally:
        if budget:
            budget(scope.id, 0)


def create(session):
    from . import watchdog_rules
    if watchdog_rules.active(session.plan.settings):
        from .watchdog import Watched
        return Watched(session)
    if trigger_rules.enabled(session.plan.settings):
        return Supervisor(session)
    return None


def needs_focus(plan):
    from .dependencies import traverse
    for owner in (plan,*(child for _,child in traverse(plan))):
        for n in owner.nodes.values():
            checks = [(n.node_type,n.params)]
            if n.node_type=="顺序":
                checks = zip(n.params.get("成员",[]),n.params.get("成员设置",[]))
            for kind,p in checks:
                if kind in ("鼠标","键盘","录制") and p.get("输入模式","前台模式")!="后台模式":
                    return True
                if p.get("正则点击") and p.get("正则点击输入模式","前台模式")!="后台模式":
                    return True
    return False


def verify_window(target,item):
    import os
    for key in ("title","class_name","process_name"):
        wanted = target.get(key,"")
        actual = os.path.basename(item.get("process_path","")) if key=="process_name" else item.get(key,"")
        if wanted and wanted.casefold()!=actual.casefold():
            raise ValueError("目标窗口不符合工作流监视条件　"+key)


class Supervisor:
    def __init__(self,root):
        self.root = root
        self.settings = root.plan.settings
        self.services = root.executor.services
        self.virtual = bool(getattr(self.services,"simulation_only",False))
        self.arbiter = trigger_rules.Arbiter(self.settings)
        self.cv = Condition()
        self.sessions = {}
        self.busy = None
        self.writer = None
        self.queued = 0
        self.epoch = 0
        self.closed = False
        self.needs_user = ""
        self.uncertain = False
        self.recovery = None
        self.listener = None
        self.worker = None
        self.reader = CancellationToken.root()
        self.pause_at = None
        self.frozen = 0
        self.ready = Event()
        self.pending = None
        self.last_accepted = None
        self.capture_pending = False
        self.candidate = False
        self.live = not self.virtual and bool(self.arbiter.rows)
        self.source = None
        self.sub = None
        self.probe = None
        self.failure = ""
        self.last_frame = {}
        self.gate = getattr(root.before_node,"__self__",None)
        from . import watchdog_rules
        if self.live or (not self.virtual and watchdog_rules.window_required(self.settings)):
            from .services import shared
            from mainapp.xm_control.probe import Probe
            target = self.settings.get("monitor_target",{})
            if not root.env.target_window:
                raise ValueError("窗口监护或全局触发器需要本次运行选定的游戏窗口")
            verify_window(target,root.env.target_window)
            self.check_allowed(False)
            self.source = shared.window_source(root.env.target_window,target.get("capture_mode","后台模式"))
            self.probe = Probe(Path(root.plan.script_dir).parent)

    def enter(self,session):
        with self.cv:
            self.sessions[session.session_id] = session
            if session.parent:
                return
            if self.live:
                fps = 1000/min(r.get("interval_ms",250) for r in self.arbiter.rows)
                self.sub = self.root.framehub.subscribe(self.source,fps=fps,max_age_ms=20)
                self.listener = Thread(target=self._listen,name="xm-listener-"+session.session_id[:8],daemon=True)
                self.listener.start()
            else:
                self.ready.set()
        for r in self.arbiter.rows:
            self.emit(self.arbiter.add(r,"listening",0,priority=r.get("priority",0)))

    def leave(self,session):
        with self.cv:
            self.sessions.pop(session.session_id,None)
            if session.parent:
                return
            self.closed = True
            self.reader.cancel("session_complete")
            self.ready.set()
            if self.recovery:
                self.recovery.cancel("session_complete")
            self.cv.notify_all()
        if self.sub:
            self.sub.close()
        for thread in (self.worker,self.listener):
            if thread and thread is not current_thread() and thread.is_alive():
                thread.join(1)
        self.probe = None

    def clock(self):
        return (self.pause_at if self.pause_at is not None else monotonic())-self.frozen

    def now(self):
        return round((monotonic()-self.root.started)*1000,3)

    def emit(self,item):
        if not self.closed:
            self.root._emit("trigger."+item["phase"],details=item)

    def event(self,row,kind,**kw):
        with self.cv:
            item = self.arbiter.add(row,kind,self.now(),**kw)
        self.emit(item)

    def manual(self,reason,row=None):
        if expire_if_due(self.root):
            return
        with self.cv:
            if self.closed or self.root._token.is_cancelled:
                return
            if self.pause_at is None:
                self.pause_at = monotonic()
                self.epoch += 1
            self.needs_user = reason
            self.cv.notify_all()
        if row:
            self.event(row,"manual",reason=reason)
        else:
            self.root._emit("supervision.manual",details={"reason":reason})
        if self.virtual:
            self.root.stop()

    def paused(self):
        native = getattr(self.root,"_af_debug_gate",None)
        return bool(getattr(self.gate,"paused",False) or getattr(native,"paused",False))

    def blocked(self,session):
        return not session.handler_role and (self.busy is not None or bool(self.needs_user))

    def check_allowed(self,writing):
        if self.root.authorized and not self.root.authorized(writing):
            raise ValueError("PERMISSION_DENIED 本次监视或执行权限已撤销")

    def check_target(self,*,writing=False,foreground=False,env=None):
        self.check_allowed(writing)
        if self.source:
            self.source.check()
            if env and (env.target_window!=self.root.env.target_window and env.bound_hwnd()!=self.source.key[0]):
                raise ValueError("目标窗口与本轮会话不一致")
            if foreground:
                from mainapp.xm_control.targets import _same_window
                if not _same_window(self.root.env.target_window)["foreground"]:
                    raise ValueError("目标窗口不在前台")

    def wait(self,session,token):
        if session.handler_role:
            token.throw_if_cancelled()
            return
        with self.cv:
            while not self.ready.is_set() or self.blocked(session):
                token.throw_if_cancelled()
                if self.closed:
                    raise CancelledError("会话已结束")
                self.cv.wait(.02)
            token.throw_if_cancelled()

    def boundary(self,session,node,token,begin=False,finish=None):
        scope = telemetry.active.get()
        if begin and self.virtual:
            self.inject(session.path+node.node_id)
        self.wait(session,token)
        if not session.handler_role and scope.input_epoch!=self.epoch:
            from .dependencies import writes
            if writes(node.node_type,node.params) or (finish is not None and node.node_type not in ("延迟","调用")):
                self.discard(session,None,scope.input_epoch)
            scope.input_epoch = self.epoch
        if finish is not None and not session.handler_role and finish.matched and node.node_type in ("场景","进度"):
            self.pending = None

    def before_write(self,session,request,kind,params,target,packet,epoch):
        if not session.handler_role:
            self.wait(session,request.token)
            with self.cv:
                if self.virtual and (self.candidate or self.capture_pending):
                    raise CancelledError("触发器缺少后续确认帧，未发送动作")
                capture_deadline = monotonic()+max(5,max((r.get("interval_ms",250)/500 for r in self.arbiter.rows),default=0))
                while self.candidate or self.capture_pending:
                    if self.capture_pending and monotonic()>capture_deadline:
                        self.failure = "触发器画面长时间不可用，输入请求已撤销"
                        break
                    request.token.throw_if_cancelled()
                    if self.busy or self.needs_user or epoch!=self.epoch:
                        break
                    self.cv.wait(.02)
        with self.cv:
            self.queued += 1

    def ticket_valid(self,role,epoch):
        if self.closed or self.needs_user or self.epoch!=epoch:
            return False
        if role:
            return bool(self.busy and self.recovery and not self.recovery.is_cancelled)
        return self.busy is None

    def acquire(self,session,request,kind,params,target,packet,epoch):
        foreground = kind!="系统" and params.get("输入模式","前台模式")!="后台模式"
        try:
            self.check_target(writing=True,foreground=foreground,env=target)
        except Exception as exc:
            self.failure = str(exc)[:180]
            return False
        with self.cv:
            if not self.ticket_valid(session.handler_role,epoch) or self.writer:
                return False
            if getattr(self.gate,"reason","")=="user" and self.paused():
                return False
            if not session.handler_role and (self.capture_pending or self.candidate):
                return False
            if self.source and target.bound_hwnd()!=self.source.key[0]:
                return False
            request.token.throw_if_cancelled()
            self.writer = session.session_id
            return True

    def release(self,session,request,kind,params,target,packet,ok):
        with self.cv:
            self.writer = None
            if not ok:
                self.uncertain = True
            if not session.handler_role:
                self.pending = dict(node_id=session.path+request.node.node_id,action_kind=kind,
                                    t_ms=self.now(),result="sent" if ok else "unknown")
            if self.live and not session.handler_role:
                self.capture_pending = any(r.get("mode","observe")!="observe" for r in self.arbiter.rows)
            self.cv.notify_all()

    def dequeue(self):
        with self.cv:
            self.queued -= 1
            self.cv.notify_all()

    def discard(self,session,request,epoch):
        self.root._emit("action.dropped",details={"reason":"stale_request","generation":epoch})
        token = request.token if request else session._token
        if session.handler_role:
            raise CancelledError("处理器输入请求已撤销")
        with self.cv:
            while self.busy is not None:
                token.throw_if_cancelled()
                self.cv.wait(.015)
        token.throw_if_cancelled()
        self.manual(self.failure or "旧动作已撤销，请人工确认")
        self.wait(session,token)
        raise CancelledError("失效的请求不能重新发送")

    def summary(self):
        with self.cv:
            reason = self.needs_user or ("user" if self.paused() else "trigger" if self.busy else "")
            summary = dict(input_generation=self.epoch,input_queued=self.queued,
                           pause_reason=reason,needs_user=bool(self.needs_user),pending_action=self.uncertain or bool(self.pending),
                           last_unverified=self.pending,
                           handler=self.busy and self.busy["trigger_id"],last_monitor_frame=dict(self.last_frame),
                           trigger_count=sum(s.count for s in self.arbiter.states.values()),
                           listener_active=bool(self.listener and self.listener.is_alive() and not self.closed))
            if self.virtual:
                summary.update(trigger_events=list(self.arbiter.history),trigger_events_truncated=self.arbiter.events>256)
        summary["input_owner"] = LANE.status(self.root.session_id)
        return summary

    def listing(self):
        allowed = not self.closed and (not self.root.authorized or self.root.authorized(False))
        with self.cv:
            rows = trigger_rules.describe(self.settings,self.root.plan.workflow_id,self.arbiter,allowed=allowed)
        for row in rows:
            target = self.root.plan.children.get(trigger_rules.key(row))
            if target and target.writes:
                row["authorized"] = allowed and (not self.root.authorized or self.root.authorized(True))
        return rows

    def evaluate(self,frame,names,token):
        from mainapp.xm_control.scene_probe import View,evaluate
        self.check_target()
        definitions = {k:self.root.plan.monitor_refs[k] for k in names}
        results = evaluate(View(frame),definitions,token.throw_if_cancelled,self.probe)
        frame.descriptor.check()
        return {k:v.get("matched") for k,v in results.items()}

    def next_frame(self):
        return self.sub.next(self.reader)

    def _listen(self):
        rules = self.arbiter.rows
        names = {r["scene_id"] for r in rules}
        try:
            while not self.closed and not self.root._token.is_cancelled:
                self.check_allowed(False)
                frame = self.next_frame()
                if frame is None:
                    self.reader.wait(.01)
                    continue
                values = self.evaluate(frame,names,self.reader)
                if frame.started_ns<self.root.framehub.barrier:
                    continue
                self.feed(dict(t_ms=frame.captured_ms,stream_id=frame.stream_id,frame_id=frame.frame_id,
                               scenes=values,age_ms=(perf_counter_ns()-frame.started_ns)/1e6),live=True)
        except CancelledError:
            pass
        except Exception as exc:
            self.failure = str(exc)[:180]
            if any(r.get("mode","observe")!="observe" for r in rules) or self.root.plan.writes:
                self.manual(self.failure)
                self.release_inputs()
            self.root._emit("trigger.unavailable",details={"reason":self.failure})
        finally:
            self.ready.set()
            self.sub.close()

    def inject(self,path):
        for item in self.services.events_at(path):
            self.feed(item)
            if self.root._token.is_cancelled or self.root._restart:
                break

    def feed(self,item,live=False):
        if self.root._token.is_cancelled or self.closed:
            return
        t = item["t_ms"]
        with self.cv:
            active = {s.plan.workflow_id for s in self.sessions.values() if not s.handler_role}
            frame = dict(stream_id=item.get("stream_id","simulation"),frame_id=item["frame_id"])
            self.last_frame = dict(frame,t_ms=t)
            was_busy = self.busy
            choice,events = self.arbiter.sample(t,item["scenes"],active=active,
                paused=self.paused() or bool(self.needs_user) or item.get("paused",False),
                busy=was_busy,age_ms=item.get("age_ms",0),**frame)
            critical = [r for r in self.arbiter.rows if r.get("mode","observe")!="observe"]
            states = [self.arbiter.states[r["trigger_id"]].status for r in critical]
            self.candidate = "candidate" in states
            self.capture_pending = any(k in ("unavailable","stale_frame") for k in states)
            if choice is not None:
                if choice.get("mode")=="stop":
                    self.epoch += 1
                    self.needs_user = "正在停止"
                else:
                    self.busy = choice
                    self.pause_at = monotonic()
                    self.epoch += 1
                    self.last_accepted = self.root.group.last_scene.get("scene_id")
                    self.recovery = self.root._token.child()
                    self.recovery.handler_role = trigger_rules.key(choice)
                events.append(self.arbiter.add(choice,"queued",t,**frame))
            self.ready.set()
            self.cv.notify_all()
        for e in events:
            self.emit(e)
        if not choice:
            return
        if choice["mode"]=="stop":
            with self.cv:
                accepted = self.arbiter.accept(choice,t)
                if self.recovery:
                    self.recovery.cancel("higher_priority_stop")
            self.emit(accepted)
            self.event(choice,"stop",**frame)
            self.root.stop()
            with self.cv:
                self.needs_user = ""
            return
        if not self.root.reserve_recovery():
            self.recovery.cancel("session_ended")
            self.recovery.detach()
            self.busy = None
            return
        if live:
            self.worker = Thread(target=self.handle,args=(choice,item),name="xm-handler-"+self.root.session_id[:8],daemon=True)
            self.worker.start()
        else:
            self.handle(choice,item)

    def release_inputs(self):
        with self.cv:
            sessions = list(self.sessions.values())
        for session in sessions:
            try:
                self.services.release_session_inputs(session.session_id)
            finally:
                LANE.release(session.session_id)

    def _can_take(self,row,deadline):
        token = self.recovery
        with self.cv:
            while self.writer:
                token.throw_if_cancelled()
                if monotonic()>=deadline:
                    self.uncertain = True
                    raise ValueError("动作边界等待超时，结果待确认")
                self.cv.wait(.01)
        token.throw_if_cancelled()
        self.release_inputs()
        if self.paused() or self.needs_user:
            raise ValueError("用户已暂停")
        if self.uncertain or self.pending:
            raise ValueError("上次外部动作结果待确认")
        if monotonic()>=deadline:
            raise TimeoutError("处理超时")
        child = self.root.plan.children.get(trigger_rules.key(row))
        self.check_target(writing=bool(child and child.writes),foreground=bool(child and needs_focus(child)))
        if self.live and child:
            frame,_ = self.root.framehub.get(self.source,token=token)
            data = self.evaluate(frame,[row["scene_id"]],token)
            if data[row["scene_id"]] is not True or (perf_counter_ns()-frame.started_ns)/1e6>row.get("max_age_ms",500):
                raise ValueError("接管前复查条件已变化或画面过期")
        return child

    def run_handler(self,rule,plan,deadline,*,role="trigger"):
        from .executors.calls import invoke
        token = self.recovery
        p = rule["handler"]
        fields = contracts.schema(contracts.contract(plan.settings),"inputs")
        values = contracts.resolve(p.get("inputs",{}),fields,"inputs")
        key = token.handler_role
        node = NodePlan(key,key,"调用",rule["name"],p)
        token.throw_if_cancelled()
        if monotonic()>=deadline:
            raise TimeoutError("处理超时")
        if self.paused() or self.needs_user:
            raise ValueError("用户已暂停")
        result = invoke(self.root,self.services,node,plan,token,values,deadline,key=key,role=role)
        token.throw_if_cancelled()
        if result["status"]=="timeout":
            raise TimeoutError("处理流程超时")
        if result["status"]!="completed":
            raise ValueError("处理流程执行失败")
        actual,expected = result.get("result",""),p.get("result","")
        if actual!=expected:
            raise ValueError(f"处理流程返回「{actual or '无结果'}」，预期「{expected or '无结果'}」")
        if monotonic()>=deadline:
            raise TimeoutError("处理超时")

    def verify(self,rule,item,deadline):
        token = self.recovery
        token.throw_if_cancelled()
        if rule.get("resume","manual")=="manual":
            raise ValueError("处理完成，等待用户检查")
        wanted = rule["resume_scene_id"]
        if self.virtual:
            verified = item.get("verify",{})
            if (item.get("frame_id") is None or verified.get("frame_id") is None
                    or verified["frame_id"] <= item["frame_id"]
                    or verified.get("stream_id",item.get("stream_id"))!=item.get("stream_id")
                    or verified.get("t_ms",item["t_ms"])<item["t_ms"]
                    or verified.get("t_ms",item["t_ms"])-item["t_ms"]>=rule.get("timeout_ms",15000)):
                raise ValueError("需要同一目标的更新帧")
            matched = verified.get("scenes",{})
            evidence = dict(frame_id=verified["frame_id"],stream_id=item.get("stream_id","simulation"))
        else:
            self.check_target()
            boundary = self.root.framehub.after_action()
            frame,_ = self.root.framehub.get(self.source,after_ns=boundary,token=token)
            names = {wanted}
            if rule.get("scene_id"):
                names.add(rule["scene_id"])
            matched = self.evaluate(frame,names,token)
            if (perf_counter_ns()-frame.started_ns)/1e6>rule.get("max_age_ms",500):
                raise ValueError("验证帧已过期")
            evidence = dict(stream_id=frame.stream_id,frame_id=frame.frame_id)
        if matched.get(wanted) is not True:
            raise ValueError("未确认恢复场景")
        if rule.get("scene_id") and matched.get(rule["scene_id"]) is not False:
            raise ValueError("尚未确认弹窗已消失")
        if self.paused() or self.needs_user or self.uncertain:
            raise ValueError("待人工确认或用户暂停")
        self.check_target()
        token.throw_if_cancelled()
        if monotonic()>=deadline:
            raise TimeoutError("恢复验证超时")
        return dict(scene_id=wanted,**evidence)

    def resume(self,row,scene):
        group = self.root.group
        if self.paused() or self.needs_user or self.uncertain:
            raise ValueError("待人工确认或用户暂停")
        if row["resume"]=="checkpoint":
            key = row["checkpoint_id"]
            with group.lock:
                snapshot = group.checkpoints.get(key)
            if not snapshot or not self.root.redirect(snapshot):
                raise ValueError("本轮未到达可恢复的检查点")
            group.current_checkpoint = key
        elif self.last_accepted!=scene["scene_id"] or self.queued:
            raise ValueError("原场景或排队动作未获验证")
        with self.cv:
            sessions = list(self.sessions.values())
        with group.lock:
            for session in sessions:
                session.current_scene = {}
                session.scene_cooldowns.clear()
            group.last_scene = scene
        self.root.current_scene = scene

    def handle(self,row,item):
        token = self.recovery
        deadline = minimum(self.pause_at+row.get("timeout_ms",15000)/1000,self.root.deadline)
        try:
            plan = self._can_take(row,deadline)
            with self.cv:
                accepted = self.arbiter.accept(row,item["t_ms"])
            self.emit(accepted)
            self.event(row,"takeover",generation=self.epoch,frame_id=item["frame_id"])
            if row["mode"]=="pause":
                raise ValueError("触发器请求人工接管")
            self.run_handler(row,plan,deadline)
            evidence = self.verify(row,item,deadline)
            self.resume(row,evidence)
            self.event(row,"resumed",verified=True,checkpoint_id=row.get("checkpoint_id"),**evidence)
        except CancelledError:
            self.event(row,"cancelled",reason="cancelled")
            if not self.root._token.is_cancelled and not self.root._restart:
                self.manual("处理器已取消",row)
        except Exception as exc:
            self.manual(str(exc)[:200],row)
        finally:
            self._release_handler(token)

    def _release_handler(self,token):
        token.detach()
        with self.cv:
            self.recovery = self.busy = None
            if self.pause_at is not None and not self.needs_user:
                self.frozen += monotonic()-self.pause_at
                self.pause_at = None
            self.cv.notify_all()
        self.root.finish_recovery()
