"""Native polling and optional post-action wait. A missing baseline prevents the action."""
from ..supervision import local_time as perf_counter, wait_boundary

from .. import telemetry
from ..cancellation import CancelledError
from ..framehub import Round, Unavailable
from ..services import shared
from ..services.base import ensure_bound_window
from ..stability import Sample, Stability, virtual
from .base import NodeExecutionResult


def sample(services, request, params, start):
    scope = telemetry.active.get()
    if not scope or not hasattr(services, "recognition_service"):
        raise Unavailable("无可用采集服务。")
    scope.token = request.token
    scope.round = Round()
    env = request.env.with_target_window(request.node.params)
    ensure_bound_window(request.node.params, env)
    mode = params.get("识别模式", "前台模式")
    hwnd = env.bound_hwnd()
    if env.target_window and not hwnd:
        raise Unavailable("窗口已失效。")
    from ..services.capture import WindowCapture
    capture = WindowCapture()
    x, y, w, h = params["region"]
    image = telemetry.call("capture_ms", shared.region, capture, mode, hwnd, x,y,w,h)
    frame = scope.snapshot
    target = None
    if params.get("target_node"):
        node = request.plan.node(str(params["target_node"]))
        cfg = {**node.params, "识别模式": mode, "识图模式": mode, "正则点击": False}
        if env.with_target_window(cfg).bound_hwnd() != hwnd:
            raise Unavailable("目标条件需使用同一窗口。")
        with telemetry.invocation(scope.session, node, role="condition") as child:
            child.round = scope.round
            result = services.recognize(node.node_type, cfg, env, request.token, node_id=str(node.node_id))
            if getattr(child, "snapshot", None) is not frame or result.details.get("error"):
                raise Unavailable("目标条件没有在同一帧完成识别。")
            target = bool(result.matched)
            child.emit("condition_evaluated", matched=target, **child.evidence())
    return Sample(frame.frame_id, (perf_counter()-start)*1000, frame.stream_id, image=image,
                  target_visible=target)


def live(services, request, params, emit, action):
    token = request.token
    state = Stability(params)
    interval = params.get("interval_ms", 100) / 1000
    start = perf_counter()
    scope = telemetry.active.get()
    gate = getattr(getattr(scope.session, "before_node", None), "__self__", None)
    gate = gate if hasattr(gate, "snapshot") else None
    stepping = bool(gate and gate.snapshot().get("paused"))
    try:
        if action and state.mode in ("change", "change_then_stable", "gone_then_stable"):
            initial = sample(services, request, params, start)
            initial.t_ms = 0
            reason = state.tick(initial)
            emit(reason, state.report(reason, 0))
        if action:
            token.throw_if_cancelled()
            action()
            start = perf_counter()
        paused = False
        while True:
            token.throw_if_cancelled()
            if wait_boundary(token):
                state.reset()
            elapsed = (perf_counter()-start)*1000
            if elapsed >= state.timeout:
                return state.report(state.expire(), elapsed)
            if gate:
                if not gate.snapshot().get("paused"):
                    stepping = False
                    paused = False
                elif not stepping:
                    if not paused:
                        state.reset()
                        emit("paused", state.report("paused",elapsed))
                    paused = True
                    token.wait(.03)
                    continue
            value = sample(services, request, params, start)
            if wait_boundary(token):
                state.reset()
                continue
            reason = state.tick(value)
            token.throw_if_cancelled()
            elapsed = (perf_counter()-start)*1000
            if elapsed >= state.timeout and state.status != "timeout":
                reason = state.expire()
            report = state.report(reason, elapsed)
            emit(reason, report)
            if state.status != "waiting":
                return report
            token.wait(max(0, min(interval, (state.timeout-elapsed)/1000)))
    except CancelledError:
        raise
    except Exception as exc:
        if getattr(action, "failed", False):
            raise
        state.status = "unavailable"
        return state.report("capture_error", (perf_counter()-start)*1000) | {"error": str(exc)[:200]}


@telemetry.timed("wait_ms")
def wait(services, request, params, action=None):
    scope = telemetry.active.get()
    def emit(reason, report):
        if scope:
            scope.emit("stability."+reason, **report)
    def execute():
        try:
            telemetry.call("action_ms", action) if not hasattr(services, "recognition_service") else action()
        except Exception:
            execute.failed = True
            raise
    fn = execute if action else None
    simulated = getattr(services, "stability_samples", None)
    if simulated:
        samples = simulated(str(request.node.node_id), params)
        report = virtual(samples, params, request.token, emit, before=fn)
    else:
        report = live(services, request, params, emit, fn)
    request.token.throw_if_cancelled()
    ok = report["status"] == "completed"
    port = "出口" if ok else "超时" if report["status"] == "timeout" else "采集失败"
    report["output_port"] = port
    emit("end", report)
    ctrl = getattr(getattr(scope,"session",None),"control",None)
    if action and hasattr(ctrl,"confirmed"):
        ctrl.confirmed(scope,report,params)
    if hasattr(services, "stability_results"):
        services.stability_results.append({"node_id": str(request.node.node_id), **report})
    return NodeExecutionResult((port,), matched=ok, details=report)
