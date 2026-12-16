"""Navigation player map. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, Callable, Dict, List, Optional, Sequence, Tuple, _b, _f, _i, core, cv2, math,
)
from .odometry import (
    MapFrame,
)
from .localizer import (
    Localizer,
)
from .heading import (
    IconChannel,
)


def player_map_from_fix(mf: "MapFrame", fix, icon_xy, frame_shape,
                        last_off=None, scale=None):
    """帧中心(地图坐标) + 图标相对模板中心的偏移(实时像素) -> **角色**在地图上的位置。

    返回 (x, y, src, off):
      src = "icon"      位置来自角色图标实测
      src = "icon_hold" 这一拍没抓到图标 -> **沿用上一拍实测的图标偏移**
                        (地图像素, 由 last_off 传入)。位置**不会跳** —— 偏移本身
                        变化很慢 (只有走到地图边缘、小地图不再滚动时才变), 比
                        "退回框心"诚实得多。
      src = "center"    从来没有过图标偏移 (没抠模板 / 一直没找到), 只能退回模板
                        中心 (调用方**必须如实显示**这件事)

    **为什么必须有 icon_hold 这一档**: 框心与角色之间差着"图标偏移", 常达几十像素。
    一帧没抓到图标就退回框心, 等于让引擎以为角色瞬移了几十像素 —— 路线是照这个
    假位置算的, 于是"起点和角色完全不在一个地方", 回放就变成乱走。现场报的
    "有些位置经常乱走" 就是这条链: 图标偶尔匹配不上 -> 位置跳到框心 -> 控制器
    去追一个不存在的位置。

    为什么这是单独一个函数而不是塞在引擎里: 起点规划、实时跟踪、③ 页的规划预览
    三处都要用同一条换算。任何一处自己写一份, 迟早会出现"预览的起点和跑起来的不
    一样"—— 而那种偏差在界面上完全看不出来, 只表现为"路线从框心开始, 角色却站在
    几十像素外"。
    """
    try:
        cx, cy = float(fix["map"][0]), float(fix["map"][1])
    except Exception:
        return (0.0, 0.0, "center", (0.0, 0.0))
    if icon_xy is None or frame_shape is None:
        # 这一拍没抓到图标: 沿用上一拍实测的偏移 (没有才退回框心)。
        try:
            if last_off is not None:
                hx, hy = float(last_off[0]), float(last_off[1])
                return (cx + hx, cy + hy, "icon_hold", (hx, hy))
        except Exception:
            pass
        return (cx, cy, "center", (0.0, 0.0))
    try:
        fh, fw = int(frame_shape[0]), int(frame_shape[1])
        # ══ **图标必须真的在框里** ═══════════════════════════════════════════
        # 偏移超过半帧, 说明这一拍认到的**不是角色图标** —— 那个位置根本不
        # 在画面里。现场实测过一次 -174 图素, 而捕捉框只有 152 宽: 拿它去推
        # 位置, 角色会被推到地图上一个用户根本找不着的地方, 而分数照样很高
        # (位置来自匹配, 匹配是准的; 错的只有这一项偏移)。
        # 这是**物理上不可能**, 不是"不太像", 所以直接当"这一拍没抓到"处理:
        # 沿用上一拍实测的偏移, 没有才退回框心 —— 与真正没抓到图标同一条路。
        try:
            _half = min(float(fw), float(fh)) / 2.0
            if abs(float(icon_xy[0]) - fw / 2.0) > _half or \
                    abs(float(icon_xy[1]) - fh / 2.0) > _half:
                raise ValueError("icon outside frame")
        except ValueError:
            try:
                if last_off is not None:
                    hx, hy = float(last_off[0]), float(last_off[1])
                    return (cx + hx, cy + hy, "icon_hold", (hx, hy))
            except Exception:
                pass
            return (cx, cy, "center", (0.0, 0.0))
        cox, coy = (fix.get("center_off") or (0.0, 0.0))
        # 匹配给出的是**模板中心**在地图上的位置; 模板是帧裁掉一圈之后的那一块,
        # 它的中心未必还在帧中心 —— 不加这个偏移, 角色位置会整体偏掉裁掉的那半圈。
        ccx = fw / 2.0 + float(cox)
        ccy = fh / 2.0 + float(coy)
        ox = float(icon_xy[0]) - ccx
        oy = float(icon_xy[1]) - ccy
        # 偏移是**实时像素**, 先转成地图尺度再叠加 (非 1:1 标定时漏掉这一步,
        # 起点会偏出去, 而且只在非 1:1 的情况下才错, 更难发现)。
        #
        # **必须用"这一帧匹配量出来的比例"**, 不能用 ③ 页存下来的标定: 位置本身
        # 来自匹配 (可信), 而标定可能是过时的、甚至根本没对齐过 —— 两者不一致时,
        # 同一个图标偏移会被按旧比例放大/缩小, 起点就被推到另一个地方。现场表现
        # 正是"规划路线的起点和角色的真实位置完全不在一个地方" (而地图上看着
        # 还挺像那么回事)。
        try:
            _s = float(scale or 0.0)
        except Exception:
            _s = 0.0
        if not (_s > 1e-6):
            _s = float(getattr(mf, "scale", 1.0) or 1.0)
        _th = float(getattr(mf, "theta", 0.0) or 0.0)
        rx, ry = core.rot2(ox, oy, -_th)
        mx, my = rx / _s, ry / _s
        return (cx + mx, cy + my, "icon", (float(mx), float(my)))
    except Exception:
        return (cx, cy, "center", (0.0, 0.0))



def locate_player_multi(mf: "MapFrame", frames, st, icon_png=None, prior=None,
                        quads=None):
    """用**几帧**把「角色在哪」定下来 —— 单帧的结果太容易被一次误配或一次误认带走。

    现场两次报的都是同一件事: ③ 页点一下「获取角色当前位置」, 给出来的坐标和角色
    实际位置差着几十上百像素。单帧的两个环节都很脆:
      * 地图匹配: 一帧可能匹配到"分数还不低"的错地方;
      * 图标: 全画面搜索可能认到轮廓相似的东西 (路标/标签/别的箭头)。
    这里连着喂几帧 (一个 Localizer + 一个 IconChannel, 第二帧起都走带先验的跟踪,
    又准又快), 然后:
      * 地图位置取**匹配分最高**的那一帧 (最可信的那一帧说了算);
      * 图标偏移取这几帧的**中位数**, 并给出散布 —— 一帧认错会被中位数挡掉;
        散布大说明图标读不稳, 调用方**必须如实说出来**。

    返回 dict(map=(x,y), src, off, score, spread, frames, icon_xy) 或 None。
    """
    if mf is None or not frames:
        return None
    ich = None
    # 有 360° 图标库时**不需要**模板 PNG —— 库里那张就是模板, 少了 PNG 也照样
    # 定位角色。只按 "icon_png 有没有" 判断的话, 用户辛苦生成的那 360 张会被
    # 一条与它无关的条件挡在门外, 而界面上看不出任何原因。
    if icon_png or (isinstance(st, dict) and st.get("icon360_dir")) \
            or (quads and len(quads) >= 2):
        try:
            ich = IconChannel(icon_png, st, quads=quads)
            if not ich.ok:
                ich = None
        except Exception:
            ich = None
    loc = Localizer(mf, st)
    # **上一次已知的位置**: 自备图上"两处长得一样"时, 只有它能决定是哪一处
    # (见 core.locate_map_multiscale 的 prior_xy)。没给就当没有, 行为不变。
    try:
        if prior is not None and len(prior) == 2:
            loc.prior_xy = (float(prior[0]), float(prior[1]))
    except Exception:
        pass
    best = None
    offs = []
    _each = []          # 每帧的 (score, hit, frame, icon_xy) —— 位置要几帧一起平均
    for i, fr in enumerate(frames):
        if fr is None:
            continue
        # **每一帧都从零开始搜** —— 与 PlaybackEngine._locate_start 同一条纪律,
        # 而这条纪律是那次现场事故换来的 (起点偏 115 图素, 表现为"预览里那条
        # 完美的线, 一按开始回放变成完全不同的另一条")。
        #
        # 不这么做的话, 第 2 帧起是拿第 1 帧的结果做先验去**跟**的: 第 1 帧认错
        # 了, 后面几帧只会在错的地方附近"越跟越像" —— 于是**几帧一致地错**。
        # 而"几帧取中位 / 看散布"这条安全绳防的是"某几帧不一致", 恰恰防不了
        # "几帧一起错": 散布很小、分数很高、看着特别可信。
        # 现场表现就是用户现在遇到的这句: 给了一个坐标, 还挺自信, 但完全不对。
        if i > 0:
            try:
                loc.force_global()
            except Exception:
                pass
        try:
            hit = loc.update(fr, 0.1)
        except Exception:
            hit = None
        if hit is None:
            continue
        icon_xy = None
        if ich is not None:
            try:
                got = ich.update(fr, 0.6 * i)
                if got is not None:
                    icon_xy = (float(got["xy"][0]), float(got["xy"][1]))
            except Exception:
                icon_xy = None
        sc = float(hit.get("score") or 0.0)
        if icon_xy is not None:
            offs.append((icon_xy[0] - fr.shape[1] / 2.0,
                         icon_xy[1] - fr.shape[0] / 2.0))
        _each.append((sc, hit, fr, icon_xy))
        if best is None or sc > best[0]:
            best = (sc, hit, fr, icon_xy)
    if best is None:
        # 没定上也要把"最好的候选分"带回去: 调用方要拿它解释"为什么没定上"。
        return {"map": None, "src": "none", "off": (0.0, 0.0), "score": 0.0,
                "spread": 0.0, "frames": len(frames), "icon_xy": None,
                "scale": 0.0, "pos_spread": 0.0, "pos_used": 0, "margin": 0.0,
                "min_margin": 0.0,
                "cand_score": float(getattr(loc, "cand_score", 0.0) or 0.0)}
    sc, hit, fr, _icon_xy = best
    # **把"图标为什么没抓到"一并带回去**: 界面上的"没找到角色图标"有好几种
    # 原因, 而它们长得一模一样。不写出来, 用户只能猜 (现场就是"明明很明显")。
    _icon_why = ""
    try:
        if ich is not None and _icon_xy is None:
            _icon_why = str(getattr(ich, "why", "") or "")
    except Exception:
        _icon_why = ""
    off = (0.0, 0.0)
    spread = 0.0
    if offs:
        xs = sorted(o[0] for o in offs)
        ys = sorted(o[1] for o in offs)
        off = (xs[len(xs) // 2], ys[len(ys) // 2])
        spread = max(math.hypot(o[0] - off[0], o[1] - off[1]) for o in offs)
    icon_xy = ((fr.shape[1] / 2.0 + off[0]), (fr.shape[0] / 2.0 + off[1])) \
        if offs else None
    x, y, src, moff = player_map_from_fix(
        mf, hit, icon_xy, fr.shape[:2], scale=hit.get("scale"))

    # ── 位置: **几帧一起平均**, 不再"最高分那一帧说了算" ────────────────────
    # 为什么必须改: 单帧的位置自带 ~1 个实时像素级的抖动 (定位亚像素 + 图标
    # 中心的取整)。而"地图上 1 个像素"在实际场景里往往是**半米到一米** ——
    # 用户拿一次测量去"在此加目标点", 回放时就差出去一截, 而且每次差得还不一样。
    # 一帧说了算等于把这些抖动全留下; 几帧取中位再平均能把它们压掉一大半,
    # 代价只是几毫秒 (第 2 帧起的定位都走带先验的局部跟踪)。
    #
    # **先中位数再平均**: 中位数把"某一帧被误配带走"挡在外面, 平均再把剩下的
    # 抖动压小。直接平均的话, 一帧偏 50px 就把结果拽走十几像素。
    _pts = []
    for (_sc, _hit, _fr, _ic) in _each:
        try:
            _px, _py, _src2, _off2 = player_map_from_fix(
                mf, _hit, _ic, _fr.shape[:2], scale=_hit.get("scale"))
        except Exception:
            continue
        # ══ **"退回框心"的那几帧也要参与投票** ═══════════════════════════════
        # 以前这里把它们整批丢掉, 理由是"位置是框心, 不能用"。可**下面那个兜底
        # 用的正是同一批里分数最高的那一帧** —— 丢掉它们没有换来任何安全, 只是把
        # "几帧取中位"这条安全绳**关掉了**: 小地图以角色为中心的游戏 (图标永远
        # 认不出来, 每一帧都是 center) 于是变成"一帧说了算", 而那一帧正好可以
        # 是歧义里错的那一处 (现场: 一次取值跳到几百像素外)。
        # 留着它们: 位置仍然来自"帧心 + 地图匹配"这一条 (语义没变), 但多了
        # 中位/一致性这两道闸。
        _pts.append((float(_px), float(_py), float(_sc), str(_src2),
                     (float(_off2[0]), float(_off2[1])), _hit))
    pos_spread = 0.0
    pos_used = 0
    if len(_pts) >= 2:
        _mx = sorted(p[0] for p in _pts)[len(_pts) // 2]
        _my = sorted(p[1] for p in _pts)[len(_pts) // 2]
        # 只有"跟中位数看得是同一处"的帧才参与平均 (start_agree_px)
        _agree = max(2.0, _f(st, "start_agree_px", 10.0))
        _keep = [p for p in _pts
                 if math.hypot(p[0] - _mx, p[1] - _my) <= _agree]
        if len(_keep) >= 2:
            pos_spread = max(math.hypot(p[0] - _mx, p[1] - _my)
                             for p in _keep)
            _bx = sum(p[0] for p in _keep) / float(len(_keep))
            _by = sum(p[1] for p in _keep) / float(len(_keep))
            _bs = max(_keep, key=lambda p: p[2])   # 报"最可信那一帧"的分数/来源
            x, y = _bx, _by
            src, moff = _bs[3], _bs[4]
            sc = _bs[2]
            hit = _bs[5]
            pos_used = len(_keep)
    return {"map": (float(x), float(y)), "src": str(src),
            "off": (float(moff[0]), float(moff[1])),
            "score": float(sc), "spread": float(spread),
            "frames": len(frames), "icon_xy": icon_xy,
            # 图标没抓到时的原因 (给人看的一句话)。界面上那句"没找到角色图标"
            # 有好几种原因, 而它们长得一模一样 —— 现场就是"明明很明显, 就是
            # 找不到"。不写出来只能靠猜。
            "icon_why": _icon_why,
            "scale": float(hit.get("scale") or 0.0),
            # 几帧位置之间的一致程度 + 真正参与平均的帧数 —— 界面要如实说出来
            "pos_spread": float(pos_spread), "pos_used": int(pos_used),
            # **唯一性余量** (冠军比第二名高多少): 它是"这个位置是不是唯一说得通
            # 的那个"的唯一证据。0.99 分 + 0.98 分的第二名 = 别信; 0.99 分且第二
            # 名只有 0.4 = 可以信。以前它只活在匹配器内部 (不过门就直接返回 None),
            # 界面拿不到 —— 于是一旦"两个地方一样像"却都过了门, 用户看到的只有
            # 一个漂亮的分数和一个错的位置, 完全无从判断。
            "margin": float(hit.get("margin") or 0.0),
            # 取**所有帧**里最小的那个余量 (不是只看参与平均的那几帧): 余量是
            # "地图匹配唯不唯一"的属性, 与图标认没认到无关 —— 只看 _pts 的话,
            # 没抠图标模板时它会恒为 0, 界面上就变成"永远在报警"。
            "min_margin": float(min([e[1].get("margin") or 0.0 for e in _each]
                                    or [hit.get("margin") or 0.0])),
            "cand_score": float(getattr(loc, "cand_score", 0.0) or 0.0)}


def diagnose_route_fail(mf: "MapFrame", start_map, goal_map) -> str:
    """规划失败时判"是谁被堵住了", 返回一个代码给界面翻译:

      "start"        起点 (角色脚下) 落在障碍/水面里, 附近没有可走的地方;
      "goal"         目标点落在障碍/水面里, 附近没有可走的地方;
      "disconnected" 两点各自在互不连通的可走区域里 (中间被障碍隔断);
      ""             说不清 (多半是地图/掩膜本身有问题)。

    为什么值得单独判一次: 现场只写"检查障碍区是否有把路堵死", 用户根本不知道
    从哪儿查起 —— 他随手画的红色障碍可能把**自己脚下**那一块围起来了 (人也站在
    障碍里), 也可能只把**目标点**围起来了; 两种情况的处理方式完全相反 (一个在
    脚边擦一小块, 一个在目标点周围擦), 说清楚是哪一种, 用户三十秒就能修好。
    """
    try:
        if mf is None or not mf.ok or core.np is None:
            return ""
        mask = core.build_passable_mask(block_mask=mf.block,
                                        shape_hint=(mf.map_h, mf.map_w))
        if mask is None:
            return ""
        m = (mask > 127).astype(core.np.uint8)
        if not m.any():
            return ""
        n, lab = core.cv2.connectedComponents(m, connectivity=8)
        if n <= 1:
            return ""
        h, w = m.shape[:2]

        def _which(x, y, r: int = 24):
            xi, yi = int(round(float(x))), int(round(float(y)))
            if not (0 <= xi < w and 0 <= yi < h):
                return ""
            if lab[yi, xi] > 0:
                return int(lab[yi, xi])
            y0, y1 = max(0, yi - r), min(h, yi + r + 1)
            x0, x1 = max(0, xi - r), min(w, xi + r + 1)
            sub = lab[y0:y1, x0:x1]
            ys, xs = core.np.where(sub > 0)
            if ys.size == 0:
                return "blocked"
            k = int(core.np.argmin((ys + y0 - yi) ** 2 + (xs + x0 - xi) ** 2))
            return int(sub[ys[k], xs[k]])

        ls = _which(start_map[0], start_map[1])
        lg = _which(goal_map[0], goal_map[1])
        if ls == "blocked" and lg == "blocked":
            return ""
        if ls == "blocked":
            return "start"
        if lg == "blocked":
            return "goal"
        if not ls or not lg:
            return ""
        if ls != lg:
            return "disconnected"
        return ""
    except Exception:
        return ""


def reachable_ratio(mf: "MapFrame", pt) -> float:
    """从 pt 出发能走到的区域占"地图里所有可走像素"的比例。

    它是"起点被围在死区里"这件事最直观的证据: 现场用户画的红色障碍把整张图盖满、
    只留几条路时, 站在村里的人脚下就是一个几十像素的死区 —— 规划当然失败, 但
    光看地图完全看不出来 (红色也是"障碍", 只是太密了)。
    返回 -1 表示判不出来。
    """
    try:
        if mf is None or not mf.ok or core.np is None:
            return -1.0
        mask = core.build_passable_mask(block_mask=mf.block,
                                        shape_hint=(mf.map_h, mf.map_w))
        if mask is None:
            return -1.0
        m = (mask > 127).astype(core.np.uint8)
        total = int(m.sum())
        if total <= 0:
            return -1.0
        n, lab = core.cv2.connectedComponents(m, connectivity=8)
        if n <= 1:
            return -1.0
        h, w = m.shape[:2]
        xi, yi = int(round(float(pt[0]))), int(round(float(pt[1])))
        if not (0 <= xi < w and 0 <= yi < h):
            return -1.0
        r = 24
        lab_here = int(lab[yi, xi])
        if lab_here <= 0:
            y0, y1 = max(0, yi - r), min(h, yi + r + 1)
            x0, x1 = max(0, xi - r), min(w, xi + r + 1)
            sub = lab[y0:y1, x0:x1]
            ys, xs = core.np.where(sub > 0)
            if ys.size == 0:
                return 0.0
            k = int(core.np.argmin((ys + y0 - yi) ** 2 + (xs + x0 - xi) ** 2))
            lab_here = int(sub[ys[k], xs[k]])
        # 就近取的那一块可能会取到"最近的一条路", 那是好事: 说明脚下只是没画路,
        # 不是被封死。真正被封死时, 最近的开放像素也在很近的地方、但那一块很小。
        return float((lab == lab_here).sum()) / float(total)
    except Exception:
        return -1.0


# ══════════════════════════════════════════════════════════════════════════
# 规划: 障碍 + 道路势场上的 A*
# ══════════════════════════════════════════════════════════════════════════

class RoutePlanner:
    """A* 规划器 (带缓存与"卡死点打洞")。

    要点, 每一条都是现场会踩的坑:
      * **道路是偏好不是禁止**: 用户标出来的路只是"大致这段", 认漏一段就判无解
        是不可接受的。所以道路只进代价图 (road_cost 倍率), 不进可通行掩膜;
        只有用户手画的障碍才真的不可走。
      * **拉直要验证整段可走**(core 里的 string pulling 负责), 而且拉直**必须看
        代价** —— 否则它会把好不容易规划出来的沿路折线一刀切成穿野地的直线。
      * **失效即重规划**: 起点挪得远、目标变了、卡死点打了洞, 都会让缓存失效。
        重规划本身是毫秒级 (栅格上限 640), 不必吝啬。
    """

    def __init__(self, mf: MapFrame, st: Dict[str, Any],
                 log: Optional[Callable[[str], None]] = None):
        self.mf = mf
        self.st = st
        self.log = log or (lambda _m: None)
        self._cost = None
        self._prefer = None
        self._passable_base = None
        self._halos: List[Tuple[float, float, float, float]] = []   # x,y,r,expire
        self.plans = 0
        self.fails = 0
        self._build_base()

    # ------------------------------------------------------------------
    def _build_base(self):
        mf = self.mf
        if not mf.ok:
            return
        self._passable_base = core.build_passable_mask(
            block_mask=mf.block, shape_hint=(mf.map_h, mf.map_w))
        self.road_ratio = 0.0
        if mf.road is not None and _b(self.st, "use_road"):
            try:
                self._cost = core.road_cost_map(
                    mf.road,
                    road_cost=_f(self.st, "road_cost", 0.25),
                    off_cost=_f(self.st, "off_cost", 2.50),
                    edge_cost=_f(self.st, "edge_cost", 1.00))
                self._prefer = mf.road
                self.road_ratio = core.mask_passable_ratio(mf.road)
            except Exception as exc:
                self.log("道路势场构建失败: %r" % (exc,))
                self._cost = None
                self._prefer = None
        self.blocked_ratio = 1.0 - core.mask_passable_ratio(self._passable_base)

    # ------------------------------------------------------------------
    def add_halo(self, x: float, y: float, r: float, ttl: float, now: float):
        """在卡死点周围"打洞": 让重规划绕开这个陷阱, 而不是一次一次撞回去。"""
        try:
            self._halos.append((float(x), float(y), max(6.0, float(r)),
                                float(now) + max(1.0, float(ttl))))
            if len(self._halos) > 32:
                self._halos = self._halos[-32:]
        except Exception:
            pass

    def prune_halos(self, now: float):
        self._halos = [h for h in self._halos if h[3] > now]

    def clear_halos(self):
        self._halos = []

    @property
    def halos(self):
        return list(self._halos)

    # ------------------------------------------------------------------
    def _passable_now(self):
        if self._passable_base is None:
            return None
        if not self._halos:
            return self._passable_base
        m = self._passable_base.copy()
        for (hx, hy, hr, _exp) in self._halos:
            try:
                cv2.circle(m, (int(round(hx)), int(round(hy))),
                           int(round(hr)), 0, -1)
            except Exception:
                pass
        return m

    def plan(self, start_map: Sequence[float], goal_map: Sequence[float]):
        """返回地图像素折线 (list[[x, y]]) 或 None。"""
        if self._passable_base is None or not hasattr(core, "plan_route_astar"):
            return None
        mask = self._passable_now()
        if mask is None:
            return None
        clearance = _i(self.st, "clearance_px", 4)
        common = dict(allow_diag=_b(self.st, "allow_diag", True),
                      grid_max=_i(self.st, "grid_max", 640),
                      simplify_eps=_f(self.st, "simplify_eps_px", 2.0),
                      out_step=_f(self.st, "out_step_px", 6.0))
        tries = []
        tries.append((clearance, self._cost, self._prefer))
        if clearance > 0:
            # 起点被障碍"胀"进死角时, 不放余量往往还能出去 —— 这是最有用的一手。
            tries.append((0, self._cost, self._prefer))
        if self._cost is not None:
            # 道路势场理论上不会让搜索无解, 但代价图异常时要有退路。
            tries.append((0, None, None))
        for (cl, cost, prefer) in tries:
            try:
                pts = core.plan_route_astar(mask, start_map, goal_map,
                                            clearance=cl, cost=cost,
                                            prefer_mask=prefer, **common)
            except Exception as exc:
                self.log("规划异常: %r" % (exc,))
                pts = None
            if pts and len(pts) >= 2:
                self.plans += 1
                return [[float(p[0]), float(p[1])] for p in pts]
        self.fails += 1
        return None

    def plan_via(self, start_map: Sequence[float],
                 stops: Sequence[Sequence[float]]):
        """依次经过 stops 里的每一站 (最后一站是终点), 拼成一条折线。

        每一段单独规划而不是把中途点当"必须经过的格子": 分段规划在有障碍时更
        稳 (一段失败不影响其它段), 而且每段都能享受 A* 自己的拉直与简化。
        一段失败就整条放弃并如实返回 None —— 悄悄跳过某一站会让用户以为
        "路都走到了", 那比失败更糟。
        """
        if not stops:
            return None
        full: List[List[float]] = []
        cur = [float(start_map[0]), float(start_map[1])]
        for stop in stops:
            seg = self.plan(cur, stop)
            if seg is None:
                return None
            if full:
                seg = seg[1:]
            full.extend(seg)
            cur = [float(stop[0]), float(stop[1])]
        return full if len(full) >= 2 else None


# ══════════════════════════════════════════════════════════════════════════
# 路径跟踪: Pure Pursuit + 航向 PWM + 转向速率在线辨识
# ══════════════════════════════════════════════════════════════════════════
