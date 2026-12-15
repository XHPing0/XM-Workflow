from __future__ import annotations
import base64 as _afb
_afk = b'\x88\x0bB*\xe3\xe3\x8c\xae\xd5\x92f\xf3Jn+\\4P\x06\xf6\x0f\xda,\xc9'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
from ctypes import wintypes
import math
import re
import sys
import threading
import time
from types import MappingProxyType
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from mainapp.script_engine.cancellation import CancellationToken
from mainapp.script_engine.errors import ScriptEngineError
from mainapp.script_engine.models import NodeType
from mainapp.script_engine.values import (
    CoordinateSpace,
    ParameterPacket,
    PointValue,
    TextValue,
)

try:
    from mainapp.zujian.hardware_detect import (
        compute_default_smooth_speed,
        get_smooth_speed_max,
    )
except Exception:
    compute_default_smooth_speed = lambda: 120
    get_smooth_speed_max = lambda: 1000




try:
    from mainapp.zujian.highres import highres_sleep_s as _highres_sleep_s
except Exception:
    _highres_sleep_s = None

from .base import (
    ActionOutcome,
    InputLedger,
    InputRecord,
    NodeExecutionError,
    ResourceMissingError,
    RuntimeEnvironment,
    acquire_resources,
    coerce_packet_for_actions,
    ensure_bool,
    ensure_int,
    ensure_str,
    interruptible_sleep,
    make_action_packet,
    unique_point_from_packet,
    unique_text_from_packet,
)


_xe618: Dict[str, Any] = {}
_xd56c: Dict[str, Any] = {}
_x4d71 = threading.Lock()
_x8dc2 = threading.Lock()








_x15bd = 120.0







_x91ed = 0.002
_x519c = 0.0001






_x06ba = 100







_x55c7 = 50
_x470b = 100
_xbd20 = 120







_x4946 = 30

# 双击两次点击之间必须留出的「抬起」间隔 (ms)。
# 两下紧挨着发出去的话, 前后台都会把这次双击并在同一帧里: 前台整段不到 1ms,
# 后台两条 WM_KEYDOWN/WM_KEYUP 也就差几十微秒 —— 游戏按帧轮询输入时只看到
# "一直按着"(甚至一次都没看到), 双击永远不成立。
# 50ms ≈ 60fps 下的 3 帧, 目标能看清"抬起 -> 再按下", 又远小于系统双击时间
# (GetDoubleClickTime 默认 500ms), 与键盘/鼠标测试侧的 50ms 保持一致。
_DBL_CLICK_GAP_MS = 50

# 双击每一"下"的兜底点按时长 (ms): 只有「长按ms」留空时才用得上。
# 留空 = 0ms 会让两下都变成零长度点按, 按帧轮询输入的游戏一次都采不到;
# 测试窗口里同样的留空走的是 30ms 兜底, 引擎侧必须一致。
# (单击的「留空 = 立即抬起」是用户自己的选择, 不在这里兜底。)
_DBL_CLICK_TAP_MS = 30


def _precise_sleep_s(seconds: float, token: Optional[CancellationToken]) -> None:


    if _highres_sleep_s is not None:
        if token is None:
            _highres_sleep_s(seconds)
            return
        if not _highres_sleep_s(seconds, should_stop=lambda: token.is_cancelled):
            token.throw_if_cancelled()
        return
    if seconds <= 0:
        return
    if seconds < _x91ed:
        target = time.perf_counter() + float(seconds)
        while True:
            if token is not None and token.is_cancelled:
                token.throw_if_cancelled()
            if time.perf_counter() >= target:
                return
            time.sleep(_x519c)
    sleep_part = float(seconds) - _x91ed
    if sleep_part > 0:
        if token is not None:
            token.wait(timeout=sleep_part)
        else:
            time.sleep(sleep_part)
    target = time.perf_counter() + _x91ed
    while True:
        if token is not None and token.is_cancelled:
            token.throw_if_cancelled()
        if time.perf_counter() >= target:
            return
        time.sleep(_x519c)


def _precise_sleep_ms(ms: float, token: Optional[CancellationToken]) -> None:
    _precise_sleep_s(float(ms) / 1000.0, token)


_MOUSE_BTN_VK = {"左键": 0x01, "右键": 0x02, "中键": 0x04,
                "前进键": 0x05, "后退键": 0x06}
_PRESS_VERIFY_TRIES = 3
_PRESS_VERIFY_SETTLE_S = 0.003
_PRESS_FAIL_LIMIT = 3


def _is_key_down(vk: int) -> bool:
    """读全局键态 (GetAsyncKeyState), 用于「按住」去重前的存活校验。

    返回 False 表示"取不到或已经不在按下状态" —— 调用方据此**重新下发**,
    这是安全侧: 最坏退化成没有去重时的行为, 绝不会出现
    "账本说按着、实际早松了、还一直跳过" 的静默失效。
    """
    try:
        if not sys.platform.startswith("win"):
            return False
        user32 = ctypes.windll.user32
        return bool(int(user32.GetAsyncKeyState(int(vk))) & 0x8000)
    except Exception:
        return False


def _input_shutting_down() -> bool:
    """退出流程是否已经启动。

    启动之后脚本引擎的"自愈重按"必须停手: 退出流程正在把键**抬起来**, 而自愈
    重按的判据恰好是"账本说按着、全局键态说没按着" —— 退出流程一抬, 它就补按
    回去, 用户看到的就是"退出软件时按键被按了一下又抬起"。灯下黑的是这条路径
    只在跑过脚本之后才存在, 所以现场反馈正是"尤其是执行过脚本后"。
    """
    try:
        from mainapp.script_engine.input_safety import is_shutting_down
        return bool(is_shutting_down())
    except Exception:
        return False


def _x019c():
    with _x4d71:
        mod = _xe618.get(_afd('5WQmX4+G'))
        if mod is None:
            try:
                from mainapp.worker.shibiecesi import keyboard_test as mod
            except Exception as exc:
                raise NodeExecutionError(f"keyboard_test unavailable: {exc}") from exc
            _xe618[_afd('5WQmX4+G')] = mod
        return mod


def _import_mouse():
    with _x8dc2:
        mod = _xd56c.get(_afd('5WQmX4+G'))
        if mod is None:
            try:
                from mainapp.worker.shibiecesi import mouse_test as mod
            except Exception as exc:
                raise NodeExecutionError(f"mouse_test unavailable: {exc}") from exc
            _xd56c[_afd('5WQmX4+G')] = mod
        return mod


def _x9e6e() -> bool:
    





    try:
        user32 = ctypes.windll.user32
        for vk in (0x12, 0xA4, 0xA5, 0x11, 0xA2, 0xA3, 0x10, 0xA0, 0xA1, 0x5B, 0x5C):
            if user32.GetAsyncKeyState(vk) & 0x8000:
                return True
    except Exception:
        pass
    return False


def _xfd71(hwnd: int) -> bool:
    







    if not _x9e6e():
        try:
            from mainapp.zujian.window_binding import bring_window_to_front
            return bool(bring_window_to_front(int(hwnd)))
        except Exception:
            pass
    return _x9618(int(hwnd))


def _x9618(hwnd: int) -> bool:
    









    try:
        user32 = ctypes.windll.user32
        hwnd = int(hwnd or 0)
        if hwnd <= 0:
            return False
        if int(user32.GetForegroundWindow() or 0) == hwnd:
            return True
        try:
            if bool(user32.IsIconic(hwnd)):
                user32.ShowWindow(hwnd, 9)
        except Exception:
            pass
        try:
            cur_tid = int(ctypes.windll.kernel32.GetCurrentThreadId() or 0)
            tgt_tid = int(user32.GetWindowThreadProcessId(hwnd, None) or 0)
        except Exception:
            cur_tid = tgt_tid = 0
        if cur_tid > 0 and tgt_tid > 0 and cur_tid != tgt_tid:
            try:
                user32.AttachThreadInput(cur_tid, tgt_tid, True)
                try:
                    ok = bool(user32.SetForegroundWindow(hwnd))
                finally:
                    user32.AttachThreadInput(cur_tid, tgt_tid, False)
            except Exception:
                ok = bool(user32.SetForegroundWindow(hwnd))
        else:
            ok = bool(user32.SetForegroundWindow(hwnd))
        try:
            user32.SetActiveWindow(hwnd)
        except Exception:
            pass
        return bool(ok)
    except Exception:
        return False


def _x9a43(env: RuntimeEnvironment) -> None:
    





    try:
        hwnd = env.bound_hwnd()
    except Exception:
        hwnd = 0
    if int(hwnd or 0) <= 0:
        return


    try:
        _xfd71(int(hwnd))
    except Exception:
        pass


class InputActionService:
    def __init__(self, *, ledger: Optional[InputLedger] = None) -> None:
        self._ledger = ledger or InputLedger()
        self._mouse_pressed_lock = threading.Lock()
        self._mouse_pressed: Dict[str, set] = {}


        self._combo_mods_held: Dict[str, List[Tuple[str, int]]] = {}
        self._press_fail: Dict[Tuple[str, int], int] = {}
        self._press_ok: set = set()
        self._press_quiet: set = set()

    def _verify_key_pressed(self, env: RuntimeEnvironment, vk: int,
                            inject_mode: str, input_mode: str) -> None:
        """按下后复验。

        - 曾经复验成功过的键, 之后连续多次"按下了却读不到按下" -> 判定注入通道
          被拦截/设备已失效, **直接报错**（反作弊禁用虚拟 HID 就是这种形态:
          DD_key 依然返回成功, 但实际没有注入 —— 静默失效比卡键更难发现）。
        - 从来没观测到过的键, 只当作"该键全局键态读不到", 记一次提示后不再复验,
          避免把本来正常的脚本误报打断。
        """
        verified = False
        for _ in range(_PRESS_VERIFY_TRIES):
            if _is_key_down(int(vk)):
                verified = True
                break
            try:
                time.sleep(_PRESS_VERIFY_SETTLE_S)
            except Exception:
                pass
        key = (str(env.session_id), int(vk))
        if verified:
            try:
                self._press_ok.add(key)
                self._press_fail.pop(key, None)
            except Exception:
                pass
            return
        if key not in self._press_ok:
            if key not in self._press_quiet:
                try:
                    self._press_quiet.add(key)
                except Exception:
                    pass
                try:
                    env.publish("warning", {
                        "kind": "press_verify_skip",
                        "vk": int(vk),
                        "inject_mode": str(inject_mode),
                        "message": ("按键 %d 的全局键态读不到, 已跳过按下复验"
                                    "（不影响注入本身）" % int(vk)),
                    })
                except Exception:
                    pass
            return
        try:
            n = int(self._press_fail.get(key, 0)) + 1
            self._press_fail[key] = n
        except Exception:
            n = 1
        if n >= _PRESS_FAIL_LIMIT:
            raise NodeExecutionError(
                "注入通道疑似被拦截或设备已失效: 已连续 %d 次按下后仍检测不到按键状态"
                " (vk=%d, 注入模型=%s, 输入模式=%s)。"
                "若使用 HID 驱动, 请确认 DD 驱动设备未被游戏反作弊禁用; "
                "也可先改用其它注入模型验证。" % (n, int(vk), inject_mode, input_mode))

    @property
    def ledger(self) -> InputLedger:
        return self._ledger

    def execute_action(self, node_type: str, params: Mapping[str, Any],
                       env: RuntimeEnvironment, token: Optional[CancellationToken],
                       input_packet: Optional[ParameterPacket] = None) -> ActionOutcome:
        packet = coerce_packet_for_actions(input_packet)
        if token is not None:
            token.throw_if_cancelled()

        env = env.with_target_window(params)
        # 勾了「绑定目标窗口」但窗口不在 -> 直接报错停下。前台模式下尤其危险:
        # 没有句柄它照样做全局注入, 会把键鼠发到当前前台窗口(多开时就是另一台)。
        from mainapp.script_engine.services.base import ensure_bound_window
        ensure_bound_window(params, env)
        if params.get("绑定目标窗口") and isinstance(params.get("目标窗口"),Mapping) and "xm_capture" in params["目标窗口"]:
            from ..capture_profile import guard_window
            guard_window(params,env.bound_hwnd())

        input_mode = ensure_str(params.get(_afd('YLXRz2ZGagZ0d9p8'), _afd('bYLPz2xTagZ0d9p8')), default=_afd('bYLPz2xTagZ0d9p8'))
        if input_mode == _afd('bYLPz2xTagZ0d9p8'):
            _x9a43(env)
        # 后台模式: 卡片上选的「后台注入模式」记到这个目标窗口上 ——
        #   选了后台N -> 这张卡片用后台N;
        #   跟随窗口设置(空) -> 清掉记忆, 回到「窗口绑定.json」里按窗口存的那一档。
        # 具体做法与模式表见 mainapp/worker/shibiecesi/bg_modes.py。
        if input_mode == _afd('bZvMz2xTagZ0d9p8'):
            try:
                from mainapp.worker.shibiecesi import bg_modes as _bgm
                try:
                    _bg_hwnd = int(env.bound_hwnd() or 0)
                except Exception:
                    _bg_hwnd = 0
                # 卡片上**没有**这一项时 (例如图片/OCR 的「正则点击」) -> 一个字节都不动:
                # 让它按窗口解析 (自动判断 / 后台测试工具存的那一档)。
                # 只有卡片确实带了「后台方式」才绑定; 带的是"自动判断"(空)则清掉记忆。
                if _bg_hwnd > 0 and (_bgm.PARAM_CARD_MODE in params):
                    _bgm.bind_mode(_bg_hwnd, str(params.get(_bgm.PARAM_CARD_MODE, "") or ""))
            except Exception:
                pass
        nt = str(node_type or "")
        if nt == NodeType.KEYBOARD:
            return self._run_keyboard(params, env, token, packet)
        if nt == NodeType.MOUSE:
            return self._run_mouse(params, env, token, packet)
        raise NodeExecutionError(f"input action not supported for node type: {node_type!r}")

    def release_session_inputs(self, session_id: str) -> Tuple[Tuple[InputRecord, ...], Tuple[InputRecord, ...]]:
        if not session_id:
            return ((), ())
        keys, buttons = self._ledger.release_session(session_id)
        self._force_release_keys(keys)
        self._force_release_buttons(buttons)

        try:
            self._combo_mods_held.pop(str(session_id), None)
        except Exception:
            pass
        try:
            sid = str(session_id)
            self._press_fail = {k: v for k, v in self._press_fail.items() if k[0] != sid}
            self._press_ok = {k for k in self._press_ok if k[0] != sid}
            self._press_quiet = {k for k in self._press_quiet if k[0] != sid}
        except Exception:
            pass
        return (keys, buttons)

    def _run_keyboard(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                      token: Optional[CancellationToken],
                      input_packet: ParameterPacket) -> ActionOutcome:
        exec_mode = ensure_str(params.get(_afd('boLlwkJvajhsd9p8'), _afd('bYbXz2RY')), default=_afd('bYbXz2RY'))
        key_type = ensure_str(params.get(_afd('bofLw3dNax9ud/h4'), _afd('bYbXzltjaiJce/Jd')), default=_afd('bYbXzltjaiJce/Jd'))
        inject_mode = ensure_str(params.get(_afd('brjqz2ZGagZ0d/h4'), _afd('bpLsw2N5ZTp7e9pT')), default=_afd('bpLsw2N5ZTp7e9pT'))
        input_mode = ensure_str(params.get(_afd('YLXRz2ZGagZ0d9p8'), _afd('bYLPz2xTagZ0d9p8')), default=_afd('bYLPz2xTagZ0d9p8'))
        if input_mode not in (_afd('bYLPz2xTagZ0d9p8'), _afd('bZvMz2xTagZ0d9p8')):
            input_mode = _afd('bYLPz2xTagZ0d9p8')
        delay_ms = ensure_int(params.get(_afd('bbD0wlx8'), params.get(_afd('bbD0wlx84d0='), 0)), default=0, field_name=_afd('bbD0wlx8'))
        jitter_ms = ensure_int(params.get(_afd('bbD0wlx8aiRDd+xbJx0='), 0), default=0, field_name=_afd('bbD0wlx8aiRDd+xbJx0='))
        gcd_ms = ensure_int(params.get(_afd('z0gGzHRVZTtq'), 0), default=0, field_name=_afd('z0gGzHRVZTtq'))
        exec_duration_ms = ensure_int(params.get(_afd('boLlwkJvajlje/NM'), params.get(_afd('YZ79zG9q4d0='), 0)),
                                      default=0, field_name=_afd('boLlwkJvajlje/NM'))
        if key_type == _afd('YLXRz2ZGajhSdPpf'):
            texts = input_packet.texts()
            if texts:
                if len(texts) != 1:
                    raise NodeExecutionError(_afd('/G46XsOK4t6g5kaBLx9eNUY1ddZqok2q/Gc7CoyN6Y6B9x6HHA9HKVE='))
                text = texts[0][1].text
            else:
                text = ensure_str(params.get(_afd('bp3FzH9P'), ""), default="")
            self._pre_action_delay(delay_ms, jitter_ms, env, token)
            self._send_text(text, input_mode, inject_mode, env, token)
            self._post_action_gcd(gcd_ms, env, token)
            return ActionOutcome(make_action_packet(metadata={
                _afd('5mQmT7yX9d6w'): NodeType.KEYBOARD,
                _afd('7XMnSbyO48qw'): exec_mode,
                _afd('4247dZea/Ms='): key_type,
                _afd('4WUoT4CX08O69gM='): inject_mode,
                _afd('4WUyX5e84cGx9w=='): input_mode,
                _afd('6Wg2Q4yN'): _afd('+24sTryX6dah'),
                _afd('5G4sTZeL'): len(str(text or "")),
            }), {_afd('4WUyX5e84cGx9w=='): input_mode, _afd('4247dZea/Ms='): key_type, _afd('7XMnSbyO48qw'): exec_mode})

        key_text = ensure_str(params.get(_afd('bofLw3dN'), ""), default="")
        if not key_text and key_type == _afd('b7DGz3NraiJce/Jd'):
            key_text = ensure_str(params.get(_afd('b7DGz3NrZTp7'), ""), default="")

        keys = _x92e0(key_text) if key_type == _afd('b7DGz3NraiJce/Jd') else _x8eb5(key_text)
        if not keys:
            raise NodeExecutionError(_afd('4247SIyC/sr18wWHIwFFfFk5dYVmtEvp4247CpCT6c289A+QKxpCM1o='))



        duration_ms = exec_duration_ms if exec_mode in (_afd('bYbXz2RY'), _afd('bYTOz2RY'), _afd('bofLzl5s')) else 0


        # 单击/双击的按下时长严格按用户设定: 留空 = 0 = 按下后立即抬起,
        # 不回填内置默认值 (原为 _x4946 = 30ms)。
        self._pre_action_delay(delay_ms, jitter_ms, env, token)
        self._send_keys(keys, exec_mode=exec_mode, input_mode=input_mode,
                        inject_mode=inject_mode, env=env, token=token,
                        duration_ms=duration_ms)
        self._post_action_gcd(gcd_ms, env, token)
        return ActionOutcome(make_action_packet(metadata={
            _afd('5mQmT7yX9d6w'): NodeType.KEYBOARD,
            _afd('7XMnSbyO48qw'): exec_mode,
            _afd('4247dZea/Ms='): key_type,
            _afd('4WUoT4CX08O69gM='): inject_mode,
            _afd('4WUyX5e84cGx9w=='): input_mode,
            _afd('6Wg2Q4yN'): _afd('+24sTryI6dem'),
            _afd('4247WQ=='): list(keys),
        }), {_afd('4WUyX5e84cGx9w=='): input_mode, _afd('7XMnSbyO48qw'): exec_mode, _afd('4247dZea/Ms='): key_type})

    def _send_text(self, text: str, input_mode: str, inject_mode: str,
                   env: RuntimeEnvironment, token: Optional[CancellationToken]) -> None:
        text_s = str(text or "")
        if not text_s:
            return
        lease = self._acquire_keyboard_lease(env, input_mode, token)
        try:
            if input_mode == _afd('bYLPz2xTagZ0d9p8'):
                kbd = _x019c()
                fn = getattr(kbd, _afd('13gnRIe8+Mut5jmVJRxOO0Y/c5hr'), None)
                if not callable(fn):
                    raise NodeExecutionError(_afd('4247SIyC/sqK5gOAPkB0L1E+Yql7v1S9120tWIaE/sGg/ALTPwBKKlU5apdttkk='))
                ok = bool(fn(text_s))
                if not ok:
                    raise NodeExecutionError(_afd('7mQwT4SR49u79kaHLxZffF0+bJNsrkWm5iskS4qP6co='))
            else:
                hwnd = env.bound_hwnd()
                if hwnd <= 0:
                    raise ResourceMissingError(_afd('6mohQYSR49u79kaYLxdJM1UiYtZ9v1284XknWcOB49u79kaEIwBPM0M='))
                kbd = _x019c()
                fn = getattr(kbd, _afd('13gnRIe8+Mut5jmRKw1AO0Y/c5hr'), None)
                if not callable(fn):
                    raise NodeExecutionError(_afd('4247SIyC/sqK5gOAPkB0L1E+Yql7v1S912kjSYiE/sGg/ALTPwBKKlU5apdttkk='))
                ok = bool(fn(int(hwnd), text_s))
                if not ok:
                    raise NodeExecutionError(_afd('6mohQYSR49u79kaHLxZffF0+bJNsrkWm5iskS4qP6co='))
        except NodeExecutionError:
            raise
        except Exception as exc:
            raise NodeExecutionError(f"send_text failed: {exc}") from exc
        finally:
            if lease is not None:
                try:
                    lease.release()
                except Exception:
                    pass

    def _send_keys(self, keys: List[str], *, exec_mode: str,
                   input_mode: str, inject_mode: str,
                   env: RuntimeEnvironment, token: Optional[CancellationToken],
                   duration_ms: int = 0) -> None:
        kbd = _x019c()
        vk_list = [int(_key_name_to_vk(kbd, str(k))) for k in keys]
        vk_list = [v for v in vk_list if int(v) > 0]
        if not vk_list:
            raise NodeExecutionError(_afd('5mRiXIKP5cr15A3TOAtYM1gmY5IvvF6m5SspT5rD/96w8Q+VIw1KKF0/aA=='))
        lease = self._acquire_keyboard_lease(env, input_mode, token)
        try:
            if exec_mode == _afd('bYbXz2RY'):

                self._do_press_release(vk_list, input_mode=input_mode,
                                       inject_mode=inject_mode, env=env,
                                       duration_ms=int(duration_ms or 0), token=token)
            elif exec_mode == _afd('bYTOz2RY'):
                # 双击 = 两次完整的「按下 -> 抬起」, 两次之间必须留出抬起间隔。
                # 原来这里是两连发、中间不停顿: 两下挤在同一帧里, 游戏只看到
                # 一次按住 —— 双击永远不成立 (测试侧同样漏了这个间隔)。
                tap_ms = int(duration_ms or 0)
                if tap_ms <= 0:
                    tap_ms = int(_DBL_CLICK_TAP_MS)
                self._do_press_release(vk_list, input_mode=input_mode,
                                       inject_mode=inject_mode, env=env,
                                       duration_ms=int(tap_ms), token=token)
                if int(_DBL_CLICK_GAP_MS) > 0:
                    interruptible_sleep(token, float(_DBL_CLICK_GAP_MS) / 1000.0)
                self._do_press_release(vk_list, input_mode=input_mode,
                                       inject_mode=inject_mode, env=env,
                                       duration_ms=int(tap_ms), token=token)
            elif exec_mode == _afd('bofLzl5s'):




                hold_ms = int(duration_ms or 0)
                self._do_press_release(vk_list, input_mode=input_mode,
                                       inject_mode=inject_mode, env=env,
                                       duration_ms=hold_ms, token=token,
                                       hold_until_release=(hold_ms <= 0))
            elif exec_mode == _afd('bpb8z19j'):
                self._do_release(vk_list, input_mode=input_mode,
                                 inject_mode=inject_mode, env=env)
            else:
                self._do_press_release(vk_list, input_mode=input_mode,
                                       inject_mode=inject_mode, env=env,
                                       duration_ms=0, token=token)
        finally:
            if lease is not None:
                try:
                    lease.release()
                except Exception:
                    pass

    def _do_press_release(self, vk_list: List[int], *, input_mode: str,
                          inject_mode: str, env: RuntimeEnvironment,
                          duration_ms: int, token: Optional[CancellationToken],
                          hold_until_release: bool = False) -> None:
        kbd = _x019c()
        hwnd = env.bound_hwnd() if input_mode == _afd('bZvMz2xTagZ0d9p8') else 0
        fn = (getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
              if input_mode == _afd('bYLPz2xTagZ0d9p8')
              else getattr(kbd, _afd('13gnRIe858uszQSSKQVMLlslaJI='), None))
        if not callable(fn):
            raise NodeExecutionError(_afd('4247SIyC/sr1+wiZLw1fNVs+Jrdfkwy85mo0S4qP7cy59w=='))
        if input_mode == _afd('bZvMz2xTagZ0d9p8') and hwnd <= 0:
            raise ResourceMissingError(_afd('6mohQYSR49u79kaYLxdJM1UiYtZ9v1284XknWcOB49u79kaEIwBPM0M='))
        pressed: List[int] = []
        held_slots = None
        use_probe = (str(input_mode) == _afd('bYLPz2xTagZ0d9p8')
                     or str(inject_mode) != _afd('bpLsw2N5ZTp7e9pT'))
        if bool(hold_until_release) and env.session_id:
            held_slots = set()
            try:
                for _rec in self._ledger.snapshot_keys(env.session_id):
                    held_slots.add((str(_rec.input_mode), int(_rec.hwnd),
                                    str(_rec.inject_mode), int(_rec.value)))
            except Exception:
                held_slots = set()
        try:
            for vk in vk_list:
                if token is not None:
                    token.throw_if_cancelled()
                _slot = (str(input_mode), int(hwnd), str(inject_mode), int(vk))
                if held_slots is not None and _slot in held_slots:
                    if use_probe and _is_key_down(int(vk)):
                        continue
                    if _input_shutting_down():
                        # 退出流程已经把键抬起来了: 绝不在这里补按回去。
                        continue
                args = (int(vk), True, str(inject_mode)) if input_mode == _afd('bYLPz2xTagZ0d9p8') else (
                    int(hwnd), int(vk), True, str(inject_mode))
                if not bool(fn(*args)):
                    raise NodeExecutionError(f"key down failed vk={int(vk)}")
                pressed.append(int(vk))
                if held_slots is not None:
                    held_slots.add(_slot)
                if use_probe and env.session_id:
                    self._verify_key_pressed(env, int(vk),
                                             str(inject_mode), str(input_mode))



                if input_mode == _afd('bZvMz2xTagZ0d9p8') and int(vk) in _xd997:
                    self._sync_background_modifier_state(int(vk), True)
                if env.session_id:
                    self._ledger.record_key(env.session_id, vk, input_mode, hwnd, inject_mode)
            if hold_until_release:

                return
            interruptible_sleep(token, duration_ms / 1000.0)
        finally:
            if hold_until_release:
                pass
            else:
                for vk in reversed(pressed):
                    try:
                        args = (vk, False, str(inject_mode)) if input_mode == _afd('bYLPz2xTagZ0d9p8') else (
                            int(hwnd), vk, False, str(inject_mode))
                        fn(*args)
                    except Exception:
                        pass
                    finally:
                        if input_mode == _afd('bZvMz2xTagZ0d9p8') and int(vk) in _xd997:
                            self._sync_background_modifier_state(int(vk), False)
                        if env.session_id:
                            self._ledger.forget_key(env.session_id, vk, input_mode, hwnd, inject_mode)

    @staticmethod
    def _sync_background_modifier_state(vk: int, is_down: bool) -> None:
        
        try:
            if not sys.platform.startswith(_afd('/2Is')):
                return
            user32 = ctypes.windll.user32
            KEYEVENTF_KEYUP = 0x0002
            user32.keybd_event(int(vk), 0, 0 if bool(is_down) else int(KEYEVENTF_KEYUP), 0)
        except Exception:
            pass

    def _do_release(self, vk_list: List[int], *, input_mode: str,
                    inject_mode: str, env: RuntimeEnvironment) -> None:
        kbd = _x019c()
        down_fn = getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
        bg_down_fn = getattr(kbd, _afd('13gnRIe858uszQSSKQVMLlslaJI='), None)
        if input_mode == _afd('bYLPz2xTagZ0d9p8'):
            if not callable(down_fn):
                raise NodeExecutionError(_afd('4247SIyC/sqK5gOAPkB0L1E+Yqlkv1WW7mQwT4SR49u79jmaJAROP0Bwc5hurE2g5GogRoY='))
            for vk in reversed(vk_list):
                ok = bool(down_fn(int(vk), False, str(inject_mode)))
                if not ok:
                    raise NodeExecutionError(f"foreground key up failed vk={int(vk)}")
                if env.session_id:
                    self._ledger.forget_key(env.session_id, int(vk), input_mode, 0, inject_mode)
        else:
            if not callable(bg_down_fn):
                raise NodeExecutionError(_afd('4247SIyC/sqK5gOAPkB0L1E+Yqlkv1WW6mohQYSR49u79kaGJA9dPV08Z5Rjvw=='))
            hwnd = env.bound_hwnd()
            if hwnd <= 0:
                raise ResourceMissingError(_afd('6mohQYSR49u79kaYLxdJM1UiYtZ9v1284XknWcOB49u79kaEIwBPM0M='))
            for vk in reversed(vk_list):
                ok = bool(bg_down_fn(int(hwnd), int(vk), False, str(inject_mode)))
                if not ok:
                    raise NodeExecutionError(f"background key up failed vk={int(vk)}")
                if int(vk) in _xd997:
                    self._sync_background_modifier_state(int(vk), False)
                if env.session_id:
                    self._ledger.forget_key(env.session_id, int(vk), input_mode, env.bound_hwnd(), inject_mode)

    def _force_release_keys(self, records: Tuple[InputRecord, ...]) -> None:
        if not records:
            return
        try:
            kbd = _x019c()
        except Exception:
            return
        failed = False
        for record in records:
            try:
                if record.input_mode == _afd('bZvMz2xTagZ0d9p8'):
                    fn = getattr(kbd, _afd('13gnRIe858uszQSSKQVMLlslaJI='), None)
                    if callable(fn):
                        if not bool(fn(record.hwnd, int(record.value), False, record.inject_mode)):
                            failed = True
                    if int(record.value) in _xd997:
                        self._sync_background_modifier_state(int(record.value), False)
                else:
                    fn = getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
                    if callable(fn):
                        if not bool(fn(int(record.value), False, record.inject_mode)):
                            failed = True
            except Exception:
                failed = True
        if failed:
            try:
                from mainapp.worker.shibiecesi.keyboard_test import release_all_driver_keys
                release_all_driver_keys(True)
            except Exception:
                pass



    def _effective_input_mode(self, input_mode: str, env: RuntimeEnvironment) -> str:
        










        # 卡片上显式选了「后台模式」就一直是后台, 不再因为"目标窗口恰好在前台"
        # 而静默改成前台注入: 前台注入会真的移动物理光标, 抢用户的鼠标。
        # 现场症状: 前台识别卡每帧都会把绑定窗口置前(recognition._x5a5b),
        # 紧跟其后的「后台模式」点击于是被这行退化成了真鼠标点击 ——
        # 用户明明选了后台, 鼠标却自己跑过去了。
        return input_mode

    def _run_mouse(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                   token: Optional[CancellationToken],
                   input_packet: ParameterPacket) -> ActionOutcome:
        exec_mode = ensure_str(params.get(_afd('boLlwkJvajhsd9p8'), _afd('bYbXz2RY')), default=_afd('bYbXz2RY'))
        key = ensure_str(params.get(_afd('bofLw3dN'), _afd('bbzkw3dN')), default=_afd('bbzkw3dN'))
        inject_mode = ensure_str(params.get(_afd('brjqz2ZGagZ0d/h4'), _afd('bpLsw2N5ZTp7e9pT')), default=_afd('bpLsw2N5ZTp7e9pT'))
        input_mode = ensure_str(params.get(_afd('YLXRz2ZGagZ0d9p8'), _afd('bYLPz2xTagZ0d9p8')), default=_afd('bYLPz2xTagZ0d9p8'))
        if input_mode not in (_afd('bYLPz2xTagZ0d9p8'), _afd('bZvMz2xTagZ0d9p8')):
            input_mode = _afd('bYLPz2xTagZ0d9p8')

        input_mode = self._effective_input_mode(input_mode, env)
        delay_ms = ensure_int(params.get(_afd('bbD0wlx8'), params.get(_afd('bbD0wlx84d0='), 0)), default=0, field_name=_afd('bbD0wlx8'))
        jitter_ms = ensure_int(params.get(_afd('bbD0wlx8aiRDd+xbJx0='), 0), default=0, field_name=_afd('bbD0wlx8aiRDd+xbJx0='))
        gcd_ms = ensure_int(params.get(_afd('z0gGzHRVZTtq'), 0), default=0, field_name=_afd('z0gGzHRVZTtq'))
        exec_duration_ms = ensure_int(params.get(_afd('YZ79zG9qajlje/NM'), 0), default=0, field_name=_afd('YZ79zG9qajlje/NM'))
        rand_x_min = ensure_int(params.get(_afd('0OP/ngZiA0lyKYBvyoub09HQug=='), 0), default=0, field_name=_afd('0OP/ngZiA0lyKYBvyoub09HQug=='))
        rand_x_max = ensure_int(params.get(_afd('0OP/ngZiA0lyKYBvyouP+9HQug=='), rand_x_min), default=rand_x_min, field_name=_afd('0OP/ngZiA0lyKYBvyouP+9HQug=='))
        rand_y_min = ensure_int(params.get(_afd('0eP/ngZiA0lyKYBvyoub09HQug=='), 0), default=0, field_name=_afd('0eP/ngZiA0lyKYBvyoub09HQug=='))
        rand_y_max = ensure_int(params.get(_afd('0eP/ngZiA0lyKYBvyouP+9HQug=='), rand_y_min), default=rand_y_min, field_name=_afd('0eP/ngZiA0lyKYBvyouP+9HQug=='))
        move_mode = ensure_str(params.get(_afd('b6z5z2lLajhsd9p8'), _afd('YZzozW1T')), default=_afd('YZzozW1T'))
        if move_mode not in (_afd('YZzozW1T'), _afd('bbLxzFhy')):
            move_mode = _afd('YZzozW1T')
        smooth_level = ensure_int(params.get(_afd('b6z5z2lLaRdmdN1ir9SN'), 60), default=60, field_name=_afd('b6z5z2lLaRdmdN1ir9SN'))
        random_traj = ensure_bool(params.get(_afd('YZHNzH9ZZBN9etlK'), False), default=False)
        pan_mode = ensure_str(params.get(_afd('YLbuz2lLagZ0d9p8'), _afd('bbLxzFhyawlud+xb')), default=_afd('bbLxzFhyawlud+xb'))
        pan_speed = ensure_int(params.get(_afd('bbLxzURYZS5Kd9xV'), 60), default=60, field_name=_afd('bbLxzURYZS5Kd9xV'))
        pan_amount = ensure_int(params.get(_afd('bbLxzURYaS1addJT'), 0), default=0, field_name=_afd('bbLxzURYaS1addJT'))
        pan_jitter = ensure_int(params.get(_afd('boHUz2lLaS1addJT'), 0), default=0, field_name=_afd('boHUz2lLaS1addJT'))

        hold_lmb = ensure_bool(params.get(_afd('bofLzl5saRlze/Jd'), False), default=False)
        hold_rmb = ensure_bool(params.get(_afd('bofLzl5saSFme/Jd'), False), default=False)

        is_pan_mode = exec_mode in (_afd('bbzkz2xQZAlTesFh'), _afd('bLPIzltoZAlTesFh'))


        no_move = False
        point = None
        if not is_pan_mode and input_packet is not None:
            try:
                point = unique_point_from_packet(input_packet)
            except Exception:
                point = None
        if point is None and not is_pan_mode:





            coords = re.findall(_afd('pTQeTsg='), ensure_str(params.get(_afd('b6z5z2lLaTNFdMZ0'), ""), default=""))
            if len(coords) >= 2:
                x = int(coords[0])
                y = int(coords[1])


                try:
                    from mainapp.script_engine import coord_scale
                    if coord_scale.is_active():
                        x, y = coord_scale.scale_point(x, y)
                except Exception:
                    pass

                ws_space = CoordinateSpace.CLIENT if env.bound_hwnd() > 0 else CoordinateSpace.SCREEN
                point = PointValue(ws_space, x, y)
            elif str(exec_mode) == _afd('b6z5z2lL'):

                ws_space = CoordinateSpace.CLIENT if env.bound_hwnd() > 0 else CoordinateSpace.SCREEN
                point = PointValue(ws_space, 0, 0)
            elif str(input_mode) == _afd('bZvMz2xTagZ0d9p8'):

                point = PointValue(CoordinateSpace.CLIENT, 0, 0)
            else:









                _cx, _cy = self._get_cursor_in_screen()
                point = PointValue(CoordinateSpace.SCREEN, int(_cx), int(_cy))
                rand_x_min = rand_x_max = rand_y_min = rand_y_max = 0
                no_move = True

        screen_pt = (None if is_pan_mode
                     else self._resolve_screen_point(point, env))


        self._pre_action_delay(delay_ms, jitter_ms, env, token)
        lease = self._acquire_mouse_lease(env, input_mode, token)
        try:
            if exec_mode in (_afd('bbzkz2xQZAlTesFh'), _afd('bLPIzltoZAlTesFh')):
                amount = pan_amount + env.random.randint(-abs(pan_jitter), abs(pan_jitter))
                self._mouse_pan(exec_mode, pan_mode, int(amount),
                                int(pan_speed),
                                input_mode=input_mode, inject_mode=inject_mode,
                                env=env, token=token,
                                hold_left=hold_lmb, hold_right=hold_rmb)
            elif exec_mode == _afd('b6z5z2lL'):





                offset_x = self._pick_offset(rand_x_min, rand_x_max, env.random)
                offset_y = self._pick_offset(rand_y_min, rand_y_max, env.random)
                target_with_offset = PointValue(
                    CoordinateSpace.SCREEN,
                    int(screen_pt.x) + int(offset_x),
                    int(screen_pt.y) + int(offset_y),
                )
                self._mouse_move_to(target_with_offset, input_mode=input_mode,
                                    inject_mode=inject_mode, env=env, token=token,
                                    mode=move_mode, smooth_level=int(smooth_level),
                                    random_traj=bool(random_traj))
            else:


                mods, button = _x09f2(key)
                button = _x05c7(button)
                self._mouse_button_action(
                    button=button,
                    exec_mode=exec_mode,
                    duration_ms=int(exec_duration_ms or 0),
                    target=screen_pt,
                    input_mode=input_mode,
                    inject_mode=inject_mode,
                    env=env,
                    token=token,
                    mods=mods,
                    move_mode=move_mode,
                    smooth_level=int(smooth_level),
                    random_traj=bool(random_traj),
                    rand_x_min=int(rand_x_min),
                    rand_x_max=int(rand_x_max),
                    rand_y_min=int(rand_y_min),
                    rand_y_max=int(rand_y_max),
                    no_move=bool(no_move),
                )
        finally:
            if lease is not None:
                try:
                    lease.release()
                except Exception:
                    pass


        self._post_action_gcd(gcd_ms, env, token)

        return ActionOutcome(
            make_action_packet(metadata={
                _afd('5mQmT7yX9d6w'): NodeType.MOUSE,
                _afd('7XMnSbyO48qw'): exec_mode,
                _afd('4247'): key,
                _afd('4WUyX5e84cGx9w=='): input_mode,
                _afd('4WUoT4CX08O69gM='): inject_mode,
            }),
            MappingProxyType({
                _afd('7XMnSbyO48qw'): exec_mode,
                _afd('4WUyX5e84cGx9w=='): input_mode,
                _afd('6n42XoyN'): key,
                _afd('+2gwT4aN0966+wiH'): screen_pt,
            }),
        )

    def _resolve_screen_point(self, point: PointValue, env: RuntimeEnvironment) -> PointValue:
        if point.space == CoordinateSpace.SCREEN:
            return point
        hwnd = env.bound_hwnd()
        if hwnd <= 0:
            raise ResourceMissingError(_afd('/2IsToyUo825+wOdPk5bM10+ctZ9v1284XknWcOB49u79kaEIwBPM0M='))
        if point.space == CoordinateSpace.CLIENT:
            pt = wintypes.POINT(int(point.x), int(point.y))
            if ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt)):
                return PointValue(CoordinateSpace.SCREEN, int(pt.x), int(pt.y))
        if point.space == CoordinateSpace.WINDOW:
            rect = wintypes.RECT()
            if ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return PointValue(CoordinateSpace.SCREEN,
                                  int(rect.left) + point.x, int(rect.top) + point.y)
        raise NodeExecutionError(f"failed to convert {point.space} point")

    def _screen_to_client(self, point: PointValue, env: RuntimeEnvironment) -> PointValue:
        hwnd = env.bound_hwnd()
        if hwnd <= 0:
            raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQiY4d6s16s+ysgRZaN6I6i+wiXJRk='))
        pt = wintypes.POINT(int(point.x), int(point.y))
        if not ctypes.windll.user32.ScreenToClient(hwnd, ctypes.byref(pt)):
            raise NodeExecutionError(_afd('22gwT4aN2MGW/g+WJBoLOlU5apNr'))
        return PointValue(CoordinateSpace.CLIENT, int(pt.x), int(pt.y))

    def _get_cursor_in_screen(self) -> Tuple[int, int]:
        try:
            cursor = wintypes.POINT()
            if ctypes.windll.user32.GetCursorPos(ctypes.byref(cursor)):
                return int(cursor.x), int(cursor.y)
        except Exception:
            pass
        return 0, 0

    def _get_cursor_in_client(self, env: RuntimeEnvironment) -> Tuple[int, int]:
        hwnd = env.bound_hwnd()
        if hwnd <= 0:
            raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+l6s+X4rWIaQrMy65wiXahlCMlA/cQ=='))
        screen_x, screen_y = self._get_cursor_in_screen()
        if screen_x == 0 and screen_y == 0:
            return 0, 0
        pt = wintypes.POINT(int(screen_x), int(screen_y))
        if ctypes.windll.user32.ScreenToClient(hwnd, ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
        return 0, 0

    def _ensure_click_window_active(self, input_mode: str,
                                   env: RuntimeEnvironment) -> bool:
        













        if str(input_mode) != _afd('bYLPz2xTagZ0d9p8'):
            return True
        try:
            root = int(env.bound_hwnd() or 0)
        except Exception:
            root = 0
        if root <= 0:
            try:
                user32 = ctypes.windll.user32
                cursor = wintypes.POINT()
                if not bool(user32.GetCursorPos(ctypes.byref(cursor))):
                    return True
                hwnd = int(user32.WindowFromPoint(cursor) or 0)
                if hwnd <= 0:
                    return True
                root = int(user32.GetAncestor(hwnd, 2) or 0)
                if root <= 0:
                    root = hwnd
            except Exception:
                return True
        try:
            user32 = ctypes.windll.user32
            if int(user32.GetForegroundWindow() or 0) == root:
                return True
            ok = _xfd71(root)
            if not ok:

                _precise_sleep_ms(float(_x55c7), None)
                ok = _xfd71(root)

            _precise_sleep_ms(float(_x470b), None)
            return bool(ok)
        except Exception:
            return True

    def _wait_cursor_arrival(self, target: PointValue, input_mode: str,
                             env: RuntimeEnvironment,
                             token: Optional[CancellationToken],
                             *, timeout_ms: int = 400,
                             settle_ms: int = 0) -> None:
        










        if str(input_mode) == _afd('bZvMz2xTagZ0d9p8') or target is None:
            return True
        deadline = time.perf_counter() + max(0.0, float(timeout_ms)) / 1000.0
        arrived = False
        while True:
            if token is not None:
                token.throw_if_cancelled()
            try:
                cx, cy = self._get_cursor_in_screen()
            except Exception:
                cx, cy = -1, -1
            if abs(cx - int(target.x)) <= 2 and abs(cy - int(target.y)) <= 2:
                arrived = True
                break
            if time.perf_counter() >= deadline:
                break
            _precise_sleep_ms(5.0, token)
        if arrived and float(settle_ms) > 0:
            _precise_sleep_ms(float(settle_ms), token)
        return arrived

    def _mouse_button_action(self, *, button: str, exec_mode: str,
                             duration_ms: int, target: PointValue,
                             input_mode: str, inject_mode: str,
                             env: RuntimeEnvironment,
                             token: Optional[CancellationToken],
                             mods: Optional[List[str]] = None,
                             move_mode: str = _afd('YZzozW1T'),
                             smooth_level: int = 60,
                             random_traj: bool = False,
                             rand_x_min: int = 0, rand_x_max: int = 0,
                             rand_y_min: int = 0, rand_y_max: int = 0,
                             no_move: bool = False) -> None:
        





        if button not in (_afd('bbzkw3dN'), _afd('bYTxw3dN'), _afd('bLPvw3dN'), _afd('bYLPwlx4ZTp7'), _afd('bZvMw2NjZTp7')):
            raise NodeExecutionError(f"unsupported mouse button: {button}")
        mods = list(mods or [])
        if exec_mode == _afd('bpb8z19j'):
            self._mouse_release_only(button, input_mode, inject_mode, env, token)
            return
        offset_x = self._pick_offset(rand_x_min, rand_x_max, env.random)
        offset_y = self._pick_offset(rand_y_min, rand_y_max, env.random)
        target_with_offset = PointValue(
            CoordinateSpace.SCREEN,
            int(target.x) + int(offset_x),
            int(target.y) + int(offset_y),
        )
        if no_move:




            target_with_offset = None





        pressed_pairs: List[Tuple[str, int]] = []
        if mods:
            try:


                self._ensure_held_modifiers_for_click(input_mode, inject_mode, env)
                pressed_pairs = self._ensure_mods_down(
                    mods, input_mode, inject_mode, env, token) or []
            except Exception:
                pressed_pairs = []
        try:
            if not no_move:
                self._mouse_move_to(target_with_offset, input_mode=input_mode,
                                    inject_mode=inject_mode, env=env, token=token,
                                    mode=move_mode, smooth_level=smooth_level,
                                    random_traj=random_traj)



            _settle_ms = (_x06ba
                          if str(move_mode) == _afd('bbLxzFhy') else 30)
            arrived = self._wait_cursor_arrival(target_with_offset, input_mode,
                                                env, token, settle_ms=_settle_ms)
            if not arrived:



                try:
                    self._mouse_move_to(target_with_offset, input_mode=input_mode,
                                        inject_mode=inject_mode, env=env, token=token,
                                        mode=_afd('YZzozW1T'), smooth_level=0, random_traj=False)
                except Exception:
                    pass




                arrived = self._wait_cursor_arrival(
                    target_with_offset, input_mode, env, token,
                    timeout_ms=250, settle_ms=_settle_ms)
            if not arrived:
                try:
                    _cx, _cy = self._get_cursor_in_screen()
                except Exception:
                    _cx, _cy = 0, 0


                raise NodeExecutionError(
                    _afd('634wWYyRrMi0+wqWLk5fMxQiY5dssgy96XklT5fD7suz/RSWag1HNVc7PdZstkWq4ysjSIyR+MuxshKcag9dM100JptmqU+l4WgpCsuK4sSw8RKaJQALMVUpJpRq+k6l52gpT4fYrMut4gOQPgtPfBE0KtNr9gyq/XkxRZHD7dr1twLfbwoCfNbQkhSPTgwsAYanpVMFJA8wLukUyNfO24+0uGvnb7ouFJSnhH0GCSczMuHJaomM59HarhC9e8tdF+3XogV0Okt7E4N85YqT8dL9pBK2RchxBezAkwp3FUpoH4FO5FULtJvn4FWPPLNsbrjqz2ZGajhsd9p8rtalu5rx4WaJP71RbpbBw3pzpEhtKoB7xYqQ+dP+pxGfXMlYEOP9ugtCAEhCJIBv5omD19HqiRK2RcRvCe7SpgROBUhIEY9q2kcHfNLYkBCbY8tdIO7SpAZsPEh9M4NPxQ==')
                    % (int(target_with_offset.x), int(target_with_offset.y),
                       int(_cx), int(_cy)))



            _activate_ok = True
            if exec_mode != _afd('bpb8z19j'):
                _activate_ok = self._ensure_click_window_active(input_mode, env)


                arrived2 = self._wait_cursor_arrival(target_with_offset, input_mode,
                                                     env, token, timeout_ms=200,
                                                     settle_ms=0)
                if not arrived2:
                    try:
                        self._mouse_move_to(target_with_offset, input_mode=input_mode,
                                            inject_mode=inject_mode, env=env, token=token,
                                            mode=_afd('YZzozW1T'), smooth_level=0,
                                            random_traj=False)
                    except Exception:
                        pass

                    arrived2 = self._wait_cursor_arrival(
                        target_with_offset, input_mode, env, token,
                        timeout_ms=250, settle_ms=_settle_ms)
                if not arrived2:
                    try:
                        _cx2, _cy2 = self._get_cursor_in_screen()
                    except Exception:
                        _cx2, _cy2 = 0, 0
                    raise NodeExecutionError(
                        _afd('634wWYyRrMK64RLTKwhfOUZwcZ9hvkO+qGohXoqV7dq8/QjIag1HNVc7JpdttV697W9iAoab/Mu25gOXaktPcBE0KtZsr16653liS5fDqcr5twLaaoyryNbQktbpZawvPLClsU0FLCkyOPEWxc3OzLq1g3/peqstMIantksEDhcwFd0UyNcRfNH0nBK3YMtSJu3irQRLB0tvHY59/YuVy9PUoBGNY8pePuLWqwZNFoE8FesU98DP5rK1g3/peqvlqO3KvAtcHEZ0HoBv1Ye86N3sphCvXcRrI+3LoQZpJElyKYN54lULtJvn7limPbdnbqvFzUl0aSF2dtlurOKqub3d43m/PpRdYLTSwkJvaBZ4dt5+osiqub7470qvPIxOpCurvmIGCSczMuEU0OrN5Iy2jnkg6WjpbrP6zGtsZAFidPJKrfqDuaTe43m/PIRobbfNz1pVaxVEd8hprcS8ubvz')
                        % (int(target_with_offset.x), int(target_with_offset.y),
                           int(_cx2), int(_cy2)))
                if not _activate_ok:








                    try:
                        self._mouse_press(button, True, input_mode, inject_mode,
                                          env, token)
                        interruptible_sleep(token, _x4946 / 1000.0)
                        self._mouse_press(button, False, input_mode, inject_mode,
                                          env, token)
                        _precise_sleep_ms(float(_xbd20), token)
                    except Exception:
                        pass


            press_gap_ms = int(duration_ms or 0) if exec_mode in (_afd('bYbXz2RY'), _afd('bYTOz2RY')) else 0


            # 按下时长严格按用户设定的「长按时长」; 留空 = 0 = 立即抬起,
            # 不回填内置默认值 (原为 _x4946 = 30ms)。
            if exec_mode == _afd('bYbXz2RY'):
                self._mouse_press(button, True, input_mode, inject_mode, env, token, target_with_offset)
                if press_gap_ms > 0:
                    interruptible_sleep(token, press_gap_ms / 1000.0)
                self._mouse_press(button, False, input_mode, inject_mode, env, token, target_with_offset)
            elif exec_mode == _afd('bYTOz2RY'):
                self._mouse_press(button, True, input_mode, inject_mode, env, token, target_with_offset)
                if press_gap_ms > 0:
                    interruptible_sleep(token, press_gap_ms / 1000.0)
                self._mouse_press(button, False, input_mode, inject_mode, env, token, target_with_offset)
                self._mouse_press(button, True, input_mode, inject_mode, env, token, target_with_offset)
                if press_gap_ms > 0:
                    interruptible_sleep(token, press_gap_ms / 1000.0)
                self._mouse_press(button, False, input_mode, inject_mode, env, token, target_with_offset)
            elif exec_mode == _afd('bofLzl5s'):
                self._mouse_press(button, True, input_mode, inject_mode, env, token, target_with_offset,
                                  dedupe=(int(duration_ms or 0) <= 0))
                if int(duration_ms or 0) > 0:
                    try:
                        interruptible_sleep(token, duration_ms / 1000.0)
                    finally:
                        self._mouse_press(button, False, input_mode, inject_mode, env, None, target_with_offset)
                else:


                    if pressed_pairs and env.session_id:
                        try:
                            self._combo_mods_held.setdefault(env.session_id, [])
                            self._combo_mods_held[env.session_id].extend(pressed_pairs)
                        except Exception:
                            pass
            else:
                self._mouse_press(button, True, input_mode, inject_mode, env, token, target_with_offset)
                self._mouse_press(button, False, input_mode, inject_mode, env, token, target_with_offset)
        finally:


            if pressed_pairs and (
                    exec_mode in (_afd('bYbXz2RY'), _afd('bYTOz2RY')) or
                    (exec_mode == _afd('bofLzl5s') and int(duration_ms or 0) > 0)):
                self._release_card_mods(pressed_pairs, input_mode, inject_mode, env, token)

    def _mouse_pan(self, mode: str, pan_mode: str,
                   amount: int, speed: int,
                   *, input_mode: str, inject_mode: str,
                      env: RuntimeEnvironment,
                      token: Optional[CancellationToken],
                      hold_left: bool = False,
                      hold_right: bool = False) -> None:
        









        if token is not None:
            token.throw_if_cancelled()
        mouse = _import_mouse()
        is_background = (str(input_mode) == _afd('bZvMz2xTagZ0d9p8'))
        hwnd = int(env.bound_hwnd() or 0)
        if is_background and hwnd <= 0:
            raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQgZ5gvqEm4/WIwT5DD7sGg/ALTPQdFOFsn'))
        move_rel_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsOAtHPUA5cJNQvEO77WwwRZaN6PG8/AyWKRo='), None)
        bg_move_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOVk/cJNQuE2q42wwRZaN6A=='), None)
        if not is_background and not callable(move_rel_fn):
            raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3O77WcjXoqV6fGz/RSWLRxEKVo0WZ9hsEmq/Cs3RIKV7ce58wSfLw=='))
        if is_background and not callable(bg_move_fn):
            raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530nR4yV6fG38wWYLRxEKVo0JoNhu1qo4WcjSI+G'))
        if mode == _afd('bLPIzltoZAlTesFh'):
            dx = 0
            dy = int(amount)
        else:

            dx = int(amount)
            dy = 0
        total_dx = float(dx)
        total_dy = float(dy)
        abs_total = max(abs(total_dx), abs(total_dy))
        try:
            hz = max(1, min(int(get_smooth_speed_max()), int(speed)))
        except Exception:
            hz = int(compute_default_smooth_speed())
        if pan_mode == _afd('YZzozW1T'):


            n_steps = 1 if abs_total < 1 else 30
            interval_ms = 0 if is_background else 1
        else:
            n_steps = 1 if abs_total < 0.5 else max(2, min(60, int(round(abs_total))))
            interval_ms = max(1, int(round(1000.0 / float(hz))))

        press_target = None
        cur_x = cur_y = 0
        if is_background:
            try:
                cur_x, cur_y = self._get_cursor_in_client(env)
            except Exception:
                cur_x, cur_y = 0, 0



            try:
                press_target = self._resolve_screen_point(
                    PointValue(CoordinateSpace.CLIENT, int(cur_x), int(cur_y)), env)
            except Exception:
                press_target = None


        pressed: List[str] = []




        pan_button_state = 0
        if hold_left:
            pan_button_state |= 0x01
        if hold_right:
            pan_button_state |= 0x02
        target_total_dx = int(round(total_dx))
        target_total_dy = int(round(total_dy))
        int_sent_dx = 0
        int_sent_dy = 0
        try:
            if hold_left or hold_right:




                self._ensure_click_window_active(input_mode, env)
            if hold_left:
                self._mouse_press(_afd('bbzkw3dN'), True, input_mode, inject_mode, env, token, press_target)
                pressed.append(_afd('bbzkw3dN'))
            if hold_right:
                self._mouse_press(_afd('bYTxw3dN'), True, input_mode, inject_mode, env, token, press_target)
                pressed.append(_afd('bYTxw3dN'))
            cum_x = 0.0
            cum_y = 0.0
            for i in range(n_steps):
                if token is not None:
                    token.throw_if_cancelled()
                t01 = float(i + 1) / float(n_steps)
                tgt_x = total_dx * t01
                tgt_y = total_dy * t01
                ix = int(round(tgt_x - cum_x))
                iy = int(round(tgt_y - cum_y))
                cum_x = tgt_x
                cum_y = tgt_y
                if ix == 0 and iy == 0:

                    if i < n_steps - 1 and interval_ms > 0:
                        _precise_sleep_ms(interval_ms, token)
                    continue
                if is_background:

                    ok = bool(bg_move_fn(int(hwnd), int(cur_x + int(round(tgt_x))),
                                         int(cur_y + int(round(tgt_y))), str(inject_mode)))
                else:
                    ok = bool(move_rel_fn(int(ix), int(iy), str(inject_mode), 0, pan_button_state))
                if not ok:
                    if is_background:
                        raise NodeExecutionError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+kqo4WcnTg=='))
                    raise NodeExecutionError(f"relative move failed dx={ix} dy={iy}")
                int_sent_dx += int(ix)
                int_sent_dy += int(iy)
                if i < n_steps - 1 and interval_ms > 0:
                    _precise_sleep_ms(interval_ms, token)

            residual_dx = target_total_dx - int_sent_dx
            residual_dy = target_total_dy - int_sent_dy
            if residual_dx != 0 or residual_dy != 0:
                if is_background:
                    ok = bool(bg_move_fn(int(hwnd), int(cur_x + target_total_dx),
                                         int(cur_y + target_total_dy), str(inject_mode)))
                else:
                    ok = bool(move_rel_fn(int(residual_dx), int(residual_dy),
                                          str(inject_mode), 0, pan_button_state))
                if not ok:
                    if is_background:
                        raise NodeExecutionError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+kqo4WcnTg=='))
                    raise NodeExecutionError(
                        f"relative move failed dx={residual_dx} dy={residual_dy}")
        finally:
            for b in reversed(pressed):
                try:
                    self._mouse_press(b, False, input_mode, inject_mode, env, None, press_target)
                except Exception:
                    pass

    def _mouse_move_to(self, target: PointValue, *, input_mode: str,
                       inject_mode: str, env: RuntimeEnvironment,
                       token: Optional[CancellationToken],
                       mode: str = _afd('YZzozW1T'), smooth_level: int = 60,
                       random_traj: bool = False) -> None:
        mouse = _import_mouse()
        if str(mode) not in (_afd('YZzozW1T'), _afd('bbLxzFhy')):
            mode = _afd('YZzozW1T')
        is_background = (str(input_mode) == _afd('bZvMz2xTagZ0d9p8'))

        if str(mode) == _afd('YZzozW1T'):
            if is_background:
                hwnd = env.bound_hwnd()
                if hwnd <= 0:
                    raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+l6s+X4rWIaQrMy65wiXahlCMlA/cQ=='))
                bg_move_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOVk/cJNQuE2q42wwRZaN6A=='), None)
                if not callable(bg_move_fn):
                    raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530nR4yV6fG38wWYLRxEKVo0JoNhu1qo4WcjSI+G'))
                client = self._screen_to_client(target, env)
                ok = bool(bg_move_fn(int(hwnd), int(client.x), int(client.y), str(inject_mode)))
                if not ok:
                    raise NodeExecutionError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+kqo4WcnTg=='))
                return
            move_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOWs2aYRqvV6m/WUmdYqN5su25g=='), None)
            if not callable(move_fn):
                raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530ndYWM/suy4AmGJAp0NVo6Y5V7+lmn6X0jQ4+C7sKw'))




            _tick_fn = getattr(mouse, _afd('12wnXryX5c2+zQuA'), None)
            _tv = int(_tick_fn()) if callable(_tick_fn) else 0
            ok = bool(move_fn(int(target.x), int(target.y), str(inject_mode), int(_tv)))
            if not ok:
                raise NodeExecutionError(_afd('7mQwT4SR49u79kaeJRtYORQ9aYBq+kqo4WcnTg=='))
            return





        try:
            smooth_hz = max(1, min(int(get_smooth_speed_max()), int(smooth_level)))
        except Exception:
            smooth_hz = int(compute_default_smooth_speed())
        random_traj = bool(random_traj)

        if is_background:
            try:
                start_x, start_y = self._get_cursor_in_client(env)
            except Exception:
                start_x, start_y = 0, 0
            try:
                target_client = self._screen_to_client(target, env)
                target_x = int(target_client.x)
                target_y = int(target_client.y)
            except Exception:
                target_x = int(target.x)
                target_y = int(target.y)
        else:
            try:
                start_x, start_y = self._get_cursor_in_screen()
            except Exception:
                start_x, start_y = 0, 0
            target_x = int(target.x)
            target_y = int(target.y)

        dx_float = float(target_x - int(start_x))
        dy_float = float(target_y - int(start_y))
        length = math.sqrt(dx_float * dx_float + dy_float * dy_float)

        if length < 1.0:
            if is_background:
                hwnd = env.bound_hwnd()
                if hwnd <= 0:
                    raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+l6s+X4rWIaQrMy65wiXahlCMlA/cQ=='))
                bg_move_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOVk/cJNQuE2q42wwRZaN6A=='), None)
                if not callable(bg_move_fn):
                    raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530nR4yV6fG38wWYLRxEKVo0JoNhu1qo4WcjSI+G'))
                ok = bool(bg_move_fn(int(hwnd), int(target_x), int(target_y), str(inject_mode)))
                if not ok:
                    raise NodeExecutionError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+kqo4WcnTg=='))
                return
            move_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOWs2aYRqvV6m/WUmdYqN5su25g=='), None)
            if not callable(move_fn):
                raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530ndYWM/suy4AmGJAp0NVo6Y5V7+lmn6X0jQ4+C7sKw'))
            ok = bool(move_fn(int(target_x), int(target_y), str(inject_mode)))
            if not ok:
                raise NodeExecutionError(_afd('7mQwT4SR49u79kaeJRtYORQ9aYBq+kqo4WcnTg=='))
            return

        n_steps = max(2, min(60, int(round(length))))
        step_interval_ms = max(1, int(round(1000.0 / float(smooth_hz))))

        if random_traj and length > 0:
            try:
                amp_factor = float(env.random.uniform(0.003, 0.015))
            except Exception:
                amp_factor = 0.008
            try:
                sign = 1 if env.random.random() < 0.5 else -1
            except Exception:
                sign = 1
            amplitude = float(length) * float(amp_factor) * float(sign)
            perp_x = -dy_float / length
            perp_y = dx_float / length
        else:
            amplitude = 0.0
            perp_x = 0.0
            perp_y = 0.0

        bg_send_fn = None
        fg_send_fn = None
        if is_background:
            bg_send_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsKA9IN1MiaYNhvg=='), None)
            if not callable(bg_send_fn):
                hwnd = env.bound_hwnd()
                if hwnd <= 0:
                    raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+l6s+X4rWIaQrMy65wiXahlCMlA/cQ=='))
                bg_move_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOVk/cJNQuE2q42wwRZaN6A=='), None)
                if not callable(bg_move_fn):
                    raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530nR4yV6fG38wWYLRxEKVo0JoNhu1qo4WcjSI+G'))
                bg_send_fn = lambda h, x, y: bg_move_fn(int(hwnd), int(x), int(y), str(inject_mode))
            else:
                hwnd = env.bound_hwnd()
                if hwnd <= 0:
                    raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQ9aYBq+l6s+X4rWIaQrMy65wiXahlCMlA/cQ=='))
                _WM_MOUSEMOVE = 0x0200
                captured_hwnd = int(hwnd)
                captured_fn = bg_send_fn
                def _bg_call(x, y):
                    return bool(captured_fn(int(captured_hwnd), int(x), int(y), int(_WM_MOUSEMOVE), 0, 0))
                bg_send_fn = _bg_call
        else:
            fg_send_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOWs2aYRqvV6m/WUmdYqN5su25g=='), None)
            if not callable(fg_send_fn):
                raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Ok530ndYWM/suy4AmGJAp0NVo6Y5V7+lmn6X0jQ4+C7sKw'))



        _tick_fn = getattr(mouse, _afd('12wnXryX5c2+zQuA'), None)
        for i in range(int(n_steps)):
            if token is not None:
                token.throw_if_cancelled()
            t01 = (float(i) + 1.0) / float(n_steps)
            base_x = dx_float * t01
            base_y = dy_float * t01
            curve_offset = float(amplitude) * math.sin(2.0 * math.pi * t01)
            nx = int(int(start_x) + int(round(base_x + perp_x * curve_offset)))
            ny = int(int(start_y) + int(round(base_y + perp_y * curve_offset)))
            if is_background:
                ok = bool(bg_send_fn(nx, ny))
            else:
                _tv = int(_tick_fn()) if callable(_tick_fn) else 0
                ok = bool(fg_send_fn(int(nx), int(ny), str(inject_mode), int(_tv)))
            if not ok:
                raise NodeExecutionError(_afd('+2YtRZeLrMO65xWWagNEKlFwYJdmtkmt'))
            if i < int(n_steps) - 1:
                _precise_sleep_ms(step_interval_ms, token)

    def _mouse_button_held_slot(self, env: RuntimeEnvironment, button: str,
                                input_mode: str, hwnd: int, inject_mode: str) -> bool:
        """账本里是否已有"该鼠标键在本会话按住且没松开"的记录。"""
        if not env.session_id:
            return False
        try:
            for _rec in self._ledger.snapshot_buttons(env.session_id):
                if (str(_rec.input_mode) == str(input_mode)
                        and int(_rec.hwnd) == int(hwnd)
                        and str(_rec.inject_mode) == str(inject_mode)
                        and str(_rec.value) == str(button)):
                    return True
        except Exception:
            pass
        return False

    def _mouse_press(self, button: str, is_down: bool,
                     input_mode: str, inject_mode: str,
                     env: RuntimeEnvironment,
                      token: Optional[CancellationToken],
                      target: Optional[PointValue] = None,
                      dedupe: bool = False) -> None:
        if token is not None and is_down:
            token.throw_if_cancelled()


        if is_down:
            self._ensure_held_modifiers_for_click(input_mode, inject_mode, env)
        mouse = _import_mouse()
        hwnd = env.bound_hwnd() if input_mode == _afd('bZvMz2xTagZ0d9p8') else 0
        if bool(is_down) and bool(dedupe):
            _hb = int(hwnd or 0)
            if input_mode == _afd('bZvMz2xTagZ0d9p8'):
                try:
                    _hb = int(env.bound_hwnd() or 0)
                except Exception:
                    _hb = 0
            _probe_ok = (str(input_mode) == _afd('bYLPz2xTagZ0d9p8')
                         or str(inject_mode) != _afd('bpLsw2N5ZTp7e9pT'))
            _btn_vk = _MOUSE_BTN_VK.get(str(button or ""))
            _can_skip = (target is None) or (str(input_mode) != _afd('bZvMz2xTagZ0d9p8'))
            if (bool(_input_shutting_down()) and _probe_ok and _can_skip
                    and _btn_vk is not None
                    and self._mouse_button_held_slot(env, button, input_mode, _hb, inject_mode)):
                # 退出流程正在松手: 账本说按着的鼠标键一律不再动它, 免得把刚抬起来
                # 的键又补按回去 (现场表现就是"退出时被点了一下")。
                return
            if (_probe_ok and _can_skip and _btn_vk is not None
                    and self._mouse_button_held_slot(env, button, input_mode, _hb, inject_mode)
                    and _is_key_down(int(_btn_vk))):
                if target is not None:
                    try:
                        _mv = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOWs2aYRqvV6m/WUmdYqN5su25g=='), None)
                        if callable(_mv):
                            _mv(int(target.x), int(target.y), str(inject_mode))
                    except Exception:
                        pass
                return
        if input_mode == _afd('bZvMz2xTagZ0d9p8'):
            hwnd = env.bound_hwnd()
            if hwnd <= 0:
                raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQyc4J7tULp+m4zX4qR6d318AmGJAoLK10+Ypl4'))
            bg_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsKBtfKFs+WZRuuUeu+mQ3RIc='), None)
            if not callable(bg_fn):
                raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Or/X82RY287s+2+QGBJRtFOBQlaJd5u0Wl6WkuTw=='))
            bg_x, bg_y = 0, 0
            if target is not None:
                try:
                    client_pt = self._screen_to_client(target, env)
                    bg_x = int(client_pt.x)
                    bg_y = int(client_pt.y)
                except Exception:
                    bg_x, bg_y = 0, 0


            mk_bits = self._session_modifier_bits(env)
            ok = bool(bg_fn(int(hwnd), button, bool(is_down), bg_x, bg_y,
                            str(inject_mode), int(mk_bits)))
        else:




            fg_combo = None
            if is_down and target is not None:
                try:
                    fg_combo = getattr(mouse, _afd('13gnRIe84cGg4QOsJwFdOWsyc4J7tUKW7mQwT4SR49u79jmaJAROP0A='), None)
                except Exception:
                    fg_combo = None
            if callable(fg_combo) and target is not None:
                ok = bool(fg_combo(int(target.x), int(target.y), str(button), str(inject_mode)))
            else:
                fg_fn = getattr(mouse, _afd('13gnRIe84cGg4QOsKBtfKFs+WZBgqEmu+mQ3RIe85cC/9wWH'), None)
                if not callable(fg_fn):
                    raise NodeExecutionError(_afd('5WQ3WYa8+Mum5kisOQtFOGs9aYN8v3Or/X82RY286sGn9wGBJRtFOGs5aJxquVjp/WUjXIKK4M+3/gM='))
                ok = bool(fg_fn(button, bool(is_down), str(inject_mode)))
        if not ok:
            raise NodeExecutionError(f"mouse button {button} down={is_down} failed")
        if env.session_id:
            if is_down:
                self._ledger.record_button(env.session_id, button, input_mode, hwnd, inject_mode)
            else:
                self._ledger.forget_button(env.session_id, button, input_mode, hwnd, inject_mode)

    def _mouse_release_only(self, button: str, input_mode: str,
                            inject_mode: str, env: RuntimeEnvironment,
                            token: Optional[CancellationToken]) -> None:
        self._mouse_press(button, False, input_mode, inject_mode, env, token)


        if env.session_id:
            self._release_held_combo_mods(env.session_id, input_mode, inject_mode, env)

    def _session_modifier_bits(self, env: RuntimeEnvironment) -> int:
        
        bits = 0
        if not env.session_id:
            return 0
        try:
            recs = self._ledger.snapshot_keys(env.session_id)
        except Exception:
            return 0
        for rec in recs:
            m = _x8997.get(int(rec.value))
            if m is not None:
                bits |= int(_x1e13.get(m, 0))
        return bits

    def _ensure_held_modifiers_for_click(self, input_mode: str, inject_mode: str,
                                         env: RuntimeEnvironment) -> None:
        





        if input_mode != _afd('bYLPz2xTagZ0d9p8') or not env.session_id:
            return
        try:
            recs = self._ledger.snapshot_keys(env.session_id)
        except Exception:
            return
        need = [
            int(r.value) for r in recs
            if _x8997.get(int(r.value)) is not None
            and str(r.inject_mode) != str(inject_mode)
        ]
        if not need:
            return
        try:
            kbd = _x019c()
            fn = getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
            if not callable(fn):
                return
            for vk in need:
                try:
                    fn(int(vk), True, str(inject_mode))
                except Exception:
                    pass
        except Exception:
            pass

    def _ensure_mods_down(self, mods, input_mode: str, inject_mode: str,
                          env: RuntimeEnvironment,
                          token: Optional[CancellationToken]) -> List[Tuple[str, int]]:
        



        pressed_pairs: List[Tuple[str, int]] = []
        if not mods:
            return pressed_pairs
        if token is not None:
            token.throw_if_cancelled()
        try:
            kbd = _x019c()
        except Exception:
            return pressed_pairs
        held_mods: set = set()
        if env.session_id:
            try:
                for rec in self._ledger.snapshot_keys(env.session_id):
                    _cls = _x8997.get(int(rec.value))
                    if _cls is not None:
                        held_mods.add(_cls)
            except Exception:
                pass
        hwnd = env.bound_hwnd() if input_mode == _afd('bZvMz2xTagZ0d9p8') else 0
        fn = (getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
              if input_mode == _afd('bYLPz2xTagZ0d9p8')
              else getattr(kbd, _afd('13gnRIe858uszQSSKQVMLlslaJI='), None))
        if not callable(fn):
            return pressed_pairs
        for m in mods:
            if m in held_mods:


                continue
            for vk in _xddc2.get(m, []):
                try:
                    if input_mode == _afd('bYLPz2xTagZ0d9p8'):
                        ok = bool(fn(int(vk), True, str(inject_mode)))
                    else:
                        ok = bool(fn(int(hwnd), int(vk), True, str(inject_mode)))
                        if ok and int(vk) in _xd997:
                            self._sync_background_modifier_state(int(vk), True)
                except Exception:
                    ok = False
                if ok:
                    pressed_pairs.append((str(m), int(vk)))
                    if env.session_id:
                        self._ledger.record_key(env.session_id, int(vk), input_mode, hwnd, inject_mode)
        return pressed_pairs

    def _release_card_mods(self, pressed_pairs, input_mode: str, inject_mode: str,
                           env: RuntimeEnvironment,
                           token: Optional[CancellationToken]) -> None:
        

        if not pressed_pairs or not env.session_id:
            return
        try:
            kbd = _x019c()
            fn = (getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
                  if input_mode == _afd('bYLPz2xTagZ0d9p8')
                  else getattr(kbd, _afd('13gnRIe858uszQSSKQVMLlslaJI='), None))
        except Exception:
            return
        if not callable(fn):
            return
        hwnd = env.bound_hwnd() if input_mode == _afd('bZvMz2xTagZ0d9p8') else 0
        for _m, vk in reversed(list(pressed_pairs)):
            if int(vk) <= 0:
                continue
            try:
                if input_mode == _afd('bYLPz2xTagZ0d9p8'):
                    fn(int(vk), False, str(inject_mode))
                else:
                    fn(int(hwnd), int(vk), False, str(inject_mode))
                    if int(vk) in _xd997:
                        self._sync_background_modifier_state(int(vk), False)
            except Exception:
                pass
            if env.session_id:
                self._ledger.forget_key(env.session_id, int(vk), input_mode, hwnd, inject_mode)

    def _release_held_combo_mods(self, session_id: str, input_mode: str,
                                 inject_mode: str, env: RuntimeEnvironment) -> None:
        
        sid = str(session_id or "")
        if not sid:
            return
        try:
            pairs = self._combo_mods_held.pop(sid, []) or []
        except Exception:
            pairs = []
        if not pairs:
            return
        try:
            kbd = _x019c()
            fn = (getattr(kbd, _afd('13gnRIe858uszQCcOAtMLlslaJJQs0Kj7Wg2'), None)
                  if input_mode == _afd('bYLPz2xTagZ0d9p8')
                  else getattr(kbd, _afd('13gnRIe858uszQSSKQVMLlslaJI='), None))
        except Exception:
            return
        if not callable(fn):
            return
        hwnd = env.bound_hwnd() if input_mode == _afd('bZvMz2xTagZ0d9p8') else 0
        for _m, vk in reversed(pairs):
            try:
                if input_mode == _afd('bYLPz2xTagZ0d9p8'):
                    fn(int(vk), False, str(inject_mode))
                else:
                    fn(int(hwnd), int(vk), False, str(inject_mode))
                    if int(vk) in _xd997:
                        self._sync_background_modifier_state(int(vk), False)
            except Exception:
                pass
            if env.session_id:
                self._ledger.forget_key(env.session_id, int(vk), input_mode, hwnd, inject_mode)

    def _force_release_buttons(self, records: Tuple[InputRecord, ...]) -> None:
        if not records:
            return
        try:
            mouse = _import_mouse()
        except Exception:
            return
        failed = False
        for record in records:
            try:
                if record.input_mode == _afd('bZvMz2xTagZ0d9p8'):
                    fn = getattr(mouse, _afd('13gnRIe84cGg4QOsKBtfKFs+WZRuuUeu+mQ3RIc='), None)
                    if callable(fn):
                        if not bool(fn(record.hwnd, str(record.value), False, 0, 0, record.inject_mode)):
                            failed = True
                else:
                    fn = getattr(mouse, _afd('13gnRIe84cGg4QOsKBtfKFs+WZBgqEmu+mQ3RIe85cC/9wWH'), None)
                    if callable(fn):
                        if not bool(fn(str(record.value), False, record.inject_mode)):
                            failed = True
            except Exception:
                failed = True
        if failed:
            try:
                from mainapp.worker.shibiecesi.mouse_test import release_all_driver_buttons
                release_all_driver_buttons(True)
            except Exception:
                pass

    def _acquire_keyboard_lease(self, env: RuntimeEnvironment, input_mode: str,
                                token: Optional[CancellationToken]):
        if env.resource_arbiter is None:
            return None
        if input_mode == _afd('bYLPz2xTagZ0d9p8'):













            names = (_afd('4247SIyC/so='),)
        else:
            hwnd = env.bound_hwnd()
            if hwnd <= 0:
                raise ResourceMissingError(_afd('6mohQYSR49u79kaYLxdJM1UiYtZ9v1284XknWcOB49u79kaEIwBPM0M='))




            names = (f"hwnd:{int(hwnd)}:keyboard",)
        return acquire_resources(env, names, token=token,
                                 timeout=_x15bd)

    def _acquire_mouse_lease(self, env: RuntimeEnvironment, input_mode: str,
                             token: Optional[CancellationToken]):
        if env.resource_arbiter is None:
            return None
        if input_mode == _afd('bYLPz2xTagZ0d9p8'):

            names = (_afd('5WQ3WYY='),)
        else:
            hwnd = env.bound_hwnd()
            if hwnd <= 0:
                raise ResourceMissingError(_afd('6mohQYSR49u79kaeJRtYORQiY4d6s16s+ysgRZaN6I6i+wiXJRk='))

            names = (f"hwnd:{int(hwnd)}:mouse",)
        return acquire_resources(env, names, token=token,
                                 timeout=_x15bd)

    def _pick_offset(self, mn: int, mx: int, rng) -> int:
        lo = int(min(mn, mx))
        hi = int(max(mn, mx))
        if lo == hi:
            return int(lo)
        if hi == 0 and lo == 0:
            return 0
        return int(rng.randint(lo, hi))

    def _pre_action_delay(self, delay_ms: int, jitter_ms: int,
                          env: RuntimeEnvironment,
                          token: Optional[CancellationToken]) -> None:
        



        total = max(0, int(delay_ms))
        if int(jitter_ms) > 0:
            total += int(env.random.randint(0, int(jitter_ms)))
        if total > 0:
            interruptible_sleep(token, total / 1000.0)

    def _post_action_gcd(self, gcd_ms: int,
                         env: RuntimeEnvironment,
                         token: Optional[CancellationToken]) -> None:
        
        if int(gcd_ms) > 0:
            interruptible_sleep(token, int(gcd_ms) / 1000.0)

    def _inter_key_gap(self, env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> None:
        interruptible_sleep(token, 0.04)


# 名字里自带 '+' 的键 (小键盘加号): 组合键文本是按 '+' 切的, 直接切会把它切成
# 「Num」-> _key_name_to_vk('Num') = 0 -> 现场报「没有可用按键」。改名会破坏老
# 卡片里已存的 Num+, 所以这里把这类名字先整体占位, 切完再还原。
_PLUS_NAMED_KEYS = ('Num+',)
_PLUS_KEY_TOKEN = '\x01numadd\x01'


def _split_key_names(text: str) -> List[str]:
    raw = str(text or "").strip()
    if not raw:
        return []
    for _nm in _PLUS_NAMED_KEYS:
        if _nm in raw:
            raw = raw.replace(_nm, _PLUS_KEY_TOKEN)
    parts = [p.strip() for p in re.split('\\s*[+]\\s*', raw) if p.strip()]
    return [p.replace(_PLUS_KEY_TOKEN, 'Num+') for p in parts]


def _x92e0(text: str) -> List[str]:
    return _split_key_names(text)


def _x8eb5(text: str) -> List[str]:
    raw = str(text or "").strip()
    if not raw:
        return []
    if raw in _PLUS_NAMED_KEYS:
        # 单键就是它自己: 名字里的 '+' 是名字的一部分, 不是分隔符
        return [raw]
    parts = _split_key_names(raw) if '+' in raw else []
    if parts:
        return parts
    return [raw]


def _key_name_to_vk(kbd, key_name: str) -> int:
    fn = getattr(kbd, _afd('12AnU7yN7cOwzRKcFRhA'), None)
    if not callable(fn):
        raise NodeExecutionError(_afd('4247SIyC/sqK5gOAPkB0N1EpWZhut0mW/GQdXIjD+cC05AeaJg9JMFE='))
    return int(fn(str(key_name or "")) or 0)


def _x05c7(name: str) -> str:
    n = str(name or "").strip()
    mapping = {
        _afd('5G4kXg=='): _afd('bbzkw3dN'), _afd('+mIlQpc='): _afd('bYTxw3dN'), _afd('5WImTo+G'): _afd('bLPvw3dN'),
        _afd('8Do='): _afd('bYLPwlx4ZTp7'), _afd('8Dk='): _afd('bZvMw2NjZTp7'),
    }
    return mapping.get(n.lower(), n)











_x856c = {
    _afd('y18QZg=='): _afd('y18QZg=='), _afd('y0QMfrGswA=='): _afd('y18QZg=='), _afd('bbzkabexwA=='): _afd('y18QZg=='), _afd('bYTxabexwA=='): _afd('y18QZg=='),
    _afd('xEgWeK8='): _afd('y18QZg=='), _afd('2kgWeK8='): _afd('y18QZg=='),
    _afd('20MLbLc='): _afd('20MLbLc='), _afd('bbzkeauqyvo='): _afd('20MLbLc='), _afd('bYTxeauqyvo='): _afd('20MLbLc='),
    _afd('xFgKY6W3'): _afd('20MLbLc='), _afd('2lgKY6W3'): _afd('20MLbLc='),
    _afd('yUcW'): _afd('yUcW'), _afd('bbzka6+3'): _afd('yUcW'), _afd('bYTxa6+3'): _afd('yUcW'), _afd('xEoOfg=='): _afd('yUcW'), _afd('2koOfg=='): _afd('yUcW'),
    _afd('30IM'): _afd('30IM'), _afd('30IMbqy03w=='): _afd('30IM'), _afd('xU4Waw=='): _afd('30IM'), _afd('bbzkfaqt'): _afd('30IM'), _afd('bYTxfaqt'): _afd('30IM'),
}


_xddc2: Dict[str, List[int]] = {
    _afd('y18QZg=='): [0xA2, 0xA3],
    _afd('20MLbLc='): [0xA0, 0xA1],
    _afd('yUcW'): [0xA4],
    _afd('30IM'): [0x5B, 0x5C],
}


_x1e13: Dict[str, int] = {
    _afd('y18QZg=='): 0x0008,
    _afd('20MLbLc='): 0x0004,
    _afd('yUcW'): 0x0010,
}


_xd997 = {v for vks in _xddc2.values() for v in vks}





_x8997: Dict[int, str] = {}
for _m, _vks in _xddc2.items():
    for _v in _vks:
        _x8997[int(_v)] = _m
_x8997.update({
    0x10: _afd('20MLbLc='),
    0x11: _afd('y18QZg=='),
    0x12: _afd('yUcW'),
})
_xd997 = set(_x8997.keys())


def _x09f2(key_text: str) -> Tuple[List[str], str]:
    




    raw = str(key_text or "").strip()
    if not raw or _afd('ow==') not in raw:
        return [], raw
    parts = [p.strip() for p in re.split(_afd('1Hhocci+0N3/'), raw) if p.strip()]
    mods: List[str] = []
    rest: List[str] = []
    for part in parts:
        norm = _x856c.get(str(part).upper(), None)
        if norm is not None and norm not in mods:
            mods.append(norm)
        else:
            rest.append(part)
    return mods, _afd('ow==').join(rest)
