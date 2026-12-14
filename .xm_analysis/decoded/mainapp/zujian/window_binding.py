import base64 as _afb
_afk = b'\r;\x83\xf8\x82a\x0c\xed\\\xdf\xdf\x01%\xc6\xd8\x02\x01\x85\x91\xf2\xae\x07\xf2U'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

import ctypes
import datetime
import queue
import threading
import time
from ctypes import wintypes
from types import MappingProxyType

from PySide6.QtCore import Qt, QTimer, QRect
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
)

from mainapp.zujian.lang_table import t as L


def _x997b(pid: int) -> str:
    try:
        pid = int(pid or 0)
    except Exception:
        pid = 0
    if pid <= 0:
        return ""
    try:
        k32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ""
        try:
            buf_len = wintypes.DWORD(4096)
            buf = ctypes.create_unicode_buffer(int(buf_len.value))
            q = k32.QueryFullProcessImageNameW
            q.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
            q.restype = wintypes.BOOL
            ok = q(handle, 0, buf, ctypes.byref(buf_len))
            if not ok:
                return ""
            return str(buf.value or "")
        finally:
            try:
                k32.CloseHandle(handle)
            except Exception:
                pass
    except Exception:
        return ""


def list_visible_windows():
    user32 = ctypes.windll.user32
    windows = []

    def _enum_cb(hwnd, _lparam):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            length = int(user32.GetWindowTextLengthW(hwnd) or 0)
            if length <= 0:
                return True
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            title = str(buff.value or "").strip()
            if not title:
                return True
            class_name = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, class_name, 256)
            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            rect = wintypes.RECT()
            try:
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                rect_list = [int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)]
            except Exception:
                rect_list = [0, 0, 0, 0]
            windows.append(
                {
                    'hwnd': int(hwnd),
                    'title': title,
                    'class_name': str(class_name.value or ""),
                    'pid': int(pid.value or 0),
                    'process_path': _x997b(int(pid.value or 0)),
                    'rect': rect_list,
                }
            )
        except Exception:
            return True
        return True

    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(_enum_cb)
    try:
        user32.EnumWindows(cb, 0)
    except Exception:
        return []

    try:
        windows.sort(key=lambda w: (str(w.get('title', "")), int(w.get('hwnd', 0))))
    except Exception:
        pass
    return windows


def _x2df7(hwnd: int) -> str:
    try:
        user32 = ctypes.windll.user32
        length = int(user32.GetWindowTextLengthW(wintypes.HWND(hwnd)) or 0)
        if length <= 0:
            return ""
        buff = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(wintypes.HWND(hwnd), buff, length + 1)
        return str(buff.value or "")
    except Exception:
        return ""


def _xcdde(hwnd: int) -> str:
    try:
        user32 = ctypes.windll.user32
        class_name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(wintypes.HWND(hwnd), class_name, 256)
        return str(class_name.value or "")
    except Exception:
        return ""


def _x9550(hwnd: int) -> int:
    try:
        user32 = ctypes.windll.user32
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        return int(pid.value or 0)
    except Exception:
        return 0


def _get_client_rect_screen(hwnd: int):
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        ok = user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect))
        if not ok:
            return None
        w = int(rect.right - rect.left)
        h = int(rect.bottom - rect.top)
        if w <= 0 or h <= 0:
            return None
        p1 = wintypes.POINT(0, 0)
        p2 = wintypes.POINT(w, h)
        user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(p1))
        user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(p2))
        left = int(p1.x)
        top = int(p1.y)
        right = int(p2.x)
        bottom = int(p2.y)
        if right <= left or bottom <= top:
            return None
        return [left, top, right, bottom]
    except Exception:
        return None


def _get_window_rect(hwnd: int):
    try:
        user32 = ctypes.windll.user32
        rect = wintypes.RECT()
        ok = user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))
        if not ok:
            return None
        left = int(rect.left)
        top = int(rect.top)
        right = int(rect.right)
        bottom = int(rect.bottom)
        if right <= left or bottom <= top:
            return None
        return [left, top, right, bottom]
    except Exception:
        return None


def _is_hwnd_valid(hwnd: int) -> bool:
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return False
    try:
        user32 = ctypes.windll.user32
        return bool(user32.IsWindow(wintypes.HWND(hwnd)))
    except Exception:
        return False


def _x29cc(s) -> str:
    try:
        return str(s or "").strip().lower()
    except Exception:
        return ""


def _x41b8(title: str) -> str:
    t = str(title or "").strip()
    if not t:
        return ""
    for sep in (' - ', ' | ', '-', '|'):
        try:
            if sep in t:
                return str(t.split(sep, 1)[0] or "").strip()
        except Exception:
            continue
    return t


def _score_match(saved: dict, cand: dict) -> int:
    score = 0

    sp = _x29cc(saved.get('process_path', ""))
    cp = _x29cc(cand.get('process_path', ""))
    if sp and cp:
        if sp == cp:
            score += 100
        else:
            try:
                if sp.endswith(cp) or cp.endswith(sp):
                    score += 80
            except Exception:
                pass

    sc = _x29cc(saved.get('class_name', ""))
    cc = _x29cc(cand.get('class_name', ""))
    if sc and cc and sc == cc:
        score += 30

    st = _x29cc(saved.get('title', ""))
    ct = _x29cc(cand.get('title', ""))
    if st and ct:
        if st == ct:
            score += 60
        else:
            try:
                if st in ct or ct in st:
                    score += 25
                else:
                    k = _x29cc(_x41b8(st))
                    if k and k in ct:
                        score += 15
            except Exception:
                pass




    try:
        s_rect = saved.get('rect')
        c_rect = cand.get('rect')
        if (isinstance(s_rect, (list, tuple)) and len(s_rect) == 4
                and isinstance(c_rect, (list, tuple)) and len(c_rect) == 4):
            dx = (int(s_rect[0]) + int(s_rect[2])) // 2 - (int(c_rect[0]) + int(c_rect[2])) // 2
            dy = (int(s_rect[1]) + int(s_rect[3])) // 2 - (int(c_rect[1]) + int(c_rect[3])) // 2
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= 8:
                score += 40
            elif dist <= 120:
                score += 25
            elif dist <= 600:
                score += 10
    except Exception:
        pass

    return int(score)


def _x91f2(hwnd: int, info: dict) -> bool:
    # 句柄"还有效"不等于"还是当初那个窗口": Windows 会复用句柄值, 重启后同一个
    # 数值可能落在别的程序窗口上 —— 采信前必须比对身份(进程路径/窗口类)。
    try:
        saved_proc = _x29cc(info.get('process_path', ""))
        if saved_proc:
            cur_proc = _x29cc(_x997b(_x9550(int(hwnd))))
            if cur_proc and cur_proc != saved_proc:
                if not (cur_proc.endswith(saved_proc) or saved_proc.endswith(cur_proc)):
                    return False
        saved_cls = _x29cc(info.get('class_name', ""))
        if saved_cls:
            cur_cls = _x29cc(_xcdde(int(hwnd)))
            if cur_cls and cur_cls != saved_cls:
                return False
    except Exception:
        pass
    return True


def _x7c19(a, b):
    # 两个窗口矩形的中心距; 有一个不是 4 元组就返回 None
    try:
        if (isinstance(a, (list, tuple)) and len(a) == 4
                and isinstance(b, (list, tuple)) and len(b) == 4):
            dx = (int(a[0]) + int(a[2])) // 2 - (int(b[0]) + int(b[2])) // 2
            dy = (int(a[1]) + int(a[3])) // 2 - (int(b[1]) + int(b[3])) // 2
            return (dx * dx + dy * dy) ** 0.5
    except Exception:
        pass
    return None


def _x7c1a(pid: int) -> bool:
    # 这个 pid 的进程还在吗 (只需要 SYNCHRONIZE 权限, 不需要读内存)
    try:
        pid = int(pid or 0)
    except Exception:
        return False
    if pid <= 0:
        return False
    try:
        k32 = ctypes.windll.kernel32
        SYNCHRONIZE = 0x00100000
        WAIT_TIMEOUT = 0x00000102
        h = k32.OpenProcess(SYNCHRONIZE, False, int(pid))
        if not h:
            return False
        try:
            return int(k32.WaitForSingleObject(h, 0)) == WAIT_TIMEOUT
        finally:
            try:
                k32.CloseHandle(h)
            except Exception:
                pass
    except Exception:
        return False


def _x2176(info: dict, owner=None) -> dict | None:
    if not isinstance(info, dict):
        return None
    try:
        old_hwnd = int(info.get('hwnd', 0) or 0)
    except Exception:
        old_hwnd = 0

    try:
        windows = list_visible_windows()
    except Exception:
        windows = []

    best = None
    best_score = -1
    for w in list(windows or []):
        if not isinstance(w, dict):
            continue
        try:
            hwnd = int(w.get('hwnd', 0) or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0 or hwnd == old_hwnd:
            continue
        if owner is not None and _x77a2(hwnd, owner):
            continue
        s = _score_match(info, w)
        if s > best_score:
            best_score = int(s)
            best = w

    if best is None:
        return None

    has_proc = bool(_x29cc(info.get('process_path', "")))
    if has_proc and int(best_score) < 100:
        return None
    if (not has_proc) and int(best_score) < 60:
        return None


    # ── 跨实例闸门 ──────────────────────────────────────────────────────
    # 身份(程序+标题+类名)三项全中就已经 190 分, 位置只是加分项 —— 同身份多开时
    # 这样会把卡片认到**另一台实例**的窗口上。现场: 只开一台模拟器时, 绑在另一台
    # 上的 5 张卡全被认到这一台上, 于是"只有一台被操作", 而且启动前检查也被骗过
    # (它认为窗口都在 -> 不弹提示)。
    #
    # 判据用保存记录里的 pid:
    #   * 进程还活着  -> 只是窗口被重建(同一实例), 按身份重绑是安全的, 不看位置;
    #   * 进程已经没了 -> 这一台实例关掉了, 绝不许跨实例乱认: 必须位置吻合,
    #     否则宁可判"窗口没找到"(启动检查会拦, 运行时报错并点名卡片)。
    _pid_alive = False
    try:
        _saved_pid = int(info.get('pid', 0) or 0)
        _pid_alive = _x7c1a(_saved_pid)
    except Exception:
        _pid_alive = False
    if not _pid_alive:
        _d = _x7c19(info.get('rect'), best.get('rect'))
        if _d is None or float(_d) > 600.0:
            return None

    try:
        new_hwnd = int(best.get('hwnd', 0) or 0)
    except Exception:
        new_hwnd = 0
    if not _is_hwnd_valid(new_hwnd):
        return None

    if owner is not None:
        _x77a3(new_hwnd, owner)
    try:
        info['hwnd'] = int(new_hwnd)
    except Exception:
        pass

    try:
        from mainapp.worker.capture import wgc_capture
        wgc_capture.prewarm_stream_async(int(new_hwnd))
    except Exception:
        pass
    try:
        info['pid'] = int(best.get('pid', 0) or 0)
    except Exception:
        pass
    try:
        info['title'] = str(best.get('title', info.get('title', "")) or "")
    except Exception:
        pass
    try:
        info['class_name'] = str(best.get('class_name', info.get('class_name', "")) or "")
    except Exception:
        pass
    try:
        info['process_path'] = str(best.get('process_path', info.get('process_path', "")) or "")
    except Exception:
        pass
    try:
        rect = _get_window_rect(int(new_hwnd))
        if rect is not None:
            info['rect'] = rect
    except Exception:
        pass
    try:
        client_rect = _get_client_rect_screen(int(new_hwnd))
        if client_rect is not None:
            info['client_rect'] = client_rect
    except Exception:
        pass
    try:
        info['rebound_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        pass
    return info



_x7306: dict = {}
_x25a1 = threading.Lock()
_xfb01 = 3.0


def _make_rebind_cache_key(info: dict) -> tuple:
    




    def _rect_tuple(v) -> tuple:
        try:
            if isinstance(v, (list, tuple)) and len(v) == 4:
                return tuple(int(x) for x in v)
        except Exception:
            pass
        return ()

    return (
        str(info.get('process_path', "") or ""),
        str(info.get('title', "") or ""),
        str(info.get('class_name', "") or ""),
        int(info.get('pid', 0) or 0),
        _rect_tuple(info.get('rect')),
    )


def _x9da6(key: tuple) -> int | None:
    try:
        with _x25a1:
            entry = _x7306.get(key)
        if entry is None:
            return None
        ts, hwnd = entry
        if (time.monotonic() - ts) > _xfb01:
            return None
        return int(hwnd)
    except Exception:
        return None


def _xff2c(key: tuple, hwnd: int) -> None:
    try:
        with _x25a1:
            _x7306[key] = (time.monotonic(), int(hwnd))
    except Exception:
        pass


_x77a4: dict = {}
_x77a4_lock = threading.Lock()
_x77a4_ttl = 120.0


def _x77a1(info) -> tuple:
    # 卡片身份: 显式绑到同一句柄的卡片共享占用权(允许有意共用一个窗口),
    # 否则按绑定快照区分 —— 多开实例因此互不冲突。
    try:
        h = int(info.get('hwnd', 0) or 0)
    except Exception:
        h = 0
    if h > 0:
        return (1, h)
    try:
        return (2,) + _make_rebind_cache_key(dict(info))
    except Exception:
        return (2, id(info))


def _x77a2(hwnd: int, owner) -> bool:
    # True = 该窗口已被"别的卡片"占用(同一张卡 / 同一显式绑定不算冲突)
    if int(hwnd or 0) <= 0 or owner is None:
        return False
    try:
        with _x77a4_lock:
            ent = _x77a4.get(int(hwnd))
            if ent is None:
                return False
            ts, who = ent
            if (time.monotonic() - ts) > _x77a4_ttl:
                _x77a4.pop(int(hwnd), None)
                return False
            return who != owner
    except Exception:
        return False


def _x77a3(hwnd: int, owner) -> None:
    if int(hwnd or 0) <= 0 or owner is None:
        return
    try:
        with _x77a4_lock:
            _x77a4[int(hwnd)] = (time.monotonic(), owner)
    except Exception:
        pass


def _x77a5(owner, info) -> int:
    # 本卡片此前分到过哪个窗口 —— 仍然有效且身份吻合就继续用, 避免每次重绑
    # 重新按位置打分导致两张卡互换窗口。
    if owner is None:
        return 0
    try:
        with _x77a4_lock:
            for h, (ts, who) in list(_x77a4.items()):
                if who != owner:
                    continue
                if _is_hwnd_valid(h) and _x91f2(h, info):
                    _x77a4[h] = (time.monotonic(), who)
                    return int(h)
    except Exception:
        pass
    return 0


def resolve_bound_hwnd(info) -> int:
    








    if not isinstance(info, dict) and not isinstance(info, MappingProxyType):
        try:
            if info is None:
                return 0
        except Exception:
            return 0
    if info is None:
        return 0

    saved_hwnd = 0
    try:
        saved_hwnd = int(info.get('hwnd', 0) or 0)
    except Exception:
        saved_hwnd = 0

    try:
        owner = _x77a1(dict(info))
    except Exception:
        owner = None

    if saved_hwnd > 0 and _is_hwnd_valid(saved_hwnd) and _x91f2(saved_hwnd, info):
        try:
            _xff2c(_make_rebind_cache_key(dict(info)), saved_hwnd)
        except Exception:
            pass
        _x77a3(saved_hwnd, owner)
        return saved_hwnd

    cache_key = None
    try:
        cache_key = _make_rebind_cache_key(dict(info))
    except Exception:
        cache_key = None
    if cache_key is not None:
        cached_hwnd = _x9da6(cache_key)
        if cached_hwnd is not None and cached_hwnd > 0 and _is_hwnd_valid(cached_hwnd):
            _x77a3(cached_hwnd, owner)
            return cached_hwnd

    try:
        sticky = _x77a5(owner, info)
    except Exception:
        sticky = 0
    if sticky > 0:
        return int(sticky)

    try:
        info_copy = dict(info)
    except Exception:
        info_copy = None
    if info_copy is None:
        return 0
    rebinded = _x2176(info_copy, owner)
    if not isinstance(rebinded, dict):
        return 0
    try:
        new_hwnd = int(rebinded.get('hwnd', 0) or 0)
    except Exception:
        new_hwnd = 0
    if new_hwnd > 0 and _is_hwnd_valid(new_hwnd):
        if cache_key is not None:
            _xff2c(cache_key, new_hwnd)
        return new_hwnd
    return 0


class WindowBindingPickerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(L('dlg_wb_title'))
        try:
            flags = Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint
            try:
                flags |= Qt.WindowTransparentForInput
            except Exception:
                pass
            self.setWindowFlags(flags)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_TranslucentBackground, True)
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        except Exception:
            pass

        self._hover_hwnd = 0
        self._hover_title = ""
        self._hover_rect = None
        self._selected = None

        self._last_l = False
        self._last_r = False
        self._last_esc = False

        self._timer = QTimer(self)
        self._timer.setInterval(25)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _ensure_click_through(self):
        hwnd = 0
        try:
            hwnd = int(self.winId() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return
        try:
            user32 = ctypes.windll.user32
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            cur = int(user32.GetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE) or 0)
            want = int(cur) | int(WS_EX_LAYERED) | int(WS_EX_TRANSPARENT)
            if want != cur:
                user32.SetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE, want)
        except Exception:
            return

    def showEvent(self, event):
        super().showEvent(event)
        try:
            scr = QApplication.primaryScreen()
            if scr is not None:
                self.setGeometry(scr.virtualGeometry())
        except Exception:
            pass
        try:
            self._ensure_click_through()
        except Exception:
            pass

    def _physical_to_local(self, pt_x: int, pt_y: int):
        
        try:
            hwnd = int(self.winId() or 0)
            if hwnd <= 0:
                return int(pt_x), int(pt_y)
            user32 = ctypes.windll.user32
            rct = wintypes.RECT()
            user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rct))
            ox = int(rct.left)
            oy = int(rct.top)
            pw = max(1, int(rct.right - rct.left))
            qw = max(1, self.width())
            dpr = float(pw) / float(qw)
            lx = int(pt_x) - ox
            ly = int(pt_y) - oy
            if dpr != 1.0:
                return int(lx / dpr), int(ly / dpr)
            return int(lx), int(ly)
        except Exception:
            return int(pt_x), int(pt_y)

    def closeEvent(self, event):
        try:
            if self._timer.isActive():
                self._timer.stop()
        except Exception:
            pass
        super().closeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = self._hover_rect
        if rect:
            lx, ly = self._physical_to_local(int(rect[0]), int(rect[1]))
            rx, ry = self._physical_to_local(int(rect[2]), int(rect[3]))
            r = QRect(lx, ly, rx - lx, ry - ly)
            fill = QColor(255, 180, 80, 50)
            border = QColor(255, 180, 80, 220)
            p.fillRect(r, fill)
            pen = QPen(border, 2)
            p.setPen(pen)
            p.drawRect(r)
        p.end()

    def selected_window_info(self):
        return self._selected

    def _tick(self):
        self._update_hover()
        self._check_inputs()

    def _update_hover(self):
        user32 = ctypes.windll.user32
        pt = wintypes.POINT()
        ok = user32.GetCursorPos(ctypes.byref(pt))
        if not ok:
            return
        hwnd = int(user32.WindowFromPoint(pt) or 0)
        try:
            if hwnd == int(self.winId() or 0):
                if self._hover_hwnd != 0:
                    self._hover_hwnd = 0
                    self._hover_rect = None
                    self._hover_title = ""
                    self.update()
                return
        except Exception:
            pass
        if hwnd <= 0:
            if self._hover_hwnd != 0:
                self._hover_hwnd = 0
                self._hover_rect = None
                self._hover_title = ""
                self.update()
            return
        try:
            GA_ROOT = 2
            hwnd = int(user32.GetAncestor(wintypes.HWND(hwnd), GA_ROOT) or hwnd)
        except Exception:
            pass
        if hwnd <= 0:
            return
        try:
            cls = _xcdde(hwnd).strip()
        except Exception:
            cls = ""
        if cls in {'Progman', 'WorkerW'}:
            if self._hover_hwnd != 0:
                self._hover_hwnd = 0
                self._hover_rect = None
                self._hover_title = ""
                self.update()
            return
        try:
            if not bool(user32.IsWindowVisible(wintypes.HWND(hwnd))):
                return
        except Exception:
            pass
        client_rect = _get_client_rect_screen(hwnd)
        if client_rect is None:
            client_rect = _get_window_rect(hwnd)
        if client_rect is None:
            return
        title = _x2df7(hwnd).strip()
        if hwnd != self._hover_hwnd or client_rect != self._hover_rect or title != self._hover_title:
            self._hover_hwnd = hwnd
            self._hover_rect = client_rect
            self._hover_title = title
            self.update()

    def _check_inputs(self):
        user32 = ctypes.windll.user32

        def _down(vk: int) -> bool:
            try:
                return bool(int(user32.GetAsyncKeyState(vk)) & 0x8000)
            except Exception:
                return False

        l = _down(0x01)
        r = _down(0x02)
        esc = _down(0x1B)

        if (not self._last_l) and l:
            self._select_current()
            return
        if (not self._last_r) and r:
            self.reject()
            return
        if (not self._last_esc) and esc:
            self.reject()
            return

        self._last_l = l
        self._last_r = r
        self._last_esc = esc

    def _select_current(self):
        hwnd = int(self._hover_hwnd or 0)
        if hwnd <= 0:
            return
        title = _x2df7(hwnd).strip()
        cls = _xcdde(hwnd).strip()
        pid = _x9550(hwnd)
        proc = _x997b(pid)
        client_rect = _get_client_rect_screen(hwnd)
        win_rect = _get_window_rect(hwnd)
        info = {
            'hwnd': hwnd,
            'title': title,
            'class_name': cls,
            'pid': pid,
            'process_path': proc,
            'rect': win_rect or (client_rect or [0, 0, 0, 0]),
            'client_rect': client_rect or (win_rect or [0, 0, 0, 0]),
        }
        try:
            info['bound_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            pass
        self._selected = info


        try:
            from mainapp.worker.capture import wgc_capture
            wgc_capture.prewarm_stream_async(int(hwnd))
        except Exception:
            pass
        self.accept()


def select_window(parent=None):
    dlg = WindowBindingPickerDialog(parent=None)
    res = dlg.exec()
    if res != QDialog.Accepted:
        return None
    return dlg.selected_window_info()


def dialog_target_hwnd(dialog) -> int:
    



    try:
        sel = getattr(dialog, 'target_selector', None)
        if sel is not None and callable(getattr(sel, 'bound_hwnd', None)):
            return int(sel.bound_hwnd() or 0)
    except Exception:
        pass
    return 0












class _ForegroundService:
    

    def __init__(self):
        self._req_q: 'queue.Queue' = queue.Queue()
        self._thread: 'threading.Thread | None' = None
        self._lock = threading.Lock()

    def _ensure_started(self) -> bool:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return True
            try:
                t = threading.Thread(target=self._run, daemon=True, name='af-foreground-svc')
                t.start()
                self._thread = t
                return True
            except Exception:
                return False

    def _run(self) -> None:

        try:
            user32 = ctypes.windll.user32
            user32.CreateWindowExW(0, 'STATIC', 'af_fg_svc', 0,
                                   0, 0, 0, 0, None, None, None, None)
        except Exception:
            pass
        msg = wintypes.MSG()
        while True:
            try:
                while bool(user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1)):
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
            except Exception:
                pass
            try:
                item = self._req_q.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                hwnd, resp = item
                self._activate(int(hwnd), resp)
            except Exception:
                pass

    def _activate(self, hwnd: int, resp: 'queue.Queue') -> None:



        if _x9125(int(hwnd or 0)):
            try:
                resp.put({'ok': True, 'fg': int(hwnd), 'attached': False})
            except Exception:
                pass
            return
        user32 = ctypes.windll.user32
        result = {'ok': False, 'fg': 0, 'attached': False}
        try:
            try:
                if bool(user32.IsIconic(wintypes.HWND(hwnd))):
                    user32.ShowWindow(wintypes.HWND(hwnd), 9)
            except Exception:
                pass
            try:
                cur_tid = int(ctypes.windll.kernel32.GetCurrentThreadId() or 0)
                tgt_tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), None) or 0)
            except Exception:
                cur_tid = tgt_tid = 0
            attached = False
            if cur_tid > 0 and tgt_tid > 0 and cur_tid != tgt_tid:
                try:
                    attached = bool(user32.AttachThreadInput(
                        wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(True)))
                except Exception:
                    attached = False
            result['attached'] = bool(attached)






            try:
                user32.keybd_event(0x12, 0, 0, 0)
                user32.keybd_event(0x12, 0, 0x0002, 0)
            except Exception:
                pass
            try:
                time.sleep(0.03)
            except Exception:
                pass



            ok = bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))
            if not ok:

                try:
                    user32.keybd_event(0x12, 0, 0, 0)
                    user32.keybd_event(0x12, 0, 0x0002, 0)
                except Exception:
                    pass
                ok = bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))
            try:
                user32.SetActiveWindow(wintypes.HWND(hwnd))
            except Exception:
                pass
            try:
                user32.SetFocus(wintypes.HWND(hwnd))
            except Exception:
                pass
            result['ok'] = bool(ok)

            try:
                SWP_NOMOVE = 0x0002
                SWP_NOSIZE = 0x0001
                SWP_NOACTIVATE = 0x0010
                user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(-1), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
                user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(-2), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
            except Exception:
                pass

            fg_now = 0
            deadline = time.monotonic() + 1.0
            while time.monotonic() < deadline:
                try:
                    fg_now = int(user32.GetForegroundWindow() or 0)
                except Exception:
                    fg_now = 0
                if fg_now == hwnd:
                    break
                time.sleep(0.02)
            result['fg'] = int(fg_now)
        except Exception:
            pass
        finally:
            try:
                if result['attached']:
                    try:
                        user32.AttachThreadInput(
                            wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(False))
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                resp.put(result)
            except Exception:
                pass

    def available(self) -> bool:
        return self._ensure_started()

    def bring_to_front(self, hwnd: int, timeout_s: float = 3.0) -> bool:
        
        if not self._ensure_started():
            return False
        resp: 'queue.Queue' = queue.Queue()
        try:
            self._req_q.put((int(hwnd), resp))
        except Exception:
            return False
        try:
            info = resp.get(timeout=max(0.5, float(timeout_s or 3.0)))
        except queue.Empty:
            return False
        try:
            return int(info.get('fg', 0) or 0) == int(hwnd)
        except Exception:
            return False


_FG_SERVICE = _ForegroundService()


def prewarm_foreground_service() -> None:
    



    try:
        _FG_SERVICE.available()
    except Exception:
        pass


def _x9125(hwnd: int) -> bool:
    








    try:
        user32 = ctypes.windll.user32
        hwnd = int(hwnd or 0)
        if hwnd <= 0:
            return False
        if bool(user32.IsIconic(wintypes.HWND(hwnd))):
            return False
        fg = int(user32.GetForegroundWindow() or 0)
        if fg <= 0:
            return False
        GA_ROOT = 2
        fg_root = int(user32.GetAncestor(wintypes.HWND(fg), GA_ROOT) or fg)
        tgt_root = int(user32.GetAncestor(wintypes.HWND(hwnd), GA_ROOT) or hwnd)
        return fg_root == tgt_root
    except Exception:
        return False


def wait_window_foreground(hwnd: int, timeout_s: float = 2.0) -> bool:
    








    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return False
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False

    try:
        if int(user32.GetForegroundWindow() or 0) == hwnd:
            return True
    except Exception:
        pass
    deadline = time.monotonic() + max(0.1, float(timeout_s or 2.0))
    while True:
        if time.monotonic() >= deadline:
            break
        try:
            if not bool(user32.IsWindow(wintypes.HWND(hwnd))):
                return False
            if bool(user32.IsIconic(wintypes.HWND(hwnd))):
                user32.ShowWindow(wintypes.HWND(hwnd), 9)
        except Exception:
            pass
        try:
            fg = int(user32.GetForegroundWindow() or 0)
        except Exception:
            fg = 0
        if fg == hwnd:


            try:
                time.sleep(0.05)
            except Exception:
                pass
            return True
        try:
            time.sleep(0.02)
        except Exception:
            break

    try:
        return int(user32.GetForegroundWindow() or 0) == hwnd
    except Exception:
        return False


def _x8f31(hwnd: int) -> bool:
    # 窗口是否"露在屏幕上": 客户区采样点全部命中它自己。
    # 屏幕取图只要看得见就行, 不需要它在前台。
    try:
        user32 = ctypes.windll.user32
        hwnd = int(hwnd or 0)
        if hwnd <= 0 or not _is_hwnd_valid(hwnd):
            return False
        if bool(user32.IsIconic(wintypes.HWND(hwnd))):
            return False
        cr = _get_client_rect_screen(hwnd)
        if cr is None:
            return False
        left, top, right, bottom = (int(v) for v in cr)
        if (right - left) < 8 or (bottom - top) < 8:
            return False
        GA_ROOT = 2
        for fx, fy in ((0.5, 0.5), (0.25, 0.25), (0.75, 0.25),
                       (0.25, 0.75), (0.75, 0.75)):
            px = int(left + (right - left) * fx)
            py = int(top + (bottom - top) * fy)
            pt = wintypes.POINT(px, py)
            h = int(user32.WindowFromPoint(pt) or 0)
            if h <= 0:
                return False
            if int(user32.GetAncestor(wintypes.HWND(h), GA_ROOT) or h) != hwnd:
                return False
        return True
    except Exception:
        return False


def ensure_window_visible_for_capture(hwnd: int) -> bool:
    # 前台识别取图前的"置前": 只要求窗口在屏幕上露着, **不要求它在前台**。
    # 原来每帧都抢前台会带来两个现场问题:
    #   1) 多开时几张前台识别卡互相把对方的窗口顶下去, 前台来回跳;
    #   2) 抢前台要注入一次 Alt 去绕前台锁, 而 Alt 会打断并发中的点击 ——
    #      现场表现就是"两个窗口只有一个点得动, 偶尔才两个都成"。
    try:
        hwnd = int(hwnd or 0)
    except Exception:
        return False
    if hwnd <= 0:
        return False
    if _x9125(hwnd) or _x8f31(hwnd):
        return True
    return bool(bring_window_to_front(hwnd))


def bring_window_to_front(hwnd: int, *, wait: bool = True, timeout_s: float = 2.0) -> bool:
    




















    try:
        hwnd = int(hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return False
    try:
        if not _is_hwnd_valid(int(hwnd)):
            return False
    except Exception:
        return False











    if _x9125(int(hwnd)):
        return True






    try:
        if not _FG_SERVICE.available():

            raise RuntimeError('foreground service unavailable')
        if _FG_SERVICE.bring_to_front(int(hwnd)):
            return True



        return False
    except Exception:
        pass

    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False
    try:
        kernel32 = ctypes.windll.kernel32
    except Exception:
        kernel32 = None

    try:
        if bool(user32.IsIconic(wintypes.HWND(hwnd))):
            user32.ShowWindow(wintypes.HWND(hwnd), 9)
    except Exception:
        pass




    cur_tid = 0
    tgt_tid = 0
    try:
        if kernel32 is not None:
            cur_tid = int(kernel32.GetCurrentThreadId() or 0)
        tgt_tid = int(user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), None) or 0)
    except Exception:
        pass
    attached = False
    if cur_tid > 0 and tgt_tid > 0 and cur_tid != tgt_tid:
        try:
            attached = bool(user32.AttachThreadInput(
                wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(True)))
        except Exception:
            attached = False

    try:
        try:
            user32.BringWindowToTop(wintypes.HWND(hwnd))
        except Exception:
            pass
        try:
            activated = bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))
        except Exception:
            activated = False
        if not activated:

            try:
                user32.keybd_event(0x12, 0, 0, 0)
                user32.keybd_event(0x12, 0, 0x0002, 0)
            except Exception:
                pass
            try:
                user32.BringWindowToTop(wintypes.HWND(hwnd))
            except Exception:
                pass
            try:
                activated = bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))
            except Exception:
                activated = False
        try:
            user32.SetActiveWindow(wintypes.HWND(hwnd))
        except Exception:
            pass
        try:
            user32.SetFocus(wintypes.HWND(hwnd))
        except Exception:
            pass
    finally:
        if attached:
            try:
                user32.AttachThreadInput(
                    wintypes.DWORD(cur_tid), wintypes.DWORD(tgt_tid), wintypes.BOOL(False))
            except Exception:
                pass



    try:
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOACTIVATE = 0x0010
        HWND_TOPMOST = -1
        HWND_NOTOPMOST = -2
        user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_TOPMOST), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_NOTOPMOST), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    except Exception:
        pass




    if wait:
        return wait_window_foreground(int(hwnd), timeout_s=float(timeout_s or 2.0))
    return True
