# -*- coding: utf-8 -*-
"""金字塔粗搜: 全图匹配从 78ms 降到 ~1ms, 并且一次给出**完整候选列表**。

为什么单独立一个函数 (而不是改进 locate_map_multiscale)
======================================================
locate_map_multiscale 里一次匹配要照顾太多东西: 双通道 (高通/低通)、越界打分、
边角掩膜、唯一性余量、按比例阶梯逐个试…… 直接在里面加"金字塔"等于在一台已经
很复杂的机器上再叠一层, 出了问题分不清是谁的。

而金字塔这条路的目标非常干净: **回答"大概在哪几个地方"**, 把一个短名单交给
后面的精修/多假设去挑。所以它是**加法**, 不是替换。

实测 (研究子代理在这台机器上量的, 单线程):
    matchTemplate 150x150 在 2000x2000 全图      78 ms
    同一件事在 1/8 尺度 (250x250 对 19x19)       1.04 ms
    1/16 尺度                                     0.19 ms
    真位置进 top-5 (1/8 尺度)                     81/81 = 100%

坐标约定
========
返回的是**地图像素**坐标 (与 locate_map_multiscale 一致), 并且带上它自己在
哪一档尺度上找的 —— 调用方要把它换算回实时像素时用得上。
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

try:
    import cv2
except Exception:                                            # pragma: no cover
    cv2 = None


def _topk_peaks(scores, k: int, exclude_radius: int,
                min_score: float = -1.0) -> List[Tuple[int, int, float]]:
    """分数图上的前 k 个峰, 彼此至少隔 exclude_radius 像素 (简单 NMS)。

    为什么要自己写: cv2.minMaxLoc 只给一个峰; 而"有几个地方一样像"这件事
    恰恰要看**第二、第三个峰有多高** —— 固定阈值 + 单一峰是别名失败的直接原因。
    """
    out: List[Tuple[int, int, float]] = []
    if scores is None or not getattr(scores, "size", 0):
        return out
    s = np.array(scores, dtype=np.float32, copy=True)
    s = np.nan_to_num(s, nan=-1.0, posinf=-1.0, neginf=-1.0)
    for _ in range(max(1, int(k))):
        _mn, mx, _mnl, mxl = cv2.minMaxLoc(s)
        if float(mx) <= min_score:
            break
        bx, by = int(mxl[0]), int(mxl[1])
        out.append((bx, by, float(mx)))
        y0 = max(0, by - int(exclude_radius))
        y1 = min(s.shape[0], by + int(exclude_radius) + 1)
        x0 = max(0, bx - int(exclude_radius))
        x1 = min(s.shape[1], bx + int(exclude_radius) + 1)
        s[y0:y1, x0:x1] = -1.0
    return out


def build_map_pyramid(map_gray, levels: int = 5) -> List[Any]:
    """地图的金字塔 (记录期建一次; 存在 .pfz 里更好, 这里先按需建)。

    **必须用 cv2.pyrDown**: 它有 5 抽头二项式核, 保住了频带; 用
    cv2.resize + INTER_NEAREST 建出来的层次会破坏频带, 粗尺度的分数就没意义了。
    """
    if cv2 is None or map_gray is None:
        return []
    pyr = [np.asarray(map_gray, dtype=np.float32)]
    for _ in range(max(0, int(levels))):
        try:
            pyr.append(cv2.pyrDown(pyr[-1]))
        except Exception:
            break
    return pyr


# 精修窗口的默认边距 (基图像素)。
#
# ⚠ **这一条是实测踩出来的, 不是拍脑袋定的**: 粗尺度上的一个像素等于基图的
# `2**level` 个像素 —— level=3 时就是 8px。而精修窗口一旦**贴到图像边界**,
# 下面的 x1 = min(bw, ...) 会把模板截短, 分数图的峰就被硬挤到边上, 位置系统性
# 偏掉 (实测: 榜首中位误差 24px, top-5 召回只有 8% —— 而真位置在粗搜里**排第 1**,
# 分数 0.93~0.99, 所以坏的不是粗搜, 是这个窗口)。
# 64 = 8 (level=3 的像素跨度) x 4 个粗像素的余量 + 精修自身需要的少量边距。
REFINE_PAD = 64

# 粗峰周围再放宽几个**粗像素** (粗像素 = 基图 2**level 个像素)。
# 1.5 这个数来自实测: 粗尺度上把真值定位到 ±0.5 粗像素是稳的, 再留一个粗像素
# 的余量给"峰被邻近结构带偏"的情况。给大了只是多花一点 matchTemplate 的像素,
# 给小了就会出现上面那种**系统性**偏移。
COARSE_EXTRA = 1.5


def coarse_to_fine(map_gray, frame_gray, *, level: int = 3, topk: int = 5,
                   exclude_radius: int = 6, refine_pad: int = None,
                   min_score: float = -1.0, scales: Optional[Sequence[float]] = None,
                   blob: Optional[Any] = None) -> List[Dict[str, Any]]:
    """全图粗搜 -> 逐候选在原始分辨率上精修。

    scales 给定时, **每一档比例各搜一遍**, 合并后按分数排序 —— 这是"自备大地图
    与实时小地图比例不同"时必须的: 只搜一个比例, 真位置在别的比例上就永远进不了
    短名单。不给就按 1:1 (录制拼接出来的地图与小地图天然 1:1)。

    返回 [{x, y, score, level, scale, coarse}] 按分数降序 (x,y 是地图像素,
    含义与 locate_map_multiscale 一致: **匹配窗口的中心**)。
    """
    if cv2 is None or map_gray is None or frame_gray is None:
        return []
    try:
        _scales = [float(s) for s in (scales or [1.0]) if float(s) > 0.03]
        if not _scales:
            _scales = [1.0]
        if len(_scales) > 1:
            acc: List[Dict[str, Any]] = []
            for _s in _scales:
                acc.extend(coarse_to_fine(map_gray, frame_gray, level=level,
                                          topk=topk,
                                          exclude_radius=exclude_radius,
                                          refine_pad=refine_pad,
                                          min_score=min_score,
                                          scales=[_s], blob=blob))
            acc.sort(key=lambda d: -float(d.get("score", 0.0)))
            # 同一处被不同比例各报一次的, 只留分高的那一次 —— 否则短名单会被
            # 同一个位置的重复项占满, 真正的"第二个说得通的地方"反而挤不进去。
            dedup: List[Dict[str, Any]] = []
            for c in acc:
                if any(math.hypot(float(c["x"]) - float(d["x"]),
                                  float(c["y"]) - float(d["y"])) < 6.0
                       for d in dedup):
                    continue
                dedup.append(c)
                if len(dedup) >= max(1, int(topk)):
                    break
            return dedup
        _s0 = _scales[0]
        pyr = blob if blob is not None else build_map_pyramid(map_gray, 5)
        if len(pyr) < 2:
            return []
        lv = max(1, min(int(level), len(pyr) - 1))
        small = pyr[lv]
        p = np.asarray(frame_gray, dtype=np.float32)
        _fh0, _fw0 = p.shape[:2]
        if abs(_s0 - 1.0) > 1e-6:
            # 比例 != 1: 先把帧缩到"它与地图同尺度"的大小再走金字塔。
            p = cv2.resize(p, (max(8, int(round(_fw0 * _s0))),
                               max(8, int(round(_fh0 * _s0)))),
                           interpolation=(cv2.INTER_AREA if _s0 < 1.0
                                          else cv2.INTER_CUBIC))
        for _ in range(lv):
            p = cv2.pyrDown(p)
        if min(small.shape) <= p.shape[0] + 2 or min(small.shape) <= p.shape[1] + 2:
            return []
        scores = cv2.matchTemplate(small, p, cv2.TM_CCOEFF_NORMED)
        f = float(2 ** lv)
        peaks = _topk_peaks(scores, int(topk), int(exclude_radius),
                            min_score=float(min_score))
        base = pyr[0]
        bh, bw = base.shape[:2]
        # ⚠ 帧尺寸**必须**用"基图上的那个数组" (p.shape << lv), 而且**只能用这一套**。
        # 踩过的坑: 一边用 p.shape<<lv (112), 一边用原帧尺寸 (109), 两者混用会让
        # 报告出来的中心**恒定偏 3.35px** —— 每一帧一模一样的偏移, 是系统性换算错误
        # 的指纹, 不是匹配误差。
        # 顺序也很重要: fw/fh 必须在 _pad **之前**算出来 (下面 _pad 的上限要用到它)。
        fh, fw = int(p.shape[0]) * (2 ** lv), int(p.shape[1]) * (2 ** lv)
        _ref_full = np.asarray(frame_gray, dtype=np.float32)
        if _ref_full.shape[:2] != (fh, fw):
            # 参考帧与 p 严格同尺寸: 模板尺寸、窗口尺寸、报出去的中心, 三者同一套数。
            _ref_full = cv2.resize(
                _ref_full, (fw, fh),
                interpolation=(cv2.INTER_AREA
                               if fw * fh < _ref_full.shape[0] * _ref_full.shape[1]
                               else cv2.INTER_CUBIC))
        # ⚠ 精修**必须搜一整块**, 不能只搜"粗峰换算过来的那个点": 粗尺度上的
        # ±1 个像素 = 基图 ±f 个像素 (level=3 就是 ±8px), 而粗峰自身还有半个
        # 粗像素的量化误差。窗口给足, 让全分辨率匹配自己去里面挑真正的峰。
        _pad = int(refine_pad) if refine_pad else max(REFINE_PAD, int(4 * f))
        _pad += int(round(COARSE_EXTRA * f))
        # **上限: pad 不能大到"窗口根本没地方放"**。地图只比模板大一点点时
        # (388x335 配 109x122 的捕捉框), level=3 算出来的 pad=76 会让窗口一路被
        # 推到地图角上 —— 实测过: 那一档的榜首误差会从 3px 变成 36~200px。
        # 夹到"窗口居中时还放得下"的程度, 保证下面的 x0 区间恒非空。
        _pad = int(max(0, min(_pad, max(0, bw - fw) // 2, max(0, bh - fh) // 2)))
        out: List[Dict[str, Any]] = []
        for (px, py, cs) in peaks:
            # 粗峰的"像素角" -> 基图坐标。matchTemplate 的峰是**模板左上角**,
            # 不是中心, 所以要 +半个粗模板; 这里直接用粗峰中心 (已含半像素量化)
            # 换算, 后面精修会把这个粗糙的点纠正回来 (实测误差 <=1px)。
            gx = int(round((px + 0.5) * f))
            gy = int(round((py + 0.5) * f))

            # ── 精修窗口: 用**一次夹取**保证"窗口整体在图内 且 模板放得下" ──
            # 之前这里写错过两次, 教训是: 把两个约束分开算、再嵌套 clip, 一定会
            # 在"地图只比模板大一点点"时把窗口推到角上 (实测误差 36~200px) 或者
            # 算出小于模板的窗口 (候选被整段丢掉, 短名单空表)。
            # 唯一不会错的写法: 先算**窗口左上角的合法区间**, 且这个区间恒非空:
            #   左上角 <= bw - fw            (模板放得下)
            #   左上角 >= 0                  (在图内)
            # pad 自己已经被夹到 (bw - fw - 1)//2 以内, 所以下面这个 clip 的下界
            # 永远 <= 上界, 不会出现"反向区间"。
            _hi_x = max(0, bw - fw)
            _hi_y = max(0, bh - fh)
            x0 = int(np.clip(gx - fw / 2.0 - _pad, 0, _hi_x))
            y0 = int(np.clip(gy - fh / 2.0 - _pad, 0, _hi_y))
            x1 = int(min(bw, x0 + fw + 2 * _pad))
            y1 = int(min(bh, y0 + fh + 2 * _pad))
            win = base[y0:y1, x0:x1]
            if win.shape[0] < fh or win.shape[1] < fw:
                continue
            # 参考帧用上面算好的那一份 —— 模板尺寸与窗口尺寸永远是同一套数。
            sc = cv2.matchTemplate(win, _ref_full, cv2.TM_CCOEFF_NORMED)
            _mn, mx, _mnl, mxl = cv2.minMaxLoc(sc)
            rx, ry = int(mxl[0]), int(mxl[1])
            out.append({
                "x": float(x0 + rx + fw / 2.0),
                "y": float(y0 + ry + fh / 2.0),
                "score": float(mx),
                "coarse": float(cs),
                "level": int(lv),
                # "实时帧像素 / 地图像素"。调用方拿它把自己的坐标换回地图像素。
                "scale": float(_s0),
                "win": (x0, y0, x1, y1),
            })
        out.sort(key=lambda d: -d["score"])
        return out
    except Exception:
        return []


# ══════════════════════════════════════════════════════════════════════════
# 给 Localizer 用的一层: "先全图粗搜 -> 再让 Localizer 自己给候选打分"
# ══════════════════════════════════════════════════════════════════════════
# 为什么不让这个模块自己算分数: Localizer 的打分带着它自己的一套规则
# (两条通道 lp/bp、中心图标挖洞、裁剪比例、分数门), 在别处重算一遍等于把
# 那些规则抄第二份 —— 抄错了不会报错, 只会让"重锁"跟"跟踪"给出不一致的分数。
# 所以这里只负责"在哪儿找", 分数一律交给 Localizer 的 _score_at。
# ══════════════════════════════════════════════════════════════════════════


def shortlist_map_xy(map_gray, frame_gray,
                     scales: Optional[Sequence[float]] = None,
                     level: int = 3, topk: int = 5,
                     blob: Optional[Any] = None) -> List[Tuple[float, float, float]]:
    """返回候选的 **(地图像素 x, 地图像素 y, 分数)** 列表。

    ⚠ **坐标必须是地图像素, 不要在这里乘 scale**。踩过的坑: 早先这一版把结果
    乘上"实时像素/地图像素"当成实时帧坐标交出去, 而 Localizer 拿它去做
    live -> map 的反向换算, 于是坐标跑到地图外 (实测 449 > 地图宽 401),
    候选**全部被静默丢弃** —— 表现是"开关打开了但一次都没用上",
    而日志里什么都看不到。所以这里只做一件事: 把 coarse_to_fine 的结果原样
    交出去, 换算交给调用方用**它自己的**定标去做 (只有它知道 crop_frac 那一刀)。
    """
    if cv2 is None or map_gray is None or frame_gray is None:
        return []
    try:
        _scales = list(scales) if scales else [1.0]
        cands = coarse_to_fine(map_gray, frame_gray, level=level, topk=topk,
                               scales=_scales, blob=blob)
        out: List[Tuple[float, float, float]] = []
        for c in cands:
            try:
                out.append((float(c["x"]), float(c["y"]),
                            float(c.get("score") or 0.0)))
            except Exception:
                continue
        return out
    except Exception:
        return []
