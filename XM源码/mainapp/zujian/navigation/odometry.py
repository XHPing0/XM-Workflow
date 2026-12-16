"""Navigation odometry. See pathfinder_playback.py for compatibility imports."""
from __future__ import annotations
from .playback import (
    Callable, Optional, ang_diff, bearing_of, clamp, core, cv2, math, np,
)


NODATA_BLACK_MAX = 8


class MapFrame:
    """把一个 .pfz 解成寻路真正要用的东西。

    标定的语义 (来自 core.align_from_hit, 与「③ 地图编辑」页的手动对齐一致):
        实时像素 = rot2(地图x * scale, 地图y * scale, theta) + (ox, oy)
    录制拼接出来的老地图与小地图天然 1:1, 它没有 align_cfg, 用 map_origin 顶上:
        scale = 1, ox/oy = map_origin, theta = 0
    这样两种路线来源在引擎里走的是同一条换算 —— 引擎不需要知道 .pfz 是录出来的
    还是导入的。
    """

    def __init__(self, rec, log: Optional[Callable[[str], None]] = None):
        self.rec = rec
        self.log = log or (lambda _m: None)
        self.map_bgr = None
        self.map_gray = None
        self.map_w = 0
        self.map_h = 0
        self.block = None          # uint8 0/255: 障碍
        self.road = None           # uint8 0/255: 道路
        self.nodata = None         # uint8 0/255: 没生成地图的地方 (拼接画布的黑边)
        # 这局小地图是不是半透明的 (① 页勾选框)。None = 老 .pfz 没记过。
        self.transparent = None
        self._decode_map()
        self._decode_align()
        self._decode_transparency()
        self._decode_layers()
        self._decode_nodata()

    # ------------------------------------------------------------------
    def _decode_map(self):
        try:
            if getattr(self.rec, "map_png", None):
                buf = np.frombuffer(self.rec.map_png, dtype=np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                if img is not None and img.size:
                    self.map_bgr = img
        except Exception as exc:
            self.log("地图解码失败: %r" % (exc,))
        if self.map_bgr is None:
            return
        try:
            self.map_h, self.map_w = int(self.map_bgr.shape[0]), int(self.map_bgr.shape[1])
        except Exception:
            self.map_w = self.map_h = 0
        try:
            self.map_gray = cv2.cvtColor(self.map_bgr, cv2.COLOR_BGR2GRAY)
        except Exception:
            self.map_gray = None
        # 声明的尺寸与实际解码结果不符时以实际为准 (老文件里偶有 0)。
        try:
            if int(getattr(self.rec, "map_w", 0) or 0) != self.map_w:
                self.rec.map_w = self.map_w
            if int(getattr(self.rec, "map_h", 0) or 0) != self.map_h:
                self.rec.map_h = self.map_h
        except Exception:
            pass

    def _decode_transparency(self):
        """"小地图是半透明的"这个勾选随捕捉器配置一起存在 .pfz 里, 取出来。

        为什么回放要关心它: 半透明时实时帧里混着底层 3D 画面, 局部匹配必须走
        带通那条通道 (见 Localizer.MINI_BP_*), 否则分数会掉到门限以下。让用户
        在回放页再勾一次是能work的 —— 但没人会记得勾, 而代价是"回放整个瘫痪"。
        老 .pfz 没有这个键 -> None, 调用方按默认处理。
        """
        self.transparent = None
        try:
            cfg = dict(getattr(self.rec, "capture", None) or {})
            v = cfg.get("mini_transparent")
            if v is not None:
                self.transparent = bool(v)
        except Exception:
            self.transparent = None

    def _decode_align(self):
        cfg = dict(getattr(self.rec, "align_cfg", None) or {})
        try:
            s = float(cfg.get("scale") or 0.0)
        except Exception:
            s = 0.0
        if not (s > 0.03):
            org = list(getattr(self.rec, "map_origin", None) or [0.0, 0.0])
            try:
                cfg = {"scale": 1.0, "ox": float(org[0]), "oy": float(org[1]),
                       "theta": 0.0, "score": 1.0, "source": "map_origin"}
            except Exception:
                cfg = {"scale": 1.0, "ox": 0.0, "oy": 0.0, "theta": 0.0,
                       "score": 1.0, "source": "default"}
        else:
            cfg.setdefault("ox", 0.0)
            cfg.setdefault("oy", 0.0)
            cfg.setdefault("theta", 0.0)
            cfg.setdefault("score", 0.0)
            cfg["source"] = cfg.get("source") or "align_cfg"
        self.align = cfg
        self.scale = max(1e-3, float(cfg.get("scale", 1.0) or 1.0))
        self.theta = float(cfg.get("theta", 0.0) or 0.0)
        # **frame_rot**: "把实时小地图转到地图朝向"所需的旋转角 (cv2 约定)。
        #
        # 为什么要单独一个键, 而不是复用上面的 theta: theta 是**地图坐标 -> 实时
        # 坐标**的变换 (它要参与"图标偏移换回地图像素"那一步)。而这里这个是
        # **匹配前先把画面转正** —— 转正之后, 帧就已经是地图朝向了, 下游那一步
        # 不该再转一次。两件事混用一个键, 就会转两次 (而且只在非零时才错, 更难查)。
        #
        # 它从哪来: 拼接地图**自己带着一个角度误差**。录制时一边走一边转视角,
        # 拼接器的角度搜索窗在直行期会收窄, 真旋转被窗内"不转"的假峰吃掉,
        # 地图从此带着固定角度偏差延伸 (见 tools/pf_corner_sim.py 的「扩展角度
        # 偏差」)。实测坏例: 实时帧与地图差 4° 时, 0° 只能匹配到 0.12 分,
        # 转到 4° 是 0.41 分 —— 差着 3 倍, 而匹配器过去**从来不搜角度**
        # (locate_map_multiscale 里 theta 写死 0), 于是地图再对也永远匹配不上。
        self.frame_rot = float(cfg.get("frame_rot", 0.0) or 0.0)
        self.ox = float(cfg.get("ox", 0.0) or 0.0)
        self.oy = float(cfg.get("oy", 0.0) or 0.0)

    def _decode_layers(self):
        for attr, name in (("block", "block_png"), ("road", "road_png")):
            raw = getattr(self.rec, name, None)
            if not raw:
                continue
            try:
                buf = np.frombuffer(raw, dtype=np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
                if img is None:
                    continue
                if (img.shape[0], img.shape[1]) != (self.map_h, self.map_w):
                    img = cv2.resize(img, (self.map_w, self.map_h),
                                     interpolation=cv2.INTER_NEAREST)
                setattr(self, attr, (img > 127).astype(np.uint8) * 255)
            except Exception as exc:
                self.log("%s 解码失败: %r" % (name, exc))
    def _decode_nodata(self):
        """把**没生成地图的地方**(拼接画布上的黑边)当成障碍。

        拼接出来的大地图只是一块画布: 走过的地方才有画面, 没走到的地方是纯黑。
        规划器原来只认用户手画的障碍, 于是路线会**直接从这片黑里穿过去** ——
        现场就是"线从黑色区域划过去, 角色走到那儿根本没有路"。用户的要求:
        "和规避障碍物一样, 规避这部分"。

        判据用**纯黑**(见 NODATA_BLACK_MAX): 画布初始值就是 0, 而地图里真正的
        暗处是深灰而不是全 0, 两者能分开。

        合进 self.block 而不是另开一份掩膜, 是为了**让所有下游一起生效**:
        A* 的可通行掩膜、膨胀余量、可达面积统计、以及"起点/目标被围住"的诊断,
        用的都是这一个 block —— 分开存迟早会出现"规划绕开了、诊断没绕开"。
        """
        if self.map_bgr is None or np is None:
            return
        try:
            _nd = (self.map_bgr.max(axis=2) <= int(NODATA_BLACK_MAX))
            if not bool(_nd.any()):
                return
            self.nodata = (_nd.astype(np.uint8) * 255)
            if self.block is None:
                self.block = self.nodata.copy()
            else:
                self.block = np.maximum(self.block, self.nodata)
        except Exception as exc:
            self.log("未生成区域识别失败: %r" % (exc,))

    def nodata_ratio(self) -> float:
        """没生成地图的面积占比 (给界面如实说明用; 没有就是 0)。"""
        try:
            if self.nodata is None:
                return 0.0
            return float((self.nodata > 0).sum()) / float(self.nodata.size)
        except Exception:
            return 0.0

    # ------------------------------------------------------------------
    @property
    def ok(self) -> bool:
        return self.map_gray is not None and self.map_w > 8 and self.map_h > 8

    def map_to_live(self, mx: float, my: float):
        try:
            rx, ry = core.rot2(float(mx) * self.scale, float(my) * self.scale,
                               self.theta)
            return (rx + self.ox, ry + self.oy)
        except Exception:
            return None

    def live_to_map(self, lx: float, ly: float):
        try:
            rx, ry = core.rot2(float(lx) - self.ox, float(ly) - self.oy,
                               -self.theta)
            return (rx / self.scale, ry / self.scale)
        except Exception:
            return None

    def live_delta_to_map(self, dx: float, dy: float):
        """实时像素的**位移**换成地图像素位移 (只转不平移, 含 1/scale)。"""
        try:
            rx, ry = core.rot2(float(dx), float(dy), -self.theta)
            return (rx / self.scale, ry / self.scale)
        except Exception:
            return (0.0, 0.0)

    def describe(self) -> str:
        return ("地图 %dx%d, 标定 %s: 1 图素 = %.3f 实时像素, 偏移 (%.1f, %.1f)"
                % (self.map_w, self.map_h, self.align.get("source", "?"),
                   self.scale, self.ox, self.oy))


# ══════════════════════════════════════════════════════════════════════════
# 里程计: 从定位序列里提取速度 / 角速度 (供前视距离、加速时效、脱困判据使用)
# ══════════════════════════════════════════════════════════════════════════

class Odometry:
    """速度与角速度的在线估计。

    两个估计都用**指数滑动平均 + 野值门**: 定位偶尔会跳一下 (匹配到了相似纹理),
    一次跳变足以让"卡住 3 秒"的判据整体失效 —— 平均值对孤立野值免疫, 单帧值不免疫。
    """

    def __init__(self, alpha: float = 0.35):
        self.alpha = clamp(alpha, 0.02, 1.0)
        self.speed = 0.0            # 地图 px/s
        self.heading_rate = 0.0     # rad/s (罗盘角变化率)
        # **速度矢量** (地图 px/s)。与 speed (标量) 分开存: 3D 在没有图标朝向
        # 通道时要拿"移动方向"当镜头朝向 (见 PlaybackEngine._motion_heading),
        # 而标量给不出方向。两者用同一个 EMA 系数、同一批样本, 所以不会互相打架。
        self.vx = 0.0
        self.vy = 0.0
        self._t = None
        self._x = None
        self._y = None
        self._h = None
        self.fixes = 0

    def bearing(self):
        """移动方向 (罗盘角, rad); 动得太慢时返回 None。

        朝向通道缺失时它就是镜头朝向 —— 3D 里按着前进键, 人**就是**朝镜头方向
        走的, 所以"往哪走"里带着"朝哪看"。
        """
        if math.hypot(self.vx, self.vy) < 1e-6:
            return None
        return bearing_of(self.vx, self.vy)

    def reset(self):
        self.__init__(self.alpha)

    def update(self, t: float, x: float, y: float,
               heading: Optional[float]) -> None:
        if self._t is None:
            self._t, self._x, self._y, self._h = t, x, y, heading
            return
        dt = float(t) - float(self._t)
        if dt <= 1e-3:
            return
        if dt > 2.0:
            # 间隔太长 (卡帧/暂停), 这一段的平均速度没有意义。
            self._t, self._x, self._y, self._h = t, x, y, heading
            return
        d = math.hypot(x - self._x, y - self._y)
        v = d / dt
        if self.speed <= 1e-6:
            self.speed = v
        else:
            self.speed += (v - self.speed) * self.alpha
        # 速度矢量: **野值门与速度同源** —— 一次误配能报出几千 px/s, 拿它当
        # "移动方向"会把朝向指到地图另一头 (而朝向错了控制器会照着转一整圈)。
        # 所以单帧速度超过物理上限时整段丢掉, 让 EMA 保持上一个可信值。
        if v <= float(ODO_MAX_SPEED_PX_S):
            nvx, nvy = (x - self._x) / dt, (y - self._y) / dt
            if self.vx == 0.0 and self.vy == 0.0:
                self.vx, self.vy = nvx, nvy
            else:
                self.vx += (nvx - self.vx) * self.alpha
                self.vy += (nvy - self.vy) * self.alpha
        if heading is not None and self._h is not None:
            dh = ang_diff(heading, self._h)
            r = dh / dt
            self.heading_rate += (r - self.heading_rate) * self.alpha
        self._t, self._x, self._y, self._h = t, x, y, heading
        self.fixes += 1


# ══════════════════════════════════════════════════════════════════════════
# 定位: 实时小地图 -> 地图像素坐标
# ══════════════════════════════════════════════════════════════════════════

# 半透明小地图的第二条匹配通道: 带通的两个 σ (地图像素)。
# 为什么是**带通**而不是高通: 高通 (core._blur_for_match, σ=2) 把最高频那一段
# 也留着 —— 那里几乎只有噪声与压缩块; 低通 (现役 G(1.2)) 又把底层 3D 画面的
# 大块明暗原样放进来。带通只留中间一段, 那才是两张图真正共有的东西。
#
# **谁更好取决于回放时的底层画面和录制时像不像** —— 同一张底图、同一批位姿,
# 只换回放时的底层画面, 真位置匹配分 (tools/pf_translucent_check.py [3]):
#     透出 25%  与录制同源(只是位姿不同): 低通 0.842 / 带通 0.839
#               另一套场景(鬼影对不上):   低通 0.756 / 带通 0.837
#     透出 45%  与录制同源:               低通 0.696 / 带通 0.616
#               另一套场景:               低通 0.496 / 带通 0.618  <- 低通已在门限边
# 同源时低通能把那层低频背景**一起对上**, 所以它不吃亏; 换成另一套场景, 那条
# 通道就成了纯噪声, 带通(挖掉中心图标)把分数拉回门限之上。
# 所以这里不做"一律换通道", 而是两条都留着**逐帧按分挑** (见 _locate_best_crop):
# 稳定态只跑记住的那条, 另一条只在它不过关时才试。
# 对照 (tools/_probe_translucent_match.py): 不透明小地图 低通 0.924 / 带通 0.911
# —— 不透明时**不该**开这条通道, 所以它跟着「小地图是半透明的」走。
MINI_BP_LO = 1.5
MINI_BP_HI = 6.0

# 盲走时给"记忆里的速度"设的上限 (地图 px/s)。里程计的速度是 EMA, 掉线期间
# 保持最后一个值 —— 正常几百, 但一次误配就能把它顶到几千, 拿它去外推会一步
# 跨过整条路线。宁可走慢一点。
COAST_MAX_SPEED_PX_S = 600.0

# 里程计速度矢量的野值门 (地图 px/s)。比 locate_max_speed_px_s (900) 宽一点:
# 它要挡的是"匹配到地图另一处"那种几千 px/s 的假位移, 而不是跑得快的游戏。
ODO_MAX_SPEED_PX_S = 1500.0
