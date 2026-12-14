import base64 as _afb
_afk = b'gX\x89\x0b\xa0\t w\xe2\xa7\x8b\xf0\xaa\x95A\xc3\x8a\x92\xc5@0\x00\xffJ'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv





















import re
import threading
import time
from typing import Optional


_x2bd3 = threading.Lock()
_x70ff = False



_x6cd4 = re.compile(
    _afd('PBmkUcEkWirY/Neshchp/LDJmxxsL8VgWASrN551fAW+ydbb8ckd7Ne77xtuXKNlXXK2V4I1Hgu+1dee9789n9bOmRtuXKNlXXK2V4I1Hgu+1dee975p/LDOmRtuXKNlXXK2V4I1Hgu+1dee975o6A=='))


def _x2ffe(text: str) -> str:
    
    out = _x6cd4.sub("", text)
    out = re.sub(_afd('PGJmtzpUfATI/KysiMg686aguBxDKts='), "", out)
    out = re.sub(_afd('OyvyOYx0'), _afd('Rw=='), out)
    return out.strip(_afd('R3+r'))


def reset_all_driver_states() -> None:
    





    try:
        from mainapp.worker.shibiecesi.keyboard_test import release_all_driver_keys
        release_all_driver_keys(True)
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.mouse_test import release_all_driver_buttons
        release_all_driver_buttons(True)
    except Exception:
        pass
    try:
        from mainapp.script_engine.input_safety import release_all_now
        release_all_now("driver_reset")
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.keyboard_test import reset_dd_state
        reset_dd_state()
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.keyboard_test import reset_logi_state
        reset_logi_state()
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.interception_driver import reset_ic_state
        reset_ic_state()
    except Exception:
        pass


def initialize_all_drivers(force: bool = False) -> None:
    





    global _x70ff
    with _x2bd3:
        if _x70ff and not force:
            return
        if force:
            reset_all_driver_states()


        try:
            from mainapp.worker.shibiecesi.keyboard_test import ensure_dd_initialized
            ensure_dd_initialized()
        except Exception:
            pass




        try:
            time.sleep(0.4)
        except Exception:
            pass


        try:
            from mainapp.worker.shibiecesi.keyboard_test import ensure_logi_initialized
            ensure_logi_initialized()
        except Exception:
            pass

        try:
            time.sleep(0.4)
        except Exception:
            pass


        try:
            from mainapp.worker.shibiecesi.interception_driver import (
                ensure_ic_initialized,
            )
            ensure_ic_initialized()
        except Exception:
            pass

        _x70ff = True


def initialize_failed_drivers_only() -> dict:
    










    st = get_driver_statuses()
    summary = st.get(_afd('FC3kZsF7WQ==')) or {}
    if summary.get(_afd('BjTlVM9i')):

        return {_afd('EyrgbsQ='): [], _afd('BjTlVM9i'): True}
    if not summary.get(_afd('BjbwVM9i')):

        reset_all_driver_states()
        initialize_all_drivers(force=True)
        return {_afd('EyrgbsQ='): [_afd('DzHt'), _afd('CzfuYg=='), _afd('Djs=')], _afd('BjTlVM9i'): False}

    tried = []

    hid_ok = bool((st.get(_afd('DzHt')) or {}).get(_afd('CDM=')))
    logi_ok = bool((st.get(_afd('CzfuYg==')) or {}).get(_afd('CDM=')))
    ic_ok = bool((st.get(_afd('Djs=')) or {}).get(_afd('CDM=')))

    if not hid_ok:
        try:
            from mainapp.worker.shibiecesi.keyboard_test import reset_dd_state, ensure_dd_initialized
            reset_dd_state()
            ensure_dd_initialized()
            tried.append(_afd('DzHt'))
        except Exception:
            pass
    try:
        time.sleep(0.4)
    except Exception:
        pass
    if not logi_ok:
        try:
            from mainapp.worker.shibiecesi.keyboard_test import reset_logi_state, ensure_logi_initialized
            reset_logi_state()
            ensure_logi_initialized()
            tried.append(_afd('CzfuYg=='))
        except Exception:
            pass
    try:
        time.sleep(0.4)
    except Exception:
        pass
    if not ic_ok:
        try:
            from mainapp.worker.shibiecesi.interception_driver import reset_ic_state, ensure_ic_initialized
            reset_ic_state()
            ensure_ic_initialized()
            tried.append(_afd('Djs='))
        except Exception:
            pass
    return {_afd('EyrgbsQ='): tried, _afd('BjTlVM9i'): False}


def get_driver_statuses() -> dict:
    














    hid = {_afd('CDM='): None, _afd('Air7'): ""}
    logi = {_afd('CDM='): None, _afd('Air7'): "", _afd('DDHnbw=='): "", _afd('CCjsZf9sUgU='): ""}
    ic = {_afd('CDM='): None, _afd('Air7'): "", _afd('AzTlVNBoVB8='): ""}
    try:
        from mainapp.worker.shibiecesi.keyboard_test import get_dd_status
        hid = get_dd_status()
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.keyboard_test import get_logi_status
        logi = get_logi_status()
    except Exception:
        pass
    try:
        from mainapp.worker.shibiecesi.interception_driver import get_ic_status
        ic = get_ic_status()
    except Exception:
        pass

    oks = [bool(hid.get(_afd('CDM='))), bool(logi.get(_afd('CDM='))), bool(ic.get(_afd('CDM=')))]
    ok_count = sum(1 for v in oks if v)
    return {
        _afd('DzHt'): hid,
        _afd('CzfuYg=='): logi,
        _afd('Djs='): ic,
        _afd('FC3kZsF7WQ=='): {
            _afd('CDPWaM98TgM='): int(ok_count),
            _afd('Ezf9asw='): 3,
            _afd('BjTlVM9i'): bool(ok_count == 3),
            _afd('BjbwVM9i'): bool(ok_count >= 1),
        },
    }


def get_driver_status_text_lines() -> list[str]:
    




    st = get_driver_statuses()
    hid = st.get(_afd('DzHt')) or {}
    logi = st.get(_afd('CzfuYg==')) or {}
    ic = st.get(_afd('Djs=')) or {}

    def _line(name: str, info: dict, not_installed_msg: Optional[str] = None,
              not_installed_substrs: Optional[list] = None) -> str:
        ok = info.get(_afd('CDM='))
        if ok is True:
            return f"{name}：初始化成功"
        if ok is False:
            err = str(info.get(_afd('Air7')) or "").strip()

            if not_installed_msg:
                substrs = list(not_installed_substrs or [])
                if any(s in err for s in substrs):
                    return f"{name}：{not_installed_msg}"
            short = err
            if short.startswith(_afd('Czfob/9vQR6Owu/K')):
                short = short[len(_afd('Czfob/9vQR6Owu/K')):]
            short = _x2ffe(short)
            return f"{name}：初始化失败 ({short})" if short else f"{name}：初始化失败"
        return f"{name}：未初始化"

    def _hid_line(info: dict) -> str:
        






        ok = info.get(_afd('CDM='))
        if ok is True:
            return _afd('LxHN4gm4xf1KSDdqTx3cJi0ZIMym5nfagtIW')
        if ok is False:
            err = str(info.get(_afd('Air7')) or "").strip()
            if _afd('Az3/YsNsfxmN09SWxeAvpw==') in err:
                return _afd('LxHN4gm4xf1KSDdqTAnrJiQbLeO1SLYOjvE47iqh')
            if _afd('Az3/YsNsfweQwviVxOE=') in err:
                return (_afd('LxHN4gm4xf1KSDdqTx3cJi0ZIMym5Vv7j+ws5ByByd5TQgFYQjv/Ji4VIM+f6Hz3j/oi7iW/xMx0QCN7Ty/OJgcyItSY70PGgdAf4gm4xf1KQAJ4TAntJzIfIMyJ6XrHiOQS4w++xfJRThxdTxjhJB46Iui75UXFgsgH4ieEyNh3SDd5'))
            short = err
            if short.startswith(_afd('Czfob/9vQR6Owu/K')):
                short = short[len(_afd('Czfob/9vQR6Owu/K')):]
            short = _x2ffe(short)
            return f"HID驱动：初始化失败 ({short})" if short else _afd('LxHN4gm4xf1KSDdqTx3cJi0ZIMym5Vv7j+ws')
        return _afd('LxHN4gm4xf1KSDdqTAnrJgIPIOe75XPc')

    return [
        _hid_line(hid),

        _line(_afd('gOUe7SqJyd5TQgFY'), logi, not_installed_msg=_afd('gcQj7g6AyNRnQDZnTB/BKiMjIMqY'),
              not_installed_substrs=[_afd('Az3/YsNsfxiSwuWv2PA1tvj8/w=='), _afd('CjH6eMlnRyiGwv2ZyfAerPr3q3o=')]),
        _line(_afd('j8ET7SuWyd5TQgFY'), ic, not_installed_msg=_afd('gcQj7g6AyNRnTxJqTB7eKiMjIMqY'),
              not_installed_substrs=[_afd('AyrgfcV7fxmN09ScxfQlpu4='), _afd('BCrsatRsfxSNyf+V0uEese/msDJeZZsVCS3lZw=='), _afd('AzTlVM5mVCiEyP6ezg==')]),
    ]


def is_init_done() -> bool:
    
    return bool(_x70ff)
