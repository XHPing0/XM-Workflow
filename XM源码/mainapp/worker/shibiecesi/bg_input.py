














































from __future__ import annotations
import base64 as _afb
_afk = b"\xb2!_'\x8f\xd2mQ\xe1\xe5bqq\xf9\xd5\x15t\xe5F\xd1\xd4\xbc\x17b"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
import sys
import threading
import time
from ctypes import wintypes

BG_STRATEGY = _afd('wk4sUw==')









_x7a5c = (_afd('0UktSOK3MiaIgQUUBY68ew=='), _afd('0UktSOK3Mj2EggMSCI68exCKMQ=='))
_xf68c = 10.0
_xee36 = 0.06
_xa646 = 0.015
_xea0b: dict = {}
_xae9c = threading.Lock()



_xaa71: dict = {}
_xf261 = threading.Lock()








_x82b2 = (_afd('10U2Uw=='), _afd('wUI2Sfu7AT2A'), _afd('30QySA=='), _afd('wEQxQ+qgGjiFggcFGZamYQ=='))

_xb63c = 0x0200
_x25eb = 0x0201
_x416e = 0x0202
_xc2bd = 0x0203
_x4def = 0x0204
_xb548 = 0x0205
_xb11d = 0x0206
_xba67 = 0x0207
_xacf2 = 0x0208
_xa8c7 = 0x0209
_xb973 = 0x020B
_xdf34 = 0x020C
_xe35f = 0x020D


_x99c5 = frozenset((
    _xb63c,
    _x25eb, _x416e, _xc2bd,
    _x4def, _xb548, _xb11d,
    _xba67, _xacf2, _xa8c7,
    _xb973, _xdf34, _xe35f,
))

_x3918 = 0x0100
_x2a16 = 0x0101


_x7e87 = 0x0001
_xe1b5 = 0x0002
_xe5e0 = 0x0004





_x3697 = (_afd('0FM2Q+i3'), _afd('208vUvuhBCWE'), _afd('0U4xU+q8GSKIkQc='), _afd('208vUvu8Aj+CiQsUH40='))


_x326c = 0x0002

_x6a66 = None
_x2e41 = threading.Lock()




_x3ac2: dict = {}
_x6210 = 2.0


def _x35a3():
    global _x6a66
    dll = _x6a66
    if dll is not None:
        return dll
    with _x2e41:
        if _x6a66 is None:
            _x6a66 = ctypes.WinDLL(_afd('x1I6Vbzg'), use_last_error=True)
        return _x6a66


def _x3178() -> bool:
    import sys
    return sys.platform.startswith(_afd('xUgx'))


def _x6304(hwnd) -> int:
    try:
        h = int(hwnd or 0)
    except Exception:
        return 0
    return h if h > 0 else 0


def get_class_name(hwnd: int) -> str:
    try:
        buf = ctypes.create_unicode_buffer(256)
        _x35a3().GetClassNameW(wintypes.HWND(int(hwnd)), buf, 256)
        return str(buf.value or "")
    except Exception:
        return ""


def _x2d4d(cls_lower: str) -> bool:
    c = str(cls_lower or "").strip().lower()
    if not c:
        return False
    for kw in _x82b2:
        if kw in c:
            return True
    return False


class _xa21b(threading.Thread):
    







    def __init__(self, tgt_tid: int):
        super().__init__(daemon=True, name=f"bg-fakefocus-tid{int(tgt_tid)}")
        self.tgt_tid = int(tgt_tid)
        self.req_hwnd = 0
        self.req_lock = threading.Lock()
        self.req_wake = threading.Event()
        self.req_done = threading.Event()
        self.last_ok = False
        self.stop_flag = False
        self.last_used = time.monotonic()
        self.focus_since = 0.0
        self.orig_fg = 0
        self.last_focus_hwnd = 0

    def request(self, hwnd: int, timeout: float = 0.5) -> bool:
        with self.req_lock:
            self.req_hwnd = int(hwnd)
            self.req_done.clear()
            self.req_wake.set()
        if not self.req_done.wait(float(timeout)):
            return False
        return bool(self.last_ok)

    def stop(self) -> None:
        self.stop_flag = True
        self.req_wake.set()

    def run(self) -> None:
        attached = False
        try:
            if not _x3178():
                return
            user32 = _x35a3()
            kernel32 = ctypes.windll.kernel32



            try:
                user32.CreateWindowExW(0, _afd('4XUec8aR'), _afd('00cAReiNCzCKgAQeEoym'), 0,
                                       0, 0, 0, 0, None, None, None, None)
            except Exception:
                pass
            cur_tid = int(kernel32.GetCurrentThreadId() or 0)
            if cur_tid <= 0 or self.tgt_tid <= 0 or cur_tid == self.tgt_tid:
                return
            attached = bool(user32.AttachThreadInput(
                wintypes.DWORD(cur_tid), wintypes.DWORD(self.tgt_tid), wintypes.BOOL(True)))
            if not attached:
                return
            msg = wintypes.MSG()
            while True:
                woke = self.req_wake.wait(0.5)
                self.req_wake.clear()
                if self.stop_flag:
                    break
                if woke:
                    with self.req_lock:
                        hwnd = int(self.req_hwnd)
                    ok = False
                    try:
                        if hwnd > 0 and bool(user32.IsWindow(wintypes.HWND(hwnd))):
                            focused = int(user32.GetFocus() or 0)
                            if focused == hwnd:

                                ok = True
                            else:



                                dwell_left = (_xee36
                                              - (time.monotonic() - self.focus_since))
                                if dwell_left > 0:
                                    time.sleep(dwell_left)


                                if self.orig_fg <= 0:
                                    try:
                                        self.orig_fg = int(user32.GetForegroundWindow() or 0)
                                    except Exception:
                                        self.orig_fg = 0

                                ok = bool(user32.SetFocus(wintypes.HWND(hwnd)))
                                self.focus_since = time.monotonic()
                                self.last_focus_hwnd = int(hwnd) if ok else self.last_focus_hwnd
                                if ok:



                                    time.sleep(_xa646)
                    except Exception:
                        ok = False
                    self.last_ok = ok
                    self.last_used = time.monotonic()
                    self.req_done.set()
                    continue
                try:

                    while bool(user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1)):
                        user32.TranslateMessage(ctypes.byref(msg))
                        user32.DispatchMessageW(ctypes.byref(msg))
                except Exception:
                    pass
                if time.monotonic() > self.last_used + _xf68c:
                    break
        except Exception:
            pass
        finally:
            if attached:
                try:


                    try:
                        cur_fg = int(user32.GetForegroundWindow() or 0)
                        if (self.orig_fg > 0 and self.last_focus_hwnd > 0
                                and cur_fg == self.last_focus_hwnd
                                and bool(user32.IsWindow(wintypes.HWND(self.orig_fg)))):
                            user32.SetForegroundWindow(wintypes.HWND(self.orig_fg))
                    except Exception:
                        pass
                    user32.SetFocus(wintypes.HWND(0))
                except Exception:
                    pass
                try:
                    user32.AttachThreadInput(
                        wintypes.DWORD(int(ctypes.windll.kernel32.GetCurrentThreadId() or 0)),
                        wintypes.DWORD(self.tgt_tid), wintypes.BOOL(False))
                except Exception:
                    pass
            self.req_done.set()


def _x672f(hwnd: int) -> int:
    try:
        return int(_x35a3().GetWindowThreadProcessId(wintypes.HWND(int(hwnd)), None) or 0)
    except Exception:
        return 0


def _x24f7(hwnd: int) -> threading.Lock:
    
    tid = _x672f(hwnd)
    with _xf261:
        lock = _xaa71.get(tid)
        if lock is None:
            lock = threading.Lock()
            _xaa71[tid] = lock
        return lock


def _x6f85(hwnd: int) -> bool:
    cls = get_class_name(hwnd).strip().lower()
    if not cls:
        return False
    return any(kw in cls for kw in _x7a5c)


_FAKE_FOCUS_CACHE: dict = {}
_FAKE_FOCUS_TTL_S = 1.5


def ensure_fake_focus(hwnd: int) -> bool:
    
    h = _x6304(hwnd)
    if h <= 0 or not _x3178():
        return False
    # 刚刚已经给这个窗口假激活过就直接算成功: 否则每个按键事件都要跨线程
    # 问一次守卫线程 (还要 sleep 15ms + 停留 60ms), 一次后台单击就白花一百多毫秒。
    try:
        import time as _t
        _now = _t.monotonic()
        _last = _FAKE_FOCUS_CACHE.get(h)
        if _last is not None and (_now - float(_last)) < _FAKE_FOCUS_TTL_S:
            return True
    except Exception:
        _now = 0.0
    tid = _x672f(h)
    if tid <= 0:
        return False
    with _xae9c:
        keeper = _xea0b.get(tid)
        if keeper is None or not keeper.is_alive():
            keeper = _xa21b(tid)
            _xea0b[tid] = keeper
            keeper.start()
    ok = bool(keeper.request(h))
    if ok:
        try:
            _FAKE_FOCUS_CACHE[h] = time.monotonic()
        except Exception:
            pass
    return ok


def release_fake_focus(hwnd: int = 0) -> None:
    
    with _xae9c:
        if int(hwnd or 0) > 0:
            tid = _x672f(int(hwnd))
            keeper = _xea0b.pop(tid, None) if tid > 0 else None
            keepers = [keeper] if keeper is not None else []
        else:
            keepers = list(_xea0b.values())
            _xea0b.clear()
    for k in keepers:
        if k is not None:
            try:
                k.stop()
            except Exception:
                pass


def _xd6de(top_hwnd: int) -> int:
    




    try:
        tid = int(_x35a3().GetWindowThreadProcessId(wintypes.HWND(int(top_hwnd)), None) or 0)
    except Exception:
        return 0
    if tid <= 0:
        return 0

    class GUITHREADINFO(ctypes.Structure):
        _fields_ = [
            (_afd('0UMMTvW3'), wintypes.DWORD),
            (_afd('1E0+QPw='), wintypes.DWORD),
            (_afd('2lYxQ86xGTiXgA=='), wintypes.HWND),
            (_afd('2lYxQ8m9DiSS'), wintypes.HWND),
            (_afd('2lYxQ8yzHSWUlwc='), wintypes.HWND),
            (_afd('2lYxQ8K3AySukgwUAw=='), wintypes.HWND),
            (_afd('2lYxQ8K9GzSyjBgU'), wintypes.HWND),
            (_afd('2lYxQ8yzHzSV'), wintypes.HWND),
            (_afd('wEIcRv23GQ=='), wintypes.RECT),
        ]

    try:
        gti = GUITHREADINFO()
        gti.cbSize = wintypes.DWORD(ctypes.sizeof(GUITHREADINFO))
        if not bool(_x35a3().GetGUIThreadInfo(wintypes.DWORD(tid), ctypes.byref(gti))):
            return 0
        for cand in (gti.hwndFocus, gti.hwndCaret, gti.hwndActive):
            try:
                h = int(cand or 0)
            except Exception:
                h = 0
            if h > 0:
                return h
    except Exception:
        return 0
    return 0


def _xc1c9(top_hwnd: int) -> int:
    
    user32 = _x35a3()
    candidates: list = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _on_child(h, _l):
        try:
            h = int(h or 0)
            if h > 0 and _x2d4d(get_class_name(h)):
                visible = False
                enabled = False
                try:
                    visible = bool(user32.IsWindowVisible(wintypes.HWND(h)))
                    enabled = bool(user32.IsWindowEnabled(wintypes.HWND(h)))
                except Exception:
                    pass
                candidates.append((0 if (visible and enabled) else 1, h))
        except Exception:
            pass
        return True

    try:
        user32.EnumChildWindows(wintypes.HWND(int(top_hwnd)), _on_child, wintypes.LPARAM(0))
    except Exception:
        return 0
    if not candidates:
        return 0
    candidates.sort(key=lambda t: t[0])
    return int(candidates[0][1])


def resolve_keyboard_target(top_hwnd) -> int:
    





    if not _x3178():
        return 0
    h = _x6304(top_hwnd)
    if h <= 0:
        return 0
    try:
        if not bool(_x35a3().IsWindow(wintypes.HWND(h))):
            try:
                _x3ac2.pop(int(h), None)
            except Exception:
                pass
            return 0
    except Exception:
        pass

    import time as _time
    now = _time.perf_counter()
    try:
        cached = _x3ac2.get(int(h))
        if cached is not None:
            child, ts = cached
            if (now - float(ts)) < _x6210:
                try:
                    if bool(_x35a3().IsWindow(wintypes.HWND(int(child)))):
                        return int(child)
                except Exception:
                    pass
            _x3ac2.pop(int(h), None)
    except Exception:
        pass

    target = _xd6de(h)
    if target <= 0 or not _x6b5a(target):
        child = _xc1c9(h)
        if child > 0:
            target = child
    if target <= 0:
        target = h
    try:
        _x3ac2[int(h)] = (int(target), now)
    except Exception:
        pass
    return int(target)


def _x6b5a(hwnd: int) -> bool:
    




    h = _x6304(hwnd)
    if h <= 0:
        return False
    try:
        user32 = _x35a3()
        root = int(user32.GetAncestor(wintypes.HWND(h), 2) or 0)
        if root == h:

            return _x2d4d(get_class_name(h))
    except Exception:
        pass
    return True


def resolve_mouse_target(top_hwnd, client_x: int, client_y: int):
    




    if not _x3178():
        return _x6304(top_hwnd), int(client_x), int(client_y)
    h = _x6304(top_hwnd)
    if h <= 0:
        return 0, int(client_x), int(client_y)
    user32 = _x35a3()
    try:
        pt = wintypes.POINT(int(client_x), int(client_y))
        child = int(user32.ChildWindowFromPointEx(
            wintypes.HWND(h), pt,
            wintypes.UINT(_x7e87 | _xe1b5 | _xe5e0)) or 0)
    except Exception:
        child = 0
    if child <= 0 or child == h:
        return h, int(client_x), int(client_y)

    cls = get_class_name(child).strip().lower()
    if cls and any(kw in cls for kw in _x3697):
        return h, int(client_x), int(client_y)
    try:

        if not bool(user32.MapWindowPoints(wintypes.HWND(h), wintypes.HWND(child), ctypes.byref(pt), 1)):
            return h, int(client_x), int(client_y)
        return int(child), int(pt.x), int(pt.y)
    except Exception:
        return h, int(client_x), int(client_y)


def resolve_mouse_msg_target(top_hwnd, msg: int, client_x: int, client_y: int):
    
    if int(msg or 0) in _x99c5:
        return resolve_mouse_target(top_hwnd, client_x, client_y)
    return _x6304(top_hwnd), int(client_x), int(client_y)


def _xbd9e(hwnd: int, msg: int, wparam: int, lparam: int, *, strategy: str = "") -> bool:
    
    user32 = _x35a3()
    h = wintypes.HWND(int(hwnd))
    st = str(strategy or "").strip().lower() or str(BG_STRATEGY or _afd('wk4sUw==')).strip().lower()
    if st != _afd('wUQxQw=='):
        try:
            if bool(user32.PostMessageW(h, wintypes.UINT(int(msg)),
                                        wintypes.WPARAM(int(wparam)),
                                        wintypes.LPARAM(int(lparam)))):
                return True
        except Exception:
            pass
    try:

        res = ctypes.c_size_t(0)
        ok = bool(user32.SendMessageTimeoutW(
            h, wintypes.UINT(int(msg)), wintypes.WPARAM(int(wparam)),
            wintypes.LPARAM(int(lparam)),
            wintypes.UINT(_x326c), wintypes.DWORD(300),
            ctypes.byref(res)))
        return ok
    except Exception:
        return False


def auto_send_key(top_hwnd, vk: int, is_down: bool, *, strategy: str = "") -> bool:
    





    if not _x3178():
        return False
    v = int(vk or 0)
    if v <= 0:
        return False
    target = resolve_keyboard_target(top_hwnd)
    if target <= 0:
        return False
    user32 = _x35a3()
    try:
        scan = int(user32.MapVirtualKeyW(int(v), 0) or 0) & 0xFF
    except Exception:
        scan = 0
    extended_vks = {
        0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28,
        0x2D, 0x2E, 0x2C,
        0x6F, 0x90, 0xA3, 0xA5,
        0x5B, 0x5C, 0x5D,   # 左/右 Win、Menu (E0 前缀的扩展键)
    }
    lparam = 1 | (int(scan) << 16)
    if int(v) in extended_vks:
        lparam |= 1 << 24
    if not bool(is_down):
        lparam |= (1 << 30) | (1 << 31)
    msg = _x3918 if bool(is_down) else _x2a16







    try:
        root = int(_x35a3().GetAncestor(wintypes.HWND(int(target)), 2) or 0) or int(target)
        if _x6f85(root):
            with _x24f7(root):
                ensure_fake_focus(root)
                return _xbd9e(int(target), int(msg), int(v), int(lparam))
    except Exception:
        pass
    return _xbd9e(int(target), int(msg), int(v), int(lparam), strategy=str(strategy))


def send_key_message(top_hwnd, vk: int, is_down: bool, *, strategy: str = "",
                     mode: str = "") -> bool:
    """后台键盘投递入口: 按「窗口 -> 后台模式」分派 (模式表见 bg_modes)。

    mode 为空 = 按窗口自动挑 (内存绑定 -> 「窗口绑定.json」-> auto);
    auto 走的就是本文件原来的那套 (命中子窗口 + Chrome 类假激活 + post→sync 回退),
    因此不传 mode 的调用点行为与老版本完全一致。
    """
    try:
        from mainapp.worker.shibiecesi import bg_modes
        return bool(bg_modes.send_key(int(top_hwnd or 0), int(vk or 0), bool(is_down),
                                      mode=str(mode or "")))
    except Exception:
        return auto_send_key(top_hwnd, vk, is_down, strategy=str(strategy))


def send_key_message_with_focus(top_hwnd, vk: int, is_down: bool) -> bool:
    





    if not _x3178():
        return False
    h = _x6304(top_hwnd)
    if h <= 0:
        return False
    user32 = _x35a3()
    target = resolve_keyboard_target(h)
    if target <= 0:
        return False
    try:
        cur_tid = int(ctypes.windll.kernel32.GetCurrentThreadId() or 0)
        tgt_tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(h), None) or 0)
    except Exception:
        cur_tid = tgt_tid = 0
    attached = False
    if cur_tid > 0 and tgt_tid > 0 and cur_tid != tgt_tid:
        try:
            attached = bool(user32.AttachThreadInput(
                wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(True)))
        except Exception:
            attached = False
    try:
        try:
            user32.SetFocus(wintypes.HWND(int(target)))
        except Exception:
            pass
        return send_key_message(h, int(vk), bool(is_down))
    finally:
        if attached:
            try:
                user32.AttachThreadInput(
                    wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(False))
            except Exception:
                pass


def auto_send_mouse(top_hwnd, msg: int, wparam: int, client_x: int, client_y: int,
                    *, strategy: str = "") -> bool:
    
    if not _x3178():
        return False
    h = _x6304(top_hwnd)
    if h <= 0:
        return False
    target, x, y = resolve_mouse_msg_target(h, int(msg), int(client_x), int(client_y))
    if target <= 0:
        return False
    lp = ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)
    return _xbd9e(int(target), int(msg), int(wparam), int(lp), strategy=strategy)


def send_mouse_message(top_hwnd, msg: int, wparam: int, client_x: int, client_y: int,
                       *, strategy: str = "", mode: str = "") -> bool:
    """后台鼠标投递入口: 按「窗口 -> 后台模式」分派 (模式表见 bg_modes)。"""
    try:
        from mainapp.worker.shibiecesi import bg_modes
        return bool(bg_modes.send_mouse(int(top_hwnd or 0), int(msg), int(wparam),
                                        int(client_x), int(client_y), mode=str(mode or "")))
    except Exception:
        return auto_send_mouse(top_hwnd, msg, wparam, client_x, client_y, strategy=str(strategy))
