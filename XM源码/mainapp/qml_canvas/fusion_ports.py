"""Screen-space socket panels for compound nodes. Ports never leave the native graph."""
from dataclasses import dataclass

from PySide6.QtCore import QObject, QPointF, QLineF, QRectF, Qt, QEvent, QTimer, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget, QScrollBar, QLineEdit

from .fusion_graph import COLORS, FLOW, WIDTH, TILE, ICONS, caption
from ..xm_control.fusion_style import icon, font
from ..xm_control.fusion_motion import reveal


@dataclass(frozen=True)
class Pin:
    port: object
    index: int
    incoming: bool
    label: str
    row: int
    name: str
    glyph: str

    @property
    def tone(self):
        return COLORS.get(self.port.name.split(" ")[-1],FLOW)

    def detail(self):
        peers=[]
        for edge in self.port.edges:
            other=edge.start_port if self.incoming else edge.end_port
            if other:
                peers.append(caption(other.node)+" · "+other.name)
        here=f"#{self.row+1} {self.label}" if self.row>=0 else self.label
        if not peers:
            return here+("　·　拖入同类连线" if self.incoming else "　·　拖向目标端口")
        peer=peers[0]+(f" 等 {len(peers)} 项" if len(peers)>1 else "")
        return peer+"  →  "+here if self.incoming else here+"  →  "+peer


def pin_rows(node):
    """Keep the engine's indices, including gaps and multiple pins on one member."""
    groups={}
    for incoming,ports in ((True,node.inputs),(False,node.outputs)):
        for i,(name,port) in enumerate(ports):
            info=node._fusion_panel.get(name)
            if info is None:
                continue
            row,title,glyph,label=info
            pin=Pin(port,i,incoming,label,row,title,glyph)
            group=row if row>=0 else 10000+i if label=="分支" else 20000
            rows=groups.setdefault(group,[])
            col=0 if incoming else 1
            for pair in rows:
                if pair[col] is None:
                    break
            else:
                pair=[None,None]
                rows.append(pair)
            pair[col]=pin
    return [pair for key in sorted(groups) for pair in groups[key]]


class PortPopup(QWidget):
    """At most one manual panel and one temporary destination. Paint only visible rows."""
    PAD,ROW=14,36

    def __init__(self,owner,node,automatic):
        super().__init__(owner.view)
        self.owner,self.view,self.node=owner,owner.view,node
        self.automatic=automatic
        self.setObjectName("ports_"+str(node.node_id))
        self.setAccessibleName((node.effective_title() or node.spec.name)+"端口")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.rows=pin_rows(node)
        self.key=owner.signature(node)
        self.pins=[pin for row in self.rows for pin in row if pin]
        self.hot=self.pressed=self.source=None
        self.allowed=set()
        self.locations={}
        self.search=QLineEdit(self)
        self.search.setPlaceholderText("搜索成员、编号或端口")
        self.search.setMaxLength(80)
        self.search.setClearButtonEnabled(True)
        self.search.setFont(font(13))
        self.search.setStyleSheet("QLineEdit{padding:2px 9px;background:#f6f7fc;color:#222d47;"
                                  "border:1px solid #e1e6f2;border-radius:8px;}")
        self.search.setVisible(len(self.rows)>7)
        self.search.textChanged.connect(self.filter_rows)
        self.search.installEventFilter(self)
        self.scroll=QScrollBar(Qt.Vertical,self)
        self.scroll.setStyleSheet("QScrollBar:vertical{background:transparent;width:6px;margin:0;}"
                                  "QScrollBar::handle:vertical{background:#c9cfe2;min-height:14px;border-radius:3px;}"
                                  "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
                                  "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:none;}")
        self.scroll.valueChanged.connect(self.reflow)
        self.filtered=self.rows
        self.place()

    def place(self):
        view=self.view
        room=view.rect().adjusted(4,4,-4,-5)
        editor=view.parentWidget()
        for name in ("library","inspector"):
            rail=getattr(editor,name,None)
            if rail and rail.isVisible() and room.width()-rail.width()>340:
                if name=="library":
                    room.setLeft(rail.geometry().right()+2)
                else:
                    room.setRight(rail.x()-2)
        pt=view.mapFromScene(self.node.scenePos()+QPointF(WIDTH/2,0))
        left,top=round(pt.x()),round(pt.y())
        zoom=view._zoom
        w=min(410,room.width())
        for name in ("palette","zoom"):
            tool=getattr(editor,name,None)
            if tool and tool.isVisible():
                room.setBottom(min(room.bottom(),tool.y()-2))
        self.header,self.footer=42,38
        self.top=self.PAD+self.header+(41 if len(self.rows)>7 else 0)
        base=self.top+self.footer+self.PAD
        above=top-round(52*zoom)-room.top()
        below=room.bottom()-top-round((TILE+38)*zoom)
        want=min(8,len(self.rows))
        # Only use a side if the whole panel fits there. Clamping a side panel
        # onto the card would block its primary input and the toggle itself.
        gap=round(80*zoom)
        side=max(above,below)<base+min(4,want)*self.ROW and (
            max(left-room.left(),room.right()-left)>=gap+w)
        up=above>=base+want*self.ROW or above>=below
        space=room.height() if side else max(above,below)
        # Preserve the search box and at least one scrollable row on short screens.
        if space<base+self.ROW:
            base-=self.footer
            self.footer=0
        if space<base+self.ROW:
            base-=self.header
            self.top-=self.header
            self.header=0
        self.count=max(1,min(want,(space-base)//self.ROW))
        h=base+self.count*self.ROW
        if side:
            x=left+gap if left<room.center().x() else left-gap-w
            y=top-h//2
        else:
            x=left-w//2
            # At high zoom both gaps may be smaller than a single row. Prefer
            # covering the caption, keeping the button and main input reachable.
            if above<h and room.bottom()-h>top+round(TILE*zoom/2)+14:
                up=False
            y=top-round(52*zoom)-h if up else top+round((TILE+38)*zoom)
        self.setGeometry(max(room.left(),min(room.right()-w,x)),max(room.top(),min(room.bottom()-h,y)),w,h)
        self.search.setGeometry(28,self.PAD+self.header,w-56,32)
        self.scroll.setGeometry(w-24,self.top+3,6,self.count*self.ROW-6)
        self.limit()

    def limit(self):
        with QSignalBlocker(self.scroll):
            self.scroll.setRange(0,max(0,len(self.filtered)-self.count))
            self.scroll.setPageStep(self.count)
            self.scroll.setVisible(len(self.filtered)>self.count)
        self.reflow()

    def filter_rows(self,query):
        key=query.strip().casefold()
        self.filtered=[row for row in self.rows if any(
            pin and key in f"#{pin.row+1} {pin.name} {pin.label} {pin.glyph} {pin.port.name}".casefold() for pin in row)]
        with QSignalBlocker(self.scroll):
            self.scroll.setValue(0)
        self.limit()

    def reflow(self):
        self.hot=None
        self.locations={}
        start=self.scroll.value()
        self.visible_rows=self.filtered[start:start+self.count]
        for i,row in enumerate(self.visible_rows):
            y=self.top+(i+.5)*self.ROW
            for pin in row:
                if pin:
                    self.locations[pin.port]=QPointF(self.PAD if pin.incoming else self.width()-self.PAD,y)
        if self.isVisible():
            self.owner.repaint_wires(self.node)
        self.update()

    def set_source(self,source):
        if source is self.source:
            return
        self.source=source
        self.allowed={p.port for p in self.pins if source and p.incoming
                      and self.view._scene._can_connect_ports(source,p.port)[0]}
        self.hot=None
        self.update()

    def pin_at(self,pos):
        i=int((pos.y()-self.top)//self.ROW)
        if not 0<=i<len(self.visible_rows):
            return None
        if pos.x()<self.PAD+64:
            return self.visible_rows[i][0]
        if pos.x()>self.width()-self.PAD-66:
            return self.visible_rows[i][1]

    def hover(self,pin):
        if pin!=self.hot:
            self.hot=pin
            self.setToolTip(pin.detail() if pin else "")
            self.update()

    def wheelEvent(self,event):
        if not self.pressed:
            amount=event.angleDelta().y() or event.pixelDelta().y()
            if amount:
                self.scroll.setValue(self.scroll.value()+(-1 if amount>0 else 1)*max(1,abs(amount)//120))
        event.accept()

    def mousePressEvent(self,event):
        pin=self.pin_at(event.position())
        if not self.owner.valid(self) or self.view._scene.engine_locked:
            return
        if not pin:
            if event.button()==Qt.RightButton:
                self.member_action(event,True)
            return
        if event.button()==Qt.RightButton:
            self.view._clear_port_edges(self.node.node_id,"input" if pin.incoming else "output",pin.index)
            self.update()
        elif event.button()==Qt.LeftButton and not pin.incoming:
            self.pressed=pin
            self.view._begin_connection(self.node.node_id,"output",pin.index)
            self.follow(event)

    def member_action(self,event,menu=False):
        i=int((event.position().y()-self.top)//self.ROW)
        if 0<=i<len(self.visible_rows) and self.node.spec.name in ("组合","顺序"):
            member=next(p for p in self.visible_rows[i] if p).row
            if member>=0:
                target=self.pos()+event.position().toPoint()
                fn=self.view._show_member_menu if menu else self.view._open_member_editor
                self.owner.dismiss()
                fn(self.node.node_id,member,target.x(),target.y())

    def mouseDoubleClickEvent(self,event):
        if not self.pin_at(event.position()) and not self.view._scene.engine_locked:
            self.member_action(event)

    def follow(self,event):
        pt=QPointF(self.pos())+event.position()
        self.view._update_connection(pt.x(),pt.y())

    def mouseMoveEvent(self,event):
        if self.pressed:
            if event.buttons() & Qt.LeftButton:
                self.follow(event)
            else:
                self.owner.cancel()
            return
        p=self.pin_at(event.position())
        self.hover(p)
        self.setCursor(Qt.CrossCursor if p else Qt.ArrowCursor)

    def mouseReleaseEvent(self,event):
        if self.pressed and event.button()==Qt.LeftButton:
            self.follow(event)
            self.pressed=None
            self.view._finish_connection(-1)

    def leaveEvent(self,event):
        if not self.pressed:
            self.hover(None)

    def eventFilter(self,watched,event):
        if event.type()==QEvent.KeyPress and event.key()==Qt.Key_Escape:
            if self.search.text():
                self.search.clear()
            else:
                self.owner.dismiss()
                self.view.setFocus()
            return True
        return super().eventFilter(watched,event)

    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:
            self.owner.dismiss()
        else:
            super().keyPressEvent(event)

    def paintEvent(self,event):
        w,h=self.width(),self.height()
        s=self.PAD
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            box=QRectF(s,s,w-2*s,h-2*s)
            for d in range(10,0,-2):
                p.setBrush(QColor(41,51,91,4))
                p.drawRoundedRect(box.adjusted(-d,3-d,d,d+3),16+d,16+d)
            p.setBrush(QColor("white"))
            p.setPen(QPen(QColor("#dbe1f0"),1))
            p.drawRoundedRect(box,16,16)

            def write(x,y,width,label,tone="#253653",align=Qt.AlignHCenter,bold=False,size=14):
                p.setPen(QColor(tone))
                p.setFont(font(size,bold))
                content=p.fontMetrics().elidedText(label,Qt.ElideRight,max(0,int(width)))
                p.drawText(QRectF(x,y-15,width,30),align|Qt.AlignVCenter,content)

            if self.header:
                count=sum(pin.incoming for pin in self.pins)
                write(s+17,s+20,64,f"输入  {count}","#52658b",Qt.AlignLeft)
                write(92,s+20,w-184,"分支" if self.node.spec.name=="场景" else "成员","#52658b")
                write(w-89,s+20,59,f"输出  {len(self.pins)-count}","#52658b",Qt.AlignRight)
            bottom=h-s-self.footer
            p.setPen(QPen(QColor("#e6e9f4"),1))
            for y in (self.top-1,bottom):
                p.drawLine(s,y,w-s,y)
            focus=self.pressed or self.hot
            if not self.visible_rows:
                write(28,(self.top+bottom)//2,w-56,"没有匹配的端口","#8190a9")
            for i,pair in enumerate(self.visible_rows):
                pin=pair[0] or pair[1]
                y=self.top+i*self.ROW+self.ROW//2
                if focus and focus in pair:
                    p.setBrush(QColor("#f1edff"))
                    p.setPen(Qt.NoPen)
                    p.drawRoundedRect(QRectF(s+6,y-16,w-2*s-12,32),7,7)
                if pin.row>=0:
                    write(80,y,38,f"#{pin.row+1}","#8290aa",size=13)
                name,tone=ICONS.get(pin.glyph,("box","#67799a"))
                icon(name,tone,18).paint(p,120,y-9,18,18)
                write(148,y,w-244,pin.name,align=Qt.AlignLeft,bold=bool(focus and focus in pair))
                for pin in pair:
                    if not pin:
                        continue
                    pt=self.locations[pin.port]
                    allow=pin.port in self.allowed
                    active=focus==pin
                    dim=self.source and not allow and not active
                    tint=QColor("#cdd2e0" if dim else pin.tone)
                    write(27 if pin.incoming else w-91,y,59,pin.label,
                          "#abb3c2" if dim else pin.tone if active or allow else "#53668a",
                          Qt.AlignLeft if pin.incoming else Qt.AlignRight,bold=active,size=13)
                    p.setPen(Qt.NoPen)
                    if active or allow:
                        halo=QColor(tint)
                        halo.setAlpha(49)
                        p.setBrush(halo)
                        p.drawEllipse(pt,11,11)
                    filled=active or bool(pin.port.edges)
                    p.setBrush(tint if filled else QColor("white"))
                    p.setPen(QPen(QColor("white") if filled else tint,2))
                    radius=7 if active else 5.8
                    p.drawEllipse(pt,radius,radius)
            if not self.footer:
                return
            used=next((pin for pin in self.pins if pin.port.edges),None)
            summary=("松开以连接  ·  "+focus.name if focus and focus.incoming and self.source else
                     focus.detail() if focus else "连接到高亮输入" if self.source else (
                used.detail() if used else "从右侧输出拖出连线，右键端口可断开"))
            write(s+16,bottom+19,w-2*s-32,summary,"#7253c5" if focus or used else "#6b7995",size=13)


class PortPanels(QObject):
    """Route open socket hit tests and wire anchors without moving or serializing a node."""
    def __init__(self,view):
        super().__init__(view)
        self.view=view
        self.active={}
        self.nodes=[]
        self.scrolling=None
        self.timer=QTimer(self,interval=145)
        self.timer.timeout.connect(self.scroll_step)
        view.installEventFilter(self)
        view._bridge.transformChanged.connect(self.dismiss)
        view._bridge.engineLockChanged.connect(self.dismiss)

    @staticmethod
    def signature(node):
        return (tuple(node._fusion_panel.items()),tuple(id(p) for _,p in node.inputs+node.outputs))

    def valid(self,panel):
        n=panel.node
        return (self.view._scene.nodes.get(n.node_id) is n and n.isVisible()
                and panel.key==self.signature(n))

    def check(self):
        self.nodes=[node for node in self.view._scene.nodes.values() if getattr(node,"_fusion_panel",None)]
        for i,panel in list(self.active.items()):
            if not self.valid(panel):
                self.close(i)
            else:
                panel.update()

    def toggle(self,node_id):
        node=self.view._scene.nodes.get(node_id)
        if not self.view._fusion or not node or not node._fusion_panel:
            return
        close=node_id in self.active
        self.dismiss()
        if not close:
            self.show(node,False)

    def show(self,node,automatic):
        panel=self.active.get(node.node_id)
        if not panel:
            panel=PortPopup(self,node,automatic)
            self.active[node.node_id]=panel
            panel.show()
            panel.raise_()
            reveal(panel,125)
            self.view._bridge.portPanelsChanged.emit()
            self.repaint_wires(node)
        return panel

    def close(self,node_id):
        panel=self.active.pop(node_id,None)
        if panel:
            self.stop_scroll()
            panel.hide()
            panel.deleteLater()
            self.view._bridge.portPanelsChanged.emit()
            self.repaint_wires(panel.node)

    def dismiss(self,*_):
        if self.active:
            self.cancel()
            for nid in list(self.active):
                self.close(nid)

    def cancel(self):
        if self.view._pending_start_port is not None:
            self.view._connect_snap_port=None
            self.view._finish_connection(-1)

    def finished(self):
        self.stop_scroll()
        for i,panel in list(self.active.items()):
            panel.pressed=None
            if panel.automatic:
                self.close(i)
            else:
                panel.set_source(None)
                panel.update()

    def repaint_wires(self,node):
        if self.view._scene.nodes.get(node.node_id) is not node:
            return
        dirty=False
        for name,p in node.inputs+node.outputs:
            if name in node._fusion_panel:
                for edge in p.edges:
                    edge._af_geom=None
                    dirty=True
        if dirty:
            self.view._bridge.edgePaintDataChanged.emit()

    def anchor(self,port,default):
        if port:
            panel=self.active.get(port.node.node_id)
            if panel:
                pt=panel.locations.get(port)
                if pt is not None:
                    return self.view.mapToScene(QPointF(panel.pos())+pt)
        return default

    def stop_scroll(self):
        self.timer.stop()
        self.scrolling=None

    def scroll_step(self):
        panel,delta,pos=self.scrolling
        panel.scroll.setValue(panel.scroll.value()+delta)
        self.view._update_connection(pos.x(),pos.y())

    def near(self,n,pos):
        origin=self.view.mapFromScene(n.scenePos())
        z=self.view._zoom
        return QRectF(origin.x()-12,origin.y()-52*z-12,WIDTH*z+24,(TILE+52)*z+24).contains(pos)

    def drag(self,source,pos):
        panel=next((p for p in reversed(list(self.active.values())) if p.geometry().contains(pos.toPoint())),None)
        if not panel:
            for n in self.nodes:
                if n is source.node or not n.isVisible() or not self.near(n,pos):
                    continue
                # A direct drop on the flow input should always use native snapping,
                # including at extreme zoom levels where the overlay can't fit.
                if any(name not in n._fusion_panel and
                       QLineF(self.view.mapFromScene(p.scenePos()),pos).length()<=14 and
                       self.view._scene._can_connect_ports(source,p)[0] for name,p in n.inputs):
                    break
                if not any(name in n._fusion_panel and self.view._scene._can_connect_ports(source,p)[0]
                           for name,p in n.inputs):
                    continue
                for i,existing in list(self.active.items()):
                    if existing.automatic and n.node_id!=i:
                        self.close(i)
                panel=self.show(n,True)
                break
        for other in self.active.values():
            other.set_source(source)
            if other is not panel:
                other.hover(None)
        if panel and panel.geometry().contains(pos.toPoint()):
            local=pos-QPointF(panel.pos())
            pin=panel.pin_at(local)
            snap=pin if pin and pin.port in panel.allowed else None
            panel.hover(snap)
            y=local.y()-panel.top
            delta=-1 if -26<y<4 else 1 if panel.count*panel.ROW-4<y<panel.count*panel.ROW+26 else 0
            if delta and panel.scroll.maximum():
                self.scrolling=panel,delta,pos
                if not self.timer.isActive():
                    self.timer.start()
            else:
                self.stop_scroll()
            return (snap.port if snap else None),True
        self.stop_scroll()
        return None,False

    def eventFilter(self,watched,event):
        if self.active:
            kind=event.type()
            if kind in (QEvent.Hide,QEvent.Resize,QEvent.WindowDeactivate):
                self.dismiss()
            elif kind==QEvent.KeyPress and event.key()==Qt.Key_Escape:
                self.dismiss()
                return True
            elif kind==QEvent.MouseButtonPress:
                pt=self.view.mapToScene(event.position())
                for candidate in self.view._scene.items(QRectF(pt.x()-12,pt.y()-12,24,24)):
                    if getattr(candidate,"port_type",None)=="output":
                        return False
                for n in self.active.values():
                    origin=self.view.mapFromScene(n.node.scenePos())
                    pt=(event.position()-origin)/max(.001,self.view._zoom)
                    if QRectF(10,-52,136,42).contains(pt):
                        break
                else:
                    self.dismiss()
        return False
