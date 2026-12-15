"""Persistent, left-anchored navigation for the entire run center."""
from PySide6.QtCore import Qt,QRect,QSize
from PySide6.QtGui import QPainter,QColor,QPen
from PySide6.QtWidgets import QFrame,QWidget,QLabel

from .fusion_style import ACCENT,MUTED,INK,font,icon,shadow
from .fusion_motion import Tween,Button

PAGES=(("run","运行概览","layout-grid"),("debug","实时调试","bug"),
       ("performance","性能分析","chart-no-axes-combined"),("incidents","异常记录","triangle-alert"),
       ("history","历史回放","history"),("demo","操作示范","mic"),
       ("triggers","全局触发器","zap"),("watchdog","运行监护","shield-check"),
       ("settings","软件设置","settings"))
MODULES=tuple(item[0] for item in PAGES)
MINI,WIDE=52,200


class NavButton(Button):
    """Clip text at the right while the icon stays in its original column."""
    def __init__(self,rail,slug,name,glyph):
        super().__init__(rail)
        self.rail,self.slug,self.name,self.glyph=rail,slug,name,glyph
        self.marked=False
        self.setFont(font(15))
        self.setToolTip(name)
        self.setAccessibleName(name)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(lambda:rail.visit(slug))

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        hover=self._wash.value if self._wash else 0
        if self.marked or hover>.001:
            p.setBrush(QColor("#e8ebff") if self.marked else QColor(80,98,222,min(46,round(hover*20))))
            p.drawRoundedRect(self.rect(),8,8)
        color=ACCENT if self.marked else INK
        icon(self.glyph,color,20).paint(p,10,(self.height()-20)//2,20,20)
        if self.width()>48:
            p.setPen(QColor(color))
            p.setOpacity(max(0,min(1,(self.width()-60)/105)))
            p.drawText(QRect(43,0,143,self.height()),Qt.AlignLeft|Qt.AlignVCenter,self.name)
        if self.hasFocus() and self.testAttribute(Qt.WA_KeyboardFocusChange):
            p.setOpacity(1)
            p.setPen(QPen(QColor(ACCENT),1.4))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(self.rect().adjusted(1,1,-1,-1),8,8)
        p.end()


class RunRail(QFrame):
    def __init__(self,center,shell=None):
        super().__init__(center)
        self.center,self.shell=center,shell
        self.preferred=bool(shell and shell.index.prefs.get("run_rail_collapsed",False))
        self.narrow=False
        self.temporary_open=False
        self.closed=self.preferred
        self.shown=""
        self.setObjectName("runRail")
        self.setStyleSheet("""
           #runRail {background:white;border:1px solid #e0e4ed;border-radius:15px;}
           #runRail QPushButton {background:transparent;border:0;border-radius:8px;padding:0;}
           #runRail QPushButton#railFold:hover {background:#edf0fb;}
           #runRail QLabel {background:transparent;border:none;color:#1a2030;}
        """)
        shadow(self,12,3)
        self.tween=Tween(self,self.reflow,float(not self.closed))
        self.fold=Button(self)
        self.fold.setCursor(Qt.PointingHandCursor)
        self.fold.setObjectName("railFold")
        self.fold.setShortcut("Ctrl+B")
        self.fold.setIconSize(QSize(19,19))
        self.fold.clicked.connect(self.toggle)
        self.title=QLabel("运行中心",self)
        self.title.setFont(font(16,True))
        self.config=QLabel("运行配置",self)
        self.config.setFont(font(13))
        self.config.setStyleSheet("QLabel{color:#68758d;}")
        self.buttons=[NavButton(self,*spec) for spec in PAGES]
        self.lines=[QFrame(self),QFrame(self)]
        for line in self.lines:
            line.setStyleSheet("background:#e7eaf2;border:0;")
        self.symbol()
        self.show_page("run")

    def symbol(self):
        self.center.collapsed=self.closed
        name="展开导航" if self.closed else "收起导航"
        self.fold.setToolTip(name+" (Ctrl+B)")
        self.fold.setAccessibleName(name)
        self.fold.setIcon(icon("chevrons-right" if self.closed else "chevrons-left",INK,19))

    def compact(self,narrow):
        if narrow!=self.narrow:
            self.narrow=narrow
            self.temporary_open=False
            self.closed=self.preferred or narrow
            self.symbol()
            self.tween.move(float(not self.closed),instant=True)

    def toggle(self):
        self.closed=not self.closed
        if self.narrow:
            self.temporary_open=not self.closed
        else:
            self.preferred=self.closed
            if self.shell:
                self.shell.index.remember("run_rail_collapsed",self.preferred)
        self.symbol()
        self.tween.move(float(not self.closed))

    def reflow(self,value):
        if self.shell:
            deck=getattr(self.shell,"deck",None)
            if deck:
                deck.arrange()
        elif hasattr(self.center,"preview"):
            self.center.layout_items()

    def show_page(self,slug):
        if self.shown!=slug:
            self.shown=slug
            for b in self.buttons:
                b.marked=b.slug==slug
                b.setAccessibleDescription("当前页面" if b.marked else "")
                b.update()

    def visit(self,slug):
        if self.shell:
            if self.shell.visit(slug) and self.temporary_open:
                self.toggle()
            return
        c=self.center
        {"run":lambda:None,"settings":lambda:c.navigate("settings"),"debug":c.debug,
         "performance":c.performance,"incidents":c.incidents,"history":c.history,
         "demo":c.demo,"triggers":c.triggers,"watchdog":c.watch}[slug]()

    def resizeEvent(self,event):
        w,h=self.width(),self.height()
        self.fold.setGeometry(8,6,36,34)
        self.title.setGeometry(49,6,max(1,w-53),34)
        self.title.setVisible(w>124)
        self.lines[0].setGeometry(9,44,w-18,1)
        step=max(28,min(41,(h-86)//9))
        y=50
        for i,b in enumerate(self.buttons):
            if i==6:
                self.lines[1].setGeometry(10,y+3,w-20,1)
                self.config.setGeometry(18,y+4,max(0,w-32),23)
                self.config.setVisible(w>115)
                y+=28
            if i==8:
                y=h-step-6
            b.setGeometry(6,y,w-12,step-2)
            y+=step


class RunDeck(QWidget):
    """The stack swaps only the content to the right. The sidebar never gets re-created."""
    def __init__(self,shell):
        super().__init__(shell)
        self.shell=shell
        self.pages=shell.pages
        self.rail=shell.center.sidebar
        self.pages.setParent(self)
        self.rail.setParent(self)
        self.rail.hide()
        self.active=False
        self.laying_out=False

    def select(self,slug):
        active=slug is not None
        if active:
            self.rail.show_page(slug)
        if active!=self.active:
            self.active=active
            if not active and self.rail.temporary_open:
                self.rail.toggle()
            self.arrange()
            self.rail.setVisible(active)
            if active:
                self.rail.raise_()

    def resizeEvent(self,event):
        self.arrange()

    def arrange(self):
        if self.laying_out:
            return
        self.laying_out=True
        try:
            left=0
            if self.active:
                self.rail.compact(self.width()<1120)
                width=round(MINI+(WIDE-MINI)*self.rail.tween.value)
                self.rail.setGeometry(12,12,width,self.height()-24)
                left=12+(MINI if self.rail.narrow else width)
            self.pages.setGeometry(left,0,max(1,self.width()-left),self.height())
        finally:
            self.laying_out=False
