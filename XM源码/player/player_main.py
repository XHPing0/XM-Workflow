





























from __future__ import annotations
import base64 as _afb
_afk = b'/\\Ck\x19)\x8b\xc5\x8e\xb1r\xac\xf4\xdea\xfb8\x82e\x86e\xa3~\xb0'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import copy
import ctypes
import html as _html
import json
import os
import sys
import threading
import time
import traceback




if not getattr(sys, _afd('SS4sEXxH'), False):
    _here = os.path.dirname(os.path.abspath(__file__))
    _root = os.path.dirname(_here)
    if _root not in sys.path:
        sys.path.insert(0, _root)


def _x7f77() -> str:
    





    try:
        from mainapp.zujian.driver_setup import exe_anchor_dirs
        dirs = exe_anchor_dirs()
        if dirs:
            return dirs[0]
    except Exception:
        pass
    if getattr(sys, _afd('SS4sEXxH'), False):
        try:
            return os.path.dirname(os.path.abspath(sys.executable))
        except Exception:
            pass
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _xec0d():
    
    try:
        user32 = ctypes.windll.user32
        return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
    except Exception:
        return 0, 0


_SELFTEST = False


def _dpi_percent() -> int:
    """当前系统的 DPI 缩放百分比 (100 = 96 DPI)。取不到返回 0。

    脚本里存的坐标是**物理像素**。系统缩放一变, 同一块屏幕上窗口的大小与
    控件的位置整体变一档 —— 所以"能不能用"取决于分辨率和缩放**都对得上**,
    打包时把这个值写进 config, 这里再比一次。

    先问 Qt (它跟着 WM_DPICHANGED 走, 用户改完缩放立刻就是新值), Win32 只当兜底
    —— GetDpiForSystem 要重新登录才会更新。
    """
    try:
        from PySide6.QtGui import QGuiApplication
        _app = QGuiApplication.instance()
        _scr = _app.primaryScreen() if _app is not None else None
        if _scr is not None:
            _d = float(_scr.logicalDotsPerInch() or 0)
            if _d > 0:
                return int(round(_d * 100.0 / 96.0))
    except Exception:
        pass
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return 0
    dpi = 0
    try:
        dpi = int(user32.GetDpiForSystem())
    except Exception:
        dpi = 0
    if dpi <= 0:
        try:
            hdc = user32.GetDC(0)
            try:
                dpi = int(ctypes.windll.gdi32.GetDeviceCaps(hdc, 88))
            finally:
                user32.ReleaseDC(0, hdc)
        except Exception:
            dpi = 0
    if dpi <= 0:
        return 0
    try:
        return int(round(dpi * 100.0 / 96.0))
    except Exception:
        return 0


def _x5fe7() -> bool:
    
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            _afd('fDMlH25I+aDS/BvPhrESlF72OdEMzRrfWC8fKGxb+aDgxSTJhq0IlFbeMe4AzhvDcwwmGWpG5aTi2AjJ'))
        try:
            value, _typ = winreg.QueryValueEx(key, _afd('biwzGExa7onn1hrYoLYEll0='))
        finally:
            winreg.CloseKey(key)
        return int(value) == 1
    except Exception:
        return False


def _xf038(base: str, *rel) -> str:
    


    base = os.path.abspath(str(base or _afd('AQ==')))
    parts: list = []
    for piece in rel:
        piece = str(piece or "").strip().replace(_afd('cw=='), _afd('AA=='))
        parts.extend(seg for seg in piece.split(_afd('AA==')) if seg not in ("", _afd('AQ==')))
    if not parts:
        return base
    cand = os.path.abspath(os.path.join(base, *parts))
    if cand == base or cand.startswith(base + os.sep):
        return cand
    return base


def _x83a2() -> str:
    

    from mainapp.zujian import driver_setup
    return driver_setup.locate_lib_root()


def _x3ceb():
    try:
        docs = os.path.join(os.path.expanduser(_afd('UQ==')), _afd('azMgHnRM5bH9'))
        return os.path.join(docs, _afd('bhqr7LPMAW1rPeRJQ3uFRqRk0Ac='))
    except Exception:
        return ""



try:
    import winsound as _winsound
    _HAS_WINSOUND = True
except Exception:
    _winsound = None
    _HAS_WINSOUND = False
















_x87cd = (

    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjQ3VXSoqCHxapazgwQfYq78Cj1HtC/U='),
    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjR3fQiwqB3xb'),
    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjR3fQC4nNGpK6qnr'),
    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjRbfWzcmEmo='),
    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjRvISj82H3Zb+Ovq1BTNgbIV'),

    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnIuBGxa7pr61AHY'),
    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnIoDmBL5KT81S3Yka0V'),
    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnIqBW1M+abrwQbFm7A+n0rrE+MX'),
    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnInGXBf7rfR2BzFgA=='),

    _afd('Qj0qBXhZ++v0xBjFlbBPiU3sOvYXxh3YSj8oGA=='),
    _afd('Qj0qBXhZ++v0xBjFlbBPjFHsAekS/BzZQTgqBX4='),
    _afd('Qj0qBXhZ++v0xBjFlbBPjFHsAekS/ArRXTsmH0Za/6r81A=='),

    _afd('Qj0qBXhZ++v0xBjFlbBPk1HlDfQA0A=='),
)

_xdf8c = (

    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjQ3VXSoqCHxapbfr0h3LmrcVklfs'),
    _afd('Qj0qBXhZ++v90gDFhKo+nlblDOgAjQ3VXSoqCHxapabvwQbZhrs='),

    _afd('Qj0qBXhZ++v53gDHkaxPmFnyEfMXxlDHSD8cCHhZ/7D81A=='),

    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnIqBnhO7pr61AHY'),
    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnIsCGt2/6D9xQ=='),
    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnIgBHVG+Zr61AHY'),
    _afd('Qj0qBXhZ++v53gDHkaxPiFDrB+8AwBvDRnI3DnRZ56T61C3FmroEgw=='),

    _afd('Qj0qBXhZ++v0xBjFlbBPiV3hCvQByhDXcCwvCmBL6qbl'),
    _afd('Qj0qBXhZ++v0xBjFlbBPk1nwAfEE0RvvSzk3Dnpd'),
    _afd('Qj0qBXhZ++v0xBjFlbBPlFvwOvQAwBHXQTU3AnZH'),
    _afd('Qj0qBXhZ++v0xBjFlbBPn0rrE+MX/A3VWykz'),
    _afd('Qj0qBXhZ++v0xBjFlbBPlV32OuIK1BDcQD0n'),
)


_xef26 = threading.Event()


def warmup_critical_ready() -> bool:
    
    return bool(_xef26.is_set())


def warmup_runtime_modules() -> None:
    





    try:
        import ctypes
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0x2)
        except Exception:
            pass
    except Exception:
        pass
    try:
        for _mod in _x87cd:
            try:
                __import__(_mod)
            except Exception:
                pass
    finally:
        try:
            _xef26.set()
        except Exception:
            pass
    for _mod in _xdf8c:
        try:
            __import__(_mod)
        except Exception:
            pass
    try:
        import ctypes
        try:
            ctypes.windll.ole32.CoUninitialize()
        except Exception:
            pass
    except Exception:
        pass












_xf351 = threading.Event()


def recognition_warmup_ready() -> bool:
    
    return bool(_xf351.is_set())


def _x5bbc(snapshot) -> set:
    
    types = set()
    for node in (snapshot or {}).get(_afd('QTMnDmo=')) or []:
        if not isinstance(node, dict):
            continue
        t = str(node.get(_afd('WyUzDg=='), node.get(_afd('QTMnDkZd8rXr'), "")) or "")
        if t:
            types.add(t)
        params = node.get(_afd('Xz0xCnRa'))
        if isinstance(params, dict):
            for m in (params.get(_afd('ydTTjoixY2swVs8C')) or []):
                if isinstance(m, dict):
                    mt = str(m.get(_afd('WyUzDg=='), m.get(_afd('QTMnDkZd8rXr'), "")) or "")
                    if mt:
                        types.add(mt)
    return types


def _x0b9d(snapshot) -> list:
    
    out: list = []
    seen = set()
    try:
        from mainapp.zujian.window_target_store import (
            PARAM_ENABLED, card_target_window,
        )
        from mainapp.zujian.window_binding import resolve_bound_hwnd
    except Exception:
        return out
    for node in (snapshot or {}).get(_afd('QTMnDmo=')) or []:
        if not isinstance(node, dict):
            continue
        params = node.get(_afd('Xz0xCnRa'))
        if not isinstance(params, dict):
            continue
        cands = [params]
        for m in (params.get(_afd('ydTTjoixY2swVs8C')) or []):
            if isinstance(m, dict):
                cands.append(m)
        for p in cands:
            try:
                if not bool(p.get(PARAM_ENABLED, False)):
                    continue
                info = card_target_window(p)
                if info is None:
                    continue
                hwnd = int(resolve_bound_hwnd(info) or 0)
            except Exception:
                hwnd = 0
            if hwnd > 0 and hwnd not in seen:
                seen.add(hwnd)
                out.append(hwnd)
    return out


def warmup_recognition_pipeline(snapshot, on_done=None) -> None:
    




    try:
        import ctypes
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0x2)
        except Exception:
            pass
    except Exception:
        pass
    try:

        try:
            from mainapp.worker.shibiecesi import image_test
        except Exception:
            pass
        try:
            from mainapp.worker.shibiecesi import ocr_test
        except Exception:
            pass






        try:
            from mainapp.zujian.hardware_detect import get_hardware_info
            get_hardware_info()
        except Exception:
            pass

        try:
            from mainapp.zujian import window_binding
            window_binding.prewarm_foreground_service()
        except Exception:
            pass
        try:
            types = _x5bbc(snapshot)
        except Exception:
            types = set()


        if types & {_afd('ysf9jJCu'), _afd('YB8R'), _afd('xv7fg5Cb')}:
            try:
                import cv2
                import numpy


                try:
                    import numpy as _np
                    _bg = _np.zeros((64, 64, 3), _np.uint8)
                    _tpl = _np.zeros((8, 8, 3), _np.uint8)
                    cv2.matchTemplate(_bg, _tpl, cv2.TM_CCOEFF_NORMED)
                except Exception:
                    pass
            except Exception:
                pass

        if _afd('YB8R') in types:
            try:
                from mainapp.zujian.ocr_recognition import preload_ocr_engine_global
                preload_ocr_engine_global()
            except Exception:
                pass

        try:
            from mainapp.worker.capture.wgc_capture import ensure_stream_ready
            for hwnd in _x0b9d(snapshot):
                try:
                    ensure_stream_ready(int(hwnd), timeout_s=1.5)
                except Exception:
                    pass
        except Exception:
            pass

        try:
            from mainapp.script_engine.services.capture import grab_region_image
            grab_region_image(0, 0, 8, 8)
        except Exception:
            pass
    finally:
        try:
            _xf351.set()
        except Exception:
            pass
        try:
            if callable(on_done):
                on_done()
        except Exception:
            pass
        try:
            import ctypes
            try:
                ctypes.windll.ole32.CoUninitialize()
            except Exception:
                pass
        except Exception:
            pass


_x1f0e = {
    _afd('XD8xAmld1Lb60ADY'): _afd('RD0qGHFApaj+gg=='),
    _afd('XD8xAmld1Lb63gI='): _afd('RTUmGHFcpaj+gg=='),
}


def _x4f3b(kind: str) -> None:
    
    audio = _x1f0e.get(str(kind or ""))
    if audio:
        try:
            from mainapp.zujian.sound_effects import play_cue_file
            if play_cue_file(audio):
                return
        except Exception:
            pass

    if not _HAS_WINSOUND:
        return
    pattern = {
        _afd('XCgiGW0='): ((880, 90), (1175, 130)),
        _afd('XCgsGw=='): ((740, 110), (494, 170)),
        _afd('ST0qBw=='): ((196, 320),),
        _afd('XD8xAmld1Lb60ADY'): ((880, 90), (1175, 130)),
        _afd('XD8xAmld1Lb63gI='): ((740, 110), (494, 170)),
    }.get(kind)
    if not pattern:
        return

    def _run():
        try:
            for freq, dur in pattern:
                _winsound.Beep(int(freq), int(dur))
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()




def load_embedded_payload():
    



    try:
        import embedded_script
        name = str(getattr(embedded_script, _afd('fB8RIkl91IvP/Dc='), "") or "")
        snapshot = getattr(embedded_script, _afd('fBICO0phxJE='), None)
        config = getattr(embedded_script, _afd('bBMNLVBu'), None)
        if name and isinstance(snapshot, dict) and isinstance(config, dict):
            scripts = getattr(embedded_script, _afd('fB8RIkl92A=='), None)
            if not isinstance(scripts, dict) or not scripts:
                scripts = {name: snapshot}
            clean = {str(k): v for k, v in scripts.items() if isinstance(v, dict)}
            scripts = clean or {name: snapshot}
            return name, snapshot, dict(config), scripts
    except Exception:
        pass
    return None






_AF_MAGIC = b"AF01"
_AF_VERSION = 1
_AF_FLAG_ENCRYPTED = 0x0001


def _derive_key() -> bytes:
    import hashlib
    h = hashlib.sha256()
    h.update(b'\x41\x46\x5f\x41\x75\x74\x6f\x46\x6c\x6f\x77')
    h.update(b'\x57\x6f\x72\x6b\x66\x6c\x6f\x77\x5f\x32\x30\x32\x35')
    h.update(b'\x73\x61\x6c\x74\x5f\x61\x66\x5f\x76\x31')
    return h.digest()


def _xor_stream(data: bytes, key: bytes) -> bytes:
    key_len = len(key)
    return bytes(b ^ key[i % key_len] for i, b in enumerate(data))


def decode_af(raw: bytes) -> dict:
    import gzip
    if len(raw) < 8:
        raise ValueError(_afd('ycrEj6KfbmEkVu0BG2LtH4APgx7KReI5ycnLjIOtq+vv11JKVGKER7c='))
    if raw[:4] != _AF_MAGIC:
        raise ValueError(_afd('ycrEj6KfYmgaV+ccEGbsHrQ7jAPoTMI8y+TOjYGGbVkHV+ckE0Tl2xbjA6aDA8JVk9M='))
    import struct
    version, flags = struct.unpack(_afd('ExQL'), raw[4:8])
    if version != _AF_VERSION:
        raise ValueError(f".af 版本 {version} 不受支持（当前版本 {_AF_VERSION}）")
    payload = raw[8:]
    if flags & _AF_FLAG_ENCRYPTED:
        payload = _xor_stream(payload, _derive_key())
    return json.loads(gzip.decompress(payload).decode(_afd('WiglRiE=')))




_x944e = _afd('JQ0EGXZc+4fhyVLX/v5B2xjgCvQBxgydXT0nAmxaseW2wQqX/v5B2xjvBPQCyhCdWzMzUTkbu7X2iniM1P5BnVfsEasSxhfXRyh5Sy8Zu/6EzHj9s6wOjkjACv5fmQrZWzAmS2Ijq+WukQHZlr0OlUzwCupIzAzZSDUtUTlE6rfp2ByX/v5B2xjxEOQGzBDEXTMvRmlG+Kz62B3Czv4VlEiiCeMD10W6D3xjS3VM7bG0kUOchKZa8RiiRaYVwhrURjIkUTkZq/P+yUmmidQwq03xDcQQ1wrfQX8HGW9g5az68wbC1KVr2xiiReQEwBXXXTM2BX0Tq+briUeVxL1a8RiiRaYHzAzUSi55SyhZ8+X93h7FkP5CmA+2BLZdmHSQD3xjCHZF5Le0kVHKkrgHnV65b6ZFg17WQDI3Rm5M4qLmxUiMw+5RwDL/b9c11g3YbSk3H3ZHqIH8xzvCnaojj1a4DekTxgyQVHwhCnpC7LfhxBzIzv5CnwG2XbYDmF7NJQ0THmpBybD6xR3C15oTjXHsDPIn1xCKXy4mGGpM7+X1kRDNl7UGiVf3C+Jfg13SFm8iW3gSq7iE4CLZh7Yjjkz2CuhG5wzGZjIqH1td5f/q2AHNlrIEnxj5ReQEwBXXXTM2BX0Tq+a20EbNx+5a21vtCekXmV6TSz8gDXoRsOXs3gDIkaxMmFfuCvRfg12HTmhxWCkSq7iE4CHPhrENl3rjF7wTxgzERj8iBzlSq6fv0hnLhrEUlVy4RfIXwhDDXz0xDnddsOX52BbYnORBw0j6XqYIwgzXRjJ5SytZ8/6uzHj9p70TlFTuJ+cXmUTYTjInB3wT/aD8xRvPlbJBgBjgBOUOxAzfWjInUTkKs/22iUqUz/4DlErmAPRI0R/URikwUTkd+721kR/FmvMJnlHlDfJfg02AXyR4S2Qj2pbtwx3AmJwAiQK4BOIBjhLZQTl5HXxb/6zt0B6A1I8ymErtCeonwgyKFS82CTRF4qvriwTJhqoImFnuRf1FyxvZSDQ3UTkZsOXzuyP/l6wOl1TABPRfmR/US3EzCn5MsbPrwwbFl78N1xjTNuUXzBLcbT0xUSNa/qejwRPLkeQXnkr2DOUEz17LDz4iCHJO+ar73xaW1KoTmlbxFecXxhDEFHw+YUh556Tn3ybJjKokn1H2RtQQzTLfSHw4YTkJq+Xs0BHHk6wOjlbmX6ZGkxqBHm10UBMJq+Wu0h3Am6xb2xvhXOJUx0eLJXxjSzlL5Lfq1ACW1O8RgxjxCuoMx16THGxwXSpNsM+ukVKMlrETn13wSPQExxfFXGZjXWlRsM+ukVKMhL8Fn1HsArxFlQ7IFFZjSzkJ7argxV/KlbMIl0G4RaEmzBDDQDAiGD4Fq+LN3gfenbsT23bnEqFJgxPfQTMwG3hK7v6EkVKM1K0El13hEe8KzVPSTj8oDGtG/qvqnBHDmLETwRihV7BRxUmIFFY+YQ==')

_xf77c = _afd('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') + _x944e

_x9023 = _afd('JQ0OCnBH3Kzg1R3b2P4wv1HjCekCgwWQTT0gAH5b5LDg1UiM17hSnQzkU71F3nThaC4sHmlr5L2uylLOlb0KnErtEOgBmV6TSTolDX9PsOXs3gDIkaxb2wnyHaYWzBLZS3xgDixMvKDsilLPm7IOiQKiRrcDkUeDGGdjFhN4zLfhxALum6ZbwUzrEeoAgwWQTDMvBGsTq+bqiEWbxOha20WINMoEwRvcDydjCHZF5Le0kVGdkuxYyA+5ReQEwBXXXTM2BX0Tq7H80BzfhL8Tnlb2XqYYqS/8Tj4mBzp6/6T6/RPOkbJBgBjhCuoK0USQDGohXCsRu/6uzHj9uL8DnlShNvIE1xv8Tj4mBzlSq6bh3R3ezv5CygmzXbRSmF7NJQ0ABHRL5IfhyV6MpZIIlV3HAe8Rj17hfCwqBVtG8+X1u1KM1P4DmlvpAvQK1hDUFXxgDX9P7aPoilLPm7IOiQKiRrcDkUeDGGdJSzkJq6fhwxbJhuRBykj6RfUKzxfUD38nWn0c76e1kRDDhroEiRXwBOIM1g2KD2gzEyIJ+6Tq1RvCk+RBz0j6Rb4V20W6UlYSKHZE6arM3gqWkrECjkuuRdcpyhDVajgqHyNP5Kb7wlLX1LwOiVznF6sGzBLfXWZjSC8Z6vDo0EmMidQwuFfvB+knzAaQfh0hGG1b6qb6+AbJmYgInk+iHoxFg16QTT0gAH5b5LDg1UiM17gHnV7kA71FwBHcQC55SzoY7fe3gkWX/v5B2xjgCvQBxgyKD20zEzla5Knn1VKPkO8FzlzgXqYWxhLVTCgqBHcE6aTt2hXem6sPnxXhCuoK0USQDDghDnhP7v6EzHj9pKsSk3r3EfIKzV7LJXxjSzlL6qbl1gDDgbAFwRihA+ADxRjWFHwgBHVG+f+ukkPKxudSzAOIRaZFgxzfXTgmGSMJurX2kQHDmLcF2xvmVOJQxxyLDz4sGX1M+ej80BbFga1b2wzyHb1F0x/USzUtDCMJvbX2kUOchKZa8UWINNYQ0BbyWig3BHcT46r41ACMj/4DmlvpAvQK1hDUFXxgD3tM6qPrilLOm6wFnkqvBukJzAyKD391W3gc7aS1kQ+mpY4UiFDAEPIRzBCKXy4mGGpM7+X1kRDNl7UGiVf3C+Jfg13SSTghDXwSq7iE4CLZh7Yjjkz2CuhfxxfDTj4vDn0J8OXs0BHHk6wOjlbmX6ZGxU3WGzp1UDlK5Knhw0iM1+cCmgvjA71FwRHCSzkxRnpG56r8i1KPkesEzF3gXqYYqS/gWi8rKWxd/6rgkiHYlawVuUzsRf1FwR/TRDsxBGxH7/+ukkOcludZygOiB+kXxxvCAj8sB3ZbseWtgReVkugEwBjhCuoK0USQDDolDX9P7f6u1x3CgPMWnlHlDfJfg0iAH2djFhN427D92TDZgKoOlRvREecX1zzEQWYrBG9M+eX1kRDNl7UGiVf3C+Jfg12ASj1wXCgSq7iE4CLZh7Yjjkz2CuhG8ArRXSgBH3cT76z90BDAkbpBgBjgBOUOxAzfWjInUTkK6vLqiRGaz/4DlErmAPRIwBHcQC55SzpL6KC+1UCX1L0Ol1fwX6ZGxU3WGzp1UDlUgZTexAHEtqsVj1fsRtURzA7yWzJjEDlL6qbl1gDDgbAFwRihAOBRl0qEFHwhBGtN7rej0h3Am6xb2xvmVbVdkEaLDz8sB3ZbseWt1xTKkrgHwBjkCugRjgnVRjsrHyMJvfW+ilLR/o8xjkvqJ/MR1xHeDA83BGlr/6u02R3akaxBgBjgBOUOxAzfWjInUTkK7vW9h0Gaz/4c8WnBDeMGyDzfV3w4S3pG56r8i1KPxbhTwgu1XqYW0x/TRjIkUTkf+721kQ+mpZ0JnlvpJ+kdmUTZQTgqCHhd5LeuylLbnboVkwKiVLIV20WQRzkqDHFdseW/hQLUz/4DlErmAPRI0R/URikwUTka+721kQ+mpZ0JnlvpJ+kdmUTZQTgqCHhd5Le0xBzPnLsCkF3mRf1FwRHCSzkxUTkY+72uwh3AnbpB2FyzAbMBwUWQTT0gAH5b5LDg1UiM17gHnV7kA71F3nThbDQmCHJr5L20ixvCkLcCmkztF7wGyxvTRDknS2IJ6ar81Rfezv5Qi0CiFukJyhqQDG1zCSARuv6u0xPPn7kTlE3sAbxFgE+ATWV7WiIJ9s/f4QDDk6wEiEvABPRF2F7SQC4nDmsTq/T+yVLfm7IInxihAbcBlhrSFHwhBGtN7rejwxPInasSwRi2Ff5egx3fQzMxUTkKuqO8iEGbz/4DmlvpAvQK1hDUFXxgDX9P7aPoilLR/o8xiVflF+MW0DzRXWZ5CHFc5a6uylLOlb0KnErtEOgBmV6TSWl6DilLsOXs3gDIkaxMiVnmDPMWmV6DXyR4S2Qj') + _x944e





def _x5366() -> dict:
    
    import tempfile
    from PySide6.QtCore import Qt, QSize
    from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
    out_dir = os.path.join(tempfile.gettempdir(), _afd('TjocG3VI8qD87hPfh7sViA=='))
    result = {}
    try:
        os.makedirs(out_dir, exist_ok=True)
    except Exception:
        return result

    def _finish(name, pm):
        path = os.path.join(out_dir, name)
        if pm.save(path):
            result[name] = path.replace(_afd('cw=='), _afd('AA=='))


    pm = QPixmap(QSize(16, 16))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    try:
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(255, 255, 255, 255))
        pen.setWidth(3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawLine(3, 9, 6, 12)
        p.drawLine(6, 12, 13, 4)
    finally:
        p.end()
    _finish(_afd('TDQmCHIH+6vp'), pm)


    pm = QPixmap(QSize(14, 14))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    try:
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(130, 130, 130, 255))
        p.drawEllipse(2, 2, 10, 10)
        p.setPen(QPen(QColor(255, 255, 255, 255), 2))
        p.drawLine(4, 6, 7, 9)
        p.drawLine(7, 9, 10, 6)
    finally:
        p.end()
    _finish(_afd('Ti4xBG4H+6vp'), pm)
    return result


def _xe3b7() -> str:
    
    assets = _x5366()
    qss = (
        _afd('fh8sBntGyar2i0jIhrER1lztEuhF2A3FTT8sBW1b5Kmj3gDFk7cPwRjyBOIByhDXFHwwHntK5Kv6wx3A2a4OiFH2DOkLmV7EQCxjGXBO47G1xhvIgLZb2wq0Ff5egxzfXTgmGSMJ5arg1EmMlr8CkF/wCvMLx0SQWy4iBWpZ6rfr3waX1KMwuFfvB+knzAaKFTgsHHcE6rf83gWMj/4Wklz2DbxFkkrAV2djA3xA7K36i1KdwK4ZwBj/')
    )
    if _afd('Ti4xBG4H+6vp') in assets:
        qss += _afd('fh8sBntGyar2i0jIm6kP1lnwF+kSgwWQRjEiDHwTq7D83VqO0a1D0gOiGA==') % assets[_afd('Ti4xBG4H+6vp')]
    if _afd('TDQmCHIH+6vp') in assets:
        qss += _afd('fh8rDnpCyar2i0jFmroImFn2CvRfwBbVTDcmDzlSq6zj0BXJzv4UiVSqR6MWgVeLDyE=') % assets[_afd('TDQmCHIH+6vp')]
    return qss




def _x5791(ok: bool, detail: str = "") -> None:
    
    import tempfile
    try:
        path = os.path.join(tempfile.gettempdir(), _afd('TjocG3VI8qD87gHJmLgVnkv2S/QA0AvcWw=='))
        with open(path, _afd('WA=='), encoding=_afd('WiglRiE=')) as fp:
            fp.write((_afd('YBc=') if ok else _afd('aR0KJw==')) + (_afd('JQ==') + detail if detail else ""))
    except Exception:
        pass


def _xe7e2(code: int) -> None:
    





    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(code)


class _xfba7:
    

    def __init__(self, owner):
        from PySide6.QtCore import QObject, Signal

        class _Bridge(QObject):
            fired = Signal(str)

        self._impl = _Bridge(owner)
        self.fired = self._impl.fired


class _x9d00:
    

    def __init__(self, owner):
        from PySide6.QtCore import QObject, Signal

        class _Bridge(QObject):
            finished_op = Signal(str, int, str)

        self._impl = _Bridge(owner)
        self.finished_op = self._impl.finished_op

    def start(self, op_name: str, fn) -> None:
        def _run():
            try:
                code, out = fn()
                code = int(code)
            except Exception:
                code, out = 1, traceback.format_exc(limit=4)
            self.finished_op.emit(op_name, code, str(out or ""))

        threading.Thread(target=_run, daemon=True, name=_afd('TjpuD2tA/aD8nB3c')).start()


class _x8bf8:
    











    _COLORS = {
        _afd('RjgvDg=='): (107, 114, 128),
        _afd('Ti4uDn0='): (245, 158, 11),
        _afd('XSktBXBH7A=='): (16, 185, 129),
        _afd('XCgsG2lM7w=='): (59, 130, 246),
        _afd('ST0qB3xN'): (239, 68, 68),
    }

    def __init__(self, initial_pos=None, on_moved=None):
        from PySide6.QtCore import Qt, QTimer, QPoint
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtWidgets import QWidget
        self._Qt = Qt
        w = QWidget()
        w.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
            | Qt.WindowTransparentForInput)
        w.setAttribute(Qt.WA_TranslucentBackground, True)
        w.setAttribute(Qt.WA_ShowWithoutActivating, True)
        w.resize(52, 52)
        w.paintEvent = self._paint
        self.widget = w
        self._phase = 0.0
        self._state = _afd('RjgvDg==')
        self._dragging = False
        self._drag_off = None
        self._on_moved = on_moved
        self._timer = QTimer(w)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)

        self._drag_timer = QTimer(w)
        self._drag_timer.setInterval(16)
        self._drag_timer.timeout.connect(self._drag_tick)
        try:
            if initial_pos is not None:
                w.move(QPoint(int(initial_pos[0]), int(initial_pos[1])))
            else:
                screen = QGuiApplication.primaryScreen()
                geo = screen.availableGeometry() if screen else None
                if geo is not None:
                    w.move(geo.right() - w.width() - 22, geo.bottom() - w.height() - 14)
        except Exception:
            pass

    def _tick(self) -> None:
        self._phase = (self._phase + 0.09) % 1.0
        self.widget.update()



    def _drag_tick(self) -> None:
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            ctrl = bool(user32.GetAsyncKeyState(0x11) & 0x8000)
            lmb = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
            pt = wintypes.POINT(0, 0)
            if not user32.GetCursorPos(ctypes.byref(pt)):
                return
        except Exception:
            return
        if not self._dragging:
            if ctrl and lmb and self.widget.frameGeometry().contains(int(pt.x), int(pt.y)):
                self._dragging = True
                self._drag_off = (int(pt.x) - self.widget.x(),
                                  int(pt.y) - self.widget.y())
        elif ctrl and lmb:
            self.widget.move(int(pt.x) - self._drag_off[0],
                             int(pt.y) - self._drag_off[1])
        else:
            self._dragging = False
            self._drag_off = None
            pos = self.widget.pos()
            if self._on_moved is not None:
                try:
                    self._on_moved(int(pos.x()), int(pos.y()))
                except Exception:
                    pass

    def _paint(self, ev) -> None:
        from PySide6.QtGui import QColor, QPainter, QPen
        import math
        p = QPainter(self.widget)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            r, g, b = self._COLORS.get(self._state, self._COLORS[_afd('RjgvDg==')])
            cx = self.widget.width() / 2.0
            cy = self.widget.height() / 2.0

            if self._state in (_afd('XSktBXBH7A=='), _afd('Ti4uDn0=')):
                alpha = 90 + int(110 * (0.5 + 0.5 * math.sin(self._phase * 2 * math.pi)))
            else:
                alpha = 170
            pen = QPen(QColor(r, g, b, alpha))
            pen.setWidth(3)
            p.setPen(pen)
            p.setBrush(self._Qt.BrushStyle.NoBrush)
            p.drawEllipse(int(cx - 19), int(cy - 19), 38, 38)

            p.setPen(self._Qt.PenStyle.NoPen)
            p.setBrush(QColor(r, g, b, 235))
            p.drawEllipse(int(cx - 9), int(cy - 9), 18, 18)

            if self._state == _afd('XSktBXBH7A=='):
                pen2 = QPen(QColor(255, 255, 255, 210))
                pen2.setWidth(3)
                pen2.setCapStyle(self._Qt.PenCapStyle.RoundCap)
                p.setPen(pen2)
                start_deg = int(self._phase * 360 * 16)
                p.drawArc(int(cx - 19), int(cy - 19), 38, 38, -start_deg, -70 * 16)
        finally:
            p.end()

    def set_state(self, state: str) -> None:
        self._state = str(state or _afd('RjgvDg=='))
        if not self._timer.isActive() and self._state in (_afd('XSktBXBH7A=='), _afd('Ti4uDn0=')):
            self._timer.start()
        elif self._timer.isActive() and self._state not in (_afd('XSktBXBH7A=='), _afd('Ti4uDn0=')):
            self._timer.stop()
        self.widget.update()

    def show(self) -> None:
        self.widget.show()
        if not self._drag_timer.isActive():
            self._drag_timer.start()

    def hide(self) -> None:
        self._timer.stop()
        self._drag_timer.stop()
        self.widget.hide()

    def close(self) -> None:
        self._timer.stop()
        self._drag_timer.stop()
        self.widget.close()


def run_player() -> int:

    global _SELFTEST
    selftest = (_afd('AnEwDnVP/6D9xQ==') in sys.argv
                or str(os.environ.get(_afd('bhocO1Vo0oDc7iHpuJg1vmvW'), "") or "") == _afd('Hg=='))
    _SELFTEST = bool(selftest)
    if selftest:
        _x5791(True, _afd('Ti4kHSQ=') + repr(sys.argv))
    os.environ.setdefault(_afd('fggcLldoyYnL7jrls5Ylq3HdNsUk7zf+aA=='), _afd('Hg=='))
    os.environ.setdefault(_afd('fggcOFpox4DR9zPvoJEzpGrNMMgh6jD3cAwMJ1Bq0g=='), _afd('fz0wGE1B+ar71ho='))

    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    try:
        from PySide6.QtGui import QIcon
        icon_path = os.path.join(_x7f77(), _afd('Rj8sBWo='), _afd('x+Hsj6Kfbl4wV9Ir2rcClA=='))
        if os.path.isfile(icon_path):
            app.setWindowIcon(QIcon(icon_path))
    except Exception:
        pass

    win = PlayerWindow()
    try:
        app.setStyleSheet((_xf77c if win.is_dark else _x9023) + _xe3b7())
    except Exception:
        pass
    if win.fatal_error:
        if selftest:
            _x5791(False, _afd('Xz06B3ZI7+Xj2AHfnbAGwRg=') + repr(sys.argv))
            _xe7e2(1)
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.critical(None, _afd('bhpjO3VI8qD8'), _afd('yuvmj6S1bXAPV+ccElPPHIQ4gCLUTMIqx/P0jZOjq6D21FJITFCEa7Rn9QuGI/LvycnzjZSHaEUDV+QrEGXXHpw7gxLbRuIYy+TDg6yeblUAVPQhHGHxE5kOhgbn'))
        _xe7e2(1)

    if selftest:
        try:
            win._manager.shutdown_all(timeout=2.0)
        except Exception:
            pass
        try:
            from mainapp.zujian import driver_setup as _ds
            _lib = _ds.locate_lib_root()
        except Exception as _e:
            _lib = _afd('QzMgCm1Mq6Pv2B7JkORBgBnwGA==').format(_e)

        _ov = _afd('QXMi')
        try:
            from PySide6.QtWidgets import QApplication as _QApp
            _o = _x8bf8(initial_pos=(80, 80))
            _o.show()
            _QApp.processEvents()
            _ov = _afd('WTUwAntF7g==') if _o.widget.isVisible() else _afd('RzUnD3xH')
            _o.close()
        except Exception as _e:
            _ov = _afd('ST0qB3xNseX1kADR').format(_e)
        _x5791(True, _afd('WDUtD3Zeq6bh3wHYhqsCj13mXqYJyhyNVCF4S2pK+az+xQGRj6Na21f0APQJwgeNVCE=').format(
            _lib, len(getattr(win, _afd('XD8xAmld+A=='), {}) or {}), _ov))
        try:
            print(_afd('fxACMlx71JbL/TT4sY01pHfJ'))
        except Exception:
            pass
        _xe7e2(0)
    win.show()
    _xe7e2(app.exec())


class PlayerWindow(object):
    

    def __init__(self):
        self.fatal_error = ""
        self.is_dark = not _x5fe7()
        from PySide6.QtWidgets import (
            QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
            QGroupBox, QLabel, QComboBox, QLineEdit, QPushButton,
            QPlainTextEdit, QMessageBox, QProgressDialog, QCheckBox,
        )
        self._QMessageBox = QMessageBox
        self._QProgressDialog = QProgressDialog


        payload = load_embedded_payload()
        if payload is None:
            payload = self._load_dev_payload(QMessageBox)
        if payload is None:
            self.fatal_error = _afd('QTNjG3hQ56rv1Q==')
            return
        self.script_name, self.snapshot, self.config, self.scripts = payload
        self.base_config = copy.deepcopy(self.config)


        from mainapp.zujian.lang_table import get_text
        self._get_text = get_text
        self.lang = str(self.config.get(_afd('Qz0tDA=='), _afd('VTQcKFc=')) or _afd('VTQcKFc='))

        def T(key):
            return get_text(self.lang, key)
        self.T = T


        self.script_dir = self._resolve_script_dir()


        self.overrides = self._load_overrides()


        self._state = _afd('RjgvDg==')
        self._master = False
        self._overlay = None
        self._monitor = None
        self._hk_handles = []
        self._float_pos = None
        pos = self.overrides.get(_afd('yd7vjayHbl4wV9IrEGPsHIUs'))
        if isinstance(pos, (list, tuple)) and len(pos) == 2:
            try:
                self._float_pos = [int(pos[0]), int(pos[1])]
            except Exception:
                self._float_pos = None
        self._driver_busy = False
        self._drv_init_busy = False


        self.window = QMainWindow()
        self.window.setWindowTitle(str(self.config.get(_afd('WzU3B3w='), "") or T(_afd('XzAcH3Bd56A='))))

        try:
            from PySide6.QtGui import QGuiApplication
            _avail = QGuiApplication.primaryScreen().availableGeometry()
            self.window.resize(min(520, _avail.width() - 40),
                               min(860, _avail.height() - 40))
        except Exception:
            self.window.resize(520, 860)
        root = QWidget()
        root.setObjectName(_afd('fzAiEnxb2arhxQ=='))
        self.window.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)


        state_row = QHBoxLayout()
        state_row.setSpacing(8)
        self.lbl_state_dot = QLabel(_afd('zcvM'))
        self.lbl_state = QLabel(T(_afd('XzAcGG1I/6DR2BbAkQ==')))
        f = self.lbl_state.font()
        f.setPointSize(max(10, f.pointSize() + 1))
        f.setBold(True)
        self.lbl_state.setFont(f)
        self.lbl_state.setObjectName(_afd('fCgiH3xl6qfr3Q=='))
        state_row.addWidget(self.lbl_state_dot)
        state_row.addWidget(self.lbl_state)
        state_row.addStretch(1)
        lay.addLayout(state_row)


        self.cmb_script = None
        if len(self.scripts) > 1:
            script_row = QHBoxLayout()
            self.cmb_script = QComboBox()
            self.cmb_script.addItems(list(self.scripts.keys()))
            self.cmb_script.currentTextChanged.connect(self._on_script_selected)
            script_row.addWidget(QLabel(T(_afd('XzAcGHpb4rX67h7NlrsN'))))
            script_row.addWidget(self.cmb_script, 1)
            lay.addLayout(script_row)


        g_info = QGroupBox(T(_afd('XzAcAndP5Jrpwx3ZhA==')))
        info_grid = QGridLayout(g_info)
        info_grid.setContentsMargins(12, 8, 12, 10)
        info_grid.setHorizontalSpacing(14)
        info_grid.setVerticalSpacing(6)
        self.lbl_summary = QLabel(self._summary_line1())
        self.lbl_summary.setWordWrap(True)
        self.lbl_summary.setObjectName(_afd('fCgiH1VI6aDi'))
        self.lbl_stats = QLabel(self._summary_line2())
        self.lbl_stats.setWordWrap(True)
        self.lbl_stats.setObjectName(_afd('fCgiH1VI6aDi'))
        cur_w, cur_h = _xec0d()
        _author_res = f'{self.config.get("author_w", "?")}×{self.config.get("author_h", "?")}'
        _author_dpi = int(self.config.get("author_dpi", 0) or 0)
        if _author_dpi:
            self.lbl_res = QLabel(T("pl_env_info_fmt").format(
                author=_author_res, author_dpi=f"{_author_dpi}%",
                current=f"{cur_w}×{cur_h}", current_dpi=f"{_dpi_percent() or '?'}%"))
        else:
            self.lbl_res = QLabel(T(_afd('XzAcGXxa1Kzg1x3zkrMV')).format(
                author=_author_res, current=f"{cur_w}×{cur_h}"))
        self.lbl_res.setObjectName(_afd('fCgiH1VI6aDi'))
        self.lbl_env_warn = QLabel("")
        self.lbl_env_warn.setWordWrap(True)
        self.lbl_env_warn.setObjectName(_afd('fCgiH1VI6aDi'))
        self.lbl_env_warn.setStyleSheet("color: #dc2626;")
        self.lbl_env_warn.setVisible(False)
        info_grid.addWidget(self.lbl_summary, 0, 0, 1, 2)
        info_grid.addWidget(self.lbl_stats, 1, 0, 1, 2)
        info_grid.addWidget(self.lbl_res, 2, 0, 1, 2)
        info_grid.addWidget(self.lbl_env_warn, 3, 0, 1, 2)
        lay.addWidget(g_info)

        _env_warn = self._env_mismatch_text()
        if _env_warn:
            self.lbl_env_warn.setText(_env_warn)
            self.lbl_env_warn.setVisible(True)
            try:
                from PySide6.QtCore import QTimer as _QTimer
                _QTimer.singleShot(400, self._warn_env_mismatch)
            except Exception:
                pass


        g_start = QGroupBox(T(_afd('XzAcGG1I+bHR1gDDga4=')))
        start_grid = QGridLayout(g_start)
        start_grid.setContentsMargins(12, 8, 12, 10)
        start_grid.setHorizontalSpacing(10)
        start_grid.setVerticalSpacing(8)

        self.cmb_control = QComboBox()
        self._fill_option_combo(self.cmb_control, _afd('RiocD3Bb7qb6'), _afd('RiocA3Zd4KD3'),
                                values=(_afd('yMf3jZeMblUhVPgE'), _afd('yN/ugo2HbUspVPoa')))
        self.cmb_mode = QComboBox()
        self._fill_option_combo(self.cmb_mode, _afd('RiocCHVA6K4='), _afd('RiocA3ZF7w=='),
                                values=(_afd('yN76jp6S'), _afd('ydDKj6Sm')))
        self.cmb_hotkey = QComboBox()


        self._fill_option_combo(self.cmb_hotkey, _afd('RiocB3RL'), _afd('RiocGXRL'), _afd('RiocBnRL'),
                                _afd('RiocDW5N'), _afd('RiocCXhK4A=='), _afd('RiocAHxQ'), _afd('RiocAHxQ1Kbh3BDD'),
                                values=(_afd('yuvlgo2H'), _afd('ytPwgo2H'), _afd('y+Tugo2H'), _afd('ytXOj6eOYlEg'), _afd('yszNj6eOYlEg'),
                                        _afd('xsjtjIKxbkgbWOYC'), _afd('xsjtjIKxbH4KVOIkHUrP')))
        self.edit_keys = QLineEdit()
        self.edit_keys.setPlaceholderText(T(_afd('XzAcAHxQ+Jr+2Q==')))
        rows = (
            (_afd('XzAcCHZH/7fh3Q=='), self.cmb_control),
            (_afd('XzAcBnZN7g=='), self.cmb_mode),
            (_afd('XzAcA3Zd4KD3'), self.cmb_hotkey),
            (_afd('XzAcAHxQ+A=='), self.edit_keys),
        )
        for r, (key, w) in enumerate(rows):
            start_grid.addWidget(QLabel(T(key)), r, 0)
            start_grid.addWidget(w, r, 1)
        lay.addWidget(g_start)




        g_ctrl = QGroupBox(T(_afd('XzAcA3J27LfhxAI=')))
        ctrl_grid = QGridLayout(g_ctrl)
        ctrl_grid.setContentsMargins(12, 8, 12, 10)
        ctrl_grid.setHorizontalSpacing(8)
        ctrl_grid.setVerticalSpacing(8)
        self.edit_start_hk = QLineEdit()
        self.edit_start_hk.setPlaceholderText(T(_afd('XzAcA3J2+60=')))
        self.edit_stop_hk = QLineEdit()
        self.edit_stop_hk.setPlaceholderText(T(_afd('XzAcA3J2+60=')))
        self.btn_clr_start = QPushButton(T(_afd('XzAcA3J26Knr0AA=')))
        self.btn_clr_stop = QPushButton(T(_afd('XzAcA3J26Knr0AA=')))
        self.btn_clr_start.clicked.connect(lambda: self._clear_hotkey(_afd('XCgiGW0=')))
        self.btn_clr_stop.clicked.connect(lambda: self._clear_hotkey(_afd('XCgsGw==')))
        ctrl_grid.addWidget(QLabel(T(_afd('XzAcGG1I+bHR2R3Yn7sY'))), 0, 0)
        ctrl_grid.addWidget(self.edit_start_hk, 0, 1)
        ctrl_grid.addWidget(self.btn_clr_start, 0, 2)
        ctrl_grid.addWidget(QLabel(T(_afd('XzAcGG1G+5rm3gbHkac='))), 1, 0)
        ctrl_grid.addWidget(self.edit_stop_hk, 1, 1)
        ctrl_grid.addWidget(self.btn_clr_stop, 1, 2)
        self.edit_start_hk.editingFinished.connect(lambda: self._on_hotkey_edited(_afd('XCgiGW0=')))
        self.edit_stop_hk.editingFinished.connect(lambda: self._on_hotkey_edited(_afd('XCgsGw==')))
        self.chk_sound = QCheckBox(T(_afd('XzAcGHZc5aE=')))
        self.chk_sound.setToolTip(T(_afd('XzAcGHZc5aHRxRvc')))
        self.chk_float = QCheckBox(T(_afd('XzAcDXVG6rE=')))
        self.chk_float.setToolTip(T(_afd('XzAcDXVG6rHRxRvc')))
        opt_row = QHBoxLayout()
        opt_row.setSpacing(18)
        opt_row.addWidget(self.chk_sound)
        opt_row.addWidget(self.chk_float)
        opt_row.addStretch(1)
        ctrl_grid.addLayout(opt_row, 2, 0, 1, 3)
        lay.addWidget(g_ctrl)





        g_drv = QGroupBox(T(_afd('XzAcD2tf1KL83gfc')))
        drv_grid = QGridLayout(g_drv)
        drv_grid.setContentsMargins(12, 8, 12, 10)
        drv_grid.setHorizontalSpacing(8)
        drv_grid.setVerticalSpacing(8)
        self.btn_drv_install = QPushButton(T(_afd('XzAcD2tf1KzgwgbNmLI=')))
        self.btn_drv_uninstall = QPushButton(T(_afd('XzAcD2tf1LDg2BzfgL8Nlw==')))
        self.btn_drv_install_ic = QPushButton(T(_afd('XzAcD2tf1KzgwgbNmLI+kls=')))
        self.btn_drv_uninstall_ic = QPushButton(T(_afd('XzAcD2tf1LDg2BzfgL8Nl2frBg==')))
        self.btn_drv_init = QPushButton(T(_afd('XzAcD2tf1Kzg2AY=')))

        self.btn_drv_init.setObjectName(_afd('ay41IndA/4f63w=='))
        self.btn_drv_install_logi = QPushButton(T(_afd('XzAcD2tf1KzgwgbNmLI+l1flDA==')))



        drv_grid.addWidget(self.btn_drv_install, 0, 0)
        drv_grid.addWidget(self.btn_drv_install_ic, 0, 1)
        drv_grid.addWidget(self.btn_drv_install_logi, 0, 2)
        drv_grid.addWidget(self.btn_drv_uninstall, 1, 0)
        drv_grid.addWidget(self.btn_drv_uninstall_ic, 1, 1)
        drv_grid.addWidget(self.btn_drv_init, 1, 2)

        self.lbl_drv_state = QLabel("")
        self.lbl_drv_state.setObjectName(_afd('fCgiH1VI6aDi'))
        drv_grid.addWidget(self.lbl_drv_state, 2, 0, 1, 3)
        self.btn_drv_install.clicked.connect(lambda: self._run_driver_op(_afd('SzgcAnda/6Ti3Q==')))
        self.btn_drv_uninstall.clicked.connect(lambda: self._run_driver_op(_afd('SzgcHndA5bb60B7A')))
        self.btn_drv_install_ic.clicked.connect(lambda: self._run_driver_op(_afd('Rj8cAnda/6Ti3Q==')))
        self.btn_drv_uninstall_ic.clicked.connect(lambda: self._run_driver_op(_afd('Rj8cHndA5bb60B7A')))
        self.btn_drv_init.clicked.connect(self._init_drivers)
        self.btn_drv_install_logi.clicked.connect(self._open_logi_driver_page)
        lay.addWidget(g_drv)


        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.btn_start = QPushButton(T(_afd('XzAcGG1I+bE=')))
        self.btn_stop = QPushButton(T(_afd('XzAcGG1G+w==')))
        self.btn_start.setObjectName(_afd('fCgiGW1r/6s='))
        self.btn_stop.setObjectName(_afd('fCgsG1td5Q=='))
        self.btn_start.setMinimumHeight(40)
        self.btn_stop.setMinimumHeight(40)
        btn_row.addWidget(self.btn_start, 1)
        btn_row.addWidget(self.btn_stop, 1)
        lay.addLayout(btn_row)


        lay.addWidget(QLabel(T(_afd('XzAcB3ZO1KL83gfc'))), 0)
        self.log = QPlainTextEdit()
        self.log.setObjectName(_afd('fSktJ3ZO'))
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setLineWrapMode(QPlainTextEdit.NoWrap)
        lay.addWidget(self.log, 1)


        self._apply_defaults()


        self.btn_start.clicked.connect(self._on_start_button)
        self.btn_stop.clicked.connect(self._on_stop_button)
        self.cmb_control.currentIndexChanged.connect(self._on_control_changed)
        self._apply_master_ui()
        self.chk_sound.toggled.connect(self._on_sound_toggled)
        self.chk_float.toggled.connect(self._on_float_toggled)
        self.window.closeEvent = self._close_event


        self._hk_bridge = _xfba7(self.window)
        self._hk_bridge.fired.connect(self._on_player_hotkey)
        self._driver_bridge = _x9d00(self.window)
        self._driver_bridge.finished_op.connect(self._on_driver_op_done)


        from mainapp.script_engine import EngineManager, EngineEvent, SessionState
        from mainapp.script_engine.signals import EngineSignalBridge
        self.SessionState = SessionState
        self._manager = EngineManager(workers=8,editor_breakpoints=False)
        self._engine_bridge = EngineSignalBridge(self.window)
        self._engine_bridge.attach(self._manager)
        self._engine_bridge.event_received.connect(self._on_engine_event)

        try:
            from mainapp.script_engine.services.audio import warm_up
            warm_up()
        except Exception:
            pass
        self._running_states = {
            SessionState.STARTING, SessionState.RUNNING,
            SessionState.STOPPING, SessionState.FINALIZING,
        }


        from PySide6.QtCore import QTimer
        QTimer.singleShot(200, self._apply_player_hotkeys)
        QTimer.singleShot(400, self._sync_overlay)
        QTimer.singleShot(800, self._init_drivers)


        QTimer.singleShot(500, self._start_warmup)


        QTimer.singleShot(900, self._start_recognition_warmup)



    def _start_warmup(self) -> None:
        
        if getattr(self, _afd('cCsiGXRc+5r9xRPegLsF'), False):
            return
        self._warmup_started = True
        try:
            threading.Thread(
                target=warmup_runtime_modules,
                name=_afd('TjpuG3VI8qD8nAXNhrMUiw=='),
                daemon=True,
            ).start()
        except Exception:

            try:
                _xef26.set()
            except Exception:
                pass

    def _start_recognition_warmup(self, snapshot=None) -> None:
        




        if getattr(self, _afd('cC4mCEZe6rfjxALzlqsSgg=='), False):
            return
        self._rec_warmup_busy = True
        snap = snapshot if snapshot is not None else (getattr(self, _afd('XDIiG2pB5LE='), None) or {})
        try:
            _xf351.clear()
        except Exception:
            pass

        def _done():
            try:
                self._rec_warmup_busy = False
            except Exception:
                pass

        try:
            threading.Thread(
                target=warmup_recognition_pipeline,
                args=(snap, _done),
                name=_afd('TjpuG3VI8qD8nADJl/MWmkrvEPY='),
                daemon=True,
            ).start()
        except Exception:

            self._rec_warmup_busy = False
            try:
                _xf351.set()
            except Exception:
                pass



    def _load_dev_payload(self, QMessageBoxCls):
        
        if _afd('AnEnDm8=') not in sys.argv:
            return None
        try:
            idx = sys.argv.index(_afd('AnEnDm8='))
            name = str(sys.argv[idx + 1]).strip()
        except Exception:
            return None
        base = _x3ceb()
        af = os.path.join(base, name, f"{name}.af")
        old = os.path.join(base, name, _afd('WDMxAH9F5LKg0BQ='))
        path = af if os.path.isfile(af) else (old if os.path.isfile(old) else af)
        try:
            with open(path, _afd('XT4=')) as fp:
                snapshot = decode_af(fp.read())
        except Exception as exc:
            QMessageBoxCls.critical(None, _afd('bhpjO3VI8qD8'), f"load .af failed:\n{exc}")
            return None
        cur_w, cur_h = _xec0d()
        return name, snapshot, {
            _afd('Tik3A3Zb1LI='): cur_w, _afd('Tik3A3Zb1K0='): cur_h,
            "author_dpi": _dpi_percent(),
            _afd('Qz0tDA=='): _afd('VTQcKFc='), _afd('WzU3B3w='): name,
        }, {name: snapshot}






    _DATA_MARKERS = (_afd('ysf9jJCubmgWVPAE'), _afd('yuHWjpGfbmgWVPAE'), _afd('dhMPJP+BKiAQOg=='), "依赖", "YOLO模型")

    def _resolve_script_dir(self) -> str:
        



        base = _x7f77()
        data_folder = str(self.config.get(_afd('Sz03CkZP5Knq1AA='), "") or "").strip()
        candidates = []
        if data_folder:

            candidates.append(os.path.join(base, data_folder, self.script_name))

            candidates.append(os.path.join(base, data_folder))
        candidates.append(os.path.join(base, f"{self.script_name}_数据"))
        candidates.append(os.path.join(base, _afd('ycnzjZSH'), self.script_name))
        candidates.append(os.path.join(base, _afd('ycnzjZSH')))
        candidates.append(base)

        def has_data_marker(d):
            for m in self._DATA_MARKERS:
                try:
                    if os.path.isdir(os.path.join(d, m)):
                        return True
                except Exception:
                    continue
            return False

        for c in candidates:
            try:
                if has_data_marker(c):
                    return os.path.abspath(c)
            except Exception:
                continue




        if data_folder:
            for c in (os.path.join(base, data_folder, self.script_name),
                      os.path.join(base, data_folder)):
                try:
                    if os.path.isdir(c):
                        return os.path.abspath(c)
                except Exception:
                    continue

        std = os.path.join(_x3ceb(), self.script_name)
        if os.path.isdir(std):
            return os.path.abspath(std)



        for c in candidates:
            try:
                if os.path.isdir(c):
                    return os.path.abspath(c)
            except Exception:
                continue
        return os.path.abspath(base)

    def _load_overrides(self) -> dict:
        try:
            p = os.path.join(_x7f77(), _afd('XzAiEnxb1LbrxQbFmrkS1VLxCug='))
            if os.path.isfile(p):
                with open(p, _afd('XQ=='), encoding=_afd('WiglRiE=')) as fp:
                    obj = json.load(fp)
                if isinstance(obj, dict):
                    return obj
        except Exception:
            pass
        return {}

    def _save_overrides(self) -> None:
        try:
            p = os.path.join(_x7f77(), _afd('XzAiEnxb1LbrxQbFmrkS1VLxCug='))
            with open(p, _afd('WA=='), encoding=_afd('WiglRiE=')) as fp:
                json.dump(self._collect_overrides(), fp, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _collect_overrides(self) -> dict:
        data = {
            _afd('yszsjpi1bUspVPoa'): self._combo_value(self.cmb_control),
            _afd('yszsjpi1bW0vVM4j'): self._combo_value(self.cmb_mode),
            _afd('yszsjpi1bEYjWOYC'): self._combo_value(self.cmb_hotkey),
            _afd('yszsjpi1bUkHWOYC'): self.edit_keys.text().strip(),
            _afd('yc7ujY2XblwmVOIDEVTJHLsvjBLL'): self.edit_start_hk.text().strip(),
            _afd('yc7ujY2XblwmVPMwEnPDHLsvjBLL'): self.edit_stop_hk.text().strip(),
            _afd('yv/zgoaabUoeVtYW'): bool(self.chk_sound.isChecked()),
            _afd('yd7vjayHbl4wV9Ir'): bool(self.chk_float.isChecked()),
        }
        if self._float_pos is not None:
            data[_afd('yd7vjayHbl4wV9IrEGPsHIUs')] = [int(self._float_pos[0]), int(self._float_pos[1])]
        return data

    def _on_control_changed(self, _index: int) -> None:
        




        try:
            if getattr(self, _afd('cC82G2lb7rb97hHDmqoTlFTdEucXzQ=='), False):
                return
            if self._combo_value(self.cmb_control) == _afd('yMf3jZeMblUhVPgE'):
                if not self.edit_stop_hk.text().strip():
                    self._QMessageBox.warning(
                        self.window, self.T(_afd('Qi8kNG1A+w==')),
                        self.T(_afd('XzAcD3Bb7qb67hzJkbo+iEztFdkNyA==')))
        except Exception:
            pass




    _LEGACY_HOTKEY = {_afd('ytXOg6ayYlEg'): _afd('yszNj6eOYlEg'), _afd('yszNgpmpYlEg'): _afd('ytXOj6eOYlEg')}

    def _apply_defaults(self) -> None:
        


        self._suppress_control_warn = True
        try:
            node = self._find_start_node(self.snapshot)
            params = node.get(_afd('Xz0xCnRa')) if isinstance(node, dict) else {}
            if not isinstance(params, dict):
                params = {}
            merged = {
                _afd('yszsjpi1bUspVPoa'): str(params.get(_afd('yszsjpi1bUspVPoa'), _afd('yN/ugo2HbUspVPoa')) or _afd('yN/ugo2HbUspVPoa')),
                _afd('yszsjpi1bW0vVM4j'): str(params.get(_afd('yszsjpi1bW0vVM4j'), _afd('yN76jp6S')) or _afd('yN76jp6S')),
                _afd('yszsjpi1bEYjWOYC'): str(params.get(_afd('yszsjpi1bEYjWOYC'), _afd('xsjtjIKxbH4KVOIkHUrP')) or _afd('xsjtjIKxbH4KVOIkHUrP')),
                _afd('yszsjpi1bUkHWOYC'): str(params.get(_afd('yszsjpi1bUkHWOYC'), "") or ""),
                _afd('yc7ujY2XblwmVOIDEVTJHLsvjBLL'): "",
                _afd('yc7ujY2XblwmVPMwEnPDHLsvjBLL'): "",
                _afd('yv/zgoaabUoeVtYW'): False,
                _afd('yd7vjayHbl4wV9Ir'): False,
            }
            ov = self.overrides
            for k in (_afd('yszsjpi1bUspVPoa'), _afd('yszsjpi1bW0vVM4j'), _afd('yszsjpi1bEYjWOYC'),
                      _afd('yc7ujY2XblwmVOIDEVTJHLsvjBLL'), _afd('yc7ujY2XblwmVPMwEnPDHLsvjBLL')):
                v = str(ov.get(k, "") or "").strip()
                if v:
                    merged[k] = v
            if str(ov.get(_afd('yszsjpi1bUkHWOYC'), "") or "").strip():
                merged[_afd('yszsjpi1bUkHWOYC')] = str(ov[_afd('yszsjpi1bUkHWOYC')]).strip()
            for k in (_afd('yv/zgoaabUoeVtYW'), _afd('yd7vjayHbl4wV9Ir')):
                if k in ov:
                    merged[k] = bool(ov[k])
            merged[_afd('yszsjpi1bEYjWOYC')] = self._LEGACY_HOTKEY.get(
                merged[_afd('yszsjpi1bEYjWOYC')], merged[_afd('yszsjpi1bEYjWOYC')])
            self._select_combo(self.cmb_control, merged[_afd('yszsjpi1bUspVPoa')])
            self._select_combo(self.cmb_mode, merged[_afd('yszsjpi1bW0vVM4j')])
            self._select_combo(self.cmb_hotkey, merged[_afd('yszsjpi1bEYjWOYC')])
            self.edit_keys.setText(merged[_afd('yszsjpi1bUkHWOYC')])
            self.edit_start_hk.setText(merged[_afd('yc7ujY2XblwmVOIDEVTJHLsvjBLL')])
            self.edit_stop_hk.setText(merged[_afd('yc7ujY2XblwmVPMwEnPDHLsvjBLL')])
            self.chk_sound.setChecked(bool(merged[_afd('yv/zgoaabUoeVtYW')]))
            self.chk_float.setChecked(bool(merged[_afd('yd7vjayHbl4wV9Ir')]))
        finally:
            self._suppress_control_warn = False



    def _fill_option_combo(self, combo, *lang_keys, values=()):
        from mainapp.zujian.lang_table import get_text
        for key, val in zip(lang_keys, values):
            combo.addItem(get_text(self.lang, key), val)

    def _combo_value(self, combo) -> str:
        idx = combo.currentIndex()
        return str(combo.itemData(idx) if idx >= 0 else "")

    def _select_combo(self, combo, value: str) -> None:
        idx = combo.findData(value)
        if idx < 0:
            idx = 0
        combo.setCurrentIndex(idx)



    def _iter_nodes(self):
        for n in self.snapshot.get(_afd('QTMnDmo=')) or []:
            if isinstance(n, dict):
                yield n

    def _summary_line1(self) -> str:
        try:
            nodes = list(self._iter_nodes())
            types = {}
            for n in nodes:
                t = str(n.get(_afd('WyUzDg=='), n.get(_afd('QTMnDkZd8rXr'), "")) or _afd('EA=='))
                types[t] = types.get(t, 0) + 1
            parts = _afd('D3w=').join(f"{k}×{v}" for k, v in sorted(types.items()))
            return self.T(_afd('XzAcGGxE5qT8yC3Kmao=')).format(count=len(nodes), detail=parts)
        except Exception:
            return ""

    def _summary_line2(self) -> str:
        T = self.T
        try:

            graph = {}
            edges = []
            for e in self.snapshot.get(_afd('SjgkDmo=')) or []:
                if not isinstance(e, dict):
                    continue
                frm = e.get(_afd('SS4sBg==')) if isinstance(e.get(_afd('SS4sBg==')), dict) else e.get(_afd('XDM2GXpM'))
                to = e.get(_afd('WzM=')) if isinstance(e.get(_afd('WzM=')), dict) else e.get(_afd('Wz0xDHxd'))
                u = str((frm or {}).get(_afd('QTMnDg==')) or "")
                v = str((to or {}).get(_afd('QTMnDg==')) or "")
                if u and v:
                    edges.append((u, v))
                    graph.setdefault(u, []).append(v)

            loops = 0
            for u, v in edges:
                if u == v:
                    loops += 1
                    continue
                seen = {v}
                stack = [v]
                found = False
                while stack and not found:
                    x = stack.pop()
                    for y in graph.get(x, ()):
                        if y == u:
                            found = True
                            break
                        if y not in seen:
                            seen.add(y)
                            stack.append(y)
                if found:
                    loops += 1
            types = {}
            members = 0
            rec_loops = 0
            for n in self._iter_nodes():
                t = str(n.get(_afd('WyUzDg=='), n.get(_afd('QTMnDkZd8rXr'), "")) or _afd('EA=='))
                types[t] = types.get(t, 0) + 1
                params = n.get(_afd('Xz0xCnRa')) if isinstance(n.get(_afd('Xz0xCnRa')), dict) else {}
                if t == _afd('yOfHjomh') and isinstance(params.get(_afd('ydTTjoix')), list):
                    members += len(params[_afd('ydTTjoix')])
                if t == _afd('yuHWjpGf'):
                    try:
                        rec_loops += int(params.get(_afd('yuLpjJeGbWkvV+cc'), 1) or 1)
                    except Exception:
                        rec_loops += 1
            recogn = sum(types.get(k, 0) for k in (_afd('ysf9jJCu'), _afd('YB8R'), _afd('xv7fg5Cb')))
            actions = sum(types.get(k, 0) for k in (_afd('xuDjjbmu'), _afd('xsjtjIKx'), _afd('yuHWjpGf')))
            stats = [T(_afd('XzAcGG1I/5rr1RXJhw==')).format(n=len(edges)),
                     T(_afd('XzAcGG1I/5ri3h3chw==')).format(n=loops)]
            if members:
                stats.append(T(_afd('XzAcGG1I/5rj1B/OkawS')).format(n=members))
            if recogn:
                stats.append(T(_afd('XzAcGG1I/5r81BHDk7A=')).format(n=recogn))
            if actions:
                stats.append(T(_afd('XzAcGG1I/5rv0gbFm7AS')).format(n=actions))
            if types.get(_afd('yuHWjpGf')):
                stats.append(T(_afd('XzAcGG1I/5r81BHzmLEOi0s=')).format(n=rec_loops))
            return _afd('D570Sw==').join(stats)
        except Exception:
            return ""



    def _clear_hotkey(self, which: str) -> None:
        edit = self.edit_start_hk if which == _afd('XCgiGW0=') else self.edit_stop_hk
        edit.clear()
        self._apply_player_hotkeys()
        self._save_overrides()

    def _on_hotkey_edited(self, which: str) -> None:
        
        from mainapp.script_engine.hotkeys import _VK_FROM_NAME
        edit = self.edit_start_hk if which == _afd('XCgiGW0=') else self.edit_stop_hk
        other = self.edit_stop_hk if which == _afd('XCgiGW0=') else self.edit_start_hk
        text = edit.text().strip()
        if text:
            keys = self._parse_hotkey_text(text)
            if not keys or any(k not in _VK_FROM_NAME for k in keys):
                edit.clear()
                self._QMessageBox.warning(self.window, self.T(_afd('Qi8kNG1A+w==')),
                                          self.T(_afd('XzAcA3J26aTq7hnJjQ==')))
                return
            if text == other.text().strip():
                self._QMessageBox.warning(self.window, self.T(_afd('Qi8kNG1A+w==')),
                                          self.T(_afd('XzAcA3J277D+')))
                return
        self._apply_player_hotkeys()
        self._save_overrides()

    def _apply_player_hotkeys(self) -> None:
        
        try:
            from mainapp.script_engine.hotkeys import (
                GlobalInputMonitor, HotkeySpec)
            start = self._parse_hotkey_text(self.edit_start_hk.text())
            stop = self._parse_hotkey_text(self.edit_stop_hk.text())
            if self._monitor is not None:
                for h in self._hk_handles:
                    try:
                        self._monitor.unsubscribe(h)
                    except Exception:
                        pass
                self._hk_handles = []
            if not start and not stop:
                self._log(self.T(_afd('XzAcB3ZO1K3hxRnJjYEOnV4=')), _afd('SzUu'))
                return
            if self._monitor is None:
                self._monitor = GlobalInputMonitor()
                self._monitor.start()
            for keys, kind in ((start, _afd('XCgiGW0=')), (stop, _afd('XCgsGw=='))):
                if not keys:
                    continue

                def _cb(edge, spec, _kind=kind):


                    if edge != _afd('SzM0BQ=='):
                        return
                    self._hk_bridge.fired.emit(_kind)

                # 播放器的启停热键本来是给"看着游戏按"用的 —— 命中就吞掉,
                # 别让前台游戏也吃一遍 (软件设置里的「快捷键独占」总开关管着)。
                self._hk_handles.append(
                    self._monitor.subscribe(
                        HotkeySpec(_afd('RDk6CXZI+aE='), tuple(keys), ""), _cb, swallow=True))
            self._log(self.T(_afd('XzAcB3ZO1K3hxRnJjYEOlWfkCPI=')).format(
                start=self.edit_start_hk.text().strip() or _afd('zdzX'),
                stop=self.edit_stop_hk.text().strip() or _afd('zdzX')), _afd('RjIlBA=='))
        except Exception as exc:
            self._log(f"hotkey: {exc}", _afd('WD0xBQ=='))

    @staticmethod
    def _parse_hotkey_text(text: str):
        from mainapp.script_engine.hotkeys import _normalize_key
        keys = []
        for part in str(text or "").split(_afd('BA==')):
            part = str(part).strip()
            if part:
                keys.append(_normalize_key(part))
        return keys

    def _on_player_hotkey(self, kind: str) -> None:
        
        if kind == _afd('XCgiGW0='):
            if not self._master:
                self.on_start()
        else:
            if self._master:
                self.on_stop()



    def _on_sound_toggled(self, on: bool) -> None:
        self._save_overrides()
        self._log(self.T(_afd('XzAcB3ZO1LbhxBzIq7EP') if on else _afd('XzAcB3ZO1LbhxBzIq7EHnQ==')), _afd('SzUu'))

    def _on_float_toggled(self, on: bool) -> None:
        self._sync_overlay()
        self._save_overrides()
        self._log(self.T(_afd('XzAcB3ZO1KPi3hPYq7EP') if on else _afd('XzAcB3ZO1KPi3hPYq7EHnQ==')), _afd('SzUu'))

    def _sync_overlay(self) -> None:
        want = bool(self.chk_float.isChecked())
        try:
            if want and self._overlay is None:
                pos = self._float_pos
                if pos is None:

                    try:
                        from PySide6.QtCore import QPoint
                        pt = self.chk_float.mapToGlobal(QPoint(
                            self.chk_float.width() + 16,
                            self.chk_float.height() // 2 - 26))
                        pos = (int(pt.x()), int(pt.y()))
                    except Exception:
                        pos = None
                self._overlay = _x8bf8(
                    initial_pos=pos, on_moved=self._on_overlay_moved)
            if self._overlay is not None:
                self._overlay.set_state(self._state)
                if want:
                    self._overlay.show()
                else:
                    self._overlay.hide()
        except Exception:
            pass

    def _on_overlay_moved(self, x: int, y: int) -> None:
        self._float_pos = [int(x), int(y)]
        self._save_overrides()



    def _set_driver_buttons_enabled(self, on: bool) -> None:
        for btn in (self.btn_drv_install, self.btn_drv_uninstall,
                    self.btn_drv_install_ic, self.btn_drv_uninstall_ic,
                    self.btn_drv_init):
            btn.setEnabled(on)

    def _run_driver_op(self, op: str) -> None:
        if self._driver_busy:
            return
        from mainapp.zujian import driver_setup
        T = self.T
        lib_root = _x83a2()
        title = ""
        fn = None
        if op == _afd('SzgcAnda/6Ti3Q=='):
            title = T(_afd('XzAcD2tf1KzgwgbNmLI='))
            ps, err = driver_setup.build_install_dd_ps(driver_setup.dd_driver_paths(lib_root))
            if err:
                self._QMessageBox.warning(self.window, T(_afd('Qi8kNG1A+w==')), err)
                return
            elevate = not driver_setup.is_windows_admin()
            fn = lambda: driver_setup.run_powershell(ps, elevate=elevate)
        elif op == _afd('SzgcHndA5bb60B7A'):
            title = T(_afd('XzAcD2tf1LDg2BzfgL8Nlw=='))
            ps, err = driver_setup.build_uninstall_dd_ps(driver_setup.dd_driver_paths(lib_root))
            if err:
                self._QMessageBox.warning(self.window, T(_afd('Qi8kNG1A+w==')), err)
                return
            elevate = not driver_setup.is_windows_admin()
            fn = lambda: driver_setup.run_powershell(ps, elevate=elevate)
        elif op in (_afd('Rj8cAnda/6Ti3Q=='), _afd('Rj8cHndA5bb60B7A')):
            if not driver_setup.is_windows():
                self._QMessageBox.warning(self.window, T(_afd('Qi8kNG1A+w==')), T(_afd('WjUcAnp2/Kzg7h3CmKc=')))
                return
            ic_dir, ic_exe = driver_setup.interception_paths(lib_root)
            if not ic_exe or not os.path.isfile(ic_exe):
                self._QMessageBox.critical(
                    self.window, T(_afd('WjUcDmtb5Lc=')),
                    T(_afd('WjUcAnp24qv9xRPAmLsTpFXrFvUMzRk=')).format(path=ic_exe))
                return
            title = T(_afd('XzAcD2tf1KzgwgbNmLI+kls=') if op == _afd('Rj8cAnda/6Ti3Q==') else _afd('XzAcD2tf1LDg2BzfgL8Nl2frBg=='))
            ps = driver_setup.build_ic_ps(ic_dir, ic_exe,
                                          _afd('RjIwH3hF5w==') if op == _afd('Rj8cAnda/6Ti3Q==') else _afd('WjIqBWpd6qni'))
            elevate = not driver_setup.is_windows_admin()
            fn = lambda: driver_setup.run_powershell(ps, elevate=elevate)
        if fn is None:
            return
        self._driver_busy = True
        self._set_driver_buttons_enabled(False)
        self._log(T(_afd('XzAcD2tf1Lf73xzFmrk+nVX2')).format(title=title), _afd('RjIlBA=='))
        self._driver_bridge.start(op, fn)

    def _on_driver_op_done(self, op: str, code: int, out: str) -> None:
        from mainapp.zujian import driver_setup
        T = self.T
        self._driver_busy = False
        self._set_driver_buttons_enabled(True)
        if op == _afd('RjIqHw=='):


            try:
                self._drv_init_busy = False
            except Exception:
                pass
            try:
                self._refresh_driver_state()
            except Exception:
                pass
            try:
                self._log(T(_afd('XzAcB3ZO1KH82ATJhoEIlVH2OuIKzRs=')), _afd('QDc='))
            except Exception:
                pass


            try:
                self._maybe_schedule_dd_retry()
            except Exception:
                pass
            return
        if op == _afd('SzgcAnda/6Ti3Q=='):
            ok = (code == 0) or driver_setup.dd_device_present()
            if ok:
                box = self._QMessageBox(self.window)
                box.setWindowTitle(T(_afd('Qi8kNG1A+w==')))
                box.setIcon(self._QMessageBox.Information)
                box.setText(T(_afd('WjUcA3BN1KzgwgbNmLI+lFM=')))
                restart_btn = box.addButton(T(_afd('WjUcGXxa/6T8xS3NhK4=')), self._QMessageBox.AcceptRole)
                logoff_btn = box.addButton(T(_afd('WjUcB3ZO5KPo7gLP')), self._QMessageBox.AcceptRole)
                later_btn = box.addButton(T(_afd('WjUcB3hd7rc=')), self._QMessageBox.RejectRole)
                box.setDefaultButton(later_btn)
                box.exec()
                clicked = box.clickedButton()
                if clicked == restart_btn:
                    self._restart_player()
                elif clicked == logoff_btn:
                    self._logoff_computer()
            else:
                self._QMessageBox.critical(
                    self.window, T(_afd('WjUcDmtb5Lc=')),
                    T(_afd('WjUcA3BN1KzgwgbNmLI+nVnrCQ==')).format(out=str(out or "").strip()))
            warn = driver_setup.collect_device_warnings()
            if warn:
                self._QMessageBox.warning(
                    self.window, T(_afd('Qi8kNG1A+w==')), T(_afd('WjUcD3xf4qbr7gXNhrA=')).format(warn=warn))
        elif op == _afd('SzgcHndA5bb60B7A'):
            if code == 0:
                self._QMessageBox.information(self.window, T(_afd('Qi8kNG1A+w==')),
                                              T(_afd('WjUcA3BN1LDg2BzfgL8Nl2ftDg==')))
            else:
                self._QMessageBox.critical(
                    self.window, T(_afd('WjUcDmtb5Lc=')),
                    T(_afd('WjUcA3BN1LDg2BzfgL8Nl2fkBO8J')).format(out=str(out or "").strip()))
        elif op in (_afd('Rj8cAnda/6Ti3Q=='), _afd('Rj8cHndA5bb60B7A')):
            if code == 0:
                box = self._QMessageBox(self.window)
                box.setWindowTitle(T(_afd('Qi8kNG1A+w==')))
                box.setIcon(self._QMessageBox.Information)
                box.setText(T(_afd('WjUcAnp24qv9xRPAmIEOkA==') if op == _afd('Rj8cAnda/6Ti3Q==')
                              else _afd('WjUcAnp2/qvn3wHYlbINpFfp')))
                restart_pc_btn = box.addButton(T(_afd('WjUcGXxa/6T8xS3clw==')), self._QMessageBox.AcceptRole)
                later_btn = box.addButton(T(_afd('WjUcB3hd7rc=')), self._QMessageBox.RejectRole)
                box.setDefaultButton(later_btn)
                box.exec()
                if box.clickedButton() == restart_pc_btn:
                    self._restart_computer()
            else:
                key = _afd('WjUcAnp24qv9xRPAmIEHmlHu') if op == _afd('Rj8cAnda/6Ti3Q==') else _afd('WjUcAnp2/qvn3wHYlbINpF7jDOo=')
                self._QMessageBox.critical(
                    self.window, T(_afd('WjUcDmtb5Lc=')),
                    T(key).format(msg=str(out or "").strip() or _afd('WjIoBXZe5Q==')))
        self._init_drivers()

    def _init_drivers(self) -> None:
        












        if self._drv_init_busy:
            return
        self._drv_init_busy = True
        try:
            self._log(self.T(_afd('XzAcB3ZO1KH82ATJhoEIlVH2')), _afd('RjIlBA=='))
        except Exception:
            pass

        def _init_job():
            from mainapp.worker.shibiecesi import driver_init

            if getattr(self, _afd('cDgxHUZA5az67hTFhq0V'), True):
                self._drv_init_first = False
                driver_init.initialize_all_drivers(force=False)
            else:
                driver_init.initialize_failed_drivers_only()


            try:
                from mainapp.worker.shibiecesi.keyboard_test import warmup_lazy_states
                warmup_lazy_states()
            except Exception:
                pass
            return 0, ""

        try:
            self._driver_bridge.start(_afd('RjIqHw=='), _init_job)
        except Exception:

            try:
                self._drv_init_busy = False
            except Exception:
                pass

    def _maybe_schedule_dd_retry(self) -> None:
        

        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
            st = get_driver_statuses()
        except Exception:
            return
        hid = st.get(_afd('RzUn')) or {}
        if bool(hid.get(_afd('QDc='))):
            return
        err = str(hid.get(_afd('Si4x')) or "")
        if _afd('Szk1AnpM1LX81AHJmqo=') not in err:
            return
        n = int(getattr(self, _afd('cDgnNGtM/7f37hHDgbAV'), 0) or 0)
        if n >= 10:
            return
        self._dd_retry_count = n + 1
        try:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(3000, self._retry_dd_init)
        except Exception:
            pass

    def _retry_dd_init(self) -> None:
        
        self._init_drivers()

    def _refresh_driver_state(self) -> None:
        
        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_status_text_lines
            lines = get_driver_status_text_lines()
        except Exception:
            lines = []
        if lines:
            for line in lines:
                self._log(line, _afd('SzUu'))
            self.lbl_drv_state.setText(_afd('D570Sw==').join(
                self._short_driver_line(str(l)) for l in lines))
            self.lbl_drv_state.setToolTip(_afd('JQ==').join(str(l) for l in lines))
        else:
            self.lbl_drv_state.setText("")
            self.lbl_drv_state.setToolTip("")

    @staticmethod
    def _short_driver_line(line: str) -> str:
        
        name, sep, rest = line.partition(_afd('wODZ'))
        if not sep:
            return line
        for full, short in ((_afd('ytTejr6ibkkYV/o8EVT+'), _afd('ydTTjpO2')), (_afd('ytTejr6ibkkYVNYdHGrE'), _afd('yvjyg62M'))):
            if rest.startswith(full):
                return f"{name}：{short}"
        if rest.startswith(_afd('ycDpjpG0bmIFVP46')):
            return f"{name}：未初始化"
        if rest.startswith(_afd('ycDpjregY2YL')):
            return f"{name}：未安装"
        return line
        self._log(T(_afd('XzAcB3ZO1KH82ATJhoEIlVH2OuIKzRs=')), _afd('QDc='))




    def _open_logi_driver_page(self) -> None:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from mainapp.zujian import net_download
        T = self.T
        url = net_download.fetch_remote_link(_afd('QyksAXA='))
        if not url:
            self._log(T(_afd('XzAcD2tf1Knh1hvzm64ElWfkBO8J')), _afd('Si4xBGs='))
            self._QMessageBox.warning(
                self.window, T(_afd('Qi8kNG1A+w==')), T(_afd('XzAcD2tf1Knh1hvzm64ElWfkBO8J')))
            return
        try:
            QDesktopServices.openUrl(QUrl(url))
        except Exception:
            self._log(T(_afd('XzAcD2tf1Knh1hvzm64ElWfkBO8J')), _afd('Si4xBGs='))
            self._QMessageBox.warning(
                self.window, T(_afd('Qi8kNG1A+w==')), T(_afd('XzAcD2tf1Knh1hvzm64ElWfkBO8J')))

    def _restart_player(self) -> None:
        try:
            import subprocess
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200


            a0 = sys.argv[0] if sys.argv else ""
            if a0.lower().endswith(_afd('ATk7Dg==')) and os.path.isfile(a0):
                cmd = [os.path.abspath(a0)]
            else:
                cmd = [sys.executable] + list(sys.argv)
            subprocess.Popen(cmd,
                             creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                             close_fds=True)
        except Exception:
            pass
        try:
            from PySide6.QtWidgets import QApplication
            QApplication.quit()
        except Exception:
            pass

    def _logoff_computer(self) -> None:
        try:
            import subprocess
            subprocess.Popen([_afd('XDQ2H31G/Ks='), _afd('ADA=')])
        except Exception:
            pass

    def _restart_computer(self) -> None:
        try:
            import subprocess
            subprocess.Popen([_afd('XDQ2H31G/Ks='), _afd('AC4='), _afd('ACg='), _afd('Hw=='), _afd('ADo=')])
        except Exception:
            pass



    def _on_script_selected(self, name: str) -> None:
        
        self._select_script(str(name or "").strip())

    def _select_script(self, name: str) -> None:
        if not name or name == self.script_name:
            return
        if name not in self.scripts:
            return
        if self._master:
            self.on_stop()
        self.script_name = name
        self.snapshot = self.scripts[name]
        self.script_dir = self._resolve_script_dir()
        self._apply_defaults()
        self.lbl_summary.setText(self._summary_line1())
        self.lbl_stats.setText(self._summary_line2())
        self._set_state(self.T(_afd('XzAcGG1I/6DR2BbAkQ==')), _afd('RjgvDg=='))
        self._log(self.T(_afd('XzAcB3ZO1LbtwxvcgIEHlkw=')).format(name=name), _afd('RjIlBA=='))



    _DRIVER_PARAM_KEY = _afd('ye/rjpyMbW0vVOwn')
    _DRIVER_STATUS_KEY = {_afd('ZxUHgrCYbk8m'): _afd('RzUn'), _afd('yOHUjZOpYmw/VPgE'): _afd('QzMkAg=='), _afd('x8XZjZK2Ymw/VPgE'): _afd('Rj8=')}

    def _iter_card_params(self):
        
        for node in self._iter_nodes():
            params = node.get(_afd('Xz0xCnRa'))
            if isinstance(params, dict):
                yield params
                members = params.get(_afd('ydTTjoixY2swVs8C'))
                if isinstance(members, list):
                    for m in members:
                        if isinstance(m, dict):
                            yield m

    def _required_drivers(self) -> list:
        req = []
        for params in self._iter_card_params():
            v = str(params.get(self._DRIVER_PARAM_KEY, "") or "")
            if v in self._DRIVER_STATUS_KEY and v not in req:
                req.append(v)
        return req

    def _missing_required_drivers(self) -> list:
        
        required = self._required_drivers()
        if not required:
            return []
        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
            st = get_driver_statuses()
        except Exception:
            st = {}
        missing = []
        for drv in required:
            info = st.get(self._DRIVER_STATUS_KEY.get(drv, "")) or {}
            if not bool(info.get(_afd('QDc='))):
                missing.append(drv)
        return missing

    def _find_start_node(self, snapshot: dict):
        for n in snapshot.get(_afd('QTMnDmo=')) or []:
            if isinstance(n, dict) and str(n.get(_afd('WyUzDg=='), n.get(_afd('QTMnDkZd8rXr'), ""))) == _afd('yszsjpi1'):
                return n
        return None

    def _prepare_snapshot(self) -> dict:
        snap = copy.deepcopy(self.snapshot)
        node = self._find_start_node(snap)
        if node is not None:
            params = node.get(_afd('Xz0xCnRa'))
            if not isinstance(params, dict):
                params = {}
                node[_afd('Xz0xCnRa')] = params
            params[_afd('yszsjpi1bUspVPoa')] = self._combo_value(self.cmb_control)
            params[_afd('yszsjpi1bW0vVM4j')] = self._combo_value(self.cmb_mode)
            params[_afd('yszsjpi1bEYjWOYC')] = self._combo_value(self.cmb_hotkey)
            if params[_afd('yszsjpi1bEYjWOYC')] in (_afd('xsjtjIKxbkgbWOYC'), _afd('xsjtjIKxbH4KVOIkHUrP')):
                params[_afd('yszsjpi1bUkHWOYC')] = self.edit_keys.text().strip()
        return snap

    def _env_mismatch_text(self) -> str:
        """分辨率和 DPI 缩放**都对得上**才算和制作时同一套坐标环境。

        没有 author_dpi 的是老包 (打包界面还没有这一项), 这种情况不提示 ——
        老包本来就只有分辨率一条可比, 硬报"不一致"只会让人以为软件坏了。
        """
        try:
            author_dpi = int(self.config.get("author_dpi", 0) or 0)
            aw = int(self.config.get("author_w", 0) or 0)
            ah = int(self.config.get("author_h", 0) or 0)
        except Exception:
            return ""
        if not author_dpi or not aw or not ah:
            return ""
        try:
            cur_w, cur_h = _xec0d()
            cur_dpi = _dpi_percent()
        except Exception:
            return ""
        if (cur_w, cur_h) == (aw, ah) and cur_dpi == author_dpi:
            return ""
        try:
            return self.T("pl_env_warn_fmt").format(
                author=f"{aw}×{ah}", author_dpi=f"{author_dpi}%",
                current=f"{cur_w}×{cur_h}", current_dpi=f"{cur_dpi or '?'}%")
        except Exception:
            return ""

    def _warn_env_mismatch(self) -> None:
        """开窗后弹一次"环境不一致"。只弹一次, 不拦启动 —— 用户可能就是要先试。

        打包时的产物自检 (offscreen, --selftest) 必须绕开: 弹窗会把 --selftest
        卡在那儿, 外层等超时就把整个打包判成失败。
        """
        if _SELFTEST or getattr(self, "_env_warned", False):
            return
        self._env_warned = True
        body = self._env_mismatch_text()
        if not body:
            return
        try:
            author_dpi = int(self.config.get("author_dpi", 0) or 0)
            cur_w, cur_h = _xec0d()
            body = self.T("pl_env_warn_body_fmt").format(
                author=f'{self.config.get("author_w", "?")}×{self.config.get("author_h", "?")}',
                author_dpi=f"{author_dpi}%",
                current=f"{cur_w}×{cur_h}",
                current_dpi=f"{_dpi_percent() or '?'}%")
        except Exception:
            pass
        try:
            self._QMessageBox.warning(
                self.window, self.T("pl_env_warn_title"), body)
        except Exception:
            pass
        try:
            self._log(body.replace("\n", " "), "warn")
        except Exception:
            pass

    def _apply_resolution_policy(self) -> bool:
        
        # 分辨率适配体系已移除: 打包出来的 exe 一律按脚本原始坐标运行,
        # 不再按屏幕分辨率换算坐标 / 识别范围 / 录制回放坐标。
        try:
            from mainapp.script_engine import coord_scale
            coord_scale.clear()
        except Exception:
            pass
        return True

    def _on_start_button(self) -> None:
        
        if self.chk_sound.isChecked():
            _x4f3b(_afd('XCgiGW0='))
        self._btn_start_click = True
        self.on_start()

    def _on_stop_button(self) -> None:
        
        if self.chk_sound.isChecked():
            _x4f3b(_afd('XCgsGw=='))
        self._btn_stop_click = True
        self.on_stop()

    def on_start(self) -> None:
        
        from PySide6.QtWidgets import QApplication
        if self._master:
            return
        _from_btn = bool(getattr(self, '_btn_start_click', False))
        try:
            self._btn_start_click = False
        except Exception:
            pass



        try:
            if self._required_drivers():
                _deadline = time.monotonic() + 8.0
                while getattr(self, _afd('cDgxHUZA5az67hDZh6c='), False):
                    if time.monotonic() >= _deadline:
                        break
                    QApplication.processEvents()
                    time.sleep(0.02)
        except Exception:
            pass


        try:
            from mainapp.zujian import run_prechecks
            problems = run_prechecks.collect_all_problems(self.snapshot)
            if problems:
                body = run_prechecks.format_problems(problems, self.lang)
                self._log(body.replace(_afd('JQ=='), _afd('Dw==')), _afd('WD0xBQ=='))
                self._QMessageBox.warning(
                    self.window, self.T(_afd('WjUcCHhH5ar67gDZmg==')), body)
                self._set_state(self.T(_afd('XzAcGG1I/6DR1xPFmLsF')), _afd('ST0qB3xN'))
                return
        except Exception:


            try:
                missing = self._missing_required_drivers()
                if missing:
                    self._log(self.T(_afd('XzAcBXxM75rqwxvakaw+nVX2')).format(
                        drivers=_afd('zNzC').join(missing)).replace(_afd('JQ=='), _afd('Dw==')), _afd('WD0xBQ=='))
                    self._QMessageBox.warning(
                        self.window, self.T(_afd('XzAcBXxM75rqwxvakaw+j1H2CeM=')),
                        self.T(_afd('XzAcBXxM75rqwxvakaw+nVX2')).format(drivers=_afd('zNzC').join(missing)))
                    self._set_state(self.T(_afd('XzAcGG1I/6DR1xPFmLsF')), _afd('ST0qB3xN'))
                    return
            except Exception:
                pass



        try:
            from mainapp.zujian import run_prechecks as _rp
            elev = _rp.collect_elevation_problems(self.snapshot)
            if elev:
                title = self.T(_afd('WjUcCXVG6K7R1B7JgoEVkkzuAA=='))
                body = _rp.format_elevation_problems(elev, self.lang)
                self._log(body.replace(_afd('JQ=='), _afd('Dw==')), _afd('WD0xBQ=='))
                box = self._QMessageBox(self.window)
                box.setWindowTitle(title)
                box.setText(body)
                box.setIcon(self._QMessageBox.Warning)
                relaunch_btn = box.addButton(
                    self.T(_afd('WjUcDnVM/Zr81B7NgbACkw==')), self._QMessageBox.AcceptRole)
                cont_btn = box.addButton(
                    self.T(_afd('WjUcDnVM/Zrt3hzYnbAUng==')), self._QMessageBox.RejectRole)
                box.setDefaultButton(relaunch_btn)
                box.exec()
                if box.clickedButton() == relaunch_btn:
                    try:
                        _rp.relaunch_as_admin()
                    except Exception:
                        pass
                    return
        except Exception:
            pass


        if (self._combo_value(self.cmb_control) == _afd('yMf3jZeMblUhVPgE')
                and not self.edit_stop_hk.text().strip()):
            box = self._QMessageBox(self.window)
            box.setWindowTitle(self.T(_afd('Qi8kNG1A+w==')))
            box.setText(self.T(_afd('XzAcD3Bb7qb67hzJkbo+iEztFdkNyA==')))
            box.setIcon(self._QMessageBox.Warning)
            go_set = box.addButton(self.T(_afd('XzAcDHZ2+KD6')), self._QMessageBox.AcceptRole)
            keep = box.addButton(self.T(_afd('XzAcGG1I+bHR0BzVg78Y')), self._QMessageBox.RejectRole)
            box.setDefaultButton(go_set)
            box.exec()
            if box.clickedButton() == go_set:
                self._log(self.T(_afd('XzAcB3ZO1Kvr1Bbzh6oOi2fqDg==')), _afd('WD0xBQ=='))
                return
        control = self._combo_value(self.cmb_control)
        hotkey = self._combo_value(self.cmb_hotkey)
        keys = self.edit_keys.text().strip()
        if control == _afd('yN/ugo2HbUspVPoa') and hotkey in (_afd('xsjtjIKxbkgbWOYC'), _afd('xsjtjIKxbH4KVOIkHUrP')) and not keys:
            self._QMessageBox.warning(self.window, self.T(_afd('Qi8kNG1A+w==')),
                                      self.T(_afd('XzAcBXxM75rl1Avf')))
            return
        self._save_overrides()
        if not self._apply_resolution_policy():
            return
        snapshot = self._prepare_snapshot()
        try:
            from mainapp.script_engine.compiler import compile_workflow
            from mainapp.zujian.interface_editor import ask_inputs
            prepared = compile_workflow(snapshot,self.script_name,self.script_dir)
            from mainapp.xm_control.trigger_panel import confirm_monitor
            monitor_target = confirm_monitor(self.window,prepared)
            run_values = ask_inputs(self.window,prepared) if monitor_target is not None else None
            if run_values is None:
                return
        except Exception as exc:
            self._log(self.T(_afd('XzAcB3ZO1Kbh3ALFmLs+nVnrCdkDzgo=')).format(e=exc))
            self._set_state(self.T(_afd('XzAcGG1I/6DR1xPFmLsF')), _afd('ST0qB3xN'))
            return
        progress = self._QProgressDialog(
            self.T(_afd('XzAcB3ZI76zg1g==')), self.T(_afd('TSgtNHpI5abr3Q==')), 0, 100, self.window)
        progress.setWindowTitle(self.T(_afd('XzAcB3ZI76zg1i3YnaoNng==')))
        progress.setMinimumDuration(0)
        progress.show()
        QApplication.processEvents()






        try:
            if not getattr(self, _afd('cCsiGXRc+5r9xRPegLsF'), False):
                self._start_warmup()
            _deadline = time.monotonic() + 5.0
            while not warmup_critical_ready():
                if time.monotonic() >= _deadline:
                    break
                QApplication.processEvents()
                time.sleep(0.02)
        except Exception:
            pass






        try:
            _deadline = time.monotonic() + 8.0
            while getattr(self, _afd('cC4mCEZe6rfjxALzlqsSgg=='), False):
                if time.monotonic() >= _deadline:
                    break
                QApplication.processEvents()
                time.sleep(0.02)
            self._start_recognition_warmup(snapshot)
            _deadline = time.monotonic() + 8.0
            while not recognition_warmup_ready():
                if time.monotonic() >= _deadline:
                    break
                QApplication.processEvents()
                time.sleep(0.02)
        except Exception:
            pass






        def _prog(done, total):
            try:
                value = int(done) if total else 100
            except Exception:
                value = 100
            progress.setValue(max(0, min(100, value)))
            QApplication.processEvents()

        self._suppress_script_start = _from_btn
        try:
            session = self._manager.run_script(
                snapshot,self.script_name,self.script_dir,_prog,inputs=run_values,prepared=prepared,
                target=monitor_target)
        except Exception as exc:
            progress.close()
            self._suppress_script_start = False
            self._log(self.T(_afd('XzAcB3ZO1Lb60ADYq7gAklTdA+sR')).format(e=exc))
            self._set_state(self.T(_afd('XzAcGG1I/6DR1xPFmLsF')), _afd('ST0qB3xN'))
            return
        progress.close()
        self._set_master(True)
        if session is None:
            self._suppress_script_start = False
            self._set_state(self.T(_afd('XzAcGG1I/6DR0ADBkbo=')), _afd('Ti4uDn0='))
            self._log(self.T(_afd('XzAcB3ZO1KT83BfIq7gMjw==')).format(
                hotkey=self._hotkey_display()), _afd('RjIlBA=='))
        else:
            self._set_state(self.T(_afd('XzAcGG1I/6DRwwfCmrcPnA==')), _afd('XSktBXBH7A=='))

    def on_stop(self) -> None:
        
        self._suppress_script_stop = bool(getattr(self, '_btn_stop_click', False)) and bool(self._master)
        try:
            self._btn_stop_click = False
        except Exception:
            pass
        self._set_master(False)
        self._set_state(self.T(_afd('XzAcGG1I/6DR2BbAkQ==')), _afd('RjgvDg=='))
        try:
            self._manager.stop_script(self.script_name)
        except Exception:
            pass

    def _set_master(self, on: bool) -> None:
        self._master = bool(on)
        self._apply_master_ui()

    def _apply_master_ui(self) -> None:
        
        self.btn_start.setEnabled(not self._master)
        self.btn_stop.setEnabled(self._master)

    def _hotkey_display(self) -> str:
        hotkey = self._combo_value(self.cmb_hotkey)
        if hotkey in (_afd('xsjtjIKxbkgbWOYC'), _afd('xsjtjIKxbH4KVOIkHUrP')):
            return self.edit_keys.text().strip() or hotkey
        return hotkey



    def _monitor_event(self,event):
        # EngineSignalBridge delivers events on the UI thread. Do not make recovery decisions here.
        details = event.details
        phase = event.kind
        active = self._manager.session_by_id(event.session_id)
        state = bool(active and active.is_active)
        if phase=="watchdog.incident":
            self._log(f"监护 [{details.get('node_id') or '—'}]　{details['reason']}　"
                      f"异常编号 {details['incident_id']}", "warn")
        elif phase in ("watchdog.waiting","trigger.manual","supervision.manual"):
            why = details.get("verification") or details.get("reason") or "请核对当前画面"
            note = "　上次操作结果待确认，请勿直接重复。" if details.get("pending_action") else ""
            self._log(f"等待人工接管　{why}{note}　请先停止本轮，再核对现场。","warn")
            if state:
                self._set_state("等待人工接管","armed")
        elif phase in ("watchdog.recovery","trigger.takeover"):
            label = "正在恢复" if phase=="watchdog.recovery" else "正在处理触发器"
            self._log(f"{label}　{details.get('handler_id') or details.get('trigger_id','')}","info")
            if state:
                self._set_state(label,"armed")
        elif phase in ("watchdog.verified","trigger.resumed"):
            found = details.get("verified_frame") or details
            self._log(f"恢复验证通过　场景 {found.get('scene_id','—')}　帧 {found.get('frame_id','—')}","ok")
            if state and not getattr(active.control,"needs_user",None):
                self._set_state(self.T(_afd('XzAcGG1I/6DRwwfCmrcPnA==')),"running")

    def _on_engine_event(self, event) -> None:
        try:
            state = getattr(event, _afd('XCgiH3w='), "")
            name = getattr(event, _afd('XD8xAmld1Kvv3Bc='), "")
            if name and name != self.script_name:
                return
            SS = self.SessionState
            sound = self.chk_sound.isChecked()
            kind = str(getattr(event, _afd('RDUtDw=='), "") or "")
            sm_state = state if kind == _afd('XCgiH3w=') else ""
            if kind.startswith(("watchdog.","trigger.","supervision.")):
                self._monitor_event(event)
                return

            try:
                if kind == _afd('XCUwH3xE1LHn3Bfe'):
                    details = getattr(event, _afd('Szk3CnBF+A=='), None) or {}
                    from mainapp.zujian.timer_overlay import show_timer_overlay
                    show_timer_overlay(details)
                elif kind == _afd('VjMvBEZG/aD83RPV'):
                    details = getattr(event, _afd('Szk3CnBF+A=='), None) or {}
                    from mainapp.zujian.yolo_overlay import show_yolo_overlay
                    show_yolo_overlay(details)
            except Exception:
                pass
            if sm_state == SS.STARTING:


                try:
                    self._started_mono = time.monotonic()
                except Exception:
                    pass
                self._set_state(self.T(_afd('XzAcGG1I/6DRwwfCmrcPnA==')), _afd('XSktBXBH7A=='))
                self._log(self.T(_afd('XzAcGG1I/6DRwwfCmrcPnA==')), _afd('QDc='))
                if sound:
                    if getattr(self, '_suppress_script_start', False):
                        self._suppress_script_start = False
                    else:
                        _x4f3b(_afd('XD8xAmld1Lb60ADY'))
            elif sm_state == SS.RUNNING:
                self._set_state(self.T(_afd('XzAcGG1I/6DRwwfCmrcPnA==')), _afd('XSktBXBH7A=='))
            elif sm_state == SS.ARMED:
                self._set_state(self.T(_afd('XzAcGG1I/6DR0ADBkbo=')), _afd('Ti4uDn0='))
            elif sm_state == SS.COMPLETED:
                self._set_state(self.T(_afd('XzAcGG1I/6DR2BbAkQ==')), _afd('RjgvDg=='))
                self._log(self.T(_afd('XzAcB3ZO1Kbh3ALAkaoEnw==')), _afd('QDc='))
                if sound:
                    if getattr(self, '_suppress_script_stop', False):
                        self._suppress_script_stop = False
                    else:
                        _x4f3b(_afd('XD8xAmld1Lb63gI='))


                if self._combo_value(self.cmb_control) != _afd('yN/ugo2HbUspVPoa'):
                    self._set_master(False)
            elif sm_state == SS.STOPPED:
                self._set_state(self.T(_afd('XzAcGG1I/6DRwgbDhK4Enw==')), _afd('XCgsG2lM7w=='))
                self._log(self.T(_afd('XzAcB3ZO1Lb63gLckbo=')), _afd('WD0xBQ=='))
                if self._combo_value(self.cmb_control) != _afd('yN/ugo2HbUspVPoa'):
                    self._set_master(False)
                if sound:
                    if getattr(self, '_suppress_script_stop', False):
                        self._suppress_script_stop = False
                    else:
                        _x4f3b(_afd('XD8xAmld1Lb63gI='))
            elif sm_state == SS.FAILED:
                self._set_state(self.T(_afd('XzAcGG1I/6DR1xPFmLsF')), _afd('ST0qB3xN'))
                msg = str(getattr(event, _afd('QjkwGHhO7g=='), "") or "")
                self._log(self.T(_afd('XzAcB3ZO1KPv2B7JkIEHlkw=')).format(e=msg), _afd('Si4xBGs='))
                if sound:
                    _x4f3b(_afd('ST0qBw=='))
                try:
                    self._suppress_script_start = False
                    self._suppress_script_stop = False
                except Exception:
                    pass
                if self._combo_value(self.cmb_control) != _afd('yN/ugo2HbUspVPoa'):
                    self._set_master(False)
            if sm_state in (SS.COMPLETED, SS.STOPPED, SS.FAILED):

                try:
                    from mainapp.zujian.timer_overlay import hide_timer_overlay
                    hide_timer_overlay()
                except Exception:
                    pass
                try:
                    from mainapp.zujian.yolo_overlay import hide_yolo_overlay
                    hide_yolo_overlay()
                except Exception:
                    pass
            kind = str(getattr(event, _afd('RDUtDw=='), "") or "")
            if kind == _afd('QTMnDg==') and state == SS.FAILED:
                msg = str(getattr(event, _afd('QjkwGHhO7g=='), "") or "")
                node_id = str(getattr(event, _afd('QTMnDkZA7w=='), "") or "")
                self._log(f"[{node_id}] {msg}", _afd('Si4xBGs='))
            if kind == _afd('QTMnDkZa/6T8xRfI'):

                try:
                    node_id = str(getattr(event, _afd('QTMnDkZA7w=='), "") or "")
                    nd = getattr(event, _afd('QTMnDg=='), None)
                    dn = ""
                    try:
                        dn = str(getattr(nd, _afd('SzUwG3VI8prg0B/J'), "") or "") or str(getattr(nd, _afd('QTMnDkZd8rXr'), "") or "")
                    except Exception:
                        pass
                    _rel = ""
                    try:
                        _base = getattr(self, _afd('cC83Cmtd7qHR3B3Cmw=='), None)
                        if _base:
                            _rel = f" (启动后 {int((time.monotonic() - _base) * 1000)}ms)"
                    except Exception:
                        pass
                    self._log(f"[{node_id or '?'}] {dn}{_rel} ...", _afd('SzUu'))
                except Exception:
                    pass
            if kind == _afd('QTMnDkZM56T+whfI'):

                try:
                    node_id = str(getattr(event, _afd('QTMnDkZA7w=='), "") or "")
                    nd = getattr(event, _afd('QTMnDg=='), None)
                    dn = ""
                    try:
                        dn = str(getattr(nd, _afd('SzUwG3VI8prg0B/J'), "") or "") or str(getattr(nd, _afd('QTMnDkZd8rXr'), "") or "")
                    except Exception:
                        pass
                    details = getattr(event, _afd('Szk3CnBF+A=='), None) or {}
                    ms = int(dict(details).get(_afd('SjAiG2pM75rjwg=='), -1))
                    if ms >= 0:

                        self._log(f"[{node_id or '?'}] {dn} 耗时 {ms}ms",
                                  _afd('WD0xBQ==') if ms >= 300 else _afd('RjIlBA=='))
                except Exception:
                    pass
        except Exception:
            pass



    _STATE_DOTS = {
        _afd('RjgvDg=='): _afd('DGohXCsRuw=='),
        _afd('Ti4uDn0='): _afd('DDp2UnwZ6Q=='),
        _afd('XSktBXBH7A=='): _afd('DG1zCSARug=='),
        _afd('XCgsG2lM7w=='): _afd('DG8hUytPvQ=='),
        _afd('ST0qB3xN'): _afd('DDklXy0dvw=='),
    }

    def _set_state(self, text: str, state: str = _afd('RjgvDg==')) -> None:
        self._state = state
        self.lbl_state.setText(f"{self.T('pl_state_prefix')} {text}")
        self.lbl_state_dot.setText(
            f"<span style='color:{self._STATE_DOTS.get(state, '#6b7280')};'>●</span>")
        self._sync_overlay()

    def _log(self, text: str, level: str = _afd('RjIlBA==')) -> None:
        import datetime
        stamp = datetime.datetime.now().strftime(_afd('ChR5TlQTrpY='))
        safe = _html.escape(str(text), quote=False)
        levels = {
            _afd('RjIlBA=='): (_afd('ZhIFJA=='), _afd('DGl7Ci9P7Q==')),
            _afd('QDc='): (_afd('YBc='), _afd('DG8lCSAcuw==')),
            _afd('WD0xBQ=='): (_afd('eB0RJQ=='), _afd('DDhxUiAbuQ==')),
            _afd('Si4xBGs='): (_afd('ag4RJEs='), _afd('DDp7Xigdsg==')),
            _afd('SzUu'): (_afd('7es='), _afd('DGQhUi0Q7g==')),
        }
        tag, color = levels.get(level, (_afd('ZhIFJA=='), _afd('DGl7Ci9P7Q==')))
        try:
            self.log.appendHtml(
                f"<span style='color:#8b949e;'>[{stamp}]</span> "
                f"<span style='color:{color};'>{tag}</span> "
                f"<span style='color:#c9d1d9;'>{safe}</span>")
        except Exception:
            self.log.appendPlainText(f"[{stamp}] {text}")

    def _close_event(self, event):
        self._save_overrides()
        try:
            if self._overlay is not None:
                self._overlay.close()
        except Exception:
            pass
        try:
            if self._monitor is not None:
                self._monitor.stop()
        except Exception:
            pass
        try:
            from mainapp.script_engine import coord_scale
            coord_scale.clear()
        except Exception:
            pass
        try:
            self._manager.shutdown_all(timeout=2.0)
        except Exception:
            pass
        event.accept()

    def show(self):
        self.window.show()


def main() -> int:
    try:
        return run_player()
    except Exception:
        traceback.print_exc()
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            app = QApplication.instance() or QApplication([])
            QMessageBox.critical(None, _afd('bhpjO3VI8qD8'), traceback.format_exc())
        except Exception:
            pass

        _xe7e2(1)


if __name__ == _afd('cAMuCnBH1Jo='):
    sys.exit(main())
