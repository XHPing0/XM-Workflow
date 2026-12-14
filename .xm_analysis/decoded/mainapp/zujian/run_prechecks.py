














from __future__ import annotations
import base64 as _afb
_afk = b'\xa7\xdez|\x99\xb5\xcbCG\xd9\xd6\xb9|\xfc\x1d\xa3$_nZ\x11\x85\xd0\xcf'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from typing import List, Mapping, Optional, Tuple


_DRIVER_PARAM_KEY = '注入模型'
_DRIVER_STATUS_KEY = {'HID驱动': 'hid', '罗技驱动': 'logi', '虚拟驱动': 'ic'}




_xc428 = {
    'ui_block_win_fmt': '「{label}」绑定窗口「{win}」未打开，请先打开绑定窗口再运行工作流',
    'ui_block_drv_fmt': '「{label}」需要「{drv}」驱动，该驱动未就绪，请先准备好再运行工作流',
    'ui_block_more_fmt': '… 另有 {n} 项问题未列出',
    'ui_window_pending_fmt': '有 {n} 张卡片绑定的窗口还没打开：先照常运行，跑到那一步若仍未打开会自动停下并提示。{names}',
    'ui_block_elev_fmt': '检测到「{win}」以管理员权限运行，而本软件未以管理员权限运行。\n\nWindows 会因此禁止本软件在游戏前台时监听全局热键、注入键鼠操作（表现为：游戏在前台时按热键没反应、组合键失效）。\n\n建议以管理员身份重新启动本软件后，再运行工作流。',
    'ui_block_elev_title': '权限提示：建议以管理员身份运行',
    'ui_elev_relaunch': '以管理员身份重新启动',
    'ui_elev_continue': '仍然继续运行',
}


def _iter_card_params(snapshot):
    
    for node in (snapshot or {}).get('nodes') or []:
        if not isinstance(node, dict):
            continue
        params = node.get('params')
        if not isinstance(params, dict):
            continue
        yield node, params
        members = params.get('成员设置')
        if isinstance(members, list):
            for m in members:
                if isinstance(m, dict):
                    yield node, m


def _card_label(node: Mapping) -> str:
    

    try:
        cid = str(node.get('card_id', "") or "").strip()
        if cid:
            return f"卡片 {cid}"
    except Exception:
        pass
    try:
        dn = str(node.get('display_name', "") or "").strip()
        if dn:
            return dn
    except Exception:
        pass
    try:
        t = str(node.get('type', "") or "").strip()
        if t:
            return t
    except Exception:
        pass
    return '卡片'


def _x58a4(node: Mapping, params: Mapping) -> str:
    
    try:
        members = (node.get('params') or {}).get('成员设置')
        if isinstance(members, list):
            for i, m in enumerate(members, start=1):
                if m is params:
                    return f"{_card_label(node)}·成员{i}"
    except Exception:
        pass
    return _card_label(node)


def _xbbd2(info) -> str:
    try:
        t = str(info.get('title', "") or "").strip()
        if t:
            return t
    except Exception:
        pass
    try:
        p = str(info.get('process_path', "") or "").strip()
        if p:
            import os
            return os.path.basename(p)
    except Exception:
        pass
    return '绑定窗口'


def collect_window_problems(snapshot) -> List[Tuple[str, str]]:
    







    problems: List[Tuple[str, str]] = []
    try:
        from mainapp.zujian.window_target_store import (
            PARAM_ENABLED, PARAM_TARGET, card_target_window,
        )
        from mainapp.zujian.window_binding import resolve_bound_hwnd
    except Exception:
        return problems
    for node, params in _iter_card_params(snapshot):
        try:
            enabled = bool(params.get(PARAM_ENABLED, False))
        except Exception:
            enabled = False
        if not enabled:
            continue
        try:
            info = card_target_window(params)
        except Exception:
            info = None
        if info is None:


            try:
                raw = params.get(PARAM_TARGET)
            except Exception:
                raw = None
            info = raw if isinstance(raw, Mapping) else None
            if info is None:
                problems.append((_x58a4(node, params), '绑定窗口'))
                continue
        try:
            hwnd = int(resolve_bound_hwnd(info) or 0)
        except Exception:
            hwnd = 0
        if hwnd > 0:
            continue
        problems.append((_x58a4(node, params), _xbbd2(info)))
    return problems




_xc853: dict = {}
_xd47f = 5.0


def _xbffd() -> dict:
    import time as _time
    now = _time.monotonic()
    entry = _xc853.get('st')
    if entry is not None and (now - entry[0]) < _xd47f:
        return entry[1]
    try:
        from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
        st = get_driver_statuses()
    except Exception:
        st = {}
    try:
        _xc853['st'] = (now, st)
    except Exception:
        pass
    return st


def collect_driver_problems(snapshot) -> List[Tuple[str, str]]:
    



    problems: List[Tuple[str, str]] = []
    required: List[str] = []
    for _node, params in _iter_card_params(snapshot):
        v = str(params.get(_DRIVER_PARAM_KEY, "") or "")
        if v in _DRIVER_STATUS_KEY and v not in required:
            required.append(v)
    if not required:
        return problems
    st = _xbffd()
    missing = [d for d in required if not bool((st.get(_DRIVER_STATUS_KEY.get(d, "")) or {}).get('ok'))]
    if not missing:
        return problems
    for node, params in _iter_card_params(snapshot):
        v = str(params.get(_DRIVER_PARAM_KEY, "") or "")
        if v not in missing:
            continue
        problems.append((_x58a4(node, params), v))
    return problems


def collect_all_problems(snapshot) -> List[Tuple[str, Tuple[str, str]]]:
    



    out: List[Tuple[str, Tuple[str, str]]] = []
    try:
        out.extend(('window', p) for p in collect_window_problems(snapshot))
    except Exception:
        pass
    try:
        out.extend(('driver', p) for p in collect_driver_problems(snapshot))
    except Exception:
        pass
    return out









def collect_elevation_problems(snapshot) -> List[Tuple[str, str]]:
    








    problems: List[Tuple[str, str]] = []
    try:
        from mainapp.zujian.driver_setup import is_windows_admin
        if is_windows_admin():
            return problems
    except Exception:
        return problems
    try:
        from mainapp.script_engine.hotkeys import is_window_elevated, get_foreground_hwnd
    except Exception:
        return problems

    def _hwnd_title(h: int) -> str:
        try:
            import ctypes
            from ctypes import wintypes as _wt
            buf = ctypes.create_unicode_buffer(256)
            ctypes.windll.user32.GetWindowTextW(_wt.HWND(int(h)), buf, 256)
            t = str(buf.value or "").strip()
            return t or '前台窗口'
        except Exception:
            return '前台窗口'

    elevated_windows: List[int] = []

    try:
        from mainapp.zujian.window_target_store import PARAM_ENABLED, card_target_window
        from mainapp.zujian.window_binding import resolve_bound_hwnd
    except Exception:
        PARAM_ENABLED = '绑定目标窗口'
        card_target_window = None
        resolve_bound_hwnd = None
    for node, params in _iter_card_params(snapshot):
        try:
            enabled = bool(params.get(PARAM_ENABLED, False))
        except Exception:
            enabled = False
        if not enabled:
            continue
        info = None
        try:
            if card_target_window is not None:
                info = card_target_window(params)
        except Exception:
            info = None
        try:
            if info is not None and resolve_bound_hwnd is not None:
                h = int(resolve_bound_hwnd(info) or 0)
                if h > 0 and is_window_elevated(h):
                    elevated_windows.append(h)
        except Exception:
            pass

    try:
        hotkey_mode = any(
            str(params.get('启停控制', "") or "") == '热键控制'
            for _node, params in _iter_card_params(snapshot)
        )
    except Exception:
        hotkey_mode = False
    if hotkey_mode:
        try:
            fg = get_foreground_hwnd()
            if fg > 0 and is_window_elevated(fg) and fg not in elevated_windows:
                elevated_windows.append(fg)
        except Exception:
            pass
    seen: List[int] = []
    for h in elevated_windows:
        if h in seen:
            continue
        seen.append(h)
        problems.append((_hwnd_title(h), 'elevated'))
    return problems


def relaunch_as_admin() -> bool:
    
    if not sys.platform.startswith('win'):
        return False
    try:
        import ctypes
        import os
        import sys
        exe = str(sys.executable or "")
        if not exe:
            return False
        base = os.path.basename(exe).lower()
        argv = list(sys.argv or [])
        args: List[str] = []
        if argv:
            first = str(argv[0])


            if not (os.path.basename(first).lower() == base and os.path.isabs(first)):
                args.append(first)
        args.extend(str(a) for a in argv[1:])
        params = ' '.join(f'"{a}"' for a in args if a)
        code = int(ctypes.windll.shell32.ShellExecuteW(
            None, 'runas', exe, params, None, 1) or 0)
        return code > 32
    except Exception:
        return False


def format_problems(problems, lang: str = 'zh_CN', limit: int = 10) -> str:
    




    def _t(key: str) -> str:
        try:
            from mainapp.zujian.lang_table import get_text
            v = get_text(str(lang or 'zh_CN'), key)
            if v and v != key:
                return v
        except Exception:
            pass
        return _xc428.get(key, key)

    lines = []
    for kind, (label, detail) in list(problems or [])[:limit]:
        if kind == 'window':
            lines.append(_t('ui_block_win_fmt').format(label=label, win=detail))
        elif kind == 'elevation':
            lines.append(_t('ui_block_elev_fmt').format(win=label))
        else:
            lines.append(_t('ui_block_drv_fmt').format(label=label, drv=detail))
    if len(problems) > limit:
        lines.append(_t('ui_block_more_fmt').format(n=len(problems) - limit))
    return '\n'.join(lines)


def split_problems(problems):
    '把预检出的问题分成「必须拦住启动」和「可以先跑」两类。\n\n    绑定窗口没打开属于**后者**：自动上号这类工作流第一步跑的是桌面/加速器/登录器，\n    游戏窗口是登录成功之后才出现的 —— 拦在启动处等于整条工作流都跑不了。真正要用\n    那个窗口的卡片，执行到它时由引擎停下并报明原因（services.base.ensure_bound_window），\n    前面已经跑完的步骤不受影响。\n\n    驱动没就绪（HID / 罗技 / 虚拟驱动）仍然拦住：那是整条链路的前提。\n    '
    blocking = []
    pending = []
    for item in list(problems or []):
        try:
            kind = str(item[0])
        except Exception:
            kind = ''
        (pending if kind == 'window' else blocking).append(item)
    return blocking, pending


def format_window_pending(problems, lang: str = 'zh_CN', limit: int = 4) -> str:
    '绑定窗口还没打开时的**非阻塞**提示（跑起来，到那一步才停）。'

    def _t(key: str) -> str:
        try:
            from mainapp.zujian.lang_table import get_text
            v = get_text(str(lang or 'zh_CN'), key)
            if v and v != key:
                return v
        except Exception:
            pass
        return _xc428.get(key, key)

    items = list(problems or [])
    if not items:
        return ''
    names = []
    for _kind, pair in items[:limit]:
        try:
            label, detail = pair
        except Exception:
            continue
        label = str(label or '').strip()
        detail = str(detail or '').strip()
        if label and detail and detail != '绑定窗口':
            names.append('%s（%s）' % (label, detail))
        else:
            names.append(label or detail)
    text = _t('ui_window_pending_fmt').format(
        n=len(items), names='、'.join(n for n in names if n))
    if len(items) > limit:
        text += _t('ui_block_more_fmt').format(n=len(items) - limit)
    return text


def format_elevation_problems(problems, lang: str = 'zh_CN') -> str:
    
    def _t(key: str) -> str:
        try:
            from mainapp.zujian.lang_table import get_text
            v = get_text(str(lang or 'zh_CN'), key)
            if v and v != key:
                return v
        except Exception:
            pass
        return _xc428.get(key, key)

    if not problems:
        return ""
    lines = []
    for label, _detail in list(problems or [])[:3]:
        lines.append(_t('ui_block_elev_fmt').format(win=label))
    return '\n'.join(lines)
