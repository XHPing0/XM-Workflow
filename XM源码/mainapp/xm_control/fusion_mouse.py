"""Mouse card properties over the live QML canvas. All input values are drafts until Apply."""
from copy import deepcopy
import re

from PySide6.QtCore import Qt, QPoint, QPointF, QTimer, QSignalBlocker
from PySide6.QtWidgets import QDialog, QMenu, QWidget
from mainapp.qml_canvas.quick_view import SCALE_BASE
from mainapp.zujian.stability import StabilityDialog
from .fusion_kit import (Switch, Segments, ACCENT, TINT, MUTED, GREEN, INK, AMBER, icon,
                         label_icon, line_edit, integer, select, guarded, ellipsis)
from .fusion_diagram import number
from .fusion_node import Draft


def offset_text(values, axis):
    low = values.get(axis+"轴偏移最小值",values.get("偏移最小值",0))
    high = values.get(axis+"轴偏移最大值",values.get("偏移最大值",0))
    return str(low) if low==high else f"{low} ~ {high}"


def parse_offset(value):
    tokens = re.split("[~～,，]",value.strip().removesuffix("px").strip())
    if len(tokens)>2 or not all(re.fullmatch(r"[+-]?\d{1,7}",v.strip()) for v in tokens):
        raise ValueError("坐标偏移请填写整数或范围，例如 -3 ~ 5")
    a,b = int(tokens[0]),int(tokens[-1])
    if b<a:
        raise ValueError("偏移上限不能小于下限")
    return a,b


class MousePage(Draft):
    def __init__(self,shell,node):
        super().__init__(shell,node)
        self.view = self.host.view
        self.mounted = False
        self.prior = None
        self.pick_binding={}
        self.wait = deepcopy(self.original.get("post_wait"))
        self.rail = self.surface(11,17,73,835,True)
        for i,(glyph,tip,fn) in enumerate((
                ("layers","卡片库",shell.back),
                ("workflow","工作流",lambda:shell.open("library")),
                ("monitor","窗口绑定",lambda:shell.open("window")),
                ("clock","后置等待",lambda:self.tab(1)))):
            self.action(self.rail,"",fn,10,11+56*i,52,48,glyph,"plain",tip=tip,size=26)
        self.action(self.rail,"",lambda:self.shell.navigate("settings"),10,776,52,48,
                    "settings","plain",tip="设置",size=25)
        self.zoom_button = self.action(self,"",self.zoom_menu,106,797,134,42,"search",size=20)
        palette = self.surface(480,779,294,61,True)
        self.tools = []
        for i,(glyph,tip,fn) in enumerate((
                ("cursor","选择与平移 · 空格拖动临时平移",shell.editor.gestures),
                ("link","更改连线样式",self.host.act_edge_straight.trigger),
                ("scan","适应画布",self.fit),("note","编辑注释",shell.editor.note))):
            b=self.action(palette,"",fn,16+62*i+(26 if i>1 else 0),9,49,43,glyph,"plain",tip=tip,size=26)
            self.tools.append(b)
        self.divider(palette,147,14,1,32)
        self.tools[0].setStyleSheet("QPushButton{background:#5263ff;}")
        self.view._bridge.panStateChanged.connect(self.sync_pointer)
        self.sync_pointer()

        p=self.surface(1028,16,634,837,True)
        self.area(label_icon(p,"mouse","#2451b7",39,"#e6efff"),27,20,71,69)
        self.name=self.title(p,node._display_name or "鼠标操作",120,15,326,47,24)
        self.name.setToolTip(self.name.text())
        self.number=self.title(p,number(dict(id=node.node_id,card_id=node.card_id)),min(463,138+len(self.name.text())*25),17,118,42,20,False,MUTED)
        self.title(p,"鼠标操作",120,53,274,42,19,False,MUTED)
        self.divider(p,27,160,586)
        self.tabs=self.area(Segments(p,["参数设置","后置等待","测试"],tabs=True),28,105,373,57)
        self.tabs.changed.connect(self.tab)
        self.sections=[self.area(QWidget(p),0,166,634,556) for _ in range(3)]
        form,wait,test=self.sections
        for body in self.sections:
            body.setObjectName("mouseSection")
            body.setStyleSheet("#mouseSection{background:white;}")
        values=self.original
        action=values.get("执行方式","单击")
        key=values.get("按键","左键")
        self.actions = ["单击","双击","按住"]
        self.keys=["左键","右键","中键"]
        self.title(form,"操作类型",32,26,180,43,20,False)
        self.title(form,"鼠标按键",32,89,180,43,20,False)
        self.mode=self.area(Segments(form,["单击","双击","按住"],self.actions.index(action)
                                     if action in self.actions else -1),219,25,397,45)
        self.key=self.area(Segments(form,self.keys,self.keys.index(key) if key in self.keys else -1),
                           219,88,397,45)
        self.divider(form,28,158,587)
        self.title(form,"使用传入参数",32,175,300,46,20,False)
        self.incoming=self.area(Switch(form,"使用传入参数",values.get("使用传入参数")),551,183,59,30)
        self.title(form,"目标位置",32,235,172,43,20,False)
        self.target=self.area(line_edit(form,"例如 850,620",values.get("移动坐标","")),219,235,275,43,19)
        self.pick_button=self.action(form,"取点",lambda:guarded(self,self.pick_point),505,235,111,43,"crosshair",px=18)
        self.source=self.action(form," 匹配中心",self.show_source,219,235,397,43,"link","outline")
        self.source.setStyleSheet("QPushButton{text-align:left;padding-left:15px;background:#f8f9fc;}")
        self.title(form,"坐标偏移",32,294,175,45,20,False)
        self.offsets=[]
        for i,axis in enumerate("XY"):
            edit=self.area(line_edit(form,axis+" 偏移",offset_text(values,axis)+" px"),219+i*213,297,184,41,18)
            edit.setTextMargins(24,0,0,0)
            edit.setToolTip("输入一个像素值或最小值 ~ 最大值，未修改时保留原参数")
            self.title(form,axis,232+i*213,297,31,41,18,False,MUTED)
            self.offsets.append(edit)
        self.title(form,"按下时长",32,352,170,45,20,False)
        hold = values.get("长按时长",0)
        self.hold=self.area(integer(form,hold if type(hold) is int else 0,0,3600000," ms"),219,356,397,41,19)
        self.title(form,"输入模式",32,413,172,45,20,False)
        self.capture=self.area(select(form,["前台模式","后台模式"],values.get("输入模式","前台模式")),
                               219,415,397,41,19)
        self.divider(form,28,484,587)
        self.action(form," 更多属性",self.advanced,21,491,207,47,"chevron-right","plain",19)
        self.details=self.title(form,"",247,491,358,47,16,False,MUTED)
        self.divider(form,28,549,587)
        self.title(wait,"等待画面变化或稳定",32,26,538,42,22)
        self.wait_info=self.title(wait,"",32,85,574,175,18,False,MUTED)
        self.wait_info.setWordWrap(True)
        self.action(wait,"配置等待",self.configure_wait,32,286,166,48,"clock")
        self.action(wait,"框选区域",lambda:guarded(self,self.pick_wait),214,286,166,48,"crop")
        self.action(wait,"关闭等待",self.clear_wait,396,286,166,48,"","plain")
        self.title(test,"检查操作参数",32,26,524,45,22)
        self.diagnosis=self.title(test,"",32,92,552,204,19,False,MUTED)
        self.diagnosis.setWordWrap(True)
        self.action(test,"重新检查",self.check,32,313,209,48,"refresh")
        self.action(test,"返回卡片属性",self.advanced,258,313,269,48,"settings")
        self.title(test,"执行测试需先应用修改，并在原生测试窗口确认。",32,384,570,52,17,False,MUTED)
        self.action(p,"取消",self.cancel,27,766,284,49)
        self.apply_button=self.action(p,"应用",lambda:guarded(self,self.apply),331,766,285,49,"","primary",21)
        self.tab(0)
        self.input_changed()
        self.original_fields=self.fields()
        for signal in (self.mode.changed,self.key.changed,self.incoming.toggled,self.hold.valueChanged,
                       self.capture.currentIndexChanged,self.target.textEdited,
                       *(o.textEdited for o in self.offsets)):
            signal.connect(self.change)
        self.incoming.toggled.connect(self.input_changed)
        self.mode.changed.connect(self.input_changed)
        self.key.changed.connect(self.input_changed)
        self.fit_timer=QTimer(self, singleShot=True)
        self.fit_timer.timeout.connect(self.fit)

    def activate(self,visible):
        if visible and not self.mounted:
            if self.host.scene.nodes.get(self.node.node_id) is not self.node:
                self.info("卡片已变化，请重新选择")
                QTimer.singleShot(0,self.cancel)
                return
            self.prior = (self.view._zoom,self.view.mapToScene(self.view.rect().center()))
            self.view.setParent(self)
            self.view.setGeometry(self.rect())
            self.view.lower()
            self.view.show()
            self.mounted=True
            self.view.installEventFilter(self)
            self.fit_timer.start(35)
        elif not visible and self.mounted:
            self.fit_timer.stop()
            self.view.removeEventFilter(self)
            self.mounted=False
            self.shell.editor.reset_pointer()
            self.view.setParent(self.shell.editor)
            self.view.setGeometry(self.shell.editor.rect())
            self.view.lower()
            self.view.show()
            self.view._zoom = self.prior[0]
            self.view.centerOn(self.prior[1])
            self.view._refresh_edges()

    def sync_zoom(self):
        self.zoom_button.setText(f"  {round(self.view._zoom/SCALE_BASE*100)}%")

    def eventFilter(self,obj,event):
        if obj is self.view and event.type()==event.Type.Wheel:
            QTimer.singleShot(0,self.sync_zoom)
        return False

    def resized(self):
        if self.mounted:
            self.view.setGeometry(self.rect())
            self.fit_timer.start(30)

    def fit(self):
        if self.mounted:
            self.view.fit_fusion(90*self.sx,42*self.sy,659*self.sx,115*self.sy)
            self.sync_zoom()

    def zoom_menu(self):
        menu=QMenu(self)
        for pct in (50,75,100,125,150,200):
            def change(checked=False,p=pct):
                self.view._apply_zoom_at(p*SCALE_BASE/100/self.view._zoom,535*self.sx,415*self.sy)
                self.sync_zoom()
            menu.addAction(str(pct)+"%",change)
        menu.exec(self.zoom_button.mapToGlobal(QPoint()))

    def sync_pointer(self):
        self.tools[0].setIcon(icon("hand" if self.view._pan_active else "cursor","white",25))

    def tab(self,index):
        self.tabs.setIndex(index)
        for i,page in enumerate(self.sections):
            page.setVisible(i==index)
        if index==1:
            self.wait_info.setText("完成鼠标操作后按当前工作流连线继续。" if not self.wait else
                f"区域    {self.wait.get('region','—')}\n连续确认    {self.wait.get('confirm_frames','—')} 帧"
                f"\n超时    {self.wait.get('timeout_ms','—')} ms\n可从卡片连接超时与采集失败分支。")
        if index==2:
            self.check()

    def pick_point(self):
        from .fusion_pick import choose
        def use(frame,point,source,change):
            self.pick_binding.update(change)
            self.target.setText(",".join(map(str,point)))
            self.change()
        return choose(self.shell,{**self.original,**self.pick_binding},"鼠标","选取鼠标位置",use,
                      mode="point",initial=self.target.text())

    def pick_wait(self):
        from .fusion_pick import choose
        from mainapp.script_engine.stability import area
        def use(frame,rect,source,change):
            area(rect,(self.wait or {}).get("ignore",[]))
            self.pick_binding.update(change)
            self.wait={**(self.wait or {}),"region":list(rect)}
            self.change()
            self.tab(1)
        return choose(self.shell,{**self.original,**self.pick_binding},"鼠标","框选检测区域",use,
                      initial=(self.wait or {}).get("region",()))

    def configure_wait(self):
        dialog=StabilityDialog(self,self.node,post=self.wait or {})
        if dialog.exec()==QDialog.Accepted:
            self.wait=deepcopy(dialog.value)
            self.change()
            self.tab(1)

    def clear_wait(self):
        self.wait=None
        self.change()
        self.tab(1)

    def upstream(self):
        return [e.start_port.node for name,port in self.node.inputs if name=="参数" for e in port.edges]

    def show_source(self):
        names=[n.effective_title() for n in self.upstream()]
        self.info("坐标来源　"+"、".join(names) if names else "尚未连接参数端口")

    def input_changed(self,*_):
        self.target.setVisible(not self.incoming.isChecked())
        self.pick_button.setVisible(not self.incoming.isChecked())
        self.source.setVisible(self.incoming.isChecked())
        upstream=self.upstream()
        self.source.setText("  "+("匹配中心" if upstream and upstream[0].params.get("传出结果图片中心位置")
                               else "上游坐标" if upstream else "尚未连接参数"))
        self.hold.setEnabled(self.mode.index() in (0,1))
        extras=[]
        if self.mode.index()<0:
            extras.append(str(self.original.get("执行方式")))
        if self.key.index()<0:
            extras.append(str(self.original.get("按键")))
        self.details.setText("当前　"+" / ".join(extras) if extras else "")

    def fields(self):
        return dict(action=self.mode.index(),key=self.key.index(),incoming=self.incoming.isChecked(),
                    x=self.offsets[0].text(),y=self.offsets[1].text(),hold=self.hold.value(),
                    coord=self.target.text().strip(),mode=self.capture.currentText())

    def values(self):
        p={**deepcopy(self.original),**self.pick_binding}
        fields=self.fields()
        for code,key in (("action","执行方式"),("key","按键"),("incoming","使用传入参数"),
                         ("hold","长按时长"),("mode","输入模式"),("coord","移动坐标")):
            v=fields[code]
            if self.original_fields[code]!=v:
                p[key] = self.actions[v] if code=="action" else self.keys[v] if code=="key" else v
        if fields["incoming"] and not self.upstream():
            raise ValueError("请先将上游坐标连接到参数端口，或关闭使用传入参数。")
        if fields["mode"]=="后台模式" and p.get("注入模型") in ("HID驱动","罗技驱动"):
            raise ValueError("后台模式与当前注入模型不兼容，请在高级设置中一起调整。")
        if fields["mode"]=="前台模式" and self.original_fields["mode"]!=fields["mode"]:
            p.pop("后台注入模式",None)
        for axis in "XY":
            field=axis.lower()
            if fields[field]!=self.original_fields[field]:
                a,b=parse_offset(fields[field])
                p[axis+"轴偏移最小值"],p[axis+"轴偏移最大值"]=a,b
        if self.wait:
            p["post_wait"]=deepcopy(self.wait)
        elif self.wait!=self.original.get("post_wait"):
            p.pop("post_wait",None)
        return p

    def check(self):
        try:
            p=self.values()
            source="上游传入坐标" if p.get("使用传入参数") else p.get("移动坐标") or "当前鼠标位置"
            self.diagnosis.setText(f"{p.get('按键','左键')} · {p.get('执行方式','单击')}    {p.get('输入模式','前台模式')}"
                f"\n位置    {source}\n偏移    X  {offset_text(p,'X')} px    Y  {offset_text(p,'Y')} px"
                "\n\n参数检查完成。没有发送鼠标操作。")
        except ValueError as exc:
            self.diagnosis.setText(str(exc))

    def apply(self):
        self.commit(self.values())
        self.shell.back()
