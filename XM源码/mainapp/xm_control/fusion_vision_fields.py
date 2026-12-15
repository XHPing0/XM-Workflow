"""Visual card controls. Only the explicit lab button opens the large sample workbench."""
from copy import deepcopy

from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QWidget,QSlider,QFileDialog,QSizePolicy
from mainapp.script_engine import capture_profile as profiles
from . import frames
from .fusion_capture import local_source,load_frame
from .fusion_diagram import picture
from .fusion_fields import action,compact,fixed
from .fusion_kit import (text,integer,select,ellipsis,recolor,row_layout,ImageView,ACCENT,
                         MUTED,GREEN,RED,INK)
from .fusion_recognition import FrameView,limited
from .probe import Probe

FRONT="前台模式 后台模式"
DRIVERS="普通键鼠 HID驱动 罗技驱动 虚拟驱动"
WINDOWS=(("跟随工作流","工作流"),("独立窗口","独立窗口"),("沿用原设置","原设置"))


def window_fields(form,*,visual=False):
    panel=form.panel
    p=form.p
    settings=panel.host.scene.workflow_settings
    mode=profiles.window_mode(p) if visual or "窗口来源" in p or p.get("绑定目标窗口") else "原设置"
    def switch(value):
        if value=="独立窗口":
            if not p.get("目标窗口"):
                form.controls["窗口来源"].blockSignals(True)
                form.controls["窗口来源"].setCurrentIndex(form.controls["窗口来源"].findData(mode))
                form.controls["窗口来源"].blockSignals(False)
                choose(True)
                return
            return form.edit({"窗口来源":value,"绑定目标窗口":True},rebuild=True)
        panel.frame=panel.source=None
        reset={"窗口来源":value,"绑定目标窗口":False}
        if visual and value=="原设置" and p.get("范围来源")=="跟随捕获":
            reset["范围来源"]="自定义区域"
        if visual and value=="工作流" and p.get("识别范围坐标系")=="屏幕":
            return form.edit({**reset,"范围来源":"跟随捕获","识别范围坐标系":"客户区"},remove=("图片范围坐标系","识别范围"),rebuild=True)
        return form.edit(reset,rebuild=True)

    def choose(independent):
        if not panel.finish() or not panel.current():
            return
        def use(frame,source):
            if not panel.current():
                raise ValueError("卡片已经变更，请重新选择")
            panel.frame,panel.source=frame,source
            data={"窗口来源":"独立窗口","绑定目标窗口":True,"目标窗口":source.native()}
            remove=[]
            if visual and not (panel.card_type=="颜色" and profiles.scope(panel.card_type,p)=="按点取色"):
                data["范围来源"]="跟随捕获"
                remove.extend(("识别范围","识别范围坐标系","图片范围坐标系"))
            form.edit(data,remove=remove,rebuild=True)
        try:
            initial=local_source(panel.shell,p)
        except (TypeError,ValueError,KeyError,OSError):
            initial=None
        if independent:
            panel.shell.open("window",receiver=use,initial=initial,confirm_text="用于此卡片")
        else:
            panel.shell.open("window",initial=initial)
    try:
        entry=profiles.target(p,settings) if mode!="原设置" else None
    except ValueError:
        entry=None
    name="未绑定"
    if entry:
        x,y,w,h=entry["xm_capture"]["region"]
        name=f"{entry['title'] or '窗口'} · {w} × {h} · ({x}, {y})"
    elif mode=="独立窗口" and isinstance(p.get("目标窗口"),dict):
        name=p["目标窗口"].get("title") or "旧版窗口"
    elif mode=="原设置":
        name="沿用原有运行环境"
    c=form.choice("窗口来源",WINDOWS,"目标窗口",value=mode,change=switch,tip=name)
    row=QWidget(form.body)
    layout=row_layout(row,4)
    current=text(row,"",13,False,MUTED)
    current.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
    ellipsis(current,name,max(134,panel.width()-162))
    layout.addWidget(current,1)
    select_window=action(row,("选择窗口" if not entry else "更改窗口") if mode!="工作流" else
                         ("绑定窗口" if not entry else "更改绑定"),lambda:choose(mode!="工作流"),"monitor","link",
                         "只为这张卡选择窗口" if mode!="工作流" else "设置工作流默认窗口和捕获区域",13)
    fixed(select_window,102)
    layout.addWidget(select_window)
    form.add(row)
    return entry


def probe_frame(source,probe,kind,params,settings,action_name):
    frame=source.grab()
    area=source.region or frame.rect
    bounded=limited(frame,area)
    if action_name!="test":
        return bounded,None
    effective=profiles.resolve(kind,params,settings)
    if not effective.get("识别范围") and profiles.scope(kind,params)=="跟随捕获":
        effective={**effective,"识别范围":",".join(map(str,area))}
    return bounded,probe.test(bounded,kind,effective,annotate=False)


class Visual:
    def __init__(self,form):
        self.f=form
        self.panel=panel=form.panel
        self.body=form.body
        self.p=form.p
        self.kind=panel.card_type
        self.root=panel.editor.controls.root
        self.picking=""
        self.view=None
        self.positions=[]
        self.yolo=False
        if self.kind=="图片":
            self.images()
        elif self.kind=="OCR":
            self.ocr()
        else:
            self.color()
        self.entry=window_fields(form,visual=True)
        self.area()
        panel.reverse=form.flag("反向判断",tip="交换命中与未命中的判断结果")
        if self.kind!="颜色":
            self.outputs()
        self.advanced()
        self.result_box=QWidget(self.body)
        result_layout=row_layout(self.result_box,5,vertical=True)
        self.feedback=text(self.result_box,"",13,False,MUTED)
        self.feedback.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.feedback.setWordWrap(True)
        self.feedback.setTextInteractionFlags(Qt.TextSelectableByMouse)
        result_layout.addWidget(self.feedback)
        self.view=FrameView(self.result_box)
        self.view.setMinimumHeight(144)
        self.view.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.view.setFixedHeight(164)
        self.view.picked.connect(self.picked)
        self.view.clicked.connect(self.point)
        result_layout.addWidget(self.view)
        self.view.hide()
        self.result_box.hide()
        # Put live feedback above the advanced groups even on the shortest supported window.
        form.root.insertWidget(form.root.indexOf(panel.reverse.parentWidget())+1,self.result_box)
        if panel.frame:
            self.view.show_frame(panel.frame,panel.source.region or panel.frame.rect)
        if panel.result:
            self.present(panel.result,scroll=False)

    def ocr(self):
        f=self.f
        f.choice("操作模式","判断结果 提取文字",rebuild=True)
        if self.p.get("操作模式","判断结果")=="判断结果":
            f.choice("判断模式","等于 包含 大于 小于 大于等于 小于等于","判断方式")
            f.line("识别文本","目标文字",hint="输入要判断的内容")
        else:
            f.hint("提取选区内的文字，供后续卡片使用。")

    def color(self):
        f=self.f
        f.choice("取色模式","单点取色 多点取色 多次取色",rebuild=True)
        f.line("颜色",hint="例如 #12AB34",tip="多个颜色用 丨 分隔")
        if profiles.scope(self.kind,self.p)=="按点取色" or not self.p.get("识别范围"):
            f.line("坐标","取色位置",hint="例如 120,90")
        f.buttons(("从画面取色",lambda:self.request("point"),"crosshair"))
        if self.p.get("取色模式") in ("多点取色","多次取色"):
            f.hint("可连续取色，多个取色点用 丨 分隔。")
        row=QWidget(self.body)
        layout=row_layout(row,6)
        for key in "RGB":
            col=QWidget(row)
            line=row_layout(col,3,vertical=True)
            line.addWidget(text(col,key+" 容差",13,False,MUTED))
            ctrl=compact(integer(col,int(self.p.get(key+"容差") or 0),0,255),13)
            ctrl.setAccessibleName(key+" 容差")
            f.controls[key+"容差"]=ctrl
            line.addWidget(ctrl)
            ctrl.valueChanged.connect(lambda n,k=key:f.edit({k+"容差":n}))
            layout.addWidget(col,1)
        f.add(row)

    def images(self):
        from mainapp.script_engine.services.recognition import _xa112
        f=self.f
        mode=_xa112(self.p)
        self.yolo=mode=="YOLO模型"
        def engine(value):
            previous=self.p.get("截图模式")
            capture=value if value=="YOLO模型" else ("批量截图" if previous=="批量截图" else "单张截图")
            f.edit({"识别引擎":value,"截图模式":capture},rebuild=True)
        self.panel.engine=f.choice("识别引擎","模板匹配 YOLO模型",value=mode,change=engine)
        if self.yolo:
            f.line("YOLO模型","模型",hint="模型名称或路径")
            f.add(action(self.body,"选择本地模型",self.model,"folder","outline"))
            f.line("YOLO目标类别","目标类别",hint="逗号分隔，留空为全部",value="，".join(self.p.get("YOLO目标类别") or []),
                   change=lambda raw:f.edit({"YOLO目标类别":[n.strip() for n in raw.replace("，",",").split(",") if n.strip()]}))
            f.number("YOLO置信度",5,90,25,"置信度",suffix=" %")
            return
        items=self.p.get("图片列表") or []
        self.index=self.panel.template_index=max(0,min(self.panel.template_index,len(items)-1))
        if items:
            choices=[(f"{i+1} · {self.panel.parts(t)[0]}",i) for i,t in enumerate(items)]
            f.choice("模板",choices,value=self.index,change=self.choose_template)
        preview=self.panel.preview=ImageView(self.body,"截取或导入一张模板")
        preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        preview.setFixedHeight(92 if items else 63)
        preview.radius=9
        preview.setToolTip("当前匹配模板")
        f.add(preview)
        if items:
            preview.set_image(picture(self.root,{"params":{"图片列表":[items[self.index]]}}))
            if preview.image.isNull():
                preview.empty="模板不可用，请重新选择"
        f.buttons(("截取模板",lambda:self.request("template"),"crop"),
                  ("导入模板",self.import_template,"folder"))
        if items:
            f.buttons(("替换模板",lambda:self.request("replace"),"image","plain"),
                      ("移除模板",self.delete_template,"minus","plain"))
        row=QWidget(self.body)
        layout=row_layout(row,7)
        layout.addWidget(text(row,"相似度",14))
        self.panel.slider=slider=QSlider(Qt.Horizontal,row)
        slider.setRange(1,100)
        slider.setValue(self.panel.parts(items[self.index])[1] if items else 90)
        slider.setEnabled(bool(items))
        slider.setTracking(False)
        slider.setAccessibleName("当前模板相似度")
        layout.addWidget(slider,1)
        self.panel.percent=percent=text(row,f"{slider.value()}%",14,True,ACCENT,Qt.AlignRight|Qt.AlignVCenter)
        percent.setFixedWidth(46)
        layout.addWidget(percent)
        slider.sliderMoved.connect(lambda n:percent.setText(f"{n}%"))
        slider.valueChanged.connect(self.adjust)
        f.add(row)

    def choose_template(self,i):
        self.panel.template_index=i
        self.panel.result=None
        self.panel.render()

    def adjust(self,value):
        items=deepcopy(self.panel.params().get("图片列表") or [])
        if self.index<len(items):
            items[self.index]["name"]=self.panel.parts(items[self.index])[0]+f"-{value}"
            self.panel.percent.setText(f"{value}%")
            self.f.edit({"图片列表":items})

    def delete_template(self):
        items=deepcopy(self.panel.params().get("图片列表") or [])
        if self.index<len(items):
            items.pop(self.index)
            self.f.edit({"图片列表":items},rebuild=True)

    def model(self):
        path,_=QFileDialog.getOpenFileName(self.panel,"选择 YOLO 模型",str(self.root),"ONNX 模型 (*.onnx)")
        if path:
            self.f.edit({"YOLO模型":path},rebuild=True)

    def import_template(self):
        try:
            frame=load_frame(self.panel)
            if frame:
                self.save_template(frame,frame.rect)
        except (ValueError,RuntimeError,OSError) as exc:
            self.tell(str(exc),RED)

    def save_template(self,frame,rect):
        items=deepcopy(self.panel.params().get("图片列表") or [])
        replace=self.picking=="replace" and self.index<len(items)
        if not replace and len(items)>=frames.MAX_TEMPLATES:
            raise ValueError(f"最多添加 {frames.MAX_TEMPLATES} 张模板")
        desc,raw=frames.crop_template(frame,rect,"识别模板",self.panel.slider.value())
        item=frames.save_template(self.root,desc,raw)["template"]
        if replace:
            items[self.index]=item
        else:
            self.panel.template_index=len(items)
            items.append(item)
        return self.f.edit({"图片列表":items},rebuild=True)

    def area(self):
        f,p=self.f,self.p
        which=profiles.scope(self.kind,p)
        choices=[("跟随捕获区域","跟随捕获"),("自定义区域","自定义区域")]
        if self.kind=="OCR":
            choices.append(("上一步传入的范围","使用上一步结果"))
        if self.kind=="颜色":
            choices.append(("按点取色","按点取色"))
        def change(mode):
            values={"范围来源":mode}
            if self.kind=="OCR":
                values["使用传入参数"]=mode=="使用上一步结果"
            if mode=="自定义区域":
                if not p.get("识别范围") and self.entry:
                    values["识别范围"]=",".join(map(str,self.entry["xm_capture"]["region"]))
                return f.edit(values,rebuild=True)
            if self.kind=="图片" and mode=="跟随捕获":
                values["识别范围坐标系"]="客户区"
            return f.edit(values,remove=("识别范围",),rebuild=True)
        self.panel.region=f.choice("范围来源",choices,"识别范围",value=which,change=change)
        if which=="自定义区域":
            f.line("识别范围","位置与尺寸",hint="X,Y,宽,高",change=self.set_area,tip="窗口内容左上角为原点，单位为物理像素")
            if self.entry:
                try:
                    profiles.rectangle(p.get("识别范围"),self.entry["xm_capture"]["region"])
                except ValueError:
                    f.hint("范围不在捕获区域内，请改用跟随捕获区域或重新框选。",RED)
        if which not in ("使用上一步结果","按点取色"):
            f.add(action(self.body,"框选识别范围",lambda:self.request("area"),"crop","outline"))
        elif which=="使用上一步结果":
            f.hint("运行时使用上一步传入的矩形，离线测试需先选择固定区域。")

    def set_area(self,value):
        if value.strip():
            try:
                area=profiles.rectangle(value,self.entry["xm_capture"]["region"] if self.entry else None)
            except ValueError as exc:
                self.panel.message(str(exc))
                return False
            value=",".join(map(str,area))
        return self.f.edit({"识别范围":value,"范围来源":"自定义区域"})

    def outputs(self):
        f=self.f
        f.group("结果与动作")
        f.flag("参数传出","输出识别结果",rebuild=True)
        if self.p.get("参数传出"):
            options=(("传出识别范围","识别范围"),("传出结果图片范围","命中范围"),("传出结果图片中心位置","命中中心")) if self.kind=="图片" else (
                     ("传输识别范围","识别范围"),("传输范围中心","范围中心"),("传输结果文本","识别文字"))
            for key,name in options:
                f.flag(key,name)
        f.flag("正则点击","命中后点击",rebuild=True,tip="仅在工作流运行时执行。识别测试不会点击。")
        if self.p.get("正则点击"):
            f.choice("正则点击输入模式",FRONT,"点击模式")
            f.choice("正则点击注入模型",DRIVERS,"输入方式")

    def advanced(self):
        f=self.f
        f.group("高级设置")
        f.choice("识图模式" if self.kind=="图片" else "识别模式",FRONT,"识别模式")
        if self.kind=="图片":
            if self.yolo:
                for key,name,default in (("类别框","显示类别框",True),("类名","显示类名",True),
                                         ("置信度","显示置信度",True),("全部目标","显示全部目标",False)):
                    f.flag("YOLO显示"+key,name,default)
                f.flag("YOLO屏幕叠加","在屏幕叠加")
            else:
                f.choice("截图模式","单张截图 批量截图",rebuild=True)
                if self.p.get("截图模式")=="批量截图":
                    f.number("批量截图阈值",1,50,10,"截图阈值")
                    f.number("批量截图时长",1,86400,10,"截图时长",suffix=" 秒")
                f.line("图片范围","模板位置",hint="X,Y,宽,高")
                f.choice("图片范围坐标系","客户区 屏幕","模板坐标")
                f.line("图片存储子文件夹","存储子目录")
            f.choice("识别范围坐标系","客户区 屏幕","范围坐标")
        from .fusion_card_fields import extras
        extras(f,self.kind)

    def invalidate(self):
        self.picking=""
        self.result_box.hide()
        self.view.selecting=False
        self.view.unsetCursor()
        self.view.boxes=[]

    def tell(self,message,tint=MUTED,scroll=True):
        self.feedback.setText(message)
        self.feedback.setToolTip(message)
        recolor(self.feedback,tint)
        self.result_box.show()
        if scroll:
            self.f.root.activate()
            def show_result():
                if self.panel.visual is self and self.result_box.isVisible():
                    self.panel.scroll.ensureWidgetVisible(self.result_box,4,5)
            QTimer.singleShot(0,self.result_box,show_result)

    def request(self,which):
        panel=self.panel
        if panel.work.future or not panel.current() or not panel.finish():
            return
        try:
            params=deepcopy(panel.params())
            source=local_source(panel.shell,params)
            if not source:
                raise ValueError("请先绑定窗口。也可以打开识别测试，使用本地图片或历史画面。")
            if which=="test" and self.kind=="OCR" and params.get("使用传入参数"):
                raise ValueError("需要上一步的识别范围。请先在识别测试中框选样本。")
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.view.hide()
            return self.tell(str(exc),RED)
        serial=panel.serial
        panel.test.setEnabled(False)
        panel.test.setText("测试中…" if which=="test" else "获取中…")
        panel.result=None
        self.invalidate()
        self.view.hide()
        self.tell("正在获取最新画面…")
        def done(data,error):
            panel.test.setEnabled(True)
            panel.test.setText("测试一次")
            if panel.visual is not self or serial!=panel.serial or not panel.current() or not panel.isVisible():
                return
            if error:
                return self.tell(error,RED)
            frame,result=data
            panel.frame,panel.source,panel.result=frame,source,result
            self.view.show_frame(frame,frame.rect)
            self.view.show()
            if which=="test":
                self.present(result)
            else:
                self.picking=which
                self.view.selecting=which!="point"
                self.view.setCursor(Qt.CrossCursor)
                self.tell("点击画面取色" if which=="point" else "在画面拖动框选"+("识别范围" if which=="area" else "模板"))
        if not hasattr(panel,"local_probe") or panel.local_probe.local_model_dir!=self.root/(panel.workflow or ""):
            panel.local_probe=Probe(self.root,local_model_dir=self.root/(panel.workflow or ""))
        panel.work.submit(probe_frame,done,source,panel.local_probe,self.kind,params,
                          deepcopy(panel.host.scene.workflow_settings),which)

    def picked(self,rect):
        if not self.panel.current() or not self.picking:
            return
        try:
            frames.box(rect,self.panel.frame.rect)
            if self.picking in ("template","replace"):
                return self.save_template(self.panel.frame,rect)
            data={"识别范围":",".join(map(str,rect)),"范围来源":"自定义区域"}
            if self.kind=="图片":
                data.update(识别范围坐标系="客户区")
            if self.kind=="OCR":
                data.update(使用传入参数=False)
            self.f.edit(data,rebuild=True)
        except (OSError,TypeError,ValueError) as exc:
            self.tell(str(exc),RED)

    def point(self,pt):
        if self.picking!="point" or not self.panel.current():
            return
        p=self.panel.params()
        pos=f"{pt[0]},{pt[1]}"
        color=self.panel.frame.rgb(*pt)
        if p.get("取色模式") in ("多点取色","多次取色"):
            if p.get("坐标"):
                pos=p["坐标"]+"丨"+pos
            if p.get("颜色"):
                color=p["颜色"]+"丨"+color
        self.f.edit({"坐标":pos,"颜色":color,"范围来源":"按点取色"},remove=("识别范围",),rebuild=True)

    def present(self,result,scroll=True):
        self.view.show()
        self.picking=""
        best=result.get("best_hit") or result.get("best_candidate") or {}
        score=best.get("score")
        pieces=["已命中" if result["matched"] else "未命中"]
        if score is not None:
            pieces.append(f"{score:.1%}")
        if result.get("point"):
            pieces.append("("+", ".join(map(str,result["point"]))+")")
        pieces.append(f"{result['elapsed_ms']:.1f} ms")
        detail=result.get("text") or " ".join(str(p["actual"]) for p in result.get("points",[])[:4] if p.get("actual"))
        if isinstance(detail,str) and detail:
            pieces.append(detail[:170])
        boxes=[(hit["rect"],"",GREEN) for hit in result.get("hits",()) if hit.get("rect")]
        for p in result.get("points",()):
            boxes.append(((p["x"]-4,p["y"]-4,8,8),"",GREEN if p["ok"] else RED))
        if not boxes and result.get("region"):
            boxes.append((result["region"],"",ACCENT))
        self.view.boxes=boxes
        self.view.update()
        self.tell("  ·  ".join(pieces),GREEN if result["matched"] else MUTED,scroll)
