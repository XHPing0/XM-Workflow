# -*- coding: utf-8 -*-
"""序贯状态估计器 + 自我感知层 (纯 numpy, 不碰 Qt, 不碰驱动, 不抓帧)。

为什么单独一个模块
==================
pathfinder_playback.Localizer 现在的链路是:

    (上一拍坐标) --固定半径开窗--> 模板匹配 --硬阈值过门--> 收下 / 丢掉

三个缺口:

  * **预测**只是"上一拍的坐标"(盲走时再加一点速度外推), 它不携带"这个预测有
    多不确定"。于是搜索窗只能开一个固定半径 (locate_search_scale x 模板边长),
    调大了慢、调小了转弯就丢;
  * **门**只有一条硬阈值。而"分数低"有两种完全不同的原因 —— "光照/遮挡让整幅
    画面变糊"和"这是地图另一头一块长得像的地方", 一条阈值分不出来。现场就是
    _accept_weak 注释里那个两难: 门高了瘫痪, 门低了把误配当起点;
  * **融合**没有。有观测就用观测, 于是亚像素抖动、模板锚点偏移、单帧误配原样
    进入位置, 再靠下游"先中位数再平均"补救 —— 那是**非递推**的平滑, 它不能
    预测, 也不能在丢失期间接管。

本模块补的就是这三处, 分成两层, 一一对应视频里那两个词。

SequentialEstimator —— 序贯(递推)状态估计
------------------------------------------
状态 x = [px, py, vx, vy]。每一拍:

    1 预测     x- = F x,      P- = F P F' + Q
    2 物理门   |z - H x-| <= v_max * dt + 余量 ?  且 落点不在障碍/未生成面积里 ?
    3 统计门   d^2 = y' S^-1 y <= chi2(2, 0.99) ?   y = z - H x-,  S = H P- H' + R
    4 自适应R  R = R0 * f(匹配分, 冠军-亚军差)   <- 分低 / 有并列峰 => 观测不可信
    5 融合     K = P- H' S^-1,  x = x- + K y,  P = (I-KH) P- (I-KH)' + K R K'
    6 退化     没观测或被门挡下 -> 只输出预测, 并按丢拍数膨胀 P
    7 输出     位置 + 速度 + 位置标准差 + valid 判据 + **下一拍开窗半径**

第 7 步是重点。开窗半径 = k * sqrt(位置协方差的最大特征值):

    自信时 (刚连续命中、NIS 正常) 窗口很小 -> matchTemplate 的像素数成倍下降,
    而且窗口越小越不容易把"另一块长得像的地方"框进来;
    不确定时 (转弯、遮挡、被门连挡几拍) P 自己会长大 -> 窗口自动放大。

所以这一套是同时买精度和速度, 不是拿速度换精度。窗口面积直接决定 matchTemplate
的开销, 于是"效率"这一项可以量化 (见 tools/pf_state_estimator_check.py)。

SelfPerceptionMonitor —— 自我感知
---------------------------------
四层, 对应视频里的说法:

  * **感知输入层**: 每拍产出一个观测包 —— 坐标之外还有 score(匹配分) /
    margin(唯一性) / 是否过门 / 新息 / 门内新息协方差, 全部留下来。
    Localizer 已经在算 score 和 margin 了, _rejects 就是"残差记忆"的雏形,
    只是它只被用来做多帧确认, 没有被统计。
  * **状态残差记忆**: 新息 y 的滑窗统计 —— 均值 b (系统偏差: 模板锚点偏了、
    小地图有固定形变)、协方差 C_y (真实的观测散布)、NIS 均值。
  * **双向耦合状态空间**: 前向 = 预测 -> 期望观测 (下一拍窗口半径、期望分数);
    反向 = 观测 -> 约束 (物理门/统计门/障碍/速度上限), 外加"**用未来几拍回头
    校验当前拍**"(滞后校验: 这一拍的预测, 之后 horizon 秒内还会不会在门内出现
    观测?)。两个方向互相喂, 闭环。
  * **元认知反馈层**: 把上面那些特征压成一个**校准过的**置信度
    c = sigmoid(w . phi)。w 用**自监督**在线学 —— 标签就是"未来 horizon 秒内
    门内还会不会再出现观测", 不需要任何人工标注。再监控 |c - 实际命中率|
    (校准误差): 它一旦变大, 就说明"我对自己的判断"本身失准了 (换了地图 /
    换了光照 / 角色换了外观), 切保守档: 放大 R、放大 Q、放大窗口、强制重捕获。

自适应噪声 —— 这一条是"自我修复预测模型"的字面实现:
    C_y 在滤波器自洽时应该等于 H P- H' + R, 反过来解出真实的 R;
    NIS 均值在自洽时应该等于 2 (2 自由度), 长期偏大说明**运动模型错了**
    (急停 / 急转 / 加速), 于是抬 Q。转弯和光照变化都不需要人去调参。

用法
====
    est = SequentialEstimator.from_settings(st)
    mon = SelfPerceptionMonitor()
    trk = PerceivedTracker(est, mon)

    rad = trk.begin(dt)                     # 先预测, 拿到这一拍该开多大的窗
    hit = self._match_local(gray, dt, radius_override=rad)
    out = trk.finish(hit, blocked=lambda x, y: bool(self.mf.block[int(y), int(x)]))

    if out["usable"]:
        self.pred_map = (out["x"], out["y"])
    if out["need_global"]:
        ... 退回全局搜索, 命中后 hit["global"] = True 再喂进来 (走 relocate 重新接管) ...
    if not out["valid"]:
        ... 动作层不能再假定"我知道自己在哪儿" (中位数平滑给不出这个判据) ...

对 _match_local 只需要加一个参数。它现在只有相对倍率 radius_scale, 而且被
max(1.0, radius_scale) 焊死在"只能放大"上 —— 于是省不下来:

    def _match_local(self, gray, dt, radius_scale=1.0, ..., radius_override=None):
        rad = (float(radius_override) if radius_override is not None else
               max(24.0, _f(self.st, "locate_search_scale", 0.55)
                   * float(min(tw, th))) * max(1.0, float(radius_scale)))

约定: 坐标一律是**地图像素**, 与 Localizer._match_local 的返回值同尺度。
"""

from __future__ import annotations

import math
from collections import deque
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

__all__ = [
    "SequentialEstimator", "SelfPerceptionMonitor", "PerceivedTracker",
    "STATE_INIT", "STATE_TRACK", "STATE_DEGRADED", "STATE_COAST", "STATE_LOST",
    "CHI2_2DOF",
]

# 卡方分位数 (2 自由度) —— 统计门的阈值表。9.21 = "真值落在门内的概率 99%"。
CHI2_2DOF = {"0.90": 4.6052, "0.95": 5.9915, "0.99": 9.2103, "0.999": 13.8155}

STATE_INIT = "init"
STATE_TRACK = "track"
STATE_DEGRADED = "degraded"
STATE_COAST = "coast"
STATE_LOST = "lost"


def _clamp(v: float, lo: float, hi: float) -> float:
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-min(z, 60.0)))
    e = math.exp(max(z, -60.0))
    return e / (1.0 + e)


def _ewma(old, new, alpha):
    """指数滑动平均。old 为 None 时直接取 new (冷启动)。"""
    if old is None:
        return float(new)
    return (1.0 - float(alpha)) * float(old) + float(alpha) * float(new)


def _fnum(st, key, default):
    try:
        v = st.get(key, default)
        return float(default) if v is None else float(v)
    except Exception:
        return float(default)


class SequentialEstimator:
    """序贯(递推)状态估计器: 状态 = [px, py, vx, vy] (地图像素, 地图像素/秒)。

    参数分三组, 每一组都能从**已有录制轨迹**里标定出来 (不需要手工试):
      * sigma_a / v_max  <- 录制里角色速度的一阶差分 (真实加速度分布 / 最高速);
      * sigma_z / R 模型 <- 录制里"同一个静止点连续 N 拍的模板匹配结果"的散布;
      * gate_chi2        <- 先验: 99% 门, 一般不用动。
    """

    def __init__(self,
                 sigma_a: float = 900.0,
                 sigma_z: float = 2.5,
                 v_max: float = 800.0,
                 gate_chi2: float = 9.2103,
                 gate_slack: float = 1.35,
                 gate_widen: float = 1.8,
                 gate_trust_sigma: float = 6.0,
                 gate_slop: float = 6.0,
                 coast_max_s: float = 1.2,
                 dt_nominal: float = 1.0 / 30.0,
                 dt_max: float = 0.5,
                 sigma_pos0: float = 8.0,
                 sigma_vel0: float = 260.0,
                 inflate_per_miss: float = 1.12,
                 inflate_per_reject: float = 1.04,
                 gate_retry_n: int = 4,
                 sigma_pos_max: float = 900.0,
                 coast_vel_decay: float = 0.9,
                 clamp_speed: bool = True,
                 k_sigma: float = 3.0,
                 rad_slop: float = 6.0,
                 rad_min: float = 24.0,
                 rad_max: float = 150.0,
                 score_ok: float = 0.55,
                 r_score_floor: float = 0.35,
                 r_margin_ref: float = 0.15,
                 r_margin_gain: float = 3.0,
                 gate_r_cap: float = 2.0):
        self.sigma_a = float(sigma_a)
        self.sigma_z = float(sigma_z)
        self.v_max = float(v_max)
        self.gate_chi2 = float(gate_chi2)
        self.gate_slack = float(gate_slack)
        self.gate_widen = float(gate_widen)
        self.gate_trust_sigma = float(gate_trust_sigma)
        self.gate_slop = float(gate_slop)
        self.coast_max_s = float(coast_max_s)
        self.dt_nominal = float(dt_nominal)
        self.dt_max = float(dt_max)
        self.sigma_pos0 = float(sigma_pos0)
        self.sigma_vel0 = float(sigma_vel0)
        self.inflate_per_miss = float(inflate_per_miss)
        self.inflate_per_reject = float(inflate_per_reject)
        self.gate_retry_n = int(gate_retry_n)
        self.sigma_pos_max = float(sigma_pos_max)
        self.coast_vel_decay = float(coast_vel_decay)
        self.clamp_speed = bool(clamp_speed)
        self.k_sigma = float(k_sigma)
        self.rad_slop = float(rad_slop)
        self.rad_min = float(rad_min)
        self.rad_max = float(rad_max)
        self.score_ok = float(score_ok)
        self.r_score_floor = float(r_score_floor)
        self.r_margin_ref = float(r_margin_ref)
        self.r_margin_gain = float(r_margin_gain)
        self.gate_r_cap = float(gate_r_cap)

        self.H = np.zeros((2, 4), dtype=float)
        self.H[0, 0] = 1.0
        self.H[1, 1] = 1.0

        # 自适应因子: 由 SelfPerceptionMonitor 在线改写 (1.0 = 用先验模型)。
        self.r_scale = 1.0
        self.q_scale = 1.0

        self.reset()

    # ------------------------------------------------------------------
    def reset(self) -> None:
        self.x = np.zeros(4, dtype=float)
        self.P = np.diag([self.sigma_pos0 ** 2, self.sigma_pos0 ** 2,
                          self.sigma_vel0 ** 2, self.sigma_vel0 ** 2]).astype(float)
        self.state = STATE_INIT
        self.t = 0.0
        self.n = 0
        self.miss = 0
        self.coast_s = 0.0
        self.age_s = 0.0
        self.last_dt = self.dt_nominal
        self.accept_n = 0
        self.nodet_n = 0
        self.reject_streak = 0
        self.reacquire_n = 0
        self.last_ev: Dict[str, Any] = {}

    def initialise(self, px: float, py: float, vx: float = 0.0, vy: float = 0.0,
                   sigma_pos: Optional[float] = None) -> None:
        """冷启动 / 重新接管: 拿一个可信观测把状态钉住。"""
        self.x = np.array([float(px), float(py), float(vx), float(vy)], dtype=float)
        s = self.sigma_pos0 if sigma_pos is None else float(sigma_pos)
        self.P = np.diag([s * s, s * s, self.sigma_vel0 ** 2, self.sigma_vel0 ** 2]).astype(float)
        self.state = STATE_TRACK
        self.miss = 0
        self.coast_s = 0.0
        self.age_s = 0.0

    # ------------------------------------------------------------------
    @property
    def pos(self) -> Tuple[float, float]:
        return (float(self.x[0]), float(self.x[1]))

    @property
    def vel(self) -> Tuple[float, float]:
        return (float(self.x[2]), float(self.x[3]))

    @property
    def speed(self) -> float:
        return float(math.hypot(self.x[2], self.x[3]))

    @property
    def pos_sigma(self) -> float:
        """位置标准差 (两轴平均)。"""
        return float(math.sqrt(max(0.0, 0.5 * (self.P[0, 0] + self.P[1, 1]))))

    def predict(self, dt: float) -> None:
        """第 1 步: 预测。匀速模型 + 加速度驱动的过程噪声。"""
        dt = float(dt)
        if not (dt > 0.0) or not np.isfinite(dt):
            dt = self.dt_nominal
        dt = min(dt, self.dt_max)
        self.last_dt = dt

        F = np.eye(4, dtype=float)
        if self.nodet_n > 0 and self.coast_vel_decay > 0.0:
            # **真的没检测**时换成 Singer 模型: 速度按 OU 向 0 回归 (时间常数 1/decay)。
            # 只认 nodet_n (观测缺失), 不认 miss —— "检测到了但我把它挡了"说明
            # 运动模型很可能还是对的, 这时衰减速度只会白白把估计拖偏。
            # "下一拍还在原速前进"在游戏里经常不成立 (急停 / 急转 / 被击退 / 撞墙),
            # 而向 0 回归是**风险中性**的选择: 直行时少预测一点, 急停转弯时少偏
            # 很多 —— 误差从单向变成双向, 极值小得多。这是纯运动学在长遮挡下唯一
            # 还能做的事 (真正该用的是"沿记住的路线盲走", 见 playback._coast_step)。
            # 代价: 速度被低估, 直行长遮挡时会落后。Q 仍按 CV 的 G 给 (偏保守),
            # 所以 P 不会因此变得过度乐观。
            lam = self.coast_vel_decay
            a = math.exp(-lam * dt)
            disp = (1.0 - a) / lam
            F[0, 2] = disp
            F[1, 3] = disp
            F[2, 2] = a
            F[3, 3] = a
        else:
            F[0, 2] = dt
            F[1, 3] = dt
        G = np.array([[0.5 * dt * dt, 0.0],
                      [0.0, 0.5 * dt * dt],
                      [dt, 0.0],
                      [0.0, dt]], dtype=float)
        q = (self.sigma_a ** 2) * max(1e-6, self.q_scale)
        Q = G @ (np.eye(2, dtype=float) * q) @ G.T

        self.x = F @ self.x
        self.P = F @ self.P @ F.T + Q

        if self.clamp_speed:
            sp = self.speed
            if sp > self.v_max > 0.0:
                k = self.v_max / sp
                self.x[2] *= k
                self.x[3] *= k

        self.t += dt
        self.n += 1

    def roi_radius(self, k: Optional[float] = None,
                   slop: Optional[float] = None,
                   rad_min: Optional[float] = None,
                   rad_max: Optional[float] = None) -> float:
        """第 7 步: 下一拍该开多大的搜索窗 (地图像素半径)。

        取位置协方差**最大特征值**方向的标准差 —— 方形窗口要罩住最坏的那个方向。
        2x2 的特征值有解析解, 不用调 np.linalg.eigvalsh。
        """
        k = self.k_sigma if k is None else float(k)
        slop = self.rad_slop if slop is None else float(slop)
        lo = self.rad_min if rad_min is None else float(rad_min)
        hi = self.rad_max if rad_max is None else float(rad_max)
        P2 = self.P[:2, :2]
        tr = float(P2[0, 0] + P2[1, 1])
        det = float(P2[0, 0] * P2[1, 1] - P2[0, 1] * P2[1, 0])
        disc = max(0.0, 0.25 * tr * tr - det)
        lam = 0.5 * tr + math.sqrt(disc)
        sig = math.sqrt(max(0.0, lam))
        return float(_clamp(k * sig + slop, lo, hi))

    def measurement_noise(self, score: float, margin: float,
                          for_gate: bool = False) -> np.ndarray:
        """第 4 步: 观测噪声 R —— 模板匹配"这一拍到底有多可信"的连续度量。

        两个因子, 都有物理味道:
          * 分数: 归一化互相关可以看成峰的锐度。分越低峰越平, 亚像素定位的方差
            大致按 1/score^2 涨 (峰曲率变小 -> 同样的像素噪声换来更大的位置误差);
          * 唯一性 margin = 冠军 - 亚军: 图上有**一模一样**的两处时, 两个峰等高,
            这时任何答案都是猜的。margin 越小 -> R 越大。
        """
        sc = _clamp(float(score), 0.0, 1.0)
        mg = max(0.0, float(margin))
        f1 = 1.0 / max(self.r_score_floor, sc) ** 2
        mq = _clamp(mg / max(1e-6, self.r_margin_ref), 0.0, 1.0)
        if for_gate:
            # **门宽和融合权重不是一回事**。S = H P- H' + R, 所以 R 越大门越**宽**
            # —— "这个观测不可信"如果照原样进 R, 结果就是"那就从更远处把它收下"。
            # 这正是合成场景 S3b 里连续误配能钻进来的口子。
            # 所以门只允许被"观测确实更糊"(低分, 真的更容易偏)影响, 而且封顶;
            # 而"有两个一样的峰"(唯一性差) 只压融合权重, 一点也不放宽门。
            f1 = min(f1, self.gate_r_cap)
            f2 = 1.0
        else:
            f2 = 1.0 + self.r_margin_gain * (1.0 - mq)
        var = (self.sigma_z ** 2) * f1 * f2 * max(1e-6, self.r_scale)
        var = min(var, 1.0e6)
        return np.eye(2, dtype=float) * var

    # ------------------------------------------------------------------
    def assimilate(self, obs: Optional[Dict[str, Any]],
                   blocked: Optional[Callable[[float, float], bool]] = None
                   ) -> Dict[str, Any]:
        """第 2~5 步: 物理门 -> 障碍门 -> 统计门 -> 融合。返回这一拍的观测事件。"""
        ev: Dict[str, Any] = {
            "accepted": False, "reason": "nodetect", "d2": None, "y": None,
            "hph": None, "S": None, "R": None, "z": None, "d_phys": None,
            "score": 0.0, "margin": 0.0, "block_err": False, "global": False,
        }
        if obs is None:
            self.last_ev = ev
            return ev
        try:
            z = np.array([float(obs["x"]), float(obs["y"])], dtype=float)
        except Exception:
            ev["reason"] = "bad_obs"
            self.last_ev = ev
            return ev
        if not (np.isfinite(z[0]) and np.isfinite(z[1])):
            ev["reason"] = "bad_obs"
            self.last_ev = ev
            return ev

        ev["score"] = float(obs.get("score", 0.0) or 0.0)
        ev["margin"] = float(obs.get("margin", 0.0) or 0.0)
        ev["z"] = z
        is_global = bool(obs.get("global", False))
        ev["global"] = is_global

        # 冷启动 / 全局重捕获: 没有可校验的先验, 直接接管这一拍 (保留折扣后的速度)。
        if self.state == STATE_INIT or is_global:
            keep = 0.0 if self.state == STATE_INIT else 0.35
            s = self.sigma_pos0 * (1.0 if self.state == STATE_INIT else 1.6)
            self.initialise(z[0], z[1], self.x[2] * keep, self.x[3] * keep, s)
            ev["accepted"] = True
            ev["reason"] = "init" if not is_global else "relocate"
            self.accept_n += 1
            self.last_ev = ev
            return ev

        R = self.measurement_noise(ev["score"], ev["margin"])
        ev["R"] = R

        # 第 2 步 物理门: 一秒能走多远是硬的。模板锚点/亚像素还有一点常数抖动,
        # 所以留 gate_slop。这一层挡的是"跳到地图另一头"的误配。
        #
        # **门必须跟着 coast_s 一起放宽**。距上一次"确认"过了多久, 角色就可能已经
        # 跑了 v_max * coast_s 那么远 —— 这是物理事实, 不是调参。
        # 少了它, 硬门 + 盲走会变成正反馈死锁: 门把回来的真观测全挡掉 -> 滤波器
        # 永远得不到修正 -> 预测越跑越偏 -> 门更加挡得住。合成场景 S2 实测到的就是
        # 340 次 gate_phys 之后偏出 2900px (而现役 Localizer 的固定开窗完全同构:
        # 目标一旦跑出窗口, 就再也回不来)。
        d_phys = float(math.hypot(z[0] - self.x[0], z[1] - self.x[1]))
        ev["d_phys"] = d_phys
        one_step = self.v_max * self.last_dt * self.gate_slack + self.gate_slop
        lim = one_step + self.v_max * self.coast_s
        if d_phys > lim:
            ev["reason"] = "gate_phys"
            self.last_ev = ev
            return ev

        # 第 2 步附 障碍门: 地图上标了走不过去的地方, 角色不可能在那儿。
        # (这一层 Localizer 现在完全没有 —— 它只看分数。)
        if blocked is not None:
            try:
                if bool(blocked(float(z[0]), float(z[1]))):
                    ev["reason"] = "gate_block"
                    self.last_ev = ev
                    return ev
            except Exception:
                ev["block_err"] = True

        # 跟丢之后回来的观测: 先验已经没有意义, 与其拿一个膨胀过的 P 去硬融合,
        # 不如直接接管 (保留一部分速度)。这是"自我修复"落在状态机上的样子。
        # 连续 gate_retry_n 拍"收到了观测但全被我挡了" —— 这比"这些观测全是错的"
        # 更可能说明**我的航迹错了**。尤其毒的一种现场: 误配落在一个固定的错地方,
        # 滤波器跟了上去; 等真观测回来时, 它反而觉得真观测"跳太远了"而一直拒收,
        # 于是偏差一路涨到 170px。这和 _accept_weak 是同一个思路, 只是方向反过来:
        # 那边是"多拍同意一个新地方", 这边是"多拍都被我拒绝"。
        # 连挡数同样用 miss: 保证**任何**连续 gate_retry_n 拍没收下观测之后,
        # 下一拍一定重新起航迹。这条是兜底 —— 没有它, 一次把速度估歪 (例如某拍
        # 只剩 35% 的重新接管) 就会让门永远合上: 拒收 -> 速度永远得不到修正 ->
        # 预测永远偏 -> 更加拒收。合成回归的「大框」场景整段返回 None 就是这么来的。
        if ((self.state == STATE_LOST and d_phys > one_step)
                or self.miss >= self.gate_retry_n):
            self.initialise(z[0], z[1], self.x[2] * 0.35, self.x[3] * 0.35,
                            self.sigma_pos0 * 1.6)
            self.reacquire_n += 1
            ev["accepted"] = True
            ev["reason"] = "reacquire"
            self.accept_n += 1
            self.last_ev = ev
            return ev

        # 第 3 步 统计门: 新息在马氏距离下有多大。它同时用了"位置不确定性 P"和
        # "观测不确定性 R", 所以分数低的时候门会自动放宽 —— 这正是硬阈值做不到的。
        y = z - self.H @ self.x
        hph = self.H @ self.P @ self.H.T
        S = hph + R
        S_gate = hph + self.measurement_noise(ev["score"], ev["margin"], for_gate=True)
        ev["y"] = y
        ev["hph"] = hph
        ev["S"] = S
        try:
            d2 = float(y @ np.linalg.solve(S_gate, y))
        except Exception:
            d2 = float("inf")
        ev["d2"] = d2
        # **连续被挡 -> 门自己放宽**。"我一连几拍都在拒绝收到的观测"这件事本身
        # 就是"我的模型太自信了"的证据, 和"这些观测全是错的"是两回事。
        # 少了它会出现一种很难查的现场: 搜索窗半径是 3σ+余量, 而门只放到 3.03σ
        # —— 真目标落在"窗内、门外"那一条带子里, 于是**每拍都被找到、每拍都被
        # 扔掉**, 位置一路走丢 (实测 dt=0.1 时 d²=13.7 vs 门 9.21)。
        # 孤立误配的连挡数只有 0~1, 照样过不来; 连挡到 gate_retry_n 就直接重新
        # 接管 (见下面)。
        # 用 miss (连续多少拍没接受过观测) 而不是 reject_streak: 后者会被中间
        # 夹的一拍"没检测到"清零, 于是"挡一下、丢一拍、再挡一下"这种最需要放宽的
        # 节奏反而永远攒不够。miss 只在真的接受时清零, 才是"我多久没跟世界对上"。
        ev["chi2_eff"] = self.gate_chi2 * (
            self.gate_widen ** min(self.miss, 4))
        # **没把握的时候没有资格拒收**。"我不知道自己在哪儿"不能拿来当成
        # "这一拍是错的" —— 位置标准差已经很大时, 唯一能纠正它的恰恰就是观测。
        # 少了这条会出现一种彻底锁死的现场: 某一拍把速度估歪 -> 预测永远偏 36px
        # -> 门永远拒收 -> 速度永远得不到修正 -> 预测更加偏 (合成回归的「大框」
        # 场景整段返回 None)。物理门仍然照管着, 所以不是"什么都收"。
        ev["no_trust"] = bool(self.pos_sigma > self.gate_trust_sigma)
        if not (d2 <= ev["chi2_eff"] or ev["no_trust"]):
            ev["reason"] = "gate_stat"
            self.last_ev = ev
            return ev

        # 第 5 步 融合 (Joseph 形式: 数值上永远保持对称正定)。
        K = self.P @ self.H.T @ np.linalg.inv(S)
        A = np.eye(4, dtype=float) - K @ self.H
        self.x = self.x + K @ y
        self.P = A @ self.P @ A.T + K @ R @ K.T
        self.P = 0.5 * (self.P + self.P.T)
        ev["accepted"] = True
        ev["reason"] = "ok"
        ev["K"] = K
        self.accept_n += 1
        self.last_ev = ev
        return ev

    def finish(self, obs: Optional[Dict[str, Any]],
               blocked: Optional[Callable[[float, float], bool]] = None
               ) -> Dict[str, Any]:
        """第 6 步: 退化处理 (没观测 -> 只输出预测, 并膨胀 P) + 状态机。"""
        ev = self.assimilate(obs, blocked)
        self.nodet_n = self.nodet_n + 1 if obs is None else 0
        if ev["accepted"] or obs is None:
            self.reject_streak = 0
        else:
            self.reject_streak += 1
        if ev["accepted"]:
            self.miss = 0
            self.coast_s = 0.0
            d2 = ev["d2"]
            good = (ev["score"] >= self.score_ok) and (
                d2 is None or d2 <= 0.6 * self.gate_chi2)
            self.state = STATE_TRACK if good else STATE_DEGRADED
        else:
            self.miss += 1
            self.coast_s += self.last_dt
            # **"没检测到"和"检测到了但被我挡了"不是一回事**: 前者是世界变了,
            # 后者只是我不信这一拍 —— 后者的状态不确定性不该涨得一样快 (涨太快,
            # 卡尔曼增益变大, 滤波器就会"饥不择食"地扑向一个中等偏差的误配)。
            _inf = (self.inflate_per_miss if obs is None
                    else self.inflate_per_reject)
            if self.miss > 1 and _inf > 1.0:
                # 盲走越久越不可信。乘性膨胀是"渐忘"的标准做法 (fading memory),
                # 它让 roi_radius 自己长大, 于是重捕获的窗口自动放宽。
                self.P = self.P * _inf
                if self.P[0, 0] > self.sigma_pos_max ** 2:
                    k = self.sigma_pos_max / max(1e-6, math.sqrt(self.P[0, 0]))
                    self.P = self.P * (k * k if k < 1.0 else 1.0)
            self.state = (STATE_COAST if self.coast_s <= self.coast_max_s
                          else STATE_LOST)
        self.age_s += self.last_dt
        return ev

    # ------------------------------------------------------------------
    def begin(self, dt: float, t: Optional[float] = None) -> float:
        """一拍的开头: 预测, 然后告诉调用方"这一拍该开多大的搜索窗"。"""
        self.predict(dt)
        if t is not None:
            try:
                self.t = float(t)
            except Exception:
                pass
        return self.roi_radius()

    def mark_lost(self) -> None:
        """外部要求下一拍重新锁定 (传送/手动复位/反复丢失)。

        不去动 x/P —— 只把状态置成 LOST: 下一拍只要过物理门就按"重新接管"处理,
        在那个观测上重新起一条航迹。见 Localizer.force_global。
        """
        self.state = STATE_LOST
        self.coast_s = max(self.coast_s, self.coast_max_s + 1.0)
        self.reject_streak = 0

    def snapshot(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "x": float(self.x[0]), "y": float(self.x[1]),
            "vx": float(self.x[2]), "vy": float(self.x[3]),
            "speed": self.speed, "pos_sigma": self.pos_sigma,
            "roi_radius": self.roi_radius(),
            "miss": int(self.miss), "coast_s": float(self.coast_s),
            "age_s": float(self.age_s), "n": int(self.n),
            "r_scale": float(self.r_scale), "q_scale": float(self.q_scale),
        }

    @classmethod
    def from_settings(cls, st: Optional[Dict[str, Any]]) -> "SequentialEstimator":
        """从软件现有的设置字典里取参数; 没有的新键一律走默认, 老脚本不受影响。"""
        st = st or {}
        return cls(sigma_a=_fnum(st, "est_sigma_a", 900.0),
                   sigma_z=_fnum(st, "est_sigma_z", 2.5),
                   v_max=_fnum(st, "est_v_max", 800.0),
                   gate_chi2=_fnum(st, "est_gate_chi2", 9.2103),
                   coast_max_s=_fnum(st, "locate_coast_s", 1.2) or 1.2,
                   rad_max=_fnum(st, "est_rad_max", 220.0),
                   rad_min=_fnum(st, "est_rad_min", 24.0),
                   score_ok=_fnum(st, "locate_min_score", 0.45) + 0.10)


class SelfPerceptionMonitor:
    """自我感知层: 残差记忆 / 双向耦合 / 自适应噪声 / 元认知置信度。"""

    def __init__(self,
                 window: int = 48,
                 horizon_s: float = 0.25,
                 beta: float = 0.10,
                 r_ratio_min: float = 0.4,
                 r_ratio_max: float = 6.0,
                 q_ratio_min: float = 0.25,
                 q_ratio_max: float = 8.0,
                 q_step: float = 0.12,
                 nis_hi: float = 3.0,
                 nis_lo: float = 1.4,
                 adapt_min_n: int = 12,
                 adapt_hit: float = 0.55,
                 calib: bool = True,
                 calib_lr: float = 0.25,
                 calib_l2: float = 0.02,
                 margin_ref: float = 0.15,
                 gate_chi2: float = 9.2103,
                 light_gain_fast: float = 0.35,
                 light_gain_slow: float = 0.04,
                 light_gain_base: float = 0.004,
                 light_drop: float = 0.12,
                 cal_err_cautious: float = 0.25,
                 reject_cautious: float = 0.30):
        self.window = int(window)
        self.horizon_s = float(horizon_s)
        self.beta = float(beta)
        self.r_ratio_min = float(r_ratio_min)
        self.r_ratio_max = float(r_ratio_max)
        self.q_ratio_min = float(q_ratio_min)
        self.q_ratio_max = float(q_ratio_max)
        self.q_step = float(q_step)
        self.nis_hi = float(nis_hi)
        self.nis_lo = float(nis_lo)
        self.adapt_min_n = int(adapt_min_n)
        self.adapt_hit = float(adapt_hit)
        self.calib = bool(calib)
        self.calib_lr = float(calib_lr)
        self.calib_l2 = float(calib_l2)
        self.margin_ref = float(margin_ref)
        self.gate_chi2 = float(gate_chi2)
        self.light_gain_fast = float(light_gain_fast)
        self.light_gain_slow = float(light_gain_slow)
        self.light_gain_base = float(light_gain_base)
        self.light_drop = float(light_drop)
        self.cal_err_cautious = float(cal_err_cautious)
        self.reject_cautious = float(reject_cautious)

        # phi = [1, score, 唯一性, 统计一致, 命中率, 航迹年龄, 无观测指示]
        # 初值是人给的先验, 之后由自监督 SGD 接管。
        self.w = np.array([0.10, 1.20, 0.80, 1.60, 1.00, 0.20, -1.80], dtype=float)
        self.reset()

    def reset(self) -> None:
        self.mem: deque = deque(maxlen=self.window)
        self.pending: deque = deque()
        self.hit_rate: Optional[float] = None
        self.bias: Optional[np.ndarray] = None
        self.cv: Optional[np.ndarray] = None
        self.nis: Optional[float] = None
        self.cal_err: Optional[float] = None
        self.n_label = 0
        self.n_hit = 0
        self.sc_fast: Optional[float] = None
        self.sc_slow: Optional[float] = None
        self.sc_base: Optional[float] = None
        self.lighting_drop = 0.0
        self.mode = "normal"
        self.bins = np.zeros((3, 2), dtype=float)   # [计数, 命中数] x 置信度分箱
        self.r_updates = 0
        self.q_updates = 0
        self.reject_rate = 0.0

    # ---- 感知输入层 + 状态残差记忆 -----------------------------------
    def push(self, t: float, ev: Dict[str, Any], est: SequentialEstimator,
             phi: np.ndarray, gate_r: float) -> None:
        """把这一拍的观测包存进残差记忆, 并挂一条待标定样本。"""
        y = ev.get("y")
        self.mem.append({
            "t": float(t),
            "y": None if y is None else np.array(y, dtype=float),
            "hph": ev.get("hph"),
            "d2": ev.get("d2"),
            "score": float(ev.get("score", 0.0) or 0.0),
            "margin": float(ev.get("margin", 0.0) or 0.0),
            "accepted": bool(ev.get("accepted", False)),
            "reason": str(ev.get("reason", "")),
        })
        self.pending.append({
            "t": float(t), "x": float(est.x[0]), "y": float(est.x[1]),
            "r": float(gate_r), "hit": False, "phi": np.array(phi, dtype=float),
        })
        sc = float(ev.get("score", 0.0) or 0.0)
        self.sc_fast = _ewma(self.sc_fast, sc, self.light_gain_fast)
        self.sc_slow = _ewma(self.sc_slow, sc, self.light_gain_slow)
        self.sc_base = _ewma(self.sc_base, sc, self.light_gain_base)
        # 基准取"本局长期水平"(很慢的那条 EMA), 而不是另一条慢 EMA —— 光照**缓慢**
        # 漂移时两条快慢线会一起往下走, 差不出东西; 长期基准才看得出"比平时糊了
        # 多少"。突变和慢漂移用同一个量就能覆盖。
        self.lighting_drop = float((self.sc_base or 0.0) - (self.sc_fast or 0.0))
        if y is not None:
            if self.bias is None:
                self.bias = np.array(y, dtype=float)
            else:
                self.bias = (1.0 - 0.05) * self.bias + 0.05 * np.array(y, dtype=float)

    def make_features(self, ev: Dict[str, Any], est: SequentialEstimator,
                      no_obs: bool) -> np.ndarray:
        d2 = ev.get("d2")
        cons = 0.0 if d2 is None else math.exp(-float(d2) / max(1e-6, self.gate_chi2))
        mar = _clamp(float(ev.get("margin", 0.0) or 0.0) / max(1e-6, self.margin_ref),
                     0.0, 1.0)
        hit = 0.5 if self.hit_rate is None else float(self.hit_rate)
        age = _clamp(float(est.age_s) / 2.0, 0.0, 1.0)
        return np.array([1.0,
                         _clamp(float(ev.get("score", 0.0) or 0.0), 0.0, 1.0),
                         mar, cons, hit, age,
                         1.0 if no_obs else 0.0], dtype=float)

    def confidence(self, phi: np.ndarray) -> float:
        return float(_sigmoid(float(np.dot(self.w, phi))))

    # ---- 双向耦合: 用未来几拍回头校验当前拍 ---------------------------
    def label(self, t: float, obs_xy: Optional[Tuple[float, float]],
              accepted: bool) -> None:
        """"这一拍的预测, 之后 horizon 秒内还会不会在门内出现观测?"

        标签是**自监督**来的 —— 不用任何人工标注, 未来自己会说话。
        只有**通过门 (accepted)** 的观测才算证据: 被门挡下的东西正是我们不认的。
        """
        if accepted and obs_xy is not None:
            ox, oy = float(obs_xy[0]), float(obs_xy[1])
            for it in self.pending:
                if not it["hit"] and math.hypot(ox - it["x"], oy - it["y"]) <= it["r"]:
                    it["hit"] = True
        while self.pending and (float(t) - float(self.pending[0]["t"])) >= self.horizon_s:
            it = self.pending.popleft()
            self._fit(it["phi"], 1.0 if it["hit"] else 0.0)

    def _fit(self, phi: np.ndarray, y: float) -> None:
        p = self.confidence(phi)
        if self.calib:
            err = y - p
            self.w = self.w + self.calib_lr * (err * phi - self.calib_l2 * self.w)
        self.n_label += 1
        self.n_hit += int(y > 0.5)
        self.cal_err = _ewma(self.cal_err, abs(y - p), 0.05)
        bi = 0 if p < 0.4 else (1 if p < 0.75 else 2)
        self.bins[bi, 0] += 1.0
        self.bins[bi, 1] += 1.0 if y > 0.5 else 0.0

    # ---- 自适应噪声: "自我修复预测模型" -------------------------------
    def adapt(self, est: SequentialEstimator) -> None:
        n = len(self.mem)
        if n <= 0:
            return
        hit = sum(1 for m in self.mem if m["accepted"]) / float(n)
        self.hit_rate = hit
        # 门挡下率: 一直在"收到观测但全被挡"是滤波器自己出问题的强信号 ——
        # 状态残差记忆在这里的作用就是让元认知层看得见自己的拒绝行为。
        self.reject_rate = sum(
            1 for m in self.mem
            if (not m["accepted"]) and str(m["reason"]).startswith("gate")
        ) / float(n)

        items = [m for m in self.mem
                 if m["accepted"] and m["y"] is not None and m["hph"] is not None]
        if len(items) >= self.adapt_min_n and hit >= self.adapt_hit:
            ys = np.array([m["y"] for m in items], dtype=float)
            hph = np.array([np.asarray(m["hph"], dtype=float) for m in items])
            if len(items) > 2:
                Cy = np.cov(ys.T, bias=True)
                Cy = np.atleast_2d(Cy)
            else:
                Cy = np.eye(2, dtype=float) * (est.sigma_z ** 2)
            Cm = hph.mean(axis=0)
            Rhat = Cy - Cm
            v = 0.5 * (float(Rhat[0, 0]) + float(Rhat[1, 1]))
            v = max(1e-6, v)
            ratio = math.sqrt(v) / max(1e-6, est.sigma_z)
            ratio = _clamp(ratio, self.r_ratio_min, self.r_ratio_max)
            est.r_scale = (1.0 - self.beta) * est.r_scale + self.beta * ratio
            self.r_updates += 1

            d2s = [float(m["d2"]) for m in items if m["d2"] is not None]
            if len(d2s) >= self.adapt_min_n:
                nis = float(np.mean([min(d, 50.0) for d in d2s]))
                self.nis = nis
                target = est.q_scale
                if nis > self.nis_hi:
                    target *= (1.0 + self.q_step)
                elif nis < self.nis_lo:
                    target *= (1.0 - 0.5 * self.q_step)
                if abs(target - est.q_scale) > 1e-9:
                    est.q_scale = _clamp(target, self.q_ratio_min, self.q_ratio_max)
                    self.q_updates += 1

        if est.state == STATE_LOST:
            self.mode = "relocate"
        elif (self.cal_err is not None and self.n_label >= 20
              and self.cal_err > self.cal_err_cautious):
            self.mode = "cautious"
        elif self.reject_rate > self.reject_cautious:
            self.mode = "cautious"
        elif self.lighting_drop > self.light_drop:
            self.mode = "cautious"
        else:
            self.mode = "normal"

    # ---- 元认知 -------------------------------------------------------
    def meta(self) -> Dict[str, Any]:
        bins = []
        for i in range(3):
            c = float(self.bins[i, 0])
            h = float(self.bins[i, 1])
            lo = (0.0, 0.4, 0.75)[i]
            hi = (0.4, 0.75, 1.0)[i]
            bins.append({"lo": lo, "hi": hi, "n": int(c),
                         "conf": None if c <= 0 else float((0.2, 0.575, 0.875)[i]),
                         "acc": None if c <= 0 else h / c})
        return {"mode": self.mode, "conf_cal_err": self.cal_err,
                "n_label": int(self.n_label), "reliability": bins}

    def snapshot(self) -> Dict[str, Any]:
        b = None if self.bias is None else float(math.hypot(self.bias[0], self.bias[1]))
        return {
            "mode": self.mode,
            "hit_rate": self.hit_rate,
            "nis": self.nis,
            "bias_px": b,
            "cal_err": self.cal_err,
            "n_label": int(self.n_label),
            "lighting_drop": self.lighting_drop,
            "reject_rate": self.reject_rate,
            "score_fast": self.sc_fast,
            "score_slow": self.sc_slow,
            "score_base": self.sc_base,
            "r_updates": int(self.r_updates),
            "q_updates": int(self.q_updates),
            "reliability": self.meta()["reliability"],
        }


class PerceivedTracker:
    """把估计器和自我感知层接成"一拍一次"的接口。

    调用方只需要 begin / finish 两步, 中间夹一次自己的模板匹配:

        rad = trk.begin(dt)
        hit = localizer._match_local(gray, dt, radius_override=rad)
        out = trk.finish(hit, blocked=...)
    """

    def __init__(self,
                 est: Optional[SequentialEstimator] = None,
                 mon: Optional[SelfPerceptionMonitor] = None,
                 cautious_radius: float = 1.5,
                 valid_conf: float = 0.55,
                 valid_sigma: float = 25.0):
        self.est = est if est is not None else SequentialEstimator()
        self.mon = mon if mon is not None else SelfPerceptionMonitor()
        self.cautious_radius = float(cautious_radius)
        self.valid_conf = float(valid_conf)
        self.valid_sigma = float(valid_sigma)
        self._rad = self.est.roi_radius()
        self._t = 0.0
        self.last: Dict[str, Any] = {}

    def begin(self, dt: float, t: Optional[float] = None) -> float:
        rad = self.est.begin(dt, t)
        if self.mon.mode in ("cautious", "relocate"):
            rad = rad * self.cautious_radius
        self._rad = float(rad)
        self._t = float(self.est.t)
        return self._rad

    def finish(self, obs: Optional[Dict[str, Any]],
               blocked: Optional[Callable[[float, float], bool]] = None
               ) -> Dict[str, Any]:
        ex = self.est.finish(obs, blocked)
        t = self._t
        no_obs = obs is None
        phi = self.mon.make_features(ex, self.est, no_obs)
        # 顺序要紧: 先拿这一拍的观测去兑现**之前**那些待标定的预测,
        # 再把这一拍自己挂上去 (否则会自己证明自己)。
        self.mon.label(t, None if ex["z"] is None or not ex["accepted"] else
                       (float(ex["z"][0]), float(ex["z"][1])), bool(ex["accepted"]))
        self.mon.push(t, ex, self.est, phi, self._rad)
        self.mon.adapt(self.est)

        conf = self.mon.confidence(phi)
        if self.mon.mode == "cautious":
            conf *= 0.8
        ps = self.est.pos_sigma
        fresh = bool(ex["accepted"])
        valid = bool(fresh and conf >= self.valid_conf and ps <= self.valid_sigma
                     and self.est.state == STATE_TRACK)
        usable = self.est.state in (STATE_TRACK, STATE_DEGRADED, STATE_COAST)
        out = {
            "t": t, "dt": self.est.last_dt,
            "x": float(self.est.x[0]), "y": float(self.est.x[1]),
            "vx": float(self.est.x[2]), "vy": float(self.est.x[3]),
            "speed": self.est.speed,
            "pos_sigma": ps, "roi_radius": self._rad,
            "accepted": fresh, "reason": str(ex["reason"]),
            "score": float(ex["score"]), "margin": float(ex["margin"]),
            "d2": ex["d2"], "state": self.est.state,
            "miss": int(self.est.miss), "coast_s": float(self.est.coast_s),
            "conf": conf, "cal_err": self.mon.cal_err, "mode": self.mon.mode,
            "fresh": fresh, "valid": valid, "usable": usable,
            "need_global": bool(self.est.state == STATE_LOST
                                or self.mon.mode == "relocate"),
            "reacquired": bool(ex["reason"] == "reacquire"),
            "event": ex,
        }
        self.last = out
        return out

    def snapshot(self) -> Dict[str, Any]:
        return {"est": self.est.snapshot(), "mon": self.mon.snapshot(),
                "conf": None if not self.last else self.last.get("conf")}


if __name__ == "__main__":
    # 冒烟: 直线匀速 + 高斯噪声, 看估计器能不能把噪声压下去。
    rng = np.random.default_rng(7)
    trk = PerceivedTracker()
    trk.est.initialise(100.0, 100.0, 60.0, 0.0)
    err_raw = []
    err_est = []
    for i in range(240):
        dt = 1.0 / 30.0
        tx = 100.0 + 60.0 * (i + 1) * dt
        ty = 100.0
        rad = trk.begin(dt)
        obs = {"x": tx + rng.normal(0.0, 3.0), "y": ty + rng.normal(0.0, 3.0),
               "score": 0.85, "margin": 0.20}
        out = trk.finish(obs)
        err_raw.append(math.hypot(obs["x"] - tx, obs["y"] - ty))
        err_est.append(math.hypot(out["x"] - tx, out["y"] - ty))
    print("raw rmse  %.3f px" % math.sqrt(sum(e * e for e in err_raw) / len(err_raw)))
    print("est rmse  %.3f px" % math.sqrt(sum(e * e for e in err_est) / len(err_est)))
    sn = trk.snapshot()
    print("roi radius %.1f px   state %s" % (sn["est"]["roi_radius"],
                                             sn["est"]["state"]))
