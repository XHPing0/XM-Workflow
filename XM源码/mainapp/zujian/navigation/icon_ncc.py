"""Navigation icon ncc. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _HAS_CV, cv2, math, np, to_gray_bgr,
)
from .tracking import (
    IconHeading, decode_icon_template,
)
from .localization import (
    _subpixel_peak,
)
from .icon360 import (
    Icon360, _icon360_heading, icon360_angle0, icon360_load,
)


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
