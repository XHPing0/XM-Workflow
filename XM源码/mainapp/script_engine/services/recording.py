from __future__ import annotations
import base64 as _afb
_afk = b'o\x14\xfa\x83\x171\xf9\x1d\xfe\n.\xb4\xbb\xf6\x01E\xfe\x93\x14*\xe49\x19\x8b'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import threading
import time
from types import MappingProxyType
from typing import Any, Dict, List, Mapping, Optional, Tuple

from mainapp.script_engine.cancellation import CancellationToken
from mainapp.script_engine.models import NodeType
from mainapp.script_engine.values import ParameterPacket

from .base import (
    ActionOutcome,
    InputLedger,
    NodeExecutionError,
    ResourceMissingError,
    RuntimeEnvironment,
    acquire_resources,
    ensure_bool,
    ensure_int,
    ensure_str,
    interruptible_sleep,
    make_action_packet,
)


class RecordingService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._playbacks: Dict[str, _afd('MESW4m5TmH6VQk/a35pk')] = {}

    def play_recording(self, params: Mapping[str, Any],
                       env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> ActionOutcome:

        env = env.with_target_window(params)
        # 勾了「绑定目标窗口」但窗口不在 -> 直接报错停下, 与识别卡/键鼠卡同一份判定。
        # 录制卡与 3D寻路卡都从这里进(寻路在下面委托给 run_pathfinding_recording),
        # 所以这一处就把两张卡都盖住了。理由同键鼠卡: 没有句柄时前台模式照样做
        # 全局注入, 会把操作发到别的窗口上; 抓图也抓不到正确的画面。
        from mainapp.script_engine.services.base import ensure_bound_window
        ensure_bound_window(params, env)

        try:
            from .pathfinding import is_pathfinding_card
            pathfinding_card = bool(is_pathfinding_card(params))
        except Exception:
            pathfinding_card = False
        if pathfinding_card:
            # 「3D寻路录制」卡**不认 .jslz 事件流**, 它要的是另一条链路:
            # 实时小地图抓帧 + 寻路回放引擎 + 键鼠注入。整条链路在
            # services/pathfinding.run_pathfinding_recording 里, 与卡片编辑器
            # 「⑤ 回放测试」页共用同一个引擎与同一个注入通道。
            # 顺序很重要: 必须在这一步分流, 放它往下走只会掉进录制文件解析,
            # 报一个牛头不对马嘴的 'recording file missing on disk'。
            from .pathfinding import run_pathfinding_recording
            return run_pathfinding_recording(params, env, token)
        script_name = str(env.script_name or "")
        script_dir = str(env.script_dir or "")
        draft_name = _xefa7(params, env)
        if not script_name:
            raise ResourceMissingError(_afd('HXGZ7GVVkHOZKl3RyYBoJpuzZk+VTHD5Cmfa8HRDkG2KVUDV1pMhLJCzcUSSUGvkAXmf7WM='))
        if not draft_name:
            raise ResourceMissingError(_afd('HXGZ7GVVkHOZKl7VyZdsNt7+fVmXUHfsT/FHFvK5T/trusg5FRORyA=='))
        path = _resolve_jslz_path(script_dir, script_name, params, draft_name)
        if not path:
            raise ResourceMissingError(f"recording file not found: {draft_name}")
        if not os.path.exists(path):
            raise ResourceMissingError(f"recording file missing on disk: {path}")

        events = _xf7fd(path)
        if not events:
            raise ResourceMissingError(f"recording file is empty: {path}")


        try:
            from mainapp.script_engine import coord_scale
            if coord_scale.is_active():
                events = coord_scale.scale_recording_events(events)
        except Exception:
            pass

        inject_mode = ensure_str(params.get(_afd('iadSZpKUH7Vf77A/'), _afd('iY1UaperEIlQ45IU')), default=_afd('iY1UaperEIlQ45IU'))
        loops = _xeb7c(params.get(_afd('iqpQZJmeH7Ff7LsE'), 1), default=1, lo=1, hi=999)
        speed = _x77b2(params.get(_afd('io9kZYOPEJ1h75QS'), 1.0), default=1.0, lo=0.05, hi=8.0)
        hwnd = int(env.bound_hwnd() or 0)
        target_hwnd = int(params.get(_afd('iI9UZbe2Hrdp76EXXnmko2EX'), hwnd) or hwnd)
        lease = None
        handle = None
        try:
            lease = acquire_resources(env, (_afd('CXuI5nBDlmiQbg=='), _afd('BHGD4XhQi3k='), _afd('AnuP8HI=')),
                                      token=token, timeout=10.0)
            handle = self._start_playback(events=events, loops=loops, speed=speed,
                                          inject_mode=inject_mode,
                                          target_hwnd=target_hwnd,
                                          token=token, env=env)
            self._wait_for_handle(handle, token, env)
        finally:
            if handle is not None:
                self._release_handle(handle)
            if lease is not None:
                try:
                    lease.release()
                except Exception:
                    pass

        return ActionOutcome(make_action_packet(metadata={
            _afd('AXue5khFgG2b'): NodeType.RECORDING,
            _afd('C2ab5WNul3yTbw=='): draft_name,
            _afd('A3uV80hSlmiQfg=='): loops,
            _afd('HGSf5nM='): speed,
        }), MappingProxyType({
            _afd('C2ab5WNul3yTbw=='): draft_name,
            _afd('H3WO6w=='): path,
            _afd('CmKf7WNumnKLZFo='): len(events),
            _afd('A3uV80hSlmiQfg=='): loops,
            _afd('HGSf5nM='): speed,
            _afd('BnqQ5nRFpnCRbks='): inject_mode,
        }))

    def _start_playback(self, *, events: List[Dict[str, Any]],
                         loops: int, speed: float,
                         inject_mode: str, target_hwnd: int,
                         token: Optional[CancellationToken],
                         env: RuntimeEnvironment) -> _afd('MESW4m5TmH6VQk/a35pk'):
        playback = _xf3d2()
        if playback is None:
            raise NodeExecutionError(_afd('PXGZ7GVVkHOZWkLVwpRgJpWzYUSFT3jiA3WY73I='))
        if not playback.play(events, loops=loops, speed=float(speed),
                             target_hwnd=int(target_hwnd),
                             suppress_engine=None, inject_mode=str(inject_mode)):
            raise NodeExecutionError(_afd('CXWT73JV2WmRKl3A2oR1ZYz2d0WWXXDlCDSK73ZIm3ydYQ=='))
        handle = _PlaybackHandle(playback, env.session_id)
        with self._lock:
            self._playbacks[handle.handle_id] = handle
        if token is not None:
            cancel_watcher = _CancelWatcher(token, handle)
            cancel_watcher.start()
            handle.attach_cancellation(cancel_watcher)
        return handle

    def _wait_for_handle(self, handle: _afd('MESW4m5TmH6VQk/a35pk'),
                         token: Optional[CancellationToken],
                         env: RuntimeEnvironment) -> None:
        try:
            while True:
                if handle.is_finished():
                    return
                if token is not None:
                    token.throw_if_cancelled()
                interruptible_sleep(token, 0.2)
        finally:
            self._release_handle(handle)

    def _release_handle(self, handle: _afd('MESW4m5TmH6VQk/a35pk')) -> None:
        try:
            handle.release()
        except Exception:
            pass
        with self._lock:
            self._playbacks.pop(handle.handle_id, None)


def _xefa7(params: Mapping[str, Any], env: RuntimeEnvironment) -> str:
    name = ensure_str(params.get(_afd('iqlvZp+HH4hO7KMaXmaM'), ""), default="")
    if name:
        return name
    name = ensure_str(params.get(_afd('iqlvZp+HHI1z7YkE'), ""), default="")
    if name:
        return name
    name = ensure_str(params.get(_afd('iqlvZp+HEJhz7ZMa'), ""), default="")
    if not name:
        return ""
    if isinstance(params.get(_afd('iqlvZp+HEJhz7ZMa')), Mapping):
        cand = params[_afd('iqlvZp+HEJhz7ZMa')].get(_afd('AXWX5g==')) or params[_afd('iqlvZp+HEJhz7ZMa')].get(_afd('C2ab5WNul3yTbw=='))
        if cand:
            return ensure_str(cand, default="")
    return ""


def _resolve_jslz_path(script_dir: str, script_name: str,
                       params: Mapping[str, Any],
                       draft_name: str) -> Optional[str]:
    candidates: List[str] = []
    safe = _safe_draft_name(draft_name)
    display_name = ensure_str(params.get(_afd('MEue6mRBlXyHVUDV1pM='), ""), default="")
    card_id = ensure_str(params.get(_afd('MEuZ4mVVpnSa'), ""), default="")
    if script_dir and safe:
        card_folder = _safe_draft_name(f"{display_name}_{card_id}") if display_name or card_id else ""
        if card_folder:
            candidates.append(os.path.join(script_dir, _afd('iqlvZp+HHLBm76wc'), card_folder, f"{safe}.jslz"))
        candidates.append(os.path.join(script_dir, _afd('iqlvZp+HHLBm76wc'), f"{safe}.jslz"))
    explicit = ensure_str(params.get(_afd('iqlvZp+HEapR75Aw'), ""), default="")
    if explicit:
        if script_dir and not os.path.isabs(explicit) and os.path.normpath(explicit).startswith("录制存储"+os.sep):
            explicit = os.path.join(script_dir,os.path.normpath(explicit))
        candidates.append(explicit)
    rec = params.get(_afd('iqlvZp+HEJhz7ZMa'))
    if isinstance(rec, Mapping):
        sub = ensure_str(rec.get(_afd('H3WO6w=='), ""), default="")
        if sub:
            candidates.append(sub)
    card_dir = ensure_str(params.get(_afd('iqlvZp+HHoZQ75Mh'), ""), default="")
    base_dir = _recording_base_dir(script_dir, script_name, card_dir)
    if base_dir and safe:
        candidates.append(os.path.join(base_dir, f"{safe}.jslz"))
    for cand in candidates:
        if cand and os.path.exists(cand):
            return str(os.path.abspath(cand))
    if base_dir and safe and os.path.isdir(base_dir):
        direct = os.path.join(base_dir, f"{safe}.jslz")
        return str(os.path.abspath(direct))
    return None


def _recording_base_dir(script_dir: str, script_name: str, card_dir: str) -> str:
    if card_dir and os.path.isabs(card_dir):
        return card_dir
    if script_dir:
        base = os.path.join(script_dir, _afd('iqlvZp+HHLBm76wc'))
        return os.path.join(base, card_dir) if card_dir else base
    docs = _x7387()
    if not docs:
        return ""
    base = os.path.join(str(docs), _afd('LlISBL3Uc7UbhrhRDFPl+GJ1oas='), str(script_name or _afd('iYhQZoaMHI1z75kRX0udo0sS')), _afd('iqlvZp+HHLBm76wc'))
    if card_dir:
        base = os.path.join(base, card_dir)
    return base


def _x7387() -> str:
    try:
        from PySide6.QtCore import QStandardPaths
        return str(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or "")
    except Exception:
        return ""


def _safe_draft_name(name: str) -> str:
    try:
        from mainapp.zujian.draft_jslz import sanitize_draft_name
        return str(sanitize_draft_name(name, fallback="") or "")
    except Exception:
        return ""


def _xf7fd(path: str) -> List[Dict[str, Any]]:
    decode = _x6f5c()
    if decode is None:
        raise NodeExecutionError(_afd('C3GZ7HNUpneNZlSUzphgM5/6eEuGVXw='))
    try:
        with open(path, _afd('HXY=')) as f:
            raw = f.read()
    except Exception as exc:
        raise ResourceMissingError(f"failed to read recording file: {exc}") from exc
    try:
        obj = decode(raw)
    except Exception as exc:
        raise ResourceMissingError(f"failed to decode .jslz: {exc}") from exc
    if not isinstance(obj, Mapping):
        raise ResourceMissingError(_afd('BnqM4ntYnT2Mb03byZJoK5mzZEudVXbqCw=='))
    events = obj.get(_afd('CmKf7WNC')) or []
    if not isinstance(events, list):
        raise ResourceMissingError(_afd('BnqM4ntYnT2Mb03byZJoK5mzcVyBV234'))
    return [dict(e) for e in events if isinstance(e, Mapping)]


def _x6f5c():
    try:
        from mainapp.zujian.draft_jslz import decode_jslz
        return decode_jslz
    except Exception:
        return None


def _xf3d2():
    try:
        from mainapp.zujian.recording_playback import RecordingPlayback
        return RecordingPlayback()
    except Exception:
        return None


def _xeb7c(value: Any, default: int, lo: int, hi: int) -> int:
    try:
        iv = int(value or default)
    except Exception:
        iv = int(default)
    return max(lo, min(hi, iv))


def _x77b2(value: Any, default: float, lo: float, hi: float) -> float:
    try:
        fv = float(value or default)
    except Exception:
        fv = float(default)
    return max(lo, min(hi, fv))


class _PlaybackHandle:
    _ID_LOCK = threading.Lock()
    _ID_SEQ = 0

    def __init__(self, playback, session_id: str) -> None:
        with _PlaybackHandle._ID_LOCK:
            _PlaybackHandle._ID_SEQ += 1
            self.handle_id = f"playback_{_PlaybackHandle._ID_SEQ}"
        self._playback = playback
        self._session_id = str(session_id or "")
        self._cancel_watcher = None
        self._released = False

    def is_finished(self) -> bool:
        try:
            return not bool(self._playback.is_running())
        except Exception:
            return True

    def stop(self) -> None:
        try:
            self._playback.stop()
        except Exception:
            pass

    def attach_cancellation(self, watcher: _afd('MFeb7XRUlUqffk3c3oQ=')) -> None:
        self._cancel_watcher = watcher

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        try:
            self._playback.stop()
        except Exception:
            pass
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            try:
                if not self._playback.is_running():
                    break
            except Exception:
                break
            time.sleep(0.02)
        try:


            release_all = getattr(self._playback, _afd('CXuI4HJui3iSb0/H3qlgKZLMfE+IXQ=='), None)
            if callable(release_all):
                release_all()
            else:
                self._playback.force_release_all_modifiers()
        except Exception:
            pass
        if self._cancel_watcher is not None:
            try:
                self._cancel_watcher.stop()
            except Exception:
                pass
            self._cancel_watcher = None


class _CancelWatcher:
    def __init__(self, token: CancellationToken, handle: _PlaybackHandle) -> None:
        self._token = token
        self._handle = handle
        self._stop_evt = threading.Event()
        self._thread = threading.Thread(target=self._watch, daemon=True)

    def start(self) -> None:
        try:
            self._thread.start()
        except Exception:
            pass

    def stop(self) -> None:
        self._stop_evt.set()

    def _watch(self) -> None:
        while not self._stop_evt.is_set():
            try:
                if self._token.is_cancelled:
                    self._handle.stop()
                    return
            except Exception:
                return
            if self._stop_evt.wait(timeout=0.1):
                return
