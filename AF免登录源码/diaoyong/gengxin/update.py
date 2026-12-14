# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b"\xc7\xa4>17}Y'2\xc1\xde\xe6\xda\x16a\x90[\xb6\xae\xafW\x93\xaa\x90"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


















from diaoyong.api import invoke
from diaoyong.server_config import 软件版本号 as _软件版本号, 版本 as _版本

_更新信息 = {"url": "", "changelog": "", "mode": "xz", "version": ""}


def _应用ID():
    from diaoyong.server_config import 服务器
    return 服务器["app_id"]


def 版本分解(v):
    
    s = str(v or "").strip()
    if s.lower().startswith("v"):
        s = s[1:]
    parts = []
    for p in s.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            break
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def 版本低于(local, server):
    
    L, S = 版本分解(local), 版本分解(server)
    n = max(len(L), len(S))
    L = L + (0,) * (n - len(L))
    S = S + (0,) * (n - len(S))
    return L < S


def run_update():
    try:
        code, msg, data = invoke("check_update", {
            "app_id": _应用ID(),
            "version_code": _版本.get("version_code", 0),
            "version": _版本.get("version", _软件版本号),
        })
    except Exception as e:
        return f"请求失败：{e}"
    if code != 0 or not data:
        return f"请求失败：{msg or '服务器返回异常'}"




    compare_mode = (data.get("compare_mode") or data.get("update_compare_mode") or "less_than").lower()
    local_vc = int(_版本.get("version_code", 0) or 0)
    server_vc = int(data.get("latest_version_code", 0) or 0)
    server_v = (data.get("latest_version") or "").strip()
    local_v = str(_版本.get("version", _软件版本号) or "").strip()
    need = bool(data.get("need_update"))
    if server_vc > 0 and local_vc > 0:

        if compare_mode == "exact":
            need = local_vc != server_vc
        elif compare_mode == "greater_than":
            need = local_vc > server_vc
        else:
            need = local_vc < server_vc
    elif server_v:

        if compare_mode == "exact":
            need = local_v != server_v
        elif compare_mode == "greater_than":
            need = 版本低于(server_v, local_v)
        else:
            need = 版本低于(local_v, server_v)
    if not need:
        return "none"          # 服务器判定无需更新
    _更新信息["url"] = str(data.get("update_url", "") or "")
    _更新信息["changelog"] = str(data.get("update_changelog", "") or "")
    _更新信息["version"] = server_v


    mode = str(data.get("update_mode") or "").strip().lower()
    _更新信息["mode"] = "qz" if mode == "qz" else "xz"
    return server_v


def get_update_url():
    
    return _更新信息.get("url", "")


def get_update_changelog():
    
    return _更新信息.get("changelog", "")


def get_update_mode():
    
    return _更新信息.get("mode") or "xz"
