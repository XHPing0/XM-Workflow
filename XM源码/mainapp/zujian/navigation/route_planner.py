"""Navigation route planner. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _HAS_CV, _x8b76, cv2, math, np,
)
from .anchors import (
    PLAN_GRID_MAX,
)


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
