import base64 as _afb
_afk = b'\x00\xf4[x\x86\x82\xf2\xdc\xba\x96\xcd\x99\xb2@\xd1\xe1\x1f\\u;\x1a]\xdfm'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import os
import sys
import threading
import time


try:
    from mainapp.worker.shibiecesi.mouse_test import _precise_sleep_ms, _precise_sleep_s
except Exception:

    _SLEEP_OVERHEAD_BUDGET_S = 0.002
    _BUSY_WAIT_POLL_S = 0.0001

    def _precise_sleep_s(seconds, stop_evt=None):
        if seconds <= 0:
            return True
        try:
            if seconds < _SLEEP_OVERHEAD_BUDGET_S:
                target = time.perf_counter() + float(seconds)
                while True:
                    if stop_evt is not None and stop_evt.is_set():
                        return False
                    if time.perf_counter() >= target:
                        return True
                    time.sleep(_BUSY_WAIT_POLL_S)
            sleep_part = float(seconds) - _SLEEP_OVERHEAD_BUDGET_S
            if sleep_part > 0:
                time.sleep(sleep_part)
            target = time.perf_counter() + _SLEEP_OVERHEAD_BUDGET_S
            while True:
                if stop_evt is not None and stop_evt.is_set():
                    return False
                if time.perf_counter() >= target:
                    return True
                time.sleep(_BUSY_WAIT_POLL_S)
        except Exception:
            return True

    def _precise_sleep_ms(ms, stop_evt=None):
        try:
            return _precise_sleep_s(float(ms) / 1000.0, stop_evt)
        except Exception:
            return True

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontMetrics, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from mainapp.zujian.hotkey_config import test_window_hotkey as _test_window_hotkey


# ---------------------------------------------------------------------------
# SendInput 的 ctypes 落地件 (结构体 / DLL / 函数原型) 只建一次。
#
# 热路径警告: 这些原来是在 _x7cd5() 内部**每次调用**重建的 —— 每按一次键
# (按下一次 + 抬起一次 = 两次调用) 都要重新 WinDLL 载入 user32/kernel32、
# 重新执行 5 个 ctypes.Structure/Union 的 class 语句、重新给
# SendInput/MapVirtualKeyW 赋一遍 argtypes/restype。实测这一坨要 0.13 ms,
# 而真正注入一次只要 0.0027 ms —— 「一个单击键盘卡 + 无限自循环」的 CPU
# 大头全在这里 (每圈两次注入 = 0.26 ms 纯浪费)。
#
# 语义与原来逐字一致: 同样的结构体布局、同样的 ULONG_PTR 位宽回退、同样的
# argtypes(所以参数照样按 UINT/POINTER(INPUT)/c_int 封送)、同样的扩展键集合。
# 唯一的变化是"只建一次"。任何一步失败都退化成 _x7cd5 内部的现场重建,
# 不会因为缓存问题把按键注入弄坏。
# ---------------------------------------------------------------------------
_SI_LOCK = threading.Lock()
_SI_CACHE = {"user32": None, "kernel32": None, "INPUT": None, "KEYBDINPUT": None,
             "ready": False, "tried": False}


def _si_ensure():
    """建好并缓存 SendInput 需要的 ctypes 对象。成功返回 True。"""
    if _SI_CACHE.get("ready"):
        return True
    with _SI_LOCK:
        if _SI_CACHE.get("ready"):
            return True
        if _SI_CACHE.get("tried"):
            return False
        _SI_CACHE["tried"] = True
        try:
            import ctypes
            from ctypes import wintypes
        except Exception:
            return False
        try:
            user32 = ctypes.WinDLL(_afd('dYc+CrWw'), use_last_error=True)
            kernel32 = ctypes.WinDLL(_afd('a5EpFuPuwe4='), use_last_error=True)
        except Exception:
            return False
        try:
            try:
                ULONG_PTR = wintypes.ULONG_PTR
            except Exception:
                ULONG_PTR = (ctypes.c_uint64
                             if int(ctypes.sizeof(ctypes.c_void_p)) == 8
                             else ctypes.c_uint32)

            class MOUSEINPUT(ctypes.Structure):
                _fields_ = [
                    (_afd('ZIw='), wintypes.LONG),
                    (_afd('ZI0='), wintypes.LONG),
                    (_afd('bZsuC+PGk6jb'), wintypes.DWORD),
                    (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
                    (_afd('dJ02HQ=='), wintypes.DWORD),
                    (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
                ]

            class KEYBDINPUT(ctypes.Structure):
                _fields_ = [
                    (_afd('d6Iw'), wintypes.WORD),
                    (_afd('d6c4Geg='), wintypes.WORD),
                    (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
                    (_afd('dJ02HQ=='), wintypes.DWORD),
                    (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
                ]

            class HARDWAREINPUT(ctypes.Structure):
                _fields_ = [(_afd('dbkoHw=='), wintypes.DWORD),
                            (_afd('d6Q6Cufvvg=='), wintypes.WORD),
                            (_afd('d6Q6Cufvug=='), wintypes.WORD)]

            class _INPUTUNION(ctypes.Union):
                _fields_ = [(_afd('bZ0='), MOUSEINPUT),
                            (_afd('a50='), KEYBDINPUT),
                            (_afd('aJ0='), HARDWAREINPUT)]

            class INPUT(ctypes.Structure):
                _anonymous_ = (_afd('dQ=='),)
                _fields_ = [(_afd('dI0rHQ=='), wintypes.DWORD),
                            (_afd('dQ=='), _INPUTUNION)]

            user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
            user32.SendInput.restype = wintypes.UINT
            user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
            user32.MapVirtualKeyW.restype = wintypes.UINT
        except Exception:
            return False
        _SI_CACHE["user32"] = user32
        _SI_CACHE["kernel32"] = kernel32
        _SI_CACHE["INPUT"] = INPUT
        _SI_CACHE["KEYBDINPUT"] = KEYBDINPUT
        _SI_CACHE["ready"] = True
        return True


# 扩展键 (E0 前缀) 集合: 原来在 _x7cd5 里每调用一次就重建一个 set。
_SI_EXTENDED_VKS = frozenset({
    0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x2C, 0x6F, 0x90,
    0xA3, 0xA5,
    # 左/右 Win、Menu 同样是扩展键 (E0 前缀)。少了这一位, 前台 SendInput
    # 与后台消息注入发出去的就是"另一个键" —— 卡片里能填、跑起来按不出。
    0x5B, 0x5C, 0x5D,
})


def _xae23(widget):
    try:
        return str(widget.text() or "")
    except Exception:
        return ""


def _xeeaf(text: str, default: int = 0) -> int:
    s = str(text or "").strip()
    if not s:
        return int(default)
    try:
        return int(float(s))
    except Exception:
        return int(default)


def _key_name_to_vk(key_name: str) -> int:
    k = str(key_name or "").strip()
    if not k:
        return 0

    arrow_map = {_afd('4nLK'): _afd('VYQ='), _afd('4nLI'): _afd('RJssFg=='), _afd('4nLL'): _afd('TJE9DA=='), _afd('4nLJ'): _afd('Up08EPI=')}
    if k in arrow_map:
        k = arrow_map[k]

    k_norm = k.replace(_afd('Cg=='), "").replace(_afd('IA=='), "").strip()
    if len(k_norm) == 1:
        c = k_norm.upper()
        if _afd('QQ==') <= c <= _afd('Wg==') or _afd('MA==') <= c <= _afd('OQ=='):
            return ord(c)

    if k_norm.startswith(_afd('Rg==')):
        try:
            n = int(k_norm[1:])
        except Exception:
            n = 0
        if 1 <= n <= 24:
            return 0x70 + (n - 1)

    special = {
        _afd('RYc4'): 0x1B,
        _afd('VJU5'): 0x09,
        _afd('Q5UrCw=='): 0x14,
        _afd('Q5UrC8rtkbc='): 0x14,
        _afd('U5wyHvI='): 0x10,
        _afd('TKczEeD2'): 0xA0,
        _afd('UqczEeD2'): 0xA1,
        _afd('Q4ApFA=='): 0x11,
        _afd('Q5s1DPTtng=='): 0x11,
        _afd('TLcvCuo='): 0xA2,
        _afd('UrcvCuo='): 0xA3,
        _afd('QZgv'): 0x12,
        _afd('TLU3DA=='): 0xA4,
        _afd('UrU3DA=='): 0xA5,
        _afd('V501'): 0x5B,
        _afd('TZE1DQ=='): 0x5D,
        _afd('U4Q6G+M='): 0x20,
        _afd('RZovHfQ='): 0x0D,
        _afd('QpU4E/Xyk7/f'): 0x08,
        _afd('SZoo'): 0x2D,
        _afd('SZooHfT2'): 0x2D,
        _afd('RJE3'): 0x2E,
        _afd('RJE3HfLn'): 0x2E,
        _afd('SJs2HQ=='): 0x24,
        _afd('RZo/'): 0x23,
        _afd('UJMOCA=='): 0x21,
        _afd('UJU8HdPy'): 0x21,
        _afd('UJMfFg=='): 0x22,
        _afd('UJU8HcLthbI='): 0x22,
        _afd('VYQ='): 0x26,
        _afd('RJssFg=='): 0x28,
        _afd('TJE9DA=='): 0x25,
        _afd('Up08EPI='): 0x27,
        _afd('UIYvK+U='): 0x2C,
        _afd('UIYyFvLRka7f86M='): 0x2C,
        _afd('U5cpNO0='): 0x91,
        _afd('U5cpF+ruvrPZ/Q=='): 0x91,
        _afd('UJUuC+M='): 0x13,
        _afd('YA=='): 0xC0,
        _afd('LQ=='): 0xBD,
        _afd('PQ=='): 0xBB,
        _afd('Ww=='): 0xDB,
        _afd('XQ=='): 0xDD,
        _afd('XA=='): 0xDC,
        _afd('Ow=='): 0xBA,
        _afd('Jw=='): 0xDE,
        _afd('LA=='): 0xBC,
        _afd('Lg=='): 0xBE,
        _afd('Lw=='): 0xBF,
        _afd('ToE2NOnhmQ=='): 0x90,
        _afd('ToE2Vw=='): 0x6F,
        _afd('ToE2Ug=='): 0x6A,
        _afd('ToE2VQ=='): 0x6D,
        _afd('ToE2Uw=='): 0x6B,
        _afd('ToE2Pej2l64='): 0x6C,
        _afd('ToE2Vg=='): 0x6E,
        _afd('ToE2SA=='): 0x60,
        _afd('ToE2SQ=='): 0x61,
        _afd('ToE2Sg=='): 0x62,
        _afd('ToE2Sw=='): 0x63,
        _afd('ToE2TA=='): 0x64,
        _afd('ToE2TQ=='): 0x65,
        _afd('ToE2Tg=='): 0x66,
        _afd('ToE2Tw=='): 0x67,
        _afd('ToE2QA=='): 0x68,
        _afd('ToE2QQ=='): 0x69,
    }
    return int(special.get(k_norm, special.get(k, 0)) or 0)


def _x7cd5(vk: int, is_down: bool, allow_fallback: bool = True) -> bool:
    if not sys.platform.startswith(_afd('d501')):
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    # 结构体 / DLL / argtypes 由 _si_ensure() 一次性建好 (见文件头说明)。
    # 缓存没建起来 (极端情况) 就退回原来的现场重建, 保证按键注入不受影响。
    if _si_ensure():
        user32 = _SI_CACHE["user32"]
        INPUT = _SI_CACHE["INPUT"]
        KEYBDINPUT = _SI_CACHE["KEYBDINPUT"]
        extended_vks = _SI_EXTENDED_VKS
    else:
        try:
            user32 = ctypes.WinDLL(_afd('dYc+CrWw'), use_last_error=True)
            kernel32 = ctypes.WinDLL(_afd('a5EpFuPuwe4='), use_last_error=True)
        except Exception:
            return False
        try:
            try:
                ULONG_PTR = wintypes.ULONG_PTR
            except Exception:
                ULONG_PTR = ctypes.c_uint64 if int(ctypes.sizeof(ctypes.c_void_p)) == 8 else ctypes.c_uint32

            class MOUSEINPUT(ctypes.Structure):
                _fields_ = [
                    (_afd('ZIw='), wintypes.LONG),
                    (_afd('ZI0='), wintypes.LONG),
                    (_afd('bZsuC+PGk6jb'), wintypes.DWORD),
                    (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
                    (_afd('dJ02HQ=='), wintypes.DWORD),
                    (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
                ]

            class KEYBDINPUT(ctypes.Structure):
                _fields_ = [
                    (_afd('d6Iw'), wintypes.WORD),
                    (_afd('d6c4Geg='), wintypes.WORD),
                    (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
                    (_afd('dJ02HQ=='), wintypes.DWORD),
                    (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
                ]

            class HARDWAREINPUT(ctypes.Structure):
                _fields_ = [(_afd('dbkoHw=='), wintypes.DWORD), (_afd('d6Q6Cufvvg=='), wintypes.WORD), (_afd('d6Q6Cufvug=='), wintypes.WORD)]

            class _INPUTUNION(ctypes.Union):
                _fields_ = [(_afd('bZ0='), MOUSEINPUT), (_afd('a50='), KEYBDINPUT), (_afd('aJ0='), HARDWAREINPUT)]

            class INPUT(ctypes.Structure):
                _anonymous_ = (_afd('dQ=='),)
                _fields_ = [(_afd('dI0rHQ=='), wintypes.DWORD), (_afd('dQ=='), _INPUTUNION)]

            try:
                user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
                user32.SendInput.restype = wintypes.UINT
                user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
                user32.MapVirtualKeyW.restype = wintypes.UINT
            except Exception:
                pass
        except Exception:
            return False
        extended_vks = _SI_EXTENDED_VKS

    try:
        INPUT_KEYBOARD = 1
        KEYEVENTF_EXTENDEDKEY = 0x0001
        KEYEVENTF_KEYUP = 0x0002
        KEYEVENTF_SCANCODE = 0x0008

        vk_i = int(vk or 0)
        if vk_i <= 0:
            return False
        try:
            scan = int(user32.MapVirtualKeyW(wintypes.UINT(vk_i), wintypes.UINT(0)) or 0) & 0xFF
        except Exception:
            scan = 0

        flags = 0
        if not bool(is_down):
            flags |= int(KEYEVENTF_KEYUP)
        if vk_i in extended_vks:
            flags |= int(KEYEVENTF_EXTENDEDKEY)

        if scan > 0:
            flags |= int(KEYEVENTF_SCANCODE)
            ki = KEYBDINPUT(wVk=0, wScan=wintypes.WORD(int(scan)), dwFlags=wintypes.DWORD(int(flags)), time=0, dwExtraInfo=0)
        else:
            ki = KEYBDINPUT(wVk=wintypes.WORD(vk_i), wScan=0, dwFlags=wintypes.DWORD(int(flags)), time=0, dwExtraInfo=0)

        inp = INPUT(type=wintypes.DWORD(int(INPUT_KEYBOARD)), ki=ki)
        try:
            sent = int(user32.SendInput(wintypes.UINT(1), ctypes.byref(inp), ctypes.c_int(ctypes.sizeof(INPUT))) or 0)
        except Exception:
            sent = 0
        if int(sent) == 1:
            mark_process_injected(True)
            try:
                track_driver_key("si", int(vk_i), bool(is_down))
            except Exception:
                pass
            return True
        if not bool(allow_fallback):
            return False

        try:
            KEYEVENTF_KEYUP2 = 0x0002
            user32.keybd_event(int(vk_i), 0, 0 if bool(is_down) else int(KEYEVENTF_KEYUP2), 0)
            try:
                track_driver_key("si", int(vk_i), bool(is_down))
            except Exception:
                pass
            return True
        except Exception:
            return False
    except Exception:
        return False


def _xe659(vk: int, is_down: bool) -> bool:
    if not sys.platform.startswith(_afd('d501')):
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    # 与 _x7cd5 同一套缓存 (结构体 / DLL / argtypes / 扩展键集合都只建一次)。
    if _si_ensure():
        user32 = _SI_CACHE["user32"]
        INPUT = _SI_CACHE["INPUT"]
        KEYBDINPUT = _SI_CACHE["KEYBDINPUT"]
        extended_vks = _SI_EXTENDED_VKS
    else:
        try:
            user32 = ctypes.WinDLL(_afd('dYc+CrWw'), use_last_error=True)
        except Exception:
            return False
        try:
            try:
                ULONG_PTR = wintypes.ULONG_PTR
            except Exception:
                ULONG_PTR = ctypes.c_uint64 if int(ctypes.sizeof(ctypes.c_void_p)) == 8 else ctypes.c_uint32

            class MOUSEINPUT(ctypes.Structure):
                _fields_ = [
                    (_afd('ZIw='), wintypes.LONG),
                    (_afd('ZI0='), wintypes.LONG),
                    (_afd('bZsuC+PGk6jb'), wintypes.DWORD),
                    (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
                    (_afd('dJ02HQ=='), wintypes.DWORD),
                    (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
                ]

            class KEYBDINPUT(ctypes.Structure):
                _fields_ = [
                    (_afd('d6Iw'), wintypes.WORD),
                    (_afd('d6c4Geg='), wintypes.WORD),
                    (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
                    (_afd('dJ02HQ=='), wintypes.DWORD),
                    (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
                ]

            class HARDWAREINPUT(ctypes.Structure):
                _fields_ = [(_afd('dbkoHw=='), wintypes.DWORD), (_afd('d6Q6Cufvvg=='), wintypes.WORD), (_afd('d6Q6Cufvug=='), wintypes.WORD)]

            class _INPUTUNION(ctypes.Union):
                _fields_ = [(_afd('bZ0='), MOUSEINPUT), (_afd('a50='), KEYBDINPUT), (_afd('aJ0='), HARDWAREINPUT)]

            class INPUT(ctypes.Structure):
                _anonymous_ = (_afd('dQ=='),)
                _fields_ = [(_afd('dI0rHQ=='), wintypes.DWORD), (_afd('dQ=='), _INPUTUNION)]

            try:
                user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
                user32.SendInput.restype = wintypes.UINT
            except Exception:
                pass
        except Exception:
            return False
        extended_vks = _SI_EXTENDED_VKS

    try:
        INPUT_KEYBOARD = 1
        KEYEVENTF_EXTENDEDKEY = 0x0001
        KEYEVENTF_KEYUP = 0x0002

        vk_i = int(vk or 0)
        if vk_i <= 0:
            return False

        vks = [int(vk_i)]
        if vk_i == 0x10:
            vks = [0xA0, 0xA1]
        elif vk_i == 0x11:
            vks = [0xA2, 0xA3]
        elif vk_i == 0x12:
            vks = [0xA4]

        ok = True
        for v in list(vks):
            flags = 0
            if not bool(is_down):
                flags |= int(KEYEVENTF_KEYUP)
            if int(v) in extended_vks:
                flags |= int(KEYEVENTF_EXTENDEDKEY)

            ki = KEYBDINPUT(wVk=wintypes.WORD(int(v)), wScan=0, dwFlags=wintypes.DWORD(int(flags)), time=0, dwExtraInfo=0)
            inp = INPUT(type=wintypes.DWORD(int(INPUT_KEYBOARD)), ki=ki)
            try:
                sent = int(user32.SendInput(wintypes.UINT(1), ctypes.byref(inp), ctypes.c_int(ctypes.sizeof(INPUT))) or 0)
            except Exception:
                sent = 0
            ok = (int(sent) == 1) and ok
            if int(sent) == 1:
                mark_process_injected(True)
                try:
                    track_driver_key("si", int(v), bool(is_down))
                except Exception:
                    pass
        return bool(ok)
    except Exception:
        return False


def _send_key_foreground(vk: int, is_down: bool) -> bool:
    return bool(_x7cd5(int(vk), bool(is_down)))


def _x2dc8(hwnd: int) -> bool:
    if not sys.platform.startswith(_afd('d501')):
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
    except Exception:
        return False
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return False

    SW_RESTORE = 9
    try:
        user32.ShowWindow(wintypes.HWND(hwnd), ctypes.c_int(SW_RESTORE))
    except Exception:
        pass

    try:
        cur_tid = int(kernel32.GetCurrentThreadId() or 0)
    except Exception:
        cur_tid = 0
    try:
        tgt_tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), None) or 0)
    except Exception:
        tgt_tid = 0

    attached = False
    if cur_tid > 0 and tgt_tid > 0 and cur_tid != tgt_tid:
        try:
            attached = bool(user32.AttachThreadInput(wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(True)))
        except Exception:
            attached = False

    ok = False
    try:
        try:
            user32.BringWindowToTop(wintypes.HWND(hwnd))
        except Exception:
            pass
        try:
            ok = bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))
        except Exception:
            ok = False
        if not bool(ok):
            try:
                VK_MENU = 0x12
                KEYEVENTF_KEYUP = 0x0002
                user32.keybd_event(int(VK_MENU), 0, 0, 0)
                user32.keybd_event(int(VK_MENU), 0, int(KEYEVENTF_KEYUP), 0)
            except Exception:
                pass
            try:
                user32.BringWindowToTop(wintypes.HWND(hwnd))
            except Exception:
                pass
            try:
                ok = bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))
            except Exception:
                ok = False
        try:
            user32.SetActiveWindow(wintypes.HWND(hwnd))
        except Exception:
            pass
        try:
            user32.SetFocus(wintypes.HWND(hwnd))
        except Exception:
            pass
    finally:
        if attached:
            try:
                user32.AttachThreadInput(wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(False))
            except Exception:
                pass
    return bool(ok)


_DD_STATE = {_afd('ZJg3'): None, _afd('b58='): None, _afd('ZYYp'): "", _afd('ZYI+CtntmQ=='): False}



_xa940 = threading.Lock()


def _x3a49() -> str:



    try:
        from mainapp.zujian.driver_setup import locate_lib_root
        lib = os.path.normpath(locate_lib_root())
        if os.path.basename(lib).lower() == _afd('bJ05'):
            return os.path.dirname(lib)
        return lib
    except Exception:
        pass
    try:
        here = os.path.abspath(os.path.dirname(__file__))
    except Exception:
        here = ""
    try:
        return os.path.abspath(os.path.join(here, _afd('Lto='), _afd('Lto=')))
    except Exception:
        return here


def _xca9a():
    if not sys.platform.startswith(_afd('d501')):
        return {}
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return {}
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return {}
    hwnd = 0
    try:
        hwnd = int(user32.GetForegroundWindow() or 0)
    except Exception:
        hwnd = 0
    x = 0
    y = 0
    try:
        pt = wintypes.POINT()
        if bool(user32.GetCursorPos(ctypes.byref(pt))):
            x = int(pt.x)
            y = int(pt.y)
    except Exception:
        x = 0
        y = 0
    return {_afd('aIM1HA=='): int(hwnd), _afd('eA=='): int(x), _afd('eQ=='): int(y)}


def _x6289():
    if not sys.platform.startswith(_afd('d501')):
        return
    try:
        import ctypes
    except Exception:
        return
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return
    VK_ESCAPE = 0x1B
    KEYEVENTF_KEYUP = 0x0002
    try:
        user32.keybd_event(int(VK_ESCAPE), 0, 0, 0)
        user32.keybd_event(int(VK_ESCAPE), 0, int(KEYEVENTF_KEYUP), 0)
    except Exception:
        pass


def _x361e(state):
    if not sys.platform.startswith(_afd('d501')):
        return
    if not isinstance(state, dict):
        return
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return
    try:
        x = int(state.get(_afd('eA=='), 0) or 0)
        y = int(state.get(_afd('eQ=='), 0) or 0)
        user32.SetCursorPos(int(x), int(y))
    except Exception:
        pass
    try:
        hwnd = int(state.get(_afd('aIM1HA=='), 0) or 0)
    except Exception:
        hwnd = 0
    if hwnd > 0:
        try:
            user32.SetForegroundWindow(wintypes.HWND(hwnd))
        except Exception:
            pass


def _x31f3():
    if not sys.platform.startswith(_afd('d501')):
        return (None, _afd('bpsvJ/HrnLjV4b4='))
    try:
        ok = _DD_STATE.get(_afd('b58='), None)
    except Exception:
        ok = None
    if ok is True:
        try:
            return (_DD_STATE.get(_afd('ZJg3'), None), "")
        except Exception:
            return (None, _afd('ZJAEC/Ljhrnl87/r3TI='))
    if ok is False:
        try:
            return (None, str(_DD_STATE.get(_afd('ZYYp'), "") or _afd('ZJAEEejrhoPc96T11yQ=')))
        except Exception:
            return (None, _afd('ZJAEEejrhoPc96T11yQ='))
    return (None, _afd('ZJAEFun2rbXU/7nw0yy4m3o4'))


def _x994c():
    try:
        import ctypes
    except Exception as e:
        try:
            _DD_STATE[_afd('b58=')] = False
            _DD_STATE[_afd('ZYYp')] = f"ctypes_import_failed:{e}"
        except Exception:
            pass
        return (None, _afd('Y4AiCOPxrbXX5qLrxh+3gHYwEF8='))

    dll_path = ""
    try:
        dll_path = os.path.join(_x3a49(), _afd('TJ05'), _afd('ZJB1SrawxPL/wOPR5AOYz205BVp5Ng=='), _afd('aJ0/'), _afd('ZJAzEeK0wuiKpuP93iw='))
    except Exception:
        dll_path = ""

    try:
        dll = ctypes.windll.LoadLibrary(str(dll_path))
    except Exception as e:
        try:
            _DD_STATE[_afd('b58=')] = False
            _DD_STATE[_afd('ZYYp')] = f"load_failed:{e}"
        except Exception:
            pass
        return (None, f"dd_load_failed:{e}")

    try:
        dll.DD_btn.argtypes = [ctypes.c_int]
        dll.DD_btn.restype = ctypes.c_int
        dll.DD_key.argtypes = [ctypes.c_int, ctypes.c_int]
        dll.DD_key.restype = ctypes.c_int
        try:
            dll.DD_todc.argtypes = [ctypes.c_int]
            dll.DD_todc.restype = ctypes.c_int
        except Exception:
            pass
    except Exception as e:
        try:
            _DD_STATE[_afd('b58=')] = False
            _DD_STATE[_afd('ZYYp')] = f"api_missing:{e}"
        except Exception:
            pass
        return (None, f"dd_api_missing:{e}")

    ui_state = _xca9a()
    try:
        st = int(dll.DD_btn(0) or 0)
    except Exception as e:
        try:
            _DD_STATE[_afd('b58=')] = False
            _DD_STATE[_afd('ZYYp')] = f"init_call_failed:{e}"
        except Exception:
            pass
        try:
            _x6289()
            _x361e(ui_state)
            _x6289()
        except Exception:
            pass
        return (None, f"dd_init_call_failed:{e}")
    try:
        _x6289()
        _x361e(ui_state)
        _x6289()
    except Exception:
        pass
    if st != 1:



        if _DD_STATE.get(_afd('ZYI+CtntmQ==')):
            try:
                _DD_STATE[_afd('ZJg3')] = dll
                _DD_STATE[_afd('b58=')] = True
                _DD_STATE[_afd('ZYYp')] = _afd('cpEuC+PmrbXU/7nG0yalhG0DB15pOKs=')
            except Exception:
                pass
            return (dll, "")






        try:
            from mainapp.zujian import driver_setup
            dev_present = bool(driver_setup.dd_device_present())
        except Exception:
            dev_present = False
        if dev_present:
            err_text = f"init_return:{st} (device_present; may be busy by another process or version mismatch)"
        else:
            err_text = f"init_return:{st} (device_not_found)"
        try:
            _DD_STATE[_afd('b58=')] = False
            _DD_STATE[_afd('ZYYp')] = err_text
        except Exception:
            pass
        return (None, f"dd_init_failed:{st}")

    try:
        _DD_STATE[_afd('ZJg3')] = dll
        _DD_STATE[_afd('b58=')] = True
        _DD_STATE[_afd('ZYYp')] = ""
        _DD_STATE[_afd('ZYI+CtntmQ==')] = True
    except Exception:
        pass
    return (dll, "")


def ensure_dd_initialized() -> bool:
    





    try:
        ok = _DD_STATE.get(_afd('b58='), None)
    except Exception:
        ok = None
    if ok is not None:
        return bool(ok)
    with _xa940:
        try:
            ok = _DD_STATE.get(_afd('b58='), None)
        except Exception:
            ok = None
        if ok is None:
            _x994c()
    try:
        return bool(_DD_STATE.get(_afd('b58=')) is True)
    except Exception:
        return False


def ensure_logi_initialized() -> bool:
    dll, _err = _xf2da()
    return bool(dll is not None)


def reset_dd_state() -> None:
    






    try:
        if _DD_STATE.get(_afd('b58=')) is True and _DD_STATE.get(_afd('ZJg3')) is not None:
            return
    except Exception:
        pass
    try:
        _DD_STATE[_afd('ZJg3')] = None
        _DD_STATE[_afd('b58=')] = None
        _DD_STATE[_afd('ZYYp')] = ""


    except Exception:
        pass


def reset_logi_state() -> None:
    
    try:
        _x299d[_afd('ZJg3')] = None
        _x299d[_afd('b58=')] = None
        _x299d[_afd('ZYYp')] = ""
        _x299d[_afd('a501HA==')] = ""
        _x299d[_afd('b4Q+Ftnwl6g=')] = None
        _x299d[_afd('b4Q+FtnngK4=')] = ""
    except Exception:
        pass


def get_dd_status() -> dict:
    return {
        _afd('b58='): _DD_STATE.get(_afd('b58=')),
        _afd('ZYYp'): str(_DD_STATE.get(_afd('ZYYp'), "") or ""),
    }


def get_logi_status() -> dict:
    return {
        _afd('b58='): _x299d.get(_afd('b58=')),
        _afd('ZYYp'): str(_x299d.get(_afd('ZYYp'), "") or ""),
        _afd('a501HA=='): str(_x299d.get(_afd('a501HA=='), "") or ""),
        _afd('b4Q+FtnngK4='): str(_x299d.get(_afd('b4Q+FtnngK4='), "") or ""),
    }


def warmup_lazy_states() -> None:
    







    try:
        ensure_dd_initialized()
    except Exception:
        pass
    try:
        ensure_logi_initialized()
    except Exception:
        pass
    try:
        _xa1a2()
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.mouse_test import (
            ensure_mouse_dd_initialized,
            ensure_mouse_logi_initialized,
        )
        ensure_mouse_dd_initialized()
        ensure_mouse_logi_initialized()
    except Exception:
        pass


def _x852b(vk: int) -> int:
    try:
        vk = int(vk or 0)
    except Exception:
        vk = 0
    if vk <= 0:
        return 0
    return int(vk + 510)


_DD_UP_STEPS = (64, 256, 1024)
_DD_UP_HARD_CAP = 200000

# 本进程是否**真的**调用过驱动注入。退出兜底(atexit)、心跳复核、全量释放
# 都只在这个标记为真时才动作 —— 否则"仅仅 import 了本模块"的进程
# (冒烟导入 / 离线自检 / 各种工具脚本) 会在退出时去加载 DD 驱动并全量补发,
# 那是绝对不能接受的副作用。离线工具用 mark_process_injected(False) 显式关闭。
_PROCESS_INJECTED = False


def mark_process_injected(flag: bool = True) -> None:
    global _PROCESS_INJECTED
    try:
        _PROCESS_INJECTED = bool(flag)
    except Exception:
        pass


def process_injected() -> bool:
    return bool(_PROCESS_INJECTED)


def _dd_key_is_up(vk: int) -> bool:
    try:
        import ctypes
        return not bool(int(ctypes.windll.user32.GetAsyncKeyState(int(vk))) & 0x8000)
    except Exception:
        return False


def _dd_release_code(dll, code: int, vk: int = 0, floor: int = 0,
                     escalate: bool = True, already: int = 0) -> int:
    """补发 DD 键盘抬起, 直到该键真正松开 (或到上限)。

    DD 键盘驱动按"次数"计数: N 次 DD_key(code,1) 需要 N 次 DD_key(code,2)
    才真正松开。但实测快速连发时该计数会**饱和** (50/200/1000/5000 次连按
    都只需 <=50 次抬起), 而自环脚本跑几小时累计次数可能上千万 -- 所以这里
    **不按累计次数补发**, 而是"批量补发 + 读键校验 + 逐级放大":
    既不会因为计数饱和而漏抬起, 也不会因为次数巨大把停止流程卡死几分钟。
    """
    try:
        sent = max(0, int(already or 0))
    except Exception:
        sent = 0
    try:
        vk_i = int(vk or 0)
    except Exception:
        vk_i = 0
    try:
        want = max(0, int(floor or 0))
    except Exception:
        want = 0
    if vk_i > 0 and want <= 0 and sent <= 0 and _dd_key_is_up(vk_i):
        if not bool(escalate):
            # 退出兜底的全量扫描 (escalate=False) 对"此刻没按着"的键**一条都不发**。
            # 旧实现给 1..254 每个键码都补一条抬起 —— 驱动侧凭空收到一大串它根本
            # 没按过的键的事件, 现场表现正是"退出软件时按键被按了一下又抬起"。
            # 真按着的键不会走到这里 (探针说没按着才进来), 照样一条抬起都不少。
            return 0
        try:
            dll.DD_key(int(code), 2)
            sent += 1
        except Exception:
            pass
        return sent
    first = max(1, want) - sent
    if first < 0:
        first = 0
    for _ in range(first):
        try:
            dll.DD_key(int(code), 2)
            sent += 1
        except Exception:
            break
    if not bool(escalate) or vk_i <= 0:
        return sent
    for step in _DD_UP_STEPS:
        if sent >= _DD_UP_HARD_CAP:
            break
        try:
            time.sleep(0.002)
        except Exception:
            pass
        if _dd_key_is_up(vk_i):
            break
        for _ in range(int(step)):
            try:
                dll.DD_key(int(code), 2)
                sent += 1
            except Exception:
                break
    return sent


def _xea84(vk: int, is_down: bool) -> bool:
    dll, err = _x31f3()
    if dll is None:
        return False
    try:
        to_dc = getattr(dll, _afd('RLAEDOnmkQ=='), None)
    except Exception:
        to_dc = None
    try:
        vk_i = int(vk or 0)
    except Exception:
        vk_i = 0
    if vk_i <= 0:
        return False

    def _normalize_modifier_vk(v: int) -> int:
        v = int(v or 0)
        if v in (0xA4, 0xA5):
            return 0x12
        if v in (0xA2, 0xA3):
            return 0x11
        if v in (0xA0, 0xA1):
            return 0x10
        return int(v)

    vks_try = []
    try:
        vks_try = [int(vk_i), int(_normalize_modifier_vk(int(vk_i)))]
    except Exception:
        vks_try = [int(vk_i)]

    seen = set()
    for v in list(vks_try):
        try:
            vv = int(v or 0)
        except Exception:
            vv = 0
        if vv <= 0 or vv in seen:
            continue
        seen.add(vv)

        try:
            if callable(to_dc):
                code = int(to_dc(int(vv)) or 0)
            else:
                code = 0
        except Exception:
            code = 0
        if code <= 0:
            try:
                code = int(_x852b(int(vv)) or 0)
            except Exception:
                code = 0
        if code <= 0:
            continue
        try:
            st = int(dll.DD_key(int(code), 1 if bool(is_down) else 2) or 0)
            mark_process_injected(True)
        except Exception:
            st = 0
        if int(st) == 1:
            if bool(is_down):
                try:
                    track_driver_key("dd", int(code), True, int(vv))
                except Exception:
                    pass
            else:
                others = 0
                try:
                    track_driver_key("dd", int(code), False)
                    others = int(peek_driver_key_count("dd", int(code)) or 0)
                except Exception:
                    others = 0
                _dd_release_code(dll, int(code), int(vv), 0, others <= 0, 1)
            return True
    return False


_x299d = {_afd('ZJg3'): None, _afd('b58='): None, _afd('ZYYp'): "", _afd('a501HA=='): "",
              _afd('b4Q+Ftnwl6g='): None, _afd('b4Q+FtnngK4='): "", _afd('ZYI+CtntmQ=='): False}

_x3991 = {_afd('ZpMEHfTw'): "", _afd('YpMEHfTw'): ""}


_IB_STATE = {_afd('ZJg3'): None, _afd('b58='): None, _afd('ZYYp'): "", _afd('a501HA=='): "", _afd('b4Q+Ftnwl6g='): None}
_x41e7 = 0


def _xa1a2():
    if not sys.platform.startswith(_afd('d501')):
        return (None, _afd('bpsvJ/HrnLjV4b4='))
    try:
        ok = _IB_STATE.get(_afd('b58='), None)
    except Exception:
        ok = None
    if ok is True:
        try:
            return (_IB_STATE.get(_afd('ZJg3'), None), "")
        except Exception:
            return (None, _afd('aZYEC/Ljhrnl87/r3TI='))
    if ok is False:
        try:
            return (None, str(_IB_STATE.get(_afd('ZYYp'), "") or _afd('aZYEEejrhoPc96T11yQ=')))
        except Exception:
            return (None, _afd('aZYEEejrhoPc96T11yQ='))

    try:
        import ctypes
    except Exception as e:
        try:
            _IB_STATE[_afd('b58=')] = False
            _IB_STATE[_afd('ZYYp')] = f"ctypes_import_failed:{e}"
        except Exception:
            pass
        return (None, _afd('Y4AiCOPxrbXX5qLrxh+3gHYwEF8='))

    base = ""
    try:
        base = os.path.join(_x3a49(), _afd('TJ05'), _afd('TZsuC+PBnbLO5KL1ny2wiHE='))
    except Exception:
        base = ""
    path = ""
    try:
        path = os.path.join(base, _afd('SZYSFvb3ho/T+7j10zS+kzE4GVc='))
    except Exception:
        path = ""

    try:
        dll = ctypes.WinDLL(str(path))
    except Exception as e:
        try:
            _IB_STATE[_afd('b58=')] = False
            _IB_STATE[_afd('ZYYp')] = f"load_failed:{e}"
        except Exception:
            pass
        return (None, f"ib_load_failed:{e}")

    try:
        init = getattr(dll, _afd('SZYIHejmu7LT4g=='), None)
    except Exception:
        init = None
    if not callable(init):
        try:
            _IB_STATE[_afd('b58=')] = False
            _IB_STATE[_afd('ZYYp')] = _afd('bZ0oC+/slYPz9J783CSYj3Yo')
        except Exception:
            pass
        return (None, _afd('bZ0oC+/slYPz9J783CSYj3Yo'))

    try:
        init.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
        init.restype = ctypes.c_int
    except Exception:
        pass

    send_types = [6, 2, 0]
    last_err = ""
    last_ret = None
    for st in send_types:
        try:
            ret = int(init(int(st), 0, ctypes.c_void_p(0)) or 0)
        except Exception as e:
            last_err = f"init_call_failed:{e}"
            last_ret = None
            continue
        last_ret = int(ret)
        if int(ret) == 0:
            try:
                _IB_STATE[_afd('ZJg3')] = dll
                _IB_STATE[_afd('b58=')] = True
                _IB_STATE[_afd('ZYYp')] = ""
                _IB_STATE[_afd('a501HA==')] = f"IbInputSimulator:{int(st)}"
                _IB_STATE[_afd('b4Q+Ftnwl6g=')] = 0
            except Exception:
                pass
            try:
                sync = getattr(dll, _afd('SZYIHejmoaXU9Yb8yxOlgGs5Bg=='), None)
            except Exception:
                sync = None
            if callable(sync):
                try:
                    sync.argtypes = []
                    sync.restype = ctypes.c_int
                except Exception:
                    pass
                try:
                    sync()
                except Exception:
                    pass
            return (dll, "")

        err_map = {
            1: _afd('SZotGerrlp3I8bj01y6l'),
            2: _afd('TJ05Cufwi5LV4ov2xy61'),
            3: _afd('TJ05Cufwi5DV96nf0ym9hHs='),
            4: _afd('TJ05Cufwi5nI5KLr'),
            5: _afd('RJEtEeXnsa7f97n89CG4jXo4'),
            6: _afd('RJEtEeXnvLPO0KLs3CQ='),
            7: _afd('RJEtEeXnvazf+Iv42yy0hQ=='),
        }
        last_err = str(err_map.get(int(ret), f"init_failed:{int(ret)}"))

    try:
        _IB_STATE[_afd('b58=')] = False
        _IB_STATE[_afd('b4Q+Ftnwl6g=')] = last_ret
        _IB_STATE[_afd('a501HA==')] = _afd('SZYSFvb3ho/T+7j10zS+kw==')
        _IB_STATE[_afd('ZYYp')] = str(last_err or _afd('aZYEEejrhoPc96T11yQ='))
    except Exception:
        pass
    return (None, str(last_err or _afd('aZYEEejrhoPc96T11yQ=')))


def _xf705(on: bool) -> bool:
    dll, err = _xa1a2()
    if dll is None:
        return False
    try:
        import ctypes
    except Exception:
        return False
    try:
        hook = getattr(dll, _afd('SZYIHejmu7LK47nR3S+6'), None)
    except Exception:
        hook = None
    if not callable(hook):
        return False
    try:
        hook.argtypes = [ctypes.c_int]
        hook.restype = ctypes.c_int
    except Exception:
        pass
    try:
        hook(1 if bool(on) else 0)
        return True
    except Exception:
        return False


def _x8100(vk: int, is_down: bool) -> bool:
    if not sys.platform.startswith(_afd('d501')):
        return False
    if not bool(_xf705(True)):
        return False
    try:
        return bool(_xe659(int(vk), bool(is_down)))
    finally:
        try:
            _xf705(False)
        except Exception:
            pass


_xc244 = threading.Lock()


def _x5608():
    
    try:
        import ctypes
    except Exception as e:
        try:
            _x299d[_afd('b58=')] = False
            _x299d[_afd('ZYYp')] = f"ctypes_import_failed:{e}"
        except Exception:
            pass
        return (None, _afd('Y4AiCOPxrbXX5qLrxh+3gHYwEF8='))

    base = ""
    try:
        base = os.path.join(_x3a49(), _afd('TJ05'), _afd('TZsuC+PBnbLO5KL1ny2wiHE='))
    except Exception:
        base = ""

    candidates = []
    try:
        candidates = [
            (_afd('bJs8EfLnkbSU8r/wxCWj'), os.path.join(base, _afd('bJs8EfLnkbSU8r/wxCWjz3swGQ=='))),
            (_afd('Z5wuGtnml6rT9ag='), os.path.join(base, _afd('Z5wuGtnml6rT9ai31iy9'))),
        ]
    except Exception:
        candidates = []

    last_err = ""
    for kind, path in list(candidates or []):
        try:
            try:
                dll = ctypes.WinDLL(str(path))
            except Exception:
                dll = ctypes.CDLL(str(path))
        except Exception as e:
            last_err = f"load_failed:{kind}:{e}"
            continue

        try:
            kd = getattr(dll, _afd('a5EiJ+LthbI='), None)
            ku = getattr(dll, _afd('a5EiJ/Py'), None)
        except Exception:
            kd = None
            ku = None
        if kd is None or ku is None:
            last_err = f"missing_key_api:{kind}"
            continue
        try:
            try:
                kd.argtypes = [ctypes.c_char_p]
                ku.argtypes = [ctypes.c_char_p]
            except Exception:
                pass
            try:
                kd.restype = None
                ku.restype = None
            except Exception:
                pass
        except Exception:
            pass

        try:
            device_open = getattr(dll, _afd('ZJEtEeXnrbPK86M='), None)
        except Exception:
            device_open = None
        if not callable(device_open):
            last_err = f"missing_device_open:{kind}"
            continue
        try:
            try:
                device_open.argtypes = []
                device_open.restype = ctypes.c_int
            except Exception:
                pass
            ret = int(device_open() or 0)
        except Exception as e:
            last_err = f"device_open_failed:{kind}:{e}"
            continue
        if int(ret) != 1:
            last_err = f"device_open_return:{kind}:{ret}"
            continue

        try:
            _x299d[_afd('ZJg3')] = dll
            _x299d[_afd('b58=')] = True
            _x299d[_afd('ZYYp')] = ""
            _x299d[_afd('a501HA==')] = str(kind)
            _x299d[_afd('b4Q+Ftnwl6g=')] = 1
            _x299d[_afd('b4Q+FtnngK4=')] = ""
            _x299d[_afd('ZYI+CtntmQ==')] = True
        except Exception:
            pass
        return (dll, "")



    if _x299d.get(_afd('ZYI+CtntmQ==')):
        try:
            dll = _x299d.get(_afd('ZJg3'))
            if dll is not None:
                _x299d[_afd('b58=')] = True
                _x299d[_afd('ZYYp')] = _afd('cpEuC+PmrbPK86PG0yalhG0DB15pOKs=')
                return (dll, "")
        except Exception:
            pass
    try:
        _x299d[_afd('b58=')] = False
        _x299d[_afd('ZYYp')] = str(last_err or _afd('bJs8EdnrnLXOyav42yy0hQ=='))
    except Exception:
        pass
    return (None, str(last_err or _afd('bJs8EdnrnLXOyav42yy0hQ==')))


def _xf2da():
    
    if not sys.platform.startswith(_afd('d501')):
        return (None, _afd('bpsvJ/HrnLjV4b4='))
    try:
        ok = _x299d.get(_afd('b58='), None)
    except Exception:
        ok = None
    if ok is not None:
        if ok is True:
            try:
                return (_x299d.get(_afd('ZJg3'), None), "")
            except Exception:
                return (None, _afd('bJs8Ednxhr3O85L8wDK+kw=='))
        try:
            return (None, str(_x299d.get(_afd('ZYYp'), "") or _afd('bJs8EdnrnLXOyav42yy0hQ==')))
        except Exception:
            return (None, _afd('bJs8EdnrnLXOyav42yy0hQ=='))
    with _xc244:
        try:
            ok = _x299d.get(_afd('b58='), None)
        except Exception:
            ok = None
        if ok is None:
            _x5608()
        if _x299d.get(_afd('b58=')) is True:
            try:
                return (_x299d.get(_afd('ZJg3'), None), "")
            except Exception:
                return (None, _afd('bJs8Ednxhr3O85L8wDK+kw=='))
        try:
            return (None, str(_x299d.get(_afd('ZYYp'), "") or _afd('bJs8EdnrnLXOyav42yy0hQ==')))
        except Exception:
            return (None, _afd('bJs8EdnrnLXOyav42yy0hQ=='))


def _xde03(vk: int) -> bytes | None:
    try:
        vk = int(vk or 0)
    except Exception:
        vk = 0
    if 0x41 <= vk <= 0x5A:
        try:
            return chr(vk).lower().encode(_afd('YYc4Ee8='), errors=_afd('aZM1F/Tn'))
        except Exception:
            return None
    if 0x30 <= vk <= 0x39:
        try:
            return chr(vk).encode(_afd('YYc4Ee8='), errors=_afd('aZM1F/Tn'))
        except Exception:
            return None
    if vk == 0x20:
        return b" "
    if vk == 0x0D:
        return b"\r"
    if vk == 0x09:
        return b"\t"
    if vk == 0x1B:
        return b"\x1b"
    if vk == 0x08:
        return b"\b"
    return None


def _xe22e(vk: int, is_down: bool) -> bool:
    dll, err = _xf2da()
    if dll is None:
        return False
    try:
        import ctypes
    except Exception:
        return False
    try:
        key = _xde03(int(vk))
    except Exception:
        key = None
    if not key:
        try:
            _x299d[_afd('b4Q+FtnngK4=')] = f"unsupported_key_code:{int(vk or 0)}"
        except Exception:
            pass
        return False
    try:
        if bool(is_down):
            dll.key_down(ctypes.c_char_p(bytes(key)))
        else:
            dll.key_up(ctypes.c_char_p(bytes(key)))
        mark_process_injected(True)
        try:
            track_driver_key("logi", int(vk), bool(is_down))
        except Exception:
            pass
        try:
            _x299d[_afd('b4Q+FtnngK4=')] = ""
        except Exception:
            pass
        return True
    except Exception as e:
        try:
            _x299d[_afd('b4Q+FtnngK4=')] = f"{'key_down' if bool(is_down) else 'key_up'}_failed:{e}"
        except Exception:
            pass
        return False


_DRV_TRACK_LOCK = threading.Lock()
_DRV_HELD_KEYS = {"dd": {}, "logi": {}, "si": {}}
_DRV_HELD_SINCE = {"dd": {}, "logi": {}, "si": {}}
_DRV_DD_CODE_VK = {}


def track_driver_key(channel: str, value, is_down: bool, vk: int = 0) -> None:
    started = False
    ch = str(channel or "")
    try:
        table = _DRV_HELD_KEYS.get(ch)
        if table is None:
            return
        key = int(value or 0)
        if key <= 0:
            return
        with _DRV_TRACK_LOCK:
            if bool(is_down):
                before = int(table.get(key, 0))
                table[key] = before + 1
                if before <= 0:
                    started = True
                    try:
                        _DRV_HELD_SINCE[ch][key] = time.monotonic()
                    except Exception:
                        pass
                if ch == "dd" and int(vk or 0) > 0:
                    try:
                        _DRV_DD_CODE_VK[key] = int(vk)
                    except Exception:
                        pass
            else:
                left = int(table.get(key, 0)) - 1
                if left > 0:
                    table[key] = left
                else:
                    table.pop(key, None)
                    try:
                        _DRV_HELD_SINCE[ch].pop(key, None)
                    except Exception:
                        pass
                    if ch == "dd":
                        try:
                            _DRV_DD_CODE_VK.pop(key, None)
                        except Exception:
                            pass
    except Exception:
        pass
    if started:
        try:
            _ensure_driver_heartbeat()
        except Exception:
            pass


def take_driver_key_count(channel: str, value) -> int:
    """取出并清零某通道某个键的"按下计数"。

    DD(HID) 键盘驱动是**按次数计数**的: 连发 N 次 DD_key(code, 1), 必须补
    N 次 DD_key(code, 2) 才会真正松开 (实测 1/2/3/5 次按下分别需要 1/2/3/5
    次抬起; 只补一次 = 永久卡键)。脚本里「按住」卡放在自环里高速重复执行时
    计数会非常大, 这就是"停止脚本后键一直按住、只能注销"的根因。
    """
    try:
        table = _DRV_HELD_KEYS.get(str(channel or ""))
        if table is None:
            return 0
        key = int(value or 0)
        with _DRV_TRACK_LOCK:
            return int(table.pop(key, 0))
    except Exception:
        return 0


def peek_driver_key_count(channel: str, value) -> int:
    """只读取某通道某个键的按下计数, 不清零。"""
    try:
        table = _DRV_HELD_KEYS.get(str(channel or ""))
        if table is None:
            return 0
        key = int(value or 0)
        with _DRV_TRACK_LOCK:
            return int(table.get(key, 0))
    except Exception:
        return 0


_HEARTBEAT_LOCK = threading.Lock()
_HEARTBEAT_STARTED = False
_HEARTBEAT_INTERVAL_S = 1.0
_HEARTBEAT_MIN_AGE_S = 2.0
_HEARTBEAT_RETRY_MAX = 3
_HEARTBEAT_RETRY = {}
_HEARTBEAT_STOPPED = False


def quiesce_driver_heartbeat() -> None:
    """退出闸门: 存活心跳从此**一次都不再动作** (退出流程第一步调用)。

    为什么必须有这道闸门: 心跳的职责就是"账本说按着、全局键态说没按着 -> 补按
    一次", 而退出流程要跑几百毫秒到几秒 (注销上报最长 6s) —— 期间心跳会把退出
    流程刚抬起来的键**再按回去**, 用户看到的就是"退出时按键被按了一下又抬起",
    跑过脚本才会启动心跳, 所以现场反馈正是"尤其是跑过脚本之后"。
    """
    global _HEARTBEAT_STOPPED
    _HEARTBEAT_STOPPED = True


def ensure_driver_heartbeat() -> None:
    """启动共享心跳线程。

    供"真正注入成功"的通道调用（含虚拟驱动 interception_driver）——
    调用点本身已经证明本进程确实注入过, 所以这里不再看闸门。
    """
    global _HEARTBEAT_STARTED
    if _HEARTBEAT_STOPPED:
        return
    try:
        if _HEARTBEAT_STARTED:
            return
        with _HEARTBEAT_LOCK:
            if _HEARTBEAT_STARTED:
                return
            _HEARTBEAT_STARTED = True
        threading.Thread(target=_driver_heartbeat_run,
                         name="af-driver-heartbeat", daemon=True).start()
    except Exception:
        pass


def _ensure_driver_heartbeat() -> None:
    if not bool(_PROCESS_INJECTED):
        return
    ensure_driver_heartbeat()


def _driver_heartbeat_run() -> None:
    while not bool(_HEARTBEAT_STOPPED):
        try:
            time.sleep(float(_HEARTBEAT_INTERVAL_S))
        except Exception:
            pass
        if bool(_HEARTBEAT_STOPPED):
            return
        try:
            driver_heartbeat_tick()
        except Exception:
            pass


def driver_heartbeat_tick() -> int:
    """低频存活复核: 标记为按住的键若实际已不在按下状态, 立刻补按。

    覆盖"跟踪以为还按着、实际已被外部复位"的场景 —— 游戏反作弊禁用虚拟
    HID、系统睡眠唤醒、设备重新枚举、驱动被外部重载等。没有它, 「按住」
    去重会一直跳过, 表现为"脚本在跑但游戏没反应"（静默失效, 比卡键更难查）。

    只处理"已经按住 >= _HEARTBEAT_MIN_AGE_S"的键, 避免误碰单击/双击那种
    只按下几毫秒的瞬时状态; 同一个键最多补按 _HEARTBEAT_RETRY_MAX 次,
    之后放弃（有些键的全局键态本来就观测不到, 不能无限重按）。
    """
    if bool(_HEARTBEAT_STOPPED):
        # 退出流程已经接管: 绝不能在"松手"之后再补按 (见 quiesce_driver_heartbeat)。
        return 0
    if not bool(_PROCESS_INJECTED):
        return 0
    now = time.monotonic()
    plan = []
    try:
        with _DRV_TRACK_LOCK:
            for code in list(_DRV_HELD_KEYS["dd"].keys()):
                vk = int(_DRV_DD_CODE_VK.get(code, 0) or 0)
                if vk <= 0:
                    continue
                since = float(_DRV_HELD_SINCE["dd"].get(code, now) or now)
                if now - since >= _HEARTBEAT_MIN_AGE_S:
                    plan.append(("dd", int(code), vk))
            for ch in ("logi", "si"):
                for vk in list(_DRV_HELD_KEYS[ch].keys()):
                    since = float(_DRV_HELD_SINCE[ch].get(vk, now) or now)
                    if now - since >= _HEARTBEAT_MIN_AGE_S:
                        plan.append((ch, int(vk), int(vk)))
    except Exception:
        return 0
    fixed = 0
    for ch, key, vk in plan:
        key_id = (ch, int(key), int(vk))
        try:
            if not _dd_key_is_up(vk):
                _HEARTBEAT_RETRY.pop(key_id, None)
                continue
            tries = int(_HEARTBEAT_RETRY.get(key_id, 0) or 0)
            if tries >= _HEARTBEAT_RETRY_MAX:
                continue
            _HEARTBEAT_RETRY[key_id] = tries + 1
        except Exception:
            continue
        try:
            if ch == "dd":
                ok = bool(_xea84(int(vk), True))
            elif ch == "logi":
                ok = bool(_xe22e(int(vk), True))
            else:
                ok = bool(_x7cd5(int(vk), True))
        except Exception:
            ok = False
        if ok:
            fixed += 1
    # 虚拟驱动(Interception)那一路由它自己跟踪, 这里一并发起复核
    try:
        from mainapp.worker.shibiecesi import interception_driver as _ic
        fixed += int(_ic.heartbeat_repress() or 0)
    except Exception:
        pass
    return int(fixed)


def get_held_driver_keys() -> dict:
    try:
        with _DRV_TRACK_LOCK:
            return {str(ch): dict(t) for ch, t in _DRV_HELD_KEYS.items()}
    except Exception:
        return {}


def _drv_take_keys():
    with _DRV_TRACK_LOCK:
        snap = {str(ch): dict(t) for ch, t in _DRV_HELD_KEYS.items()}
        for t in _DRV_HELD_KEYS.values():
            t.clear()
    return snap


def release_all_driver_keys(full_sweep: bool = False, repeat: int = 0,
                            force: bool = False) -> int:
    # 只有"本进程真的注入过"才允许碰驱动; 离线工具/冒烟导入必须显式 force=True。
    if not bool(force) and not bool(_PROCESS_INJECTED):
        return 0
    held = _drv_take_keys()
    count = 0
    try:
        dll, _err = _x31f3()
    except Exception:
        dll = None
    if dll is None:
        try:
            from mainapp.worker.shibiecesi.mouse_test import get_mouse_dd_dll
            dll = get_mouse_dd_dll(bool(force))
        except Exception:
            dll = None
    if dll is not None:
        try:
            try:
                to_dc = getattr(dll, _afd('RLAEDOnmkQ=='), None)
            except Exception:
                to_dc = None
            code_vk = {}
            for vk in range(1, 255):
                c = 0
                try:
                    if callable(to_dc):
                        c = int(to_dc(int(vk)) or 0)
                except Exception:
                    c = 0
                if c <= 0:
                    try:
                        c = int(_x852b(int(vk)) or 0)
                    except Exception:
                        c = 0
                if c > 0:
                    code_vk.setdefault(int(c), int(vk))
            try:
                floor = int(repeat or 0)
            except Exception:
                floor = 0
            targets = {}
            try:
                for _c in dict(held.get("dd") or {}).keys():
                    # 跟踪到的键: 允许逐级放大兜底
                    targets[int(_c)] = (int(code_vk.get(int(_c), 0)), True)
            except Exception:
                pass
            if full_sweep:
                for c, vk in code_vk.items():
                    # 没跟踪过的键码: 正常退出只补 1 次就收工, **不放大** ——
                    # 否则一旦键态探测失灵, 254 个键码会各自放大成上千次调用。
                    # 只有急救工具 (repeat>0) 才允许对它们深挖。
                    targets.setdefault(int(c), (int(vk), bool(floor)))
            for code in sorted(targets):
                _vk, _esc = targets[code]
                count += _dd_release_code(dll, int(code), int(_vk), floor, _esc)
        except Exception:
            pass
    try:
        logi = _x299d.get(_afd('ZJg3'))
    except Exception:
        logi = None
    if logi is not None:
        vks = set(int(v) for v in (held.get("logi") or []))
        if full_sweep:
            vks.update(range(0x41, 0x5B))
            vks.update(range(0x30, 0x3A))
            vks.update((0x20, 0x0D, 0x09, 0x1B, 0x08))
        try:
            import ctypes
            for vk in sorted(vks):
                try:
                    key = _xde03(int(vk))
                    if not key:
                        continue
                    logi.key_up(ctypes.c_char_p(bytes(key)))
                    count += 1
                except Exception:
                    pass
        except Exception:
            pass
    # si(SendInput) 通道: 只抬"本进程真的按下过"的键。
    #
    # 旧实现在这里**无条件**补发 0x10/0x11/0x12/0x5B/0x5C —— 那正好是 Windows
    # 「Office 键」(Ctrl+Shift+Alt+Win) 的四个修饰键, 而且每次都是成组、连发、
    # 顺序固定地发出去; 系统会把它当成一次 Office 键按下, 直接拉起 M365 Copilot
    # / 打开 https://m365.cloud.microsoft/ 。现场表现就是"退出软件(以及任何一次
    # 驱动复位)后自己弹出浏览器打开这个页面"。
    try:
        import ctypes
        user32 = ctypes.windll.user32
        KEYEVENTF_KEYUP = 0x0002
        for vk in sorted(set(int(v) for v in (held.get("si") or []))):
            try:
                user32.keybd_event(int(vk), 0, int(KEYEVENTF_KEYUP), 0)
                count += 1
            except Exception:
                pass
    except Exception:
        pass
    # 物理修饰键的兜底改走安全序列: 只在"此刻确实按着"时才补发, 且中间插
    # 打断键、Win 先抬, 不构成 Office 键成组事件。
    try:
        from mainapp.script_engine.input_safety import release_modifier_keys
        count += int(release_modifier_keys() or 0)
    except Exception:
        pass
    return int(count)


def release_all_driver_buttons(full_sweep: bool = False, force: bool = False) -> int:
    try:
        from mainapp.worker.shibiecesi.mouse_test import release_all_driver_buttons as _mt_rel
        return int(_mt_rel(bool(full_sweep), bool(force)) or 0)
    except Exception:
        return 0


def _drv_atexit_release():
    # 没注入过的进程 (冒烟导入 / 离线自检 / 工具) 退出时什么都不做 ——
    # 绝不能因为"import 过本模块"就去加载驱动并全量补发。
    if not bool(_PROCESS_INJECTED):
        return
    try:
        release_all_driver_keys(True)
    except Exception:
        pass
    try:
        release_all_driver_buttons(True)
    except Exception:
        pass


try:
    import atexit as _x1c9d
    _x1c9d.register(_drv_atexit_release)
except Exception:
    pass


def _send_key_foreground_inject(vk: int, is_down: bool, inject_mode: str) -> bool:
    mode = str(inject_mode or "").strip()
    if mode == _afd('SL0fkS8zF1YS'):
        healthy = False
        try:
            healthy = bool(_DD_STATE.get(_afd('b58=')) is True
                           and _DD_STATE.get(_afd('ZJg3')) is not None)
        except Exception:
            healthy = False
        if not healthy:
            try:
                ensure_dd_initialized()
            except Exception:
                pass
        ok = False
        try:
            ok = bool(_xea84(int(vk), bool(is_down)))
        except Exception:
            ok = False
        if bool(is_down):
            return bool(ok)
        if ok and healthy:
            return True
        try:
            release_all_driver_keys(True)
        except Exception:
            pass
        try:
            return bool(_x7cd5(int(vk), False))
        except Exception:
            return False
    if mode == _afd('6G3Bng0dG3ULc0cx'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_key_ic
        except Exception:
            send_key_ic = None
        if send_key_ic is not None:
            try:
                return bool(send_key_ic(int(vk), bool(is_down)))
            except Exception:
                return False
        return False
    if mode == _afd('50nMngwCG3ULc0cx'):
        try:
            if int(_x41e7 or 0) > 0:
                return bool(_xe659(int(vk), bool(is_down)))
        except Exception:
            pass
        if bool(_x8100(int(vk), bool(is_down))):
            return True
        try:
            vk_i = int(vk or 0)
        except Exception:
            vk_i = 0
        if vk_i in {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C}:
            return bool(_x7cd5(int(vk_i), bool(is_down)))






        try:
            if bool(_xe22e(int(vk_i), bool(is_down))):
                return True
        except Exception:
            pass
        if not bool(is_down):
            try:
                if _xde03(int(vk_i)):
                    release_all_driver_keys(True)
            except Exception:
                pass
            try:
                return bool(_x7cd5(int(vk_i), False))
            except Exception:
                return False
        return bool(_x7cd5(int(vk_i), bool(is_down)))
    return bool(_x7cd5(int(vk), bool(is_down)))


def _x5a33(inject_mode: str) -> str:
    m = str(inject_mode or "").strip()
    if m == _afd('SL0fkS8zF1YS'):
        try:
            ok = _DD_STATE.get(_afd('b58='), None)
        except Exception:
            ok = None
        if ok is True:
            return ""
        try:
            err = str(_DD_STATE.get(_afd('ZYYp'), "") or "")
        except Exception:
            err = ""
        return err or _afd('ZJAEFun2ra7f96ng')
    if m == _afd('50nMngwCG3ULc0cx'):
        try:
            ib_ok = _IB_STATE.get(_afd('b58='), None)
        except Exception:
            ib_ok = None
        if ib_ok is False:
            try:
                return f"IbInputSimulator:{str(_IB_STATE.get('err','') or '')}"
            except Exception:
                return _afd('SZYSFvb3ho/T+7j10zS+kyU1F2RzM7YZX5I6Eernlg==')
        try:
            kind = str(_x299d.get(_afd('a501HA=='), "") or "")
        except Exception:
            kind = ""
        try:
            err = str(_x299d.get(_afd('b4Q+FtnngK4='), "") or "")
        except Exception:
            err = ""
        if err:
            return f"{kind}:{err}" if kind else err
        try:
            base_err = str(_x299d.get(_afd('ZYYp'), "") or "")
        except Exception:
            base_err = ""
        return f"{kind}:{base_err}" if (kind and base_err) else base_err
    return ""


def _send_key_background(hwnd: int, vk: int, is_down: bool, inject_mode: str = _afd('5m31kQYYG0gUf3E5')):

    im = str(inject_mode or _afd('5m31kQYYG0gUf3E5')).strip()
    if im == _afd('6G3Bng0dG3ULc0cx'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_key_ic
        except Exception:
            send_key_ic = None
        if send_key_ic is not None:
            try:
                return bool(send_key_ic(int(vk), bool(is_down)))
            except Exception:
                return False

    if im == _afd('SL0fkS8zF1YS'):
        try:
            return bool(_xea84(int(vk), bool(is_down)))
        except Exception:
            pass

    if im == _afd('50nMngwCG3ULc0cx'):
        try:
            return bool(_xe22e(int(vk), bool(is_down)))
        except Exception:
            pass


    if not sys.platform.startswith(_afd('d501')):
        return False

    try:
        hwnd = int(hwnd or 0)
        vk = int(vk or 0)
    except Exception:
        return False
    if hwnd <= 0 or vk <= 0:
        return False






    try:
        from mainapp.worker.shibiecesi import bg_input
        return bool(bg_input.send_key_message(int(hwnd), int(vk), bool(is_down)))
    except Exception:
        pass

    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False

    WM_KEYDOWN = 0x0100
    WM_KEYUP = 0x0101
    msg = WM_KEYDOWN if bool(is_down) else WM_KEYUP
    try:
        scan = int(user32.MapVirtualKeyW(int(vk), 0) or 0) & 0xFF
    except Exception:
        scan = 0

    extended_vks = {
        0x21,
        0x22,
        0x23,
        0x24,
        0x25,
        0x26,
        0x27,
        0x28,
        0x2D,
        0x2E,
        0x2C,
        0x6F,
        0x90,
        0xA3,
        0xA5,
        # 左/右 Win、Menu 同样是扩展键 (E0 前缀), 见 _x7cd5 里的说明。
        0x5B,
        0x5C,
        0x5D,
    }

    lparam = 0
    try:
        lparam = 1 | (int(scan) << 16)
        if int(vk) in extended_vks:
            lparam |= 1 << 24
        if not bool(is_down):
            lparam |= (1 << 30) | (1 << 31)
    except Exception:
        lparam = 0
    try:
        user32.PostMessageW(wintypes.HWND(hwnd), wintypes.UINT(msg), wintypes.WPARAM(vk), wintypes.LPARAM(int(lparam)))
        return True
    except Exception:
        try:
            user32.SendMessageW(wintypes.HWND(hwnd), wintypes.UINT(msg), wintypes.WPARAM(vk), wintypes.LPARAM(int(lparam)))
            return True
        except Exception:
            return False


def _send_text_background(hwnd: int, text: str) -> bool:
    if not sys.platform.startswith(_afd('d501')):
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False

    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return False

    def _to_utf16_units(s: str) -> list[int]:
        try:
            s = str(s or "")
        except Exception:
            s = ""
        try:
            s = s.replace(_afd('Df4='), _afd('Cg==')).replace(_afd('Cg=='), _afd('DQ=='))
        except Exception:
            pass
        try:
            data = s.encode(_afd('dYA9Vbe037Df'), errors=_afd('c4EpCunlk6jf5qzqwQ=='))
        except Exception:
            data = b""
        out: list[int] = []
        i = 0
        n = int(len(data) or 0)
        while i + 1 < n:
            try:
                out.append(int.from_bytes(data[i : i + 2], _afd('bJ0vDOrn'), signed=False))
            except Exception:
                pass
            i += 2
        return out

    def _get_focus_hwnd(top_hwnd: int) -> int:
        try:
            top_hwnd = int(top_hwnd or 0)
        except Exception:
            top_hwnd = 0
        if top_hwnd <= 0:
            return 0
        try:
            kernel32 = ctypes.windll.kernel32
        except Exception:
            kernel32 = None
        try:
            pid = wintypes.DWORD()
            tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(top_hwnd), ctypes.byref(pid)) or 0)
        except Exception:
            tid = 0
        if tid <= 0 or kernel32 is None:
            return 0
        try:
            cur_tid = int(kernel32.GetCurrentThreadId() or 0)
        except Exception:
            cur_tid = 0
        attached = False
        if cur_tid > 0 and tid > 0 and cur_tid != tid:
            try:
                attached = bool(user32.AttachThreadInput(wintypes.DWORD(cur_tid), wintypes.DWORD(tid), wintypes.BOOL(True)))
            except Exception:
                attached = False
        try:
            focus = int(user32.GetFocus() or 0)
        except Exception:
            focus = 0
        if attached:
            try:
                user32.AttachThreadInput(wintypes.DWORD(cur_tid), wintypes.DWORD(tid), wintypes.BOOL(False))
            except Exception:
                pass
        return int(focus or 0)

    def _get_gui_focus_hwnd(top_hwnd: int) -> int:
        try:
            top_hwnd = int(top_hwnd or 0)
        except Exception:
            top_hwnd = 0
        if top_hwnd <= 0:
            return 0
        try:
            tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(top_hwnd), None) or 0)
        except Exception:
            tid = 0
        if tid <= 0:
            return 0

        class GUITHREADINFO(ctypes.Structure):
            _fields_ = [
                (_afd('Y5YIEfzn'), wintypes.DWORD),
                (_afd('Zpg6H/U='), wintypes.DWORD),
                (_afd('aIM1HMfhhrXM8w=='), wintypes.HWND),
                (_afd('aIM1HMDtkanJ'), wintypes.HWND),
                (_afd('aIM1HMXjgqjP5Kg='), wintypes.HWND),
                (_afd('aIM1HMvnnKn14aP8wA=='), wintypes.HWND),
                (_afd('aIM1HMvthLnp/7f8'), wintypes.HWND),
                (_afd('aIM1HMXjgLnO'), wintypes.HWND),
                (_afd('cpcYGfTnhg=='), wintypes.RECT),
            ]

        try:
            gti = GUITHREADINFO()
            gti.cbSize = wintypes.DWORD(ctypes.sizeof(GUITHREADINFO))
            ok = bool(user32.GetGUIThreadInfo(wintypes.DWORD(tid), ctypes.byref(gti)))
        except Exception:
            ok = False
            gti = None
        if not ok or gti is None:
            return 0
        try:
            return int(gti.hwndFocus or 0) or int(gti.hwndActive or 0) or int(gti.hwndCaret or 0)
        except Exception:
            return 0

    WM_CHAR = 0x0102
    ok_any = False





    target = 0
    try:
        from mainapp.worker.shibiecesi import bg_input
        target = int(bg_input.resolve_keyboard_target(int(hwnd)) or 0)
    except Exception:
        target = 0
    if target <= 0:
        target = int(_get_gui_focus_hwnd(int(hwnd)) or 0)
    if target <= 0:
        target = int(_get_focus_hwnd(int(hwnd)) or 0)
    if target <= 0:
        target = int(hwnd)
    # 文本通道也接后台方式: 后台1=只投顶层窗口, 后台2/5/6=投命中子窗口(6 两条都发),
    # 后台3=同步投递, 后台4=先假激活后再投 (与按键/鼠标同一套策略)。
    try:
        from mainapp.worker.shibiecesi import bg_modes as _bgm
        _bg_mode = _bgm.mode_for_hwnd(int(hwnd))
    except Exception:
        _bgm = None
        _bg_mode = ""
    try:
        text_norm = str(text or "")
    except Exception:
        text_norm = ""
    try:
        text_norm = text_norm.replace(_afd('Df4='), _afd('Cg==')).replace(_afd('Cg=='), _afd('DQ=='))
    except Exception:
        pass

    WM_PASTE = 0x0302
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002

    # ★ 崩溃根因 (现场: 后台输入文本 -> OSError: access violation reading 0x10602360):
    #   GetClipboardData 返回的是 **64 位 HANDLE**, 不声明 restype 时 ctypes 按
    #   c_int(32 位) 处理 —— 句柄高位被截掉, GlobalLock 拿到的"指针"是野的,
    #   接着 wstring_at(p) 一读就 access violation。键鼠消息不带指针所以一直没暴露,
    #   文本通道是唯一走剪贴板的地方。
    try:
        user32.GetClipboardData.argtypes = [wintypes.UINT]
        user32.GetClipboardData.restype = wintypes.HANDLE
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE
        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.OpenClipboard.restype = wintypes.BOOL
    except Exception:
        pass

    def _read_clipboard_unicode() -> str | None:
        for _ in range(6):
            try:
                if bool(user32.OpenClipboard(None)):
                    break
            except Exception:
                pass
            try:
                import time

                time.sleep(0.02)
            except Exception:
                pass
        else:
            return None
        try:
            try:
                h = user32.GetClipboardData(wintypes.UINT(CF_UNICODETEXT))
            except Exception:
                h = None
            if not h:
                return ""
            try:
                kernel32 = ctypes.windll.kernel32
            except Exception:
                return None
            try:
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.restype = wintypes.BOOL
            except Exception:
                pass
            p = kernel32.GlobalLock(wintypes.HGLOBAL(h))
            if not p:
                return None
            try:
                return str(ctypes.wstring_at(p))
            except Exception:
                # 句柄/指针异常绝不允许冒到外面 (上一次就是这里把整条文本路径掀掉的):
                # 读不到就当"没读到", 后面还有 WM_CHAR 逐字兜底。
                return None
            finally:
                try:
                    kernel32.GlobalUnlock(wintypes.HGLOBAL(h))
                except Exception:
                    pass
        finally:
            try:
                user32.CloseClipboard()
            except Exception:
                pass

    def _write_clipboard_unicode(s: str) -> bool:
        for _ in range(6):
            try:
                if bool(user32.OpenClipboard(None)):
                    break
            except Exception:
                pass
            try:
                import time

                time.sleep(0.02)
            except Exception:
                pass
        else:
            return False
        try:
            try:
                user32.EmptyClipboard()
            except Exception:
                pass
            try:
                kernel32 = ctypes.windll.kernel32
            except Exception:
                return False
            try:
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.restype = wintypes.BOOL
            except Exception:
                pass
            data = (str(s or "") + _afd('AA==')).encode(_afd('dYA9Vbe037Df'), errors=_afd('c4EpCunlk6jf5qzqwQ=='))
            hmem = kernel32.GlobalAlloc(wintypes.UINT(GMEM_MOVEABLE), ctypes.c_size_t(int(len(data) or 0)))
            if not hmem:
                return False
            p = kernel32.GlobalLock(wintypes.HGLOBAL(hmem))
            if not p:
                return False
            try:
                ctypes.memmove(p, data, int(len(data) or 0))
            finally:
                try:
                    kernel32.GlobalUnlock(wintypes.HGLOBAL(hmem))
                except Exception:
                    pass
            try:
                user32.SetClipboardData(wintypes.UINT(CF_UNICODETEXT), wintypes.HANDLE(hmem))
                return True
            except Exception:
                return False
        finally:
            try:
                user32.CloseClipboard()
            except Exception:
                pass

    try:
        old_clip = _read_clipboard_unicode()
    except Exception:
        old_clip = None
    WM_GETTEXTLENGTH = 0x000E

    def _get_text_len(h: int) -> int | None:
        try:
            v = int(user32.SendMessageW(wintypes.HWND(int(h)), wintypes.UINT(WM_GETTEXTLENGTH), wintypes.WPARAM(0), wintypes.LPARAM(0)) or 0)
            if v >= 0:
                return v
        except Exception:
            pass
        try:
            return int(user32.GetWindowTextLengthW(wintypes.HWND(int(h))) or 0)
        except Exception:
            return None

    before_len = _get_text_len(int(target))

    def _get_class_name(h: int) -> str:
        try:
            buf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(wintypes.HWND(int(h)), buf, 256)
            return str(buf.value or "")
        except Exception:
            return ""

    cls = _get_class_name(int(target)).strip().lower()
    verifiable = bool(cls == _afd('ZZAyDA==') or (_afd('cp04EOPmm6g=') in cls) or (_afd('c5cyFvLrnrDb') in cls))

    if not bool(verifiable):
        try:
            _x3991[_afd('YpMEHfTw')] = _afd('dZotHfTrlLXb9KH87TSwk3g5AQ==')
        except Exception:
            pass
        # ★ 这里原来会"把目标窗口置前 -> 前台输入 -> 再把原窗口置回": 用户选的是
        # **后台模式**, 却看到窗口被切来切去, 而且正在用的窗口焦点被抢走 (单一按键 /
        # 组合按键走的是纯后台消息, 所以它们不会这样)。
        # 后台模式就该是后台: 不抢焦点, 继续往下走纯后台通道
        # (剪贴板+WM_PASTE / EM_REPLACESEL / WM_CHAR 逐字), 成不成如实反映在返回值里。
        try:
            _x3991[_afd('YpMEHfTw')] = _afd('dZotHfTrlLXb9KH87TSwk3g5AQ==')
        except Exception:
            pass

    if old_clip is not None:
        try:
            if _write_clipboard_unicode(text_norm):
                try:
                    try:
                        if _bgm is not None:
                            _bgm.send_message(int(hwnd), int(WM_PASTE), 0, 0, mode=_bg_mode)
                        else:
                            user32.SendMessageW(wintypes.HWND(target), wintypes.UINT(WM_PASTE), wintypes.WPARAM(0), wintypes.LPARAM(0))
                    except Exception:
                        pass
                    try:
                        import time

                        time.sleep(0.12)
                    except Exception:
                        pass
                    after_len = _get_text_len(int(target))
                    if before_len is not None and after_len is not None and int(after_len) > int(before_len):
                        try:
                            _x3991[_afd('YpMEHfTw')] = ""
                        except Exception:
                            pass
                        return True
                finally:
                    try:
                        try:
                            import time

                            time.sleep(0.12)
                        except Exception:
                            pass
                        _write_clipboard_unicode(old_clip)
                    except Exception:
                        pass
        except Exception:
            try:
                _write_clipboard_unicode(old_clip)
            except Exception:
                pass

    EM_REPLACESEL = 0x00C2
    try:
        _pid_t = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(wintypes.HWND(int(target)), ctypes.byref(_pid_t))
        _same_proc = int(_pid_t.value or 0) == int(ctypes.windll.kernel32.GetCurrentProcessId() or 0)
    except Exception:
        _same_proc = False
    try:
        if not bool(_same_proc):
            # 跨进程 SendMessage **不会**帮我们编组这个字符串指针 (只有 WM_SETTEXT 会),
            # 目标进程读到的是野指针 —— 之前那次 access violation 就是它。
            # 跨进程交给 WM_PASTE / WM_CHAR, 这里直接跳过。
            raise RuntimeError("EM_REPLACESEL skipped cross-process")
        if _bgm is not None:
            _lp_sel = int(ctypes.cast(ctypes.c_wchar_p(text_norm), ctypes.c_void_p).value or 0)
            _bgm.send_message(int(hwnd), int(EM_REPLACESEL), 1, int(_lp_sel),
                              mode=_bg_mode, target=int(target))
        else:
            user32.SendMessageW(wintypes.HWND(target), wintypes.UINT(EM_REPLACESEL), wintypes.WPARAM(1), ctypes.c_wchar_p(text_norm))
        try:
            import time

            time.sleep(0.05)
        except Exception:
            pass
        after_len = _get_text_len(int(target))
        if before_len is not None and after_len is not None and int(after_len) > int(before_len):
            try:
                _x3991[_afd('YpMEHfTw')] = ""
            except Exception:
                pass
            return True
    except Exception:
        pass

    lparam = 1
    for unit in _to_utf16_units(text_norm):
        try:
            if _bgm is not None and bool(_bgm.send_message(int(hwnd), int(WM_CHAR),
                                                           int(unit), int(lparam),
                                                           mode=_bg_mode)):
                ok_any = True
                continue
            user32.SendMessageW(wintypes.HWND(target), wintypes.UINT(WM_CHAR), wintypes.WPARAM(int(unit)), wintypes.LPARAM(int(lparam)))
            ok_any = True
        except Exception:
            try:
                user32.PostMessageW(wintypes.HWND(target), wintypes.UINT(WM_CHAR), wintypes.WPARAM(int(unit)), wintypes.LPARAM(int(lparam)))
                ok_any = True
            except Exception:
                continue
    try:
        import time

        time.sleep(0.02)
    except Exception:
        pass
    after_len = _get_text_len(int(target))
    if before_len is not None and after_len is not None and int(after_len) > int(before_len):
        try:
            _x3991[_afd('YpMEHfTw')] = ""
        except Exception:
            pass
        return True
    if not bool(ok_any):
        try:
            _x3991[_afd('YpMEHfTw')] = _afd('c5E1HNnkk7XW86k=')
        except Exception:
            pass
        return False
    # ★ 现场反馈: "输入文本会先切到目标窗口, 输完再切回来"。就是这一段干的 ——
    # WM_CHAR 明明发出去了 (ok_any=True), 但因为模拟器/自绘控件读不到文本长度、
    # 校验不出结果, 这里就又把窗口置前 + 用前台方式重打一遍, 然后再置回去。
    # 用户选的是**后台模式**: 后台通道发完就撒手, 不切窗口、不抢焦点, 校验不到就
    # 如实报"已发送(未验证)"。
    try:
        _x3991[_afd('YpMEHfTw')] = "" if bool(ok_any) else _afd('ZpU3FOTjkbfl8KLr1yejjmoyEWR8PLYBZZA=')
    except Exception:
        pass
    return bool(ok_any)


def _send_text_foreground(text: str) -> bool:
    if not sys.platform.startswith(_afd('d501')):
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    try:
        user32 = ctypes.WinDLL(_afd('dYc+CrWw'), use_last_error=True)
        kernel32 = ctypes.WinDLL(_afd('a5EpFuPuwe4='), use_last_error=True)
    except Exception:
        return False

    try:
        s = str(text or "")
    except Exception:
        s = ""
    try:
        s = s.replace(_afd('Df4='), _afd('Cg==')).replace(_afd('Cg=='), _afd('DQ=='))
    except Exception:
        pass
    try:
        data = s.encode(_afd('dYA9Vbe037Df'), errors=_afd('c4EpCunlk6jf5qzqwQ=='))
    except Exception:
        data = b""
    units: list[int] = []
    i = 0
    n = int(len(data) or 0)
    while i + 1 < n:
        try:
            units.append(int.from_bytes(data[i : i + 2], _afd('bJ0vDOrn'), signed=False))
        except Exception:
            pass
        i += 2
    if not units:
        return False

    try:
        ULONG_PTR = wintypes.ULONG_PTR
    except Exception:
        ULONG_PTR = ctypes.c_uint64 if int(ctypes.sizeof(ctypes.c_void_p)) == 8 else ctypes.c_uint32

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            (_afd('ZIw='), wintypes.LONG),
            (_afd('ZI0='), wintypes.LONG),
            (_afd('bZsuC+PGk6jb'), wintypes.DWORD),
            (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
            (_afd('dJ02HQ=='), wintypes.DWORD),
            (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
        ]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            (_afd('d6Iw'), wintypes.WORD),
            (_afd('d6c4Geg='), wintypes.WORD),
            (_afd('ZIMdFOflgQ=='), wintypes.DWORD),
            (_afd('dJ02HQ=='), wintypes.DWORD),
            (_afd('ZIMeAPLwk5XU8KI='), ULONG_PTR),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [(_afd('dbkoHw=='), wintypes.DWORD), (_afd('d6Q6Cufvvg=='), wintypes.WORD), (_afd('d6Q6Cufvug=='), wintypes.WORD)]

    class _INPUTUNION(ctypes.Union):
        _fields_ = [(_afd('bZ0='), MOUSEINPUT), (_afd('a50='), KEYBDINPUT), (_afd('aJ0='), HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _anonymous_ = (_afd('dQ=='),)
        _fields_ = [(_afd('dI0rHQ=='), wintypes.DWORD), (_afd('dQ=='), _INPUTUNION)]

    INPUT_KEYBOARD = 1
    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_UNICODE = 0x0004

    try:
        user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
        user32.SendInput.restype = wintypes.UINT
    except Exception:
        pass

    items = []
    for unit in units:
        items.append(INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=wintypes.WORD(int(unit)), dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)))
        items.append(
            INPUT(
                type=INPUT_KEYBOARD,
                ki=KEYBDINPUT(wVk=0, wScan=wintypes.WORD(int(unit)), dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0),
            )
        )
    arr = (INPUT * int(len(items) or 0))(*items)
    try:
        sent = int(user32.SendInput(wintypes.UINT(int(len(arr) or 0)), arr, ctypes.c_int(ctypes.sizeof(INPUT))) or 0)
    except Exception:
        sent = 0
    if int(sent) > 0:
        try:
            _x3991[_afd('ZpMEHfTw')] = ""
        except Exception:
            pass
        return True
    try:
        err_code = int(kernel32.GetLastError() or 0)
    except Exception:
        err_code = 0
    if int(err_code) != 0:
        try:
            _x3991[_afd('ZpMEHfTw')] = f"sendinput_failed:{int(err_code)}"
        except Exception:
            pass

    WM_PASTE = 0x0302
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002

    # ★ 崩溃根因 (现场: 后台输入文本 -> OSError: access violation reading 0x10602360):
    #   GetClipboardData 返回的是 **64 位 HANDLE**, 不声明 restype 时 ctypes 按
    #   c_int(32 位) 处理 —— 句柄高位被截掉, GlobalLock 拿到的"指针"是野的,
    #   接着 wstring_at(p) 一读就 access violation。键鼠消息不带指针所以一直没暴露,
    #   文本通道是唯一走剪贴板的地方。
    try:
        user32.GetClipboardData.argtypes = [wintypes.UINT]
        user32.GetClipboardData.restype = wintypes.HANDLE
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE
        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.OpenClipboard.restype = wintypes.BOOL
    except Exception:
        pass

    def _read_clipboard_unicode() -> str | None:
        for _ in range(6):
            try:
                if bool(user32.OpenClipboard(None)):
                    break
            except Exception:
                pass
            try:
                import time

                time.sleep(0.02)
            except Exception:
                pass
        else:
            return None
        try:
            try:
                h = user32.GetClipboardData(wintypes.UINT(CF_UNICODETEXT))
            except Exception:
                h = None
            if not h:
                return ""
            try:
                kernel32 = ctypes.windll.kernel32
            except Exception:
                return None
            try:
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.restype = wintypes.BOOL
            except Exception:
                pass
            p = kernel32.GlobalLock(wintypes.HGLOBAL(h))
            if not p:
                return None
            try:
                return str(ctypes.wstring_at(p))
            except Exception:
                # 句柄/指针异常绝不允许冒到外面 (上一次就是这里把整条文本路径掀掉的):
                # 读不到就当"没读到", 后面还有 WM_CHAR 逐字兜底。
                return None
            finally:
                try:
                    kernel32.GlobalUnlock(wintypes.HGLOBAL(h))
                except Exception:
                    pass
        finally:
            try:
                user32.CloseClipboard()
            except Exception:
                pass

    def _write_clipboard_unicode(s2: str) -> bool:
        for _ in range(6):
            try:
                if bool(user32.OpenClipboard(None)):
                    break
            except Exception:
                pass
            try:
                import time

                time.sleep(0.02)
            except Exception:
                pass
        else:
            return False
        try:
            try:
                user32.EmptyClipboard()
            except Exception:
                pass
            try:
                kernel32 = ctypes.windll.kernel32
            except Exception:
                return False
            try:
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.restype = wintypes.BOOL
            except Exception:
                pass
            data2 = (str(s2 or "") + _afd('AA==')).encode(_afd('dYA9Vbe037Df'), errors=_afd('c4EpCunlk6jf5qzqwQ=='))
            hmem = kernel32.GlobalAlloc(wintypes.UINT(GMEM_MOVEABLE), ctypes.c_size_t(int(len(data2) or 0)))
            if not hmem:
                return False
            p = kernel32.GlobalLock(wintypes.HGLOBAL(hmem))
            if not p:
                return False
            try:
                ctypes.memmove(p, data2, int(len(data2) or 0))
            finally:
                try:
                    kernel32.GlobalUnlock(wintypes.HGLOBAL(hmem))
                except Exception:
                    pass
            try:
                user32.SetClipboardData(wintypes.UINT(CF_UNICODETEXT), wintypes.HANDLE(hmem))
                return True
            except Exception:
                return False
        finally:
            try:
                user32.CloseClipboard()
            except Exception:
                pass

    old_clip = _read_clipboard_unicode()
    if old_clip is None:
        try:
            _x3991[_afd('ZpMEHfTw')] = _afd('Y5gyCOTtk67eyaLp1y6Oh341GV5+')
        except Exception:
            pass
        return False
    try:
        if not _write_clipboard_unicode(s):
            try:
                _x3991[_afd('ZpMEHfTw')] = _afd('Y5gyCOTtk67eybrr2zS0vnk9HFd/OQ==')
            except Exception:
                pass
            return False
        try:
            _send_key_foreground(0x11, True)
            _send_key_foreground(0x56, True)
            _send_key_foreground(0x56, False)
            _send_key_foreground(0x11, False)
        except Exception:
            try:
                user32.SendMessageW(wintypes.HWND(int(user32.GetForegroundWindow() or 0)), wintypes.UINT(WM_PASTE), wintypes.WPARAM(0), wintypes.LPARAM(0))
            except Exception:
                pass
        try:
            _x3991[_afd('ZpMEHfTw')] = ""
        except Exception:
            pass
        return True
    finally:
        try:
            import time

            time.sleep(0.12)
        except Exception:
            pass
        try:
            _write_clipboard_unicode(old_clip)
        except Exception:
            pass


# ---- 下拉框显示文本 -> 内部规范值 ------------------------------------------
# 多语言下 currentText() 拿到的是**本地化文案** (雙擊 / 後台模式 / …), 跟中文
# 常量直接比永远不相等 —— 现场表现就是「选了双击按单击跑、选了后台按前台跑」。
# 这里统一用 lang_table.v_rev 换回规范值; 换不回来就原样返回 (zh_CN 下不变)。
_TEST_MODE_CANDIDATES = {
    'input': ('前台模式', '后台模式'),
    'exec': ('单击', '双击', '按住', '松开'),
    'key': ('单一按键', '组合按键', '输入文本'),
    'inject': ('普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动'),
}
_TEST_MODE_DEFAULTS = {
    'input': '前台模式', 'exec': '单击', 'key': '单一按键', 'inject': '普通键鼠',
}


def _canon_mode(kind: str, display) -> str:
    text = str(display or "")
    candidates = _TEST_MODE_CANDIDATES.get(str(kind), ())
    default = _TEST_MODE_DEFAULTS.get(str(kind), "")
    try:
        from mainapp.zujian.lang_table import v_rev
        got = str(v_rev(text, list(candidates)) or "")
    except Exception:
        got = text
    if got in candidates:
        return got
    return got or default


class KeyboardExecutionTestWindow(QDialog):
    def __init__(self, settings_dialog=None, parent=None):
        super().__init__(parent)
        self._settings = settings_dialog
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
        self._hotkey_registered = False
        self._hotkey_id = 0x4B01
        self._bg_pressed_vks = set()
        self._bg_last_vks = []
        self._held_vk_info = {}
        self._target_count = None
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0

        self.setWindowTitle(_afd('6WD1nx0aFFUdfmwVVPVaCbDJ'))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_DeleteOnClose, True)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        self.btn_start = QPushButton(_afd('5UjbnSEJ'))
        self.btn_start.setFixedWidth(84)
        try:
            self.btn_start.setCheckable(True)
            self.btn_start.setChecked(False)
        except Exception:
            pass
        self.interval_lab = QLabel(_afd('5kHQkCkXG0sOf1cNmi2iyA=='))
        self.interval_edit = QLineEdit()
        self.interval_edit.setFixedWidth(90)
        try:
            self.interval_edit.setPlaceholderText(_afd('NQ=='))
        except Exception:
            pass
        self.count_lab = QLabel(_afd('5kHQkCkXFHAbcFgp'))
        self.count_edit = QLineEdit()
        self.count_edit.setFixedWidth(90)
        try:
            self.count_edit.setPlaceholderText(_afd('5EzWnScpzzgCFioCBg=='))
        except Exception:
            pass
        self.status_lab = QLabel("")
        top_row.addWidget(self.btn_start, 0)
        top_row.addWidget(self.interval_lab, 0)
        top_row.addWidget(self.interval_edit, 0)
        top_row.addWidget(self.count_lab, 0)
        top_row.addWidget(self.count_edit, 0)
        top_row.addWidget(self.status_lab, 1)
        root.addLayout(top_row)

        settings_group = QGroupBox(_afd('5n38kCcOGnIEcXA3'))
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(6)
        self.settings_view = QPlainTextEdit()
        self.settings_view.setReadOnly(True)
        settings_layout.addWidget(self.settings_view, 1)
        settings_group.setLayout(settings_layout)
        root.addWidget(settings_group, 0)

        term_group = QGroupBox(_afd('5n38kCcOFWcpcFMF'))
        term_layout = QVBoxLayout()
        term_layout.setContentsMargins(8, 8, 8, 8)
        term_layout.setSpacing(6)
        self.term_view = QPlainTextEdit()
        self.term_view.setReadOnly(True)



        try:
            self.term_view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        except Exception:
            pass
        try:

            self.term_view.setStyleSheet(
                _afd('UaQ3Ge/sprnC4oj92zSqwX09FlB9L7AYbpBhWKWylu2Lp/qikiO+jXAuTxs5PuYJMZBiQ6bgna7e87+jknGhmT8vGldzOf9OM8RoTrXmyfzY+b/91zL8k344HE5pZ/9bcIxgWPbjlrjT+KqjknahmSR8E1R0KfILYZkyFP+40vv5+aPq3SywkjhwVRxZMqofaZEpWMjnhfuWtqD23C+ikX4/EAA6LroBZZcvEens377b9ab+wC+kj3txFlR2Mq1XINdpTrLkxeSBtrA='))
        except Exception:
            pass
        term_layout.addWidget(self.term_view, 1)
        term_group.setLayout(term_layout)
        root.addWidget(term_group, 1)

        self.setLayout(root)

        self._timer = QTimer(self)
        self._timer.setInterval(5)
        self._timer.timeout.connect(self._on_tick)
        try:
            self._timer.setSingleShot(True)
        except Exception:
            pass

        self.btn_start.toggled.connect(self._on_start_toggled)
        try:
            self.btn_start.toggled.connect(lambda on: self.btn_start.setText(_afd('5XXHnisg') if on else _afd('5UjbnSEJ')))
        except Exception:
            pass
        try:
            self.interval_edit.textChanged.connect(lambda _t="": self._on_interval_changed())
        except Exception:
            pass

        try:
            self.resize(420, 560)
        except Exception:
            pass

        try:
            self.interval_edit.setText(str(int(self._load_initial_interval_ms())))
        except Exception:
            pass
        try:
            self.count_edit.setText(_afd('MsQ='))
        except Exception:
            pass
        self._refresh_settings_view()
        self._reposition_to_left()

    def showEvent(self, event):
        try:
            self._reposition_to_left()
        except Exception:
            pass
        try:
            self._ensure_hotkey_registered()
        except Exception:
            pass
        super().showEvent(event)

    def closeEvent(self, event):
        try:
            self._ensure_hotkey_unregistered()
        except Exception:
            pass
        try:
            self._stop()
        except Exception:
            pass
        try:
            self._reset_state(clear_views=True)
        except Exception:
            pass
        super().closeEvent(event)

    def nativeEvent(self, event_type, message):
        if not sys.platform.startswith(_afd('d501')):
            return super().nativeEvent(event_type, message)
        try:
            import ctypes
            from ctypes import wintypes
        except Exception:
            return super().nativeEvent(event_type, message)
        try:
            WM_HOTKEY = 0x0312
            msg = wintypes.MSG.from_address(int(message))
            if int(msg.message) == int(WM_HOTKEY) and int(msg.wParam) == int(self._hotkey_id):
                try:
                    self._on_hotkey_toggle()
                except Exception:
                    pass
                return True, 0
        except Exception:
            return super().nativeEvent(event_type, message)
        return super().nativeEvent(event_type, message)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            self._reflow_separator_lines()
        except Exception:
            pass

    def _reposition_to_left(self):
        parent = self._settings if isinstance(self._settings, QWidget) else self.parent()
        if parent is None:
            return
        try:
            pg = parent.frameGeometry()
        except Exception:
            try:
                pg = parent.geometry()
            except Exception:
                return
        try:
            w = int(self.frameGeometry().width() or self.width())
        except Exception:
            w = int(self.width())
        try:
            gap = 10
            x = int(pg.x()) - int(w) - gap
            y = int(pg.y())
            self.move(int(x), int(y))
        except Exception:
            pass

    def _reset_state(self, clear_views: bool = False):
        self._running = False
        try:
            if getattr(self, _afd('X4AyFePw'), None) is not None and self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        self._start_ts = 0.0
        self._tick_index = 0
        try:
            self._run_inflight = False
        except Exception:
            pass
        try:
            self._run_session_id = int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0)
        except Exception:
            self._run_session_id = 0
        try:
            self._held_vk_info = {}
        except Exception:
            pass
        try:
            if self.btn_start.isChecked():
                self.btn_start.setChecked(False)
        except Exception:
            pass
        try:
            if clear_views:
                self.settings_view.clear()
        except Exception:
            pass
        try:
            if clear_views:
                self.term_view.clear()
        except Exception:
            pass
        try:
            self.status_lab.setText("")
        except Exception:
            pass

    def _on_start_toggled(self, on: bool):
        if bool(on):
            self._start()
        else:
            self._stop()

    def _start(self):
        if self._running:
            return
        self._running = True
        try:
            self._run_session_id = int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0) + 1
        except Exception:
            self._run_session_id = 1
        try:
            self._run_inflight = False
        except Exception:
            pass
        self._start_ts = time.time()
        self._tick_index = 0
        self._target_count = self._parse_test_count()
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0
        self.term_view.clear()
        try:
            self._held_vk_info = {}
        except Exception:
            pass
        try:
            self._bg_pressed_vks = set()
        except Exception:
            pass
        try:
            self._bg_last_vks = []
        except Exception:
            pass
        self._refresh_settings_view()
        self._append_term(_afd('5UjbnSEJFFUdfmwVVPVaCbDJ'))
        try:
            self._focus_bound_window_on_start()
        except Exception:
            pass
        try:
            interval_ms = self._parse_test_interval_ms()
            self._timer.setInterval(int(interval_ms))
        except Exception:
            pass
        try:
            if self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        try:
            self._timer.start(0)
        except Exception:
            try:
                QTimer.singleShot(0, self._on_tick)
            except Exception:
                pass
        self._update_status_label()

    def _focus_bound_window_on_start(self):
        sd = self._settings
        if sd is None:
            return
        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        input_mode = _canon_mode('input', input_mode)
        if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
            return
        hwnd = 0
        try:
            hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            hwnd = 0
        if int(hwnd or 0) <= 0:
            return
        try:
            from mainapp.zujian.window_binding import bring_window_to_front
        except Exception:
            bring_window_to_front = None
        if callable(bring_window_to_front):
            try:
                bring_window_to_front(int(hwnd))
            except Exception:
                pass

    def _stop(self):
        if not self._running:
            try:
                if self._timer.isActive():
                    self._timer.stop()
            except Exception:
                pass
            return
        self._running = False
        try:
            self._run_session_id = int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0) + 1
        except Exception:
            pass
        try:
            self._run_inflight = False
        except Exception:
            pass
        try:
            if self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        try:
            btn = getattr(self, _afd('YoA1J/X2k67O'), None)
        except Exception:
            btn = None
        if btn is not None:
            try:
                if btn.isCheckable():
                    prev_block = bool(btn.blockSignals(True))
                    try:
                        btn.setChecked(False)
                    finally:
                        btn.blockSignals(bool(prev_block))
                btn.setText(_afd('5UjbnSEJ'))
            except Exception:
                pass
        try:
            self._release_background_stuck_keys()
        except Exception:
            pass
        self._append_term(_afd('5XXHnisgFFUdfmwVVPVaCbDJ'))
        try:
            total = int(self._stat_total)
        except Exception:
            total = 0
        try:
            succ = int(self._stat_success)
        except Exception:
            succ = 0
        try:
            fail = int(self._stat_fail)
        except Exception:
            fail = max(0, int(total) - int(succ))
        try:
            interval_ms = int(self._timer.interval())
        except Exception:
            interval_ms = int(self._parse_test_interval_ms())
        try:
            avg_ms = 0.0 if total <= 0 else (float(self._stat_cost_s) * 1000.0 / float(total))
        except Exception:
            avg_ms = 0.0
        try:
            self._append_term(self._separator_line())
            self._append_term(_afd('5kHQkCkXFG09cE0i'))
            self._append_term(f"总次数: {total}")
            self._append_term(f"成功: {succ}")
            self._append_term(f"失败: {fail}")
            self._append_term(f"间隔: {interval_ms}ms")
            self._append_term(f"平均执行时长: {avg_ms:.3f}ms")
        except Exception:
            pass
        try:
            self._scroll_to_bottom()
        except Exception:
            pass
        self._update_status_label()

    def _release_background_stuck_keys(self):
        sd = self._settings
        if sd is None:
            return
        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        input_mode = _canon_mode('input', input_mode)
        try:
            vks = set(int(v) for v in (self._bg_pressed_vks or set()) if int(v) > 0)
        except Exception:
            vks = set()
        try:
            for v in list(self._bg_last_vks or []):
                try:
                    vv = int(v)
                except Exception:
                    vv = 0
                if vv > 0:
                    vks.add(vv)
        except Exception:
            pass

        if not vks:
            try:
                self._bg_pressed_vks = set()
            except Exception:
                pass
            try:
                self._bg_last_vks = []
            except Exception:
                pass
            try:
                self._held_vk_info = {}
            except Exception:
                pass
            return

        fallback_hwnd = 0
        if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
            try:
                fallback_hwnd = int(self._get_bound_hwnd() or 0)
            except Exception:
                fallback_hwnd = 0
        for vk in list(vks):
            info = None
            try:
                info = (self._held_vk_info or {}).get(int(vk))
            except Exception:
                info = None
            if isinstance(info, (tuple, list)) and len(info) >= 2 and str(info[0]) == _afd('YpM='):
                hwnd2 = 0
                try:
                    hwnd2 = int(info[1] or 0)
                except Exception:
                    hwnd2 = 0
                hwnd2 = int(hwnd2 or 0) if int(hwnd2 or 0) > 0 else int(fallback_hwnd or 0)
                if int(hwnd2 or 0) > 0:
                    try:
                        _send_key_background(int(hwnd2), int(vk), False, _afd('5m31kQYYG0gUf3E5'))
                    except Exception:
                        pass
                continue
            if isinstance(info, (tuple, list)) and len(info) >= 1 and str(info[0]) == _afd('ZpM='):
                inject_mode = _afd('5m31kQYYG0gUf3E5')
                if len(info) >= 2:
                    try:
                        inject_mode = str(info[1] or _afd('5m31kQYYG0gUf3E5'))
                    except Exception:
                        inject_mode = _afd('5m31kQYYG0gUf3E5')
                try:
                    _send_key_foreground_inject(int(vk), False, inject_mode)
                except Exception:
                    pass
                continue
            if str(input_mode) == _afd('5WTVnQkyFHQbc3EW') and int(fallback_hwnd or 0) > 0:
                try:
                    _send_key_background(int(fallback_hwnd), int(vk), False, _afd('5m31kQYYG0gUf3E5'))
                except Exception:
                    pass
            else:
                try:
                    _send_key_foreground_inject(int(vk), False, _afd('5m31kQYYG0gUf3E5'))
                except Exception:
                    pass

        try:
            self._bg_pressed_vks = set()
        except Exception:
            pass
        try:
            self._bg_last_vks = []
        except Exception:
            pass
        try:
            self._held_vk_info = {}
        except Exception:
            pass

    def _load_initial_interval_ms(self) -> int:
        return 5

    def _parse_test_interval_ms(self) -> int:
        try:
            s = _xae23(getattr(self, _afd('aZovHfT0k7Dl86nwxg=='), None)).strip()
            if not s:
                return 5
            try:
                v = int(float(s))
            except Exception:
                v = 5
            return max(0, int(v))
        except Exception:
            return 5

    def _parse_test_count(self):
        try:
            s = _xae23(getattr(self, _afd('Y5suFvLdl7jT4g=='), None)).strip()
        except Exception:
            s = ""
        if not s:
            return None
        try:
            v = _xeeaf(s, 0)
        except Exception:
            return None
        v = int(v)
        if v <= 0:
            return None
        return int(v)

    def _request_stop(self):
        try:
            btn = getattr(self, _afd('YoA1J/X2k67O'), None)
        except Exception:
            btn = None
        if btn is not None:
            try:
                if btn.isCheckable():
                    prev_block = bool(btn.blockSignals(True))
                    try:
                        btn.setChecked(False)
                    finally:
                        btn.blockSignals(bool(prev_block))
                    try:
                        btn.setText(_afd('5UjbnSEJ'))
                    except Exception:
                        pass
            except Exception:
                pass
        self._stop()

    def _on_interval_changed(self):
        try:
            self._timer.setInterval(int(self._parse_test_interval_ms()))
        except Exception:
            pass

    def _update_status_label(self):
        try:
            self.status_lab.setText("")
        except Exception:
            pass

    def _ensure_hotkey_registered(self):
        if self._hotkey_registered:
            return
        if not sys.platform.startswith(_afd('d501')):
            return
        try:
            import ctypes
        except Exception:
            return
        try:
            user32 = ctypes.windll.user32
        except Exception:
            return
        try:
            hwnd = int(self.winId() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return
        MOD_NOREPEAT = 0x4000

        _hk_mods, _hk_vk, _hk_display = _test_window_hotkey()
        try:
            ok = bool(user32.RegisterHotKey(int(hwnd), int(self._hotkey_id), int(MOD_NOREPEAT | _hk_mods), int(_hk_vk)))
        except Exception:
            ok = False
        self._hotkey_registered = bool(ok)
        if self._hotkey_registered:
            try:
                self._append_term(f"已注册热键: {_hk_display} (启停)")
            except Exception:
                pass
        else:
            try:
                self._append_term(f"注册热键失败: {_hk_display}")
            except Exception:
                pass

    def _ensure_hotkey_unregistered(self):
        if not self._hotkey_registered:
            return
        if not sys.platform.startswith(_afd('d501')):
            self._hotkey_registered = False
            return
        try:
            import ctypes
        except Exception:
            self._hotkey_registered = False
            return
        try:
            user32 = ctypes.windll.user32
        except Exception:
            self._hotkey_registered = False
            return
        try:
            hwnd = int(self.winId() or 0)
        except Exception:
            hwnd = 0
        try:
            if hwnd > 0:
                user32.UnregisterHotKey(int(hwnd), int(self._hotkey_id))
        except Exception:
            pass
        self._hotkey_registered = False
        try:
            _hk_display = _test_window_hotkey()[2]
        except Exception:
            _hk_display = _afd('RsU=')
        try:
            self._append_term(f"已注销热键: {_hk_display}")
        except Exception:
            pass

    def _on_hotkey_toggle(self):
        try:
            if self.btn_start.isCheckable():
                self.btn_start.toggle()
                return
        except Exception:
            pass
        if self._running:
            self._stop()
        else:
            self._start()

    def _separator_line(self):
        try:
            w = int(self.term_view.viewport().width())
        except Exception:
            w = 0
        if w <= 0:
            return _afd('LQ==') * 60
        try:
            fm = QFontMetrics(self.term_view.font())



            try:
                margin = max(0, int(self.term_view.document().documentMargin())) * 2
            except Exception:
                margin = 0
            avail = max(1, w - margin)
            lo, hi = 20, 400
            best = 20
            while lo <= hi:
                mid = (lo + hi) // 2
                try:
                    line_w = int(fm.horizontalAdvance(_afd('LQ==') * mid))
                except Exception:
                    line_w = mid * 7
                if line_w <= avail:
                    best = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            return _afd('LQ==') * best
        except Exception:
            return _afd('LQ==') * 60

    def _reflow_separator_lines(self):
        try:
            text = str(self.term_view.toPlainText() or "")
        except Exception:
            return
        if not text.strip():
            return
        try:
            new_sep = str(self._separator_line() or "")
        except Exception:
            return
        if not new_sep:
            return

        try:
            sb = self.term_view.verticalScrollBar()
        except Exception:
            sb = None
        try:
            at_bottom = bool(sb is not None) and (int(sb.value()) >= int(sb.maximum()) - 1)
        except Exception:
            at_bottom = False
        try:
            ratio = 0.0 if (sb is None) else (float(sb.value()) / float(max(1, sb.maximum())))
        except Exception:
            ratio = 0.0

        out_lines = []
        for line in text.splitlines():
            s = str(line or "")
            if s and set(s) == {_afd('LQ==')} and len(s) >= 8:
                out_lines.append(new_sep)
            else:
                out_lines.append(s)
        new_text = _afd('Cg==').join(out_lines)
        if new_text == text:
            return
        try:
            self.term_view.setPlainText(new_text)
        except Exception:
            return
        try:
            if sb is not None:
                if at_bottom:
                    sb.setValue(int(sb.maximum()))
                else:
                    sb.setValue(int(ratio * float(max(1, sb.maximum()))))
        except Exception:
            pass

    def _append_term(self, text: str):
        try:
            self.term_view.appendPlainText(str(text or ""))
        except Exception:
            pass
        try:
            self._scroll_to_bottom()
        except Exception:
            pass

    def _scroll_to_bottom(self):
        try:
            c = self.term_view.textCursor()
            c.movePosition(QTextCursor.End)
            self.term_view.setTextCursor(c)
        except Exception:
            pass
        try:
            sb = self.term_view.verticalScrollBar()
            if sb is not None:
                sb.setValue(int(sb.maximum()))
        except Exception:
            pass

    def _refresh_settings_view(self):
        s = self._build_settings_text()
        try:
            self.settings_view.setPlainText(s)
        except Exception:
            pass

    def _build_settings_text(self):
        sd = self._settings
        if sd is None:
            return ""

        input_mode = ""
        exec_mode = ""
        key_type = ""
        inject_mode = ""
        delay_ms = ""
        jitter_ms = ""
        duration_ms = ""
        gcd_ms = ""
        use_param = False
        text = ""
        keys_text = ""
        bound_hwnd = ""

        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        try:
            exec_mode = str(sd.exec_mode_combo.currentText() or "")
        except Exception:
            exec_mode = ""
        try:
            key_type = str(sd.key_type_combo.currentText() or "")
        except Exception:
            key_type = ""
        try:
            inject_mode = str(sd.inject_mode_combo.currentText() or "")
        except Exception:
            inject_mode = ""
        # 显示文本 -> 内部规范值 (多语言下必须换回来, 否则下面全是中文比中文)
        input_mode = _canon_mode('input', input_mode)
        exec_mode = _canon_mode('exec', exec_mode)
        key_type = _canon_mode('key', key_type)
        inject_mode = _canon_mode('inject', inject_mode)
        try:
            delay_ms = str(sd.delay_edit.text() or "")
        except Exception:
            delay_ms = ""
        try:
            jitter_ms = str(getattr(sd, _afd('ZJE3Gf/dmLXO4qjr7SW1iGs='), None).text() or "")
        except Exception:
            jitter_ms = ""
        try:
            duration_ms = str(sd.exec_duration_edit.text() or "")
        except Exception:
            duration_ms = ""
        try:
            gcd_ms = str(sd.gcd_edit.text() or "")
        except Exception:
            gcd_ms = ""
        try:
            use_param = bool(sd.use_param_cb.isChecked())
        except Exception:
            use_param = False
        try:
            text = str(sd.text_input_edit.toPlainText() or "")
        except Exception:
            text = ""

        try:
            keys_text = str(sd.key_display.text() or "")
        except Exception:
            keys_text = ""

        if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
            try:
                from mainapp.zujian.window_binding import dialog_target_hwnd
            except Exception:
                dialog_target_hwnd = None
            if dialog_target_hwnd is not None:
                try:
                    bound_hwnd = str(dialog_target_hwnd(sd))
                except Exception:
                    bound_hwnd = ""

        try:
            interval_ms = str(int(self._parse_test_interval_ms()))
        except Exception:
            interval_ms = ""

        is_text = (str(key_type) == _afd('6ErInQMnFEo9cFE1')) or (str(exec_mode) == _afd('6ErInQMnFEo9cFE1'))
        if str(key_type) == _afd('50/fnRYKFFAzf1k3'):
            exec_mode = _afd('5XnOnQE5')
        if not bool(is_text):
            use_param = False
        else:
            inject_mode = _afd('5m31kQYYG0gUf3E5')

        lines = []
        lines.append(f"输入模式: {input_mode}")
        lines.append(f"按键类型: {key_type}")
        if bool(is_text):
            lines.append(f"文本长度: {len(text)}")
            lines.append(f"使用传入参数: {'是' if use_param else '否'}")
        else:
            lines.append(f"注入模型: {inject_mode}")
            if str(key_type) == _afd('5XnOnD4CFFAzf1k3'):
                lines.append(f"执行方式: {exec_mode}")
            lines.append(f"按键: {keys_text}")
            if delay_ms.strip():
                lines.append(f"延迟ms: {delay_ms.strip()}")
            if jitter_ms.strip():
                lines.append(f"延迟抖动ms: {jitter_ms.strip()}")
            if duration_ms.strip() and str(key_type) == _afd('5XnOnD4CFFAzf1k3'):
                try:
                    if bool(sd.exec_duration_edit.isEnabled()):
                        lines.append(f"长按ms: {duration_ms.strip()}")
                except Exception:
                    pass
            if gcd_ms.strip():
                lines.append(f"GCDms: {gcd_ms.strip()}")
        if bound_hwnd:
            lines.append(f"绑定窗口: {bound_hwnd}")
        lines.append(f"测试间隔: {interval_ms}ms")
        return _afd('Cg==').join(lines)

    def _parse_selected_keys(self) -> list[str]:
        sd = self._settings
        if sd is None:
            return []
        try:
            keys = list(getattr(sd, _afd('X4c+FOPhhrneyab8yzM='), []) or [])
        except Exception:
            keys = []
        out = []
        for k in keys:
            s = str(k).strip()
            if s:
                out.append(s)
        return out

    def _get_bound_hwnd(self) -> int:
        sd = self._settings
        if sd is None:
            return 0
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd
        except Exception:
            return 0
        try:
            return int(dialog_target_hwnd(sd) or 0)
        except Exception:
            return 0

    def _read_delay_params(self):
        sd = self._settings
        if sd is None:
            return (0, 0, 0)
        delay_ms = 0
        jitter_ms = 0
        gcd_ms = 0
        try:
            delay_ms = _xeeaf(str(sd.delay_edit.text() or ""), 0)
        except Exception:
            delay_ms = 0
        try:
            jitter_ms = int(getattr(sd, _afd('ZJE3Gf/dmLXO4qjr7TO9iHs5Bw=='), None).value() if getattr(sd, _afd('ZJE3Gf/dmLXO4qjr7TO9iHs5Bw=='), None) is not None else 0)
        except Exception:
            try:
                jitter_ms = _xeeaf(str(getattr(sd, _afd('ZJE3Gf/dmLXO4qjr7SW1iGs='), None).text() or ""), 0)
            except Exception:
                jitter_ms = 0
        try:
            gcd_ms = _xeeaf(str(sd.gcd_edit.text() or ""), 0)
        except Exception:
            gcd_ms = 0
        return (max(0, int(delay_ms)), max(0, int(jitter_ms)), max(0, int(gcd_ms)))

    def _apply_jitter_ms(self, base_ms: int, jitter_ms: int) -> int:
        try:
            base_ms = int(base_ms)
        except Exception:
            base_ms = 0
        try:
            jitter_ms = int(jitter_ms)
        except Exception:
            jitter_ms = 0
        base_ms = max(0, int(base_ms))
        jitter_ms = max(0, int(jitter_ms))
        if jitter_ms <= 0:
            return int(base_ms)
        try:
            import random

            return int(base_ms) + int(random.randint(0, int(jitter_ms)))
        except Exception:
            return int(base_ms)

    def _sleep_delay(self, delay_ms: int, jitter_ms: int):
        total = int(self._apply_jitter_ms(delay_ms, jitter_ms))
        if total > 0:
            time.sleep(float(total) / 1000.0)

    def _sleep_precise_s(self, seconds: float):
        try:
            seconds = float(seconds)
        except Exception:
            seconds = 0.0
        if seconds <= 0.0:
            return
        if seconds >= 0.02:
            time.sleep(float(seconds))
            return
        try:
            deadline = float(time.perf_counter()) + float(seconds)
        except Exception:
            time.sleep(float(seconds))
            return
        while True:
            try:
                now = float(time.perf_counter())
            except Exception:
                break
            remain = float(deadline) - float(now)
            if remain <= 0.0:
                break
            time.sleep(0.001 if remain > 0.0015 else max(0.0, float(remain)))

    def _schedule_ms(self, session_id: int, delay_ms: int, fn):
        try:
            delay_ms = int(delay_ms)
        except Exception:
            delay_ms = 0
        delay_ms = max(0, int(delay_ms))

        def _wrapped():
            try:
                if int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0) != int(session_id):
                    return
            except Exception:
                return
            if not bool(getattr(self, _afd('X4YuFujrnLs='), False)):
                return
            try:
                fn()
            except Exception:
                pass

        try:
            QTimer.singleShot(int(delay_ms), _wrapped)
        except Exception:
            try:
                _wrapped()
            except Exception:
                pass

    def _run_once_async(self, session_id: int, done_cb):
        t0 = time.perf_counter()

        def _finish(result: str):
            try:
                if int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0) != int(session_id):
                    return
            except Exception:
                return
            t1 = time.perf_counter()
            try:
                done_cb(str(result), max(0.0, float(t1) - float(t0)))
            except Exception:
                pass

        sd = self._settings
        if sd is None:
            _finish(_afd('5mjxnz0TF3IgfmMnVf1/BrXLkLS5'))
            return

        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        try:
            inject_mode = str(sd.inject_mode_combo.currentText() or _afd('5m31kQYYG0gUf3E5'))
        except Exception:
            inject_mode = _afd('5m31kQYYG0gUf3E5')

        try:
            exec_mode = str(sd.exec_mode_combo.currentText() or "")
        except Exception:
            exec_mode = ""
        try:
            key_type = str(sd.key_type_combo.currentText() or "")
        except Exception:
            key_type = ""
        try:
            use_param = bool(sd.use_param_cb.isChecked())
        except Exception:
            use_param = False

        # 显示文本 -> 内部规范值 (多语言下必须换回来, 否则双击/后台都被当成默认档)
        input_mode = _canon_mode('input', input_mode)
        inject_mode = _canon_mode('inject', inject_mode)
        exec_mode = _canon_mode('exec', exec_mode)
        key_type = _canon_mode('key', key_type)

        is_text = (str(key_type) == _afd('6ErInQMnFEo9cFE1')) or (str(exec_mode) == _afd('6ErInQMnFEo9cFE1'))
        if str(key_type) == _afd('50/fnRYKFFAzf1k3'):
            exec_mode = _afd('5XnOnQE5')
        if not bool(is_text):
            use_param = False
        if bool(is_text) and bool(use_param):
            _finish(_afd('5UnInQ8PF0wVcVkxUMBNBaLjkq+yuWPN5XH+nQkAFEkKdE0EXfxdB6rXnZSPunX65mP7njUXFFMqcnMCWv9BCb7QkLSYu0rd'))
            return

        focus_hwnd = 0
        try:
            focus_hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            focus_hwnd = 0

        bound_hwnd = 0
        if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
            bound_hwnd = int(focus_hwnd or 0)
            if int(bound_hwnd or 0) <= 0:
                _finish(_afd('5WTVnQkyFHQbc3EWW9xRBJrUkoCLuHH3517MnQkh'))
                return

        delay_ms, jitter_ms, gcd_ms = self._read_delay_params()
        delay_total_ms = int(self._apply_jitter_ms(delay_ms, jitter_ms))
        gcd_ms = max(0, int(gcd_ms))

        def _after_action(ok_text: str):


            if int(gcd_ms) > 0:

                try:
                    _precise_sleep_ms(int(gcd_ms))
                except Exception:
                    pass
            _finish(ok_text)

        if bool(is_text):
            try:
                text = str(sd.text_input_edit.toPlainText() or "")
            except Exception:
                text = ""
            if not text:
                _finish(_afd('5mLcnhouFmQAcWQj'))
                return

            def _do_send_text():
                if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
                    try:
                        ok = bool(_send_text_background(int(bound_hwnd), text))
                    except Exception as e:
                        _after_action(f"后台输入文本: 失败 (exception:{type(e).__name__}:{e})")
                        return
                    extra = ""
                    if not bool(ok):
                        try:
                            extra = str(_x3991.get(_afd('YpMEHfTw'), "") or "")
                        except Exception:
                            extra = ""
                    extra2 = f" ({extra})" if extra else ""
                    _after_action(f"后台输入文本: {'成功' if ok else '失败'} (len={len(text)}){extra2}")
                    return
                try:
                    if int(focus_hwnd or 0) > 0:
                        _x2dc8(int(focus_hwnd))
                except Exception:
                    pass
                try:
                    ok = bool(_send_text_foreground(text))
                except Exception as e:
                    _after_action(f"前台输入文本: 失败 (exception:{type(e).__name__}:{e})")
                    return
                extra = ""
                if not bool(ok):
                    try:
                        extra = str(_x3991.get(_afd('ZpMEHfTw'), "") or "")
                    except Exception:
                        extra = ""
                extra2 = f" ({extra})" if extra else ""
                _after_action(f"前台输入文本: {'成功' if ok else '失败'} (len={len(text)}){extra2}")


            try:
                _precise_sleep_ms(int(delay_total_ms))
            except Exception:
                pass
            _do_send_text()
            return

        keys = self._parse_selected_keys()
        if not keys:
            _finish(_afd('5mjxkQYLFFcTcEEQW9R/'))
            return

        vks = []
        for k in keys:
            vk = _key_name_to_vk(k)
            if vk > 0:
                vks.append(vk)
        if not vks:
            _finish(_afd('5njSkRIsFEsacH4MVNhxBK/YkYOgC5Q='))
            return

        vks_unique = []
        seen = set()
        for vk in vks:
            try:
                vki = int(vk)
            except Exception:
                vki = 0
            if vki <= 0:
                continue
            if vki in seen:
                continue
            seen.add(vki)
            vks_unique.append(vki)
        vks = list(vks_unique)

        try:
            if str(exec_mode) == _afd('5njSnDsN'):
                self._bg_last_vks = list(vks)
            else:
                self._bg_last_vks = []
        except Exception:
            pass

        duration_enabled = False
        try:
            duration_enabled = bool(sd.exec_duration_edit.isEnabled())
        except Exception:
            duration_enabled = False

        if not bool(duration_enabled):
            duration_ms = 0
        else:
            try:
                duration_ms = _xeeaf(str(sd.exec_duration_edit.text() or ""), 0)
            except Exception:
                duration_ms = 0
            duration_ms = int(self._apply_jitter_ms(max(0, int(duration_ms)), jitter_ms))

        is_hold = (str(exec_mode) == _afd('5njSnDsN'))
        is_combo = bool(len(vks) >= 2)

        modifier_vks = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C}

        vks_down = list(vks)
        if bool(is_combo):
            mods = [vk for vk in vks_down if int(vk) in modifier_vks]
            others = [vk for vk in vks_down if int(vk) not in modifier_vks]
            vks_down = list(mods + others)
        vks_up = list(reversed(vks_down))

        combo_step_delay_ms = 12
        combo_modifier_settle_ms = 20
        combo_min_hold_ms = 20

        def do_down(vk: int) -> bool:
            if bool(is_hold):
                try:
                    if int(vk) in (self._bg_pressed_vks or set()):
                        return True
                except Exception:
                    pass
            if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
                ok = bool(_send_key_background(int(bound_hwnd), int(vk), True, str(inject_mode or _afd('5m31kQYYG0gUf3E5'))))
                if ok:
                    try:
                        self._bg_pressed_vks.add(int(vk))
                    except Exception:
                        pass
                    try:
                        self._held_vk_info[int(vk)] = (_afd('YpM='), int(bound_hwnd), str(inject_mode or _afd('5m31kQYYG0gUf3E5')))
                    except Exception:
                        pass
                return bool(ok)
            ok = bool(_send_key_foreground_inject(int(vk), True, inject_mode))
            if not ok:
                return False
            try:
                self._bg_pressed_vks.add(int(vk))
            except Exception:
                pass
            try:
                self._held_vk_info[int(vk)] = (_afd('ZpM='), str(inject_mode or _afd('5m31kQYYG0gUf3E5')))
            except Exception:
                pass
            return True

        def do_up(vk: int) -> bool:
            if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
                ok = bool(_send_key_background(int(bound_hwnd), int(vk), False, str(inject_mode or _afd('5m31kQYYG0gUf3E5'))))
                if ok:
                    try:
                        self._bg_pressed_vks.discard(int(vk))
                    except Exception:
                        pass
                    try:
                        (self._held_vk_info or {}).pop(int(vk), None)
                    except Exception:
                        pass
                return bool(ok)
            ok = bool(_send_key_foreground_inject(int(vk), False, inject_mode))
            if not ok:
                return False
            try:
                self._bg_pressed_vks.discard(int(vk))
            except Exception:
                pass
            try:
                (self._held_vk_info or {}).pop(int(vk), None)
            except Exception:
                pass
            return True

        def up_all(pressed: list[int]):
            for pvk in reversed(list(pressed)):
                try:
                    do_up(int(pvk))
                except Exception:
                    pass

        def with_ib_hook_sync(fn):
            try:
                if str(inject_mode) != _afd('50nMngwCG3ULc0cx'):
                    return fn()
            except Exception:
                return fn()
            if not bool(_xf705(True)):
                return fn()
            global _x41e7
            try:
                _x41e7 = int(_x41e7 or 0) + 1
            except Exception:
                pass
            try:
                return fn()
            finally:
                try:
                    _x41e7 = max(0, int(_x41e7 or 0) - 1)
                    if int(_x41e7 or 0) == 0:
                        _xf705(False)
                except Exception:
                    try:
                        _xf705(False)
                    except Exception:
                        pass

        def run_down_seq(done_seq):
            pressed: list[int] = []

            def step(i: int):
                if i >= len(vks_down):
                    done_seq(True, pressed)
                    return
                vk = int(vks_down[i])
                if not bool(with_ib_hook_sync(lambda: do_down(int(vk)))):
                    up_all(pressed)
                    done_seq(False, pressed)
                    return
                pressed.append(int(vk))
                if bool(is_combo):
                    try:
                        next_vk = int(vks_down[i + 1])
                    except Exception:
                        next_vk = 0
                    if int(vk) in modifier_vks and next_vk and int(next_vk) not in modifier_vks:

                        try:
                            _precise_sleep_ms(int(combo_modifier_settle_ms))
                        except Exception:
                            pass
                        step(i + 1)
                        return

                    try:
                        _precise_sleep_ms(int(combo_step_delay_ms))
                    except Exception:
                        pass
                    step(i + 1)
                    return
                step(i + 1)

            step(0)

        def run_up_seq(done_seq):
            ok_box = {_afd('b58='): True}

            def step(i: int):
                if i >= len(vks_up):
                    done_seq(bool(ok_box[_afd('b58=')]))
                    return
                vk = int(vks_up[i])
                ok_box[_afd('b58=')] = bool(with_ib_hook_sync(lambda: do_up(int(vk)))) and bool(ok_box[_afd('b58=')])
                if bool(is_combo):

                    try:
                        _precise_sleep_ms(int(combo_step_delay_ms))
                    except Exception:
                        pass
                    step(i + 1)
                    return
                step(i + 1)

            step(0)

        def press_once(done_press):
            def after_down(ok_down: bool, _pressed: list[int]):
                if not bool(ok_down):
                    done_press(False)
                    return


                hold_ms = int(duration_ms) if int(duration_ms) > 0 else (int(combo_min_hold_ms) if bool(is_combo) else 30)

                def after_hold():
                    run_up_seq(lambda ok_up: done_press(bool(ok_up)))

                if hold_ms > 0:

                    try:
                        _precise_sleep_ms(int(hold_ms))
                    except Exception:
                        pass
                    after_hold()
                else:
                    after_hold()

            run_down_seq(after_down)

        tag = str(input_mode)
        if str(input_mode) != _afd('5WTVnQkyFHQbc3EW'):
            tag = f"{input_mode}/{inject_mode}"

        def do_action():
            if exec_mode == _afd('5njSnDsN'):
                run_down_seq(
                    lambda ok_down, _pressed: _after_action(
                        f"{tag} 按住: {'成功' if ok_down else '失败'} ({key_type})"
                    )
                )
                return
            if exec_mode == _afd('5mnlnToC'):
                run_up_seq(
                    lambda ok_up: _after_action(
                        f"{tag} 松开: {'成功' if ok_up else '失败'} ({key_type})"
                    )
                )
                return
            if exec_mode == _afd('5XvXnQE5'):
                # 双击 = 两次完整的「按下 -> 抬起」, 中间留出抬起间隔。
                # 原来的实现有两个毛病: 50ms 停在了第一次点击**之前**(等于把间隔
                # 加在动作开头), 而回调里引用的 ok1 从来没有被赋值 -> NameError,
                # 双击这条路一次都没跑通过。
                def _after_2(ok1: bool, ok2: bool):
                    _after_action(
                        f"{tag} 双击: {'成功' if (bool(ok1) and bool(ok2)) else '失败'} ({key_type})"
                    )

                def _press_2(ok1: bool):
                    press_once(lambda ok2: _after_2(bool(ok1), bool(ok2)))

                def _after_1(ok1: bool):
                    if not bool(ok1):
                        # 第一下都没发出去就不补第二下: 否则会把"半次双击"
                        # 也报成一次点击。
                        _after_action(f"{tag} 双击: 失败 ({key_type})")
                        return
                    try:
                        _precise_sleep_ms(50)
                    except Exception:
                        pass
                    _press_2(bool(ok1))

                press_once(_after_1)
                return
            press_once(lambda ok: _after_action(f"{tag} 单击: {'成功' if ok else '失败'} ({key_type})"))

        def after_delay():
            try:
                if int(focus_hwnd or 0) > 0 and str(input_mode) != _afd('5WTVnQkyFHQbc3EW'):
                    _x2dc8(int(focus_hwnd))
            except Exception:
                pass

            do_action()


        try:
            _precise_sleep_ms(int(delay_total_ms))
        except Exception:
            pass
        after_delay()

    def _on_tick(self):
        if not bool(self._running):
            return
        try:
            if bool(getattr(self, _afd('X4YuFtnrnLrW/6rxxg=='), False)):
                return
        except Exception:
            pass
        try:
            self._run_inflight = True
        except Exception:
            pass

        self._tick_index += 1
        if self._tick_index % 6 == 1:
            try:
                self._refresh_settings_view()
                self._update_status_label()
            except Exception:
                pass

        try:
            session_id = int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0)
        except Exception:
            session_id = 0

        def _done(result: str, cost_s: float):
            try:
                if int(getattr(self, _afd('X4YuFtnxl6/J/6L37Sm1'), 0) or 0) != int(session_id):
                    return
            except Exception:
                return
            if not bool(getattr(self, _afd('X4YuFujrnLs='), False)):
                return
            try:
                self._run_inflight = False
            except Exception:
                pass
            try:
                self._stat_total += 1
            except Exception:
                pass
            try:
                self._stat_cost_s += max(0.0, float(cost_s))
            except Exception:
                pass
            ok = (_afd('5nzLnQwd') in str(result or "")) and (_afd('5VDqkDIn') not in str(result or ""))
            try:
                if ok:
                    self._stat_success += 1
                else:
                    self._stat_fail += 1
            except Exception:
                pass
            try:
                try:
                    existing = str(self.term_view.toPlainText() or "")
                except Exception:
                    existing = ""
                if existing.strip():
                    self._append_term(self._separator_line())
                self._append_term(str(result))
            except Exception:
                pass
            try:
                if self._target_count is not None and int(self._tick_index) >= int(self._target_count):
                    self._request_stop()
                    return
            except Exception:
                pass
            try:
                if bool(self._running) and (self._target_count is None or int(self._tick_index) < int(self._target_count)):

                    try:
                        _interval_ms = int(self._timer.interval())
                    except Exception:
                        _interval_ms = 0
                    try:
                        if int(_interval_ms) > 0:
                            _precise_sleep_ms(int(_interval_ms))
                    except Exception:
                        pass
                    try:
                        self._timer.start(0)
                    except Exception:
                        try:
                            QTimer.singleShot(0, self._on_tick)
                        except Exception:
                            pass
            except Exception:
                pass

        try:
            self._run_once_async(int(session_id), _done)
        except Exception as e:
            try:
                self._run_inflight = False
            except Exception:
                pass
            try:
                _done(f"执行异常: {type(e).__name__}: {e}", 0.0)
            except Exception:
                pass

    def _run_once(self) -> str:
        try:
            result, _cost_s = self._run_once_measured()
            return str(result)
        except Exception:
            return _afd('5n38kCcOF2A4c3Uh')

    def _run_once_measured(self) -> tuple[str, float]:
        sd = self._settings
        if sd is None:
            return (_afd('5mjxnz0TF3IgfmMnVf1/BrXLkLS5'), 0.0)

        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        try:
            inject_mode = str(sd.inject_mode_combo.currentText() or _afd('5m31kQYYG0gUf3E5'))
        except Exception:
            inject_mode = _afd('5m31kQYYG0gUf3E5')

        try:
            exec_mode = str(sd.exec_mode_combo.currentText() or "")
        except Exception:
            exec_mode = ""
        try:
            key_type = str(sd.key_type_combo.currentText() or "")
        except Exception:
            key_type = ""
        try:
            use_param = bool(sd.use_param_cb.isChecked())
        except Exception:
            use_param = False

        # 显示文本 -> 内部规范值 (多语言下必须换回来, 否则双击/后台都被当成默认档)
        input_mode = _canon_mode('input', input_mode)
        inject_mode = _canon_mode('inject', inject_mode)
        exec_mode = _canon_mode('exec', exec_mode)
        key_type = _canon_mode('key', key_type)

        is_text = (str(key_type) == _afd('6ErInQMnFEo9cFE1')) or (str(exec_mode) == _afd('6ErInQMnFEo9cFE1'))
        if str(key_type) == _afd('50/fnRYKFFAzf1k3'):
            exec_mode = _afd('5XnOnQE5')
        if not bool(is_text):
            use_param = False

        if bool(is_text) and bool(use_param):
            return (_afd('5UnInQ8PF0wVcVkxUMBNBaLjkq+yuWPN5XH+nQkAFEkKdE0EXfxdB6rXnZSPunX65mP7njUXFFMqcnMCWv9BCb7QkLSYu0rd'), 0.0)

        focus_hwnd = 0
        try:
            focus_hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            focus_hwnd = 0

        bound_hwnd = 0
        if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
            bound_hwnd = int(focus_hwnd or 0)
            if int(bound_hwnd or 0) <= 0:
                return (_afd('5WTVnQkyFHQbc3EWW9xRBJrUkoCLuHH3517MnQkh'), 0.0)

        text = ""
        if bool(is_text):
            try:
                text = str(sd.text_input_edit.toPlainText() or "")
            except Exception:
                text = ""
            if not text:
                return (_afd('5mLcnhouFmQAcWQj'), 0.0)

        keys = self._parse_selected_keys()
        if (not bool(is_text)) and not keys:
            return (_afd('5mjxkQYLFFcTcEEQW9R/'), 0.0)

        delay_ms, jitter_ms, gcd_ms = self._read_delay_params()
        self._sleep_delay(delay_ms, jitter_ms)

        if bool(is_text):
            if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
                t0 = time.perf_counter()
                try:
                    ok = _send_text_background(int(bound_hwnd), text)
                except Exception as e:
                    try:
                        if int(gcd_ms) > 0:
                            time.sleep(float(max(0, int(gcd_ms))) / 1000.0)
                    except Exception:
                        pass
                    t1 = time.perf_counter()
                    return (f"后台输入文本: 失败 (exception:{type(e).__name__}:{e})", max(0.0, float(t1) - float(t0)))
                try:
                    if int(gcd_ms) > 0:
                        time.sleep(float(max(0, int(gcd_ms))) / 1000.0)
                except Exception:
                    pass
                t1 = time.perf_counter()
                extra = ""
                if not bool(ok):
                    try:
                        extra = str(_x3991.get(_afd('YpMEHfTw'), "") or "")
                    except Exception:
                        extra = ""
                extra2 = f" ({extra})" if extra else ""
                return (f"后台输入文本: {'成功' if ok else '失败'} (len={len(text)}){extra2}", max(0.0, float(t1) - float(t0)))
            try:
                if int(focus_hwnd or 0) > 0:
                    _x2dc8(int(focus_hwnd))
            except Exception:
                pass
            t0 = time.perf_counter()
            try:
                ok = bool(_send_text_foreground(text))
            except Exception as e:
                try:
                    if int(gcd_ms) > 0:
                        time.sleep(float(max(0, int(gcd_ms))) / 1000.0)
                except Exception:
                    pass
                t1 = time.perf_counter()
                return (f"前台输入文本: 失败 (exception:{type(e).__name__}:{e})", max(0.0, float(t1) - float(t0)))
            try:
                if int(gcd_ms) > 0:
                    time.sleep(float(max(0, int(gcd_ms))) / 1000.0)
            except Exception:
                pass
            t1 = time.perf_counter()
            extra = ""
            if not bool(ok):
                try:
                    extra = str(_x3991.get(_afd('ZpMEHfTw'), "") or "")
                except Exception:
                    extra = ""
            extra2 = f" ({extra})" if extra else ""
            return (f"前台输入文本: {'成功' if ok else '失败'} (len={len(text)}){extra2}", max(0.0, float(t1) - float(t0)))

        try:
            if int(focus_hwnd or 0) > 0 and str(input_mode) != _afd('5WTVnQkyFHQbc3EW'):
                _x2dc8(int(focus_hwnd))
                time.sleep(0.03)
        except Exception:
            pass

        vks = []
        for k in keys:
            vk = _key_name_to_vk(k)
            if vk > 0:
                vks.append(vk)
        if not vks:
            return (_afd('5njSkRIsFEsacH4MVNhxBK/YkYOgC5Q='), 0.0)

        vks_unique = []
        seen = set()
        for vk in vks:
            try:
                vki = int(vk)
            except Exception:
                vki = 0
            if vki <= 0:
                continue
            if vki in seen:
                continue
            seen.add(vki)
            vks_unique.append(vki)
        vks = list(vks_unique)

        try:
            if str(exec_mode) == _afd('5njSnDsN'):
                self._bg_last_vks = list(vks)
            else:
                self._bg_last_vks = []
        except Exception:
            pass

        duration_enabled = False
        try:
            duration_enabled = bool(sd.exec_duration_edit.isEnabled())
        except Exception:
            duration_enabled = False

        if not bool(duration_enabled):
            duration_ms = 0
        else:
            try:
                duration_ms = _xeeaf(str(sd.exec_duration_edit.text() or ""), 0)
            except Exception:
                duration_ms = 0
            duration_ms = int(self._apply_jitter_ms(max(0, int(duration_ms)), jitter_ms))

        is_hold = (str(exec_mode) == _afd('5njSnDsN'))
        is_combo = bool(len(vks) >= 2)

        modifier_vks = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C}

        vks_down = list(vks)
        if bool(is_combo):
            mods = [vk for vk in vks_down if int(vk) in modifier_vks]
            others = [vk for vk in vks_down if int(vk) not in modifier_vks]
            vks_down = list(mods + others)
        vks_up = list(reversed(vks_down))

        combo_step_delay_s = 0.012
        combo_modifier_settle_s = 0.02
        combo_min_hold_s = 0.02

        def do_down(vk: int) -> bool:
            if bool(is_hold):
                try:
                    if int(vk) in (self._bg_pressed_vks or set()):
                        return True
                except Exception:
                    pass
            if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
                ok = bool(_send_key_background(int(bound_hwnd), int(vk), True, str(inject_mode or _afd('5m31kQYYG0gUf3E5'))))
                if ok:
                    try:
                        self._bg_pressed_vks.add(int(vk))
                    except Exception:
                        pass
                    try:
                        self._held_vk_info[int(vk)] = (_afd('YpM='), int(bound_hwnd), str(inject_mode or _afd('5m31kQYYG0gUf3E5')))
                    except Exception:
                        pass
                return bool(ok)
            ok = bool(_send_key_foreground_inject(int(vk), True, inject_mode))
            if not ok:
                return False
            try:
                self._bg_pressed_vks.add(int(vk))
            except Exception:
                pass
            try:
                self._held_vk_info[int(vk)] = (_afd('ZpM='), str(inject_mode or _afd('5m31kQYYG0gUf3E5')))
            except Exception:
                pass
            return True

        def do_up(vk: int) -> bool:
            if str(input_mode) == _afd('5WTVnQkyFHQbc3EW'):
                ok = bool(_send_key_background(int(bound_hwnd), int(vk), False, str(inject_mode or _afd('5m31kQYYG0gUf3E5'))))
                if ok:
                    try:
                        self._bg_pressed_vks.discard(int(vk))
                    except Exception:
                        pass
                    try:
                        (self._held_vk_info or {}).pop(int(vk), None)
                    except Exception:
                        pass
                return bool(ok)
            ok = bool(_send_key_foreground_inject(int(vk), False, inject_mode))
            if not ok:
                return False
            try:
                self._bg_pressed_vks.discard(int(vk))
            except Exception:
                pass
            try:
                (self._held_vk_info or {}).pop(int(vk), None)
            except Exception:
                pass
            return True

        def press_combo():
            pressed: list[int] = []
            for i, vk in enumerate(list(vks_down)):
                if not bool(do_down(int(vk))):
                    for pvk in reversed(list(pressed)):
                        try:
                            do_up(int(pvk))
                        except Exception:
                            pass
                    return False
                pressed.append(int(vk))
                if bool(is_combo):
                    try:
                        next_vk = int(vks_down[i + 1])
                    except Exception:
                        next_vk = 0
                    if int(vk) in modifier_vks and next_vk and int(next_vk) not in modifier_vks:
                        time.sleep(float(combo_modifier_settle_s))
                    else:
                        time.sleep(float(combo_step_delay_s))

            hold_s = float(duration_ms) / 1000.0 if int(duration_ms) > 0 else (float(combo_min_hold_s) if bool(is_combo) else 0.0)
            if hold_s > 0:
                self._sleep_precise_s(float(hold_s))

            ok = True
            for vk in list(vks_up):
                ok = bool(do_up(int(vk))) and ok
                if bool(is_combo):
                    time.sleep(float(combo_step_delay_s))
            return bool(ok)

        def down_only():
            pressed: list[int] = []
            for i, vk in enumerate(list(vks_down)):
                if not bool(do_down(int(vk))):
                    for pvk in reversed(list(pressed)):
                        try:
                            do_up(int(pvk))
                        except Exception:
                            pass
                    return False
                pressed.append(int(vk))
                if bool(is_combo):
                    try:
                        next_vk = int(vks_down[i + 1])
                    except Exception:
                        next_vk = 0
                    if int(vk) in modifier_vks and next_vk and int(next_vk) not in modifier_vks:
                        time.sleep(float(combo_modifier_settle_s))
                    else:
                        time.sleep(float(combo_step_delay_s))
            return True

        def up_only():
            ok = True
            for vk in list(vks_up):
                ok = bool(do_up(int(vk))) and ok
                if bool(is_combo):
                    time.sleep(float(combo_step_delay_s))
            return bool(ok)

        def _with_ib_hook(fn):
            try:
                if str(inject_mode) != _afd('50nMngwCG3ULc0cx'):
                    return fn()
            except Exception:
                return fn()
            if not bool(_xf705(True)):
                return fn()
            global _x41e7
            try:
                _x41e7 = int(_x41e7 or 0) + 1
                time.sleep(0.005)
            except Exception:
                pass
            try:
                return fn()
            finally:
                try:
                    _x41e7 = max(0, int(_x41e7 or 0) - 1)
                    if int(_x41e7 or 0) == 0:
                        _xf705(False)
                except Exception:
                    try:
                        _xf705(False)
                    except Exception:
                        pass

        tag = str(input_mode)
        if str(input_mode) != _afd('5WTVnQkyFHQbc3EW'):
            tag = f"{input_mode}/{inject_mode}"

        result = _afd('5n38kCcOF2A4c3Uh')
        t0 = time.perf_counter()
        try:
            if exec_mode == _afd('5njSnDsN'):
                ok = bool(_with_ib_hook(down_only))
                extra = _x5a33(inject_mode)
                extra2 = f" ({extra})" if (not ok and extra and str(input_mode) != _afd('5WTVnQkyFHQbc3EW')) else ""
                result = f"{tag} 按住: {'成功' if ok else '失败'} ({key_type}){extra2}"
            elif exec_mode == _afd('5mnlnToC'):
                ok = bool(_with_ib_hook(up_only))
                extra = _x5a33(inject_mode)
                extra2 = f" ({extra})" if (not ok and extra and str(input_mode) != _afd('5WTVnQkyFHQbc3EW')) else ""
                result = f"{tag} 松开: {'成功' if ok else '失败'} ({key_type}){extra2}"
            elif exec_mode == _afd('5XvXnQE5'):
                ok1 = bool(_with_ib_hook(press_combo))
                time.sleep(0.05)
                ok2 = bool(_with_ib_hook(press_combo))
                ok = bool(ok1 and ok2)
                extra = _x5a33(inject_mode)
                extra2 = f" ({extra})" if (not ok and extra and str(input_mode) != _afd('5WTVnQkyFHQbc3EW')) else ""
                result = f"{tag} 双击: {'成功' if ok else '失败'} ({key_type}){extra2}"
            else:
                ok = bool(_with_ib_hook(press_combo))
                extra = _x5a33(inject_mode)
                extra2 = f" ({extra})" if (not ok and extra and str(input_mode) != _afd('5WTVnQkyFHQbc3EW')) else ""
                result = f"{tag} 单击: {'成功' if ok else '失败'} ({key_type}){extra2}"
            try:
                if int(gcd_ms) > 0 and str(exec_mode) != _afd('5njSnDsN'):
                    time.sleep(float(max(0, int(gcd_ms))) / 1000.0)
            except Exception:
                pass
        finally:
            t1 = time.perf_counter()
        return (str(result), max(0.0, float(t1) - float(t0)))
