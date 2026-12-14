import base64 as _afb
_afk = b'\xdbck\x8e\xa3\xcbKr\xa6\xd5\xf5]\x86\xf1!M\xb6\xf1\xcaey\xe7]\n'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv












import ctypes
import os
from ctypes import wintypes

from PySide6.QtCore import QRect
from PySide6.QtGui import QImage, QPixmap


SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
PW_CLIENTONLY = 0x00000001
PW_RENDERFULLCONTENT = 0x00000002
PW_CLIENT_RENDERFULLCONTENT = PW_CLIENTONLY | PW_RENDERFULLCONTENT


def _xba21():
    class _BIH(ctypes.Structure):
        _fields_ = [
            (_afd('uQo459mu'), wintypes.DWORD),
            (_afd('uQo858e/Iw=='), wintypes.LONG),
            (_afd('uQoj68qsIwY='), wintypes.LONG),
            (_afd('uQo74sKlLgE='), wintypes.WORD),
            (_afd('uQop59eIJAfIoQ=='), wintypes.WORD),
            (_afd('uQoo4c67ORfVppwy6A=='), wintypes.DWORD),
            (_afd('uQo459muAh/HspA='), wintypes.DWORD),
            (_afd('uQoz3sanOCLDp7g48pRT'), wintypes.LONG),
            (_afd('uQoy3sanOCLDp7g48pRT'), wintypes.LONG),
            (_afd('uQoo4tGeOBfC'), wintypes.DWORD),
            (_afd('uQoo4tGCJgLJp4E86IU='), wintypes.DWORD),
        ]
    return _BIH


def _xb5f6(hdc_mem, hbmp, w, h):
    try:
        gdi32 = ctypes.windll.gdi32
        _BIH = _xba21()
        bmi = _BIH()
        bmi.biSize = ctypes.sizeof(bmi)
        bmi.biWidth = w
        bmi.biHeight = -h
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        if not gdi32.GetDIBits(wintypes.HDC(hdc_mem), wintypes.HBITMAP(hbmp), 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS):
            return None
        return bytes(buf)
    except Exception:
        return None


def _xad38(buf_full, full_w, full_h, x, y, w, h):
    if not buf_full:
        return None
    row_bytes_full = full_w * 4
    cropped = bytearray(w * h * 4)
    for row in range(h):
        src_off = (y + row) * row_bytes_full + x * 4
        dst_off = row * w * 4
        cropped[dst_off:dst_off + w * 4] = buf_full[src_off:src_off + w * 4]
    return bytes(cropped)


def grab_image_via_printwindow(hwnd, region_x, region_y, region_w, region_h, client_w, client_h):
    







    hwnd = int(hwnd or 0)
    if hwnd <= 0:
        return None

    try:
        from mainapp.worker.capture import wgc_capture
        if wgc_capture.is_wgc_available():
            full_img = wgc_capture.capture_window(hwnd)
            if full_img is not None and not full_img.isNull():


                try:
                    cropped = wgc_capture.crop_client_region_from_full(
                        hwnd, full_img, int(region_x or 0), int(region_y or 0),
                        int(region_w or 0), int(region_h or 0))
                    if cropped is not None and not cropped.isNull():
                        return cropped
                except Exception:
                    pass
                # 裁剪失败时**不能**把整窗图当成结果返回: 调用方要的是识别范围
                # 那一小块, 拿整窗图当模板会永远匹配不上(表现为"识别不了")。
                # 只有确实要整块客户区时才返回原图, 否则继续走下面的 GDI 回退。
                _rw = int(region_w or 0)
                _rh = int(region_h or 0)
                if (int(region_x or 0) <= 0 and int(region_y or 0) <= 0
                        and _rw >= int(client_w or 0) and _rh >= int(client_h or 0)):
                    return full_img
    except Exception:
        pass

    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
    except Exception:
        return None
    x = max(0, int(region_x or 0))
    y = max(0, int(region_y or 0))
    w = max(1, min(int(client_w or region_w) - x, int(region_w or 0)))
    h = max(1, min(int(client_h or region_h) - y, int(region_h or 0)))
    cw = max(1, int(client_w or w))
    ch = max(1, int(client_h or h))
    if w <= 0 or h <= 0:
        return None
    hdc_screen = int(user32.GetDC(0) or 0)
    if not hdc_screen:
        return None
    try:
        hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_screen)) or 0)
        if not hdc_mem:
            return None
        try:
            hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_screen), cw, ch) or 0)
            if not hbmp:
                return None
            try:
                hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)
                ok = bool(user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), PW_CLIENT_RENDERFULLCONTENT))
                off_x = 0
                off_y = 0
                if not ok:
                    # PW_CLIENTONLY 不被该窗口支持时才退到"整窗渲染": 这时位图左上角
                    # 是窗口外框(含标题栏/边框)而不是客户区, 裁剪原点必须补上
                    # "客户区原点 - 窗口原点" 的偏移。少这一步, 模板就会整体错位
                    # (画面被往下挪一个标题栏高度), 现场表现正是
                    # "重新截图后识别不了, 重新框一次识别范围又正常"。
                    ok = bool(user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), PW_RENDERFULLCONTENT))
                    if ok:
                        try:
                            _wr = wintypes.RECT()
                            _cr = wintypes.RECT()
                            _pt = wintypes.POINT(0, 0)
                            user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(_wr))
                            user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(_cr))
                            user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(_pt))
                            off_x = int(_pt.x) - int(_wr.left)
                            off_y = int(_pt.y) - int(_wr.top)
                        except Exception:
                            off_x = 0
                            off_y = 0
                if not ok:
                    return None
                buf_full = _xb5f6(hdc_mem, hbmp, cw, ch)
                if not buf_full:
                    return None
                x = max(0, min(int(x) + int(off_x), max(0, cw - int(w))))
                y = max(0, min(int(y) + int(off_y), max(0, ch - int(h))))
                if x == 0 and y == 0 and w == cw and h == ch:
                    img = QImage(buf_full, w, h, QImage.Format_ARGB32).copy()
                    return None if img.isNull() else img
                cropped = _xad38(buf_full, cw, ch, x, y, w, h)
                if not cropped:
                    return None
                img = QImage(cropped, w, h, QImage.Format_ARGB32).copy()
                return None if img.isNull() else img
            finally:
                if hbmp_old:
                    gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
        finally:
            gdi32.DeleteDC(wintypes.HDC(hdc_mem))
    finally:
        user32.ReleaseDC(0, wintypes.HDC(hdc_screen))


def grab_pixmap_via_printwindow(hwnd, region_x, region_y, region_w, region_h, client_w, client_h):
    
    img = grab_image_via_printwindow(hwnd, region_x, region_y, region_w, region_h, client_w, client_h)
    if img is None:
        return None
    return QPixmap.fromImage(img)
    hwnd = int(hwnd or 0)
    if hwnd <= 0:
        return None
    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
    except Exception:
        return None
    x = max(0, int(region_x or 0))
    y = max(0, int(region_y or 0))
    w = max(1, min(int(client_w or region_w) - x, int(region_w or 0)))
    h = max(1, min(int(client_h or region_h) - y, int(region_h or 0)))
    cw = max(1, int(client_w or w))
    ch = max(1, int(client_h or h))
    if w <= 0 or h <= 0:
        return None
    hdc_screen = int(user32.GetDC(0) or 0)
    if not hdc_screen:
        return None
    try:
        hdc_mem = int(gdi32.CreateCompatibleDC(wintypes.HDC(hdc_screen)) or 0)
        if not hdc_mem:
            return None
        try:
            hbmp = int(gdi32.CreateCompatibleBitmap(wintypes.HDC(hdc_screen), cw, ch) or 0)
            if not hbmp:
                return None
            try:
                hbmp_old = int(gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp)) or 0)
                ok = bool(user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), PW_CLIENT_RENDERFULLCONTENT))
                off_x = 0
                off_y = 0
                if not ok:
                    # PW_CLIENTONLY 不被该窗口支持时才退到"整窗渲染": 这时位图左上角
                    # 是窗口外框(含标题栏/边框)而不是客户区, 裁剪原点必须补上
                    # "客户区原点 - 窗口原点" 的偏移。少这一步, 模板就会整体错位
                    # (画面被往下挪一个标题栏高度), 现场表现正是
                    # "重新截图后识别不了, 重新框一次识别范围又正常"。
                    ok = bool(user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(hdc_mem), PW_RENDERFULLCONTENT))
                    if ok:
                        try:
                            _wr = wintypes.RECT()
                            _cr = wintypes.RECT()
                            _pt = wintypes.POINT(0, 0)
                            user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(_wr))
                            user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(_cr))
                            user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(_pt))
                            off_x = int(_pt.x) - int(_wr.left)
                            off_y = int(_pt.y) - int(_wr.top)
                        except Exception:
                            off_x = 0
                            off_y = 0
                if not ok:
                    return None
                buf_full = _xb5f6(hdc_mem, hbmp, cw, ch)
                if not buf_full:
                    return None
                x = max(0, min(int(x) + int(off_x), max(0, cw - int(w))))
                y = max(0, min(int(y) + int(off_y), max(0, ch - int(h))))
                if x == 0 and y == 0 and w == cw and h == ch:
                    img = QImage(buf_full, w, h, QImage.Format_ARGB32).copy()
                    if img.isNull():
                        return None
                    return QPixmap.fromImage(img)
                cropped = _xad38(buf_full, cw, ch, x, y, w, h)
                if not cropped:
                    return None
                img = QImage(cropped, w, h, QImage.Format_ARGB32).copy()
                if img.isNull():
                    return None
                return QPixmap.fromImage(img)
            finally:
                if hbmp_old:
                    gdi32.SelectObject(wintypes.HDC(hdc_mem), wintypes.HGDIOBJ(hbmp_old))
                gdi32.DeleteObject(wintypes.HGDIOBJ(hbmp))
        finally:
            gdi32.DeleteDC(wintypes.HDC(hdc_mem))
    finally:
        user32.ReleaseDC(0, wintypes.HDC(hdc_screen))


import ctypes as _ct
from PySide6.QtCore import QObject, Signal, QMutex, QMutexLocker



POLL_HZ = 60
POLL_INTERVAL = 1.0 / POLL_HZ
MIN_SAVE_INTERVAL_MS = 80
DEFAULT_CHANGE_THRESHOLD = 0.02
MIN_CHANGE_THRESHOLD = 0.005
MAX_CHANGE_THRESHOLD = 0.5

# 「和已记录的每一张都不一样才保存」需要把已保存帧留在内存里参与比对。
# 这里给对比集一个总量上限: 超了就把**最老的帧**移出对比集 (它照样已经存盘/
# 已经进了图片列表, 只是不再参与去重判定), 避免长时间录制把内存吃爆。
MAX_COMPARE_BYTES = 64 * 1024 * 1024
COMPARE_CHUNK_FRAMES = 8


class BatchCaptureThread(QObject):
    



















    frame_captured = Signal(int, object)
    frame_saved = Signal(int, str, object)
    capture_progress = Signal(int, int)
    progress_changed = Signal(int, int, str)
    capture_finished = Signal(int)
    capture_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._mutex = QMutex()
        self._img_x = 0
        self._img_y = 0
        self._img_w = 0
        self._img_h = 0
        self._hwnd = 0
        self._client_w = 0
        self._client_h = 0
        self._duration_sec = 0
        self._change_threshold = DEFAULT_CHANGE_THRESHOLD
        self._min_interval_ms = MIN_SAVE_INTERVAL_MS
        self._save_dir = ""

    def configure(self, img_x, img_y, img_w, img_h, hwnd, client_w, client_h,
                  change_threshold=DEFAULT_CHANGE_THRESHOLD,
                  min_interval_ms=MIN_SAVE_INTERVAL_MS,
                  duration_sec=0):
        




        with QMutexLocker(self._mutex):
            self._img_x = int(img_x or 0)
            self._img_y = int(img_y or 0)
            self._img_w = int(img_w or 0)
            self._img_h = int(img_h or 0)
            self._hwnd = int(hwnd or 0)
            self._client_w = int(client_w or 0)
            self._client_h = int(client_h or 0)
            ct = float(change_threshold or 0)
            if ct < MIN_CHANGE_THRESHOLD:
                ct = MIN_CHANGE_THRESHOLD
            elif ct > MAX_CHANGE_THRESHOLD:
                ct = MAX_CHANGE_THRESHOLD
            self._change_threshold = ct
            mi = int(min_interval_ms or 0)
            if mi < 0:
                mi = 0
            elif mi > 1000:
                mi = 1000
            self._min_interval_ms = mi
            ds = int(duration_sec or 0)
            if ds < 0:
                ds = 0
            self._duration_sec = ds

    def set_save_dir(self, save_dir: str):
        



        with QMutexLocker(self._mutex):
            self._save_dir = str(save_dir or "").strip()

    def stop(self):
        with QMutexLocker(self._mutex):
            self._running = False

    def _is_running(self):
        with QMutexLocker(self._mutex):
            return self._running

    @staticmethod
    def _qimage_to_bytes(qimage):
        
        try:
            img = qimage.convertToFormat(QImage.Format_ARGB32)
        except Exception:
            img = qimage
        try:
            ptr = img.constBits()
            try:
                ptr.setsize(int(img.sizeInBytes()))
            except Exception:
                pass
            return bytes(ptr)
        except Exception:
            return b""

    @staticmethod
    def _compute_diff_ratio(prev_bytes, cur_bytes):
        


        if not prev_bytes or not cur_bytes:
            return 0.0
        if prev_bytes == cur_bytes:
            return 0.0
        n = min(len(prev_bytes), len(cur_bytes))
        if n <= 0 or (n % 4) != 0:
            return 0.0
        n_pixels = n // 4
        try:
            import numpy as _np
            prev = _np.frombuffer(prev_bytes[:n], dtype=_np.uint8).reshape(n_pixels, 4)
            cur = _np.frombuffer(cur_bytes[:n], dtype=_np.uint8).reshape(n_pixels, 4)
            diff_mask = (prev != cur).any(axis=1)
            return float(diff_mask.sum()) / float(n_pixels)
        except Exception:
            diff = 0
            for i in range(0, n, 4):
                if (prev_bytes[i] != cur_bytes[i] or prev_bytes[i+1] != cur_bytes[i+1]
                        or prev_bytes[i+2] != cur_bytes[i+2] or prev_bytes[i+3] != cur_bytes[i+3]):
                    diff += 1
            return float(diff) / float(n_pixels)

    def _capture_one(self, hwnd, img_x, img_y, img_w, img_h, client_w, client_h):
        if hwnd > 0:
            qimage = grab_image_via_printwindow(hwnd, img_x, img_y, img_w, img_h, client_w, client_h)
            if qimage is None:
                qimage = _xb163(img_x, img_y, img_w, img_h)
        else:
            qimage = _xb163(img_x, img_y, img_w, img_h)
        return qimage

    @staticmethod
    def _min_diff_ratio(saved_frames, cur_bytes, threshold):
        """当前帧与**所有已保存帧**的最小像素差异比例。

        与 _compute_diff_ratio 同一个口径 (任一通道不同即算该像素不同), 但从
        **最新**的帧往回比, 而且每帧只要攒够"已经比阈值不同"的像素就立刻收手:
          · 常见的"和刚存的那张一样" -> 第一帧就整帧扫完并返回, 几乎不花时间;
          · "和所有帧都不一样"(准备保存那一拍) -> 每帧只看 ~阈值比例 的像素,
            不会为了确认"确实不一样"把 N 张整图全扫一遍。
        结果精确: 任何一帧只要真的够像(比值 < 阈值)都不会被提前中断。
        """
        cur_len = len(cur_bytes or b"")
        if cur_len <= 0:
            return 0.0
        thr = float(threshold)
        frames = [b for b in reversed(list(saved_frames or [])) if b]
        best = 1.0
        for b in frames:
            if len(b) == cur_len and b == cur_bytes:
                return 0.0
        try:
            import numpy as _np
        except Exception:
            _np = None
        cur = None
        n_pixels = 0
        if _np is not None and (cur_len % 4) == 0:
            try:
                cur = _np.frombuffer(cur_bytes, dtype=_np.uint8).reshape(-1, 4)
                n_pixels = int(cur.shape[0])
            except Exception:
                cur = None
        if cur is None:
            for b in frames:
                r = BatchCaptureThread._compute_diff_ratio(b, cur_bytes)
                if r < best:
                    best = r
                    if best < thr:
                        return best
            return best
        need = thr * float(max(1, n_pixels))    # 差异像素达到它 = 这一帧"够不一样"
        step = max(1024, min(16384, n_pixels))
        for b in frames:
            if len(b) != cur_len:
                continue
            try:
                arr = _np.frombuffer(b, dtype=_np.uint8).reshape(-1, 4)
            except Exception:
                continue
            cnt = 0
            pos = 0
            while pos < n_pixels:
                seg = slice(pos, min(n_pixels, pos + step))
                try:
                    cnt += int((arr[seg] != cur[seg]).any(axis=1).sum())
                except Exception:
                    break
                if float(cnt) >= need:
                    break
                pos += step
            ratio = float(cnt) / float(max(1, n_pixels))
            if ratio < best:
                best = ratio
                if best < thr:
                    return best
        return best

    def run_capture(self):
        


        with QMutexLocker(self._mutex):
            img_x = self._img_x
            img_y = self._img_y
            img_w = self._img_w
            img_h = self._img_h
            hwnd = self._hwnd
            client_w = self._client_w
            client_h = self._client_h
            threshold = self._change_threshold
            min_interval_ms = self._min_interval_ms
            duration_sec = self._duration_sec
            self._running = True

        if img_w <= 0 or img_h <= 0:
            self.capture_error.emit(_afd('PvjVaSpMo/4lMG7pYGaBqyN5'))
            self.capture_finished.emit(0)
            return

        try:
            import ctypes as _ct
            _ct.windll.winmm.timeBeginPeriod(1)
        except Exception:
            pass

        import time as _t
        saved_count = 0
        saved_frames = []
        saved_bytes_total = 0
        last_save_ts = 0.0
        start_time = _t.perf_counter()
        end_time = (start_time + float(duration_sec)) if duration_sec > 0 else None
        next_poll = start_time

        while self._is_running():
            now = _t.perf_counter()
            if end_time is not None and now >= end_time:
                break
            if now < next_poll:
                sleep_for = next_poll - now
                if sleep_for > 0.005:
                    chunk = 0.05
                    while sleep_for > 0 and self._is_running():
                        if sleep_for > chunk:
                            _t.sleep(chunk)
                            now = _t.perf_counter()
                            sleep_for = next_poll - now
                        else:
                            _t.sleep(max(0, sleep_for))
                            break
                        if not self._is_running():
                            break
                else:
                    _t.sleep(max(0, sleep_for))

            if not self._is_running():
                break

            try:
                qimage = self._capture_one(hwnd, img_x, img_y, img_w, img_h, client_w, client_h)
            except Exception:
                qimage = None

            if qimage is not None and not qimage.isNull():
                cur_bytes = self._qimage_to_bytes(qimage)

                should_save = False
                if not saved_frames:
                    should_save = True
                else:
                    elapsed_ms = (_t.perf_counter() - last_save_ts) * 1000.0
                    if elapsed_ms >= float(min_interval_ms):
                        # 与**所有已保存帧**比, 取最小差异: 只要跟其中任何一张
                        # 够像(差异 < 阈值)就跳过。以前只跟上一张比, 于是
                        # 缓慢变化时会一路存下大量几乎一样的图。
                        ratio = self._min_diff_ratio(saved_frames, cur_bytes,
                                                     float(threshold))
                        if ratio >= float(threshold):
                            should_save = True

                if should_save:
                    saved_path = ""
                    if self._save_dir:

                        try:
                            import time as _ts
                            os.makedirs(self._save_dir, exist_ok=True)
                            saved_path = os.path.join(
                                self._save_dir,
                                f"AF_{int(_ts.time() * 1000)}_{int(saved_count)}.png",
                            )
                            ok = qimage.save(saved_path, _afd('iy0s'))
                            if not ok:
                                saved_path = ""
                        except Exception:
                            saved_path = ""
                    if saved_path:
                        try:
                            self.frame_saved.emit(int(saved_count), saved_path, qimage)
                        except Exception:
                            pass
                    else:
                        try:
                            self.frame_captured.emit(int(saved_count), qimage)
                        except Exception:
                            pass
                    saved_count += 1
                    saved_frames.append(cur_bytes)
                    saved_bytes_total += len(cur_bytes)
                    try:
                        while saved_frames and saved_bytes_total > MAX_COMPARE_BYTES:
                            saved_bytes_total -= len(saved_frames.pop(0))
                    except Exception:
                        saved_frames = saved_frames[-64:]
                    last_save_ts = _t.perf_counter()
                    try:
                        self.capture_progress.emit(int(saved_count), 0)
                    except Exception:
                        pass

            next_poll += POLL_INTERVAL
            now = _t.perf_counter()
            if now - next_poll > POLL_INTERVAL:
                next_poll = now + POLL_INTERVAL

        try:
            import ctypes as _ct2
            _ct2.windll.winmm.timeEndPeriod(1)
        except Exception:
            pass

        try:
            phase = _afd('PtTZayJXrd8E')
            if duration_sec > 0:
                phase = _afd('PtTZaw1Hrfo2')
            self.progress_changed.emit(int(saved_count), 0, phase)
        except Exception:
            pass

        self.capture_finished.emit(int(saved_count))


def _xb163(x, y, w, h):
    
    try:
        import ctypes as _c
        from ctypes import wintypes as _w
        user32 = _c.windll.user32
        gdi32 = _c.windll.gdi32
    except Exception:
        return None
    
    x, y, w, h = int(x), int(y), int(w), int(h)
    if w <= 0 or h <= 0:
        return None
    
    hdc_screen = int(user32.GetDC(0) or 0)
    if not hdc_screen:
        return None
    try:
        hdc_mem = int(gdi32.CreateCompatibleDC(_w.HDC(hdc_screen)) or 0)
        if not hdc_mem:
            return None
        try:
            hbmp = int(gdi32.CreateCompatibleBitmap(_w.HDC(hdc_screen), w, h) or 0)
            if not hbmp:
                return None
            try:
                hbmp_old = int(gdi32.SelectObject(_w.HDC(hdc_mem), _w.HGDIOBJ(hbmp)) or 0)
                if not gdi32.BitBlt(_w.HDC(hdc_mem), 0, 0, w, h, _w.HDC(hdc_screen), x, y, SRCCOPY):
                    return None
                _BIH = _xba21()
                bmi = _BIH()
                bmi.biSize = _c.sizeof(bmi)
                bmi.biWidth = w
                bmi.biHeight = -h
                bmi.biPlanes = 1
                bmi.biBitCount = 32
                bmi.biCompression = 0
                buf = _c.create_string_buffer(w * h * 4)
                if not gdi32.GetDIBits(_w.HDC(hdc_mem), _w.HBITMAP(hbmp), 0, h, buf, _c.byref(bmi), DIB_RGB_COLORS):
                    return None
                img = QImage(buf, w, h, QImage.Format_ARGB32).copy()
                if img.isNull():
                    return None
                return img
            finally:
                if hbmp_old:
                    gdi32.SelectObject(_w.HDC(hdc_mem), _w.HGDIOBJ(hbmp_old))
                gdi32.DeleteObject(_w.HGDIOBJ(hbmp))
        finally:
            gdi32.DeleteDC(_w.HDC(hdc_mem))
    finally:
        user32.ReleaseDC(0, _w.HDC(hdc_screen))
