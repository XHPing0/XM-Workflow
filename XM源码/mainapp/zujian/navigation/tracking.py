"""Navigation tracking. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    Optional, _HAS_CV, _st_float, _x8b76, cv2, frames_nearly_identical, math, np, scene_changed,
    to_gray_bgr, wrap_angle,
)
from .matching import (
    _x179c, _xc397, match_offset_rot,
)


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
