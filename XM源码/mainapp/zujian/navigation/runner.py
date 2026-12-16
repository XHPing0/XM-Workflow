"""Navigation runner. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, Callable, Dict, L, List, Optional, Sequence, Tuple, _b, _f, _i, ang_diff, bearing_of,
    clamp, convert_live_px, make_settings, math, p2d, point_at_arclen, polyline_length,
    tangent_at_arclen, time, track_radius_px,
)
from .odometry import (
    COAST_MAX_SPEED_PX_S, MapFrame, Odometry,
)
from .localizer import (
    Localizer,
)
from .heading import (
    IconChannel,
)
from .player_map import (
    RoutePlanner, diagnose_route_fail, player_map_from_fix, reachable_ratio,
)
from .following import (
    PathFollower,
)
from .controls import (
    InputSink, NullSink, STATE_ARRIVED, STATE_FAILED, STATE_IDLE, STATE_PREP, STATE_RUNNING,
    STATE_STOPPED, SprintGovernor, StuckGovernor,
)
from .settings import (
    _icon_png_of, _icon_quads_of,
)


class PlaybackEngine:
    """一次寻路回放的完整生命周期。

    调用方每帧调一次 tick(frame):
        frame 可以隔几帧才给 (定位有独立频率), 控制环照常跑 —— 中间那些帧用
        里程计外推。这既是性能考虑 (定位是整条链路里最贵的一步), 也是稳定性
        考虑: 控制频率不该被图像处理拖到不确定。
    引擎本身**不起线程、不开定时器**: 由 Qt 侧用 QThread + QTimer 驱动。
    """

    def __init__(self, rec, settings: Optional[Dict[str, Any]] = None,
                 sink: Optional[InputSink] = None,
                 log: Optional[Callable[[str], None]] = None,
                 clock: Callable[[], float] = time.monotonic,
                 rng=None):
        self.rec = rec
        self._st_in = settings
        self.st = make_settings(settings)
        self.sink = sink or NullSink()
        self.clock = clock
        self.rng = rng
        self.messages: List[str] = []
        # ══ 调用方给的那个回调 (回放日志面板 / 执行侧日志) **必须真的被调用** ══
        # 它曾经只被存进 self.extra_log 就再没人读过 —— 于是一整场回放里引擎打的
        # 每一行日志 (每秒一条的 2D 落点追踪、"跟丢太久 -> 先停住不动"那条带检查
        # 清单的说明、重规划 / 脱困 / 起步纠错…) 在界面上**一条都看不到**。
        # 现场表现就是用户报的这句: "2D 回放走着走着就停了", 而日志里只有
        # "回放结束: 已停止" —— 因为"为什么停"那一行被丢掉了, 只能靠猜。
        _extra = log

        def _log(m):
            self.messages.append("%.2f %s" % (self.clock(), m))
            if len(self.messages) > 400:
                del self.messages[:200]
            if _extra is not None:
                try:
                    _extra(m)
                except Exception:
                    pass        # 日志回调出错绝不能把控制环带停
        self.log = _log
        self.extra_log = _extra

        self.mf: Optional[MapFrame] = None
        self.planner: Optional[RoutePlanner] = None
        self.loc: Optional[Localizer] = None
        self.icon: Optional[IconChannel] = None
        self.odo = Odometry()
        self.follower = PathFollower(self.st)
        self.sprint = SprintGovernor(self.st)
        self.stuck = StuckGovernor(self.st, rng=rng)
        # 2D 的视图变换 (地图 <-> 游戏客户区)。客户区尺寸与标定只能由调用方给
        # (引擎不碰窗口); 缺了它就不做落点钳制, 直接按锚点输出 —— 仍然能走,
        # 只是落点可能压到小地图/HUD 上。
        self.view = p2d.ViewMap(self.st)

        self.state = STATE_IDLE
        self.t0 = 0.0
        self.last_t = 0.0
        self.last_locate_t = -1e9
        self._t_started = False
        self.frame_n = 0
        self.route: List[List[float]] = []
        self.route_id = 0
        self.route_start: Optional[Tuple[float, float]] = None  # 当前这条路线是从哪算的
        self.start_shift = 0.0      # 实测位置与起步位置差了多少 (遥测用)
        self.start_fixed = False    # 是否因"起步不对"重新规划过
        self._start_verified = True  # 起步已核对过 (起点是调用方给定的就直接算核过)
        self._verify_buf: List[Tuple[float, float]] = []
        self.goal_map: Optional[Tuple[float, float]] = None
        self.stops: List[Tuple[float, float]] = []
        self.pos_map: Optional[Tuple[float, float]] = None
        self.heading: Optional[float] = None
        # 这一拍**实际喂给控制器**的朝向 (图标朝向, 或退而求其次的移动方向) ——
        # 与 self.heading (图标通道的原样读数, 用于在线辨识) 分开记, 否则
        # "朝向是推出来的"这件事在下游会被当成实测值。
        self.heading_used: Optional[float] = None
        self.last_fix: Optional[Dict[str, Any]] = None
        self.replans = 0
        self._dev_t = 0.0
        self._last_replan_t = -1e9
        self._prev_err = 0.0
        self._prev_heading = None
        self._prev_locate_t = None
        self._locate_dt = 0.0
        self._icon_dt = 0.0
        self.arrived_t = None
        self.fail_reason = ""
        self.pressed: Dict[str, bool] = {}
        # 2D 遥测: 这一拍指针落在客户区哪儿、左键按着没有
        self.pointer: Optional[Tuple[float, float]] = None
        self.lmb = False
        self._view_note = ""
        # 2D 脱困点击的节流 (脱困是"挪一小段", 不是"一直点")
        self._esc_last_t = -1e9
        self._esc_until = -1e9
        # 2D 收车用的"踩一脚刹车" (见 _stop_click_2d)
        self._stop_ptr: Optional[Tuple[float, float]] = None
        self._stop_lmb_until = -1e9
        self.pos_src = "center"     # icon | icon_hold | center —— 位置从哪来
        self._icon_stop_logged = False
        self.pos_off = (0.0, 0.0)   # 角色相对框心/模板中心的偏移 (地图像素)
        # 上一拍**提交出去**的位置 (与 _player_map 叠加后的最终值)。用来做提交口的
        # 连续性检查 —— 见 _step_locate 里那一段的说明。
        self._prev_pos_map = None
        self.pos_jump_rejected = 0   # 因为"跳太远"而没采信的拍数 (排查用)
        # 位置来源的可数指标 (见 _player_map 末尾): 连续没抓到图标的拍数、
        # 这一拍图标偏移与上一拍的差。用来分辨"匹配不准"还是"图标偏移不可信"。
        self._icon_miss = 0
        self._pos_off_prev = None
        self._pos_off_delta = 0.0
        # 盲走 (见 _coast_step): 最后一次成功定位的时刻 / 本轮盲走的起点与弧长
        self._last_fix_t: Optional[float] = None
        self._coast_t0: Optional[float] = None
        self._coast_s = 0.0
        self.coasting = False       # 这一拍是不是"沿记忆里的路线盲走"
        # 跟丢太久、盲走额度也走完了 -> **停住不动**等定位回来 (见 tick 里那一段)。
        # 它必须能透出去: 这是"角色为什么站着不动而回放还在跑"的唯一解释。
        self.lost_parked = False
        self._lost_note = ""        # 已经就哪个原因打过日志 (同一条只打一次)
        self._noview_logged = False # "拿不到客户区尺寸 -> 不发落点"那条只打一次
        self._rec_note = ""         # 已经就哪一条脱困动作打过日志 (同一条只打一次)
        # ══ 朝向的来源 ═══════════════════════════════════════════════════════
        # "icon"   = 图标通道给的 (最可信, 3D 的转向环要的就是它);
        # "motion" = 图标通道这一场压根给不出朝向时, 拿**移动方向**顶上
        #            (见 _motion_heading);
        # ""       = 没有 (只能开环直走)。
        self.heading_src = ""
        self._motion_note = ""      # 已经就哪个原因打过日志

    # ------------------------------------------------------------------
    def _motion_heading(self):
        """没有图标朝向时, 用**移动方向**当镜头朝向 (3D 专用)。

        为什么可以这么代: 3D 里"按住前进键往哪走"就是"镜头朝哪看" —— 移动方向
        里本来就带着镜头朝向。这条兜底要治的是一个**静默退化**:

            图标模板太小 / 只有颜色通道 / 只有 YOLO(位置-only) / 这一场没抠图标
              -> IconChannel 的 heading 一直是 None
              -> PathFollower.step 走 "heading is None" 那条退路: fwd=True,
                 **一格转向都不发**
              -> 现场看到的就是"开始回放就开始一直朝前走, 怎么都不转向",
                 而界面上路线、进度、位置全都正常 (位置是地图匹配给的)。

        只在**按着前进键**时采信: 后退/侧移时移动方向与镜头朝向不是一回事。
        也只在速度够大时采信 (站着不动时方向是噪声)。
        """
        if not _b(self.st, "motion_heading", True):
            return None
        if not bool((self.pressed or {}).get("fwd")):
            return None
        try:
            _min_v = max(1.0, _f(self.st, "motion_heading_min_speed", 25.0))
            if float(self.odo.speed) < _min_v:
                return None
            b = self.odo.bearing()
        except Exception:
            return None
        if not self._motion_note:
            self._motion_note = "motion"
            self.log("这一场**没有图标朝向** (图标模板太小 / 只有颜色或 YOLO 通道 / "
                     "没抠图标): 3D 改用「移动方向」当镜头朝向 —— 按着前进键时"
                     "往哪走就是朝哪看, 转向环照常工作。想回到图标朝向那条路, "
                     "请在 ③ 页把角色图标抠准一点 (或把 motion_heading 设为 0)。")
        return b

    # ------------------------------------------------------------------
    def _mode2d(self) -> bool:
        """这一场是不是 2D 引导 (设定里的 move_mode)。

        做成方法而不是构造时定下的布尔量: prepare() 里会把设定整体换成
        convert_live_px 之后的版本, move_mode 要到那时才最终确定。
        """
        try:
            return str((self.st or {}).get("move_mode", "3d")
                       or "3d").strip().lower() == "2d"
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 准备
    # ------------------------------------------------------------------
    def prepare(self, frame_bgr=None,
                initial_map_xy: Optional[Sequence[float]] = None,
                frames: Optional[Sequence[Any]] = None) -> Dict[str, Any]:
        self.state = STATE_PREP
        self.mf = MapFrame(self.rec, log=self.log)
        if not self.mf.ok:
            return self._fail("地图解码失败 (缺少大地图或图像为空)")
        self.log(self.mf.describe())
        # 阈值统一到地图像素后再交给各子系统 (自备图非 1:1 时这一步是必须的)。
        self.st = convert_live_px(make_settings(self._st_in), self.mf.scale)
        self.follower.bind_settings(self.st)
        self.sprint.st = self.st
        self.stuck.st = self.st
        # 2D 视图变换要用**换算之后**的设定重建 (长度阈值这时才是地图像素)
        self.view = p2d.ViewMap(self.st)
        self.follower.view = self.view
        self.follower.turn_rate = math.radians(
            clamp(_f(self.st, "turn_rate_deg_s", 180.0), 10.0, 2000.0))
        self.follower.deg_per_px = max(
            0.02, _f(self.st, "mouse_deg_per_px", 0.30))
        self.planner = RoutePlanner(self.mf, self.st, log=self.log)
        self.loc = Localizer(self.mf, self.st, log=self.log)
        self.icon = IconChannel(_icon_png_of(self.rec, self.st), self.st,
                                log=self.log,
                                bank_dir=str(self.st.get("icon360_dir") or "") or None,
                                # 四个朝向各抠一张时的真实形状 (见 IconChannel.__init__)
                                quads=_icon_quads_of(self.rec, self.st))
        if self._mode2d():
            # 2D 的"为什么它这么点"全在这几个词上 —— 与 3D 那边把转向方式/速率
            # 打进日志同一个道理: 出问题时第一眼要能看出它按的是哪套换算。
            # **指针半径也要报出来, 而且要报"它是从哪来的"**: 现场最常问的一句
            # 就是"鼠标为什么只在这么远的地方转", 而几个来源 (盘外环 / 角色圈+设定
            # / 自动推算) 在界面上长得一模一样。算法与引擎同一个函数, 不会走样。
            _rr0, _rsrc = track_radius_px(self.st)
            if _rr0 <= 0.0:
                _rsrc = "自动 安全区 %.0f x %.2f" % (self.view.safe_span_px(),
                                                     _f(self.st, "view_aim_span",
                                                        1.0))
            else:
                _rsrc = "%s = %.0f" % (_rsrc, _rr0)
            self.log("2D 引导: %s / %s%s / 比例 %s / 指针半径 %s"
                     % (str(self.st.get("steer_2d") or p2d.STEER_CLICK),
                        str(self.st.get("view_proj") or "rot"),
                        (" 旋转 %.0f°" % _f(self.st, "view_rot_deg", 0.0))
                        if _f(self.st, "view_rot_deg", 0.0) else "",
                        ("自动学习" if self.view.auto
                         else "%.3f 像素/图素" % self.view.scale),
                        _rsrc))
        if self._mode2d() and _f(self.st, "nav_outer_px", 0.0) <= 0.0:
            # 这不是"信息", 是**故障**: 2D 的指针长度与角色屏幕位置全靠盘的那几个
            # 数。没有盘, 引擎只能按一个没标定的比例换算 —— 换算出来离角色只有几
            # 十像素, 现场就是"鼠标贴在内圈/角色身上点, 角色几乎不动"。
            # 必须在日志里明说, 否则用户只能看到"鼠标不听话"。
            # **盘是必须的** (④ 页那个距离只是相对内圈的微调, 它不能替代盘):
            # 所以这里只给一条出路 —— 去摆盘。
            self.log("2D 警告: 卡片里**没有导航盘参数** (nav_outer_px=0) —— "
                     "指针只能按屏幕比例换算, 会贴在角色脚边(内圈)点击。"
                     "2D 寻路必须先到 ① 页摆一个「2D 导航盘」"
                     "(盘心=角色在屏幕上的位置, 外环=鼠标最远能到哪)")
        if self.icon is not None and self.icon.ok:
            _src = []
            if getattr(self.icon, "tpl_ok", False):
                _src.append("模板")
            if getattr(self.icon, "yolo", None) is not None:
                _src.append("YOLO")
            self.log("角色图标通道就绪 (%s%s)"
                     % ("+".join(_src) or "?",
                        ", 朝向可解算" if getattr(self.icon, "tpl_ok", False)
                        else ", 只有位置 —— 朝向解不出来"))
        else:
            self.log("没有可用的角色图标模板: 只能开环前进, 无法主动校正朝向")

        # ---- 目标点 ----
        marks = [m for m in (getattr(self.rec, "marks", None) or [])
                 if isinstance(m, dict)]
        pts = [(float(m.get("x", 0.0)), float(m.get("y", 0.0))) for m in marks]
        mode = str(self.st.get("goal_mode", "last") or "last")
        goal = None
        if mode == "xy" and self.st.get("goal_xy"):
            try:
                goal = (float(self.st["goal_xy"][0]), float(self.st["goal_xy"][1]))
            except Exception:
                goal = None
        elif mode == "index" and pts:
            gi = _i(self.st, "goal_index", -1)
            if -len(pts) <= gi < len(pts):
                goal = pts[gi]
        if goal is None and pts:
            goal = pts[-1]
        if goal is None:
            return self._fail("这张地图里没有目标点: 请在「③ 地图编辑」页点出目标点")
        self.goal_map = goal
        use_via = _b(self.st, "via_points")
        try:
            gidx = pts.index(goal)
        except ValueError:
            gidx = len(pts) - 1
        if use_via and gidx > 0:
            self.stops = pts[:gidx + 1]
        else:
            self.stops = [goal]

        # ---- 起点 ----
        if initial_map_xy is not None:
            self.loc.seed(initial_map_xy)
            self.pos_map = (float(initial_map_xy[0]), float(initial_map_xy[1]))
        else:
            # **起步和「寻路设定」页的「按当前设定预览规划」走同一条路: 连喂几帧**。
            # 一帧定生死太脆 —— 单帧既可能被一次误配带走 (分数还不低), 图标也
            # 可能认到轮廓相似的东西; 而 A* 是从起点算的, 起点差一百像素, 整条
            # 路线就换成另一条, 地图上却完全看不出是谁错了。现场实测: 起点偏
            # 115 图素, 表现就是"预览里那条完美的线, 一按开始回放变成另一条"。
            # 帧由调用方抓 (PlaybackController.start 连抓 start_frames 帧):
            # 引擎这一层不碰屏幕、不睡觉, 才能在没有游戏的情况下逐帧自检。
            fr_list = [fr for fr in (frames or []) if fr is not None]
            if frame_bgr is not None and not any(fr is frame_bgr for fr in fr_list):
                fr_list.insert(0, frame_bgr)
            if not fr_list:
                return self._fail("需要一帧实时小地图才能确定起点")
            seed, _note = self._locate_start(fr_list)
            if seed is None:
                return self._fail(
                    "没能在实时小地图里定位到当前位置: 这几帧最好的匹配只有 "
                    "%.2f 分 (要求 %.2f) —— 请确认捕捉框只框住小地图, "
                    "并到「③ 地图编辑」做一次『地图匹配(手动对齐)』"
                    % (float(getattr(self.loc, "cand_score", 0.0) or 0.0),
                       _f(self.st, "locate_min_score", 0.45)))
            if _note:
                self.log(_note)
        self.log("起点 (%.1f, %.1f) -> 终点 (%.1f, %.1f)"
                 % (self.pos_map[0], self.pos_map[1], goal[0], goal[1]))

        if not self._plan():
            # **说清是谁被堵住了**: 只写"检查障碍区是否有把路堵死", 用户不知道
            # 从哪儿查 —— 他画的障碍可能把自己脚下围住了, 也可能只围住了目标点,
            # 两种情况的改法完全相反 (见 diagnose_route_fail)。
            _why = diagnose_route_fail(self.mf, self.pos_map, goal)
            # **把"从起点能走到多大地方"一起报出来**: 这是"脚下被自己的障碍封死"
            # 最直观的证据 (现场: 用户把障碍涂满全图只留几条路, 站在村里的人脚下
            # 就是一个几十像素的死区 —— 光看地图看不出来, 因为红色本身也是障碍)。
            _sr = reachable_ratio(self.mf, self.pos_map)
            _gr = reachable_ratio(self.mf, goal)
            _extra = {
                "start": ": **角色脚下**那一块被障碍围住了 (附近没有可走的地方)"
                         " —— 到「③ 地图编辑」把脚边一小块红色障碍擦掉",
                "goal": ": **目标点**被障碍围住了 (附近没有可走的地方)"
                        " —— 到「③ 地图编辑」把目标点周围的红色障碍擦掉",
                "disconnected": ": 起点与目标点各自在**互不连通**的可走区域里,"
                                " 中间被障碍隔断了 —— 沿两点之间的连线检查",
            }.get(_why, " (检查障碍区是否有把路堵死)")
            if _sr >= 0.0 and _gr >= 0.0:
                _extra += ("。从起点能走到地图可走面积的 %.1f%%, 从目标点是 %.1f%%"
                           % (_sr * 100.0, _gr * 100.0))
                if _why == "disconnected" and min(_sr, _gr) < 0.06:
                    _extra += (" —— 两者中较小的那块太小了, 基本可以断定是被"
                               "障碍围住的死区")
            return self._fail("规划失败: 起点到终点之间没有可通行的路线" + _extra)
        self.state = STATE_RUNNING
        # 时钟原点**不在这里定**: tick() 可能被传入调用方自己的时间戳
        # (QThread 里那一套), 与 self.clock() 不是同一个时间基准 —— 在 prepare
        # 里把 last_locate_t 记成 monotonic, 而 tick 传进来的是从 0 开始的秒数,
        # "(t - last_locate_t) >= 定位周期" 就永远不成立, 于是**定位一次都不跑**,
        # 位置永远停在起点上 (现场看起来像"它压根没在寻路")。
        self._t_started = False
        self.t0 = self.last_t = 0.0
        self.last_locate_t = -1e9
        # 起点是调用方**给定**的 (离线自检、手动指定) -> 不去事后质疑它; 由几帧画面
        # 定出来的起点才需要开跑后用实时定位核一次 (见 _verify_start)。
        self._start_verified = bool(initial_map_xy is not None)
        self._verify_buf = []
        self.start_shift = 0.0
        self.start_fixed = False
        return {"ok": True, "message": "", "route": self.route,
                "goal": self.goal_map, "start": self.pos_map}

    def _locate_start(self, frames) -> Tuple[Optional[Dict[str, Any]], str]:
        """连喂几帧把**起点**定下来 (与「寻路设定」页的「预览规划」同一套判据)。

        返回 (fix, note): fix 是选中那一帧的定位结果, 并且 self.pos_map /
        self.heading / self.loc 的状态都已经按它对齐; fix 为 None 表示这几帧
        一帧都没定上 (调用方负责报错, 这里不吞掉失败)。

        三条判据, 每条都对应一种现场事故:
          * **每帧各自做一次全局搜索** (force_global), 不许前一帧的解给后一帧当
            先验 —— 否则第一帧认错了, 后面几帧只会在错的地方附近"越跟越像",
            多抓的那几帧等于白抓;
          * **位置取匹配分最高的那一帧** (最可信的那一帧说了算);
          * **图标偏移取几帧的中位数** —— 位置靠整图匹配, 偏移只是"图标在帧内
            哪儿", 两个通道互相独立, 中位数能把一帧认错挡掉。

        与预览的唯一差别: 预览复用一条"全局 -> 跟踪"的链, 这里每帧都全局搜。
        多花的是一次搜索的时间 (开跑前一次性), 换来的是**第一帧不再能毒害后面
        几帧** —— 而这次的现场事故正是第一帧被误配带走 (起点偏 115 图素)。
        """
        dt = 1.0 / max(1.0, _f(self.st, "locate_hz", 10.0))
        recs: List[Dict[str, Any]] = []
        fed = 0
        # ⚠ 起步这几帧的**时间戳必须与跑起来用的时钟同源**。以前这里传的是
        # "0.6 * i" (0, 0.6, 1.2 …), 而每一拍 tick 用的是 time.monotonic
        # (开机以来的秒数) —— 于是**跑起来的第一拍**算出"图标已经丢了 113305 秒"
        # (那台机器开机 31 小时), 引擎当场按"跟丢太久"处理: 先盲走 2 秒再停住。
        # 现场就是"一按开始它就站着不动", 日志里还写着一句莫名其妙的
        # 「图标连续没认出来 (图标 113305.8 秒)」—— 而图标其实刚在起步帧里认到过。
        # 现在按 0.6 秒一帧往回排, 起步认到的那颗图标在跑起来时就是"新鲜的"。
        _t_now = float(self.clock())
        _n_fr = max(1, len(frames))
        for i, fr in enumerate(frames):
            if fr is None:
                continue
            fed += 1
            icon_xy = None
            heading = None
            if self.icon is not None:
                try:
                    got = self.icon.update(fr, _t_now - 0.6 * (_n_fr - 1 - i))
                except Exception:
                    got = None
                if got is not None:
                    icon_xy = (float(got["xy"][0]), float(got["xy"][1]))
                    # **朝向可以是 None** —— "按颜色找图标"那条兜底只给位置, 没有
                    # 朝向 (色斑算不出朝向)。以前这里直接 float(), 于是整场回放
                    # 在 prepare 里就崩了: 现场弹一个
                    # "TypeError: float() argument must be ... not 'NoneType'"。
                    # None 的语义与"还没有朝向"完全一致, 下游本来就吃得下 (2D 的
                    # 转向靠路线切线, 不靠图标朝向)。
                    try:
                        _hd = got.get("heading")
                        heading = float(_hd) if _hd is not None else None
                    except Exception:
                        heading = None
                    if heading is not None:
                        self.heading = heading
                else:
                    # 这一帧没认出图标 -> 清掉先验, 让下一帧从零重认: 否则第一帧
                    # 认到的假图标会一直当先验, 后面几帧全白给 (见 forget_prior)。
                    try:
                        self.icon.forget_prior()
                    except Exception:
                        pass
            if i > 0 and self.loc is not None:
                # 每一帧都从零开始搜: 上一帧的解不许当这一帧的先验。
                try:
                    self.loc.force_global()
                except Exception:
                    pass
            try:
                hit = self.loc.update(fr, dt,
                                      heading=(self.heading
                                               if _b(self.st, "map_rotates")
                                               else None))
            except Exception:
                hit = None
            if hit is None:
                continue
            recs.append({"hit": hit, "fr": fr, "icon_xy": icon_xy,
                         "heading": heading})
        if not recs:
            return None, ""
        best = recs[0]
        for r in recs[1:]:
            _sc = float(r["hit"].get("score") or 0.0)
            if _sc > float(best["hit"].get("score") or 0.0):
                best = r
        hit = best["hit"]
        best_xy = (float(hit["map"][0]), float(hit["map"][1]))
        # 图标偏移: 只拿**地图位置与选中帧一致**的那几帧来投票 (再取中位数)。
        # 偏移("图标在帧内哪儿")与地图匹配是两条独立通道, 但只有这一帧确实在看
        # 同一个地方时它才有意义: 认到别处的那一帧里, 图标也可能认到轮廓相似的
        # 东西, 它的偏移是垃圾 —— 混进中位数会把起点整个推走 (离线自检抓到过:
        # 坏帧的假图标把起点推偏 60 图素, 而地图匹配本身是对的)。
        agree = []
        for r in recs:
            try:
                _d = math.hypot(float(r["hit"]["map"][0]) - best_xy[0],
                                float(r["hit"]["map"][1]) - best_xy[1])
            except Exception:
                _d = 1e9
            if r is best or _d <= _f(self.st, "start_agree_px", 10.0):
                agree.append(r)
        offs = []
        for r in agree:
            if r["icon_xy"] is None or r["fr"] is None:
                continue
            try:
                _h, _w = int(r["fr"].shape[0]), int(r["fr"].shape[1])
                offs.append((r["icon_xy"][0] - _w / 2.0,
                             r["icon_xy"][1] - _h / 2.0))
            except Exception:
                pass
        icon_xy = None
        if offs and best["fr"] is not None:
            xs = sorted(o[0] for o in offs)
            ys = sorted(o[1] for o in offs)
            try:
                _h, _w = int(best["fr"].shape[0]), int(best["fr"].shape[1])
                icon_xy = (_w / 2.0 + xs[len(xs) // 2],
                           _h / 2.0 + ys[len(ys) // 2])
            except Exception:
                icon_xy = None
        # 跟踪状态拨回**选中的那一帧**: 循环里已经喂过更晚的帧, 不拨回来的话
        # 下一拍会在"别的帧"的位置附近做局部搜索, 与规划用的起点不是同一个地方。
        try:
            self.loc.seed(best_xy)
        except Exception:
            pass
        if best["heading"] is not None:
            self.heading = float(best["heading"])
        if _b(self.st, "map_rotates") and hit.get("heading_est") is not None:
            self.heading = float(hit["heading_est"])
        self.last_fix = hit
        self.pos_map = self._player_map(
            hit, {"xy": icon_xy, "heading": self.heading,
                  "score": float(hit.get("score") or 0.0)},
            best["fr"])
        return hit, self._start_note(recs, best, fed, len(agree))

    def _start_note(self, recs, best, fed: int, agree: int = 0) -> str:
        """把"起点是怎么来的"写成一句话 —— 状态行与日志里必须看得见。

        为什么值得单独写出来: 起点错了以后, 界面上的表现只是"路线不对",
        **看不出是起点错了**。把"取了几帧、最高分多少、各帧差多少"摆在状态行上,
        现场三十秒就能判断该去重新对齐地图, 还是该收紧捕捉框。
        """
        try:
            best_xy = (float(best["hit"]["map"][0]), float(best["hit"]["map"][1]))
        except Exception:
            return ""
        # **每一帧的结果都写出来** (位置 + 分数, 选中的那个带星): 现场只要把这一行
        # 拍下来, 就能分清"是这一帧的画面不对"还是"几帧都认到同一个错地方" ——
        # 这两种病的改法完全不同, 而地图上看起来一模一样。
        parts = []
        for r in recs:
            try:
                parts.append("(%.0f,%.0f)%.2f%s"
                             % (float(r["hit"]["map"][0]),
                                float(r["hit"]["map"][1]),
                                float(r["hit"].get("score") or 0.0),
                                "*" if r is best else ""))
            except Exception:
                continue
        note = ("起步定位: %d 帧 %s (带*为选中帧)"
                % (len(recs), " | ".join(parts)))

        if len(recs) > 1:
            spread = 0.0
            for r in recs:
                try:
                    spread = max(spread, math.hypot(
                        float(r["hit"]["map"][0]) - best_xy[0],
                        float(r["hit"]["map"][1]) - best_xy[1]))
                except Exception:
                    pass
            note += ", 各帧位置最大相差 %.0f 图素" % spread
            if spread > _f(self.st, "start_spread_warn_px", 12.0):
                note += (" —— ⚠ 几帧定出来的位置不一致, 起点可能不准: 到「③ 地图编辑」"
                         "做一次『地图匹配(手动对齐)』, 或把捕捉框收紧到小地图")
        if 0 < agree < len(recs):
            note += ", 其中 %d 帧位置一致" % agree
        if fed > len(recs):
            note += " (%d 帧没定上)" % (fed - len(recs))
        return note

    def _dist_to_route(self, x: float, y: float):
        """点到当前路线的最近距离 (图素)。路线为空/取不到时返回 None。

        只读工具, 不改变任何状态 —— 起步纠错那道门用它判断"这个实测位置到底
        像不像起步误差" (见 _verify_start 里的说明)。
        """
        try:
            pts = None
            for attr in ("route", "route_pts", "path_pts", "route_xy"):
                _v = getattr(self, attr, None)
                if _v:
                    pts = _v
                    break
            if not pts:
                return None
            best = None
            for p in pts:
                try:
                    px, py = float(p[0]), float(p[1])
                except Exception:
                    continue
                d = math.hypot(px - x, py - y)
                if best is None or d < best:
                    best = d
            return best
        except Exception:
            return None

    def _verify_start(self, t: float):
        """用实时定位核对起步位置; 差得多就**按实测重新规划一次**。

        为什么必须有这一道 (现场实测): 起步那几帧画面与跑起来之后的实时画面只要
        不是同一路 (切窗口的过渡、画面被挡、抓帧回退到屏幕抓取), 起步就会定到别
        处 —— 而且几帧会**一致地**定到同一个错地方 (取最高分也救不回来)。A* 是从
        起点算的, 于是整条路线换一条, 而地图上完全看不出是起点错了: 现场看到的是
        "预览里那条完美的线, 一按开始回放变成另一条"。

        判据刻意保守, 宁可不动手:
          * 只在开跑后的 start_verify_s 秒内看;
          * 要求**连续两拍**的实时定位互相吻合 (单拍可能是误配) 且分数过门;
          * 差得超过 start_verify_px 才动手, 而且只动一次。
        这是一次"起步纠错", 不是跑动中改主意 —— keep_progress=False 从头走。
        """
        if self._start_verified or self.pos_map is None or self.route_start is None:
            return
        if (t - self.t0) > _f(self.st, "start_verify_s", 3.0):
            self._start_verified = True
            return
        try:
            _sc = float(getattr(self.loc, "score", 0.0) or 0.0)
        except Exception:
            _sc = 0.0
        if _sc < _f(self.st, "locate_min_score", 0.45):
            self._verify_buf = []
            return
        _px, _py = float(self.pos_map[0]), float(self.pos_map[1])
        self._verify_buf.append((_px, _py))
        if len(self._verify_buf) > 2:
            del self._verify_buf[:-2]
        if len(self._verify_buf) < 2:
            return
        (x0, y0), (x1, y1) = self._verify_buf[-2], self._verify_buf[-1]
        _lim = _f(self.st, "start_verify_px", 45.0)
        if math.hypot(x1 - x0, y1 - y0) > max(6.0, _lim * 0.5):
            return                  # 两拍自己都对不上 (还在动/还在晃) -> 不算数
        _shift = math.hypot(x1 - self.route_start[0], y1 - self.route_start[1])
        self.start_shift = _shift
        self._start_verified = True
        if _shift <= _lim:
            return
        # ── 一道只拦"**突然跳到极远处**"的物理门 ────────────────────────────
        # 现场那一次: 起步位置 (1441,240) 明明对, 三秒后定位认到 (314.5,51.9)
        # —— 两处相隔一千多图素, 而"起步那几帧与实时帧不是同一路画面"最多也只
        # 偏几十像素。所以: 新位置离**起步位置**远到这个程度时, 只能是认到了地图
        # 上另一处很像的地方, 不可能是起步误差。
        # 为什么把这里当成合适的拦截点: 起步纠错会**整条路线重规划**(用户看到的
        # 就是"路线连终点一起换成另一条"), 破坏力最大, 所以它必须最保守。
        # 阈值取得很宽 (默认 400 图素), 正常纠错(几十像素)一律不受影响。
        try:
            _hard = max(120.0, _f(self.st, "start_verify_far_px", 400.0))
            if _shift > _hard:
                self.start_fix_rejected = getattr(self, "start_fix_rejected", 0) + 1
                if self.start_fix_rejected in (1, 5, 20):
                    self.log("⚠ 起步纠错**已否决**: 实测定位 (%.0f, %.0f) 离起步位置 "
                             "%.0f 图素 (超过 %.0f) —— 这不像起步误差, 更像认到了地图上"
                             "另一处很像的地方。**继续按起步位置走, 不换路线**。"
                             % (x1, y1, _shift, _hard))
                return
        except Exception:
            pass
        # (逐拍路线核对已经在上面做过, 走到这里说明两拍都落在路线附近)
        self.pos_map = (x1, y1)
        if not self._plan(keep_progress=False):
            self.log("⚠ 起步位置 (%.0f, %.0f) 与实测 (%.0f, %.0f) 相差 %.0f 图素, 但按实测"
                     "重新规划失败 (这条路上没有可行解)"
                     % (self.route_start[0], self.route_start[1], x1, y1, _shift))
            return
        self.replans += 1
        self.start_fixed = True
        self.log("⚠ 起步位置 (%.0f, %.0f) 与实测定位 (%.0f, %.0f) 相差 %.0f 图素 —— "
                 "起步那几帧的画面与实时画面不是同一路 (切窗口/被挡/抓帧回退), "
                 "已按实测位置重新规划。若反复出现: 重做一次「③ 地图编辑」的"
                 "『地图匹配(手动对齐)』, 或把捕捉框收紧到小地图"
                 % (self.route_start[0] if self.route_start else 0.0,
                    self.route_start[1] if self.route_start else 0.0,
                    x1, y1, _shift))

    def _plan(self, keep_progress: bool = False) -> bool:
        if self.planner is None or self.pos_map is None or not self.stops:
            return False
        pts = self.planner.plan_via(self.pos_map, self.stops)
        if not pts or len(pts) < 2:
            return False
        self.route = pts
        self.route_id += 1
        try:
            self.route_start = (float(self.pos_map[0]), float(self.pos_map[1]))
        except Exception:
            self.route_start = None
        self.follower.set_path(pts, keep_progress=keep_progress)
        return True

    def _fail(self, why: str) -> Dict[str, Any]:
        self.state = STATE_FAILED
        self.fail_reason = str(why)
        self.log("失败: %s" % why)
        # 失败也要把角色踩停 —— "它没走到, 但一直在走"是最糟的收场。
        try:
            self.stop()
            self.state = STATE_FAILED
        except Exception:
            pass
        try:
            self.sink.release_all()
        except Exception:
            pass
        return {"ok": False, "message": str(why), "route": self.route,
                "goal": self.goal_map, "start": self.pos_map}

    # ------------------------------------------------------------------
    # 丢失期间的盲走 (沿"记忆里的路线"继续走一小段)
    # ------------------------------------------------------------------
    def _coast_reason(self, t: float) -> str:
        """这一拍是不是"丢太久了"; 返回原因 ("位置" / "图标" / "位置+图标") 或 ""。

        位置与朝向是两路独立的读数, 丢哪一路都要能说出是哪一路 —— 现场排查时
        "图标上压着别的东西"和"整张小地图对不上"要做的事完全不同。
        """
        why = []
        if self._last_fix_t is not None:
            _lim = max(0.1, _f(self.st, "locate_lost_stop_s", 1.0))
            if (float(t) - float(self._last_fix_t)) >= _lim:
                why.append("位置")
        if self.icon is not None:
            _lim = max(0.1, _f(self.st, "icon_lost_stop_s", 1.5))
            if float(self.icon.lost_seconds(t)) >= _lim:
                why.append("图标")
        return "+".join(why)

    def _coast_step(self, t: float, dt: float, why: str):
        """盲走: 按**记忆里的路线 + 上一拍的速度**继续走一小段。

        为什么要有它: 起点已经靠定位建立、路线也规划好了, 中途掉一两秒就等于
        停车 —— 现场代价是实打实的 (重新起步要重新加速、停下就掉队/被怪贴上),
        而经验上"再走 1~2 秒基本就又能抓到了"。老策略"丢太久一律松手"要防的是
        **拿几秒前的位置继续瞎走**, 而不是"沿已知路线多走两步"。

        做法 (位置与朝向分开想办法):
          * 位置还新鲜 -> 直接用实测位置 (图标丢了不影响整图匹配);
          * 位置也丢了 -> **沿路线外推**: 从最近一次投影出来的弧长出发, 用里程计
            记住的速度往前走 v*dt, 取路线上的那个点当"人在哪"。这样"下一段该往
            哪拐"仍然由路线说了算, 而不是由漂移说了算;
          * 朝向没读数 -> 按住上一拍的朝向, Pure Pursuit 的航向误差本来就以路线
            切线为目标, 于是转向仍然照着路线走。

        三道闸门 (缺一不可):
          * **只在中途**: 必须有路线、有过成功定位、而且真的认准过
            (loc._good_score 够高)。起点/从来没认准 -> 一步都不走 (没有"记忆");
          * **有上限**: 从第一次触发算起最多 locate_coast_s 秒; 到点仍没恢复 ->
            松手停住 (调用方负责);
          * **终点跟前不走**: 收尾阶段判的是"贴没贴上", 外推出来的位置会把到达
            判错 —— 那段交给到达判定收车。
        返回 (keys, mouse, pointer_map); 不允许盲走时返回 None。
        """
        if self.follower is None or self.pos_map is None:
            return None
        if self.last_fix is None or self._last_fix_t is None:
            return None                  # 从来没定位到过 = 起点问题, 不许盲走
        if not getattr(self.follower, "pts", None):
            return None                  # 没有路线可记
        if float(_f(self.st, "locate_coast_s", 2.0)) <= 0.0:
            return None                  # 用户关掉了盲走
        if self.follower.finishing:
            return None                  # 终点跟前: 由到达判定收车
        _gs = (float(getattr(self.loc, "_good_score", 0.0))
               if self.loc is not None else 0.0)
        if self.loc is not None and _gs <= 0.55:
            return None                  # 一直没认准过 -> 没有可信的"记忆"
        if self._coast_t0 is None:
            self._coast_t0 = float(t)
            self._coast_s = float(self.follower.s)
            self.log("定位丢失 (%s): 先沿记住的路线盲走, 最多 %.1f 秒"
                     % (why, _f(self.st, "locate_coast_s", 2.0)))
        if (float(t) - float(self._coast_t0)) > _f(self.st, "locate_coast_s", 2.0):
            return None                  # 盲走的额度用完了
        v = min(COAST_MAX_SPEED_PX_S,
                max(0.0, float(getattr(self.odo, "speed", 0.0) or 0.0)))
        _fresh = ((float(t) - float(self._last_fix_t))
                  <= max(0.0, _f(self.st, "locate_lost_stop_s", 1.0)))
        if _fresh:
            px, py = float(self.pos_map[0]), float(self.pos_map[1])
        else:
            self._coast_s = clamp(self._coast_s + v * max(0.0, float(dt)),
                                  0.0, float(self.follower.total))
            pt = point_at_arclen(self.follower.pts, self._coast_s)
            if pt is None:
                return None
            px, py = float(pt[0]), float(pt[1])
        # 外推出来的位置**不算"走到终点"**: 到没到必须由实测位置说了算, 否则
        # 一次漂移就能让引擎以为到站了 (然后真的松手停住)。实测位置那一档不还原
        # —— 那时位置是真的, 该判到达就判。
        _keep = None
        if not _fresh:
            _keep = (self.follower.arrived, self.follower._brake,
                     self.follower._creep_fwd, self.follower._creep_on)
        try:
            _hd = self.heading_used if self.heading_used is not None \
                else self.heading
            fo = self.follower.step(px, py, _hd, v, dt,
                                    self._prev_err, now=t)
            self._prev_err = float(fo.get("err", 0.0))
        except Exception as exc:
            self.log("盲走异常: %r" % (exc,))
            return None
        if _keep is not None:
            (self.follower.arrived, self.follower._brake,
             self.follower._creep_fwd, self.follower._creep_on) = _keep
        # 盲走不加速: 看不见的时候冲得越快, 偏得越远。
        try:
            self.sprint.step(max(0.0, float(dt)), False, v,
                             math.degrees(self._prev_err))
        except Exception:
            pass
        keys = {"fwd": bool(fo.get("fwd")), "back": bool(fo.get("back")),
                "left": bool(fo.get("left")), "right": bool(fo.get("right")),
                "sprint": False}
        # 盲走也必须把 2D 的落点带出去 —— 否则 2D 下"丢失 1~2 秒继续走"这条
        # 完全失效: 键一个没按、指针一个没动, 角色当场站住, 与"盲走"的初衷相反。
        return keys, tuple(fo.get("mouse") or (0, 0)), fo.get("pointer_map")

    # ------------------------------------------------------------------
    # 主循环
    # ------------------------------------------------------------------
    def tick(self, frame_bgr=None, now: Optional[float] = None) -> Dict[str, Any]:
        t = float(self.clock() if now is None else now)
        if not getattr(self, "_t_started", False):
            # 第一拍才定时间基准, 而且**用调用方给的那个 t** —— 引擎因此同时
            # 兼容"自己取时钟"和"外部喂时间戳"两种用法。
            self._t_started = True
            self.t0 = t
            self.last_t = t
            self.last_locate_t = -1e9
        dt = 0.0 if t < self.last_t else clamp(t - self.last_t, 0.0, 0.5)
        self.last_t = t
        self.frame_n += 1

        if self.state not in (STATE_RUNNING, STATE_ARRIVED):
            return self.telemetry(t, dt)

        if _f(self.st, "max_runtime_s", 0.0) > 0 and (t - self.t0) > \
                _f(self.st, "max_runtime_s", 0.0):
            self._fail("超过最大运行时间")
            return self.telemetry(t, dt)

        # ---- 1) 朝向: 每个控制节拍都读 ----
        # 位置与朝向是两个不同速率的传感器: 位置靠整图匹配 (贵, locate_hz), 朝向
        # 只是在图标附近做一次小搜索 (便宜)。把朝向压到定位频率上, 转向控制器就
        # 只能拿到"半秒前"的航向 —— 急转时必然过冲, 现场就是画龙。
        if frame_bgr is not None and self.icon is not None:
            ic_hit = self.icon.update(frame_bgr, t)
            if ic_hit is not None:
                # 朝向**可以是 None** (按颜色找图标那条兜底只给位置) —— 那时保留
                # 上一拍的朝向 (没有就保持 None), 绝不能 float(None) 把整场带走。
                try:
                    _hd = ic_hit.get("heading")
                    if _hd is not None:
                        self.heading = float(_hd)
                except Exception:
                    pass

        # ---- 1b) 定位 (独立频率) ----
        loc_period = 1.0 / max(1.0, _f(self.st, "locate_hz", 10.0))
        if frame_bgr is not None and (t - self.last_locate_t) >= loc_period:
            self._step_locate(frame_bgr, t)
            self.last_locate_t = t
            # 里程计与转向辨识都必须踩在**定位节拍**上: 位置和航向只有这一拍才
            # 更新, 按控制节拍去算会得到"一半的间隔里位移为 0、另一半里位移翻倍"
            # —— 速度被高估一倍, 前视距离跟着变长, 控制器就开始画龙。
            if self.pos_map is not None:
                self.odo.update(t, self.pos_map[0], self.pos_map[1],
                                self.heading)
            self._identify_turn(t, self._locate_dt)
            # 起步核对: 起步那几帧定出来的位置, 用**跑起来之后的实时定位**再确认一次。
            self._verify_start(t)

        # ---- 1c) 这一拍**用哪个朝向** ----
        # 图标通道给得出就用它; 给不出 (模板太小 / 只有颜色或 YOLO 位置-only /
        # 没抠图标) 就退到"移动方向" —— 那仍然是一个能闭环的朝向。两条都没有才是
        # 真正的开环直走, 而那条退路**只该在没有任何传感器时**走: 以前只要图标
        # 朝向是 None 就一路朝前, 现场就是"3D 开始回放之后怎么都不转向"。
        self.heading_src = "icon" if self.heading is not None else ""
        _hd = self.heading
        if _hd is None and not self._mode2d():
            _hd = self._motion_heading()
            if _hd is not None:
                self.heading_src = "motion"
        self.heading_used = _hd
        try:
            # 供控制器区分"这是从移动方向推出来的": 那条读数天生滞后, 增益要收小,
            # 否则每一拍都按一个"半秒前"的角度去推镜头, 必然过冲 (画龙)。
            self.follower.hdg_src = self.heading_src
            from mainapp.script_engine.pathfinding_turn import mouse_feedback_ready
            self.follower._mouse_feedback_fresh = mouse_feedback_ready(
                self, t, frame_bgr is not None)
        except Exception:
            pass

        # ---- 3) 到达 / 停止 ----
        if self.follower.arrived:
            if self.arrived_t is None:
                self.arrived_t = t
                self._stop_click_2d(t)     # 2D: 先把它踩停 (见 _stop_click_2d)
            self.state = STATE_ARRIVED
            _sp, _sl = self._stop_state(t)
            self._apply({}, (0, 0), t, pointer=_sp, lmb=_sl)
            if t - self.arrived_t >= _f(self.st, "arrive_hold_s", 0.30):
                self.state = STATE_STOPPED
            return self.telemetry(t, dt)
        self.arrived_t = None

        # ---- 4) 偏离路线 -> 重规划 ----
        self._maybe_replan_on_deviation(t, dt)

        # ---- 5) 卡死检测 / 脱困 ----
        # ══ **"我们现在在让它走吗" 这一个信号, 2D 与 3D 不是同一件事** ═════════
        # 3D 看的是"前进键是不是按着"; 而 2D **根本没有前进键** —— 它靠"点击
        # 画面上的某个点"。这里原来只有 3D 那一个判据, 于是 2D 里 moving **恒为
        # False** -> StuckGovernor.step 第一句就 "if not moving: return" ->
        # **2D 的脱困从来没有触发过**。
        # 现场表现与用户报的一模一样: "角色被卡住了, 2D 的脱困好像没起作用,
        # 它只会一直点着鼠标往前走" —— 因为卡死检测压根没跑, 控制环还在按前视点
        # 往前点。2D 自己的"在推进"信号有几个, 任一成立就算:
        #   * 手上有一击在路上 (clicker.last_aim 有值) —— 点击类的三种引导方式;
        #   * 正按着方向键 —— 键盘八向那一档;
        #   * 指针/左键正在下发 (按住 / 指针跟随)。
        _m2d = self._mode2d()
        _moving = bool(self.follower.finishing) or bool(self.pressed.get("fwd"))
        if _m2d:
            # 「跟丢太久 -> 主动停住等定位」(lost_parked) **不算"我们在让它走"**:
            # 那是我们**故意**让它站着的, 拿去喂卡死检测就会在"等定位"的时候
            # 触发脱困, 把角色盲着推走。
            _driving2d = bool(self.lmb or self.pointer is not None
                              or any(bool(self.pressed.get(k))
                                     for k in ("fwd", "back", "left", "right")))
            _moving = bool(_moving or (_driving2d and not self.lost_parked)
                           or (not self.lost_parked and getattr(
                               getattr(self.follower, "clicker", None),
                               "last_aim", None) is not None))
        recovery = self.stuck.step(t, dt,
                                  # **收尾阶段一律不算卡死。**
                                  # 这里原来是「按着前进键 and not finishing」——
                                  # 也就是终点跟前**恒为"没动"**, 于是收尾时的"没位移"
                                  # 会把卡死计时器喂满。现场报的就是这个: 快到目标时
                                  # 前进键变成一点点戳、人没动, 过一会儿直接进脱困,
                                  # 把收尾搅得更乱。
                                  # 终点跟前走不动的原因是"已经在收车了", 不是被卡住;
                                  # 收尾自己有一条诚实的出口 (再也靠不近 -> 如实收车,
                                  # 见 step 里的 _stall), 不需要脱困来插手。
                                  moving=_moving,
                                  # ⚠ 「航向长时间压不下去」是 **3D 专有**的判据
                                  # (镜头转不过来)。2D 里 heading_err 是"落点方向与
                                  # 切线方向之差", 路线一拐就大 —— 拿它去判卡死,
                                  # 每个弯道都会触发脱困。2D 一律报 0。
                                  mean_err=(0.0 if _m2d
                                            else self.follower.heading_err),
                                  heading=(None if _m2d else self.heading_used))
        self.stuck.note(t, *(self.pos_map or (0.0, 0.0)),
                        0.0 if _m2d else self.follower.heading_err)
        # ══ 脱困**开始**必须留一行日志 ═══════════════════════════════════════
        # 现场最常问的一句就是"它到底有没有在脱困"。以前整条 2D 脱困根本没触发
        # (见上面那一段), 而日志里一个字都没有 —— 只能靠猜。
        # 2D 还要把"这一拍改成往哪点"说清楚: 用户看到的是鼠标换了个地方点。
        try:
            _note = str(getattr(recovery, "note", "") or "")
            if recovery.active and _note and _note != self._rec_note:
                self._rec_note = _note
                _kind = _note.split(" ")[0]
                if _m2d:
                    _what = {"后退脱离": "改成朝**后方**点一下",
                             "原地转向": "改成朝**侧方**点一下",
                             "侧向脱离": "改成朝**斜前方**点一下",
                             "重规划绕行": "绕开卡死点重新规划一条路线"}
                    self.log("2D 脱困: %s (%s) —— %s (不是继续照着前视点往前点)"
                             % (_kind, self.stuck.reason,
                                _what.get(_kind, "换个方向点")))
                else:
                    self.log("脱困: %s (%s)" % (_kind, self.stuck.reason))
            elif not recovery.active:
                self._rec_note = ""
        except Exception:
            pass
        if recovery.active and recovery.level >= 99:
            self._fail(self.stuck.reason or "脱困失败")
            return self.telemetry(t, dt)
        if recovery.replan:
            self._replan_with_halo(recovery.halo, t)

        # ---- 5b) 位置/图标丢太久: 先沿记忆里的路线盲走, 走完还没恢复才松手 ----
        # 老策略是"丢太久一律松手停住"。它要防的是**拿几秒前的位置继续瞎走**
        # (现场"角色在地图上乱走、路线和真实位置完全对不上"); 但起点已经认准、
        # 路线也规划好时, 掉一两秒就停车是另一回事 —— 而经验上"再走 1~2 秒基本
        # 就又能抓到了"。所以分两档: 先盲走 (上限 locate_coast_s), 到点还没恢复
        # 才松手 (松手/盲走都由 _coast_step 的门槛说了算)。
        _why = self._coast_reason(t)
        if _why:
            _coast = self._coast_step(t, dt, _why)
            if _coast is not None:
                self.coasting = True
                _cptr = self._pointer_client(_coast[2])
                # 盲走不算"新点击": 位置是外推出来的, 拿它当比例辨识的样本会
                # 把 k 带偏 (外推的位置本来就不是角色真到的地方)。hold 模式
                # 维持按住, click 模式不再发起新点击 —— 只有位置是真的时候
                # (第一档 _fresh) 才继续点。
                _steer = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                             or p2d.STEER_CLICK)
                _lmb = bool(_steer == p2d.STEER_HOLD and _cptr is not None)
                self._apply(_coast[0], _coast[1], t, pointer=_cptr, lmb=_lmb)
                return self.telemetry(t, dt)
            self.coasting = False
            self.lost_parked = True
            if self._lost_note != _why:
                self._lost_note = _why
                _il = (self.icon.lost_seconds(t) if self.icon is not None
                       else -1.0)
                self.log("%s连续没认出来 (图标 %.1f 秒) -> 先停住不动。盲走额度"
                         "(%.1f 秒) 已经用完。检查: 捕捉框是否盖住小地图、图标模板"
                         "是否还是当前游戏里的样子、小地图上是否有别的东西压在角色"
                         "图标上、小地图是否半透明 (「定位与节拍」页那个勾选) "
                         "(累计被门限否掉 %d 次, 其中颜色 %d 次)"
                         % (_why, _il, _f(self.st, "locate_coast_s", 2.0),
                            (self.icon.rejects if self.icon else 0),
                            (self.icon.color_rejects if self.icon else 0)))
            self._apply({}, (0, 0), t)
            return self.telemetry(t, dt)
        self._coast_t0 = None
        self._coast_s = 0.0
        self.coasting = False
        self.lost_parked = False
        self._lost_note = ""
        self._icon_stop_logged = False

        # ---- 6) 路径跟踪 ----
        keys: Dict[str, bool] = {}
        mouse = (0, 0)
        pointer_map = None
        lmb = False
        driving = False
        fo: Dict[str, Any] = {}
        mode2d = self._mode2d()
        if recovery.active:
            if mode2d:
                # 2D 的脱困不是"按键", 而是"换个地方点" —— 见 _escape_2d 的说明。
                esc = self._escape_2d(recovery, t)
                f_keys = {"fwd": False, "back": False, "left": False, "right": False}
                f_keys.update(esc.get("keys") or {})
                pointer_map = esc.get("pointer_map")
                lmb = bool(esc.get("lmb"))
                driving = bool(esc.get("driving")) and not bool(esc.get("keys"))
            else:
                keys.update(recovery.keys)
                f_keys = {k: bool(keys.get(k))
                          for k in ("fwd", "back", "left", "right")}
        else:
            self._esc_last_t = -1e9
            try:
                fo = self.follower.step(self.pos_map[0], self.pos_map[1],
                                        self.heading_used, self.odo.speed, dt,
                                        self._prev_err, now=t)
            except Exception as exc:
                self.log("跟踪异常: %r" % (exc,))
                fo = {"fwd": True, "back": False, "left": False, "right": False,
                      "mouse": (0, 0), "err": 0.0}
            self._prev_err = float(fo.get("err", 0.0))
            f_keys = {"fwd": bool(fo.get("fwd")), "back": bool(fo.get("back")),
                      "left": bool(fo.get("left")), "right": bool(fo.get("right"))}
            mouse = tuple(fo.get("mouse") or (0, 0))
            pointer_map = fo.get("pointer_map")
            lmb = bool(fo.get("lmb"))
            driving = bool(fo.get("driving"))

        # 地图落点 -> 客户区落点。**必须在这里做, 不能交给注入层**: 落点钳制
        # (视口边界 / 安全区) 要知道客户区尺寸与锚点, 那是引擎侧的知识。
        pointer = None
        if pointer_map is not None and mode2d:
            pointer = self._pointer_client(pointer_map)
            if (not recovery.active) and pointer is not None                     and bool(fo.get("click")):
                # 这一拍真的点下去了 -> 给比例辨识登记一个样本。必须用**点击
                # 当拍**的锚点, 所以紧挨着注入之前登记, 不能等下一拍。
                try:
                    self.view.note_click(t, pointer, self.pos_map)
                except Exception:
                    pass

        # ---- 7) 加速 ----
        if mode2d:
            # 2D 没有"前进键"这个信号, 用"这一拍在不在主动推进"代替。
            want_sprint = bool(driving) and not self.follower.finishing
        else:
            want_sprint = bool(f_keys.get("fwd")) and not bool(f_keys.get("back"))
        pressed_sprint = self.sprint.step(dt, want_sprint, self.odo.speed,
                                          math.degrees(self._prev_err))
        f_keys["sprint"] = bool(pressed_sprint)

        self._apply(f_keys, mouse, t, pointer=pointer, lmb=lmb)

        # ── 2D 跟踪: 每秒一行, 把"指针为什么在那儿"写下来 ────────────────
        # 2D 的现场问题几乎都是"鼠标不按想的那样动": 要么一直不动, 要么总是回到
        # 同一个地方。而这三种原因的**界面表现一模一样** ——
        #   * 引导方式选了「点击」: 指针只在点击那一拍才更新, 其余时间就停在原地;
        #   * 每一拍都被判成"收尾": 指针被收回角色身上 (= 摄像机跟随时那个固定
        #     的屏幕点), 于是看起来就是"总是回到同一处";
        #   * 落点算出来就等于锚点: 比例 screen_per_map 没标定 / 为 0 时, 地图上
        #     再远的点换算到客户区也只有那么几个像素。
        # 只报数字没法区分, 所以把**落点、指针、锚点、比例、原因**一起打出来。
        if mode2d:
            try:
                _now2 = float(t)
                if _now2 - float(getattr(self, "_t2d_trace_t", -99.0)) >= 1.0:
                    self._t2d_trace_t = _now2
                    _ax = _ay = float("nan")
                    try:
                        _ax, _ay = self.view.anchor_center()
                    except Exception:
                        pass
                    # 点击**累计次数**必须在这一行里: "点击频率改了没反应"这类
                    # 问题只有把它数出来才能回答 (引擎的点击节流有几道门, 光看
                    # 界面上的一个数分不清是哪一道在起作用)。
                    try:
                        _nclick = int(self.follower.clicker.clicks)
                    except Exception:
                        _nclick = -1
                    self.log(L('pf_2d_trace') % (
                        str(self.pos_map), str(pointer_map),
                        "无" if pointer is None else "(%.0f,%.0f)" % pointer,
                        "(%.0f,%.0f)" % (_ax, _ay),
                        "按下" if lmb else "松开", _nclick,
                        # 比例就是 ViewMap.scale (手工值 > 在线辨识 > 保守先验)。
                        # 这里以前读的是 view.screen_per_map —— ViewMap 根本没有
                        # 这个属性, 于是每一行都印「比例=0.000」, 而这一行存在的
                        # 理由恰恰是让人一眼看出"比例是不是还没学到"。
                        float(getattr(self.view, "scale", 0.0) or 0.0),
                        str(fo.get("note") or fo.get("reason") or "")))
            except Exception:
                pass

        # ---- 8) 收尾 ----
        if self.planner is not None:
            self.planner.prune_halos(t)
        return self.telemetry(t, dt)

    # ------------------------------------------------------------------
    def _step_locate(self, frame_bgr, t: float):
        if self.loc is None:
            return
        loc_dt = max(1e-3, (t - self._prev_locate_t)) if self._prev_locate_t \
            else max(1e-3, 1.0 / max(1.0, _f(self.st, "locate_hz", 10.0)))
        self._prev_locate_t = t
        self._locate_dt = loc_dt
        # 朝向由**每次控制节拍**去读 (见 tick 里的 self.icon.update), 这里只负责
        # 位置; 小地图随角色旋转时, 定位要用当前朝向才能把帧转回北朝上。
        ic = self._icon_hit()
        fix = self.loc.update(frame_bgr, loc_dt,
                              heading=(self.heading if _b(self.st, "map_rotates")
                                       else None))
        if fix is None:
            return
        # 旋转小地图: 朝向由"转到哪个角度才对得上地图"给出 (图标恒朝上, 不含信息)。
        if _b(self.st, "map_rotates") and fix.get("heading_est") is not None:
            self.heading = float(fix["heading_est"])
        self.last_fix = fix
        self._last_fix_t = float(t)      # 盲走要判"位置多久没更新了"
        self._locate_dt = loc_dt
        # ══ **位置提交的最后一道出口: 与上一拍比连续性** ══════════════════════
        # 为什么必须在这里、而不是在 update() 里面: update() 返回的 fix 是**帧心**
        # 在地图上的位置, 而最终位置还要再叠一次"图标相对帧心的偏移"
        # (见 _player_map)。前面所有门 (分数门/传送门限/全局确认) 都只检查了 fix,
        # **叠加之后的最终位置从来没人检查过** —— 图标这一拍没抓到 (icon_hold)
        # 或者抓错时, 位置就被那个偏移推出去了, 而界面上完全看不出来。
        #
        # 现场画面 (用户截图): 橙色路线走到一半没问题, 快到终点时**角色标记突然
        # 出现在路线右下方很远处**, 然后从那里长出一堆乱路线。那一下就是这个缺口。
        #
        # 判据: 与本拍**预测位置** (上一拍位置 + 速度×dt) 比。超出门限就**不采信
        # 这一拍** —— 位置停在上一拍、当作丢失处理 (车会按盲走策略继续, 而不是
        # 从错位置重新规划)。门限是物理量, 不随地图大小变。
        try:
            _new = self._player_map(fix, ic, frame_bgr)
        except Exception:
            _new = None
        if _new is not None and self._prev_pos_map is not None and loc_dt > 1e-3:
            try:
                _vmax = float(_f(self.st, "locate_max_speed_px_s", 900.0))
            except Exception:
                _vmax = 900.0
            _allow = _vmax * float(loc_dt) * 2.0 + 24.0
            _jx = float(_new[0]) - float(self._prev_pos_map[0])
            _jy = float(_new[1]) - float(self._prev_pos_map[1])
            _jump = math.hypot(_jx, _jy)
            if _jump > _allow:
                self.pos_jump_rejected = int(getattr(self, "pos_jump_rejected", 0)) + 1
                if self.pos_jump_rejected in (1, 5, 25):
                    self.log("⚠ 这一拍的位置**没采信**: 从 (%.0f, %.0f) 跳到 "
                             "(%.0f, %.0f) = %.0f 图素, 超过一拍的合理上限 %.0f —— "
                             "看着像认到了地图上另一处很像的地方。位置停在上一拍, "
                             "**不按它重新规划**。"
                             % (float(self._prev_pos_map[0]),
                                float(self._prev_pos_map[1]),
                                float(_new[0]), float(_new[1]), _jump, _allow))
                return
        if _new is not None:
            self.pos_map = _new
            self._prev_pos_map = (float(_new[0]), float(_new[1]))
        # 2D: 比例在线辨识的观测口。每次定位成功都喂一拍 —— 它自己判"角色停没停
        # 下来、走的方向对不对", 不满足就什么都不做 (见 ViewMap.observe)。
        if self._mode2d() and self.view is not None:
            try:
                self.view.observe(t, self.pos_map, self.odo.speed)
                # 比例的学习进度**必须写进日志**: 它决定"点得准不准", 而现场只看
                # 画面是分不出"它还在学"与"它学歪了"的。
                _n = str(getattr(self.view, "last_note", "") or "")
                if _n and _n != self._view_note:
                    self._view_note = _n
                    self.log(_n)
            except Exception:
                pass

    def _icon_hit(self):
        """当前这一拍的角色图标读数 (没找到就是 None)。"""
        xy = self.icon.xy if self.icon is not None else None
        if xy is None:
            return None
        return {"xy": xy, "heading": self.heading,
                "score": (self.icon.score if self.icon is not None else 0.0)}

    def _player_map(self, fix: Dict[str, Any], ic, frame_bgr):
        """帧中心在地图上的位置 -> **角色**在地图上的位置。

        两步之差就是「图标相对帧心的像素偏移」。这一步错了从界面上完全看不出来:
        地图还是那张地图、路线还是那条路线, 只是角色永远走在路线旁边。所以位置
        只能靠找图标本身 —— 拿帧心顶替是这类引擎最经典的隐性偏差。
        """
        xy = ic.get("xy") if isinstance(ic, dict) else None
        shape = frame_bgr.shape[:2] if frame_bgr is not None else None
        # 上一拍实测的图标偏移 (地图像素)。这一拍没抓到图标时用它顶住 —— 只有
        # **从来没抓到过**才允许退回框心 (那才是真的没有信息)。
        _last = self.pos_off if str(self.pos_src) in ("icon", "icon_hold") else None
        # 比例一律取**这一帧匹配量出来的**(fix["scale"]), 见 player_map_from_fix。
        x, y, src, off = player_map_from_fix(
            self.mf, fix, xy, shape, last_off=_last,
            scale=(fix or {}).get("scale"))
        self.pos_src = src
        self.pos_off = off
        # ── 把"位置从哪来"变成可数的东西 ────────────────────────────────────
        # 现场那个病 (角色标记出现在路线外很远处, 分数却很高) 的根因就在**这一项**:
        # 匹配给的是帧心位置 (准的), 而角色位置 = 帧心 + "图标相对框心的偏移"。
        # 偏移抓错/过期时, 位置就被推到地图上另一个地方, 而**分数完全正常** ——
        # 光看分数永远查不出来。所以这里把三件事记下来, 遥测里露出去:
        #   * 连续多少拍没抓到图标 (icon_hold 顶太久的偏移一定过期)
        #   * 这一拍偏移与上一拍差了多少 (突然变几十像素 = 那个偏移不可信)
        try:
            if str(src) == "icon":
                self._icon_miss = 0
            else:
                self._icon_miss = int(getattr(self, "_icon_miss", 0)) + 1
            _po = tuple(float(v) for v in off)
            _pv = getattr(self, "_pos_off_prev", None)
            self._pos_off_delta = (math.hypot(_po[0] - _pv[0], _po[1] - _pv[1])
                                   if _pv is not None else 0.0)
            self._pos_off_prev = _po
        except Exception:
            pass
        return (x, y)

    def _identify_turn(self, t: float, span: float):
        """把"这一段时间里航向实际转了多少"回灌给控制器做在线辨识。"""
        if self.follower is None:
            return
        pressed_t, signed_t, mouse_dx, mouse_dh = self.follower.take_press_stats()
        if self.heading is None:
            return
        if self._prev_heading is None:
            self._prev_heading = self.heading
            return
        dh = ang_diff(self.heading, self._prev_heading)
        self._prev_heading = self.heading
        self.follower.identify(dh, max(0.02, float(span)), pressed_t,
                               signed_t, mouse_dx, mouse_dh)

    def _pointer_client(self, aim_map):
        """地图落点 -> 游戏**客户区**坐标 (屏幕原点由注入层加)。

        两道安全化都在 ViewMap.aim_client 里做, 而且都是"沿射线拉回":
        **绝不改方向** —— 落点被轴对齐裁到旁边, 角色就会朝一个我们没规划过的
        方向走, 而地图上那条路线看起来完全正常。
        """
        if aim_map is None or self.view is None:
            return None
        # ══ **拿不到客户区尺寸时, 一个落点都不发** ═══════════════════════════
        # 锚点 = 客户区中心 + 盘偏移 (view_anchor_x/y 是**相对中心的偏移**)。尺寸
        # 未知 (view_w/h <= 0) 时 anchor_center() 会退成"直接把盘偏移当绝对坐标",
        # 于是锚点≈(0,0) = 客户区左上角 —— 每一击都指向屏幕左上角那个世界点,
        # 角色朝着一个固定方向越走越远, 而地图上的路线看着完全正常。
        # 宁可这一拍不动 (位置/朝向照旧更新, 下一位姿再试), 也不发一个错落点。
        try:
            if float(getattr(self.view, "view_w", 0.0) or 0.0) <= 0.0 \
                    or float(getattr(self.view, "view_h", 0.0) or 0.0) <= 0.0:
                if not getattr(self, "_noview_logged", False):
                    self._noview_logged = True
                    self.log("⚠ 拿不到游戏客户区尺寸 -> **这一拍不发落点**: "
                             "锚点会退成客户区左上角, 角色会朝一个固定方向一直走。"
                             "请检查捕捉器/窗口绑定是否还在 (客户区尺寸由它给出)。")
                return None
        except Exception:
            pass
        try:
            self.view.set_player(self.pos_map)
            # 「指针贴在哪条轨道上」= track_radius_px (盘的外环 / 内圈+设定 / 自动),
            # 算法只有那一份 —— 诊断脚本读的是同一个函数, 不会出现"界面说一套、
            # 引擎做另一套"。
            _ride, _rsrc = track_radius_px(self.st)
            if _ride <= 0.0:
                # 连盘都没有 (老卡片 / 还没摆盘): 老规矩 —— 安全区 × 比例。
                span = self.view.safe_span_px()
                max_len = span * clamp(_f(self.st, "view_aim_span", 1.0),
                                       0.05, 1.0)
            else:
                max_len = _ride
            # **这里曾经有一个"内环死区" (nav_inner_px), 已经删掉。**
            #
            # 当时的想法是"落点离角色太近就不指方向", 防目标跟前的抖动。但它
            # 把**路线自己的事**当成了用户的事: 落点离角色多远, 是由"前视点在
            # 地图上离角色多远"决定的 —— 那通常只有几十像素。于是一个 158 像素
            # 的内环会**吞掉每一拍的落点**, 每拍都返回角色自己 = 零方向 =
            # 指针一动不动。现场就是"开始回放后鼠标不会移动", 而盘在屏幕上看
            # 起来完全正常。
            #
            # 而且它本来就多余: "该不该停"由 PathFollower 的收尾 (_brake) 与
            # 到达判定管, 不归用户画的那个圈管。现在内环只剩一个作用 ——
            # **用它的圆心标出角色在屏幕上的位置** (那就是 view_anchor)。
            pt = self.view.aim_client(aim_map, max_len_px=max_len)
            if _ride > 0.0:
                # ══ **有轨道就按"摇杆"来: 指针贴在这条轨道上走** ═════════════════
                # 方向朝着下一步要去的地方 —— 这正是用户画那个圈时说的: "在外圈
                # 顺时针/逆时针转着调方向, 在外圈点击画面"。
                # 下面说的"外环半径"就是这个 _ride (见 track_radius_px): 没填距离
                # 时它就是盘的外环(0.95 倍), 填了就是"角色圈 + 那个数", 仍然被外环
                # 压着 —— 两者是同一条轨道, 不再分岔 (分岔就会出现"填了数却不生效"
                # 这种查不出来的事)。
                #
                # 为什么必须这样, 而不是"把地图位置换算成屏幕位置":
                #   * **方向与比例无关**。换算要用 screen_per_map, 而它没标定时
                #     (或标错了) 一个 60 图素的前视点换算到客户区只剩几个像素,
                #     于是指针**一直落在角色身上** —— 现场就是"鼠标只会点击角色
                #     身上, 不会在外圈点击"。
                #   * 放多远由**用户亲手画的**外环决定, 不由一个猜出来的比例决定。
                #   * 指向远处的目标时, 外环上的点比"真实世界点"更稳: 它不会因为
                #     路线拐弯而在屏幕上乱跳。
                #
                # 方向取自 aim_client 的结果 —— 那里面已经做过"沿射线拉回", 方向
                # 是可信的; 这里只把**长度**换成外环半径。
                try:
                    ax, ay = self.view.anchor_center()
                except Exception:
                    return pt
                _dx = float(pt[0]) - float(ax)
                _dy = float(pt[1]) - float(ay)
                _d = math.hypot(_dx, _dy)
                if _d < 1e-6:
                    # 没有方向 (落点就在角色身上) = 零方向 = 停。这时指针就该在
                    # 角色身上 —— 这是唯一说得通的落点。
                    return (float(ax), float(ay))
                _ux, _uy = _dx / _d, _dy / _d
                # **放多远: 就是这条轨道半径** (没填距离时 = 外环的 95%, 免得正压
                # 在圈线上 —— 有些游戏把圈线本身当成"圈外")。
                #
                # 这里曾经是"落点越近, 指针往回收得越多" (0.25~0.85 x 外环), 两个
                # 理由现在都不成立:
                #   * 比例一坏, 收的就是**每一拍** —— 现场正是"鼠标只在中心黄圈里
                #     动、永远不上外圈" (用户报的就是这个);
                #   * "落点近了就点近一点 = 角色慢下来" 是拿**路线自己的事**去改
                #     用户画的圈。该不该停由收尾 (_brake) 与到达判定管, 收车还有
                #     主动踩停 (_stop_click_2d)。
                #
                # 内圈 (nav_inner_px) 在这里有两个身份:
                #   * 没填距离时 —— 它只是那条不许越过的底线, 而它天然满足
                #     (内圈最多只有外环的 0.90, 指针走在 0.95 x 外环上), 引擎侧
                #     不必再单独夹一次;
                #   * 填了距离时 —— 它就是**量距离的起点**: 指针 = 内圈 + 那个数
                #     (见 track_radius_px, 外环仍然是天花板)。
                _len = _ride
                # ══ **路线感知: 一击不许切掉超过 click_leg_turn_deg 的弯** ═══════
                # 点击移动里角色是**直线**走向落点的, 而落点长度是"用户画的盘半径
                # ÷ 比例" —— 实测能到几百地图像素。路线一弯, 这一击就把弯切掉了:
                # 绿线系统性贴在内侧, 弯越多偏得越远 (现场就是"绿线和橙线走着走着
                # 就不重合了, 导航标在转、鼠标却没跟着转")。
                #
                # 判据与 view_calib_probe_deg 那条**同源**: 沿路线往前走, 切线转过
                # 这个角度的地方就是这一击最远能到的地方。直路上切线一路上都不转,
                # 于是它等于"不限制" —— 正常情况一个字节都不改。
                try:
                    _turn = math.radians(clamp(_f(self.st, "click_leg_turn_deg",
                                                  25.0), 0.0, 90.0))
                    _pts_l = getattr(self.follower, "pts", None)
                    # ⚠ **这一刀只在用户显式开了 click_leg_max_px 时才收**。
                    # 理由: "指针永远贴在外环上"是用户画那个盘时看得见的约定
                    # (tools/pf_2d_check 里也有硬断言), 不能因为路线弯就偷偷把
                    # 指针收回圈里 —— 那等于改了用户画的盘。默认 0 = 一个字节不变。
                    _cap_on = _f(self.st, "click_leg_max_px", 0.0) > 0.0
                    if _turn > 0.0 and _cap_on and _pts_l and len(_pts_l) >= 2:
                        _s0 = float(getattr(self.follower, "s", 0.0) or 0.0)
                        _total = polyline_length(_pts_l)
                        _t0 = tangent_at_arclen(_pts_l, _s0)
                        _reach = max(0.0, _total - _s0)
                        _s = _s0
                        while _s < min(_total, _s0 + 600.0):
                            _s += 4.0
                            _t1 = tangent_at_arclen(_pts_l, _s)
                            if _t1 is None or _t0 is None:
                                break
                            if abs(ang_diff(_t1, _t0)) > _turn:
                                _reach = max(0.0, _s - _s0)
                                break
                        _sc_l = float(getattr(self.view, "scale", 0.0) or 0.0)
                        if _sc_l > 1e-9 and _reach > 0.0:
                            _len = min(float(_len), float(_reach) * _sc_l)
                except Exception:
                    pass
                # ══ **可选: 给"一击"的地图长度封顶** (click_leg_max_px) ═══════════
                # 盘半径是**客户区像素**, 换算到地图上还要除以比例 —— 比例估偏时
                # 一击能横跨几百地图像素 (实测: 150 客户区像素 / 0.5 = 300 图素),
                # 而"该不该重新点"盯的前视点只有 10~100 图素。只要重新点击被拖慢
                # 一次 (最小间隔/让路/节拍), 角色就是拿着一条几百图素的直线去切弯
                # ——绿线于是系统性切在橙线内侧。
                # 这个上限**只缩短、不改方向** (方向由 aim_client 保证), 落在
                # "点近了只是点得勤"的安全侧; 0 = 不限制 (老卡片一个字节不变,
                # 盘上"指针贴外环"那条约定也不受影响)。
                # 现场对症: 盘半径 ÷ 比例可能给出几百图素的一击, 而路线是弯的
                # —— 角色直线走过去就把弯切掉了 (绿线贴内侧、越走越偏)。用户想
                # 收这一刀时填 click_leg_max_px (建议先试 80~120), 配合
                # click_leg_turn_deg (沿路线转过这个角度就不再走更远)。
                try:
                    _leg = _f(self.st, "click_leg_max_px", 0.0)
                    if _leg > 0.0:
                        _sc = float(getattr(self.view, "scale", 0.0) or 0.0)
                        if _sc > 1e-9:
                            _len = min(float(_len), float(_leg) * _sc)
                except Exception:
                    pass
                #
                # ══ **例外: 终点已经在圈里的时候, 那一击必须点在终点上** ═══════ —— 顺着方向
                # 点到圈上去就等于把角色送到终点**外面**, 它会一路冲过去, 直到收车
                # 的"踩一脚刹车"才停下。离线实测 (外环 114 客户区像素 / 比例 0.5):
                # 一律点外环 -> 冲过终点 18 地图像素; 终点在圈里就点终点 -> 3.8,
                # 与老的"按比例换算"行为一致 (那一条本来就走得到)。
                #
                # 判据只看"终点在屏幕上离角色多远": 比外环近 -> 点到终点上。
                # (方向仍然取自落点 —— 它才是"下一步该往哪走", 终点只是那一击的
                #  长度上限。)
                _d_goal = None
                try:
                    _gp = None
                    _pts = getattr(self.follower, "pts", None)
                    if _pts:
                        _gp = (float(_pts[-1][0]), float(_pts[-1][1]))
                    elif self.goal_map is not None:
                        _gp = (float(self.goal_map[0]), float(self.goal_map[1]))
                    if _gp is not None:
                        _mx, _my = self.view.map_to_client(_gp)
                        _d_goal = math.hypot(_mx - float(ax), _my - float(ay))
                except Exception:
                    _d_goal = None
                # **这一条只在"终点在屏幕上多远"可信的时候成立** —— 那个距离是
                # 用屏幕比例 (screen_per_map) 算出来的。比例没手填、又还没学到样本
                # 时它和猜没两样, 拿它当半径上限就会把指针从外环拉回圈里:
                # 现场 (Albion: 小地图比主画面缩略几十倍, 比例初值 1.5 而真值大两个
                # 数量级) 目标明明在十几个屏幕之外, 指针却只走到 60% 半径 —— 用户
                # 看到的就是"还是不上外圈、角色也动不起来"。
                # 比例不可信时老老实实贴外环: 长度本来就该由用户画的圈决定, 方向
                # 才是这个盘要表达的东西。
                _guess = True
                try:
                    _guess = bool(self.view.prior_is_conservative())
                except Exception:
                    _guess = True
                if (not _guess) and _d_goal is not None and _d_goal < _len:
                    _len = max(0.0, float(_d_goal))
                # **安全区优先**: 长度一旦换成常数, aim_client 的第二道保险
                # (沿射线拉回安全区) 就没人做了 —— 一个画得比安全区还大的盘会把
                # 指针推到画面外, 点到的就是别的窗口 (HUD/血条/小地图之外)。
                # 所以沿**同一条射线**再夹一次; 方向依然一个字节都不改, 只是点近
                # 一点 —— 与 aim_client 同一条纪律。
                try:
                    _lim = float(self.view.ray_limit_px(_ux, _uy))
                except Exception:
                    _lim = float("inf")
                if math.isfinite(_lim) and _len > _lim:
                    _len = max(0.0, _lim)
                return (float(ax) + _ux * _len, float(ay) + _uy * _len)
            return pt
        except Exception:
            return None

    def _escape_2d(self, recovery, t: float) -> Dict[str, Any]:
        """2D 的脱困: 把 Recovery.escape 那个"方向 + 距离"变成落点/按键。

        为什么不能直接拿 recovery.keys 去按: 2D 的执行机构是"指针落在哪"。按前进
        键在 2D 里等于"朝角色**当前面朝**的方向走" —— 而"卡住"十有八九就是面朝着
        墙。所以方向必须由引擎按当前朝向 (没有就用路线切线) 重新算出来。
        两条都没有时退回按键 (与 3D 逐字节一样), 而不是瞎点一个位置。
        """
        out: Dict[str, Any] = {"keys": {}, "pointer_map": None, "lmb": False,
                               "driving": False}
        esc = getattr(recovery, "escape", None)
        if esc is None or self.pos_map is None:
            out["keys"] = {k: bool(v) for k, v in (recovery.keys or {}).items()}
            return out
        mode, sign = esc
        tangent = None
        try:
            if self.route and len(self.route) >= 2:
                tangent = tangent_at_arclen(self.route, self.follower.s)
        except Exception:
            tangent = None
        # ══ **兜底方向: 2D 的脱困必须永远给得出一个方向** ═══════════════════
        # escape_aim 在"朝向与切线都没有"时返回 None, 而调用方会退回**按键** ——
        # 可 2D 游戏 (点击移动那一类) 根本不认 WASD: 现场就是"角色卡住了, 鼠标
        # 一动不动", 卡死在那里。
        #
        # 而这两个都没有是很常见的: 朝向来自**图标通道** (图标偶尔认不出来),
        # 切线要求路线至少两个点。所以这里再兜一层 —— 拿"角色 -> 前视点"这个
        # 方向。它只要在沿路线走就一定存在, 而且正是"本来想去的方向"。
        if tangent is None:
            try:
                _la = getattr(self.follower, "lookahead", None)
                if _la is not None and self.pos_map is not None:
                    _bx = float(_la[0]) - float(self.pos_map[0])
                    _by = float(_la[1]) - float(self.pos_map[1])
                    if math.hypot(_bx, _by) > 1e-6:
                        tangent = bearing_of(_bx, _by)
            except Exception:
                pass
        d = max(4.0, _f(self.st, "escape_2d_px", 40.0))
        # ══ **脱困方向: 切线优先, 朝向只在它新鲜时才用** ═════════════════════
        # escape_aim / seek_aim 都是"有朝向就优先用朝向"。在 2D 里这是**错的**:
        #   * 2D 的朝向来自图标通道, 而它是可选的、还可能停在几秒前的读数上
        #     (图标这一拍没抓到就不会更新) —— 拿一个陈旧的朝向去脱困, 角色会被
        #     甩向一个与路线无关的方向, 反复脱困 = 反复往路线外走;
        #   * 路线切线是**这一拍现算的**, 而且它正是"本来想去的方向"。
        # 所以只有"图标这一拍确实新鲜"时才把朝向交给脱困。
        _hd = None
        try:
            _fresh_s = max(0.05, _f(self.st, "escape_heading_fresh_s", 0.30))
            if self.heading is not None and self.icon is not None \
                    and float(self.icon.lost_seconds(t)) <= _fresh_s:
                _hd = self.heading
        except Exception:
            _hd = None
        if str(mode) == "seek":
            aim = p2d.seek_aim(self.pos_map, _hd, tangent, 0.6 * d)
        else:
            aim = p2d.escape_aim(self.pos_map, _hd, tangent,
                                 str(mode), int(sign), d)
        if aim is None:
            out["keys"] = {k: bool(v) for k, v in (recovery.keys or {}).items()}
            return out
        steer = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                    or p2d.STEER_CLICK)
        if steer == p2d.STEER_KEYS8:
            h = p2d.bearing_of(aim[0] - self.pos_map[0], aim[1] - self.pos_map[1])
            out["keys"] = self.follower.keys8.step(h)
            out["driving"] = True
            return out
        out["pointer_map"] = aim
        if steer == p2d.STEER_HOLD:
            out["lmb"] = True                 # 按住不放: 一直朝落点走
        elif steer == p2d.STEER_CLICK:
            # 脱困是"挪一小段", 不是"一直点": 按最小间隔重新点, 每次按住
            # click_hold_s —— 与正常引导用同一条纪律, 免得把游戏自己的寻路
            # 点得一顿一顿。
            gap = max(0.20, _f(self.st, "click_min_gap_s", 0.20))
            if (float(t) - self._esc_last_t) >= gap:
                self._esc_last_t = float(t)
                self._esc_until = float(t) + max(
                    0.02, _f(self.st, "click_hold_s", 0.06))
            out["lmb"] = float(t) < self._esc_until
        out["driving"] = True
        return out

    # ------------------------------------------------------------------
    def _stop_click_2d(self, t: float) -> None:
        """**收车时踩一脚刹车**: 把角色的目标点改到它自己脚下。

        点击移动里"我们松手"**不等于**"它停下" —— 角色会一直走到最后一次点击的
        落点为止。不做这一步, 现场就是: 日志写着"已到达", 角色却继续往前走出
        屏幕 —— 而且它偏偏是在"已经判定到达"之后才走掉的, 看起来像灵异事件。
        点一下角色自己站着的位置 (= 画面锚点), 游戏就把它的目标点改到脚下, 当场
        停住。这也是所有点击移动类自动化都在用的一招。
        """
        if not self._mode2d() or self.view is None:
            return
        if not _b(self.st, "click_stop_on_finish", True):
            return
        steer = str((self.st or {}).get("steer_2d", p2d.STEER_CLICK)
                    or p2d.STEER_CLICK)
        if steer not in (p2d.STEER_CLICK, p2d.STEER_HOLD):
            return
        try:
            self._stop_ptr = tuple(self.view.anchor_center())
        except Exception:
            self._stop_ptr = None
        self._stop_lmb_until = float(t) + max(
            0.02, _f(self.st, "click_hold_s", 0.06))

    def _stop_state(self, t: float):
        """这一拍要不要继续按着"刹车"那一下 (按满 click_hold_s 再松)。"""
        if self._stop_ptr is None:
            return None, False
        if float(t) < self._stop_lmb_until:
            return self._stop_ptr, True
        return None, False

    def _apply(self, keys: Dict[str, bool], mouse, t: float,
               pointer=None, lmb: bool = False):
        try:
            self.sink.apply(dict(keys or {}), tuple(mouse or (0, 0)),
                            pointer=pointer, lmb=bool(lmb))
        except TypeError:
            # 老 sink 只认两个参数 (第三方实现) —— 退回按键通道, 至少不炸。
            try:
                self.sink.apply(dict(keys or {}), tuple(mouse or (0, 0)))
            except Exception as exc:
                self.log("注入失败: %r" % (exc,))
        except Exception as exc:
            self.log("注入失败: %r" % (exc,))
        self.pressed = dict(keys or {})
        self.pointer = pointer
        self.lmb = bool(lmb)

    # ------------------------------------------------------------------
    def _maybe_replan_on_deviation(self, t: float, dt: float):
        if str(self.st.get("replan_mode", "once")) != "deviation":
            # 只规划一次是**默认**: 偏离就改路线会让"定位抖一下"直接变成
            # "路线换一条", 现场看到的就是"它一直在重新规划"。
            return
        if self.follower.foot is None or self.pos_map is None:
            return
        dev = math.hypot(self.pos_map[0] - self.follower.foot[0],
                         self.pos_map[1] - self.follower.foot[1])
        lim = _f(self.st, "deviate_replan_px", 34.0)
        if dev <= lim:
            self._dev_t = 0.0
            return
        self._dev_t += dt
        if self._dev_t < _f(self.st, "deviate_replan_s", 0.60):
            return
        if (t - self._last_replan_t) < _f(self.st, "replan_cooldown_s", 1.20):
            return
        self._dev_t = 0.0
        self._last_replan_t = t
        if self._plan(keep_progress=True):
            self.replans += 1
            self.log("偏离路线 %.0fpx, 已重规划 (%d)" % (dev, self.replans))

    def _replan_with_halo(self, halo, t: float):
        if str(self.st.get("replan_mode", "once")) == "once":
            # 只规划一次: 卡住时仍然做后退/转向/侧移, 但**不改路线**。
            self.log("脱困: 按只规划一次的策略, 不改路线, 只做脱困动作")
            return
        if self.planner is None or self.pos_map is None:
            return
        if halo:
            try:
                self.planner.add_halo(halo[0], halo[1],
                                      _f(self.st, "halo_radius_px", 42.0),
                                      _f(self.st, "halo_ttl_s", 25.0), t)
            except Exception:
                pass
        if (t - self._last_replan_t) < 0.4:
            return
        self._last_replan_t = t
        if self._plan(keep_progress=False):
            self.replans += 1
            self.log("脱困重规划 (%d), 已绕开卡死点" % self.replans)
        else:
            self.log("脱困重规划失败: 起终点之间已无可行路线")

    # ------------------------------------------------------------------
    def stop(self):
        self.state = STATE_STOPPED
        # **顺序不能反**: 2D 里"抬键"对角色没有任何作用 (它压根不是靠按住走的),
        # 必须先点一下脚下把它的目标点改掉, 再抬键。点这一下要**按满**
        # click_hold_s —— 很多游戏读不到同一拍里按下又抬起的点击, 所以这里是
        # 阻塞的几十毫秒。停机路径上一次性的代价, 换的是"回放结束后角色还在跑"。
        try:
            self._stop_click_2d(self.clock())
            if self._stop_ptr is not None:
                self.sink.apply({}, (0, 0), pointer=self._stop_ptr, lmb=True)
                time.sleep(max(0.02, min(0.2, _f(self.st, "click_hold_s", 0.06))))
                self.sink.apply({}, (0, 0), pointer=self._stop_ptr, lmb=False)
        except Exception:
            pass
        self._stop_ptr = None
        try:
            self.sink.release_all()
        except Exception:
            pass
        self.pressed = {}

    # ------------------------------------------------------------------
    def telemetry(self, t: Optional[float] = None, dt: float = 0.0) -> Dict[str, Any]:
        t = self.clock() if t is None else t
        prog = 0.0
        if self.follower.total > 1e-6:
            prog = clamp(self.follower.s / self.follower.total, 0.0, 1.0)
        # 「剩余 N px」是**弧长**余量, 「离目标直线 N px」才是"人离终点还有多远"。
        # 界面两条都写出来, 才能一眼分清是"判定过早"、"定位偏了"还是"目标点本身
        # 就标在那儿" —— 只给弧长余量时, 用户看到"剩余 5px"却觉得"还差好几米",
        # 会把这两个数当成同一个。(这里现算: 到达后定位还在更新, 用最新位置。)
        dg = None
        try:
            if self.pos_map is not None and self.goal_map is not None:
                dg = math.hypot(float(self.goal_map[0]) - float(self.pos_map[0]),
                                float(self.goal_map[1]) - float(self.pos_map[1]))
        except Exception:
            dg = None
        if dg is None:
            dg = self.follower.last_dg
        return {
            "state": self.state,
            "t": t,
            "elapsed": (t - self.t0) if self.t0 else 0.0,
            "dt": dt,
            "frame": self.frame_n,
            "pos": self.pos_map,
            # 位置来源: icon=图标实测 / icon_hold=沿用上拍偏移 / center=退回框心。
            # 配上"连续没抓到几拍"和"偏移变化", 现场一眼就能分清是匹配不准还是
            # 那一项偏移不可信 —— 这两件事的表现完全一样 (位置跑到别处), 改法却不同。
            "pos_src": str(self.pos_src),
            "icon_miss": int(getattr(self, "_icon_miss", 0)),
            "pos_off": tuple(self.pos_off) if self.pos_off else (0.0, 0.0),
            "pos_off_delta": float(getattr(self, "_pos_off_delta", 0.0)),
            "heading": self.heading,
            # 这一拍真正喂给转向环的朝向 + 它是哪来的:
            #   icon   = 图标通道实测 (最可信);
            #   motion = 图标给不出朝向, 用**移动方向**顶的 (按前进键时移动方向
            #            就是镜头朝向) —— 界面上要能看见这件事, 否则"3D 不转向"
            #            只能靠猜;
            #   ""     = 两条都没有 -> 这一拍是开环直走。
            "heading_used": getattr(self, "heading_used", None),
            "heading_src": str(getattr(self, "heading_src", "")),
            "speed": self.odo.speed,
            "rate": self.odo.heading_rate,
            "loc": {"mode": (self.loc.mode if self.loc else "idle"),
                    "score": (self.loc.score if self.loc else 0.0),
                    "lost": (self.loc.lost if self.loc else 0),
                    "scale": (self.mf.scale if self.mf else 0.0)},
            "icon": {"ok": bool(self.icon and self.icon.ok),
                     "score": (self.icon.score if self.icon else 0.0),
                     "found": bool(self.icon and self.icon.xy is not None),
                     # 排查用: 被门限否掉多少次 / 颜色否掉多少次 / 丢了多久
                     "rejects": (self.icon.rejects if self.icon else 0),
                     "color_rejects": (self.icon.color_rejects if self.icon else 0),
                     "lost_s": (self.icon.lost_seconds(t)
                                if self.icon is not None else -1.0),
                     # ---- YOLO 通道 (没填模型时全 0/空, 界面上不必显示) ----
                     "yolo_model": (getattr(self.icon, "yolo_model", "")
                                    if self.icon is not None else ""),
                     "yolo_uses": (getattr(self.icon, "yolo_uses", 0)
                                   if self.icon is not None else 0),
                     "yolo_score": (getattr(self.icon, "yolo_last_score", 0.0)
                                    if self.icon is not None else 0.0),
                     "yolo_heading": (getattr(self.icon, "yolo_heading_src", "")
                                      if self.icon is not None else ""),
                     "yolo_note": (getattr(self.icon, "yolo_note", "")
                                   if self.icon is not None else "")},
            "pos_src": self.pos_src,
            "pos_off": tuple(self.pos_off),
            # 这一拍是不是"沿记忆里的路线盲走" (界面上要如实显示, 见面板)
            "coasting": bool(self.coasting),
            # 盲走额度也走完了 -> **已经停住不动**在等定位回来。这是"角色为什么
            # 站着不动而回放还在跑"的唯一解释, 必须能透到界面上 (以前只写进引擎
            # 日志, 而那个日志回调是死的 —— 用户什么都看不到)。
            "lost_parked": bool(getattr(self, "lost_parked", False)),
            "lost_reason": str(self._lost_note or ""),
            "route": self.route,
            "route_id": self.route_id,
            "goal": self.goal_map,
            "s": self.follower.s,
            "total": self.follower.total,
            "remain": self.follower.remaining(),
            "progress": prog,
            "dg": dg,
            "reached": bool(self.follower.arrived),
            "arrive_note": self.follower.arrive_note,
            "lookahead": self.follower.lookahead,
            "foot": self.follower.foot,
            "err_deg": math.degrees(self.follower.heading_err),
            "cross": self.follower.cross_err,
            "keys": dict(self.pressed),
            "sprint": self.sprint.snapshot(),
            "stuck": self.stuck.snapshot(),
            "replans": self.replans,
            "start_shift": self.start_shift,
            "start_fixed": bool(self.start_fixed),
            "route_start": self.route_start,
            "turn_rate_deg_s": math.degrees(self.follower.turn_rate),
            "halos": len(self.planner.halos) if self.planner else 0,
            # ---- 2D 遥测 ----
            # 界面上不显示这些也能跑, 但"2D 到底在点哪儿、为什么点"没有这几个
            # 数就完全看不出来 —— 与 3D 那边把航向误差/前视点摆出来同一个理由。
            "move_mode": ("2d" if self._mode2d() else "3d"),
            "pointer": self.pointer,
            "lmb": bool(self.lmb),
            "steer2d": (self.follower.clicker.snapshot()
                        if self.follower is not None else None),
            "view": (self.view.snapshot() if self.view is not None else None),
            "message": self.fail_reason,
        }


# ══════════════════════════════════════════════════════════════════════════
# 与卡片参数对接的小工具
# ══════════════════════════════════════════════════════════════════════════
