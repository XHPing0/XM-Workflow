# -*- coding: utf-8 -*-

























from __future__ import annotations
import base64 as _afb
_afk = b'\xd4IZ\x19U]?.e\x88\x0c\xeaJx\xc2\x0cu\xa4\xce\x13\x06\x0c\xe3\xa1'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import json
import math
import os
import queue as _queue
import threading
import time
from typing import List, Optional, Tuple

import numpy as np

# OpenCV: 只在校准那条路上用 (抠图标块 / 灰度转换)。**允许失败** —— 没装 opencv
# 时校准按钮报错即可, 不能因此让整个录制页打不开。
try:
    import cv2
except Exception:                                            # pragma: no cover
    cv2 = None

from PySide6.QtCore import (QPoint, QRect, QRectF, Qt, QTimer, QObject,
                            QUrl, Signal)
from PySide6.QtGui import (QColor, QFont, QImage, QPainter, QPainterPath, QPen,
                           QPixmap, QDesktopServices)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
                               QDoubleSpinBox, QFileDialog, QFormLayout,
                               QFrame, QLineEdit, QSpinBox,
                               QGridLayout, QGraphicsEllipseItem,
                               QGraphicsPathItem, QGraphicsSimpleTextItem,
                               QGraphicsScene, QGraphicsView, QGroupBox,
                               QHBoxLayout, QInputDialog, QLabel,
                               QMessageBox, QPlainTextEdit, QPushButton,
                               QTabWidget, QVBoxLayout, QWidget)

from mainapp.quseqi.fangdaqi import (
    _bring_window_to_front,
    _get_client_rect_screen,
    _get_virtual_screen_rect,
    _grab_region_image,
)

from mainapp.zujian import pathfinder_core as core

# 界面文案走多语言表 (本窗口原先全是硬编码中文, 换语言后整页不跟着变)。
from mainapp.zujian.lang_table import t as L

from mainapp.zujian.pathfinding_capturebox import CaptureBoxOverlay
from mainapp.zujian.pathfinding_navdisc import NavDiscOverlay




_x499f = QColor(0, 160, 255)



REC_ICON_TRACK_DEG = 90.0

# ── 「回放日志」窗口 ────────────────────────────────────────────────────
# 行数上限是硬性的: 控制环 20 拍/秒, 跑十分钟就是上万条 —— 不封顶会一直吃内存,
# 滚动也会越来越钝。2000 行足够翻回上一次起步, 看清"起点当时是怎么定出来的"。
_PLAY_LOG_MAX_LINES = 2000
_PLAY_LOG_QSS = ("QPlainTextEdit { border: 1px solid #666; border-radius: 6px;"
                 " background: #141414; color: #D8DCE2; font-size: 9pt; }")

# 「④ 寻路设置」页的键位默认值: 前后左右 + 加速。
# 这几个键是**执行侧**按键时要用的 (寻路执行时按着它们走路), 存在卡片参数里。
DEFAULT_PATH_KEYS = {"前": "W", "后": "S", "左": "A", "右": "D", "加速": "SHIFT"}

# 单独按下的修饰键 -> 键名。通用快捷键那边(只认组合键)是忽略单独修饰键的,
# 但"加速"这种键偏偏就是 SHIFT 本身, 所以这里要能收下它。
_MOD_KEY_NAMES = {int(Qt.Key_Shift): "SHIFT", int(Qt.Key_Control): "CTRL",
                  int(Qt.Key_Alt): "ALT", int(Qt.Key_Meta): "WIN"}


def _make_path_key_button(value: str):
    """键位输入框: 复用软件设置里那支快捷键输入框 —— **点一下, 按下要用的键**。

    与通用快捷键输入框的两点差别 (现场需要):
      * 允许**单个修饰键** (加速键就是 SHIFT);
      * Delete / Backspace 清空 (回落默认键), Esc 取消本次录入。

    值就是键名 (W / SHIFT / CTRL+W), 执行侧按名字按键。
    拿不到那支控件时退回普通输入框 (手打键名), 至少不挡着用。
    """
    try:
        from mainapp.zujian.settings_dialog import KeyCaptureButton
    except Exception:
        e = QLineEdit()
        e.setText(str(value or ""))
        e.setFixedWidth(88)
        e.setMaxLength(16)
        e.setAlignment(Qt.AlignCenter)
        e.setToolTip(L('pf_key_fill_tip'))
        return e

    class _PathKeyButton(KeyCaptureButton):
        # 捕获态文案: 设置面板那句「请按新的快捷键… (Esc 取消)」有 14 个字,
        # 塞进这么窄的框里会被截成「的快捷键… (Esc」—— 这里只留最短的提示。
        # (文案走多语言, 且必须短: 框只有 88px 宽, 见 tools/pf_ui_slim_check.py)
        # 这两个类常量只是基类的兜底: 本类的 _refresh_text/_cap_text/
        # _unset_text 全部覆盖了, 而且每次都现查多语言表 (运行期换语言也跟得上)。
        # 值仍然取自 L(), 免得万一走到基类那条路时冒出一句写死的中文。
        CAPTURE_TEXT = L('pf_key_capture')
        UNSET_TEXT = L('pf_key_unset')

        @staticmethod
        def _cap_text() -> str:
            try:
                return str(L('pf_key_capture'))
            except Exception:
                return str(L('pf_key_capture'))

        @staticmethod
        def _unset_text() -> str:
            try:
                return str(L('pf_key_unset'))
            except Exception:
                return str(L('pf_key_unset'))

        def set_hotkey_text(self, text):
            # 我们的键名不走快捷键那套规范化 (SHIFT 在那边算"修饰键"、过不了校验)
            self._hotkey = str(text or "").strip().upper()
            self._refresh_text()

        def hotkey_text(self):
            return str(getattr(self, "_hotkey", "") or "")

        def _refresh_text(self):
            if getattr(self, "_capturing", False):
                self.setText(self._cap_text())
                return
            self.setText(str(getattr(self, "_hotkey", "") or "")
                         or self._unset_text())

        def _mods_text(self):
            """当前按住的修饰键 -> 名字 (按 CTRL/SHIFT/ALT/WIN 的固定顺序)。"""
            held = set(getattr(self, "_held_mods", ()) or ())
            return [nm for nm, kk in (("CTRL", Qt.Key_Control),
                                      ("SHIFT", Qt.Key_Shift),
                                      ("ALT", Qt.Key_Alt),
                                      ("WIN", Qt.Key_Meta))
                    if int(kk) in held]

        def _commit(self, text: str):
            self.set_hotkey_text(text)
            self._held_mods = set()
            self._finish_capture()
            try:
                self.captured.emit(self.hotkey_text())
            except Exception:
                pass

        def keyPressEvent(self, event):
            if not getattr(self, "_capturing", False):
                super().keyPressEvent(event)
                return
            key = int(event.key())
            if key in (int(Qt.Key_Delete), int(Qt.Key_Backspace)):
                self._commit("")
                return
            if key in _MOD_KEY_NAMES:
                # 修饰键**先不落定**: 它多半是组合键的前半段 (Ctrl -> 再按 K
                # 就是 CTRL+K)。只记下"它按住了"; 等松手时还没有别的键,
                # 才把它本身作为结果 —— 加速键就是 SHIFT 单独一个键。
                # (这也是"按 Shift 没反应"那个 bug 的正解: 之前既不能立刻收下,
                #  也不能等 —— 直接被当成纯修饰键跳过了。)
                self._held_mods = set(getattr(self, "_held_mods", ()) or ())
                self._held_mods.add(key)
                return
            self._held_mods = set()
            super().keyPressEvent(event)

        def keyReleaseEvent(self, event):
            if not getattr(self, "_capturing", False):
                super().keyReleaseEvent(event)
                return
            key = int(event.key())
            if key in _MOD_KEY_NAMES:
                # 松手了还没等到别的键 -> 就是这个修饰键本身
                held = set(getattr(self, "_held_mods", ()) or ())
                held.add(key)
                self._held_mods = held
                self._commit("+".join(self._mods_text())
                             or _MOD_KEY_NAMES.get(key, ""))
                return
            super().keyReleaseEvent(event)

    b = _PathKeyButton(str(value or ""))
    b.set_hotkey_text(str(value or ""))
    b.setMinimumWidth(88)
    b.setMaximumWidth(120)
    b.setToolTip(L('pf_key_btn_tip'))
    return b


# ---- 回放页预览用的纯数据辅助 (回放引擎已删除, 这几支只服务 UI) --------------

def _pfz_map_gray(rd):
    """RecData 里的大地图 PNG -> 灰度图 (预览用)。失败返回 None。"""
    try:
        if core.np is None or core.cv2 is None or rd.map_png is None:
            return None
        buf = core.np.frombuffer(rd.map_png, dtype=core.np.uint8)
        bgr = core.cv2.imdecode(buf, core.cv2.IMREAD_COLOR)
        if bgr is None:
            return None
        return core.to_gray_bgr(bgr)
    except Exception:
        return None


def _pfz_mark_label(m) -> str:
    """标记点旁边的文本: 优先显示「一共推了多少像素」, 没有位移再退回角度。

    录制侧打点那一套已经删除, 但 .pfz 里的标记点还在 (「③ 地图编辑」页的
    检测点就是标记点), 回放页预览仍要把它们标出来。
    """
    if not isinstance(m, dict):
        return ""
    dx = m.get("dx") or []
    if dx:
        try:
            return "%dpx" % sum(int(v) for v in dx)
        except Exception:
            pass
    if "dpsi" in m:
        try:
            return L('pf_mark_deg_nomove') % float(m.get("dpsi", 0.0))
        except Exception:
            pass
    return ""


def _pfz_poly_len(pts) -> float:
    """折线总长 (px)。"""
    try:
        return float(sum(
            math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            for i in range(1, len(pts))))
    except Exception:
        return 0.0


def _pfz_project(pts, x: float, y: float):
    """把 (x, y) 投到折线上, 返回折线上最近的那一点。

    标记点用投影钉在路线上 —— 路线可能是精修过的折线, 与录制坐标差几像素,
    直接按录制坐标画就会和路线错开。
    """
    best = None
    best_d = None
    for i in range(1, len(pts)):
        ax, ay = pts[i - 1]
        bx, by = pts[i]
        ex, ey = bx - ax, by - ay
        l2 = ex * ex + ey * ey
        if l2 < 1e-9:
            continue
        t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / l2))
        qx, qy = ax + ex * t, ay + ey * t
        d = (x - qx) ** 2 + (y - qy) ** 2
        if best_d is None or d < best_d:
            best_d = d
            best = (qx, qy)
    return best


def _xc1a4(size: int = 9, bold: bool = False) -> QFont:
    f = QFont(_afd('mSA5azouUEgRqFWLAh2r'))
    f.setPointSize(size)
    f.setBold(bold)
    return f


def _get_bound_hwnd() -> int:
    
    try:
        from mainapp.zujian import window_binding
        info = window_binding.load_binding_info()
        if not info:
            return 0
        try:
            resolve = window_binding.resolve_bound_hwnd
        except AttributeError:
            resolve = None
        if resolve is not None:
            return int(resolve(info) or 0)
        return int(info.get(_afd('vD40fQ=='), 0) or 0)
    except Exception:
        return 0


def _xd2d8(node_item) -> int:
    
    try:
        params = dict(getattr(node_item, _afd('pCgoeDgu'), None) or {}) if node_item is not None else {}
        if not params:
            return 0
        from mainapp.zujian.window_target_store import resolve_card_target_hwnd
        return int(resolve_card_target_hwnd(params) or 0)
    except Exception:
        return 0


def _xcead():
    
    theme = _afd('MPP08dzv')
    try:
        from mainapp.zujian import app_settings
        theme = str(app_settings.load_settings().get(_afd('MPHh8PfF2YbEbbBl'), _afd('MPP08dzv')) or _afd('MPP08dzv'))
    except Exception:
        pass
    if theme == _afd('MtPN8dzv'):
        return QColor(36, 38, 42), QColor(48, 50, 55), QColor(225, 225, 225), QColor(90, 94, 100)
    return QColor(245, 246, 248), QColor(255, 255, 255), QColor(40, 40, 40), QColor(205, 208, 214)


def _xdb2e() -> str:
    try:
        return _afd('Mebh8eLyYA==') + time.strftime(_afd('8RB/dHA5YAstrUHPGQ=='))
    except Exception:
        return _afd('Mebh8eLy')


def _x3a31(img):
    
    try:
        if img is None or img.isNull():
            return None
        c = img.convertToFormat(QImage.Format_ARGB32)
        h, w = c.height(), c.width()
        if h <= 0 or w <= 0:
            return None
        buf = np.frombuffer(c.constBits(), dtype=np.uint8)
        bpl = c.bytesPerLine()
        if buf.size < h * bpl:
            return None
        a = buf[: h * bpl].reshape(h, bpl)[:, : w * 4].reshape(h, w, 4)
        return a.copy()
    except Exception:
        return None


def _xdf59(bgra):
    
    try:
        if bgra is None or bgra.ndim != 3 or bgra.shape[2] < 4:
            return None
        b = np.ascontiguousarray(bgra)
        h, w = b.shape[:2]
        return QImage(b.data, w, h, w * 4, QImage.Format_ARGB32).copy()
    except Exception:
        return None






_x4f08 = {}


def _x4287(img, shape: str = "rect"):
    """预览用: 转成带透明通道的图。

    唯一的作用是**在「捕捉范围 = 圆形」时**把圆外压成透明, 贴合圆形小地图的
    观感 —— 它从来不是「捕捉框是圆的」那个意思。

    但这里曾经**无条件**按圆来压, 于是矩形小地图的四个角被凭空切掉: ① 捕捉器
    预览、② 实时小地图预览、以及交给路线编辑器的那一帧, 全都变成圆的。现场
    表现就是「我游戏的地图明明是方的, 工具里永远是圆的」 —— 从预览上一眼就能
    看出不对, 但没人会怀疑是显示层干的。所以形状必须由调用方传进来。
    """
    try:
        if img is None or img.isNull():
            return img
        if str(shape or "").lower().startswith("r"):
            # 矩形: 一个像素都不动, 原样显示。
            return img
        bgra = _x3a31(img)
        if bgra is None:
            return img
        h, w = bgra.shape[:2]
        if h < 8 or w < 8:
            return img
        key = (w, h)
        m = _x4f08.get(key)
        if m is None:
            yy, xx = np.mgrid[0:h, 0:w]
            rr = np.sqrt((xx - (w - 1) / 2.0) ** 2 + (yy - (h - 1) / 2.0) ** 2)
            r = min(w, h) / 2.0 * 0.985
            m = np.clip((r - rr) / 1.5, 0.0, 1.0).astype(np.float32)
            if len(_x4f08) > 8:
                _x4f08.clear()
            _x4f08[key] = m
        out = bgra.copy()
        out[:, :, 3] = (out[:, :, 3].astype(np.float32) * m).astype(np.uint8)
        q = _xdf59(out)
        return q if q is not None else img
    except Exception:
        return img





class _x4dca(QGraphicsView):
    







    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setBackgroundBrush(QColor(24, 24, 24))
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)

    def wheelEvent(self, ev):
        try:
            ang = ev.angleDelta().y()
            if ang != 0:
                f = 1.25 if ang > 0 else 0.8
                self.scale(f, f)
                ev.accept()
                return
        except Exception:
            pass
        super().wheelEvent(ev)





class _x46b2(QObject):
    

    frame_done = Signal(object)



class PathfindingRecordingDialog(QDialog):
    

    def __init__(self, parent=None, main_window=None):
        super().__init__(parent)
        self._main_window = main_window
        self._node_item = None
        self._region_rect = None
        self._cap_box = None
        self._cap_offset = None
        # 「2D 导航盘」: 屏幕上那个"鼠标该在哪活动"的圈。它与捕捉器是两个并列
        # 的摆放物 —— 捕捉器框的是**读**哪里 (小地图), 导航盘框的是**写**哪里
        # (鼠标)。两者都是客户区坐标, 都跟着游戏窗口走。
        self._nav_disc = None
        self._player_heading = None
        self._follow_window = True
        self._bound_hwnd = 0
        self._last_window_rect = None


        self._countdown_left = 0
        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(1000)
        self._countdown_timer.timeout.connect(self._on_countdown_tick)
        self._pending_rec_start = False


        self._recording = False
        self._paused = False
        self._tracker = None
        self._stitcher = None
        # 录制里的**工作量统计**: 15 帧/秒 时处理不过来会表现为"地图卡住不动",
        # 光看画面分不清是"没抓到帧"还是"抓到了处理不过来"。这两个数直接写在
        # 状态栏上, 现场一眼能判断。
        self._rec_busy = False
        self._proc_ms = 0.0
        self._skip_frames = 0



        self._rec_icon_png = b""
        # ══ 四个朝向各抠一张 (用户报的"这款 2D 游戏里图标会随朝向变形") ═══════
        # {朝向角度: PNG 字节}。正北那份同时是"主模板"(_rec_icon_png), 所以只抠
        # 了一张的老流程一个字节都不变; 有两张以上时引擎按**实测形状**生成 360°
        # 模板 (见 core.IconNCC 的 anchors / pathfinder_playback.load_icon_quads)。
        self._rec_icon_quads: dict = {}
        # 空 dict = 还没量过。生成库时要么写成检测结果, 要么写成失败的说明。

        self._record_points: dict = {}
        self._rec_icon = None
        self._rec_icon_prior = None
        self._last_render = 0.0
        self._frames = 0
        self._lost_frames = 0




        self._rec_thread = None
        self._rec_stop = None
        self._rec_queue = None
        self._stitcher_lock = threading.Lock()
        self._rec_bridge = _x46b2()
        self._rec_bridge.frame_done.connect(self._on_worker_frame_done)
        self._dropped_frames = 0
        self._anchor_good = False
        self._last_player_pos = None


        self._map_tiles = {}
        self._map_fitted = False
        self._path_item = None
        self._player_dot = None

        # ③ 地图编辑页的编辑面板在 _build_tab_map_edit 里创建 (它自带
        # 「载入 / 更换」与「保存地图」, 这里不用再存一份地图状态)。
        self.edit_panel = None

        self.setWindowTitle(L('pf_win_title'))
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        self._apply_theme()
        self._build_ui()


        # ---- 回放页 ---------------------------------------------------------
        # 本页负责: 载入 .pfz (地图 + 路线 + 目标点) 画静态预览, 以及**跑一回**:
        # 引擎在 mainapp/zujian/pathfinder_playback.py (纯逻辑), 线程/抓帧/注入
        # 在 pathfinder_playback_panel.py。参数在「⑤ 寻路设定」页。
        self._play_rd = None
        self._play_pfz_path = ""
        self._play_map_gray = None
        self._play_map_origin = (0.0, 0.0)
        self._play_points: List[List[float]] = []
        self._play_total = 0.0
        self._play_marks: List[dict] = []
        # 回放引擎 (⑤ 页设定 + ④ 页控制) 的界面侧句柄
        self._play_ctl = None
        self._play_overlay = None

        self._capture_timer = QTimer(self)
        self._capture_timer.timeout.connect(self._on_capture_tick)

        self._preview_timer = QTimer(self)
        self._preview_timer.setInterval(150)
        self._preview_timer.timeout.connect(self._refresh_capture_preview)
        self._preview_timer.start()




    def _apply_theme(self):
        bg, panel, text, border = _xcead()
        theme = _afd('MPP08dzv')
        try:
            from mainapp.zujian import app_settings as _as
            theme = str(_as.load_settings().get(_afd('MPHh8PfF2YbEbbBl'), _afd('MPP08dzv')) or _afd('MPP08dzv'))
        except Exception:
            pass
        dark = theme == _afd('MtPN8dzv')
        hover_bg = _afd('93w7LTFuWw==') if dark else _afd('9yw7f2Y7WQ==')
        hover_text = text.name()
        popup_border = _afd('9387LzRrXg==') if dark else _afd('9ys8emA+Wg==')
        self.setStyleSheet(
            f"QDialog {{ background: {bg.name()}; }}"
            f"QWidget {{ color: {text.name()}; font-size: 9pt; }}"
            f"QGroupBox {{ border: 1px solid {border.name()}; border-radius: 6px;"
            f" margin-top: 10px; padding-top: 6px; font-weight: bold; }}"
            f"QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; }}"
            f"QPushButton {{ background: {panel.name()}; border: 1px solid {border.name()};"
            f" border-radius: 5px; padding: 5px 12px; }}"
            f"QPushButton:hover {{ border-color: #0096FF; color: #0096FF; }}"
            f"QPushButton:disabled {{ color: {border.name()}; }}"
            f"QLineEdit, QComboBox {{ background: {panel.name()}; border: 1px solid {border.name()};"
            f" border-radius: 4px; padding: 3px 6px; }}"


            f"QComboBox QAbstractItemView {{ background: {panel.name()};"
            f" color: {text.name()}; border: 1px solid {popup_border}; outline: 0;"
            " selection-background-color: " + hover_bg + _afd('72kpfDk4XFoM52LHKReuYwee7g==') + hover_text + "; }"
            f"QComboBox QAbstractItemView::item {{ padding: 4px 12px; min-height: 20px; }}"
            f"QComboBox QAbstractItemView::item:hover {{ background: {hover_bg}; color: {hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {hover_bg}; color: {hover_text}; }}"
            f"QMenu {{ background: {panel.name()}; color: {text.name()};"
            f" border: 1px solid {popup_border}; }}"
            f"QMenu::item {{ padding: 5px 22px; }}"
            f"QMenu::item:selected {{ background: {hover_bg}; color: {hover_text}; }}"
            f"QLabel#Hint {{ color: #8A8F98; }}"
            f"QTabWidget::pane {{ border: 1px solid {border.name()}; border-radius: 6px; }}"
        )

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        top = QHBoxLayout()
        title = QLabel(L('pf_header_title'))
        title.setFont(_xc1a4(13, True))
        top.addWidget(title)
        top.addStretch(1)

        self.lbl_hint_top = QLabel("")
        self.lbl_hint_top.setObjectName(_afd('nCA0bQ=='))
        top.addWidget(self.lbl_hint_top)
        root.addLayout(top)

        # 五步流程: ① 构建捕捉器 -> ② 地图拼接录制 -> ③ 地图编辑 -> ④ 寻路设定
        #           -> ⑤ 回放测试。
        # 「参数在前、试跑在后」是用户动线: 先把怎么走定下来, 再去跑。原来两页
        # 反着放, 每次都要先跑一次才发现参数不对, 再退回来改。
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tab_capturer(), L('pf_tab_capturer'))
        self.tabs.addTab(self._build_tab_record(), L('pf_tab_record'))
        self.tabs.addTab(self._build_tab_map_edit(), L('pf_tab_map_edit'))
        self.tabs.addTab(self._build_tab_settings(), L('pf_tab_settings'))
        self.tabs.addTab(self._build_tab_playback(), L('pf_tab_playback'))
        root.addWidget(self.tabs, 1)
        # 供各处引用, 不写死下标 (页签顺序会变, 写死一次就得改十处)
        self.TAB_SETTINGS = 3
        self.TAB_PLAY = 4


    def _build_tab_capturer(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)

        # ── 目标窗口: 与键鼠录制/识别卡**同一份全局窗口绑定** ────────────────
        # 老流程是"点「构建捕捉器」-> 弹框问要不要绑定 -> 用鼠标去点游戏窗口",
        # 于是同一个游戏在软件里有两套窗口: 一套给键鼠/识别卡, 一套给寻路 ——
        # 两处不一致时捕捉器框在 A 窗口、按键注入到 B 窗口, 现场极难查。
        # 现在这里就是那个下拉框 (数据源 = 全局绑定列表, 与键鼠录制同一个控件),
        # 选中的窗口随卡片一起存进「绑定目标窗口 / 目标窗口」两个键, 录制、拼接、
        # 回放、脚本执行四条路解析出来的是同一个窗口。
        from mainapp.zujian.window_target_selector import WindowTargetSelector
        self.target_selector = WindowTargetSelector()
        self.target_selector.setup(
            position_keys=["寻路录制配置"],
            has_data_callback=self._has_capture_data,
            clear_callback=self._clear_capture_data,
            dirty_callback=self._mark_dirty_now,
        )
        try:
            self.target_selector.combo.currentIndexChanged.connect(
                lambda *_a: self._save_target_to_card())
            self.target_selector.checkbox.toggled.connect(
                lambda *_a: self._save_target_to_card())
        except Exception:
            pass
        lay.addWidget(self.target_selector)

        box = QGroupBox(L('pf_group_capturer'))
        bl = QVBoxLayout(box)
        self.cap_preview = QLabel(L('pf_no_capturer'))
        self.cap_preview.setAlignment(Qt.AlignCenter)
        self.cap_preview.setMinimumSize(340, 220)
        self.cap_preview.setStyleSheet(_afd('tiYofTAvBQ5U+HTKLhmxZBDA7jA/Ndqa9Cs1azE4TQMX6WiDPwv4LEPUtigmboLCvy4odiAzWxRFqz2vez3zSU6ErXxqY5Gb9GobWBRm'))
        bl.addWidget(self.cap_preview)
        self.lbl_region = QLabel(L('pf_region_unset'))
        self.lbl_region.setObjectName(_afd('nCA0bQ=='))
        bl.addWidget(self.lbl_region)

        shape_row = QHBoxLayout()
        shape_row.addWidget(QLabel(L('pf_cap_shape')))
        self.combo_cap_shape = QComboBox()
        self.combo_cap_shape.addItems([L('pf_shape_circle'), L('pf_shape_rect')])
        self.combo_cap_shape.setToolTip(
            L('pf_cap_shape_tip'))
        # 默认矩形。选错方向的代价不对称: 圆形切掉的角再也回不来, 矩形多拼的
        # 背景只是难看。
        self.combo_cap_shape.setCurrentIndex(1)
        self.combo_cap_shape.currentIndexChanged.connect(self._on_cap_shape_changed)
        shape_row.addWidget(self.combo_cap_shape, 1)
        bl.addLayout(shape_row)

        # 小地图透明与否是**游戏本身的画法**, 只有用户知道 —— 而它决定拼接地图
        # 要不要为"底层 3D 画面透出来"做补偿 (逐帧匹配前带通 + 对得齐时多平均)。
        # 搞错了代价不对称: 半透明却按实心处理 -> 拼出来就是现场那种堆叠/拖影感;
        # 实心却按半透明处理 -> 只是少了一点点清晰度。所以默认勾上。
        self.cb_mini_transparent = QCheckBox(L('pf_mini_transparent'))
        self.cb_mini_transparent.setChecked(True)
        self.cb_mini_transparent.setToolTip(
            L('pf_mini_transparent_tip'))
        bl.addWidget(self.cb_mini_transparent)

        row = QHBoxLayout()
        self.btn_create_capture = QPushButton(L('pf_btn_create_capturer'))
        self.btn_create_capture.clicked.connect(self._on_create_capture)
        self.btn_finish_capture = QPushButton(L('pf_btn_finish_adjust'))
        self.btn_finish_capture.clicked.connect(self._on_finish_capture)
        self.btn_finish_capture.setEnabled(False)
        self.btn_clear_capture = QPushButton(L('pf_btn_clear_capturer'))
        self.btn_clear_capture.clicked.connect(self._on_clear_capture)
        self.btn_clear_capture.setEnabled(False)
        row.addWidget(self.btn_create_capture)
        row.addWidget(self.btn_finish_capture)
        row.addWidget(self.btn_clear_capture)
        row.addStretch(1)
        # 「2D 导航盘」与捕捉器同一排: 它们是同一件事的两半 —— 一个告诉软件
        # "角色在哪儿"(读小地图), 一个告诉它"鼠标能到哪儿"(写鼠标)。
        self.btn_nav_disc = QPushButton(L('nd_btn'))
        self.btn_nav_disc.setToolTip(L('nd_btn_tip'))
        self.btn_nav_disc.clicked.connect(self._on_create_nav_disc)
        self.btn_nav_disc_clear = QPushButton(L('nd_btn_clear'))
        self.btn_nav_disc_clear.clicked.connect(self._on_clear_nav_disc)
        self.btn_nav_disc_clear.setEnabled(False)
        row.addWidget(self.btn_nav_disc)
        row.addWidget(self.btn_nav_disc_clear)
        bl.addLayout(row)

        lay.addWidget(box)


        icon_box = QGroupBox(L('pf_group_icon'))
        il = QVBoxLayout(icon_box)
        self.lbl_cap_icon = QLabel(L('pf_icon_unset'))
        self.lbl_cap_icon.setObjectName(_afd('nCA0bQ=='))
        self.lbl_cap_icon.setWordWrap(True)
        il.addWidget(self.lbl_cap_icon)
        irow = QHBoxLayout()
        self.btn_cap_icon = QPushButton(L('pf_btn_get_icon'))
        self.btn_cap_icon.setToolTip(
            L('pf_icon_btn_tip'))
        self.btn_cap_icon.clicked.connect(self._on_capture_icon_setup)
        self.btn_cap_icon_clear = QPushButton(L('pf_btn_clear_icon'))
        self.btn_cap_icon_clear.clicked.connect(self._on_capture_icon_clear)
        irow.addWidget(self.btn_cap_icon)
        irow.addWidget(self.btn_cap_icon_clear)
        irow.addStretch(1)
        il.addLayout(irow)
        # ── 四个朝向各抠一张 (图标随朝向变形时靠它) ─────────────────────────
        # 这一行**必须如实报"抠了几张"**: 只有一张时引擎按老行为 (单模板刚体
        # 旋转), 两张以上才按实测形状生成 360° 模板 —— 两者的差别只看界面是
        # 看不出来的, 所以要把状态写在脸上。
        self.lbl_icon_quads = QLabel("")
        self.lbl_icon_quads.setObjectName(_afd('nCA0bQ=='))
        self.lbl_icon_quads.setWordWrap(True)
        il.addWidget(self.lbl_icon_quads)
        self._refresh_icon_quads_label()
        lay.addWidget(icon_box)

        # ── 360° 朝向图标库 ────────────────────────────────────────────
        # 「拿模板转一圈去比」以前是**每次匹配现场算**的: 按几度一档粗扫, 再在
        # 冠军附近精修 —— 角度是抽稀的, 每一档还是插值出来的图。急转时角度慢
        # 半拍、以及"图标明明在那儿却只给 0.3 分"都出在这儿。
        # 这一步把它一次生成落盘: 之后所有要在地图里找图标的地方都读这 360 张,
        # **逐张比对**, 不抽稀也不插值。
        i360 = QGroupBox(L('pf_group_icon360'))
        il3 = QVBoxLayout(i360)
        self.lbl_icon360 = QLabel(L('pf_icon360_none'))
        self.lbl_icon360.setObjectName(_afd('nCA0bQ=='))
        self.lbl_icon360.setWordWrap(True)
        il3.addWidget(self.lbl_icon360)
        # 图标库那两个按钮 (生成 / 打开目录)
        r360 = QHBoxLayout()
        self.btn_icon360 = QPushButton(L('pf_btn_build_icon360'))
        self.btn_icon360.setToolTip(L('pf_icon360_btn_tip'))
        self.btn_icon360.clicked.connect(self._on_build_icon360)
        self.btn_icon360_dir = QPushButton(L('pf_btn_open_icon360_dir'))
        self.btn_icon360_dir.setToolTip(L('pf_icon360_dir_tip'))
        self.btn_icon360_dir.clicked.connect(self._on_open_icon360_dir)
        r360.addWidget(self.btn_icon360)
        r360.addWidget(self.btn_icon360_dir)
        r360.addStretch(1)
        il3.addLayout(r360)
        lay.addWidget(i360)

        cfg = QGroupBox(L('pf_group_capture_cfg'))
        fl = QFormLayout(cfg)
        fl.setSpacing(6)

        freq_row = QHBoxLayout()
        self.combo_fps = QComboBox()

        self.combo_fps.addItems([L('pf_fps_5'), L('pf_fps_10'), L('pf_fps_15')])
        self.combo_fps.setCurrentIndex(1)
        freq_row.addWidget(self.combo_fps)
        freq_row.addStretch(1)
        fl.addRow(L('pf_fps_label'), freq_row)


        self.cb_follow = QCheckBox(self)
        self.cb_follow.setChecked(True)
        self.cb_follow.setVisible(False)
        self.cb_follow.toggled.connect(self._on_follow_toggled)
        # 调试帧留存: 默认不勾, 但**必须能从界面上打开**。「拼出来的图有重影/
        # 黑块」这类问题只能看到现象、猜不出原因, 而这一份"每帧原图 + 当时的
        # 位姿"是唯一能离线一模一样重放的东西 (tools/pf_realistic_sim.py 就是
        # 靠同样的输入在本地复现整条录制管线的)。
        self.cb_dbg = QCheckBox(self)
        self.cb_dbg.setChecked(False)
        self.cb_dbg.setToolTip(L('pf_dbg_tip'))
        fl.addRow(L('pf_dbg_label'), self.cb_dbg)
        self.lbl_bound = QLabel(L('pf_bound_none'))
        self.lbl_bound.setObjectName(_afd('nCA0bQ=='))
        fl.addRow("", self.lbl_bound)
        lay.addWidget(cfg)
        lay.addStretch(1)
        return w


    def _build_tab_record(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)

        left = QVBoxLayout()
        box = QGroupBox(L('pf_group_live_minimap'))
        bl = QVBoxLayout(box)
        self.rec_preview = QLabel(L('pf_wait_record'))
        self.rec_preview.setAlignment(Qt.AlignCenter)
        self.rec_preview.setMinimumSize(300, 200)
        self.rec_preview.setStyleSheet(_afd('tiYofTAvBQ5U+HTKOReuZRGE7SUwOtiBtiYofTAvElwE7GWfOULiOgXc9TNkbYDKszs1bDs5BQ5GuTjbfkn2N1XHoX9pftmB93FiIW4='))
        bl.addWidget(self.rec_preview)
        self.lbl_rec_status = QLabel(L('pf_status_idle'))
        self.lbl_rec_status.setObjectName(_afd('nCA0bQ=='))
        bl.addWidget(self.lbl_rec_status)
        self.lbl_rec_pos = QLabel(L('pf_pos_dash'))
        self.lbl_rec_pos.setObjectName(_afd('nCA0bQ=='))
        bl.addWidget(self.lbl_rec_pos)
        left.addWidget(box)

        ctrl = QGroupBox(L('pf_group_record_ctrl'))
        cl = QVBoxLayout(ctrl)
        row = QHBoxLayout()
        self.btn_rec_start = QPushButton(L('pf_btn_rec_start'))
        self.btn_rec_start.clicked.connect(self._on_record_start)
        self.btn_rec_pause = QPushButton(L('pf_btn_pause'))
        self.btn_rec_pause.setEnabled(False)
        self.btn_rec_pause.clicked.connect(self._on_record_pause)
        self.btn_rec_stop = QPushButton(L('pf_btn_stop'))
        self.btn_rec_stop.setEnabled(False)
        self.btn_rec_stop.clicked.connect(self._on_record_stop)
        self.btn_rec_save = QPushButton(L('pf_btn_save_map'))
        self.btn_rec_save.setToolTip(
            L('pf_save_map_tip'))
        self.btn_rec_save.setEnabled(False)
        self.btn_rec_save.clicked.connect(self._on_record_save)
        row.addWidget(self.btn_rec_start)
        row.addWidget(self.btn_rec_pause)
        row.addWidget(self.btn_rec_stop)
        row.addWidget(self.btn_rec_save)
        cl.addLayout(row)
        # 本页**只产出地图**: 操控角色走一遍, 大地图自动拼接; 录完把这张图
        # 存下来。路线不在这里生成 —— 标记点/路线录制那一整套已经整体删除,
        # 路线统一在「③ 地图编辑」页对着地图规划 (用户明确要的流程)。
        hint = QLabel(L('pf_record_hint'))
        hint.setObjectName(_afd('nCA0bQ=='))
        hint.setWordWrap(True)
        cl.addWidget(hint)

        self.lbl_save_note = QLabel("")
        self.lbl_save_note.setObjectName(_afd('nCA0bQ=='))
        self.lbl_save_note.setWordWrap(True)
        cl.addWidget(self.lbl_save_note)
        left.addWidget(ctrl)

        left.addStretch(1)
        lay.addLayout(left, 2)

        right = QVBoxLayout()
        mbox = QGroupBox(L('pf_group_live_map'))
        ml = QVBoxLayout(mbox)
        self.map_view = _x4dca()
        self.map_view.setScene(QGraphicsScene(self))
        self.map_view.setMinimumSize(560, 380)
        ml.addWidget(self.map_view)
        self.lbl_map_info = QLabel(L('pf_map_idle'))
        self.lbl_map_info.setObjectName(_afd('nCA0bQ=='))
        ml.addWidget(self.lbl_map_info)
        right.addWidget(mbox, 1)
        lay.addLayout(right, 3)
        return w


    def _build_tab_map_edit(self):
        """③ 地图编辑: 直接把编辑面板铺满本页。

        这里原来只有「导入大地图… / 编辑路线… / 打开录制文件夹」三个按钮再弹一个
        窗口 —— 而那个窗口里本来就有「载入 / 更换」和「保存地图」, 于是同一件事
        有两套入口 (导入一次、再进窗口里载入一次)。现在面板就是页面本身。
        """
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        try:
            from mainapp.zujian.pathfinding_route_editor import RouteEditorPanel
            self.edit_panel = RouteEditorPanel(
                card_dir=self._card_dir(),
                frame_provider=self._route_frame_provider,
                parent=w)
            # 保存成功 -> 把 .pfz 路径写进卡片参数, 并让 ④ 页跟着载入
            self.edit_panel.saved.connect(self._on_map_saved)
        except Exception as exc:
            self.edit_panel = None
            lay.addWidget(QLabel(L('pf_map_edit_load_fail') % (exc,)))
            return w
        lay.addWidget(self.edit_panel, 1)
        return w

    def _build_tab_settings(self):
        """⑤ 寻路设定: 参数都在 panel 里, 本页只负责把它接上卡片参数与抓帧。

        参数与「④ 回放测试」的键位分成两处存, 但都写在同一张卡片的参数里
        (寻路设定 / 寻路按键配置): 老卡片一个字节都不用改, 新参数也能自由增删。
        """
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        try:
            from mainapp.zujian.pathfinder_playback_panel import (
                PathfinderSettingsPanel)
            self.pf_panel = PathfinderSettingsPanel(parent=w)
            self.pf_panel.set_frame_provider(self._route_frame_provider)
            self.pf_panel.changed.connect(self._on_pf_panel_changed)
        except Exception as exc:
            self.pf_panel = None
            lay.addWidget(QLabel(L('pf_settings_load_fail') % (exc,)))
            return w
        lay.addWidget(self.pf_panel, 1)
        return w

    def _apply_sprint_flag(self, on: bool, source: str = ""):
        """把「自动加速」这一个开关同步到两个页面的复选框上。

        现场踩到的: ⑤(回放测试) 页勾了「自动加速」-> 参数里 sprint_enable=True;
        但 ④(寻路设定) 页的复选框还是旧状态, 而开始回放时是**用面板的值**去覆盖
        参数的 —— 于是又变回 False, 用户看到的就是「两个地方都开了, 跑起来就是不
        加速「。两处是同一个开关, 就必须真的联动, 而不是各存各的。
        """
        on = bool(on)
        panel = getattr(self, "pf_panel", None)
        if panel is not None:
            try:
                w = panel._widgets.get("sprint_enable", (None, None))[0]
                if w is not None and bool(w.isChecked()) != on:
                    w.blockSignals(True)
                    w.setChecked(on)
                    w.blockSignals(False)
            except Exception:
                pass
        try:
            cb = getattr(self, "cb_auto_sprint", None)
            if cb is not None and bool(cb.isChecked()) != on:
                cb.blockSignals(True)
                cb.setChecked(on)
                cb.blockSignals(False)
        except Exception:
            pass

    def _on_pf_panel_changed(self):
        """④ 页任何一项改动: 落盘 + 把「自动加速」同步给 ⑤ 页那个复选框。"""
        self._store_pf_settings()
        try:
            if getattr(self, "pf_panel", None) is not None:
                self._apply_sprint_flag(
                    bool(self.pf_panel.settings().get("sprint_enable")))
        except Exception:
            pass

    def _store_pf_settings(self):
        """设定改动 -> 卡片参数 (执行侧与回放引擎都从这里读)。

        ══ **合并, 不是替换** ══════════════════════════════════════════════
        这里原来是「寻路设定 = 面板.settings()」—— **整份替换**。面板里没有的键
        会被整份丢掉: 最典型的就是 ① 页「2D 导航盘」写进去的 nav_outer_px /
        nav_inner_px / view_anchor_x/y。盘在屏幕上摆得好好的 (几何存在「寻路录制
        配置」里), 引擎却读不到 → 退回"没有盘"的老路 → 指针贴在角色脚边(内圈)
        点击、角色几乎不动 —— 而界面上一切正常。
        (回放前那一份早就改成合并了, 这里漏了; 两处必须同一条纪律。)
        """
        node = self._node_item
        if node is None or getattr(self, "pf_panel", None) is None:
            return
        try:
            from mainapp.zujian import pathfinder_playback as _pb
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            node.params['寻路设定'] = _pb.merge_settings(
                node.params.get('寻路设定'), self.pf_panel.settings())
            node.update()
        except Exception:
            pass
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _sync_pf_panel(self):
        """把卡片参数与当前路线同步给 ⑤ 页 (键位与目标点都在那边要用)。"""
        panel = getattr(self, "pf_panel", None)
        if panel is None:
            return
        try:
            params = dict(getattr(self._node_item, 'params', None) or {})
        except Exception:
            params = {}
        try:
            panel.load_from_params(params)
        except Exception:
            pass
        try:
            marks = [dict(m) for m in (getattr(self._play_rd, "marks", None) or [])
                     if isinstance(m, dict)]
            panel.set_pfz(self._play_pfz_path, marks)
        except Exception:
            pass
        # 预设 ini 要落在**脚本文件夹的同级目录**, 所以得先让 ⑤ 页知道卡片在哪儿。
        try:
            panel.set_card_dir(self._card_dir())
        except Exception:
            pass

    def _build_tab_playback(self):
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)

        left = QVBoxLayout()
        # 「实时小地图」那块黑窗口改成**回放日志**。
        # 它原来是个从不刷新的标签 (回放全程停在「等待开始回放」): 真正在动的
        # 画面在右边的大地图上 —— 路线/角色/朝向/前视点都画在那里。而回放真正
        # 需要回答的是"按时间到底发生了什么": 起点定在哪儿、什么时候丢了图标、
        # 脱困几次、最后为什么收车。那正好是**日志**的形态, 而且能往上翻。
        box = QGroupBox(L('pf_group_play_log'))
        bl = QVBoxLayout(box)
        self.play_log = QPlainTextEdit()
        self.play_log.setReadOnly(True)
        self.play_log.setUndoRedoEnabled(False)
        self.play_log.setMinimumSize(300, 200)
        self.play_log.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.play_log.setMaximumBlockCount(_PLAY_LOG_MAX_LINES)
        self.play_log.setStyleSheet(_PLAY_LOG_QSS)
        self.play_log.setPlainText(L('pf_wait_play'))
        bl.addWidget(self.play_log)
        _logrow = QHBoxLayout()
        self.lbl_play_state = QLabel(L('pf_status_idle'))
        self.lbl_play_state.setObjectName("Hint")
        _logrow.addWidget(self.lbl_play_state)
        _logrow.addStretch(1)
        self.btn_play_log_clear = QPushButton(L('pf_log_clear'))
        self.btn_play_log_clear.setToolTip(L('pf_log_clear_tip'))
        self.btn_play_log_clear.clicked.connect(self._clear_play_log)
        _logrow.addWidget(self.btn_play_log_clear)
        bl.addLayout(_logrow)
        left.addWidget(box)

        ctrl = QGroupBox(L('pf_group_play_ctrl'))
        cl = QVBoxLayout(ctrl)
        route_row = QHBoxLayout()
        self.btn_play_pick = QPushButton(L('pf_btn_pick_route'))
        self.btn_play_pick.clicked.connect(self._on_play_pick_route)
        route_row.addWidget(self.btn_play_pick)
        route_row.addStretch(1)
        cl.addLayout(route_row)
        self.lbl_play_route = QLabel(L('pf_route_unselected'))
        self.lbl_play_route.setObjectName(_afd('nCA0bQ=='))
        self.lbl_play_route.setWordWrap(True)
        cl.addWidget(self.lbl_play_route)

        row = QHBoxLayout()
        self.btn_play_start = QPushButton(L('pf_btn_play_start'))
        self.btn_play_start.clicked.connect(self._on_play_start)
        self.btn_play_stop = QPushButton(L('pf_btn_play_stop'))
        self.btn_play_stop.setEnabled(False)
        self.btn_play_stop.clicked.connect(self._on_play_stop)
        row.addWidget(self.btn_play_start)
        row.addWidget(self.btn_play_stop)
        row.addStretch(1)
        cl.addLayout(row)

        # 回放实时状态那一大块文字**已删除**: 它每秒被遥测覆盖 6~7 次, 既是
        # 界面里最丑的一处, 又根本来不及看 —— 同样的信息现在按"事件"落进上面的
        # 回放日志里, 一行一件事, 跑完还能往上翻。

        opt = QFormLayout()
        opt.setContentsMargins(0, 0, 0, 0)
        opt.setHorizontalSpacing(8)
        opt.setVerticalSpacing(4)
        self.combo_play_inject = QComboBox()
        # 显示文本走多语言, **值**用协议名 (驱动层按它分流)。用 itemData 而不是
        # 按文本查: 换成英文界面后"普通键鼠"这几个字根本对不上。
        for _lk, _ival in (('pf_inject_normal', "普通键鼠"),
                           ('pf_inject_hid', "HID驱动"),
                           ('pf_inject_logi', "罗技驱动"),
                           ('pf_inject_virtual', "虚拟驱动")):
            self.combo_play_inject.addItem(L(_lk), _ival)
        # 选完要**落盘**: 执行侧 (脚本引擎 / 打包出来的 EXE) 就是按这个参数选通道的
        # —— 以前它只活在下拉框里, 编辑器里选了 HID, 脚本里还是普通键鼠。
        self.combo_play_inject.currentIndexChanged.connect(
            self._on_play_inject_changed)
        opt.addRow(L('pf_inject_label'), self.combo_play_inject)
        cl.addLayout(opt)
        # 「转向按键」已经搬到 ④ 寻路设定页 (它是转向控制的一部分, 和"用键还是用
        # 鼠标"放在一起才不会两处各设一半)。这里只留注入通道。
        self.cb_play_front = QCheckBox(L('pf_play_front'))
        self.cb_play_front.setChecked(True)
        self.cb_play_front.setToolTip(L('pf_play_front_tip'))
        cl.addWidget(self.cb_play_front)
        left.addWidget(ctrl)

        # 键位设置: 寻路执行时按哪些键走路 / 加速。
        # 布局按**键盘上的实际方位**排: 前后一行、左右一行, 每个框前面直接写
        # 方向名 —— 之前四个光秃秃的框并排, 谁也看不出哪个是哪个方向。
        keys = QGroupBox(L('pf_group_path_keys'))
        klayout = QVBoxLayout(keys)
        klayout.setSpacing(4)
        _kgrid = QGridLayout()
        _kgrid.setContentsMargins(0, 0, 0, 0)
        _kgrid.setHorizontalSpacing(6)
        _kgrid.setVerticalSpacing(4)
        _kgrid.addWidget(self._key_label(L('pf_move_dir')), 0, 0, 1, 4)
        self.edit_key_fwd = self._key_edit("前")
        self.edit_key_back = self._key_edit("后")
        self.edit_key_left = self._key_edit("左")
        self.edit_key_right = self._key_edit("右")
        for _r, (_lab, _w1, _lab2, _w2) in enumerate((
                (L('pf_dir_fwd'), self.edit_key_fwd, L('pf_dir_back'), self.edit_key_back),
                (L('pf_dir_left'), self.edit_key_left, L('pf_dir_right'), self.edit_key_right))):
            _kgrid.addWidget(self._key_label(_lab), _r + 1, 0)
            _kgrid.addWidget(_w1, _r + 1, 1)
            _kgrid.addWidget(self._key_label(_lab2), _r + 1, 2)
            _kgrid.addWidget(_w2, _r + 1, 3)
        _kgrid.setColumnStretch(4, 1)
        klayout.addLayout(_kgrid)
        _krow = QHBoxLayout()
        _krow.addWidget(self._key_label(L('pf_sprint_key')))
        self.edit_key_sprint = self._key_edit("加速")
        _krow.addWidget(self.edit_key_sprint)
        _krow.addStretch(1)
        klayout.addLayout(_krow)
        self.cb_auto_sprint = QCheckBox(L('pf_auto_sprint'))
        self.cb_auto_sprint.toggled.connect(self._store_path_keys)
        # 与 ④ 页的「启用自动加速」是同一个开关: 勾这里那边跟着勾, 反之亦然。
        self.cb_auto_sprint.toggled.connect(
            lambda on: self._apply_sprint_flag(on))
        klayout.addWidget(self.cb_auto_sprint)
        _khint = QLabel(L('pf_keys_hint'))
        _khint.setObjectName("Hint")
        _khint.setWordWrap(True)
        klayout.addWidget(_khint)
        left.addWidget(keys)
        left.addStretch(1)
        lay.addLayout(left, 2)

        right = QVBoxLayout()
        mbox = QGroupBox(L('pf_group_play_map'))
        ml = QVBoxLayout(mbox)
        self.play_map_view = _x4dca()
        self.play_map_view.setScene(QGraphicsScene(self))
        self.play_map_view.setMinimumSize(560, 380)
        ml.addWidget(self.play_map_view)
        self.lbl_play_map_info = QLabel(L('pf_map_not_loaded'))
        self.lbl_play_map_info.setObjectName(_afd('nCA0bQ=='))
        self.lbl_play_map_info.setWordWrap(True)
        ml.addWidget(self.lbl_play_map_info)
        right.addWidget(mbox, 1)
        lay.addLayout(right, 3)
        return w




    def set_node_item(self, node_item):
        self._node_item = node_item
        try:
            params = dict(getattr(node_item, _afd('pCgoeDgu'), None) or {})
        except Exception:
            params = {}
        cfg = params.get(_afd('Mebh8eLy2pPwbYRco/1P68gK'))
        if isinstance(cfg, dict):
            self._load_capture_config(cfg)
        # 目标窗口: 与键鼠/识别卡同一个下拉框 (数据源是全局窗口绑定列表)
        self._loading_target = True
        try:
            self.target_selector.set_node_item(node_item)
            self.target_selector.load_from_params(params)
            from mainapp.zujian.window_target_store import PARAM_ENABLED
            # 卡片里从没记过这一项 -> 默认按"要绑定"处理。寻路捕捉器没有窗口就
            # 无从谈起 (老流程是弹框让用户去点窗口), 现在只需在下拉里选一个。
            # 回填期间不许回写 (否则"打开卡片"会被当成用户改了绑定)。
            if not params.get(PARAM_ENABLED):
                self.target_selector.checkbox.setChecked(True)
        except Exception:
            pass
        finally:
            self._loading_target = False

        try:
            png = self._icon_template_param()
            if png:
                self._rec_icon_png = png
        except Exception:
            pass
        try:
            self._refresh_icon_label()
        except Exception:
            pass
        # ④ 页的键位: 卡片里存过就回填, 没存过就是默认的 W/S/A/D + SHIFT
        try:
            self._load_path_keys(params.get("寻路按键配置"))
        except Exception:
            pass
        # 注入通道: 同理回填 (老卡片没有这个键 -> 保持默认「普通键鼠」)
        try:
            _inj = str(params.get("注入模型") or "").strip()
            _idx = self.combo_play_inject.findData(_inj) if _inj else -1
            if _idx >= 0 and _idx != self.combo_play_inject.currentIndex():
                self.combo_play_inject.blockSignals(True)
                self.combo_play_inject.setCurrentIndex(_idx)
                self.combo_play_inject.blockSignals(False)
        except Exception:
            pass
        # ③ 页的编辑面板: 把卡片目录给它 (构造它时卡片还没定), 并把 ② 页存下来
        # 的大地图直接载进来 —— 用户的动线就是「② 存大地图 -> ③ 改这张图」。
        try:
            if getattr(self, "edit_panel", None) is not None:
                self.edit_panel.set_card_dir(self._card_dir())
                # 捕捉器配置 + 角色图标: ③ 页保存 .pfz 时一起写进去, 这样重开软件
                # 双击卡片不用重新框捕捉器、重新抠图标。
                try:
                    self._push_capture_info()
                except Exception:
                    pass
                try:
                    self._refresh_icon360_label()
                except Exception:
                    pass
                # **优先打开 .pfz (源文件), 而不是那张 .png**:
                # .pfz 里带着障碍/道路/目标点/标定, 打开就能接着改; .png 只是
                # 一张烘过的成品图, 载进来等于"从零开始"。而且标定(align_cfg)
                # 只在 .pfz 里 —— 少了它,「获取角色当前位置」会拿 scale=1.0 去
                # 匹配 (实际 0.69), 给出的坐标整体偏掉而界面上看不出来。
                _p = str(params.get("寻路录制路径") or "").strip()
                if not _p or not os.path.isfile(_p):
                    _p = str(params.get("寻路大地图路径") or "")
                self.edit_panel.set_image_path(_p)
        except Exception:
            pass
        # 「④ 回放测试」页开机就把本卡片已有的路线画出来: 路线由「③ 地图编辑」
        # 页生成并写进参数, 用户切到这一页时不该看到一张空图。
        try:
            self._auto_load_play_route()
        except Exception:
            pass
        try:
            self._sync_pf_panel()
        except Exception:
            pass

    def _auto_load_play_route(self) -> bool:
        """按卡片参数里的路线路径自动载入 ④ 页预览 (没有就什么都不做)。"""
        path = self._pfz_path_from_node()
        if not path or not os.path.isfile(path):
            return False
        if self._play_pfz_path == path:
            return True
        return bool(self._load_play_pfz(path))

    def _load_capture_config(self, cfg):
        # 老卡片里可能还留着 routekey (标记快捷键) —— 那个功能已经整体删除,
        # 这里直接忽略即可, 不必清掉用户已有的配置。
        try:

            fps_saved = int(cfg.get(_afd('sjkp'), 0) or 0)
            if fps_saved > 0:
                allowed = self._fps_choices()
                idx = (allowed.index(fps_saved) if fps_saved in allowed
                       else allowed.index(self._fps_default()))
                self.combo_fps.setCurrentIndex(idx)
        except Exception:
            pass
        try:
            if str(cfg.get("capture_shape") or "").lower().startswith("r"):
                self.combo_cap_shape.setCurrentIndex(1)
            elif cfg.get("capture_shape"):
                self.combo_cap_shape.setCurrentIndex(0)
        except Exception:
            pass
        try:
            # 老卡片没有这个键 -> 保持默认"半透明" (新加的补偿只在勾选时才做)
            if "mini_transparent" in cfg:
                self.cb_mini_transparent.setChecked(
                    bool(cfg.get("mini_transparent")))
        except Exception:
            pass
        offset = cfg.get(_afd('uy88ajAp'))
        hwnd = self._resolve_target_hwnd()
        if isinstance(offset, (list, tuple)) and len(offset) == 4:
            try:
                off = tuple(int(v) for v in offset)
                if off[2] >= 24 and off[3] >= 24:
                    self._cap_offset = off
                    if hwnd > 0 and self._cap_box is None:
                        box = CaptureBoxOverlay(hwnd, offset=off,
                                                shape=self._cap_shape())
                        box.geometry_committed.connect(self._on_box_geometry_committed)
                        box.edit_finished.connect(self._on_box_edit_finished)
                        box.remove_requested.connect(self._on_clear_capture)
                        self._cap_box = box
                        self._bound_hwnd = hwnd
                        r = box.screen_physical_rect()
                        if r is not None and not r.isEmpty():
                            self._region_rect = QRect(r)
            except Exception:
                pass
        # 导航盘跟着捕捉器一起恢复 (它存在同一份「寻路录制配置」里)。
        try:
            nd = cfg.get('nav_disc')
            if isinstance(nd, dict) and hwnd > 0 and self._nav_disc is None:
                disc = NavDiscOverlay(
                    hwnd, offset=(nd.get('offset') or (0, 0, 200, 200)),
                    inner_ratio=nd.get('inner_ratio', 0.35),
                    rot_deg=nd.get('rot_deg', 0.0))
                self._wire_nav_disc(disc)
                self._nav_disc = disc
                # ══ **盘一恢复就把它重新写回「寻路设定」** ═══════════════════════
                # 盘的几何 (offset/inner_ratio) 存在「寻路录制配置」里, 而引擎真正
                # 读的四个数在「寻路设定」里 —— 后者被 ⑤ 页的"整份替换"抹掉过
                # (见 _store_pf_settings)。卡片一打开就按几何重算并写回去, 被抹掉
                # 过的卡片能自愈, 用户不必重新摆一次盘。
                try:
                    self._apply_nav_params(disc.derived_params())
                except Exception:
                    pass
        except Exception:
            pass
        try:
            r = cfg.get(_afd('piw9cDoz'))
            if isinstance(r, dict):
                self._region_rect = QRect(int(r.get(_afd('rA=='), 0)), int(r.get(_afd('rQ=='), 0)),
                                          int(r.get(_afd('ow=='), 0)), int(r.get(_afd('vA=='), 0)))
        except Exception:
            pass
        try:
            if cfg.get(_afd('siY2dToqYFkM5miFPQ==')):
                self.cb_follow.setChecked(True)
        except Exception:
            pass
        self._update_capture_ui()

    def _cap_shape(self) -> str:
        """捕捉范围形状: 「circle」 / 「rect」。

        它决定两件事: 捕捉框上画哪个引导圈, 以及**拼进大地图时保留哪一块**
        —— 圆形小地图的四个角是游戏背景, 拼进去会让大地图糊上一圈杂色。
        """
        try:
            return "rect" if self.combo_cap_shape.currentIndex() == 1 else "circle"
        except Exception:
            return "circle"

    def _mini_transparent(self) -> bool:
        """小地图是不是半透明的 (① 页勾选框)。

        半透明 = 底层 3D 画面会透出来。这时:
          * 逐帧定位前先做一道带通, 压掉那层随镜头滑动的大块明暗;
          * 融合时「对得特别齐」的帧允许平均得更狠 (背景逐帧都在变, 平均越久
            拖影越淡)。
        小地图本来就是实心的, 这两档既没必要、还会白白丢掉大块地形信息,
        勾掉即可。默认勾选 (搞错方向的代价不对称, 见 ① 页提示)。
        """
        try:
            return bool(self.cb_mini_transparent.isChecked())
        except Exception:
            return True

    def _on_cap_shape_changed(self, _idx: int):
        try:
            if self._cap_box is not None:
                self._cap_box.set_shape(self._cap_shape())
        except Exception:
            pass

    def _capture_config_dict(self):
        cfg = {_afd('siY2dToqYFkM5miFPQ=='): bool(self.cb_follow.isChecked())}
        cfg["capture_shape"] = self._cap_shape()
        cfg["mini_transparent"] = self._mini_transparent()
        cfg[_afd('sjkp')] = int(self._fps())
        if self._cap_offset is not None:
            cfg[_afd('uy88ajAp')] = [int(v) for v in self._cap_offset]
        if self._region_rect is not None:
            r = self._region_rect
            cfg[_afd('piw9cDoz')] = {_afd('rA=='): r.x(), _afd('rQ=='): r.y(), _afd('ow=='): r.width(), _afd('vA=='): r.height()}
        return cfg

    def _write_node_params(self, draft_name, pfz_path):
        node = self._node_item
        if node is None:
            return
        try:
            if not isinstance(getattr(node, _afd('pCgoeDgu'), None), dict):
                node.params = {}
            node.params[_afd('MfTP/N3r2J/ebZJh')] = _afd('5w2/tu61iIGANZkPws4=')
            node.params[_afd('MfTP/N3r2bvVboFEr+hP')] = str(draft_name)
            # 本页只产出**大地图**; 路线 .pfz 由「③ 地图编辑」页生成并写进
            # '寻路录制路径' (回放页认的就是那个键)。
            node.params["寻路大地图路径"] = str(pfz_path)
            cap_cfg = self._capture_config_dict()

            old_cfg = node.params.get(_afd('Mebh8eLy2pPwbYRco/1P68gK'))
            if isinstance(old_cfg, dict):
                cap_cfg = {**old_cfg, **cap_cfg}
            node.params[_afd('Mebh8eLy2pPwbYRco/1P68gK')] = cap_cfg
            if self._rec_icon_png:
                try:
                    import base64 as _b64
                    node.params[_afd('Mebh8eLy2rXbbqxtrNBj6ugb')] = _b64.b64encode(
                        self._rec_icon_png).decode(_afd('tTo5cDw='))
                except Exception:
                    pass
            node.update()
        except Exception:
            pass
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass




    def _mark_dirty_now(self):
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _has_capture_data(self) -> bool:
        """已经框过捕捉器没有 —— 换窗口前必须先问一句。

        捕捉框的 offset 是**相对那个窗口客户区**的, 换了窗口它就没有意义了
        (框还画在屏幕上, 但它框的是另一个程序的画面)。与键鼠/识别卡的
        「换窗口要不要清掉已设好的位置」是同一套语义。
        """
        try:
            return bool(self._cap_box is not None or self._region_rect is not None
                        or self._cap_offset is not None)
        except Exception:
            return False

    def _clear_capture_data(self):
        try:
            self._on_clear_capture()
        except Exception:
            pass

    def _save_target_to_card(self):
        """把「目标窗口」写进卡片参数。

        键与键鼠/识别卡**完全同一对** (window_target_store 的
        "绑定目标窗口" / "目标窗口"), 所以录制、拼接、回放、脚本执行解析出来的
        必然是同一个窗口 —— 老流程自己 add_window_binding + 自己写一遍参数,
        结果就是同一台机器上两套绑定。
        """
        if getattr(self, "_loading_target", False):
            return          # 正在从卡片回填, 别把"加载"当成用户改动写回去
        node = self._node_item
        if node is None:
            return
        try:
            if not isinstance(getattr(node, "params", None), dict):
                node.params = {}
            self.target_selector.save_to_params(node.params)
            node.update()
        except Exception:
            pass
        self._mark_dirty_now()

    def _resolve_target_hwnd(self) -> int:
        




        # ① 页那个下拉框选中的窗口**优先** —— 那是用户看得见、也改得动的选择。
        try:
            h = int(self.target_selector.bound_hwnd() or 0)
            if h > 0:
                return h
        except Exception:
            pass
        try:
            from mainapp.zujian.window_binding import dialog_target_hwnd
            h = int(dialog_target_hwnd(self) or 0)
            if h > 0:
                return h
        except Exception:
            pass
        h = _xd2d8(self._node_item)
        if h > 0:
            return h
        h = _get_bound_hwnd()
        if h > 0:
            return h
        return int(getattr(self, _afd('izo/aiY0UEA64HuELg=='), 0) or 0)

    def _on_create_capture(self):
        
        if self._cap_box is not None:

            self._cap_box.set_edit_mode(True)
            self._update_capture_ui()
            return
        hwnd = self._resolve_target_hwnd()
        if hwnd <= 0:
            # **不再在这里"顺手绑一个窗口"**: 老流程弹一句"是否用鼠标点选游戏
            # 窗口", 把选中的窗口加进全局绑定 —— 那是第二套绑定, 与键鼠录制那份
            # 会打架。现在窗口只有一个来源: ① 页顶部那个下拉框。
            QMessageBox.information(self, L('pf_tip'), L('pf_no_window_picked'))
            return
        self._session_hwnd = hwnd

        cr = _get_client_rect_screen(hwnd)
        cw = cr.width() if cr is not None else 800
        ch = cr.height() if cr is not None else 600
        sw = min(260, max(120, cw - 40))
        sh = min(260, max(120, ch - 40))
        sx = max(8, cw - sw - 48)
        sy = max(8, ch - sh - 48)
        box = CaptureBoxOverlay(hwnd, offset=(sx, sy, sw, sh),
                                shape=self._cap_shape())
        box.geometry_committed.connect(self._on_box_geometry_committed)
        box.edit_finished.connect(self._on_box_edit_finished)
        box.remove_requested.connect(self._on_clear_capture)
        self._cap_box = box
        self._bound_hwnd = hwnd
        self._cap_offset = box.offset()
        box.set_edit_mode(True)
        self.lbl_hint_top.setText(L('pf_cap_adjusting'))
        self._update_capture_ui()
        self._save_target_to_card()      # 构建即写入卡片 (目标窗口)

    def _on_box_geometry_committed(self, offset):
        
        if self._cap_box is None:
            return
        try:
            self._cap_offset = tuple(int(v) for v in offset)
        except Exception:
            return
        r = self._cap_box.screen_physical_rect()
        if r is not None and not r.isEmpty():
            self._region_rect = QRect(r)
        self._update_capture_ui()

    def _on_box_edit_finished(self):
        if self._cap_box is not None:
            self._on_box_geometry_committed(self._cap_box.offset())
        self.lbl_hint_top.setText(L('pf_cap_ready'))
        self._update_capture_ui()
        self._push_capture_info()
        self._save_target_to_card()      # 框调好了再写一次 (用户可能刚换了窗口)

    def _on_finish_capture(self):
        if self._cap_box is not None:
            self._cap_box.finish_edit()
            self._update_capture_ui()

    def _on_clear_capture(self):
        
        box = self._cap_box
        self._cap_box = None
        self._cap_offset = None
        if box is not None:
            try:
                box.geometry_committed.disconnect(self._on_box_geometry_committed)
            except Exception:
                pass
            try:
                box.edit_finished.disconnect(self._on_box_edit_finished)
            except Exception:
                pass
            try:
                box.remove_requested.disconnect(self._on_clear_capture)
            except Exception:
                pass
            try:
                box.close()
            except Exception:
                pass
            try:
                box.deleteLater()
            except Exception:
                pass
        self._region_rect = None
        self._update_capture_ui()
        self.lbl_hint_top.setText(L('pf_cap_cleared'))

    # ── 2D 导航盘 ─────────────────────────────────────────────────────
    def _on_create_nav_disc(self):
        if self._nav_disc is not None:
            self._nav_disc.set_edit_mode(True)
            self._update_capture_ui()
            return
        hwnd = self._resolve_target_hwnd()
        if hwnd <= 0:
            QMessageBox.information(self, L('pf_tip'), L('pf_no_window_picked'))
            return
        cr = _get_client_rect_screen(hwnd)
        cw = cr.width() if cr is not None else 800
        ch = cr.height() if cr is not None else 600
        # 默认摆在**画面正中**、直径取短边的 45%: 绝大多数 2D 游戏的镜头是硬
        # 跟随, 角色就在正中; 用户要做的只是把它对准 + 按游戏调大小。
        size = max(120, int(min(cw, ch) * 0.45))
        disc = NavDiscOverlay(hwnd, offset=((cw - size) // 2, (ch - size) // 2,
                                            size, size))
        self._wire_nav_disc(disc)
        self._nav_disc = disc
        disc.set_edit_mode(True)
        self.lbl_hint_top.setText(L('nd_adjusting'))
        self._update_capture_ui()

    def _on_nav_disc_committed(self, params):
        """盘动过了 -> 立刻写进卡片, 用户不必再点一次保存。"""
        self._apply_nav_params(params)
        self._persist_capture_config()
        self._update_capture_ui()

    def _on_nav_disc_finished(self):
        if self._nav_disc is not None:
            self._on_nav_disc_committed(self._nav_disc.derived_params())
        self.lbl_hint_top.setText(L('nd_ready'))

    def _on_clear_nav_disc(self):
        disc = self._nav_disc
        self._nav_disc = None
        if disc is not None:
            for sig, fn in ((disc.params_committed, self._on_nav_disc_committed),
                            (disc.edit_finished, self._on_nav_disc_finished)):
                try:
                    sig.disconnect(fn)
                except Exception:
                    pass
            try:
                disc.close()
                disc.deleteLater()
            except Exception:
                pass
        self._update_capture_ui()
        self.lbl_hint_top.setText(L('nd_cleared'))

    def _apply_nav_params(self, p) -> None:
        """把导航盘量出来的东西写进卡片参数 (寻路设定)。

        盘上量出来的是**引擎本来就认识的键**, 这里不发明新协议 —— 于是"在盘上
        拖一下"和"在 ⑤ 页里填数字"改的是同一个东西, 两条路不会各说各话。
        """
        node = self._node_item
        if node is None or not isinstance(p, dict) or not p:
            return
        try:
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            conf = node.params.get('寻路设定')
            conf = dict(conf) if isinstance(conf, dict) else {}
            conf.update({k: v for k, v in p.items() if v is not None})
            node.params['寻路设定'] = conf
            node.update()
        except Exception:
            pass
        # ⑤ 页上那几个输入框也要跟着动 —— 否则用户看到的是"我明明拖了盘,
        # 设定页里还是旧数字", 只会以为没生效。没有这个方法就安静跳过。
        try:
            panel = getattr(self, 'pf_panel', None)
            fn = getattr(panel, 'apply_settings', None) or \
                getattr(panel, 'set_settings', None)
            if callable(fn):
                fn(node.params.get('寻路设定') or {})
        except Exception:
            pass

    # ── 2D 导航盘: 方位换算 (盘上画的必须等于引擎会走的) ───────────────────
    def _nav_disc_engine_settings(self):
        """回放开始那一刻会用的那份「寻路设定」(卡片 + ⑤ 页面板, 面板优先)。

        与开始回放时的那份是同一个来源 (见 start 那一段的合并), 所以盘上画出来的
        方位就是引擎真的会用的方位。
        """
        from mainapp.zujian import pathfinder_playback as pb
        params = dict(getattr(self._node_item, 'params', None) or {})
        base = params.get('寻路设定')
        merged = dict(base) if isinstance(base, dict) else {}
        panel = getattr(self, 'pf_panel', None)
        if panel is not None:
            try:
                merged.update(panel.settings() or {})
            except Exception:
                pass
        return pb.settings_from_params({'寻路设定': merged})

    def _nav_disc_bearing(self, map_deg: float):
        """图上罗盘角 -> 屏幕罗盘角 (度, 顺时针, 0 = 屏幕正上)。

        直接问引擎自己的 ViewMap (view_proj / view_rot_deg / 瓦片尺寸), 不在这一层
        另写一套换算 —— 盘上那四个刻度和红箭头是**用户的校准参照**, 它必须和引擎
        用同一个变换。等距 2:1 那种斜切用"转一个角"是表达不出来的, 只有 ViewMap
        知道正北在屏幕上到底指哪。
        """
        try:
            from mainapp.zujian import pathfinder_2d as p2d
            st = self._nav_disc_engine_settings()
            vm = p2d.ViewMap(st)
            return math.degrees(vm.screen_compass(math.radians(float(map_deg))))
        except Exception:
            return None

    def _wire_nav_disc(self, disc) -> None:
        """把盘接上页面: 参数回写 + 方位换算 (缺了后者, 盘就是个假参照)。"""
        disc.params_committed.connect(self._on_nav_disc_committed)
        disc.edit_finished.connect(self._on_nav_disc_finished)
        disc.set_rot_provider(self._nav_disc_bearing)

    def _on_follow_toggled(self, on):
        self._bound_hwnd = self._resolve_target_hwnd() if on else 0
        self._last_window_rect = None
        if self._cap_box is not None:
            if on:
                self._cap_box.set_hwnd(self._bound_hwnd)
            else:

                r = self._cap_box.screen_physical_rect()
                if r is not None and not r.isEmpty():
                    self._cap_box.set_offset((r.x(), r.y(), r.width(), r.height()))
                self._cap_box.set_hwnd(0)
        self._update_bound_label()




    def _grab_icon_frame(self):
        
        r = self._current_capture_rect()
        if r.isEmpty() or r.width() < 24 or r.height() < 24:
            QMessageBox.warning(
                self, L('pf_tip'), L('pf_cap_invalid_hint'))
            return None
        img = self._grab_frame(r)
        bgr = None
        try:
            bgr = core.qimage_to_bgr(img) if img is not None else None
        except Exception:
            bgr = None
        if bgr is None or float(bgr.std()) < 1.0:
            QMessageBox.warning(
                self, L('pf_tip'),
                L('pf_grab_fail'))
            return None
        return bgr

    def _refresh_icon_label(self, note: str = ""):
        lbl = getattr(self, _afd('uCs2RjY8T3EM62OE'), None)
        if lbl is None:
            return
        if not self._rec_icon_png:
            lbl.setText(L('pf_icon_unset_note'))
            return
        size = _afd('6w==')
        try:
            dec = core.decode_icon_template(self._rec_icon_png)
            if dec is not None:
                size = _afd('8S0iPDE=') % (dec[0].shape[1], dec[0].shape[0])
        except Exception:
            pass
        lbl.setText(L('pf_icon_set_note') % (size, (_afd('N8na') + note) if note else ""))

    def _push_capture_info_after_icon(self):
        pass

    def _set_icon_template(self, png, note: str = ""):
        self._rec_icon_png = bytes(png or b"")
        if self._rec_icon_png:
            # 正北这份同时也是"四朝向"里的 0° —— 一起落盘, 换卡片/换机器后
            # 引擎仍然能按实测形状生成 360° 模板。
            try:
                self._rec_icon_quads[0] = bytes(self._rec_icon_png)
                self._store_icon_quads()
            except Exception:
                pass
        self._rec_icon = None
        self._rec_icon_prior = None
        self._store_icon_template_param()
        self._refresh_icon_label(note)
        # 换了模板 -> 已有那份 360° 库就是**旧模板**生成的, 那一行必须如实说,
        # 否则它会一直安静地按旧图标比, 而界面上图标明明换过了。
        self._refresh_icon360_label()

    # ── 四朝向抠图: 落盘 (卡片参数 + .pfz 旁边的兄弟文件) ──────────────────
    def _quads_param(self) -> dict:
        """四朝向抠图 -> 卡片参数里的 base64 字典 (只放**有的**那些)。"""
        out = {}
        try:
            import base64 as _b64
            for deg, png in (self._rec_icon_quads or {}).items():
                if png:
                    out[str(int(deg) % 360)] = _b64.b64encode(
                        bytes(png)).decode("ascii")
        except Exception:
            return {}
        return out

    def _quads_sidecar_paths(self):
        """四朝向抠图在 .pfz 旁边的落点 -> [(角度, 路径), ...]。

        为什么要写文件、不只写卡片参数: 用户要能**替换**它 (换游戏/换图标皮肤
        时直接丢一张 PNG 过去), 而且 .pfz 走到哪它跟到哪 —— 与老的
        <名字>.icon.png 是同一条纪律。
        """
        out = []
        try:
            from mainapp.zujian.icon_capture_dialog import direction_out_path
            p = str(getattr(self, "_play_pfz_path", "") or "")
            if not p:
                paths = [v for v in (getattr(self, "_map_pfz_path", ""),
                                     self._pfz_path_from_params()) if v]
                p = paths[0] if paths else ""
            if not p:
                return out
            base_path = p + ".icon.png"
            for deg in (0, 90, 180, 270):
                if (self._rec_icon_quads or {}).get(deg):
                    out.append((deg, direction_out_path(base_path, float(deg))))
        except Exception:
            return []
        return out

    def _pfz_path_from_params(self) -> str:
        try:
            params = dict(getattr(self._node_item, "params", None) or {})
            return str(params.get("寻路录制路径") or "")
        except Exception:
            return ""

    def _store_icon_quads(self):
        """把四朝向抠图写进卡片参数 (+ 旁边的兄弟文件), 并刷新那一行提示。"""
        node = self._node_item
        if node is not None:
            try:
                if not isinstance(getattr(node, "params", None), dict):
                    node.params = {}
                node.params["寻路图标四向"] = self._quads_param()
                node.update()
            except Exception:
                pass
        for deg, path in self._quads_sidecar_paths():
            try:
                png = (self._rec_icon_quads or {}).get(deg)
                if not png:
                    continue
                d = os.path.dirname(path)
                if d:
                    os.makedirs(d, exist_ok=True)
                with open(path, "wb") as fh:
                    fh.write(bytes(png))
            except Exception:
                continue
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass
        try:
            self._refresh_icon_quads_label()
        except Exception:
            pass

    def _refresh_icon_quads_label(self):
        """如实报"四个朝向抠了几张" —— 少一张时引擎仍然只按单模板转。"""
        lbl = getattr(self, "lbl_icon_quads", None)
        if lbl is None:
            return
        try:
            have = [d for d in (0, 90, 180, 270)
                    if (self._rec_icon_quads or {}).get(d)]
            names = {0: L('pf_q_dir_n'), 90: L('pf_q_dir_e'),
                     180: L('pf_q_dir_s'), 270: L('pf_q_dir_w')}
            if not have:
                lbl.setText(L('pf_q_none'))
            else:
                lbl.setText(L('pf_q_have')
                            % (len(have),
                               L('pf_q_sep').join(names[d] for d in have),
                               "" if len(have) >= 2 else L('pf_q_one')))
        except Exception:
            pass

    def _load_icon_quads_from(self, pfz_path: str = "", params=None):
        """从 .pfz 旁边的兄弟文件 / 卡片参数里**读回**四朝向抠图。"""
        try:
            # **局部导入**: 本模块顶层没有 pb, 直接写 pb.xxx 会在运行时 NameError
            # (打包门禁 tools/af_name_integrity_check.py 就是专门抓这个的)。
            from mainapp.zujian import pathfinder_playback as _pb
            if params is None:
                params = dict(getattr(self._node_item, "params", None) or {})
            got = _pb.load_icon_quads(pfz_path or self._pfz_path_from_params(),
                                      params)
        except Exception:
            got = []
        if got:
            try:
                self._rec_icon_quads = {int(round(float(d))) % 360: bytes(p)
                                        for d, p in got}
            except Exception:
                pass
        try:
            self._refresh_icon_quads_label()
        except Exception:
            pass
        return len(got)

    @staticmethod
    def _key_label(text: str) -> QLabel:
        """键位区的小标签: 右对齐, 紧贴它管的那个输入框。"""
        lb = QLabel(text)
        lb.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lb.setObjectName("Hint")
        return lb

    def _key_edit(self, which: str):
        """一个键位输入框: 点一下 -> 按下要用的键 -> 自动填入并写进卡片参数。"""
        e = _make_path_key_button(str(DEFAULT_PATH_KEYS.get(which, "")))
        try:
            e.captured.connect(lambda _t: self._store_path_keys())
        except Exception:
            e.editingFinished.connect(self._store_path_keys)
        return e

    def _path_keys_dict(self) -> dict:
        """当前键位 (空框回落到默认值, 统一大写)。"""
        def _txt(w, key):
            try:
                raw = (w.hotkey_text() if hasattr(w, "hotkey_text")
                       else w.text())
            except Exception:
                raw = ""
            v = str(raw or "").strip().upper()
            return v or str(DEFAULT_PATH_KEYS.get(key, ""))

        try:
            return {
                "前": _txt(self.edit_key_fwd, "前"),
                "后": _txt(self.edit_key_back, "后"),
                "左": _txt(self.edit_key_left, "左"),
                "右": _txt(self.edit_key_right, "右"),
                "加速": _txt(self.edit_key_sprint, "加速"),
                "自动加速": bool(self.cb_auto_sprint.isChecked()),
            }
        except Exception:
            return dict(DEFAULT_PATH_KEYS)

    def _load_path_keys(self, cfg) -> None:
        """从卡片参数回填键位 (老卡片没有这段 -> 保持默认)。"""
        cfg = dict(cfg) if isinstance(cfg, dict) else {}
        pairs = ((self.edit_key_fwd, "前"), (self.edit_key_back, "后"),
                 (self.edit_key_left, "左"), (self.edit_key_right, "右"),
                 (self.edit_key_sprint, "加速"))
        _b = False
        try:
            _b = self.cb_auto_sprint.blockSignals(True)
            for w, k in pairs:
                v = str(cfg.get(k) or DEFAULT_PATH_KEYS.get(k, "")).strip().upper()
                v = v or DEFAULT_PATH_KEYS[k]
                if hasattr(w, "set_hotkey_text"):
                    w.set_hotkey_text(v)
                else:
                    w.setText(v)
            self.cb_auto_sprint.setChecked(bool(cfg.get("自动加速")))
        except Exception:
            pass
        finally:
            try:
                self.cb_auto_sprint.blockSignals(_b)
            except Exception:
                pass

    def _on_play_inject_changed(self, _idx: int):
        """「注入模型」下拉 -> 卡片参数 (执行侧按它选注入通道)。"""
        node = self._node_item
        if node is None:
            return
        try:
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            node.params['注入模型'] = str(self.combo_play_inject.currentData()
                                          or "普通键鼠")
            node.update()
        except Exception:
            pass

    def _store_path_keys(self):
        """键位改动 -> 卡片参数 (执行侧按它按键)。"""
        cfg = self._path_keys_dict()
        try:
            for w, k in ((self.edit_key_fwd, "前"), (self.edit_key_back, "后"),
                         (self.edit_key_left, "左"), (self.edit_key_right, "右"),
                         (self.edit_key_sprint, "加速")):
                if hasattr(w, "set_hotkey_text"):
                    if str(w.hotkey_text()) != cfg[k]:
                        w.set_hotkey_text(cfg[k])   # 让框里显示的就是最终值
                elif str(w.text() or "") != cfg[k]:
                    w.setText(cfg[k])
        except Exception:
            pass
        node = self._node_item
        if node is None:
            return
        try:
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            node.params['寻路按键配置'] = cfg
            # ④ 页的「自动加速」= ⑤ 页的「启用自动加速」: 两页写的是同一个开关,
            # 不然勾了这里、那边还是关的, 现场只会觉得"勾了没反应"。
            _conf = node.params.get('寻路设定')
            _conf = dict(_conf) if isinstance(_conf, dict) else {}
            _conf['sprint_enable'] = bool(cfg.get("自动加速"))
            node.params['寻路设定'] = _conf
            node.update()
        except Exception:
            pass
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _icon_template_param(self) -> bytes:
        try:
            params = getattr(self._node_item, _afd('pCgoeDgu'), None)
            if not isinstance(params, dict):
                return b""
            b64 = str(params.get(_afd('Mebh8eLy2rXbbqxtrNBj6ugb'), "") or "")
            if not b64:
                return b""
            import base64 as _b64
            return _b64.b64decode(b64)
        except Exception:
            return b""

    def _push_capture_info(self):
        """把「捕捉器配置 + 角色图标 + 360° 图标库目录」推给 ③ 页的编辑面板。

        库目录也一起推: ③ 页「获取角色当前位置」找图标时要用它, 拿不到就只能退回
        现场旋转的老通道 —— 而用户明明已经生成好那 360 张了。
        """
        try:
            p = getattr(self, "edit_panel", None)
            if p is not None and hasattr(p, "set_capture_info"):
                cfg = dict(self._capture_config_dict() or {})
                try:
                    cfg["icon360_dir"] = self._icon360_dir()
                except Exception:
                    pass
                p.set_capture_info(cfg, self._rec_icon_png)
        except Exception:
            pass

    def _store_icon_template_param(self):
        node = self._node_item
        if node is None:
            return
        try:
            import base64 as _b64
            if not isinstance(getattr(node, _afd('pCgoeDgu'), None), dict):
                node.params = {}
            node.params[_afd('Mebh8eLy2rXbbqxtrNBj6ugb')] = (
                _b64.b64encode(self._rec_icon_png).decode(_afd('tTo5cDw='))
                if self._rec_icon_png else "")
            node.update()
        except Exception:
            pass
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _on_capture_icon_setup(self):
        





        if self._recording:
            QMessageBox.information(self, L('pf_tip'), L('pf_recording_busy'))
            return
        bgr = self._grab_icon_frame()
        if bgr is None:
            return
        try:
            from mainapp.zujian.icon_capture_dialog import pick_icon_data
        except Exception as exc:
            QMessageBox.warning(self, L('pf_tip'), L('pf_icon_editor_unavailable') % (exc,))
            return
        ok, png, _dir = pick_icon_data(self, bgr, "")
        if not ok or not png:
            return
        _deg = int(round(float(_dir or 0.0))) % 360
        try:
            self._rec_icon_quads[_deg] = bytes(png)
        except Exception:
            pass
        if _deg == 0:
            # 正北: 走老路 (它同时是主模板, 只抠一张的卡片行为不变)。
            self._set_icon_template(png, L('pf_icon_note'))
        else:
            # 东/南/西: 只进"四朝向"那一份, **不覆盖主模板** —— 覆盖了就等于
            # 把"角色当前朝哪边"当成了"图标本身长什么样", 3D 那边会整体错向。
            self._store_icon_quads()
        self._push_capture_info()
        _have = len([d for d in (0, 90, 180, 270)
                     if self._rec_icon_quads.get(d)])
        _dn = {0: L('pf_q_dir_n'), 90: L('pf_q_dir_e'), 180: L('pf_q_dir_s'),
               270: L('pf_q_dir_w')}.get(_deg, str(_deg))
        QMessageBox.information(
            self, L('pf_done'),
            L('pf_icon_set_done') + (L('pf_q_saved') % (_dn, _have)))

    def _on_capture_icon_clear(self):
        if not self._rec_icon_png:
            return
        self._set_icon_template(b"", "")
        self._refresh_icon_label()

    # ────────────────── 360° 朝向图标库 ──────────────────
    def _icon360_dir(self) -> str:
        """本卡片的 360° 图标库目录 (跟着卡片目录走)。"""
        try:
            return core.icon360_dir_for(self._card_dir())
        except Exception:
            return ""

    def _refresh_icon360_label(self, note: str = ""):
        """那一行如实说库是什么状态 —— 包括「库是旧模板生成的」。"""
        lbl = getattr(self, "lbl_icon360", None)
        if lbl is None:
            return
        try:
            info = core.icon360_status(self._icon360_dir(), self._rec_icon_png)
            if not info.get("ok"):
                lbl.setText(L('pf_icon360_none'))
            elif info.get("stale"):
                lbl.setText(L('pf_icon360_stale'))
            else:
                w, h = info.get("size") or (0, 0)
                lbl.setText(L('pf_icon360_ready')
                            % (int(info.get("count") or 0), int(w), int(h)))
        except Exception:
            pass
        if note:
            try:
                lbl.setText(lbl.text() + note)
            except Exception:
                pass

    def _on_build_icon360(self):
        """拿抠好的模板生成 360 张朝向图, 落在本卡片的 icon360 目录里。"""
        if self._recording:
            QMessageBox.information(self, L('pf_tip'), L('pf_recording_busy'))
            return
        if not self._rec_icon_png:
            QMessageBox.warning(self, L('pf_tip'), L('pf_icon360_need_icon'))
            return
        out = self._icon360_dir()
        if not out:
            QMessageBox.warning(self, L('pf_tip'), L('pf_no_storage_dir'))
            return
        try:
            self.lbl_icon360.setText(L('pf_icon360_busy'))
            QApplication.processEvents()
        except Exception:
            pass
        try:
            meta = core.icon360_build(self._rec_icon_png, out)
        except Exception:
            meta = None
        if not meta:
            self._refresh_icon360_label()
            QMessageBox.warning(self, L('pf_tip'), L('pf_icon360_fail'))
            return
        try:
            self._store_icon360_dir_param(out)
        except Exception:
            pass
        # 库变了就得让下游都知道 (③ 页的编辑面板、④ 页的预览都拿着同一份配置)
        self._push_capture_info()
        self._refresh_icon360_label()
        QMessageBox.information(
            self, L('pf_done'),
            L('pf_icon360_done') % (int(meta.get("count") or 0), out))

    def _on_open_icon360_dir(self):
        d = self._icon360_dir()
        if not d or not os.path.isdir(d):
            QMessageBox.information(self, L('pf_tip'),
                                    L('pf_icon360_need_build'))
            return
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))
        except Exception as exc:
            QMessageBox.warning(self, L('pf_tip'),
                                L('pf_icon360_open_fail') % (exc,))

    def _store_icon360_dir_param(self, path: str):
        """把库目录写进卡片参数 (引擎侧不必再去推卡片目录在哪)。"""
        node = self._node_item
        if node is None:
            return
        try:
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            node.params['寻路图标360目录'] = str(path or "")
            node.update()
        except Exception:
            pass
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _update_bound_label(self):
        hwnd = self._resolve_target_hwnd()
        if hwnd > 0:
            self.lbl_bound.setText(L('pf_bound_ok').format(hwnd))
        else:
            self.lbl_bound.setText(L('pf_bound_none_hint'))

    def _update_capture_ui(self):
        # 每一次 UI 刷新都把形状推给捕捉框。捕捉框可能是从卡片配置重建的、
        # 也可能是更早创建的, 而形状是界面上的状态 —— 只靠信号同步会漏
        # (现场: 选了矩形, 框上还是圆的)。这里同步一次就永远一致。
        try:
            if self._cap_box is not None:
                self._cap_box.set_shape(self._cap_shape())
        except Exception:
            pass
        has = self._region_rect is not None
        editing = self._cap_box is not None and self._cap_box.is_editing()
        self.btn_finish_capture.setEnabled(editing)
        self.btn_clear_capture.setEnabled(self._cap_box is not None)
        try:
            _nd = self._nav_disc is not None
            self.btn_nav_disc.setText(L('nd_btn_adjust') if _nd else L('nd_btn'))
            self.btn_nav_disc_clear.setEnabled(_nd)
        except Exception:
            pass
        self.btn_create_capture.setText(L('pf_btn_readjust_capturer') if self._cap_box is not None else L('pf_btn_create_capturer'))
        if has:
            r = self._region_rect
            if self._cap_offset is not None:
                ox, oy, ow, oh = self._cap_offset
                self.lbl_region.setText(L('pf_region_offset').format(ox, oy, ow, oh, r.x(), r.y()))
            else:
                self.lbl_region.setText(L('pf_region_xy').format(r.x(), r.y(), r.width(), r.height()))
            img = _x4287(self._grab_frame(r), self._cap_shape())
            if img is not None and not img.isNull():
                self.cap_preview.setPixmap(QPixmap.fromImage(
                    img.scaled(340, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
        else:
            self.cap_preview.setText(L('pf_no_capturer'))
            self.lbl_region.setText(L('pf_region_unset'))
        self._update_bound_label()

    def _refresh_capture_preview(self):
        if self._recording:
            return
        if self._region_rect is None:
            return
        if self.tabs.currentIndex() != 0:
            return
        img = _x4287(self._grab_frame(self._current_capture_rect()),
                    self._cap_shape())
        if img is not None and not img.isNull():
            self.cap_preview.setPixmap(QPixmap.fromImage(
                img.scaled(340, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation)))

    def _current_capture_rect(self):

        if self._cap_box is not None:
            r = self._cap_box.screen_physical_rect()
            if r is not None and not r.isEmpty():
                if r != self._region_rect:
                    self._region_rect = QRect(r)
                return r

        if self._region_rect is None:
            return QRect()
        r = QRect(self._region_rect)
        if self.cb_follow.isChecked():
            hwnd = self._resolve_target_hwnd()
            if hwnd > 0:
                wr = _get_client_rect_screen(hwnd)
                if wr is not None and not wr.isEmpty():
                    if self._last_window_rect is not None:
                        dx = wr.x() - self._last_window_rect.x()
                        dy = wr.y() - self._last_window_rect.y()
                        r.translate(dx, dy)
                    self._last_window_rect = QRect(wr)
        return r





    def _capture_hwnd(self) -> int:
        
        if self._cap_box is not None:
            h = self._cap_box.hwnd()
            if h > 0:
                return int(h)
        if self.cb_follow.isChecked():
            h = self._resolve_target_hwnd()
            if h > 0:
                return int(h)
        return int(getattr(self, _afd('izo/aiY0UEA64HuELg=='), 0) or 0)

    def _grab_frame(self, rect: QRect):
        
        try:
            rect = rect.normalized()
        except Exception:
            pass
        if rect is None or rect.isEmpty():
            return QImage()
        hwnd = self._capture_hwnd()
        if hwnd > 0:
            try:
                from mainapp.worker.capture import wgc_capture
                cr = _get_client_rect_screen(hwnd)
                if cr is not None and not cr.isEmpty():
                    img = wgc_capture.capture_client_region(
                        hwnd,
                        int(rect.x() - cr.x()), int(rect.y() - cr.y()),
                        int(rect.width()), int(rect.height()))
                    if img is not None and not img.isNull():
                        return img
            except Exception:
                pass
        return _grab_region_image(rect)




    def _fps(self):
        try:
            return float(self.combo_fps.currentText().split()[0])
        except Exception:
            return 10.0

    def _rate_txt(self) -> str:
        """录制状态里那行「实际处理能力」。

        帧率调得比处理能力高时, 现场看到的是「地图卡住不动」 —— 光看画面分不清
        是没抓到帧、还是抓到了处理不过来。把每帧耗时/跳过帧数摆出来, 用户自己
        就能判断该把「录制频率」调到多少。
        """
        ms = float(getattr(self, "_proc_ms", 0.0) or 0.0)
        skip = int(getattr(self, "_skip_frames", 0) or 0)
        if ms <= 0.0:
            return ""
        txt = L('pf_rate_proc').format(ms)
        fps = 1000.0 / ms if ms > 0 else 0.0
        txt += L('pf_rate_cap').format(fps)
        if skip:
            txt += L('pf_rate_skip').format(skip)
        try:
            if fps + 1.0 < float(self._fps()):
                txt += L('pf_rate_over')
        except Exception:
            pass
        return txt

    def _on_record_start(self):
        if self._region_rect is None:
            QMessageBox.information(self, L('pf_tip'), L('pf_need_capturer'))
            self.tabs.setCurrentIndex(0)
            return
        if self._recording or self._countdown_left > 0:
            return
        r = self._current_capture_rect()
        if r.isEmpty() or r.width() < 24 or r.height() < 24:
            QMessageBox.warning(self, L('pf_tip'), L('pf_cap_invalid'))
            return

        if self._cap_box is not None and self._cap_box.is_editing():
            self._cap_box.finish_edit()

        hwnd = self._resolve_target_hwnd() if self.cb_follow.isChecked() else 0
        if hwnd > 0:
            _bring_window_to_front(hwnd)
        # 自备大地图的预览在 ③ 页, 与这里的实时拼接**互不干扰**, 不用再切。
        self._pending_rec_start = True
        self._countdown_left = 3
        self._countdown_timer.start()
        self.btn_rec_start.setEnabled(False)
        self.lbl_rec_status.setText(L('pf_status_prep_rec'))
        self._show_countdown(_afd('5w=='))
        self._update_capture_ui()

    def _on_countdown_tick(self):
        self._countdown_left -= 1
        if self._countdown_left > 0:
            self.lbl_rec_status.setText(L('pf_status_countdown_rec').format(self._countdown_left))
            self.lbl_play_state.setText(L('pf_status_countdown_play').format(self._countdown_left))
            self._show_countdown(str(self._countdown_left))
            return
        self._countdown_timer.stop()
        self._show_countdown(L('pf_countdown_go'))
        QTimer.singleShot(400, self._clear_countdown_display)
        if self._pending_rec_start:
            self._pending_rec_start = False
            self._begin_recording()

    def _show_countdown(self, text):
        if self._cap_box is not None:
            self._cap_box.show_countdown(text)
        if self.tabs.currentIndex() == 1:
            self.rec_preview.setText(L('pf_countdown_fmt').format(text))

    def _clear_countdown_display(self):
        if self._cap_box is not None:
            self._cap_box.clear_countdown()
        if not self._recording:
            self.rec_preview.setText(L('pf_wait_record'))

    def _begin_recording(self):
        r = self._current_capture_rect()
        if r.isEmpty() or r.width() < 24 or r.height() < 24:
            QMessageBox.warning(self, L('pf_tip'), L('pf_cap_invalid'))
            self.btn_rec_start.setEnabled(True)
            return
        self._bound_hwnd = self._resolve_target_hwnd() if self.cb_follow.isChecked() else 0
        self._last_window_rect = _get_client_rect_screen(self._bound_hwnd) if self._bound_hwnd > 0 else None
        if self._cap_box is not None:
            self._cap_box.set_edit_mode(False)
            self._cap_box.set_recording(True)



        _fps = self._fps()
        _md_scale = min(3.0, math.sqrt(10.0 / max(1.0, _fps)))
        _transparent = self._mini_transparent()
        # 「小地图随角色旋转」那个开关 (⑤ 页, 卡片参数「寻路设定」里的
        # map_rotates)。**回放侧一直按它走, 录制侧以前漏了**: 北朝上的固定小地图
        # 也照样在 ±50° 里逐帧猜角度, 猜歪的帧就被按错误角度写进地图 —— 现场看到
        # 的是"某几张图片堆叠不到位"的重影 + 边缘参差不齐。默认 False = 固定朝向
        # (与 pathfinder_playback.DEFAULTS 同一个默认)。
        _rotates = False
        try:
            _st = dict((self._node_item.params or {}).get('寻路设定') or {})
            _rotates = bool(_st.get('map_rotates', False))
        except Exception:
            _rotates = False
        self._tracker = core.PlayerTracker(
            r.width(), r.height(),
            max_delta=int(max(24, r.width() // 5) * _md_scale),

            rot_range_deg=max(50.0, min(120.0, 50.0 * _md_scale)),
            transparent_bg=_transparent,
            rot_lock=(not _rotates))
        # 写入区域形状跟着「捕捉范围」走: 方形小地图必须整帧都拼 (旧实现
        # 无条件按内切圆写, 方地图拼出来是一张圆地图), 圆形小地图才切掉圆外。
        self._stitcher = core.Stitcher(r.width(), r.height(),
                                       keep_shape=self._cap_shape(),
                                       transparent_bg=_transparent)
        self._player_heading = None
        # 位姿跳变补挪 (见 _process_frame 里 warp_recent 的用法)
        self._pend_box = None
        self._pend_shift = (0.0, 0.0)
        self._rec_busy = False
        self._proc_ms = 0.0
        self._skip_frames = 0
        self._frames = 0
        self._lost_frames = 0



        self._mov = None
        self._mov_n = 0
        self._prev_gray_mov = None
        self._boot_mask = None
        self._boot_mask_key = None
        self._last_write_pose = None
        self._anchor_hist = []
        self._anchor_good = False
        self._static_lost = 0
        self._static_write_n = 0
        self._anchor_pause_n = 0
        self._falsify_vel = None
        self._falsify_t = None
        self._falsify_streak = 0
        self._prev_frame_t = None
        self._proj_dist = 0.0
        self._last_player_pos = None
        self._path_smooth_pos = None



        self._rec_icon = None
        self._rec_icon_prior = None
        self._rec_icon_t = None
        # 角色在捕捉框里的位置 (相对框心的像素偏移) 与最近一次的图标位置。
        # 录制的**路线点**用的是"框心世界坐标 + 这个偏移", 不是框心本身 ——
        # 见 _process_frame 里那段说明。
        self._icon_off = None
        self._icon_pos = None
        self._player_pos = None
        # 有 360° 图标库就**只认库** (逐张比 360 个朝向), 没有才退回现场旋转的
        # IconHeading。库里那张模板与这里的 _rec_icon_png 是同一张, 所以两条路
        # 报出来的位置/朝向同源。
        if self._rec_icon_png or self._icon360_dir():
            try:
                ic = core.make_icon_matcher(self._rec_icon_png,
                                            self._icon360_dir(),
                                            min_score=0.30)
                self._rec_icon = ic if (ic is not None and ic.ok) else None
            except Exception:
                self._rec_icon = None
        self._last_tracker_t = None
        self._dropped_frames = 0

        self._dbg_dir = core.make_debug_dump_dir() if self.cb_dbg.isChecked() else None
        self._dbg_lines = []
        self._dbg_idx = 0

        scene = self.map_view.scene()
        scene.clear()
        self._map_tiles = {}
        self._map_fitted = False
        self._path_item = None
        self._player_dot = None
        self.lbl_map_info.setText(L('pf_map_stitching'))
        self._recording = True
        self._paused = False
        self._last_render = 0.0
        self.btn_rec_start.setEnabled(False)
        self.btn_rec_pause.setEnabled(True)
        self.btn_rec_stop.setEnabled(True)
        self.btn_rec_save.setEnabled(False)
        self.lbl_rec_status.setText(L('pf_status_recording'))
        interval = max(30, int(1000.0 / self._fps()))

        self._rec_queue = _queue.Queue(maxsize=2)
        self._rec_stop = threading.Event()
        self._rec_thread = threading.Thread(
            target=self._rec_worker_loop, name=_afd('pC93azA+UFwBpXuFOBOnfg=='), daemon=True)
        self._rec_thread.start()
        self._capture_timer.start(interval)

    def _on_record_pause(self):
        if not self._recording:
            return
        self._paused = not self._paused
        if self._paused:
            self._capture_timer.stop()
            self.btn_rec_pause.setText(L('pf_btn_resume'))
            self.lbl_rec_status.setText(L('pf_status_paused'))
        else:
            self._capture_timer.start(max(30, int(1000.0 / self._fps())))
            self.btn_rec_pause.setText(L('pf_btn_pause'))
            self.lbl_rec_status.setText(L('pf_status_recording_short'))

    def _on_record_stop(self):

        if self._countdown_left > 0 or self._pending_rec_start:
            self._countdown_timer.stop()
            self._countdown_left = 0
            self._pending_rec_start = False
            self._clear_countdown_display()
            self.btn_rec_start.setEnabled(True)
            self.lbl_rec_status.setText(L('pf_status_cancelled'))
            self._update_capture_ui()
        if not self._recording:
            return
        self._recording = False
        self._paused = False
        self._capture_timer.stop()
        self._rec_busy = False

        if self._rec_thread is not None:
            if self._rec_stop is not None:
                self._rec_stop.set()
            if self._rec_queue is not None:
                try:
                    self._rec_queue.put_nowait(None)
                except Exception:
                    pass
            self._rec_thread.join(3.0)
            self._rec_thread = None
            self._rec_queue = None
            self._rec_stop = None
        self._clear_countdown_display()
        # 停录这一次必须是最新的图 (预览带节流, 平时的刷新可能差一两帧)
        self._render_map(force=True)

        dbg_txt = ""
        if self._dbg_dir is not None and self._dbg_lines:
            try:
                from pathlib import Path
                (Path(self._dbg_dir) / _afd('uCY9Nz8uUEAJ')).write_text(
                    _afd('3g==').join(self._dbg_lines) + _afd('3g=='), encoding=_afd('oT08NG0='))
                dbg_txt = L('pf_dbg_frames').format(self._dbg_dir)
            except Exception:
                pass
        if self._cap_box is not None:
            self._cap_box.set_recording(False)
            self._cap_box.set_edit_mode(False)
        self.btn_rec_start.setEnabled(True)
        self.btn_rec_pause.setEnabled(False)
        self.btn_rec_pause.setText(L('pf_btn_pause'))
        self.btn_rec_stop.setEnabled(False)
        drop_txt = L('pf_drop_frames').format(self._dropped_frames) if self._dropped_frames else ""
        self.lbl_rec_status.setText(
            L('pf_status_stopped').format(self._frames, self._lost_frames, drop_txt)
            + self._rate_txt() + dbg_txt)
        has = (self._stitcher is not None
               and self._stitcher.world_bbox() is not None)
        self.btn_rec_save.setEnabled(has)
        if not has:
            QMessageBox.information(self, L('pf_tip'), L('pf_no_valid_data'))

    def _on_capture_tick(self):
        """采集定时器: 录制中把画面塞进录制队列。

        **上一帧还没处理完就整帧跳过**: 抓帧本身要占 UI 线程, 抓来又丢掉只是
        白花时间 —— 帧率调得比处理能力高时, 现场看到的就是「地图卡住不动」。
        跳过只记账, 实际帧率自动等于处理能力。
        """
        if not self._recording or self._paused:
            return
        if self._rec_busy:
            self._skip_frames += 1
            return
        try:
            r = self._current_capture_rect()
            if r.isEmpty():
                return
            img = self._grab_frame(r)
            if img is None or img.isNull():
                return
            q = self._rec_queue
            if q is None:
                return
            item = (img.copy(), QRect(r), time.time())
            self._rec_busy = True
            try:
                q.put_nowait(item)
            except _queue.Full:
                try:
                    q.get_nowait()
                except _queue.Empty:
                    pass
                self._dropped_frames += 1
                self._skip_frames += 1
                try:
                    q.put_nowait(item)
                except _queue.Full:
                    self._rec_busy = False
        except Exception as e:
            self._rec_busy = False
            self._lost_frames += 1
            if self._lost_frames % 30 == 1:
                self.lbl_rec_status.setText(L('pf_status_grab_err').format(e))




    def _rec_worker_loop(self):
        q = self._rec_queue
        stop = self._rec_stop
        while q is not None and stop is not None and not stop.is_set():
            try:
                item = q.get(timeout=0.15)
            except _queue.Empty:
                continue
            if item is None:
                break
            img, rect, t = item
            t0 = time.perf_counter()
            try:
                payload = self._process_frame(img, rect, t)
            except Exception as e:
                payload = {'error': str(e)}
            self._proc_ms = (time.perf_counter() - t0) * 1000.0
            # 处理完才允许抓下一帧: 抓帧在 UI 线程, 抓来又丢掉毫无意义。
            self._rec_busy = False
            if payload is not None:
                self._rec_bridge.frame_done.emit(payload)

    def _process_frame(self, img, rect, t):
        
        tracker = self._tracker
        stitcher = self._stitcher
        if tracker is None or stitcher is None:
            return None
        arr = core.qimage_to_bgr(img)
        if arr is None:
            return None
        self._frames += 1
        fw, fh = rect.width(), rect.height()





        anchor_confirmed = sum(self._anchor_hist[-10:]) >= 3
        tracker.allow_static_freeze = (anchor_confirmed
                                       and self._static_lost < 4)



        dt_tr = None
        if self._last_tracker_t is not None:
            dt_tr = t - self._last_tracker_t
            if dt_tr <= 0.0 or dt_tr > 2.0:
                dt_tr = None
        self._last_tracker_t = t
        ok = tracker.update(arr, dt=dt_tr)
        if not ok:
            self._lost_frames += 1




        static = bool(getattr(tracker, _afd('uCgpbQouS08R4W8='), False))
        px, py = tracker.world_x, tracker.world_y



        gray_mov = core.to_gray_bgr(arr)
        if gray_mov is not None and core._HAS_CV:
            try:
                gray_mov = core.cv2.GaussianBlur(gray_mov, (0, 0), 1.5)
            except Exception:
                pass
        prev_mov = self._prev_gray_mov
        if self._mov is None and gray_mov is not None:
            self._mov = np.zeros(gray_mov.shape, dtype=np.float32)
        if gray_mov is not None and prev_mov is not None \
                and prev_mov.shape == gray_mov.shape:
            diff = np.abs(gray_mov.astype(np.int16)
                          - prev_mov.astype(np.int16))
            self._mov = self._mov * 0.85 + diff.astype(np.float32) * 0.15
            self._mov_n += 1
        self._prev_gray_mov = gray_mov






        write_mask = None
        if self._mov is not None and self._mov_n >= 6:
            # 「帧间不动 = HUD」这条判据只认**成片或贴边**的静止区 (见
            # core.hud_write_mask): 一片平坦地形帧间同样不动, 以前会被一起拒掉
            # —— 现场就是"那几块地方走多少遍都是黑的, 周围有纹理的部分却很快
            # 生成出来, 反复路过才慢慢补上一点"。
            write_mask = core.hud_write_mask(self._mov)
        if write_mask is None:
            write_mask = self._bootstrap_write_mask(arr.shape[0],
                                                    arr.shape[1])






        scene_moved = core.scene_changed(prev_mov, gray_mov)




        anchor_dxy = None
        if self._frames > 3:
            if not static:
                allow_wide = (not self._anchor_good) \
                    or (self._frames % 8 == 0)
                with self._stitcher_lock:
                    anchor_dxy = self._relocalize_recording(
                        arr, fw, fh, allow_wide=allow_wide)
                px, py = tracker.world_x, tracker.world_y
                _asc = float(getattr(tracker, _afd('uCgpbQo8UU0N5361ORutfhA='), 0.0) or 0.0)
                self._anchor_good = (anchor_dxy is not None and _asc >= 0.42)
                # **位姿跳变后的补挪**: 走过一片没有纹理的地方时, 逐帧匹配没信号,
                # 位姿会卡住不动, 内容就一直往同一小块堆; 走到有特征的地方锚定一把
                # 拽回去 —— 那段内容就留在了错的位置 (现场: "堆叠过多然后一下子跳
                # 到新的延展层"的错位痕)。这里把"上次确信锚定之后写进去的那一块"
                # 按期间累计的修正整体挪回去。只挪那一块、只往空的地方写。
                with self._stitcher_lock:
                    if anchor_dxy is not None and not static:
                        self._pend_shift = (
                            self._pend_shift[0] + float(anchor_dxy[0]),
                            self._pend_shift[1] + float(anchor_dxy[1]))
                    # **补挪默认关掉** (Stitcher._RECENT_WARP = False): 自动触发
                    # 会把"本来就对的内容"也搬走, 每搬一次在原地留一份副本, 反复
                    # 触发就是现场那"一叠摊开的副本 + 黑缝"。范围统计留着, 等拿到
                    # 现场帧把"确实整块写歪"的判据量出来再开。
                    if _asc >= 0.55:
                        if (self._pend_box is not None
                                and getattr(stitcher, "_RECENT_WARP", False)):
                            _sx, _sy = self._pend_shift
                            if math.hypot(_sx, _sy) >= 4.0:
                                stitcher.warp_recent(_sx, _sy, self._pend_box)
                        self._pend_box = None
                        self._pend_shift = (0.0, 0.0)
            elif self._frames % 2 == 0:
                with self._stitcher_lock:
                    anchor_dxy = self._relocalize_recording(arr, fw, fh,
                                                            static_verify=True)
                px, py = tracker.world_x, tracker.world_y
                if anchor_dxy is not None and math.hypot(*anchor_dxy) > 1.0:
                    self._falsify_streak += 1
                    if self._falsify_t is not None:
                        dtv = max(0.05, t - self._falsify_t)
                        self._falsify_vel = (anchor_dxy[0] / dtv,
                                             anchor_dxy[1] / dtv)
                    self._falsify_t = t
                else:
                    self._falsify_streak = 0
                    self._falsify_vel = None
                    self._falsify_t = None
        if not static:
            self._falsify_streak = 0
            self._falsify_vel = None
            self._falsify_t = None


        if static and anchor_dxy is None and scene_moved:
            self._static_lost += 1
        elif anchor_dxy is not None or not static:
            self._static_lost = 0





        projecting = False
        if static and scene_moved and self._falsify_streak >= 2 \
                and self._falsify_vel is not None \
                and self._prev_frame_t is not None:
            dt = t - self._prev_frame_t
            if 0.0 < dt < 0.5:
                step = math.hypot(*self._falsify_vel) * dt
                if self._proj_dist + step <= 600.0:
                    with self._stitcher_lock:
                        tracker.world_x += self._falsify_vel[0] * dt
                        tracker.world_y += self._falsify_vel[1] * dt
                    px, py = tracker.world_x, tracker.world_y
                    self._proj_dist += step
                    projecting = True
        self._prev_frame_t = t


        self._anchor_hist.append(anchor_dxy is not None)
        if len(self._anchor_hist) > 60:
            self._anchor_hist.pop(0)
        anchor_txt = L('pf_anchor_ok') if anchor_dxy is not None else L('pf_anchor_bad')
        if len(self._anchor_hist) >= 40:
            rate = sum(self._anchor_hist) / len(self._anchor_hist)
            if rate < 0.2:
                anchor_txt += L('pf_anchor_low').format(rate)











        exclude = None
        map_empty = stitcher.world_bbox() is None

        bootstrap = (self._frames <= 90
                     and sum(self._anchor_hist[-12:]) < 2)








        should_write = False
        if static:
            should_write = ((anchor_dxy is not None
                             and math.hypot(*anchor_dxy) > 5.0)
                            or (map_empty and scene_moved and ok)
                            or projecting)
            if should_write and anchor_dxy is not None \
                    and not projecting and not (map_empty and scene_moved):


                self._static_write_n += 1
                if self._static_write_n > 3:
                    should_write = False
        else:
            self._static_write_n = 0
            self._proj_dist = 0.0
            should_write = ok or anchor_dxy is not None
            if should_write and not map_empty:






                anchor_strong = (
                    anchor_dxy is not None
                    and float(getattr(tracker, _afd('uCgpbQo8UU0N5361ORutfhA='), 0.0)
                              or 0.0) >= 0.5)
                if should_write and not bootstrap and not anchor_strong \
                        and abs(float(getattr(tracker, _afd('uCgpbQo8UUkJ7Q=='), 0.0)
                                      or 0.0)) > math.radians(4.0):
                    should_write = False
                lwp = self._last_write_pose
                theta_suspect = (
                    anchor_dxy is not None
                    and abs(float(getattr(tracker, _afd('uCgpbQo8UU0N5361Lgyq'), 0.0) or 0.0))
                    > math.radians(12.0))
                if theta_suspect:
                    self._anchor_pause_n += 1
                    if self._anchor_pause_n > 2:
                        self._anchor_pause_n = 0
                    else:
                        should_write = False
                else:
                    self._anchor_pause_n = 0







                if should_write and lwp is not None and not bootstrap:
                    pose_adv = math.hypot(px - lwp[0], py - lwp[1])
                    if pose_adv < 2.5:
                        should_write = False
        wrote = False
        if should_write:
            with self._stitcher_lock:
                stitcher.add_frame(arr, px, py,
                                   angle=tracker.world_theta,
                                   exclude_pos=exclude,
                                   frame_mask=write_mask,
                                   overwrite=bootstrap)
            wrote = True
            self._last_write_pose = (px, py, tracker.world_theta)
            # "最近这一段"= 自上次确信锚定以来写进去过的范围 (补挪要用)
            try:
                _hx = fw / 2.0 + 2.0
                _hy = fh / 2.0 + 2.0
                _b = (px - _hx, py - _hy, px + _hx, py + _hy)
                _pb = self._pend_box
                if _pb is None:
                    self._pend_box = _b
                else:
                    self._pend_box = (min(_pb[0], _b[0]), min(_pb[1], _b[1]),
                                      max(_pb[2], _b[2]), max(_pb[3], _b[3]))
            except Exception:
                pass
        # 本帧的角色图标角读数 (只在"角色真的动了"的分支里测)。先初始化,
        # 免得静止帧引用到未绑定的名字。
        icon_ang = None
        if not static or wrote:




            sp = getattr(self, _afd('izk7bT0CTEMK53iCFQitfw=='), None)
            if sp is None:
                self._path_smooth_pos = (px, py)
            else:
                k_sm = 0.55
                self._path_smooth_pos = (sp[0] + (px - sp[0]) * k_sm,
                                         sp[1] + (py - sp[1]) * k_sm)
            spx, spy = self._path_smooth_pos



            # 角色在帧内的**真实位置**: 找角色图标的中心, 而不是拿捕捉框中心
            # 顶替。捕捉框是用户手画的, 小地图也不一定把角色摆在正中; 拿框心
            # 顶替的后果非常隐蔽 —— 整条路线会整体偏移一个固定矢量, 大地图上
            # 完全看不出来, 只表现为"角色总是走在路线旁边"。
            icon_ang = None
            if self._rec_icon is not None:
                try:
                    hit = self._rec_icon.locate(
                        arr,
                        prior_xy=(self._icon_pos
                                  if self._icon_pos is not None else None),
                        prior=self._rec_icon_prior,
                        search_deg=(REC_ICON_TRACK_DEG
                                    if self._rec_icon_prior is not None
                                    else None))
                    if hit is None and self._rec_icon_prior is not None:
                        # 带先验的局部搜索没命中 -> 放开全画面再找一次。角色
                        # 瞬移/被传送/读图之后先验必然是错的, 只信局部就会
                        # 一直找不着, 位置卡在旧地方。
                        hit = self._rec_icon.locate(arr)
                    if hit is not None:
                        self._icon_pos = (float(hit[0]), float(hit[1]))
                        icon_ang = float(hit[2])
                        self._rec_icon_prior = icon_ang
                        self._rec_icon_t = float(t)
                        off = (float(hit[0]) - fw / 2.0,
                               float(hit[1]) - fh / 2.0)
                        if self._icon_off is None:
                            self._icon_off = off
                        else:
                            # 平滑: 图标匹配本身有 1~2px 抖动, 直接加进路线点
                            # 会让整条路线毛糙。位置是缓变的, 平滑无副作用。
                            k_off = 0.35
                            self._icon_off = (
                                self._icon_off[0] + (off[0] - self._icon_off[0]) * k_off,
                                self._icon_off[1] + (off[1] - self._icon_off[1]) * k_off)
                except Exception:
                    icon_ang = None
            # 角色位置 = 框心世界坐标 + 图标相对框心的偏移。
            # **只用来画界面上那个绿点** —— 本页不再记录任何轨迹。
            spx, spy = self._player_world_pos(self._path_smooth_pos)
            self._player_pos = (spx, spy)

        if self._dbg_dir is not None:
            try:
                self._dbg_idx += 1
                img.save(os.path.join(self._dbg_dir,
                                      f"frame_{self._dbg_idx:05d}.png"))
                self._dbg_lines.append(json.dumps({
                    _afd('vQ=='): self._dbg_idx, _afd('oA=='): round(t, 3),
                    _afd('pz07bTw+'): static, _afd('uyI='): bool(ok),
                    _afd('pyo1azA='): round(float(tracker.last_score), 3),
                    _afd('rA=='): round(px, 2), _afd('rQ=='): round(py, 2),
                    _afd('oCE/bTQ='): round(tracker.world_theta, 4),
                    _afd('tSc5cTovWko='): bool(anchor_dxy is not None),
                    _afd('ozs1bTA='): bool(wrote),
                }, ensure_ascii=False))
            except Exception:
                pass
        # 界面上那个位置点画的是**角色**(图标中心)所在, 不是捕捉框中心
        _pp = self._player_pos or (px, py)
        return {
            _afd('pDs/bzw4SA=='): img,
            _afd('pDE='): float(_pp[0]), _afd('pDA='): float(_pp[1]),
            "ioff": (list(self._icon_off) if self._icon_off else None),
            _afd('oCE/bTQ='): float(tracker.world_theta),
            _afd('pyo1azA='): float(tracker.last_score),
            _afd('pz07bTw+'): static, _afd('uyI='): bool(ok),
            _afd('tSc5cTov'): bool(anchor_dxy is not None),
            _afd('ozs1bTA='): bool(wrote),
            _afd('sjs7dDAu'): self._frames,
            _afd('uCYpbQ=='): self._lost_frames,
            _afd('sDs1aSU4Ww=='): self._dropped_frames,
            _afd('tSc5cTovYFod/A=='): anchor_txt,
        }

    def _on_worker_frame_done(self, p):
        
        if not self._recording:
            return
        try:
            if _afd('sTsodic=') in p:
                self._lost_frames += 1
                if self._lost_frames % 30 == 1:
                    self.lbl_rec_status.setText(L('pf_status_rec_err').format(p['error']))
                return
            self._frames = p[_afd('sjs7dDAu')]
            self._lost_frames = p[_afd('uCYpbQ==')]
            self._dropped_frames = p[_afd('sDs1aSU4Ww==')]
            self._last_player_pos = (p[_afd('pDE=')], p[_afd('pDA=')])
            # 录制中的实时小地图同样按「捕捉范围」显示: 与最终拼进大地图的
            # 是同一块, 用户才能边录边确认自己选对了没有。
            _raw = p.get(_afd('pDs/bzw4SA=='))
            img = _x4287(_raw, self._cap_shape()) if _raw is not None else None
            if img is not None and not img.isNull():
                self.rec_preview.setPixmap(QPixmap.fromImage(
                    img.scaled(300, 200, Qt.KeepAspectRatio,
                               Qt.FastTransformation)))
            self.lbl_rec_pos.setText(
                L('pf_pos_score').format(p['px'], p['py'], p['score']) + p.get(_afd('tSc5cTovYFod/A=='), "")
                + ((L('pf_icon_offset') % (p["ioff"][0], p["ioff"][1]))
                   if p.get("ioff")
                   else L('pf_icon_unlocated'))
                + self._rate_txt())
            now = time.time()
            if now - self._last_render > 0.15:
                self._last_render = now
                self._render_map()
        except Exception as e:


            self._worker_err_n = getattr(self, _afd('iz41az44TXEA+n61JA=='), 0) + 1
            if self._worker_err_n % 60 == 1:
                self.lbl_rec_status.setText(L('pf_status_render_err').format(e))

    def _player_world_pos(self, frame_pos):
        """捕捉框中心的世界坐标 -> **角色**的世界坐标。

        两步之差就是「图标相对框心的像素偏移」。这一步单独抽出来, 是因为它
        错的时候从界面上完全看不出来: 整条路线会整体平移一个固定矢量, 地图
        还是那张地图、路线还是那条路线, 只是角色永远走在路线旁边。抽出来才
        能离线把它钉住 (见 tools/pf_route_editor_check.py)。

        还没定位到图标 (用户没抠角色图标, 或这一帧没找到) 时退回框心, 并且
        状态行会写明「图标未定位(用框心)」 —— 悄悄退回框心才是真正危险的。
        """
        try:
            off = getattr(self, "_icon_off", None) or (0.0, 0.0)
            return (float(frame_pos[0]) + float(off[0]),
                    float(frame_pos[1]) + float(off[1]))
        except Exception:
            return (float(frame_pos[0]), float(frame_pos[1]))

    def _bootstrap_write_mask(self, fh: int, fw: int):
        
        key = (fw, fh, self._cap_shape())
        # 用 getattr: 这个方法以前只在录制流程里被调用 (那之前字段一定建好了),
        # 现在形状可以在没开始录制时就切换并核对, 不能假设字段已存在。
        if (getattr(self, "_boot_mask_key", None) != key
                or getattr(self, "_boot_mask", None) is None):
            m = np.zeros((fh, fw), dtype=np.float32)
            if self._cap_shape() == "circle":
                # 圆形小地图: 圆外那一圈是游戏的背景/HUD, 拼进大地图只会糊上
                # 一层杂色, 所以一开始就不要它。
                yy, xx = np.mgrid[0:fh, 0:fw]
                rr = np.sqrt((xx - fw / 2.0) ** 2 + (yy - fh / 2.0) ** 2)
                m[rr <= min(fw, fh) * 0.5] = 1.0
            else:
                # 矩形小地图: 四个角一样是内容, 整帧都要。
                m[:, :] = 1.0
            self._boot_mask = m
            self._boot_mask_key = key
        return self._boot_mask

    def _relocalize_recording(self, arr, fw: int, fh: int, static_verify: bool = False,
                              allow_wide: bool = True):
        












        if self._tracker is None or self._stitcher is None:
            return None
        return core.anchor_relocalize(self._tracker, self._stitcher, arr,
                                      fw, fh,
                                      static_verify=static_verify,
                                      allow_wide=allow_wide,
                                      frame_no=self._frames)

    def _render_map(self, force: bool = False):
        











        # 自备大地图有自己的预览视图 (③ 地图编辑页), 这里只管实时拼接 ——
        # 两套坐标毫无关系, 再也没有"现在铺的是哪张图"的问题。
        if self._stitcher is None:
            return
        st = self._stitcher
        scene = self.map_view.scene()
        if not self._stitcher_lock.acquire(blocking=False):
            return
        try:
            dirty = st.pop_dirty_tiles()
            # **预览 = 保存出来的那一张**: 同一个 render_filled -> _finalize。
            # 内容是"原始 + 收毛边 + 补被包住的洞"; **没有观测到的区域是纯黑的
            # 虚无**, 不向外填平 —— 填出来的就是现场那句话: "没有生成的部分被
            # 涂抹成一坨了, 应该是纯黑的虚无才对"。
            # 历史 (都试过并已全部撤掉, 记在这里免得再走):
            #   * 逐瓦片"从四周向内填" -> 每块只看得见自己那 512x512, 拼出放射状
            #     补丁 ("拼接逻辑完全错了");
            #   * 整图 inpaint 填平 -> 没走到的外圈被涂抹成一大片沿边界的渐变
            #     条纹; 中途用户说过"没走到的区域自动拓展也可以", 现在明确要纯黑
            #     —— **以最新的为准**;
            #   * 自动量小地图范围去裁 -> 每帧范围不同, 帧与帧接不上 ("越改越错!");
            #   * 在拼接里挖角色图标 / 补地形色 -> 用户要的是"完全回到之前的录制
            #     方式"。
            fresh_tiles = []
            try:
                # force = 录制刚停: 这一次必须给最新的图。节流会让预览差一两帧,
                # 而停录之后不会再有下一次刷新了。
                _rf = st.render_filled(min_interval=(0.0 if force else 0.08))
            except Exception:
                _rf = None
            if _rf is not None:
                _arr, _ox, _oy = _rf
                try:
                    _img = core.bgr_to_qimage(_arr)
                except Exception:
                    _img = None
                if _img is not None:
                    fresh_tiles.append(("__whole__", _img,
                                        float(_ox), float(_oy)))
            bb = st.world_bbox()
        finally:
            self._stitcher_lock.release()
        if fresh_tiles and fresh_tiles[0][0] == "__whole__":
            # 整图模式: 只留一个场景项, 把以前逐瓦片铺的那些清掉
            try:
                for _k in [k for k in self._map_tiles if k != "__whole__"]:
                    _it = self._map_tiles.pop(_k, None)
                    if _it is not None:
                        scene.removeItem(_it)
            except Exception:
                pass
        for (key, img, wx, wy) in fresh_tiles:
            item = self._map_tiles.get(key)
            if item is None:
                item = scene.addPixmap(QPixmap.fromImage(img))
                item.setPos(wx, wy)
                item.setZValue(0)
                self._map_tiles[key] = item
            else:
                item.setPixmap(QPixmap.fromImage(img))
                item.setPos(wx, wy)
        if fresh_tiles and not self._map_fitted:
            if bb is not None:
                rect = QRectF(bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])
                self.map_view.fitInView(rect.adjusted(-8, -8, 8, 8),
                                        Qt.KeepAspectRatio)
                self._map_fitted = True

        if self._last_player_pos is not None:
            px, py = self._last_player_pos
            if self._player_dot is None:
                self._player_dot = QGraphicsEllipseItem(-5, -5, 10, 10)
                self._player_dot.setPen(QPen(QColor(0, 220, 90), 2))
                self._player_dot.setBrush(QColor(0, 220, 90, 120))
                self._player_dot.setZValue(2)
                scene.addItem(self._player_dot)
            self._player_dot.setPos(px, py)
            self._player_dot.setVisible(True)

            if self._recording and self._map_fitted:
                try:
                    vp = self.map_view.mapToScene(
                        self.map_view.viewport().rect()).boundingRect()
                    inner = vp.adjusted(60.0, 60.0, -60.0, -60.0)
                    if not inner.contains(px, py):
                        self.map_view.centerOn(px, py)
                except Exception:
                    pass
        if bb is not None:
            self.lbl_map_info.setText(
                L('pf_map_info_live').format(int(bb[2] - bb[0]), int(bb[3] - bb[1]), self._frames) + self._rate_txt())


    def _pfz_path_from_node(self):
        try:
            params = dict(getattr(self._node_item, _afd('pCgoeDgu'), None) or {})
            return str(params.get(_afd('Mebh8eLy2pPwbYRcos9t6csg'), "") or "").strip()
        except Exception:
            return ""

    def _play_folder(self) -> str:
        
        d = ""
        try:
            d = self._card_dir()
        except Exception:
            d = ""
        if d and os.path.isdir(d):
            return d


        try:
            from PySide6.QtCore import QStandardPaths
            docs = QStandardPaths.writableLocation(
                QStandardPaths.DocumentsLocation)
            p = os.path.join(str(docs or ""), _afd('lQ+ynv+4tYaABJoP/d0mselCe5I='))
            while p and len(p) > 4:
                if os.path.isdir(p):
                    return p
                p = os.path.dirname(p)
        except Exception:
            pass
        return ""

    def _load_play_pfz(self, path: str) -> bool:
        """读取 .pfz 并解出**页面预览要用的数据** (地图 + 路线点 + 标记点)。

        本页只做**静态预览**: 引擎对象在按「开始回放」时才构造 (它需要一次
        实时抓帧才能定起点) —— 只翻到这一页不该有任何副作用。
        """
        rd = core.RecData.load(path)
        if rd is None:
            QMessageBox.warning(self, L('pf_tip'), L('pf_pfz_read_fail') + os.path.basename(path))
            return False
        # 「① 构建捕捉器」页那两样东西也在这个文件里 —— 先把它们收回来。
        # 这一步就是"重开软件双击卡片不用重新框框、重新抠图标"的全部依据。
        try:
            self._restore_pfz_extras(rd)
        except Exception:
            pass
        # 路线由**引擎的 decode** 给出 (精修路线 + 标记点弧长), 页面不再自己
        # 拼一份: 预览画的那条线必须就是回放要走的那条线, 否则现场看到的
        # 标记点位置与实际停车点会对不上。
        route = None
        map_gray = None
        map_gray = _pfz_map_gray(rd)
        try:
            origin = (float(rd.map_origin[0]), float(rd.map_origin[1]))
        except Exception:
            origin = (0.0, 0.0)
        pts = [[float(a), float(b)] for a, b in
               ((rd.refined if len(getattr(rd, "refined", None) or []) >= 2
                 else getattr(rd, "waypoints", None)) or [])]
        # 「③ 地图编辑」存出来的 .pfz 是**地图 + 道路 + 障碍 + 目标点**,
        # 里面本来就没有路线 (路线由执行侧按这些数据算) —— 这类文件照样要能
        # 预览地图和目标点, 不能因为"没有路线"就判成录制数据不完整。
        _imported = str(getattr(rd, "src_kind", "") or "") == "imported"
        if map_gray is None or (len(pts) < 2 and not _imported):
            QMessageBox.warning(self, L('pf_tip'), L('pf_pfz_incomplete'))
            return False
        self._play_rd = rd
        self._play_map_gray = map_gray
        self._play_map_origin = (float(origin[0]), float(origin[1]))
        self._play_points = pts
        self._play_total = _pfz_poly_len(pts)
        self._play_marks = [dict(m) for m in (getattr(rd, "marks", None) or [])
                            if isinstance(m, dict)]
        self._play_pfz_path = path

        icon_ok = False
        try:
            icon_ok = os.path.isfile(path + _afd('+iA5djtzT0AC'))
        except Exception:
            icon_ok = False
        n_turn = sum(1 for m in self._play_marks
                     if bool(m.get("turn")) or ("dpsi" in m))
        if self.lbl_play_route is not None:
            self.lbl_play_route.setText(
                L('pf_route_prefix') + os.path.basename(path)
                + L('pf_route_len_paren').format(len(pts), self._play_total)
                + (L('pf_icon_ready_suffix') if icon_ok else "")
                + (L('pf_play_marks_fmt').format(len(self._play_marks), n_turn) if self._play_marks else ""))
            # 日志里也留一条: "这次跑的是哪个文件"是复盘的第一句话。
            self._play_log(str(self.lbl_play_route.text() or ""))

        try:
            node = self._node_item
            if node is not None and self._pfz_path_from_node() != path:
                if not isinstance(getattr(node, _afd('pCgoeDgu'), None), dict):
                    node.params = {}
                node.params[_afd('Mebh8eLy2pPwbYRcos9t6csg')] = path
                node.update()
        except Exception:
            pass
        self._render_play_map()
        try:
            self._sync_pf_panel()
        except Exception:
            pass
        return True



    def _on_play_pick_route(self):
        """「选择路线…」: 选一个 .pfz 载入 (纯 UI)。"""
        start = self._play_folder()
        if not start:
            start = (os.path.dirname(self._play_pfz_path)
                     if getattr(self, _afd('izk2eCwCT0gf13yLPhA='), "") else "")
        path, _f = QFileDialog.getOpenFileName(
            self, L('pf_pick_route_title'), start, L('pf_pfz_filter'))
        if not path:
            return
        self._load_play_pfz(path)

    def _on_play_open_folder(self):
        """「打开文件夹」: 在资源管理器里打开路线所在目录。"""
        d = self._play_folder()
        if not d and getattr(self, _afd('izk2eCwCT0gf13yLPhA='), ""):
            d = os.path.dirname(self._play_pfz_path)
        if not d:
            QMessageBox.information(
                self, L('pf_tip'), L('pf_no_route_folder'))
            return
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            pass
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))


    def _fps_choices(self):

        return [5, 10, 15]

    def _fps_default(self) -> int:
        return 10

    def _render_play_map(self):
        """大地图 + 路线折线 + 标记点 -> 预览视图 (纯 Qt 绘制, 无引擎)。

        标记点用**投影**钉在当前这条折线上画 (而不是直接用录制坐标):
        路线可能是录制时算好的精修折线, 与原始轨迹差几像素, 直接画会错开
        —— 现场看到的「标记点不在路线上」就是这么来的。

        **但只画投影会把误差藏起来**: 现场量到精修路线在检测点附近与录制
        轨迹横向差 4~10px (这张小地图上就是「两三步」), 而回放的停车目标点用
        的是**录制坐标** —— 只画投影的话, 用户看到的标记永远在线上, 却总
        觉得「角色没走到我打点的位置」。所以这里把**录制坐标也画出来** (橙色
        空心圈 + 连线 + 距离标注), 并把最大偏差写进下面的信息栏, 让这个误差
        肉眼可见、可核对; 一份诊断包也能直接读出它。
        """
        pts = [list(p) for p in (self._play_points or [])]
        # 「③ 地图编辑」存出来的 .pfz 里**没有路线** (只有地图 + 目标点),
        # 这类文件照样要把地图和目标点画出来。
        has_route = len(pts) >= 2
        if self._play_map_gray is None:
            return
        try:
            scene = self.play_map_view.scene()
            scene.clear()
            bgr = (core.cv2.cvtColor(self._play_map_gray, core.cv2.COLOR_GRAY2BGR)
                   if core.cv2 is not None else None)
            img = core.bgr_to_qimage(bgr) if bgr is not None else None
            if img is not None and not img.isNull():
                pix = scene.addPixmap(QPixmap.fromImage(img))
                pix.setPos(self._play_map_origin[0], self._play_map_origin[1])
                pix.setZValue(0)
            if has_route:
                path = QPainterPath()
                path.moveTo(pts[0][0], pts[0][1])
                for (wx, wy) in pts[1:]:
                    path.lineTo(wx, wy)
                item = QGraphicsPathItem()
                pen = QPen(QColor(255, 120, 40), 3)
                pen.setCosmetic(True)
                item.setPen(pen)
                item.setZValue(1)
                item.setPath(path)
                scene.addItem(item)

                for (sx, sy), col in ((pts[0], QColor(60, 210, 90)),
                                      (pts[-1], QColor(230, 60, 60))):
                    dot = QGraphicsEllipseItem(sx - 7.0, sy - 7.0, 14.0, 14.0)
                    dp = QPen(QColor(255, 255, 255), 2)
                    dp.setCosmetic(True)
                    dot.setPen(dp)
                    dot.setBrush(col)
                    dot.setZValue(2)
                    scene.addItem(dot)


            # 用户标记点: 每个标记一个点 —— 蓝点=纯分段点, 黄点=带转向
            # (旁边标出录制到的转向幅度)。画出来是为了能**肉眼核对**打点
            # 是否落在该转的地方、幅度对不对; 标记错了后面整套回放都错。
            _src_marks = list(self._play_marks or [])
            if not _src_marks:
                _src_marks = [m for m in
                              (getattr(self._play_rd, "marks", None) or [])
                              if isinstance(m, dict)]
            _marks = []
            for _m in _src_marks:
                if has_route:
                    # 有路线时按投影画 (标记必须钉在回放真正要走的那条线上)
                    try:
                        _p = _pfz_project(pts, float(_m.get("x", 0.0)),
                                          float(_m.get("y", 0.0)))
                    except Exception:
                        _p = None
                else:
                    # 没有路线 (③ 存出来的地图数据): 目标点就是图上的绝对坐标
                    _p = (float(_m.get("x", 0.0)), float(_m.get("y", 0.0)))
                if _p:
                    _marks.append((_m, float(_p[0]), float(_p[1])))
            _max_dev = 0.0
            # 录制坐标与路线投影的偏差**只统计、不画**: 地图上每个检测点
            # 旁边再套一个圈会把画面搞得很乱 (用户实测反馈「不需要」)。
            # 偏差只在下面信息栏用一行文字给出, 需要时再核对。
            for _m, _mx, _my in _marks:
                try:
                    _rx = float(_m.get("x", 0.0))
                    _ry = float(_m.get("y", 0.0))
                except Exception:
                    continue
                if abs(_rx) + abs(_ry) < 1e-9:
                    continue
                _max_dev = max(_max_dev, math.hypot(_rx - _mx, _ry - _my))
            for _m, _mx, _my in _marks:
                _turn = bool(_m.get("turn")) or ("dpsi" in _m)
                _rad = 7.0 if _turn else 5.0
                _dot = QGraphicsEllipseItem(_mx - _rad, _my - _rad,
                                            _rad * 2.0, _rad * 2.0)
                _dp = QPen(QColor(255, 255, 255), 2)
                _dp.setCosmetic(True)
                _dot.setPen(_dp)
                _dot.setBrush(QColor(255, 200, 0) if _turn
                              else QColor(80, 170, 255))
                _dot.setZValue(3)
                scene.addItem(_dot)
                if _turn:
                    try:
                        _lab = QGraphicsSimpleTextItem(_pfz_mark_label(_m))
                        _lab.setBrush(QColor(255, 220, 60))
                        _f = QFont()
                        _f.setPointSizeF(9.0)
                        _lab.setFont(_f)
                        _lab.setPos(_mx + 8.0, _my - 18.0)
                        _lab.setZValue(4)
                        scene.addItem(_lab)
                    except Exception:
                        pass
            rect = QRectF(self._play_map_origin[0], self._play_map_origin[1],
                          self._play_rd.map_w, self._play_rd.map_h)
            self.play_map_view.fitInView(rect.adjusted(-10, -10, 10, 10),
                                         Qt.KeepAspectRatio)
            n_turn = sum(1 for _m, _, _ in _marks
                         if bool(_m.get("turn")) or ("dpsi" in _m))
            _mw = int(getattr(self._play_rd, "map_w", 0) or 0)
            _mh = int(getattr(self._play_rd, "map_h", 0) or 0)
            _tot = _pfz_poly_len(pts)
            _n_mk = sum(1 for m in _src_marks
                        if bool(m.get("turn")) or ("dpsi" in m))
            _txt = (L('pf_map_size_fmt').format(_mw, _mh)
                    + (L('pf_route_len_fmt').format(len(pts), _tot) if has_route
                       else L('pf_no_route_in_pfz'))
                    + (L('pf_marks_fmt').format(len(_marks), _n_mk)
                       if _marks else ""))
            if _max_dev > 1.0:
                _txt += (L('pf_mark_max_dev_legend')
                         % _max_dev)
            self._play_map_info_text = _txt
            self.lbl_play_map_info.setText(_txt)
        except Exception:
            pass

    # ────────────────── 回放 (④ 页的「开始」/「停止」) ──────────────────
    def _play_frame(self):
        """抓一帧**实时小地图**给回放引擎 (与录制页同一路抓帧接口)。

        形状也按「捕捉范围」裁: 引擎拿到的必须是和录制时同一块画面, 否则
        圆形小地图会把圆外的游戏背景一起匹配进去, 定位分数被整体压低。
        """
        try:
            r = self._current_capture_rect()
            if r is None or r.isEmpty():
                return None
            img = _x4287(self._grab_frame(r), self._cap_shape())
            if img is None or img.isNull():
                return None
            bgr = core.qimage_to_bgr(img)
            if bgr is None:
                return None
            # 形状**以 .pfz 里记的为准**: 地图是按录制时的形状拼出来的, 用户
            # 顺手把下拉框切一下就会和地图对不上 (而界面上看不出来)。
            try:
                _shape = core.capture_shape_of(
                    getattr(self, "_play_rd", None), self._cap_shape())
            except Exception:
                _shape = self._cap_shape()
            return core.frame_for_match(bgr, _shape)
        except Exception:
            return None

    def _play_sink_spec(self) -> dict:
        """注入通道: 键位来自「④ 页」, 输入模式/注入方式来自本页的下拉框。"""
        try:
            keymap = {"fwd": self._path_keys_dict().get("前", "W"),
                      "back": self._path_keys_dict().get("后", "S"),
                      "left": self._path_keys_dict().get("左", "A"),
                      "right": self._path_keys_dict().get("右", "D"),
                      "sprint": self._path_keys_dict().get("加速", "SHIFT")}
        except Exception:
            keymap = {"fwd": "W", "back": "S", "left": "A", "right": "D",
                      "sprint": "SHIFT"}
        try:
            inject = str(self.combo_play_inject.currentData() or "普通键鼠")
        except Exception:
            inject = "普通键鼠"
        # 「转向按键」现在是 ④ 寻路设定页的一项 (它属于转向控制)
        pan = "none"
        try:
            if getattr(self, "pf_panel", None) is not None:
                pan = str(self.pf_panel.settings().get("pan_mode") or "none")
        except Exception:
            pan = "none"
        input_mode = "前台模式"
        hwnd = 0
        try:
            params = dict(getattr(self._node_item, 'params', None) or {})
            input_mode = str(params.get('输入模式') or "前台模式")
        except Exception:
            pass
        try:
            hwnd = int(self._resolve_target_hwnd() or 0)
        except Exception:
            hwnd = 0
        # 2D 引导还要知道"游戏客户区长什么样": 引擎用尺寸做落点钳制 (HUD 那一圈
        # 不能点), 注入层用左上角把客户区坐标换成屏幕绝对坐标。
        try:
            from mainapp.zujian.pathfinder_playback_panel import client_view_rect
            view_rect = client_view_rect(hwnd)
        except Exception:
            view_rect = (0, 0, 0, 0)
        return {"keymap": keymap, "input_mode": input_mode,
                "inject_mode": inject, "hwnd": hwnd, "pan_mode": pan,
                "view_rect": view_rect}

    def _restore_pfz_extras(self, rd):
        """从 .pfz 里恢复捕捉器配置与角色图标模板 (卡片里没有时才补)。"""
        restored = []
        # ---- 捕捉器 ----
        try:
            cfg = dict(getattr(rd, "capture", None) or {})
            if cfg and self._region_rect is None and self._cap_offset is None:
                self._load_capture_config(cfg)
                restored.append(L('pf_restored_capture'))
        except Exception:
            pass
        # ---- 四朝向抠图 (老 .pfz 没有这一项, 读不到就什么都不做) ----
        try:
            _q = getattr(rd, "icon_quads", None)
            if _q:
                self._rec_icon_quads = {int(round(float(d))) % 360: bytes(p)
                                        for d, p in _q}
                self._refresh_icon_quads_label()
        except Exception:
            pass
        try:
            if len(self._rec_icon_quads or {}) < 2:
                # .pfz 里没有就按旁边的兄弟文件/卡片参数找一遍 (与主模板同一条纪律)
                self._load_icon_quads_from(getattr(self, "_play_pfz_path", "") or "")
        except Exception:
            pass
        # ---- 角色图标 ----
        try:
            png = getattr(rd, "icon_png", None)
            if png and not self._rec_icon_png:
                self._rec_icon_png = bytes(png)
                # 顺手写回卡片参数: 老卡片没存过图标时, 以后不再依赖 .pfz
                try:
                    self._store_icon_template_param()
                except Exception:
                    pass
                try:
                    self._refresh_icon_label()
                except Exception:
                    pass
                restored.append(L('pf_restored_icon'))
        except Exception:
            pass
        if restored:
            try:
                self.lbl_hint_top.setText(L('pf_pfz_restored') % ("、".join(restored),))
            except Exception:
                pass
        return restored

    def _stamp_pfz_extras(self, path: str) -> bool:
        """把当前的捕捉器配置与角色图标**写进 .pfz**。

        为什么必须存进这个文件而不是只留在卡片参数里: 卡片参数是「这张卡片」的,
        而 .pfz 是「这张地图」的 —— 用户的动线里, 地图会被换、卡片会被重建,
        但「当时是怎么框的、图标长什么样」只有跟着地图走才不会丢。少了它, 每次
        重开软件都要重新框一次、重新抠一次, 而这两步最容易和前一次不一致
        (框差几像素, 定位与朝向就整体偏一个固定矢量)。
        """
        try:
            if not path or not os.path.isfile(path):
                return False
            rd = core.RecData.load(path)
            if rd is None:
                return False
            try:
                rd.capture = dict(self._capture_config_dict() or {})
                rd.capture["icon360_dir"] = self._icon360_dir()
            except Exception:
                rd.capture = {}
            if self._rec_icon_png:
                rd.icon_png = bytes(self._rec_icon_png)
            return bool(rd.save(path))
        except Exception:
            return False

    def _capture_rect_from_params(self):
        """卡片参数里存的捕捉矩形 (没有就 None)。老卡片没有这一段 -> None。"""
        try:
            params = dict(getattr(self._node_item, 'params', None) or {})
            cfg = params.get('寻路录制配置')
            if not isinstance(cfg, dict):
                return None
            rc = cfg.get('rect')
            if not isinstance(rc, dict):
                return None
            w = int(rc.get('w', 0) or 0)
            h = int(rc.get('h', 0) or 0)
            if w < 16 or h < 16:
                return None
            return QRect(int(rc.get('x', 0) or 0), int(rc.get('y', 0) or 0), w, h)
        except Exception:
            return None

    def _persist_capture_config(self):
        """把当前捕捉范围 + 导航盘写进卡片参数。"""
        node = self._node_item
        if node is None:
            return
        # **导航盘要独立于捕捉器落盘**: 它可能先于捕捉器摆好 (或者用户只想用
        # 2D 导航盘去看方向)。挂在"捕捉器存在"这个条件下面, 就会安静地丢掉。
        if self._nav_disc is not None:
            try:
                if not isinstance(getattr(node, 'params', None), dict):
                    node.params = {}
                old0 = node.params.get('寻路录制配置')
                cfg0 = dict(old0) if isinstance(old0, dict) else {}
                d = self._nav_disc
                cfg0['nav_disc'] = {
                    "offset": [int(v) for v in d.offset()],
                    "inner_ratio": round(float(d.inner_ratio()), 4),
                    "rot_deg": round(float(d.rot_deg()), 2)}
                node.params['寻路录制配置'] = cfg0
            except Exception:
                pass
        if self._region_rect is None:
            try:
                node.update()
            except Exception:
                pass
            return
        try:
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            old = node.params.get('寻路录制配置')
            cfg = dict(old) if isinstance(old, dict) else {}
            cfg["capture_shape"] = self._cap_shape()
            cfg["mini_transparent"] = self._mini_transparent()
            r = self._region_rect
            cfg['rect'] = {'x': int(r.x()), 'y': int(r.y()),
                           'w': int(r.width()), 'h': int(r.height())}
            if self._cap_offset is not None:
                cfg['offset'] = [int(v) for v in self._cap_offset]
            node.params['寻路录制配置'] = cfg
            node.update()
        except Exception:
            pass

    def _foreground_target(self):
        """把绑定的游戏窗口抬到最前 (用户要求: 开始回放时自动前置)。"""
        try:
            hwnd = int(self._resolve_target_hwnd() or 0)
        except Exception:
            hwnd = 0
        if hwnd <= 0:
            return
        try:
            _bring_window_to_front(hwnd)
            self._play_foregrounded = hwnd
        except Exception:
            pass

    def _restore_foreground(self):
        """回放结束把焦点还给软件自己 (否则用户以为软件卡死了)。"""
        try:
            from PySide6.QtWidgets import QApplication
            self.activateWindow()
            self.raise_()
            QApplication.processEvents()
        except Exception:
            pass

    def _dump_start_frames(self, frames):
        """把起步用的那几帧存进本卡片的数据目录 (「起步帧1.png」…), 每次覆盖。

        为什么值得每次存: 「起点为什么在那儿」光看地图分不出来 —— 是画面被挡住了,
        还是在「切窗口」的过渡里抓到了别的画面, 只有把**当时那一帧**留下来才能一眼
        看出来。文件很小 (就捕捉框那么大), 覆盖写, 不会越堆越多; 卡片目录就是本页
        「打开文件夹」按钮打开的那个地方, 找得到。
        """
        try:
            d = self._card_dir()
            if not d or not frames:
                return
            os.makedirs(d, exist_ok=True)
            from mainapp.zujian import pathfinder_core as _core
            for i, fr in enumerate(list(frames)[:4], 1):
                try:
                    img = fr if hasattr(fr, "isNull") else _core.bgr_to_qimage(fr)
                    if img is None or img.isNull():
                        continue
                    img.save(os.path.join(d, "起步帧%d.png" % i))
                except Exception:
                    continue
        except Exception:
            pass

    def _on_play_start(self):
        """「开始回放」的**看得见的**入口。

        ══ 为什么要多这一层 ═════════════════════════════════════════════════
        现场: "点了开始回放, 什么反应都没有"。而这条路上有两处**完全静默**的出口:

          * 上一次回放还挂在 running 上 (卡住 / 没停干净) -> 直接 return, 一声不响;
          * 处理过程里抛了异常 -> PySide6 6.5 起在槽函数里遇到未捕获异常会**直接
            把进程带走**, 日志里一个字都不留 —— 现场看到的就是"点了没反应/窗口
            没了", 完全无从下手。

        所以这里: 先记一行"收到点击"(证明这一下真的进来了), 再把异常兜住 -> 记日志
        + 弹框带 traceback。**能看见原因, 比"没反应"好一万倍。**
        """
        try:
            self._play_log(L('pf_play_clicked'))
        except Exception:
            pass
        try:
            return self._on_play_start_impl()
        except Exception:
            import traceback as _tb
            _txt = _tb.format_exc()
            try:
                self._play_log(L('pf_play_fail_prefix') % " | ".join(
                    _l.strip() for _l in _txt.strip().splitlines()[-6:]))
            except Exception:
                pass
            try:
                QMessageBox.warning(self, L('pf_tip'),
                                    L('pf_play_start_fail') % _txt)
            except Exception:
                pass
            return None

    def _on_play_start_impl(self):
        if getattr(self, "_play_ctl", None) is not None and self._play_ctl.running:
            # **不许静默返回**: 上一次还挂着 running 时, 用户点"开始"必须得到
            # 反馈 —— 收掉它, 继续这一次 (以前是 return, 现场就是"按钮坏了")。
            try:
                self._play_ctl.stop(quiet=True)
            except Exception:
                pass
            try:
                self._play_log(L('pf_play_stale_stopped'))
            except Exception:
                pass
        if getattr(self, "_play_rd", None) is None:
            QMessageBox.information(self, L('pf_tip'), L('pf_play_need_route'))
            return
        # 上一次的起步信息不许留到这一次 (地图下面那一行会被 _render_play_map 重写,
        # 这里先清掉, 免得两次的数据混在一起)。
        self._play_start_note = ""
        self._play_log_seen = {}
        r = self._current_capture_rect()
        if r is None or r.isEmpty():
            # 捕捉器是运行时状态, 卡片里可能存着上一次的矩形 (老卡片没有) ——
            # 有就直接用, 免得"文件都在、就是不让开始"。
            r = self._capture_rect_from_params()
            if r is not None and not r.isEmpty():
                self._region_rect = QRect(r)
        if r is None or r.isEmpty():
            QMessageBox.information(self, L('pf_tip'), L('pf_need_capturer'))
            self.tabs.setCurrentIndex(0)
            return
        try:
            from mainapp.zujian import pathfinder_playback as pb
            from mainapp.zujian.pathfinder_playback_panel import (
                PlaybackController, PlaybackOverlay)
        except Exception as exc:
            QMessageBox.warning(self, L('pf_tip'), L('pf_play_engine_fail') % (exc,))
            return
        # 把捕捉范围落盘: 它以前只在 ② 页保存时写, 用户没走那一步就永远补不上,
        # 下次打开编辑器还得重新框一次。
        try:
            self._persist_capture_config()
        except Exception:
            pass
        # 设定 = 卡片里的「寻路设定」+ ④ 页的键位 (键位是引擎按什么键走路的依据)
        try:
            params = dict(getattr(self._node_item, 'params', None) or {})
        except Exception:
            params = {}
        try:
            if getattr(self, "pf_panel", None) is not None:
                # ══ **合并, 不是覆盖** ═══════════════════════════════════════
                # 原来是 params["寻路设定"] = panel.settings() —— **整份替换**。
                # 面板里没有的键 (最典型的就是 ① 页「2D 导航盘」写进去的
                # nav_outer_px / view_anchor_x/y) 会被**整份丢掉**, 引擎只好退回
                # 默认值。现场就是"盘在屏幕上摆得好好的, 回放时却完全不按它走",
                # 而界面上一切正常。合并之后: 面板管的键以面板为准, 其余原样保留。
                try:
                    params["寻路设定"] = pb.merge_settings(
                        dict(getattr(self._node_item, 'params', None)
                             or {}).get('寻路设定'),
                        self.pf_panel.settings())
                except Exception:
                    params["寻路设定"] = self.pf_panel.settings()
        except Exception:
            pass
        st = pb.settings_from_params(params)
        # 360° 图标库: 回放引擎找图标时走的就是这个目录。它跟着卡片走, 卡片参数
        # 里那份可能过时 (换了卡片目录), 所以以当场算出来的为准。
        try:
            _d360 = self._icon360_dir()
            if _d360:
                st["icon360_dir"] = _d360
        except Exception:
            pass
        # 双保险: 两个页面的复选框任一说"开", 就是开。开始回放时读的是面板里的值,
        # 面板万一还是旧状态, 这一行能把它救回来 (用户为这个已经踩过一次坑)。
        try:
            if getattr(self, "cb_auto_sprint", None) is not None \
                    and self.cb_auto_sprint.isChecked():
                st["sprint_enable"] = True
        except Exception:
            pass
        if self.pf_panel is not None:
            gi = self.pf_panel.goal_index()
            if gi >= 0:
                st["goal_mode"] = "index"
                st["goal_index"] = int(gi)
        # ---- 角色图标模板: 朝向的唯一来源 ----
        # 引擎不碰文件系统, 模板必须由这里挂到 RecData 上。三处按可信度找:
        # .pfz 旁边的 <名字>.icon.png (可替换) -> 卡片参数里的 base64 -> 当前
        # 页面上已抠好的那一份。漏了这一步, 回放会**安静地**退化成开环前进:
        # 路线照样画、角色照样走, 只是永远不会主动校正朝向。
        icon_png = None
        try:
            icon_png = pb.load_icon_png(self._play_pfz_path, params)
        except Exception:
            icon_png = None
        if not icon_png:
            icon_png = self._rec_icon_png or None
        # 四朝向抠图: 与主模板同一条纪律 (引擎不碰文件系统, 这里读好挂上去)。
        # 两张以上时匹配器会按**实测形状**生成 360° 模板 —— 这是"这款游戏图标
        # 随朝向被拉伸变形"那个现场的正解 (见 core.IconNCC 的 anchors)。
        try:
            _quads = pb.load_icon_quads(self._play_pfz_path, params)
            if len(_quads) >= 2:
                self._play_rd.play_icon_quads = [(float(d), bytes(p))
                                                 for d, p in _quads]
                self._rec_icon_quads = {int(round(float(d))) % 360: bytes(p)
                                        for d, p in _quads}
        except Exception:
            pass
        if icon_png:
            try:
                self._play_rd.play_icon_png = bytes(icon_png)
            except Exception:
                pass
        elif "_d360" in dir() and _d360:
            # 没有模板 PNG, 但有 360° 图标库 —— 它本身就够找图标了 (库里那张
            # 模板与 PNG 同源)。这里不去说"没有图标", 否则用户明明生成好了
            # 那 360 张, 界面却告诉他只能开环走。
            self._play_log(L('pf_play_icon360_only'))
        else:
            # 没有图标就只能开环前进 —— 必须说清楚, 而不是让用户以为它在纠偏。
            self._play_log(L('pf_play_no_icon'))

        self._play_overlay = PlaybackOverlay(self.play_map_view)
        self._play_overlay.reset()
        if self._play_map_gray is not None:
            self._play_overlay.set_map(self._play_map_gray, self._play_map_origin)

        self._play_ctl = PlaybackController(grab_fn=self._play_frame, parent=self)
        self._play_ctl.tick.connect(self._on_play_tick)
        self._play_ctl.finished.connect(self._on_play_finished)
        try:
            self._play_ctl.logline.connect(self._on_play_log)
        except Exception:
            pass
        # ---- 起步的几帧: **必须在"把游戏窗口切到最前"之前抓** ----
        # 这一段画面就是「寻路设定」页点「按当前设定预览规划」时的那一段 (同一条
        # 抓帧接口、同一个前台状态), 而预览那条路已经证明能定对起点。反过来,
        # 前置游戏窗口之后那一瞬间抓到的帧往往还在"切窗口"的过渡里 —— 几帧全都
        # 一样地不对, 取最高分也救不回来。现场表现正是"预览的起点对, 回放的起点
        # 偏一百多像素, 而且两次都偏到差不多同一个地方"。
        start_frames = []
        try:
            start_frames = self._play_ctl.grab_start_frames(st)
        except Exception:
            start_frames = []
        # 起步帧**不再落盘**。它当初是为了排查"起点定错了"临时加的一次性手段,
        # 代价是每一次回放都在卡片目录里留下三张 PNG —— 那是调试产物, 不是数据。
        # 起点对不对现在由界面上那行说明 + 遥测回答 (见 _verify_start)。
        # 前置目标窗口: 前台注入要求游戏在前台, 后台模式 (PostMessage) 不需要,
        # 但把它抬到前面也无害 —— 而且用户能立刻看到"它开始动了"。
        if getattr(self, "cb_play_front", None) is not None \
                and self.cb_play_front.isChecked():
            self._foreground_target()
        ok, msg = self._play_ctl.start(self._play_rd, st, self._play_sink_spec(),
                                      frames=start_frames)
        if not ok and start_frames:
            # 那几帧一帧都没定上 (画面被挡 / 抓帧失败): 切到前台之后再抓一次重试。
            # 与"宁可不走, 也不能瞎走"同一条原则 —— 宁可多花半秒, 也不能拿一个
            # 定不住的起点去规划整条路线。
            try:
                ok, msg = self._play_ctl.start(self._play_rd, st,
                                               self._play_sink_spec())
            except Exception as exc:
                ok, msg = False, str(exc)
        if not ok:
            self._play_ctl = None
            QMessageBox.warning(self, L('pf_tip'), L('pf_play_start_fail') % msg)
            return
        self.btn_play_start.setEnabled(False)
        self.btn_play_stop.setEnabled(True)
        self.lbl_play_state.setText(L('pf_play_running'))
        self._play_log(L('pf_play_arming'))
        try:
            _pts = len(self._play_points or [])
            _len = _pfz_poly_len(self._play_points or [])
            self._play_log(L('pf_log_start_fmt') % (
                os.path.basename(str(self._play_pfz_path or "")), _pts, _len))
        except Exception:
            pass

    def _refresh_start_note(self):
        """把起步信息拼到地图下方那一行 —— 它会一直留在界面上, 可以截图核对。"""
        try:
            base = str(getattr(self, "_play_map_info_text", "") or "")
            if not base:
                base = str(self.lbl_play_map_info.text() or "")
            note = str(getattr(self, "_play_start_note", "") or "")
            self.lbl_play_map_info.setText((base + "\n" + note).strip() if note else base)
        except Exception:
            pass

    def _on_play_stop(self):
        ctl = getattr(self, "_play_ctl", None)
        if ctl is None:
            return
        ctl.stop()

    def _release_play_keys(self):
        """再补一次「全抬」 (收车后由定时器调用; 幂等, 不会重复按下任何键)。"""
        ctl = getattr(self, "_play_ctl", None)
        if ctl is None:
            return
        try:
            ctl.release_keys()
        except Exception:
            pass

    # ── 回放日志 ──────────────────────────────────────────────────────
    def _play_log(self, text: str) -> None:
        """往「回放日志」里追加一段 (首行带时间戳, 续行对齐)。

        回放页原来把实时信息铺成**一大块每 0.15 秒重写一次的文字** (位置/朝向/
        速度/定位分/航向误差...): 既占掉整个左栏上半屏, 又因为一直在变而根本
        读不了 —— 用户的原话是「现在回放信息是这个区域, 很丑」。换成日志之后,
        同样的信息按**事件**落行: 起步定在哪儿、什么时候丢了图标、脱困几次、
        最后为什么收车。每件事都留得下来, 跑完还能往上翻着对。
        """
        try:
            view = getattr(self, "play_log", None)
            if view is None:
                return
            msg = str(text or "").replace("\r", "").strip()
            if not msg:
                return
            stamp = time.strftime("%H:%M:%S")
            pad = " " * len(stamp + "  ")      # 续行对齐到首行正文
            first = True
            for raw in msg.split("\n"):
                line = raw.strip()
                if not line:
                    continue
                view.appendPlainText((stamp + "  " + line) if first
                                     else (pad + line))
                first = False
            sb = view.verticalScrollBar()
            sb.setValue(sb.maximum())
        except Exception:
            pass

    def _clear_play_log(self):
        """清空日志 (只清窗口, 不影响回放本身)。"""
        try:
            self.play_log.setPlainText(L('pf_wait_play'))
        except Exception:
            pass

    def _on_play_log(self, msg: str):
        """引擎/注入层的消息**全部落进日志**。

        「认不出键名 'SHIFT'」这类消息以前只躺在内存里 —— 用户看到的现象是
        「勾了加速但不会加速跑」, 完全联想不到是键名解析。现在它就在眼前。
        """
        self._play_log(str(msg))
        try:
            self._play_warnings = (getattr(self, "_play_warnings", []) 
                                   + [str(msg)])[-20:]
        except Exception:
            pass
        # **起步那几帧的结果要留在地图上**, 不能只闪一下: 起点错了以后界面上只有
        # "路线不对"这一个现象, 而"起点是怎么定出来的"是唯一能定位问题的线索
        # (状态行每 0.15s 被遥测覆盖一次, 根本来不及看)。
        try:
            _m = str(msg)
            if ("起步定位" in _m) or ("起点 (" in _m):
                _old = str(getattr(self, "_play_start_note", "") or "")
                self._play_start_note = (_old + " " + _m).strip() if _old else _m
                self._refresh_start_note()
        except Exception:
            pass

    # 日志里的「进度」只在跨过一整档时落一行。每拍都写会把真正有用的事件冲走,
    # 而进度本身不是"事件", 它只是"现在走到哪儿了"。
    _LOG_PROGRESS_STEP = 0.10

    def _log_play_events(self, tel: dict) -> None:
        """一帧遥测 -> **只记变化**的日志行。

        遥测 0.15 秒一拍, 原样写进去就是刷屏。所以只在四种时刻落行:
        状态/来源发生了变化、某个计数第一次增长、跨过一整档进度、以及收车。
        这样留下来的每一行都是一件可以复盘的事, 而不是一串会被下一拍覆盖的数字。
        """
        seen = getattr(self, "_play_log_seen", None)
        if not isinstance(seen, dict):
            seen = self._play_log_seen = {}

        # ---- 进度: 每跨 10% 记一行 (剩余弧长 + 到终点直线距离一起给) ----
        try:
            prog = float(tel.get("progress", 0.0) or 0.0)
        except Exception:
            prog = 0.0
        step = int(prog / self._LOG_PROGRESS_STEP)
        if step > int(seen.get("prog_step", -1)):
            seen["prog_step"] = step
            if step > 0:
                _line = L('pf_play_progress_fmt') % (
                    prog * 100.0, float(tel.get("remain", 0.0) or 0.0))
                _dg = tel.get("dg")
                if _dg is not None:
                    _line += L('pf_play_togoal_fmt') % (float(_dg),)
                # ── **位置从哪来** 必须一起写 ────────────────────────────────
                # 现场那个病 (角色标记出现在地图上另一个地方, 分数却很高) 完全
                # 查不出来, 因为界面上只有"位置"和"分数"两个数, 而它们都正常。
                # 真正错的是**位置来源**: 匹配给的是帧心 (准的), 角色位置 =
                # 帧心 + "图标相对框心的偏移" —— 偏移抓错或过期时, 位置就跑到
                # 别处了。下面三个数一眼分清是哪种:
                #   src=center   -> 一直没抓到图标, 位置退回框心 (偏差=整个偏移)
                #   src=icon_hold-> 沿用上拍偏移, miss 大说明那个偏移早该作废
                #   off_delta 大  -> 那个偏移本身不可信 (抓到的不是角色图标)
                try:
                    _src = str(tel.get("pos_src") or "?")
                    _miss = int(tel.get("icon_miss", 0) or 0)
                    _od = float(tel.get("pos_off_delta", 0.0) or 0.0)
                    _off = tel.get("pos_off") or (0.0, 0.0)
                    _line += L('pf_play_src_fmt') % (
                        _src, float(_off[0]), float(_off[1]), _miss, _od)
                except Exception:
                    pass
                self._play_log(_line)

        # ---- 脱困 ----
        _st = tel.get("stuck", {}) or {}
        _rec = int(_st.get("recoveries", 0) or 0)
        if _rec > int(seen.get("rec", 0)):
            seen["rec"] = _rec
            self._play_log(L('pf_play_recovery_fmt') % (_rec, _st.get("reason", "")))

        # ---- 加速开/关 (只在切换时记, 不是每拍) ----
        _sp = tel.get("sprint", {}) or {}
        _ss = str(_sp.get("state") or "off")
        if _ss != str(seen.get("sprint", "")):
            seen["sprint"] = _ss
            if _ss != "off":
                self._play_log(L('pf_play_sprint_fmt') % (
                    L('pf_sprint_on') if _ss == "burst" else L('pf_sprint_off'),
                    _sp.get("boost", 0.0) or 0.0))
        # 速度闭环重开加速: 这是"为什么又加了一次"的唯一解释, 必须留一行 ——
        # 现场最常见的抱怨就是"加速一会儿就停了, 之后再也不加速"。
        _retap = int(_sp.get("retaps", 0) or 0)
        if _retap > int(seen.get("retap", 0)):
            seen["retap"] = _retap
            self._play_log(L('pf_log_sprint_retap') % (_retap,))

        # ---- 位置到底是怎么来的: 三档分开说 (实测 / 沿用上一拍 / 退回框心) ----
        # 退回框心时整条路线会平移一个固定矢量, 而地图上完全看不出来 ——
        # 只有写出来用户才知道该去重新抠角色图标。
        _src = str(tel.get("pos_src") or "")
        if _src and _src != str(seen.get("pos_src", "")):
            seen["pos_src"] = _src
            if _src == "icon_hold":
                self._play_log(L('pf_play_icon_hold_warn'))
            elif _src != "icon":
                self._play_log(L('pf_play_pos_center_warn'))
            else:
                _off = tel.get("pos_off") or (0.0, 0.0)
                if abs(float(_off[0])) + abs(float(_off[1])) > 1.0:
                    self._play_log(L('pf_play_pos_off_fmt')
                                   % (float(_off[0]), float(_off[1])))

        # ---- 角色图标: 丢了 / 回来了 ----
        _icon_ok = bool((tel.get("icon", {}) or {}).get("found", False))
        if _icon_ok != bool(seen.get("icon_ok", True)):
            seen["icon_ok"] = _icon_ok
            self._play_log(L('pf_log_icon_back') if _icon_ok
                           else L('pf_play_icon_lost'))

        # ---- 盲走: **"它为什么还在走"必须写出来** —— 否则用户看到定位读数丢了、
        #      角色却继续前进, 只会以为程序失控。 ----
        _coast = bool(tel.get("coasting"))
        if _coast != bool(seen.get("coast", False)):
            seen["coast"] = _coast
            self._play_log(
                (L('pf_play_coast_fmt') % (str(tel.get("lost_reason") or ""),))
                if _coast else L('pf_log_coast_back'))

        # ---- 跟丢太久 -> **停住不动**: 这是"角色为什么不动了"的唯一解释 ----
        # 现场原话: "2D 回放走着走着就停了"。引擎那时已经停手在等定位回来
        # (盲走额度用完就松手, 见引擎的 _coast_step), 但界面上只有几行事件,
        # 用户看到的是"它自己停了"。这一行必须与引擎那条说明成对出现。
        _park = bool(tel.get("lost_parked"))
        if _park != bool(seen.get("park", False)):
            seen["park"] = _park
            if _park:
                self._play_log(L('pf_play_parked_warn')
                               % (str(tel.get("lost_reason") or "?"),))

        # ---- 起步纠错 (实测与起步差得多 -> 按实测重规划) ----
        # 这是"路线为什么突然换了一条"的唯一解释, 必须留下来。
        if tel.get("start_fixed") and not seen.get("start_fixed"):
            seen["start_fixed"] = True
            _shift = float(tel.get("start_shift") or 0.0)
            self._play_log(L('pf_log_start_fix_fmt') % (_shift,))
            try:
                self._play_start_note = ((getattr(self, "_play_start_note", "") or "")
                                         + " " + (L('pf_log_start_fix_map_fmt')
                                                  % (_shift,)))
                self._refresh_start_note()
            except Exception:
                pass

        # ---- 到达 ----
        if tel.get("reached") and not seen.get("reached"):
            seen["reached"] = True
            self._play_log(L('pf_play_reached'))

    def _on_play_tick(self, tel: dict):
        try:
            if getattr(self, "_play_overlay", None) is not None:
                self._play_overlay.update(tel)
        except Exception:
            pass
        try:
            self._log_play_events(tel)
        except Exception:
            pass

    def _on_play_finished(self, reason: str):
        self._restore_foreground()
        self.btn_play_start.setEnabled(True)
        self.btn_play_stop.setEnabled(False)
        self.lbl_play_state.setText(L('pf_play_stopped'))
        self._play_log(L('pf_play_done_fmt') % (reason,))
        # 收车后再补两次"全抬"。有的通道 (驱动 / 后台消息) 会把紧跟最后一下按下的
        # 那条抬起吞掉, 而游戏那边看到的就是"键一直按着" —— 现象正是"回放结束了
        # 角色还在往前跑"。补两次几乎不要钱, 却能把这条最难看的路堵死。
        for _delay in (400, 1500):
            try:
                QTimer.singleShot(_delay, self._release_play_keys)
            except Exception:
                pass
        try:
            self._refresh_start_note()
        except Exception:
            pass
        # 停回静态预览 (路线 + 目标点), 否则地图上留着最后一帧的叠加层。
        try:
            self._render_play_map()
        except Exception:
            pass

    def _on_record_save(self):
        """保存拼接出来的大地图 (PNG)。

        本页**只产出地图**: 标记点/轨迹那一整套已经删除, 这里不再写 .pfz ——
        路线到「③ 地图编辑」页对着这张图规划 (一条路线可以用 A* 反复调,
        比「边录边打点」可控得多, 也是用户明确要的流程)。
        """
        if self._stitcher is None:
            return
        try:
            img, ox, oy = self._stitcher.render_with_origin()
        except TypeError:
            img, ox, oy = self._stitcher.render_with_origin()
        if img is None or img.isNull():
            QMessageBox.warning(self, L('pf_tip'), L('pf_map_empty'))
            return
        name, ok = QInputDialog.getText(self, L('pf_save_map_title'), L('pf_save_map_label'),
                                        text=_xdb2e())
        if not ok or not str(name or "").strip():
            return
        safe = _x9481(str(name).strip())
        base_dir = self._card_dir()
        if not base_dir:
            QMessageBox.warning(self, L('pf_tip'), L('pf_no_storage_dir'))
            return
        try:
            os.makedirs(base_dir, exist_ok=True)
        except Exception:
            pass

        from mainapp.zujian import point_consume as _pc
        _pts_ok, _pts_data = _pc.consume(self, _pc.FEATURE_RECORD)
        if not _pts_ok:
            return
        self._record_points = dict(_pts_data or {})

        png_path = os.path.join(base_dir, safe + '.png')
        if not img.save(png_path, 'PNG'):
            QMessageBox.warning(self, L('pf_tip'), L('pf_map_save_fail'))
            self._report_record_points(False)
            return
        self._write_node_params(safe, png_path)
        self.lbl_rec_status.setText(
            L('pf_status_saved_map') % os.path.basename(png_path))
        self.btn_rec_save.setEnabled(False)
        self._notify_saved(png_path, img.width(), img.height())
        self._report_record_points(True)

    def _report_record_points(self, ok: bool):
        
        data = dict(getattr(self, _afd('izs/ejovW3EV52WEPgs='), None) or {})
        if not data:
            return
        self._record_points = {}
        try:
            from mainapp.zujian import point_consume as _pc
            _pc.show_result(self, _pc.FEATURE_RECORD, data, ok=ok)
        except Exception:
            pass

    def _notify_saved(self, png_path, w: int = 0, h: int = 0):
        """存完给一句可执行的下一步: 这张图要在 ③ 地图编辑页导入。"""
        size = f"（{int(w)}x{int(h)}px）" if w and h else ""
        msg = (L('pf_saved_map_prefix') + os.path.basename(png_path) + size
               + L('pf_saved_map_next'))
        try:
            self.lbl_save_note.setText(msg)
            self.lbl_save_note.setToolTip(png_path)
        except Exception:
            pass

    def _card_dir(self):
        node = self._node_item
        try:
            if node is not None:
                from mainapp.zujian.draft_jslz import card_draft_dir_for
                d = card_draft_dir_for(node)
                if d:
                    return d
        except Exception:
            pass
        try:
            mw = self._main_window
            name = ""
            try:
                name = str(getattr(mw, _afd('tSoucCM4YF0G+mWaPg=='), "") or "")
            except Exception:
                name = ""
            if not name:
                name = _afd('PfLC8fv52pnAbLF2rM1D')
            from mainapp.zujian.draft_jslz import draft_dir_for
            d = draft_dir_for(mw, name)
            if d:
                return d
        except Exception:
            pass
        return ""





    # ────────────────── 路线编辑 (自备大地图, 与录制拼接并列) ──────────────────
    def _route_frame_provider(self):
        """给路线编辑器抓一帧**当前小地图** —— 位置匹配要用它在本图里定位。

        直接复用捕捉器页已经框好的区域: 用户在那边框好的就是小地图, 再让他在
        编辑窗口里框一次是重复劳动, 而且两边框得不一样时匹配必然失败。
        抓不到 (还没框选区) 就返回 None, 编辑器会提示改用图片。
        """
        try:
            r = self._current_capture_rect()
            if r is None or r.isEmpty():
                return None
            img = _x4287(self._grab_frame(r), self._cap_shape())
            if img is None or img.isNull():
                return None
            bgr = core.qimage_to_bgr(img)
            if bgr is None:
                return None
            # **圆外那一圈必须真的切掉** (不是压成透明): 透明只活在 QImage 的
            # alpha 里, 转成 BGR 就没了, 圆外的游戏画面会跟着进模板去打分。
            # 见 core.frame_for_match。
            bgr = core.frame_for_match(bgr, self._cap_shape())
            # **角色图标模板一起给出去**: 编辑器要靠它在帧里定位角色, 才能把
            # "匹配到的这一帧"换算成"角色在哪"。用画面中心顶替的话, 整条路线
            # 会整体偏移一个固定矢量 —— 地图上看不出来, 只表现为角色总走在
            # 路线旁边。
            return {"frame": bgr, "icon_png": self._rec_icon_png or None,
                    "icon360_dir": self._icon360_dir() or None,
                    # 四朝向抠图: 供"获取角色位置/预览"这条路也用上同一套形状
                    # (少了它, 面板上那个按钮仍按单模板刚体旋转找图标)。
                    "icon_quads": (sorted((self._rec_icon_quads or {}).items())
                                   or None)}
        except Exception:
            return None
    def _on_map_saved(self, pfz_path: str):
        """③ 页保存成功: 记进卡片参数, 并让 ④ 页立刻载入这张图的数据。"""
        # 先把捕捉器配置与图标打进去, 再让 ④ 页载入 —— 顺序反了的话, 载入时
        # 文件里还没有这两样东西, "恢复"就无从谈起。
        self._stamp_pfz_extras(pfz_path)
        self._write_route_params(pfz_path)
        try:
            self._load_play_pfz(pfz_path)
        except Exception:
            pass

    def _write_route_params(self, pfz_path: str):
        """把「③ 地图编辑」页存出来的路线写进卡片参数。

        ② 页现在只产地图, 路线全部来自这一页 —— 不写进参数的话, ④ 回放页和
        执行侧都不知道这张卡片该走哪条路线。
        """
        node = self._node_item
        if node is None or not pfz_path:
            return
        try:
            if not isinstance(getattr(node, 'params', None), dict):
                node.params = {}
            name = os.path.splitext(os.path.basename(pfz_path))[0]
            node.params['录制类型'] = '3D寻路录制'
            node.params['录制数据名'] = name
            node.params['寻路录制路径'] = str(pfz_path)
            node.update()
        except Exception:
            pass
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass
    def closeEvent(self, ev):
        try:
            if getattr(self, "_play_ctl", None) is not None:
                self._play_ctl.stop(quiet=True)
                # 关窗口也要再抬一次: 走到这里说明这次回放可能正跑着就被关掉了,
                # 而"关掉窗口后角色还在游戏里往前跑"是最难解释的一种现象。
                self._release_play_keys()
                self._play_ctl = None
        except Exception:
            pass
        try:
            if self._recording:
                self._on_record_stop()
            self._capture_timer.stop()
            self._preview_timer.stop()
            self._countdown_timer.stop()

            self._on_clear_capture()
        except Exception:
            pass
        super().closeEvent(ev)


def _x9481(name):
    import re as _re
    s = _re.sub(_afd('jxUGNm93AHJHtDKWFgufJw=='), _afd('iw=='), str(name or "")).strip(_afd('iw=='))
    return s or _afd('Mebh8eLy2pPwbYRc')





def show_pathfinding_recording_editor(view, node_item):
    
    if view is None or node_item is None:
        return None
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    try:
        host = view.window() or view
    except Exception:
        host = view
    dlg = PathfindingRecordingDialog(parent=host, main_window=host)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        dlg.set_node_item(node_item)
    except Exception:
        pass
    try:
        view._pathfinding_recording_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        if host is not None and hasattr(host, _afd('piw9cCYpWlw67mOGJhe1UwLNoHdpew==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
    return dlg
