from __future__ import annotations
import base64 as _afb
_afk = b'\x94!\xf5\xa7\xe1\xc1<T\xb3\x95`O\xe0s\xeb_\x87\xfcc,*\x90\xaf8'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from typing import Callable, Literal

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal, QObject
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QWidget


PickMode = Literal[_afd('906ZyJM='), _afd('5kSSzo6v'), _afd('50KHwoSvTzzc4Q==')]
MagnifierStyle = Literal[_afd('81Ocww=='), _afd('91Oa1JKpXT3B')]

_xde1e = QColor(0, 120, 255)

# 框选结果的坐标系标记 (与 mainapp/worker/capture/rect_space.py 的常量同值)。
# 不直接 import: 那个模块在 worker 包下, 这里保持"轻依赖", 免得给拾取器拖一堆导入。
_PICK_SPACE_CLIENT = '客户区'
_PICK_SPACE_SCREEN = '屏幕'
_x893b = 0.9
_x729a = 140
_xd9f3 = 320


@dataclass(frozen=True)
class PickedColor:
    pos: QPoint
    color: QColor
    hex_rgb: str


@dataclass(frozen=True)
class PickedRegion:
    rect: QRect
    image: QImage
    # rect 的坐标系: '客户区' = 已经减掉绑定窗口客户区原点; '屏幕' = 原样屏幕坐标。
    # 为什么要带上: 识别范围/图片范围存的只是一串 x,y,w,h, 运行时却按"有没有绑定窗口"
    # 决定加不加客户区原点 —— 框选时没绑、运行时有绑, 就会多加一次偏移, 抓图整体错位
    # 却只报"未找到匹配图片"。有了这个标记就能把坐标系钉死。
    space: str = ''


def _get_client_rect_screen(hwnd: int) -> QRect | None:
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


def _x61ee(hwnd: int) -> QRect | None:
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        ok = bool(user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)))
        if not ok:
            return None
        left = int(rect.left)
        top = int(rect.top)
        right = int(rect.right)
        bottom = int(rect.bottom)
        if right <= left or bottom <= top:
            return None
        return QRect(left, top, right - left, bottom - top)
    except Exception:
        return None


def _bring_window_to_front(hwnd: int) -> None:
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return
    try:
        user32 = ctypes.windll.user32
        if bool(user32.IsIconic(wintypes.HWND(hwnd))):
            user32.ShowWindow(wintypes.HWND(hwnd), 9)
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        user32.BringWindowToTop(wintypes.HWND(hwnd))
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        user32.SetForegroundWindow(wintypes.HWND(hwnd))
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOACTIVATE = 0x0010
        HWND_TOPMOST = -1
        HWND_NOTOPMOST = -2
        user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_TOPMOST), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_NOTOPMOST), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    except Exception:
        pass


def _clip_cursor_to_rect(rect: QRect | None) -> None:
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return
    if rect is None:
        try:
            user32.ClipCursor(None)
        except Exception:
            pass
        return
    try:
        r = rect.normalized()
    except Exception:
        return
    try:
        w = int(r.width())
        h = int(r.height())
    except Exception:
        return
    if w <= 0 or h <= 0:
        return
    try:
        rc = wintypes.RECT()
        rc.left = int(r.left())
        rc.top = int(r.top())
        rc.right = int(r.right() + 1)
        rc.bottom = int(r.bottom() + 1)
        user32.ClipCursor(ctypes.byref(rc))
    except Exception:
        pass


def _x0996(rects: list[QRect]) -> QRect:
    if not rects:
        return QRect(0, 0, 1, 1)
    out = QRect(rects[0])
    for r in rects[1:]:
        out = out.united(r)
    return out




class _x6a44(ctypes.Structure):
    _fields_ = [(_afd('90Omzpuk'), wintypes.DWORD), (_afd('5kK4yI+oSDvB'), wintypes.RECT),
                 (_afd('5kKiyJOq'), wintypes.RECT), (_afd('8Fazy4CmTw=='), wintypes.DWORD)]


def _x0140() -> QPoint:
    
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return QPoint(int(pt.x), int(pt.y))


def _x6cc4(x: int, y: int) -> None:
    
    ctypes.windll.user32.SetCursorPos(int(x), int(y))


def _x056b(pos: QPoint) -> QRect | None:
    
    hMon = ctypes.windll.user32.MonitorFromPoint(
        wintypes.POINT(int(pos.x()), int(pos.y())), 2)
    if not hMon:
        return None
    mi = _x6a44()
    mi.cbSize = ctypes.sizeof(mi)
    ctypes.windll.user32.GetMonitorInfoW(hMon, ctypes.byref(mi))
    r = mi.rcMonitor
    return QRect(r.left, r.top, r.right - r.left, r.bottom - r.top)


def _x6619() -> list[QRect]:
    
    result: list[QRect] = []
    _MP = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                               ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    def _cb(hMon, hdc, lprc, dwData):
        mi = _x6a44()
        mi.cbSize = ctypes.sizeof(mi)
        ctypes.windll.user32.GetMonitorInfoW(hMon, ctypes.byref(mi))
        r = mi.rcMonitor
        result.append(QRect(r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True
    ctypes.windll.user32.EnumDisplayMonitors(None, None, _MP(_cb), 0)
    return result


def _get_virtual_screen_rect() -> QRect:
    
    u32 = ctypes.windll.user32
    x = int(u32.GetSystemMetrics(76))
    y = int(u32.GetSystemMetrics(77))
    w = int(u32.GetSystemMetrics(78))
    h = int(u32.GetSystemMetrics(79))
    return QRect(x, y, w, h)


def _grab_pixel_color(pos: QPoint) -> QColor | None:
    
    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        hdc = int(user32.GetDC(0) or 0)
        if not hdc:
            return None
        try:
            cr = int(gdi32.GetPixel(wintypes.HDC(hdc), int(pos.x()), int(pos.y())))
            if cr in (-1, 0xFFFFFFFF):
                return None
            return QColor(int(cr) & 0xFF, (int(cr) >> 8) & 0xFF, (int(cr) >> 16) & 0xFF)
        finally:
            user32.ReleaseDC(0, wintypes.HDC(hdc))
    except Exception:
        return None





def _grab_region_image(rect: QRect, bound_hwnd: int = 0) -> QImage:
    



    rect = rect.normalized()
    if rect.isEmpty():
        return QImage()
    x, y, w, h = int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height())
    if w <= 0 or h <= 0:
        return QImage()

    if int(bound_hwnd or 0) > 0:
        try:
            from mainapp.worker.capture import wgc_capture
            if wgc_capture.is_wgc_available():
                full_img = wgc_capture.capture_window(int(bound_hwnd))
                if full_img is not None and not full_img.isNull():


                    cropped = wgc_capture.crop_client_region_from_full(
                        int(bound_hwnd), full_img, x, y, w, h)
                    if cropped is not None and not cropped.isNull():
                        return cropped
        except Exception:
            pass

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

                    class _BITMAPINFOHEADER(ctypes.Structure):
                        _fields_ = [
                            (_afd('9kimzpuk'), wintypes.DWORD), (_afd('9kiizoW1VA=='), wintypes.LONG), (_afd('9ki9woimVCA='), wintypes.LONG),
                            (_afd('9kily4CvWSc='), wintypes.WORD), (_afd('9ki3zpWCUyHd4Q=='), wintypes.WORD),
                            (_afd('9ki2yIyxTjHA5gkgjg=='), wintypes.DWORD), (_afd('9kimzpukdTnS8gU='), wintypes.DWORD),
                            (_afd('9kit94StTwTW5y0qlBaZ'), wintypes.LONG), (_afd('9kis94StTwTW5y0qlBaZ'), wintypes.LONG),
                            (_afd('9ki2y5OUTzHX'), wintypes.DWORD), (_afd('9ki2y5OIUSTc5xQujgc='), wintypes.DWORD),
                        ]
                    bmi = _BITMAPINFOHEADER()
                    bmi.biSize = ctypes.sizeof(bmi)
                    bmi.biWidth = w
                    bmi.biHeight = -h
                    bmi.biPlanes = 1
                    bmi.biBitCount = 32
                    bmi.biCompression = 0
                    buf = ctypes.create_string_buffer(w * h * 4)
                    if not gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS):
                        return QImage()
                    img = QImage(buf, w, h, QImage.Format_ARGB32).copy()
                    return img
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






def _flush_compositor() -> None:
    """等 DWM 把"刚藏掉的窗口"真正从合成画面里去掉。

    hide() 只是把窗口标成不可见, 屏幕上这一帧要等 DWM 下一次合成才更新 ——
    紧接着 BitBlt 抓屏, 读到的可能还是旧画面 (选框蓝边 / 放大镜都还在)。
    DwmFlush 会一直等到下一次合成结束, 拿它当"屏幕上确实没有我了"的信号。
    DWM 不可用 (老系统 / 被关掉) 时静默跳过: 抓图那条路本来就有兜底。
    """
    try:
        ctypes.windll.dwmapi.DwmFlush()
    except Exception:
        pass


def _xfd15(p: QPainter, rect: QRect, color: QColor, thickness: int):
    r = rect.normalized()
    if r.isEmpty():
        return
    t = max(1, int(thickness))
    if r.width() <= t * 2 or r.height() <= t * 2:
        p.fillRect(r, color)
        return
    p.fillRect(QRect(r.left(), r.top(), r.width(), t), color)
    p.fillRect(QRect(r.left(), r.bottom() - t + 1, r.width(), t), color)
    p.fillRect(QRect(r.left(), r.top(), t, r.height()), color)
    p.fillRect(QRect(r.right() - t + 1, r.top(), t, r.height()), color)


def calc_dynamic_tolerance(color: QColor) -> QColor:
    r = int(color.red())
    g = int(color.green())
    b = int(color.blue())
    if r + g + b == 0:
        return QColor(10, 10, 10)
    max_c = max(r, g, b)
    min_c = min(r, g, b)
    lightness = (max_c + min_c) / 510.0
    if max_c == min_c:
        saturation = 0.0
    else:
        denom = 255.0 - abs(max_c + min_c - 255.0)
        saturation = 0.0 if denom == 0 else (max_c - min_c) / denom

    base = 30.0 + lightness * 20.0
    if saturation < 0.2:
        t = int(round(25.0 + lightness * 15.0))
        t = max(10, min(90, t))
        return QColor(t, t, t)

    if (r > g * 1.5) and (r > b * 1.5):
        rt = min(80.0, base + r / 3.0)
        gt = max(10.0, base - r / 6.0)
        bt = max(10.0, base - r / 6.0)
    elif (g > r * 1.5) and (g > b * 1.5):
        gt = min(75.0, base + g / 3.0)
        rt = max(10.0, base - g / 6.0)
        bt = max(10.0, base - g / 6.0)
    elif (b > r * 1.5) and (b > g * 1.5):
        bt = min(75.0, base + b / 3.0)
        rt = max(10.0, base - b / 6.0)
        gt = max(10.0, base - b / 6.0)
    elif (r > 200) and (g > 200):
        return QColor(50, 50, 30)
    else:
        return QColor(35, 35, 35)

    rt = int(max(10, min(90, round(rt))))
    gt = int(max(10, min(90, round(gt))))
    bt = int(max(10, min(90, round(bt))))
    return QColor(rt, gt, bt)


class _xf8ea(QWidget):
    def __init__(
        self,
        grid_size: int = 13,
        cell_size: int = 17,
        border: int = 2,
        info_height: int = 50,
        parent=None,
    ):
        super().__init__(parent)
        self._grid_size = max(3, int(grid_size))
        self._cell_size = max(6, int(cell_size))
        self._border = max(1, int(border))
        self._info_height = max(28, int(info_height))
        self._last_cursor_pos = QPoint(0, 0)
        self._last_color = QColor(0, 0, 0)
        self._last_grid_scaled = QImage()
        self._drag_rect_magnifier: QRect | None = None

        try:
            self.setWindowFlags(
                Qt.Tool
                | Qt.FramelessWindowHint
                | Qt.WindowStaysOnTopHint
                | Qt.BypassWindowManagerHint
                | Qt.NoDropShadowWindowHint
            )
        except Exception:
            self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        w = self._grid_size * self._cell_size + self._border * 2
        h = self._grid_size * self._cell_size + self._border * 2 + self._info_height
        self.setFixedSize(w, h)

    def update_state(self, cursor_pos: QPoint, grid: QImage, center_color: QColor):
        self._last_cursor_pos = QPoint(cursor_pos)
        if grid is not None and (not grid.isNull()):
            img = grid
            if img.width() != self._grid_size or img.height() != self._grid_size:
                img = img.scaled(self._grid_size, self._grid_size, Qt.IgnoreAspectRatio, Qt.FastTransformation)
            target = QSize(self._grid_size * self._cell_size, self._grid_size * self._cell_size)
            self._last_grid_scaled = img.scaled(target, Qt.IgnoreAspectRatio, Qt.FastTransformation)
        self._last_color = QColor(center_color)
        self.update()


    def set_drag_rect(self, screen_drag_rect, cursor_screen_pos):
        
        if screen_drag_rect is None or screen_drag_rect.isEmpty():
            self._drag_rect_magnifier = None
        else:
            half = self._grid_size // 2
            view_left = cursor_screen_pos.x() - half
            view_top = cursor_screen_pos.y() - half
            view_rect = QRect(view_left, view_top, self._grid_size, self._grid_size)
            inter = screen_drag_rect.normalized().intersected(view_rect)
            if inter.isEmpty():
                self._drag_rect_magnifier = None
            else:


                x1 = self._border + (inter.left() - view_left) * self._cell_size
                y1 = self._border + (inter.top() - view_top) * self._cell_size
                x2 = self._border + (inter.right() + 1 - view_left) * self._cell_size
                y2 = self._border + (inter.bottom() + 1 - view_top) * self._cell_size
                self._drag_rect_magnifier = QRect(QPoint(x1, y1), QPoint(x2, y2))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, False)
            p.setRenderHint(QPainter.SmoothPixmapTransform, False)

            total_rect = self.rect()
            p.fillRect(total_rect, Qt.transparent)

            body_h = self._grid_size * self._cell_size + self._border * 2 + self._info_height
            body_rect = QRect(0, 0, total_rect.width(), body_h)

            p.fillRect(body_rect, _xde1e)

            grid_origin = QPoint(self._border, self._border)
            grid_px = QRect(grid_origin, QSize(self._grid_size * self._cell_size, self._grid_size * self._cell_size))
            p.fillRect(grid_px, QColor(0, 0, 0))

            if self._last_grid_scaled is not None and (not self._last_grid_scaled.isNull()):
                center = self._grid_size // 2
                p.drawImage(grid_px, self._last_grid_scaled)

                center_cell = QRect(
                    grid_origin.x() + center * self._cell_size,
                    grid_origin.y() + center * self._cell_size,
                    self._cell_size,
                    self._cell_size,
                )
                _xfd15(p, center_cell, QColor(255, 0, 0), 2)

                grid_pen = QPen(QColor(0, 0, 0, 90))
                grid_pen.setWidth(1)
                p.setPen(grid_pen)
                x0 = grid_origin.x()
                y0 = grid_origin.y()
                x1 = x0 + self._grid_size * self._cell_size
                y1 = y0 + self._grid_size * self._cell_size
                for i in range(1, self._grid_size):
                    xx = x0 + i * self._cell_size
                    yy = y0 + i * self._cell_size
                    p.drawLine(xx, y0, xx, y1)
                    p.drawLine(x0, yy, x1, yy)


            if self._drag_rect_magnifier is not None:
                drag_pen = QPen(QColor(255, 0, 0))
                drag_pen.setWidth(2)
                p.setPen(drag_pen)
                dr = self._drag_rect_magnifier
                p.drawRect(dr)

            info_y = self._border * 2 + self._grid_size * self._cell_size
            info_rect = QRect(self._border, info_y, self._grid_size * self._cell_size, self._info_height - self._border)
            p.fillRect(info_rect, QColor(255, 255, 255))

            r = int(self._last_color.red())
            g = int(self._last_color.green())
            b = int(self._last_color.blue())
            hex_rgb = f"#{r:02X}{g:02X}{b:02X}"

            p.setPen(QPen(QColor(0, 0, 0)))
            font = p.font()
            font.setPointSize(9)
            p.setFont(font)

            tx = self._border + 8
            ty = info_y + 10
            coord_text = f"坐标: {self._last_cursor_pos.x()},{self._last_cursor_pos.y()}"
            color_text = f"色值: {hex_rgb}"
            esc_text = _afd('cq184rKC1dQzcOf1')
            nudge_text = _afd('dqdkRWdS3tIjd+bdBc1Ftzd/')

            fm = p.fontMetrics()
            left_w = max(fm.horizontalAdvance(coord_text), fm.horizontalAdvance(color_text))
            right_w = max(fm.horizontalAdvance(esc_text), fm.horizontalAdvance(nudge_text))
            gap = 16
            x_right = tx + left_w + gap
            max_right_x = info_rect.right() - right_w - 4
            if x_right > max_right_x:
                x_right = max_right_x
            if x_right < tx + gap:
                x_right = tx + gap

            p.drawText(tx, ty + 12, coord_text)
            p.drawText(x_right, ty + 12, esc_text)
            p.drawText(tx, ty + 32, color_text)
            p.drawText(x_right, ty + 32, nudge_text)
            _xfd15(p, body_rect, _xde1e, self._border)
        finally:
            p.end()


class _x6e6f(QWidget):
    def __init__(
        self,
        sample_size: int = 13,
        zoom_size: int = 221,
        border: int = 2,
        parent=None,
    ):
        super().__init__(parent)
        self._sample_size = max(3, int(sample_size))
        self._zoom_size = max(60, int(zoom_size))
        self._border = max(1, int(border))
        self._last_patch = QImage()
        self._last_scaled = QImage()
        self._drag_rect_magnifier: QRect | None = None

        try:
            self.setWindowFlags(
                Qt.Tool
                | Qt.FramelessWindowHint
                | Qt.WindowStaysOnTopHint
                | Qt.BypassWindowManagerHint
                | Qt.NoDropShadowWindowHint
            )
        except Exception:
            self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFixedSize(self._zoom_size + self._border * 2, self._zoom_size + self._border * 2)

    def update_patch(self, patch: QImage):
        if patch is not None and (not patch.isNull()):
            self._last_patch = patch
            src = patch
            if src.width() != self._sample_size or src.height() != self._sample_size:
                src = src.scaled(self._sample_size, self._sample_size, Qt.IgnoreAspectRatio, Qt.FastTransformation)
            self._last_scaled = src.scaled(self._zoom_size, self._zoom_size, Qt.IgnoreAspectRatio, Qt.FastTransformation)
        self.update()


    def set_drag_rect(self, screen_drag_rect, cursor_screen_pos):
        
        if screen_drag_rect is None or screen_drag_rect.isEmpty():
            self._drag_rect_magnifier = None
        else:
            half = self._sample_size // 2
            view_left = cursor_screen_pos.x() - half
            view_top = cursor_screen_pos.y() - half
            scale = float(self._zoom_size) / float(self._sample_size)
            view_rect = QRect(view_left, view_top, self._sample_size, self._sample_size)
            inter = screen_drag_rect.normalized().intersected(view_rect)
            if inter.isEmpty():
                self._drag_rect_magnifier = None
            else:


                x1 = self._border + int(round((inter.left() - view_left) * scale))
                y1 = self._border + int(round((inter.top() - view_top) * scale))
                x2 = self._border + int(round((inter.right() + 1 - view_left) * scale))
                y2 = self._border + int(round((inter.bottom() + 1 - view_top) * scale))
                self._drag_rect_magnifier = QRect(QPoint(x1, y1), QPoint(x2, y2))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, False)
            p.setRenderHint(QPainter.SmoothPixmapTransform, False)

            total_rect = self.rect()
            p.fillRect(total_rect, Qt.transparent)
            p.fillRect(total_rect, _xde1e)

            inner = QRect(self._border, self._border, self._zoom_size, self._zoom_size)
            p.fillRect(inner, QColor(0, 0, 0))

            if self._last_scaled is not None and (not self._last_scaled.isNull()):
                p.drawImage(inner, self._last_scaled)


            if self._drag_rect_magnifier is not None:
                drag_pen = QPen(QColor(255, 0, 0))
                drag_pen.setWidth(2)
                p.setPen(drag_pen)
                dr = self._drag_rect_magnifier
                p.drawRect(dr)


            half_sample = self._sample_size // 2
            scale_f = float(self._zoom_size) / float(self._sample_size)
            default_cx = inner.x() + int(round(half_sample * scale_f))
            default_cy = inner.y() + int(round(half_sample * scale_f))
            if self._drag_rect_magnifier is not None:
                cx = int(self._drag_rect_magnifier.right())
                cy = int(self._drag_rect_magnifier.bottom())
            else:
                cx = default_cx
                cy = default_cy
            cross_half = max(6, self._zoom_size // 16)
            pen = QPen(_xde1e)
            pen.setWidth(2)
            p.setPen(pen)
            p.drawLine(cx - cross_half, cy, cx + cross_half, cy)
            p.drawLine(cx, cy - cross_half, cx, cy + cross_half)
            _xfd15(p, total_rect, _xde1e, self._border)
        finally:
            p.end()


class _xd5c8(QWidget):
    canceled = Signal()
    picked_color = Signal(QPoint, QColor)
    picked_region = Signal(QRect, QImage, str)

    def __init__(
        self,
        mode: PickMode,
        magnifier_style: MagnifierStyle = _afd('81Ocww=='),
        grid_size: int = 13,
        cell_size: int = 17,
        bound_hwnd: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self._mode: PickMode = mode
        self._magnifier_style: MagnifierStyle = magnifier_style
        self._grid_size = max(3, int(grid_size))
        self._cell_size = max(6, int(cell_size))
        try:
            self._bound_hwnd = int(bound_hwnd or 0)
        except Exception:
            self._bound_hwnd = 0
        self._client_rect_screen: QRect | None = None
        self._window_rect_screen: QRect | None = None
        self._cursor_clipped = False
        self._bg_screens: list[tuple[QRect, QPixmap, QImage]] = []
        self._bg_virtual_rect = QRect(0, 0, 1, 1)
        self._bg_virtual_img = QImage()
        self._dragging = False
        self._drag_start = QPoint(0, 0)
        self._drag_end = QPoint(0, 0)
        self._drag_valid = False
        self._last_tick_pos = QPoint(-10_000, -10_000)

        try:
            self.setWindowFlags(
                Qt.Tool
                | Qt.FramelessWindowHint
                | Qt.WindowStaysOnTopHint
                | Qt.BypassWindowManagerHint
                | Qt.NoDropShadowWindowHint
            )
        except Exception:
            self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        if self._magnifier_style == _afd('91Oa1JKpXT3B'):
            zoom_size = int(round(self._grid_size * self._cell_size * float(_x893b)))
            zoom_size = max(_x729a, min(_xd9f3, zoom_size))
            self._magnifier = _x6e6f(
                sample_size=self._grid_size * 3,
                zoom_size=zoom_size,
            )
        else:
            self._magnifier = _xf8ea(grid_size=self._grid_size, cell_size=self._cell_size)
        self._magnifier.hide()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        try:
            self._timer.setTimerType(Qt.PreciseTimer)
        except Exception:
            pass
        self._timer.timeout.connect(self._tick)

    def _cleanup_resources(self):
        try:
            if self._cursor_clipped:
                _clip_cursor_to_rect(None)
        except Exception:
            pass
        self._cursor_clipped = False
        try:
            self._bg_screens.clear()
        except Exception:
            pass
        try:
            self._bg_virtual_img = QImage()
            self._bg_virtual_rect = QRect(0, 0, 1, 1)
        except Exception:
            pass
        try:
            self._dragging = False
            self._drag_valid = False
        except Exception:
            pass

    def _refresh_client_rect(self):
        try:
            if int(self._bound_hwnd or 0) > 0:
                self._client_rect_screen = _get_client_rect_screen(int(self._bound_hwnd or 0))
                self._window_rect_screen = _x61ee(int(self._bound_hwnd or 0))
            else:
                self._client_rect_screen = None
                self._window_rect_screen = None
        except Exception:
            self._client_rect_screen = None
            self._window_rect_screen = None

    def _clamp_to_client(self, pos: QPoint) -> QPoint:





        r = self._window_rect_screen
        if r is None or r.isEmpty():
            r = self._client_rect_screen
        if r is None or r.isEmpty():
            return QPoint(pos)
        x = int(pos.x())
        y = int(pos.y())
        x0 = int(r.left())
        y0 = int(r.top())
        x1 = int(r.right())
        y1 = int(r.bottom())
        if x < x0:
            x = x0
        if x > x1:
            x = x1
        if y < y0:
            y = y0
        if y > y1:
            y = y1
        return QPoint(x, y)

    def _ensure_cursor_inside_client(self):
        r = self._client_rect_screen
        if r is None or r.isEmpty():
            return
        p = _x0140()
        if r.contains(p):
            return
        cx = int(r.left() + max(0, r.width() // 2))
        cy = int(r.top() + max(0, r.height() // 2))
        try:
            _x6cc4(cx, cy)
        except Exception:
            pass

    def start(self):
        self._refresh_client_rect()
        self._capture_background()
        self.show()
        self._move_to_virtual_desktop()
        self.raise_()
        try:
            self.activateWindow()
        except Exception:
            pass
        try:
            self.setFocus(Qt.ActiveWindowFocusReason)
        except Exception:
            pass
        try:
            self.grabKeyboard()
        except Exception:
            pass
        if self._client_rect_screen is not None and (not self._client_rect_screen.isEmpty()):
            try:
                self._ensure_cursor_inside_client()
            except Exception:
                pass


            try:
                clip_r = self._window_rect_screen
                if clip_r is None or clip_r.isEmpty():
                    clip_r = self._client_rect_screen
                _clip_cursor_to_rect(clip_r)
                self._cursor_clipped = True
            except Exception:
                self._cursor_clipped = False
        self._magnifier.show()
        self._tick()
        self._timer.start()

    def stop(self):
        try:
            self._timer.stop()
        except Exception:
            pass
        try:
            self.releaseKeyboard()
        except Exception:
            pass
        try:
            self._magnifier.close()
        except Exception:
            pass
        self._cleanup_resources()
        try:
            self.close()
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            self._timer.stop()
        except Exception:
            pass
        try:
            self.releaseKeyboard()
        except Exception:
            pass
        try:
            self._magnifier.close()
        except Exception:
            pass
        self._cleanup_resources()
        try:
            event.accept()
        except Exception:
            pass

    def _capture_background(self):
        self._bg_screens.clear()
        self._bg_virtual_img = QImage()
        self._bg_virtual_rect = QRect(0, 0, 1, 1)
        monitors = _x6619()
        screens = list(QGuiApplication.screens() or [])
        for mr in monitors:
            try:
                # 显示器矩形来自 GetMonitorInfoW (物理像素), 而 QScreen.geometry()
                # 是**逻辑像素** —— 开了 DPI 缩放或副屏 DPR 不同时, 两者的坐标/尺寸都
                # 对不上, 老写法 mr.intersects(g) 会配错屏 (甚至一块屏都配不上 ->
                # 冻结帧上留个洞, 用户在那里取色只能取到填充色)。这里按"原生矩形"取
                # 交叠面积最大的那块屏, 配不上再退回逻辑矩形。
                best = None
                best_area = 0
                for sc in screens:
                    g = sc.geometry()
                    try:
                        dpr = float(sc.devicePixelRatio() or 1.0)
                    except Exception:
                        dpr = 1.0
                    nat = QRect(int(round(g.x() * dpr)), int(round(g.y() * dpr)),
                                int(round(g.width() * dpr)), int(round(g.height() * dpr)))
                    for cand in (nat, g):
                        inter = mr.intersected(cand)
                        if inter.isEmpty():
                            continue
                        area = int(inter.width()) * int(inter.height())
                        if area > best_area:
                            best_area = area
                            best = sc
                        # 原生矩形完全命中就不用再比了
                        if cand is nat and inter == mr:
                            best_area = area
                            best = sc
                            break
                    if best is not None and best_area >= max(1, mr.width() * mr.height()):
                        break
                if best is None:
                    continue
                pm = best.grabWindow(0)
                if pm is None or pm.isNull():
                    continue
                img = pm.toImage()
                self._bg_screens.append((QRect(mr), pm, img))
            except Exception:
                pass

        try:
            virtual = _x0996([g for g, _pm, _img in self._bg_screens]) if self._bg_screens else QRect(0, 0, 1, 1)
            self._bg_virtual_rect = QRect(virtual)
            vimg = QImage(virtual.size(), QImage.Format_ARGB32)
            vimg.fill(Qt.black)
            p = QPainter(vimg)
            try:
                for g, _pm, img in list(self._bg_screens):
                    if img is None or img.isNull() or g.isEmpty():
                        continue
                    dst = QRect(g.topLeft() - virtual.topLeft(), g.size())
                    p.drawImage(dst, img)
            finally:
                p.end()
            self._bg_virtual_img = vimg
        except Exception:
            self._bg_virtual_img = QImage()
            self._bg_virtual_rect = QRect(0, 0, 1, 1)

    def _bg_virtual_copy(self, rect: QRect, fill) -> QImage:
        rect = rect.normalized()
        if rect.isEmpty():
            return QImage()
        out = QImage(rect.size(), QImage.Format_ARGB32)
        out.fill(fill)
        if self._bg_virtual_img is None or self._bg_virtual_img.isNull():
            return out
        v = self._bg_virtual_rect
        if v.contains(rect):
            src = QRect(rect.topLeft() - v.topLeft(), rect.size())
            try:
                return self._bg_virtual_img.copy(src)
            except Exception:
                return out
        inter = rect.intersected(v)
        if inter.isEmpty():
            return out
        src = QRect(inter.topLeft() - v.topLeft(), inter.size())
        dst = QRect(inter.topLeft() - rect.topLeft(), inter.size())
        p = QPainter(out)
        try:
            try:
                part = self._bg_virtual_img.copy(src)
                p.drawImage(dst, part)
            except Exception:
                p.drawImage(dst, self._bg_virtual_img, src)
        finally:
            p.end()
        return out

    def _bg_sample_pixel(self, pos: QPoint) -> QColor:
        try:
            v = self._bg_virtual_rect
            if self._bg_virtual_img is None or self._bg_virtual_img.isNull():
                return QColor(0, 0, 0)
            if not v.contains(pos):
                return QColor(0, 0, 0)
            lx = int(pos.x() - v.x())
            ly = int(pos.y() - v.y())
            return self._bg_virtual_img.pixelColor(lx, ly)
        except Exception:
            return QColor(0, 0, 0)

    def _bg_sample_grid(self, center_pos: QPoint) -> QImage:
        half = self._grid_size // 2
        rect = QRect(int(center_pos.x()) - half, int(center_pos.y()) - half, self._grid_size, self._grid_size)
        return self._bg_virtual_copy(rect, Qt.black)

    def _bg_sample_patch(self, center_pos: QPoint, size: int) -> QImage:
        size = max(8, int(size))
        half = size // 2
        rect = QRect(int(center_pos.x()) - half, int(center_pos.y()) - half, size, size)
        return self._bg_virtual_copy(rect, Qt.black)

    def _bg_grab_region_image(self, rect: QRect) -> QImage:
        return self._bg_virtual_copy(rect, Qt.transparent)

    def _frozen_ready(self) -> bool:
        """冻结帧是否可用 (进入取色/框选状态时抓的那一整屏)。"""
        try:
            img = self._bg_virtual_img
            return bool(img is not None and (not img.isNull())
                        and not self._bg_virtual_rect.isEmpty())
        except Exception:
            return False

    def _frozen_region_image(self, rect: QRect) -> QImage:
        """从**冻结帧**里裁一块 —— 现场要的"按下快捷键那一瞬间"的画面。

        为什么不用 _grab_region_image(rect) 现抓 (旧行为):
          取色/框选是"按下快捷键 -> 拖动 -> 松手"几百毫秒到几秒的过程, 现抓拿到的是
          **松手那一刻**的最新一帧 —— 游戏早翻页了, 选中的框和用户看到的画面不是同一帧。
        冻结帧在 start() 里就抓好了 (放大镜一直显示的就是它), 从这里裁出来的图
          与用户框选时看到的画面逐像素一致。

        冻结帧拿不到时返回空 QImage, 由调用方回退到现抓 (行为退化成旧版, 不会更糟)。
        """
        if not self._frozen_ready():
            return QImage()
        try:
            return self._bg_virtual_copy(rect, Qt.transparent)
        except Exception:
            return QImage()

    def _frozen_pixel(self, pos: QPoint) -> QColor | None:
        """从**冻结帧**取一个像素 (单点取色), 拿不到返回 None 交给调用方回退现抓。"""
        if not self._frozen_ready():
            return None
        try:
            v = self._bg_virtual_rect
            if not v.contains(pos):
                return None
            return self._bg_sample_pixel(pos)
        except Exception:
            return None

    def _move_to_virtual_desktop(self):
        rect = _get_virtual_screen_rect()
        self.setGeometry(rect)

    def _tick(self):
        pos = _x0140()
        try:
            if self._client_rect_screen is not None and (not self._client_rect_screen.isEmpty()) and (not self._client_rect_screen.contains(pos)):
                clamped = self._clamp_to_client(pos)
                if clamped != pos:
                    try:
                        _x6cc4(clamped.x(), clamped.y())
                    except Exception:
                        pass
                    self._last_tick_pos = QPoint(-10_000, -10_000)
                    return
        except Exception:
            pass
        if pos == self._last_tick_pos:
            return
        self._last_tick_pos = QPoint(pos)

        bounds = _x056b(pos)
        if bounds is None:
            return

        if self._magnifier_style == _afd('91Oa1JKpXT3B'):
            try:
                patch = self._bg_sample_patch(pos, int(getattr(self._magnifier, _afd('y1KUypGtWQvA/Boq'), 64)))
            except Exception:
                patch = self._bg_sample_patch(pos, 64)
            try:
                self._magnifier.update_patch(patch)
            except Exception:
                pass
        else:
            grid = self._bg_sample_grid(pos)
            try:
                center = self._grid_size // 2
                c = grid.pixelColor(center, center) if (grid is not None and (not grid.isNull())) else self._bg_sample_pixel(pos)
            except Exception:
                c = self._bg_sample_pixel(pos)
            display_pos = QPoint(pos)
            try:
                if self._client_rect_screen is not None and (not self._client_rect_screen.isEmpty()):
                    display_pos = QPoint(int(pos.x() - self._client_rect_screen.left()), int(pos.y() - self._client_rect_screen.top()))
            except Exception:
                pass
            self._magnifier.update_state(display_pos, grid, c)


        try:
            if self._dragging:
                drag_rect = QRect(self._drag_start, self._drag_end).normalized()
                self._magnifier.set_drag_rect(drag_rect, pos)
            else:
                self._magnifier.set_drag_rect(None, pos)
        except Exception:
            pass

        try:
            _mw_rct = wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(int(self._magnifier.winId()), ctypes.byref(_mw_rct))
            mw = max(1, int(_mw_rct.right - _mw_rct.left))
            mh = max(1, int(_mw_rct.bottom - _mw_rct.top))
        except Exception:
            mw = self._magnifier.width()
            mh = self._magnifier.height()
        gx = pos.x() + 15
        gy = pos.y() + 15

        bx0 = bounds.x()
        by0 = bounds.y()
        bx1 = bounds.x() + bounds.width()
        by1 = bounds.y() + bounds.height()

        if gx + mw > bx1:
            gx = pos.x() - mw - 15
        if gy + mh > by1:
            gy = pos.y() - mh - 15
        if gx < bx0:
            gx = bx0
        if gy < by0:
            gy = by0
        try:
            ctypes.windll.user32.SetWindowPos(
                int(self._magnifier.winId()), 0,
                gx, gy, 0, 0,
                0x0001 | 0x0004
            )
        except Exception:
            self._magnifier.move(gx, gy)

    def keyPressEvent(self, event):
        k = event.key()
        if k == Qt.Key_Escape:
            self.canceled.emit()
            self.stop()
            return
        if k in {Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down}:
            pos = _x0140()
            dx = 0
            dy = 0
            if k == Qt.Key_Left:
                dx = -1
            elif k == Qt.Key_Right:
                dx = 1
            elif k == Qt.Key_Up:
                dy = -1
            elif k == Qt.Key_Down:
                dy = 1
            try:
                _x6cc4(pos.x() + dx, pos.y() + dy)
            except Exception:
                pass
            if self._dragging:
                p = _x0140()
                try:
                    p = self._clamp_to_client(p)
                except Exception:
                    pass
                self._drag_end = QPoint(p)
                self.update()
            self._tick()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.canceled.emit()
            self.stop()
            return

        if event.button() != Qt.LeftButton:
            return
        if self._mode in {_afd('906ZyJM='), _afd('5kSSzo6v'), _afd('50KHwoSvTzzc4Q==')}:
            self._dragging = True
            self._drag_valid = False
            p = _x0140()
            try:
                p = self._clamp_to_client(p)
            except Exception:
                pass
            self._drag_start = QPoint(p)
            self._drag_end = QPoint(p)

            try:
                self._magnifier.show()
                self._magnifier.raise_()
            except Exception:
                pass
            self._last_tick_pos = QPoint(-10_000, -10_000)
            self._tick()
            self.update()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            p = _x0140()
            try:
                p = self._clamp_to_client(p)
            except Exception:
                pass
            self._drag_end = QPoint(p)
            if (abs(self._drag_end.x() - self._drag_start.x()) >= 3) or (abs(self._drag_end.y() - self._drag_start.y()) >= 3):
                self._drag_valid = True

            self._last_tick_pos = QPoint(-10_000, -10_000)
            self._tick()
            self.update()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        if not self._dragging:
            return
        self._dragging = False
        p = _x0140()
        try:
            p = self._clamp_to_client(p)
        except Exception:
            pass
        self._drag_end = QPoint(p)
        rect = QRect(self._drag_start, self._drag_end).normalized()
        if self._mode == _afd('906ZyJM=') and (not self._drag_valid):
            pos = QPoint(self._drag_end)
            # 先按"冻结帧"取色: 用户要的是**按下快捷键进状态那一瞬间**的颜色。
            # 旧行为是 hide() 之后现抓 —— 拿到的是"松手那一刻"的屏幕, 取色/框选
            # 期间游戏继续跑, 于是取到的颜色和用户盯着放大镜看到的那个往往不是同一个。
            c = self._frozen_pixel(pos)
            if c is None:
                # 冻结帧不可用 (抓屏失败/光标落在冻结范围外) -> 退回现抓
                try:
                    self.hide()
                except Exception:
                    pass
                c = _grab_pixel_color(pos)
            if c is None:
                self.canceled.emit()
            else:
                try:
                    if self._client_rect_screen is not None and (not self._client_rect_screen.isEmpty()):
                        pos = QPoint(int(pos.x() - self._client_rect_screen.left()), int(pos.y() - self._client_rect_screen.top()))
                except Exception:
                    pass
                self.picked_color.emit(pos, c)
            self.stop()
            return

        if rect.width() > 0 and rect.height() > 0:
            try:




                # 截图/框选一律从"进入状态那一刻"的冻结帧里裁, 不再现抓:
                # 放大镜显示的本来就是冻结帧, 从这里裁出来的图与用户框选时看到的
                # 画面逐像素一致; 现抓拿到的是**松手那一刻**的最新一帧 (游戏已翻页)。
                img = self._frozen_region_image(rect)
                if img.isNull() and self._mode == _afd('50KHwoSvTzzc4Q=='):
                    # 冻结帧拿不到 -> 退回现抓 (旧行为, 功能不丢)
                    img = self._grab_screenshot(rect)
                phys_rect = QRect(rect)
                # 拿得到绑定窗口客户区 -> 减成客户区相对坐标并标记 '客户区';
                # 拿不到 -> 原样屏幕坐标并标记 '屏幕' (让调用方知道不该再加偏移)。
                space = _PICK_SPACE_SCREEN
                try:
                    if self._client_rect_screen is not None and (not self._client_rect_screen.isEmpty()):
                        phys_rect = QRect(
                            int(rect.x() - self._client_rect_screen.left()),
                            int(rect.y() - self._client_rect_screen.top()),
                            int(rect.width()),
                            int(rect.height()),
                        )
                        space = _PICK_SPACE_CLIENT
                except Exception:
                    pass
                self.picked_region.emit(phys_rect, img, space)
            except Exception:
                pass
        self.stop()


    def _grab_screenshot(self, rect: QRect) -> QImage:
        """截图模式收尾: 先把"自己人"从屏幕上撤掉, 再抓图。

        现场 bug: 框选出来的图里带着放大镜 (选框贴着屏幕右下角时最明显 ——
        那时放大镜会翻到光标左上角, 正好压在刚框选的区域里)。

        原因: 放大镜是**独立顶层窗口** (构造处 parent=None + Qt.Tool + 置顶),
        hide() 自己不会带上它; 它一直挂在光标旁边, 直到 stop() 才 close()。
        而 _grab_region_image 是 BitBlt 抓屏 (GetDC(0)) —— 屏幕上是谁就抓谁。

        另外 hide() 只是把窗口标成不可见, 屏幕上这一帧要等 DWM 下一次合成
        才更新, 所以抓之前先 _flush_compositor(), 免得把选框的蓝边一起抓进去。
        """
        try:
            self._magnifier.hide()
        except Exception:
            pass
        try:
            self.hide()
        except Exception:
            pass
        _flush_compositor()
        return _grab_region_image(rect)

    def _local_from_global(self, pt: QPoint) -> QPoint:
        
        try:
            rct = wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(int(self.winId()), ctypes.byref(rct))
            ox, oy = int(rct.left), int(rct.top)
            pw = max(1, int(rct.right - rct.left))
            qw = max(1, self.width())
            dpr = float(pw) / float(qw)
            lx = pt.x() - ox
            ly = pt.y() - oy
            if dpr != 1.0:
                return QPoint(int(lx / dpr), int(ly / dpr))
            return QPoint(lx, ly)
        except Exception:
            return self.mapFromGlobal(pt)

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, False)
            p.setRenderHint(QPainter.SmoothPixmapTransform, False)


            origin = self.geometry().topLeft()
            for g, pm, _img in self._bg_screens:
                dst = QRect(g.topLeft() - origin, g.size())
                scaled = pm.scaled(dst.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                p.drawPixmap(dst.topLeft(), scaled)

            p.fillRect(self.rect(), QColor(0, 0, 0, 120))

            try:
                rr = self._client_rect_screen or self._window_rect_screen
                if rr is not None and (not rr.isEmpty()):
                    r = QRect(self._local_from_global(rr.topLeft()), self._local_from_global(rr.bottomRight())).normalized()
                    thickness = max(1, int(getattr(self._magnifier, _afd('y0Oa1YWkTg=='), 2)))
                    if r.isValid() and (not r.isEmpty()):
                        _xfd15(p, r, _xde1e, thickness)
            except Exception:
                pass

            if self._dragging:
                r = QRect(self._local_from_global(self._drag_start), self._local_from_global(self._drag_end)).normalized()
                p.save()
                try:
                    p.setClipRect(r)
                    for g, pm, _img in self._bg_screens:
                        dst = QRect(g.topLeft() - origin, g.size())
                        scaled = pm.scaled(dst.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                        p.drawPixmap(dst.topLeft(), scaled)
                finally:
                    p.restore()
                thickness = max(1, int(getattr(self._magnifier, _afd('y0Oa1YWkTg=='), 2)))
                if r.isValid() and (not r.isEmpty()):
                    _xfd15(p, r, _xde1e, thickness)
        finally:
            p.end()



class ScreenPickSession(QObject):
    canceled = Signal()
    color_picked = Signal(PickedColor)
    region_picked = Signal(PickedRegion)

    def __init__(
        self,
        mode: PickMode,
        magnifier_style: MagnifierStyle = _afd('81Ocww=='),
        grid_size: int = 13,
        cell_size: int = 17,
        bound_hwnd: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self._mode: PickMode = mode
        self._magnifier_style: MagnifierStyle = magnifier_style
        self._grid_size = max(3, int(grid_size))
        self._cell_size = max(6, int(cell_size))
        try:
            self._bound_hwnd = int(bound_hwnd or 0)
        except Exception:
            self._bound_hwnd = 0



        self._overlay_parent = parent
        self._overlay: _xd5c8 | None = None

    def _ensure_overlay(self):
        if self._overlay is not None:
            return
        ov = _xd5c8(
            mode=self._mode,
            magnifier_style=self._magnifier_style,
            grid_size=self._grid_size,
            cell_size=self._cell_size,
            bound_hwnd=self._bound_hwnd,
            parent=self._overlay_parent,
        )
        ov.canceled.connect(self._on_canceled)
        ov.picked_color.connect(self._on_picked_color)
        ov.picked_region.connect(self._on_picked_region)
        self._overlay = ov

    def _start_overlay_now(self):
        if self._overlay is None:
            return
        try:
            self._overlay.start()
        except Exception:
            pass

    def start(self):
        self._ensure_overlay()
        if self._overlay is None:
            return
        if int(self._bound_hwnd or 0) > 0:
            try:
                _bring_window_to_front(int(self._bound_hwnd or 0))
            except Exception:
                pass
            try:
                QTimer.singleShot(60, self._start_overlay_now)
            except Exception:
                self._start_overlay_now()
        else:
            self._start_overlay_now()

    def stop(self):
        if self._overlay is None:
            return
        try:
            self._overlay.stop()
        finally:
            try:
                self._overlay.deleteLater()
            except Exception:
                pass
            self._overlay = None

    def _on_canceled(self):
        self.canceled.emit()
        self.stop()

    def _on_picked_color(self, pos: QPoint, color: QColor):
        hex_rgb = f"#{int(color.red()):02X}{int(color.green()):02X}{int(color.blue()):02X}"
        payload = PickedColor(pos=QPoint(pos), color=QColor(color), hex_rgb=hex_rgb)
        self.stop()
        try:
            QTimer.singleShot(0, lambda p=payload: self.color_picked.emit(p))
        except Exception:
            self.color_picked.emit(payload)

    def _on_picked_region(self, rect: QRect, image: QImage, space: str = ''):
        payload = PickedRegion(rect=QRect(rect), image=image, space=str(space or ''))
        self.stop()
        try:
            QTimer.singleShot(0, lambda p=payload: self.region_picked.emit(p))
        except Exception:
            self.region_picked.emit(payload)


def start_color_picker(
    on_picked: Callable[[PickedColor], None] | None = None,
    on_canceled: Callable[[], None] | None = None,
    magnifier_style: MagnifierStyle = _afd('81Ocww=='),
    grid_size: int = 13,
    cell_size: int = 17,
    bound_hwnd: int | None = None,
    parent: QWidget | None = None,
) -> ScreenPickSession:
    hwnd = 0
    try:
        hwnd = int(bound_hwnd or 0) if bound_hwnd is not None else 0
    except Exception:
        hwnd = 0
    sess = ScreenPickSession(mode=_afd('906ZyJM='), magnifier_style=magnifier_style, grid_size=grid_size, cell_size=cell_size, bound_hwnd=hwnd, parent=parent)
    if on_picked is not None:
        sess.color_picked.connect(on_picked)
    if on_canceled is not None:
        sess.canceled.connect(on_canceled)
    sess.start()
    return sess


def start_region_picker(
    on_picked: Callable[[PickedRegion], None] | None = None,
    on_canceled: Callable[[], None] | None = None,
    magnifier_style: MagnifierStyle = _afd('81Ocww=='),
    grid_size: int = 13,
    cell_size: int = 17,
    bound_hwnd: int | None = None,
    parent: QWidget | None = None,
) -> ScreenPickSession:
    hwnd = 0
    try:
        hwnd = int(bound_hwnd or 0) if bound_hwnd is not None else 0
    except Exception:
        hwnd = 0
    sess = ScreenPickSession(mode=_afd('5kSSzo6v'), magnifier_style=magnifier_style, grid_size=grid_size, cell_size=cell_size, bound_hwnd=hwnd, parent=parent)
    if on_picked is not None:
        sess.region_picked.connect(on_picked)
    if on_canceled is not None:
        sess.canceled.connect(on_canceled)
    sess.start()
    return sess


def start_screenshot_picker(
    on_picked: Callable[[PickedRegion], None] | None = None,
    on_canceled: Callable[[], None] | None = None,
    magnifier_style: MagnifierStyle = _afd('81Ocww=='),
    grid_size: int = 13,
    cell_size: int = 17,
    bound_hwnd: int | None = None,
    parent: QWidget | None = None,
) -> ScreenPickSession:
    hwnd = 0
    try:
        hwnd = int(bound_hwnd or 0) if bound_hwnd is not None else 0
    except Exception:
        hwnd = 0
    sess = ScreenPickSession(mode=_afd('50KHwoSvTzzc4Q=='), magnifier_style=magnifier_style, grid_size=grid_size, cell_size=cell_size, bound_hwnd=hwnd, parent=parent)
    if on_picked is not None:
        sess.region_picked.connect(on_picked)
    if on_canceled is not None:
        sess.canceled.connect(on_canceled)
    sess.start()
    return sess
