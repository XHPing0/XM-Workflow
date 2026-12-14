# -*- coding: utf-8 -*-
"""角色图标编辑器: 勾勒图标主体 -> 一键删掉其余部分。

现场流程 (用户原话: "编辑窗口简单一点, 不要一点一点框选"):
    ① 左键在图标主体边缘依次点出锚点 (像钢笔工具, 点几下都行);
    ② 双击 / 右键 / 点回第一个锚点 = 闭合轮廓 —— **闭合的这一刻**
       轮廓里面的像素原样保留, 轮廓外的一切被删掉 (这就是"一键删掉其余");
    ③ 不满意: 「撤销上一笔」退回勾勒状态重画, 或「清空重来」从头来。

两条"笔"都是同一个钢笔:
    * **保留轮廓** (默认) —— 只留轮廓"里面", 多条取交集;
    * **删除轮廓** (勾上「反选」) —— 挖掉轮廓"里面"。于是"先大轮廓圈住,
      再用删除轮廓把多出来的背景修掉"这一套能直接用, 不必反复重画大轮廓。
      一条保留轮廓都不画、只画删除轮廓时, 基线是"整张都留"(老式框哪儿删哪儿)。

**自动贴合** (默认开): 钢笔勾出来的是多边形, 而图标是不规则的一团 —— 手一松
多边形里就留下一圈背景, 那些背景像素会跟着模板一起旋转、一起参与打分, 位置
与朝向都会被它带偏。所以闭合之后再从**画面中心那颗图标像素**出发做一次颜色
连通域, 只保留与它相近且连通的部分, 再向外胀两像素把描边带回来。它只可能让
保留区**变小**, 最坏情况等于没开。

为什么图标必须是**紧致掩膜**(透明抠图): 带背景的矩形抠图会让背景跟着模板
一起旋转, 匹配角完全失真 (实测 +90° 判成 −30°)。勾勒主体刚好直接给出紧致
掩膜, 不用反复拖框去凑。

删除处压暗描红, 右侧给最终模板预览 (棋盘格 = 透明)。

**关于"正中心"**: 编辑区默认只取中心一块, 而橙色十字画的就是那块的正中心。
早期版本把它当成硬条件 (正中心那颗像素必须保留, 否则拒绝出模板) —— 但捕捉框
是用户自己画的, 游戏也未必把角色摆在正中: 现场实测一个 9x10 的三角图标在框里
偏了 3 像素, 正中心那颗落在图标外面, 于是"图标抠得完全正确, 界面却红字报
「中间点被删掉了」"。现在十字只是**参照**, 图标偏不偏都不影响出模板:
自动贴合从**用户勾勒的保留区**里找种子 (见 _seed_candidates), 图标位置偏移由
引擎自己算 (pathfinder_playback.player_map_from_fix)。
"""
from __future__ import annotations

import os
from typing import List, Optional, Tuple

import numpy as np
from PySide6.QtCore import QPointF, QRect, Qt, Signal
from PySide6.QtGui import (QColor, QImage, QPainter, QPen, QPixmap,
                           QPolygonF)
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog,
                               QDialogButtonBox, QHBoxLayout, QLabel,
                               QPushButton, QRadioButton, QScrollArea,
                               QSpinBox, QVBoxLayout, QWidget)

from mainapp.zujian import pathfinder_core as core

MAX_ZOOM = 20
MIN_ZOOM = 1

MIN_TPL_PX = 6
MIN_KEEP_PX = 12

MIN_CROP_PX = 24
CROP_FALLBACK = 96
CROP_MAX_PX = 140
CROP_FIT_PX = 520


CHECKER_CELL = 8
CHECKER_A = QColor(52, 55, 62)
CHECKER_B = QColor(38, 40, 46)
KEEP_TINT = QColor(60, 220, 120)
ERASE_TINT = QColor(230, 70, 70)
VERT_TINT = QColor(255, 205, 70)
EDGE_TINT = QColor(255, 170, 60)

# 点击落在第一个锚点这么近的地方 = "我要闭合轮廓了" (屏幕像素)。
CLOSE_HIT_PX = 9


# 四个朝向: 罗盘角 (0=正北, 顺时针) -> 名字 / 文件名后缀。
# 后缀表与 pathfinder_playback.ICON_QUAD_SUFFIX 必须一致 (正北沿用老名字)。
_DIR_NAME = {0: '正北', 90: '正东', 180: '正南', 270: '正西'}
DIR_SUFFIX = {0: '', 90: '_e', 180: '_s', 270: '_w'}


def direction_out_path(out_path: str, direction: float) -> str:
    """把"基础模板路径"换算成某个朝向的文件路径。

    out_path 是正北那一份 (<名字>.icon.png); 其它朝向写成兄弟文件
    <名字>.icon_e.png / _s / _w —— 与 pathfinder_playback.icon_quad_candidates
    读的是同一套名字。空路径原样返回 (那时模板只进卡片参数)。
    """
    p = str(out_path or '')
    if not p:
        return p
    suf = DIR_SUFFIX.get(int(round(float(direction) % 360.0)) % 360, '')
    if not suf:
        return p
    base, ext = os.path.splitext(p)
    return base + suf + ext


def _rgb_pixmap(rgb) -> QPixmap:
    """(h, w, 3) uint8 -> QPixmap。"""
    try:
        arr = np.ascontiguousarray(np.asarray(rgb, dtype=np.uint8))
        h, w = arr.shape[:2]
        img = QImage(arr.data, w, h, int(arr.strides[0]),
                     QImage.Format_RGB888)
        return QPixmap.fromImage(img.copy())
    except Exception:
        return QPixmap()


def _rgba_pixmap(rgba) -> QPixmap:
    """(h, w, 4) uint8 -> QPixmap (带 alpha)。"""
    try:
        arr = np.ascontiguousarray(np.asarray(rgba, dtype=np.uint8))
        h, w = arr.shape[:2]
        img = QImage(arr.data, w, h, int(arr.strides[0]),
                     QImage.Format_RGBA8888)
        return QPixmap.fromImage(img.copy())
    except Exception:
        return QPixmap()


def _bgr_pixmap(bgr) -> QPixmap:
    try:
        img = core.bgr_to_qimage(bgr)
        return QPixmap.fromImage(img) if img is not None else QPixmap()
    except Exception:
        return QPixmap()


def _draw_checker(p: QPainter, rect: QRect, cell: int = CHECKER_CELL) -> None:
    """棋盘格 = 透明。"""
    p.fillRect(rect, CHECKER_A)
    p.setPen(Qt.NoPen)
    p.setBrush(CHECKER_B)
    x0, y0 = rect.left(), rect.top()
    for yy in range(y0, rect.bottom() + 1, cell):
        for xx in range(x0, rect.right() + 1, cell):
            if ((xx // cell) + (yy // cell)) % 2 == 0:
                p.drawRect(xx, yy, cell, cell)
    p.setBrush(Qt.NoBrush)


# ─────────────────────────── 掩膜: 操作序列 -> 保留区 ───────────────────────────
# 每一步都是一次"删": ('rect', (x, y, w, h)) 把这块擦掉; ('poly', [(x, y), ...])
# 只保留多边形里面。轮廓闭合时插进来的就是后者 —— 一条轮廓顶掉几十次拖框。

def _poly_mask(shape, pts) -> np.ndarray:
    """多边形填充 -> uint8 掩膜 (255 = 在多边形内)。"""
    h, w = shape[:2]
    out = np.zeros((h, w), np.uint8)
    try:
        arr = np.asarray(pts, np.float32).reshape(-1, 2)
    except Exception:
        return out
    if len(arr) < 3:
        return out
    if core.cv2 is not None:
        try:
            cv_pts = np.round(arr).astype(np.int32).reshape(-1, 1, 2)
            core.cv2.fillPoly(out, [cv_pts], 255)
            return out
        except Exception:
            out[:] = 0
    return _poly_mask_numpy(shape, arr)


def _poly_mask_numpy(shape, pts) -> np.ndarray:
    """纯 numpy 的奇偶规则扫描线填充 (cv2 不可用时的退路)。"""
    h, w = shape[:2]
    out = np.zeros((h, w), np.uint8)
    n = len(pts)
    if n < 3:
        return out
    rows = [[] for _ in range(h)]
    for i in range(n):
        x0, y0 = float(pts[i][0]), float(pts[i][1])
        x1, y1 = float(pts[(i + 1) % n][0]), float(pts[(i + 1) % n][1])
        if y0 == y1:
            continue
        if y0 > y1:
            x0, y0, x1, y1 = x1, y1, x0, y0
        y_start = max(0, int(np.ceil(y0 - 0.5)))
        y_end = min(h - 1, int(np.floor(y1 - 0.5)))
        for yy in range(y_start, y_end + 1):
            t = ((yy + 0.5) - y0) / (y1 - y0)
            rows[yy].append(x0 + t * (x1 - x0))
    for yy in range(h):
        xs = sorted(rows[yy])
        for k in range(0, len(xs) - 1, 2):
            a = int(np.ceil(xs[k] - 0.5))
            b = int(np.floor(xs[k + 1] - 0.5))
            if b < a:
                continue
            out[yy, max(0, a):min(w, b + 1)] = 255
    return out


def _keep_mask(shape, polys, cuts=None) -> np.ndarray:
    """按顺序叠加每一条轮廓 -> 保留区 (1 = 保留)。

    * **保留轮廓** (polys): 只留轮廓**里面**, 多条取交集 (老语义, 不变);
    * **删除轮廓** (cuts):  挖掉轮廓**里面** —— 这就是「反选」: 钢笔框出来的
      区域不一定是最终保留的区域, 也可以是"要删的部分"。删除轮廓永远最后生效,
      于是"一条大保留轮廓 + 几条删除轮廓修边"能一次做完。

    一条保留轮廓都没有时基线是"整张都留", 所以只画删除轮廓 = 框哪儿删哪儿。
    """
    h, w = shape[:2]
    keep = np.ones((h, w), np.uint8)
    for pts in polys or ():
        m = _poly_mask((h, w), pts)
        keep = np.where(m > 0, keep, 0).astype(np.uint8)
    for pts in cuts or ():
        m = _poly_mask((h, w), pts)
        keep = np.where(m > 0, 0, keep).astype(np.uint8)
    return keep


def _seed_candidates(keep):
    """收紧用的种子像素 (按可信度排序)。

    ══ **为什么不能只拿画面正中心当种子** ══════════════════════════════════════
    现场原话: "为什么我在扣图标的时候 会这样?" —— 界面上红字写着
    "中间点被删掉了！…请撤销上一笔"。查下来: 图标是个 9x10 的三角, 在**捕捉框
    里整体偏了约 3 像素**, 于是"编辑区正中心"那一颗像素落在**图标外面**(背景),
    被用户正常勾勒的轮廓排除掉了 —— 而他抠的图标一点问题都没有。
    捕捉框是用户自己画的, 游戏也未必把角色摆在正中 (引擎那边的 IconChannel.locate
    同样是全画面找图标, 早就不假设"图标恒在正中")。所以这里必须能自己找到图标。

    顺序 (先可信、后兜底):
      1. **保留区重心** —— 用户是照着图标勾的, 重心就落在图标身上 (勾松一圈也
         仍然落在图标上, 因为图标在轮廓内部占着主体); 重心落到保留区外
         (勾了个环形/凹形) 时取离它最近的保留像素。
         **为什么它排在正中心前面**: 图标偏了几像素时, 正中心那颗是**背景** ——
         拿它当种子会把背景当成图标, 收紧的结果是"挖掉图标、留下背景"(比不出
         模板更坏)。重心则跟着用户勾的位置走。
      2. **正中心** —— 老行为: 图标真在正中、而且重心也不可用时用它兜底;
      3. **距离变换的峰** —— 保留区最里面的那一点 (勾得歪时的最后兜底)。
    """
    out = []
    try:
        h, w = keep.shape[:2]
        ys, xs = np.nonzero(keep)
        if xs.size:
            cx = int(round(float(xs.mean())))
            cy = int(round(float(ys.mean())))
            cx = max(0, min(w - 1, cx))
            cy = max(0, min(h - 1, cy))
            if int(keep[cy, cx]) > 0:
                out.append((cx, cy))
            else:
                i = int(np.argmin((xs - cx) ** 2 + (ys - cy) ** 2))
                out.append((int(xs[i]), int(ys[i])))
        if int(keep[h // 2, w // 2]) > 0:
            out.append((w // 2, h // 2))
        if core.cv2 is not None:
            dt = core.cv2.distanceTransform(keep.astype(np.uint8),
                                            core.cv2.DIST_L2, 5)
            iy, ix = np.unravel_index(int(np.argmax(dt)), dt.shape)
            out.append((int(ix), int(iy)))
    except Exception:
        pass
    seen = []
    for s in out:
        if s not in seen:
            seen.append(s)
    return seen


def refine_to_icon(bgr, keep, tol: float = 32.0, grow: int = 2):
    """把保留区**收紧到图标本体**: 从图标本体那颗像素出发做颜色连通域。

    为什么需要它: 钢笔给的是**多边形**, 图标却是**不规则的一团**。勾松一点,
    多边形里就留下一圈背景 —— 那些背景像素会跟着模板一起旋转、一起参与打分
    (实测: 掩膜占 46% 时有一半是背景), 位置与朝向都被它带偏。

    判据只有一条: 与种子像素的颜色距离在 tol 以内、且**连通**的那些像素。
    它只可能让保留区**变小**, 永远不会多留一块 —— 最坏情况等于没开这一档。
    收紧之后再向外胀 grow 像素, 把抗锯齿边与图标描边带回来。

    种子按 _seed_candidates 的顺序试着来: 第一个"收紧出来的东西够大"的就算数
    (收紧得只剩几像素 = 种子没落在图标上, 换下一个)。
    """
    try:
        if bgr is None or keep is None or core.cv2 is None:
            return keep
        g = bgr[:, :, :3].astype(np.float32) if bgr.ndim == 3             else np.repeat(bgr[:, :, None].astype(np.float32), 3, axis=2)
        for (cx, cy) in _seed_candidates(keep):
            d = np.sqrt(((g - g[cy, cx]) ** 2).sum(axis=2))
            near = (d <= float(max(1.0, tol))).astype(np.uint8)
            n, lab = core.cv2.connectedComponents(near, connectivity=8)
            lb = int(lab[cy, cx])
            if n <= 1 or lb <= 0:
                continue
            comp = (lab == lb).astype(np.uint8)
            if int(comp.sum()) < MIN_KEEP_PX:
                continue
            if int(grow) > 0:
                k = core.cv2.getStructuringElement(
                    core.cv2.MORPH_ELLIPSE, (int(grow) * 2 + 1, int(grow) * 2 + 1))
                comp = core.cv2.dilate(comp, k)
            out = np.where((keep > 0) & (comp > 0), 1, 0).astype(np.uint8)
            if int(out.sum()) >= MIN_KEEP_PX:
                return out
        return keep                        # 每个种子都收紧不成形 -> 当作没开
    except Exception:
        return keep


class _IconCanvas(QWidget):
    """图标编辑画布: 左键点锚点勾勒, 双击 / 右键闭合, 滚轮缩放。

    只有一件事要做: 把图标主体用多顶点轮廓圈出来。落框擦除、掩膜/结果预览
    这些旁支都删掉了 —— 现场要的就是"像钢笔工具一样勾一圈"。
    """

    # 任何一次改动(加锚点/闭合/撤销/清空)都发一次, 让右侧预览跟着刷新。
    changed = Signal()

    def __init__(self, frame_bgr, polys: List[list], cuts: List[list] = None,
                 parent=None):
        super().__init__(parent)
        self.frame = frame_bgr
        self.polys = polys                  # 保留轮廓 (交集)
        self.cuts = cuts if cuts is not None else []   # 删除轮廓 (反选)
        self.new_mode = "keep"              # 新轮廓默认是保留还是删除
        self._order: List[str] = []         # 闭合顺序, 撤销要按它退
        self.zoom = MIN_ZOOM
        self.pending: List[Tuple[float, float]] = []
        self._cursor = None
        self._pix = QPixmap()
        self._erase_pix = QPixmap()
        self._dirty = True
        self.setMinimumSize(120, 120)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor)
        self.set_frame(frame_bgr)

    def set_frame(self, frame_bgr) -> None:
        self.frame = frame_bgr
        self._pix = _bgr_pixmap(frame_bgr)
        h, w = frame_bgr.shape[:2]
        self.zoom = max(MIN_ZOOM, min(MAX_ZOOM,
                                      max(2, CROP_FIT_PX // max(1, max(h, w)))))
        self.setFixedSize(w * self.zoom, h * self.zoom)
        self.invalidate()

    def invalidate(self) -> None:
        self._dirty = True
        self.update()

    def _build(self) -> None:
        if not self._dirty:
            return
        self._dirty = False
        self._erase_pix = QPixmap()
        gray = (core.to_gray_bgr(self.frame) if self.frame.ndim == 3
                else self.frame)
        if gray is None:
            return
        keep = _keep_mask(gray.shape, self.polys, self.cuts)
        h, w = gray.shape[:2]
        # "已删除"叠层: 轮廓外压一层半透明红 —— 删掉的地方一眼可见。
        over = np.zeros((h, w, 4), np.uint8)
        over[:, :, 0] = 235
        over[:, :, 1] = 70
        over[:, :, 2] = 70
        over[:, :, 3] = np.where(keep > 0, 0, 120).astype(np.uint8)
        self._erase_pix = _rgba_pixmap(over)

    def _pos(self, ev) -> Tuple[float, float]:
        h, w = self.frame.shape[:2]
        x = ev.position().x() / float(self.zoom)
        y = ev.position().y() / float(self.zoom)
        return (max(0.0, min(w - 1e-3, x)), max(0.0, min(h - 1e-3, y)))

    # ── 勾勒 ───────────────────────────────────────────────────────────────
    def _near_first(self, p) -> bool:
        if len(self.pending) < 3:
            return False
        x0, y0 = self.pending[0]
        r = CLOSE_HIT_PX / float(max(1, self.zoom))
        return (p[0] - x0) ** 2 + (p[1] - y0) ** 2 <= r * r

    def close_outline(self) -> bool:
        """闭合当前轮廓。

        默认是**保留轮廓** (只留里面); 切到「反选」时是**删除轮廓** (挖掉里面)。
        顶点不足 3 个则不动。
        """
        if len(self.pending) < 3:
            return False
        pts = [(float(x), float(y)) for (x, y) in self.pending]
        self.pending = []
        self._last_pts = pts
        if str(self.new_mode) == "cut":
            self.cuts.append(pts)
            self._order.append("cut")
        else:
            self.polys.append(pts)
            self._order.append("keep")
        self.invalidate()
        self.changed.emit()
        return True

    def set_new_mode(self, mode: str) -> None:
        """下一条闭合的轮廓是"保留"还是"删除"(反选)。"""
        self.new_mode = "cut" if str(mode) == "cut" else "keep"

    def flip_last(self) -> bool:
        """把**最后一条**轮廓在 保留 / 删除 之间对调 (勾错了不用重画)。"""
        if not self._order:
            return False
        kind = self._order[-1]
        if kind == "keep" and self.polys:
            self.polys.pop()
            self.cuts.append(self._last_pts)
            self._order[-1] = "cut"
        elif kind == "cut" and self.cuts:
            self.cuts.pop()
            self.polys.append(self._last_pts)
            self._order[-1] = "keep"
        else:
            return False
        self.invalidate()
        self.changed.emit()
        return True

    def undo(self) -> None:
        """撤销一步: 先退锚点, 再按**闭合顺序**退掉整条轮廓 (保留/删除都退)。

        退回"已勾勒"状态 —— 顶点还在, 可以接着改再闭合。
        """
        if self.pending:
            self.pending.pop()
        elif self._order:
            kind = self._order.pop()
            src = self.cuts if kind == "cut" else self.polys
            if src:
                pts = src.pop()
                self.pending = [(float(x), float(y)) for (x, y) in pts]
        self.new_mode = "keep" if not self._order else self.new_mode
        self.invalidate()
        self.changed.emit()

    def clear_all(self) -> None:
        self.pending = []
        del self.polys[:]
        try:
            del self.cuts[:]
        except Exception:
            pass
        self._order = []
        self.invalidate()
        self.changed.emit()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.RightButton:
            self.close_outline()
            return
        if ev.button() != Qt.LeftButton:
            return
        p = self._pos(ev)
        if self._near_first(p):
            self.close_outline()
            return
        self.pending.append(p)
        self.changed.emit()
        self.update()

    def mouseDoubleClickEvent(self, ev):
        # Qt 的双击序列是 按下 -> 松开 -> **双击** -> 松开: 第二下只走这里,
        # 不会再落一个锚点, 所以直接闭合就行 (别去动 pending, 那会吃掉用户
        # 刚点下的最后一个锚点)。
        if ev.button() == Qt.LeftButton:
            self.close_outline()
            return
        super().mouseDoubleClickEvent(ev)

    def mouseMoveEvent(self, ev):
        self._cursor = self._pos(ev)
        self.update()

    def keyPressEvent(self, ev):
        key = ev.key()
        if key == Qt.Key_Escape and self.pending:
            self.pending = []
            self.changed.emit()
            self.update()
            return
        if key in (Qt.Key_Return, Qt.Key_Enter) and self.pending:
            self.close_outline()
            return
        if key == Qt.Key_Backspace and self.pending:
            self.pending.pop()
            self.changed.emit()
            self.update()
            return
        super().keyPressEvent(ev)

    def leaveEvent(self, ev):
        self._cursor = None
        self.update()
        super().leaveEvent(ev)

    def wheelEvent(self, ev):
        try:
            d = ev.angleDelta().y()
        except Exception:
            d = 0
        if not d:
            return
        old = self.zoom
        nz = int(round(self.zoom * (1.25 if d > 0 else 0.8)))
        nz = max(MIN_ZOOM, min(MAX_ZOOM, nz))
        if nz == old:
            return
        self.zoom = nz
        h, w = self.frame.shape[:2]
        self.setFixedSize(w * nz, h * nz)
        self.update()
        ev.accept()

    def _paint_pending(self, p: QPainter, z: int) -> None:
        if not self.pending:
            return
        pts = [QPointF(x * z, y * z) for (x, y) in self.pending]
        if len(pts) >= 3:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(60, 220, 120, 40))
            p.drawPolygon(QPolygonF(pts))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(60, 220, 120), 1, Qt.DashLine))
        if len(pts) >= 2:
            p.drawPolyline(QPolygonF(pts))
        if self._cursor is not None:
            cur = QPointF(self._cursor[0] * z, self._cursor[1] * z)
            p.setPen(QPen(EDGE_TINT, 1))
            p.drawLine(pts[-1], cur)
            if len(pts) >= 2:
                p.setPen(QPen(EDGE_TINT, 1, Qt.DotLine))
                p.drawLine(cur, pts[0])
        for i, pt in enumerate(pts):
            first = (i == 0)
            r = 5 if first else 3
            p.setPen(QPen(QColor(20, 22, 26), 1))
            p.setBrush(QColor(120, 250, 170) if first else VERT_TINT)
            p.drawEllipse(pt, r, r)

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(24, 26, 30))
        z = self.zoom
        hh, ww = self.frame.shape[:2]
        self._build()
        if not self._pix.isNull():
            p.drawPixmap(0, 0, self._pix.scaled(
                ww * z, hh * z, Qt.IgnoreAspectRatio, Qt.FastTransformation))
        if self.polys and not self._erase_pix.isNull():
            p.drawPixmap(0, 0, self._erase_pix.scaled(
                ww * z, hh * z, Qt.IgnoreAspectRatio, Qt.FastTransformation))
        for pts in self.polys:
            poly = QPolygonF([QPointF(px * z, py * z) for (px, py) in pts])
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(KEEP_TINT, 1))
            p.drawPolygon(poly)
        for pts in self.cuts:
            # 删除轮廓: 红色描边 + 半透明红填充 —— 和"保留"一眼分得开
            poly = QPolygonF([QPointF(px * z, py * z) for (px, py) in pts])
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(230, 70, 70, 60))
            p.drawPolygon(poly)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(ERASE_TINT, 1, Qt.DashLine))
            p.drawPolygon(poly)
        keep = _keep_mask(self.frame.shape, self.polys, self.cuts)
        if self.polys and keep.any():
            ys, xs = np.nonzero(keep)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(KEEP_TINT, 1, Qt.DashLine))
            p.drawRect(QRect(int(xs.min()) * z, int(ys.min()) * z,
                             (int(xs.max()) - int(xs.min()) + 1) * z,
                             (int(ys.max()) - int(ys.min()) + 1) * z))

        self._paint_pending(p, z)

        p.setPen(QPen(QColor(255, 120, 40), 1, Qt.DashLine))
        p.drawLine(ww * z // 2, 0, ww * z // 2, hh * z)
        p.drawLine(0, hh * z // 2, ww * z, hh * z // 2)


def template_rgba(gray, mask, tint: bool = True):
    """(灰度, 掩膜) -> RGBA 预览图: 保留的像素上绿 tint, **删除的像素真的透明**。

    为什么必须真透明: 老实现把整张灰度图不透明地盖在棋盘格上, 于是"已经被删除"
    的那一圈看起来还在模板里 —— 用户看到的就是"线外的像素被保留了", 而其实
    掩膜里它们早就是 0。预览必须和真正存出去的 PNG 一致 (同一份掩膜)。
    """
    keep = np.asarray(mask) > 0
    rgb = np.repeat(np.asarray(gray)[:, :, None], 3, axis=2).astype(np.float32)
    if tint:
        _t = np.array([60, 220, 120], np.float32)[None, None, :]
        rgb = np.where(keep[:, :, None], rgb * 0.55 + _t * 0.45, rgb)
    alpha = np.where(keep, 255, 0).astype(np.uint8)
    return np.clip(np.dstack([rgb, alpha]), 0, 255).astype(np.uint8)


class _TemplateView(QWidget):
    """最终模板预览 (棋盘格 = 已删除 / 透明)。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._gray = None
        self._mask = None
        self.tint = True
        self.setMinimumSize(220, 220)
        self.setStyleSheet('background:#202226;')

    def set_template(self, gray, mask) -> None:
        self._gray = gray
        self._mask = mask
        self.update()

    def paintEvent(self, _ev):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(32, 34, 38))
        if self._gray is None or self._mask is None:
            p.setPen(QColor(150, 150, 160))
            p.drawText(self.rect(), Qt.AlignCenter | Qt.TextWordWrap,
                       '还没有可显示的模板\n\n'
                       '在左边的图上沿着图标主体点几个锚点，\n'
                       '双击 / 右键闭合轮廓 —— 其余部分会被删掉')
            return
        gh, gw = self._gray.shape[:2]
        pm = _rgba_pixmap(template_rgba(self._gray, self._mask, self.tint))
        if pm.isNull():
            return
        zoom = max(1, min(16, int(min(self.width() / max(1, gw),
                                      self.height() / max(1, gh)))))
        vw, vh = gw * zoom, gh * zoom
        x = (self.width() - vw) // 2
        y = (self.height() - vh) // 2
        _draw_checker(p, QRect(x, y, vw, vh), CHECKER_CELL)
        p.drawPixmap(x, y, pm.scaled(vw, vh, Qt.IgnoreAspectRatio,
                                     Qt.FastTransformation))
        p.setPen(QPen(QColor(120, 200, 255), 1))
        p.drawRect(QRect(x - 1, y - 1, vw + 2, vh + 2))


class IconCaptureDialog(QDialog):
    """抠角色图标: 勾勒主体 -> 其余全删。"""

    def __init__(self, frame_bgr, out_path: str = "", parent=None,
                 direction: float = 0.0):
        super().__init__(parent)
        # ══ 四个朝向 ═════════════════════════════════════════════════════════
        # 用户的原话: "这款 2D 游戏里, 前后左右不同朝向的图标会被**拉伸变形**,
        # 而我只抠了正北一张, 拿它旋转出来的 360° 模板对不上实际的图标"。
        # 所以要能按朝向各抠一张: 正北沿用老文件名 (老卡片/老脚本不用改),
        # 东/南/西各写一份带后缀的兄弟文件 —— 引擎那边按**实测形状**生成 360°
        # 模板 (见 core.IconNCC 的 anchors)。
        self.direction = float(direction) % 360.0
        self._full = frame_bgr
        self.out_path = str(out_path or "")
        self.setWindowTitle('获取角色图标（朝向：%s）'
                            % _DIR_NAME.get(round(self.direction) % 360, '正北'))
        fh, fw = frame_bgr.shape[:2]
        self._full_min = min(fh, fw)
        self.polys: List[list] = []       # 保留轮廓
        self.cuts: List[list] = []        # 删除轮廓 (反选)
        self.crop_px = self._default_crop(fh, fw)
        self._crop_x0 = 0
        self._crop_y0 = 0
        self.frame = frame_bgr

        root = QVBoxLayout(self)
        row = QHBoxLayout()
        left = QVBoxLayout()

        self.view = _IconCanvas(self.frame, self.polys, self.cuts, parent=self)
        self.view.changed.connect(self.refresh)

        dbar = QHBoxLayout()
        dbar.addWidget(QLabel('图标朝向'))
        self.combo_dir = QComboBox()
        for _deg in (0, 90, 180, 270):
            self.combo_dir.addItem('%s（%d°）' % (_DIR_NAME[_deg], _deg), float(_deg))
        try:
            _i = self.combo_dir.findData(float(self.direction))
            self.combo_dir.setCurrentIndex(max(0, _i))
        except Exception:
            pass
        self.combo_dir.setToolTip(
            '这一次抠的是**哪个朝向**的图标。\n'
            '同一只图标请把四个朝向各抠一次（正北/正东/正南/正西）——\n'
            '这款游戏里图标会随朝向被拉伸变形，四张真实形状交给引擎之后，\n'
            '它会按实测形状生成 360° 模板，而不是拿正北那一张硬转（那样对不上）。\n'
            '只抠一张也能用（就是以前的老行为）。')
        self.combo_dir.currentIndexChanged.connect(self._on_dir_changed)
        dbar.addWidget(self.combo_dir)
        self.lbl_dir = QLabel('')
        self.lbl_dir.setStyleSheet('color:#9AA;')
        dbar.addWidget(self.lbl_dir, 1)
        left.addLayout(dbar)

        bar = QHBoxLayout()
        bar.addWidget(QLabel('编辑区域'))
        self.spin_crop = QSpinBox()
        self.spin_crop.setRange(MIN_CROP_PX, max(MIN_CROP_PX, self._full_min))
        self.spin_crop.setSingleStep(8)
        self.spin_crop.setValue(self.crop_px)
        self.spin_crop.setSuffix(' px')
        self.spin_crop.setToolTip(
            '以画面中心为心的方形编辑区域。\n'
            '角色图标一般就在小地图正中心，只取中心这一块元素少、放大清楚；\n'
            '**图标不在正中也能抠**（模板按你勾勒的位置取，引擎自己算偏移）。\n'
            '调整时已经勾好的轮廓跟着画面走（不丢）。')
        bar.addWidget(self.spin_crop)
        btn_full = QPushButton('用整帧')
        btn_full.setToolTip('回到旧行为：整张小地图都拿来编辑（元素多，不推荐）')
        btn_full.clicked.connect(
            lambda: self.spin_crop.setValue(int(self._full_min)))
        bar.addWidget(btn_full)
        bar.addStretch(1)
        left.addLayout(bar)

        bar2 = QHBoxLayout()
        self.cb_cut = QCheckBox('反选（新轮廓 = 删除区）')
        self.cb_cut.setToolTip(
            '勾上之后, 钢笔框出来的是**要删掉**的区域, 不是保留区。\n'
            '用法: 先用普通轮廓大致圈住图标, 再勾上它, 把多出来的背景一块块挖掉。\n'
            '一条保留轮廓都不画、只画删除轮廓时, 基线是"整张都留"。')
        self.cb_cut.toggled.connect(
            lambda on: self.view.set_new_mode('cut' if on else 'keep'))
        bar2.addWidget(self.cb_cut)
        self.cb_fit = QCheckBox('自动贴合图标主体')
        self.cb_fit.setChecked(True)
        self.cb_fit.setToolTip(
            '闭合之后, 从你勾勒出来的保留区里找一颗图标像素做颜色连通域, 只保留\n'
            '与它相近且连通的部分, 再向外胀两像素把描边带回来。\n'
            '它只会让保留区变小、不会多留背景 —— 关掉就是"轮廓里原样全留"。')
        self.cb_fit.toggled.connect(lambda _on: self.refresh())
        bar2.addWidget(self.cb_fit)
        bar2.addWidget(QLabel('颜色容差'))
        self.spin_tol = QSpinBox()
        self.spin_tol.setRange(4, 160)
        self.spin_tol.setSingleStep(4)
        self.spin_tol.setValue(32)
        self.spin_tol.setToolTip(
            '与图标中心色的最大差异。图标是半透明的、或者和地面颜色接近时调小;\n'
            '图标本身有好几种颜色时调大。右边那行"掩膜 N 像素"会立刻跟着变。')
        self.spin_tol.valueChanged.connect(lambda _v: self.refresh())
        bar2.addWidget(self.spin_tol)
        bar2.addStretch(1)
        left.addLayout(bar2)

        self.scroll = QScrollArea()
        self.scroll.setWidget(self.view)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setMinimumSize(360, 360)
        left.addWidget(self.scroll, 1)
        self.lbl_legend = QLabel("")
        self.lbl_legend.setStyleSheet('color:#9AA;')
        left.addWidget(self.lbl_legend)
        row.addLayout(left, 3)

        right = QVBoxLayout()
        right.addWidget(QLabel('最终模板（棋盘格 = 已删除 / 透明）'))
        self.view_tpl = _TemplateView()
        right.addWidget(self.view_tpl, 1)
        self.lbl_info = QLabel("")
        self.lbl_info.setWordWrap(True)
        right.addWidget(self.lbl_info)

        self.btn_flip = QPushButton('最后一条：保留 / 删除 对调')
        self.btn_flip.setToolTip('勾错了不用重画: 把最后闭合的那条轮廓在'
                                 '「保留」与「删除」之间换个身份')
        self.btn_flip.clicked.connect(self.on_flip)
        right.addWidget(self.btn_flip)
        self.btn_undo = QPushButton('撤销上一笔')
        self.btn_undo.setToolTip('先退掉最近一个锚点；锚点退完了再退掉整条轮廓')
        self.btn_undo.clicked.connect(self.on_undo)
        right.addWidget(self.btn_undo)
        self.btn_clear = QPushButton('清空重来')
        self.btn_clear.clicked.connect(self.on_clear)
        right.addWidget(self.btn_clear)
        right.addStretch(1)
        row.addLayout(right, 2)
        root.addLayout(row, 1)

        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Save).setText('保存图标')
        bb.button(QDialogButtonBox.Cancel).setText('取消')
        bb.accepted.connect(self.on_save)
        bb.rejected.connect(self.reject)
        root.addWidget(bb)

        self.spin_crop.valueChanged.connect(self._on_crop_changed)
        self._apply_crop(self.crop_px, reset=True)
        self._on_dir_changed(0)
        self.resize(980, 660)

    # ── 编辑区域 (中心方形, 所有图层跟着走) ────────────────────────────────
    @staticmethod
    def _default_crop(fh: int, fw: int) -> int:
        m = min(fh, fw)
        if m <= CROP_FALLBACK:
            return m
        return int(max(48, min(CROP_MAX_PX, round(m * 0.5))))

    def _on_crop_changed(self, value: int) -> None:
        self._apply_crop(int(value))

    @staticmethod
    def _shift_polys(polys, dx: int, dy: int, size: int):
        """编辑区域变了: 把已经勾好的轮廓跟着画面平移。"""
        lim = float(max(1, size)) - 1e-3
        return [[(min(lim, max(0.0, float(px) + dx)),
                  min(lim, max(0.0, float(py) + dy)))
                 for (px, py) in pts] for pts in polys]

    def _apply_crop(self, size: int, reset: bool = False) -> None:
        fh, fw = self._full.shape[:2]
        size = int(max(MIN_CROP_PX, min(int(size), self._full_min)))
        x0 = max(0, (fw - size) // 2)
        y0 = max(0, (fh - size) // 2)

        dx, dy = self._crop_x0 - x0, self._crop_y0 - y0
        self.crop_px = size
        self._crop_x0, self._crop_y0 = x0, y0
        self.frame = np.ascontiguousarray(
            self._full[y0:y0 + size, x0:x0 + size])
        if reset:
            self.polys.clear()
            self.cuts.clear()
            self.view._order = []
            self.view.pending = []
        elif dx or dy:
            self.polys[:] = self._shift_polys(self.polys, dx, dy, size)
            self.cuts[:] = self._shift_polys(self.cuts, dx, dy, size)
        self.view.polys = self.polys
        self.view.set_frame(self.frame)
        self.refresh()

    # ── 按钮 ──────────────────────────────────────────────────────────────
    def on_undo(self):
        self.view.undo()

    def on_flip(self):
        self.view.flip_last()

    def on_clear(self):
        self.view.clear_all()

    # ── 结果 ───────────────────────────────────────────────────────────────
    def _keep_mask(self):
        gray = core.to_gray_bgr(self.frame) if self.frame.ndim == 3 \
            else self.frame
        if gray is None:
            return None, None
        keep = _keep_mask(gray.shape, self.polys, self.cuts)
        if bool(getattr(self, 'cb_fit', None) is not None
                and self.cb_fit.isChecked()):
            keep = refine_to_icon(self.frame, keep, self.spin_tol.value())
        return gray, keep

    def template(self):
        """(灰度图, 掩膜) —— 已经是**紧致掩膜 + 按保留区裁紧**的模板。"""
        gray, keep = self._keep_mask()
        if gray is None or not self.polys:
            return None, None
        ys, xs = np.nonzero(keep)
        if xs.size < MIN_KEEP_PX:
            return None, None
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        if (x1 - x0) < MIN_TPL_PX or (y1 - y0) < MIN_TPL_PX:
            return None, None
        g = np.ascontiguousarray(gray[y0:y1, x0:x1])
        m = np.ascontiguousarray((keep[y0:y1, x0:x1] * 255).astype(np.uint8))
        # ⚠ 这里**曾经要求"编辑区正中心那颗像素必须保留"**, 不满足就直接返回
        # 空模板。那是把"图标恒在小地图正中"当成了硬条件 —— 而捕捉框是用户自己
        # 画的、游戏也未必把角色摆在正中 (见 _seed_candidates 里那个现场)。
        # 模板本来就是**裁到保留区 bbox** 的, 正中心落在哪一点都不影响它:
        # 引擎按模板在整帧里找图标, 图标偏移由 player_map_from_fix 自己算。
        return g, m

    def _off_center_note(self, keep=None) -> str:
        """图标不在编辑区正中心时补一句说明 (**不是错误, 只是说清楚**)。

        现场那个"中间点被删掉了!"的老文案, 根因是把"图标必须在正中心"当硬条件。
        现在改成如实说明: 十字处是背景不等于抠坏了 —— 模板按用户勾勒的位置取,
        引擎按图标实际位置算偏移 (player_map_from_fix)。
        """
        try:
            if keep is None:
                keep = self._keep_mask()[1]
            h, w = self.frame.shape[:2]
            if keep is not None and int(keep[h // 2, w // 2]) == 0:
                return ('\n（图标不在编辑区正中心 —— 不影响，模板按你勾勒的'
                        '位置取，引擎自己算偏移）')
        except Exception:
            pass
        return ""

    def refresh(self):
        g, m = self.template()
        n_pending = len(self.view.pending)
        self.lbl_legend.setText(
            '绿色实线 = 保留轮廓（交集）  ·  红色虚线 = 删除轮廓（反选）  ·  '
            '绿色虚框 = 最终模板范围（编辑区 %dpx）' % int(self.frame.shape[0]))
        if n_pending:
            self.lbl_info.setText(
                '已点 %d 个锚点 —— 双击 / 右键 / 点回第一个锚点闭合，\n'
                '轮廓外的画面会被一次性删掉' % n_pending)
            self.view_tpl.set_template(*(g, m) if g is not None
                                       else (None, None))
            return
        if g is None:
            self.view_tpl.set_template(None, None)
            keep = self._keep_mask()[1]
            if not self.polys:
                self.lbl_info.setText(
                    '保留: 整张编辑区（还没有勾勒）\n'
                    '沿图标主体点锚点 -> 闭合，其余部分就没了')
            else:
                # ⚠ 这里**不再有"中间点被删掉了"那条死路** (它曾经把"图标必须在
                # 编辑区正中心"当硬条件, 图标偏了几像素就永远出不了模板)。现在
                # 出不了模板只剩一个真原因: 保留区太小/不成形。
                self.lbl_info.setText(
                    '保留下来的区域太小或不成形\n至少留出一个 %dx%d 的图标区域%s'
                    % (MIN_TPL_PX, MIN_TPL_PX,
                       self._off_center_note(keep)))
            return
        gh, gw = g.shape[:2]
        self.view_tpl.set_template(g, m)
        frac = 100.0 * float((m > 0).sum()) / max(1, gw * gh)
        _n_fit = ('自动贴合开' if bool(getattr(self, 'cb_fit', None) is not None
                                      and self.cb_fit.isChecked()) else '自动贴合关')
        self.lbl_info.setText(
            '模板 %dx%d，掩膜 %d 像素（%.0f%%）\n保留轮廓 %d 条 · 删除轮廓 %d 条 · %s%s'
            % (gw, gh, int((m > 0).sum()), frac, len(self.polys),
               len(self.cuts), _n_fit, self._off_center_note()))

    def template_bgr(self):
        """与 template() **同一块**区域, 但**保留颜色** (BGR)。

        抠图界面自己按灰度显示/判轮廓都没问题, 但存出去的模板必须带颜色 ——
        见 icon_png 里那段说明。
        """
        try:
            gray, keep = self._keep_mask()
            if gray is None or not self.polys or keep is None:
                return None
            ys, xs = np.nonzero(keep)
            if xs.size < MIN_KEEP_PX:
                return None
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            if (x1 - x0) < MIN_TPL_PX or (y1 - y0) < MIN_TPL_PX:
                return None
            fr = self.frame
            if fr is None or getattr(fr, "ndim", 0) != 3:
                return None
            return np.ascontiguousarray(fr[y0:y1, x0:x1])
        except Exception:
            return None

    def icon_png(self) -> Optional[bytes]:
        g, m = self.template()
        if g is None or m is None:
            return None
        # ══ **模板必须带颜色** ═══════════════════════════════════════════════
        # 这里以前是 np.dstack([g, g, g, m]) —— 存出来是**灰度**模板。
        # 小图标 (12x12 那种) 上, 灰度把最强的线索**颜色**整条丢掉: 掩膜相关于是
        # 退化成比亮度, 认到旁边的空地/树丛上 (实测 0.77 分), 真箭头反而不赢 ——
        # 引擎只能整帧认输, 界面上永远"没找到角色图标", 而用户盯着屏幕看: 那个
        # 橙箭头清清楚楚就在那儿。颜色一留, 颜色门与"按颜色找图标"那条兜底才有
        # 依据 (整张小地图里往往只有图标是那种饱和色)。
        bgr = self.template_bgr()
        if bgr is not None and tuple(bgr.shape[:2]) == tuple(g.shape[:2]):
            rgba = np.dstack([bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2],
                              m]).astype(np.uint8)
        else:
            rgba = np.dstack([g, g, g, m]).astype(np.uint8)
        try:
            ok, buf = core.cv2.imencode('.png', rgba)
            if not ok:
                return None
            return buf.tobytes()
        except Exception:
            return None

    def _on_dir_changed(self, _i: int = 0):
        try:
            self.direction = float(self.combo_dir.currentData() or 0.0) % 360.0
        except Exception:
            self.direction = 0.0
        try:
            self.setWindowTitle('获取角色图标（朝向：%s）'
                                % _DIR_NAME.get(int(round(self.direction)) % 360,
                                                '正北'))
            _p = direction_out_path(self.out_path, self.direction)
            self.lbl_dir.setText(('保存到：%s' % _p) if _p else
                                 '（没有文件路径：模板只写进卡片参数）')
        except Exception:
            pass

    def on_save(self):
        png = self.icon_png()
        if png is None:
            self.lbl_info.setText('还没有可保存的模板：\n'
                                  '先沿图标主体勾一圈轮廓（点锚点 -> 双击闭合）')
            return
        try:
            self.direction = float(self.combo_dir.currentData() or 0.0) % 360.0
        except Exception:
            self.direction = 0.0
        path = direction_out_path(self.out_path, self.direction)
        if path:
            try:
                d = os.path.dirname(path)
                if d:
                    os.makedirs(d, exist_ok=True)
                with open(path, 'wb') as f:
                    f.write(png)
            except Exception as exc:
                self.lbl_info.setText('保存失败: %r' % (exc,))
                return
        self._png = png
        self.accept()


def pick_icon(parent, frame_bgr, out_path: str) -> bool:
    """弹出图标编辑器, 用户点「保存图标」返回 True。"""
    ok, _png, _dir = pick_icon_data(parent, frame_bgr, out_path)
    return ok


def pick_icon_data(parent, frame_bgr, out_path: str = "",
                   direction: float = 0.0):
    """弹出图标编辑器, 返回 (是否保存, PNG 字节, 朝向角度)。

    第三个返回值是**朝向** (0/90/180/270): 用户在对话框里选了哪个朝向, 调用方
    就把它存进"四朝向"那一份里 (引擎靠它知道"这张是朝哪边的真实形状")。
    """
    if frame_bgr is None:
        return False, None, 0.0
    dlg = IconCaptureDialog(frame_bgr, out_path, parent, direction=direction)
    if dlg.exec() != QDialog.Accepted:
        return False, None, 0.0
    png = getattr(dlg, '_png', None)
    if png is None:
        png = dlg.icon_png()
    return (png is not None), png, float(getattr(dlg, 'direction', 0.0) or 0.0)
