"""Undoable workflow configuration shared by the trigger and watchdog workspaces."""
from copy import deepcopy
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtGui import QUndoCommand
from PySide6.QtWidgets import QWidget, QDialog, QFormLayout, QDialogButtonBox, QMessageBox, QVBoxLayout, QLabel
from mainapp.zujian.canvas_undo import history,refresh
from mainapp.script_engine import scenes, project
from mainapp.script_engine.compiler import compile_workflow
from mainapp.script_engine.errors import GraphCompileError
from .fusion_kit import Board, Table, Switch, select, row_layout, line_edit, font
from .trigger_panel import handler_choices, HandlerWidget


class Change(QUndoCommand):
    card_ids=frozenset()
    def __init__(self,scene,after,title):
        super().__init__(title)
        self.scene=scene
        self.before,self.after=deepcopy(scene.workflow_settings),deepcopy(after)

    def prepare(self):
        if self.scene.engine_locked or self.scene.workflow_settings!=self.after:
            raise ValueError("当前配置已经更改，请重新核对工作流。")

    def can_redo(self):
        return not self.scene.engine_locked and self.scene.workflow_settings==self.before

    def put(self,value):
        self.scene.workflow_settings=deepcopy(value)
        refresh(self.scene)

    def undo(self):
        self.put(self.before)

    def redo(self):
        self.put(self.after)


class Rules(Table):
    def __init__(self,parent,page,headers,widths,line=84,drag=False):
        super().__init__(parent,headers,widths,line=line,px=21)
        self.page=page
        self.drag=drag
        self.anchor=-1
        self.setStyleSheet("QTableWidget::item:first:selected{border-left:4px solid #5262ff;}"
                           "QTableWidget::item:selected{background:#e9ebff;}"
                           "QTableWidget::item{padding:2px 6px;}")
        self.currentCellChanged.connect(lambda *_:page.show_row())
        self.cellDoubleClicked.connect(lambda *_:page.advanced())

    def mousePressEvent(self,e):
        cell=self.indexAt(e.position().toPoint())
        self.anchor=cell.row() if self.drag and cell.column()==0 and e.button()==Qt.LeftButton else -1
        super().mousePressEvent(e)

    def mouseReleaseEvent(self,e):
        old,self.anchor=self.anchor,-1
        new=self.indexAt(e.position().toPoint()).row()
        super().mouseReleaseEvent(e)
        if old>=0 and new>=0 and new!=old:
            self.page.move(old,new)


def set_option(box,value):
    idx=box.findData(value)
    if idx<0:
        box.addItem("未找到 · "+str(value),value)
        idx=box.count()-1
    box.setCurrentIndex(idx)


def choice(parent,mapping):
    return select(parent,[(v,k) for k,v in mapping.items()])


def dialog_buttons(dlg,layout):
    box=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel,dlg)
    box.button(QDialogButtonBox.Ok).setText("确定")
    box.button(QDialogButtonBox.Cancel).setText("取消")
    box.accepted.connect(dlg.accept)
    box.rejected.connect(dlg.reject)
    layout.addWidget(box)


class PolicyPage(Board):
    def __init__(self,shell,title,glyph):
        super().__init__(shell)
        self.name=self.controls.canvas.name
        self.scene=self.host.scene
        if not self.name or self.scene is None:
            raise ValueError("请先打开需要配置的工作流")
        self.graph=deepcopy(self.scene.serialize())
        self.settings=deepcopy(self.graph.get("settings",{}))
        self.settings.setdefault("workflow_id",project.workflow_id(self.name,self.graph))
        self.defs=scenes.definitions(self.settings)
        self.scene_names={k:v["name"] for k,v in self.defs.items()}
        self.scene_options={"":"选择本图场景",**self.scene_names}
        self.checkpoints=[n["params"]["checkpoint_id"] for n in self.graph["nodes"]
                          if n.get("type")=="进度" and n.get("params",{}).get("checkpoint_id")]
        self.items=handler_choices(self.controls.root,self.name,self.settings)
        self.handlers={"":"选择处理流程",**{k:v.name for k,v in self.items.items()}}
        self.loading=True
        self.dirty=False
        self.toggles=[]
        self.caption=title
        self.breadcrumb(title,glyph,"返回画布" if shell.tab()==0 else "运行中心")
        self.action(self,"取消",self.cancel,1336,22,128,46,px=21)
        self.apply_button=self.action(self,"应用到画布",self.apply,1486,21,165,48,kind="primary",px=21)

    def resized(self):
        for b in self.toggles:
            b.setFixedSize(round(58*self.scale),round(31*self.scale))
        if hasattr(self,"table"):
            for i in range(self.table.rowCount()):
                self.table.item(i,1 if self.table.drag else 0).setFont(font(max(12,21*self.scale),True))

    def add_toggle(self,i,enabled,label):
        content=QWidget()
        content.setStyleSheet("background:transparent;")
        b=Switch(content,"启用 "+label,enabled)
        row_layout(content,0,0).addWidget(b,0,Qt.AlignCenter)
        self.table.setCellWidget(i,self.table.columnCount()-1,content)
        b.toggled.connect(lambda on:self.toggle(i,on))
        self.toggles.append(b)

    def toggle(self,i,on):
        self.rows[i]["enabled"]=on
        self.dirty=True

    def current(self):
        i=self.table.currentRow()
        return self.rows[i] if 0<=i<len(self.rows) else None

    def fill(self,index=0):
        self.toggles=[]
        with QSignalBlocker(self.table):
            self.table.setRowCount(0)
            for i,row in enumerate(self.rows):
                self.entry(i,row)
            if self.rows:
                self.table.setCurrentCell(min(max(0,index),len(self.rows)-1),0)
        self.resized()
        self.show_row()

    def move(self,old,new):
        if 0<=old<len(self.rows) and 0<=new<len(self.rows):
            self.rows.insert(new,self.rows.pop(old))
            self.dirty=True
            self.fill(new)

    def remove(self):
        i=self.table.currentRow()
        if 0<=i<len(self.rows):
            self.rows.pop(i)
            self.dirty=True
            self.fill(i)

    def monitor(self):
        data=self.settings.get("monitor_target",{})
        dlg=QDialog(self)
        dlg.setWindowTitle("监视窗口")
        dlg.resize(490,265)
        layout=QVBoxLayout(dlg)
        form=QFormLayout()
        layout.addLayout(form)
        mode=select(dlg,[("后台采集","后台模式"),("前台采集","前台模式")],data.get("capture_mode","后台模式"))
        form.addRow("采集方式",mode)
        inputs={}
        for key,label in (("title","窗口标题"),("class_name","窗口类名"),("process_name","进程名")):
            box=inputs[key]=line_edit(dlg,"可选，精确匹配",data.get(key,""))
            box.setMaxLength(512)
            form.addRow(label,box)
        layout.addWidget(QLabel("启动时重新确认目标窗口。",dlg))
        dialog_buttons(dlg,layout)
        if dlg.exec():
            target={k:c.text().strip() for k,c in inputs.items() if c.text().strip()}
            target["capture_mode"]=mode.currentData()
            self.settings["monitor_target"]=target
            self.dirty=True

    def edit_handler(self,source):
        dlg=QDialog(self)
        dlg.setWindowTitle("处理流程与输入")
        dlg.resize(560,400)
        box=QVBoxLayout(dlg)
        form=HandlerWidget(self.items,source)
        box.addWidget(form)
        dialog_buttons(dlg,box)
        if dlg.exec():
            return form.read()

    def leave(self):
        if not self.dirty:
            return True
        return QMessageBox.question(self,"尚未应用","放弃本页尚未应用的配置？",
            QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes

    def cancel(self):
        self.dirty=False
        self.shell.back()

    def commit(self):
        self.controls.canvas.require_idle()
        if (self.host.scene is not self.scene or self.controls.canvas.name!=self.name
                or self.scene.serialize()!=self.graph or self.scene.engine_locked):
            raise ValueError("画布已有变化，请重新核对配置。")
        settings=self.read()
        compile_workflow({**self.graph,"settings":settings},self.name,str(self.controls.root/self.name))
        if self.scene.workflow_settings!=settings:
            history(self.scene).stack().push(Change(self.scene,settings,self.caption))
        self.dirty=False

    def apply(self):
        try:
            self.commit()
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,GraphCompileError) as exc:
            QMessageBox.warning(self,"无法应用",str(exc)[:1200])
            return
        self.shell.back()
        self.info(self.caption+"已应用，保存工作流后生效")
