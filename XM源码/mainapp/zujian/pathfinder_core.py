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





class MatchResult:
    __slots__ = (_afd('b+A='), _afd('b+E='), _afd('ePv1yo4='), _afd('ZPM='), _afd('avb91I4='))

    def __init__(self, dx: float = 0.0, dy: float = 0.0, score: float = 0.0,
                 ok: bool = False, angle: float = 0.0):
        self.dx = dx
        self.dy = dy
        self.score = score
        self.ok = ok
        self.angle = angle

    def __repr__(self):
        return (f"MatchResult(dx={self.dx:.1f}, dy={self.dy:.1f}, "
                f"angle={math.degrees(self.angle):.1f}deg, "
                f"score={self.score:.3f}, ok={self.ok})")


def _xc039(scores, bx: int, by: int, step: int = 1):
    
    try:
        h, w = scores.shape
        if bx <= 0 or by <= 0 or bx >= w - 1 or by >= h - 1:
            return 0.0, 0.0
        s = scores
        sx = (s[by, bx - 1] - s[by, bx + 1]) / (2.0 * (s[by, bx - 1] - 2.0 * s[by, bx] + s[by, bx + 1]) + 1e-9)
        sy = (s[by - 1, bx] - s[by + 1, bx]) / (2.0 * (s[by - 1, bx] - 2.0 * s[by, bx] + s[by + 1, bx]) + 1e-9)
        return float(sx * step), float(sy * step)
    except Exception:
        return 0.0, 0.0


def _xc7c2(region, templ, mask):
    







    scores = cv2.matchTemplate(region, templ, cv2.TM_CCORR_NORMED, mask=mask)
    return np.clip(np.nan_to_num(scores, nan=-1.0, posinf=-1.0, neginf=-1.0),
                   -1.0, 1.0)


def _x6561(prev_gray, templ, guess_dx: float, guess_dy: float,
                       radius: float, mask=None):
    





    if prev_gray is None or templ is None or _HAS_CV is False:
        return None
    try:
        ph, pw = prev_gray.shape
        th, tw = templ.shape
        if tw > pw or th > ph:
            return None
        cx0 = pw / 2.0 + float(guess_dx) - tw / 2.0
        cy0 = ph / 2.0 + float(guess_dy) - th / 2.0
        x0 = int(max(0, math.floor(cx0 - radius)))
        x1 = int(min(pw - tw, math.ceil(cx0 + radius)))
        y0 = int(max(0, math.floor(cy0 - radius)))
        y1 = int(min(ph - th, math.ceil(cy0 + radius)))
        if x1 < x0 or y1 < y0:
            return None
        region = prev_gray[y0: y1 + th, x0: x1 + tw]
        if mask is None:
            scores = cv2.matchTemplate(region, templ, cv2.TM_CCOEFF_NORMED)
        else:
            scores = _xc7c2(region, templ, mask)
        _mn, _mx, _mnl, mxl = cv2.minMaxLoc(scores)
        bx, by = mxl
        sx, sy = _xc039(scores, bx, by)
        dx = x0 + bx + tw / 2.0 + sx - pw / 2.0
        dy = y0 + by + th / 2.0 + sy - ph / 2.0
        return (float(dx), float(dy), float(_mx))
    except Exception:
        return None


def _xbb41(img, ratio: float):
    
    h, w = img.shape[:2]
    tw = max(12, min(w - 2, int(w * ratio)))
    th = max(12, min(h - 2, int(h * ratio)))
    tx = (w - tw) // 2
    ty = (h - th) // 2
    return img[ty: ty + th, tx: tx + tw], tx, ty


def derotate(img, angle_rad: float):
    





    if img is None or _HAS_CV is False:
        return img
    a = float(angle_rad)
    if abs(a) < 1e-6:
        return img
    h, w = img.shape[:2]
    cx, cy = w / 2.0, h / 2.0
    ca, sa = math.cos(a), math.sin(a)

    M = np.array([[ca, sa, cx - ca * cx - sa * cy],
                  [-sa, ca, cy + sa * cx - ca * cy]], dtype=np.float32)
    try:
        return cv2.warpAffine(img, M, (w, h),
                              flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    except Exception:
        return img


_x2848 = {}




import os as _os
_x2c73 = not _os.environ.get(_afd('W97F9qTYsmwEhAl0vPk='))
_x4b92 = not _os.environ.get(_afd('W97F9qTYrGwBjgdyoOg='))
_x179c = not _os.environ.get(_afd('W97F9qTYq2UXhh4='))
del _os


def _xd510(w: int, h: int):
    

    key = (int(w), int(h))
    win = _x2848.get(key)
    if win is None:
        win = cv2.createHanningWindow(key, cv2.CV_64F)
        if len(_x2848) > 8:
            _x2848.clear()
        _x2848[key] = win
    return win


def _x5d0b(prev_gray, cur_gray):
    





    if prev_gray is None or cur_gray is None or _HAS_CV is False:
        return None
    try:
        ph, pw = prev_gray.shape
        hann = _xd510(pw, ph)
        shift, resp = cv2.phaseCorrelate(prev_gray.astype(np.float64),
                                         cur_gray.astype(np.float64), hann)
        return (-float(shift[0]), -float(shift[1]), float(resp))
    except Exception:
        return None


def _x3771(img, templ, dx: float, dy: float, mask=None) -> float:
    
    try:
        ih, iw = img.shape
        th, tw = templ.shape
        x0 = int(round(iw / 2.0 + dx - tw / 2.0))
        y0 = int(round(ih / 2.0 + dy - th / 2.0))
        if x0 < 0 or y0 < 0 or x0 + tw > iw or y0 + th > ih:
            return 0.0
        w = img[y0: y0 + th, x0: x0 + tw].astype(np.float32)
        t = templ.astype(np.float32)
        if mask is not None:
            w = w * mask
            t = t * mask
            n = max(1.0, float(mask.sum()))
            w = w - (w.sum() / n)
            t = t - (t.sum() / n)
        else:
            w = w - w.mean()
            t = t - t.mean()
        d = math.sqrt(float((w * w).sum()) * float((t * t).sum())) + 1e-9
        return float((w * t).sum() / d)
    except Exception:
        return 0.0


def _x3b9c(prev_gray, cur_gray, result: MatchResult, max_delta: int,
                     derot_angle: float = 0.0):
    













    ph = _x5d0b(prev_gray, cur_gray)
    if ph is None:
        return result
    sx, sy, resp = ph
    if resp < 0.12:
        return result
    if abs(sx) > max_delta or abs(sy) > max_delta:
        return result
    if abs(sx - result.dx) <= 4.0 and abs(sy - result.dy) <= 4.0:
        return result
    if not result.ok:
        return result
    D0 = cur_gray
    templ0, _tx, _ty = _xbb41(D0, 0.5)
    m0 = _x5813(cur_gray.shape[1], cur_gray.shape[0], templ0)
    sc0 = _x3771(prev_gray, templ0, sx, sy, mask=m0)
    a_pick = 0.0
    sc = sc0
    if abs(derot_angle) > 1e-6:
        templ_a, _tx2, _ty2 = _xbb41(derotate(cur_gray, derot_angle), 0.5)
        sc_a = _x3771(prev_gray, templ_a, sx, sy, mask=m0)
        if sc_a > sc0 + 0.02:
            a_pick = derot_angle
            sc = sc_a
    if sc < 0.3:
        return result
    return MatchResult(dx=sx, dy=sy, score=sc, ok=True, angle=a_pick)


def _blur_for_match(gray, sigma: float = 2.0):
    """高通: gray - GaussianBlur(gray)。突出的是**细节**(边缘、文字、图标)。"""
    












    if gray is None or _HAS_CV is False:
        return gray
    try:
        h, w = gray.shape[:2]
        if h < 24 or w < 24:
            return gray
        g = gray.astype(np.float32)
        return g - cv2.GaussianBlur(g, (0, 0), max(0.3, float(sigma)))
    except Exception:
        return gray


def _x_lowpass(gray, sigma: float):
    """低通: GaussianBlur(gray)。留下的是**大结构**(路网、水域、地形边界)。

    它和高通是互补的两条通道, 缺一不可:
      * 高通 (上面那个) 对细节敏感 —— 同一套渲染出来的两帧之间最好用;
      * 低通丢掉细节, 只比大结构 —— 当两张图来自**不同渲染**时 (实时小地图
        是一套画法, 游戏按 M 打开的大地图是另一套: 地名文字大小差好几倍、
        图标不一样), 高通恰恰把最不一致的文字和图标放大了, 分数自然上不去。
        现场「看上去明明对得上, 就是匹配不到」就是这么来的。
    """
    try:
        if gray is None or _HAS_CV is False:
            return gray
        h, w = gray.shape[:2]
        if h < 24 or w < 24:
            return gray
        g = gray.astype(np.float32)
        return cv2.GaussianBlur(g, (0, 0), max(0.5, float(sigma)))
    except Exception:
        return gray


def _bandpass(gray, sigma_lo: float = 1.5, sigma_hi: float = 6.0):
    """带通: GaussianBlur(σ_lo) - GaussianBlur(σ_hi)。

    高通 (_blur_for_match) 把最高频那一段也留着 —— 那一带里几乎只有噪声与
    视频压缩块; 低通 (_x_lowpass) 又会把「大块明暗」一起带进来。当两张图来自
    **不同渲染**、其中一张还叠着半透明小地图透出来的底层 3D 画面时, 只有中间
    这一段是两边真正共有的东西 (街道/建筑边缘、文字轮廓)。

    实测 (tools/_probe_translucent_match.py, 底层透出 25%, 真位置匹配分):
        现役低通 0.734 / 高通 σ=2 0.652 / 带通 1.5-6 **0.783**;
        不透明小地图对照: 低通 0.924 / 带通 0.911 —— 所以它只在半透明时值。
    """
    try:
        if gray is None or _HAS_CV is False:
            return gray
        h, w = gray.shape[:2]
        if h < 24 or w < 24:
            return gray
        g = gray.astype(np.float32)
        lo = max(0.3, float(sigma_lo))
        hi = max(lo + 0.5, float(sigma_hi))
        return (cv2.GaussianBlur(g, (0, 0), lo)
                - cv2.GaussianBlur(g, (0, 0), hi))
    except Exception:
        return gray


def _x58e0(img):
    









    if img is None or _x8b76 is False or _HAS_CV is False:
        return img
    try:
        h, w = img.shape[:2]
        if h < 32 or w < 32:
            return img
        key = (h, w)
        mask = _x241d.get(key)
        if mask is None:
            r = min(h, w) * 0.5 - 1.0
            yy, xx = np.ogrid[0:h, 0:w]
            mask = ((xx - (w - 1) / 2.0) ** 2
                    + (yy - (h - 1) / 2.0) ** 2) <= (r * r)
            _x241d[key] = mask
        out = img.copy()
        out[~mask] = 0
        return out
    except Exception:
        return img


_x241d = {}








MATCH_ICON_RATIO = 0.12
_x1ff2 = {}

_ICON_HOLE_CACHE = {}


def icon_hole_mask(shape, ratio: float = None):
    """匹配用的中心「挖洞」掩膜 (1 = 参与匹配, 0 = 挖掉)。

    帧中央那枚角色图标/箭头在**底图上并不存在** —— 录制时它被 write_mask 挡在
    底图之外。留在模板里, 它就是一块与地图无关的高对比图案: 既拉低相关分,
    又会在「每个曾经记录过的位置」上凭空造出假峰 (它只在那些位置才对得上)。

    shape 是**模板**的 (h, w); 半径按较短边 × MATCH_ICON_RATIO (与录制侧
    estimate_shift 用的中心盘同一套口径)。掩膜按尺寸缓存, 逐帧调用不重建。
    """
    try:
        h, w = int(shape[0]), int(shape[1])
    except Exception:
        return None
    if h < 8 or w < 8:
        return None
    r = float(MATCH_ICON_RATIO if ratio is None else ratio) * float(min(h, w))
    if r <= 1.5:
        return None
    key = (h, w, round(r, 3))
    m = _ICON_HOLE_CACHE.get(key)
    if m is None:
        yy, xx = np.mgrid[0:h, 0:w]
        m = np.ones((h, w), np.float32)
        m[((xx - (w - 1) / 2.0) ** 2
           + (yy - (h - 1) / 2.0) ** 2) <= (r * r)] = 0.0
        if len(_ICON_HOLE_CACHE) > 32:
            _ICON_HOLE_CACHE.clear()
        _ICON_HOLE_CACHE[key] = m
    return m


def _x5813(frame_w: int, frame_h: int, patch):
    





    ph, pw = patch.shape[:2]
    key = (int(frame_w), int(frame_h), int(pw), int(ph))
    m = _x1ff2.get(key)
    if m is None:
        m = np.ones((ph, pw), dtype=np.float32)
        r = min(int(frame_w), int(frame_h)) * MATCH_ICON_RATIO
        if r > 3.0:
            yy, xx = np.mgrid[0:ph, 0:pw]
            d2 = (xx - pw / 2.0) ** 2 + (yy - ph / 2.0) ** 2
            m[d2 <= r * r] = 0.0
        _x1ff2[key] = m
    return m


def _xc397(prev_gray, cur_gray, shift_x: float = 0.0, shift_y: float = 0.0):
    








    if prev_gray is None or cur_gray is None or _x8b76 is False:
        return None
    try:
        h, w = prev_gray.shape
        if h < 64 or w < 64 or abs(h - cur_gray.shape[0]) > 2 \
                or abs(w - cur_gray.shape[1]) > 2:
            return None
        na = 360
        th = np.linspace(0.0, 2.0 * math.pi, na, endpoint=False)
        ca, sa = np.cos(th), np.sin(th)
        r0 = min(w, h) * 0.28
        r1 = min(w, h) * 0.46
        rr = np.arange(r0, r1, 2.0)
        dx = ca[None, :] * rr[:, None]
        dy = sa[None, :] * rr[:, None]
        cx, cy = w / 2.0, h / 2.0

        def profile(img, ox, oy):
            xi = np.clip(np.round(ox + dx).astype(np.int32), 0, w - 1)
            yi = np.clip(np.round(oy + dy).astype(np.int32), 0, h - 1)
            return img[yi, xi].astype(np.float32)

        pa = profile(prev_gray, cx, cy)

        pb = profile(cur_gray, cx - shift_x, cy - shift_y)
        pa = pa - pa.mean()
        pb = pb - pb.mean()
        na2 = np.sqrt((pa * pa).sum()) + 1e-9
        nb2 = np.sqrt((pb * pb).sum()) + 1e-9



        corr = np.fft.irfft(
            np.fft.rfft(pa, axis=1) * np.conj(np.fft.rfft(pb, axis=1)),
            n=na, axis=1).sum(axis=0)
        kmax = 60
        idx = np.concatenate([np.arange(0, kmax + 1),
                              np.arange(na - kmax, na)])
        j = int(np.argmax(corr[idx]))
        k = int(idx[j])

        c1 = float(corr[k])
        c0 = float(corr[(k - 1) % na])
        c2 = float(corr[(k + 1) % na])
        denom = (c0 - 2.0 * c1 + c2)
        frac = 0.0
        if abs(denom) > 1e-9:
            frac = 0.5 * (c0 - c2) / denom
            frac = max(-0.5, min(0.5, frac))
        ang = math.radians(k + frac)
        resp = c1 / (na2 * nb2)




        lag_deg = np.where(idx > na // 2, idx - na, idx).astype(np.float64)
        k_deg = float(lag_deg[j])
        far = np.abs(lag_deg - k_deg) >= 8.0
        if far.any() and _x4b92:
            c_far = float(corr[idx[far]].max())
            if c_far > 0.0 and c_far >= 0.92 * c1:
                resp *= 0.5
        return (wrap_angle(ang), float(resp))
    except Exception:
        return None


def _xd93b(prev_gray, cur_gray, result: MatchResult) -> MatchResult:
    















    if not result.ok:
        return result
    lp = _xc397(prev_gray, cur_gray, result.dx, result.dy)
    if lp is not None and lp[1] >= 0.60:
        return MatchResult(dx=result.dx, dy=result.dy, score=result.score,
                           ok=True, angle=lp[0])
    if lp is not None and lp[1] >= 0.5 \
            and abs(wrap_angle(result.angle - lp[0])) > math.radians(0.5):

        return MatchResult(dx=result.dx, dy=result.dy, score=result.score,
                           ok=True, angle=lp[0])



    if lp is not None and abs(result.angle) < math.radians(1.5) \
            and abs(lp[0]) > math.radians(5.0) and lp[1] >= 0.35:
        return MatchResult(dx=result.dx, dy=result.dy, score=result.score,
                           ok=True, angle=lp[0])
    if abs(result.angle) < 1e-6:
        return result
    try:
        templ_a, _tx, _ty = _xbb41(derotate(cur_gray, result.angle), 0.5)
        mask_f = _x5813(cur_gray.shape[1], cur_gray.shape[0], templ_a)
        sc_a = _x3771(prev_gray, templ_a, result.dx, result.dy, mask=mask_f)
        templ0, _tx2, _ty2 = _xbb41(cur_gray, 0.5)
        sc0 = _x3771(prev_gray, templ0, result.dx, result.dy, mask=mask_f)
    except Exception:
        return result
    if sc0 >= max(0.25, sc_a - 0.02):
        return MatchResult(dx=result.dx, dy=result.dy,
                           score=max(sc_a, sc0), ok=True, angle=0.0)
    return result


def match_offset_cv(prev_gray, cur_gray, max_delta: int, patch_ratio: float = 0.55):
    




    if prev_gray is None or cur_gray is None or _HAS_CV is False:
        return MatchResult()
    ph, pw = prev_gray.shape
    ch, cw = cur_gray.shape
    if ph < 24 or pw < 24 or ch < 24 or cw < 24:
        return MatchResult()
    max_delta = max(1, int(max_delta))
    if abs(ph - ch) > 2 or abs(pw - cw) > 2:
        return MatchResult()





    prev_gray = _x58e0(_blur_for_match(prev_gray))
    cur_gray = _x58e0(_blur_for_match(cur_gray))


    coarse = None
    try:
        hann = _xd510(pw, ph)
        shift, resp = cv2.phaseCorrelate(prev_gray.astype(np.float64),
                                         cur_gray.astype(np.float64), hann)
        sx0, sy0 = -float(shift[0]), -float(shift[1])
        if abs(sx0) <= max_delta * 2.0 and abs(sy0) <= max_delta * 2.0:
            coarse = (sx0, sy0, float(resp))
    except Exception:
        coarse = None


    templ, _tx, _ty = _xbb41(cur_gray, patch_ratio)
    th, tw = templ.shape
    if tw > pw or th > ph:
        return MatchResult()
    mask_cv = _x5813(cw, ch, templ)
    try:
        if coarse is not None:
            cx0 = pw / 2.0 + coarse[0]
            cy0 = ph / 2.0 + coarse[1]
            r = max(6, int(max_delta * 0.25))
            x0 = max(0, int(cx0 - tw / 2.0 - r))
            x1 = min(pw - tw, int(cx0 - tw / 2.0 + r))
            y0 = max(0, int(cy0 - th / 2.0 - r))
            y1 = min(ph - th, int(cy0 - th / 2.0 + r))
        else:
            x0, x1, y0, y1 = 0, pw - tw, 0, ph - th
        if x1 <= x0 or y1 <= y0:
            return MatchResult()
        region = prev_gray[y0: y1 + th, x0: x1 + tw]
        if mask_cv is None:
            scores = cv2.matchTemplate(region, templ, cv2.TM_CCOEFF_NORMED)
        else:
            scores = _xc7c2(region, templ, mask_cv)
        _mn, _mx, _mnl, mxl = cv2.minMaxLoc(scores)
        bx, by = mxl
        sx, sy = _xc039(scores, bx, by)
        x = x0 + bx + tw / 2.0 + sx
        y = y0 + by + th / 2.0 + sy
        dx = x - pw / 2.0
        dy = y - ph / 2.0
        score = float(_mx)
        ok = score > 0.22
        if not ok and coarse is not None and coarse[2] > 0.35:
            return _x3b9c(prev_gray, cur_gray,
                                    MatchResult(dx=coarse[0], dy=coarse[1],
                                                score=score, ok=True),
                                    max_delta)
        return _x3b9c(prev_gray, cur_gray,
                                MatchResult(dx=dx, dy=dy, score=score, ok=ok),
                                max_delta)
    except Exception:
        return MatchResult()


def match_offset_np(prev_gray, cur_gray, max_delta: int, patch_ratio: float = 0.5):
    
    if prev_gray is None or cur_gray is None or _x8b76 is False:
        return MatchResult()
    try:
        step = 2
        p = _downscale(prev_gray, step)
        c = _downscale(cur_gray, step)
        ph, pw = p.shape
        ch, cw = c.shape
        if ph < 16 or pw < 16 or ch < 16 or cw < 16:
            return MatchResult()
        tw = max(10, min(cw - 2, int(cw * patch_ratio)))
        th = max(10, min(ch - 2, int(ch * patch_ratio)))
        tx = (cw - tw) // 2
        ty = (ch - th) // 2
        templ = c[ty: ty + th, tx: tx + tw].astype(np.float64)
        t_mean = templ.mean()
        t_dev = templ - t_mean
        t_norm = np.sqrt((t_dev * t_dev).sum()) + 1e-9
        max_d = max(1, int(max_delta) // step)
        cy, cx = ph // 2, pw // 2
        r = max_d + tw // 2 + th // 2
        x0 = max(0, cx - r)
        x1 = min(pw - tw, cx + r)
        y0 = max(0, cy - r)
        y1 = min(ph - th, cy + r)
        best = None
        for yy in range(y0, y1 + 1):
            if (yy - y0) % 3 != 0:
                continue
            for xx in range(x0, x1 + 1, 3):
                w = p[yy: yy + th, xx: xx + tw].astype(np.float64)
                w_dev = w - w.mean()
                denom = np.sqrt((w_dev * w_dev).sum()) * t_norm + 1e-9
                score = float((w_dev * t_dev).sum() / denom)
                if best is None or score > best[0]:
                    best = (score, xx, yy)
        if best is None:
            return MatchResult()
        score, bx, by = best
        dx = (bx + tw / 2.0 - pw / 2.0) * step
        dy = (by + th / 2.0 - ph / 2.0) * step
        return MatchResult(dx=dx, dy=dy, score=score, ok=score > 0.25)
    except Exception:
        return MatchResult()


def match_offset(prev_gray, cur_gray, max_delta: int, patch_ratio: float = 0.6) -> MatchResult:
    
    if _HAS_CV:
        return match_offset_cv(prev_gray, cur_gray, max_delta, patch_ratio)
    return match_offset_np(prev_gray, cur_gray, max_delta, patch_ratio)





def _x2f1b(prev_gray, cur_gray, a_rad: float, guess_dx, guess_dy,
                           radius: float, patch_ratio: float):
    
    D = derotate(cur_gray, a_rad)
    templ, _tx, _ty = _xbb41(D, patch_ratio)
    mask = _x5813(cur_gray.shape[1], cur_gray.shape[0], templ)
    return _x6561(prev_gray, templ, guess_dx, guess_dy, radius,
                              mask=mask)


def match_offset_rot_cv(prev_gray, cur_gray, max_delta: int,
                        angle_range_deg: float = 45.0,
                        prior_angle: float = 0.0,
                        prior_dx: float = 0.0, prior_dy: float = 0.0,
                        patch_ratio: float = 0.6,
                        fast_score: float = 0.62) -> MatchResult:
    












    if prev_gray is None or cur_gray is None or _HAS_CV is False:
        return MatchResult()
    ph, pw = prev_gray.shape
    ch, cw = cur_gray.shape
    if ph < 24 or pw < 24 or ch < 24 or cw < 24:
        return MatchResult()
    if abs(ph - ch) > 2 or abs(pw - cw) > 2:
        return MatchResult()
    max_delta = max(1, int(max_delta))
    feat = match_offset_feat(prev_gray, cur_gray, max_delta)
    if feat is not None and feat.ok:
        return feat
    return _xcbed(prev_gray, cur_gray, max_delta,
                                    angle_range_deg, prior_angle,
                                    prior_dx, prior_dy, patch_ratio,
                                    fast_score)


def _xcbed(prev_gray, cur_gray, max_delta: int,
                             angle_range_deg: float = 45.0,
                             prior_angle: float = 0.0,
                             prior_dx: float = 0.0, prior_dy: float = 0.0,
                             patch_ratio: float = 0.6,
                             fast_score: float = 0.62) -> MatchResult:
    





    if prev_gray is None or cur_gray is None or _HAS_CV is False:
        return MatchResult()
    ph, pw = prev_gray.shape
    ch, cw = cur_gray.shape
    if ph < 24 or pw < 24 or ch < 24 or cw < 24:
        return MatchResult()
    if abs(ph - ch) > 2 or abs(pw - cw) > 2:
        return MatchResult()
    max_delta = max(1, int(max_delta))




    prev_orig, cur_orig = prev_gray, cur_gray
    prev_gray = _x58e0(_blur_for_match(prev_gray))
    cur_gray = _x58e0(_blur_for_match(cur_gray))
    try:









        half_prev = _downscale(prev_gray, 2)
        half_cur = _downscale(cur_gray, 2)
        if half_prev is None or half_cur is None or half_prev.size < 400 or half_cur.size < 400:
            return MatchResult()
        rng = math.radians(max(5.0, float(angle_range_deg)))
        cands = []
        deg5 = math.radians(5.0)
        a = float(prior_angle) - rng
        while a <= float(prior_angle) + rng + 1e-9:
            hit = _x2f1b(half_prev, half_cur, a,
                                         float(prior_dx) / 2.0, float(prior_dy) / 2.0,
                                         max_delta / 2.0 + 4.0, patch_ratio)
            if hit is not None:
                cands.append((hit[2], a, hit[0] * 2.0, hit[1] * 2.0))
            a += deg5
        if not cands:
            return MatchResult()
        cands.sort(key=lambda c: -c[0])
        basins = []
        for c in cands:
            if all(abs(wrap_angle(c[1] - b[1])) >= math.radians(4.0)
                   for b in basins):
                basins.append(c)
            if len(basins) >= 2:
                break


        deg1 = math.radians(1.0)
        fine = None
        for (_s0, a0, gdx, gdy) in basins:
            a = a0 - math.radians(3.0)
            while a <= a0 + math.radians(3.0) + 1e-9:
                hit = _x2f1b(prev_gray, cur_gray, a, gdx, gdy,
                                             8.0, patch_ratio)
                if hit is not None and (fine is None or hit[2] > fine[0]):
                    fine = (hit[2], a, hit[0], hit[1])
                a += deg1
        if fine is None:
            fine = max(basins, key=lambda c: c[0])
        score, a_out, dx, dy = fine








        result = _x3b9c(prev_gray, cur_gray,
                                  MatchResult(dx=dx, dy=dy, score=score,
                                              ok=score > 0.25, angle=a_out),
                                  max_delta, derot_angle=a_out)

        return _xd93b(prev_orig, cur_orig, result)
    except Exception:
        return MatchResult()





_x4767 = {}
_x1bc7 = {}
_x8fa1 = {}


def _xbf6c(gray):
    






    if gray is None or _HAS_CV is False or _x8b76 is False:
        return None, None
    try:
        hp = _x58e0(_blur_for_match(gray))
        if hp is None:
            return None, None
        img = cv2.convertScaleAbs(hp)
        h, w = img.shape[:2]
        mask = _x1bc7.get((h, w))
        if mask is None:
            m = np.zeros((h, w), dtype=np.uint8)
            yy, xx = np.mgrid[0:h, 0:w]
            rr = np.sqrt((xx - (w - 1) / 2.0) ** 2 + (yy - (h - 1) / 2.0) ** 2)
            m[rr <= min(h, w) * 0.5 - 3.0] = 255
            r_in = min(h, w) * MATCH_ICON_RATIO
            if r_in > 3.0:
                m[rr <= r_in] = 0
            if len(_x1bc7) > 8:
                _x1bc7.clear()
            _x1bc7[(h, w)] = mask = m
        return img, mask
    except Exception:
        return None, None


def _x6136(key):
    orb = _x4767.get(key)
    if orb is None:
        orb = cv2.ORB_create(nfeatures=384, scaleFactor=1.2, nlevels=5,
                             edgeThreshold=16, patchSize=31, fastThreshold=10)
        if len(_x4767) > 4:
            _x4767.clear()
        _x4767[key] = orb
    return orb


def match_offset_feat(prev_gray, cur_gray, max_delta: int):
    











    if prev_gray is None or cur_gray is None or _HAS_CV is False:
        return None
    ph, pw = prev_gray.shape
    ch, cw = cur_gray.shape
    if ph < 48 or pw < 48 or ch < 48 or cw < 48 \
            or abs(ph - ch) > 2 or abs(pw - cw) > 2:
        return None
    try:
        img_p, mask_p = _xbf6c(prev_gray)
        img_c, _mask_c = _xbf6c(cur_gray)
        if img_p is None or img_c is None:
            return None
        orb = _x6136((max(ph, ch), max(pw, cw)))
        kp_p, de_p = orb.detectAndCompute(img_p, mask_p)
        kp_c, de_c = orb.detectAndCompute(img_c, _mask_c)
        if de_p is None or de_c is None or len(kp_p) < 12 or len(kp_c) < 12:
            return None
        bm = cv2.BFMatcher(cv2.NORM_HAMMING)
        pairs = bm.knnMatch(de_c, de_p, k=2)
        good = []
        for pr in pairs:



            if len(pr) == 2 and pr[0].distance < 0.85 * pr[1].distance:
                good.append(pr[0])
        if len(good) < 8:
            return None
        src = np.array([kp_c[g.queryIdx].pt for g in good], dtype=np.float32)
        dst = np.array([kp_p[g.trainIdx].pt for g in good], dtype=np.float32)



        src[:, 0] -= cw / 2.0
        src[:, 1] -= ch / 2.0
        dst[:, 0] -= pw / 2.0
        dst[:, 1] -= ph / 2.0
        M, inl = cv2.estimateAffinePartial2D(
            src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0,
            maxIters=2000, confidence=0.995, refineIters=10)
        if M is None or inl is None or int(inl.sum()) < 6:
            return None
        sel = inl[:, 0].astype(bool)
        s = src[sel]
        d = dst[sel]

        sc = s.mean(axis=0)
        dc = d.mean(axis=0)
        u = s - sc
        v = d - dc
        dot = float((u[:, 0] * v[:, 0] + u[:, 1] * v[:, 1]).sum())
        crs = float((u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).sum())
        a = math.atan2(crs, dot)
        ca, sa = math.cos(a), math.sin(a)
        dx = float(dc[0] - (ca * sc[0] - sa * sc[1]))
        dy = float(dc[1] - (sa * sc[0] + ca * sc[1]))
        if math.hypot(dx, dy) > max_delta * 1.6:
            return None


        angle = a
        lp = _xc397(prev_gray, cur_gray, dx, dy)
        if lp is not None and lp[1] >= 0.62 \
                and abs(wrap_angle(lp[0] - a)) > math.radians(3.0):
            angle = lp[0]






        D = derotate(cur_gray, angle)
        disp_mag = math.hypot(dx, dy)
        vr = 0.55
        min_dim = float(min(ch, cw))
        r_disk = min_dim * 0.5 * 0.9
        if disp_mag > 0.15 * min_dim:
            vr = max(0.2, min(0.55, 2.0 * (r_disk - disp_mag) / min_dim))
        templ_a, _tx, _ty = _xbb41(D, vr)
        templ_0, _tx2, _ty2 = _xbb41(cur_gray, vr)
        mk = _x5813(cw, ch, templ_a)
        prev_hp = _x58e0(_blur_for_match(prev_gray))
        sc_a = _x3771(prev_hp, templ_a, dx, dy, mask=mk)
        sc_0 = _x3771(prev_hp, templ_0, dx, dy, mask=mk)
        score = max(sc_a, sc_0)












        inl_n = int(inl.sum())
        ok = inl_n >= 10 and (score > 0.12 or inl_n >= 16)
        return MatchResult(dx=dx, dy=dy, score=float(score), ok=ok,
                           angle=float(angle))
    except Exception:
        return None


def match_offset_rot(prev_gray, cur_gray, max_delta: int,
                     angle_range_deg: float = 45.0, prior_angle: float = 0.0,
                     prior_dx: float = 0.0, prior_dy: float = 0.0,
                     patch_ratio: float = 0.6) -> MatchResult:
    
    if _HAS_CV:
        return match_offset_rot_cv(prev_gray, cur_gray, max_delta, angle_range_deg,
                                   prior_angle, prior_dx, prior_dy, patch_ratio)
    return match_offset_np(prev_gray, cur_gray, max_delta, patch_ratio)


def locate_in_map(map_gray, frame_gray, predict_x: float, predict_y: float,
                  search_radius: int = 200, patch_ratio: float = 0.6,
                  min_margin: float = 0.0) -> MatchResult:
    








    if map_gray is None or frame_gray is None or _HAS_CV is False:
        return MatchResult()
    mh, mw = map_gray.shape
    ch, cw = frame_gray.shape
    if mh < 24 or mw < 24 or ch < 24 or cw < 24:
        return MatchResult()
    tw = max(12, min(cw - 2, int(cw * patch_ratio)))
    th = max(12, min(ch - 2, int(ch * patch_ratio)))
    tx = (cw - tw) // 2
    ty = (ch - th) // 2
    templ = frame_gray[ty: ty + th, tx: tx + tw]
    mask_l = _x5813(cw, ch, templ)
    cx = int(round(predict_x))
    cy = int(round(predict_y))
    x0 = max(0, int(cx - tw / 2 - search_radius))
    x1 = min(mw - tw, int(cx - tw / 2 + search_radius))
    y0 = max(0, int(cy - th / 2 - search_radius))
    y1 = min(mh - th, int(cy - th / 2 + search_radius))
    if x1 <= x0 or y1 <= y0:
        return MatchResult()
    try:
        region = map_gray[y0: y1 + th, x0: x1 + tw]
        scores = _xc7c2(region, templ, mask_l)
        _mn, _mx, _mnl, mxl = cv2.minMaxLoc(scores)
        bx, by = mxl
        if min_margin > 0.0:

            s2 = scores.copy()
            r2 = max(4, min(tw, th) // 2)
            y2a = max(0, by - r2)
            y2b = min(s2.shape[0], by + r2 + 1)
            x2a = max(0, bx - r2)
            x2b = min(s2.shape[1], bx + r2 + 1)
            s2[y2a:y2b, x2a:x2b] = -1.0
            _m2, second, _l2, _l2b = cv2.minMaxLoc(s2)
            if second > _mx - float(min_margin):
                return MatchResult()
        sx, sy = _xc039(scores, bx, by)
        fx = x0 + bx + tw / 2.0 + sx
        fy = y0 + by + th / 2.0 + sy
        ok = float(_mx) > 0.25
        return MatchResult(dx=fx, dy=fy, score=float(_mx), ok=ok)
    except Exception:
        return MatchResult()







_x433c = 5.0


class Stitcher:
    






















    TILE = 512


    _TONE_MATCH = True






    BLEND_BETA = 0.25

    # **"把记忆拉长 / 改成中位"这条路已经量过了, 是错的 —— 不要再试。**
    # 半透明小地图透出来的背景逐帧都在换, 直觉上"平均得越久鬼影越淡"; 但位姿
    # 有 1~2px/零点几度的残差, 记忆越长, 同一块地图像素上累积的**内容**也越糊,
    # 而内容糊掉的代价比背景淡一点大得多。实测 (tools/_probe_ghost_beta.py,
    # 底层透出 25% + 写图抖动 1.2px/0.4°, 回放真位置匹配分):
    #     融合权重 0.06 -> 0.741   0.10 -> 0.761   0.25 -> 0.801   0.40 -> 0.801
    # 0.25 已经在平台上 (再往上被 _decide_beta 的 BLEND_BETA_UP_MAX 卡住);
    # 清晰度基准 (tools/pf_map_clarity_check.py) 给的是同一个方向: 0.10 相关
    # 0.751 / 0.25 相关 0.771。所以这里保持 0.25 不动。


    # 重叠区融合的"一致性门": 只有新观测与已存内容**基本一致**时才做指数
    # 平均。三条现场理由 (均由半透明小地图 + 背景光影引起):
    #   * 半透明: 同一块地图在不同位置叠的是不同的底层 3D 画面, 亮度天然
    #     对不上 -> 无条件平均会把"纹理"和"亮度差"一起抹开;
    #   * 位姿抖动: 重定位有 1~2px/零点几度的误差, 边缘处新旧观测本就错开
    #     1~2px, 平均 = 直接造鬼影 (现场那种又糊又扭的条带);
    #   * 偶尔的坏帧: 锚定失联时写进去的错位帧, 一旦参与平均就再也回不来。
    # 门限之内照旧平滑 (噪点照压), 超出即"这次观测不可信", 保留已存内容;
    # 连续被拒的像素用递减权重缓慢回灌, 保证场景真的变了还能自愈。
    BLEND_GATE_ON = True


    # 门限取得比较保守 (高于"有噪声但对齐"的帧间差异, 低于"错位/背景突变"):
    # 正常帧该平均多少还是多少, 只有坏帧才会被降权 —— 现场要的是"别再糊/扭",
    # 不是"整张图不平均了"。
    BLEND_GATE_LO = 35.0

    BLEND_GATE_HI = 90.0

    BLEND_GATE_BETA = 0.70

    BLEND_RECOVER_TAU = 4.0

    BLEND_DECIDE_PX = 40000

    BLEND_DECIDE_FRAC = 0.25

    BLEND_DECIDE_SLEW = 0.25


    # 反过来的一档: **对得特别齐**时允许平均得更狠。半透明小地图透出来的
    # 底层 3D 画面逐帧都在滑动, 平均得越久, 背景拖影 (现场"堆叠感") 越淡;
    # 而"平均会糊"的前提是位姿有误差 —— 这里的 agree 高就说明这一帧几乎
    # 没有误差, 此时多平均是净赚 (实测: 结构相关 0.661 -> 0.786,
    # 像素差 >35 的比例 10.0% -> 7.0%, 见 tools/pf_realistic_sim.py)。
    BLEND_AVG_UP_FRAC = 0.75
    BLEND_AVG_UP_SCALE = 1.6
    BLEND_BETA_UP_MAX = 0.40


    BLEND_DEBIAS_ALWAYS = True
    # 把明暗修正外推到整帧: **实测是错的, 保持 False** (见 _debias_overlap)
    _DEBIAS_EXTRAPOLATE = False


    # **重访对齐**: 把这一帧的观测先亚像素级对齐到"已经存下来的内容"上, 再参与
    # 平均。为什么必须做 (实测, tools/pf_realistic_sim.py 的 revisit 场景 + 人为
    # 给写图位姿加 1.5px 残差):
    #     边缘能量比 1.281 -> 1.138 (重访区发糊), 像素差 p90 18 -> 24;
    #     而**调融合门限几乎没用** (gate_lo 35 -> 18 只回升 0.6%) —— 1.5px 的错位
    #     落在缓坡边缘上, 差值跟噪声是同一个量级, 门限分不开。
    # 平均不会把内容挪到位, 只会把两份错开的内容叠在一起; 只有先对齐才有救。
    _ALIGN_OVERLAP = True
    _ALIGN_MAX_DELTA = 3
    _ALIGN_MIN_SCORE = 0.65
    # 符号是**量出来的**: +1 会把内容推得更歪 (实测 acc 0.937 -> 0.910),
    # -1 才是"把观测挪到旧内容上" (acc 0.937 -> 0.955, 边缘比 1.138 -> 1.176)。
    _ALIGN_SIGN = -1.0
    # 小于这个位移就当没量出来 (纯噪声), 别白挪一下 —— 没有位姿残差时实测
    # 会因为这点噪声把图弄差 0.8%。
    _ALIGN_MIN_SHIFT = 0.40
    # 这一帧相对上一帧**转过多少**以内才允许做平移对齐 (弧度)。转得快的时候,
    # 重叠区里的残差主要是旋转造成的位移, 用纯平移去补只会把内容挪歪 ——
    # tools/pf_corner_sim.py 的快速转弯场景实测会掉 2~3 个点。
    _ALIGN_MAX_DTH = math.radians(0.6)


    BLEND_DEBIAS_DOWN = 8
    BLEND_DEBIAS_K = 3
    BLEND_DEBIAS_MAX = 60.0

    def __init__(self, frame_w: int, frame_h: int, initial_canvas: int = 1536,
                 exclude_ratio: float = 0.20, keep_shape: str = "circle",
                 transparent_bg: bool = True):
        self.frame_w = int(frame_w)
        self.frame_h = int(frame_h)
        # 小地图是不是半透明的 (底层 3D 画面会透出来)。透明时才需要"对得齐
        # 就多平均一点"这一档 —— 背景逐帧都在滑, 平均越久拖影越淡; 不透明的
        # 小地图没有这层背景, 多平均只会把位姿残差抹开。见 _decide_beta。
        self.transparent_bg = bool(transparent_bg)
        # 拼接写入区域的形状。旧实现**无条件**按内切圆写 (小地图是圆的),
        # 方形小地图的四个角因此永远拼不进去 —— 现场看到的就是"方小地图
        # 拼出一张圆地图"。默认仍是 circle (老调用方/基准自检的行为不变),
        # 录制侧按用户在「捕捉范围」里的选择传 rect / circle。
        self.keep_shape = ("rect" if str(keep_shape or "").lower()
                           .startswith("r") else "circle")



        self._w = max(256, int(initial_canvas))
        self._h = max(256, int(initial_canvas))
        self._content = None
        self._seen = None


        self._blend_bad = None


        # 一致性门的帧间状态: 本次平均权重的缩放, 以及给 _decide_beta 用的
        # 当前画布切片与已归一化观测 (由 add_frame 每帧设置)。
        self._gate_scale = 1.0
        self._sl = None
        self._clean = None
        try:
            Stitcher._env_overrides()
        except Exception:
            pass




        self._content_ref = None
        self._origin_x = 0
        self._origin_y = 0


        self._bbox_world = None

        self._dirty = set()


        self.exclude_ratio = float(exclude_ratio)
        self._mask_cache = None
        self._mask_cache_key = None


        self._rotated_seen = False
        # 上一帧写图时的地图朝向 (判断"这一帧转得快不快", 见 _ALIGN_MAX_DTH)
        self._last_frame_angle = None

        self._last_vig_prof = None


    def _ensure_room(self, x0: int, y0: int, x1: int, y1: int):
        






        need_l = -x0 if x0 < 0 else 0
        need_t = -y0 if y0 < 0 else 0
        need_r = x1 - self._w + 1 if x1 >= self._w else 0
        need_b = y1 - self._h + 1 if y1 >= self._h else 0
        if not (need_l or need_r or need_t or need_b):
            return

        def _grow(cur: int, need: int) -> int:
            return need + max(512, int(cur * 0.35))

        n0 = _grow(self._w, need_l) if need_l else 0
        n2 = _grow(self._w, need_r) if need_r else 0
        n1 = _grow(self._h, need_t) if need_t else 0
        n3 = _grow(self._h, need_b) if need_b else 0
        new_w = self._w + n0 + n2
        new_h = self._h + n1 + n3
        if new_w * new_h > 300_000_000:
            n0, n2 = need_l, need_r
            n1, n3 = need_t, need_b
            new_w = self._w + n0 + n2
            new_h = self._h + n1 + n3
        if new_w > 262144 or new_h > 262144 or new_w * new_h > 600_000_000:
            return

        if self._content is None:
            self._w = new_w
            self._h = new_h
            self._origin_x += n0
            self._origin_y += n1
            return
        try:
            content = np.zeros((new_h, new_w, 3), dtype=np.uint8)
            seen = np.zeros((new_h, new_w), dtype=bool)
            blend_bad = np.zeros((new_h, new_w), dtype=np.uint8)

            if self._blend_bad is not None:
                blend_bad[n1: n1 + self._h, n0: n0 + self._w] = self._blend_bad
            self._blend_bad = blend_bad

            content[n1: n1 + self._h, n0: n0 + self._w] = self._content
            seen[n1: n1 + self._h, n0: n0 + self._w] = self._seen
            self._content = content
            self._seen = seen
            if self._content_ref is not None:
                ref = np.zeros((new_h, new_w, 3), dtype=np.uint8)
                ref[n1: n1 + self._h, n0: n0 + self._w] = self._content_ref
                self._content_ref = ref
            self._w = new_w
            self._h = new_h
            self._origin_x += n0
            self._origin_y += n1
        except Exception:
            pass

    def _init_canvas(self):
        if self._content is None:
            self._content = np.zeros((self._h, self._w, 3), dtype=np.uint8)
            self._seen = np.zeros((self._h, self._w), dtype=bool)
            self._content_ref = np.zeros((self._h, self._w, 3), dtype=np.uint8)
            self._blend_bad = np.zeros((self._h, self._w), dtype=np.uint8)


    def world_to_canvas(self, wx: float, wy: float):
        return wx + self._origin_x, wy + self._origin_y

    def canvas_to_world(self, cx: float, cy: float):
        return cx - self._origin_x, cy - self._origin_y

    def size(self):
        if self._content is None:
            return 0, 0
        return int(self._w), int(self._h)


    def _frame_mask(self, w: int, h: int, exclude_pos):
        
        key = (w, h, exclude_pos)
        if key == self._mask_cache_key:
            return self._mask_cache
        mask = np.ones((h, w), dtype=np.float32)
        if exclude_pos is None:
            cx, cy = w / 2.0, h / 2.0
        else:
            try:
                cx, cy = float(exclude_pos[0]), float(exclude_pos[1])
            except Exception:
                cx, cy = w / 2.0, h / 2.0
        r = min(w, h) * self.exclude_ratio
        if r > 2.0:
            yy, xx = np.mgrid[0:h, 0:w]
            dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            band = _x433c
            inside = dist <= r
            edge = (dist > r) & (dist <= r + band)
            mask[inside] = 0.0
            if edge.any():
                mask[edge] = np.clip((dist[edge] - r) / band, 0.0, 1.0)
        self._mask_cache = mask
        self._mask_cache_key = key
        return mask

    @staticmethod
    def _disk_mask(w: int, h: int, cx: float, cy: float, r: float):
        
        mask = np.ones((h, w), dtype=np.float32)
        if r > 2.0:
            yy, xx = np.mgrid[0:h, 0:w]
            dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            band = _x433c
            inside = dist <= r
            edge = (dist > r) & (dist <= r + band)
            mask[inside] = 0.0
            if edge.any():
                mask[edge] = np.clip((dist[edge] - r) / band, 0.0, 1.0)
        return mask

    @staticmethod
    def _keep_disk_mask(w: int, h: int, cx: float, cy: float, r: float):
        
        mask = np.zeros((h, w), dtype=np.float32)
        if r > 2.0:
            yy, xx = np.mgrid[0:h, 0:w]
            dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            band = _x433c
            inside = dist <= r - band
            edge = (dist > r - band) & (dist <= r)
            mask[inside] = 1.0
            if edge.any():
                mask[edge] = np.clip((r - dist[edge]) / band, 0.0, 1.0)
        return mask





    _VIG_GAIN_MIN = 0.60
    _VIG_GAIN_MAX = 1.65





    _VIGNETTE_ON = False
    _VIG_CACHE = {}

    def _flatten_vignette(self, frame_bgr):
        














        if frame_bgr is None or _x8b76 is False or not self._VIGNETTE_ON:
            return frame_bgr
        try:
            h, w = frame_bgr.shape[:2]
            r_max = min(w, h) * 0.5
            if r_max < 40:
                return frame_bgr
            g = to_gray_bgr(frame_bgr) if frame_bgr.ndim == 3 else frame_bgr
            if g is None:
                return frame_bgr
            nb = max(4, min(10, int(r_max // 30)))
            ridx = self._VIG_CACHE.get((w, h))
            if ridx is None:
                yy, xx = np.mgrid[0:h, 0:w]
                rr = np.sqrt((xx - (w - 1) / 2.0) ** 2
                             + (yy - (h - 1) / 2.0) ** 2)
                ridx = (rr / r_max * (nb - 1)).astype(np.float32)
                if len(self._VIG_CACHE) > 8:
                    self._VIG_CACHE.clear()
                self._VIG_CACHE[(w, h)] = ridx
            inside = ridx < (nb - 1.0)
            if not inside.any():
                return frame_bgr
            ii = np.clip(ridx[inside], 0, nb - 1).astype(np.int32)
            vals = g[inside].astype(np.float32)
            order = np.argsort(ii, kind=_afd('eOz72ofi'))
            ii_s = ii[order]
            vals_s = vals[order]
            edges = np.searchsorted(ii_s, np.arange(nb + 1), side=_afd('Z/38zA=='))
            cnts = (edges[1:] - edges[:-1]).astype(np.int64)
            cnt_ok = cnts >= 200
            if int(cnt_ok.sum()) < max(3, nb // 2):
                return frame_bgr
            prof = np.zeros(nb, dtype=np.float32)
            for b in range(nb):
                if cnt_ok[b]:
                    prof[b] = float(np.median(vals_s[edges[b]:edges[b + 1]]))
            prof_f = np.interp(np.arange(nb), np.arange(nb)[cnt_ok],
                               prof[cnt_ok])
            k = np.array([0.25, 0.5, 1.0, 0.5, 0.25], dtype=np.float32)
            k /= k.sum()
            prof_s = np.convolve(np.pad(prof_f, 2, mode=_afd('bvz93Q==')), k, mode=_afd('ffn20Y8='))



            last_prof = self._last_vig_prof
            if last_prof is not None and last_prof.shape == prof_s.shape:
                prof_s = 0.5 * prof_s + 0.5 * last_prof
            self._last_vig_prof = prof_s
            base = float(prof_s[: max(1, nb // 6)].mean())
            if base < 8.0 or float(np.abs(prof_s - base).max()) < 4.0:
                return frame_bgr
            gain_r = np.clip(base / np.maximum(prof_s, 4.0),
                            self._VIG_GAIN_MIN, self._VIG_GAIN_MAX)
            gain = np.interp(ridx, np.arange(nb, dtype=np.float32), gain_r)
            out = frame_bgr.astype(np.float32) * gain[:, :, None]
            return np.clip(np.rint(out), 0, 255).astype(np.uint8)
        except Exception:
            return frame_bgr


    def add_frame(self, frame_bgr, cx: float, cy: float, angle: float = 0.0,
                  exclude_pos=None, frame_mask=None, overwrite: bool = False):
        



















        if frame_bgr is None or _x8b76 is False or _HAS_CV is False:
            return
        try:
            fh, fw = frame_bgr.shape[:2]
            if fh <= 0 or fw <= 0:
                return
            self._init_canvas()

            frame_bgr = self._flatten_vignette(frame_bgr)
            a = float(angle)
            ca, sa = math.cos(a), math.sin(a)
            fcx, fcy = fw / 2.0, fh / 2.0

            Xc = float(cx) + self._origin_x
            Yc = float(cy) + self._origin_y

            F = np.array([[ca, -sa, Xc - (ca * fcx - sa * fcy)],
                          [sa, ca, Yc - (sa * fcx + ca * fcy)]], dtype=np.float32)

            corners = np.array([[0.0, 0.0, 1.0], [float(fw), 0.0, 1.0],
                                [0.0, float(fh), 1.0], [float(fw), float(fh), 1.0]],
                               dtype=np.float32)
            proj = corners @ F.T
            bx0 = int(math.floor(proj[:, 0].min())) - 1
            by0 = int(math.floor(proj[:, 1].min())) - 1
            bx1 = int(math.ceil(proj[:, 0].max())) + 1
            by1 = int(math.ceil(proj[:, 1].max())) + 1
            bw = bx1 - bx0
            bh = by1 - by0
            if bw <= 0 or bh <= 0 or bw > 24000 or bh > 24000:
                return

            F2 = F.copy()
            F2[0, 2] -= bx0
            F2[1, 2] -= by0
            placed = cv2.warpAffine(frame_bgr, F2, (bw, bh),
                                    flags=cv2.INTER_LINEAR,
                                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            cover = cv2.warpAffine(np.ones((fh, fw), dtype=np.float32), F2, (bw, bh),
                                   flags=cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT, borderValue=0)

            if exclude_pos is None:
                exc_fx, exc_fy = fcx, fcy
            else:
                try:
                    exc_fx, exc_fy = float(exclude_pos[0]), float(exclude_pos[1])
                except Exception:
                    exc_fx, exc_fy = fcx, fcy
            ex = ca * (exc_fx - fcx) - sa * (exc_fy - fcy) + Xc - bx0
            ey = sa * (exc_fx - fcx) + ca * (exc_fy - fcy) + Yc - by0
            excl_r = min(fw, fh) * self.exclude_ratio
            eff = cover * self._disk_mask(bw, bh, ex, ey, excl_r)

            if frame_mask is not None:
                try:
                    if frame_mask.shape[:2] == (fh, fw):
                        mw = cv2.warpAffine(frame_mask.astype(np.float32), F2,
                                            (bw, bh), flags=cv2.INTER_LINEAR,
                                            borderMode=cv2.BORDER_CONSTANT,
                                            borderValue=0)
                        eff = eff * mw
                except Exception:
                    pass



            if abs(a) > 0.00873:
                self._rotated_seen = True
            fxc, fyc = Xc - bx0, Yc - by0
            if self.keep_shape == "circle":
                # 圆形小地图: 圆外那一圈是游戏背景, 不能拼进来。
                # 方形小地图**不能**做这一步: 四个角是真正的地图内容。
                eff = eff * self._keep_disk_mask(bw, bh, fxc, fyc,
                                                 min(fw, fh) * 0.5)
            sel = eff >= 0.5
            if not sel.any():
                return
            ox0, oy0 = self._origin_x, self._origin_y
            self._ensure_room(bx0, by0, bx1, by1)

            dx_sh = self._origin_x - ox0
            dy_sh = self._origin_y - oy0
            bx0 += dx_sh
            by0 += dy_sh
            if bx0 < 0 or by0 < 0 or bx0 + bw > self._w or by0 + bh > self._h:
                return
            sl = (slice(by0, by0 + bh), slice(bx0, bx0 + bw))
            seen_sl = self._seen[sl]
            seen_before = seen_sl.copy()
            gate_on = bool(self.BLEND_GATE_ON)
            bad_sl = (self._blend_bad[sl]
                      if (gate_on and self._blend_bad is not None) else None)
            beta = max(0.0, min(0.95, float(self.BLEND_BETA)))
            if overwrite:
                fresh = sel
                blend = np.zeros_like(sel)
            else:






                fresh = (~seen_before) & sel
                blend = (seen_before & sel) if beta > 0.0 else np.zeros_like(sel)
            written = fresh | blend
            idx = np.where(written)
            if idx[0].size == 0:
                return

            clean = placed.astype(np.float32) / np.maximum(cover[:, :, None], 1e-6)
            clean = np.clip(np.rint(clean), 0, 255).astype(np.uint8)
            if gate_on:
                self._sl = sl
                clean = self._debias_overlap(self._content[sl], clean,
                                             seen_before & sel)
                clean = np.clip(np.rint(clean), 0, 255).astype(np.uint8)
                self._clean = clean
                beta = self._decide_beta(beta, seen_before, sel)
            elif self.BLEND_DEBIAS_ALWAYS:
                clean = self._debias_overlap(self._content[sl], clean,
                                             seen_before & sel)
                clean = np.clip(np.rint(clean), 0, 255).astype(np.uint8)








            if self._TONE_MATCH:
                try:
                    ov = seen_before & sel
                    n_ov = int(ov.sum())
                    if n_ov >= 900:
                        sub = max(1, math.isqrt(n_ov // 3600))
                        ovs = ov[::sub, ::sub]
                        oys, oxs = np.nonzero(ovs)
                        if oxs.size >= 300:
                            old_px = self._content[sl][::sub, ::sub][oys, oxs]
                            new_px = clean[::sub, ::sub][oys, oxs]
                            bias = (np.median(old_px.astype(np.int16), axis=0)
                                    - np.median(new_px.astype(np.int16), axis=0))
                            bias = np.clip(bias, -30.0, 30.0)
                            if float(np.abs(bias).max()) >= 1.0:
                                clean = np.clip(
                                    clean.astype(np.int16) + bias[None, None, :],
                                    0, 255).astype(np.uint8)
                except Exception:
                    pass
            # **对齐只能用在"要平均进旧内容"的那部分像素上。**
            # 没见过的地方 (fresh) 没有参照物, 挪它只是把它挪错; 更要命的是各帧
            # 量出来的残差不一样, 相邻两帧的新内容就会互相错开一两像素 —— 拼出来
            # 正好是一条条顺着走位的细缝 (现场: 地图上一条条竖着的细纹)。
            clean_blend = clean
            _dth = 1e9
            if self._last_frame_angle is not None:
                _dth = abs(wrap_angle(a - self._last_frame_angle))
            if self._ALIGN_OVERLAP and blend.any() \
                    and _dth <= float(self._ALIGN_MAX_DTH):
                _al = self._align_to_content(clean, self._content[sl],
                                             seen_before & sel)
                if _al is not None:
                    clean_blend = _al
            csl = self._content[sl]
            ref_sl = self._content_ref[sl] if self._content_ref is not None else None
            if fresh.any():
                csl[fresh] = clean[fresh]
                if ref_sl is not None:

                    ref_sl[fresh] = clean[fresh]
                seen_sl[fresh] = True
            if blend.any():
                w_new = np.full(int(blend.sum()), beta, dtype=np.float32)
                blend_use = blend
                blend_fresh = None
                rejected = None
                if gate_on and self._content is not None:
                    try:
                        (blend_use, w_new, rejected,
                         blend_fresh) = self._gate_blend(
                            csl, clean_blend, blend, beta, bad_sl, (bh, bw))
                    except Exception:
                        blend_use = blend
                        blend_fresh = None
                        rejected = None
                        w_new = np.full(int(blend.sum()), beta,
                                        dtype=np.float32)
                if bad_sl is not None and rejected is not None:
                    cnt = bad_sl[blend].astype(np.int16)
                    cnt[rejected] += 1
                    cnt[~rejected] = 0
                    bad_sl[blend] = np.clip(cnt, 0, 250).astype(np.uint8)
                if blend_use.any():
                    csl[blend_use] = np.clip(np.rint(
                        csl[blend_use].astype(np.float32)
                        * (1.0 - w_new[:, None])
                        + clean_blend[blend_use].astype(np.float32)
                        * w_new[:, None]),
                        0, 255).astype(np.uint8)
                if blend_fresh is not None and blend_fresh.any():

                    csl[blend_fresh] = clean_blend[blend_fresh]
                seen_sl[blend] = True

            self._last_frame_angle = float(a)
            wx_lo = float((int(idx[1].min()) + bx0) - self._origin_x)
            wx_hi = float((int(idx[1].max()) + 1 + bx0) - self._origin_x)
            wy_lo = float((int(idx[0].min()) + by0) - self._origin_y)
            wy_hi = float((int(idx[0].max()) + 1 + by0) - self._origin_y)
            if self._bbox_world is None:
                self._bbox_world = [wx_lo, wy_lo, wx_hi, wy_hi]
            else:
                bb = self._bbox_world
                bb[0] = min(bb[0], wx_lo); bb[1] = min(bb[1], wy_lo)
                bb[2] = max(bb[2], wx_hi); bb[3] = max(bb[3], wy_hi)
            tx0 = int(math.floor(wx_lo / self.TILE))
            tx1 = int(math.floor((wx_hi - 1.0) / self.TILE))
            ty0 = int(math.floor(wy_lo / self.TILE))
            ty1 = int(math.floor((wy_hi - 1.0) / self.TILE))
            for ty in range(ty0, ty1 + 1):
                for tx in range(tx0, tx1 + 1):
                    self._dirty.add((tx, ty))
            # 画布内容变了 -> 让 render_filled() 的缓存失效 (它按这个计数判断)。
            try:
                self._seen_version = int(getattr(self, "_seen_version", 0)) + 1
            except Exception:
                pass
        except Exception:
            pass

    def _align_to_content(self, clean, old_slice, ov):
        """把这一帧的观测**亚像素级**对齐到已存内容上; 不需要或没把握时返回 None。

        位姿残差 (1~2px) 平时看不出来, 一到**重访**就致命: 新观测是平均进旧内容的,
        平均不会把内容挪到位, 只会把两份错开的内容叠在一起 —— 现场看到的就是重访
        区那一片「模糊的错位感」。所以平均之前先量一次残差, 把观测挪过去。
        残差只准在 ±_ALIGN_MAX_DELTA 内、且匹配分要够 (_ALIGN_MIN_SCORE), 拿不准
        就原样返回 (宁可不动, 也不要把内容挪歪)。
        """
        try:
            if _HAS_CV is False or ov is None or int(ov.sum()) < 400:
                return None
            if clean is None or old_slice is None:
                return None
            old_g = to_gray_bgr(old_slice)
            new_g = to_gray_bgr(clean)
            if old_g is None or new_g is None:
                return None
            mr = match_offset(_blur_for_match(old_g), _blur_for_match(new_g),
                              max_delta=int(self._ALIGN_MAX_DELTA))
            if mr is None or not mr.ok:
                return None
            if float(mr.score) < float(self._ALIGN_MIN_SCORE):
                return None
            lim = float(self._ALIGN_MAX_DELTA)
            dx = max(-lim, min(lim, float(mr.dx) * float(self._ALIGN_SIGN)))
            dy = max(-lim, min(lim, float(mr.dy) * float(self._ALIGN_SIGN)))
            if math.hypot(dx, dy) < float(self._ALIGN_MIN_SHIFT):
                return None
            h, w = clean.shape[:2]
            M = np.array([[1.0, 0.0, -dx], [0.0, 1.0, -dy]], np.float32)
            return cv2.warpAffine(clean, M, (w, h), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_REPLICATE)
        except Exception:
            return None

    def _debias_overlap(self, old, new, ov):
        """按重叠区把新观测的**低频明暗差**抹平 (返回 float32 观测)。

        半透明小地图压在一张「独立运动」的底层 3D 画面上: 角色走到不同位置,
        透出来的背景明暗不同, 同一个地图纹理在每帧里的整体亮度就不一样
        (现场「光影变化强烈」时最明显)。无条件平均这种帧, 拼出来的地图就是
        「又糊又扭」的一块 —— 内容其实对齐了, 亮度在互相打架。

        做法: 在重叠区取 (旧内容 - 新观测) 的差, 下采样 + 中值 + 低通得到
        低频差场, 再按它把新观测对齐到旧内容。中值滤掉内容边缘的差, 只留下
        整片整片的明暗偏移; 于是对齐之后, 剩下的差异就只剩「真错位/真变化」,
        交给 _gate_blend 判。
        """
        try:
            if self._clean is None or old is None or new is None:
                return new.astype(np.float32)
            if ov is None or not ov.any():
                return new.astype(np.float32)
            g = float(getattr(self, 'BLEND_DEBIAS_DOWN', 8) or 8)
            f = max(2, int(g))
            h, w = new.shape[:2]
            if h < 3 * f or w < 3 * f:
                return new.astype(np.float32)
            hh, ww = h // f, w // f
            o_s = cv2.resize(old, (ww, hh), interpolation=cv2.INTER_AREA)
            n_s = cv2.resize(new, (ww, hh), interpolation=cv2.INTER_AREA)
            ov_s = cv2.resize(ov.astype(np.float32), (ww, hh),
                              interpolation=cv2.INTER_AREA)
            d = o_s.astype(np.float32) - n_s.astype(np.float32)
            k = max(1, int(getattr(self, 'BLEND_DEBIAS_K', 3) or 3))
            if k >= 3 and min(hh, ww) > k:
                d = cv2.medianBlur(np.clip(d, -80.0, 80.0).astype(np.float32),
                                   3 if k == 3 else 5)
            d = cv2.GaussianBlur(d, (0, 0), max(1.0, k * 0.8))
            # **修正只留在重叠区里** (d = d * 重叠掩膜)。试过把它外推到整帧
            # (归一化卷积, 让新延展出来的那一片也吃同一个基准), 想修"两段录制的
            # 颜色深浅不同" —— **量过了, 是错的**: 新延展的那部分是**先被平移、
            # 后参与平均**的, 提前给它加修正会与后面帧的修正叠加成过冲, 实测两段
            # 的明暗差从 1.3 恶化到 16.7 (tools/pf_tone_seam_check.py)。
            # 现在这份 (只在重叠区里修) 已经能把"两段之间 12% 的亮度跳变"桥到
            # 1.3 以内 —— 前提是两段**有重叠**。
            if ov_s is not None and not getattr(self, '_DEBIAS_EXTRAPOLATE', False):
                d = d * np.clip(ov_s, 0.0, 1.0)[:, :, None]
            elif ov_s is not None:
                _w = np.clip(ov_s, 0.0, 1.0)
                _sig = max(1.0, k * 0.8)
                _num = cv2.GaussianBlur(d * _w[:, :, None], (0, 0), _sig)
                _den = cv2.GaussianBlur(_w, (0, 0), _sig)
                d = _num / np.maximum(_den, 1e-3)[:, :, None]

            d_full = cv2.resize(d, (w, h), interpolation=cv2.INTER_LINEAR)
            lim = float(getattr(self, 'BLEND_DEBIAS_MAX', 60.0) or 60.0)
            d_full = np.clip(d_full, -lim, lim)
            return new.astype(np.float32) + d_full
        except Exception:
            return new.astype(np.float32)

    def _decide_beta(self, beta: float, seen_before, sel) -> float:
        """按「这次重叠里有多少像素真的对得上」决定平均权重。

        位姿抖动/背景光影在**这一帧**里表现成「大量像素对不上」。无条件按固定
        beta 平均, 那些对不上的地方就是鬼影来源; 但一刀切地不平均又会丢掉
        重叠区本来能压掉的噪声。所以抽一块子样先看「对得上的占比」, 再按它缩放
        本次 beta:

            agree >= BLEND_DECIDE_FRAC  -> 正常平均 (beta 不变)
            agree 越小                  -> beta 越小 (最多缩到 0.1 倍)

        缩放值在帧间做缓慢跟随 (_gate_scale), 避免 beta 逐帧跳变把纹理搅乱。
        """
        try:
            ov = seen_before & sel
            n_ov = int(ov.sum())
            if n_ov < 400 or self._content is None:
                return float(beta)
            step = max(1, math.isqrt(max(1, n_ov // int(self.BLEND_DECIDE_PX))))
            cur = self._content[self._sl][::step, ::step]
            new = self._clean[::step, ::step]
            ovs = ov[::step, ::step]
            if int(ovs.sum()) < 120:
                return float(beta)
            diff = np.abs(cur.astype(np.int16)
                          - new.astype(np.int16)).max(axis=2)
            agree = float((diff[ovs] <= self.BLEND_GATE_LO).mean())
            frac = max(0.05, float(self.BLEND_DECIDE_FRAC))
            if agree >= frac:
                tgt = 1.0
            else:
                tgt = max(0.12, agree / frac)
            if (getattr(self, 'transparent_bg', True)
                    and agree >= float(getattr(self, 'BLEND_AVG_UP_FRAC', 0.75))):
                tgt = max(tgt, float(getattr(self, 'BLEND_AVG_UP_SCALE', 1.6)))
            k = max(0.02, min(1.0, float(self.BLEND_DECIDE_SLEW)))
            self._gate_scale = max(0.1, min(3.0, float(self._gate_scale)
                                            + (tgt - float(self._gate_scale)) * k))
            b_use = float(beta) * float(self._gate_scale)
            return float(max(0.0, min(
                float(getattr(self, 'BLEND_BETA_UP_MAX', 0.40)), b_use)))
        except Exception:
            return float(beta)

    def _gate_blend(self, cur, new, blend, beta, bad, shape):
        """重叠区融合的一致性门 (返回: 可用掩膜, 逐像素权重, 被拒掩膜, 覆写掩膜)。

        cur/new 是**同一坐标系**下的已存内容与新观测 (都是 uint8)。判据是两者的
        分通道最大绝对差:
            差异 <= BLEND_GATE_LO            -> 权重 = beta (照旧平滑压噪)
            差异 >= BLEND_GATE_HI            -> 权重 -> 0 (保住已存内容)
            中间                             -> 线性过渡
        半透明小地图 + 背景光影变化时, 同一块地图在不同位置的观测**天然对不
        上**; 位姿抖动又会把边缘错开 1~2px。无条件平均就把这些差异一起抹开,
        于是现场看到「又糊又扭」的条带。门限之内照旧融合, 之外保留已存内容。

        连续被拒的像素用 bad 计数把权重拉回 beta (阴影视差/场景真变了时能自愈),
        被拒到 2*tau 次的直接覆写 —— 那时已存内容才是错的那个。
        """
        diff = np.abs(cur.astype(np.int16) - new.astype(np.int16)).max(axis=2)
        diff = diff.astype(np.float32)
        lo = float(self.BLEND_GATE_LO)
        hi = float(max(lo + 1.0, self.BLEND_GATE_HI))
        h_, w_ = int(shape[0]), int(shape[1])
        gate_lin = np.clip((diff - lo) / (hi - lo), 0.0, 1.0)
        gate = lo + (hi - lo) * gate_lin
        share = np.clip(1.0 - gate / max(1e-6, float(self.BLEND_GATE_BETA)),
                        0.0, 1.0)
        w_all = (float(beta) * share).astype(np.float32)
        tau = max(1.0, float(self.BLEND_RECOVER_TAU))
        if bad is not None:
            rec = np.clip(bad.astype(np.float32) / tau, 0.0, 1.0)
            w_all = w_all + (float(beta) - w_all) * rec
        w_new = w_all[blend]
        rejected = ~(w_new > 0.0)
        blend_use = blend.copy()
        if rejected.any():
            idx = np.where(blend)
            blend_use[idx[0][rejected], idx[1][rejected]] = False
        w_use = w_new[~rejected]
        blend_fresh = None
        if bad is not None:
            strong = ((~rejected)
                      & (bad[blend].astype(np.float32) >= 2.0 * tau))
            if strong.any():
                idx2 = np.where(blend)
                keep = ~rejected
                blend_fresh = np.zeros((h_, w_), dtype=bool)
                blend_fresh[idx2[0][keep][strong],
                            idx2[1][keep][strong]] = True
        return (blend_use, w_use, rejected, blend_fresh)

    @staticmethod
    def _env_overrides() -> None:
        """现场调试开关 (发布版无痕迹): PF_BLEND_GATE=0 完全回到「无条件指数
        平均」, PF_BLEND_BETA / PF_BLEND_GATE_LO 可临时调参 —— 用来对照
        「这版地图和新融合哪个更好」, 地图生成出问题时能一键退役。
        """
        try:
            import os as _os_bl
            if str(_os_bl.environ.get('PF_BLEND_GATE', '') or '').strip() == '0':
                Stitcher.BLEND_GATE_ON = False
                Stitcher.BLEND_DEBIAS_ALWAYS = False
            _bg_beta = str(_os_bl.environ.get('PF_BLEND_BETA', '') or '').strip()
            if _bg_beta:
                Stitcher.BLEND_BETA = float(_bg_beta)
            _bg_lo = str(_os_bl.environ.get('PF_BLEND_GATE_LO', '') or '').strip()
            if _bg_lo:
                Stitcher.BLEND_GATE_LO = float(_bg_lo)
        except Exception:
            pass

    # **默认关闭 —— 现场验证过它是错的, 不要再打开。**
    # 它本来是给"位姿卡住 -> 锚定一把拽回"准备的补挪, 但自动触发时有个致命问题:
    # 被挪的那一块里, 大部分内容**本来就是对的** (位姿的修正多半发生在它写下去
    # 之前), 挪它等于把对的内容搬走; 更糟的是它只往"空的地方"写, 于是搬一次就
    # 在原地留下一份副本 —— 反复触发就成了现场那张"一叠摊开的副本 + 黑缝"
    # (用户截图: 录制刚开始, 右边一叠 3~4 份错开的地图)。
    # 真要修"卡住 -> 跳"的错位, 前提是**先证明那一块确实整体写歪了** (例如锚定
    # 丢了很长一段之后一次性跳回几十像素), 而不是每帧小修正累加够 4px 就动手。
    # 在拿到现场帧把那条判据量出来之前, 这个开关保持 False。
    _RECENT_WARP = False
    _RECENT_WARP_MIN = 4.0
    _RECENT_WARP_MAX_AREA = 4_000_000

    def warp_recent(self, dx: float, dy: float, box) -> bool:
        """把**最近这一段**写进地图的内容整体平移 (dx, dy) —— 位姿跳变后的补挪。

        为什么需要它: 角色走在一片没有纹理的地方 (草地 / 水面 / 大片同色地形) 时,
        逐帧匹配几乎没有信号, 位姿会**卡住不动**, 内容就一直往同一小块地方堆;
        等走到有特征的地方, 锚定一把把位姿拽回去 —— 那段内容被留在了错的位置,
        而拼接器**没有任何机制把它挪回来**, 于是错位永久留在图上。
        现场原话正是这个: 「偶尔会堆叠过多然后一下子跳到新的延展层产生的这种
        错位和堆叠痕迹」。

        做法 (只做平移, 只动给定的那块, 只往空的地方写):
          * 把 box 里的内容整体挪 (dx, dy);
          * 目标位置**已经有内容**的像素一个都不覆盖 (宁可少挪, 不许覆盖对的内容);
          * 挪完重算外接框, 并让预览缓存失效。
        拿不准 (框太大/挪出画布) 就什么都不做, 原样返回 False。
        """
        if not self._RECENT_WARP or self._content is None or box is None:
            return False
        if _x8b76 is False or _HAS_CV is False:
            return False
        try:
            dx = float(dx)
            dy = float(dy)
            if abs(dx) < 0.5 and abs(dy) < 0.5:
                return False
            bx0, by0, bx1, by1 = (int(round(float(v))) for v in box)
            if (bx1 - bx0) * (by1 - by0) > int(self._RECENT_WARP_MAX_AREA):
                return False
            gx0 = max(0, bx0 + self._origin_x)
            gy0 = max(0, by0 + self._origin_y)
            gx1 = min(self._w, bx1 + self._origin_x + 1)
            gy1 = min(self._h, by1 + self._origin_y + 1)
            if gx1 - gx0 < 4 or gy1 - gy0 < 4:
                return False
            rx0 = int(math.floor(gx0 + dx))
            ry0 = int(math.floor(gy0 + dy))
            rx1 = int(math.ceil(gx1 + dx))
            ry1 = int(math.ceil(gy1 + dy))
            if rx0 < 0 or ry0 < 0 or rx1 > self._w or ry1 > self._h:
                return False
            src = self._content[gy0:gy1, gx0:gx1].copy()
            src_seen = self._seen[gy0:gy1, gx0:gx1].copy()
            src_ref = (self._content_ref[gy0:gy1, gx0:gx1].copy()
                       if self._content_ref is not None else None)
            w_ = rx1 - rx0
            h_ = ry1 - ry0
            M = np.array([[1.0, 0.0, dx - (rx0 - gx0)],
                          [0.0, 1.0, dy - (ry0 - gy0)]], np.float32)
            dst = cv2.warpAffine(src, M, (w_, h_), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            dst_seen = cv2.warpAffine(src_seen.astype(np.uint8), M, (w_, h_),
                                      flags=cv2.INTER_NEAREST,
                                      borderMode=cv2.BORDER_CONSTANT,
                                      borderValue=0).astype(bool)
            dst_ref = None
            if src_ref is not None:
                dst_ref = cv2.warpAffine(src_ref, M, (w_, h_),
                                         flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_CONSTANT,
                                         borderValue=0)
            # 先清掉源区, 再往目标区写 —— 只写"目标区里本来没有内容"的像素。
            self._content[gy0:gy1, gx0:gx1] = 0
            self._seen[gy0:gy1, gx0:gx1] = False
            if src_ref is not None:
                self._content_ref[gy0:gy1, gx0:gx1] = 0
            tgt_seen = self._seen[ry0:ry1, rx0:rx1]
            take = dst_seen & ~tgt_seen
            if take.any():
                tgt = self._content[ry0:ry1, rx0:rx1]
                tgt[take] = dst[take]
                if dst_ref is not None:
                    self._content_ref[ry0:ry1, rx0:rx1][take] = dst_ref[take]
                tgt_seen |= dst_seen
            ys, xs = np.where(self._seen)
            if len(ys) == 0:
                self._bbox_world = None
            else:
                self._bbox_world = [
                    float(xs.min() - self._origin_x),
                    float(ys.min() - self._origin_y),
                    float(xs.max() + 1 - self._origin_x),
                    float(ys.max() + 1 - self._origin_y)]
            try:
                self._seen_version = int(getattr(self, "_seen_version", 0)) + 1
            except Exception:
                pass
            return True
        except Exception:
            return False

    def warp_world(self, dtheta: float, ax: float, ay: float,
                   tx: float, ty: float) -> bool:
        










        if self._content is None or _x8b76 is False or _HAS_CV is False:
            return False
        if self._bbox_world is None:
            return False
        wbx0, wby0, wbx1, wby1 = self._bbox_world
        pad = 8
        nx0 = ny0 = nx1 = ny1 = 0
        gx0 = gy0 = gx1 = gy1 = 0
        ok_room = False
        for _attempt in range(2):
            ox, oy = self._origin_x, self._origin_y
            gx0 = max(0, int(math.floor(wbx0)) + ox - pad)
            gy0 = max(0, int(math.floor(wby0)) + oy - pad)
            gx1 = min(self._w, int(math.ceil(wbx1)) + ox + pad)
            gy1 = min(self._h, int(math.ceil(wby1)) + oy + pad)
            if gy1 <= gy0 or gx1 <= gx0:
                return False
            acx = ax + ox
            acy = ay + oy
            ca, sa = math.cos(dtheta), math.sin(dtheta)
            corners = ((gx0, gy0), (gx1, gy0), (gx0, gy1), (gx1, gy1))
            tc = [(ca * (px - acx) - sa * (py - acy) + acx + tx,
                   sa * (px - acx) + ca * (py - acy) + acy + ty)
                  for (px, py) in corners]
            nx0 = int(math.floor(min(q[0] for q in tc))) - 1
            ny0 = int(math.floor(min(q[1] for q in tc))) - 1
            nx1 = int(math.ceil(max(q[0] for q in tc))) + 1
            ny1 = int(math.ceil(max(q[1] for q in tc))) + 1
            if nx1 - nx0 <= 0 or ny1 - ny0 <= 0 \
                    or nx1 - nx0 > 24000 or ny1 - ny0 > 24000:
                return False
            self._ensure_room(nx0, ny0, nx1, ny1)
            if (self._origin_x, self._origin_y) == (ox, oy):
                ok_room = True
                break
        if not ok_room:
            return False
        if nx0 < 0 or ny0 < 0 or nx1 > self._w or ny1 > self._h:
            return False
        try:





            acx = ax + self._origin_x
            acy = ay + self._origin_y
            ca, sa = math.cos(dtheta), math.sin(dtheta)
            w_ = nx1 - nx0
            h_ = ny1 - ny0

            rx = gx0 - acx
            ry = gy0 - acy
            M = np.array([[ca, -sa, ca * rx - sa * ry + acx + tx - nx0],
                          [sa, ca, sa * rx + ca * ry + acy + ty - ny0]],
                         dtype=np.float32)
            src = self._content[gy0:gy1, gx0:gx1]
            seen_src = self._seen[gy0:gy1, gx0:gx1]
            src_ref = (self._content_ref[gy0:gy1, gx0:gx1]
                       if self._content_ref is not None else None)
            dst = cv2.warpAffine(src, M, (w_, h_),
                                 flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            dst_ref = (cv2.warpAffine(src_ref, M, (w_, h_),
                                      flags=cv2.INTER_LINEAR,
                                      borderMode=cv2.BORDER_CONSTANT,
                                      borderValue=0)
                       if src_ref is not None else None)
            dst_seen = cv2.warpAffine(seen_src.astype(np.uint8), M, (w_, h_),
                                      flags=cv2.INTER_NEAREST,
                                      borderMode=cv2.BORDER_CONSTANT,
                                      borderValue=0)


            self._content[gy0:gy1, gx0:gx1] = 0
            self._seen[gy0:gy1, gx0:gx1] = False
            self._content[ny0:ny1, nx0:nx1] = dst
            self._seen[ny0:ny1, nx0:nx1] = dst_seen.astype(bool)


            if src_ref is not None:
                self._content_ref[gy0:gy1, gx0:gx1] = 0
                self._content_ref[ny0:ny1, nx0:nx1] = dst_ref

            ys, xs = np.where(self._seen[ny0:ny1, nx0:nx1])
            if len(ys) == 0:
                self._bbox_world = None
                if self._content_ref is not None:
                    self._content_ref = np.zeros_like(self._content)
                return True
            self._bbox_world = [float(nx0 + xs.min() - self._origin_x),
                                float(ny0 + ys.min() - self._origin_y),
                                float(nx0 + xs.max() + 1 - self._origin_x),
                                float(ny0 + ys.max() + 1 - self._origin_y)]
            ux0 = min(gx0, nx0); ux1 = max(gx1, nx1)
            uy0 = min(gy0, ny0); uy1 = max(gy1, ny1)
            tx0 = int(math.floor((ux0 - self._origin_x) / self.TILE))
            tx1 = int(math.floor((ux1 - 1 - self._origin_x) / self.TILE))
            ty0 = int(math.floor((uy0 - self._origin_y) / self.TILE))
            ty1 = int(math.floor((uy1 - 1 - self._origin_y) / self.TILE))
            for ty_i in range(ty0, ty1 + 1):
                for tx_i in range(tx0, tx1 + 1):
                    self._dirty.add((tx_i, ty_i))
            return True
        except Exception:
            return False

    def _bbox(self):
        
        if self._bbox_world is None or self._seen is None:
            return None
        wx0, wy0, wx1, wy1 = self._bbox_world
        return (int(math.floor(wy0)) + self._origin_y,
                int(math.ceil(wy1)) + self._origin_y,
                int(math.floor(wx0)) + self._origin_x,
                int(math.ceil(wx1)) + self._origin_x)


    def world_bbox(self):
        
        if self._bbox_world is None:
            return None
        return (float(self._bbox_world[0]), float(self._bbox_world[1]),
                float(self._bbox_world[2]), float(self._bbox_world[3]))

    def pop_dirty_tiles(self):
        
        out = sorted(self._dirty)
        self._dirty.clear()
        return out

    def tile_image(self, tx: int, ty: int):
        









        if self._content is None or _x8b76 is False:
            return None, 0.0, 0.0
        try:
            wx0 = float(tx) * self.TILE
            wy0 = float(ty) * self.TILE
            cx0 = int(wx0) + self._origin_x
            cy0 = int(wy0) + self._origin_y
            cx1 = cx0 + self.TILE
            cy1 = cy0 + self.TILE
            ix0 = max(0, cx0)
            iy0 = max(0, cy0)
            ix1 = min(self._w, cx1)
            iy1 = min(self._h, cy1)
            if ix1 - ix0 < 8 or iy1 - iy0 < 8:
                return None, 0.0, 0.0
            if not self._seen[iy0:iy1, ix0:ix1].any():
                return None, 0.0, 0.0
            # **瓦片 = 原始内容 + 软边缘收毛边 + 补"被包住的洞"**。
            # 这就是用户确认过的样子 (原话: "这次对了! 但是没有走到的区域为什么
            # 还是会自动拓展") —— 画面是干净的, 边缘由软边缘收过。
            # ⚠ **绝不许在这里做"从四周向内填"**: 瓦片是逐块渲染的, 每块只看到
            # 自己那 512x512、没有任何全局信息, 对它做"向内填"就等于"每块从自己
            # 的四条边往里长", 块与块之间对不上 -> 拼出一张放射状补丁图
            # (现场: "拼接逻辑完全错了"), 而且每帧重复扩散会把录制拖卡。
            # "大范围填平"那套已经整条撤掉了 (见文件末尾的说明)。
            part = self._finalize(iy0, iy1, ix0, ix1, soft_edge=True, pad=4,
                                  fill_holes=True)
            if part is None:
                return None, 0.0, 0.0
            full = np.zeros((self.TILE, self.TILE, 3), dtype=np.uint8)
            full[iy0 - cy0: iy0 - cy0 + part.shape[0],
                 ix0 - cx0: ix0 - cx0 + part.shape[1]] = part
            img = bgr_to_qimage(full)
            if img is None:
                return None, 0.0, 0.0
            return img, wx0, wy0
        except Exception:
            return None, 0.0, 0.0

    def render(self) -> _afd('ZPrw3YjzyFV2hSFbjQ=='):
        
        if self._content is None or _x8b76 is False:
            return None
        try:
            b = self._bbox()
            if b is None:
                return None
            y0, y1, x0, x1 = b
            # **完全退回用户确认过的那一版**: 保存出来的图 = 原始内容 +
            # 软边缘收毛边 + 补"被包住的洞"。不做"从四周向内填平"(那会拖出斜向
            # 条纹), 也不裁外圈(那会和逐瓦片预览长得不一样)。
            out = self._finalize(y0, y1, x0, x1, soft_edge=True,
                                 fill_holes=True)
            if out is None:
                return None
            return bgr_to_qimage(out)
        except Exception:
            return None

    def render_ndarray(self) -> _afd('Zei01o/mmls3sm5JyPLa6EY='):
        
        if self._content is None or _x8b76 is False:
            return None
        try:
            b = self._bbox()
            if b is None:
                return None
            y0, y1, x0, x1 = b
            return self._content[y0:y1, x0:x1].copy()
        except Exception:
            return None

    def render_gray(self) -> _afd('Zei01o/mmls3sm5JyPLa6EY='):
        bgr = self.render_ndarray()
        if bgr is None:
            return None
        return to_gray_bgr(bgr)

    def content_stats_sample(self, stride: int = 4):
        






        if self._content is None or _x8b76 is False:
            return None
        try:
            b = self._bbox()
            if b is None:
                return None
            y0, y1, x0, x1 = b
            stride = max(1, int(stride))
            reg = self._content[y0:y1:stride, x0:x1:stride]
            seen = self._seen[y0:y1:stride, x0:x1:stride]
            if reg.size == 0:
                return None
            g = to_gray_bgr(reg)
            if g is None:
                return None
            return g[seen]
        except Exception:
            return None

    def render_with_origin(self):
        



        if self._content is None or _x8b76 is False:
            return None, 0.0, 0.0
        try:
            b = self._bbox()
            if b is None:
                return None, 0.0, 0.0
            y0, y1, x0, x1 = b
            out = self._finalize(y0, y1, x0, x1, soft_edge=True,
                                 fill_holes=True)
            if out is None:
                return None, 0.0, 0.0
            img = bgr_to_qimage(out)
            ox, oy = self.canvas_to_world(float(x0), float(y0))
            return img, ox, oy
        except Exception:
            return None, 0.0, 0.0

    @staticmethod
    def _fill_enclosed_holes(content, seen):
        







        # 返回值第二项 = 补过之后的"已知"掩膜。调用方 (_finalize) 随后还要按
        # 已知做软边缘, 若还拿**原始的** seen, 刚补出来的像素会被乘回 0 ——
        # 洞白补了, 图上照样是黑点 (现场"拼好的图上一堆黑点"的真凶)。
        if _HAS_CV is False:
            return content, seen.astype(bool)
        try:
            unseen = ~(seen.astype(bool))
            if not unseen.any():
                return content, ~unseen
            _num, labels = cv2.connectedComponents(
                unseen.astype(np.uint8), connectivity=4)
            border = np.unique(np.concatenate(
                [labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]))
            inner = unseen & ~np.isin(labels, border)
            known = ~unseen
            # **大片没观测到的地方不许"编"**。最典型的就是录制刚开始时角色图标
            # 那个圆盘 (半径是捕捉框短边的 20%): 它是"被包住"的, 于是一直被扩散
            # 补出来 —— 一出图就是中心一圈放射状的涂抹 (现场: "中心部分好像是
            # 通过什么算法强行延展的")。而**那种地方随着走动自然会被真正观测到**,
            # 根本不用编。所以这里按**粗细**把大洞摘出去:
            #   腐蚀 17x17 之后还剩下的 = 又粗又大的洞 -> 留黑, 等真观测;
            #   一腐蚀就没了的 = 细缝 (帧间没接上的窄缝 / 写图掩膜漏掉的细条)
            #   -> 照补 (它们很多永远不会被再观测到, 不补就是永久黑纹)。
            try:
                _kb = np.ones((17, 17), np.uint8)
                _big = cv2.erode(inner.astype(np.uint8), _kb) > 0
                if _big.any():
                    _big = cv2.dilate(_big.astype(np.uint8), _kb).astype(bool)
                    inner = inner & ~_big
            except Exception:
                pass
            # **细缝也要补**。写图掩膜是逐帧判的, 一条窄窄的没写到的缝 (现场:
            # 地图上一条条竖着的黑条纹 —— 玩家沿着一条竖直的地物走, 那一列在
            # 每一帧里都恰好落在"贴着画面边"的拒写带里, 于是每一帧都被拒) 会
            # 一直连到地图边界, 靠上面那条"被包住"的判据**永远补不到**。
            # 判据换成**粗细 + 周围写过没有**:
            #   * 腐蚀一下就没了  -> 细缝 (粗块腐蚀完还剩一大片, 不会被误伤);
            #   * 周围大半都写过  -> 它在地图**里面**, 不是外圈那层虚无
            #     (外圈虽然也细, 但外面全是黑的, 这一条把它挡在外面)。
            try:
                _thin = unseen & (cv2.erode(unseen.astype(np.uint8),
                                            np.ones((5, 5), np.uint8)) == 0)
                if _thin.any():
                    # 判"它在地图里面"用的是**两边都有内容** (竖缝左右要有、
                    # 横缝上下要有), 而不是"周围一圈的占比"。占比那种判法在
                    # **条纹一密**的时候就失灵 (一条条挨着, 13x13 邻域里内容
                    # 不到 75%, 于是判成"外面是虚无"不补) —— 那些像素结果只被
                    # 软边缘压暗了一半, 现场看到的就是一条条灰黑色的细纹。
                    _d = 9
                    _s = known
                    _l = np.zeros_like(_s);  _l[:, _d:] = _s[:, :-_d]
                    _r = np.zeros_like(_s);  _r[:, :-_d] = _s[:, _d:]
                    _u = np.zeros_like(_s);  _u[_d:, :] = _s[:-_d, :]
                    _dn = np.zeros_like(_s); _dn[:-_d, :] = _s[_d:, :]
                    inner = inner | (_thin & ((_l & _r) | (_u & _dn)))
            except Exception:
                pass
            if not inner.any():
                return content, ~unseen
            known_f = known.astype(np.float32)
            img_f = content.astype(np.float32)
            for _ in range(64):
                grow = inner & ~known
                if not grow.any():
                    break
                ksum = cv2.blur(known_f, (5, 5))
                csum = cv2.blur(img_f * known_f[:, :, None], (5, 5))
                hit = grow & (ksum > 0.01)
                if not hit.any():
                    break
                img_f[hit] = csum[hit] / np.maximum(ksum[hit][:, None], 1e-6)
                known_f[hit] = 1.0
                known |= hit
            return (np.clip(np.rint(img_f), 0, 255).astype(np.uint8),
                    known)
        except Exception:
            return content, seen.astype(bool)

    def render_filled(self, min_interval: float = 0.40):
        """录制预览那张图 -> (numpy BGR, 世界原点 x, 世界原点 y); 失败 None。

        **它与「保存大地图」(render_with_origin) 是同一张图**: 走的是同一条
        _finalize (原始内容 + 软边缘收毛边 + 补「被包住的洞」), 所以「预览里
        看到什么, 存出来就是什么」。这条一致性是刻意的 —— 两张图不一样时,
        用户在录制阶段根本没法判断自己到底录成了什么。

        **没有观测到的区域一律纯黑**。那是「虚无」, 不是地图的一部分, 更不该
        被补成地图的样子 (界面上本来就是这么写的, 见 lang_table 的
        pf_map_info_live: 「纯黑 = 还没走到的区域」)。

        历史 (都试过并已撤掉, 记在这里免得再走):
          * 整图 cv2.inpaint 把「从没被帧覆盖过的外圈」填平 -> 外圈被涂抹成一大
            片沿着边界的渐变条纹 (现场: 「没有生成的部分被涂抹成一坨了, 应该
            是纯黑的虚无才对」), 顺带还有个性能问题: 1600x1700 上单次 3.8s,
            而录制时每 150ms 就会被问一次 —— 那不是「缓存没做好」, 是那套算法
            本身不该在这里跑;
          * 逐瓦片「从四周向内填」 -> 每块只看得见自己那 512x512, 拼出放射状
            补丁 (「拼接逻辑完全错了」);
          * 自动量小地图范围去裁 -> 每帧范围不同, 帧与帧接不上 (「越改越错!」)。

        注意: **纯黑不等于退回「一堆黑点」**。被包住的洞仍然由 _finalize 的
        fill_holes 补掉, 黑的只有**确实没有观测过**的外圈。

        带缓存 + 节流: 录制时每 150ms 就被问一次, 大画布上重算一次 _finalize
        要几十到几百毫秒, 不缓存会把界面拖住。缓存按 _seen_version 判新旧 ——
        它在每次 add_frame 末尾自增, 所以「版本没变」就等于「图没变」。
        """
        if self._content is None or _x8b76 is False:
            return None
        try:
            _sig = int(getattr(self, "_seen_version", 0))
            _cache = getattr(self, "_fill_cache", None)
            if _cache is not None:
                if _cache[0] == _sig:
                    return _cache[2], _cache[3], _cache[4]
                # 节流间隔按**上次实测耗时**自适应, 而不是一个固定值: 同一台
                # 机器上画布会从几百 px 长到几千 px, 单次 _finalize 的耗时差两
                # 个数量级 —— 固定 0.2s 在小图上白白压低了刷新率 (用户看到的是
                # "走过的区域半天不出现"), 在大图上又挡不住卡顿。
                try:
                    _cost_prev = float(_cache[5])
                except Exception:
                    _cost_prev = 0.0
                _gap = 0.0 if float(min_interval) <= 0.0 else max(
                    float(min_interval), min(2.0, 2.5 * _cost_prev))
                if (time.monotonic() - _cache[1]) < _gap:
                    # 刚算过 -> 先把上一张给出去 (录制中每帧都重算会把界面拖住);
                    # 版本号不更新, 所以下一轮一定会重算, 不会永远停在旧图上。
                    return _cache[2], _cache[3], _cache[4]
            b = self._bbox()
            if b is None:
                return None
            y0, y1, x0, x1 = b
            _t0 = time.monotonic()
            out = self._finalize(y0, y1, x0, x1, soft_edge=True,
                                 fill_holes=True)
            _cost = time.monotonic() - _t0
            if out is None:
                return None
            ox, oy = self.canvas_to_world(float(x0), float(y0))
            try:
                self._fill_cache = (int(_sig), float(time.monotonic()),
                                    out, float(ox), float(oy), float(_cost))
            except Exception:
                pass
            return out, float(ox), float(oy)
        except Exception:
            return None

    def _finalize(self, y0: int, y1: int, x0: int, x1: int,
                  soft_edge: bool = True, pad: int = 0,
                  fill_holes: bool = False):
        







        try:
            Y0 = max(0, y0 - pad)
            Y1 = min(self._h, y1 + pad)
            X0 = max(0, x0 - pad)
            X1 = min(self._w, x1 + pad)
            if Y1 <= Y0 or X1 <= X0:
                return None
            content = self._content[Y0:Y1, X0:X1]
            seen_crop = self._seen[Y0:Y1, X0:X1]
            if fill_holes:
                # 补过的像素要算"已知": 否则下面的软边缘会把它重新乘成 0,
                # 洞等于没补 (现场保存出来的图上那些黑点就是这么留下的)。
                content, seen_crop = self._fill_enclosed_holes(content,
                                                              seen_crop)
            if not soft_edge or _HAS_CV is False:
                out = content.copy()
            else:
                mask_f = seen_crop.astype(np.float32)
                mask_f = cv2.GaussianBlur(mask_f, (0, 0), sigmaX=1.0)
                out = content.astype(np.float32) * np.clip(mask_f, 0.0, 1.0)[:, :, None]
                out = np.clip(np.rint(out), 0, 255).astype(np.uint8)
            if pad > 0 and (Y0 < y0 or X0 < x0 or Y1 > y1 or X1 > x1):
                out = out[max(0, y0 - Y0): out.shape[0] - max(0, Y1 - y1),
                          max(0, x0 - X0): out.shape[1] - max(0, X1 - x1)]
            return out
        except Exception:
            return None

    def snapshot_window(self, cx: float, cy: float, radius: int):
        






        if self._content is None or _x8b76 is False:
            return None
        try:
            half = int(radius) + max(self.frame_w, self.frame_h) // 2
            wx0 = int(math.floor(cx)) - half
            wy0 = int(math.floor(cy)) - half
            size = 2 * half

            cx0 = max(0, wx0 + self._origin_x)
            cy0 = max(0, wy0 + self._origin_y)
            cx1 = min(self._w, wx0 + self._origin_x + size)
            cy1 = min(self._h, wy0 + self._origin_y + size)
            if cx1 - cx0 < 32 or cy1 - cy0 < 32:
                return None


            src = self._content_ref if self._content_ref is not None \
                else self._content
            win = src[cy0:cy1, cx0:cx1]
            gray = to_gray_bgr(win)
            if gray is None:
                return None
            ox, oy = self.canvas_to_world(float(cx0), float(cy0))
            return gray, float(ox), float(oy)
        except Exception:
            return None








def icon_mask_from_patch(gray, thr=None, keep_main=True, erode=0):
    





    if gray is None or _HAS_CV is False or _x8b76 is False:
        return None, thr
    try:
        g = gray
        if g.ndim == 3:
            g = to_gray_bgr(g)
        g = g.astype(np.float32)
        h, w = g.shape[:2]
        if h < 6 or w < 6:
            return None, thr
        border = np.concatenate([g[0, :], g[-1, :], g[:, 0], g[:, -1]])
        bg = float(np.median(border))
        diff = np.abs(g - bg)
        t = float(thr) if thr is not None else max(12.0, 0.45 * float(diff.max()))
        m = (diff > t).astype(np.uint8) * 255
        if int((m > 0).sum()) < 6:
            return None, t
        k = np.ones((3, 3), np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k, iterations=2)
        if keep_main:
            n, lab, stats, _c = cv2.connectedComponentsWithStats(m, 8)
            if n > 1:
                cy, cx = h // 2, w // 2
                pick = 1
                best = -1
                for i in range(1, n):
                    a = int(stats[i, cv2.CC_STAT_AREA])
                    if a > best:
                        best, pick = a, i
                if lab[cy, cx] != 0:
                    pick = int(lab[cy, cx])
                m = ((lab == pick).astype(np.uint8)) * 255

        inv = (m == 0).astype(np.uint8)
        ff = inv.copy()
        fmask = np.zeros((h + 2, w + 2), np.uint8)
        cv2.floodFill(ff, fmask, (0, 0), 2)
        holes = (ff == 1).astype(np.uint8) * 255
        m = cv2.bitwise_or(m, holes)
        if erode and int(erode) > 0:


            e = cv2.erode(m, np.ones((3, 3), np.uint8), iterations=int(erode))
            if int((e > 0).sum()) >= 6:
                m = e
        if int((m > 0).sum()) < 6:
            return None, t
        return m, t
    except Exception:
        return None, thr

def decode_icon_template(png_bytes, auto_mask: bool = True):
    










    if not png_bytes or _x8b76 is False or _HAS_CV is False:
        return None
    try:
        buf = np.frombuffer(bytes(png_bytes), dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if img is None:
            return None
        mask = None
        if img.ndim == 3 and img.shape[2] == 4:



            alpha = img[:, :, 3]
            mask = (alpha >= 128).astype(np.uint8) * 255
            img = img[:, :, :3]
        g = to_gray_bgr(img) if img.ndim == 3 else img.astype(np.uint8)
        if g is None or g.shape[0] < 6 or g.shape[1] < 6:
            return None
        if mask is None and auto_mask:
            mask = _xac18(g)
        return g, mask
    except Exception:
        return None


def decode_icon_template_color(png_bytes):
    """图标模板的**彩色**版本 -> (BGR, mask) —— 没有颜色时返回 None。

    为什么单独要它: decode_icon_template 一律转灰度 (匹配确实在灰度上做),
    但"颜色门"与"模板太小时按颜色找图标"这两条**必须要颜色**。老卡片里的模板
    是灰度存出来的 (见 icon_capture_dialog.icon_png 的历史), 这里如实返回 None,
    调用方退回灰度那一套。
    """
    if not png_bytes or _HAS_CV is False:
        return None
    try:
        buf = np.frombuffer(bytes(png_bytes), dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if img is None or getattr(img, "ndim", 0) != 3:
            return None
        if img.shape[2] == 4:
            bgr = np.ascontiguousarray(img[:, :, :3])
            mask = ((img[:, :, 3] >= 128).astype(np.uint8) * 255)
        elif img.shape[2] == 3:
            bgr = np.ascontiguousarray(img)
            mask = None
        else:
            return None
        if bgr.shape[0] < 2 or bgr.shape[1] < 2:
            return None
        # 三个通道一模一样 = 灰度存出来的, 没有颜色可用
        try:
            if (float(np.abs(bgr[:, :, 0].astype(np.int16)
                             - bgr[:, :, 2].astype(np.int16)).max()) < 1
                    and float(np.abs(bgr[:, :, 1].astype(np.int16)
                                     - bgr[:, :, 2].astype(np.int16)).max()) < 1):
                return None
        except Exception:
            pass
        return bgr, mask
    except Exception:
        return None


def _xac18(g):
    





    try:
        h, w = g.shape[:2]
        border = np.concatenate([g[0, :], g[-1, :], g[:, 0], g[:, -1]])
        bg = float(np.median(border))
        diff = np.abs(g.astype(np.float32) - bg)
        thr = max(10.0, 0.35 * float(diff.max()))
        m = (diff > thr).astype(np.uint8)
        if int(m.sum()) < 8:
            return None
        n, lab, stats, _c = cv2.connectedComponentsWithStats(m, 8)
        if n <= 1:
            return None

        cy, cx = h // 2, w // 2
        pick = 0
        best_area = 0
        for i in range(1, n):
            area = int(stats[i, cv2.CC_STAT_AREA])
            if area > best_area:
                best_area = area
                pick = i
        if lab[cy, cx] != 0:
            pick = int(lab[cy, cx])
        sel = (lab == pick).astype(np.uint8) * 255
        if int((sel > 0).sum()) < 8:
            return None
        k = np.ones((3, 3), np.uint8)
        sel = cv2.morphologyEx(sel, cv2.MORPH_CLOSE, k, iterations=2)

        inv = (sel == 0).astype(np.uint8)
        ff = inv.copy()
        hh, ww = inv.shape
        fmask = np.zeros((hh + 2, ww + 2), np.uint8)
        cv2.floodFill(ff, fmask, (0, 0), 2)
        holes = (ff == 1).astype(np.uint8) * 255
        sel = cv2.bitwise_or(sel, holes)
        area = int((sel > 0).sum())
        if area < 8 or area > 0.85 * h * w:
            return None
        return sel
    except Exception:
        return None

class IconHeading:
    















    def __init__(self, template_gray, mask=None, search_px: int = 2,
                 coarse_deg: float = 5.0, fine_deg: float = 1.0,
                 min_score: float = 0.30, upscale: int = 1,
                 require_mask: bool = True, settings=None):
        self.ok = False
        try:
            self.st = dict(settings or {})
        except Exception:
            self.st = {}
        self.templ = None
        self.mask = None
        self.search_px = max(0, int(search_px))
        self.coarse = max(1.0, float(coarse_deg))
        self.fine = max(0.25, float(fine_deg))
        self.min_score = float(min_score)



        self.scale = max(1, min(6, int(upscale)))
        try:
            if template_gray is None or _HAS_CV is False:
                return
            t = template_gray
            if t.ndim == 3:
                t = to_gray_bgr(t)
            t = t.astype(np.float32)
            if t.shape[0] < 6 or t.shape[1] < 6:
                return
            self.templ = t
            if mask is None:
                if require_mask:



                    return
                self.mask = np.ones_like(t, dtype=np.float32)
            else:
                m = mask
                if m.ndim == 3:
                    m = to_gray_bgr(m)
                if m.shape[:2] != t.shape[:2]:
                    m = cv2.resize(m.astype(np.float32),
                                   (t.shape[1], t.shape[0]),
                                   interpolation=cv2.INTER_NEAREST)
                self.mask = (m.astype(np.float32) > 127).astype(np.float32)
                if float(self.mask.sum()) < 12.0:
                    self.mask = np.ones_like(t, dtype=np.float32)
            if self.scale > 1:
                s = float(self.scale)
                self.templ = cv2.resize(self.templ, None, fx=s, fy=s,
                                        interpolation=cv2.INTER_CUBIC)
                self.mask = cv2.resize(self.mask, None, fx=s, fy=s,
                                       interpolation=cv2.INTER_NEAREST)



            # 预处理高通 σ: **默认 0 (原图)** —— 与图标库那条路同一档, 理由见
            # icon360_load 的说明 (真实抓帧实测: 高通把图标的掩膜内相关从 0.751
            # 压到 0.467, 而那正是 min_score 判"像不像"用的尺子)。
            self.hp_sigma = max(0.0, _st_float(self.st, "icon360_hp_sigma", 0.0))
            if self.hp_sigma > 0.0:
                sig = max(0.2, self.hp_sigma * float(self.scale))
                self.templ = self.templ - cv2.GaussianBlur(self.templ, (0, 0), sig)
            # **去掉模板的直流**: 打分用的是"掩膜内去均值后的相关", 而粗扫
            # (TM_CCOEFF_NORMED) 本来就扣窗口均值 —— 模板里留着直流只会在
            # "掩膜占满整块"时把分母撑大, 让真位置的分数**系统性地偏低**
            # (实测: 不扣直流时掩膜占满 100% 的模板一路掉到 0.28, 认不出来)。
            _mk = (self.mask > 0.5)
            if int(_mk.sum()) >= 8:
                self.templ = self.templ - float(self.templ[_mk].mean())
            self.mask = (self.mask > 0.5).astype(np.float32)
            self.ok = True
        except Exception:
            self.ok = False


    def _rotated(self, deg: float):
        h, w = self.templ.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
        t = cv2.warpAffine(self.templ, M, (w, h), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_REPLICATE)
        m = cv2.warpAffine(self.mask, M, (w, h), flags=cv2.INTER_NEAREST,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return t, m

    def angle(self, frame_bgr, prior=None, search_deg=None):
        










        if not self.ok or frame_bgr is None or _HAS_CV is False:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            th, tw = self.templ.shape[:2]
            pad = self.search_px * self.scale
            ph, pw = th + 2 * pad, tw + 2 * pad
            oh = max(6, int(round(ph / float(self.scale))))
            ow = max(6, int(round(pw / float(self.scale))))
            fh, fw = g.shape[:2]
            if fh < oh or fw < ow:
                return None
            cx, cy = fw // 2, fh // 2
            x0 = cx - ow // 2
            y0 = cy - oh // 2
            x0 = max(0, min(fw - ow, x0))
            y0 = max(0, min(fh - oh, y0))
            small = g[y0:y0 + oh, x0:x0 + ow].astype(np.float32)
            if self.scale > 1:
                patch = cv2.resize(small, (pw, ph),
                                   interpolation=cv2.INTER_CUBIC)
            else:
                patch = small
            if float(getattr(self, "hp_sigma", 0.0)) > 0.0:
                sig = max(0.2, float(self.hp_sigma) * float(self.scale))
                patch = patch - cv2.GaussianBlur(patch, (0, 0), sig)


            self._pgx = cv2.Sobel(patch, cv2.CV_32F, 1, 0, ksize=3)
            self._pgy = cv2.Sobel(patch, cv2.CV_32F, 0, 1, ksize=3)


            cands = []
            if prior is not None and search_deg is not None:
                # **prior 是航向, 模板转角是它的相反数** (locate 报的 theta = -deg)。
                # 老实现这里少了这个负号, 窗口整体偏到镜像侧 —— 先验只要不是 0,
                # 真角度就可能落在窗外, 表现是"上一拍明明认到了, 这一拍反而丢了"。
                c0 = -math.degrees(float(prior))
                rng = max(self.coarse, float(search_deg))
                deg = c0 - rng
                while deg <= c0 + rng + 1e-6:
                    t, m = self._rotated(deg)
                    cands.append((self._score(t, m), deg))
                    deg += self.coarse
            else:
                deg = 0.0
                while deg < 360.0 - 1e-6:
                    t, m = self._rotated(deg)
                    cands.append((self._score(t, m), deg))
                    deg += self.coarse
            if not cands:
                return None
            cands.sort(key=lambda c: -c[0])
            best = (cands[0][1], cands[0][0])

            if prior is None:
                for sc, dg in cands[1:]:
                    sep = abs((dg - best[0] + 180.0) % 360.0 - 180.0)
                    if sep > 15.0:
                        if sc >= best[1] - 0.08:
                            return None
                        break
            lo = best[0] - self.coarse
            hi = best[0] + self.coarse
            deg = lo
            while deg <= hi + 1e-6:
                t, m = self._rotated(deg)
                sc = self._score(t, m)
                if sc > best[1]:
                    best = (deg, sc)
                deg += self.fine
            if best[1] < self.min_score:
                return None
            return (math.radians(-best[0]), float(best[1]))
        except Exception:
            return None



    def locate(self, frame_bgr, prior_xy=None, radius_px=None, prior=None,
               search_deg=None, angle_step_deg=15.0, min_score=None):
        """在**整帧**里找角色图标 -> (x, y, theta_rad, score), 找不到 None。

        与 angle() 的根本区别, 也是它存在的唯一理由:
            angle() 只在画面**正中央**那一小块里找 —— 它假设「图标恒在捕捉框
            中心「。可捕捉框是用户自己手画的, 小地图也不一定把角色摆在正中。
            拿框心顶替角色位置的后果非常隐蔽: 整条路线会**整体偏移一个固定
            矢量**, 地图上完全看不出来, 只表现为「角色总是走在路线旁边」。
            所以角色位置只能靠找图标本身。

        先用归一化互相关做全画面 (或先验附近) 的粗搜, 再用与 angle() 同一套
        梯度相关 + 掩膜打分在候选附近精修 —— 图标上可能叠着别的东西, 掩膜
        必须参与, 只用粗搜会被那一块带偏。
        """
        if not self.ok or frame_bgr is None or _HAS_CV is False:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            fh, fw = g.shape[:2]
            th, tw = self.templ.shape[:2]
            if fh < th + 4 or fw < tw + 4:
                return None
            gf = g.astype(np.float32)
            gp = gf
            if float(getattr(self, "hp_sigma", 0.0)) > 0.0:
                sig = max(0.2, float(self.hp_sigma) * float(self.scale))
                gp = gf - cv2.GaussianBlur(gf, (0, 0), sig)

            x0, y0, x1, y1 = 0, 0, fw, fh
            if prior_xy is not None:
                r = int(radius_px if radius_px else max(24, min(fw, fh) // 3))
                x0 = max(0, int(prior_xy[0]) - r)
                y0 = max(0, int(prior_xy[1]) - r)
                x1 = min(fw, int(prior_xy[0]) + r)
                y1 = min(fh, int(prior_xy[1]) + r)
                if x1 - x0 < tw + 4 or y1 - y0 < th + 4:
                    x0, y0, x1, y1 = 0, 0, fw, fh
            win = gp[y0:y1, x0:x1]
            if win.shape[0] < th + 2 or win.shape[1] < tw + 2:
                return None

            if prior is not None and search_deg is not None:
                # 与 angle() 同一个约定: prior 是航向, 转角取相反数 (少了这个负号
                # 窗口会开到镜像侧, 先验越准越找不到)。
                c0 = -math.degrees(float(prior))
                rng = max(self.coarse, float(search_deg))
                degs = []
                d = c0 - rng
                step = max(1.0, float(angle_step_deg))
                while d <= c0 + rng + 1e-6:
                    degs.append(d)
                    d += step
            else:
                step = max(2.0, float(angle_step_deg))
                degs = [i * step for i in range(max(1, int(round(360.0 / step))))]
            if not degs:
                return None

            best = None
            for deg in degs:
                t, m = self._rotated(deg)
                try:
                    sc = cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED)
                except Exception:
                    continue
                sc = np.nan_to_num(sc, nan=-1.0, posinf=-1.0, neginf=-1.0)
                _mn, mx, _mnl, mxl = cv2.minMaxLoc(sc)
                if float(mx) <= 0.0:
                    continue
                if best is None or float(mx) > best[0]:
                    best = (float(mx), float(deg), int(mxl[0]), int(mxl[1]))
            if best is None:
                return None

            p = max(2, int(self.search_px * self.scale))
            ccx = x0 + best[2] + tw / 2.0
            ccy = y0 + best[3] + th / 2.0
            pw = tw + 2 * p
            phh = th + 2 * p
            pad = p + 2
            gp_pad = cv2.copyMakeBorder(gp, pad, pad, pad, pad,
                                        cv2.BORDER_REPLICATE)
            gx0 = int(round(ccx - tw / 2.0)) - p + pad
            gy0 = int(round(ccy - th / 2.0)) - p + pad
            if (gx0 < 0 or gy0 < 0 or gx0 + pw > gp_pad.shape[1]
                    or gy0 + phh > gp_pad.shape[0]):
                return None
            patch = gp_pad[gy0:gy0 + phh, gx0:gx0 + pw]
            pgx = cv2.Sobel(patch, cv2.CV_32F, 1, 0, ksize=3)
            pgy = cv2.Sobel(patch, cv2.CV_32F, 0, 1, ksize=3)
            pph, ppw = patch.shape[:2]
            ccx_p = ppw / 2.0
            ccy_p = pph / 2.0

            final = None
            deg = best[1] - self.coarse
            while deg <= best[1] + self.coarse + 1e-6:
                t, m = self._rotated(deg)
                sel = m > 0.5
                n = int(sel.sum())
                if n >= 6:
                    tx = cv2.Sobel(t, cv2.CV_32F, 1, 0, ksize=3)[sel]
                    ty = cv2.Sobel(t, cv2.CV_32F, 0, 1, ksize=3)[sel]
                    tden = math.sqrt(float((tx * tx).sum()
                                           + (ty * ty).sum())) + 1e-9
                    for dy in range(-p, p + 1):
                        for dx in range(-p, p + 1):
                            ax = int(round(ccx_p + dx - tw / 2.0))
                            ay = int(round(ccy_p + dy - th / 2.0))
                            if (ax < 0 or ay < 0 or ax + tw > ppw
                                    or ay + th > pph):
                                continue
                            wx = pgx[ay:ay + th, ax:ax + tw][sel]
                            wy = pgy[ay:ay + th, ax:ax + tw][sel]
                            if wx.size != n:
                                continue
                            wden = math.sqrt(float((wx * wx).sum()
                                                   + (wy * wy).sum()))
                            if wden < self.MIN_GRAD_ENERGY * math.sqrt(float(n)):
                                continue
                            sc = float((tx * wx).sum() + (ty * wy).sum()) \
                                / (tden * wden + 1e-9)
                            if final is None or sc > final[0]:
                                final = (sc, float(deg), dx, dy)
                deg += self.fine
            ms = float(min_score if min_score is not None else self.min_score)
            if final is None:
                # 精修一格都没跑出来 (图标太小 / 画面太平), 退回粗搜结果, 但
                # 粗搜分数与梯度相关不是一个尺度, 门槛得单独定。
                if best[0] < 0.45:
                    return None
                return (float(ccx), float(ccy), math.radians(-best[1]),
                        float(best[0]))
            if final[0] < ms:
                return None
            return (float(ccx + final[2]), float(ccy + final[3]),
                    math.radians(-final[1]), float(final[0]))
        except Exception:
            return None


    MIN_PATCH_STD = 2.5
    MIN_GRAD_ENERGY = 6.0

    def _score(self, templ, mask) -> float:
        







        sel = mask > 0.5
        n = int(sel.sum())
        if n < 6:
            return -2.0
        th, tw = templ.shape[:2]
        ph, pw = self._pgx.shape[:2]
        p = self.search_px * self.scale
        tx = cv2.Sobel(templ, cv2.CV_32F, 1, 0, ksize=3)[sel]
        ty = cv2.Sobel(templ, cv2.CV_32F, 0, 1, ksize=3)[sel]
        tden = math.sqrt(float((tx * tx).sum() + (ty * ty).sum())) + 1e-9
        best = -2.0
        for dy in range(-p, p + 1):
            for dx in range(-p, p + 1):
                x0 = int(round(pw / 2.0 + dx - tw / 2.0))
                y0 = int(round(ph / 2.0 + dy - th / 2.0))
                if x0 < 0 or y0 < 0 or x0 + tw > pw or y0 + th > ph:
                    continue
                wx = self._pgx[y0:y0 + th, x0:x0 + tw][sel]
                wy = self._pgy[y0:y0 + th, x0:x0 + tw][sel]
                if wx.size != n:
                    continue
                wden = math.sqrt(float((wx * wx).sum() + (wy * wy).sum()))
                if wden < self.MIN_GRAD_ENERGY * math.sqrt(float(n)):
                    continue
                sc = float((tx * wx).sum() + (ty * wy).sum()) / (tden * wden + 1e-9)
                if sc > best:
                    best = sc
        return best


class IconSilhouette:
    











    def __init__(self, size: int = 26, thresh: float = 12.0,
                 coarse_deg: float = 4.0, fine_deg: float = 0.5,
                 min_pixels: int = 16, min_score: float = 0.30):
        self.size = max(10, int(size))
        self.thresh = float(thresh)
        self.coarse = max(1.0, float(coarse_deg))
        self.fine = max(0.25, float(fine_deg))
        self.min_pixels = int(min_pixels)
        self.min_score = float(min_score)
        self.bg = None
        self.ref = None
        self.ok = False


    def _patch(self, frame_bgr):
        if frame_bgr is None or _HAS_CV is False:
            return None
        g = to_gray_bgr(frame_bgr)
        if g is None:
            return None
        h, w = g.shape[:2]
        s = self.size
        if h < s or w < s:
            return None
        return g[h // 2 - s // 2: h // 2 + s // 2,
                 w // 2 - s // 2: w // 2 + s // 2].astype(np.float32)

    def set_background_patch(self, bg_gray) -> bool:
        






        if bg_gray is None or _x8b76 is False:
            return False
        try:
            g = bg_gray
            if g.ndim == 3:
                g = to_gray_bgr(g)
            if g is None or g.shape[0] != self.size or g.shape[1] != self.size:
                return False
            self.bg = g.astype(np.float32)
            return True
        except Exception:
            return False

    def learn_background(self, frames) -> bool:
        
        ps = [self._patch(f) for f in (frames or [])]
        ps = [p for p in ps if p is not None]
        if len(ps) < 3:
            return False
        self.bg = np.median(np.stack(ps), axis=0)
        return True

    def set_reference(self, frame_bgr) -> bool:
        p = self._patch(frame_bgr)
        if p is None or self.bg is None:
            return False
        ref = np.abs(p - self.bg)
        if int((ref > self.thresh).sum()) < self.min_pixels:
            return False
        self.ref = ref
        self.ok = True
        return True

    def silhouette(self, frame_bgr):
        p = self._patch(frame_bgr)
        if p is None or self.bg is None:
            return None
        return np.abs(p - self.bg)

    @staticmethod
    def _rot(img, deg):
        h, w = img.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
        return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    def angle(self, frame_bgr, prior=None, search_deg=None):
        





        if not self.ok or self.ref is None:
            return None
        sb = self.silhouette(frame_bgr)
        if sb is None:
            return None
        m = ((self.ref > self.thresh) | (sb > self.thresh)).astype(np.float32)
        n = float(m.sum())
        if n < self.min_pixels:
            return None
        b = sb * m
        b = b - b.sum() / n
        bden = math.sqrt(float((b * b).sum())) + 1e-9
        best = (0.0, -2.0)

        def score(deg):
            a = self._rot(self.ref, deg) * m
            a = a - a.sum() / n
            den = math.sqrt(float((a * a).sum())) * bden + 1e-9
            return float((a * b).sum()) / den

        if prior is not None and search_deg is not None:
            c0 = math.degrees(float(prior))
            rng = max(self.coarse, float(search_deg))
            deg = c0 - rng
            while deg <= c0 + rng + 1e-6:
                sc = score(deg)
                if sc > best[1]:
                    best = (deg, sc)
                deg += self.coarse
        else:
            deg = 0.0
            while deg < 360.0 - 1e-6:
                sc = score(deg)
                if sc > best[1]:
                    best = (deg, sc)
                deg += self.coarse
        lo, hi = best[0] - self.coarse, best[0] + self.coarse
        deg = lo
        while deg <= hi + 1e-6:
            sc = score(deg)
            if sc > best[1]:
                best = (deg, sc)
            deg += self.fine
        if best[1] < self.min_score:
            return None
        return (math.radians(-best[0]), float(best[1]))

# 逐帧匹配前的**带通**系数: 半透明小地图透出来的底层 3D 画面是"大块明暗"
# (低频), 它随镜头/位移以不同速率滑动 —— 相邻两帧对不上主要就是它在捣乱,
# 现场表现就是拼出来的地图有明显**堆叠/拖影感**。把低频压掉再匹配, 剩下的
# 街道/建筑边缘才是两幅图真正共有的东西。σ=8 是实测最稳的一档。
TRACK_HIGHPASS_SIGMA = 8.0


def _track_highpass(gray):
    """匹配用带通: gray - Gaussian(gray, σ) + 128 (没有 cv2 就原样返回)。"""
    try:
        if gray is None or not _HAS_CV:
            return gray
        b = cv2.GaussianBlur(gray, (0, 0), float(TRACK_HIGHPASS_SIGMA))
        return cv2.addWeighted(gray, 1.0, b, -1.0, 128.0)
    except Exception:
        return gray


class PlayerTracker:
    














    CENTER_RATIO = 0.15
    STATIC_DIFF_MAX = 1.5



    STATIC_MOVE_MAX = 0.8
    MOVE_DEADBAND = 0.35
    CRAWL_THRESHOLD = 1.2

    ANGLE_DEADBAND = 0.00873

    # 「小地图不随角色旋转」时允许的旋转搜索范围 (度)。真实旋转恒为 0, 再去
    # ±50° 里挑一个就是自己给自己找错 —— 见 rot_lock。
    ROT_LOCK_DEG = 3.0

    def __init__(self, frame_w: int, frame_h: int, max_delta: int = 48,
                 rot_range_deg: float = 50.0, transparent_bg: bool = True,
                 rot_lock: bool = False):
        self.frame_w = int(frame_w)
        self.frame_h = int(frame_h)
        # 小地图半透明 (底层 3D 画面透出来) 时, 逐帧匹配前先压掉那层低频光影;
        # 不透明的小地图直接拿原图匹配 —— 带通会把大块地形/水面也压掉, 反而
        # 少了信息 (实测: 不透明场景 结构相关 0.937 -> 0.930)。
        self.transparent_bg = bool(transparent_bg)
        self.max_delta = max(4, int(max_delta))
        self.rot_range_deg = float(rot_range_deg)
        # True = 用户说的是「北朝上、不随角色旋转」的固定小地图。这时逐帧的旋转
        # 搜索范围要压到 ROT_LOCK_DEG —— 录制侧以前**无条件**按 ±50° 搜, 于是
        # 固定朝向的小地图也每帧去猜一个角度: 猜歪的那几帧会被**按错误角度**写进
        # 地图, 现场就是「某几张图片堆叠不到位」的重影, 边缘也跟着参差不齐。
        # 但不能一锁到底 (开关填错 / 游戏真会转时, 锁死等于整段录废), 所以
        # 只在匹配一直很顺时锁, 连续对不上就自动放开 —— 见 update 里的 rng_deg。
        self.rot_lock = bool(rot_lock)
        self.world_x = 0.0
        self.world_y = 0.0
        self.world_theta = 0.0
        self._prev_gray = None
        self._prior_a = 0.0
        self._prior_dx = 0.0
        self._prior_dy = 0.0
        self._match_conf = 0.0
        self._a_ema = 0.0
        self.last_anchor_score = 0.0
        self.last_anchor_dth = 0.0
        self._anchor_dth_ema = 0.0
        self._pend_dx = 0.0
        self._pend_dy = 0.0
        self._fail_n = 0
        self.frames = 0
        self.last_score = 0.0
        self.last_ok = False
        self.last_angle = 0.0
        self.last_static = False
        self.last_disp_world = None


        self.vel_ema = None



        self.allow_static_freeze = True

    def reset(self, world_x: float = 0.0, world_y: float = 0.0,
              world_theta: float = 0.0):
        
        self.world_x = float(world_x)
        self.world_y = float(world_y)
        self.world_theta = float(world_theta)
        self._pend_dx = 0.0
        self._pend_dy = 0.0
        self.last_disp_world = None
        self.vel_ema = None

    def resync_reference(self, frame_bgr) -> None:
        





        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return
        self._prev_gray = gray
        self._prior_a = 0.0
        self._prior_dx = 0.0
        self._prior_dy = 0.0
        self._match_conf = 0.0
        self._fail_n = 0
        self.last_ok = False
        self.last_static = False
        self.last_disp_world = None

    def hard_reset(self):
        
        self.reset(0.0, 0.0, 0.0)
        self._prev_gray = None
        self._prior_a = 0.0
        self._prior_dx = 0.0
        self._prior_dy = 0.0
        self._match_conf = 0.0
        self._fail_n = 0
        self.frames = 0
        self.last_score = 0.0
        self.last_ok = False
        self.last_angle = 0.0
        self.last_static = False

    def _decay_vel(self):
        
        if self.vel_ema is not None:
            self.vel_ema = (self.vel_ema[0] * 0.5, self.vel_ema[1] * 0.5)
            if math.hypot(self.vel_ema[0], self.vel_ema[1]) < 0.3:
                self.vel_ema = None

    def update(self, frame_bgr, dt: Optional[float] = None) -> bool:
        






        if frame_bgr is None or _x8b76 is False:
            return False
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return False
        # 半透明小地图: 带通之后再匹配 (压掉底图那层大块明暗, 只留共有的结构)。
        if getattr(self, 'transparent_bg', True):
            gray = _track_highpass(gray)
        self.frames += 1
        if self._prev_gray is None:
            self._prev_gray = gray
            self.last_ok = False
            self.last_static = False
            self.last_disp_world = None
            return False









        if frames_nearly_identical(self._prev_gray, gray, self.STATIC_DIFF_MAX) \
                and not scene_changed(self._prev_gray, gray):
            self._prev_gray = gray
            self.last_ok = True
            self.last_static = True
            self.last_score = 1.0
            self.last_angle = 0.0
            self.last_disp_world = (0.0, 0.0)
            self._decay_vel()

            self._prior_a = 0.0
            self._prior_dx = 0.0
            self._prior_dy = 0.0
            self._pend_dx = 0.0
            self._pend_dy = 0.0
            self._match_conf = 0.0
            self._fail_n = 0
            return True
        self.last_static = False





        rng_deg = self.rot_range_deg
        if self.rot_lock and self._fail_n < 2:
            # 固定朝向的小地图: 旋转只可能是 0 (留一点余量给重采样)。连续两帧
            # 匹配失败就说明"锁"错了 —— 下一帧自动放开到 rot_range_deg。
            rng_deg = min(rng_deg, float(self.ROT_LOCK_DEG))
        if self._match_conf >= 0.45:
            pv_deg = abs(math.degrees(self._prior_a))
            rng_deg = min(self.rot_range_deg, max(18.0, pv_deg * 2.5 + 12.0))
            if rng_deg < self.rot_range_deg - 1.0:






                hint = _xc397(self._prev_gray, gray, 0.0, 0.0)
                if hint is not None \
                        and abs(math.degrees(hint[0])) > rng_deg * 0.55:
                    rng_deg = self.rot_range_deg



        eff_max_delta = self.max_delta
        if dt is not None and float(dt) > 0.0:
            dt_ = float(dt)
            eff_max_delta = int(self.max_delta
                                * min(3.0, max(1.0, math.sqrt(dt_ / 0.1))))
            rng_deg = min(120.0, rng_deg * min(2.4, max(1.0, dt_ / 0.1)))
        if self._fail_n > 0:
            eff_max_delta = int(min(
                eff_max_delta * min(1.0 + 0.6 * self._fail_n, 2.0),
                max(8.0, min(self.frame_w, self.frame_h) * 0.45)))
        mr = match_offset_rot(self._prev_gray, gray, eff_max_delta,
                              angle_range_deg=rng_deg,
                              prior_angle=self._prior_a,
                              prior_dx=self._prior_dx, prior_dy=self._prior_dy)
        self._match_conf = mr.score if mr.ok else 0.0
        if mr.ok:
            self._fail_n = 0
        if mr.ok:


            dev_deg = abs(math.degrees(wrap_angle(mr.angle - self._prior_a)))
            if dev_deg >= rng_deg - 3.5:
                self._match_conf = 0.0

        dx = mr.dx if mr.ok else 0.0
        dy = mr.dy if mr.ok else 0.0
        prev_raw = self._prev_gray
        self._prev_gray = gray
        self.last_score = mr.score
        self.last_angle = mr.angle
        if not mr.ok:
            self._fail_n = min(self._fail_n + 1, 5)
            self.last_ok = False
            self.last_disp_world = None
            return False







        a_raw = mr.angle if mr.ok else 0.0
        if (math.hypot(dx, dy) < self.STATIC_MOVE_MAX
                and abs(wrap_angle(a_raw)) < self.ANGLE_DEADBAND
                and (self.allow_static_freeze
                     or not scene_changed(prev_raw, gray))):
            self.last_ok = True
            self.last_static = True
            self.last_score = mr.score
            self.last_angle = 0.0
            self.last_disp_world = (0.0, 0.0)
            self._prior_a = 0.0
            self._prior_dx = 0.0
            self._prior_dy = 0.0
            self._decay_vel()
            return True


        if math.hypot(dx, dy) < self.MOVE_DEADBAND:
            dx = dy = 0.0

        a_out = mr.angle if mr.ok else 0.0
        if abs(a_out) < self.ANGLE_DEADBAND:
            a_out = 0.0










        lim = max(math.radians(22.0),
                  self._a_ema * 3.5 + math.radians(3.0))
        if _x179c and abs(a_out) > lim:
            a_out = math.copysign(lim, a_out)
        atk = 0.5 if abs(a_out) > self._a_ema else 0.08
        self._a_ema += (abs(a_out) - self._a_ema) * atk

        ca, sa = math.cos(self.world_theta), math.sin(self.world_theta)
        dwx = dx * ca - dy * sa
        dwy = dx * sa + dy * ca






        mag = math.hypot(dwx, dwy)
        if mag < self.CRAWL_THRESHOLD:
            self._pend_dx += dwx
            self._pend_dy += dwy
            if math.hypot(self._pend_dx, self._pend_dy) < self.CRAWL_THRESHOLD:
                self.world_theta = wrap_angle(self.world_theta + a_out)
                self._prior_a = a_out
                self._prior_dx = dx
                self._prior_dy = dy
                self.last_ok = True
                self.last_disp_world = (0.0, 0.0)
                self._decay_vel()
                return True
            dwx, dwy = self._pend_dx, self._pend_dy
            self._pend_dx = 0.0
            self._pend_dy = 0.0
        else:
            self._pend_dx = 0.0
            self._pend_dy = 0.0
        self.world_x += dwx
        self.world_y += dwy
        self.world_theta = wrap_angle(self.world_theta + a_out)
        self._prior_a = a_out
        self._prior_dx = dx
        self._prior_dy = dy
        self.last_ok = True
        self.last_disp_world = (dwx, dwy)

        if self.vel_ema is None:
            self.vel_ema = (dwx, dwy)
        else:
            k_v = 0.3
            self.vel_ema = (self.vel_ema[0] + (dwx - self.vel_ema[0]) * k_v,
                            self.vel_ema[1] + (dwy - self.vel_ema[1]) * k_v)
        return True

    def __getstate__(self):
        return None





class PathRecorder:
    














    def __init__(self, min_dist: float = 3.0):
        self.min_dist = float(min_dist)
        self.points: List[Tuple[float, float]] = []
        self.times: List[float] = []
        self.thetas: List[float] = []
        self.icon_thetas: List[float] = []
        self.icon_valid: int = 0


        self.marks: List[dict] = []

    def clear(self):
        self.points.clear()
        self.times.clear()
        self.thetas.clear()
        self.icon_thetas.clear()
        self.icon_valid = 0
        self.marks.clear()

    def add_mark(self, kind: str, t: float, x: float, y: float,
                 dpsi: float = 0.0, dt: float = 0.0,
                 dx: Optional[List[int]] = None) -> dict:
        """打个标记点 (录制侧快捷键触发)。

        kind: 「route」 = 路线标记 (A* 的分段边界) / 「turn」 = 转向标记。
        每个标记都记下**当时最近的路点索引**, 回放侧据此换算成录制轨迹上的
        弧长位置 —— 标记点始终钉在录制轨迹上, 而不是一个可能与轨迹脱节的
        裸坐标 (轨迹本身已经证明那条路能走通, 这个钉子让 A* 不会跑出走廊)。
        """
        m = {
            "k": str(kind),
            "i": max(0, len(self.points) - 1),
            "t": float(t),
            "x": float(x),
            "y": float(y),
        }
        if kind == "turn":


            m["dpsi"] = float(dpsi)
            m["dt"] = float(dt)
            if dx:
                m["dx"] = [int(v) for v in dx]
        self.marks.append(m)
        return m

    def mark_arcs(self) -> List[float]:
        """每个标记点在录制轨迹上的弧长位置 (与 self.marks 一一对应)。"""
        cum = [0.0]
        for i in range(1, len(self.points)):
            cum.append(cum[-1] + math.hypot(
                self.points[i][0] - self.points[i - 1][0],
                self.points[i][1] - self.points[i - 1][1]))
        out: List[float] = []
        for m in self.marks:
            try:
                i = int(m.get("i", 0))
            except Exception:
                i = 0
            out.append(cum[max(0, min(len(cum) - 1, i))])
        return out

    def add(self, x: float, y: float, t: Optional[float] = None,
            theta: Optional[float] = None,
            icon_theta: Optional[float] = None):
        if self.points:
            lx, ly = self.points[-1]
            if math.hypot(x - lx, y - ly) < self.min_dist:
                return
        self.points.append((float(x), float(y)))
        self.times.append(float(t if t is not None else time.time()))
        self.thetas.append(float(theta) if theta is not None else 0.0)
        if icon_theta is not None:
            self.icon_thetas.append(float(icon_theta))
            self.icon_valid += 1
        else:


            self.icon_thetas.append(
                self.icon_thetas[-1] if self.icon_thetas else 0.0)

    def length(self) -> float:
        total = 0.0
        for i in range(1, len(self.points)):
            total += math.hypot(self.points[i][0] - self.points[i - 1][0],
                                self.points[i][1] - self.points[i - 1][1])
        return total

    def to_list(self):
        return [list(p) for p in self.points]


class MarkCapture:
    """录制侧标记采集器: **一个快捷键**, 同时拿到「标记点」和「这次转向」。

    现场操作流 (用户实测形态, 决定了这里的状态机):
        前进一段 -> 停下 -> 按标记键 -> 用鼠标转向 -> 转完继续前进
    所以按一下要同时完成两件事:
        * 在当前路点打一个标记 (A* 的分段边界 / 回放时的停转点);
        * **开始采集紧接着的那次站立转向** (逐帧鼠标位移 + 朝向变化)。

    转向的结束**不需要第二次按键** —— 「角色重新开始移动」就是转向结束:
        PathRecorder 只在角色移动时才产出路点 (静立不产点),
        所以「又开始有路点」这件事本身就是「转完了」的信号, 与用户的
        主观操作 (转完接着走) 完全一致。

    为什么把转向记成逐帧 dx 序列:
        回放时真正需要的是「这次转向到底转了多少」。与其在回放时拿带噪的
        观测去在线推断游戏的鼠标响应 (现在的做法, 也是 laggy 误判/视角
        左右摆这一整类问题的来源), 不如在录制时把**用户实际发出的位移**
        原样记下来, 回放直接重放。dpsi/dt 留作转完复核。

    为什么放在 core 而不是 Qt 页面:
        这套时序一旦错一拍, 录出来的标记就是错的, 而错误的标记会一路带到
        回放, 现场几乎无法定位。放这里可以离线自检。
    """

    ROUTE = "route"


    MIN_TURN_S = 0.25


    MIN_MOVE_PX = 15.0

    def __init__(self):
        self.active = False
        self.marker = None
        self.dx_seq: List[int] = []
        self._t0 = 0.0
        self._psi0 = None
        self._icon0: Optional[float] = None
        self._mx = 0.0
        self._my = 0.0

    def reset(self) -> None:
        self.active = False
        self.marker = None
        self.dx_seq = []
        self._t0 = 0.0
        self._psi0 = None
        self._icon0 = None
        self._mx = 0.0
        self._my = 0.0

    def note_mouse_dx(self, dx: int) -> None:
        """每帧喂入本帧鼠标位移 (只在转向采集中累计)。"""
        if self.active and dx:
            self.dx_seq.append(int(dx))

    def mark(self, rec: PathRecorder, t: float, x: float, y: float,
             psi: float, icon: Optional[float] = None):
        """按下标记键: 落一个标记点, 并开始采集随后的站立转向。

        psi  = 当时的**通用角度通道**读数 (图标优先, 否则小地图 θ), 可为 None;
        icon = 当时的**角色图标角**读数 (抠了模板才有), 可为 None。

        两个绝对读数都原样写进标记 (psi0 / icon0): 回放要的不只是「这次转了
        多少度「, 还有」录制者当时到底朝哪「 —— 有了它, 检测点的目标朝向就是
        录制真值, 而不是回放时用路线几何反推的近似值 (圆角化会把后者带偏)。
        """
        m = rec.add_mark(self.ROUTE, t, x, y)
        self.active = True
        self.marker = m
        self.dx_seq = []
        self._t0 = float(t)
        # psi = None = 这次录制**没有可信的角度通道** (北向小地图且没抠
        # 角色图标): 幅度是"量不到", 不是"0°" —— 见 note_motion。
        self._psi0 = None if psi is None else float(psi)
        self._icon0 = None if icon is None else float(icon)
        self._mx = float(x)
        self._my = float(y)
        if self._psi0 is not None:
            m["psi0"] = float(self._psi0)
        if self._icon0 is not None:
            m["icon0"] = float(self._icon0)
        return m

    def note_motion(self, t: float, x: float, y: float, psi: float,
                    icon: Optional[float] = None):
        """角色**真的走开了** -> 转向结束, 把幅度/位移序列补进那个标记。

        两个门槛都必要, 缺一个现场就全是 0° 转向:
          * MIN_TURN_S —— 按标记键那一帧本身往往就有位移;
          * MIN_MOVE_PX —— 站着转视角时追踪器位置有 3px 级抖动, 而
            PathRecorder 的 min_dist 就是 3px, 抖动一过门就产出路点。
            只看「有没有新路点」会把站立转向在按下那一瞬间就结算成 0°,
            大地图上每个标记都标 0°。必须要求**离开标记点足够远**
            才认定「转完接着走了」。
        """
        if not self.active or self.marker is None:
            return None
        if float(t) - self._t0 < self.MIN_TURN_S:
            return None
        if math.hypot(float(x) - self._mx, float(y) - self._my) < self.MIN_MOVE_PX:
            return None
        # 幅度只在**真的量到过**时写: 没有可信角度通道 (psi=None) 时写一个
        # 0.0, 回放就会把"测不到"当成"这次只转了 0°" 而去复核残差 —— 把
        # 用户真转过的角度当误差补回去 (现场: 转向越补越小/越补越乱)。
        # 缺失即"未知": 回放据此只做开环重放 (见 playback 的标记状态机)。
        d = None
        if psi is not None and self._psi0 is not None:
            d = float(psi) - self._psi0
        if d is None:
            self.marker.pop("dpsi", None)
            self.marker["dpsi_src"] = "none"
        else:
            self.marker["dpsi"] = math.degrees(
                math.atan2(math.sin(d), math.cos(d)))
            self.marker["dpsi_src"] = "angle"
        # 转向**后**的绝对读数 (与 mark() 里的 psi0/icon0 成对): 回放侧据此
        # 得到"转完该朝哪"的直接真值, 连"转了多少度"一起可核对。
        if psi is not None:
            try:
                self.marker["psi1"] = float(psi)
                self.marker["psi_src"] = ("icon" if icon is not None
                                          else "theta")
            except Exception:
                pass
        if icon is not None:
            try:
                self.marker["icon1"] = float(icon)
            except Exception:
                pass
        self.marker["dt"] = max(0.0, float(t) - self._t0)
        self.marker["turn"] = 1
        if self.dx_seq:
            self.marker["dx"] = list(self.dx_seq)
        done = self.marker
        self.active = False
        self.marker = None
        self.dx_seq = []
        return done


class RecData:
    

    def __init__(self):
        self.version = 2
        self.created_at = 0.0
        self.capture = {}
        self.waypoints = []
        self.path_times = []
        self.path_thetas = []

        self.path_icon_thetas = []


        self.marks = []


        # 录制时就跑好的 A* 精修路线, 含 θ / 图标角 / 时间三路按弧长重映射后
        # 的序列。回放侧直接用它, **不再在回放开始时重新规划** —— 现场要求
        # "路线在录制时就定下来": 回放前那次重规划会让路线在开跑前一刻变化,
        # 而且每个点位都不可控 (录制者看到的和回放走的不是同一条)。
        self.refined = []
        self.rftheta = []
        self.rficon = []
        self.rftimes = []


        self.map_origin = [0.0, 0.0]
        self.map_png = None
        self.map_w = 0
        self.map_h = 0


        # ---------------- 自备大地图路线 (路线设置的第二种来源) ----------------
        # 与录制拼接是**两条并列的路线来源**, 共用 .pfz 容器但互不干扰:
        #   src_kind = "stitched" -> 老路数 (小地图捕捉 -> 拼接 -> 录制轨迹);
        #   src_kind = "imported" -> 用户自己截的游戏大地图 (M 图), 不走录制,
        #                             路线由标出来的道路 + A* 规划得到。
        # 老 .pfz 没有这些字段 -> 读成默认值, 就是 "stitched"。
        self.src_kind = "stitched"


        # 自备图坐标 -> 实时坐标的**标定** (位置匹配的产物)。
        # 规划出来的路线画在自备图的像素上, 角色要照着走就必须知道这张图
        # 与实时小地图的比例/偏移; 没有它, 这条路线只是一根画在图上的线。
        #   scale: 自备图 1px 等于多少个实时像素
        #   ox/oy: 自备图原点在实时坐标里的位置
        #   theta: 自备图相对实时小地图的旋角 (北朝上的图恒为 0)
        #   score: 匹配置信度 (0~1), 供 UI 如实显示"这次匹配敢不敢认"
        self.align_cfg = {}


        # **遗留字段**: 早期"点两个颜色认路"用的颜色基准 (BGR) + 容差。
        # 那套 UI 与算法已经删除 (认路改成"沿路涂一笔 -> 从笔迹里量出来",
        # 见 road_mask_from_scribble), 但 .pfz 里可能还留着这几个键, 所以
        # 字段本身保留 —— 只为了老文件读写往返不丢数据, 新保存不再写入。
        self.road_bgr = [0, 0, 0]
        self.wall_bgr = [0, 0, 0]
        self.road_tol = 0
        self.wall_tol = 0


        # 「③ 地图编辑」页手画出来的两个图层 (PNG 字节, 与底图同尺寸):
        #   block_png —— 障碍掩膜 (墙/水面/悬崖, 用户一笔笔涂的);
        #   road_png  —— 涂抹认出 + 手工擦除之后的**最终**道路掩膜。
        # 前者压根推不出来 (纯手工), 后者重算要看用户当时擦过哪里 —— 都存进来,
        # .pfz 才算"这一步就是最终文件"。老文件没有这两个字段 -> None。
        self.block_png = None
        self.road_png = None

        # 「① 构建捕捉器」页的两样东西也要跟着 .pfz 走:
        #   capture  —— 捕捉框的位置/大小/形状 (还有帧率、小地图是否半透明);
        #   icon_png —— 用户抠好的角色图标模板 (带 alpha 的 PNG)。
        # 不存的话, 每次重开软件双击卡片都要**重新框一次、重新抠一次**, 而这两步
        # 恰恰是最费事、最容易和前一次不一致的 (框差几像素, 定位与朝向就整体偏)。
        # 老 .pfz 没有这两个键 -> capture 为 {}, icon_png 为 None。
        self.icon_png: Optional[bytes] = None

    def to_dict(self):
        d = {
            _afd('ff3oy4Lohg=='): self.version,
            _afd('aOr/2Z/ijHY3vw=='): self.created_at,
            _afd('aPnqzJ71jQ=='): self.capture,
            _afd('fPnjyITuhl0l'): self.waypoints,
            _afd('e/nu0LTzgUQzuA=='): self.path_times,
            _afd('e/nu0LTzgEwiqj0='): self.path_thetas,
            _afd('e/nu0LTui0Y4lDpdjcjU9Q=='): self.path_icon_thetas,
            _afd('Zvno05g='): self.marks,
            _afd('ef380YXijA=='): self.refined,
            _afd('ef7u0I7ziQ=='): self.rftheta,
            _afd('ef7z24Tp'): self.rficon,
            _afd('ef7u0Ybimw=='): self.rftimes,
            _afd('Zvnq54T1gU4/pQ=='): self.map_origin,
            _afd('Zvnq55w='): self.map_w,
            _afd('Zvnq54M='): self.map_h,
            _afd('Zvnq55vpj3Y0/Xo='): base64.b64encode(self.map_png).decode(_afd('auv50YI=')) if self.map_png else None,
            "src_kind": str(self.src_kind or "stitched"),
            "align_cfg": dict(self.align_cfg or {}),
            "road_bgr": [int(v) for v in (self.road_bgr or [0, 0, 0])],
            "wall_bgr": [int(v) for v in (self.wall_bgr or [0, 0, 0])],
            "road_tol": int(self.road_tol or 0),
            "wall_tol": int(self.wall_tol or 0),
            "block_png": base64.b64encode(self.block_png).decode(_afd('auv50YI=')) if self.block_png else None,
            "road_png": base64.b64encode(self.road_png).decode(_afd('auv50YI=')) if self.road_png else None,
            "capture_cfg": dict(self.capture or {}),
            "icon_png": base64.b64encode(self.icon_png).decode(_afd('auv50YI=')) if self.icon_png else None,
        }
        return d

    @classmethod
    def from_dict(cls, d: dict) -> _afd('Wf35/IrziQ=='):
        rd = cls()
        rd.version = int(d.get(_afd('ff3oy4Lohg=='), 1))
        rd.created_at = float(d.get(_afd('aOr/2Z/ijHY3vw=='), 0.0))
        rd.capture = dict(d.get(_afd('aPnqzJ71jQ=='), {}) or {})
        rd.waypoints = [[float(a), float(b)] for a, b in (d.get(_afd('fPnjyITuhl0l')) or [])]
        rd.path_times = [float(x) for x in (d.get(_afd('e/nu0LTzgUQzuA==')) or [])]
        try:
            rd.path_thetas = [float(x) for x in (d.get(_afd('e/nu0LTzgEwiqj0=')) or [])]
        except Exception:
            rd.path_thetas = []
        if len(rd.path_thetas) != len(rd.waypoints):
            rd.path_thetas = []
        try:
            rd.path_icon_thetas = [float(x)
                                   for x in (d.get(_afd('e/nu0LTui0Y4lDpdjcjU9Q==')) or [])]
        except Exception:
            rd.path_icon_thetas = []
        if len(rd.path_icon_thetas) != len(rd.waypoints):
            rd.path_icon_thetas = []
        try:
            rd.marks = [dict(m) for m in (d.get(_afd('Zvno05g=')) or [])
                        if isinstance(m, dict)]
        except Exception:
            rd.marks = []
        try:
            rd.refined = [[float(a), float(b)]
                          for a, b in (d.get(_afd('ef380YXijA==')) or [])]
        except Exception:
            rd.refined = []
        _n_ref = len(rd.refined)
        for _attr, _tok in (("rftheta", _afd('ef7u0I7ziQ==')),
                            ("rficon", _afd('ef7z24Tp')),
                            ("rftimes", _afd('ef7u0Ybimw=='))):
            try:
                _vals = [float(x) for x in (d.get(_tok) or [])]
            except Exception:
                _vals = []


            setattr(rd, _attr, _vals if len(_vals) == _n_ref else [])
        rd.map_origin = [float(x) for x in (d.get(_afd('Zvnq54T1gU4/pQ==')) or [0.0, 0.0])]
        rd.map_w = int(d.get(_afd('Zvnq55w='), 0))
        rd.map_h = int(d.get(_afd('Zvnq54M='), 0))
        b64 = d.get(_afd('Zvnq55vpj3Y0/Xo='))
        if b64:
            try:
                rd.map_png = base64.b64decode(b64)
            except Exception:
                rd.map_png = None

        # 自备大地图那几个字段: 老 .pfz 里没有 -> 保持 __init__ 的默认值
        # (src_kind="stitched"), 于是新旧两种路线来源在同一个容器里共存,
        # 读老文件的行为一个字节都不变。
        try:
            rd.src_kind = str(d.get("src_kind") or "stitched")
        except Exception:
            rd.src_kind = "stitched"
        try:
            rd.align_cfg = dict(d.get("align_cfg") or {})
        except Exception:
            rd.align_cfg = {}
        for _attr in ("road_bgr", "wall_bgr"):
            try:
                _v = [int(x) for x in (d.get(_attr) or [0, 0, 0])]
            except Exception:
                _v = [0, 0, 0]
            setattr(rd, _attr, _v if len(_v) == 3 else [0, 0, 0])
        for _attr in ("road_tol", "wall_tol"):
            try:
                setattr(rd, _attr, int(d.get(_attr) or 0))
            except Exception:
                setattr(rd, _attr, 0)
        # 编辑图层: 老 .pfz 没有这两个键 -> 保持 None (读老文件行为不变)
        for _attr in ("block_png", "road_png", "icon_png"):
            _b64 = d.get(_attr)
            if not _b64:
                continue
            try:
                setattr(rd, _attr, base64.b64decode(_b64))
            except Exception:
                pass
        # 捕捉器配置: 老 .pfz 没有 -> 保持 __init__ 里的 {} (读老文件行为不变)
        try:
            _cc = d.get("capture_cfg")
            if isinstance(_cc, dict) and _cc:
                rd.capture = dict(_cc)
        except Exception:
            pass
        return rd

    def save(self, path: str) -> bool:
        p = _checked_file_path(path)
        if not p:
            return False
        try:
            from pathlib import Path
            Path(p).write_text(
                json.dumps(self.to_dict(), ensure_ascii=False), encoding=_afd('fuz8ldM='))
            return True
        except Exception:
            return False

    @classmethod
    def load(cls, path: str) -> Optional[_afd('Wf35/IrziQ==')]:
        p = _checked_file_path(path)
        if not p:
            return None
        try:
            from pathlib import Path
            d = json.loads(Path(p).read_text(encoding=_afd('fuz8ldM=')))
            return cls.from_dict(d)
        except Exception:
            return None





class MapLocalizer:
    










    def __init__(self, map_gray, search_radius: int = 240, origin=(0.0, 0.0)):



        self.map_orig = map_gray
        self.map_gray = _blur_for_match(map_gray)
        self.search_radius = int(search_radius)
        try:
            self.origin = (float(origin[0]), float(origin[1]))
        except Exception:
            self.origin = (0.0, 0.0)

    def locate(self, frame_bgr, predict_x: float, predict_y: float,
               theta: Optional[float] = None, angle_range_deg: float = 8.0,
               step_deg: float = 2.0, min_margin: float = 0.0):
        













        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return None
        gray = _blur_for_match(gray)
        base = 0.0 if theta is None else float(theta)
        rng = math.radians(max(0.0, float(angle_range_deg)))
        stp = math.radians(max(0.5, float(step_deg)))
        lx = float(predict_x) - self.origin[0]
        ly = float(predict_y) - self.origin[1]



        map_s = _downscale(self.map_gray, 2)
        frame_s = _downscale(gray, 2)
        if map_s is None or frame_s is None or map_s.size < 400 or frame_s.size < 400:
            map_s, frame_s = self.map_gray, gray
            sc = 1
        else:
            sc = 2
        cands = []
        a = base - rng
        while a <= base + rng + 1e-9:
            D = derotate(frame_s, a)
            mr = locate_in_map(map_s, D, lx / sc, ly / sc,
                               search_radius=self.search_radius // sc,
                               min_margin=min_margin)
            if mr is not None:
                cands.append((mr.score, mr.dx * sc, mr.dy * sc, a))
            a += stp
        if not cands:
            return None
        best = max(cands, key=lambda c: c[0])
        if best[0] <= 0.25:
            return None

        near = [c for c in cands if c[0] >= best[0] - 0.05]
        if near:
            pick = min(near, key=lambda c: abs(wrap_angle(c[3] - base)))
            if pick[0] > 0.25:
                best = pick
        if sc == 2:
            refined = locate_in_map(self.map_gray, derotate(gray, best[3]),
                                    best[1], best[2],
                                    search_radius=max(6, self.search_radius // 4))
            if refined is not None and refined.ok:
                best = (refined.score, refined.dx, refined.dy, best[3])
        ox, oy = self.origin
        return (best[1] + ox, best[2] + oy, best[3], best[0])

    def locate_exact(self, frame_bgr, predict_x: float, predict_y: float,
                     theta: Optional[float] = None,
                     search_radius: Optional[int] = None,
                     min_margin: float = 0.0):
        






        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return None
        gray = _blur_for_match(gray)
        if search_radius is None:
            search_radius = self.search_radius
        D = derotate(gray, 0.0 if theta is None else float(theta))
        mr = locate_in_map(self.map_gray, D,
                           float(predict_x) - self.origin[0],
                           float(predict_y) - self.origin[1],
                           search_radius=max(8, int(search_radius)),
                           min_margin=min_margin)
        if mr is None or not mr.ok:
            return None
        ox, oy = self.origin
        return (mr.dx + ox, mr.dy + oy,
                0.0 if theta is None else float(theta), mr.score)

    def locate_wide(self, frame_bgr, predict_x: float, predict_y: float,
                    theta: Optional[float] = None,
                    angle_range_deg: float = 8.0, step_deg: float = 2.0,
                    wide_below: float = 0.30, min_margin: float = 0.0):
        









        hit = self.locate(frame_bgr, predict_x, predict_y, theta=theta,
                          angle_range_deg=angle_range_deg, step_deg=step_deg,
                          min_margin=min_margin)
        if hit is not None and hit[3] >= wide_below:
            return hit
        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return hit
        try:
            gray = to_gray_bgr(frame_bgr)
            if gray is None:
                return hit



            map_s = _downscale(self.map_gray, 2)
            frame_s = _downscale(_blur_for_match(gray), 2)
            if map_s is None or frame_s is None or map_s.size < 400 or frame_s.size < 400:
                return hit
            lx = (float(predict_x) - self.origin[0]) / 2.0
            ly = (float(predict_y) - self.origin[1]) / 2.0
            best = None
            a = 0.0
            while a < 2.0 * math.pi - 1e-9:
                D = derotate(frame_s, a)
                mr = locate_in_map(map_s, D, lx, ly,
                                   search_radius=max(24, self.search_radius // 2))
                if mr is not None and (best is None or mr.score > best[0]):
                    best = (mr.score, a, mr.dx, mr.dy)
                a += math.radians(15.0)
            if best is None or best[0] <= 0.18:
                return hit

            refined = self.locate(frame_bgr, predict_x, predict_y,
                                  theta=best[1], angle_range_deg=9.0,
                                  step_deg=1.5, min_margin=min_margin)
            if refined is not None and refined[3] >= best[0]:
                return refined

            wx = best[2] * 2.0 + self.origin[0]
            wy = best[3] * 2.0 + self.origin[1]
            return (wx, wy, best[1], best[0])
        except Exception:
            return hit

    def initial_locate(self, frame_bgr, coarse_step_deg: float = 15.0):
        







        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return None
        mh, mw = self.map_gray.shape



        try:
            if _HAS_CV:
                map_lp = cv2.GaussianBlur(self.map_orig, (0, 0), 2.0)
                gray_lp = cv2.GaussianBlur(gray, (0, 0), 2.0)
            else:
                map_lp, gray_lp = self.map_gray, gray
        except Exception:
            map_lp, gray_lp = self.map_gray, gray

        factor = 2
        if max(mw, mh) > 1800:
            factor = 4
        map_s = _downscale(map_lp, factor)
        frame_s = _downscale(gray_lp, factor)
        if map_s is None or frame_s is None:
            return None
        mh_s, mw_s = map_s.shape
        cx, cy = mw_s / 2.0, mh_s / 2.0
        step = math.radians(max(5.0, float(coarse_step_deg)))
        cands = []
        a = 0.0
        while a < 2.0 * math.pi - 1e-9:
            D = derotate(frame_s, a)
            mr = locate_in_map(map_s, D, cx, cy,
                               search_radius=int(max(mw_s, mh_s)))
            if mr is not None and mr.score > 0.20:
                cands.append((mr.score, mr.dx, mr.dy, a))
            a += step
        if not cands:
            return None
        cands.sort(key=lambda c: -c[0])




        picked = []
        min_sep = 0.5 * min(mw_s, mh_s)
        for c in cands:
            if all(math.hypot(c[1] - p[1], c[2] - p[2]) >= min_sep
                   for p in picked):
                picked.append(c)
            if len(picked) >= 3:
                break
        refined = []
        for c in picked:
            px_, py_ = c[1] * factor + self.origin[0], c[2] * factor + self.origin[1]
            hit = self.locate(frame_bgr, px_, py_, theta=c[3],
                              angle_range_deg=float(coarse_step_deg),
                              step_deg=3.0)
            if hit is not None:
                hit2 = self.locate(frame_bgr, hit[0], hit[1], theta=hit[2],
                                   angle_range_deg=3.0, step_deg=1.0)
                refined.append(hit2 if hit2 is not None else hit)
            else:
                refined.append((px_, py_, c[3], c[0]))
        refined.sort(key=lambda r: -r[3])
        best = refined[0]
        if best[3] < 0.30:
            return None
        if len(refined) > 1 and refined[1][3] > best[3] - 0.02:
            return None
        return best





def _x4fbd(map_gray, frame_bgr, mx: float, my: float):
    










    if map_gray is None or frame_bgr is None or _x8b76 is False:
        return None
    try:
        g = to_gray_bgr(frame_bgr)
        if g is None:
            return None
        g = _blur_for_match(g)
        fh, fw = g.shape[:2]
        mh, mw = map_gray.shape[:2]
        x0 = int(round(mx)) - fw // 2
        y0 = int(round(my)) - fh // 2
        if x0 < 0 or y0 < 0 or x0 + fw > mw or y0 + fh > mh:
            return None
        crop = map_gray[y0: y0 + fh, x0: x0 + fw]
        return _xc397(crop, g, 0.0, 0.0)
    except Exception:
        return None








ANCHOR_THETA_GAIN = 0.25




ANCHOR_THETA_GAIN_FAST = 0.45
ANCHOR_THETA_FAST = math.radians(3.5)

ANCHOR_THETA_DEADBAND = math.radians(0.75)

# 锚定把角色位姿**拉向地图**的力度 (0~1)。>ANCHOR_SNAP_FAST_PX 的修正一次拉满,
# 更小的修正按 ANCHOR_SNAP_SMALL 打折 —— 打折是为了不被锚定自身的亚像素抖动
# 牵着走。但"走过一遍又绕回来"那种重访里, 这一点点打折会拖上好几帧才收敛, 而
# 这几帧的内容是**按没对齐的位姿平均进地图**的: 现场看到的就是重访区里那一片
# "模糊的错位感" (用户原话: 先朝一个方向录, 再从别的方向绕回来, 拼接的地方糊)。
ANCHOR_SNAP_SMALL = 0.5
ANCHOR_SNAP_FAST_PX = 3.0


def _xccba(tracker, hx: float, hy: float, min_move: float) -> bool:
    









    vel = getattr(tracker, _afd('ff32547qiQ=='), None)
    if not vel:
        return False
    vmag = math.hypot(vel[0], vel[1])
    if vmag < 1.5:
        return False
    cx = hx - tracker.world_x
    cy = hy - tracker.world_y
    cmag = math.hypot(cx, cy)
    if cmag < min_move:
        return False
    dot = (cx * vel[0] + cy * vel[1]) / (cmag * vmag + 1e-9)
    return dot < -0.35


def _xb716(dth: float, base: float, tracker=None) -> float:
    







    ema = float(getattr(tracker, _afd('VPn024PomnYyvyZqjdHU'), 0.0) or 0.0) \
        if tracker is not None else 0.0
    if abs(ema) >= math.radians(1.5):
        return ANCHOR_THETA_GAIN_FAST
    return ANCHOR_THETA_GAIN_FAST if abs(dth) >= ANCHOR_THETA_FAST else base


def anchor_relocalize(tracker, stitcher, frame_bgr, fw: int, fh: int,
                      static_verify: bool = False, allow_wide: bool = True,
                      frame_no: int = 0):
    


















    try:
        tr = tracker
        snap = stitcher.snapshot_window(tr.world_x, tr.world_y,
                                        radius=int(min(fw, fh) * 0.9))
        if snap is None:
            return None
        gray_w, wox, woy = snap
        loc = MapLocalizer(gray_w, search_radius=int(min(fw, fh) * 0.5),
                           origin=(wox, woy))





        prior_a = float(getattr(tr, _afd('VOjo0YT1t0g='), 0.0) or 0.0)
        pri_deg = abs(math.degrees(prior_a))
        ang_rng = max(8.0, pri_deg * 1.5 + 6.0)
        pred_th = wrap_angle(tr.world_theta + prior_a)
        ang_full = 6.0 if static_verify else ang_rng




        mm = 0.06 if static_verify else 0.05




        hit = loc.locate_exact(frame_bgr, tr.world_x, tr.world_y,
                               theta=pred_th,
                               search_radius=max(28, int(min(fw, fh) * 0.15)),
                               min_margin=mm)
        if hit is None or hit[3] < 0.42:
            hit = loc.locate(frame_bgr, tr.world_x, tr.world_y, theta=pred_th,
                             angle_range_deg=ang_full, step_deg=2.0,
                             min_margin=mm)






        if hit is None or hit[3] < 0.42:
            if allow_wide or pri_deg > 5.0 or frame_no % 2 == 0:
                w = loc.locate_wide(frame_bgr, tr.world_x, tr.world_y,
                                    theta=pred_th,
                                    angle_range_deg=ang_full,
                                    step_deg=2.0,
                                    wide_below=0.42,
                                    min_margin=mm)




                if w is not None and (hit is None or w[3] >= hit[3] + 0.05):
                    hit = w
        if hit is None:
            return None
        hx, hy, hth, hsc = hit


        tr.last_anchor_score = float(hsc)
        hth_raw = hth
        if math.hypot(hx - tr.world_x, hy - tr.world_y) > min(fw, fh) * 0.5:
            return None
        if hsc < 0.35:
            return None








        hth_profile = False
        try:
            prof = _x4fbd(loc.map_gray, frame_bgr,
                                         hx - wox, hy - woy)
            if prof is not None and prof[1] >= 0.45:
                hth = prof[0]
                hth_profile = True
        except Exception:
            pass
        hth_refined = False
        if not hth_profile:
            try:
                gray_f = to_gray_bgr(frame_bgr)
                if gray_f is not None:
                    gray_f = _blur_for_match(gray_f)
                    mh_w, mw_w = loc.map_gray.shape[:2]
                    ccx, ccy = mw_w / 2.0, mh_w / 2.0
                    best = (hsc, hth, hx, hy)
                    a = hth - math.radians(1.5)
                    while a <= hth + math.radians(1.5) + 1e-9:
                        D = derotate(gray_f, a)
                        templ_a, _tx, _ty = _xbb41(D, 0.5)
                        mask_a = _x5813(gray_f.shape[1],
                                                     gray_f.shape[0], templ_a)
                        sc_hit = _x6561(
                            loc.map_gray, templ_a,
                            best[2] - wox - ccx, best[3] - woy - ccy, 4.0,
                            mask=mask_a)
                        if sc_hit is not None:
                            sc = sc_hit[2]
                            ax_ = sc_hit[0] + ccx + wox
                            ay_ = sc_hit[1] + ccy + woy
                            if sc > best[0]:
                                best = (sc, a, ax_, ay_)
                        a += math.radians(0.75)
                    hth = best[1]
                    hx, hy = best[2], best[3]
                    hsc = max(hsc, best[0])
                    tr.last_anchor_score = float(hsc)
                    hth_refined = True
            except Exception:
                pass
        dxw = tr.world_x - hx
        dyw = tr.world_y - hy


        ref_trusted = hth_refined or hth_profile
        dth = wrap_angle(tr.world_theta - hth) if ref_trusted \
            else wrap_angle(tr.world_theta - hth_raw)
        tr.last_anchor_dth = float(dth)

        tr._anchor_dth_ema = (0.65 * float(getattr(tr, _afd('VPn024PomnYyvyZqjdHU'), 0.0) or 0.0)
                              + 0.35 * float(dth))




        if abs(dth) > math.radians(25.0) \
                and math.hypot(dxw, dyw) > min(fw, fh) * 0.12:
            return None
        if static_verify:









            if math.hypot(dxw, dyw) < 3.0 and abs(dth) < math.radians(0.3):
                return (0.0, 0.0)
            gain = 1.0 if hsc >= 0.42 else 0.3
            bx, by = tr.world_x, tr.world_y
            tr.world_x += (hx - tr.world_x) * gain
            tr.world_y += (hy - tr.world_y) * gain
            if ANCHOR_THETA_DEADBAND < abs(dth) < math.radians(8):
                tr.world_theta = wrap_angle(
                    tr.world_theta - dth * _xb716(dth, ANCHOR_THETA_GAIN, tr))
            return (tr.world_x - bx, tr.world_y - by)
        if hsc >= 0.42:
            dxy_abs = math.hypot(dxw, dyw)
            if dxy_abs > min(fw, fh) * 0.3:
                return None





            if pri_deg > 10.0 and dxy_abs > min(fw, fh) * 0.25:
                return None



            if dxy_abs > min(fw, fh) * 0.15 and hsc < 0.50:
                return None


            if _xccba(tr, hx, hy, max(12.0, min(fw, fh) * 0.09)):
                return None







            bx, by = tr.world_x, tr.world_y
            snap = 1.0 if dxy_abs > ANCHOR_SNAP_FAST_PX else ANCHOR_SNAP_SMALL
            tr.world_x += (hx - tr.world_x) * snap
            tr.world_y += (hy - tr.world_y) * snap












            adth = abs(dth)
            frozen_pos = dxy_abs < 1.5
            if frozen_pos and not hth_profile and adth > math.radians(2.0):
                pass
            elif ANCHOR_THETA_DEADBAND < adth < math.radians(25.0):
                if hth_profile:
                    tr.world_theta = wrap_angle(tr.world_theta - dth)
                else:
                    tr.world_theta = wrap_angle(
                        tr.world_theta
                        - dth * _xb716(dth, ANCHOR_THETA_GAIN, tr))
            return (tr.world_x - bx, tr.world_y - by)

        if math.hypot(dxw, dyw) < 1.0 and abs(dth) < math.radians(0.3):
            return (0.0, 0.0)
        if math.hypot(dxw, dyw) > min(fw, fh) * 0.3:
            return None
        bx, by = tr.world_x, tr.world_y
        tr.world_x += (hx - tr.world_x) * 0.3
        tr.world_y += (hy - tr.world_y) * 0.3
        if abs(dth) < math.radians(8):
            tr.world_theta = wrap_angle(
                tr.world_theta - dth * _xb716(dth, 0.3, tr))
        return (tr.world_x - bx, tr.world_y - by)
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════
# 自备大地图路线 —— 「路线设置」的第二种路线来源
#
# 与录制拼接是**两条并列的路**: 录制拼接靠小地图逐帧定位把地图"走"出来;
# 这条完全不走录制 —— 用户自己截一张游戏大地图 (M 图), 在上面标目标点 /
# 手画障碍 / **沿路涂一笔认出路面**, 再让 A* 规划, 最后存进同一个
# .pfz 容器 (靠 RecData.src_kind 分流, 老文件不受影响)。
#
# 为什么放 core 而不是 Qt 编辑窗口里 (与 MarkCapture 同一个理由):
# 规划错了在现场只表现为"这条线看着怪" —— 是颜色选错了、障碍没画、还是
# 搜索本身有问题, 光看界面分不出来。放在这里就能完全离线地用 numpy 自检。
# ══════════════════════════════════════════════════════════════════════════


# 位置匹配的比例阶梯: "自备图 1px 对应多少个实时像素" (就是 align_cfg 的 scale)。
#
# 两头都必须有 —— 而且**大的一头才是常见情况**: 用户拿游戏里按 M 打开的大地图
# 截图当自备图时, 那张图比角落的小地图**更缩略**, 也就是"实时像素/地图像素"远
# 大于 1, 需要把实时帧**缩小**去配它。早期只往"缩小自备图"一个方向找, 这类最
# 常见的输入永远匹配不上 —— 而它并不报错, 只是给一个 0.0x 的分数和一堆垃圾
# 坐标, 从界面上看就是"标了个莫名其妙的位置"。
DEFAULT_LOCATE_SCALES = (0.25, 0.35, 0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0, 5.5, 8.0)

# 粗搜时自备图的工作边长上限。匹配代价随地图边长平方涨, 2400px 的图配 11 档
# 比例会把一次点击拖成几十秒; 粗搜在缩小图上做, 找到候选之后再回全分辨率精修。
LOCATE_WORK_MAX = 900

# 定位精修: 粗搜为了快会把大图压到 LOCATE_WORK_MAX 上做 (ef 倍), 于是"一个
# 像素"在原始图里其实是 ef 个 —— 大图 (2000px 的 M 图) 的定位粒度就白白粗了
# ef 倍。这两档在**原始分辨率**上于冠军位置附近再搜一次, 并对相关峰做 2D
# 抛物线拟合取亚像素: 定位精度从"图素级"变成"亚像素级", 这正是后期实时
# 寻路最吃的一点 (回放发车的目标点差几个像素, 现场就是"停歪了")。
LOCATE_REFINE_FULL = True
LOCATE_SUBPIXEL = True

# 模板(缩小后的实时帧)允许的最小边长。再小就退化成噪声相关, 分数不可信。
LOCATE_MIN_TEMPLATE = 24

# **允许模板越界**时, 至少要有多大一块落在地图里, 这个位置才算数。
#
# 0.45 = "小地图至少得有一半落在大地图上"。这条线是这样定出来的:
#   * 越界匹配用的是**更少的像素**, 分数天生更容易碰巧偏高。实测 (900x700 合成
#     地图, 真比例 2.5) 一个只压到 **36%** 的错角落拿到 **0.988**, 而满重叠的
#     真位置只有 0.814 —— 门槛放到 0.35 根本挡不住它, 还会把整条盲搜带偏。
#   * 门槛太高又会让"走到地图边上"彻底没法定位。0.45 是两边都还能接受的位置:
#     实测 74%x74% 的角落 (0.54) 与 56% 的边缘 (0.56) 都还能正确定位。
# 调大 = 更保守 (贴边时更难定位), 调小 = 更容易在边缘瞎认。
LOCATE_MIN_OVERLAP = 0.45

# 越界匹配要**打折**, 否则两项没法放在一起比。
#
# 归一化相关是"在多少个像素上算出来的"这件事本身影响可信度: 只压到三成的位置
# 用的是三分之一的像素, 分数天生更容易碰巧偏高。实测 (900x700 合成地图, 真比例
# 2.5): **36% 重叠的错位置拿到 0.988, 而满重叠的真位置只有 0.814** —— 不打折就
# 是错位置夺冠, 而且分数看着还挺漂亮。
#
# 线性折扣 = "少看了多少就少信多少": 满重叠不罚, 三成重叠罚 0.23。
# 调大 = 更信"完整落在图内"的匹配 (贴边时更难被选中), 调小 = 更愿意认贴边的结果。
LOCATE_OVERLAP_PENALTY = 0.35

# 低通通道要求的最小模板边长 (见 locate_map_multiscale 里的说明)。
LOCATE_LP_MIN_TEMPLATE = 72

# A* 的栅格边长上限。纯 Python 的开放集在 4M 个格子上是分钟级, 而我们只需要
# 一条"走向大概正确"的折线 (后面还有拉直与重采样), 640 足够。
PLAN_GRID_MAX = 640


def crop_bgr(bgr, x, y, w, h):
    """按矩形裁剪 (越界夹回图内)。裁空了返回 None。"""
    try:
        if bgr is None or _x8b76 is False:
            return None
        H, W = bgr.shape[:2]
        x0 = max(0, min(int(x), W - 1))
        y0 = max(0, min(int(y), H - 1))
        x1 = max(x0 + 1, min(int(x) + int(w), W))
        y1 = max(y0 + 1, min(int(y) + int(h), H))
        out = bgr[y0:y1, x0:x1]
        if out.size == 0:
            return None
        return out.copy()
    except Exception:
        return None


def sample_color_bgr(bgr, x: int, y: int, radius: int = 3):
    """取一个点的「大概颜色」 —— 小邻域中位数, 不是单像素。

    单像素取色在现场几乎必错: 地图上到处是描边、噪点、光影渐变, 手一抖点到
    一条边, 就得到一个与目标毫无关系的颜色, 于是整张图的判定全错, 而用户从
    界面上完全看不出是哪一步坏的。中位数对孤立噪点免疫。
    """
    try:
        if bgr is None or _x8b76 is False:
            return None
        H, W = bgr.shape[:2]
        r = max(0, int(radius))
        x0 = max(0, int(x) - r)
        x1 = min(W, int(x) + r + 1)
        y0 = max(0, int(y) - r)
        y1 = min(H, int(y) + r + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        patch = bgr[y0:y1, x0:x1].reshape(-1, 3)
        med = np.median(patch, axis=0)
        return [int(v) for v in med]
    except Exception:
        return None


PROFILE_STRIP_ROWS = 512


def _x_lab(bgr_arr):
    """BGR -> float32 Lab。用 Lab 而不是 BGR: 用户说的「大概颜色」是**看起来
    像**, 而 BGR 的欧氏距离并不对应视觉差异 (暗部同样几十点的差, 肉眼差别
    远大于亮部)。"""
    try:
        if _HAS_CV:
            return cv2.cvtColor(bgr_arr, cv2.COLOR_BGR2LAB).astype(np.float32)
    except Exception:
        pass
    try:
        return bgr_arr.astype(np.float32)
    except Exception:
        return None


def _x_clean_mask(out, min_area: int, close_gap: int):
    """补细缝 + 去掉面积过小的碎块。

    没有这一步, 颜色分析的结果会是「路上撒了一层胡椒面」: 与路面相近的噪点、
    抗锯齿边、UI 残影都被判成路。路在图上是一整片连通的东西, 这个先验必须用。
    """
    try:
        if out is None:
            return None
        if int(close_gap) > 0 and _HAS_CV:
            g = max(1, int(close_gap))
            k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,
                                          (g * 2 + 1, g * 2 + 1))
            out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, k)
        if int(min_area) > 0 and _HAS_CV:
            n, lab, stats, _cen = cv2.connectedComponentsWithStats(
                (out > 127).astype(np.uint8), 8)
            keep = np.zeros_like(out)
            for i in range(1, n):
                if int(stats[i, cv2.CC_STAT_AREA]) >= int(min_area):
                    keep[lab == i] = 255
            out = keep
        return out
    except Exception:
        return out


def _x_local_dir(lab, idx: int, px: float, py: float, radius: float):
    """某块路面在 (px,py) 附近的**走向** (PCA 主轴); 样本太少返回 None。"""
    try:
        h, w = lab.shape
        r = int(max(4.0, float(radius)))
        x0 = max(0, int(px) - r)
        x1 = min(w, int(px) + r + 1)
        y0 = max(0, int(py) - r)
        y1 = min(h, int(py) + r + 1)
        sub = (lab[y0:y1, x0:x1] == idx)
        ys, xs = np.nonzero(sub)
        if len(xs) < 8:
            return None
        pts = np.stack([xs + x0, ys + y0], 1).astype(np.float32)
        pts -= pts.mean(axis=0)
        cov = (pts.T @ pts) / float(len(pts))
        val, vec = np.linalg.eigh(cov)
        if float(val[-1]) < 1e-3:
            return None
        d = vec[:, -1]
        nrm = float(np.hypot(d[0], d[1]))
        if nrm < 1e-6:
            return None
        return (float(d[0] / nrm), float(d[1] / nrm))
    except Exception:
        return None


def _x_bridge_road(mask, max_gap: int, min_area: int = 120,
                   max_pts: int = 420, thick: int = 9, max_links: int = 2,
                   max_comps: int = 30, align_cos: float = 0.72):
    """把被图标/文字**截断**的同一条路接起来。

    为什么形态学闭运算不够: 闭运算能补的缝不超过结构元素大小, 而地名标签能有
    三四十像素宽 —— 那种缺口闭运算够不着, 而它恰恰是最常见的「路被截断」来源。

    但「距离够近就连」是**不够的**, 而且会把图搞乱:
        地图上跟路面颜色相近的碎块 (文字、图标、杂点) 到处都是, 只按距离连,
        这些碎块会被两两连成一张网 —— 现场那张「道路乱标」就是这么来的: 绿线
        密密麻麻爬满整张图, 真正该连的那两段反而淹在里面。
    所以必须再加一道**走向一致**的门:
        接缝的方向要同时贴合**两端各自的走向**。真正被截断的路, 缺口两侧的
        走向本来就是接着的; 而散落的碎块方向随机, 过不了这道门。
    另外每块路面最多接两处 (一条路的两个断口), 也得限制参与连接的块数。
    """
    try:
        if mask is None or _HAS_CV is False or int(max_gap) <= 0:
            return mask
        m = (mask > 127).astype(np.uint8)
        n, lab, stats, _cen = cv2.connectedComponentsWithStats(m, 8)
        # **只让够大的路面片段参与接缝**。跟路面颜色相近的文字、图标、杂点
        # 到处都是, 它们尺寸远小于真正的路段; 不按尺寸卡一道, 光靠"距离近"
        # 就能把它们两两连成一张网 (现场那张"道路乱标"的绿网就是这么来的)。
        areas = [int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, n)]
        max_area = max(areas) if areas else 0
        gate = max(int(min_area), int(0.10 * max_area))
        items = []
        for i in range(1, n):
            if int(stats[i, cv2.CC_STAT_AREA]) < gate:
                continue
            # 用**边界**像素而不是全体像素: 接缝只可能出现在边界上, 而边界的
            # 点数比面积小一两个数量级 —— 这样即使抽样也还留着端头和拐角。
            # 早期直接对全体像素做等距抽样, 恰好漏掉路段最右边那一列, 于是
            # "最近的接触点"变成了斜对角, 方向判据把真正该接的缝全否掉了。
            sub = (lab == i).astype(np.uint8)
            try:
                er = cv2.erode(sub, np.ones((3, 3), np.uint8))
                edge = (sub > 0) & (er == 0)
                ys, xs = np.nonzero(edge)
            except Exception:
                ys, xs = np.nonzero(lab == i)
            if len(xs) < 8:
                ys, xs = np.nonzero(lab == i)
            pts = np.stack([xs, ys], 1).astype(np.float32)
            if len(pts) > int(max_pts):
                idx = np.linspace(0, len(pts) - 1,
                                  int(max_pts)).astype(np.int64)
                pts = pts[idx]
            items.append((i, pts))
        if len(items) < 2:
            return mask
        # 只处理最大的若干块: 碎块越多, 连出蜘蛛网的机会越多。
        items.sort(key=lambda it: -len(it[1]))
        items = items[:int(max_comps)]
        rng = float(max_gap)
        rng2 = rng * rng
        dir_r = max(8.0, rng * 0.6)
        cand = []
        for i in range(len(items)):
            li, ai = items[i]
            for j in range(i + 1, len(items)):
                lj, bj = items[j]
                if (ai[:, 0].min() > bj[:, 0].max() + rng
                        or bj[:, 0].min() > ai[:, 0].max() + rng
                        or ai[:, 1].min() > bj[:, 1].max() + rng
                        or bj[:, 1].min() > ai[:, 1].max() + rng):
                    continue
                d2 = ((ai[:, None, :] - bj[None, :, :]) ** 2).sum(-1)
                flat = d2.ravel()
                # **不能只看最近的那一对**: 两条粗路段各自的采样点在第 40 行
                # 上下都有, 最近的一对很可能是"左上角配右下角"的斜对, 接缝
                # 方向就斜了, 反而被判成不同向。取最近的若干对逐个试, 挑第一
                # 对方向说得通的 —— 真正接着的两段路里, 总有一对是正对着的。
                kk = min(8, flat.size)
                order = np.argsort(flat)[:kk]
                picked = None
                for _k in order:
                    _ii, _jj = divmod(int(_k), bj.shape[0])
                    _d2 = float(flat[_k])
                    if _d2 > rng2 or _d2 < 4.0:
                        continue
                    picked = (_ii, _jj, _d2)
                    break
                if picked is None:
                    continue
                ii, jj, dist = picked
                p1 = (float(ai[ii, 0]), float(ai[ii, 1]))
                p2 = (float(bj[jj, 0]), float(bj[jj, 1]))
                # 延伸方向用"**质心 -> 接触点**"来判, 而不是在接触点周围取一块
                # 做 PCA —— 后者在粗路段的端头上量到的是路的**宽度**方向
                # (正方形窗口里 44 宽 > 36 长), 于是真正该接的缝全被判成不同向。
                # 质心->接触点恰好就是"这块路面朝哪边延伸", 又便宜又稳。
                bl = (p2[0] - p1[0], p2[1] - p1[1])
                blen = math.hypot(bl[0], bl[1])
                if blen < 1e-6:
                    continue
                bu = (bl[0] / blen, bl[1] / blen)
                ci = ai.mean(axis=0)
                cj = bj.mean(axis=0)
                d1 = (p1[0] - float(ci[0]), p1[1] - float(ci[1]))
                d2v = (p2[0] - float(cj[0]), p2[1] - float(cj[1]))
                n1 = math.hypot(d1[0], d1[1])
                n2 = math.hypot(d2v[0], d2v[1])
                if n1 < 4.0 or n2 < 4.0:
                    continue
                d1 = (d1[0] / n1, d1[1] / n1)
                d2v = (d2v[0] / n2, d2v[1] / n2)
                # 走向是双向的, 取 |cos|; 两端都要顺着延伸方向才算"同一条路
                # 被截断"。
                if (abs(bu[0] * d1[0] + bu[1] * d1[1]) < align_cos
                        or abs(bu[0] * d2v[0] + bu[1] * d2v[1]) < align_cos):
                    continue
                cand.append((blen, i, j, p1, p2))
        if not cand:
            return mask
        # 贪心: 从最短的接缝开始, 每块最多接 max_links 处。
        cand.sort(key=lambda c: c[0])
        used = {}
        out = mask.copy()
        for _d, i, j, p1, p2 in cand:
            if used.get(i, 0) >= int(max_links) or used.get(j, 0) >= int(max_links):
                continue
            used[i] = used.get(i, 0) + 1
            used[j] = used.get(j, 0) + 1
            cv2.line(out, (int(p1[0]), int(p1[1])),
                     (int(p2[0]), int(p2[1])), 255, int(thick))
        return out
    except Exception:
        return mask


def road_mask_from_colors(bgr, color_a, color_b=None, tol: int = 28,
                          min_area: int = 64, close_gap: int = 1):
    """两个颜色定出一条「明暗轴」, 离这条轴够近的像素都算路面 (0/255 掩膜)。

    为什么是**两个**颜色而不是一个:
        同一条路在图上有的地方亮、有的地方暗 (光影、地块过渡、UI 叠加), 用
        单个颜色 + 容差, 要么只认到半条路 (容差小), 要么把周围地面一起吃掉
        (容差大)。两个颜色正好点出这条路的亮端和暗端 —— 判据是「到这两点连成
        的**线段**的距离「, 于是明暗两头都在轴上, 中间那些过渡色自然也落在轴
        附近, 一条路才能被完整、连片地认出来。

    只用两个颜色点是刻意的: 让用户「描一段样本」再学颜色, 现场已经被判定为
    太乱 (认错时还得回头猜是样本涂歪了还是容差不对)。点两下所见即所得。
    """
    try:
        if bgr is None or color_a is None or _x8b76 is False:
            return None
        a = np.clip(np.array([[color_a]], np.float32), 0, 255).astype(np.uint8)
        lab_a = _x_lab(a).reshape(3).astype(np.float32)
        if color_b is not None:
            b = np.clip(np.array([[color_b]], np.float32), 0, 255).astype(np.uint8)
            lab_b = _x_lab(b).reshape(3).astype(np.float32)
        else:
            lab_b = lab_a
        ab = lab_b - lab_a
        denom = float((ab * ab).sum())
        H, W = bgr.shape[:2]
        out = np.zeros((H, W), np.uint8)
        t2 = float(max(1, int(tol))) ** 2
        step = int(PROFILE_STRIP_ROWS)
        for y0 in range(0, H, step):
            y1 = min(H, y0 + step)
            lab = _x_lab(bgr[y0:y1])
            if lab is None:
                return None
            ap = lab - lab_a
            if denom > 1e-6:
                t = (ap[:, :, 0] * ab[0] + ap[:, :, 1] * ab[1]
                     + ap[:, :, 2] * ab[2]) / denom
                t = np.clip(t, 0.0, 1.0)
                dx = ap[:, :, 0] - t * ab[0]
                dy = ap[:, :, 1] - t * ab[1]
                dz = ap[:, :, 2] - t * ab[2]
            else:
                dx, dy, dz = ap[:, :, 0], ap[:, :, 1], ap[:, :, 2]
            d2 = dx * dx + dy * dy + dz * dz
            out[y0:y1] = np.where(d2 <= t2, 255, 0).astype(np.uint8)
        # **把被图标/文字截断的路接起来**。地图上的道路经常被地名、图标、UI
        # 盖住一截, 颜色分析在这种地方必然断掉; 断了的路在规划里就等于"没有
        # 路", 于是路线直接从缺口上拉一条直线过去 —— 用户看到的正是这个。
        # 形态学闭运算按结构元素大小补缝, 而且**不会把路加粗** (先胀后蚀),
        # 所以比人工调容差靠谱得多。
        try:
            h0, w0 = out.shape[:2]
            span = min(h0, w0)
            auto_gap = max(int(close_gap),
                           min(6, max(2, int(0.012 * span))))
            # 接缝的最大长度也收紧: 放得太宽, 相隔很远的两条路也会被连起来。
            bridge_gap = int(min(56, max(20, 0.06 * span)))
        except Exception:
            auto_gap = int(close_gap)
            bridge_gap = 28
        out = _x_clean_mask(out, min_area, auto_gap)
        span_area = int(h0) * int(w0)
        out = _x_bridge_road(out, bridge_gap,
                             min_area=max(150, int(span_area * 0.001)))
        return out
    except Exception:
        return None


# ── 涂抹取路: 从用户涂的一笔里"量"出这条路长什么样 ──────────────────────────
# 数字都在这里, 现场要调就调这几个 (距离单位与 road_mask_from_colors 的 tol 相同, 都是 Lab)。
# 笔迹的"芯": 到笔迹边缘 ≥ 这个比例 × 最大半宽。**0.85 = 只取最中间那一条线**。
# 为什么这么窄: 用户是照着路的中线涂的, 越靠中间越可信; 而笔刷一旦比路宽 (现场
# 常有), 连笔迹边缘一起统计就把地面算成了"路色" —— 认出来的是笔刷盖住的那一片,
# 不是路 (实测: 笔宽 80 / 路宽 12 时, 0.45 会把整条涂抹带连同两边地面全标上,
# 0.85 只标出那 12px 宽的路)。
SCRIBBLE_CORE_RATIO = 0.85
# 芯太小时逐档放宽 (细笔/短笔的芯可能只有几个像素, 那点样本定不出颜色)。
SCRIBBLE_CORE_LADDER = (0.85, 0.65, 0.45)
SCRIBBLE_MIN_CORE = 24         # 芯像素少于这个数就放宽一档, 全部不放宽时用整笔
SCRIBBLE_MAX_SAMPLES = 4000    # 统计用的抽样上限 (大图上笔迹可能几万像素)
SCRIBBLE_AXIS_MIN = 8.0        # 两团色离得比这近 -> 本来就是一种颜色
SCRIBBLE_FLOOD_RATIO = 12.0    # 范围外认出的面积 > 范围内的这个倍数 -> 第二团是地形
SCRIBBLE_MIN_CLUSTER = 0.22    # 次色团占比小于这个 -> 当成杂色, 只认主色团
SCRIBBLE_KEEP_PCT = 70.0       # 第二轮拟合: 只留到轴距离在这个百分位以内的芯像素
SCRIBBLE_TOL_PCT = 97.0        # 容差 = 主色团像素到"明暗轴"距离的这个百分位
SCRIBBLE_TOL_GAIN = 1.5
SCRIBBLE_TOL_MIN = 10.0
SCRIBBLE_TOL_MAX = 48.0
SCRIBBLE_CORRIDOR_MAX = 12.0   # 涂抹范围最多外扩多少 px (笔刷越粗外扩越小)


def _x_seg_dist(pts, lab_a, lab_b):
    """一组 Lab 点到线段 a-b 的距离 (与 road_mask_from_colors 同一个判据)。"""
    ap = pts - lab_a[None, :]
    ab = lab_b - lab_a
    denom = float((ab * ab).sum())
    if denom > 1e-6:
        t = np.clip((ap @ ab) / denom, 0.0, 1.0)[:, None]
        d = ap - t * ab[None, :]
    else:
        d = ap
    return np.sqrt((d * d).sum(axis=1))


def _x_corridor(scribble, brush_half: float = 0.0, extra: int = 0):
    """笔迹 + 一圈余量 = **允许被标成道路的范围** (0/255)。

    为什么必须有这道闸, 而不是「认完之后只留和笔迹连通的块」:
        和笔迹连通根本挡不住**与路面同色的大片地面** —— 那一整片本来就和笔迹
        连在一起 (用户: 「随便涂抹一下就变成这样了」, 整张 M 图全绿)。连通性只能
        滤掉零散的杂块, 挡不住成片的地形。
    所以范围直接钉死在用户涂过的地方: 涂多长标多长, 想标更长的路就多涂几段。
    余量只给一点点 (笔迹半宽的 1/2, 最多 12px): 路面通常比笔刷宽一点, 留一点
    余量让路的边缘也能进来; 再宽就变成「软件替我扩范围」了。
    """
    try:
        seed = (np.asarray(scribble) > 127).astype(np.uint8)
        if not bool(seed.any()):
            return seed * 255
        m = int(extra) if int(extra) > 0 else int(round(min(
            SCRIBBLE_CORRIDOR_MAX, max(3.0, 0.5 * max(0.0, float(brush_half))))))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (m * 2 + 1, m * 2 + 1))
        return (cv2.dilate(seed, k) > 0).astype(np.uint8) * 255
    except Exception:
        return (np.asarray(scribble) > 127).astype(np.uint8) * 255


def road_mask_from_scribble(bgr, scribble, min_area: int = 64,
                            close_gap: int = 1, core_ratio: float = None,
                            tol: int = 0, corridor_px: int = 0):
    """用户沿路涂的一笔 -> 整张图的道路掩膜 (0/255)。没有任何一块量出来就返回 None。

    用户只做一件事: **顺着路涂一段**。这条路的颜色、亮暗跨度、判据容差全部由
    这一笔自己量出来 —— 不用点颜色, 也不用拖容差滑块。

    为什么这样可以不要「点两个颜色」: 当初要两个颜色, 是因为同一条路明暗不一,
    一个颜色要么只认半条、要么把周围全吃进来。而**一笔涂过去, 亮端和暗端本来
    就都落在笔迹里** —— 颜色样本是用户自己顺手带上的, 犯不着再让他点两下。

    量法 (每一步都对着一种「认错」的现场):

      1. **只取笔迹的芯**。用户是照着路的中线涂的, 所以只信**最中间那一条**
         (到笔迹边缘 ≥ 0.85 × 最大半宽)。整笔一起统计的话, 笔刷一旦比路宽,
         「路色」里就混进了地面色 —— 认出来的会是笔刷盖住的那一整片, 而不是路。
         芯太细/太短 (样本不够定颜色) 时逐档放宽, 最后退回整笔。
      2. **芯像素聚成两团** (k-means)。路常常一头亮一头暗, 两团正好就是这条路
         的明暗两端; 之后的判据仍是「到这两点连线的距离」, 与点两个颜色时是
         **同一条公式、同一份实现** (直接调 road_mask_from_colors)。
         两团离得太近 = 本来就是一个颜色; 次色团占比太小 (杂色) = 只认主色团。
         跨度很大时不敢直接下结论 (「明暗不均的路」和「笔刷同时压到路 + 地面」
         在颜色空间里长得一模一样), 用 3b 那条铺开面积的判据再定。
      3. **容差自己量**: 芯像素到主色的距离取 97 百分位, 再放宽一点。它正是
         「这一笔里最不像主色的部分有多离谱」, 比让用户调滑块靠谱 —— 调滑块时
         用户根本不知道多少才对, 只能来回试。
      4. **范围闸**: 认出来的东西再和涂抹范围求交 (见 _x_corridor) ——
         **涂多长标多长**。颜色相近的大片地形是这道闸挡住的, 不是靠「与笔迹
         连通」(那片地面本来就与笔迹连在一起)。被图标/文字截断的缺口仍由
         road_mask_from_colors 里的接缝那一步补上。
    """
    try:
        if bgr is None or scribble is None:
            return None
        if _x8b76 is False or _HAS_CV is False:
            return None
        # **必须是 0/255**: 下面的连通块判定按 >127 取前景, 0/1 的掩膜在那里
        # 一块都取不到 (而且 distanceTransform 看不出区别, 于是只在最后一步
        # 静默变成"没涂过")。
        m = np.where(np.asarray(scribble) > 127, 255, 0).astype(np.uint8)
        if m.ndim != 2 or tuple(m.shape[:2]) != tuple(bgr.shape[:2]):
            return None
        if int((m > 0).sum()) < 12:
            return None
        # ---- 1) 笔迹的芯 ----
        core = m
        dmax = 0.0
        try:
            dt = cv2.distanceTransform(m, cv2.DIST_L2, 3)
            dmax = float(dt.max())
            if dmax > 1.5:
                ladder = ((float(core_ratio),) if core_ratio is not None
                          else SCRIBBLE_CORE_LADDER)
                for ratio in ladder:
                    if float(ratio) <= 0.0:
                        break
                    c = (dt >= max(1.0, float(ratio) * dmax)).astype(np.uint8)
                    if int(c.sum()) >= int(SCRIBBLE_MIN_CORE):
                        core = c
                        break
        except Exception:
            core = m
        # 涂抹范围 (允许被标成道路的地方) —— 与"芯"用的是同一个 distanceTransform
        corridor = _x_corridor(m, float(dmax), extra=int(corridor_px))
        ys, xs = np.nonzero(core > 0)
        if xs.size < 4:
            return None
        if xs.size > int(SCRIBBLE_MAX_SAMPLES):
            idx = np.linspace(0, int(xs.size) - 1,
                              int(SCRIBBLE_MAX_SAMPLES)).astype(np.int64)
            ys, xs = ys[idx], xs[idx]
        # 注意喂给 _x_lab 的必须是 uint8: cv2 对 float32 输入按 0~1 解释, 传浮点
        # 会得到一堆错颜色 (而它不会报错, 只会认不出路)。
        lab = _x_lab(np.ascontiguousarray(bgr[ys, xs].reshape(-1, 1, 3)))
        if lab is None:
            return None
        lab = lab.reshape(-1, 3).astype(np.float32)
        # ---- 2) 两团色 = 这条路的明暗两端 ----
        def _cluster(samples):
            """一组 Lab 样本 -> (轴两端, 主色团的样本, 两团离多远的标志)。

            两团离得近 = 本来就是一个颜色, 用单色就够; 次色团占比太小 = 杂色,
            也只认主色团。
            """
            try:
                crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
                        12, 0.5)
                _c, labels, centers = cv2.kmeans(samples, 2, None, crit, 3,
                                                 cv2.KMEANS_PP_CENTERS)
                centers = np.asarray(centers, np.float32).reshape(2, 3)
                labels = labels.reshape(-1)
                cnt = np.bincount(labels.astype(np.int64), minlength=2)
                dom = int(np.argmax(cnt))
                other = 1 - dom
                sep = float(np.linalg.norm(centers[dom] - centers[other]))
                frac = float(cnt[other]) / float(max(1, int(cnt.sum())))
                sub = samples[labels == dom]
                if sub.shape[0] < 4:
                    sub = samples
                if sep >= SCRIBBLE_AXIS_MIN and frac >= SCRIBBLE_MIN_CLUSTER:
                    return centers[dom], centers[other], sub, True
                return centers[dom], centers[dom], sub, False
            except Exception:
                col = samples.mean(axis=0)
                return col, col, samples, False

        c_a, c_b, ref, two_tone = _cluster(lab)
        # **第二轮**: 一笔涂过去难免压到一点路外 (路面比笔刷窄、拐角处切内角),
        # 那几个像素到"路色"的距离天然更远。拿它们一起定量, 容差会被抬到把周围
        # 地面也吃进来。所以先把明显更远的芯像素剔掉, 用剩下的重定一次。
        try:
            # 注意这里量的是**到整条轴**的距离 (不是到主色): 明暗两端都在这条轴
            # 上, 用主色去筛会把暗的那一端整个筛掉 —— 而它正是这条路的一部分。
            d0 = _x_seg_dist(lab, c_a, c_b)
            keep = d0 <= max(SCRIBBLE_TOL_MIN,
                             float(np.percentile(d0, SCRIBBLE_KEEP_PCT)))
            if 6 <= int(keep.sum()) < int(lab.shape[0]):
                c_a, c_b, ref, two_tone = _cluster(lab[keep])
        except Exception:
            pass
        # ---- 3) 容差: 主色团自己有多散 ----
        # 量的是**到主色的距离**, 不是到整条轴的距离: 路沿着轴变亮变暗不算散,
        # 垂直于轴散开 (路面反光、抗锯齿边) 才算。
        if int(tol) > 0:
            t = float(tol)
        else:
            d = _x_seg_dist(ref, c_a, c_a)
            t = float(np.percentile(d, SCRIBBLE_TOL_PCT)) * SCRIBBLE_TOL_GAIN + 4.0
            t = max(SCRIBBLE_TOL_MIN, min(SCRIBBLE_TOL_MAX, t))

        def _lab_to_bgr(col):
            """Lab(u8 标度) -> BGR。与 _x_lab 用同一套 cv2 标度, 来回不跑偏。"""
            arr = np.clip(np.asarray(col, np.float32), 0.0, 255.0)
            arr = arr.reshape(1, 1, 3).astype(np.uint8)
            try:
                return cv2.cvtColor(arr, cv2.COLOR_LAB2BGR).reshape(3).astype(np.float32)
            except Exception:
                return np.asarray(col, np.float32).reshape(3)

        c_a_bgr = _lab_to_bgr(c_a)
        c_b_bgr = _lab_to_bgr(c_b)
        out = (road_mask_from_colors(bgr, c_a_bgr, c_b_bgr, tol=int(round(t)),
                                     min_area=int(min_area),
                                     close_gap=int(close_gap))
               if two_tone else
               road_mask_from_colors(bgr, c_a_bgr, None, tol=int(round(t)),
                                     min_area=int(min_area),
                                     close_gap=int(close_gap)))
        if out is None:
            return None
        # ---- 3b) "整片地形"检测: 两团色跨度很大时, 先怀疑第二团其实是周围地形 ----
        # 「一条明暗不均的路」和「笔刷同时压到路 + 地面」在颜色空间里长得一模一样
        # (都是两团)。区别在**铺开的面积**: 路的暗端是细细一条, 而地面会铺满整张
        # 图。判据就用范围之外认出来多少: 第二团若是地面, 这一下会在涂抹范围外
        # 认出一大片 (现场那张图: 整个浅绿地形全被标上)。
        if two_tone:
            _inside = int(((out > 127) & (corridor > 127)).sum())
            _outside = int(((out > 127) & (corridor <= 127)).sum())
            if _outside > SCRIBBLE_FLOOD_RATIO * max(1, _inside):
                out = road_mask_from_colors(bgr, c_a_bgr, None,
                                            tol=int(round(t)),
                                            min_area=int(min_area),
                                            close_gap=int(close_gap))
                if out is None:
                    return None
        # ---- 4) 范围闸: 只在涂抹范围内 ----
        # 注意是"整张图认完再求交", 不是"裁一小块再认": 接缝修补 (_x_bridge_road)
        # 要看全图的路网才知道该接哪两段, 裁小了它就不接了 (被图标截断的路会断在
        # 那里, 规划只能绕)。
        out = cv2.bitwise_and(out, corridor)
        if int((out > 127).sum()) < 16:
            return None
        return out
    except Exception:
        return None


def road_cost_map(road_mask, road_cost: float = 0.25,
                  off_cost: float = 2.5, falloff_px: float = 0.0,
                  edge_cost: float = 1.0):
    """道路掩膜 -> A* 的通行代价倍率 (一个「谷底在道路中线」的势场)。

    三个要点, 缺一个都得不到想要的效果:

    1. **离开道路要真的贵** (off_cost)。
       早期用「路上 0.4 / 路外 1.0」 —— 比值只有 2.5, 只要绕路超过 2.5 倍, 规划
       就会心安理得地从野地里拉一条直线。现场看到的就是「路线只是在道路附近,
       根本没在路上「。现在路外是 2.5, 路上是 0.25 (10 倍差), 绕远 10 倍以内
       都宁愿沿路走 —— 这才是「完全在道路上」。
       off_cost 也**不能无限大**: 检测点本身可能落在路外一点, 或者路面有一小
       段没认出来, 惩罚过重会让规划为了回到路上而绕出离谱的大圈。10 倍是个
       既有强制力、又不会失控的量级。

    2. **按到路的距离平滑过渡** (falloff_px), 而不是硬台阶。
       路面被图标/文字盖住的那一小段根本没被认出来, 硬台阶会让那里变得和
       荒地一样贵, 于是从缺口上拉直线穿过去 —— 明明两边都是路却「连不起来」。
       距离场让缺口两侧的路面互相「吸引」, 路线会沿着走廊走过去。

    3. **路内还要再分一层: 越靠边越贵, 越靠中线越便宜** (edge_cost)。
       这一条是「角色本来就在路里」时才暴露出来的: 路内代价完全一样的话, 所有
       走在路里的路线**一样便宜**, A* 自然挑几何最短的那条 —— 结果就是贴着
       路的内侧边缘走、拐弯处切内角, 看起来「跟着路边走」而不是走在路中间。
       做法是用**到路边缘的距离**做势场: 边缘 1.0, 往中间指数级降到 0.25,
       谷底正好落在道路中线上 (也就是路的中轴)。这样「贴着边走」在代价上真的
       更贵, 而不是靠事后平滑去掰。
    """
    try:
        if road_mask is None or _x8b76 is False:
            return None
        m = (np.asarray(road_mask) > 127).astype(np.uint8)
        rc = float(max(0.05, min(1.0, road_cost)))
        oc = float(max(rc * 1.05, off_cost))
        ec = float(max(rc, min(oc, edge_cost)))
        h, w = m.shape[:2]
        fo = float(falloff_px) if float(falloff_px) > 0 else \
            max(10.0, 0.020 * float(min(h, w)))
        if _HAS_CV is False:
            cost = np.full(m.shape, oc, np.float32)
            cost[m > 0] = rc
            return cost
        # 路内: 到路边缘的距离 -> 势场 (边缘贵、中线便宜)
        d_in = cv2.distanceTransform(m, cv2.DIST_L2, 3)
        ref = 0.0
        try:
            vals = d_in[m > 0]
            if vals.size:
                if vals.size > 200000:
                    vals = vals[:: max(1, vals.size // 200000)]
                ref = float(np.percentile(vals, 75.0))
        except Exception:
            ref = 0.0
        ref = max(2.0, ref)
        if ec > rc:
            on_road = rc + (ec - rc) * np.exp(-d_in / ref)
        else:
            on_road = np.full(m.shape, rc, np.float32)
        # 路外: 从边缘代价平滑升到荒地代价
        d_out = cv2.distanceTransform((1 - m).astype(np.uint8),
                                      cv2.DIST_L2, 3)
        wgt = np.exp(-(d_out / fo) ** 2)
        return (oc - (oc - on_road.astype(np.float32)) * wgt).astype(np.float32)
    except Exception:
        return None


def build_passable_mask(block_mask=None, free_mask=None, shape_hint=None):
    """地形掩膜 (uint8, 255 = 可走): 默认全可走, 手绘障碍物压成不可走。

    障碍**只来自用户手画**。上一版试过「涂样本 -> 学颜色 -> 自动认墙」, 现场
    判定效率太低: 地图上墙的配色千变万化, 认错时用户还得回头猜是样本涂歪了
    还是容差不对; 而手画一笔就是一笔, 所见即所得, 没有「认没认出来」这回事。

    free_mask (「强制可走」) 最后覆盖, 是用户对软件说「这里我知道能走」的唯一
    出口 —— 手画的障碍物涂过头时, 不用擦掉重画, 补一笔就行。
    """
    try:
        if _x8b76 is False:
            return None
        base = None
        for cand in (block_mask, free_mask):
            if cand is not None and getattr(cand, "shape", None) is not None:
                base = cand
                break
        if base is None:
            if shape_hint is None:
                return None
            base = np.zeros(tuple(shape_hint)[:2], np.uint8)
        mask = np.full(base.shape[:2], 255, np.uint8)
        if block_mask is not None and block_mask.shape == mask.shape:
            mask = np.where(block_mask > 127, 0, mask).astype(np.uint8)
        if free_mask is not None and free_mask.shape == mask.shape:
            mask = np.where(free_mask > 127, 255, mask).astype(np.uint8)
        return mask
    except Exception:
        return None


def mask_passable_ratio(mask) -> float:
    try:
        if mask is None or _x8b76 is False:
            return 0.0
        return float((mask > 127).sum()) / float(max(1, mask.size))
    except Exception:
        return 0.0


def inflate_blockers(mask, radius: int):
    """把障碍「胀」开一点, 让路线留出余量。

    贴着墙走出来的路线在实机上就是一路蹭墙; 而 A* 本身只认「格子能不能走」,
    没有宽度概念。等于把可通行区域腐蚀掉一圈, 相当于给角色一个半径。
    """
    try:
        if mask is None or int(radius) <= 0 or _HAS_CV is False:
            return mask
        r = max(1, int(radius))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r * 2 + 1, r * 2 + 1))
        out = cv2.erode(mask, k)
        if int((out > 127).sum()) < 16:
            return mask
        return out
    except Exception:
        return mask


def _x_nearest_open(open_mask, cx: int, cy: int, max_r: int = 40):
    """起点/终点落在障碍上时, 就近找一个能走的格子。

    用户在图上点的检测点十有八九压在墙线或描边上 (那正是他要贴着去的地方),
    直接判「不可达」会让人以为算法坏了。就近吸附是符合直觉的: 落点周围最近的
    那块空地就是他想指的位置。
    """
    try:
        h, w = open_mask.shape
        if 0 <= cy < h and 0 <= cx < w and open_mask[cy, cx]:
            return cx, cy
        best = None
        for r in range(1, int(max_r) + 1):
            y0, y1 = max(0, cy - r), min(h, cy + r + 1)
            x0, x1 = max(0, cx - r), min(w, cx + r + 1)
            sub = open_mask[y0:y1, x0:x1]
            if not sub.any():
                continue
            ys, xs = np.nonzero(sub)
            d = (ys + y0 - cy) ** 2 + (xs + x0 - cx) ** 2
            i = int(np.argmin(d))
            best = (int(xs[i] + x0), int(ys[i] + y0))
            break
        return best
    except Exception:
        return None


def _x_grid(mask, max_side: int):
    """掩膜 -> (bool 栅格, 降采样倍数)。"""
    h, w = mask.shape
    f = 1
    while (max(h, w) // f) > int(max_side) and f < 64:
        f += 1
    if f > 1:
        if _HAS_CV:
            small = cv2.resize(mask, (max(1, w // f), max(1, h // f)),
                               interpolation=cv2.INTER_AREA)
        else:
            small = mask[::f, ::f]
    else:
        small = mask
    return (small > 127), f


def _x_seg_cost(cell_cost, a, b, max_samples: int = 256) -> float:
    """直线段 a->b 在代价图上的近似代价 (逐点采样累加)。

    采样而不是精确积分: 代价图上的「便宜区域」是一大片连通的路面, 采样几十个
    点足够判断「这条直线是不是大部分走在路上」, 而精确积分会让拉直这一步变成
    整条规划里最慢的一环。
    """
    if cell_cost is None:
        return 0.0
    try:
        ax, ay = float(a[0]), float(a[1])
        bx, by = float(b[0]), float(b[1])
        d = math.hypot(bx - ax, by - ay)
        n = max(1, min(int(max_samples), int(d)))
        h, w = cell_cost.shape
        tot = 0.0
        px, py = ax, ay
        for k in range(1, n + 1):
            t = k / float(n)
            x = ax + (bx - ax) * t
            y = ay + (by - ay) * t
            xi, yi = int(round(x)), int(round(y))
            c = (float(cell_cost[yi, xi])
                 if (0 <= yi < h and 0 <= xi < w) else 1.0)
            tot += math.hypot(x - px, y - py) * c
            px, py = x, y
        return tot
    except Exception:
        return 0.0


def _x_keep_ok(keep_mask, a, b) -> bool:
    """抄近路时是否允许: 两端都在「优先区域」(道路)里时, 整段也必须在里面。"""
    try:
        if keep_mask is None:
            return True
        ax, ay = int(round(a[0])), int(round(a[1]))
        bx, by = int(round(b[0])), int(round(b[1]))
        h, w = keep_mask.shape
        if not (0 <= ay < h and 0 <= ax < w and 0 <= by < h and 0 <= bx < w):
            return True
        if not (keep_mask[ay, ax] and keep_mask[by, bx]):
            return True
        return _x_line_free(keep_mask, a, b)
    except Exception:
        return True


def _x_astar_grid(open_mask, start, goal, allow_diag: bool = True,
                  cell_cost=None):
    """栅格 A*: 返回格子坐标路径 (含起终点), 无解返回 None。

    八邻域, 且**禁止贴角穿越** —— 两个正交邻居都是障碍时不允许走对角线。
    少了这条, 路线会在每个墙角「斜着切过去」, 在只看格子连通性的搜索里完全
    合法, 但在实机上就是从墙角里穿过去。
    """
    import heapq
    h, w = open_mask.shape
    sx, sy = int(start[0]), int(start[1])
    gx, gy = int(goal[0]), int(goal[1])
    if not (0 <= sx < w and 0 <= sy < h and 0 <= gx < w and 0 <= gy < h):
        return None
    INF = float("inf")
    gscore = np.full((h, w), INF, np.float64)
    parent = np.full((h, w), -1, np.int64)
    gscore[sy, sx] = 0.0
    SQ2 = math.sqrt(2.0)

    # 启发式必须**按最小通行代价缩放**才可采纳: 道路格子的代价小于 1, 几何
    # 距离就不再是代价下界, 直接用会把最优解高估掉 (A* 于是给出绕路的路线,
    # 而"优先走道路"恰好就废了)。
    h_scale = 1.0
    if cell_cost is not None:
        try:
            h_scale = float(np.clip(cell_cost.min(), 0.05, 1.0))
        except Exception:
            h_scale = 1.0

    def hcost(x, y):
        dx = abs(x - gx)
        dy = abs(y - gy)
        if allow_diag:
            return ((dx + dy) + (SQ2 - 2.0) * min(dx, dy)) * h_scale
        return float(dx + dy) * h_scale

    start_i = sy * w + sx
    goal_i = gy * w + gx
    open_heap = [(hcost(sx, sy), 0.0, start_i)]
    closed = np.zeros((h, w), np.uint8)
    found = False
    while open_heap:
        _f, g, idx = heapq.heappop(open_heap)
        y, x = divmod(idx, w)
        if closed[y, x]:
            continue
        closed[y, x] = 1
        if idx == goal_i:
            found = True
            break
        if g > gscore[y, x]:
            continue
        for dx, dy, c in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                          (1, 1, SQ2), (1, -1, SQ2), (-1, 1, SQ2), (-1, -1, SQ2)):
            if (dx or dy) and abs(dx) + abs(dy) == 2 and not allow_diag:
                continue
            nx, ny = x + dx, y + dy
            if nx < 0 or ny < 0 or nx >= w or ny >= h:
                continue
            if not open_mask[ny, nx] or closed[ny, nx]:
                continue
            # 贴角门: 斜走时两个正交邻居必须都能走
            if dx and dy and not (open_mask[y, nx] and open_mask[ny, x]):
                continue
            ng = g + c * (float(cell_cost[ny, nx])
                          if cell_cost is not None else 1.0)
            if ng < gscore[ny, nx] - 1e-9:
                gscore[ny, nx] = ng
                parent[ny, nx] = idx
                heapq.heappush(open_heap, (ng + hcost(nx, ny), ng, ny * w + nx))
    if not found:
        return None
    path = []
    cur = goal_i
    guard = 0
    while cur >= 0 and guard < h * w + 4:
        cy, cx = divmod(int(cur), w)
        path.append((cx, cy))
        if cur == start_i:
            break
        cur = int(parent[cy, cx])
        guard += 1
    path.reverse()
    return path


def _x_line_free(open_mask, a, b, step: float = 1.0):
    """两格之间的直线是否整段可走 (拉直用)。"""
    try:
        ax, ay = float(a[0]), float(a[1])
        bx, by = float(b[0]), float(b[1])
        dist = math.hypot(bx - ax, by - ay)
        n = max(1, int(dist / max(0.25, step)))
        h, w = open_mask.shape
        for i in range(n + 1):
            t = i / float(n)
            x = int(round(ax + (bx - ax) * t))
            y = int(round(ay + (by - ay) * t))
            if x < 0 or y < 0 or x >= w or y >= h:
                return False
            if not open_mask[y, x]:
                return False
        return True
    except Exception:
        return False


def _x_pull(open_mask, pts, max_iter: int = 4000, keep_mask=None,
            cell_cost=None):
    """把 A* 的阶梯路径拉成尽量少的折线 (string pulling)。

    A* 的结果天然是贴着障碍的锯齿; 直接拿去当路线, 实机走起来就是一路小幅
    左右摇摆。这里在**可通行区域内部**反复抄近路, 把锯齿拉直, 而且拉直后
    的每一段都验证过整段可走 —— 不是在画布上画条直线了事。

    **拉直必须看代价**, 否则它会把「优先走道路」整个抹掉:
        A* 好不容易规划出一条沿路走的折线 (几何更长但代价更低), 而拉直是
        几何驱动的 —— 它只看「这条直线通不通」, 于是毫不犹豫地把沿路的折线
        一刀切成穿野地的直线, 代价反而升高。现场表现为「标了道路但路线根本
        不走路「 —— 而问题出在拉直, 不在代价图, 光看规划结果是查不出来的。
        所以这里要求: 抄近路的代价不得超过它替换掉的那段原路代价。
    """
    if not pts or len(pts) < 3:
        return list(pts or [])
    cum = [0.0] * len(pts)
    if cell_cost is not None:
        for k in range(1, len(pts)):
            ax, ay = pts[k - 1]
            bx, by = pts[k]
            step = math.hypot(bx - ax, by - ay)
            c = 1.0
            try:
                c = float(cell_cost[int(by), int(bx)])
            except Exception:
                c = 1.0
            cum[k] = cum[k - 1] + step * c
    out = [pts[0]]
    i = 0
    guard = 0
    n = len(pts)
    while i < n - 1 and guard < int(max_iter):
        guard += 1
        j = n - 1
        picked = i + 1
        while j > i + 1:
            if _x_line_free(open_mask, pts[i], pts[j]) \
                    and _x_keep_ok(keep_mask, pts[i], pts[j]) \
                    and (cell_cost is None
                         or _x_seg_cost(cell_cost, pts[i], pts[j])
                         <= (cum[j] - cum[i]) * 1.02 + 1e-6):
                picked = j
                break
            j -= 1
        out.append(pts[picked])
        i = picked
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def _x_dp(pts, eps: float):
    """Douglas-Peucker 折线简化 (自己实现, 不依赖 cv2 版本差异)。"""
    if not pts or len(pts) < 3 or eps <= 0:
        return list(pts or [])
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        ax, ay = pts[i]
        bx, by = pts[j]
        dx, dy = bx - ax, by - ay
        seg = math.hypot(dx, dy)
        far, fd = -1, -1.0
        for k in range(i + 1, j):
            px, py = pts[k]
            if seg < 1e-9:
                d = math.hypot(px - ax, py - ay)
            else:
                d = abs(dy * px - dx * py + bx * ay - by * ax) / seg
            if d > fd:
                far, fd = k, d
        if fd > float(eps) and far > 0:
            keep[far] = True
            stack.append((i, far))
            stack.append((far, j))
    return [p for p, k in zip(pts, keep) if k]


def resample_route(pts, step: float = 6.0):
    """按弧长等距重采样。回放侧要的是等距点列, 不是长短不一的折线顶点。"""
    try:
        if not pts:
            return []
        if len(pts) < 2:
            return [list(pts[0])]
        step = max(0.5, float(step))
        out = [list(pts[0])]
        acc = 0.0
        for i in range(1, len(pts)):
            ax, ay = pts[i - 1]
            bx, by = pts[i]
            seg = math.hypot(bx - ax, by - ay)
            if seg < 1e-9:
                continue
            t = 0.0
            while acc + (seg - t) >= step:
                t += step - acc
                acc = 0.0
                out.append([ax + (bx - ax) * (t / seg), ay + (by - ay) * (t / seg)])
            acc += seg - t
        if out[-1] != list(pts[-1]):
            out.append(list(pts[-1]))
        return out
    except Exception:
        return [list(p) for p in pts]


def route_length(pts) -> float:
    try:
        return float(sum(math.hypot(pts[i][0] - pts[i - 1][0],
                                    pts[i][1] - pts[i - 1][1])
                         for i in range(1, len(pts))))
    except Exception:
        return 0.0


def plan_route_astar(passable, start, goal, allow_diag: bool = True,
                     clearance: int = 0, grid_max: int = PLAN_GRID_MAX,
                     simplify_eps: float = 2.0, out_step: float = 6.0,
                     cost=None, prefer_mask=None):
    """在可通行掩膜上从 start 规划到 goal, 返回原图坐标的折线 (失败 None)。

    返回值是**三段的合成**, 而且每段都有它存在的理由:
      A* 原路 -> 拉直 (消锯齿, 但要验证整段可走) -> 简化 -> 等距重采样。
    直接返回 A* 的原始格子路径会得到一条毛毛虫; 只做简化不做拉直, 路线仍
    然贴着墙拐来拐去。

    cost / prefer_mask 是「优先走道路」的落点:
      * cost: 每像素的通行代价倍率 (道路 < 1, 其它 = 1)。**是偏好而不是
        禁止** —— 用户标出来的道路只是「大致这段路」, 认漏一段就绕远路甚至
        无解, 那是不可接受的; 认成低代价则最坏也只是没走近道;
      * prefer_mask: 拉直 (抄近路) 时的约束 —— 两端都落在路上时, 抄近路也
        必须整段都在路上。
    """
    try:
        if passable is None or _x8b76 is False:
            return None
        m = passable
        if int(clearance) > 0:
            m = inflate_blockers(m, int(clearance))
        open_mask, f = _x_grid(m, int(grid_max))
        h, w = open_mask.shape
        if not open_mask.any():
            return None
        cell_cost = None
        try:
            if cost is not None and getattr(cost, "shape", None)[:2] == m.shape:
                cc = np.asarray(cost, np.float32)
                if f > 1 and _HAS_CV:
                    cc = cv2.resize(cc, (open_mask.shape[1], open_mask.shape[0]),
                                    interpolation=cv2.INTER_AREA)
                elif f > 1:
                    cc = cc[::f, ::f]
                if cc.shape == open_mask.shape:
                    cell_cost = np.clip(cc, 0.05, 64.0)
        except Exception:
            cell_cost = None
        keep = None
        try:
            if prefer_mask is not None and getattr(prefer_mask, "shape", None) == m.shape:
                keep, _ = _x_grid(prefer_mask, int(grid_max))
        except Exception:
            keep = None

        def to_grid(p):
            return (int(round(float(p[0]) / f)), int(round(float(p[1]) / f)))

        s = _x_nearest_open(open_mask, *to_grid(start))
        t = _x_nearest_open(open_mask, *to_grid(goal))
        if s is None or t is None:
            return None
        raw = _x_astar_grid(open_mask, s, t, allow_diag=allow_diag,
                            cell_cost=cell_cost)
        if not raw:
            return None
        pulled = _x_pull(open_mask, raw, keep_mask=keep, cell_cost=cell_cost)
        simp = _x_dp(pulled, max(0.0, float(simplify_eps)))
        full = [[(px + 0.5) * f, (py + 0.5) * f] for (px, py) in simp]
        # 首尾用用户真正点的坐标: 吸附到最近可走格子只是"找不到路时的兜底",
        # 不该把终点悄悄挪走几像素 —— 停车点是用户点的那个位置。
        try:
            full[0] = [float(start[0]), float(start[1])]
            full[-1] = [float(goal[0]), float(goal[1])]
        except Exception:
            pass
        if len(full) < 2:
            # 起终点被吸附到了同一格里 (用户在同一块空地上点了起点和终点)。
            # 返回一条"零长路线"比返回 None 更糟: 调用方会当成规划成功。
            return None
        if float(out_step) > 0:
            dense = resample_route(full, float(out_step))
            if len(dense) >= 2:
                return dense
        return full
    except Exception:
        return None


def _subpixel_peak(scores, bx: int, by: int):
    """相关峰的亚像素位置 (2D 抛物线拟合)。

    matchTemplate 只给整数像素, 但峰值**周围那几个值**本身就带着亚像素信息:
    对峰顶在 x / y 两个方向各拟合一条抛物线, 顶点就是真峰。
    不拟合的话定位精度就是一个图素; 拟合之后实测能到 0.1~0.2 图素。
    """
    try:
        h, w = scores.shape[:2]
        bx = int(bx)
        by = int(by)
        if bx <= 0 or by <= 0 or bx >= w - 1 or by >= h - 1:
            return float(bx), float(by)
        c = float(scores[by, bx])
        dx = 0.0
        dy = 0.0
        lv = float(scores[by, bx - 1])
        rv = float(scores[by, bx + 1])
        den = lv - 2.0 * c + rv
        if abs(den) > 1e-9:
            dx = 0.5 * (lv - rv) / den
            if abs(dx) > 1.0:
                dx = 0.0
        uv = float(scores[by - 1, bx])
        dv = float(scores[by + 1, bx])
        den2 = uv - 2.0 * c + dv
        if abs(den2) > 1e-9:
            dy = 0.5 * (uv - dv) / den2
            if abs(dy) > 1.0:
                dy = 0.0
        return float(bx) + dx, float(by) + dy
    except Exception:
        return float(bx), float(by)


def match_ncc_masked(mat, tpl, mask):
    """带掩膜的零均值归一化相关 (模板侧掩膜)。**模板必须完整落在图内**。

    与 cv2.matchTemplate(TM_CCOEFF_NORMED) 同一件事, 但允许把模板上的某些像素
    排除在外 —— 中心那枚角色图标就是这样一块 (见 icon_hole_mask)。OpenCV 的
    掩膜只对 TM_SQDIFF / TM_CCORR_NORMED 有意义, 而后者**不做去均值**, 拿它
    当「像不像」用会被亮度差整片带偏, 所以自己算。

    为什么分子分母都必须只在掩膜内求和: 只在分子里挖洞、分母照旧, 等于把被挖
    掉那块的能量算进归一化 —— 实测那样做会把真位置的分数从 0.83 压到 0.29
    (挖掉的恰是方差最大的一块)。掩膜不是矩形, boxFilter 顶不上, 于是三项窗口
    和全部用 matchTemplate(TM_CCORR) 求 (与 _overlap_ncc 同一套做法, 只是那边
    的「有效区」是矩形、可以查积分图)。

    返回分数图 (与 matchTemplate 同尺寸同坐标约定), 不可用时 None。
    """
    if mat is None or tpl is None or mask is None or cv2 is None or np is None:
        return None
    try:
        th, tw = tpl.shape[:2]
        h, w = mat.shape[:2]
        if th < 4 or tw < 4 or h < th or w < tw:
            return None
        m = np.ascontiguousarray(mask.astype(np.float32))
        if m.shape[:2] != (th, tw):
            return None
        n = float(m.sum())
        if n < 16.0:
            return None
        # 与 _overlap_ncc 同理: 先归一化到 ~0..1, 否则"均值远大于方差"的低通图
        # 会在 float32 上被抵消误差吃掉。
        _d = float(max(1.0, float(np.abs(mat).max()), float(np.abs(tpl).max())))
        a = np.ascontiguousarray((mat.astype(np.float32) / _d))
        t = (tpl.astype(np.float32) / _d)
        tm = np.ascontiguousarray(t * m)
        s_ti = cv2.matchTemplate(a, tm, cv2.TM_CCORR)
        s_i = cv2.matchTemplate(a, m, cv2.TM_CCORR)
        s_ii = cv2.matchTemplate(a * a, m, cv2.TM_CCORR)
        f32 = np.float32
        inv = f32(1.0 / n)
        s_t = float(tm.sum())
        s_tt = float((tm * t).sum())
        cov = s_ti - s_i * f32(s_t * inv)
        vt = f32(max(0.0, s_tt - s_t * s_t * inv))
        vi = s_ii - s_i * s_i * inv
        np.maximum(vi, 0.0, out=vi)
        # 方差太小 = 这块模板/窗口本来就没有结构, 分数是浮点噪声 (见 _overlap_ncc)
        _floor = f32(1e-6 * n)
        good = (vi > _floor) & (vt > _floor)
        den = np.sqrt(vi * vt)
        sc = cov / np.maximum(den, f32(1e-6))
        sc[~good] = -1.0
        np.nan_to_num(sc, copy=False, nan=-1.0, posinf=-1.0, neginf=-1.0)
        return sc
    except Exception:
        return None


def _overlap_ncc(map_f, tpl_f, min_overlap: float = None):
    """允许模板越界的归一化相关 —— **只比真正重叠的那一块**。

    为什么非要有它:
        cv2.matchTemplate 只在「模板完整落在图内」的位置上算分, 越界的位置**根本
        不参与**。小地图走到大地图边缘时, 真位置恰恰是「一多半在图外」, 于是真
        位置永远拿不到分, 冠军只能是某个「完整落在图内」的错位置 —— 而且分数还
        不低 (实测 0.58~0.94), 从界面上完全看不出是错的。小地图整幅在图内时
        一切正常, 所以这个毛病**只在贴边时露头**。

    做法 (全是 FFT 友好的整图操作, 与模板大小无关):
        把图四周各扩出 (模板高-1, 模板宽-1), 扩出来那圈记成「无效」, 这样图上
        每个位置都能算了; 再用三次 matchTemplate(TM_CCORR) + 三次 boxFilter
        拿到 n=Σ1、ΣI、ΣI²、ΣT、ΣT²、ΣTI (全部只落在有效区内), 自己算零均值
        归一化相关。**分母只算重叠的那部分**, 越界不再把分数拖低。

    返回 {「score」, 「ov」, 「ox」, 「oy」}; 不可用时 None。坐标约定与 matchTemplate
    一致: 结果 (px,py) 对应模板左上角 (ox+px, oy+py), 于是
        模板中心 = (ox + px + tw/2, oy + py + th/2)
    ox/oy 是负数 (前 (tw-1) 个位置是「模板挂在图左边外面」)。
    """
    if map_f is None or tpl_f is None or cv2 is None or np is None:
        return None
    try:
        th, tw = tpl_f.shape[:2]
        h, w = map_f.shape[:2]
        if th < 4 or tw < 4 or h < 4 or w < 4:
            return None
        mo = float(LOCATE_MIN_OVERLAP if min_overlap is None
                   else min_overlap)
        # 归一化到 ~0..1 再算: 后面要做 ΣI² - n·mean² 这种减法, 量级不压小的
        # 话, "均值远大于方差"的低通图会在 float32 上被抵消误差吃掉。
        _d = float(max(1.0, float(np.abs(map_f).max()),
                       float(np.abs(tpl_f).max())))
        m = (map_f / _d).astype(np.float32)
        t = (tpl_f / _d).astype(np.float32)
        ph, pw = th - 1, tw - 1
        PH, PW = h + 2 * ph, w + 2 * pw
        P = np.zeros((PH, PW), np.float32)
        P[ph:ph + h, pw:pw + w] = m
        ox, oy = -(tw - 1), -(th - 1)
        nh, nw = h + th - 1, w + tw - 1
        # ── 模板侧: 有效区就是个**矩形**, 用模板的积分图查表即可 ──────────
        # 有效区 = 窗口 ∩ 地图矩形。窗口大小固定、地图矩形固定, 交集就是一个
        # 被裁过的矩形, 所以 ΣT、ΣT² 都能 O(1) 查出来 —— 不必再各跑一次
        # matchTemplate (那两次正是本函数之前比 matchTemplate 慢十倍的主因)。
        t64 = t.astype(np.float64)
        SAT = np.zeros((th + 1, tw + 1), np.float64)
        SAT[1:, 1:] = np.cumsum(np.cumsum(t64, 0), 1)
        SAT2 = np.zeros((th + 1, tw + 1), np.float64)
        SAT2[1:, 1:] = np.cumsum(np.cumsum(t64 * t64, 0), 1)
        py = np.arange(nh)
        px = np.arange(nw)
        ty0 = np.maximum(0, ph - py)
        ty1 = np.minimum(th, ph + h - py)
        tx0 = np.maximum(0, pw - px)
        tx1 = np.minimum(tw, pw + w - px)
        n = np.outer((ty1 - ty0).astype(np.float64),
                     (tx1 - tx0).astype(np.float64))

        def _rect_sum(sat):
            """Σ_{有效区} 的模板量和。

            **先按列压成 (th+1, nw) 再把行加起来** —— 反过来直接对 (nh, nw) 做
            四次 fancy-index 的话, 光是那几次 gather 就占了整个函数三分之一还多
            (实测 900x700 / 168 模板下 37ms)。压完之后只有「行被裁到」的那些行
            需要真的取出来, 而那只有 2*(th-1) 行。
            """
            # d[i, k] = 第 i 行在 x 方向有效区间内的和
            d = sat[:, tx1] - sat[:, tx0]          # (th+1, nw), 很小
            out = np.repeat(d[th][None, :] - d[0][None, :], nh, axis=0)
            yb = np.where((ty0 > 0) | (ty1 < th))[0]
            if yb.size:
                out[yb] = d[ty1[yb]] - d[ty0[yb]]
            return out

        s_t = _rect_sum(SAT)
        s_tt = _rect_sum(SAT2)
        # ── 图侧: 窗口和 (图外是 0, 直接卷) ────────────────────────────────
        # **anchor=(0,0) 不能省**: boxFilter 默认锚在核中心, 那样输出 (y,x) 的
        # 窗口是"以 (y,x) 为中心", 与 matchTemplate 的"以 (y,x) 为左上角"整整
        # 差了半个模板。错开之后 ΣI 与 ΣT 对不上, 算出来的"相关"能到几十
        # (正常范围是 -1..1), 位置也就跟着乱。
        # 第 4 个位置是 dst, 必须显式给 None —— 直接写 (src, -1, k, anchor,
        # normalize) 会把 anchor 当成 dst, 整个调用直接抛异常。
        P64 = P.astype(np.float64)
        k = (tw, th)
        _a = (0, 0)
        s_i = cv2.boxFilter(P64, -1, k, None, _a, False)[:nh, :nw]
        s_ii = cv2.boxFilter(P64 * P64, -1, k, None, _a, False)[:nh, :nw]
        # ── 分子: 唯一真的需要相关运算的一项 ──────────────────────────────
        s_ti = cv2.matchTemplate(P, t, cv2.TM_CCORR)
        # ── 收尾一律在 float32 上就地算 ────────────────────────────────────
        # 这一步原本是 float64, 十几遍整图运算下来光内存带宽就要四十多毫秒,
        # 比真正的相关运算还贵。求和那两步 (SAT / boxFilter) 仍然用 float64
        # —— 抵消误差是在那里产生的, 到这里已经是"相减之后"的量, float32 够用。
        f32 = np.float32
        ov = n.astype(f32) * f32(1.0 / float(th * tw))
        good = (n >= 16.0) & (ov >= mo)
        nz = np.where(good, n, 1.0).astype(f32)
        inv = f32(1.0) / nz
        mt = s_t.astype(f32) * inv
        mi = s_i.astype(f32) * inv
        vt = s_tt.astype(f32) - nz * mt * mt
        vi = s_ii.astype(f32) - nz * mi * mi
        cov = s_ti.astype(f32) - nz * mt * mi
        np.maximum(vt, 0.0, out=vt)
        np.maximum(vi, 0.0, out=vi)
        den = vt * vi
        np.sqrt(den, out=den)
        # **方差太小的窗口一律判无效** —— 这是本函数最要命的一处。
        # 传送进来的图是高通过的 (大片水面/平原的带通几乎是 0), 这类窗口的
        # 分母趋近 0, 分子那点浮点噪声会被放大成任意大的"分数": 实测出现过
        # **15.83** 而该处真值只有 **0.045**, 于是"最平的那块地"成了冠军,
        # 整条搜索被带偏。老实现走 OpenCV 的 TM_CCOEFF_NORMED, 遇到 0 方差
        # 返回 0; 这里必须自己挡住。
        # 阈值取"标准差不小于满量程的 1e-3"(归一化到 0..1 之后), 也就是 8 位图
        # 上不到 0.3 个灰阶 —— 再平的地方本来也不含任何可用信息。
        _var_floor = f32(1e-6) * nz
        good &= (vt > _var_floor) & (vi > _var_floor)
        sc = cov / np.maximum(den, f32(1e-6))
        sc[~good] = -1.0
        np.nan_to_num(sc, copy=False, nan=-1.0, posinf=-1.0, neginf=-1.0)
        np.clip(ov, 0.0, 1.0, out=ov)
        return {"score": sc, "ov": ov, "ox": int(ox), "oy": int(oy)}
    except Exception:
        return None


# 图内搜索的最高分低于它 -> 怀疑这一帧挂在图外, 才去跑允许越界的那一套。
# 为什么要有这道门 (而不是一律允许越界):
#   越界会多出一大批"只压到一角"的候选。它们在重复纹理的地图上很容易碰巧拿到
#   高分 (实测 36% 重叠的错角落 0.988, 而满重叠的真位置 0.814), 把整条搜索带偏。
#   而**绝大多数时候小地图是整幅落在地图里的** —— 那种情况下图内搜索本来就是
#   对的, 根本不需要把水搅浑。所以: 图内搜索可信就用它, 不可信才放开越界。
LOCATE_EDGE_FALLBACK_SCORE = 0.62


def _fast_or_edge(mat, tpl, ref_score: float = 0.0):
    """先算「模板完整落在图内」的那一套 (老行为, 便宜)。

    只有当它**不可信**时才去跑允许越界的那一套 (贵好几倍)。不可信有两种:
      * 最高分低 —— 图内压根没找到像的地方;
      * 最高分的位置**贴着图边** —— 真位置挂在图外时, 错位量在边界处最小,
        所以「图内最优」会被顶到边上。实测四种贴边形态 (右/角/上/只多出一点)
        的图内最优全都落在边带里。
    """
    sc = cv2.matchTemplate(mat, tpl, cv2.TM_CCOEFF_NORMED)
    sc = np.nan_to_num(sc, nan=-1.0, posinf=-1.0, neginf=-1.0)
    try:
        _mn, mx, _l, loc = cv2.minMaxLoc(sc)
        bx, by = int(loc[0]), int(loc[1])
        th, tw = tpl.shape[:2]
        h, w = mat.shape[:2]
        # 「峰值离图边够不够远」= 能不能相信"真位置整幅落在图内"。
        # **老实现要求离每一条边都有一整个模板宽** (bx >= tw ...), 太严了:
        # 真位置挂在图外时, 图内最优会被顶到边上 (bx=0 / bx=w-tw), 与边界的
        # 距离本来就是 0 —— 判"贴不贴边"只需要一个小带子, 不需要一个模板宽。
        # 太严的代价很实在: 每次匹配都白跑一遍**整图 FFT** (实测快路径
        # 133ms 里有 93ms 是它, 而它一个像素的有用信息都没多给)。
        _band = max(8, min(tw, th) // 2)
        _inner = (bx >= _band and by >= _band
                  and bx + tw <= w - _band and by + th <= h - _band)
        # **峰值落在图内 = 真位置不会挂在图外, 越界那套不必跑。**
        #
        # 老实现还要求 `mx >= LOCATE_EDGE_FALLBACK_SCORE (0.62)`。那个门槛是
        # 照着**低通**那条通道定的, 而高通那条在真位置上也只给 0.10~0.41
        # (实测: 同一个真位置, hp 0.35 / lp 0.98) —— 于是**每一次高通粗扫都必然
        # 掉进"跑一遍整图 FFT"那条路**, 而它一个像素的有用信息都没多给。
        # 一次「获取角色当前位置」7451ms 里 4979ms 就是这么烧掉的。
        #
        # 为什么可以只看"峰在不在图内": 真位置挂在图外时, 图内最优一定会被
        # **顶到边上** (bx=0 / bx=w-tw), 也就是 _inner 必为假 —— 那条路一步都
        # 没少。分数那一条留着只会把"图内确实找到了, 只是这条通道分数天生低"
        # 误判成"图内没找到"。
        if _inner:
            return sc, None, 0, 0
        # **别的档已经有一个像样的分数了, 而这一档差着一大截** —— 它赢不了,
        # 就不必再花那笔"允许越界"的钱 (那是这一档里最贵的部分)。
        # 盲搜 (scales=None) 有 11 档, 不做这一条的话每一档都要跑一次越界搜索,
        # 冷启动那一下要两秒; 做了之后只有"有希望夺冠"的那几档才花这个钱。
        if float(mx) < float(ref_score) - 0.25:
            return sc, None, 0, 0
    except Exception:
        pass
    _r = _overlap_ncc(mat, tpl)
    if _r is None:
        return sc, None, 0, 0
    return _r["score"], _r["ov"], _r["ox"], _r["oy"]


def capture_shape_of(rec, fallback: str = "rect") -> str:
    """这一局该按什么形状裁帧: **以录制时存下来的为准**, 没有才用调用方给的。

    为什么不直接信"界面上现在选的那个下拉框": 大地图是按**录制时**的形状拼出来
    的 (圆拼出来是一串圆盘, 方拼出来是方块)。回放时哪怕用户只是顺手把下拉框
    切了一下, 拿新形状去裁帧就和地图对不上了 —— 而界面上完全看不出来, 只表现
    为"位置开始飘"。
    """
    try:
        cfg = dict(getattr(rec, "capture", None) or {})
        v = str(cfg.get("capture_shape") or "").strip()
        if v:
            return v
    except Exception:
        pass
    return str(fallback or "rect")


def frame_for_match(bgr, shape: str = "rect"):
    """按捕捉形状把**圆外那一圈真正切掉** —— 模板里不许有"地图上不存在"的像素。

    为什么必须有这一步 (现场原话: 「捕捉器为圆形时, 获取角色当前位置用的是整个
    捕捉框, 不是那个圆」):

    「捕捉范围 = 圆形」在界面上只是把圆外压成**透明** (见
    pathfinding_recording._x4287), 而透明只活在 QImage 的 alpha 通道里。一旦为了
    匹配把它转成 BGR, alpha 就被丢掉, 圆外那四个角**原样变回游戏画面** ——
    圆形小地图外面是 3D 场景, 地图上根本没有这东西, 可它在归一化相关里照样占着
    **约 21.5% 的权重**。后果不是"分数低一点", 而是**正确位置不再是峰值**:
    假位置的模板角上也是同一批杂色, 于是错的地方反而更"像"。

    做法是**裁到内接正方形** (边长 = 直径/√2), 而不是把圆外涂黑: 常数区域在
    归一化相关里会拉低模板方差, 让所有位置的分一起虚高, 比不处理更糟。
    代价是丢掉圆环那一圈真实地图内容 (约三成面积); 换来的是**剩下的每一个像素
    都真的是地图**。

    位置语义不变: 裁的是**对称**的, 帧心还是帧心 (调用方一律用 fw/2, fh/2 当
    匹配点, 见 player_map_from_fix)。
    """
    try:
        if bgr is None or str(shape or "").lower().startswith("r"):
            return bgr
        h, w = int(bgr.shape[0]), int(bgr.shape[1])
        side = int(min(w, h) * 0.985 / math.sqrt(2.0))
        if side < 24 or side >= min(w, h):
            return bgr
        x0 = (w - side) // 2
        y0 = (h - side) // 2
        return bgr[y0:y0 + side, x0:x0 + side]
    except Exception:
        return bgr


def rotate_frame(bgr, deg: float):
    """把一帧按 cv2 角度旋转 (**尺寸不变, 帧心不动**)。

    帧心不动是硬要求: 匹配返回的是"**模板中心**在地图上的位置", 而下游一律用
    fw/2, fh/2 当帧心 (见 player_map_from_fix)。旋转若把中心挪了, 位置会整体
    偏一个固定矢量 —— 地图上那条路线看起来完全正常, 只是角色永远走在旁边。

    用途: 拼接出来的地图会带一个固定的角度误差 (见 MapFrame.frame_rot),
    匹配前要先把画面转正。角度为 0 时原样返回, 老 .pfz 行为逐字节不变。
    """
    try:
        if bgr is None or abs(float(deg)) < 1e-6 or cv2 is None:
            return bgr
        h, w = int(bgr.shape[0]), int(bgr.shape[1])
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
        return cv2.warpAffine(bgr, M, (w, h), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REPLICATE)
    except Exception:
        return bgr


def drop_flat_scores(scores, map_work, tw: int, th: int,
                     ox: int = 0, oy: int = 0, min_std: float = 0.5):
    """把"窗口内根本没有任何起伏"的候选位置判成无效 (分数置 -1)。

    **为什么必须有这一步 —— 这是拼接大地图上最要命的一条。**

    归一化互相关要求两边都有方差; 窗口内的图完全没有起伏时**分母为 0, 这个量
    没有定义**, 而 OpenCV 在这种情况下会返回 **1.0**。拼接出来的大地图有大片
    **纯黑**(没走到的区域), 于是:

        实测一张 727x542 的拼接图 (69.9% 是纯黑), 152x153 的模板:
          22.4 万个候选位置里, **45834 个的局部方差恰好为 0** -> 分数全是 1.0000
          真正有内容的位置, 最高分只有 0.1355

    也就是说**"什么都没有的地方"以满分稳稳赢过真实位置**。用户看到的正是
    "给了一个坐标, 分数还挺高, 位置完全不对" —— 而地图上那个点在黑区里,
    根本看不出是它。

    判据用**同一个 (tw, th) 的滑动标准差**(积分图算, 一次几十微秒), 阈值取得
    很小 (默认 0.5/255) —— 只杀"真的一动不动"的窗口, 不碰低纹理但真实的地形。
    """
    try:
        if scores is None or map_work is None:
            return scores
        tw, th = int(tw), int(th)
        if tw < 1 or th < 1:
            return scores
        gf = np.asarray(map_work, dtype=np.float64)
        n = float(tw * th)
        I1 = cv2.integral(gf)
        I2 = cv2.integral(gf * gf)
        s1 = (I1[th:, tw:] - I1[:-th, tw:] - I1[th:, :-tw]
              + I1[:-th, :-tw]) / n
        s2 = (I2[th:, tw:] - I2[:-th, tw:] - I2[th:, :-tw]
              + I2[:-th, :-tw]) / n
        std = np.sqrt(np.maximum(0.0, s2 - s1 * s1))
        out = np.array(scores, copy=True)
        h, w = out.shape[:2]
        mh, mw = std.shape[:2]
        ys = np.arange(h, dtype=np.int64) + int(oy)
        xs = np.arange(w, dtype=np.int64) + int(ox)
        vy = np.where((ys >= 0) & (ys < mh))[0]
        vx = np.where((xs >= 0) & (xs < mw))[0]
        if vy.size and vx.size:
            sub = std[np.ix_(ys[vy], xs[vx])]
            blk = out[np.ix_(vy, vx)]
            blk[sub < float(min_std)] = -1.0
            out[np.ix_(vy, vx)] = blk
        return out
    except Exception:
        return scores


def locate_map_multiscale(map_bgr, frame_bgr, scales=None,
                          min_score: float = 0.34, min_margin: float = 0.06,
                          scale_prior: float = 0.0, progress=None,
                          edge_ref: float = 0.0, work_max=None,
                          prior_xy=None):
    """把一张实时小地图画面在用户**自备的大地图**里找出来 (位置匹配)。

    与录制期的 MapLocalizer 有三个关键差别, 每个都是被「自备图」这个前提逼出来的:

      1. **比例未知**, 而且方向不定。录制拼接出来的图与小地图天然 1:1, 而 M 图
         截图通常是另一个缩放 (多数情况比小地图更缩略)。所以按一组比例阶梯逐
         档试, 两头都覆盖。
      2. **没有先验位置**: 自备图第一次匹配时一无所知, 只能全图搜 —— 因此必须
         给出**唯一性余量**, 否则地图上重复的纹理会让它信心十足地锚到完全错误
         的地方。
      3. **分数不够就必须认输**。分数低到 0.0x 还硬给一个位置, 用户会看到「地图
         中间被标了一个点「而去信它 —— 那比什么都不给糟得多。宁可返回 None。

    返回 dict: {x, y, scale, score, margin, cands} 或 None。
    坐标 (x, y) 是**自备图像素**坐标 (匹配窗口的中心);
    scale 是「实时像素 / 自备图像素」。
    """
    try:
        if map_bgr is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray_map = to_gray_bgr(map_bgr)
        gray_frame = to_gray_bgr(frame_bgr)
        if gray_map is None or gray_frame is None:
            return None
        fh, fw = gray_frame.shape[:2]
        mh, mw = gray_map.shape[:2]
        if fw < 16 or fh < 16 or mw < 32 or mh < 32:
            return None
        p0 = float(scale_prior or 0.0)
        if scales is None:
            # **比例先验**: 用户已经手动标定过一次 (或上次自动匹配成功过),
            # 那"多大"这件事就已经知道了 —— 只在这个比例附近找位置即可。
            # 好处是双份的: 快 (3 档而不是 11 档), 而且不会认到另一个比例上
            # 去 —— 盲搜时"另一种比例也说得通"正是"不敢认"最常见的来源。
            if p0 > 0.03:
                scales = [p0 / 1.18, p0, p0 * 1.18]
            else:
                scales = DEFAULT_LOCATE_SCALES
        try:
            scales = [float(s) for s in scales if float(s) > 0.03]
        except Exception:
            scales = list(DEFAULT_LOCATE_SCALES)
        if not scales:
            return None

        # 粗搜在工作分辨率上做 (比例 ef 同时作用于地图和帧, 不改变待求的比例)。
        #
        # **work_max**: 允许调用方把这一次的粗搜压得更狠。判断"比例是哪一档"
        # (自动对齐的阶梯、盲搜对照) 不需要图素级精度 —— 冠军位置后面还有一段
        # **原始分辨率**的精修把它拉回来 (见 LOCATE_REFINE_FULL)。而这一压是
        # 立方级的: 地图边长与模板边长同时缩小, 匹配代价大约按 ef 的三次方掉。
        # 不传就还是 LOCATE_WORK_MAX, 也就是逐字节保持原行为。
        _wm = float(work_max) if work_max else float(LOCATE_WORK_MAX)
        ef = 1.0
        if _wm > 0 and max(mw, mh) > _wm:
            ef = float(max(mw, mh)) / _wm
        # **压到哪里为止**: 最大那一档的比例还必须留得下 LOCATE_MIN_TEMPLATE
        # 的模板, 否则大图 + 小捕捉框时最粗的那几档会被整段 continue 掉 ——
        # 那是"静悄悄地少搜了几档", 从界面上完全看不出来。
        try:
            _smax = max(float(s) for s in scales)
            _ef_cap = (float(min(fw, fh))
                       / (float(LOCATE_MIN_TEMPLATE) * _smax * 1.05))
            if _ef_cap > 1.0 and ef > _ef_cap:
                ef = _ef_cap
        except Exception:
            pass
        if ef > 1.001:
            work_w = max(32, int(mw / ef))
            work_h = max(32, int(mh / ef))
            map_work = cv2.resize(gray_map, (work_w, work_h),
                                  interpolation=cv2.INTER_AREA)
        else:
            map_work = gray_map
        map_bp = _blur_for_match(map_work)
        if map_bp is None:
            return None
        wh, ww = map_bp.shape[:2]
        # 低通那条通道的尺度: 跟着工作图大小走 —— 固定像素的 sigma 在大小
        # 差十倍的图上含义完全不同。
        sig_lp = max(2.5, 0.013 * float(min(wh, ww)))
        map_lp = _x_lowpass(map_work, sig_lp)

        cands = []
        n = len(scales)
        # 目前见过的最好分数 (图内那一套的)。用来决定后面几档还要不要花
        # "允许越界"那笔钱 —— 差一大截的档赢不了, 不必花。
        #
        # **edge_ref**: 调用方在外面已经量到的更好分数。这条链路最贵的一步是
        # "允许越界"那套 (`_overlap_ncc`: 整图 FFT), 而它在**单档调用**里永远
        # 得不到参照 —— 每次 `scales=[某一档]` 都从 0 重新开始, 于是自动对齐
        # 那种"一档一次地扫一圈"会把整图 FFT 跑二十几遍 (实测 7451ms 里 4979ms
        # 是它)。调用方把"刚才那一档已经量到 0.9"带进来, 后面那些根本追不上的
        # 档就直接跳过这笔钱, 结果一模一样。
        _edge_ref = float(edge_ref or 0.0)
        for si, r in enumerate(scales):
            if progress is not None:
                try:
                    progress(si, n, "比例 %.2fx" % r)
                except Exception:
                    pass
            try:
                fs = 1.0 / (float(r) * ef)   # 帧 -> 工作坐标系 的缩放
                tw = int(round(fw * fs))
                th = int(round(fh * fs))
                if tw < LOCATE_MIN_TEMPLATE or th < LOCATE_MIN_TEMPLATE:
                    continue
                # **模板比图还大是允许的**: 小地图走到大地图角上时就是这样 ——
                # 越界那部分交给 _overlap_ncc 排除, 不再要求"完整落在图内"
                # (老实现这一行直接把整个比例档 continue 掉, 于是"大地图比
                # 小地图还小"的情况根本匹配不上)。只拦大到没意义的档, 免得
                # 白扩一圈。
                if tw > 3 * ww or th > 3 * wh:
                    continue
                interp = cv2.INTER_AREA if fs < 1.0 else cv2.INTER_CUBIC
                # **先缩放到工作尺度, 再做滤波**: 滤波器的尺度是固定像素的,
                # 两边必须在同一尺度上做, 否则一个通道对的是"细节"、另一个
                # 对的是"轮廓", 分数会无缘无故地低。
                f_work = cv2.resize(gray_frame, (tw, th), interpolation=interp)
                # 两条通道各匹配一遍, 取分高的那条:
                #   高通 —— 同一套渲染出来的图之间最准 (录制拼接那条路);
                #   低通 —— 两张图来自**不同渲染**时才靠得住。实时小地图是
                #           一套画法, 游戏按 M 打开的大地图是另一套 (地名文字
                #           大小差好几倍、图标也不一样), 而高通恰好把最不一致
                #           的文字和图标放得最大 —— 现场"看着明明对得上却匹配
                #           不到"就是这么来的。
                # 两条通道各自成为**独立候选**, 余量也各自算 —— 低通那条通道
                # 天生"到处都挺像", 余量小; 要是先把两条通道的分数混在一起取
                # 最高, 再用低通的余量去判唯一性, 正常的图也会被判成"不敢认"。
                _passes = [("hp", map_bp, _blur_for_match(f_work))]
                # 低通只在模板还够大的时候用: 模板被缩到几十像素之后, 再按
                # 工作图的尺度去糊, 结构就全没了 —— 那时候它跟哪儿都"很像",
                # 到处给 0.98 的高分, 反而把真正的位置淹掉。
                if min(tw, th) >= LOCATE_LP_MIN_TEMPLATE:
                    _passes.append(("lp", map_lp, _x_lowpass(f_work, sig_lp)))
                for _kind, _mp, _tf in _passes:
                    if _mp is None or _tf is None:
                        continue
                    # **图内可信就照旧走图内**; 不可信才放开越界 (见
                    # _fast_or_edge 与 _overlap_ncc 的说明)。这一条同时解决两件事:
                    #   1. 小地图贴到大地图边上时, 真位置"一半在图外", 图内根本
                    #      没有它 —— 这时才允许越界, 才找得回来;
                    #   2. 整幅在图内时行为与老实现逐字节一致 —— 不会平白多出
                    #      一批"只压到一角"的候选把结果带偏。
                    scores, _ovm, _oxw, _oyw = _fast_or_edge(_mp, _tf, _edge_ref)
                    # **窗口本身没起伏的, 不许拿分** —— 见 drop_flat_scores。
                    # 门限**按模板自己的纹理强度定**, 不用一个固定数:
                    # 归一化互相关要求两边都有方差, 分母趋近 0 时这个量没有意义,
                    # 而 OpenCV 会给出 1.0。固定门限抓不干净 —— 实测那张拼接图上,
                    # 一个 100% 纯黑的窗口 std 是 0.53 (刚好压在 0.5 的固定门限上),
                    # 而正确位置的窗口 std 是模板的 79%。用"地图这块至少有模板
                    # 两成的起伏"来判, 两者才分得开 (6% vs 79%)。
                    try:
                        _t_std = float(np.std(_tf))
                    except Exception:
                        _t_std = 0.0
                    scores = drop_flat_scores(
                        scores, _mp, tw, th, _oxw, _oyw,
                        min_std=max(0.5, 0.20 * _t_std))
                    _mn, mx, _mnl, mxl = cv2.minMaxLoc(scores)
                    if float(mx) <= -1.0:
                        continue
                    if float(mx) > _edge_ref:
                        _edge_ref = float(mx)
                    bx, by = int(mxl[0]), int(mxl[1])
                    # 唯一性: 把冠军峰周围挖掉, 看亚军有多高。两个峰一样高 =
                    # 这张图上有一模一样的两处, 这时候任何答案都是猜的。
                    sep = max(8, int(0.12 * min(wh, ww)))
                    y0 = max(0, by - sep)
                    y1 = min(scores.shape[0], by + sep + 1)
                    x0 = max(0, bx - sep)
                    x1 = min(scores.shape[1], bx + sep + 1)
                    tmp = scores.copy()
                    tmp[y0:y1, x0:x1] = -1.0
                    _mn2, second, _mnl2, mxl2 = ((0.0, float(tmp.max()),
                                                  (0, 0), (0, 0))
                                                 if tmp.size else
                                                 (0.0, -1.0, (0, 0), (0, 0)))
                    _ovw = 1.0 if _ovm is None else float(_ovm[by, bx])
                    # 越界要打折才可比 (见 LOCATE_OVERLAP_PENALTY):
                    # 不打折时"只压到三成"的错位置会拿 0.99 把满重叠的真位置顶掉。
                    _scw = float(mx) - LOCATE_OVERLAP_PENALTY * (1.0 - _ovw)
                    # ══ **亚军也收进候选表** ═══════════════════════════════════
                    # 自备大地图上"两处长得一样"是常态, 而那时**亚军就是另一处**。
                    # 只留冠军的话, 调用方即使拿着"上一次的位置"也无从挑选 ——
                    # 候选表里根本没有那一处 (实测: 两处一模一样的地图上, cands
                    # 只有同一个坐标的两个通道)。先验那条路 (prior_xy) 依赖它。
                    # 亚军不是"挖掉一小块之后的最大值"就完事: 那个窗口 (±12% 边长)
                    # 通常比模板小得多, 挖完剩下的峰往往还是**同一处**的边缘 (实测:
                    # 两处一模一样的地图上, 报出来的亚军在冠军斜上方 60 像素处, 而
                    # 真正那一处在 288 像素外)。所以要**按模板大小**把冠军那一整块
                    # 挖掉, 再把接下来几个峰也收进来 —— 自备图上"两处一样"时, 那一处
                    # 必须出现在候选表里, 否则拿着"上一次位置"的调用方根本挑不到它。
                    try:
                        _tmp2 = scores.copy()
                        _supp = max(8, int(min(tw, th) * 0.6))
                        for _rank in range(3):
                            _mn3, _mx3, _mnl3, _mxl3 = cv2.minMaxLoc(_tmp2)
                            if float(_mx3) <= 0.05:
                                break
                            _bx2, _by2 = int(_mxl3[0]), int(_mxl3[1])
                            _ov2 = 1.0 if _ovm is None else float(_ovm[_by2, _bx2])
                            cands.append({
                                "scale": float(r),
                                "score": float(_mx3)
                                         - LOCATE_OVERLAP_PENALTY * (1.0 - _ov2),
                                "raw_score": float(_mx3),
                                "margin": 0.0,
                                "x": float(_oxw + _bx2 + tw / 2.0) * ef,
                                "y": float(_oyw + _by2 + th / 2.0) * ef,
                                "tpl_map": float(min(tw, th)) * ef,
                                "ov": _ov2,
                                "theta": 0.0,
                                "pass": _kind,
                                "tpl": float(min(tw, th)),
                                "extra_peak": True,
                            })
                            _y0 = max(0, _by2 - _supp)
                            _y1 = min(_tmp2.shape[0], _by2 + _supp + 1)
                            _x0 = max(0, _bx2 - _supp)
                            _x1 = min(_tmp2.shape[1], _bx2 + _supp + 1)
                            _tmp2[_y0:_y1, _x0:_x1] = -1.0
                    except Exception:
                        pass
                    cands.append({
                        "scale": float(r),
                        "score": _scw,
                        "raw_score": float(mx),
                        "margin": _scw - second,
                        # ox/oy 是"分数图第 0 格对应的模板左上角": 越界那一套是
                        # 负数 (前 (tw-1) 格是模板挂在图左边外面), 图内那一套是 0。
                        "x": float(_oxw + bx + tw / 2.0) * ef,
                        "y": float(_oyw + by + th / 2.0) * ef,
                        # 地图坐标下的模板边长 —— 判"这个位置离图边够不够远"用
                        "tpl_map": float(min(tw, th)) * ef,
                        # 这一帧有多大比例真的落在地图上。贴边时它会明显小于 1,
                        # 调用方可以据此如实提示 (而不是假装这是一次满打满算的对齐)。
                        "ov": _ovw,
                        "theta": 0.0,
                        "pass": _kind,
                        "tpl": float(min(tw, th)),
                    })
            except Exception:
                continue
        if not cands:
            return None
        # ══ **"额外收进来的峰"只服务于先验, 不许改变谁赢** ═════════════════════
        # 上面为了"两处一样时能挑到另一处"多收了几座峰 (extra_peak)。它们要是也
        # 参与冠军/唯一性的判定, 就会把本来唯一的匹配改成"另一种可能"——现场表现
        # 是"明明只有一个答案, 它却说不敢认", 或者冠军被一个次要峰顶掉。
        # 所以: **选中谁**只看每档真正的冠军 (prim), 额外那几座峰只留给
        # prior_xy 那条路去挑 (见下面 prior 的那一段)。
        prim = [c for c in cands if not c.get("extra_peak")]
        if not prim:
            prim = list(cands)
        # **分数不够就认输**。低于门槛还返回一个位置, 用户会当真 —— 现场那次
        # "图标明明在左下角, 标记却落在画面中间"就是这么来的 (置信度 0.05)。
        ok = [c for c in prim if c["score"] >= float(min_score)]
        if not ok:
            return None
        # 先圈出"分数相当"的一批候选 (差 0.02 以内), 再在这批里挑。
        _top = max(c["score"] for c in ok)
        band = [c for c in ok if c["score"] >= _top - 0.02]
        if p0 > 0.03:
            # **有比例先验时, 优先挑最贴近先验的那一档**。
            # 只把先验塞进候选列表是不够的: 相邻档 (1.0 与 1.18) 的分数常常
            # 只差千分之几, 这点噪声足以让 1.18 抢走冠军, 于是位置整体偏掉
            # 二三十像素 —— 而用户明明已经标定过比例, 期望的是"按那个比例
            # 去找位置", 不是重新猜比例。
            band.sort(key=lambda c: (abs(math.log(c["scale"] / p0)),
                                     -(c["score"]
                                       + (0.02 if c.get("pass") == "hp" else 0.0))))
        else:
            good = [c for c in band if c["margin"] >= float(min_margin)]
            pool = good or band
            # 同分时偏向高通: 它的峰更尖, 定位更准; 低通只在明显更好时才用。
            pool.sort(key=lambda c: -(c["score"]
                                      + (0.02 if c.get("pass") == "hp" else 0.0)))
            band = pool
        best = dict(band[0])
        # ══ **有"上一次已知位置"时, 用它把并列的候选分开** ══════════════════════
        # 自备大地图上"两处长得一样"是常态, 而分数分不开它们。现场那一次: 手动
        # 「地图匹配」给出的位置在右上, 紧接着一次「获取角色当前位置」跳到了左边
        # 几百像素外 —— 定位分 0.68、余量 -0.17 (两个峰一样高)。分数没辙, 但
        # **位置**有辙: 角色不会瞬移, 上一次已知的位置就是最有力的那条线索。
        # 只在"分数本来就并列 (差 0.02 以内)"的候选里挑, 而且只挑离先验够近的
        # 那一撮 (< 图对角 1/5) —— 先验过时 (人真走远了) 时它一个都够不着, 于是
        # 这一条自己不插手, 行为与以前逐字节一致。
        if prior_xy is not None:
            try:
                _px, _py = float(prior_xy[0]), float(prior_xy[1])
                _lim = 0.2 * math.hypot(mw, mh)
                _band = [c for c in cands
                         if float(c["score"]) >= float(best["score"]) - 0.02]
                _near = [c for c in _band
                         if math.hypot(float(c["x"]) - _px,
                                       float(c["y"]) - _py) <= _lim]
                if _near:
                    _pick = max(_near, key=lambda c: float(c["score"])
                                + (0.02 if c.get("pass") == "hp" else 0.0))
                    if math.hypot(float(_pick["x"]) - float(best["x"]),
                                  float(_pick["y"]) - float(best["y"])) > 1.0:
                        best = dict(_pick)
                        best["prior_used"] = True
            except Exception:
                pass
        cands.sort(key=lambda c: -c["score"])
        # ── 唯一性的"形状" (只读统计, 不参与任何判定) ────────────────────────
        # 固定阈值 + 余量在**自相似地图**上分不开两种情况: "有个很接近的假峰"
        # 和"有一堆很接近的假峰"。这两个的处置完全不同 (前者靠时序淘汰, 后者
        # 说明这块地图根本没法唯一定位)。所以这里把"有多少个峰够到冠军
        # 90%/80%/70%"记下来 —— 代价是几次比较 (cands 只有几十项, 微秒级),
        # 收益是事后能从日志里一眼看出"当时到底有几个说得通的地方"。
        try:
            _top = float(best.get("score", 0.0))
            _far = max(8.0, 0.15 * float(best.get("tpl") or 0.0))
            _n90 = _n80 = _n70 = 0
            _n90_far = 0
            for _c in cands:
                _s = float(_c.get("score", 0.0))
                if _s >= _top - 0.10 * max(1e-6, abs(_top)):
                    _n90 += 1
                    if math.hypot(float(_c["x"]) - float(best["x"]),
                                  float(_c["y"]) - float(best["y"])) > _far:
                        _n90_far += 1          # 够高还离得远 = 真的"两处都说得通"
                if _s >= _top - 0.20 * max(1e-6, abs(_top)):
                    _n80 += 1
                if _s >= _top - 0.30 * max(1e-6, abs(_top)):
                    _n70 += 1
            best["uniq_n"] = int(_n90)
            best["uniq_n_far"] = int(_n90_far)
            best["uniq_n80"] = int(_n80)
            best["uniq_n70"] = int(_n70)
            best["cand_n"] = int(len(cands))
        except Exception:
            pass
        ambiguous = bool(best["margin"] < float(min_margin))
        # 两个比例打出几乎一样的高分, **而且给的位置还差得很远** -> "多大"这件
        # 事本身没定下来, 位置也就不可信。
        # 光看分数是不够的: 相邻档 (1.0 与 1.4) 分数接近是**正常现象**, 它们
        # 指的位置基本一致; 只有位置也分道扬镳, 才真的说明这次匹配没定下来。
        _tol = max(24.0, 0.35 * float(best.get("tpl") or 0.0))
        for c in prim:                       # 唯一性只看每档冠军 (见 prim 的说明)
            if c is best or abs(c["scale"] - best["scale"]) < 1e-6:
                continue
            if c["score"] < best["score"] - 0.02:
                continue
            # **相邻档不算歧义**: 1.0 和 1.15 只差一档, 它们指向的位置本来就
            # 该是同一处; 把它们也当"两种比例说得通"会因为候选多而频繁误报
            # (现场那句"图标明明很清晰, 却总说不敢认")。只有比例真的差出一大
            # 截、位置又分道扬镳, 才算这次匹配没定下来。
            _hi = max(c["scale"], best["scale"])
            _lo = min(c["scale"], best["scale"])
            if _hi / max(1e-6, _lo) < 1.35:
                continue
            if math.hypot(c["x"] - best["x"], c["y"] - best["y"]) > _tol:
                ambiguous = True
                break
        # 精修: 若冠军来自低通通道, 再用**高通**在它附近搜一次。
        #   低通擅长回答"这是哪一片" (对两套渲染之间的差异鲁棒), 但它的峰很平,
        #   定位能偏出二十几像素;
        #   高通峰尖、定位准, 只是容易被渲染差异压低分数 (图标、地名文字)。
        # 两个各取所长: 低通圈定范围, 高通在范围里定精确坐标。
        if best.get("pass") == "lp" and map_bp is not None:
            try:
                fs = 1.0 / (float(best["scale"]) * ef)
                tw = int(round(fw * fs))
                th = int(round(fh * fs))
                if tw >= LOCATE_MIN_TEMPLATE and th >= LOCATE_MIN_TEMPLATE:
                    interp = cv2.INTER_AREA if fs < 1.0 else cv2.INTER_CUBIC
                    tf = _blur_for_match(cv2.resize(gray_frame, (tw, th),
                                                    interpolation=interp))
                    gx = float(best["x"]) / ef
                    gy = float(best["y"]) / ef
                    pad = max(6, int(0.30 * min(tw, th)))
                    x0 = int(max(0, gx - tw / 2.0 - pad))
                    y0 = int(max(0, gy - th / 2.0 - pad))
                    x1 = int(min(ww, gx + tw / 2.0 + pad))
                    y1 = int(min(wh, gy + th / 2.0 + pad))
                    sub = map_bp[y0:y1, x0:x1]
                    # 精修也要**允许越界**: 冠军本来就可能在图边上, 老实现用
                    # sub.shape > 模板 挡着, 贴边那一档就永远修不动。
                    _r2 = (_overlap_ncc(sub, tf) if tf is not None else None)
                    if _r2 is not None:
                        sc2 = _r2["score"]
                        _mn2, mx2, _mnl2, mxl2 = cv2.minMaxLoc(sc2)
                        # 只有精修结果"分数还说得过去"才采用 —— 渲染差异大到
                        # 高通在那儿什么都找不到时, 低通的粗位置反而更可靠。
                        if float(mx2) > 0.25:
                            _mx2, _my2 = int(mxl2[0]), int(mxl2[1])
                            best["x"] = float(x0 + _r2["ox"] + _mx2
                                              + tw / 2.0) * ef
                            best["y"] = float(y0 + _r2["oy"] + _my2
                                              + th / 2.0) * ef
                            best["ov"] = float(_r2["ov"][_my2, _mx2])
                            best["refined"] = float(mx2)
            except Exception:
                pass
        # ── 坐标精修: 原始分辨率 + 亚像素 ───────────────────────────────
        # 粗搜 (含上面那次 lp->hp 精修) 都发生在 ef 倍的工作图上; 大图 ef>1
        # 时"一个像素"在原始图里就是 ef 个, 定位粒度白粗一大截。这里回到
        # **原始分辨率**, 在冠军位置附近再搜一次, 然后对相关峰做抛物线拟合:
        #   * 大图: 粒度从 ef 个图素 -> 1 个图素 -> 亚像素;
        #   * 小图: 至少拿到亚像素 (整数峰值本身有 ±0.5 图素的抖动)。
        try:
            if LOCATE_REFINE_FULL and gray_map is not None:
                _r = float(best.get("scale") or 0.0)
                fs_n = 1.0 / max(1e-6, _r)
                tw = int(round(fw * fs_n))
                th = int(round(fh * fs_n))
                # 同样**不再要求"模板完整落在图内"** —— 贴边那一帧的真位置就
                # 是挂在图外的, 老实现这一行会让全分辨率精修整段跳过。
                if (tw >= LOCATE_MIN_TEMPLATE and th >= LOCATE_MIN_TEMPLATE
                        and tw <= 3 * mw and th <= 3 * mh):
                    interp_n = (cv2.INTER_AREA if fs_n < 1.0
                                else cv2.INTER_CUBIC)
                    tf_n = _blur_for_match(cv2.resize(gray_frame, (tw, th),
                                                      interpolation=interp_n))
                    map_full = _blur_for_match(gray_map)
                    gx = float(best["x"])
                    gy = float(best["y"])
                    pad = max(10, int(0.35 * min(tw, th)))
                    x0 = int(max(0, gx - tw / 2.0 - pad))
                    y0 = int(max(0, gy - th / 2.0 - pad))
                    x1 = int(min(mw, gx + tw / 2.0 + pad))
                    y1 = int(min(mh, gy + th / 2.0 + pad))
                    sub = map_full[y0:y1, x0:x1]
                    _r3 = (_overlap_ncc(sub, tf_n) if tf_n is not None
                           else None)
                    if _r3 is not None:
                        sc2 = _r3["score"]
                        _mn3, mx3, _mnl3, mxl3 = cv2.minMaxLoc(sc2)
                        if float(mx3) >= 0.25:
                            sx, sy = (int(mxl3[0]), int(mxl3[1]))
                            # 峰落在分数图最外一圈时不做抛物线拟合 —— 它需要
                            # 左右/上下各一格邻居。越界打分之后"峰值贴在最外面"
                            # 成了正常情况, 不挡一下就会索引越界。
                            if (LOCATE_SUBPIXEL
                                    and 0 < sx < sc2.shape[1] - 1
                                    and 0 < sy < sc2.shape[0] - 1):
                                sx, sy = _subpixel_peak(sc2, sx, sy)
                            best["x"] = (float(x0) + float(_r3["ox"])
                                         + float(sx) + tw / 2.0)
                            best["y"] = (float(y0) + float(_r3["oy"])
                                         + float(sy) + th / 2.0)
                            best["ov"] = float(_r3["ov"][int(mxl3[1]),
                                                         int(mxl3[0])])
                            best["refined_full"] = float(mx3)
        except Exception:
            pass
        best["ambiguous"] = ambiguous
        best["cands"] = cands[:5]
        return best
    except Exception:
        return None


def align_image_to_live(align_cfg, x: float, y: float):
    """自备图坐标 -> 实时坐标。

    位置匹配真正的产物不是「我现在在哪」, 而是这条换算: 规划出来的路线画在
    自备图的像素上, 角色却活在实时坐标里。没有它, 整条路线就只是「画在图片
    上的一根线「。
    """
    try:
        cfg = dict(align_cfg or {})
        s = float(cfg.get("scale", 0.0) or 0.0)
        if s <= 0.0:
            return None
        ox = float(cfg.get("ox", 0.0) or 0.0)
        oy = float(cfg.get("oy", 0.0) or 0.0)
        th = float(cfg.get("theta", 0.0) or 0.0)
        rx, ry = rot2(float(x) * s, float(y) * s, th)
        return (rx + ox, ry + oy)
    except Exception:
        return None


def align_from_hit(hit, origin=(0.0, 0.0)):
    """把 locate_map_multiscale 的结果整理成 align_cfg。

    语义: 自备图上一点点 (x, y) 对应实时坐标 (x*scale + ox, ...)。匹配给出
    的是「这一帧小地图的中心落在自备图的 (x, y)」, 而这一帧中心在实时坐标里
    就是当前位姿 —— 于是可直接解出 ox/oy。
    """
    try:
        if not hit:
            return {}
        s = float(hit.get("scale", 1.0) or 1.0)
        x = float(hit.get("x", 0.0) or 0.0)
        y = float(hit.get("y", 0.0) or 0.0)
        return {
            "scale": s,
            "ox": float(origin[0]) - x * s,
            "oy": float(origin[1]) - y * s,
            "theta": float(hit.get("theta", 0.0) or 0.0),
            "score": float(hit.get("score", 0.0) or 0.0),
            "image_xy": [x, y],
        }
    except Exception:
        return {}


# ══════════════════════════════════════════════════════════════════════════
# 360° 朝向图标库
#
# 「拿模板转一圈去比」这件事以前是**每次匹配现场算**: IconHeading 按 5° 一档粗扫、
# 再在冠军附近 ±5° 精修 —— 角度是抽稀的, 而且每一档都是插值出来的图。现场两种
# 表现都来自这里: 急转时角度慢半拍 (粗档跨过去了), 以及"明明图标就在那儿却给
# 0.3 分" (插值把细节糊掉了)。
#
# 这一套换成**预先落盘的 360 张**: 用户在 ① 页用抠好的模板生成一次, 之后所有
# 需要在小地图里找图标的地方都读这 360 张、逐张比对 —— 角度不抽稀, 也没有现场
# 插值。目录是自描述的 (360 张 BMP + mask.bmp + meta.json), 拷到别的机器也能用。
# ══════════════════════════════════════════════════════════════════════════

ICON360_DIRNAME = "icon360"
ICON360_COUNT = 360
ICON360_META = "meta.json"
ICON360_MASK = "mask.bmp"
# **颜色参照图** (24 位彩色, 未旋转的基础朝向, 与 mask.bmp 同源)。
# 为什么单独存一张而不是从 icon_000.bmp 拿: 那张是"第 0 张朝向图", 用户重新
# 生成库的中间态、或者以后换了序列化方式时它未必还在; 而颜色门要的是"这张图标
# 本来是什么颜色", 与朝向无关。没有它的时候颜色门只能拿灰度图当彩色比 ——
# 表现是"只有图标库、没有模板 PNG"那种配置下, 同形状不同色的假目标一律放行。
ICON360_COLOR = "color.bmp"
ICON360_VERSION = 2


def icon360_dir_for(base_dir) -> str:
    """图标库该放在哪 (跟着卡片目录走)。目录为空时返回空串。"""
    try:
        b = str(base_dir or "").strip()
        return os.path.join(b, ICON360_DIRNAME) if b else ""
    except Exception:
        return ""


def icon360_path(out_dir, deg: int) -> str:
    return os.path.join(str(out_dir), "icon_%03d.bmp" % (int(deg) % ICON360_COUNT))


def _icon360_decode(icon_png):
    """模板 PNG -> (BGR, alpha)。alpha 缺失时退回「自动抠主体」。"""
    if not icon_png or cv2 is None or np is None:
        return None
    try:
        buf = np.frombuffer(bytes(icon_png), dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if img is None:
            return None
        alpha = None
        if img.ndim == 3 and img.shape[2] == 4:
            alpha = img[:, :, 3].copy()
            bgr = img[:, :, :3].copy()
        elif img.ndim == 3:
            bgr = img[:, :, :3].copy()
        else:
            bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        if bgr.shape[0] < 6 or bgr.shape[1] < 6:
            return None
        if alpha is None:
            dec = decode_icon_template(icon_png)
            m = dec[1] if dec is not None else None
            if m is None:
                return None
            alpha = m.astype(np.uint8)
        if alpha.shape[:2] != bgr.shape[:2]:
            alpha = cv2.resize(alpha, (bgr.shape[1], bgr.shape[0]),
                               interpolation=cv2.INTER_NEAREST)
        if int((alpha >= 128).sum()) < 8:
            return None
        return bgr, alpha
    except Exception:
        return None


def _icon360_rotated(bgr, alpha, deg, uv=None):
    """按 **IconHeading._rotated 的同一套约定** 旋转一张图标。

    uv: 可选的**投影基向量** (u, v) —— 斜角/等距地图上, 屏幕空间的变换不是纯旋转
        而是"旋转 + 压扁 + 切变" (圆变成椭圆)。给了它就用 M = B·Bᵀ·R(θ)
        **不给 = 逐字节等于老行为**, 所以老库、没测到变形的情况一个字节都不变。

    约定必须一模一样, 否则「第 N 张 = 朝向 N°」这条链整个歪掉:
      * 旋转中心 = 图心, cv2.getRotationMatrix2D(..., deg, 1.0) (deg 逆时针为正);
      * 颜色用 BORDER_REPLICATE (与匹配时喂进去的那张同源);
      * alpha 用 BORDER_CONSTANT 0 (转出去的地方就是「没有图标」);
      * 掩膜外的像素清零 —— BMP 是 24 位的, 没有 alpha 通道, 留着边缘复制出来的
        那一圈只会让人打开文件时看不懂 (匹配时那一圈本来也被掩膜排除)。
    """
    h, w = bgr.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
    if uv is not None and uv[0] is not None and uv[1] is not None:
        try:
            _u = np.asarray(uv[0], float)
            _v = np.asarray(uv[1], float)
            _B = np.column_stack([_u, _v])
            _M2 = _B @ _B.T @ m[:, :2]
            _det = abs(float(np.linalg.det(_M2)))
            if _det > 1e-9:
                _M2 = _M2 / math.sqrt(_det)
            _c = np.array([w / 2.0, h / 2.0])
            m = np.zeros((2, 3), np.float32)
            m[:, :2] = _M2
            m[:, 2] = _c - _M2 @ _c
        except Exception:
            m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
    rgb = cv2.warpAffine(bgr, m, (w, h), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE)
    al = cv2.warpAffine(alpha, m, (w, h), flags=cv2.INTER_NEAREST,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    # **写出去的是彩色 24 位** (bgr 本身就是彩色的)。匹配侧读的时候仍然按灰度
    # (IMREAD_GRAYSCALE), 所以匹配结果一个字节都没变 —— 但"只有图标库、没有模板
    # PNG"那条路终于有真实颜色可用了 (见 icon360_angle0): 以前它读 IMREAD_COLOR
    # 拿到的是灰度, 于是颜色门在那种配置下等于失效。
    out = np.where((al > 0)[:, :, None], rgb, np.uint8(0)).astype(np.uint8)
    return out, al


def _icon360_sha1(data) -> str:
    try:
        import hashlib
        return hashlib.sha1(bytes(data or b"")).hexdigest()
    except Exception:
        return ""


def icon360_status(out_dir, icon_png=None) -> dict:
    """图标库现在是什么状态 —— 界面那一行就照这个说。

    返回 {ok, count, dir, stale, size}:
        ok     库齐 (meta 在 + 360 张在)
        stale  库是**另一张模板**生成的 (与现在这份 icon_png 指纹对不上)
    """
    d = str(out_dir or "")
    info = {"ok": False, "count": 0, "dir": d, "stale": False,
            "size": (0, 0), "built_sha1": ""}
    try:
        if not d or not os.path.isdir(d):
            return info
        meta_path = os.path.join(d, ICON360_META)
        if not os.path.isfile(meta_path):
            return info
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        info["count"] = int(meta.get("count") or 0)
        info["size"] = (int(meta.get("w") or 0), int(meta.get("h") or 0))
        info["built_sha1"] = str(meta.get("source_sha1") or "")
        info["ok"] = bool(info["count"] == ICON360_COUNT
                          and os.path.isfile(os.path.join(d, ICON360_MASK)))
        if info["ok"]:
            for deg in range(ICON360_COUNT):
                if not os.path.isfile(icon360_path(d, deg)):
                    info["ok"] = False
                    break
        if info["ok"] and icon_png and info["built_sha1"]:
            info["stale"] = (_icon360_sha1(icon_png) != info["built_sha1"])
    except Exception:
        pass
    return info


def _icon360_imwrite_bmp(path, img) -> bool:
    try:
        ok, buf = cv2.imencode(".bmp", img)
        if not ok:
            return False
        buf.tofile(str(path))
        return os.path.isfile(path)
    except Exception:
        return False


def icon360_build(icon_png, out_dir, progress=None, uv=None) -> Optional[dict]:
    """用抠好的模板 PNG 生成 360 张朝向图 (BMP), 落在 out_dir 里。

    产出四样, 缺一不可 —— 齐了才算一份可用的图标库:
        icon_000.bmp … icon_359.bmp   24 位**彩色** BMP, 第 N 张 = 逆时针转 N°。
                                      匹配时按灰度读 (模板本来就是灰度高通),
                                      彩色只是为了别的地方也拿得到真实颜色。
        mask.bmp                      基础 alpha (灰度)。第 N 张配哪块掩膜 =
                                      拿它再转 N° —— 与生成时同一套矩阵, 完全
                                      确定, 所以不必存 360 份掩膜。
        color.bmp                     基础朝向的**彩色**参照图, 与 mask.bmp 逐像素
                                      对齐。颜色门在没有模板 PNG 时靠它 —— 少了
                                      它, 那道门只能拿灰度图当彩色比, 等于失效。
        meta.json                     尺寸 / 版本 / 每张对应多少度。**最后写**:
                                      它不在就说明这次没生成完, 读的一侧直接当
                                      「库里不全」, 不会拿半份去匹配。

    返回 meta dict; 任何一步失败返回 None。
    """
    if cv2 is None or np is None:
        return None
    dec = _icon360_decode(icon_png)
    if dec is None:
        return None
    bgr, alpha = dec
    h, w = bgr.shape[:2]
    try:
        os.makedirs(str(out_dir), exist_ok=True)
    except Exception:
        return None
    meta_path = os.path.join(str(out_dir), ICON360_META)
    try:
        if os.path.isfile(meta_path):
            os.remove(meta_path)      # 先摘掉凭证: 中途断电也不会被当成完整的
    except Exception:
        pass
    if not _icon360_imwrite_bmp(os.path.join(str(out_dir), ICON360_MASK), alpha):
        return None
    # 颜色参照 (与 mask.bmp 逐像素对齐): 颜色门用它, 与朝向无关。
    _icon360_imwrite_bmp(os.path.join(str(out_dir), ICON360_COLOR), bgr)
    for deg in range(ICON360_COUNT):
        img, _al = _icon360_rotated(bgr, alpha, deg)
        if not _icon360_imwrite_bmp(icon360_path(out_dir, deg), img):
            return None
        if progress is not None and (deg % 12 == 0 or deg == ICON360_COUNT - 1):
            try:
                progress(deg + 1, ICON360_COUNT)
            except Exception:
                pass
    meta = {
        "version": ICON360_VERSION,
        "count": ICON360_COUNT,
        "w": int(w),
        "h": int(h),
        "angle_step": 1.0,
        "angle_dir": "ccw",
        "rotate_call": "cv2.getRotationMatrix2D((w/2,h/2), deg, 1.0)",
        "color_sheet": ICON360_COLOR,
        "source": "icon_png",
        # 生成时那张模板的指纹: 用户后来重新抠了图标, 界面就能说清"这个库是旧
        # 模板生成的, 要重新生成" —— 否则库会一直悄悄按旧图标比, 而界面上
        # 图标明明换过了。
        "source_sha1": _icon360_sha1(icon_png),
        "note": "第 N 张 = 模板逆时针转 N 度; 掩膜 = mask.bmp 同角度旋转; "
                "掩膜外像素为 0 (BMP 无 alpha 通道); 颜色参照 = color.bmp",
    }
    try:
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
    except Exception:
        return None
    return meta


def icon360_load(out_dir, verbose_log=None, hp_sigma: float = 0.0) -> Optional[dict]:
    """把 360 张读回来并预处理成匹配用的模板。

    返回 dict: {size, meta, templs, masks, dir}
        templs  360 张的 **float32 灰度** (hp_sigma > 0 时先做一次高通)
        masks   360 张各自的掩膜 (float32, 0/1), 供带掩膜的打分用

    **hp_sigma 默认 0 (不做高通)** —— 这是实测改过来的: 图标本身是一小块**低频**
    的软边亮斑, 减掉低频等于把它自己减掉。真实抓帧上的实测 (122×109 帧, 20×20 模板):

        特征            掩膜内最高分   真峰−亚军
        原始灰度          0.751        0.270
        σ=0.6 高通        0.401        0.168
        σ=1.2 高通        0.467        0.199

    也就是说现在这套预处理让图标的分数**掉了一半**, 而它正是 min_score (0.35)
    用来判"像不像"的那把尺子 —— 于是"有些点位就是认不到, 但拿图片识别一认就中
    (70%+)"。地图匹配那一半用高通是对的 (它要压掉底层 3D 画面的低频), 图标这一半
    不是同一件事, 不该沿用。
    """
    return _icon360_load_impl(out_dir, verbose_log=verbose_log, hp_sigma=hp_sigma)


def _icon360_load_impl(out_dir, verbose_log=None, hp_sigma: float = 0.0) -> Optional[dict]:
    """icon360_load 的实现体 (文档在包装函数上, 免得两份说明走偏)。

    **一张都不能少**: 少一张就返回 None。要求的语义就是「360 张都对比」, 拿 359 张
    悄悄跑起来, 只会让人以为「这个角度天生认不出来」。
    """
    d = str(out_dir or "")
    if not d or cv2 is None or np is None or not os.path.isdir(d):
        return None
    meta_path = os.path.join(d, ICON360_META)
    mask_path = os.path.join(d, ICON360_MASK)
    try:
        if not os.path.isfile(meta_path) or not os.path.isfile(mask_path):
            return None
        with open(meta_path, "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        if int(meta.get("count") or 0) != ICON360_COUNT:
            return None
        base_mask = cv2.imdecode(np.fromfile(mask_path, dtype=np.uint8),
                                 cv2.IMREAD_GRAYSCALE)
        if base_mask is None:
            return None
        h, w = base_mask.shape[:2]
        templs = []
        masks = []
        # 模板梯度 (朝向通道用) 与这里的高通无关 —— 它在 _tgrad_of 里按需自己算,
        # 用的是**同一份** templs, 所以两边永远同源。
        for deg in range(ICON360_COUNT):
            p = icon360_path(d, deg)
            if not os.path.isfile(p):
                if verbose_log:
                    verbose_log("图标库不全: 缺 %s" % os.path.basename(p))
                return None
            # **按灰度读** (库里的 BMP 是彩色 24 位, 那条彩色只给 color.bmp 用)
            img = cv2.imdecode(np.fromfile(p, dtype=np.uint8),
                               cv2.IMREAD_GRAYSCALE)
            if img is None:
                return None
            if img.shape[:2] != (h, w):
                img = cv2.resize(img, (w, h), interpolation=cv2.INTER_LINEAR)
            g = img.astype(np.float32)
            _hs = float(hp_sigma or 0.0)
            templs.append(g if _hs <= 0.0
                          else g - cv2.GaussianBlur(g, (0, 0), _hs))
            _m = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(deg), 1.0)
            mk = cv2.warpAffine(base_mask, _m, (w, h),
                                flags=cv2.INTER_NEAREST,
                                borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            mk = (mk >= 128).astype(np.float32)
            if float(mk.sum()) < 12.0:
                mk = np.ones((h, w), np.float32)
            masks.append(mk)
        return {"size": (int(w), int(h)), "meta": meta,
                "templs": templs, "masks": masks, "dir": d}
    except Exception as exc:
        if verbose_log:
            verbose_log("图标库读取失败: %r" % (exc,))
        return None


def icon360_angle0(out_dir):
    """库里的**基础朝向 (BGR, alpha)** —— 给「没有模板 PNG、只有库」的调用方取颜色用。

    优先读 `color.bmp` (v2 起由 icon360_build 落的彩色参照图, 与 mask.bmp 同源);
    老库 (v1) 没有它, 就退回第 0 张朝向图 —— 但**那张也是彩色的** (v2 起的 BMP 就是
    24 位彩色; v1 的库是灰度, 那种情况下取到的颜色只能是灰的, 见下面注释)。
    返回值可能是 None (库不全), 调用方按"没有颜色依据"处理。
    """
    d = str(out_dir or "")
    if not d or cv2 is None or np is None:
        return None
    try:
        pm = os.path.join(d, ICON360_MASK)
        if not os.path.isfile(pm):
            return None
        bgr = None
        pc = os.path.join(d, ICON360_COLOR)
        if os.path.isfile(pc):
            bgr = cv2.imdecode(np.fromfile(pc, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            # 老库 (v1): 第 0 张朝向图。v1 里它也是灰度的 —— 那时颜色门本来就没
            # 依据, 这里只是"能拿到什么算什么", 不假装它有颜色。
            p0 = icon360_path(d, 0)
            if os.path.isfile(p0):
                bgr = cv2.imdecode(np.fromfile(p0, dtype=np.uint8),
                                   cv2.IMREAD_COLOR)
        al = cv2.imdecode(np.fromfile(pm, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if bgr is None or al is None:
            return None
        if al.shape[:2] != bgr.shape[:2]:
            al = cv2.resize(al, (bgr.shape[1], bgr.shape[0]),
                            interpolation=cv2.INTER_NEAREST)
        return bgr, al
    except Exception:
        return None


def _icon360_heading(deg: float) -> float:
    """把「第 N 张最贴合」换成朝向读数 (弧度)。

    **要取负**: IconHeading._rotated 用的是 getRotationMatrix2D(..., deg, ...) 的
    deg, 而它 locate() 报出来的朝向是 -deg —— 真机标定过的那条链 (录制写进
    .pfz 的 icon0、回放的转向控制、旋转小地图的反解) 全都按这个符号在用。
    这里少一个负号, 表现就是「角色原地打转」：控制器拿到反号的航向, 越纠越偏。

    实测对照 (合成帧, 图标按 +deg 转): 老通道 45->315 / 90->270 / 200->160,
    新通道必须给出同一个数。
    """
    return wrap_angle(-math.radians(float(deg)))


class Icon360:
    """360 张朝向图标组成的匹配器 —— 接口与 IconHeading 一致, 角度不抽稀。

    与 IconHeading 的两处**刻意不同**:

      1. **角度永远是全部 360 张**。IconHeading 按 coarse 度一档粗扫再局部精修,
         急转时会跨档、插值会糊细节; 这里逐张比, 没有档、没有插值。
         search_deg / prior 收下但**不用来缩减角度** —— 「少比几张」的优化正是
         这一套要消灭的东西。
      2. **位置与角度是两个轴**。prior_xy/radius_px 只缩小**空间**搜索窗口
         (图标上一拍在哪, 这一拍不可能跑到半屏外), 角度照样 360 张全比。
         这是唯一允许的省法: 它不改变「比了哪些朝向」。
    """

    is_icon360 = True

    def __init__(self, bank, min_score: float = 0.30, upscale: int = 1,
                 full_mask: bool = False, mask_topk: int = 32,
                 track_radius: int = 16, angle_support: int = 2,
                 settings=None):
        self.ok = False
        self.count = 0
        self.min_score = float(min_score)
        # **跨角度一致性**要求: 冠军位置至少要能被几张角度同时认出来 (见 locate)。
        # 0 = 关掉这一档。
        self.angle_support = max(0, int(angle_support))
        self.last_support = 0
        # 设定快照: 亚像素开关 (icon_subpixel) 等开关读它。
        # 以前这里没有 st, 于是 locate() 里那句 (self.st or {}) 抛 AttributeError
        # 被吞掉 —— 开关写了也永远关不掉。
        try:
            self.st = dict(settings or {})
        except Exception:
            self.st = {}
        self.scale = max(1, min(6, int(upscale)))
        # 预处理高通 σ (0 = 原图)。实测真实抓帧: 原始灰度下掩膜内最高分 0.751,
        # σ=1.2 高通后只剩 0.467 —— 图标是一小块低频软边亮斑, 减低频等于减它自己。
        self.hp_sigma = max(0.0, _st_float(self.st, "icon360_hp_sigma", 0.0))
        self.full_mask = bool(full_mask)
        self.mask_topk = max(0, int(mask_topk))
        # 给了上一拍位置时, 空间窗口默认收在它 ±track_radius 像素内。
        # 这不是"少比几张朝向"—— 角度照样 360 张全比; 收的只是**在哪找**。
        # 不设的话, 每拍都是"整帧 × 360", 一百多毫秒, 录制/回放直接被拖垮。
        self.track_radius = max(2, int(track_radius))
        # 掩膜内轮廓相关系数的候选数 (见 _masked_at): 自己算只要几十微秒,
        # 所以从 12 提到 32 —— 被 NPC 图标压住的真图标排名会掉, 得给它进决赛的机会。
        #
        # ── 遮挡鲁棒重打分 (见 _robust_at) ────────────────────────────────
        # 「无掩膜整块相关」在图标被 NPC 标 / 地名文字压住时会给**压上来的那块
        # 结构**很高的分, 真图标的名次掉到十几名开外; 而决赛名额与地板又是按它
        # 定的 —— 于是"掩膜内重打分"这套为遮挡准备的东西, 恰好被绕过。
        # 这里把重打分换成两路: 像素轮廓 (老) + **梯度方向 + 截断残差** (新),
        # 并按鲁棒分重排候选池; locate_peaks 再把每张角度的前几名都收进池子,
        # 让真图标有路进决赛。
        #   robust     总开关。关掉 -> 逐字节回到老行为。
        #   robust_topk 决赛名额 (鲁棒重打分的候选数)。
        #   robust_alpha 报告分 = alpha*鲁棒 + (1-alpha)*掩膜轮廓。纯鲁棒分的量纲
        #               与老通道不同, 而下游的门限 (icon_min_score / 颜色门的
        #               0.85·最近读数) 都是按老量纲标定的 —— 掺一点老分, 让读数
        #               落在同一区间; 0.0 = 完全按老的报, 1.0 = 完全按鲁棒的报。
        #   robust_pool 候选池上限 (每个位置的鲁棒打分只要几十微秒, 上限是给
        #               全画面多峰那种情形兜底的)。
        self.robust = bool(_st_bool(self.st, "icon360_robust", True))
        self.robust_topk = max(1, int(_st_int(self.st, "icon360_robust_topk", 24)
                                      or 24))
        self.robust_alpha = _st_float(self.st, "icon360_robust_alpha", 0.70)
        self.robust_alpha = max(0.0, min(1.0, float(self.robust_alpha)))
        self.robust_pool = max(16, int(_st_int(self.st, "icon360_robust_pool", 640)
                                       or 640))
        self.robust_w_cos = _st_float(self.st, "icon360_robust_w_cos", 0.70)
        # ── 朝向先验 (只在"这一拍的角度证据本身不可信"时参与) ────────────────
        # 位置抓到了不等于朝向对: 遮挡改写的正是**形状**, 而形状是解朝向的唯一
        # 依据 (实测 60% 遮挡时位置 0.7px、朝向却能翻几十度)。所以给朝向加一条
        # 先验: 分数 = 本拍证据 + w · cos(角度 − 上一拍朝向)。
        # **只在两个条件之一成立时才算这条先验**:
        #   * 冠军角度的可见比 vis 低 (图标被压住);
        #   * 冠军与亚军的分数差小 (形状证据本身分不出胜负)。
        # 干净帧因此逐字节保持原行为 —— 这一条是为了修遮挡, 不该动正常帧的读数。
        self.robust_angle_prior_w = _st_float(self.st, "icon360_angle_prior_w", 0.30)
        self.robust_vis_lo = _st_float(self.st, "icon360_vis_lo", 0.45)
        self.robust_angle_margin = _st_float(self.st, "icon360_angle_margin", 0.05)
        # 决赛名单: **位置去重后**最多几个位置、每个位置最多几张角度。
        # 位置去重是关键 (同一个真实位置会在几十张角度上重复出现), 角度留几张是
        # 为了不把"真角度"丢掉 —— 冠军位置常常来自"刚好和背景对上"的那一张。
        self.robust_spots = _st_int(self.st, "icon360_robust_spots", 24)
        self.robust_angles = _st_int(self.st, "icon360_robust_angles", 2)
        self.robust_spots = max(4, int(self.robust_spots))
        self.robust_angles = max(1, int(self.robust_angles))
        self.robust_vis = _st_float(self.st, "icon360_robust_vis", 0.30)
        # 决赛门槛 = min_score × 它。鲁棒分与老分的量纲不同 (前者在梯度场上算),
        # 拿同一个绝对数当门会把本来合格的读数全否掉, 所以单独给一档。
        self.robust_min_frac = _st_float(self.st, "icon360_robust_min_frac", 0.75)
        # 冠军的**粗扫分**门槛 = min_score × 它。1.0 = 与老通道同样严格。
        # 调小 = 更愿意在遮挡下收下, 代价是背景纹理更容易被"编"成图标 —— 实测
        # 0.6 那一档就会在**没有图标**的画面里每帧都报"找到了"。
        # 0.75 是扫出来的最低"零误报"档 (0.60 会在**没有图标**的画面里每帧编一个
        # 出来, 0.75/0.90 都是 0 次); 再往上就是白丢召回。
        self.robust_ncc_frac = _st_float(self.st, "icon360_robust_ncc_frac", 0.75)
        # 几何支持票数下限 (去重时数出来的"有几张角度指着这儿")。0 = 退回老判据。
        self.robust_support_min = _st_int(self.st, "icon360_robust_support_min", 0)
        self.last_robust = []      # 最近一次决赛的 (鲁棒分, 位置, 角度) —— 排查用
        self.last_geom = 0         # 最近一次被"这块太平"否掉的候选数
        self.last_prior_used = False   # 最近一次朝向先验有没有参与 (排查用)
        self._tgrad = {}           # deg -> {"g","cx","cy"} 懒加载的模板梯度
        self._gate_templs = None   # 门限专用的高通模板 (懒加载, 见 _gate_at)
        self._gate_flat = None     # 门限专用的掩膜内均值向量
        self._flat = []
        self._mask_bool = None
        self.templ = None
        self.mask = None
        self.coarse = 1.0          # 只为与 IconHeading 的接口对齐: 本通道不抽稀
        self.last_ranked = 0       # 最近一次真的比了多少张 (排查用)
        self.last_masked = 0       # 其中带掩膜重打分的张数
        self._templs = None
        self._masks = None
        try:
            if not isinstance(bank, dict) or not bank.get("templs"):
                return
            w, h = bank["size"]
            s = float(self.scale)
            ts = bank["templs"]
            ms = bank["masks"]
            if len(ts) != ICON360_COUNT or len(ms) != ICON360_COUNT:
                return
            if s > 1.0:
                ts = [cv2.resize(t, None, fx=s, fy=s,
                                 interpolation=cv2.INTER_CUBIC) for t in ts]
                ms = [cv2.resize(m, None, fx=s, fy=s,
                                 interpolation=cv2.INTER_NEAREST) for m in ms]
            self._templs = [t.astype(np.float32) for t in ts]
            self._masks = [(m > 0.5).astype(np.float32) for m in ms]
            self.count = len(self._templs)
            self.templ = self._templs[0]
            self.mask = self._masks[0]
            # 每张角度的**掩膜内扣均值向量** (给 _masked_at 的轮廓相关系数用)。
            # 预先摊平, 打分时只剩一次点积 —— 这是"能复算几十张候选"的前提。
            try:
                self._flat = []
                for _i in range(self.count):
                    _mk = self._masks[_i] > 0.5
                    _v = self._templs[_i][_mk].astype(np.float32)
                    if _v.size < 8:
                        _v = self._templs[_i].astype(np.float32).ravel()
                    _v = _v - float(_v.mean())
                    self._flat.append(np.ascontiguousarray(_v))
                self._mask_bool = [m > 0.5 for m in self._masks]
            except Exception:
                self._flat = []
                self._mask_bool = None
            self.ok = True
        except Exception:
            self.ok = False

    # ------------------------------------------------------------------
    def _highpass(self, gray):
        """画面侧的预处理。**σ = 0 就是原图** —— 与库模板同一档 (见 icon360_load)。

        两边必须用同一套: 库是原始灰度而画面做了高通 (或反过来), 分数会被系统性
        压低 —— 真机上就表现为"图标明明在那儿, 分数却只有 0.3"。
        """
        g = gray.astype(np.float32)
        _s = float(self.hp_sigma) * float(self.scale)
        if _s <= 0.0:
            return g
        return g - cv2.GaussianBlur(g, (0, 0), _s)

    def _score_all(self, patch_hp):
        """**逐张比对全部 360 张** —— 本类的核心, 不做任何角度抽稀。

        返回 [(score, cx, cy, deg), …] (score 降序); cx/cy 是 patch 内坐标。
        """
        out = []
        th, tw = self.templ.shape[:2]
        ph, pw = patch_hp.shape[:2]
        if ph < th or pw < tw:
            return out
        for deg in range(self.count):
            try:
                res = cv2.matchTemplate(patch_hp, self._templs[deg],
                                        cv2.TM_CCOEFF_NORMED)
            except Exception:
                continue
            if res is None:
                continue
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            _mn, mx, _mnl, mxl = cv2.minMaxLoc(res)
            out.append((float(mx), float(mxl[0]) + tw / 2.0,
                        float(mxl[1]) + th / 2.0, int(deg)))
        self.last_ranked = len(out)
        out.sort(key=lambda r: -r[0])
        return out

    # ------------------------------------------------------------------
    # 遮挡鲁棒重打分
    # ------------------------------------------------------------------
    def _tgrad_of(self, deg):
        """第 deg 张的**梯度** (幅值 + 单位方向), 懒加载。

        为什么可以懒加载而不必跟库一起落盘: 旋转是线性的, 梯度跟着模板一起转,
        所以"这一张的梯度"永远可以从**那一张自己**现算 —— 不变式不必存 360 份。
        实测一张 23×23 的图算一次约 0.1ms, 而一帧只碰得到几十个角度
        (候选池里的角度), 缓存下来之后每帧是零成本。
        """
        g = self._tgrad.get(int(deg))
        if g is not None:
            return g
        try:
            t = self._templs[int(deg) % max(1, self.count)]
            gx = cv2.Sobel(t, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(t, cv2.CV_32F, 0, 1, ksize=3)
            mag = cv2.magnitude(gx, gy)
            safe = np.maximum(mag, 1e-6)
            g = {"mag": mag, "cx": gx / safe, "cy": gy / safe}
        except Exception:
            g = {"mag": None, "cx": None, "cy": None}
        self._tgrad[int(deg)] = g
        return g

    def _robust_at(self, patch_hp, cx, cy, deg):
        """**遮挡鲁棒**的一次打分: 梯度方向一致 + 截断的像素残差。

        为什么不能继续只用"掩膜内灰度轮廓相关" (老 _masked_at):
            压上来的 NPC 图标 / 地名文字会把模板那一块像素**整片改写**。老打分
            是"掩膜内灰度的零均值相关", 遮挡物只要在掩膜里塞进一片亮结构, 就能
            把分数抬起来 —— 于是"被压住的真图标"和"压上来的假结构"分数挨得很近,
            颜色门再来误杀一刀, 这一帧就没了。
        这里换两路证据, 都是**局部**的、对"整片被改写"不敏感的:
            * 梯度方向一致 (权重 w_cos): 逐个像素比"边缘朝向"。重合物带来的
              朝向差会被直接扣分, 而它不会像灰度相关那样把分母一起改写;
            * 截断的像素残差 (权重 1-w_cos): 差得离谱的像素**按上限计损**, 不再
              线性拖累 —— 被压住的那 30% 像素最多只能把分数压到某个地板, 而
              没有遮挡的 70% 仍然说得上话。
        另外**按梯度能量加权**: 平坦区没有边缘, 方向在那儿是噪声, 不该参与投票
        (这也顺手压掉了"两片平坦区互相很像"那类假峰)。

        返回 (分数, 可见比) 或 None。可见比 = 像素真正对得上的比例, 给颜色门
        判断"这一拍是不是被压住了"用。分数与老通道同为"去均值后的相关系数"的
        量纲 ([-1, 1]), 所以下游门限不必换尺子。
        """
        try:
            if np is None or cv2 is None or patch_hp is None:
                return None
            th, tw = self.templ.shape[:2]
            h, w = patch_hp.shape[:2]
            if h < th or w < tw:
                return None
            x0 = int(round(float(cx) - tw / 2.0))
            y0 = int(round(float(cy) - th / 2.0))
            x0 = max(0, min(w - tw, x0))
            y0 = max(0, min(h - th, y0))
            sub = patch_hp[y0:y0 + th, x0:x0 + tw]
            if sub.shape[:2] != (th, tw):
                return None
            tg = self._tgrad_of(deg)
            if tg.get("mag") is None:
                return None
            if self._mask_bool is None:
                self._mask_bool = [m > 0.5 for m in self._masks]
            _i = int(deg) % max(1, len(self._mask_bool))
            mk = self._mask_bool[_i]
            # **梯度只在 sub 这一小块上算**。早期版本为了"一张帧只算一次"改成整块
            # ROI 上一个像素级迭代的 Python 循环 —— 必须整块算。这里每个候选各算
            # 一次自己的 23×23: 打分是局部的, 25 个候选多花的是 25 次 Sobel
            # (每次几十微秒), 换掉的是一万多个像素的 Python 级运算。
            # 阈值一律放在 **@(mask, 4)** 上取, 不必为了几个数复制出 n 个元素
            # 的中间数组。
            sig = max(0.6, 1.2 * float(self.scale))
            p = sub.astype(np.float32)
            p = p - cv2.GaussianBlur(p, (0, 0), sig)
            gx = cv2.Sobel(p, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(p, cv2.CV_32F, 0, 1, ksize=3)
            pmag = cv2.magnitude(gx, gy)
            n = int(mk.sum())
            if n < 8 or int(tg["mag"][mk].size) != n:
                return None
            # 两边的边缘能量都得够 —— 否则这一块本来就没有"轮廓"可言 (见
            # IconHeading.MIN_PATCH_STD / MIN_GRAD_ENERGY 的同一条理由)。
            if float(pmag[mk].mean()) < 4.0 or float(tg["mag"][mk].mean()) < 4.0:
                self.last_geom += 1
                return None
            # ① 梯度方向一致 (按能量加权)
            _cos = gx[mk] * tg["cx"][mk] + gy[mk] * tg["cy"][mk]
            np.clip(_cos, -1.0, 1.0, out=_cos)
            _w = pmag[mk] * tg["mag"][mk]
            sw = float(_w.sum())
            if sw <= 1e-6:
                return None
            cos_w = float((_cos * _w).sum() / sw)
            # ② 截断的像素残差: 差得离谱的像素按上限计损。
            #    "离谱"的尺子取平均绝对差 (稳健, 且比 percentile 便宜得多) ——
            #    这里要的是"给残差定个量纲", 不是要精确分位数。
            d = sub[mk].astype(np.float32) - self._flat[_i]
            if d.size < 8:
                return None
            ad = np.abs(d)
            mx = float(ad.mean())
            if mx <= 1e-3:
                aff = 1.0
                vis = 1.0
            else:
                _r = d / (0.5 * mx)
                _l = np.minimum(_r * _r, 4.0)
                aff = max(-1.0, min(1.0, 1.0 - float(_l.mean()) / 4.0))
                vis = float((ad <= (float(self.robust_vis) * mx + 3.0)).mean())
            wc = max(0.0, min(1.0, float(self.robust_w_cos)))
            score = wc * cos_w + (1.0 - wc) * aff
            return (float(score), float(vis))
        except Exception:
            return None

    def _gate_at(self, patch_hp, cx, cy, deg):
        """**门限专用**的两把尺子 (整块相关 / 掩膜内相关), 都算在高通那一版上。

        为什么门限和匹配要分开: 匹配要的是"分数高、位置准" —— 原图那一版明显更好
        (真实抓帧实测: 原图掩膜内相关 0.751, 高通后 0.467)。而门限要的是"像不像、
        是不是被编出来的" —— 原图下**白亮的方块和箭头在整块相关上打平** (实测地名
        文字条 0.595 顶掉真图标 0.30), 高通把低频压掉之后才分得开。
        于是: **匹配走原图, 门限走高通**。两边各自用最适合自己的那一版。

        返回 (整块相关, 掩膜内相关), 任一项算不出来给 None。
        """
        try:
            if np is None or cv2 is None or patch_hp is None:
                return (None, None)
            th, tw = self.templ.shape[:2]
            h, w = patch_hp.shape[:2]
            if h < th or w < tw:
                return (None, None)
            if self._gate_templs is None:
                self._gate_templs = [t - cv2.GaussianBlur(t, (0, 0), 1.2)
                                     for t in self._templs]
                self._gate_flat = None
            _i = int(deg) % max(1, self.count)
            gf = patch_hp - cv2.GaussianBlur(patch_hp, (0, 0), 1.2)
            res = cv2.matchTemplate(gf, self._gate_templs[_i],
                                    cv2.TM_CCOEFF_NORMED)
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            gx = int(round(float(cx) - tw / 2.0))
            gy = int(round(float(cy) - th / 2.0))
            gx = max(0, min(res.shape[1] - 1, gx))
            gy = max(0, min(res.shape[0] - 1, gy))
            coarse = float(res[gy, gx])
            # 掩膜内相关: 与 _masked_at 同一套算法, 只是模板/画面都换成高通那一版。
            if self._gate_flat is None:
                self._gate_flat = []
                for _j in range(self.count):
                    _mk = self._mask_bool[_j]
                    _v = self._gate_templs[_j][_mk].astype(np.float32)
                    if _v.size < 8:
                        _v = self._gate_templs[_j].astype(np.float32).ravel()
                    self._gate_flat.append(np.ascontiguousarray(_v - float(_v.mean())))
            sub = gf[gy:gy + th, gx:gx + tw]
            if sub.shape[:2] != (th, tw):
                return (coarse, None)
            mk = self._mask_bool[_i]
            b = self._gate_flat[_i]
            a = sub[mk].astype(np.float32)
            if a.size < 8 or b.size != a.size:
                return (coarse, None)
            a = a - float(a.mean())
            den = float(np.sqrt(float(np.dot(a, a)) * float(np.dot(b, b))))
            if den <= 1e-6:
                return (coarse, None)
            return (coarse, float(np.dot(a, b) / den))
        except Exception:
            return (None, None)

    def _score_peaks(self, patch_hp, per_angle: int = 2):
        """每张角度取**前几名峰值** —— 候选池, 不再只留每张的冠军。

        为什么要改: 老做法是"每张角度只留冠军, 再按无掩膜分数取前 32 名进决赛"。
        图标被压住时, 冠军是**压上来的那块结构**, 真图标在它自己的那些角度上
        连前几名都排不进 32 —— 于是"掩膜内重打分"这套为遮挡准备的东西从来没
        轮到过真图标。这里把每张角度的前几名都收进池子, 决赛由鲁棒分说了算。
        """
        out = []
        th, tw = self.templ.shape[:2]
        ph, pw = patch_hp.shape[:2]
        if ph < th or pw < tw:
            return out
        # **每张角度留几个峰**: 只留冠军会漏掉被压住的那个 (它常常是第二名),
        # 但也不能每张都留一堆 —— 预算 (robust_pool) 是按整帧定的, 而帧里
        # 位置数的上限是 (ph-th+1)×(pw-tw+1)。跟踪那一拍的有效位置可能只有
        # 几百个, 于是 360 张统统留第二峰 = 几乎每个位置被重复收 360 遍,
        # 决赛名单被同一个峰塞满 (现场就是"跟踪变慢"而且没变准)。
        _cap = max(1, int((ph - th + 1) * (pw - tw + 1)))
        k = max(1, min(int(per_angle), 8, _cap))
        for deg in range(self.count):
            try:
                res = cv2.matchTemplate(patch_hp, self._templs[deg],
                                        cv2.TM_CCOEFF_NORMED)
            except Exception:
                continue
            if res is None:
                continue
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            for (_sc, _px, _py) in self._peaks_of(res, k):
                out.append((float(_sc), float(_px) + tw / 2.0,
                            float(_py) + th / 2.0, int(deg)))
        self.last_ranked = len(out)
        out.sort(key=lambda t: -t[0])
        return out

    @staticmethod
    def _peaks_of(res, k):
        """一张分数图上的前 k 个**互相隔开**的峰 -> [(分, x, y), …]。

        为什么不用 np.argpartition: 全画面 (168×168, 模板 23) 的分数图有一万四千
        个位置, argpartition 一次要 2~3ms —— 乘上 360 张就是**一秒**, 直接把定位
        拖垮 (实测: 冷启动 1.4 秒)。这里改成"取最大值 -> 把它周围挖掉 -> 再取",
        k 只有个位数, 每次 argmax 几十微秒, 快一个数量级。
        挖掉的半径取模板半宽: 同一个峰的邻居不是"另一个候选", 是同一个位置。
        """
        out = []
        try:
            m = np.array(res, dtype=np.float32, copy=True)
            h, w = m.shape[:2]
            rad = max(1, min(h, w) // 2)
            for _i in range(max(1, int(k))):
                _j = int(np.argmax(m))
                _py, _px = divmod(_j, w)
                _v = float(m[_py, _px])
                out.append((_v, int(_px), int(_py)))
                if _i + 1 >= max(1, int(k)):
                    break
                y0 = max(0, _py - rad)
                y1 = min(h, _py + rad + 1)
                x0 = max(0, _px - rad)
                x1 = min(w, _px + rad + 1)
                m[y0:y1, x0:x1] = -1.0
        except Exception:
            pass
        return out

    def _masked_at(self, patch_hp, cx, cy, deg):
        """在指定位置、指定角度上打一次**掩膜内的轮廓相关系数**。

        分数语义: 把模板与画面**在掩膜内各自扣掉均值**, 再算相关系数 —— 也就是
        "这个轮廓像不像", 与那一块的亮暗、底色冷暖都无关。

        为什么不用 OpenCV 的 masked matchTemplate (TM_CCORR_NORMED):
          * 它**不扣均值** —— 掩膜里只要压进来一片亮结构 (角色图标重叠在 NPC
            图标 / 地名文字上时正是这样) 就能拿到不低的分, 真轮廓反而被比下去;
          * 每次调用有几百微秒固定开销, 于是只敢复算十来张候选 —— 而被压住的
            那个**真**图标在"无掩膜整块相关"的排名里早就掉到十几名开外, 根本
            轮不到进复算名单, 分数再准也没用。
        自己按掩膜取像素算只要几十微秒, 于是 mask_topk 从 12 提到 32: 让被压住
        的真图标有机会进决赛, 而且决赛用的就是"轮廓分数"。
        """
        try:
            if np is None:
                return None
            th, tw = self.templ.shape[:2]
            h, w = patch_hp.shape[:2]
            if h < th or w < tw:
                return None
            x0 = int(round(float(cx) - tw / 2.0))
            y0 = int(round(float(cy) - th / 2.0))
            x0 = max(0, min(w - tw, x0))
            y0 = max(0, min(h - th, y0))
            sub = patch_hp[y0:y0 + th, x0:x0 + tw]
            if sub.shape[:2] != (th, tw):
                return None
            if self._mask_bool is None:
                self._mask_bool = [m > 0.5 for m in self._masks]
            _i = int(deg) % max(1, len(self._flat))
            mk = self._mask_bool[_i]
            b = self._flat[_i]
            a = sub[mk].astype(np.float32)
            if a.size < 8 or b.size != a.size:
                return None
            a = a - float(a.mean())
            den = float(np.sqrt(float(np.dot(a, a)) * float(np.dot(b, b))))
            if den <= 1e-6:
                return None            # 那一块是平的 -> 没有"轮廓"可言, 不算分
            return float(np.dot(a, b) / den)
        except Exception:
            return None

    def _roi(self, gray, prior_xy, radius_px):
        """空间搜索窗口。prior 有效就裁一小块, 否则整帧。"""
        th, tw = self.templ.shape[:2]
        fh, fw = gray.shape[:2]
        if prior_xy is None:
            return gray, 0, 0
        r = int(radius_px) if radius_px else int(self.track_radius)
        if r <= 0:
            return gray, 0, 0
        oh = min(fh, th + 2 * r)
        ow = min(fw, tw + 2 * r)
        try:
            cx, cy = float(prior_xy[0]), float(prior_xy[1])
        except Exception:
            return gray, 0, 0
        x0 = int(round(cx - ow / 2.0))
        y0 = int(round(cy - oh / 2.0))
        x0 = max(0, min(fw - ow, x0))
        y0 = max(0, min(fh - oh, y0))
        return gray[y0:y0 + oh, x0:x0 + ow], x0, y0

    def locate_top(self, frame_bgr, want: int = 12, prior_xy=None,
                   radius_px=None):
        """全 360 张比一遍, 返回前 want 个**位置互不相邻**的候选。

        给 IconChannel 的「多候选 + 颜色门」用: 那张图要的是若干个**互相隔开**的
        峰去逐个核验, 而不是同一个峰的 12 个邻居。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return []
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return []
            roi, x0, y0 = self._roi(g, prior_xy, radius_px)
            patch = self._highpass(roi)
            th, tw = self.templ.shape[:2]
            if self.robust:
                # 候选池每张角度只留冠军 (整帧搜索最多几千个位置, 全画面重打分
                # 太贵), 但**排序换成鲁棒分** —— 被压住的真图标在"谁排前面"这件
                # 事上要被算进去, 而不是靠"分数最高的那几个"分配名额。
                ranked = self._score_peaks(patch, per_angle=1)
                if not ranked:
                    return []
                scored = []
                for (sc, cx, cy, deg) in ranked[:int(self.robust_pool)]:
                    mv = self._robust_at(patch, cx, cy, deg)
                    self.last_masked += 1
                    if mv is None:
                        continue
                    rob, vis = mv
                    sel = (self.robust_alpha * rob
                           + (1.0 - self.robust_alpha) * float(sc))
                    scored.append((float(sel), float(cx), float(cy), int(deg),
                                   float(rob)))
                if not scored:
                    return []
                scored.sort(key=lambda t: -t[0])
                cands = [(t[1], t[2], t[3], t[0]) for t in scored]
            else:
                ranked = self._score_all(patch)
                if not ranked:
                    return []
                # **统一成 (cx, cy, deg, 分)**: _score_all 给的是 (分, cx, cy, deg)。
                # 少这一次重排, 下面那个 for 会按"分当 x、角度当分"去挑候选 ——
                # 老通道于是整帧都挑不出东西来 (实测: 老路召回 0%, 而 locate
                # 单独调它明明是对的)。
                cands = [(float(t[1]), float(t[2]), int(t[3]), float(t[0]))
                         for t in ranked]
            picks = []
            for (cx, cy, deg, sc) in cands:
                if len(picks) >= max(1, int(want)):
                    break
                fx, fy = cx + x0, cy + y0
                if any(math.hypot(fx - p[0], fy - p[1]) < tw * 0.5
                       for p in picks):
                    continue
                picks.append((fx, fy, deg, sc))
            return picks
        except Exception:
            return []

    def locate(self, frame_bgr, prior_xy=None, prior=None,
               search_deg=None, radius_px=None):
        """帧内找图标: 返回 (x, y, theta_rad, score) 或 None。

        prior / search_deg 收下但只当**空间**窗口的线索, 不缩减角度 —— 角度永远
        是 360 张全比 (见类文档)。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            roi, x0, y0 = self._roi(g, prior_xy, radius_px)
            patch = self._highpass(roi)
            best = None
            self.last_masked = 0
            self.last_robust = []
            self.last_geom = 0
            if self.robust:
                # ── 遮挡鲁棒重打分 ────────────────────────────────────────────
                # 候选池不再"每张角度只留冠军、按无掩膜分数取前 mask_topk 名":
                # 那个前 32 名里坐着的常常是**压上来的那块结构**, 而被压住的真
                # 图标早就掉出 32 名开外, 永远轮不到"掩膜内重打分"。这里每张
                # 角度都留前几名, 决赛名额按**鲁棒分**(梯度方向 + 截断残差) 排。
                ranked = self._score_peaks(patch, per_angle=1)
                if not ranked:
                    return None
                _rmin = float(self.min_score) * float(self.robust_min_frac)
                # 池子是按"每张角度留几个峰"拼出来的, 同一个真实位置会在很多张角度
                # 上重复出现 (它本来就在那儿)。**先去重再打分**:
                #   * 半径取模板半宽 —— 比这更近的两个候选选出来的像素块几乎重合,
                #     在位置上等价, 留着只是让决赛名单被同一个峰塞满;
                #   * 每个位置保留**若干张不同的角度** (不是只留一张): 冠军位置
                #     常常来自"刚好和背景对上"的那张角度, 只留它就把真角度丢了 ——
                #     实测同一帧两次跑出来的读数会因此不一样;
                #   * 位置去重后按位置整批打分, sub 的梯度只算一次。
                # (tw 在这里就得取: 老的 else 分支是在下面才取的 —— 少了这一行,
                #  异常会被 locate 最外层那个 except 吞掉, 表现就是"图标一个都认
                #  不出来了", 而计数器全是 0, 界面上完全看不出原因。)
                tw = self.templ.shape[1]
                _near = float(tw) * 0.5
                # **跨角度一致性的容忍窗**: 与 locate 下面那一段的老约定一致
                # (±2px, 真图标的外观随角度连续变化, 峰值位置几乎是同一个点)。
                _sup_r = min(3.0, _near)
                _ags = max(1, int(self.robust_angles))
                _spots = []
                for _t in ranked:
                    _x, _y = float(_t[1]), float(_t[2])
                    if any(math.hypot(_x - _s[0], _y - _s[1]) < _near
                           for _s in _spots):
                        continue
                    _spots.append([_x, _y, [], 0])
                    if len(_spots) >= int(self.robust_spots):
                        break
                # 每个位置挂上"和它自己同一张角度"的前几张 —— 位置去重了, 角度
                # 不能只留一张: 冠军位置常常来自"刚好和背景对上"的那张角度。
                for _t in ranked:
                    _x, _y = float(_t[1]), float(_t[2])
                    for _s in _spots:
                        _d = math.hypot(_x - _s[0], _y - _s[1])
                        if _d >= _near:
                            continue
                        # **几何支持票**: 有多少张不同的角度在同一个位置上给峰。
                        # 这就是下面「跨角度一致性」要数的那个数 —— 去重的时候
                        # 顺手数掉, 否则"位置去重"会把这条判据赖以成立的多样性
                        # 一起丢掉 (实测: 真图标那个位置只剩 2 张角度, 判据要 2 张
                        # 才过, 而它自己占掉一张 -> 真图标被自己的判据否掉)。
                        if _d < _sup_r:
                            _s[3] += 1
                        if len(_s[2]) < _ags:
                            _s[2].append((float(_t[0]), int(_t[3])))
                        break
                # 每个 (位置, 角度) 算一次鲁棒分, **算过的存下来** —— 朝向先验那段
                # 还要用同一批读数, 不能重算 (重算一次就是几百微秒 × 几十个)。
                _pairs = []
                for _s in _spots:
                    _cx, _cy = float(_s[0]), float(_s[1])
                    for (_sc0, _deg0) in _s[2]:
                        mv = self._robust_at(patch, _cx, _cy, _deg0)
                        self.last_masked += 1
                        if mv is None:
                            continue
                        rob, vis = mv
                        self.last_robust.append((float(rob), float(vis),
                                                 _cx, _cy, int(_deg0)))
                        _pairs.append((float(rob), float(vis), float(_sc0),
                                       _cx, _cy, int(_deg0), int(_s[3])))
                if not _pairs:
                    return None
                # ── 朝向先验: 只在"角度证据本身不可信"时参与 ──────────────────
                # 位置≥99% 能锁住, 但遮挡改写的正是**形状** —— 形状是解朝向的唯一
                # 依据, 所以被压住的那几帧角度可以翻几十度。判据取两条, 任一条成立
                # 才启用: 冠军可见比低 (图标被挡住) / 冠军与亚军的分数差小 (证据
                # 本身分不出胜负)。干净帧两条都不成立 -> 逐字节保持原行为。
                _use_prior = False
                if prior is not None and float(self.robust_angle_prior_w) > 0.0:
                    try:
                        _v0 = max(float(t[1]) for t in _pairs)
                        _srt = sorted((float(t[0]) for t in _pairs), reverse=True)
                        _m = ((_srt[0] - _srt[1]) if len(_srt) > 1
                              else float("inf"))
                        # 分数差取**相对**判据 (与分数同量纲): 干净帧上冠军与亚军
                        # 差 0.08 看着小, 但那已经是"这一块确实像它"的水平; 而遮挡
                        # 帧上的 0.08 意味着两个角度几乎打平。绝对阈值分不开这两者。
                        _lim = (float(self.robust_angle_margin)
                                * max(abs(float(_srt[0])), 0.05))
                        _use_prior = (_v0 < float(self.robust_vis_lo)
                                      or _m < _lim)
                    except Exception:
                        _use_prior = False
                    self.last_prior_used = bool(_use_prior)
                _ranked = []
                for (_rob, _vis, _sc0, _cx, _cy, _deg0, _sup) in _pairs:
                    sel = (self.robust_alpha * _rob
                           + (1.0 - self.robust_alpha) * float(_sc0))
                    if _rob < _rmin and _sc0 < _rmin:
                        continue    # 两路都差 -> 连决赛都不进
                    _ranked.append((float(sel), float(_rob), float(_vis),
                                    float(_sc0), float(_cx), float(_cy),
                                    int(_deg0), int(_sup)))
                if not _ranked:
                    return None
                # 朝向先验只做**并列区内的仲裁**, 不当分数用:
                #   早期做法是把 w·cos(角度−先验) 直接加到分数上再排序。实测那会
                #   把"本拍本来略强、但离先验远"的那个角度顶掉, 换上一个分数更低
                #   的候选 —— 而它过不了后面 min_score 那道门, 于是**干净帧的召回
                #   从 100% 掉到 71%**。现在只在"与最高分相差不超过这一档"的并列区
                #   里比较, 且比较的是 cos 值 (量纲与分数无关), 冠军的分数一分不减。
                if _use_prior:
                    _ranked.sort(key=lambda t: -t[0])
                    _top = float(_ranked[0][0])
                    _band = (float(self.robust_angle_margin)
                             * max(abs(_top), 0.05))
                    _head = [t for t in _ranked if float(t[0]) >= _top - _band]
                    _tail = _ranked[len(_head):]

                    def _pkey(t):
                        try:
                            return -math.cos(abs(wrap_angle(
                                math.radians(float(t[6])) - float(prior))))
                        except Exception:
                            return 0.0

                    _head.sort(key=_pkey)
                    _ranked = _head + _tail
                else:
                    _ranked.sort(key=lambda t: -t[0])
                # 下面「跨角度一致性」要在**同一套度量**上数票: 老通道数的是
                # 无掩膜相关, 这里换成决赛分 (鲁棒分混一点老分)。两个量纲混着数
                # 会把真图标判成"旁边几档都不认" (它旁边几档的**鲁棒分**才高)。
                ranked = [(float(t[0]), float(t[4]), float(t[5]), int(t[6]))
                          for t in _ranked]
                # **元组是 8 个, 只解前 7 个**: 第 8 个是几何支持票数。写成 7 个目标
                # 收 8 个值会抛 ValueError, 而它会被 locate 最外层那个 except 吞掉
                # —— 表现就是"图标一个都认不出来", 计数器还都正常 (实测踩过)。
                _champ_sup = int(_ranked[0][7])
                sel, rob, vis, sc, cx, cy, deg = _ranked[0][:7]
                # **别"编一个出来"** (实测踩过): 画面里根本没有图标时, 背景纹理
                # 也能在个别角度上凑出漂亮的方向一致分 (实测: 7 帧全误报, 鲁棒分
                # 0.41 比真图标被压住时还高) —— 只按鲁棒分收下, "丢帧"这件事就再也
                # 不会发生, 而脱困/放弃那几段逻辑全靠"丢了多久"。所以冠军位置的
                # **粗扫分**仍然要过老通道那道门, 鲁棒分只负责"挑哪个位置"。
                # 换句话说: 鲁棒分解决"在哪儿", min_score 仍然守着"像不像"。
                # 门限用**高通那一版**算: 原始灰度下"白亮的方块"和"白亮的箭头"在
                # 整块相关上打平 (实测: 地名文字条 0.595 把真图标顶掉, 而真图标在
                # 同一帧只有 0.30), 高通压掉低频之后才是"形状像不像"。匹配与报分
                # 继续走原图 (那一版分数高得多, 见 icon360_load 的实测)。
                _ns = float(self.min_score)
                _gsc, _gmasked = self._gate_at(patch, cx, cy, deg)
                self.last_masked += 1
                _ncc_ok = (_gsc is not None
                           and _gsc >= _ns * float(self.robust_ncc_frac))
                if _gmasked is not None and float(_gmasked) >= _ns:
                    # 扣掉掩膜之后它仍然像自己 —— 这正是"图标被压住"该有的样子
                    # (压上来的那块像素在掩膜外/边缘, 掩膜内那 70% 还是它)。
                    _ncc_ok = True
                    sc = max(float(sc), float(_gmasked))
                if (float(sel) < _ns * float(self.robust_min_frac) or not _ncc_ok):
                    # 两条都不过 -> 这一拍认输比认错好 (认错要等 _hold_if_unproven
                    # 去兜, 那时位置已经在漂了)。
                    return None
                # 报出去的分数用**决赛分** (鲁棒 + 一点老分): 下游的门限
                # (icon_min_score / 颜色门里的 0.85·最近读数) 是按"去均值相关系数"
                # 这个量纲标定的, 直接报原始鲁棒分会让量纲整体平移。
                sc = float(sel)
            else:
                ranked = self._score_all(patch)
                if not ranked:
                    return None
                self.last_robust = []
                if self.full_mask:
                    # 最严格: 360 张全部带掩膜重算 (慢, 由调用方决定要不要开)
                    for (sc, cx, cy, deg) in ranked:
                        mv = self._masked_at(patch, cx, cy, deg)
                        self.last_masked += 1
                        if mv is None:
                            continue
                        cand = (float(mv), cx, cy, deg)
                        if best is None or cand[0] > best[0]:
                            best = cand
                elif self.mask_topk > 0:
                    floor = max(float(self.min_score), ranked[0][0] - 0.25)
                    for (sc, cx, cy, deg) in ranked[:self.mask_topk]:
                        if sc < floor:
                            break
                        mv = self._masked_at(patch, cx, cy, deg)
                        self.last_masked += 1
                        if mv is None:
                            continue
                        cand = (float(mv), cx, cy, deg)
                        if best is None or cand[0] > best[0]:
                            best = cand
                if best is None:
                    sc, cx, cy, deg = ranked[0]
                    best = (float(sc), cx, cy, deg)
                sc, cx, cy, deg = best
                # **自洽门** (两支通道共用): 细扫用的是"掩膜内灰度相关", 而它在
                # "白亮的方块"上也能有 0.4~0.55 (实测: 没有图标的画面里, 地名文字条
                # 掩膜内拿到 0.545) —— 于是那种帧会被当成"找到了", 而脱困/放弃那几段
                # 逻辑全靠"丢了多久", 永远不触发。整块相关在**高通那一版**上分得开
                # (同一条文字条只有 0.20): 压掉低频之后, "方块"和"箭头"才真的不同。
                _nsf = float(self.min_score)
                _gsc, _gmasked = self._gate_at(patch, cx, cy, deg)
                self.last_masked += 1
                _ok = (_gsc is not None
                       and _gsc >= _nsf * float(self.robust_ncc_frac))
                if not _ok and _gmasked is not None and float(_gmasked) >= _nsf:
                    _ok = True
                    sc = max(float(sc), float(_gmasked))
                if not _ok or float(sc) < _nsf:
                    return None
            # ── 跨角度一致性 (位置投票) ────────────────────────────────────
            # 真图标在相邻的十来张角度上都能在**同一个位置**拿到几乎一样的高分
            # (外观随角度连续变化); 而"和路标边缘对齐"的假峰只在个别角度成立 ——
            # 它赢在"某一档刚好更贴合", 输在"旁边几档都不认"。
            # 判据不需要任何标定: 数一数有几张角度在同一个位置附近给出接近的分。
            # 已经压着图标 (有先验) 时这条能挡住"顺着路标滑过去"的第一步 ——
            # 那一步正是后面一路走错的起点。
            self.last_support = 0
            if self.robust:
                # 鲁棒这一路: 票是**去重的时候顺手数好的** —— 有多少张不同的角度
                # 在冠军位置附近给峰 (见上面 _spots 的第四个元素)。不能再拿"决赛
                # 名单里的分数"去数票: 那张名单每个位置最多留两张角度, 于是"自己
                # 占掉一张"之后**永远只有一票**, 判据必然不过 —— 真图标会被自己
                # 的判据否掉 (实测就是这样: 位置分 0.81, 却报"没找到")。
                self.last_support = int(_champ_sup)
                # 票数下限: angle_support (老判据, 2 票) 只够挡"个别角度刚好对上",
                # 挡不住"背景纹理在几十张角度上都指着同一块" —— 实测**画面里没有
                # 图标**时, 背景能凑出 29 票的假峰, 而真图标是 47 票。所以这里
                # 另给一档下限 (0 = 只用老判据)。
                if self.last_support < max(int(self.angle_support),
                                           int(self.robust_support_min)):
                    return None
            elif self.angle_support > 0:
                try:
                    # **参照分必须取"无掩膜那一轮里冠军角度的分"**: 上面若走了带掩膜
                    # 复算, sc 是另一套度量 (TM_CCORR_NORMED), 与 ranked 里的分数
                    # 不是一个尺度 —— 拿它当门槛会把所有角度都判成"不够高", 于是
                    # 明明认到了也返回"没找到"。
                    _ref = float(sc)
                    for (sc2, cx2, cy2, deg2) in ranked:
                        if int(deg2) == int(deg):
                            _ref = float(sc2)
                            break
                    for (sc2, cx2, cy2, deg2) in ranked:
                        if int(deg2) == int(deg):
                            continue
                        if float(sc2) < _ref - 0.10:
                            break      # ranked 按分数降序 -> 后面只会更低
                        if math.hypot(float(cx2) - cx, float(cy2) - cy) <= 2.0:
                            self.last_support += 1
                    if self.last_support < self.angle_support:
                        return None
                except Exception:
                    pass
            # ── 亚像素: 在冠军那一张的分数峰上做抛物线拟合 ──────────────────
            # 图标在帧里只有一二十个像素, 整数峰值自带 ±0.5 像素的抖动。而
            # "1 个实时像素 = 1.43 个地图像素" (比例 0.70 时) —— 这点抖动换算过去
            # 就是 ±0.7 个地图像素, 实际场景里是**半米到一米**。用户正是拿这个
            # 坐标去「在此加目标点」的, 所以这里值得多花一次 matchTemplate。
            # 注意: 这里**不能**用 playback 那边的 _b() —— 它不在本模块里, 抛出的
            # NameError 会被下面那层 try 吞掉, 表现成"图标突然一个都认不出来了"。
            try:
                _sub_on = bool((self.st or {}).get("icon_subpixel", True))
            except Exception:
                _sub_on = True
            if _sub_on:
                try:
                    # **这两个必须在这里取**: 亚像素要用它们把"峰的位置"换算成
                    # 模板索引。少了这一行, 整段会被下面的 except 吞掉 ——
                    # 表现就是"亚像素精修一直没生效", 而界面上完全看不出来
                    # (图标位置永远只有整数精度: ±0.5 实时像素 ≈ 地图上 0.7 px)。
                    th, tw = self.templ.shape[:2]
                    _res = cv2.matchTemplate(patch, self._templs[deg],
                                             cv2.TM_CCOEFF_NORMED)
                    _res = np.nan_to_num(_res, nan=-1.0, posinf=-1.0,
                                         neginf=-1.0)
                    _ix = int(round(cx - tw / 2.0))
                    _iy = int(round(cy - th / 2.0))
                    # 峰贴在最外一圈时不做拟合 (抛物线要左右/上下各一格邻居)
                    if (0 < _ix < _res.shape[1] - 1
                            and 0 < _iy < _res.shape[0] - 1):
                        _fx, _fy = _subpixel_peak(_res, _ix, _iy)
                        cx, cy = float(_fx) + tw / 2.0, float(_fy) + th / 2.0
                except Exception:
                    pass
            return (float(cx) + x0, float(cy) + y0,
                    _icon360_heading(float(deg)), float(sc))
        except Exception:
            return None

    def angle(self, frame_bgr, prior=None, search_deg=None):
        """图标在画面正中时只解朝向 (与 IconHeading.angle 同语义)。

        **仍然是 360 张全比** —— 这里最容易被顺手优化成「只在上一拍附近找」,
        而急转时正是它最先出错的地方。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            th, tw = self.templ.shape[:2]
            fh, fw = g.shape[:2]
            x0 = max(0, min(fw - tw, fw // 2 - tw // 2))
            y0 = max(0, min(fh - th, fh // 2 - th // 2))
            ranked = self._score_all(self._highpass(g[y0:y0 + th, x0:x0 + tw]))
            if not ranked:
                return None
            sc, _px, _py, deg = ranked[0]
            if float(sc) < float(self.min_score):
                return None
            return (_icon360_heading(float(deg)), float(sc))
        except Exception:
            return None


def decode_icon_quads(pngs, degrees=None):
    """[(朝向°, PNG 字节), ...] -> [(朝向°, 灰度, 掩膜), ...] (解不开的丢掉)。

    给"四个朝向各抠一张"那条路用 (见 pathfinder_playback.IconChannel):
    数据在卡片参数 / .pfz 侧车文件里, 这里只负责把它们解成匹配器能吃的形状。
    """
    out = []
    for i, item in enumerate(pngs or []):
        try:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                deg, png = float(item[0]), item[1]
            else:
                png = item
                deg = float((degrees or [])[i]) if degrees and i < len(degrees) \
                    else 0.0
            dec = decode_icon_template(png) if png else None
            if dec is None or dec[0] is None or dec[1] is None:
                continue
            out.append((float(deg) % 360.0, dec[0], dec[1]))
        except Exception:
            continue
    return out


def make_icon_matcher(icon_png, bank_dir=None, min_score: float = 0.30,
                      settings=None, verbose_log=None, quads=None):
    """按当前设定造一个角色图标匹配器。

    **默认返回 `IconNCC`** —— 掩膜内零均值归一化相关, 与「图片识别」卡片同一
    把尺子。现场报告: 同一张模板放进图片识别卡片里 100% 找得到 (相似度 70%+),
    而旧的 360° 库 / IconHeading 通道经常抓不到、甚至给一个分数很高的错位置。
    只有显式设 icon_engine=legacy 时才退回旧的两条路 (对照 / 排查用)。

    旧的两条路仍然保留:
      有 360° 图标库 -> Icon360   (逐张比 360 个朝向)
      没有库         -> IconHeading (现场按 coarse 度抽稀 + 局部精修)
    返回 None 表示模板与库都不可用。
    """
    st = settings if isinstance(settings, dict) else {}

    def _s(key, dflt):
        try:
            v = st.get(key)
            return dflt if v is None else v
        except Exception:
            return dflt

    # ---- 首选: 与「图片识别」同一把尺子 (掩膜内零均值归一化相关) ----------
    # 引擎默认走这一条。icon_engine="legacy" 可以整条退回旧通道 (Icon360 /
    # IconHeading), 只用于对照与排查 —— 旧通道的粗扫/精修是两把不同的尺子,
    # 现场形态「图标压在地图标示上」正是它抓不到、抓错的那一类。
    if str(_s("icon_engine", "ncc") or "ncc").lower() != "legacy":
        _tpl = None
        _msk = None
        try:
            _dec = decode_icon_template(icon_png) if icon_png else None
            if _dec is not None:
                _tpl, _msk = _dec[0], _dec[1]
        except Exception:
            _tpl, _msk = None, None
        if (_tpl is None or _msk is None) and bank_dir:
            # 「库还在、模板 PNG 丢了」那条路: 库里那张彩色参照图就是模板。
            try:
                _pair = icon360_angle0(bank_dir)
                if _pair is not None:
                    _tpl = to_gray_bgr(_pair[0])
                    _msk = (_pair[1] >= 128).astype(np.uint8) * 255
            except Exception:
                _tpl, _msk = None, None
        # 四朝向锚点 (用户按 正北/正东/正南/正西 各抠一张): 有就用"真实形状 + 残余
        # 旋转"生成 360° 模板, 没有就是老的单模板刚体旋转 (逐字节不变)。
        _anch = []
        if quads:
            try:
                _anch = decode_icon_quads(quads)
            except Exception:
                _anch = []
        if _tpl is not None and _msk is not None:
            try:
                ic = IconNCC(
                    _tpl, _msk,
                    # **不套用调用方那个 min_score**: 它是给旧尺子 (梯度方向
                    # 余弦) 标定的, 搬到新尺子上等于把门开到什么都收。新尺子
                    # 有自己的默认, 由 icon_ncc_min_score 覆盖。
                    min_score=st.get("icon_ncc_min_score"),
                    angle_step=float(_s("icon_ncc_angle_step",
                                        ICON_NCC_ANGLE_STEP) or 0.0),
                    fine_step=float(_s("icon_ncc_fine_step",
                                       ICON_NCC_FINE_STEP) or 0.0),
                    upscale=int(_s("icon360_upscale", 1) or 1),
                    search_px=int(_s("icon_ncc_search_px", 2) or 2),
                    settings=st, anchors=_anch)
                if ic.ok:
                    ic.engine_label = (
                        "掩膜内相关 (与图片识别同一把尺子): 模板 %dx%d, "
                        "掩膜 %d 像素, 角度 %.1f 度 / 精修 %.2f 度, 门限 %.2f"
                        % (ic.templ.shape[1], ic.templ.shape[0],
                           int(ic.mask.sum()), ic.coarse, ic.fine,
                           ic.min_score))
                    if getattr(ic, "_anchors", None):
                        # 用户要的"判断有没有形变": 四张抠图的**宽高比**一摆出来,
                        # 形变有没有、有多大, 一眼就是答案 (刚体旋转的比例恒定)。
                        _shapes = []
                        for (_d, _g, _m) in ic._anchors:
                            _ys, _xs = np.nonzero(_m > 0.5)
                            if _ys.size:
                                _w = float(_xs.max() - _xs.min() + 1)
                                _h = float(_ys.max() - _ys.min() + 1)
                                _shapes.append("%d°:%.2f" % (int(_d), _w / max(1.0, _h)))
                        ic.engine_label += (
                            "; **四朝向真实形状** %d 张 (宽高比 %s) —— 360° 模板按"
                            "实测形状生成 (锚点 + 残余旋转), 不再拿一张硬转"
                            % (len(ic._anchors), " / ".join(_shapes) or "-"))
                    if verbose_log:
                        verbose_log("图标通道: " + ic.engine_label)
                    return ic
            except Exception:
                pass
    if bank_dir:
        bank = icon360_load(bank_dir, verbose_log=verbose_log,
                            hp_sigma=st.get("icon360_hp_sigma", 0.0) or 0.0)
        if bank is not None:
            try:
                ic = Icon360(bank, min_score=min_score,
                             upscale=int(_s("icon360_upscale", 1) or 1),
                             full_mask=bool(_s("icon360_full_mask", False)),
                             mask_topk=int(_s("icon360_mask_topk", 32) or 0),
                             track_radius=int(_s("icon360_track_radius", 16) or 16),
                             angle_support=int(_s("icon_angle_support", 2) or 0),
                             settings=st)
                if ic.ok:
                    return ic
            except Exception:
                pass
    dec = decode_icon_template(icon_png) if icon_png else None
    if dec is None:
        return None
    try:
        ic = IconHeading(dec[0], dec[1], min_score=min_score, settings=st)
        return ic if ic.ok else None
    except Exception:
        return None


# ==========================================================================
# 角色图标定位 —— 与「图片识别」同一把尺子
# ==========================================================================

# 新尺子 (掩膜内零均值归一化相关) 与旧尺子 (梯度方向余弦) **量纲不同**, 阈值不能
# 互相套用。实测同一帧、同一张真机模板: 旧通道真图标 0.43 / 假目标 0.29; 新通道
# 真图标 0.95 上下, 而"轮廓像但根本不是它"的东西只有 0.5~0.65。把旧默认
# (0.30 / 0.35) 直接搬到新尺子上 = 门形同虚设, 所以新通道有自己的下限
# (可由 icon_ncc_min_score 覆盖)。
ICON_NCC_MIN_SCORE = 0.55
ICON_NCC_ANGLE_STEP = 5.0      # 粗扫角度步长 (度)
ICON_NCC_FINE_STEP = 1.0       # 冠军角度附近的精修步长 (度)


class IconNCC:
    """角色图标定位: **与「图片识别」同一把尺子** —— 掩膜内零均值归一化相关。

    为什么另起一个类 (而不是继续修 IconHeading / Icon360)
    ====================================================
    现场报告: 同一张角色图标模板, 「图片识别」卡片在同一个画面里 100% 找得到
    (相似度 70%+), 而 3D 寻路的 获取角色当前位置 / 规划预览 / 回放 经常抓不到,
    甚至给出一个「完全错了」却分数很高的位置。

    两者的差别只有一个词: **掩膜**。

      图片识别 (worker/shibiecesi/image_test._match_templates -> _x34dc):
          掩膜内零均值归一化相关 (Pearson)。掩膜外的像素**既不进分子也不进分母**
          —— 模板矩形里那一圈背景是什么, 与分数无关。

      旧通道 (IconHeading.locate / Icon360):
          粗扫是**无掩膜**的 cv2.matchTemplate(TM_CCOEFF_NORMED) —— 模板矩形里
          掩膜外那一圈**照样参与**归一化; 精修又换成**梯度方向余弦**, 与粗扫不是
          同一个度量, 而精修只能在粗扫挑走的峰 ±coarse 度 / ±search_px 里找。
          于是「粗扫挑错」= 整帧搜错, 而且返回的分数看着还不低。

    现场形态「图标与附近地图标示重叠, **但图标在上**」正好打在旧通道的软肋上:
    图标自己是完整的, 被改写的是它**外接矩形里**的那一圈 (地名文字 / NPC 图标 /
    商人图标) —— 那一圈在无掩膜相关里照样参与归一化, 真位置的分数被背景拖下去,
    冠军让给一块干净的地方。新通道对那一圈**完全免疫**。

    这里把粗扫与精修合成一件事: 全角度都用同一个掩膜内相关打分, 冠军就是冠军,
    不再有「粗扫挑走」这个环节; 位置直接取分数图的峰 (亚像素抛物线拟合), 所以
    「分数高」与「位置对」永远是同一件事。

    量纲与图片识别**完全一致**: 同一帧、同一张模板, 这里报的分数就是那张卡片上
    的「相似度」。阈值这件事因此不需要各自标定。

    性能: 帧侧的两个数组每帧只算一次, 每个角度 3 次 matchTemplate(TM_CCORR)。
    旧通道那一大段 Python 逐候选精修 (每个候选一次全角度扫描 + ±2 像素梯度相关)
    与「粗扫挑错 -> 认输 -> 全画面重搜 12 个候选」的连锁反应都不再有。
    """

    def __init__(self, template_gray, mask=None, min_score=None,
                 angle_step: float = ICON_NCC_ANGLE_STEP,
                 fine_step: float = ICON_NCC_FINE_STEP,
                 upscale: int = 1, search_px: int = 2, settings=None,
                 anchors=None):
        """anchors: [(朝向角度°, 灰度模板, 掩膜), ...] —— **四个朝向的真实抠图**。

        为什么要有它 (用户的原话): "这款 2D 游戏里, 角色前后左右不同朝向的图标
        会被**拉伸变形**, 而我只抠了正北一张, 拿它旋转生成的 360° 模板对不上
        实际的图标"。用户量到的证据也是真的: 同一枚箭头, 朝北那帧的包围盒是
        15x7, 转过去之后是 9x9 —— 刚体旋转给不出这个 (它只会把 15x7 变成 7x15)。

        这一层做的就是"用实测形状生成 360° 模板", 而不是"拿一张图硬转":
          * 每个锚点用它**自己那张**真实抠图, 覆盖它附近的角度区间;
          * 锚点之间的角度用"最近锚点 + 残余角度"旋转补齐 (残余 ≤ 45°);
          * 于是**形变是被真实形状带着走的** —— 90° 那个朝向上的模板就是用户
            抠的那张 9x9, 而不是从 15x7 硬转出来的。
        anchors=None (默认) 时逐字节回到老行为 (单模板刚体旋转)。
        """
        self.ok = False
        self.st = dict(settings or {}) if isinstance(settings, dict) else {}
        # IconChannel 用这个标志决定"全画面搜索"的收尾走哪一段:
        # True = 「多候选 (locate_top) + 颜色门」。新通道本来就只有一套度量,
        # 走那一段最省事也最合理 (另一段自己用无掩膜相关凑峰, 正是要淘汰的做法)。
        self.is_icon360 = True
        self.engine_label = ""
        # 见 pathfinder_playback.IconChannel._gate 的说明: 新的度量干净帧就顶到
        # 0.99, 用"相对最近读数 0.70"这种门会把一半遮挡帧否掉, 而这道门要防的
        # 故障 (粗扫挑错、精修救不回来) 在新通道里根本不存在 —— 分数够不够由
        # min_score 一道门管。0 = 把相对分数门关掉。
        self.gate_score_frac = 0.0
        self.count = 1
        self.scale = 1
        self.search_px = max(0, int(search_px))
        self.coarse = max(0.5, float(angle_step))
        self.fine = max(0.25, float(fine_step))
        self.min_score = float(ICON_NCC_MIN_SCORE if min_score is None
                               else min_score)
        self.templ = None
        self.mask = None
        self._rot_cache = {}
        try:
            if template_gray is None or _HAS_CV is False or np is None:
                return
            t = template_gray
            if getattr(t, "ndim", 2) == 3:
                t = to_gray_bgr(t)
            if t is None:
                return
            t = t.astype(np.float32) * (1.0 / 255.0)
            if t.shape[0] < 6 or t.shape[1] < 6:
                return
            if mask is None:
                return
            m = mask
            if getattr(m, "ndim", 2) == 3:
                m = to_gray_bgr(m)
            if m is None:
                return
            if m.shape[:2] != t.shape[:2]:
                m = cv2.resize(m.astype(np.float32),
                               (t.shape[1], t.shape[0]),
                               interpolation=cv2.INTER_NEAREST)
            m = (m.astype(np.float32) > 0.5).astype(np.float32)
            if float(m.sum()) < 16.0:
                return
            # **掩膜外一律清零** —— 这一行就是新旧两把尺子的分水岭。留着它, 模板
            # 矩形里那一圈背景就会跟着模板一起转、一起进归一化, 那正是"抓不到 /
            # 抓错"的来源; 清掉之后它既进不了分子也进不了分母。
            sel = (m > 0.5)
            t = np.where(sel, t - float(t[sel].mean()), 0.0).astype(np.float32)
            _s = max(1, min(6, int(upscale or 1)))
            if _s > 1:
                t = cv2.resize(t, None, fx=float(_s), fy=float(_s),
                               interpolation=cv2.INTER_CUBIC)
                m = cv2.resize(m, None, fx=float(_s), fy=float(_s),
                               interpolation=cv2.INTER_NEAREST)
                m = (m > 0.5).astype(np.float32)
                t = np.where(m > 0.5, t, 0.0).astype(np.float32)
                self.scale = _s
            self.templ = np.ascontiguousarray(t)
            self.mask = np.ascontiguousarray(m)
            self._anchors = []
            try:
                for (_deg, _g, _mk) in (anchors or []):
                    if _g is None or _mk is None:
                        continue
                    _g2 = np.asarray(_g, np.float32)
                    _m2 = np.asarray(_mk, np.float32)
                    if _g2.ndim == 3:
                        _g2 = to_gray_bgr(_g2)
                    if _g2 is None:
                        continue
                    if _m2.ndim == 3:
                        _m2 = to_gray_bgr(_m2)
                    if _m2 is None or _m2.shape[:2] != _g2.shape[:2]:
                        continue
                    self._anchors.append((float(_deg) % 360.0, _g2, _m2))
                if self._anchors:
                    self._build_anchor_canvas(int(_s))
            except Exception:
                self._anchors = []
            self.ok = True
        except Exception:
            self.ok = False

    # ------------------------------------------------------------------
    # 四朝向锚点 (见 __init__ 的 anchors 参数)
    # ------------------------------------------------------------------
    @staticmethod
    def _center_in(gray, mask, size):
        """把一张抠图**按掩膜包围盒中心**摆进统一画布。

        为什么要统一画布: 四个朝向下用户抠出来的尺寸**不一样** (形变), 而旋转是
        绕画布中心做的 —— 不摆到同一张画布上, 四个锚点各有各的旋转中心, 拼出来
        的 360° 模板就是一串错位的图。按包围盒中心对齐 = "图标中心对图标中心"。
        """
        H, W = int(size[0]), int(size[1])
        g = np.zeros((H, W), np.float32)
        m = np.zeros((H, W), np.float32)
        try:
            h, w = int(gray.shape[0]), int(gray.shape[1])
            sel = mask > 0.5
            ys, xs = np.nonzero(sel)
            if ys.size:
                cy = (float(ys.min()) + float(ys.max()) + 1.0) / 2.0
                cx = (float(xs.min()) + float(xs.max()) + 1.0) / 2.0
            else:
                cy, cx = h / 2.0, w / 2.0
            oy = int(round(H / 2.0 - cy))
            ox = int(round(W / 2.0 - cx))
            y0, x0 = max(0, oy), max(0, ox)
            y1, x1 = min(H, oy + h), min(W, ox + w)
            if y1 <= y0 or x1 <= x0:
                return None, None
            sy0, sx0 = y0 - oy, x0 - ox
            g[y0:y1, x0:x1] = gray[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
            m[y0:y1, x0:x1] = mask[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
        except Exception:
            return None, None
        return g, m

    def _build_anchor_canvas(self, _s: int):
        """四张真实抠图 -> 同一张画布上的锚点 (掩膜内去均值 + 统一放大)。"""
        _s = max(1, min(6, int(_s or 1)))
        hs = [int(a[1].shape[0]) for a in self._anchors]
        ws = [int(a[1].shape[1]) for a in self._anchors]
        # 画布要放得下**任意朝向**那张 (形变会让它更宽或更高), 所以两边都取
        # "最大宽/最大高"的交错值, 再加一圈余量给旋转。
        H = int(max(max(hs), max(ws))) + 2
        W = int(max(max(ws), max(hs))) + 2
        out = []
        for (_deg, _g, _mk) in self._anchors:
            gg, mm = self._center_in(_g, _mk, (H, W))
            if gg is None:
                continue
            sel = mm > 0.5
            if float(sel.sum()) < 16.0:
                continue
            gg = np.where(sel, gg - float(gg[sel].mean()), 0.0).astype(np.float32)
            out.append((_deg, gg, sel.astype(np.float32)))
        if not out:
            self._anchors = []
            return
        if _s > 1:
            scaled = []
            for (_deg, gg, mm) in out:
                g2 = cv2.resize(gg, None, fx=float(_s), fy=float(_s),
                                interpolation=cv2.INTER_CUBIC)
                m2 = cv2.resize(mm, None, fx=float(_s), fy=float(_s),
                                interpolation=cv2.INTER_NEAREST)
                m2 = (m2 > 0.5).astype(np.float32)
                g2 = np.where(m2 > 0.5, g2, 0.0).astype(np.float32)
                scaled.append((_deg, g2, m2))
            out = scaled
            self.scale = _s
        self._anchors = sorted(out, key=lambda a: a[0])
        # templ/mask 换成"最接近 0° 的那个锚点"的画布版: _roi / locate_top 只读它们
        # 的**尺寸**, 而尺寸必须与真正参与匹配的那批一致 (否则窗口开小了会直接
        # 返回 None)。
        _a0 = min(self._anchors, key=lambda a: min(a[0], 360.0 - a[0]))
        self.templ = np.ascontiguousarray(_a0[1])
        self.mask = np.ascontiguousarray(_a0[2])
        self.count = len(self._anchors)

    def _anchor_for(self, deg: float):
        """这一拍用哪个锚点、还要在它上面再转多少度 -> (模板, 掩膜, 残余角度)。"""
        _d = float(deg) % 360.0
        _an = getattr(self, "_anchors", None)
        if not _an:
            return self.templ, self.mask, _d
        best = None
        for (_adeg, _t, _m) in _an:
            _adeg = (-float(_adeg)) % 360.0  # Compass anchors run clockwise; OpenCV rotation runs counterclockwise.
            _diff = abs(((_d - _adeg + 180.0) % 360.0) - 180.0)
            if best is None or _diff < best[0]:
                best = (_diff, _adeg, _t, _m)
        _res = ((_d - best[1] + 180.0) % 360.0) - 180.0
        return best[2], best[3], _res

    _af_compass_anchors = True

    # ------------------------------------------------------------------
    def _rotated(self, deg: float):
        """(旋转后的模板, 旋转后的掩膜); 掩膜外重新清零 (见 __init__)。

        旋转约定与 IconHeading._rotated / icon360_build **逐字一致**
        (getRotationMatrix2D((w/2,h/2), deg, 1.0), 颜色 REPLICATE, 掩膜 0),
        否则「第 N 张 = 朝向 N 度」那条链整个歪掉。

        **有四朝向锚点时**: 先挑"离这个角度最近的锚点", 再只转剩下的那点残余
        (≤ 45°)。于是 90° 那附近的模板就是用户按 90° 真实形状抠出来的那张 ——
        形变跟着真实形状走, 而不是从正北那张硬转出来的 (见 __init__ 的 anchors)。
        """
        key = round(float(deg), 3)
        got = self._rot_cache.get(key)
        if got is not None:
            return got
        _base_t, _base_m, _res = self._anchor_for(deg)
        h, w = self.templ.shape[:2]
        if abs(float(_res)) < 1e-9:
            # 正好落在锚点上: 直接用那一张,**一个像素都不动**
            t = np.ascontiguousarray(_base_t)
            m = np.ascontiguousarray(_base_m)
            if len(self._rot_cache) > 2048:
                self._rot_cache.clear()
            self._rot_cache[key] = (t, m)
            return t, m
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(_res), 1.0)
        t = cv2.warpAffine(_base_t, M, (w, h), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_REPLICATE)
        m = cv2.warpAffine(_base_m, M, (w, h), flags=cv2.INTER_NEAREST,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        m = (m > 0.5).astype(np.float32)
        t = np.where(m > 0.5, t, 0.0).astype(np.float32)
        if len(self._rot_cache) > 2048:
            self._rot_cache.clear()
        self._rot_cache[key] = (t, m)
        return t, m

    @staticmethod
    def _prep(gray):
        """帧侧一次算好: 去均值归一化灰度 a 与 a*a (窗口均值 / 方差那两项要用)。

        ⚠ **必须先减掉整帧均值再算 a*a** —— 这一步是小模板能不能用的关键, 不是
        美观问题:

        窗口方差是 vi = Sum(a*a) - (Sum a)*(Sum a)/n, 两项都在 O(1) 量级, 而它们的
        差在**低对比窗口**上只有 1e-5 量级 —— float32 下这一步会发生灾难性相消,
        结果甚至会是**负数** (实测: 一张 940x615 的真实画面 + 10x11 的图标模板,
        vi 算出 -1.1e-5; 正确值是 +6.0e-5)。_score_map 里负值被夹到 0 后判为无效
        (这是对的), 但"略微偏小"的那些会让分数被**整体抬高**: 同一帧、同一个
        位置, 代码给 1.135 分, 按 float64 逐像素复算是 0.95 —— 超过 1 的"自信
        命中"就是这么来的, 而"模板很小"的现场正是它 (0.97 分认到空地上)。

        减掉整帧均值之后 a 落在 ±0.3 上下, 平方项的幅度小一个数量级, 相消误差跟着
        小一个数量级。公式本身是平移不变的 (cov/vi 用的都是"减去均值的和"那个
        形式), 所以这不改变任何数学语义。
        """
        a = gray.astype(np.float32) * (1.0 / 255.0)
        try:
            a -= np.float32(float(a.mean()))
        except Exception:
            pass
        a = np.ascontiguousarray(a)
        return a, np.ascontiguousarray(a * a)

    def _score_map(self, a, a2, t, m):
        """掩膜内零均值归一化相关的**全画面分数图**。

        与图片识别那条路的 `_x34dc` 同一个式子 (也等价于本模块的
        match_ncc_masked): 三项窗口和全部用 matchTemplate(TM_CCORR) 求, 分子分母
        都只在掩膜内求和 —— 掩膜外不会被「挖了洞却照旧参与归一化」。
        """
        try:
            n = float(m.sum())
            if n < 16.0:
                return None
            h, w = a.shape[:2]
            th, tw = t.shape[:2]
            if h < th or w < tw or th < 4 or tw < 4:
                return None
            s_ti = cv2.matchTemplate(a, t, cv2.TM_CCORR)
            s_i = cv2.matchTemplate(a, m, cv2.TM_CCORR)
            s_ii = cv2.matchTemplate(a2, m, cv2.TM_CCORR)
            f32 = np.float32
            inv = f32(1.0 / n)
            s_t = float(t.sum())
            s_tt = float((t * t).sum())
            cov = s_ti - s_i * f32(s_t * inv)
            vt = f32(max(0.0, s_tt - s_t * s_t * inv))
            vi = s_ii - s_i * s_i * inv
            np.maximum(vi, 0.0, out=vi)
            # 方差太小的窗口/模板一律判无效: 分母趋近 0 时分子那点浮点噪声会被
            # 放大成任意大的"分数"(见 _overlap_ncc 的实测记录)。
            floor = f32(1e-6 * n)
            good = (vi > floor) & (vt > floor)
            den = np.sqrt(vi * vt)
            sc = cov / np.maximum(den, f32(1e-6))
            # **分数不许超过 1**: 归一化相关的值域就是 [-1, 1], 超过 1 只可能是
            # 数值问题 (见 _prep 里那段实测)。夹住它, 下游的"分数门"才有意义 ——
            # 否则 1.13 这种分数会把任何门限都当成"非常确定"。
            np.clip(sc, -1.0, 1.0, out=sc)
            sc[~good] = -1.0
            np.nan_to_num(sc, copy=False, nan=-1.0, posinf=-1.0, neginf=-1.0)
            return sc
        except Exception:
            return None

    def _roi(self, gray, prior_xy, radius_px):
        """空间搜索窗口 (与 Icon360._roi 同一约定): prior 有效就裁一小块。"""
        th, tw = self.templ.shape[:2]
        fh, fw = gray.shape[:2]
        if prior_xy is None:
            return gray, 0, 0
        r = int(radius_px) if radius_px else 0
        if r <= 0:
            return gray, 0, 0
        oh = min(fh, th + 2 * r)
        ow = min(fw, tw + 2 * r)
        try:
            cx, cy = float(prior_xy[0]), float(prior_xy[1])
        except Exception:
            return gray, 0, 0
        x0 = max(0, min(fw - ow, int(round(cx - ow / 2.0))))
        y0 = max(0, min(fh - oh, int(round(cy - oh / 2.0))))
        return gray[y0:y0 + oh, x0:x0 + ow], x0, y0

    def _angles(self, prior, search_deg, step):
        """这一拍要比哪些模板朝向 (度)。

        **永远是整圈** —— prior / search_deg 收下但不用来缩减角度, 与 Icon360
        同一条约定。两个理由, 都是实测踩出来的:

          1. **prior 是航向, 不是模板转角**, 两者差一个负号 (locate 报的 theta 是
             `-deg`, 见 _icon360_heading)。拿 prior 直接当转角中心去开窗, 窗口
             会整体偏到镜像侧 —— 实测 271° 那一档, 上一拍航向 -89°, 窗口开到
             [-149°, +31°], 而真实转角是 +89°, 于是**先验越准越找不到**。
          2. 空间窗口已经把它压到几十像素见方了, 整圈 72 张在这个窗口里只要
             几毫秒 —— 为省这点时间换一个「窗口偏了就一直找不到」的隐患不划算。

        角度精度由 locate 的第二段 (冠军附近按 fine 精修) 保证。
        """
        step = max(0.25, float(step))
        n = max(1, int(round(360.0 / step)))
        return [i * step for i in range(n)]

    def _sweep(self, a, a2, degs):
        """在给定的角度表上取全局峰: (分, px, py, deg, 分数图)。"""
        best = None
        for deg in degs:
            t, m = self._rotated(deg)
            sc = self._score_map(a, a2, t, m)
            if sc is None:
                continue
            _mn, mx, _ml, loc = cv2.minMaxLoc(sc)
            if float(mx) <= -1.0:
                continue
            if best is None or float(mx) > best[0]:
                best = (float(mx), int(loc[0]), int(loc[1]), float(deg), sc)
        return best

    @staticmethod
    def _peaks_of(res, k, floor):
        """分数图上的局部峰 (3x3 极大值), 最多 k 个。"""
        try:
            d = cv2.dilate(res, np.ones((3, 3), np.uint8))
            m = (res >= d) & (res >= float(floor)) & (res > -0.999)
            ys, xs = np.nonzero(m)
            if xs.size == 0:
                return []
            v = res[ys, xs]
            order = np.argsort(-v)[:max(1, int(k))]
            return [(float(v[i]), int(xs[i]), int(ys[i])) for i in order]
        except Exception:
            return []

    def _to_frame(self, px, py, x0, y0):
        s = float(self.scale or 1)
        th, tw = self.templ.shape[:2]
        return (x0 + (float(px) + tw / 2.0) / s,
                y0 + (float(py) + th / 2.0) / s)

    # ------------------------------------------------------------------
    def locate(self, frame_bgr, prior_xy=None, radius_px=None, prior=None,
               search_deg=None, angle_step_deg=None, min_score=None):
        """帧内找图标: 返回 (x, y, theta_rad, score) 或 None。"""
        if not self.ok or frame_bgr is None or cv2 is None:
            return None
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return None
            th, tw = self.templ.shape[:2]
            if g.shape[0] < th or g.shape[1] < tw:
                return None
            roi, x0, y0 = self._roi(g, prior_xy, radius_px)
            if roi.shape[0] < th or roi.shape[1] < tw:
                return None
            a, a2 = self._prep(roi)
            step = float(angle_step_deg) if angle_step_deg else self.coarse
            best = self._sweep(a, a2, self._angles(prior, search_deg, step))
            if best is None:
                return None
            # 精修只在冠军角度 ±coarse 内按 fine 走一遍。**度量没变** —— 这一步
            # 只是把角度分辨率从 coarse 提到 fine, 不是"换一把尺子再找一遍"
            # (旧通道就是在这里换了度量, 于是粗扫挑错再也救不回来)。
            _f0 = float(best[3])
            n = int(round(2.0 * self.coarse / self.fine))
            fine = [(_f0 - self.coarse + i * self.fine) for i in range(n + 1)]
            fine = [d for d in fine if abs(d - _f0) > 1e-6]
            if fine:
                b2 = self._sweep(a, a2, fine)
                if b2 is not None and b2[0] > best[0]:
                    best = b2
            ms = float(min_score if min_score is not None else self.min_score)
            if float(best[0]) < ms:
                return None
            px, py = _subpixel_peak(best[4], best[1], best[2])
            fx, fy = self._to_frame(px, py, x0, y0)
            return (float(fx), float(fy), _icon360_heading(best[3]),
                    float(best[0]))
        except Exception:
            return None

    def locate_top(self, frame_bgr, want: int = 12, prior_xy=None,
                   radius_px=None):
        """全角度扫一遍, 返回前 want 个**位置互不相邻**的候选 (x, y, deg, 分)。

        给 IconChannel 的「多候选 + 颜色门」用: 那张图要的是若干个**互相隔开**的
        峰去逐个核验, 而不是同一个峰的 12 个邻居。与 locate 用同一把尺子、同一批
        分数图, 只是取峰的方式不同。
        """
        if not self.ok or frame_bgr is None or cv2 is None:
            return []
        try:
            g = to_gray_bgr(frame_bgr)
            if g is None:
                return []
            th, tw = self.templ.shape[:2]
            roi, x0, y0 = self._roi(g, prior_xy, radius_px)
            if roi.shape[0] < th or roi.shape[1] < tw:
                return []
            a, a2 = self._prep(roi)
            floor = float(self.min_score) * 0.8
            pool = []
            for deg in self._angles(None, None, self.coarse):
                t, m = self._rotated(deg)
                sc = self._score_map(a, a2, t, m)
                if sc is None:
                    continue
                for (s, px, py) in self._peaks_of(sc, 3, floor):
                    fx, fy = self._to_frame(px, py, x0, y0)
                    pool.append((float(s), float(fx), float(fy), int(deg)))
            if not pool:
                return []
            pool.sort(key=lambda p: -p[0])
            picks = []
            for (s, fx, fy, deg) in pool:
                if len(picks) >= max(1, int(want)):
                    break
                if any(math.hypot(fx - q[0], fy - q[1]) < tw * 0.5
                       for q in picks):
                    continue
                picks.append((fx, fy, int(deg), float(s)))
            return picks
        except Exception:
            return []

    def angle(self, frame_bgr, prior=None, search_deg=None):
        """画面**正中央**那一小块里的朝向 -> (theta_rad, score) 或 None。

        旧接口 (录制侧「图标恒在框心」那条路) 的等价实现: 搜索窗与
        IconHeading.angle 同为 ±search_px。
        """
        if not self.ok or frame_bgr is None:
            return None
        try:
            fh, fw = int(frame_bgr.shape[0]), int(frame_bgr.shape[1])
        except Exception:
            return None
        hit = self.locate(frame_bgr, prior_xy=(fw / 2.0, fh / 2.0),
                          radius_px=max(2, int(self.search_px)),
                          prior=prior, search_deg=search_deg)
        if hit is None:
            return None
        return (float(hit[2]), float(hit[3]))



