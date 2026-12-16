"""Navigation heading. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Any, Callable, Dict, Optional, Sequence, _f, _i, ang_diff, bearing_of, clamp, color_centroid,
    core, cv2, math, np, pyolo,
)


class IconChannel:
    """实时小地图里的角色图标: 位置 + 朝向。

    朝向为什么能算出来: 录制时是让角色**朝正北**再抠的模板, 于是"把模板转到
    与当前帧最贴合的那个角度"就是角色相对正北的转角, 也就是罗盘朝向。
    core.IconHeading 用梯度域相关 + 掩膜打分做这件事 (图标上叠着血条/队友标记时
    掩膜必须参与, 只用灰度相关会被那一块带偏)。

    工程上的三件事:
      * **先验搜索**: 有上一帧的角度时只在 ±icon_track_deg 内找, 又快又不会跳到
        镜像解 (箭头类图标正反两个方向都能对上, 全周搜索会偶尔翻 180°);
      * **局部失败就放开全画面**: 传送/读图之后先验必然是错的, 只信局部会一直
        找不着, 位置卡在旧地方;
      * **角度平滑必须在单位圆上做**: 179° 与 -179° 的算术平均是 0° (正好反向),
        单位向量平均才是 180°。
    """

    def __init__(self, icon_png: Optional[bytes], st: Dict[str, Any],
                 log: Optional[Callable[[str], None]] = None,
                 bank_dir: Optional[str] = None,
                 quads: Optional[Sequence[Any]] = None):
        """quads: [(朝向角度°, PNG 字节), ...] —— **四个朝向各抠一张**的真实形状。

        有它, 匹配器就按"实测形状 + 残余旋转"生成 360° 模板 (见 core.IconNCC 的
        anchors), 而不是拿正北那一张硬转 —— 用户的现场就是这么坏的: 那款 2D 游戏
        里箭头朝不同方向会被拉伸变形 (实测同一枚箭头 15x7 vs 9x9), 刚体旋转出来
        的模板对不上, 于是"每次都找不到角色图标"。
        """
        self.st = st
        # 统一成一个 (角度, PNG) 列表: 调用方可能给 dict {角度: 字节} 或 list。
        try:
            if isinstance(quads, dict):
                self.quads = sorted(((float(k) % 360.0, v)
                                     for k, v in quads.items() if v),
                                    key=lambda kv: kv[0])
            else:
                self.quads = [(float(q[0]) % 360.0, q[1])
                              for q in (quads or []) if q and q[1]]
        except Exception:
            self.quads = []
        self.log = log or (lambda _m: None)
        self.ic = None
        self.ok = False
        # **360° 图标库目录**: 有它就用库里那 360 张逐张比 (角度不抽稀、不现场
        # 插值), 没有才退回原来的 IconHeading。目录也可以从设置里带进来, 于是
        # 录制/编辑器/回放三条路只要都拿到同一份 st, 就不必各自记一个路径。
        try:
            _bd = bank_dir or (st or {}).get("icon360_dir")
        except Exception:
            _bd = bank_dir
        self.bank_dir = str(_bd or "")
        self.bank = False
        self.xy = None              # 帧内图标中心 (实时像素)
        # **这一拍为什么没抓到** (给人看的一句话)。界面上的"没找到角色图标"
        # 有好几种原因 (模板太小 / 分数不够 / 颜色差太多 / 重捕获被否), 而它们
        # 长得一模一样 —— 不写出来就只能靠猜。见 update 里各处置位。
        self.why = ""
        # **上一拍实测到的图标位置** (丢失时**不清零**): 小地图里角色图标相对帧心
        # 的偏移变化很慢 (只有走到地图边缘、地图不再滚动时才变), 所以"重捕获到的
        # 位置离它很远"几乎一定是认错了 —— 拿它当门限 (见 update)。
        self._last_good_xy = None
        # 偏移的**速度** (每拍变化多少实时像素): 地图走到边缘、小地图不再滚动时,
        # 图标真的会在画面里移动 —— 那是合法的。只有"与这个预测不符的跳变"才是
        # 认错了东西 (见 update 里的偏移迟滞)。
        self._off_vel = None
        self.hold_used = 0          # 被迟滞挡下、沿用上一拍偏移的次数
        # 模板很小 (掩膜像素 < TPL_MIN_PX) 时置位: 模板已按 tpl_upscale 放大过,
        # 匹配照常跑, 但"为什么可能有偏差"要能一眼看出来 (界面/日志用)。
        self.degenerate = False
        self.tpl_px = 0.0
        self.tpl_w = 0
        self.tpl_h = 0
        self.small_tpl = False
        self.tpl_upscale = 1
        self.reacquire_rejects = 0  # 重捕获被"偏移对不上"否掉的次数 (排查用)
        self.heading = None         # 罗盘角 (rad)
        self.rate = 0.0             # 罗盘角速度 (rad/s)
        self.score = 0.0
        self.last_t = None
        self._vx = 0.0
        self._vy = 0.0
        self._miss = 0
        self.last_hit_t = None     # 最近一次抓到图标的时刻 (算"丢了多久"用)
        self._good_score = 0.0     # 最近"被接受"的那些读数的分数水平
        self.rejects = 0           # 被门限否掉的次数 (现场排查朝向抖动看这个)
        # 模板的**颜色** (掩膜内的平均 BGR) 与掩膜。梯度相关天生对颜色免疫 ——
        # 一个白色箭头和一个黄色小旗子只要轮廓像, 分数就一样高。真机实测:
        # 白箭头处梯度分 0.433, 黄旗子 0.293 —— 但粗扫挑错时旗子照样会被认下来。
        # 加上颜色这一道, 两者立刻分开 (与模板的颜色距离: 真箭头 69, 旗子 142)。
        self._tpl_bgr = None
        self._tpl_mask = None
        self._tpl_mean = None
        self.color_rejects = 0
        self.color_soft_used = 0    # 颜色门全否 -> 退用最高分候选的次数
        self.ambig_rejects = 0      # 小模板 + "好几处一样像" -> 说没抓到的次数
        self.last_best_score = 0.0   # 最近一次全画面搜索里最好的分数
        self.last_color_dist = -1.0  # 最近一次颜色检查的距离 (排查用)
        # 逐像素颜色差的中位数 (遮挡档用的那一把尺子)。均值差是被压住的那块像素
        # 拽着走的, 看它只能得出"颜色不像"; 中位数才回答"是不是只有一小块不像"。
        self.last_color_med = -1.0
        # ══ YOLO 通道 (可选): 「寻路设定」里填了模型才有 ══════════════════════
        # 它给的是**位置** (一个框), 朝向要靠模板那两条老路去解 (颜色质心 /
        # 图标框附近的局部匹配)。所以:
        #   * 只有 YOLO、没有模板/图标库 -> 位置对、朝向没有 -> 与"按颜色找图标"
        #     一模一样, 3D 下会退化 (2D 不看朝向, 完全没问题);
        #   * 有模板又有 YOLO -> 位置用 YOLO (它不怕换皮/小图标), 朝向往模板上靠。
        self.tpl_ok = False           # 模板通道可用 (与 YOLO 通道彼此独立)
        self.yolo = None
        self.yolo_model = ""
        self.yolo_uses = 0            # 位置由 YOLO 给出的次数 (遥测/排查)
        self.yolo_last_score = 0.0
        self.yolo_note = ""
        self.yolo_heading_src = ""
        try:
            _ym = pyolo.model_of(st) if pyolo is not None else ""
        except Exception:
            _ym = ""
        if _ym:
            if pyolo is None:
                self.yolo_note = "YOLO 模块不可用 (pathfinder_yolo 导入失败)"
                self.log("YOLO 图标通道未启用: " + self.yolo_note)
            else:
                self.yolo_model = _ym
                self.yolo = pyolo.make_icon_finder(
                    _ym, conf=pyolo.conf_of(st), class_name=pyolo.class_of(st),
                    log=self.log)
                if self.yolo is None:
                    self.yolo_note = "模型不可用: %s" % _ym
        if not icon_png and not self.bank_dir and self.yolo is None:
            return
        # ══ 模板有多大 —— 决定要不要**放大**再匹配 (必须在造匹配器之前算出来:
        # 放大是构造参数, 造完就定了) ═════════════════════════════════════════
        # 判据是**模板自己的掩膜像素数**, 不是"它占捕捉框多少": 后者是代理量,
        # 捕捉框画大一圈占比就掉一半, 而匹配难度一点没变。现场那张 10x11 的 2D
        # 图标 (掩膜 46 像素) 就是被那条代理判据整条否掉的 —— 界面上永远"没找到
        # 角色图标", 而用户看着屏幕上那个清清楚楚的箭头。
        self.tpl_px = 0.0
        self.tpl_w = 0
        self.tpl_h = 0
        self.small_tpl = False
        self.tpl_upscale = 1
        try:
            _dec0 = core.decode_icon_template(icon_png) if icon_png else None
            if _dec0 is not None and _dec0[1] is not None:
                _msk0 = np.asarray(_dec0[1])
                self.tpl_px = float(np.count_nonzero(_msk0 > 127))
                self.tpl_h, self.tpl_w = int(_msk0.shape[0]), int(_msk0.shape[1])
            elif _dec0 is not None and _dec0[0] is not None:
                _t0 = np.asarray(_dec0[0])
                self.tpl_px = float(_t0.size)
                self.tpl_h, self.tpl_w = int(_t0.shape[0]), int(_t0.shape[1])
        except Exception:
            self.tpl_px = 0.0
        if 0.0 < self.tpl_px < float(self.TPL_MIN_PX):
            self.small_tpl = True
            # ⚠ **不要把模板放大来"补救"** (试过, 是错的): 放大之后模板的**空间
            # 尺度**也变了 —— 30x33 的模板再也对不上屏幕上那个 10x11 的箭头, 分数
            # 反而更低。小模板真正的问题是**数值**: 窗口方差项在 float32 下会因
            # 灾难性相消变成负数/被低估, 于是平坦处的分数被抬到 1.0 以上 (实测
            # 1.135)。那一条在 core.IconNCC._prep 里修 (整帧先去均值), 这里只
            # 需要**如实报出来**给人看 (界面/日志/遥测)。
            self.tpl_upscale = 1
        try:
            self.ic = core.make_icon_matcher(
                icon_png, self.bank_dir,
                min_score=_f(st, "icon_min_score", 0.30),
                settings=st, verbose_log=self.log,
                # 四朝向真实形状 (≥2 张才走这条路; 1 张 = 与单模板完全等价)
                quads=(self.quads if len(getattr(self, "quads", []) or []) >= 2
                       else None))
            # **YOLO 也算"通道就绪"**: 没有模板但有模型时, 位置照样是实测的
            # (以前这里只看模板, 于是"只用 YOLO"这条配置会被当成"没有图标通道"),
            # 于是整场回放退回"框心 = 角色"的开环假设 —— 白填了模型。
            self.ok = bool((self.ic is not None and getattr(self.ic, "ok", False))
                           or self.yolo is not None)
            self.tpl_ok = bool(self.ic is not None
                               and getattr(self.ic, "ok", False))
            if not self.tpl_ok:
                self.ic = None
            self.bank = bool(getattr(self.ic, "is_icon360", False))
            # 新通道 (与图片识别同一把尺子) 自己带一句说明; 旧的 360 库那一路
            # 仍然照原样报。少了这个分支, 日志会把"掩膜内相关"说成"360 库"。
            _lab = str(getattr(self.ic, "engine_label", "") or "")
            if _lab:
                self.log("图标通道: " + _lab)
            elif self.bank:
                self.log("图标通道: 360° 图标库 %s (逐张比 %d 个朝向)"
                         % (self.bank_dir, int(getattr(self.ic, "count", 0))))
        except Exception as exc:
            self.log("图标模板构建失败: %r" % (exc,))
        dec = None
        try:
            dec = core.decode_icon_template(icon_png) if icon_png else None
        except Exception:
            dec = None
        try:
            img = None
            if icon_png:
                buf = np.frombuffer(bytes(icon_png), dtype=np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
            if img is not None:
                if img.ndim == 3 and img.shape[2] == 4:
                    self._tpl_bgr = img[:, :, :3].astype(np.float32)
                    self._tpl_mask = (img[:, :, 3] >= 128)
                elif img.ndim == 3:
                    self._tpl_bgr = img.astype(np.float32)
                    self._tpl_mask = (dec[1] > 127) \
                        if (dec is not None and dec[1] is not None) \
                        else np.ones(img.shape[:2], bool)
                # **有彩色就用彩色**: 模板是灰度存出来的老卡片 (见 icon_png 的历史)
                # 时这里拿不到颜色, 于是颜色门只能比亮度、"按颜色找图标"也无从下手。
                try:
                    _col = (core.decode_icon_template_color(icon_png)
                            if icon_png else None)
                    if _col is not None:
                        _cb, _cm = _col
                        if (_cb is not None and _cb.shape[:2] == self._tpl_bgr.shape[:2]
                                and float(np.asarray(_cb, np.float32).std()) > 1.0):
                            self._tpl_bgr = _cb.astype(np.float32)
                            self._tpl_color = True
                            if _cm is not None and _cm.shape[:2] == _cb.shape[:2]:
                                self._tpl_mask = (_cm >= 128)
                except Exception:
                    pass
                if self._tpl_mask is not None and int(self._tpl_mask.sum()) >= 8:
                    self._tpl_mean = self._tpl_bgr[self._tpl_mask].mean(axis=0)
                else:
                    self._tpl_mask = None
            elif self.bank_dir:
                # 只有图标库、没有模板 PNG 时, 颜色门也得有依据 —— 取库里的
                # **彩色参照图** (core.icon360_angle0, v2 起是 color.bmp) 与
                # mask.bmp。少了这一步, "只用库"这条路会连颜色门一起失去,
                # 而颜色门正是把"轮廓像但不是它"的东西挡在外面的那一道。
                pair = core.icon360_angle0(self.bank_dir)
                if pair is not None:
                    _b0, _a0 = pair
                    self._tpl_bgr = _b0.astype(np.float32)
                    self._tpl_mask = (_a0 >= 128)
                    if int(self._tpl_mask.sum()) >= 8:
                        self._tpl_mean = self._tpl_bgr[self._tpl_mask].mean(axis=0)
                    else:
                        self._tpl_bgr = None
                        self._tpl_mask = None
        except Exception:
            self._tpl_bgr = None
            self._tpl_mask = None

    # ------------------------------------------------------------------
    def _color_ok(self, frame_bgr, xy, soft: bool = False) -> bool:
        """命中处的颜色与模板像不像。0 = 关掉这道门 (全靠分数)。

        soft=True 是**跟踪**那一路的宽容档 (2 倍容差): 位置本来就在上一拍的图标
        处、分数也不低, 这时因为小地图换了片地形/图标上压着任务标记就把读数扔掉,
        代价是位置退回框心 —— 整条路线平移几十像素, 现场就是"角色乱走"。
        **全画面搜索仍然走严格档**: 那道门是用来在多个候选里*挑*的, 跟踪这一路
        只有一个候选, 没什么可挑。

        **遮挡档** (只在 soft, 即跟踪这一路开): 掩膜内均值是"整块一起判"的统计量
        —— 图标被 NPC 图标/地名文字压住时, 被改写的那一块像素会把均值拽走, 于是
        "最需要放行"的那一帧反而最容易被它否掉 (否掉的代价是丢帧 -> 沿用上一拍
        偏移 -> 位置一直在漂)。所以这里再看一眼**逐像素颜色差的中位数**: 中位数
        只要求"过半的像素颜色还是它", 少数被压住的像素改不动它。全画面搜索不开这
        一档 —— 那里是拿颜色在多个候选里挑, 放太松会把假目标放进来。
        """
        tol = _f(self.st, "icon_color_tol", 95.0)
        if tol <= 0.0 or self._tpl_mean is None or self._tpl_mask is None:
            return True
        if soft:
            tol *= 2.0
        if frame_bgr is None or xy is None:
            return True
        try:
            h, w = self._tpl_mask.shape[:2]
            fx = int(round(float(xy[0]) - w / 2.0))
            fy = int(round(float(xy[1]) - h / 2.0))
            x0 = max(0, min(frame_bgr.shape[1] - w, fx))
            y0 = max(0, min(frame_bgr.shape[0] - h, fy))
            if x0 < 0 or y0 < 0:
                return True
            patch = frame_bgr[y0:y0 + h, x0:x0 + w].astype(np.float32)
            if patch.shape[:2] != (h, w):
                return True
            m = patch[self._tpl_mask].mean(axis=0)
            _d = float(np.linalg.norm(m - self._tpl_mean))
            self.last_color_dist = _d      # 报错时要说清"颜色差了多少"
            if _d <= tol:
                return True
            if not soft:
                return False
            # 遮挡档: 逐像素差的中位数。倍数取 0.6 —— 均值是"整块一起动", 中位数
            # 是"过半像素仍然像", 同一个容差在两者上的含义不同 (实测: 图标整体
            # 压暗到 0.62 时均值差 ≈164、逐像素中位数差 ≈100, 都在这一档里)。
            try:
                _dp = patch[self._tpl_mask] - self._tpl_mean[None, :]
                _dm = float(np.median(np.linalg.norm(_dp, axis=1)))
            except Exception:
                _dm = _d
            self.last_color_dist = _d
            self.last_color_med = _dm
            return _dm <= tol * 0.6
        except Exception:
            return True

    def _full_search(self, frame_bgr):
        """全画面搜索: **多候选 + 颜色门** (core 的单候选粗扫不够用)。

        为什么不能直接用 IconHeading.locate():
        它的**粗扫**是"整帧、无掩膜"的归一化相关, 而**精修**是"掩膜 + 梯度"
        的相关 —— 两个不是同一个度量。粗扫挑走的那个峰, 精修只能在它 ±5° 里找,
        于是"粗扫挑错"等于"整帧搜错", 而且返回的分数看着还不低。
        真机实测 (《剑灵》):
            真白箭头 0.433 (全场最高) / 药王院红标 0.362 / 恶魔洞问号 0.327 /
            黄旗子 0.293   —— 而 locate() 返回的是**另一处 0.306**。
        这里的做法: 自己按角度做粗扫, 收集若干个**互相隔开**的峰, 逐个交给
        locate() 精修 (小窗口 + 全角度), 再用颜色门筛一遍, 取最好的那个。
        """
        if self.ic is None:
            return None
        try:
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY) \
                if frame_bgr.ndim == 3 else frame_bgr
            g = gray.astype(np.float32)
            gp = g - cv2.GaussianBlur(g, (0, 0), max(0.8, 1.2 * float(self.ic.scale)))
            th, tw = self.ic.templ.shape[:2]
            if gray.shape[0] < th + 4 or gray.shape[1] < tw + 4:
                return None
            peaks = []
            if self.bank:
                # 360° 图标库: 360 张已经在 locate_top 里**逐张比过**了 (没有抽稀),
                # 这里只要它给出若干个**互相隔开**的峰, 后面照样逐个过颜色门 ——
                # 与上面那条路走的是同一段"多候选 + 颜色门"的收尾逻辑。
                _want = max(1, int(_f(self.st, "icon_search_cands", 12)))
                # **先只搜画面中心那一小块**。
                # 小地图是跟着角色滚的, 角色图标绝大多数时候就在帧心附近; 而
                # "整帧 x 360 张"一次要几百毫秒 —— 起步那几秒的等待里, 它占大头。
                # 中心这块搜不到像样的东西 (走到地图边缘、地图不再滚动时图标会
                # 偏出去) 再放开整帧, 所以只是把**常见情形**做快, 不改变结果。
                _fh, _fw = frame_bgr.shape[:2]
                _cr = max(10, int(_f(self.st, "icon360_center_try_frac", 0.15)
                                  * float(min(_fh, _fw))))
                _picks = self.ic.locate_top(
                    frame_bgr, want=_want,
                    prior_xy=(_fw / 2.0, _fh / 2.0), radius_px=_cr)
                # 门槛必须**高**: 中心这一块先跑, 只要分数够就直接采信。门槛太低
                # 就会让一个"帧心附近 0.6 分的假图标"顶掉"角落里 0.95 分的真图标"
                # —— 位置/朝向一起错, 表现就是回放时角色**画龙**、或者干脆原地打转。
                # 0.72 是"轮廓确实像"的水平; 达不到就老实放开整帧 (多花 0.4 秒)。
                if not _picks or float(_picks[0][3]) < _f(
                        self.st, "icon360_center_min_score", 0.72):
                    _picks = self.ic.locate_top(frame_bgr, want=_want)
                _seen = []
                for (_fx, _fy, _deg, _sc) in _picks:
                    if any(math.hypot(_fx - _o[0], _fy - _o[1]) < tw * 0.5
                           for _o in _seen):
                        continue
                    _seen.append((_fx, _fy))
                    peaks.append((float(_sc),
                                  int(round(_fx - tw / 2.0)),
                                  int(round(_fy - th / 2.0))))
            else:
                for deg in range(0, 360, max(2, int(self.ic.coarse))):
                    t, _m = self.ic._rotated(float(deg))
                    sc = cv2.matchTemplate(gp, t, cv2.TM_CCOEFF_NORMED)
                    sc = np.nan_to_num(sc, nan=-1.0, posinf=-1.0, neginf=-1.0)
                    tmp = sc.copy()
                    for _k in range(2):             # 每个角度取前两个峰
                        _mn, mx, _mnl, mxl = cv2.minMaxLoc(tmp)
                        if mx < 0.10:
                            break
                        peaks.append((float(mx), int(mxl[0]), int(mxl[1])))
                        y0 = max(0, mxl[1] - th // 2)
                        y1 = min(tmp.shape[0], mxl[1] + th // 2 + 1)
                        x0 = max(0, mxl[0] - tw // 2)
                        x1 = min(tmp.shape[1], mxl[0] + tw // 2 + 1)
                        tmp[y0:y1, x0:x1] = -1.0
            if not peaks:
                return None
            peaks.sort(key=lambda p: -p[0])
            hits = []
            seen = []
            tried = 0
            for (_sc, px, py) in peaks:
                if tried >= int(_f(self.st, "icon_search_cands", 12)):
                    break
                cx = float(px) + tw / 2.0
                cy = float(py) + th / 2.0
                # 已经试过的位置附近就跳过 (相邻角度的同一个峰)
                if any(math.hypot(cx - o[0], cy - o[1]) < tw * 0.5
                       for o in seen):
                    continue
                tried += 1
                seen.append((cx, cy))
                h = self.ic.locate(frame_bgr, prior_xy=(cx, cy),
                                   radius_px=int(max(12, min(tw, th) * 0.8)))
                if h is None:
                    continue
                _cok = self._color_ok(frame_bgr, (h[0], h[1]))
                if not _cok:
                    self.color_rejects += 1
                hits.append((float(h[3]), bool(_cok), h))
            if not hits:
                return None
            # 分数最高的那个, 作为"没找到图标"时的诊断依据
            self.last_best_score = max(t[0] for t in hits)
            # ══ **模板很小的时候: 必须"只此一处"才认** ═══════════════════════
            # 掩膜只有几十个像素的模板 (10x11 -> 46 像素) 在整帧里往往**到处都**
            # 能拿 0.95 分: 实测一张真实小地图上 Top3 是 0.974/0.968/0.968, 而
            # 真正的箭头那里只有 0.62 —— 也就是说"最高分"根本不是它。这正是现场
            # 那张红叉(通道说在这儿)与黄叉(真位置)差着上百像素的来历。
            #
            # 判据: 冠军与"离它足够远的第二名"之间的分差。差得少 = 这一帧有好几处
            # 一样说得通 = **宁可说没抓到** (位置会退回上一拍偏移/框心 —— 小地图
            # 以角色为中心时框心就是对的), 也不给一个自信的错位置。
            try:
                _best = max(hits, key=lambda t: t[0])
                _sep = 1.5 * float(max(tw, th))
                _rival = -1.0
                for _t in hits:
                    if _t is _best:
                        continue
                    if math.hypot(float(_t[2][0]) - float(_best[2][0]),
                                  float(_t[2][1]) - float(_best[2][1])) >= _sep:
                        _rival = max(_rival, float(_t[0]))
                _need = _f(self.st, "icon_small_margin", 0.08)
                if (bool(getattr(self, "small_tpl", False)) and _rival >= 0.0
                        and (float(_best[0]) - _rival) < _need):
                    self.ambig_rejects += 1
                    self.why = ("图标模板很小 (%dx%d, 掩膜 %.0f 像素): 这一帧有好几处"
                                "一样像 (%.2f 与 %.2f 分), 分不出哪个是真的 —— "
                                "**先说没抓到**, 位置退回上一拍偏移/框心。要根治请"
                                "在 ③ 页重新抠一张**带颜色**的图标 (颜色是这种小图标"
                                "最强的线索), 或者把捕捉框收成紧贴小地图"
                                % (self.tpl_w, self.tpl_h,
                                   float(getattr(self, "tpl_px", 0.0) or 0.0),
                                   float(_best[0]), _rival))
                    return None
            except Exception:
                pass
            _ok = [t for t in hits if t[1]]
            if _ok:
                return max(_ok, key=lambda t: t[0])[2]
            # **一个候选都没过颜色门**: 只有在**冷启动** (既没有上一拍的图标位置,
            # 也没有上一拍的朝向) 时才退用分数最高的那个。理由: 颜色门是"在多个
            # 候选里挑"的判据 (真箭头 0.43 / 黄旗子 0.29), 一个都没过门更可能是
            # 这张小地图的底色/明暗让平均色偏了; 而冷启动时没有任何先验可依,
            # "整帧认输"就等于 ③ 页/预览直接说"没找到图标"(现场就是这么报的)。
            # **跟踪/重捕获这一路不许这么干**: 那里有上一拍的位置可对照, 认错一个
            # 假目标的代价是位置跳到几十上百像素外 (实测 56px, 一路乱走)。
            if self._last_good_xy is not None or self.heading is not None:
                return None
            self.color_soft_used += 1
            return max(hits, key=lambda t: t[0])[2]
        except Exception as exc:
            self.log("图标全画面搜索异常: %r" % (exc,))
            return None

    # ------------------------------------------------------------------
    def lost_seconds(self, t: float) -> float:
        """距上一次抓到图标的秒数; **从来没抓到过**返回 -1 (那是"没有图标通道",
        不是"刚丢", 两者要分开处理: 前者只能开环走, 后者必须停下来)。"""
        if self.last_hit_t is None:
            return -1.0
        return max(0.0, float(t) - float(self.last_hit_t))

    # ------------------------------------------------------------------
    def forget_prior(self):
        """忘掉上一拍的读数 -> 下一帧**冷启动** (全画面重搜 + 宽容档颜色门)。

        起步阶段专用: 那几帧里只要有一帧认到一个假图标, 后面每一帧都会"带着错
        先验去找", 而颜色门的宽容档只对冷启动开放 —— 结果是后面几帧全部白给。
        把先验清掉, 每一帧都有机会从零认出真图标 (代价是下一帧走一次全画面搜索,
        起步阶段一次性, 可以接受)。
        """
        self.xy = None
        self.heading = None
        self._last_good_xy = None
        self._off_vel = None
        self._miss = 0

    def _gate(self, th: float, sc: float, dt: float):
        """这一帧的朝向读数可不可信。返回 (ok, 原因)。

        带先验的局部搜索**偶尔会给一个完全错误的角度**: 图标只有二十几个像素,
        窗口里的路面边缘/网格线在某个角度上与它更"像", 粗搜就把那个角度挑走了,
        而精修只在它附近 ±5° 里找, 于是错得很稳定 —— 分数 0.5 左右, 看着不像
        失败, 但比正确解低一大截。这种读数如果被采信, 控制器会按一个假朝向去转,
        而且越转越偏 (现场就是"角色莫名其妙地原地打转")。

        两道门, 缺一不可:
          * **分数门**: 明显低于最近被接受的那些读数 (相对判据, 而不是固定阈值 ——
            不同游戏、不同图标、不同地图清晰度下, 正常分数差得很远);
          * **物理门**: 一个采样间隔里转过的角度不可能超过"最大角速度 × 间隔"。
            这一条同时挡住了 ±180° 之类的镜像解。
        """
        if self.heading is None:
            return True, ""
        d = abs(ang_diff(float(th), self.heading))
        allow = math.radians(45.0) + math.radians(720.0) * max(0.0, float(dt))
        if d > allow:
            return False, "角度跳变 %.0f°" % math.degrees(d)
        # **分数门这一档由匹配器自己定** —— 它最清楚自己那把尺子的量程。
        # 旧通道 (梯度方向余弦) 干净帧 0.43 上下, 遮挡帧 0.35, 相对门 0.70 合理;
        # 新通道 (掩膜内相关) 干净帧就顶到 0.99, 而"图标被压掉一半"是 0.6 ——
        # 同样一个 0.70 相对门会把一半遮挡帧全否掉 (实测跟踪召回 31% vs 50%),
        # 而新通道**根本不存在**这道门要防的那个故障 (粗扫与精修是同一个度量,
        # 没有"粗扫挑错、精修救不回来"这回事; 分数不够已经由 min_score 挡住)。
        # 所以新通道把这一档报成 0 = 关掉, 旧通道仍是 0.70。
        _frac = _f(self.st, "icon_gate_score_frac", 0.70)
        try:
            _own = getattr(self.ic, "gate_score_frac", None)
        except Exception:
            _own = None
        if _own is not None:
            _frac = float(_own)
        if (_frac > 0.0 and self._good_score > 0.55
                and float(sc) < _frac * self._good_score):
            return False, "分数偏低 %.2f (正常 %.2f)" % (float(sc), self._good_score)
        return True, ""

    def _score_near(self, frame_bgr, x: float, y: float):
        """在 (x, y) 附近用当前朝向先验打一次分 —— "老位置在**这一帧**里有多像"。

        这是偏移迟滞的基准分: 拿它比, 而不是拿"最近接受过的那次分数"(那是过去
        的帧)。人真走了的话老位置已经没有图标, 这里会返回很低的分, 于是新位置
        稳稳赢下来 —— 迟滞不会把人锁死在旧位置。
        """
        try:
            if self.ic is None or frame_bgr is None:
                return None
            h = self.ic.locate(frame_bgr, prior_xy=(float(x), float(y)),
                               prior=self.heading,
                               search_deg=_f(self.st, "icon_track_deg", 60.0),
                               radius_px=4)
            return float(h[3]) if h is not None else 0.0
        except Exception:
            return None

    def _hold_if_unproven(self, hit, frame_bgr=None):
        """偏离"上一拍偏移 + 它自己的速度"太远、又拿不出分数优势 -> 不信这次命中。

        现场故障的形状: 角色图标压在 NPC 图标 / 地名文字上时, 匹配会认到**别的
        东西** —— 跟踪时是顺着它一帧挪几像素地滑走 (渐变, "跳变门"抓不到),
        丢帧之后的全画面重捕获则是直接跳到它上面, 位置一下偏掉几十上百像素。
        判据是物理常识: 图标相对帧心的偏移**变化很慢** (只有走到地图边缘、地图
        不再滚动时才变), 而且那时它是**连续**的 —— 所以偏离预测超过
        icon_offset_hold_px 又拿不出分数优势的, 不是它。整次命中作废, 由重捕获
        或丢失处理接手。icon_offset_hold_px = 0 可以整条关掉。
        """
        if hit is None or self._last_good_xy is None:
            return hit
        try:
            _hold = _f(self.st, "icon_offset_hold_px", 6.0)
            if _hold <= 0.0:
                return hit
            _px, _py = float(self._last_good_xy[0]), float(self._last_good_xy[1])
            if self._off_vel is not None:
                _px += float(self._off_vel[0])
                _py += float(self._off_vel[1])
            if math.hypot(float(hit[0]) - _px,
                          float(hit[1]) - _py) <= _hold:
                return hit
            _margin = _f(self.st, "icon_offset_hold_margin", 0.05)
            _prev_sc = float(getattr(self, "_good_score", 0.0) or 0.0)
            if frame_bgr is not None:
                _s = self._score_near(frame_bgr, _px, _py)
                if _s is not None:
                    _prev_sc = float(_s)
            if float(hit[3]) < _prev_sc + _margin:
                self.hold_used += 1
                return None  # A rejected position cannot supply a trustworthy heading either.
        except Exception:
            pass
        return hit

    # 模板至少得占捕捉框这么大一块 —— **这条只用于写日志/给界面看了**。
    # 它曾经是一道硬门 (占比小于它就 return None, 一帧都不匹配), 而"占框比例"
    # 只是个代理量: 捕捉框画大一圈, 同一个图标占比就掉一半, 匹配难度一点没变。
    # 现场那张 10x11 的 2D 图标 (捕捉框 146x141 -> 0.5%) 就是这么被整条否掉的。
    TPL_MIN_FRAC = 0.015
    # **真正的判据是"模板自己有多少像素"**: 掩膜只有几十个像素时, 带掩膜的
    # 归一化相关确实不稳 (实测: 认到旁边的空地, 0.97 分)。处置不是认输, 而是
    # **把模板放大若干倍再匹配** (见 __init__ 里的 tpl_upscale) —— 46 像素放大
    # 3 倍就是 414 个像素, 相关立刻有了意义, 而且这一步几乎不花钱。
    TPL_MIN_PX = 220.0

    def _find_by_color(self, frame_bgr):
        """**按颜色**找图标 —— 模板太小 (相关已经退化) 时的那条兜底。

        为什么需要它: 不少游戏 (Albion 就是) 小地图上的箭头**本来就只有 12x12**,
        而 12x12 的掩膜相关会退化成比亮度 —— 实测在真实小地图上认到黑树林 (0.77),
        真箭头反而没赢。于是引擎只能整帧认输、退回框心, 界面上永远显示"没找到
        角色图标", 而用户盯着屏幕看: 那个箭头清清楚楚就在那儿。

        而"清楚"这件事**用颜色最好使**: 整张小地图里通常只有它是那种饱和的橙黄色
        (实测: 一帧 142x136 里只有 41 个像素符合, 质心离真值 1.7 像素)。
        所以这里用模板自己的平均色 (颜色门本来就算好了这一项) 去圈色斑, 取质心。
        只在"模板太小"这一档用: 尺寸正常时相关更准 (它还能给朝向)。
        """
        try:
            m = self._tpl_mask
            mean = self._tpl_mean
            if m is None or mean is None or frame_bgr is None:
                return None
            need = float(m.sum())
            if need < 8.0:
                return None
            tol = max(14.0, _f(self.st, "icon_color_tol", 95.0) * 0.6)
            best = color_centroid(frame_bgr, m, mean, tol)
            if best is None:
                return None
            self.color_soft_used += 1
            # 把通道自己的状态一起更新: 下一帧的跟踪/偏移迟滞都要用 (返回一个
            # 位置却不记下来, 下一帧就当成"从没认到"从头找 —— 又回到歧义里)。
            try:
                self.xy = (float(best[1]), float(best[2]))
                self._last_good_xy = self.xy
                self.score = 0.60
            except Exception:
                pass
            if not getattr(self, "_color_logged", False):
                self._color_logged = True
                self.log("图标模板太小 -> **按颜色找图标** (色斑 %.0f 像素, 模板掩膜 "
                         "%.0f 像素): 这种尺寸的相关不可靠, 颜色可靠得多"
                         % (best[3], need))
            return {"xy": (best[1], best[2]), "heading": None,
                    "score": 0.60, "by_color": True}
        except Exception:
            return None

    # ------------------------------------------------------------------
    # YOLO 通道: 位置由模型给, 朝向尽量由模板/颜色解
    # ------------------------------------------------------------------
    def _yolo_hit(self, frame_bgr):
        """跑一次 YOLO -> (x, y, heading, score, 框宽, 框高); 没有就 None。

        位置用**框心**。框比真图标大一圈 (模型框的是整个图标 + 一点背景), 但
        框心与图标中心是同一个点 —— 引擎要的正是"图标在哪", 所以够用。

        朝向不在这里定: 有跟踪先验时先拿模板解一次 (那是最准的), 解不出来再
        退到颜色质心; 两条都不行就 heading=None (位置照用)。
        """
        if self.yolo is None or frame_bgr is None:
            return None
        prior = None
        try:
            if self._last_good_xy is not None:
                px, py = float(self._last_good_xy[0]), float(self._last_good_xy[1])
                if self._off_vel is not None:
                    px += float(self._off_vel[0])
                    py += float(self._off_vel[1])
                prior = (px, py)
            elif self.xy is not None:
                prior = (float(self.xy[0]), float(self.xy[1]))
        except Exception:
            prior = None
        try:
            got = self.yolo.find(frame_bgr, prior_xy=prior)
        except Exception as exc:
            self.yolo_note = "推理异常: %r" % (exc,)
            return None
        if got is None:
            return None
        x, y, sc, bw, bh = got
        if prior is None:
            # 第一帧 / 重捕获: 上一拍没有位置, 就在**整帧**里找一次 (YOLO 本来
            # 就是全帧检测器, 这一步是它的主场)。
            try:
                got_full = self.yolo.find(frame_bgr, prior_xy=None)
            except Exception:
                got_full = None
            if got_full is not None and float(got_full[2]) >= float(sc):
                x, y, sc, bw, bh = got_full
        th, src = self._yolo_heading(frame_bgr, x, y, bw, bh)
        self.yolo_last_score = float(sc)
        self.yolo_heading_src = src
        return (float(x), float(y), th, float(sc), float(bw), float(bh))

    def _heading_near(self, frame_bgr, x: float, y: float,
                      bw: float = 0.0, bh: float = 0.0):
        """在**已知位置附近**解一个朝向 -> (heading 或 None, 来源说明)。

        位置由调用方给: YOLO 的框心, 或者「模板太小」那条路按颜色找到的色斑。
        本函数只回答"它朝哪儿", 两条来源从可信到兜底:

          1) **模板局部匹配** —— 朝向的唯一严格来源。只看目标外扩一圈那一小块
             (全画面搜一次上百毫秒, 而位置已经把答案圈出来了); 分数量纲与通道
             自己的 min_score 是同一把尺子, 所以门限直接用它。
          2) **颜色质心方向** —— "图标朝正北抠的模板"这件事让色斑质心**变成了
             朝向**: 掩膜内的像素在图标上的分布是固定的 (箭头尖 = 正北), 于是
             "色斑质心相对图标中心的方向"就是角色相对正北的转角。十几像素的
             图标上, 颜色比梯度稳。

        **为什么必须有这条口子**: 位置可以由颜色/YOLO 给, 但 3D 的转向环**只能**
        靠朝向 —— 没有朝向就退回"开环直走" (现场: "开始回放就一路朝前, 不转向")。
        所以只要位置有了, 朝向就要尽力解出来, 而不是留个 None 交差。
        """
        try:
            if float(bw) > 0.0 and float(bh) > 0.0:
                _bw, _bh = float(bw), float(bh)
            else:
                # 没给框 (按颜色找到的位置): 用模板自己的尺寸当框 —— 小图标的
                # 局部窗口本来就该按它来开, 给 0 会把窗口开成 12x12, 模板都放不下。
                _m = self._tpl_mask
                _bw, _bh = ((float(_m.shape[1]), float(_m.shape[0]))
                            if _m is not None else (0.0, 0.0))
        except Exception:
            _bw = _bh = 0.0
        # ---- 1) 模板局部匹配: **朝向的唯一严格来源** ----
        try:
            if self.ic is not None and self._tpl_bgr is not None:
                _pad = max(6, int(max(_bw, _bh) * 0.6))
                _x0 = max(0, int(float(x) - _bw / 2.0 - _pad))
                _y0 = max(0, int(float(y) - _bh / 2.0 - _pad))
                _x1 = min(int(frame_bgr.shape[1]),
                          int(float(x) + _bw / 2.0 + _pad))
                _y1 = min(int(frame_bgr.shape[0]),
                          int(float(y) + _bh / 2.0 + _pad))
                if _x1 - _x0 >= 6 and _y1 - _y0 >= 6:
                    patch = np.ascontiguousarray(frame_bgr[_y0:_y1, _x0:_x1])
                    _rad = max(3, int(max(_bw, _bh) * 1.2))
                    hit = self.ic.locate(
                        patch,
                        prior_xy=(float(x) - _x0, float(y) - _y0),
                        prior=self.heading,
                        search_deg=_f(self.st, "icon_track_deg", 60.0),
                        radius_px=_rad)
                    _min_sc = _f(self.st, "icon_min_score", 0.30)
                    if hit is not None and float(hit[3]) >= _min_sc:
                        return (core.wrap_angle(float(hit[2])), "模板")
        except Exception:
            pass
        # ---- 2) 颜色质心方向: 没有模板解时的兜底朝向 ----
        # "图标朝正北抠的模板"这件事让颜色质心**变成了朝向**: 模板掩膜内的像素在
        # 图标上的分布是固定的 (箭头尖 = 正北), 于是"掩膜内像素相对图标中心的质心
        # 方向"就是角色相对正北的转角。与 IconHeading 用梯度算的是同一个量, 只是
        # 这里用色斑算 (十几像素的图标上, 颜色比梯度稳)。
        try:
            m, mean = self._tpl_mask, self._tpl_mean
            if m is not None and mean is not None:
                _pad = max(4, int(max(_bw, _bh) * 0.35))
                _x0 = max(0, int(float(x) - _bw / 2.0 - _pad))
                _y0 = max(0, int(float(y) - _bh / 2.0 - _pad))
                _x1 = min(int(frame_bgr.shape[1]),
                          int(float(x) + _bw / 2.0 + _pad))
                _y1 = min(int(frame_bgr.shape[0]),
                          int(float(y) + _bh / 2.0 + _pad))
                if _x1 - _x0 >= 6 and _y1 - _y0 >= 6:
                    patch = np.ascontiguousarray(frame_bgr[_y0:_y1, _x0:_x1])
                    tol = max(14.0, _f(self.st, "icon_color_tol", 95.0))
                    got = color_centroid(patch, m, mean, tol)
                    if got is not None:
                        _cx = float(got[1]) + _x0
                        _cy = float(got[2]) + _y0
                        _dx = _cx - float(x)
                        _dy = _cy - float(y)
                        if math.hypot(_dx, _dy) >= 1.0:
                            return (core.wrap_angle(bearing_of(_dx, _dy)), "颜色")
        except Exception:
            pass
        return (None, "")

    def _yolo_heading(self, frame_bgr, x, y, bw, bh):
        """在 YOLO 给的框附近解一个朝向 -> (heading 或 None, 来源说明)。"""
        return self._heading_near(frame_bgr, x, y, bw, bh)

    def update(self, frame_bgr, t: float):
        """返回 dict(xy, heading, score) 或 None (这一帧没抓到)。"""
        if not self.ok or frame_bgr is None:
            return None
        # ══ **模板很小: 降级 + 自动放大, 不再一票否决** ═══════════════════
        # 带掩膜的归一化相关在**模板只覆盖几十个像素**时确实不稳: 现场实测过
        # 模板 11x10 的通道认到旁边的空地(分数 0.97), 角色位置被推偏 20~26 图素。
        # 当时的处置是"这一帧说没抓到" —— 位置退回捕捉框中心, 并在日志里说明。
        #
        # 但那条处置**把整条通道掐死了**: 这一类图标(2D 俯视游戏的箭头本来就只有
        # 10x11)永远进不了相关那一步, 界面上于是永远写着"没找到角色图标", 而用户
        # 盯着屏幕看, 那个箭头清清楚楚就在那儿。同理, 判据用"占捕捉框的比例"也
        # 不对: 捕捉框画大一圈, 占比掉一半, 匹配难度一点没变。
        #
        # 现在的处置: 构造时就按**模板自己的像素数**决定要不要放大
        # (TPL_MIN_PX / __init__ 里的 icon360_upscale), 匹配照常跑, 门限/颜色门/
        # 偏移迟滞一个不少; 真的匹配不上时再走"按颜色"-> YOLO -> 退回框心。
        # 这一段只负责**把话说清楚**, 不再 return。
        _th = _tw = 0
        try:
            _m, _b = self._tpl_mask, self._tpl_bgr
            if _m is not None:
                _th, _tw = int(_m.shape[0]), int(_m.shape[1])
            elif _b is not None:
                _th, _tw = int(_b.shape[0]), int(_b.shape[1])
            if bool(getattr(self, "small_tpl", False)) and _th > 0 and _tw > 0:
                _fh, _fw = frame_bgr.shape[:2]
                _frac = (_th * _tw) / float(max(1, _fh * _fw))
                self.degenerate = True
                self.why = ("图标模板很小 (%dx%d, 只占捕捉框的 %.1f%%, 掩膜 %.0f "
                            "像素) —— 这个尺寸做相关时**好几个地方都能拿一样高的"
                            "分**, 所以只有「只此一处」时才采信; 分不出来就说没抓到 "
                            "(位置退回上一拍偏移/框心 —— 小地图以角色为中心时框心"
                            "就是对的)。要根治请在 ③ 页重新抠一张**带颜色**的图标: "
                            "颜色是这种小图标最强的线索"
                            % (_tw, _th, 100.0 * _frac,
                               float(getattr(self, "tpl_px", 0.0) or 0.0)))
                if not getattr(self, "_deg_logged", False):
                    self._deg_logged = True
                    self.log(
                        "图标模板很小 (%dx%d, 在 %dx%d 的捕捉框里只占 %.1f%%, 掩膜 "
                        "%.0f 像素): 这个尺寸的相关**分不出真假** (实测同一张小地图上"
                        "真箭头 0.62, 而别处三处都是 0.96~0.97)。所以: 仍然照常"
                        "匹配 (不再「一票否决」), 但加了一道**唯一性门** —— 冠军与"
                        "远处的第二名分差不够就判「这一帧没抓到」, 位置退回上一拍"
                        "偏移/框心, 而不是自信地给一个错位置。要根治请重抠一张"
                        "**带颜色**的图标 (颜色是这个尺寸上唯一的强线索), 或把捕捉框"
                        "收成紧贴小地图 (让图标占比变大)。"
                        % (_tw, _th, _fw, _fh, 100.0 * _frac,
                           float(getattr(self, "tpl_px", 0.0) or 0.0)))
        except Exception:
            pass
        dt = 0.1 if self.last_t is None else max(1e-3, float(t) - self.last_t)
        hit = None
        _from_full = False
        # ══ YOLO 先给位置 (填了模型才有) ═════════════════════════════════════
        # 它替代的是"位置从哪来"这一件事, 后面的门限/颜色门/偏移迟滞照旧参与
        # —— 那些防的是"位置跳走", 与位置是谁给的无关。朝向用模板解的, 分数量纲
        # 与模板通道一致, 所以 _gate 的分数门对它也成立。
        _from_yolo = False
        _hit_y = self._yolo_hit(frame_bgr)
        if _hit_y is not None:
            self.yolo_uses += 1
            _from_yolo = True
            # 朝向是 None 时**必须传 None**: 下游把 None 读成"这一拍没有朝向",
            # 而 0.0 会被读成"角色正朝北" —— 那会让 3D 的转向环朝一个假方向转。
            hit = (float(_hit_y[0]), float(_hit_y[1]),
                   _hit_y[2] if _hit_y[2] is not None else None,
                   float(_hit_y[3]))
            # 角度门只在**模板解出了朝向**时才判: 没有朝向 (位置-only) 时
            # 0.0 是占位符, 拿它去过门只会把好位置扔了。
            if _hit_y[2] is not None and not self._gate(hit[2], hit[3], dt)[0]:
                # 朝向跳变太大 (镜像解一类): 这一拍**连位置一起不要**, 退回下面
                # 模板跟踪那一路复算一次 —— 两条通道同源同帧, 谁的结果都行,
                # 关键是别让一个坏角度把位置也带偏。
                hit = None
        if hit is None and self.heading is not None and self.xy is not None:
            try:
                _kw = {}
                if self.bank:
                    # 360° 图标库这条路: 上一拍的图标位置就是个很强的线索, 只把
                    # **空间**窗口收在它附近 —— **角度仍然 360 张全比** (收角度才是
                    # 这一套要消灭的东西)。全画面 × 360 要一百多毫秒, 而控制节拍
                    # 只有 50ms, 不收空间窗口就没法实时。
                    _kw["radius_px"] = max(
                        2, int(_i(self.st, "icon360_track_radius", 16)))
                hit = self.ic.locate(
                    frame_bgr, prior_xy=self.xy, prior=self.heading,
                    search_deg=_f(self.st, "icon_track_deg", 60.0), **_kw)
            except Exception:
                hit = None
            if hit is not None and not self._gate(hit[2], hit[3], dt)[0]:
                hit = None          # 先验解不可信 -> 下面走全画面重捕获
        # **颜色门不审 YOLO 的位置**: 那道门的前提是"模板就是它本人"(颜色是同一只
        # 图标的颜色), 而 YOLO 是学出来的检测器 —— 图标换皮以后模板颜色早就不对了,
        # 拿旧颜色去否掉一个正确的位置, 正是这条通道要解决的问题本身。朝向仍然照审。
        if hit is not None and not _from_yolo \
                and not self._color_ok(frame_bgr, (hit[0], hit[1])):
            self.color_rejects += 1
            # 跟踪这一路给一次**宽容档**的机会: 分数不低于最近接受的读数, 只是颜色
            # 偏了 —— 那多半是小地图底色变了, 不该把角色位置整个丢掉。
            _soft = bool(self._good_score > 1e-6
                         and float(hit[3]) >= 0.95 * self._good_score
                         and self._color_ok(frame_bgr, (hit[0], hit[1]), soft=True))
            if not _soft:
                # **重叠时的最后一道慈悲**: 命中就落在上一拍的位置上 (偏移没变)、
                # 分数也没比最近接受的水平差多少 —— 那多半是"图标上压了别的东西"
                # (NPC/商人图标、路标、地名文字) 把颜色带偏了, 而不是认错了对象。
                # 认错的代价是位置跳到几十像素外; 而在原位继续用旧偏移的代价几乎
                # 是零 —— 朝向另有 _gate 把关。少了这一条, 图标一被压住就"丢帧",
                # 丢够几帧就去做全画面重捕获, 那才是"位置跑到别处"的起点。
                _near_prev = False
                try:
                    if self._last_good_xy is not None:
                        _px, _py = float(self._last_good_xy[0]), float(self._last_good_xy[1])
                        if self._off_vel is not None:
                            _px += float(self._off_vel[0])
                            _py += float(self._off_vel[1])
                        _lim = max(2.0, _f(self.st, "icon_offset_hold_px", 6.0))
                        _near_prev = math.hypot(float(hit[0]) - _px,
                                                float(hit[1]) - _py) <= _lim
                except Exception:
                    _near_prev = False
                _sc_ok = float(hit[3]) >= 0.85 * float(
                    getattr(self, "_good_score", 0.0) or 0.0)
                if not (_near_prev and _sc_ok):
                    hit = None              # 颜色差得离谱 -> 当这一拍没抓到
                else:
                    self.color_soft_used += 1
        hit = self._hold_if_unproven(hit)
        if hit is None:
            # 全画面多候选搜索一次要一百多毫秒 —— 只在"第一帧"和"连续丢失"时做,
            # 而且**限流**: 一直找不回来时不能每拍都跑一遍, 否则回放直接卡成幻灯片。
            # 限流用**调用方给的 t**, 不用 time.monotonic(): 引擎的那条时间轴
            # 才是"过了多久"的唯一依据 (离线自检里 t 是仿真时间, 用真实时钟会
            # 把一整段仿真挡在限流窗口外, 表现为"朝向突然没了").
            now = float(t)
            if now - float(getattr(self, "_last_full", -1e9)) >= 0.50:
                self._last_full = now
                hit = self._full_search(frame_bgr)
                _from_full = hit is not None
                if hit is not None and not self._gate(hit[2], hit[3], dt)[0]:
                    hit = None
                # **重捕获也要过"偏移"这一关** —— 现场就是这一步把位置甩到
                # 几十上百像素外的: 图标压在 NPC 图标/地名文字上 -> 跟踪丢几帧
                # -> 全画面重捕获捞到另一个轮廓相似的东西 -> 位置直接跳走。
                # 而且比的是"老位置在**这一帧**里的分数": 人真走了的话那里已经
                # 没有图标, 分数会塌下去, 新位置自然赢 —— 传送/读图照样认得出。
                hit = self._hold_if_unproven(hit, frame_bgr)
        if hit is None and bool(getattr(self, "small_tpl", False)):
            # ══ 模板很小: **最后一条兜底 —— 按颜色找** ═══════════════════════
            # 顺序要紧: 相关通道 (模板已自动放大) 排第一, 颜色只在它真没找到时
            # 才出手。以前颜色排在最前面, 于是"颜色那条路一旦失手就整帧认输",
            # 相关明明能算却一次都不跑 —— 2D 那张 10x11 的灰度模板就是这样每帧
            # 都失败 (灰度模板连颜色都没有, 颜色兜底注定找不到)。
            _byc = self._find_by_color(frame_bgr)
            if _byc is not None:
                self.why = ("图标模板很小 (%dx%d), 相关没找到, 已**按颜色**找到"
                            "图标 (色斑)" % (self.tpl_w, self.tpl_h))
                # ══ **位置有了还不够: 朝向必须一起解出来** ══════════════════
                # 这条兜底原来只给位置 (heading=None), 于是 3D 那一场在引擎侧看到
                # 的是"没有朝向通道" -> PathFollower 走"开环直走"那条退路:
                # **路线照画、角色一路朝前, 不转向** (现场: 开始回放就直接朝前走)。
                # 位置已经由颜色定住了 (可信), 这里要的只是角度: 模板局部匹配 ->
                # 颜色质心方向, 两条都不动位置。
                _byc["heading"] = None
                try:
                    _th_h, _src_h = self._heading_near(
                        frame_bgr, float(_byc["xy"][0]), float(_byc["xy"][1]))
                    if _th_h is not None:
                        _byc["heading"] = _th_h
                        self.why += " / 朝向来自%s" % (_src_h or "?")
                    else:
                        self.why += " / **这一拍没解出朝向**"
                except Exception:
                    pass
                self._smooth_heading(_byc.get("heading"), t)
                self._miss = 0
                self.last_hit_t = float(t)
                self._last_good_xy = (float(_byc["xy"][0]), float(_byc["xy"][1]))
                _byc["why"] = self.why
                return _byc
        if hit is None:
            self._miss += 1
            self.rejects += 1
            if self._miss >= 3:
                # 连续几帧都不合格 -> 位置/朝向先验已经不可信, 下一次放开全画面。
                self.xy = None
                self.heading = None
                self._good_score = 0.0
            return None
        # 朝向可能是 None (YOLO 只给位置、模板又解不出角度) —— 不许 float(None),
        # 也不许退成 0.0 (0.0 会被下游读成"正朝北", 转向环就会朝假方向转)。
        x, y = float(hit[0]), float(hit[1])
        th = None if hit[2] is None else float(hit[2])
        sc = float(hit[3])
        # **重捕获要过"偏移一致性"这一关**: 全画面搜索偶尔会捞到另一个轮廓相似
        # 的东西 (实测: 图标被拿走的那些帧里, 搜到一个 0.44 分的假目标, 位置偏了
        # 77px —— 引擎照着它算位置, 角色就"乱走", 现场正是"在有些位置经常乱走,
        # 起点和真实位置完全不在一个地方")。
        # 判据是小地图的物理常识: 图标相对帧心的偏移**变化很慢**, 隔着大半屏的
        # "重捕获"不是它。跟踪一路 (带先验) 不受这条限制 —— 那里位置本来就连续。
        if _from_full and self._last_good_xy is not None:
            try:
                _h, _w = int(frame_bgr.shape[0]), int(frame_bgr.shape[1])
                _tol = max(8.0, _f(self.st, "icon_reacquire_tol_frac", 0.18)
                           * float(min(_h, _w)))
                if math.hypot(x - self._last_good_xy[0],
                              y - self._last_good_xy[1]) > _tol:
                    self.rejects += 1
                    self.reacquire_rejects += 1
                    self._miss += 1
                    return None
            except Exception:
                pass
        self._miss = 0
        self.last_hit_t = float(t)
        try:
            if self._last_good_xy is not None:
                _dx = x - float(self._last_good_xy[0])
                _dy = y - float(self._last_good_xy[1])
                _ov = self._off_vel
                self._off_vel = ((_dx, _dy) if _ov is None
                                 else (_ov[0] + (_dx - _ov[0]) * 0.5,
                                       _ov[1] + (_dy - _ov[1]) * 0.5))
        except Exception:
            self._off_vel = None
        self._last_good_xy = (x, y)
        self._good_score = (sc if self._good_score <= 1e-6
                            else self._good_score + (sc - self._good_score) * 0.20)
        self.xy = (x, y)
        self.score = sc
        self._smooth_heading(th, t)
        return {"xy": self.xy, "heading": self.heading, "score": sc}

    def _smooth_heading(self, th, t: float):
        """把这一拍的朝向读数并进通道状态 (平滑 + 角速度), 返回并进后的朝向。

        **th 可能是 None** (YOLO/颜色只给位置, 模板又解不出朝向): 那时朝向保持
        "未知" —— 既不许 float(None), 也不许把 None 当成 0.0 记成"正朝北"
        (下游的转向环会照那个假方向转一整圈)。

        抽成函数是因为**"模板太小 -> 按颜色找图标"**那条路也要并朝向: 它原来只
        返回位置, 于是 3D 那一场永远没有朝向可用 (现场: 开始回放就一路朝前)。
        """
        prev = self.heading
        self._mouse_heading_t = t if th is not None else None
        if th is not None:
            if prev is None:
                # 原始读数落在 (-360°, 0°], 统一 wrap 到 (-180°, 180°] —— 后面
                # 所有角度差本来就会 wrap, 但留着两种量纲只会在日志与遥测里误读。
                self.heading = core.wrap_angle(th)
            else:
                k = clamp(_f(self.st, "icon_smooth", 0.45), 0.0, 1.0)
                if k <= 0.0:
                    self.heading = th
                else:
                    d = ang_diff(th, prev)
                    self.heading = core.wrap_angle(prev + d * (1.0 - k))
        if self.last_t is not None and t > self.last_t \
                and self.heading is not None:
            dt = t - self.last_t
            if dt > 1e-3:
                r = ang_diff(self.heading, prev if prev is not None
                             else self.heading) / dt
                self.rate += (r - self.rate) * 0.35
        self.last_t = t
        return self.heading
