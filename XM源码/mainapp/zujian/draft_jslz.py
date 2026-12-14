import base64 as _afb
_afk = b"\xb6\xe4\xcf\xec4\xfbS\xb2\xd3\xcf\xfb\xca@\xd8\xbc\xc6T\xf6\xcd`\x8a'_\xfa"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


































import os as _os
import gzip as _gzip
import json as _json
import struct as _struct
import hashlib as _hashlib
import re as _re
from datetime import datetime as _dt





def _x984a(node_item) -> str:
    try:
        from mainapp.zujian.image_recognition import card_folder_name
        return str(card_folder_name(node_item) or "").strip() or _afd('6Q==')
    except Exception:
        return _afd('6Q==')


def _node_workflow_name(node_item) -> str:
    


    if node_item is None:
        return _afd('UHhlCaVGtiJeKkxvpGUgIOF3')
    try:
        from mainapp.zujian.image_recognition import _node_workflow_name as _img_wf
        return str(_img_wf(node_item) or "").strip() or _afd('UHhlCaVGtiJeKkxvpGUgIOF3')
    except Exception:
        return _afd('UHhlCaVGtiJeKkxvpGUgIOF3')


def _x0488(node_item) -> str:
    


    if node_item is None:
        return ""
    wf = _node_workflow_name(node_item)
    try:
        from PySide6.QtCore import QStandardPaths
        docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    except Exception:
        return ""
    d = _os.path.join(str(docs or ""), _afd('96Ina54e2Ro2Q20v931Ye8gQeOE='), wf, _afd('U1laCbxNth9LKnli'))
    try:
        _os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


_x8ff4 = b"JS01"
_JSLZ_VERSION = 1
_x289b = 0x0001


def _derive_key() -> bytes:
    
    h = _hashlib.sha256()
    h.update(b"\x4a\x53\x4c\x7a\x5f\x44\x72\x61\x66\x74")
    h.update(b"\x32\x30\x32\x35\x5f\x4a\x53\x4c\x5a")
    h.update(b"\x73\x61\x6c\x74\x5f\x6a\x73\x6c\x7a\x76\x31")
    return h.digest()


def _xor_stream(data: bytes, key: bytes) -> bytes:
    klen = len(key)
    return bytes(b ^ key[i % klen] for i, b in enumerate(data))


def encode_jslz(meta, config, events) -> bytes:
    
    try:
        payload = {
            _afd('24G7jQ=='): meta or {},
            _afd('1Yuhil2c'): config or {},
            _afd('05KqgkCI'): list(events or []),
        }
        json_bytes = _json.dumps(payload, ensure_ascii=False, separators=(_afd('mg=='), _afd('jA=='))).encode(_afd('w5CpwQw='))
        compressed = _gzip.compress(json_bytes, compresslevel=6)
        key = _derive_key()
        encrypted = _xor_stream(compressed, key)
        header = _x8ff4 + _struct.pack(_afd('iqyH'), _JSLZ_VERSION, _x289b)
        return header + encrypted
    except Exception as e:
        raise ValueError(f"编码 .jslz 失败: {e}")


def decode_jslz(raw) -> dict:
    
    if not isinstance(raw, (bytes, bytearray)) or len(raw) < 8:
        raise ValueError(_afd('UHJICI9NthZ5KGRnbDwES7JuYoYWrrlvPgNVaBTVOcG/tdss4GRZets='))
    raw = bytes(raw)
    magic = raw[:4]
    if magic != _x8ff4:
        raise ValueError(_afd('UHJICI9Nuh9HKW56pGAxI9hPJOUHC7tCOwJXQ9Jn2lRGRxxQxPiSrCeat0Bsh+MfCms='))
    version, flags = _struct.unpack(_afd('iqyH'), raw[4:8])
    if version != _JSLZ_VERSION:
        raise ValueError(f".jslz 版本 {version} 不受支持(当前版本 {_JSLZ_VERSION})")
    payload = raw[8:]
    if flags & _x289b:
        key = _derive_key()
        payload = _xor_stream(payload, key)
    try:
        json_bytes = _gzip.decompress(payload)
    except Exception:
        raise ValueError(_afd('XkNsCbpwthZiJ09vbD4qQbBNe4UFiLd5CwF4XtJ2zFdOQB1C1j4cerFKQoQyqrlXFQNuQg=='))
    try:
        obj = _json.loads(json_bytes.decode(_afd('w5CpwQw=')))
    except Exception as e:
        raise ValueError(f"JSON 解析失败: {e}")
    if not isinstance(obj, dict):
        raise ValueError(_afd('XmlGC5xEtjRWKlVzpngAI+h5JPQTz/BVlswpTI0T2TA0TUIu+FVaXvsTYtlilv7T'))
    if _afd('05KqgkCI') not in obj or not isinstance(obj[_afd('05KqgkCI')], list):
        raise ValueError(_afd('XmlGC5xEtjRWKlVzp2QGI+Rn7QX8QjGOxcQqQaMd/Qc='))
    return {
        _afd('24G7jQ=='): obj.get(_afd('24G7jQ==')) or {},
        _afd('1Yuhil2c'): obj.get(_afd('1Yuhil2c')) or {},
        _afd('05KqgkCI'): obj[_afd('05KqgkCI')],
    }




_x941f = _re.compile(_afd('7djx1hbUD+6v8NGWOOiM6wiO/AbX'))


def sanitize_draft_name(s, fallback=_afd('U25nCIln')):
    
    try:
        s = str(s or "").strip()
    except Exception:
        s = ""
    if not s:
        s = fallback
    s = _x941f.sub(_afd('6Q=='), s)
    if len(s) > 80:
        s = s[:80].rstrip() or fallback
    return s


def default_draft_name() -> str:
    
    try:
        return _afd('U25nCIlnDA==') + _dt.now().strftime(_afd('k73qgRGfDJeb6rbvEw=='))
    except Exception:
        return _afd('U25nCIln')


def draft_dir_for(main_window, script_name) -> str:
    








    try:
        name = str(script_name or "").strip()
    except Exception:
        name = ""
    if not name:
        return ""
    base = ""

    try:
        from mainapp.zujian import app_settings
        custom = str(app_settings.load_settings().get(_afd('U1laCbxNth9LKnlipGUxIelY'), "") or "").strip()
        if custom:
            base = custom
    except Exception:
        base = ""
    if not base:
        try:
            base = str(main_window.default_workflow_dir() or "")
        except Exception:
            base = ""
    if not base:
        return ""
    d = _os.path.join(base, name, _afd('U1laCbxNth9LKnli'))
    try:
        _os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def card_draft_base_dir(node_item) -> str:
    """本卡片录制数据的**父目录** (「AF自动化工作流/工作流名/录制存储」)。"""
    return _x0488(node_item)


def resolve_card_draft_folder_name(node_item, parent: str = "") -> str:
    """该卡片在录制存储目录下**已经在用的**文件夹名 (跨语言稳定)。

    文件夹名里的标题会随界面语言变 (录制 / 錄製 / 녹화 / Record): 换一次语言就
    会算出另一个名字, 而 .jslz / .pfz 是按文件夹名找的 —— 现场表现就是"切了语言
    之后录制卡片里的数据没了", 同时目录里凭空多出一份空的。
    这里按卡片ID 把已经在用的那份认回来 (见 image_recognition.resolve_card_folder_name)。
    """
    base = str(parent or "") or card_draft_base_dir(node_item)
    try:
        from mainapp.zujian.image_recognition import resolve_card_folder_name
        got = str(resolve_card_folder_name(base, node_item) or "").strip()
        if got:
            return got
    except Exception:
        pass
    return _x984a(node_item)


def card_draft_dir_for(node_item) -> str:
    












    parent = _x0488(node_item)
    if not parent:
        return ""
    if node_item is None:
        return ""
    folder = resolve_card_draft_folder_name(node_item, parent)
    if not folder or folder == _afd('6Q=='):
        return ""
    d = _os.path.join(parent, folder)
    try:
        _os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def card_draft_path_for(node_item, draft_name) -> str:
    


    sub = card_draft_dir_for(node_item)
    if not sub:
        return ""
    try:
        safe = sanitize_draft_name(str(draft_name or ""), fallback="")
    except Exception:
        safe = ""
    if not safe:
        return ""
    return _os.path.join(sub, f"{safe}.jslz")


def cleanup_card_draft_dir(node_item) -> bool:
    


    if node_item is None:
        return False
    parent = _x0488(node_item)
    if not parent:
        return False
    # 删的必须是**磁盘上真实在用的那一份**; 顺带把"当前语言算出来的新名字"也带上
    # (老版本换语言时可能已经建过一份空的), 免得留下垃圾目录。
    folders = []
    try:
        folders.append(resolve_card_draft_folder_name(node_item, parent))
    except Exception:
        pass
    try:
        folders.append(_x984a(node_item))
    except Exception:
        pass
    parent_n = _os.path.normpath(parent)
    ok = False
    for folder in folders:
        if not folder or folder == _afd('6Q=='):
            continue
        target = _os.path.normpath(_os.path.join(parent, folder))
        if not target.startswith(parent_n + _os.sep):
            continue
        try:
            import shutil as _shutil
            if _os.path.isdir(target):
                _shutil.rmtree(target, ignore_errors=True)
            ok = True
        except Exception:
            continue
    return bool(ok)


def rename_card_draft_dir(node_item, old_folder) -> bool:
    


    if node_item is None:
        return False
    if not old_folder:
        return False
    parent = _x0488(node_item)
    if not parent:
        return False
    new_folder = _x984a(node_item)
    if not new_folder or new_folder == _afd('6Q=='):
        return False
    old_root = _os.path.join(parent, old_folder)
    new_root = _os.path.join(parent, new_folder)
    if not _os.path.isdir(old_root):
        return False
    if _os.path.normpath(old_root) == _os.path.normpath(new_root):
        return True
    try:
        import shutil as _shutil
        if _os.path.exists(new_root):
            return False
        _shutil.move(old_root, new_root)
        return True
    except Exception:
        return False
