from __future__ import annotations
import base64 as _afb
_afk = b'\t\xea\x9c\xe7\xbd\x98\x8c#\xd9\xf4\xb7C\xe2\xa1\x1f\xe9\xb6I:\x01\x03\xf0\x8c|'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
import os
import queue
import sys
import threading
import time
import weakref
from ctypes import wintypes
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional








_x2a2e = True
_x2603: _afd('fo/9jM/96g2OkdYoscRr') = weakref.WeakSet()

# 「快捷键独占」总开关 (软件设置 → 快捷键, 默认开)。
#
# 现场问题: 软件以**管理员**身份运行时, 低层键盘钩子同样收得到发给高完整性游戏
# 窗口的按键 (非管理员时收不到, 所以低权限下"看不到"这个毛病)。钩子原来无论如
# 何都 return CallNextHookEx —— 于是取色 / 截图 / 框选这些热键在游戏里又触发了
# 一遍同名功能。打开本开关后, 命中**当前生效的热键**时钩子返回 1 (吞掉), 游戏
# 收不到这个键。
#
# 三条铁律 (见 GlobalInputMonitor._ll_key_swallow / _ll_mouse_swallow):
#   * 只吞订阅方声明了 swallow=True 的热键 —— 编辑器快捷键 (Ctrl+C/V/A、Delete、
#     F2、Ctrl+G) 走的是 Qt QAction/QShortcut, 根本不经过这个钩子, 谁也吞不到;
#   * 前台窗口是本进程时一律放行 —— 设置窗口的按键捕获框、Qt 输入不能被吞;
#   * 注入事件 (KeyboardData.flags & 0x10 / MouseData.flags & 0x01) 一律放行 ——
#     那是软件自己回放的按键, 吞掉等于把自动化废掉。
_x_swallow = True


def set_swallow_enabled(enabled: bool) -> None:
    """「快捷键独占」总开关: 关掉 = 回到"只看不吞"的老行为。"""
    global _x_swallow
    _x_swallow = bool(enabled)
    if not _x_swallow:
        for mon in tuple(_x2603):
            try:
                mon._clear_swallow_state()
            except Exception:
                pass


def swallow_enabled() -> bool:
    return _x_swallow


def set_hotkeys_enabled(enabled: bool) -> None:
    
    global _x2a2e
    _x2a2e = bool(enabled)
    if not _x2a2e:
        for mon in tuple(_x2603):
            try:
                with mon._lock:
                    mon._pressed.clear()
                    mon._mouse_down.clear()
                    mon._active.clear()
                # 「已吞下但还没吞 up」的键也要一起清掉, 否则热键关掉以后可能
                # 留下一个永远不再放行的键 (残留吞键)。
                mon._clear_swallow_state()
            except Exception:
                pass


def hotkeys_enabled() -> bool:
    return _x2a2e


_x76cf = {_afd('7F06Dik2'), _afd('7GUvDik2'), _afd('7VIxDik2'), _afd('7GMRAwM/Zbd3'), _afd('7HoSAwM/Zbd3')}

_x21d8 = {
    _afd('7F06Dik2'): _afd('Vob5gck='), _afd('7GUvDik2'): _afd('Vpj1gNXs'), _afd('7VIxDik2'): _afd('Vof1g9n06Q=='),
    _afd('7GMRAwM/Zbd3'): _afd('VpKu'), _afd('7HoSAwM/Zbd3'): _afd('VpKt'),
}

_KEY_ALIASES = {
    _afd('SqXSs+/XwA=='): _afd('Sr7Oqw=='),
    _afd('7F06pOnKwA=='): _afd('Sr7Oqw=='),
    _afd('7GUvpOnKwA=='): _afd('Sr7Oqw=='),
    _afd('RanItfE='): _afd('Sr7Oqw=='),
    _afd('W6nItfE='): _afd('Sr7Oqw=='),
    _afd('7F06tPXRync='): _afd('WqLVoek='),
    _afd('7GUvtPXRync='): _afd('WqLVoek='),
    _afd('RbnUrvvM'): _afd('WqLVoek='),
    _afd('W7nUrvvM'): _afd('WqLVoek='),
    _afd('7F06pvHM'): _afd('SKbI'),
    _afd('7GUvpvHM'): _afd('SKbI'),
    _afd('RavQsw=='): _afd('SKbI'),
    _afd('W6vQsw=='): _afd('SKbI'),
    _afd('7F06sPTW'): _afd('XqPS'),
    _afd('7GUvsPTW'): _afd('XqPS'),
    _afd('Rb3VqQ=='): _afd('XqPS'),
    _afd('W73VqQ=='): _afd('XqPS'),
    _afd('7F06qvjMzQ=='): _afd('XqPS'),
    _afd('7GUvqvjMzQ=='): _afd('XqPS'),
    _afd('RK/Ipg=='): _afd('XqPS'),
    _afd('W6/Isu/W'): _afd('TKTIou8='),
    _afd('TLnfpu3d'): _afd('TLnf'),
    _afd('7kMmAR0k'): _afd('WrrdpPg='),
    _afd('7HECDwA+'): _afd('TKTIou8='),
    _afd('7VIWABM1aYdt'): _afd('XLo='),
    _afd('7VIXABM1aYdt'): _afd('TaXLqQ=='),
    _afd('7F06ABM1aYdt'): _afd('Ra/asw=='),
    _afd('7GUvABM1aYdt'): _afd('W6Pbr+k='),
    _afd('7GI8DiQ8'): _afd('Ta/Qound'),
    _afd('4GocAR0k'): _afd('S6vfrO7IzWCc'),
    _afd('72UOAjg9'): _afd('QKTPou/M'),
    _afd('7VIWDhwt'): _afd('WavboujI'),
    _afd('7VIXDhwt'): _afd('WavbovnX220='),
    _afd('4EwKDhwt'): _afd('QaXRog=='),
    _afd('73Y3Ag0m'): _afd('TKTY'),
    _afd('738sAhAPvA=='): _afd('R7/R1w=='),
    _afd('738sAhAPvQ=='): _afd('R7/R1g=='),
    _afd('738sAhAPvg=='): _afd('R7/R1Q=='),
    _afd('738sAhAPvw=='): _afd('R7/R1A=='),
    _afd('738sAhAPuA=='): _afd('R7/R0w=='),
    _afd('738sAhAPuQ=='): _afd('R7/R0g=='),
    _afd('738sAhAPug=='): _afd('R7/R0Q=='),
    _afd('738sAhAPuw=='): _afd('R7/R0A=='),
    _afd('738sAhAPtA=='): _afd('R7/R3w=='),
    _afd('738sAhAPtQ=='): _afd('R7/R3g=='),
    _afd('R7/Rt/zcvA=='): _afd('R7/R1w=='),
    _afd('R7/Rt/zcvQ=='): _afd('R7/R1g=='),
    _afd('R7/Rt/zcvg=='): _afd('R7/R1Q=='),
    _afd('R7/Rt/zcvw=='): _afd('R7/R1A=='),
    _afd('R7/Rt/zcuA=='): _afd('R7/R0w=='),
    _afd('R7/Rt/zcuQ=='): _afd('R7/R0g=='),
    _afd('R7/Rt/zcug=='): _afd('R7/R0Q=='),
    _afd('R7/Rt/zcuw=='): _afd('R7/R0A=='),
    _afd('R7/Rt/zctA=='): _afd('R7/R3w=='),
    _afd('R7/Rt/zctQ=='): _afd('R7/R3g=='),
    _afd('R9o='): _afd('R7/R1w=='),
    _afd('R9s='): _afd('R7/R1g=='),
    _afd('R9g='): _afd('R7/R1Q=='),
    _afd('R9k='): _afd('R7/R1A=='),
    _afd('R94='): _afd('R7/R0w=='),
    _afd('R98='): _afd('R7/R0g=='),
    _afd('R9w='): _afd('R7/R0Q=='),
    _afd('R90='): _afd('R7/R0A=='),
    _afd('R9I='): _afd('R7/R3w=='),
    _afd('R9M='): _afd('R7/R3g=='),
    _afd('RKPSsu4='): _afd('JA=='),
    _afd('TLvJpvHL'): _afd('NA=='),
    _afd('TLvJpvE='): _afd('NA=='),
    _afd('WabJtA=='): _afd('Ig=='),
    _afd('Ra/as//KzWCSseM='): _afd('Ug=='),
    _afd('W6Pbr+na3mKav/IX'): _afd('VA=='),
    _afd('S6vfrO7UzXCR'): _afd('VQ=='),
    _afd('Wq/Rrv7XwGyX'): _afd('Mg=='),
    _afd('SLrTtOnKw3ORsQ=='): _afd('Lg=='),
    _afd('SqXRqvw='): _afd('JQ=='),
    _afd('Wa/OrvLc'): _afd('Jw=='),
    _afd('WqbdtPU='): _afd('Jg=='),
    _afd('S6vfrOnRz2g='): _afd('aQ=='),
    _afd('XaPQo/g='): _afd('aQ=='),
    _afd('WL/Ts/g='): _afd('Lg=='),
    _afd('Trjdsfg='): _afd('aQ=='),
    _afd('SL4='): _afd('SQ=='),
    _afd('QavPrw=='): _afd('Kg=='),
    _afd('TaXQq/zK'): _afd('LQ=='),
    _afd('Wa/OpPjW2A=='): _afd('LA=='),
    _afd('SqvOouk='): _afd('Vw=='),
    _afd('SKfMou/LzW2d'): _afd('Lw=='),
    _afd('SLnIou/R32g='): _afd('Iw=='),
    _afd('RbrdtfjW'): _afd('IQ=='),
    _afd('W7rdtfjW'): _afd('IA=='),
    _afd('XKTYou/Lz2yLsQ=='): _afd('Vg=='),
    _afd('WL/ZtOnRw20='): _afd('Ng=='),
    _afd('TLLfq/zVzXeQu/k='): _afd('KA=='),
    _afd('WaPMog=='): _afd('dQ=='),
    _afd('SqXQqPM='): _afd('Mw=='),
    _afd('Ra/PtA=='): _afd('NQ=='),
    _afd('TrjZpund3g=='): _afd('Nw=='),
    _afd('S7jdpPjHwGafoA=='): _afd('cg=='),
    _afd('S7jdpPjH3mqevOM='): _afd('dA=='),
    _afd('SqvMtPHXz2g='): _afd('SqvMtA=='),
    _afd('R7/Rq/Lbxw=='): _afd('R7/RuPHXz2g='),
    _afd('WqnOqPHUwGyavw=='): _afd('WqnOqPHU02+Wt/w='),
    _afd('WbjVqek='): _afd('WbjVqenH32CLsfIN'),
    _afd('WbjVqenLz3Gcsfk='): _afd('WbjVqenH32CLsfIN'),
    _afd('WbjItP4='): _afd('WbjVqenH32CLsfIN'),
    _afd('WqTdt+7Qw3c='): _afd('WbjVqenH32CLsfIN'),
    _afd('WavJtPg='): _afd('WavJtPg='),
    _afd('S7jZpvY='): _afd('WavJtPg='),
    _afd('RK/Ssg=='): _afd('SLrM'),
    _afd('SLrMtA=='): _afd('SLrM'),
    _afd('SLrMq/TbzXeQu/k='): _afd('SLrM'),
    # 小键盘加号: 界面上（108 键布局/按键捕获框）叫 Num+, 内部 vk 名是 NUM_ADD。
    # 名字里带 '+', 解析前必须先占位 (见 hotkey_config.parse_hotkey)。
    'NUM+': 'NUM_ADD',
    'NUMADD': 'NUM_ADD',
    'NUM_PLUS': 'NUM_ADD',
}


@dataclass(frozen=True)
class HotkeySpec:
    kind: str
    keys: tuple[str, ...] = ()
    button: str = ""
    # 这个热键命中时要不要把按键从系统级钩子里吞掉 (不给前台游戏) —— 默认 False
    # = 老行为。订阅时还能用 subscribe(..., swallow=...) 单独盖掉 (见 card_hotkeys /
    # ui._apply_master_hotkeys: 只有"设计上要在游戏里按"的热键才声明 True)。
    swallow: bool = False

    @classmethod
    def from_params(cls, params: Mapping[str, Any]) -> _afd('QYXojNjh31O8lw=='):
        hotkey_type = str(params.get(_afd('7HozAjwEa6B0HSPt'), _afd('7F06Dik2')) or _afd('7F06Dik2')).strip()
        if hotkey_type in _x76cf:
            return cls(_afd('ZIXplNg='), (), hotkey_type)
        if hotkey_type not in (_afd('4H4yACYAaa5MHSPt'), _afd('4H4yACYAa5hdESfLCzWx')):
            raise ValueError(f"unsupported hotkey type: {hotkey_type!r}")
        raw = str(params.get(_afd('7HozAjwEaq9QHSPt'), params.get(_afd('72YVDik2'), "")) or "")
        keys = tuple(_normalize_key(part) for part in raw.split(_afd('Ig==')) if str(part).strip())
        if not keys:
            raise ValueError(_afd('Yo/lhdL5/kf5nNg3icRmyd4oSSFtn6wXbJPv'))
        if hotkey_type == _afd('4H4yACYAaa5MHSPt') and len(keys) != 1:
            raise ValueError(_afd('eoPygNH9oUi8jZcrjdV0jM9pSGRyheUObJm8gsX571e1jZcsjMQ/gtMw'))
        return cls(_afd('Yo/lhdL5/kc='), keys, "")


_x1dad: dict[int, str] = {
    0x08: _afd('S6vfrO7IzWCc'),
    0x09: _afd('Xave'),
    0x0C: _afd('SqbZpu8='),
    0x0D: _afd('TKTIou8='),
    0x10: _afd('WqLVoek='),
    0x11: _afd('Sr7Oqw=='),
    0x12: _afd('SKbI'),
    0x13: _afd('WavJtPg='),
    0x14: _afd('SqvMtA=='),
    0x1B: _afd('TLnf'),
    0x20: _afd('WrrdpPg='),
    0x21: _afd('WavboujI'),
    0x22: _afd('WavbovnX220='),
    0x23: _afd('TKTY'),
    0x24: _afd('QaXRog=='),
    0x25: _afd('Ra/asw=='),
    0x26: _afd('XLo='),
    0x27: _afd('W6Pbr+k='),
    0x28: _afd('TaXLqQ=='),
    0x2C: _afd('WbjVqenH32CLsfIN'),
    0x2D: _afd('QKTPou/M'),
    0x2E: _afd('Ta/Qound'),
    0x5B: _afd('Rb3VqQ=='),
    0x5C: _afd('XqPS'),
    0x5D: _afd('SLrM'),
    0x60: _afd('R7/R1w=='),
    0x61: _afd('R7/R1g=='),
    0x62: _afd('R7/R1Q=='),
    0x63: _afd('R7/R1A=='),
    0x64: _afd('R7/R0w=='),
    0x65: _afd('R7/R0g=='),
    0x66: _afd('R7/R0Q=='),
    0x67: _afd('R7/R0A=='),
    0x68: _afd('R7/R3w=='),
    0x69: _afd('R7/R3g=='),
    0x6A: _afd('R7/RuPDNwHeQpPsa'),
    0x6B: _afd('R7/RuPzcyA=='),
    0x6C: _afd('R7/RuO7d3GKLteMMsA=='),
    0x6D: _afd('R7/RuO7NzneLtfQX'),
    0x6E: _afd('R7/RuPndz2qUtfs='),
    0x6F: _afd('R7/RuPnR2mqdsQ=='),
    0x90: _afd('R7/RuPHXz2g='),
    0x91: _afd('WqnOqPHU02+Wt/w='),
    0x70: _afd('T9s='),
    0x71: _afd('T9g='),
    0x72: _afd('T9k='),
    0x73: _afd('T94='),
    0x74: _afd('T98='),
    0x75: _afd('T9w='),
    0x76: _afd('T90='),
    0x77: _afd('T9I='),
    0x78: _afd('T9M='),
    0x79: _afd('T9us'),
    0x7A: _afd('T9ut'),
    0x7B: _afd('T9uu'),
    0x7C: _afd('T9uv'),
    0x7D: _afd('T9uo'),
    0x7E: _afd('T9up'),
    0x7F: _afd('T9uq'),
    0x80: _afd('T9ur'),
    0x81: _afd('T9uk'),
    0x82: _afd('T9ul'),
    0x83: _afd('T9is'),
    0x84: _afd('T9it'),
    0x85: _afd('T9iu'),
    0x86: _afd('T9iv'),
    0x87: _afd('T9io'),
    0xBA: _afd('Mg=='),
    0xBB: _afd('NA=='),
    0xBC: _afd('JQ=='),
    0xBD: _afd('JA=='),
    0xBE: _afd('Jw=='),
    0xBF: _afd('Jg=='),
    0xC0: _afd('aQ=='),
    0xDB: _afd('Ug=='),
    0xDC: _afd('VQ=='),
    0xDD: _afd('VA=='),
    0xDE: _afd('Lg=='),
}

for _vk in range(0x30, 0x3A):
    _x1dad[_vk] = chr(_vk)
for _vk in range(0x41, 0x5B):
    _x1dad[_vk] = chr(_vk)


_VK_FROM_NAME: dict[str, int] = {name: vk for vk, name in _x1dad.items()}












_x72a4 = frozenset({0x0100, 0x0101, 0x0104, 0x0105})
_xba7f = frozenset({
    0x0201, 0x0202,
    0x0204, 0x0205,
    0x0207, 0x0208,
    0x020B, 0x020C,
})

_xb654 = 0x8000 + 0x5151


# ---- 原始鼠标输入 (WM_INPUT) ------------------------------------------------
# 录制「转向幅度」要的是**用户实际推了多少像素**。低层钩子给的
# MSLLHOOKSTRUCT.pt 是**光标屏幕坐标**: 3D 游戏普遍把光标 ClipCursor 到窗口
# 里 / 每帧 SetCursorPos 回中 / 干脆隐藏锁死, 那时光标差分算出来的净值接近 0
# (现场现象: 游戏里转了 90°、鼠标推了上千像素, 大地图上只记到 4px)。
# 原始输入 (WM_INPUT 的 lLastX/lLastY) 是**硬件增量**, 与光标在哪、是否被
# 游戏锁死完全无关 —— 游戏自己吃的也是同一份数据, 所以它才是那个唯一正确的
# 答案。注册用 RIDEV_INPUTSINK, 游戏在前台时照样收得到。
_WM_INPUT = 0x00FF
_RID_INPUT = 0x10000003
_RIDEV_REMOVE = 0x00000001
_RIDEV_INPUTSINK = 0x00000100
_RIM_TYPEMOUSE = 0
_MOUSE_MOVE_ABSOLUTE = 0x01
_HWND_MESSAGE = -3
_RIO_BUF_SIZE = 256


class RawInputDevice(ctypes.Structure):
    _fields_ = [
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
        ("dwFlags", wintypes.DWORD),
        ("hwndTarget", ctypes.c_void_p),
    ]


class RawInputHeader(ctypes.Structure):
    _fields_ = [
        ("dwType", wintypes.DWORD),
        ("dwSize", wintypes.DWORD),
        ("hDevice", ctypes.c_void_p),
        ("wParam", ctypes.c_void_p),
    ]


class RawMouseButtons(ctypes.Union):
    """RAWMOUSE 里那个匿名 union: ULONG ulButtons / (usButtonFlags, usButtonData)。

    必须按 4 字节对齐的 union 写, 否则 lLastX 的偏移会差 4 字节 —— 读出来
    的"位移"其实是 ulRawButtons (恒 0), 现象就是"转了 90° 记到 0px"。
    """
    _fields_ = [
        ("ulButtons", wintypes.ULONG),
        ("pair", ctypes.c_ushort * 2),
    ]


class RawMouse(ctypes.Structure):
    # 偏移必须与 winddk 的 RAWMOUSE 完全一致: 0 / 4 / 8 / 12 / 16 / 20, size 24
    _fields_ = [
        ("usFlags", wintypes.USHORT),
        ("buttons", RawMouseButtons),
        ("ulRawButtons", wintypes.ULONG),
        ("lLastX", wintypes.LONG),
        ("lLastY", wintypes.LONG),
        ("ulExtraInformation", wintypes.ULONG),
    ]


class RawInputMouse(ctypes.Structure):
    """RAWINPUT 的鼠标视图: 头部 + 鼠标联合体 + 余量。

    RAWINPUT 本体是联合体, 鼠标那份在最前面, 直接按这个布局读;
    多留的余量保证 GetRawInputData 的缓冲区够大。
    """
    _fields_ = [
        ("header", RawInputHeader),
        ("mouse", RawMouse),
        ("_pad", ctypes.c_ubyte * 64),
    ]


class GlobalInputMonitor:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._subscriptions: dict[int, tuple[HotkeySpec, Callable[..., Any]]] = {}
        self._next_id = 0
        self._pressed: set[str] = set()
        self._active: set[int] = set()
        self._mouse_down: set[str] = set()
        self._running = False
        self._hook_thread: Optional[threading.Thread] = None
        self._dispatch_thread: Optional[threading.Thread] = None
        self._thread_id = 0
        self._events: _afd('eJ/5kti23Va8gdIYrdFrgNknW21YhPkMZY/HlMnqoAOqgMVvwsNwhtoUZ1w=') = queue.Queue()
        self._keyboard_hook = None
        self._mouse_hook = None
        self._callbacks: tuple[Any, ...] = ()

        # 原始鼠标位移累计 (录制侧记"转向幅度"用)。事件通道只广播按键与鼠标
        # 按键 —— 与其为位移加一种新的订阅类型去动共用的事件元组, 不如在这里
        # 只做一个**拉取式累加器**: 输入线程里累加, 录制侧每帧 take_mouse_dx()
        # 取走并清零。不改事件通道、不改订阅语义。
        #
        # 两条通道:
        #   * 主通道 = WM_INPUT 原始输入 (硬件增量, 光标被游戏锁死也对);
        #   * 兜底   = 低层钩子的光标屏幕坐标差分 (原始输入注册失败时用,
        #     游戏锁光标时会严重偏小 —— 只是为了不至于一个数都记不到)。
        self._raw_motion = False
        self._dx_acc = 0
        self._last_pt: Optional[tuple[int, int]] = None
        self._rio_ready = False
        self._rio_hwnd = 0
        self._rio_buf: Any = None
        self._hook_install_failed_notified = False

        # ---- 「快捷键独占」的吞键状态 --------------------------------------
        # 订阅时声明"这个热键命中就把键吞掉"的 handle 集合 (见 subscribe)。
        self._swallow_specs: dict[int, bool] = {}
        # 下面两个是 **低层钩子线程要读的只读快照**: 每次订阅 / 退订重建一次, 整体
        # 赋值 (GIL 下原子), 钩子回调里不用抢锁 —— 低层钩子的回调必须极快, 抢锁
        # 一旦撞上别人的临界区就会被 Windows 判定超时 (LowLevelHooksTimeout)。
        #   * combos  = ((修饰键集合, 主键), ...) —— 组合键按"主键按下且修饰键都按着"
        #     判定, 光吞修饰键会让你在别的程序里莫名其妙按不出 Ctrl+C;
        #   * buttons = 要吞的鼠标键名。
        self._swallow_combos: tuple[tuple[frozenset, str], ...] = ()
        self._swallow_buttons: frozenset = frozenset()
        # 下面这几个只有**输入线程**写 (清理时别的线程直接 clear, 见 _clear_swallow_state):
        #   * _ll_down        = 钩子自己记的"当前按着的键" (不能借用 _pressed, 那是派发
        #     线程异步更新的, 差一拍就会漏判组合键);
        #   * _ll_swallowed   = 已经吞下 down、还欠一个 up 的键 (有它才能保证 up 一起吞,
        #     否则游戏会收到一个悬空的抬起);
        #   * _ll_swallowed_buttons = 同上, 鼠标版。
        self._ll_down: set[str] = set()
        self._ll_swallowed: set[str] = set()
        self._ll_swallowed_buttons: set[str] = set()
        try:
            _x2603.add(self)
        except Exception:
            pass

    def _rebuild_swallow_locked(self) -> None:
        """按当前订阅重建吞键快照 (调用方必须已经持有 self._lock)。"""
        combos = []
        buttons = set()
        for handle, (spec, _callback) in self._subscriptions.items():
            if not self._swallow_specs.get(handle, False):
                continue
            if getattr(spec, _afd('YoPygw=='), "") == _afd('ZIXplNg='):
                button = str(getattr(spec, 'button', "") or "")
                if button:
                    buttons.add(button)
                continue
            keys = tuple(str(k) for k in (getattr(spec, 'keys', ()) or ()))
            if not keys:
                continue
            # 约定: 组合键的**最后一个是主键**, 前面的是修饰键 —— hotkey_config.
            # parse_hotkey 与 HotkeySpec.from_params 都是这么排的。
            combos.append((frozenset(keys[:-1]), keys[-1]))
        self._swallow_combos = tuple(combos)
        self._swallow_buttons = frozenset(buttons)
        # 订阅没了就别再惦记"已经吞下的键" (脚本停止 / 退订时的清理): 留着一个没有
        # 下文的键名, 下次同一个键再被订阅时会平白多吞一次抬起。
        live = set()
        for mods, main in self._swallow_combos:
            live.add(main)
            live.update(mods)
        self._ll_swallowed.intersection_update(live)
        self._ll_swallowed_buttons.intersection_update(self._swallow_buttons)

    def _clear_swallow_state(self) -> None:
        """热键关闭 / 独占关闭 / monitor.stop() 时的清理: 不留残留吞键。"""
        try:
            with self._lock:
                self._ll_down.clear()
                self._ll_swallowed.clear()
                self._ll_swallowed_buttons.clear()
        except Exception:
            pass

    def set_subscription_swallow(self, handle: Any, enabled: bool) -> bool:
        """事后改某个订阅的"可吞"标记; handle 不存在返回 False。"""
        try:
            key = int(handle)
        except Exception:
            return False
        with self._lock:
            if key not in self._subscriptions:
                return False
            self._swallow_specs[key] = bool(enabled)
            self._rebuild_swallow_locked()
        return True

    def _ll_key_swallow(self, name: str, is_down: bool) -> bool:
        """低层键盘钩子线程: 这个键该不该吞? (纯集合运算, 不抢锁)

        判定顺序即上面的三条铁律: 总开关 → 注入事件 (调用方已经挡掉) →
        "前台是不是自己" → 命中可吞的组合键。
        """
        if is_down:
            self._ll_down.add(name)
            # 按住不放的自动重复: 前面已经吞过 down, 这里继续吞, 否则游戏会收到
            # 一连串没有起头的重复。
            if name in self._ll_swallowed:
                return True
            if not (_x2a2e and _x_swallow):
                return False
            for mods, main in self._swallow_combos:
                if name != main or not mods.issubset(self._ll_down):
                    continue
                if _foreground_is_self():
                    # 软件自己在前台: 一律放行 —— 设置窗口的按键捕获框、画布上的
                    # Qt 快捷键都得能收到这个键。
                    return False
                self._ll_swallowed.add(name)
                return True
            return False
        self._ll_down.discard(name)
        # 吞过 down 的键必须连 up 一起吞 (哪怕中间热键被关了 / 修饰键提前松手),
        # 否则游戏会收到一个悬空的抬起。
        if name in self._ll_swallowed:
            self._ll_swallowed.discard(name)
            return True
        return False

    def _ll_mouse_swallow(self, button: str, is_down: bool) -> bool:
        """低层鼠标钩子线程: 鼠标热键 (启停热键可选左键 / 右键) 的同一套判定。"""
        if is_down:
            if button in self._ll_swallowed_buttons:
                return True
            if not (_x2a2e and _x_swallow):
                return False
            if button not in self._swallow_buttons:
                return False
            if _foreground_is_self():
                return False
            self._ll_swallowed_buttons.add(button)
            return True
        if button in self._ll_swallowed_buttons:
            self._ll_swallowed_buttons.discard(button)
            return True
        return False

    def _mouse_kind_subscribed_locked(self) -> bool:
        if self._raw_motion:
            return True
        for spec, _callback in self._subscriptions.values():
            if getattr(spec, _afd('YoPygw=='), "") == _afd('ZIXplNg='):
                return True
        return False

    def _request_hook_sync(self) -> None:
        






        tid = 0
        for _ in range(100):
            with self._lock:
                tid = int(self._thread_id or 0)
            if tid:
                break
            time.sleep(0.005)
        if not tid:
            return
        try:
            ctypes.windll.user32.PostThreadMessageW(tid, _xb654, 0, 0)
        except Exception:
            pass

    def subscribe(self, spec: HotkeySpec, callback: Callable[..., Any],
                  swallow: Optional[bool] = None) -> int:
        """订阅一个热键。

        swallow: 命中时要不要把按键吞掉 (不给前台程序)。None = 用 spec.swallow,
        默认 False = 老行为 (只看不吞)。只有"设计上就是要在游戏里按"的热键
        (卡片取色/截图热键、总控热键、启停热键) 才该传 True —— 编辑器快捷键走的是
        Qt QAction, 不经过这里。
        """
        if not isinstance(spec, HotkeySpec) or not callable(callback):
            raise TypeError(_afd('ep/+lN7q5UG81MUmk9R2m9M6GklshOcZcLnsgt647U291NQijs1+i9os'))
        if swallow is None:
            swallow = bool(getattr(spec, 'swallow', False))
        with self._lock:
            before = self._mouse_kind_subscribed_locked()
            self._next_id += 1
            handle = self._next_id
            self._subscriptions[handle] = (spec, callback)
            self._swallow_specs[handle] = bool(swallow)
            self._rebuild_swallow_locked()
            after = self._mouse_kind_subscribed_locked()
        if before != after:
            self._request_hook_sync()
        return handle

    def unsubscribe(self, handle: Any) -> bool:
        with self._lock:
            before = self._mouse_kind_subscribed_locked()
            if isinstance(handle, int):
                removed = self._subscriptions.pop(handle, None) is not None
                self._active.discard(handle)
                self._swallow_specs.pop(handle, None)
            else:
                matched = [key for key, value in self._subscriptions.items() if value[1] is handle]
                for key in matched:
                    self._subscriptions.pop(key, None)
                    self._active.discard(key)
                    self._swallow_specs.pop(key, None)
                removed = bool(matched)
            # 退订要连"吞键快照 + 已吞未放行的键"一起收掉: 脚本停止 / 卡片窗口关掉
            # 之后不能再留着任何吞键残留。
            self._rebuild_swallow_locked()
            after = self._mouse_kind_subscribed_locked()
        if before != after:
            self._request_hook_sync()
        return removed

    def start(self) -> None:
        with self._lock:
            if self._running:
                return
            self._running = True
            self._dispatch_thread = threading.Thread(target=self._dispatch_loop, name=_afd('bobzhdz0oUq3hMI3z8V2msYoTmJr'), daemon=True)
            self._dispatch_thread.start()
            if sys.platform == _afd('foPy1I8='):
                self._hook_thread = threading.Thread(target=self._windows_loop, name=_afd('bobzhdz0oUq3hMI3z8lwht0='), daemon=True)
                self._hook_thread.start()

    def stop(self) -> None:
        with self._lock:
            if not self._running:
                return
            self._running = False
            thread_id = self._thread_id
        if thread_id and sys.platform == _afd('foPy1I8='):
            try:
                ctypes.windll.user32.PostThreadMessageW(thread_id, 0x0012, 0, 0)
            except Exception:
                pass
        try:
            self._events.put_nowait(None)
        except Exception:
            pass
        hook_thread = self._hook_thread
        dispatch_thread = self._dispatch_thread
        if hook_thread is not None and hook_thread is not threading.current_thread():
            hook_thread.join(timeout=1.0)
        if dispatch_thread is not None and dispatch_thread is not threading.current_thread():
            dispatch_thread.join(timeout=1.0)
        with self._lock:
            self._pressed.clear()
            self._active.clear()
            self._mouse_down.clear()
            self._swallow_specs.clear()
            self._swallow_combos = ()
            self._swallow_buttons = frozenset()
            self._ll_down.clear()
            self._ll_swallowed.clear()
            self._ll_swallowed_buttons.clear()
            self._thread_id = 0
            self._hook_thread = None
            self._dispatch_thread = None
            self._hook_install_failed_notified = False
        try:
            _x2603.discard(self)
        except Exception:
            pass

    def set_raw_motion(self, enabled: bool) -> None:
        """打开/关闭原始鼠标位移累计 (录制转向幅度时打开)。

        打开后即使没有任何鼠标按键订阅, 也会装上鼠标钩子 / 收原始输入。
        """
        self._raw_motion = bool(enabled)
        if not self._raw_motion:
            self._dx_acc = 0
            self._last_pt = None
        else:
            # 开录这一刻把两边的基准都清干净, 否则第一帧会把"开始录制之前"
            # 的位移算进第一个标记。
            self._dx_acc = 0
            self._last_pt = None
        self._request_hook_sync()

    def take_mouse_dx(self) -> int:
        """取走自上次调用以来累计的鼠标水平位移 (px), 并清零。

        无锁: 只有 GIL 下的整型读写, 输入线程必须保持极快, 不能在这里抢锁。
        最坏情况是丢一帧的位移, 对"转向幅度"的统计没有影响。
        """
        d = int(self._dx_acc)
        self._dx_acc = 0
        return d

    def motion_source(self) -> str:
        """当前转向位移的来源: "raw" 原始输入 / "cursor" 光标兜底 / "off"。"""
        if not self._raw_motion:
            return "off"
        return "raw" if self._rio_ready else "cursor"

    def _on_raw_input(self, lparam: Any) -> None:
        """WM_INPUT -> 累加原始鼠标水平增量 (lLastX)。

        这是**硬件增量**: 游戏把光标锁死/裁剪/每帧回中都不影响它, 而低层钩子
        的光标坐标差分在那些情况下会算成 ~0 (现场"转 90° 只记到 4px")。
        """
        if not self._raw_motion or self._rio_buf is None:
            return
        try:
            user32 = ctypes.windll.user32
            size = wintypes.UINT(_RIO_BUF_SIZE)
            ret = int(user32.GetRawInputData(
                ctypes.c_void_p(int(lparam)), _RID_INPUT, self._rio_buf,
                ctypes.byref(size), ctypes.sizeof(RawInputHeader)))
            if ret <= 0:
                return
            header = ctypes.cast(self._rio_buf,
                                 ctypes.POINTER(RawInputHeader)).contents
            if int(header.dwType) != _RIM_TYPEMOUSE:
                return
            mouse = ctypes.cast(self._rio_buf,
                                ctypes.POINTER(RawInputMouse)).contents.mouse
            if int(mouse.usFlags) & _MOUSE_MOVE_ABSOLUTE:
                # 绝对坐标设备 (数位板 / 某些远程桌面): 增量无意义, 不累加。
                return
            d = int(mouse.lLastX)
            if d:
                self._dx_acc += d
        except Exception:
            pass

    def feed_key_for_test(self, key: Any, is_down: bool, injected: bool = False) -> None:
        if injected:
            return
        self._process_key(_normalize_key(key), bool(is_down))

    def feed_mouse_for_test(self, button: Any, is_down: bool, injected: bool = False) -> None:
        if injected:
            return
        name = _xb229(button)
        if name:
            self._broadcast_mouse(name, bool(is_down))

    def _dispatch_loop(self) -> None:
        while True:
            item = self._events.get()
            if item is None:
                return
            kind, value, is_down = item
            if kind == _afd('VrX0iNLz00q3h8Mijs1Aj9cgVmRnr9M='):
                self._notify_hook_install_failed()
                continue
            if kind == _afd('Yo/l'):
                self._process_key(value, is_down)
            else:
                self._broadcast_mouse(value, is_down)

    def _notify_hook_install_failed(self) -> None:
        with self._lock:
            if self._hook_install_failed_notified:
                return
            self._hook_install_failed_notified = True
            callbacks = tuple(self._subscriptions.values())
        for _spec, callback in callbacks:
            self._invoke(callback, _afd('YYXzjOLx4lCtldsvvcd+gNosXg=='), _spec)

    def _process_key(self, key: str, is_down: bool) -> None:
        if not _x2a2e:
            return
        with self._lock:
            repeated = is_down and key in self._pressed
            if is_down:
                self._pressed.add(key)
            else:
                self._pressed.discard(key)
            subscriptions = tuple(self._subscriptions.items())
            pressed = set(self._pressed)
        if repeated:
            return
        for handle, (spec, callback) in subscriptions:
            if spec.kind != _afd('Yo/lhdL5/kc=') or key not in spec.keys:
                continue
            required = set(spec.keys)
            with self._lock:
                active = handle in self._active
            if is_down and required.issubset(pressed) and not active:
                with self._lock:
                    self._active.add(handle)
                self._invoke(callback, _afd('bYXriQ=='), spec)
            elif not is_down and active:
                with self._lock:
                    self._active.discard(handle)
                self._invoke(callback, _afd('fJo='), spec)

    def _broadcast_mouse(self, button: str, is_down: bool) -> None:
        if not _x2a2e:
            return
        with self._lock:
            if is_down and button in self._mouse_down:
                return
            if is_down:
                self._mouse_down.add(button)
            else:
                self._mouse_down.discard(button)
            subscriptions = tuple(self._subscriptions.values())
        for spec, callback in subscriptions:
            if spec.kind == _afd('ZIXplNg=') and spec.button == button:
                self._invoke(callback, _afd('bYXriQ==') if is_down else _afd('fJo='), spec)

    def _invoke(self, callback: Callable[..., Any], edge: str, spec: HotkeySpec) -> None:
        seen_type_error = False
        try:
            callback(edge, spec)
            return
        except TypeError:
            seen_type_error = True
        except Exception:
            return
        if seen_type_error:
            try:
                callback(edge)
            except Exception:
                pass

    def _setup_raw_input(self) -> bool:
        """注册原始鼠标输入 (WM_INPUT), 返回是否成功。

        必须由**跑消息循环的那条线程**调用: 消息专用窗口 + RIDEV_INPUTSINK,
        游戏在前台时照样把鼠标增量投递到这条线程的队列里。
        """
        try:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            user32.GetRawInputData.restype = wintypes.UINT
            hinstance = kernel32.GetModuleHandleW(None)
            hwnd = user32.CreateWindowExW(
                0, "STATIC", "dsh_raw_motion", 0, 0, 0, 0, 0,
                ctypes.c_void_p(_HWND_MESSAGE), None, hinstance, None)
            if not hwnd:
                return False
            rid = RawInputDevice()
            rid.usUsagePage = 0x01
            rid.usUsage = 0x02
            rid.dwFlags = _RIDEV_INPUTSINK
            rid.hwndTarget = ctypes.c_void_p(int(hwnd))
            if not user32.RegisterRawInputDevices(
                    ctypes.byref(rid), 1, ctypes.sizeof(RawInputDevice)):
                try:
                    user32.DestroyWindow(ctypes.c_void_p(int(hwnd)))
                except Exception:
                    pass
                return False
            self._rio_hwnd = int(hwnd)
            self._rio_buf = ctypes.create_string_buffer(_RIO_BUF_SIZE)
            self._rio_ready = True
            return True
        except Exception:
            self._rio_hwnd = 0
            self._rio_buf = None
            self._rio_ready = False
            return False

    def _teardown_raw_input(self) -> None:
        try:
            user32 = ctypes.windll.user32
            if self._rio_hwnd:
                rid = RawInputDevice()
                rid.usUsagePage = 0x01
                rid.usUsage = 0x02
                rid.dwFlags = _RIDEV_REMOVE
                try:
                    user32.RegisterRawInputDevices(
                        ctypes.byref(rid), 1, ctypes.sizeof(RawInputDevice))
                except Exception:
                    pass
                try:
                    user32.DestroyWindow(ctypes.c_void_p(int(self._rio_hwnd)))
                except Exception:
                    pass
        except Exception:
            pass
        self._rio_hwnd = 0
        self._rio_buf = None
        self._rio_ready = False

    def _windows_loop(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = int(kernel32.GetCurrentThreadId())
        # 原始输入寄存器要一个窗口当 hwndTarget, 而这条线程本来就有消息循环,
        # 顺手建一个消息专用窗口即可, 不为它多开线程。
        self._setup_raw_input()
        low_level_proc = ctypes.WINFUNCTYPE(ctypes.c_longlong, ctypes.c_int, wintypes.WPARAM, ctypes.c_void_p)
        call_next = user32.CallNextHookEx
        call_next.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, ctypes.c_void_p]
        call_next.restype = ctypes.c_longlong

        class KeyboardData(ctypes.Structure):
            _fields_ = [
                (_afd('f4HfiNn9'), wintypes.DWORD),
                (_afd('eon9if736EY='), wintypes.DWORD),
                (_afd('b4b9gM4='), wintypes.DWORD),
                (_afd('fYPxgg=='), wintypes.DWORD),
                (_afd('bJLoldw='), ctypes.c_void_p),
            ]

        class MouseData(ctypes.Structure):
            _fields_ = [
                (_afd('eZ4='), wintypes.POINT),
                (_afd('ZIXplNjc7Ve4'), wintypes.DWORD),
                (_afd('b4b9gM4='), wintypes.DWORD),
                (_afd('fYPxgg=='), wintypes.DWORD),
                (_afd('bJLoldw='), ctypes.c_void_p),
            ]

        def keyboard_proc(code: int, wparam: int, lparam: int) -> int:
            swallow = False
            if code >= 0 and wparam in _x72a4:
                data = ctypes.cast(lparam, ctypes.POINTER(KeyboardData)).contents
                # 注入事件 (低层钩子标志 0x10) **绝不能吞**: 那是软件自己回放的按键,
                # 吞掉等于把自动化整个废掉。
                if not data.flags & 0x10:
                    is_down = wparam in (0x0100, 0x0104)
                    # 「快捷键独占」: 命中当前生效的热键就把这个键吞掉 (down 与对应的
                    # up 一起吞, 见 _ll_key_swallow), 否则钩子能收到键、前台游戏也照
                    # 样收到一遍 —— 现场就是"按 F12 取色的同时游戏里 F12 也触发了"。
                    # 事件先入队, 所以软件自己的回调完全不受吞键影响。
                    try:
                        swallow = bool(self._ll_key_swallow(vk_name(int(data.vkCode)), is_down))
                    except Exception:
                        swallow = False
                    if is_down:
                        try:
                            self._events.put_nowait((_afd('Yo/l'), vk_name(int(data.vkCode)), True))
                        except Exception:
                            pass
                    else:
                        try:
                            self._events.put_nowait((_afd('Yo/l'), vk_name(int(data.vkCode)), False))
                        except Exception:
                            pass
            if swallow:
                # 返回 1 = 不再往后传递, 前台程序收不到这个键。
                return 1
            return call_next(None, code, wparam, lparam)

        def mouse_proc(code: int, wparam: int, lparam: int) -> int:
            if code >= 0:
                data = ctypes.cast(lparam, ctypes.POINTER(MouseData)).contents
                # 注入事件 (低层钩子标志 0x01) 一律不计: 那是回放自己发出的,
                # 录制时统计进去等于把回放的位移当成用户操作。
                # 只有原始输入没装上时才走这条光标差分兜底通道 —— 它在
                # 「游戏锁死光标」时读出来接近 0, 正是转向幅度记不准的根因。
                if self._raw_motion and not self._rio_ready \
                        and not data.flags & 0x01:
                    _pt = (int(data.pt.x), int(data.pt.y))
                    _last = self._last_pt
                    self._last_pt = _pt
                    if _last is not None:
                        _d = _pt[0] - _last[0]
                        if _d:
                            self._dx_acc += _d
                swallow = False
                if wparam in _xba7f and not data.flags & 0x01:
                    decoded = _xe67e(int(wparam), int(data.mouseData))
                    if decoded is not None:
                        # 鼠标热键 (启停热键可以选左键 / 右键) 按**同一套原则**处理:
                        # 声明了可吞就吞掉; 但注入的回放点击 (flags & 0x01) 走不进
                        # 这里, 所以脚本自己发出去的那一下永远照常生效。
                        try:
                            swallow = bool(self._ll_mouse_swallow(decoded[0], decoded[1]))
                        except Exception:
                            swallow = False
                        try:
                            self._events.put_nowait((_afd('ZIXplNg='), decoded[0], decoded[1]))
                        except Exception:
                            pass
                if swallow:
                    return 1
            return call_next(None, code, wparam, lparam)

        keyboard_callback = low_level_proc(keyboard_proc)
        mouse_callback = low_level_proc(mouse_proc)
        self._callbacks = (keyboard_callback, mouse_callback)
        module_handle = None
        self._keyboard_hook = user32.SetWindowsHookExW(13, keyboard_callback, module_handle, 0)

        def _sync_mouse_hook() -> None:






            with self._lock:
                want = self._mouse_kind_subscribed_locked()
            try:
                if want and not self._mouse_hook:
                    h = user32.SetWindowsHookExW(14, mouse_callback, module_handle, 0)
                    if h:
                        self._mouse_hook = h
                elif not want and self._mouse_hook:
                    try:
                        user32.UnhookWindowsHookEx(self._mouse_hook)
                    except Exception:
                        pass
                    self._mouse_hook = None
            except Exception:
                pass

        _sync_mouse_hook()
        with self._lock:
            mouse_wanted = self._mouse_kind_subscribed_locked()
        if not self._keyboard_hook or (mouse_wanted and not self._mouse_hook):
            try:
                self._events.put_nowait((_afd('VrX0iNLz00q3h8Mijs1Aj9cgVmRnr9M='), "", False))
            except Exception:
                pass
        message = wintypes.MSG()
        try:
            while self._running and user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                if message.message == _WM_INPUT:
                    # 原始鼠标增量: 就地读走 (读的是消息里的 lParam 句柄),
                    # 读完交给 DefWindowProc 释放那份 RAWINPUT 缓冲区。
                    self._on_raw_input(message.lParam)
                    try:
                        user32.DefWindowProcW(message.hWnd, _WM_INPUT,
                                              message.wParam, message.lParam)
                    except Exception:
                        pass
                    continue
                if message.message == _xb654:
                    _sync_mouse_hook()
                    continue
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
        finally:
            self._teardown_raw_input()
            if self._keyboard_hook:
                try:
                    user32.UnhookWindowsHookEx(self._keyboard_hook)
                except Exception:
                    pass
            if self._mouse_hook:
                try:
                    user32.UnhookWindowsHookEx(self._mouse_hook)
                except Exception:
                    pass
            self._keyboard_hook = None
            self._mouse_hook = None
            self._callbacks = ()


def _normalize_key(value: Any) -> str:
    key = str(value or "").strip().upper()
    if not key:
        return ""
    return _KEY_ALIASES.get(key, key)


def _xb229(value: Any) -> str:
    text = str(value or "").strip()

    mapping = {_afd('ZY/6kw=='): _afd('7F06Dik2'), _afd('e4P7j8k='): _afd('7GUvDik2'), _afd('ZIP4g9H9'): _afd('7VIxDik2'), _afd('cdg='): _afd('7GMRAwM/Zbd3'), _afd('cds='): _afd('7HoSAwM/Zbd3')}
    result = mapping.get(text.lower(), text)
    return result if result in _x76cf else ""


def vk_name(vk: int) -> str:
    name = _x1dad.get(int(vk))
    if name:
        return name
    return f"VK_{int(vk) & 0xFF:02X}"


def name_to_vk(name: str) -> int:
    upper = str(name or "").strip().upper()
    if not upper:
        return 0
    direct = _VK_FROM_NAME.get(upper)
    if direct is not None:
        return int(direct)
    aliased = _KEY_ALIASES.get(upper, upper)
    return int(_VK_FROM_NAME.get(aliased, 0) or 0)


def _xb530(vk: int) -> str:
    return vk_name(vk)


def _xe67e(message: int, data: int) -> Optional[tuple[str, bool]]:
    basic = {
        0x0201: (_afd('7F06Dik2'), True),
        0x0202: (_afd('7F06Dik2'), False),
        0x0204: (_afd('7GUvDik2'), True),
        0x0205: (_afd('7GUvDik2'), False),
        0x0207: (_afd('7VIxDik2'), True),
        0x0208: (_afd('7VIxDik2'), False),
    }
    if message in basic:
        return basic[message]
    if message in (0x020B, 0x020C):


        button = _afd('7GMRAwM/Zbd3') if (data >> 16) & 0xFFFF == 2 else _afd('7HoSAwM/Zbd3')
        return button, message == 0x020B
    return None












def is_process_elevated() -> bool:
    



    if not sys.platform.startswith(_afd('foPy')):
        return False
    try:
        from ctypes import wintypes as _wt
        kernel32 = ctypes.WinDLL(_afd('Yo/uidj0vxE='), use_last_error=True)
        advapi32 = ctypes.WinDLL(_afd('aI7qhs3xvxE='), use_last_error=True)
        TOKEN_QUERY = 0x0008
        TokenElevation = 20

        class _TOKEN_ELEVATION(ctypes.Structure):
            _fields_ = [(_afd('XYX3gtPR/2a1kcEilsR7'), _wt.DWORD)]

        h_token = _wt.HANDLE()
        if not kernel32.OpenProcessToken(
                kernel32.GetCurrentProcess(), TOKEN_QUERY, ctypes.byref(h_token)):
            return False
        try:
            te = _TOKEN_ELEVATION()
            size = ctypes.c_ulong(ctypes.sizeof(te))
            ok = advapi32.GetTokenInformation(
                h_token, TokenElevation, ctypes.byref(te), size, ctypes.byref(size))
            return bool(ok) and bool(te.TokenIsElevated)
        finally:
            try:
                kernel32.CloseHandle(h_token)
            except Exception:
                pass
    except Exception:
        return False


def get_foreground_hwnd() -> int:
    
    if not sys.platform.startswith(_afd('foPy')):
        return 0
    try:
        return int(ctypes.windll.user32.GetForegroundWindow() or 0)
    except Exception:
        return 0


def foreground_is_self() -> bool:
    """前台窗口是不是**本进程**的窗口? (吞键时的"自己人放行"判定)

    现场要的: 软件以管理员身份运行时钩子能收到所有按键, 但设置窗口里的「按键
    捕获框」、画布上的 Qt 快捷键用的还是同一批键 —— 自己在前台时把键吞了, 这些
    就全按不动了。所以前台属于本进程 (GetForegroundWindow + GetWindowThreadProcessId
    与 os.getpid() 比) 时一律放行。

    拿不到前台窗口 (hwnd = 0, 例如切到安全桌面) 算"说不准", 同样放行 —— 宁可
    少吞一次, 也不能在没有依据的时候把用户的按键拿走。
    """
    if not sys.platform.startswith(_afd('foPy')):
        return True
    try:
        user32 = ctypes.windll.user32
        hwnd = int(user32.GetForegroundWindow() or 0)
        if not hwnd:
            return True
        pid = wintypes.DWORD()
        if not user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid)):
            return True
        return int(pid.value or 0) == int(os.getpid())
    except Exception:
        return True


# 内部别名: 低层钩子回调在热路径上, 名字短一点 (也是模块内私有约定)。
_foreground_is_self = foreground_is_self


def is_window_elevated(hwnd: int) -> bool:
    
    if not sys.platform.startswith(_afd('foPy')):
        return False
    try:
        from ctypes import wintypes as _wt
        user32 = ctypes.windll.user32
        kernel32 = ctypes.WinDLL(_afd('Yo/uidj0vxE='), use_last_error=True)
        advapi32 = ctypes.WinDLL(_afd('aI7qhs3xvxE='), use_last_error=True)
        pid = _wt.DWORD()
        if not user32.GetWindowThreadProcessId(
                _wt.HWND(int(hwnd or 0)), ctypes.byref(pid)):
            return False
        if not int(pid.value or 0):
            return False
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        h_proc = kernel32.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not h_proc:
            return False
        try:
            TOKEN_QUERY = 0x0008
            TokenElevation = 20
            h_token = _wt.HANDLE()
            if not kernel32.OpenProcessToken(
                    h_proc, TOKEN_QUERY, ctypes.byref(h_token)):
                return False
            try:
                class _TOKEN_ELEVATION(ctypes.Structure):
                    _fields_ = [(_afd('XYX3gtPR/2a1kcEilsR7'), _wt.DWORD)]
                te = _TOKEN_ELEVATION()
                size = ctypes.c_ulong(ctypes.sizeof(te))
                ok = advapi32.GetTokenInformation(
                    h_token, TokenElevation, ctypes.byref(te), size, ctypes.byref(size))
                return bool(ok) and bool(te.TokenIsElevated)
            finally:
                try:
                    kernel32.CloseHandle(h_token)
                except Exception:
                    pass
        finally:
            try:
                kernel32.CloseHandle(h_proc)
            except Exception:
                pass
    except Exception:
        return False