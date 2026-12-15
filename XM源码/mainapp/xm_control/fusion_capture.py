"""Local-only capture workspace. A local binding never grants a remote vision permission."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer, QSignalBlocker, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QShortcut, QKeySequence, QImage, QImageReader
from PySide6.QtWidgets import (QFileDialog, QMenu, QListWidget, QListWidgetItem, QCheckBox,
                               QMessageBox, QWidget)
from mainapp.zujian import window_target_store
from . import targets, frames
from .fusion_kit import (Board, ImageView, Combo, INK, MUTED, ACCENT, font, icon, select,
                         line_edit, integer, guarded, ellipsis, text, btn, Switch)


class Job:
    """One request at a time. Only the main thread owns the widgets and delivers results."""
    def __init__(self, parent):
        self.parent = parent
        self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix="xm-ui")
        self.future = None
        self.done = None
        self.timer = QTimer(parent,interval=35)
        self.timer.timeout.connect(self.poll)
        self.closed=False

    def submit(self,fn,callback,*args):
        if self.closed or self.future:
            return False
        self.future = self.pool.submit(fn,*args)
        self.done = callback
        self.timer.start()
        return True

    def poll(self):
        if not self.future or not self.future.done():
            return
        self.timer.stop()
        future, self.future = self.future,None
        callback, self.done = self.done,None
        try:
            result = future.result()
        except Exception as exc:
            callback(None,str(exc) or type(exc).__name__)
        else:
            callback(result,"")

    def close(self):
        self.closed=True
        self.timer.stop()
        self.done=None
        self.future=None
        self.pool.shutdown(wait=False,cancel_futures=True)


@dataclass
class Source:
    item: dict
    size: list
    dpi: int
    preferred: str = ""
    region: tuple = ()

    def grab(self):
        image, name = targets.grab(self.item,self.size,self.dpi,preferred=self.preferred)
        return frames.Frame(image.convertToFormat(QImage.Format_RGBA8888),[0,0,*self.size],name)

    def validate(self):
        data = targets._same_window(self.item)
        if data["client_rect"][2:]!=self.size or data["dpi"]!=self.dpi:
            raise ValueError("窗口尺寸或 DPI 已变化，请刷新并重新框选。")
        return data

    def native(self):
        return {**self.item, "xm_capture": dict(size=self.size,dpi=self.dpi,
                                                preferred=self.preferred, region=list(self.region))}


def local_source(shell):
    source=getattr(shell,"capture_source",None)
    if source:
        return source
    for row in reversed(window_target_store.load_window_bindings()):
        conf = row.get("xm_capture")
        if not isinstance(conf,dict):
            continue
        try:
            data = Source(row,list(conf["size"]),int(conf["dpi"]),
                          str(conf.get("preferred","")),tuple(conf.get("region",())))
            data.validate()
            return data
        except (KeyError,TypeError,ValueError,OSError,AttributeError):
            continue
    return None


def load_frame(parent):
    path, _ = QFileDialog.getOpenFileName(parent,"打开本地测试画面","","图片 (*.png *.jpg *.jpeg *.bmp)")
    if not path:
        return None
    reader = QImageReader(path)
    size=reader.size()
    if not size.isValid() or size.width()*size.height()>targets.MAX_PIXELS:
        raise ValueError("图像无法读取或分辨率过大")
    image=reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    image=image.convertToFormat(QImage.Format_RGBA8888)
    return frames.Frame(image,[0,0,image.width(),image.height()],"本地图片")


class Region:
    def __init__(self, page, parent, places, changed):
        self.fields=[]
        self.changed=changed
        for i,(x,y,w,h) in enumerate(places):
            field=page.area(integer(parent,0,0 if i<2 else 1,32768),x,y,w,h,18)
            field.setAccessibleName(("X 坐标","Y 坐标","宽度","高度")[i])
            field.valueChanged.connect(changed)
            self.fields.append(field)

    def set(self, rect):
        for field,v in zip(self.fields,rect):
            with QSignalBlocker(field):
                field.setValue(int(v))

    def value(self):
        return tuple(f.value() for f in self.fields)


class CropView(ImageView):
    def __init__(self,parent):
        super().__init__(parent,"选中左侧窗口后显示客户区预览")
        self.region=()
        self.selecting=True
        self.setCursor(Qt.CrossCursor)
        self.grab_corner=None

    def handles(self,rect):
        r=self.display_rect(rect)
        return [(i,j,r.center()+QPointF(r.width()*i/2,r.height()*j/2))
                for i in (-1,0,1) for j in (-1,0,1) if i or j]

    def mousePressEvent(self,e):
        if self.region and not self.image.isNull() and e.button()==Qt.LeftButton:
            for i,j,point in self.handles(self.region):
                if (e.position()-point).manhattanLength()<=13:
                    self.grab_corner=(i,j,self.region)
                    return
        super().mousePressEvent(e)

    def mouseMoveEvent(self,e):
        if self.grab_corner and e.buttons() & Qt.LeftButton:
            i,j,(x,y,w,h)=self.grab_corner
            pos=self.local(e.position(),True)
            if pos:
                u,v=pos
                l,t = (min(u,x+w-1) if i<0 else x),(min(v,y+h-1) if j<0 else y)
                r,b = (max(x+1,u) if i>0 else x+w),(max(y+1,v) if j>0 else y+h)
                self.region=(l,t,r-l,b-t)
                self.update()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self,e):
        if self.grab_corner:
            self.grab_corner=None
            self.picked.emit(self.region)
            return
        super().mouseReleaseEvent(e)

    def paintEvent(self,event):
        super().paintEvent(event)
        box=self.selection() or self.region
        if not box or self.image.isNull() or min(box[2:])<1:
            return
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            r=self.display_rect(box)
            whole=self.target().intersected(QRectF(self.rect()))
            p.setClipRect(whole)
            mask=QColor(6,14,49,76)
            for cover in (QRectF(whole.left(),whole.top(),whole.width(),r.top()-whole.top()),
                          QRectF(whole.left(),r.bottom(),whole.width(),whole.bottom()-r.bottom()),
                          QRectF(whole.left(),r.top(),r.left()-whole.left(),r.height()),
                          QRectF(r.right(),r.top(),whole.right()-r.right(),r.height())):
                if cover.isValid():
                    p.fillRect(cover,mask)
            p.setPen(QPen(Qt.white,4))
            p.drawRect(r)
            p.setPen(QPen(QColor(ACCENT),2))
            p.drawRect(r)
            p.setBrush(Qt.white)
            for i,j,pt in self.handles(box):
                p.drawRect(QRectF(pt.x()-7,pt.y()-7,14,14))
            p.setBrush(QColor(ACCENT))
            p.setPen(Qt.NoPen)
            value=f"{box[2]} × {box[3]}"
            p.setFont(font(max(13,min(19,self.height()/27)),True))
            tag=QRectF(0,0,p.fontMetrics().horizontalAdvance(value)+24,37)
            tag.moveCenter(QPointF(r.center().x(),min(whole.bottom()-22,r.bottom()+33)))
            p.drawRoundedRect(tag,14,14)
            p.setPen(Qt.white)
            p.drawText(tag,Qt.AlignCenter,value)
        finally:
            p.end()


class WindowPage(Board):
    def __init__(self,shell,*,receiver=None,provider=None):
        super().__init__(shell)
        self.receiver=receiver
        self.provider=provider or targets.Targets()
        self.source=self.frame=None
        self.sequence=0
        self.job=Job(self)
        self.live=QTimer(self, interval=360)
        self.live.timeout.connect(self.take)
        self.action(self," 返回",shell.back,16,18,144,51,"left","plain",21)
        self.divider(self,185,29,1,30)
        self.title(self,"窗口绑定",222,17,314,51,26)
        self.manage=self.action(self,"管理绑定",self.manage_targets,1036,19,153,48,"settings","plain",18)
        self.action(self," 刷新窗口",self.reload,1298,19,183,48,"refresh","outline",21)
        self.confirm_button=self.action(self,"确认绑定",lambda:guarded(self,self.confirm),1500,19,153,48,
                                        "","primary",21)
        left=self.surface(10,88,398,770,True)
        self.title(left,"可用窗口",24,11,249,48,23)
        self.query=self.area(line_edit(left,"搜索窗口",search=True),22,74,354,46,19)
        self.query.textChanged.connect(self.filter)
        self.query.returnPressed.connect(self.reload)
        self.windows=self.area(QListWidget(left),20,141,358,276,19)
        self.windows.setStyleSheet("QListWidget::item{padding:10px 8px;border-radius:9px;border-bottom:1px solid #e4e7ee;}"
                                   "QListWidget::item:selected{color:#11172b;background:#e4e7ff;}")
        self.windows.setIconSize(QSize(32,32))
        self.windows.currentItemChanged.connect(self.choose)
        self.divider(left,24,434,350)
        self.title(left,"采集方式",25,451,208,41,20,False)
        self.backend=self.area(select(left,[("自动选择",""),("优先 WGC","WGC"),("优先 PrintWindow","PrintWindow")]),
                               24,500,350,45,19)
        self.backend.currentIndexChanged.connect(self.preference)
        self.title(left,"捕获范围",25,570,205,41,20,False)
        self.scope=self.area(select(left,["完整客户区","自定义区域"]),24,618,350,44,19)
        self.scope.currentIndexChanged.connect(self.scope_changed)
        self.multi=self.area(QCheckBox("多开绑定",left),25,688,156,47,17)
        self.status=self.title(left,"",185,689,193,46,16,False,MUTED)
        p=self.surface(418,88,1244,770,True)
        self.title(p,"窗口预览",24,11,208,46,23)
        self.live_control=self.action(p," 实时预览",self.toggle_live,733,12,161,46,"monitor-play","plain",18)
        self.live_control.setCheckable(True)
        self.action(p," 取一帧",self.take,913,12,134,46,"camera","plain",18)
        self.zoom=self.area(select(p,[("100%",1.),("125%",1.25),("150%",1.5),("200%",2.)]),1080,15,139,43,19)
        self.zoom.currentIndexChanged.connect(self.zoom_changed)
        self.preview=self.area(CropView(p),23,75,1193,508)
        self.preview.picked.connect(self.picked)
        self.area_button=self.action(p," 框选区域",self.custom,39,612,174,45,"scan","tint",19)
        self.divider(p,247,620,1,29)
        for i,k in enumerate("XYWH"):
            self.title(p,k,282+i*193,610,33,46,19,False)
        self.roi=Region(self,p,[(309+i*193,611,126,45) for i in range(4)],self.set_box)
        self.action(p," 重置裁剪",self.reset,1051,611,163,45,"refresh","plain",19)
        self.divider(p,39,685,1177)
        self.action(p,"F12",self.custom,435,704,59,40)
        self.title(p,"开始框选",509,703,113,44,18,False)
        self.action(p,"Esc",self.reset,663,704,59,40)
        self.title(p,"取消",735,703,142,44,18,False)
        for key,fn in (("F12",self.custom),("Esc",self.reset)):
            shot=QShortcut(QKeySequence(key),self)
            shot.setContext(Qt.WidgetWithChildrenShortcut)
            shot.activated.connect(fn)
        self.reload()

    def manage_targets(self):
        self.host.on_window_bind()
        self.shell.capture_source=None
        self.reload()

    def reload(self):
        self.sequence+=1
        self.live_control.setChecked(False)
        self.live.stop()
        self.source=self.frame=None
        self.confirm_button.setEnabled(False)
        self.preview.set_image(QImage())
        self.preview.region=()
        self.windows.clear()
        try:
            listing=self.provider.list_windows(self.query.text(),100)
        except (OSError,ValueError,RuntimeError,AttributeError) as exc:
            self.preview.empty=str(exc)
            return
        self.listing=listing["windows"]
        self.preview.empty="选中左侧窗口后显示客户区预览" if self.listing else "没有找到符合条件的窗口"
        for row in self.listing:
            rect=row.get("client_rect") or []
            size= " × ".join(map(str,rect[2:]))
            title=row["title"] or row.get("process","")
            item=QListWidgetItem(icon("app-window",ACCENT,32),"  "+title+(("    "+size) if size else ""),self.windows)
            item.setToolTip(f"{title}\n{row.get('process','')}    PID {row['pid']}　{size}")
            item.setData(Qt.UserRole,row["window_id"])

    def filter(self, query):
        for i in range(self.windows.count()):
            item=self.windows.item(i)
            item.setHidden(query.casefold() not in item.toolTip().casefold())

    def choose(self,item,old):
        if not item:
            return
        row=next(w for w in self.listing if w["window_id"]==item.data(Qt.UserRole))
        self.sequence+=1
        self.live_control.setChecked(False)
        self.live.stop()
        self.frame=self.source=None
        self.preview.region=()
        self.preview.set_image(QImage())
        self.confirm_button.setEnabled(False)
        if not row["client_rect"] or row["minimized"]:
            self.preview.empty="窗口已最小化或客户区不可用，请还原后刷新"
            return
        raw=self.provider.options[row["window_id"]]
        self.source=Source(deepcopy(raw),list(row["client_rect"][2:]),row["dpi"],self.backend.currentData())
        self.preview.empty="正在读取目标窗口…"
        self.reset()
        self.take()

    def preference(self):
        if self.source:
            self.source.preferred=self.backend.currentData()
            self.sequence+=1
            self.take()

    def take(self):
        if not self.source:
            return self.info("请先在左侧选择窗口")
        if self.job.future:
            self.pending=True
            return
        self.pending=False
        marker=self.sequence
        def receive(frame,error):
            if marker==self.sequence:
                if error:
                    self.live.stop()
                    self.live_control.setChecked(False)
                    self.preview.empty=error
                    self.preview.set_image(QImage())
                    self.frame=None
                    self.confirm_button.setEnabled(False)
                else:
                    self.frame=frame
                    self.preview.set_image(frame.image)
                    ellipsis(self.status,frame.source)
                    self.confirm_button.setEnabled(True)
            if self.pending and self.source and not self.disposed:
                self.take()
        self.job.submit(deepcopy(self.source).grab,receive)

    def zoom_changed(self):
        self.preview.zoom=self.zoom.currentData()
        self.preview.update()

    def toggle_live(self):
        if self.live_control.isChecked() and self.source:
            self.live.start()
        else:
            self.live_control.setChecked(False)
            self.live.stop()

    def scope_changed(self,i):
        if not i:
            self.reset()
        else:
            self.custom()

    def custom(self):
        self.live_control.setChecked(False)
        self.live.stop()
        self.preview.selecting=True
        self.scope.setCurrentIndex(1)
        self.preview.setFocus()

    def picked(self,box):
        self.custom()
        self.roi.set(box)
        self.set_box()

    def set_box(self,*_):
        self.custom()
        self.preview.region=self.roi.value()
        self.preview.update()

    def reset(self):
        with QSignalBlocker(self.scope):
            self.scope.setCurrentIndex(0)
        self.preview.begin=self.preview.end=self.preview.grab_corner=None
        self.preview.region=()
        if self.source:
            self.roi.set((0,0,*self.source.size))
        self.preview.update()

    def confirm(self):
        if not self.source or not self.frame:
            raise ValueError("请先获取可用的窗口预览")
        self.source.validate()
        self.source.region=tuple(frames.box(list(self.roi.value()),self.frame.rect))
        entry=self.source.native()
        old=window_target_store.load_window_bindings()
        same=next((r for r in old if r.get("hwnd")==entry.get("hwnd") and r.get("pid")==entry.get("pid")),{})
        entry={**same,**entry,"多开":self.multi.isChecked()}
        window_target_store.add_window_binding(entry)
        saved=window_target_store.load_window_bindings()
        if not any(r.get("hwnd")==entry["hwnd"] and r.get("xm_capture")==entry["xm_capture"] for r in saved):
            raise ValueError("无法保存绑定，请检查窗口与本地工作流目录")
        self.shell.capture_source=deepcopy(self.source)
        self.host._refresh_window_binding_status()
        if self.receiver:
            self.receiver(self.frame,self.source)
        self.shell.back()
        self.info("窗口已绑定　"+entry.get("title",""))

    def activate(self,visible):
        if not visible:
            self.live.stop()
            self.live_control.setChecked(False)
            self.sequence+=1
            self.pending=False

    def shutdown(self):
        super().shutdown()
        self.job.close()
