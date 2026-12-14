import base64 as _afb
_afk = b'w0}$\x9d\x02\xf1\t\xe0\x9c\x9b\x1d?\x08\xb6\xb6\x9a\xccDN\n\xdc\xed5'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from .wgc_capture import (
    capture_window,
    capture_window_client,
    capture_screen_region,
    is_wgc_available,
    shutdown_wgc_streams,
    ensure_stream_ready,
    _prewarm_stream_async as prewarm_stream_async,
)


def shutdown_wgc() -> None:
    shutdown_wgc_streams()


__all__ = [
    _afd('FFENUOhwlFaX9fV5UH8='),
    _afd('FFENUOhwlFaX9fV5UH/p1falISB+'),
    _afd('FFENUOhwlFaT/+l4WmbpxP+rLSFk'),
    _afd('HkMiU/phrmiW/fJxXmra0w=='),
    _afd('BFgIUPlthme/6/x+'),
    _afd('BFgIUPlthme/6/x+YHvCxP+tKT0='),
    _afd('B0IYU/xwnFaT6Ol4XmXp1+m1Ki0='),
    _afd('El4OUe9nrnqU7v58UlfE0/uoPQ=='),
]
