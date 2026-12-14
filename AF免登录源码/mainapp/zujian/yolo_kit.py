















from __future__ import annotations
import base64 as _afb
_afk = b"\xa4\xaa\xa6\x83\xe4\x99\xa05\x9d\xa1\xe2\x18\x0cT\xcay\xfa\x8f9'O\xc4)l"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ipaddress
import json
import os
import queue
import subprocess
import threading
import zipfile
from pathlib import Path
from typing import Callable, Dict, List, Optional


SETTING_KEY = _afd('/eXqzAE8N9EmFwqvo7F0/Q==')


JOB_SCRIPT_NAME = _afd('xcz5+ov1z2r3zoA2fC0=')


_x8f10 = __import__(_afd('1s8=')).compile(_afd('+NKX4bjC+wWwmNlFJg+LVKDuFF0S'))




def load_kit_path() -> str:
    
    try:
        from mainapp.zujian import app_settings
        return str(app_settings.load_settings().get(SETTING_KEY, "") or "").strip()
    except Exception:
        return ""


def save_kit_path(path: str) -> None:
    # 走 app_settings.update_setting (读-改-写): 自己拼一本字典再 save_settings
    # 是**整表覆盖**, 手里那份旧了就会把别人刚存的设置一起写回去。
    try:
        from mainapp.zujian import app_settings
        app_settings.update_setting(SETTING_KEY, str(path or "").strip())
    except Exception:
        pass


def find_kit_python(root: str) -> Optional[str]:
    
    root = str(root or "").strip()
    if not root:
        return None
    for cand in (os.path.join(root, _afd('1NPS64v3jlDlxA==')),
                 os.path.join(root, _afd('1NPS64v3'), _afd('1NPS64v3jlDlxA==')),
                 os.path.join(root, _afd('3cXK7LvyyUE='), _afd('1NPS64v3jlDlxA=='))):
        try:
            if os.path.isfile(cand):
                return cand
        except Exception:
            continue
    return None


def _x8ae5(root: str, sub: str) -> str:
    

    root = str(root or "")
    d = os.path.join(root, sub)
    if os.path.isdir(d):
        return d
    return os.path.join(root, _afd('3cXK7LvyyUE='), sub)


def kit_weights_dir(root: str) -> str:
    return _x8ae5(root, _afd('08/P5Izt0w=='))


def kit_fonts_dir(root: str) -> str:
    return _x8ae5(root, _afd('wsXI95c='))


def list_base_weights(root: str) -> List[str]:
    
    d = kit_weights_dir(root)
    out: List[str] = []
    try:
        for n in os.listdir(d):
            if n.lower().endswith(_afd('itrS')) and os.path.basename(n) == n:
                out.append(n)
    except Exception:
        return []
    return sorted(out)


def _x0dc2() -> List[str]:
    




    dirs: List[str] = []
    try:
        from mainapp.zujian.driver_setup import exe_anchor_dirs
        dirs = [str(d) for d in (exe_anchor_dirs() or []) if str(d or "")]
    except Exception:
        dirs = []
    if not dirs:
        try:
            if getattr(sys, _afd('wtjJ+YH3'), False):
                dirs = [os.path.dirname(os.path.abspath(sys.executable))]
        except Exception:
            dirs = []
    seen = set()
    out: List[str] = []
    for d in dirs:
        if d and d not in seen:
            seen.add(d)
            out.append(d)
    return out


def locate_job_script() -> Optional[str]:
    





    here = os.path.dirname(os.path.abspath(__file__))
    cands = [
        os.path.join(os.path.dirname(here), _afd('6MPE'), JOB_SCRIPT_NAME),
    ]
    for exe_dir in _x0dc2():
        cands.append(os.path.join(exe_dir, _afd('ycvP7YXp0A=='), _afd('6MPE'), JOB_SCRIPT_NAME))
        cands.append(os.path.join(exe_dir, _afd('6MPE'), JOB_SCRIPT_NAME))
    for c in cands:
        try:
            if os.path.isfile(c):
                return c
        except Exception:
            continue
    return None


import sys




def check_kit(root: str, timeout: float = 240.0) -> Dict[str, object]:
    



    py = find_kit_python(root)
    if not py:
        return {_afd('y8E='): False, _afd('wM/S4o31'): _afd('ysX5853tyFrz')}
    runner = KitJob(py)
    res = runner.run_sync({_afd('x8fC'): _afd('1NjJ4YE=')}, timeout=timeout)
    if not res.get(_afd('y8E=')):
        err = str(res.get(_afd('wdjU7JY=')) or "")
        if _afd('0MXU4Iy5yVjtzpBsLDKrEJbqXQ==') in err:
            return {_afd('y8E='): False, _afd('1NPS64v3'): py, _afd('wM/S4o31'): _afd('ysX594vrw10=')}
        if _afd('0cbS8YX12UH0wpE4ZTm6Foj7GUEurUUJwA==') in err:
            return {_afd('y8E='): False, _afd('1NPS64v3'): py, _afd('wM/S4o31'): _afd('ysX59ojt0lTx2JZxbyc=')}
        return {_afd('y8E='): False, _afd('1NPS64v3'): py, _afd('wM/S4o31'): err[:300] or _afd('1NjJ4YHGxlT0zYd8')}
    return {_afd('y8E='): True, _afd('1NPS64v3'): py,
            _afd('0MXU4Iw='): str(res.get(_afd('0MXU4Iw=')) or ""),
            _afd('0cbS8YX12UH0wpE='): str(res.get(_afd('0cbS8YX12UH0wpE=')) or ""),
            _afd('x9/C4g=='): bool(res.get(_afd('x9/C4g=='))),
            _afd('wM/Q6of8'): str(res.get(_afd('wM/Q6of8')) or _afd('5/rz')),
            _afd('wM/S4o31'): _afd('y8E=')}




class KitJob:
    







    def __init__(self, kit_python: str):
        self.python = str(kit_python or "")
        self.proc: Optional[subprocess.Popen] = None
        self._events: List[dict] = []
        self._result: Dict[str, object] = {}
        self._done_event = threading.Event()
        self._cancelled = False



    def run_sync(self, job: dict, timeout: float = 120.0,
                 on_log: Optional[Callable[[str], None]] = None) -> Dict[str, object]:
        self.start(job, on_log=on_log)
        if not self._done_event.wait(timeout=timeout):
            self.cancel()
            return {_afd('y8E='): False, _afd('wdjU7JY='): _afd('0MPL5ovs1A==')}
        return self.result()



    def start(self, job: dict,
              on_event: Optional[Callable[[dict], None]] = None,
              on_log: Optional[Callable[[str], None]] = None) -> bool:
        script = locate_job_script()
        if not script:
            self._result = {_afd('y8E='): False, _afd('wdjU7JY='): _afd('zsXEo5f60lzt1cJ1ZSe5EJTo')}
            self._done_event.set()
            return False
        if not self.python or not os.path.isfile(self.python):
            self._result = {_afd('y8E='): False, _afd('wdjU7JY='): _afd('z8PSo5Tg1F3yz8J1ZSe5EJTo')}
            self._done_event.set()
            return False
        try:
            self.proc = subprocess.Popen(
                [self.python, _afd('ieg='), script],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.path.dirname(script),
                env=_x86ba(),
                creationflags=getattr(subprocess, _afd('5/jjwrDc/3vS/rVRQhCFLg=='), 0),
            )
        except Exception as exc:
            self._result = {_afd('y8E='): False, _afd('wdjU7JY='): _afd('19rH9Iq5xlT0zYd8NnTvCw==') % exc}
            self._done_event.set()
            return False

        out_q: _afd('1d/D9oG38UD41IdDQyS+EJXhWEsUt10e+fc=') = queue.Queue()
        err_q: _afd('1d/D9oG38UD41IdDQyS+EJXhWEsUt10e+fc=') = queue.Queue()
        threading.Thread(target=_x11ed, args=(self.proc.stdout, out_q),
                         daemon=True, name=_afd('xcyL+ov1zxj3zoA1YyG+')).start()
        threading.Thread(target=_x11ed, args=(self.proc.stderr, err_q),
                         daemon=True, name=_afd('xcyL+ov1zxj3zoA1aSa4')).start()
        try:
            self.proc.stdin.write(json.dumps(job, ensure_ascii=False).encode(_afd('0d7Artw=')))
            self.proc.stdin.close()
        except Exception:
            pass

        def _drain():
            pipes_alive = True
            while pipes_alive:
                pipes_alive = False
                try:
                    while True:
                        line = out_q.get_nowait()
                        if line is None:
                            continue
                        self._handle_stdout_line(line, on_event, on_log)
                except queue.Empty:
                    pass
                try:
                    while True:
                        line = err_q.get_nowait()
                        if line is None:
                            continue
                        if on_log is not None:
                            try:
                                on_log(line)
                            except Exception:
                                pass
                except queue.Empty:
                    pass
                if self.proc.poll() is None:
                    pipes_alive = True
                    self._done_event.wait(0.1)

            for _ in range(50):
                pending = False
                try:
                    while True:
                        line = out_q.get_nowait()
                        if line is None:
                            continue
                        pending = True
                        self._handle_stdout_line(line, on_event, on_log)
                except queue.Empty:
                    pass
                try:
                    while True:
                        line = err_q.get_nowait()
                        if line is None:
                            continue
                        pending = True
                        if on_log is not None:
                            try:
                                on_log(line)
                            except Exception:
                                pass
                except queue.Empty:
                    pass
                if not pending:
                    break
                self._done_event.wait(0.05)
            if self._result:


                pass
            elif self._cancelled:
                self._result = {_afd('y8E='): False, _afd('wdjU7JY='): _afd('x8vI4IH1zFD5')}
            else:
                code = self.proc.poll()
                self._result = {_afd('y8E='): code == 0, _afd('wdjU7JY='): "" if code == 0
                                else _afd('wdLP98T6z1H4gcdr') % code}
            self._done_event.set()

        threading.Thread(target=_drain, daemon=True, name=_afd('xcyL+ov1zxj3zoA1aCarEJQ=')).start()
        return True

    def _handle_stdout_line(self, line: str,
                            on_event: Optional[Callable[[dict], None]] = None,
                            on_log: Optional[Callable[[str], None]] = None) -> None:
        s = line.strip()
        if s.startswith(_afd('5OrnxcQ=')):
            try:
                obj = json.loads(s[5:])
            except Exception:
                obj = None
            if isinstance(obj, dict):
                if obj.get(_afd('0NPW5g==')) in (_afd('wMXI5g=='), _afd('wdjU7JY=')):
                    self._result = dict(obj)
                    self._result[_afd('y8E=')] = bool(obj.get(_afd('y8E=')))
                if on_event is not None:
                    try:
                        on_event(obj)
                    except Exception:
                        pass
                return



        if s:
            self._events.append({_afd('0NPW5g=='): _afd('yMXB'), _afd('0M/e9w=='): s})
            if on_log is not None:



                text = s.split(_afd('qQ=='))[-1].strip() if _afd('qQ==') in s else s
                if _x8f10.search(text):
                    text = _x8f10.sub("", text).strip()
                if text:
                    try:
                        on_log(text)
                    except Exception:
                        pass

    def cancel(self) -> None:
        





        proc = self.proc
        if proc is not None:
            try:
                if proc.poll() is not None:



                    return
            except Exception:
                pass
        self._cancelled = True
        if proc is None:
            return
        self._kill_process_tree(proc)
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except Exception:
                    proc.kill()
        except Exception:
            pass

    @staticmethod
    def _kill_process_tree(proc) -> None:
        
        try:
            pid = str(int(proc.pid))
        except Exception:
            return
        if os.name == _afd('yt4='):
            try:
                subprocess.run(
                    [_afd('0MvV6I/wzFk='), _afd('i+w='), _afd('i/4='), _afd('i/rvxw=='), pid],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=15,
                    creationflags=getattr(subprocess, _afd('5/jjwrDc/3vS/rVRQhCFLg=='), 0))
            except Exception:
                pass
            return
        try:
            import signal
            os.killpg(os.getpgid(int(pid)), signal.SIGTERM)
        except Exception:
            pass

    def wait(self, timeout: Optional[float] = None) -> bool:
        return self._done_event.wait(timeout=timeout)

    def result(self) -> Dict[str, object]:
        return dict(self._result or {_afd('y8E='): False, _afd('wdjU7JY='): _afd('ysWG8YHq1Vnp')})


def _x11ed(pipe, q: _afd('1d/D9oG38UD41IdDQyS+EJXhWEsUt10e+fc=')) -> None:
    try:
        for raw in iter(pipe.readline, b""):
            try:
                q.put(raw.decode(_afd('0d7Artw='), errors=_afd('1s/W74X6xQ==')).rstrip(_afd('qaA=')))
            except Exception:
                continue
    except Exception:
        pass
    finally:
        try:
            pipe.close()
        except Exception:
            pass


def _x86ba() -> Dict[str, str]:
    env = dict(os.environ)
    env[_afd('9PPyy6vX6XrY76FXSB2EPg==')] = _afd('0d7Artw=')
    env[_afd('9PPyy6vX8HTJ6Q==')] = ""
    env.pop(_afd('9PPyy6vX6HrQ5A=='), None)
    env[_afd('6frqwaXa63DT5Q==')] = _afd('5c3B')
    env[_afd('7+f23KDM8HnU4qNMSQuGMLjQdmw=')] = _afd('8Pjzxg==')
    return env




def validate_download_url(url: str) -> None:
    

    import socket
    import urllib.parse
    parsed = urllib.parse.urlsplit(str(url or ""))
    scheme = str(parsed.scheme or "").lower()
    if scheme not in (_afd('zN7S8w=='), _afd('zN7S85c=')):
        raise ValueError(_afd('y8TK+sTx1EHtjopseCS5WZP8GUYjqEYbwc4='))
    host = str(parsed.hostname or "").lower()
    if not host:
        raise ValueError(_afd('wcfW9525yFru1Q=='))
    port = parsed.port or (443 if scheme == _afd('zN7S85c=') else 80)
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except Exception as exc:
        raise ValueError(_afd('zMXV98TrxUbyzZR9LDKrEJbqXR1v4Vs=') % (exc,))
    for info in infos:
        try:
            addr = ipaddress.ip_address(info[4][0])
        except Exception:
            continue
        if (addr.is_private or addr.is_loopback or addr.is_link_local
                or addr.is_reserved or addr.is_multicast or addr.is_unspecified):
            raise ValueError(_afd('zMXV98TrxUbyzZR9f3S+FtrpVlUtrU0IwcSG4oD90lDu0g=='))


def download_zip(url: str, dest_path: str,
                 on_progress: Callable[[int, int], None] = lambda d, t: None,
                 should_cancel: Callable[[], bool] = lambda: False,
                 chunk_size: int = 1 << 20,
                 timeout: float = 60.0) -> str:
    


    import urllib.request
    dest = os.path.normpath(str(dest_path or ""))
    folder = os.path.dirname(dest)
    if not folder or not dest.startswith(os.path.normpath(folder) + os.sep):
        raise ValueError(_afd('xsvCo4D800G90YNsZA=='))
    leaf = os.path.basename(dest)
    if leaf in ("", _afd('ig=='), _afd('ioQ=')):
        raise ValueError(_afd('xsvCo4D800G9x4t0aXSkGJfq'))

    class _SafeRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            validate_download_url(newurl)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(_SafeRedirect)
    validate_download_url(url)
    tmp = os.path.join(folder, leaf + _afd('is7J9Ir1z1T5'))
    req = urllib.request.Request(str(url), headers={_afd('8dnD8cnYx1Dz1Q=='): _afd('5eyLxoDw1FrvjtM2PA==')})
    with opener.open(req, timeout=timeout) as resp:
        total = int(resp.headers.get(_afd('58XI94H31BjRxIx/eDw=')) or 0)
        done = 0
        sink = Path(tmp)
        with sink.open(_afd('08g=')) as fp:
            while True:
                if should_cancel():
                    fp.close()
                    try:
                        sink.unlink()
                    except Exception:
                        pass
                    raise RuntimeError(_afd('x8vI4IH1zFD5'))
                chunk = resp.read(int(chunk_size))
                if not chunk:
                    break
                fp.write(chunk)
                done += len(chunk)
                on_progress(done, total)
    os.replace(tmp, dest)
    return dest


def safe_extract_zip(zip_path: str, dest_dir: str,
                     on_progress: Callable[[int, int], None] = lambda d, t: None,
                     should_cancel: Callable[[], bool] = lambda: False) -> int:
    
    src = os.path.normpath(str(zip_path or ""))
    dest = os.path.normpath(str(dest_dir or ""))
    if not os.path.isfile(src):
        raise ValueError(_afd('3sPWo4nw00b0z4U='))
    os.makedirs(dest, exist_ok=True)
    count = 0
    with zipfile.ZipFile(src, _afd('1g==')) as zf:
        members = zf.infolist()
        total = len(members)
        for info in members:
            if should_cancel():
                raise RuntimeError(_afd('x8vI4IH1zFD5'))
            name = info.filename
            parts = [p for p in str(name).replace(_afd('+A=='), _afd('iw==')).split(_afd('iw==')) if p not in ("", _afd('ig=='))]
            if not parts:
                continue
            if any(p == _afd('ioQ=') for p in parts):
                continue
            target = os.path.normpath(os.path.join(dest, *parts))
            if not target.startswith(os.path.normpath(dest) + os.sep):
                continue
            if info.is_dir():
                os.makedirs(target, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with zf.open(info) as member_fp:
                    data = member_fp.read()
                Path(target).write_bytes(data)
            count += 1
            on_progress(count, total)
    return count








DL_PAGE_OK = _afd('y8E=')


DL_PAGE_NO_URL = _afd('ysX59pb1')
DL_PAGE_OPEN_FAIL = _afd('y9rD7bv/wVzx')








def open_download_page() -> str:
    






    url = ""
    try:
        from mainapp.zujian.net_download import fetch_ads_link
        url = str(fetch_ads_link(_afd('3cXK7Lvs0lk=')) or "").strip()
    except Exception:
        url = ""
    if not url:
        return DL_PAGE_NO_URL
    try:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url))
        return DL_PAGE_OK
    except Exception:
        return DL_PAGE_OPEN_FAIL
