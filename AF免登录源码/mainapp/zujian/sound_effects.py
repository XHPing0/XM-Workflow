














from __future__ import annotations
import base64 as _afb
_afk = b'QIS#\x15\xbeF\x00\xe9\xaa+\t\x04\x88b\xd5h\xfbw\x8f2W]\x91'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import threading

try:
    import winsound as _winsound
    _HAS_WINSOUND = True
except Exception:
    _winsound = None
    _HAS_WINSOUND = False


_x64ef = {

    _afd('Mz09fGbKJ3Kd'): ((880, 90), (1175, 130)),

    _afd('Mz09fGbKKXA='): ((740, 110), (494, 170)),

    _afd('OSIMUGHfNHQ='): ((660, 70), (880, 90), (1320, 120)),

    _afd('OSIMUGHRNg=='): ((880, 80), (660, 100), (494, 140)),

    _afd('Nyg6Tw=='): ((196, 320),),
}


_x5c1b = {

    _afd('OSIMUGHfNHQ='): _afd('Oig6UH3XaG2ZmQ=='),

    _afd('OSIMUGHRNg=='): _afd('OyA2UH3LaG2ZmQ=='),
}


def _x0c47() -> list:
    
    out = []
    try:
        from mainapp.zujian.driver_setup import exe_anchor_dirs, locate_lib_root
        out.append(str(locate_lib_root() or ""))
        for d in (exe_anchor_dirs() or []):
            d = str(d or "")
            if d:
                out.append(os.path.join(d, _afd('PCg6TXTONg=='), _afd('HSAx')))
                out.append(os.path.join(d, _afd('HSAx')))
    except Exception:
        pass
    try:
        p = os.path.dirname(os.path.abspath(__file__))
        for _ in range(3):
            out.append(os.path.join(p, _afd('HSAx')))
            p = os.path.dirname(p)
    except Exception:
        pass
    seen, dedup = set(), []
    for c in out:
        try:
            c = os.path.abspath(str(c or ""))
        except Exception:
            continue
        if c and c not in seen:
            seen.add(c)
            dedup.append(c)
    return dedup


def _x8e14(name: str) -> str:
    
    n = str(name or "")
    roots = _x0c47()
    for root in roots:
        try:
            p = os.path.join(root, _afd('KCA9U3zQ'), n)
            if os.path.isfile(p):
                return p
        except Exception:
            continue
    if roots:
        return os.path.join(roots[0], _afd('KCA9U3zQ'), n)
    return ""


def _x4a72(path: str) -> None:
    
    try:
        from mainapp.script_engine.services.audio import play_sound_file
        play_sound_file(path, wait=True)
    except Exception:
        pass


def play_cue_file(name: str) -> bool:
    
    path = _x8e14(str(name or ""))
    if not path or not os.path.isfile(path):
        return False
    threading.Thread(
        target=_x4a72,
        args=(path,),
        daemon=True,
        name=_afd('MC9+UHrLKGTEzEJlYQ=='),
    ).start()
    return True


def sound_enabled() -> bool:
    
    try:
        from mainapp.zujian import app_settings
        return bool(app_settings.load_settings().get(_afd('tOrjyooNoI95TY+z'), False))
    except Exception:
        return False


def play_cue(kind: str) -> None:
    
    if not sound_enabled():
        return
    key = str(kind or "")

    name = _x5c1b.get(key)
    if name and play_cue_file(name):
        return

    if not _HAS_WINSOUND:
        return
    pattern = _x64ef.get(key)
    if not pattern:
        return

    def _run():
        try:
            for freq, dur in pattern:
                _winsound.Beep(int(freq), int(dur))
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True, name=_afd('MC9+UHrLKGTEyV5s')).start()
