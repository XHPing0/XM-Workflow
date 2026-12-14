# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'ObO\xcfq7\xe6\xf5\x17=5\xb9\xbd\x82\x8b\xa1\xb5\xbe7\x8b\xb7\xf6\x8a\xd0'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from diaoyong.api import invoke
from diaoyong.machine_code import get_machine_code_enc


def run_unbind(account, password, mac):
    
    return invoke(_afd('Ogwtph9T'), {
        _afd('LhI/kBhT'): _xda94(),
        _afd('LgEsoARZkg=='): account, _afd('PwM8vAZYlJE='): password,
        _afd('IgMspxhZg6p0UlHc'): mac or get_machine_code_enc() or "",
    })


def _xda94():
    from diaoyong.server_config import 服务器
    return 服务器[_afd('LhI/kBhT')]
