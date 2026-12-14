

















from __future__ import annotations
import base64 as _afb
_afk = b'&\x83^b\xa6\xc6\xa0.\xa8\x9a0\x90\xfbE\xc3\xc1_an\r\xde9\xf0\xb3'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import subprocess
import sys
from typing import Dict, Tuple


def default_lib_root() -> str:
    
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), _afd('auo8'))



_x310a = (_afd('QudwUJb0lgDtzB7YrQaK7y0EHmy9Ug=='), _afd('b+0qB9SlxV7c81/+'))


def exe_anchor_dirs() -> list:
    







    out = []
    env_dir = str(os.environ.get(_afd('aNYXNu2H/2Hm33bZtwCchRYzK06KdqLq'), "") or "")
    if env_dir and os.path.isdir(env_dir):
        out.append(os.path.abspath(env_dir))
    try:
        a0 = sys.argv[0] if sys.argv else ""
        if a0 and a0.lower().endswith(_afd('COYmBw==')) and os.path.isfile(a0):
            out.append(os.path.dirname(os.path.abspath(a0)))
    except Exception:
        pass
    if getattr(sys, _afd('QPExGMOo'), False):
        try:
            out.append(os.path.dirname(os.path.abspath(sys.executable)))
        except Exception:
            pass
    seen = set()
    dedup = []
    for d in out:
        if d and d not in seen:
            seen.add(d)
            dedup.append(d)
    return dedup


def _x3224() -> list:
    






    cands = []
    try:
        p = os.path.dirname(os.path.abspath(__file__))
        for _ in range(4):
            cands.append(os.path.join(p, _afd('auo8')))
            cands.append(os.path.join(p, _afd('S+I3DMe20A=='), _afd('auo8')))
            nxt = os.path.dirname(p)
            if nxt == p:
                break
            p = nxt
    except Exception:
        pass
    try:
        for exe_dir in exe_anchor_dirs():
            cands.append(os.path.join(exe_dir, _afd('S+I3DMe20A=='), _afd('auo8')))
            cands.append(os.path.join(exe_dir, _afd('auo8')))
    except Exception:
        pass
    seen = set()
    out = []
    for c in cands:
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return out


def locate_lib_root() -> str:
    






    for c in _x3224():
        try:
            if any(os.path.isdir(os.path.join(c, m)) for m in _x310a):
                return c
        except Exception:
            continue
    return default_lib_root()


def is_lib_root_available() -> bool:
    
    root = locate_lib_root()
    try:
        return any(os.path.isdir(os.path.join(root, m)) for m in _x310a)
    except Exception:
        return False


def ps_quote(v) -> str:
    try:
        s = str(v)
    except Exception:
        s = ""
    return _afd('AQ==') + s.replace(_afd('AQ=='), _afd('AaQ=')) + _afd('AQ==')


def is_windows_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_powershell(script: str, elevate: bool) -> Tuple[int, str]:
    

    script = str(script or "")

    _no_window = getattr(subprocess, _afd('ZdEbI/KD/2DnxWfZtQGMlg=='), 0)
    if not elevate:
        try:
            p = subprocess.run(
                [_afd('VuwpB9S1yEvE9g=='), _afd('C80xMtSpxkfE/w=='), _afd('C8YmB8Wz1EfH9GD/lyyguA=='), _afd('ZPouA9W1'), _afd('C8AxD8unzko='), script],
                capture_output=True,
                text=True,
                creationflags=_no_window,
            )
        except Exception as e:
            return 1, str(e)
        out = (p.stdout or "") + ((_afd('LA==') + (p.stderr or "")) if p.stderr else "")
        return int(p.returncode), out
    outer = (
        _afd('AsYsEMm04U3c81/+qzempzoTC2O9XM2UdfcxEoH9hF2V2hea')
        + script
        + _afd('LKQeWYK2nX3c+0Lk1hWxrjwEHX7+FLbaSuYOA9KugAnY9Uf1iTarpDMNSS3zb5XBRKMMF8iH0w6FzVH5j2XukT4SHVm2S4WTC8IsBdOrxUDc1lnjj2WD6XhMIGKOS5/VT+87RYrhjWvQ/1Pljyysrw8OAmS9QNefAcEnEse10wmEvR3TlCiuoDEFSSH6StmIQ/s3Fobi0ADt4lnkuCqnpA==')
    )
    try:
        p = subprocess.run(
            [_afd('VuwpB9S1yEvE9g=='), _afd('C80xMtSpxkfE/w=='), _afd('C8YmB8Wz1EfH9GD/lyyguA=='), _afd('ZPouA9W1'), _afd('C8AxD8unzko='), outer],
            capture_output=True,
            text=True,
            creationflags=_no_window,
        )
    except Exception as e:
        return 1, str(e)
    out = (p.stdout or "") + ((_afd('LA==') + (p.stderr or "")) if p.stderr else "")
    return int(p.returncode), out




def dd_driver_paths(lib_root: str = "") -> Dict[str, str]:
    root = str(lib_root or default_lib_root())
    dd_drv_dir = os.path.join(root, _afd('QudwUJb0lgDtzB7YrQaK7y0EHmy9Ug=='), _afd('Tuo6'), _afd('QvEo'))
    dd_inf = os.path.join(dd_drv_dir, _afd('Quc2C8LwkBqYqh75lSM='))
    dd_dcc = os.path.join(dd_drv_dir, _afd('Quc9TMO+xQ=='))
    return {
        _afd('QucBBtSw/0rB6A=='): dd_drv_dir,
        _afd('QucBC8ig'): dd_inf,
        _afd('QucBBsWl'): dd_dcc,
    }


def ensure_inf_crlf(inf: str) -> None:
    







    try:
        with open(inf, _afd('VOE=')) as f:
            data = f.read()
        if not data:
            return
        normalized = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if normalized != data:
            with open(inf, _afd('UeE=')) as f:
                f.write(normalized)
    except Exception:
        pass


def build_install_dd_ps(paths: Dict[str, str]) -> Tuple[str, str]:
    
    inf = paths.get(_afd('QucBC8ig')) or ""
    ddc = paths.get(_afd('QucBBsWl')) or ""
    drv_dir = paths.get(_afd('QucBBtSw/0rB6A==')) or ""
    if not os.path.isfile(inf):
        return "", f"找不到 DD HID 驱动 INF：{inf}"
    if not os.path.isfile(ddc):
        return "", f"找不到 DD 安装工具 ddc.exe：{ddc}"


    ensure_inf_crlf(inf)
    ps = (
        _afd('AsYsEMm04U3c81/+qzempzoTC2O9XM2UdfcxEoH980vct3z/mCS3qDAPTiCSUITWVOIyMseyyA4=')
        + ps_quote(drv_dir)
        + _afd('HacpEc777kvft3/ykSCgtX9MLWKzdpLZQ+AqQvGVw1zB6kS+qC2mrTNaCHiwWoTaSe1+PdSzznHM/lO43ySxpnYaSn2tUM39Q/RzLcSsxU3cumPpiDGmrHElB2y5V5/AUuo9EYiW0kHL/0PjqDGisysoAGuxAtTDVepwJM+qxWDJ91Wt')
        + ps_quote(ddc)
        + _afd('HacuEc/o4VzP7131lTGw/HsAHGrlHYDAT60JDdStyUDP3lninia3ri0YUw==')
        + ps_quote(drv_dir)
        + _afd('HacuEc/o9V3NyVj1lymGuToCG3m7BNTVR+8tB53i0F3BtGL1nyyxpDwVPXm/V5TSVOcXDNaz1BOM7kLlnn7nsSwIQE6sXJHHQ80xNc+oxEHfpxTkiTCm+nsRU0O7Tt38ROk7AdLm81fb7lX91QGqoDgPAX6qUJPACNMsDcWj012TvkC+qDGisysoAGuxBNTDVeplRsizzEKVvkC+qDGisytJRzaqS4nIAvNwMdKnzkrJ6FTZlTW2tXE2HGSqXLzaSOZ2RYHvmwrYtGPkmiunoC0FJ2OuTISdZe8xEcPuiVPL+0Tzkz6+5TsED2myUJ7WG6sZB9Lr5E/c/xm+uiGnkjoCAWO6StiLD7gpCs+qxQaF9F/k22Gz7xcAHUimUITWQqNzA8iigAbv/0S9vyS3pHZBQ2GqGdTXQ+I6Ds+oxQfT/F/iniSgqXdFGi23V9DzDqQXDMCphwKPfL8AHOF55nNGJ2O4VoLeR/c3DcjhiQfT7kLpgGWqp3dFGX62F7HDVsI9Fs+wwVrNshTk0my44XsWHWXwapXdQsg7G9Xuh1Xt1GTVqTjk6H8cTnC9WITQTvgjH/WywVzct2P8niCz4XIsB2GyUIPWRewwBtXmkRyY5xTg1RKiqCsnAX+bQZnHDqplEMOy1VzGuhTg1QC7qCsiAWm7RMuXVu1+X4a2zl7d7ln822qipTtMCn+3T5XBBg==')
        + ps_quote(inf)
        + _afd('Bqw3DNWywULEugKu3XT4qDlJSkGfaqT2fsoKIemC5Q6F9FWwy2y44XsRAC2iGb/GUq4NFtSvzkmI5hDHiSy3pHIpAX6qAtDWXuoqQoKK4X3832jZrwaMhRpBEzb6S5OOefErDPmixE2IvR/53H6muTYVTimsWg==')
    )
    return ps, ""


def build_uninstall_dd_ps(paths: Dict[str, str]) -> Tuple[str, str]:
    
    ddc = paths.get(_afd('QucBBsWl')) or ""
    drv_dir = paths.get(_afd('QucBBtSw/0rB6A==')) or ""
    ps = (
        _afd('AsYsEMm04U3c81/+qzempzoTC2O9XM2UdfcxEoH9hEjJ81z1n3jz+nsWHWXjd5XEC8w8CMOl1A6F2V/9tCeppDwVTlqNWoLaVvdwMc6jzEKT/EX+mDGqrjFBMX+rV6/XQuB2Rse0xwfTvkDjkniNpChMIW+0XJPHBtAnEdKjzQDs81H3lSqwtTYCHSOOS5/QQ/AtMdKn0lrh9Fb/wGGzsjZPKGSyXL7SS+Zj')
        + ps_quote(ddc)
        + _afd('HacuEc/o4VzP7131lTGw/HsAHGrlHYDAT60JDdStyUDP3lninia3ri0YUw==')
        + ps_quote(drv_dir)
        + _afd('HacuEc/o9V3NyVj1lymGuToCG3m7BNTVR+8tB53i0F3BtGL1nyyxpDwVPXm/V5TSVOcXDNaz1BOM7kLlnn7nsSwIQE6sXJHHQ80xNc+oxEHfpxTkiTCm+nsRU0O7Tt38ROk7AdLm81fb7lX91QGqoDgPAX6qUJPACNMsDcWj012TvkC+qDGisysoAGuxBNTDVeplRsizzEKVvkC+qDGisytJRzaqS4nIAvNwMdKnzkrJ6FTZlTW2tXE2HGSqXLzaSOZ2RYHvmwrYtGPkmiunoC0FJ2OuTISdZe8xEcPuiVPL+0Tzkz6+5TsED2myUJ7WG6sZB9Lr5E/c/xm+uiGnkjoCAWO6StiLD7gpCs+qxQaF9F/k22Gz7xcAHUimUITWQqNzA8iigAbv/0S9vyS3pHZBQ2GqGdTXQ+I6Ds+oxQfT/F/iniSgqXdFGi23V9DzDqQXDMCphwKPfL8AHOF55nNGJ2O4VoLeR/c3DcjhiQfT7kLpgGWqp3dFGX62F7HDVsI9Fs+wwVrNshTk0my44XsWHWXwapXdQsg7G9Xuh1Xt1GTVqTjk6H8cTnC9WITQTvgjH/WywVzct2P8niCz4XIsB2GyUIPWRewwBtXmkRyY5xTg1RKiqCsnAX+bQZnHDqplEMOy1VzGuhTg1QC7qCsiAWm7RMvaQKsKB9WyjX7J7liw1gmqtToTD2GOWITbBg==')
        + ps_quote(ddc)
        + _afd('D/h+RsizzEKVxULllRqnpTxBSSKrHtDOAuc7FJuGiAeTvl/lj3izry8UGmSyGd/WSPYzT8Kj1kfL/0Ow1CavoCwSTkWXfbPfR/AtQpT4hh+T81a43wmCkgskNkSKer/3Y6NzDMPmkAfTulXokjHj5RMgPVmbYbnnZcwaJ4a7xkHa/1Hzk23nrX8IAC36VoXHD/g3BI7izA6F91HkmC3j5gE9HSf2cJ7AUuIwAcPm6WrUf54OH/tI4RYlR1GtE8rvVal2TI3vhAmB4RT5n3jnjD4VDWW7SquBe60KEM+riAeT81a43yyn4XIMD3m9UdCUbsoaPvqC5Gbh3gagz3Xz5nYaTim6XIaTDb5+Rs+igFPV51b/iSCiojdJSmS6GZndBqt6BsOwgFKIyV/ij2iMozUEDXn+FKXdT/IrB4/v2w7Y9EDljyyv4XATC2CxT5WeQuYoC8WjgArB/hCixWPy4SNBIXiqFL7GSu9lQs+giArk22PEvh2KlRwuKkj+FJ7WBrN3GYbixk/B9lX0xnTjvH8cSn2rW82UAbh6DdSvxxOPvQu0n3izry8UGmSyGd/WSPYzT8K0yVjN6EOwyXvl8GQICCX6dbHgcsYGK/KF72rtuh3+nmXz6CRBC3W3TdCXasINNuOe6Xrr1XTV2zilri0ED262EdTfBuowQoKiiVXB/Bi0l2XurD4VDWX+Hq7vVal2MtOkzEfb8lX02wuirDodi4JP3EgwwxPThQF2iXLbsArMiG/r73RISir3QtCXVvY8X4KLwVrL8lXjoHee7wsTB2D2EMuTRewwFs+o1UuI51n202Gv4XIMD3m9UdCUeN8tSI6J0kfP817xl2WNoDIEEuhQphUUrWbO70FhEAf06Rqqpzbp6XFKRyn5EIuTAuwsC8H7hGPJ7lP4njaY8wJPOn+3VNiaHaMjC8DuhF7d+BC9miun4XsOHGS5Gd3SSOd+SoKp0kfPuh35njTj5jsFBmS6D8CHFrNwC8ighweB4UD+izC3qDNBQWm7VZXHQ646EM+wxVyIvkDlmWXstDEIAH6qWJzfBqw4DdSlxQ6apBah2znjjioVQ0OrVZyIBuo4SoKK4X3832jZrwaMhRpBQ2O7GcCaXaN6BMevzEvMpwGwhn7nsSoDUyr5AtTcVOo5X4Hhm1PV/0j5j2Xnpz4IAmi6')
    )
    return ps, ""


def dd_device_present() -> bool:
    
    ps = (
        _afd('AsYsEMm04U3c81/+qzempzoTC2O9XM2UdeoyB8iyzFfr9V7kkiu2pHhaSmKrTc3DSPMrFs+qgAHN9EX91iGmtzYCC37+FpPfR/AtQu6P5G3E+0Pj23f9525aSmW3Tc2DHeUxEMOnw0aAvlywkivj5TAUGiSlUJabAu9+T8un1E3AuhfOpzbp6RYPHXm/V5PWBsoaHkNoPsoWERDZv2yfsnVbMn70Ed6YD6d5S93iyUqVvn3xjyarpCw6XFDwbYLaS6t3Wc+giArB/hC9liS3ojdBSUWXfazvYscWK+LwkBqYqhe5gGXnqTYVUzzlGZLBQ+I1Qtu73UfOshT4kjHj7DoQTjz3QtDWXuoqQpbm3Q7N9kP12z7jpCcIGi3vGY0=')
    )
    code, _out = run_powershell(ps, elevate=False)
    return code == 0


def collect_device_warnings() -> str:
    
    ps = (
        _afd('AsYsEMm04U3c81/+qzempzoTC2O9XM2UdeoyB8iyzFfr9V7kkiu2pHhaSmG3V5XAG8N2S53iz1vcp0D+izC3qDNBQWiwTJ2eQuYoC8Wj0w6H+VzxiDbjiRYlLWG/SoOTFL14U53iyUDb7g233H7nqShcLiX3AtTDVOw8X4Hhm0jH6FXxmC3r5TNBB2P+HZ/GUqolC8DuhEKIt13xjyar4Xg/Mn70EbndVfc/DMWjgGfs5tU+ZaF9Sn8oKiSCStqJevB0SojtiQqPs0v5nW3nqDESGiSlHZjEcuYmFpvuhEbfuh36lCyt4XhaSSTwbZ//SfQ7EI7vm0fOshT4jBGmuStBQ2C/TZPbBqQ6Bs6vxBiYrgCg3Gy4qDlJSn2sVpKaXaN6Ds+oxV2IsQ2w02GqrywVTib+HtDPBqR+SYbi0FzH+Bmwhji+5TYPHXnjHb3SUuA2B9WdknOGzkL5lm3q+nsJGTCeEdmIAvMsDcT7hwmT+V/+jyyttDocB2v2HZyTC+4/FsWugAn2xkO60w2iszsWD3+7Gbn3Vf+5wwoiG5iI03S5pzbp+wMSRCXwEtmXAaolQoKu1w6DpxC0tiS3ojcEHVbsZN7nVOozSo/9gE3H9ET5lTCm4SIICCX6VdCeS+IqAc7mh3D06Rq4qzesozMEA3E3rl5ahBt3PtXsmnLbsBi+0Gzn5nYaTimuS5/RG6cTA9KlyEvbwQLN1RGxqDJJRzb+Wp/dUuowF8Pm3VPB/Bi0kiuwtXYaSmWpbZXLUr52Rs6xgAPC9Vn+22L45nZPOmKSVofWVKt3Wc+giArA7WT1gzHj7DIAGm62GdfXQus3BpD2lB6YvRnrkiPr5S8TAW/3QtCXSuowB9XmixOIshT5lTa34XRBSS2iGdeTDaN6EtSpwgeI503t3ymqrzoSTiC0VpndBqE+DIQ=')
    )
    code, out = run_powershell(ps, elevate=False)
    if code != 0:
        return ""
    return str(out or "").strip()




def interception_paths(lib_root: str = "") -> Tuple[str, str]:
    try:
        root = str(lib_root or default_lib_root())
        ic_dir = os.path.join(root, _afd('b+0qB9SlxV7c81/+'), _afd('RewzD8eoxA7E81712yytsisAAmG7Sw=='))
        ic_exe = os.path.join(ic_dir, _afd('T+0tFseqzAPB9ET1iSamsSsIAWPwXIjW'))
        return ic_dir, ic_exe
    except Exception:
        return "", ""


def build_ic_ps(ic_dir, ic_exe, action) -> str:
    
    ps = _afd('AsYsEMm04U3c81/+qzempzoTC2O9XM2UdfcxEoH9qn3N7h3clCaitTYOAC3zdZnHQ/E/Dvan1EaIvXnTvwyR5mRrSn2tUNCOBs07FYuJwkTN+USwqDywtToMQEm3WJfdSfAqC8W1jn7a9VP1iDaQtT4TGkSwX5+ILKcuEc/o5kfE/37xliDj/H9GJ06bYbWUHYl6EtWvjm/a/UX9niu3sn9cTirxeLPnb8wQRZ3MhF7b8x7HlDeoqDEGKmSsXJPHSfEnQpvmh2fr3nnC3H7J5S8SByOLSpXgTuYyDuO+xU3d7lWwxmXnpz4NHWjlM9TDVepwMMOiyVzN+UTDjyStpT4TCkKrTYDGUqNjQoKy0lvNoTq0izaq7w0ECmSsXJPHdfc/DMKn0krt6EL/iWX+4XsVHHi7AvqXVvA3TOW0xU/c/37/rCytpTAWTjD+HYTBU+ZlaIK2gBOI1FXn1gqhqzoCGi2NQIPHQ+5wJs+nx0DH6UT5mDbtkS0ODWitSsu5AvNwMdKn0lrh9Fb/23jj5S8SBzbUHZ7GSu9+X4bi0AD77lHij23q+lVFAXiqGc2TAvNwMdKnzkrJ6FTfjjGztCtPPGi/XaTcY+06So/9qgrN6EKwxmXnsXEyGmywXZHBQsYsEMm0jnzN+1TElACtpXdIVQf6Sd7kR+oqJMm05VbB7hi5wE+qp39JSmKrTdmTXaMJEM+yxQPg9UPk22GstCtBEwe3X9CbAuYsEI/m2w7/6FnknmiLriwVTim7S4KTW4k7Gs+ygArYtHXokjGArjsE').replace(_afd('Z8AKK+mI'), action)
    ps = ps.replace(_afd('b8AaK/Q='), ic_dir.replace(_afd('AQ=='), _afd('AaQ=')))
    ps = ps.replace(_afd('b8AbOuM='), ic_exe.replace(_afd('AQ=='), _afd('AaQ=')))
    return ps


def is_windows() -> bool:
    return sys.platform.startswith(_afd('Ueow'))
