"""Session-local cooperative breakpoints. No Qt calls on the engine worker threads."""
from threading import Condition
from time import monotonic, perf_counter_ns

from mainapp.script_engine.cancellation import CancelledError


class StepGate:
    def __init__(self, graph, breakpoints, pause_timeout=120, plan=None):
        self.eligible = {str(n["id"]) for n in graph["nodes"] if n["type"] not in ("启停", "中转")}
        if plan:
            from mainapp.script_engine.dependencies import traverse
            for path,child in traverse(plan):
                self.eligible.update(path+"/"+k for k,n in child.nodes.items() if n.node_type not in ("启停","中转"))
        self.entries = []
        self._local = {}
        self.bypass = ""
        self.reason = ""
        self.condition = Condition()
        self.waiting = []
        self.permit = None
        self.paused = False
        self.expired = False
        self.pause_timeout = pause_timeout
        self.breakpoints = self._validate(breakpoints)

    def _validate(self, ids):
        keys = {str(i) for i in ids}
        if keys - self.eligible:
            raise ValueError("断点需要流程线上可执行的卡片，不能使用启停、中转或不存在的节点。")
        return keys

    def local_inputs(self, ident):
        """For the local debugger only. Never include values in trace or MCP snapshots."""
        with self.condition:
            return dict(self._local.get(ident, {}))

    @staticmethod
    def _inspect(context, node, activation):
        if activation is None or context is None:
            return {}
        origin = getattr(getattr(context, "clock", None), "start", None)
        data = {"t_ms":(perf_counter_ns()-origin)/1e6} if origin is not None else {}
        # Never ask the runtime to resolve a parameter. That may execute a card.
        if activation.input_epoch == getattr(context.control, "epoch", activation.input_epoch):
            sources = context.plan.data_in.get((node.node_id, "参数"), ())
            packet = activation.get_packet(*sources[0]) if len(sources) == 1 else None
            points = packet.points() if packet else ()
            if len(points) == 1:
                pt = points[0][1]
                data["point"] = (pt.x, pt.y)
        data["variables"] = tuple((str(k)[:100], str(v)[:160])
                                  for k,v in activation.variables.items()
                                  if type(v) in (int, float, bool, str))[:100]
        return data

    def before_node(self, node, token, activation=None):
        from mainapp.script_engine import telemetry
        scope = telemetry.active.get()
        context = getattr(scope,"session",None)
        key = getattr(context,"path","")+str(node.node_id)
        ident = getattr(scope,"id",None) or key
        with self.condition:
            if key in self.breakpoints:
                self.paused = True
                self.bypass = ""
                self.reason = "breakpoint"
            if not self.paused or self.bypass and key.startswith(self.bypass):
                return
            entry = dict(node_id=key,invocation_id=ident,call_id=getattr(context,"call_id",""),
                         call_stack=list(getattr(context,"call_stack",())),name=getattr(getattr(context,"plan",None),"script_name",""))
            self._local[ident] = self._inspect(context, node, activation)
            self.waiting.append(key)
            self.entries.append(entry)
            deadline = monotonic()+self.pause_timeout
            try:
                while self.paused and self.permit!=ident:
                    token.throw_if_cancelled()
                    if monotonic()>=deadline:
                        self.expired = True
                        raise CancelledError("断点等待超时，会话已停止。")
                    self.condition.wait(.025)
                token.throw_if_cancelled()
                if self.permit==ident:
                    self.permit = None
            finally:
                self._local.pop(ident, None)
                self.waiting.remove(key)
                self.entries.remove(entry)
                if self.permit==ident:
                    self.permit = None

    before_node.accepts_activation = True

    def snapshot(self):
        with self.condition:
            return {"paused": self.paused, "waiting": list(self.waiting), "expired": self.expired,
                    "breakpoints": sorted(self.breakpoints), "pause_timeout_s": self.pause_timeout,
                    "entries":list(self.entries),"reason":self.reason if self.paused else ""}

    def toggle_point(self, key):
        with self.condition:
            return self.control("breakpoints", self.breakpoints ^ {str(key)})

    def control(self, action, node_ids=(), invocation_id=None):
        with self.condition:
            if action=="pause":
                self.paused,self.permit,self.bypass,self.reason = True,None,"","user"
            elif action=="resume":
                self.paused,self.permit,self.bypass,self.reason = False,None,"",""
            elif action in ("step","step_into","step_over","step_out"):
                if not self.paused or not self.waiting or self.permit is not None:
                    raise ValueError("还没有卡片停在断点，请先查询运行状态。")
                target = self.entries[0] if invocation_id is None else next(
                    (e for e in self.entries if str(e["invocation_id"])==str(invocation_id)),None)
                if target is None:
                    raise ValueError("SESSION_MISMATCH 等待中的执行实例已变化")
                key = target["node_id"]
                if action=="step_out" and "/" not in key:
                    raise ValueError("当前位于根工作流，不能跳出")
                self.bypass = (key+"/" if action=="step_over" else
                               key.rsplit("/",1)[0]+"/" if action=="step_out" else "")
                self.reason = "step"
                self.permit = target["invocation_id"]
            elif action == "breakpoints":
                self.breakpoints = self._validate(node_ids)
            else:
                raise ValueError("未知调试操作。")
            self.condition.notify_all()
            return self.snapshot()
