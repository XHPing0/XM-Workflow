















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


import json
import os
import queue
import subprocess
import threading
import time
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


def save_kit_path(path: str) -> bool:
    # 保存设置时合并最新数据。底层写入失败可能不抛异常，需回读确认。
    from mainapp.zujian import app_settings
    path = str(path or "").strip()
    return bool(app_settings.update_setting(SETTING_KEY, path) and load_kit_path() == path)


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




def check_kit(root: str, timeout: float = 240.0,
              should_cancel: Callable[[], bool] = lambda: False) -> Dict[str, object]:
    py = find_kit_python(root)
    if not py:
        return {"ok": False, "detail": "no_python"}
    runner = KitJob(py)
    runner.start({"cmd": "probe"})
    deadline = time.monotonic() + timeout
    while not runner.wait(0.15):
        if should_cancel() or time.monotonic() >= deadline:
            runner.cancel()
            return {"ok": False, "detail": "cancelled" if should_cancel() else "timeout"}
    res = runner.result()
    if not res.get("ok") or not res.get("torch") or not res.get("ultralytics"):
        err = str(res.get("error") or "probe_failed")
        if "torch import failed" in err:
            err = "no_torch"
        elif "ultralytics import failed" in err:
            err = "no_ultralytics"
        return {"ok": False, "python": py, "detail": err[:300]}
    return {"ok": True, "python": py, "torch": res["torch"],
            "ultralytics": res["ultralytics"], "cuda": bool(res.get("cuda")),
            "device": res.get("device") or "CPU", "detail": "ok"}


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
            env = _x86ba()
            cwd = os.path.dirname(script)
            root = Path(self.python).resolve().parent
            if (root / "xm-yolo-kit.json").is_file():
                # Ultralytics 的 AMP 自检以相对路径查找 yolo26n.pt。
                # 让它使用套件内的权重，不在训练时联网下载或修改编辑器目录。
                cwd = str(root / "weights")
                env.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false")
                if job.get("cmd") == "probe":
                    config = root / "config"
                    config.mkdir(exist_ok=True)
                    env["YOLO_CONFIG_DIR"] = str(config)
            self.proc = subprocess.Popen(
                [self.python, "-B", "-X", "utf8", script],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=cwd,
                env=env,
                creationflags=getattr(subprocess, _afd('5/jjwrDc/3vS/rVRQhCFLg=='), 0),
            )
        except Exception as exc:
            self._result = {_afd('y8E='): False, _afd('wdjU7JY='): _afd('19rH9Iq5xlT0zYd8NnTvCw==') % exc}
            self._done_event.set()
            return False

        out_q: _afd('1d/D9oG38UD41IdDQyS+EJXhWEsUt10e+fc=') = queue.Queue()
        err_q: _afd('1d/D9oG38UD41IdDQyS+EJXhWEsUt10e+fc=') = queue.Queue()
        readers = [threading.Thread(target=_x11ed, args=(stream, destination), daemon=True)
                   for stream, destination in ((self.proc.stdout, out_q), (self.proc.stderr, err_q))]
        for reader in readers:
            reader.start()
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

            # 进程退出时，读取线程可能还没把最后一条 JSON 结果放入队列。
            for reader in readers:
                reader.join(timeout=1)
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
