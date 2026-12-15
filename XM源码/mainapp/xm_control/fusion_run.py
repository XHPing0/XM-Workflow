"""Embedded run overview. Read-only transport controls never touch execution."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import time
import sqlite3

from PySide6.QtCore import Qt, QTimer, QRectF, QSize
from PySide6.QtGui import QPainter, QPainterPath, QColor, QPen, QImage, QIcon, QPixmap
from PySide6.QtWidgets import (QWidget, QFrame, QLabel, QPushButton, QListWidget,
                               QMenu, QSlider)

from .fusion_style import font, icon, mcp_text, shadow, INK, ACCENT
from .fusion_run_feed import Snapshot, load, decode, event_track, active_key
from .fusion_run_timeline import Tracks, TRACKS
from .player import clock, NAMES
from .run_overview import control_run
from .center import STATES

PANEL = "QFrame#surface {background:white; border:1px solid #dfe4ee; border-radius:16px}"
CLEAR = """QPushButton {border:0; border-radius:8px; background:transparent; color:#181b27}
QPushButton:hover {background:#eff1ff} QPushButton:pressed {background:#e2e5ff}
QPushButton:disabled {color:#858da1} QPushButton:focus {border:1px solid #737df3}"""
NAV = CLEAR + "QPushButton {text-align:left;padding-left:13px}"
ACTIVE = NAV + "QPushButton {background:#e3e6ff; color:#374afa}"
TAB = CLEAR + "QPushButton {border-radius:0}"
ON = TAB + "QPushButton {border-bottom:3px solid #4654ff}"
LINK = """QPushButton {border:0; background:#dde1ff; color:#4052ee; border-radius:10px}
QPushButton:hover {background:#cdd5ff} QPushButton:disabled {background:#eff1f5; color:#717889}"""
GREEN = "#10874f"


def panel(parent):
    node = QFrame(parent)
    node.setObjectName("surface")
    node.setStyleSheet(PANEL)
    return node


def label(parent, text="", right=False):
    node = QLabel(text, parent)
    node.setTextFormat(Qt.PlainText)
    node.setAlignment(Qt.AlignVCenter | (Qt.AlignRight if right else Qt.AlignLeft))
    node.setStyleSheet("background:transparent;color:#262c3e;border:0")
    return node


def button(parent, text, callback, glyph="", tip="", style=CLEAR, tint=INK):
    node = QPushButton(text, parent)
    node.setAutoDefault(False)
    node.setCursor(Qt.PointingHandCursor)
    node.setStyleSheet(style)
    if glyph:
        node.setIcon(icon(glyph, tint))
    node.setAccessibleName(tip or text)
    node.setToolTip(tip or text)
    node.clicked.connect(lambda: callback())
    return node


def place(widget, x, y, w, h, px=18, bold=False, scale=1, symbol=24):
    widget.setGeometry(round(x), round(y), max(1,round(w)), max(1,round(h)))
    widget.setFont(font(max(11,px*scale),bold))
    if isinstance(widget,QPushButton):
        widget.setIconSize(QSize(round(symbol*scale),round(symbol*scale)))


def percent(value):
    if type(value) not in (float,int):
        return "—"
    return f"{round(value*100 if 0<=value<=1 else value,1):g}%"


def indicator(color, tick=False):
    surface = QPixmap(48,48)
    surface.fill(Qt.transparent)
    p = QPainter(surface)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(1,1,46,46)
    if tick:
        p.setPen(QPen(Qt.white,4,Qt.SolidLine,Qt.RoundCap))
        p.drawLine(13,24,21,32)
        p.drawLine(21,32,35,17)
    p.end()
    surface.setDevicePixelRatio(2)
    return QIcon(surface)


class Preview(QWidget):
    def __init__(self, page):
        super().__init__(page)
        self.live = button(self," 返回实时",page.follow_live,"fast-forward",style=CLEAR+
                           "QPushButton{background:rgba(255,255,255,245);border-radius:11px}")
        self.badge = button(self," 等待画面",page.sessions,"clock","选择会话或查看运行详情",
                            CLEAR+"QPushButton{background:rgba(22,29,42,194);color:white;"
                            "border:1px solid rgba(255,255,255,175);border-radius:10px}", "white")
        self.open = button(self," 画面录制",page.settings,"film",style=LINK,tint=ACCENT)
        self.notice = label(self)
        self.notice.setAlignment(Qt.AlignCenter)
        self.notice.setStyleSheet("color:white;background:rgba(25,33,47,210);border-radius:5px")
        self.notice.hide()
        self.picture = QImage()
        self.note = "开启画面录制后可查看预览和时间轴"
        self.overlay = None
        self.scale = 1
        self.live.hide()

    def layout_items(self, s):
        self.scale = s
        w,h = self.width(),self.height()
        place(self.badge,17*s,17*s,154*s,44*s,20,False,s)
        place(self.live,w-163*s,17*s,145*s,44*s,20,True,s)
        place(self.open,w/2-85*s,h/2+14*s,170*s,42*s,18,False,s)
        place(self.notice,16*s,h-43*s,w-32*s,32*s,16,False,s)

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(self.rect()),15,15)
            p.setClipPath(clip)
            if self.picture.isNull():
                p.fillRect(self.rect(), QColor("#e9edf6"))
                p.setPen(QColor("#57627b"))
                p.setFont(font(18*self.scale))
                p.drawText(self.rect().adjusted(0,-40,0,0),Qt.AlignCenter,self.note)
                return
            p.fillRect(self.rect(), QColor("#1b2130"))
            image = self.picture
            ratio = min(self.width()/image.width(), self.height()/image.height())
            dst = QRectF(0,0,image.width()*ratio,image.height()*ratio)
            dst.moveCenter(QRectF(self.rect()).center())
            p.drawImage(dst,image)
            if self.overlay:
                box,roi,score = self.overlay
                x,y,w,h = box
                u,v,rw,rh = roi
                sx,sy = dst.width()/rw,dst.height()/rh
                frame = QRectF(dst.x()+(x-u)*sx,dst.y()+(y-v)*sy,w*sx,h*sy)
                if frame.isValid() and dst.intersects(frame):
                    p.setClipRect(dst,Qt.IntersectClip)
                    green = QColor("#63f8a6")
                    p.setPen(QPen(green, 2))
                    p.drawRect(frame)
                    p.setPen(QPen(green, 5))
                    for a,b,i,j in ((frame.left(),frame.top(),1,1),(frame.right(),frame.top(),-1,1),
                                    (frame.left(),frame.bottom(),1,-1),(frame.right(),frame.bottom(),-1,-1)):
                        p.drawLine(round(a),round(b),round(a+i*13*self.scale),round(b))
                        p.drawLine(round(a),round(b),round(a),round(b+j*13*self.scale))
                    if score is not None:
                        badge = QRectF(frame.right()-72*self.scale,frame.top()-37*self.scale,
                                       74*self.scale,32*self.scale)
                        p.setPen(Qt.NoPen)
                        p.setBrush(QColor("#095341"))
                        p.drawRoundedRect(badge,6,6)
                        p.setPen(Qt.white)
                        p.setFont(font(18*self.scale,True))
                        p.drawText(badge,Qt.AlignCenter,percent(score))
        finally:
            p.end()


class Inspector(QFrame):
    def __init__(self, page):
        super().__init__(page)
        self.setObjectName("surface")
        self.setStyleSheet(PANEL)
        self.fields = []
        self.tabs = [button(self,name,partial(self.switch,i),style=TAB)
                     for i,name in enumerate(("事件详情","运行日志"))]
        self.title = label(self)
        self.id = label(self,right=True)
        self.img = label(self)
        self.img.setPixmap(icon("image",ACCENT).pixmap(24,24))
        self.state = label(self)
        self.hit = label(self)
        self.check = indicator(GREEN,True)
        self.hit.setAlignment(Qt.AlignCenter)
        self.fields = [(label(self,text),label(self,right=True)) for text in
                       ("事件时间","匹配度","阈值","耗时","下一步")]
        self.lines = [label(self) for _ in range(6)]
        for line in self.lines:
            line.setStyleSheet("background:#e5e8f0")
        self.focus = button(self," 定位卡片",page.focus_node,"crosshair",style=LINK,tint=ACCENT)
        self.log = QListWidget(self)
        self.log.setStyleSheet("QListWidget{border:0;background:white;color:#242938}"
                               "QListWidget::item{padding:6px;border-radius:4px}"
                               "QListWidget::item:selected{background:#e2e6ff;color:#2f3cc8}")
        self.log.itemClicked.connect(lambda item: self.select_log(page,item))
        self.signature = None
        self.switch(0)

    def switch(self, index):
        for i,tab in enumerate(self.tabs):
            tab.setStyleSheet(ON if i==index else TAB)
        self.log.setVisible(index==1)
        self.log.raise_()

    def select_log(self, page, item):
        row = item.data(Qt.UserRole)
        if row:
            page.seek(row["t_ms"],row)

    def set_entries(self, entries):
        rows = list(reversed(entries[-80:]))
        signature = [(r.get("seq"),r.get("t_ms"),r.get("node_id"),r["kind"]) for r in rows]
        if signature == self.signature or self.log.underMouse():
            return
        self.signature = signature
        self.log.clear()
        for r in rows:
            text = NAMES.get(r["kind"],r["kind"])
            self.log.addItem(f"{clock(r['t_ms'])}    {text}   {r.get('node_id') or ''}")
            item = self.log.item(self.log.count()-1)
            item.setData(Qt.UserRole,r)
            item.setToolTip(item.text())

    def layout_items(self, s):
        ww = self.width()
        dy = self.height()/432
        self.lines[0].setGeometry(18,round(53*dy),ww-36,1)
        s = min(s,max(.59,dy*1.1),ww/390)
        for i,tab in enumerate(self.tabs):
            place(tab,21*s+i*136*s,2,124*s,53*dy-2,21,False,s)
        place(self.img,25*s,64*dy,27*s,36*dy,18,False,s)
        self.img.setPixmap(icon("image",ACCENT).pixmap(round(24*s),round(24*s)))
        place(self.title,64*s,61*dy,ww-156*s,43*dy,23,True,s)
        place(self.id,ww-116*s,61*dy,92*s,43*dy,20,False,s)
        place(self.state,66*s,103*dy,ww-88*s,35*dy,20,True,s)
        place(self.hit,27*s,109*dy,22*s,22*s,16,True,s)
        self.hit.setPixmap(self.check.pixmap(round(22*s)))
        for i,(k,v) in enumerate(self.fields):
            y = (139+37*i)*dy
            place(k,28*s,y,83*s,37*dy,19,False,s)
            place(v,111*s,y,ww-136*s,37*dy,19,False,s)
            self.lines[i+1].setGeometry(round(25*s),round(y+37*dy),round(ww-50*s),1)
        self.lines[-1].hide()
        place(self.focus,22*s,355*dy,ww-44*s,49*dy,21,True,s)
        place(self.log,10*s,58*dy,ww-20*s,self.height()-68*dy,16,False,s)

    def show_event(self, r, following=None, allow=True):
        r = r or {}
        d = r.get("details") or r
        node = str(r.get("node_id") or "")
        name = d.get("node_type") or NAMES.get(r.get("kind")) or "等待事件"
        self.title.setText(str(name))
        self.title.setToolTip(str(name))
        self.id.setText(("#"+node.zfill(2)) if node else "")
        hit = d.get("matched")
        self.hit.setVisible(bool(hit))
        self.state.setText("已命中" if hit else "未命中" if hit is False else
                           NAMES.get(r.get("kind"), r.get("kind","暂无执行记录")))
        self.state.setStyleSheet("background:transparent;color:"+ (GREEN if hit else "#536077"))
        stamp = r.get("t_ms")
        duration = d.get("duration_ms",d.get("elapsed_ms",d.get("recognition_ms")))
        values = (clock(stamp) if stamp is not None else "—", percent(d.get("score")),
                  percent(d.get("threshold")), f"{duration:g} ms" if type(duration) in (int,float) else "—",
                  str(following or d.get("target_node") or "—"))
        for i,((_,item),text) in enumerate(zip(self.fields,values)):
            item.setText(text)
            item.setToolTip(text)
            item.setStyleSheet("background:transparent;color:"+(GREEN if i==1 and hit else INK))
        self.focus.setEnabled(bool(allow and node.partition("/")[0].isdecimal()))




class FusionRun(QWidget):
    def __init__(self, controls, navigate):
        super().__init__()
        self.controls, self.navigate = controls, navigate
        self.data, self.clip = {}, None
        self.pinned = self.follow_name = ""
        self.current_event = None
        self.collapsed = False
        self.expanded = True
        self.available = False
        self.finished = False
        self.live = True
        self.playtime = None
        self.rate = 1
        self.frame_key = None
        self.pending = self.decoding = None
        self.thumbnails = None
        self.serial = 0
        self.pool = ThreadPoolExecutor(max_workers=2,thread_name_prefix="xm-local-view")
        self.setObjectName("xmFusionRun")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet("QWidget#xmFusionRun{background:#f5f6fa}")
        self.sidebar = panel(self)
        shadow(self.sidebar, 14, 3)
        self.heading = label(self.sidebar,"运行中心")
        self.collapse = button(self.sidebar,"",self.toggle,"chevrons-left","收起或展开导航")
        self.expand = button(self,"",self.toggle,"panel-left-open","展开导航 (Ctrl+B)")
        self.expand.setShortcut("Ctrl+B")
        self.collapse.setShortcut("Ctrl+B")
        self.nav = []
        for name, glyph, callback in (
                ("运行概览","layout-grid",self.sessions),("实时调试","bug",self.debug),
                ("性能分析","chart-no-axes-combined",self.performance),
                ("异常记录","triangle-alert",self.incidents),
                ("历史回放","history",self.history),("操作示范","mic",self.demo),
                ("全局触发器","zap",self.triggers),("运行监护","shield-check",self.watch),
                ("软件设置","settings",lambda: navigate("settings"))):
            b = button(self.sidebar,name,callback,glyph,name)
            self.nav.append((b,name,glyph))
        self.nav[0][0].setToolTip("切换会话、打开运行详情与画面录制设置")
        self.config = button(self.sidebar,"运行配置",self.toggle_config,tip="展开或隐藏运行配置",
                             style=NAV + "QPushButton{color:#657085}")
        self.chevron = label(self.sidebar)
        self.chevron.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.lines = [label(self.sidebar),label(self.sidebar)]
        for line in self.lines:
            line.setStyleSheet("background:#e3e5ef")
        self.preview = Preview(self)
        self.info = Inspector(self)
        shadow(self.info, 14, 3)
        self.transport = panel(self)
        self.tracks = Tracks()
        self.tracks.setParent(self.transport)
        self.tracks.seek.connect(self.seek)
        self.back = button(self.transport,"",lambda:self.step(-1),"skip-back","上一帧")
        self.play = button(self.transport,"",self.play_pause,"play","播放历史",
                           "QPushButton{background:#414bff;border:0;border-radius:20px}"
                           "QPushButton:hover{background:#3643dc} QPushButton:disabled{background:#b8bfda}","white")
        self.next = button(self.transport,"",lambda:self.step(1),"skip-forward","下一帧")
        self.code = label(self.transport)
        self.code.setTextFormat(Qt.RichText)
        self.dividers = [label(self.transport) for _ in range(3)] + [label(self)]
        for line in self.dividers:
            line.setStyleSheet("background:#b7bfd1")
        self.speed = button(self.transport,"1× ﹀",self.change_rate,tip="播放速度")
        self.options = button(self.transport,"",self.filter_tracks,"sliders-horizontal","轨道与录制设置")
        self.minus = button(self.transport,"",lambda:self.zoom.setValue(self.zoom.value()-1),"minus","缩小时间轴")
        self.plus = button(self.transport,"",lambda:self.zoom.setValue(self.zoom.value()+1),"plus","放大时间轴")
        self.zoom = QSlider(Qt.Horizontal,self.transport)
        self.zoom.setRange(0,8)
        self.zoom.setAccessibleName("时间轴缩放")
        self.zoom.valueChanged.connect(self.set_zoom)
        self.zoom.setStyleSheet("""
             QSlider::groove:horizontal{height:5px;background:#d2d9e7;border-radius:2px}
             QSlider::sub-page:horizontal{background:#aab6cf;border-radius:2px}
             QSlider::handle:horizontal{width:19px;margin:-8px 0px;background:white;border:1px solid #cfd6e5;border-radius:10px}
        """)
        self.record = button(self,"",self.settings,tip="打开画面录制与设置",style=NAV)
        self.dot = label(self)
        self.dot.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.drops = label(self,"缺帧 0")
        self.message = label(self)
        self.mcp = button(self,"",lambda:navigate("mcp"),tip="MCP 权限")
        self.timer = QTimer(self)
        self.timer.setInterval(225)
        self.timer.timeout.connect(self.refresh)
        self.ticker = QTimer(self)
        self.ticker.setInterval(35)
        self.ticker.timeout.connect(self.tick)
        self.warning = QTimer(self)
        self.warning.setSingleShot(True)
        self.warning.timeout.connect(self.message.clear)
        self.apply(Snapshot({}))

    def toggle(self):
        self.collapsed = not self.collapsed
        self.layout_items()

    def toggle_config(self):
        self.expanded = not self.expanded
        self.layout_items()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.layout_items()

    def layout_items(self):
        w,h = self.width(),self.height()
        s = max(.64,min(1.15,w/1672,h/875))
        condensed = w<980
        sw = (72 if condensed else 248)*s
        th = 356/875*h
        main = 11*s if self.collapsed else sw+22*s
        self.sidebar.setVisible(not self.collapsed)
        self.expand.setVisible(self.collapsed)
        self.expand.raise_()
        ww = w-main-11*s
        right = min((452 if self.collapsed else 430)*s,ww*.37)
        ph = h-th-87*s
        self.sidebar.setGeometry(round(10*s),round(15*s),round(sw),round(h-28*s))
        sh = self.sidebar.height()
        self.heading.setVisible(not condensed)
        place(self.heading,28*s,13*s,158*s,46*s,24,True,s)
        self.collapse.setIcon(icon("chevrons-right" if condensed else "chevrons-left"))
        place(self.collapse,(sw-43*s)/2 if condensed else sw-58*s,12*s,43*s,48*s,18,False,s,26)
        nh = max(24,min(55*s,(sh-147*s)/9.85))
        for i,(b,name,glyph) in enumerate(self.nav):
            b.setText("" if condensed else "    "+name)
            b.setIcon(icon(glyph,ACCENT if i==0 else INK))
            b.setStyleSheet((ACTIVE if not i else NAV) +
                            ("QPushButton{text-align:center;padding-left:0}" if condensed else ""))
            hidden = 6<=i<8 and not self.expanded and not condensed
            b.setVisible(not hidden)
            by = sh-60*s if i==8 else 79*s+(i+(1.65 if i>=6 else 0))*nh
            place(b,10*s if condensed else 16*s,by,sw-(20 if condensed else 32)*s,nh-1,
                  20,False,s,27)
        y = 79*s+6.5*nh
        self.lines[0].setGeometry(round(15*s),round(y),round(sw-30*s),1)
        self.lines[1].setGeometry(round(15*s),round(sh-61*s),round(sw-30*s),1)
        self.config.setVisible(not condensed)
        self.chevron.setVisible(not condensed)
        place(self.config,14*s,y+8*s,sw-28*s,nh,18,False,s)
        self.chevron.setPixmap(icon("chevron-down" if self.expanded else "chevron-right").pixmap(round(20*s)))
        place(self.chevron,sw-41*s,y+8*s,24*s,nh,18,False,s)
        self.preview.setGeometry(round(main),round(17*s),round(ww-right-16*s),round(ph))
        self.preview.layout_items(s)
        self.info.setGeometry(round(main+ww-right),round(16*s),round(right),round(ph+1*s))
        self.info.layout_items(s)
        self.transport.setGeometry(round(main),round(ph+34*s),round(ww),round(th))
        local = min(s,ww/875,h/580)
        ts = 56*local
        for b,x in zip((self.back,self.play,self.next),(18,79,138)):
            place(b,x*local,8*local,40*local,40*local,18,False,local,21)
        self.play.setStyleSheet(self.play.styleSheet().split("/*size*/")[0]+
                                "/*size*/ QPushButton {border-radius:%dpx}"%round(20*local))
        for divider,x in zip(self.dividers, (201*local,462*local,ww-261*local)):
            divider.setGeometry(round(x),round(16*local),1,round(25*local))
        place(self.code,233*local,0,223*local,ts,19,False,local)
        place(self.speed,468*local,0,82*local,ts,19,False,local)
        place(self.options,ww-315*local,0,54*local,ts,18,False,local,25)
        place(self.minus,ww-229*local,0,44*local,ts,18,False,local)
        place(self.plus,ww-56*local,0,44*local,ts,18,False,local)
        self.zoom.setGeometry(round(ww-186*local),round(9*local),round(133*local),round(39*local))
        self.tracks.scale = local
        self.tracks.setGeometry(round(15*s),round(ts),round(ww-30*s),round(th-ts-3*s))
        fy = ph+th+37*s
        place(self.record,main+30*s,fy,92*s,39*s,18,False,s)
        self.dividers[-1].setGeometry(round(main+125*s),round(fy+8*s),1,round(22*s))
        place(self.dot,main+16*s,fy+14*s,13*s,13*s,18,False,s)
        place(self.drops,main+154*s,fy,116*s,39*s,18,False,s)
        extra = 52*s if self.collapsed else 0
        place(self.expand,main+258*s,fy,48*s,39*s,18,False,s)
        place(self.message,main+270*s+extra,fy,ww-452*s-extra,39*s,16,False,s)
        place(self.mcp,w-163*s,fy,151*s,39*s,18,False,s,16)

    def notify(self, text):
        self.message.setText(text)
        self.message.setToolTip(text)
        self.warning.start(6000)

    def sessions(self, origin=None):
        shell = getattr(self.controls.window,"fusion",None)
        if not isinstance(origin,QWidget):
            origin = shell.bar.filename if shell else self.preview.badge
        menu = shell.menu(origin) if shell else QMenu(self)
        def choose(sid):
            if not shell or shell.switch(1):
                self.pin(sid)
        menu.addAction("跟随当前工作流",lambda:choose(""))
        recording = self.controls.recordings.active
        if recording and not recording.session.plan:
            menu.addAction("本地示范",partial(choose,recording.session.session_id))
        menu.addAction("实时调试与单步控制",self.debug)
        menu.addAction("会话详情与进度", self.native_detail)
        menu.addAction("画面录制设置",self.settings)
        if self.controls.overview.available():
            menu.addSeparator()
        for r in self.controls.overview.available():
            sid = r["session_id"]
            a = menu.addAction(f"{r['name']} · {sid[:8]} · {STATES.get(r['state'],r['state'])}",
                               partial(choose,sid))
            a.setCheckable(True)
            a.setChecked(sid==self.data.get("session_id"))
        if shell:
            shell.popup(menu)
        else:
            menu.setAttribute(Qt.WA_DeleteOnClose)
            menu.popup(origin.mapToGlobal(origin.rect().bottomLeft()))

    def pin(self,sid):
        self.follow_name = ""
        self.pinned = sid
        self.serial += 1
        self.apply(Snapshot({}))
        self.refresh()

    def follow(self, name):
        """Drop any previous session selection when starting a new workflow."""
        self.pinned = ""
        self.follow_name = name
        self.serial += 1
        self.clear()
        self.apply(Snapshot({}))
        self.refresh()

    def debug(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("debug", sid=self.data.get("session_id") or "")
        self.native_detail()

    def native_detail(self):
        # The native console also retains per-instance controls and progress.
        self.controls.show_center()
        center = self.controls.center
        sid = self.data.get("session_id")
        if center and sid and not self.data.get("manual"):
            center.render({"sessions":self.controls.overview.available(),"session_id":sid})
            center.follow.setChecked(False)
            center.reset()

    def history(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("history", sid=self.data.get("session_id") or "")
        self.controls.recordings.show_history(self.data.get("session_id") or "")

    def incidents(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("incidents", sid=self.data.get("session_id") or "")
        from .watchdog_panel import open_incidents
        open_incidents(self.controls,self.data.get("session_id") or "")

    def watch(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("watchdog")
        from .watchdog_panel import edit
        edit(self.controls)

    def triggers(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("triggers")
        from .trigger_panel import edit_rules
        edit_rules(self.controls)

    def settings(self):
        service = self.controls.recordings
        panel = service.get_panel()
        panel.tabs.setCurrentIndex(0)
        service.show()
        if self.data.get("active") and (not service.active or service.active.done.is_set()):
            idx = panel.sessions.findData(self.data.get("session_id"))
            if idx>=0:
                panel.sessions.setCurrentIndex(idx)

    def demo(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("demo")
        self.settings()
        panel = self.controls.recordings.get_panel()
        panel.sessions.setCurrentIndex(0)
        panel.mode.setCurrentIndex(panel.mode.findData("manual"))
        panel.demo.setChecked(True)

    def performance(self):
        shell = getattr(getattr(self.controls, "window", None), "fusion", None)
        if shell:
            return shell.open("performance", sid=self.data.get("session_id") or "")
        sid = self.data.get("session_id")
        try:
            self.controls.show_performance(sid if sid and self.data.get("statistics_enabled") else "")
        except ValueError as exc:
            self.notify(str(exc))

    def command(self, action):
        try:
            sid = self.data.get("session_id")
            if not sid or not self.data.get("active"):
                raise ValueError("本次运行已结束，请重新选择会话。")
            state = control_run(self.controls.manager, sid, action)
            if action in ("pause","resume"):
                self.data["debug"] = state
            self.serial += 1
            self.refresh()
            return True
        except (ValueError,RuntimeError) as exc:
            self.notify(str(exc))
            return False

    def focus_node(self):
        node = str((self.current_event or {}).get("node_id") or "")
        if not node.partition("/")[0].isdecimal():
            return
        from .documents import fingerprint
        canvas = self.controls.canvas
        try:
            if canvas.name != self.data.get("name"):
                raise ValueError("请先打开本次运行对应的工作流。")
            doc = canvas.snapshot(False)
            version = self.data.get("revision")
            if not version or doc["dirty"] or (doc["revision"]!=version and fingerprint(canvas.graph())!=version):
                raise ValueError("画布版本不同。请从历史回放查看当时的工作流。")
            canvas.focus(self.data["name"],[int(node.partition("/")[0])])
            self.navigate("editor")
        except (ValueError, OSError, RuntimeError, KeyError) as exc:
            self.notify(str(exc))

    def set_active(self, value):
        if self.finished:
            return
        self.available = bool(value)
        if value:
            self.timer.start()
            self.ticker.start()
            self.refresh()
        else:
            self.timer.stop()
            self.ticker.stop()
            self.stop_playback()
            self.serial += 1
            if self.pending:
                self.pending.cancel()
                self.pending = None
            for job in (self.decoding,self.thumbnails):
                if job:
                    job[0].cancel()
            self.decoding = self.thumbnails = None
            self.clean_images()

    def shutdown(self):
        if not self.finished:
            self.set_active(False)
            self.finished = True
            self.pool.shutdown(wait=False,cancel_futures=True)

    def clean_images(self):
        self.frame_key = None
        self.preview.picture = QImage()
        self.preview.overlay = None
        self.preview.update()
        self.tracks.thumbs.clear()
        self.tracks.update()

    def clear(self):
        self.live = True
        self.current_event = None
        self.stop_playback()
        self.clean_images()

    def refresh(self):
        if not self.available or self.finished:
            return
        name = self.follow_name or self.controls.canvas.name
        if self.pending is not None:
            if not self.pending.done():
                return
            job, self.pending = self.pending, None
            if self.request == (self.serial,name):
                try:
                    result=job.result()
                    if result.key and active_key(self.controls,result.data.get("session_id"))!=result.key:
                        self.pin("")
                        return
                    self.apply(result)
                except sqlite3.OperationalError as exc:
                    if getattr(exc,"sqlite_errorcode",None) not in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
                        self.apply(Snapshot({}))
                        self.notify(str(exc))
                except (OSError,ValueError,RuntimeError,KeyError,sqlite3.Error) as exc:
                    self.apply(Snapshot({}))
                    self.notify(getattr(exc,"data",{}).get("message",str(exc)))
        self.request = self.serial,name
        self.pending = self.pool.submit(load,self.controls,self.pinned,name,self.clip,
                                        not self.follow_name)

    def set_zoom(self, value):
        self.tracks.zoom = 1+value
        self.tracks.update()

    def change_rate(self):
        menu=QMenu()
        for speed in (.5,1,2,4):
            a=menu.addAction(f"{speed:g}×")
            a.setData(speed)
        a=menu.exec(self.speed.mapToGlobal(self.speed.rect().bottomLeft()))
        if a:
            self.rate=a.data()
            self.speed.setText(f"{self.rate:g}× ﹀")

    def filter_tracks(self):
        menu=QMenu()
        for i,(_,title) in enumerate(TRACKS):
            a=menu.addAction(title)
            a.setCheckable(True)
            a.setChecked(i not in self.tracks.hidden)
            a.setEnabled(not a.isChecked() or len(self.tracks.hidden)<len(TRACKS)-1)
            a.setData(i)
        menu.addSeparator()
        menu.addAction("画面录制设置",self.settings)
        selected=menu.exec(self.options.mapToGlobal(self.options.rect().bottomLeft()))
        if selected and selected.data() is not None:
            self.tracks.hidden.symmetric_difference_update({selected.data()})
            self.tracks.marks.clear()
            self.tracks.update()


    def apply(self, clip):
        old = self.clip
        if old is None or old.key!=clip.key or old.data.get("session_id")!=clip.data.get("session_id"):
            self.clear()
            self.info.signature = None
            self.info.log.clear()
        elif self.tracks.position<clip.start:
            if not self.live:
                self.notify("所选时段已移出回看范围")
            self.current_event = None
        self.data, self.clip = clip.data, clip
        if old is None or old.events is not clip.events:
            self.info.set_entries(clip.events)
            self.tracks.set_clip(clip)
        else:
            self.tracks.clip = clip
        rec = self.data.get("recording") or {}
        on = rec.get("active")
        self.record.setText("录制中" if on else ("录制结束" if rec else "未录制"))
        self.dot.setStyleSheet("background:" + ("#ff4848" if on else "#a6b0bd")+
                               f";border-radius:{int(self.dot.width()/2) if self.dot.width()<20 else 6}px")
        self.drops.setText("缺帧 " + str(rec.get("dropped_frames",0)))
        state = mcp_text(self.controls)
        if state != self.mcp.text().strip():
            self.mcp.setText(" "+state)
            self.mcp.setIcon(indicator("#8c95a2" if state in ("MCP 未连接","MCP 已暂停") else "#07bf73"))
        self.play.setEnabled(clip.end>clip.start)
        self.tracks.setToolTip("仅展示最近的画面和事件。完整记录请打开历史回放。" if clip.truncated
                               else "拖动回看，点击各轨标记定位事件。历史画面只读。")
        self.show_position(clip.end if self.live else self.tracks.position,
                           None if self.live else self.current_event)

    def seek(self, stamp, row=None):
        self.stop_playback()
        self.live = False
        self.show_position(stamp,row)

    def follow_live(self):
        self.stop_playback()
        self.live = True
        self.show_position(self.clip.end)

    def step(self, direction):
        pos = self.tracks.position
        points = self.clip.times
        if points:
            i = bisect_left(points,pos)-1 if direction<0 else bisect_right(points,pos)
            self.seek(points[max(0,min(i,len(points)-1))])

    def stop_playback(self):
        self.playtime = None
        self.play.setIcon(icon("play","white"))
        self.play.setToolTip("播放历史")

    def play_pause(self):
        if self.playtime is not None:
            self.stop_playback()
        elif self.clip.end>self.clip.start:
            self.live = False
            if self.tracks.position>=self.clip.end:
                self.show_position(self.clip.start)
            self.playtime = time.monotonic()
            self.play.setIcon(icon("pause","white"))
            self.play.setToolTip("暂停回看")

    def show_position(self, stamp, row=None):
        clip = self.clip
        stamp = max(clip.start,min(stamp,clip.end))
        self.tracks.position = stamp
        self.tracks.update()
        self.back.setEnabled(bool(clip.times and stamp>clip.times[0]))
        self.next.setEnabled(bool(clip.times and stamp<clip.times[-1]))
        self.code.setText(f"{clock(stamp)}  /  <font color='#616a81'>{clock(clip.end)}</font>")
        rec = self.data.get("recording") or {}
        now = self.live and (rec.get("active") or self.data.get("active"))
        self.preview.badge.setText(" 实时预览" if now else " 历史回看" if clip.key or clip.events else " 等待画面")
        self.preview.live.setVisible(bool((self.data.get("active") or rec.get("active")) and not self.live))
        if not row:
            row = next((r for r in reversed(clip.events) if r["t_ms"]<=stamp),None)
        self.current_event = row
        self.info.show_event(row,following=self.next_node(row),allow=bool(self.data.get("revision")))
        selected = clip.image_at(stamp)
        if selected != self.frame_key:
            self.frame_key = None
            self.preview.picture = QImage()
        self.preview.open.setVisible(not clip.key)
        self.preview.note = ("加载画面…" if selected else "此处没有回放帧" if clip.key else
                             "开启画面录制后可查看预览和时间轴")
        if selected and selected==self.frame_key and self.preview.picture.isNull():
            self.preview.note = "此帧不可用"
        self.preview.overlay = None
        self.preview.notice.hide()
        if row and selected and row.get("frame_id") is not None and event_track(row)=="recognition":
            d = row.get("details",{})
            box = d.get("box")
            if (not row.get("stream_id") or selected[2:]!=(row["stream_id"],row["frame_id"])
                    or d.get("frame_origin")=="context"):
                self.preview.notice.setText("相邻回放帧 · 非识别原图")
                self.preview.notice.show()
            elif (d.get("matched") and isinstance(box,(list,tuple)) and len(box)==4 and
                  all(type(i) in (float,int) for i in box) and len(clip.roi)==4 and min(clip.roi[2:])>0):
                self.preview.overlay = (box,clip.roi,d.get("score"))
        self.preview.update()

    def next_node(self,row):
        if not row or not row.get("node_id"):
            return None
        node = str(row["node_id"])
        for event in self.clip.events:
            if event["t_ms"]<row["t_ms"] or event["kind"]!="edge_traversed":
                continue
            details = event.get("details",{})
            source = str(details.get("source_node",event.get("node_id")))
            if (source==node and row.get("invocation_id") is not None and
                event.get("invocation_id")==row["invocation_id"]):
                return details.get("target_node")
        return None

    def tick(self):
        if not self.available or self.finished:
            return
        clip = self.clip
        if self.playtime is not None and (not clip.key or self.frame_key or not clip.image_at(self.tracks.position)):
            now = time.monotonic()
            stamp = self.tracks.position+(now-self.playtime)*1000*self.rate
            self.playtime = now
            self.show_position(stamp)
            if stamp>=clip.end:
                self.stop_playback()
        sid = self.data.get("session_id")
        if not clip.key or active_key(self.controls,sid)!=clip.key:
            if clip.key and (self.frame_key or self.tracks.thumbs):
                self.clean_images()
            return
        point = clip.image_at(self.tracks.position)
        library = self.controls.recordings.active.library
        for attr in ("decoding","thumbnails"):
            job = getattr(self,attr)
            small = attr=="thumbnails"
            if job:
                future,token,requested = job
                if not future.done():
                    continue
                setattr(self,attr,None)
                if token==(self.serial,clip.key,sid):
                    try:
                        image = future.result()
                    except sqlite3.OperationalError as exc:
                        if getattr(exc,"sqlite_errorcode",None) in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
                            continue
                        image = QImage()
                    except (OSError, RuntimeError, ValueError, sqlite3.Error, KeyError):
                        image = QImage()
                    if small and requested[0]>=clip.start:
                        cache = self.tracks.thumbs
                        if len(cache)>=64:
                            cache.pop(next(iter(cache)))
                        cache[requested] = image
                        self.tracks.update()
                    elif not small and requested==point:
                        self.preview.picture = image
                        self.frame_key = requested
                        if image.isNull():
                            self.preview.note = "此帧不可用"
                        self.preview.update()
            if small:
                target = next((p for p in self.tracks.thumbnail_points()
                               if p and p not in self.tracks.thumbs),None)
            else:
                target = point if self.frame_key!=point else None
            if target:
                task = self.pool.submit(decode,library,clip.key,sid,target,small)
                setattr(self,attr,(task,(self.serial,clip.key,sid),target))
