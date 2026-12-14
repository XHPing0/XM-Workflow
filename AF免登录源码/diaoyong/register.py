# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'\xc6\xa6z]Vca\xd8b^\xe0o\xa0`\xd8\xcb\x91\x006d\xf3\x11\xa2\xd0'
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


def run_register(account, password, super_password, card_key, referrer, mac, bd):
    params = {
        _afd('p9YKAj8H'): _x8585(),
        _afd('p8UZMiMNFQ=='): account, _afd('tscJLiEME7w='): password,
        _afd('tdMKAiYCEqsVMZIL'): super_password,
        _afd('q8cZNT8NBIcBMYQK'): mac or get_machine_code_enc() or "",
    }
    if card_key and str(card_key).strip():
        params[_afd('pccIOQkNDg==')] = str(card_key).strip()
    return invoke(_afd('tMMdNCUXBKo='), params)


def _x8585():
    from diaoyong.server_config import 服务器
    return 服务器[_afd('p9YKAj8H')]
