# -*- coding: utf-8 -*-
"""2D 导航盘 —— 屏幕上那一个「鼠标该在哪活动」的圈 (可视化控件)。

它解决的是什么
==============
2D 寻路里鼠标不是一个"按键", 而是一个**位置**。于是必须先回答三个问题, 而这三
个问题过去只能在「寻路设定」页里填数字 —— 用户填完看不见, 也不知道对不对:

  1. **角色在屏幕上的哪儿** (指针方向是从这里量出去的)      -> 盘心
  2. **指针最远能放到哪** (屏幕边缘/HUD 都不能碰)            -> 外环半径
  3. **内环** = 角色的位置圈 (它的**圆心**就是第 1 条那个位置; 半径只是画法,
     引擎不用它 —— 早先把它当"死区"是个设计错误, 见下面「走过的弯路」)

这个控件就是那三个数字的**可视化版本**: 拖一下、拉一下, 数字自己就写好了。
和「小地图捕捉器」同一套路 (同一套客户区坐标、同一套拖动/缩放/写回), 所以会用
捕捉器就会用它。

坐标一律**游戏客户区坐标** —— 换窗口位置、换分辨率、换台机器都跟着走, 不必重摆。
与 ① 页的捕捉器完全同源, 于是「导航盘画在哪儿」与「捕捉器框在哪儿」是同一个
参照系, 用户不需要在脑子里换算两套坐标。

走过的弯路 (留在这里免得再犯)
==============================
最早我给内环加过一个"死区"语义: 落点离角色比内环近就不指方向。**这是错的**,
而且现场很难查: 落点离角色多远, 是由"前视点在地图上离角色多远"决定的, 那通常
只有几十像素; 于是一个 158 像素的内环会**吞掉每一拍的落点**, 指针每拍都回到
角色身上 = 一动不动。用户在屏幕上看到的是"盘画得好好的, 但回放时鼠标不动"。

"该不该停"是 PathFollower 的收尾 (_brake) 与到达判定的事, 不归用户画的那个圈管。
所以内环现在只剩一个作用: **用圆心标出角色在屏幕上的位置**。

它不做什么
==========
* 它**不记得游戏里角色的位置** —— 盘心是"角色通常出现在画面哪儿"的一个静态
  摆放; 镜头不是硬跟随的游戏, 该填的是平均值。
* 它**不碰注入**。它只产出参数, 谁注入、怎么注入是引擎与注入层的事。
* 外环超出"安全区"时**不必手动缩**: 引擎在落点出界时会**沿射线拉回**(方向不
  变, 只是点近一点), 所以圈画大一点的代价只是"够不到那么远", 不是点错位置。
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from mainapp.quseqi.fangdaqi import _get_client_rect_screen
from mainapp.zujian.lang_table import t as L

# 与捕捉器共用同一套 DPI / 坐标换算, 免得两套实现慢慢走偏。
from mainapp.zujian.pathfinding_capturebox import (
    _dpr_at, _phys_to_qt, _x3330, _x9b82, _x9fad, _xc7ac)

_HANDLE = 12          # 边缘判定宽度 (逻辑像素)
_MIN_SIZE = 80        # 外环最小直径
_CLOSE = 24.0         # 关闭按钮边长

_CYAN = QColor(34, 211, 238)
_AMBER = QColor(251, 191, 36)
_RED = QColor(248, 113, 113)
_INK = QColor(12, 16, 24)


class NavDiscOverlay(QWidget):
    """2D 导航盘 (可拖动 / 可缩放 / 写回参数)。

    两个信号:

      * params_committed(dict) —— 摆好之后算出来的引擎参数, 由调用方写进卡片。
        键就是引擎认识的那几个名字 (view_anchor_x / nav_outer_px ...), 界面这
        一层不发明新协议。
      * edit_finished()        —— 退出编辑态 (调用方据此保存/落盘)。
    """

    params_committed = Signal(dict)
    edit_finished = Signal()

    def __init__(self, hwnd: int = 0, offset=(0, 0, 200, 200),
                 inner_ratio: float = 0.22, rot_deg: float = 0.0,
                 parent=None):
        super().__init__(parent)
        self._hwnd = int(hwnd or 0)
        self._offset = self._norm_offset(offset)
        self._inner_ratio = self._clamp_ratio(inner_ratio)
        self._rot_deg = float(rot_deg or 0.0)
        # 图上方位 -> 屏幕方位的换算函数 (由调用方提供, 见 set_rot_provider)。
        # 它有"拉"的作用: 定时器每 150ms 问一次, 用户改了设定盘上的刻度就跟着走。
        self._rot_provider = None
        self._editing = False
        self._drag_mode = ""
        self._drag_pt = QPoint()
        self._drag_off0 = (0, 0, 0, 0)
        self._drag_size0 = 0
        self._qt_geom = None

        self.setWindowTitle(L('nd_title'))
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                            | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)

        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._sync_geometry)
        self._timer.start()
        self._sync_geometry()

    # ------------------------------------------------------------------
    @staticmethod
    def _clamp_ratio(v) -> float:
        try:
            return max(0.05, min(0.90, float(v)))
        except Exception:
            return 0.35

    @staticmethod
    def _norm_offset(offset) -> Tuple[int, int, int, int]:
        try:
            x, y, w, h = (int(v) for v in offset)
        except Exception:
            return (0, 0, 200, 200)
        s = max(_MIN_SIZE, max(w, h))       # **正方形**: 圆的外接框
        return (x, y, s, s)

    # ------------------------------------------------------------------
    def offset(self) -> Tuple[int, int, int, int]:
        return self._offset

    def inner_ratio(self) -> float:
        return self._inner_ratio

    def rot_deg(self) -> float:
        return self._rot_deg

    def set_offset(self, offset) -> None:
        self._offset = self._norm_offset(offset)
        self._sync_geometry()

    def set_inner_ratio(self, v) -> None:
        self._inner_ratio = self._clamp_ratio(v)
        self.update()

    def set_rot_deg(self, v) -> None:
        """地图的正北在游戏画面上指向哪个方向 (度, 顺时针)。

        没有 set_rot_provider 时用它画整圈方位 (老行为: 整圈刚性转一个角)。
        """
        try:
            self._rot_deg = float(v or 0.0)
        except Exception:
            self._rot_deg = 0.0
        self.update()

    def set_rot_provider(self, fn) -> None:
        """让调用方给出**图上方位 -> 屏幕方位**的换算函数 fn(map_deg) -> 屏幕度。

        为什么必须给: 盘上那四个刻度 (N/E/S/W) 与红箭头是用户的**校准参照物**,
        而引擎是按「寻路设定」里的投影 (view_proj / view_rot_deg / 瓦片尺寸) 把
        地图方向换成屏幕落点的。两者**必须是同一个变换** —— 早先箭头只读一个存
        下来的 rot_deg, 而 set_rot_deg 从来没有调用方 (永远 0), 于是盘上永远画
        "北在上", 引擎却可能按另一个角度走: 用户对着盘点"北", 角色往东走, 而屏幕
        上一切正常。

        为什么要"拉"而不是"推": 用户会一边改设定一边看这个盘, 推一次不够。盘本来
        就有 150ms 的定时器 (_sync_geometry), 顺手问一次最省事。
        """
        self._rot_provider = fn if callable(fn) else None
        self._sync_rot()

    def bearing_of_map(self, map_deg: float) -> float:
        """图上罗盘角 -> **屏幕罗盘角** (度, 顺时针, 0 = 屏幕正上)。

        没有换算函数 (独立构造 / 老卡片) 时退回"整圈刚性转一个角": 屏幕上 =
        图上 + 存下来的 rot_deg。等距 2:1 那种**斜切**只有换算函数才表达得了 ——
        刚性旋转画出来的圈是假的 (图上正北与正东在屏幕上差 53°, 不是 90°)。
        """
        fn = getattr(self, "_rot_provider", None)
        if callable(fn):
            try:
                v = fn(float(map_deg))
                if v is not None:
                    return float(v)
            except Exception:
                pass
        return float(map_deg) + float(self._rot_deg)

    def _sync_rot(self) -> None:
        """定时器每拍问一次换算函数: 变了就重画 (刻度/箭头跟着引擎走)。"""
        fn = getattr(self, "_rot_provider", None)
        if not callable(fn):
            return
        try:
            v = fn(0.0)
        except Exception:
            return
        if v is None:
            return
        try:
            v = float(v)
        except Exception:
            return
        if abs(v - self._rot_deg) > 1e-6:
            self._rot_deg = v
            self.update()

    def client_size(self) -> Optional[Tuple[int, int]]:
        """绑定的游戏窗口客户区尺寸 (拿不到返回 None)。"""
        if self._hwnd <= 0:
            return None
        cr = _get_client_rect_screen(self._hwnd)
        if cr is None or cr.isEmpty():
            return None
        return (int(cr.width()), int(cr.height()))

    def _client_origin(self) -> Tuple[int, int]:
        """游戏客户区左上角的**屏幕物理坐标** (拿不到就退回 (0,0))。

        控件自己的坐标一律是**客户区坐标**, 而 setGeometry 要的是**屏幕坐标**;
        两者之间差的就是这个原点。少加这一步, 游戏窗口一旦不在屏幕左上角, 一拖
        就飞到别处 —— 现场就是"拖动或者调整大小时导航盘会跳位置"。
        """
        if self._hwnd > 0:
            cr = _get_client_rect_screen(self._hwnd)
            if cr is not None and not cr.isEmpty():
                return (int(cr.x()), int(cr.y()))
        return (0, 0)

    # ------------------------------------------------------------------
    def derived_params(self) -> dict:
        """盘摆好之后应该写进卡片的引擎参数。

        盘心 -> 角色在屏幕上的位置; 外环半径 -> 指针最远距离; 内环半径 -> 死区。
        客户区尺寸拿不到时**不猜锚点**: 只给外环/内环, 锚点留空由调用方保留原值
        —— 拿一个瞎猜的锚点去覆盖用户原来填的数, 比不写更糟。
        """
        x, y, size, _ = self._offset
        r_out = size / 2.0
        # 内环半径**要**给引擎, 而且含义是**指针的下限**: 指针不许落进内环里面
        # (落进去就是"在角色脚边点", 现场看到的是"鼠标在中心黄圈里点")。它的
        # 圆心则是角色在屏幕上的位置 —— 那个信息由 view_anchor_x/y 表达。
        out = {"nav_outer_px": round(r_out, 1),
               "nav_inner_px": round(r_out * self._inner_ratio, 1)}
        cs = self.client_size()
        if cs:
            cw, ch = cs
            out["view_anchor_x"] = round((x + size / 2.0) - cw / 2.0, 1)
            out["view_anchor_y"] = round((y + size / 2.0) - ch / 2.0, 1)
        return out

    # ------------------------------------------------------------------
    def set_edit_mode(self, on: bool) -> None:
        if on == self._editing:
            return
        self._editing = on
        self._drag_mode = ""
        if on:
            self.setAttribute(Qt.WA_ShowWithoutActivating, False)
            self.show()
            self.raise_()
            try:
                self.activateWindow()
            except Exception:
                pass
            _x9b82(self, False)
        else:
            self._commit_geometry()
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.show()
            _x9b82(self, True)
            self.edit_finished.emit()
        self._sync_geometry()
        self.update()

    def is_editing(self) -> bool:
        return self._editing

    def finish_edit(self) -> None:
        if self._editing:
            self.set_edit_mode(False)

    # ------------------------------------------------------------------
    def _sync_geometry(self) -> None:
        # 方位刻度/箭头先从调用方那儿拉一次 (它才代表引擎真正会走的方向) ——
        # 放在所有 return 之前, 因为盘隐藏/拖动时也该保持最新。
        self._sync_rot()
        if self._drag_mode:
            return
        x, y, w, h = self._offset
        if w <= 0 or h <= 0:
            self.hide()
            return
        if self._hwnd > 0:
            if not _x9fad(self._hwnd) or _xc7ac(self._hwnd):
                self.hide()
                return
            cr = _get_client_rect_screen(self._hwnd)
            if cr is None or cr.isEmpty():
                self.hide()
                return
            size = max(_MIN_SIZE, min(w, cr.width(), cr.height()))
            nx = max(0, min(x, max(0, cr.width() - size)))
            ny = max(0, min(y, max(0, cr.height() - size)))
            if (nx, ny, size, size) != self._offset:
                self._offset = (nx, ny, size, size)
            ox0, oy0 = self._client_origin()
            sx, sy = ox0 + nx, oy0 + ny
        else:
            sx, sy, size = x, y, w
        lx, ly = _phys_to_qt(sx, sy)
        dpr = _dpr_at(lx, ly)
        gw = max(1, int(round(size / dpr)))
        gh = max(1, int(round(size / dpr)))
        gx, gy = int(round(lx)), int(round(ly))
        self._qt_geom = (gx, gy, gw, gh)
        if (self.x(), self.y(), self.width(), self.height()) != (gx, gy, gw, gh):
            self.setGeometry(gx, gy, gw, gh)
        if not self.isVisible():
            self.show()

    def _commit_geometry(self) -> None:
        if self._drag_mode:
            return
        gx, gy, gw, gh = self._qt_geom or (self.x(), self.y(),
                                           self.width(), self.height())
        dpr = _dpr_at(float(gx), float(gy))
        px, py = _x3330(float(gx), float(gy))
        size = max(_MIN_SIZE, int(round(min(gw, gh) * dpr)))
        if self._hwnd > 0:
            cr = _get_client_rect_screen(self._hwnd)
            if cr is None or cr.isEmpty():
                return
            ox0, oy0 = self._client_origin()
            rx = max(0, min(int(round(px - ox0)), max(0, cr.width() - size)))
            ry = max(0, min(int(round(py - oy0)), max(0, cr.height() - size)))
            new = (rx, ry, size, size)
        else:
            new = (int(round(px)), int(round(py)), size, size)
        self._offset = new
        self.params_committed.emit(self.derived_params())

    # ------------------------------------------------------------------
    def _center(self) -> Tuple[float, float]:
        return (float(self.width()) / 2.0, float(self.height()) / 2.0)

    def _radii(self) -> Tuple[float, float]:
        """(外环半径, 内环半径)。内环只是"角色位置圈", 引擎不用它。"""
        r = min(float(self.width()), float(self.height())) / 2.0 - 2.0
        return (r, r * self._inner_ratio)

    def _close_rect(self) -> QRectF:
        return QRectF(float(self.width()) - _CLOSE - 6.0, 6.0, _CLOSE, _CLOSE)

    def _hit_test(self, pos) -> str:
        if self._close_rect().contains(QPointF(pos)):
            return "close"
        cx, cy = self._center()
        r_out, r_in = self._radii()
        d = math.hypot(pos.x() - cx, pos.y() - cy)
        if r_in > _HANDLE and abs(d - r_in) <= _HANDLE:
            return "inner"
        if abs(d - r_out) <= _HANDLE:
            return "outer"
        if d < r_out:
            return "move"
        return ""

    def mousePressEvent(self, ev) -> None:
        if not self._editing or ev.button() != Qt.LeftButton:
            return super().mousePressEvent(ev)
        mode = self._hit_test(ev.position())
        if mode == "close":
            self.finish_edit()
            return
        if not mode:
            return
        self._drag_mode = mode
        self._drag_pt = ev.globalPosition().toPoint()
        self._drag_off0 = tuple(self._offset)
        self._drag_size0 = int(self._offset[2])
        self.update()

    def mouseMoveEvent(self, ev) -> None:
        if self._editing and not self._drag_mode:
            m = self._hit_test(ev.position())
            self.setCursor(Qt.SizeAllCursor if m == "move"
                           else (Qt.SizeFDiagCursor if m in ("outer", "inner")
                                 else Qt.ArrowCursor))
            return
        if not self._drag_mode:
            return super().mouseMoveEvent(ev)
        gp = ev.globalPosition().toPoint()
        dpr = _dpr_at(float(gp.x()), float(gp.y()))
        dx = (gp.x() - self._drag_pt.x()) * dpr
        dy = (gp.y() - self._drag_pt.y()) * dpr
        ox, oy, _ow, _oh = self._drag_off0
        if self._drag_mode == "move":
            self._offset = (int(round(ox + dx)), int(round(oy + dy)),
                            self._drag_size0, self._drag_size0)
        elif self._drag_mode == "outer":
            # 拖外环 = 缩放。取"离盘心多远"当半径, 于是往左往右拖都自然。
            cx, cy = self._center()
            d = math.hypot(ev.position().x() - cx, ev.position().y() - cy)
            size = max(_MIN_SIZE, int(round(d * 2.0 * dpr)))
            # **缩放时钉住盘心, 只改半径**: 让左上角不动的话, 手里抓着的那个环
            # 会一边缩一边跑, 看起来就是"一拉就跳"。
            _cx = ox + self._drag_size0 / 2.0
            _cy = oy + self._drag_size0 / 2.0
            self._offset = (int(round(_cx - size / 2.0)),
                            int(round(_cy - size / 2.0)), size, size)
        elif self._drag_mode == "inner":
            # 分母要用**屏幕上的**外环半径 (逻辑像素)。拿物理的 _drag_size0 去
            # 除逻辑距离, 在 100% 缩放下碰巧相等, 125% 就整整错两成。
            r_out_log = max(1.0, min(self.width(), self.height()) / 2.0)
            cx, cy = self._center()
            d = math.hypot(ev.position().x() - cx, ev.position().y() - cy)
            self._inner_ratio = self._clamp_ratio(d / r_out_log)
        # **客户区坐标 -> 屏幕坐标**: 差的就是客户端原点那一步。少了它, 游戏窗口
        # 不在屏幕左上角时, 一拖控件就飞到别处 (现场: "导航盘会跳位置")。
        ox0, oy0 = self._client_origin()
        lx, ly = _phys_to_qt(self._offset[0] + ox0, self._offset[1] + oy0)
        gw = max(1, int(round(self._offset[2] / dpr)))
        self.setGeometry(int(round(lx)), int(round(ly)), gw, gw)
        self._qt_geom = (self.x(), self.y(), self.width(), self.height())
        self.update()

    def mouseReleaseEvent(self, ev) -> None:
        if self._drag_mode:
            self._drag_mode = ""
            self._commit_geometry()
            self._sync_geometry()
            self.update()
            return
        super().mouseReleaseEvent(ev)

    def mouseDoubleClickEvent(self, ev) -> None:
        if self._editing:
            self.finish_edit()
        else:
            super().mouseDoubleClickEvent(ev)

    def keyPressEvent(self, ev) -> None:
        if ev.key() in (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
            self.finish_edit()
        else:
            super().keyPressEvent(ev)

    def closeEvent(self, ev) -> None:
        try:
            self._timer.stop()
        except Exception:
            pass
        super().closeEvent(ev)

    # ------------------------------------------------------------------
    def paintEvent(self, ev) -> None:
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            cx, cy = self._center()
            r_out, r_in = self._radii()
            if r_out <= 4:
                return
            if self._editing:
                self._paint_edit(p, cx, cy, r_out, r_in)
            else:
                self._paint_monitor(p, cx, cy, r_out)
        finally:
            p.end()

    def _paint_monitor(self, p: QPainter, cx: float, cy: float,
                       r_out: float) -> None:
        """非编辑态: 只画一圈细线, 让用户回放时看得见它在哪, 又不挡画面。"""
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(_CYAN.red(), _CYAN.green(), _CYAN.blue(), 90), 1))
        p.drawEllipse(QPointF(cx, cy), r_out, r_out)

    def _paint_edit(self, p: QPainter, cx: float, cy: float,
                    r_out: float, r_in: float) -> None:
        f = QFont()
        f.setPointSize(9)
        f.setBold(True)
        p.setFont(f)

        face = QColor(_INK)
        face.setAlpha(60)
        p.setBrush(face)
        p.setPen(QPen(_CYAN, 2))
        p.drawEllipse(QPointF(cx, cy), r_out, r_out)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(_AMBER, 2, Qt.DashLine))
        p.drawEllipse(QPointF(cx, cy), r_in, r_in)

        p.setPen(QPen(_AMBER, 2))
        p.drawLine(QPointF(cx - 9, cy), QPointF(cx + 9, cy))
        p.drawLine(QPointF(cx, cy - 9), QPointF(cx, cy + 9))

        # 方位刻度 + **地图正北箭头**: 箭头指哪, 角色就往哪走。
        # 两者都走 bearing_of_map —— 也就是引擎那一个变换 (见 set_rot_provider)。
        # 画成"永远北在上"就等于给用户一个假参照: 他照着一个和引擎不一样的角度
        # 点击, 角色当然往别处走, 而屏幕上看起来完全正常。
        p.setPen(QPen(QColor(255, 255, 255, 130), 1))
        for k, name in ((0, "N"), (90, "E"), (180, "S"), (270, "W")):
            a = math.radians(self.bearing_of_map(k))
            x1 = cx + math.sin(a) * (r_out - 14)
            y1 = cy - math.cos(a) * (r_out - 14)
            p.drawLine(QPointF(cx + math.sin(a) * (r_in + 3),
                               cy - math.cos(a) * (r_in + 3)), QPointF(x1, y1))
            p.drawText(QRectF(x1 - 9, y1 - 8, 18, 16), Qt.AlignCenter, name)

        p.setPen(QPen(_RED, 3))
        a = math.radians(self.bearing_of_map(0.0))
        ex = cx + math.sin(a) * (r_out - 8)
        ey = cy - math.cos(a) * (r_out - 8)
        p.drawLine(QPointF(cx, cy), QPointF(ex, ey))
        head = QPainterPath()
        head.moveTo(ex, ey)
        head.lineTo(ex + math.sin(a + 2.6) * 12, ey - math.cos(a + 2.6) * 12)
        head.lineTo(ex + math.sin(a - 2.6) * 12, ey - math.cos(a - 2.6) * 12)
        head.closeSubpath()
        p.setBrush(_RED)
        p.setPen(Qt.NoPen)
        p.drawPath(head)

        self._chip(p, 6, 6, L('nd_chip') % (int(r_out), int(r_in)))
        p.setPen(QPen(QColor(255, 255, 255, 120), 1))
        p.drawText(QRectF(6, 26, max(80.0, r_out * 2 - 12), 16),
                   Qt.AlignLeft | Qt.AlignVCenter, L('nd_hint'))
        p.setPen(QPen(QColor(255, 255, 255, 110), 1))
        p.drawText(QRectF(6, 42, max(80.0, r_out * 2 - 12), 16),
                   Qt.AlignLeft | Qt.AlignVCenter, L('nd_hint2'))

        cr = self._close_rect()
        p.setPen(QPen(QColor(255, 255, 255, 160), 1))
        p.setBrush(QColor(_INK))
        p.drawEllipse(cr)
        p.setPen(QPen(QColor(255, 255, 255, 210), 2))
        p.drawLine(QPointF(cr.left() + 7, cr.top() + 7),
                   QPointF(cr.right() - 7, cr.bottom() - 7))
        p.drawLine(QPointF(cr.right() - 7, cr.top() + 7),
                   QPointF(cr.left() + 7, cr.bottom() - 7))

    def _chip(self, p: QPainter, x: int, y: int, text: str) -> None:
        f = QFont()
        f.setPointSize(9)
        f.setBold(True)
        p.setFont(f)
        tw = p.fontMetrics().horizontalAdvance(text)
        th = p.fontMetrics().height()
        box = QRectF(float(x), float(y), tw + 18.0, th + 8.0)
        bg = QColor(_INK)
        bg.setAlpha(215)
        p.setPen(Qt.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(box, 8, 8)
        p.setPen(QPen(QColor(255, 255, 255, 235), 1))
        p.drawText(box, Qt.AlignCenter, text)
