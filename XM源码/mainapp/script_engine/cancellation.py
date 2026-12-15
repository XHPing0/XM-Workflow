from __future__ import annotations
import base64 as _afb
_afk = b'j\x01,GfX5.|\x1b\xc6\xc0\xbcct\xbaso\xedG;\x9d\x96\x9b'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import threading
from typing import Iterable, List, Optional


class CancelledError(Exception):
    def __init__(self, reason: Optional[str] = None):
        super().__init__(reason or _afd('CWBCJAM0WUsY'))
        self.reason = reason

    def __repr__(self) -> str:
        return f"CancelledError(reason={self.reason!r})"


class CancellationToken:
    def __init__(self, *, parent: Optional[_afd('KWBCJAM0WU8Icqmu6Awf3x0=')] = None) -> None:
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._cancelled = False
        self._reason: Optional[str] = None
        self._parent: Optional[_afd('KWBCJAM0WU8Icqmu6Awf3x0=')] = parent
        self._children: List[_afd('KWBCJAM0WU8Icqmu6Awf3x0=')] = []

    @classmethod
    def root(cls) -> _afd('KWBCJAM0WU8Icqmu6Awf3x0='):
        return cls()

    @property
    def is_cancelled(self) -> bool:
        with self._lock:
            if self._cancelled:
                return True
        if self._parent is not None and self._parent.is_cancelled:
            return True
        return False

    @property
    def reason(self) -> Optional[str]:
        with self._lock:
            if self._cancelled:
                return self._reason
        if self._parent is not None:
            return self._parent.reason
        return None

    def child(self) -> _afd('KWBCJAM0WU8Icqmu6Awf3x0='):
        with self._lock:
            child = CancellationToken(parent=self)
            self._children.append(child)
            cancelled = self._cancelled
            reason = self._reason
        if cancelled:
            child._cascade(reason)
        return child

    def cancel(self, reason: Optional[str] = None) -> None:
        children_to_cancel: List[_afd('KWBCJAM0WU8Icqmu6Awf3x0=')] = []
        with self._cond:
            if self._cancelled:
                return
            self._cancelled = True
            self._reason = reason if reason is not None else self._reason
            self._cond.notify_all()
            children_to_cancel = list(self._children)
        for ch in children_to_cancel:
            ch._cascade(reason)

    def _cascade(self, parent_reason: Optional[str]) -> None:
        with self._cond:
            if self._cancelled:
                return
            if self._reason is None:
                self._reason = parent_reason
            self._cancelled = True
            self._cond.notify_all()
            children = list(self._children)
        for ch in children:
            ch._cascade(parent_reason)

    def wait(self, timeout: Optional[float] = None) -> bool:
        if self.is_cancelled:
            return True
        with self._cond:
            if self._cancelled:
                return True
            self._cond.wait(timeout=timeout)
            return self._cancelled

    def throw_if_cancelled(self) -> None:
        if self.is_cancelled:
            raise CancelledError(self.reason)

    def detach(self):
        """Drop completed children without changing cancellation of active work."""
        parent = self._parent
        if parent is not None:
            with parent._lock:
                try:
                    parent._children.remove(self)
                except ValueError:
                    pass

    def children(self) -> Iterable[_afd('KWBCJAM0WU8Icqmu6Awf3x0=')]:
        with self._lock:
            return tuple(self._children)
