# -*- coding: utf-8 -*-
"""自备大地图路线编辑器 —— 「路线设置」页里「编辑路线…」打开的窗口。

两条并列的路线来源之一: 录制靠小地图逐帧定位把地图走出来, 这里完全不走录制
—— 用户自己截一张游戏大地图 (M 图), 在上面标检测点 / 画障碍物 / 点两个道路
颜色, 然后让 A* 规划; 也可以直接手绘一条路线。

几个刻意的设计, 每条都对着现场踩过的坑:

  * **起点是"角色在哪", 不是"画面中心在哪"**。自动匹配给出的是"这一帧小地图
    落在大地图的哪一块", 而角色未必在帧的正中 —— 所以还要在帧里找到角色图标,
    把匹配结果平移到图标中心。少了这一步, 整条路线会整体偏移, 地图上完全看
    不出来, 只表现为"角色总走在路线旁边"。
  * **道路靠「涂一段」标出来, 不点颜色、也不拖容差**。用户用笔刷沿路涂一笔,
    软件从这一笔里**量**出这条路长什么样 (明暗两端 + 容差), 再把图上像它的
    部分认出来 —— 颜色样本是用户顺手涂出来的, 犯不着再点两个颜色; 容差是
    量出来的, 也不用他来回试。量法与理由见
    pathfinder_core.road_mask_from_scribble。
  * **道路只是"优先", 不是"必须"**。认漏一段就绕远路甚至无解是不可接受的;
    当成低代价, 最坏也只是没抄到近道。
  * **障碍物是手画的**, 不是认出来的: 认墙是硬约束, 认错一块整条路线就走不通。
  * 手绘/涂画只画在**场景图层**上, 抬手才落到 numpy 里, 拖笔过程不重算底图。
"""
from __future__ import annotations

import math
import os
import time

import numpy as np

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QGuiApplication, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import (QApplication, QDialog, QDialogButtonBox,
                               QDoubleSpinBox, QFileDialog, QFormLayout, QFrame,
                               QGraphicsEllipseItem, QGraphicsItem,
                               QGraphicsPathItem, QGraphicsPixmapItem,
                               QGraphicsRectItem, QGraphicsScene,
                               QGraphicsSimpleTextItem, QGraphicsView,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QScrollArea, QSlider,
                               QVBoxLayout, QWidget)

from mainapp.zujian import pathfinder_core as core
# 「获取角色当前位置」要用回放引擎那套定位与图标解算 —— 与回放**同一份实现**,
# 免得"这里量的位置"和"跑起来认的位置"是两套算法、两个结果。
from mainapp.zujian import pathfinder_playback as core_playback
# 地图斜角 (斜角/等距地图上"转正"不是纯旋转, 而是"旋转+压扁/切变")。
# 与回放侧**同一份实现**: 标定与执行必须用同一套变换, 否则量出来的 frame_rot
# 与用出去的角度不在同一套数学下。老卡片没有变形信息时它与 core.rotate_frame
# 逐字节等价。

# 界面文案走多语言表 (本面板原先全是硬编码中文)。
from mainapp.zujian.lang_table import t as L


IMAGE_EXT = ".png,.jpg,.jpeg,.bmp,.webp"

# 规划时的贴墙余量。用户手画的障碍物就是墙的实际厚度, 余量只要一点点 ——
# 它的作用是不让路线贴着障碍物边缘走, 不是用来"补"没认出来的墙。
PLAN_CLEARANCE = 2

# 路上 0.25 / 路外 2.5 —— 10 倍差。比值太小 (早期是 2.5 倍) 时, 只要绕路
# 超过那个倍数, 规划就会从野地里拉一条直线, 现场看到的就是"路线只是在道路
# 附近, 根本没在路上"。
ROAD_COST = 0.25
ROAD_OFF_COST = 2.5

MAX_EDIT_SIDE = 2400

# 自动对齐用的比例阶梯。**1.0 排第一**, 因为本软件的常见动线是「② 拼接录制 ->
# ③ 地图编辑」—— ② 拼出来的图与小地图天生 1:1, 正确比例就是 1.0。
# 其余几档兜住"用户自己截的游戏大地图"(那种图通常比小地图更缩略, 比例在 0.3~3)。
ALIGN_SCALE_LADDER = (1.0, 0.35, 0.45, 0.55, 0.68, 0.85, 1.15, 1.35, 1.6, 1.9,
                      2.3, 2.8)

# 候选的准入线。**余量比分数重要得多** —— 真机实测: 2.80 那一档凭一个 93px 的
# 小模板拿到 0.756 的高分, 余量却只有 0.012(小模板在繁忙的图上"到处都像");
# 而真正对的 1.00 档分数 0.673 看着低一点, 余量是 0.202 —— 十几倍的差距。
# 只按分数排名, 冠军就是那个虚高的错档, 而对的答案连看都不会被看一眼。
ALIGN_MIN_SCORE = 0.45
ALIGN_MIN_MARGIN = 0.08
ALIGN_MIN_TEMPLATE = 60

# 自动对齐**阶梯那一圈**的粗搜分辨率上限 (12 档 × 每档一遍全图)。
# 阶梯问的只是"比例是哪一档", 不需要图素级位置, 而这一压的收益是立方级的
# (地图与模板同时缩小) —— 实测那 12 档 1.9s -> 0.6s。
# **只压阶梯, 不压后面那圈 1% 精修**: 精修定的是最终比例, 压了它会换一档
# (实测 1.09 -> 1.12, 位置跟着动), 那就不是在省时间而是在改结果了。
# 真正的下限由 core 侧按"最大那一档还要留得下最小模板"兜住, 传小了也不会
# 把粗档悄悄丢掉。
ALIGN_WORK_MAX = 480


def load_image_bgr(path: str):
    """读一张图 -> BGR。用 imdecode + fromfile: 中文/空格路径在 cv2.imread 上
    会静默返回 None, 而这个软件的录制目录恰恰经常带中文。"""
    try:
        if not path or not os.path.isfile(path):
            return None
        data = np.fromfile(str(path), dtype=np.uint8)
        if data.size == 0:
            return None
        if core.cv2 is not None:
            return core.cv2.imdecode(data, core.cv2.IMREAD_COLOR)
        return None
    except Exception:
        return None


def save_image_bgr(path: str, bgr) -> bool:
    try:
        if core.cv2 is None or bgr is None:
            return False
        ok, buf = core.cv2.imencode(os.path.splitext(path)[1] or ".png", bgr)
        if not ok:
            return False
        buf.tofile(str(path))
        return os.path.isfile(path)
    except Exception:
        return False


TOOL_PAN = 0          # 不选任何模式 = 浏览/平移 (没有对应的按钮)
TOOL_OBSTACLE = 2
TOOL_POINT = 3
TOOL_CROP = 4
# 道路编辑: 沿路涂一笔 -> 软件在涂抹范围里认出路面。原来这个模式叫「擦除道路」,
# 只会擦 (路是"点两个颜色"认出来的), 现在认路这件事整个搬进了这一支笔。
TOOL_ROAD = 5

# 这里存的是**语言键**, 用的时候才 L(...) 查表 —— 面板是运行期才建的,
# 键名放模块级常量里才不会把语言在 import 时焊死。
TOOL_TIPS = {
    TOOL_PAN: "rt_tip_pan",
    TOOL_POINT: "rt_tip_point",
    TOOL_OBSTACLE: "rt_tip_obstacle",
    TOOL_ROAD: "rt_tip_road",
    TOOL_CROP: "rt_tip_crop",
}

# 工具区就是一排**模式按钮** (原来是下拉框): 点一下进入该模式, **再点一下退出**,
# 回到「浏览 / 平移」。每项 = (模式, 按钮文字)。
# 「浏览 / 平移」没有按钮 —— 一个模式都没进的时候就是它。
# 按钮文字统一成「××编辑 / ××裁剪」的动宾格式 (用户要求): 原来那四个名字
# 词性不齐 (添加目标点 / 标记障碍 / 擦除道路 / 裁剪地图), 一眼看不出是一组。
TOOL_BUTTONS = (
    (TOOL_POINT, "rt_btn_edit_point"),
    (TOOL_OBSTACLE, "rt_btn_edit_obstacle"),
    (TOOL_ROAD, "rt_btn_edit_road"),
    (TOOL_CROP, "rt_btn_edit_crop"),
)

# 一行放两个, 面板窄。顺序就是用户改图的顺序: 目标点 -> 障碍 -> 标路 -> 裁。
TOOL_BUTTON_ROWS = ((TOOL_POINT, TOOL_OBSTACLE),
                    (TOOL_ROAD, TOOL_CROP))

# 进入某个模式后按钮的样子: 文字加「（进行中）」+ 底色变蓝 —— 现场最容易踩的
# 坑就是"点了按钮不知道自己还在模式里", 退出时忘了再点一下。
MODE_ON_TEXT = "rt_mode_on"
MODE_ON_STYLE = ("QPushButton { background: #1E88E5; color: #FFFFFF;"
                 " border: 1px solid #1565C0; font-weight: bold; }")


def _decode_rec_map(rd):
    """RecData 里的底图 PNG -> BGR。"""
    try:
        if core.np is None or core.cv2 is None or not getattr(rd, "map_png", None):
            return None
        buf = core.np.frombuffer(rd.map_png, dtype=core.np.uint8)
        return core.cv2.imdecode(buf, core.cv2.IMREAD_COLOR)
    except Exception:
        return None


def _decode_mask(raw, w, h):
    """掩膜 PNG 字节 -> uint8 0/255, 尺寸不符时最近邻缩放。"""
    try:
        if not raw or core.cv2 is None:
            return None
        buf = core.np.frombuffer(raw, dtype=core.np.uint8)
        m = core.cv2.imdecode(buf, core.cv2.IMREAD_GRAYSCALE)
        if m is None:
            return None
        if (m.shape[1], m.shape[0]) != (int(w), int(h)):
            m = core.cv2.resize(m, (int(w), int(h)),
                                interpolation=core.cv2.INTER_NEAREST)
        return ((m > 127).astype(core.np.uint8) * 255)
    except Exception:
        return None


class _Canvas(QGraphicsView):
    """编辑画布: 滚轮缩放 / 左键或中键平移 / 其余按键交给所属窗口按工具处理。"""

    def __init__(self, owner, parent=None):
        super().__init__(parent)
        self._owner = owner
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setBackgroundBrush(QColor(24, 24, 24))
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setMouseTracking(True)

    def wheelEvent(self, ev):
        try:
            if ev.angleDelta().y() != 0:
                # 步长从 1.25 降到 1.08: 滚一格就跳一大截的话, 根本停不到想要的
                # 倍率上 (用户的原话: "每一次缩放的比例太大了")。要精确就用右侧
                # 那根滑块。
                self._owner._auto_fit = False
                f = 1.08 if ev.angleDelta().y() > 0 else 1.0 / 1.08
                # 走同一条通道: 缩放要顺带把印章重新锚到同一块内容上, 也要
                # 刷新"当前比例"的读数。
                self._owner._apply_zoom(self._owner._view_zoom() * f)
                ev.accept()
                return
        except Exception:
            pass
        super().wheelEvent(ev)

    def mousePressEvent(self, ev):
        try:
            if ev.button() == Qt.MiddleButton:
                self.setDragMode(QGraphicsView.ScrollHandDrag)
                self.setCursor(Qt.ClosedHandCursor)
                super().mousePressEvent(ev)
                return
            if ev.button() in (Qt.LeftButton, Qt.RightButton):
                p = self.mapToScene(ev.position().toPoint())
                # **叠层优先于平移**: 地图匹配时工具正好是「浏览/平移」, 如果
                # 先判平移, 左键就永远被 ScrollHandDrag 吃掉, 叠层根本拖不动。
                if ev.button() == Qt.LeftButton and self._owner.overlay_hit(p):
                    self._owner.begin_overlay_drag(p)
                    ev.accept()
                    return
                if ev.button() == Qt.LeftButton and self._owner.wants_view_drag():
                    super().mousePressEvent(ev)
                    return
                self._owner.on_canvas_press(
                    p, erase=(ev.button() == Qt.RightButton))
                ev.accept()
                return
        except Exception:
            pass
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        try:
            p = self.mapToScene(ev.position().toPoint())
            if self._owner.is_overlay_dragging():
                self._owner.drag_overlay_to(p)
                ev.accept()
                return
            self._owner.on_canvas_move(p)
        except Exception:
            pass
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        try:
            if self._owner.is_overlay_dragging():
                self._owner.end_overlay_drag()
                ev.accept()
                return
            if ev.button() in (Qt.LeftButton, Qt.RightButton):
                if ev.button() == Qt.LeftButton and self._owner.wants_view_drag():
                    super().mouseReleaseEvent(ev)
                    self.setDragMode(QGraphicsView.ScrollHandDrag)
                    self.setCursor(Qt.OpenHandCursor)
                    return
                self._owner.on_canvas_release(
                    self.mapToScene(ev.position().toPoint()))
                ev.accept()
                return
        except Exception:
            pass
        super().mouseReleaseEvent(ev)


class RouteEditorPanel(QWidget):
    """地图编辑面板 (③ 地图编辑页就是它本身)。

    原来是个**对话框**, 由 ③ 页的「编辑路线…」按钮弹出来; 现在直接嵌进 ③ 页 ——
    面板里本来就有「载入 / 更换」和「保存地图」, 再让页面先"导入大地图"是多余
    的一层。保存成功发 saved(path) 信号, 让宿主页去更新卡片参数。
    """

    saved = Signal(str)

    def __init__(self, image_bgr=None, image_path: str = "",
                 card_dir: str = "", frame_provider=None, parent=None):
        super().__init__(parent)
        self.setMinimumSize(760, 440)

        self._card_dir = str(card_dir or "")
        self._frame_provider = frame_provider
        self._image_path = str(image_path or "")
        self.saved_path = ""

        self._bgr = None
        self._obstacle = None
        self._road_mask = None          # 最终道路掩膜 (认出来的 - 手工擦掉的)
        self._road_mask_raw = None      # 涂抹认出来的原始道路 (擦除层还没减掉)
        self._road_erase = None         # 手工擦掉的那部分
        self._road_edit = False
        # 当前工具模式 (TOOL_*) 与"正在切模式"的重入保护。_road_edit 是它
        # 派生出来的 (== 当前就是道路编辑模式), 画布交互仍按那个字段判断。
        self._mode = TOOL_PAN
        self._switching = False
        self._points = []
        self._start_hit = None
        self._align = {}
        # 标定最后写回了哪个文件 (状态行要报出来), 以及 360° 图标库目录
        self._align_src = ""

        self._brush = 18
        self._stroke = None
        self._stroke_erase = False
        self._crop_rect = None
        self._undo = []

        # 地图匹配 (手动对齐) 的状态
        self._mm_frame = None
        self._mm_icon = None
        self._mm_item = None
        self._mm_drag_off = None
        self._zoom_syncing = False

        self._auto_fit = True
        self._dirty = True
        self._timer = QTimer(self)
        self._timer.setInterval(90)
        self._timer.timeout.connect(self._flush)
        self._timer.start()

        self._build_ui()
        if image_bgr is not None:
            self.set_image(image_bgr)
        elif self._image_path:
            img = load_image_bgr(self._image_path)
            if img is not None:
                self.set_image(img)

    # ────────────────────────── 界面 ──────────────────────────
    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)

        left = QVBoxLayout()
        left.setSpacing(6)

        gb_map = QGroupBox(L('rt_l305'))
        ml = QVBoxLayout(gb_map)
        _mrow = QHBoxLayout()
        # 按钮文案不带省略号 (用户要求: 省略号只在真正会再弹一步时用)。
        self.btn_load = QPushButton(L('rt_l309'))
        self.btn_load.setToolTip(
            L('rt_l311'))
        self.btn_load.clicked.connect(self._on_load)
        _mrow.addWidget(self.btn_load, 1)
        self.btn_open_dir = QPushButton(L('rt_l315'))
        self.btn_open_dir.setToolTip(L('rt_l316'))
        self.btn_open_dir.clicked.connect(self._on_open_dir)
        _mrow.addWidget(self.btn_open_dir)
        ml.addLayout(_mrow)
        self.lbl_map = QLabel(L('rt_l320'))
        self.lbl_map.setObjectName("Hint")
        self.lbl_map.setWordWrap(True)
        ml.addWidget(self.lbl_map)
        left.addWidget(gb_map)

        gb_mm = QGroupBox(L('rt_l326'))
        mml = QVBoxLayout(gb_mm)
        self.btn_mm_grab = QPushButton(L('rt_l328'))
        self.btn_mm_grab.setToolTip(
            L('rt_l330'))
        self.btn_mm_grab.clicked.connect(self._on_mm_grab)
        mml.addWidget(self.btn_mm_grab)
        self.lbl_mm_hint = QLabel(L('rt_l334'))
        self.lbl_mm_hint.setObjectName("Hint")
        self.lbl_mm_hint.setWordWrap(True)
        mml.addWidget(self.lbl_mm_hint)
        left.addWidget(gb_mm)

        # 这里原来是一个「道路（点两个颜色）」分组框: 两行取色 + 一根容差滑块。
        # 整套删掉了 —— 认路改由「道路编辑」那支笔负责 (涂一笔, 软件自己量颜色
        # 和容差), 面板上不再有需要用户理解的颜色概念。
        gb_tool = QGroupBox(L('rt_l374'))
        tl = QVBoxLayout(gb_tool)
        # 一排**模式按钮** (原来是下拉框): 点一下进入, 再点一下退出回浏览。
        # 每个模式的用法挂在按钮自己的悬停提示上, 面板里不铺说明文字。
        # 角色当前位置 (「获取角色当前位置」按钮的结果)
        self._player_pos = None
        self._player_item = None
        self._player_label_item = None
        self._capture_cfg = {}
        self._icon_png = None
        # 360° 朝向图标库目录 (卡片生成的那 360 张)。有它, 帧内找图标就走"逐张比
        # 360 个朝向"那条路; 没有才退回现场旋转的老通道。
        self._icon360_dir = ""
        self._mode_buttons = {}
        _labels = dict(TOOL_BUTTONS)
        for _row in TOOL_BUTTON_ROWS:
            _rl = QHBoxLayout()
            for _mode in _row:
                _btn = QPushButton(L(_labels[_mode]))
                _btn.setCheckable(True)
                _btn.setToolTip(L(TOOL_TIPS.get(_mode, "")))
                _btn.toggled.connect(
                    lambda on, m=_mode: self._on_mode_toggled(m, bool(on)))
                self._mode_buttons[_mode] = _btn
                _rl.addWidget(_btn)
            tl.addLayout(_rl)
        # 道路编辑 = 同一排里的一个模式。名字留给画布交互与自检按它找按钮
        # (它原来叫「擦除道路」, 现在这一支笔既认路也擦路)。
        self.btn_edit_road = self._mode_buttons[TOOL_ROAD]
        self.btn_add_point = self._mode_buttons[TOOL_POINT]
        self.btn_mark_obstacle = self._mode_buttons[TOOL_OBSTACLE]
        self.lbl_mode = QLabel("")
        self.lbl_mode.setObjectName("Hint")
        self.lbl_mode.setWordWrap(True)
        tl.addWidget(self.lbl_mode)
        # 道路图层现在有几 px / 认出来多少 —— 它说的是道路图层, 不是颜色, 所以
        # 跟着「工具」走 (颜色那个分组框已经删了)。
        self.lbl_road = QLabel(L('rt_road_none'))
        self.lbl_road.setObjectName("Hint")
        self.lbl_road.setWordWrap(True)
        tl.addWidget(self.lbl_road)
        brow = QHBoxLayout()
        brow.addWidget(QLabel(L('rt_l401')))
        self.slider_brush = QSlider(Qt.Horizontal)
        # **下限 1**: 4px 的笔在放大之后仍然太粗 —— 描一条小路、或者把拐角描准,
        # 都要能细到"一个像素"。上限不变 (80px 用来涂大片墙/水面)。
        self.slider_brush.setRange(1, 80)
        self.slider_brush.setValue(self._brush)
        self.slider_brush.valueChanged.connect(self._on_brush_changed)
        brow.addWidget(self.slider_brush, 1)
        self.lbl_brush = QLabel("%d px" % self._brush)
        brow.addWidget(self.lbl_brush)
        tl.addLayout(brow)
        row2 = QHBoxLayout()
        self.btn_undo = QPushButton(L('rt_l411'))
        self.btn_undo.clicked.connect(self._on_undo)
        row2.addWidget(self.btn_undo)
        tl.addLayout(row2)
        # 剩下的"一键清空" (整层操作, 撤销按钮管不到): 目标点/障碍改成右键一个个
        # 清之后, 整层清空仍留在这里 —— 分析错了要整片重来时就靠它。
        # ── 新增的两个入口 (用户要求) ────────────────────────────────────
        # 「获取角色当前位置」: 抓一帧实时小地图 -> 定位 + 解角色图标 -> 换算成
        # **角色在地图上的坐标**, 标在图上并把坐标显示出来 (可复制)。
        # 它和「按坐标添加目标点」配成一对: 先看自己在哪, 再按坐标精确落点。
        gb_pos = QGroupBox(L('rt_pos_group'))
        pl = QVBoxLayout(gb_pos)
        self.btn_locate_player = QPushButton(L('rt_btn_locate_player'))
        self.btn_locate_player.setToolTip(L('rt_locate_player_tip'))
        self.btn_locate_player.clicked.connect(self._on_locate_player)
        pl.addWidget(self.btn_locate_player)
        self.lbl_player_pos = QLabel(L('rt_player_pos_none'))
        self.lbl_player_pos.setObjectName("Hint")
        self.lbl_player_pos.setWordWrap(True)
        self.lbl_player_pos.setTextInteractionFlags(Qt.TextSelectableByMouse)
        pl.addWidget(self.lbl_player_pos)
        prow = QHBoxLayout()
        self.btn_copy_pos = QPushButton(L('rt_btn_copy_pos'))
        self.btn_copy_pos.clicked.connect(self._on_copy_player_pos)
        prow.addWidget(self.btn_copy_pos)
        self.btn_use_as_point = QPushButton(L('rt_btn_use_as_point'))
        self.btn_use_as_point.setToolTip(L('rt_use_as_point_tip'))
        self.btn_use_as_point.clicked.connect(self._on_use_player_as_point)
        prow.addWidget(self.btn_use_as_point)
        pl.addLayout(prow)
        self.btn_add_point_xy = QPushButton(L('rt_btn_add_point_xy'))
        self.btn_add_point_xy.setToolTip(L('rt_add_point_xy_tip'))
        self.btn_add_point_xy.clicked.connect(self._on_add_point_xy)
        pl.addWidget(self.btn_add_point_xy)
        left.addWidget(gb_pos)

        row3 = QHBoxLayout()
        self.btn_clear_road = QPushButton(L('rt_l418'))
        self.btn_clear_road.clicked.connect(self._on_clear_road)
        self.btn_clear_point = QPushButton(L('rt_l420'))
        self.btn_clear_point.clicked.connect(self._on_clear_points)
        self.btn_clear_obs = QPushButton(L('rt_l422'))
        self.btn_clear_obs.clicked.connect(self._on_clear_obstacle)
        row3.addWidget(self.btn_clear_road)
        row3.addWidget(self.btn_clear_point)
        row3.addWidget(self.btn_clear_obs)
        tl.addLayout(row3)
        self.lbl_layers = QLabel(L('rt_l428'))
        self.lbl_layers.setObjectName("Hint")
        self.lbl_layers.setWordWrap(True)
        tl.addWidget(self.lbl_layers)
        left.addWidget(gb_tool)

        left.addStretch(1)

        # ── 左栏的竖排容器 ──────────────────────────────────────────────
        # **上面那 5 个分组框必须能滚**: 这一栏的自然高度本来就接近窗口高度
        # (5 个分组框 + 说明行), 字体稍大一点或窗口稍矮一点, 总高度就超了 ——
        # 没有滚动容器时 Qt 会**违反最小高度去压子控件**, 现场看到的就是
        # "按钮被压扁、文字只剩上半截" (用户报的正是这个, 截图里工具区那一排)。
        # 备注文字不是元凶: 换成滚动容器之后, 说明行照旧, 按钮不会再被压。
        groups = QWidget()
        groups.setLayout(left)
        scroll = QScrollArea()
        scroll.setWidget(groups)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        # 横向不滚: 面板宽度是固定的, 出现横向滚动条只会让每个控件都变窄。
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # 状态行与「保存地图」放在**滚动区之外**: 它们是这一页的出口, 窗口再矮也
        # 该看得见、点得到 (以前它们被挤在最后, 窗口一矮就跟着一起被压扁)。
        col = QVBoxLayout()
        col.setSpacing(6)
        col.addWidget(scroll, 1)
        # 状态行 (保存结果等)。原来这行在「定位与规划」里, 那个板块已整体删除。
        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("Hint")
        self.lbl_status.setWordWrap(True)
        col.addWidget(self.lbl_status)
        self.btn_save = QPushButton(L('rt_l440'))
        self.btn_save.setToolTip(
            L('rt_l442'))
        self.btn_save.clicked.connect(self._on_save)
        col.addWidget(self.btn_save)

        panel = QWidget()
        panel.setLayout(col)
        # ⚠ 左栏宽度**必须由内容决定**, 不能写死。
        # 这里原来是 290~310: 而这一栏的内容 (工具区那 2x2 按钮 + 分组框边距 +
        # 纵向滚动条 14px) 最小就需要 380 左右 —— 上限一压、横向滚动又被关掉
        # (见上面 setHorizontalScrollBarPolicy), 右边的控件就被**切掉一截**:
        # 现场看到的是"左边那排控件贴着滚动条被截断" (用户截图就是这个)。
        # 现在: 下限 = 内容真正需要的最小宽度 (再给滚动条留 16), 上限只做
        # "别把地图挤没"的兜底。
        # 40 = 纵向滚动条 14 + 左右边距与分组框边框的余量 (字体放大时才不会再挤)
        _need = max(320, int(groups.minimumSizeHint().width()) + 40)
        panel.setMinimumWidth(_need)
        panel.setMaximumWidth(_need + 60)
        root.addWidget(panel)

        self.view = _Canvas(self)
        self.scene = QGraphicsScene(self)
        self.view.setScene(self.scene)
        self._pix_item = None
        self._stroke_item = None
        self._point_items = []
        self._start_item = None
        self._crop_item = None
        root.addWidget(self.view, 1)

        # 右侧竖向缩放条: 滚轮够不着的倍率用它, 一格一格走, 精确可控。
        # 做成一个小圆角浮条 (带 + / − 记号), 而不是一根裸滑块 —— 裸滑块在
        # 地图上既看不出是干什么的, 也不好看。
        self.zoom_box = QWidget(self.view)
        self.zoom_box.setObjectName("ZoomBox")
        zb = QVBoxLayout(self.zoom_box)
        zb.setContentsMargins(5, 8, 5, 8)
        zb.setSpacing(3)
        # 这两个原来只是 QLabel("+")/QLabel("−") —— **纯装饰, 点不动**。
        # 用户要的是"能一格一格微调", 所以改成真按钮: 点一下走一档, 按住连发。
        self.btn_zoom_in = self._zoom_step_button("+", +1)
        zb.addWidget(self.btn_zoom_in)
        self.zoom_slider = QSlider(Qt.Vertical)
        self.zoom_slider.setRange(0, 1000)
        self.zoom_slider.setFixedWidth(20)
        self.zoom_slider.setToolTip(L('rt_l478'))
        self.zoom_slider.setValue(self._zoom_to_value(1.0))
        self.zoom_slider.valueChanged.connect(self._on_zoom_slider)
        zb.addWidget(self.zoom_slider, 1, Qt.AlignHCenter)
        self.btn_zoom_out = self._zoom_step_button("−", -1)
        zb.addWidget(self.btn_zoom_out)
        self.zoom_box.setStyleSheet(
            "#ZoomBox { background: rgba(26,30,38,232);"
            " border: 1px solid #4A5262; border-radius: 11px; }"
            "#ZoomBox QLabel { color: #C8CDD6; background: transparent;"
            " font-weight: bold; }"
            "#ZoomBox QPushButton#ZoomStep { color: #E6E8EC; background: #2E3440;"
            " border: 1px solid #4A5262; border-radius: 6px;"
            " font-weight: bold; padding: 0px; }"
            "#ZoomBox QPushButton#ZoomStep:hover { background: #3B4354; }"
            "#ZoomBox QPushButton#ZoomStep:pressed { background: #4A5262; }"
            "QSlider { background: transparent; }"
            "QSlider::groove:vertical { background: rgba(96,106,124,170);"
            " width: 4px; border-radius: 2px; margin: 0 8px; }"
            "QSlider::add-page:vertical { background: rgba(60,68,82,170);"
            " width: 4px; border-radius: 2px; margin: 0 8px; }"
            "QSlider::sub-page:vertical { background: rgba(120,190,240,200);"
            " width: 4px; border-radius: 2px; margin: 0 8px; }"
            "QSlider::handle:vertical { background: #EDEFF3; height: 14px;"
            " width: 14px; margin: -3px -5px; border-radius: 7px;"
            " border: 1px solid #9AA2B0; }"
            "QSlider::handle:vertical:hover { background: #FFFFFF; }")
        self.zoom_box.setFixedWidth(32)

        # 对齐控件做成**浮在地图上的工具条**, 不占左侧面板的高度 —— 一占高度
        # 就把下面的按钮挤没了。这里**没有**改大小的滑块: 小地图按原始比例
        # 叠上去, 只让用户拖位置 (比例对不对是「地图匹配」要回答的问题, 而
        # 让用户去调一个滑块既难对准、又容易把比例调歪)。
        self.mm_bar = QWidget(self.view)
        self.mm_bar.setObjectName("MmBar")
        bar = QHBoxLayout(self.mm_bar)
        bar.setContentsMargins(10, 6, 10, 6)
        bar.setSpacing(8)
        self.lbl_mm = QLabel(L('rt_l512'))
        bar.addWidget(self.lbl_mm)
        self.btn_mm_ok = QPushButton(L('rt_l514'))
        self.btn_mm_ok.clicked.connect(self._on_mm_confirm)
        bar.addWidget(self.btn_mm_ok)
        self.btn_mm_cancel = QPushButton(L('rt_l517'))
        self.btn_mm_cancel.clicked.connect(self._on_mm_cancel)
        bar.addWidget(self.btn_mm_cancel)
        self.mm_bar.setStyleSheet(
            "#MmBar { background: rgba(26,30,38,232); border: 1px solid #4A5262;"
            " border-radius: 8px; }"
            "#MmBar QLabel { color: #E6E8EC; background: transparent; }"
            "#MmBar QPushButton { background: #2E3440; color: #E6E8EC;"
            " border: 1px solid #4A5262; border-radius: 5px; padding: 4px 12px; }"
            "#MmBar QPushButton:hover { background: #3B4354; }")
        self.mm_bar.setVisible(False)
        # **盯住视图自己的尺寸**: 面板尺寸不变而视图变大时, 也要重摆浮动控件。
        try:
            self.view.viewport().installEventFilter(self)
        except Exception:
            pass
        # 视图这时才建好, 再同步一次光标/拖拽模式 (按钮勾选在工具区就建好了)
        self._on_tool_changed(self._tool())
        # 两行对齐状态从建面板那一刻起就一致 (否则工具条那行停在"按原始比例摆放"
        # 的说明上, 与面板里的"未对齐"各说各话 —— 它同样只在载入/缩放时才刷新)
        self._update_mm_scale_label()

    # ────────────────────────── 图与合成 ──────────────────────────
    def set_image(self, bgr):
        """载入一张大地图 (过大的先缩到可编辑尺寸, 记下比例备查)。"""
        try:
            if bgr is None or bgr.size == 0:
                return False
            img = bgr
            h, w = img.shape[:2]
            sc = 1.0
            if max(h, w) > MAX_EDIT_SIDE:
                sc = float(MAX_EDIT_SIDE) / float(max(h, w))
                if core.cv2 is not None:
                    img = core.cv2.resize(img, (max(8, int(w * sc)),
                                                max(8, int(h * sc))),
                                          interpolation=core.cv2.INTER_AREA)
            self._bgr = np.ascontiguousarray(img)
            hh, ww = self._bgr.shape[:2]
            self._obstacle = np.zeros((hh, ww), np.uint8)
            self._road_mask = None
            self._road_mask_raw = None
            self._road_erase = np.zeros((hh, ww), np.uint8)
            # 换了一张地图, 之前标定出来的对齐结果就不再适用了。
            self._points = []
            self._start_hit = None
            self._align = {}
            self._undo = []
            self.lbl_map.setText("%d x %d px%s" % (
                ww, hh, "" if sc >= 0.999 else L('rt_l558') % sc))
            self._update_layer_label()
            self._invalidate()
            self._auto_fit = True
            QTimer.singleShot(0, self._fit_view)
            return True
        except Exception:
            return False

    def _fit_view(self, force: bool = False):
        """把整张地图放进视口 (只动视图, 不动任何数据)。

        _auto_fit 为假时不动手 —— 用户已经自己定过缩放, 一次延后的"自动适配"
        回调不该把他刚调好的倍率顶掉 (而对齐时的缩放倍率**就是**标定出来的
        比例, 被顶掉就等于数据被悄悄改了)。
        """
        try:
            if self._bgr is None or (not force and not self._auto_fit):
                return
            self.view.fitInView(QRectF(0.0, 0.0, float(self._bgr.shape[1]),
                                       float(self._bgr.shape[0])),
                                Qt.KeepAspectRatio)
            self._sync_zoom_slider()
        except Exception:
            pass

    def showEvent(self, ev):
        super().showEvent(ev)
        # 浮动控件 (对齐工具条 / 缩放条) 的位置是按**视图**大小算的, 而布局要到
        # 这一次事件循环走完才定下来 —— 摆一次不算数, 延后一拍再摆一次。
        QTimer.singleShot(0, self._place_mm_bar)
        if not getattr(self, "_fitted_once", False):
            self._fitted_once = True
            QTimer.singleShot(0, self._fit_view)

    def eventFilter(self, obj, ev):
        """**视图自己**变大的时候也要重摆浮动控件。

        它们的位置是按 self.view.viewport() 算出来的, 可原来只在**面板**的
        resizeEvent 里摆一次。分栏/标签页布局里"面板尺寸没变、视图尺寸变了"
        是常态 —— 那时缩放条就停在按旧尺寸算出来的地方 (现场: 它跑到画布中间)。
        """
        try:
            if obj is self.view.viewport() and ev.type() == QEvent.Resize:
                self._place_mm_bar()
        except Exception:
            pass
        return super().eventFilter(obj, ev)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._place_mm_bar()
        if self._auto_fit and self._bgr is not None:
            self._fit_view()
            self._sync_zoom_slider()

    def _compose(self):
        """把底图 + 道路 + 障碍物 合成一张显示图。"""
        try:
            if self._bgr is None:
                return None
            disp = self._bgr.copy()
            # 掩膜按**灰度**当 alpha 用 (不是一刀切 >127): 笔迹是 LINE_AA 画的,
            # 边缘那圈是 0~255 的过渡值 —— 用它混色, 障碍物边缘就是平滑的,
            # 而不是现场看到的那种台阶状锯齿。
            disp = self._blend_mask(disp, self._road_mask,
                                    np.array([70, 220, 70], np.float32), 0.55)
            disp = self._blend_mask(disp, self._obstacle,
                                    np.array([50, 50, 235], np.float32), 0.70)
            return disp
        except Exception:
            return self._bgr

    @staticmethod
    def _blend_mask(disp, mask, color, strength):
        """把一层掩膜按灰度当 alpha 叠到显示图上 (边缘平滑)。"""
        try:
            if mask is None:
                return disp
            a = mask.astype(np.float32) / 255.0
            if float(a.max()) <= 0.02:
                return disp
            k = (a * float(strength))[:, :, None]
            out = (disp.astype(np.float32) * (1.0 - k)
                   + color[None, None, :] * k)
            return np.clip(out, 0, 255).astype(np.uint8)
        except Exception:
            # 它是 @staticmethod —— 这里没有 self。原来写 return self._bgr,
            # 兜底那一行自己就会再抛一次 NameError (叠色失败 = 崩)。
            return disp

    def _rebuild_layer(self):
        """重建底图图层 (载入/裁剪/图层变化时调用)。"""
        try:
            self.scene.clear()
            self._pix_item = None
            self._point_items = []
            self._start_item = None
            self._crop_item = None
            self._stroke_item = None
            self._mm_item = None
            img = self._compose()
            if img is None:
                return
            qimg = core.bgr_to_qimage(img)
            if qimg is None or qimg.isNull():
                return
            self._pix_item = self.scene.addPixmap(QPixmap.fromImage(qimg))
            self._pix_item.setPos(0.0, 0.0)
            self._pix_item.setZValue(0)
            self.scene.setSceneRect(QRectF(0, 0, img.shape[1], img.shape[0]))
            self._refresh_point_items()
            self._draw_start_marker()
            if self._mm_frame is not None:
                self._install_overlay()
        except Exception:
            pass
    def _refresh_point_items(self):
        """检测点: 带序号的小圆点。序号必须画出来 —— 顺序就是经过顺序,
        而"第几个是终点"完全靠这个顺序决定。"""
        try:
            for it in self._point_items:
                try:
                    self.scene.removeItem(it)
                except Exception:
                    pass
            self._point_items = []
            n = len(self._points)
            for i, (px, py) in enumerate(self._points):
                last = (i == n - 1)
                dot = QGraphicsEllipseItem(px - 7, py - 7, 14, 14)
                dot.setPen(QPen(QColor(255, 255, 255), 2))
                dot.setBrush(QColor(235, 60, 60) if last else QColor(255, 190, 60))
                dot.setZValue(4)
                self.scene.addItem(dot)
                self._point_items.append(dot)
                lab = QGraphicsSimpleTextItem(str(i + 1))
                f = QFont()
                f.setPointSizeF(9.0)
                f.setBold(True)
                lab.setFont(f)
                lab.setBrush(QColor(255, 255, 255))
                lab.setPos(px + 9.0, py - 20.0)
                lab.setZValue(5)
                self.scene.addItem(lab)
                self._point_items.append(lab)
        except Exception:
            pass
        self._refresh_mode_note()

    def _draw_start_marker(self):
        try:
            if self._start_item is not None:
                self.scene.removeItem(self._start_item)
                self._start_item = None
            if self._start_hit is None:
                return
            sx = float(self._start_hit.get("x", 0.0))
            sy = float(self._start_hit.get("y", 0.0))
            it = QGraphicsEllipseItem(sx - 9, sy - 9, 18, 18)
            it.setPen(QPen(QColor(255, 255, 255), 2))
            it.setBrush(QColor(0, 200, 255))
            it.setZValue(4)
            self.scene.addItem(it)
            self._start_item = it
        except Exception:
            pass

    def _invalidate(self):
        self._dirty = True

    def _flush(self):
        if not self._dirty:
            return
        self._dirty = False
        self._rebuild_layer()

    # ────────────────────────── 工具 ──────────────────────────
    def _tool(self) -> int:
        return int(getattr(self, "_mode", TOOL_PAN))

    def set_tool(self, mode: int):
        """切到某个模式 (按钮勾选一起同步)。自检/外部调用用这个入口。"""
        self._enter_mode(mode)

    def _enter_mode(self, mode: int):
        """切换工具模式: 按钮勾选、光标、拖拽模式一次同步到位。

        「再点一下退出」的实现就在这里 —— 退出 = 回到「浏览 / 平移」。
        """
        if getattr(self, "_switching", False):
            return
        self._switching = True
        try:
            mode = int(mode)
            if mode not in getattr(self, "_mode_buttons", {}):
                mode = TOOL_PAN
            self._mode = mode
            # _road_edit 是画布交互与"能不能拖地图"的判断依据, 原来由
            # 「擦除道路」独立按钮维护; 现在它 = 当前模式就是道路编辑模式。
            self._road_edit = (mode == TOOL_ROAD)
            for m, b in self._mode_buttons.items():
                on = bool(m == mode)
                if bool(b.isChecked()) != on:
                    b.setChecked(on)
                # 文字 + 颜色一起变: 光靠"按钮凹下去"在现场根本看不出来还在模式里。
                try:
                    base = L(dict(TOOL_BUTTONS).get(m, ""))
                    b.setText(L(MODE_ON_TEXT).format(base) if on else base)
                    b.setStyleSheet(MODE_ON_STYLE if on else "")
                except Exception:
                    pass
        finally:
            self._switching = False
        self._on_tool_changed(mode)

    def _on_mode_toggled(self, mode: int, on: bool):
        """模式按钮被点: 勾上 = 进入该模式; 取消勾选 = 退出回浏览。"""
        if getattr(self, "_switching", False):
            return
        if on:
            self._enter_mode(mode)
        elif self._tool() == mode and mode != TOOL_PAN:
            self._enter_mode(TOOL_PAN)

    def wants_view_drag(self) -> bool:
        """左键是否应该用来拖地图。

        **取色和擦除道路状态下一律不能让**: 不选模式时就是「浏览/平移」, 只判
        模式的话左键会一直交给 ScrollHandDrag, 擦除笔永远收不到按下事件 ——
        现场表现就是"点了擦除道路, 在地图上擦没有任何反应、连笔迹都不出现"。
        """
        return (self._tool() == TOOL_PAN and not self._road_edit)

    def _on_tool_changed(self, idx: int):
        try:
            pan = (int(idx) == TOOL_PAN)
            self.view.setDragMode(QGraphicsView.ScrollHandDrag if pan
                                  else QGraphicsView.NoDrag)
            self.view.setCursor(Qt.OpenHandCursor if pan else Qt.CrossCursor)
            self.view.viewport().setCursor(Qt.ArrowCursor if pan
                                           else Qt.CrossCursor)
        except Exception:
            pass
        self._refresh_mode_note()

    def _refresh_mode_note(self):
        """模式提示行: 现在在哪个模式、左右键各干什么、怎么退出。

        「用户点完按钮不知道自己在哪个模式」是这个面板最容易踩的坑, 所以
        提示行跟着模式走, 并且把当前数量一起报出来。
        """
        lbl = getattr(self, "lbl_mode", None)
        if lbl is None:
            return
        tool = self._tool()
        n_pt = len(self._points or [])
        n_obs = (int((self._obstacle > 127).sum())
                 if self._obstacle is not None else 0)
        if tool == TOOL_POINT:
            txt = (L('rt_l800') % n_pt)
        elif tool == TOOL_OBSTACLE:
            txt = (L('rt_l803') % n_obs)
        elif tool == TOOL_ROAD:
            n_road = (int((self._road_mask > 127).sum())
                      if self._road_mask is not None else 0)
            txt = L('rt_l806') % n_road
        elif tool == TOOL_CROP:
            txt = L('rt_l808')
        else:
            # 浏览模式 (没进任何模式) 不写字: 用户明确说不需要那条说明。
            # 进了模式之后的左右键提示保留 —— 那是"怎么用"的操作信息, 不是备注。
            txt = ""
        lbl.setText(txt)

    def _on_brush_changed(self, v):
        self._brush = int(v)
        self.lbl_brush.setText("%d px" % self._brush)

    # ────────────────────────── 道路 (涂抹识别) ──────────────────────────
    def _update_road_note(self):
        """道路那一行: 现在标了多少 + 太大/太少的提醒。

        「太大」必须说出来: 笔刷比路宽太多、或者涂到了地面上时, 认出来的东西会
        大得离谱, 而它在图上就是一片绿色 —— 不提醒的话用户只会觉得「软件乱标」,
        不知道该去擦哪儿。
        """
        lbl = getattr(self, "lbl_road", None)
        if lbl is None:
            return
        try:
            if self._road_mask is None or not bool((self._road_mask > 127).any()):
                lbl.setText(L('rt_road_none'))
                return
            pct = core.mask_passable_ratio(self._road_mask) * 100.0
            note = ""
            if pct < 0.2:
                note = L('rt_road_too_little')
            elif pct > 45.0:
                note = L('rt_road_too_much')
            lbl.setText(L('rt_road_pct') % (pct, note))
        except Exception:
            pass

    def _generate_road_from_stroke(self, pts):
        """一笔涂抹 -> 认出路面 -> 并进道路图层 (整笔一次撤销)。

        认路本身在 core.road_mask_from_scribble 里 (纯 numpy/cv2, 可以离线自检);
        这里只负责: 把这一笔落成掩膜、把结果并进图层、留下撤销用的补丁。
        """
        try:
            if self._bgr is None or core.cv2 is None or not pts:
                return
            h, w = self._bgr.shape[:2]
            scrib = np.zeros((h, w), np.uint8)
            if self._rasterize(pts, scrib, erase=False)[0] is None:
                return
            if not bool((scrib > 127).any()):
                return
            gen = core.road_mask_from_scribble(self._bgr, scrib)
            if gen is None:
                # 认不出来就**什么都不改** (连手工擦除层也不动): 悄悄把用户擦掉
                # 的标记又放回来, 比什么都不做更难理解。
                self.lbl_status.setText(L('rt_road_fail'))
                return
            raw = self._road_mask_raw
            if raw is None or raw.shape[:2] != (h, w):
                raw = np.zeros((h, w), np.uint8)
            added = (gen > 127) & (raw <= 127)
            # 左键涂抹同时把这一块**手工擦除层**清掉: 不然"擦过头了再涂回来"会
            # 毫无反应 (擦除层压在认出来的路上, 谁也看不出来)。
            erase_patch, erase_bbox = self._rasterize(pts, self._road_erase,
                                                      erase=True)
            raw_patch = raw_bbox = None
            if bool(added.any()):
                ys, xs = np.nonzero(added)
                x0, y0 = int(xs.min()), int(ys.min())
                x1, y1 = int(xs.max()) + 1, int(ys.max()) + 1
                pad = 2
                x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
                x1, y1 = min(w, x1 + pad), min(h, y1 + pad)
                raw_patch = raw[y0:y1, x0:x1].copy()
                raw_bbox = (x0, y0, x1, y1)
                raw[added] = 255
            if raw_patch is not None or erase_patch is not None:
                self._push_undo({"kind": "road_paint",
                                 "raw_bbox": raw_bbox, "raw_patch": raw_patch,
                                 "erase_bbox": erase_bbox,
                                 "erase_patch": erase_patch})
            self._road_mask_raw = raw
            self._refresh_road_mask()
            n_add = int(added.sum())
            if n_add <= 0:
                self.lbl_status.setText(L('rt_road_no_new'))
            else:
                self.lbl_status.setText(L('rt_road_added') % n_add)
        except Exception as exc:
            try:
                self.lbl_status.setText(L('rt_road_err') % (exc,))
            except Exception:
                pass

    def _refresh_road_mask(self):
        """最终道路掩膜 = 涂抹认出来的结果 - 手工擦掉的部分。"""
        if getattr(self, "_loading_state", False):
            # 载入存档时**不要重算**: .pfz 里的 road_png 已经是"认出来 + 手工
            # 擦除"之后的最终结果, 重算等于把用户擦掉的那几笔又画回来。
            return
        try:
            # 空的图层一律回到 None: "有没有标路"在界面与保存路径上都靠它判断,
            # 留一张全 0 的数组会让下游多出一种"有图层但一个像素都没有"的状态。
            if (self._road_mask_raw is None
                    or not bool((self._road_mask_raw > 127).any())):
                self._road_mask = None
            elif (self._road_erase is not None
                  and bool((self._road_erase > 127).any())):
                self._road_mask = np.where(self._road_erase > 127, 0,
                                           self._road_mask_raw).astype(np.uint8)
            else:
                self._road_mask = self._road_mask_raw
            self._update_layer_label()
            self._invalidate()
        except Exception:
            pass

    def _on_clear_road(self):
        """整层清空: 认出来的路与手工擦除的痕迹一起抹掉。"""
        self._road_mask = None
        self._road_mask_raw = None
        if self._road_erase is not None:
            self._road_erase[:] = 0
        self.lbl_status.setText(L('rt_road_cleared'))
        self._update_layer_label()
        self._invalidate()

    # ────────────────────────── 画布交互 ──────────────────────────
    def on_canvas_press(self, p, erase: bool = False):
        if self._bgr is None:
            return
        x, y = float(p.x()), float(p.y())
        if self._road_edit:
            self._stroke = [(x, y)]
            self._stroke_erase = bool(erase)
            self._begin_road_stroke()
            return
        tool = self._tool()
        if tool == TOOL_PAN:
            return
        if tool == TOOL_POINT:
            if erase:
                self._remove_point_near(x, y)
            else:
                self._push_undo({"kind": "points", "points": list(self._points)})
                self._points.append((x, y))
                self._refresh_point_items()
                self.lbl_status.setText(L('rt_l940') % len(self._points))
            return
        if tool == TOOL_CROP:
            self._crop_rect = [x, y, x, y]
            return
        self._stroke = [(x, y)]
        self._stroke_erase = bool(erase)
        self._begin_stroke_item(tool, erase)

    def on_canvas_move(self, p):
        if self._mm_item is not None:
            try:
                self.view.setCursor(Qt.SizeAllCursor
                                    if self.overlay_hit(p) else Qt.OpenHandCursor)
            except Exception:
                pass
        if not self._stroke and self._crop_rect is None:
            return
        x, y = float(p.x()), float(p.y())
        if self._crop_rect is not None:
            self._crop_rect[2] = x
            self._crop_rect[3] = y
            self._update_crop_item()
            return
        if not self._stroke:
            return
        lx, ly = self._stroke[-1]
        if math.hypot(x - lx, y - ly) < 1.5:
            return
        self._stroke.append((x, y))
        self._update_stroke_item()

    def on_canvas_release(self, p):
        if self._crop_rect is not None:
            self._finish_crop()
            return
        if not self._stroke:
            return
        pts = self._stroke
        erase = self._stroke_erase
        self._stroke = None
        tool = self._tool()
        if self._stroke_item is not None:
            try:
                self.scene.removeItem(self._stroke_item)
            except Exception:
                pass
            self._stroke_item = None
        if self._road_edit:
            if erase:
                # 右键 = 手工擦掉这段路 (把 _road_erase 涂上)。认错的那几块用
                # 它修 —— 比回头重涂一遍快得多。
                patch, bbox = self._rasterize(pts, self._road_erase,
                                              erase=False)
                if patch is not None:
                    self._push_undo({"kind": "road_erase", "bbox": bbox,
                                     "patch": patch})
                self._refresh_road_mask()
                n = (int((self._road_mask > 127).sum())
                     if self._road_mask is not None else 0)
                self.lbl_status.setText(L('rt_road_erased') % n)
            else:
                # 左键 = 沿路涂一笔 -> 软件在涂抹范围里认出路面
                self._generate_road_from_stroke(pts)
            return
        if tool == TOOL_OBSTACLE:
            patch, bbox = self._rasterize(pts, self._obstacle, erase=erase)
            if patch is not None:
                self._push_undo({"kind": "obstacle", "bbox": bbox,
                                 "patch": patch})
            self._update_layer_label()
            self._invalidate()

    def _remove_point_near(self, x, y):
        try:
            if not self._points:
                return
            best, bd = -1, 1e18
            for i, (px, py) in enumerate(self._points):
                d = (px - x) ** 2 + (py - y) ** 2
                if d < bd:
                    best, bd = i, d
            if best >= 0 and bd <= 30.0 * 30.0:
                self._push_undo({"kind": "points", "points": list(self._points)})
                self._points.pop(best)
                self._refresh_point_items()
        except Exception:
            pass

    def _rasterize(self, pts, layer, erase: bool = False):
        """把一笔落到某个图层上 (抬手才做), 同时留下撤销用的补丁。

        为什么不在拖笔过程中实时落盘: 图层一变就要重铺整张显示图, 而显示图是
        几百万像素的合成 —— 那样每移动一个像素就卡一下。拖笔期间只在场景上画
        一条矢量笔迹, 抬手才落到 numpy。
        """
        try:
            if core.cv2 is None or not pts or layer is None:
                return None, None
            thick = max(1, int(round(self._brush)))
            pad = thick + 4
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            h, w = layer.shape[:2]
            x0 = max(0, int(min(xs)) - pad)
            y0 = max(0, int(min(ys)) - pad)
            x1 = min(w, int(max(xs)) + pad + 1)
            y1 = min(h, int(max(ys)) + pad + 1)
            if x1 <= x0 or y1 <= y0:
                return None, None
            patch = layer[y0:y1, x0:x1].copy()
            val = 0 if erase else 255
            # LINE_AA: 笔迹边缘留 0~255 的过渡值, 显示时当 alpha 用就是平滑的
            # (LINE_8 出来的是台阶状锯齿, 现场反馈"不好看")。判定仍然按
            # >127, 所以可通行性计算与原来一致。
            if len(pts) == 1:
                core.cv2.circle(layer, (int(pts[0][0]), int(pts[0][1])),
                                max(1, thick // 2), int(val), -1, core.cv2.LINE_AA)
            else:
                for i in range(1, len(pts)):
                    core.cv2.line(layer,
                                  (int(pts[i - 1][0]), int(pts[i - 1][1])),
                                  (int(pts[i][0]), int(pts[i][1])),
                                  int(val), thick, core.cv2.LINE_AA)
                for q in (pts[0], pts[-1]):
                    core.cv2.circle(layer, (int(q[0]), int(q[1])),
                                    max(1, thick // 2), int(val), -1,
                                    core.cv2.LINE_AA)
            return patch, (x0, y0, x1, y1)
        except Exception:
            return None, None

    def _push_undo(self, entry):
        try:
            self._undo.append(entry)
            if len(self._undo) > 40:
                self._undo.pop(0)
        except Exception:
            pass

    def _on_undo(self):
        try:
            if not self._undo:
                return
            e = self._undo.pop()
            k = e.get("kind")
            if k == "points":
                self._points = list(e.get("points") or [])
                self._refresh_point_items()
            elif k == "obstacle":
                bbox = e.get("bbox")
                if bbox is not None and self._obstacle is not None:
                    x0, y0, x1, y1 = bbox
                    self._obstacle[y0:y1, x0:x1] = e.get("patch")
                self._update_layer_label()
                self._invalidate()
            elif k == "road_erase":
                bbox = e.get("bbox")
                if bbox is not None and self._road_erase is not None:
                    x0, y0, x1, y1 = bbox
                    self._road_erase[y0:y1, x0:x1] = e.get("patch")
                self._refresh_road_mask()
            elif k == "road_paint":
                # 一笔涂抹会同时改两处 (认出来的路 + 被清掉的手工擦除层),
                # 所以补丁也成对存, 一次撤销两处一起回到原样。
                rb, rp = e.get("raw_bbox"), e.get("raw_patch")
                eb, ep = e.get("erase_bbox"), e.get("erase_patch")
                if (rb is not None and rp is not None
                        and self._road_mask_raw is not None):
                    x0, y0, x1, y1 = rb
                    self._road_mask_raw[y0:y1, x0:x1] = rp
                    if not bool((self._road_mask_raw > 127).any()):
                        self._road_mask_raw = None
                if (eb is not None and ep is not None
                        and self._road_erase is not None):
                    x0, y0, x1, y1 = eb
                    self._road_erase[y0:y1, x0:x1] = ep
                self._refresh_road_mask()
        except Exception:
            pass

    def _update_layer_label(self):
        try:
            n = int((self._obstacle > 127).sum()) if self._obstacle is not None else 0
            self.lbl_layers.setText(L('rt_l1102')
                                    % (n, len(self._points or [])))
        except Exception:
            pass
        self._update_road_note()
        self._refresh_mode_note()
    def _on_clear_points(self):
        self._push_undo({"kind": "points", "points": list(self._points)})
        self._points = []
        self._refresh_point_items()
        self.lbl_status.setText(L('rt_l1111'))

    def _on_clear_obstacle(self):
        if self._obstacle is None:
            return
        self._push_undo({"kind": "obstacle",
                         "bbox": (0, 0, self._obstacle.shape[1],
                                  self._obstacle.shape[0]),
                         "patch": self._obstacle.copy()})
        self._obstacle[:] = 0
        self._update_layer_label()
        self._invalidate()

    # ────────────────────────── 取帧 / 角色图标 ──────────────────────────
    def _grab_frame_info(self) -> dict:
        """向捕捉器要一帧小地图 + 角色图标模板。

        约定的返回: dict(frame=..., icon_png=..., icon_xy=...) —— 也接受直接
        返回一张图 (老调用方/自检用)。
        """
        out = {"frame": None, "icon_png": None, "icon_xy": None}
        if not callable(self._frame_provider):
            return out
        try:
            r = self._frame_provider()
        except Exception:
            return out
        if r is None:
            return out
        if isinstance(r, dict):
            for k in ("frame", "icon_png", "icon_xy"):
                if r.get(k) is not None:
                    out[k] = r.get(k)
        else:
            out["frame"] = r
        return out

    def _icon_in_frame(self, frame, info):
        """角色图标在这一帧里的中心 (帧坐标); 找不到返回 None。

        这一步是"匹配点 = 角色位置"的全部依据。位置匹配给出的是**这一帧小地图
        落在自备图的哪一块**, 而角色未必在帧的正中 —— 不换上图标中心, 整条
        路线会整体偏移一个固定矢量, 地图上完全看不出来。
        """
        try:
            xy = info.get("icon_xy") if info else None
            if xy:
                return (float(xy[0]), float(xy[1]))
            png = info.get("icon_png") if info else None
            if frame is None or core.cv2 is None:
                return None
            if not png and not self._icon360_dir:
                return None
            # 用**回放引擎那一套**(多候选 + 颜色门), 不用 core 的单候选 locate():
            # 后者是"整帧无掩膜粗扫 + 掩膜梯度精修"两种度量拼起来的, 粗扫挑错
            # 就等于整帧搜错 —— 真机实测它会把黄旗子认成角色箭头。
            # 这里和回放走同一条链路, 才能保证"编辑器里看到的角色位置"就是
            # "跑起来认的位置"。
            _st = core_playback.make_settings(None)
            if self._icon360_dir:
                _st["icon360_dir"] = self._icon360_dir
            ich = core_playback.IconChannel(png, _st)
            if not ich.ok:
                return None
            hit = ich.update(frame, 0.0)
            if hit is None or hit.get("xy") is None:
                return None
            return (float(hit["xy"][0]), float(hit["xy"][1]))
        except Exception:
            return None
    def _frame_to_char(self, frame, info, x, y, what: str, scale: float = None):
        """把"帧中心在自备图上的位置"换算成"角色在自备图上的位置"。

        icon 的偏移是**实时像素**, 要除以比例才能加到地图像素上 —— 比例不是 1
        的时候漏掉这一步, 起点就会偏出去, 而且只在非 1:1 的对齐下才错, 更难
        发现。
        """
        try:
            icon = self._icon_in_frame(frame, info)
            if icon is None or frame is None:
                return float(x), float(y), \
                    L('rt_l1185') % what
            s = max(1e-6, float(scale if scale else (self._mm_scale or 1.0)))
            fh, fw = frame.shape[:2]
            return (float(x) + (icon[0] - fw / 2.0) / s,
                    float(y) + (icon[1] - fh / 2.0) / s,
                    L('rt_l1190') % what)
        except Exception:
            return float(x), float(y), what

    # ────────────────────── 角色当前位置 / 按坐标落点 ──────────────────────
    def _auto_align_from_frame(self, mf, frame) -> bool:
        """用一帧实时小地图**量出**标定 (比例 + 位置), 量准了才写进去。

        手动拖小地图能对齐, 但"拖到差不多"和"拖准了"在界面上长得一模一样 ——
        比例差 5% 就要跑几十像素才看得出来。所以这一步不该是用户自己盯着调,
        而是「获取角色当前位置」的第一步: 标定缺失或者匹配分不够时自动做掉。
        """
        if mf is None or not mf.ok or frame is None:
            return False
        try:
            # **逐档单独匹配, 然后按"可信度"而不是"分数"挑**。
            # 不能直接调 scales=None 那一套: 它把各档混在一起**只按分数排名**,
            # 而小模板在繁忙的图上分数天然虚高 (实测 2.80 档: 93px 模板, 分 0.756,
            # 余量 0.012 —— 冠军是个错档, 真正对的 1.00 档 (分 0.673, 余量 0.202)
            # 排在第二, 却永远不会被看一眼)。逐档跑就能看到每一档自己的余量。
            hit = None
            tried = []
            # **把"刚才那一档量到多少分"带进下一档**: 这一圈是逐档单独调用的,
            # 而全图搜索里最贵的一步是"允许越界"那套 (整图 FFT, 见
            # locate_map_multiscale 的 edge_ref)。不带参照时, 十二档就是十二遍
            # 整图 FFT —— 实测一次「获取角色当前位置」7451ms 里有 4979ms 花在它
            # 上面, 而追不上的档根本不需要算那一步 (结果逐字节不变)。
            _al_ref = 0.0
            for _s in ALIGN_SCALE_LADDER:
                _h = core.locate_map_multiscale(
                    mf.map_bgr, frame, scales=[float(_s)], min_score=0.30,
                    min_margin=0.0, scale_prior=0.0, edge_ref=_al_ref,
                    work_max=ALIGN_WORK_MAX)
                if _h is None:
                    continue
                _sc = float(_h.get("score") or 0.0)
                if _sc > _al_ref:
                    _al_ref = _sc
                _mg = float(_h.get("margin") or 0.0)
                _tp = float(_h.get("tpl") or 0.0)
                tried.append((_s, _sc, _mg, _tp))
                # 准入: 分数够、**余量够**(唯一性)、模板别小到"到处都像"
                if _sc < ALIGN_MIN_SCORE or _mg < ALIGN_MIN_MARGIN \
                        or _tp < ALIGN_MIN_TEMPLATE:
                    continue
                if hit is None or _sc > float(hit.get("score") or 0.0):
                    hit = _h
            if hit is None:
                _best = max(tried, key=lambda t: t[1]) if tried else None
                self._last_align_msg = (
                    L('rt_auto_align_fail') if _best is None
                    else L('rt_auto_align_weak') % (_best[1], _best[2]))
                return False
            # **粗阶梯定档, 再细扫一遍**: 阶梯是 0.35/0.45/… 这样跳的, 落在两档
            # 之间的真值 (比如 1.05) 会被就近吸到 1.00 —— 看着对, 但整块模板在
            # 边缘差十几个像素, 每一拍的定位都因此轻微游走。这里在冠军附近按
            # 1% 扫一圈, 同样是**余量说了算**。
            # ══ 先量**旋转** ═══════════════════════════════════════════════
            # 拼接地图会带着一个固定的角度误差 (见 MapFrame.frame_rot 的说明),
            # 而匹配器不搜角度 —— 差 4° 就能让分数从 0.41 掉到 0.12, 地图再对也
            # 匹配不上。所以"标定"这件事必须把角度一起量出来, 不能只量比例。
            # 在冠军比例上扫一圈 ±12° (2° 一档) 就够: 偏差是**累积漂移**,
            # 现场量到的是个位数; 真要大角度, 界面上的「小地图随角色旋转」
            # 那条通道才是对的工具。
            _base_sc = float(hit.get("scale") or 1.0)
            _rot_hit = None
            _rot_tried = []
            for _d in (-12, -10, -8, -6, -4, -2, 2, 4, 6, 8, 10, 12):
                try:
                    _rr = core.rotate_frame(frame, float(_d))
                except Exception:
                    continue
                if _rr is None:
                    continue
                _h = core.locate_map_multiscale(
                    mf.map_bgr, _rr, scales=[_base_sc], min_score=0.30,
                    min_margin=0.0, scale_prior=0.0, edge_ref=_al_ref)
                if _h is None:
                    continue
                _sc2 = float(_h.get("score") or 0.0)
                _rot_tried.append((_d, _sc2))
                if _rot_hit is None or _sc2 > float(_rot_hit[1] or 0.0):
                    _rot_hit = (_d, _sc2, _h)
            if _rot_hit is not None and _rot_hit[1] >= 0.0:
                # **必须明显赢过"不转"才采纳**: 平地上转一点点分数也会动,
                # 拿那点噪声当结论会让每一张地图都带上一个莫名其妙的角度。
                _zero = 0.0
                for _d, _s2 in _rot_tried:
                    if _d == 0:
                        _zero = _s2
                if _rot_hit[1] > _zero + 0.05 and _rot_hit[1] > 0.30:
                    hit = _rot_hit[2]
                    mf.frame_rot = float(_rot_hit[0])
                    try:
                        frame = (core.rotate_frame(frame, float(_rot_hit[0]))
                                 or frame)
                    except Exception:
                        frame = core.rotate_frame(frame, float(_rot_hit[0])) or frame
                    self._last_align_msg = (
                        L('rt_auto_align_ok') % (self._mm_scale,
                                                 float(hit.get("score") or 0.0),
                                                 float(hit.get("margin") or 0.0))
                        + "  " + L('rt_auto_align_rot') % float(_rot_hit[0]))
            _base = float(hit.get("scale") or 1.0)
            for _k in (-50, -30, -20, -10, -5, 0, 5, 10, 20, 30, 50):
                _s = round(_base * (1.0 + _k / 1000.0), 4)
                if _s <= 0.05 or abs(_s - _base) < 1e-9:
                    continue
                _h = core.locate_map_multiscale(
                    mf.map_bgr, frame, scales=[_s], min_score=0.30,
                    min_margin=0.0, scale_prior=0.0, edge_ref=_al_ref)
                if _h is None:
                    continue
                if float(_h.get("margin") or 0.0) < ALIGN_MIN_MARGIN:
                    continue
                if float(_h.get("tpl") or 0.0) < ALIGN_MIN_TEMPLATE:
                    continue
                if float(_h.get("score") or 0.0) > float(hit.get("score") or 0.0):
                    hit = _h
            cfg = core.align_from_hit(hit, origin=(0.0, 0.0))
            # 对齐本身就是一次"角色在这儿"的观测 (帧心 = 角色), 记下来给下一次
            # 「获取角色当前位置」当先验 —— 那一次是**搜**出来的, 图上有两处一样
            # 的地方时它会跳; 有先验就不会。
            try:
                _ax, _ay = float(hit.get("x", 0.0)), float(hit.get("y", 0.0))
                if _ax or _ay:
                    self._last_pos = (_ax, _ay)
            except Exception:
                pass
            # **把量出来的角度一起带上**: 它必须跟着标定走 (.pfz 里的 align_cfg),
            # 否则关掉窗口再打开, 匹配又回到"不转"的状态 —— 而地图上的角度误差
            # 还在, 于是又匹配不上, 且谁也看不出为什么。
            try:
                cfg["frame_rot"] = float(getattr(mf, "frame_rot", 0.0) or 0.0)
            except Exception:
                cfg["frame_rot"] = 0.0
            self._align = dict(cfg)
            self._mm_scale = float(cfg.get("scale") or 1.0)
            self._start_hit = {"x": float(hit.get("x", 0.0)),
                               "y": float(hit.get("y", 0.0)),
                               "scale": self._mm_scale, "theta": 0.0,
                               "score": float(hit.get("score") or 0.0),
                               "margin": float(hit.get("margin") or 0.0),
                               "ambiguous": bool(hit.get("ambiguous")),
                               "note": L('rt_auto_align_note')}
            self._draw_start_marker()
            self._update_mm_scale_label()
            self._last_align_msg = (
                L('rt_auto_align_ok') % (self._mm_scale,
                                         float(hit.get("score") or 0.0),
                                         float(hit.get("margin") or 0.0)))
            # **量好了就立刻写回 .pfz**: 否则关掉窗口再打开又变"未对齐"。
            self._persist_align()
            return True
        except Exception as exc:
            self._last_align_msg = L('rt_player_pos_err') % (exc,)
            return False

    def _on_locate_player(self):
        """抓一帧实时小地图 -> 定位 + 解角色图标 -> **角色在地图上的坐标**。

        注意这里给的是**角色**的坐标, 不是"这一帧小地图中心"的坐标: 捕捉框是
        用户手画的, 游戏的小地图也常把角色摆在偏一侧 —— 拿帧心顶替, 位置会整体
        偏一个固定矢量, 而在地图上看不出来 (只表现为"路线从旁边过")。
        """
        if self._bgr is None:
            QMessageBox.information(self, L('rt_l1715'), L('rt_l1715b'))
            return
        info = self._grab_frame_info()
        frame = info.get("frame")
        if frame is None:
            QMessageBox.information(
                self, L('rt_l1214'),
                L('rt_l1215'))
            return
        # **多抓几帧**: 单帧既可能被一次误配带走, 也可能把图标认到别的东西上。
        # 而且位置本身自带 ~1 个实时像素级的抖动, 而地图上 1 个像素在实际场景里
        # 往往是半米到一米 —— 用户就是拿这一次测量去"在此加目标点"的。
        # 5 帧取中位再平均 (见 core_playback.locate_player_multi): 第 2 帧起的
        # 定位都走带先验的局部跟踪, 一次才几毫秒, 多抓两帧几乎不花时间。
        frames = [frame]
        for _k in range(4):
            try:
                time.sleep(0.07)
                _fr = (self._grab_frame_info() or {}).get("frame")
            except Exception:
                _fr = None
            if _fr is not None:
                frames.append(_fr)
        try:
            rd = self._make_recdata()
            mf = core_playback.MapFrame(rd)
            if not mf.ok:
                QMessageBox.warning(self, L('rt_l1737'), L('rt_l1737b'))
                return
            icon_png = info.get("icon_png")
            if not icon_png:
                try:
                    icon_png = self._icon_png_bytes()
                except Exception:
                    icon_png = None
            rst = core_playback.make_settings(None)
            # 360° 图标库: 有它, locate_player_multi 里那个 IconChannel 就会逐张比
            # 360 个朝向; 没有才退回现场旋转的老通道。
            if self._icon360_dir:
                rst["icon360_dir"] = self._icon360_dir

            # **上一次已知的位置** = 先验: 上一次取到的位置, 或者刚刚「地图匹配」
            # 量出来的那个位置 (image_xy)。自备图上"两处长得一样"时, 只有它能
            # 决定是哪一处 —— 现场就是"手动校准完，一点获取就跳到地图另一头"。
            # **优先级: 对齐位置 > 上一次取到的位置**。
            # 对齐是"直接量出来"的 (用户刚拖过/自动对齐过), 它不会挑错; 而"上一次
            # 取到的位置"可能本身就是歧义里挑错的那一处 —— 拿它当先验会把错误
            # 一次一次地锁死 (现场: 连续几次取值都停在同一处错的地方)。
            _prior = None
            try:
                _axy = (dict(getattr(mf, "align", None) or {}) or {}).get("image_xy")
                if _axy and len(_axy) == 2:
                    _prior = (float(_axy[0]), float(_axy[1]))
                else:
                    _lp = getattr(self, "_last_pos", None)
                    if _lp and len(_lp) == 2:
                        _prior = (float(_lp[0]), float(_lp[1]))
            except Exception:
                _prior = None

            def _locate(_mf):
                # **多帧**: 单帧既可能被一次误配带走, 也可能把图标认成别的东西;
                # 几帧取中位 (地图位置取匹配分最高的那一帧) 稳得多, 见
                # core_playback.locate_player_multi。
                res = core_playback.locate_player_multi(_mf, frames, rst, icon_png,
                                                        prior=_prior)
                try:
                    self._last_cand_score = float((res or {}).get("cand_score") or 0.0)
                except Exception:
                    self._last_cand_score = 0.0
                return res

            self._last_align_msg = ""
            # **压根没标定时, 别先盲搜一遍再自动对齐。**
            # 老顺序是先 _locate: 没有 align_cfg 时它拿不到比例先验, 只能跑
            # 11 档全图盲搜 (实测 1.3~1.7s); 而紧接着的自动对齐要把"比例是
            # 哪一档"**从头再量一遍** —— 那 1.3 秒买到的结论会被整段丢掉。
            # 先量标定、再定位: 省掉那一段, 而且定位这一遍用上刚量出来的比例。
            # (量不出来时 _align 仍是空的, 下面照样会走盲搜, 结果不变。)
            if not self._align:
                self._auto_align_from_frame(mf, frame)
                if self._align:
                    mf = core_playback.MapFrame(self._make_recdata())
            res = _locate(mf) or {}
            # **标定不可信时先自己量一遍** —— 手动拖出来的对齐差 5% 是常态, 而
            # 5% 就能让位置跑出几十像素; 直接拿它去定位, 用户看到的就是"偏了"。
            # 判据是**匹配分**: 分低说明这把尺子不对, 而不是地图不好。
            if not res.get("map") or float(res.get("score") or 0.0) < 0.60:
                if self._auto_align_from_frame(mf, frame):
                    mf = core_playback.MapFrame(self._make_recdata())
                    res = _locate(mf) or {}
            # ══ **角度没量过就量一次** ═══════════════════════════════════════
            # 这是"位置总是偏一点"最常见的根因, 而且**分数看不出来**: 拼接出来
            # 的地图会带一个固定的角度误差 (见 MapFrame.frame_rot), 而过去的
            # 标定只量比例、不量角度。一张差 4 度的地图照样能找到 0.97 分的
            # "最像的地方" —— 只是那个地方整体偏了一点点, 现场就是"明明在路上,
            # 却定位到路边障碍物上"。
            #
            # 判据不能用分数 (分数恰恰是高的), 要用"**这个角度到底量过没有**"。
            # 每次进 ③ 页只试一次: 自动对齐要一秒多, 量不出来就不再纠缠。
            try:
                _need_rot = (abs(float(getattr(mf, "frame_rot", 0.0) or 0.0)) < 1e-6
                             and not getattr(self, "_rot_probed", False))
            except Exception:
                _need_rot = False
            if _need_rot:
                self._rot_probed = True
                if self._auto_align_from_frame(mf, frame):
                    mf = core_playback.MapFrame(self._make_recdata())
                    res = _locate(mf) or {}
            if not res.get("map"):
                # **认不准就不给坐标**: 以前这里会把一次 0.36 分的误配当成"角色
                # 当前位置"画在地图上, 用户照着它规划, 路线起点和真实位置完全
                # 不在一个地方。现在如实说"没定位到", 并带上这一帧最好的分数。
                _msg = L('rt_player_pos_fail')
                if self._last_align_msg:
                    _msg = L('rt_player_pos_align_fail')
                try:
                    _cs = float(getattr(self, "_last_cand_score", 0.0) or 0.0)
                    if _cs > 0.0:
                        _msg += "\n" + L('rt_pos_cand_score') % _cs
                except Exception:
                    pass
                self.lbl_player_pos.setText(_msg)
                return
            # 位置与图标偏移都由 locate_player_multi 用**同一帧的同一把尺子**算好
            # (比例取那一帧匹配量出来的, 不是 ③ 页存下来的标定)。
            x, y = res["map"]
            # ══ **全图匹配不可信时, 用「地图匹配」的位置核对一下** ═════════════════
            # 自备大地图上"两处长得一样"时, 全图匹配会挑错 —— 现场实测: 分 0.56 /
            # 余量 +0.05, 落在离手动对齐处 **197 像素**的另一处; 而换几个角度重搜、
            # 换几帧重搜, 它都稳稳地落在那儿 (分数甚至更高), 光看分数根本看不出来。
            #
            # 对齐是**直接量出来的** (帧心 = 角色, 见 align_from_hit 的说明), 它不会
            # 挑错; 唯一的问题是"量完之后人可能走开了"。所以拿它在**预测位置附近**
            # 裁一块地图再匹配一次 (这就是一次"带先验的局部搜索"):
            #   * 分数还行  -> 人还在那儿 (对齐没过时) -> 用它, 而且是精修过的位置;
            #   * 分数很差  -> 预测过时了 (人早走了) -> 照旧用全图结果。
            # 判据用**分数**, 不用时间: 内容对不上就是过时, 与人走了多久无关。
            _aligned = None
            try:
                _ac = dict(getattr(mf, "align", None) or {})
                _axy = _ac.get("image_xy")
                if _axy and len(_axy) == 2:
                    _aligned = (float(_axy[0]), float(_axy[1]))
            except Exception:
                _aligned = None
            try:
                _mg_now = float(res.get("margin") or 0.0)
                _sc_now = float(res.get("score") or 0.0)
            except Exception:
                _mg_now, _sc_now = 0.0, 0.0
            if _aligned is not None and (_mg_now < 0.12 or _sc_now < 0.60):
                try:
                    _half = 170.0
                    _x0 = int(max(0, _aligned[0] - _half))
                    _y0 = int(max(0, _aligned[1] - _half))
                    _x1 = int(min(mf.map_w, _aligned[0] + _half))
                    _y1 = int(min(mf.map_h, _aligned[1] + _half))
                    if (_x1 - _x0) >= 48 and (_y1 - _y0) >= 48:
                        _crop = mf.map_bgr[_y0:_y1, _x0:_x1]
                        _hl = core.locate_map_multiscale(
                            _crop, frame, scales=[mf.scale],
                            min_score=0.20, min_margin=0.0)
                        if _hl is not None:
                            _lsc = float(_hl.get("score") or 0.0)
                            _thr = max(0.45, _sc_now - 0.05)
                            if _lsc >= _thr:
                                _lx = float(_hl["x"]) + _x0
                                _ly = float(_hl["y"]) + _y0
                                x, y = _lx, _ly
                                src = "align"
                                _sc = _lsc
                                self._align_pos_used = True
                                self._last_align_msg = (
                                    L('rt_pos_by_align') % (_lsc, _mg_now))
                except Exception:
                    pass
            src = str(res.get("src") or "")
            off = tuple(res.get("off") or (0.0, 0.0))
            _sc = float(res.get("score") or 0.0)
            self._player_pos = (float(x), float(y))
            # 这一次的结果就是"下一次的先验": 图上两处长得一样时, 只有位置能
            # 把候选分开 (见 core.locate_map_multiscale 的 prior_xy)。
            self._last_pos = (float(x), float(y))
            self._draw_player_marker()
            # 精度如实报出来: 这几帧看得是不是同一处、平均了几帧。
            # 用户就是拿这次测量去"在此加目标点"的 —— 地图上 1 个像素在实际场景
            # 里往往是半米到一米, "离散多少"比"分数多少"更该让他看见。
            _prec = ""
            try:
                _pu = int(res.get("pos_used") or 0)
                _ps = float(res.get("pos_spread") or 0.0)
                if _pu >= 2:
                    _prec = L('rt_pos_precision') % (
                        _pu, _ps,
                        L('rt_pos_precision_loose') if _ps > 4.0 else "")
            except Exception:
                _prec = ""
            # **图标为什么没抓到, 直接说出来**。界面上那句"没找到角色图标"有
            # 好几种原因 (模板太小 / 分数不够 / 颜色差太多 / 重捕获被否), 而它们
            # 长得一模一样 —— 现场就是"明明很明显在哪儿, 它就是找不到"。
            _iwhy = ""
            try:
                _iwhy = str(res.get("icon_why") or "")
            except Exception:
                _iwhy = ""
            if src == "icon":
                self.lbl_player_pos.setText(
                    L('rt_player_pos_ok') % (x, y, _sc, off[0], off[1]) + _prec)
            else:
                self.lbl_player_pos.setText(L('rt_player_pos_center') % (x, y, _sc))
                if _iwhy:
                    self.lbl_player_pos.setText(
                        self.lbl_player_pos.text() + "\n"
                        + L('rt_icon_why') % _iwhy)
            # 标定这一拍没量准 -> 只跟一行**短**提示。
            # 长段数字全部去掉 (用户明确说不要那些备注), 但不能不说:
            # 悄悄给一个偏掉的位置, 比什么都不给更糟。
            # 角度是**量出来的还是没量过**, 必须说出来: 没量过时位置会整体偏
            # 一点, 而分数一样漂亮 —— 不说的话用户只会觉得"定位不准"。
            try:
                _fr = float(getattr(mf, "frame_rot", 0.0) or 0.0)
                self.lbl_player_pos.setText(
                    self.lbl_player_pos.text() + "\n"
                    + (L('rt_pos_rot') % _fr if abs(_fr) > 0.05
                       else L('rt_pos_rot_none')))
            except Exception:
                pass
            if _sc < 0.55:
                self.lbl_player_pos.setText(
                    self.lbl_player_pos.text() + "\n" + L('rt_pos_maybe_off'))
            # 几帧之间图标位置对不上 (>6 图素) = 图标读得不稳, 也得说一声
            # (地图位置可能没问题, 但"角色相对框心的偏移"这一项不可信)。
            if float(res.get("spread") or 0.0) > 6.0:
                self.lbl_player_pos.setText(
                    self.lbl_player_pos.text() + "\n" + L('rt_pos_maybe_off'))
            # **唯一性余量**: 分数高不等于位置对 —— 地图上"另一处也很像"时, 冠军
            # 的分数一样高, 两者只差一点点。余量小就如实说"这一处不是唯一的",
            # 而不是把一个看着很漂亮的分当成"认准了"。
            try:
                _mg = float(res.get("margin") or 0.0)
                if _mg < 0.12:
                    _extra = ""
                    try:
                        if _prior is not None:
                            _dd = math.hypot(float(x) - float(_prior[0]),
                                             float(y) - float(_prior[1]))
                            if _dd <= 60.0:
                                _extra = "  " + L('rt_pos_prior_used')
                    except Exception:
                        _extra = ""
                    self.lbl_player_pos.setText(
                        self.lbl_player_pos.text() + "\n"
                        + L('rt_pos_not_unique') % _mg + _extra)
            except Exception:
                pass
            try:
                self.lbl_status.setText(L('rt_player_pos_on_map') % (x, y))
            except Exception:
                pass
        except Exception as exc:
            self.lbl_player_pos.setText(L('rt_player_pos_err') % (exc,))

    def _draw_player_marker(self):
        """把角色当前位置画成一个**带坐标标签**的绿点。"""
        try:
            if self._player_item is not None:
                self.scene.removeItem(self._player_item)
                self._player_item = None
            if self._player_label_item is not None:
                self.scene.removeItem(self._player_label_item)
                self._player_label_item = None
            if not self._player_pos:
                return
            x, y = self._player_pos
            ring = QGraphicsEllipseItem(x - 11, y - 11, 22, 22)
            pen = QPen(QColor(255, 255, 255), 2)
            pen.setCosmetic(True)
            ring.setPen(pen)
            ring.setBrush(QColor(40, 220, 90, 150))
            ring.setZValue(8)
            self.scene.addItem(ring)
            self._player_item = ring
            lab = QGraphicsSimpleTextItem("(%.0f, %.0f)" % (x, y))
            f = QFont()
            f.setPointSizeF(9.0)
            f.setBold(True)
            lab.setFont(f)
            lab.setBrush(QColor(120, 255, 160))
            lab.setPos(x + 13.0, y - 10.0)
            lab.setZValue(9)
            self.scene.addItem(lab)
            self._player_label_item = lab
        except Exception:
            pass

    def _on_copy_player_pos(self):
        if not self._player_pos:
            return
        txt = "%.1f, %.1f" % self._player_pos
        try:
            QGuiApplication.clipboard().setText(txt)
            self.lbl_status.setText(L('rt_player_pos_copied') % txt)
        except Exception:
            pass

    def _on_use_player_as_point(self):
        if not self._player_pos:
            return
        self._add_point(*self._player_pos)
        self.lbl_status.setText(L('rt_player_pos_added')
                                % self._player_pos)

    def _on_add_point_xy(self):
        """按坐标精确添加一个目标点 (弹出输入框, 预填角色当前位置)。"""
        dlg = QDialog(self)
        dlg.setWindowTitle(L('rt_add_point_xy'))
        form = QFormLayout(dlg)
        sp_x = QDoubleSpinBox(dlg)
        sp_y = QDoubleSpinBox(dlg)
        for sp, v in ((sp_x, self._player_pos[0] if self._player_pos else 0.0),
                      (sp_y, self._player_pos[1] if self._player_pos else 0.0)):
            sp.setRange(-100000.0, 100000.0)
            sp.setDecimals(1)
            sp.setSingleStep(1.0)
            sp.setValue(float(v))
        form.addRow(L('rt_point_x'), sp_x)
        form.addRow(L('rt_point_y'), sp_y)
        hint = QLabel(L('rt_add_point_xy_hint'))
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        form.addRow(hint)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, dlg)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() != QDialog.Accepted:
            return
        self._add_point(float(sp_x.value()), float(sp_y.value()))
        self.lbl_status.setText(L('rt_point_added_xy')
                                % (sp_x.value(), sp_y.value()))

    def _add_point(self, x: float, y: float):
        """往目标点列表里追加一个点 (与左键点出来的走同一条路)。"""
        try:
            self._push_undo({"kind":"points", "points":list(self._points)})
            self._points.append((float(x), float(y)))
            self._refresh_point_items()
            self._invalidate()
            self._flush()
        except Exception:
            pass

    def _icon_png_bytes(self):
        """从帧提供者拿到的图标模板字节 (没有就 None)。"""
        try:
            info = self._grab_frame_info()
            if isinstance(info, dict):
                return info.get("icon_png")
        except Exception:
            pass
        return None

    def _set_start(self, x, y, note: str):
        self._start_hit = {"x": float(x), "y": float(y), "scale": self._mm_scale,
                           "theta": 0.0, "score": 1.0, "margin": 1.0,
                           "ambiguous": False, "note": note}
        self._align = core.align_from_hit(
            {"x": float(x), "y": float(y), "scale": self._mm_scale}, origin=(0.0, 0.0))
        self._draw_start_marker()

    _mm_scale = 1.0

    # ────────────────────────── 地图匹配 (手动对齐) ──────────────────────────
    def _on_mm_grab(self):
        """抓一张实时小地图, 按**原始比例**叠上去, 由用户拖到对应位置。"""
        if self._bgr is None:
            QMessageBox.information(self, L('rt_l1208'), L('rt_l1208b'))
            return
        info = self._grab_frame_info()
        frame = info.get("frame")
        if frame is None:
            QMessageBox.information(
                self, L('rt_l1214'),
                L('rt_l1215'))
            return
        self._mm_frame = np.ascontiguousarray(frame)
        self._mm_icon = self._icon_in_frame(self._mm_frame, info)
        self._install_overlay()
        self._sync_mm_bar()
        self.mm_bar.setVisible(True)
        self.mm_bar.raise_()
        self.btn_mm_grab.setEnabled(False)
        fh, fw = self._mm_frame.shape[:2]
        icon_note = L('rt_l1228') if self._mm_icon is not None else L('rt_l1228b')
        self._update_mm_scale_label()
        self.lbl_mm_hint.setText(L('rt_l1230')
                                 % (fw, fh, icon_note))
        self._enter_mode(TOOL_PAN)      # 对齐时必须能拖叠层 -> 回浏览模式
        try:
            if self._mm_item is not None:
                self.view.centerOn(self._mm_item.sceneBoundingRect().center())
        except Exception:
            pass

    def _install_overlay(self):
        """小地图按**原始比例**叠在大地图上, 跟着地图一起缩放。

        这里必须跟地图一起缩放, 不能"钉"在屏幕上:
            图片的像素尺寸就是它在地图上覆盖的范围。要是滚轮放大时它保持屏幕
            大小不变, 那么放大之后它盖住的**地图区域就变小了** —— 你看到的
            图和它实际覆盖的地方对不上, 越放大越对不上 (现场那句"缩放之后和
            小地图匹配不上"就是这个)。而且"确定对齐"记录下来的数据会取决于
            你当时的缩放倍率 —— 那是一种会静默写错的结果。
        跟地图一起缩放则正好相反: 对齐一次, 在任何缩放下都对得上。
        """
        try:
            if self._mm_frame is None or self._bgr is None:
                return
            h, w = self._mm_frame.shape[:2]
            qimg = core.bgr_to_qimage(self._mm_frame)
            if qimg is None or qimg.isNull():
                return
            if self._mm_item is not None:
                try:
                    self.scene.removeItem(self._mm_item)
                except Exception:
                    pass
            it = QGraphicsPixmapItem(QPixmap.fromImage(qimg))
            it.setOpacity(0.62)
            it.setZValue(20)
            it.setTransformationMode(Qt.SmoothTransformation)
            # **钉在屏幕上**: 它永远按小地图的原始像素大小显示, 不随滚轮变。
            # 于是"大地图放大到多少倍才和它对得上"这件事本身**就是**要标定的
            # 比例 —— 这正是用户描述的做法 (调整大地图比例来重叠覆盖)。
            # 放大到 Z 倍时, 这张 260px 的印章覆盖 260/Z 个地图像素, 也就是
            # 1 个地图像素 = Z 个实时像素。
            it.setFlag(QGraphicsItem.ItemIgnoresTransformations, True)
            it.setScale(1.0)
            it.setTransformOriginPoint(0.0, 0.0)
            it.setPos((self._bgr.shape[1] - w / max(1e-6, self._view_zoom())) / 2.0,
                      (self._bgr.shape[0] - h / max(1e-6, self._view_zoom())) / 2.0)
            self.scene.addItem(it)
            self._mm_item = it
        except Exception:
            pass

    def overlay_hit(self, scene_pos) -> bool:
        """点是否落在印章上。

        印章忽略视图变换, 在场景里没有可靠的几何范围, 所以判定在**屏幕坐标**
        里做: 把锚点映到视口坐标, 再按原始像素尺寸框一块。
        """
        try:
            if self._mm_item is None or self._mm_frame is None:
                return False
            anchor = self.view.mapFromScene(self._mm_item.pos())
            h, w = self._mm_frame.shape[:2]
            rect = QRectF(float(anchor.x()), float(anchor.y()),
                          float(w), float(h))
            v = self.view.mapFromScene(scene_pos)
            return rect.contains(QPointF(float(v.x()), float(v.y())))
        except Exception:
            return False

    def begin_overlay_drag(self, scene_pos):
        try:
            if self._mm_item is None:
                return
            self._mm_drag_off = (scene_pos.x() - self._mm_item.pos().x(),
                                 scene_pos.y() - self._mm_item.pos().y())
        except Exception:
            self._mm_drag_off = None

    def is_overlay_dragging(self) -> bool:
        return self._mm_drag_off is not None

    def move_overlay(self, x: float, y: float):
        try:
            if self._mm_item is None:
                return
            self._mm_item.setPos(float(x), float(y))
        except Exception:
            pass

    def _overlay_scene_size(self, zoom: float = None):
        """印章在**场景**里覆盖多大 (它屏幕尺寸固定, 所以这个值随缩放变)。"""
        if self._mm_frame is None:
            return (0.0, 0.0)
        z = max(1e-6, float(self._view_zoom() if zoom is None else zoom))
        h, w = self._mm_frame.shape[:2]
        return (float(w) / z, float(h) / z)

    def _reanchor_overlay(self, old_zoom: float, new_zoom: float):
        """缩放时让印章**中心停在同一块地图内容上**。

        不这么做的话, 缩放会以锚点(左上角)为准, 印章在屏幕上"长"向一边,
        用户得一边缩放一边重新找位置 —— 而缩放恰恰是标定比例的主要动作。
        """
        try:
            if self._mm_item is None or self._mm_frame is None:
                return
            h, w = self._mm_frame.shape[:2]
            o = max(1e-6, float(old_zoom))
            n = max(1e-6, float(new_zoom))
            cx = self._mm_item.pos().x() + w / (2.0 * o)
            cy = self._mm_item.pos().y() + h / (2.0 * o)
            self._mm_item.setPos(cx - w / (2.0 * n), cy - h / (2.0 * n))
        except Exception:
            pass

    def drag_overlay_to(self, scene_pos):
        try:
            if self._mm_item is None or self._mm_drag_off is None:
                return
            self.move_overlay(scene_pos.x() - self._mm_drag_off[0],
                              scene_pos.y() - self._mm_drag_off[1])
        except Exception:
            pass

    def end_overlay_drag(self):
        self._mm_drag_off = None

    def _sync_mm_bar(self):
        """按**当前文案**重算浮动工具条的尺寸, 再重新摆位。

        为什么必须有这一步: 它是 view 的自由浮动子控件 (没进任何布局), 几何尺寸
        只在"显示出来的那一刻" adjustSize() 过一次; 而 _update_mm_scale_label()
        随时会把 label 换成**更长**的句子 —— 最短的那句是"未对齐", 最长的是
        "大地图 0.67x → 比例 0.67x"。控件不会自己变大, 于是那行字和右边两个按钮
        被切掉一半。**新载入的图片**恰恰停在"未对齐"那一档, 所以只有图片这条路
        看得出来 (录制出来的 .pfz 载入后是"已对齐 0.67x（从文件载入…）", 本来就
        把那行撑宽了)。
        """
        try:
            if self.mm_bar is None:
                return
            self.mm_bar.adjustSize()
        except Exception:
            pass
        self._place_mm_bar()

    def _place_mm_bar(self):
        """把浮动控件摆好: 对齐工具条贴顶居中, 缩放滑块贴右侧竖直居中。"""
        try:
            vp = self.view.viewport()
            if self.mm_bar is not None:
                # 尺寸按**现在**的文案算, 再居中 —— 顺序反了就会留着一个旧宽度
                self.mm_bar.adjustSize()
                bw = max(1, int(self.mm_bar.width()))
                if vp.width() - bw - 8 >= 8:
                    x = max(8, min((vp.width() - bw) // 2, vp.width() - bw - 8))
                else:
                    x = 8        # 视口比工具条还窄: 贴左边, 别把它推出屏幕
                self.mm_bar.move(x, 10)
                self.mm_bar.raise_()
            if self.zoom_box is not None:
                hgt = max(150, int(vp.height() * 0.5))
                self.zoom_box.setFixedHeight(hgt)
                self.zoom_box.move(
                    max(0, vp.width() - self.zoom_box.width() - 6),
                    max(0, (vp.height() - hgt) // 2))
                self.zoom_box.raise_()
        except Exception:
            pass

    _ZOOM_MIN = 0.08
    _ZOOM_MAX = 8.0

    def _zoom_to_value(self, z: float) -> int:
        """缩放倍率 -> 滑块刻度 (对数刻度: 小倍率那一段才有足够的精度)。"""
        try:
            z = max(self._ZOOM_MIN, min(self._ZOOM_MAX, float(z)))
            lo, hi = math.log(self._ZOOM_MIN), math.log(self._ZOOM_MAX)
            return int(round((math.log(z) - lo) / (hi - lo) * 1000.0))
        except Exception:
            return 500

    def _value_to_zoom(self, v: int) -> float:
        try:
            lo, hi = math.log(self._ZOOM_MIN), math.log(self._ZOOM_MAX)
            t = max(0.0, min(1.0, float(v) / 1000.0))
            return float(math.exp(lo + (hi - lo) * t))
        except Exception:
            return 1.0

    def _view_zoom(self) -> float:
        try:
            return float(self.view.transform().m11())
        except Exception:
            return 1.0

    def _apply_zoom(self, z: float):
        try:
            self._auto_fit = False
            old = self._view_zoom()
            self._reanchor_overlay(old, float(z))
            self.view.resetTransform()
            self.view.scale(float(z), float(z))
            self._sync_zoom_slider()
            self._update_mm_scale_label()
        except Exception:
            pass

    def _set_mm_hint(self, text: str):
        """写「地图匹配」分组框里那一行提示。

        **它才是用户看得见的那一个**: 同一份状态以前只写给浮在画布上的
        self.lbl_mm (对齐工具条里的那行), 而工具条在没有正在对齐的印章时是
        **隐藏**的 —— 于是存过的标定明明载进来了, 面板上那行却还停在建面板时
        的"未对齐"。两条一起写, 界面才不会自相矛盾。
        """
        try:
            self.lbl_mm_hint.setText(str(text or ""))
        except Exception:
            pass

    def _update_mm_scale_label(self):
        """把"现在这个缩放等于多少比例"实时写出来 —— 它就是标定结果。

        没有正在对齐的印章时**也要更新**: 载入一份存过的标定之后, 印章是收起来
        的, 老实现直接 return, 标签就一直是"未对齐" —— 用户会以为标定没存进去,
        于是每次重开都重新对一遍 (而重复对齐恰恰是最容易把标定越对越歪的一步)。

        **两行文案一起刷新**: self.lbl_mm 在画布上那个浮动的对齐工具条里 (没有
        正在对齐时整条是隐藏的), self.lbl_mm_hint 才是「地图匹配」分组框里一直
        看得见的那一行。以前只写了前者, 所以"存过标定、重开又显示未对齐"这个
        现象一直都在 (载入的标定是好的, 只是没人告诉那一行)。
        """
        try:
            if self._mm_item is not None:
                z = self._view_zoom()
                self.lbl_mm.setText(L('rt_l1418') % (z, z))
                # 对齐进行中: 面板那行正显示"拖到对应位置"的操作说明, 不去抢它
                self._sync_mm_bar()      # 这句比"未对齐"长得多 -> 得把工具条撑开
                return
            sc = float((self._align or {}).get("scale") or 0.0)
            if sc > 0.01:
                self.lbl_mm.setText(L('rt_aligned_saved') % sc)
                self._set_mm_hint(L('rt_l1487') % sc)
            else:
                self.lbl_mm.setText(L('rt_not_aligned'))
                self._set_mm_hint(L('rt_l334'))
            self._sync_mm_bar()
        except Exception:
            pass

    def _on_zoom_slider(self, v: int):
        if self._zoom_syncing:
            return
        self._auto_fit = False
        self._apply_zoom(self._value_to_zoom(v))

    # 三档步长。滚轮一格是 8% —— 那两个按钮的定位是"微调", 步长必须**明显小于**
    # 滚轮, 否则"想调细一点"的人只能得到更粗的结果。
    #   普通点击 = 1%    (差一点点时的主力档)
    #   Ctrl+点击 = 0.1% (极限微调: 把 0.6716 挪到 0.6720 这种)
    #   Shift+点击 = 8%  (就是一格滚轮, 手不用离开按钮)
    ZOOM_STEP = 1.01
    ZOOM_STEP_FINE = 1.001
    ZOOM_STEP_COARSE = 1.08

    def _zoom_step_button(self, text: str, direction: int):
        """缩放条上的 + / − 按钮: 点一下走一档, **按住连续走**。"""
        b = QPushButton(text, self.zoom_box)
        b.setObjectName("ZoomStep")
        b.setFixedSize(20, 20)
        b.setCursor(Qt.PointingHandCursor)
        b.setAutoRepeat(True)          # 按住连发 —— 微调时不用一下一下点
        b.setAutoRepeatDelay(350)
        b.setAutoRepeatInterval(40)
        b.setToolTip(L('rt_zoom_in_tip') if direction > 0
                     else L('rt_zoom_out_tip'))
        b.clicked.connect(lambda _c=False, d=direction: self._nudge_zoom(d))
        return b

    def _zoom_step_factor(self, direction: int) -> float:
        """按当前按下的修饰键取一档的倍率。"""
        try:
            mods = QApplication.keyboardModifiers()
            if mods & Qt.ShiftModifier:
                base = self.ZOOM_STEP_COARSE
            elif mods & Qt.ControlModifier:
                base = self.ZOOM_STEP_FINE
            else:
                base = self.ZOOM_STEP
        except Exception:
            base = self.ZOOM_STEP
        return base if direction > 0 else (1.0 / base)

    def _nudge_zoom(self, direction: int):
        """按一档缩放, 并且**盯住视口中心**缩放 (否则调整时地图会往角上跑)。"""
        try:
            self._auto_fit = False
            z = self._view_zoom()
            f = self._zoom_step_factor(direction)
            nz = max(self._ZOOM_MIN, min(self._ZOOM_MAX, z * f))
            if abs(nz - z) < 1e-9:
                return
            center = self.view.mapToScene(self.view.viewport().rect().center())
            self._apply_zoom(nz)
            new_center = self.view.mapToScene(self.view.viewport().rect().center())
            d = new_center - center
            self.view.translate(d.x(), d.y())
            self._sync_zoom_slider()
        except Exception:
            pass

    def _sync_zoom_slider(self):
        """滚轮之后把滑块拨到对应位置 (两边的状态必须一致)。"""
        try:
            if self.zoom_slider is None:
                return
            self._zoom_syncing = True
            self.zoom_slider.setValue(self._zoom_to_value(self._view_zoom()))
        except Exception:
            pass
        finally:
            self._zoom_syncing = False

    def _on_mm_cancel(self):
        self._teardown_overlay()
        self.lbl_mm_hint.setText(L('rt_l1442'))

    def _teardown_overlay(self):
        try:
            if self._mm_item is not None:
                self.scene.removeItem(self._mm_item)
        except Exception:
            pass
        self._mm_item = None
        self._mm_frame = None
        self._mm_drag_off = None
        try:
            self.mm_bar.setVisible(False)
            self.btn_mm_grab.setEnabled(True)
            self.view.setCursor(Qt.OpenHandCursor)
        except Exception:
            pass

    def _on_mm_confirm(self):
        """把用户摆好的叠层换算成 scale + **角色**位置。

        叠层是按 1:1 摆的, 所以比例恒为 1.0 (自备图 1px = 实时 1px); 位置则是
        叠层左上角 + 角色图标在帧内的偏移量 —— 不是叠层中心。
        """
        try:
            if self._mm_item is None or self._mm_frame is None:
                return
            z = max(1e-6, self._view_zoom())
            bx = float(self._mm_item.pos().x())
            by = float(self._mm_item.pos().y())
            fh, fw = self._mm_frame.shape[:2]
            # 印章在屏幕上是 fw 像素宽, 覆盖地图上 fw/Z 像素 -> 1 个地图像素
            # 等于 Z 个实时像素。这就是"调整大地图比例来重叠覆盖"的换算:
            # **缩放倍率本身就是标定出来的比例**。
            self._mm_scale = float(z)
            cx = bx + fw / (2.0 * z)
            cy = by + fh / (2.0 * z)
            info = {"icon_xy": self._mm_icon}
            px, py, note = self._frame_to_char(self._mm_frame, info, cx, cy,
                                               L('rt_l1481') % z, scale=z)
            self._teardown_overlay()
            self._set_start(px, py, note)
            # **手动对齐也要立刻写回源文件**: 它原来只活在内存里 —— 用户量完
            # 没顺手点「保存地图」就关窗口, 这次对齐等于白量, 下次打开又是
            # "未对齐" (自动对齐那条路一直是这么做的, 这里漏了)。
            # quiet=True: 写盘信息拼在下面那条状态里, 不让它覆盖掉比例与坐标。
            _persisted = self._persist_align(quiet=True)
            _msg = L('rt_l1485') % (z, px, py, ("（%s）" % note) if note else "")
            if _persisted:
                try:
                    _msg += "  " + (L('rt_align_persist_ok')
                                    % os.path.basename(self._align_src))
                except Exception:
                    pass
            self.lbl_status.setText(_msg)
            # 面板那一行也要跟着改成"已对齐" —— 它才是用户一直看得见的那句
            # (画布上那个对齐工具条此时已经收起来了)。
            self.lbl_mm_hint.setText(L('rt_l1487') % z)
        except Exception as exc:
            QMessageBox.warning(self, L('rt_l1489'), L('rt_l1489b') % exc)

    # ────────────────────────── 拖笔的矢量反馈 ──────────────────────────
    def _begin_stroke_item(self, tool, erase: bool):
        try:
            self._stroke_item = None
            if tool != TOOL_OBSTACLE:
                return
            it = QGraphicsPathItem()
            col = QColor(235, 235, 235) if erase else QColor(90, 90, 235)
            pen = QPen(col, float(max(1, int(self._brush))))
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            it.setPen(pen)
            it.setZValue(3)
            self.scene.addItem(it)
            self._stroke_item = it
            self._update_stroke_item()
        except Exception:
            pass

    def _begin_road_stroke(self):
        """道路笔的即时反馈 (认路是抬手才算的, 拖笔期间只画一条笔迹)。"""
        try:
            self._stroke_item = None
            it = QGraphicsPathItem()
            # 左键 = 涂路 (青), 右键 = 擦 (白)。两者颜色必须差得远: 现场就是靠
            # 这条笔迹判断"我现在按的是哪个键"。
            col = (QColor(255, 255, 255) if self._stroke_erase
                   else QColor(80, 230, 255))
            pen = QPen(col, float(max(1, int(self._brush))))
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            it.setPen(pen)
            it.setZValue(25)
            self.scene.addItem(it)
            self._stroke_item = it
            self._update_stroke_item()
        except Exception:
            pass

    def _update_stroke_item(self):
        try:
            if self._stroke_item is None or not self._stroke:
                return
            path = QPainterPath()
            path.moveTo(float(self._stroke[0][0]), float(self._stroke[0][1]))
            for p in self._stroke[1:]:
                path.lineTo(float(p[0]), float(p[1]))
            self._stroke_item.setPath(path)
        except Exception:
            pass

    def _update_crop_item(self):
        try:
            if self._crop_item is None:
                self._crop_item = QGraphicsRectItem()
                pen = QPen(QColor(255, 255, 255), 1, Qt.DashLine)
                pen.setCosmetic(True)
                self._crop_item.setPen(pen)
                self._crop_item.setBrush(QBrush(QColor(255, 255, 255, 40)))
                self._crop_item.setZValue(30)
                self.scene.addItem(self._crop_item)
            x0, y0, x1, y1 = self._crop_rect
            self._crop_item.setRect(QRectF(min(x0, x1), min(y0, y1),
                                           abs(x1 - x0), abs(y1 - y0)))
        except Exception:
            pass

    def _finish_crop(self):
        try:
            r = self._crop_rect
            self._crop_rect = None
            if self._crop_item is not None:
                self.scene.removeItem(self._crop_item)
                self._crop_item = None
            if not r or self._bgr is None:
                return
            x0 = int(min(r[0], r[2]))
            y0 = int(min(r[1], r[3]))
            x1 = int(max(r[0], r[2]))
            y1 = int(max(r[1], r[3]))
            if x1 - x0 < 24 or y1 - y0 < 24:
                self.lbl_status.setText(L('rt_l1570'))
                return
            self._apply_crop(x0, y0, x1 - x0, y1 - y0)
        except Exception:
            pass

    def _apply_crop(self, x, y, w, h):
        """裁剪: 底图与**所有图层**一起裁。

        只裁底图不裁图层, 是最难查的一类错 —— 图层和底图从此错开, 之后所有
        规划都发生在错误的位置上, 而界面上看起来只是"有点偏"。
        """
        try:
            x1, y1 = min(x + w, self._bgr.shape[1]), min(y + h, self._bgr.shape[0])
            x, y = max(0, x), max(0, y)
            w, h = x1 - x, y1 - y
            if w < 1 or h < 1:
                return
            sub = core.crop_bgr(self._bgr, x, y, w, h)
            if sub is None:
                return
            self._bgr = np.ascontiguousarray(sub)
            hh, ww = self._bgr.shape[:2]
            for name in ("_obstacle", "_road_mask", "_road_mask_raw",
                         "_road_erase"):
                lay = getattr(self, name)
                if lay is not None:
                    setattr(self, name, np.ascontiguousarray(
                        lay[y:y + hh, x:x + ww]))

            def shift(p):
                return [float(p[0]) - x, float(p[1]) - y]

            self._points = [(float(p[0]) - x, float(p[1]) - y)
                            for p in self._points
                            if 0 <= p[0] - x < ww and 0 <= p[1] - y < hh]
            if self._start_hit is not None:
                hx = float(self._start_hit.get("x", -1)) - x
                hy = float(self._start_hit.get("y", -1)) - y
                if 0 <= hx < ww and 0 <= hy < hh:
                    self._start_hit["x"] = hx
                    self._start_hit["y"] = hy
                else:
                    self._start_hit = None
                    self.lbl_player_pos.setText(L('rt_l1609'))
            if self._align:
                if self._start_hit is None:
                    self._align = {}
                else:
                    self._align = core.align_from_hit(self._start_hit)
            self.lbl_map.setText(L('rt_l1610') % (ww, hh))
            self._undo = []
            self._update_layer_label()
            self._invalidate()
            self.lbl_status.setText(L('rt_l1614') % (ww, hh))
        except Exception:
            pass

    # ────────────────────────── 位置匹配 ──────────────────────────
    # ────────────────────────── 智能规划 ──────────────────────────
    # ────────────────────────── 载入 / 保存 ──────────────────────────
    def _on_load(self):
        """载入底图 —— **.pfz 与普通图片都收**。

        .pfz 是"源文件": 底图 + 障碍 + 道路 + 目标点 + 标定 + 捕捉器/图标一起
        回来, 打开就能接着改。普通图片只是底图, 其余状态按新图清空。
        """
        path, _f = QFileDialog.getOpenFileName(
            self, L('rt_l1623'), self._card_dir or "",
            L('rt_load_filter') % IMAGE_EXT.replace(",", " *"))
        if not path:
            return
        if not self.set_image_path(path):
            QMessageBox.warning(self, L('rt_l1629'), L('rt_l1629b'))
            return
        if str(path).lower().endswith(".pfz"):
            try:
                self.lbl_map.setText((L('rt_l1624b') % os.path.basename(path)))
            except Exception:
                pass
    def _baked_image(self):
        """把底图 + 所有编辑烘成一张图 (存 BMP 用, 也是"成品图"的样子)。

        与屏幕上看到的同源 (就是 _compose 出来的那层), 再补上画布上那两种
        标记 —— 目标点 (带序号, 最后一个=终点) 与角色位置点。它们不是图层,
        但同样是"编辑的一部分", 不烘进去成品图就和界面对不上。
        """
        try:
            img = self._compose()
            if img is None:
                return None
            out = img.copy()
            if core.cv2 is None:
                return out
            pts = list(self._points or [])
            for i, (px, py) in enumerate(pts):
                last = (i == len(pts) - 1)
                col = (60, 60, 235) if last else (60, 190, 255)
                cx, cy = int(round(float(px))), int(round(float(py)))
                core.cv2.circle(out, (cx, cy), 7, col, -1, core.cv2.LINE_AA)
                core.cv2.circle(out, (cx, cy), 7, (255, 255, 255), 2,
                                core.cv2.LINE_AA)
                core.cv2.putText(out, str(i + 1), (cx + 9, cy - 10),
                                 core.cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                                 (255, 255, 255), 2, core.cv2.LINE_AA)

                sx = int(round(float(self._start_hit.get("x", 0.0))))
                sy = int(round(float(self._start_hit.get("y", 0.0))))
                core.cv2.circle(out, (sx, sy), 9, (255, 200, 0), -1,
                                core.cv2.LINE_AA)
                core.cv2.circle(out, (sx, sy), 9, (255, 255, 255), 2,
                                core.cv2.LINE_AA)
            return out
        except Exception:
            return self._compose()

    def set_card_dir(self, path: str):
        """宿主页把卡片目录告诉面板 (构造时卡片可能还没确定)。"""
        self._card_dir = str(path or "")

    def set_image_path(self, path: str) -> bool:
        """按路径预载底图。**给 .pfz 时会把整份编辑状态一起恢复**。

        这是"能不能接着改"的分水岭:
          * 只当图片载入 -> 底图回来了, 但手画的障碍、认出来的道路、目标点、
            手动对齐的标定全丢 —— 用户看到的是"我编辑过的东西没了", 只能重画;
          * 连数据一起载入 -> 打开就能在原来的基础上改, .pfz 才真的算**源文件**。
        顺带一个更要命的后果: 标定(align_cfg)也是编辑状态的一部分。它丢了以后,
        「获取角色当前位置」会拿 scale=1.0 去匹配 (实际是 0.69), 于是给出的坐标
        整体偏掉、分数还低 —— 而那把尺子恰恰是这一步唯一的依据。
        """
        try:
            p = str(path or "")
            if not p or not os.path.isfile(p):
                return False
            if p.lower().endswith(".pfz"):
                rd = core.RecData.load(p)
                if rd is None:
                    return False
                img = _decode_rec_map(rd)
                if img is None:
                    return False
                self._image_path = p
                self.set_image(img)
                self.load_state_from_recdata(rd)
                return True
            img = load_image_bgr(p)
            if img is None:
                return False
            self._image_path = p
            self.set_image(img)
            return True
        except Exception:
            return False

    def load_state_from_recdata(self, rd):
        """把一份 RecData 里的**编辑状态**灌回面板 (障碍 / 道路 / 目标点 / 标定 …)。

        必须在 set_image() **之后**调用 —— set_image 会把状态清空, 那是给"换一张
        新图"用的; 载入同一张图的存档时, 清空之后紧接着就要灌回来。
        """
        if rd is None or self._bgr is None:
            return False
        hh, ww = self._bgr.shape[:2]
        # **上锁**: 载入期间任何一次 _refresh_road_mask 都会把 .pfz 里
        # "认出来 + 手工擦除"之后的最终掩膜重算一遍 —— 那等于把用户擦掉的
        # 那几笔又画回来 (现场就是这个现象)。
        self._loading_state = True
        # ---- 障碍 / 道路 ----
        for attr, name in (("_obstacle", "block_png"), ("_road_mask", "road_png")):
            raw = getattr(rd, name, None)
            m = _decode_mask(raw, ww, hh)
            if m is None:
                continue
            setattr(self, attr, m)
        if self._road_mask is not None:
            # 存下来的 road_png 已经是"认出来 + 手工擦除"之后的最终结果: 直接当
            # 成"认出来的原始结果", 擦除层从空开始 —— 之后右键擦、左键补都照常。
            self._road_mask_raw = self._road_mask.copy()
            try:
                self._road_erase = np.zeros((hh, ww), np.uint8)
            except Exception:
                pass
        if self._obstacle is None:
            self._obstacle = np.zeros((hh, ww), np.uint8)
        # ---- 目标点 ----
        try:
            pts = [(float(m.get("x", 0.0)), float(m.get("y", 0.0)))
                   for m in (rd.marks or []) if isinstance(m, dict)]
            if pts:
                self._points = pts
        except Exception:
            pass

        # ---- 手动对齐的标定 ----
        try:
            cfg = dict(rd.align_cfg or {})
            if cfg:
                self._align = cfg
                self._mm_scale = float(cfg.get("scale") or 1.0)
                # 把对齐时那个锚点也画回来 (蓝圈) —— 只恢复 _align 不恢复 _start_hit
                # 的话, 界面上"已对齐 0.69x"写着、图上却什么都没有, 用户会以为没载入。
                # 注意**不能走 _set_start()**: 它会用 self._mm_scale 重算 _align,
                # 把刚读出来的 ox/oy 覆盖掉。
                try:
                    xy = cfg.get("image_xy")
                    if isinstance(xy, (list, tuple)) and len(xy) >= 2:
                        self._start_hit = {
                            "x": float(xy[0]), "y": float(xy[1]),
                            "scale": self._mm_scale, "theta": 0.0,
                            "score": float(cfg.get("score") or 0.0),
                            "margin": 1.0, "ambiguous": False,
                            "note": L('rt_align_loaded')}
                except Exception:
                    pass
        except Exception:
            pass
        # ---- 捕捉器 + 角色图标 ----
        try:
            if getattr(rd, "capture", None) or getattr(rd, "icon_png", None):
                self.set_capture_info(getattr(rd, "capture", None),
                                      getattr(rd, "icon_png", None))
        except Exception:
            pass
        # ---- 界面刷新 ----
        self._loading_state = False
        # **一步一步各管各的 try**: 以前是一整块 —— 前面任何一步抛异常, 后面那句
        # _update_mm_scale_label() 就被一起跳过, 面板上就停在"未对齐"。而"标定有
        # 没有载进来"恰恰是这一步唯一要回答的问题, 不能被别的图层问题连坐。
        for _step in (self._rebuild_layer, self._refresh_point_items,
                      self._draw_start_marker, self._update_layer_label,
                      self._update_mm_scale_label):
            try:
                _step()
            except Exception:
                pass
        # 载入了什么, 从"地图匹配"那行的比例和各图层有没有内容就能看出来 ——
        # 面板上不留"已恢复 XXX"这类说明 (用户明确不要)。
        return True

    def _on_open_dir(self):
        """在资源管理器里打开卡片文件夹 (地图与路线都存在这里)。"""
        d = self._card_dir
        if not d:
            QMessageBox.information(self, L('rt_l1692'), L('rt_l1692b'))
            return
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            pass
        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))
        except Exception as exc:
            QMessageBox.warning(self, L('rt_l1703'), L('rt_l1703b') % exc)

    def _make_recdata(self):
        """当前编辑状态 -> RecData (保存与"获取角色当前位置"共用)。

        只产出一份, 是为了让**预览/定位看到的地图**与**最终存下来**的完全一致:
        各写一份的话, 迟早出现"定位时用的障碍和存下来的不是同一张"。
        """
        rd = core.RecData()
        rd.src_kind = "imported"
        rd.map_w = int(self._bgr.shape[1]) if self._bgr is not None else 0
        rd.map_h = int(self._bgr.shape[0]) if self._bgr is not None else 0
        rd.map_origin = [0.0, 0.0]
        try:
            if self._bgr is not None:
                _ok, _buf = core.cv2.imencode(".png", self._bgr)
                rd.map_png = _buf.tobytes() if _ok else None
        except Exception:
            rd.map_png = None
        for _attr, _layer in (("block_png", self._obstacle),
                              ("road_png", self._road_mask)):
            try:
                if _layer is None:
                    continue
                _ok2, _buf2 = core.cv2.imencode(".png", _layer)
                if _ok2:
                    setattr(rd, _attr, _buf2.tobytes())
            except Exception:
                pass
        rd.marks = [{"k": "route", "x": float(px), "y": float(py),
                     "t": 0.0, "i": 0} for (px, py) in self._points]
        rd.align_cfg = dict(self._align or {})
        # 捕捉器配置与角色图标: 由宿主页通过 set_capture_info 给它, 保存时一起
        # 写进 .pfz —— 这样重开软件不用重新框、重新抠。
        try:
            rd.capture = dict(getattr(self, "_capture_cfg", None) or {})
            if getattr(self, "_icon360_dir", ""):
                rd.capture["icon360_dir"] = self._icon360_dir
            rd.icon_png = getattr(self, "_icon_png", None) or None
        except Exception:
            pass
        return rd

    def set_capture_info(self, cfg, icon_png, icon360_dir=None):
        """宿主页把「捕捉器配置 + 角色图标模板 + 360° 图标库目录」交给编辑面板。

        库目录也可以直接塞在 cfg 里 (宿主页写 .pfz 的 capture 字段时就是这么放的),
        于是从 .pfz 恢复这条路不必多传一个参数。
        """
        try:
            self._capture_cfg = dict(cfg or {}) if isinstance(cfg, dict) else {}
        except Exception:
            self._capture_cfg = {}
        try:
            self._icon_png = bytes(icon_png) if icon_png else None
        except Exception:
            self._icon_png = None
        try:
            d = icon360_dir
            if not d and isinstance(self._capture_cfg, dict):
                d = self._capture_cfg.get("icon360_dir")
            self._icon360_dir = str(d or "")
        except Exception:
            self._icon360_dir = ""

    def _persist_align(self, quiet: bool = False) -> bool:
        """把刚量出来的标定**立刻写回 .pfz**, 免得关掉窗口就丢。

        现场: 用户点「获取小地图」量好了标定 (界面写着"已对齐 0.69x"), 但它只存在
        内存里 —— 关掉设置窗口、再双击卡片打开, 又变回"未对齐", 还得重量一遍。
        标定是用户**刚花鼠标量出来**的东西, 不该因为没顺手点「保存地图」就没了。

        只改 .pfz 里的 align_cfg (+ 蓝圈锚点), 其余字段原样保留 —— 用户没点保存
        时, 不该被悄悄写进别的改动。**没存过盘就什么都不做** (不凭空造文件)。

        quiet=True: 只写盘, 不动状态行 —— 给「确定对齐」用, 那一步自己有更该显示的
        结果 (比例 + 角色坐标), 拼在一条里比被覆盖掉好。
        """
        try:
            src = str(getattr(self, "_image_path", "") or
                      getattr(self, "saved_path", "") or "")
            if not src.lower().endswith(".pfz") or not os.path.isfile(src):
                return False
            if not self._align:
                return False
            rd = core.RecData.load(src)
            if rd is None:
                return False
            cfg = dict(self._align or {})
            sh = getattr(self, "_start_hit", None) or {}
            if not cfg.get("image_xy") and sh:
                cfg["image_xy"] = [float(sh.get("x", 0.0)),
                                   float(sh.get("y", 0.0))]
            rd.align_cfg = cfg
            if not rd.save(src):
                return False
            if not quiet:
                try:
                    self.lbl_status.setText(
                        L('rt_align_persist_ok') % os.path.basename(src))
                except Exception:
                    pass
            self._align_src = src
            return True
        except Exception:
            return False

    def _ask_save_name(self) -> str:
        """弹出命名窗口, 返回名字 (取消返回空串)。

        **不用 QInputDialog**: 它的 OK / Cancel 是 Qt 内建按钮, 走 Qt 自己的翻译
        文件 —— 与软件的语言设置无关, 所以界面全中文时那俩按钮还是英文。
        自己搭一个, 按钮文字走多语言表, 才能跟软件语言一致。
        抽成独立方法还让自检能直接替换掉这个模态窗口。
        """
        dlg_save = QDialog(self)
        dlg_save.setWindowTitle(L('rt_save_map_title'))
        _form = QFormLayout(dlg_save)
        _edit_name = QLineEdit(dlg_save)
        _edit_name.setText(L('rt_save_map_default'))
        _edit_name.selectAll()
        _form.addRow(L('rt_save_map_name'), _edit_name)
        _hint = QLabel(L('rt_save_map_hint'))
        _hint.setObjectName("Hint")
        _hint.setWordWrap(True)
        _form.addRow(_hint)
        _bb = QDialogButtonBox(dlg_save)
        _bb.addButton(L('btn_ok'), QDialogButtonBox.AcceptRole)
        _bb.addButton(L('btn_cancel'), QDialogButtonBox.RejectRole)
        _bb.accepted.connect(dlg_save.accept)
        _bb.rejected.connect(dlg_save.reject)
        _form.addRow(_bb)
        _edit_name.returnPressed.connect(dlg_save.accept)
        if dlg_save.exec() != QDialog.Accepted:
            return ""
        return str(_edit_name.text() or "").strip()

    def _on_save(self):
        """保存地图: .pfz (最终数据文件) + .bmp (烘好的成品图)。

        .pfz 装的是**结构化数据**: 底图 PNG、道路掩膜、障碍掩膜、道路/墙色、
        目标点、标定 —— 有它就能重算通行性, 不用猜用户当时涂了哪里。
        .bmp 是给人看的: 界面上那些编辑 (道路/障碍/目标点/角色位置) 全烘进去。
        """
        try:
            from PySide6.QtWidgets import QInputDialog
            if self._bgr is None:
                QMessageBox.information(self, L('rt_l1715'), L('rt_l1715b'))
                return
            base_dir = self._card_dir
            if not base_dir:
                base_dir = QFileDialog.getExistingDirectory(self, L('rt_l1719'))
                if not base_dir:
                    return
            try:
                os.makedirs(base_dir, exist_ok=True)
            except Exception:
                pass
            name = self._ask_save_name()
            if not str(name or "").strip():
                return
            safe = "".join(c for c in str(name).strip()
                           if c not in '\\/:*?"<>|').strip() or L('rt_default_map_name')
            pfz_path = os.path.join(base_dir, safe + ".pfz")
            bmp_path = os.path.join(base_dir, safe + ".bmp")

            baked = self._baked_image()
            if baked is None or not save_image_bgr(bmp_path, baked):
                QMessageBox.warning(self, L('rt_l1737'),
                                    L('rt_l1738'))
                return

            # 底图存**没叠过**的原图 (数据要干净), 叠加部分交给掩膜字段
            rd = self._make_recdata()
            if not rd.save(pfz_path):
                QMessageBox.warning(self, L('rt_l1772'), L('rt_l1772b'))
                return
            self.saved_path = pfz_path
            try:
                self.saved.emit(pfz_path)
            except Exception:
                pass
            self.lbl_status.setText(
                L('rt_l1780')
                % (os.path.basename(pfz_path), os.path.basename(bmp_path),
                   int((self._road_mask > 127).sum())
                   if self._road_mask is not None else 0,
                   int((self._obstacle > 127).sum())
                   if self._obstacle is not None else 0,
                   len(self._points or [])))
            QMessageBox.information(
                self, L('rt_l1788'),
                L('rt_l1789')
                % (os.path.basename(pfz_path), os.path.basename(bmp_path)))
        except Exception as exc:
            QMessageBox.warning(self, L('rt_l1794'), L('rt_l1794b') % exc)
