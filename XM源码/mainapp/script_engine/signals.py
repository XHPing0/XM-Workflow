from __future__ import annotations
import base64 as _afb
_afk = b'W\x80\xe73(\xe9\xf7\x8er?l\xacyga\x12j\xfe\x93\x82a\x9e:\x1a'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import threading
from collections import deque
from typing import Any, Callable, Optional


try:
    from PySide6.QtCore import QObject, Signal, Slot, QTimer

    class EngineSignalBridge(QObject):
        







        event_received = Signal(object)




        _FLUSH_BATCH = 300


        _QUEUE_CAP = 3000

        def __init__(self, parent: Optional[QObject] = None) -> None:
            super().__init__(parent)
            self._manager = None
            self._pending: deque = deque()
            self._urgent: deque = deque()
            self._lock = threading.Lock()
            self._poll_timer = QTimer(self)
            self._poll_timer.setInterval(50)
            self._poll_timer.timeout.connect(self._flush)
            self._poll_timer.start()

        def attach(self, manager: Any) -> None:
            if manager is self._manager:
                return
            self.detach()
            self._manager = manager
            manager.subscribe(self._receive)

        def detach(self) -> None:
            manager = self._manager
            self._manager = None
            if manager is not None:
                manager.unsubscribe(self._receive)

        @staticmethod
        def _is_critical(event: Any) -> bool:
            

            try:
                kind = str(getattr(event, _afd('POmJVw=='), "") or "")
            except Exception:
                kind = ""
            if kind in ("watchdog.waiting","watchdog.verified","watchdog.recovery","trigger.takeover",
                        "trigger.resumed","trigger.manual","supervision.manual"):
                return True
            return kind in (_afd('JPSGR00='), _afd('MvKVXFo='), _afd('JPmUR02EqPobUgne'))

        @Slot(object)
        def _receive(self, event: Any) -> None:

            try:
                with self._lock:
                    if self._is_critical(event):


                        self._urgent.append(event)
                    elif len(self._pending) + len(self._urgent) >= self._QUEUE_CAP:


                        return
                    else:
                        self._pending.append(event)
            except Exception:
                pass

        def _flush(self) -> None:
            
            try:
                with self._lock:
                    n = min(len(self._urgent), self._FLUSH_BATCH)
                    items = [self._urgent.popleft() for _ in range(n)]
                    m = min(len(self._pending), self._FLUSH_BATCH - n)
                    items += [self._pending.popleft() for _ in range(m)]
            except Exception:
                return
            for event in items:
                try:
                    self.event_received.emit(event)
                except Exception:
                    pass

except ImportError:
    class _FallbackSignal:
        def __init__(self) -> None:
            self._listeners: list[Callable[[Any], Any]] = []
            self._lock = threading.Lock()

        def connect(self, listener: Callable[[Any], Any]) -> None:
            with self._lock:
                if listener not in self._listeners:
                    self._listeners.append(listener)

        def disconnect(self, listener: Callable[[Any], Any]) -> None:
            with self._lock:
                try:
                    self._listeners.remove(listener)
                except ValueError:
                    pass

        def emit(self, event: Any) -> None:
            with self._lock:
                listeners = tuple(self._listeners)
            for listener in listeners:
                try:
                    listener(event)
                except Exception:
                    pass

    class EngineSignalBridge:
        def __init__(self, parent: Any = None) -> None:
            self.event_received = _FallbackSignal()
            self._manager = None

        def attach(self, manager: Any) -> None:
            if manager is self._manager:
                return
            self.detach()
            self._manager = manager
            manager.subscribe(self._receive)

        def detach(self) -> None:
            manager = self._manager
            self._manager = None
            if manager is not None:
                manager.unsubscribe(self._receive)

        def _receive(self, event: Any) -> None:
            self.event_received.emit(event)
