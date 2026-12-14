











from __future__ import annotations
import base64 as _afb
_afk = b'\xda\xd6-\xdf"\n\xeb\xb9X\x0e\xf2\xef\x7fP\x15\xe6U\x12:b\xa3\xf4\x8a\x92'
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

try:
    import ctypes
    from ctypes import wintypes
    _winmm = ctypes.windll.winmm
    _HAS_MCI = True
except Exception:
    _winmm = None
    _HAS_MCI = False

_MCI_ALIAS = _afd('u7ByqU1jiNw=')
_xa9fc = {_afd('9KFMqQ=='), _afd('9KFMqUc=')}


def _x8752(cmd: str) -> int:
    
    if _winmm is None:
        return 1
    try:
        return int(_winmm.mciSendStringW(str(cmd), None, 0, None) or 0)
    except Exception:
        return 1


def _x8327(path: str) -> bool:
    
    p = str(path or "").replace(_afd('+A=='), _afd('+PQ='))
    if _x8752(f'open "{p}" type mpegvideo alias {_MCI_ALIAS}') == 0:
        return True
    if _x8752(f'open "{p}" alias {_MCI_ALIAS}') == 0:
        return True
    return False


def _x1580() -> None:
    try:
        _x8752(f"close {_MCI_ALIAS}")
    except Exception:
        pass


def play_sound_file(path: str, wait: bool = False) -> bool:
    




    p = str(path or "").strip()
    if not p:
        return False
    if not os.path.exists(p):
        return False
    ext = os.path.splitext(p)[1].lower()

    if ext in _xa9fc and _HAS_WINSOUND:
        try:
            if wait:
                _winsound.PlaySound(p, _winsound.SND_FILENAME)
            else:
                _winsound.PlaySound(p, _winsound.SND_FILENAME | _winsound.SND_ASYNC)
            return True
        except Exception:
            pass

    def _mci_run():
        try:
            if not _x8327(p):
                return
            try:
                if wait:
                    _x8752(f"play {_MCI_ALIAS} wait")
                else:
                    _x8752(f"play {_MCI_ALIAS}")
            finally:
                _x1580()
        except Exception:
            pass

    if wait:
        _mci_run()
    else:
        threading.Thread(target=_mci_run, daemon=True, name=_afd('u7AAvldugtZ1Y5GG')).start()
    return True


def play_beep(freq: int = 880, duration_ms: int = 180) -> bool:
    
    if not _HAS_WINSOUND:
        return False
    try:
        threading.Thread(
            target=lambda: _winsound.Beep(int(freq), int(duration_ms)),
            daemon=True,
            name=_afd('u7AAvldugtZ1bJeKDw=='),
        ).start()
        return True
    except Exception:
        return False


def play_hint_sound(path: str = "") -> bool:
    
    p = str(path or "").strip()
    if p and os.path.exists(p):
        return play_sound_file(p)
    return play_beep()


def warm_up(path: str = "") -> None:
    









    def _run():
        try:
            if _HAS_WINSOUND:
                _winsound.Beep(880, 1)
        except Exception:
            pass
        try:
            if _HAS_MCI:
                _x8752(_afd('ubddvkBjh9Asd9KYHiZwhyB2Uw2Dm//mqqNZ'))
        except Exception:
            pass
        p = str(path or "").strip()
        if p and os.path.exists(p):
            try:
                if _x8327(p):
                    _x1580()
            except Exception:
                pass

    threading.Thread(target=_run, daemon=True, name=_afd('u7AAvldugtZ1eZOdEiVl')).start()


def stop_sound() -> None:
    
    try:
        if _HAS_WINSOUND:
            _winsound.PlaySound(None, 0)
    except Exception:
        pass
    _x1580()
