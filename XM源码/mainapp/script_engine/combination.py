"""Pure, per-activation three-valued predicates for grouped recognition."""
from __future__ import annotations

OPERATORS = {"all": "全部满足", "any": "任一满足", "at_least": "至少 N 项", "sequence": "按顺序满足"}
RANGES = {
    "min_hits": (1, 32, 1), "confirm_frames": (1, 1000, 1), "hold_ms": (0, 3600000, 0),
    "sequence_window_ms": (1, 3600000, 5000), "interval_ms": (10, 60000, 100),
    "timeout_ms": (1, 86400000, 5000),
}


def validate(params, count):
    operator = params.get("operator", "all")
    if not isinstance(operator, str) or operator not in OPERATORS:
        raise ValueError("operator 应为 all、any、at_least 或 sequence")
    for key, (lo, hi, default) in RANGES.items():
        value = params.get(key, default)
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(f"{key} 需要 {lo} 到 {hi} 的整数")
    if params.get("min_hits", 1) > count:
        raise ValueError("min_hits 不能超过成员数")
    flags = params.get("negate", [False] * count)
    if not isinstance(flags, list) or len(flags) != count or any(type(v) is not bool for v in flags):
        raise ValueError("negate 请按成员顺序逐项提供布尔值")
    if operator == "sequence" and (params.get("hold_ms", 0) or params.get("confirm_frames", 1) > 1):
        raise ValueError("sequence 使用独立的时序窗口，请将 hold_ms 设为 0、confirm_frames 设为 1")


class Combination:
    def __init__(self, params, count):
        validate(params, count)
        self.op = params.get("operator", "all")
        self.required = {"all": count, "any": 1, "at_least": params.get("min_hits", 1)}.get(self.op)
        self.negate = params.get("negate", [False] * count)
        self.k, self.hold = params.get("confirm_frames", 1), params.get("hold_ms", 0)
        self.window = params.get("sequence_window_ms", 5000)
        self.interval, self.timeout = params.get("interval_ms", 100), params.get("timeout_ms", 5000)
        self.temporal = self.op == "sequence" or self.k > 1 or self.hold > 0
        self.source = None
        self.reset()

    def reset(self):
        self.last_frame = self.since = self.previous_time = None
        self.hits = self.progress = 0

    def step(self, values, frame, t_ms, source=None):
        if len(values) != len(self.negate):
            raise ValueError("组合成员数量已变化。")
        if source != self.source:
            self.reset()
            self.source = source
        if self.previous_time is not None and t_ms < self.previous_time:
            raise ValueError("组合样本时间倒退。")
        self.previous_time = t_ms
        effective = [None if raw is None else bool(raw) != neg for raw, neg in zip(values, self.negate)]
        yes, unknown = effective.count(True), effective.count(None)
        reason, result = "", False
        if frame is not None and frame == self.last_frame:
            reason = "duplicate"
        elif self.op == "sequence":
            if self.since is not None and t_ms - self.since > self.window:
                self.progress, self.since, reason = 0, None, "sequence_timeout"
            current = effective[self.progress]
            if current:
                if not self.progress:
                    self.since = t_ms
                self.progress += 1
                result = self.progress == len(values)
            elif current is None:
                result, reason = None, "unavailable"
                self.progress, self.since = 0, None
        else:
            decision = True if yes >= self.required else False if yes + unknown < self.required else None
            if decision is True:
                if self.since is None:
                    self.since = t_ms
                self.hits += 1
                result = self.hits >= self.k and t_ms - self.since >= self.hold
                reason = "" if result else "confirming"
            else:
                self.hits, self.since = 0, None
                result, reason = decision, ("unavailable" if decision is None else "not_matched")
        self.last_frame = frame
        return dict(operator=self.op, matched=result, hits=yes, confirmed=self.hits,
                    progress=self.progress, reason=reason, effective=effective,
                    held_ms=(t_ms - self.since) if self.since is not None else 0,
                    output_port="正则" if result else "负则" if result is False else None)
