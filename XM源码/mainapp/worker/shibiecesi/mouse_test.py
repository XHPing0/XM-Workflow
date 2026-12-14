import base64 as _afb
_afk = b'\nj\xc9\x19^\x1a\x06\x82\xdc\x8d\x01{\x98\xf1\x80\xf9\xd6\xb1\x80"\xb2\xa5@\x00'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv








import math
import os
import random
import sys
import threading
import time
import queue
import ctypes
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontMetrics, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from mainapp.zujian.hotkey_config import test_window_hotkey as _test_window_hotkey


try:
    from mainapp.zujian.hardware_detect import (
        compute_default_smooth_speed,
        get_smooth_speed_max,
    )
except Exception:
    compute_default_smooth_speed = lambda: 120
    get_smooth_speed_max = lambda: 1000




def _x3e10(widget):
    try:
        return str(widget.text() or "")
    except Exception:
        return ""


def _x251e(text: str, default: int = 0) -> int:
    s = str(text or "").strip()
    if not s:
        return int(default)
    try:
        return int(float(s))
    except Exception:
        return int(default)


def _x423b(le, default: int = 0) -> int:
    try:
        return _x251e(le.text() or "", default)
    except Exception:
        return int(default)


def _x4666(text: str):
    
    s = str(text or "").strip()
    if not s:
        return 0, 0
    parts = [p for p in s.replace(_afd('5dZF'), _afd('Jg==')).split(_afd('Jg==')) if str(p).strip() != ""]
    if len(parts) < 2:
        return 0, 0
    try:
        x = int(float(parts[0]))
        y = int(float(parts[1]))
        return int(x), int(y)
    except Exception:
        return 0, 0





_xd8b5 = 0x0001
_xe10b = 0x0002
_x4439 = 0x0004
_x8ea4 = 0x0008
_xd48a = 0x0010
_xdce0 = 0x0020
_x8a79 = 0x0040
_xd05f = 0x0800
_x96fa = 0x0080
_xfe53 = 0x0100
_x4864 = 0x8000
_x92cf = 0x4000

_x8152 = 120
_xd1e6 = 0x0001
_x393f = 0x0002


_x3b6c = {
    _afd('791v8Mq0'): (_xe10b, _x4439, 0),
    _afd('7+V68Mq0'): (_x8ea4, _xd48a, 0),
    _afd('7tJk8Mq0'): (_xdce0, _x8a79, 0),
    _afd('7+NE8eGB7xZy'): (_x96fa, _xfe53, _xd1e6),
    _afd('7/pH8N6a7xZy'): (_x96fa, _xfe53, _x393f),
    _afd('7tJD/+WA7j9y'): (_xd05f, _xd05f, _x8152),
    _afd('7tJC/+WA7j9y'): (_xd05f, _xd05f, -_x8152),
}









_x8dd3 = None
_x0eff = threading.Lock()


def _xda3c():
    global _x8dd3
    proto = _x8dd3
    if proto is not None:
        return proto
    with _x0eff:
        if _x8dd3 is not None:
            return _x8dd3
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL(_afd('fxmsa20o'), use_last_error=True)
        try:
            ULONG_PTR = wintypes.ULONG_PTR
        except Exception:
            ULONG_PTR = ctypes.c_uint64 if int(ctypes.sizeof(ctypes.c_void_p)) == 8 else ctypes.c_uint32

        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                (_afd('bhI='), wintypes.LONG),
                (_afd('bhM='), wintypes.LONG),
                (_afd('ZwW8ajteZ/a9'), wintypes.DWORD),
                (_afd('bh2PdT99dQ=='), wintypes.DWORD),
                (_afd('fgOkfA=='), wintypes.DWORD),
                (_afd('bh2MYSpoZ8uy624='), ULONG_PTR),
            ]

        class _INPUTUNION(ctypes.Union):
            _fields_ = [(_afd('ZwM='), MOUSEINPUT)]

        class INPUT(ctypes.Structure):
            _anonymous_ = (_afd('fw=='),)
            _fields_ = [(_afd('fhO5fA=='), wintypes.DWORD), (_afd('fw=='), _INPUTUNION)]

        INPUT_MOUSE = 0
        try:
            user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
            user32.SendInput.restype = wintypes.UINT
        except Exception:
            pass
        _x8dd3 = (user32, MOUSEINPUT, INPUT, int(ctypes.sizeof(INPUT)))
        return _x8dd3


def _x98f8(dx: int, dy: int, flags: int, mouse_data: int = 0, time_val: int = 0) -> bool:
    











    if not sys.platform.startswith(_afd('fQOn')):
        return False
    try:
        proto = _xda3c()
        if proto is None:
            return False
        user32, MOUSEINPUT, INPUT, sizeof_input = proto
        INPUT_MOUSE = 0
        mi = MOUSEINPUT()
        mi.dx = int(dx)
        mi.dy = int(dy)
        mi.mouseData = int(mouse_data)
        mi.dwFlags = int(flags)





        mi.time = _next_mi_time(int(time_val))
        mi.dwExtraInfo = 0
        inp = INPUT()
        inp.type = int(INPUT_MOUSE)
        inp.mi = mi
        n = int(user32.SendInput(1, ctypes.byref(inp), sizeof_input))
        return n == 1
    except Exception:
        return False


def _get_tick_ms() -> int:
    




    if not sys.platform.startswith(_afd('fQOn')):
        return 0
    try:
        v = ctypes.windll.kernel32.GetTickCount64()
        return int(v) & 0xFFFFFFFF
    except Exception:
        return 0












_xc069 = threading.Lock()
_xd83e = 0


def _next_mi_time(floor: int = 0) -> int:
    
    global _xd83e
    with _xc069:
        now = _get_tick_ms()
        nxt = max(int(floor) & 0xFFFFFFFF, int(now))
        if int(nxt) <= int(_xd83e):

            nxt = (int(_xd83e) + 1) & 0xFFFFFFFF
            if nxt == 0:
                nxt = 1
        _xd83e = int(nxt)
        return int(nxt)





_x857d = (0.0, 0, 0, 0, 0)
_x1e24 = 1.0


def _xde67():
    
    global _x857d
    now = time.perf_counter()
    ts, vsw, vsh, vsx, vsy = _x857d
    if ts > 0 and (now - ts) < _x1e24 and vsw > 0 and vsh > 0:
        return vsw, vsh, vsx, vsy
    try:
        user32 = ctypes.windll.user32
        vsw = int(user32.GetSystemMetrics(78))
        vsh = int(user32.GetSystemMetrics(79))
        vsx = int(user32.GetSystemMetrics(76))
        vsy = int(user32.GetSystemMetrics(77))
        if vsw > 0 and vsh > 0:
            _x857d = (now, vsw, vsh, vsx, vsy)
            return vsw, vsh, vsx, vsy
    except Exception:
        pass

    return vsw, vsh, vsx, vsy


def _send_mouse_move_foreground(x: int, y: int, time_val: int = 0) -> bool:
    

















    vsw, vsh, vsx, vsy = _xde67()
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
    return bool(_x98f8(
        int(ax), int(ay),
        int(_xd8b5 | _x4864 | _x92cf),
        0, int(time_val)))


def _send_mouse_relative_foreground(dx: int, dy: int, time_val: int = 0) -> bool:
    
    return bool(_x98f8(int(dx), int(dy), int(_xd8b5), 0, int(time_val)))


def _send_mouse_button_foreground(key_name: str, is_down: bool) -> bool:
    info = _x3b6c.get(str(key_name or "").strip())
    if info is None and _afd('VSidVwFfSN2Iwl441g==') in globals():

        info = _x3b6c.get(_BTN_EN_TO_CN.get(str(key_name or "").strip().lower(), ""))
    if info is None:
        return False
    down_flag, up_flag, data = info
    flag = int(down_flag) if bool(is_down) else int(up_flag)
    return bool(_x98f8(0, 0, int(flag), int(data)))


def _xce61(events) -> bool:
    





    if not sys.platform.startswith(_afd('fQOn')):
        return False
    try:
        proto = _xda3c()
        if proto is None:
            return False
        user32, MOUSEINPUT, INPUT, sizeof_input = proto
        INPUT_MOUSE = 0
        seq = list(events or [])
        if not seq:
            return False
        n = len(seq)
        arr = (INPUT * n)()
        for i, (dx, dy, flags, data) in enumerate(seq):
            mi = MOUSEINPUT()
            mi.dx = int(dx)
            mi.dy = int(dy)
            mi.mouseData = int(data)
            mi.dwFlags = int(flags)
            mi.time = _next_mi_time(0)
            mi.dwExtraInfo = 0
            inp = arr[i]
            inp.type = int(INPUT_MOUSE)
            inp.mi = mi

        sent = int(user32.SendInput(int(n), arr, int(sizeof_input)))
        return sent == int(n)
    except Exception:
        return False


def _send_mouse_move_button_foreground_inject(x: int, y: int, key_name: str, inject_mode: str) -> bool:
    











    mode = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()
    key_name = _BTN_EN_TO_CN.get(str(key_name or "").strip().lower(), key_name)
    mods, key_name = _x10fd(key_name)
    info = _x3b6c.get(str(key_name or "").strip())
    if info is None:
        return False
    down_flag, _up_flag, data = info
    if mods:
        _x90a2(mods, True, mode)

    def _fallback_seq() -> bool:
        ok_move = bool(_send_mouse_move_foreground(int(x), int(y), 0))
        ok_btn = bool(_send_mouse_button_foreground_inject(str(key_name), True, str(mode)))
        return bool(ok_move and ok_btn)

    if mode == _afd('QiON8Per4wh0'):
        try:
            if _xf759(int(x), int(y)):
                return bool(_x2d74(str(key_name), True))
        except Exception:
            pass
        return _fallback_seq()
    if mode == _afd('7dde/9Sa7yttaIvT'):
        try:
            if _x047c(int(x), int(y)):
                return bool(_xca36(str(key_name), True))
        except Exception:
            pass
        return _fallback_seq()
    if mode == _afd('4vNT/9WF7yttaIvT'):


        try:
            from mainapp.worker.shibiecesi.interception_driver import send_mouse_button_ic
        except Exception:
            send_mouse_button_ic = None
        if send_mouse_button_ic is not None:
            _ic_btn_map = {_afd('Rii8bSp1aA=='): _afd('Zg+vbQ=='), _afd('WCi8bSp1aA=='): _afd('eAOucSo='), _afd('Ryi8bSp1aA=='): _afd('ZwOtfTJ/'),
                           _afd('Uii8bSp1aLM='): _afd('cls='), _afd('Uii8bSp1aLA='): _afd('clg='),
                           _afd('791v8Mq0'): _afd('Zg+vbQ=='), _afd('7+V68Mq0'): _afd('eAOucSo='), _afd('7tJk8Mq0'): _afd('ZwOtfTJ/')}
            btn = _ic_btn_map.get(str(key_name or "").strip())
            if btn is not None:
                if bool(_send_mouse_move_foreground(int(x), int(y), 0)):
                    try:
                        if bool(send_mouse_button_ic(btn, True)):
                            return True
                    except Exception:
                        pass
        return _fallback_seq()


    vsw, vsh, vsx, vsy = _xde67()
    if vsw <= 0 or vsh <= 0:
        return _fallback_seq()
    rx = int(x) - vsx
    ry = int(y) - vsy
    try:
        ax = int(round(float(rx) * 65535.0 / float(max(1, vsw - 1))))
        ay = int(round(float(ry) * 65535.0 / float(max(1, vsh - 1))))
    except Exception:
        return _fallback_seq()
    ax = max(0, min(65535, int(ax)))
    ay = max(0, min(65535, int(ay)))
    move_flags = int(_xd8b5 | _x4864 | _x92cf)
    ok = bool(_xce61([
        (int(ax), int(ay), move_flags, 0),
        (0, 0, int(down_flag), int(data)),
    ]))
    if ok:
        return True
    return _fallback_seq()




_x0d78 = 0x0200
_x82d9 = 0x0201
_x15ce = 0x0202
_x19f9 = 0x0203
_x6237 = 0x0204
_xc990 = 0x0205
_x0522 = 0x0206
_x11a3 = 0x0207
_x55b6 = 0x0208
_x78fc = 0x0209
_x59e1 = 0x020A
_xcdbb = 0x020B
_x6a8d = 0x020C
_x999e = 0x020D

_x5910 = 0x0001
_x54e5 = 0x0002
_x43c2 = 0x0010
_x47ed = 0x0020
_x50ba = 0x0040


_xd413 = {
    _afd('791v8Mq0'): (_x82d9, _x15ce, _x19f9, _x5910, 0),
    _afd('7+V68Mq0'): (_x6237, _xc990, _x0522, _x54e5, 0),
    _afd('7tJk8Mq0'): (_x11a3, _x55b6, _x78fc, _x43c2, 0),
    _afd('7+NE8eGB7xZy'): (_xcdbb, _x6a8d, _x999e, _x47ed, _xd1e6),
    _afd('7/pH8N6a7xZy'): (_xcdbb, _x6a8d, _x999e, _x50ba, _x393f),
}


def _send_mouse_background(hwnd: int, x: int, y: int, msg: int, wparam_lo: int, wparam_hi: int) -> bool:
    







    if not sys.platform.startswith(_afd('fQOn')):
        return False
    try:
        h = int(hwnd)
    except Exception:
        return False
    if h <= 0:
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

        from mainapp.worker.shibiecesi import bg_input
        wp = (int(wparam_hi) << 16) | (int(wparam_lo) & 0xFFFF)
        return bool(bg_input.send_mouse_message(int(h), int(msg), int(wp), int(x), int(y)))
    except Exception:
        pass
    try:
        wp = (int(wparam_hi) << 16) | (int(wparam_lo) & 0xFFFF)
        lp = (int(y) << 16) | (int(x) & 0xFFFF)
        user32.PostMessageW(wintypes.HWND(h), int(msg), wintypes.WPARAM(wp), wintypes.LPARAM(lp))
        return True
    except Exception:
        return False


def _send_mouse_button_background(hwnd: int, key_name: str, is_down: bool, x: int = 0, y: int = 0, inject_mode: str = _afd('7PNn8N6A7xZyZL3b'), mods: int = 0) -> bool:
    






    _mods, key_name = _x10fd(key_name)
    mods_i = int(mods or 0) & 0xFFFF
    if _mods:
        _xd6b7(int(hwnd), _mods, bool(is_down), str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
        for m in _mods:
            mods_i |= int(_x4c8f.get(m, 0))

    im = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()
    if im == _afd('4vNT/9WF7yttaIvT'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_mouse_button_ic
        except Exception:
            send_mouse_button_ic = None
        if send_mouse_button_ic is not None:
            _ic_btn_map = {_afd('Rii8bSp1aA=='):_afd('Zg+vbQ=='),_afd('WCi8bSp1aA=='):_afd('eAOucSo='),_afd('Ryi8bSp1aA=='):_afd('ZwOtfTJ/'),_afd('Uii8bSp1aLM='):_afd('cls='),_afd('Uii8bSp1aLA='):_afd('clg='),_afd('791v8Mq0'):_afd('Zg+vbQ=='),_afd('7+V68Mq0'):_afd('eAOucSo='),_afd('7tJk8Mq0'):_afd('ZwOtfTJ/')}
            btn = _ic_btn_map.get(str(key_name or "").strip())
            if btn is not None:
                try:
                    return bool(send_mouse_button_ic(btn, bool(is_down)))
                except Exception:
                    pass


    info = _xd413.get(str(key_name or "").strip())
    if info is None:
        return False
    down_msg, up_msg, _dblclk_msg, mk_flag, xb = info



    try:
        if _nc_mouse_button_background(int(hwnd), str(key_name), bool(is_down),
                                       int(x), int(y)):
            return True
    except Exception:
        pass
    msg = int(down_msg) if bool(is_down) else int(up_msg)


    mods_i = (int(mods_i) & 0xFFFF) | (int(mods or 0) & 0xFFFF)
    wp_lo = (int(mk_flag) if bool(is_down) else 0) | int(mods_i)
    if int(xb) != 0:

        return _send_mouse_background(int(hwnd), int(x), int(y), int(msg), wp_lo, int(xb))
    return _send_mouse_background(int(hwnd), int(x), int(y), int(msg), wp_lo, 0)


def _send_mouse_movemove_background(hwnd: int, x: int, y: int, inject_mode: str = _afd('7PNn8N6A7xZyZL3b')) -> bool:
    




    if _xadbf(int(hwnd), int(x), int(y)):
        return True
    return bool(_send_mouse_background(int(hwnd), int(x), int(y), int(_x0d78), 0, 0))









_x094d = 0x0084
_xa1f4 = 0x00A0
_xccea = 1
_xc8bf = 0
_xcfe8 = 0xFFFFFFFF


def _xdf0d(hwnd: int, cx: int, cy: int) -> bool:
    
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        if not user32.GetClientRect(wintypes.HWND(int(hwnd)), ctypes.byref(rect)):
            return False
        return not (int(rect.left) <= int(cx) < int(rect.right)
                    and int(rect.top) <= int(cy) < int(rect.bottom))
    except Exception:
        return False


def _xc296(hwnd: int, cx: int, cy: int):
    try:
        user32 = ctypes.windll.user32
        pt = wintypes.POINT(int(cx), int(cy))
        if user32.ClientToScreen(wintypes.HWND(int(hwnd)), ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
    except Exception:
        pass
    return None


def _x4a91(hwnd: int, screen_x: int, screen_y: int) -> int:

    try:
        user32 = ctypes.windll.user32
        lp = ((int(screen_y) & 0xFFFF) << 16) | (int(screen_x) & 0xFFFF)
        res = ctypes.c_size_t(0)
        ok = bool(user32.SendMessageTimeoutW(
            wintypes.HWND(int(hwnd)), int(_x094d),
            wintypes.WPARAM(0), wintypes.LPARAM(int(lp)),
            wintypes.UINT(0x0002), wintypes.DWORD(200), ctypes.byref(res)))
        if not ok:
            return _xc8bf
        return int(res.value) & 0xFFFFFFFF
    except Exception:
        return _xc8bf


def _xadbf(hwnd: int, cx: int, cy: int) -> bool:
    
    if not _xdf0d(int(hwnd), int(cx), int(cy)):
        return False
    scr = _xc296(int(hwnd), int(cx), int(cy))
    if scr is None:
        return False
    sx, sy = scr
    hit = _x4a91(int(hwnd), sx, sy)
    if hit in (_xccea, _xc8bf, _xcfe8):
        return False
    lp = ((int(sy) & 0xFFFF) << 16) | (int(sx) & 0xFFFF)
    try:
        # 走后台模式分派: 后台3(同步投递)/后台4(先假激活) 对非客户区消息同样生效
        from mainapp.worker.shibiecesi import bg_modes as _bgm
        return bool(_bgm.send_message(int(hwnd), int(_xa1f4), int(hit), int(lp),
                                      target=int(hwnd)))
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        user32.PostMessageW(wintypes.HWND(int(hwnd)), int(_xa1f4),
                            wintypes.WPARAM(int(hit)), wintypes.LPARAM(int(lp)))
        return True
    except Exception:
        return False


def _nc_mouse_button_background(hwnd: int, key_name: str, is_down: bool,
                                cx: int, cy: int) -> bool:
    














    if str(key_name or "").strip() != _afd('791v8Mq0'):
        return False
    if not _xdf0d(int(hwnd), int(cx), int(cy)):
        return False
    scr = _xc296(int(hwnd), int(cx), int(cy))
    if scr is None:
        return False
    sx, sy = scr
    hit = _x4a91(int(hwnd), sx, sy)
    if hit not in (8, 9, 20):
        return False
    if not bool(is_down):

        try:
            user32 = ctypes.windll.user32
            if hit == 8:
                sc = 0xF020
            elif hit == 9:
                sc = 0xF120 if bool(user32.IsZoomed(wintypes.HWND(int(hwnd)))) else 0xF030
            else:
                sc = 0xF060
            lp = ((int(sy) & 0xFFFF) << 16) | (int(sx) & 0xFFFF)
            try:
                from mainapp.worker.shibiecesi import bg_modes as _bgm
                _bgm.send_message(int(hwnd), 0x0112, int(sc), int(lp), target=int(hwnd))
            except Exception:
                user32.PostMessageW(wintypes.HWND(int(hwnd)), 0x0112,
                                    wintypes.WPARAM(int(sc)), wintypes.LPARAM(int(lp)))
        except Exception:
            pass
    return True


def _x94cd(hwnd: int, key_name: str, x: int = 0, y: int = 0) -> bool:
    



    info = _xd413.get(str(key_name or "").strip())
    if info is None:
        return False
    _down_msg, _up_msg, dblclk_msg, mk_flag, xb = info
    if int(xb) != 0:
        return bool(_send_mouse_background(int(hwnd), int(x), int(y), int(dblclk_msg), int(mk_flag), int(xb)))
    return bool(_send_mouse_background(int(hwnd), int(x), int(y), int(dblclk_msg), int(mk_flag), 0))


def _x0cd2(hwnd: int, delta: int, inject_mode: str = _afd('7PNn8N6A7xZyZL3b')) -> bool:

    im = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()
    if im == _afd('4vNT/9WF7yttaIvT'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_mouse_wheel_ic
        except Exception:
            send_mouse_wheel_ic = None
        if send_mouse_wheel_ic is not None:
            try:
                return bool(send_mouse_wheel_ic(int(delta)))
            except Exception:
                pass

    _afd('7/pH/NGq4Cp9aL30d00aHFkgaaIzQ/ua4tdn/+iS4ANzboH5/JTsjbeRvgKChaWQm45xk7Gmir78vSGeCGBkQV1SAKA=')
    if not sys.platform.startswith(_afd('fQOn')):
        return False
    try:
        h = int(hwnd)
    except Exception:
        return False
    if h <= 0:
        return False
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return False
    try:
        user32 = ctypes.windll.user32
        wp = (int(delta) << 16)
        user32.PostMessageW(wintypes.HWND(h), int(_x59e1), wintypes.WPARAM(wp), wintypes.LPARAM(0))
        return True
    except Exception:
        return False















_x9f50 = {_afd('bgal'): None, _afd('ZQE='): None, _afd('bxi7'): ""}


def _x52e7() -> str:


    try:
        from mainapp.zujian.driver_setup import locate_lib_root
        lib = os.path.normpath(locate_lib_root())
        if os.path.basename(lib).lower() == _afd('ZgOr'):
            return os.path.dirname(lib)
        return lib
    except Exception:
        pass
    try:
        here = os.path.abspath(os.path.dirname(__file__))
    except Exception:
        here = ""
    try:
        return os.path.abspath(os.path.join(here, _afd('JEQ='), _afd('JEQ=')))
    except Exception:
        return here


def _x4ebc():
    
    try:

        from mainapp.worker.shibiecesi import keyboard_test as _kbd
    except Exception:
        return (None, _afd('ZAWWcjx+We+z6XQX/Q=='))
    try:
        state = getattr(_kbd, _afd('VS6NRg1OR9aZ'), None)
    except Exception:
        state = None
    if not isinstance(state, dict):
        return (None, _afd('ZAWWcjx+WfGo7HUe'))
    try:
        ok = state.get(_afd('ZQE='), None)
    except Exception:
        ok = None
    if ok is not True:
        return (None, _afd('YQitRjp+Weyz+V4J/ZDkgA=='))
    try:
        dll = state.get(_afd('bgal'), None)
    except Exception:
        dll = None
    if dll is None:
        return (None, _afd('YQitRjp+Weaw4V4V95/l'))
    return (dll, "")


def _x49eb():
    if not sys.platform.startswith(_afd('fQOn')):
        return (None, _afd('ZAW9RilzaOaz+nI='))
    try:
        ok = _x9f50.get(_afd('ZQE='), None)
    except Exception:
        ok = None
    if ok is True:
        try:
            return (_x9f50.get(_afd('bgal'), None), "")
        except Exception:
            return (None, _afd('bg6Waip7cueD6HMJ94M='))
    if ok is False:
        try:
            return (None, str(_x9f50.get(_afd('bxi7'), "") or _afd('bg6WcDBzct267GgX/ZU=')))
        except Exception:
            return (None, _afd('bg6WcDBzct267GgX/ZU='))

    try:
        import ctypes
    except Exception as e:
        _x9f50[_afd('ZQE=')] = False
        _x9f50[_afd('bxi7')] = f"ctypes_import_failed:{e}"
        return (None, _afd('aR6waTtpWeux/W4J7K7mmL/d5UY='))


    dll, _borrow_err = _x4ebc()
    if dll is not None:
        _x9f50[_afd('bgal')] = dll
        _x9f50[_afd('ZQE=')] = True
        _x9f50[_afd('bxi7')] = _afd('aAW7azFtY+aD63MU9a7rnK/T70PAwQ==')
        return (dll, "")


    dll_path = ""
    try:
        dll_path = os.path.join(
            _x52e7(), _afd('RgOr'), _afd('bg7nK24oMKyZ2y8zzrLJ16TU8EPRzg=='), _afd('YgOt'), _afd('bg6hcDosNrbsvS8f9J0=')
        )
    except Exception:
        dll_path = ""

    try:
        dll = ctypes.windll.LoadLibrary(str(dll_path))
    except Exception as e:
        _x9f50[_afd('ZQE=')] = False
        _x9f50[_afd('bxi7')] = f"load_failed:{e}"
        return (None, f"dd_load_failed:{e}")


    try:
        dll.DD_btn.argtypes = [ctypes.c_int]
        dll.DD_btn.restype = ctypes.c_int
        dll.DD_mov.argtypes = [ctypes.c_int, ctypes.c_int]
        dll.DD_mov.restype = ctypes.c_int
        dll.DD_movR.argtypes = [ctypes.c_int, ctypes.c_int]
        dll.DD_movR.restype = ctypes.c_int
        dll.DD_whl.argtypes = [ctypes.c_int]
        dll.DD_whl.restype = ctypes.c_int
    except Exception as e:
        _x9f50[_afd('ZQE=')] = False
        _x9f50[_afd('bxi7')] = f"api_missing:{e}"
        return (None, f"dd_api_missing:{e}")


    try:
        st = int(dll.DD_btn(0) or 0)
    except Exception as e:
        _x9f50[_afd('ZQE=')] = False
        _x9f50[_afd('bxi7')] = f"init_call_failed:{e}"

        dll2, _ = _x4ebc()
        if dll2 is not None:
            _x9f50[_afd('bgal')] = dll2
            _x9f50[_afd('ZQE=')] = True
            _x9f50[_afd('bxi7')] = _afd('aAW7azFtY+aD63MU9a7rnK/T70PAwQ==')
            return (dll2, "")
        return (None, f"dd_init_call_failed:{e}")

    if int(st) != 1:
        _x9f50[_afd('bxi7')] = f"init_return:{st}"



        dll2, _ = _x4ebc()
        if dll2 is not None:
            _x9f50[_afd('bgal')] = dll2
            _x9f50[_afd('ZQE=')] = True
            _x9f50[_afd('bxi7')] = _afd('aAW7azFtY+aD63MU9a7rnK/T70PAwR9hbB6sawFzaOuo0mca8Z0=')
            return (dll2, "")
        _x9f50[_afd('ZQE=')] = False
        return (None, f"dd_init_failed:{st}")

    _x9f50[_afd('bgal')] = dll
    _x9f50[_afd('ZQE=')] = True
    _x9f50[_afd('bxi7')] = ""
    return (dll, "")


_x027e = threading.Lock()


def ensure_mouse_dd_initialized() -> bool:
    



    try:
        ok = _x9f50.get(_afd('ZQE='), None)
    except Exception:
        ok = None
    if ok is not None:
        return bool(_x9f50.get(_afd('bgal'), None) is not None)
    with _x027e:
        try:
            ok = _x9f50.get(_afd('ZQE='), None)
        except Exception:
            ok = None
        if ok is None:
            _x49eb()
    try:
        return bool(_x9f50.get(_afd('bgal'), None) is not None)
    except Exception:
        return False


def _x4195() -> _afd('fh+5dTtBb+yooSES9oXd2aqRzk3cwA=='):
    
    try:
        pt = wintypes.POINT()
        if ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
    except Exception:
        pass
    return None


def _xf759(x: int, y: int, verify: bool = True) -> bool:
    







    dll, _err = _x49eb()
    if dll is None:
        return False
    try:
        st = int(dll.DD_mov(int(x), int(y)) or 0)
    except Exception:
        return False
    if int(st) != 1:
        return False
    if not verify:
        return True
    cur = _x4195()
    if cur is None:
        return True
    return abs(int(cur[0]) - int(x)) <= 2 and abs(int(cur[1]) - int(y)) <= 2


def _x5a87(dx: int, dy: int, button_state: int = 0) -> bool:
    











    dll, _err = _x49eb()
    if dll is None:
        return False
    try:



        bs = int(button_state or 0)
        if bs:
            try:
                if bs & 0x01:
                    dll.DD_btn(1)
                    track_driver_button("dd", _afd('791v8Mq0'), True)
                if bs & 0x02:
                    dll.DD_btn(4)
                    track_driver_button("dd", _afd('7+V68Mq0'), True)
                if bs & 0x04:
                    dll.DD_btn(16)
                    track_driver_button("dd", _afd('7tJk8Mq0'), True)
                if bs & 0x08:
                    dll.DD_btn(64)
                    track_driver_button("dd", _afd('7+NE8eGB7xZy'), True)
                if bs & 0x10:
                    dll.DD_btn(256)
                    track_driver_button("dd", _afd('7/pH8N6a7xZy'), True)
            except Exception:
                pass
        st = int(dll.DD_movR(int(dx), int(dy)) or 0)
    except Exception:
        return False
    return int(st) == 1



_x9b25 = {
    _afd('791v8Mq0'):   (1, 2),
    _afd('7+V68Mq0'):   (4, 8),
    _afd('7tJk8Mq0'):   (16, 32),
    _afd('7+NE8eGB7xZy'): (64, 128),
    _afd('7/pH8N6a7xZy'): (256, 512),
}


_MBTN_TRACK_LOCK = threading.Lock()
_MBTN_HELD = {"dd": set(), "logi": set()}

# 与 keyboard_test 同款闸门: 只有本进程**真的**注入过鼠标键, 才允许在退出
# 兜底/全量释放里去加载 DD/罗技驱动。仅仅 import 本模块不得产生任何副作用。
_M_PROCESS_INJECTED = False


def mark_process_injected(flag: bool = True) -> None:
    global _M_PROCESS_INJECTED
    try:
        _M_PROCESS_INJECTED = bool(flag)
    except Exception:
        pass


def process_injected() -> bool:
    return bool(_M_PROCESS_INJECTED)


def get_mouse_dd_dll(force: bool = False):
    if not bool(force) and not bool(_M_PROCESS_INJECTED):
        return None
    try:
        dll, _err = _x49eb()
    except Exception:
        dll = None
    return dll


def track_driver_button(channel: str, value, is_down: bool) -> None:
    try:
        table = _MBTN_HELD.get(str(channel or ""))
        if table is None:
            return
        key = str(value or "").strip()
        if not key:
            return
        with _MBTN_TRACK_LOCK:
            if bool(is_down):
                table.add(key)
            else:
                table.discard(key)
    except Exception:
        pass


def get_held_driver_buttons() -> dict:
    try:
        with _MBTN_TRACK_LOCK:
            return {str(ch): sorted(t) for ch, t in _MBTN_HELD.items()}
    except Exception:
        return {}


def release_all_driver_buttons(full_sweep: bool = False, force: bool = False) -> int:
    if not bool(force) and not bool(_M_PROCESS_INJECTED):
        return 0
    try:
        with _MBTN_TRACK_LOCK:
            held = {str(ch): set(t) for ch, t in _MBTN_HELD.items()}
            for t in _MBTN_HELD.values():
                t.clear()
    except Exception:
        held = {}
    count = 0
    dll = get_mouse_dd_dll(bool(force))
    if dll is not None:
        codes = set()
        try:
            for name in (held.get("dd") or []):
                info = _x9b25.get(str(name))
                if info:
                    codes.add(int(info[1]))
            if full_sweep:
                for info in _x9b25.values():
                    codes.add(int(info[1]))
        except Exception:
            pass
        for code in sorted(codes):
            try:
                dll.DD_btn(int(code))
                count += 1
            except Exception:
                pass
    try:
        logi = _x0ad4.get(_afd('bgal'))
    except Exception:
        logi = None
    if logi is not None:
        names = set(str(n) for n in (held.get("logi") or []))
        if full_sweep:
            try:
                names.update(str(n) for n in _x06a9.keys())
            except Exception:
                pass
        for name in sorted(names):
            info = _x06a9.get(str(name))
            if info is None:
                continue
            try:
                import ctypes
                fn = getattr(logi, _afd('ZwW8ajtFc/I='), None)
                if not callable(fn):
                    continue
                try:
                    fn.argtypes = [ctypes.c_int]
                    fn.restype = ctypes.c_int
                except Exception:
                    pass
                fn(int(info[0]))
                count += 1
            except Exception:
                pass
    return int(count)


def _mbtn_atexit_release():
    if not bool(_M_PROCESS_INJECTED):
        return
    try:
        release_all_driver_buttons(True)
    except Exception:
        pass


try:
    import atexit as _x4f2a
    _x4f2a.register(_mbtn_atexit_release)
except Exception:
    pass


def _x2d74(key_name: str, is_down: bool) -> bool:
    dll, _err = _x49eb()
    if dll is None:
        return False
    info = _x9b25.get(str(key_name or "").strip())
    if info is None:
        return False
    code = int(info[0] if bool(is_down) else info[1])
    try:
        st = int(dll.DD_btn(int(code)) or 0)
    except Exception:
        st = 0
    if int(st) == 1:
        mark_process_injected(True)
        try:
            track_driver_button("dd", str(key_name or "").strip(), bool(is_down))
        except Exception:
            pass
        return True
    if not bool(is_down):
        try:
            release_all_driver_buttons(True)
        except Exception:
            pass
    return False


def _xa9a4(delta: int) -> bool:
    dll, _err = _x49eb()
    if dll is None:
        return False
    try:
        st = int(dll.DD_whl(int(delta)) or 0)
        mark_process_injected(True)
    except Exception:
        return False
    return int(st) == 1










_x0ad4 = {_afd('bgal'): None, _afd('ZQE='): None, _afd('bxi7'): "", _afd('YQOnfQ=='): ""}


def _x9d23(dx: int, dy: int) -> bool:
    
    dll = _x0ad4.get(_afd('bgal'))
    if dll is None:
        if not _x4e16()[0]:
            return False
        dll = _x0ad4.get(_afd('bgal'))
    if dll is None:
        return False
    moveR = getattr(dll, _afd('ZwW/fAw='), None)
    if not callable(moveR):
        return False
    try:
        moveR.argtypes = [ctypes.c_int, ctypes.c_int]
        moveR.restype = ctypes.c_int
    except Exception:
        pass
    try:
        st = int(moveR(int(dx), int(dy)) or 0)
    except Exception:
        return False
    return int(st) == 1


def _x047c(x: int, y: int) -> bool:
    





    if not sys.platform.startswith(_afd('fQOn')):
        return False
    cur = _x4195()
    if cur is None:
        return False
    for _ in range(4):
        dx = int(x) - int(cur[0])
        dy = int(y) - int(cur[1])
        if abs(dx) <= 2 and abs(dy) <= 2:
            return True
        if not _x9d23(int(dx), int(dy)):
            return False
        nxt = _x4195()
        if nxt is None:
            return False
        if nxt == cur:

            return False
        cur = nxt
    return abs(int(cur[0]) - int(x)) <= 2 and abs(int(cur[1]) - int(y)) <= 2




_x06a9 = {
    _afd('791v8Mq0'):   (1, 1),
    _afd('7+V68Mq0'):   (2, 2),
    _afd('7tJk8Mq0'):   (3, 3),
    _afd('7+NE8eGB7xZy'): (4, 4),
    _afd('7/pH8N6a7xZy'): (5, 5),
}


def _xca36(key_name: str, is_down: bool) -> bool:
    dll = _x0ad4.get(_afd('bgal'))
    if dll is None:
        if not _x4e16()[0]:
            return False
        dll = _x0ad4.get(_afd('bgal'))
    if dll is None:
        return False
    info = _x06a9.get(str(key_name or "").strip())
    if info is None:
        return False
    fn_name = _afd('ZwW8ajtFYu2r4w==') if bool(is_down) else _afd('ZwW8ajtFc/I=')
    fn = getattr(dll, fn_name, None)
    if not callable(fn):
        return False
    try:
        fn.argtypes = [ctypes.c_int]
        fn.restype = ctypes.c_int
    except Exception:
        pass
    btn = int(info[0])
    try:
        st = int(fn(int(btn)) or 0)
    except Exception:
        st = 0
    if int(st) == 1:
        mark_process_injected(True)
        try:
            track_driver_button("logi", str(key_name or "").strip(), bool(is_down))
        except Exception:
            pass
        return True
    if not bool(is_down):
        try:
            release_all_driver_buttons(True)
        except Exception:
            pass
    return False


def _xa14e(delta: int) -> bool:
    
    dll = _x0ad4.get(_afd('bgal'))
    if dll is None:
        if not _x4e16()[0]:
            return False
        dll = _x0ad4.get(_afd('bgal'))
    if dll is None:
        return False
    sc = getattr(dll, _afd('eQm7djJ2'), None)
    if not callable(sc):
        return False
    try:
        sc.argtypes = [ctypes.c_int]
        sc.restype = ctypes.c_int
    except Exception:
        pass
    try:
        st = int(sc(int(delta)) or 0)
    except Exception:
        return False
    return int(st) == 1


def _x4e16():
    


    if not sys.platform.startswith(_afd('fQOn')):
        return (None, _afd('ZAW9RilzaOaz+nI='))
    try:
        ok = _x0ad4.get(_afd('ZQE='), None)
    except Exception:
        ok = None
    if ok is True:
        try:
            return (_x0ad4.get(_afd('bgal'), None), "")
        except Exception:
            return (None, _afd('ZgWucAFpcuOo6F4e6oPviw=='))
    if ok is False:
        try:
            return (None, str(_x0ad4.get(_afd('bxi7'), "") or _afd('ZgWucAFzaOuo0mca8Z3lnQ==')))
        except Exception:
            return (None, _afd('ZgWucAFzaOuo0mca8Z3lnQ=='))

    try:
        import ctypes
    except Exception as e:
        _x0ad4[_afd('ZQE=')] = False
        _x0ad4[_afd('bxi7')] = f"ctypes_import_failed:{e}"
        return (None, _afd('aR6waTtpWeux/W4J7K7mmL/d5UY='))

    base = ""
    try:
        base = os.path.join(_x52e7(), _afd('RgOr'), _afd('RwW8ajtZaeyo/24XtZzhkLg='))
    except Exception:
        base = ""
    candidates = [
        (_afd('ZgWucCp/Zery6XMS7pTy'), os.path.join(base, _afd('ZgWucCp/Zery6XMS7pTy17Ld7A=='))),
        (_afd('bQK8ewF+Y/S17mQ='),     os.path.join(base, _afd('bQK8ewF+Y/S17mRV/J3s'))),
    ]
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


        for name in (_afd('ZwW/fAw='), _afd('ZwW8ajtFYu2r4w=='), _afd('ZwW8ajtFc/I='), _afd('eQm7djJ2')):
            if getattr(dll, name, None) is None:
                last_err = f"missing_mouse_api:{kind}:{name}"
                break
        else:

            device_open = getattr(dll, _afd('bg+/cD1/We2s6G8='), None)
            if not callable(device_open):
                last_err = f"missing_device_open:{kind}"
                continue
            try:
                device_open.argtypes = []
                device_open.restype = ctypes.c_int
            except Exception:
                pass
            try:
                ret = int(device_open() or 0)
            except Exception as e:
                last_err = f"device_open_failed:{kind}:{e}"
                continue
            if int(ret) != 1:
                last_err = f"device_open_return:{kind}:{ret}"
                continue

            _x0ad4[_afd('bgal')] = dll
            _x0ad4[_afd('ZQE=')] = True
            _x0ad4[_afd('bxi7')] = ""
            _x0ad4[_afd('YQOnfQ==')] = str(kind)
            return (dll, "")

    _x0ad4[_afd('ZQE=')] = False
    _x0ad4[_afd('bxi7')] = str(last_err or _afd('ZgWucAFzaOuo0mca8Z3lnQ=='))
    return (None, str(last_err or _afd('ZgWucAFzaOuo0mca8Z3lnQ==')))


_x91fe = threading.Lock()


def ensure_mouse_logi_initialized() -> bool:
    
    try:
        ok = _x0ad4.get(_afd('ZQE='), None)
    except Exception:
        ok = None
    if ok is not None:
        return bool(_x0ad4.get(_afd('bgal'), None) is not None)
    with _x91fe:
        try:
            ok = _x0ad4.get(_afd('ZQE='), None)
        except Exception:
            ok = None
        if ok is None:
            _x4e16()
    try:
        return bool(_x0ad4.get(_afd('bgal'), None) is not None)
    except Exception:
        return False




def _send_mouse_move_foreground_inject(x: int, y: int, inject_mode: str, time_val: int = 0, button_state: int = 0) -> bool:
    






    mode = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()
    tv = int(time_val or 0)
    bs = int(button_state or 0)
    if mode == _afd('QiON8Per4wh0'):
        if _xf759(int(x), int(y)):
            return True
        return _send_mouse_move_foreground(int(x), int(y), tv)
    if mode == _afd('7dde/9Sa7yttaIvT'):
        if _x047c(int(x), int(y)):
            return True
        return _send_mouse_move_foreground(int(x), int(y), tv)
    if mode == _afd('4vNT/9WF7yttaIvT'):








        return _send_mouse_move_foreground(int(x), int(y), tv)
    return _send_mouse_move_foreground(int(x), int(y), tv)


def _send_mouse_relative_foreground_inject(dx: int, dy: int, inject_mode: str, time_val: int = 0, button_state: int = 0) -> bool:
    




    mode = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()
    tv = int(time_val or 0)
    bs = int(button_state or 0)
    if mode == _afd('QiON8Per4wh0'):


        if _x5a87(int(dx), int(dy), int(bs)):
            return True
        return _send_mouse_relative_foreground(int(dx), int(dy), tv)
    if mode == _afd('7dde/9Sa7yttaIvT'):
        if _x9d23(int(dx), int(dy)):
            return True
        return _send_mouse_relative_foreground(int(dx), int(dy), tv)
    if mode == _afd('4vNT/9WF7yttaIvT'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_mouse_move_ic
        except Exception:
            send_mouse_move_ic = None
        if send_mouse_move_ic is not None:
            sent_ic = False
            try:
                sent_ic = bool(send_mouse_move_ic(int(dx), int(dy), bs))
            except TypeError:

                try:
                    sent_ic = bool(send_mouse_move_ic(int(dx), int(dy)))
                except Exception:
                    sent_ic = False
            except Exception:
                sent_ic = False
            if sent_ic:
                return True
        return _send_mouse_relative_foreground(int(dx), int(dy), tv)
    return _send_mouse_relative_foreground(int(dx), int(dy), tv)






_BTN_EN_TO_CN = {
    _afd('Zg+vbQ=='): _afd('791v8Mq0'), _afd('eAOucSo='): _afd('7+V68Mq0'), _afd('ZwOtfTJ/'): _afd('7tJk8Mq0'),
    _afd('cls='): _afd('7+NE8eGB7xZy'), _afd('clg='): _afd('7/pH8N6a7xZy'),
    _afd('Zgi8bSp1aA=='): _afd('791v8Mq0'), _afd('eAi8bSp1aA=='): _afd('7+V68Mq0'), _afd('Zwi8bSp1aA=='): _afd('7tJk8Mq0'),
    _afd('cgi8bSp1aLM='): _afd('7+NE8eGB7xZy'), _afd('cgi8bSp1aLA='): _afd('7/pH8N6a7xZy'),
}




_xe961 = {
    _afd('ST6bVQ=='): _afd('ST6bVQ=='), _afd('SSWHTQxVSg=='): _afd('ST6bVQ=='), _afd('791vWgpISg=='): _afd('ST6bVQ=='), _afd('7+V6WgpISg=='): _afd('ST6bVQ=='),
    _afd('RimdSxI='): _afd('ST6bVQ=='), _afd('WCmdSxI='): _afd('ST6bVQ=='),
    _afd('WSKAXwo='): _afd('WSKAXwo='), _afd('791vShZTQNY='): _afd('WSKAXwo='), _afd('7+V6ShZTQNY='): _afd('WSKAXwo='),
    _afd('RjmBUBhO'): _afd('WSKAXwo='), _afd('WDmBUBhO'): _afd('WSKAXwo='),
    _afd('Syad'): _afd('Syad'), _afd('791vWBJO'): _afd('Syad'), _afd('7+V6WBJO'): _afd('Syad'), _afd('RiuFTQ=='): _afd('Syad'), _afd('WCuFTQ=='): _afd('Syad'),
}
_x1aca = {
    _afd('ST6bVQ=='): [0xA2, 0xA3],
    _afd('WSKAXwo='): [0xA0, 0xA1],
    _afd('Syad'): [0xA4],
}
_x4c8f = {_afd('ST6bVQ=='): 0x0008, _afd('WSKAXwo='): 0x0004, _afd('Syad'): 0x0010}


def _x10fd(key_name):
    
    raw = str(key_name or "").strip()
    if not raw or _afd('IQ==') not in raw:
        return [], raw
    parts = [p.strip() for p in raw.split(_afd('IQ==')) if p.strip()]
    mods = []
    rest = []
    for p in parts:
        norm = _xe961.get(str(p).upper(), None)
        if norm is not None and norm not in mods:
            mods.append(norm)
        else:
            rest.append(p)
    return mods, _afd('IQ==').join(rest)


def _x90a2(mods, is_down: bool, inject_mode: str) -> None:
    
    try:
        from mainapp.worker.shibiecesi import keyboard_test as _kbd
    except Exception:
        return
    fn = getattr(_kbd, _afd('VRmsdzpFbeel0mcU6pTni7nE7kbtzC5qbwm9'), None)
    if not callable(fn):
        fn = getattr(_kbd, _afd('VRmsdzpFbeel0mcU6pTni7nE7kY='), None)
    if not callable(fn):
        return
    for m in mods:
        for vk in _x1aca.get(m, []):
            try:
                fn(int(vk), bool(is_down), str(inject_mode))
            except Exception:
                pass


def _xd6b7(hwnd: int, mods, is_down: bool, inject_mode: str) -> None:
    
    try:
        from mainapp.worker.shibiecesi import keyboard_test as _kbd
    except Exception:
        return
    fn = getattr(_kbd, _afd('VRmsdzpFbeel0mMa+5rni7nE7kY='), None)
    if not callable(fn):
        return
    for m in mods:
        for vk in _x1aca.get(m, []):
            try:
                fn(int(hwnd), int(vk), bool(is_down), str(inject_mode))
            except Exception:
                pass


def _send_mouse_button_foreground_inject(key_name: str, is_down: bool, inject_mode: str) -> bool:
    

    mode = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()

    key_name = _BTN_EN_TO_CN.get(str(key_name or "").strip().lower(), key_name)
    mods, key_name = _x10fd(key_name)
    if mods:
        _x90a2(mods, bool(is_down), mode)
    if mode == _afd('QiON8Per4wh0'):
        if _x2d74(str(key_name), bool(is_down)):
            return True
    if mode == _afd('4vNT/9WF7yttaIvT'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_mouse_button_ic
        except Exception:
            send_mouse_button_ic = None
        if send_mouse_button_ic is not None:
            _ic_btn_map = {_afd('Rii8bSp1aA=='):_afd('Zg+vbQ=='),_afd('WCi8bSp1aA=='):_afd('eAOucSo='),_afd('Ryi8bSp1aA=='):_afd('ZwOtfTJ/'),_afd('Uii8bSp1aLM='):_afd('cls='),_afd('Uii8bSp1aLA='):_afd('clg='),_afd('791v8Mq0'):_afd('Zg+vbQ=='),_afd('7+V68Mq0'):_afd('eAOucSo='),_afd('7tJk8Mq0'):_afd('ZwOtfTJ/')}
            btn = _ic_btn_map.get(str(key_name or "").strip())
            if btn is not None:
                try:
                    if bool(send_mouse_button_ic(btn, bool(is_down))):
                        return True
                except Exception:
                    pass
        return _send_mouse_button_foreground(str(key_name), bool(is_down))

        return _send_mouse_button_foreground(str(key_name), bool(is_down))
    if mode == _afd('7dde/9Sa7yttaIvT'):
        if _xca36(str(key_name), bool(is_down)):
            return True
        return _send_mouse_button_foreground(str(key_name), bool(is_down))
    return _send_mouse_button_foreground(str(key_name), bool(is_down))


def _send_mouse_wheel_foreground_inject(delta: int, inject_mode: str) -> bool:
    
    mode = str(inject_mode or _afd('7PNn8N6A7xZyZL3b')).strip()
    if mode == _afd('QiON8Per4wh0'):
        if _xa9a4(int(delta)):
            return True
    if mode == _afd('4vNT/9WF7yttaIvT'):
        try:
            from mainapp.worker.shibiecesi.interception_driver import send_mouse_wheel_ic
        except Exception:
            send_mouse_wheel_ic = None
        if send_mouse_wheel_ic is not None:
            try:
                if bool(send_mouse_wheel_ic(int(delta))):
                    return True
            except Exception:
                pass
        return bool(_x98f8(0, 0, int(_xd05f), int(delta)))

        return bool(_x98f8(0, 0, int(_xd05f), int(delta)))
    if mode == _afd('7dde/9Sa7yttaIvT'):
        if _xa14e(int(delta)):
            return True
        return bool(_x98f8(0, 0, int(_xd05f), int(delta)))
    return bool(_x98f8(0, 0, int(_xd05f), int(delta)))










_x89a8 = 0.002
_xcbbd = 0.0001





try:
    from mainapp.zujian.highres import highres_sleep_s as _highres_sleep_s
except Exception:
    _highres_sleep_s = None


def _precise_sleep_s(seconds: float, stop_evt: _afd('fgK7fD9+b+y7o0QN/Z/02aqRzk3cwA==') = None) -> bool:
    



    if _highres_sleep_s is not None:
        try:
            return bool(_highres_sleep_s(
                seconds,
                should_stop=(stop_evt.is_set if stop_evt is not None else None),
            ))
        except Exception:
            pass
    if seconds <= 0:
        return True
    try:

        if seconds < _x89a8:
            target = time.perf_counter() + float(seconds)
            while True:
                if stop_evt is not None and stop_evt.is_set():
                    return False
                if time.perf_counter() >= target:
                    return True

                time.sleep(_xcbbd)

        sleep_part = float(seconds) - _x89a8
        if sleep_part > 0:
            time.sleep(sleep_part)

        target = time.perf_counter() + _x89a8
        while True:
            if stop_evt is not None and stop_evt.is_set():
                return False
            if time.perf_counter() >= target:
                return True
            time.sleep(_xcbbd)
    except Exception:
        return True


def _precise_sleep_ms(ms: float, stop_evt: _afd('fgK7fD9+b+y7o0QN/Z/02aqRzk3cwA==') = None) -> bool:
    try:
        return _precise_sleep_s(float(ms) / 1000.0, stop_evt)
    except Exception:
        return True




def _xd611(hwnd: int) -> bool:
    if not sys.platform.startswith(_afd('fQOn')):
        return False
    try:
        h = int(hwnd)
    except Exception:
        return False
    if h <= 0:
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

        try:
            user32.ShowWindow(wintypes.HWND(h), 5)
        except Exception:
            pass
        try:
            cur_tid = int(kernel32.GetCurrentThreadId())
        except Exception:
            cur_tid = 0
        try:
            target_tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(h), None))
        except Exception:
            target_tid = 0
        try:
            user32.AttachThreadInput(wintypes.DWORD(cur_tid), wintypes.DWORD(target_tid), True)
        except Exception:
            pass
        try:
            user32.SetForegroundWindow(wintypes.HWND(h))
        except Exception:
            pass
        try:
            user32.BringWindowToTop(wintypes.HWND(h))
        except Exception:
            pass
        try:
            user32.AttachThreadInput(wintypes.DWORD(cur_tid), wintypes.DWORD(target_tid), False)
        except Exception:
            pass
        return True
    except Exception:
        return False




def _x45c0(inject_mode: str) -> str:
    s = str(inject_mode or "").strip()
    if s == _afd('QiON8Per4wh0'):
        try:
            ok = _x9f50.get(_afd('ZQE='), None)
        except Exception:
            ok = None
        if ok is True:
            try:
                err = str(_x9f50.get(_afd('bxi7'), "") or "")
            except Exception:
                err = ""
            if _afd('aAW7azFtY+Y=') in err:
                return _afd('7Nlh/Nu/4Cp9aJ/wotHIsJJYKZNXL+jvtuIsruz/jCI0MLxb/JXokLKHsBaClW5kZgYmpdL/og87GamSDF9nYk5UD4dUOsTvtuM=')
            return _afd('7Nlh/Nu/4Cp9aJ/wotHIsJJYKZNXL+jvtuIsruz/jCI0MLxb/JXokLKHsBaClW5kZgYmpdc=')
        try:
            err = str(_x9f50.get(_afd('bxi7'), "") or "")
        except Exception:
            err = ""
        if not err:
            return _afd('7Nlh/Nu/4Cp9aJ/wotHIsJJYKZNXL+jvtuIvhfT/jh85KoqeFGdvRV8=')
        return f"注入模型: HID驱动（加载失败: {err}）"
    if s == _afd('7dde/9Sa7yttaIvT'):
        try:
            ok = _x0ad4.get(_afd('ZQE='), None)
        except Exception:
            ok = None
        if ok is True:
            try:
                kind = str(_x0ad4.get(_afd('YQOnfQ=='), "") or "")
            except Exception:
                kind = ""
            if kind:
                return f"注入模型: 罗技驱动（{kind}，device_open OK）"
            return _afd('7Nlh/Nu/4Cp9aJ/wotFnREFXCqJbDPHlgMImpdb/sTA5B6GTJUxvRV8=')
        try:
            err = str(_x0ad4.get(_afd('bxi7'), "") or "")
        except Exception:
            err = ""
        if not err:
            return _afd('7Nlh/Nu/4Cp9aJ/wotFnREFXCqJbDPHlgMImpdb8mig5BZyeP3pldUBePKs=')
        return f"注入模型: 罗技驱动（加载失败: {err}）"
    return ""








_x132a = 100


class MouseExecutionTestWindow(QDialog):
    def __init__(self, settings_dialog=None, parent=None):
        super().__init__(parent)
        self._settings = settings_dialog
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
        self._hotkey_registered = False
        self._hotkey_id = 0x4D01
        self._bg_pressed_key = None

        self._bg_combo_mods: list = []
        self._target_count = None
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0


        self._stat_press_us = 0
        self._stat_press_count = 0
        self._stat_press_min_us = 0
        self._stat_press_max_us = 0

        self._last_press_us = 0

        self.setWindowTitle(_afd('49Zp//6d4At7ZaD3fkQLEXkk'))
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
        self.btn_start = QPushButton(_afd('79ZJ/PmR'))
        self.btn_start.setFixedWidth(84)
        try:
            self.btn_start.setCheckable(True)
            self.btn_start.setChecked(False)
        except Exception:
            pass
        self.interval_lab = QLabel(_afd('7N9C8fGP7xVoZJvvsJzz0A=='))
        self.interval_edit = QLineEdit()
        self.interval_edit.setFixedWidth(90)
        try:
            self.interval_edit.setPlaceholderText(_afd('Pw=='))
        except Exception:
            pass
        self.count_lab = QLabel(_afd('7N9C8fGP4C59a5TL'))
        self.count_edit = QLineEdit()
        self.count_edit.setFixedWidth(90)
        try:
            self.count_edit.setPlaceholderText(_afd('7tJE/P+xO2ZkDebgLA=='))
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

        settings_group = QGroupBox(_afd('7ONu8f+W7ixiarzV'))
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(6)
        self.settings_view = QPlainTextEdit()
        self.settings_view.setReadOnly(True)
        settings_layout.addWidget(self.settings_view, 1)
        settings_group.setLayout(settings_layout)
        root.addWidget(settings_group, 0)

        term_group = QGroupBox(_afd('7ONu8f+W4TlPa5/n'))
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
                _afd('WzqleDd0Uuek+UQf8YX72bTQ40nV1y91ZA7zOX0qYrPtvDZAuJLvlbnDugKRxnlkOw7wIn54afC46HNBuMDwgfbC707bwWAjOVr6L21+PaK+4nMf/YOti7fV6VfBn2A2ehLyOS57Yua142ZBuMfwge2R5k3c0W1mawegdScgJqWf4m8I953hivGdoAXxyjVyYw+7ORB/caXwrWwU9p7zibfS5RmS1iVsbwm9cDF0K+C97moc6p71l7Kc403eyjI6Kkn7L2p8MbrnrXw='))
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
            self.btn_start.toggled.connect(lambda on: self.btn_start.setText(_afd('7+tV//O4') if on else _afd('79ZJ/PmR')))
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
            self.count_edit.setText(_afd('OFo='))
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
        if not sys.platform.startswith(_afd('fQOn')):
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
            if getattr(self, _afd('VR6gdDto'), None) is not None and self._timer.isActive():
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
            self._run_session_id = int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) + 1
        except Exception:
            self._run_session_id = 0
        try:
            self._bg_pressed_key = None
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
            self._run_session_id = int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) + 1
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
        self._stat_press_us = 0
        self._stat_press_count = 0
        self._stat_press_min_us = 0
        self._stat_press_max_us = 0
        self.term_view.clear()
        try:
            self._bg_pressed_key = None
        except Exception:
            pass
        self._refresh_settings_view()
        self._append_term(_afd('79ZJ/PmR4At7ZaD3fkQLEXkk'))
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
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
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
            self._run_session_id = int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) + 1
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
            self._release_background_pressed_key()
        except Exception:
            pass
        try:
            btn = getattr(self, _afd('aB6nRi1uZ/Co'), None)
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
                btn.setText(_afd('79ZJ/PmR'))
            except Exception:
                pass
        self._append_term(_afd('7+tV//O44At7ZaD3fkQLEXkk'))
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
            avg_ms = 0.0 if total <= 0 else (float(self._stat_cost_s) * 1000.0 / float(total))
        except Exception:
            avg_ms = 0.0
        try:
            press_count = int(self._stat_press_count)
        except Exception:
            press_count = 0
        try:
            if press_count > 0:
                avg_press_us = float(self._stat_press_us) / float(press_count)
            else:
                avg_press_us = 0.0
        except Exception:
            avg_press_us = 0.0
        try:
            press_min_us = int(self._stat_press_min_us)
        except Exception:
            press_min_us = 0
        try:
            press_max_us = int(self._stat_press_max_us)
        except Exception:
            press_max_us = 0
        try:
            self._append_term(self._separator_line())
            self._append_term(_afd('7N9C8fGP4DNba4HA'))
            self._append_term(f"总次数: {total}")
            self._append_term(f"成功: {succ}")
            self._append_term(f"失败: {fail}")
            self._append_term(f"平均执行时长: {avg_ms:.3f}ms")

            if int(press_count) > 0:
                try:
                    self._append_term(
                        f"纯硬件按键耗时(按下→抬起): 平均 {avg_press_us:.1f}μs "
                        f"(min {int(press_min_us)}μs / max {int(press_max_us)}μs / n={int(press_count)})"
                    )
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._scroll_to_bottom()
        except Exception:
            pass
        self._update_status_label()

    def _release_background_pressed_key(self):
        sd = self._settings
        if sd is None:
            return
        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        try:
            inject_mode = str(sd.inject_mode_combo.currentText() or _afd('7PNn8N6A7xZyZL3b'))
        except Exception:
            inject_mode = _afd('7PNn8N6A7xZyZL3b')
        try:
            key = self._bg_pressed_key
        except Exception:
            key = None
        if not key:
            try:
                self._bg_pressed_key = None
            except Exception:
                pass
            return
        try:
            if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                hwnd = int(self._get_bound_hwnd() or 0)
                if hwnd > 0:
                    if str(key) in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')}:
                        pass
                    else:
                        _send_mouse_button_background(hwnd, str(key), False, 0, 0, _afd('7PNn8N6A7xZyZL3b'))
            else:
                if str(key) not in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')}:
                    _send_mouse_button_foreground_inject(str(key), False, str(inject_mode))
        except Exception:
            pass
        try:
            self._bg_pressed_key = None
        except Exception:
            pass

        try:
            held = list(getattr(self, _afd('VQiuRj11a+Cz0mwU/II='), None) or [])
        except Exception:
            held = []
        if held:
            try:
                if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                    hwnd = int(self._get_bound_hwnd() or 0)
                    if hwnd > 0:
                        _xd6b7(hwnd, held, False, str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                else:
                    _x90a2(held, False, str(inject_mode))
            except Exception:
                pass
            try:
                self._bg_combo_mods = []
            except Exception:
                pass



    def _load_initial_interval_ms(self) -> int:
        return 5

    def _parse_test_interval_ms(self) -> int:
        try:
            s = _x3e10(getattr(self, _afd('YwS9fCxsZ+6D6GUS7A=='), None)).strip()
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
            s = _x3e10(getattr(self, _afd('aQW8dypFY+a1+Q=='), None)).strip()
        except Exception:
            s = ""
        if not s:
            return None
        try:
            v = _x251e(s, 0)
        except Exception:
            return None
        v = int(v)
        if v <= 0:
            return None
        return int(v)

    def _request_stop(self):
        try:
            btn = getattr(self, _afd('aB6nRi1uZ/Co'), None)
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
                        btn.setText(_afd('79ZJ/PmR'))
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
        if not sys.platform.startswith(_afd('fQOn')):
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
        if not sys.platform.startswith(_afd('fQOn')):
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
            _hk_display = _afd('TFs=')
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
            return _afd('Jw==') * 60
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
                    line_w = int(fm.horizontalAdvance(_afd('Jw==') * mid))
                except Exception:
                    line_w = mid * 7
                if line_w <= avail:
                    best = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            return _afd('Jw==') * best
        except Exception:
            return _afd('Jw==') * 60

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
            if s and set(s) == {_afd('Jw==')} and len(s) >= 8:
                out_lines.append(new_sep)
            else:
                out_lines.append(s)
        new_text = _afd('AA==').join(out_lines)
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
        key = ""
        inject_mode = ""
        delay_ms = ""
        jitter_ms = ""
        hold_ms = ""
        gcd_ms = ""
        pan_amp = ""
        pan_jitter = ""
        move_coord = ""
        rand_x_min = ""
        rand_x_max = ""
        rand_y_min = ""
        rand_y_max = ""
        use_param = False

        try:
            input_mode = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            input_mode = ""
        try:
            exec_mode = str(sd.exec_mode_combo.currentText() or "")
        except Exception:
            exec_mode = ""
        try:
            key = str(sd.key_combo.currentText() or "")
        except Exception:
            key = ""
        try:
            inject_mode = str(sd.inject_mode_combo.currentText() or "")
        except Exception:
            inject_mode = ""
        try:
            delay_ms = str(sd.delay_le.text() or "")
        except Exception:
            delay_ms = ""
        try:
            jitter_ms = str(getattr(sd, _afd('bg+leCdFbOuo+WQJx4LskLLU8g=='), None).value() if getattr(sd, _afd('bg+leCdFbOuo+WQJx4LskLLU8g=='), None) is not None else 0)
        except Exception:
            try:
                jitter_ms = str(getattr(sd, _afd('bg+leCdFbOuo+WQJx53l'), None).text() or "")
            except Exception:
                jitter_ms = ""
        try:
            hold_ms = str(sd.hold_le.text() or "")
        except Exception:
            hold_ms = ""
        try:
            gcd_ms = str(sd.gcd_le.text() or "")
        except Exception:
            gcd_ms = ""
        pan_px = _afd('Og==')
        try:
            pan_px = str(sd.pan_amp_le.value())
        except Exception:
            pan_px = ""
        jitter_px = _afd('Og==')
        try:
            jitter_px = str(sd.jitter_le.value())
        except Exception:
            jitter_px = ""
        pan_mode = _afd('79N6/+WL4SVnaIvT')
        try:
            pan_mode = str(sd.pan_mode_combo.currentText() or _afd('79N6/+WL4SVnaIvT'))
        except Exception:
            pan_mode = _afd('79N6/+WL4SVnaIvT')
        pan_speed = str(int(compute_default_smooth_speed()))
        try:
            pan_speed = str(sd.pan_speed_slider.value())
        except Exception:
            pan_speed = ""
        try:
            move_coord = str(sd.move_coord_le.text() or "")
        except Exception:
            move_coord = ""
        try:
            rand_x_min = str(sd.rand_offset_x_min_le.text() or "")
        except Exception:
            rand_x_min = ""
        try:
            rand_x_max = str(sd.rand_offset_x_max_le.text() or "")
        except Exception:
            rand_x_max = ""
        try:
            rand_y_min = str(sd.rand_offset_y_min_le.text() or "")
        except Exception:
            rand_y_min = ""
        try:
            rand_y_max = str(sd.rand_offset_y_max_le.text() or "")
        except Exception:
            rand_y_max = ""
        try:
            use_param = bool(sd.param_in_cb.isChecked())
        except Exception:
            use_param = False

        try:
            move_mode_disp = str(sd.move_mode_combo.currentText() or _afd('4/1j/tCq'))
        except Exception:
            move_mode_disp = _afd('4/1j/tCq')
        if move_mode_disp not in (_afd('4/1j/tCq'), _afd('79N6/+WL')):
            move_mode_disp = _afd('4/1j/tCq')
        try:
            move_smooth_disp = str(int(sd.move_smooth_slider.value()))
        except Exception:
            move_smooth_disp = str(int(compute_default_smooth_speed()))
        try:
            move_random_traj_disp = bool(sd.move_random_traj_cb.isChecked())
        except Exception:
            move_random_traj_disp = False

        bound_hwnd = ""
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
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

        is_pan = str(exec_mode) in {_afd('791v/NGp7iVaZabp'), _afd('7tJD/eaR7iVaZabp')}
        is_wheel = str(key) in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')}

        lines = []
        lines.append(f"输入模式: {input_mode}")
        lines.append(f"执行方式: {exec_mode}")
        lines.append(f"按键: {key}")
        lines.append(f"注入模型: {inject_mode}")
        if delay_ms.strip():
            lines.append(f"延迟ms: {delay_ms.strip()}")
        if str(jitter_ms).strip():
            lines.append(f"延迟抖动ms: {str(jitter_ms).strip()}")
        if hold_ms.strip() and str(exec_mode) in {_afd('7+dc/Nmh'), _afd('7+VF/Nmh')} and not is_wheel:
            lines.append(f"长按时长ms: {hold_ms.strip()}")
        if gcd_ms.strip():
            lines.append(f"GCDms: {gcd_ms.strip()}")
        if is_pan:
            lines.append(f"平移像素: {pan_px}px")
            lines.append(f"抖动像素: {jitter_px}px")
            lines.append(f"转动模式: {pan_mode}")
            if str(pan_mode) == _afd('79N6/+WL4SVnaIvT'):
                lines.append(f"平移速度: {pan_speed}步/秒")
            try:
                hold_lmb_disp = bool(sd.hold_lmb_cb.isChecked())
                hold_rmb_disp = bool(sd.hold_rmb_cb.isChecked())
            except Exception:
                hold_lmb_disp, hold_rmb_disp = False, False
            if hold_lmb_disp or hold_rmb_disp:
                hold_parts = []
                if hold_lmb_disp:
                    hold_parts.append(_afd('791v8Mq0'))
                if hold_rmb_disp:
                    hold_parts.append(_afd('7+V68Mq0'))
                lines.append(f"按住按键: {'+'.join(hold_parts)}")
        if str(key) in {_afd('791v8Mq0'), _afd('7+V68Mq0')} and not is_pan:
            lines.append(f"移动坐标: {move_coord or '(未填,使用当前鼠标位置)'}")
            lines.append(f"使用传入参数: {'是' if use_param else '否'}")
            lines.append(f"移动方式: {move_mode_disp}")
            if str(move_mode_disp) == _afd('79N6/+WL'):
                lines.append(f"平滑度: {move_smooth_disp}步/秒")
                lines.append(f"随机轨迹: {'是' if move_random_traj_disp else '否'}")
            lines.append(f"X轴偏移: [{rand_x_min or '0'}, {rand_x_max or '0'}]px")
            lines.append(f"Y轴偏移: [{rand_y_min or '0'}, {rand_y_max or '0'}]px")
        if bound_hwnd:
            lines.append(f"绑定窗口: {bound_hwnd}")
        lines.append(f"测试间隔: {interval_ms}ms")
        return _afd('AA==').join(lines)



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

    def _read_params(self):
        


        sd = self._settings
        _default_smooth_speed = int(compute_default_smooth_speed())
        _smooth_speed_max = int(get_smooth_speed_max())
        out = {
            _afd('YwS5bCpFa+246A=='): "",
            _afd('bxKsegF3aea5'): "",
            _afd('YQ+w'): _afd('791v8Mq0'),
            _afd('YwSjfD1uWe+z6WQ='): _afd('7PNn8N6A7xZyZL3b'),
            _afd('bg+leCdFa/E='): 0,
            _afd('YAO9bTtoWe+v'): 0,
            _afd('YgWlfQF3dQ=='): 0,
            _afd('bQmtRjNp'): 0,
            _afd('egunRi5zfuew/g=='): 0,
            _afd('YAO9bTtoWfK19WQX6w=='): 0,
            _afd('egunRjN1Yuc='): _afd('79N6/+WL4SVnaIvT'),
            _afd('egunRi1qY+e4'): _default_smooth_speed,
            _afd('fxmsRi57dOOx'): False,
            _afd('ZwW/fAFi'): 0,
            _afd('ZwW/fAFj'): 0,
            _afd('ZwW/fAF5ae2u6V4I/YU='): False,
            _afd('eAunfQFiWe+14w=='): 0,
            _afd('eAunfQFiWe+99Q=='): 0,
            _afd('eAunfQFjWe+14w=='): 0,
            _afd('eAunfQFjWe+99Q=='): 0,
            _afd('ZwW/fAF3aea5'): _afd('4/1j/tCq'),
            _afd('ZwW/fAFpa+2z+Wk='): _default_smooth_speed,
            _afd('ZwW/fAFoZ+y44mwk7IPhkw=='): False,
            _afd('7OZA/eOV4zV6ZJXV'): False,
            _afd('7OZA/eOV4w1vZJXV'): False,
        }
        if sd is None:
            return out
        try:
            out[_afd('YwS5bCpFa+246A==')] = str(sd.input_mode_combo.currentText() or "")
        except Exception:
            pass
        try:
            out[_afd('bxKsegF3aea5')] = str(sd.exec_mode_combo.currentText() or "")
        except Exception:
            pass
        try:
            out[_afd('YQ+w')] = str(sd.key_combo.currentText() or _afd('791v8Mq0'))
        except Exception:
            pass
        try:
            out[_afd('YwSjfD1uWe+z6WQ=')] = str(sd.inject_mode_combo.currentText() or _afd('7PNn8N6A7xZyZL3b'))
        except Exception:
            pass
        out[_afd('bg+leCdFa/E=')] = int(_x423b(sd.delay_le, 0))
        try:
            jl = getattr(sd, _afd('bg+leCdFbOuo+WQJx4LskLLU8g=='), None)
            out[_afd('YAO9bTtoWe+v')] = int(jl.value()) if jl is not None else 0
        except Exception:
            out[_afd('YAO9bTtoWe+v')] = 0
        out[_afd('YgWlfQF3dQ==')] = int(_x423b(sd.hold_le, 0))
        out[_afd('bQmtRjNp')] = int(_x423b(sd.gcd_le, 0))
        try:
            out[_afd('egunRi5zfuew/g==')] = int(sd.pan_amp_le.value())
        except Exception:
            pass
        try:
            out[_afd('YAO9bTtoWfK19WQX6w==')] = int(sd.jitter_le.value())
        except Exception:
            pass
        try:
            _pm = str(sd.pan_mode_combo.currentText() or _afd('79N6/+WL4SVnaIvT'))
        except Exception:
            _pm = _afd('79N6/+WL4SVnaIvT')
        if _pm not in (_afd('79N6/+WL4SVnaIvT'), _afd('4/1j/tCq')):
            _pm = _afd('79N6/+WL4SVnaIvT')
        out[_afd('egunRjN1Yuc=')] = _pm
        try:
            out[_afd('egunRi1qY+e4')] = int(sd.pan_speed_slider.value())
        except Exception:
            pass
        try:
            out[_afd('fxmsRi57dOOx')] = bool(sd.param_in_cb.isChecked())
        except Exception:
            pass
        try:
            move_text = str(sd.move_coord_le.text() or "").strip()
            mx, my = _x4666(move_text)
            out[_afd('ZwW/fAFi')] = int(mx)
            out[_afd('ZwW/fAFj')] = int(my)
            out[_afd('ZwW/fAF5ae2u6V4I/YU=')] = bool(move_text)
        except Exception:
            pass
        out[_afd('eAunfQFiWe+14w==')] = int(_x423b(sd.rand_offset_x_min_le, 0))
        out[_afd('eAunfQFiWe+99Q==')] = int(_x423b(sd.rand_offset_x_max_le, 0))
        out[_afd('eAunfQFjWe+14w==')] = int(_x423b(sd.rand_offset_y_min_le, 0))
        out[_afd('eAunfQFjWe+99Q==')] = int(_x423b(sd.rand_offset_y_max_le, 0))

        try:
            mm = str(sd.move_mode_combo.currentText() or _afd('4/1j/tCq'))
        except Exception:
            mm = _afd('4/1j/tCq')
        if mm not in (_afd('4/1j/tCq'), _afd('79N6/+WL')):
            mm = _afd('4/1j/tCq')
        out[_afd('ZwW/fAF3aea5')] = mm
        try:
            out[_afd('ZwW/fAFpa+2z+Wk=')] = max(1, min(int(_smooth_speed_max), int(sd.move_smooth_slider.value())))
        except Exception:
            out[_afd('ZwW/fAFpa+2z+Wk=')] = int(_default_smooth_speed)
        try:
            out[_afd('ZwW/fAFoZ+y44mwk7IPhkw==')] = bool(sd.move_random_traj_cb.isChecked())
        except Exception:
            out[_afd('ZwW/fAFoZ+y44mwk7IPhkw==')] = False

        try:
            out[_afd('7OZA/eOV4zV6ZJXV')] = bool(sd.hold_lmb_cb.isChecked())
        except Exception:
            out[_afd('7OZA/eOV4zV6ZJXV')] = False
        try:
            out[_afd('7OZA/eOV4w1vZJXV')] = bool(sd.hold_rmb_cb.isChecked())
        except Exception:
            out[_afd('7OZA/eOV4w1vZJXV')] = False
        return out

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



    def _run_once_async(self, session_id: int, done_cb):
        t0 = time.perf_counter()

        def _finish(result: str):
            try:
                if int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) != int(session_id):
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
            _finish(_afd('7PZj/uWL4yxGZa/Ff0wuHnwmZa0R'))
            return

        params = self._read_params()
        input_mode = str(params.get(_afd('YwS5bCpFa+246A=='), ""))
        inject_mode = str(params.get(_afd('YwSjfD1uWe+z6WQ='), _afd('7PNn8N6A7xZyZL3b')))
        exec_mode = str(params.get(_afd('bxKsegF3aea5'), ""))
        key = str(params.get(_afd('YQ+w'), _afd('791v8Mq0')))
        use_param = bool(params.get(_afd('fxmsRi57dOOx'), False))

        if bool(use_param) and str(exec_mode) in {_afd('7+dc/Nmh'), _afd('7+VF/Nmh'), _afd('7c1y/NSy')} and str(key) in {_afd('791v8Mq0'), _afd('7+V68Mq0')}:
            _finish(_afd('79da/NeX4xJzapXTenEcHWsOZ7YaQfyg7+9s/NGY4Bdsb4Hmd00MH2M6aI0nQuqX7P1p/+2P4A1Mab/gcE4QEXc9Za0wQ9Ww'))
            return

        focus_hwnd = 0
        try:
            focus_hwnd = int(self._get_bound_hwnd() or 0)
        except Exception:
            focus_hwnd = 0

        bound_hwnd = 0
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
            bound_hwnd = int(focus_hwnd or 0)
            if int(bound_hwnd or 0) <= 0:
                _finish(_afd('7/pH/NGq4Cp9aL30cW0AHFM5Z5kjQO6a7cBe/NG5'))
                return

        delay_ms = int(params.get(_afd('bg+leCdFa/E='), 0))
        jitter_ms = int(params.get(_afd('YAO9bTtoWe+v'), 0))
        hold_ms = int(params.get(_afd('YgWlfQF3dQ=='), 0))
        gcd_ms = int(params.get(_afd('bQmtRjNp'), 0))
        delay_total_ms = int(self._apply_jitter_ms(delay_ms, jitter_ms))
        hold_ms = int(self._apply_jitter_ms(hold_ms, jitter_ms))
        gcd_ms = max(0, int(gcd_ms))

        is_wheel = (str(key) in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')})

        tag = str(input_mode) if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else f"{input_mode}/{inject_mode}"

        def _after_action(ok_text: str):
            if int(gcd_ms) > 0:

                try:
                    _precise_sleep_ms(int(gcd_ms))
                except Exception:
                    pass
            _finish(ok_text)

        def _after_focus():
            try:
                if str(exec_mode) in {_afd('7+dc/Nmh'), _afd('7+VF/Nmh')}:
                    self._do_click_once(session_id, params, bound_hwnd, focus_hwnd, _after_action)
                elif str(exec_mode) == _afd('7OZA/eOV'):
                    self._do_hold_once(session_id, params, bound_hwnd, focus_hwnd, _after_action)
                elif str(exec_mode) == _afd('7Pd3/OKa'):
                    self._do_release_once(session_id, params, bound_hwnd, focus_hwnd, _after_action)
                elif str(exec_mode) == _afd('7c1y/NSy'):
                    self._do_move_once(session_id, params, bound_hwnd, focus_hwnd, _after_action)
                elif str(exec_mode) in {_afd('791v/NGp7iVaZabp'), _afd('7tJD/eaR7iVaZabp')}:
                    self._do_pan_once(session_id, params, bound_hwnd, focus_hwnd, _after_action)
                else:
                    _after_action(f"{tag} 未知执行方式: {exec_mode}")
            except Exception as e:
                _after_action(f"{tag} 异常: {type(e).__name__}:{e}")

        if str(input_mode) == _afd('7+NE/NGq4Cp9aL30'):
            if int(focus_hwnd or 0) > 0:

                try:
                    _precise_sleep_ms(int(delay_total_ms))
                except Exception:
                    pass
                try:
                    _xd611(int(focus_hwnd))
                except Exception:
                    pass
                _after_focus()
                return
            try:
                _precise_sleep_ms(int(delay_total_ms))
            except Exception:
                pass
            _after_focus()
            return


        try:
            _precise_sleep_ms(int(delay_total_ms))
        except Exception:
            pass
        _after_focus()

    def _schedule_ms(self, session_id: int, delay_ms: int, fn):
        try:
            delay_ms = int(delay_ms)
        except Exception:
            delay_ms = 0
        delay_ms = max(0, int(delay_ms))

        def _wrapped():
            try:
                if int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) != int(session_id):
                    return
            except Exception:
                return
            if not bool(getattr(self, _afd('VRi8dzBzaOU='), False)):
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



    def _compute_move_target(self, params):
        




        try:
            has_target = bool(params.get(_afd('ZwW/fAF5ae2u6V4I/YU='), False))
        except Exception:
            has_target = False
        try:
            base_x = int(params.get(_afd('ZwW/fAFi'), 0))
            base_y = int(params.get(_afd('ZwW/fAFj'), 0))
        except Exception:
            base_x, base_y = 0, 0
        if not has_target:
            return 0, 0, False
        try:
            rx_min = int(params.get(_afd('eAunfQFiWe+14w=='), 0))
            rx_max = int(params.get(_afd('eAunfQFiWe+99Q=='), 0))
            ry_min = int(params.get(_afd('eAunfQFjWe+14w=='), 0))
            ry_max = int(params.get(_afd('eAunfQFjWe+99Q=='), 0))
        except Exception:
            rx_min = rx_max = ry_min = ry_max = 0
        rx = 0
        ry = 0
        try:
            if int(rx_min) != 0 or int(rx_max) != 0:
                lo = min(int(rx_min), int(rx_max))
                hi = max(int(rx_min), int(rx_max))
                rx = int(random.randint(int(lo), int(hi)))
            if int(ry_min) != 0 or int(ry_max) != 0:
                lo = min(int(ry_min), int(ry_max))
                hi = max(int(ry_min), int(ry_max))
                ry = int(random.randint(int(lo), int(hi)))
        except Exception:
            rx, ry = 0, 0
        return int(base_x) + int(rx), int(base_y) + int(ry), True

    def _screen_to_client(self, hwnd: int, sx: int, sy: int):
        
        if not sys.platform.startswith(_afd('fQOn')):
            return int(sx), int(sy)
        try:
            h = int(hwnd)
        except Exception:
            h = 0
        if h <= 0:
            return int(sx), int(sy)
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            pt = wintypes.POINT(int(sx), int(sy))
            if bool(user32.ScreenToClient(wintypes.HWND(h), ctypes.byref(pt))):
                return int(pt.x), int(pt.y)
        except Exception:
            pass
        return int(sx), int(sy)

    def _format_click_result(self, tag: str, exec_mode: str, key: str, ok, extra: str = "") -> str:
        flag = _afd('7OJZ/NSF') if bool(ok) else _afd('78548eq/')
        if extra:
            return f"{tag} {exec_mode}: {flag} (按键={key}, {extra})"
        return f"{tag} {exec_mode}: {flag} (按键={key})"

    @staticmethod
    def _is_success_result(result) -> bool:
        
        s = str(result or "")
        if not s:
            return False
        if _afd('7OJZ/NSF') in s and _afd('78548eq/') not in s:
            return True
        if s.strip() == _afd('Xhi8fA=='):
            return True
        return False

    def _client_to_screen(self, hwnd: int, cx: int, cy: int):
        
        if not sys.platform.startswith(_afd('fQOn')):
            return int(cx), int(cy)
        try:
            h = int(hwnd)
        except Exception:
            h = 0
        if h <= 0:
            return int(cx), int(cy)
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            pt = wintypes.POINT(int(cx), int(cy))
            if bool(user32.ClientToScreen(wintypes.HWND(h), ctypes.byref(pt))):
                return int(pt.x), int(pt.y)
        except Exception:
            pass
        return int(cx), int(cy)

    def _resolve_target_hwnd(self, hwnd: int, x: int, y: int):
        









        if not sys.platform.startswith(_afd('fQOn')):
            return int(hwnd), int(x), int(y)
        try:
            h = int(hwnd)
        except Exception:
            return int(hwnd), int(x), int(y)
        if h <= 0:
            return int(hwnd), int(x), int(y)
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            try:
                user32.ChildWindowFromPoint.argtypes = [wintypes.HWND, wintypes.POINT]
                user32.ChildWindowFromPoint.restype = wintypes.HWND
                user32.IsWindowVisible.argtypes = [wintypes.HWND]
                user32.IsWindowVisible.restype = wintypes.BOOL
                user32.IsWindowEnabled.argtypes = [wintypes.HWND]
                user32.IsWindowEnabled.restype = wintypes.BOOL
                user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
                user32.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
            except Exception:
                pass

            while True:
                pt = wintypes.POINT(int(x), int(y))
                try:
                    child = user32.ChildWindowFromPoint(wintypes.HWND(h), pt)
                except Exception:
                    break
                try:
                    child = int(child or 0)
                except Exception:
                    child = 0
                if child <= 0 or int(child) == int(h):
                    break

                try:
                    if not bool(user32.IsWindowVisible(wintypes.HWND(child))):
                        break
                    if not bool(user32.IsWindowEnabled(wintypes.HWND(child))):
                        break
                except Exception:
                    pass

                try:
                    user32.ClientToScreen(wintypes.HWND(h), ctypes.byref(pt))
                    user32.ScreenToClient(wintypes.HWND(child), ctypes.byref(pt))
                except Exception:
                    return int(h), int(x), int(y)
                h = int(child)
                x, y = int(pt.x), int(pt.y)
            return int(h), int(x), int(y)
        except Exception:
            return int(hwnd), int(x), int(y)

    def _move_to_target_with_mode(self, session_id, input_mode, inject_mode, bound_hwnd,
                                   target_x, target_y, move_mode, smooth_speed, use_random_traj):
        









        if str(move_mode) not in (_afd('4/1j/tCq'), _afd('79N6/+WL')):
            move_mode = _afd('4/1j/tCq')
        try:
            smooth_speed = max(1, min(int(get_smooth_speed_max()), int(smooth_speed)))
        except Exception:
            smooth_speed = int(compute_default_smooth_speed())
        try:
            use_random_traj = bool(use_random_traj)
        except Exception:
            use_random_traj = False

        def _alive() -> bool:
            try:
                cur = int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0)
                if int(cur) != int(session_id):
                    return False
            except Exception:
                pass
            try:
                if not bool(getattr(self, _afd('VRi8dzBzaOU='), False)):
                    return False
            except Exception:
                return False
            return True

        is_background = (str(input_mode) == _afd('7/pH/NGq4Cp9aL30'))


        if str(move_mode) == _afd('4/1j/tCq'):
            if is_background:
                return bool(_send_mouse_movemove_background(int(bound_hwnd), int(target_x), int(target_y), str(inject_mode or _afd('7PNn8N6A7xZyZL3b'))))
            return bool(_send_mouse_move_foreground_inject(int(target_x), int(target_y), str(inject_mode)))


        if is_background:
            try:
                start_x, start_y = self._get_cursor_in_client(int(bound_hwnd))
            except Exception:
                start_x, start_y = 0, 0
        else:
            try:
                start_x, start_y = self._get_current_cursor_pos()
            except Exception:
                start_x, start_y = 0, 0

        try:
            dx_float = float(int(target_x) - int(start_x))
            dy_float = float(int(target_y) - int(start_y))
        except Exception:
            dx_float, dy_float = 0.0, 0.0
        length = math.sqrt(dx_float * dx_float + dy_float * dy_float)


        if length < 1.0:
            if is_background:
                return bool(_send_mouse_movemove_background(int(bound_hwnd), int(target_x), int(target_y), str(inject_mode or _afd('7PNn8N6A7xZyZL3b'))))
            return bool(_send_mouse_move_foreground_inject(int(target_x), int(target_y), str(inject_mode)))


        n_steps = max(2, min(60, int(round(length))))
        step_interval_ms = max(1, int(round(1000.0 / float(smooth_speed))))



        if use_random_traj and length > 0:
            try:
                amp_factor = random.uniform(0.003, 0.015)
            except Exception:
                amp_factor = 0.008
            try:
                sign = 1 if random.random() < 0.5 else -1
            except Exception:
                sign = 1
            amplitude = float(length) * float(amp_factor) * float(sign)
            perp_x = -dy_float / length
            perp_y = dx_float / length
        else:
            amplitude = 0.0
            perp_x = 0.0
            perp_y = 0.0

        ok_all = True
        target_total_dx_int = int(round(dx_float))
        target_total_dy_int = int(round(dy_float))

        if is_background:

            for i in range(int(n_steps)):
                if not _alive():
                    ok_all = False
                    break
                t01 = (float(i) + 1.0) / float(n_steps)
                base_x = dx_float * t01
                base_y = dy_float * t01
                curve_offset = float(amplitude) * math.sin(2.0 * math.pi * t01)
                target_step_x = base_x + perp_x * curve_offset
                target_step_y = base_y + perp_y * curve_offset
                nx = int(start_x) + int(round(target_step_x))
                ny = int(start_y) + int(round(target_step_y))
                ok = bool(_send_mouse_background(int(bound_hwnd), int(nx), int(ny), int(_x0d78), 0, 0))
                if not ok:
                    ok_all = False
                if i < int(n_steps) - 1:
                    try:
                        _precise_sleep_ms(int(step_interval_ms))
                    except Exception:
                        pass
            return ok_all


        for i in range(int(n_steps)):
            if not _alive():
                ok_all = False
                break
            t01 = (float(i) + 1.0) / float(n_steps)
            base_x = dx_float * t01
            base_y = dy_float * t01
            curve_offset = float(amplitude) * math.sin(2.0 * math.pi * t01)
            target_step_x = base_x + perp_x * curve_offset
            target_step_y = base_y + perp_y * curve_offset
            nx = int(start_x) + int(round(target_step_x))
            ny = int(start_y) + int(round(target_step_y))
            ok = bool(_send_mouse_move_foreground_inject(int(nx), int(ny), str(inject_mode)))
            if not ok:
                ok_all = False
            if i < int(n_steps) - 1:
                try:
                    _precise_sleep_ms(int(step_interval_ms))
                except Exception:
                    pass
        return ok_all

    def _wait_cursor_arrival(self, tx: int, ty: int, input_mode: str,
                             settle_ms: int = 0, timeout_ms: int = 400) -> bool:
        


        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
            return True
        arrived = False
        try:
            deadline = time.perf_counter() + max(0.0, float(timeout_ms)) / 1000.0
            while time.perf_counter() < deadline:
                cx, cy = self._get_current_cursor_pos()
                if abs(int(cx) - int(tx)) <= 2 and abs(int(cy) - int(ty)) <= 2:
                    arrived = True
                    break
                _precise_sleep_ms(5)
        except Exception:
            pass
        if arrived and int(settle_ms) > 0:
            try:
                _precise_sleep_ms(int(settle_ms))
            except Exception:
                pass
        return arrived

    def _do_click_once(self, session_id, params, bound_hwnd, focus_hwnd, done_cb):
        exec_mode = str(params.get(_afd('bxKsegF3aea5'), ""))
        key = str(params.get(_afd('YQ+w'), _afd('791v8Mq0')))
        input_mode = str(params.get(_afd('YwS5bCpFa+246A=='), ""))
        inject_mode = str(params.get(_afd('YwSjfD1uWe+z6WQ='), _afd('7PNn8N6A7xZyZL3b')))
        hold_ms = int(params.get(_afd('YgWlfQF3dQ=='), 0))
        hold_ms = max(0, int(hold_ms))


        if str(exec_mode) in (_afd('7+dc/Nmh'), _afd('7+VF/Nmh')) and hold_ms <= 0:
            hold_ms = 30
        is_wheel = (str(key) in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')})


        _combo_mods, _btn = _x10fd(str(key))
        key = str(_btn or key)
        _mods_held = {_afd('bgW+dw=='): False}

        def _press_mods_down():
            if not _combo_mods or bool(_mods_held[_afd('bgW+dw==')]):
                return
            try:
                if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                    _xd6b7(int(bound_hwnd or 0), _combo_mods, True, str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                else:
                    _x90a2(_combo_mods, True, str(inject_mode))
            except Exception:
                pass
            _mods_held[_afd('bgW+dw==')] = True

        def _press_mods_up():
            if not _combo_mods or not bool(_mods_held[_afd('bgW+dw==')]):
                return
            try:
                if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                    _xd6b7(int(bound_hwnd or 0), _combo_mods, False, str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                else:
                    _x90a2(_combo_mods, False, str(inject_mode))
            except Exception:
                pass
            _mods_held[_afd('bgW+dw==')] = False


        try:
            move_mode = str(params.get(_afd('ZwW/fAF3aea5'), _afd('4/1j/tCq')))
        except Exception:
            move_mode = _afd('4/1j/tCq')
        if move_mode not in (_afd('4/1j/tCq'), _afd('79N6/+WL')):
            move_mode = _afd('4/1j/tCq')
        try:
            move_smooth = max(1, min(int(get_smooth_speed_max()), int(params.get(_afd('ZwW/fAFpa+2z+Wk='), compute_default_smooth_speed()))))
        except Exception:
            move_smooth = int(compute_default_smooth_speed())
        try:
            move_random_traj = bool(params.get(_afd('ZwW/fAFoZ+y44mwk7IPhkw=='), False))
        except Exception:
            move_random_traj = False

        tag = _afd('7/pH/NGq4Cp9aL30') if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else _afd('7+NE/NGq4Cp9aL30')
        is_release = (str(exec_mode) == _afd('7Pd3/OKa'))


        try:
            target_x, target_y, has_target = self._compute_move_target(params)
        except Exception:
            target_x, target_y, has_target = 0, 0, False


        if is_release and has_target:
            has_target = False
            target_x, target_y = 0, 0








        bound_hwnd_eff = int(bound_hwnd or 0) if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else int(focus_hwnd or 0)
        has_bound = bool(int(bound_hwnd_eff) > 0)


        screen_x, screen_y = int(target_x), int(target_y)

        bg_x, bg_y = int(target_x), int(target_y)

        if has_target:
            if has_bound:
                try:
                    screen_x, screen_y = self._client_to_screen(int(bound_hwnd_eff), int(target_x), int(target_y))
                except Exception:
                    screen_x, screen_y = int(target_x), int(target_y)
            else:
                if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):


                    bg_x, bg_y = int(target_x), int(target_y)
                else:
                    screen_x, screen_y = int(target_x), int(target_y)



        bg_target_hwnd = int(bound_hwnd or 0)
        bg_tx, bg_ty = int(bg_x), int(bg_y)
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') and has_target and int(bg_target_hwnd) > 0:
            try:
                bg_target_hwnd, bg_tx, bg_ty = self._resolve_target_hwnd(int(bg_target_hwnd), int(bg_x), int(bg_y))
            except Exception:
                bg_target_hwnd, bg_tx, bg_ty = int(bound_hwnd or 0), int(bg_x), int(bg_y)



        _press_box = [0, 0]

        def _press_one(when_done, is_double_click=False):
            if is_wheel:

                try:
                    delta = _x8152 if str(key) == _afd('7tJD/+WA7j9y') else -_x8152
                except Exception:
                    delta = 120
                ok = False
                try:
                    _press_box[0] = time.perf_counter()
                except Exception:
                    pass
                if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                    ok = bool(_x0cd2(int(bound_hwnd), int(delta), str(inject_mode or _afd('7PNn8N6A7xZyZL3b'))))
                else:
                    ok = bool(_send_mouse_wheel_foreground_inject(int(delta), str(inject_mode)))
                try:
                    _press_box[1] = time.perf_counter()
                except Exception:
                    pass
                try:
                    self._last_press_us = int(max(0, (_press_box[1] - _press_box[0]) * 1_000_000.0))
                except Exception:
                    self._last_press_us = 0
                when_done(self._format_click_result(tag, _afd('7NFT8eO0'), str(key), bool(ok)))
                return

            _press_mods_down()
            if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):


                target_hwnd_eff = int(bg_target_hwnd)
                tx, ty = int(bg_tx), int(bg_ty)

                try:
                    self._move_to_target_with_mode(
                        int(session_id), str(input_mode), str(inject_mode), int(target_hwnd_eff),
                        int(tx), int(ty), str(move_mode), int(move_smooth), bool(move_random_traj),
                    )
                except Exception:
                    pass
                if str(move_mode) == _afd('79N6/+WL'):

                    try:
                        _precise_sleep_ms(int(_x132a))
                    except Exception:
                        pass
                try:
                    _press_box[0] = time.perf_counter()
                except Exception:
                    pass
                ok_d = bool(_send_mouse_button_background(int(target_hwnd_eff), str(key), True, int(tx), int(ty), str(inject_mode or _afd('7PNn8N6A7xZyZL3b'))))
                if not bool(ok_d):
                    try:
                        self._last_press_us = 0
                    except Exception:
                        pass
                    when_done(self._format_click_result(tag, exec_mode or _afd('7+dc/Nmh'), str(key), False))
                    return
                if is_double_click:
                    try:
                        _x94cd(int(target_hwnd_eff), str(key), int(tx), int(ty))
                    except Exception:
                        pass
                self._bg_pressed_key = str(key)

                try:
                    _precise_sleep_ms(int(hold_ms))
                except Exception:
                    pass

                _send_mouse_button_background(int(target_hwnd_eff), str(key), False, int(tx), int(ty), str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                try:
                    self._last_press_us = int(max(0, (time.perf_counter() - _press_box[0]) * 1_000_000.0))
                except Exception:
                    pass
                try:
                    self._bg_pressed_key = None
                except Exception:
                    pass
                when_done(self._format_click_result(tag, exec_mode or _afd('7+dc/Nmh'), str(key), True))
                return

            moved_ok = True
            if has_target:
                try:
                    moved_ok = bool(self._move_to_target_with_mode(
                        int(session_id), str(input_mode), str(inject_mode), int(focus_hwnd or 0),
                        int(screen_x), int(screen_y), str(move_mode), int(move_smooth), bool(move_random_traj),
                    ))
                except Exception:
                    moved_ok = False
            if not bool(moved_ok):
                try:
                    self._last_press_us = 0
                except Exception:
                    pass
                when_done(self._format_click_result(tag, exec_mode or _afd('7+dc/Nmh'), str(key), False, _afd('7c1y/NSy4yZtZbXe')))
                return
            if has_target:


                try:
                    arrived = self._wait_cursor_arrival(
                        int(screen_x), int(screen_y), str(input_mode),
                        settle_ms=(int(_x132a)
                                   if str(move_mode) == _afd('79N6/+WL') else 30))
                except Exception:
                    arrived = False
                if not arrived:

                    try:
                        self._move_to_target_with_mode(
                            int(session_id), str(input_mode), str(inject_mode),
                            int(focus_hwnd or 0), int(screen_x), int(screen_y),
                            _afd('4/1j/tCq'), int(move_smooth), bool(move_random_traj))
                    except Exception:
                        pass




                    try:
                        arrived = self._wait_cursor_arrival(
                            int(screen_x), int(screen_y), str(input_mode),
                            settle_ms=30, timeout_ms=250)
                    except Exception:
                        arrived = False
                if not arrived:
                    when_done(self._format_click_result(
                        tag, exec_mode or _afd('7+dc/Nmh'), str(key), False, _afd('7c1y/NSy4B52aInLfEwN')))
                    return
            try:
                _press_box[0] = time.perf_counter()
            except Exception:
                pass
            ok_d = bool(_send_mouse_button_foreground_inject(str(key), True, str(inject_mode)))
            if not bool(ok_d):
                try:
                    self._last_press_us = 0
                except Exception:
                    pass
                when_done(self._format_click_result(tag, exec_mode or _afd('7+dc/Nmh'), str(key), False))
                return
            self._bg_pressed_key = str(key)

            try:
                _precise_sleep_ms(int(hold_ms))
            except Exception:
                pass

            _send_mouse_button_foreground_inject(str(key), False, str(inject_mode))
            try:
                self._last_press_us = int(max(0, (time.perf_counter() - _press_box[0]) * 1_000_000.0))
            except Exception:
                pass
            try:
                self._bg_pressed_key = None
            except Exception:
                pass
            when_done(self._format_click_result(tag, exec_mode or _afd('7+dc/Nmh'), str(key), True))

        def _after1(ok1):
            if str(exec_mode) == _afd('7+VF/Nmh'):

                def _after2(ok2):
                    all_ok = self._is_success_result(ok1) and self._is_success_result(ok2)

                    _press_mods_up()
                    done_cb(self._format_click_result(tag, _afd('7+VF/Nmh'), str(key), bool(all_ok)))

                self._schedule_ms(session_id, 50, lambda: _press_one(_after2, is_double_click=True))
                return

            _press_mods_up()
            done_cb(ok1)

        _press_one(_after1)

    def _do_hold_once(self, session_id, params, bound_hwnd, focus_hwnd, done_cb):
        key = str(params.get(_afd('YQ+w'), _afd('791v8Mq0')))
        input_mode = str(params.get(_afd('YwS5bCpFa+246A=='), ""))
        inject_mode = str(params.get(_afd('YwSjfD1uWe+z6WQ='), _afd('7PNn8N6A7xZyZL3b')))
        is_wheel = (str(key) in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')})
        tag = _afd('7/pH/NGq4Cp9aL30') if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else _afd('7+NE/NGq4Cp9aL30')
        if is_wheel:
            done_cb(self._format_click_result(tag, _afd('7OZA/eOV'), str(key), False, _afd('7NFT8eO04jpRa5XUfn0BH1o4ZJ89')))
            return


        _combo_mods, _btn = _x10fd(str(key))
        key = str(_btn or key)

        def _press_mods_down():
            if not _combo_mods:
                return
            try:
                if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                    _xd6b7(int(bound_hwnd or 0), _combo_mods, True, str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                else:
                    _x90a2(_combo_mods, True, str(inject_mode))
            except Exception:
                pass


        try:
            move_mode = str(params.get(_afd('ZwW/fAF3aea5'), _afd('4/1j/tCq')))
        except Exception:
            move_mode = _afd('4/1j/tCq')
        if move_mode not in (_afd('4/1j/tCq'), _afd('79N6/+WL')):
            move_mode = _afd('4/1j/tCq')
        try:
            move_smooth = max(1, min(int(get_smooth_speed_max()), int(params.get(_afd('ZwW/fAFpa+2z+Wk='), compute_default_smooth_speed()))))
        except Exception:
            move_smooth = int(compute_default_smooth_speed())
        try:
            move_random_traj = bool(params.get(_afd('ZwW/fAFoZ+y44mwk7IPhkw=='), False))
        except Exception:
            move_random_traj = False

        try:
            target_x, target_y, has_target = self._compute_move_target(params)
        except Exception:
            target_x, target_y, has_target = 0, 0, False

        bound_hwnd_eff = int(bound_hwnd or 0) if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else int(focus_hwnd or 0)
        has_bound = bool(int(bound_hwnd_eff) > 0)
        screen_x, screen_y = int(target_x), int(target_y)
        bg_x, bg_y = int(target_x), int(target_y)
        if has_target and has_bound:
            try:
                screen_x, screen_y = self._client_to_screen(int(bound_hwnd_eff), int(target_x), int(target_y))
            except Exception:
                screen_x, screen_y = int(target_x), int(target_y)


        bg_target_hwnd = int(bound_hwnd or 0)
        bg_tx, bg_ty = int(bg_x), int(bg_y)
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') and has_target and int(bg_target_hwnd) > 0:
            try:
                bg_target_hwnd, bg_tx, bg_ty = self._resolve_target_hwnd(int(bg_target_hwnd), int(bg_x), int(bg_y))
            except Exception:
                bg_target_hwnd, bg_tx, bg_ty = int(bound_hwnd or 0), int(bg_x), int(bg_y)


        _press_mods_down()
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):

            try:
                self._move_to_target_with_mode(
                    int(session_id), str(input_mode), str(inject_mode), int(bg_target_hwnd),
                    int(bg_tx), int(bg_ty), str(move_mode), int(move_smooth), bool(move_random_traj),
                )
            except Exception:
                pass
            if str(move_mode) == _afd('79N6/+WL'):

                try:
                    _precise_sleep_ms(int(_x132a))
                except Exception:
                    pass
            ok = bool(_send_mouse_button_background(int(bg_target_hwnd), str(key), True, int(bg_tx), int(bg_ty), str(inject_mode or _afd('7PNn8N6A7xZyZL3b'))))
            if ok:
                self._bg_pressed_key = str(key)
                if _combo_mods:
                    try:
                        self._bg_combo_mods = list(_combo_mods)
                    except Exception:
                        pass
            done_cb(self._format_click_result(tag, _afd('7OZA/eOV'), str(key), bool(ok)))
            return

        moved_ok = True
        if has_target:
            try:
                moved_ok = bool(self._move_to_target_with_mode(
                    int(session_id), str(input_mode), str(inject_mode), int(focus_hwnd or 0),
                    int(screen_x), int(screen_y), str(move_mode), int(move_smooth), bool(move_random_traj),
                ))
            except Exception:
                moved_ok = False
        if not bool(moved_ok):
            done_cb(self._format_click_result(tag, _afd('7OZA/eOV'), str(key), False, _afd('7c1y/NSy4yZtZbXe')))
            return
        if has_target:


            try:
                arrived = self._wait_cursor_arrival(
                    int(screen_x), int(screen_y), str(input_mode),
                    settle_ms=(int(_x132a)
                               if str(move_mode) == _afd('79N6/+WL') else 30))
            except Exception:
                arrived = False
            if not arrived:

                try:
                    self._move_to_target_with_mode(
                        int(session_id), str(input_mode), str(inject_mode),
                        int(focus_hwnd or 0), int(screen_x), int(screen_y),
                        _afd('4/1j/tCq'), int(move_smooth), bool(move_random_traj))
                except Exception:
                    pass
                try:
                    arrived = self._wait_cursor_arrival(
                        int(screen_x), int(screen_y), str(input_mode),
                        settle_ms=0, timeout_ms=250)
                except Exception:
                    arrived = False
            if not arrived:
                done_cb(self._format_click_result(tag, _afd('7OZA/eOV'), str(key), False, _afd('7c1y/NSy4B52aInLfEwN')))
                return
        ok = bool(_send_mouse_button_foreground_inject(str(key), True, str(inject_mode)))
        if ok:
            self._bg_pressed_key = str(key)
            if _combo_mods:
                try:
                    self._bg_combo_mods = list(_combo_mods)
                except Exception:
                    pass
        done_cb(self._format_click_result(tag, _afd('7OZA/eOV'), str(key), bool(ok)))

    def _do_release_once(self, session_id, params, bound_hwnd, focus_hwnd, done_cb):
        key = str(params.get(_afd('YQ+w'), _afd('791v8Mq0')))
        input_mode = str(params.get(_afd('YwS5bCpFa+246A=='), ""))
        inject_mode = str(params.get(_afd('YwSjfD1uWe+z6WQ='), _afd('7PNn8N6A7xZyZL3b')))
        is_wheel = (str(key) in {_afd('7tJD/+WA7j9y'), _afd('7tJC/+WA7j9y')})
        tag = _afd('7/pH/NGq4Cp9aL30') if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else _afd('7+NE/NGq4Cp9aL30')
        if is_wheel:
            done_cb(self._format_click_result(tag, _afd('7Pd3/OKa'), str(key), False, _afd('7NFT8eO04jpRa5XUfn0BH0sPZZ4y')))
            return


        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
            ok = bool(_send_mouse_button_background(int(bound_hwnd), str(key), False, 0, 0, str(inject_mode or _afd('7PNn8N6A7xZyZL3b'))))
            if self._bg_pressed_key == str(key):
                self._bg_pressed_key = None
            self._release_held_combo_mods(input_mode, inject_mode, bound_hwnd)
            done_cb(self._format_click_result(tag, _afd('7Pd3/OKa'), str(key), bool(ok)))
            return

        ok = bool(_send_mouse_button_foreground_inject(str(key), False, str(inject_mode)))
        if self._bg_pressed_key == str(key):
            self._bg_pressed_key = None
        self._release_held_combo_mods(input_mode, inject_mode, bound_hwnd)
        done_cb(self._format_click_result(tag, _afd('7Pd3/OKa'), str(key), bool(ok)))

    def _release_held_combo_mods(self, input_mode: str, inject_mode: str, bound_hwnd: int) -> None:
        
        try:
            held = list(getattr(self, _afd('VQiuRj11a+Cz0mwU/II='), None) or [])
        except Exception:
            held = []
        if not held:
            return
        try:
            if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                _xd6b7(int(bound_hwnd or 0), held, False, str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
            else:
                _x90a2(held, False, str(inject_mode))
        except Exception:
            pass
        try:
            self._bg_combo_mods = []
        except Exception:
            pass



    def _do_move_once(self, session_id, params, bound_hwnd, focus_hwnd, done_cb):
        






        input_mode = str(params.get(_afd('YwS5bCpFa+246A=='), ""))
        inject_mode = str(params.get(_afd('YwSjfD1uWe+z6WQ='), _afd('7PNn8N6A7xZyZL3b')))
        try:
            move_mode = str(params.get(_afd('ZwW/fAF3aea5'), _afd('4/1j/tCq')))
        except Exception:
            move_mode = _afd('4/1j/tCq')
        if move_mode not in (_afd('4/1j/tCq'), _afd('79N6/+WL')):
            move_mode = _afd('4/1j/tCq')
        try:
            move_smooth = max(1, min(int(get_smooth_speed_max()), int(params.get(_afd('ZwW/fAFpa+2z+Wk='), compute_default_smooth_speed()))))
        except Exception:
            move_smooth = int(compute_default_smooth_speed())
        try:
            move_random_traj = bool(params.get(_afd('ZwW/fAFoZ+y44mwk7IPhkw=='), False))
        except Exception:
            move_random_traj = False

        tag = _afd('7/pH/NGq4Cp9aL30') if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else _afd('7+NE/NGq4Cp9aL30')
        try:
            target_x, target_y, has_target = self._compute_move_target(params)
        except Exception:
            target_x, target_y, has_target = 0, 0, False


        bound_hwnd_eff = int(bound_hwnd or 0) if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else int(focus_hwnd or 0)
        has_bound = bool(int(bound_hwnd_eff) > 0)
        screen_x, screen_y = int(target_x), int(target_y)
        bg_x, bg_y = int(target_x), int(target_y)
        if has_target and has_bound:
            try:
                screen_x, screen_y = self._client_to_screen(int(bound_hwnd_eff), int(target_x), int(target_y))
            except Exception:
                screen_x, screen_y = int(target_x), int(target_y)

        bg_target_hwnd = int(bound_hwnd or 0)
        bg_tx, bg_ty = int(bg_x), int(bg_y)
        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') and has_target and int(bg_target_hwnd) > 0:
            try:
                bg_target_hwnd, bg_tx, bg_ty = self._resolve_target_hwnd(int(bg_target_hwnd), int(bg_x), int(bg_y))
            except Exception:
                bg_target_hwnd, bg_tx, bg_ty = int(bound_hwnd or 0), int(bg_x), int(bg_y)

        if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
            if not has_target:
                try:
                    _cx, _cy = self._get_cursor_in_client(int(bg_target_hwnd or 0))
                except Exception:
                    _cx, _cy = 0, 0
                coord_str = f"({_cx},{_cy})"
            else:
                coord_str = f"({bg_tx},{bg_ty})"
            try:
                ok = bool(self._move_to_target_with_mode(
                    int(session_id), str(input_mode), str(inject_mode), int(bg_target_hwnd),
                    int(bg_tx), int(bg_ty), str(move_mode), int(move_smooth), bool(move_random_traj),
                ))
            except Exception:
                ok = False
            done_cb(f"{tag} 移动: {'成功' if ok else '失败'} (坐标={coord_str})")
            return

        if not has_target:
            try:
                _cx, _cy = self._get_current_cursor_pos()
            except Exception:
                _cx, _cy = 0, 0
            coord_str = f"({_cx},{_cy})"
        else:
            coord_str = f"({screen_x},{screen_y})"
        try:
            ok = bool(self._move_to_target_with_mode(
                int(session_id), str(input_mode), str(inject_mode), int(focus_hwnd or 0),
                int(screen_x), int(screen_y), str(move_mode), int(move_smooth), bool(move_random_traj),
            ))
        except Exception:
            ok = False
        done_cb(f"{tag} 移动: {'成功' if ok else '失败'} (坐标={coord_str})")



    def _do_pan_once(self, session_id, params, bound_hwnd, focus_hwnd, done_cb):
        




















        exec_mode = str(params.get(_afd('bxKsegF3aea5'), ""))
        input_mode = str(params.get(_afd('YwS5bCpFa+246A=='), ""))
        inject_mode = str(params.get(_afd('YwSjfD1uWe+z6WQ='), _afd('7PNn8N6A7xZyZL3b')))
        pan_pixels = int(params.get(_afd('egunRi5zfuew/g=='), 0))
        jitter_pixels = int(params.get(_afd('YAO9bTtoWfK19WQX6w=='), 0))
        pan_mode = str(params.get(_afd('egunRjN1Yuc='), _afd('79N6/+WL4SVnaIvT')))
        if pan_mode not in (_afd('79N6/+WL4SVnaIvT'), _afd('4/1j/tCq')):
            pan_mode = _afd('79N6/+WL4SVnaIvT')
        pan_speed = int(params.get(_afd('egunRi1qY+e4'), compute_default_smooth_speed()))
        pan_speed = max(1, min(int(get_smooth_speed_max()), int(pan_speed)))




        hold_keys = []
        try:
            if bool(params.get(_afd('7OZA/eOV4zV6ZJXV'), False)):
                hold_keys.append(_afd('791v8Mq0'))
            if bool(params.get(_afd('7OZA/eOV4w1vZJXV'), False)):
                hold_keys.append(_afd('7+V68Mq0'))
        except Exception:
            hold_keys = []



        hold_state = 0
        for _b in hold_keys:
            if str(_b) == _afd('791v8Mq0'):
                hold_state |= 0x01
            elif str(_b) == _afd('7+V68Mq0'):
                hold_state |= 0x02

        def _press_hold_keys():
            for _b in hold_keys:
                try:
                    if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                        _h = int(bound_hwnd or 0)
                        if _h > 0:
                            _bx, _by = 0, 0
                            try:
                                _bx, _by = self._get_cursor_in_client(int(_h))
                            except Exception:
                                _bx, _by = 0, 0
                            _send_mouse_button_background(int(_h), str(_b), True, int(_bx), int(_by), str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                    else:
                        _send_mouse_button_foreground_inject(str(_b), True, str(inject_mode))
                except Exception:
                    pass

        def _release_hold_keys():
            for _b in hold_keys:
                try:
                    if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                        _h = int(bound_hwnd or 0)
                        if _h > 0:
                            _bx, _by = 0, 0
                            try:
                                _bx, _by = self._get_cursor_in_client(int(_h))
                            except Exception:
                                _bx, _by = 0, 0
                            _send_mouse_button_background(int(_h), str(_b), False, int(_bx), int(_by), str(inject_mode or _afd('7PNn8N6A7xZyZL3b')))
                    else:
                        _send_mouse_button_foreground_inject(str(_b), False, str(inject_mode))
                except Exception:
                    pass




        is_horizontal = str(exec_mode) == _afd('791v/NGp7iVaZabp')
        is_vertical = str(exec_mode) == _afd('7tJD/eaR7iVaZabp')
        base_dx = int(pan_pixels) if is_horizontal else 0
        base_dy = int(pan_pixels) if is_vertical else 0

        if int(jitter_pixels) > 0:
            try:
                _jit = int(random.randint(-int(jitter_pixels), int(jitter_pixels)))
            except Exception:
                _jit = 0
        else:
            _jit = 0
        if is_horizontal:
            total_dx_float = float(int(base_dx) + int(_jit))
            total_dy_float = 0.0
        elif is_vertical:
            total_dx_float = 0.0
            total_dy_float = float(int(base_dy) + int(_jit))
        else:

            total_dx_float = 0.0
            total_dy_float = 0.0

        def _is_alive() -> bool:

            try:
                cur = int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0)
                if int(cur) != int(session_id):
                    return False
            except Exception:
                pass
            try:
                if not bool(getattr(self, _afd('VRi8dzBzaOU='), False)):
                    return False
            except Exception:
                return False
            return True

        tag = _afd('7/pH/NGq4Cp9aL30') if str(input_mode) == _afd('7/pH/NGq4Cp9aL30') else _afd('7+NE/NGq4Cp9aL30')
        ok_all = True


        if is_horizontal:
            axis_tag = _afd('791v/NGp7iVaZabp')
        elif is_vertical:
            axis_tag = _afd('7tJD/eaR7iVaZabp')
        else:
            axis_tag = _afd('4s1P8fmI')


























        if str(pan_mode) == _afd('4/1j/tCq'):
            target_total_dx = int(round(total_dx_float))
            target_total_dy = int(round(total_dy_float))
            is_foreground = str(input_mode) != _afd('7/pH/NGq4Cp9aL30')

            abs_total = max(abs(int(round(total_dx_float))), abs(int(round(total_dy_float))))
            if abs_total < 1:
                TELEPORT_N_STEPS = 1
            else:
                TELEPORT_N_STEPS = 30


            tp_interval_ms = 1 if is_foreground else 0

            _press_hold_keys()
            try:
                if not _is_alive():
                    ok_all = False
                elif str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                    try:
                        cur_x, cur_y = self._get_cursor_in_client(int(bound_hwnd))
                    except Exception:
                        cur_x, cur_y = 0, 0
                    cum_x = 0.0
                    cum_y = 0.0
                    int_sent_dx_bg = 0
                    int_sent_dy_bg = 0
                    for i in range(int(TELEPORT_N_STEPS)):
                        if not _is_alive():
                            ok_all = False
                            break
                        t01 = float(i + 1) / float(TELEPORT_N_STEPS)
                        target_x = float(total_dx_float) * float(t01)
                        target_y = float(total_dy_float) * float(t01)
                        step_x = int(round(target_x - cum_x))
                        step_y = int(round(target_y - cum_y))
                        cum_x = target_x
                        cum_y = target_y
                        if step_x == 0 and step_y == 0:
                            continue
                        int_sent_dx_bg += int(step_x)
                        int_sent_dy_bg += int(step_y)

                        nx = int(cur_x) + int(round(target_x))
                        ny = int(cur_y) + int(round(target_y))
                        ok = bool(_send_mouse_background(int(bound_hwnd), int(nx), int(ny),
                                                          int(_x0d78), 0, 0))
                        if not ok:
                            ok_all = False
                        if i < int(TELEPORT_N_STEPS) - 1 and tp_interval_ms > 0:
                            try:
                                _precise_sleep_ms(int(tp_interval_ms))
                            except Exception:
                                pass

                    residual_dx_bg = int(target_total_dx) - int(int_sent_dx_bg)
                    residual_dy_bg = int(target_total_dy) - int(int_sent_dy_bg)
                    if _is_alive() and (int(residual_dx_bg) != 0 or int(residual_dy_bg) != 0):
                        nx = int(cur_x) + int(target_total_dx)
                        ny = int(cur_y) + int(target_total_dy)
                        ok = bool(_send_mouse_background(int(bound_hwnd), int(nx), int(ny),
                                                          int(_x0d78), 0, 0))
                        if not ok:
                            ok_all = False
                else:


                    cum_x = 0.0
                    cum_y = 0.0
                    int_sent_dx_fg = 0
                    int_sent_dy_fg = 0
                    for i in range(int(TELEPORT_N_STEPS)):
                        if not _is_alive():
                            ok_all = False
                            break
                        t01 = float(i + 1) / float(TELEPORT_N_STEPS)
                        target_x = float(total_dx_float) * float(t01)
                        target_y = float(total_dy_float) * float(t01)
                        step_x = int(round(target_x - cum_x))
                        step_y = int(round(target_y - cum_y))
                        cum_x = target_x
                        cum_y = target_y
                        if step_x == 0 and step_y == 0:
                            continue
                        tick = _get_tick_ms()
                        ok = bool(_send_mouse_relative_foreground_inject(int(step_x), int(step_y), str(inject_mode), int(tick), int(hold_state)))
                        if not ok:
                            ok_all = False
                        int_sent_dx_fg += int(step_x)
                        int_sent_dy_fg += int(step_y)
                        if i < int(TELEPORT_N_STEPS) - 1 and tp_interval_ms > 0:
                            try:
                                _precise_sleep_ms(int(tp_interval_ms))
                            except Exception:
                                pass


                    residual_dx = int(target_total_dx) - int(int_sent_dx_fg)
                    residual_dy = int(target_total_dy) - int(int_sent_dy_fg)
                    if _is_alive() and (int(residual_dx) != 0 or int(residual_dy) != 0):
                        tick = _get_tick_ms()
                        ok = bool(_send_mouse_relative_foreground_inject(int(residual_dx), int(residual_dy), str(inject_mode), int(tick), int(hold_state)))
                        if not ok:
                            ok_all = False
            finally:
                _release_hold_keys()



            hint = ""
            big_dx = is_horizontal and abs(int(round(total_dx_float))) >= 1000
            big_dy = is_vertical and abs(int(round(total_dy_float))) >= 1000
            if is_foreground and (big_dx or big_dy):
                hint = (_afd('KkqS/Pq94wNTaqbAfX4X2YHY7kbd0jMgTzqZObeDlmdUO+ncChQ6XzUxAgJXIPMgXQOnfTFtdWFcA+f0CBgrYTA9B8sgLaeytI9zv72aian8a7nDfnkPHFA0oE/txjVzfgWkeD15Y+78vSGeF15nRUVZJ4FRJcJd'))
            delta_parts = []
            if is_horizontal:
                delta_parts.append(f"Δx={int(round(total_dx_float))}px")
            if is_vertical:
                delta_parts.append(f"Δy={int(round(total_dy_float))}px")
            delta_str = _afd('Jg==').join(delta_parts) if delta_parts else _afd('xP70KQ==')
            done_cb(f"{tag} {axis_tag}(闪现): {'成功' if ok_all else '失败'} "
                    f"({delta_str}, {TELEPORT_N_STEPS}步×{tp_interval_ms}ms≈{TELEPORT_N_STEPS*tp_interval_ms}ms){hint}")
            return





        abs_total = max(abs(total_dx_float), abs(total_dy_float))
        if abs_total < 0.5:
            n_steps = 1
        else:
            n_steps = max(2, min(60, int(round(abs_total))))
        step_interval_ms = max(1, int(round(1000.0 / float(pan_speed))))
        target_total_dx = int(round(total_dx_float))
        target_total_dy = int(round(total_dy_float))

        _press_hold_keys()
        try:
            if str(input_mode) == _afd('7/pH/NGq4Cp9aL30'):
                try:
                    cur_x, cur_y = self._get_cursor_in_client(int(bound_hwnd))
                except Exception:
                    cur_x, cur_y = 0, 0
                cum_x = 0.0
                cum_y = 0.0
                int_sent_dx_bg = 0
                int_sent_dy_bg = 0
                for i in range(int(n_steps)):
                    if not _is_alive():
                        ok_all = False
                        break
                    t01 = (float(i) + 1.0) / float(n_steps)
                    target_x = float(total_dx_float) * float(t01)
                    target_y = float(total_dy_float) * float(t01)
                    step_dx = int(round(target_x - cum_x))
                    step_dy = int(round(target_y - cum_y))
                    cum_x = target_x
                    cum_y = target_y
                    int_sent_dx_bg += int(step_dx)
                    int_sent_dy_bg += int(step_dy)

                    nx = int(cur_x) + int(round(target_x))
                    ny = int(cur_y) + int(round(target_y))
                    ok = bool(_send_mouse_background(int(bound_hwnd), int(nx), int(ny),
                                                      int(_x0d78), 0, 0))
                    if not ok:
                        ok_all = False
                    if i < int(n_steps) - 1:
                        try:
                            _precise_sleep_ms(int(step_interval_ms))
                        except Exception:
                            pass




                residual_dx_bg = int(target_total_dx) - int(int_sent_dx_bg)
                residual_dy_bg = int(target_total_dy) - int(int_sent_dy_bg)
                if _is_alive() and (int(residual_dx_bg) != 0 or int(residual_dy_bg) != 0):
                    nx = int(cur_x) + int(target_total_dx)
                    ny = int(cur_y) + int(target_total_dy)
                    ok = bool(_send_mouse_background(int(bound_hwnd), int(nx), int(ny),
                                                      int(_x0d78), 0, 0))
                    if not ok:
                        ok_all = False
                delta_parts = []
                if is_horizontal:
                    delta_parts.append(f"Δx={int(round(total_dx_float))}px")
                if is_vertical:
                    delta_parts.append(f"Δy={int(round(total_dy_float))}px")
                delta_str = _afd('Jg==').join(delta_parts) if delta_parts else _afd('xP70KQ==')
                done_cb(f"{tag} {axis_tag}(平滑): {'成功' if ok_all else '失败'} ({delta_str}, {n_steps}步×{step_interval_ms}ms)")
                return


            cum_x = 0.0
            cum_y = 0.0
            int_sent_dx_fg = 0
            int_sent_dy_fg = 0
            for i in range(int(n_steps)):
                if not _is_alive():
                    ok_all = False
                    break
                t01 = (float(i) + 1.0) / float(n_steps)
                target_x = float(total_dx_float) * float(t01)
                target_y = float(total_dy_float) * float(t01)
                step_dx_float = target_x - cum_x
                step_dy_float = target_y - cum_y
                cum_x = target_x
                cum_y = target_y
                step_dx = int(round(step_dx_float))
                step_dy = int(round(step_dy_float))
                if step_dx == 0 and step_dy == 0 and i < int(n_steps) - 1:

                    if i < int(n_steps) - 1:
                        try:
                            _precise_sleep_ms(int(step_interval_ms))
                        except Exception:
                            pass
                    continue
                ok = bool(_send_mouse_relative_foreground_inject(int(step_dx), int(step_dy), str(inject_mode), 0, int(hold_state)))
                int_sent_dx_fg += int(step_dx)
                int_sent_dy_fg += int(step_dy)
                if not ok:
                    ok_all = False
                if i < int(n_steps) - 1:
                    try:
                        _precise_sleep_ms(int(step_interval_ms))
                    except Exception:
                        pass




            residual_dx = int(target_total_dx) - int(int_sent_dx_fg)
            residual_dy = int(target_total_dy) - int(int_sent_dy_fg)
            if _is_alive() and (int(residual_dx) != 0 or int(residual_dy) != 0):
                ok = bool(_send_mouse_relative_foreground_inject(int(residual_dx), int(residual_dy), str(inject_mode), 0, int(hold_state)))
                if not ok:
                    ok_all = False
            delta_parts = []
            if is_horizontal:
                delta_parts.append(f"Δx={int(round(total_dx_float))}px")
            if is_vertical:
                delta_parts.append(f"Δy={int(round(total_dy_float))}px")
            delta_str = _afd('Jg==').join(delta_parts) if delta_parts else _afd('xP70KQ==')
            done_cb(f"{tag} {axis_tag}(平滑): {'成功' if ok_all else '失败'} ({delta_str}, {n_steps}步×{step_interval_ms}ms)")
        finally:
            _release_hold_keys()

    def _get_cursor_in_client(self, hwnd: int):
        
        if not sys.platform.startswith(_afd('fQOn')):
            return 0, 0
        try:
            import ctypes
            from ctypes import wintypes
        except Exception:
            return 0, 0
        try:
            user32 = ctypes.windll.user32
        except Exception:
            return 0, 0
        try:
            pt = wintypes.POINT()
            if not bool(user32.GetCursorPos(ctypes.byref(pt))):
                return 0, 0
            if not bool(user32.ScreenToClient(wintypes.HWND(int(hwnd)), ctypes.byref(pt))):
                return 0, 0
            return int(pt.x), int(pt.y)
        except Exception:
            return 0, 0

    def _finish_one(self, ok: bool, msg: str, cost_s: float, session_id: int, allow_continue: bool = True):
        try:
            if int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) != int(session_id):
                return
        except Exception:
            return
        try:
            self._stat_total += 1
        except Exception:
            pass
        if bool(ok):
            try:
                self._stat_success += 1
            except Exception:
                pass
        else:
            try:
                self._stat_fail += 1
            except Exception:
                pass
        try:
            self._stat_cost_s += max(0.0, float(cost_s))
        except Exception:
            pass
        try:
            self._append_term(str(msg))
        except Exception:
            pass

    def _get_current_cursor_pos(self):
        if not sys.platform.startswith(_afd('fQOn')):
            return 0, 0
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            pt = wintypes.POINT()
            if bool(user32.GetCursorPos(ctypes.byref(pt))):
                return int(pt.x), int(pt.y)
        except Exception:
            pass
        return 0, 0



    def _on_tick(self):
        if not bool(self._running):
            return
        try:
            if bool(getattr(self, _afd('VRi8dwFzaOSw5GYT7A=='), False)):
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
            session_id = int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0)
        except Exception:
            session_id = 0

        def _done(result: str, cost_s: float):
            try:
                if int(getattr(self, _afd('VRi8dwFpY/Gv5G4Vx5jk'), 0) or 0) != int(session_id):
                    return
            except Exception:
                return
            if not bool(getattr(self, _afd('VRi8dzBzaOU='), False)):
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

            try:
                press_us = int(getattr(self, _afd('VQaoaipFdvC5/nIk7YI='), 0) or 0)
                if press_us > 0:
                    self._stat_press_us += int(press_us)
                    self._stat_press_count += 1
                    if int(self._stat_press_min_us) <= 0 or int(press_us) < int(self._stat_press_min_us):
                        self._stat_press_min_us = int(press_us)
                    if int(press_us) > int(self._stat_press_max_us):
                        self._stat_press_max_us = int(press_us)
                self._last_press_us = 0
            except Exception:
                pass
            ok = (_afd('7OJZ/NSF') in str(result or "")) and (_afd('78548eq/') not in str(result or ""))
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

