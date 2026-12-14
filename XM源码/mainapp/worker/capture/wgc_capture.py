






















from __future__ import annotations
import base64 as _afb
_afk = b'\xfe\xbdu<\xa0\xde*\x8c\x9dk\xda\xd2B\x1e\xbc\xfe>](\xd3\xa27\xdc\xce'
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
from typing import Optional

from PySide6.QtCore import QRect
from PySide6.QtGui import QImage




_x0ff8 = ctypes.windll.user32
_x309a = ctypes.windll.gdi32

SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
BI_RGB = 0



PW_RENDERFULLCONTENT = 0x00000002






_x1fee: Optional[tuple[bool, str]] = None
_x4340 = threading.Lock()


def _x2c6f() -> tuple[bool, str]:
    if not sys.platform.startswith(_afd('idQb')):
        return False, _afd('FyDrHPe3ROjyHKnyp6cPG7Ht')
    if sys.getwindowsversion()[:2] < (10, 0):
        return False, _afd('FyH1HPe3RKysW/E=')
    if sys.getwindowsversion()[:3] < (10, 0, 18362):
        return False, _afd('FyH1HPe3RKysW/rjey6P3hY/XbrOU/z/xo5DDon1')



    try:
        import windows_capture
    except ImportError:
        return False, _afd('GCHf1ANbCvv0Bb69NW2RnV8tXKbQUvDujtQFHMmwWfj8B7byNXfSmlEqW/7BVqy6i88Q')
    try:
        import numpy
    except ImportError:
        return False, _afd('GCHf1ANbCuLoBqqr')
    return True, ""


def is_wgc_available() -> bool:
    
    global _x1fee
    if _x1fee is not None:
        try:
            return bool(_x1fee[0])
        except Exception:
            pass
    with _x4340:
        if _x1fee is None:
            try:
                _x1fee = _x2c6f()
            except Exception:
                _x1fee = (False, _afd('GDPX2hVVzygsg253'))
    try:
        return bool(_x1fee[0])
    except Exception:
        return False





class _WgcStream:
    




    def __init__(self, hwnd: int):
        self._hwnd = int(hwnd)
        self._lock = threading.Lock()
        self._frame_event = threading.Event()
        self._frame_buffer = None
        self._frame_width = 0
        self._frame_height = 0
        self._capture = None
        self._started = False
        self._stopped = False
        self._ready_event = threading.Event()
        self._ready_event.set()
        self._start_ts = 0.0
        self._frame_count = 0
        self._last_error: Optional[str] = None

    def start(self, timeout_s: float = 1.0) -> bool:
        
        try:
            from windows_capture import WindowsCapture, Frame
        except ImportError:
            self._last_error = _afd('idQbWM+pWdP+CqqmN2zZ3tjBgjsBsg==')
            return False
        hwnd = self._hwnd
        if hwnd <= 0 or not _xfc89(hwnd):
            self._last_error = _afd('lsobWIA4vSx7/lI=')
            return False

        self._frame_event.clear()
        self._ready_event.clear()
        self._stopped = False
        self._last_error = None

        stream_ref = self

        def on_frame_arrived(frame: Frame, capture_control):
            try:
                fb = frame.frame_buffer
                if fb is not None:
                    with stream_ref._lock:
                        stream_ref._frame_buffer = fb
                        stream_ref._frame_width = int(frame.width)
                        stream_ref._frame_height = int(frame.height)
                        stream_ref._frame_count += 1

                    try:
                        stream_ref._frame_event.set()
                    except Exception:
                        pass
            except Exception as e:
                stream_ref._last_error = f"on_frame: {e}"


        def on_closed():
            stream_ref._stopped = True
            stream_ref._ready_event.set()

        try:
            self._capture = WindowsCapture(
                cursor_capture=False,
                draw_border=False,
                secondary_window=False,
                minimum_update_interval=0,
                dirty_region=False,
                window_name=None,
                window_hwnd=hwnd,
            )
            self._capture.event(on_frame_arrived)
            self._capture.event(on_closed)
            self._start_ts = time.perf_counter()
            self._capture.start_free_threaded()
            self._started = True
        except Exception as e:
            self._last_error = f"start failed: {e}"
            self._started = False
            return False


        got = self._frame_event.wait(timeout=float(timeout_s))
        if not got:
            self._last_error = _afd('Fxvj2Rh5wjoYjU1k')
            return False

        with self._lock:
            if self._frame_buffer is not None:
                self._ready_event.set()
        return True

    def fetch_latest(self, max_age_s: float = 0.5) -> Optional[tuple[object, int, int]]:
        



        if not self._started or self._stopped:
            return None
        with self._lock:
            if self._frame_buffer is not None and self._frame_count > 0:


                return (self._frame_buffer, self._frame_width, self._frame_height)

        if not self._frame_event.wait(timeout=0.5):
            return None
        with self._lock:
            if self._frame_buffer is None:
                return None
            return (self._frame_buffer, self._frame_width, self._frame_height)

    def stop(self):
        try:
            if self._capture is not None:
                self._capture.stop()
        except Exception:
            pass
        self._stopped = True
        self._started = False




_xf433 = threading.Lock()
_xa474: dict[int, tuple[float, _afd('oeoSX/OqWOn8Bg==')]] = {}







_x4b96: dict = {}
_xaec4 = threading.Lock()
_x476b = 1.0



DWMWA_EXTENDED_FRAME_BOUNDS = 9


def _get_dwm_ef_rect(hwnd: int) -> Optional[tuple[int, int, int, int]]:
    
    try:
        dwmapi = ctypes.windll.dwmapi
        ef = wintypes.RECT()

        hr = int(dwmapi.DwmGetWindowAttribute(
            wintypes.HWND(int(hwnd)), DWMWA_EXTENDED_FRAME_BOUNDS,
            ctypes.byref(ef), ctypes.sizeof(ef)))
        if hr != 0:
            return None
        return (int(ef.left), int(ef.top), int(ef.right), int(ef.bottom))
    except Exception:
        return None


def _x8f9d(hwnd: int) -> Optional[tuple[int, int]]:
    
    try:
        user32 = ctypes.windll.user32
        try:
            user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
            user32.ClientToScreen.restype = wintypes.BOOL
        except Exception:
            pass
        pt = wintypes.POINT(0, 0)
        if not bool(user32.ClientToScreen(wintypes.HWND(int(hwnd)), ctypes.byref(pt))):
            return None
        return (int(pt.x), int(pt.y))
    except Exception:
        return None


def _window_rect(hwnd: int) -> Optional[tuple[int, int, int, int]]:
    
    try:
        user32 = ctypes.windll.user32
        try:
            user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            user32.GetWindowRect.restype = wintypes.BOOL
        except Exception:
            pass
        wr = wintypes.RECT()
        if not bool(user32.GetWindowRect(wintypes.HWND(int(hwnd)), ctypes.byref(wr))):
            return None
        return (int(wr.left), int(wr.top), int(wr.right), int(wr.bottom))
    except Exception:
        return None


def _x2844(hwnd: int) -> Optional[tuple[int, int]]:
    
    try:
        user32 = ctypes.windll.user32
        try:
            user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            user32.GetClientRect.restype = wintypes.BOOL
        except Exception:
            pass
        cr = wintypes.RECT()
        if not bool(user32.GetClientRect(wintypes.HWND(int(hwnd)), ctypes.byref(cr))):
            return None
        w = int(cr.right) - int(cr.left)
        h = int(cr.bottom) - int(cr.top)
        if w <= 0 or h <= 0:
            return None
        return (w, h)
    except Exception:
        return None


def _x34c5(hwnd: int) -> Optional[tuple[int, int]]:
    







    import time as _t
    hwnd = int(hwnd or 0)
    if hwnd <= 0:
        return None
    now = _t.perf_counter()
    with _xaec4:
        hit = _x4b96.get(hwnd)
        if hit is not None and (now - float(hit[2])) < _x476b:
            return (int(hit[0]), int(hit[1]))
    cs = _x8f9d(hwnd)
    if cs is None:
        return None
    origin = None
    ef = _get_dwm_ef_rect(hwnd)
    if ef is not None:
        origin = (int(ef[0]), int(ef[1]))
    if origin is None:
        wr = _window_rect(hwnd)
        if wr is not None:
            origin = (int(wr[0]), int(wr[1]))
    if origin is None:
        return None
    off = (int(cs[0]) - int(origin[0]), int(cs[1]) - int(origin[1]))
    with _xaec4:
        _x4b96[hwnd] = (int(off[0]), int(off[1]), float(now))
    return off


def client_offset_for_window_image(hwnd: int, img_w: int, img_h: int) -> tuple[int, int]:
    









    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return (0, 0)
    try:
        iw, ih = int(img_w or 0), int(img_h or 0)
    except Exception:
        iw, ih = 0, 0
    tol = 2
    cs = _x8f9d(hwnd)
    if cs is None:
        return (0, 0)
    ef = _get_dwm_ef_rect(hwnd)
    if ef is not None and iw > 0 and ih > 0:
        efw, efh = int(ef[2]) - int(ef[0]), int(ef[3]) - int(ef[1])
        if abs(iw - efw) <= tol and abs(ih - efh) <= tol:
            return (int(cs[0]) - int(ef[0]), int(cs[1]) - int(ef[1]))
    cr = _x2844(hwnd)
    if cr is not None and iw > 0 and ih > 0:
        if abs(iw - int(cr[0])) <= tol and abs(ih - int(cr[1])) <= tol:
            return (0, 0)
    wr = _window_rect(hwnd)
    if wr is not None and iw > 0 and ih > 0:
        ww, wh = int(wr[2]) - int(wr[0]), int(wr[3]) - int(wr[1])
        if abs(iw - ww) <= tol and abs(ih - wh) <= tol:
            return (int(cs[0]) - int(wr[0]), int(cs[1]) - int(wr[1]))

    off = _x34c5(hwnd)
    if off is not None:
        return (int(off[0]), int(off[1]))
    return (0, 0)


def crop_client_region_from_full(hwnd: int, full_img, x: int, y: int, w: int, h: int):
    





    if full_img is None:
        return None
    try:
        if full_img.isNull():
            return None
    except Exception:
        pass
    try:
        iw, ih = int(full_img.width()), int(full_img.height())
    except Exception:
        return None
    if iw <= 0 or ih <= 0:
        return None
    off = client_offset_for_window_image(hwnd, iw, ih)
    fx = int(x) + int(off[0])
    fy = int(y) + int(off[1])
    fw = int(w)
    fh = int(h)
    fx = max(0, min(iw, fx))
    fy = max(0, min(ih, fy))
    fw = max(0, min(iw - fx, fw))
    fh = max(0, min(ih - fy, fh))
    if fw <= 0 or fh <= 0:
        return None
    try:
        return full_img.copy(fx, fy, fw, fh)
    except Exception:
        return None


def invalidate_window_geometry_cache(hwnd: int) -> None:
    

    try:
        with _xaec4:
            _x4b96.pop(int(hwnd), None)
    except Exception:
        pass


def _x680d(hwnd: int, max_idle_s: float = 300.0) -> Optional[_afd('oeoSX/OqWOn8Bg==')]:
    


    import time as _t
    hwnd = int(hwnd or 0)
    if hwnd <= 0:
        return None
    now = _t.perf_counter()
    with _xf433:

        for k in list(_xa474.keys()):
            ts, st = _xa474[k]
            if (now - ts) > max_idle_s or st._stopped:
                try:
                    st.stop()
                except Exception:
                    pass
                del _xa474[k]

        if hwnd in _xa474:
            ts, st = _xa474[hwnd]
            if not st._stopped:
                _xa474[hwnd] = (now, st)
                return st
            else:
                del _xa474[hwnd]

    st = _WgcStream(hwnd)
    ok = st.start(timeout_s=1.0)
    if not ok:
        return None
    with _xf433:
        _xa474[hwnd] = (now, st)
    return st


def _prewarm_stream_async(hwnd: int) -> None:
    




    import time as _t
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return
    with _xf433:

        if hwnd in _xa474:
            ts, st = _xa474[hwnd]
            if not st._stopped:
                return
    def _do():
        try:
            _x680d(int(hwnd))
        except Exception:
            pass
    try:
        threading.Thread(target=_do, daemon=True).start()
    except Exception:
        pass


def shutdown_wgc() -> None:
    shutdown_wgc_streams()


def shutdown_wgc_streams() -> None:
    
    with _xf433:
        for k, (_, st) in list(_xa474.items()):
            try:
                st.stop()
            except Exception:
                pass
        _xa474.clear()


def ensure_stream_ready(hwnd: int, timeout_s: float = 1.5) -> bool:
    











    import time as _t
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return False

    try:
        with _xf433:
            entry = _xa474.get(int(hwnd), None)
        if entry is not None:
            ts, st = entry
            try:
                if (not st._stopped) and st._started:
                    return True
            except Exception:
                pass
    except Exception:
        pass

    try:
        st = _WgcStream(int(hwnd))
        ok = st.start(timeout_s=float(timeout_s))
    except Exception:
        return False
    if not ok:
        return False
    try:
        import time as _tt
        with _xf433:
            _xa474[int(hwnd)] = (_tt.perf_counter(), st)
    except Exception:
        pass
    return True


def _xa89f() -> int:
    with _xf433:
        return len(_xa474)


class _x2419:
    


    def __init__(self, hwnd: int):
        self._hwnd = int(hwnd)
        self._capture = None

    def capture_once(self, timeout_s: float = 2.0) -> Optional[tuple[object, int, int]]:
        try:
            from windows_capture import WindowsCapture, Frame, CaptureControl
        except ImportError:
            return None
        hwnd = self._hwnd
        if hwnd <= 0 or not _xfc89(hwnd):
            return None

        frame_holder: list = []
        closed_holder: list = []

        def on_frame_arrived(frame: Frame, capture_control: CaptureControl):
            try:
                fb = frame.frame_buffer
                if fb is not None:
                    frame_holder.append((fb, int(frame.width), int(frame.height)))
            except Exception:
                pass
            try:
                capture_control.stop()
            except Exception:
                pass

        def on_closed():
            closed_holder.append(True)

        try:
            capture = WindowsCapture(
                cursor_capture=False,
                draw_border=False,
                secondary_window=False,
                minimum_update_interval=0,
                dirty_region=False,
                window_name=None,
                window_hwnd=hwnd,
            )
            capture.event(on_frame_arrived)
            capture.event(on_closed)
            capture.start_free_threaded()
        except Exception:
            return None

        deadline = time.perf_counter() + float(timeout_s)
        while time.perf_counter() < deadline:
            if frame_holder:
                break
            if closed_holder and not frame_holder:
                return None
            time.sleep(0.005)

        if not frame_holder:
            try:
                capture.stop()
            except Exception:
                pass
            return None

        try:
            capture.stop()
        except Exception:
            pass

        return frame_holder[0]





def _xfc89(hwnd: int) -> bool:
    try:
        if not _x0ff8.IsWindow(wintypes.HWND(int(hwnd))):
            return False
        if not _x0ff8.IsWindowVisible(wintypes.HWND(int(hwnd))):
            return False
        return True
    except Exception:
        return False







_x4fc1: dict = {}
_xb2ef = threading.Lock()


def _xa049(buf, w: int, h: int, region: Optional[QRect] = None) -> Optional[QImage]:
    





    if buf is None or w <= 0 or h <= 0:
        return None
    try:

        if region is None:
            try:
                bid = id(buf)
            except Exception:
                bid = 0
            with _xb2ef:
                hit = _x4fc1.get(bid)
            if hit is not None:
                try:
                    if hit[0] is buf and hit[1] == w and hit[2] == h:
                        return hit[3]
                except Exception:
                    pass
        try:
            import numpy as np
            arr = np.asarray(buf)


            if region is not None:
                try:
                    rx, ry, rw, rh = int(region.x()), int(region.y()), int(region.width()), int(region.height())
                except Exception:
                    return None
                if rw <= 0 or rh <= 0:
                    return None
                rx = max(0, min(int(w), rx))
                ry = max(0, min(int(h), ry))
                rw = max(0, min(int(w) - rx, rw))
                rh = max(0, min(int(h) - ry, rh))
                if rw <= 0 or rh <= 0:
                    return None

                if arr.ndim == 3 and arr.shape[2] == 4:
                    arr_view = arr[ry:ry + rh, rx:rx + rw, :]
                    data = np.ascontiguousarray(arr_view).tobytes()
                else:

                    stride = int(arr.strides[0]) if arr.strides else (w * 4)
                    bpl = stride
                    arr2d = arr.reshape((h, bpl)) if arr.size >= h * bpl else arr
                    arr_view = arr2d[ry:ry + rh, rx * 4:rx * 4 + rw * 4]
                    data = np.ascontiguousarray(arr_view).tobytes()
                if len(data) < rw * rh * 4:
                    return None
                return QImage(data, int(rw), int(rh), int(rw) * 4, QImage.Format_ARGB32).copy()

            if arr.ndim == 3 and arr.shape[2] == 4:
                if not arr.flags[_afd('veI2c+6KY8vIJI+B')]:
                    arr = np.ascontiguousarray(arr)
                data = arr.tobytes()
            else:
                data = bytes(arr)
            if len(data) < w * h * 4:
                return None
            img = QImage(data, w, h, w * 4, QImage.Format_ARGB32).copy()
            with _xb2ef:
                try:
                    if len(_x4fc1) >= 4:

                        for k in list(_x4fc1.keys()):
                            try:
                                _x4fc1.pop(k, None)
                                break
                            except Exception:
                                pass
                    _x4fc1[int(id(buf))] = (buf, int(w), int(h), img)
                except Exception:
                    pass
            return img
        except ImportError:

            try:
                data = bytes(buf)
            except Exception:
                return None
            if region is not None:
                try:
                    rx, ry, rw, rh = int(region.x()), int(region.y()), int(region.width()), int(region.height())
                except Exception:
                    return None
                if rw <= 0 or rh <= 0 or rx < 0 or ry < 0 or rx + rw > w or ry + rh > h:
                    return None

                bpl = w * 4
                out = bytearray(rw * rh * 4)
                for row in range(rh):
                    src_off = (ry + row) * bpl + rx * 4
                    dst_off = row * rw * 4
                    out[dst_off:dst_off + rw * 4] = data[src_off:src_off + rw * 4]
                return QImage(bytes(out), int(rw), int(rh), int(rw) * 4, QImage.Format_ARGB32).copy()
            if len(data) < w * h * 4:
                return None
            return QImage(data, w, h, w * 4, QImage.Format_ARGB32).copy()
    except Exception:
        return None





def _xf85e(hdc_mem: int, hbmp: int, w: int, h: int) -> Optional[QImage]:
    try:
        gdi32 = _x309a

        class _BIH(ctypes.Structure):
            _fields_ = [
                (_afd('nNQmVdq7'), wintypes.DWORD), (_afd('nNQiVcSqQg=='), wintypes.LONG), (_afd('nNQ9Wcm5Qvg='), wintypes.LONG),
                (_afd('nNQlUMGwT/8='), wintypes.WORD), (_afd('nNQ3VdSdRfnzHw=='), wintypes.WORD),
                (_afd('nNQ2U82uWOnuGLO9LA=='), wintypes.DWORD), (_afd('nNQmVdq7Y+H8DL8='), wintypes.DWORD),
                (_afd('nNQtbMWyWdz4GZe3NnvO'), wintypes.LONG), (_afd('nNQsbMWyWdz4GZe3NnvO'), wintypes.LONG),
                (_afd('nNQ2UNKLWen5'), wintypes.DWORD), (_afd('nNQ2UNKXR/zyGa6zLGo='), wintypes.DWORD),
            ]
        bmi = _BIH()
        bmi.biSize = ctypes.sizeof(bmi)
        bmi.biWidth = w
        bmi.biHeight = -h
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = BI_RGB
        buf = ctypes.create_string_buffer(w * h * 4)
        if not gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS):
            return None
        return QImage(buf, w, h, QImage.Format_ARGB32).copy()
    except Exception:
        return None


def _x9c1e(hdc_mem: int, w: int, h: int) -> bool:
    try:
        gdi32 = _x309a
        gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
        gdi32.GetPixel.restype = wintypes.COLORREF
        grid = 5
        xs = [0] if w <= 1 else [int((w - 1) * i / (grid - 1)) for i in range(grid)]
        ys = [0] if h <= 1 else [int((h - 1) * i / (grid - 1)) for i in range(grid)]
        dark = 0
        total = 0
        for xx in xs:
            for yy in ys:
                total += 1
                try:
                    c = int(gdi32.GetPixel(wintypes.HDC(int(hdc_mem)), int(xx), int(yy)))
                except Exception:
                    c = -1
                if c in (-1, 0xFFFFFFFF):
                    dark += 1
                    continue
                r = c & 0xFF
                g = (c >> 8) & 0xFF
                b = (c >> 16) & 0xFF
                if (r < 10) and (g < 10) and (b < 10):
                    dark += 1
        return total > 0 and (float(dark) / float(total)) >= 0.95
    except Exception:
        return True


def _capture_via_gdi_window(hwnd: int) -> Optional[QImage]:
    hwnd = int(hwnd or 0)
    if hwnd <= 0:
        return None
    try:
        user32 = _x0ff8
        gdi32 = _x309a

        wr = wintypes.RECT()
        if not bool(user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(wr))):
            return None
        w = int(wr.right - wr.left)
        h = int(wr.bottom - wr.top)
        if w <= 0 or h <= 0:
            return None

        cr = wintypes.RECT()
        if not bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(cr))):
            return None
        try:
            user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
            user32.ClientToScreen.restype = wintypes.BOOL
        except Exception:
            pass
        try:
            user32.GetWindowDC.argtypes = [wintypes.HWND]
            user32.GetWindowDC.restype = wintypes.HDC
        except Exception:
            pass
        try:
            user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
            user32.ReleaseDC.restype = ctypes.c_int
        except Exception:
            pass
        pt = wintypes.POINT(0, 0)
        if not bool(user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(pt))):
            return None
        off_x = int(pt.x) - int(wr.left)
        off_y = int(pt.y) - int(wr.top)
        if off_x < 0:
            off_x = 0
        if off_y < 0:
            off_y = 0

        hdc_src = int(user32.GetWindowDC(wintypes.HWND(hwnd)) or 0)
        if not hdc_src:
            return None
        try:
            hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_src)) or 0)
            if not hdc_mem:
                return None
            try:
                hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_src), w, h) or 0)
                if not hbmp:
                    return None
                try:
                    hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)









                    cw = int(cr.right - cr.left)
                    ch = int(cr.bottom - cr.top)
                    if cw <= 0 or ch <= 0:
                        return None
                    bit_ok = bool(gdi32.BitBlt(wintypes.HDC(hdc_mem), int(off_x), int(off_y), cw, ch,
                                               wintypes.HDC(hdc_src), int(off_x), int(off_y), SRCCOPY))
                    if bit_ok and not _x9c1e(hdc_mem, w, h):
                        return _xf85e(hdc_mem, hbmp, w, h)





                    try:
                        pw_ok = bool(user32.PrintWindow(wintypes.HWND(hwnd),
                                                        wintypes.HDC(hdc_mem),
                                                        PW_RENDERFULLCONTENT))
                    except Exception:
                        pw_ok = False
                    if not pw_ok:
                        return None
                    if _x9c1e(hdc_mem, w, h):
                        return None
                    return _xf85e(hdc_mem, hbmp, w, h)
                finally:
                    if hbmp_old:
                        gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                    gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
            finally:
                gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        finally:
            user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
    except Exception:
        return None
    return None


def _x3f15(hwnd: int, region: QRect) -> Optional[QImage]:
    






    full = _capture_via_gdi_window(hwnd)
    if full is None or full.isNull():
        return None
    try:
        try:
            rx, ry, rw, rh = int(region.x()), int(region.y()), int(region.width()), int(region.height())
        except Exception:
            return None


        dx, dy = 0, 0
        ef = _get_dwm_ef_rect(hwnd)
        wr = _window_rect(hwnd)
        if ef is not None and wr is not None:
            dx = int(ef[0]) - int(wr[0])
            dy = int(ef[1]) - int(wr[1])
        rx = rx + dx
        ry = ry + dy
        if rw <= 0 or rh <= 0:
            return None
        rx = max(0, min(int(full.width()), rx))
        ry = max(0, min(int(full.height()), ry))
        rw = max(0, min(int(full.width()) - rx, rw))
        rh = max(0, min(int(full.height()) - ry, rh))
        if rw <= 0 or rh <= 0:
            return None
        from PySide6.QtCore import QRect as _QR
        return full.copy(_QR(rx, ry, rw, rh))
    except Exception:
        return None





def _x93c8(buf, w: int, h: int) -> bool:
    






    try:
        import numpy as np
        arr = np.asarray(buf)
        if arr.ndim != 3 or arr.shape[2] < 4:
            return False
        hh = int(arr.shape[0])
        ww = int(arr.shape[1])
        if hh <= 0 or ww <= 0:
            return False
        pts = [(int(ww * fx), int(hh * fy)) for fx in (0.1, 0.5, 0.9) for fy in (0.1, 0.5, 0.9)]
        first = None
        for x, y in pts:
            if x >= ww or y >= hh:
                continue
            try:
                px = tuple(int(v) for v in arr[y, x][:3])
            except Exception:
                continue
            if first is None:
                first = px
            elif px != first:
                return False
        return first is not None
    except Exception:
        return False






def capture_window(hwnd: int, region: Optional[QRect] = None) -> Optional[QImage]:
    














    hwnd = int(hwnd or 0)
    if hwnd <= 0:
        return None

    if is_wgc_available():

        try:
            stream = _x680d(hwnd)
            if stream is not None:
                r = stream.fetch_latest()
                if r is not None:
                    buf, w, h = r
                    if not _x93c8(buf, w, h):
                        img = _xa049(buf, w, h, region=region)
                        if img is not None and not img.isNull():
                            return img
        except Exception:
            pass

        try:
            session = _x2419(hwnd)
            r = session.capture_once(timeout_s=2.0)
            if r is not None:
                buf, w, h = r
                if not _x93c8(buf, w, h):
                    img = _xa049(buf, w, h, region=region)
                    if img is not None and not img.isNull():
                        return img
        except Exception:
            pass


    if region is not None:
        return _x3f15(hwnd, region)
    return _capture_via_gdi_window(hwnd)


def capture_window_client(hwnd: int, region: Optional[QRect] = None) -> Optional[QImage]:
    
    if region is None:
        return capture_window(hwnd)


    try:
        off = _x34c5(hwnd)
    except Exception:
        off = None
    if off is None:
        return capture_window(hwnd)
    try:
        from PySide6.QtCore import QRect as _QRect
        rx, ry, rw, rh = int(region.x()), int(region.y()), int(region.width()), int(region.height())
    except Exception:
        return capture_window(hwnd)
    full = _QRect(int(rx) + int(off[0]), int(ry) + int(off[1]), int(rw), int(rh))
    return capture_window(hwnd, region=full)


def capture_client_region(hwnd: int, x: int, y: int, w: int, h: int) -> Optional[QImage]:
    






    if int(w) <= 0 or int(h) <= 0:
        return None
    try:
        from PySide6.QtCore import QRect as _QRect
        region = _QRect(int(x), int(y), int(w), int(h))
    except Exception:
        return None
    return capture_window_client(int(hwnd), region=region)


def capture_screen_region(rect: QRect) -> Optional[QImage]:
    
    if rect is None:
        return None
    try:
        r = rect.normalized()
    except Exception:
        r = QRect(rect)
    if r.isEmpty():
        return None
    x, y, w, h = int(r.x()), int(r.y()), int(r.width()), int(r.height())
    if w <= 0 or h <= 0:
        return None
    try:
        user32 = _x0ff8
        gdi32 = _x309a
        hdc_screen = int(user32.GetDC(0))
        if not hdc_screen:
            return None
        try:
            hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_screen)))
            if not hdc_mem:
                return None
            try:
                hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_screen), w, h))
                if not hbmp:
                    return None
                try:
                    hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)))
                    if not gdi32.BitBlt(wintypes.HDC(hdc_mem), 0, 0, w, h, wintypes.HDC(hdc_screen), x, y, SRCCOPY):
                        return None
                    return _xf85e(hdc_mem, hbmp, w, h)
                finally:
                    if hbmp_old:
                        gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                    gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
            finally:
                gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        finally:
            user32.ReleaseDC(0, wintypes.HDC(hdc_screen))
    except Exception:
        return None
    return None


def shutdown_wgc() -> None:
    
    return None
