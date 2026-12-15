"""Edit synchronous calls, explicit returns and task progress on the native canvas."""
from copy import deepcopy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QFormLayout,QHBoxLayout,QLabel,QLineEdit,
    QMessageBox,QPushButton,QSpinBox,QTabWidget,QVBoxLayout,QWidget)

from mainapp.script_engine import contracts,dependencies,project
from .interface_editor import Values,button,footer
from .scene_editor import library_folder


def spin(ranges):
    control = QSpinBox()
    control.setRange(*ranges[:2])
    control.setValue(ranges[2])
    return control


def hint(text,layout):
    note = QLabel(text)
    note.setWordWrap(True)
    note.setTextFormat(Qt.PlainText)
    layout.addWidget(note)
    return note


class Editor(QDialog):
    def __init__(self,parent,node,title):
        super().__init__(parent if isinstance(parent,QWidget) else None)
        self.setWindowTitle(title)
        self._node_item = node
        self.setMinimumWidth(500)
        self.main = QVBoxLayout(self)
        self.main.setContentsMargins(18,16,18,16)
        self.main.setSpacing(10)
        self.form = QFormLayout()
        self.main.addLayout(self.form)
        self.form.setVerticalSpacing(9)

    def apply(self,params,keys):
        node = self._node_item
        if node.spec.name=="调用":
            ports = contracts.result_ports(params)
            for key,out in getattr(node,"outputs",()):
                if key not in ports and out.edges:
                    raise ValueError(f"结果 {key} 仍有 {len(out.edges)} 条连线，请先断开。")
        for key in keys:
            node.params.pop(key,None)
        node.params.update(params)
        if hasattr(node,"build_ports") and node.spec.name=="调用":
            node.build_ports()
        node.update()
        scene = node.scene()
        if getattr(scene,"_dirty_callback",None):
            scene._dirty_callback()

    def accept(self):
        try:
            self._save_to_node()
        except (TypeError,ValueError,KeyError,OSError) as exc:
            QMessageBox.warning(self,"无法保存",str(exc))
            return
        super().accept()


class CallDialog(Editor):
    def __init__(self,parent=None,node_item=None):
        super().__init__(parent,node_item,"调用工作流")
        self.resize(650,510)
        self.target = QComboBox()
        self.target.setMinimumWidth(290)
        self.choices = {}
        row = QHBoxLayout()
        row.addWidget(self.target,1)
        button("刷新工作流库",self.reload,row)
        self.form.addRow("调用目标",row)
        self.pin = QCheckBox("锁定当前保存版本，版本变化时停止并提示")
        self.form.addRow("版本",self.pin)
        self.version = QLabel()
        self.version.setWordWrap(True)
        self.version.setTextFormat(Qt.PlainText)
        self.form.addRow("",self.version)
        self.limits = {}
        row = QHBoxLayout()
        for key,label in (("timeout_ms","总超时"),("retries","重试次数"),("retry_delay_ms","重试间隔")):
            ctrl = self.limits[key] = spin(contracts.CALL_RANGES[key])
            if key!="retries":
                ctrl.setSuffix(" ms")
            row.addWidget(QLabel(label))
            row.addWidget(ctrl,1)
        self.main.addLayout(row)
        tabs = QTabWidget()
        self.inputs,self.outputs = Values(),Values("写回当前图的变量名")
        tabs.addTab(self.inputs,"传入值")
        tabs.addTab(self.outputs,"接收返回值")
        self.main.addWidget(tabs,1)
        self.results = QLineEdit()
        self.results.setPlaceholderText("逗号分隔。未列出的正常结果走出口")
        self.main.addWidget(QLabel("单独生成端口的业务结果"))
        self.main.addWidget(self.results)
        hint("用 $变量 传入上游值，@计数器 读取已确认进度。超时与失败会清空本次接收变量。含外部动作的子流程禁止自动重试。",self.main)
        footer(self,self.main)
        self.target.currentIndexChanged.connect(self.select)
        self.set_node_item(node_item)

    def set_node_item(self,node):
        self._node_item = node
        self.initial = deepcopy(node.params) if node else {}
        for k,c in self.limits.items():
            c.setValue(self.initial.get(k,contracts.CALL_RANGES[k][2]))
        self.reload()

    def reload(self):
        node = self._node_item
        graph = node.scene() if node else None
        p = self.initial
        current = self.target.currentData() or p.get("workflow_id","")
        self.target.blockSignals(True)
        self.target.clear()
        self.choices.clear()
        self.target.addItem("请选择已保存且直接启动的工作流","")
        if graph is not None:
            root = library_folder(node)
            catalog = project.Project(root).scan()
            catalog.mount(getattr(graph,"workflow_settings",{}),root/node.workflow_name)
            for item in [*catalog.embedded.values(),*catalog.entries]:
                if (item.name==node.workflow_name or item.id in self.choices or
                        len(catalog.by_id[item.id])>1 or not dependencies.direct(item.graph)):
                    continue
                self.choices[item.id] = item
                self.target.addItem(("包内 · " if item.id in catalog.embedded else "")+item.name,item.id)
        if current and current not in self.choices:
            self.target.addItem("未找到 · "+current,current)
        self.target.setCurrentIndex(max(0,self.target.findData(current)))
        self.target.blockSignals(False)
        self.select()

    def select(self):
        key = self.target.currentData()
        entry = self.choices.get(key)
        initial = self.initial if key==self.initial.get("workflow_id") else {}
        self.pin.setChecked(bool(initial.get("revision")))
        self.pin.setEnabled(bool(entry))
        self.inputs.load({})
        self.outputs.load({},aliases=True)
        self.results.clear()
        if not entry:
            self.version.setText("请先在工作流库保存被调用的图。只支持直接启动入口。")
            return
        try:
            signature = contracts.contract(entry.settings)
        except ValueError as exc:
            self.version.setText(str(exc))
            return
        stale = initial.get("revision",entry.revision)!=entry.revision
        self.version.setText(f"{entry.id}　版本 {entry.revision[:12]}" + ("　版本已更新，请确认。" if stale else ""))
        self.inputs.load(contracts.schema(signature,"inputs"),initial.get("inputs"))
        self.outputs.load(contracts.schema(signature,"outputs"),initial.get("outputs"),True)
        self.results.setText("，".join(initial.get("results",signature.get("results",[]))))

    def _save_to_node(self):
        key = self.target.currentData()
        entry = self.choices.get(key)
        if self._node_item.scene() is not None and not entry:
            raise ValueError("目标不存在或不支持调用，请重新选择。")
        params = {}
        params.update(workflow_id=key,inputs=self.inputs.collect(),outputs=self.outputs.collect(),
                      results=[v.strip() for v in self.results.text().replace("，",",").split(",") if v.strip()],
                      timeout_ms=self.limits["timeout_ms"].value(),retries=self.limits["retries"].value(),
                      retry_delay_ms=self.limits["retry_delay_ms"].value())
        if entry:
            if self.pin.isChecked():
                params["revision"] = entry.revision
            signature = contracts.contract(entry.settings)
            if set(params["results"])-set(signature.get("results",[])):
                raise ValueError("结果名称必须出现在调用目标的返回约定中。")
            for name,field in contracts.schema(signature,"inputs").items():
                if name not in params["inputs"] and field.get("required",True) and "default" not in field:
                    raise ValueError(f"缺少必填输入 {name}")
        contracts.call_options(params)
        self.apply(params,{"revision"})


class ReturnDialog(Editor):
    def __init__(self,parent=None,node_item=None):
        super().__init__(parent,node_item,"返回工作流结果")
        self.resize(570,340)
        self.result = QComboBox()
        self.form.addRow("业务结果",self.result)
        self.values = Values("返回值或变量")
        self.main.addWidget(self.values)
        hint("请先在启停卡声明返回字段与业务结果。用 $名称 读取局部变量，@名称 读取任务计数。无返回字段时可直接结束。",self.main)
        footer(self,self.main)
        self.set_node_item(node_item)

    def set_node_item(self,node):
        self._node_item = node
        p = node.params if node else {}
        settings = getattr(node.scene() if node else None,"workflow_settings",{})
        self.signature = contracts.contract(settings)
        self.result.clear()
        for name in self.signature.get("results",[]) or [""]:
            self.result.addItem(name or "正常结束",name)
        self.result.setCurrentIndex(max(0,self.result.findData(p.get("result",""))))
        self.values.load(contracts.schema(self.signature,"outputs"),p.get("values",{}))

    def _save_to_node(self):
        params = {}
        params.update(result=self.result.currentData(),values=self.values.collect())
        contracts.validate_return(params)
        for name,field in self.values.fields.items():
            if name not in params["values"] and field.get("required",True) and "default" not in field:
                raise ValueError(f"缺少必填返回值 {name}")
        self.apply(params,set())


class ProgressDialog(Editor):
    def __init__(self,parent=None,node_item=None):
        super().__init__(parent,node_item,"记录任务进度")
        self.key = QLineEdit()
        self.op = QComboBox()
        for text,mode in (("增加计数","increment"),("设定计数","set"),("仅通过检查点","checkpoint")):
            self.op.addItem(text,mode)
        self.amount = spin((0,2147483647,1))
        self.op.currentIndexChanged.connect(lambda *_:self.amount.setEnabled(self.op.currentData()!="checkpoint"))
        self.scene_id = QLineEdit()
        self.scene_id.setPlaceholderText("可选，填写最近已确认的场景编号")
        self.checkpoint = QLineEdit()
        self.checkpoint.setPlaceholderText("如 邮件入口")
        for name,control in (("计数器名称",self.key),("记录方式",self.op),("值",self.amount),
                             ("要求场景",self.scene_id),("检查点编号",self.checkpoint)):
            self.form.addRow(name,control)
        hint("请把进度卡接在确认成功的分支上。要求场景不符时走未验证出口，计数保持不变。检查点使用本次运行的局部变量。",self.main)
        footer(self,self.main)
        self.set_node_item(node_item)

    def set_node_item(self,node):
        self._node_item = node
        p = node.params if node else {}
        self.key.setText(p.get("key","完成次数"))
        self.op.setCurrentIndex(max(0,self.op.findData(p.get("operation","increment"))))
        self.amount.setValue(p.get("amount",1))
        self.scene_id.setText(p.get("require_scene",""))
        self.checkpoint.setText(p.get("checkpoint_id",""))

    def _save_to_node(self):
        params = {}
        params.update(key=self.key.text().strip(),operation=self.op.currentData(),amount=self.amount.value())
        if self.scene_id.text().strip():
            params["require_scene"] = self.scene_id.text().strip()
        if self.checkpoint.text().strip():
            params["checkpoint_id"] = self.checkpoint.text().strip()
        contracts.progress_options(params)
        self.apply(params,{"require_scene","checkpoint_id"})


def show_editor(view,node):
    cls = {"调用":CallDialog,"返回":ReturnDialog,"进度":ProgressDialog}[node.spec.name]
    if cls(view,node).exec():
        from .dialog_behavior import _trigger_global_save
        _trigger_global_save(view)
