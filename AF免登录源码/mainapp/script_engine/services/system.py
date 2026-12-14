from __future__ import annotations
import base64 as _afb
_afk = b'G\x89\x15[\x82\xa0\xe5\xfb*xt\xe3u\xe9i\xd3\x03\x95\xf7\x9c\xc7\xebCe'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import subprocess
import time
from types import MappingProxyType
from typing import Any, Mapping, Optional, Sequence

from mainapp.script_engine.cancellation import CancellationToken
from mainapp.script_engine.models import NodeType
from mainapp.script_engine.values import ParameterPacket

from .base import (
    ActionOutcome,
    NodeExecutionError,
    ResourceMissingError,
    RuntimeEnvironment,
    ensure_str,
    make_action_packet,
)


_x5501 = {_afd('oQCGvj4gAlOhnc5s'), _afd('oDKGvR8/DUSxn9xo'), _afd('ogymvR4a'), _afd('rg6YvhIP'), _afd('oReRvjkaDVWLnuNVkHDB'), _afd('rya4sh0TA2mHnv5G')}


class SystemActionService:
    def __init__(self) -> None:
        pass

    def execute_system(self, params: Mapping[str, Any],
                       env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> ActionOutcome:
        action = ensure_str(params.get(_afd('oRqYvz88AkqRnepo'), ""), default="")
        if action not in _x5501:
            raise NodeExecutionError(f"unsupported system action: {action!r}")
        if token is not None:
            token.throw_if_cancelled()
        if action == _afd('oQCGvj4gAlOhnc5s'):
            path = _xc085(params)
            self._open_program(path, env, token)
            return ActionOutcome(make_action_packet(metadata={
                _afd('KeZxPt3UnItP'): NodeType.SYSTEM,
                _afd('JuphMu3O'): _afd('KPlwNd3Ql5RNChWO'),
                _afd('N+hhMw=='): path,
            }), MappingProxyType({_afd('JuphMu3O'): _afd('KPlwNd3Ql5RNChWO'), _afd('N+hhMw=='): path}))
        if action == _afd('oDKGvR8/DUSxn9xo'):
            target = _xdc4d(params)
            self._kill_process(target, env, token)
            return ActionOutcome(make_action_packet(metadata={
                _afd('KeZxPt3UnItP'): NodeType.SYSTEM,
                _afd('JuphMu3O'): _afd('LOB5N93Ql5RJHQeQ'),
                _afd('M+hnPOfU'): target,
            }), MappingProxyType({_afd('JuphMu3O'): _afd('LOB5N93Ql5RJHQeQ'), _afd('M+hnPOfU'): target}))
        if action == _afd('ogymvR4a'):
            self._shutdown(force=False, env=env, token=token)
            return ActionOutcome(make_action_packet(metadata={
                _afd('KeZxPt3UnItP'): NodeType.SYSTEM,
                _afd('JuphMu3O'): _afd('NOFgL+bPkpU='),
            }), MappingProxyType({_afd('JuphMu3O'): _afd('NOFgL+bPkpU=')}))
        if action == _afd('rg6YvhIP'):
            self._shutdown(force=True, env=env, token=token)
            return ActionOutcome(make_action_packet(metadata={
                _afd('KeZxPt3UnItP'): NodeType.SYSTEM,
                _afd('JuphMu3O'): _afd('NexmL+PSkQ=='),
            }), MappingProxyType({_afd('JuphMu3O'): _afd('NexmL+PSkQ==')}))
        if action == _afd('oReRvjkaDVWLnuNVkHDB'):
            seconds = self._timer_seconds(params)



            wait_seconds = seconds
            early_exit = bool(params.get(_afd('ogGlvRUWDUS0nfNZ'), False))
            if early_exit:
                early = self._early_exit_seconds(params)
                wait_seconds = min(early, seconds)
            deadline = time.monotonic() + wait_seconds
            while True:
                if token is not None:
                    token.throw_if_cancelled()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(0.05, remaining))
            return ActionOutcome(make_action_packet(metadata={
                _afd('KeZxPt3UnItP'): NodeType.SYSTEM,
                _afd('JuphMu3O'): _afd('M+B4PvA='),
                _afd('I/xnOvbJipU='): seconds,
                _afd('IuhnN/v/gINDDA=='): early_exit,
                _afd('MOh8L93TgJhFFhCQ'): wait_seconds,
            }), MappingProxyType({
                _afd('JuphMu3O'): _afd('M+B4PvA='),
                _afd('I/xnOvbJipU='): seconds,
                _afd('IuhnN/v/gINDDA=='): early_exit,
                _afd('MOh8L93TgJhFFhCQ'): wait_seconds,
            }))
        if action == _afd('rya4sh0TA2mHnv5G'):
            path = _x43a6(params)
            if not path:
                raise NodeExecutionError(_afd('rya4sh0TA2mHnv5GVZsMonb8hfm0y6r69GC3ymQ2Yh+Rzg=='))
            if not os.path.exists(path):
                raise ResourceMissingError(f"audio file not found: {path}")
            from .audio import play_sound_file
            play_sound_file(path)
            return ActionOutcome(make_action_packet(metadata={
                _afd('KeZxPt3UnItP'): NodeType.SYSTEM,
                _afd('JuphMu3O'): _afd('MeZ8OOc='),
                _afd('IeB5Pg=='): path,
            }), MappingProxyType({_afd('JuphMu3O'): _afd('MeZ8OOc='), _afd('IeB5Pg=='): path}))
        raise NodeExecutionError(f"unhandled system action: {action!r}")

    def _timer_seconds(self, params: Mapping[str, Any]) -> float:
        
        raw = params.get(_afd('rye0vRUWA2yckeFc'), params.get(_afd('oR6jshcf'), 0))
        try:
            seconds = max(0, float(str(raw or _afd('dw==')).strip() or _afd('dw==')))
        except Exception:
            seconds = 0.0
        if seconds <= 0:
            raise NodeExecutionError(_afd('oReRvjkaDVWLnuNVkHDB83HwhumumSYWZ2G7+mQ3Ux29zp12yslX8zM='))
        return seconds

    def _early_exit_seconds(self, params: Mapping[str, Any]) -> float:
        
        raw = params.get(_afd('rzaLvgUaAly4'), params.get(_afd('rzaLvgUa'), 0))
        try:
            seconds = max(0, float(str(raw or _afd('dw==')).strip() or _afd('dw==')))
        except Exception:
            seconds = 0.0
        if seconds <= 0:
            raise NodeExecutionError(_afd('oReRvjkaDVWLnuNVkHDB++YdR3pQXava2WyS4auAl55bDR2REJpJO7wLEht9DOT3Z7c1aw=='))
        return seconds

    def _open_program(self, path: str, env: RuntimeEnvironment,
                      token: Optional[CancellationToken]) -> None:
        if not path:
            raise NodeExecutionError(_afd('KPlwNd3Ql5RNChWOVZsMonb8hfm0y6TNzGyv1GoXSh6U/A=='))
        if not os.path.exists(path):
            raise ResourceMissingError(f"program not found: {path}")
        if token is not None:
            token.throw_if_cancelled()
        argv = [str(path)]
        try:
            subprocess.Popen(argv, shell=False, close_fds=True)
        except Exception as exc:
            raise NodeExecutionError(f"failed to launch program: {exc}") from exc

    def _kill_process(self, target: str, env: RuntimeEnvironment,
                      token: Optional[CancellationToken]) -> None:
        if not target:
            raise NodeExecutionError(_afd('LOB5N93Ql5RJHQeQVZsMonb8hfm0y6va3G690GcwaNtFClSzPK0='))
        if token is not None:
            token.throw_if_cancelled()
        target_s = str(target).strip()
        argv: Sequence[str]
        try:
            pid = int(target_s)
            argv = (_afd('M+hmMOnJiZc='), _afd('aM8='), _afd('aNlcHw=='), str(int(pid)))
        except Exception:
            argv = (_afd('M+hmMOnJiZc='), _afd('aM8='), _afd('aMBY'), str(target_s))
        try:
            subprocess.Popen(list(argv), shell=False, close_fds=True)
        except Exception as exc:
            raise NodeExecutionError(f"taskkill failed: {exc}") from exc

    def _shutdown(self, *, force: bool, env: RuntimeEnvironment,
                  token: Optional[CancellationToken]) -> None:
        if token is not None:
            token.throw_if_cancelled()
        argv: Sequence[str]
        if force:
            argv = (_afd('NOFgL+bPkpU='), _afd('aPs='), _afd('aP0='), _afd('dw=='), _afd('aO8='))
        else:
            argv = (_afd('NOFgL+bPkpU='), _afd('aPo='), _afd('aP0='), _afd('dw=='), _afd('aO8='))
        try:
            subprocess.Popen(list(argv), shell=False, close_fds=True)
        except Exception as exc:
            raise NodeExecutionError(f"shutdown invocation failed: {exc}") from exc


def _xc085(params: Mapping[str, Any]) -> str:
    candidates = []
    for key in (_afd('oCGevjgvDUyFncpn'), _afd('rz66vjwk'), _afd('N+hhMw==')):
        v = params.get(key)
        if v:
            candidates.append(str(v))
    rec = params.get(_afd('oCGevjgv'))
    if isinstance(rec, Mapping):
        for key in (_afd('rz66vjwk'), _afd('N+hhMw=='), _afd('oCGevjgvDUyFncpn')):
            v = rec.get(key)
            if v:
                candidates.append(str(v))
    for cand in candidates:
        s = str(cand or "").strip()
        if s:
            return s
    return ""


def _xdc4d(params: Mapping[str, Any]) -> str:
    for key in (_afd('oDKGvR8/AlOhnc5s'), _afd('rzaOvCorAGun'), _afd('rzaOvCor'), _afd('F8BR'), _afd('N+Bx'), _afd('rzaOvCorA1utkNtl')):
        v = params.get(key)
        if v is not None and str(v).strip():
            return str(v).strip()
    rec = params.get(_afd('rzaOvCor'))
    if isinstance(rec, Mapping):
        for key in (_afd('rzaOvCorAGun'), _afd('F8BR'), _afd('N+Bx')):
            v = rec.get(key)
            if v is not None and str(v).strip():
                return str(v).strip()
    return ""


def _x43a6(params: Mapping[str, Any]) -> str:
    for key in (_afd('rhamsiAxA22tnM9V'), _afd('oiqlsh0TA22tnM9V'), _afd('JvxxMu3/g5JGHQ=='), _afd('oiqlsh0T')):
        v = params.get(key)
        if v is not None and str(v).strip():
            return str(v).strip()
    rec = params.get(_afd('rhamsiAx'))
    if isinstance(rec, Mapping):
        for key in (_afd('rz66vjwk'), _afd('N+hhMw=='), _afd('oR+SvzkW')):
            v = rec.get(key)
            if v is not None and str(v).strip():
                return str(v).strip()
    return ""