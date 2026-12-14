# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'\x1b\x81/\x83L\xa0:\x94\x90\xc6s\xcc\xeaR\x17?\x06_\x87\x1f\xfd$cM'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv















import threading

from diaoyong.auth_client import AuthClient, AuthError
from diaoyong.server_config import 服务器 as _服务器
from diaoyong.server_config import 安全 as _安全


_x61c9 = ""
_x36de = threading.Lock()


def get_machine_code():
    
    global _x61c9
    if _x61c9:
        return _x61c9
    with _x36de:
        if _x61c9:
            return _x61c9
        try:
            from diaoyong.machine_code import get_machine_code_enc
            v = (get_machine_code_enc() or "").strip()
            if v:
                _x61c9 = v
                return v
        except Exception:
            pass

        try:
            import uuid
            n = uuid.getnode()
            h = f"{n:012x}"
            v = _afd('IQ==').join(h[i:i + 2] for i in range(0, 12, 2)).upper()
            _x61c9 = v
            return v
        except Exception:
            return ""


def get_machine_code_enc():
    return get_machine_code()


def get_hw_components():
    
    try:
        from diaoyong.machine_code import get_hw_components
        return get_hw_components() or []
    except Exception:
        return []


def make_client(timeout=None, session_timeout=None, build_id=None):
    
    s = _服务器
    return AuthClient(
        s[_afd('c+5c9w==')], s[_afd('a+5d9w==')], s[_afd('evFf3CXE')], s[_afd('Y7Matn2ZZeTlpA==')], s[_afd('fuUdtnmRA8vgsxE=')],
        s.get(_afd('fehB5CnSSub5qAc='), ""),
        timeout=float(timeout if timeout is not None else s.get(_afd('b+hC5iPVTg=='), 8)),
        algo_key=s.get(_afd('eu1I7BPLX+0='), ""),
        build_id=build_id if build_id is not None else _安全.get(_afd('efRG7yj/U/A='), ""),
        session_timeout=int(session_timeout if session_timeout is not None
                            else s.get(_afd('/z21a+M90iIVIOR6'), 60)),
    )


def consume_point(feature_id, request_id=None, token=None):
    












    if token is None:
        token = ""
        try:
            from PySide6.QtWidgets import QApplication
            app = QApplication.instance()
            if app is not None:
                token = getattr(app, _afd('ROBJ3CDPXf3+mQejgTd5'), "") or ""
        except Exception:
            pass
    if not request_id:
        import uuid
        request_id = uuid.uuid4().hex
    return invoke(_afd('a+5G7Tj/Wfv+tQahjw=='), {
        _afd('evFf3CXE'): _服务器[_afd('evFf3CXE')],
        _afd('b+5E5iI='): token,
        _afd('feRO9znSX8v5og=='): str(feature_id or ""),
        _afd('aeRe9inTTsv5og=='): str(request_id or ""),
    })


def invoke(cmd, data):
    





    data = dict(data or {})
    if not str(data.get(_afd('efRG7yj/U/A='), "")).strip():
        data[_afd('efRG7yj/U/A=')] = _安全.get(_afd('efRG7yj/U/A='), "")
    if cmd in (_afd('d+5I6iI='), _afd('aeRI6j/UX+Y='), _afd('b/NG4iA=')) and not data.get(_afd('c/Zw4CPNSvv+ox24mQ==')):
        hw = get_hw_components()
        if hw:
            data[_afd('c/Zw4CPNSvv+ox24mQ==')] = hw
    c = make_client()
    c.handshake()
    return c.call(cmd, data)
