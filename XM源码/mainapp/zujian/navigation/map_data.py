"""Navigation map data. See pathfinder_core.py for compatibility imports."""
from __future__ import annotations
from .core import (
    List, Optional, Tuple, _HAS_CV, _afd, _checked_file_path, _downscale, base64, cv2, json, math,
    time, to_gray_bgr, wrap_angle,
)
from .matching import (
    _blur_for_match, derotate, locate_in_map,
)


class PathRecorder:















    def __init__(self, min_dist: float = 3.0):
        self.min_dist = float(min_dist)
        self.points: List[Tuple[float, float]] = []
        self.times: List[float] = []
        self.thetas: List[float] = []
        self.icon_thetas: List[float] = []
        self.icon_valid: int = 0


        self.marks: List[dict] = []

    def clear(self):
        self.points.clear()
        self.times.clear()
        self.thetas.clear()
        self.icon_thetas.clear()
        self.icon_valid = 0
        self.marks.clear()

    def add_mark(self, kind: str, t: float, x: float, y: float,
                 dpsi: float = 0.0, dt: float = 0.0,
                 dx: Optional[List[int]] = None) -> dict:
        """打个标记点 (录制侧快捷键触发)。

        kind: 「route」 = 路线标记 (A* 的分段边界) / 「turn」 = 转向标记。
        每个标记都记下**当时最近的路点索引**, 回放侧据此换算成录制轨迹上的
        弧长位置 —— 标记点始终钉在录制轨迹上, 而不是一个可能与轨迹脱节的
        裸坐标 (轨迹本身已经证明那条路能走通, 这个钉子让 A* 不会跑出走廊)。
        """
        m = {
            "k": str(kind),
            "i": max(0, len(self.points) - 1),
            "t": float(t),
            "x": float(x),
            "y": float(y),
        }
        if kind == "turn":


            m["dpsi"] = float(dpsi)
            m["dt"] = float(dt)
            if dx:
                m["dx"] = [int(v) for v in dx]
        self.marks.append(m)
        return m

    def mark_arcs(self) -> List[float]:
        """每个标记点在录制轨迹上的弧长位置 (与 self.marks 一一对应)。"""
        cum = [0.0]
        for i in range(1, len(self.points)):
            cum.append(cum[-1] + math.hypot(
                self.points[i][0] - self.points[i - 1][0],
                self.points[i][1] - self.points[i - 1][1]))
        out: List[float] = []
        for m in self.marks:
            try:
                i = int(m.get("i", 0))
            except Exception:
                i = 0
            out.append(cum[max(0, min(len(cum) - 1, i))])
        return out

    def add(self, x: float, y: float, t: Optional[float] = None,
            theta: Optional[float] = None,
            icon_theta: Optional[float] = None):
        if self.points:
            lx, ly = self.points[-1]
            if math.hypot(x - lx, y - ly) < self.min_dist:
                return
        self.points.append((float(x), float(y)))
        self.times.append(float(t if t is not None else time.time()))
        self.thetas.append(float(theta) if theta is not None else 0.0)
        if icon_theta is not None:
            self.icon_thetas.append(float(icon_theta))
            self.icon_valid += 1
        else:


            self.icon_thetas.append(
                self.icon_thetas[-1] if self.icon_thetas else 0.0)

    def length(self) -> float:
        total = 0.0
        for i in range(1, len(self.points)):
            total += math.hypot(self.points[i][0] - self.points[i - 1][0],
                                self.points[i][1] - self.points[i - 1][1])
        return total

    def to_list(self):
        return [list(p) for p in self.points]


class MarkCapture:
    """录制侧标记采集器: **一个快捷键**, 同时拿到「标记点」和「这次转向」。

    现场操作流 (用户实测形态, 决定了这里的状态机):
        前进一段 -> 停下 -> 按标记键 -> 用鼠标转向 -> 转完继续前进
    所以按一下要同时完成两件事:
        * 在当前路点打一个标记 (A* 的分段边界 / 回放时的停转点);
        * **开始采集紧接着的那次站立转向** (逐帧鼠标位移 + 朝向变化)。

    转向的结束**不需要第二次按键** —— 「角色重新开始移动」就是转向结束:
        PathRecorder 只在角色移动时才产出路点 (静立不产点),
        所以「又开始有路点」这件事本身就是「转完了」的信号, 与用户的
        主观操作 (转完接着走) 完全一致。

    为什么把转向记成逐帧 dx 序列:
        回放时真正需要的是「这次转向到底转了多少」。与其在回放时拿带噪的
        观测去在线推断游戏的鼠标响应 (现在的做法, 也是 laggy 误判/视角
        左右摆这一整类问题的来源), 不如在录制时把**用户实际发出的位移**
        原样记下来, 回放直接重放。dpsi/dt 留作转完复核。

    为什么放在 core 而不是 Qt 页面:
        这套时序一旦错一拍, 录出来的标记就是错的, 而错误的标记会一路带到
        回放, 现场几乎无法定位。放这里可以离线自检。
    """

    ROUTE = "route"


    MIN_TURN_S = 0.25


    MIN_MOVE_PX = 15.0

    def __init__(self):
        self.active = False
        self.marker = None
        self.dx_seq: List[int] = []
        self._t0 = 0.0
        self._psi0 = None
        self._icon0: Optional[float] = None
        self._mx = 0.0
        self._my = 0.0

    def reset(self) -> None:
        self.active = False
        self.marker = None
        self.dx_seq = []
        self._t0 = 0.0
        self._psi0 = None
        self._icon0 = None
        self._mx = 0.0
        self._my = 0.0

    def note_mouse_dx(self, dx: int) -> None:
        """每帧喂入本帧鼠标位移 (只在转向采集中累计)。"""
        if self.active and dx:
            self.dx_seq.append(int(dx))

    def mark(self, rec: PathRecorder, t: float, x: float, y: float,
             psi: float, icon: Optional[float] = None):
        """按下标记键: 落一个标记点, 并开始采集随后的站立转向。

        psi  = 当时的**通用角度通道**读数 (图标优先, 否则小地图 θ), 可为 None;
        icon = 当时的**角色图标角**读数 (抠了模板才有), 可为 None。

        两个绝对读数都原样写进标记 (psi0 / icon0): 回放要的不只是「这次转了
        多少度「, 还有」录制者当时到底朝哪「 —— 有了它, 检测点的目标朝向就是
        录制真值, 而不是回放时用路线几何反推的近似值 (圆角化会把后者带偏)。
        """
        m = rec.add_mark(self.ROUTE, t, x, y)
        self.active = True
        self.marker = m
        self.dx_seq = []
        self._t0 = float(t)
        # psi = None = 这次录制**没有可信的角度通道** (北向小地图且没抠
        # 角色图标): 幅度是"量不到", 不是"0°" —— 见 note_motion。
        self._psi0 = None if psi is None else float(psi)
        self._icon0 = None if icon is None else float(icon)
        self._mx = float(x)
        self._my = float(y)
        if self._psi0 is not None:
            m["psi0"] = float(self._psi0)
        if self._icon0 is not None:
            m["icon0"] = float(self._icon0)
        return m

    def note_motion(self, t: float, x: float, y: float, psi: float,
                    icon: Optional[float] = None):
        """角色**真的走开了** -> 转向结束, 把幅度/位移序列补进那个标记。

        两个门槛都必要, 缺一个现场就全是 0° 转向:
          * MIN_TURN_S —— 按标记键那一帧本身往往就有位移;
          * MIN_MOVE_PX —— 站着转视角时追踪器位置有 3px 级抖动, 而
            PathRecorder 的 min_dist 就是 3px, 抖动一过门就产出路点。
            只看「有没有新路点」会把站立转向在按下那一瞬间就结算成 0°,
            大地图上每个标记都标 0°。必须要求**离开标记点足够远**
            才认定「转完接着走了」。
        """
        if not self.active or self.marker is None:
            return None
        if float(t) - self._t0 < self.MIN_TURN_S:
            return None
        if math.hypot(float(x) - self._mx, float(y) - self._my) < self.MIN_MOVE_PX:
            return None
        # 幅度只在**真的量到过**时写: 没有可信角度通道 (psi=None) 时写一个
        # 0.0, 回放就会把"测不到"当成"这次只转了 0°" 而去复核残差 —— 把
        # 用户真转过的角度当误差补回去 (现场: 转向越补越小/越补越乱)。
        # 缺失即"未知": 回放据此只做开环重放 (见 playback 的标记状态机)。
        d = None
        if psi is not None and self._psi0 is not None:
            d = float(psi) - self._psi0
        if d is None:
            self.marker.pop("dpsi", None)
            self.marker["dpsi_src"] = "none"
        else:
            self.marker["dpsi"] = math.degrees(
                math.atan2(math.sin(d), math.cos(d)))
            self.marker["dpsi_src"] = "angle"
        # 转向**后**的绝对读数 (与 mark() 里的 psi0/icon0 成对): 回放侧据此
        # 得到"转完该朝哪"的直接真值, 连"转了多少度"一起可核对。
        if psi is not None:
            try:
                self.marker["psi1"] = float(psi)
                self.marker["psi_src"] = ("icon" if icon is not None
                                          else "theta")
            except Exception:
                pass
        if icon is not None:
            try:
                self.marker["icon1"] = float(icon)
            except Exception:
                pass
        self.marker["dt"] = max(0.0, float(t) - self._t0)
        self.marker["turn"] = 1
        if self.dx_seq:
            self.marker["dx"] = list(self.dx_seq)
        done = self.marker
        self.active = False
        self.marker = None
        self.dx_seq = []
        return done


class RecData:


    def __init__(self):
        self.version = 2
        self.created_at = 0.0
        self.capture = {}
        self.waypoints = []
        self.path_times = []
        self.path_thetas = []

        self.path_icon_thetas = []


        self.marks = []


        # 录制时就跑好的 A* 精修路线, 含 θ / 图标角 / 时间三路按弧长重映射后
        # 的序列。回放侧直接用它, **不再在回放开始时重新规划** —— 现场要求
        # "路线在录制时就定下来": 回放前那次重规划会让路线在开跑前一刻变化,
        # 而且每个点位都不可控 (录制者看到的和回放走的不是同一条)。
        self.refined = []
        self.rftheta = []
        self.rficon = []
        self.rftimes = []


        self.map_origin = [0.0, 0.0]
        self.map_png = None
        self.map_w = 0
        self.map_h = 0


        # ---------------- 自备大地图路线 (路线设置的第二种来源) ----------------
        # 与录制拼接是**两条并列的路线来源**, 共用 .pfz 容器但互不干扰:
        #   src_kind = "stitched" -> 老路数 (小地图捕捉 -> 拼接 -> 录制轨迹);
        #   src_kind = "imported" -> 用户自己截的游戏大地图 (M 图), 不走录制,
        #                             路线由标出来的道路 + A* 规划得到。
        # 老 .pfz 没有这些字段 -> 读成默认值, 就是 "stitched"。
        self.src_kind = "stitched"


        # 自备图坐标 -> 实时坐标的**标定** (位置匹配的产物)。
        # 规划出来的路线画在自备图的像素上, 角色要照着走就必须知道这张图
        # 与实时小地图的比例/偏移; 没有它, 这条路线只是一根画在图上的线。
        #   scale: 自备图 1px 等于多少个实时像素
        #   ox/oy: 自备图原点在实时坐标里的位置
        #   theta: 自备图相对实时小地图的旋角 (北朝上的图恒为 0)
        #   score: 匹配置信度 (0~1), 供 UI 如实显示"这次匹配敢不敢认"
        self.align_cfg = {}


        # **遗留字段**: 早期"点两个颜色认路"用的颜色基准 (BGR) + 容差。
        # 那套 UI 与算法已经删除 (认路改成"沿路涂一笔 -> 从笔迹里量出来",
        # 见 road_mask_from_scribble), 但 .pfz 里可能还留着这几个键, 所以
        # 字段本身保留 —— 只为了老文件读写往返不丢数据, 新保存不再写入。
        self.road_bgr = [0, 0, 0]
        self.wall_bgr = [0, 0, 0]
        self.road_tol = 0
        self.wall_tol = 0


        # 「③ 地图编辑」页手画出来的两个图层 (PNG 字节, 与底图同尺寸):
        #   block_png —— 障碍掩膜 (墙/水面/悬崖, 用户一笔笔涂的);
        #   road_png  —— 涂抹认出 + 手工擦除之后的**最终**道路掩膜。
        # 前者压根推不出来 (纯手工), 后者重算要看用户当时擦过哪里 —— 都存进来,
        # .pfz 才算"这一步就是最终文件"。老文件没有这两个字段 -> None。
        self.block_png = None
        self.road_png = None

        # 「① 构建捕捉器」页的两样东西也要跟着 .pfz 走:
        #   capture  —— 捕捉框的位置/大小/形状 (还有帧率、小地图是否半透明);
        #   icon_png —— 用户抠好的角色图标模板 (带 alpha 的 PNG)。
        # 不存的话, 每次重开软件双击卡片都要**重新框一次、重新抠一次**, 而这两步
        # 恰恰是最费事、最容易和前一次不一致的 (框差几像素, 定位与朝向就整体偏)。
        # 老 .pfz 没有这两个键 -> capture 为 {}, icon_png 为 None。
        self.icon_png: Optional[bytes] = None

    def to_dict(self):
        d = {
            _afd('ff3oy4Lohg=='): self.version,
            _afd('aOr/2Z/ijHY3vw=='): self.created_at,
            _afd('aPnqzJ71jQ=='): self.capture,
            _afd('fPnjyITuhl0l'): self.waypoints,
            _afd('e/nu0LTzgUQzuA=='): self.path_times,
            _afd('e/nu0LTzgEwiqj0='): self.path_thetas,
            _afd('e/nu0LTui0Y4lDpdjcjU9Q=='): self.path_icon_thetas,
            _afd('Zvno05g='): self.marks,
            _afd('ef380YXijA=='): self.refined,
            _afd('ef7u0I7ziQ=='): self.rftheta,
            _afd('ef7z24Tp'): self.rficon,
            _afd('ef7u0Ybimw=='): self.rftimes,
            _afd('Zvnq54T1gU4/pQ=='): self.map_origin,
            _afd('Zvnq55w='): self.map_w,
            _afd('Zvnq54M='): self.map_h,
            _afd('Zvnq55vpj3Y0/Xo='): base64.b64encode(self.map_png).decode(_afd('auv50YI=')) if self.map_png else None,
            "src_kind": str(self.src_kind or "stitched"),
            "align_cfg": dict(self.align_cfg or {}),
            "road_bgr": [int(v) for v in (self.road_bgr or [0, 0, 0])],
            "wall_bgr": [int(v) for v in (self.wall_bgr or [0, 0, 0])],
            "road_tol": int(self.road_tol or 0),
            "wall_tol": int(self.wall_tol or 0),
            "block_png": base64.b64encode(self.block_png).decode(_afd('auv50YI=')) if self.block_png else None,
            "road_png": base64.b64encode(self.road_png).decode(_afd('auv50YI=')) if self.road_png else None,
            "capture_cfg": dict(self.capture or {}),
            "icon_png": base64.b64encode(self.icon_png).decode(_afd('auv50YI=')) if self.icon_png else None,
        }
        return d

    @classmethod
    def from_dict(cls, d: dict) -> _afd('Wf35/IrziQ=='):
        rd = cls()
        rd.version = int(d.get(_afd('ff3oy4Lohg=='), 1))
        rd.created_at = float(d.get(_afd('aOr/2Z/ijHY3vw=='), 0.0))
        rd.capture = dict(d.get(_afd('aPnqzJ71jQ=='), {}) or {})
        rd.waypoints = [[float(a), float(b)] for a, b in (d.get(_afd('fPnjyITuhl0l')) or [])]
        rd.path_times = [float(x) for x in (d.get(_afd('e/nu0LTzgUQzuA==')) or [])]
        try:
            rd.path_thetas = [float(x) for x in (d.get(_afd('e/nu0LTzgEwiqj0=')) or [])]
        except Exception:
            rd.path_thetas = []
        if len(rd.path_thetas) != len(rd.waypoints):
            rd.path_thetas = []
        try:
            rd.path_icon_thetas = [float(x)
                                   for x in (d.get(_afd('e/nu0LTui0Y4lDpdjcjU9Q==')) or [])]
        except Exception:
            rd.path_icon_thetas = []
        if len(rd.path_icon_thetas) != len(rd.waypoints):
            rd.path_icon_thetas = []
        try:
            rd.marks = [dict(m) for m in (d.get(_afd('Zvno05g=')) or [])
                        if isinstance(m, dict)]
        except Exception:
            rd.marks = []
        try:
            rd.refined = [[float(a), float(b)]
                          for a, b in (d.get(_afd('ef380YXijA==')) or [])]
        except Exception:
            rd.refined = []
        _n_ref = len(rd.refined)
        for _attr, _tok in (("rftheta", _afd('ef7u0I7ziQ==')),
                            ("rficon", _afd('ef7z24Tp')),
                            ("rftimes", _afd('ef7u0Ybimw=='))):
            try:
                _vals = [float(x) for x in (d.get(_tok) or [])]
            except Exception:
                _vals = []


            setattr(rd, _attr, _vals if len(_vals) == _n_ref else [])
        rd.map_origin = [float(x) for x in (d.get(_afd('Zvnq54T1gU4/pQ==')) or [0.0, 0.0])]
        rd.map_w = int(d.get(_afd('Zvnq55w='), 0))
        rd.map_h = int(d.get(_afd('Zvnq54M='), 0))
        b64 = d.get(_afd('Zvnq55vpj3Y0/Xo='))
        if b64:
            try:
                rd.map_png = base64.b64decode(b64)
            except Exception:
                rd.map_png = None

        # 自备大地图那几个字段: 老 .pfz 里没有 -> 保持 __init__ 的默认值
        # (src_kind="stitched"), 于是新旧两种路线来源在同一个容器里共存,
        # 读老文件的行为一个字节都不变。
        try:
            rd.src_kind = str(d.get("src_kind") or "stitched")
        except Exception:
            rd.src_kind = "stitched"
        try:
            rd.align_cfg = dict(d.get("align_cfg") or {})
        except Exception:
            rd.align_cfg = {}
        for _attr in ("road_bgr", "wall_bgr"):
            try:
                _v = [int(x) for x in (d.get(_attr) or [0, 0, 0])]
            except Exception:
                _v = [0, 0, 0]
            setattr(rd, _attr, _v if len(_v) == 3 else [0, 0, 0])
        for _attr in ("road_tol", "wall_tol"):
            try:
                setattr(rd, _attr, int(d.get(_attr) or 0))
            except Exception:
                setattr(rd, _attr, 0)
        # 编辑图层: 老 .pfz 没有这两个键 -> 保持 None (读老文件行为不变)
        for _attr in ("block_png", "road_png", "icon_png"):
            _b64 = d.get(_attr)
            if not _b64:
                continue
            try:
                setattr(rd, _attr, base64.b64decode(_b64))
            except Exception:
                pass
        # 捕捉器配置: 老 .pfz 没有 -> 保持 __init__ 里的 {} (读老文件行为不变)
        try:
            _cc = d.get("capture_cfg")
            if isinstance(_cc, dict) and _cc:
                rd.capture = dict(_cc)
        except Exception:
            pass
        return rd

    def save(self, path: str) -> bool:
        p = _checked_file_path(path)
        if not p:
            return False
        try:
            from pathlib import Path
            Path(p).write_text(
                json.dumps(self.to_dict(), ensure_ascii=False), encoding=_afd('fuz8ldM='))
            return True
        except Exception:
            return False

    @classmethod
    def load(cls, path: str) -> Optional[_afd('Wf35/IrziQ==')]:
        p = _checked_file_path(path)
        if not p:
            return None
        try:
            from pathlib import Path
            d = json.loads(Path(p).read_text(encoding=_afd('fuz8ldM=')))
            return cls.from_dict(d)
        except Exception:
            return None





class MapLocalizer:











    def __init__(self, map_gray, search_radius: int = 240, origin=(0.0, 0.0)):



        self.map_orig = map_gray
        self.map_gray = _blur_for_match(map_gray)
        self.search_radius = int(search_radius)
        try:
            self.origin = (float(origin[0]), float(origin[1]))
        except Exception:
            self.origin = (0.0, 0.0)

    def locate(self, frame_bgr, predict_x: float, predict_y: float,
               theta: Optional[float] = None, angle_range_deg: float = 8.0,
               step_deg: float = 2.0, min_margin: float = 0.0):














        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return None
        gray = _blur_for_match(gray)
        base = 0.0 if theta is None else float(theta)
        rng = math.radians(max(0.0, float(angle_range_deg)))
        stp = math.radians(max(0.5, float(step_deg)))
        lx = float(predict_x) - self.origin[0]
        ly = float(predict_y) - self.origin[1]



        map_s = _downscale(self.map_gray, 2)
        frame_s = _downscale(gray, 2)
        if map_s is None or frame_s is None or map_s.size < 400 or frame_s.size < 400:
            map_s, frame_s = self.map_gray, gray
            sc = 1
        else:
            sc = 2
        cands = []
        a = base - rng
        while a <= base + rng + 1e-9:
            D = derotate(frame_s, a)
            mr = locate_in_map(map_s, D, lx / sc, ly / sc,
                               search_radius=self.search_radius // sc,
                               min_margin=min_margin)
            if mr is not None:
                cands.append((mr.score, mr.dx * sc, mr.dy * sc, a))
            a += stp
        if not cands:
            return None
        best = max(cands, key=lambda c: c[0])
        if best[0] <= 0.25:
            return None

        near = [c for c in cands if c[0] >= best[0] - 0.05]
        if near:
            pick = min(near, key=lambda c: abs(wrap_angle(c[3] - base)))
            if pick[0] > 0.25:
                best = pick
        if sc == 2:
            refined = locate_in_map(self.map_gray, derotate(gray, best[3]),
                                    best[1], best[2],
                                    search_radius=max(6, self.search_radius // 4))
            if refined is not None and refined.ok:
                best = (refined.score, refined.dx, refined.dy, best[3])
        ox, oy = self.origin
        return (best[1] + ox, best[2] + oy, best[3], best[0])

    def locate_exact(self, frame_bgr, predict_x: float, predict_y: float,
                     theta: Optional[float] = None,
                     search_radius: Optional[int] = None,
                     min_margin: float = 0.0):







        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return None
        gray = _blur_for_match(gray)
        if search_radius is None:
            search_radius = self.search_radius
        D = derotate(gray, 0.0 if theta is None else float(theta))
        mr = locate_in_map(self.map_gray, D,
                           float(predict_x) - self.origin[0],
                           float(predict_y) - self.origin[1],
                           search_radius=max(8, int(search_radius)),
                           min_margin=min_margin)
        if mr is None or not mr.ok:
            return None
        ox, oy = self.origin
        return (mr.dx + ox, mr.dy + oy,
                0.0 if theta is None else float(theta), mr.score)

    def locate_wide(self, frame_bgr, predict_x: float, predict_y: float,
                    theta: Optional[float] = None,
                    angle_range_deg: float = 8.0, step_deg: float = 2.0,
                    wide_below: float = 0.30, min_margin: float = 0.0):










        hit = self.locate(frame_bgr, predict_x, predict_y, theta=theta,
                          angle_range_deg=angle_range_deg, step_deg=step_deg,
                          min_margin=min_margin)
        if hit is not None and hit[3] >= wide_below:
            return hit
        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return hit
        try:
            gray = to_gray_bgr(frame_bgr)
            if gray is None:
                return hit



            map_s = _downscale(self.map_gray, 2)
            frame_s = _downscale(_blur_for_match(gray), 2)
            if map_s is None or frame_s is None or map_s.size < 400 or frame_s.size < 400:
                return hit
            lx = (float(predict_x) - self.origin[0]) / 2.0
            ly = (float(predict_y) - self.origin[1]) / 2.0
            best = None
            a = 0.0
            while a < 2.0 * math.pi - 1e-9:
                D = derotate(frame_s, a)
                mr = locate_in_map(map_s, D, lx, ly,
                                   search_radius=max(24, self.search_radius // 2))
                if mr is not None and (best is None or mr.score > best[0]):
                    best = (mr.score, a, mr.dx, mr.dy)
                a += math.radians(15.0)
            if best is None or best[0] <= 0.18:
                return hit

            refined = self.locate(frame_bgr, predict_x, predict_y,
                                  theta=best[1], angle_range_deg=9.0,
                                  step_deg=1.5, min_margin=min_margin)
            if refined is not None and refined[3] >= best[0]:
                return refined

            wx = best[2] * 2.0 + self.origin[0]
            wy = best[3] * 2.0 + self.origin[1]
            return (wx, wy, best[1], best[0])
        except Exception:
            return hit

    def initial_locate(self, frame_bgr, coarse_step_deg: float = 15.0):








        if self.map_gray is None or frame_bgr is None or _HAS_CV is False:
            return None
        gray = to_gray_bgr(frame_bgr)
        if gray is None:
            return None
        mh, mw = self.map_gray.shape



        try:
            if _HAS_CV:
                map_lp = cv2.GaussianBlur(self.map_orig, (0, 0), 2.0)
                gray_lp = cv2.GaussianBlur(gray, (0, 0), 2.0)
            else:
                map_lp, gray_lp = self.map_gray, gray
        except Exception:
            map_lp, gray_lp = self.map_gray, gray

        factor = 2
        if max(mw, mh) > 1800:
            factor = 4
        map_s = _downscale(map_lp, factor)
        frame_s = _downscale(gray_lp, factor)
        if map_s is None or frame_s is None:
            return None
        mh_s, mw_s = map_s.shape
        cx, cy = mw_s / 2.0, mh_s / 2.0
        step = math.radians(max(5.0, float(coarse_step_deg)))
        cands = []
        a = 0.0
        while a < 2.0 * math.pi - 1e-9:
            D = derotate(frame_s, a)
            mr = locate_in_map(map_s, D, cx, cy,
                               search_radius=int(max(mw_s, mh_s)))
            if mr is not None and mr.score > 0.20:
                cands.append((mr.score, mr.dx, mr.dy, a))
            a += step
        if not cands:
            return None
        cands.sort(key=lambda c: -c[0])




        picked = []
        min_sep = 0.5 * min(mw_s, mh_s)
        for c in cands:
            if all(math.hypot(c[1] - p[1], c[2] - p[2]) >= min_sep
                   for p in picked):
                picked.append(c)
            if len(picked) >= 3:
                break
        refined = []
        for c in picked:
            px_, py_ = c[1] * factor + self.origin[0], c[2] * factor + self.origin[1]
            hit = self.locate(frame_bgr, px_, py_, theta=c[3],
                              angle_range_deg=float(coarse_step_deg),
                              step_deg=3.0)
            if hit is not None:
                hit2 = self.locate(frame_bgr, hit[0], hit[1], theta=hit[2],
                                   angle_range_deg=3.0, step_deg=1.0)
                refined.append(hit2 if hit2 is not None else hit)
            else:
                refined.append((px_, py_, c[3], c[0]))
        refined.sort(key=lambda r: -r[3])
        best = refined[0]
        if best[3] < 0.30:
            return None
        if len(refined) > 1 and refined[1][3] > best[3] - 0.02:
            return None
        return best
