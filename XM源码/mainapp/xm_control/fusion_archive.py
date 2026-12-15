"""Read-only access to one recording and its frozen, intentionally limited graph."""
from collections import defaultdict
import json
from PySide6.QtCore import Qt, QSize, QRectF
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QStyledItemDelegate,QStyle
from .history import HistoryError
from .timeline import recording_frame
from .fusion_diagram import DebugDiagram
from .fusion_kit import font, INK, MUTED, ACCENT, select


def verify(info,row):
    if (info.get("session_id")!=row["session_id"] or info.get("recording_id")!=row.get("recording_id")
            or row.get("source_revision") and row["source_revision"]!=info.get("source_revision")):
        raise ValueError("回放与所选会话或工作流版本不一致")


def incident_context(library,row):
    key=row["recording_id"]
    with library.open(key) as (db,info):
        verify(info,row)
        raw=db.execute("select data from meta where name='workflow' and length(data)<=16777216").fetchone()
        snapshot=json.loads(raw[0]) if raw else {}
        if snapshot.get("revisions",{}).get("") not in (None,"",row["source_revision"]):
            snapshot={}
        match=db.execute("select data from events where seq=? and kind='watchdog.incident' and track='workflow' limit 1",
                         (row["event_seq"],)).fetchone()
        matched=bool(match and json.loads(match[0]).get("incident_id")==row["incident_id"])
    query={"event_seq":row["event_seq"]} if matched else {"t_ms":row["t_ms"]}
    try:
        if matched:
            try:
                image,data=recording_frame(library,key,source="evidence",**query)
            except HistoryError:
                image,data=recording_frame(library,key,**query)
        else:
            image,data=recording_frame(library,key,**query)
        note="" if matched and data["exact"] else "相邻回放画面，不能作为该次判定的原始证据"
        return snapshot,image,note,data
    except HistoryError as exc:
        return snapshot,None,exc.data["message"],{}


def graph_view(snapshot,path):
    """Reconstruct layout from archived control edges, without loading current templates."""
    nodes={}
    for n in snapshot.get("nodes",[]):
        root,_,leaf=str(n.get("id","")).rpartition("/")
        if path!=root or not leaf.isdecimal() or len(leaf)>9:
            continue
        nodes[leaf]=dict(id=int(leaf),type=str(n.get("type","")),card_id=str(n.get("card_id") or leaf),
                         params={},display_name=str(n.get("type",""))+"  #"+leaf)
    edges=[]
    children=defaultdict(list)
    for edge in snapshot.get("edges",[]):
        a,_,left=str(edge.get("start","")).rpartition("/")
        b,_,right=str(edge.get("end","")).rpartition("/")
        if a==path==b and left in nodes and right in nodes:
            edges.append({"from":{"node":int(left),"port":edge.get("port","")},
                          "to":{"node":int(right),"port":edge.get("target","")}})
            children[left].append(right)
    layers=defaultdict(int)
    starts=sorted(nodes,key=lambda key:nodes[key]["type"]!="启停")
    done=set()
    for seed in starts:
        todo=[(seed,0)]
        for key,depth in todo:
            if key in done:
                continue
            done.add(key)
            nodes[key].update(x=depth*533,y=layers[depth]*367)
            layers[depth]+=1
            todo.extend((kid,depth+1) for kid in children[key] if kid not in done)
    return {"nodes":list(nodes.values()),"edges":edges}


def show_snapshot(page,snapshot,node=""):
    dlg=QDialog(page)
    dlg.setWindowTitle("历史工作流 · 只读")
    dlg.resize(min(1120,page.width()-42), min(673,page.height()-24))
    layout=QVBoxLayout(dlg)
    paths=list(dict.fromkeys(str(n["id"]).rpartition("/")[0] for n in snapshot["nodes"]))
    focus,_,leaf=str(node or "").rpartition("/")
    combo=select(dlg,[(("调用路径 "+path) if path else "主工作流",path) for path in paths],
                 focus if focus in paths else None)
    layout.addWidget(combo)
    diagram=DebugDiagram(dlg,page.controls.root)
    layout.addWidget(diagram,1)
    label=QLabel("仅显示录制保留的卡片和控制连线。布局按执行顺序重建。",dlg)
    layout.addWidget(label)
    def update():
        path=combo.currentData()
        diagram.set_graph(graph_view(snapshot,path),int(leaf) if path==focus and leaf.isdecimal() and len(leaf)<10 else None)
    combo.currentIndexChanged.connect(update)
    update()
    dlg.exec()
    dlg.deleteLater()


class ListCards(QStyledItemDelegate):
    def __init__(self,listing,width,height):
        super().__init__(listing)
        self.listing=listing
        self.width=width
        self.height=height

    def sizeHint(self,option,index):
        size=self.listing.viewport().width()
        return QSize(size,max(56,round(self.height*size/self.width)))

    def paint(self,p,option,index):
        p.save()
        try:
            p.setClipRect(option.rect)
            p.translate(option.rect.topLeft())
            p.scale(option.rect.width()/self.width,option.rect.height()/self.height)
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            if option.state & QStyle.State_Selected:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#e9ecff"))
                p.drawRoundedRect(QRectF(1,3,self.width-2,self.height-6),12,12)
                p.setBrush(QColor(ACCENT))
                p.drawRoundedRect(QRectF(1,9,5,self.height-18),2,2)
            elif option.state & QStyle.State_MouseOver:
                p.fillRect(QRectF(1,1,self.width-2,self.height-2),QColor("#f6f7ff"))
            p.setPen(QColor("#e5e9f1"))
            p.drawLine(12,self.height-1,self.width-12,self.height-1)
            self.content(p,index.row())
        finally:
            p.restore()

    @staticmethod
    def write(p,x,y,w,h,value,px=20,bold=False,tint=INK,align=Qt.AlignLeft):
        p.setFont(font(px,bold))
        p.setPen(QColor(tint))
        p.drawText(QRectF(x,y,w,h),Qt.AlignVCenter|align,p.fontMetrics().elidedText(str(value),Qt.ElideRight,w))
