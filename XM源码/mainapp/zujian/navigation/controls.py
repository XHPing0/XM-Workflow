"""Navigation controls. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, Dict, List, Optional, Tuple, _b, _f, _i, ang_diff, math, time,
)


class SprintGovernor:
    """加速键的自动间隔控制。

    现场问题: 加速在多数游戏里是"冲刺一段" —— 按住会一直冲, 但体力/冷却耗尽
    后速度掉回基础值, 而键还按着。此时正确做法不是"一直按住"(白按), 也不是
    "按固定节奏点"(和游戏冷却对不上), 而是:
        按下 -> 观察速度 -> 速度掉回基准 = 时效已过 -> 松开 -> 间隔一段 -> 再来
    也就是用户要的"根据角色前进速度判断是否过了加速时效, 自动间隔一段时间加速"。
    速度观测不到 (没有定位) 时退化成固定节奏 (sprint_hold_s / sprint_gap_s)。

    状态机: off -> burst -> cooldown -> burst -> ...
    两个防抖: 最短冲刺时间与最短间隔 —— 少了它们, 速度在阈值附近抖动会让
    加速键以控制频率疯狂开关。
    """

    def __init__(self, st: Dict[str, Any]):
        self.st = st
        self.state = "off"
        self.t_state = 0.0
        self.base_speed = 0.0        # 未加速时的基准速度 (EMA)
        self.peak_speed = 0.0
        self.below_t = 0.0
        self.bursts = 0
        self.last_reason = ""
        # ---- toggle 模式 (单击切换加速) 专用 ----
        # 这个模式下真正要跟踪的是"**游戏现在是不是在加速**", 而不是"我们的键按着
        # 没有": 键早就松开了, 人还在冲。所以 on 是游戏的状态, _tap_left 是"这一次
        # 点击还要按住多久才能被游戏认成一次点击"。
        self.on = False
        self._tap_left = 0.0
        # ---- 速度闭环 (两种模式共用; 见 _feed_speed) ----
        self.ref_speed = 0.0        # "在加速"时的参考速度 (跑得最快的那一档)
        self.slow_t = 0.0           # 当前速度持续低于门限的时长
        self.move_t = 0.0           # 连续"在走"的时长 (爬速期不判)
        self.lost = False           # 速度判据: 加速已经掉了
        self.retaps = 0             # 连续几次重开没换回速度 (换回来了就清零)
        self.retap_total = 0        # 累计重开次数 (只增, 给日志用)
        self.clock_t = 0.0          # 本状态机自己的时间轴 (只有 dt 可用)
        self.t_retap = -1e9
        self.pause_until = -1e9

    def reset(self):
        self.state = "off"
        self.t_state = 0.0
        self.peak_speed = 0.0
        self.below_t = 0.0
        self.on = False
        self._tap_left = 0.0
        self.ref_speed = 0.0
        self.slow_t = 0.0
        self.move_t = 0.0
        self.lost = False
        self.retaps = 0
        self.retap_total = 0
        self.clock_t = 0.0
        self.t_retap = -1e9
        self.pause_until = -1e9

    # ------------------------------------------------------------------
    def _feed_speed(self, dt: float, speed: float, moving: bool,
                    sprinting: bool) -> None:
        """用实测速度维护"参考速度", 并判断**游戏现在到底还在不在加速**。

        为什么要单独一层: 两种加速方式都有"我们以为在加速、游戏早就没了"的窗口
        (hold 体力耗尽后键还按着; toggle 游戏自己关掉了而 self.on 还记着开着),
        而**唯一能从外部看见它的量就是移动速度**。

        判据 (用户给的, 又便宜又稳): **刚起步那一阵一定是快的**, 之后突然掉下来
        就是加速没了。所以
          * 参考速度 = "在加速"期间跑得最快的那一档 (缓慢衰减, 换地形/上坡时跟着降);
          * 基准速度 = "没加速"期间的 EMA (用来确认"加速确实比不加速快", 看不出
            差别的地图就不猜 —— 免得把游戏的加速开开关关);
          * 当前速度持续低于参考速度的 sprint_drop_ratio 就判 lost。

        moving  = 我们**意图**在前进 (引擎这一拍给了 fwd)
        sprinting = 我们**认为**游戏正在加速 (hold: state==burst; toggle: self.on)
        """
        self.clock_t += dt
        if not _b(self.st, "sprint_speed_loop", True) \
                or not _b(self.st, "sprint_enable"):
            self.lost = False
            self.slow_t = 0.0
            return
        sp = float(speed or 0.0)
        floor = _f(self.st, "sprint_min_speed", 1.0)
        if not moving or sp <= floor:
            # 停了 / 几乎没动: 这一段读数没有意义 —— 既不算"慢", 也不刷新参考,
            # 而且下次走起来时爬速期要重新计 (speed 从 0 爬上来那一段必然"低于参考")。
            self.move_t = 0.0
            self.slow_t = 0.0
            self.lost = False
            return
        self.move_t += dt
        if sprinting:
            if sp > self.ref_speed:
                self.ref_speed = sp
            else:
                dec = _f(self.st, "sprint_ref_decay_s", 8.0)
                if dec > 0.0:
                    self.ref_speed = max(
                        sp, self.ref_speed - self.ref_speed * dt / dec)
        else:
            if self.base_speed <= 1e-6:
                self.base_speed = sp
            else:
                self.base_speed += (sp - self.base_speed) * 0.15
        if self.move_t < _f(self.st, "sprint_arm_s", 0.9) \
                or self.ref_speed <= 1e-6:
            self.slow_t = 0.0
            self.lost = False
            return
        # 加速与不加速的速度差本来就看不出来 -> 这一张图上不猜 (宁可不动, 也别把
        # 游戏的加速开开关关)。
        if self.base_speed > floor and \
                self.ref_speed < self.base_speed * 1.25:
            self.slow_t = 0.0
            self.lost = False
            return
        if sp < self.ref_speed * _f(self.st, "sprint_drop_ratio", 0.75):
            self.slow_t += dt
        else:
            self.slow_t = 0.0
            self.lost = False
            self.retaps = 0          # 速度回来了 -> 上一次重开是有效的
            return
        self.lost = self.slow_t >= max(0.1, _f(self.st, "sprint_drop_hold_s", 0.55))

    def _allow_retap(self) -> bool:
        """现在允不允许"再点一下/再按一次"把加速重新打开。"""
        if self.clock_t < self.pause_until:
            return False
        if self.clock_t - self.t_retap < _f(self.st, "sprint_retap_gap_s", 1.5):
            return False
        if self.retaps >= int(_f(self.st, "sprint_retap_giveup", 3)):
            # 连着几次都没把速度换回来 -> 多半不是"没加速", 再把游戏的加速开开关关
            # 只会更糟。歇一段时间再说 (换了地形后参考速度会重新学)。
            self.pause_until = self.clock_t + _f(self.st, "sprint_retap_pause_s", 15.0)
            self.retaps = 0
            return False
        self.t_retap = self.clock_t
        return True

    def _mark_retap(self) -> None:
        self.retaps += 1
        self.retap_total += 1
        self.slow_t = 0.0

    # ------------------------------------------------------------------
    def step(self, dt: float, want: bool, speed: float,
             err_deg: float) -> bool:
        """返回本帧是否应该按住加速键 (toggle 模式下 = 这一拍正在"点击")。"""
        if str(self.st.get("sprint_mode", "hold")) == "toggle":
            return self._step_toggle(dt, want, err_deg, speed)
        if not _b(self.st, "sprint_enable"):
            self.state = "off"
            self.lost = False
            return False
        dt = max(0.0, float(dt))
        # 速度闭环: "加速时跑得最快的那一档"与"不加速时的基准"都在这一层里学。
        # (老实现只在 state != burst 时更新 base_speed, 而且没有任何"参考速度";
        #  现在两个都由 _feed_speed 统一维护, 两种模式共用同一套判据。)
        self._feed_speed(dt, speed, bool(want), self.state == "burst")
        # 不该加速的情形: 没在前进 / 航向误差太大 (会一头撞墙) / 压根没动。
        if not want or abs(err_deg) > _f(self.st, "sprint_max_err_deg", 35.0):
            if self.state == "burst":
                self.last_reason = "条件不满足"
            self.state = "cooldown"
            self.t_state = 0.0
            self.below_t = 0.0
            return False
        if self.state == "cooldown":
            self.t_state += dt
            if self.t_state >= max(0.0, _f(self.st, "sprint_gap_s", 0.80)):
                self.state = "burst"
                self.t_state = 0.0
                self.peak_speed = 0.0
                self.below_t = 0.0
                self.bursts += 1
                self.last_reason = "开始加速"
                return True
            return False
        if self.state == "off":
            self.state = "burst"
            self.t_state = 0.0
            self.peak_speed = 0.0
            self.below_t = 0.0
            self.bursts += 1
            self.last_reason = "开始加速"
            return True
        # ---- burst ----
        self.t_state += dt
        self.peak_speed = max(self.peak_speed, speed)
        hard = max(0.05, _f(self.st, "sprint_hold_s", 1.20))
        if self.t_state >= hard:
            self.last_reason = "到时长上限"
            self.state = "cooldown"
            self.t_state = 0.0
            self.below_t = 0.0
            return False
        if _b(self.st, "sprint_speed_check", True) \
                and self.t_state >= _f(self.st, "sprint_min_burst_s", 0.35):
            ref = self.peak_speed if self.peak_speed > 1e-6 else speed
            if speed <= ref * max(1.0, _f(self.st, "sprint_expire_ratio", 1.10)) \
                    and self.base_speed > _f(self.st, "sprint_min_speed", 1.0):
                self.below_t += dt
            else:
                self.below_t = 0.0
            if self.below_t >= max(0.05, _f(self.st, "sprint_expire_hold_s", 0.45)):
                self.last_reason = "加速时效已过 (速度回落)"
                self.state = "cooldown"
                self.t_state = 0.0
                self.below_t = 0.0
                return False
        # 速度闭环: 参考速度是"加速时跑得最快的那一档", 现在整段掉下来了 -> 这一轮
        # 加速已经没用, 立刻收手进间隔, 到点再按一次 (比干等到 sprint_hold_s 更早,
        # 而且"体力耗尽后键还一直按着"的那段白按也没了)。
        if self.lost and self.t_state >= _f(self.st, "sprint_arm_s", 0.9) \
                and self._allow_retap():
            self.last_reason = "加速失效 (速度回落), 隔一下再来"
            self.state = "cooldown"
            self.t_state = 0.0
            self.below_t = 0.0
            self._mark_retap()
            return False
        return True

    def _step_toggle(self, dt: float, want: bool, err_deg: float,
                     speed: float = 0.0) -> bool:
        """单击切换加速的游戏: 按键是**点击**, 不是按住。

        这类游戏按一下开、再按一下关, 而键松开之后人还在加速。所以这里跟踪的是
        "**游戏当前是不是在加速**"这个状态 (self.on), 只在需要翻转的那一瞬点一下。

        「单次加速时长 / 加速间隔 / 时效判定比值」全是"按住"才有的概念, 这个模式
        下一概不参与: 想加速就一直让它开着, 不想加速了才去点一下关掉。这就是
        "参数得适配对应的方式" —— 不是把几个秒数翻译一下, 而是换一套控制量。
        """
        dt = max(0.0, float(dt))
        self._feed_speed(dt, speed, bool(want), bool(self.on))
        # 上一次点击还没按够时长 -> 继续按着, 这一下游戏才认
        if self._tap_left > 0.0:
            self._tap_left -= dt
            return True
        if not _b(self.st, "sprint_enable"):
            want_on = False
        else:
            want_on = bool(want) and abs(err_deg) <= _f(
                self.st, "sprint_max_err_deg", 35.0)
        # ---- 速度闭环: toggle 模式**唯一**的失效出口 ----
        # 「点了一下开」之后, 游戏可能因为体力耗尽 / 被打断 / 我们那一下被误读成
        # 第二次点击而自己关掉, 而 self.on 还记着"开着" —— 于是这里**再也不会去
        # 点第二下**, 现场就是"加速一会儿就停了, 之后再也不加速"。
        # 速度整段掉下来是唯一看得见的证据: 把它翻成 self.on = False, 下面那段
        # 就会自然地点第二下把加速重新打开。
        if want_on and self.on and self.lost and self._allow_retap():
            self.on = False
            self._mark_retap()
            self.last_reason = "加速掉了 (速度回落), 重新点开"
        if want_on == self.on:
            return False
        self.on = want_on
        self._tap_left = max(0.02, _f(self.st, "sprint_tap_s", 0.08))
        if want_on:
            self.bursts += 1
        self.last_reason = "点一下开加速" if want_on else "点一下关加速"
        return True

    def snapshot(self) -> Dict[str, Any]:
        boost = (self.peak_speed / self.base_speed) if self.base_speed > 1e-6 else 0.0
        _tog = str(self.st.get("sprint_mode", "hold")) == "toggle"
        return {"state": ("on" if self.on else "off") if _tog else self.state,
                "mode": "toggle" if _tog else "hold",
                "on": self.on,
                "bursts": self.bursts,
                "base_speed": self.base_speed, "peak_speed": self.peak_speed,
                "boost": boost, "note": self.last_reason,
                # 速度闭环的三个读数 (回放日志/自检要看得见"为什么又加了一次"):
                "ref_speed": self.ref_speed, "lost": bool(self.lost),
                "retaps": self.retap_total}


# ══════════════════════════════════════════════════════════════════════════
# 脱困: 卡死检测 + 分级恢复
# ══════════════════════════════════════════════════════════════════════════

class Recovery:
    """一次脱困动作的输出 (引擎据此覆盖 PathFollower 的按键)。

    脱困动作要**同时**用两种语言表达, 因为 3D 与 2D 的执行机构根本不同:

      * keys   —— 3D 的说法: "按住后退键 + 右转" (键);
      * escape —— 2D 的说法: "往反方向 / 侧方向走一段" (一个方向 + 一段距离)。

    2D 里没有"转身"这个动作 —— 转身就是"点别处"。所以 3D 的「原地转向」在 2D
    落成"朝侧面点一个短距离", 两者是同一个意图的两种执行方式, 而不是两套策略。
    """

    __slots__ = ("active", "level", "keys", "note", "replan", "halo", "escape")

    def __init__(self, active=False, level=0, keys=None, note="",
                 replan=False, halo=None, escape=None):
        self.active = bool(active)
        self.level = int(level)
        self.keys = dict(keys or {})
        self.note = str(note)
        self.replan = bool(replan)
        self.halo = halo
        # (mode, sign): mode ∈ back|side|diag|seek, sign ∈ {-1, +1} (脱离方向)
        self.escape = escape


class StuckGovernor:
    """卡死检测与分级脱困。

    窗口内**同时**看三个量, 因为它们对应现场三种不同的"卡住":
      net  净位移 —— 太小 = 顶在墙上原地磨;
      trav 走过的弧长 —— net 小但 trav 大 = 绕着障碍转圈 (比原地磨更常见,
           而且"走过的路足够长"恰好会把只看净位移的检测骗过去);
      err  航向误差 —— 长时间压不下去 = 撞在墙角, 转也转不动。
    三个里任意一个成立就进入脱困, 而且**逐级升级**: 后退 -> 原地转向 ->
    侧向脱离 -> 把卡死点当障碍重规划 -> 放弃并如实上报。

    最后那一级 (打洞重规划) 是这套里最值钱的一步: 不做它, 重规划一定会算出
    同一条路, 于是"卡住 -> 重规划 -> 又卡住"无限循环。
    """

    def __init__(self, st: Dict[str, Any], rng=None):
        self.st = st
        self.rng = rng
        self.state = "idle"          # idle | backoff | pivot | sidestep | cooldown
        self.level = 0
        self.t_state = 0.0
        self.recoveries = 0
        self.giveups = 0
        self.reason = ""
        self.escape_dir = 1          # +1 = 往右脱离, -1 = 往左
        self._hist: List[Tuple[float, float, float, float]] = []
        self._pending_replan = False
        self._last_trigger = None    # (x, y) 上一次触发点
        self._same_spot = 0
        self._pivot_from = None      # L2 开始时的朝向
        self._pivot_turned = 0.0

    # ------------------------------------------------------------------
    def reset(self):
        self.state = "idle"
        self.level = 0
        self.t_state = 0.0
        self._hist = []
        self._pending_replan = False
        self.reason = ""

    def note(self, t: float, x: float, y: float, err: float):
        """每帧喂位置与航向误差 (只保留判定窗口内的样本)。"""
        self._hist.append((float(t), float(x), float(y), float(err)))
        win = max(1.0, _f(self.st, "stuck_time_s", 3.0)) * 2.5 + 1.0
        t0 = float(t) - win
        while self._hist and self._hist[0][0] < t0:
            self._hist.pop(0)
        if len(self._hist) > 4000:
            del self._hist[:len(self._hist) - 4000]

    # ------------------------------------------------------------------
    def _rand(self) -> float:
        if self.rng is not None:
            try:
                return float(self.rng.random())
            except Exception:
                pass
        return (time.monotonic() * 1000.0) % 1.0

    def _detect(self, t: float) -> Optional[str]:
        need = max(0.5, _f(self.st, "stuck_time_s", 3.0))
        win = [h for h in self._hist if h[0] >= t - need]
        if len(win) < 3 or (win[-1][0] - win[0][0]) < need * 0.85:
            return None
        x0, y0 = win[0][1], win[0][2]
        x1, y1 = win[-1][1], win[-1][2]
        net = math.hypot(x1 - x0, y1 - y0)
        trav = sum(math.hypot(win[i][1] - win[i - 1][1],
                              win[i][2] - win[i - 1][2])
                   for i in range(1, len(win)))
        r = max(1.0, _f(self.st, "stuck_radius_px", 6.0))
        if net < r and trav < r * 2.0:
            return "长时间没有位移"
        if trav > _f(self.st, "stuck_orbit_px", 45.0) and net < r:
            return "原地绕圈"
        # 「航向压不下去」必须是**持续**的, 不能是窗口里某一瞬间很大:
        # 跟着一条拐弯的路线走时, 误差本来就会短暂冲到八九十度 —— 用"窗口内最大值"
        # 判定, 每一个正常的弯道都会判成卡死, 然后脱困; 脱困本身又把角色甩得更远。
        # 这里要求窗口内**绝大多数样本**都超阈值, 而且窗口足够长。
        need_t = _f(self.st, "stuck_turn_time_s", 2.5)
        if (win[-1][0] - win[0][0]) >= need_t:
            thr = math.radians(_f(self.st, "stuck_turn_deg", 65.0))
            bad = sum(1 for h in win if abs(h[3]) > thr)
            if bad >= 0.85 * len(win):
                return "航向长时间压不下去"
        return None

    # ------------------------------------------------------------------
    def step(self, t: float, dt: float, moving: bool, mean_err: float,
             heading: Optional[float] = None) -> Recovery:
        """返回本帧的脱困动作 (没有脱困时 active=False)。"""
        r = Recovery()
        if not _b(self.st, "stuck_enable", True):
            return r
        dt = max(0.0, float(dt))
        max_rec = max(1, _i(self.st, "max_recoveries", 6))

        if self.state == "idle":
            if not moving:
                return r
            why = self._detect(t)
            if why is None:
                return r
            # 同一个点上反复触发 -> 说明上一轮脱困根本没解决问题, 直接跳到打洞级。
            try:
                last = self._hist[-1]
                if self._last_trigger is not None and \
                        math.hypot(last[1] - self._last_trigger[0],
                                   last[2] - self._last_trigger[1]) < \
                        max(4.0, _f(self.st, "stuck_radius_px", 6.0)):
                    self._same_spot += 1
                else:
                    self._same_spot = 0
                self._last_trigger = (last[1], last[2])
            except Exception:
                pass
            if self.recoveries >= max_rec:
                self.giveups += 1
                self.reason = "脱困次数已达上限 (%d)" % max_rec
                self.state = "cooldown"
                self.t_state = 0.0
                return Recovery(active=True, level=99, note="giveup")
            self.recoveries += 1
            self.reason = why
            # 脱离方向: 往"刚才想转的反方向"走。想往右却被挡住, 那右边多半是墙。
            self.escape_dir = -1 if mean_err > 0 else 1
            if self._same_spot >= 1:
                self.escape_dir = -self.escape_dir
            if self._rand() < 0.35:
                self.escape_dir = -self.escape_dir
            self.level = 4 if self._same_spot >= 1 else 1
            self.state = "backoff"
            self.t_state = 0.0
            self._pivot_from = None
            self._pivot_turned = 0.0

        if self.state == "giveup":
            return Recovery(active=True, level=99, note="giveup")

        self.t_state += dt
        esc_left = (self.escape_dir < 0)

        if self.state == "backoff":
            if self.t_state >= max(0.05, _f(self.st, "backup_s", 0.70)):
                self.state = "pivot"
                self.t_state = 0.0
            else:
                # 先松开前进、往后撤: 顶在墙上时前进键毫无作用, 只有退开才有空间。
                return Recovery(True, self.level,
                                {"back": True, "left": esc_left,
                                 "right": not esc_left},
                                "后退脱离 (%s)" % self.reason,
                                escape=("back", self.escape_dir))

        if self.state == "pivot":
            # 原地转向**要有终点**: 定时长的话, 一秒多的全速转向就是两百多度,
            # 角色被甩到与脱离方向相反的一侧, 重规划只会把它送回原地。
            # 这里按"朝向已经转过去多少"收手 (没有朝向通道时才退回定时长)。
            limit = max(0.05, _f(self.st, "escape_s", 1.20))
            if self._pivot_from is None and heading is not None:
                self._pivot_from = float(heading)
            if self._pivot_from is not None and heading is not None:
                self._pivot_turned = abs(ang_diff(float(heading), self._pivot_from))
            done = (self._pivot_turned
                    >= math.radians(_f(self.st, "pivot_deg", 95.0)))
            if done or self.t_state >= limit:
                self.state = "sidestep"
                self.t_state = 0.0
            else:
                return Recovery(True, self.level,
                                {"left": esc_left, "right": not esc_left},
                                "原地转向 (%s)" % self.reason,
                                escape=("side", self.escape_dir))

        if self.state == "sidestep":
            if self.t_state >= max(0.05, _f(self.st, "escape_s", 1.20)):
                self.state = "cooldown"
                self.t_state = 0.0
                self._hist = []
                # 这一轮走完 -> 要求规划器绕开这个陷阱再继续。
                self._pending_replan = True
                return Recovery(active=True, level=4, keys={"fwd": True},
                                note="重规划绕行", replan=True,
                                halo=self._last_trigger,
                                escape=("seek", self.escape_dir))
            else:
                # 斜着走: 前进 + 侧向同时按住, 大多数 3D 游戏里就是 45° 脱离。
                return Recovery(True, self.level,
                                {"fwd": True, "left": esc_left,
                                 "right": not esc_left},
                                "侧向脱离 (%s)" % self.reason,
                                escape=("diag", self.escape_dir))

        if self.state == "cooldown":
            self.t_state += dt
            if self.t_state >= 0.8:
                self.state = "idle"
                self.t_state = 0.0
                self._hist = []
            if self._pending_replan:
                self._pending_replan = False
                return Recovery(active=True, level=4, note="重规划绕行",
                                replan=True, halo=self._last_trigger)
        return r

    def snapshot(self) -> Dict[str, Any]:
        return {"state": self.state, "recoveries": self.recoveries,
                "reason": self.reason, "giveups": self.giveups,
                "level": self.level}


# ══════════════════════════════════════════════════════════════════════════
# 注入接口 (由调用方实现; 引擎自己不认识任何驱动)
# ══════════════════════════════════════════════════════════════════════════

class InputSink:
    """按键/鼠标的下发接口。

    引擎只表达"意图", 由实现方决定走前台还是后台、普通键鼠还是驱动。整个引擎
    因此完全离线可测。

    两套意图, 对应两种移动方式:

      * **3D**: 前/后/左/右/加速 是否按下 + **鼠标相对位移** (推镜头);
      * **2D**: **指针的绝对位置** (pointer, 游戏**客户区**坐标) + **左键状态**
        (lmb)。2D 的点击是一个屏幕位置, 只能用绝对移动 —— 相对位移对它没有
        意义。pointer=None 表示"这一拍别碰鼠标" (点击模式下点完就不该再动,
        因为很多游戏鼠标移动本身也会带朝向)。

    为什么把 pointer/lmb 放在同一个 apply 里, 而不是另开一个方法: 引擎每一拍
    表达的是"这一拍的完整输入状态", 拆成两次调用会让按键与鼠标落在两个不同的
    时刻上 —— 点下去的那一瞬游戏读到的键态可能是上一拍的。
    """

    def apply(self, keys: Dict[str, bool],
              mouse: Tuple[int, int] = (0, 0),
              pointer: Optional[Tuple[float, float]] = None,
              lmb: bool = False) -> None:
        raise NotImplementedError

    def release_all(self) -> None:
        raise NotImplementedError


class NullSink(InputSink):
    """什么都不做的 sink —— 离线自检/只看路线预览时用。"""

    def __init__(self):
        self.history: List[Dict[str, Any]] = []
        self.held: Dict[str, bool] = {}
        self.mouse_total = [0, 0]
        self.pointer = None
        self.lmb = False
        self.clicks = 0

    def apply(self, keys, mouse=(0, 0), pointer=None, lmb=False):
        self.held = dict(keys or {})
        self.mouse_total[0] += int(mouse[0])
        self.mouse_total[1] += int(mouse[1])
        if pointer is not None:
            self.pointer = (float(pointer[0]), float(pointer[1]))
        if bool(lmb) and not self.lmb:
            self.clicks += 1          # 离线自检靠它数"点了几下"
        self.lmb = bool(lmb)
        self.history.append({"keys": dict(self.held),
                             "mouse": (int(mouse[0]), int(mouse[1])),
                             "pointer": self.pointer, "lmb": bool(lmb)})

    def release_all(self):
        self.held = {}
        self.lmb = False
        self.history.append({"keys": {}, "mouse": (0, 0), "pointer": None,
                             "lmb": False, "release": True})


# ══════════════════════════════════════════════════════════════════════════
# 引擎: 主循环编排
# ══════════════════════════════════════════════════════════════════════════

STATE_IDLE = "idle"
STATE_PREP = "prep"
STATE_RUNNING = "running"
STATE_ARRIVED = "arrived"
STATE_FAILED = "failed"
STATE_STOPPED = "stopped"
