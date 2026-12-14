import base64 as _afb
_afk = b'\xe5\xb5\x06\xed\xccF\xbc\xfe!9\xcc~b\x8f\x15/\xdb4\xf8\x14\x9c7\xc0`'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv







import os
import sys

_x14fe = _afd('ttpgmbsnzpt9dKUdEOBmQL1ApEP1WaQPksZarrk0zptPTZobEPx8QLVoqmHy')
_x87d4 = _afd('pPPuamajNlbEtVqb1SrxkkfSTZU=')


def _xef2d() -> str:
    
    try:
        script = os.path.abspath(sys.argv[0] or "")
        ext = os.path.splitext(script)[1].lower()
        if ext in (_afd('y9B+iA=='), _afd('y9dnmQ=='), _afd('y9ZriQ==')):
            return f'"{script}"'
        exe = os.path.abspath(sys.executable or "")
        if exe:
            return f'"{exe}" "{script}"'
    except Exception:
        pass
    return ""


def is_enabled() -> bool:
    
    try:
        import winreg
    except Exception:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _x14fe) as k:
            val, _ = winreg.QueryValueEx(k, _x87d4)
            return bool(val)
    except FileNotFoundError:
        return False
    except Exception:
        return False


def set_enabled(on: bool) -> bool:
    
    try:
        import winreg
    except Exception:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _x14fe, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                cmd = _xef2d()
                if not cmd:
                    return False
                winreg.SetValueEx(k, _x87d4, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(k, _x87d4)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
