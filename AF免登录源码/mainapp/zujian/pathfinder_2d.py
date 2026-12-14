# -*- coding: utf-8 -*-
"""2D 游戏自动寻路的**引导层** (纯逻辑: 不含 Qt, 不注入任何真实输入)。

为什么单独一个模块
==================
3D 与 2D 的差别**不在规划, 在"怎么把一条路线变成输入"**:

  * **3D**: 移动方向 = **镜头朝向**。角色只会朝镜头正前方走, 所以闭环是
    "转向环" —— 先转对镜头, 再按住前进键。产物是"按键占空比"。
  * **2D** (俯视 / 斜 45° / 横版): 移动方向 = **指针落点 (或点击点) 相对角色的
    方向**。角色朝向自动跟随移动方向, "镜头没对准"这件事不存在。所以闭环是
    "落点环" —— 把指针 (或点击) 放到**正确的世界位置**上, 角色自己会朝那儿走。
    产物是"客户区上的一个点 + 左键状态"。

于是 2D 这一层只需要回答三个问题, 整个模块就是这三件事:

  1. 地图坐标 -> 游戏客户区坐标 的变换是什么  -> ViewMap
  2. 这一拍指针应该落在**哪个世界点**上       -> 前视点由 PathFollower 给,
                                                这里负责把它"安全化"
  3. 什么时候**重新点击**才既不让角色停下、又不
     把它点得一顿一顿 / 走过头                -> ClickPlanner

设计依据 (公开文献与工业实践, 逐条对应到实现)
==============================================
* **点击移动 (click-to-move) 的闭环本质是"路点跟随"**: 暗黑类 ARPG / 传奇类
  MMO / RuneScape 一类游戏的移动接口只有"点一个世界坐标, 角色自己寻路过去"。
  自动化侧能做的最稳的事不是"按住不放", 而是**送达下一个路点**并在到达后立刻
  送达再下一个 —— 也就是把游戏自带的寻路当成一个"点到点执行器"来用
  (openkore / Ragnarok Online 系 bot、ExileApi / Path of Exile 系插件走的就是
  这条路: 它们不模拟摇杆, 只反复下发目标坐标)。
* **落点宁可近、不可远**: 比例 (客户区像素/地图像素) 估偏时, "点远了"会让角色
  冲过目标并且撞进没规划过的地形; "点近了"只是点得勤一点。这是**代价不对称**,
  所以未知时初值取保守侧, 见 ViewMap.prior_is_conservative。
* **点击节流**: 同一个位置连续点击在多数游戏里等于"取消当前寻路、重新寻路",
  表现出来就是角色走两步停一下。所以重新点击必须有最小间隔, 且判据是
  "**上一个落点已经用完了**"而不是"每一拍都点"。
* **绝对坐标注入而不是相对位移**: 3D 靠相对位移推镜头; 2D 的点击是一个**屏幕
  位置**, 只能用绝对移动。这一点决定了 2D 必须走前台注入通道 (后台 PostMessage
  的绝对移动只对少数游戏有效), 见 pathfinder_playback_panel.NativeInputSink。
* **"角色在画面正中"是最便宜、也最常成立的先验**: 2D 俯视游戏的镜头绝大多数
  是硬跟随。拿它当默认锚点就不需要任何目标检测 (YOLO) —— YOLO 只在"镜头不是
  硬跟随"或"要点屏幕上的动态目标 (怪/NPC/掉落)"时才有必要。

坐标与角度的**唯一约定** (与 pathfinder_playback 完全一致, 也是现场最容易搞反的)
================================================================================
* 引擎内部一律**地图像素** (x 向右, y 向下); 本模块只有 ViewMap 的几个方法是
  **游戏客户区像素** (同样 x 向右, y 向下, 原点在客户区左上角)。
* 角度一律**罗盘角**: 0 = 屏幕正上方 (北), 顺时针为正 (东 = +90°);
  方向向量 = (sin h, -cos h)。
* ViewMap.rot_deg 的含义是「**地图的北在屏幕上指向哪个罗盘角**」。地图北朝上的
  游戏一律 0; 等距 (isometric) 且按键沿格子轴走的游戏常常是 ±45;
  只有"小地图不转、主画面转了"的游戏才需要真去量。
"""

from __future__ import annotations

import math
from typing import Any, Dict, Optional, Sequence, Tuple

# ══════════════════════════════════════════════════════════════════════════
# 小工具 (本模块**不依赖** pathfinder_playback / pathfinder_core, 好让它能被
# 单独 import 进离线自检; 三个函数都只有几行, 重复一份比引入反向依赖划算)
# ══════════════════════════════════════════════════════════════════════════


def wrap_pi(a: float) -> float:
    """把角度折到 (-pi, pi]。裸减法在跨 ±180° 时会给出 359° 这种假误差。"""
    try:
        a = float(a)
    except Exception:
        return 0.0
    while a > math.pi:
        a -= 2.0 * math.pi
    while a <= -math.pi:
        a += 2.0 * math.pi
    return a


def ang_diff(a: float, b: float) -> float:
    """a - b 的夹角 (走 wrap_pi)。"""
    return wrap_pi(float(a) - float(b))


def bearing_of(dx: float, dy: float) -> float:
    """地图/屏幕位移 -> 罗盘角 (0=上, 顺时针为正)。"""
    return math.atan2(float(dx), -float(dy))


def dir_of(h: float) -> Tuple[float, float]:
    """罗盘角 -> 单位向量 (x 右, y 下)。与 bearing_of 互逆。"""
    return (math.sin(float(h)), -math.cos(float(h)))


def _f(st: Dict[str, Any], key: str, dflt: float) -> float:
    try:
        v = (st or {}).get(key, dflt)
        if v is None or v == "":
            return float(dflt)
        return float(v)
    except Exception:
        return float(dflt)


def _b(st: Dict[str, Any], key: str, dflt: bool = False) -> bool:
    try:
        v = (st or {}).get(key, dflt)
    except Exception:
        return bool(dflt)
    if isinstance(v, str):
        return v.strip().lower() not in ("0", "false", "no", "off")
    return bool(v)


def _i(st: Dict[str, Any], key: str, dflt: int) -> int:
    try:
        v = (st or {}).get(key, dflt)
        if v is None or v == "":
            return int(dflt)
        return int(float(v))
    except Exception:
        return int(dflt)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def agree_median(cands, need: int, band: float):
    """从候选里挑出**最大的一撮互相一致**的样本, 返回它们的中位数。

    一致 = 这一撮里最大 / 最小 <= band。凑不齐 need 个就返回 None (宁可不学)。

    取中位数而不是平均: 一撮里混进一个偏大的, 平均会被它拽走, 中位数不会。
    用"一撮"而不是"全部": 假样本是散开的, 真样本扎堆 —— 只要求存在一撮一致的,
    旧样本就不会把新样本永远挡在外面。
    """
    try:
        if len(cands) < int(need):
            return None
        s = sorted(float(c) for c in cands)
    except Exception:
        return None
    best = None
    for i in range(len(s)):
        j = i
        while j + 1 < len(s) and s[j + 1] <= s[i] * float(band):
            j += 1
        if (j - i + 1) >= int(need) and (best is None or (j - i) > (best[1] - best[0])):
            best = (i, j)
    if best is None:
        return None
    grp = s[best[0]:best[1] + 1]
    n = len(grp)
    # 偶数个取中间两个的平均 —— 取"上面那个"会让结果系统性地偏大, 而比例偏大
    # 恰恰是最危险的那一侧 (点得太远)。
    return grp[n // 2] if n % 2 else 0.5 * (grp[n // 2 - 1] + grp[n // 2])


# ══════════════════════════════════════════════════════════════════════════
# 1) 视图变换: 地图像素 <-> 游戏客户区像素
# ══════════════════════════════════════════════════════════════════════════

class ViewMap:
    """地图像素 <-> 游戏客户区像素 的变换, 外加比例的**在线辨识**。

    模型 (2D 游戏镜头只有"等比缩放 + 旋转 + 平移"这三件事, 没有透视)::

        client = anchor_c + k * R(rot) * (map - anchor_m)

    展开::

        dx = mx - ax;  dy = my - ay
        cx = ac.x + k * ( dx*cos(t) - dy*sin(t) )
        cy = ac.y + k * ( dx*sin(t) + dy*cos(t) )

    三个量的来历:

    * rot_deg —— **地图的北在屏幕上指向哪个罗盘角**。北朝上的 2D 游戏一律 0;
      等距视角且按键沿格子轴的常常是 ±45; 只有"小地图不转、主画面转了"的少数
      游戏才不是 0。它是**标定项**, 不在线辨识 —— 转错方向会稳定地把角色送向
      侧方, 而这种错误在线辨识看不出来 (它拿到的样本同样是"错的但自洽的")。
    * k (screen_per_map) —— 客户区像素 / 地图像素。**唯一必须知道、又最难猜的
      量**, 所以它可以在线辨识 (见 note_click / observe): 我们点击屏幕上的某一
      点, 角色最终走到地图上的某一点, 两个位移的比值就是 k。
    * anchor —— 两个模型:
        - follow (默认, 绝大多数 2D 游戏): 镜头硬跟随, 角色恒在画面同一处。
          anchor_m = **角色当前地图位置** (每拍更新), anchor_c = 客户区中心 +
          用户给的偏移 (角色不在正中时填偏移)。
        - fixed (全图可见 / 固定视角): 画面不随角色滚动。anchor_m / anchor_c
          是一次标定出来的常量, 与角色无关。

    **代价不对称** (为什么初值宁可偏大): k 估大了 -> 同样的地图距离会算成更长
    的屏幕距离 -> 点得比"刚好"远一点, 角色走到落点后由下一次点击接手, 最多是
    多点几次; k 估小了 -> 点得不够远, 角色走两步就停, 而"停住"又会被卡死检测
    当成卡住。所以未知时的先验一律取保守侧。
    """

    def __init__(self, st: Optional[Dict[str, Any]] = None):
        self.st = dict(st or {})
        self.rot = math.radians(_f(self.st, "view_rot_deg", 0.0))
        # 投影类型:
        #   rot —— 等比缩放 + 旋转。北朝上的俯视 / 斜 45° 视角都是它。
        #   iso —— **2:1 等距** (经典斜 45° 瓦片)。它不是"等比缩放 + 旋转":
        #          屏幕 = ((mx-my)*TW/2, (mx+my)*TH/2), 是一个**剪切**,
        #          只有 TW==TH 时才退化成旋转。用 rot 去套等距图, 角色会朝
        #          屏幕上偏 30° 的方向走 —— 而地图上看起来"方向差不多"。
        self.proj = str(self.st.get("view_proj", "rot") or "rot")
        self.tile_w = max(2.0, _f(self.st, "view_tile_w", 80.0))
        self.tile_h = max(2.0, _f(self.st, "view_tile_h", 40.0))
        # 手工填的比例 (0 = 没填, 交给在线辨识 / 保守先验)
        self.k = max(0.0, _f(self.st, "screen_per_map", 0.0))
        self.model = str(self.st.get("view_model", "follow") or "follow")
        self.auto = _b(self.st, "screen_per_map_auto", True)
        self.k_min = max(1e-3, _f(self.st, "screen_per_map_min", 0.05))
        self.k_max = max(self.k_min, _f(self.st, "screen_per_map_max", 20.0))
        self.gain = clamp(_f(self.st, "screen_per_map_gain", 0.35), 0.01, 1.0)
        # 锚点
        self.anchor_m: Tuple[float, float] = (0.0, 0.0)
        self.anchor_c: Tuple[float, float] = (
            _f(self.st, "view_anchor_x", 0.0), _f(self.st, "view_anchor_y", 0.0))
        # 客户区尺寸 (0 = 未知: 那时不做落点钳制, 只按锚点输出)
        self.view_w = max(0, _i(self.st, "view_w", 0))
        self.view_h = max(0, _i(self.st, "view_h", 0))
        self.inset = max(0.0, _f(self.st, "view_safe_inset_px", 40.0))
        # 在线辨识的状态
        self.samples = 0
        self.k_est: Optional[float] = None
        self.last_note = ""
        self._pend: Optional[Dict[str, Any]] = None
        self._still = 0.0
        self._prev: Optional[Tuple[float, float]] = None
        self._prev_t = 0.0
        self._cands: list = []          # 待凑一致的候选比例 (见 observe)

    # ------------------------------------------------------------------
    def _m0(self) -> Tuple[float, float, float, float]:
        """单位比例下的投影矩阵 (m00, m01, m10, m11)。

        真正的矩阵 = scale × 这个矩阵。把它和比例拆开, 在线辨识就只需要辨识
        **一个标量** (见 observe) —— 无论投影是旋转还是剪切, "屏幕位移长度 /
        M0·地图位移长度" 就是那个比例。
        """
        if self.proj == "iso":
            a = self.tile_w * 0.5
            b = self.tile_h * 0.5
            return (a, -a, b, b)
        c, s = math.cos(self.rot), math.sin(self.rot)
        return (c, -s, s, c)

    @property
    def scale(self) -> float:
        """当前生效的比例 (手工 > 在线辨识 > 保守先验)。"""
        if self.k > 0.0:
            return float(self.k)
        if self.k_est:
            return float(self.k_est)
        return 1.5

    def _matrix(self) -> Tuple[float, float, float, float]:
        s = self.scale
        a, b, c, d = self._m0()
        return (a * s, b * s, c * s, d * s)

    # ------------------------------------------------------------------
    def known(self) -> bool:
        """比例是否可用 (手工填了 / 辨识出来了 / 有保守先验)。"""
        return self.k > 0.0 or self.k_est is not None

    def prior_is_conservative(self) -> bool:
        """比例是不是"猜的"(没手工填也没辨识出来), 需要走保守策略。"""
        return self.k <= 0.0 and self.samples <= 0

    def effective_k(self) -> float:
        """当前可用的比例 (兼容旧名字: 它就是 scale)。"""
        return self.scale

    # ------------------------------------------------------------------
    def set_player(self, map_xy: Optional[Sequence[float]]) -> None:
        """follow 模型: 每拍把锚点搬到角色身上。"""
        if self.model == "fixed":
            return
        if not map_xy:
            return
        try:
            self.anchor_m = (float(map_xy[0]), float(map_xy[1]))
        except Exception:
            pass

    def set_anchor(self, anchor_m, anchor_c) -> None:
        """fixed 模型 (或手工标定) 用: 直接钉一组对应关系。"""
        try:
            self.anchor_m = (float(anchor_m[0]), float(anchor_m[1]))
            self.anchor_c = (float(anchor_c[0]), float(anchor_c[1]))
        except Exception:
            pass

    def set_view_size(self, w: int, h: int) -> None:
        self.view_w = max(0, int(w or 0))
        self.view_h = max(0, int(h or 0))

    def anchor_center(self) -> Tuple[float, float]:
        """客户区里"角色应该出现的位置"。

        用户偏移 (view_anchor_x/y) 是**相对客户区中心**的偏移 —— 现场量"角色在
        画面偏下一点"时填的就是那个差值, 不必去算客户区尺寸。
        """
        if self.view_w > 0 and self.view_h > 0:
            return (self.view_w * 0.5 + self.anchor_c[0],
                    self.view_h * 0.5 + self.anchor_c[1])
        return (float(self.anchor_c[0]), float(self.anchor_c[1]))

    # ------------------------------------------------------------------
    def map_to_client(self, map_xy: Sequence[float]) -> Tuple[float, float]:
        m00, m01, m10, m11 = self._matrix()
        dx = float(map_xy[0]) - self.anchor_m[0]
        dy = float(map_xy[1]) - self.anchor_m[1]
        ax, ay = self.anchor_center()
        return (ax + m00 * dx + m01 * dy, ay + m10 * dx + m11 * dy)

    def client_to_map(self, client_xy: Sequence[float]) -> Tuple[float, float]:
        """逆变换 (客户区点 -> 地图点)。

        行列式为 0 (比例被填成 0 之类) 时返回锚点本身 —— 退化成"原地不动",
        总比抛异常把整场回放打断好。
        """
        m00, m01, m10, m11 = self._matrix()
        det = m00 * m11 - m01 * m10
        ax, ay = self.anchor_center()
        u = float(client_xy[0]) - ax
        v = float(client_xy[1]) - ay
        if abs(det) < 1e-12:
            return (self.anchor_m[0], self.anchor_m[1])
        return (self.anchor_m[0] + (m11 * u - m01 * v) / det,
                self.anchor_m[1] + (-m10 * u + m00 * v) / det)

    def screen_compass(self, map_h: float) -> float:
        """地图方向 (罗盘角) -> 它在屏幕上指向的罗盘角。

        等距投影下它**不是**"加一个固定偏移": 地图正北在屏幕上是斜的, 而且
        x 轴与 y 轴的缩放倍数不同, 所以不同方向的倾斜量也不一样。只能把方向
        向量老老实实送进矩阵再取角。
        """
        dx, dy = dir_of(map_h)
        m00, m01, m10, m11 = self._matrix()
        return bearing_of(m00 * dx + m01 * dy, m10 * dx + m11 * dy)

    # ------------------------------------------------------------------
    def aim_client(self, aim_map: Sequence[float],
                   max_len_px: float = 0.0,
                   clamp_safe: bool = True) -> Tuple[float, float]:
        """把地图落点变成客户区落点, 并做**保方向**的安全化。

        两道保险, 顺序不能反:

          1. **长度限幅** (max_len_px): 落点离角色太远时, 沿着"角色 -> 落点"
             这条**射线**把它拉回来。为什么不用客户区矩形直接裁 x/y: 那会改
             方向 —— 角色会朝一个我们没规划过的方向走。
          2. **安全区**: 客户区里有一圈是不能点的 (上/左/右的 HUD、血条、
             小地图; 下沿的技能栏)。同样沿射线拉回, 不改方向。

        射线拉回是**唯一**在"点不到"时仍然保持语义的动作: 点近一点还是去同一个
        方向; 而轴对齐裁剪或"跳过这一拍"都会让角色停在半路。
        """
        ax, ay = self.anchor_center()
        cx, cy = self.map_to_client(aim_map)
        vx, vy = cx - ax, cy - ay
        L = math.hypot(vx, vy)
        if max_len_px and max_len_px > 0 and L > max_len_px:
            s = float(max_len_px) / L
            vx, vy, L = vx * s, vy * s, float(max_len_px)
        if clamp_safe and self.view_w > 0 and self.view_h > 0 and L > 1e-6:
            lim = self._ray_limit(vx, vy)
            if lim < L:
                s = max(0.0, lim) / L
                vx, vy, L = vx * s, vy * s, max(0.0, lim)
        return (ax + vx, ay + vy)

    def ray_limit_px(self, vx: float, vy: float) -> float:
        """从锚点沿 (vx, vy) 到安全区边界的**距离** (客户区像素)。

        给"把落点放到固定半径上"的调用方用 (2D 导航盘: 指针要贴外环走)。长度
        一旦是常数, aim_client 里那两道保险的第二道就**必须由调用方自己再夹
        一次** —— 否则一个画得比安全区还大的盘会把指针推到画面外, 点到的就是
        别的窗口 (HUD / 血条 / 小地图之外)。返回 inf = 未知客户区尺寸, 不夹。
        """
        return self._ray_limit(vx, vy)

    def _ray_limit(self, vx: float, vy: float) -> float:
        """从锚点沿 (vx, vy) 走到安全区边界为止的**距离** (射线与矩形求交)。

        **方向先归一化再求交**, 否则算出来的是"射线参数 t"而不是长度 —— 两个
        量纲混在一起时, 结果会小得像"落点就在角色脚下": 现场表现是角色一步都
        不走 (点到了自己身上), 而地图上那条路线看起来完全正常。
        """
        L = math.hypot(vx, vy)
        if L < 1e-9:
            return float("inf")
        ux, uy = vx / L, vy / L
        ins = self.inset
        x0, y0 = ins, ins
        x1, y1 = self.view_w - ins, self.view_h - ins
        if x1 <= x0 or y1 <= y0:
            return float("inf")
        ax, ay = self.anchor_center()
        best = float("inf")
        for (p, d, lo, hi) in ((ax, ux, x0, x1), (ay, uy, y0, y1)):
            if abs(d) < 1e-9:
                if p < lo or p > hi:
                    return 0.0          # 锚点本身就落在安全区外
                continue
            t1 = (lo - p) / d
            t2 = (hi - p) / d
            tmax = max(t1, t2)          # 沿这个方向从锚点出发, 出界的那个交点
            if tmax >= 0.0:
                best = min(best, tmax)
        return best

    def safe_span_px(self) -> float:
        """从锚点到安全区边界的**最短**距离 —— 落点长度限幅就用它。

        取最短边而不是对角线: 画面宽高比悬殊 (超宽屏) 时, 用长边会让落点跑到
        上下沿外面去, 最后还是被拉回来, 白算一次。
        """
        if self.view_w <= 0 or self.view_h <= 0:
            return 0.0
        ax, ay = self.anchor_center()
        ins = self.inset
        dx = min(ax - ins, (self.view_w - ins) - ax)
        dy = min(ay - ins, (self.view_h - ins) - ay)
        return max(0.0, min(dx, dy))

    # ------------------------------------------------------------------
    # 在线辨识: 用"点了一次, 角色走到了哪"反推 k
    # ------------------------------------------------------------------
    def note_click(self, t: float, client_pt, map_from) -> None:
        """登记一个辨识样本: 我们在 client_pt 点了一下, 当时角色在 map_from。

        **必须用点击那一瞬间的锚点**, 不能等到后面再取 —— follow 模型里锚点每拍
        都在跟着角色跑, 事后取到的锚点已经不是"点击时角色在画面哪儿"了。
        所以在点击当拍就把这几样东西冻结下来。
        """
        try:
            ax, ay = self.anchor_center()
            self._pend = {
                "t": float(t),
                "dc": (float(client_pt[0]) - ax, float(client_pt[1]) - ay),
                "m0": (float(map_from[0]), float(map_from[1])),
            }
            self._still = 0.0
            self._prev = None
            self._prev_t = float(t)
        except Exception:
            self._pend = None

    def forget_click(self) -> None:
        self._pend = None
        self._still = 0.0
        self._prev = None
        self._cands = []

    def observe(self, t: float, map_pos, speed: float) -> Optional[float]:
        """每拍喂角色位置/速度; 满足条件时更新 k 并返回新值 (否则 None)。

        判据 (四条都要成立, 少一条就会拿一个错样本把 k 带偏):

          1. **角色真的停下来了**: 游戏把角色送到落点就会停; 走两步就停的
             (撞墙 / 被顶住) 也会停, 所以还要下面三条;
          2. **走的方向对**: 停住处相对起点的方向与点击方向夹角 < 25°。
             被墙挡住滑开时会明显偏;
          3. **走得够远**: 位移小于 view_calib_min_px (地图像素) 的样本一律
             丢掉 —— 分母太小, 一点点定位噪声就能把 k 放大好几倍;
          4. **新值不离谱**: 落在先前的 [1/3, 3] 以内。这是"增益自整定"的常规
             保护 (与 3D 那边 turn_gain_min/max 同一个理由): 一次误配的位置
             跳变不该把整场回放的尺度改掉。
        """
        if not self.auto or self._pend is None:
            return None
        try:
            x, y = float(map_pos[0]), float(map_pos[1])
        except Exception:
            return None
        pend = self._pend
        m0 = pend["m0"]
        dm = math.hypot(x - m0[0], y - m0[1])
        dc = math.hypot(pend["dc"][0], pend["dc"][1])
        if dc < 8.0:
            self._pend = None
            self.last_note = "比例未学: 落点离角色太近 (这一击没有距离信息)"
            return None
        # 停下来了没有 —— 用"位置不再变"而不是速度门限: 速度是别人平滑过的,
        # 带滞后, 会让我们在还在滑行时就采样 (那时位移还没走完, k 会偏大)。
        if self._prev is not None and math.hypot(x - self._prev[0],
                                                 y - self._prev[1]) < 0.15:
            self._still += max(0.0, float(t) - self._prev_t)
        else:
            self._still = 0.0
        self._prev = (x, y)
        self._prev_t = float(t)
        need = max(0.10, _f(self.st, "view_calib_still_s", 0.35))
        if self._still < need:
            if dm > max(1e-6, _f(self.st, "view_calib_max_px", 4000.0)):
                self._pend = None          # 走太远, 早就不是这一击了
                self.last_note = "比例未学: 走的距离超出合理范围"
            return None
        self._pend = None
        # ══ **比例还是"猜的"时候, 不许拿它当尺子** ════════════════════════════
        # 下面几道门 (位移够不够大 / "它到底走到没有") 全都是拿**当前比例**去判的。
        # 而比例还只是个保守先验 (1.5 客户区像素/图素) 时, 这把尺子在自备大地图上
        # 能差十几倍 —— 于是**唯一能用来学习的样本被它自己挡掉**, 死循环:
        #   学不到比例 -> 嫌位移太小/嫌"本该走更远" -> 永远学不到。
        # 现场日志正是这个 (用户贴的): 每次点击只走 6~12 图素, 而门限是 12,
        # 于是满屏「比例未学: 位移太小」。而那一击其实**走得干干净净**。
        # 所以"先验阶段"只按物理上说得过去判: 位移 >= 4 图素、方向一致、
        # 算出来的值在合理区间 —— 学到之后 (prior_is_conservative 变假) 这些门
        # 立刻恢复原样, 继续防"被打断/被挡住"的假样本。
        _prior_only = self.prior_is_conservative()
        _min_px = max(1.0, _f(self.st, "view_calib_min_px", 12.0))
        if _prior_only:
            _min_px = min(_min_px, 4.0)
        if dm < _min_px:
            self.last_note = "比例未学: 位移太小 (%.1f 图素), 噪声会把它放大" % dm
            return None
        # 把地图位移过一遍**单位投影**, 得到它在"比例 = 1"时应该在画面上有多长。
        # 后面每一步都在这一个量上做 —— 它是唯一和投影类型无关的公共尺度
        # (旋转也好、等距剪切也好, 单位投影一过就都变成"屏幕长度"了)。
        m00, m01, m10, m11 = self._m0()
        mdx, mdy = x - m0[0], y - m0[1]
        pdx = m00 * mdx + m01 * mdy
        pdy = m10 * mdx + m11 * mdy
        span0 = math.hypot(pdx, pdy)
        if span0 < 1e-6:
            return None
        # 方向一致。**两边必须在同一个空间里比**: 点击点是**客户区**位移, 角色走
        # 的是**地图**位移 —— 拿地图角直接和客户区角比, 只有"视图不旋转"那一档
        # 才碰巧成立, 等距与旋转画面下会一律判成"方向不对", 于是比例永远学不出来
        # (而现场看起来只是"它一直点得不准")。
        ang_c = bearing_of(pend["dc"][0], pend["dc"][1])
        if abs(ang_diff(bearing_of(pdx, pdy), ang_c)) > math.radians(
                clamp(_f(self.st, "view_calib_agree_deg", 25.0), 1.0, 90.0)):
            self._cands = []
            self.last_note = "比例未学: 走的方向与点击方向不符 (被挡偏了)"
            return None
        # **"它到底有没有走到"这一问只有一个便宜的答案**: 我们当初是按当前的
        # 比例算出"这一击该走多远"才点的 (asked = dc/scale, **同一个单位投影下的
        # 长度**)。角色实际走的比它短得多 -> 它不是走到了, 是**被打断 / 被墙挡住 /
        # 被顶住**了。这一类样本的位移偏小, 算出来的比例偏大好几倍; 而偏大的比例
        # 又让下一次点得更远、走得更短 —— 一发散就再也回不来
        # (离线实测: 真值 0.5 被顶到 11)。
        # 比例估错本身不要紧: 估大了实际走得更远、估小了走得更近, **两种情况都会
        # 超过 asked 的一个折扣**, 所以这道门不会把正常样本挡掉。
        # 两边的单位必须一致 (都是 span0 那种"过完单位投影的长度") —— 拿原始地图
        # 距离去和 asked 比, 等距投影下会差着几十倍, 正常样本会被整批挡掉。
        # ⚠ **先验阶段跳过这道门**: 它拿"当前比例"算 asked, 而先验 (1.5) 在大地图
        # 上能把 asked 放大十几倍 —— 现场就是「只走了 8 (按当前比例本该走 127)」,
        # 把好样本判成"被挡住了"。学到之后这道门立刻恢复 (它防的是真被打断的样本)。
        if not _prior_only:
            asked = dc / max(1e-6, self.scale)
            if span0 < asked * clamp(_f(self.st, "view_calib_reach", 0.6), 0.05, 1.0):
                self._cands = []
                self.last_note = ("比例未学: 只走了 %.0f (按当前比例本该走 %.0f)"
                                  " —— 多半是被挡住/被打断了" % (span0, asked))
                return None
        k_new = dc / span0
        if k_new < self.k_min or k_new > self.k_max:
            self._cands = []
            self.last_note = ("比例未学: 算出来 %.3f 超出允许范围 [%.2f, %.1f]"
                              % (k_new, self.k_min, self.k_max))
            return None
        # **样本必须成组一致才采信** —— 这是这一整套里最容易写错、代价也最大的
        # 一处。单看一个样本, "角色走到了点击点"与"角色被打断/被挡住, 只走了一
        # 小段就停了"是**分不开的**: 两者的方向都对, 只是后者位移偏小, 于是算出
        # 来的 k 偏大好几倍; 而偏大的 k 又让下一次点得更远、位移更小 —— **一发散
        # 就再也回不来** (离线实测: 5 个样本把真值 0.5 顶到 9.95, 角色从此原地
        # 打转)。真样本扎堆、假样本散开, 用"几个样本互相一致"就能把它们分开,
        # 与定位那边「连续几拍指向同一处才收下」是同一条思路。
        self._cands.append(k_new)
        if len(self._cands) > 8:
            del self._cands[:-8]
        need = max(1, _i(self.st, "view_calib_need", 2))
        band = max(1.05, _f(self.st, "view_calib_band", 1.6))
        k_obs = agree_median(self._cands, need, band)
        if k_obs is None:
            self.last_note = "比例待定: %d/%d 个样本一致" % (len(self._cands), need)
            return None
        # 合理性闸门。**放到 5 倍而不是 3 倍**: 3 倍恰好把"手填的值差 3 倍"
        # 这一种**必须纠正**的常见情形挡在了外面 —— 而"两个互相一致的样本"
        # 已经比单个样本可信得多, 不需要再靠一个很紧的闸门去防误配。
        base = self.k if self.k > 0 else (self.k_est or 0.0)
        if base > 0 and (k_obs < base / 5.0 or k_obs > base * 5.0):
            self._cands = []
            self.last_note = ("比例未学: 新值 %.3f 与当前 %.3f 差得太远 (一次误配"
                              "不该把整场的尺度改掉)" % (k_obs, base))
            return None
        if base <= 0 or k_obs < base * 0.6 or k_obs > base * 1.7:
            # **差得远就不是"修正"能解决的事了**: 先前那个值本来就是错的, 慢慢
            # 用 EMA 挪过去要十几次点击, 而这十几次里角色一直在按错的距离走
            # (现场就是"前十几秒它一直在乱跑, 之后才突然正常")。已经有几个互相
            # 一致的样本打底, 直接换掉它。
            self.k = float(k_obs)
        else:
            g = self.gain
            self.k = (1.0 - g) * base + g * k_obs
        self.k_est = self.k
        self.samples += 1
        self._cands = []
        self.last_note = "比例辨识: %.3f (样本 %d)" % (self.k, self.samples)
        return self.k

    def snapshot(self) -> Dict[str, Any]:
        return {"model": self.model, "proj": self.proj,
                "rot_deg": math.degrees(self.rot),
                "tile": (self.tile_w, self.tile_h),
                "screen_per_map": self.scale,
                "manual": self.k > 0.0, "samples": self.samples,
                "anchor_m": tuple(self.anchor_m),
                "anchor_c": self.anchor_center(),
                "view": (self.view_w, self.view_h), "note": self.last_note}


# ══════════════════════════════════════════════════════════════════════════
# 2) 引导: 指针落点 + 点击时机
# ══════════════════════════════════════════════════════════════════════════

# 2D 引导方式 (与界面下拉框一一对应)
# "角色已经站住了"的时长门限 (秒)。它只服务**标定让路**那一处: 让路存在的理由是
# "让这一击走完、角色停下来", 所以角色一停住 (连续这么久没挪窝) 它就该收手。
# ⚠ 这**不是**一条"停住多久就重新点一下"的判据 —— 那条判据 (以及它的两个参数
# 「停住重发时间 / 停住判定的速度」) 已按用户要求整个删除, 见 ClickPlanner 的
# docstring 与 step() 里那两处说明。
STILL_DONE_S = 0.60

# ══ 内部安全网: "人停住了还没有更近" -> 再点一下 ═════════════════════════════
# ⚠ 这两个数**曾经是设置项** (界面上叫「停住重发时间 / 停住判定的速度」,
#   键名 click_stale_s / click_stall_speed)。用户明确要求把那两行连同功能一起删掉
#   ("我希望的是完全没有这两行相关的功能"), 所以: 界面行、DEFAULTS 键、语言表文案
#   全都删了, 老卡片里存的值也没人再读。
#
#   但**这条判据本身必须留下**, 而且是固定值、不再给旋钮 —— 原因是实测的:
#   点击移动里"角色停在半路不动"是真实会发生的 (被怪顶住 / 这一下指令被 UI 吃掉 /
#   我们按错的屏幕比例算出的落点它根本走不到), 不补一下它就永远停在那儿。
#   离线回归 tools/pf_2d_check.py 的 [17] 节 (自备大地图, 真值比例 22 而引擎先验
#   1.5) 就是活证据: 把这条判据删掉之后, 角色在第一击之后**再也不会动**,
#   距离目标 800 图素、状态还挂在 running。
STALL_RESEND_S = 0.60      # 停住这么久还没有更近 -> 重发一次点击
STALL_SPEED_PX_S = 6.0     # 速度低于它才算"停住" (地图像素/秒)

STEER_CLICK = "click"     # 点击游戏画面 (click-to-move) —— 最多数 2D 网游
STEER_HOLD = "hold"       # 按住左键不放 (按住往指针方向走)
STEER_CURSOR = "cursor"   # 只移动指针, 不点击 (角色朝光标方向走)
STEER_KEYS8 = "keys8"     # 键盘八向 (2D 里 WASD 是屏幕方向, 不需要标定比例)
STEERS = (STEER_CLICK, STEER_HOLD, STEER_CURSOR, STEER_KEYS8)


class ClickPlanner:
    """点击/指针的时机控制 —— 2D 引导的"执行器"。

    它只做一件事: 给定"这一拍照着路线该去哪儿" (aim_map), 决定
    **指针放到哪、左键按不按**。四种引导方式的差别全部收在这里:

      click  —— 每到一个新路点"点一下" (按住 click_hold_s 再松开), 点完
                **不再动鼠标**。为什么点完不动: 很多 2D 游戏鼠标移动本身也会
                带视角/朝向, 点击模式下多动一次是白送一个副作用。
      hold   —— 左键全程按住, 指针每拍跟着前视点走。MOBA 与"按住持续移动"
                的游戏用这一档。
      cursor —— 只移动指针, 从不点击。角色朝光标方向走的游戏用这一档。
      keys8  —— 一个指针都不发, 改由按键表达方向 (见 Keys8)。

    **重新点击的三条判据** (少一条都会在现场看到一种明确的坏现象):

      * start    —— 还没有落点 (起步那一击)。**硬判据**。
      * reach    —— 上一个落点已经走到了。少了它: 角色停在半路不动, 而路线
        还画着 —— 现场就是"走一半就站住了"。**硬判据**。
      * repoint  —— **路线拐弯了**: 从角色看过去, 新的前视点与手上这个落点
        差了 click_repoint_deg 以上。少了它: 角色会一直朝那个已经作废的落点走,
        撞进没规划过的地形。**硬判据**。

      * stall    —— **人停住了** (速度低于 STALL_SPEED_PX_S), 而且已经停了
        STALL_RESEND_S 秒还没有更近。少了它: 被打断 / 被顶住 / 我们按错的屏幕比例
        算出的落点它走不到 (实测: 自备大地图真值比例 22 而先验 1.5 时, 一击只走
        4 图素) 之后**再也不会动**。

    ⚠ 第四条那两个数是**写死的常量, 不是设置项**。它们**曾经**是界面上的
    「停住重发时间 / 停住判定的速度」两行 (键名 click_stale_s / click_stall_speed),
    用户明确要求把那两行连同功能一起删掉 —— 所以界面行、DEFAULTS 键、四种语言的
    文案全删, 老卡片里存的值也没人再读; 而**判据本身留着当安全网** (见
    STALL_RESEND_S 那段: 删掉它, 上面那个自备大地图的场景会直接卡死在半路)。

    为什么剩下的判据**不是**"每 X 秒无条件重发一次" (这是最容易写错的一处):
    点击移动里每一次点击都会让**游戏自己重新寻路**。角色绕障碍时走得比直线远,
    无条件重发就会不停地把它的路清掉重算 —— 现场表现正是社区里那句
    "走两步停一下、路线来回改"。所以重发必须挂在"**没有进展**"上, 而且再加一道
    "**人也确实没在动**": 角色正沿着游戏自己的绕行路线走 (速度不低) 时, 直线
    距离暂时变大是正常的, 这时候打断它只会让它永远绕不出去。
    (参数取值参考 OpenKore 的 ai_move_retry 0.4s / ai_move_giveup 1.2s —— 公开的
    点击移动 MMO 参数基准。)

    反过来, **最小间隔** (min_gap) 是防"点太勤": 同一个位置连续点击在多数游戏
    里等于"取消当前寻路、重新寻路", 表现出来就是走两步停一下。
    """

    def __init__(self, st: Optional[Dict[str, Any]] = None):
        self.st = dict(st or {})
        self.mode = str(self.st.get("steer_2d", STEER_CLICK) or STEER_CLICK)
        if self.mode not in STEERS:
            self.mode = STEER_CLICK
        self.last_aim: Optional[Tuple[float, float]] = None
        self.last_t = -1e9
        self.last_click_t = -1e9
        self.press_until = -1e9
        self._still = 0.0
        self._prev = None
        # "停住"窗口判据的锚点 (见 step 里那一段): 当前窗口的起点位置与时刻。
        self._still_xy: Optional[Tuple[float, float]] = None
        self._still_t = -1e9
        # 内部安全网 (STALL_RESEND_S) 的计时起点 —— 不是设置项, 见那段说明。
        self._stale_t0: Optional[float] = None
        self.clicks = 0
        self.reason = ""
        self.did_click = False

    # ------------------------------------------------------------------
    def reset(self):
        self.last_aim = None
        self.last_t = -1e9
        self.last_click_t = -1e9
        self.press_until = -1e9
        self._still = 0.0
        self._prev = None
        self._still_xy = None
        self._still_t = -1e9
        self._stale_t0 = None
        self.clicks = 0
        self.reason = ""
        self.did_click = False

    def wants_pointer(self) -> bool:
        return self.mode in (STEER_CLICK, STEER_HOLD, STEER_CURSOR)

    # ------------------------------------------------------------------
    def step(self, t: float, dt: float, pos, aim_map, speed: float,
             brake: bool, arrived: bool, calib_hold: bool = False) -> Dict[str, Any]:
        """算这一拍的动作。

        返回::

            {"aim": (mx, my) | None,   # 指针应该落在**地图**上的哪个点
             "lmb": bool,              # 左键是否应当按住
             "click": bool,            # 这一拍是不是"新发起的一次点击"
             "reason": str}            # 为什么 (进日志/遥测)
        """
        out = {"aim": None, "lmb": False, "click": False, "reason": ""}
        self.did_click = False
        if arrived:
            self.reason = "已到达"
            out["reason"] = self.reason
            return out
        if not self.wants_pointer():
            return out
        dt = max(0.0, float(dt))
        try:
            px, py = float(pos[0]), float(pos[1])
        except Exception:
            return out
        # 停住判定 (给 stall 与"标定让路"的提前退出用)。与 3D 那边同一条理由:
        # **用位置自己算, 不信外部给的速度** —— 速度是平滑过的, 判"站住了没有"
        # 会晚一拍。
        #
        # ⚠ **判据必须是"一个时间窗里挪了多少", 不是"这一拍挪了多少"**。
        # 原来是一拍位移 < 0.2 图素就加时间, 否则清零 —— 20Hz 下等于"速度 <
        # 4 图素/秒", 而模板匹配的**亚像素抖动**只要超过它, 计时就永远回到 0。
        # 现场后果不是"判晚一拍", 而是**整段逻辑失效**: 标定期靠"停住"提前退出
        # (见下面 calib_hold), 抖一下 → _still 恒为 0 → 让路永远走满 view_calib_hold_s
        # → 每一击都被吞 3 秒 → 角色拿着作废的落点一路直走 (用户原话: "导航标转了,
        # 鼠标不跟着转, 还是直走")。窗口判据对抖动是免疫的: 真停住时窗口里位移
        # 就是抖动那一点点; 真在走时窗口里位移是 speed × 窗口, 差着几十倍。
        _win = max(0.2, _f(self.st, "click_still_win_s", 0.60))
        _tol = max(0.2, _f(self.st, "click_still_px", 1.5))
        if self._still_xy is None or (float(t) - float(self._still_t)) >= _win:
            self._still_xy = (px, py)
            self._still_t = float(t)
        else:
            if math.hypot(px - self._still_xy[0],
                          py - self._still_xy[1]) >= _tol:
                # 这个窗口里真的动了 -> 从头开始计时
                self._still_xy = (px, py)
                self._still_t = float(t)
                self._still = 0.0
            else:
                self._still = max(self._still, float(t) - self._still_t)
        self._prev = (px, py)

        if self.mode in (STEER_HOLD, STEER_CURSOR):
            # 连续引导: 指针每拍都跟着前视点, 不存在"重新点击"这回事。
            if brake:
                # 收尾: 把指针**收回角色身上** = 零方向 = 停。
                # 只松开左键对 cursor 模式是没用的 —— 那个模式压根没按过键,
                # 不把指针收回来角色会一直朝前走到撞墙。
                out["aim"] = (px, py)
                out["lmb"] = False
                self.reason = "收尾: 指针收回角色"
            else:
                out["aim"] = (float(aim_map[0]), float(aim_map[1]))
                out["lmb"] = (self.mode == STEER_HOLD)
                self.reason = "指针跟随" + ("(按住)" if out["lmb"] else "")
            self.last_aim = out["aim"]
            out["reason"] = self.reason
            return out

        # ---- click 模式 ----
        gap = float(t) - self.last_click_t
        hold = max(0.02, _f(self.st, "click_hold_s", 0.06))
        # 0.05 是地板: 这一项已经从界面上删掉了 (它只是"按需重发"那一路的刹车),
        # 而卡片里可能还留着用户当时填的 0 —— 没有地板的话每一拍都能点一下。
        # 想要"固定节拍"请用 click_every_s (见下面那一段)。
        min_gap = max(0.05, _f(self.st, "click_min_gap_s", 0.20))
        reach = max(0.0, _f(self.st, "click_reach_px", 10.0))
        repoint = math.radians(clamp(_f(self.st, "click_repoint_deg", 22.0),
                                     1.0, 180.0))
        calib_hold_s = max(0.0, _f(self.st, "view_calib_hold_s", 3.0))

        why = ""
        if self.last_aim is None:
            why = "起步"
        else:
            d_reach = math.hypot(px - self.last_aim[0], py - self.last_aim[1])
            if d_reach <= reach:
                why = "到达落点"
            else:
                # **判据必须是"从角色看过去, 目标方向变了多少" (角度), 不能是
                # "落点在图上挪了多远" (距离)**。这两者看着差不多, 实际差得远:
                # 角色每往前走一步, 前视点也跟着往前挪一步 —— 距离判据于是在
                # **笔直的路上**也一直成立, 结果就是每 0.2 秒重点一次
                # (离线实测: 一条直路 26 次点击, 而"点太勤"正是社区里
                #  "走两步停一下、路线来回改"的成因)。角度判据对"往前走"免疫,
                # 只在**真的拐弯**时才成立。
                la = math.hypot(self.last_aim[0] - px, self.last_aim[1] - py)
                na = math.hypot(float(aim_map[0]) - px, float(aim_map[1]) - py)
                if la > 1e-6 and na > 1e-6:
                    d_ang = abs(ang_diff(
                        bearing_of(float(aim_map[0]) - px, float(aim_map[1]) - py),
                        bearing_of(self.last_aim[0] - px,
                                   self.last_aim[1] - py)))
                else:
                    d_ang = 0.0
                if d_ang >= repoint:
                    why = "路线转向"
                else:
                    # 内部安全网 (没有设置项, 见 STALL_RESEND_S 那段说明):
                    # 人停住了、而且停了这么久还没有更近 -> 再点一下。
                    if self._stale_t0 is None:
                        self._stale_t0 = float(t)
                    if max(0.0, float(speed)) > STALL_SPEED_PX_S:
                        # 还在动 -> "变远"只是它在绕路, 计时从头来 (见 docstring)。
                        self._stale_t0 = float(t)
                    elif (float(t) - self._stale_t0) >= STALL_RESEND_S:
                        why = "停住重发"
        # **标定期: 整条腿让完** —— 比例还没量出来时, 任何一条软判据只要重新点
        # 一次, 角色就**永远停不下来**, 而"它最后停在哪"正是量比例唯一的观测
        # 来源: 点得越勤 -> 越量不出来 -> 越量不出来 -> 点得越离谱。
        # (离线实测: 12 次点击、角色一次都没停, 比例始终是猜的 1.5 而真值 0.5,
        # 结果它一路冲出终点 70 图素。)
        # 只挡"上一击还没走完"的这一段, 而且**只在初始标定期间** (没有手填比例、
        # 还没量出任何样本) —— 量出来之后立刻恢复正常的点击时机, 免得把
        # "走两步停一下"的毛病带进正常回放。
        # 停住一会儿(样本已经采到)之后就**立刻结束让路** —— 不必把 3 秒耗满,
        # 否则标定一次要跑好几秒, 用户看到的是"刚开跑那几秒它一动不动"。
        # ⚠ **只让"软判据"让路** —— 「到达落点」说的是"这一击走完了, 再点一下",
        # 晚一点没关系; 而「起步」「路线转向」是**硬判据**: 它们成立恰恰说明手上
        # 那一击的落点**已经作废**。连它们一起吞掉, 角色就会拿着旧落点一路直走 ——
        # 现场就是"导航标一直在转、鼠标却不跟着转", 绿线整段切在橙线内侧, 弯越多
        # 偏得越远 (离线复现: 横向偏差从 2.4 图素漂到 126/168/222)。
        #
        # 让路本来的目的只有一个: **让角色停下来**, 好量"屏幕位移/地图位移"的比例 ——
        # 那件事只需要压住"到达落点"这一条, 不需要连拐弯一起吞。
        if why and calib_hold \
                and self._still < STILL_DONE_S \
                and (float(t) - self.last_click_t) < calib_hold_s:
            why = ""
            self.reason = "标定: 让这一击走完"

        # 收尾段 (brake): 只放行**两条硬判据**过去, 其余一律不点。
        #
        # 为什么不是"收尾就一个点都不发": 最后一击的落点必须**正好是终点**。
        # 走进收尾区时手上那一击往往还落在前视点上 (比终点差十几像素), 这时
        # 必须放行「路线转向」把它改到终点上 —— 堵死它就等于让角色停在离目标
        # 十几像素的地方, 而日志上看起来还是"正常收车" (离线实测: 固定停在
        # 距目标 11 图素处)。
        # 「起步」也要放行: 目标就在起步附近时, 第一击本来就发生在收尾区里。
        # 其余的 (到了就重点) 在收尾区里都是噪音 —— 角色已经站在落点上不动了,
        # 再点只是把它戳得一顿一顿。
        if why and brake and why not in ("路线转向", "起步"):
            why = ""
            self.reason = "收尾: 等这一击走完"
        if why and gap < min_gap:
            why = ""
        # ══ 定时点击: 填了这个数, **节拍就完全由它说了算** ═════════════════════
        # 用户明确要的就是这件事 (原话): "我希望这个就是单纯的鼠标点击一次后多久
        # 再点击的间隔"。所以这一档下上面那三条按需判据 (起步 / 到达落点 /
        # 路线转向) **全部让位** —— 否则"到达落点"照样会在每次走完
        # 一小段时插一次点击, 用户看到的就还是"我得等它走到上一次点的位置"。
        #
        # 唯一还拦它的是**收尾段** (brake): 那时角色正在贴终点, 再点一下会把它
        # 推过目标 —— 那一段交给到达判定收车。
        every = max(0.0, _f(self.st, "click_every_s", 0.0))
        if every > 0.0:
            why = "" if (brake or gap < every) else "定时重发"
        if why:
            out["aim"] = (float(aim_map[0]), float(aim_map[1]))
            out["click"] = True
            out["lmb"] = True
            self.last_aim = out["aim"]
            self.last_click_t = float(t)
            self.last_t = float(t)
            self.press_until = float(t) + hold
            self.clicks += 1
            self.did_click = True
            self._still = 0.0
            self._still_xy = (px, py)
            self._still_t = float(t)
            self._stale_t0 = float(t)
            self.reason = "点击 (%s)" % why
        elif float(t) < self.press_until:
            # 一次点击还没按够时长 -> 继续按着 (有些游戏要按满才认这一下)。
            out["lmb"] = True
            self.reason = "按住中"
        out["reason"] = self.reason
        return out

    def snapshot(self) -> Dict[str, Any]:
        return {"mode": self.mode, "clicks": self.clicks,
                "last_aim": self.last_aim, "reason": self.reason}


# ══════════════════════════════════════════════════════════════════════════
# 3) 键盘八向 (2D 里 WASD 是**屏幕方向**, 不是镜头方向)
# ══════════════════════════════════════════════════════════════════════════

# 屏幕罗盘角 -> 键。0 = 上 = 前进键, 顺时针。
_KEYS8 = (
    {"fwd": True},                       # 0   N
    {"fwd": True, "right": True},        # 45  NE
    {"right": True},                     # 90  E
    {"back": True, "right": True},       # 135 SE
    {"back": True},                      # 180 S
    {"back": True, "left": True},        # 225 SW
    {"left": True},                      # 270 W
    {"fwd": True, "left": True},         # 315 NW
)


class Keys8:
    """把"地图上该往哪走"变成 1~2 个方向键。

    为什么 2D 的八向键盘值得单独做一档:
      * 它**不需要比例标定** (不需要知道 k), 只要知道屏幕方向;
      * 它复用 3D 那条已经打磨过的按键注入通道, 后台模式也能用;
      * 页游 / 模拟器里的 2D 游戏很大一部分就是八向键盘。

    迟滞 (hysteresis): 方向恰好压在 22.5° 边界上时, 逐拍的微小抖动会让按键在
    "W" 和 "W+D" 之间来回跳 —— 游戏里看到的是一顿一顿的折线。所以换方向要越过
    边界 keys8_dead_deg 才认 (与 3D 那边转向死区同一个手法)。
    """

    def __init__(self, st: Optional[Dict[str, Any]] = None):
        self.st = dict(st or {})
        self.idx = 0
        self.deg = 0.0
        self.held: Dict[str, bool] = {}

    def reset(self):
        self.idx = 0
        self.deg = 0.0
        self.held = {}

    def step(self, map_h: float) -> Dict[str, bool]:
        """map_h = 目标方向在**地图上**的罗盘角 (弧度)。

        为什么喂**地图角**而不是屏幕角: 键盘的方向键对应的是**游戏世界轴**,
        不是屏幕轴。北朝上的俯视游戏里两者一样 (view 的旋转是 0); 等距游戏里
        两者差 30° 以上 —— 拿屏幕角去查表, 想往地图正南走会按出 "S+A",
        角色在画面上斜着走出去。所以 2D 键盘这一档**完全不看视图变换**,
        从地图角直接查表; 只有"这个游戏的按键对齐到屏幕而不是世界"时才用
        keys8_offset_deg 去补。
        """
        deg = (math.degrees(wrap_pi(float(map_h)))
               + _f(self.st, "keys8_offset_deg", 0.0)) % 360.0
        self.deg = deg
        step = 45.0
        dead = clamp(_f(self.st, "keys8_dead_deg", 12.0), 0.0, 22.0)
        cur_center = self.idx * step
        d = ((deg - cur_center + 180.0) % 360.0) - 180.0
        if abs(d) > (step * 0.5 + dead):
            self.idx = int(round(deg / step)) % 8
        k = _KEYS8[self.idx]
        self.held = {"fwd": bool(k.get("fwd")), "back": bool(k.get("back")),
                     "left": bool(k.get("left")), "right": bool(k.get("right"))}
        return dict(self.held)

    def snapshot(self) -> Dict[str, Any]:
        return {"idx": self.idx, "deg": self.deg, "keys": dict(self.held)}


# ══════════════════════════════════════════════════════════════════════════
# 4) 脱困落点 (2D 没有"原地转向", 所以脱困必须表达成"换个地方点")
# ══════════════════════════════════════════════════════════════════════════

# 脱困动作 -> (相对当前朝向的角度偏移, 距离系数)
#   back  后退: 朝反方向退开, 给"顶在墙上"腾出空间;
#   side  侧移: 2D 里没有"原地转身"这个动作 —— 转身就是"点别处", 所以 3D 的
#         「原地转向」在 2D 直接落成"朝侧面点一个短距离";
#   diag  斜向脱离: 3D 的"前进 + 侧向", 在 2D 就是一个 45° 的落点。
_ESCAPE_TABLE = {
    "back": (math.pi, 1.00),
    "side": (math.pi * 0.5, 0.55),
    "diag": (math.pi * 0.35, 1.00),
}


def escape_aim(pos, heading: Optional[float], tangent: Optional[float],
               mode: str, sign: int, dist_px: float):
    """脱困落点 (地图像素)。

    heading 是角色**当前朝向** (2D 里就是它正在走的方向); 没有朝向通道时退回路
    线的切线 —— 两者都拿不到就返回 None (调用方保持不动, 别瞎点)。

    sign 决定往哪一侧脱离: 3D 那边是"刚才想转的反方向", 2D 里对应"刚才想走的
    方向的反侧" —— 想往右走却被挡住, 右边多半是墙。
    """
    base = None
    if heading is not None:
        base = float(heading)
    elif tangent is not None:
        base = float(tangent)
    if base is None:
        return None
    off, frac = _ESCAPE_TABLE.get(str(mode), _ESCAPE_TABLE["diag"])
    if off >= math.pi:            # 后退不看左右
        a = base + math.pi
    else:
        a = base + off * (1 if int(sign) >= 0 else -1)
    d = max(4.0, float(dist_px) * frac)
    dx, dy = dir_of(a)
    return (float(pos[0]) + dx * d, float(pos[1]) + dy * d)


def seek_aim(pos, heading: Optional[float], tangent: Optional[float],
             dist_px: float = 26.0):
    """「原地蹭一蹭」的落点: 朝当前朝向走一小段。

    有些游戏在"站着不动"时会因为各种原因收不到新的寻路指令 (UI 抢焦点、战斗
    状态、切图); 一个朝自己正前方的近距离点是最不容易被拒绝的指令。
    """
    base = heading if heading is not None else tangent
    if base is None:
        return None
    dx, dy = dir_of(float(base))
    d = max(4.0, float(dist_px))
    return (float(pos[0]) + dx * d, float(pos[1]) + dy * d)
