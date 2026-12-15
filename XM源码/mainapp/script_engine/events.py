from __future__ import annotations
import base64 as _afb
_afk = b'\xb6A\xafmQW\xcd\xe5xDv\x91\xd4<\x8dn\x82\xf2\xea\x1d8o\xbak'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import threading
import time
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping, Optional


class SessionState:
    IDLE = _afd('/wXjKA==')
    VALIDATING = _afd('4ADjJBUWmaw2Aw==')
    STARTING = _afd('5RXuPwUeg6I=')
    ARMED = _afd('9xPiKBU=')
    RUNNING = _afd('5BThIxgZig==')
    STOPPING = _afd('5RXgPQEeg6I=')
    FINALIZING = _afd('8AjhLB0el6w2Aw==')
    COMPLETED = _afd('9Q7iPR0SmaA8')
    STOPPED = _afd('5RXgPQESiQ==')
    FAILED = _afd('8ADmIRQT')


_x900d = frozenset(
    {
        SessionState.COMPLETED,
        SessionState.STOPPED,
        SessionState.FAILED,
    }
)


def is_terminal(state: str) -> bool:
    return state in _x900d


@dataclass(frozen=True)
class EngineEvent:
    kind: str
    script_name: str = ""
    session_id: str = ""
    state: str = SessionState.IDLE
    node_id: Optional[str] = None
    card_id: Optional[str] = None
    input_port: Optional[str] = None
    message: str = ""
    details: Mapping[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    seq: Optional[int] = None
    t_ms: Optional[float] = None
    invocation_id: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, _afd('0iTbDDg7vg=='), MappingProxyType(dict(self.details)))


class EventEmitter:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._listeners: list[Callable[[EngineEvent], Any]] = []

    def subscribe(self, listener: Callable[[EngineEvent], Any]) -> Callable[[EngineEvent], Any]:
        if not callable(listener):
            raise TypeError(_afd('2ijcGTQ5qJdYKQPioBzvC6KRi3FUDtgH0w=='))
        with self._lock:
            if listener not in self._listeners:
                self._listeners.append(listener)
        return listener

    def unsubscribe(self, listener: Callable[[EngineEvent], Any]) -> bool:
        with self._lock:
            try:
                self._listeners.remove(listener)
                return True
            except ValueError:
                return False

    def listeners_snapshot(self) -> tuple[Callable[[EngineEvent], Any], ...]:
        with self._lock:
            return tuple(self._listeners)

    def emit(self, event: EngineEvent) -> None:
        if not isinstance(event, EngineEvent):
            raise TypeError(_afd('0zfKAyV3oJALMFbzsRzIAOWbhHh9Gd8Fwg=='))
        listeners = self.listeners_snapshot()
        for listener in listeners:
            try:
                listener(event)
            except Exception:
                pass
