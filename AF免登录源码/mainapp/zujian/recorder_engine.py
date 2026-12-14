import base64 as _afb
_afk = b'\xaf3\x94\xea!?&S\xae3\x17\x897\xdb\x9b\xf7)V\x08\xcd\x01\x0f\xc7\xf6'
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
import collections
import queue
import threading
import time
from dataclasses import dataclass
from typing import List, Optional, Callable, Dict, Any, Tuple

from PySide6.QtCore import QObject, Signal

from mainapp.zujian.lang_table import t as L





def _xa5ee() -> int:
    




    try:
        from mainapp.zujian.hardware_detect import detect_monitor_refresh_hz
        hz, _src = detect_monitor_refresh_hz()
        if hz > 0:
            ms = int(round(1000.0 / float(hz)))
            if ms < 1:
                ms = 1
            if ms > 33:
                ms = 33
            return ms
    except Exception:
        pass
    try:
        from PySide6.QtWidgets import QApplication
        scr = QApplication.primaryScreen()
        if scr is not None:
            rate = float(scr.refreshRate() or 0.0)
            if rate > 0.0:
                ms = int(round(1000.0 / rate))
                if ms < 1:
                    ms = 1
                if ms > 33:
                    ms = 33
                return ms
    except Exception:
        pass
    return 16


def _xf6e4() -> int:
    

























    try:
        from mainapp.zujian.hardware_detect import get_cached_hardware_info
        cached = get_cached_hardware_info()
        if cached is not None and cached.is_valid():
            v = int(cached.recommended_interval_ms or 0)
            if v > 0:
                if v < 1:
                    v = 1
                if v > 33:
                    v = 33
                return v
    except Exception:
        pass
    frame_ms = _xa5ee()
    if frame_ms < 1:
        frame_ms = 1
    if frame_ms > 33:
        frame_ms = 33
    return frame_ms






VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LSHIFT = 0xA0
VK_RSHIFT = 0xA1
VK_LCONTROL = 0xA2
VK_RCONTROL = 0xA3
VK_LMENU = 0xA4
VK_RMENU = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C

_x9d98 = {0x70, 0x71, 0x1B}

_x996d = {
    VK_SHIFT, VK_CONTROL, VK_MENU,
    VK_LSHIFT, VK_RSHIFT, VK_LCONTROL, VK_RCONTROL, VK_LMENU, VK_RMENU,
    VK_LWIN, VK_RWIN,
}







_x3214 = {
    0x09: [(0x4, _afd('7l/gwXVeRA=='))],
    0x73: [(0x4, _afd('7l/gwWcL'))],
    0x4C: [(0x8, _afd('+Fr6wW0='))],
    0x44: [(0x8, _afd('+Fr6wWU='))],
    0x45: [(0x8, _afd('+Fr6wWQ='))],
    0x52: [(0x8, _afd('+Fr6wXM='))],
    0x1B: [(0x2, _afd('7Efmhgp6VTA=')), (0x4, _afd('7l/gwWRMRQ=='))],
    0x20: [(0x4, _afd('7l/gwXJPRzDL'))],
    0x21: [(0x4, _afd('7l/gwXFeQTb7Qw=='))],
    0x22: [(0x4, _afd('7l/gwXFeQTbqXGDn'))],
}




_xff3a = [
    (0x10, 0x1), (0xA0, 0x1), (0xA1, 0x1),
    (0x11, 0x2), (0xA2, 0x2), (0xA3, 0x2),
    (0x12, 0x4), (0xA4, 0x4), (0xA5, 0x4),
    (0x5B, 0x8), (0x5C, 0x8),
]


WM_INPUT = 0x00FF
WM_QUIT = 0x0012
HWND_MESSAGE = -3
RIDEV_INPUTSINK = 0x00000100
RIDEV_REMOVE = 0x00000001
RIM_TYPEMOUSE = 0
RIM_TYPEKEYBOARD = 1
RIM_TYPEHID = 2
RID_INPUT = 0x10000003
MOUSE_MOVE_RELATIVE = 0x0000
MOUSE_MOVE_ABSOLUTE = 0x0001
MOUSE_VIRTUAL_DESKTOP = 0x0002

RI_MOUSE_LEFT_BUTTON_DOWN   = 0x0001
RI_MOUSE_LEFT_BUTTON_UP     = 0x0002
RI_MOUSE_RIGHT_BUTTON_DOWN  = 0x0004
RI_MOUSE_RIGHT_BUTTON_UP    = 0x0008
RI_MOUSE_MIDDLE_BUTTON_DOWN = 0x0010
RI_MOUSE_MIDDLE_BUTTON_UP   = 0x0020
RI_MOUSE_BUTTON_4_DOWN      = 0x0040
RI_MOUSE_BUTTON_4_UP        = 0x0080
RI_MOUSE_BUTTON_5_DOWN      = 0x0100
RI_MOUSE_BUTTON_5_UP        = 0x0200
RI_MOUSE_WHEEL              = 0x0400
RI_MOUSE_HWHEEL             = 0x0800

RI_KEY_MAKE = 0
RI_KEY_BREAK = 1
RI_KEY_E0 = 2




class POINTAPI(ctypes.Structure):
    _fields_ = [(_afd('1w=='), ctypes.c_long), (_afd('1g=='), ctypes.c_long)]







class CURSORINFO(ctypes.Structure):
    _fields_ = [
        (_afd('zFHHg1ta'), ctypes.c_uint),
        (_afd('yV/1jVI='), ctypes.c_uint),
        (_afd('x3DhmFJQVA=='), ctypes.c_void_p),
        (_afd('30fHiVNaQz3+XGQ='), POINTAPI),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        (_afd('x0T6jg=='), wt.HWND),
        (_afd('wlbnmUBYQw=='), ctypes.c_uint),
        (_afd('2GP1mEBS'), wt.WPARAM),
        (_afd('w2P1mEBS'), wt.LPARAM),
        (_afd('21r5jw=='), ctypes.c_uint),
        (_afd('30c='), POINTAPI),
    ]


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        (_afd('2kDBmUBYQwPPVHI='), ctypes.c_ushort),
        (_afd('2kDBmUBYQw=='), ctypes.c_ushort),
        (_afd('y0TShkBYVQ=='), ctypes.c_ulong),
        (_afd('x0T6jnVeVDTLRw=='), wt.HWND),
    ]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        (_afd('y0TAk1Fa'), ctypes.c_ulong),
        (_afd('y0THg1ta'), ctypes.c_ulong),
        (_afd('x3fxnEhcQw=='), wt.HANDLE),
        (_afd('2GP1mEBS'), wt.WPARAM),
    ]


class RAWMOUSE(ctypes.Structure):
    _fields_ = [
        (_afd('2kDShkBYVQ=='), ctypes.c_ushort),
        (_afd('2l/Wn1VLST3d'), ctypes.c_ulong),
        (_afd('2l/Gi1Z9UyfaXHn6'), ctypes.c_ulong),
        (_afd('w3/1mVVn'), ctypes.c_long),
        (_afd('w3/1mVVm'), ctypes.c_long),
        (_afd('2l/RklVNRxrAVXj7WrrvnkY4'), ctypes.c_ulong),
    ]


class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [
        (_afd('4lL/j2JQQjY='), ctypes.c_ushort),
        (_afd('6V/1jVI='), ctypes.c_ushort),
        (_afd('/Vbnj1NJQzc='), ctypes.c_ushort),
        (_afd('+Xjxkw=='), ctypes.c_ushort),
        (_afd('4lbnmUBYQw=='), ctypes.c_uint),
        (_afd('2l/RklVNRxrAVXj7WrrvnkY4'), ctypes.c_ulong),
    ]


class RAWHID(ctypes.Structure):
    _fields_ = [
        (_afd('y0THg1tabjrK'), ctypes.c_ulong),
        (_afd('y0TXhVRRUg=='), ctypes.c_ulong),
        (_afd('zWH1nWVeUjI='), ctypes.c_byte * 1),
    ]


class RAWINPUT_UNION(ctypes.Union):
    _fields_ = [
        (_afd('wlzhmUQ='), RAWMOUSE),
        (_afd('xFbtiE5eVDc='), RAWKEYBOARD),
        (_afd('x1rw'), RAWHID),
    ]


class RAWINPUT(ctypes.Structure):
    _fields_ = [
        (_afd('x1b1jkRN'), RAWINPUTHEADER),
        (_afd('y1Lgiw=='), RAWINPUT_UNION),
    ]

class RAWINPUTDEVICELIST(ctypes.Structure):
    



    _fields_ = [
        (_afd('x3fxnEhcQw=='), ctypes.c_void_p),
        (_afd('y0TAk1Fa'), ctypes.c_uint),
    ]





@dataclass
class RecordEvent:
    type: str
    time_ms: int
    x: int = 0
    y: int = 0
    button: str = ""
    vk: int = 0
    delta: int = 0
    text: str = ""
    mods: int = 0
    dx: int = 0
    dy: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            _afd('20rkjw=='): str(self.type),
            _afd('21r5j35SVQ=='): int(self.time_ms),
            _afd('1w=='): int(self.x),
            _afd('1g=='): int(self.y),
            _afd('zUbgnk5R'): str(self.button),
            _afd('2Vg='): int(self.vk),
            _afd('y1b4nkA='): int(self.delta),
            _afd('21bsng=='): str(self.text),
            _afd('wlzwmQ=='): int(self.mods),
            _afd('y0s='): int(self.dx),
            _afd('y0o='): int(self.dy),
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> _afd('/Vb3hVNbYyXLXWM='):
        return cls(
            type=str(d.get(_afd('20rkjw=='), "")),
            time_ms=int(d.get(_afd('21r5j35SVQ=='), 0)),
            x=int(d.get(_afd('1w=='), 0)),
            y=int(d.get(_afd('1g=='), 0)),
            button=str(d.get(_afd('zUbgnk5R'), "")),
            vk=int(d.get(_afd('2Vg='), 0)),
            delta=int(d.get(_afd('y1b4nkA='), 0)),
            text=str(d.get(_afd('21bsng=='), "")),
            mods=int(d.get(_afd('wlzwmQ=='), 0)),
            dx=int(d.get(_afd('y0s='), 0)),
            dy=int(d.get(_afd('y0o='), 0)),
        )





class _RecordEvent:
    
    __slots__ = (_afd('20rkjw=='), _afd('21r5j35SVQ=='), _afd('1w=='), _afd('1g=='), _afd('zUbgnk5R'), _afd('2Vg='), _afd('y1b4nkA='), _afd('21bsng=='), _afd('wlzwmQ=='), _afd('y0s='), _afd('y0o='))

    def __init__(self):
        self.type = ""
        self.time_ms = 0
        self.x = 0
        self.y = 0
        self.button = ""
        self.vk = 0
        self.delta = 0
        self.text = ""
        self.mods = 0
        self.dx = 0
        self.dy = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            _afd('20rkjw=='): self.type, _afd('21r5j35SVQ=='): self.time_ms,
            _afd('1w=='): self.x, _afd('1g=='): self.y, _afd('zUbgnk5R'): self.button,
            _afd('2Vg='): self.vk, _afd('y1b4nkA='): self.delta, _afd('21bsng=='): self.text,
            _afd('wlzwmQ=='): self.mods,
            _afd('y0s='): self.dx, _afd('y0o='): self.dy,
        }




class RecorderEngine(QObject):
    






    event_added = Signal(dict)
    state_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lock = threading.Lock()
        self._events: List[Any] = []


        self._thread: Optional[threading.Thread] = None
        self._stop_evt = threading.Event()
        self._hwnd = 0

        self._state = _afd('xlf4jw==')
        self._started_at_ms = 0
        self._started_perf_ns: int = 0
        self._pause_offset_ms = 0








        self._last_known_elapsed_ns: Optional[int] = None

        self._event_count: int = 0
        self._pause_evt = threading.Event()
        self._pause_evt.set()

        self._config: Dict[str, Any] = {}

        self._target_rect: Optional[Tuple[int, int, int, int]] = None
        self._bound_hwnd: int = 0

        self._last_mouse_ts_ms = 0
        self._last_mouse_xy: Optional[Tuple[int, int]] = None
        self._frame_ms_cache: int = 16

        self._pressed_mods = 0






        self._pressed_keys: set = set()
        self._pressed_buttons: set = set()










        self._rel_agg_dx: int = 0
        self._rel_agg_dy: int = 0


        self._rel_agg_time_ms: int = 0



        self._last_rel_emit_ms = None




        self._rel_agg_abs_cap: int = 32

        self._listeners: List[Callable[[str, Any], None]] = []

        self._suppress_self = False
        self._suppress_until_ms: float = 0.0


        self._raw_x: int = 0
        self._raw_y: int = 0






        self._last_cursor_pos: Optional[Tuple[int, int]] = None
        self._last_move_type: str = ""


        self._known_devices: set = set()


        self._hot_filter_move: bool = False
        self._hot_record_mode: int = 0
        self._hot_record_wheel: bool = True
        self._hot_record_mod: bool = True
        self._hot_interval_ms: int = 0





        self._hot_min_interval_ms: int = 5
        self._hot_scope: int = 0


        self._hot_ring: collections.deque = collections.deque(maxlen=131072)
        self._flush_timer = None
        self._flush_batch_max = 96


    def add_listener(self, fn: Callable[[str, Any], None]):
        pass

    def remove_listener(self, fn):
        pass

    def set_config(self, cfg: Dict[str, Any]):
        with self._lock:
            self._config = dict(cfg or {})
            self._sync_hot_cache_locked()

    def _sync_hot_cache_locked(self):
        cfg = self._config or {}
        try:
            self._hot_filter_move = bool(cfg.get(_afd('yVr4nkRNeT7BRXI='), False))
        except Exception:
            self._hot_filter_move = False
        try:
            mode_str = str(cfg.get(_afd('wlzwjw=='), "") or "")
        except Exception:
            mode_str = ""
        if _afd('S4gRA7WRwcg2') in mode_str:
            self._hot_record_mode = 1
        elif _afd('S4gRA52fwPMp') in mode_str:
            self._hot_record_mode = 2
        else:
            self._hot_record_mode = 0
        try:
            self._hot_record_wheel = bool(cfg.get(_afd('3Vb3hVNbeSTGVnLl'), True))
        except Exception:
            self._hot_record_wheel = True
        try:
            self._hot_record_mod = bool(cfg.get(_afd('3Vb3hVNbeT7BVw=='), True))
        except Exception:
            self._hot_record_mod = True
        try:
            raw_interval = int(cfg.get(_afd('xl3gj1NJRz/xXmQ='), 0) or 0)
        except Exception:
            raw_interval = 0
        if raw_interval < 0:
            try:
                self._hot_interval_ms = max(1, int(self._frame_ms_cache or 16))
            except Exception:
                self._hot_interval_ms = 16
        else:
            self._hot_interval_ms = max(0, raw_interval)



        try:
            if _afd('wlr6tUhRUjbcRXblaLbo') in cfg and cfg[_afd('wlr6tUhRUjbcRXblaLbo')] is not None:
                raw_min = int(cfg[_afd('wlr6tUhRUjbcRXblaLbo')])
            else:
                raw_min = _xf6e4()
        except Exception:
            raw_min = _xf6e4()
        if raw_min < 0:
            raw_min = 0
        elif raw_min > 1000:
            raw_min = 1000
        self._hot_min_interval_ms = raw_min


        try:
            if _afd('3Vb4tUBYQQzPUWTWVLrr') in cfg and cfg[_afd('3Vb4tUBYQQzPUWTWVLrr')] is not None:
                _cap = int(cfg[_afd('3Vb4tUBYQQzPUWTWVLrr')])
                if _cap < 4:
                    _cap = 4
                if _cap > 1024:
                    _cap = 1024
                self._rel_agg_abs_cap = _cap
            else:


                pass
        except Exception:
            pass
        try:
            scope_str = str(cfg.get(_afd('3FD7mkQ='), "") or "")
        except Exception:
            scope_str = ""
        self._hot_scope = 1 if _afd('SIgFD4+lwfk51pgq') in scope_str else 0
    def set_bound_window(self, hwnd: int, rect: Optional[Tuple[int, int, int, int]]):
        self._bound_hwnd = int(hwnd or 0)
        self._target_rect = rect

    def is_running(self) -> bool:
        return self._state in (_afd('3Vb3hVNbTz3J'), _afd('31LhmURb'), _afd('zFzhhFVWSDQ='))

    def get_state(self) -> str:
        return self._state

    def get_last_move_type(self) -> str:
        



        return str(self._last_move_type or "")

    def get_events(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [self._event_to_dict(ev) for ev in self._events]

    def get_event_dicts(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [self._event_to_dict(ev) for ev in self._events]

    def clear_events(self):
        with self._lock:
            self._events.clear()
            self._event_count = 0
            self._last_move_type = ""
            self._last_cursor_pos = None

            self._rel_agg_dx = 0
            self._rel_agg_dy = 0
            self._rel_agg_time_ms = 0
            self._last_rel_emit_ms = None
        try:
            self._hot_ring.clear()
        except Exception:
            pass
        try:
            self._pressed_keys.clear()
            self._pressed_buttons.clear()
        except Exception:
            pass

    def get_event_count(self) -> int:
        return self._event_count

    def load_events(self, events: List[Dict[str, Any]]):
        new_list: List[Any] = []
        for e in (events or []):
            if not isinstance(e, dict):
                continue
            ne = _RecordEvent()
            ne.type = str(e.get(_afd('20rkjw=='), "") or "")
            ne.time_ms = int(e.get(_afd('21r5j35SVQ=='), 0) or 0)
            ne.x = int(e.get(_afd('1w=='), 0) or 0)
            ne.y = int(e.get(_afd('1g=='), 0) or 0)
            ne.button = str(e.get(_afd('zUbgnk5R'), "") or "")
            ne.vk = int(e.get(_afd('2Vg='), 0) or 0)
            ne.delta = int(e.get(_afd('y1b4nkA='), 0) or 0)
            ne.text = str(e.get(_afd('21bsng=='), "") or "")
            ne.mods = int(e.get(_afd('wlzwmQ=='), 0) or 0)
            ne.dx = int(e.get(_afd('y0s='), 0) or 0)
            ne.dy = int(e.get(_afd('y0o='), 0) or 0)
            new_list.append(ne)
        with self._lock:
            self._events = new_list
            self._event_count = len(new_list)

            self._rel_agg_dx = 0
            self._rel_agg_dy = 0
            self._rel_agg_time_ms = 0
            self._last_rel_emit_ms = None
        self._sync_hot_cache_locked()


    def start_install_hooks(self) -> bool:
        



        with self._lock:
            if self._thread is not None:
                return True
            self._stop_evt.clear()
            self._events.clear()
            self._last_mouse_ts_ms = 0
            self._last_mouse_xy = None
            self._pressed_mods = 0
            self._pressed_keys.clear()
            self._pressed_buttons.clear()
            self._last_cursor_pos = None
            self._last_move_type = ""



            self._rel_agg_dx = 0
            self._rel_agg_dy = 0
            self._rel_agg_time_ms = 0
            self._last_rel_emit_ms = None
            self._state = _afd('zFzhhFVWSDQ=')
        self._thread = threading.Thread(
            target=self._thread_main, name=_afd('/Vb3hVNbQyH8UmDAWavug30+eqhgaw=='), daemon=True
        )
        self._thread.start()

        for _ in range(200):
            if self._hwnd:
                break
            time.sleep(0.02)
        return self._hwnd != 0

    def begin_capture(self):
        with self._lock:
            self._state = _afd('3Vb3hVNbTz3J')
            _started_perf_ns = time.perf_counter_ns()
            self._started_at_ms = _started_perf_ns // 1_000_000
            self._started_perf_ns = _started_perf_ns
            self._pause_offset_ms = 0






            self._last_known_elapsed_ns = None
        try:
            self._frame_ms_cache = int(_xa5ee())
        except Exception:
            self._frame_ms_cache = 16
        self._calibrate_cursor()
        self.state_changed.emit(_afd('3Vb3hVNbTz3J'))
        self.start_flush_timer()

    def pause(self):
        with self._lock:
            if self._state != _afd('3Vb3hVNbTz3J'):
                return
            self._state = _afd('31LhmURb')
            self._pause_evt.clear()
            now = int(time.perf_counter() * 1000)
            try:
                self._pause_offset_ms += (now - self._started_at_ms)
            except Exception:
                pass
        self.state_changed.emit(_afd('31LhmURb'))
        self.stop_flush_timer()
        self._flush_events()

    def resume(self):
        with self._lock:
            if self._state != _afd('31LhmURb'):
                return
            self._state = _afd('3Vb3hVNbTz3J')
            self._started_at_ms = int(time.perf_counter() * 1000)
            self._pause_evt.set()
        self.state_changed.emit(_afd('3Vb3hVNbTz3J'))
        self.start_flush_timer()

    def stop(self):
        with self._lock:
            if self._state == _afd('xlf4jw=='):
                return
            self._state = _afd('3Ef7mlFaQg==')
        self.stop_flush_timer()




        try:
            self._flush_rel_agg()
        except Exception:
            pass
        self._flush_events()
        self.state_changed.emit(_afd('3Ef7mlFaQg=='))
        if self._thread is not None:
            try:
                self._stop_evt.set()
                self._post_thread_quit()
                self._thread.join(timeout=2.0)
            except Exception:
                pass
            self._thread = None



        self._close_unpaired_modifiers()
        try:
            self._pressed_keys.clear()
            self._pressed_buttons.clear()
        except Exception:
            pass
        with self._lock:
            self._state = _afd('xlf4jw==')
        self.state_changed.emit(_afd('xlf4jw=='))

    def set_suppress_self(self, flag: bool):
        





        self._suppress_self = bool(flag)
        if flag:
            self._suppress_until_ms = time.perf_counter() * 1000.0 + 200.0

    def start_flush_timer(self):
        if self._flush_timer is not None:
            try:
                if self._flush_timer.isActive():
                    return
            except Exception:
                pass
        try:
            from PySide6.QtCore import QTimer
        except Exception:
            return
        try:
            t = QTimer(self)
            t.setInterval(100)
            t.timeout.connect(self._flush_events)
            t.start()
            self._flush_timer = t
        except Exception:
            self._flush_timer = None

    def stop_flush_timer(self):
        t = self._flush_timer
        if t is None:
            return
        try:
            t.stop()
        except Exception:
            pass
        self._flush_timer = None

    def _flush_events(self):
        ring = self._hot_ring
        if ring is None:
            return
        try:
            cap = int(getattr(self, _afd('8FX4n1JXeTHPR3ThaLb6jw=='), 96) or 96)
        except Exception:
            cap = 96
        n = 0
        while n < cap:
            try:
                ev_obj = ring.popleft()
            except IndexError:
                break
            except Exception:
                break
            try:
                d = self._event_to_dict(ev_obj)
            except Exception:
                continue
            try:
                self.event_added.emit(d)
            except Exception:
                pass
            n += 1


    def _thread_main(self):
        try:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            self._hwnd = self._create_message_window()
            if not self._hwnd:
                return

            if not self._register_raw_input_devices(self._hwnd):
                self._destroy_message_window()
                self._hwnd = 0
                return

            self._calibrate_cursor()

            msg = MSG()
            while not self._stop_evt.is_set():
                ret = user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
                if ret:
                    got = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                    if got <= 0 or got == -1:
                        break
                    if msg.message == WM_INPUT:
                        self._on_raw_input(msg.lParam)
                    else:
                        user32.TranslateMessage(ctypes.byref(msg))
                        user32.DispatchMessageW(ctypes.byref(msg))
                else:
                    kernel32.Sleep(2)
        except Exception:
            import traceback
            traceback.print_exc()
        finally:
            self._unregister_raw_input_devices()
            self._destroy_message_window()
            self._hwnd = 0

    def _post_thread_quit(self):
        try:
            user32 = ctypes.windll.user32
            tid = 0
            if self._thread is not None:
                tid = int(self._thread.ident or 0)
            if tid > 0:
                user32.PostThreadMessageW(tid, WM_QUIT, 0, 0)
        except Exception:
            pass


    def _create_message_window(self) -> int:
        try:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            hInstance = kernel32.GetModuleHandleW(None)
            hwnd = user32.CreateWindowExW(
                0, _afd('/GfVvmh8'), _afd('/Vb3hVNbQyH8UmDAWavug344bA=='), 0,
                0, 0, 0, 0,
                ctypes.c_void_p(HWND_MESSAGE), 0, hInstance, 0
            )
            return int(hwnd or 0)
        except Exception:
            return 0

    def _destroy_message_window(self):
        hwnd = self._hwnd
        if not hwnd:
            return
        try:
            user32 = ctypes.windll.user32
            user32.DestroyWindow(ctypes.c_void_p(hwnd))
        except Exception:
            pass

    def _register_raw_input_devices(self, hwnd: int) -> bool:
        try:
            user32 = ctypes.windll.user32
            rid_list = (RAWINPUTDEVICE * 2)()
            rid_list[0].usUsagePage = 0x01
            rid_list[0].usUsage = 0x02
            rid_list[0].dwFlags = RIDEV_INPUTSINK
            rid_list[0].hwndTarget = ctypes.c_void_p(hwnd)
            rid_list[1].usUsagePage = 0x01
            rid_list[1].usUsage = 0x06
            rid_list[1].dwFlags = RIDEV_INPUTSINK
            rid_list[1].hwndTarget = ctypes.c_void_p(hwnd)
            ok = bool(user32.RegisterRawInputDevices(
                rid_list, 2, ctypes.sizeof(RAWINPUTDEVICE)
            ))
            if not ok:
                return False
            self._refresh_known_devices()
            return True
        except Exception:
            return False

    def _unregister_raw_input_devices(self):
        try:
            user32 = ctypes.windll.user32
            rid_list = (RAWINPUTDEVICE * 2)()
            rid_list[0].usUsagePage = 0x01
            rid_list[0].usUsage = 0x02
            rid_list[0].dwFlags = RIDEV_REMOVE
            rid_list[1].usUsagePage = 0x01
            rid_list[1].usUsage = 0x06
            rid_list[1].dwFlags = RIDEV_REMOVE
            user32.RegisterRawInputDevices(
                rid_list, 2, ctypes.sizeof(RAWINPUTDEVICE)
            )
        except Exception:
            pass

    def _refresh_known_devices(self):
        






        try:
            user32 = ctypes.windll.user32
            header_size = ctypes.sizeof(RAWINPUTDEVICELIST)
            size = ctypes.c_uint(0)

            user32.GetRawInputDeviceList(None, ctypes.byref(size), header_size)
            n_dev = int(size.value or 0)
            if n_dev <= 0:
                self._known_devices = set()
                return

            arr = (RAWINPUTDEVICELIST * n_dev)()

            n = user32.GetRawInputDeviceList(arr, ctypes.byref(size), header_size)
            if n < 0:
                self._known_devices = set()
                return
            devices = []
            for i in range(min(n, n_dev)):
                h = int(arr[i].hDevice or 0)
                if h:
                    devices.append(h)
            self._known_devices = set(devices)
        except Exception:
            self._known_devices = set()

    def _calibrate_cursor(self):
        try:
            user32 = ctypes.windll.user32
            pt = POINTAPI()
            if user32.GetCursorPos(ctypes.byref(pt)):
                self._raw_x = int(pt.x)
                self._raw_y = int(pt.y)

                self._last_cursor_pos = (int(pt.x), int(pt.y))
        except Exception:
            pass

    def _is_cursor_visible(self) -> bool:
        


















        try:
            ci = CURSORINFO()
            ci.cbSize = ctypes.sizeof(CURSORINFO)
            if ctypes.windll.user32.GetCursorInfo(ctypes.byref(ci)):
                return bool(ci.flags & 0x00000001)
        except Exception:
            pass
        return True

    def _on_raw_input(self, lparam):
        
        try:
            if self._state != _afd('3Vb3hVNbTz3J'):
                return
            now_ms = time.perf_counter() * 1000.0
            if self._suppress_self or now_ms < self._suppress_until_ms:
                return
            size = ctypes.c_uint(ctypes.sizeof(RAWINPUT))
            raw = RAWINPUT()
            ret = ctypes.windll.user32.GetRawInputData(
                ctypes.c_void_p(lparam),
                RID_INPUT,
                ctypes.byref(raw),
                ctypes.byref(size),
                ctypes.sizeof(RAWINPUTHEADER),
            )
            if ret == ctypes.c_uint(-1).value or ret == 0:
                return

            if self._known_devices:
                try:
                    hdev = int(raw.header.hDevice or 0)
                    if hdev and hdev not in self._known_devices:
                        return
                except Exception:
                    pass
            if raw.header.dwType == RIM_TYPEMOUSE:
                self._handle_raw_mouse(raw.data.mouse)
            elif raw.header.dwType == RIM_TYPEKEYBOARD:
                self._handle_raw_keyboard(raw.data.keyboard)
        except Exception:
            pass

    def _handle_raw_mouse(self, m):
        
















        if not (m.usFlags & MOUSE_MOVE_ABSOLUTE):
            dx = int(m.lLastX)
            dy = int(m.lLastY)
            if dx or dy:


                cursor_visible = self._is_cursor_visible()
                if not cursor_visible:


                    self._last_move_type = _afd('3Vb4i1VWUDY=')





                    self._handle_mouse_move_rel(dx, dy)
                else:

                    try:
                        user32 = ctypes.windll.user32
                        pt = POINTAPI()
                        cur_x = cur_y = None
                        if user32.GetCursorPos(ctypes.byref(pt)):
                            cur_x = int(pt.x)
                            cur_y = int(pt.y)
                            self._raw_x = cur_x
                            self._raw_y = cur_y
                            self._last_cursor_pos = (cur_x, cur_y)
                        if cur_x is None or cur_y is None:
                            return
                        self._last_move_type = _afd('zlHnhU1KUjY=')
                        self._handle_mouse_move(cur_x, cur_y)
                    except Exception:
                        pass

        flags = m.ulButtons & 0xFFFF
        hi = (m.ulButtons >> 16) & 0xFFFF








        if flags and not self._is_cursor_visible():
            try:
                user32 = ctypes.windll.user32
                pt = POINTAPI()
                if user32.GetCursorPos(ctypes.byref(pt)):
                    self._raw_x = int(pt.x)
                    self._raw_y = int(pt.y)
            except Exception:
                pass

        if flags & RI_MOUSE_LEFT_BUTTON_DOWN:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('w1byng=='), True)
        elif flags & RI_MOUSE_LEFT_BUTTON_UP:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('w1byng=='), False)
        elif flags & RI_MOUSE_RIGHT_BUTTON_DOWN:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('3VrzglU='), True)
        elif flags & RI_MOUSE_RIGHT_BUTTON_UP:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('3VrzglU='), False)
        elif flags & RI_MOUSE_MIDDLE_BUTTON_DOWN:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('wlrwjk1a'), True)
        elif flags & RI_MOUSE_MIDDLE_BUTTON_UP:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('wlrwjk1a'), False)
        elif flags & RI_MOUSE_BUTTON_4_DOWN:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('1wI='), True)
        elif flags & RI_MOUSE_BUTTON_4_UP:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('1wI='), False)
        elif flags & RI_MOUSE_BUTTON_5_DOWN:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('1wE='), True)
        elif flags & RI_MOUSE_BUTTON_5_UP:
            self._handle_mouse_button(self._raw_x, self._raw_y, _afd('1wE='), False)
        elif flags & RI_MOUSE_WHEEL:
            wd = ctypes.c_short(hi).value
            self._handle_mouse_wheel(self._raw_x, self._raw_y, wd)
        elif flags & RI_MOUSE_HWHEEL:
            wd = ctypes.c_short(hi).value
            self._handle_mouse_wheel(self._raw_x, self._raw_y, wd)

    def _handle_raw_keyboard(self, k):
        try:
            vk = int(k.VKey or 0)
            if vk == 0:
                return
            is_down = (k.Flags & RI_KEY_BREAK) == 0



            is_repeat = False
            if is_down:
                if vk in self._pressed_keys:
                    is_repeat = True
                else:
                    self._pressed_keys.add(vk)
            else:







                if vk not in self._pressed_keys:
                    rules = _x3214.get(vk)
                    if rules is not None:
                        for required_mod, _name in rules:
                            if self._pressed_mods & required_mod:
                                try:
                                    up_ms = self._now_rel_ms()
                                except Exception:
                                    up_ms = 0
                                synth = self._acquire_event()
                                synth.type = _afd('xFbttUVQUT0=')
                                synth.time_ms = max(0, up_ms - 60)
                                synth.vk = vk
                                synth.mods = self._pressed_mods
                                self._append_event_obj(synth)



                                self._pressed_keys.add(vk)
                                break


                self._pressed_keys.discard(vk)
            self._handle_keyboard(vk, is_down, is_repeat=is_repeat)
        except Exception:
            pass


    def _handle_mouse_move(self, x: int, y: int):
        if self._hot_scope == 1:
            rect = self._target_rect
            if rect is not None:
                l, t, r, b = rect
                if not (l <= x <= r and t <= y <= b):
                    return
        if self._hot_filter_move:
            return
        if self._hot_record_mode == 1:
            return
        rel_ms = self._now_rel_ms()
        interval_ms = self._hot_interval_ms
        if interval_ms > 0:
            last_xy = self._last_mouse_xy
            if last_xy is not None:
                if last_xy[0] == x and last_xy[1] == y:
                    return
                last_ts = self._last_mouse_ts_ms
                if (rel_ms - last_ts) < interval_ms:
                    self._last_mouse_xy = (x, y)
                    return
                ev = self._acquire_event()
                ev.type = _afd('wlzhmURgSzzYVg==')
                ev.time_ms = rel_ms
                ev.x = x
                ev.y = y
                ev.mods = self._pressed_mods
                self._last_mouse_ts_ms = rel_ms
                self._last_mouse_xy = (x, y)
                self._append_event_obj(ev)
                return
        last_xy = self._last_mouse_xy
        if last_xy is not None and last_xy[0] == x and last_xy[1] == y:

            return
        last_ts = self._last_mouse_ts_ms
        min_int = self._hot_min_interval_ms
        mods_now = self._pressed_mods













        if (min_int > 0 and last_xy is not None and last_ts >= 0 and rel_ms > last_ts):
            dt = rel_ms - last_ts
            if dt >= min_int:
                lx, ly = last_xy[0], last_xy[1]
                dx = x - lx
                dy = y - ly
                n_steps = int(dt // min_int)


                if n_steps >= 1 and max(abs(dx), abs(dy)) >= n_steps:

                    prev_x, prev_y = lx, ly
                    for step in range(1, n_steps + 1):
                        t = last_ts + step * min_int
                        if t >= rel_ms:
                            break

                        xi = lx + (dx * (t - last_ts)) // dt
                        yi = ly + (dy * (t - last_ts)) // dt

                        if xi == prev_x and yi == prev_y:
                            continue
                        prev_x, prev_y = xi, yi
                        ev = self._acquire_event()
                        ev.type = _afd('wlzhmURgSzzYVg==')
                        ev.time_ms = t
                        ev.x = xi
                        ev.y = yi
                        ev.mods = mods_now
                        self._append_event_obj(ev)
        ev = self._acquire_event()
        ev.type = _afd('wlzhmURgSzzYVg==')
        ev.time_ms = rel_ms
        ev.x = x
        ev.y = y
        ev.mods = mods_now
        self._last_mouse_ts_ms = rel_ms
        self._last_mouse_xy = (x, y)
        self._append_event_obj(ev)

    def _handle_mouse_move_rel(self, dx: int, dy: int):
        








































        if self._hot_record_mode == 1:
            return
        if dx == 0 and dy == 0:
            return
        rel_ms = self._now_rel_ms()






        ev = self._acquire_event()
        ev.type = _afd('wlzhmURgSzzYVkj7Urc=')
        ev.time_ms = rel_ms
        ev.x = int(self._raw_x)
        ev.y = int(self._raw_y)
        ev.dx = int(dx)
        ev.dy = int(dy)
        ev.mods = self._pressed_mods
        self._append_event_obj(ev)



        self._rel_agg_dx = 0
        self._rel_agg_dy = 0
        self._rel_agg_time_ms = 0
        try:
            self._last_rel_emit_ms = int(rel_ms)
        except Exception:
            self._last_rel_emit_ms = rel_ms

    def _emit_agg_rel(self, rel_ms: int):
        




        try:
            dx_total = int(self._rel_agg_dx)
            dy_total = int(self._rel_agg_dy)
        except Exception:
            dx_total = 0
            dy_total = 0
        if dx_total == 0 and dy_total == 0:
            self._rel_agg_dx = 0
            self._rel_agg_dy = 0
            self._rel_agg_time_ms = 0
            return
        try:
            ts = int(self._rel_agg_time_ms if int(self._rel_agg_time_ms) > 0 else int(rel_ms))
        except Exception:
            ts = int(rel_ms)
        ev = self._acquire_event()
        ev.type = _afd('wlzhmURgSzzYVkj7Urc=')
        ev.time_ms = ts
        ev.x = int(self._raw_x)
        ev.y = int(self._raw_y)
        ev.dx = dx_total
        ev.dy = dy_total
        self._append_event_obj(ev)
        self._rel_agg_dx = 0
        self._rel_agg_dy = 0
        self._rel_agg_time_ms = 0

    def _flush_rel_agg(self):
        










        try:
            rel_ms = self._now_rel_ms()
            self._emit_agg_rel(int(rel_ms))
            try:
                self._last_rel_emit_ms = int(rel_ms)
            except Exception:
                self._last_rel_emit_ms = rel_ms
        except Exception:
            self._rel_agg_dx = 0
            self._rel_agg_dy = 0
            self._rel_agg_time_ms = 0
        finally:
            self._rel_agg_dx = 0
            self._rel_agg_dy = 0
            self._rel_agg_time_ms = 0

    def _handle_mouse_button(self, x: int, y: int, button: str, is_down: bool):
        if self._hot_scope == 1:
            rect = self._target_rect
            if rect is not None:
                l, t, r, b = rect
                if not (l <= x <= r and t <= y <= b):
                    return
        if self._hot_record_mode == 1:
            return


        if is_down:
            if button in self._pressed_buttons:
                return
            self._pressed_buttons.add(button)
        else:
            self._pressed_buttons.discard(button)



            if not self._pressed_buttons:
                self._flush_rel_agg()
        ev = self._acquire_event()
        ev.type = _afd('wlzhmURgQjzZXQ==') if is_down else _afd('wlzhmURgUyM=')
        ev.time_ms = self._now_rel_ms()
        ev.x = x
        ev.y = y
        ev.button = button
        ev.mods = self._pressed_mods
        self._last_mouse_xy = (x, y)
        self._append_event_obj(ev)

    def _handle_mouse_wheel(self, x: int, y: int, delta: int):
        if self._hot_scope == 1:
            rect = self._target_rect
            if rect is not None:
                l, t, r, b = rect
                if not (l <= x <= r and t <= y <= b):
                    return
        if self._hot_record_mode == 1:
            return
        if not self._hot_record_wheel:
            return
        ev = self._acquire_event()
        ev.type = _afd('wlzhmURgUTvLVns=')
        ev.time_ms = self._now_rel_ms()
        ev.x = x
        ev.y = y
        ev.delta = delta
        ev.mods = self._pressed_mods
        self._append_event_obj(ev)
    def _handle_keyboard(self, vk: int, is_down: bool, is_repeat: bool = False):
        if self._hot_record_mode == 2:
            return
        if vk in (VK_SHIFT, VK_LSHIFT, VK_RSHIFT):
            if is_down:
                self._pressed_mods |= 0x1
            else:
                self._pressed_mods &= ~0x1
        elif vk in (VK_CONTROL, VK_LCONTROL, VK_RCONTROL):
            if is_down:
                self._pressed_mods |= 0x2
            else:
                self._pressed_mods &= ~0x2
        elif vk in (VK_MENU, VK_LMENU, VK_RMENU):
            if is_down:
                self._pressed_mods |= 0x4
            else:
                self._pressed_mods &= ~0x4
        elif vk in (VK_LWIN, VK_RWIN):
            if is_down:
                self._pressed_mods |= 0x8
            else:
                self._pressed_mods &= ~0x8

        if vk in _x996d and not self._hot_record_mod:
            return

        rel_ms = self._now_rel_ms()


        if is_repeat:
            return

        ev = self._acquire_event()
        ev.type = _afd('xFbttUVQUT0=') if is_down else _afd('xFbttVRP')
        ev.time_ms = rel_ms
        ev.vk = vk
        ev.mods = self._pressed_mods
        self._append_event_obj(ev)

    def _acquire_event(self) -> _afd('8GHxiU5NQhbYVnn9'):
        return _RecordEvent()

    def _event_to_dict(self, ev: _afd('8GHxiU5NQhbYVnn9')) -> Dict[str, Any]:
        return {
            _afd('20rkjw=='): ev.type, _afd('21r5j35SVQ=='): ev.time_ms,
            _afd('1w=='): ev.x, _afd('1g=='): ev.y, _afd('zUbgnk5R'): ev.button,
            _afd('2Vg='): ev.vk, _afd('y1b4nkA='): ev.delta, _afd('21bsng=='): ev.text,
            _afd('wlzwmQ=='): ev.mods,
            _afd('y0s='): ev.dx, _afd('y0o='): ev.dy,
        }

    def _append_event(self, ev: RecordEvent):
        ne = self._acquire_event()
        try:
            ne.type = str(getattr(ev, _afd('20rkjw=='), "") or "")
            ne.time_ms = int(getattr(ev, _afd('21r5j35SVQ=='), 0) or 0)
            ne.x = int(getattr(ev, _afd('1w=='), 0) or 0)
            ne.y = int(getattr(ev, _afd('1g=='), 0) or 0)
            ne.button = str(getattr(ev, _afd('zUbgnk5R'), "") or "")
            ne.vk = int(getattr(ev, _afd('2Vg='), 0) or 0)
            ne.delta = int(getattr(ev, _afd('y1b4nkA='), 0) or 0)
            ne.text = str(getattr(ev, _afd('21bsng=='), "") or "")
            ne.mods = int(getattr(ev, _afd('wlzwmQ=='), 0) or 0)
            ne.dx = int(getattr(ev, _afd('y0s='), 0) or 0)
            ne.dy = int(getattr(ev, _afd('y0o='), 0) or 0)
        except Exception:
            pass
        self._append_event_obj(ne)

    def _append_event_obj(self, ev: _afd('8GHxiU5NQhbYVnn9')):
        try:
            self._events.append(ev)
            self._event_count += 1
        except Exception:
            return
        try:
            self._hot_ring.append(ev)
        except Exception:
            try:
                self.event_added.emit(self._event_to_dict(ev))
            except Exception:
                pass

    def _in_target(self, x: int, y: int) -> bool:
        scope = self._config.get(_afd('3FD7mkQ='), _afd('SoIbD5iqw9YG1qYJ'))
        if scope != _afd('SIgFD4+lwfk51pgq'):
            return True
        if not self._target_rect:
            return True
        try:
            l, t, r, b = self._target_rect
        except Exception:
            return True
        return (l <= x <= r) and (t <= y <= b)

    def _now_rel_ms(self) -> int:
        start_ns = self._started_perf_ns
        if start_ns <= 0:
            return 0
        now_ns = time.perf_counter_ns()
        elapsed_ns = now_ns - start_ns















        _TSC_REGRESSION_THRESHOLD_NS = 1_000_000
        last = self._last_known_elapsed_ns
        if last is not None and elapsed_ns + _TSC_REGRESSION_THRESHOLD_NS < last:
            elapsed_ns = last
        self._last_known_elapsed_ns = elapsed_ns
        return elapsed_ns // 1_000_000 + self._pause_offset_ms

    def _now_to_record_ms(self, now_ms: int) -> int:
        if self._started_at_ms <= 0:
            return 0
        return int(now_ms - self._started_at_ms + self._pause_offset_ms)


    def _close_unpaired_modifiers(self):
        















        try:
            mods = int(self._pressed_mods or 0)
        except Exception:
            mods = 0
        if mods <= 0:
            return
        try:
            rel_ms = self._now_rel_ms()
        except Exception:
            rel_ms = 0




        remaining = mods
        for vk, bit in _xff3a:
            if remaining & bit:
                ev = self._acquire_event()
                ev.type = _afd('xFbttVRP')
                ev.time_ms = rel_ms
                ev.vk = int(vk)
                ev.mods = int(remaining & ~bit)
                self._append_event_obj(ev)
                remaining &= ~bit
                if remaining == 0:
                    break
        self._pressed_mods = 0





_xfb0f: Optional[RecorderEngine] = None
_x5e3d = threading.Lock()


def get_recorder_engine() -> RecorderEngine:
    global _xfb0f
    with _x5e3d:
        if _xfb0f is None:
            _xfb0f = RecorderEngine()
        return _xfb0f