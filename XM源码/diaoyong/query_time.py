# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'\xb3\x17s\x7f\xae\x82r\x03\x14\x07\xa3\xac\xe7\xb9`\xd4\x16\x18 wrU\x87i'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from diaoyong.api import invoke


def run_query_time(account, password):
    
    return invoke(_afd('wmIWDdfdBmp5Yg=='), {
        _afd('0mcDIMfm'): _x8b7f(), _afd('0nQQENvsBg=='): account, _afd('w3YADNntAGc='): password,
    })


def query_time_by_token(token):
    
    return invoke(_afd('wmIWDdfdBmp5Yg=='), {_afd('0mcDIMfm'): _x8b7f(), _afd('x3gYGsA='): token})


def _x8b7f():
    from diaoyong.server_config import 服务器
    return 服务器[_afd('0mcDIMfm')]
