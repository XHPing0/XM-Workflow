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


def from_entry(entry):
    from mainapp.script_engine.capture_profile import normalize,TARGET_KEYS
    profile=normalize(entry)
    data=profile["xm_capture"]
    return Source({k:profile[k] for k in TARGET_KEYS},data["size"],data["dpi"],
                  data["preferred"],tuple(data["region"]))


def workflow_source(shell):
    entry=getattr(shell.host.scene,"workflow_settings",{}).get("capture_default")
    return from_entry(entry) if entry is not None else None


def local_source(shell,params=None):
    """Never silently test a different workflow's window when a specific target is requested."""
    from mainapp.script_engine.capture_profile import target
    settings=getattr(shell.host.scene,"workflow_settings",{})
    if params is not None:
        entry=target(params,settings)
        if entry:
            return from_entry(entry)
        if params.get("绑定目标窗口"):
            item=dict(params.get("目标窗口") or {})
            current=targets._same_window(item)
            return Source(item,current["client_rect"][2:],current["dpi"],region=(0,0,*current["client_rect"][2:]))
        if params.get("窗口来源")=="原设置" or params.get("识别范围坐标系")=="屏幕" or params.get("图片范围坐标系")=="屏幕":
            return None
    source=workflow_source(shell)
    if source:
        return source
    if getattr(shell.host,"active_script",None):
        return None
    source=getattr(shell,"capture_source",None)
    if source:
        return source
    for row in reversed(window_target_store.load_window_bindings()):
        try:
            data=from_entry(row)
            data.validate()
            return data
        except (KeyError,TypeError,ValueError,OSError,AttributeError):
            continue
    return None


def set_default(shell,entry):
    from mainapp.script_engine.capture_profile import normalize
    from mainapp.zujian.canvas_undo import history
    from .fusion_policy import Change
    scene=shell.host.scene
    if scene.engine_locked or shell.controls.manager.active_scripts() or not shell.host.active_script:
        raise ValueError("请先停止运行并打开要修改的工作流。")
    after=deepcopy(scene.workflow_settings)
    if entry is None:
        after.pop("capture_default",None)
    else:
        after["capture_default"]=normalize(entry)
    if after!=scene.workflow_settings:
        history(scene).stack().push(Change(scene,after,"修改工作流默认捕获范围"))
    shell.refresh()


def load_frame(parent):
    path, _ = QFileDialog.getOpenFileName(parent,"打开本地测试画面","","图片 (*.png *.jpg *.jpeg *.bmp)")
    if not path:
        return None
    return read_frame(path)


def read_frame(path, label="本地图片"):
    reader = QImageReader(path)
    size=reader.size()
    if not size.isValid() or size.width()*size.height()>targets.MAX_PIXELS:
        raise ValueError("图像无法读取或分辨率过大")
    if bytes(reader.format()).lower() in (b"jpeg",b"jpg"):
        label+=" · JPEG 已压缩"
    image=reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    image=image.convertToFormat(QImage.Format_RGBA8888)
    return frames.Frame(image,[0,0,image.width(),image.height()],label)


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
        self.drag=None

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
            if self.display_rect(self.region).contains(e.position()):
                self.drag=(self.local(e.position(),True),self.region)
                self.setCursor(Qt.ClosedHandCursor)
                return
        super().mousePressEvent(e)

    def mouseMoveEvent(self,e):
        if self.drag and e.buttons() & Qt.LeftButton:
            (u,v),(x,y,w,h)=self.drag
            a,b=self.local(e.position(),True)
            self.region=(max(0,min(x+a-u,self.image.width()-w)),
                         max(0,min(y+b-v,self.image.height()-h)),w,h)
            self.update()
            return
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
        if self.drag or self.grab_corner:
            self.drag=None
            self.setCursor(Qt.CrossCursor)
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
    def __init__(self,shell,*,receiver=None,provider=None,initial=None,confirm_text=""):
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
        self.owner_name=shell.host.active_script
        self.session_only=receiver is not None
        self.initial=initial
        self.title(self,"选择测试画面" if self.session_only else "窗口绑定",222,17,314,51,26)
        self.unset=self.action(self,"取消默认",self.unbind,899,19,146,48,"","plain",17)
        self.unset.setVisible(not self.session_only and bool(self.host.scene.workflow_settings.get("capture_default")))
        self.unset.setToolTip("移除当前工作流的默认窗口，可撤销。保留本地绑定列表和独立窗口。")
        self.manage=self.action(self,"管理绑定",self.manage_targets,1062,19,156,48,"settings","plain",18)
        self.manage.setVisible(not self.session_only)
        self.action(self," 刷新窗口",self.reload,1283,19,188,48,"refresh","outline",20)
        self.confirm_button=self.action(self,confirm_text or ("使用画面" if self.session_only else "确认绑定"),
                         lambda:guarded(self,self.confirm),1486,19,170,48,"","primary",20)
        self.as_default=self.area(QCheckBox("设为当前工作流默认窗口",self),526,19,342,48,18)
        self.as_default.setChecked(bool(self.owner_name and not self.session_only))
        self.as_default.setVisible(bool(self.owner_name and not self.session_only))
        self.as_default.setToolTip("保存工作流后生效。已有卡片的独立设置会保留。")
        self.subtitle=self.title(self,"只用于本次测试，不改变工作流绑定" if self.session_only else "未打开工作流，仅添加到本地窗口列表",
                                 530,17,526,51,17,False,MUTED)
        self.subtitle.setVisible(not self.owner_name or self.session_only)
        if self.session_only and confirm_text:
            self.subtitle.setText("选取后在大图中确认，取消不写入卡片" if confirm_text=="下一步" else "仅用于当前卡片，不影响其他卡片")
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
        self.scope=self.area(select(left,["完整窗口内容","自定义区域"]),24,618,350,44,19)
        self.scope.currentIndexChanged.connect(self.scope_changed)
        self.multi=self.area(QCheckBox("多开绑定",left),25,688,156,47,17)
        self.backend.setToolTip("通常使用自动选择。画面异常时可调整采集方式。")
        self.multi.setVisible(not self.session_only)
        self.status=self.title(left,"",25 if self.session_only else 185,689,330 if self.session_only else 193,46,16,False,MUTED)
        p=self.surface(418,88,1244,770,True)
        self.title(p,"窗口预览",24,11,208,46,23)
        self.title(p,"实时预览",713,12,106,46,18,False)
        self.live_control=self.area(Switch(p,"实时预览"),817,21,52,27)
        self.live_control.clicked.connect(self.toggle_live)
        self.action(p," 刷新画面",self.take,889,12,153,46,"refresh","plain",18)
        self.zoom=self.area(select(p,[("100%",1.),("125%",1.25),("150%",1.5),("200%",2.)]),1080,15,139,43,19)
        self.zoom.currentIndexChanged.connect(self.zoom_changed)
        self.preview=self.area(CropView(p),23,75,1193,508)
        self.preview.picked.connect(self.picked)
        self.preview.installEventFilter(self)
        self.area_button=self.action(p," 大图框选",self.enlarge,39,612,174,45,"scan","tint",19)
        self.divider(p,247,620,1,29)
        for i,k in enumerate("XYWH"):
            self.title(p,k,282+i*193,610,33,46,19,False)
        self.roi=Region(self,p,[(309+i*193,611,126,45) for i in range(4)],self.set_box)
        self.action(p," 重置裁剪",self.reset,1051,611,163,45,"refresh","plain",19)
        self.divider(p,39,685,1177)
        self.action(p,"F12",self.enlarge,435,704,59,40)
        self.title(p,"大图框选",509,703,113,44,18,False)
        self.action(p,"Esc",self.reset,663,704,59,40)
        self.title(p,"取消",735,703,100,44,18,False)
        self.area_info=self.title(p,"",874,703,342,44,17,False,MUTED)
        for key,fn in (("F12",self.enlarge),("Esc",self.reset)):
            shot=QShortcut(QKeySequence(key),self)
            shot.setContext(Qt.WidgetWithChildrenShortcut)
            shot.activated.connect(fn)
        self.reload()

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self.preview and event.type()==QEvent.MouseButtonPress:
            self.pause_preview()
        return super().eventFilter(obj,event)

    def pause_preview(self):
        self.live_control.setChecked(False)
        self.live.stop()
        self.pending=False
        if self.frame is not None:
            self.sequence+=1

    def unbind(self):
        if self.owner_name!=self.host.active_script:
            return self.info("当前工作流已切换，请重新打开窗口绑定")
        try:
            set_default(self.shell,None)
        except ValueError as exc:
            return self.info(str(exc))
        self.shell.back()
        self.info("已取消工作流默认窗口，按 Ctrl+Z 可撤销")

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
        self.restore=self.initial
        if self.restore is None:
            try:
                self.restore=local_source(self.shell)
            except (ValueError,TypeError):
                self.restore=None
        found=-1
        self.preview.empty="选中左侧窗口后显示客户区预览" if self.listing else "没有找到符合条件的窗口"
        for row in self.listing:
            rect=row.get("client_rect") or []
            size= " × ".join(map(str,rect[2:]))
            title=row["title"] or row.get("process","")
            item=QListWidgetItem(icon("app-window",ACCENT,32),"  "+title+(("    "+size) if size else ""),self.windows)
            item.setToolTip(f"{title}\n{row.get('process','')}    PID {row['pid']}　{size}")
            item.setData(Qt.UserRole,row["window_id"])
            if self.restore and all(row.get(k)==self.restore.item.get(k) for k in ("hwnd","pid","class_name")):
                found=self.windows.count()-1
        if found>=0:
            self.windows.setCurrentRow(found)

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
        if self.restore and self.restore.item.get("hwnd")==raw.get("hwnd") and self.restore.item.get("pid")==raw.get("pid"):
            if self.restore.size==self.source.size and self.restore.dpi==self.source.dpi:
                with QSignalBlocker(self.backend):
                    self.backend.setCurrentIndex(max(0,self.backend.findData(self.restore.preferred)))
                self.source.preferred=self.backend.currentData()
                if self.restore.region and self.restore.region!=(0,0,*self.source.size):
                    self.picked(self.restore.region)
            else:
                self.info("窗口尺寸或缩放已变化，请重新确认捕获范围。")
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

    def enlarge(self):
        if not self.frame or not self.source:
            return self.info("请选择窗口并等待预览加载")
        self.pause_preview()
        def use(frame,rect):
            self.source.validate()
            self.picked(rect)
        return self.shell.open("pixels",frame=self.frame,region=self.roi.value(),accept=use,
                               title="捕获范围",apply_text="使用选区")

    def custom(self):
        self.pause_preview()
        self.preview.selecting=True
        with QSignalBlocker(self.scope):
            self.scope.setCurrentIndex(1)
        self.preview.setFocus()

    def picked(self,box):
        self.custom()
        self.roi.set(box)
        self.set_box()

    def set_box(self,*_):
        self.custom()
        self.preview.region=self.roi.value()
        x,y,w,h=self.preview.region
        self.area_info.setText(f"选区 {w} × {h}　起点 ({x}, {y})")
        self.preview.update()

    def reset(self):
        with QSignalBlocker(self.scope):
            self.scope.setCurrentIndex(0)
        self.preview.begin=self.preview.end=self.preview.grab_corner=None
        self.preview.drag=None
        self.preview.region=()
        self.area_info.setText("完整窗口内容")
        if self.source:
            self.roi.set((0,0,*self.source.size))
        self.preview.update()

    def confirm(self):
        if not self.source or not self.frame:
            raise ValueError("请先获取可用的窗口预览")
        self.source.validate()
        self.source.region=tuple(frames.box(list(self.roi.value()),self.frame.rect))
        if self.session_only:
            self.receiver(self.frame,deepcopy(self.source))
            self.shell.back()
            return
        if self.as_default.isChecked():
            if self.owner_name!=self.host.active_script or self.host.scene.engine_locked or self.controls.manager.active_scripts():
                raise ValueError("当前工作流已切换或正在运行，请停止运行后重新绑定。")
        entry=self.source.native()
        old=window_target_store.load_window_bindings()
        same=next((r for r in old if r.get("hwnd")==entry.get("hwnd") and r.get("pid")==entry.get("pid")),{})
        entry={**same,**entry,"多开":self.multi.isChecked()}
        window_target_store.add_window_binding(entry)
        saved=window_target_store.load_window_bindings()
        if not any(r.get("hwnd")==entry["hwnd"] and r.get("xm_capture")==entry["xm_capture"] for r in saved):
            raise ValueError("无法保存绑定，请检查窗口与本地工作流目录")
        if self.as_default.isChecked():
            set_default(self.shell,entry)
        self.shell.capture_source=deepcopy(self.source)
        self.host._refresh_window_binding_status()
        self.shell.back()
        self.info(("已设为工作流默认窗口，保存后保留" if self.as_default.isChecked() else "已加入本地绑定列表")+"　"+entry.get("title",""))

    def activate(self,visible):
        if not visible:
            self.live.stop()
            self.live_control.setChecked(False)
            self.sequence+=1
            self.pending=False

    def shutdown(self):
        super().shutdown()
        self.job.close()
