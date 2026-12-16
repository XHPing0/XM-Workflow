"""One explicit, expiring Windows target. No screen DC, activation or desktop fallback."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as wt
import os
from secrets import token_urlsafe
import struct
import threading
import time

from PySide6.QtGui import QImage

MAX_PIXELS = 16_777_216


def _client(hwnd):
    from mainapp.zujian.window_binding import _get_client_rect_screen
    box = _get_client_rect_screen(hwnd)
    if box:
        x, y, r, b = box
        return [x, y, r - x, b - y]


def _details(item):
    hwnd = item["hwnd"]
    user = ct.windll.user32
    try:
        dpi = int(user.GetDpiForWindow(wt.HWND(hwnd))) or 96
    except AttributeError:
        dpi = 96
    return {"hwnd": hwnd, "pid": item["pid"], "title": item["title"], "class_name": item["class_name"],
            "process": os.path.basename(item["process_path"]), "client_rect": _client(hwnd),
            "dpi": dpi, "minimized": bool(user.IsIconic(wt.HWND(hwnd))),
            "foreground": user.GetForegroundWindow() == hwnd}


def _same_window(item):
    from mainapp.zujian import window_binding as wb
    hwnd = item["hwnd"]
    if (not ct.windll.user32.IsWindowVisible(wt.HWND(hwnd))
            or wb._x9550(hwnd) != item["pid"] or wb._xcdde(hwnd) != item["class_name"]
            or wb._x2df7(hwnd).strip() != item["title"]):
        raise ValueError("窗口已关闭或身份、标题已变化，请重新枚举并绑定。")
    current = _details(item)
    if current["minimized"] or not current["client_rect"]:
        raise ValueError("目标窗口最小化或客户区不可用，请还原窗口。")
    return current


class Targets:
    def __init__(self):
        self.options = {}
        self.target_id = ""
        self.item = None

    def list_windows(self, query="", limit=50):
        from mainapp.zujian.window_binding import list_visible_windows
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("最多查询 100 个窗口。")
        windows = []
        self.options.clear()
        self.listed_at = time.monotonic()
        for item in list_visible_windows():
            if item["pid"] in (0, os.getpid()) or item["class_name"] in ("Progman", "WorkerW", "Shell_TrayWnd"):
                continue
            if query.casefold() not in (item["title"] + "\n" + os.path.basename(item["process_path"])).casefold():
                continue
            if len(windows) == limit:
                return {"windows": windows, "truncated": True}
            key = token_urlsafe(12)
            self.options[key] = item
            windows.append(dict(_details(item), window_id=key))
        return {"windows": windows, "truncated": False}

    def bind(self, window_id):
        item = self.options.get(window_id)
        if not item or time.monotonic() - self.listed_at > 120:
            raise ValueError("窗口编号无效或已过期，请重新查询。")
        current = _same_window(item)
        self.target_id = token_urlsafe(16)
        self.item = item
        self.size = current["client_rect"][2:]
        self.dpi = current["dpi"]
        self.options.clear()
        default={**self.binding()["目标窗口"],"xm_capture":dict(size=list(self.size),dpi=self.dpi,
                preferred="",region=[0,0,*self.size])}
        return {"window": current, "target_id": self.target_id, "binding": self.binding(),
                "capture_default":default,
                "space": "客户区物理像素，左上角为 (0,0)，矩形采用 [x,y,宽,高]"}

    def binding(self):
        return {"绑定目标窗口": True, "目标窗口": {k: self.item[k] for k in
                ("hwnd", "pid", "title", "class_name", "process_path")}}

    def check(self, target_id):
        if not self.item or self.target_id != target_id:
            raise ValueError("目标已释放或变更，请重新绑定。")
        current = _same_window(self.item)
        if current["client_rect"][2:] != self.size or current["dpi"] != self.dpi:
            raise ValueError("客户区大小或 DPI 已改变，请重新绑定并取样。")
        return current


def _wgc(hwnd, width, height):
    # Copy inside the callback. Windows owns the backing buffer until it returns.
    from windows_capture import WindowsCapture
    from mainapp.worker.capture.wgc_capture import client_offset_for_window_image
    capture = WindowsCapture(cursor_capture=False, secondary_window=False, window_hwnd=hwnd)
    complete = threading.Event()
    data = []

    @capture.event
    def on_frame_arrived(frame, capture_control):
        try:
            if frame.width * frame.height <= MAX_PIXELS * 2:
                arr = frame.frame_buffer.copy(order="C")
                img = QImage(arr.data, frame.width, frame.height, arr.strides[0], QImage.Format_RGB32)
                data.append(img.copy())
        finally:
            capture_control.stop()
            complete.set()

    @capture.event
    def on_closed():
        complete.set()

    control = capture.start_free_threaded()
    try:
        complete.wait(2)
    finally:
        if not complete.is_set():
            control.stop()
    if data:
        image = data[0]
        x, y = client_offset_for_window_image(hwnd, image.width(), image.height())
        if 0 <= x <= image.width() - width and 0 <= y <= image.height() - height:
            return image.copy(x, y, width, height)


def _nonblack(buffer):
    """Check opaque RGB32/BGRA pixels, ignoring alpha. PrintWindow also works without NumPy."""
    words = memoryview(buffer).cast("I")
    if not words:
        return False
    if (words[0] | words[len(words)//2] | words[-1]) & 0xffffff:
        return True
    try:
        import numpy as np
    except ImportError:
        return any(pixel & 0xffffff for pixel in words)
    return bool(np.frombuffer(buffer, np.uint8).reshape(-1, 4)[:, :3].any())


def _print_client(hwnd, width, height):
    """Ask only this HWND to paint its client into a blank in-memory DIB."""
    user = ct.WinDLL("user32")
    gdi = ct.WinDLL("gdi32")
    user.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]
    gdi.CreateCompatibleDC.restype = wt.HDC
    gdi.CreateDIBSection.restype = wt.HBITMAP
    gdi.SelectObject.restype = wt.HGDIOBJ
    dc = wt.HDC(gdi.CreateCompatibleDC(None))
    if not dc:
        raise OSError("无法分配内存画布。")
    bits = ct.c_void_p()
    header = struct.pack("<IiiHH6I", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    bitmap = previous = None
    try:
        bitmap = wt.HBITMAP(gdi.CreateDIBSection(dc, header, 0, ct.byref(bits), None, 0))
        if not bitmap or not bits.value:
            raise OSError("无法分配窗口位图。")
        previous = wt.HGDIOBJ(gdi.SelectObject(dc, bitmap))
        if not previous:
            raise OSError("无法选择窗口位图。")
        # Some clients paint only when PW_RENDERFULLCONTENT is also requested.
        for flags in (1, 3):  # PW_CLIENTONLY, optionally PW_RENDERFULLCONTENT
            ct.memset(bits, 0, width * height * 4)
            if user.PrintWindow(hwnd, dc, flags):
                gdi.GdiFlush()
                raw = ct.string_at(bits, width * height * 4)
                if _nonblack(raw):
                    return QImage(raw, width, height, width * 4, QImage.Format_RGB32).copy()
    finally:
        if previous:
            gdi.SelectObject(dc, previous)
        if bitmap:
            gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dc)


def _off_monitor(hwnd):
    # DWM can stop delivering WGC frames for windows entirely outside the desktop.
    try:
        user, handle = ct.windll.user32, wt.HWND(hwnd)
        return bool(user.IsWindow(handle)) and not user.MonitorFromWindow(handle, 0)
    except (AttributeError, OSError):
        return False


def grab(item, size, dpi, *, preferred=""):
    current = _same_window(item)
    if current["client_rect"][2:] != size or current["dpi"] != dpi:
        raise ValueError("窗口尺寸或 DPI 已变化，请重新绑定。")

    def verify():
        after = _same_window(item)
        if after["client_rect"] != current["client_rect"] or after["dpi"] != dpi:
            raise ValueError("截图期间窗口发生移动或缩放，请重试。")

    return grab_client(item["hwnd"], size, preferred=preferred, verify=verify)


def grab_client(hwnd, size, *, verify, preferred="", use_wgc=True, use_print=True):
    """Request fresh pixels from this window only. The caller checks target identity."""
    from mainapp.script_engine import telemetry
    from mainapp.script_engine.cancellation import CancelledError
    w, h = size
    if min(w, h) <= 0:
        raise ValueError("目标窗口客户区为空。")
    if w * h > MAX_PIXELS or max(w, h) > 16384:
        raise ValueError("窗口过大，请缩小客户区后重试。")
    if ct.windll.user32.IsHungAppWindow(wt.HWND(hwnd)):
        raise ValueError("目标窗口无响应。")
    failures = []
    methods = []
    if use_wgc:
        methods.append(("WGC", _wgc))
    if use_print:
        methods.append(("PrintWindow", _print_client))
    if not methods:
        raise ValueError("没有启用窗口采集方式。")
    if preferred == "PrintWindow" or (not preferred and _off_monitor(hwnd)):
        methods = methods[::-1]
    for name, fn in methods:
        try:
            image = fn(hwnd, w, h)
        except CancelledError:
            raise
        except Exception as exc:
            failures.append(f"{name} {type(exc).__name__}")
            continue
        if image is None or image.isNull():
            failures.append(f"{name} 无图像")
            continue
        if (image.width(), image.height()) != (w, h):
            failures.append(f"{name} 画面尺寸不符")
            continue
        if not _nonblack(image.constBits()):
            failures.append(f"{name} 全黑")
            continue
        verify()
        if failures:
            telemetry.fallback("capture", methods[0][0], name)
        return image, name
    raise ValueError("无法取得目标窗口客户区，未使用桌面截图。 " + " / ".join(failures))
