"""Interactive frozen frames. All geometry is in original, half-open client pixels."""
from math import ceil, floor

from PySide6.QtCore import Qt, QEvent, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QWidget

from .fusion_style import font

BLUE = "#24c9ff"
PURPLE = "#bc91ff"
ORANGE = "#ffb744"
HANDLES = ("nw", "ne", "sw", "se", "n", "s", "w", "e")
CURSORS = dict(nw=Qt.SizeFDiagCursor, se=Qt.SizeFDiagCursor, ne=Qt.SizeBDiagCursor,
               sw=Qt.SizeBDiagCursor, n=Qt.SizeVerCursor, s=Qt.SizeVerCursor,
               e=Qt.SizeHorCursor, w=Qt.SizeHorCursor, move=Qt.SizeAllCursor, pan=Qt.OpenHandCursor)
STEPS = (.125, .25, .5, .75, 1., 1.25, 1.5, 2., 3., 4., 6., 8., 12., 16., 24., 32.)
WHEEL_FACTOR = 1.05
ARROWS = {Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1), Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0)}


def clamp(n, low, high):
    return max(low, min(n, high))


def contains(bounds, rect):
    if not bounds or not rect:
        return False
    l, t, w, h = bounds
    x, y, width, height = rect
    return (width > 0 and height > 0 and l <= x and t <= y
            and x + width <= l + w and y + height <= t + h)


def shift(rect, bounds, grip, dx, dy):
    """Translate a whole selection or just the edges controlled by one handle."""
    x, y, w, h = rect
    a, b, u, v = bounds
    if grip == "move":
        return (clamp(x + dx, a, a + u - w), clamp(y + dy, b, b + v - h), w, h)
    right, bottom = x + w, y + h
    if "w" in grip:
        x = clamp(x + dx, a, right - 1)
    if "e" in grip:
        right = clamp(right + dx, x + 1, a + u)
    if "n" in grip:
        y = clamp(y + dy, b, bottom - 1)
    if "s" in grip:
        bottom = clamp(bottom + dy, y + 1, b + v)
    return x, y, right-x, bottom-y


def handle_xy(rect, grip, *, pixel=False):
    x, y, w, h = rect
    return (x if "w" in grip else x+w-int(pixel) if "e" in grip else x+w//2,
            y if "n" in grip else y+h-int(pixel) if "s" in grip else y+h//2)


class PixelView(QWidget):
    """A zoomable original-pixel view. Preview paint operations never touch a source sample."""
    picked = Signal(object)
    clicked = Signal(object)
    nudged = Signal(object)
    editing = Signal()
    preview = Signal(object)
    drag_cancelled = Signal()
    magnification = Signal()
    accepted = Signal()
    cancelled = Signal()
    warning = Signal(str)

    def __init__(self, parent, empty="选择绑定窗口、本地图片或历史画面"):
        super().__init__(parent)
        self.empty = empty
        self.image = QImage()
        self.bounds = ()
        self.origin = (0, 0)
        self.boxes = []
        self.points = []
        self.mode = "area"
        self.region = self.point = ()
        self.grip = "move"
        self.drag = None
        self.space = False
        self.modifier = None
        self.zoom = 0.   # zero is fit, positive numbers are physical display pixels per original pixel
        self.pan = QPointF()
        self.loupe = None
        self.anchor = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setContextMenuPolicy(Qt.PreventContextMenu)
        self.setAccessibleName("原图选区。滚轮缩放，右键、中键或空格加左键平移，Ctrl 放大，Alt 缩小，方向键微调")
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setMinimumSize(1, 1)
        self.pointer()

    def show_frame(self, frame, area, bounds=None, *, reset=False):
        area = tuple(area)
        if reset or (*self.origin, self.image.width(), self.image.height()) != area:
            self.zoom = 0.
            self.pan = QPointF()
            self.grip = "move"
            self.anchor = self.loupe = None
        self.bounds = tuple(bounds or area)
        self.origin = area[:2]
        self.image = frame.image if area == tuple(frame.rect) else frame.crop(area)
        self.update()
        self.magnification.emit()

    def set_mode(self, mode, rect=(), point=()):
        self.mode = mode
        self.drag = self.loupe = None
        self.region = tuple(rect) if mode in ("area", "template") and contains(self.bounds, rect) else ()
        self.point = tuple(point) if point and contains(self.bounds, (*point, 1, 1)) else ()
        self.grip = "move"
        self.pointer()
        self.update()

    def fit_zoom(self):
        fit = min(self.width()/self.image.width(), self.height()/self.image.height())
        return min(STEPS[-1], fit*self.devicePixelRatioF())

    def minimum_zoom(self):
        return clamp(self.fit_zoom()/2, .01, STEPS[0])

    def ratio(self):
        if self.image.isNull():
            return 1.
        return (self.zoom or self.fit_zoom()) / self.devicePixelRatioF()

    def target(self):
        r = self.ratio()
        box = QRectF(0, 0, self.image.width()*r, self.image.height()*r)
        box.moveCenter(QRectF(self.rect()).center()+self.pan)
        return box

    def display_rect(self, area):
        x, y, w, h = area
        dst, z = self.target(), self.ratio()
        return QRectF(dst.x()+(x-self.origin[0])*z, dst.y()+(y-self.origin[1])*z, w*z, h*z)

    def local(self, pos, clamp=False):
        """Sample the pixel under the pointer. For rectangle endpoints use exact grid lines."""
        if self.image.isNull():
            return None
        dst, z = self.target(), self.ratio()
        off = (pos - dst.topLeft()) / z
        if clamp:
            return (self.origin[0] + min(self.image.width(), max(0, round(off.x()))),
                    self.origin[1] + min(self.image.height(), max(0, round(off.y()))))
        x, y = floor(off.x()+1e-8), floor(off.y()+1e-8)
        if 0 <= x < self.image.width() and 0 <= y < self.image.height():
            return x+self.origin[0], y+self.origin[1]

    def _limit(self):
        dst = self.target()
        self.pan = QPointF(clamp(self.pan.x(), -self.width()/2-dst.width()/2+24, self.width()/2+dst.width()/2-24),
                           clamp(self.pan.y(), -self.height()/2-dst.height()/2+24, self.height()/2+dst.height()/2-24))

    def change_zoom(self, value, anchor=None):
        if self.image.isNull():
            return
        if not value:
            self.zoom = 0.
            self.pan = QPointF()
        else:
            before = self.target()
            z = self.ratio()
            if anchor is None or not before.contains(anchor):
                if self.point:
                    anchor = self.display_rect((*self.point, 1, 1)).center()
                elif self.region:
                    anchor = self.display_rect(self.region).center()
                else:
                    anchor = QRectF(self.rect()).center()
            self.zoom = clamp(float(value), min(.01, z*self.devicePixelRatioF()), STEPS[-1])
            self.pan += anchor - self.target().topLeft() - (anchor-before.topLeft()) * (self.ratio()/z)
            self._limit()
        self.magnification.emit()
        self.update()

    def step_zoom(self, up, anchor=None):
        if self.drag or self.image.isNull():
            return
        stops = sorted(set((*STEPS, self.fit_zoom(), self.minimum_zoom())))
        old = self.zoom or self.fit_zoom()
        if up:
            new = next((v for v in stops if v>old+1e-5),stops[-1])
        else:
            new = next((v for v in reversed(stops) if v<old-1e-5),old)
        self.change_zoom(new, anchor)

    def wheelEvent(self, e):
        self.modifier = None
        e.accept()
        delta = e.angleDelta().y() or e.pixelDelta().y()
        if not delta or self.drag or self.image.isNull():
            return
        # Keep fractional wheel ticks. Only buttons and keys jump between presets.
        ticks = clamp(delta/120., -3., 3.)
        old = self.zoom or self.fit_zoom()
        # Closing the side panel can raise the fit-based minimum above the current zoom.
        new = clamp(old * WHEEL_FACTOR**ticks, min(old, self.minimum_zoom()), STEPS[-1])
        if new != old:
            self.change_zoom(new, e.position())

    def handles(self):
        if not self.region:
            return
        rect = self.display_rect(self.region)
        for g in HANDLES:
            if len(g) == 1 and (rect.width() if g in ("n", "s") else rect.height()) < 28:
                continue
            p = QPointF(rect.left() if "w" in g else rect.right() if "e" in g else rect.center().x(),
                        rect.top() if "n" in g else rect.bottom() if "s" in g else rect.center().y())
            yield g, p

    def hit(self, pos):
        if self.space or self.mode == "view":
            return "pan"
        if self.mode in ("point", "color"):
            return "point"
        if self.region:
            d, grip = min((((p-pos).manhattanLength(), h) for h,p in self.handles()), default=(99,""))
            if d <= 11:
                return grip
            if self.region != self.bounds and self.display_rect(self.region).contains(pos):
                return "move"
        return "new"

    def pointer(self, pos=None):
        if self.drag:
            act = self.drag[0]
        elif pos is not None:
            act = self.hit(pos)
        else:
            act = "pan" if self.space or self.mode == "view" else "new"
        self.setCursor(Qt.ClosedHandCursor if self.drag and act=="pan" else CURSORS.get(act, Qt.CrossCursor))

    def mousePressEvent(self, e):
        if self.drag or self.image.isNull() or e.button() not in (Qt.LeftButton, Qt.MiddleButton, Qt.RightButton):
            return
        self.modifier = None
        self.setFocus()
        pos = self.anchor = e.position()
        act = self.hit(pos) if e.button()==Qt.LeftButton else "pan"
        if act=="move" and e.modifiers() & Qt.ShiftModifier:
            act="new"
        pt = self.local(pos)
        if act not in HANDLES and act!="pan" and (not pt or not contains(self.bounds, (*pt, 1, 1))):
            self.warning.emit("请在捕获范围内操作")
            return
        self.drag = (act, pos, self.region, self.pan, self.point, self.grip, e.button())
        if act=="pan":
            self.loupe = None
        else:
            self.editing.emit()
            self.grip = act if act in HANDLES else "move"
            if act=="point":
                self.point = pt
                self.preview.emit((*pt,1,1))
            self.loupe = self.active_pixel() if act in HANDLES else pt
        self.pointer(pos)
        self.update()

    def active_pixel(self):
        if self.point:
            return self.point
        if self.region:
            return self.region[:2] if self.grip=="move" else handle_xy(self.region,self.grip,pixel=True)

    def _edge(self, pos):
        l,t,w,h = self.bounds
        x,y = self.local(pos, True)
        return clamp(x,l,l+w), clamp(y,t,t+h)

    def mouseMoveEvent(self, e):
        pos = self.anchor = e.position()
        self.pointer(pos)
        if not self.drag:
            self.loupe = self.local(pos) if self.mode in ("color","point") and not self.space else None
            if self.loupe and not contains(self.bounds, (*self.loupe, 1, 1)):
                self.loupe = None
            self.update()
            return
        if not e.buttons() & self.drag[-1]:
            return self.abort_drag()
        self.drag_to(pos)

    def drag_to(self, pos):
        act, start, original, pan, *_ = self.drag
        delta = pos-start
        if act=="pan":
            self.pan = pan+delta
            self._limit()
        elif act=="point":
            a,b,w,h = self.bounds
            pt = self.local(pos) or self._edge(pos)
            self.point = self.loupe = (clamp(pt[0],a,a+w-1),clamp(pt[1],b,b+h-1))
            self.preview.emit((*self.point,1,1))
        else:
            if act=="new":
                a,b = self._edge(start)
                u,v = self._edge(pos)
                if a==u or b==v:
                    self.region = original
                    self.loupe = None
                    self.drag_cancelled.emit()
                    self.update()
                    return
                self.region = (min(a,u),min(b,v),abs(u-a),abs(v-b))
                self.loupe = (u-int(u>a),v-int(v>b))
            else:
                self.region = shift(original,self.bounds,act,round(delta.x()/self.ratio()),round(delta.y()/self.ratio()))
                self.loupe = self.active_pixel()
            self.preview.emit(self.region)
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.drag or self.drag[-1]!=e.button():
            return
        act, _, original, *_ = self.drag
        self.anchor = e.position()
        self.drag_to(self.anchor)
        self.drag = None
        if act=="point":
            self.clicked.emit(self.point)
        elif act not in ("pan","point") and self.region and self.region!=original:
            self.picked.emit(self.region)
        if act not in HANDLES and act!="point":
            self.loupe = None
        self.pointer(e.position())
        self.update()

    def abort_drag(self):
        if self.drag:
            _, _, self.region, self.pan, self.point, self.grip, _ = self.drag
            self.drag = None
            self.drag_cancelled.emit()
        self.loupe = None
        self.pointer()
        self.update()

    def leaveEvent(self, e):
        if not self.drag:
            self.loupe = self.anchor = None
            self.update()

    def focusOutEvent(self, e):
        self.space = False
        self.modifier = None
        self.abort_drag()
        super().focusOutEvent(e)

    def nudge(self, dx, dy):
        if not self.bounds or self.mode=="view":
            return
        if self.point:
            self.editing.emit()
            self.point = shift((*self.point,1,1),self.bounds,"move",dx,dy)[:2]
            self.nudged.emit(self.point)
        elif self.region:
            self.editing.emit()
            rect = shift(self.region,self.bounds,self.grip,dx,dy)
            if rect!=self.region:
                self.region = rect
                self.picked.emit(rect)
        else:
            return
        self.loupe = self.active_pixel()
        if self.loupe:
            spot = self.display_rect((*self.loupe,1,1)).center()
            if not self.rect().contains(spot.toPoint()) and (self.point or self.grip!="move"):
                self.pan += QRectF(self.rect()).center()-spot
                self._limit()
        self.update()

    def event(self, e):
        if e.type()==QEvent.ShortcutOverride and e.key() not in (Qt.Key_Control,Qt.Key_Alt):
            self.modifier = None
        if e.type()==QEvent.ShortcutOverride and e.key() in (*ARROWS,Qt.Key_Space,Qt.Key_Alt,Qt.Key_Control,
                Qt.Key_Plus,Qt.Key_Equal,Qt.Key_Minus,Qt.Key_Return,Qt.Key_Enter,Qt.Key_Escape):
            if e.modifiers() & (Qt.ControlModifier|Qt.AltModifier|Qt.MetaModifier) and e.key() not in (Qt.Key_Control,Qt.Key_Alt):
                self.modifier = None
            else:
                e.accept()
                return True
        return super().event(e)

    def keyPressEvent(self, e):
        key = e.key()
        if key in (Qt.Key_Control,Qt.Key_Alt):
            if not e.isAutoRepeat():
                combo = Qt.AltModifier if key==Qt.Key_Control else Qt.ControlModifier
                self.modifier = None if self.drag or e.modifiers() & (combo|Qt.ShiftModifier|Qt.MetaModifier) else key
            return
        self.modifier = None
        if key==Qt.Key_Escape:
            if self.drag:
                self.abort_drag()
            else:
                self.cancelled.emit()
            return
        if e.modifiers() & (Qt.ControlModifier|Qt.AltModifier|Qt.MetaModifier) or self.drag:
            return super().keyPressEvent(e)
        if key in ARROWS:
            dx,dy = ARROWS[key]
            step = 10 if e.modifiers() & Qt.ShiftModifier else 1
            self.nudge(step*dx,step*dy)
        elif key==Qt.Key_Space:
            self.space=True
            self.pointer()
        elif key in (Qt.Key_Plus,Qt.Key_Equal,Qt.Key_Minus):
            self.step_zoom(key!=Qt.Key_Minus,self.anchor)
        elif key in (Qt.Key_Return,Qt.Key_Enter):
            self.accepted.emit()
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if not e.isAutoRepeat() and e.key() in (Qt.Key_Control,Qt.Key_Alt):
            if self.modifier==e.key():
                self.step_zoom(e.key()==Qt.Key_Control,self.anchor)
            self.modifier=None
        elif not e.isAutoRepeat() and e.key()==Qt.Key_Space:
            self.space=False
            self.pointer()
        else:
            super().keyReleaseEvent(e)

    def _badge(self, p, x, y, title, bg="#182b4a"):
        p.setFont(font(13,True))
        w = p.fontMetrics().horizontalAdvance(title)+16
        badge = QRectF(clamp(x,4,self.width()-w-4),clamp(y,4,self.height()-28),w,24)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(bg))
        p.drawRoundedRect(badge,6,6)
        p.setPen(Qt.white)
        p.drawText(badge,Qt.AlignCenter,title)

    def _draw_frame(self, p):
        # Crop the *paint source* first. At 32x, even an ordinary 2K image can
        # otherwise exceed QPainter's raster engine coordinate range.
        dst = self.target()
        visible = dst.intersected(QRectF(self.rect()))
        if visible.isEmpty():
            return
        z = self.ratio()
        left = max(0,floor((visible.left()-dst.left())/z))
        top = max(0,floor((visible.top()-dst.top())/z))
        right = min(self.image.width(),ceil((visible.right()-dst.left())/z))
        bottom = min(self.image.height(),ceil((visible.bottom()-dst.top())/z))
        source = QRectF(left,top,right-left,bottom-top)
        area = QRectF(dst.x()+left*z,dst.y()+top*z,source.width()*z,source.height()*z)
        p.setRenderHint(QPainter.SmoothPixmapTransform,z*self.devicePixelRatioF()<1.)
        p.drawImage(area,self.image,source)
        if self.zoom>=8.:
            p.setPen(QPen(QColor(14,27,51,50),0))
            for x in range(left,right+1):
                u=dst.x()+x*z
                p.drawLine(QPointF(u,visible.top()),QPointF(u,visible.bottom()))
            for y in range(top,bottom+1):
                v=dst.y()+y*z
                p.drawLine(QPointF(visible.left(),v),QPointF(visible.right(),v))
        if self.bounds!=(*self.origin,self.image.width(),self.image.height()):
            allowed=self.display_rect(self.bounds)
            p.save()
            p.setClipRect(visible)
            p.fillRect(QRectF(dst.topLeft(),QPointF(dst.right(),allowed.top())),QColor(13,24,52,123))
            p.fillRect(QRectF(QPointF(dst.left(),allowed.bottom()),dst.bottomRight()),QColor(13,24,52,123))
            p.fillRect(QRectF(dst.left(),allowed.top(),allowed.left()-dst.left(),allowed.height()),QColor(13,24,52,123))
            p.fillRect(QRectF(allowed.right(),allowed.top(),dst.right()-allowed.right(),allowed.height()),QColor(13,24,52,123))
            p.restore()

    def _draw_handles(self,p):
        color = PURPLE if self.mode=="template" else BLUE
        rect = self.display_rect(self.region)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(18,35,67,135),3.8))
        p.drawRect(rect)
        p.setPen(QPen(QColor(color),2.2))
        p.drawRect(rect)
        if rect.width()>64 and rect.intersects(QRectF(self.rect())):
            self._badge(p,rect.left(),rect.top()-34,f"{self.region[2]} × {self.region[3]}")
        for g,pos in self.handles():
            active=self.grip==g
            side=12 if active else 9
            box=QRectF(0,0,side,side)
            box.moveCenter(pos)
            p.setPen(QPen(QColor("white" if active else "#224061"),1.5))
            p.setBrush(QColor("#5263ff" if active else "white"))
            p.drawRoundedRect(box,1.5,1.5)

    def _marker(self,p,pt,index=None):
        pos=self.display_rect((*pt,1,1)).center()
        if not self.rect().contains(pos.toPoint()):
            return
        r=max(6,self.ratio()*.72)
        p.setBrush(Qt.NoBrush)
        for tint,w in (("#173051",4),(ORANGE,2)):
            p.setPen(QPen(QColor(tint),w))
            p.drawEllipse(pos,r,r)
            for d in (QPointF(1,0),QPointF(0,1),QPointF(-1,0),QPointF(0,-1)):
                p.drawLine(pos+d*(r+2),pos+d*(r+10))
        if index is not None:
            self._badge(p,pos.x()+12,pos.y()-30,str(index),"#8b4b11")

    def _draw_loupe(self,p):
        if not self.loupe or min(self.width(),self.height())<195:
            return
        x,y=self.loupe
        pix=self.image.pixelColor(x-self.origin[0],y-self.origin[1])
        source=self.image.copy(x-self.origin[0]-5,y-self.origin[1]-5,11,11)
        cell=12 if self.height()>460 else 10
        side=cell*11
        pos=self.display_rect((x,y,1,1)).center()
        left=14 if pos.x()>self.width()-side-60 and pos.y()<side+100 else self.width()-side-34
        p.save()
        p.translate(left,14)
        p.setBrush(QColor(10,32,64,42))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(-2,1,side+24,side+66),13,13)
        p.setBrush(Qt.white)
        p.drawRoundedRect(QRectF(0,0,side+20,side+64),12,12)
        p.translate(10,10)
        p.setRenderHint(QPainter.SmoothPixmapTransform,False)
        p.drawImage(QRectF(0,0,side,side),source)
        p.setPen(QPen(QColor(22,44,72,62),0))
        for i in range(1,11):
            p.drawLine(0,i*cell,side,i*cell)
            p.drawLine(i*cell,0,i*cell,side)
        p.setBrush(Qt.NoBrush)
        for tint,width in (("white",3),("#11223c",1)):
            p.setPen(QPen(QColor(tint),width))
            p.drawRect(QRectF(cell*5,cell*5,cell,cell))
        p.setPen(QPen(QColor("#cad6e4"),1))
        p.setBrush(pix)
        p.drawRoundedRect(QRectF(0,side+8,16,16),3,3)
        p.setPen(QColor("#243554"))
        p.setFont(font(13,True))
        p.drawText(23,side+21,pix.name().upper())
        p.setFont(font(12))
        p.drawText(0,side+41,f"RGB {pix.red()}, {pix.green()}, {pix.blue()}")
        p.restore()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.fillRect(self.rect(),QColor("#e8edf6"))
            if self.image.isNull():
                p.setPen(QColor("#52627c"))
                p.setFont(font(16))
                p.drawText(self.rect().adjusted(24,24,-24,-24),Qt.AlignCenter|Qt.TextWordWrap,self.empty)
                return
            self._draw_frame(p)
            p.setRenderHint(QPainter.Antialiasing)
            if self.region:
                self._draw_handles(p)
            for rect,label,tint in self.boxes:
                r=self.display_rect(rect)
                if not r.intersects(QRectF(self.rect())):
                    continue
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(tint),2.5))
                p.drawRect(r)
                if label:
                    self._badge(p,r.right()-66,r.top()-26,label,"#126548" if tint=="#60f8a7" else "#284366")
            for n,point in enumerate(self.points,1):
                if point!=self.point:
                    self._marker(p,point,n)
            if self.point:
                index=len(self.points) if len(self.points)>1 else None
                self._marker(p,self.point,index)
            self._draw_loupe(p)
