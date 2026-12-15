"""Per-root counters, call stack, deadlines and input isolation. No global workflow state."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from threading import RLock,Thread
from time import monotonic

from . import contracts


class Group:
    def __init__(self,root):
        self.lock = RLock()
        self.root = root
        self.active = {}
        self.history = deque(maxlen=64)
        self.progress = {}
        self.checkpoints = {}
        self.serial = 0
        self.last_progress = None
        self.last_scene = {}
        self.current_checkpoint = ""
        self.timed_out = False

    def register(self,key,entry):
        with self.lock:
            if len(self.active)>=64:
                raise ValueError("并发子流程超过 64，已拒绝新调用")
            self.active[key] = deepcopy(entry)

    def leave(self,key,entry):
        with self.lock:
            self.active.pop(key,None)
            self.history.append(deepcopy(entry))

    def advance(self,session,node,context):
        p = node.params
        key = p["key"]
        with self.lock:
            scene = session.current_scene
            if p.get("require_scene") and p["require_scene"]!=scene.get("scene_id"):
                return dict(verified=False,key=key,reason="scene_not_verified")
            old = self.progress.get(key,0)
            mode = p.get("operation","increment")
            amount = p.get("amount",1)
            current = old+amount if mode=="increment" else amount if mode=="set" else old
            checkpoint = p.get("checkpoint_id","")
            advanced = current>old
            if checkpoint:
                loc = session.path+checkpoint
                advanced |= loc not in self.checkpoints
                self.checkpoints[loc] = (session.plan.workflow_id,node.node_id,context)
                self.current_checkpoint = loc
            self.progress[key] = current
            if advanced:
                self.serial += 1
                self.last_progress = dict(t_ms=round((monotonic()-self.root.started)*1000,3),
                    node_id=session.path+node.node_id,key=key,value=current,checkpoint_id=checkpoint,
                    workflow_id=session.plan.workflow_id,scene_id=scene.get("scene_id"))
            return dict(key=key,value=current,previous=old,advanced=advanced,verified=True,progress_seq=self.serial,
                        checkpoint_id=checkpoint,**{k:scene[k] for k in ("scene_id","stream_id","frame_id") if k in scene})

    def summary(self):
        with self.lock:
            result = self.root.returned
            visible = {}
            if result is not None:
                fields = contracts.schema(contracts.contract(self.root.plan.settings),"outputs")
                visible = dict(result=result["result"],outputs=contracts.safe_values(result["outputs"],fields))
            state = dict(workflow_id=self.root.plan.workflow_id,workflow_revision=self.root.plan.revision,
                        call_stack=deepcopy(list(self.active.values())),calls=deepcopy(list(self.history)),
                        progress=dict(self.progress),progress_seq=self.serial,checkpoint_id=self.current_checkpoint,
                        last_progress=deepcopy(self.last_progress),current_scene=deepcopy(self.last_scene),
                        timed_out=self.timed_out,remaining_ms=remaining(self.root.deadline),**visible)
        if self.root.control:
            state.update(self.root.control.summary())
        return state


def remaining(deadline):
    return max(0,round((deadline-monotonic())*1000)) if deadline is not None else None


def minimum(*deadlines):
    return min((x for x in deadlines if x is not None),default=None)


def expire_if_due(session):
    """Whichever worker reaches the limit first records it once before cancellation."""
    if session.deadline is None or monotonic()<session.deadline:
        return False
    with session._lock:
        if session.deadline_expired:
            return True
        if session.done or session._stop_requested:
            return False
        session.deadline_expired = True
        if not session.parent:
            session.group.timed_out = True
    try:
        session._emit("call.timeout" if session.parent else "workflow.timeout",
                      details={"reason":"hard_deadline","remaining_ms":0})
        if not session.parent and hasattr(session.control,"hard_timeout"):
            session.control.hard_timeout()
    finally:
        session.stop()
    return True


def start(session):
    session.started = monotonic()
    signature = contracts.contract(session.plan.settings)
    session.inputs = contracts.resolve(session.inputs,contracts.schema(signature,"inputs"),"inputs")
    ms = session.plan.settings.get("timeout_ms",0)
    if ms:
        session.deadline = minimum(session.deadline,session.started+ms/1000)
    if session.hard_ms:
        session.deadline = minimum(session.deadline,session.started+session.hard_ms/1000)
    if session.deadline is not None:
        def enforce():
            while not session.wait(max(0,session.deadline-monotonic())):
                if expire_if_due(session.root) or expire_if_due(session) or session._stop_requested:
                    return
        Thread(target=enforce,name="xm-deadline-"+session.session_id[:8],daemon=True).start()
