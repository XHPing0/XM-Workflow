"""Paint only the visible span, from immutable timeline values and cached thumbnails."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import QPainter, QPainterPath, QColor, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from .fusion_style import font, icon
from .fusion_run_feed import event_track
from .player import clock

INK = "#171927"
BLUE = "#4552fc"
TRACKS = (("film", "画面"), ("workflow", "工作流"), ("scan", "识别"),
          ("mouse", "操作"), ("triangle-alert", "异常"))


def point(x, y):
    return QPointF(float(x), float(y))


def hairline(p, x, y, ex, ey, color="#e2e6ef", weight=1):
    p.setPen(QPen(QColor(color), weight))
    p.drawLine(point(x, y), point(ex, ey))


class Tracks(QWidget):
    seek = Signal(float, object)

    def __init__(self):
        super().__init__()
        self.clip = None
        self.position = 0
        self.zoom = 1
        self.thumbs = {}
        self.scale = 1.
        self.hidden = set()
        self.marks = []
        self.symbols = [icon(i, INK, 26) for i, _ in TRACKS]
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("拖动回看，点击各轨标记定位事件。历史画面只读。")
        self.setAccessibleName("录制时间轴")

    def config(self):
        visible = [i for i in range(len(TRACKS)) if i not in self.hidden]
        left = int(143 * self.scale)
        width = max(1, self.width() - left - 23 * self.scale)
        unit = self.height() / (48 + sum(66 if i == 0 else 39 for i in visible) + 15)
        return visible, left, width, unit

    def bounds(self):
        if not self.clip:
            return 0, 1000
        first, last = self.clip.start, self.clip.end
        length = max(1, (last - first) / self.zoom)
        start = max(first, min(last-length, self.position - length / 2))
        return start, length

    def thumbnail_points(self):
        if not self.clip or not self.clip.frames or 0 in self.hidden:
            return []
        _, x, w, dy = self.config()
        n = min(24, max(1, round(w/max(44, 88*dy))))
        start, span = self.bounds()
        return [self.clip.image_at(start + span*(i+.5)/n) for i in range(n)]

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or not self.clip:
            return
        x, y = event.position().x(), event.position().y()
        hit = next((r for rect, r in reversed(self.marks) if rect.contains(point(x,y))), None)
        if hit:
            self.seek.emit(hit["t_ms"], hit)
        else:
            self._drag(x)

    def _drag(self, x):
        _, left, width, _ = self.config()
        start, span = self.bounds()
        if x >= left-6:
            self.seek.emit(start+span*max(0,min(1,(x-left)/width)), None)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton and self.clip:
            self._drag(event.position().x())

    def set_clip(self, clip):
        self.clip = clip
        self.marks.clear()
        self.spans = {}
        if clip:
            for row in clip.events:
                k = row.get("invocation_id")
                if k and row["kind"] == "node_finished":
                    self.spans[k] = row["t_ms"]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            self.draw(p)
        finally:
            p.end()

    def draw(self, p):
        self.marks.clear()
        s = self.scale
        visible, x, w, dy = self.config()
        t0, span = self.bounds()
        def px(t):
            return x+(t-t0)*w/span
        def inside(t):
            return max(x,min(x+w,px(t)))
        y = 42*dy
        hairline(p, 0, 0, self.width(), 0)
        hairline(p, x, y, x+w, y, "#646977")
        p.setFont(font(max(11,int(18*s))))
        # Even tick spacing adapts to the available width and zoom.
        count = max(2, min(4, int(w/(130*s))))
        for i in range(5*count+1):
            tx = x+w*i/(5*count)
            major = i % 5 == 0
            hairline(p, tx, y - (11 if major else 6)*dy, tx, y, "#474e61")
            if major:
                text = clock(t0 + span*i/(count*5))
                if span >= 8000:
                    text = text.split(".")[0]
                length = p.fontMetrics().horizontalAdvance(text)+3
                left = min(self.width()-length-2,tx-length/2)
                p.setPen(QColor(INK))
                p.drawText(QRectF(left,2*dy,length,26*dy), Qt.AlignCenter,text)
        y += 8*dy
        bands = {}
        for i in visible:
            h = (66 if i == 0 else 39)*dy
            bands[i] = (y,h)
            icon_size = int(25*s)
            self.symbols[i].paint(p, int(8*s),int(y+h/2-icon_size/2),icon_size,icon_size)
            p.setPen(QColor(INK))
            p.setFont(font(int(19*s),True))
            p.drawText(QRectF(51*s,y,x-57*s,h),Qt.AlignVCenter|Qt.AlignLeft,TRACKS[i][1])
            hairline(p,0,y+h,self.width(),y+h)
            y += h
        hairline(p, x-14*s, 62*dy,x-14*s,y)
        if not self.clip:
            return
        points = self.thumbnail_points()
        for k, f in enumerate(points):
            by, bh = bands[0]
            dst = QRectF(x+k*w/len(points), by+10*dy, w/len(points)-1, bh-17*dy)
            p.save()
            path = QPainterPath()
            path.addRoundedRect(dst,5,5)
            p.setClipPath(path)
            p.fillRect(dst,QColor("#e7eaf1"))
            img = self.thumbs.get(f)
            if img and not img.isNull():
                # Fill the filmstrip cell without changing image aspect ratio.
                factor = min(img.width()/dst.width(),img.height()/max(1,dst.height()))
                crop = QRectF(0,0,dst.width()*factor,dst.height()*factor)
                crop.moveCenter(point(img.width()/2,img.height()/2))
                p.drawImage(dst,img,crop)
            p.restore()
        p.setFont(font(int(17*s)))
        for row in self.clip.events:
            kind = row["kind"]
            track = event_track(row)
            if kind == "node_started":
                lane = 1
            elif track == "recognition":
                lane = 2
            elif track in ("action", "mouse", "keyboard"):
                lane = 3
            elif track in ("incident","marker","gap"):
                lane = 4
            else:
                continue
            if lane not in bands:
                continue
            y, h = bands[lane]
            t = row["t_ms"]
            until = self.spans.get(row.get("invocation_id"),self.clip.end) if lane == 1 else (row.get("end_ms") or t)
            if until < t0 or t > t0 + span:
                continue
            x0, cy = inside(t), y+h/2
            p.setPen(Qt.NoPen)
            if lane < 3:
                length = min(x+w-x0+2,max(6*s,inside(until)-x0-2*s))
                height = h*(.78 if lane==1 else .34)
                rect = QRectF(x0,cy-height/2,length,height)
                p.setBrush(QColor("#cfd6ff" if lane==1 else "#6adca3"))
                p.drawRoundedRect(rect,6,6)
                if lane == 1 and length>24*s:
                    label = row.get("details",{}).get("node_type") or str(row.get("node_id") or "执行")
                    p.setPen(QColor(INK))
                    p.drawText(rect,Qt.AlignCenter,p.fontMetrics().elidedText(str(label),Qt.ElideRight,max(1,int(length-4))))
                self.marks.append((rect.adjusted(-2,-4,2,4),row))
            else:
                r = 7*s
                if lane==3:
                    p.setBrush(QColor("#90a0ff"))
                    p.drawEllipse(point(x0,cy),r,r)
                else:
                    p.setBrush(QColor("#da9531" if track=="gap" else "#fb5c6c"))
                    p.drawPolygon(QPolygonF([point(x0,cy-r),point(x0+r,cy),point(x0,cy+r),point(x0-r,cy)]))
                self.marks.append((QRectF(x0-10,cy-10,20,20), row))
        cx = inside(self.position)
        hairline(p,cx,42*dy,cx,self.height()-8*dy,BLUE,2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(BLUE))
        p.drawPolygon(QPolygonF([point(cx-10*s,28*dy),point(cx+10*s,28*dy),point(cx,44*dy)]))
