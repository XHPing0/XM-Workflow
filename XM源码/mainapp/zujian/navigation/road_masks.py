"""Navigation road masks. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _HAS_CV, _x8b76, cv2, math, np,
)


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
