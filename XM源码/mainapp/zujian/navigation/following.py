"""Navigation following. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, Dict, List, Optional, Sequence, _b, _f, _i, ang_diff, bearing_of, clamp, math, p2d,
    point_at_arclen, polyline_length, project_on_polyline, tangent_at_arclen, time,
)


class PathFollower:
    """把一条折线变成"按哪个键、按多久"。

    本项目的执行机构只有键 (前/后/左/右/加速), 没有连续的方向盘:
      * **前进** = 按住前进键 (可以 PWM, 有游戏需要点按);
      * **转向** = 在一个调节周期内按住转向键 duty 比例的时间 (PWM)。
    于是 Pure Pursuit 的连续转向量 delta 被换算成 duty:
        duty = |航向误差| / (转向速率 × 调节周期)
    "转向速率"是**在线辨识**出来的: 按住键的时间与实测航向变化做比值, 用 EMA
    收敛。装备/游戏/帧率不同, 这个值差好几倍, 手调一个固定值在现场必然是错的。
    """

    def __init__(self, st: Dict[str, Any]):
        self.st = st
        self.pts: List[List[float]] = []
        self.total = 0.0
        self.s = 0.0
        # 在线辨识的转向速率 (rad/s, 幅值) 与"没按键时的漂移"
        self.turn_rate = math.radians(clamp(_f(st, "turn_rate_deg_s", 180.0),
                                            10.0, 2000.0))
        self.drift_rate = 0.0
        # 鼠标灵敏度 (度/像素)。初值来自设定, 之后一路用实测的"转了这么多度 /
        # 推了这么多像素"校准 —— 它是鼠标转向能不能收敛的唯一关键量。
        self.deg_per_px = max(0.02, _f(st, "mouse_deg_per_px", 0.30))
        self._phase = 0.0
        # 前进键 PWM 的**独立相位**。原来前进 PWM 借用转向的 self._phase, 而那个
        # 相位在「航向已经对准」(死区内) 时每拍都被清零 -> ph 恒为 0 -> 「ph < duty」
        # 恒成立 -> **走直线时占空比完全失效**: 收油和减速一律不生效, 一直满油门
        # 冲过终点。现场就是「明明调小了油门 / 提前收油, 角色还是冲到目标前面去」。
        self._fwd_phase = 0.0
        self._dir = 0
        self._duty = 0.0
        # ---- 2D 引导 (见 pathfinder_2d.py) ----
        # 视图变换**由引擎注入** (只有它知道客户区尺寸与标定), 这里先按设定造一个
        # 默认的 —— 于是本类在离线自检里也能整条跑通。
        self.view = p2d.ViewMap(st)
        self.clicker = p2d.ClickPlanner(st)
        self.keys8 = p2d.Keys8(st)
        self._t2d = 0.0
        self._calib_t0 = None          # 2D 标定期从哪一拍开始 (整场封顶用)
        self._pressed_t = 0.0          # 本帧按住转向键的时长
        self._dir_signed_t = 0.0       # 方向带符号的按住时长
        self._mouse_acc = 0
        self._mouse_deg_acc = 0.0
        self.turning = False
        # 这一拍的朝向是哪来的 ("icon" / "motion" / "") —— 由引擎在每拍喂进来
        # (缺省 "" 就是"图标朝向", 离线自检里的行为逐字节不变)。
        self.hdg_src = ""
        self.heading_err = 0.0
        self.cross_err = 0.0
        self.lookahead = None
        self.foot = None
        self.arrived = False
        self.done = False
        # 贴不上终点时的"停手"判据 (见 step 里到达判定那一段)
        self._stall = 0.0
        self._best_dg = None
        self._brake = False
        # 收尾靠拢 (creep): "松手就站住"的游戏必须靠它走完最后那几个像素
        self._creep_fwd = False
        self._creep_on = False
        self._creep_t = 0.0
        self._creep_best = None
        self._creep_tries = 0
        self._v_cruise = 0.0        # "按住前进键大概跑多快" (地图像素/秒)
        self._prev_xy = None        # 上一拍的实测位置 (用来判"人到底动没动")
        self._still = 0.0           # 连续"位置没变"的时长 (秒)
        # 报给界面用: 最近一次"人到终点的直线距离"和"为什么停"
        self.last_dg = None
        self.arrive_note = ""

    # ------------------------------------------------------------------
    @property
    def mode2d(self) -> bool:
        """这一场是 2D 还是 3D。

        **做成属性而不是构造时定下的布尔量**: 引擎在 prepare() 里会把设定整体
        换掉 (convert_live_px 把"实时像素"换算成地图像素, 并重建 st), 那时候
        move_mode 才最终确定。存成布尔量就会出现"界面上选了 2D, 引擎还在转镜头"
        这种只在真机上才看得见的错位。
        """
        try:
            return str((self.st or {}).get("move_mode", "3d")
                       or "3d").strip().lower() == "2d"
        except Exception:
            return False

    def bind_settings(self, st: Dict[str, Any]) -> None:
        """设定被换掉之后, 2D 那三个子系统要跟着重建 (它们的参数在构造时读)。"""
        self.st = st
        self.view = p2d.ViewMap(st)
        self.clicker = p2d.ClickPlanner(st)
        self.keys8 = p2d.Keys8(st)

    # ------------------------------------------------------------------
    def set_path(self, pts: Sequence[Sequence[float]], keep_progress: bool = False):
        old_s = self.s
        self.pts = [[float(p[0]), float(p[1])] for p in (pts or [])]
        self.total = polyline_length(self.pts)
        self.s = 0.0
        if keep_progress and self.pts:
            # 重规划后尽量接着走 (否则每重规划一次都要从头投影, 进度会回跳)。
            pr = project_on_polyline(self.pts, *(self.foot or self.pts[0]))
            if pr is not None:
                self.s = clamp(pr[0], 0.0, self.total)
        self.arrived = False
        self.done = False
        self._phase = 0.0
        self._dir = 0
        self._duty = 0.0
        self._stall = 0.0
        self._best_dg = None
        self._brake = False
        self._creep_fwd = False
        self._creep_on = False
        self._creep_t = 0.0
        self._creep_best = None
        self._creep_tries = 0
        self._v_cruise = 0.0
        self._prev_xy = None
        self._still = 0.0
        self.last_dg = None
        self.arrive_note = ""
        # 换路线 = 换一条要送达的路点序列。不清空点击器的话, 上一个落点会被当成本
        # 条路线的落点: 新路线起步时它可能"就在脚下", 于是引擎以为这一击已经送到,
        # 立刻改点下一处 —— 现场就是"一开跑就乱抖一下"。
        try:
            self.clicker.reset()
            self.keys8.reset()
        except Exception:
            pass
        del old_s

    def remaining(self) -> float:
        return max(0.0, self.total - self.s)

    @property
    def finishing(self) -> bool:
        """是不是已经在终点跟前收尾 (收油 / 轻点靠拢 / 已经到达)。

        收尾阶段**不能算"卡死"**: 这时角色本来就只走几个像素, "长时间没有位移"
        的判据必然成立 —— 而后退脱离只会把人从目标前面拉走。收尾有它自己的
        三条出路 (踩上了 / 一步之内 / 贴不上), 由到达判定负责收车。
        """
        return bool(self.arrived or self._brake or self._creep_fwd)

    # ------------------------------------------------------------------
    def _lookahead_point(self, x: float, y: float, heading: float,
                         speed: float, tangent: float):
        base = _f(self.st, "l1_min_px", 10.0)
        gain = _f(self.st, "l1_speed_gain", 0.55)
        l1 = base + gain * max(0.0, speed)
        # 曲率自适应: 看前方 L1 这一段的方向变化, 转得越急前视越近 ——
        # 这正是"高速过弯切内角"的解药 (Advanced Pure Pursuit 的 L1 曲率项)。
        ahead = point_at_arclen(self.pts, self.s + l1)
        if ahead is not None:
            tb = bearing_of(ahead[0] - x, ahead[1] - y)
            curve = abs(ang_diff(tb, tangent))
            l1 *= 1.0 / (1.0 + _f(self.st, "l1_curve_gain", 1.60)
                         * curve / (math.pi / 4.0))
        # 下限就是 l1_min: 把前视压到几个像素, 等于让控制器去追一个几乎就在脚下
        # 的点 —— 那是纯反馈, 一点预瞄都没有, 现场就是"一路小幅左右抖"。
        l1 = clamp(l1, _f(self.st, "l1_min_px", 14.0),
                   _f(self.st, "l1_max_px", 90.0))
        tgt = point_at_arclen(self.pts, self.s + l1)
        return tgt, l1

    # ------------------------------------------------------------------
    def step(self, x: float, y: float, heading: Optional[float], speed: float,
             dt: float, prev_err: float = 0.0, now: Optional[float] = None):
        """算一帧的输入意图。

        返回 dict(fwd, back, left, right, mouse=(dx, dy), turning, err, l1,
                  remain, cross, arrived, note)
        2D 模式下还会多出三个键:
            pointer_map = (mx, my) | None  指针应该落在**地图**上的哪个点
            lmb         = bool             左键是否应当按住
            click       = bool             这一拍是不是"新发起的一次点击"
            driving     = bool             这一拍在不在主动推进 (3D/2D 统一给加速用)
        注意: 这里**不关心加速键**, 加速由 SprintGovernor 独立决定。
        """
        out = {"fwd": False, "back": False, "left": False, "right": False,
               "mouse": (0, 0), "turning": False, "err": 0.0, "l1": 0.0,
               "remain": 0.0, "cross": 0.0, "arrived": False, "note": "",
               "pointer_map": None, "lmb": False, "click": False,
               "driving": False}
        # 2D 的点击时机需要**绝对时间** (超时/最小间隔/按住时长都是秒)。
        # 由调用方传进来 (QThread 里那套时间基准与 clock() 不是同一个), 不传就用
        # 本地时钟 —— 离线自检于是可以喂假时间, 把"点了几次、隔了多久"逐拍断言。
        self._t2d = time.monotonic() if now is None else float(now)
        if len(self.pts) < 2:
            out["arrived"] = True
            return out
        pr = project_on_polyline(self.pts, x, y)
        if pr is None:
            out["arrived"] = True
            return out
        s_raw, fx, fy, _seg, _t = pr
        tol = _f(self.st, "backtrack_tol_px", 14.0)
        # 单调进度轴: 允许少量回退 (被挤回去), 但不允许因为自交/邻近段而整体回跳。
        if s_raw > self.s:
            self.s = s_raw
        elif self.s - s_raw > tol:
            self.s = s_raw
        self.foot = (fx, fy)
        remain = self.remaining()
        out["remain"] = remain
        out["l1"] = 0.0

        # 横向误差 (带符号: 正 = 目标在右手边), 供遥测与脱困判断。
        tangent = tangent_at_arclen(self.pts, self.s)
        if heading is not None:
            tb = bearing_of(fx - x, fy - y)
            if math.hypot(fx - x, fy - y) > 1e-6:
                self.cross_err = ang_diff(tb, heading) * math.hypot(fx - x, fy - y)
        out["cross"] = self.cross_err

        arrive = max(0.0, _f(self.st, "arrive_radius_px", 6.0))
        _dg = math.hypot(self.pts[-1][0] - x, self.pts[-1][1] - y)
        _dg_new = _dg          # 后面"收油门"那一段复用同一个距离
        # 报出去给用户看: 「剩余 N px」是**弧长**余量, 和"人到终点还有多远"
        # 不是一回事 —— 侧向偏出去时弧长走完了人却还在旁边。两个数一起给,
        # 才能一眼分清是"判定过早"还是"目标点标偏了"。
        out["dg"] = _dg
        self.last_dg = _dg
        # **"按住前进键大概跑多快"** —— 收尾点按恰好发生在角色**已经停住**的时候,
        # 拿当前速度估"点一下会走多远"必然低估, 于是点过头 (实测: 停在目标 2.8px
        # 处、还在转身时点一下, 人直接被推到 6.9px 外)。所以只在"确实在动"的拍上
        # 更新它, 停住之后保留这份记忆。
        # 人到底动没动 —— **用位置自己算, 不信外部给的速度**: 位置是第一手事实,
        # 速度是别人平滑过的 (还带滞后), 拿它判"站住了没有"会把刚停下那一拍也
        # 算成"还在动", 于是"一步之内"的收车判据迟迟不成立。
        if self._prev_xy is not None:
            if math.hypot(x - self._prev_xy[0], y - self._prev_xy[1]) < 0.05:
                self._still += dt
            else:
                self._still = 0.0
        self._prev_xy = (float(x), float(y))
        _v = max(0.0, float(speed or 0.0))
        if _v > self._v_cruise:
            self._v_cruise += (_v - self._v_cruise) * 0.35   # 跑起来就跟上
        else:
            # 慢下来只**慢慢**忘: 收尾点按就发生在"已经站住"的时候, 这时要按
            # "按住键大概能跑多快"来估这一步, 不能按当前速度 (那是 0)。
            self._v_cruise = max(0.0, self._v_cruise - self._v_cruise * 0.10 * max(0.0, dt))
        # **到达只有一个依据: 再也靠不近** —— 不是"进了半径就算到"。
        #
        # 这里原来还有一条"进圈即到达"(`remain <= arrive` 且 `dg <= arrive*1.6`),
        # 它的后果是**人还在往前走的时候就被判定到达**: 键控接口一拍就走
        # speed/控制频率 个像素 (20Hz、95px/s 就是 4.75px), 判定落在哪一拍, 人就
        # 停在目标前面那 4~6px。现场看到的就是"进度 96%、剩余 5px、角色和目标
        # 差着一段"。
        #
        # 现在剩四条出路, 少一条就是"停早了"或"永远不停":
        #   ① **踩上了**: 人到终点的直线距离进了"贴上"的容差 —— 正常收车;
        #   ② **冲过了**: 曾经到过很近的地方, 现在却在变远 —— 已经越过终点,
        #      再走只会更远, 就地收车 (这是"半径设 0"时的主要出路);
        #   ③ **一步之内**: 收尾点按已经不可能更准 (点一下的落点误差比不动更大),
        #      或者点按次数用完了 —— 键控接口的粒度就到这儿了;
        #   ④ **贴不上**: 收尾点按也点过了, 却一秒没有再更近 —— 定位粒度/游戏
        #      碰撞让人靠不到更近。这是诚实的收车理由, 不是"判定过早"。
        #
        # **武装条件必须是"两个都满足"**: 只剩最后一小段弧长, 而且人确实已经
        # 贴到终点附近。只看距离是不够的 —— 路线在终点前拐弯时, 引擎会先觉得
        # "离终点只有 12px"(其实是切角路过), 接着距离变大, 于是被判成"冲过头了"
        # 并在离终点还很远的地方收车。
        _last_stretch = max(arrive * 4.0,
                            _f(self.st, "arrive_last_px", 40.0))
        _near_r = max(arrive * 1.6, _f(self.st, "arrive_near_px", 12.0))
        _touch_r = max(0.05, _f(self.st, "arrive_touch_px", 2.0))
        _armed = (remain <= _last_stretch) and (_dg <= _near_r)
        if _armed:
            if self._best_dg is None or _dg < self._best_dg - 0.3:
                self._best_dg = _dg
                self._stall = 0.0
            elif not self.turning:
                # 正在原地转向 = 控制器还在干活, 这段"没更近"不算"贴不上"
                # (否则会在"还没转过去"的时候就宣布到达)。
                self._stall += dt
            # 越过终点的余量要**紧**: 它就是"最多冲出去多远"。3px 太松 ——
            # 一个控制拍本来就走 4~5px, 再白送 3px, 用户看到的就是"还差一截"。
            _overshot = (self._best_dg is not None
                         and _dg > self._best_dg + max(1.5, arrive * 0.5))
            # 已经贴到终点了就别再纠结 (定位本身就有亚像素抖动)
            _touching = _dg <= _touch_r
            # **一步之内**: 人已经停住, 而"再点一下"已经不可能更准 (点一下的落点
            # 误差比不动更大), 或者收尾点按的次数已经用完 —— 这就是键控接口能给到的
            # 最准落点 (误差 ≤ 半个控制拍)。既不是"判定过早", 也不是"贴不上"。
            #
            # **不能只看"剩余距离 < 一步"就收车**: 这段判定跑在收尾点按**之前**,
            # 只看距离会抢在点按前面收车 —— 一次都不点, 人正好停在离目标一个
            # 控制拍的地方 (现场: "离目标直线 4.7px" 而一个控制拍正好走 4.7px)。
            _step_px = self._v_cruise * max(
                _f(self.st, "creep_pulse_s", 0.05), max(1e-3, float(dt)))
            _slack_px = max(0.05, _f(self.st, "arrive_touch_px", 2.0))
            _can_press = bool(
                _step_px <= _dg * 2.0 - _slack_px
                and self._creep_tries < max(1, _i(self.st, "creep_max_tries", 4)))
            _in_step = bool(
                not _can_press
                and self._still >= max(0.05, 0.5 * _f(self.st, "creep_pause_s", 0.30))
                and self._stall >= max(0.05, _f(self.st, "creep_pause_s", 0.30))
                and 0.0 < _dg <= max(_touch_r, _step_px))
            if _touching or _overshot or _in_step or \
                    self._stall >= max(0.2, _f(self.st, "arrive_settle_s", 1.0)):
                self.arrived = True
                out["arrived"] = True
                out["note"] = ("touch" if _touching else
                               "overshoot" if _overshot else
                               "step" if _in_step else "stall")
                self.arrive_note = out["note"]
        if self.arrived:
            self._best_dg = None
            self._stall = 0.0
            self._creep_fwd = False
            self._dir = 0
            self._duty = 0.0
            return out

        if heading is None and not self.mode2d:
            # 没有朝向通道 (没抠图标 / 这一帧没抓到): 只能开环往前顶。
            # **2D 不走这条** —— 2D 的引导方向是"落点相对角色", 压根不需要朝向
            # 通道。这是 2D 比 3D 少一个必备前置条件的地方: 3D 没图标模板就只能
            # 开环直走, 2D 照样能拐弯、照样能贴到终点。
            out["fwd"] = True
            out["note"] = "no-heading"
            return out

        # 最后一小段**直接盯终点本身**: 前视点会被 clamp 到路径末端, 那时它离终点
        # 还差一个前视距离, 控制器于是把最后那几个像素"切角"切掉 —— 现场就是
        # "明明还没到就打住了"。这一段不需要预瞄 (没有下一个弯了), 盯死终点最准。
        if remain <= max(arrive * 2.0, _f(self.st, "l1_min_px", 14.0)):
            tgt = (float(self.pts[-1][0]), float(self.pts[-1][1]))
            l1 = remain
            self.lookahead = tgt
            out["l1"] = l1
            # 最后这一段: 贴到跟前就松油门 (见下面 fwd_duty 那段)。
            # **对所有半径都生效**: 引擎"看到"的距离是 10Hz 定位测出来的, 比真实
            # 位置滞后一拍 —— 等它测到"只剩 2.8px"时, 人已经凭惯性冲过去了。
            # 实测: 半径 2 时靠"发现冲过头"来收车, 结果停在 8.2px; 加了收油
            # 之后同一场景停在 2.8px。
            # 收油半径。
            #   * 开着"轻点靠拢"(老行为): 照旧按到达半径提前收油 (arrive x 1.2),
            #     让惯性把人送进去, 剩下那几像素交给点按 —— 这是原来调好的搭配。
            #   * 关掉 (默认): **不再跟着到达半径放大**。那个 1.2 倍正是现场那句
            #     "引导符号还停在前头, 角色就停了"的出处: 到达半径 6 时收油线是
            #     7.2px, 松手就站住的游戏于是停在离符号 6~7px 的地方。
            #     改成只按 arrive_brake_px 收油 —— 人要走到符号跟前才收车。
            # **收车线就是「贴上」容差**: 一直往前走, 走到容差里才松手停车。
            #
            # 老行为是提前在 arrive_brake_px 收油站住, 再用「轻点靠拢」一下一下
            # 挤进去 —— 用户明确不要点按: 要的是"直接走到这个容差对应的位置才停"。
            # 所以轻点靠拢整套删掉, 收油线也不再是一个拍脑袋的固定值。
            #
            # 但"容差"和"收车线"不能直接画等号: 这一拍松手, 人**这一拍还会往前
            # 走 speed×dt**。所以收车线要往前让出正好这一拍的距离 ——
            #   * **松手就站住**的游戏: 目标附近 speed 已经接近 0, 让出的量≈0,
            #     于是就是"走到容差位置才停", 正是用户要的;
            #   * **有惯性**的游戏: speed 还很大, 让出的量自动变大, 提前量随之
            #     变大, 人滑到点上而不是滑过去。
            # 这个提前量是**算出来的、不需要用户调**, 也不该调 —— 它就是"一拍"。
            _lead = max(0.0, float(speed or 0.0)) * max(1e-3, float(dt))
            self._brake = bool(_dg_new <= _touch_r + _lead)
            # 收油是给**有惯性**的游戏用的 ("让惯性把人送进去")。"松手就站住"的
            # 游戏里它等于**自己把角色停在目标前几个像素**, 然后"一秒没更近"还会
            # 把这次自己造成的停车判成"贴不上"。所以收油之后要配一套轻点靠拢:
            # 只在"停住了、还没踩上目标、而且一拍跨不过去"时才点 (见 _creep_step)。
            _aligned = True
            if heading is not None:
                # 朝向还没对准目标时**不许点按**: 这一刻按前进键是往侧面走。
                _des = bearing_of(tgt[0] - x, tgt[1] - y)
                _aligned = abs(ang_diff(_des, heading)) <= math.radians(
                    clamp(_f(self.st, "creep_align_deg", 25.0), 3.0, 120.0))
            self._creep_fwd = False
        else:
            self._brake = False
            self._creep_fwd = False
            tgt, l1 = self._lookahead_point(x, y, heading, speed, tangent)
        if tgt is None:
            out["arrived"] = True
            return out
        self.lookahead = tgt
        out["l1"] = l1
        des = bearing_of(tgt[0] - x, tgt[1] - y)
        # ══ 2D: 从这里开始, 转向环整个换成"落点环" ══
        if self.mode2d:
            self._step_2d(x, y, tgt, heading, dt, speed, des, tangent, out)
            return out
        err = ang_diff(des, heading)
        self.heading_err = err
        out["err"] = err

        dz = math.radians(clamp(_f(self.st, "turn_dead_zone_deg", 6.0), 0.0, 60.0))
        # 迟滞: 进死区要 |err| < dz, 出死区要 |err| > dz*1.6 ——
        # 单阈值会在边界上以控制频率来回抖, 屏幕上就是"角色在抖头"。
        thresh = dz * (1.6 if self.turning else 1.0)
        if abs(err) <= thresh:
            self.turning = False
            self._dir = 0
            self._duty = 0.0
            self._phase = 0.0
        else:
            self.turning = True
            period = max(0.03, _f(self.st, "turn_pwm_period_s", 0.20))
            rate = max(1e-3, abs(self.turn_rate))
            # 基准占空比: 一个周期全按能转 rate*period; 要转 |err| 就按这么多比例。
            duty = abs(err) / (rate * period)
            duty *= _f(self.st, "turn_kp", 1.00)
            # 同鼠标那一路: "移动方向"推出来的朝向滞后, 占空比按同一个系数收小
            # (否则一拍按满, 人转过头再等读数追上来 = 画龙)。
            if str(getattr(self, "hdg_src", "")) == "motion":
                duty *= clamp(_f(self.st, "motion_heading_gain", 0.35),
                              0.02, 1.0)
            # D 项: 误差正在快速收敛时提前收手, 抑制超调摆动。
            kd = _f(self.st, "turn_kd", 0.18)
            if kd > 0.0 and dt > 1e-4:
                d_err = (abs(err) - abs(prev_err)) / dt
                duty += kd * d_err / max(1e-3, rate)
            duty = clamp(duty, _f(self.st, "turn_min_duty", 0.10),
                         _f(self.st, "turn_max_duty", 1.00))
            # 顺时针 (罗盘角增大) = 右, 逆时针 = 左。
            want = 1 if err > 0 else -1
            if _b(self.st, "turn_invert"):
                want = -want
            if want != self._dir:
                self._dir = want
                self._duty = duty
                self._phase = 0.0
            else:
                self._duty = duty
            self._phase += dt
            if self._phase >= period:
                self._phase -= period

        mode = str(self.st.get("turn_mode", "keys") or "keys")
        if self.turning:
            if mode == "mouse":
                # 鼠标转向: 把"还差多少度"换算成"推多少像素"。
                #
                # 三条都是现场踩出来的:
                #  1. **必须用在线辨识出来的灵敏度**, 不能用设定里那个数。
                #     不同游戏/不同 DPI 下"1 像素等于多少度"能差十倍, 拿一个猜的
                #     值去推, 每一拍不是推不够就是推过头 —— 表现就是镜头来回甩、
                #     角色顺着镜头方向斜着走 ("侧着走" 的元凶)。
                #  2. **每拍按角度限幅**: 即使灵敏度一时还不准, 单拍也不可能把
                #     镜头拧过头 (限幅 + 下一拍用新读数纠回来 = 稳定收敛)。
                #  3. 死区外用**增益 < 1** 逼近, 而不是一步到位: 航向读数是 10~20Hz
                #     的离散采样, 一步到位必然过冲。
                deg_need = math.degrees(abs(err))
                gain = clamp(_f(self.st, "mouse_gain", 0.55), 0.05, 1.0)
                # 朝向是**从移动方向推出来**的 (没有图标朝向通道, 见
                # PlaybackEngine._motion_heading): 那条读数天生滞后 —— 镜头转过去
                # 之后要等一小段, 移动方向才跟上来。用图标朝向那一档的增益去推,
                # 每一拍都在"还没看到已经转了"的情况下继续推 -> 过冲 -> 画龙。
                if str(getattr(self, "hdg_src", "")) == "motion":
                    gain = min(gain, clamp(_f(self.st, "motion_heading_gain",
                                              0.35), 0.02, 1.0))
                step_deg = min(deg_need * gain,
                               _f(self.st, "mouse_max_deg", 22.0))
                per_px = max(0.02, float(self.deg_per_px))
                px = int(round(step_deg / per_px)) * self._dir
                cap = max(8, _i(self.st, "mouse_step_px", 60))
                if abs(px) > cap:
                    px = cap if px > 0 else -cap
                if px and getattr(self, '_mouse_feedback_fresh', True):
                    out["mouse"] = (px, 0)
                    self._mouse_acc += px
                    self._mouse_deg_acc += deg_need * self._dir
            else:
                period = max(0.03, _f(self.st, "turn_pwm_period_s", 0.20))
                on = self._phase < self._duty * period
                out["left"] = bool(on and self._dir < 0)
                out["right"] = bool(on and self._dir > 0)
                if on:
                    self._pressed_t += dt
                    self._dir_signed_t += dt * self._dir
        out["turning"] = bool(self.turning)

        if _b(self.st, "auto_forward", True):
            fwd_duty = clamp(_f(self.st, "fwd_duty", 1.0), 0.05, 1.0)
            # ══ 终点前**不再收油** ══
            #
            # 这里原来是"接近终点就把占空比乘一个 0.28~1 的系数收油"。它的现场
            # 后果, 用户描述得非常准:
            #   收油 -> 占空比掉到 0.28 -> 前进键变成 0.25 秒周期里**50 毫秒一下
            #   的点按** -> 点得太快, 这一下游戏根本没让人动 -> 一秒没位移又被
            #   判成卡死 -> **进脱困**。
            #
            # 也就是说: 想用"降占空比"来减速, 在只有按键的接口上等于"把走路变成
            # 一顿一顿地戳", 而戳得太短游戏是不认的。用户的要求只有一句 ——
            #   **永远不会变成一点点前进, 永远直接走到目标位置;**
            #   **贴多近, 由「贴上」容差决定。**
            # 所以这段整个删掉: 前进键要么按着、要么松开, 中间不出现"点一下"。
            # 减速不再靠占空比, 只靠收车线 (见上面 _brake 那一段, 它按"这一拍
            # 会走多远"提前量算, 不需要调、也不会把人戳停)。
            # **进容差才松手** (收车线见上面 _brake 那一段)。
            #
            # 这里删掉了两样东西, 都是用户明确不要的:
            #   * 「轻点靠拢」—— 停在目标前几像素, 再一点一点挤过去;
            #   * 「走到跟前才停」那一套按距离压油门的缓行 —— 它一样是一顿一顿
            #     地挪, 只是换了个说法。
            # 现在的行为只有一句话: **一直往前走, 走到「贴上」容差里就松手停车**。
            if self._brake:
                fwd_duty = 0.0
            # 前进 PWM 的相位**无条件独立推进** (见 __init__ 里 _fwd_phase 的说明):
            # 借用转向相位的话, 航向一对准它就被清零, 占空比等于没有 —— 收油、
            # 减速、慢慢走进容差全都不会生效。
            _period = max(0.05, _f(self.st, "fwd_pwm_period_s", 0.25))
            self._fwd_phase += max(0.0, float(dt))
            while self._fwd_phase >= _period:
                self._fwd_phase -= _period
            if fwd_duty >= 0.99:
                out["fwd"] = True
            elif fwd_duty <= 0.001:
                out["fwd"] = False
            else:
                out["fwd"] = bool(self._fwd_phase / _period < fwd_duty)
        out["driving"] = bool(out.get("fwd")) and not bool(out.get("back"))
        return out

    # ------------------------------------------------------------------
    def _step_2d(self, x: float, y: float, tgt, heading: Optional[float],
                 dt: float, speed: float, des: float, tangent: float,
                 out: Dict[str, Any]) -> None:
        """2D 引导: 把前视点变成"指针落点 / 八向键"。

        与 3D 的转向环一一对应:

            3D 的「航向误差 err」 —— 2D 里不存在: 谁都不用"转", 直接指过去;
            3D 的「转向占空比」   —— 换成 2D 的「点击时机 / 指针位置」;
            3D 的「前进键」       —— 2D 里前进是点击/指针的**副作用**, 不单独按。

        "朝向"在 2D 里只剩一个用途: 脱困时要知道"现在的反方向 / 侧方向是哪边"。
        它来自图标通道 (有就读), 没有就退回**路线切线** —— 两条都有兜底, 所以
        2D 不抠图标模板也能拐弯, 这在 3D 是做不到的。
        """
        # 喂给 accelerated/遥测的 err: 2D 里"面朝哪"不参与运动, 拿朝向误差去卡
        # 加速 (sprint_max_err_deg) 只会让"站着面朝北、路线往东"时永远不加速。
        # 所以对外报 0, 真实的面朝误差只留在 self.heading_err 里给脱困看。
        head = float(heading) if heading is not None else float(tangent)
        self.heading_err = ang_diff(des, head)
        out["err"] = 0.0
        out["face_err"] = self.heading_err
        mode = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                   or p2d.STEER_CLICK)
        if mode == p2d.STEER_KEYS8:
            # 八向键盘: 方向来自**地图角**, 与视图投影无关 (见 Keys8 的说明)。
            keys = self.keys8.step(des)
            if self._brake:
                # 收尾: 松手让角色停在容差里 (没有"最后一击在路上"这回事)。
                keys = {"fwd": False, "back": False, "left": False, "right": False}
            for k in ("fwd", "back", "left", "right"):
                out[k] = bool(keys.get(k))
            out["driving"] = any(bool(keys.get(k)) for k in keys)
            out["note"] = "keys8 %d°" % int(round(math.degrees(des) % 360.0))
            return
        # 初始标定期: 让"到达落点"这条软判据先让一让 —— 角色停不停得下来,
        # 是比例在线辨识唯一的观测来源 (见 ClickPlanner.step 里那段说明)。
        #
        # ⚠ **标定期必须有终点**。原来它只由"比例学到了没有"决定, 而"比例学不出来"
        # 是自备大地图上的常见现场 (采样门限过不去), 于是标定期**整场为真**:
        # 每一击都被让路吞满 view_calib_hold_s 秒, 角色一路拿着作废的落点直走 ——
        # 现场原话就是"导航标转了, 鼠标不跟着转, 还是直走"。
        # 现在给它一个**整场封顶** (view_calib_phase_s, 默认 8 秒): 到点无论比例
        # 学没学到都回到正常跟踪。学不到只是"比例还是先验值" (点得不准),
        # 挂着一整场是"整局脱轨" —— 两者代价差着数量级。
        if self.view is not None and bool(getattr(self.view, "auto", False)) \
                and int(getattr(self.view, "samples", 0) or 0) <= 0 \
                and getattr(self, "_calib_t0", None) is None:
            self._calib_t0 = float(self._t2d)
        _calib = bool(self.view is not None and self.view.auto
                      and self.view.samples <= 0
                      and (float(self._t2d) - float(getattr(self, "_calib_t0",
                                                            0.0) or 0.0))
                      <= max(0.0, _f(self.st, "view_calib_phase_s", 8.0)))
        if _calib:
            # **标定期的落点故意放远一点**。比例是"屏幕位移 / 地图位移"的比值,
            # 位移太短时, 游戏"停在离落点几个像素的地方"这份固有粒度就会把比值
            # 带偏一两成 (离线实测: 10 图素的腿量出 0.66, 真值 0.80)。一只长一点
            # 的腿能把这份粒度摊薄, 而标定只发生一次、之后一直用。
            _probe = max(10.0, _f(self.st, "view_calib_probe_px", 60.0))
            _far = point_at_arclen(self.pts, self.s + _probe)
            # ══ **长腿不许把方向拐跑** ═══════════════════════════════════════
            # 放远是为了量得准, 但路线要正好在这中间拐了弯, 那个"60 图素外的点"
            # 就落在拐角的**另一侧**: 从角色看过去方向能偏出几十度。
            # 离线实测 (现场那张卡片): 脚下切线 -16°, 而 60 图素外的点在正西
            # -90° —— 偏 74°。角色于是**一直朝那个方向往前走、完全偏离路线**;
            # 而"比例学不出来"的自备大地图 (采样门限过不去) 会让这个偏方向**一直
            # 挂着**, 整场都在脱轨走。判据: 远点与正常前视点的方位差太大就不用它
            # (宁可这一击短一点、比例学得慢一点)。
            if _far is not None and tgt is not None:
                _b_near = bearing_of(float(tgt[0]) - x, float(tgt[1]) - y)
                _b_far = bearing_of(float(_far[0]) - x, float(_far[1]) - y)
                _tol = math.radians(clamp(_f(self.st, "view_calib_probe_deg", 25.0),
                                          5.0, 90.0))
                if abs(ang_diff(_b_far, _b_near)) <= _tol:
                    tgt = (float(_far[0]), float(_far[1]))
                else:
                    out["note"] = ("标定: 远点偏 %.0f° (超过 %.0f°), 这一击按前视点走"
                                   % (math.degrees(abs(ang_diff(_b_far, _b_near))),
                                      math.degrees(_tol)))
        res = self.clicker.step(self._t2d, dt, (x, y), tgt, speed,
                                bool(self._brake), False, calib_hold=_calib)
        out["pointer_map"] = res.get("aim")
        out["lmb"] = bool(res.get("lmb"))
        out["click"] = bool(res.get("click"))
        out["driving"] = bool(res.get("aim") is not None) and not self._brake
        out["note"] = str(res.get("reason") or "2d")

    # ------------------------------------------------------------------
    def _creep_step(self, dg: float, aligned: bool, dt: float) -> bool:
        """终点前的"轻点靠拢": 返回这一拍要不要按住前进键。

        **为什么需要它**: 收油 (见 step 里的 _brake) 对**有惯性**的游戏是"让惯性
        把人送进去"; 对"松手就站住"的游戏却是**自己把角色停在了目标前面几个
        像素** —— 紧接着"一秒没有再更近"再把这次自己造成的停车判成"贴不上",
        回放就此结束。现场就是"剩余 5px 死活走不到"。

        四个条件必须同时成立, 少一个都会把落点弄得更差 (前两个都是实测踩出来的):
          ① **朝向已经对准目标**: 还没转过去就点 = 往侧面走 (停在 2.8px 处点了
             一下, 人反而被推到 6.9px 外);
          ② **停住了**: 还在变近就不点 —— 交给纯跟踪, 这一拍点下去只会冲过头;
          ③ **点一下的落点更准才点**: 点一下约走 巡航速度 × 点按时长。不点的误差
             是"还差 dg", 点一下的误差是 |一步 - dg| —— 只要后者更小就点。
             (以前是"一步比剩余距离长就不点", 结果恰好把"一步 ≈ 剩余距离"这个
             **最该点**的情形挡掉了: 人停在离目标正好一个控制拍的地方不动。);
          ④ **点按次数没用完**: 连续几次都没换来更近 = 真的贴不上, 交回
             "贴不上"判据收车 —— 所以这里绝不会变成"永远不停"。
        """
        if not _b(self.st, "arrive_creep", False):
            # 轻点靠拢整体关掉 (默认): 走到跟前就收车, 不再一寸一寸挤过去。
            # 关掉不等于放弃到达 —— 收油停下之后, 落在 arrive_radius_px 内判到达;
            # 一秒没能更近则按"贴不上"收车, 两条路都还在。
            return False
        if self._creep_best is None or dg < self._creep_best - 0.2:
            self._creep_best = dg          # 确实更近了 -> 重新给足点按次数
            self._creep_tries = 0
        if not aligned:
            return False                              # ① 还没转向目标
        if self._creep_tries >= max(1, _i(self.st, "creep_max_tries", 4)):
            return False                              # ④ 试够了
        pulse = max(0.02, _f(self.st, "creep_pulse_s", 0.05))
        pause = max(0.05, _f(self.st, "creep_pause_s", 0.30))
        if self._creep_on:                            # 点按中
            self._creep_t += dt
            if self._creep_t >= pulse:
                # **按满就松, 这一拍不再按**: 引擎是在 step 之后才下发按键的,
                # 多返回一个 True 就是多按一整个控制周期 —— 实测那样会从
                # "还差 2.8px" 直接冲到目标外 6.7px (点按步长翻倍)。
                self._creep_on = False
                self._creep_t = 0.0
                return False
            return True
        if self._stall < pause:
            return False                              # ② 还在变近 / 刚停下
        # ③ **点一下的误差要比不点小**: 不点的误差 = dg, 点一下的误差 =
        # |step - dg| —— 只要点一下更准就点 (step < 2*dg - 容差)。
        # 关键在 step ≈ dg 这一段 (误差 ≈ 0): 那正是最该点的时候。以前的判据
        # 是"step > 0.8*dg 就不点", 恰好把这一段挡掉了 —— 现场就是
        # "人停在离目标 4.7px 的地方不动了, 而一个控制拍正好走 4.7px"。
        # 容差留一个"贴上"的量, 免得位置估计偏一点就从"差一点"变成"冲过头"。
        _step = self._v_cruise * max(max(1e-3, float(dt)), pulse)
        _slack = max(0.05, _f(self.st, "arrive_touch_px", 2.0))
        if _step > dg * 2.0 - _slack:
            return False
        self._creep_on = True
        self._creep_t = 0.0
        self._creep_tries += 1
        # 这一下是我们自己按下去的, 不能拿它当"贴不上"的证据 —— 把计时清零,
        # 点完再看结果 (没更近就自然又攒满, 次数用完就收车)。
        self._stall = 0.0
        return True

    # ------------------------------------------------------------------
    def identify(self, d_heading: float, dt: float, pressed_t: float,
                 signed_t: float, mouse_dx: int, mouse_dheading: float):
        """用实测的航向变化校正转向速率 (在线辨识)。

        d_heading  —— 这一个定位间隔里航向的实际变化 (rad, 已 wrap)
        pressed_t  —— 同期按住转向键的时长 (s)
        signed_t   —— 同期带方向的按住时长 (右为正)
        """
        try:
            if mouse_dx:
                from mainapp.script_engine.pathfinding_turn import calibrate_mouse
                calibrate_mouse(self, d_heading, dt, mouse_dx)
                return
            if dt <= 1e-3:
                return
            if pressed_t <= 0.08:
                # 没按键时的漂移: 有些游戏松开方向键角色仍在缓慢转向,
                # 不扣掉它, 辨识出来的速率会整体偏大。
                r = d_heading / dt
                self.drift_rate += (r - self.drift_rate) * 0.10
                return
            # 方向一致性: 只有"实测转向方向与按键方向一致"的样本才用来辨识
            # (不一致说明这一段里被墙/被撞/被别的输入干扰了)。
            if abs(signed_t) > 1e-6:
                if (d_heading > 0) != (signed_t > 0):
                    return
            rate = abs(d_heading) / max(1e-3, pressed_t)
            rate -= abs(self.drift_rate)
            lo = self.turn_rate * _f(self.st, "turn_gain_min", 0.25)
            hi = self.turn_rate * _f(self.st, "turn_gain_max", 3.00)
            if rate <= 1e-3:
                return
            if rate < lo * 0.5 or rate > hi * 2.0:
                return
            self.turn_rate += (rate - self.turn_rate) * 0.25
            self.turn_rate = clamp(self.turn_rate, math.radians(8.0),
                                   math.radians(2000.0))
        except Exception:
            pass

    def take_press_stats(self):
        r = (self._pressed_t, self._dir_signed_t, self._mouse_acc,
             self._mouse_deg_acc)
        self._pressed_t = 0.0
        self._dir_signed_t = 0.0
        self._mouse_acc = 0
        self._mouse_deg_acc = 0.0
        return r


# ══════════════════════════════════════════════════════════════════════════
# 加速: 占空比 + 由实测速度判定"时效已过"
# ══════════════════════════════════════════════════════════════════════════
