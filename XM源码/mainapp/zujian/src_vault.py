# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'_\xdf"\x9c\x19GQ\xa2\xaaT\x11\xfc\x1f\xb8,|4\x19\xa0Bu\x81\x12\xbe'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv







BUNDLE_NAME = _afd('Mr5L8ng3If3ZJnLSfdFC')
KEY = b'e(\xc7~RBju\x96FJ\xb1I^\xc6Ho\xdc\xe7\x90\xcc\x82\xf7\xd4\xe0\xd1P\x92k\x99\x12\xcf'
