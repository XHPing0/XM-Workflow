# -*- coding: utf-8 -*-
"""抓图前的"我方窗口遮挡判定" + 被挡时的安全抓法。

现场问题
========
前台模式的抓图是 GetDC(0) + BitBlt(SRCCOPY) —— 抓的是**桌面合成画面**, 屏幕上是谁就
抓谁。于是只要本软件自己的窗口 (找图识别测试窗 / 图片识别设置窗 / 主编辑器) 压在识别
范围上, 抓回来的就是那块窗口的画面, 而且**没有任何提示**, 统一报"未找到匹配图片"。
用户现场: 识别范围 1717,1143,59,65 正好被测试窗盖住 -> 20 次全失败、每次 5ms。

为什么不用 SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE) 把自己排除掉
================================================================
历史上试过, 结果是每调用一次就触发 DWM 重组整屏 (窗口集体闪一下), 而且在录屏/远程
桌面里本窗口会变成纯黑 —— 所以 tools/image_test_capture_exclusion_check.py 明确把它
禁掉了。这里换一条路: **不动窗口的显示亲和性**, 只是"发现被自己挡住"时改用目标
窗口自身的抓法 (WGC, 与后台模式同一支), 抓到的画面与遮挡无关。

判定口径
========
  · 目标窗口就是前台窗口 -> 没有别的窗口能压在它上面 (置顶窗除外) -> 不判定;
  · 否则枚举顶层窗口 (EnumWindows 本身就是 z 序, 从最上面开始), 只认
      - 本进程的, 可见的, 没最小化的, 不是目标窗口自己的窗口,
      - 与识别矩形有交叠,
      - 且 z 序在目标窗口**之上** (没绑目标窗口时: 全部算)。
另外把"别的进程的窗口"也一并收集起来, 只作为提示信息, 不改变抓图方式。
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from typing import Any, Dict, List, Optional, Tuple

__all__ = ['enum_top_level_windows', 'find_occluders', 'describe_occluders',
           'capture_region_avoiding_self']


def _user32():
    return ctypes.windll.user32


def _root_window(hwnd: int) -> int:
    try:
        return int(_user32().GetAncestor(wintypes.HWND(int(hwnd)), 2) or int(hwnd))
    except Exception:
        return int(hwnd or 0)


def _foreground_root() -> int:
    try:
        return _root_window(int(_user32().GetForegroundWindow() or 0))
    except Exception:
        return 0


def _window_title(hwnd: int) -> str:
    try:
        u32 = _user32()
        n = int(u32.GetWindowTextLengthW(wintypes.HWND(int(hwnd))) or 0)
        if n <= 0:
            return ''
        buf = ctypes.create_unicode_buffer(int(n) + 1)
        u32.GetWindowTextW(wintypes.HWND(int(hwnd)), buf, int(n) + 1)
        return str(buf.value or '')
    except Exception:
        return ''


def _window_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    try:
        r = wintypes.RECT()
        if not _user32().GetWindowRect(wintypes.HWND(int(hwnd)), ctypes.byref(r)):
            return None
        w = int(r.right - r.left)
        h = int(r.bottom - r.top)
        if w <= 0 or h <= 0:
            return None
        return (int(r.left), int(r.top), w, h)
    except Exception:
        return None


def _is_cloaked(hwnd: int) -> bool:
    """被 DWM 隐藏 (UWP 挂起 / 别的虚拟桌面) 的窗口不算遮挡。"""
    try:
        val = ctypes.c_int(0)
        dwm = ctypes.windll.dwmapi
        hr = dwm.DwmGetWindowAttribute(wintypes.HWND(int(hwnd)), 14,
                                       ctypes.byref(val), ctypes.sizeof(val))
        if int(hr) != 0:
            return False
        return int(val.value) != 0
    except Exception:
        return False


def enum_top_level_windows() -> List[Dict[str, Any]]:
    """按 z 序 (最上面在前) 列出可见顶层窗口。"""
    out: List[Dict[str, Any]] = []
    try:
        u32 = _user32()
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        order = {'i': 0}

        def _cb(hwnd, _lp):
            try:
                order['i'] = int(order['i']) + 1
                idx = int(order['i'])
                if not u32.IsWindowVisible(wintypes.HWND(int(hwnd))):
                    return True
                if u32.IsIconic(wintypes.HWND(int(hwnd))):
                    return True
                if _is_cloaked(int(hwnd)):
                    return True
                rect = _window_rect(int(hwnd))
                if rect is None:
                    return True
                pid = wintypes.DWORD(0)
                u32.GetWindowThreadProcessId(wintypes.HWND(int(hwnd)), ctypes.byref(pid))
                out.append({'hwnd': int(hwnd), 'z': int(idx), 'rect': rect,
                            'pid': int(pid.value), 'title': _window_title(int(hwnd))})
            except Exception:
                pass
            return True

        u32.EnumWindows(WNDENUMPROC(_cb), 0)
    except Exception:
        return []
    return out


def _intersects(a, b) -> bool:
    try:
        ax, ay, aw, ah = (int(a[0]), int(a[1]), int(a[2]), int(a[3]))
        bx, by, bw, bh = (int(b[0]), int(b[1]), int(b[2]), int(b[3]))
        return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)
    except Exception:
        return False


def find_occluders(rect, target_hwnd: int = 0, *,
                   own_pid: Optional[int] = None,
                   windows: Optional[List[Dict[str, Any]]] = None,
                   foreground_root: Optional[int] = None) -> Dict[str, Any]:
    """识别矩形 (屏幕坐标) 上压着谁。

    返回 {'self': [...], 'others': [...], 'target_is_foreground': bool}。
    'self' = 本进程的遮挡窗口 (会改变抓图方式); 'others' = 别的进程 (只做提示)。
    windows / own_pid / foreground_root 可在离线自检里注入桩数据。
    """
    try:
        tgt = int(target_hwnd or 0)
    except Exception:
        tgt = 0
    try:
        me = int(os.getpid() if own_pid is None else own_pid)
    except Exception:
        me = -1
    fg = _root_window(tgt) if tgt else 0
    cur_fg = _foreground_root() if foreground_root is None else int(foreground_root)
    if tgt and cur_fg == fg:
        return {'self': [], 'others': [], 'target_is_foreground': True}
    if windows is None:
        windows = enum_top_level_windows()
    try:
        tgt_z = None
        for w in windows:
            if int(w.get('hwnd', 0) or 0) == tgt:
                tgt_z = int(w.get('z', 0) or 0)
                break
    except Exception:
        tgt_z = None
    mine: List[Dict[str, Any]] = []
    others: List[Dict[str, Any]] = []
    for w in windows or []:
        try:
            hwnd = int(w.get('hwnd', 0) or 0)
            if hwnd <= 0 or hwnd == tgt:
                continue
            if not _intersects(rect, w.get('rect') or (0, 0, 0, 0)):
                continue
            if tgt_z is not None and int(w.get('z', 0) or 0) > int(tgt_z):
                # z 序在目标窗口下面 -> 挡不住它
                continue
            item = {'hwnd': hwnd, 'title': str(w.get('title', '') or ''),
                    'rect': tuple(int(v) for v in (w.get('rect') or (0, 0, 0, 0)))}
            if int(w.get('pid', 0) or 0) == me:
                mine.append(item)
            else:
                others.append(item)
        except Exception:
            continue
    return {'self': mine, 'others': others, 'target_is_foreground': False}


def describe_occluders(items, limit: int = 3) -> str:
    parts = []
    for it in list(items or [])[:int(limit)]:
        try:
            x, y, w, h = it.get('rect') or (0, 0, 0, 0)
            t = str(it.get('title', '') or '').strip() or ('窗口#%d' % int(it.get('hwnd', 0) or 0))
            parts.append('%s(%d,%d,%d,%d)' % (t, int(x), int(y), int(w), int(h)))
        except Exception:
            continue
    return '、'.join(parts)


def capture_region_avoiding_self(rect, *, target_hwnd: int = 0, client_xywh=None,
                                 windows=None, own_pid=None, foreground_root=None
                                 ) -> Tuple[Any, Dict[str, Any]]:
    """被自己挡住时改走目标窗口自身的抓法。

    返回 (image_or_None, info)。info 里:
      occluded     识别矩形上压着本进程的窗口?
      used         'wgc' = 已改用目标窗口抓图; '' = 没被挡 / 没换成
      reason       'self_occluded_no_target' = 被挡又没绑定窗口 -> 调用方必须报错
      occluders    遮挡窗口描述文本
    """
    info: Dict[str, Any] = {'occluded': False, 'used': '', 'reason': '',
                            'occluders': '', 'others': ''}
    try:
        rect = (int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
    except Exception:
        return None, info
    try:
        found = find_occluders(rect, target_hwnd, own_pid=own_pid,
                               windows=windows, foreground_root=foreground_root)
    except Exception:
        return None, info
    info['others'] = describe_occluders(found.get('others') or [])
    mine = found.get('self') or []
    if not mine:
        return None, info
    info['occluded'] = True
    info['occluders'] = describe_occluders(mine)
    try:
        hwnd = int(target_hwnd or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0 or client_xywh is None:
        info['reason'] = 'self_occluded_no_target'
        return None, info
    try:
        cx, cy, cw, ch = (int(client_xywh[0]), int(client_xywh[1]),
                          int(client_xywh[2]), int(client_xywh[3]))
    except Exception:
        info['reason'] = 'self_occluded_no_target'
        return None, info
    try:
        from mainapp.worker.capture import wgc_capture
        if not wgc_capture.is_wgc_available():
            info['reason'] = 'self_occluded_no_backend'
            return None, info
        img = wgc_capture.capture_client_region(
            hwnd, int(rect[0]) - cx, int(rect[1]) - cy, int(rect[2]), int(rect[3]))
        if img is None or img.isNull():
            info['reason'] = 'self_occluded_no_backend'
            return None, info
        info['used'] = 'wgc'
        return img, info
    except Exception:
        info['reason'] = 'self_occluded_no_backend'
        return None, info
