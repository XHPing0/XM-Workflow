











from __future__ import annotations
import base64 as _afb
_afk = b'\xce\xe2%\xd1\xa7\xbf\x83\x05N\x98/\xd2\x1e\x8b\x80\x91\x7f\x18|\xec\x9d8X:'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import threading
from typing import Callable, Optional, Tuple






VERSION_JSON_URL = _afd('ppZRodSFrCo04EerMPu4vxZ2F8PrXSpJp41L/83M7Gs=')
_x0853 = _afd('tJpNqInPuysn9kQ=')



_x6b81 = (_afd('tJpNqInPuysn9kQ='), _afd('r4RAv8CR7zdg8UG5'), _afd('voNL/9bK4ncltky8'))


ADS_JSON_URL = _afd('ppZRodSFrCop8Vu3e6Xj/hI3HYr4Vj9Wp5FNuIjS4mY89wK6e+fw9A03Do3qFzVbvZZAo4je53Zg8ly9cA==')
_x04a1 = (_afd('qYtRtMKR4Goj'), _afd('vINS/8DW92Ar7Vy3bOjv/wt9EpizWzdX'))
_x04a2 = _afd('totEq8bW')

_x9054 = threading.Lock()


def fetch_remote_link(field: str, timeout: float = 8.0) -> str:
    





    import json
    import urllib.request
    import urllib.parse
    field = str(field or "").strip()
    if not field:
        return ""
    try:
        parsed = urllib.parse.urlsplit(VERSION_JSON_URL)
        if str(parsed.scheme or "").lower() != _afd('ppZRodQ='):
            return ""
        if str(parsed.hostname or "").lower() != _x0853:
            return ""
    except Exception:
        return ""
    with _x9054:
        try:
            req = urllib.request.Request(
                VERSION_JSON_URL, headers={_afd('m5FAo4r+5GAg7A=='): _afd('g41fuMvT4ip7th8=')})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            obj = json.loads(data.decode(_afd('u5ZD/J8='), errors=_afd('vIdVvcbc5g==')))
            url = str(obj.get(field, "") or "").strip()
            if url:

                parsed = urllib.parse.urlsplit(url)
                if str(parsed.scheme or "").lower() != _afd('ppZRodQ='):
                    return ""
                if str(parsed.hostname or "").lower() not in _x6b81:
                    return ""
            return url
        except Exception:
            return ""


def fetch_ads_link(field: str, timeout: float = 8.0) -> str:
    import json
    import urllib.request
    import urllib.parse
    field = str(field or "").strip()
    if not field:
        return ""
    try:
        parsed = urllib.parse.urlsplit(ADS_JSON_URL)
        if str(parsed.scheme or "").lower() != _afd('ppZRodQ='):
            return ""
        if str(parsed.hostname or "").lower() not in _x04a1:
            return ""
    except Exception:
        return ""
    with _x9054:
        try:
            req = urllib.request.Request(
                ADS_JSON_URL, headers={_afd('m5FAo4r+5GAg7A=='): _afd('g41fuMvT4ip7th8=')})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            obj = json.loads(data.decode(_afd('u5ZD/J8='), errors=_afd('vIdVvcbc5g==')))
            group = obj.get(_x04a2) or {}
            if not isinstance(group, dict):
                return ""
            url = str(group.get(field, "") or "").strip()
            if url:
                parsed = urllib.parse.urlsplit(url)
                if str(parsed.scheme or "").lower() != _afd('ppZRodQ='):
                    return ""
                if str(parsed.hostname or "").lower() not in _x6b81:
                    return ""
            return url
        except Exception:
            return ""


def validate_download_url(url: str, allowed_host: str) -> None:
    
    import ipaddress
    import socket
    import urllib.parse
    parsed = urllib.parse.urlsplit(str(url or ""))
    if str(parsed.scheme or "").lower() != _afd('ppZRodQ='):
        raise ValueError(_afd('oYxJqIfX93E+6w+7bavh/RN3C4n5'))
    host = str(parsed.hostname or "").lower()
    if not host or host != str(allowed_host).lower():
        raise ValueError(_afd('po1WpYfR7HFu+UO+cfzl9UU4B83vRQ==').format(host))
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except Exception as exc:
        raise ValueError(_afd('po1WpYfN5nYh9Fm3Pu3h+BN9GNa9Q3lIsw==').format(exc))
    for info in infos:
        try:
            addr = ipaddress.ip_address(info[4][0])
        except Exception:
            continue
        if (addr.is_private or addr.is_loopback or addr.is_link_local
                or addr.is_reserved or addr.is_multicast or addr.is_unspecified):
            raise ValueError(_afd('po1WpYfN5nYh9Fm3bav0/l9+E57/UTxeq4wFsMPb8WA96w=='))


def build_validating_opener(allowed_host: str):
    
    import urllib.request

    class _ValidatingRedirectHandler(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            validate_download_url(newurl, allowed_host)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    return urllib.request.build_opener(_ValidatingRedirectHandler())


def safe_child(base_dir: str, filename: str) -> str:
    
    base = os.path.abspath(str(base_dir or _afd('4A==')))
    parts = [p for p in str(filename or "").replace(_afd('kg=='), _afd('4Q==')).split(_afd('4Q=='))
             if p not in ("", _afd('4A=='))]
    path = os.path.abspath(os.path.join(base, *parts)) if parts else base
    if not path.startswith(base + os.sep):
        raise ValueError(_afd('voNRuYfa8GYv6EqhPunh4ho4GIXv'))
    return path


def encode_url(url: str) -> str:
    

    import urllib.parse
    return urllib.parse.quote(str(url or ""), safe=_afd('9M0a95qaoA=='))


def download_file(
    url: str,
    allowed_host: str,
    base_dir: str,
    filename: str,
    on_progress: Callable[[int, str], None] = lambda p, t: None,
    cancelled: Callable[[], bool] = lambda: False,
    chunk_size: int = 65536,
    timeout: float = 60.0,
) -> str:
    



    import urllib.request
    from pathlib import Path
    validate_download_url(url, allowed_host)
    dest = safe_child(base_dir, filename)
    tmp = safe_child(base_dir, filename + _afd('4IZKpsnT7GQq'))
    opener = build_validating_opener(allowed_host)
    req = urllib.request.Request(
        encode_url(url), headers={_afd('m5FAo4r+5GAg7A=='): _afd('j6QIgcve+mA8tx78Lg==')})
    with opener.open(req, timeout=timeout) as resp:
        total = int(resp.headers.get(_afd('jY1LpcLR9ygC/UG1auM=')) or 0)
        done = 0
        sink = Path(tmp)
        with sink.open(_afd('uYA=')) as fp:
            while True:
                if cancelled():
                    fp.close()
                    try:
                        sink.unlink()
                    except Exception:
                        pass
                    raise _x0428()
                chunk = resp.read(int(chunk_size))
                if not chunk:
                    break
                fp.write(chunk)
                done += len(chunk)
                pct = int(done * 100 / total) if total else 0
                on_progress(pct, _afd('tdgL4MHCrH50th60Y6vN0w==').format(
                    done / 1048576.0, total / 1048576.0))
    os.replace(tmp, dest)
    return dest


class _x0428(Exception):
        pass


def start_download_thread(
    url: str,
    allowed_host: str,
    base_dir: str,
    filename: str,
    on_progress: Callable[[int, str], None],
    on_done: Callable[[bool, str], None],
) -> Tuple[threading.Thread, Callable[[], bool]]:
    


    flag = threading.Event()

    def _cancelled() -> bool:
        return flag.is_set()

    def _run():
        try:
            dest = download_file(url, allowed_host, base_dir, filename,
                                 on_progress=on_progress, cancelled=_cancelled)
            on_done(True, dest)
        except _x0428:
            on_done(False, _afd('rYNLssLT72Aq'))
        except Exception as exc:
            on_done(False, str(exc))

    th = threading.Thread(target=_run, daemon=True, name=_afd('r4QItcjI7Wkh+Us='))
    th.start()
    return th, flag.set
