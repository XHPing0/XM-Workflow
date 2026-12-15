"""The light run manager reuses XM's overlay, position handling and exact runtime callbacks."""
from PySide6.QtCore import Qt,QRectF,QSize,QPointF
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import QFrame,QScrollArea,QWidget,QPushButton,QMenu
from mainapp.zujian import run_manager as rm
from .fusion_style import ACCENT,INK,MUTED,font,icon


def create_overlay(host,cfg):
    if not (getattr(host,"_saved_settings",{}) or {}).get(rm.CONFIG_KEY) and cfg==rm.normalize_config({}):
        # Only fresh installations start at the atlas dimensions. Never overwrite a saved preference.
        cfg=dict(cfg,宽度=658,行高=72,字体大小=21,圆角=25,不透明度=98,强调色=ACCENT)
        host._run_manager_cfg=cfg
    return rm.RunManagerOverlay(cfg,panel_class=lambda settings,parent:Panel(settings,parent,host))


def control(parent,title,callback):
    b=QPushButton(parent)
    b.setAutoDefault(False)
    b.setAccessibleName(title)
    b.setToolTip(title)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda checked=False:callback())
    return b


class LockIndicator:
    def __init__(self,panel):
        self.panel=panel

    def set_on(self,value,dim):
        self.panel._cfg["锁定"]=value
        self.panel.update()


class Row(QWidget):
    def __init__(self,panel,name):
        super().__init__(panel.body)
        self.panel,self.name=panel,name
        self._info={}
        self.last=None
        self.start=control(self,"运行",self.toggle)
        self.setToolTip(name)
        self.show()

    def configure(self):
        self.last=None
        self.update_info(self._info)

    def toggle(self):
        p=self.panel
        if p.preview:
            for row in p.demo:
                if row["name"]==self.name:
                    on=not bool(row.get("active"))
                    row.update(active=on,state="running" if on else "idle",elapsed=0)
            p.populate(p.demo)
        elif self._info.get("state") not in ("stopping","finalizing"):
            p.call("toggle",self.name)

    def update_info(self,item):
        state=item.get("state","idle")
        active=bool(item.get("active",rm.is_active_state(state)))
        self._info=dict(item)
        key=(state,active,int(item.get("elapsed") or 0))
        if key==self.last:
            return
        if not self.last or key[:2]!=self.last[:2]:
            side=max(19,min(self.height()-5,round(self.height()*.68)))
            s=self.panel.factor
            self.start.setGeometry(self.width()-side-round(13*s),(self.height()-side)//2,side,side)
            self.start.setIconSize(QSize(round(side*.49),round(side*.49)))
            self.start.setIcon(icon("stop" if active else "play","#df3a24" if active else self.panel.accent,28))
            action="解除热键等待" if state=="armed" else "停止" if active else "运行"
            self.start.setEnabled(state not in ("stopping","finalizing"))
            self.start.setAccessibleName(action+" "+self.name)
            self.start.setToolTip(action+" "+self.name)
            bg="#ffe2de" if active else "#e6eaff"
            hover="#ffc4ba" if active else "#ccd4ff"
            self.start.setStyleSheet(f"QPushButton{{border:0;background:{bg};border-radius:{side//2}px;}}"
                                      f"QPushButton:hover{{background:{hover};}}")
        self.last=key
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            host=self.panel
            cfg,c=host._cfg,host._colors
            state=self._info.get("state","idle")
            w,h=self.width(),self.height()
            s=host.factor
            if self.underMouse():
                hover=QColor(c["accent"])
                hover.setAlpha(11)
                p.fillRect(self.rect(),hover)
            shade=QColor(c["text"])
            shade.setAlpha(26)
            p.setPen(shade)
            p.drawLine(0,h-1,w,h-1)
            tint={"armed":"#dc8b08","running":"#08a65a","idle":"#8e9bb5","failed":"#e84449"}.get(state,
                         rm.state_color(state).name())
            glyph=("calendar" if "每日" in self.name else "bag" if "背包" in self.name else
                   "home" if "主页" in self.name else "workflow")
            px=max(10,min(cfg["字体大小"],h*.42,w/21))
            x=round(13*s)
            if w>315:
                size=round(min(h*.55,34*s))
                icon(glyph,c["text_qss"],size).paint(p,x,(h-size)//2,size,size)
                x+=size+round(22*s)
            right=self.start.x()-round(12*s)
            p.setFont(font(px))
            p.setPen(c["text"])
            if cfg["运行耗时"] and w>=305:
                elapsed=rm._fmt_elapsed(self._info.get("elapsed",0))
                span=max(52,round(px*3.6),p.fontMetrics().horizontalAdvance(elapsed)+4)
                if state in ("running","starting","finalizing","completed"):
                    p.drawText(QRectF(right-span,0,span,h),Qt.AlignCenter,elapsed)
                right-=span+round(14*s)
            if cfg["状态文字"]:
                p.setPen(QColor(tint))
                text=rm.state_label(state)
                span=round(px*4.75)
                right-=span
                p.drawText(QRectF(right,0,span,h),Qt.AlignVCenter|Qt.AlignLeft,
                           p.fontMetrics().elidedText(text,Qt.ElideRight,span))
            if cfg["状态点"]:
                radius=max(4,8*s)
                right-=radius*2+round(11*s)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(tint))
                p.drawEllipse(QPointF(right+radius,h/2),radius,radius)
            p.setPen(c["text"])
            p.setFont(font(px,True))
            width=max(1,round(right-14*s-x))
            p.drawText(QRectF(x,0,width,h),Qt.AlignVCenter|Qt.AlignLeft,
                       p.fontMetrics().elidedText(self.name,Qt.ElideRight,width))
        finally:
            p.end()


class Panel(QFrame):
    def __init__(self,cfg,parent,host):
        super().__init__(parent)
        self.host=host
        self.preview=self.collapsed=False
        self.demo,self.real=[],[]
        self.rows={}
        self.active_count=0
        self.scroll=QScrollArea(self)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(False)
        self.body=QWidget()
        self.scroll.setWidget(self.body)
        self.scroll.setStyleSheet("QScrollArea,QScrollArea QWidget{background:transparent;border:0}"
                                  "QScrollBar:vertical{background:transparent;width:5px}"
                                  "QScrollBar::handle{background:#c6cbdf;border-radius:2px}"
                                  "QScrollBar::add-line,QScrollBar::sub-line{height:0}")
        self.lock_badge=LockIndicator(self)
        self.logo=control(self,"返回主窗口",lambda:self.call("activate_main"))
        self.title=control(self,"运行管理设置",lambda:self.call("setup"))
        self.pin=control(self,"切换置顶",self.always)
        self.fold=control(self,"收起或展开",self.collapse)
        self.close_button=control(self,"隐藏运行管理",lambda:self.call("close"))
        self.all=control(self,"全部运行",lambda:self.batch(True))
        self.stop=control(self,"全部停止",lambda:self.batch(False))
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        self.apply_config(cfg)

    def call(self,name,*args):
        cb=getattr(self,"on_"+name,None)
        if callable(cb):
            cb(*args)

    def menu(self,pos):
        m=QMenu(self)
        m.addAction("返回主窗口",lambda:self.call("activate_main"))
        m.addAction("运行管理设置",lambda:self.call("setup"))
        m.addAction("取消锁定" if self._cfg["锁定"] else "锁定位置",self.host._run_manager_toggle_lock).setEnabled(not self.preview)
        m.addAction("隐藏",lambda:self.call("close"))
        m.exec(self.mapToGlobal(pos))
        m.deleteLater()

    def collapse(self):
        self.collapsed=not self.collapsed
        self.arrange()
        self.parentWidget()._resize_to_panel()

    def always(self):
        if not self.preview:
            self.host._run_manager_apply_config(dict(self._cfg,置顶显示=not self._cfg["置顶显示"]))

    def batch(self,on):
        if self.preview:
            for item in self.demo:
                item.update(active=on,state="running" if on else "idle",elapsed=0)
            self.populate(self.demo)
        else:
            self.call("start_all" if on else "stop_all")

    def apply_config(self,config):
        self._cfg=cfg=rm.normalize_config(config)
        self._colors=c=rm.theme_colors(dict(cfg,主题="亮色") if cfg["主题"]=="跟随软件" else cfg)
        self.factor=max(.5,min(1.15,cfg["宽度"]/658,cfg["最大高度"]/250))
        if cfg["主题"] in ("跟随软件","亮色"):
            c.update(bg=QColor("white"),text=QColor(INK),text_qss=INK)
            if cfg["总控背景色"]==rm.DEFAULT_CONFIG["总控背景色"]:
                c["seg_bg"]="#e9ecf4"
        self.accent=c["accent_qss"]
        self.logo.setText("XM")
        self.title.setText("预览中" if self.preview else "运行管理")
        for b in (self.title,self.logo,self.pin,self.fold,self.close_button):
            b.setStyleSheet(f"QPushButton{{color:{c['text_qss']};border:0;background:transparent;border-radius:8px;}}"
                            f"QPushButton:hover{{background:{c['row_hover']};}}")
        for b,text,bg,fg in ((self.all,"全部运行",self.accent,"white"),
                             (self.stop,"全部停止",c["seg_bg"],c["text_qss"])):
            b.setText(text)
            b.setStyleSheet(f"QPushButton{{color:{fg};border:0;background:{bg};border-radius:{round(15*self.factor)}px;}}"
                            f"QPushButton:hover{{background:{c['seg_thumb']};color:{c['text_qss']};}}")
        self.arrange()

    def set_rows(self,rows):
        self.real=[dict(r) for r in rows]
        if not self.preview:
            self.populate(self.real)

    def set_preview(self,on,demo_rows=None):
        self.preview=bool(on)
        self.demo=[dict(r) for r in (demo_rows or self.real or rm.build_demo_rows())] if on else []
        self.pin.setEnabled(not on)
        self.title.setText("预览中" if on else "运行管理")
        self.populate(self.demo if on else self.real)

    def populate(self,items):
        names=[str(item["name"]) for item in items]
        if names!=list(self.rows):
            for r in self.rows.values():
                r.hide()
                r.deleteLater()
            self.rows={name:Row(self,name) for name in names}
            self.arrange()
        for item in items:
            self.rows[item["name"]].update_info(item)
        count=sum(i.get("state") in rm.LIVE_STATES for i in items)
        if count!=self.active_count:
            self.active_count=count
            self.update()

    def retranslate(self):
        self.apply_config(self._cfg)

    def shadow_spec(self):
        return rm.RunManagerPanel.shadow_spec(self)

    def arrange(self):
        cfg,c,s=self._cfg,self._colors,self.factor
        w=cfg["宽度"]
        self.head=max(32,round(68*s))
        self.footer=round(87*s) if not self.collapsed and cfg["总控按钮"] else 0
        h=cfg["行高"]
        gap=round(8*s)
        pad=round(20*s)
        available=max(0,cfg["最大高度"]-self.head-self.footer)
        if available and not self.collapsed:
            h=min(h,max(26,available-gap-round(10*s)))
        self.body_height=min(available,max(len(self.rows),1)*(h+gap)+round(18*s)) if not self.collapsed else 0
        self.setFixedSize(w,self.head+self.body_height+self.footer)
        self.logo.setGeometry(round(11*s),0,round(86*s),self.head)
        self.logo.setFont(font(33*s,True))
        self.title.setGeometry(round(115*s),0,min(w-round(299*s),round(145*s)),self.head)
        self.title.setFont(font(24*s,True))
        self.pin.setIcon(icon("pin",self.accent if cfg["置顶显示"] else c["text_qss"],26))
        self.fold.setIcon(icon("plus" if self.collapsed else "minus",c["text_qss"],26))
        self.close_button.setIcon(icon("close",c["text_qss"],26))
        for i,b in enumerate((self.close_button,self.fold,self.pin)):
            b.setVisible(bool(cfg["红绿灯"]) or (b is self.fold and self.collapsed))
            b.setGeometry(w-round((70+57*i)*s),0,round(55*s),self.head)
            b.setIconSize(QSize(round(25*s),round(25*s)))
        self.scroll.setVisible(bool(self.body_height and self.rows))
        self.scroll.setGeometry(pad,self.head,w-2*pad,self.body_height)
        bw=w-2*pad-7
        self.body.resize(bw,len(self.rows)*(h+gap)+round(18*s))
        for i,row in enumerate(self.rows.values()):
            row.setGeometry(6,round(10*s)+i*(h+gap),bw-9,h+gap)
            row.configure()
        bw=round(143*s)
        for i,b in enumerate((self.stop,self.all)):
            b.setGeometry(w-round(28*s)-(i+1)*bw-i*round(12*s),self.height()-self.footer+round(17*s),
                          bw,round(51*s))
            b.setVisible(bool(self.footer))
            b.setFont(font(max(11,min(21*s,cfg["字体大小"])),True))
        self.update()

    def paintEvent(self,e):
        p=QPainter(self)
        try:
            cfg,c,s=self._cfg,self._colors,self.factor
            p.setRenderHint(QPainter.Antialiasing)
            r=QRectF(self.rect()).adjusted(1,1,-1,-1)
            radius=cfg["圆角"]
            bg=QColor(c["bg"])
            bg.setAlpha(round(cfg["不透明度"]*2.55))
            edge=QColor(c["text"])
            edge.setAlpha(24)
            p.setPen(QPen(c["stroke"],cfg["描边粗细"]) if cfg["内描边"] else QPen(edge,1))
            p.setBrush(bg)
            p.drawRoundedRect(r,radius,radius)
            p.setPen(QPen(edge,1))
            p.drawLine(round(113*s),round(19*s),round(113*s),round(49*s))
            if not self.collapsed:
                p.drawLine(1,self.head,self.width()-1,self.head)
            if self.width()>290:
                side=round(32*s)
                icon("lock" if cfg["锁定"] else "grip",MUTED,32).paint(p,
                    int(self.width()*.54-side/2),int((self.head-side)/2),side,side)
            if self.footer:
                y=self.height()-self.footer
                p.drawLine(1,y,self.width()-1,y)
                p.setPen(c["text"])
                p.setFont(font(max(10,19*s)))
                msg=(f"{len(self.rows)} 个工作流 · {self.active_count} 个运行中" if self.width()>425
                     else f"运行 {self.active_count}/{len(self.rows)}" if self.width()>=270 else f"{self.active_count}/{len(self.rows)}")
                p.drawText(QRectF(25*s,y,self.all.x()-28*s,self.footer),Qt.AlignLeft|Qt.AlignVCenter,msg)
            if not self.rows and self.body_height:
                p.setPen(c["text"])
                p.setFont(font(max(11,19*s)))
                p.drawText(QRectF(0,self.head,self.width(),self.body_height),Qt.AlignCenter,"暂无工作流")
        finally:
            p.end()
