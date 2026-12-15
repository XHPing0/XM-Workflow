"""State belonging to one recognition invocation. Shared by live and simulated input."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import time

from .telemetry import timed
from .values import ParameterPacket, PointValue


@dataclass
class Direction:
    previous: tuple[int, int] | None = None
    count: int = 0
    last_frame: object = None
    previous_valid: tuple[int, int] | None = None
    dx: int = 0
    dy: int = 0

    def step(self, point, direction, minimum, required, frame=None):
        if frame is not None and frame == self.last_frame:
            return False
        self.last_frame = frame
        self.previous_valid = self.previous
        self.previous = tuple(point) if point is not None else None
        self.dx = self.dy = 0
        if point is None or self.previous_valid is None:
            self.count = 0
            return False
        self.dx = int(point[0]) - self.previous_valid[0]
        self.dy = int(point[1]) - self.previous_valid[1]
        distance = {"向右": self.dx, "向左": -self.dx, "向上": -self.dy, "向下": self.dy}[direction]
        self.count = self.count + 1 if distance > 0 and distance >= minimum else 0
        return self.count >= required

    def result(self, params, matched, space, origin=(0, 0), elapsed_ms=0):
        # Only the confirmed, current point is actionable. Historical coordinates
        # stay in metadata so a mouse/relay never sees two PointValues.
        direction = params.get("判定方向", "向右")
        def absolute(point):
            return (int(origin[0]) + point[0], int(origin[1]) + point[1]) if point is not None else None
        current = absolute(self.previous)
        fields = {"direction": direction, "dx": self.dx, "dy": self.dy}
        if matched and current is not None and params.get("输出中心坐标"):
            fields["direction_center"] = PointValue(space, *current)
        info = dict(node_type="变化", detect_mode="方向侦测", direction=direction,
                    detect_type=params.get("侦测类型", "图片"), min_move_px=params.get("最小位移px", 4),
                    confirm_frames=params.get("确认帧数", 3), interval_ms=params.get("轮询间隔ms", 200),
                    matched=matched, dx=self.dx, dy=self.dy, confirmed=self.count,
                    displacement_px=abs(self.dx if direction in ("向右", "向左") else self.dy),
                    previous_point=absolute(self.previous_valid), current_point=current,
                    coord_space=space, duration_ms=elapsed_ms, frame_id=self.last_frame)
        return ParameterPacket(fields, info, source_node="变化"), info


@dataclass
class DetectorState:
    direction: Direction = field(default_factory=Direction)
    confirmed: str | None = None
    candidate: str | None = None
    count: int = 0
    pending: bool = False
    start: float = field(default_factory=lambda:local_clock())

    def checkpoint(self,token):
        from .supervision import wait_boundary
        if token is not None and wait_boundary(token):
            self.count = 0
            self.candidate = self.confirmed = None
            self.direction = Direction()
            self.pending = False
            return True
        return False

    def observe_stream(self):
        from .telemetry import active
        frame = getattr(active.get(), "snapshot", None)
        if frame is not None:
            if getattr(self, "stream", frame.stream_id) != frame.stream_id:
                self.candidate = self.confirmed = None
                self.count = 0
                self.direction = Direction()
            self.stream = frame.stream_id
        return frame

    def transition(self, value, vanish, required):
        self.count = self.count + 1 if self.candidate == value else 1
        self.candidate = value
        goal = "其他" if vanish else "目标"
        if self.count < required or value not in ("基础", goal):
            return False
        previous, self.confirmed = self.confirmed, value
        return previous == "基础" and value == goal


_member = ContextVar("detector_member", default=None)


@contextmanager
def one_step(state):
    """A composite owns its polling clock. A member samples once per round."""
    state.pending = False
    token = _member.set(state)
    try:
        yield
    finally:
        _member.reset(token)


def as_member():
    return _member.get()


def detector():
    return _member.get() or DetectorState()


def local_clock():
    from .supervision import local_time
    return local_time()


@timed("wait_ms")
def wait_poll(token, interval_ms, deadline):
    """Cancellation interrupts a polling interval, including the final partial one."""
    state = _member.get()
    if state is not None:
        state.pending = True
        return False
    delay = interval_ms / 1000
    if deadline is not None:
        delay = min(delay, deadline - local_clock())
    if delay > 0:
        if token is None:
            time.sleep(delay)
        else:
            token.wait(delay)
            token.throw_if_cancelled()
    from .telemetry import active
    scope = active.get()
    if scope is not None:
        scope.round = None
    return deadline is None or local_clock() < deadline
