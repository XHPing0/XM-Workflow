"""Native YOLO annotation in the common workspace, using the existing dataset and training jobs."""
from pathlib import Path
import math
from PySide6.QtCore import QSignalBlocker,QPointF,QRectF,Qt,QSize,QTimer
from PySide6.QtGui import QColor,QPainter,QPen,QPixmap,QIcon,QImageReader
from PySide6.QtWidgets import (QListWidget,QListWidgetItem,QMessageBox,QMenu,QInputDialog,QCheckBox,
                               QProgressBar,QScrollArea,QWidget,QAbstractItemView)
from mainapp.zujian import yolo_workbench as native, yolo_annotator
from .fusion_actions import signature,write_file
from .fusion_kit import (Board,Segments,INK,MUTED,ACCENT,icon,font,guarded,ellipsis,select,btn)

COLORS=("#19d59c","#9970fb","#ff9164","#5497eb","#df62ba","#16b9c0")


def box_icon(color):
    surface=QPixmap(52,52)
    surface.fill(Qt.transparent)
    p=QPainter(surface)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(color)
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(0,0,52,52,10,10)
    p.end()
    return QIcon(surface)


class Canvas(yolo_annotator.AnnotationCanvas):
    def __init__(self,parent,page):
        super().__init__(parent)
        self.setMinimumSize(1,1)
        self.page=page
        self.tool=1
        self.hidden=set()
        self.setAccessibleName("目标框标注画布")

    def _hit_box(self,pos):
        loc=self._widget_to_img(pos)
        for i in reversed(range(len(self._boxes))):
            if i in self.hidden:
                continue
            box=self._boxes[i]
            if min(box["x1"],box["x2"])<=loc.x()<=max(box["x1"],box["x2"]) and (
                    min(box["y1"],box["y2"])<=loc.y()<=max(box["y1"],box["y2"])):
                return i
        return -1

    def _hit_handle(self,pos):
        return -1 if self._selected in self.hidden else super()._hit_handle(pos)

    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton and not self._space_held:
            if self.tool==2:
                self._space_held=True
                try:
                    super().mousePressEvent(e)
                finally:
                    self._space_held=False
                return
            if self._hit_handle(e.position())<0 and self._hit_box(e.position())<0:
                if self.tool==0:
                    self._selected=-1
                    self.selectionChanged.emit()
                    self.update()
                    return
                if not self._classes:
                    self.page.info("请先添加标注类别")
                    return
        super().mousePressEvent(e)

    def change_zoom(self,value):
        anchor=QPointF(self.width()/2,self.height()/2)
        pos=self._widget_to_img(anchor)
        self._scale=max(yolo_annotator.ZOOM_MIN,min(value,yolo_annotator.ZOOM_MAX))
        self._off_x=anchor.x()-self._scale*pos.x()
        self._off_y=anchor.y()-self._scale*pos.y()
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform,self._scale*self.devicePixelRatioF()<1.)
            p.fillRect(self.rect(),Qt.white)
            if not self._image:
                p.setFont(font(18))
                p.setPen(QColor(MUTED))
                p.drawText(self.rect(),Qt.AlignCenter,"请从数据集导入图片")
                return
            iw,ih=self.image_size()
            dest=QRectF(self._off_x,self._off_y,iw*self._scale,ih*self._scale)
            p.drawImage(dest,self._image)
            s=self.page.scale
            for i,b in enumerate(self._boxes):
                if i in self.hidden:
                    continue
                color=self.class_color_for(b["cls"])
                rect=QRectF(self._img_to_widget(b["x1"],b["y1"]), self._img_to_widget(b["x2"],b["y2"])).normalized()
                selected=i==self._selected
                p.setPen(QPen(color,max(2,s*(4 if selected else 2))))
                p.setBrush(Qt.NoBrush)
                p.drawRect(rect)
                p.setFont(font(max(12,19*s),True))
                value=self._class_name(b["cls"])
                w=min(self.width(),p.fontMetrics().horizontalAdvance(value)+16)
                h=32*s
                tag=QRectF(min(max(0,rect.left()),self.width()-w),max(0,rect.top()-h-3),w,h)
                p.setPen(Qt.NoPen)
                p.setBrush(color.darker(129))
                p.drawRoundedRect(tag,4,4)
                p.setPen(Qt.white)
                p.drawText(tag,Qt.AlignCenter,value)
                if selected:
                    p.setPen(QPen(QColor("#414d65"),1))
                    p.setBrush(Qt.white)
                    for j,pt in enumerate(self._handle_positions(b)):
                        size=max(3.5,6*s) if j in (0,2,5,7) else max(2.5,3*s)
                        p.drawRect(QRectF(pt.x()-size,pt.y()-size,2*size,2*size))
            if self._mode=="draw":
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(ACCENT),2,Qt.DashLine))
                p.drawRect(self._rubber.normalized())
        finally:
            p.end()


class YoloPage(Board):
    def __init__(self,shell):
        super().__init__(shell)
        self.workbench=wb=native.YoloWorkbenchDialog(self.host,parent=self)
        wb.setAttribute(Qt.WA_DeleteOnClose,False)
        self.current_page=None
        self.names=[]
        self.index=-1
        self.loading=True
        self.dirty=False
        self.raw_signature=None
        self.classes=[]
        self.colors={}
        self.mode=0
        self.breadcrumb("YOLO 工作台","layers","工具箱" if shell.tab()==2 else "返回画布")
        self.tabs=self.area(Segments(self,["数据集","标注","训练"]),588,21,498,50)
        self.tabs.changed.connect(self.switch)
        self.title_ds=self.action(self,"",self.dataset_menu,1114,22,262,47,"folder","plain",18,tip="切换数据集")
        self.settings=self.action(self,"",wb._open_kit_dialog,1403,22,54,47,"settings","plain",tip="训练环境")
        self.primary=self.action(self,"保存标注",self.perform,1499,22,151,47,kind="primary",px=20)
        self.left=self.surface(11,94,1193,766)
        self.right=self.surface(1217,94,445,766)
        self.native_pane=self.surface(11,94,1651,766)
        pane=self.native_pane
        self.heading_native=self.title(pane,"数据集",28,13,420,54,25)
        self.steps=self.area(Segments(pane,["抽样","预训练","预标注","训练"]),476,13,640,51)
        self.steps.changed.connect(lambda i:self.mount(i+1))
        self.delete_dataset=self.action(pane,"删除数据集",self.del_ds,1420,14,195,47,"trash","danger",18)
        self.tip=self.title(pane,"",31,692,1567,55,17,False,MUTED)
        self.scroll=self.area(QScrollArea(pane),19,84,1612,597)
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QWidget{font-size:16px;}"
                                  "QGroupBox{background:#fff;border:1px solid #e1e5ef;border-radius:12px;"
                                  "margin-top:14px;padding-top:18px;}QGroupBox::title{left:13px;}"
                                  "QPushButton{min-height:28px;padding-left:10px;padding-right:10px;}"
                                  "QComboBox,QSpinBox,QLineEdit{min-height:24px;}")
        left=self.left
        self.tools=[]
        for i,(glyph,tip) in enumerate((("cursor","选择与移动"),("box-rect","绘制标注框"),("hand","平移图片"))):
            item=self.action(left,"",lambda k=i:self.tool(k),22+76*i,17,65,42,glyph,"plain",tip=tip,size=28)
            item.setCheckable(True)
            self.tools.append(item)
        self.divider(left,261,23,1,30)
        self.zoom=self.action(left,"100%",self.zoom_menu,286,14,154,47,"search","plain",19,tip="缩放画布")
        self.precise_new=self.action(left,"大图框选",lambda:self.precise(True),455,15,187,47,"crop",px=19)
        self.precise_edit=self.action(left,"微调选框",self.precise,654,15,188,47,"scan",px=19)
        self.nav=[]
        for x,y,w,sign in ((950,15,58,-1),(1122,15,58,1),(22,678,152,-1),(1025,678,146,1)):
            title=("上一张" if sign<0 else "下一张") if y>100 else ""
            self.nav.append(self.action(left,title,lambda n=sign:self.go(self.index+n),
                                        x,y,w,49,"left" if sign<0 else "chevron-right",
                                        "outline" if title else "plain",20,tip="上一张" if sign<0 else "下一张"))
        self.counter=self.title(left,"",1012,13,111,50,20,False)
        self.counter.setAlignment(Qt.AlignCenter)
        self.divider(left,21,76,1152)
        self.canvas=self.area(Canvas(left,self),12,88,1167,543)
        self.canvas.boxesChanged.connect(self.changed)
        self.canvas.selectionChanged.connect(self.selection)
        self.divider(left,21,644,1152)
        self.thumbs=[]
        for i in range(5):
            b=self.action(left,"",lambda j=i:self.go(self.first+j),216+i*154,662,150,79,kind="plain")
            b.setCheckable(True)
            b.setStyleSheet("QPushButton{border-radius:11px;padding:2px;border:3px solid transparent;background:white;}"
                            "QPushButton:checked{border:3px solid #485bff;}")
            b.setAccessibleName("选择缩略图")
            self.thumbs.append(b)
        right=self.right
        self.title(right,"标注进度",28,11,205,49,25)
        self.divider(right,28,65,390)
        self.status=self.title(right,"",28,71,278,40,20,False)
        self.percent=self.title(right,"",314,71,105,40,20,False)
        self.percent.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        self.progress=self.area(QProgressBar(right),28,119,394,20)
        self.progress.setRange(0,100)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("QProgressBar{border:0;border-radius:9px;background:#e9edf5;}"
                                    "QProgressBar::chunk{background:#4655ff;border-radius:9px;}")
        self.divider(right,27,174,394)
        self.title(right,"类别",28,185,180,49,24)
        self.action(right,"",self.add_class,374,185,47,46,"plus","plain",tip="添加类别")
        self.divider(right,28,241,393)
        self.categories=self.area(QListWidget(right),22,242,402,110,20)
        self.categories.currentRowChanged.connect(self.choose_class)
        self.categories.itemDoubleClicked.connect(self.rename_class)
        self.divider(right,28,359,393)
        self.title(right,"当前标注",28,371,242,47,24)
        self.drop=self.action(right,"",self.canvas.delete_selected,374,370,47,45,"trash","plain",tip="删除所选标注")
        self.divider(right,28,425,393)
        self.boxes=self.area(QListWidget(right),22,426,402,123,20)
        self.eyes=[]
        self.boxes.verticalScrollBar().valueChanged.connect(self.align_eyes)
        self.boxes.itemClicked.connect(self.select_box)
        self.divider(right,28,555,393)
        self.background=self.area(QCheckBox("标记为无场景",right),30,569,350,47,20)
        self.background.setStyleSheet("QCheckBox::indicator{width:18px;height:18px;border-radius:4px;border:2px solid #536078;background:white;}"
                                     "QCheckBox::indicator:checked{border:4px solid #4557ff;background:#b1bdff}")
        self.background.toggled.connect(self.no_scene)
        self.info_label=self.title(right,"",28,622,393,40,17,False,MUTED)
        self.action(right,"预标注",self.predict,28,674,394,57,"crosshair",px=22,tint=ACCENT)
        self.timer=QTimer(self,interval=360)
        self.timer.timeout.connect(self.status_update)
        self.tool(1)
        self.loading=False
        self.switch(1 if wb.ds and wb.ds.list_images() else 0)

    def status_update(self):
        if self.mode==1:
            self.zoom.setText(f" {self.canvas._scale*self.canvas.devicePixelRatioF()*100:.0f}%")
        elif self.current_page is not None:
            ellipsis(self.tip,self.workbench.lbl_hint.text())
        self.title_ds.setEnabled(not self.workbench._running_pages())

    def activate(self,visible):
        if visible:
            self.timer.start()
        else:
            self.timer.stop()
            self.stop_capture()

    def stop_capture(self):
        page=self.workbench.pages[0]
        if page._burst_timer.isActive():
            page._toggle_burst()
        page._stop_pick_session()

    def leave(self):
        return self.resolve() and self.workbench._closing_guard()

    def shutdown(self):
        super().shutdown()
        self.unmount()
        for p in self.workbench._running_pages():
            p.stop_running_job()
        self.workbench.deleteLater()

    def resolve(self):
        if not self.dirty:
            return True
        result=QMessageBox.question(self,"未保存标注","保存当前图片的标注？",
                         QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel,QMessageBox.Save)
        if result==QMessageBox.Cancel:
            return False
        if result==QMessageBox.Save and not guarded(self,self.save):
            return False
        self.dirty=False
        return True

    def tool(self,n):
        for i,b in enumerate(self.tools):
            b.setChecked(i==n)
        self.canvas.tool=n
        self.canvas.setCursor((Qt.ArrowCursor,Qt.CrossCursor,Qt.OpenHandCursor)[n])

    def resized(self):
        if not hasattr(self,"thumbs"):
            return
        side=round(26*self.scale)
        for box in (self.categories,self.boxes):
            box.setIconSize(QSize(side,side))
            box.setStyleSheet("QListWidget::item{height:%dpx;}"%round(40*self.scale))
        for b in self.thumbs:
            b.setIconSize(QSize(max(1,b.width()-9),max(1,b.height()-9)))
        self.align_eyes()
        if self.mode==1:
            self.canvas.fit()

    def unmount(self):
        if self.current_page is not None:
            page=self.scroll.takeWidget()
            page.setParent(self.workbench)
            self.workbench.stack.insertWidget(self.current_page,page)
            self.current_page=None

    def mount(self,index):
        wb=self.workbench
        if index==self.current_page:
            return
        if wb._running_pages():
            self.info("请先停止正在进行的训练或预标注")
            self.steps.setIndex(max(0,(self.current_page or 1)-1))
            return
        if index>0 and index>=wb._reachable_count():
            index=max(0,wb._reachable_count()-1)
            self.info("请先完成当前步骤，再进入下一步")
        if index==0 and self.mode==2:
            self.switch(0)
            return
        self.unmount()
        self.current_page=index
        page=wb.pages[index]
        with QSignalBlocker(wb.steps):
            wb.steps.setCurrentRow(index)
        self.steps.setIndex(max(0,index-1))
        self.heading_native.setText(("数据集与采集","抽样设置","预训练","预标注","正式训练")[index])
        self.scroll.setWidget(page)
        page.show()
        page.refresh()
        wb.lbl_hint.setText(page.status_text())
        self.status_update()
        if index in (2,3,4) and not wb._kit_checked and not getattr(wb,"_probing",False):
            wb.probe_kit_async()

    def switch(self,idx):
        wb=self.workbench
        if self.current_page is not None and wb._running_pages():
            self.tabs.setIndex(self.mode)
            if self.mode!=idx:
                self.info("训练或预标注正在进行，请先停止任务")
            return
        if not self.resolve():
            self.tabs.setIndex(self.mode)
            return
        self.stop_capture()
        self.unmount()
        ds=wb.ds
        self.names=ds.list_images() if ds else []
        if idx and not self.names:
            idx=0
            self.info("请先选择数据集并导入图片")
        if idx==2 and not wb.pages[0].is_complete():
            self.info(f"训练至少需要 {native.MIN_IMAGES} 张图片")
            idx=0
        self.mode=idx
        self.tabs.setIndex(idx)
        self.left.setVisible(idx==1)
        self.right.setVisible(idx==1)
        self.native_pane.setVisible(idx!=1)
        self.steps.setVisible(idx==2)
        self.delete_dataset.setVisible(idx==0 and bool(ds))
        self.primary.setText(("新建数据集","保存标注","训练环境")[idx])
        self.title_ds.setText(" "+(ds.name if ds else "选择数据集"))
        if idx==1:
            self.load(max(0,min(self.index,len(self.names)-1)))
        else:
            self.mount(0 if idx==0 else max(1,min(4,wb._reachable_count()-1)))

    def perform(self):
        if self.mode==1:
            guarded(self,self.save)
        elif self.mode==0:
            self.stop_capture()
            self.workbench._new_dataset()
            self.index=0
            self.switch(0)
        elif not self.workbench._running_pages():
            self.workbench._open_kit_dialog()

    def dataset_menu(self):
        m=QMenu(self)
        combo=self.workbench.cmb_ds
        def choose(i):
            if self.resolve():
                self.stop_capture()
                self.unmount()
                combo.setCurrentIndex(i)
                self.index=0
                self.switch(self.mode)
        for i in range(combo.count()):
            item=m.addAction(combo.itemText(i),lambda checked=False,j=i:choose(j))
            item.setCheckable(True)
            item.setChecked(combo.currentIndex()==i)
        m.addSeparator()
        m.addAction("数据集与采集",lambda:self.switch(0))
        m.exec(self.title_ds.mapToGlobal(self.title_ds.rect().bottomLeft()))
        m.deleteLater()

    def del_ds(self):
        self.stop_capture()
        self.workbench._del_dataset()
        self.index=0
        self.switch(0)

    def load(self,index):
        ds=self.workbench.ds
        self.loading=True
        self.index=index
        name=self.names[index]
        self.classes=ds.load_classes()
        self.colors=ds.load_class_colors()
        self.original_classes=list(self.classes)
        self.raw_signature=signature(Path(ds.label_path(name)))
        self.image_stamp=self.file_stamp(ds.image_path(name))
        self.canvas.set_image(ds.image_path(name))
        w,h=self.canvas.image_size()
        boxes=[dict(cls=c,x1=(x-bw/2)*w,y1=(y-bh/2)*h,x2=(x+bw/2)*w,y2=(y+bh/2)*h)
               for c,x,y,bw,bh in ds.read_labels(name)]
        self.background.setChecked(not boxes and ds.has_label(name))
        self.canvas.hidden.clear()
        self.canvas.set_boxes(boxes)
        self.canvas._selected=0 if boxes else -1
        self.render_classes()
        self.render_boxes()
        self.loading=False
        self.selection()
        self.dirty=False
        self.info_label.clear()
        self.update_progress()
        self.counter.setText(f"{index+1} / {len(self.names)}")
        self.first=min(max(0,index-2),max(0,len(self.names)-5))
        for i,b in enumerate(self.thumbs):
            idx=self.first+i
            b.setVisible(idx<len(self.names))
            if idx<len(self.names):
                reader=QImageReader(ds.image_path(self.names[idx]))
                if reader.size().isValid():
                    reader.setScaledSize(reader.size().scaled(266,136,Qt.KeepAspectRatio))
                b.setIcon(QIcon(QPixmap.fromImage(reader.read())))
                b.setToolTip(self.names[idx])
                b.setChecked(idx==index)
        for i,b in enumerate(self.nav):
            b.setEnabled(index>0 if i%2==0 else index+1<len(self.names))
        self.canvas.fit()
        self.status_update()

    @staticmethod
    def file_stamp(name):
        st=Path(name).stat()
        return st.st_size,st.st_mtime_ns

    def update_progress(self):
        ds=self.workbench.ds
        count=sum(ds.has_label(name) for name in self.names)
        pc=round(count*100/max(1,len(self.names)))
        self.status.setText(f"已标注 {count} / {len(self.names)} 张")
        self.percent.setText(str(pc)+"%")
        self.progress.setValue(pc)

    def go(self,index):
        if self.resolve() and index in range(len(self.names)):
            guarded(self,lambda:self.load(index))

    def render_classes(self):
        colors={k:self.colors.get(k,COLORS[i%len(COLORS)]) for i,k in enumerate(self.classes)}
        self.canvas.set_classes(self.classes)
        self.canvas.set_class_colors(colors)
        selected=max(0,self.categories.currentRow())
        self.categories.clear()
        for i,name in enumerate(self.classes):
            self.categories.addItem(QListWidgetItem(box_icon(self.canvas.class_color_for(i)),"  "+name))
        self.categories.setCurrentRow(min(selected,len(self.classes)-1))

    def choose_class(self,index):
        if index>=0:
            self.canvas.set_active_class(index)

    def add_class(self):
        name,ok=QInputDialog.getText(self,"添加类别","类别名称")
        if ok and name.strip() and name.strip() not in self.classes:
            self.classes.append(name.strip())
            self.dirty=True
            self.render_classes()
            self.categories.setCurrentRow(len(self.classes)-1)

    def rename_class(self,*_):
        i=self.categories.currentRow()
        if i<0:
            return
        old=self.classes[i]
        name,ok=QInputDialog.getText(self,"重命名类别","所有图片中的这个类别将统一改名",text=old)
        if ok and name.strip() and name.strip() not in self.classes:
            self.classes[i]=name.strip()
            if old in self.colors:
                self.colors[name.strip()]=self.colors.pop(old)
            self.dirty=True
            self.render_classes()
            self.render_boxes()

    def render_boxes(self):
        for eye in self.eyes:
            eye.hide()
            eye.deleteLater()
        self.eyes=[]
        self.boxes.clear()
        for i,box in enumerate(self.canvas.boxes()):
            n=box["cls"]
            title=self.classes[n] if n in range(len(self.classes)) else f"类别 {n}"
            item=QListWidgetItem(box_icon(self.canvas.class_color_for(n)),"  "+title)
            self.boxes.addItem(item)
            eye=btn(self.boxes,"",lambda j=i:self.toggle_box(j),"eye","plain",tip="显示或隐藏此框")
            eye.setFixedWidth(max(32,round(53*self.scale)))
            eye.setCheckable(True)
            eye.setChecked(i in self.canvas.hidden)
            item.setData(Qt.UserRole,i)
            # Keep the name visible in the item and align the eye at its trailing edge.
            eye.setParent(self.boxes.viewport())
            self.eyes.append(eye)
            eye.show()
        self.selection()
        self.align_eyes()

    def align_eyes(self,*_):
        if not hasattr(self,"boxes"):
            return
        for i,eye in enumerate(self.eyes):
            item=self.boxes.item(i)
            if not item:
                eye.hide()
                continue
            rect=self.boxes.visualItemRect(item)
            eye.setGeometry(max(0,self.boxes.viewport().width()-eye.width()-2),rect.y(),eye.width(),rect.height())

    def select_box(self,item):
        self.canvas._selected=self.boxes.row(item)
        self.canvas.update()
        self.selection()

    def toggle_box(self,i):
        self.canvas.hidden.symmetric_difference_update({i})
        self.canvas.update()

    def changed(self):
        if self.loading:
            return
        self.dirty=True
        self.canvas.hidden.clear()
        if self.canvas.boxes():
            with QSignalBlocker(self.background):
                self.background.setChecked(False)
        self.info_label.setText("尚未保存")
        self.render_boxes()

    def selection(self):
        if not self.loading and hasattr(self,"drop"):
            selected=self.canvas.selected_index()
            self.drop.setEnabled(selected>=0)
            self.precise_edit.setEnabled(selected>=0)
            self.precise_new.setEnabled(bool(self.canvas._image and self.classes))

    def precise(self,add=False):
        from .frames import Frame
        canvas=self.canvas
        boxes=canvas.boxes()
        i=-1 if add else canvas.selected_index()
        if not canvas._image or not self.classes or not add and not 0<=i<len(boxes):
            return self.info("请先载入图片，再选择类别或现有标注框")
        cls=canvas._active_class if add else boxes[i]["cls"]
        if cls not in range(len(self.classes)):
            return self.info("请先选择有效类别")
        area=()
        if not add:
            box=boxes[i]
            x,x2=sorted((round(box["x1"]),round(box["x2"])))
            y,y2=sorted((round(box["y1"]),round(box["y2"])))
            area=(x,y,max(1,x2-x),max(1,y2-y))
        original=self.index
        def receive(frame,region):
            if original!=self.index or boxes!=canvas.boxes():
                raise ValueError("当前标注已更改，请重新选取")
            x,y,w,h=region
            change=dict(cls=cls,x1=x,y1=y,x2=x+w,y2=y+h)
            if add:
                boxes.append(change)
            else:
                boxes[i]=change
            canvas.set_boxes(boxes)
            canvas._selected=len(boxes)-1 if add else i
            canvas.selectionChanged.emit()
            self.boxes.setCurrentRow(canvas._selected)
        label="新建标注" if add else "微调标注"
        image=canvas._image
        frame=Frame(image,[0,0,*canvas.image_size()],"数据集")
        quality="JPEG 已压缩" if self.names[original].lower().endswith((".jpg",".jpeg")) else ""
        page=self.shell.open("pixels",frame=frame,region=area,accept=receive,title=label,
                             quality=quality,apply_text="应用到标注")
        page.context.setToolTip(self.classes[cls])
        page.message("标注类别　"+self.classes[cls])
        page.image.boxes=[((b["x1"],b["y1"],b["x2"]-b["x1"],b["y2"]-b["y1"]),
                           canvas._class_name(b["cls"]),canvas.class_color_for(b["cls"]).name())
                          for j,b in enumerate(boxes) if j!=i and j not in canvas.hidden]
        return page

    def no_scene(self,enabled):
        if self.loading:
            return
        if enabled and self.canvas.boxes():
            if QMessageBox.question(self,"无场景","清空本图标注框并标记为无场景？保存标注后生效。")!=QMessageBox.Yes:
                with QSignalBlocker(self.background):
                    self.background.setChecked(False)
                return
            self.canvas.set_boxes([])
        self.dirty=True
        self.info_label.setText("尚未保存")

    def save(self):
        if not 0<=self.index<len(self.names):
            return False
        ds=self.workbench.ds
        name=self.names[self.index]
        path=Path(ds.label_path(name))
        if (signature(path)!=self.raw_signature or ds.load_classes()!=self.original_classes or
                self.file_stamp(ds.image_path(name))!=self.image_stamp):
            raise ValueError("图片、类别或标注文件已改变，请先重新载入")
        w,h=self.canvas.image_size()
        if not w or not h:
            raise ValueError("图片无法读取，不能覆盖标注")
        rows=[]
        for b in self.canvas.boxes():
            x1,x2=sorted((max(0,b["x1"]),min(w,b["x2"])))
            y1,y2=sorted((max(0,b["y1"]),min(h,b["y2"])))
            if not (0<=x1<x2<=w and 0<=y1<y2<=h and b["cls"] in range(len(self.classes))):
                raise ValueError("请检查标注框的范围与类别")
            rows.append(f"{b['cls']} {(x1+x2)/2/w:.6f} {(y1+y2)/2/h:.6f} {(x2-x1)/w:.6f} {(y2-y1)/h:.6f}\n")
        if not rows and self.raw_signature is not None and not self.background.isChecked():
            raise ValueError("清空标注后请勾选“标记为无场景”，或保留至少一个标注框。")
        if self.original_classes!=self.classes:
            if not ds.save_classes(self.classes):
                raise ValueError("无法写入类别")
            self.original_classes=list(self.classes)
            if self.colors and not ds.save_class_colors(self.colors):
                raise ValueError("无法写入类别颜色")
        if rows or self.background.isChecked():
            write_file(path,"".join(rows).encode("utf-8"))
        self.raw_signature=signature(path)
        self.dirty=False
        self.update_progress()
        self.info_label.setText("已保存")
        return True

    def predict(self):
        if self.switch(2) is not False and self.mode==2:
            self.mount(3)

    def zoom_menu(self):
        menu=QMenu(self)
        menu.addAction("适应画布",self.canvas.fit)
        for value in (.5,1,1.5,2,3):
            menu.addAction(f"{value:.0%}",lambda checked=False,v=value:self.canvas.change_zoom(v/self.canvas.devicePixelRatioF()))
        menu.exec(self.zoom.mapToGlobal(self.zoom.rect().bottomLeft()))
        menu.deleteLater()
