"""Navigation stitcher. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _HAS_CV, _afd, _x8b76, bgr_to_qimage, cv2, math, np, time, to_gray_bgr, wrap_angle,
)
from .matching import (
    _blur_for_match, _x433c, match_offset,
)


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
