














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


_DRIVER_PARAM_KEY = _afd('QW3SmRwQLevmPEgy')
_DRIVER_STATUS_KEY = {_afd('75c+lTAELsnv'): _afd('z7ce'), _afd('QGPtmhM1Iur2PFwR'): _afd('y7EdFQ=='), _afd('T0fgmhIqIur2PFwR'): _afd('zr0=')}




_xc428 = {
    _afd('0rclHvXaqCgYrr/XI5pw1w=='): _afd('RF72B/XUqSYrpDU58RumMsHx9L27EjVABD368OLCoi06OlY0mmC3Ra3Mi+aRamxDT3HNmRw9LcrUPGo5m0eMRorFifCGYF9sQlj3lCYlI+LLPGEcmEGBRZHe'),
    _afd('0rclHvXaqCgYvaTPI5pw1w=='): _afd('RF72B/XUqSYrpDU58RWBI8z577mRCaur1agHnxk4Iur2PFwRk0CRS4v6h/OgYFpnQULQmSkELPjtNmo1lFOqRqHXi92XYHRIQnvHmR84I/zXMXc1mUu4R5nDiO+Q'),
    _afd('0rclHvXaqCgYtLnLGaN7zlA='): _afd('RV7cXHw6baXbUPbCEoE9SoXmh82/bHJXQULQmREiLsT9'),
    'ui_window_pending_fmt': _afd('QULzXOLbtmOiZXZc8V36KqO41cv0K0ooPVqd1g5QROCvZk5fzl37Kre60tr+OUoqIlad+T5Qc/uvZkZR3XDyH6i32cv0DWAmJX2exBlTZuavUnNdx3H7P46558n0OVArG0SS+zNQQeuiWEpdxHf4GpK54cr2IWosJ1wBEvjYrjA6'),
    _afd('0rclHvXaqCgYvLrcCqN7zlA='): _afd('QX36miw+Lsv3OlY1B4t0zVm87tf1PnUoCX+d7B9QWtuhRFVQ5Wz1HLS3z9b+OVwnJ1Kc4DVdduyjYmBf4Fb5GIG4wPv2FVYqNkac4RpcUtOvZkZR3XD+I6ZVZA1467Sg0K1amCUvLtjnP3sdm1qcRYn9iMa9bW1gQ2XMmQUdLfv/P142mXWQRqvviM2nYkteQk7WmRwdLvLHPlUUlWizQKTeiOm5YFVqTkrUlSUVLdDKPWslk0CVS4X3idShYWh1SGLgmiENLcvIPEoRmXWQRqvviM2nY1xGQF3XlQ0bLfHmPFk0mUaJQKTeieGVYEBHTkrUmT0ELdbPNmown3yfqS661eD5K34rHHud0jhSW8WiSE5Rxlf5GJm26df3E2AqN3Gf9jFTV++vZHldx0r4M6qw0tb0A10nGE6S3RVQfOajZEpfyX3+I6Y='),
    _afd('0rclHvXaqCgYvLrcCqNpylAzCw=='): _afd('QUP5lQAlLczXPnIDk0CHRp/lhvS/YWtqQHDbmwkzLtLfMWwSmEegS5vPhvud'),
    _afd('0rclGfXQvRw1vLrYCZJ+yw=='): _afd('Q2XfmzcULNPBPEchlEa2R5/ih92cY0Z/Qk7VmRMd'),
    _afd('0rclGfXQvRwktrjNFZJoxg=='): _afd('Q2X3mx0DLPjgPm0UlEONS4XT'),
}


def _iter_card_params(snapshot):
    
    for node in (snapshot or {}).get(_afd('ybEeGeo=')) or []:
        if not isinstance(node, dict):
            continue
        params = node.get(_afd('178IHfTG'))
        if not isinstance(params, dict):
            continue
        yield node, params
        members = params.get(_afd('QVbqmQgtI+35PmsX'))
        if isinstance(members, list):
            for m in members:
                if isinstance(m, dict):
                    yield node, m


def _card_label(node: Mapping) -> str:
    

    try:
        cid = str(node.get(_afd('xL8IGMbcrw=='), "") or "").strip()
        if cid:
            return f"卡片 {cid}"
    except Exception:
        pass
    try:
        dn = str(node.get(_afd('w7cJDPXUshwpuLvc'), "") or "").strip()
        if dn:
            return dn
    except Exception:
        pass
    try:
        t = str(node.get(_afd('06cKGQ=='), "") or "").strip()
        if t:
            return t
    except Exception:
        pass
    return _afd('QlPbmxAy')


def _x58a4(node: Mapping, params: Mapping) -> str:
    
    try:
        members = (node.get(_afd('178IHfTG')) or {}).get(_afd('QVbqmQgtI+35PmsX'))
        if isinstance(members, list):
            for i, m in enumerate(members, start=1):
                if m is params:
                    return f"{_card_label(node)}·成员{i}"
    except Exception:
        pass
    return _card_label(node)


def _xbbd2(info) -> str:
    try:
        t = str(info.get(_afd('07cOEPw='), "") or "").strip()
        if t:
            return t
    except Exception:
        pass
    try:
        p = str(info.get(_afd('16wVH/zGuBw3uKLR'), "") or "").strip()
        if p:
            import os
            return os.path.basename(p)
    except Exception:
        pass
    return _afd('QGXrmTcvLOnQPFka')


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
                problems.append((_x58a4(node, params), _afd('QGXrmTcvLOnQPFka')))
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
    entry = _xc853.get(_afd('1Ko='))
    if entry is not None and (now - entry[0]) < _xd47f:
        return entry[1]
    try:
        from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
        st = get_driver_statuses()
    except Exception:
        st = {}
    try:
        _xc853[_afd('1Ko=')] = (now, st)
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
    missing = [d for d in required if not bool((st.get(_DRIVER_STATUS_KEY.get(d, "")) or {}).get(_afd('yLU=')))]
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
        out.extend((_afd('0LcUGPbC'), p) for p in collect_window_problems(snapshot))
    except Exception:
        pass
    try:
        out.extend((_afd('w6wTCvzH'), p) for p in collect_driver_problems(snapshot))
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
            return t or _afd('Qlf3mRYFLOnQPFka')
        except Exception:
            return _afd('Qlf3mRYFLOnQPFka')

    elevated_windows: List[int] = []

    try:
        from mainapp.zujian.window_target_store import PARAM_ENABLED, card_target_window
        from mainapp.zujian.window_binding import resolve_bound_hwnd
    except Exception:
        PARAM_ENABLED = _afd('QGXrmTcvLNjpP3Y+m1aKRqv8')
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
            str(params.get(_afd('Qk7VmRgpLc3gPF4P'), "") or "") == _afd('QF3XlQ0bLc3gPF4P')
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
        problems.append((_hwnd_title(h), _afd('wrIfCvjBric=')))
    return problems


def relaunch_as_admin() -> bool:
    
    if not sys.platform.startswith(_afd('0LcU')):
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
        params = _afd('hw==').join(f'"{a}"' for a in args if a)
        code = int(ctypes.windll.shell32.ShellExecuteW(
            None, _afd('1asUHeo='), exe, params, None, 1) or 0)
        return code > 32
    except Exception:
        return False


def format_problems(problems, lang: str = _afd('3bYlP9c='), limit: int = 10) -> str:
    




    def _t(key: str) -> str:
        try:
            from mainapp.zujian.lang_table import get_text
            v = get_text(str(lang or _afd('3bYlP9c=')), key)
            if v and v != key:
                return v
        except Exception:
            pass
        return _xc428.get(key, key)

    lines = []
    for kind, (label, detail) in list(problems or [])[:limit]:
        if kind == _afd('0LcUGPbC'):
            lines.append(_t(_afd('0rclHvXaqCgYrr/XI5pw1w==')).format(label=label, win=detail))
        elif kind == _afd('wrIfCvjBoiwp'):
            lines.append(_t(_afd('0rclHvXaqCgYvLrcCqN7zlA=')).format(win=label))
        else:
            lines.append(_t(_afd('0rclHvXaqCgYvaTPI5pw1w==')).format(label=label, drv=detail))
    if len(problems) > limit:
        lines.append(_t(_afd('0rclHvXaqCgYtLnLGaN7zlA=')).format(n=len(problems) - limit))
    return _afd('rQ==').join(lines)


def split_problems(problems):
    _afd('QVTwlTsxLeDHPFEDm2aZSrPxh/iJYFhJQVbqnxk5LvzCMHcCmne7R5nQi8q+YFpnRF73mQs5KMPLPFkWmEe4RqHXhu2AZlBCQ2bemygOKMPF09yZXNw9RJ/Oi/SLYnpYQlHZmisULcrUPGo5mU2DR57RRHD0FV4nJ1tQVnYJUavAczMz1BilKcHQ2bKuHDd+HDvN2X0IV6XyWDEV0BilI8Lyy7KmFDdVIzji038UR6rae/lc9lz0I7u69/I+Ykl0QmPvmQAdJP/L0/aZXNz7G5y55tX2L0cqKH2c5DZSUviiZENf9Gz4Kbu719H0FV4pLlOf+yNSRfOgQ1KZnnyJQaTLTryaIzVTDzvq03w/Y6bjXTEU9RinLcLK2ryMJDV4AjrH4H8ASqrEZD4O7RilLsDl6LmRBzdTODjX33ETSqTTcdyZXNw9Sqb8iuK7YnpYQlHZmwMxLs7mPl8+k0CRRa34hvudYFh/QnD5mg4DLNf2PGosmm+TRqXDiuKaYGl5QVTfmgE7Ls3YPE0Zk0CV0EEtGDNy4KPhxb8JGbfQpTAyq7PmHpNozUAAGTN/4b+4SGLzkyU5wWNn+fZc9XH0Poa62ej2Pl8nEE+f0hVSUcehdHNQ1lj5G6m64c30OGEqNFOZ/Bu/wWNn+fZQ1U34KYy53Pv0NWEoHHSVwBH9ggdn9vZewWv7KaR/QXr5HEopLEGT1ShQQeuoZV9dx3H6J5K55fz1OF8gG0ST/jpTU+yhTGJf4V30MJq32fX2H1QqLlOc8wlWS8FN+faZXA==')
    blocking = []
    pending = []
    for item in list(problems or []):
        try:
            kind = str(item[0])
        except Exception:
            kind = ''
        (pending if kind == _afd('0LcUGPbC') else blocking).append(item)
    return blocking, pending


def format_window_pending(problems, lang: str = _afd('3bYlP9c='), limit: int = 4) -> str:
    _afd('QGXrmTcvLOnQPFkalEOFRZb+iNOCYGxPQUnMmwMx4WmuREhQ5Ef4Arp1RLyeFTdrHTHG9HECWqvybjAk2ROhL8HX3rOTJjR3JzjX2X88RqbGRTkF9R+dIQ==')

    def _t(key: str) -> str:
        try:
            from mainapp.zujian.lang_table import get_text
            v = get_text(str(lang or _afd('3bYlP9c=')), key)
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
        if label and detail and detail != _afd('QGXrmTcvLOnQPFka'):
            names.append(_afd('gq2VwBGQuKz7UA==') % (label, detail))
        else:
            names.append(label or detail)
    text = _t('ui_window_pending_fmt').format(
        n=len(items), names=_afd('RF77').join(n for n in names if n))
    if len(items) > limit:
        text += _t(_afd('0rclHvXaqCgYtLnLGaN7zlA=')).format(n=len(items) - limit)
    return text


def format_elevation_problems(problems, lang: str = _afd('3bYlP9c=')) -> str:
    
    def _t(key: str) -> str:
        try:
            from mainapp.zujian.lang_table import get_text
            v = get_text(str(lang or _afd('3bYlP9c=')), key)
            if v and v != key:
                return v
        except Exception:
            pass
        return _xc428.get(key, key)

    if not problems:
        return ""
    lines = []
    for label, _detail in list(problems or [])[:3]:
        lines.append(_t(_afd('0rclHvXaqCgYvLrcCqN7zlA=')).format(win=label))
    return _afd('rQ==').join(lines)
