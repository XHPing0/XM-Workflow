"""Read-only flow views for the library, single-card result, debug and incident pages."""
from pathlib import Path
from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QImageReader, QPainter, QPen, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget
from .fusion_kit import INK, MUTED, TINT, ACCENT, GREEN, RED, font, icon
from .frames import safe_template
from .fusion_style import score_text

CARD_ICONS = {"图片":"image","颜色":"palette","鼠标":"mouse","启停":"play","返回":"stop",
    "键盘":"keyboard","系统":"settings","OCR":"ocr","录制":"film","延迟":"clock","场景":"stack",
    "稳定":"monitor","变化":"scan","调用":"workflow","进度":"flag","中转":"link","组合":"layers","顺序":"list"}


def node_title(node):
    return str(node.get("display_name") or node.get("type") or node.get("id") or "")


def number(node):
    value = str(node.get("card_id") or node.get("id") or "").removeprefix("C")
    return f"#{int(value):02d}" if value.isdecimal() and len(value)<12 else value


def picture(root, node):
    try:
        item = node["params"]["图片列表"][0]
        path = safe_template(Path(root), item["saved_path"])
        reader = QImageReader(str(path))
        size = reader.size()
        if not size.isValid() or size.width()*size.height()>32000000:
            return QPixmap()
        if size.width()>960 or size.height()>640:
            reader.setScaledSize(size.scaled(960, 640, Qt.KeepAspectRatio))
        return QPixmap.fromImage(reader.read())
    except (KeyError, IndexError, TypeError, AttributeError, ValueError, OSError):
        return QPixmap()


def show_template(shell, root, item):
    from .fusion_capture import read_frame
    path = safe_template(Path(root), item["saved_path"])
    return shell.open("pixels", frame=read_frame(str(path), "模板原图"), mode="view", title="模板预览")


def visible_wires(graph):
    # A single curve may represent the flow and the associated point packet.
    pairs = {}
    for edge in graph.get("edges", ()):
        a, b = edge["from"]["node"], edge["to"]["node"]
        port = edge["from"].get("port", "")
        if port == "参数" and (a,b,"正则") in pairs:
            continue
        if port == "正则":
            pairs.pop((a,b,"参数"), None)
        pairs[(a,b,port)] = edge
    return list(pairs)


class Diagram(QWidget):
    selected = Signal(int)
    zoomed = Signal(float)
    opened = Signal(int)

    def __init__(self, parent, root, mode="mini"):
        super().__init__(parent)
        self.root, self.mode = root, mode
        self.nodes, self.links, self.pixmaps = {}, [], {}
        self.focus = None
        self.result = {}
        self.zoom, self.pan = 1., QPointF()
        self.drag = None
        self.boxes = {}
        self.reason = "暂无卡片"
        self.setMouseTracking(True)
        self.setAccessibleName("工作流结构预览")

    def set_graph(self, graph, focus=None, result=None):
        graph = graph or {}
        self.nodes = {n["id"]:n for n in graph.get("nodes",[]) if isinstance(n,dict) and type(n.get("id")) is int}
        self.total=len(self.nodes)
        self.links = visible_wires(graph)
        self.pixmaps = {}
        self.focus = focus
        self.result = result or {}
        self.pan = QPointF()
        self.zoom = 1.
        self.update()

    def reset(self):
        self.pan, self.zoom = QPointF(), 1.
        self.zoomed.emit(self.zoom)
        self.update()

    def focus_x(self):
        parents=[a for a,b,_ in self.links if b==self.focus and a!=b and a in self.nodes]
        return .403 if parents and all(self.nodes[a].get("type")=="启停" for a in parents) else .5

    def neighborhood(self):
        """Keep direct predecessors and successors legible without rewriting graph positions."""
        w,h=self.width(),self.height()
        s=min(w/1672,h/875)
        center=QPointF(w/2,h/2)
        rects={}
        def add(key,cx,cy,width,height):
            r=QRectF(0,0,width*self.zoom,height*self.zoom)
            r.moveCenter((QPointF(cx,cy)-center)*self.zoom+center+self.pan)
            rects[key]=r
        before={a for a,b,_ in self.links if b==self.focus and a!=b and a in self.nodes}
        after={b for a,b,_ in self.links if a==self.focus and a!=b and b in self.nodes}-before
        for left,keys in ((True,before),(False,after)):
            count=len(keys)
            def vertical(key):
                value=self.nodes[key].get("y",0)
                return (value if isinstance(value,(float,int)) else 0,key)
            for i,key in enumerate(sorted(keys,key=vertical)):
                kind=self.nodes[key].get("type")
                factor=min(s,h*.78/max(1,count)/218)
                cw,ch=((220,100) if kind=="启停" else (420,185 if kind=="鼠标" else 142))
                width,height=cw*factor,ch*factor
                x=60*s+width/2 if left else w-60*s-width/2
                if count<=2:
                    y=h*.51 if count==1 else 211*s if i==0 else h-235*s
                else:
                    y=h*(.09+.80*(i+.5)/count)
                add(key,x,y,width,height)
        add(self.focus,w*self.focus_x(),h*.514,610*s,388*s)
        return rects

    def layout_boxes(self):
        if self.mode=="detail" and self.focus in self.nodes:
            return self.neighborhood()
        if not self.nodes:
            return {}
        expanded = self.mode == "detail"
        width, height = self.width(), self.height()
        s = min(width/(1672 if expanded else 438), height/(875 if expanded else 300))
        nodes = list(self.nodes.values())
        def coord(n, axis):
            try:
                return max(-1e7, min(1e7, float(n.get(axis,0))))
            except (ValueError, TypeError):
                return 0
        xs, ys = ([coord(n, f) for n in nodes] for f in ("x","y"))
        def target(pos, vals, start, stop):
            return start+(stop-start)*((pos-min(vals))/(max(vals)-min(vals)) if max(vals)>min(vals) else .5)
        if len(nodes)>7:
            s *= min(1., (5/len(nodes))**.5)
        card = self.nodes.get(self.focus) if expanded else None
        boxes = {}
        for n, x, y in zip(nodes, xs, ys):
            kind = n.get("type")
            w,h = (610,388) if n is card else (220,100) if kind=="启停" else (
                (420,185 if kind=="鼠标" else 142) if expanded else
                (129,87) if kind=="图片" else (124,46))
            if not expanded and kind=="启停":
                w,h=85,44
            if self.mode in ("incident","debug") and not expanded:
                w,h=(117,72) if kind=="图片" else (85,45)
            w,h=w*s,h*s
            margin = (60 if expanded else 10)*s
            cx = target(x,xs,margin, width-margin)
            cy = target(y,ys, (211 if expanded else 62)*s, height-(235 if expanded else 65)*s)
            if n is card:
                cx = width*.403 if len(nodes)>1 and min(xs)<x<max(xs) else cx
                cy = height*.514
            elif kind=="启停" and len(nodes)<=7:
                cy=height*.51
            elif not expanded and len(nodes)<=7 and '图片'==kind and min(xs)<x<max(xs):
                cx,cy = width*.416, height*.485
            cx = max(margin+w/2,min(width-margin-w/2,cx))
            cy = max(margin+h/2,min(height-margin-h/2,cy))
            center = (QPointF(cx,cy)-QPointF(width/2,height/2))*self.zoom+QPointF(width/2,height/2)+self.pan
            r=QRectF(0,0,w*self.zoom,h*self.zoom)
            r.moveCenter(center)
            boxes[n["id"]]=r
        return boxes

    def hit(self, point):
        return next((key for key,r in reversed(list(self.boxes.items())) if r.contains(point)), None)

    def mousePressEvent(self, e):
        if e.button()==Qt.LeftButton:
            key = self.hit(e.position())
            if key is not None:
                self.selected.emit(key)
            else:
                self.drag = (e.position(), self.pan)

    def mouseMoveEvent(self, e):
        if self.drag and e.buttons() & Qt.LeftButton:
            self.pan = self.drag[1]+(e.position()-self.drag[0])
            self.update()
        key = self.hit(e.position())
        self.setCursor(Qt.PointingHandCursor if key is not None else Qt.OpenHandCursor)
        self.setToolTip(node_title(self.nodes[key]) if key is not None else "")

    def mouseReleaseEvent(self, e):
        self.drag = None

    def mouseDoubleClickEvent(self, e):
        key = self.hit(e.position())
        if key is not None:
            self.opened.emit(key)
        else:
            self.reset()

    def wheelEvent(self, e):
        old = self.zoom
        self.zoom = max(.35,min(4.,old*(1.12 if e.angleDelta().y()>0 else 1/1.12)))
        delta = e.position()-QPointF(self.width()/2,self.height()/2)
        self.pan = delta-(delta-self.pan)*(self.zoom/old)
        self.update()
        self.zoomed.emit(self.zoom)
        e.accept()

    @staticmethod
    def write(p,r,label,px,bold=False,ink=INK,center=False):
        p.setPen(QColor(ink))
        p.setFont(font(max(7,px),bold))
        value = p.fontMetrics().elidedText(str(label), Qt.ElideRight, max(0,round(r.width())))
        p.drawText(r, Qt.AlignCenter if center else Qt.AlignVCenter|Qt.AlignLeft, value)

    def paintEvent(self, e):
        p = QPainter(self)
        try:
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            expanded = self.mode == "detail"
            base=min(self.width()/1672,self.height()/875) if expanded else min(self.width()/438,self.height()/300)
            if self.mode=="debug":
                base=min(self.width()/760,self.height()/373)
            step = max(12,round((21 if expanded else 14 if self.mode=="debug" else 16)*base))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#f6f7fb"))
            p.drawRoundedRect(self.rect(),12,12)
            p.setPen(QPen(QColor("#d6dbe9"),1.6))
            for x in range(step//2,self.width(),step):
                p.drawPoints([QPointF(x,y) for y in range(step//2,self.height(),step)])
            self.boxes = self.layout_boxes()
            if not self.boxes:
                self.write(p,QRectF(self.rect()),self.reason,17,ink=MUTED,center=True)
                return
            pins = []
            for a,b,port in self.links:
                if a not in self.boxes or b not in self.boxes:
                    continue
                ra,rb=self.boxes[a],self.boxes[b]
                dy = .68 if port=="负则" else .34 if port=="正则" else .5
                if self.mode=="debug" and self.nodes[a].get("type")=="图片":
                    dy=.72 if port=="负则" else .36
                u = QPointF(ra.right(),ra.top()+dy*ra.height())
                v = QPointF(rb.left(),rb.center().y())
                curve = QPainterPath(u)
                bend = max(25,(v.x()-u.x())*.55)
                curve.cubicTo(u+QPointF(bend,0),v-QPointF(bend,0),v)
                color = "#9296a4" if port=="负则" else "#8663dd" if port=="参数" else ACCENT
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(color),max(1.2,(4 if expanded else 2)*base*self.zoom)))
                p.drawPath(curve)
                pins.extend(((u,color),(v,color)))
                if expanded:
                    p.save()
                    p.translate(curve.pointAtPercent(.86))
                    p.rotate(-curve.angleAtPercent(.86))
                    p.drawPolyline([QPointF(-9,-6),QPointF(0,0),QPointF(-9,6)])
                    p.restore()
            for key,r in self.boxes.items():
                if r.intersects(self.rect()):
                    self.card(p,key,r)
            for point,color in pins:
                radius = max(3,(10 if expanded else 4)*self.zoom*base)
                p.setPen(QPen(QColor(color),max(1.5,radius*.34)))
                p.setBrush(Qt.white)
                p.drawEllipse(point,radius,radius)
        finally:
            p.end()

    def card(self,p,key,r):
        node = self.nodes[key]
        kind=node.get("type","")
        big = self.mode=="detail"
        focus = key==self.focus
        photo=kind=="图片"
        s = r.width()/(610 if focus and big else 220 if big and kind=="启停" else 420 if big else 127)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(27,41,78,12))
        radius=min(r.height()*.22, 24 if big else 12)
        p.drawRoundedRect(r.translated(0,4),radius,radius)
        p.setPen(QPen(QColor(ACCENT if focus else "#d0d5e1"),2.2 if focus else 1.4))
        p.setBrush(Qt.white)
        p.drawRoundedRect(r,radius,radius)
        if r.width()<36:
            return
        def box(x,y,w,h):
            return QRectF(r.x()+x*s,r.y()+y*s,w*s,h*s)
        size = (69 if focus else 63 if kind=="启停" else 87) if big else 23
        glyph = CARD_ICONS.get(kind,"box")
        side = box(24 if big else 9, 20 if big else 6 if photo else (r.height()/s-size)/2, size,size)
        color = GREEN if kind=="启停" else INK if kind=="返回" else ACCENT
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e0f7e8" if kind=="启停" else "#eceef3" if kind=="返回" else TINT))
        p.drawRoundedRect(side,side.width()*.22,side.width()*.22)
        inset = side.width()*.2
        icon(glyph,color,max(24,round(side.width()*.7))).paint(p,side.adjusted(inset,inset,-inset,-inset).toRect())
        tx = side.right()+s*(20 if big else 6)
        tw = max(1,r.right()-tx-10*s)
        if big and kind!="启停":
            tw=min(tw,(240 if focus else 182)*s)
        self.write(p,QRectF(tx,side.top(),tw,side.height()*(.52 if big and not focus and kind!="启停" else 1)),
                   node_title(node),s*(36 if focus else 32) if big else s*14,True)
        if big and kind!="启停":
            n=number(node)
            self.write(p,box(364 if focus else 319,24,89,49),n,29*s,True,MUTED)
        params = node.get("params") or {}
        if big and focus and not photo:
            from .fusion_inspector import card_fields
            fields=card_fields(kind,params)
            for i,(label,value) in enumerate(fields):
                rect=box(30,104+i*53,547,48)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#f5f7fb"))
                p.drawRoundedRect(rect,9*s,9*s)
                self.write(p,box(46,104+i*53,196,48),label,22*s,False,MUTED)
                self.write(p,box(256,104+i*53,302,48),value,22*s,True)
        elif photo and (not big or focus):
            if key not in self.pixmaps:
                self.pixmaps[key] = picture(self.root, node)
            pix=self.pixmaps[key]
            target = box(34,107,428,186) if big and focus else box(10,34,106,40)
            if not pix.isNull():
                p.save()
                crop = QPainterPath()
                crop.addRoundedRect(target,11*s,11*s)
                p.setClipPath(crop)
                p.drawPixmap(target,pix,QRectF(pix.rect()))
                p.restore()
            if big and focus:
                result = self.result
                passed = result.get("matched")
                if passed and result.get("box"):
                    p.setPen(QPen(QColor("#23d575"),max(2,4*s)))
                    p.setBrush(Qt.NoBrush)
                    inner = target.adjusted(5,5,-5,-5)
                    for i in (-1,1):
                        for j in (-1,1):
                            v=inner.center()+QPointF(i*inner.width()/2,j*inner.height()/2)
                            p.drawPolyline([v-QPointF(i*24*s,0),v,v-QPointF(0,j*24*s)])
                self.write(p,box(493,99,110,65),"命中",25*s,True,center=True)
                self.write(p,box(489,230,103,65),"未命中",25*s,True,center=True)
                score = result.get("score")
                self.write(p,box(35,312,90,61),"匹配度",25*s,False,MUTED)
                self.write(p,box(128,312,115,61),"—" if score is None else score_text(score),30*s,True,GREEN if passed else INK)
                value = result.get("threshold")
                self.write(p,box(269,312,146,61),f"阈值 {value:.0%}" if value is not None else "阈值 —",25*s,False,MUTED)
                if passed:
                    icon("circle-check",GREEN,31).paint(p,box(452,331,28,28).toRect())
                self.write(p,box(492 if passed else 443,312,114,61),"已命中" if passed else "未命中" if passed is False else "待测试",
                           25*s,True,GREEN if passed else MUTED)
        elif big and kind!="启停":
            detail = str(params.get("result") or (str(params.get("按键",""))+str(params.get("执行方式",""))))
            if not detail:
                from .fusion_inspector import card_fields
                label,value=card_fields(kind,params)[0]
                detail=f"{label}   {value}"
            self.write(p,box(130,73,278,45),detail,25*s,False,MUTED)
            if kind=="鼠标":
                origin = next((self.nodes.get(a,{}) for a,b,_ in self.links if b==key),{})
                center = origin.get("params",{}).get("传出结果图片中心位置")
                source = "匹配中心" if center else "传入坐标"
                self.write(p,box(130,116,278,45),"目标    "+(source if params.get("使用传入参数") else str(params.get("移动坐标",""))),23*s,False,MUTED)

class DebugDiagram(Diagram):
    """Keep the paused graph separate from the live editable scene."""
    def __init__(self, parent, root):
        super().__init__(parent, root, "debug")
        self.breakpoints = set()
        self.visited = set()

    def layout_boxes(self):
        if not self.nodes:
            return {}
        width, height = self.width(), self.height()
        s = min(width/1140, height/560)
        def size(kind):
            return {"图片":(326,196),"启停":(149,68),"返回":(222,88)}.get(kind, (250,90))
        def coord(n, axis):
            try:
                return max(-1e7,min(1e7,float(n.get(axis, 0))))
            except (ValueError, TypeError):
                return 0
        cards = {}
        for key,n in self.nodes.items():
            w,h = size(n.get("type"))
            cards[key] = QRectF(coord(n,"x")*.76, coord(n,"y")*.675, w,h)
        bounds = next(iter(cards.values()))
        for r in cards.values():
            bounds = bounds.united(r)
        unit = min(s, (width-90*s)/bounds.width(), (height-125*s)/bounds.height())*self.zoom
        center = QPointF(width*.53,height*.54)
        boxes = {}
        for key,r in cards.items():
            box = QRectF(0,0,r.width()*unit,r.height()*unit)
            box.moveCenter((r.center()-bounds.center())*unit+center+self.pan)
            boxes[key] = box
        return boxes

    def card(self,p,key,r):
        node = self.nodes[key]
        kind = node.get("type","")
        focus, stopped = key == self.focus, key in self.breakpoints
        photo, start = kind=="图片", kind=="启停"
        s = r.height()/(196 if photo else 68 if start else 88 if kind=="返回" else 90)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(33,50,77,11))
        p.drawRoundedRect(r.translated(0,4*s),16*s,16*s)
        p.setBrush(QColor("#fffbf6") if focus else Qt.white)
        border = "#ec9a00" if focus else ACCENT if key in self.visited else "#c9cedc"
        p.setPen(QPen(QColor(border),max(1,1.8*s)))
        p.drawRoundedRect(r,16*s,16*s)
        if stopped:
            p.setPen(QPen(Qt.white, max(1,2*s)))
            p.setBrush(QColor("#fc4656"))
            p.drawEllipse(r.topRight()+QPointF(-5,4)*s,7*s,7*s)
        if s<.22:
            return
        def box(x,y,w,h):
            return QRectF(r.x()+x*s,r.y()+y*s,w*s,h*s)
        side=box(16,12,42,40) if photo else box(16,14,39,39) if start else box(20,18,52,51)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e7f7eb" if start else "#e8eaf2" if kind=="返回" else TINT))
        p.drawRoundedRect(side,12*s,12*s)
        inset=side.width()*.21
        tint = GREEN if start else INK if kind=="返回" else ACCENT
        icon(CARD_ICONS.get(kind,"box"),tint,max(18,round(32*s))).paint(
            p,side.adjusted(inset,inset,-inset,-inset).toRect())
        params = node.get("params") or {}
        if start:
            self.write(p,box(70,11,75,46),node_title(node),22*s,True)
        elif photo:
            self.write(p,box(72,9,185,43),node_title(node),21*s,True)
            self.write(p,box(260,9,60,43),number(node),19*s,False,MUTED)
            if key not in self.pixmaps:
                self.pixmaps[key] = picture(self.root,node)
            pix=self.pixmaps[key]
            dest = box(24,64,211,84)
            if not pix.isNull():
                p.save()
                clip=QPainterPath()
                clip.addRoundedRect(dest,6*s,6*s)
                p.setClipPath(clip)
                p.drawPixmap(dest,pix,QRectF(pix.rect()))
                p.restore()
            else:
                self.write(p,dest,"无模板预览",17*s,ink=MUTED,center=True)
            for label, y in (("命中",53),("未命中",123)):
                self.write(p,box(244,y,60,35),label,17*s,center=True)
            items = params.get("图片列表") or []
            value = str(items[0].get("name","")).rpartition("-")[2] if items and isinstance(items[0],dict) else ""
            desc = "相似度 "+value+"%" if value.isdecimal() and len(value)<=3 else str(params.get("识别引擎") or "")
            self.write(p,box(27,153,277,35),desc,19*s)
        else:
            self.write(p,box(90,11,123 if kind=="返回" else 104,38),node_title(node),21*s,True)
            if kind!="返回":
                self.write(p,box(196,11,50,38),number(node),18*s,False,MUTED)
            desc = params.get("result") or (str(params.get("按键",""))+str(params.get("执行方式",""))) or kind
            self.write(p,box(90,45,130,32),desc,18*s,False,MUTED)
