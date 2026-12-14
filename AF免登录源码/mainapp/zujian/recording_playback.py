import base64 as _afb
_afk = b'\x8a\x8a\xd1\n\x9a}\x9ezG\xad\x80o\x01\xbc\xcf\xd5\xfc}\xeecJ\xd1ae'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv












import threading
import time
import weakref
from typing import List, Dict, Any, Optional

from PySide6.QtCore import QObject, Signal

from mainapp.zujian.lang_table import t as L

try:
    from mainapp.zujian.highres import highres_sleep_s as _highres_sleep_s
except Exception:
    _highres_sleep_s = None






_x7757 = weakref.WeakSet()


def _xd7b6() -> None:
    for p in list(_x7757):
        try:
            p.force_release_all_held()
        except Exception:
            pass


def _x5b86() -> None:
    global _x1429
    if _x1429:
        return
    _x1429 = True
    try:
        from mainapp.script_engine.input_safety import register_release_hook
        register_release_hook(_xd7b6)
    except Exception:
        pass


_x1429 = False















def _xc0f1(ms: int) -> bool:
    if not sys_platform_is_win():
        return False
    try:
        import ctypes
        winmm = ctypes.WinDLL(_afd('/eO/Z/c='), use_last_error=True)
        winmm.timeBeginPeriod.argtypes = [ctypes.c_uint]
        winmm.timeBeginPeriod.restype = ctypes.c_uint
        winmm.timeBeginPeriod(int(ms))
        return True
    except Exception:
        return False


def _xdbe1(ms: int) -> bool:
    if not sys_platform_is_win():
        return False
    try:
        import ctypes
        winmm = ctypes.WinDLL(_afd('/eO/Z/c='), use_last_error=True)
        winmm.timeEndPeriod.argtypes = [ctypes.c_uint]
        winmm.timeEndPeriod.restype = ctypes.c_uint
        winmm.timeEndPeriod(int(ms))
        return True
    except Exception:
        return False


def sys_platform_is_win() -> bool:
    import sys as _s
    return _s.platform.startswith(_afd('/eO/'))


def ctypes_windll_kernel32_GetTickCount64() -> int:
    



    if not sys_platform_is_win():
        try:
            return int(time.perf_counter() * 1000.0) & 0xFFFFFFFF
        except Exception:
            return 0
    try:
        import ctypes
        k = ctypes.windll.kernel32
        v = int(k.GetTickCount64())
        return v & 0xFFFFFFFF
    except Exception:
        try:
            return int(time.perf_counter() * 1000.0) & 0xFFFFFFFF
        except Exception:
            return 0













_x7b82 = 0.002


def _xd38b(seconds: float, stop_evt: threading.Event) -> bool:
    







    if _highres_sleep_s is not None:
        try:
            return bool(_highres_sleep_s(
                seconds,
                should_stop=(stop_evt.is_set if stop_evt is not None else None),
            ))
        except Exception:
            pass
    if seconds <= 0:
        return not stop_evt.is_set()
    deadline = time.perf_counter() + seconds
    while True:
        if stop_evt.is_set():
            return False
        now = time.perf_counter()
        remain = deadline - now
        if remain <= 0:
            return True
        if remain > _x7b82:


            time.sleep(min(0.02, remain - _x7b82))
            continue

        while time.perf_counter() < deadline:
            if stop_evt.is_set():
                return False
        return True


def _x705d(nanoseconds: int, stop_evt: threading.Event) -> bool:
    





    try:
        return _xd38b(float(nanoseconds) / 1_000_000_000.0, stop_evt)
    except Exception:
        if stop_evt is not None and stop_evt.is_set():
            return False
        return True





# 落后追赶上限: 单次最多把后续时间线提起 min(_x2b7e, 全长时间线 x _x4d19).
# 修复前是"落后多少就补多少" (start_perf_ns += lag), 卡顿越多后续被压得越短,
# 现场表现就是回放越跑越快.
_x2b7e = 50_000_000
_x4d19 = 0.01


def _x5fb1(events, interp_step_ms: int):
    




























    try:
        step = int(interp_step_ms or 0)
    except Exception:
        step = 0
    if step <= 0:

        try:
            return list(events)
        except Exception:
            return []
    if not events:
        return []
    n = len(events)
    out = []
    i = 0
    while i < n:
        ev = events[i]
        try:
            et = str(ev.get(_afd('/vOhbw=='), "") or "")
        except Exception:
            et = ""
        if et != _afd('5+Wkef8i8xUxyN8dZNA='):

            out.append(ev)
            i += 1
            continue

        j = i
        while j < n:
            try:
                ejt = str(events[j].get(_afd('/vOhbw=='), "") or "")
            except Exception:
                ejt = ""
            if ejt != _afd('5+Wkef8i8xUxyN8dZNA='):
                break
            j += 1


        k = i
        while k < j:
            cur = events[k]
            out.append(cur)
            if k + 1 < j:
                nxt = events[k + 1]
                try:
                    cur_t = int(cur.get(_afd('/uO8b8UQ7Q=='), 0) or 0)
                    nxt_t = int(nxt.get(_afd('/uO8b8UQ7Q=='), 0) or 0)
                    nxt_dx = int(nxt.get(_afd('7vI='), 0) or 0)
                    nxt_dy = int(nxt.get(_afd('7vM='), 0) or 0)
                except Exception:
                    cur_t = 0
                    nxt_t = 0
                    nxt_dx = 0
                    nxt_dy = 0
                gap = nxt_t - cur_t
                # 只有 gap 是 step 整数倍时才能无损补点: 补出的点落在
                # cur_t + s*step 上, 最后一个正好压在 nxt_t 上, 与原事件首尾相接.
                if gap >= 2 * step and (gap % step) == 0:
                    # 完整步数 = 本区间"应该"有几个补点. 位移按 1/完整步数 逐点给出,
                    # 除数必须是它: 这样最后一个补点拿到的累计位移 = nxt 的全部
                    # dx/dy. 若改用实际发出的点数当除数, 尾点只能还原到
                    # (nxt_dx // num_sub) * num_sub, 补点段位移会系统性偏短.
                    _x6f1e = gap // step
                    if _x6f1e < 1:
                        _x6f1e = 1
                    num_sub = _x6f1e
                    cum_dx = 0
                    cum_dy = 0
                    # 必须跑到 s == num_sub (含压在 nxt_t 上的那一个): 少发一个就会
                    # 丢掉区间尾部, 回放时间线比录制短 -> 现场"回放比录制快一些".
                    for s in range(1, num_sub + 1):
                        sub_t = cur_t + s * step





                        if sub_t > nxt_t:
                            break
                        try:
                            this_cum_dx = int(nxt_dx * s) // _x6f1e
                            this_cum_dy = int(nxt_dy * s) // _x6f1e
                        except Exception:
                            this_cum_dx = 0
                            this_cum_dy = 0
                        this_dx = this_cum_dx - cum_dx
                        this_dy = this_cum_dy - cum_dy
                        cum_dx = this_cum_dx
                        cum_dy = this_cum_dy

                        try:
                            new_ev = dict(cur)
                        except Exception:
                            new_ev = {_afd('/vOhbw=='): _afd('5+Wkef8i8xUxyN8dZNA=')}
                        new_ev[_afd('/vOhbw==')] = _afd('5+Wkef8i8xUxyN8dZNA=')
                        new_ev[_afd('/uO8b8UQ7Q==')] = sub_t
                        new_ev[_afd('7vI=')] = this_dx
                        new_ev[_afd('7vM=')] = this_dy


                        new_ev.pop(_afd('8g=='), None)
                        new_ev.pop(_afd('8w=='), None)
                        out.append(new_ev)




                    # 补点已完整覆盖 [cur_t, nxt_t] (含 nxt_t 那一刻的位移), 必须跳过
                    # 原事件, 否则它的 dx/dy 会被重复累加 -> 轨迹多转、位置超前.
                    # k+2<=j: 运行段最后一个事件永不跳过 (没有下一个事件来接),
                    # 否则整段末尾少一份位移、时间线同时变短.
                    if num_sub >= _x6f1e and k + 2 <= j:
                        k += 2
                        continue
            k += 1
        i = j
    return out





_x6807 = None
_xcf60 = None
_xcb35 = None
_x6c32 = None
_x037d = None
_x0bd3 = None
_x07a8 = None


def _x63dc():
    
    global _x6807, _xcf60, _xcb35, _x6c32
    global _x037d
    global _x0bd3, _x07a8
    if _x6807 is not None:
        return





    try:
        from mainapp.worker.shibiecesi.mouse_test import (
            _send_mouse_move_foreground_inject as mm,
            _send_mouse_relative_foreground_inject as mmr,
            _send_mouse_button_foreground_inject as mb,
            _send_mouse_wheel_foreground_inject as mw,
        )
        _x6807 = mm
        _xcf60 = mmr
        _xcb35 = mb
        _x6c32 = mw
    except Exception:
        try:
            from mainapp.worker.shibiecesi.mouse_test import (
                _send_mouse_move_foreground as mm,
                _send_mouse_relative_foreground as mmr,
                _send_mouse_button_foreground as mb,
                _send_mouse_wheel_foreground_inject as mw,
            )
            _x6807 = mm
            _xcf60 = mmr
            _xcb35 = mb
            _x6c32 = mw
        except Exception:
            _x6807 = lambda *a, **k: False
            _xcf60 = lambda *a, **k: False
            _xcb35 = lambda *a, **k: False
            _x6c32 = lambda *a, **k: False
    try:
        from mainapp.worker.shibiecesi.keyboard_test import (
            _send_key_foreground_inject as ks,
        )
        _x037d = ks
    except Exception:
        try:
            from mainapp.worker.shibiecesi.keyboard_test import (
                _send_key_foreground as ks,
            )
            _x037d = ks
        except Exception:
            _x037d = lambda *a, **k: False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        _x07a8 = lambda: int(user32.GetForegroundWindow() or 0)
    except Exception:
        _x07a8 = lambda: 0
    try:
        import ctypes
        user32 = ctypes.windll.user32
        SW_RESTORE = 9
        def _act(hwnd):
            try:
                if int(hwnd or 0) <= 0:
                    return False
                if not user32.IsWindow(hwnd):
                    return False
                user32.ShowWindow(hwnd, SW_RESTORE)
                user32.SetForegroundWindow(hwnd)
                return True
            except Exception:
                return False
        _x0bd3 = _act
    except Exception:
        _x0bd3 = lambda *a, **k: False













class _x0ffe:
    














    @staticmethod
    def merge(events):
        if not events:
            return events
        try:
            merged = []
            pending_move = None
            for ev in events:
                if not isinstance(ev, dict):
                    if pending_move is not None:
                        merged.append(pending_move)
                        pending_move = None
                    merged.append(ev)
                    continue
                t = str(ev.get(_afd('/vOhbw=='), "") or "")
                if t == _afd('5+Wkef8i8xUxyA=='):
                    if pending_move is None:
                        pending_move = dict(ev)
                    else:
                        pending_move[_afd('8g==')] = ev.get(_afd('8g=='), pending_move.get(_afd('8g==')))
                        pending_move[_afd('8w==')] = ev.get(_afd('8w=='), pending_move.get(_afd('8w==')))
                        pending_move[_afd('/uO8b8UQ7Q==')] = ev.get(_afd('/uO8b8UQ7Q=='), pending_move.get(_afd('/uO8b8UQ7Q==')))
                else:
                    if pending_move is not None:
                        merged.append(pending_move)
                        pending_move = None
                    merged.append(ev)
            if pending_move is not None:
                merged.append(pending_move)
            return merged
        except Exception:
            return events


class _x575b(QObject):
    started = Signal(int)
    progress = Signal(int, int)
    finished = Signal(str)
    error = Signal(str)


class RecordingPlayback(QObject):
    

    started = Signal(int)
    progress = Signal(int, int)
    finished = Signal(str)
    error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = _x575b()
        self._worker.started.connect(self.started)
        self._worker.progress.connect(self.progress)
        self._worker.finished.connect(self.finished)
        self._worker.error.connect(self.error)
        self._thread: Optional[threading.Thread] = None
        self._stop_evt = threading.Event()
        self._speed = 1.0
        self._loops = 1
        self._events: List[Dict[str, Any]] = []
        self._total = 0
        self._running = False
        self._suppress_engine = None

        self._inject_mode = _afd('bBN/4xrnd+7pRDzP')



        self._mod_pressed_state = 0



        self._held_plain_vks: set = set()

        try:
            _x7757.add(self)
            _x5b86()
        except Exception:
            pass




        self._mouse_down_state = 0





        self._rel_x = 0
        self._rel_y = 0





        self._interp_step_ms: int = 0











        self._mi_time_counter: int = 0
        self._send_fail_count: int = 0
        self._last_rel_send_ns: int = 0
        self._rel_min_interval_ns: int = 1_000_000
        self._rel_pending_dx: int = 0
        self._rel_pending_dy: int = 0

    def is_running(self) -> bool:
        return self._running

    def stop(self):
        self._stop_evt.set()

    def set_interpolation_hz(self, hz: int):
        









        try:
            v = int(hz or 0)
        except Exception:
            v = 0

        self._interp_explicitly_set = True
        if v < 0:
            v = 0
        if v == 0:
            self._interp_step_ms = 0
            return

        try:
            step_ms = int(round(1000.0 / float(v)))
        except Exception:
            step_ms = 0
        if step_ms < 1:
            step_ms = 1
        if step_ms > 1000:
            step_ms = 1000
        self._interp_step_ms = step_ms

    def get_interpolation_hz(self) -> int:
        
        try:
            step = int(self._interp_step_ms or 0)
        except Exception:
            step = 0
        if step <= 0:
            return 0
        try:
            return int(round(1000.0 / float(step)))
        except Exception:
            return 0

    def _auto_set_interpolation_hz(self):
        





        if getattr(self, _afd('1eO/fv8P7iUi1fADaN+moZAEsRAvpQ=='), False):
            return

        try:
            from mainapp.zujian.hardware_detect import get_cached_hardware_info
            info = get_cached_hardware_info()
            if info is not None and info.is_valid():
                mhz = int(getattr(info, _afd('5+Wkef8i9gA='), 0) or 0)
                if mhz >= 100:
                    self.set_interpolation_hz(mhz)
                    return
        except Exception:
            pass

        self.set_interpolation_hz(1000)

    def play(self, events: List[Dict[str, Any]], loops: int = 1, speed: float = 1.0,
             target_hwnd: int = 0, suppress_engine=None, inject_mode: str = _afd('bBN/4xrnd+7pRDzP')) -> bool:
        









        if self._running:
            return False
        try:
            events = [e for e in (events or []) if isinstance(e, dict)]
        except Exception:
            events = []
        if not events:
            self._worker.finished.emit(_afd('7+ehfuM='))
            return False
        try:
            self._events = list(events)
        except Exception:
            self._events = []
        try:
            self._loops = max(1, min(int(loops or 1), 999))
        except Exception:
            self._loops = 1
        try:
            self._speed = max(0.05, min(float(speed or 1.0), 8.0))
        except Exception:
            self._speed = 1.0
        self._target_hwnd = int(target_hwnd or 0)
        self._suppress_engine = suppress_engine
        try:
            self._inject_mode = str(inject_mode or _afd('bBN/4xrnd+7pRDzP')).strip() or _afd('bBN/4xrnd+7pRDzP')
        except Exception:
            self._inject_mode = _afd('bBN/4xrnd+7pRDzP')

        self._mod_pressed_state = 0

        self._mouse_down_state = 0
        self._rel_x = 0
        self._rel_y = 0
        self._send_fail_count = 0
        self._last_rel_send_ns = 0
        self._rel_pending_dx = 0
        self._rel_pending_dy = 0




        if not getattr(self, _afd('1eO/fv8P7iUm2PQAXt+gu5oUiRY4tAU='), False):
            self._auto_set_interpolation_hz()
            self._interp_auto_configured = True
        try:
            interp_step_ms = int(getattr(self, _afd('1eO/fv8P7iU02eUfXtG8'), 0) or 0)
        except Exception:
            interp_step_ms = 0
        self._rel_min_interval_ns = max(1_000_000, interp_step_ms * 1_000_000)
        try:
            wall_time = int(time.perf_counter() * 1000.0) & 0xFFFFFFFF
            if self._mi_time_counter == 0:
                self._mi_time_counter = wall_time
        except Exception:
            if self._mi_time_counter == 0:
                self._mi_time_counter = 1
        self._stop_evt.clear()
        self._total = len(self._events) * self._loops
        self._running = True

        self._thread = threading.Thread(
            target=self._thread_main, name=_afd('2O+yZegZ9xQg/ewOeN6utpc='), daemon=True
        )
        self._thread.start()
        return True


    def _thread_main(self):
        reason = _afd('6eW8evYY6h8j')





        _period_active = False
        try:
            _x63dc()
            self._worker.started.emit(self._total)

            try:
                _period_active = bool(_xc0f1(1))
            except Exception:
                _period_active = False

            if self._target_hwnd > 0 and _x0bd3 is not None:
                try:
                    _x0bd3(self._target_hwnd)
                except Exception:
                    pass

                if not _xd38b(0.3, self._stop_evt):
                    reason = _afd('+f6+euoY+g==')
                    return self._emit_finished(reason)

            if self._suppress_engine is not None:
                try:
                    self._suppress_engine.set_suppress_self(True)
                except Exception:
                    pass
            try:

                if not _xd38b(0.1, self._stop_evt):
                    reason = _afd('+f6+euoY+g==')
                    return self._emit_finished(reason)



















                play_events = self._events


                play_events = _x5fb1(
                    play_events,
                    int(getattr(self, _afd('1eO/fv8P7iU02eUfXtG8'), 0) or 0),
                )



                n_events = len(play_events)
                target_offsets_ns = [0] * n_events
                if n_events > 0:
                    speed = float(self._speed or 1.0)
                    inv_speed = 1.0 / speed if speed > 0 else 1.0





                    try:
                        last_t_ms = int(play_events[0].get(_afd('/uO8b8UQ7Q=='), 0) or 0)
                    except Exception:
                        last_t_ms = 0
                    cum_offset_ns = 0
                    for j in range(n_events):
                        try:
                            t_ms = int(play_events[j].get(_afd('/uO8b8UQ7Q=='), 0) or 0)
                        except Exception:
                            t_ms = 0


                        if t_ms < last_t_ms:
                            t_ms = last_t_ms
                        dt_ms = t_ms - last_t_ms
                        last_t_ms = t_ms
                        cum_offset_ns += int(round(dt_ms * 1_000_000.0 * inv_speed))
                        target_offsets_ns[j] = cum_offset_ns
                idx = 0



                last_prog_ns = 0
                for loop_i in range(self._loops):
                    if self._stop_evt.is_set():
                        reason = _afd('+f6+euoY+g==')
                        break



                    start_perf_ns = time.perf_counter_ns()
                    # 本轮允许追赶的总量: 单次卡顿不再无限压缩后续时间线.
                    _x3e07 = min(int(_x2b7e), int(int(target_offsets_ns[n_events - 1]) * _x4d19))
                    if _x3e07 < 2_000_000:
                        _x3e07 = 2_000_000
                    for i in range(n_events):
                        if self._stop_evt.is_set():
                            reason = _afd('+f6+euoY+g==')
                            break
                        ev = play_events[i]
                        target_ns = start_perf_ns + target_offsets_ns[i]
                        remain_ns = target_ns - time.perf_counter_ns()
                        if remain_ns > 0:
                            if not _x705d(remain_ns, self._stop_evt):
                                reason = _afd('+f6+euoY+g==')
                                break
                        elif str(ev.get(_afd('/vOhbw=='), "") or "") == _afd('5+Wkef8i8xUxyN8dZNA='):
                            lag_ns = -remain_ns
                            if lag_ns > 2_000_000:
                                # 超过上限的部分不再追赶, 而是把基准整体后移,
                                # 保住后续每个事件的真实间隔 (不被压缩).
                                if lag_ns > _x3e07:
                                    start_perf_ns += lag_ns - _x3e07
                                    lag_ns = _x3e07
                                start_perf_ns += lag_ns
                        try:
                            self._replay_one(ev)
                        except Exception as e:
                            self._worker.error.emit(L(_afd('7ua2VegY/SUi2+UBdeOqp44SnA==')).format(i=i, e=e))
                        idx += 1

                        try:
                            _now_ns = time.perf_counter_ns()
                            if (_now_ns - last_prog_ns) >= 50_000_000 or i == n_events - 1:
                                last_prog_ns = _now_ns
                                self._worker.progress.emit(idx, self._total)
                        except Exception:
                            pass
                    if reason == _afd('+f6+euoY+g=='):
                        break
                    pending_dx = int(getattr(self, _afd('1fi0ZsUN+xQjxO4IXti3'), 0) or 0)
                    pending_dy = int(getattr(self, _afd('1fi0ZsUN+xQjxO4IXti2'), 0) or 0)
                    if pending_dx or pending_dy:
                        self._replay_one({
                            _afd('/vOhbw=='): _afd('5+Wkef8i8xUxyN8dZNA='),
                            _afd('7vI='): 0,
                            _afd('7vM='): 0,
                        })
                        if int(getattr(self, _afd('1fi0ZsUN+xQjxO4IXti3'), 0) or 0) or int(getattr(self, _afd('1fi0ZsUN+xQjxO4IXti2'), 0) or 0):
                            reason = _afd('7/ijZeg=')
                            break
            finally:
                if self._suppress_engine is not None:
                    try:
                        self._suppress_engine.set_suppress_self(False)
                    except Exception:
                        pass


                if _period_active:
                    try:
                        _xdbe1(1)
                    except Exception:
                        pass
                    _period_active = False
        except Exception as e:
            reason = _afd('7/ijZeg=')
            try:
                self._worker.error.emit(str(e))
            except Exception:
                pass
        finally:

            if _period_active:
                try:
                    _xdbe1(1)
                except Exception:
                    pass
                _period_active = False


            try:
                self.force_release_all_held()
            except Exception:
                pass
            self._rel_pending_dx = 0
            self._rel_pending_dy = 0
            self._running = False
            self._emit_finished(reason)

    def _emit_finished(self, reason: str):
        try:
            self._worker.finished.emit(reason)
        except Exception:
            pass




    _BTN_BIT = {
        _afd('5u+3fg=='):   1 << 0,
        _afd('+OO2Yu4='):  1 << 1,
        _afd('5+O1bvYY'): 1 << 2,
        _afd('8rs='):     1 << 3,
        _afd('8rg='):     1 << 4,
    }

    def _next_mi_time(self) -> int:
        








        try:
            self._mi_time_counter = (self._mi_time_counter + 1) & 0xFFFFFFFF
        except Exception:

            try:
                self._mi_time_counter = int(time.perf_counter() * 1000.0) & 0xFFFFFFFF
            except Exception:
                self._mi_time_counter = 1
        return self._mi_time_counter

    @classmethod
    def _mouse_state_to_ic_state(cls, state: int) -> int:
        



        if not state:
            return 0
        try:
            from mainapp.worker.shibiecesi.interception_driver import _BTN_NAME_TO_IC_BIT
        except Exception:
            return 0
        bs = 0
        for btn_name, bit in cls._BTN_BIT.items():
            if state & bit:
                bs |= int(_BTN_NAME_TO_IC_BIT.get(btn_name, 0) or 0)
        return int(bs)

    def _replay_one(self, ev: Dict[str, Any]):
        t = str(ev.get(_afd('/vOhbw=='), ""))
        mode = getattr(self, _afd('1eO/YP8e6iUqwuQK'), "") or ""
        if t == _afd('5+Wkef8i8xUxyA=='):
            x = int(ev.get(_afd('8g=='), 0))
            y = int(ev.get(_afd('8w=='), 0))
            state = int(getattr(self, _afd('1ee+f+kYwR4o2u4wcsiuoZk='), 0) or 0)
            ic_state = self._mouse_state_to_ic_state(state)



            tv = self._next_mi_time()













            try:
                self._rel_x = int(ev.get(_afd('8g=='), 0) or 0)
                self._rel_y = int(ev.get(_afd('8w=='), 0) or 0)
            except Exception:
                pass
            if _x6807 is not None:
                try:
                    _x6807(x, y, mode, tv, ic_state)
                except TypeError:
                    try:
                        _x6807(x, y, mode)
                    except TypeError:
                        try:
                            _x6807(x, y)
                        except Exception:
                            pass
            return
        if t == _afd('5+Wkef8i8xUxyN8dZNA='):





















            dx = int(ev.get(_afd('7vI='), 0)) + int(getattr(self, _afd('1fi0ZsUN+xQjxO4IXti3'), 0) or 0)
            dy = int(ev.get(_afd('7vM='), 0)) + int(getattr(self, _afd('1fi0ZsUN+xQjxO4IXti2'), 0) or 0)
            self._rel_pending_dx = 0
            self._rel_pending_dy = 0
            if dx == 0 and dy == 0:
                return
            state = int(getattr(self, _afd('1ee+f+kYwR4o2u4wcsiuoZk='), 0) or 0)
            ic_state = self._mouse_state_to_ic_state(state)





            if _xcf60 is not None:
                sent = False
                for attempt in range(3):
                    tv = self._next_mi_time()
                    try:
                        sent = bool(_xcf60(int(dx), int(dy), mode, tv, ic_state))
                    except TypeError:
                        try:
                            sent = bool(_xcf60(int(dx), int(dy), mode))
                        except TypeError:
                            try:
                                sent = bool(_xcf60(int(dx), int(dy)))
                            except Exception:
                                sent = False
                    if sent:
                        self._last_rel_send_ns = time.perf_counter_ns()
                        break
                    self._send_fail_count = int(getattr(self, _afd('1fm0ZP4i+Bsuwd8MbsmhoQ=='), 0) or 0) + 1
                    if attempt < 2 and not _x705d(1_000_000, self._stop_evt):
                        self._rel_pending_dx += int(dx)
                        self._rel_pending_dy += int(dy)
                        return
                if not sent:
                    self._rel_pending_dx += int(dx)
                    self._rel_pending_dy += int(dy)
                    try:
                        self._worker.error.emit(
                            L(_afd('7ua2VegY/SU1yOwwbNO5sKMNiw0uuA8C')).format(dx=dx, dy=dy, mode=mode)
                        )
                    except Exception:
                        pass
                    return

            try:
                self._rel_x = int(getattr(self, _afd('1fi0ZsUF'), 0) or 0) + int(dx or 0)
                self._rel_y = int(getattr(self, _afd('1fi0ZsUE'), 0) or 0) + int(dy or 0)
            except Exception:
                pass
            return
        if t == _afd('5+Wkef8i+hUwww==') or t == _afd('5+Wkef8i6wo='):
            button = str(ev.get(_afd('6P+lfvUT'), _afd('5u+3fg==')))
            is_down = (t == _afd('5+Wkef8i+hUwww=='))













            try:
                evt_x = int(ev.get(_afd('8g=='), 0) or 0)
                evt_y = int(ev.get(_afd('8w=='), 0) or 0)
            except Exception:
                evt_x = 0
                evt_y = 0
            btn_info = self._BTN_BIT.get(button)
            if btn_info is not None:
                bit = int(btn_info)
                cur = int(getattr(self, _afd('1ee+f+kYwR4o2u4wcsiuoZk='), 0) or 0)
                if is_down:








                    if _x6807 is not None and cur == 0 and (evt_x or evt_y):



                        tv_init = self._next_mi_time()

                        pre_state = cur
                        ic_state_pre = self._mouse_state_to_ic_state(pre_state)
                        try:
                            _x6807(int(evt_x), int(evt_y), mode, tv_init, ic_state_pre)
                        except TypeError:
                            try:
                                _x6807(int(evt_x), int(evt_y), mode)
                            except TypeError:
                                try:
                                    _x6807(int(evt_x), int(evt_y))
                                except Exception:
                                    pass
                    cur |= bit

                    try:
                        self._rel_x = int(ev.get(_afd('8g=='), 0) or 0)
                        self._rel_y = int(ev.get(_afd('8w=='), 0) or 0)
                    except Exception:
                        self._rel_x = 0
                        self._rel_y = 0
                else:
                    cur &= ~bit

                    if cur == 0:
                        self._rel_x = 0
                        self._rel_y = 0
                self._mouse_down_state = cur
            if _xcb35 is not None:
                try:
                    _xcb35(button, is_down, mode)
                except TypeError:
                    try:
                        _xcb35(button, is_down)
                    except Exception:
                        pass
            return
        if t == _afd('5+Wkef8i6RIiyOw='):
            delta = int(ev.get(_afd('7u+9fvs='), 0))
            if _x6c32 is not None:
                try:
                    _x6c32(delta, mode)
                except TypeError:
                    try:
                        _x6c32(delta, "")
                    except Exception:
                        pass
            return
        if t == _afd('4e+oVf4S6RQ=') or t == _afd('4e+oVe8N'):
            vk = int(ev.get(_afd('/OE='), 0))
            is_down = (t == _afd('4e+oVf4S6RQ='))
            if vk <= 0:
                return
            mods = int(ev.get(_afd('5+W1eQ=='), 0) or 0)
            if is_down:

                self._ensure_modifiers_down(mods)

                if vk not in (0x10, 0xA0, 0xA1, 0x11, 0xA2, 0xA3,
                              0x12, 0xA4, 0xA5, 0x5B, 0x5C):
                    try:
                        self._held_plain_vks.add(int(vk))
                    except Exception:
                        pass
            if _x037d is not None:
                try:
                    _x037d(vk, is_down, mode)
                except TypeError:
                    try:
                        _x037d(vk, is_down)
                    except Exception:
                        pass
            if not is_down:
                try:
                    self._held_plain_vks.discard(int(vk))
                except Exception:
                    pass
                self._release_modifiers_after(mods, vk)
            return


    def _ensure_modifiers_down(self, mods: int):




        state = int(getattr(self, _afd('1ee+bsUN7B803uULXs+7tIgY'), 0) or 0)
        mode = getattr(self, _afd('1eO/YP8e6iUqwuQK'), "") or ""
        if (mods & 0x1) and not (state & 0x1):
            if _x037d is not None:
                try:
                    _x037d(0x10, True, mode)
                except TypeError:
                    try:
                        _x037d(0x10, True)
                    except Exception:
                        pass
            state |= 0x1
        if (mods & 0x2) and not (state & 0x2):
            if _x037d is not None:
                try:
                    _x037d(0x11, True, mode)
                except TypeError:
                    try:
                        _x037d(0x11, True)
                    except Exception:
                        pass
            state |= 0x2
        if (mods & 0x4) and not (state & 0x4):
            if _x037d is not None:
                try:
                    _x037d(0x12, True, mode)
                except TypeError:
                    try:
                        _x037d(0x12, True)
                    except Exception:
                        pass
            state |= 0x4

        self._mod_pressed_state = state

    def _release_modifiers_after(self, mods: int, vk: int):


        state = int(getattr(self, _afd('1ee+bsUN7B803uULXs+7tIgY'), 0) or 0)
        mode = getattr(self, _afd('1eO/YP8e6iUqwuQK'), "") or ""
        if vk in (0x10, 0xA0, 0xA1):
            if _x037d is not None:
                try:
                    _x037d(0x10, False, mode)
                except TypeError:
                    try:
                        _x037d(0x10, False)
                    except Exception:
                        pass
            state &= ~0x1
        if vk in (0x11, 0xA2, 0xA3):
            if _x037d is not None:
                try:
                    _x037d(0x11, False, mode)
                except TypeError:
                    try:
                        _x037d(0x11, False)
                    except Exception:
                        pass
            state &= ~0x2
        if vk in (0x12, 0xA4, 0xA5):
            if _x037d is not None:
                try:
                    _x037d(0x12, False, mode)
                except TypeError:
                    try:
                        _x037d(0x12, False)
                    except Exception:
                        pass
            state &= ~0x4
        self._mod_pressed_state = state

    def force_release_all_modifiers(self):





        try:
            import ctypes
            KEYEVENTF_KEYUP = 0x0002
            for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C):
                try:
                    ctypes.windll.user32.keybd_event(int(vk), 0, int(KEYEVENTF_KEYUP), 0)
                except Exception:
                    pass
        except Exception:
            pass
        self._mod_pressed_state = 0

    def force_release_all_held(self):
        







        mode = getattr(self, _afd('1eO/YP8e6iUqwuQK'), "") or ""

        try:
            state = int(getattr(self, _afd('1ee+f+kYwR4o2u4wcsiuoZk='), 0) or 0)
        except Exception:
            state = 0
        if state and _xcb35 is not None:
            for btn_name, bit in self._BTN_BIT.items():
                if state & bit:
                    try:
                        _xcb35(btn_name, False, mode)
                    except TypeError:
                        try:
                            _xcb35(btn_name, False)
                        except Exception:
                            pass
                    except Exception:
                        pass
        try:
            self._mouse_down_state = 0
        except Exception:
            pass

        held = set(getattr(self, _afd('1eK0Zv4i7hYmxO4wd9e8'), None) or set())
        if held and _x037d is not None:
            for vk in sorted(held):
                try:
                    _x037d(int(vk), False, mode)
                except TypeError:
                    try:
                        _x037d(int(vk), False)
                    except Exception:
                        pass
                except Exception:
                    pass
        try:
            self._held_plain_vks.clear()
        except Exception:
            pass

        self.force_release_all_modifiers()
