# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b".'T\x859g$\xe3\xc1\xd0\xeaA\xbdS\xf8\xe3\xd8\xf3.H\x97\x95\xd8\x83"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv









from diaoyong.api import invoke


AD_TYPE_ALIASES = (_afd('T0M='), _afd('y57rYKjtwFxgNmvu'), _afd('y57rYKjtwmxROWzT'))


def is_ad_announcement(item) -> bool:
    




    try:
        t = str((item or {}).get(_afd('Wl4k4A==')) or "").strip().lower()
        return t in AD_TYPE_ALIASES
    except Exception:
        return False


def _x772b():
    from diaoyong.server_config import 服务器
    return 服务器[_afd('T1ck2lAD')]


def fetch_announcements():
    




    try:
        code, msg, data = invoke(_afd('T0k66kwJR4astYQ1zg=='), {_afd('T1ck2lAD'): _x772b()})
        if code == 0 and data:
            items = (data.get(_afd('R1Mx6Eo=')) or []) if isinstance(data, dict) else []
            return [it for it in items if not is_ad_announcement(it)]
    except Exception:
        pass
    return []


def run_announcement():
    
    items = fetch_announcements()
    if not items:
        return ""
    parts = []
    for it in items:
        title = str(it.get(_afd('Wk4g6Vw='), "") or "").strip()
        content = str(it.get(_afd('TUg68VwJUA=='), "") or "").strip()
        if content:
            parts.append((title + _afd('JA==') if title else "") + content)
    return _afd('JC0=') + _afd('JC15qBRKCc7s/cdskH7VzvXeA2W6uPWuAwp5qBRKCc7s/cdskH7VzvXeJEI=').join(parts)
