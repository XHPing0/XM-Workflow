"""Navigation localizer. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, Callable, Dict, List, Optional, Tuple, _b, _est_mod, _est_on, _f, _i, core, cv2, math, np,
    ppyr, time,
)
from .odometry import (
    MINI_BP_HI, MINI_BP_LO, MapFrame,
)


class Localizer:
    """把一帧实时小地图对到大地图上 (位置匹配)。

    三种模式, 优先级从高到低:
      track  —— 上一帧位置 + 运动预测的局部窗口搜索。绝大多数帧走这条。
      global —— 连续丢失 locate_lost_frames 帧后, 放弃追踪做全图多尺度搜索
                (core.locate_map_multiscale: 高低通双通道 + 唯一性余量 + 亚像素)。
      teleport —— 与上一帧的位移超过 locate_max_speed_px_s 允许的范围: 判定为
                传送/复活/读图, **不接受这一帧的预测结果**, 下一帧直接全局搜。
    """

    def __init__(self, mf: MapFrame, st: Dict[str, Any],
                 log: Optional[Callable[[str], None]] = None):
        self.mf = mf
        self.st = st
        self.log = log or (lambda _m: None)
        self.map_gray = mf.map_gray
        self.map_bgr = mf.map_bgr
        self.map_bp = None
        try:
            self.map_bp = cv2.GaussianBlur(self.map_gray, (0, 0), 1.2)
        except Exception:
            self.map_bp = self.map_gray
        self.last_map = None        # (x, y) 地图像素
        self.last_live = None
        self.pred_map = None
        self.lost = 0
        self.vel = (0.0, 0.0)       # 地图 px/s, EMA
        self.mode = "idle"          # idle | track | global | teleport | lost
        self.score = 0.0
        self.cand_score = 0.0       # 这一帧最好的候选分 (含被否掉的, 报错用)
        self.margin = 0.0
        self.fix_t = 0.0
        self.global_count = 0
        # 当前认定的"模板该裁多少"(捕捉框比小地图大时不为 0)。记住它, 稳定之后
        # 每帧只试这一个候选, 不必每次都把全部候选跑一遍。
        self.crop_frac = 0.0
        self._good_score = 0.0      # 最近被接受的定位的分数水平
        self.crop_probes = 0        # 试过多少次候选 (排查用)
        # ── 半透明小地图那条通道 (见 MINI_BP_* 的实测) ────────────────────
        # 底图那份带通是**懒建**的: 自备图动辄两三千像素, 整图两次高斯在
        # 构造时就花掉几十毫秒, 而这几十毫秒本来是要用来起步的。
        # 一切按纯旋转走 (老卡片行为不变)。
        # 待确认的"远处新位置" (见 locate_global_confirm): (x, y, score, 帧序号)
        self._pending_fix = None
        self._fix_seq = 0
        self.global_held = 0        # 因为"还没连续确认"而暂时不采信的次数 (排查用)
        self.mini_transparent = self._resolve_transparency(mf, st)
        self.map_bpf = None
        # 金字塔粗搜用的地图金字塔 (**懒建**, 与 map_bpf 同一个理由: 自备图动辄
        # 两三千像素, 构造时整图 pyrDown 几次要几十毫秒, 而那几十毫秒正是起步
        # 要用的)。locate_pyramid_global=0 时它永远是 None, 一点开销都没有。
        self._map_pyr = None
        self._pyr_logged = False
        self.pyr_global_used = 0    # 金字塔那条近路真正用上的次数 (排查用)
        # 记住上次赢的那条通道: 稳定之后每帧只跑它一条 (另一条只在它不过关时
        # 才试) —— 与 crop_frac 同一套"记住上次那一刀"的思路。
        self.match_kind = "bp" if self.mini_transparent else "lp"
        self.kind_probes = 0
        self._icon_masks = {}
        # ④ 多帧确认放宽档用的"最近被否掉的候选" (x, y, score)
        self._rejects = []
        self.relax_used = 0
        # ── 逐帧定位日志 (只用来看问题; 上限 400 条, 不参与任何判定) ────────
        # 为什么要它: 调定位器时"这一拍到底看到了什么"全在脑子里猜 —— 分数、
        # 第二峰的分数、有几个差不多的峰、最终收没收下、走的哪条路 (track/global/
        # teleport)。没有这几个数, 每次改动都只能靠"开游戏跑一圈看像不像"来判断,
        # 而那既慢又不可复现。tools/pf_locate_replay.py 就是把它摊开来看的地方。
        #
        # **上限 400 条**: 回放一局几万拍, 不封顶就是内存泄漏; 400 条够看最近
        # 一轮"为什么丢了/为什么跳了"。
        self.log_rows: List[Dict[str, Any]] = []
        self.log_max = 400
        self.log_dropped = 0        # 因为封顶丢掉了多少条 (如实报出来)
        # 日志时间戳用的零点 (与 log() 的那条时间轴无关, 只为了让人看得懂)
        self._t0 = 0.0

        self._relax_logged = False
        # ── 序贯状态估计 + 自我感知 (est_enable=0 时这里是 None, 一切照旧) ────
        # 旋图那条通道**先不接**: 它自己有一套"转到哪个角度才最对得上"的搜索,
        # 而且窗口必须放大 (转动之后预测位置本身就不可信)。两件事叠在一起, 真机
        # 上出了问题分不清是谁的 —— 见 pf_state_estimator 的已知边界。
        self._trk = None
        self._est_out = None
        self.gated_count = 0
        self._est_logged = False
        self._est_note = False
        if _est_mod is not None and _est_on(st) and not bool((st or {}).get("map_rotates")):
            try:
                self._trk = _est_mod.PerceivedTracker(
                    _est_mod.SequentialEstimator.from_settings(st),
                    _est_mod.SelfPerceptionMonitor())
            except Exception as _e:
                self._trk = None
                self.log("序贯状态估计初始化失败, 用旧行为: %s" % _e)

    def _log_row(self, t: float = 0.0, **kw) -> None:
        """记一条逐帧定位日志。**绝不抛异常、绝不影响判定** —— 它纯粹是观测。

        t 用**调用方给的那条时间轴** (与引擎一致), 不用 time.monotonic():
        离线回放台里时钟是仿真时间, 混进真实时钟会让日志里的先后顺序乱掉。
        """
        try:
            row = dict(kw)
            row["t"] = round(float(t), 3)
            self.log_rows.append(row)
            if len(self.log_rows) > int(self.log_max):
                del self.log_rows[:len(self.log_rows) - int(self.log_max)]
                self.log_dropped += 1
        except Exception:
            pass

    def take_log(self) -> List[Dict[str, Any]]:
        """取走并清空日志 (回放台与遥测都从这里拿, 不重复消费)。"""
        try:
            rows = list(self.log_rows)
            self.log_rows = []
            return rows
        except Exception:
            return []

    def _est_blocked(self, x, y) -> bool:
        """序贯估计的障碍门: 这个地图像素是不是"走不过去/没生成"的地方。

        **默认关** (est_blocked_gate)。理由: mf.block 把"黑带(未生成面积)"也
        算成 1, 而角色贴着地图边缘时是可能踩进去的 —— 那会把正确的定位一起挡
        掉。真机上确认过这张掩膜的语义再打开。
        """
        try:
            v = (self.st or {}).get("est_blocked_gate", False)
        except Exception:
            return False
        if isinstance(v, str):
            if v.strip().lower() in ("0", "false", "no", "off", "关", "否"):
                return False
        elif not v:
            return False
        blk = getattr(self.mf, "block", None)
        if blk is None:
            return False
        try:
            ix, iy = int(x), int(y)
            if ix < 0 or iy < 0 or iy >= blk.shape[0] or ix >= blk.shape[1]:
                return True
            return bool(blk[iy, ix])
        except Exception:
            return False

    def _est_snap(self):
        """这一拍的估计器摘要 (放进 update 的返回值, 供界面/日志看)。

        真机对照看这几个数就够:
          conf  置信度(校准过的): 0.8 大约对应"80% 的帧预测是对的"
          sigma 位置标准差 (地图像素) —— 这就是"我现在有多不确定"
          roi   这一拍实际开的搜索窗半径 —— 直接反映匹配开销
          state track/degraded/coast/lost —— 盲走与重捕获看它
          gated 累计有多少拍"分数过了门、但被物理/统计门挡下"
        """
        o = self._est_out
        if o is None:
            return None
        try:
            return {"state": str(o["state"]), "conf": round(float(o["conf"]), 3),
                    "sigma": round(float(o["pos_sigma"]), 2),
                    "roi": round(float(o["roi_radius"]), 1),
                    "d2": o["d2"], "valid": bool(o["valid"]),
                    "gated": int(self.gated_count)}
        except Exception:
            return None

    # ------------------------------------------------------------------
    @staticmethod
    def _resolve_transparency(mf, st) -> bool:
        """这一局到底按不按"半透明小地图"处理。

        auto (默认): 用 .pfz 里记的录制期勾选 (① 页那个 checkbox, 随捕捉器
                     配置一起存进 capture); 老文件没记过 -> True。
                     默认 True 的理由与录制页那条一样, 代价不对称:
                     把实心当半透明只少一点点清晰度 (0.924 -> 0.911),
                     把半透明当实心则直接掉到门限以下 (0.734 -> 0.396)。
        on / off  : 用户显式指定, 压过 .pfz 里的记录 (换了游戏/改了画质时用)。
        """
        try:
            mode = str((st or {}).get("mini_transparent") or "auto").strip().lower()
        except Exception:
            mode = "auto"
        if mode in ("on", "1", "true", "yes", "是", "开"):
            return True
        if mode in ("off", "0", "false", "no", "否", "关"):
            return False
        v = getattr(mf, "transparent", None)
        return True if v is None else bool(v)

    def _map_for(self, kind: str):
        """某条通道用的底图。带通那份第一次用到时才建。"""
        if kind != "bp":
            return self.map_bp
        if self.map_bpf is None:
            try:
                self.map_bpf = core._bandpass(self.map_gray, MINI_BP_LO,
                                              MINI_BP_HI)
            except Exception:
                self.map_bpf = None
            if self.map_bpf is None:
                self.map_bpf = self.map_bp
        return self.map_bpf

    def _kinds(self):
        """这一帧该试哪几条通道 (记住的那条排在最前, 稳定态只跑一条)。"""
        if not self.mini_transparent or self.map_gray is None:
            return ("lp",)
        first = self.match_kind if self.match_kind in ("lp", "bp") else "bp"
        return (first, "lp" if first == "bp" else "bp")

    def _icon_mask(self, shape):
        """模板中心那枚角色图标的挖洞掩膜 (按尺寸缓存)。"""
        try:
            key = (int(shape[0]), int(shape[1]))
        except Exception:
            return None
        m = self._icon_masks.get(key)
        if m is None:
            try:
                m = core.icon_hole_mask(key)
            except Exception:
                m = None
            self._icon_masks[key] = m
        return m

    # ------------------------------------------------------------------
    def force_global(self):
        """用户/引擎要求下一帧重新全图锁定 (传送、手动复位、反复丢失)。"""
        self.lost = max(self.lost, _i(self.st, "locate_lost_frames", 3))
        self.mode = "lost"
        if self._trk is not None:
            try:
                # 让下一拍按"重新接管"处理: 否则估计器还端着旧航迹, 会把全图搜索
                # 找回来的正确位置当成"跳太远"again 挡掉。
                self._trk.est.mark_lost()
            except Exception:
                pass

    def seed(self, map_xy: Tuple[float, float], heading: Optional[float] = None):
        """给定一个已知起点 (手动指定起点 / 离线自检)。"""
        self.last_map = (float(map_xy[0]), float(map_xy[1]))
        self.pred_map = self.last_map
        self.lost = 0
        self.vel = (0.0, 0.0)
        if self._trk is not None:
            try:
                self._trk.est.initialise(float(map_xy[0]), float(map_xy[1]))
                self._trk.mon.reset()
                self._est_out = None
                self.gated_count = 0
            except Exception:
                self._trk = None
        lv = self.mf.map_to_live(*self.last_map)
        self.last_live = lv

    # ------------------------------------------------------------------
    def update(self, frame_bgr, dt: float, heading: Optional[float] = None):
        """喂一帧。返回 dict(map=(x, y), live=(x, y), score, mode, scale,
        heading_est) 或 None。

        heading 只在 map_rotates 打开时被用到, 且只当作**角度搜索的中心先验**
        (不是结论) —— 小地图随角色旋转时, 朝向必须由"转到哪个角度才对得上地图"
        反解出来, 见 _match_rotating。
        """
        if frame_bgr is None or self.map_gray is None or cv2 is None:
            return None
        try:
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY) \
                if frame_bgr.ndim == 3 else frame_bgr
        except Exception:
            return None
        if gray is None or gray.size < 256:
            return None
        # **先把画面转到地图朝向再匹配** (见 MapFrame.frame_rot)。
        # frame_rot 为 0 时这一段整个跳过 —— 老 .pfz 的行为逐字节不变。
        try:
            _fr = float(getattr(self.mf, "frame_rot", 0.0) or 0.0)
        except Exception:
            _fr = 0.0
        # 把画面转到地图朝向再匹配 (纯旋转)。frame_rot 为 0 时整个跳过 ——
        # 老 .pfz 的行为逐字节不变。
        if abs(_fr) > 1e-6 and cv2 is not None:
            try:
                gray = core.rotate_frame(gray, _fr)
            except Exception:
                pass

        # ── 序贯状态估计: 先预测, 再决定这一拍开多大的窗 ──────────────────
        # **顺序要紧**: 窗口中心是"估计器预测的位置"而不是"上一拍的位置", 窗口
        # 半径是"位置协方差算出来的"而不是一个固定系数 —— 这两条就是它同时买到
        # 精度和速度的地方 (见 pf_state_estimator 的模块 docstring)。
        _rad = None
        if self._trk is not None:
            try:
                _rad = float(self._trk.begin(dt))
                if not _f(self.st, "est_roi", 0.0) > 0.0:
                    _rad = None          # 预测/门控/融合照做, 窗口仍按老规矩
                self.pred_map = (float(self._trk.est.x[0]),
                                 float(self._trk.est.x[1]))
                if not self._est_logged:
                    self._est_logged = True
                    self.log("序贯状态估计已启用 (est_enable=1): 搜索窗按位置方差"
                             "自适应, 观测过物理门+统计门后按不确定性加权融合。"
                             "要对照旧行为请把 est_enable 设为 0。")
            except Exception as _e:
                self._trk = None
                _rad = None
                self.log("序贯状态估计运行中出错, 已退回旧行为: %s" % _e)

        head_est = None
        if _b(self.st, "map_rotates"):
            hit, head_est = self._match_rotating(gray, dt, heading)
        else:
            hit = None
            if self.last_map is not None and \
                    self.lost < _i(self.st, "locate_lost_frames", 3):
                hit = self._locate_best_crop(gray, dt, radius=_rad)
                if hit is not None:
                    hit["mode"] = "track"
            if hit is None:
                hit = self._global_best_crop(gray)
                if hit is not None:
                    hit["mode"] = "global"
                    self.global_count += 1
        # 分数门 (与朝向通道同一套思路): 明显低于最近被接受的水平 = 这一拍没认准。
        # 少了它, 一次 0.58 的全局误配就会把一个 0.80 的稳定跟踪顶掉 —— 现场就是
        # "位置突然跳到地图另一头, 然后一路重规划"。
        # 记下这一帧最好的候选分 (即使被否掉): 报错时要把"认到了多少分"说出来,
        # 否则用户只看到"没定位到", 不知道该动捕捉框还是该动「最小匹配分」。
        weak = False
        if hit is not None:
            self.cand_score = float(hit.get("score", 0.0))
        if hit is not None and not self._accept_score(hit):
            # ④ 多帧确认的放宽档: 只在"这一拍和前几拍被否掉的候选落在同一处"
            # 时才敢收 (半透明小地图的分数天然偏低, 一直卡在「分数不够」上会让
            # 整个回放停在起点)。见 _accept_weak。
            if self._accept_weak(hit):
                weak = True
                self.relax_used += 1
            else:
                self._note_reject(hit)
                hit = None
        if hit is None:
            self.lost += 1
            self.mode = "lost"
            self.score = 0.0
            self._log_row(time.monotonic() - float(self.fix_t or 0.0),
                          ok=False, mode="lost", score=0.0,
                          margin=0.0, cand=round(float(self.cand_score), 4),
                          lost_before=int(self.lost))
            if self._trk is not None:
                # 没有观测**也要喂进去**: 估计器靠它记"连丢了几拍"、膨胀 P、
                # 让下一拍的搜索窗自己长大 (比下面那行 0.5**lost 的外推讲道理)。
                try:
                    self._trk.finish(None, self._est_blocked)
                    self.pred_map = (float(self._trk.est.x[0]),
                                     float(self._trk.est.x[1]))
                    self._est_out = None
                    return None
                except Exception:
                    self._trk = None
            # 追踪丢失时用运动预测外推, 但**只用于显示与短时控制**, 且很快衰减。
            if self.pred_map is not None:
                k = 0.5 ** min(4, self.lost)
                self.pred_map = (self.pred_map[0] + self.vel[0] * dt * k,
                                 self.pred_map[1] + self.vel[1] * dt * k)
            return None

        mx, my = float(hit["x"]), float(hit["y"])
        lost_kept = int(self.lost)
        # ── 全局重锁的**多帧确认** ──────────────────────────────────────────
        # 现场症状: "位置本来是对的, 突然一帧找不到就跳到毫不相干的位置"。
        # 成因: 全图搜索的接受门很低 (locate_global_min_score 0.34), 一帧误配就能
        # 拿到 0.36; 而两道老防线都挡不住它 ——
        #   * 分数门是"低于最近被接受的水平才否", 刚丢帧时那个水平还在, 能挡一部分,
        #     但全图搜索报的是"最好的那一处", 假峰常常也不低;
        #   * 传送门限只挡"一次跳太远", 挡不住两处相似位置轮流赢、位置一点点漂。
        # 这里加一道**时间**上的门: 远处的新位置要连续 locate_global_confirm 帧都
        # 指向同一处才采信。一帧的假峰活不下来; 真传送/复活只多等一帧, 期间位置
        # 停在原处盲走 —— 那比乱跳好得多。
        try:
            _conf_need = max(1, _i(self.st, "locate_global_confirm", 2))
        except Exception:
            _conf_need = 2
        if _conf_need > 1 and self.last_map is not None and dt > 1e-3:
            _far = math.hypot(mx - self.last_map[0], my - self.last_map[1])
            # **"一步能走多远"用物理量算, 不用地图尺寸的比例**。
            # 踩过的坑: 早先用 locate_search_scale × 地图尺寸 × 0.25, 在 1400 图素
            # 的大地图上等于放行 192 图素/帧 —— 现场那个 158 图素的跳变正好从缝里
            # 过去 (上一帧 B(50,60) -> 下一帧 C(108,206))。地图越大这个缝越宽, 完全
            # 说不通。改成: 最大速度 × 时间 + 视场半径的余量。
            try:
                _vmax = float(_f(self.st, "locate_max_speed_px_s", 900.0))
            except Exception:
                _vmax = 900.0
            _fov = 0.0
            try:
                _fov = 0.5 * float(math.hypot(self.mf.map_w, self.mf.map_h))
            except Exception:
                _fov = 0.0
            _near_allow = _vmax * float(dt) * 1.5 + 12.0 + 0.10 * _fov
            if _far > _near_allow:
                _tol = max(4.0, _f(self.st, "locate_global_agree_px", 40.0))
                _sc_now = float(hit.get("score", 0.0))
                _pend = self._pending_fix
                # **累计连续帧数**, 不是"上一帧也是远处候选就算数"。
                # 踩过的坑: 早先只比较"上一帧", 于是无论 locate_global_confirm 设
                # 多大, 实际永远只要 2 帧就采信 —— 那个设置形同虚设 (被
                # tools/pf_relock_check.py 的 need=3 那一条抓出来)。
                _cnt = 0
                if _pend is not None:
                    _px, _py, _psc, _pc = (float(_pend[0]), float(_pend[1]),
                                           float(_pend[2]), int(_pend[3]))
                    if (math.hypot(mx - _px, my - _py) <= _tol
                            and _sc_now >= _psc - 0.08):
                        _cnt = _pc
                _cnt += 1
                if _cnt >= _conf_need:
                    # 连续这么多帧都指向同一处 -> 采信
                    self._pending_fix = None
                else:
                    # 还不够 -> 只记下 (帧数一起记), 这一拍不采信
                    self._pending_fix = (mx, my, _sc_now, _cnt, self._fix_seq)
                    self.global_held += 1
                    self.lost += 1
                    self.mode = "lost"
                    self.score = 0.0
                    self._log_row(time.monotonic() - float(self.fix_t or 0.0),
                                  ok=False, mode="held", score=_sc_now,
                                  margin=0.0, cand=round(float(_sc_now), 4),
                                  lost_before=int(self.lost))
                    if not getattr(self, "_held_logged", False):
                        self._held_logged = True
                        self.log("全图搜索指向一处**离得很远**的位置 (%.0f 图素), "
                                 "正在确认 (%d/%d 帧) —— 确认前位置停在原处, "
                                 "不会乱跳。" % (_far, _cnt, _conf_need))
                    if self._trk is not None:
                        try:
                            self._trk.finish(None, self._est_blocked)
                            self.pred_map = (float(self._trk.est.x[0]),
                                             float(self._trk.est.x[1]))
                            self._est_out = None
                        except Exception:
                            self._trk = None
                    return None
        self._fix_seq += 1
        self._pending_fix = None      # 位置被采信 -> 待确认状态清掉
        # 传送门限: 位移超过"最大速度 × 时间"若干倍, 这一帧不接受 (下一帧全局重锁)。
        if self.last_map is not None and dt > 1e-3:
            jump = math.hypot(mx - self.last_map[0], my - self.last_map[1])
            allow = _f(self.st, "locate_max_speed_px_s", 900.0) * dt * 3.0 + 8.0
            if jump > allow:
                if self._trk is not None:
                    try:
                        # global=True: 先验作废, 在这个观测上重新起一条航迹
                        # (保留 35% 速度)。传送/复活/读图走的正是这条路。
                        self._trk.finish({"x": mx, "y": my,
                                          "score": float(hit.get("score", 0.0)),
                                          "margin": float(hit.get("margin", 0.0)),
                                          "global": True}, self._est_blocked)
                        self.pred_map = (float(self._trk.est.x[0]),
                                         float(self._trk.est.x[1]))
                        self._est_out = None
                    except Exception:
                        self._trk = None
                self.mode = "teleport"
                self.last_map = (mx, my)
                self.last_live = self.mf.map_to_live(mx, my)
                self.vel = (0.0, 0.0)
                self.lost = 0
                self._rejects = []
                self.score = float(hit.get("score", 0.0))
                self.fix_t = time.monotonic()
                return {"map": (mx, my), "live": self.last_live,
                        "score": self.score, "mode": "teleport", "weak": weak,
                        "margin": float(hit.get("margin", 0.0)),
                        "scale": float(hit.get("scale", self.mf.scale)),
                        "center_off": tuple(hit.get("center_off") or (0.0, 0.0)),
                        "heading_est": head_est, "teleport": True,
                        "est": self._est_snap()}

        # ── 观测过门 + 融合 ────────────────────────────────────────────────
        # 老的分数门已经在上面把过关了 (它编码的是"这张图正常能拿多少分"这类
        # 现场知识, 不能丢); 这里再加两道**几何/统计**的门, 以及"两边都不可靠时
        # 按不确定性加权"。被挡下来的那一拍绝不拿来当位置 —— 这正是
        # 「获取角色当前位置」返回一个假坐标的那条路。
        if self._trk is not None:
            _o = None
            try:
                _o = self._trk.finish({
                    "x": mx, "y": my,
                    "score": float(hit.get("score", 0.0)),
                    "margin": float(hit.get("margin", 0.0)),
                    "global": bool(hit.get("mode") == "global"),
                }, self._est_blocked)
            except Exception as _e:
                self._trk = None
                self.log("序贯状态估计运行中出错, 已退回旧行为: %s" % _e)
            if _o is not None:
                if not _o["fresh"]:
                    # **被门挡下 != 跟丢**。跟丢是"我不知道自己在哪", 该退全局搜索;
                    # 被门挡下是"我端着先验、只是不信这一拍" —— 拿它去涨 lost, 会
                    # 把本地跟踪一脚踢进全局搜索, 而全局搜索在"捕捉框画大了"那种
                    # 现场本来就不可靠 (合成回归里「大框」两条断言就是这么挂的:
                    # 本地明明还有先验, 却被推到全局, 捞回一个错位置)。
                    # 所以这里**不动 lost**: 本地继续打, 由估计器自己决定什么时候
                    # 真的算丢 (state=lost -> need_global) 才升级。
                    self.gated_count += 1
                    if _o["need_global"]:
                        self.lost += 1
                    self.mode = "lost" if _o["need_global"] else self.mode
                    self.score = float(hit.get("score", 0.0))
                    self.pred_map = (float(_o["x"]), float(_o["y"]))
                    self._est_out = None
                    if not self._est_note:
                        self._est_note = True
                        self.log("⚠ 有定位候选被序贯估计的门挡下 (%s, 偏离预测 "
                                 "%.0fpx): 这一拍是误配时属于正常; 若持续出现且"
                                 "位置确实对不上, 请把 est_enable 设为 0 对照一次。"
                                 % (_o["reason"],
                                    float(_o["event"].get("d_phys") or 0.0)))
                    return None
                mx, my = float(_o["x"]), float(_o["y"])
                self._est_out = _o

        if self.last_map is not None and dt > 1e-3:
            vx = (mx - self.last_map[0]) / dt
            vy = (my - self.last_map[1]) / dt
            a = 0.4
            self.vel = (self.vel[0] + (vx - self.vel[0]) * a,
                        self.vel[1] + (vy - self.vel[1]) * a)
        self.last_map = (mx, my)
        self.last_live = self.mf.map_to_live(mx, my)
        self.pred_map = (mx + self.vel[0] * dt, my + self.vel[1] * dt)
        self.lost = 0
        # 日志里要记"这一拍之前连丢了几拍" —— 所以趁 lost 还没被清零先留一份副本。
        lost_before = int(lost_kept)
        self._rejects = []
        self.mode = str(hit.get("mode") or "track")
        self.score = float(hit.get("score", 0.0))
        self.margin = float(hit.get("margin", 0.0))
        self.fix_t = time.monotonic()
        _uniq = {}
        try:
            for _k in ("uniq_n", "uniq_n_far", "uniq_n80", "cand_n", "ambiguous"):
                if _k in hit:
                    _uniq[_k] = hit[_k]
        except Exception:
            _uniq = {}
        # ⚠ update() 的签名是 (frame_bgr, dt, heading) —— **没有 t**。日志的时间轴
        # 用"距上次成功定位的秒数" (fix_t): 它至少单调, 且不依赖真实时钟 ——
        # 离线回放台里混进真实时钟会让日志的先后顺序乱掉。
        self._log_row(time.monotonic() - float(self.fix_t or 0.0),
                      ok=True, mode=self.mode, x=round(mx, 2), y=round(my, 2),
                      score=round(self.score, 4),
                      margin=round(self.margin, 4),
                      cand=round(float(self.cand_score), 4),
                      weak=bool(weak), lost_before=int(lost_before),
                      pyr=int(getattr(self, "pyr_global_used", 0)), **_uniq)
        sc0 = self.score
        self._good_score = (sc0 if self._good_score <= 1e-6
                            else self._good_score + (sc0 - self._good_score) * 0.20)
        # 全局匹配给出明显不同的比例 -> 标定本身可能不准, 如实报出来。
        scale = float(hit.get("scale", self.mf.scale) or self.mf.scale)
        # **量出来的比例和存下来的标定差得多 -> 必须说出来** (只说一次, 免得刷屏):
        # 位置本身按匹配走 (准的), 但"实时像素 -> 地图像素"的设定 (收尾半径、
        # 贴墙余量这些) 仍按标定换算 —— 差得越多, 那些数就越离谱。现场表现是
        # "起点/落点和真实位置对不上", 而地图上看不出是谁错了。
        try:
            _diff = abs(math.log(max(1e-6, scale) / max(1e-6, float(self.mf.scale))))
            if scale > 0.03 and _diff > 0.08:
                if not getattr(self, "_scale_warned", False):
                    self._scale_warned = True
                    self.log("⚠ 匹配量出的比例 %.3f 与地图标定 %.3f 不一致: "
                             "位置按匹配走 (准), 但收尾半径等设定仍按标定换算 —— "
                             "请到「③ 地图编辑」重新对齐 (或用「自动对齐」)"
                             % (scale, float(self.mf.scale)))
            else:
                self._scale_warned = False
        except Exception:
            pass
        if _b(self.st, "adopt_scale") and scale > 0.03:
            try:
                if abs(math.log(scale / self.mf.scale)) > 0.08:
                    self.mf.align["scale"] = scale
                    self.mf.scale = scale
                    self.log("按匹配结果修正比例 -> %.3f" % scale)
            except Exception:
                pass
        return {"map": (mx, my), "live": self.last_live, "score": self.score,
                "mode": self.mode, "weak": weak,
                "margin": self.margin, "scale": scale,
                # center_off 必须一路带出去: "角色在帧内哪儿"要用它把"模板中心"
                # 换算成"帧中心", 中途丢了角色位置就整体偏掉裁剪掉的那半圈。
                "center_off": tuple(hit.get("center_off") or (0.0, 0.0)),
                "heading_est": head_est, "teleport": False,
                "est": self._est_snap()}

    # ------------------------------------------------------------------
    @staticmethod
    def trim_dead_border(gray, max_frac: float = 0.30):
        """裁掉四周"没有内容"的边, 返回 (裁剪图, x0, y0)。

        捕捉框是用户手画的: 比小地图大一圈、压到 HUD 背景、或者地图走到边界出现
        一片虚空, 都是常态。这些像素与地图上任何位置都对不上 —— 留在模板里不只是
        把分数压低, 还会把相关峰**整体拽偏** (多出来的那一条会去找地图上另一处
        相似的结构), 现场表现就是"角色明明看得见, 定位却甩出去几十像素"。

        判据要两个一起用, 缺一个都会误判:
          * **比整张帧平得多** (标准差远小于全帧) —— 只有"平"这一条不够: 一堵
            素色墙也很平, 但那是有内容的;
          * **灰度与全帧中位数明显不同** —— 虚空的底色/黑边天然与地图内容分得开,
            而有内容的素色区域通常就在整体色调附近。
        再加上两侧上限 30%、剩至少 24px, 最坏情况也只是模板小一圈 (位置仍然由
        center_off 补偿, 不会偏)。
        """
        try:
            h, w = gray.shape[:2]
            if h < 32 or w < 32:
                return gray, 0, 0
            gstd = float(gray.std())
            gmed = float(np.median(gray))
            thr = max(2.5, 0.30 * gstd)

            def dead(line):
                return (float(line.std()) <= thr
                        and abs(float(line.mean()) - gmed) >= 10.0)

            mx = int(w * max_frac)
            my = int(h * max_frac)
            x0, y0, x1, y1 = 0, 0, w, h
            while x0 < mx and dead(gray[:, x0]):
                x0 += 1
            while (w - x1) < mx and dead(gray[:, x1 - 1]):
                x1 -= 1
            while y0 < my and dead(gray[y0, :]):
                y0 += 1
            while (h - y1) < my and dead(gray[y1 - 1, :]):
                y1 -= 1
            if (x1 - x0) < 24 or (y1 - y0) < 24:
                return gray, 0, 0
            if x0 == 0 and y0 == 0 and x1 == w and y1 == h:
                return gray, 0, 0
            return gray[y0:y1, x0:x1], x0, y0
        except Exception:
            return gray, 0, 0

    # 「模板该取多大」的候选: 每边裁掉的比例。
    # 现场最要命的一种输入是**捕捉框比小地图大一圈** —— 多出来的那一圈是实时 3D
    # 画面 (草地在动、水在流), 它和地图上任何位置都对不上, 于是局部跟踪必然过不了
    # 阈值, 每帧都退化成全局搜索: 位置在图上乱跳、分数只有 0.5 上下, 而且每次都慢
    # 一个数量级。实测 (真机《剑灵》): 精确框住小地图 -> 0.808 纹丝不动; 四周各多
    # 25px -> 掉到 0.58 且每帧全图重搜。把那一圈裁掉, 分数立刻回到 0.8。
    # 候选从"不裁"排到"只留中心"; 分数接近时**优先选裁得少的** —— 裁得越多模板
    # 越小, 越容易碰巧得高分。
    CROP_STEPS = (0.0, 0.06, 0.10, 0.14, 0.19, 0.25, 0.32)

    def _template(self, gray, scale_mul: float = 1.0, frac: float = 0.0,
                  kind: str = "lp"):
        """实时帧 -> 地图尺度的模板 (frac = 每边再裁掉的比例, kind = 匹配通道)。

        返回 (模板, (tw, th), (cox, coy)):
          * 自备图的 1 个图素对应 scale 个实时像素, 所以模板必须**除以 scale**
            才能与地图同尺度。早期只往"放大自备图"一个方向找, 于是最常见的
            "地图比小地图更缩略"永远匹配不上 —— 不报错, 只给一个 0.0x 的分数。
          * (cox, coy) 是模板中心相对**帧中心**的偏移 (实时像素)。裁剪之后两者
            不再重合, 而"角色在帧内哪儿"要靠这个差值算 —— 漏掉它, 角色位置就
            整体偏掉裁剪掉的那半圈, 从地图上完全看不出来。
        """
        crop, dx, dy = self.trim_dead_border(gray)
        if crop is None:
            crop, dx, dy = gray, 0, 0
        # 再按候选比例对称裁一圈 (捕捉框画大了时, 这一刀就是"能不能定位到"的分水岭)。
        sx = int(round(crop.shape[1] * max(0.0, float(frac))))
        sy = int(round(crop.shape[0] * max(0.0, float(frac))))
        if sx > 0 or sy > 0:
            sub = crop[sy:crop.shape[0] - sy, sx:crop.shape[1] - sx]
            if sub is None or sub.shape[0] < 24 or sub.shape[1] < 24:
                return None, None, (0.0, 0.0)
            crop = sub
        fh, fw = crop.shape[:2]
        # scale_mul: 旋转粗扫在降采样一半的帧上做, 它的"1 图素"只有半个实时像素,
        # 模板尺度必须跟着改, 否则模板与地图不同尺度 —— 表现是"所有角度都低分"。
        s = max(1e-6, float(self.mf.scale) * max(0.05, float(scale_mul)))
        tw = int(round(fw / s))
        th = int(round(fh / s))
        if tw < 12 or th < 12:
            return None, None, (0.0, 0.0)
        try:
            interp = cv2.INTER_AREA if s > 1.0 else cv2.INTER_CUBIC
            tpl = cv2.resize(crop, (tw, th), interpolation=interp)
            if kind == "bp":
                # 半透明通道: **两侧同一条带通、同一套 σ**。只有滤波器完全一样,
                # 分数才是"两幅图共有的结构", 而不是"谁比谁更糊"。
                # σ 是**地图像素** (模板已经缩到地图尺度了) —— 老实现那个
                # 1.2/s 是"实时像素"尺度的模糊, s≠1 时两侧根本不在一个尺度上。
                _bp = core._bandpass(tpl, MINI_BP_LO, MINI_BP_HI)
                tpl = np.ascontiguousarray(
                    (_bp if _bp is not None else tpl).astype(np.float32))
            else:
                tpl = cv2.GaussianBlur(tpl, (0, 0), max(0.8, 1.2 / max(1.0, s)))
            cox = (dx + sx + fw / 2.0) - gray.shape[1] / 2.0
            coy = (dy + sy + fh / 2.0) - gray.shape[0] / 2.0
            return tpl, (tw, th), (float(cox), float(coy))
        except Exception:
            return None, None, (0.0, 0.0)

    def _match_local(self, gray, dt: float, radius_scale: float = 1.0,
                     scale_mul: float = 1.0, frac: float = 0.0,
                     min_score: float = None, kind: str = None,
                     radius_override: float = None):
        """在**预测位置附近**的窗口里做一次模板匹配。

        gray 是"已经处理成北朝上、且与地图同尺度待匹配"的那张图; 旋转小地图那
        条路径会先把画面转到候选角度再调进来。窗口半径带 radius_scale: 画面刚转
        过的时候预测位置本身就不准, 窗口必须放大 (否则真位置落在窗外, 于是
        "转到哪个角度都对不上")。
        """
        kind = str(kind or self.match_kind or "lp")
        self.kind_probes += 1
        tpl, (tw, th), (cox, coy) = self._template(gray, scale_mul, frac, kind)
        if tpl is None:
            return None
        cx, cy = self.pred_map if self.pred_map else self.last_map
        if radius_override is not None:
            # 序贯状态估计给的是**绝对半径** (= k × 位置标准差)。自信时它比下面
            # 那个"0.55 × 模板边长"小得多 —— matchTemplate 的开销正比于窗口面积,
            # 窗口小一半就是少一半像素; 而且窗口越小越不容易把"另一块长得像的
            # 地方"框进来。不确定时协方差自己长大, 窗口跟着放大。
            # 老的那个 radius_scale 被 max(1.0, ...) 焊死在"只能放大"上, 所以
            # 走它永远省不下来 —— 这就是为什么要单独一个参数。
            rad = max(8.0, float(radius_override))
        else:
            rad = max(24.0, _f(self.st, "locate_search_scale", 0.55)
                      * float(min(tw, th))) * max(1.0, float(radius_scale))
        x0 = int(max(0, math.floor(cx - tw / 2.0 - rad)))
        y0 = int(max(0, math.floor(cy - th / 2.0 - rad)))
        x1 = int(min(self.mf.map_w, math.ceil(cx + tw / 2.0 + rad)))
        y1 = int(min(self.mf.map_h, math.ceil(cy + th / 2.0 + rad)))
        if x1 - x0 < tw + 2 or y1 - y0 < th + 2:
            return None
        win = self._map_for(kind)[y0:y1, x0:x1]
        if kind == "bp":
            # 带通那条通道两侧都是 float32 —— 混着 uint8 交给 matchTemplate 会
            # 直接抛异常 (而异常会被下面的 except 吞掉, 表现为"这条通道永远没分")。
            win = np.ascontiguousarray(win.astype(np.float32))
            tpl = np.ascontiguousarray(tpl.astype(np.float32))
        # 半透明通道: 把帧中央的角色图标挖掉再比 (底图上没有它)。
        mask = self._icon_mask((th, tw)) if kind == "bp" else None
        scores = None
        if mask is not None:
            scores = core.match_ncc_masked(win, tpl, mask)
        if scores is None:
            try:
                scores = cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED)
            except Exception:
                return None
        if scores is None or not scores.size:
            return None
        scores = np.nan_to_num(scores, nan=-1.0, posinf=-1.0, neginf=-1.0)
        _mn, mx, _mnl, mxl = cv2.minMaxLoc(scores)
        _ms = (_f(self.st, "locate_min_score", 0.45) if min_score is None
               else float(min_score))
        if float(mx) < _ms:
            return None
        # 唯一性: 把冠军峰周围挖掉看亚军。两个峰一样高 = 图上有一模一样的两处,
        # 这时候任何答案都是猜的。
        bx, by = int(mxl[0]), int(mxl[1])
        sep = max(8, int(0.12 * min(scores.shape[0], scores.shape[1])))
        tmp = scores.copy()
        tmp[max(0, by - sep):by + sep + 1, max(0, bx - sep):bx + sep + 1] = -1.0
        second = float(tmp.max()) if tmp.size else -1.0
        sx, sy = core._subpixel_peak(scores, bx, by) if hasattr(core, "_subpixel_peak") \
            else (float(bx), float(by))
        return {"x": float(x0) + float(sx) + tw / 2.0,
                "y": float(y0) + float(sy) + th / 2.0,
                "score": float(mx), "margin": float(mx) - second,
                "scale": float(self.mf.scale), "center_off": (cox, coy),
                "frac": float(frac), "kind": kind}

    def _score_at_map(self, gray, map_xy, dt: float = 0.0, frac: float = 0.0,
                      kind: str = None, radius: float = 6.0):
        """给一个**候选位置**打分 —— 用的就是跟踪那条路的同一套打分代码。

        为什么要单独一个方法 (而不是复用 _match_local 的默认行为):
        _match_local 的窗口是**围着预测位置**开的。要"给外部给的候选打分",
        就得把预测临时挪到那个候选上、并且把窗口收到最小 (否则打出来的分
        其实是"窗口里最好的那一处", 而不是"这个候选本处是多少分")。

        **状态保护**: pred_map 用完必须还原 —— 它同时被跟踪、遥测、显示三处
        读, 被这里改坏会表现成"莫名其妙跳到别处", 而那种 bug 极难查。
        """
        if gray is None or map_xy is None or cv2 is None:
            return None
        _saved = self.pred_map
        try:
            # **入参就是地图像素** —— 不要在这里再做 live->map 的换算。
            # 早先这一版收的是"实时坐标", 于是要把金字塔的结果乘 scale 再除回来,
            # 一次往返就把坐标送出了地图范围 (实测 449 > 401), 候选全被下面的
            # 边界检查丢掉, 而外面只看到"短名单是空的"。
            # 现在只有一条规矩: 进这个函数的坐标 = 与 _match_local 返回的同一套。
            mx, my = float(map_xy[0]), float(map_xy[1])
            if not (math.isfinite(mx) and math.isfinite(my)):
                return None
            if not (0.0 <= mx <= float(self.mf.map_w)
                    and 0.0 <= my <= float(self.mf.map_h)):
                return None
            self.pred_map = (float(mx), float(my))
            # ⚠ **min_score 必须放开**: _match_local 默认会在内部按
            # locate_min_score (0.45) 提前否掉"分数不够"的候选并返回 None。
            # 而这里的任务是"给这个候选打分", 接不接受是调用方的事 ——
            # 用接受门来打分, 结果是"分数低的候选直接消失", 短名单永远是空的
            # (实测: 明明金字塔给出的候选离真值只有 24px, 却一个都拿不到分)。
            return self._match_local(gray, dt, frac=frac, kind=kind,
                                     min_score=-1.0,
                                     radius_override=max(2.0, float(radius)))
        except Exception:
            return None
        finally:
            self.pred_map = _saved

    def _pyramid_shortlist(self, gray, frac: float = 0.0, kind: str = None,
                           topk: int = 5):
        """金字塔粗搜给出的候选短名单, 逐个用 _score_at 打分。

        **开关**: locate_pyramid_global (默认 0/关)。理由与 est_enable 同一套 ——
        这是"重锁"这条路上的行为改变, 必须让用户能自己对照一次再决定。

        返回 [{**hit, "shortlist_rank": i}] 或 [] (任何一步出问题都返回 [],\x20
        调用方据此回退到原来那条全图搜索的路径)。
        """
        if not self._pyramid_on() or gray is None or ppyr is None:
            return []
        try:
            _sc = float(self.mf.scale or 1.0)
            if _sc <= 0.03:
                _sc = 1.0
            # 比例先验: 用户标定过一次 (或上次匹配成功过) 就只有它附近说得通。
            # 不给阶梯就是"盲搜", 那是「自动对齐」那一步的事, 不该在每帧的重锁里做。
            _scales = [_sc / 1.18, _sc, _sc * 1.18]
            # **金字塔给的是地图像素坐标** (见 shortlist_map_xy 的说明: 那一版
            # 乘了 scale 当实时坐标用, 结果候选全跑到地图外被静默丢掉)。
            cands = ppyr.shortlist_map_xy(
                self.map_gray, gray, scales=_scales,
                level=int(_f(self.st, "locate_pyramid_level", 3)),
                topk=max(1, int(topk)),
                blob=getattr(self, "_map_pyr", None))
            if not cands:
                self.log("金字塔粗搜这一次没给出候选 (按回退处理)")
                return []
            out = []
            # shortlist_map_xy 给的是 (map_x, map_y, **粗搜分数**) 三元组 ——
            # 少解一个值就会 ValueError, 而它会被下面的 except 吞成"空短名单"。
            for i, cand in enumerate(cands[:3]):
                try:
                    mx, my = float(cand[0]), float(cand[1])
                except Exception:
                    continue
                h = self._score_at_map(gray, (mx, my), frac=frac, kind=kind)
                if h is None:
                    continue
                h["shortlist_rank"] = int(i)
                h["mode"] = "global"
                # 记下"金字塔当时给这个候选多少分" —— 与精评分一起看, 才知道
                # 粗搜的分数能不能当置信度用。
                try:
                    h["coarse"] = float(cand[2])
                except Exception:
                    pass
                out.append(h)
            out.sort(key=lambda d: -float(d.get("score", 0.0)))
            if not out:
                self.log("金字塔粗搜给出的 %d 个候选一个都没打上分 (按回退处理)"
                         % len(cands))
            return out
        except Exception as _pe:
            # 这里**必须把原因说出来**: 静默 return [] 会让"开关开着但一次都没用上"
            # 变成一桩无头案 (前面调坐标那几次就是这么被吞掉的)。
            self.log("金字塔粗搜取候选时出错, 按回退处理: %r" % (_pe,))
            return []

    def _pyramid_on(self) -> bool:
        """locate_pyramid_global 的解析 (容忍 0/1/字符串, 缺键按关)。"""
        try:
            v = (self.st or {}).get("locate_pyramid_global", 0)
        except Exception:
            return False
        if isinstance(v, str):
            return v.strip().lower() in ("1", "true", "yes", "on", "是", "开")
        try:
            return float(v) > 0.0
        except Exception:
            return False

    # ------------------------------------------------------------------
    def _accept_score(self, hit) -> bool:
        """这一拍的分数够不够格当"我知道自己在哪儿"。

        **没建立起"正常水平"时不能一律收下**: 全局搜索的接受门是
        locate_global_min_score (0.34) —— 那是"跟丢一阵之后重新捞回来"用的低门,
        拿它当"知道自己在哪儿"就会把一次 0.36 的**误配**当成当前位置:
          * ③ 页「获取角色当前位置」会给一个假坐标 (现场: 获取到的位置和真实位置
            完全不在一个地方);
          * 回放会把整条路线建在这个假起点上 (现场: 一路乱走)。
        所以冷启动 (以及"一直没认准"的时候) 一律用**严格门限** locate_min_score
        (0.45, 就是④页那个「最小匹配分」) 兜底; 用户认不准自己的地图时, 该动的是
        那个设定或先做一次地图匹配, 而不是让程序猜。
        """
        try:
            sc = float(hit.get("score", 0.0))
        except Exception:
            return False
        if self._good_score <= 0.55:
            return sc >= _f(self.st, "locate_min_score", 0.45)
        return sc >= 0.72 * self._good_score

    def _note_reject(self, hit) -> None:
        """记下这一拍被门限否掉的候选 —— 下一拍要拿它做"多帧确认"。"""
        try:
            self._rejects.append((float(hit.get("x", 0.0)),
                                  float(hit.get("y", 0.0)),
                                  float(hit.get("score", 0.0))))
            if len(self._rejects) > 6:
                del self._rejects[:-6]
        except Exception:
            pass

    def _accept_weak(self, hit) -> bool:
        """分数没过门, 但**连续几拍都指向同一处** -> 收下 (④ 的放宽档)。

        为什么需要它: 半透明小地图上"对的位置"分数天然偏低 (实测底层透出 45%
        时, 现役预处理在真位置只有 0.40, 已经在 locate_min_score=0.45 这道门
        下面)。冷启动时 _good_score 还没建立, 于是一帧都收不下, 程序永远停在
        "没定位到" —— 现场就是"回放整个瘫痪"。

        为什么不能直接把门调低: 低分误配正是引擎最怕的东西 (一次 0.58 的误配
        会把 0.80 的稳定跟踪顶掉, 起点一错整条路线就换一条)。所以这里要的是
        **多帧一致性**: 最近被否掉的候选里必须有 locate_relax_need 个落在同一处
        (locate_relax_agree_px 以内)、且分数不比这一拍低。两拍/三拍各自独立地
        认到同一个错地方的概率, 比一拍小得多。

        已经建立起"正常水平"(_good_score > 0.55) 时**不启用**: 那时低分就是真错,
        该做的是重新全图搜索, 而不是把门限往下挪。
        locate_relax_frac = 0 可以整条关掉。
        """
        try:
            frac = _f(self.st, "locate_relax_frac", 0.80)
            if frac <= 0.0:
                return False
            if self._good_score > 0.55:
                return False
            sc = float(hit.get("score", 0.0))
            if sc < _f(self.st, "locate_min_score", 0.45) * float(frac):
                return False
            tol = max(2.0, _f(self.st, "locate_relax_agree_px", 18.0))
            need = max(1, _i(self.st, "locate_relax_need", 2))
            x, y = float(hit.get("x", 0.0)), float(hit.get("y", 0.0))
            agree = 0
            for (px, py, ps) in self._rejects[-4:]:
                if math.hypot(x - px, y - py) <= tol and sc >= float(ps) - 0.05:
                    agree += 1
            if agree < need:
                return False
            if not self._relax_logged:
                self._relax_logged = True
                self.log("⚠ 匹配分一直上不去 (%.2f, 门限 %.2f): 连续 %d 拍指向同一处, "
                         "按「小地图半透明」这条通道收下了。若位置不对, 请到"
                         "「① 构建捕捉器」确认那个勾选, 或调高「定位最低分数」。"
                         % (sc, _f(self.st, "locate_min_score", 0.45), agree + 1))
            return True
        except Exception:
            return False

    def _locate_best_crop(self, gray, dt: float, radius: float = None):
        """在若干"模板该裁多少"的候选里挑一个最好的 (局部跟踪)。

        radius 非 None 时用它当**绝对**搜索半径 (序贯状态估计给的), 否则用老的
        locate_search_scale × 模板边长。

        顺序是"先试上次认下来的那一刀", 只有它不过关时才重新扫一遍全部候选 ——
        捕捉框一旦确定就不会变, 稳定之后每帧只多花一次匹配的钱。
        """
        steps = [self.crop_frac] + [s for s in self.CROP_STEPS
                                    if abs(s - self.crop_frac) > 1e-6]
        # 两条通道 (不透明时只有 lp 一条): 先试上次赢的那条。稳定态因此仍然
        # **只花一次匹配** —— 另一条只在它不过关时才试, 与"记住那一刀"同理。
        kinds = self._kinds()
        floor = _f(self.st, "locate_min_score", 0.45)
        # 记住的那一刀只要**依然很好**就直接用, 不扫其它候选 (稳定态只花一次匹配)。
        # 前提是**已经建立起"正常水平"**(_good_score): 还没建立时一律老老实实
        # 把所有候选扫一遍 —— 否则第一拍会拿"整帧(含外圈 3D 画面)"那个 0.5 出头
        # 的结果直接收工, 位置偏出几十像素, 而且这一刀会被记住, 后面一直偏。
        first = self._match_local(gray, dt, frac=self.crop_frac, kind=kinds[0],
                                  radius_override=radius)
        if first is not None and self._good_score > 0.55:
            sc0 = float(first.get("score", 0.0))
            if sc0 >= max(floor * 1.10, 0.90 * self._good_score):
                self.crop_probes += 1
                return first
        cands = []
        for frac in steps:
            for kind in kinds:
                if abs(frac - self.crop_frac) < 1e-6 and kind == kinds[0]:
                    continue            # 上面已经算过这一格, 不重复花这份钱
                self.crop_probes += 1
                h = self._match_local(gray, dt, frac=frac, kind=kind,
                                      radius_override=radius)
                if h is None:
                    continue
                sc = float(h.get("score", 0.0))
                if sc >= floor:
                    cands.append((sc, float(frac), h))
        # 第一格也要参与比较: 它只是"没到稳定态的收工线", 不等于它最好。
        if first is not None and float(first.get("score", 0.0)) >= floor:
            cands.append((float(first.get("score", 0.0)),
                          float(self.crop_frac), first))
        if not cands:
            return None
        # 在"分数接近最高"的那一批里挑**裁得最少**的: 分数并列时模板越大越可信
        # (裁得越多越容易碰巧得高分), 但外圈还留着 3D 画面时分数会明显偏低 ——
        # 所以只要差得不多就宁可多裁, 差得多才选大模板。
        # 同一刀上再优先**上次赢的那条通道**: 两条通道分数接近时来回换, 位置会在
        # 两条通道各自的峰之间跳 (相差几个像素) —— 那不是精度, 是抖动。
        top = max(c[0] for c in cands)
        near = [c for c in cands if c[0] >= top - 0.02]
        near.sort(key=lambda c: (c[1],
                                 0 if c[2].get("kind") == self.match_kind else 1))
        self.crop_frac = near[0][1]
        self.match_kind = str(near[0][2].get("kind") or self.match_kind)
        return near[0][2]

    def _global_best_crop(self, gray):
        """全图多尺度搜索; 同样先试记住的那一刀, 不行再逐个候选试。

        全图搜索本身是"帧 × 比例阶梯"的开销, 再乘以候选数会很贵, 所以这里
        **一命中就收手**, 而且第一刀就是上次认下来的那个 —— 正常情况下只跑一次。
        """
        steps = [self.crop_frac] + [s for s in self.CROP_STEPS
                                    if abs(s - self.crop_frac) > 1e-6]
        # ── 金字塔那条近路 (locate_pyramid_global=1 才走) ────────────────────
        # 先让金字塔给出"大概在哪几处", 再用**同一套打分**逐个量, 谁高用谁。
        # 它比"逐档全图 matchTemplate"省一个数量级, 而且顺带把"有几个地方一样像"
        # 这个信息带出来了 (候选不止一个)。
        # **任何异常/空表都直接回退**到下面的老路径 —— 这条近路不值得让整条链
        # 因为一个新模块挂掉。
        if self._pyramid_on() and ppyr is not None:
            try:
                if self._map_pyr is None:
                    self._map_pyr = ppyr.build_map_pyramid(self.map_gray, 5)
                    if not self._pyr_logged:
                        self._pyr_logged = True
                        self.log("金字塔粗搜已启用 (locate_pyramid_global=1): "
                                 "重锁先粗搜 %d 层再逐候选精评。"
                                 % max(0, len(self._map_pyr or []) - 1))
                _kind = self._kinds()[0]
                short = self._pyramid_shortlist(gray, frac=self.crop_frac,
                                                kind=_kind, topk=5)
                if short:
                    top = max(float(h.get("score", 0.0)) for h in short)
                    near = [h for h in short
                            if float(h.get("score", 0.0)) >= top - 0.02]
                    # 与 _locate_best_crop 同一条规矩: 分数接近时优先
                    # **"上次赢的那条通道" + 裁得最少的那一刀**, 避免在两条通道
                    # 各自的峰之间来回跳 (那不是精度, 是抖动)。
                    near.sort(key=lambda h: (
                        0 if str(h.get("kind")) == self.match_kind else 1,
                        float(h.get("frac", 0.0))))
                    best = dict(near[0])
                    self.crop_frac = float(best.get("frac", self.crop_frac))
                    self.match_kind = str(best.get("kind") or self.match_kind)
                    self.crop_probes += len(short)
                    # 计数器: "开了开关其实一直在回退"从外面看不出来, 而这两种
                    # 情况的结论完全相反 (前者是金字塔在工作, 后者是它一直失败)。
                    self.pyr_global_used += 1
                    return best
            except Exception as _e:
                self.log("金字塔粗搜这一步出错, 已回退到原来的全图搜索: %s" % _e)
        for frac in steps:
            self.crop_probes += 1
            h = self._match_global(gray, frac)
            if h is None:
                continue
            self.crop_frac = float(frac)
            return h
        return None

    def _match_global(self, gray, frac: float = 0.0):
        if self.map_bgr is None or not hasattr(core, "locate_map_multiscale"):
            return None
        oh, ow = gray.shape[:2]
        crop, dx, dy = self.trim_dead_border(gray)
        if crop is None:
            crop, dx, dy = gray, 0, 0
        sx = int(round(crop.shape[1] * max(0.0, float(frac))))
        sy = int(round(crop.shape[0] * max(0.0, float(frac))))
        if sx > 0 or sy > 0:
            sub = crop[sy:crop.shape[0] - sy, sx:crop.shape[1] - sx]
            if sub is None or sub.shape[0] < 24 or sub.shape[1] < 24:
                return None
            crop = sub
        try:
            bgr = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR) \
                if crop.ndim == 2 else crop
            # **比例先验只在这个先验真的量过时才给。**
            # 自备大地图没做过「地图匹配（手动对齐）」时, MapFrame.scale 只是兜底
            # 的 1.0 —— 拿它当先验, 全局搜索就只在 1.0±18% 里找, 而 M 图与实时
            # 小地图的比例常常是 2~3 倍, 于是**永远匹配不上**: 现场就是"匹配分只有
            # 0.36、获取到的位置和真实位置完全不在一个地方"。
            # 录制拼接出来的图是天然 1:1 (source=map_origin, scale 就是真的 1.0),
            # 那份先验可以照用 —— 它也是常态下的快路径。
            _prior = 0.0
            try:
                _src = str((self.mf.align or {}).get("source") or "")
                _stitched = str(getattr(self.mf.rec, "src_kind", "") or "") == "stitched"
                if _src == "align_cfg" or _stitched:
                    _prior = float(self.mf.scale)
            except Exception:
                _prior = 0.0
            hit = None
            if _prior > 0.03:
                # **先按"已知的那一档"单独搜一次, 而且要求唯一性余量够**
                # (③ 页的「获取小地图」量标定时就是这么做、也是这么验的)。
                # 为什么不能直接交给多档搜索: 它把各档候选**混在一起按分数排名**,
                # 而小模板在热闹的图上分数天然虚高 —— 真档排在第二也永远不会被
                # 看一眼 (现场: 位置对不上, 匹配分却有 0.78)。
                hit = core.locate_map_multiscale(
                    self.map_bgr, bgr,
                    scales=[_prior],
                    min_score=_f(self.st, "locate_global_min_score", 0.34),
                    min_margin=0.10,
                    scale_prior=0.0,
                    prior_xy=getattr(self, "prior_xy", None))

            if hit is None:
                hit = core.locate_map_multiscale(
                    self.map_bgr, bgr,
                    scales=None,
                    min_score=_f(self.st, "locate_global_min_score", 0.34),
                    min_margin=0.06,
                    scale_prior=_prior,
                    prior_xy=getattr(self, "prior_xy", None))
            # **先验可信时不再盲搜一遍**。
            #
            # 这一步原本无条件跑: 只要标定过, 每次全局搜索 = "按先验搜一次 +
            # 盲搜 11 档一次"。而起步要**连抓好几帧、每帧都做一次全局搜索**
            # (见 _locate_start), 于是开跑前光这一项就是 3 x 1.7s ≈ 5 秒 ——
            # 现场就是"预览和回放都要等 5~8 秒才开始规划"。
            #
            # 对照那一遍是为了防"标定过时/标错": 那时先验会把真解挡在窗外, 却
            # 给出一个分数不低的错位置 (实测 0.75, 而盲搜认对是 0.91)。所以判据
            # 用**先验自己搜出来的分数**: 分数高 = 这把尺子是对的, 不必再花那
            # 一遍; 分数不高 = 有可能标歪了, 才跑盲搜做对照。
            _trust = _f(self.st, "locate_prior_trust_score", 0.80)
            # **盲搜对照按时间节流, 不是每帧都跑 —— 这是"点了开始回放要等几秒"
            # 的主因。**
            #
            # 这一步的语义是"先验搜出来的分不高 -> 有可能标定歪了 -> 盲搜 11 档
            # 做一次对照"。可是**标定对不对是"尺子"的属性, 不是"这一帧"的属性**:
            # 起步偏偏要连抓 2~3 帧、每帧都走一次全局搜索 (见 _locate_start),
            # 于是同一把尺子在同一秒里被对照了 2~3 次, 每次都是一遍 11 档盲搜
            # (~1.5 秒), 白白多等 2~3 秒。
            #
            # 隔几秒再对照一次是安全的: 真标歪了, 之后每一拍都会重新对照并纠正,
            # 只是不再在同一瞬间重复花那 1.5 秒。
            # (`hit is None` 的兜底不受节流限制 —— 那时除了盲搜没有别的出路。)
            _gap = _f(self.st, "locate_blind_gap_s", 3.0)
            _now = time.time()
            _blind_ok = ((_now - float(getattr(self, "_blind_t", 0.0) or 0.0))
                         >= _gap)
            _need_blind = bool(_prior > 0.03 and (hit is None
                              or float(hit.get("score") or 0.0) < _trust))
            if _need_blind and hit is not None and not _blind_ok:
                _need_blind = False
            if _need_blind:
                self._blind_t = _now
                # 用了先验又不太确定, 就**再盲搜一次做对照**。
                _blind = core.locate_map_multiscale(
                    self.map_bgr, bgr,
                    scales=None,
                    min_score=_f(self.st, "locate_global_min_score", 0.34),
                    min_margin=0.06,
                    scale_prior=0.0,
                    prior_xy=getattr(self, "prior_xy", None),
                    # 对照那一遍只是"看看别的比例有没有更好的", 没必要把
                    # 整图 FFT 再跑一轮: 已经量到的那个分数就是它的参照。
                    edge_ref=float(hit.get("score") or 0.0) if hit else 0.0)
                if _blind is not None and (
                        hit is None
                        or float(_blind.get("score") or 0.0)
                        > float(hit.get("score") or 0.0) + 0.02):
                    hit = _blind
        except Exception as exc:
            self.log("全局定位失败: %r" % (exc,))
            return None
        if hit is not None:
            ch, cw = crop.shape[:2]
            # 全局搜索把"裁剪块的中心"当成了这一帧的位姿, 所以它的中心相对
            # **原帧中心**的偏移必须一起带出去 (裁剪不对称时这个值不为 0,
            # 漏掉它角色位置就整体偏掉裁掉的那半圈)。
            hit["center_off"] = (float(dx) + sx + cw / 2.0 - ow / 2.0,
                                 float(dy) + sy + ch / 2.0 - oh / 2.0)
            hit["frac"] = float(frac)
        return hit

    # ------------------------------------------------------------------
    # 小地图随角色旋转的那一类 (map_rotates)
    # ------------------------------------------------------------------
    def _match_rotating(self, gray, dt: float, heading_prior: Optional[float]):
        """旋转小地图: 位置与朝向**一起**解出来。

        这类小地图上"上 = 角色朝向", 于是角色图标恒指向上方 —— 图标的**转角**
        不含任何朝向信息, 朝向只能从"把画面转到哪个角度才和北朝上的地图对得上"
        反解出来。这正是录制期 PlayerTracker 估计 world_theta 的同一件事, 只不过
        那里是逐帧连续跟踪, 这里是离散候选。

        代价控制 (这是本模块里唯一一处"多假设"搜索, 必须封顶):
          * 粗扫在**降采样一半**的图上做;
          * 有先验时只扫 ±40° (4° 一档, 21 个候选); 没有先验才全周扫 (10° 一档);
          * 冠军角度附近再用 1° 档精修一次。
        """
        tracking = (self.last_map is not None
                    and self.lost < _i(self.st, "locate_lost_frames", 3))
        if not tracking:
            # 丢失状态先解决"在哪": 用一个粗角度做**一次**全局搜索拿到大致位置,
            # 再在它附近做角度扫描。全角度 × 全图搜索是平方级的开销, 现场会把
            # 一次定位拖成几十秒 —— 那是不能接受的。
            seed_a = (-math.degrees(float(heading_prior))
                      if heading_prior is not None else 0.0)
            seed = self._match_global(self._rotate(gray, seed_a))
            if seed is None:
                return None, None
            self.pred_map = (float(seed["x"]), float(seed["y"]))
            self.last_map = self.pred_map
            tracking = True

        if heading_prior is not None:
            # 要找的是"把画面转回北朝上所需的 cv 旋转角" r, 而角色朝向
            # heading = -r (小地图正是按 r = +heading 被转成"上 = 朝向"的)。
            prior_a = -math.degrees(float(heading_prior))
            angs = [prior_a + d for d in range(-40, 41, 4)]
        else:
            angs = [float(a) for a in range(0, 360, 10)]
        small = gray
        try:
            small = cv2.resize(gray, None, fx=0.5, fy=0.5,
                               interpolation=cv2.INTER_AREA)
        except Exception:
            small = gray

        # 粗扫只用分数挑角度 (位置与角度同时要, 但这里只需要角度)。
        best = None
        for a in angs:
            rot = self._rotate(small, float(a))
            hit = self._match_local(rot, dt, radius_scale=1.6, scale_mul=0.5)
            if hit is None:
                continue
            sc = float(hit.get("score", 0.0))
            if best is None or sc > best[0]:
                best = (sc, float(a))
        if best is None:
            return None, None
        a0 = best[1]

        # 全分辨率: 先按冠军角度拿一次结果 (这是最终要用的那一个), 再在它附近
        # 用 1° 档精修角度。粗扫那张图是半尺度的, 它的位置/偏移都不能直接用。
        hit0 = self._match_local(self._rotate(gray, a0), dt, radius_scale=1.6)
        if hit0 is None:
            return None, None
        hit0["mode"] = "track"
        for d in range(-4, 5):
            if d == 0:
                continue
            a = a0 + d
            h2 = self._match_local(self._rotate(gray, a), dt, radius_scale=1.6)
            if h2 is None:
                continue
            if float(h2.get("score", 0.0)) > float(hit0.get("score", 0.0)):
                hit0 = h2
                hit0["mode"] = "track"
                a0 = float(a)
        return hit0, core.wrap_angle(-math.radians(a0))

    @staticmethod
    def _rotate(gray, cv_deg: float):
        """按 cv2 的旋转角转一张图 (正角 = 逆时针), 并把插值出来的边界裁掉 ——
        补出来的边缘与地图的相关是纯噪声, 留着会把分数整体压低。"""
        try:
            h, w = gray.shape[:2]
            M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(cv_deg), 1.0)
            rot = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_REPLICATE)
            mx = int(w * 0.08)
            my = int(h * 0.08)
            return rot[my:h - my, mx:w - mx]
        except Exception:
            return gray


# ══════════════════════════════════════════════════════════════════════════
# 角色图标: 实时抓取 + 朝向解算
# ══════════════════════════════════════════════════════════════════════════
