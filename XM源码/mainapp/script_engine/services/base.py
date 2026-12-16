from __future__ import annotations
import base64 as _afb
_afk = b'\xe2\xb4\x14\x91\xa6uY\x1d\x93\xc1e?\xbe\x9f\xd99\x9aQ\xd4\xe6\xd5\xeb\xf7k'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import random
import threading
import time
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple

from mainapp.script_engine.cancellation import CancellationToken
from mainapp.script_engine.errors import ScriptEngineError
from mainapp.script_engine.resources import ResourceArbiter
from mainapp.script_engine.values import (
    ParameterPacket,
    PointValue,
    RectValue,
    TextValue,
)


class NodeExecutionError(ScriptEngineError):
    pass


class ResourceMissingError(ScriptEngineError):
    pass


def ensure_bound_window(params: Mapping[str, Any],
                        env: "RuntimeEnvironment") -> None:
    """卡片勾了「绑定目标窗口」, 但那个窗口现在解析不到 -> 直接报错停下。

    绝不允许退化成"拿屏幕绝对坐标去抓图 / 做全局注入"继续跑: 多开时那块屏幕
    区域往往就是另一个实例的窗口 —— 会看错画面、误判命中, 再顺着流程把点击
    发到别的窗口上。宁可报错让用户先把窗口打开。

    识别卡(图片/OCR/颜色/侦测)与键盘/鼠标卡共用这一个判定。
    """
    try:
        from mainapp.zujian.window_target_store import PARAM_ENABLED, PARAM_TARGET
    except Exception:
        try:
            from mainapp.zujian.window_target_store import PARAM_ENABLED
            PARAM_TARGET = _afd('BQ+FdAjvvoY9J8W4WTVO3BXy')
        except Exception:
            return
    try:
        if not bool(dict(params or {}).get(PARAM_ENABLED, False)):
            return                      # 没勾绑定: 本来就按屏幕绝对坐标走, 这是对的
    except Exception:
        return
    try:
        if int(env.bound_hwnd() or 0) > 0:
            return
    except Exception:
        return
    name = ""
    card = ""
    try:
        _p = dict(params or {})
        name = str(_p.get(_afd('vetw+NUFNXzqngte0/o='), "") or "").strip()
        card = str(_p.get(_afd('vet38NQRBnT3'), "") or "").strip()
    except Exception:
        pass
    if name and card:
        who = _afd('ATSYtNUqfG5wQeg=') % (name, card)
    elif name or card:
        who = _afd('ATSYtNWW2ZA=') % (name or card)
    else:
        who = ""
    # 把**绑的是哪个窗口**也报出来: 自动上号这类流程里同时有加速器/登录器/游戏
    # 好几个窗口, 只说"绑定的窗口没找到"用户不知道该开哪一个。
    win = ""
    try:
        _target = dict(params or {}).get(PARAM_TARGET)
        if isinstance(_target, Mapping):
            win = str(_target.get('title', "") or "").strip()
            if not win:
                _path = str(_target.get('process_path', "") or "").strip()
                if _path:
                    import os as _os
                    win = _os.path.basename(_path)
    except Exception:
        win = ""
    win_part = _afd('ATSYtNWW2ZA=') % win if win else ""
    raise ResourceMissingError(
        _afd('BCi+dy/LvJUj5BbaMz4+sB22b3cwRW2MeDDzOzGQ1r62soqDJHd2jn/UXABceBLXYly7NEHfzvgcYoC5M3dmqXLwWAlpZxHjdFGcIUX11fo5VoCwHXd3h33segVVZh7sbl2THEDj6fooUICRJHxZuw==') % (who, win_part))


@dataclass(frozen=True)
class RuntimeEnvironment:
    script_name: str
    script_dir: str
    target_window: Optional[Mapping[str, Any]] = None
    resource_arbiter: Optional[ResourceArbiter] = None
    random: random.Random = field(default_factory=random.Random)
    input_ledger: Optional[_afd('q9pk5NI5PHn0pBc=')] = None
    session_id: str = ""



    event_sink: Optional[Callable[[str, Mapping[str, Any]], None]] = None

    def __post_init__(self) -> None:
        if not isinstance(self.script_name, str):
            object.__setattr__(self, _afd('kddm+NYBBnPyrAA='), str(self.script_name or ""))
        if not isinstance(self.script_dir, str):
            object.__setattr__(self, _afd('kddm+NYBBnn6sw=='), str(self.script_dir or ""))
        if self.target_window is not None and not isinstance(self.target_window, MappingProxyType):
            object.__setattr__(self, _afd('ltVm9sMBBmr6rwFQyQ=='), MappingProxyType(dict(self.target_window)))
        if self.resource_arbiter is not None and not isinstance(self.resource_arbiter, ResourceArbiter):
            raise NodeExecutionError(_afd('kNFn/tMHOnjMoBdd1+u8S7o8oZWhy5UOwtU0w8MGNmjhogB+zP2wTf8j9I+7mIMKjNdx'))
        if not isinstance(self.random, random.Random):
            raise NodeExecutionError(_afd('kNV69ckYeXDmshEf3Pr5WLojtYixhJpFsNV69ckYeXT9shFe0Py8'))
        if self.input_ledger is not None and not isinstance(self.input_ledger, InputLedger):
            raise NodeExecutionError(_afd('i9pk5NIqNXj3pgBNnvKsSu5xtoP1iplLq9pk5NI5PHn0pBcf1/GqTfs/t4M='))
        if not isinstance(self.session_id, str):
            object.__setattr__(self, _afd('kdFn4s8aN0L6pQ=='), str(self.session_id or ""))
        if self.event_sink is not None and not callable(self.event_sink):
            raise NodeExecutionError(_afd('h8Jx/9IqKnT9qkVSy+ytGfg09IW0h5sKgNhx'))

    def with_session_id(self, session_id: str) -> _afd('sMF65c8YPFj9twxN0fG0XPQl'):
        return RuntimeEnvironment(
            script_name=self.script_name,
            script_dir=self.script_dir,
            target_window=self.target_window,
            resource_arbiter=self.resource_arbiter,
            random=self.random,
            input_ledger=self.input_ledger,
            session_id=str(session_id or ""),
            event_sink=self.event_sink,
        )

    def publish(self, kind: str, details: Mapping[str, Any]) -> None:
        




        sink = self.event_sink
        if sink is None:
            return
        try:
            sink(str(kind or ""), dict(details or {}))
        except Exception:
            pass

    def with_target_window(self, params: Optional[Mapping[str, Any]]) -> _afd('sMF65c8YPFj9twxN0fG0XPQl'):
        




        try:
            from mainapp.zujian.window_target_store import card_target_window
            info = card_target_window(params)
        except Exception:
            info = None
        if info is None:
            return self
        return RuntimeEnvironment(
            script_name=self.script_name,
            script_dir=self.script_dir,
            target_window=info,
            resource_arbiter=self.resource_arbiter,
            random=self.random,
            input_ledger=self.input_ledger,
            session_id=self.session_id,
            event_sink=self.event_sink,
        )

    def bound_hwnd(self) -> int:
        info = self.target_window
        if info is None:
            return 0



        try:
            from mainapp.zujian.window_binding import resolve_bound_hwnd
            return int(resolve_bound_hwnd(info) or 0)
        except Exception:
            try:
                return int(info.get(_afd('isN69Q=='), 0) or 0)
            except Exception:
                return 0


@dataclass(frozen=True)
class RecognitionOutcome:
    matched: bool
    packet: ParameterPacket
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.packet, ParameterPacket):
            raise NodeExecutionError(_afd('sNF3/sEbMGn6rgtwy+u6Vvc0+pa0iJwOlpR55NUBeX/24QQf7v6rWPc0oIOnu5YIidFg'))
        if not isinstance(self.details, MappingProxyType):
            object.__setattr__(self, _afd('htFg8M8ZKg=='), MappingProxyType(dict(self.details)))


@dataclass(frozen=True)
class ActionOutcome:
    packet: Optional[ParameterPacket]
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.packet is not None and not isinstance(self.packet, ParameterPacket):
            raise NodeExecutionError(_afd('o9dg+MkbFmjnogpS27GpWPk6sZL1hoIYlpR29IYlOG/yrABL2+2JWPk6sZL1hIVLrNt69A=='))
        if not isinstance(self.details, MappingProxyType):
            object.__setattr__(self, _afd('htFg8M8ZKg=='), MappingProxyType(dict(self.details)))


@dataclass(frozen=True)
class InputRecord:
    input_mode: str
    hwnd: int
    inject_mode: str
    value: Any


class InputLedger:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._keys: Dict[str, Dict[InputRecord, int]] = {}
        self._buttons: Dict[str, Dict[InputRecord, int]] = {}

    def _record(self, storage: Dict[str, Dict[InputRecord, int]], session_id: str,
                record: InputRecord) -> bool:
        if not session_id:
            return False
        with self._lock:
            table = storage.setdefault(str(session_id), {})
            table[record] = int(table.get(record, 0)) + 1
        return True

    def record_key(self, session_id: str, vk: int, input_mode: str = _afd('Bz2ZdCnFv7UyJNmw'),
                   hwnd: int = 0, inject_mode: str = _afd('BC26eCbvsIk9KNmf')) -> bool:
        if int(vk or 0) <= 0:
            return False
        return self._record(self._keys, session_id, InputRecord(
            str(input_mode), int(hwnd or 0), str(inject_mode), int(vk)))

    def record_button(self, session_id: str, button: str, input_mode: str = _afd('Bz2ZdCnFv7UyJNmw'),
                      hwnd: int = 0, inject_mode: str = _afd('BC26eCbvsIk9KNmf')) -> bool:
        if not str(button or ""):
            return False
        return self._record(self._buttons, session_id, InputRecord(
            str(input_mode), int(hwnd or 0), str(inject_mode), str(button)))

    def _forget(self, storage: Dict[str, Dict[InputRecord, int]], session_id: str,
                record: InputRecord) -> int:
        if not session_id:
            return 0
        with self._lock:
            table = storage.get(str(session_id))
            if not table:
                return 0
            count = int(table.get(record, 0))
            if count <= 1:
                table.pop(record, None)
            else:
                table[record] = count - 1
            if not table:
                storage.pop(str(session_id), None)
            return count

    def forget_key(self, session_id: str, vk: int, input_mode: str = _afd('Bz2ZdCnFv7UyJNmw'),
                   hwnd: int = 0, inject_mode: str = _afd('BC26eCbvsIk9KNmf')) -> int:
        return self._forget(self._keys, session_id, InputRecord(
            str(input_mode), int(hwnd or 0), str(inject_mode), int(vk)))

    def forget_button(self, session_id: str, button: str, input_mode: str = _afd('Bz2ZdCnFv7UyJNmw'),
                      hwnd: int = 0, inject_mode: str = _afd('BC26eCbvsIk9KNmf')) -> int:
        return self._forget(self._buttons, session_id, InputRecord(
            str(input_mode), int(hwnd or 0), str(inject_mode), str(button)))

    def snapshot_keys(self, session_id: str) -> Tuple[InputRecord, ...]:
        with self._lock:
            return tuple((self._keys.get(str(session_id)) or {}).keys())

    def snapshot_buttons(self, session_id: str) -> Tuple[InputRecord, ...]:
        with self._lock:
            return tuple((self._buttons.get(str(session_id)) or {}).keys())

    def release_session(self, session_id: str, *, unshared_only: bool = False
                        ) -> Tuple[Tuple[InputRecord, ...], Tuple[InputRecord, ...]]:
        """Atomically claim this session's holds, optionally deferring shared inputs to their last owner."""
        sid = str(session_id or "")
        if not sid:
            return ((), ())
        with self._lock:
            keys = self._keys.pop(sid, {})
            buttons = self._buttons.pop(sid, {})
            if unshared_only:
                def exclusive(owned, remaining):
                    if not owned or not remaining:
                        return tuple(owned)
                    # Different drivers can operate the same physical input.
                    shared = {(r.input_mode, r.hwnd, r.value) for table in remaining.values() for r in table}
                    return tuple(r for r in owned if (r.input_mode, r.hwnd, r.value) not in shared)
                return exclusive(keys, self._keys), exclusive(buttons, self._buttons)
        return (tuple(keys.keys()), tuple(buttons.keys()))

    def known_sessions(self) -> Tuple[str, ...]:
        with self._lock:
            sids = set(self._keys) | set(self._buttons)
        return tuple(sorted(sids))


def coerce_packet_for_recognition(packet: Optional[ParameterPacket]) -> ParameterPacket:
    if packet is None:
        return ParameterPacket.empty()
    if not isinstance(packet, ParameterPacket):
        raise NodeExecutionError(_afd('ktV3+sMBeXDmshEf3Pr5WLoBtZS0hpIfh8ZE8MUePGmzrhcf8PC3XA=='))
    return packet


def coerce_packet_for_actions(packet: Optional[ParameterPacket]) -> ParameterPacket:
    if packet is None:
        return ParameterPacket.empty()
    if not isinstance(packet, ParameterPacket):
        raise NodeExecutionError(_afd('ktV3+sMBeXDmshEf3Pr5WLoBtZS0hpIfh8ZE8MUePGmzrhcf8PC3XA=='))
    return packet


def make_action_packet(fields: Optional[Mapping[str, Any]] = None,
                       metadata: Optional[Mapping[str, Any]] = None,
                       source_node: Optional[str] = None,
                       source_port: Optional[str] = None) -> ParameterPacket:
    field_map: Dict[str, Any] = {}
    meta_map: Dict[str, Any] = {}
    if isinstance(fields, Mapping):
        for k, v in fields.items():
            field_map[str(k)] = v
    if isinstance(metadata, Mapping):
        for k, v in metadata.items():
            meta_map[str(k)] = v
    return ParameterPacket(fields=field_map, metadata=meta_map,
                           source_node=source_node, source_port=source_port)


def interruptible_sleep(token: Optional[CancellationToken], seconds: float) -> None:
    remaining = max(0.0, float(seconds))
    if token is not None:
        token.throw_if_cancelled()
    end = time.perf_counter() + remaining
    while remaining > 0:
        interval = min(0.02, remaining)
        if token is None:
            time.sleep(interval)
        else:
            if token.wait(timeout=interval):
                token.throw_if_cancelled()
        remaining = end - time.perf_counter()
    if token is not None:
        token.throw_if_cancelled()


def acquire_resources(env: RuntimeEnvironment, names: Iterable[str],
                      token: Optional[CancellationToken] = None,
                      timeout: Optional[float] = None):
    arbiter = env.resource_arbiter
    if arbiter is None:
        return None
    resource_list = [str(n) for n in names if str(n)]
    if not resource_list:
        return None
    return arbiter.acquire(resource_list, token=token, timeout=timeout)


def ensure_int(value: Any, *, default: int = 0, field_name: str = "") -> int:
    if value is None or value == "":
        return int(default)
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return int(value)
    try:
        return int(str(value).strip())
    except Exception:
        try:
            return int(float(str(value).strip()))
        except Exception as exc:
            if field_name:
                raise NodeExecutionError(f"{field_name!r} must be int, got {value!r}") from exc
            return int(default)


def ensure_bool(value: Any, *, default: bool = False) -> bool:
    if value is None:
        return bool(default)
    if isinstance(value, bool):
        return bool(value)
    if isinstance(value, (int, float)):
        return bool(value)
    s = str(value).strip().lower()
    if s in (_afd('0w=='), _afd('lsZh9A=='), _afd('m9Fn'), _afd('jdo='), _afd('mw==')):
        return True
    if s in (_afd('0g=='), _afd('hNV44sM='), _afd('jNs='), _afd('jdJy'), _afd('jA=='), ""):
        return False
    return bool(default)


def ensure_str(value: Any, *, default: str = "") -> str:
    if value is None:
        return str(default)
    return str(value)


def unique_point_from_packet(packet: ParameterPacket) -> Optional[PointValue]:
    try:
        return packet.expect_point(None)
    except Exception:
        return None


def unique_rect_from_packet(packet: ParameterPacket) -> Optional[RectValue]:
    try:
        return packet.expect_rect(None)
    except Exception:
        return None


def unique_text_from_packet(packet: ParameterPacket) -> Optional[TextValue]:
    try:
        return packet.expect_text(None)
    except Exception:
        return None
