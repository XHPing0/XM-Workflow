"""Navigation anchors. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    _afd, _x8b76, math, to_gray_bgr, wrap_angle,
)
from .matching import (
    _blur_for_match, _x5813, _x6561, _xbb41, _xc397, derotate,
)
from .map_data import (
    MapLocalizer,
)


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
