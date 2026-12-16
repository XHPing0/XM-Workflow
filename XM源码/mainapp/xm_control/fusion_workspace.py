"""Shared full-size sample editor. Frame ownership stays with the invoking workflow."""
from PySide6.QtCore import Qt, QTimer, QSignalBlocker
from PySide6.QtGui import QKeySequence, QShortcut, QIcon
from PySide6.QtWidgets import QFrame, QWidget, QLayout

from .fusion_capture import Job, Region
from .fusion_kit import Board, Segments, btn, font, text, icon, integer, select, row_layout, ellipsis, MUTED, ACCENT
from .fusion_motion import Tween
from .fusion_node import Draft
from .fusion_pixels import PixelView, contains, STEPS

STYLE = """
#pixelBar, #pixelFoot, #pixelDock {background:white;border:none;}
#pixelBar {border-bottom:1px solid #e2e7f0;}
#pixelFoot {border-top:1px solid #e2e7f0;}
#pixelDock {border-left:1px solid #dce2ef;}
#pixelBar QPushButton, #pixelFoot QPushButton {padding:0 9px;border-radius:9px;}
#pixelBar QPushButton[kind=plain] {padding:0 4px;}
#pixelBar QPushButton#tryOnce {border:1px solid #6979ff;color:#3749ee;}
#pixelBar QPushButton#tryOnce:disabled {color:#8a94ae;border-color:#dbe0ec;}
#pixelFoot #keyHint {color:#5b6579;}
#pixelBar QComboBox {background:white;border:none;padding:0 0 0 4px;}
#fusionPage #pixelDock QScrollArea {border:none;background:white;border-radius:0;}
#fusionPage #pixelDock QScrollBar:vertical {width:6px;}
#fusionPage #pixelDock QSpinBox {padding:0 0 0 5px;}
#fusionPage QLabel#pixelMessage {background:#203049;color:white;padding:7px 14px;border-radius:8px;}
"""


class Fields(Region):
    """Integer X/Y/W/H editors. Programmatic changes can't mutate a draft."""
    def __init__(self, parent, changed):
        self.widget=QWidget(parent)
        self.widget.setStyleSheet("background:transparent;")
        row=row_layout(self.widget,7)
        self.fields=[]
        self.labels=[]
        for i,name in enumerate(("X","Y","宽","高")):
            label=text(self.widget,name,14,color=MUTED)
            row.addWidget(label)
            self.labels.append(label)
            field=integer(self.widget,0 if i<2 else 1,0 if i<2 else 1,32768)
            field.setFont(font(14))
            field.setFixedSize(93,34)
            field.setKeyboardTracking(False)
            field.setAccessibleName(("X 坐标","Y 坐标","宽度","高度")[i])
            field.valueChanged.connect(changed)
            row.addWidget(field)
            self.fields.append(field)
        row.addWidget(text(self.widget,"px",13,color=MUTED))

    def point_mode(self, on):
        for i in (2,3):
            self.fields[i].setVisible(not on)
            self.labels[i].setVisible(not on)


def tool(parent, title, fn, glyph="", tip="", kind="plain"):
    b=btn(parent,title,fn,glyph,kind,tip=tip,px=14,size=18)
    b.setFixedHeight(35)
    b.setFocusPolicy(Qt.NoFocus)
    return b


class Header(QFrame):
    def mousePressEvent(self, event):
        if event.button()==Qt.LeftButton and self.window().windowHandle():
            self.window().windowHandle().startSystemMove()


class PixelPage(Draft):
    """The same focus, coordinate and zoom controls for every capture/picking entry."""
    def __init__(self,shell,*,node=None,frame=None,source=None,mode="area",region=(),point=(),
                 title="视觉工作台",accept=None,bounds=(),lab=False,expanded=False,apply_text=None,quality=""):
        if node is None:
            Board.__init__(self,shell)
            self.node=None
            self.workflow=self.host.active_script
            self.original={}
            self.dirty=False
        else:
            super().__init__(shell,node)
        self.lab=lab
        self.receiver=accept
        self.frame=None
        self.bound_source=source
        self.bounds=()
        self.work=Job(self)
        self.saved_state=None
        self.action_mode=mode
        self.initial=(region, point)
        self.quality=quality or ("JPEG 已压缩" if frame and "JPEG" in frame.source else "")
        self.setStyleSheet(self.styleSheet()+STYLE)
        self.header=Header(self)
        self.header.setObjectName("pixelBar")
        bar=self.bar_layout=row_layout(self.header,8,0)
        bar.setContentsMargins(17,0,14,0)
        bar.setSizeConstraint(QLayout.SetNoConstraint)
        self.brand=text(self.header,"XM",22,True)
        bar.addWidget(self.brand)
        self.back_button=tool(self.header,title,self.go_back,"left","返回")
        self.back_button.setFont(font(17,True))
        bar.addWidget(self.back_button)
        self.source=tool(self.header,"选择画面",self.choose_source,"chevron-down","选择画面来源")
        self.source.setLayoutDirection(Qt.RightToLeft)
        self.source.setVisible(lab)
        bar.addWidget(self.source)
        self.context=text(self.header,"",13,color=MUTED)
        bar.addWidget(self.context)
        bar.addStretch()
        if lab:
            self.tools=Segments(self.header,[" 框选"," 截取模板"," 取点"," 取色"])
            for ctrl,glyph in zip(self.tools.controls,("scan","layers","crosshair","pipette")):
                ctrl.setIcon(icon(glyph,size=19))
                ctrl.setFocusPolicy(Qt.NoFocus)
            self.tools.setFixedSize(406,40)
            self.tools.changed.connect(self.tool_changed)
            bar.addWidget(self.tools)
            bar.addStretch()
        self.fetch=tool(self.header,"",self.refresh_image,"refresh","刷新画面")
        self.fetch.setVisible(lab or bool(source))
        bar.addWidget(self.fetch)
        self.image=PixelView(self)
        self.minus=tool(self.header,"",lambda:self.step(False),"minus","缩小 · Alt")
        self.plus=tool(self.header,"",lambda:self.step(True),"plus","放大 · Ctrl")
        self.zoom=select(self.header,[("适应",0.)]+[(f"{z*100:g}%",z) for z in STEPS])
        self.zoom.setFixedSize(92,34)
        self.zoom.setFont(font(14))
        self.zoom.setFocusPolicy(Qt.ClickFocus)
        self.zoom.currentIndexChanged.connect(self.zoom_view)
        self.zoom.activated.connect(self.recenter_fit)
        self.full=tool(self.header,"",self.fullscreen,"scan","全屏 · F11")
        for b in (self.minus,self.zoom,self.plus,self.full):
            bar.addWidget(b)
        self.footer=QFrame(self)
        self.footer.setObjectName("pixelFoot")
        bottom=self.foot_layout=row_layout(self.footer,13)
        bottom.setContentsMargins(20,0,18,0)
        bottom.setSizeConstraint(QLayout.SetNoConstraint)
        self.roi=Fields(self.footer,self.change_roi)
        self.edit=Fields(self.footer,self.change_active)
        bottom.addWidget(self.roi.widget)
        bottom.addWidget(self.edit.widget)
        self.edit.widget.hide()
        self.picked_info=text(self.footer,"",13,True,ACCENT)
        bottom.addWidget(self.picked_info)
        bottom.addStretch()
        self.hint=text(self.footer,"滚轮缩放　右键拖动画面　方向键微调 1 px",13,color=MUTED)
        self.hint.setObjectName("keyHint")
        bottom.addWidget(self.hint)
        bottom.addStretch()
        self.cancel_button=tool(self.footer,"取消" if mode!="view" else "返回",self.cancel,tip="取消 · Esc",kind="outline")
        self.cancel_button.setFixedWidth(87)
        bottom.addWidget(self.cancel_button)
        self.save=tool(self.footer,apply_text or ("应用到卡片" if lab else "确认选取"),self.safe_apply,"check","确认 · Enter","primary")
        self.save.setFocusPolicy(Qt.ClickFocus)  # Commit pending spin edits before clicked().
        self.save.setFixedWidth(143)
        self.save.setVisible(mode!="view")
        bottom.addWidget(self.save)
        self.message_label=text(self,"",13)
        self.message_label.setObjectName("pixelMessage")
        self.message_label.hide()
        self.message_timer=QTimer(self,singleShot=True,interval=3700)
        self.message_timer.timeout.connect(self.message_label.hide)
        self.dock=QFrame(self)
        self.dock.setObjectName("pixelDock")
        self.slide=Tween(self, self.layout_image, float(expanded and lab),200)
        self.dock.setVisible(bool(self.slide.value))
        self.viewport=Segments(self.footer,["捕获区域","完整窗口"])
        self.viewport.setFixedSize(179,35)
        bottom.insertWidget(3,self.viewport)
        self.viewport.changed.connect(self.redraw)
        self.viewport.hide()
        self.image.picked.connect(self.picked)
        self.image.clicked.connect(self.point)
        self.image.nudged.connect(self.move_point)
        self.image.editing.connect(self.begin_edit)
        self.image.preview.connect(self.show_preview)
        self.image.drag_cancelled.connect(self.show_fields)
        self.image.magnification.connect(self.zoom_status)
        self.image.accepted.connect(self.safe_apply)
        self.image.cancelled.connect(self.cancel)
        self.image.warning.connect(self.message)
        self.shortcuts=[]
        for key,fn in (("F11",self.fullscreen),("Esc",self.cancel)):
            hotkey=QShortcut(QKeySequence(key),self)
            hotkey.setContext(Qt.WidgetWithChildrenShortcut)
            hotkey.activated.connect(fn)
            self.shortcuts.append(hotkey)
        self.setFocusProxy(self.image)
        if frame is not None and not lab:
            self.install_frame(frame,bounds)
        elif not lab:
            self.save.setEnabled(False)
            if source:
                QTimer.singleShot(0,self,self.refresh_image)

    def message(self,msg):
        self.message_label.setMaximumWidth(max(200,self.image.width()-32))
        ellipsis(self.message_label,str(msg),self.message_label.maximumWidth()-32)
        self.message_label.adjustSize()
        self.message_label.move(max(8,(self.image.width()-self.message_label.width())//2),
                                self.footer.y()-self.message_label.height()-16)
        self.message_label.show()
        self.message_label.raise_()
        self.message_timer.start()

    def fullscreen(self):
        if self.saved_state is None:
            self.saved_state=self.host.windowState()
            self.host.showFullScreen()
            self.full.setIcon(icon("restore",size=18))
            self.full.setToolTip("退出全屏 · F11")
        else:
            self.host.setWindowState(self.saved_state)
            self.saved_state=None
            self.full.setIcon(icon("scan",size=18))
            self.full.setToolTip("全屏 · F11")
        self.image.setFocus()

    def activate(self,visible):
        if visible:
            self.image.setFocus()
        elif self.saved_state is not None:
            self.fullscreen()

    def go_back(self):
        self.shell.back()

    def safe_apply(self):
        if self.action_mode=="view" and not self.lab:
            self.cancel()
        elif self.save.isEnabled():
            try:
                self.apply()
            except (ValueError,OSError,RuntimeError,KeyError,TypeError,IndexError) as exc:
                self.message(str(exc))

    def layout_image(self,*_):
        if not hasattr(self,"slide"):
            return
        w,h=self.width(),self.height()
        wide=w>=1450
        top=60 if wide else 53
        bot=69 if wide else 60
        self.header.setGeometry(0,0,w,top)
        self.footer.setGeometry(0,h-bot,w,bot)
        panel=min(462,max(350,round(w*.28)))
        remaining=w-round(panel*self.slide.value)
        self.dock.setGeometry(remaining,top,panel,h-top-bot)
        self.dock.setVisible(self.slide.value>0.)
        self.image.setGeometry(0,top,remaining,h-top-bot)

    def resized(self):
        if not hasattr(self,"slide"):
            return
        w=self.width()
        narrow=w<1240
        slim=w<1060
        self.bar_layout.setSpacing(4 if narrow else 9)
        self.bar_layout.setContentsMargins(10 if narrow else 18,0,9 if narrow else 15,0)
        self.foot_layout.setContentsMargins(11 if narrow else 22,0,11 if narrow else 20,0)
        self.brand.setVisible(not self.lab or w>=1080)
        self.context.setVisible(not self.lab or w>=1320)
        self.hint.setVisible(w>=1380 or self.action_mode=="view")
        self.foot_layout.setSpacing(7 if slim else 13)
        self.save.setFixedWidth(119 if slim else 143)
        self.cancel_button.setFixedWidth(66 if slim else 87)
        self.zoom.setFixedWidth(87 if narrow else 96)
        if self.lab:
            self.tools.setFixedWidth(244 if slim else 304 if narrow else 386)
            self.tools.controls[1].setText("模板" if slim else " 截取模板")
            self.tools.setFixedHeight(36 if narrow else 41)
            for i,b in enumerate(self.tools.controls):
                b.setIcon(icon(("scan","layers","crosshair","pipette")[i],size=18) if not narrow else QIcon())
        self.layout_image()
        for field in (*self.roi.fields,*self.edit.fields):
            field.setFixedWidth(80 if slim else 93)
            field.fit_value()

    def zoom_status(self):
        with QSignalBlocker(self.zoom):
            value=self.image.zoom
            i=self.zoom.findData(value)
            # Reuse one entry for the current wheel zoom, without collecting a history.
            custom=1+len(STEPS)
            if i<0:
                i=custom
                if self.zoom.count()==custom:
                    self.zoom.addItem("")
                self.zoom.setItemText(i,f"{value:.1%}" if value<1 else f"{value:.0%}")
                self.zoom.setItemData(i,value)
            elif i<custom and self.zoom.count()>custom:
                self.zoom.removeItem(custom)
            self.zoom.setCurrentIndex(i)
        self.zoom.setToolTip(f"当前显示比例 {self.image.ratio()*self.image.devicePixelRatioF():.1%} · 原始像素 100%")
        self.plus.setEnabled(self.image.zoom<STEPS[-1])

    def step(self,up):
        self.image.step_zoom(up)
        self.image.setFocus()

    def zoom_view(self,*_):
        self.image.change_zoom(self.zoom.currentData())
        self.image.setFocus()

    def recenter_fit(self,index):
        # Choosing Fit again after panning doesn't change the combo index.
        if index==0 and not self.image.pan.isNull():
            self.zoom_view()

    def choose_source(self):
        pass

    def refresh_image(self):
        if self.lab:
            self.stop()
            self.capture()
            return
        if not self.bound_source:
            return
        def done(frame,error):
            self.fetch.setEnabled(True)
            if error:
                self.save.setEnabled(False)
                return self.message(error)
            try:
                self.install_frame(frame,self.bound_source.region)
            except (ValueError,TypeError,OSError) as exc:
                self.save.setEnabled(False)
                self.message(exc)
        if self.work.submit(self.bound_source.grab,done):
            self.fetch.setEnabled(False)
            self.save.setEnabled(False)

    def install_frame(self,frame,bounds):
        bounds=tuple(bounds or frame.rect)
        if not contains(frame.rect,bounds) or tuple(frame.rect[2:])!=frame.image.size().toTuple():
            raise ValueError("捕获区域已变化，请重新绑定窗口。")
        self.frame,self.bounds=frame,bounds
        self.viewport.setVisible(self.bounds!=tuple(frame.rect))
        self.redraw()
        region,point=self.initial
        self.initial=((),())
        if not region and self.image.region:
            region=self.image.region
        if not point and self.image.point:
            point=self.image.point
        self.roi.set(region if contains(self.bounds,region) else self.bounds)
        self.image.set_mode(self.action_mode,self.roi.value(),point)
        self.show_fields()
        self.image.setFocus()

    def redraw(self,*_):
        if self.frame:
            area=self.frame.rect if self.viewport.index() else self.bounds
            self.image.show_frame(self.frame,area,self.bounds)
            self.context.setText(f"{area[2]} × {area[3]}"+("  ·  "+self.quality if self.quality else ""))
            self.context.setToolTip(f"{self.frame.source} · 起点 ({area[0]}, {area[1]})")
            if _:
                self.image.setFocus()

    def show_fields(self):
        mode=self.action_mode
        pt=mode in ("point","color")
        self.roi.widget.setVisible(mode=="area")
        self.edit.widget.setVisible(pt or mode=="template")
        self.edit.point_mode(pt)
        if mode=="view":
            self.picked_info.setText("只读预览")
        elif pt:
            self.picked_info.setText("点击原图取点")
            if self.image.point:
                self.show_preview((*self.image.point,1,1))
            elif self.bounds:
                self.edit.set((*self.bounds[:2],1,1))
        else:
            self.picked_info.setText("模板区域" if mode=="template" else "")
            if self.image.region:
                self.show_preview(self.image.region)
            elif self.bounds and mode=="template":
                self.edit.set((*self.bounds[:2],min(self.bounds[2],3),min(self.bounds[3],3)))
        if not self.lab:
            self.save.setEnabled(bool(self.image.region or self.image.point))

    def begin_edit(self):
        self.message_label.hide()

    def show_preview(self,rect):
        if self.action_mode in ("point","color"):
            self.edit.set(rect)
            x,y=rect[:2]
            if self.frame and contains(self.bounds,(x,y,1,1)):
                self.picked_info.setText(self.frame.rgb(x,y))
        elif self.action_mode=="template":
            self.edit.set(rect)
        else:
            self.roi.set(rect)

    def change_active(self,*_):
        if self.frame:
            values=self.edit.value()
            if not contains(self.bounds,values):
                self.show_fields()
                return self.message("选取位置超出捕获范围")
            self.begin_edit()
            if self.action_mode=="template":
                self.picked(values)
            else:
                self.move_point(values[:2])

    def change_roi(self,*_):
        if self.frame:
            self.picked(self.roi.value())

    def picked(self,rect):
        if not contains(self.bounds,rect):
            self.show_fields()
            return self.message("选区超出捕获范围")
        self.image.region=tuple(rect)
        self.show_fields()
        self.image.update()

    def point(self,pt):
        self.image.point=tuple(pt)
        self.show_fields()
        self.image.update()

    def move_point(self,pt):
        self.point(pt)

    def apply(self):
        if not self.frame or not self.receiver:
            return
        point=self.action_mode in ("point","color")
        value=self.image.point if point else self.image.region
        if not value or not contains(self.bounds, (*value,1,1) if point else value):
            return self.message("请先在有效区域内选取")
        if self.bound_source:
            self.bound_source.validate()
        if self.receiver(self.frame,value) is not False:
            self.shell.back()

    def shutdown(self):
        super().shutdown()
        self.work.close()
