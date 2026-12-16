# -*- coding: utf-8 -*-























from __future__ import annotations
import base64 as _afb
_afk = b'\x0b\x98\x9a\xb8\xeb\x87\xe8)V\xcbN5\xe8\xbc\xb5\x86#{2\xcd5\xaf\x08\xa6'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import base64
import json
import math
import os
import re
import time
from typing import List, Optional, Tuple




try:
    import numpy as np
except Exception:
    np = None

try:
    import cv2
except Exception:
    cv2 = None

_x8b76 = np is not None
_HAS_CV = cv2 is not None





def _checked_file_path(path) -> Optional[str]:
    p = str(path or "").strip()
    if not p:
        return None
    parts = re.split(_afd('UMTGl7as'), p)
    if any(seg == _afd('JbY=') for seg in parts):
        return None
    try:
        return os.path.normpath(p)
    except Exception:
        return None





def make_debug_dump_dir() -> Optional[str]:






    try:
        from PySide6.QtCore import QStandardPaths
        base = (QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
                or QStandardPaths.writableLocation(QStandardPaths.HomeLocation))
        d = _checked_file_path(os.path.join(
            base, _afd('7jchUFwoAJnVI+Ggtw==') + time.strftime(_afd('LsG/1c7jtwwe7gMQuw=='))))
        if not d:
            return None
        from pathlib import Path
        Path(d).mkdir(parents=True, exist_ok=True)
        return d
    except Exception:
        return None


def qimage_to_bgr(img) -> _afd('Zei01o/mmls3sm5JyPLa6EY='):

    if img is None or img.isNull():
        return None
    try:
        w = int(img.width())
        h = int(img.height())
        if w <= 0 or h <= 0:
            return None
        from PySide6.QtGui import QImage
        fmt = img.format()
        conv = img
        if fmt != QImage.Format_RGB888:
            conv = img.convertToFormat(QImage.Format_RGB888)
        ptr = conv.constBits()
        if ptr is None:
            return None
        buf = np.frombuffer(ptr, dtype=np.uint8)
        bpl = int(conv.bytesPerLine())
        need = h * bpl
        if buf.size < need:
            return None
        arr = buf[:need].reshape((h, bpl))
        arr = arr[:, : w * 3].reshape((h, w, 3)).copy()
        return arr[:, :, ::-1]
    except Exception:
        return None


def bgr_to_qimage(arr) -> _afd('ZPrw3YjzyFV2hSFbjQ=='):

    if arr is None or _x8b76 is False:
        return None
    try:
        from PySide6.QtGui import QImage
        b = np.ascontiguousarray(arr[:, :, ::-1])
        h, w = b.shape[:2]
        return QImage(b.data, w, h, w * 3, QImage.Format_RGB888).copy()
    except Exception:
        return None


def to_gray_bgr(arr) -> _afd('Zei01o/mmls3sm5JyPLa6EY='):

    if arr is None or _HAS_CV:
        try:
            return cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
        except Exception:
            pass
    if _x8b76:
        try:
            b = arr[:, :, 0].astype(np.int32)
            g = arr[:, :, 1].astype(np.int32)
            r = arr[:, :, 2].astype(np.int32)
            return ((r * 299 + g * 587 + b * 114 + 500) // 1000).astype(np.uint8)
        except Exception:
            pass
    return None


def _downscale(gray, factor: int = 2):
    if gray is None or factor <= 1:
        return gray
    if _HAS_CV:
        try:
            return cv2.resize(gray, (gray.shape[1] // factor, gray.shape[0] // factor),
                              interpolation=cv2.INTER_AREA)
        except Exception:
            pass
    if _x8b76:
        try:
            h, w = gray.shape
            return gray[: h - h % factor : factor, : w - w % factor : factor]
        except Exception:
            pass
    return gray


def frames_nearly_identical(gray_a, gray_b, max_mean_diff: float = 2.0) -> bool:










    if gray_a is None or gray_b is None or _x8b76 is False:
        return False
    try:
        if gray_a.shape != gray_b.shape:
            return False
        step = 2
        a = gray_a[::step, ::step].astype(np.int16)
        b = gray_b[::step, ::step].astype(np.int16)
        return float(np.abs(a - b).mean()) < float(max_mean_diff)
    except Exception:
        return False


def hud_write_mask(mov, cur_gray=None, prev_gray=None, motion=None,
                   theta: float = 0.0, mov_thresh: float = 0.5,
                   edge_band: float = 0.03, grow_ratio: int = 20,
                   smooth: int = 5):
    """由「帧间差分 EMA」得到**写图掩膜** (float32: 1=地图内容该写, 0=固定 HUD 不写)。

    捕捉框里除了跟着角色滚动的小地图, 还有**钉在画面上不动**的东西 (小地图边框 /
    血条 / 文字 / 网格线), 拼进大地图就是一层洗不掉的脏东西。

    判据只有一条: **贴边 + 帧间不动**。边框 / 血条 / 文字基本都长在画面边上, 或者
    和边连成一片; 所以只认贴边的那一圈 (edge_band), 再从那一圈往画面内长进静止区
    (grow_ratio)。

    **画面中间的大块静止区一律照写**。这一条是整个函数的重点: 一片平坦地形 (草地 /
    水面 / 沙地内部没有纹理可动) 帧间差分同样接近 0。只按「帧间不动 = HUD」判, 它
    会被整块拒掉 —— 地图上留下一块**永远补不回来的黑斑**, 因为那块地方每一帧都不动、
    每一帧都被拒 (现场: 「那几块走多少遍都是黑的, 周围有纹理的地方生成得很快, 只走
    一遍就永远补不上」)。仿真里这些被拒掉的块量出来灰度 std 只有 2。

    试过但**不通**的一条, 记在这里免得再走: 用「把上一帧按地图位移对齐之后仍然对不上」
    来认钉在画面上的**细**东西 (网格线 / 刻度)。
      * 它对**竖着的**线在玩家沿竖直方向走时完全无效 —— 线和位移平行, 自己和自己
        对齐, 一条证据都收不到 (合成场景实测: 只认出 22~37%);
      * 反过来, 地图上真正在动的特征边缘因为插值/噪声被误判成「对不上」, 平坦区
        42% 被拒 —— 正好把上面那条黑斑的老毛病带回来。
    两个方向都错, 所以整条撤掉了。真要认网格线, 得换思路 (例如「在**画面坐标**里
    长期恒暗」), 不要在「帧间差分」这条路上接着加条件。

    参数里的 cur_gray / prev_gray / motion / theta 保留只是为了调用方不用改签名,
    当前判据不用它们。

    返回 None 表示「这一帧的 HUD 占比太小, 不该用它挡写图」(调用方用兜底掩膜)。
    """
    if mov is None or _x8b76 is False or _HAS_CV is False:
        return None
    try:
        h, w = mov.shape[:2]
        static = (mov <= float(mov_thresh))
        # ---- (1) 贴边的大块 HUD ----
        hud = np.zeros((h, w), bool)
        _band = max(3, int(round(min(h, w) * float(edge_band))))
        _edge = np.zeros((h, w), bool)
        _edge[:_band, :] = True
        _edge[-_band:, :] = True
        _edge[:, :_band] = True
        _edge[:, -_band:] = True
        _seed = static & _edge
        if _seed.any():
            _k = max(7, (min(h, w) // max(2, int(grow_ratio))) | 1)
            hud = static & cv2.dilate(_seed.astype(np.uint8),
                                      np.ones((_k, _k), np.uint8)).astype(bool)
        hud_u8 = hud.astype(np.uint8)
        if int(smooth) >= 3:
            # 只对第 1 条做形态学平滑 (抹掉前沿的小台阶)。**不能对第 2 条做**:
            # 开运算会把网格线这种细结构整个抹掉, 那正是要挡的东西。
            _k2 = np.ones((int(smooth), int(smooth)), np.uint8)
            hud_u8 = cv2.morphologyEx(hud_u8, cv2.MORPH_OPEN, _k2)
            hud_u8 = cv2.morphologyEx(hud_u8, cv2.MORPH_CLOSE, _k2)
        # ---- (2) 「对齐后仍然对不上」= 钉在画面上的细结构? ----
        # **量过了, 这条路不通, 不要再走** (tools/pf_diag 里的合成场景: 会动的地图
        # + 钉在画面上的细网格): 把上一帧按地图位移对齐之后, 竖着的网格线在**玩家
        # 沿竖直方向走**时是**自己和自己对齐**的 —— 它对不上这件事根本不存在, 一条
        # 都认不出来; 而地图上真正在动的特征边缘因为插值/噪声被判成"对不上", 反而
        # 把平坦区 42% 全拒掉 (那正是"黑块"的老毛病)。两个方向都错, 所以整条删掉。
        hud_u8 = cv2.dilate(hud_u8, np.ones((3, 3), np.uint8))
        cand = 1.0 - hud_u8.astype(np.float32)
        if float((cand > 0.5).mean()) >= 0.15:
            return cand
        return None
    except Exception:
        return None


def scene_changed(gray_a, gray_b, thresh: float = 2.0) -> bool:











    if gray_a is None or gray_b is None or _x8b76 is False:
        return False
    try:
        if gray_a.shape != gray_b.shape:
            return True
        if _HAS_CV:
            ga = cv2.GaussianBlur(gray_a, (0, 0), 1.5)
            gb = cv2.GaussianBlur(gray_b, (0, 0), 1.5)
            d = cv2.absdiff(ga, gb)
            h, w = d.shape[:2]
            small = (max(1, w // 8), max(1, h // 8))
            db = cv2.resize(d, small, interpolation=cv2.INTER_AREA)
            return float(db.max()) > float(thresh)
        d = np.abs(gray_a.astype(np.int16) - gray_b.astype(np.int16))
        h, w = d.shape
        db = d[: h - h % 8, : w - w % 8] \
            .reshape(h // 8, 8, w // 8, 8).mean(axis=(1, 3))
        return float(db.max()) > float(thresh)
    except Exception:
        return False





def rot2(x: float, y: float, a: float) -> Tuple[float, float]:

    ca, sa = math.cos(a), math.sin(a)
    return (x * ca - y * sa, x * sa + y * ca)


def wrap_angle(a: float) -> float:

    a = math.fmod(a, 2.0 * math.pi)
    if a > math.pi:
        a -= 2.0 * math.pi
    elif a <= -math.pi:
        a += 2.0 * math.pi
    return a


def _st_float(st, key: str, dflt: float) -> float:
    """设定字典里取一个浮点开关, **坏值一律退回默认** (不抛)。

    为什么单独抽出来: 这些开关是在 Icon360 的构造函数里读的, 而构造函数外面包着
    try/except —— 里面抛一次就变成"图标库整个不可用", 界面上只表现为"图标老是
    认不到"。所以取值这一步必须自己不抛。
    """
    try:
        v = (st or {}).get(key)
        return float(dflt) if v is None else float(v)
    except Exception:
        return float(dflt)


def _st_int(st, key: str, dflt: int) -> int:
    try:
        v = (st or {}).get(key)
        return int(dflt) if v is None else int(float(v))
    except Exception:
        return int(dflt)


def _st_bool(st, key: str, dflt: bool) -> bool:
    try:
        v = (st or {}).get(key)
        if v is None:
            return bool(dflt)
        if isinstance(v, str):
            return v.strip().lower() not in ("", "0", "false", "no", "off")
        return bool(v)
    except Exception:
        return bool(dflt)
