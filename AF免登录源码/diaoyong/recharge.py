# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'2K\x0e)x\xa1\xe7\xb3\xbb\x99/\x88\xb0\xc4\xa4c\xcd\xd2\x967D4\x85\x8a'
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


def run_recharge(account, password, card_key, mac):
    return invoke(_afd('QC5tQRnTgNY='), {
        _afd('Uzt+dhHF'): _x776e(),
        _afd('UyhtRg3Pkw=='): account, _afd('Qip9Wg/Oldc='): password,
        _afd('USp8TSfPiA=='): card_key,
        _afd('XyptQRHPguzY9kvt'): mac or get_machine_code_enc() or "",
    })


def _x776e():
    from diaoyong.server_config import 服务器
    return 服务器[_afd('Uzt+dhHF')]
