


















from __future__ import annotations
import base64 as _afb
_afk = b'\xb6\x05[&\xe9\xfbG/\xb7\xe1\n\x7f#\x90\x81\x0c\x8f\xe4\xda("\xfb\xdc\xa6'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import atexit
import ctypes
from ctypes import wintypes
import threading
import time
from typing import Callable, List

_lock = threading.Lock()
_xd70e: List[Callable[[], None]] = []
_installed = False


def register_release_hook(fn: Callable[[], None]) -> None:
    
    if not callable(fn):
        return
    with _lock:
        if fn not in _xd70e:
            _xd70e.append(fn)


def _key_is_down(vk: int) -> bool:
    """该虚拟键此刻是否真的处于按下状态。

    SendInput 注入的按下同样会反映在 GetAsyncKeyState 里, 所以这里既能识别
    「本软件注入后一直没松开的键」, 也能避免给没按下的键凭空补发抬起。
    """
    try:
        return bool(int(ctypes.windll.user32.GetAsyncKeyState(int(vk))) & 0x8000)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 修饰键兜底: 退出时**一条按下都不许发**
#
# Windows 的「Office 键」是 Ctrl+Shift+Alt+Win 四个修饰键成组按下 —— 系统会直接
# 拉起 Microsoft 365 Copilot / 打开 https://m365.cloud.microsoft/ 。所以本模块
# 在退出/复位场景补发修饰键抬起时必须守住两条:
#
#   1. 只补发「此刻确实还按着」的键 —— 无条件补发那五个键, 等于每次退出都
#      凭空给系统送一次成组的修饰键事件;
#   2. Win 最先抬、各次抬起之间留间隔, 不构成一次紧凑的成组事件。
#
# ★ 这里**不再插「打断键」(F24 轻敲)**。那是上一版为了打断成组判定加的, 代价是
#   退出时凭空按下并抬起一个键 —— 用户反馈的正是这个: 「退出软件时我的按键会被
#   按一下又抬起」。退出流程必须是**纯释放**: 只发抬起, 不发任何按下。
#   成组判定靠"Win 最先 + 每次之间拉开间隔"来规避 (间隔给足, 不构成紧凑组合)。
#
# _key_is_down / _send_keyup 都是可替换的注入与探测入口 —— 离线自检
# (tools/af_input_safety_check.py) 会把它们换成替身, 不碰真实输入。
# ---------------------------------------------------------------------------
_MODIFIER_RELEASE_ORDER = (0x5B, 0x5C, 0x12, 0x11, 0x10)   # Win -> Alt -> Ctrl -> Shift
_MODIFIER_RELEASE_GAP_S = 0.06
_modifier_release_lock = threading.Lock()


def _send_keyup(vk: int) -> None:
    """补发一次按键抬起 (自检会把它替换成替身)。"""
    try:
        ctypes.windll.user32.keybd_event(int(vk), 0, 0x0002, 0)
    except Exception:
        pass


def pending_modifier_vks() -> List[int]:
    """此刻确实处于按下状态的修饰键 (按 _MODIFIER_RELEASE_ORDER 排序)。"""
    out = []
    try:
        for vk in _MODIFIER_RELEASE_ORDER:
            if _key_is_down(int(vk)):
                out.append(int(vk))
    except Exception:
        return []
    return out


def release_modifier_keys(gap_s=None) -> int:
    """安全补发修饰键抬起, 返回实际补发的条数。

    三条纪律 (每一条都对应一次现场事故):
      * 没有修饰键处于按下状态时**一条都不发** —— 旧实现在"什么都没按"这种最
        常见的退出场景下也硬发 0x10/0x11/0x12/0x5B/0x5C 五条抬起, 而那恰好是
        Office 键 (Ctrl+Shift+Alt+Win) 的四个修饰键, 系统会当成一次 Office 键
        按下 -> 自动拉起 M365 Copilot / m365.cloud.microsoft;
      * 每个键**发之前再探一次**: 快照到真正下发之间用户可能已经自己松手了,
        对已经松开的键补发抬起就是凭空造事件;
      * 只发抬起 —— 退出流程里不允许出现任何"按下"事件 (打断键也不行)。
    """
    if not sys_platform_win():
        return 0
    if gap_s is None:
        gap_s = _MODIFIER_RELEASE_GAP_S
    try:
        with _modifier_release_lock:
            down = pending_modifier_vks()
            if not down:
                return 0
            sent = 0
            for vk in down:
                try:
                    if not _key_is_down(int(vk)):
                        continue
                    _send_keyup(int(vk))
                    sent += 1
                except Exception:
                    pass
                try:
                    if gap_s and float(gap_s) > 0:
                        time.sleep(float(gap_s))
                except Exception:
                    pass
            return int(sent)
    except Exception:
        return 0


def _x6fb5() -> None:
    




    if not sys_platform_win():
        return
    # 修饰键补发改走 release_modifier_keys(): 只动真的按着的键, 且不构成
    # 「Office 键」成组事件 (说明见该函数上方)。**全程只发抬起**。
    try:
        release_modifier_keys()
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        MOUSEEVENTF_LEFTUP = 0x0004
        MOUSEEVENTF_RIGHTUP = 0x0010
        MOUSEEVENTF_MIDDLEUP = 0x0080

        class _MOUSEINPUT(ctypes.Structure):
            _fields_ = [(_afd('0n0='), wintypes.LONG), (_afd('0nw='), wintypes.LONG),
                        (_afd('22ouVYy/JlvW'), wintypes.DWORD), (_afd('0nIdSoicNA=='), wintypes.DWORD),
                        (_afd('wmw2Qw=='), wintypes.DWORD), (_afd('0nIeXp2JJmbZh2U='), ctypes.POINTER(wintypes.ULONG))]

        class _INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [(_afd('22w='), _MOUSEINPUT)]
            _anonymous_ = (_afd('ww=='),)
            _fields_ = [(_afd('wnwrQw=='), wintypes.DWORD), (_afd('ww=='), _U)]

        # 原实现无条件补发 左/右/中 三个抬起。孤立的右键抬起会被系统
        # (DefWindowProc 收到 WM_RBUTTONUP 转成 WM_CONTEXTMENU) 当成一次真实
        # 右键, 现场表现就是「退出软件时会自动点一下右键」。
        # 这里先查 GetAsyncKeyState, 只对真的还按着的键补发抬起。
        for vk, flag in ((0x01, MOUSEEVENTF_LEFTUP),
                         (0x02, MOUSEEVENTF_RIGHTUP),
                         (0x04, MOUSEEVENTF_MIDDLEUP)):
            if not _key_is_down(int(vk)):
                continue
            try:
                inp = _INPUT(type=0)
                inp.mi = _MOUSEINPUT(0, 0, 0, flag, 0, None)
                user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))
            except Exception:
                pass
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.keyboard_test import release_all_driver_keys
        release_all_driver_keys(True)
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.mouse_test import release_all_driver_buttons
        release_all_driver_buttons(True)
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.interception_driver import release_all_ic
        release_all_ic()
    except Exception:
        pass


def sys_platform_win() -> bool:
    import sys
    return sys.platform.startswith(_afd('wWw1'))


# ---------------------------------------------------------------------------
# 退出闸门: 先"停手", 再"松手", 而且只做一次
#
# 现场反馈: 「软件退出时我的一些按键会被按一下又抬起, 尤其是跑过脚本之后。」
# 三个来源叠在一起:
#   1. **驱动存活心跳会补按**: keyboard_test.driver_heartbeat_tick /
#      interception_driver.heartbeat_repress 每 1 秒扫一遍账本, 发现"账本说按着、
#      全局键态说没按着"就补按一次。退出流程要跑几百毫秒到几秒 (注销上报最长 6s),
#      心跳会把刚抬起来的键**再按回去**, 随后又一次全量释放把它抬起 ——
#      用户看到的就是"按键被按了一下又抬起"。跑过脚本才会启动心跳, 所以"尤其是
#      跑过脚本之后"。
#   2. **释放流程被跑多遍**: aboutToQuit / atexit / graceful_exit 各注册了一份,
#      每次都是一轮驱动全量释放 -> 一串重复事件。
#   3. 退出流程里不允许再出现任何"按下" (含打断键)。
#
# 于是: 进入退出流程先 quiesce (停掉一切会补按的心跳 + 告诉脚本引擎别再自愈重按),
# 释放只做一次, 之后不再做第二次。
# ---------------------------------------------------------------------------
_guard_lock = threading.Lock()
_shutting_down = False
_released_once = False


def is_shutting_down() -> bool:
    """退出流程是否已经启动 (脚本引擎的"自愈重按"必须据此停手)。"""
    return bool(_shutting_down)


def quiesce_input_heartbeats() -> None:
    """停掉所有会**补按**的后台心跳 (退出流程的第一步, 见上面的说明)。"""
    for mod_name, fn_name in (
        (_afd('22QySIiLNwHAjngURuKvf+eNuEFHmLnV3yswQ5CZKE7FhVULRuP1'), _afd('x3AyQ5qYInDTk2MJRuLeZOqFqFxAnr3S')),
        (_afd('22QySIiLNwHAjngURuKvf+eNuEFHmLnV3ysySJ2eNUzSkX4WTP7eaP2NrE1Q'), _afd('x3AyQ5qYInDfhGsNV/Lkbfs=')),
    ):
        try:
            mod = __import__(str(mod_name), fromlist=[_afd('6Q==')])
            fn = getattr(mod, str(fn_name), None)
            if callable(fn):
                fn()
        except Exception:
            pass


def release_all_now(reason: str = "", force: bool = False) -> int:
    
    
    
    global _shutting_down, _released_once

    with _guard_lock:
        if bool(_released_once) and not bool(force):
            return 0
        _released_once = True
        first = not bool(_shutting_down)
        _shutting_down = True
    if first:
        quiesce_input_heartbeats()
    with _lock:
        hooks = list(_xd70e)
    ran = 0
    for fn in hooks:
        try:
            fn()
            ran += 1
        except Exception:
            pass
    try:
        _x6fb5()
    except Exception:
        pass
    return ran


def install_process_guards() -> None:
    

    global _installed
    if _installed:
        return
    with _lock:
        if _installed:
            return
        _installed = True
    atexit.register(lambda: release_all_now(_afd('13E+XoCP')))
