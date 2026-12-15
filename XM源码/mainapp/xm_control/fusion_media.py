"""Local recording transport and time fields, shared by clips and demonstration captions."""
from bisect import bisect_left, bisect_right

import math
import re
import time
from PySide6.QtCore import Qt, QObject,QTimer, Signal,QRectF,QPointF
from PySide6.QtGui import QColor,QPainter,QPen,QPainterPath
from PySide6.QtWidgets import QLineEdit,QWidget
from .fusion_kit import ACCENT,INK,MUTED,font
from .fusion_capture import Job
from .player import clock, nearest
from .narration import Playback,chunks
from .timeline import recording_frame


def parse(text):
    found=re.fullmatch(r"(?:(\d{1,7}):)?(\d{1,7})(?:[.](\d{1,6}))?",text.strip())
    if not found:
        raise ValueError("请使用 分:秒.毫秒 或秒数")
    minute,second,fraction=found.groups()
    if minute and int(second)>=60:
        raise ValueError("秒数应小于 60")
    return ((int(minute or 0)*60+int(second))*1000+int((fraction or "").ljust(6,"0"))/1000)


class Timestamp(QLineEdit):
    changed=Signal(float)

    def __init__(self,parent,name):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setAccessibleName(name)
        self.setToolTip(name+" · 分:秒.毫秒")
        self.setMaxLength(19)
        self.put(0)
        self.editingFinished.connect(self.apply)

    def put(self,value):
        self.value=value
        self.setText(clock(value))
        self.setModified(False)

    def apply(self):
        if not self.isModified():
            return
        try:
            value=parse(self.text())
        except ValueError:
            self.put(self.value)
            self.selectAll()
        else:
            self.changed.emit(value)


def load_picture(library,key,stamp):
    image,meta=recording_frame(library,key,t_ms=stamp)
    return image,meta


def history_quality(meta):
    quality=("缩放预览" if not meta.get("native_size",True) else
             "无损 PNG" if meta.get("lossless") else
             "JPEG 已压缩" if meta.get("encoding")=="jpeg" else "回放画面")
    if meta.get("redacted"):
        quality+=" · 含遮挡"
    return quality


def inspect_frame(shell,image,meta,title="查看画面"):
    from .frames import Frame
    if not image or image.isNull():
        return
    rect=meta.get("rect")
    if not rect or tuple(rect[2:])!=image.size().toTuple():
        rect=(0,0,image.width(),image.height())
    frame=Frame(image,list(rect),title)
    return shell.open("pixels",frame=frame,mode="view",title=title,quality=history_quality(meta))


class Transport(QObject):
    positionChanged=Signal(float)
    playingChanged=Signal(bool)

    def __init__(self,owner,view):
        super().__init__(owner)
        self.owner=owner
        self.view=view
        view.expandable(self.enlarge,"查看当前画面，可放大核对像素",click=False)
        self.reader=Job(owner)
        self.timer=QTimer(self,interval=33)
        self.timer.timeout.connect(self.tick)
        self.voice=Playback()
        self.rate=1
        self.volume=1.
        self.sound=False
        self.serial=0
        self.first=self.last=self.position=0.
        self.key=""
        self.times=[]
        self.started=None
        self.wanted=self.loaded=None
        self.raw=self.meta=None

    def enlarge(self):
        self.pause()
        if self.loaded!=self.wanted or self.raw is None or not self.meta:
            return self.owner.info("请等待当前画面加载完成")
        return inspect_frame(self.owner.shell,self.raw,self.meta,"回放画面")

    def reset(self):
        self.serial+=1
        self.pause()
        self.key=""
        self.times=[]
        self.first=self.last=self.position=0.
        self.wanted=self.loaded=None
        self.raw=self.meta=None
        self.view.set_image(None)
        self.view.setToolTip("")

    def bind(self,library,key,info,times,position=None):
        self.reset()
        self.key=key
        self.library=library
        self.first=info["start_ms"]
        self.last=max(info["end_ms"],self.first)
        self.times=times
        self.view.empty="正在读取画面…" if times else "该记录没有回放画面"
        self.seek(self.first if position is None else position)

    def pause(self):
        self.timer.stop()
        self.voice.stop()
        self.started=None
        self.playingChanged.emit(False)

    def play(self,start=None,end=None):
        if self.started is not None:
            self.pause()
            if start is None:
                return
        if not self.key:
            return
        self.until=min(self.last,end if end is not None else self.last)
        if start is not None:
            self.seek(start)
        elif self.position>=self.until:
            self.seek(self.first)
        if self.position>=self.until:
            return
        self.base=self.position
        self.started=time.monotonic()
        self.timer.start()
        self.playingChanged.emit(True)
        self.listen()

    def listen(self):
        self.voice.stop()
        if self.sound and self.volume>0 and self.started is not None and self.position<self.until:
            self.voice.start(self.library,self.key,self.position,self.until,self.rate,self.volume)

    def tick(self):
        if self.started is None:
            return
        if self.voice.error:
            self.owner.info(self.voice.error)
            self.voice.error=""
        t=min(self.until,self.base+(time.monotonic()-self.started)*self.rate*1000)
        self.seek(t,keep=True)
        if t>=self.until:
            self.pause()

    def step(self,direction):
        if not self.times:
            return
        idx=bisect_left(self.times,self.position)-1 if direction<0 else bisect_right(self.times,self.position)
        self.seek(self.times[min(len(self.times)-1,max(idx,0))])

    def seek(self,t,keep=False):
        if not keep:
            self.pause()
        self.position=max(self.first,min(self.last,t))
        self.positionChanged.emit(self.position)
        if self.times:
            self.wanted=self.times[nearest(self.times,self.position)]
            self.decode()

    def decode(self):
        if self.reader.future or self.wanted is None or self.loaded==self.wanted:
            return
        serial,stamp=self.serial,self.wanted
        def done(result,error):
            if serial==self.serial and (self.wanted==stamp or self.started is not None):
                self.loaded=stamp
                if error:
                    self.raw=self.meta=None
                    self.view.empty="当前画面不可用"
                    self.view.set_image(None)
                    self.view.setToolTip(error)
                else:
                    self.raw,self.meta=result
                    self.view.set_image(self.raw)
                    self.view.setToolTip(clock(self.meta["actual_ms"])+"  ·  "+history_quality(self.meta)+"  ·  点击播放或暂停")
            self.decode()
        self.reader.submit(load_picture,done,self.library,self.key,stamp)

    def close(self):
        self.reset()
        self.reader.close()


def waveform(library,key,start,end,count=256):
    """Absolute PCM peaks, in the same time base as the pictures and subtitles."""
    peak=[0]*count
    if end<=start:
        return peak
    with library.open(key) as (db,info):
        if not info.get("audio"):
            return peak
        for t,data in chunks(db,start,end):
            samples=memoryview(data).cast("h")
            left=0
            while left<len(samples):
                slot=max(0,min(count-1,int((t+left/16-start)*count/(end-start))))
                right=min(len(samples),max(left+1,math.ceil((start+(slot+1)*(end-start)/count-t)*16)))
                section=samples[left:right]
                peak[slot]=max(peak[slot],max(section),-min(section))
                left=right
    return [p/32768 for p in peak]


class Scale(QWidget):
    sought=Signal(float)
    handles=Signal(float,float)

    def __init__(self,parent,*,audio=False):
        super().__init__(parent)
        self.audio=audio
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self.first=self.last=self.cursor=0.
        self.selection=None
        self.samples=[]
        self.markers=[]
        self.drag=None
        self.setAccessibleName("讲解波形" if audio else "片段时间轴")

    def seek(self,t):
        self.cursor=t
        self.update()

    def span(self,start,end):
        self.first,self.last=start,end
        self.samples=[]
        self.selection=None
        self.markers=[]
        self.update()

    def x(self,t):
        return 12+(self.width()-24)*(t-self.first)/max(.0001,self.last-self.first)

    def position(self,x):
        return self.first+(self.last-self.first)*min(1,max(0,(x-12)/max(1,self.width()-24)))

    def mousePressEvent(self,e):
        if e.button()!=Qt.LeftButton or self.last<=self.first:
            return
        self.drag="seek"
        if self.selection and not self.audio:
            dists=[abs(self.x(t)-e.position().x()) for t in self.selection]
            if min(dists)<=15:
                self.drag=dists.index(min(dists))
        self.adjust(e.position().x())

    def mouseMoveEvent(self,e):
        if self.drag is not None and e.buttons() & Qt.LeftButton:
            self.adjust(e.position().x())
        elif self.selection and not self.audio:
            over=any(abs(self.x(t)-e.position().x())<=15 for t in self.selection)
            self.setCursor(Qt.SizeHorCursor if over else Qt.PointingHandCursor)

    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton and self.drag is not None:
            self.adjust(e.position().x())
            self.drag=None

    def adjust(self,x):
        value=round(self.position(x),3)
        if self.drag=="seek" or not self.selection:
            self.sought.emit(value)
        else:
            a,b=self.selection
            if self.drag==0:
                a=max(self.first,min(value,b-1))
            else:
                b=min(self.last,max(value,a+1))
            self.handles.emit(a,b)

    def paintEvent(self,e):
        p=QPainter(self)
        try:
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            w=self.width()-24
            factor=max(.5,min(1.25,w/(752 if self.audio else 951)))
            h=self.height()-round(40*factor)-16
            if h<=0 or w<=0:
                return
            region=QRectF(12,12,w,h)
            p.setPen(Qt.NoPen)
            a,b=(self.x(t) for t in self.selection) if self.selection else (12,w+12)
            if self.audio:
                if self.selection:
                    p.fillRect(QRectF(a,12,b-a,h),QColor("#e6eaff"))
                if self.samples and any(self.samples):
                    p.setPen(QPen(QColor(ACCENT),max(1.5,w/len(self.samples)*.55),Qt.SolidLine,Qt.RoundCap))
                    for i,v in enumerate(self.samples):
                        x=12+(i+.5)*w/len(self.samples)
                        amp=max(1,min(1,v)*h*.49)
                        p.drawLine(QPointF(x,12+h/2-amp),QPointF(x,12+h/2+amp))
                else:
                    p.setFont(font(18*factor))
                    p.setPen(QColor(MUTED))
                    p.drawText(region,Qt.AlignCenter,"暂无讲解音频，可添加文字字幕")
            else:
                p.save()
                clip=QPainterPath()
                clip.addRoundedRect(region,7,7)
                p.setClipPath(clip)
                p.fillRect(region,QColor("#e5eaf5"))
                for i,image in enumerate(self.samples):
                    if image and not image.isNull():
                        r=QRectF(12+i*w/len(self.samples),12,w/len(self.samples)+.5,h)
                        p.drawImage(r,image)
                shade=QColor(29,41,60,134)
                p.fillRect(QRectF(12,12,a-12,h),shade)
                p.fillRect(QRectF(b,12,w+12-b,h),shade)
                p.fillRect(QRectF(a,12,b-a,h),QColor(75,88,255,55))
                p.restore()
                if self.selection:
                    p.setPen(QPen(QColor(ACCENT),3))
                    p.setBrush(Qt.NoBrush)
                    p.drawRect(QRectF(a,9,b-a,h+6))
                    for x in (a,b):
                        p.setPen(Qt.NoPen)
                        p.setBrush(Qt.white)
                        p.drawRoundedRect(QRectF(x-9,12+h/2-14,18,28),6,6)
                        p.setPen(QPen(QColor(ACCENT),2))
                        for d in (-3,3):
                            p.drawLine(QPointF(x+d,12+h/2-6),QPointF(x+d,12+h/2+6))
            p.setPen(QPen(QColor("#bbc4d8"),1))
            p.drawLine(12,h+14,w+12,h+14)
            for i in range(21):
                x=12+i*w/20
                p.setPen(QColor("#aab3c6") if i%5 else QColor(INK))
                if not self.audio or i%5==0:
                    p.drawLine(round(x),h+16,round(x),h+(25 if i%5==0 else 21))
                if i%5==0:
                    time_ms=self.first+(self.last-self.first)*i/20
                    label=clock(time_ms).split(".")[0] if self.audio else f"{time_ms/1000:.3g}s"
                    p.setFont(font(max(10,17*factor)))
                    p.drawText(QRectF(max(1,min(self.width()-70,x-35)),h+24,69,self.height()-h-23),Qt.AlignCenter,label)
            for t in self.markers:
                p.setPen(QPen(QColor("#e89f1a"),2))
                p.drawLine(round(self.x(t)),12,round(self.x(t)),h+12)
            if self.last>self.first:
                x=self.x(self.cursor)
                p.setPen(QPen(QColor(ACCENT if self.audio else "white"),2))
                p.drawLine(round(x),9,round(x),h+12)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(ACCENT))
                p.drawPolygon([QPointF(x-9,0),QPointF(x+9,0),QPointF(x,14)])
        finally:
            p.end()
