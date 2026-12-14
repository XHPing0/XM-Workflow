"""后台键鼠「多种模式」—— 按窗口挑不同的后台投递方式。

为什么需要它 (现场): 同一个后台方式, 有的窗口收得到, 有的完全没反应。
根因在窗口自己怎么读输入:
  * 普通程序的输入框: 顶层窗口 + PostMessage 就到;
  * 模拟器 / 游戏 (MuMu、雷电、Unity): 输入往往由**子渲染窗口**接收;
    有的只认**同步消息**, 有的要求窗口"看起来是激活的", 有的只读 **Raw Input**。
所以"一个后台模式通吃"是不可能的 —— 这里把做法拆成可选几档, 用「后台测试工具」
对着目标窗口逐个试, 哪个能动就存哪个 (按窗口记, 见 set_window_mode)。

模式 (id / 做法):
  auto   自动  : 命中子窗口 + PostMessage, 失败回退同步消息 (老行为, 默认)
  top    后台1 : 只投顶层窗口消息 (最轻)
  child  后台2 : 先定位真正接收输入的子窗口再投消息 (支持多子窗口的窗口)
  sync   后台3 : 同步 SendMessageTimeout 投递 (消息循环会丢 PostMessage 的窗口)
  active 后台4 : 先假激活目标线程 (AttachThreadInput + SetFocus) 再投消息
  raw    后台5 : 在目标进程里造一份 RAWINPUT, 用 WM_INPUT 投进去 (模拟 Raw Input)
  both   后台6 : 顶层 + 子窗口两条路都发 (各收一半的窗口)

别名表把别的工具的叫法也映射进来 (normal/windows/windows2/windows3/dx/vnc),
从那些工具迁过来的用户按名字也能选到等价做法。
"""
from __future__ import annotations
import base64 as _afb
_afk = b'f6\x0aN^R\x1dV_8+m\x04\x10<Z(A\x0d\x071}+2'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode('utf-8')
    return _afv


import ctypes
import threading
import time
from ctypes import wintypes

# ── 模式表 ──────────────────────────────────────────────────────────────
MODE_AUTO = _afd('B0N+IQ==')
MODE_TOP = _afd('Ell6')
MODE_CHILD = _afd('BV5jIjo=')
MODE_SYNC = _afd('FU9kLQ==')
MODE_ACTIVE = _afd('B1V+Jyg3')
MODE_RAW = _afd('FFd9')
MODE_BOTH = _afd('BFl+Jg==')

MODE_ORDER = (MODE_AUTO, MODE_TOP, MODE_CHILD, MODE_SYNC, MODE_ACTIVE, MODE_RAW, MODE_BOTH)

MODE_LABEL_KEYS = {
    MODE_AUTO: _afd('BFFVIzE2eAk+TV8C'), MODE_TOP: _afd('BFFVIzE2eAkrV1s='),
    MODE_CHILD: _afd('BFFVIzE2eAk8UEIBYA=='), MODE_SYNC: _afd('BFFVIzE2eAksQUUO'),
    MODE_ACTIVE: _afd('BFFVIzE2eAk+W18EcnU='), MODE_RAW: _afd('BFFVIzE2eAktWVw='),
    MODE_BOTH: _afd('BFFVIzE2eAk9V18F'),
}
# 界面上的简称: 后台1..后台6 (用户就是这么叫的)
MODE_SHORT_KEYS = {
    MODE_AUTO: _afd('BFFVIzE2eAk+TV8C'), MODE_TOP: _afd('BFFVIzE2eAlu'),
    MODE_CHILD: _afd('BFFVIzE2eAlt'), MODE_SYNC: _afd('BFFVIzE2eAls'),
    MODE_ACTIVE: _afd('BFFVIzE2eAlr'), MODE_RAW: _afd('BFFVIzE2eAlq'),
    MODE_BOTH: _afd('BFFVIzE2eAlp'),
}
MODE_TECH_KEYS = {
    MODE_AUTO: _afd('BFFVIzE2eAk+TV8CW3RZKUs='), MODE_TOP: _afd('BFFVIzE2eAkrV1syYHVPOQ=='),
    MODE_CHILD: _afd('BFFVIzE2eAk8UEIBYE9YP1si'), MODE_SYNC: _afd('BFFVIzE2eAksQUUOW3RZKUs='),
    MODE_ACTIVE: _afd('BFFVIzE2eAk+W18EcnVjPk0ybg=='), MODE_RAW: _afd('BFFVIzE2eAktWVwyYHVPOQ=='),
    MODE_BOTH: _afd('BFFVIzE2eAk9V18FW3RZKUs='),
}
MODE_ALIASES = {
    _afd('jrGgq9T6'): MODE_AUTO, _afd('g7+Hq9Hi'): MODE_AUTO, _afd('CFl4Iz8+'): MODE_AUTO,
    _afd('g6aEq9HiLA=='): MODE_TOP, _afd('EV9kKjElbg=='): MODE_TOP,
    _afd('g6aEq9HiLw=='): MODE_CHILD, _afd('EV9kKjElbmQ='): MODE_CHILD, _afd('EV9kKjElbmU='): MODE_CHILD,
    _afd('g6aEq9HiLg=='): MODE_SYNC, _afd('EFhp'): MODE_SYNC,
    _afd('g6aEq9HiKQ=='): MODE_ACTIVE, _afd('Ak4='): MODE_ACTIVE, _afd('Ak44'): MODE_ACTIVE,
    _afd('g6aEq9HiKA=='): MODE_RAW, _afd('FFd9YDc8bSMr'): MODE_RAW,
    _afd('g6aEq9HiKw=='): MODE_BOTH,
}


def normalize_mode(value) -> str:
    s = str(value or _afd('')).strip()
    if not s:
        return MODE_AUTO
    if s in MODE_ORDER:
        return s
    got = MODE_ALIASES.get(s) or MODE_ALIASES.get(s.lower())
    return got or MODE_AUTO


def mode_label_key(mode) -> str:
    return MODE_LABEL_KEYS.get(normalize_mode(mode), MODE_LABEL_KEYS[MODE_AUTO])


def mode_short_key(mode) -> str:
    return MODE_SHORT_KEYS.get(normalize_mode(mode), MODE_SHORT_KEYS[MODE_AUTO])


def mode_tech_key(mode) -> str:
    return MODE_TECH_KEYS.get(normalize_mode(mode), MODE_TECH_KEYS[MODE_AUTO])


def available_modes():
    return MODE_ORDER


# ── 窗口 <-> 模式: 内存绑定 + 「窗口绑定.json」持久化 ─────────────────────
BG_MODE_KEY = _afd('g6aEq9Hi+/7+3Zfi')
# 卡片上那个下拉框存进 card params 的键 (键盘/鼠标卡片设置里的「后台注入模式」)
PARAM_CARD_MODE = _afd('g6aEq9Hi++X33a7I4ridv5TO')

_BOUND = {}
_BOUND_LOCK = threading.Lock()
# 解析结果缓存: 每个按键/鼠标事件都会问一次"这个窗口用哪档",
# 每次都读 窗口绑定.json + 枚举可见窗口 = 十几毫秒/次 (实测 x10 = 165ms),
# 一次"后台单击"就白花几十毫秒。这里缓存 2 秒。
_RESOLVE_CACHE = {}
_RESOLVE_LOCK = threading.Lock()
_RESOLVE_TTL_S = 2.0
_STORE_CACHE = {_afd('EkU='): 0.0, _afd('D0JvIy0='): []}
_STORE_TTL_S = 3.0


def bind_mode(hwnd, mode) -> None:
    _afd('gLyAbLbthLLnkszHk/Wz+c/VpeKi18+KzNOawLvdrbD3mc7RizLU9Jikka/U+67Xy67jydJyNbPjrc3+ivib+c7fneK2x8ypyNCqybn4irPQm836sviM2c/VpS7S/ak=')
    # mode 为空 / auto = **不指定**: 清掉本进程内的这条记忆, 回到「窗口绑定.json」
    # 里那张"按窗口存"的设置 (卡片选「跟随窗口设置」时就是这个语义)。
    try:
        h = int(hwnd or 0)
    except Exception:
        return
    if h <= 0:
        return
    m = normalize_mode(mode)
    with _BOUND_LOCK:
        if m == MODE_AUTO:
            _BOUND.pop(h, None)
        else:
            _BOUND[h] = m
    _invalidate_resolve(h)


def bound_mode(hwnd) -> str:
    try:
        h = int(hwnd or 0)
    except Exception:
        return _afd('')
    with _BOUND_LOCK:
        return str(_BOUND.get(h, _afd('')) or _afd(''))


def _load_store() -> list:
    now = time.monotonic()
    if (now - float(_STORE_CACHE[_afd('EkU=')])) < _STORE_TTL_S:
        return list(_STORE_CACHE[_afd('D0JvIy0=')])
    items = []
    try:
        from mainapp.zujian.window_target_store import load_window_bindings
        items = [dict(x) for x in (load_window_bindings() or [])]
    except Exception:
        items = []
    _STORE_CACHE[_afd('EkU=')] = now
    _STORE_CACHE[_afd('D0JvIy0=')] = items
    return list(items)


def _invalidate_store() -> None:
    _STORE_CACHE[_afd('EkU=')] = 0.0
    _STORE_CACHE[_afd('D0JvIy0=')] = []


def _process_path_of(pid: int) -> str:
    try:
        pid = int(pid or 0)
    except Exception:
        return ""
    if pid <= 0:
        return ""
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(4096)
            size = wintypes.DWORD(4096)
            if not bool(k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))):
                return ""
            return str(buf.value or "")
        finally:
            try:
                k32.CloseHandle(h)
            except Exception:
                pass
    except Exception:
        return ""


def _process_path_of(pid: int) -> str:
    try:
        pid = int(pid or 0)
    except Exception:
        return _afd('')
    if pid <= 0:
        return _afd('')
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return _afd('')
        try:
            buf = ctypes.create_unicode_buffer(4096)
            size = wintypes.DWORD(4096)
            if not bool(k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))):
                return _afd('')
            return str(buf.value or _afd(''))
        finally:
            try:
                k32.CloseHandle(h)
            except Exception:
                pass
    except Exception:
        return _afd('')


def window_info_of(hwnd) -> dict:
    _afd('g7mcqfTF+Nn83bD27La9vZzhLeWx6cmy8hbv48m0s+O6qKaJvJ7f2qSmp5DU8ojV3afv4MR8dyUwVsjtifm71s/bieOO4M2+59KyzrbVqbXfug==')
    try:
        h = int(hwnd or 0)
    except Exception:
        return {}
    if h <= 0:
        return {}
    # 直接问窗口要四要素 (标题/类名/进程) —— **不要**枚举全部可见窗口: 这条路径
    # 每次按键都会走, 枚举一次十几毫秒, 一次后台单击就白花几十毫秒 (实测 x10 = 165ms)。
    info = {_afd('DkFkKg=='): h}
    try:
        user32 = _u32()
        buf = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(wintypes.HWND(h), buf, 512)
        info[_afd('El9+Ijs=')] = str(buf.value or _afd(''))
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(wintypes.HWND(h), cls, 256)
        info[_afd('BVprPS0NczcyXQ==')] = str(cls.value or _afd(''))
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(pid))
        info[_afd('Fl9u')] = int(pid.value or 0)
        info[_afd('FkRlLTshbgkvWV8F')] = _process_path_of(int(pid.value or 0))
    except Exception:
        pass
    return info


def saved_mode_of(hwnd) -> str:
    """绑定表里记的该窗口后台模式 (没有则空串)。

    匹配顺序: hwnd -> 同进程且同类名 -> 同进程。窗口重建 (模拟器重开、句柄变了)
    时靠进程+类名仍能认回来。
    """
    try:
        h = int(hwnd or 0)
    except Exception:
        return _afd('')
    if h <= 0:
        return _afd('')
    info = window_info_of(h)
    try:
        pid = int(info.get(_afd('Fl9u'), 0) or 0)
    except Exception:
        pid = 0
    cls = str(info.get(_afd('BVprPS0NczcyXQ=='), _afd('')) or _afd('')).strip().lower()
    proc = str(info.get(_afd('FkRlLTshbgkvWV8F'), _afd('')) or _afd('')).strip().lower()
    by_pid = _afd('')
    by_proc = _afd('')
    for it in _load_store():
        mode = str(it.get(BG_MODE_KEY, _afd('')) or _afd('')).strip()
        if not mode:
            continue
        try:
            if int(it.get(_afd('DkFkKg=='), 0) or 0) == h:
                return normalize_mode(mode)
        except Exception:
            pass
        try:
            if pid > 0 and int(it.get(_afd('Fl9u'), 0) or 0) == pid:
                if cls and str(it.get(_afd('BVprPS0NczcyXQ=='), _afd('')) or _afd('')).strip().lower() == cls:
                    return normalize_mode(mode)
                if not by_pid:
                    by_pid = mode
        except Exception:
            pass
        if not by_proc and proc:
            try:
                if str(it.get(_afd('FkRlLTshbgkvWV8F'), _afd('')) or _afd('')).strip().lower() == proc:
                    by_proc = mode
            except Exception:
                pass
    return normalize_mode(by_pid or by_proc or _afd(''))


def set_window_mode(hwnd, mode, info=None) -> bool:
    _afd('gLyAqMHC+e7134H64Z+fvbLF6Je/mKSCgJ6rq+Ld+NDG0JT255CwvYLW6IiSmpCjg5iQYDQhcji8uKZF4qKdvLTI5aiUmoGlg7mpqcTW+8v+37DD4aCNvL7x6LyLmZOygKurZ73Snw==')
    try:
        h = int(hwnd or 0)
    except Exception:
        return False
    if h <= 0:
        return False
    md = normalize_mode(mode)
    bind_mode(h, md)
    try:
        from mainapp.zujian.window_target_store import add_window_binding
    except Exception:
        return False
    entry = dict(info or {}) or window_info_of(h)
    entry[_afd('DkFkKg==')] = h
    entry[BG_MODE_KEY] = md
    try:
        add_window_binding(entry)
        _invalidate_store()
        return True
    except Exception:
        return False


def mode_for_hwnd(hwnd) -> str:
    _afd('jomTqub4+vzI3aTO7L+Zvbzp6JSbmZOYg6aEq9Hi+/7+3ZfiPjDZ3K2koJ/WxrrXyKwqY2By+u3O3YX37LGUegV/Le+21864ztWKzA==')
    try:
        h = int(hwnd or 0)
    except Exception:
        return MODE_AUTO
    if h <= 0:
        return MODE_AUTO
    got = bound_mode(h)
    if got:
        return normalize_mode(got)
    now = time.monotonic()
    with _RESOLVE_LOCK:
        hit = _RESOLVE_CACHE.get(h)
        if hit is not None and (now - float(hit[1])) < _RESOLVE_TTL_S:
            return str(hit[0])
    saved = normalize_mode(saved_mode_of(h) or _afd(''))
    mode = saved if saved != MODE_AUTO else guess_mode(h)
    with _RESOLVE_LOCK:
        if len(_RESOLVE_CACHE) > 64:
            _RESOLVE_CACHE.clear()
        _RESOLVE_CACHE[h] = (mode, now)
    return mode


def guess_mode(hwnd) -> str:
    """自动判断: 按窗口特征猜一档后台模式 (猜不出来返回 auto = 老链路)。

    判据只有两条, 都不保证 100% 对 —— 所以它排在"用户实测存过的模式"后面,
    猜错了用户在卡片里手动选一档就行:
      1. 进程名/类名/标题命中模拟器/游戏常见关键字 -> 后台2 (子窗口消息);
      2. 窗口有"真正接收输入的渲染子窗口" -> 后台2。
    """
    h = int(hwnd or 0)
    if h <= 0:
        return MODE_AUTO
    info = window_info_of(h)
    blob = " ".join(str(info.get(k, "") or "").lower()
                    for k in ("process_path", "class_name", "title"))
    for kw in _AUTO_PROC_KEYWORDS:
        if kw in blob:
            return MODE_CHILD
    # 注意: 这里**故意不**用"有子窗口 -> 后台2"这种判据 —— 浏览器/Electron 窗口也
    # 有子窗口, 但它们恰恰需要老链路里的"假激活 + 顶层消息", 乱改档位会把本来能用
    # 的窗口弄坏。猜不出来就返回 auto, 交给老链路。
    return MODE_AUTO


def _invalidate_resolve(hwnd=0) -> None:
    """模式/绑定变了就作废解析缓存。"""
    with _RESOLVE_LOCK:
        if int(hwnd or 0) > 0:
            _RESOLVE_CACHE.pop(int(hwnd), None)
        else:
            _RESOLVE_CACHE.clear()


# ── 底层投递 ────────────────────────────────────────────────────────────
_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101
_WM_MOUSEMOVE = 0x0200
_WM_LBUTTONDOWN = 0x0201
_WM_LBUTTONUP = 0x0202
_WM_RBUTTONDOWN = 0x0204
_WM_RBUTTONUP = 0x0205
_WM_MBUTTONDOWN = 0x0207
_WM_MBUTTONUP = 0x0208
_WM_MOUSEWHEEL = 0x020A
_WM_XBUTTONDOWN = 0x020B
_WM_XBUTTONUP = 0x020C
_WM_MOUSEHWHEEL = 0x020E
_WM_INPUT = 0x00FF
_SMTO_ABORTIFHUNG = 0x0002
_SEND_TIMEOUT_MS = 300

_EXTENDED_VKS = frozenset((
    0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28,
    0x2D, 0x2E, 0x2C, 0x6F, 0x90, 0xA3, 0xA5,
))

_U32 = None
_U32_LOCK = threading.Lock()


def _u32():
    global _U32
    if _U32 is None:
        with _U32_LOCK:
            if _U32 is None:
                _U32 = ctypes.WinDLL(_afd('E0VvPG1g'), use_last_error=True)
    return _U32


def _is_win() -> bool:
    import sys
    return sys.platform.startswith(_afd('EV9k'))


def _hwnd_ok(hwnd) -> bool:
    try:
        h = int(hwnd or 0)
    except Exception:
        return False
    if h <= 0:
        return False
    try:
        return bool(_u32().IsWindow(wintypes.HWND(h)))
    except Exception:
        return False


def _key_lparam(vk: int, is_down: bool) -> int:
    try:
        scan = int(_u32().MapVirtualKeyW(int(vk), 0) or 0) & 0xFF
    except Exception:
        scan = 0
    lp = 1 | (int(scan) << 16)
    if int(vk) in _EXTENDED_VKS:
        lp |= 1 << 24
    if not bool(is_down):
        lp |= (1 << 30) | (1 << 31)
    return int(lp)


def _mouse_lparam(x: int, y: int) -> int:
    return ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)


def _post(hwnd: int, msg: int, wparam: int, lparam: int) -> bool:
    try:
        return bool(_u32().PostMessageW(wintypes.HWND(int(hwnd)), wintypes.UINT(int(msg)),
                                        wintypes.WPARAM(int(wparam)), wintypes.LPARAM(int(lparam))))
    except Exception:
        return False


def _sync(hwnd: int, msg: int, wparam: int, lparam: int) -> bool:
    try:
        res = ctypes.c_size_t(0)
        return bool(_u32().SendMessageTimeoutW(
            wintypes.HWND(int(hwnd)), wintypes.UINT(int(msg)), wintypes.WPARAM(int(wparam)),
            wintypes.LPARAM(int(lparam)), wintypes.UINT(_SMTO_ABORTIFHUNG),
            wintypes.DWORD(_SEND_TIMEOUT_MS), ctypes.byref(res)))
    except Exception:
        return False


def _post_or_sync(hwnd: int, msg: int, wparam: int, lparam: int) -> bool:
    if _post(hwnd, msg, wparam, lparam):
        return True
    return _sync(hwnd, msg, wparam, lparam)


def _kb_target(top: int) -> int:
    _afd('j6KkqcXK9fn63qH446ulspjANyfU2abV8p4qLDkNdDgvTV9N44q4eM/Fq+CzxATX47/s7tm1t8G6t4hNKS4cvJDz65iimIaigZydq9HxPXthGMLMsvWN2Aqko53VwKbR5rQ=')
    try:
        from mainapp.worker.shibiecesi import bg_input
        t = int(bg_input.resolve_keyboard_target(int(top)) or 0)
        if t > 0:
            return t
    except Exception:
        pass
    return int(top)


def _mouse_target(top: int, msg: int, x: int, y: int):
    try:
        from mainapp.worker.shibiecesi import bg_input
        t, nx, ny = bg_input.resolve_mouse_msg_target(int(top), int(msg), int(x), int(y))
        if int(t or 0) > 0:
            return int(t), int(nx), int(ny)
    except Exception:
        pass
    return int(top), int(x), int(y)


def _ensure_active(top: int) -> None:
    _afd('g7eNqOHS++LkAgsscGRdOUAVZXVUHE97CEZ/On55PQU6TG0CZ2VPegCmoI7VxpzX7p3t1Nq3qvO6vZyEg5zV2IultYfVxZkSB1V+Jyg3M3x/3Zrz4pCbc8vBjw==')
    try:
        from mainapp.worker.shibiecesi import bg_input
        bg_input.ensure_fake_focus(int(top))
    except Exception:
        pass


# ── 模式实现: 键盘 ───────────────────────────────────────────────────────
def _key_via(top: int, vk: int, is_down: bool, target=None, sync=False) -> bool:
    tgt = int(target or 0) or _kb_target(top)
    if tgt <= 0:
        return False
    msg = _WM_KEYDOWN if bool(is_down) else _WM_KEYUP
    lp = _key_lparam(vk, is_down)
    if sync:
        return _sync(tgt, msg, int(vk), lp)
    return _post_or_sync(tgt, msg, int(vk), lp)


def send_key(top_hwnd, vk: int, is_down: bool, mode: str = _afd('')) -> bool:
    _afd('gLqDqPbz+OrQ3qH44Ki8vITg64u4mZO5SdCA4rbnqrXfusPSkPWnxAqnh5LU+pHX6I3u9Ni0r/e5pKJPLPSE18z6ru+Q1c6d39Cc97jGq7PXiM/Xgjnf2qo=')
    if not _is_win():
        return False
    try:
        top = int(top_hwnd or 0)
        v = int(vk or 0)
    except Exception:
        return False
    if top <= 0 or v <= 0:
        return False
    m = normalize_mode(mode or mode_for_hwnd(top))
    try:
        if m == MODE_AUTO:
            from mainapp.worker.shibiecesi import bg_input
            return bool(bg_input.auto_send_key(top, v, bool(is_down)))
        if m == MODE_TOP:
            return _key_via(top, v, is_down, target=top)
        if m == MODE_CHILD:
            return _key_via(top, v, is_down)
        if m == MODE_SYNC:
            return _key_via(top, v, is_down, sync=True)
        if m == MODE_ACTIVE:
            _ensure_active(top)
            return _key_via(top, v, is_down)
        if m == MODE_BOTH:
            ok_top = _key_via(top, v, is_down, target=top)
            ok_child = _key_via(top, v, is_down)
            return bool(ok_top or ok_child)
        if m == MODE_RAW:
            return bool(_send_raw_key(top, v, bool(is_down)))
    except Exception:
        return False
    return False


# ── 模式实现: 鼠标 ───────────────────────────────────────────────────────
def _mouse_via(top: int, msg: int, wparam: int, x: int, y: int, target=None, sync=False) -> bool:
    if int(target or 0) > 0:
        tgt, nx, ny = int(target), int(x), int(y)
    else:
        tgt, nx, ny = _mouse_target(top, msg, x, y)
    if tgt <= 0:
        return False
    lp = _mouse_lparam(nx, ny)
    if sync:
        return _sync(tgt, int(msg), int(wparam), lp)
    return _post_or_sync(tgt, int(msg), int(wparam), lp)


def send_mouse(top_hwnd, msg: int, wparam: int, client_x: int, client_y: int,
               mode: str = _afd('')) -> bool:
    _afd('gLqDqPbz+OrQ3qH44Ki8vITg5LuRm4u1gICCqN/9PX66pbuLpJfawodrJ+Kf38260dOG9HR4+MvP3ovqKDDY4qakhIrU8pvb5JXv68m2pda3v59E55C+')
    if not _is_win():
        return False
    try:
        top = int(top_hwnd or 0)
    except Exception:
        return False
    if top <= 0:
        return False
    m = normalize_mode(mode or mode_for_hwnd(top))
    x = int(client_x)
    y = int(client_y)
    try:
        if m == MODE_AUTO:
            from mainapp.worker.shibiecesi import bg_input
            return bool(bg_input.auto_send_mouse(top, int(msg), int(wparam), x, y))
        if m == MODE_TOP:
            return _mouse_via(top, int(msg), int(wparam), x, y, target=top)
        if m == MODE_CHILD:
            return _mouse_via(top, int(msg), int(wparam), x, y)
        if m == MODE_SYNC:
            return _mouse_via(top, int(msg), int(wparam), x, y, sync=True)
        if m == MODE_ACTIVE:
            _ensure_active(top)
            return _mouse_via(top, int(msg), int(wparam), x, y)
        if m == MODE_BOTH:
            ok_top = _mouse_via(top, int(msg), int(wparam), x, y, target=top)
            ok_child = _mouse_via(top, int(msg), int(wparam), x, y)
            return bool(ok_top or ok_child)
        if m == MODE_RAW:
            return bool(_send_raw_mouse(top, int(msg), int(wparam), x, y))
    except Exception:
        return False
    return False


# ── 通用投递: 文本 / 非客户区鼠标这类"不是 WM_KEYDOWN/WM_LBUTTONDOWN"的消息 ──
def text_target(top_hwnd, mode: str = "") -> int:
    """文本类消息该投给谁 (后台1=顶层窗口, 其余=命中的子窗口)。"""
    top = int(top_hwnd or 0)
    if top <= 0:
        return 0
    m = normalize_mode(mode or mode_for_hwnd(top))
    if m == MODE_TOP:
        return top
    return _kb_target(top)


def send_message(top_hwnd, msg: int, wparam: int, lparam: int, mode: str = "",
                 target: int = 0, sync=None) -> bool:
    """按后台模式投一条**任意**窗口消息 (文本 / NC 鼠标走它)。

    * target>0: 目标由调用方定好 (NC 点击就是这种), 不再按模式改投谁 —— 模式只影响
      "怎么投" (同步/假激活);
    * 否则按模式选目标: 后台1 -> 顶层窗口, 其余 -> 命中子窗口, 后台6 -> 两条路都发;
    * 投递方式: 后台3 强制同步 SendMessageTimeout; 后台4 先假激活; 其余 post 优先,
      失败回退同步 (与按键/鼠标同一条策略)。
    """
    if not _is_win():
        return False
    top = int(top_hwnd or 0)
    if top <= 0 or int(msg or 0) <= 0:
        return False
    m = normalize_mode(mode or mode_for_hwnd(top))
    if int(target or 0) > 0:
        targets = [int(target)]
    elif m == MODE_BOTH:
        targets = [top, _kb_target(top)]
    elif m == MODE_TOP:
        targets = [top]
    else:
        targets = [_kb_target(top)]
    if m == MODE_ACTIVE:
        _ensure_active(top)
    use_sync = (m == MODE_SYNC) if sync is None else bool(sync)
    ok = False
    for tgt in targets:
        if int(tgt or 0) <= 0:
            continue
        try:
            if use_sync:
                ok = bool(_sync(tgt, int(msg), int(wparam), int(lparam))) or ok
            else:
                ok = bool(_post_or_sync(tgt, int(msg), int(wparam), int(lparam))) or ok
        except Exception:
            continue
    return bool(ok)


# ── 后台5: 模拟 Raw Input (在目标进程里放一份 RAWINPUT, 用 WM_INPUT 投进去) ──
# 说明: 真正读 Raw Input 的程序是调 GetRawInputData 取数据的, 伪造句柄它不认;
# 但相当一部分模拟器/老游戏是**直接解析 WM_INPUT 的 lParam**, 这条路对它们有效。
# 能不能用只有试过才知道 —— 所以它是一个可选模式, 不是默认。
_RIM_TYPEMOUSE = 0
_RIM_TYPEKEYBOARD = 1
_RI_KEY_MAKE = 0x0000
_RI_KEY_BREAK = 0x0001
_RI_KEY_E0 = 0x0002
_MOUSE_MOVE_ABSOLUTE = 0x01
_MOUSE_VIRTUAL_DESKTOP = 0x02
# 「自动判断」用的关键字: 模拟器 / 安卓运行时 / 引擎 —— 命中就走"子窗口消息"那一档
_AUTO_PROC_KEYWORDS = (
    _afd('C0NnOw=='), 
    _afd('CFNnOw=='), 
    _afd('Alh6Ij8reCQ='), 
    _afd('ClJ6Ij8reCQ='), 
    _afd('CFly'), 
    _afd('H1N5Jjs8'), 
    _afd('C1NnOw=='), 
    _afd('BFp/Ky0mfDU0Sw=='), 
    _afd('F1NnOw=='), 
    _afd('EF94OiszcTQwQA=='), 
    _afd('EFt9Lyw3'), 
    _afd('E1hjOicicTcmXVk='), 
    _afd('B1huPDE7eQ=='), 
    _afd('A1t/Ij8mciQ='),
)

_BUTTON_FLAGS = {
    _WM_LBUTTONDOWN: 0x0001, _WM_LBUTTONUP: 0x0002,
    _WM_RBUTTONDOWN: 0x0004, _WM_RBUTTONUP: 0x0008,
    _WM_MBUTTONDOWN: 0x0010, _WM_MBUTTONUP: 0x0020,
    _WM_XBUTTONDOWN: 0x0040, _WM_XBUTTONUP: 0x0080,
    _WM_MOUSEWHEEL: 0x0400, _WM_MOUSEHWHEEL: 0x0800,
}


class _RAWMOUSE_BTN(ctypes.Structure):
    _fields_ = [(_afd('E0VIOyomcjgZVEoKdw=='), wintypes.USHORT), (_afd('E0VIOyomcjgbWV8M'), wintypes.USHORT)]


class _RAWMOUSE(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [(_afd('E1pIOyomcjgs'), wintypes.ULONG), (_afd('BEJk'), _RAWMOUSE_BTN)]
    # 这里**不能**用 _anonymous_: ctypes 在类体里建匿名成员要求 _fields_ 先就位,
    # 顺序写反会直接 AttributeError; 显式走 .u.btn 更稳。
    _fields_ = [(_afd('E0VMIj81bg=='), wintypes.USHORT), (_afd('OUZrKm4='), wintypes.USHORT),
                (_afd('Ew=='), _U), (_afd('E1pYLykQaCIrV0Ue'), wintypes.ULONG),
                (_afd('CnprPSoK'), wintypes.LONG), (_afd('CnprPSoL'), wintypes.LONG),
                (_afd('E1pPNiogfB8xXkQfaXFIM0cv'), wintypes.ULONG)]


class _RAWKEYBOARD(ctypes.Structure):
    _fields_ = [(_afd('K1dhKx09eTM='), wintypes.USHORT), (_afd('IFprKS0='), wintypes.USHORT),
                (_afd('NFN5KywkeDI='), wintypes.USHORT), (_afd('MH1vNw=='), wintypes.USHORT),
                (_afd('K1N5PT81eA=='), wintypes.UINT), (_afd('I05+PD8bczAwSkYMcHlTNA=='), wintypes.ULONG)]


class _RAWHDR(ctypes.Structure):
    _fields_ = [(_afd('AkFeNy43'), wintypes.DWORD), (_afd('AkFZJyQ3'), wintypes.DWORD),
                (_afd('DnJvODcxeA=='), wintypes.HANDLE), (_afd('EWZrPD8/'), wintypes.WPARAM)]


class _RAWINPUT_MOUSE(ctypes.Structure):
    _fields_ = [(_afd('DlNrKjsg'), _RAWHDR), (_afd('C1l/PTs='), _RAWMOUSE)]


class _RAWINPUT_KEYBOARD(ctypes.Structure):
    _fields_ = [(_afd('DlNrKjsg'), _RAWHDR), (_afd('DVNzLDEzbzI='), _RAWKEYBOARD)]


_RAW_BLOCKS = {}
_RAW_LOCK = threading.Lock()
_PROCESS_VM = 0x0008 | 0x0020 | 0x0400
_MEM_COMMIT_RESERVE = 0x3000
_PAGE_READWRITE = 0x04
_MEM_RELEASE = 0x8000


def _pid_of(hwnd: int) -> int:
    try:
        pid = wintypes.DWORD(0)
        _u32().GetWindowThreadProcessId(wintypes.HWND(int(hwnd)), ctypes.byref(pid))
        return int(pid.value or 0)
    except Exception:
        return 0


def _raw_remote_addr(pid: int, size: int) -> int:
    _afd('g6qiqcX8+/bY0JT247i3s6/N5aGwmZOyg6udq9H9+NDG3a3o4b2kegCknYvVxava2a3t5tW3udu4rIOJvJDZx79tLeOJ8M6z/NClwbj+vLPXvsLoiT/V3aKnmbkYnquw')
    if pid <= 0 or size <= 0:
        return 0
    with _RAW_LOCK:
        got = _RAW_BLOCKS.get(int(pid))
        if got is not None and int(got[2]) >= int(size):
            return int(got[1])
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(_PROCESS_VM, False, int(pid))
        if not h:
            return 0
        addr = int(k32.VirtualAllocEx(wintypes.HANDLE(h), None, ctypes.c_size_t(int(size)),
                                      _MEM_COMMIT_RESERVE, _PAGE_READWRITE) or 0)
        if addr <= 0:
            try:
                k32.CloseHandle(h)
            except Exception:
                pass
            return 0
    except Exception:
        return 0
    with _RAW_LOCK:
        old = _RAW_BLOCKS.get(int(pid))
        _RAW_BLOCKS[int(pid)] = (int(h), int(addr), int(size))
    if old is not None and int(old[1]) != int(addr):
        try:
            k32.VirtualFreeEx(wintypes.HANDLE(int(old[0])), ctypes.c_void_p(int(old[1])),
                              ctypes.c_size_t(0), _MEM_RELEASE)
            k32.CloseHandle(int(old[0]))
        except Exception:
            pass
    return int(addr)


def _raw_post(hwnd: int, buf, size: int) -> bool:
    pid = _pid_of(hwnd)
    if pid <= 0:
        return False
    addr = _raw_remote_addr(pid, int(size))
    if addr <= 0:
        return False
    try:
        k32 = ctypes.windll.kernel32
        h = int(_RAW_BLOCKS.get(int(pid), (0, 0, 0))[0])
        if h <= 0:
            return False
        written = ctypes.c_size_t(0)
        ok = bool(k32.WriteProcessMemory(wintypes.HANDLE(h), ctypes.c_void_p(int(addr)),
                                         buf, ctypes.c_size_t(int(size)),
                                         ctypes.byref(written)))
        if not ok or int(written.value) != int(size):
            return False
    except Exception:
        return False
    return _post(int(hwnd), _WM_INPUT, 0, int(addr))


def _send_raw_key(hwnd: int, vk: int, is_down: bool) -> bool:
    try:
        raw = _RAWINPUT_KEYBOARD()
        raw.header.dwType = _RIM_TYPEKEYBOARD
        raw.header.dwSize = ctypes.sizeof(_RAWINPUT_KEYBOARD)
        raw.header.hDevice = None
        raw.header.wParam = 0
        try:
            raw.keyboard.MakeCode = int(_u32().MapVirtualKeyW(int(vk), 0) or 0) & 0xFFFF
        except Exception:
            raw.keyboard.MakeCode = 0
        raw.keyboard.Flags = _RI_KEY_MAKE if bool(is_down) else _RI_KEY_BREAK
        if int(vk) in _EXTENDED_VKS:
            raw.keyboard.Flags |= _RI_KEY_E0
        raw.keyboard.Reserved = 0
        raw.keyboard.VKey = int(vk)
        raw.keyboard.Message = _WM_KEYDOWN if bool(is_down) else _WM_KEYUP
        raw.keyboard.ExtraInformation = 0
        return _raw_post(int(hwnd), ctypes.byref(raw), int(ctypes.sizeof(_RAWINPUT_KEYBOARD)))
    except Exception:
        return False


def _send_raw_mouse(hwnd: int, msg: int, wparam: int, client_x: int, client_y: int) -> bool:
    try:
        raw = _RAWINPUT_MOUSE()
        raw.header.dwType = _RIM_TYPEMOUSE
        raw.header.dwSize = ctypes.sizeof(_RAWINPUT_MOUSE)
        raw.header.hDevice = None
        raw.header.wParam = 0
        msg = int(msg)
        if msg == _WM_MOUSEMOVE:
            raw.mouse.usFlags = _MOUSE_MOVE_ABSOLUTE | _MOUSE_VIRTUAL_DESKTOP
            try:
                pt = wintypes.POINT(int(client_x), int(client_y))
                _u32().ClientToScreen(wintypes.HWND(int(hwnd)), ctypes.byref(pt))
                raw.mouse.lLastX = int(pt.x)
                raw.mouse.lLastY = int(pt.y)
            except Exception:
                raw.mouse.lLastX = int(client_x)
                raw.mouse.lLastY = int(client_y)
        else:
            raw.mouse.usFlags = 0
            raw.mouse.u.btn.usButtonFlags = int(_BUTTON_FLAGS.get(msg, 0) or 0)
            data = 0
            if msg in (_WM_MOUSEWHEEL, _WM_MOUSEHWHEEL):
                data = (int(wparam) >> 16) & 0xFFFF
                if data >= 0x8000:
                    data -= 0x10000
            raw.mouse.u.btn.usButtonData = int(data) & 0xFFFF
        return _raw_post(int(hwnd), ctypes.byref(raw), int(ctypes.sizeof(_RAWINPUT_MOUSE)))
    except Exception:
        return False


def release_raw_blocks() -> None:
    _afd('j7aKq9noMrDSmsz2qvac3c7Wu+G7986y+dCX67nImb7gpMzFj/W6383sle+O5c6p+NOE9X56+Obi3aH27JCwvpD7JOSx/w==')
    with _RAW_LOCK:
        blocks = list(_RAW_BLOCKS.items())
        _RAW_BLOCKS.clear()
    for _pid, (h, addr, _size) in blocks:
        try:
            k32 = ctypes.windll.kernel32
            k32.VirtualFreeEx(wintypes.HANDLE(int(h)), ctypes.c_void_p(int(addr)),
                              ctypes.c_size_t(0), _MEM_RELEASE)
            k32.CloseHandle(int(h))
        except Exception:
            pass
