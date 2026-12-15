"""Execute a frozen child on its own worker pool with cooperative root cancellation."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from time import monotonic
from uuid import uuid4

from .. import contracts,telemetry
from ..call_state import minimum,remaining,expire_if_due
from ..cancellation import CancelledError
from ..events import SessionState
from ..services.base import NodeExecutionError
from .base import NodeExecutionResult


def _event(session,node,kind,**details):
    session._emit(kind,node=node,details=details)


def child_session(session,plan,services,token,inputs,key,call_id,deadline):
    from ..session import ScriptSession
    from .default import DefaultNodeExecutor
    env = replace(session.env,script_name=plan.script_name,script_dir=plan.script_dir)
    service = getattr(services,"original",services)
    child = ScriptSession(plan,DefaultNodeExecutor(service),env,session.emitter,
                           parent=session,parent_token=token,inputs=inputs,call_id=call_id,call_node=key,deadline=deadline)
    child.handler_role = getattr(token,"handler_role","") or session.handler_role
    child.before_node = session.before_node
    return child


def run_child(session,plan,services,token,inputs,key,call_id,deadline):
    child = child_session(session,plan,services,token,inputs,key,call_id,deadline)
    token.throw_if_cancelled()
    if deadline is not None and monotonic()>=deadline:
        child._token.detach()
        return dict(status="timeout",reason="deadline")
    try:
        child.start()
        while not child.wait(.015):
            if token.is_cancelled or (deadline is not None and monotonic()>=deadline):
                child.stop()
                break
        if not child.done:
            child.wait(16)
        if expire_if_due(session.root):
            raise CancelledError("hard_deadline")
        token.throw_if_cancelled()
        if child.deadline_expired or (deadline is not None and monotonic()>=deadline):
            return dict(status="timeout",reason="deadline")
        if child.state != SessionState.COMPLETED or not child.done:
            return dict(status="failed",reason="child_stopped" if child.state=="STOPPED" else "child_failed")
        if child.returned is not None:
            return dict(status="completed",**child.returned)
        signature = contracts.contract(plan.settings)
        if signature.get("outputs") or signature.get("results") or any(n.node_type=="返回" for n in plan.nodes.values()):
            return dict(status="failed",reason="missing_return")
        return dict(status="completed",result="",outputs={})
    finally:
        if child.is_active:
            child.stop()
        child._token.detach()


def invoke(session,services,node,plan,token,inputs,deadline,*,key,attempt=1,role="call"):
    signature = contracts.contract(plan.settings)
    fields = contracts.schema(signature,"outputs")
    start = monotonic()
    call_id = uuid4().hex
    entry = dict(call_id=call_id,call_stack=[*session.call_stack,call_id],role=role,
                 parent_session_id=session.session_id,workflow_id=plan.workflow_id,workflow_revision=plan.revision,
                 workflow_name=plan.script_name,node_path=session.path+key,attempt=attempt,
                 inputs=contracts.safe_values(inputs,contracts.schema(signature,"inputs")),
                 started_ms=round((start-session.root.started)*1000,3),remaining_ms=remaining(deadline))
    session.group.register(call_id,entry)
    _event(session,node,"call.start",**entry)
    outcome = dict(status="failed",reason="exception")
    try:
        stub = getattr(services,"stub_call",None)
        reply = stub(session.path+key) if stub is not None else None
        if reply is None:
            outcome = run_child(session,plan,services,token,inputs,key,call_id,deadline)
        else:
            entry.update(stubbed=True,simulated=True)
            outcome = dict(reply)
        token.throw_if_cancelled()
        if outcome["status"]=="completed":
            outputs = contracts.resolve(outcome.get("outputs",{}),fields,"outputs")
            result = outcome.get("result","")
            if result not in (signature.get("results") or [""]):
                raise ValueError("未声明的业务返回值")
            outcome = dict(status="completed",outputs=outputs,result=result)
        elif outcome["status"] not in ("failed","timeout"):
            raise ValueError("无效子流程状态")
        return outcome
    except CancelledError:
        outcome = dict(status="cancelled",reason="cancelled")
        raise
    except (KeyError,ValueError,TypeError,NodeExecutionError) as exc:
        outcome = dict(status="failed",reason="invalid_return",error=str(exc)[:240])
        return outcome
    finally:
        session.current_scene = {}
        with session.group.lock:
            session.group.last_scene = {}
        session.framehub.after_action()
        entry.update(status=outcome["status"],duration_ms=round((monotonic()-start)*1000,3),
                     result=outcome.get("result"),reason=outcome.get("reason"),
                     outputs=contracts.safe_values(outcome.get("outputs",{}),fields)
                             if outcome.get("status")=="completed" else {})
        session.group.leave(call_id,entry)
        _event(session,node,"call.end",**entry)


def execute_call(session,services,request):
    node,token = request.node,request.token
    p,key = node.params,node.node_id
    plan = request.plan.children[key]
    signature = contracts.contract(plan.settings)
    inputs = contracts.resolve(p.get("inputs",{}),contracts.schema(signature,"inputs"),"inputs",
                               context=request.context.variables,progress=session.group.progress)
    mapping = p.get("outputs",{})
    start = monotonic()
    budget = p.get("timeout_ms",30000)/1000
    deadline = minimum(start+budget,session.deadline)
    retries = p.get("retries",0)
    for i in range(retries+1):
        token.throw_if_cancelled()
        response = invoke(session,services,node,plan,token,inputs,deadline,key=key,attempt=i+1)
        if response["status"]!="failed" or i==retries or plan.writes:
            break
        token.wait(max(0,min(deadline-monotonic(),p.get("retry_delay_ms",250)/1000)))
    token.throw_if_cancelled()
    status = response["status"]
    assigned = {}
    if status=="completed":
        assigned = {alias:deepcopy(response["outputs"][name]) for name,alias in mapping.items()
                    if name in response["outputs"]}
        result = response.get("result","")
        port = "结果·"+result if result in p.get("results",[]) else "出口"
    else:
        port = "超时" if status=="timeout" else "失败"
    details = dict(status=status,output_port=port,result=response.get("result"),
                   reason=response.get("reason"),attempt=i+1,elapsed_ms=round((monotonic()-start)*1000,3))
    return NodeExecutionResult((port,),matched=status=="completed",details=details,
                               assignments=assigned,cleared=tuple(mapping.values()))


def return_values(session,request):
    p = request.node.params
    spec = contracts.contract(session.plan.settings)
    fields = contracts.schema(spec,"outputs")
    outputs = contracts.resolve(p.get("values",{}),fields,"values",context=request.context.variables,
                                progress=session.group.progress)
    request.token.throw_if_cancelled()
    with session._lock:
        if session.returned is not None:
            raise CancelledError("已有返回值")
        session.returned = dict(result=p.get("result",""),outputs=outputs)
        session._token.cancel("workflow returned")
    details = dict(result=p.get("result",""),outputs=contracts.safe_values(outputs,fields))
    _event(session,request.node,"call.return",**details)
    return NodeExecutionResult(details=details)


def dispatch(services,request):
    session = telemetry.active.get().session
    if request.node.node_type=="调用":
        return execute_call(session,services,request)
    if request.node.node_type=="返回":
        return return_values(session,request)
    info = session.group.advance(session,request.node,request.context)
    _event(session,request.node,"progress",**info)
    return NodeExecutionResult(("出口" if info["verified"] else "未验证",),matched=info["verified"],details=info)
