"""Visual editor for a frozen test sample and explicitly requested live comparisons."""
from dataclasses import replace
from copy import deepcopy

from PySide6.QtCore import Qt, QSignalBlocker, QTimer
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QMenu

from . import frames
from .probe import Probe
from mainapp.script_engine import capture_profile as profiles
from .fusion_capture import local_source, load_frame
from .fusion_kit import ImageView, ACCENT, MUTED, GREEN, RED, INK, guarded, icon, recolor
from .fusion_workspace import PixelPage
from .fusion_style import score_text
from .fusion_pixels import contains
from .fusion_inspector import Inspector
from .fusion_diagram import picture,show_template

KINDS = ("图片","OCR","颜色")


class FrameView(ImageView):
    """Paint a crop, keep overlays and every pointer event in client coordinates."""
    origin=(0,0)

    def local(self,pos,clamp=False):
        point=super().local(pos,clamp)
        if point is not None:
            return (point[0]+self.origin[0],point[1]+self.origin[1])

    def display_rect(self,box):
        x,y,w,h=box
        return super().display_rect((x-self.origin[0],y-self.origin[1],w,h))

    def show_frame(self,frame,area):
        self.origin=tuple(area[:2])
        self.set_image(frame.image if tuple(area)==tuple(frame.rect) else frame.crop(area))


def limited(frame,bounds):
    if tuple(bounds)==tuple(frame.rect):
        return frame
    return replace(frame,image=frame.crop(bounds),rect=list(bounds))


def run_probe(probe, frame, kind, params, draft):
    return probe.test(frame,kind,params,annotate=False,draft=draft)


class RecognitionPage(PixelPage):
    """A single frozen sample, pan/zoom camera and transaction across both panel states."""
    def __init__(self,shell,node=None,*,intent="",member=None,index=0,sample=None,source=None,result=None):
        from mainapp.script_engine.services.recognition import _xa112
        from .fusion_lab import build
        super().__init__(shell,node=node,lab=True,expanded=not intent)
        self.member=member
        self.container=self.original
        self.base_kind=node.spec.name if node else "图片"
        if member is not None:
            self.base_kind=self.container["成员"][member]
            settings=self.container.get("成员设置") or []
            self.original=deepcopy(settings[member]) if member<len(settings) else {}
        self.yolo=self.base_kind=="图片" and _xa112(self.original)=="YOLO模型"
        self.kind=self.base_kind
        self.drafts={k:{} for k in KINDS}
        self.drafts[self.kind]=deepcopy(self.original)
        self.result={}
        self.templates=deepcopy(self.original.get("图片列表") or [])
        self.selection=max(0,min(index,len(self.templates)-1))
        self.append_mode=intent=="template"
        self.replace_index=self.selection if intent=="replace" else None
        if self.append_mode:
            self.selection=len(self.templates)
        self.crops={}
        self.probe=Probe(self.controls.root,local_model_dir=self.controls.root/(self.workflow or ''))
        self.version=0
        self.editing=True
        self.temporary=False
        self.continuous=QTimer(self,interval=600)
        self.continuous.timeout.connect(self.repeat)
        self.roi_changed=set()
        self.image_values={}
        self.recent={k:[] for k in KINDS}
        self.live_generation=0
        self.initial_intent=intent
        self.opened_once=False
        self.last_point=()
        build(self)
        self.scope_index=0
        self.scope.currentIndexChanged.connect(self.remember_scope)
        self.rebuild_choices()
        self.tab(KINDS.index(self.kind),first=True)
        if sample:
            self.set_frame(sample,source,temporary=False)
            if result:
                self.present(result)
            self.opened_once=True
        self.resized()

    def toggle_panel(self):
        show=not self.slide.goal
        self.panel_button.setChecked(show)
        self.slide.move(float(show))
        self.image.setFocus()

    def tool_changed(self,index):
        self.pick(("area","template","point","color")[index])

    def choose_source(self):
        menu=QMenu(self)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        for title,fn in (("使用绑定窗口",self.use_bound),("选择临时窗口…",self.bind),
                         ("打开本地图片…",self.open_file),("选择历史画面…",self.history_frame)):
            menu.addAction(title,fn)
        menu.popup(self.source.mapToGlobal(self.source.rect().bottomLeft()))

    def use_bound(self):
        self.stop()
        source=self.default_source()
        if not source:
            return self.bind()
        self.capture(source_override=source)

    def rebuild_choices(self):
        with QSignalBlocker(self.template_list):
            self.template_list.clear()
            for i,t in enumerate(self.templates):
                self.template_list.addItem(f"{i+1}　{Inspector.parts(t)[0]}",i)
            if not self.templates or self.append_mode:
                self.template_list.addItem("新模板" if self.crops else "待截取模板",len(self.templates))
            self.template_list.setCurrentIndex(self.selection)

    def select_template(self,index):
        if index<0:
            return
        self.selection=index
        self.editing=True
        if self.yolo:
            self.thumbnail.empty=str(self.original.get("YOLO模型") or "请先在卡片属性选择模型")
            self.thumbnail.update()
        elif index in self.crops:
            sample,rect=self.crops[index]
            self.thumbnail.set_image(sample.crop(rect))
        else:
            pix=picture(self.controls.root,{"params":{"图片列表":self.templates[index:index+1]}})
            self.thumbnail.set_image(pix)
        self.threshold.setValue(self.image_values.get(index,
            Inspector.parts(self.templates[index])[1] if index<len(self.templates) else 90))
        self.percent.setText(f"{self.threshold.value()}%")
        self.editing=False
        self.invalidate()
        if self.frame and self.action_mode=="template":
            self.pick("template")

    def enlarge_template(self):
        self.stop()
        if self.selection in self.crops:
            sample,_=self.crops[self.selection]
            return self.shell.open("pixels",frame=sample,mode="view",title="模板预览")
        if self.selection<len(self.templates):
            return guarded(self,lambda:show_template(self.shell,self.controls.root,self.templates[self.selection]))

    def slider(self,value):
        self.percent.setText(f"{value}%")
        if not self.editing:
            self.image_values[self.selection]=value
        self.changed()

    def tab(self,index,first=False):
        if not first:
            self.stop()
            self.drafts[self.kind]=self.values()
        self.kind=KINDS[index]
        self.editing=True
        self.tabs.setIndex(index)
        for i,area in enumerate(self.sections):
            area.setVisible(i==index)
            self.tabs.controls[i].setIcon(icon(("image","ocr","palette")[i],ACCENT if i==index else INK,19))
        for obj in (self.caption,self.percent,self.threshold):
            obj.setVisible(index==0 and not self.yolo)
        self.tools.controls[1].setEnabled(index==0 and not self.yolo)
        self.note.setVisible(index!=0 or self.yolo)
        self.note.setText("在画面上选取颜色，可用方向键微调当前点。" if index==2 else
                          "识别结果显示在这里，坐标取识别区域中心。")
        if index==0 and self.yolo:
            self.note.setText("使用当前卡片的 YOLO 模型和类别，置信度 "+str(self.original.get("YOLO置信度",25))+"%")
        self.scope.model().item(3).setEnabled(self.kind=="颜色")
        params=self.drafts[self.kind]
        self.reverse.setChecked(bool(params.get("反向判断",False)))
        self.how.setText("仅用于本次测试" if self.node is None else
                         "应用后才会更新卡片" if self.kind==self.base_kind else "仅测试，切回"+self.base_kind+"后可应用到卡片")
        self.sync_save()
        self.restore_scope()
        self.action_mode="color" if index==2 and self.scope.currentIndex()!=0 else "area"
        if self.kind=="图片":
            self.engine.setCurrentIndex(int(bool(params.get("原图精确匹配")) and not self.yolo))
            self.select_template(self.selection)
        elif self.kind=="OCR":
            for combo,key in ((self.ocr_mode,"操作模式"),(self.ocr_judge,"判断模式")):
                value=params.get(key,combo.itemText(0))
                if combo.findText(value)<0:
                    combo.addItem(value)
                combo.setCurrentText(value)
            self.ocr_text.setText(params.get("识别文本",params.get("匹配文本",params.get("期望文本",""))))
        else:
            self.coordinates.setText(params.get("坐标",params.get("识别坐标","")))
            self.colors.setText(params.get("颜色",params.get("色值","")))
            for i,k in enumerate("RGB"):
                self.tolerance[i].setValue(int(params.get(k+"容差",0)))
        self.editing=False
        self.last_point=()
        self.pick(self.action_mode,initial=True)
        self.invalidate()
        self.recent_tests()

    def restore_scope(self):
        params=self.drafts[self.kind]
        which=profiles.scope(self.kind,params)
        region=None
        if which=="自定义区域" and (not self.temporary or self.kind in self.roi_changed):
            try:
                region=profiles.rectangle(params.get("识别范围"))
            except ValueError:
                pass
        if self.scope.count()>4:
            self.scope.removeItem(4)
        if which=="使用上一步结果":
            self.scope.addItem(which)
            self.scope.model().item(4).setEnabled(False)
            self.scope.setCurrentIndex(4)
        else:
            self.scope.setCurrentIndex(0 if region else (3 if which=="按点取色" else 1))
        self.roi.set(region or self.bounds or (0,0,1,1))

    def invalidate(self):
        self.version+=1
        self.result={}
        self.annotate()
        self.failure.hide()
        self.badge.setPixmap(icon("info",MUTED,20).pixmap(20))
        self.state.setText("未测试")
        recolor(self.state,MUTED)
        self.score.clear()
        self.cost.clear()
        self.message_label.hide()

    def changed(self,*_):
        if not self.editing:
            self.invalidate()
            if self.kind==self.base_kind and self.node is not None:
                self.dirty=True

    def change_roi(self,*_):
        if self.frame:
            self.begin_edit()
            self.picked(self.roi.value())
        else:
            self.scope.setCurrentIndex(0)
            self.roi_changed.add(self.kind)
            self.changed()

    def values(self,testing=False):
        p=deepcopy(self.drafts[self.kind])
        if self.reverse.isChecked() or "反向判断" in p:
            p["反向判断"]=self.reverse.isChecked()
        if testing or self.kind in self.roi_changed:
            if self.scope.currentIndex()==3 and self.kind=="颜色":
                p.pop("识别范围",None)
                p["范围来源"]="按点取色"
            else:
                follow=self.scope.currentIndex()==1 and not self.temporary
                if not testing and follow and profiles.target(p,self.host.scene.workflow_settings):
                    p.pop("识别范围",None)
                    p["范围来源"]="跟随捕获"
                else:
                    p["识别范围"]=",".join(map(str,self.roi.value()))
                    p["范围来源"]="自定义区域"
                if self.kind=="OCR":
                    p["使用传入参数"]=False
                if self.kind=="图片":
                    p["识别范围坐标系"]="客户区"
        if self.kind=="OCR":
            p.update(操作模式=self.ocr_mode.currentText(),判断模式=self.ocr_judge.currentText(),
                     识别文本=self.ocr_text.text())
        elif self.kind=="颜色":
            p.update(坐标=self.coordinates.text(),颜色=self.colors.text())
            for i,k in enumerate("RGB"):
                p[k+"容差"]=self.tolerance[i].value()
        elif not self.yolo:
            if self.engine.currentData() or "原图精确匹配" in p:
                p["原图精确匹配"]=bool(self.engine.currentData())
            items=deepcopy(self.templates)
            for i,v in self.image_values.items():
                if i<len(items):
                    items[i]["name"]=Inspector.parts(items[i])[0]+f"-{v}"
            p["图片列表"]=items
        if testing and self.temporary:
            p.pop("目标窗口",None)
            p["绑定目标窗口"]=False
        return p

    def default_source(self):
        try:
            return local_source(self.shell,self.original if self.node else None)
        except (ValueError,TypeError,OSError,KeyError,AttributeError) as exc:
            self.error(str(exc))
            return None

    def bind(self):
        self.stop()
        self.shell.open("window",receiver=self.use_sample,initial=self.bound_source or self.default_source())

    def use_sample(self,frame,source):
        self.set_frame(frame,source,replace_range=True,temporary=True)

    def open_file(self):
        self.stop()
        frame=guarded(self,lambda:load_frame(self))
        if frame:
            self.set_frame(frame,replace_range=True,temporary=True)

    def history_frame(self):
        self.stop()
        self.shell.open("history",receiver=self.import_history)

    def import_history(self,image,meta):
        from .fusion_media import history_quality
        area=profiles.rectangle(meta["rect"])
        w,h=area[2:]
        if w*h>16777216 or image.isNull():
            raise ValueError("历史画面尺寸无效，请重新选择")
        label=f"历史画面 · {meta['actual_ms']/1000:.2f} 秒"
        if (image.width(),image.height())!=(w,h):
            raise ValueError("这条历史记录仅有缩放预览，无法用于原像素选取。请选择原尺寸画面。")
        self.quality=history_quality(meta)
        frame=frames.Frame(image.convertToFormat(QImage.Format_RGBA8888),list(area),label)
        self.set_frame(frame,replace_range=True,temporary=True)
        if not meta.get("lossless"):
            self.message("这张历史画面已经过压缩，精确匹配和取色建议改用原图。")

    def stop(self):
        self.live_generation+=1
        self.auto.setChecked(False)
        self.continuous.stop()
        self.auto.setText("连续测试")

    def live(self):
        if not self.auto.isChecked():
            return self.stop()
        if not self.bound_source and (self.frame or not self.default_source()):
            self.stop()
            return self.info("连续测试需要窗口画面，请先选择测试窗口")
        self.auto.setText("停止测试")
        self.continuous.start()
        self.repeat()

    def repeat(self):
        if not self.work.future and self.continuous.isActive() and self.isVisible():
            self.capture(True)

    def capture(self,then_test=False,source_override=None):
        if self.work.future or self.disposed:
            return
        source=source_override or self.bound_source or self.default_source()
        if not source:
            self.stop()
            return self.bind()
        generation=self.live_generation
        def done(frame,error):
            self.busy(False)
            if generation!=self.live_generation:
                return
            if error:
                return self.error(error)
            try:
                self.set_frame(frame,source,temporary=False if source_override else self.temporary,
                               replace_range=source_override is not None)
            except (ValueError,TypeError,OSError) as exc:
                return self.error(str(exc))
            if then_test:
                self.compare()
        if self.work.submit(source.grab,done):
            self.busy(True)

    def set_frame(self,frame,source=None,*,replace_range=False,temporary=None):
        bounds=tuple(frames.box(source.region if source and source.region else None,frame.rect))
        if tuple(frame.rect[2:])!=frame.image.size().toTuple():
            raise ValueError("画面尺寸与记录不符，请刷新画面")
        reset=replace_range or (bool(source) and temporary is None)
        if reset:
            # Commit the edited range to this tab's draft before changing the sample.
            # A temporary sample's default test bounds never overwrite the card.
            if self.kind in self.roi_changed:
                self.drafts[self.kind]=self.values()
            self.roi_changed.clear()
        self.invalidate()
        self.temporary=bool(source) if temporary is None else temporary
        self.bound_source=source
        self.frame=frame
        self.bounds=bounds
        if not frame.source.startswith("历史画面"):
            self.quality="JPEG 已压缩" if "JPEG" in frame.source else ""
        if reset:
            self.restore_scope()
            self.viewport.setIndex(0)
            self.image.change_zoom(0)
            self.last_point=()
        if self.scope.currentIndex()!=0:
            self.roi.set(self.bounds)
        source_title=("临时窗口" if self.temporary else "绑定窗口") if source else (
                      "历史画面" if frame.source.startswith("历史画面") else "本地图片")
        self.source.setText(source_title+" ")
        self.fetch.setEnabled(bool(source))
        self.viewport.setVisible(self.bounds!=tuple(frame.rect))
        if self.bounds==tuple(frame.rect):
            self.viewport.setIndex(0)
        self.redraw()
        mode=self.action_mode
        if self.initial_intent:
            mode={"replace":"template","point":"color","preview":"area"}.get(self.initial_intent,self.initial_intent)
            self.initial_intent=""
        self.pick(mode,initial=True)
        if self.scope.currentIndex()!=3 and not contains(self.bounds,self.roi.value()):
            self.error("原有识别范围超出当前捕获区域，请重新框选或选择跟随捕获区域。")
        self.sync_save()

    def redraw(self,*_):
        super().redraw()
        self.annotate()

    def activate(self,visible):
        super().activate(visible)
        if not visible:
            self.stop()
        elif not self.opened_once:
            self.opened_once=True
            try:
                source=local_source(self.shell,self.original if self.node else None)
            except (KeyError,ValueError,TypeError,OSError) as exc:
                return self.error(str(exc))
            if source:
                self.bound_source=source
                self.capture()
            elif self.initial_intent:
                self.image.empty="请从左上角选择窗口或图片，再进行选取。"
                self.image.update()

    def begin_edit(self):
        super().begin_edit()
        if self.continuous.isActive():
            self.stop()
            self.message("已定格当前画面，连续测试已暂停")

    def pick(self,what,*,initial=False):
        if not initial:
            self.begin_edit()
        if what=="region":
            what="area"
        if what=="template" and (self.kind!="图片" or self.yolo):
            what="area"
        self.action_mode=what
        self.tools.setIndex(("area","template","point","color").index(what))
        selection=self.roi.value()
        self.image.points=[]
        point=()
        if what=="template":
            selection=()
            if self.selection in self.crops:
                sample,box=self.crops[self.selection]
                if self.frame and sample.frame_id==self.frame.frame_id:
                    selection=box
            elif self.selection<len(self.templates):
                previous=self.templates[self.selection].get("client_rect")
                if isinstance(previous,(list,tuple)) and len(previous)==4 and all(type(v) is int for v in previous):
                    selection=previous
        if what in ("point","color"):
            point=self.last_point
            if self.kind=="颜色":
                try:
                    points=[tuple(map(int,p.strip().split(","))) for p in self.coordinates.text().split("丨") if p.strip()]
                    self.image.points=[p for p in points if len(p)==2 and contains(self.bounds,(*p,1,1))]
                    if self.image.points:
                        point=self.image.points[-1]
                except (ValueError,TypeError):
                    pass
        self.image.set_mode(what,selection,point)
        self.show_fields()
        self.annotate()
        if not initial or not self.continuous.isActive():
            self.image.setFocus()
        if not initial and not self.frame:
            self.message("请先选择窗口、本地图片或历史画面")
        elif what=="template" and not self.image.region and not self.continuous.isActive():
            self.message("拖动框选模板，方向键微调，确认后才保存")

    def picked(self,box):
        if not self.frame:
            return
        try:
            box=tuple(profiles.rectangle(box,self.bounds))
            if self.action_mode=="template":
                if min(box[2:])<3 or box[2]*box[3]>frames.MAX_TEMPLATE_PIXELS:
                    raise ValueError("模板宽高至少 3 像素，面积超限时请缩小选区")
                if self.selection>=frames.MAX_TEMPLATES:
                    raise ValueError(f"最多添加 {frames.MAX_TEMPLATES} 张模板")
                # Keep the frozen pixels in memory. Encoding and disk writes only happen on Apply.
                sample=limited(self.frame,box)
                self.crops[self.selection]=(sample,box)
                self.thumbnail.set_image(sample.image)
                self.image_values[self.selection]=self.threshold.value()
                self.rebuild_choices()
            else:
                self.action_mode="area"
                self.scope.setCurrentIndex(0)
                self.roi_changed.add(self.kind)
                self.roi.set(box)
            if self.image.mode!=self.action_mode:
                self.image.set_mode(self.action_mode,box)
            self.image.region=box
            self.show_fields()
            self.changed()
        except (ValueError,TypeError) as exc:
            self.pick(self.action_mode,initial=True)
            return self.error(str(exc))

    def remember_scope(self,index):
        if index!=2:
            self.scope_index=index

    def scope_action(self,i):
        if i==2:
            self.scope.setCurrentIndex(self.scope_index)
            self.pick("area")
            return self.message("请拖动框选识别范围")
        elif i==1 and self.frame:
            self.roi.set(self.bounds)
        self.roi_changed.add(self.kind)
        self.pick("color" if i==3 else "area")
        self.changed()

    def point(self,pt,*,replace_last=False):
        if not self.frame:
            return
        if not contains(self.bounds,(*pt,1,1)):
            return self.error("请在选中的捕获区域内取色")
        self.last_point=tuple(pt)
        self.image.point=self.last_point
        self.show_preview((*pt,1,1))
        if self.kind=="颜色":
            multi=self.original.get("取色模式") in ("多点取色","多次取色")
            coords=self.coordinates.text().split("丨") if multi and self.coordinates.text() else []
            colors=self.colors.text().split("丨") if multi and self.colors.text() else []
            if replace_last:
                coords=coords[:-1]
                colors=colors[:-1]
            if len(coords)>=128:
                return self.error("已达到 128 个取色点上限")
            coords.append(f"{pt[0]},{pt[1]}")
            colors.append(self.frame.rgb(*pt))
            self.coordinates.setText("丨".join(coords))
            self.colors.setText("丨".join(colors))
            self.scope.setCurrentIndex(3)
            self.roi_changed.add(self.kind)
            if replace_last and self.image.points:
                self.image.points.pop()
            self.image.points=(self.image.points if multi else [])+[tuple(pt)]
            self.changed()
        self.image.update()

    def move_point(self,pt):
        self.point(pt,replace_last=True)

    def sync_save(self):
        self.save.setEnabled(not self.work.future and self.node is not None and self.kind==self.base_kind)
        self.save.setVisible(self.node is not None)
        if self.node is None:
            self.cancel_button.setText("返回")

    def busy(self,on):
        for control in (self.test,self.tabs,self.source):
            control.setEnabled(not on)
        self.fetch.setEnabled(not on and (not self.frame or self.bound_source is not None))
        self.test.setText(" 处理中…" if on else " 测试一次")
        self.sync_save()

    def error(self,reason):
        self.stop()
        self.invalidate()
        self.state.setText("待调整")
        recolor(self.state,RED)
        self.failure.setText(str(reason))
        self.failure.setToolTip(str(reason))
        self.failure.show()
        if not self.slide.goal:
            self.message(reason)

    def compare(self):
        if self.work.future:
            return
        if not self.frame:
            return self.capture(True)
        if self.action_mode=="template" and self.selection in self.crops:
            self.pick("area",initial=True)
        self.invalidate()
        marker=self.version
        def done(result,error):
            self.busy(False)
            if marker!=self.version:
                return
            if error:
                return self.error(error)
            self.present(result)
        if self.scope.currentIndex()==4:
            return self.error("范围来自上一步，单卡测试无法获取。请先框选测试范围，应用后将改用固定范围。")
        draft={}
        if self.kind=="图片" and not self.yolo:
            if self.append_mode and len(self.templates) not in self.crops:
                return self.error("请先拖动框选需要添加的模板。")
            draft={i:(sample.image,self.image_values[i]) for i,(sample,_) in self.crops.items()}
        if self.scope.currentIndex()!=3:
            try:
                profiles.rectangle(self.roi.value(),self.bounds)
            except ValueError as exc:
                return self.error(str(exc))
        if self.work.submit(run_probe,done,self.probe,limited(self.frame,self.bounds),self.kind,self.values(True),draft):
            self.busy(True)

    def present(self,result):
        self.result=result
        from datetime import datetime
        best=result.get("best_hit") or result.get("best_candidate") or {}
        score=best.get("score")
        name="已命中" if result["matched"] else "未命中"
        tint=GREEN if result["matched"] else "#ad630e"
        self.state.setText(name)
        recolor(self.state,tint)
        self.badge.setPixmap(icon("circle-check" if result["matched"] else "info",tint,20).pixmap(20))
        self.score.setText(score_text(score) if score is not None else self.kind)
        self.cost.setText(f"{result['elapsed_ms']:.1f} ms")
        if self.kind=="OCR":
            self.note.setText(str(result.get("text") or "未识别到文字")[:160])
            self.note.setToolTip(str(result.get("text","")))
        entries=self.recent[self.kind]
        entries.insert(0,(datetime.now().strftime("%H:%M:%S"),name,self.score.text(),self.cost.text()))
        del entries[3:]
        self.recent_tests()
        self.paint.setIndex(1)
        self.annotate()
        if not self.slide.goal:
            self.message("  ·  ".join((name,self.score.text(),self.cost.text())))

    def recent_tests(self):
        history=self.recent[self.kind]
        self.recent_empty.setVisible(not history)
        for i,(row,cells) in enumerate(self.recent_rows):
            row.setVisible(i<len(history))
            if i<len(history):
                for label,value in zip(cells,history[i]):
                    label.setText(value)
                recolor(cells[1],GREEN if history[i][1]=="已命中" else "#ad630e")

    def annotate(self,*_):
        boxes=[(self.bounds,"捕获区域",ACCENT)] if self.viewport.index() and self.bounds else []
        if self.paint.index()==1 and self.result:
            for hit in self.result.get("hits",[]):
                if hit.get("rect"):
                    boxes.append((hit["rect"],score_text(hit["score"]),"#60f8a7"))
            for point in self.result.get("points",[]):
                boxes.append(((point["x"]-4,point["y"]-4,8,8),"",GREEN if point["ok"] else RED))
        self.image.boxes=boxes
        self.image.update()

    def apply(self):
        if self.node is None or self.kind!=self.base_kind:
            return
        if (self.node.params!=self.container or self.host.scene.nodes.get(self.node.node_id) is not self.node
                or self.workflow!=self.host.active_script or self.host.scene.engine_locked or self.controls.manager.active_scripts()):
            raise ValueError("卡片已变化或正在运行，请停止后重新打开。")
        p=self.values() if self.dirty else deepcopy(self.original)
        if self.bound_source and not self.temporary and self.frame and (self.crops or self.kind in self.roi_changed):
            self.bound_source.validate()
        if self.frame and self.scope.currentIndex()!=3:
            profiles.rectangle(self.roi.value(),self.bounds)
        if self.frame and self.scope.currentIndex()==3:
            profiles.check_points(p.get("坐标"),self.bounds)
        settings=self.host.scene.workflow_settings
        if self.dirty:
            profiles.resolve(self.kind,p,settings)
        if self.kind=="图片" and not self.yolo:
            if self.append_mode and len(self.templates) not in self.crops:
                raise ValueError("请先拖动框选需要添加的模板。")
            if self.replace_index is not None and self.replace_index not in self.crops:
                raise ValueError("请先在画面上重新截取要替换的模板。")
            encoded=[]
            for i,(sample,rect) in self.crops.items():
                desc,raw=frames.crop_template(sample,rect,"识别模板",self.image_values[i])
                encoded.append((i,rect,desc,raw))
            for i,rect,desc,raw in encoded:
                item=frames.save_template(self.controls.root,desc,raw)["template"]
                item["client_rect"]=list(rect)
                if i<len(p["图片列表"]):
                    p["图片列表"][i]=item
                else:
                    p["图片列表"].append(item)
        from .fusion_node import update_node
        applied=p
        if self.member is not None:
            applied=deepcopy(self.container)
            if p!=self.original:
                rows=applied.get("成员设置") or []
                applied["成员设置"]=rows
                while len(rows)<len(applied["成员"]):
                    rows.append({})
                rows[self.member]=p
        update_node(self.shell,self.node,applied,self.container)
        self.dirty=False
        inspector=self.shell.editor.inspector
        if inspector.node is self.node and inspector.member==self.member:
            inspector.template_index=self.selection
        if self.result and not self.temporary and len(self.shell.stack)>1:
            page=self.shell.stack[-2][-1]
            if getattr(page,"node",None) is self.node and hasattr(page,"show_result"):
                best=self.result.get("best_hit") or self.result.get("best_candidate") or {}
                page.show_result(dict(matched=self.result["matched"],score=best.get("score"),
                                 threshold=best.get("threshold"),box=self.result.get("hit_rect"),
                                 duration_ms=round(self.result["elapsed_ms"],1)))
        self.shell.back()
