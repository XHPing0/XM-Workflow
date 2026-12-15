



























from __future__ import annotations
import base64 as _afb
_afk = b'\n\xef\x94.\xc1\xe5(f\xbeh$\xce-=\xeew})\xd4^n\xa054'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import atexit
import codecs
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from mainapp.zujian.lang_table import t as L

def _x573b() -> str:
    







    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    probe = os.path.join(root, _afd('eoP1V6SX'), _afd('eoP1V6SXdwvfAUrgXUQ='))
    if os.path.isfile(probe):
        return root
    try:
        base = os.path.dirname(os.path.abspath(sys.argv[0]))
    except Exception:
        base = ""
    for cand in (base, os.getcwd()):
        if cand and os.path.isfile(os.path.join(cand, _afd('eoP1V6SX'), _afd('eoP1V6SXdwvfAUrgXUQ='))):
            return cand
    return root


def _xd5e8() -> str:
    
    try:
        base = os.path.dirname(os.path.abspath(sys.argv[0]))
    except Exception:
        base = ""
    for cand in (base, os.getcwd()):
        if cand and os.path.isdir(os.path.join(cand, _afd('Z479QKCVWA=='), _afd('Rob2'))):
            return cand
    return base or os.getcwd()







try:
    from mainapp.zujian.src_vault import BUNDLE_NAME as _BUNDLE_NAME
    from mainapp.zujian.src_vault import KEY as _BUNDLE_KEY
except Exception:
    _BUNDLE_NAME, _BUNDLE_KEY = _afd('Z479QKCVWDnNGkfgT1SA'), b""

_xcb15 = _xd5e8()
_xc111 = os.path.join(_xcb15, _afd('Y4z7QLI='), _afd('4lI7ynpTzf0AjoRJA1SNGA=='))
_xc53c = os.path.join(_xcb15, _afd('Z479QKCVWA=='), _afd('Rob2'))
_xcd92 = os.path.join(_xc53c, _afd('WI7kR6WqazSTWwr6Awg='), _afd('epbgRq6L'))


_xd1bd = os.path.join(_xc53c, _afd('eYf9TK6OTQjNHVS+Qk+a'))

_x3916: Dict[str, str] = {_afd('eID7Wg=='): "", _afd('foLk'): ""}


def _unpack_source_bundle(bundle_path: str) -> str:
    
    import io as _io
    import json as _json
    import tempfile as _tempfile
    import zipfile as _zipfile

    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

    with open(bundle_path, _afd('eI0=')) as fp:
        if fp.read(7) != b"AFSRC1\n":
            raise ValueError(_afd('7FUEyWFkzeo7joRyyIFhk8WkMfHXgB3TtlVxnlDFaSDtOmf/DdhKw1Q='))
        hlen = int.from_bytes(fp.read(4), _afd('ZobgWq2A'))
        header = _json.loads(fp.read(hlen).decode(_afd('f5vyA/k=')))
        ct = fp.read()
    nonce = bytes.fromhex(header[_afd('ZID6TaQ=')])
    aad = str(header[_afd('a47w')]).encode(_afd('f5vyA/k='))
    payload = ChaCha20Poly1305(bytes(_BUNDLE_KEY)).decrypt(nonce, ct, aad)

    tmp = _tempfile.mkdtemp(prefix=_afd('a4nnXKK6'))
    with _zipfile.ZipFile(_io.BytesIO(payload)) as zf:
        zf.extractall(tmp)
    _x3916[_afd('foLk')] = tmp
    return tmp


def _src_root(on_log: Callable[[str], None] = lambda s: None) -> str:
    
    if _x3916[_afd('eID7Wg==')]:
        return _x3916[_afd('eID7Wg==')]
    bundle = os.path.join(_xcb15, _BUNDLE_NAME)
    if _BUNDLE_KEY and os.path.isfile(bundle):
        try:
            root = _unpack_source_bundle(bundle)
            on_log(_afd('UZzmTZzFztwuj4RPyLFrksqbPPnNRZqy714By31lEkbFFQTmVkDOk8WDMsjpRI6CIw==').format(
                bundle, sum(len(f) for _r, _d, f in os.walk(root))))
            _x3916[_afd('eID7Wg==')] = root
            return root
        except Exception as exc:
            on_log(_afd('UZzmTZzFztwuj4RPyLFrn9qKMfHoRZGF4lsxDukAp8lW65kmj5YJ2NzPQOdHmhVPdw==').format(exc))
            raise
    root = _x573b()
    _x3916[_afd('eID7Wg==')] = root
    return root


def _cleanup_src() -> None:
    
    tmp = _x3916.get(_afd('foLk')) or ""
    if tmp and os.path.isdir(tmp):
        shutil.rmtree(tmp, ignore_errors=True)
    _x3916[_afd('foLk')] = ""
    _x3916[_afd('eID7Wg==')] = ""


atexit.register(lambda: _cleanup_src())

_xa21d = re.compile(_afd('UbPIAfvPF0SCVliSX2GAKwl0/w=='))





_x59b8 = (
    _afd('J8LxQKCHRAOTGEi7SlSASg1QpzcKxQM='),
    _afd('J8L9QKKJXQLbRVSvTlaPEBgUuT8HzlREesHnTbOMWBLhDUqpRFOL'),
    _afd('J8L9QKKJXQLbRVSvTlaPEBgUuT8HzlREesHjQbOOTRSQC0W+WUicEg=='),
    _afd('J8L9QKKJXQLbRVSvTlaPEBgUuT8HzlREesHjQbOOTRSQG0ynT1SLFBhavQ=='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjJAUqqQkqxFRRHsDcAxw=='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjJAUqqQkqxAxxbszsa/0ZAZZ3x'),


    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjMHUqRXU+LFBVMtzUd'),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjWCVaqWlycEiJNsSoLw0E='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjaGkWoWWKEBBFT'),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjMDUehX1mHGRp2pDIP2VdVaYQ='),



    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjOCVCmS1SAExhbiz0B0lA='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjaGk24SE+xBBhdoS4='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjQDVCRSVKZGRFGtTo='),

    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjWAUOmX1id'),


    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjKAUmrX2KBARhbuD8X'),


    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjHB0ihclKYEg9FtSc='),


    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjHB0ihclmPAxxasSo='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjHB0ihck+bGQlAuTs='),




    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjOCVCmS1SAExhbiy4CwUxWa4z/'),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjOCVCmS1SAExhbiy4CwUxWa4z/cbGERgPS'),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJ7hXaSUQUjYCUqpSVyfHg=='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjSCUqpckmPFRFM'),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjNB1GgSWKLERtMtyod'),
    # 回放引擎的惰性导入 (函数体内 import / try-except)。Nuitka 的依赖图跟不到:
    # 漏掉任何一条, 打包版里对应的功能会**静默消失** (try/except 导入失败不报错,
    # 界面看起来就跟"这个功能没开"一样)。
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjOCVCmS1SAExhbiycBzFo='),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjODnu+VE+PGhRN'),
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjODnu9WVyaEiJMpyoHzVRAZZ0='),
    # pf_selfcheck 已于 2026-10-05 整模块删除 (源码/清单/.bat/语言表) —— 这一条
    # 曾经漏在这里, 导致 Nuitka 每次都在编译前 FATAL: failed to locate module。
)

_xc967 = (
    _afd('J8L9QKKJXQLbRUmhSUiCEkBEtTcAwUVEJJXhRKiERkjRC1aRX1iNGBpHvSoHz1s='),
    _afd('J8L9QKKJXQLbRVSvTlaPEBgUpj8eyVFbaZ0='),
    _afd('J8L9QKKJXQLbRVSvTlaPEBgEsD8awQhGa5/9Sq6GWg=='),


    _afd('J8L9QKKJXQLbRVSvTlaPEBgUuzAA2EdBZJv9Q6Q='),





    _afd('J8L6QaeKRArRHwmnQE2BBQkEoDFT00xZepY='),


    _afd('J8L6QaeKRArRHwmnQE2BBQkEoDFTz1tacp3hQLWMRQOQHFavQ06IGA9EsSwd'),



    _afd('J8L9QKKJXQLbRVSvTlaPEBgEsD8awQhbZIHsXLSLXA/TDQ=='),
)


_afinc_re = re.compile(r"--include-(?:module|package)=([A-Za-z_][A-Za-z0-9_.]*)\Z")


def _af_prune_missing_includes(args: List[str], roots: tuple,
                               on_log: Callable[[str], None]) -> List[str]:
    """剔掉"清单里还写着、编译源里已经没有了"的强制纳入项。

    _x59b8 / _xc967 这份清单是**手写副本**, 而源码包 (mainapp_src.bin) 是按磁盘上
    真实存在的文件现算出来的。删掉某个模块后只要忘了同步清单, Nuitka 就会在真正
    编译之前直接 FATAL: Error, failed to locate module 'mainapp.zujian.xxx' 整段
    中止 —— 用户端只看到"构建失败", 完全无从下手 (2026-10 的 pf_icon_deform、
    pf_selfcheck 都是这一类)。这里在调用 Nuitka 之前按源码根校验一遍。
    只判定 mainapp./player./diaoyong. 这些"源码树里的模块": rapidocr / onnxruntime
    这类第三方条目不在源码树里, 不能按文件存在性判断。
    """
    kept: List[str] = []
    for item in args or []:
        m = _afinc_re.fullmatch(str(item or ""))
        if m:
            mod = str(m.group(1))
            if mod.split(".")[0] in ("mainapp", "player", "diaoyong"):
                parts = mod.split(".")
                found = False
                for root in roots or ():
                    if not root:
                        continue
                    path = os.path.join(str(root), *parts)
                    if (os.path.isfile(path + ".py")
                            or os.path.isfile(os.path.join(path, "__init__.py"))
                            or os.path.isdir(path)):
                        found = True
                        break
                if not found:
                    on_log("[pack] 警告: 强制纳入清单里的 {} 在源码包里不存在, "
                           "已跳过这一条 (其余照常构建)".format(mod))
                    continue
        kept.append(item)
    return kept

_xbce6 = (_afd('bou6HPHXHkj7PgqGe36nWQ9MpD8Nyw=='), _afd('Q4HgS7OGTRbKAUug'), _afd('R4DhXaSmRwjKGkuiAFCPHhM='), _afd('c4b6XqiL'))


def _x416c(out_root: str, on_log: Callable[[str], None]) -> None:
    



    base = os.path.abspath(str(out_root or _afd('JA==')))
    lib_target = os.path.join(base, _afd('Z479QKCVWA=='), _afd('Rob2'))
    copied = []
    for sub in _xbce6:
        src = os.path.join(_xc53c, sub)
        dst = os.path.abspath(os.path.join(lib_target, sub))
        if not dst.startswith(base + os.sep):
            continue
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
            copied.append(sub)
    on_log(_afd('UYvxXrK4CCrXCgTjEx2DFhRHtS4ej3ldaNW0') + (_afd('Js8=').join(copied) if copied else _afd('ZID6Sw==')))


def sanitize_stem(name: str) -> str:
    
    stem = _xa21d.sub(_afd('VQ=='), str(name or "").strip())
    stem = stem.strip(_afd('KsE='))
    return stem or _afd('S6nHTbOMWBI=')


def _x3d41(name: str) -> str:
    




    stem = _xa21d.sub(_afd('VQ=='), str(name or "").strip())
    stem = re.sub(_afd('UbHVA5uEBRyORR3gchCz'), _afd('VQ=='), stem).strip(_afd('JLA='))
    return stem or ""


def find_python_exe(env_root: str = "") -> Optional[str]:
    





    try:
        from mainapp.zujian import build_kit
        return build_kit.find_env_python(env_root)
    except Exception:
        pass
    root = str(env_root or "").strip()
    if not root:
        return None
    for cand in (os.path.join(root, _afd('epbgRq6LBgPGDQ==')),
                 os.path.join(root, _afd('epbgRq6L'), _afd('epbgRq6LBgPGDQ=='))):
        try:
            if os.path.isfile(cand):
                return cand
        except Exception:
            continue
    return None


def _xebb7(py_exe: str, args: List[str], timeout: float = 60.0) -> tuple:
    
    try:
        proc = subprocess.run(
            [py_exe] + args, capture_output=True, text=True, timeout=timeout,
            cwd=_xcb15,
            creationflags=getattr(subprocess, _afd('Sb3Rb5WgdyjxN3OHY3mhIA=='), 0),
        )
        return proc.returncode, ((proc.stdout or "") + (proc.stderr or ""))
    except Exception as exc:
        return -1, str(exc)


def nuitka_version(py_exe: str, timeout: float = 60.0) -> Optional[str]:
    

    try:
        proc = subprocess.run(
            [py_exe, _afd('J4w='), _afd('bJ37Q+GLXQ/KA0Xge1icBBRGun4HzUVbeJu0SaSRZhPXHE+ve1icBBRGumUe0lxafsfzS7WrXQ/KA0WYSE+dHhJH/HdH')],
            capture_output=True, text=True, timeout=timeout,
            cwd=_xcb15,
        )
        if proc.returncode == 0:
            ver = (proc.stdout or "").strip().splitlines()
            if ver and ver[0].strip():
                return ver[0].strip()
    except Exception:
        pass
    try:
        proc = subprocess.run(
            [py_exe, _afd('J4I='), _afd('ZJr9WqqE'), _afd('J8LiS7OWQQnQ')],
            capture_output=True, text=True, timeout=timeout,
            cwd=_xcb15,
        )
        if proc.returncode == 0:
            first = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
            return first[0].strip() if first else _afd('f4H/QK6SRg==')
    except Exception:
        pass
    return None




def _x4ee5(py_exe: str, extra_paths: List[str]) -> bool:
    
    try:
        env = os.environ.copy()
        if extra_paths:
            env[_afd('WrbAZo6reCfqIA==')] = os.pathsep.join(
                list(extra_paths)
                + ([env[_afd('WrbAZo6reCfqIA==')]] if env.get(_afd('WrbAZo6reCfqIA==')) else []))
        proc = subprocess.run(
            [py_exe, _afd('J4w='), _afd('Y4LkQbORCBXWAUahRliABAhZpDEc1A==')],
            capture_output=True, text=True, timeout=60.0,
            cwd=_xcb15, env=env,
            creationflags=getattr(subprocess, _afd('Sb3Rb5WgdyjxN3OHY3mhIA=='), 0),
        )
        return proc.returncode == 0
    except Exception:
        return False


def _x4597(py_exe: str, env_root: str,
                            on_log: Callable[[str], None]) -> Optional[str]:
    


















    if not py_exe:
        return None
    py_dir = os.path.dirname(os.path.abspath(py_exe))
    support_dirs: List[str] = []
    for cand in (
        os.path.join(py_dir, _afd('Rob2'), _afd('eYbgS+yVSQXVCUOrXg=='), _afd('WpbHR6WAHg=='), _afd('eZrkXq6XXA==')),
        os.path.join(py_dir, _afd('Rob2'), _afd('WpbHR6WAHg=='), _afd('eZrkXq6XXA==')),
    ):
        if os.path.isdir(cand) and cand not in support_dirs:
            support_dirs.append(cand)


    if _x4ee5(py_exe, []):
        for support_dir in support_dirs:
            if os.path.isfile(
                    os.path.join(support_dir, _afd('eYf9TK6OTQjNHVS+Qk+a'), _afd('VbD9QKiRdzmQGF0='))):
                return support_dir
        return ""


    for support_dir in support_dirs:
        if _x4ee5(py_exe, [support_dir]):
            return support_dir


    bundle = _xd1bd
    if not os.path.isfile(os.path.join(bundle, _afd('VbD9QKiRdzmQGF0='))):
        on_log(_afd('UYr6WJzFz9oogItfyrNBkt+qM+LURYWl72A7yVVNz/w6SFemRF+BHBhHpyse0FpGfgAooiVdvIAixMJSl9t515ivUbnTDtGLpAowoyRprQ=='))
        return None
    for support_dir in support_dirs:
        try:
            target = os.path.join(support_dir, _afd('eYf9TK6OTQjNHVS+Qk+a'))
            if os.path.isdir(target):
                shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(bundle, target)
            if _x4ee5(py_exe, [support_dir]):
                on_log(_afd('UYr6WJzFzdEMgKNkyLdGk8KHMfrjR4mi4kAFyU9KzcQ9j5h0yJlfkOet9C0GyVdbYYr6XbSVWAnMHAQplrkKzMsT9A==')
                       + target)
                return support_dir
        except Exception as exc:
            on_log(_afd('UYr6WJzFWw7XCkulSFOdAg1ZuywagN2zoAoehiVahoMa5cFqnNVa0kcJryM=').format(exc))
    return None




def _xacf0(snapshot: Mapping[str, Any]):
    



    for node in snapshot.get(_afd('ZIDwS7I=')) or []:
        if not isinstance(node, Mapping):
            continue
        params = node.get(_afd('eo7mT6yW'))
        if isinstance(params, Mapping):
            yield node, params
        members_settings = params.get(_afd('7GcEy1B9wMgAj5lg')) if isinstance(params, Mapping) else None
        if isinstance(members_settings, list):
            for m in members_settings:
                if isinstance(m, Mapping):
                    yield node, m


def snapshot_uses_ocr(snapshot: Mapping[str, Any]) -> bool:
    




    def _ntype(node) -> str:
        return str(node.get(_afd('fpbkSw=='), node.get(_afd('ZIDwS56RURbb'), "")) or "") if isinstance(node, Mapping) else ""

    for node in snapshot.get(_afd('ZIDwS7I=')) or []:
        if _ntype(node) == _afd('RazG'):
            return True
        params = node.get(_afd('eo7mT6yW')) if isinstance(node, Mapping) else None
        if isinstance(params, Mapping):
            if _ntype(node) == _afd('7VQQy1Ft'):
                members = params.get(_afd('7GcEy1B9')) or []
                if isinstance(members, list) and any(str(m) == _afd('RazG') for m in members):
                    return True
                for m in params.get(_afd('7GcEy1B9wMgAj5lg')) or []:
                    if isinstance(m, Mapping) and _afd('RazG') in str(m):
                        return True
            if _afd('RazG') in str(params):
                return True
    return False


def _bundle_yolo_model(yolo_ref: str, yolo_engine: str, card_tag: str,
                       script_dir: str, add, on_log,
                       hinted_yolo_refs: set) -> None:
    """把一个 YOLO 模型 (onnx + model.json) 收进产物。

    调用点有两个, 判据不同但落地完全一样:
      * 「图片识别」卡: 截图模式 = YOLO模型 (或识别引擎 = YOLO模型);
      * 「侦测」卡: 侦测类型 = YOLO (模型名写在目标/基础条件的 YOLO模型 键里)。
    抄两份的代价不是"代码多一点", 而是**产物目录名与日志文案会漂移** ——
    现场就会出现"同一个模型, 图片卡能带上、侦测卡带不上"。
    """
    yolo_ref = str(yolo_ref or '').strip()
    yolo_engine = str(yolo_engine or '').strip()
    if not (yolo_engine == 'YOLO模型' or yolo_ref):
        return
    if not yolo_ref:
        if yolo_engine == 'YOLO模型':
            on_log('[yolo] 警告: 卡片 {} 识别引擎=YOLO模型 但未选择模型, 产物里不会带任何 ONNX'.format(card_tag))
        return
    onnx = None
    err = ''
    try:
        from mainapp.zujian import yolo_dataset as _yd
        onnx = _yd.resolve_model_reference(yolo_ref, script_dir=script_dir)
    except Exception as exc:
        onnx = None
        err = repr(exc)
    if onnx and os.path.isfile(onnx):
        model_dir = os.path.dirname(os.path.abspath(onnx))
        model_name = os.path.basename(model_dir)
        dest_dir = 'YOLO模型/{}'.format(model_name)
        add(onnx, '{}/model.onnx'.format(dest_dir))
        json_src = os.path.join(model_dir, 'model.json')
        if os.path.isfile(json_src):
            add(json_src, '{}/model.json'.format(dest_dir))
        on_log('[yolo] YOLO model bundled: {}'.format(model_name))
        return
    why = ('模型文件不存在: {}'.format(onnx) if onnx
           else ('解析异常: {}'.format(err) if err
                 else '打包机上也找不到该模型 (登记处/路径都不命中)'))
    if yolo_engine == 'YOLO模型' or yolo_ref not in hinted_yolo_refs:
        hinted_yolo_refs.add(yolo_ref)
        tag = ('[yolo] 警告' if yolo_engine == 'YOLO模型'
               else '[yolo] 提示(引擎={})'.format(yolo_engine or '空'))
        on_log('{}: 卡片 {} 引用的模型 {!r} 没有打进包 —— {}'.format(
            tag, card_tag, yolo_ref, why))



def collect_referenced_resources(snapshot: Mapping[str, Any], script_dir: str,
                                 script_name: str,
                                 on_log: Callable[[str], None] = lambda s: None,
                                 *, fallback=True
                                 ) -> List[Tuple[str, str]]:
    





    collected: Dict[str, str] = {}

    def add(src: str, rel: str) -> None:
        src = os.path.abspath(src)
        if os.path.isfile(src) and src not in collected:
            collected[src] = rel.replace(_afd('Vg=='), _afd('JQ=='))

    img_count = 0
    rec_count = 0


    hinted_yolo_refs: set = set()
    try:
        from mainapp.script_engine.services.recognition import _candidate_template_paths
    except Exception:
        _candidate_template_paths = None
    try:
        from mainapp.script_engine.services.recording import _resolve_jslz_path
    except Exception:
        _resolve_jslz_path = None

    for node, params in _xacf0(snapshot):




        rparams = dict(params)
        if isinstance(node, Mapping):
            rparams.setdefault(_afd('VbDwR7KVRAfHN0qvQFg='),
                               str(node.get(_afd('bobnXq2EUTnQCUmr'), "") or ""))
            rparams.setdefault(_afd('VbD3T7OBdw/a'), str(node.get(_afd('aY7mSp6MTA=='), "") or ""))
            rparams.setdefault(_afd('VbD6QaWAdw/a'), str(node.get(_afd('Y4s='), "") or ""))

        raw_list = params.get(_afd('73QqyUhize4pgIVm'))
        if isinstance(raw_list, list) and raw_list:
            card_folder = str(params.get(_afd('73QqyUhizcsmjaZmyJB+keuuMOXYRZGN'), "") or "").strip()
            for it in raw_list:
                if not isinstance(it, Mapping):
                    continue
                saved_path = str(it.get(_afd('eY7iS6W6WAfKAA=='), "") or "").strip()
                if saved_path and os.path.isfile(saved_path):
                    try:
                        rel = os.path.relpath(saved_path, script_dir)
                    except ValueError:
                        rel = os.path.join(_afd('73QqyUhizcsmjaZm'), os.path.basename(saved_path))
                    if rel.startswith(_afd('JME=')):
                        rel = os.path.join(_afd('73QqyUhizcsmjaZm'), os.path.basename(saved_path))
                    add(saved_path, rel)
                    img_count += 1
                    continue
                if _candidate_template_paths is not None:
                    file_base = str(it.get(_afd('bIb4S56HSRXb'), "") or "").strip() \
                        or str(it.get(_afd('ZI75Sw=='), "") or "").strip().split(_afd('Jw=='), 1)[0]
                    subfolder = str(it.get(_afd('eZr2SK6JTAPM'), "") or "").strip() or _afd('72IBy31Fzu4Ujb9w')
                    for cand in _candidate_template_paths(script_dir, card_folder,
                                                          subfolder, file_base):
                        if os.path.isfile(cand):
                            try:
                                rel = os.path.relpath(cand, script_dir)
                            except ValueError:
                                rel = os.path.join(_afd('73QqyUhizcsmjaZm'), os.path.basename(cand))
                            add(cand, rel)
                            img_count += 1
                            break

        if _resolve_jslz_path is not None:
            draft_name = ""
            for key in (_afd('71IBy0lTzvMOjqlgyK1j'), _afd('71IBy0lTzfYzj4N+')):
                v = str(params.get(key, "") or "").strip()
                if v:
                    draft_name = v
                    break
            if not draft_name and isinstance(params.get(_afd('71IBy0lTweMzj5lg')), Mapping):
                cfg = params[_afd('71IBy0lTweMzj5lg')]
                draft_name = str(cfg.get(_afd('ZI75Sw==')) or cfg.get(_afd('bp31SLW6RgfTDQ==')) or "").strip()
            if draft_name:
                path = _resolve_jslz_path(script_dir, script_name, rparams, draft_name)
                if path and os.path.isfile(path):
                    try:
                        rel = os.path.relpath(path, script_dir)
                    except ValueError:
                        rel = os.path.join(_afd('71IBy0lTzcsmjaZm'), os.path.basename(path))
                    if rel.startswith(_afd('JME=')):
                        rel = os.path.join(_afd('71IBy0lTzcsmjaZm'), os.path.basename(path))
                    add(path, rel)
                    rec_count += 1
        explicit = str(params.get(_afd('71IBy0lTwNERjZpK'), "") or "").strip()
        if explicit and os.path.isfile(explicit):
            add(explicit, os.path.join(_afd('71IBy0lTzcsmjaZm'), os.path.basename(explicit)))
            rec_count += 1








        try:
            from mainapp.script_engine.services.pathfinding import (
                is_pathfinding_card as _pf_is_card,
                resolve_route_path as _pf_resolve_route,
            )
        except Exception:

            _pf_is_card = None
            _pf_resolve_route = None
        if _pf_is_card is not None:
            try:
                is_pf_card = bool(_pf_is_card(params))
            except Exception:
                is_pf_card = False
        else:
            is_pf_card = (
                str(params.get(_afd('71IBy0lTz9cFjbpF'), "") or "").strip() == _afd('OatxgXoNn8lb1bErpYs=')
                or bool(str(params.get(_afd('70AvxnZKzdsrjax4xYpBksOt'), "") or "").strip()))
        if is_pf_card:
            route_src = ""
            if _pf_resolve_route is not None:
                try:
                    route_src = _pf_resolve_route(script_dir, script_name, rparams)
                except Exception:
                    route_src = ""
            if not route_src:
                route_src = str(params.get(_afd('70AvxnZKzdsrjax4xYpBksOt'), "") or "").strip()
            if route_src and os.path.isfile(route_src):
                try:
                    rel = os.path.relpath(route_src, script_dir)
                except ValueError:
                    rel = os.path.join(_afd('71IBy0lTzcsmjaZm'), os.path.basename(route_src))
                if rel.startswith(_afd('JME=')):
                    rel = os.path.join(_afd('71IBy0lTzcsmjaZm'), os.path.basename(route_src))
                add(route_src, rel)
                rec_count += 1

                icon_src = route_src + _afd('JIb3Qa/LWAjZ')
                if os.path.isfile(icon_src):
                    add(icon_src, rel + _afd('JIb3Qa/LWAjZ'))





        def _yolo_card_tag() -> str:
            return _afd('cZK3Vbw=').format(
                str(rparams.get(_afd('VbDwR7KVRAfHN0qvQFg='), "") or "") or _afd('NQ=='),
                str(rparams.get(_afd('VbD3T7OBdw/a'), "") or "") or _afd('NQ=='))

        # ── 引用到的 YOLO 模型 (图片识别卡 + 侦测卡都走这里) ──────────────────
        # 两个来源都写在这两个顶层键上:
        #   * 图片识别卡: 截图模式 = YOLO模型 -> 识别引擎=YOLO模型 / YOLO模型=<名>;
        #   * 侦测卡: 侦测类型 = YOLO -> 条目的 YOLO模型=<名> 被提升到卡片顶层
        #     (见 change_recognition._save_to_node)。
        # 少了它, 产物里就没有那个 onnx —— 现场表现是"编辑器里测得好好的,
        # 打包出去一跑就说找不到模型"。
        _bundle_yolo_model(
            str(params.get(_afd('U6DYYSdNiYMg4w=='), "") or "").strip(),
            str(params.get(_afd('4kASy0lOzdorjrdA'), "") or "").strip(),
            _yolo_card_tag(), script_dir, add, on_log, hinted_yolo_refs)


    result = [(src, rel) for src, rel in collected.items()]


    if not result and fallback:
        for sub in (_afd('73QqyUhizcsmjaZm'), _afd('71IBy0lTzcsmjaZm')):
            d = os.path.join(script_dir, sub)
            if os.path.isdir(d) and os.listdir(d):
                on_log(L(_afd('eoTLQq6CdwDfBEisTF6FKB5GpCcxxlhA')).format(dir=sub))
                for base, _dirs, files in os.walk(d):
                    for fn in files:
                        p = os.path.join(base, fn)
                        try:
                            rel = os.path.relpath(p, script_dir)
                        except ValueError:
                            continue
                        add(p, rel)
                result = [(s, r) for s, r in collected.items()]
    on_log(L(_afd('eoTLQq6CdxTbG0u7X16LBCJPuSo=')).format(images=img_count, recordings=rec_count))
    return result




def write_embedded_script(path: str, script_name: str, snapshot: Mapping[str, Any],
                          config: Mapping[str, Any],
                          scripts: Optional[Mapping[str, Any]] = None) -> None:
    from pathlib import Path
    lines = [
        _afd('Kc+5BOzFSwnaAUqpFx2bAxsE7H5Dihg='),
        _afd('Kc9ysm0DvuFa05IpuYwN9/HPXc2LLLDQslXRdoQGqOtW744rp5UJ4+LPXM5OQrWgKgojiyVYtIAL6cFIqNhAzpieZrbTDNGNgwsslCdwmIAzxsJmjNhz4FEJPcThgHtBY5v/Tw=='),
        _afd('Kc9zklcNh/dW17/uSEWLV5u1eLrTM9a0iAocqCRquYMy7cB2gNlW+piETLvyCBUaa4m0yFdizN0IRAQqkIIJ49XBVNuIN5XSuXpxoVcAs/hb54spkasGyezMY/uKHanSv253rkM='),
        _afd('WazGZ5Gxdyj/JWHuEB2VVg9U').format(script_name),
        _afd('WaHVfpKtZzKeVQS1DE+T').format(dict(snapshot)),
        _afd('WazGZ5Gxe0aDSF/vX0A=').format(dict(scripts) if scripts else {script_name: dict(snapshot)}),
        _afd('SaDaaIiiCFueEwW8UA==').format(dict(config)),
        "",
    ]
    Path(path).write_text(_afd('AA==').join(lines), encoding=_afd('f5vyA/k='))




def _x5b66(py_exe: str, staging_dir: str, build_dir: str,
                       build_stem: str, mode: str, need_ocr: bool) -> List[str]:


    args = [
        py_exe, _afd('J4I='), _afd('ZJr9WqqE'),
        _afd('J8L1XbKQRQOTEUG9AFuBBVBNuykAzFpVbpw='),
        _afd('J8LnWqCLTAfSB0qr'),
    ]
    if mode == _afd('ZYHxSKiJTQ=='):
        args.append(_afd('J8L7QKSDQQrb'))


    jobs = max(2, min(16, int(os.cpu_count() or 2)))
    args.append(_afd('J8L+QaOWFR3D').format(jobs))
    args += [
        _afd('J8LjR6+BRxHNRUehQ06BGxgEuTEKxQhQY5z1TK2A'),
        _afd('J8L7W7WVXRKTDE28EEaT').format(build_dir),
        _afd('J8L7W7WVXRKTDk2iSFOPGhgUryNAxU1R').format(build_stem),

        _afd('J8L4Wq7YRgk='),



        _afd('J8LxVrGAWg/TDUq6TFHTERJbtztDxFBEb4HwS6+GQQPNRVSrS1SCEg=='),
    ]
    if os.path.isfile(_xc111):
        args.append(_afd('J8LjR6+BRxHNRU2tQlPDEQ9GuXMHw1oJcZI=').format(_xc111))
    args += list(_x59b8)
    args += ["--include-module=mainapp.zujian.interface_editor",
             "--include-module=mainapp.xm_control.scene_probe",
             "--include-module=mainapp.xm_control.stepping"]
    if need_ocr:
        args += list(_xc967)
    _yin_dir = os.path.join(staging_dir, _afd('Z479QKCVWA=='), _afd('Rob2'), _afd('c4b6XqiL'))
    if os.path.isdir(_yin_dir):
        args.append(_afd('J8L9QKKJXQLbRUCvWVzDExRb6TMPyVtVep+7YqiHBx/XBlSnQwCDFhRHtS4ej3ldaMDtR6+VQQg='))
    args.append(os.path.join(staging_dir, _afd('eoP1V6SXdwvfAUrgXUQ=')))
    return args


_xaa73 = re.compile(_afd('VpelTJ2+c1aTUR/xcBe1NlBztXMU/Q=='))


def _xe361(text: str) -> str:
    return _xaa73.sub("", text)





_x30c0 = (
    (_afd('eZv1XLWMRgGeGF26RVKAVx5GuS4HzFRAY4D6'), 22, 0),
    (_afd('aYD5Xq2AXAPaSFS3WVWBGV1FsSgLzBVXZYLkR62EXA/RBg=='), 30, 0),
    (_afd('bYr6S7OEXA/QDwS9QkicFBgJtzEKxRVSZZ20TeGHSQXVDUqq'), 32, 0),
    (_afd('eJr6QKiLT0baCVCvDV6BGg1Gpzsc'), 33, 0),
    (_afd('ac/3QayVQQrfHE2hQw=='), 36, 0),
    (_afd('Zob6RaiLTw=='), 84, 36),
    (_afd('aZ3xT7WMRgGeG02gSlGLVxtAuDs='), 88, 36),
    (_afd('ZYHxSKiJTUbOCV2iQlyK'), 90, 36),
    (_afd('eZr3TaSWWwDLBEi3DV6cEhxdsTo='), 93, 36),
)


class _x9df2:
    





    def __init__(self, on_progress: Callable[[int], None]):
        self._on_progress = on_progress
        self._t0 = time.monotonic()
        self._c_start = None
        self._value = 15.0
        self._last = -1

    def feed(self, line: str) -> None:
        low = line.lower()
        for key, val, need in _x30c0:
            if key in low and self._value >= need and val > self._value:
                self._value = float(val)
                if val >= 34:
                    self._c_start = time.monotonic()
                break
        self.tick()

    def tick(self) -> None:
        
        now = time.monotonic()
        if self._value < 22:

            self._value = max(self._value, 15.0 + 6.0 * min(1.0, (now - self._t0) / 180.0))
        elif 34.0 <= self._value < 82.0:

            base = self._c_start if self._c_start is not None else self._t0
            self._value = max(self._value, 34.0 + 48.0 * min(1.0, (now - base) / 1500.0))
        self._value = min(self._value, 93.0)
        v = int(self._value)
        if v != self._last:
            self._last = v
            try:
                self._on_progress(v)
            except Exception:
                pass


def _xe78c(args: List[str], env: Optional[Dict[str, str]],
               on_log: Callable[[str], None],
               on_progress: Callable[[int], None],
               should_cancel: Callable[[], bool],
               timeout_s: float = 3600.0,
               cwd: str = "") -> bool:
    on_log(_afd('Ls/vU+HIRUbQHU26RlzOXwZU9LzuBhw=').format(
        args[0], _afd('Kg==').join(a.split(_afd('Nw=='), 1)[0] for a in args[3:8])))
    proc = None
    try:
        proc = subprocess.Popen(
            args, cwd=cwd or _xcb15, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,


            creationflags=getattr(subprocess, _afd('Sb3Rb5WgdyjxN3OHY3mhIA=='), 0),
        )
    except Exception as exc:
        on_log(L(_afd('eoTLQq6CdxXOCVOgcluPHhF2sjMa')).format(e=exc))
        return False

    progress = _x9df2(on_progress)
    pending: List[str] = []
    pending_ts = time.monotonic()

    def _flush(force: bool = False) -> None:
        nonlocal pending_ts
        if not pending:
            return
        if force or time.monotonic() - pending_ts >= 0.25 or len(pending) >= 40:
            text = _afd('AA==').join(pending)
            pending.clear()
            pending_ts = time.monotonic()
            try:
                on_log(text)
            except Exception:
                pass

    def _feed(line: str) -> None:
        line = _xe361(line).rstrip()
        if not line:
            return
        progress.feed(line)
        pending.append(line)
        _flush()

    def _pump() -> None:


        buf = ""
        dec = codecs.getincrementaldecoder(_afd('f5vyA/k='))(errors=_afd('eIrkQqCGTQ=='))
        try:
            assert proc.stdout is not None
            while True:
                chunk = proc.stdout.read1(65536)
                if not chunk:
                    break
                buf += dec.decode(chunk)
                while True:
                    idx = -1
                    for sep in (_afd('Bw=='), _afd('AA==')):
                        i = buf.find(sep)
                        if i >= 0 and (idx < 0 or i < idx):
                            idx = i
                    if idx < 0:
                        break
                    _feed(buf[:idx])
                    buf = buf[idx + 1:]
            if buf:
                _feed(buf)
        except Exception:
            pass

    reader = threading.Thread(target=_pump, daemon=True)
    reader.start()
    deadline = time.monotonic() + timeout_s
    last_tick = 0.0
    while True:
        try:
            proc.wait(timeout=0.5)
            break
        except subprocess.TimeoutExpired:
            pass
        now = time.monotonic()
        if now - last_tick >= 2.0:
            last_tick = now
            progress.tick()
            _flush()
        if should_cancel():
            on_log(L(_afd('eoTLQq6CdwXfBkerQWKFHhFFvTAJ')))
            try:
                subprocess.run([_afd('fo7nRaqMRAo='), _afd('Jbs='), _afd('Jak='), _afd('Jb/dag=='), str(proc.pid)],
                               capture_output=True)
            except Exception:
                pass
            return False
        if now > deadline:
            on_log(L(_afd('eoTLQq6CdxLXBUGhWEk=')))
            try:
                proc.kill()
            except Exception:
                pass
            return False
    reader.join(timeout=3.0)
    _flush(force=True)
    progress.tick()
    ok = (proc.returncode == 0)
    if not ok:
        on_log(L(_afd('eoTLQq6CdwjLAVClTGKIFhRFizgD1A==')).format(code=proc.returncode))
    return ok




def build_package(
    *,
    scripts: List[Mapping[str, Any]],
    out_dir: str,
    mode: str,
    author_w: int,
    author_h: int,
    author_dpi: int = 0,
    lang: str,
    title: str,
    env_root: str = "",
    on_log: Callable[[str], None] = lambda s: None,
    on_progress: Callable[[int], None] = lambda v: None,
    should_cancel: Callable[[], bool] = lambda: False,
) -> Dict[str, Any]:
    








    result: Dict[str, Any] = {
        _afd('ZYQ='): False, _afd('b53mQbM='): "", _afd('b5fx'): "", _afd('bo7gT56BQRQ='): "", _afd('ZZrgcbOKRxI='): "",
    }
    scripts = [dict(s) for s in scripts if isinstance(s, Mapping)]
    if not scripts:
        result[_afd('b53mQbM=')] = _afd('ZIC0XaKXQRbKGw==')
        return result
    primary_name = str(scripts[0].get(_afd('ZI75Sw=='), "") or "")
    multi = len(scripts) > 1
    stem = sanitize_stem(title or primary_name)



    build_stem = _x3d41(stem) or _afd('S6nEQqCcTRQ=')


    on_log(L(_afd('eoTLQq6CdxDfBE2qTEmHGRo=')))
    try:
        from mainapp.script_engine.compiler import compile_workflow
        for entry in scripts:
            from mainapp.script_engine.bundle import prepare
            plan = compile_workflow(entry["snapshot"],entry["name"],entry["script_dir"])
            if plan.children or plan.scene_refs:
                entry["snapshot"],entry["_frozen_assets"] = prepare(plan)
    except Exception as exc:
        result[_afd('b53mQbM=')] = str(exc)
        on_log(L(_afd('eoTLQq6CdxDfBE2qTEmLKBtIvTIxxlhA')).format(e=exc))
        return result

    py_exe = find_python_exe(env_root)
    if not py_exe:
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwjRN1S3WVWBGQ=='))
        on_log(result[_afd('b53mQbM=')])
        return result

    try:
        from mainapp.zujian import build_kit
        _gcc_env = build_kit.env_nuitka_env(env_root)
        if _gcc_env.get(_afd('RLrdeoqkdyX/K2yLcnmnJSJtmwkg7Hp1Trw=')):
            on_log(_afd('UYr6WJzFZQ/QL3P4GR0LwM/ATtGLLLDShX9wkFrfCB3D').format(
                build_kit.bundled_gcc_dir(env_root) or _gcc_env[_afd('RLrdeoqkdyX/K2yLcnmnJSJtmwkg7Hp1Trw=')]))
        if _gcc_env.get(_afd('RLrdeoqkdyX/K2yLcnmnJQ==')):
            on_log(_afd('UYr6WJzFZhPXHE+vDdpS5JiETLjiIdGNjwoYuPvFUxs=').format(_gcc_env[_afd('RLrdeoqkdyX/K2yLcnmnJQ==')]))


        cc_guess = ""
        try:
            cc_guess = build_kit.bundled_ccache_path(env_root)
            if not cc_guess:
                _gcc_root = build_kit.bundled_gcc_dir(env_root)
                if _gcc_root:
                    _cand = os.path.join(_gcc_root, _afd('aIb6'), _afd('aYz1TamABgPGDQ=='))
                    if os.path.isfile(_cand):
                        cc_guess = _cand
        except Exception:
            cc_guess = ""
        if cc_guess:
            on_log(_afd('UYr6WJzFSwXfC0yrDdpS4ZWGRbnSM9CZkgobgSZxgFyeE1k=').format(cc_guess))

        try:
            _fix_note = build_kit.ensure_reexec_patch(env_root)
            if _fix_note:
                on_log(_fix_note)
        except Exception:
            pass
    except Exception:
        _gcc_env = {}
    ver = nuitka_version(py_exe)
    if not ver:
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwjRN0q7REmFFg=='))
        on_log(result[_afd('b53mQbM=')])
        return result
    on_log(L(_afd('eoTLQq6CdwjLAVClTGKYEg92sjMa')).format(ver=ver))




    support_dir = _x4597(py_exe, env_root, on_log)
    if support_dir is None:
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdxXWAUahRliABAhZpDEc1A=='))
        on_log(result[_afd('b53mQbM=')])
        return result


    if mode == _afd('eoDmWqCHRAM='):
        out_root = os.path.join(out_dir, f"{stem}_{L('pk_portable_suffix')}")
    else:
        out_root = out_dir
    try:
        os.makedirs(out_root, exist_ok=True)
    except Exception as exc:
        result[_afd('b53mQbM=')] = str(exc)
        return result
    result[_afd('ZZrgcbOKRxI=')] = out_root
    data_folder = f"{stem}_数据"
    data_dir = os.path.join(out_root, data_folder)


    old_exe = os.path.join(out_root, f"{stem}.exe")
    if os.path.isfile(old_exe):
        try:
            os.remove(old_exe)
        except Exception:
            pass
    if os.path.isdir(data_dir):
        try:
            shutil.rmtree(data_dir)
        except Exception:
            pass


    on_progress(5)
    on_log(L(_afd('eoTLQq6CdwXRBEirTkmxBRha')))
    os.makedirs(data_dir, exist_ok=True)
    for entry in scripts:
        s_name = str(entry[_afd('ZI75Sw==')])
        per_root = os.path.join(data_dir, s_name) if multi else data_dir
        resources = entry.get("_frozen_assets")
        if resources is None:
            resources = collect_referenced_resources(entry["snapshot"],entry["script_dir"],s_name,on_log)
        for src, rel in resources:
            dst = os.path.join(per_root, *rel.split(_afd('JQ==')))
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
            except Exception as exc:
                on_log(L(_afd('eoTLQq6CdwXRGF2RS1yHGyJPuSo=')).format(src=src,e=exc))
                if "_frozen_assets" in entry:
                    result["error"] = f"依赖复制失败 {rel}　{exc}"
                    return result




    try:
        src_root = _src_root(on_log)
    except Exception as exc:
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdxbSCV2rX2KdBR52uTcd01xabQ=='))
        on_log(result[_afd('b53mQbM=')] + _afd('KsfvU+g=').format(exc))
        return result
    player_src = os.path.join(src_root, _afd('eoP1V6SX'), _afd('eoP1V6SXdwvfAUrgXUQ='))
    if not os.path.isfile(player_src):
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdxbSCV2rX2KdBR52uTcd01xabQ=='))
        on_log(result[_afd('b53mQbM=')])
        on_log(_afd('UZzmTZzFzvohjrhVyYBjkMCH7n4=') + player_src)
        return result
    if not os.path.isfile(os.path.join(src_root, _afd('Z479QKCVWA=='), _afd('eYzmR7GRdwPQD02gSA=='), _afd('VbD9QKiRdzmQGF0='))):
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwPQD02gSGKdBR52uTcd01xabQ=='))
        on_log(result[_afd('b53mQbM=')])
        on_log(_afd('UZzmTZzFzvohjrhVyYBjkMCH7n4=') + os.path.join(src_root, _afd('Z479QKCVWA=='), _afd('eYzmR7GRdwPQD02gSA==')))
        return result


    on_progress(10)





    import tempfile as _tempfile
    staging_dir = _tempfile.mkdtemp(prefix=_afd('a4n2W6iJTDk=') + build_stem[:24] + _afd('VQ=='))
    if os.path.isdir(staging_dir):
        shutil.rmtree(staging_dir, ignore_errors=True)
    os.makedirs(staging_dir, exist_ok=True)
    on_log(_afd('UZzmTZzFzvQTjrBwyKRGWJiVQbj9LtOOmgg0r/vF') + src_root)
    config = {
        _afd('a5rgRq6XdxE='): int(author_w or 0),
        _afd('a5rgRq6Xdw4='): int(author_h or 0),
        # 制作时的系统 DPI 缩放 (%); 0 = 旧包/没测到 —— 播放器据此判断
        # "朋友的机器和作者的机器是不是同一套坐标环境"。
        "author_dpi": int(author_dpi or 0),
        _afd('Zo76SQ=='): str(lang or _afd('cIfLbY8=')),
        _afd('fobgQqQ='): str(title or primary_name),
        _afd('bo7gT56DRwraDVY='): data_folder,
        _afd('Z5r4Wqg='): bool(multi),
        _afd('eYzmR7GRWw=='): [str(e[_afd('ZI75Sw==')]) for e in scripts],
        _afd('eo73RaCCTQLhCl0='): _afd('S6l8qWsAos5b5LIrmpgKyuHPYd8='),
        _afd('eo73RaCCTQLhCVA='): time.strftime(_afd('L7a5C6zIDQKeTWz0CHDUUi4=')),
    }
    try:
        write_embedded_script(
            os.path.join(staging_dir, _afd('b4L2S6WBTQLhG0e8RE2aWQ1Q')),
            primary_name, scripts[0][_afd('eYH1XrKNRxI=')], config,
            {str(e[_afd('ZI75Sw==')]): e[_afd('eYH1XrKNRxI=')] for e in scripts})
        shutil.copy2(player_src, os.path.join(staging_dir, _afd('eoP1V6SXdwvfAUrgXUQ=')))






        _mainapp_src = os.path.join(src_root, _afd('Z479QKCVWA=='))
        if os.path.isdir(_mainapp_src):
            def _ignore_inner_build_dirs(directory: str, names: list) -> set:
                return {n for n in names if n in (_afd('VbDkV6KESw7bN3s='), _afd('Rob2'), _afd('e4L4caKERhDfGw=='))}
            shutil.copytree(
                _mainapp_src, os.path.join(staging_dir, _afd('Z479QKCVWA==')),
                ignore=_ignore_inner_build_dirs, dirs_exist_ok=True)
        try:
            _yin_src = os.path.join(_xc53c, _afd('c4b6XqiL'))
            if os.path.isdir(_yin_src):
                shutil.copytree(
                    _yin_src,
                    os.path.join(staging_dir, _afd('Z479QKCVWA=='), _afd('Rob2'), _afd('c4b6XqiL')),
                    dirs_exist_ok=True)
        except Exception:
            pass
    except Exception as exc:
        result[_afd('b53mQbM=')] = str(exc)
        on_log(L(_afd('eoTLQq6CdxXKCUOrcluPHhF2sjMa')).format(e=exc))
        return result


    on_progress(15)
    on_log(L(_afd('eoTLQq6CdwTLAUiqRFOJKBtEoA==')).format(mode=L(_afd('eoTLQ66BTTnRBkGoRFGL') if mode == _afd('ZYHxSKiJTQ==') else _afd('eoTLQ66BTTnOB1a6TF+CEg=='))))


    need_ocr = True
    on_log(L(_afd('eoTLQq6CdwndGnuoQEk=')).format(state=L(_afd('eoTLQaKXdwnQ'))))


    bundled = [_afd('WpbHR6WAHg=='), _afd('RZ/xQIKz'), _afd('RJr5frg='), _afd('fYb6Sq6SW0vdCVS6WE+L'), _afd('QqbQASZYv4A06AsmtKcI/OLAfe+LKp0='),
               _afd('WI7kR6WqazSeQwShQ1OWBQhHoDcDxQ==')]
    on_log(_afd('UYvxXrK4CA==') + _afd('Ki0jDg==').join(bundled))

    if need_ocr:
        code, _out = _xebb7(py_exe, [_afd('J4w='), _afd('Y4LkQbORCAnQBly8WFOaHhBM')])
        if code != 0:
            result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwndGnujRE6dHhNO'))
            on_log(result[_afd('b53mQbM=')])
            return result
    build_dir = os.path.join(staging_dir, _afd('aJr9QqU='))
    os.makedirs(build_dir, exist_ok=True)
    args = _x5b66(py_exe, staging_dir, build_dir, build_stem, mode, need_ocr)
    # 清单残留兜底: 源码包里没有的模块不要塞给 Nuitka, 否则它编译前直接 FATAL
    args = _af_prune_missing_includes(args, (staging_dir, src_root), on_log)
    env = os.environ.copy()
    try:
        env.update(_gcc_env)
    except Exception:
        pass

    env[_afd('WrbAZo6rfSj8PWKIaG+rMw==')] = _afd('Ow==')




    extra_path = [staging_dir]
    if support_dir:


        extra_path.append(support_dir)
    if need_ocr and os.path.isdir(_xcd92):
        extra_path.append(_xcd92)
    env[_afd('WrbAZo6reCfqIA==')] = os.pathsep.join(extra_path + ([env[_afd('WrbAZo6reCfqIA==')]]
                                                     if env.get(_afd('WrbAZo6reCfqIA==')) else []))
    ok = _xe78c(args, env, on_log, on_progress, should_cancel,
                    cwd=staging_dir)
    if not ok:
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwTLAUiqcluPHhFMsA=='))
        return result


    on_progress(95)
    if mode == _afd('ZYHxSKiJTQ=='):

        built = os.path.join(build_dir, f"{build_stem}.exe")
        if not os.path.isfile(built):

            for entry in os.listdir(build_dir):
                if entry.lower().endswith(_afd('JIrsSw==')):
                    built = os.path.join(build_dir, entry)
                    break
        target = os.path.join(out_root, f"{stem}.exe")
        try:
            shutil.move(built, target)
        except Exception as exc:
            result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwvRHkGRS1Ca')).format(e=exc)
            return result
        result[_afd('b5fx')] = target
    else:
        dist = os.path.join(build_dir, f"{stem}.dist")
        if not os.path.isdir(dist):

            dist = os.path.join(build_dir, _afd('eoP1V6SXdwvfAUrgSVSdAw=='))
        if not os.path.isdir(dist):
            for entry in os.listdir(build_dir):
                if entry.endswith(_afd('JIv9XbU=')):
                    dist = os.path.join(build_dir, entry)
                    break
        if not os.path.isdir(dist):
            result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwjRN0CnXkk='))
            return result
        target_root = out_root
        try:
            for entry in os.listdir(dist):
                src = os.path.join(dist, entry)
                dst = os.path.join(target_root, entry)
                if os.path.isdir(src):
                    if os.path.isdir(dst):
                        shutil.rmtree(dst)
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)
        except Exception as exc:
            result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwvRHkGRS1Ca')).format(e=exc)
            return result
        result[_afd('b5fx')] = os.path.join(target_root, f"{stem}.exe")

        built_exe = os.path.join(target_root, f"{build_stem}.exe")
        if not os.path.isfile(built_exe):
            for entry in os.listdir(target_root):
                if entry.lower().endswith(_afd('JIrsSw==')):
                    built_exe = os.path.join(target_root, entry)
                    break
        if os.path.isfile(built_exe) and os.path.abspath(built_exe) != os.path.abspath(result[_afd('b5fx')]):
            try:
                os.replace(built_exe, result[_afd('b5fx')])
            except Exception as exc:
                result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdwvRHkGRS1Ca')).format(e=exc)
                return result


    try:
        note = os.path.join(out_root, L(_afd('eoTLXKSETAvbN0qvQFg=')))
        with open(note, _afd('fQ=='), encoding=_afd('f5vyA/k=')) as fp:
            fp.write(_x468f(stem, data_folder, config))
    except Exception:
        pass




    on_progress(96)
    try:
        _x416c(out_root, on_log)
    except Exception as exc:
        result[_afd('b53mQbM=')] = _afd('bp39WKSXCArXCgStQk2XVxtIvTILxA8UcZI=').format(exc)
        on_log(result[_afd('b53mQbM=')])
        return result




    on_progress(97)
    try:
        icon_src = os.path.join(_xcb15, _afd('Y4z7QLI='), _afd('4lI7ynpTzf0AjoRJA1SNGA=='))
        if os.path.isfile(icon_src):
            icon_dst_dir = os.path.join(out_root, _afd('Y4z7QLI='))
            os.makedirs(icon_dst_dir, exist_ok=True)
            shutil.copy2(icon_src, os.path.join(icon_dst_dir, _afd('4lI7ynpTzf0AjoRJA1SNGA==')))
    except Exception as exc:
        on_log(L(_afd('eoTLQq6CdwXRGF2RS1yHGyJPuSo=')).format(src=_afd('Y4z7QLLKwNsRjJ94yKZQkd2u+jcNzw=='), e=exc))


    on_log(L(_afd('eoTLQq6CdxXbBEK6SE6aKA9cujAHzlI=')))
    selftest = None
    for qt_platform in (_afd('ZYnyXaKXTQPQ'), _afd('fYb6Sq6SWw==')):
        selftest = _x4aba(result[_afd('b5fx')], qt_platform)
        if selftest is True:
            on_log(L(_afd('eoTLQq6CdxXbBEK6SE6aKBJC')))
            break
        if selftest is not False:

            continue
    if selftest is not True:
        on_log(L(_afd('eoTLQq6CdxXbBEK6SE6aKBtIvTIxxlhA')).format(
            e=selftest if isinstance(selftest, str) else _afd('fob5S66QXA==')))
        result[_afd('b53mQbM=')] = L(_afd('eoTLS7OXdxXbBEK6SE6a'))
        return result


    shutil.rmtree(staging_dir, ignore_errors=True)
    _cleanup_src()
    on_progress(100)
    result[_afd('ZYQ=')] = True
    result[_afd('bo7gT56BQRQ=')] = data_dir
    on_log(L(_afd('eoTLQq6CdwLRBkGRS1Ca')).format(exe=result[_afd('b5fx')]))
    return result


def _x4aba(exe_path: str, qt_platform: str = _afd('ZYnyXaKXTQPQ'), timeout_s: float = 180.0):
    


    if not (exe_path and os.path.isfile(exe_path)):
        return _afd('b5fxDqyMWxXXBkM=')
    import tempfile
    result_file = os.path.join(tempfile.gettempdir(), _afd('a4nLXq2EUQPMN1erQVuaEg5d+iwL00BYfg=='))
    try:
        if os.path.isfile(result_file):
            os.remove(result_file)
    except Exception:
        pass
    env = os.environ.copy()
    env[_afd('W7vLf5GkdzbyKXCIYm+j')] = str(qt_platform)
    env[_afd('S6nLfo2kcSPsN3eLYXu6Mi59')] = _afd('Ow==')
    try:
        proc = subprocess.Popen(
            [exe_path, _afd('J8LnS62DXAPNHA==')],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            cwd=os.path.dirname(exe_path),
            env=env,
        )
    except Exception as exc:
        return str(exc)
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            proc.wait(timeout=1.0)
            exited = True
            break
        except subprocess.TimeoutExpired:
            exited = False
        if time.monotonic() > deadline:
            try:
                proc.kill()
            except Exception:
                pass
            return False
    content = ""
    try:
        with open(result_file, _afd('eA=='), encoding=_afd('f5vyA/k=')) as fp:
            content = fp.read()
    except Exception:
        content = ""
    if exited and content.startswith(_afd('RaQ=')) and proc.returncode == 0:
        return True
    return f"exit={proc.returncode} result={content[:200]!r}"


def _x468f(stem: str, data_folder: str, config: Mapping[str, Any]) -> str:
    return (
        f"{config.get('title', stem)}\n"
        "================================\n"
        + L(_afd('eoTLW7KETwPhBE2gSAw=')) + _afd('AA==')
        + L(_afd('eoTLW7KETwPhBE2gSA8=')).format(folder=data_folder) + _afd('AA==')
        + L(_afd('eoTLW7KETwPhBE2gSA4=')).format(
            author=f"{config.get('author_w')}x{config.get('author_h')}",
            dpi=f"{config.get('author_dpi') or 100}%") + _afd('AA==')
        + L(_afd('eoTLW7KETwPhBE2gSAk=')) + _afd('AA==')
        + L(_afd('eoTLW7KETwPhBE2gSAg=')) + _afd('AA==')
    )
