"""Monotonic runtime evidence. No Qt dependency, no pixels or user text in spans."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from threading import Lock
from time import perf_counter_ns
from collections import OrderedDict
import re


active = ContextVar("xm_invocation", default=None)


class RunClock:
    def __init__(self):
        self.start = perf_counter_ns()
        self._seq = self._calls = 0
        self.lock = Lock()
        self.warnings = OrderedDict()

    def admit(self, key):
        """Merge identical recovery notices per run/card for five seconds."""
        now = perf_counter_ns()
        with self.lock:
            last, skipped = self.warnings.get(key, (None, 0))
            if last is not None and now - last < 5_000_000_000:
                self.warnings[key] = (last, skipped + 1)
                return None
            self.warnings[key] = (now, 0)
            self.warnings.move_to_end(key)
            if len(self.warnings) > 256:
                self.warnings.popitem(last=False)
            return skipped

    def stamp(self):
        with self.lock:
            self._seq += 1
            return self._seq, (perf_counter_ns() - self.start) / 1e6

    def invocation(self):
        with self.lock:
            self._calls += 1
            return str(self._calls)


class Invocation:
    def __init__(self, session, node, queued_ns, role):
        self.session = session
        self.node = node
        self.id = session.clock.invocation()
        self.role = role
        self.started = perf_counter_ns()
        self.queue_ms = (self.started - queued_ns) / 1e6 if queued_ns else None
        self.stages = {}
        self.frame = None
        self.input_epoch = getattr(getattr(session,"control",None),"epoch",0)

    def evidence(self):
        result = {"node_type": self.node.node_type, "role": self.role,
                  "duration_ms": (perf_counter_ns() - self.started) / 1e6,
                  "queue_ms": self.queue_ms, **self.stages}
        if self.frame is not None:
            result.update(self.frame)
        return result

    def emit(self, kind, **details):
        self.session._emit(kind, node=self.node, details=details)

    def failed(self, exc):
        from .diagnostics import failure
        self.emit("node_failed", **self.evidence(), **failure(exc, self.node.node_type))


def fallback(stage, primary, secondary):
    """Report only a completed fallback. Never accept images, parameters or exception text."""
    scope = active.get()
    if scope is None or stage not in ("capture", "ocr", "image", "color"):
        return
    if not all(isinstance(v,str) and re.fullmatch("[a-zA-Z0-9_-]{1,32}", v) for v in (primary,secondary)):
        return
    key = (scope.session.session_id,scope.node.node_id,stage,primary,secondary)
    skipped = scope.session.clock.admit(key)
    if skipped is not None:
        scope.emit("diagnostic.fallback", stage=stage, primary=primary, secondary=secondary,
                   code="XM_FALLBACK", severity="warning", suppressed=skipped, node_type=scope.node.node_type)


@contextmanager
def invocation(session, node, queued_ns=None, role="flow"):
    context = Invocation(session, node, queued_ns, role)
    key = active.set(context)
    try:
        yield context
    finally:
        active.reset(key)


def duration(stage, start_ns):
    current = active.get()
    if current is not None:
        current.stages[stage] = current.stages.get(stage, 0) + (perf_counter_ns() - start_ns) / 1e6


def call(stage, fn, *args, **kwargs):
    if active.get() is None:
        return fn(*args, **kwargs)
    started = perf_counter_ns()
    try:
        return fn(*args, **kwargs)
    finally:
        duration(stage, started)


def timed(stage):
    """Inclusive stage timings may overlap. They are not additive."""
    def decorate(fn):
        @wraps(fn)
        def measure(*args, **kwargs):
            return call(stage, fn, *args, **kwargs)
        return measure
    return decorate
