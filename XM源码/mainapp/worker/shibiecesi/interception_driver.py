import base64 as _afb
_afk = b'\xff\xfb\xea,N\t\xe8\xd2~t\xdc\xee\x035{Vd\xde\xdb\x0bY\xf6Q\xc9'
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
import ctypes
import threading
import time
import atexit as _atexit


_x6057 = threading.Lock()
_x5c2c = {
    _afd('m5eG'): None,
    _afd('nI+S'): None,
    _afd('kJA='): None,
    _afd('momY'): "",
    _afd('lJmOcydt'): 1,
    _afd('kpSfXytWgbY='): 11,
    _afd('m5eGcz5onLo='): "",
    _afd('j4mPXz1sjI0VEaWd'): set(),
    _afd('j4mPXz1sjI0cAaiabFsI'): set(),
}


def _x8b88() -> str:


    try:
        from mainapp.zujian.driver_setup import locate_lib_root
        lib = locate_lib_root()
    except Exception:
        try:
            here = os.path.abspath(os.path.dirname(__file__))
            lib = os.path.join(os.path.abspath(os.path.join(here, _afd('0dU='), _afd('0dU='))), _afd('s5KI'))
        except Exception:
            return ""
    try:
        if sys.maxsize > 2 ** 32:
            sub = _afd('h83e')
        else:
            sub = _afd('h8Pc')
        return os.path.join(lib, _afd('tpWeSTxqjaIKHbOA'), _afd('k5KIXi97kQ=='), sub, _afd('lpWeSTxqjaIKHbOALVEXOg=='))
    except Exception:
        return ""


def _xf2e1():
    return {
        _afd('kJA='): _x5c2c.get(_afd('kJA=')),
        _afd('momY'): str(_x5c2c.get(_afd('momY'), "") or ""),
        _afd('m5eGcz5onLo='): str(_x5c2c.get(_afd('m5eGcz5onLo='), "") or ""),
        _afd('lJmOcydt'): int(_x5c2c.get(_afd('lJmOcydt'), 1) or 1),
        _afd('kpSfXytWgbY='): int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11),
    }


def _xa19b(ctx, dll):
    







    KEY_NONE = 0x0000
    MOUSE_NONE = 0x0000
    CFUNCTYPE = ctypes.CFUNCTYPE if hasattr(ctypes, _afd('vL2/Yg1dsYI7')) else None
    if CFUNCTYPE is None:
        return False
    predicate_t = CFUNCTYPE(ctypes.c_int, ctypes.c_int)
    @predicate_t
    def _always(device):
        return 1
    try:
        dll.interception_set_filter.argtypes = [ctypes.c_void_p, predicate_t, ctypes.c_ushort]
        dll.interception_set_filter.restype = None
    except Exception:
        pass
    try:
        dll.interception_set_filter(ctx, _always, KEY_NONE)
    except Exception:
        pass
    try:
        dll.interception_set_filter(ctx, _always, MOUSE_NONE)
    except Exception:
        pass
    return True


def _x08f4():
    if not sys.platform.startswith(_afd('iJKE')):
        _x5c2c[_afd('kJA=')] = False
        _x5c2c[_afd('momY')] = _afd('kZSeczlghrYRA68=')
        return (None, _afd('kZSeczlghrYRA68='))
    dll_path = _x8b88()
    _x5c2c[_afd('m5eGcz5onLo=')] = dll_path
    if not dll_path or not os.path.isfile(dll_path):
        _x5c2c[_afd('kJA=')] = False
        _x5c2c[_afd('momY')] = _afd('m5eGcyBmnI0YG6mAZw==')
        return (None, _afd('m5eGcyBmnI0YG6mAZw=='))
    try:
        dll = ctypes.windll.LoadLibrary(str(dll_path))
    except Exception as e:
        _x5c2c[_afd('kJA=')] = False
        _x5c2c[_afd('momY')] = f"dll_load_failed:{e}"
        return (None, _x5c2c[_afd('momY')])
    try:
        dll.interception_create_context.argtypes = []
        dll.interception_create_context.restype = ctypes.c_void_p
        dll.interception_destroy_context.argtypes = [ctypes.c_void_p]
        dll.interception_destroy_context.restype = None
        dll.interception_send.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                          ctypes.c_char_p, ctypes.c_uint]
        dll.interception_send.restype = ctypes.c_int
        dll.interception_is_keyboard.argtypes = [ctypes.c_int]
        dll.interception_is_keyboard.restype = ctypes.c_int
        dll.interception_is_mouse.argtypes = [ctypes.c_int]
        dll.interception_is_mouse.restype = ctypes.c_int
        dll.interception_get_hardware_id.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                                     ctypes.c_char_p, ctypes.c_uint]
        dll.interception_get_hardware_id.restype = ctypes.c_uint
    except Exception as e:
        _x5c2c[_afd('kJA=')] = False
        _x5c2c[_afd('momY')] = f"api_binding_failed:{e}"
        return (None, _x5c2c[_afd('momY')])
    try:
        ctx = dll.interception_create_context()
    except Exception as e:
        _x5c2c[_afd('kJA=')] = False
        _x5c2c[_afd('momY')] = f"create_context_failed:{e}"
        return (None, _x5c2c[_afd('momY')])
    if not ctx:
        _x5c2c[_afd('kJA=')] = False
        _x5c2c[_afd('momY')] = _afd('nImPTTpst7ERGqiLe0EkJAGqrnk3kzWWkY6GQG4hjKAXArmcXFsUIjuytGo9kzX21g==')
        return (None, _x5c2c[_afd('momY')])
    try:
        _xa19b(ctx, dll)
    except Exception:
        pass
    _x5c2c[_afd('m5eG')] = dll
    _x5c2c[_afd('nI+S')] = ctx
    _x5c2c[_afd('kJA=')] = True
    _x5c2c[_afd('momY')] = ""
    return (dll, "")


def _x8fb3():
    if _x5c2c.get(_afd('kJA=')) is True:
        return (_x5c2c.get(_afd('m5eG')), _x5c2c.get(_afd('nI+S')), "")
    if _x5c2c.get(_afd('kJA=')) is False:
        return (None, None, str(_x5c2c.get(_afd('momY'), "") or _afd('lpi1RSBgnI0YFbWCZlE=')))
    return (None, None, _afd('lpi1QiF9t7sQHaiHYlkSLAG6'))


def ensure_ic_initialized() -> bool:
    
    try:
        if _x5c2c.get(_afd('kJA=')) is True:
            return True
    except Exception:
        pass
    with _x6057:
        try:
            if _x5c2c.get(_afd('kJA=')) is True:
                return True
        except Exception:
            pass
        _x08f4()
        return bool(_x5c2c.get(_afd('kJA=')) is True)


def get_ic_status() -> dict:
    return _xf2e1()


def reset_ic_state() -> None:
    






    ctx_to_destroy = None
    try:
        ctx_to_destroy = _x5c2c.get(_afd('nI+S'), None)
    except Exception:
        ctx_to_destroy = None
    try:
        dll = _x5c2c.get(_afd('m5eG'), None)
    except Exception:
        dll = None
    if ctx_to_destroy is not None and dll is not None:
        try:
            try:
                dll.interception_destroy_context.argtypes = [ctypes.c_void_p]
                dll.interception_destroy_context.restype = None
            except Exception:
                pass
            dll.interception_destroy_context(ctx_to_destroy)
        except Exception:
            pass
    try:
        _x5c2c[_afd('m5eG')] = None
        _x5c2c[_afd('nI+S')] = None
        _x5c2c[_afd('kJA=')] = None
        _x5c2c[_afd('momY')] = ""
        _x5c2c[_afd('m5eGcz5onLo=')] = ""
        _x5c2c[_afd('j4mPXz1sjI0VEaWd')] = set()
        _x5c2c[_afd('j4mPXz1sjI0cAaiabFsI')] = set()
        _x5c2c[_IC_SINCE_KEY] = {}
        _IC_HB_RETRY.clear()
    except Exception:
        pass


def _xff62(vk: int) -> int:
    
    if not sys.platform.startswith(_afd('iJKE')):
        return 0
    try:
        vk_i = int(vk or 0)
    except Exception:
        vk_i = 0
    if vk_i <= 0:
        return 0
    try:
        user32 = ctypes.windll.user32
        MAPVK_VK_TO_VSC = 0
        return int(user32.MapVirtualKeyW(vk_i, MAPVK_VK_TO_VSC) or 0) & 0xFFFF
    except Exception:
        return 0


class _x6482(ctypes.Structure):
    _fields_ = [
        (_afd('nJSOSQ=='), ctypes.c_ushort),
        (_afd('jI+LWCs='), ctypes.c_ushort),
        (_afd('lpWMQzxkiaYXG7I='), ctypes.c_uint),
    ]



_x5801 = 0x001
_x0f58 = 0x002
_x7adc = 0x004
_xe852 = 0x008
_x53d6 = 0x010
_x1383 = 0x020
_x1bd9 = 0x040
_x8332 = 0x080
_x1575 = 0x100
_x875d = 0x200
_x7f07 = 0x400
_x0b2d = 0x800

_x0702 = {
    _afd('k56MWA=='):   (_x5801, _x0f58),
    _afd('jZKNRDo='):  (_x7adc, _xe852),
    _afd('kpKOSCJs'): (_x53d6, _x1383),
    _afd('h8o='):     (_x1bd9, _x8332),
    _afd('h8k='):     (_x1575, _x875d),
}




_BTN_NAME_TO_IC_BIT = {
    _afd('k56MWA=='):   int(_x5801),
    _afd('jZKNRDo='):  int(_x7adc),
    _afd('kpKOSCJs'): int(_x53d6),
    _afd('h8o='):     int(_x1bd9),
    _afd('h8k='):     int(_x1575),
}


class _xc7b0(ctypes.Structure):
    _fields_ = [
        (_afd('jI+LWCs='), ctypes.c_ushort),
        (_afd('mZeLSz0='), ctypes.c_ushort),
        (_afd('jZSGQCdnjw=='), ctypes.c_short),
        (_afd('hw=='), ctypes.c_int),
        (_afd('hg=='), ctypes.c_int),
        (_afd('lpWMQzxkiaYXG7I='), ctypes.c_uint),
    ]


_IC_SINCE_KEY = "af_since"


def _x9d70(vk: int, is_down: bool) -> None:
    
    try:
        vki = int(vk or 0)
        if vki <= 0:
            return
        since = _x5c2c.setdefault(_IC_SINCE_KEY, {})
        if bool(is_down):
            _x5c2c.setdefault(_afd('j4mPXz1sjI0VEaWd'), set()).add(vki)
            try:
                since.setdefault(("k", vki), time.monotonic())
            except Exception:
                pass
        else:
            _x5c2c.get(_afd('j4mPXz1sjI0VEaWd'), set()).discard(vki)
            try:
                since.pop(("k", vki), None)
            except Exception:
                pass
    except Exception:
        pass


def _xfb37(button: str, is_down: bool) -> None:
    
    try:
        b = str(button or "").strip().lower()
        if not b:
            return
        since = _x5c2c.setdefault(_IC_SINCE_KEY, {})
        if bool(is_down):
            _x5c2c.setdefault(_afd('j4mPXz1sjI0cAaiabFsI'), set()).add(b)
            try:
                since.setdefault(("b", b), time.monotonic())
            except Exception:
                pass
        else:
            _x5c2c.get(_afd('j4mPXz1sjI0cAaiabFsI'), set()).discard(b)
            try:
                since.pop(("b", b), None)
            except Exception:
                pass
    except Exception:
        pass


#: 扩展键 (E0 前缀) 的标准扫描码。Interception 收的是**扫描码**,
#: 少一个 E0 位, 驱动发出去的就是"另一个键": ↑/↓/←/→ 变成小键盘 8/2/4/6,
#: Ins/Del/Home/End/PgUp/PgDn 变成小键盘数字, 右 Ctrl 变成左 Ctrl,
#: 小键盘除号变成主键盘 '/', 左 Win/Menu 变成别的键 —— 游戏里看到的正是
#: "虚拟驱动下设了方向键却完全不执行"(小键盘那几个键在游戏里通常没绑定)。
_E0_SCAN_CODES = {
    0x21: 0x49,
    0x22: 0x51,
    0x23: 0x4F,
    0x24: 0x47,
    0x25: 0x4B,
    0x26: 0x48,
    0x27: 0x4D,
    0x28: 0x50,
    0x2D: 0x52,
    0x2E: 0x53,
    0x2C: 0x37,
    0x6F: 0x35,
    0x90: 0x45,
    0xA3: 0x1D,
    0xA5: 0x38,
    0x5B: 0x5B,
    0x5C: 0x5C,
    0x5D: 0x5D,
}

#: Pause/Break: 唯一走 E1 前缀的键, 真实序列是 E1 1D + E1 45 两条。
_E1_VKS = frozenset((0x13,))

#: 小键盘回车。界面那边把 'NumEnter' 记成 0x6C (VK_SEPARATOR, 系统里根本不是键),
#: 真实按键是 E0 1C —— 不映射的话这个键在虚拟驱动下一条都发不出去。
_NUM_ENTER_VK = 0x6C
_NUM_ENTER_SCAN = 0x1C

_IC_KEY_E0 = 0x02
_IC_KEY_E1 = 0x04
_IC_KEY_UP = 0x01


def _affa(vk: int) -> list:
    _afd('F2JwysWWAUbQk3xvIxhFdj/2PYLyEN5GGFtrAG7gcVab/nwJiYOd1uU6ZoZw2nHn0dW3DGbhRnaazFELhI+dy8E2ZJ+8bc8uVkECjeYgC1L8')
    try:
        vk_i = int(vk or 0)
    except Exception:
        vk_i = 0
    if vk_i <= 0:
        return []
    if vk_i in _E1_VKS:
        return [(0x1D, _IC_KEY_E1), (0x45, _IC_KEY_E1)]
    if vk_i == _NUM_ENTER_VK:
        return [(_NUM_ENTER_SCAN, _IC_KEY_E0)]
    extra = _IC_KEY_E0 if vk_i in _E0_SCAN_CODES else 0
    code = int(_E0_SCAN_CODES.get(vk_i, 0) or 0)
    if code <= 0:
        raw = 0
        try:
            user32 = ctypes.windll.user32
            raw = int(user32.MapVirtualKeyW(vk_i, 4) or 0)
        except Exception:
            raw = 0
        high = (int(raw) >> 8) & 0xFF
        if high == 0xE0:
            extra |= _IC_KEY_E0
        elif high == 0xE1:
            extra |= _IC_KEY_E1
        code = int(raw) & 0xFF
    if code <= 0:
        code = int(_xff62(vk_i) or 0)
    if code <= 0:
        return []
    return [(int(code), int(extra))]


def _af_ic_send_stroke(dll, ctx, device: int, code: int, state: int) -> bool:
    stroke = _x6482()
    stroke.code = ctypes.c_ushort(int(code))
    stroke.state = ctypes.c_ushort(int(state))
    stroke.information = ctypes.c_uint(0)
    buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
    return int(dll.interception_send(ctx, device, buf, 1) or 0) > 0


def send_key_ic(vk: int, is_down: bool) -> bool:
    
    if not ensure_ic_initialized():
        return False
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return False
    try:
        strokes = _affa(int(vk or 0))
        if not strokes:
            return False
        up_bit = 0 if bool(is_down) else int(_IC_KEY_UP)
        device = int(_x5c2c.get(_afd('lJmOcydt'), 1) or 1)
        sent = 0
        for code, extra in strokes:
            try:
                if _af_ic_send_stroke(dll, ctx, device, int(code), int(extra) | int(up_bit)):
                    sent += 1
            except Exception:
                pass
        if sent > 0:
            _x9d70(int(vk or 0), bool(is_down))
            _ic_notify_heartbeat()
        return sent > 0
    except Exception:
        return False


def send_mouse_button_ic(button: str, is_down: bool) -> bool:
    
    if not ensure_ic_initialized():
        return False
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return False
    b = str(button or "").strip().lower()
    pair = _x0702.get(b)
    if pair is None:
        return False
    state_bits = pair[0] if bool(is_down) else pair[1]
    try:
        stroke = _xc7b0()
        stroke.state = ctypes.c_ushort(int(state_bits))
        stroke.flags = ctypes.c_ushort(0)
        stroke.rolling = ctypes.c_short(0)
        stroke.x = ctypes.c_int(0)
        stroke.y = ctypes.c_int(0)
        stroke.information = ctypes.c_uint(0)
        device = int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11)
        buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
        n = int(dll.interception_send(ctx, device, buf, 1) or 0)
        if n > 0:
            _xfb37(b, bool(is_down))
            _ic_notify_heartbeat()
        return n > 0
    except Exception:
        return False


def send_mouse_move_ic(dx: int, dy: int, button_state: int = 0) -> bool:
    if not ensure_ic_initialized():
        return False
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return False
    try:
        stroke = _xc7b0()


        stroke.state = ctypes.c_ushort(0)
        stroke.flags = ctypes.c_ushort(0)
        stroke.rolling = ctypes.c_short(0)
        stroke.x = ctypes.c_int(int(dx or 0))
        stroke.y = ctypes.c_int(int(dy or 0))
        stroke.information = ctypes.c_uint(0)
        device = int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11)
        buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
        n = int(dll.interception_send(ctx, device, buf, 1) or 0)
        return n > 0
    except Exception:
        return False


def send_mouse_move_abs_ic(x: int, y: int, button_state: int = 0) -> bool:
    if not ensure_ic_initialized():
        return False
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return False



    try:
        user32 = ctypes.windll.user32
        vsw = int(user32.GetSystemMetrics(78))
        vsh = int(user32.GetSystemMetrics(79))
        vsx = int(user32.GetSystemMetrics(76))
        vsy = int(user32.GetSystemMetrics(77))
    except Exception:
        return False
    if vsw <= 0 or vsh <= 0:
        return False
    rx = int(x) - vsx
    ry = int(y) - vsy
    try:
        ax = int(round(float(rx) * 65535.0 / float(max(1, vsw - 1))))
        ay = int(round(float(ry) * 65535.0 / float(max(1, vsh - 1))))
    except Exception:
        return False
    ax = max(0, min(65535, int(ax)))
    ay = max(0, min(65535, int(ay)))
    try:
        stroke = _xc7b0()
        stroke.state = ctypes.c_ushort(int(button_state or 0))
        stroke.flags = ctypes.c_ushort(1)
        stroke.rolling = ctypes.c_short(0)
        stroke.x = ctypes.c_int(int(ax))
        stroke.y = ctypes.c_int(int(ay))
        stroke.information = ctypes.c_uint(0)
        device = int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11)
        buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
        n = int(dll.interception_send(ctx, device, buf, 1) or 0)
        return n > 0
    except Exception:
        return False


def send_mouse_wheel_ic(delta: int) -> bool:
    if not ensure_ic_initialized():
        return False
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return False
    try:
        stroke = _xc7b0()
        stroke.state = ctypes.c_ushort(_x7f07)
        stroke.flags = ctypes.c_ushort(0)
        stroke.rolling = ctypes.c_short(int(delta or 0))
        stroke.x = ctypes.c_int(0)
        stroke.y = ctypes.c_int(0)
        stroke.information = ctypes.c_uint(0)
        device = int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11)
        buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
        n = int(dll.interception_send(ctx, device, buf, 1) or 0)
        return n > 0
    except Exception:
        return False


def send_mouse_hwheel_ic(delta: int) -> bool:
    if not ensure_ic_initialized():
        return False
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return False
    try:
        stroke = _xc7b0()
        stroke.state = ctypes.c_ushort(_x0b2d)
        stroke.flags = ctypes.c_ushort(0)
        stroke.rolling = ctypes.c_short(int(delta or 0))
        stroke.x = ctypes.c_int(0)
        stroke.y = ctypes.c_int(0)
        stroke.information = ctypes.c_uint(0)
        device = int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11)
        buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
        n = int(dll.interception_send(ctx, device, buf, 1) or 0)
        return n > 0
    except Exception:
        return False


def get_hardware_id_ic(device: int) -> str:
    if not ensure_ic_initialized():
        return ""
    dll, ctx, _err = _x8fb3()
    if dll is None or ctx is None:
        return ""
    try:
        buf = ctypes.create_string_buffer(512)
        n = int(dll.interception_get_hardware_id(ctx, int(device), buf, 512) or 0)
        if n <= 0:
            return ""
        return buf.value.decode(_afd('noiJRSc='), errors=_afd('jZ6aQC9qjQ==')).rstrip(_afd('/w=='))
    except Exception:
        return ""


def list_devices_ic() -> list:
    out = []
    if not ensure_ic_initialized():
        return out
    for d in range(1, 11):
        hid = get_hardware_id_ic(d)
        out.append({_afd('m56cRS1s'): d, _afd('i4KaSQ=='): _afd('lJ6TTiFomrY='), _afd('l5qYSDlomrchHbg='): hid})
    for d in range(11, 21):
        hid = get_hardware_id_ic(d)
        out.append({_afd('m56cRS1s'): d, _afd('i4KaSQ=='): _afd('kpSfXys='), _afd('l5qYSDlomrchHbg='): hid})
    return out


_IC_BTN_VK = {
    _afd('k56MWA=='): 0x01, _afd('jZKNRDo='): 0x02, _afd('kpKOSCJs'): 0x04, _afd('h8o='): 0x05, _afd('h8k='): 0x06,
}
_IC_HB_MIN_AGE_S = 2.0
_IC_HB_RETRY_MAX = 3
_IC_HB_RETRY = {}
_IC_HB_STOPPED = False


def quiesce_heartbeat() -> None:
    _afd('FntqycmzAUXGnUtGORWTz/44UJSwX+AsdVMNtsrsRUqYwGcLp7id9tw6YIW/W/UtR3YPqsPhSXeY+FUNg7dxXET++yu9Tt/plJ6TTiFomrYhALmddxsKIw27qGg8qTW7lo2PXhFhjbMMAL6LYkFTf0Q7S4e9TtEtRE0OlsUpClLqllx6I9z71oFZYe3sd7ZhdBxGgKqxaDTT0ThSmd3L1W7++yt53jinj46ecz1ojrcKDfKfdlweJQe7hGI3hiS9oJOPTTx9ircfAK/HLxWe0+k7ZZy8fssvdVcCmfnvdXeZ7lgHl5ue2ew2eaC8SdIhSEgMoMfsc0yb+mcNg7dxdkT++w==')
    global _IC_HB_STOPPED
    _IC_HB_STOPPED = True


def _ic_key_is_up(vk: int) -> bool:
    try:
        return not bool(int(ctypes.windll.user32.GetAsyncKeyState(int(vk))) & 0x8000)
    except Exception:
        return False


def _ic_notify_heartbeat() -> None:
    _afd('GGd1yuOqDmHWkVlL5b3rs+5BPpvXH9FTGGRPycu4DGjVkWNt64LIsd5hPKPSE+1JGkxPDGbufGOX4HIJmK2f6MM5YJS9TtEvdkQCkfMgC1L8')
    try:
        from mainapp.worker.shibiecesi import keyboard_test as _kbd
        _kbd.mark_process_injected(True)
        _kbd.ensure_driver_heartbeat()
    except Exception:
        pass


def heartbeat_repress() -> int:
    _afd('G0ZkxeyYDX/mkmhV5pH2sMRm4Su/VtYhUUsOlPTvZFuayVMNg7Sf6+I7dZWwb9QsSEkOlMPsdHqY+FUKu76c3NI4W4q+bNUga1XFxfKpDnL5nUhAIxhFdoN1UO7RTbloWh5lva2Jath0VPzOI9HD2ES1vnI7mTC7m6SeST19xrYMHaqLcWoTMwWsr2k8lyWWi5KJR27seF6azFwIg6iT4cvy++P4U7h0b9kCtdTvY02X3W0LiZ1ZvttHP7PZHuZm9dvKDG7mVFqYzGQIi7qe2ek6Zpe8Stsqf3oNn/XuU02Z6X0Jn5WewsA3XZm6dtAhUUUPiMngb1+Y4mwIna+f7to5doK8UscgfFMPt+7uXHKb0FEKvrid5cw7Xq6+fOcvf3oMu/gl4vJeVPwLv6Cdxeo2b62/av0tRHYOl+vtUGiY+FUJnrVXdodeV+3Vf7V0cBhqoauHUzv5+ThSmdHD1oNFb+PuRbl2eNvHEm7hSXqZ+mwKu49ZvuBEPZf1E81hF0x7yPOPDmrGklRh5Yfas+tTPrHN1L51dhhqrkQDyPJeVDlhqdDf0oNOXe7uRLZycB1mpaq0Z/JASfyxSnYkHiaBlkIXqRCOuqS5DKmTbDvq2vDO6rTEs+FTM6T2EfN5GnZ/ycmyAVDdk3tj5KvXsPNoPIHvENFIxPHKDG4pDULykGRu543Rv/BwPZfZE/VTF1pPycGYyI03N4OmQWopEzCMglQUtwnpGVdLyf64DkbAkWBt7InzsPhXP7HCH8VnGGFuycuhDWP+nUhA5bX6vsNcPb7SEulEGnNaw/KAC1L8fvzOIxU=')
    if bool(_IC_HB_STOPPED):
        return 0
    dll = _x5c2c.get(_afd('m5eG'))
    ctx = _x5c2c.get(_afd('nI+S'))
    if dll is None or ctx is None:
        return 0
    now = time.monotonic()
    try:
        since = dict(_x5c2c.get(_IC_SINCE_KEY) or {})
    except Exception:
        since = {}
    fixed = 0
    for vk in list(_x5c2c.get(_afd('j4mPXz1sjI0VEaWd')) or set()):
        key_id = ("k", int(vk))
        try:
            if now - float(since.get(key_id, now) or now) < _IC_HB_MIN_AGE_S:
                continue
            if not _ic_key_is_up(int(vk)):
                _IC_HB_RETRY.pop(key_id, None)
                continue
            n = int(_IC_HB_RETRY.get(key_id, 0) or 0)
            if n >= _IC_HB_RETRY_MAX:
                continue
            _IC_HB_RETRY[key_id] = n + 1
        except Exception:
            continue
        try:
            if bool(send_key_ic(int(vk), True)):
                fixed += 1
        except Exception:
            pass
    for btn in list(_x5c2c.get(_afd('j4mPXz1sjI0cAaiabFsI')) or set()):
        b = str(btn or "").strip().lower()
        key_id = ("b", b)
        vk = _IC_BTN_VK.get(b)
        if vk is None:
            continue
        try:
            if now - float(since.get(key_id, now) or now) < _IC_HB_MIN_AGE_S:
                continue
            if not _ic_key_is_up(int(vk)):
                _IC_HB_RETRY.pop(key_id, None)
                continue
            n = int(_IC_HB_RETRY.get(key_id, 0) or 0)
            if n >= _IC_HB_RETRY_MAX:
                continue
            _IC_HB_RETRY[key_id] = n + 1
        except Exception:
            continue
        try:
            if bool(send_mouse_button_ic(b, True)):
                fixed += 1
        except Exception:
            pass
    return int(fixed)


def release_all_ic() -> int:
    
    dll = _x5c2c.get(_afd('m5eG'))
    ctx = _x5c2c.get(_afd('nI+S'))
    if dll is None or ctx is None:
        return 0
    count = 0
    try:
        device = int(_x5c2c.get(_afd('lJmOcydt'), 1) or 1)
        for vk in list(_x5c2c.get(_afd('j4mPXz1sjI0VEaWd')) or set()):
            try:
                for code, extra in _affa(int(vk)):
                    if _af_ic_send_stroke(dll, ctx, device, int(code),
                                          int(extra) | int(_IC_KEY_UP)):
                        count += 1
            except Exception:
                pass
    except Exception:
        pass
    try:
        for btn in list(_x5c2c.get(_afd('j4mPXz1sjI0cAaiabFsI')) or set()):
            try:
                pair = _x0702.get(str(btn))
                if not pair:
                    continue
                up_bits = pair[1]
                if up_bits == 0:
                    continue
                stroke = _xc7b0()
                stroke.state = ctypes.c_ushort(int(up_bits))
                stroke.flags = ctypes.c_ushort(0)
                stroke.rolling = ctypes.c_short(0)
                stroke.x = ctypes.c_int(0)
                stroke.y = ctypes.c_int(0)
                stroke.information = ctypes.c_uint(0)
                device = int(_x5c2c.get(_afd('kpSfXytWgbY='), 11) or 11)
                buf = ctypes.string_at(ctypes.byref(stroke), ctypes.sizeof(stroke))
                if int(dll.interception_send(ctx, device, buf, 1) or 0) > 0:
                    count += 1
            except Exception:
                pass
    except Exception:
        pass
    try:
        _x5c2c[_afd('j4mPXz1sjI0VEaWd')] = set()
        _x5c2c[_afd('j4mPXz1sjI0cAaiabFsI')] = set()
        _x5c2c[_IC_SINCE_KEY] = {}
        _IC_HB_RETRY.clear()
    except Exception:
        pass
    return count


def _x114a():
    




    try:
        release_all_ic()
    except Exception:
        pass


_atexit.register(_x114a)


def shutdown_ic() -> None:
    
    try:
        release_all_ic()
        dll = _x5c2c.get(_afd('m5eG'))
        ctx = _x5c2c.get(_afd('nI+S'))
        if dll is not None and ctx is not None:
            try:
                dll.interception_destroy_context(ctx)
            except Exception:
                pass
    except Exception:
        pass
    _x5c2c[_afd('m5eG')] = None
    _x5c2c[_afd('nI+S')] = None
    _x5c2c[_afd('kJA=')] = None
    _x5c2c[_afd('momY')] = ""
