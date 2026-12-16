"""Navigation localization. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _HAS_CV, cv2, math, np, rot2, to_gray_bgr,
)
from .matching import (
    _blur_for_match, _x_lowpass,
)
from .anchors import (
    DEFAULT_LOCATE_SCALES, LOCATE_LP_MIN_TEMPLATE, LOCATE_MIN_OVERLAP, LOCATE_MIN_TEMPLATE,
    LOCATE_OVERLAP_PENALTY, LOCATE_REFINE_FULL, LOCATE_SUBPIXEL, LOCATE_WORK_MAX,
)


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
