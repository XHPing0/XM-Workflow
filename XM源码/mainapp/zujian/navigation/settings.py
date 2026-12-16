"""Navigation settings. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, DEFAULTS, Dict, List, Optional, make_settings, os,
)


def merge_settings(base: Optional[Dict[str, Any]],
                   over: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """两份「寻路设定」合并: **over 优先, base 里其余的键原样保留**。

    **绝不许用"整份替换"**: ⑤ 页面板只管它自己有的那些键, 卡片里还有别的来源写
    进去的键 —— 最典型的就是 ① 页「2D 导航盘」写进去的 nav_outer_px /
    nav_inner_px / view_anchor_x/y (盘心 = 角色在屏幕上的位置, 半径 = 鼠标轨道)。

    整份替换会把它们悄悄抹掉, 而**界面上一点异常都看不出来**: 盘还在屏幕上好好
    摆着 (它的几何存在「寻路录制配置」里), 只是引擎读不到了 —— 于是退回"没有盘"
    的老路: 指针按一个没标定的比例换算, 贴在角色脚边/内圈里点击, 角色几乎不动。
    现场原话就是"鼠标总是在内圈点击一下, 怎么都不上外环"。
    """
    out = dict(base) if isinstance(base, dict) else {}
    if isinstance(over, dict):
        out.update(over)
    return out


def settings_from_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """卡片参数 -> 引擎设定。

    两份参数合并:
      「寻路按键配置」—— ④ 页那一栏键位 (前/后/左/右/加速/自动加速);
      「寻路设定」    —— ⑤ 页的全部可调项。
    单独拆开是为了让键位保持它原来的位置不动 (老卡片的参数一个字节都不用改),
    同时 ⑤ 页可以自由增删参数。
    """
    st = make_settings(None)
    params = dict(params or {}) if isinstance(params, dict) else {}
    keys = params.get("寻路按键配置")
    if isinstance(keys, dict):
        mapping = {"前": "key_fwd", "后": "key_back", "左": "key_left",
                   "右": "key_right", "加速": "key_sprint",
                   "自动加速": "auto_sprint"}
        for src, dst in mapping.items():
            if keys.get(src) not in (None, ""):
                st[dst] = keys.get(src)
    conf = params.get("寻路设定")
    if isinstance(conf, dict):
        for k, v in conf.items():
            if v is None:
                continue
            st[k] = v
    # 「④ 回放测试」页那个「自动加速」勾选框与 ⑤ 页的「启用自动加速」是**同一个
    # 开关**: 勾上就一定开 (用户勾它就是要加速, 不该被另一页的默认值悄悄压掉)。
    if bool(st.get("auto_sprint")):
        st["sprint_enable"] = True
    return st


def params_from_settings(st: Dict[str, Any]) -> Dict[str, Any]:
    """引擎设定 -> 只留**与默认值不同**的那些 (卡片参数保持精简)。"""
    out: Dict[str, Any] = {}
    for k, v in (st or {}).items():
        if k not in DEFAULTS:
            continue
        if isinstance(v, float) and isinstance(DEFAULTS[k], (int, float)):
            if abs(float(v) - float(DEFAULTS[k])) < 1e-9:
                continue
        if v == DEFAULTS[k]:
            continue
        out[k] = v
    return out


def icon_png_candidates(pfz_path: str) -> List[str]:
    """角色图标模板可能待的地方 (按可信度排序)。

    录制页把模板同时放在两个地方: .pfz 旁边的 <名字>.icon.png (给人看、可替换),
    以及卡片参数里的 base64 (跟着卡片走)。两个都认。
    """
    out = []
    p = str(pfz_path or "").strip()
    if p:
        out.append(p + ".icon.png")
        base, _ext = os.path.splitext(p)
        out.append(base + ".icon.png")
    return out


def load_icon_png(pfz_path: str,
                  params: Optional[Dict[str, Any]] = None) -> Optional[bytes]:
    """取角色图标模板的 PNG 字节 (没有就 None)。"""
    for cand in icon_png_candidates(pfz_path):
        try:
            if os.path.isfile(cand):
                with open(cand, "rb") as fh:
                    data = fh.read()
                if data:
                    return data
        except Exception:
            continue
    try:
        b64 = str((params or {}).get("寻路图标模板") or "").strip()
        if b64:
            import base64
            return base64.b64decode(b64)
    except Exception:
        pass
    return None


# 四个朝向的标称角度 (罗盘角: 0=正北, 顺时针) —— 与"第 N 张模板 = 朝向 N 度"
# 那条约定同一套。文件名后缀也在这里定: 正北沿用老的 <名字>.icon.png (老卡片、
# 老脚本一个字节都不用改), 东/南/西各加一个后缀。
ICON_QUAD_ANGLES = (0.0, 90.0, 180.0, 270.0)
ICON_QUAD_SUFFIX = {0.0: "", 90.0: "_e", 180.0: "_s", 270.0: "_w"}
ICON_QUAD_PARAM = "寻路图标四向"


def icon_quad_candidates(pfz_path: str):
    """四个朝向的抠图可能待的地方 -> [(角度, 路径), ...] (按可信度排序)。

    为什么要有这一路 (用户的原话): "这款 2D 游戏里角色前后左右不同朝向的图标会
    被**拉伸变形**, 而我只抠了正北一张, 拿它旋转出来的 360° 模板对不上实际的
    图标"。四个朝向各抠一张之后, 引擎就能按**实测形状**生成 360° 模板, 而不是
    拿一张硬转 (见 core.IconNCC 的 anchors)。

    正北仍然是老文件名 (<名字>.icon.png): 老卡片/老脚本不用改任何东西, 也是
    "只抠了正北"那一档的默认来源。
    """
    out = []
    p = str(pfz_path or "").strip()
    if not p:
        return out
    for deg in ICON_QUAD_ANGLES:
        suf = ICON_QUAD_SUFFIX.get(deg, "")
        for base in (p, os.path.splitext(p)[0]):
            out.append((float(deg), base + ".icon" + suf + ".png"))
    return out


def load_icon_quads(pfz_path: str,
                    params: Optional[Dict[str, Any]] = None):
    """四个朝向的抠图 -> [(角度, PNG 字节), ...] (缺哪个就少哪个)。

    只在**真的有两张以上**时才返回 (一张 = 与单模板完全等价, 走老路更省) ——
    少了这条判断, 只有一个正北模板的卡片会被塞进"锚点"那条路, 白白多一次画布
    搬移, 日志里还会说"四朝向真实形状 1 张"。
    """
    got = {}
    for deg, path in icon_quad_candidates(pfz_path):
        if deg in got:
            continue
        try:
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    data = fh.read()
                if data:
                    got[deg] = data
        except Exception:
            continue
    try:
        blob = (params or {}).get(ICON_QUAD_PARAM)
        if isinstance(blob, dict):
            import base64
            for k, v in blob.items():
                try:
                    deg = float(k) % 360.0
                except Exception:
                    continue
                if deg in got or not v:
                    continue
                got[deg] = base64.b64decode(str(v))
    except Exception:
        pass
    if len(got) < 2:
        return []
    return sorted(got.items(), key=lambda kv: kv[0])


def _icon_quads_of(rec, st: Dict[str, Any]):
    """从 RecData 上挂的"四朝向抠图"里取锚点 (与 _icon_png_of 同一条纪律:
    引擎不碰文件系统, 由调用方读好挂在 rec 上)。"""
    for attr in ("play_icon_quads", "icon_quads"):
        try:
            v = getattr(rec, attr, None)
            if v:
                return list(v)
        except Exception:
            continue
    return []


def _icon_png_of(rec, st: Dict[str, Any]) -> Optional[bytes]:
    """从 RecData 上挂的图标信息里取模板。

    引擎不碰文件系统 —— 图标由调用方读好挂在 rec 上 (rec.icon_png 或
    rec.play_icon_png), 这样离线自检只要塞一个字节串就能覆盖整条图标链路。
    """
    for attr in ("play_icon_png", "icon_png"):
        try:
            v = getattr(rec, attr, None)
            if v:
                return bytes(v)
        except Exception:
            continue
    return None
