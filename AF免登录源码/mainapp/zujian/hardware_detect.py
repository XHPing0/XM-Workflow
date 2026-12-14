import base64 as _afb
_afk = b'\xbbf\xce\x99\xffm\xba\xea\x0eE\xc5\xa1\x85\x88\x1a\x12q\xf2U\n\xf8/\x9dd'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


































import ctypes
import ctypes.wintypes as wt
import os
import threading
import time
from dataclasses import dataclass
from typing import Optional, Tuple

from mainapp.zujian.lang_table import t as L





WM_INPUT = 0x00FF
HWND_MESSAGE = -3
RIDEV_INPUTSINK = 0x00000100
RIDEV_REMOVE = 0x00000001
ENUM_CURRENT_SETTINGS = 0xFFFFFFFF


_xab38 = 500

_xaf63 = [125, 250, 500, 1000, 2000, 4000, 8000]

_xc04c = 1000

_xa70d = 60





class POINTAPI(ctypes.Structure):
    _fields_ = [(_afd('ww=='), ctypes.c_long), (_afd('wg=='), ctypes.c_long)]


class MSG(ctypes.Structure):
    _fields_ = [
        (_afd('0xGg/Q=='), wt.HWND),
        (_afd('1gO96p4K3w=='), ctypes.c_uint),
        (_afd('zDav654A'), wt.WPARAM),
        (_afd('1zav654A'), wt.LPARAM),
        (_afd('zw+j/A=='), ctypes.c_uint),
        (_afd('yxI='), POINTAPI),
    ]


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        (_afd('zhWb6p4K37pvIqA='), ctypes.c_ushort),
        (_afd('zhWb6p4K3w=='), ctypes.c_ushort),
        (_afd('3xGI9Z4KyQ=='), ctypes.c_ulong),
        (_afd('0xGg/asMyI1rMQ=='), wt.HWND),
    ]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        (_afd('3xGa4I8I'), ctypes.c_ulong),
        (_afd('3xGd8IUI'), ctypes.c_ulong),
        (_afd('0yKr75YO3w=='), wt.HANDLE),
        (_afd('zDav654A'), wt.WPARAM),
    ]


class RAWMOUSE(ctypes.Structure):
    _fields_ = [
        (_afd('zhWI9Z4KyQ=='), ctypes.c_ushort),
        (_afd('zgqM7IsZ1YR9'), ctypes.c_ulong),
        (_afd('zgqc+Igvz556KqvS'), ctypes.c_ulong),
        (_afd('1yqv6os1'), ctypes.c_long),
        (_afd('1yqv6os0'), ctypes.c_long),
        (_afd('zgqL4Ysf26NgI6rT6Oluex6c'), ctypes.c_ulong),
    ]


class RAWINPUT_UNION(ctypes.Union):
    _fields_ = [(_afd('1gm76po='), RAWMOUSE)]


class RAWINPUT(ctypes.Structure):
    _fields_ = [
        (_afd('0wOv/Zof'), RAWINPUTHEADER),
        (_afd('3we6+A=='), RAWINPUT_UNION),
    ]


class _x1291(ctypes.Structure):
    

    _fields_ = [
        (_afd('3wuK/IkE2Y9AJKjE'), ctypes.c_wchar * 32),
        (_afd('3wud6ZoO7I98NqzO6w=='), wt.WORD),
        (_afd('3wuK65Yb35hYILfS7Od0'), wt.WORD),
        (_afd('3wud8IUI'), wt.WORD),
        (_afd('3wuK65Yb35hLPbHT5A=='), wt.WORD),
        (_afd('3wuI8JoB3pk='), wt.DWORD),
        (_afd('3wue9owEzoNhK50='), wt.LONG),
        (_afd('3wue9owEzoNhK5w='), wt.LONG),
        (_afd('3wuK8Iwd1ot3CrfI4OZucwWbOmQ='), wt.DWORD),
        (_afd('3wuK8Iwd1ot3A6zZ4OxVZwWCIH4='), wt.DWORD),
        (_afd('3wuN9pMCyA=='), wt.SHORT),
        (_afd('3wuK7I8B35I='), wt.SHORT),
        (_afd('3wuXy5oe1YZ7MazO6w=='), wt.SHORT),
        (_afd('3wuazbAdzoNhKw=='), wt.SHORT),
        (_afd('3wuN9pMB255r'), wt.SHORT),
        (_afd('3wuI9o0A9ItjIA=='), ctypes.c_wchar * 32),
        (_afd('3wuC9pg905JrKbY='), wt.WORD),
        (_afd('3wuM8Ise6o98FaDN'), wt.DWORD),
        (_afd('3wue/JMe7YNqMa0='), wt.DWORD),
        (_afd('3wue/JMe8o9nIq3V'), wt.DWORD),
        (_afd('3wuK8Iwd1ot3A6nA4vs='), wt.DWORD),
        (_afd('3wuK8Iwd1ot3A7fE9P1/fBKL'), wt.DWORD),
        (_afd('3wuH2rIg355mKqE='), wt.DWORD),
        (_afd('3wuH2rIk1J5rK7E='), wt.DWORD),
        (_afd('3wuD/JsE2753NaA='), wt.DWORD),
        (_afd('3wuK8IsF35haPLXE'), wt.DWORD),
        (_afd('3wuc/IwIyJxrIfQ='), wt.DWORD),
        (_afd('3wuc/IwIyJxrIfc='), wt.DWORD),
        (_afd('3wue+JED04RpEqzF8eA='), wt.DWORD),
        (_afd('3wue+JED04RpDaDI4uBu'), wt.DWORD),
    ]









_xc8a2 = ctypes.WinDLL(_afd('zhWr68xf'), use_last_error=True)
_x2bd0 = ctypes.WinDLL(_afd('0AO895oBidg='), use_last_error=True)

_xc8a2.CreateWindowExW.restype = ctypes.c_void_p
_xc8a2.CreateWindowExW.argtypes = [
    wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID,
]
_x2bd0.GetModuleHandleW.restype = wt.HINSTANCE
_x2bd0.GetModuleHandleW.argtypes = [wt.LPCWSTR]
_xc8a2.DestroyWindow.restype = wt.BOOL
_xc8a2.DestroyWindow.argtypes = [wt.HWND]
_xc8a2.RegisterRawInputDevices.restype = wt.BOOL
_xc8a2.RegisterRawInputDevices.argtypes = [ctypes.c_void_p, wt.UINT, wt.UINT]
_xc8a2.PeekMessageW.restype = wt.BOOL
_xc8a2.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT]
_xc8a2.GetMessageW.restype = ctypes.c_long
_xc8a2.GetMessageW.argtypes = [ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT]
_xc8a2.GetRawInputData.restype = wt.UINT
_xc8a2.GetRawInputData.argtypes = [
    ctypes.c_void_p, wt.UINT, ctypes.c_void_p, ctypes.POINTER(wt.UINT), wt.UINT,
]
_xc8a2.EnumDisplaySettingsW.restype = wt.BOOL
_xc8a2.EnumDisplaySettingsW.argtypes = [wt.LPCWSTR, wt.DWORD, ctypes.c_void_p]





def detect_monitor_refresh_hz() -> Tuple[int, str]:
    





    try:
        dm = _x1291()
        dm.dmSize = ctypes.sizeof(_x1291)
        ok = _xc8a2.EnumDisplaySettingsW(
            None, ENUM_CURRENT_SETTINGS, ctypes.byref(dm))
        if ok and int(dm.dmDisplayFrequency or 0) > 1:
            return int(dm.dmDisplayFrequency), _afd('/gi79LsEyZpiJLzy4Pxuex+VJl0=')
    except Exception:
        pass
    return 60, _afd('3Qei9Z0M2YE=')





def get_smooth_speed_max() -> int:
    
    return int(_xc04c)


def compute_default_smooth_speed() -> int:
    














    try:
        rhz, _src = detect_monitor_refresh_hz()
    except Exception:
        rhz = int(_xa70d)
    try:
        rhz = int(rhz or 0)
    except Exception:
        rhz = 0
    if rhz < 30:
        rhz = int(_xa70d)
    default_hz = 3 * int(rhz)
    default_hz = max(1, min(int(_xc04c), int(default_hz)))
    return int(default_hz)





class _xbc21:
    

















    def __init__(self, max_window_s: float = 1.2, min_events: int = 30):
        self._max_window_s = float(max_window_s)
        self._min_events = int(min_events)
        self._timestamps: list = []
        self._lock = threading.Lock()
        self._done = threading.Event()
        self._result_hz: Optional[int] = None
        self._hwnd = 0
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()

    def start(self):
        self._thread = threading.Thread(
            target=self._thread_main,
            name=_afd('6wmi9ZYD3bhvMaDs4OlpZwOXJw=='),
            daemon=True,
        )
        self._thread.start()

    def _thread_main(self):
        try:
            hInstance = _x2bd0.GetModuleHandleW(None)
            if not hInstance:
                return
            self._hwnd = _xc8a2.CreateWindowExW(
                0, _afd('6DKPzbYu'), _afd('6wmi9ZYD3bhvMaDs4OlpZwOXJ12WSw=='), 0,
                0, 0, 0, 0,
                ctypes.c_void_p(HWND_MESSAGE), None, hInstance, None,
            )
            if not self._hwnd:
                return

            rid = RAWINPUTDEVICE()
            rid.usUsagePage = 0x01
            rid.usUsage = 0x02
            rid.dwFlags = RIDEV_INPUTSINK
            rid.hwndTarget = wt.HWND(self._hwnd)
            ok = _xc8a2.RegisterRawInputDevices(
                ctypes.byref(rid), 1, ctypes.sizeof(RAWINPUTDEVICE)
            )
            if not ok:
                return

            deadline = time.perf_counter() + self._max_window_s
            msg = MSG()
            while not self._stop.is_set() and time.perf_counter() < deadline:
                ret = _xc8a2.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
                if ret:
                    got = _xc8a2.GetMessageW(ctypes.byref(msg), None, 0, 0)
                    if got <= 0 or got == -1:
                        break
                    if msg.message == WM_INPUT:


                        try:
                            size = ctypes.c_uint(ctypes.sizeof(RAWINPUT))
                            raw = RAWINPUT()
                            r = _xc8a2.GetRawInputData(
                                ctypes.c_void_p(msg.lParam),
                                0x10000003,
                                ctypes.byref(raw),
                                ctypes.byref(size),
                                ctypes.sizeof(RAWINPUTHEADER),
                            )
                            if r > 0 and raw.header.dwType == 0:
                                m = raw.data.mouse
                                if (int(m.lLastX) | int(m.lLastY)) != 0:
                                    with self._lock:
                                        self._timestamps.append(time.perf_counter_ns())
                        except Exception:
                            pass
                        if len(self._timestamps) >= self._min_events + 1:
                            break
                else:
                    _x2bd0.Sleep(1)
        except Exception:
            pass
        finally:
            self._cleanup()
            self._compute_result()
            self._done.set()

    def _cleanup(self):
        try:
            rid = RAWINPUTDEVICE()
            rid.usUsagePage = 0x01
            rid.usUsage = 0x02
            rid.dwFlags = RIDEV_REMOVE
            _xc8a2.RegisterRawInputDevices(
                ctypes.byref(rid), 1, ctypes.sizeof(RAWINPUTDEVICE)
            )
        except Exception:
            pass
        try:
            if self._hwnd:
                _xc8a2.DestroyWindow(wt.HWND(self._hwnd))
        except Exception:
            pass
        self._hwnd = 0

    def _compute_result(self):
        with self._lock:
            ts = list(self._timestamps)
        if len(ts) < 2:
            return
        deltas = []
        for i in range(1, len(ts)):
            d = ts[i] - ts[i - 1]
            if d > 0:
                deltas.append(d)
        if len(deltas) < 2:
            return
        deltas.sort()
        median_ns = deltas[len(deltas) // 2]
        if median_ns <= 0:
            return
        hz = int(round(1e9 / float(median_ns)))
        if hz < 30:
            hz = 30
        if hz > 16000:
            hz = 16000

        nearest = min(_xaf63, key=lambda x: abs(x - hz))
        if nearest > 0 and abs(nearest - hz) / float(nearest) < 0.20:
            hz = nearest
        self._result_hz = int(hz)

    def stop(self):
        self._stop.set()

    def wait(self, timeout: float) -> Tuple[Optional[int], str]:
        self._done.wait(timeout=float(timeout))
        if self._result_hz is not None:
            return self._result_hz, _afd('0wO765YezoNt')
        return None, _afd('zw+j/JAYzg==')


def detect_mouse_polling_hz(detect_timeout: float = 1.5) -> Tuple[int, str]:
    








    try:
        m = _xbc21(max_window_s=max(0.4, detect_timeout - 0.3),
                                 min_events=30)
        m.start()
        hz, src = m.wait(timeout=detect_timeout)
        try:
            m.stop()
        except Exception:
            pass
        if hz is not None:
            return int(hz), str(src)
    except Exception:
        pass
    return 1000, _afd('3wOo+IoBzg==')





def compute_recommended_interval_ms(mouse_hz: int, monitor_hz: int) -> Tuple[int, int]:
    




    try:
        mhz = int(mouse_hz or 0)
    except Exception:
        mhz = 0
    try:
        rhz = int(monitor_hz or 0)
    except Exception:
        rhz = 0
    if mhz < 30:
        mhz = 1000
    if rhz < 30:
        rhz = 60
    target = min(mhz, 2 * rhz, _xab38)
    if target < 30:
        target = 30
    interval_ms = int(round(1000.0 / float(target)))
    if interval_ms < 1:
        interval_ms = 1
    if interval_ms > 1000:
        interval_ms = 1000
    return interval_ms, int(target)





@dataclass
class HardwareInfo:
    mouse_hz: int = 0
    mouse_source: str = ""
    monitor_hz: int = 0
    monitor_source: str = ""
    target_density_hz: int = 0
    recommended_interval_ms: int = 0
    detected_at: float = 0.0
    cpu_logical: int = 0
    memory_gb: float = 0.0

    @property
    def max_parallel_threads(self) -> int:
        logical = max(1, int(self.cpu_logical or 1))
        limit = min(max(logical - 2, 1), 8)
        if self.memory_gb and self.memory_gb < 4:
            limit = min(limit, 2)
        elif self.memory_gb and self.memory_gb < 8:
            limit = min(limit, 4)
        return max(1, int(limit))

    def is_valid(self) -> bool:
        return self.monitor_hz > 0 and self.recommended_interval_ms > 0

    def summary_text(self) -> str:
        
        if not self.is_valid():
            return L(_afd('3wqpxpca5Zl7KKjA9/FFdhSGMGmMRvMD'))
        return L(_afd('3wqpxpca5Zl7KKjA9/FFdByG')).format(
            mouse_hz=self.mouse_hz,
            monitor_hz=self.monitor_hz,
            cpu_logical=self.cpu_logical,
            max_threads=self.max_parallel_threads,
        )

    def tooltip_text(self) -> str:
        
        if not self.is_valid():
            return L(_afd('3wqpxpca5Z5nNZrF4Px/cQWbO20='))
        ts = ""
        if self.detected_at > 0:
            try:
                ts = time.strftime(_afd('nj/jvJJAn44uYI2boMUgNyI='),
                                   time.localtime(self.detected_at))
            except Exception:
                ts = ""
        lines = [
            L(_afd('3wqpxpca5Z5nNZrM6v1pdy6ANH6d')).format(mouse_hz=self.mouse_hz, mouse_source=self.mouse_source),
            L(_afd('3wqpxpca5Z5nNZrM6uZzZh6ACniZW/g=')).format(monitor_hz=self.monitor_hz, monitor_source=self.monitor_source),
            L(_afd('3wqpxpca5Z5nNZrV5Pp9dwWtMW+WXPQQwg==')).format(target_density=self.target_density_hz),
            L(_afd('3wqpxpca5Z5nNZrI6/x/YAeTOQ==')).format(recommended_interval=self.recommended_interval_ms),
            L(_afd('3wqpxpca5Z5nNZrH6vp3Zx2T')),
        ]
        if ts:
            lines.append(L(_afd('3wqpxpca5Z5nNZrF4Px/cQWXMVWZWw==')).format(ts=ts))
        lines.append(L(_afd('3wqpxpca5Z5nNZrC6eF5eS6AMG6dW/gHzw==')))
        return _afd('sQ==').join(lines)


_info: Optional[HardwareInfo] = None
_xc477 = threading.Lock()


def _xa2e2() -> float:
    try:
        import psutil
        return float(psutil.virtual_memory().total) / (1024 ** 3)
    except Exception:
        return 0.0


def get_hardware_info(force_redetect: bool = False) -> HardwareInfo:
    





    global _info
    with _xc477:
        if _info is not None and not force_redetect and _info.is_valid():
            return _info

        monitor_hz, monitor_src = detect_monitor_refresh_hz()
        mouse_hz, mouse_src = detect_mouse_polling_hz()
        interval_ms, target_hz = compute_recommended_interval_ms(mouse_hz, monitor_hz)

        info = HardwareInfo(
            mouse_hz=int(mouse_hz),
            mouse_source=str(mouse_src),
            monitor_hz=int(monitor_hz),
            monitor_source=str(monitor_src),
            target_density_hz=int(target_hz),
            recommended_interval_ms=int(interval_ms),
            detected_at=time.time(),
            cpu_logical=int(os.cpu_count() or 1),
            memory_gb=_xa2e2(),
        )
        _info = info
        return info


def get_cached_hardware_info() -> Optional[HardwareInfo]:
    
    return _info
