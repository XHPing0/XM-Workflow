"""Navigation matching. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _HAS_CV, _afd, _downscale, _x8b76, cv2, math, np, wrap_angle,
)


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
