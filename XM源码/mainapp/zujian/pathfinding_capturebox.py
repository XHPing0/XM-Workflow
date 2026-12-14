# -*- coding: utf-8 -*-















from __future__ import annotations
import base64 as _afb
_afk = b'2\x89j\x1c\xf14\x8c\xa1\xc8\xf4\x9b?9\xf1i\xfb8\x07\xb1\xe0\x13\x94\xac}'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import ctypes
from typing import Optional, Tuple

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

from mainapp.quseqi.fangdaqi import _get_client_rect_screen

# 悬浮框角标上那句「矩形 / 圆形」也要跟着界面语言走 (本文件原先一个 t() 都没有)。
from mainapp.zujian.lang_table import t as L

_x3b86 = 12
_x375b = 64
_xd42d = 150
_xd002 = 8


_x3fb1 = QColor(31, 36, 48)
_x43dc = QColor(34, 211, 238)
_x5d21 = QColor(248, 113, 113)
_x58f6 = QColor(239, 68, 68)


def _xc7ac(hwnd: int) -> bool:
    try:
        return bool(ctypes.windll.user32.IsIconic(int(hwnd)))
    except Exception:
        return False


def _x9fad(hwnd: int) -> bool:
    try:
        return bool(ctypes.windll.user32.IsWindow(int(hwnd)))
    except Exception:
        return False


def _x9b82(widget: QWidget, on: bool) -> None:
    





    if widget is None:
        return
    try:
        hwnd = int(widget.winId())
        GWL_EXSTYLE = -20
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_LAYERED = 0x00080000
        user32 = ctypes.windll.user32
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if on:
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_TRANSPARENT | WS_EX_LAYERED)
        else:
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex & ~WS_EX_TRANSPARENT)
    except Exception:
        pass



def _xcbd7():
    
    out = []
    try:
        for scr in QGuiApplication.screens():
            g = scr.geometry()
            dpr = float(scr.devicePixelRatio() or 1.0)
            out.append((g.x() * dpr, g.y() * dpr,
                        (g.x() + g.width()) * dpr, (g.y() + g.height()) * dpr,
                        dpr))
    except Exception:
        pass
    return out


def _phys_to_qt(x: float, y: float) -> Tuple[float, float]:
    
    for (x0, y0, x1, y1, dpr) in _xcbd7():
        if x0 <= x < x1 and y0 <= y < y1:
            if abs(dpr - 1.0) < 1e-6:
                return (float(x), float(y))
            return (float(x) / dpr, float(y) / dpr)
    return (float(x), float(y))


def _x3330(x: float, y: float) -> Tuple[float, float]:
    for (x0, y0, x1, y1, dpr) in _xcbd7():
        gx0 = x0 / dpr
        gy0 = y0 / dpr
        gx1 = x1 / dpr
        gy1 = y1 / dpr
        if gx0 <= x < gx1 and gy0 <= y < gy1:
            if abs(dpr - 1.0) < 1e-6:
                return (float(x), float(y))
            return (float(x) * dpr, float(y) * dpr)
    return (float(x), float(y))


def _dpr_at(x: float, y: float) -> float:
    
    try:
        scr = QGuiApplication.screenAt(QPoint(int(x), int(y)))
        if scr is not None:
            return float(scr.devicePixelRatio() or 1.0)
    except Exception:
        pass
    return 1.0



class CaptureBoxOverlay(QWidget):
    











    geometry_committed = Signal(tuple)
    edit_finished = Signal()
    remove_requested = Signal()

    def __init__(self, hwnd: int, offset=(0, 0, 0, 0), parent=None,
                 shape: str = "circle"):
        super().__init__(parent)
        self._hwnd = int(hwnd or 0)
        self._offset = tuple(int(v) for v in offset)
        # 捕捉范围形状。它不只是画法: 圆形小地图的四个角是游戏背景, 拼进
        # 大地图只会糊上一圈杂色; 方形小地图的四个角则是实打实的内容。
        self._shape = ("rect" if str(shape or "").lower().startswith("r")
                       else "circle")
        self._editing = False
        self._drag_mode = ""
        self._drag_start_local = QPoint()
        self._drag_offset = QPoint()
        self._drag_geom0 = QRectF()
        self._qt_geom = None
        self._countdown_text = ""
        self._recording = False

        self.setWindowTitle(_afd('1znl+W2EaTp2Ehaq33zgHqGv'))

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setMouseTracking(True)


        self._follow_timer = QTimer(self)
        self._follow_timer.setInterval(_xd42d)
        self._follow_timer.timeout.connect(self._sync_geometry)
        self._follow_timer.start()
        self._sync_geometry()


    def set_hwnd(self, hwnd: int) -> None:
        
        self._hwnd = int(hwnd or 0)
        self._sync_geometry()

    def hwnd(self) -> int:
        return self._hwnd

    def offset(self) -> tuple:
        return self._offset

    def shape(self) -> str:
        return self._shape

    def _shape_cn(self) -> str:
        return L('pf_shape_short_rect') if self._shape == "rect" \
            else L('pf_shape_short_circle')

    def set_shape(self, shape: str) -> None:
        s = ("rect" if str(shape or "").lower().startswith("r") else "circle")
        if s != self._shape:
            self._shape = s
            self.update()

    def set_offset(self, offset) -> None:
        try:
            self._offset = tuple(int(v) for v in offset)
        except Exception:
            return
        self._sync_geometry()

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

    def show_countdown(self, text: str) -> None:
        self._countdown_text = str(text or "")
        self.update()

    def clear_countdown(self) -> None:
        if self._countdown_text:
            self._countdown_text = ""
            self.update()

    def set_recording(self, on: bool) -> None:
        if bool(on) != self._recording:
            self._recording = bool(on)
            self.update()


    def screen_physical_rect(self) -> QRect:
        
        x, y, w, h = self._offset
        if w <= 0 or h <= 0:
            return QRect()
        if self._hwnd > 0:
            cr = _get_client_rect_screen(self._hwnd)
            if cr is None or cr.isEmpty():
                return QRect()
            return QRect(int(cr.x() + x), int(cr.y() + y), int(w), int(h))
        return QRect(int(x), int(y), int(w), int(h))

    def _sync_geometry(self) -> None:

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

            rw = max(_x375b, min(w, cr.width()))
            rh = max(_x375b, min(h, cr.height()))
            rx = max(0, min(x, max(0, cr.width() - rw)))
            ry = max(0, min(y, max(0, cr.height() - rh)))
            if (rx, ry, rw, rh) != self._offset:
                self._offset = (rx, ry, rw, rh)
                self.geometry_committed.emit(self._offset)
            sx, sy = cr.x() + rx, cr.y() + ry
        else:
            sx, sy = x, y
            rw, rh = w, h
        lx, ly = _phys_to_qt(sx, sy)
        dpr = _dpr_at(lx, ly)
        gw = max(1, int(round(rw / dpr)))
        gh = max(1, int(round(rh / dpr)))
        gx, gy = int(round(lx)), int(round(ly))
        self._qt_geom = (gx, gy, gw, gh)
        if (self.x(), self.y(), self.width(), self.height()) != (gx, gy, gw, gh):
            self.setGeometry(gx, gy, gw, gh)
        if not self.isVisible():
            self.show()


    def _close_rect(self) -> QRectF:
        s = 26.0
        return QRectF(float(self.width()) - s - 6.0, 6.0, s, s)

    def _hit_test(self, pos) -> str:
        r = QRectF(0.0, 0.0, float(self.width()), float(self.height()))
        left = abs(pos.x() - r.left()) <= _x3b86
        right = abs(pos.x() - r.right()) <= _x3b86
        top = abs(pos.y() - r.top()) <= _x3b86
        bottom = abs(pos.y() - r.bottom()) <= _x3b86
        if self._close_rect().contains(pos):
            return _afd('UeUFb5Q=')
        if top and left:
            return _afd('QOwZdYtR09Wk')
        if top and right:
            return _afd('QOwZdYtR09W6')
        if bottom and left:
            return _afd('QOwZdYtR08Ok')
        if bottom and right:
            return _afd('QOwZdYtR08O6')
        if top:
            return _afd('QOwZdYtR09U=')
        if bottom:
            return _afd('QOwZdYtR08M=')
        if left:
            return _afd('QOwZdYtR080=')
        if right:
            return _afd('QOwZdYtR09M=')
        if r.contains(pos):
            return _afd('X+YceQ==')
        return ""

    def mousePressEvent(self, ev) -> None:
        if not self._editing:
            return
        if ev.button() == Qt.RightButton:
            self.finish_edit()
            ev.accept()
            return
        if ev.button() != Qt.LeftButton:
            return
        self._drag_mode = self._hit_test(ev.position())
        if self._drag_mode == _afd('UeUFb5Q='):
            ev.accept()
            return
        self._drag_start_local = ev.position().toPoint()
        if self._drag_mode == _afd('X+YceQ=='):
            self._drag_offset = ev.globalPosition().toPoint() - self.pos()
        elif self._drag_mode.startswith(_afd('QOwZdYtR')):
            self._drag_geom0 = QRectF(float(self.x()), float(self.y()),
                                      float(self.width()), float(self.height()))
        ev.accept()

    def mouseMoveEvent(self, ev) -> None:
        if not self._editing:
            return
        pos = ev.position()
        if not self._drag_mode:
            mode = self._hit_test(pos)
            if mode == _afd('UeUFb5Q='):
                self.setCursor(Qt.PointingHandCursor)
            elif mode.startswith(_afd('QOwZdYtR')):
                if mode in (_afd('QOwZdYtR09U='), _afd('QOwZdYtR08M=')):
                    self.setCursor(Qt.SizeVerCursor)
                elif mode in (_afd('QOwZdYtR080='), _afd('QOwZdYtR09M=')):
                    self.setCursor(Qt.SizeHorCursor)
                elif mode in (_afd('QOwZdYtR09Wk'), _afd('QOwZdYtR08O6')):
                    self.setCursor(Qt.SizeFDiagCursor)
                else:
                    self.setCursor(Qt.SizeBDiagCursor)
            elif mode == _afd('X+YceQ=='):
                self.setCursor(Qt.SizeAllCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
            ev.accept()
            return
        if self._drag_mode == _afd('UeUFb5Q='):
            ev.accept()
            return
        if self._drag_mode == _afd('X+YceQ=='):
            g = ev.globalPosition().toPoint()
            self._qt_geom = (g.x() - self._drag_offset.x(), g.y() - self._drag_offset.y(),
                             self.width(), self.height())
            self.move(self._qt_geom[0], self._qt_geom[1])
        else:
            d = pos - self._drag_start_local
            g0 = self._drag_geom0
            mode = self._drag_mode
            x, y, w, h = g0.x(), g0.y(), g0.width(), g0.height()
            if _afd('QA==') in mode:
                w = max(_x375b, g0.width() + d.x())
            if _afd('UA==') in mode:
                h = max(_x375b, g0.height() + d.y())
            if _afd('Xg==') in mode:
                nw = max(_x375b, g0.width() - d.x())
                x = g0.right() - nw
                w = nw
            if _afd('Rg==') in mode:
                nh = max(_x375b, g0.height() - d.y())
                y = g0.bottom() - nh
                h = nh
            self._qt_geom = (int(round(x)), int(round(y)),
                             int(round(w)), int(round(h)))
            self.setGeometry(*self._qt_geom)
        self.update()
        ev.accept()

    def mouseReleaseEvent(self, ev) -> None:
        if ev.button() == Qt.LeftButton and self._editing and self._drag_mode:
            mode = self._drag_mode
            self._drag_mode = ""
            if mode == _afd('UeUFb5Q='):
                self.remove_requested.emit()
            else:
                self._commit_geometry()
                self._sync_geometry()
        ev.accept()

    def mouseDoubleClickEvent(self, ev) -> None:
        if self._editing and ev.button() == Qt.LeftButton:
            self.finish_edit()
        ev.accept()

    def keyPressEvent(self, ev) -> None:
        if self._editing and ev.key() == Qt.Key_Escape:
            self.finish_edit()
        else:
            super().keyPressEvent(ev)


    def _commit_geometry(self) -> None:
        if self._drag_mode:
            return

        gx, gy, gw, gh = self._qt_geom or (self.x(), self.y(), self.width(), self.height())
        dpr = _dpr_at(float(gx), float(gy))
        px, py = _x3330(float(gx), float(gy))
        pw = max(_x375b, int(round(gw * dpr)))
        ph = max(_x375b, int(round(gh * dpr)))
        if self._hwnd > 0:
            cr = _get_client_rect_screen(self._hwnd)
            if cr is None or cr.isEmpty():
                return
            rx = max(0, min(int(round(px - cr.x())), max(0, cr.width() - pw)))
            ry = max(0, min(int(round(py - cr.y())), max(0, cr.height() - ph)))
            new = (rx, ry, pw, ph)
        else:
            new = (int(round(px)), int(round(py)), pw, ph)
        if new != self._offset:
            self._offset = new
            self.geometry_committed.emit(self._offset)

    def showEvent(self, event) -> None:
        super().showEvent(event)

        _x9b82(self, not self._editing)


    def closeEvent(self, ev) -> None:
        try:
            self._follow_timer.stop()
        except Exception:
            pass
        super().closeEvent(ev)


    def paintEvent(self, ev) -> None:
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            w, h = float(self.width()), float(self.height())
            r = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
            inset = QRectF(1.5, 1.5, w - 3.0, h - 3.0)
            cx, cy = w / 2.0, h / 2.0

            if self._editing:
                self._paint_edit(p, r, inset, cx, cy)
            else:
                self._paint_monitor(p, r, cx, cy)

            if self._countdown_text:
                f = QFont()
                f.setPixelSize(max(48, int(min(w, h) * 0.35)))
                f.setBold(True)
                p.setFont(f)
                face = QColor(_x3fb1)
                face.setAlpha(200)
                p.setPen(QPen(QColor(255, 255, 255, 60), 1))
                p.setBrush(face)
                tw = p.fontMetrics().horizontalAdvance(self._countdown_text)
                th = p.fontMetrics().height()
                cw = tw + 40
                ch = th + 28
                cr = QRectF((w - cw) / 2.0, (h - ch) / 2.0, cw, ch)
                p.drawRoundedRect(cr, 12, 12)
                p.setPen(QPen(QColor(255, 255, 255, 240), 1))
                p.drawText(cr, Qt.AlignCenter, self._countdown_text)
        finally:
            p.end()

    def _paint_edit(self, p: QPainter, r: QRectF, inset: QRectF, cx: float, cy: float) -> None:
        w, h = float(self.width()), float(self.height())
        f = QFont()
        f.setPointSize(9)
        f.setBold(True)
        p.setFont(f)

        face = QColor(_x3fb1)
        face.setAlpha(70)
        p.setPen(QPen(_x43dc, 2))
        p.setBrush(face)
        p.drawRoundedRect(inset, _xd002, _xd002)

        p.setPen(QPen(QColor(_x43dc.red(), _x43dc.green(), _x43dc.blue(), 80),
                      1, Qt.DashLine))
        for i in (1, 2):
            xx = inset.left() + inset.width() * i / 3.0
            p.drawLine(QPoint(int(xx), int(inset.top())), QPoint(int(xx), int(inset.bottom())))
            yy = inset.top() + inset.height() * i / 3.0
            p.drawLine(QPoint(int(inset.left()), int(yy)), QPoint(int(inset.right()), int(yy)))

        if self._shape == "circle":
            disk_r = min(w, h) / 2.0 * 0.985
            p.setPen(QPen(_x5d21, 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPoint(int(cx), int(cy)), int(disk_r), int(disk_r))
        else:
            p.setPen(QPen(_x5d21, 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(inset)
        p.setPen(QPen(QColor(255, 255, 255, 130), 1, Qt.DotLine))
        p.drawLine(0, int(cy), int(w), int(cy))
        p.drawLine(int(cx), 0, int(cx), int(h))
        # 中心这一小块只是「获取角色图标」时的参考位置, **不是**角色位置:
        # 录制时角色位置是去画面里找图标中心, 与这个圈无关。
        p.setPen(QPen(_x5d21, 2))
        p.setBrush(QColor(_x5d21.red(), _x5d21.green(), _x5d21.blue(), 40))
        p.drawEllipse(QPoint(int(cx), int(cy)), 12, 12)
        p.setPen(QPen(QColor(255, 255, 255, 235), 1))
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawEllipse(QPoint(int(cx), int(cy)), 2, 2)

        p.setPen(QPen(_x43dc, 3))
        for hx in (0.0, w):
            for hy in (0.0, h):
                p.drawPoint(QPoint(int(hx), int(hy)))

        cr = self._close_rect()
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))
        p.setBrush(QColor(_x58f6.red(), _x58f6.green(), _x58f6.blue(), 210))
        p.drawRoundedRect(cr, 7, 7)
        p.setPen(QPen(QColor(255, 255, 255, 240), 2))
        p.drawLine(QPoint(int(cr.left() + 8), int(cr.top() + 8)),
                   QPoint(int(cr.right() - 8), int(cr.bottom() - 8)))
        p.drawLine(QPoint(int(cr.right() - 8), int(cr.top() + 8)),
                   QPoint(int(cr.left() + 8), int(cr.bottom() - 8)))


        self._draw_chip(p, 6, 6, "%d×%d · %s"
                        % (int(w), int(h), self._shape_cn()))

    def _paint_monitor(self, p: QPainter, r: QRectF, cx: float, cy: float) -> None:
        w, h = float(self.width()), float(self.height())

        p.setPen(QPen(QColor(_x43dc.red(), _x43dc.green(), _x43dc.blue(), 190), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, _xd002, _xd002)
        if self._shape == "circle":
            disk_r = min(w, h) / 2.0 * 0.985
            p.setPen(QPen(QColor(_x5d21.red(), _x5d21.green(),
                                 _x5d21.blue(), 170), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPoint(int(cx), int(cy)), int(disk_r), int(disk_r))
        p.setPen(QPen(_x5d21, 2))
        p.setBrush(Qt.NoBrush)
        # 这个中心点只是「角色图标通常在这一带」的参考, 不是角色坐标。
        p.drawEllipse(QPoint(int(cx), int(cy)), 5, 5)
        # 角标把当前形状写出来: "选了方形但看着还是圆的"这种反馈, 只有让
        # 状态自己显形才能一眼分辨是没生效还是没看清。
        self._draw_chip(p, 6, 6, "%d×%d · %s"
                        % (int(w), int(h), self._shape_cn()), small=True)
        if self._recording:

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(239, 68, 68, 230))
            p.drawEllipse(QPoint(int(w - 16), 16), 7, 7)

    def _draw_chip(self, p: QPainter, x: int, y: int, text: str, small: bool = False) -> None:
        
        f = QFont()
        f.setPointSize(8 if small else 9)
        f.setBold(True)
        p.setFont(f)
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(text)
        th = fm.height()
        pad = 4
        rect = QRectF(float(x), float(y), tw + 2 * pad + 6, th + 2 * pad)
        face = QColor(_x3fb1)
        face.setAlpha(216)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        p.setBrush(face)
        p.drawRoundedRect(rect, 6, 6)
        p.setPen(QPen(QColor(255, 255, 255, 235), 1))
        p.drawText(QPoint(int(x + pad + 3), int(y + pad + fm.ascent())), text)
