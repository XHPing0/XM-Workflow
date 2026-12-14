"""Session-local cooperative breakpoints. No Qt calls on the engine worker threads."""
from threading import Condition
from time import monotonic

from mainapp.script_engine.cancellation import CancelledError


class StepGate:
    def __init__(self, graph, breakpoints, pause_timeout=120):
        self.eligible = {str(n["id"]) for n in graph["nodes"] if n["type"] not in ("启停", "中转")}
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

    def before_node(self, node, token):
        key = str(node.node_id)
        with self.condition:
            if key in self.breakpoints:
                self.paused = True
            if not self.paused:
                return
            self.waiting.append(key)
            deadline = monotonic() + self.pause_timeout
            try:
                while self.paused and self.permit != key:
                    token.throw_if_cancelled()
                    if monotonic() >= deadline:
                        self.expired = True
                        raise CancelledError("断点等待超时，会话已停止。")
                    self.condition.wait(.05)
                token.throw_if_cancelled()
                if self.permit == key:
                    self.permit = None
            finally:
                self.waiting.remove(key)

    def snapshot(self):
        with self.condition:
            return {"paused": self.paused, "waiting": list(self.waiting), "expired": self.expired,
                    "breakpoints": sorted(self.breakpoints), "pause_timeout_s": self.pause_timeout}

    def control(self, action, node_ids):
        with self.condition:
            if action == "pause":
                self.paused = True
            elif action == "resume":
                self.paused = False
                self.permit = None
            elif action == "step":
                if not self.paused or not self.waiting or self.permit is not None:
                    raise ValueError("还没有卡片停在断点，请先查询运行状态。")
                self.permit = self.waiting[0]
            elif action == "breakpoints":
                self.breakpoints = self._validate(node_ids)
            else:
                raise ValueError("未知调试操作。")
            self.condition.notify_all()
            return self.snapshot()
