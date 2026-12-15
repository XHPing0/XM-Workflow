"""Typed workflow interfaces, in-memory arguments and explicit output mappings."""
from __future__ import annotations

from copy import deepcopy
import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView,QCheckBox,QComboBox,QDialog,QFormLayout,
    QHBoxLayout,QHeaderView,QLabel,QLineEdit,QMessageBox,QPushButton,QSpinBox,QTableWidget,
    QTableWidgetItem,QTabWidget,QVBoxLayout,QWidget)

from mainapp.script_engine import contracts,project


TYPE_LABELS = {"string":"文本","integer":"整数","float":"浮点数","boolean":"布尔值",
               "point":"点","rect":"矩形","value":"可序列化值","reference":"敏感引用"}


def parse(text,kind,*,expression=True):
    value = text.strip()
    if expression and value[:1] in ("$","@"):
        return {"var" if value.startswith("$") else "progress":value[1:]}
    if kind in ("string","reference") and not value.startswith('"'):
        return text
    if kind in ("point","rect") and not value.startswith("["):
        value = "["+value.replace("，",",")+"]"
    if kind=="boolean":
        value = {"是":"true","否":"false"}.get(value,value.lower())
    try:
        return json.loads(value)
    except ValueError as exc:
        raise ValueError(f"请按{TYPE_LABELS[kind]}格式填写") from exc


def show(value):
    if isinstance(value,dict):
        if set(value)=={"var"}:
            return "$"+value["var"]
        if set(value)=={"progress"}:
            return "@"+value["progress"]
    if isinstance(value,str) and not value.startswith(("$","@","\"")) and value:
        return value
    return json.dumps(value,ensure_ascii=False)


def button(text,fn,row):
    b = QPushButton(text)
    b.setAutoDefault(False)
    b.clicked.connect(lambda _:fn())
    row.addWidget(b)
    return b


def footer(widget,layout,ok="确定"):
    row = QHBoxLayout()
    row.addStretch()
    button(ok,widget.accept,row).setDefault(True)
    button("取消",widget.reject,row)
    layout.addLayout(row)


def fixed(text):
    item = QTableWidgetItem(text)
    item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable)
    return item


class FieldTable(QWidget):
    def __init__(self,rows):
        super().__init__()
        layout = QVBoxLayout(self)
        table = self.table = QTableWidget(0,5)
        table.setHorizontalHeaderLabels(["字段名","类型","必填","默认值","说明"])
        table.verticalHeader().setDefaultSectionSize(34)
        table.horizontalHeader().setSectionResizeMode(4,QHeaderView.Stretch)
        for i,w in enumerate((128,120,53,142)):
            table.setColumnWidth(i,w)
        layout.addWidget(table)
        row = QHBoxLayout()
        layout.addLayout(row)
        button("添加字段",lambda:self.insert({}),row)
        button("移除所选",lambda:table.removeRow(table.currentRow()),row)
        row.addStretch()
        for value in rows:
            self.insert(value)

    def insert(self,value):
        table = self.table
        i = table.rowCount()
        table.insertRow(i)
        table.setItem(i,0,QTableWidgetItem(value.get("name","")))
        kinds = QComboBox()
        for key,label in TYPE_LABELS.items():
            kinds.addItem(label,key)
        kinds.setCurrentIndex(max(0,kinds.findData(value.get("type","string"))))
        table.setCellWidget(i,1,kinds)
        required = QCheckBox()
        required.setChecked(value.get("required",True))
        table.setCellWidget(i,2,required)
        table.setItem(i,3,QTableWidgetItem(show(value["default"]) if "default" in value else ""))
        table.setItem(i,4,QTableWidgetItem(value.get("description","")))
        table.setCurrentCell(i,0)

    def rows(self):
        result = []
        table = self.table
        for i in range(table.rowCount()):
            kind = table.cellWidget(i,1).currentData()
            item = dict(name=table.item(i,0).text().strip(),type=kind,required=table.cellWidget(i,2).isChecked(),
                        description=table.item(i,4).text().strip())
            if kind=="reference":
                item["sensitive"] = True
            default = table.item(i,3).text()
            if default.strip():
                item["default"] = parse(default,kind,expression=False)
            result.append(item)
        return result


class InterfaceDialog(QDialog):
    def __init__(self,parent,settings):
        super().__init__(parent)
        self.value = deepcopy(settings)
        data = settings.get("contract",{})
        self.resize(760,440)
        self.setWindowTitle("入口参数与返回约定")
        top = QVBoxLayout(self)
        top.setContentsMargins(18,16,18,16)
        tabs = QTabWidget()
        self.inputs,self.outputs = FieldTable(data.get("inputs",[])),FieldTable(data.get("outputs",[]))
        tabs.addTab(self.inputs,"入口输入")
        tabs.addTab(self.outputs,"返回字段")
        top.addWidget(tabs,1)
        form = QFormLayout()
        top.addLayout(form)
        self.results = QLineEdit("，".join(data.get("results",[])))
        self.results.setPlaceholderText("如 完成，今日已领，背包已满　可留空")
        form.addRow("业务结果",self.results)
        self.timeout = QSpinBox()
        self.timeout.setRange(0,86400000)
        self.timeout.setSuffix(" ms")
        self.timeout.setSpecialValueText("沿用调用方时限")
        self.timeout.setValue(settings.get("timeout_ms",0))
        form.addRow("硬时限",self.timeout)
        note = QLabel("输入支持文本、数值、点和矩形等。坐标用逗号分隔，敏感引用用 ref:名称。声明返回字段或业务结果后，请在结束位置连接返回卡。")
        note.setWordWrap(True)
        top.addWidget(note)
        footer(self,top)

    def accept(self):
        try:
            values = dict(inputs=self.inputs.rows(),outputs=self.outputs.rows(),
                          results=[v.strip() for v in self.results.text().replace("，",",").split(",") if v.strip()])
            self.value.update(contract=values,timeout_ms=self.timeout.value())
            contracts.contract(self.value)
        except (ValueError,TypeError) as exc:
            QMessageBox.warning(self,"参数无效",str(exc))
            return
        super().accept()


class Values(QTableWidget):
    def __init__(self,heading="输入值或变量"):
        super().__init__(0,3)
        self.setHorizontalHeaderLabels(["字段","类型",heading])
        self.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(32)
        self.setColumnWidth(0,155)
        self.setColumnWidth(1,105)
        self.fields = {}

    def load(self,fields,mapping=None,aliases=False):
        self.fields = fields
        self.aliases = aliases
        self.setRowCount(0)
        for i,(key,entry) in enumerate(fields.items()):
            self.insertRow(i)
            label = fixed(key+(" *" if entry.get("required",True) and "default" not in entry and not aliases else ""))
            self.setItem(i,0,label)
            self.setItem(i,1,fixed(TYPE_LABELS[entry["type"]]))
            value = QLineEdit()
            if mapping and key in mapping:
                value.setText(str(mapping[key]) if aliases else show(mapping[key]))
            value.setToolTip(entry.get("description",""))
            value.setPlaceholderText("留空丢弃" if aliases else
                                     "默认 "+show(entry["default"]) if "default" in entry else entry.get("description",""))
            self.setCellWidget(i,2,value)

    def collect(self,*,expression=True):
        values = {}
        for i,(key,field) in enumerate(self.fields.items()):
            text = self.cellWidget(i,2).text()
            if text.strip():
                values[key] = text.strip() if self.aliases else parse(text,field["type"],expression=expression)
        return values


def ask_inputs(parent,plan):
    fields = contracts.schema(contracts.contract(plan.settings),"inputs")
    if not fields or plan.nodes[plan.start_node_id].params.get("启停控制")!="直接启动":
        return {}
    dialog = QDialog(parent)
    dialog.setWindowTitle(f"本次运行 · {plan.script_name}")
    dialog.resize(540,310)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel("本次输入仅在运行时使用。带 * 的字段必须填写，空白项沿用默认值。"))
    table = Values("本次值")
    table.load(fields)
    layout.addWidget(table)
    footer(dialog,layout,"运行")
    while dialog.exec():
        try:
            return contracts.resolve(table.collect(expression=False),fields,"inputs")
        except ValueError as exc:
            QMessageBox.warning(parent,"参数无效",str(exc))
    return None


def edit_contract(parent,node):
    scene = node.scene() if node else None
    if scene is None:
        return
    dialog = InterfaceDialog(parent,getattr(scene,"workflow_settings",{}))
    if dialog.exec():
        settings = dialog.value
        settings.setdefault("workflow_id",project.workflow_id(node.workflow_name or "",scene.serialize()))
        scene.workflow_settings = settings
        if getattr(scene,"_dirty_callback",None):
            scene._dirty_callback()
        from .dialog_behavior import mark_dirty
        mark_dirty(parent)


def edit_bindings(window):
    scene = window.scene
    choices = [n for n in scene.nodes.values() if n.spec.name in contracts.BINDABLE]
    if not choices:
        raise ValueError("请先放置延迟、鼠标、键盘、图片、OCR 或颜色卡。")
    choices.sort(key=lambda n:(not n.isSelected(),n.node_id))
    dialog = QDialog(window)
    dialog.setWindowTitle("将局部变量传入卡片")
    dialog.resize(530,300)
    top = QVBoxLayout(dialog)
    picker = QComboBox()
    top.addWidget(picker)
    for n in choices:
        picker.addItem(f"{n.node_id}  {n.spec.name}  {getattr(n,'_annotation','')[:40]}")
    table = Values("变量名，留空沿用卡片值")
    top.addWidget(table)
    def refresh():
        target = choices[picker.currentIndex()]
        fields = {k:dict(type=t) for k,t in contracts.BINDABLE[target.spec.name].items()}
        table.load(fields,target.params.get("bindings",{}),True)
    picker.currentIndexChanged.connect(refresh)
    refresh()
    note = QLabel("填写入口参数名或调用卡的返回变量名。请在原卡设置相应的执行方式，运行时按字段类型取值。")
    note.setWordWrap(True)
    top.addWidget(note)
    footer(dialog,top)
    if dialog.exec():
        target = choices[picker.currentIndex()]
        bindings = table.collect()
        if bindings:
            for name in bindings.values():
                contracts.identifier(name,"变量名")
            target.params["bindings"] = bindings
        else:
            target.params.pop("bindings",None)
        target.update()
        if getattr(scene,"_dirty_callback",None):
            scene._dirty_callback()
