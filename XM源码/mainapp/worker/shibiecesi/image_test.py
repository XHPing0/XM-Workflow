import base64 as _afb
_afk = b',\x8c\xeb\xa6\xfe(\x89EK\x1b\xc7va\xc2\xcd\xb7R\xb4K\x9e\xf3\x1e\x8d\xfd'
_afc = {}
# ---- 下拉框显示文本 -> 内部规范值 ------------------------------------------
# 多语言下 currentText() 拿到的是**本地化文案**(後台模式 / 后台模式 …), 测试窗口里
# 一堆 `rec_mode == '后台模式'` 的判断会全部落空 —— 现场表现就是"选了后台识别,
# 一按识别测试就把目标窗口前置/当前台识别"。这里统一换回规范值再参与判断。
_REC_MODES = ('前台模式', '后台模式')


def _canon_choice(display, candidates, default=""):
    text = str(display or "")
    if not text.strip():
        return str(default or "")
    try:
        from mainapp.zujian.lang_table import v_rev
        got = str(v_rev(text, list(candidates)) or "")
    except Exception:
        got = text
    if got in candidates:
        return got
    return got or str(default or "")

def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import math
import os
import re
import sys
import time
import ctypes
from ctypes import wintypes
from typing import List

from PySide6.QtCore import Qt, QTimer, QRect
from PySide6.QtGui import QColor, QFontMetrics, QGuiApplication, QImage, QPainter, QPalette, QPen, QPixmap, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from mainapp.zujian.hotkey_config import test_window_hotkey as _test_window_hotkey



def _xdb1a(sd):
    



    try:
        if sd is None:
            return
        try:
            rec_mode = _canon_choice(sd.rec_mode_combo.currentText(), _REC_MODES)
        except Exception:
            try:
                rec_mode = _canon_choice(sd.mode_combo.currentText(), _REC_MODES)
            except Exception:
                rec_mode = ""
        if rec_mode != _afd('yRxlQ3GYb+3q/nv5'):
            return
        from mainapp.zujian.window_binding import dialog_target_hwnd
        hwnd = dialog_target_hwnd(sd)
        if hwnd <= 0:
            return
        from mainapp.worker.capture import prewarm_stream_async
        prewarm_stream_async(int(hwnd))
    except Exception:
        pass


def _xeff1(widget):
    try:
        return str(widget.text() or "")
    except Exception:
        return ""


def _parse_rect(text: str):
    raw = str(text or "").strip()
    if not raw:
        return None
    raw = raw.replace(_afd('wzBn'), _afd('AA=='))
    parts = [p.strip() for p in raw.split(_afd('AA==')) if p.strip()]
    if len(parts) < 4:
        return None
    try:
        x = int(float(parts[0]))
        y = int(float(parts[1]))
        w = int(float(parts[2]))
        h = int(float(parts[3]))
    except Exception:
        return None
    if w <= 0 or h <= 0:
        return None
    return (x, y, w, h)


def _split_name_similarity(name: str):
    s = str(name or "").strip()
    if not s:
        return "", 100
    if _afd('AQ==') not in s:
        return s, 100
    base, tail = s.rsplit(_afd('AQ=='), 1)
    tail = tail.strip()
    if tail.isdigit():
        try:
            v = int(tail)
        except Exception:
            v = 0
        return base.strip(), max(0, min(100, v))
    return s, 100


try:
    class _BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            (_afd('TuW4z4RN'), wintypes.DWORD),
            (_afd('TuW8z5pc4Q=='), wintypes.LONG),
            (_afd('TuWjw5dP4TE='), wintypes.LONG),
            (_afd('TuW7yp9G7DY='), wintypes.WORD),
            (_afd('TuWpz4pr5jAlbw=='), wintypes.WORD),
            (_afd('TuWoyZNY+yA4aK4ZDw=='), wintypes.DWORD),
            (_afd('TuW4z4RNwCgqfKI='), wintypes.DWORD),
            (_afd('TuWz9ptE+hUuaYoTFae/'), wintypes.LONG),
            (_afd('TuWy9ptE+hUuaYoTFae/'), wintypes.LONG),
            (_afd('TuWoyox9+iAv'), wintypes.DWORD),
            (_afd('TuWoyoxh5DUkabMXD7Y='), wintypes.DWORD),
        ]
except Exception:
    _BITMAPINFOHEADER = None


def _grab_region_image(rect: QRect) -> QImage:
    
    rect = rect.normalized()
    if rect.isEmpty():
        return QImage()
    x, y, w, h = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
    if w <= 0 or h <= 0:
        return QImage()
    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        SRCCOPY = 0x00CC0020
        DIB_RGB_COLORS = 0
        hdc_screen = int(user32.GetDC(0) or 0)
        if not hdc_screen:
            return QImage()
        try:
            hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_screen)) or 0)
            if not hdc_mem:
                return QImage()
            try:
                hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_screen), w, h) or 0)
                if not hbmp:
                    return QImage()
                try:
                    hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)
                    if not gdi32.BitBlt(wintypes.HDC(hdc_mem), 0, 0, w, h, wintypes.HDC(hdc_screen), x, y, SRCCOPY):
                        return QImage()
                    class _BIH(ctypes.Structure):
                        _fields_ = [
                            (_afd('TuW4z4RN'), wintypes.DWORD), (_afd('TuW8z5pc4Q=='), wintypes.LONG), (_afd('TuWjw5dP4TE='), wintypes.LONG),
                            (_afd('TuW7yp9G7DY='), wintypes.WORD), (_afd('TuWpz4pr5jAlbw=='), wintypes.WORD),
                            (_afd('TuWoyZNY+yA4aK4ZDw=='), wintypes.DWORD), (_afd('TuW4z4RNwCgqfKI='), wintypes.DWORD),
                            (_afd('TuWz9ptE+hUuaYoTFae/'), wintypes.LONG), (_afd('TuWy9ptE+hUuaYoTFae/'), wintypes.LONG),
                            (_afd('TuWoyox9+iAv'), wintypes.DWORD), (_afd('TuWoyoxh5DUkabMXD7Y='), wintypes.DWORD),
                        ]
                    bmi = _BIH()
                    bmi.biSize = ctypes.sizeof(bmi)
                    bmi.biWidth = w
                    bmi.biHeight = -h
                    bmi.biPlanes = 1
                    bmi.biBitCount = 32
                    bmi.biCompression = 0
                    buf = ctypes.create_string_buffer(w * h * 4)
                    if not gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS):
                        return QImage()
                    return QImage(buf, w, h, QImage.Format_ARGB32).copy()
                finally:
                    if hbmp_old:
                        gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                    gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
            finally:
                gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        finally:
            user32.ReleaseDC(0, wintypes.HDC(hdc_screen))
    except Exception:
        return QImage()



def _get_client_rect_screen(hwnd: int) -> QRect | None:
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return None

    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        ok = bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect)))
        if not ok:
            return None
        w = int(rect.right - rect.left)
        h = int(rect.bottom - rect.top)
        if w <= 0 or h <= 0:
            return None
        p1 = wintypes.POINT(0, 0)
        p2 = wintypes.POINT(w, h)
        user32.MapWindowPoints(wintypes.HWND(hwnd), None, ctypes.byref(p1), 1)
        user32.MapWindowPoints(wintypes.HWND(hwnd), None, ctypes.byref(p2), 1)
        left = int(p1.x)
        top = int(p1.y)
        right = int(p2.x)
        bottom = int(p2.y)
        if right <= left or bottom <= top:
            return None
        return QRect(left, top, right - left, bottom - top)
    except Exception:
        return None


def _xa48b(hwnd: int):
    



    import time as _t
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None
    global _x6f96, _xf7c3, _xf398

    now_check = _t.perf_counter()
    try:
        if (_x6f96 is not None
                and int(_xf7c3) == hwnd
                and (now_check - float(_xf398)) < 0.1):
            return _x6f96
    except Exception:
        pass
    try:
        from mainapp.worker.capture import wgc_capture
        if not wgc_capture.is_wgc_available():
            return None
        img = wgc_capture.capture_window(hwnd)
    except Exception:
        img = None
    if img is None or img.isNull():
        try:
            _x6f96 = None
        except Exception:
            pass
        return None
    try:
        _x6f96 = img
        _xf7c3 = hwnd
        _xf398 = _t.perf_counter()
    except Exception:
        pass
    return img


_x6f96 = None
_xf7c3 = 0
_xf398 = 0.0




_x6b6b: dict = {}


def _client_to_window_offset(hwnd: int, img_w: int = 0, img_h: int = 0):
    







    try:
        from mainapp.worker.capture import wgc_capture
        off = wgc_capture.client_offset_for_window_image(
            int(hwnd), int(img_w or 0), int(img_h or 0))
        return (int(off[0]), int(off[1]))
    except Exception:
        return None


def _is_capture_full_window_image(hwnd: int, img_w: int, img_h: int) -> bool:
    









    try:
        hwnd_i = int(hwnd or 0)
        if hwnd_i <= 0 or int(img_w) <= 0 or int(img_h) <= 0:
            return True
        try:
            from mainapp.worker.capture import wgc_capture
            ef = wgc_capture._get_dwm_ef_rect(hwnd_i)
        except Exception:
            ef = None
        iw = int(img_w)
        ih = int(img_h)
        tol = 2
        if ef is not None:
            efw = int(ef[2]) - int(ef[0])
            efh = int(ef[3]) - int(ef[1])
            if efw > 0 and efh > 0 and (abs(iw - efw) <= tol) and (abs(ih - efh) <= tol):
                return True
        import ctypes as _ct
        from ctypes import wintypes as _wt
        user32 = _ct.windll.user32
        try:
            user32.GetClientRect.argtypes = [_wt.HWND, _ct.POINTER(_wt.RECT)]
            user32.GetClientRect.restype = _wt.BOOL
        except Exception:
            pass
        try:
            user32.GetWindowRect.argtypes = [_wt.HWND, _ct.POINTER(_wt.RECT)]
            user32.GetWindowRect.restype = _wt.BOOL
        except Exception:
            pass
        rc = _wt.RECT()
        rw = _wt.RECT()
        if not bool(user32.GetClientRect(_wt.HWND(hwnd_i), _ct.byref(rc))):
            return True
        if not bool(user32.GetWindowRect(_wt.HWND(hwnd_i), _ct.byref(rw))):
            return True
        cw = int(rc.right - rc.left)
        ch = int(rc.bottom - rc.top)
        ww = int(rw.right - rw.left)
        wh = int(rw.bottom - rw.top)
        if ww <= 0 or wh <= 0 or cw <= 0 or ch <= 0:
            return True
        match_window = (abs(iw - ww) <= tol) and (abs(ih - wh) <= tol)
        match_client = (abs(iw - cw) <= tol) and (abs(ih - ch) <= tol)
        if match_window and not match_client:
            return True
        if match_client and not match_window:
            return False
        if iw > cw + tol or ih > ch + tol:
            return True
        return False
    except Exception:
        return True


def _capture_window_client_image(hwnd: int) -> QImage | None:
    if not sys.platform.startswith(_afd('W+WF')):
        return None
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:
        return None

    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None


    try:
        img = _xa48b(hwnd)
        if img is not None and not img.isNull():
            return img
    except Exception:
        pass


    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    rect = wintypes.RECT()
    if not bool(user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect))):
        return None
    w = int(rect.right - rect.left)
    h = int(rect.bottom - rect.top)
    if w <= 0 or h <= 0:
        return None

    hdc_src = int(user32.GetDC(wintypes.HWND(hwnd)) or 0)
    if not hdc_src:
        return None

    hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_src)) or 0)
    if not hdc_mem:
        try:
            user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
        except Exception:
            pass
        return None

    hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_src), int(w), int(h)) or 0)
    if not hbmp:
        try:
            gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        except Exception:
            pass
        try:
            user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
        except Exception:
            pass
        return None

    hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)

    try:
        SRCCOPY = 0x00CC0020
        bit_ok = bool(gdi32.BitBlt(wintypes.HDC(hdc_mem), 0, 0, int(w), int(h), wintypes.HDC(hdc_src), 0, 0, SRCCOPY))
        mostly_black = True
        if bit_ok:
            try:
                gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
                gdi32.GetPixel.restype = wintypes.COLORREF
            except Exception:
                pass
            try:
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
                mostly_black = True if total <= 0 else (float(dark) / float(total)) >= 0.95
            except Exception:
                mostly_black = True

        if (not bit_ok) or mostly_black:
            try:
                user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), 3)
            except Exception:
                pass

        class _BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [
                (_afd('TuW4z4RN'), wintypes.DWORD),
                (_afd('TuW8z5pc4Q=='), wintypes.LONG),
                (_afd('TuWjw5dP4TE='), wintypes.LONG),
                (_afd('TuW7yp9G7DY='), wintypes.WORD),
                (_afd('TuWpz4pr5jAlbw=='), wintypes.WORD),
                (_afd('TuWoyZNY+yA4aK4ZDw=='), wintypes.DWORD),
                (_afd('TuW4z4RNwCgqfKI='), wintypes.DWORD),
                (_afd('TuWz9ptE+hUuaYoTFae/'), wintypes.LONG),
                (_afd('TuWy9ptE+hUuaYoTFae/'), wintypes.LONG),
                (_afd('TuWoyox9+iAv'), wintypes.DWORD),
                (_afd('TuWoyoxh5DUkabMXD7Y='), wintypes.DWORD),
            ]

        class _BITMAPINFO(ctypes.Structure):
            _fields_ = [(_afd('TuGC7ptJ7SA5'), _BITMAPINFOHEADER), (_afd('TuGC5ZFE5jc4'), wintypes.DWORD * 3)]

        BI_RGB = 0
        DIB_RGB_COLORS = 0
        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = int(w)
        bmi.bmiHeader.biHeight = int(-h)
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        bmi.bmiHeader.biSizeImage = 0

        buf = ctypes.create_string_buffer(int(w) * int(h) * 4)
        got = int(gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, int(h), buf, ctypes.byref(bmi), DIB_RGB_COLORS) or 0)
        if got <= 0:
            return None
        data = bytes(buf.raw)
        q = QImage(data, int(w), int(h), int(w) * 4, QImage.Format_ARGB32)
        return q.copy()
    finally:
        try:
            if hbmp_old:
                gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
        except Exception:
            pass
        try:
            if hbmp:
                gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
        except Exception:
            pass
        try:
            if hdc_mem:
                gdi32.DeleteDC(wintypes.HDC(hdc_mem))
        except Exception:
            pass
        try:
            if hdc_src:
                user32.ReleaseDC(wintypes.HWND(hwnd), wintypes.HDC(hdc_src))
        except Exception:
            pass


def _qimage_to_bgr(img: QImage):
    try:
        import numpy as np
    except Exception:
        return None
    try:
        import cv2
    except Exception:
        return None
    if img is None or img.isNull():
        return None
    q = img
    try:
        q = img.convertToFormat(QImage.Format_RGBA8888)
    except Exception:
        pass
    w = int(q.width())
    h = int(q.height())
    if w <= 0 or h <= 0:
        return None
    ptr = q.bits()
    if hasattr(ptr, _afd('X+mf1ZdS7A==')):
        try:
            ptr.setsize(q.sizeInBytes())
        except Exception:
            try:
                ptr.setsize(h * q.bytesPerLine())
            except Exception:
                pass
    arr = np.frombuffer(ptr, dtype=np.uint8)
    try:
        arr = arr.reshape((h, int(q.bytesPerLine() // 4), 4))
        arr = arr[:, :w, :]
    except Exception:
        return None
    try:
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
    except Exception:
        return None
    return bgr


def _x8042() -> int:
    try:
        from mainapp.zujian.hardware_detect import get_hardware_info
        return int(get_hardware_info().max_parallel_threads)
    except Exception:
        import os
        return min(max(int(os.cpu_count() or 1) - 2, 1), 8)


# 模板降采样图层缓存: (id(数组), 倍率, 目标宽, 目标高) -> (数组强引用, 图层)。
# 同一个模板在每一帧里都要重缩一次是纯浪费, 这里跨帧复用 (同样攥强引用防 id 复用)。
_x3f77: dict = {}


def _tpl_level(gray, div: int, tw: int, th: int):
    """模板的降采样图层 (金字塔粗筛那一层), 按对象缓存, 失败返回 None。"""
    if gray is None:
        return None
    try:
        import cv2
        key = (id(gray), int(div), int(tw), int(th))
        hit = _x3f77.get(key)
        if hit is not None and hit[0] is gray:
            return hit[1]
        out = cv2.resize(gray,
                         (max(4, int(tw) // int(div)), max(4, int(th) // int(div))),
                         interpolation=cv2.INTER_AREA)
        if len(_x3f77) > 512:
            _x3f77.clear()
        _x3f77[key] = (gray, out)
        return out
    except Exception:
        return None


# 连续重复帧的结果缓存: 帧+模板签名 -> 结论。只留最近 8 条 (每条都攥着模板数组的
# 强引用, 多了会白占内存)。
_x7d3a: dict = {}


def _frame_cache_put(key, result) -> None:
    if key is None or not isinstance(result, dict):
        return
    try:
        if len(_x7d3a) >= 8 and key not in _x7d3a:
            try:
                _x7d3a.pop(next(iter(_x7d3a)), None)
            except Exception:
                _x7d3a.clear()
        _x7d3a[key] = result
    except Exception:
        pass


# 模板灰度内容指纹缓存: id(数组) -> (数组强引用, 指纹)。
# 攥着强引用是为了让 id 不会被回收复用 (否则新数组可能撞上旧 id 拿到别人的指纹)。
_x9911: dict = {}


def _gray_digest(gray):
    """灰度图的**内容**指纹 (8 字节 blake2b); 算不出来返回 None。

    用途: 批量截图的模板经常整批一模一样 (连续帧), 内容相同则 matchTemplate 的
    分数必然逐位相同 —— 用指纹去重, 一张只算一次 (tools/image_match_check.py 里有
    量化)。指纹按数组对象缓存, 所以同一批模板每帧复用不会重复算哈希。
    """
    if gray is None:
        return None
    try:
        key = id(gray)
        hit = _x9911.get(key)
        if hit is not None and hit[0] is gray:
            return hit[1]
        import hashlib
        import numpy as _np
        buf = _np.ascontiguousarray(gray).tobytes()
        d = hashlib.blake2b(buf, digest_size=8).digest()
        if len(_x9911) > 512:
            _x9911.clear()
        _x9911[key] = (gray, d)
        return d
    except Exception:
        return None


def _xa8b6(score: float, threshold: float) -> bool:
    try:
        s = float(score)
        t = float(threshold)
    except Exception:
        return False
    try:
        thr_pct = int(round(float(t) * 100.0))
    except Exception:
        thr_pct = 0
    thr_pct = max(0, min(100, int(thr_pct)))
    try:
        score_pct = int(math.ceil(float(s) * 100.0))
    except Exception:
        score_pct = 0
    score_pct = max(0, min(100, int(score_pct)))
    return bool(score_pct >= thr_pct)














def _x143a(res, px: int, py: int, tw: int, th: int,
              sigma_floor: float = 0.05) -> float:
    






    try:
        import numpy as np
    except Exception:
        return 0.0
    try:
        h, w = res.shape[:2]
        if h <= 1 or w <= 1:
            return 0.0
        px = max(0, min(int(w) - 1, int(px)))
        py = max(0, min(int(h) - 1, int(py)))
        score = float(res[py, px])
        r_in = max(2, int(min(int(tw), int(th)) // 2))
        r_out = r_in + max(8, r_in * 2)
        y0 = max(0, py - r_out)
        y1 = min(int(h), py + r_out + 1)
        x0 = max(0, px - r_out)
        x1 = min(int(w), px + r_out + 1)
        sub = res[y0:y1, x0:x1]
        yy, xx = np.ogrid[:sub.shape[0], :sub.shape[1]]
        cy, cx = py - y0, px - x0
        d2 = (yy - cy) ** 2 + (xx - cx) ** 2
        vals = None
        for _try in range(16):
            ring = (d2 >= r_in * r_in) & (d2 <= r_out * r_out)
            vals = sub[ring]
            if int(vals.size) >= 8:
                break
            if r_in > 1:
                r_in -= 1
            else:

                ring = (d2 > 4) & (d2 <= r_out * r_out)
                vals = sub[ring]
                break
        if vals is None or int(vals.size) < 8:
            return 0.0
        mu = float(vals.mean())
        sigma = float(vals.std())
        return (score - mu) / max(float(sigma_floor), sigma)
    except Exception:
        return 0.0


def _xbea3(bgr, max_colors: int = 6, min_ratio: float = 0.02,
                          mask=None):
    





    try:
        import numpy as np
    except Exception:
        return []
    if bgr is None:
        return []
    try:
        h, w = bgr.shape[:2]
    except Exception:
        return []
    if h <= 0 or w <= 0:
        return []
    try:
        _sel = None
        if mask is not None:
            try:
                _m = (mask > 0).reshape(-1)
                if int(np.count_nonzero(_m)) >= 16:
                    _sel = _m
            except Exception:
                _sel = None
        flat = bgr.reshape(-1, 3).astype(np.int32)
        if _sel is not None:
            flat = flat[_sel]
        if int(flat.shape[0]) <= 0:
            return []
        q = flat // 8
        keys = (q[:, 0] << 10) | (q[:, 1] << 5) | q[:, 2]
        vals, counts = np.unique(keys, return_counts=True)
        total = float(flat.shape[0])
        order = np.argsort(-counts)
        colors = []
        for idx in order:
            if float(counts[idx]) / total < min_ratio:
                break
            k = int(vals[idx])
            colors.append(((k >> 10) * 8 + 4, ((k >> 5) & 31) * 8 + 4, (k & 31) * 8 + 4))
            if len(colors) >= max_colors:
                break
        if len(colors) < 2:
            return []
        sat_sum = 0.0
        for (b, g, r) in colors:
            sat_sum += abs(max(r, g, b) - min(r, g, b))
        if sat_sum / float(len(colors)) < 24:
            return []
        return colors
    except Exception:
        return []


def _x77ec(region_bgr, tpl_w: int, tpl_h: int, colors,
                           tol: int = 26, max_boxes: int = 24):
    




    try:
        import cv2
        import numpy as np
    except Exception:
        return []
    try:
        if region_bgr is None or not colors:
            return []
        rh, rw = region_bgr.shape[:2]
        if rh <= 0 or rw <= 0 or int(tpl_w) <= 0 or int(tpl_h) <= 0:
            return []


        _scale = 2 if (rh >= 700 or rw >= 900) else 1
        if _scale > 1:
            try:
                _sub = cv2.resize(
                    region_bgr,
                    (max(2, int(rw) // _scale), max(2, int(rh) // _scale)),
                    interpolation=cv2.INTER_AREA,
                )
            except Exception:
                _sub = region_bgr
                _scale = 1
        else:
            _sub = region_bgr
        _srh, _srw = _sub.shape[:2]
        mask = np.zeros((_srh, _srw), np.uint8)
        for (b, g, r) in colors:
            lo = np.array([max(0, int(b) - tol), max(0, int(g) - tol), max(0, int(r) - tol)],
                          dtype=np.uint8)
            hi = np.array([min(255, int(b) + tol), min(255, int(g) + tol), min(255, int(r) + tol)],
                          dtype=np.uint8)
            try:
                m = cv2.inRange(_sub, lo, hi)
                mask = cv2.bitwise_or(mask, m)
            except Exception:
                continue


        try:
            _tiny = cv2.resize(
                mask, (max(1, int(_srw) // 16), max(1, int(_srh) // 16)),
                interpolation=cv2.INTER_AREA)
            _cover = float(np.count_nonzero(_tiny > 60)) / float(max(1, _tiny.size))
        except Exception:
            _cover = 0.0
        if _cover > 0.35:
            return []
        k = max(3, min(9, min(int(tpl_w), int(tpl_h)) // (2 * _scale) * 2 + 1))
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.dilate(mask, kernel)
        _n, _labels, stats, _cent = cv2.connectedComponentsWithStats(mask)
        boxes = []
        min_area = max(4.0, float(tpl_w * tpl_h) * 0.3)
        max_area = float(tpl_w * tpl_h) * 8.0
        tpl_ar = float(tpl_w) / float(max(1, tpl_h))
        for i in range(1, int(_n)):
            x = int(stats[i, 0]) * _scale
            y = int(stats[i, 1]) * _scale
            w = int(stats[i, 2]) * _scale
            h = int(stats[i, 3]) * _scale
            area = float(stats[i, 4]) * float(_scale * _scale)
            if area < min_area or area > max_area:
                continue
            ar = float(w) / float(max(1, h))
            if ar > max(2.5, tpl_ar * 3.0) or ar < min(0.4, tpl_ar * 0.33):
                continue
            pad = max(4, int(min(tpl_w, tpl_h) / 2))
            x0 = max(0, x - pad)
            y0 = max(0, y - pad)
            x1 = min(int(rw), x + w + pad)
            y1 = min(int(rh), y + h + pad)
            boxes.append((x0, y0, x1 - x0, y1 - y0))
            if len(boxes) >= int(max_boxes):
                break
        boxes.sort(key=lambda b: int(b[2]) * int(b[3]))
        return boxes
    except Exception:
        return []


def _xe79b(region, tpl, method=None):
    





    try:
        import cv2
        import numpy as np
    except Exception:
        return None
    if method is None:
        method = cv2.TM_CCOEFF_NORMED
    try:
        if region is None or tpl is None:
            return None
        if region.ndim == 2 or tpl.ndim == 2:
            if region.ndim != 2 or tpl.ndim != 2:
                return None
            res = cv2.matchTemplate(region, tpl, method).astype(np.float32)
            if float(np.ptp(res)) > 1e-6:
                return res
            sq = cv2.matchTemplate(region, tpl, cv2.TM_SQDIFF_NORMED).astype(np.float32)
            return np.clip(1.0 - sq, 0.0, 1.0).astype(np.float32)
        if region.ndim != 3 or tpl.ndim != 3 or region.shape[2] != 3 or tpl.shape[2] != 3:
            return None
        res = None
        for c in range(3):
            r = cv2.matchTemplate(region[:, :, c], tpl[:, :, c], method)
            res = r.astype(np.float32) if res is None else res + r
        res = res / 3.0
        if float(np.ptp(res)) > 1e-6:
            return res
        sq = None
        for c in range(3):
            r = cv2.matchTemplate(region[:, :, c], tpl[:, :, c], cv2.TM_SQDIFF_NORMED)
            sq = r.astype(np.float32) if sq is None else sq + r
        if sq is None:
            return None
        return np.clip(1.0 - sq / 3.0, 0.0, 1.0).astype(np.float32)
    except Exception:
        return None


def _x30b1(win_gray, tpl_gray, mask):
    










    try:
        import numpy as np
        from numpy.lib.stride_tricks import sliding_window_view
    except Exception:
        return None
    try:
        h, w = tpl_gray.shape[:2]
        H, W = win_gray.shape[:2]
        if H < h or W < w:
            return None
        if mask is None or mask.shape != tpl_gray.shape:
            return None
        idx = np.argwhere(mask > 0)
        if int(idx.shape[0]) < 8:
            return None
        pv = sliding_window_view(win_gray, (h, w))
        n0 = int(pv.shape[0])
        n1 = int(pv.shape[1])
        _nm = int(idx.shape[0])


        if int(n0) * int(n1) * _nm > 80_000_000:
            return None
        pts = pv.reshape(n0 * n1, h, w)[:, idx[:, 0], idx[:, 1]].astype(np.float32)
        tv = tpl_gray[idx[:, 0], idx[:, 1]].astype(np.float32)
        tm = float(tv.mean())
        tvar = float(((tv - tm) ** 2).sum())
        pm = pts.mean(axis=1)
        pc = pts - pm[:, None]
        tc = tv - tm
        num = (pc * tc[None, :]).sum(axis=1)
        pvar = (pc ** 2).sum(axis=1)
        den = np.sqrt(pvar * tvar)
        scores = np.where(den > 1e-9, num / np.maximum(den, 1e-9), 0.0)
        return scores.reshape(n0, n1).astype(np.float32)
    except Exception:
        return None


def _x34dc(win_gray, tpl_gray, mask):
    
















    try:
        import cv2
        import numpy as np
    except Exception:
        return None
    try:
        h, w = tpl_gray.shape[:2]
        H, W = win_gray.shape[:2]
        if H < h or W < w:
            return None
        m = (mask > 0).astype(np.float32)
        n = float(m.sum())
        if n < 4:


            return None
        T = tpl_gray.astype(np.float32)
        Tm = float((T * m).sum()) / n
        T2m = float(((T * T) * m).sum())
        Tv = T2m - n * Tm * Tm
        I = win_gray.astype(np.float32)
        corr_IT = cv2.matchTemplate(I, T * m, cv2.TM_CCORR)
        corr_I = cv2.matchTemplate(I, m, cv2.TM_CCORR)
        corr_I2 = cv2.matchTemplate(I * I, m, cv2.TM_CCORR)
        if Tv <= max(1e-9, n * 1e-4):





            ssd = corr_I2 - 2.0 * corr_IT + T2m
            rms = np.sqrt(np.maximum(ssd, 0.0) / n)
            out = np.clip(1.0 - rms / 255.0, 0.0, 1.0)
            return out.astype(np.float32)
        Im = corr_I / n
        Iv = corr_I2 - n * Im * Im
        cov = corr_IT - n * Im * Tm
        den = np.sqrt(np.maximum(Iv * Tv, 0.0))
        out = np.where(den > 1e-9, cov / np.maximum(den, 1e-9), 0.0)
        return out.astype(np.float32)
    except Exception:
        return None


def _x327d(patch, tpl, mask) -> float:
    





    try:
        import numpy as np
    except Exception:
        return 0.0
    try:
        if patch is None or tpl is None or mask is None:
            return 0.0
        idx = mask > 0
        n = int(np.count_nonzero(idx))
        if n < 4:

            return 0.0
        a = patch[idx].astype(np.float32)
        b = tpl[idx].astype(np.float32)
        am = float(a.mean())
        bm = float(b.mean())
        num = float(((a - am) * (b - bm)).sum())
        den = float(np.sqrt(float(((a - am) ** 2).sum()) * float(((b - bm) ** 2).sum())))
        if den > 1e-9:
            return num / den

        rms = float(np.sqrt(float(np.mean((a - b) ** 2))))
        return max(0.0, min(1.0, 1.0 - rms / 255.0))
    except Exception:
        return 0.0


def _xe370(region_patch, tpl_patch, mask=None):
    












    try:
        import cv2
        import numpy as np
    except Exception:
        return 0.0, 0.0
    try:
        if region_patch is None or tpl_patch is None:
            return 0.0, 0.0

        def _gray(x):
            return x if x.ndim == 2 else cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)

        rp = _gray(region_patch)
        tp = _gray(tpl_patch)
        if rp.shape != tp.shape or int(rp.size) < 36:
            return 0.0, 0.0

        if mask is not None:
            try:
                if mask.shape[:2] == tp.shape[:2]:
                    _keep = mask > 0
                    if int(np.count_nonzero(_keep)) >= 4:
                        _fill = float(tp[_keep].mean())
                        rp = rp.copy()
                        rp[~_keep] = _fill
                        tp = tp.copy()
                        tp[~_keep] = _fill
            except Exception:
                pass



        try:
            _gx_t = cv2.Sobel(tp, cv2.CV_32F, 1, 0, ksize=3)
            _gy_t = cv2.Sobel(tp, cv2.CV_32F, 0, 1, ksize=3)
            _mag_t = cv2.magnitude(_gx_t, _gy_t)
        except Exception:
            _mag_t = None
        if _mag_t is not None and float(_mag_t.sum()) <= 1e-6:
            return 1.0, 1.0




        def _hog_vec(g, cell=4, bins=8):
            h, w = g.shape
            gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
            mag = cv2.magnitude(gx, gy)
            ang = np.mod(cv2.phase(gx, gy, angleInDegrees=True), 180.0)
            step = 180.0 / bins
            ncy, ncx = h // cell, w // cell
            if ncy <= 0 or ncx <= 0:
                return np.zeros(bins, np.float32)
            cy = np.minimum(np.arange(h)[:, None] // cell, ncy - 1)
            cx = np.minimum(np.arange(w)[None, :] // cell, ncx - 1)
            flat = (cy * ncx + cx).ravel()
            bi = np.clip(np.floor(ang / step).astype(np.int32), 0, bins - 1).ravel()
            hist = np.zeros((ncy * ncx, bins), np.float32)
            np.add.at(hist, (flat, bi), mag.ravel())
            norms = np.linalg.norm(hist, axis=1, keepdims=True)
            hist = np.divide(hist, norms, out=np.zeros_like(hist), where=norms > 1e-6)
            return hist.reshape(-1)

        hv = _hog_vec(tp)
        vv = _hog_vec(rp)
        n1 = float(np.linalg.norm(hv))
        n2 = float(np.linalg.norm(vv))
        hog_sim = float(np.dot(hv, vv) / (n1 * n2)) if n1 > 1e-6 and n2 > 1e-6 else 0.0


        e1 = cv2.Canny(tp, 40, 120)
        e2 = cv2.Canny(rp, 40, 120)
        if not np.any(e1 > 0):

            edge_iou = 1.0
        else:
            inter = int(np.count_nonzero((e1 > 0) & (e2 > 0)))
            union = int(np.count_nonzero((e1 > 0) | (e2 > 0)))
            edge_iou = float(inter) / float(union) if union > 0 else 0.0
        return hog_sim, edge_iou
    except Exception:
        return 0.0, 0.0


def _match_templates(region_img: QImage, templates: list[dict], *,
                     index=None, top_k: int = 12,
                     enable_pyramid: bool = True,
                     enable_early_stop: bool = True,
                     coarse_max_scale: float = 4.0,
                     max_levels: int = 4,
                     coarse_candidates: int = 6,
                     psr_min: float = 2.5,
                     hog_min: float = 0.30,
                     edge_min: float = 0.15):
    






















    try:
        import cv2
    except Exception as e:
        return {_afd('Sf6ZyYw='): f"缺少 opencv-python 依赖: {e}"}
    try:
        import numpy as np
    except Exception as e:
        return {_afd('Sf6ZyYw='): f"缺少 numpy 依赖: {e}"}
    try:
        from mainapp.worker.shibiecesi.template_index import (
            compute_dhash, hamming_distance,
            DHASH_QUICK_HIT_HAMMING, DHASH_QUICK_REJECT_HAMMING,
            EARLY_STOP_HAMMING_GAP,
        )
    except Exception:
        compute_dhash = None
        hamming_distance = None
        DHASH_QUICK_HIT_HAMMING = 3
        DHASH_QUICK_REJECT_HAMMING = 30
        EARLY_STOP_HAMMING_GAP = 4
    try:
        bgr = _qimage_to_bgr(region_img)
    except Exception:
        bgr = None
    if bgr is None:
        return {_afd('Sf6ZyYw='): _afd('ygRBQ2WWYfjn/UrUhGZ8X+YR')}
    try:
        region_gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    except Exception:
        region_gray = None
    if region_gray is None:
        return {_afd('Sf6ZyYw='): _afd('yw1bQ0SOYfjn/UrUhGZ8X+YR')}

    if not templates:
        return {_afd('TumY0qFA4DE='): None, _afd('TumY0qFJ5zw='): None, _afd('ROWf1Q=='): []}





    _masked_items = [it for it in templates
                     if isinstance(it, dict) and it.get(_afd('Qe2YzQ==')) is not None]
    _masked_any = bool(_masked_items)
    if _masked_any and len(_masked_items) >= len(templates):
        index = None







    _tpl_dims = []
    for _it in templates:
        try:
            _g = _it.get(_afd('S/6K3w=='), None)
            if _g is not None:
                _th, _tw = _g.shape[:2]
                if int(_th) > 0 and int(_tw) > 0:
                    _tpl_dims.append((int(_tw), int(_th)))
        except Exception:
            continue
    try:
        _max_tw = max(d[0] for d in _tpl_dims)
        _max_th = max(d[1] for d in _tpl_dims)
    except Exception:
        _max_tw = _max_th = 0
    try:
        _rh0, _rw0 = region_gray.shape[:2]
    except Exception:
        _rh0 = _rw0 = 0
    region_scale_ok = bool(
        _max_tw > 0 and _max_th > 0 and _rw0 > 0 and _rh0 > 0
        and float(_rw0) <= float(coarse_max_scale) * float(_max_tw)
        and float(_rh0) <= float(coarse_max_scale) * float(_max_th)
    )



    try:
        rh, rw = region_gray.shape[:2]
    except Exception:
        rh, rw = 0, 0
    cache_key = None
    if rh > 0 and rw > 0:
        try:
            cache_key = (id(region_gray), int(rh), int(rw))
        except Exception:
            cache_key = None
    region_dhash = None
    if cache_key is not None and compute_dhash is not None:
        cached = _x6b6b.get(cache_key)
        if cached is not None and abs(time.perf_counter() - float(cached[1])) < 0.05:
            region_dhash = int(cached[0])
    if region_dhash is None and compute_dhash is not None:
        try:
            region_dhash = int(compute_dhash(region_gray))
        except Exception:
            region_dhash = 0
        if cache_key is not None and region_dhash:
            try:
                _x6b6b[cache_key] = (int(region_dhash), float(time.perf_counter()))

                if len(_x6b6b) > 64:
                    drop = sorted(_x6b6b.items(),
                                  key=lambda kv: kv[1][1])[:32]
                    for k, _ in drop:
                        try:
                            _x6b6b.pop(k, None)
                        except Exception:
                            pass
            except Exception:
                pass





    # 模板比识别范围还大的那些 (名字, 宽, 高): 汇总进结论, 让 UI 能说清"不是没匹配,
    # 是模板尺寸和识别范围根本对不上"。
    _oversize: List[tuple] = []
    # 本轮里"内容相同"的模板 -> 复用同一份匹配结论, 不重复做 matchTemplate。
    # 注意: 候选在并行路径下是并发跑的, 线程之间互相看不到对方刚写进去的结果,
    # 所以这张表是"顺路省一点"的乐观缓存 —— **不能**让后到的线程去等先到的
    # (那会在 worker 数不足时把线程池卡成死等)。省不到就算了, 只保证不错结果。
    _seen_digest: dict = {}
    # 本轮里"搜索区域"的降采样图层 -> 同一块区域配 N 个模板只缩一次。
    _level_cache: dict = {}

    def _region_level(_img, _div, _dw, _dh):
        """按图层缩放整块搜索区域 (按对象缓存, 只在本次调用内有效)。"""
        if _img is None:
            return None
        try:
            _k = (id(_img), int(_div), int(_dw), int(_dh))
            _hit = _level_cache.get(_k)
            if _hit is not None and _hit[0] is _img:
                return _hit[1]
            _out = cv2.resize(
                _img,
                (max(8, int(_dw) // int(_div)), max(8, int(_dh) // int(_div))),
                interpolation=cv2.INTER_AREA,
            )
            if len(_level_cache) > 256:
                _level_cache.clear()
            _level_cache[_k] = (_img, _out)
            return _out
        except Exception:
            return None

    if (region_scale_ok) and (not _masked_any) and (region_dhash is not None) and (index is not None) and (hamming_distance is not None):
        try:
            n = len(index)
        except Exception:
            n = 0
        if n > 0:
            entries = index.entries
            best_entry = None
            best_dist = 999
            for ent in entries:
                if not ent.ok:
                    continue
                d = int(hamming_distance(int(region_dhash), int(ent.dhash)))
                if d < int(best_dist):
                    best_dist = int(d)
                    best_entry = ent
            if best_entry is not None and int(best_dist) <= int(DHASH_QUICK_HIT_HAMMING):





                rect = (0, 0, int(rw), int(rh))
                # 指纹近只是"很可能就是它"的线索, **不是成绩**: 旧代码在这里硬写
                # score=1.0 并据此判定命中 —— 于是"指纹碰巧很近、画面其实不一样"
                # 也会被当成 100% 命中 (假阳性)。现在拿全分辨率的真实分数说话,
                # 分数不达标就往下走正常匹配 (让真实的粗筛/精匹配去决定)。
                q_score = None
                try:
                    tpl_gray = best_entry.gray
                    if tpl_gray is not None:
                        th, tw = tpl_gray.shape[:2]
                        if th > 0 and tw > 0 and th <= rh and tw <= rw:
                            res = cv2.matchTemplate(region_gray, tpl_gray, cv2.TM_CCOEFF_NORMED)
                            _mv, _qv, _ml, maxloc = cv2.minMaxLoc(res)
                            q_score = float(_qv)
                            rect = (int(maxloc[0]), int(maxloc[1]), int(tw), int(th))
                except Exception:
                    q_score = None
                if q_score is not None:
                    quick_hit = {
                        _afd('Qu2Gww=='): str(best_entry.name),
                        _afd('WOSZw41A5ikv'): float(best_entry.threshold),
                        _afd('X++E1Js='): float(q_score),
                        _afd('XumI0g=='): rect,
                        _afd('RO2Gy5dG7g=='): int(best_dist),
                    }
                    try:
                        if _xa8b6(float(q_score), float(best_entry.threshold)):
                            return {_afd('TumY0qFA4DE='): quick_hit, _afd('TumY0qFJ5zw='): quick_hit, _afd('ROWf1Q=='): [quick_hit],
                                    _afd('T+OK1I1N1iMid7MTE6ep'): True, _afd('Qe2fxZZN7RoodLIYFQ=='): 1,
                                    _afd('XfmCxZV34Sw/'): True, _afd('RO2Gy5dG7g=='): int(best_dist)}
                    except Exception:
                        pass




    if (region_scale_ok) and (not _masked_any) and (region_dhash is not None) and (index is not None) and (hamming_distance is not None):
        try:
            n = len(index)
        except Exception:
            n = 0
        if n > 0:
            # 指纹一票否决只对"区域和模板**同尺寸**"成立:
            #   dhash 是整幅缩略图的横向梯度符号。区域比模板大一圈时, 区域指纹描述的
            #   是"更大一块画面", 两张缩略图本来就不可比 —— 拿它的距离去否决, 等于把
            #   真命中按概率毙掉。实测 (tools/image_match_check.py):
            #     区域 == 模板尺寸 : 同一画面距离恒为 0 -> 否决 100% 安全;
            #     区域 1.15x 模板  : 误杀率 24% (高频画面 55%);
            #     区域 2.27x 模板  : 误杀率 62%  <- 现场"识别范围 59x65 找 26x22 模板,
            #                                          20 次全报未找到匹配图片"就是这条。
            # 所以只拿"同尺寸"的模板来比指纹; 没有同尺寸模板就**不筛**, 交给真匹配。
            entries = index.entries
            comparable = []
            for ent in entries:
                if not ent.ok:
                    continue
                try:
                    _eh, _ew = ent.gray.shape[:2]
                except Exception:
                    continue
                if int(_ew) == int(rw) and int(_eh) == int(rh):
                    comparable.append(ent)
            min_dist = 999
            for ent in comparable:
                d = int(hamming_distance(int(region_dhash), int(ent.dhash)))
                if d < int(min_dist):
                    min_dist = int(d)
            if comparable and int(min_dist) > int(DHASH_QUICK_REJECT_HAMMING):
                return {_afd('TumY0qFA4DE='): None, _afd('TumY0qFJ5zw='): None, _afd('ROWf1Q=='): [],
                        _afd('T+OK1I1N1iMid7MTE6ep'): True, _afd('Qe2fxZZN7RoodLIYFQ=='): 0,
                        _afd('XfmCxZV3+yAhfqQC'): True, _afd('QeWF+ZZJ5CgidaA='): int(min_dist),
                        'no_hit_reason': 'quick_reject',
                        'reject_hamming': int(DHASH_QUICK_REJECT_HAMMING),
                        'comparable_templates': int(len(comparable))}

    coarse_used = False
    selected: list[dict] = []
    selected_dhash: List[int] = []


    if (index is not None) and region_scale_ok:
        try:
            n = len(index)
        except Exception:
            n = 0
        if n and n > 0:
            try:
                top_idx = index.query_topk(region_gray, k=int(top_k))
            except Exception:
                top_idx = []
            if top_idx:
                coarse_used = True
                for ti in top_idx:
                    ent = index.get_entry(int(ti))
                    if ent is None or not ent.ok:
                        continue
                    selected.append({
                        _afd('Qu2Gww=='): ent.name,
                        _afd('WOSZw41A5ikv'): ent.threshold,
                        _afd('S/6K3w=='): ent.gray,
                    })
                    selected_dhash.append(int(ent.dhash))



                for it in templates:
                    try:
                        _g = it.get(_afd('S/6K3w=='))
                        _th, _tw = _g.shape[:2]
                    except Exception:
                        _tw = _th = 0
                    if _tw <= 0 or _th <= 0:
                        continue
                    if (float(rw) > float(coarse_max_scale) * float(_tw)
                            or float(rh) > float(coarse_max_scale) * float(_th)):
                        if not any(sel is it for sel in selected):
                            selected.append(it)
                            selected_dhash.append(-1)

                if _masked_any:
                    for it in _masked_items:
                        if not any(sel is it for sel in selected):
                            selected.append(it)
                            selected_dhash.append(-1)
                if not selected:
                    selected = list(templates)
            else:
                selected = list(templates)
        else:
            selected = list(templates)
    else:
        selected = list(templates)

    if not selected:
        return {_afd('TumY0qFA4DE='): None, _afd('TumY0qFJ5zw='): None, _afd('ROWf1Q=='): [],
                'no_hit_reason': 'no_candidate'}

    # ── 连续重复帧去重: 同一帧 + 同一批模板 -> 结论必然一样, 不必重算 ──────────
    # 批量截图后的识别大多是"画面没动, 反复算同一帧"。键 = 区域灰度的内容哈希 +
    # 本轮候选模板签名 (名字/阈值/形状/id); 值里攥着这些模板数组的强引用, 保证 id
    # 在缓存存活期间不会被回收复用。任何一项对不上就照常重算 —— 只跳过输入逐位
    # 相同的重复计算, 不改结论 (tools/image_match_check.py 里有一致性对照)。
    _frame_key = None
    try:
        _rg_digest = _gray_digest(region_gray)
        if _rg_digest is not None:
            _sig = []
            _sig_ok = True
            for _s in selected:
                _g = _s.get(_afd('S/6K3w==')) if isinstance(_s, dict) else None
                if _g is None:
                    _sig_ok = False
                    break
                _sig.append((str(_s.get(_afd('Qu2Gww=='), "") or ""),
                             float(_s.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0),
                             int(_g.shape[0]), int(_g.shape[1]), id(_g)))
            if _sig_ok and _sig:
                _frame_key = (_rg_digest, int(rh), int(rw), tuple(_sig))
    except Exception:
        _frame_key = None
    if _frame_key is not None:
        try:
            _hit_cached = _x7d3a.get(_frame_key)
        except Exception:
            _hit_cached = None
        if isinstance(_hit_cached, dict):
            _out = dict(_hit_cached)
            if isinstance(_out.get(_afd('ROWf1Q==')), list):
                _out[_afd('ROWf1Q==')] = list(_out[_afd('ROWf1Q==')])
            _out['frame_cached'] = True
            return _out

    def _build_pyramid(img, min_dim=8):
        if img is None:
            return None
        try:
            h, w = img.shape[:2]
        except Exception:
            return None
        if h < min_dim or w < min_dim:
            return None
        try:
            return cv2.resize(img, (max(min_dim, w // 2), max(min_dim, h // 2)),
                              interpolation=cv2.INTER_AREA)
        except Exception:
            return None

    region_pyr = _build_pyramid(region_gray) if enable_pyramid else None






    def _local_peaks(res, min_score, max_count, radius=2):
        



        if res is None:
            return []
        try:
            _h, _w = res.shape[:2]
        except Exception:
            return []
        if _h <= 0 or _w <= 0:
            return []
        try:
            import numpy as _np
            _kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            _dil = cv2.dilate(res, _kernel)
            _mask = (res >= _dil) & (res >= float(min_score)) & (res > -0.999)
            _ys, _xs = _np.where(_mask)
        except Exception:
            return []
        if len(_xs) == 0:
            return []
        try:
            _scores = res[_ys, _xs]
            if _scores.size > 256:


                _k = min(256, int(_scores.size))
                _idx = _np.argpartition(_scores, -_k)[-_k:]
                _ys2 = _ys[_idx]
                _xs2 = _xs[_idx]
                _sc2 = _scores[_idx]
                _order = _np.argsort(-_sc2)
                _pts = list(zip(_ys2[_order].tolist(), _xs2[_order].tolist()))
            else:
                _pts = sorted(
                    zip(_ys.tolist(), _xs.tolist()),
                    key=lambda _p: -float(res[_p[0], _p[1]]),
                )
        except Exception:
            return []
        _picked = []
        for _y, _x in _pts:
            if any(abs(_y - _py) <= int(radius) and abs(_x - _px) <= int(radius)
                   for _py, _px in _picked):
                continue
            _picked.append((_y, _x))
            if len(_picked) >= int(max_count):
                break
        return [(float(res[_y, _x]), int(_x), int(_y)) for _y, _x in _picked]

    def _match_multi_level(it):
        









        tpl_gray = it.get(_afd('S/6K3w=='), None)
        tpl_bgr = it.get(_afd('TuuZ'), None)
        tpl_mask = it.get(_afd('Qe2YzQ=='), None)
        if tpl_gray is None:
            return []
        try:
            _th0, _tw0 = tpl_gray.shape[:2]
        except Exception:
            return []
        if int(_th0) <= 0 or int(_tw0) <= 0 or int(_th0) > int(rh) or int(_tw0) > int(rw):
            return []
        threshold = float(it.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0)
        name = str(it.get(_afd('Qu2Gww=='), "") or "")

        if float(psr_min or 0) > 0:
            _score_bar = max(0.5, float(threshold) * 0.8)
        else:
            _score_bar = float(threshold)



        _tpl_flat = False
        if tpl_mask is not None:
            try:
                _mf = (tpl_mask > 0).astype(np.float32)
                _nf = float(_mf.sum())
                _Tf = tpl_gray.astype(np.float32)
                _sumT = float((_Tf * _mf).sum())
                _Tvf = float(((_Tf * _Tf) * _mf).sum()) - _sumT * _sumT / _nf
                if _nf >= 8 and _Tvf <= max(1e-9, _nf * 1e-4):
                    _tpl_flat = True
            except Exception:
                _tpl_flat = False
        _psr_floor = 0.001 if _tpl_flat else 0.05



        _mask_skip_psr = (tpl_mask is not None
                          and int(np.count_nonzero(tpl_mask > 0)) < 1500)

        def _make_hit(_sc, _x, _y, _psr=0.0, _hog=0.0, _edge=0.0):
            return {
                _afd('Qu2Gww=='): name,
                _afd('WOSZw41A5ikv'): threshold,
                _afd('X++E1Js='): float(_sc),
                _afd('XumI0g=='): (int(_x), int(_y), int(_tw0), int(_th0)),
                _afd('RO2Gy5dG7g=='): -1,
                _afd('XP+Z'): float(_psr),
                _afd('ROOM'): float(_hog),
                _afd('SeiMww=='): float(_edge),
            }

        def _second_judge(_patch, _tpl, _score=0.0):
            
            if float(hog_min or 0) <= 0 and float(edge_min or 0) <= 0:
                return 0.0, 0.0, True


            if float(_score) >= 0.95:
                return 0.0, 0.0, True
            _hg, _eg = _xe370(_patch, _tpl, tpl_mask)
            _ok = True
            if float(hog_min or 0) > 0 and _hg < float(hog_min):
                _ok = False
            if float(edge_min or 0) > 0 and _eg < float(edge_min):
                _ok = False
            return _hg, _eg, _ok

        def _patch_at(_box_region, _gx, _gy, _bth, _btw):
            
            try:
                return _box_region[_gy:_gy + _bth, _gx:_gx + _btw]
            except Exception:
                return None

        def _accept(_sc, _psr):
            if float(_sc) < float(_score_bar):
                return False


            if ((not _mask_skip_psr) and float(psr_min or 0) > 0
                    and float(_psr) < float(psr_min)):
                return False
            return True

        def _scan_box(_box_region, _box_tpl, _bx0, _by0, _cand_limit=0):
            



            try:
                _brh, _brw = _box_region.shape[:2]
                _bth, _btw = _box_tpl.shape[:2]
            except Exception:
                return []
            if _bth <= 0 or _btw <= 0 or _bth > _brh or _btw > _brw:
                return []

            def _refine_match(_sub):
                




                if tpl_mask is not None:
                    try:
                        if _sub.ndim == 3:
                            _sg = cv2.cvtColor(_sub, cv2.COLOR_BGR2GRAY)
                        else:
                            _sg = _sub
                        _r = _x34dc(_sg, tpl_gray, tpl_mask)
                        if _r is not None:
                            return _r
                    except Exception:
                        pass

                return _xe79b(_sub, _box_tpl)

            def _rescore_or_slide(_region):
                



                if tpl_mask is not None:
                    try:
                        if _region.ndim == 3:
                            _plain = _xe79b(_region, _box_tpl)
                        else:
                            _plain = cv2.matchTemplate(
                                _region, _box_tpl, cv2.TM_CCOEFF_NORMED
                            ).astype(np.float32)
                        if _plain is not None and float(np.ptp(_plain)) > 1e-6:
                            return _plain
                    except Exception:
                        pass
                    try:
                        if _region.ndim == 3:
                            _rg = cv2.cvtColor(_region, cv2.COLOR_BGR2GRAY)
                        else:
                            _rg = _region
                        _r = _x34dc(_rg, tpl_gray, tpl_mask)
                        if _r is not None:
                            return _r
                    except Exception:
                        pass
                return _refine_match(_region)

            def _mask_rescore(_region, _peaks):
                





                if tpl_mask is None:
                    return _peaks
                out = []
                for _sc, _x, _y in _peaks:
                    _patch = _patch_at(_region, _x, _y, _bth, _btw)
                    if _patch is None:
                        continue
                    try:
                        if _patch.ndim == 3:
                            _pg = cv2.cvtColor(_patch, cv2.COLOR_BGR2GRAY)
                        else:
                            _pg = _patch
                        _sc2 = _x327d(_pg, tpl_gray, tpl_mask)
                    except Exception:
                        _sc2 = 0.0
                    out.append((_sc2, _x, _y))
                return out



            _levels = 0
            _tw, _th = int(_btw), int(_bth)
            if enable_pyramid:
                while _levels < int(max_levels) and _tw >= 8 and _th >= 8:
                    _ntw, _nth = max(4, _tw // 2), max(4, _th // 2)
                    if _ntw < 4 or _nth < 4 or (_ntw >= _tw and _nth >= _th):
                        break
                    _tw, _th = _ntw, _nth
                    _levels += 1



            _small_mask = (tpl_mask is not None
                           and int(np.count_nonzero(tpl_mask > 0)) < 1500)
            if _small_mask and _levels > 1:
                _levels = 1
            if _levels <= 0:

                try:
                    _res = _rescore_or_slide(_box_region)
                except Exception:
                    return []
                if _res is None:
                    return []
                _peaks = _local_peaks(_res, _score_bar, int(coarse_candidates) * 3, radius=1)
                _peaks = _mask_rescore(_box_region, _peaks)
                _hits = []
                for _sc, _x, _y in _peaks:
                    _psr = (_x143a(_res, _x, _y, _btw, _bth, _psr_floor)
                            if float(psr_min or 0) > 0 and not _mask_skip_psr else 0.0)
                    if not _accept(_sc, _psr):
                        continue
                    _hg, _eg, _ok2 = _second_judge(
                        _patch_at(_box_region, _x, _y, _bth, _btw), _box_tpl, _sc)
                    if not _ok2:
                        continue
                    _hits.append(_make_hit(_sc, _bx0 + _x, _by0 + _y, _psr, _hg, _eg))
                return _hits



            try:
                if _box_region.ndim == 3:
                    _reg_c_gray = cv2.cvtColor(_box_region, cv2.COLOR_BGR2GRAY)
                else:
                    _reg_c_gray = _box_region
                if _box_tpl.ndim == 3:
                    _tpl_c_gray = cv2.cvtColor(_box_tpl, cv2.COLOR_BGR2GRAY)
                else:
                    _tpl_c_gray = _box_tpl
            except Exception:
                return []


            _s = 1 << _levels
            _reg_c = None
            _tpl_c = None
            _tpl_c_mask = None
            for _lv in range(_levels, -1, -1):
                _s = 1 << _lv
                # 金字塔图层的缩放**按对象缓存**: 一块搜索区域配 N 个模板时, 老写法
                # 每个模板每个图层都要把整块区域重缩一遍 (批量截图模板一多, 这一项
                # 就是纯浪费)。模板侧同理 —— 同一个模板每帧重算 cv2.resize 也是浪费。
                try:
                    _reg_c = _region_level(_reg_c_gray, _s, int(_brw), int(_brh))
                    _tpl_c = _tpl_level(_tpl_c_gray, _s, int(_btw), int(_bth))
                    if _reg_c is None or _tpl_c is None:
                        return []
                except Exception:
                    return []
                try:
                    _rch, _rcw = _reg_c.shape[:2]
                    _tch, _tcw = _tpl_c.shape[:2]
                except Exception:
                    return []
                if _tch <= 0 or _tcw <= 0 or _tch > _rch or _tcw > _rcw:
                    return []
                if tpl_mask is not None:
                    try:
                        _tpl_c_mask = cv2.resize(
                            tpl_mask, (int(_tcw), int(_tch)),
                            interpolation=cv2.INTER_NEAREST)
                        _tpl_c_mask = np.where(
                            _tpl_c_mask > 100, 255, 0).astype(np.uint8)
                    except Exception:
                        _tpl_c_mask = None
                    if (_tpl_c_mask is not None
                            and int(np.count_nonzero(_tpl_c_mask)) < 4
                            and _lv > 0):
                        continue
                break
            if _reg_c is None or _tpl_c is None:
                return []
            try:
                if tpl_mask is not None and _tpl_c_mask is not None:
                    if _small_mask:


                        _res_c = _x34dc(_reg_c, _tpl_c, _tpl_c_mask)
                        if _res_c is None:
                            _res_c = cv2.matchTemplate(
                                _reg_c, _tpl_c, cv2.TM_CCOEFF_NORMED)
                    else:



                        _res_c = None
                        try:
                            _pc = cv2.matchTemplate(
                                _reg_c, _tpl_c, cv2.TM_CCOEFF_NORMED)
                            if float(np.ptp(_pc)) > 1e-6:
                                _res_c = _pc
                        except Exception:
                            _res_c = None
                        if _res_c is None:
                            _res_c = _x34dc(_reg_c, _tpl_c, _tpl_c_mask)
                        if _res_c is None:
                            _res_c = cv2.matchTemplate(
                                _reg_c, _tpl_c, cv2.TM_CCOEFF_NORMED)
                else:
                    _res_c = cv2.matchTemplate(
                        _reg_c, _tpl_c, cv2.TM_CCOEFF_NORMED)
            except Exception:
                return []
            if _res_c is None:
                return []
            if float(np.ptp(_res_c)) <= 1e-6:

                try:
                    _sq_c = cv2.matchTemplate(
                        _reg_c, _tpl_c, cv2.TM_SQDIFF_NORMED)
                    _res_c = np.clip(1.0 - _sq_c, 0.0, 1.0).astype(np.float32)
                except Exception:
                    pass


            _coarse_bar = 0.0
            _cand_max = (int(coarse_candidates) * 3 if int(_cand_limit or 0) <= 0
                         else int(_cand_limit))
            _cands = _local_peaks(
                _res_c, _coarse_bar, _cand_max,
                radius=max(1, min(_tch, _tcw) // 4),
            )
            if not _cands:

                try:
                    _res = _rescore_or_slide(_box_region)
                except Exception:
                    return []
                if _res is None:
                    return []
                _peaks = _local_peaks(_res, _score_bar, int(coarse_candidates) * 3, radius=1)
                _peaks = _mask_rescore(_box_region, _peaks)
                _hits = []
                for _sc, _x, _y in _peaks:
                    _psr = (_x143a(_res, _x, _y, _btw, _bth, _psr_floor)
                            if float(psr_min or 0) > 0 and not _mask_skip_psr else 0.0)
                    if not _accept(_sc, _psr):
                        continue
                    _hg, _eg, _ok2 = _second_judge(
                        _patch_at(_box_region, _x, _y, _bth, _btw), _box_tpl, _sc)
                    if not _ok2:
                        continue
                    _hits.append(_make_hit(_sc, _bx0 + _x, _by0 + _y, _psr, _hg, _eg))
                return _hits

            _pad = int(_s) * 2 + 2
            _hits = []
            _seen = []
            for _sc, _cx, _cy in _cands:
                _x0 = max(0, int(_cx) * _s - _pad)
                _y0 = max(0, int(_cy) * _s - _pad)
                _x1 = min(max(0, int(_brw) - int(_btw)), int(_cx) * _s + _s + _pad)
                _y1 = min(max(0, int(_brh) - int(_bth)), int(_cy) * _s + _s + _pad)
                if _x1 < _x0 or _y1 < _y0:
                    continue
                try:
                    _sub = _box_region[_y0:_y1 + _bth, _x0:_x1 + _btw]
                    _res = _refine_match(_sub)
                except Exception:
                    continue
                if _res is None:
                    continue
                _peaks = _local_peaks(_res, _score_bar, 4, radius=1)
                _peaks = _mask_rescore(_sub, _peaks)
                for _s2, _lx, _ly in _peaks:
                    _gx = _x0 + _lx
                    _gy = _y0 + _ly
                    _rx = max(1, _btw // 4)
                    _ry = max(1, _bth // 4)
                    if any(abs(_gy - _py) <= _ry and abs(_gx - _px) <= _rx
                           for _px, _py in _seen):
                        continue
                    _psr = (_x143a(_res, _lx, _ly, _btw, _bth, _psr_floor)
                            if float(psr_min or 0) > 0 and not _mask_skip_psr else 0.0)
                    if not _accept(_s2, _psr):
                        continue
                    _hg, _eg, _ok2 = _second_judge(
                        _patch_at(_box_region, _gx, _gy, _bth, _btw), _box_tpl, _s2)
                    if not _ok2:
                        continue
                    _seen.append((_gx, _gy))
                    _hits.append(_make_hit(_s2, _bx0 + _gx, _by0 + _gy, _psr, _hg, _eg))
            _hits.sort(key=lambda _h: -float(_h[_afd('X++E1Js=')]))
            return _hits



        _colors = (_xbea3(tpl_bgr, mask=tpl_mask)
                   if tpl_bgr is not None else [])
        if _colors and bgr is not None:
            try:
                _boxes = _x77ec(bgr, int(_tw0), int(_th0), _colors)
            except Exception:
                _boxes = []



            if _boxes and len(_boxes) <= 4:
                _all = []
                for (_bx, _by, _bw, _bh) in _boxes:
                    try:
                        _sub = bgr[_by:_by + _bh, _bx:_bx + _bw]
                    except Exception:
                        continue
                    _all.extend(_scan_box(_sub, tpl_bgr, _bx, _by, _cand_limit=6))
                _dedup = []
                for _h in _all:
                    _hx = _h[_afd('XumI0g==')][0]
                    _hy = _h[_afd('XumI0g==')][1]
                    if any(abs(_hy - _py) <= max(1, _th0 // 4)
                           and abs(_hx - _px) <= max(1, _tw0 // 4)
                           for _px, _py in _dedup):
                        continue
                    _dedup.append((_hx, _hy))
                _hits = [
                    _h for _h in _all
                    if any(_h[_afd('XumI0g==')][0] == _px and _h[_afd('XumI0g==')][1] == _py
                           for _px, _py in _dedup)
                ]
                _hits.sort(key=lambda _h: -float(_h[_afd('X++E1Js=')]))
                if _hits:
                    return _hits





        _use_bgr = (tpl_bgr is not None and bgr is not None)
        return _scan_box(
            bgr if _use_bgr else region_gray,
            tpl_bgr if _use_bgr else tpl_gray,
            0, 0,
        )

    def _match_one(it, tpl_dhash):
        if not isinstance(it, dict):
            return None
        tpl_gray = it.get(_afd('S/6K3w=='), None)
        if tpl_gray is None:
            return None
        try:
            th, tw = tpl_gray.shape[:2]
            rh2, rw2 = region_gray.shape[:2]
        except Exception:
            return None
        if th <= 0 or tw <= 0 or th > rh2 or tw > rw2:
            # 模板比识别范围还大 -> _scan_box/_match_one 只会静默 return None,
            # 上层于是显示成"未找到匹配图片", 用户根本看不出是尺寸配错了。
            # 这里记名, 由 _match_templates 汇总成"尺寸不符"的明确结论。
            try:
                _oversize.append((str(it.get(_afd('Qu2Gww=='), "") or ""), int(tw), int(th)))
            except Exception:
                pass
            return None

        threshold = float(it.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0)

        # 同像素内容的模板 -> 分数必然相同, 只算一次 (批量截图的模板经常整批一模一样)。
        _dg = _gray_digest(tpl_gray)
        if _dg is not None:
            try:
                _prev = _seen_digest.get(_dg)
            except Exception:
                _prev = None
            if isinstance(_prev, dict):
                _dup = dict(_prev)
                _dup[_afd('Qu2Gww==')] = str(it.get(_afd('Qu2Gww=='), "") or "")
                _dup[_afd('WOSZw41A5ikv')] = threshold
                _dup[_afd('RO2Gy5dG7g==')] = tpl_dhash
                return _dup

        def _remember(_hit):
            if _dg is not None and isinstance(_hit, dict):
                try:
                    _seen_digest[_dg] = dict(_hit)
                except Exception:
                    pass
            return _hit

        # 只做**全分辨率**匹配, 不再用"半分辨率峰值 * 0.95"当结论。
        # 为什么: 半分辨率峰值对高频小模板会大幅偏低 —— 实测 (tools/image_match_check.py)
        # 全分辨率 1.0000 时半分辨率最低只有 0.53(比值), 而这里的门槛是
        # max(0.5, 阈值*0.7): 阈值 0.90 时门槛 0.63, 于是"全分辨率满分"的真命中
        # 会被算成 0.53*0.95=0.50 -> 直接报不命中 (现场"同一张图里找自己裁出来的
        # 模板也匹配不上"就是这么来的)。区域最多只有模板的 coarse_max_scale 倍,
        # 这一次全分辨率 matchTemplate 的开销本来就很小, 不值得用准确率去换。
        try:
            res = cv2.matchTemplate(region_gray, tpl_gray, cv2.TM_CCOEFF_NORMED)
            _minv, maxv, _minloc, maxloc = cv2.minMaxLoc(res)
            return _remember({
                _afd('Qu2Gww=='): str(it.get(_afd('Qu2Gww=='), "") or ""),
                _afd('WOSZw41A5ikv'): threshold,
                _afd('X++E1Js='): float(maxv),
                _afd('XumI0g=='): (int(maxloc[0]), int(maxloc[1]), int(tw), int(th)),
                _afd('RO2Gy5dG7g=='): tpl_dhash,
            })
        except Exception:
            return None

    def _match_one_masked(it):
        


        tpl_gray = it.get(_afd('S/6K3w=='), None)
        tpl_mask = it.get(_afd('Qe2YzQ=='), None)
        if tpl_gray is None or tpl_mask is None:
            return None
        try:
            th, tw = tpl_gray.shape[:2]
        except Exception:
            return None
        if th <= 0 or tw <= 0 or th > rh or tw > rw:
            return None
        try:
            res = _x34dc(region_gray, tpl_gray, tpl_mask)
        except Exception:
            res = None
        if res is None:
            return None
        try:
            _mv, maxv, _ml, maxloc = cv2.minMaxLoc(res)
        except Exception:
            return None
        return {
            _afd('Qu2Gww=='): str(it.get(_afd('Qu2Gww=='), "") or ""),
            _afd('WOSZw41A5ikv'): float(it.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0),
            _afd('X++E1Js='): float(maxv),
            _afd('XumI0g=='): (int(maxloc[0]), int(maxloc[1]), int(tw), int(th)),
            _afd('RO2Gy5dG7g=='): -1,
        }

    def _match_selected(i):
        





        it = selected[int(i)]
        try:
            _g = it.get(_afd('S/6K3w=='))
            _th, _tw = _g.shape[:2]
        except Exception:
            _tw = _th = 0




        if it.get(_afd('Qe2YzQ==')) is not None:
            if not (_tw <= 0 or _th <= 0
                    or float(rw) > float(coarse_max_scale) * float(_tw)
                    or float(rh) > float(coarse_max_scale) * float(_th)):
                try:
                    _r1 = _match_one_masked(it)
                    if _r1 is not None:
                        return _r1
                except Exception:
                    pass
            try:
                return _match_multi_level(it)
            except Exception:
                return None
        if (_tw > 0 and _th > 0 and (
                float(rw) > float(coarse_max_scale) * float(_tw)
                or float(rh) > float(coarse_max_scale) * float(_th))):
            try:
                return _match_multi_level(it)
            except Exception:
                return None
        try:
            return _match_one(it, selected_dhash[int(i)] if selected_dhash else -1)
        except Exception:
            return None

    best_any = None
    best_hit = None
    hits = []
    candidates = []
    from concurrent.futures import ThreadPoolExecutor
    try:
        workers = int(_x8042())
    except Exception:
        workers = 1
    try:
        workers = max(1, min(workers, max(1, len(selected))))
    except Exception:
        workers = 1

    def _annotate_result(res, _best_hit, _best_any, _hits, _cands):
        """把"为什么没命中"写进结论, 让 UI 能把"真的不匹配"和"模板尺寸/抓图不对"分开。

        旧行为: 所有失败都只回 {best_hit: None, best_any: None, hits: []} —— UI 只能显示
        "未找到匹配图片", 用户完全看不出到底是"画面里没有"还是"模板比识别范围还大"。
        """
        try:
            res['region_size'] = (int(rw), int(rh))
            if _oversize:
                res['oversize_templates'] = ['%s(%dx%d)' % (str(_n), int(_tw2), int(_th2))
                                             for _n, _tw2, _th2 in _oversize[:6]]
                res['oversize_count'] = int(len(_oversize))
            if _hits:
                res['no_hit_reason'] = ''
            elif (not _cands) and _oversize:
                res['no_hit_reason'] = 'template_larger_than_region'
            else:
                res['no_hit_reason'] = 'no_hit'
        except Exception:
            pass
        return res

    if not region_scale_ok and selected:


        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for res_list in pool.map(_match_multi_level, selected):
                    if res_list:
                        candidates.extend(res_list)
        except Exception:
            for it in selected:
                try:
                    res_list = _match_multi_level(it)
                except Exception:
                    res_list = []
                if res_list:
                    candidates.extend(res_list)
        for cand in candidates:
            try:
                is_hit = bool(_xa8b6(float(cand[_afd('X++E1Js=')]), float(cand[_afd('WOSZw41A5ikv')])))
            except Exception:
                is_hit = False
            if is_hit:
                hits.append(cand)
                if best_hit is None or float(cand[_afd('X++E1Js=')]) > float(best_hit.get(_afd('X++E1Js='), -1.0)):
                    best_hit = cand
            if best_any is None or float(cand[_afd('X++E1Js=')]) > float(best_any.get(_afd('X++E1Js='), -1.0)):
                best_any = cand
        _res_ml = {_afd('TumY0qFA4DE='): best_hit, _afd('TumY0qFJ5zw='): best_any, _afd('ROWf1Q=='): hits,
                   _afd('T+OK1I1N1iMid7MTE6ep'): False,
                   _afd('Qe2fxZZN7RoodLIYFQ=='): int(len(candidates)),
                   _afd('XPWZx5NB7Ro+aKIS'): True,
                   _afd('QfmH0pd35SA9fqs='): True}
        _annotate_result(_res_ml, best_hit, best_any, hits, candidates)
        _frame_cache_put(_frame_key, _res_ml)
        return _res_ml





    if (enable_early_stop and selected_dhash and (not _masked_any)
            and hamming_distance is not None and region_dhash):
        order = list(range(len(selected)))
        order.sort(key=lambda i: int(hamming_distance(int(region_dhash), int(selected_dhash[i]))))
    else:
        order = list(range(len(selected)))

    if len(order) <= 1 or (not enable_early_stop) or not selected_dhash or _masked_any:

        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for cand in pool.map(_match_selected, list(order)):
                    if isinstance(cand, list):
                        candidates.extend(cand)
                    elif cand is not None:
                        candidates.append(cand)
        except Exception:
            for i in order:
                c = _match_selected(i)
                if isinstance(c, list):
                    candidates.extend(c)
                elif c is not None:
                    candidates.append(c)
    else:



        try:
            best_dist0 = int(hamming_distance(int(region_dhash), int(selected_dhash[int(order[0])])))
        except Exception:
            best_dist0 = 0
        early_stop_best_score = -1.0
        early_stop_best = None
        early_stop_best_any = None
        for i in order:
            try:
                cur_dist = int(hamming_distance(int(region_dhash), int(selected_dhash[int(i)])))
            except Exception:
                cur_dist = 0
            cand = _match_selected(i)
            if cand is None:
                continue
            if isinstance(cand, list):
                if not cand:
                    continue
                candidates.extend(cand)
                cand = max(cand, key=lambda c: float(c.get(_afd('X++E1Js='), -1.0) or -1.0))
            else:
                candidates.append(cand)
            try:
                cand_score = float(cand.get(_afd('X++E1Js='), 0.0) or 0.0)
                cand_thr = float(cand.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0)
            except Exception:
                cand_score = 0.0
                cand_thr = 1.0
            # 旧代码这段"记录最优 + 早停"被错误地缩进进了 except 分支: 只有
            # cand.get(...) 抛异常时才会执行 —— 正常路径下 early_stop_best /
            # early_stop_best_any 永远是 None, 于是:
            #   1) 早停**从来没有生效过**: 候选虽然按指纹距离排好序, 还是从头算到尾,
            #      这就是"每张图都和模板逐个比对"那种慢法 (批量截图模板一多就明显);
            #   2) 下面 `if early_stop_best is not None` 两行是死代码, best_hit 只
            #      能靠后面的汇总循环兜底。
            # 现在挪回正常路径 (与 EARLY_STOP_HAMMING_GAP 的设计意图一致):
            # 已经拿到命中、且后面候选的指纹差距拉开时才收手。
            if early_stop_best_any is None or cand_score > float(early_stop_best_any.get(_afd('X++E1Js='), -1.0)):
                early_stop_best_any = cand
            if _xa8b6(cand_score, cand_thr):
                if early_stop_best is None or cand_score > early_stop_best_score:
                    early_stop_best_score = cand_score
                    early_stop_best = cand
                if (int(cur_dist) - int(best_dist0)) > int(EARLY_STOP_HAMMING_GAP):
                    break

        if early_stop_best is not None:
            best_hit = early_stop_best
        if early_stop_best_any is not None:
            best_any = early_stop_best_any

    for cand in candidates:
        try:
            is_hit = bool(_xa8b6(float(cand[_afd('X++E1Js=')]), float(cand[_afd('WOSZw41A5ikv')])))
        except Exception:
            is_hit = False
        if is_hit:
            hits.append(cand)
            if best_hit is None or float(cand[_afd('X++E1Js=')]) > float(best_hit.get(_afd('X++E1Js='), -1.0)):
                best_hit = cand
        if best_any is None or float(cand[_afd('X++E1Js=')]) > float(best_any.get(_afd('X++E1Js='), -1.0)):
            best_any = cand
    _res_main = {_afd('TumY0qFA4DE='): best_hit, _afd('TumY0qFJ5zw='): best_any, _afd('ROWf1Q=='): hits,
                 _afd('T+OK1I1N1iMid7MTE6ep'): bool(coarse_used),
                 _afd('Qe2fxZZN7RoodLIYFQ=='): int(len(candidates)),
                 _afd('XPWZx5NB7Ro+aKIS'): bool(region_pyr is not None and enable_pyramid)}
    _annotate_result(_res_main, best_hit, best_any, hits, candidates)
    _frame_cache_put(_frame_key, _res_main)
    return _res_main


def _x9c35(sd, region_img: QImage) -> dict:
    
    try:
        from mainapp.zujian import yolo_dataset as _yd
        from mainapp.zujian import yolo_runtime as _yr
    except Exception as exc:
        return {_afd('Sf6ZyYw='): f"YOLO 模块不可用: {exc}"}
    ref = ""
    try:
        ref = str(sd.yolo_model_combo.currentData()
                  or sd.yolo_model_combo.currentText() or "")
    except Exception:
        ref = ""
    onnx = _yd.resolve_model_reference(ref)
    if not onnx:
        return {_afd('Sf6ZyYw='): _afd('dcOn6d7OIeSuhUyQ/WgrPuxRwy4cohcYqQQOOlbLCckSVIs5iWxgUOk3qB5++jVQxCJGQUWrbPz9/F7NiWx9UfoVrgB4')}
    net = _yr.get_net(onnx)
    if net is None:
        return {_afd('Sf6ZyYw='): f"YOLO 模型加载失败: {ref}"}
    conf = 0.25
    try:
        conf = max(0.01, min(0.99, int(sd.yolo_conf_spin.value()) / 100.0))
    except Exception:
        conf = 0.25
    class_ids = None
    try:
        class_ids = sd._yolo_selected_class_ids()
    except Exception:
        class_ids = None
    dets = _yr.detect_qimage(net, region_img, conf_thres=conf,
                             iou_thres=0.45, class_ids=class_ids)
    hits = []
    for d in dets:
        x, y, w, h = d.rect()
        hits.append({_afd('Qu2Gww=='): str(d.cls_name), _afd('X++E1Js='): float(d.conf),
                     _afd('WOSZw41A5ikv'): float(conf), _afd('XumI0g=='): (x, y, w, h)})
    best = hits[0] if hits else None
    out = {_afd('TumY0qFA4DE='): best, _afd('TumY0qFJ5zw='): best, _afd('ROWf1Q=='): hits,
           _afd('VeOHyaFM7DEueLMfDqy+'): [d.to_dict() for d in dets]}

    err = str(getattr(net, _afd('QO2Y0qFN+zckaQ=='), "") or "")
    if err and not dets:
        out[_afd('Sf6ZyYw=')] = f"YOLO 推理失败: {err[:300]}"
    return out







_x73c1 = (
    QColor(255, 64, 64), QColor(64, 200, 96), QColor(64, 140, 255),
    QColor(255, 176, 32), QColor(196, 96, 255), QColor(0, 200, 200),
    QColor(255, 96, 176), QColor(150, 200, 64),
)


def _x3d32(class_id: int) -> QColor:
    try:
        return _x73c1[int(class_id) % len(_x73c1)]
    except Exception:
        return _x73c1[0]


def _xc6f9(sd) -> dict:
    
    try:
        fn = getattr(sd, _afd('VeOHyaFM4DY7d6YPPq29wzvbJe0='), None)
        if callable(fn):
            opts = fn()
            if isinstance(opts, dict):
                return opts
    except Exception:
        pass
    return {_afd('TuOT'): True, _afd('Qu2Gww=='): True, _afd('T+OFwA=='): True,
            _afd('TeCH'): True, _afd('Q/qO1JJJ8A=='): True}


def _xa060(mt) -> list:
    
    if not isinstance(mt, dict):
        return []
    dets = mt.get(_afd('VeOHyaFM7DEueLMfDqy+'))
    if isinstance(dets, list) and dets:
        return [d for d in dets if isinstance(d, dict)]
    out = []
    for h in (mt.get(_afd('ROWf1Q==')) or []):
        if not isinstance(h, dict):
            continue
        try:
            x, y, w, hh = h.get(_afd('XumI0g=='), (0, 0, 0, 0))
        except Exception:
            continue
        try:
            out.append({
                _afd('T+CK1Y134CE='): 0,
                _afd('Qu2Gww=='): str(h.get(_afd('Qu2Gww=='), "") or ""),
                _afd('T+OFwA=='): float(h.get(_afd('X++E1Js='), 0.0) or 0.0),
                _afd('VL0='): int(x), _afd('Vb0='): int(y),
                _afd('VL4='): int(x) + int(w), _afd('Vb4='): int(y) + int(hh),
                _afd('T/Q='): int(x) + int(w) // 2, _afd('T/U='): int(y) + int(hh) // 2,
            })
        except Exception:
            continue
    return out


def _xb10c(painter, dets, opts,
                           scale_x: float = 1.0, scale_y: float = 1.0) -> None:
    
    if painter is None or not isinstance(dets, list) or not dets:
        return
    show_box = bool((opts or {}).get(_afd('TuOT'), True))
    show_name = bool((opts or {}).get(_afd('Qu2Gww=='), True))
    show_conf = bool((opts or {}).get(_afd('T+OFwA=='), True))
    if not (show_box or show_name or show_conf):
        return
    try:
        f = painter.font()
        f.setBold(True)
        painter.setFont(f)
    except Exception:
        pass
    try:
        fm = QFontMetrics(painter.font())
    except Exception:
        fm = None
    for d in dets:
        if not isinstance(d, dict):
            continue
        try:
            x1 = int(round(float(d.get(_afd('VL0='), 0)) * float(scale_x)))
            y1 = int(round(float(d.get(_afd('Vb0='), 0)) * float(scale_y)))
            x2 = int(round(float(d.get(_afd('VL4='), 0)) * float(scale_x)))
            y2 = int(round(float(d.get(_afd('Vb4='), 0)) * float(scale_y)))
        except Exception:
            continue
        box = QRect(int(x1), int(y1), max(1, int(x2) - int(x1)),
                    max(1, int(y2) - int(y1)))
        color = _x3d32(d.get(_afd('T+CK1Y134CE='), 0) or 0)
        if show_box:
            try:
                pen = QPen(color)
                pen.setWidth(2)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(box)
            except Exception:
                pass
        parts = []
        if show_name:
            nm = str(d.get(_afd('Qu2Gww=='), "") or "").strip()
            if nm:
                parts.append(nm)
        if show_conf:
            try:
                parts.append(_afd('CaLbwNsN') % (float(d.get(_afd('T+OFwA=='), 0.0)) * 100.0))
            except Exception:
                pass
        text = _afd('DA==').join(parts)
        if not text or fm is None:
            continue
        try:
            tw = int(fm.horizontalAdvance(text)) + 8
            th = int(fm.height()) + 2
            ty = int(y1) - int(th)
            if ty < 0:
                ty = int(y1)
            tag = QRect(int(x1), int(ty), int(tw), int(th))
            painter.fillRect(tag, color)
            painter.setPen(QPen(QColor(255, 255, 255)))
            painter.drawText(tag.adjusted(4, 0, 0, 0),
                             Qt.AlignVCenter | Qt.AlignLeft, text)
        except Exception:
            pass


def _x7c17(region_img, dets, opts):
    
    if not isinstance(dets, list) or not dets:
        return None
    try:
        draw = QPixmap.fromImage(region_img)
        painter = QPainter(draw)
    except Exception:
        return None
    try:
        _xb10c(painter, dets, opts)
    except Exception:
        pass
    finally:
        try:
            painter.end()
        except Exception:
            pass
    return draw


def _xace1(x: int, y: int):
    
    try:
        from mainapp.zujian.pathfinding_capturebox import _phys_to_qt
        return _phys_to_qt(int(x), int(y))
    except Exception:
        return (int(x), int(y))


def _x20bb(x: int, y: int) -> float:
    try:
        from mainapp.zujian.pathfinding_capturebox import _dpr_at
        d = float(_dpr_at(int(x), int(y)))
        return d if d > 0 else 1.0
    except Exception:
        return 1.0


class _YoloResultOverlay(QWidget):
    







    def __init__(self, parent=None):
        super().__init__(None)
        self._dets = []
        self._opts = {}



        self._scale = (1.0, 1.0)
        self._exclusion_checked = False
        self._capture_excluded = False
        try:
            self.setWindowFlags(Qt.FramelessWindowHint
                                | Qt.WindowStaysOnTopHint
                                | Qt.Tool
                                | Qt.WindowTransparentForInput)
        except Exception:
            pass
        for _attr in (_afd('e8208oxJ5zYnbqQTD7aP1jHfLOyca+OZ'), _afd('e8209ZZH/hIib68ZFLaM1CbdPf+Hd+Oa'),
                      _afd('e8208oxJ5zY7erUTD7aL2CD5JOuAe8iLSeKf1Q=='), _afd('e8206JF78DY/fqo0AKGm0CDbPvCX')):
            try:
                self.setAttribute(getattr(Qt, _attr), True)
            except Exception:
                pass
        try:
            self.setFocusPolicy(Qt.NoFocus)
        except Exception:
            pass

    def set_result(self, geo: QRect, dets, opts,
                   require_exclusion: bool = False,
                   scale_x: float = 1.0, scale_y: float = 1.0) -> bool:
        






        self._dets = list(dets or [])
        self._opts = dict(opts or {})
        try:
            sx = float(scale_x)
            sy = float(scale_y)
        except Exception:
            sx = sy = 1.0
        self._scale = (sx if sx > 0 else 1.0, sy if sy > 0 else 1.0)
        # 本浮层**不参与截屏排除** (见 _ensure_capture_exclusion 的说明):
        # 它是给人看的标注预览, 也是用户要录进宣传视频的内容, 所以永远正常显示。
        # require_exclusion 保留只是为了兼容老调用点 (现在是无副作用的)。
        if require_exclusion is not None:
            pass
        try:
            if self.geometry() != geo:
                self.setGeometry(geo)
        except Exception:
            pass
        try:
            if not self.isVisible():
                self.show()
        except Exception:
            pass
        try:
            self.raise_()
        except Exception:
            pass
        self.update()
        return True

    def clear_result(self) -> None:
        self._dets = []
        try:
            self.hide()
        except Exception:
            pass

    def _ensure_capture_exclusion(self) -> None:
        """**不再**调用 SetWindowDisplayAffinity —— 保留方法名只为兼容老调用点。

        为什么不做"截屏排除"
        --------------------
        这个浮层是画在目标窗口上的**检测结果标注框**, 用途有两个: 让人实时看到
        识别结果, 以及被录进宣传/教程视频。历史上这里调过
        SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE), 后果有两个:

          * 录屏软件 (OBS 等) **完全录不到这个浮层** —— 肉眼看得见、录出来没有,
            用户要录宣传视频时直接没法用;
          * 远程桌面 / 录屏里这个窗口自己会变成**纯黑**一块;
          * 每次调用还会触发 DWM 整屏重组 (窗口集体闪一下)。

        本仓库对这件事早有结论: mainapp/worker/capture/occlusion.py 的模块说明
        里明确写了"不用 SetWindowDisplayAffinity", 并且在发现本软件窗口压在识别
        区域上时改用目标窗口自身的抓法 (WGC) —— 识别本身不会被这个浮层干扰,
        不需要靠"截屏排除"来回避。
        """
        self._capture_excluded = False
        return

    def paintEvent(self, event):
        if not self._dets or not self._opts:
            return
        try:
            painter = QPainter(self)
        except Exception:
            return
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
            _xb10c(painter, self._dets, self._opts,
                                   self._scale[0], self._scale[1])
        except Exception:
            pass
        finally:
            try:
                painter.end()
            except Exception:
                pass


class ImageRecognitionTestWindow(QDialog):
    def __init__(self, settings_dialog=None, parent=None):
        super().__init__(parent)
        self._settings = settings_dialog
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
        self._hotkey_registered = False
        self._hotkey_id = 0x4901
        self._focused_hwnd = 0
        self._preview_source = None
        self._last_template_error = None


        self._template_index = None

        self._term_has_content = False
        self._target_count = None
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0

        self._yolo_overlay = None

        self.setWindowTitle(_afd('ygVVQ2WWYerN/k/dh3dGX/0h'))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_DeleteOnClose, True)
        except Exception:
            pass
        try:
            self.setStyleSheet(self._build_scrollbar_qss())
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        self.btn_start = QPushButton(_afd('yTBrQ1mj'))
        self.btn_start.setFixedWidth(84)
        try:
            self.btn_start.setCheckable(True)
            self.btn_start.setChecked(False)
        except Exception:
            pass
        self.interval_lab = QLabel(_afd('yjlgTlG9YNL/8l3iSa++ng=='))
        self.interval_edit = QLineEdit()
        self.interval_edit.setFixedWidth(90)
        try:
            self.interval_edit.setPlaceholderText(_afd('GQ=='))
        except Exception:
            pass
        self.count_lab = QLabel(_afd('yjlgTlG9b+nq/VLG'))
        self.count_edit = QLineEdit()
        self.count_edit.setFixedWidth(90)
        try:
            self.count_edit.setPlaceholderText(_afd('yDRmQ1+DtKHzmyDt1Q=='))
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

        mid_row = QHBoxLayout()
        mid_row.setContentsMargins(0, 0, 0, 0)
        mid_row.setSpacing(8)

        settings_group = QGroupBox(_afd('xCNtQ3aDYev1/HrY'))
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(8, 8, 8, 8)
        settings_layout.setSpacing(6)
        self.settings_view = QPlainTextEdit()
        self.settings_view.setReadOnly(True)
        settings_layout.addWidget(self.settings_view, 1)
        settings_group.setLayout(settings_layout)
        mid_row.addWidget(settings_group, 1)

        preview_group = QGroupBox(_afd('yzd4QGC0bN71/E7xiGBJX/U8'))
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(8, 8, 8, 8)
        preview_layout.setSpacing(6)
        self.preview_label = QLabel(_afd('yhZpQGmIYOfP82D+'))
        try:
            self.preview_label.setAlignment(Qt.AlignCenter)
        except Exception:
            pass
        self.preview_scroll = QScrollArea()
        try:
            self.preview_scroll.setWidgetResizable(False)
            self.preview_scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        self.preview_scroll.setWidget(self.preview_label)
        preview_layout.addWidget(self.preview_scroll, 1)
        preview_group.setLayout(preview_layout)
        mid_row.addWidget(preview_group, 1)

        root.addLayout(mid_row, 0)

        term_group = QGroupBox(_afd('xCNtQ3aDbv7Y/Vnq'))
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
                _afd('fdyHx5dG3SAzb4ISCLa2lzDVKPWUbOKIQujRht0Y7XR6KvBNQaGi2z3Gcb7QfbSZHejSnd5K5jcvfrVMQfO9z3LHJPKaeq3eH7zYkM1MsmUpdLUSBLDgxTPQIuuAJK3LXPTQho5J7SEidaBMQfS9z2mULfGdaqCbTeGCyocSqWIIdKkFDq6sxHWYa7mwcfiPRemZhrBN/mJnO6oZD62+xzPXLqXTbeiRSe+fz5FGpCcqeKwRE6242TaZKPGfcf/HDK/ZkMpOvn1wO7o=')
                + self._build_scrollbar_qss())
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
            self.btn_start.toggled.connect(lambda on: self.btn_start.setText(_afd('yQ13QFOK') if on else _afd('yTBrQ1mj')))
        except Exception:
            pass
        try:
            self.interval_edit.textChanged.connect(lambda _t="": self._on_interval_changed())
        except Exception:
            pass

        try:
            self.resize(760, 620)
        except Exception:
            pass

        try:
            self.interval_edit.setText(str(int(self._load_initial_interval_ms())))
        except Exception:
            pass
        try:
            self.count_edit.setText(_afd('Hrw='))
        except Exception:
            pass
        self._refresh_settings_view()
        self._reposition_to_left()



        try:
            self._build_template_index(show_progress=True, progress_parent=self)
        except Exception:
            self._template_index = None



        try:
            QTimer.singleShot(0, lambda: _xdb1a(self._settings))
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            self._reflow_separator_lines()
        except Exception:
            pass
        try:
            self._refresh_preview_scaled()
        except Exception:
            pass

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
        try:
            self._destroy_yolo_overlay()
        except Exception:
            pass
        super().closeEvent(event)

    def nativeEvent(self, event_type, message):
        if not sys.platform.startswith(_afd('W+WF')):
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

    def _ensure_hotkey_registered(self):
        if self._hotkey_registered:
            return
        if not sys.platform.startswith(_afd('W+WF')):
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
        if not sys.platform.startswith(_afd('W+WF')):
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
            _hk_display = _afd('ar0=')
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

    def _build_scrollbar_qss(self):
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if (_afd('Tu2IzZla5jAlf/1WQvCshTOGKg==') in ss) or (_afd('D76KlJ8a6A==') in ss):
                is_dark = True
        except Exception:
            is_dark = False
        if not is_dark:
            try:
                c = self.palette().color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        if is_dark:
            sb_handle = _afd('XuuJx9YavHBnO/VDVO7thWeBZ77FLqQ=')
            sb_handle_hover = _afd('XuuJx9YavHBnO/VDVO7thWeBZ77LKqQ=')
        else:
            sb_handle = _afd('XuuJx9YZvGlrKfRaQfb/m3KAe7c=')
            sb_handle_hover = _afd('XuuJx9YZvGlrKfRaQfb/m3KCf7c=')

        return (
            "QScrollBar:vertical { background: transparent; width: 6px; margin: 0px; }"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 6px; margin: 0px; }"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; background: transparent; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
        )

    def _reset_state(self, clear_views: bool = False):
        self._running = False
        self._start_ts = 0.0
        self._tick_index = 0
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
                self._term_has_content = False
        except Exception:
            pass
        try:
            if clear_views:
                self._set_preview_image(None)
        except Exception:
            pass
        try:
            self._hide_yolo_overlay()
        except Exception:
            pass
        try:
            self.status_lab.setText("")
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

    def _on_start_toggled(self, on: bool):
        if bool(on):
            self._start()
        else:
            self._stop()

    def _start(self):
        if self._running:
            return
        self._running = True
        self._start_ts = time.time()
        self._tick_index = 0
        self._focused_hwnd = 0
        self._target_count = self._parse_test_count()
        self._stat_total = 0
        self._stat_success = 0
        self._stat_fail = 0
        self._stat_cost_s = 0.0
        self.term_view.clear()
        self._term_has_content = False
        self._refresh_settings_view()
        self._append_term(_afd('yTBrQ1mjYerN/k/dh3dGX/0h'))


        try:
            if self._template_index is None or len(self._template_index) <= 0:
                self._build_template_index(show_progress=False)
        except Exception:
            pass


        try:
            _sd_p = self._settings
            _hwnd_p = 0
            if _sd_p is not None:
                try:
                    _rec_mode_for_prewarm = ""
                    try:
                        _rec_mode_for_prewarm = _canon_choice(_sd_p.rec_mode_combo.currentText(), _REC_MODES)
                    except Exception:
                        try:
                            _rec_mode_for_prewarm = _canon_choice(_sd_p.mode_combo.currentText(), _REC_MODES)
                        except Exception:
                            _rec_mode_for_prewarm = ""
                    if _rec_mode_for_prewarm == _afd('yRxlQ3GYb+3q/nv5'):
                        _script_p = None
                        try:
                            if callable(getattr(_sd_p, _afd('c/+I1JdY/RoleqoT'), None)):
                                _script_p = _sd_p._script_name()
                        except Exception:
                            _script_p = None
                        if not _script_p:
                            try:
                                if callable(getattr(_sd_p, _afd('c+2I0pde7Bo8dLUdB66iwA3aKvOW'), None)):
                                    _script_p = _sd_p._active_workflow_name()
                            except Exception:
                                _script_p = None
                        from mainapp.zujian.window_binding import dialog_target_hwnd
                        _hwnd_p = dialog_target_hwnd(_sd_p)
                except Exception:
                    _hwnd_p = 0
            if int(_hwnd_p) > 0:
                from mainapp.worker.capture import wgc_capture
                wgc_capture.ensure_stream_ready(int(_hwnd_p), timeout_s=1.5)
        except Exception:
            pass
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
            rec_mode = _canon_choice(sd.mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        if str(rec_mode) == _afd('yRxlQ3GYb+3q/nv5'):
            return
        bound_hwnd = 0
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd, bring_window_to_front
        except Exception:
            return
        try:
            bound_hwnd = int(dialog_target_hwnd(sd) or 0)
        except Exception:
            bound_hwnd = 0
        if int(bound_hwnd or 0) <= 0:
            return
        try:
            if int(self._focused_hwnd or 0) == int(bound_hwnd):
                return
        except Exception:
            pass
        if callable(bring_window_to_front):
            try:
                bring_window_to_front(int(bound_hwnd))
            except Exception:
                pass
        self._focused_hwnd = int(bound_hwnd)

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
            if self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        try:
            btn = getattr(self, _afd('TviF+Y1c6Dc/'), None)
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
                btn.setText(_afd('yTBrQ1mj'))
            except Exception:
                pass
        try:
            self._hide_yolo_overlay()
        except Exception:
            pass
        self._append_term(_afd('yQ13QFOKYerN/k/dh3dGX/0h'))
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
            self._append_term(_afd('yjlgTlG9b/TM/UfN'))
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

    def _separator_line(self):
        try:
            w = int(self.term_view.viewport().width())
        except Exception:
            w = 0
        if w <= 0:
            return _afd('AQ==') * 60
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
                    line_w = int(fm.horizontalAdvance(_afd('AQ==') * mid))
                except Exception:
                    line_w = mid * 7
                if line_w <= avail:
                    best = mid
                    lo = mid + 1
                else:
                    hi = mid - 1
            return _afd('AQ==') * best
        except Exception:
            return _afd('AQ==') * 60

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

        changed = False
        lines = text.splitlines()
        for i, line in enumerate(lines):
            s = str(line or "")
            if len(s) >= 10 and (set(s) <= {_afd('AQ==')}):
                if s != new_sep:
                    lines[i] = new_sep
                    changed = True
        if not changed:
            return
        try:
            self.term_view.setPlainText(_afd('Jg==').join(lines))
        except Exception:
            return
        if sb is None:
            return
        if at_bottom:
            try:
                self._scroll_to_bottom()
            except Exception:
                pass
            return
        try:
            sb.setValue(int(ratio * float(sb.maximum())))
        except Exception:
            pass

    def _scroll_to_bottom(self):
        c = self.term_view.textCursor()
        c.movePosition(QTextCursor.End)
        self.term_view.setTextCursor(c)
        try:
            self.term_view.ensureCursorVisible()
        except Exception:
            pass

    def _append_term(self, text: str):
        s = str(text or "")
        if not s:
            return
        try:
            self.term_view.appendPlainText(s)
        except Exception:
            pass

    def _update_status_label(self):
        try:
            self.status_lab.setText("")
        except Exception:
            pass

    def _load_initial_interval_ms(self):
        return 5

    def _parse_test_interval_ms(self):
        try:
            s = _xeff1(getattr(self, _afd('ReKfw4xe6CkUfqMfFQ=='), None)).strip()
            if not s:
                return 5
            s2 = re.sub(_afd('d9K3wqIF1G4='), "", s)
            v = int(s2)
            return max(0, int(v))
        except Exception:
            return 5

    def _parse_test_count(self):
        try:
            s = _xeff1(getattr(self, _afd('T+OeyIp37CEibw=='), None)).strip()
        except Exception:
            s = ""
        if not s:
            return None
        try:
            s2 = re.sub(_afd('d9K3wqIF1G4='), "", s)
            v = int(s2) if s2 else 0
        except Exception:
            return None
        v = int(v)
        if v <= 0:
            return None
        return int(v)

    def _request_stop(self):
        try:
            btn = getattr(self, _afd('TviF+Y1c6Dc/'), None)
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
                        btn.setText(_afd('yTBrQ1mj'))
                    except Exception:
                        pass
            except Exception:
                pass
        self._stop()

    def _on_interval_changed(self):
        try:
            interval_ms = int(self._parse_test_interval_ms())
        except Exception:
            interval_ms = 200
        try:
            self._timer.setInterval(int(interval_ms))
        except Exception:
            pass
        try:
            self._refresh_settings_view()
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

        rec_mode = ""
        reverse = False
        rng = ""
        bound_hwnd = ""
        img_lines = []

        try:
            rec_mode = _canon_choice(sd.mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        try:
            reverse = bool(sd.reverse_judge_cb.isChecked())
        except Exception:
            reverse = False
        try:
            rng = str(sd.rec_range_edit.text() or "")
        except Exception:
            rng = ""

        try:
            imgs = list(getattr(sd, _afd('c+WGx5lN+g=='), []) or [])
        except Exception:
            imgs = []
        for it in list(imgs or []):
            if not isinstance(it, dict):
                continue
            name = str(it.get(_afd('Qu2Gww=='), "") or "")
            base, sim = _split_name_similarity(name)
            if not base:
                base = name
            img_lines.append(f"- {base}  阈值:{sim}%")

        if str(rec_mode) == _afd('yRxlQ3GYb+3q/nv5'):
            try:
                from mainapp.zujian.window_binding import dialog_target_hwnd
            except Exception:
                dialog_target_hwnd = None
            if dialog_target_hwnd is not None:
                try:
                    bound_hwnd = str(dialog_target_hwnd(sd))
                except Exception:
                    bound_hwnd = ""
        else:
            try:
                from mainapp.zujian.window_binding import dialog_target_hwnd
            except Exception:
                dialog_target_hwnd = None
            if dialog_target_hwnd is not None:
                try:
                    hwnd_val = int(dialog_target_hwnd(sd) or 0)
                except Exception:
                    hwnd_val = 0
                if hwnd_val > 0:
                    bound_hwnd = str(hwnd_val)

        try:
            interval_ms = str(int(self._parse_test_interval_ms()))
        except Exception:
            interval_ms = ""

        lines = []
        lines.append(f"识别模式: {rec_mode}")
        lines.append(f"反向判断: {'是' if reverse else '否'}")
        lines.append(f"识别范围: {rng}")
        if bound_hwnd:
            lines.append(f"绑定窗口: {bound_hwnd}")

        yolo_on = False
        try:
            yolo_on = bool(sd._yolo_engine_on())
        except Exception:
            try:
                yolo_on = (_afd('dcOn6Q==') in str(sd.shot_mode_combo.currentText()
                                    or ""))
            except Exception:
                yolo_on = False
        if yolo_on:
            lines.append(_afd('xCNtQ3aDbPne/VT4W+KU+B77rTZS+xN2'))
            try:
                lines.append(f"YOLO模型: {sd.yolo_model_combo.currentText() or ''}")
            except Exception:
                pass
            try:
                lines.append(f"置信度: {int(sd.yolo_conf_spin.value())}%")
            except Exception:
                pass
            try:
                _sel = [str(c) for c in (sd._yolo_selected_classes() or [])]
            except Exception:
                _sel = []
            lines.append(_afd('yxdFQF6vbvTw/k/dW+I=') + (_afd('AKw=').join(_sel) if _sel else _afd('yQlDT32AbvTw/k/d')))
            try:
                _o = _xc6f9(sd)
                _on = [nm for nm, k in ((_afd('yz1QQ3aDb+TN'), _afd('TuOT')), (_afd('yz1QQ26l'), _afd('Qu2Gww==')),
                                        (_afd('yzFFQkGJbP/t'), _afd('T+OFwA==')), (_afd('yQlDT32Abt7l/Wfx'), _afd('TeCH')),
                                        (_afd('yT1kQ0e9bMrr/k3W'), _afd('Q/qO1JJJ8A==')))
                       if bool(_o.get(k))]
                lines.append(_afd('yhRVQVqSb9DD/VnqW+I=') + (_afd('AKw=').join(_on) if _on else _afd('yDRmQGaWbuHx')))
            except Exception:
                pass
        else:
            lines.append(f"模板数量: {len(list(getattr(sd, '_images', []) or [])) if sd is not None else 0}")
            if img_lines:
                lines.append(_afd('yiRKQGOXbM3c82beWw=='))
                lines.extend(img_lines)
        lines.append(f"测试间隔: {interval_ms}ms")
        return _afd('Jg==').join(lines)

    def _set_preview_image(self, pm: QPixmap | None):
        self._preview_source = pm
        if pm is None:
            try:
                self.preview_label.setPixmap(QPixmap())
            except Exception:
                pass
            try:
                self.preview_label.setText(_afd('yhZpQGmIYOfP82D+'))
            except Exception:
                pass
            return
        try:
            self.preview_label.setText("")
        except Exception:
            pass
        self._refresh_preview_scaled()

    def _refresh_preview_scaled(self):
        pm = self._preview_source
        if pm is None:
            return
        try:
            self.preview_label.setPixmap(pm)
        except Exception:
            pass
        try:
            self.preview_label.adjustSize()
        except Exception:
            pass



    def _update_yolo_screen_overlay(self, region_img, region_rect,
                                    rec_mode, bound_hwnd,
                                    dets, opts) -> None:
        




        if not bool((opts or {}).get(_afd('Q/qO1JJJ8A=='), False)):
            self._hide_yolo_overlay()
            return
        if not dets:

            self._hide_yolo_overlay()
            return
        screen_rect = None
        try:
            if str(rec_mode) == _afd('yRxlQ3GYb+3q/nv5') and int(bound_hwnd or 0) > 0:
                cr = _get_client_rect_screen(int(bound_hwnd))
                if cr is not None and (not cr.isEmpty()):
                    screen_rect = QRect(int(cr.left()) + int(region_rect.left()),
                                        int(cr.top()) + int(region_rect.top()),
                                        int(region_rect.width()),
                                        int(region_rect.height()))
            else:
                screen_rect = QRect(region_rect)
        except Exception:
            screen_rect = None
        if screen_rect is None or screen_rect.isEmpty():
            self._hide_yolo_overlay()
            return
        try:
            dpr = _x20bb(int(screen_rect.left()), int(screen_rect.top()))
            qx, qy = _xace1(int(screen_rect.left()),
                                    int(screen_rect.top()))
            geo = QRect(int(round(qx)), int(round(qy)),
                        max(1, int(round(int(screen_rect.width()) * dpr))),
                        max(1, int(round(int(screen_rect.height()) * dpr))))
        except Exception:
            self._hide_yolo_overlay()
            return
        if self._yolo_overlay is None:
            try:
                self._yolo_overlay = _YoloResultOverlay()
            except Exception:
                self._yolo_overlay = None
                return


        need_excl = (str(rec_mode) != _afd('yRxlQ3GYb+3q/nv5'))
        try:
            shown = bool(self._yolo_overlay.set_result(
                geo, dets, opts, require_exclusion=need_excl))
        except Exception:
            shown = False
        if not shown and not bool(getattr(self, _afd('c/WEypF35jMuaasXGJ261iDaLvo='), False)):
            self._yolo_overlay_warned = True
            try:
                self._append_term(_afd('ygN7QVqSs2USVIs5QSV2JLQq13hGsGhMrmpzGBmMM6Dvqi/CxO4oBt1R8gsWkS0YpiwOEUzADu+ukW+T5HEkIP8='))
            except Exception:
                pass

    def _hide_yolo_overlay(self) -> None:
        ov = getattr(self, _afd('c/WEypF35jMuaasXGA=='), None)
        if ov is None:
            return
        try:
            ov.clear_result()
        except Exception:
            pass

    def _destroy_yolo_overlay(self) -> None:
        ov = getattr(self, _afd('c/WEypF35jMuaasXGA=='), None)
        self._yolo_overlay = None
        if ov is None:
            return
        try:
            ov.hide()
            ov.deleteLater()
        except Exception:
            pass

    def _on_tick(self):
        if not bool(self._running):
            return
        self._tick_index += 1
        if self._tick_index % 8 == 1:
            self._refresh_settings_view()
            self._update_status_label()
        result, cost_s = self._run_recognition_once_measured()
        try:
            self._stat_total += 1
        except Exception:
            pass
        try:
            self._stat_cost_s += max(0.0, float(cost_s))
        except Exception:
            pass
        try:
            head = str(result or "").splitlines()[0].strip()
        except Exception:
            head = ""
        ok = (_afd('xQxxTkGv') in head) and (_afd('yShaTkqN') not in head)
        try:
            if ok:
                self._stat_success += 1
            else:
                self._stat_fail += 1
        except Exception:
            pass

        try:
            if self._term_has_content:
                self._append_term(self._separator_line())
            self._append_term(result)
            self._term_has_content = True
        except Exception:
            pass
        try:
            if self._target_count is not None and int(self._tick_index) >= int(self._target_count):
                self._request_stop()
        except Exception:
            pass
        try:
            if bool(self._running) and (self._target_count is None or int(self._tick_index) < int(self._target_count)):
                self._timer.start(int(self._timer.interval()))
        except Exception:
            pass

    def _run_recognition_once_measured(self) -> tuple[str, float]:
        t0 = time.perf_counter()
        try:
            result = self._run_recognition_once()
        finally:
            t1 = time.perf_counter()
        return (str(result), max(0.0, float(t1) - float(t0)))

    def _load_templates(self):
        sd = self._settings
        if sd is None:
            return []
        self._last_template_error = None
        img_items = []
        try:
            ni = getattr(sd, _afd('c+KEwpt34DEudg=='), None)
        except Exception:
            ni = None
        try:
            params = getattr(ni, _afd('XO2Zx5Nb'), None) if ni is not None else None
        except Exception:
            params = None
        if isinstance(params, dict):
            raw = params.get(_afd('yRdVQXevbM3c82be'), [])
            if isinstance(raw, list):
                for it in list(raw or []):
                    if isinstance(it, dict):
                        img_items.append(it)
        if not img_items:
            try:
                imgs = list(getattr(sd, _afd('c+WGx5lN+g=='), []) or [])
            except Exception:
                imgs = []
            for it in list(imgs or []):
                if isinstance(it, dict):
                    img_items.append(it)
        out = []
        try:
            import cv2
        except Exception as e:
            self._last_template_error = f"OpenCV 导入失败: {e}"
            return []
        # 模板预处理缓存: 本方法在"找图识别测试"里**每个 tick 都调一次**, 老实现每次
        # 都把每张模板 PNG 重新解码 + 转 BGR + 转灰度 —— 批量截图动辄几十上百张模板时,
        # 光是这一项就 10~80ms/tick (比真正的匹配还贵)。这里按
        # (路径, mtime_ns, size, 名字, 阈值) 缓存处理结果, 文件没变就直接复用。
        _tpl_cache = getattr(self, '_tpl_load_cache', None)
        if not isinstance(_tpl_cache, dict):
            _tpl_cache = {}
            try:
                self._tpl_load_cache = _tpl_cache
            except Exception:
                pass
        for it in list(img_items or []):
            if not isinstance(it, dict):
                continue
            name = str(it.get(_afd('Qu2Gww=='), "") or "").strip()
            base, sim = _split_name_similarity(name)
            if not base:
                base = name
            pm = None
            _cache_key = None
            saved_path = str(it.get(_afd('X+2dw5p3+SQ/cw=='), "") or "").strip()
            file_mtime_ns = 0
            file_size = 0
            if saved_path:
                if not os.path.exists(saved_path):
                    if not self._last_template_error:
                        self._last_template_error = f"模板文件不存在: {saved_path}"
                    continue
                try:
                    st = os.stat(saved_path)
                    file_mtime_ns = int(st.st_mtime_ns)
                    file_size = int(st.st_size)
                except Exception:
                    file_mtime_ns = 0
                    file_size = 0
                _cache_key = None
                if saved_path and int(file_mtime_ns):
                    try:
                        _cache_key = (str(saved_path), int(file_mtime_ns), int(file_size),
                                      str(name), int(sim))
                        _hit_tpl = _tpl_cache.get(_cache_key)
                        if isinstance(_hit_tpl, dict):
                            out.append(dict(_hit_tpl))
                            continue
                    except Exception:
                        _cache_key = None
                try:
                    pm = QImage(saved_path)
                    if pm.isNull():
                        pm = None
                except Exception:
                    pm = None
                if pm is None:
                    if not self._last_template_error:
                        self._last_template_error = f"模板加载失败: {saved_path}"
            if pm is None:
                pm = it.get(_afd('XOWTy59Y'), None)
            if pm is None:
                continue
            try:
                img = pm if isinstance(pm, QImage) else pm.toImage()
            except Exception:
                img = None
            if img is None or img.isNull():
                continue
            bgr = _qimage_to_bgr(img)
            if bgr is None:
                continue
            try:
                gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            except Exception:
                continue

            mask = None
            try:
                if img.hasAlphaChannel():
                    a_img = img.convertToFormat(QImage.Format_ARGB32)
                    _w = int(a_img.width())
                    _h = int(a_img.height())
                    if _w > 0 and _h > 0:
                        _ptr = a_img.bits()
                        if hasattr(_ptr, _afd('X+mf1ZdS7A==')):
                            try:
                                _ptr.setsize(a_img.sizeInBytes())
                            except Exception:
                                pass
                        import numpy as _np
                        _arr = _np.frombuffer(_ptr, dtype=_np.uint8).reshape(
                            (int(_h), int(a_img.bytesPerLine() // 4), 4))[:, :_w, :]
                        _alpha = _arr[:, :, 3]
                        if int(_alpha.min()) < 250:
                            mask = _np.where(_alpha >= 100, 255, 0).astype(_np.uint8)
            except Exception:
                mask = None


            if mask is not None:
                try:
                    import numpy as _np
                    _keep = mask > 0
                    if bool(_keep.any()):
                        _mean = bgr[_keep].mean(axis=0).astype(_np.uint8)
                        bgr = bgr.copy()
                        bgr[~_keep] = _mean
                        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
                except Exception:
                    pass
            _tpl_item = {
                _afd('Qu2Gww=='): base,
                _afd('WOSZw41A5ikv'): float(max(0, min(100, int(sim)))) / 100.0,
                _afd('S/6K3w=='): gray,
                _afd('TuuZ'): bgr,
                _afd('Qe2YzQ=='): mask,
                _afd('XO2fzg=='): saved_path,
                _afd('QfiCy5t35zY='): int(file_mtime_ns),
                _afd('X+WRww=='): int(file_size),
            }
            out.append(_tpl_item)
            if _cache_key is not None:
                try:
                    if len(_tpl_cache) > 256:
                        _tpl_cache.clear()
                    _tpl_cache[_cache_key] = dict(_tpl_item)
                except Exception:
                    pass
        return out

    def _build_template_index(self, *, show_progress: bool = True, progress_parent=None):
        





        try:
            from mainapp.worker.shibiecesi.template_index import TemplateIndex
        except Exception:
            self._template_index = None
            return
        templates = self._load_templates()
        if not templates:
            self._template_index = None
            return
        idx = TemplateIndex()
        total = max(1, len(templates))
        dlg = None
        try:
            if show_progress:
                try:
                    from PySide6.QtWidgets import QProgressDialog, QApplication
                    parent = progress_parent if progress_parent is not None else self
                    dlg = QProgressDialog(
                        f"正在提取图片指纹特征… (0/{total})",
                        _afd('yQN9QEig'), 0, total, parent,
                    )
                    dlg.setWindowTitle(_afd('yQZLTkOVbf3m'))
                    dlg.setAutoClose(False)
                    dlg.setAutoReset(False)
                    dlg.setMinimumDuration(0)
                    try:
                        dlg.setWindowModality(parent.windowModality() if parent is not None else 0)
                    except Exception:
                        pass
                    dlg.show()
                    QApplication.processEvents()
                except Exception:
                    dlg = None
        except Exception:
            dlg = None

        def _cb(done, _tot):
            try:
                if dlg is not None:
                    dlg.setValue(int(done))
                    dlg.setLabelText(f"正在提取图片指纹特征… ({done}/{total})")
                    QApplication.processEvents()
            except Exception:
                pass

        try:
            from mainapp.worker.shibiecesi.template_index import build_index_for_node
            build_index_for_node(idx, templates, progress_callback=_cb)
        except Exception:
            pass
        self._template_index = idx
        try:
            if dlg is not None:
                dlg.setValue(total)
                QApplication.processEvents()
                dlg.close()
        except Exception:
            pass

    def _run_recognition_once(self):
        sd = self._settings
        if sd is None:
            return _afd('yhBBQUW5bOvR82nIhn9jUPgjrhFQ')

        try:
            rec_mode = _canon_choice(sd.mode_combo.currentText(), _REC_MODES)
        except Exception:
            rec_mode = ""
        try:
            reverse = bool(sd.reverse_judge_cb.isChecked())
        except Exception:
            reverse = False
        try:
            rng_text = str(sd.rec_range_edit.text() or "")
        except Exception:
            rng_text = ""

        r = _parse_rect(rng_text)
        if r is None:
            return _afd('xCNtQ3aDYcnI/lzChXp3UPsO')



        yolo_engine = False
        try:
            yolo_engine = bool(sd._yolo_engine_on())
        except Exception:
            try:
                yolo_engine = (_afd('dcOn6Q==') in str(sd.shot_mode_combo.currentText()
                                             or ""))
            except Exception:
                yolo_engine = False

        templates = []
        if not yolo_engine:
            templates = self._load_templates()
            if not templates:
                err = str(getattr(self, _afd('c+CK1Yp3/SAma6sXFaeS0iDGJOw='), None) or "").strip()
                if err:
                    return err
                return _afd('yhBBTlCWbvjl/W/Xh19yUskKrBd08TFnxCNcQ2KAbN71/E7xiW1LUtofozBN+TBTyDRGQEmTbM/rNCH+yydWCboz+HtDj2lFrGlXBhiAKKPWpCLt3yVEMA==')

        bound_hwnd = 0
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd
        except Exception:
            dialog_target_hwnd = None

        if dialog_target_hwnd is not None:
            try:
                bound_hwnd = int(dialog_target_hwnd(sd) or 0)
            except Exception:
                bound_hwnd = 0

        rect = None
        x, y, w, h = r
        # 识别范围里那串 x,y,w,h 到底是"屏幕坐标"还是"客户区相对坐标", 过去完全取决于
        # 这张卡片有没有绑定窗口 —— 而框选器只在**框选当时**能拿到绑定窗口时才把屏幕
        # 坐标减成客户区坐标。于是"先框选、后绑定窗口"的卡片里躺着一串屏幕坐标, 运行时
        # 却被再加一次客户区原点: 抓图整体偏了一个窗口原点, 用户看到的就是"模板明明在
        # 那儿却永远报未找到匹配图片"。这里统一交给 rect_space 归一, 并且:
        #   · 超出客户区 -> 明确报错 (不再默默 clip 出一块尺寸不对的图);
        #   · 没记录坐标系又只在"屏幕坐标"下说得通 -> 按屏幕坐标用并提示。
        try:
            from mainapp.worker.capture import rect_space as _rs
        except Exception:
            _rs = None
        _space = ''
        try:
            _space = str(getattr(sd, '_rec_range_space', '') or '')
        except Exception:
            _space = ''
        if (not _space) and _rs is not None:
            try:
                _ni = getattr(sd, '_node_item', None)
                _pr = getattr(_ni, 'params', None) if _ni is not None else None
                if isinstance(_pr, dict):
                    _space = str(_pr.get(_rs.PARAM_REC_SPACE, '') or '')
            except Exception:
                _space = ''
        _client_xywh = None
        if int(bound_hwnd or 0) > 0:
            _cr = _get_client_rect_screen(int(bound_hwnd))
            if _cr is None or _cr.isEmpty():
                return _afd('yhtLQE29Ycv8/kjghnlcUvwurDRk+wJeySJJQHafbMnx')
            _client_xywh = (int(_cr.left()), int(_cr.top()),
                            int(_cr.width()), int(_cr.height()))
        _space_note = ''
        _space_used = ''
        if str(rec_mode) == _afd('yRxlQ3GYb+3q/nv5'):
            if int(bound_hwnd or 0) <= 0:
                return _afd('yRxlQ3GYb+3q/nv5iF5NUtc8rCVi+yNnyyZ8Q3GL')
            rect = QRect(int(x), int(y), int(w), int(h))
        elif _rs is not None:
            _norm = _rs.normalize_to_screen(int(x), int(y), int(w), int(h),
                                           client_xywh=_client_xywh, space=_space)
            if not _norm.get('ok'):
                return '识别范围坐标系不对: ' + str(_norm.get('message') or '')
            _sx, _sy, _sw, _sh = _norm['rect']
            rect = QRect(int(_sx), int(_sy), int(_sw), int(_sh))
            _space_note = str(_norm.get('warning') or '')
            _space_used = str(_norm.get('space') or '')
        elif _client_xywh is not None:
            rect = QRect(int(_client_xywh[0] + x), int(_client_xywh[1] + y), int(w), int(h))
            try:
                clip = QRect(int(_client_xywh[0]), int(_client_xywh[1]),
                             int(_client_xywh[2]), int(_client_xywh[3]))
                rect = rect.intersected(clip)
            except Exception:
                pass
        else:
            rect = QRect(int(x), int(y), int(w), int(h))

        if rect is None or rect.isEmpty():
            return _afd('xCNtQ3aDYcnI/lzCh1VtUcc8')

        # 前台模式抓的是**桌面合成画面**: 本软件自己的窗口压在上面就会被原样抓进来。
        # 先判遮挡, 被自己挡住时改走目标窗口自身的抓法 (WGC, 与后台模式同一支), 拿不到
        # 就明确报错 —— 绝不静默抓一块"我们自己的窗口"再去报"未找到匹配图片"。
        _occl_note = ''
        region_img = None
        if str(rec_mode) != _afd('yRxlQ3GYb+3q/nv5'):
            try:
                from mainapp.worker.capture import occlusion as _occ
                _alt, _occl_info = _occ.capture_region_avoiding_self(
                    (int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())),
                    target_hwnd=int(bound_hwnd or 0), client_xywh=_client_xywh)
            except Exception:
                _alt, _occl_info = None, {}
            try:
                _alt_null = bool(_alt is None or _alt.isNull())
            except Exception:
                _alt_null = True
            if not _alt_null:
                region_img = _alt
                _occl_note = ('注意: 识别范围被本软件窗口挡住 (%s), 已自动改用目标窗口自身抓图。'
                              % str(_occl_info.get('occluders') or ''))
            elif _occl_info.get('occluded'):
                return ('识别范围被本软件自己的窗口挡住了: %s\n'
                        '请把「找图识别测试」/「图片识别设置」窗口移开这块区域, '
                        '或勾选「绑定目标窗口」后重试 (绑定后会自动改用窗口自身抓图, 不受遮挡影响)。'
                        % str(_occl_info.get('occluders') or ''))
        if str(rec_mode) == _afd('yRxlQ3GYb+3q/nv5') and int(bound_hwnd or 0) > 0:


            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                region_img = capture_client_region(int(bound_hwnd), int(x), int(y), int(w), int(h))
            except Exception:
                region_img = None
            if (region_img is None
                    or getattr(region_img, _afd('Rf+l05JE'), lambda: True)()):

                client_img = _capture_window_client_image(int(bound_hwnd))
                if client_img is not None and (not client_img.isNull()):
                    try:
                        off_x, off_y = 0, 0
                        if _is_capture_full_window_image(int(bound_hwnd),
                                                         int(client_img.width()),
                                                         int(client_img.height())):
                            off = _client_to_window_offset(int(bound_hwnd),
                                                           int(client_img.width()),
                                                           int(client_img.height()))
                            if off is None:
                                off = (0, 0)
                            off_x, off_y = int(off[0]), int(off[1])
                        fx = int(x) + off_x
                        fy = int(y) + off_y
                        clip = QRect(0, 0, int(client_img.width()), int(client_img.height()))
                        want = QRect(int(fx), int(fy), int(w), int(h)).intersected(clip)
                    except Exception:
                        want = QRect()
                    if want.isValid() and (not want.isEmpty()):
                        try:
                            region_img = client_img.copy(want)
                        except Exception:
                            region_img = None

        if region_img is None:
            if str(rec_mode) == _afd('yRxlQ3GYb+3q/nv5') and int(bound_hwnd or 0) > 0:




                client_rect = _get_client_rect_screen(int(bound_hwnd))
                if client_rect is None or client_rect.isEmpty():
                    return _afd('yhtLQE29Ycv8/kjghnlcUvwurDRk+wJeySJJQHafbMnx')
                grab_rect = QRect(int(client_rect.left()) + int(x),
                                  int(client_rect.top()) + int(y),
                                  int(w), int(h))
                try:
                    clip = QRect(int(client_rect.left()), int(client_rect.top()),
                                 int(client_rect.width()), int(client_rect.height()))
                    grab_rect = grab_rect.intersected(clip)
                except Exception:
                    pass
                if grab_rect.isEmpty():
                    return _afd('xCNtQ3aDYcnI/lzCiXRIUtUOrCVi+yNnyyZ8Q3GLbOvp/U/BhE53WO44ozFE9wpwyhpbQF+uYMXC82jwhEpmX943rgVH')
                region_img = _grab_region_image(grab_rect)
            else:
                region_img = _grab_region_image(rect)
        if region_img is None:
            return _afd('ygRBQ2WWbOH683PT')
        try:
            if callable(getattr(region_img, _afd('Rf+l05JE'), None)) and region_img.isNull():
                return _afd('ygRBQ2WWbf3x/G7M')
        except Exception:
            pass

        if yolo_engine:
            mt = _x9c35(sd, region_img)
        elif (getattr(getattr(sd, "_node_item", None), "params", None) or {}).get("原图精确匹配") is True:
            from mainapp.script_engine import color_match
            mt = color_match.match(region_img, templates)
        else:
            mt = _match_templates(region_img, templates, index=getattr(self, _afd('c/iOy45E6DEuRK4YBae1'), None))
        if isinstance(mt, dict) and mt.get(_afd('Sf6ZyYw=')):
            try:
                self._hide_yolo_overlay()
            except Exception:
                pass
            return str(mt.get(_afd('Sf6ZyYw=')))

        yolo_opts = _xc6f9(sd) if yolo_engine else None
        yolo_dets = _xa060(mt) if yolo_engine else []
        if yolo_engine and yolo_opts is not None \
                and not bool(yolo_opts.get(_afd('TeCH'), True)):
            yolo_dets = list(yolo_dets)[:1]

        try:
            if yolo_engine and yolo_opts is not None:
                self._update_yolo_screen_overlay(region_img, rect, rec_mode,
                                                 bound_hwnd, yolo_dets,
                                                 yolo_opts)
            else:
                self._hide_yolo_overlay()
        except Exception:
            pass
        best_hit = mt.get(_afd('TumY0qFA4DE='), None) if isinstance(mt, dict) else None
        best_any = mt.get(_afd('TumY0qFJ5zw='), None) if isinstance(mt, dict) else None
        hits = mt.get(_afd('ROWf1Q=='), None) if isinstance(mt, dict) else None
        if not isinstance(hits, list):
            hits = []

        ts = time.strftime(_afd('CcTRg7MSrBY='), time.localtime())
        raw_ok = bool(hits)
        ok = (not raw_ok) if reverse else raw_ok
        mark = _afd('zhB4') if ok else _afd('zhB8')
        # 坐标系/遮挡这两类"不是匹配算法的问题"必须显式说出来, 否则用户只会看到
        # "未找到匹配图片"然后一直调阈值 (现场就是这么被误导的)。
        _notes = ''
        try:
            if _space_note:
                _notes += _afd('Jg==') + _space_note
            if _occl_note:
                _notes += _afd('Jg==') + _occl_note
        except Exception:
            _notes = ''

        def _fmt_score_threshold_line(score: float, threshold: float, label: str) -> str:
            try:
                s = float(score)
            except Exception:
                s = 0.0
            try:
                t = float(threshold)
            except Exception:
                t = 1.0
            return f"{label}: {s * 100.0:.6f}%  阈值: {t * 100.0:.6f}%  (score={s:.8f}, threshold={t:.8f})"

        if not raw_ok:

            if yolo_engine and yolo_opts is not None and yolo_dets:

                try:
                    px = _x7c17(region_img, yolo_dets, yolo_opts)
                    self._set_preview_image(
                        px if px is not None else QPixmap.fromImage(region_img))
                except Exception:
                    pass
            elif isinstance(best_any, dict):
                try:
                    _arx, _ary, _arw, _arh = best_any.get(_afd('XumI0g=='), (0, 0, 0, 0))
                    if int(_arw) > 0 and int(_arh) > 0:
                        _pm = QPixmap.fromImage(region_img)
                        _draw = QPixmap(_pm)
                        _p = QPainter(_draw)
                        try:
                            _pen = QPen(QColor(255, 165, 0))
                            _pen.setWidth(2)
                            _p.setPen(_pen)
                            _p.drawRect(QRect(int(_arx), int(_ary), int(_arw), int(_arh)))
                        finally:
                            _p.end()
                        self._set_preview_image(_draw)
                except Exception:
                    try:
                        self._set_preview_image(QPixmap.fromImage(region_img))
                    except Exception:
                        pass
            else:
                try:
                    self._set_preview_image(QPixmap.fromImage(region_img))
                except Exception:
                    pass
            head = f"{ts}  {'通过' if ok else '失败'} {mark}"
            if reverse:
                head += f"  (原始:{'通过' if raw_ok else '失败'} 反向)"
            if best_any is None:
                if yolo_engine:
                    return head + _afd('Jg==') + _afd('yhBBQF2obMLx/FzYh2JKl3pRxDEahwAZkQIMG1DMNuSuoWFZh2FNUc0RozF1+wVWxABoQ2WcoA==') + _notes
                # 区分"真的没匹配上"和"根本没走到匹配": 粗筛一票否决 / 模板比识别范围还大,
                # 这两种都不该让用户去调阈值。
                _why = ''
                try:
                    _why = str(mt.get('no_hit_reason', '') or '') if isinstance(mt, dict) else ''
                except Exception:
                    _why = ''
                if _why == 'quick_reject':
                    try:
                        _why_txt = ('原因: 模板指纹粗筛直接排除了 (与同尺寸模板的指纹差异 %s 位 > %s 位)。'
                                    '这条只对"识别范围和模板同尺寸"才成立, 若这里出现说明两者确实同尺寸。'
                                    % (str(mt.get('min_hamming')), str(mt.get('reject_hamming'))))
                    except Exception:
                        _why_txt = '原因: 模板指纹粗筛直接排除了。'
                elif _why == 'template_larger_than_region':
                    try:
                        _why_txt = ('原因: 模板尺寸比识别范围还大, 根本放不进去 —— 模板 %s, 识别范围 %s。'
                                    '请检查「识别范围 / 图片范围」是否对得上。'
                                    % (', '.join(mt.get('oversize_templates') or []),
                                       str(mt.get('region_size') or '')))
                    except Exception:
                        _why_txt = '原因: 模板尺寸比识别范围还大。'
                elif _why == 'no_candidate':
                    _why_txt = '原因: 没有任何可用的候选模板 (模板列表为空或全部加载失败)。'
                else:
                    _why_txt = ''
                _body = _afd('yhBBQHeWbM37/kvPiEdAUskKrBd0')
                if _why_txt:
                    _body += _afd('Jg==') + _why_txt
                return head + _afd('Jg==') + _body + _notes
            try:
                score = float(best_any.get(_afd('X++E1Js='), 0.0) or 0.0)
            except Exception:
                score = 0.0
            try:
                threshold = float(best_any.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0)
            except Exception:
                threshold = 1.0
            detail = (
                f"最高相似度模板: {best_any.get('name', '')}\n"
                f"{_fmt_score_threshold_line(score, threshold, '最高相似度')}"
            )

            _extra = []
            try:
                _psr_v = float(best_any.get(_afd('XP+Z'), 0.0) or 0.0)
                if abs(_psr_v) > 1e-9:
                    _extra.append(f"PSR={_psr_v:.1f}")
            except Exception:
                pass
            try:
                _hog_v = float(best_any.get(_afd('ROOM'), 0.0) or 0.0)
                if abs(_hog_v) > 1e-9:
                    _extra.append(f"HOG相似度={_hog_v:.2f}")
            except Exception:
                pass
            try:
                _edge_v = float(best_any.get(_afd('SeiMww=='), 0.0) or 0.0)
                if abs(_edge_v) > 1e-9:
                    _extra.append(f"边缘重合={_edge_v:.2f}")
            except Exception:
                pass
            try:
                _arx2, _ary2, _arw2, _arh2 = best_any.get(_afd('XumI0g=='), (0, 0, 0, 0))
                if int(_arw2) > 0 and int(_arh2) > 0:
                    _extra.append(f"最相似位置=({int(_arx2)},{int(_ary2)}) {int(_arw2)}x{int(_arh2)}")
            except Exception:
                pass
            if _extra:
                detail += _afd('Jg==') + _afd('DKw=').join(_extra)
            return head + _afd('Jg==') + detail + _notes

        score = float(best_hit.get(_afd('X++E1Js='), 0.0) or 0.0) if isinstance(best_hit, dict) else 0.0
        threshold = float(best_hit.get(_afd('WOSZw41A5ikv'), 1.0) or 1.0) if isinstance(best_hit, dict) else 1.0

        rx, ry, rw, rh = best_hit.get(_afd('XumI0g=='), (0, 0, 0, 0)) if isinstance(best_hit, dict) else (0, 0, 0, 0)


        try:
            px = _x7c17(region_img, yolo_dets, yolo_opts) \
                if (yolo_engine and yolo_opts is not None) else None
            if px is None:
                pm = QPixmap.fromImage(region_img)
                draw = QPixmap(pm)
                p = QPainter(draw)
                try:
                    pen = QPen(QColor(255, 0, 0))
                    pen.setWidth(2)
                    p.setPen(pen)
                    p.drawRect(QRect(int(rx), int(ry), int(rw), int(rh)))
                finally:
                    p.end()
                px = draw
            self._set_preview_image(px)
        except Exception:
            try:
                self._set_preview_image(QPixmap.fromImage(region_img))
            except Exception:
                pass

        head = f"{ts}  {'通过' if ok else '失败'} {mark}"
        if reverse:
            head += f"  (原始:{'通过' if raw_ok else '失败'} 反向)"
        hit_name = str(best_hit.get(_afd('Qu2Gww=='), "") or "") if isinstance(best_hit, dict) else ""

        hit_in_rec = (int(x) + int(rx), int(y) + int(ry), int(rw), int(rh))
        hit_in_screen = None
        hit_in_bound = None
        if int(bound_hwnd or 0) > 0:
            hit_in_bound = hit_in_rec
            client_rect = _get_client_rect_screen(int(bound_hwnd))
            if client_rect is not None and (not client_rect.isEmpty()):
                hit_in_screen = (
                    int(client_rect.left()) + int(hit_in_rec[0]),
                    int(client_rect.top()) + int(hit_in_rec[1]),
                    int(hit_in_rec[2]),
                    int(hit_in_rec[3]),
                )
        else:
            if str(rec_mode) != _afd('yRxlQ3GYb+3q/nv5'):
                try:
                    hit_in_screen = (int(rect.left()) + int(rx), int(rect.top()) + int(ry), int(rw), int(rh))
                except Exception:
                    hit_in_screen = None

        lines = []
        hit_names = []
        try:
            hit_names = [str(it.get(_afd('Qu2Gww=='), "") or "") for it in list(hits or []) if isinstance(it, dict)]
        except Exception:
            hit_names = []
        hit_names = [n for n in hit_names if str(n).strip()]
        if not hit_names and hit_name.strip():
            hit_names = [hit_name.strip()]
        if hit_names:
            seen = set()
            uniq = []
            for n in hit_names:
                if n in seen:
                    continue
                seen.add(n)
                uniq.append(n)
            hit_names = uniq
        lines.append(f"命中图片: {', '.join(hit_names)}")
        if len(hit_names) > 1:
            lines.append(f"命中数量: {len(hit_names)}")
        lines.append(_fmt_score_threshold_line(score, threshold, _afd('yxdTQkKUbP/t')))

        if yolo_engine and yolo_dets:
            lines.append(f"检出目标: {len(yolo_dets)}")
            for _d in list(yolo_dets)[:12]:
                if not isinstance(_d, dict):
                    continue
                try:
                    _x1 = int(_d.get(_afd('VL0='), 0))
                    _y1 = int(_d.get(_afd('Vb0='), 0))
                    _x2 = int(_d.get(_afd('VL4='), 0))
                    _y2 = int(_d.get(_afd('Vb4='), 0))
                    lines.append(_afd('DKzGhoVVqT5xNfcQHOftl7o4yHtoqqWGUaCQ29JT9GkwZu4=').format(
                        str(_d.get(_afd('Qu2Gww=='), "") or ""),
                        float(_d.get(_afd('T+OFwA=='), 0.0) or 0.0) * 100.0,
                        _x1, _y1, int(_x2) - int(_x1), int(_y2) - int(_y1)))
                except Exception:
                    pass
        if hit_in_bound is not None:
            lines.append(f"命中范围(相对绑定窗口): x={int(hit_in_bound[0])}, y={int(hit_in_bound[1])}, w={int(hit_in_bound[2])}, h={int(hit_in_bound[3])}")
        if hit_in_screen is not None:
            lines.append(f"命中范围(屏幕坐标): x={int(hit_in_screen[0])}, y={int(hit_in_screen[1])}, w={int(hit_in_screen[2])}, h={int(hit_in_screen[3])}")

        detail = _afd('Jg==').join(lines)
        return head + _afd('Jg==') + detail + _notes
