"""Typed parent/child call bindings. Runtime contracts stay authoritative."""
from copy import deepcopy
from PySide6.QtCore import Qt, QSize, QSignalBlocker, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath
from PySide6.QtWidgets import (QWidget, QListWidget, QListWidgetItem, QInputDialog,
                               QMenu, QDialog, QFormLayout, QDialogButtonBox, QMessageBox)
from mainapp.script_engine import project, dependencies, contracts
from mainapp.zujian.interface_editor import TYPE_LABELS, parse, show
from .fusion_node import Draft, outgoing
from .fusion_kit import (MUTED, INK, ACCENT, TINT, GREEN, RED, AMBER, Switch, guarded,
                         ellipsis, select, integer, icon, label_icon, text, btn, recolor, line_edit,
                         row_layout, scroll_content, font)


class CallLink(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setStyleSheet("background:transparent;")

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(self.width()/1176,self.height()/179)
        p.setBrush(QColor("#f8f9fd"))
        p.setPen(QPen(QColor("#eaeefa")))
        p.drawRoundedRect(QRectF(1,1,1174,177),16,16)
        p.setPen(Qt.NoPen)
        for x,w,color in ((95,402,"#eef1f8"),(662,416,"#e7eaff")):
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x,39,w,104),18,18)
        path=QPainterPath(QPointF(497,87))
        path.cubicTo(600,87,542,100,657,100)
        p.setPen(QPen(QColor(ACCENT),2.2))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.drawPolyline([QPointF(648,92),QPointF(657,100),QPointF(648,108)])
        p.end()


def label(value, output):
    if output:
        return "变量  ·  "+value
    if isinstance(value,dict):
        if set(value)=={"var"}:
            return "变量  ·  "+value["var"]
        if set(value)=={"progress"}:
            return "进度  ·  "+value["progress"]
    return "常量  ·  "+show(value)


class CallPage(Draft):
    def __init__(self,shell,node):
        super().__init__(shell,node)
        self.catalog=self.scan()
        self.choices={}
        for row in [*self.catalog.embedded.values(),*self.catalog.entries]:
            if (row.name!=self.workflow and row.id not in self.choices and
                    len(self.catalog.by_id[row.id])<=1 and dependencies.direct(row.graph)):
                self.choices[row.id]=row
        self.pending={}
        self.key=""
        self.entry=None
        self.lines=[]
        self.frames=[]
        self.current={}
        self.action(self," 返回画布",shell.back,15,18,155,51,"left","plain",21)
        self.divider(self,191,29,1,30)
        self.area(label_icon(self,"workflow",INK,32),224,24,40,38)
        self.title(self,"调用工作流",279,14,408,57,27)
        self.action(self,"取消",self.cancel,1360,21,105,48,"","outline",21)
        self.apply_button=self.action(self,"应用到画布",lambda:guarded(self,self.apply),1486,20,164,49,"","primary",20)

        left=self.surface(11,94,399,767,True)
        self.title(left,"子工作流",25,15,261,48,26)
        self.search=self.area(line_edit(left,"搜索子工作流",search=True),25,82,355,47,19)
        self.search.textChanged.connect(self.filter)
        self.targets=self.area(QListWidget(left),19,154,364,526,21)
        self.targets.setIconSize(QSize(29,29))
        self.targets.setStyleSheet("QListWidget::item{padding:15px 25px;border:0;border-radius:11px;}"
                                    "QListWidget::item:selected{background:#e5e8ff;color:#141924;border-left:4px solid #455dff;}")
        self.targets.currentItemChanged.connect(self.choose)
        self.divider(left,27,690,348)
        self.status=self.title(left,"",38,701,341,47,18,False,GREEN)

        body=self.surface(424,94,1238,767,True)
        self.area(CallLink(body),31,39,1176,179)
        self.area(label_icon(body,"workflow",INK,34),159,98,45,41)
        self.area(label_icon(body,"workflow",ACCENT,34),719,98,45,41)
        self.parent_name=self.title(body,"",222,91,290,49,24)
        self.child_name=self.title(body,"",788,91,236,49,24)
        self.title(body,"父工作流",222,128,236,42,19,False,MUTED)
        self.title(body,"子工作流",788,128,236,42,19,False,MUTED)
        self.action(body,"",self.open_child,1044,102,49,48,"arrow-up-right","plain",tip="在编排页打开子工作流")
        self.title(body,"输入映射",32,242,300,59,27)
        self.title(body,"输出映射",32,501,300,53,27)
        self.divider(body,33,488,1176)
        self.divider(body,33,668,1176)
        for i,(top,h) in enumerate(((316,161),(570,92))):
            self.action(body," 添加",lambda n=i:self.add(n),1090,252+249*i,116,45,"plus")
            scroll,content=scroll_content(body)
            self.area(scroll,33,top,1176,h)
            layout=row_layout(content,16,0,True)
            layout.setAlignment(Qt.AlignTop)
            self.frames.append((scroll,layout))
            self.lines.append([])
        self.title(body,"超时",33,692,72,48,20,False)
        self.timeout=self.area(integer(body,30000,1,86400000," ms"),108,694,182,46,19)
        self.divider(body,332,700,1,34)
        self.title(body,"重试",374,692,71,48,20,False)
        self.retry=self.area(select(body,[("关闭",0)]+[(str(n)+" 次",n) for n in range(1,11)]),451,694,176,46,19)
        self.lock=self.area(Switch(body,"锁定当前保存版本"),667,701,52,30)
        self.title(body,"锁版本",732,692,105,48,18,False)
        self.action(body,"选项",self.options,835,695,120,44,"settings","plain",17)
        self.valid=self.title(body,"",960,686,248,59,18,False,GREEN)
        self.valid.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        self.loading=True
        for signal in (self.timeout.valueChanged,self.retry.currentIndexChanged,self.lock.toggled):
            signal.connect(self.modified)
        self.loading=False
        initial=self.original.get("workflow_id")
        if initial and initial not in self.choices:
            self.choices[initial]=None
        if initial in self.choices:
            self.choices={initial:self.choices[initial],**self.choices}
        for key,entry in self.choices.items():
            title=entry.name if entry else "目标不可用"
            item=QListWidgetItem(icon("workflow",INK,30),"   "+title,self.targets)
            item.setData(Qt.UserRole,key)
            item.setToolTip(title+"\n"+key)
        if self.choices:
            self.targets.setCurrentRow(list(self.choices).index(initial) if initial else 0)
        else:
            self.status.setText("没有可直接启动的子工作流")
            self.apply_button.setEnabled(False)
            self.entry=None

    def scan(self):
        result=project.Project(self.controls.root).scan()
        result.mount(self.host.scene.workflow_settings,self.controls.root/self.workflow)
        return result

    def resized(self):
        if not hasattr(self,"lines"):
            return
        self.targets.setIconSize(QSize(round(29*self.scale),round(29*self.scale)))
        ellipsis(self.parent_name,self.workflow)
        self.timeout.setSuffix(" ms" if self.scale>.76 else "")
        self.timeout.setToolTip("总超时（毫秒）")
        ellipsis(self.child_name,self.entry.name if self.entry else "请选择")
        for i,widgets in enumerate(self.lines):
            for row,left,right in widgets:
                row.setFixedHeight(round(55*self.sy))
                for w in (left,right):
                    w.setFont(font(max(12,20*self.scale)))
                    w.setFixedHeight(round(52*self.sy))

    def filter(self,value):
        for i in range(self.targets.count()):
            item=self.targets.item(i)
            item.setHidden(value.casefold() not in item.text().casefold())

    def choose(self,item,old):
        if not item:
            return
        if self.key:
            self.remember()
        key=item.data(Qt.UserRole)
        self.key=key
        self.entry=self.choices[key]
        self.loading=True
        base=deepcopy(self.pending.get(key) or (self.original if key==self.original.get("workflow_id") else {}))
        self.current=base
        self.signature={}
        if self.entry:
            try:
                self.signature=contracts.contract(self.entry.settings)
            except ValueError as exc:
                self.info(str(exc))
                self.entry=None
        self.fields=[contracts.schema(self.signature,k) for k in ("inputs","outputs")]
        for k in ("inputs","outputs"):
            self.current.setdefault(k,{})
        self.current.setdefault("results",self.signature.get("results",[]))
        self.current.setdefault("retry_delay_ms",250)
        self.timeout.setValue(base.get("timeout_ms",30000))
        self.retry.setCurrentIndex(base.get("retries",0))
        self.lock.setChecked(bool(base.get("revision")))
        self.stale=bool(self.entry and base.get("revision",self.entry.revision)!=self.entry.revision)
        self.child_name.setToolTip(self.entry.name if self.entry else "请选择")
        self.loading=False
        if old:
            self.dirty=True
        self.draw()
        self.validate()

    def remember(self):
        self.current.update(timeout_ms=self.timeout.value(),retries=self.retry.currentData())
        if self.lock.isChecked() and self.entry and not self.stale:
            self.current["revision"]=self.entry.revision
        elif not self.lock.isChecked():
            self.current.pop("revision",None)
        self.pending[self.key]=self.current

    def modified(self,*_):
        if not self.loading:
            self.change()
            self.remember()
            self.validate()

    def draw(self):
        for i,k in enumerate(("inputs","outputs")):
            scroll,layout=self.frames[i]
            while layout.count():
                obj=layout.takeAt(0).widget()
                if obj:
                    obj.hide()
                    obj.deleteLater()
            self.lines[i]=[]
            values=self.current[k]
            for name,val in values.items():
                row=QWidget()
                row.setObjectName("mappingLine")
                row.setStyleSheet("#mappingLine{background:white;}")
                cells=row_layout(row,17)
                field=self.fields[i].get(name,{"type":"value"})
                item=select(row,[(a+"    "+TYPE_LABELS[v["type"]],a) for a,v in self.fields[i].items()],name)
                item.setToolTip(field.get("description") or name)
                item.activated.connect(lambda idx,j=i,n=name,w=item:self.change_name(j,n,w.currentData()))
                mapping=btn(row,label(val,i),lambda j=i,n=name:self.edit_value(j,n),tip="选择变量、常量或进度，或移除此行")
                mapping.setStyleSheet("QPushButton{text-align:left;padding-left:19px;background:#f8f9fc;}"
                                      "QPushButton:hover{background:#eef1ff;}")
                mapping.setToolTip(label(val,i))
                left,right=(item,mapping) if i else (mapping,item)
                cells.addWidget(left,46)
                cells.addWidget(label_icon(row,"forward",INK,28),5)
                cells.addWidget(right,49)
                layout.addWidget(row)
                self.lines[i].append((row,left,right))
            if not values:
                empty=text(None,"没有映射" if self.fields[i] else "子工作流未声明此类参数",17,False,MUTED)
                layout.addWidget(empty)
        self.resized()

    def change_name(self,i,old,new):
        k=("inputs","outputs")[i]
        mapping=self.current[k]
        if old!=new:
            if new in mapping:
                self.info("目标字段已映射")
            else:
                mapping[new]=mapping.pop(old)
                self.modified()
        self.draw()

    def add(self,i):
        if not self.entry:
            return
        k=("inputs","outputs")[i]
        keys=[name for name in self.fields[i] if name not in self.current[k]]
        if not keys:
            return self.info("没有尚未映射的字段，请先检查子流程的输入输出声明")
        name,ok=QInputDialog.getItem(self,"添加映射","子工作流字段",keys,0,False)
        if ok:
            self.prompt(i,name)

    def prompt(self,i,name):
        k=("inputs","outputs")[i]
        mapping=self.current[k]
        kind=self.fields[i].get(name,{}).get("type","string")
        hint="返回值写入的变量名" if i else f"{name} · {TYPE_LABELS[kind]}　输入常量、$变量 或 @进度计数"
        value,ok=QInputDialog.getText(self,"变量映射",hint,
                       text=(mapping.get(name,name) if i else show(mapping[name]) if name in mapping else ""))
        if ok:
            try:
                mapping[name]=value.strip() if i else parse(value,kind)
            except ValueError as exc:
                return self.info(str(exc))
            self.modified()
            self.draw()

    def edit_value(self,i,name):
        menu=QMenu(self)
        group=self.current[("inputs","outputs")[i]]
        menu.addAction("编辑映射",lambda:self.prompt(i,name))
        if i==0:
            for key,t in self.symbols().items():
                if contracts.compatible(t,self.fields[i].get(name,{}).get("type")):
                    def choose(checked=False,v=key):
                        group[name]={"var":v}
                        self.modified()
                        self.draw()
                    menu.addAction("变量　"+key,choose)
        def remove():
            group.pop(name,None)
            self.modified()
            self.draw()
        menu.addAction("移除此行",remove)
        sender=next((right if i else left for row,left,right in self.lines[i]
                     if (left if i else right).currentData()==name),self)
        menu.exec(sender.mapToGlobal(sender.rect().bottomLeft()))

    def options(self):
        if not self.entry:
            return
        dialog=QDialog(self)
        dialog.setWindowTitle("调用选项")
        form=QFormLayout(dialog)
        delay=integer(dialog,self.current["retry_delay_ms"],0,60000," ms")
        results=line_edit(dialog,"多个结果用逗号分隔","，".join(self.current.get("results",[])))
        form.addRow("重试间隔",delay)
        form.addRow("业务结果端口",results)
        form.addRow("可选结果",text(dialog,"、".join(self.signature.get("results",[])) or "无"))
        form.addRow("当前版本",text(dialog,self.entry.revision[:16]))
        form.addRow("锁定版本",text(dialog,self.current.get("revision","未锁定")[:16]))
        ok=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        ok.accepted.connect(dialog.accept)
        ok.rejected.connect(dialog.reject)
        form.addRow(ok)
        if dialog.exec():
            self.current.update(retry_delay_ms=delay.value(),results=[x.strip() for x in
                                results.text().replace("，",",").split(",") if x.strip()])
            self.stale=False
            self.modified()

    def symbols(self):
        current=contracts.contract(self.host.scene.workflow_settings)
        values={k:v["type"] for k,v in contracts.schema(current,"inputs").items()}
        for other in self.host.scene.nodes.values():
            if other is self.node or other.spec.name!="调用":
                continue
            entry=self.choices.get(other.params.get("workflow_id"))
            if entry:
                fields=contracts.schema(contracts.contract(entry.settings),"outputs")
                for k,alias in other.params.get("outputs",{}).items():
                    if k in fields:
                        values[alias]=fields[k]["type"]
        return values

    def params(self,fresh=False):
        if not self.entry:
            raise ValueError("未找到有效的子工作流")
        if self.stale and self.lock.isChecked():
            raise ValueError("锁定的版本已变化，请在选项中核对版本后确认")
        self.remember()
        p={key:v for key,v in self.original.items() if key in contracts.COMMON}
        p.update(self.current,workflow_id=self.key)
        contracts.call_options(p)
        symbols=self.symbols()
        contracts.resolve(p["inputs"],self.fields[0],"输入映射",symbols=symbols)
        for k,alias in p["outputs"].items():
            if k not in self.fields[1]:
                raise ValueError(f"子流程没有输出字段 {k}")
            if alias in symbols and symbols[alias]!=self.fields[1][k]["type"]:
                raise ValueError(f"变量 {alias} 的类型不一致")
        if set(p["results"])-set(self.signature.get("results",[])):
            raise ValueError("业务结果必须在子工作流中声明")
        if outgoing(self.node)-set(contracts.result_ports(p)):
            raise ValueError("要移除的业务结果仍有连线，请先处理连线")
        catalog=self.scan() if fresh else self.catalog
        actual=catalog.resolve(self.key)
        if actual.revision!=self.entry.revision:
            raise ValueError("子工作流在编辑期间有变化，请重新打开并核对版本")
        own=project.workflow_id(self.workflow,self.host.scene.serialize())
        if own==self.key:
            raise ValueError("当前工作流不能调用自身")
        writes=dependencies.write_effect(actual.graph)
        for _,child in dependencies.walk(actual.graph,self.controls.root,project=catalog,
                                        seen=(own,self.key),directory=actual.directory):
            writes|=dependencies.write_effect(child.graph)
        if writes and p["retries"]:
            raise ValueError("子工作流包含外部动作，不能自动重试")
        return p

    def validate(self):
        if self.loading:
            return
        try:
            self.params()
            reason=""
        except (ValueError,OSError,KeyError,TypeError) as exc:
            reason=str(exc)
        self.valid.setText("映射有效" if not reason else "请检查映射")
        self.valid.setToolTip(reason)
        ellipsis(self.status,reason or ("草稿已修改" if self.dirty else "已载入"))
        recolor(self.status,AMBER if reason else GREEN)
        recolor(self.valid,RED if reason else GREEN)

    def open_child(self):
        if not self.entry or self.key in self.catalog.embedded:
            return self.info("只有本地工作流库中的工作流可以单独打开")
        name=self.entry.name
        if self.shell.switch(0):
            self.host.edit_script(name)

    def apply(self):
        self.commit(self.params(True))
        self.shell.back()
