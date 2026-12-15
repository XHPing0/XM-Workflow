"""Image, text and color comparisons over one frozen local frame."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt, QSignalBlocker, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QWidget, QSlider, QMenu

from . import frames
from .probe import Probe
from .fusion_capture import Job, Region, local_source, load_frame
from .fusion_kit import (Board, Segments, Switch, ImageView, ACCENT, MUTED, GREEN, RED, INK,
                         guarded, icon, label_icon, line_edit, integer, select, recolor, ellipsis)
from .fusion_node import Draft
from .fusion_inspector import Inspector
from .fusion_diagram import picture
from .documents import fingerprint

KINDS = ("图片","OCR","颜色")


def parse_rect(p):
    try:
        r = [int(v.strip()) for v in str(p.get("识别范围","")).split(",")]
        if len(r)==4 and min(r[:2])>=0 and min(r[2:])>0:
            return tuple(r)
    except (TypeError,ValueError):
        pass
    return None


def run_probe(probe, frame, kind, params, crop, threshold):
    if crop:
        # A preview crop belongs to the local draft until the user applies it.
        with TemporaryDirectory(prefix="xm-match-") as temp:
            local=Path(temp)
            desc,raw=frames.crop_template(frame,crop,"测试模板",threshold)
            candidate=frames.save_template(local,desc,raw)["template"]
            params["图片列表"]=[candidate]
            return Probe(local).test(frame,kind,params,annotate=False)
    return probe.test(frame,kind,params,annotate=False)


class RecognitionPage(Draft):
    def __init__(self,shell,node=None):
        if node is None:
            Board.__init__(self,shell)
            self.workflow,self.node,self.original,self.dirty=None,None,{},False
        else:
            super().__init__(shell,node)
        self.base_kind=node.spec.name if node else "图片"
        self.kind=self.base_kind
        self.drafts={k:{} for k in KINDS}
        self.drafts[self.kind]=deepcopy(self.original)
        self.frame=None
        self.result={}
        self.testing=False
        self.templates=deepcopy(self.original.get("图片列表") or [])
        self.selection=0
        self.crops={}
        self.probe=Probe(self.controls.root)
        self.work=Job(self)
        self.version=0
        self.editing=False
        self.action_mode=""
        self.bound_source=None
        self.roi_changed=set()
        self.applied=False
        self.image_values={}
        self.thumb_info=None

        top=self.surface(14,26,1644,73)
        self.action(top," 返回",self.shell.back,14,9,145,53,"left","plain",21)
        self.divider(top,178,20,1,30)
        self.title(top,"识别测试",215,7,221,56,22)
        self.tabs=self.area(Segments(top,[" 图片识别"," OCR"," 颜色识别"],KINDS.index(self.kind)),513,6,640,59)
        for i,glyph in enumerate(("image","ocr","palette")):
            self.tabs.controls[i].setIcon(icon(glyph,ACCENT if KINDS[i]==self.kind else INK,26))
        self.tabs.changed.connect(self.tab)
        self.test=self.action(top," 测试一帧",self.compare,1443,10,190,52,"crosshair","primary",21,size=25)

        view=self.surface(12,127,1129,721,True)
        self.title(view,"测试画面",29,15,183,48,22)
        self.source=self.action(view,"选择窗口",self.bind,212,18,164,42,"monitor","plain",18)
        self.action(view,"本地图片",self.open_file,386,18,141,42,"folder","plain",17)
        self.fetch=self.action(view,"取新帧",self.capture,537,18,138,42,"camera","plain",17)
        self.paint=self.area(Segments(view,["原图","标注"],1),708,18,183,42)
        self.paint.changed.connect(self.annotate)
        self.divider(view,922,18,1,43)
        self.zoom=self.area(select(view,[("100%",1.),("125%",1.25),("150%",1.5),("200%",2.)]),
                            951,18,151,42,18)
        self.zoom.currentIndexChanged.connect(self.scale_view)
        self.image=self.area(ImageView(view,"选择窗口后取一帧，或打开本地图片进行测试"),20,89,1091,536)
        self.image.picked.connect(self.picked)
        self.image.clicked.connect(self.point)
        self.divider(view,20,638,1090)
        self.badge=self.area(label_icon(view,"info",MUTED,27),29,657,30,32)
        self.state=self.title(view,"未测试",67,647,95,52,20,True,MUTED)
        self.metrics=[]
        for i,(x,w) in enumerate(((208,199),(435,149),(623,193),(823,270))):
            self.divider(view,x-31,661,1,24)
            self.metrics.append(self.title(view,"",x,650,w,46,19,False))
        self.failure=self.title(view,"",190,647,898,55,18,False,RED)
        self.failure.hide()

        box=self.surface(1156,127,505,721,True)
        self.title(box,"识别参数",26,9,183,49,24)
        self.advanced_button=self.action(box,"高级设置",self.advanced,343,14,133,40,"settings","plain",16)
        self.advanced_button.setVisible(node is not None)
        self.sections=[]
        for _ in KINDS:
            area=self.area(QWidget(box),14,70,481,202)
            area.setObjectName("options")
            area.setStyleSheet("#options{background:transparent;}")
            self.sections.append(area)
        photo,chars,color=self.sections
        self.thumbnail=self.area(ImageView(photo,"框选模板"),12,15,288,118)
        self.action(photo," 重新截取",lambda:self.pick("template"),317,43,154,55,"crop","outline",19)
        self.title(photo,"识别引擎",12,154,118,42,19,False)
        self.template_list=self.area(select(photo,["模板匹配"]),135,154,336,42,18)
        self.template_list.currentIndexChanged.connect(self.select_template)
        self.title(chars,"操作模式",12,6,121,46,19,False)
        self.ocr_mode=self.area(select(chars,["判断结果","提取文字"]),135,6,336,45,18)
        self.title(chars,"判断方式",12,72,121,46,19,False)
        self.ocr_judge=self.area(select(chars,["等于","包含","不等于","不包含"]),135,72,336,45,18)
        self.title(chars,"识别文本",12,139,121,46,19,False)
        self.ocr_text=self.area(line_edit(chars,"要匹配的文字"),135,139,336,45,18)
        self.title(color,"取色位置",12,6,121,46,19,False)
        self.coordinates=self.area(line_edit(color,"点击画面取色"),135,6,336,45,18)
        self.title(color,"颜色",12,72,121,46,19,False)
        self.colors=self.area(line_edit(color,"例如 #12AB34"),135,72,336,45,18)
        self.title(color,"RGB 容差",12,139,121,46,19,False)
        self.tolerance=[self.area(integer(color,0,0,255),135+114*i,139,107,45,17) for i in range(3)]
        self.title(box,"识别范围",26,289,119,43,19,False)
        self.scope=self.area(select(box,["自定义区域","完整画面","框选区域","按点取色"]),149,289,336,43,18)
        self.scope.activated.connect(self.scope_action)
        for i,k in enumerate("XYWH"):
            self.title(box,k,28+121*i,347,48,32,18,False)
        self.roi=Region(self,box,[(28+121*i,381,99,42) for i in range(4)],self.change_roi)
        self.caption=self.title(box,"相似度",26,444,314,43,19,False)
        self.percent=self.title(box,"90%",372,444,106,43,19,False)
        self.percent.setAlignment(Qt.AlignVCenter|Qt.AlignRight)
        self.threshold=self.area(QSlider(Qt.Horizontal,box),29,486,449,34)
        self.threshold.setRange(1,100)
        self.threshold.valueChanged.connect(self.slider)
        self.note=self.title(box,"",27,439,449,96,17,False,MUTED)
        self.note.setWordWrap(True)
        self.title(box,"反向判断",26,534,229,47,20,False)
        self.reverse=self.area(Switch(box,"反向判断"),421,542,58,31)
        self.divider(box,26,599,457)
        self.save=self.action(box," 应用到卡片",lambda:guarded(self,self.apply),29,634,454,52,"layers","outline",21)
        for signal in (self.reverse.toggled,self.coordinates.textChanged,self.colors.textChanged,
                       self.ocr_text.textChanged,self.ocr_mode.currentIndexChanged,self.ocr_judge.currentIndexChanged,
                       *(o.valueChanged for o in self.tolerance)):
            signal.connect(self.changed)
        self.rebuild_choices()
        self.tab(KINDS.index(self.kind),first=True)

    def rebuild_choices(self):
        with QSignalBlocker(self.template_list):
            self.template_list.clear()
            for i,t in enumerate(self.templates):
                self.template_list.addItem("模板匹配" if len(self.templates)==1 else
                                           f"{i+1}　{Inspector.parts(t)[0]}",i)
            if not self.templates:
                self.template_list.addItem("模板匹配",0)
            self.template_list.setCurrentIndex(self.selection)

    def select_template(self,index):
        self.selection=index
        self.editing=True
        if index in self.crops:
            self.thumbnail.set_image(self.frame.crop(self.crops[index]))
        else:
            t=self.templates[index:index+1]
            pix=picture(self.controls.root,{"params":{"图片列表":t}})
            self.thumbnail.set_image(pix)
        self.threshold.setValue(self.image_values.get(index,
            Inspector.parts(self.templates[index])[1] if index<len(self.templates) else 90))
        self.percent.setText(f"{self.threshold.value()}%")
        self.editing=False
        self.invalidate()

    def slider(self,value):
        self.percent.setText(f"{value}%")
        if not self.editing:
            self.image_values[self.selection]=value
        self.changed()

    def tab(self,index,first=False):
        if not first:
            self.drafts[self.kind]=self.values()
        self.kind=KINDS[index]
        self.editing=True
        self.tabs.setIndex(index)
        for i,area in enumerate(self.sections):
            area.setVisible(i==index)
            self.tabs.controls[i].setIcon(icon(("image","ocr","palette")[i],ACCENT if i==index else INK,26))
        for obj in (self.caption,self.percent,self.threshold):
            obj.setVisible(index==0)
        self.note.setVisible(index!=0)
        self.note.setText("点击画面取色。单点颜色与区域搜索分别使用真实画面像素。" if index==2 else
                          "识别结果会显示在这里。OCR 的返回坐标为识别范围中心。")
        self.scope.model().item(3).setEnabled(self.kind=="颜色")
        params=self.drafts[self.kind]
        self.reverse.setChecked(bool(params.get("反向判断",False)))
        self.save.setEnabled(self.node is not None and self.kind==self.base_kind)
        self.save.setToolTip("仅能应用到当前同类型卡片" if not self.save.isEnabled() else "保存参数到当前卡片")
        region=parse_rect(params)
        self.scope.setCurrentIndex(0 if region else (3 if self.kind=="颜色" else 1))
        self.roi.set(region or (self.frame.rect if self.frame else (0,0,1,1)))
        if self.kind=="图片":
            self.select_template(self.selection)
        elif self.kind=="OCR":
            for combo,key in ((self.ocr_mode,"操作模式"),(self.ocr_judge,"判断模式")):
                value=params.get(key,combo.itemText(0))
                if combo.findText(value)<0:
                    combo.addItem(value)
                combo.setCurrentText(value)
            self.ocr_text.setText(params.get("识别文本",""))
        else:
            self.coordinates.setText(params.get("坐标",""))
            self.colors.setText(params.get("颜色",""))
            for i,k in enumerate("RGB"):
                self.tolerance[i].setValue(int(params.get(k+"容差",0)))
        self.editing=False
        self.action_mode=""
        self.image.selecting=False
        self.invalidate()

    def invalidate(self):
        self.version+=1
        self.result={}
        self.image.boxes=[]
        self.image.update()
        self.failure.hide()
        self.badge.setPixmap(icon("info",MUTED,26).pixmap(26))
        self.state.setText("未测试")
        recolor(self.state,MUTED)
        for label in self.metrics:
            label.clear()

    def changed(self,*_):
        if not self.editing:
            self.invalidate()
            if self.kind==self.base_kind and self.node is not None:
                self.dirty=True

    def change_roi(self,*_):
        self.roi_changed.add(self.kind)
        self.scope.setCurrentIndex(0)
        self.changed()
        self.image.boxes=[(self.roi.value(),"",ACCENT)]
        self.image.update()

    def values(self,testing=False):
        p=deepcopy(self.drafts[self.kind])
        if self.reverse.isChecked() or "反向判断" in p:
            p["反向判断"]=self.reverse.isChecked()
        if self.scope.currentIndex()==3 and self.kind=="颜色":
            p.pop("识别范围",None)
        elif self.frame or self.kind in self.roi_changed or parse_rect(p):
            p["识别范围"]=",".join(map(str,self.roi.value()))
        if self.kind=="OCR":
            p.update(操作模式=self.ocr_mode.currentText(),判断模式=self.ocr_judge.currentText(),
                     识别文本=self.ocr_text.text() if self.ocr_mode.currentIndex()==0 else "")
        elif self.kind=="颜色":
            p.update(坐标=self.coordinates.text(),颜色=self.colors.text())
            for i,k in enumerate("RGB"):
                p[k+"容差"]=self.tolerance[i].value()
        else:
            items=deepcopy(self.templates)
            for i,v in self.image_values.items():
                if i<len(items):
                    items[i]["name"]=Inspector.parts(items[i])[0]+f"-{v}"
            p["图片列表"]=items[self.selection:self.selection+1] if testing else items
        return p

    def bind(self):
        if not self.crops:
            self.shell.open("window",receiver=self.set_frame)
        else:
            self.info("请先应用或取消本次截取的模板")

    def open_file(self):
        if self.crops:
            return self.info("请先应用或取消本次截取的模板")
        frame=guarded(self,lambda:load_frame(self))
        if frame:
            self.set_frame(frame)

    def capture(self,then_test=False):
        if self.crops:
            return self.info("请先应用或取消本次截取的模板")
        source=local_source(self.shell)
        if not source:
            return self.bind()
        def done(frame,error):
            self.busy(False)
            if error:
                return self.error(error)
            self.set_frame(frame,source)
            if then_test:
                self.compare()
        if self.work.submit(source.grab,done):
            self.busy(True)

    def set_frame(self,frame,source=None):
        self.invalidate()
        self.bound_source=source
        self.frame=frame
        self.image.set_image(frame.image)
        self.source.setToolTip(source.item["title"] if source else frame.source)
        rect=parse_rect(self.drafts[self.kind])
        if self.kind not in self.roi_changed and not rect:
            self.roi.set(source.region if source and source.region else frame.rect)
            if self.scope.currentIndex()!=3 and self.roi.value()!=tuple(frame.rect):
                self.scope.setCurrentIndex(0)
        if self.scope.currentIndex()!=3:
            try:
                frames.box(self.roi.value(),frame.rect)
            except ValueError:
                self.error("卡片范围超出当前画面，请重新框选或选择完整画面")

    def zoom_view(self):
        self.image.zoom=self.zoom.currentData()
        self.image.update()

    def scale_view(self,*_):
        self.zoom_view()

    def pick(self,what):
        if not self.frame:
            return self.info("请先取一帧或打开本地图片")
        self.action_mode=what
        self.image.selecting=True
        self.image.setCursor(Qt.CrossCursor)
        self.info("在测试画面拖动框选"+("模板" if what=="template" else "识别范围"))

    def picked(self,box):
        self.image.selecting=False
        self.image.unsetCursor()
        if self.action_mode=="template":
            try:
                frames.crop_template(self.frame,box,"模板",self.threshold.value())
            except ValueError as exc:
                return self.error(str(exc))
            self.crops[self.selection]=box
            self.thumbnail.set_image(self.frame.crop(box))
            self.changed()
        else:
            self.roi.set(box)
            self.change_roi()
        self.action_mode=""
        self.shell.notice.hide()

    def scope_action(self,i):
        if i==2:
            self.scope.setCurrentIndex(0)
            self.pick("region")
        elif i==1 and self.frame:
            self.roi.set(self.frame.rect)
            self.roi_changed.add(self.kind)
            self.changed()
        else:
            self.changed()

    def point(self,pt):
        if self.kind=="颜色" and self.frame:
            self.coordinates.setText(f"{pt[0]},{pt[1]}")
            self.colors.setText(self.frame.rgb(*pt))
            self.scope.setCurrentIndex(3)
            self.changed()
            self.image.boxes=[((pt[0]-4,pt[1]-4,8,8),self.colors.text(),ACCENT)]
            self.image.update()

    def busy(self,on):
        for control in (self.test,self.fetch,self.tabs):
            control.setEnabled(not on)
        self.test.setText(" 处理中…" if on else " 测试一帧")
        self.save.setEnabled(not on and self.node is not None and self.kind==self.base_kind)

    def error(self,reason):
        self.invalidate()
        self.state.setText("待调整")
        recolor(self.state,RED)
        ellipsis(self.failure,reason)
        self.failure.show()

    def compare(self):
        if self.work.future:
            return
        if not self.frame:
            return self.capture(True)
        self.invalidate()
        marker=self.version
        def done(result,error):
            self.busy(False)
            if marker!=self.version:
                return
            if error:
                return self.error(error)
            self.present(result)
        crop=self.crops.get(self.selection) if self.kind=="图片" else None
        if self.work.submit(run_probe,done,self.probe,self.frame,self.kind,self.values(True),
                            crop,self.threshold.value()):
            self.busy(True)

    def present(self,result):
        self.result=result
        best=result.get("best_hit") or result.get("best_candidate") or {}
        score=best.get("score")
        threshold=best.get("threshold")
        self.state.setText("已命中" if result["matched"] else "未命中")
        tint=GREEN if result["matched"] else MUTED
        recolor(self.state,tint)
        self.badge.setPixmap(icon("circle-check" if result["matched"] else "info",tint,26).pixmap(26))
        values=[f"匹配度  {score:.1%}" if score is not None else self.kind+" 测试",
                f"阈值  {threshold:.0%}" if threshold is not None else "单帧",
                f"耗时  {result['elapsed_ms']:.1f} ms",result.get("text","")]
        for label,value in zip(self.metrics,values):
            ellipsis(label,value)
        if self.kind=="OCR":
            self.note.setText(str(result.get("text") or "未识别到文字")[:160])
            self.note.setToolTip(str(result.get("text","")))
        self.paint.setIndex(1)
        self.annotate()

    def annotate(self,*_):
        boxes=[]
        if self.paint.index()==1 and self.result:
            for hit in self.result.get("hits",[]):
                if hit.get("rect"):
                    boxes.append((hit["rect"],f"{hit['score']:.1%}","#60f8a7"))
            for point in self.result.get("points",[]):
                boxes.append(((point["x"]-4,point["y"]-4,8,8),"",GREEN if point["ok"] else RED))
            if not boxes and self.result.get("region"):
                boxes.append((self.result["region"],"",ACCENT))
        self.image.boxes=boxes
        self.image.update()

    def apply(self):
        if self.node is None or self.kind!=self.base_kind:
            return
        if self.node.params!=self.original or self.host.scene.nodes.get(self.node.node_id) is not self.node:
            raise ValueError("卡片已变化，请重新打开。")
        p=self.values()
        if self.frame and self.scope.currentIndex()!=3:
            frames.box(self.roi.value(),self.frame.rect)
        if self.kind=="图片":
            if p.get("识别引擎")=="YOLO模型" or p.get("截图模式")=="YOLO模型":
                raise ValueError("YOLO 卡请在高级设置中编辑。")
            for i,rect in self.crops.items():
                desc,raw=frames.crop_template(self.frame,rect,"识别模板",self.image_values.get(i,self.threshold.value()))
                item=frames.save_template(self.controls.root,desc,raw)["template"]
                if i<len(p["图片列表"]):
                    p["图片列表"][i]=item
                else:
                    p["图片列表"].append(item)
            if not p["图片列表"]:
                raise ValueError("请先从画面截取模板")
        self.commit(p)
        if self.result and len(self.shell.stack)>1:
            page=self.shell.stack[-2][-1]
            if getattr(page,"node",None) is self.node and hasattr(page,"show_result"):
                best=self.result.get("best_hit") or self.result.get("best_candidate") or {}
                page.show_result(dict(matched=self.result["matched"],score=best.get("score"),
                                 threshold=best.get("threshold"),box=self.result.get("hit_rect"),
                                 duration_ms=round(self.result["elapsed_ms"],1)))
        self.shell.back()

    def shutdown(self):
        super().shutdown()
        self.work.close()
