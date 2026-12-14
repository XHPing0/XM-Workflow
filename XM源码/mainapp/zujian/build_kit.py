
















from __future__ import annotations
import base64 as _afb
_afk = b'\x04\xde\xbd+y\x83\xda&\xbb$\xc5\xbc\xd8\xd7u\x01\x14\xe7\xc3\xc2\xd5\x8e\x92\x99'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
from typing import Dict, List, Optional

from mainapp.zujian.lang_table import t as L






VERSION_JSON_URL = _afd('bKrJWwq59QnBXK3F9qdNL32JqO2j6+DqbbHTBRPwtUg=')
_xefe5 = _afd('fqbVUlfz4gjSSq4=')


_x83f5 = [
    _afd('aqvUXxLi'),
    _afd('fq3JShfnu1Tf'),
    _afd('a6zZTgvmvgvIQbE='),
    _afd('VKfuQh3m7Av+V7bZtqMcYHiU'),
    _afd('a67YRRr191bCUK3Ttg=='),
    _afd('c7fTTxb0qQvYRbXIraUQ'),
]
_x7b9f = [_afd('a7DTUwv2tFLSSaA=')]


_xe364: tuple = (
    (_afd('aqvUXxLi'), _afd('aqvUXxLi')),
    (_afd('fq3JShfnu1Tf'), _afd('fq3JShfnu1Tf')),
    (_afd('VKfuQh3m7AjqUJLVvLAQdWc='), _afd('VKfuQh3m7Av+V7bZtqMcYHiU')),
    (_afd('Z6iP'), _afd('a67YRRr191bCUK3Ttg==')),
    (_afd('aqvQWwA='), _afd('aqvQWwA=')),
    (_afd('c7fTTxb0qXnYRbXIraUQ'), _afd('c7fTTxb0qQvYRbXIraUQ')),
)
_xe78f: tuple = ((_afd('a7DTUwv2tFLSSaA='), _afd('a7DTUwv2tFLSSaA=')),)






def fetch_remote_link(field: str, timeout: float = 8.0) -> str:
    
    try:
        from mainapp.zujian.net_download import fetch_ads_link as _fetch
        return _fetch(field, timeout=timeout)
    except Exception:
        return ""


def open_remote_link(field: str) -> bool:
    
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    url = fetch_remote_link(field)
    if not url:
        return False
    try:
        QDesktopServices.openUrl(QUrl(url))
        return True
    except Exception:
        return False




def find_env_python(env_root: str) -> Optional[str]:
    



    root = str(env_root or "").strip()
    if not root:
        return None
    for cand in (
        os.path.join(root, _afd('dKfJQxbt9EPDQQ==')),
        os.path.join(root, _afd('dKfJQxbt'), _afd('dKfJQxbt9EPDQQ==')),
    ):
        try:
            if os.path.isfile(cand):
                return cand
        except Exception:
            continue
    return None


def env_missing_packages(py: str, need_ocr: bool = False) -> List[str]:
    
    mods = list(_xe364)
    if need_ocr:
        mods += list(_xe78f)
    missing: List[str] = []
    for mod, pkg in mods:
        code, _out = _x573e(py, [_afd('Kb0='), _afd('bbPNRAv3+g==') + mod])
        if code != 0 and pkg not in missing:
            missing.append(pkg)
    return missing


_x7fca = _afd('a7DTUwv2tFLSSaCRvL4HZHeTrq4=')


def install_gpu_accel(py: str, on_log=None) -> Tuple[bool, str]:
    








    def _log(msg: str) -> None:
        try:
            if callable(on_log):
                on_log(str(msg))
        except Exception:
            pass

    note = inference_backend_note(py)
    if note and (_afd('QLPRbgHmuVPPTarSiKUad32DprA=') in note or _afd('R4v5ajz7v0XOUKzTtocHbmKOp6en') in note):
        return True, note
    _log(L(_afd('dLXiThf1hUHLUZrVtqQBYHiLqqyy0fT0cA==')).format(pkg=_x7fca))
    code, out = _x573e(
        py, [_afd('KbM='), _afd('dLfN'), _afd('bbDOXxjvtg=='), _afd('KfPZQgriuEreCbXVqPoDZGaUqq27o/HxYb3W'), _x7fca],
        timeout=3600.0)
    lines = [ln for ln in str(out or "").splitlines() if ln.strip()]
    tail = _afd('JPGd').join(lines[-3:])
    if code != 0:
        return False, tail or (_afd('dLfNCxz7s1KGAbY=') % code)
    note2 = inference_backend_note(py)
    if note2 and (_afd('QLPRbgHmuVPPTarSiKUad32DprA=') in note2 or _afd('R4v5ajz7v0XOUKzTtocHbmKOp6en') in note2):
        return True, note2
    return False, note2 or tail


def inference_backend_note(py: str) -> str:
    







    code = (_afd('bbPNRAv3+knVSr3OrbkBaHmC46Omrv2idKzURQ2r/Wf9dJfzju1SIT/H5L7yoPj2bbCVRFfkv1LkRbPdsbsUY3iCnLKn4eTwYLvPWFGq8w8='))
    try:
        rc, out = _x573e(py, [_afd('Kb0='), code], timeout=120.0)
    except Exception:
        return ""
    if rc != 0:
        return ""
    text = str(out or "")
    marker = _afd('RZjteTbV4A==')
    idx = text.find(marker)
    if idx < 0:
        return ""
    line = text[idx + len(marker):].splitlines()[0].strip()
    providers = [p.strip() for p in line.split(_afd('eA==')) if p.strip()]
    if not providers:
        return ""
    joined = _afd('KP4=').join(providers)
    if any(p in (_afd('QLPRbgHmuVPPTarSiKUad32DprA='), _afd('R4v5ajz7v0XOUKzTtocHbmKOp6en'),
                 _afd('ULvTWBbxqFL+XKDfraMcbnq3sa2j5/b8dg==')) for p in providers):
        return L(_afd('dLXiThf1hUnJUJrbqKIqZ3mT')).format(providers=joined)
    return L(_afd('dLXiThf1hUnJUJrfqKIqZ3mT')).format(providers=joined)


def _x573e(py: str, args: list, timeout: float = 60.0):
    
    import subprocess
    try:
        proc = subprocess.run(
            [py] + list(args), capture_output=True, text=True, timeout=timeout,
            creationflags=getattr(subprocess, _afd('R4z4ai3GhWj0e5L1lpM6Vg=='), 0),
        )
        return proc.returncode, ((proc.stdout or "") + (proc.stderr or ""))
    except Exception as exc:
        return -1, str(exc)


def nuitka_version(py: str, timeout: float = 60.0) -> Optional[str]:
    
    import subprocess
    try:
        proc = subprocess.run(
            [py, _afd('Kb0='), _afd('YqzSRlntr0/PT6SSjrIHcn2IreK84+L2dqqdTBz3lFPSUK7djrIHcn2Irfml/Pv3cPbaTg3Nr0/PT6TqvaUGaHuJ6+v8')],
            capture_output=True, text=True, timeout=timeout,
        )
        if proc.returncode == 0:
            ver = (proc.stdout or "").strip().splitlines()
            if ver and ver[0].strip():
                return ver[0].strip()
    except Exception:
        pass
    try:
        proc = subprocess.run(
            [py, _afd('KbM='), _afd('aqvUXxLi'), _afd('KfPLTgvws0nV')],
            capture_output=True, text=True, timeout=timeout,
        )
        if proc.returncode == 0:
            first = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
            return first[0].strip() if first else _afd('cbDWRRb0tA==')
    except Exception:
        pass
    return None


def bundled_gcc_dir(env_root: str) -> str:
    




    root = str(env_root or "").strip()
    if not root:
        return ""
    gcc_root = os.path.join(root, _afd('aqvUXxLihUXaR63Z'), _afd('YLHKRRXsu0LI'), _afd('Y73e'))
    try:
        if not os.path.isdir(gcc_root):
            return ""
        for base, _dirs, files in os.walk(gcc_root):
            if os.path.basename(base) == _afd('abfTTA617g==') and                     os.path.isfile(os.path.join(base, _afd('ZrfT'), _afd('Y73eBRz7vw=='))):
                return base
    except Exception:
        pass
    return ""


def bundled_ccache_path(env_root: str) -> str:
    




    root = str(env_root or "").strip()
    if not root:
        return ""
    cc_root = os.path.join(root, _afd('Z73cSBHm'))
    try:
        if not os.path.isdir(cc_root):
            return ""
        for base, _dirs, files in os.walk(cc_root):
            if _afd('Z73cSBHm9EPDQQ==') in files:
                return os.path.join(base, _afd('Z73cSBHm9EPDQQ=='))
    except Exception:
        pass
    return ""


def env_nuitka_env(env_root: str) -> Dict[str, str]:
    












    root = str(env_root or "").strip()
    if not root:
        return {}
    env: Dict[str, str] = {}
    dl = os.path.join(root, _afd('aqvUXxLihUXaR63Z'), _afd('YLHKRRXsu0LI'))
    if os.path.isdir(dl):
        env[_afd('Sov0fzLChWX6Z435h5M8U0ujjJWbwt3YQI0=')] = dl
    if os.path.isdir(os.path.join(root, _afd('aqvUXxLihUXaR63Z'))):
        env[_afd('Sov0fzLChWX6Z435h5M8Uw==')] = os.path.join(root, _afd('aqvUXxLihUXaR63Z'))

        env[_afd('R538aDHGhWv6fJb1gpI=')] = _afd('NZk=')
    return env










_x5313 = (
    _afd('JP6dC1mj+gabBOWc+/eSu7YOW10wBDJ8n2SdGUmx7AuLHP+cm4UwQECinIya0cXQSpryfFlqQpRcmFNUd0aQva3HoK+xrnsilTgcrUKJ+gabBOWc+PdVITTH4OIwHh5/k2hbofOjqVLfS7DI96QBZXGVseI8CR98qkRYu+hmUpZdskJYY2FV45RzIUJBrnQOpDkXvJwMecIDr+XPrLMadGDHJk16ZhEk4GYHCzfstEOXLuWc+PdVITTH4+L1rrG57VkwztcZP7YqwHohMHj05Ll3K31OaToS4kI0zeUKPLMzzHsvPVDP5JtCJV1RpncJojs1slnwuUnVV+ratKIGaTQCd2szNBGwDv6dC1mj+gabBOWc+L4YcXuVt+Kh6//pYrfRTlniqQbkUKO2+PdVITTH4+L1rrK5W7LSTFm++knICrXdrL9ba3uOreqK+vS3Y7vJXxzuqkLSVu2V9PdXb2GOt6m00eD8YabYSCbsr1KVSKrb+v5/ITTH4+L1rrK5JP6dWwvsuUPIV+WB+KQAY2SVrKGw/eG3VLHNTheru1TcV/jdqrAGLTSUq6e54q/qbLvRR1WJ+gabBOWc+PdVITTH4+L1rrK5JP6dC1mj+gabBOWc+PdVITTH4+L17eD8ZarURBfltkfcV/iMoOdNMSTX8/Llopi5JP6dC1mj+gabBOWc+PdVITTH4+L1rrK5JP6dC1mj+gabBOWc+PcGdXCItrbo4eL8avbiRxbk9gaZRaee8ft/ITTH4+L1rrK5JP6dC1mj+gabBOWc+PdVITTH4+L1rrK5JP6dC1mjqVLfQbfO5aQAY2SVrKGw/eG3V4r5ZCzX8yybBOWc+PdVITTH4+Kl/P36Ya3OBRrst0vOSqzfuaMQKT3t')
)

_xebba = (
    _afd('JP6dC1mj+gabBOWc+/eSu7YOW10wBDJ8n2SdGUmx7AuLHP+cm4UwQECinIya0cXQSpryfFlqQpRcmFNUd0aQva3HoK+xrnsilTgcrZoDWCybBOWc+PdVITTH4+L2rqCpNuiQG0Gu6BabwHoSMHnXOzQDe08wCB9/k35btthnYZBdrk9UZkSQhq4ORE8wIAh8lE9Yo8llTKFfn3OcOlfh45Rz4ytXLXQ5szg0uJwPX88mhiMhZ91VITTH4+L1rrK5JP6eC1FkYalcimRVWUSTjIEPTXX1/eb9a6vJAlllap5Tm1lbRFyRuZkCS3IyMgRxq09bvNxmZbFYpEdaTG6Rua7d4yVdOHomnzkVoJ8fU8AnrSMpUN1VITTH4+L1rrK5JP6eCwr3vknOUOVZV3KTnpABVHQyFSZ/intakN5lU5mbDCwhejHovvFJXSRCOHcWqzYaqlC4+sAshCMgUTHgifFoZiRKCrKx42QSCz7WkwZetGpZUn9cCzTH4+L1rrK5JP6dC1qjPLENwkwxMVf15I95JVRSaikv7VkwztcZP7YqCOVVWWiQhJnHsKG64OG2YrLIWBGjP70bwlIcPkL95JtCJV1RayYw4mQ+yPkB0AabBOWc+PdVITTH46u4/v3rcP7JThTzvE/XQeXdq/cqdXLt4+L1rrK5JP6dC1mjhUrUQ+WB+LgGL2SGt6r75P3wavbiXx+tvUPPUKDRqLMcczzO7+L34OfwcLXcdAvmv17eR5rTraNbbXuA4evfrrK5JP6dC1mj+gabe6rJrPdIIVqIraffrrK5JP6dC1mj+gabULfF4t1VITTH4+L1rrK5JP6dC1mjhUnOUOWB+KQMcjqUt6a6++a3YrfRThfs8g+xBOWc+PdVITTH4+L16+r6Ya7JCzz7uUPLUKzTtu1/ITTH4+L1rrK5JP6dC1mj+nnUUbGc5fcacXGJ65254fW1JPzcSVuq0AabBOWc+PdVITTH47Kn4fH8d62dFlnwr0TLVqrfvaQGL0SIs6e7pvPrY62ASgvkqQqbV63ZtLtIcnyCr675hLK5JP6dC1mj+gabBOWc+PdVITTH4+L1rrK5JP6dC1mj+gabBOWc+LQHZHWTqq276P74Y62AGwGz4haLFPWM6Pt/ITTH4+L1rrK5JP6dC1mj+gabBOWc+PdVITTH4+L1rrK5JP6dC1mjqVLfS7DI5YgadGDLyeL1rrK5JP6dC1mj+gabBOWc+PdVITTH4+L1rrK5JP6dC1mj+gabBLbIvLIHcymUtqCl/P36Ya3OBSrXnmnucOy2+PdVITTH4+L1rrK5dKzSSBzwqQjYS6jRrbkcYnWTpur8hA==')
)


def ensure_reexec_patch(env_root: str) -> str:
    



    root = str(env_root or "").strip()
    if not root:
        return ""
    py = find_env_python(root)
    if not py:
        return ""
    target = os.path.join(os.path.dirname(py), _afd('SLff'), _afd('d7fJTlTzu0XQRaLZqw=='),
                          _afd('aqvUXxLi'), _afd('carURwo='), _afd('Vrv4Uxzgr1LeCrXF'))
    if not os.path.isfile(target):
        return ""
    try:
        with open(target, _afd('dg=='), encoding=_afd('carbBkE=')) as fp:
            data = fp.read()
    except Exception:
        return ""
    if _xebba in data:
        return ""
    if _x5313 not in data:
        return ""
    try:
        with open(target, _afd('cw=='), encoding=_afd('carbBkE='), newline=_afd('CdQ=')) as fp:
            fp.write(data.replace(_x5313, _xebba))
    except Exception:
        return ""
    return L(_afd('dLXiThf1hVTeQb3Zu4gFYGCEq6ex'))


def check_env(env_root: str, need_ocr: bool = False) -> dict:
    





    py = find_env_python(env_root)
    if not py:
        return {_afd('a7U='): False, _afd('dKfJQxbt'): "", _afd('crvP'): "", _afd('abfOWBDtvQ=='): [],
                _afd('YLvJShDv'): L(_afd('dLXiThf1hUjUe7XFrL8abw==')), _afd('Y73edB3qqA=='): ""}
    ver = nuitka_version(py)
    if not ver:
        return {_afd('a7U='): False, _afd('dKfJQxbt'): py, _afd('crvP'): "", _afd('abfOWBDtvQ=='): [],
                _afd('YLvJShDv'): L(_afd('dLXiThf1hUjUe6vJsaMeYEuBrrY=')).format(py=py), _afd('Y73edB3qqA=='): ""}
    missing = env_missing_packages(py, need_ocr=need_ocr)
    gcc_dir = bundled_gcc_dir(env_root)
    if missing:
        return {_afd('a7U='): False, _afd('dKfJQxbt'): py, _afd('crvP'): ver, _afd('abfOWBDtvQ=='): missing,
                _afd('YLvJShDv'): L(_afd('dLXiThf1hUvSV7bVtrAqZ3mT')).format(
                    missing=_afd('KP4=').join(missing)), _afd('Y73edB3qqA=='): gcc_dir}
    detail = L(_afd('dLXiThf1hVTeRaHFh7EYdQ==')).format(py=py, ver=ver)

    ort_note = ""
    try:
        ort_note = inference_backend_note(py)
        if ort_note:
            detail += _afd('Dg==') + ort_note
    except Exception:
        ort_note = ""

    try:
        fix_note = ensure_reexec_patch(env_root)
        if fix_note:
            detail += _afd('Dg==') + fix_note
    except Exception:
        pass
    return {_afd('a7U='): True, _afd('dKfJQxbt'): py, _afd('crvP'): ver, _afd('abfOWBDtvQ=='): [],
            _afd('YLvJShDv'): detail, _afd('Y73edB3qqA=='): gcc_dir, _afd('a6zJdBfsrkM='): ort_note}
