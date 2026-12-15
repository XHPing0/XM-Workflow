"""One cancellable input writer in this XM process. Readers never queue for this lane."""
from __future__ import annotations

from collections import deque
from contextlib import contextmanager
from threading import Condition
from time import monotonic

from . import telemetry
from .cancellation import CancelledError


class InputLane:
    def __init__(self):
        self.cv = Condition()
        self.waiters = deque()
        self.owner = None
        self.held = {}

    @contextmanager
    def exclusive(self,session,token,valid,role):
        root = session.root.session_id
        sid = session.session_id
        ticket = object()
        acquired = False
        with self.cv:
            if role:
                self.waiters.appendleft(ticket)
            else:
                self.waiters.append(ticket)
            try:
                while True:
                    token.throw_if_cancelled()
                    if not valid():
                        break
                    # A held key keeps other sessions out until released or cancelled.
                    turn = self.waiters[0] is ticket if not self.held else root in self.held.values()
                    if turn and self.owner is None:
                        self.owner = (root,sid,role)
                        acquired = True
                        break
                    self.cv.wait(.015)
            finally:
                self.waiters.remove(ticket)
                self.cv.notify_all()
        if not acquired:
            yield False
            return
        try:
            token.throw_if_cancelled()
            yield True
        finally:
            ledger = session.env.input_ledger
            with self.cv:
                try:
                    if ledger and (ledger.snapshot_keys(sid) or ledger.snapshot_buttons(sid)):
                        self.held[sid] = root
                    else:
                        self.held.pop(sid,None)
                finally:
                    self.owner = None
                    self.cv.notify_all()

    def release(self,sid):
        with self.cv:
            self.held.pop(sid,None)
            self.cv.notify_all()

    def status(self,root):
        with self.cv:
            if self.owner and self.owner[0]==root:
                return dict(session_id=self.owner[1],task=self.owner[2] or "main")
            sid = next((s for s,r in self.held.items() if r==root),None)
            return dict(session_id=sid,task="held") if sid else None


LANE = InputLane()


def send(request,callback,kind,params,env,packet=None):
    """The last boundary before every action, including recognition clicks and sequence members."""
    scope = telemetry.active.get()
    if not scope or not hasattr(scope.session,"root"):
        return callback()
    session,token = scope.session,request.token
    ctrl = session.root.control
    role = session.handler_role
    epoch = getattr(scope,"input_epoch",ctrl.epoch if ctrl else 0)
    target = env.with_target_window(params)
    def valid():
        return ctrl is None or ctrl.ticket_valid(role,epoch)
    if ctrl:
        ctrl.before_write(session,request,kind,params,target,packet,epoch)
    try:
        with LANE.exclusive(session,token,valid,role) as acquired:
            if acquired and valid():
                token.throw_if_cancelled()
                if session.deadline is not None and monotonic()>=session.deadline:
                    from .call_state import expire_if_due
                    expire_if_due(session.root)
                    raise CancelledError("动作等待时已到达运行期限")
                if session.root.authorized and not session.root.authorized(True):
                    raise CancelledError("已撤回本次运行授权")
                if not ctrl:
                    return callback()
                if ctrl.acquire(session,request,kind,params,target,packet,epoch):
                    ok = False
                    try:
                        result = callback()
                        ok = True
                        return result
                    finally:
                        ctrl.release(session,request,kind,params,target,packet,ok)
        if ctrl:
            ctrl.discard(session,request,epoch)
        raise CancelledError("旧动作已撤销")
    finally:
        if ctrl:
            ctrl.dequeue()
