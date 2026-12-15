"""Performance trends derived from a single bounded sample window, with gaps left visible."""
import json
import math
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget, QStyledItemDelegate, QFileDialog
from diaoyong.server_config import APP_VERSION
from .fusion_kit import (Segments, Table, label_icon, ACCENT, INK, MUTED, font, icon, guarded)
from .fusion_session import SessionBoard
from .fusion_diagram import node_title, CARD_ICONS
from .performance import statistics


LINES=(("recognition_ms","识别",ACCENT), ("capture_ms","采集","#04bbaa"), ("queue_ms","排队","#6092c5"))


def window_data(service, sid, ms):
    meta, rows, span=service.snapshot(sid,ms,bounds=True)
    start=meta.pop("start")
    meta.pop("end")
    status=service.describe(meta,rows,span)
    report=service.aggregate(meta,rows)
    bins=120
    series={}
    for field,_,_ in LINES:
        sums=[0.]*bins
        counts=[0]*bins
        for row in rows:
            v=row.get(field)
            if type(v) not in (int,float) or not math.isfinite(v) or v<0:
                continue
            idx=min(bins-1,max(0,int((row["at"]-start)*bins/span))) if span else 0
            sums[idx]+=v
            counts[idx]+=1
        series[field]=[round(s/n,4) if n else None for s,n in zip(sums,counts)]
    p95=statistics(r.get("recognition_ms") for r in rows if not (
        r.get("error") or r.get("skipped") or r.get("cancelled")))["p95_ms"]
    return dict(version=APP_VERSION,status=status,report=report,trend=dict(
                recognition_p95_ms=p95,bucket_ms=span*1000/bins,mean=series))


class Chart(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.data={}
        self.note="暂无采样数据"
        self.setAccessibleName("识别、采集、排队耗时折线图")

    def paintEvent(self,event):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            p.scale(self.width()/1612,self.height()/273)
            p.setFont(font(18))
            for idx,(_,label,tint) in enumerate(LINES):
                left=80+idx*119
                p.setPen(QPen(QColor(tint),5,Qt.SolidLine,Qt.RoundCap))
                p.drawLine(left,21,left+22,21)
                p.setPen(QColor(INK))
                p.drawText(QRectF(left+33,0,84,42), Qt.AlignLeft|Qt.AlignVCenter,label)
            values=self.data.get("mean",{})
            maxval=max((v for group in values.values() for v in group if v is not None),default=0)
            magnitude=10**math.floor(math.log10(maxval/3)) if maxval>0 else 1
            step=next(magnitude*i for i in (1,2,5,10,20) if magnitude*i>=maxval/3)
            for i in range(4):
                y=231-58*i
                p.setPen(QColor("#e5e8f0"))
                p.drawLine(80,y,1599,y)
                p.setPen(QColor(INK))
                p.drawText(QRectF(0,y-17,69,34),Qt.AlignVCenter|Qt.AlignRight,f"{step*i:g} ms")
            span=self.data.get("bucket_ms",0)*120/1000
            p.setPen(QColor("#b9c1d5"))
            p.drawLine(80,57,80,231)
            p.drawLine(80,231,1599,231)
            for i in range(7 if span else 1):
                x=80+1519*i/6
                p.setPen(QColor("#b9c1d5"))
                p.drawLine(round(x),231,round(x),238)
                p.setPen(QColor(INK))
                label=f"{span*i/6:.3g} s"
                p.drawText(QRectF(min(1507,x-52),238,104,35),Qt.AlignCenter,label)
            if not any(v is not None for group in values.values() for v in group):
                p.setPen(QColor(MUTED))
                p.drawText(QRectF(100,94,1480,91),Qt.AlignCenter,self.note)
            for key,_,tint in LINES:
                items=values.get(key,[])
                last=None
                p.setPen(QPen(QColor(tint),2.5,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
                for i,v in enumerate(items):
                    if v is None:
                        last=None
                        continue
                    pt=QPointF(80+i*1519/max(1,len(items)-1),231-58*v/step)
                    if last is None:
                        p.drawPoint(pt)
                    else:
                        p.drawLine(last,pt)
                    last=pt
        finally:
            p.end()


class Bars(QStyledItemDelegate):
    def paint(self,p,option,index):
        rect=option.rect
        p.save()
        try:
            p.setClipRect(rect)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            bar=QRectF(rect).adjusted(7,rect.height()*.27,-rect.width()*.14,-rect.height()*.27)
            p.setBrush(QColor("#f0f2f8"))
            p.drawRoundedRect(bar,4,4)
            ratio=index.data(Qt.UserRole+1)
            if ratio is not None:
                p.setBrush(QColor("#ccceff"))
                bar.setWidth(max(1,bar.width()*ratio))
                p.drawRoundedRect(bar,4,4)
            p.setPen(QColor(INK))
            p.setFont(option.font)
            p.drawText(rect.adjusted(18,0,-3,0),Qt.AlignVCenter|Qt.AlignLeft,str(index.data()))
            p.setPen(QColor("#e6eaf1"))
            p.drawLine(rect.bottomLeft(),rect.bottomRight())
        finally:
            p.restore()


def duration(n):
    return "—" if n is None else f"{round(n,2):g} ms"


class Stats(SessionBoard):
    def __init__(self,shell,sid=""):
        super().__init__(shell,sid,interval=1050)
        self.payload=None
        self.frozen=False
        self.breadcrumb("性能分析","chart-no-axes-combined")
        self.ranges=self.area(Segments(self,["近 10 秒","近 60 秒","本次运行"],1),873,22,382,47)
        self.ranges.changed.connect(self.change)
        self.divider(self,1271,32,1,28)
        self.freeze=self.action(self,"暂停刷新",self.pause,1290,22,165,47,"pause")
        self.export=self.action(self,"导出 JSON",self.save,1473,22,178,47,"download","primary")
        upper=self.surface(11,94,1652,379)
        self.metrics=[]
        for i,title in enumerate(("采集帧率","识别 P95","样本数")):
            x=46+i*552
            self.title(upper,title,x,15,110,50,20,False,MUTED)
            self.metrics.append(self.title(upper,"—",x+(95 if i==2 else 116),10,355,59,30))
            if i:
                self.divider(upper,x-56,27,1,27)
        self.divider(upper,20,78,1612)
        self.chart=self.area(Chart(upper),20,86,1612,273)
        lower=self.surface(11,484,1652,374)
        self.title(lower,"卡片耗时",28,9,402,47,25)
        self.action(lower,"",self.more,1589,8,45,45,"more","plain",tip="更多指标及统计开关")
        self.table=self.area(Table(lower,["卡片","调用次数","平均耗时","P95 ↓","最慢一次"],
                            [436,242,239,519,176],line=50,px=19),20,64,1612,252)
        self.table.setItemDelegateForColumn(3,Bars(self.table))
        self.area(label_icon(lower,"info",MUTED,22),28,322,27,39)
        self.note=self.title(lower,"卡片耗时包含主动等待",66,322,1510,40,18,False,MUTED)
        self.export.setEnabled(False)

    def more(self):
        guarded(self, lambda:self.controls.show_performance(self.sid if self.payload else ""))

    def request(self):
        return ((10000,60000,0)[self.ranges.index()],self.frozen)

    @staticmethod
    def collect(controls,data,gate,ms,frozen):
        if frozen:
            return None
        if not controls.performance.enabled:
            return "性能统计已关闭，可在更多指标中开启"
        try:
            return window_data(controls.performance,data["session_id"],ms)
        except ValueError as exc:
            return str(exc)

    def pause(self):
        self.frozen=not self.frozen
        self.freeze.setText(" 继续刷新" if self.frozen else " 暂停刷新")
        self.freeze.setIcon(icon("play" if self.frozen else "pause"))
        self.ranges.setEnabled(not self.frozen)
        self.restart()

    def change(self,index):
        self.payload=None
        self.export.setEnabled(False)
        self.restart()

    def empty(self,error):
        if self.frozen and self.payload:
            return
        self.payload=None
        self.table.setRowCount(0)
        self.export.setEnabled(False)
        for metric in self.metrics:
            metric.setText("—")
        self.chart.note="暂无性能记录，请先运行工作流" if not self.sid else str(error)
        self.chart.data={}
        self.chart.update()
        self.note.setText("卡片耗时包含主动等待")
        self.note.setToolTip(str(error))

    def render(self,data):
        if data is None:
            return
        if isinstance(data,str):
            self.empty(data)
            return
        self.payload=data
        self.export.setEnabled(True)
        status,report=data["status"],data["report"]
        self.chart.data=data["trend"]
        self.chart.note="所选时段没有耗时采样"
        self.chart.setToolTip("显示每个时间段内的平均耗时，空白表示未采样。")
        self.chart.update()
        fps=status["fps"]
        self.metrics[0].setText(f"{fps:.1f} FPS" if fps is not None else "—")
        self.metrics[1].setText(duration(data["trend"]["recognition_p95_ms"]))
        self.metrics[2].setText(str(status["retained"]))
        self.note.setText("卡片耗时包含主动等待"+("  ·  仅显示前 200 项" if report["has_more"] else "")+
                          ("  ·  当前窗口有样本已淘汰，统计仅含保留部分" if status["truncated"] else ""))
        self.note.setToolTip("会话 "+self.sid)
        rows=report["items"]
        scroll=self.table.verticalScrollBar().value()
        selected=self.table.selected()
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(0)
        peak=max((r["p95_ms"] or 0 for r in rows),default=0)
        for r in rows:
            key=r["node_id"]
            n=self.lookup(key)
            title=node_title(n) or r["node_type"] or key
            kind=n.get("type") or r["node_type"] or ""
            glyph=CARD_ICONS.get(kind) or next((g for term,g in
                (("等待","clock"),("识别","scan"),("弹窗","app-window"),("点击","cursor")) if term in kind),"box")
            i=self.table.add((title,r["calls"],duration(r["avg_ms"]),duration(r["p95_ms"]),duration(r["max_ms"])),
                         (key,r["role"],r["path"]),glyph=glyph,tint=INK)
            self.table.item(i,0).setToolTip(f'{title}  ·  {key}  ·  错误 {r["errors"]} 次')
            self.table.item(i,3).setData(Qt.UserRole+1,r["p95_ms"]/peak if peak and r["p95_ms"] is not None else None)
        if selected:
            self.table.choose(selected)
        self.table.verticalScrollBar().setValue(scroll)
        self.table.setUpdatesEnabled(True)

    def save(self):
        payload=self.payload
        if not payload:
            return
        filename,_=QFileDialog.getSaveFileName(self,"导出当前统计","XM运行性能.json","JSON (*.json)")
        if filename:
            guarded(self,lambda:Path(filename).write_text(
                json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8"))
