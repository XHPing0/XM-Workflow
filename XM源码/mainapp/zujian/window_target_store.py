import base64 as _afb
_afk = b'\xf2-\x82f\x17=\xaf\xff\x1f\xcbmX\xd70p\x0e\x86\xc8\x922G.\xc8~'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv
















import datetime
import json
import os
from types import MappingProxyType
from typing import Any, List, Mapping, Optional


PARAM_ENABLED = _afd('FZYTg7mnSGSxLc3fMJrn6wlr')
PARAM_TARGET = _afd('FbYsgLe6SFWILuL7')


_xd462 = _afd('FYcVg5ieSESOLsPC+VoDYeg=')


def _x8ecc() -> str:
    
    try:
        from mainapp.zujian.app_settings import settings_folder
        return os.path.join(settings_folder(), _afd('s2tq4b3YJVf6R/u9YJWUsxouJ7M='))
    except Exception:
        pass
    try:
        from PySide6.QtCore import QStandardPaths
        p = str(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or "")
        if p:
            return os.path.join(p, _afd('s2tq4b3YJVf6R/u9YJWUsxouJ7M='))
    except Exception:
        pass
    return os.path.join(os.path.expanduser(_afd('jA==')), _afd('tkLhE3pYwYts'), _afd('s2tq4b3YJVf6R/u9YJWUsxouJ7M='))


def window_bindings_path() -> str:
    return os.path.join(_x8ecc(), _xd462)


def load_window_bindings() -> List[dict]:
    
    path = window_bindings_path()
    if not os.path.isfile(path):
        return []
    try:
        with open(path, _afd('gA=='), encoding=_afd('h1nkSy8=')) as f:
            data = json.load(f)
    except Exception:
        return []
    if isinstance(data, dict):
        items = data.get(_afd('hUTsAnhK3A=='))
    elif isinstance(data, list):
        items = data
    else:
        items = None
    if not isinstance(items, list):
        return []
    out: List[dict] = []
    for it in items:
        if isinstance(it, dict):
            out.append(dict(it))
    return prune_dead_window_bindings(out)


def is_multi_binding(info) -> bool:
    # 「多开绑定」标记: 勾了这个开关记下的绑定永远不参与自动归一化/清理 ——
    # 同一软件多开时, 没开的那个窗口会让另外几条看起来像"死条目"而被合并掉。
    try:
        return bool(dict(info or {}).get(_afd('F4kYg6u9'), False))
    except Exception:
        return False


def prune_dead_window_bindings(items: List[dict]) -> List[dict]:
    # 死条目(句柄失效且进程已退出)按"程序+标题+类名"只保留最新的一条:
    # 游戏每次重开都会留下一条, 全留会让绑定下拉列表无限膨胀(每构建一次
    # 捕捉器就多一条); 全删又会让"刚关掉的窗口"失去历史。折中取最新一条。
    keep: set = set()
    newest: dict = {}
    for i, it in enumerate(items):
        if is_multi_binding(it):
            keep.add(i)          # 多开绑定: 一条都不丢
            continue
        try:
            dead = bool(_x8aa1(it))
        except Exception:
            dead = False
        if not dead:
            keep.add(i)
            continue
        try:
            _p, _t, _c = _xd88d(it)
            key = (_p, _c)
        except Exception:
            key = _xd88d(it)
        try:
            ts = str(it.get(_afd('kEL3CHNizos='), "") or "")
        except Exception:
            ts = ""
        cur = newest.get(key)
        if cur is None or ts >= cur[0]:
            newest[key] = (ts, i)
    for _ts, i in newest.values():
        keep.add(i)
    return [it for i, it in enumerate(items) if i in keep]


def save_window_bindings(items: List[dict]) -> bool:
    
    try:
        folder = os.path.dirname(window_bindings_path())
        os.makedirs(folder, exist_ok=True)
        with open(window_bindings_path(), _afd('hQ=='), encoding=_afd('h1nkSy8=')) as f:
            json.dump({_afd('hUTsAnhK3A=='): [dict(i) for i in items if isinstance(i, dict)]},
                      f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def _x4411(info: dict) -> tuple:
    







    try:
        hwnd = int(info.get(_afd('mlrsAg=='), 0) or 0)
        if hwnd > 0:
            return (_afd('mlrsAg=='), hwnd)
    except Exception:
        pass
    try:
        proc = str(info.get(_afd('gl/tBXJO3KBvqhkw'), "") or "").strip().lower()
        title = str(info.get(_afd('hkT2CnI='), "") or "").strip().lower()
        cls = str(info.get(_afd('kUHjFWRiwZ5yrg=='), "") or "").strip().lower()
        if proc or title or cls:
            return (_afd('gVnjBHtY'), proc, title, cls, int(info.get(_afd('gkTm'), 0) or 0))
    except Exception:
        pass
    return (_afd('nELsAw=='),)


def _x8aa1(info: dict) -> bool:
    




    try:
        hwnd = int(info.get(_afd('mlrsAg=='), 0) or 0)
    except Exception:
        hwnd = 0
    try:
        from mainapp.zujian.window_binding import _is_hwnd_valid
        if hwnd > 0 and _is_hwnd_valid(hwnd):
            return False
    except Exception:
        pass
    try:
        pid = int(info.get(_afd('gkTm'), 0) or 0)
    except Exception:
        pid = 0
    if pid <= 0:
        return True
    return not _xdcb8(pid)


def _x_hwnd_gone(info: dict) -> bool:
    # 条目的窗口句柄是否已不存在(进程可能还活着 —— 例如全屏切换会重建窗口)
    try:
        hwnd = int(info.get(_afd('mlrsAg=='), 0) or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return True
    try:
        from mainapp.zujian.window_binding import _is_hwnd_valid
        return not _is_hwnd_valid(hwnd)
    except Exception:
        return False


def _xdcb8(pid: int) -> bool:
    if int(pid) <= 0:
        return False
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        SYNCHRONIZE = 0x00100000
        WAIT_TIMEOUT = 0x00000102
        h = kernel32.OpenProcess(SYNCHRONIZE, False, int(pid))
        if not h:
            return False
        try:
            return int(kernel32.WaitForSingleObject(h, 0)) == WAIT_TIMEOUT
        finally:
            kernel32.CloseHandle(h)
    except Exception:
        return False


def _xd88d(info: dict) -> tuple:
    
    try:
        return (
            str(info.get(_afd('gl/tBXJO3KBvqhkw'), "") or "").strip().lower(),
            str(info.get(_afd('hkT2CnI='), "") or "").strip().lower(),
            str(info.get(_afd('kUHjFWRiwZ5yrg=='), "") or "").strip().lower(),
        )
    except Exception:
        return ("", "", "")


def add_window_binding(info: dict) -> List[dict]:
    







    items = load_window_bindings()
    entry = dict(info or {})
    try:
        entry[_afd('kEL3CHNizos=')] = datetime.datetime.now().strftime(_afd('13SvQ3oQips/7iVi8n1KK9U='))
    except Exception:
        pass
    key = _x4411(entry)
    idx = None
    for i, it in enumerate(items):
        if _x4411(it) == key:
            idx = i
            break
    if idx is None:

        base = _xd88d(entry)
        if any(base):
            for i, it in enumerate(items):
                if _xd88d(it) == base and _x8aa1(it) and not is_multi_binding(it):
                    idx = i
                    break
    if idx is None:
        # 标题会变(3D 游戏常带地图/角色/FPS 等), 退一步: 同程序 + 同类名,
        # 且原条目窗口已消失 → 认作同一条, 原地更新。
        ep, _et, ec = _xd88d(entry)
        if ep:
            for i, it in enumerate(items):
                ip, _it2, ic = _xd88d(it)
                if ip == ep and ic == ec and _x_hwnd_gone(it) and not is_multi_binding(it):
                    idx = i
                    break
    if idx is not None:
        items[idx] = entry
    else:
        items.append(entry)
    if not save_window_bindings(items):
        return items
    return items


def remove_window_bindings(targets: List[Mapping]) -> List[dict]:
    



    items = load_window_bindings()
    keys = {_x4411(dict(t)) for t in targets if isinstance(t, Mapping)}
    kept = [it for it in items if _x4411(it) not in keys]
    if len(kept) == len(items) and not targets:
        return items
    if not save_window_bindings(kept):
        return kept
    return kept




def card_target_window(params: Optional[Mapping]) -> Optional[Mapping]:
    



    if params is None:
        return None
    try:
        enabled = bool(params.get(PARAM_ENABLED, False))
    except Exception:
        enabled = False
    if not enabled:
        return None
    try:
        info = params.get(PARAM_TARGET)
    except Exception:
        info = None
    if not isinstance(info, Mapping):
        return None
    try:
        hwnd = int(info.get(_afd('mlrsAg=='), 0) or 0)
    except Exception:
        hwnd = 0
    if hwnd <= 0:
        return None
    return MappingProxyType(dict(info))


def resolve_card_target_hwnd(params: Optional[Mapping]) -> int:
    



    info = card_target_window(params)
    if info is None:
        return 0
    try:
        from mainapp.zujian.window_binding import resolve_bound_hwnd
        hwnd = int(resolve_bound_hwnd(info) or 0)
    except Exception:
        hwnd = 0
    if hwnd > 0:
        try:
            from mainapp.worker.capture import wgc_capture
            wgc_capture.prewarm_stream_async(int(hwnd))
        except Exception:
            pass
    return hwnd
