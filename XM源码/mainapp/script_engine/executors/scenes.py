"""Single-frame scene arbitration for the native engine and virtual test harness."""
from ..supervision import local_time as perf_counter, wait_boundary

from .. import telemetry
from ..cancellation import CancelledError
from ..framehub import Unavailable
from ..scenes import Selector
from .base import NodeExecutionResult


def capture(request,params,scope):
    from ..services import shared
    from ..services.capture import WindowCapture
    env = request.env.with_target_window(params)
    hwnd = env.bound_hwnd()
    if not hwnd and (params.get("绑定目标窗口") or env.target_window):
        raise Unavailable("目标窗口已丢失。")
    source = shared.resolve(params.get("识别模式","前台模式"),hwnd,WindowCapture())
    snapshot,hit = scope.session.framehub.get(source,token=request.token)
    scope.snapshot = snapshot
    scope.frame = snapshot.info(hit)
    return snapshot


def visualize(request,params,definitions,probe):
    from mainapp.xm_control.scene_probe import View, evaluate
    scope = telemetry.active.get()
    frame = telemetry.call("capture_ms", capture,request,params,scope)
    results = telemetry.call("recognition_ms",evaluate,View(frame),definitions,request.token.throw_if_cancelled,probe)
    frame.descriptor.check()
    return frame,results


def live(request,definitions,selector,scope,emit):
    from pathlib import Path
    from mainapp.xm_control.probe import Probe
    node,token = request.node, request.token
    probe = Probe(Path(request.plan.script_dir).parent)
    start = perf_counter()
    session = scope.session
    gate = getattr(getattr(session,"before_node",None),"__self__",None)
    def paused():
        return bool(hasattr(gate,"snapshot") and gate.snapshot().get("paused"))
    stepping = paused()
    try:
        while True:
            token.throw_if_cancelled()
            if wait_boundary(token):
                selector.reset()
            elapsed = (perf_counter()-start)*1000
            if elapsed>=selector.timeout:
                return selector.finish("timeout",elapsed,"deadline")
            if not paused():
                stepping = False
            elif not stepping:
                selector.reset()
                token.wait(.03)
                continue
            frame,data = visualize(request,node.params,definitions,probe)
            if wait_boundary(token):
                selector.reset()
                continue
            now = perf_counter()
            elapsed = (now-start)*1000
            if paused() and not stepping:
                selector.reset()
                continue
            cooldown = session.scene_cooldowns.get(node.node_id,0)>now
            result = selector.tick(frame.frame_id,elapsed,data,frame.stream_id,cooldown=cooldown)
            emit(result)
            if result["status"]!="wait":
                if result["matched"]:
                    session.scene_cooldowns[node.node_id] = now+node.params.get("cooldown_ms",0)/1000
                return result
            token.wait(max(0,min(selector.interval,selector.timeout-elapsed)/1000))
    except CancelledError:
        raise
    except Exception as exc:
        return selector.finish("unavailable",(perf_counter()-start)*1000,"capture_error",error=str(exc)[:200])


def virtual(samples,definitions,selector,token,emit,cooldown=0):
    start = None
    for sample in samples:
        token.throw_if_cancelled()
        if start is None:
            start = sample["time"]
        stamp = sample["time"]-start
        if sample["paused"]:
            selector.reset()
            continue
        matches = sample["scenes"]
        observations = {}
        for key,(scene,_) in definitions.items():
            raw = matches.get(key,matches.get(scene["scene_id"]))
            item = dict(raw) if isinstance(raw,dict) else {"matched":raw}
            observations[key] = {**item,"revision":scene["revision"]}
        result = selector.tick(sample["frame"],stamp,observations,sample["stream"],
                               valid=sample["valid"],cooldown=sample["time"]<cooldown)
        emit(result)
        if result["status"]!="wait":
            return result
    return selector.finish("timeout",selector.timeout,"deadline")


@telemetry.timed("wait_ms")
def select_scene(services,request):
    scope = telemetry.active.get()
    key,params = request.node.node_id,request.node.params
    selector = Selector(params)
    definitions = request.plan.scene_refs[key]
    simulated = hasattr(services,"scene_samples")

    def emit(result):
        if scope:
            scope.emit("scene.sample",**result,simulated=simulated)

    if simulated:
        path = scope.session.path+key if scope else key
        result = virtual(services.scene_samples(key,selector.interval),definitions,selector,request.token,emit,
                         services.scene_until.get(path,0))
        if result["matched"]:
            services.scene_until[path] = services.scene_now[path]+params.get("cooldown_ms",0)
        services.scene_results.append(dict(result,node_id=path,simulated=True))
    elif scope is not None and hasattr(services,"recognition_service"):
        result = live(request,definitions,selector,scope,emit)
    else:
        result = selector.finish("unavailable",0,"no_capture_service")
    request.token.throw_if_cancelled()
    if scope:
        if result["matched"]:
            scope.session.current_scene = {k:result.get(k) for k in
                                           ("scene_id","branch_id","revision","stream_id","frame_id")}
            scope.emit("scene.enter",**result,simulated=simulated)
        else:
            scope.session.current_scene = {}
        with scope.session.group.lock:
            scope.session.group.last_scene = dict(scope.session.current_scene)
        scope.emit("scene.end",**result,simulated=simulated)
    return NodeExecutionResult((result["output_port"],),matched=result["matched"],details=result)
