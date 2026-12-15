"""Edit native trigger settings. Window identity is bound anew at run time."""
from __future__ import annotations

from copy import deepcopy
from uuid import uuid4
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView,QCheckBox,QComboBox,QDialog,QFormLayout,QHBoxLayout,
    QHeaderView,QLabel,QLineEdit,QMessageBox,QTabWidget,QTableWidget,QVBoxLayout,QWidget)

from mainapp.script_engine import contracts,dependencies,project,scenes,trigger_rules
from mainapp.script_engine.compiler import compile_workflow
from mainapp.script_engine.errors import GraphCompileError
from mainapp.zujian.calls import spin,hint
from mainapp.zujian.interface_editor import Values,button,fixed,footer

MODES = {"observe":"仅观察","handle":"暂停并处理","pause":"等待人工接管","stop":"停止工作流"}
REPEAT = {"once":"本次仅一次","edge":"消失后再次出现","continuous":"持续命中可重复"}
RESUMES = {"manual":"等待人工确认","same_scene":"确认回到原场景","checkpoint":"从检查点之后继续"}


def choices(options,prior=None):
    widget = QComboBox()
    widget.setMinimumContentsLength(16)
    widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    for k,label in options.items():
        widget.addItem(label,k)
    if prior and prior not in options:
        widget.addItem("引用失效　"+str(prior),prior)
    if prior:
        widget.setCurrentIndex(widget.findData(prior))
    return widget


def columns(headers):
    table = QTableWidget(0,len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(34)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setAlternatingRowColors(True)
    return table


def fill(table,rows):
    table.setRowCount(len(rows))
    for i,values in enumerate(rows):
        for j,value in enumerate(values):
            cell = fixed(str(value))
            cell.setToolTip(str(value))
            table.setItem(i,j,cell)


def tab(tabs,title):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(16,16,16,16)
    layout.setSpacing(12)
    form = QFormLayout()
    form.setVerticalSpacing(9)
    layout.addLayout(form)
    tabs.addTab(widget,title)
    return layout,form


def handler_choices(root,name,settings):
    catalog = project.Project(root).scan()
    catalog.mount(settings,root/name)
    result = {}
    for item in [*catalog.embedded.values(),*catalog.entries]:
        if (item.name==name or item.id in result or len(catalog.by_id[item.id])>1
                or not dependencies.direct(item.graph)):
            continue
        result[item.id] = item
    return result


class HandlerWidget(QWidget):
    def __init__(self,items,data):
        super().__init__()
        self.items = items
        self.initial = data or {}
        top = QVBoxLayout(self)
        top.setContentsMargins(0,0,0,0)
        layout = QFormLayout()
        self.target = choices({"":"选择已保存的直接启动工作流",**{k:x.name for k,x in items.items()}},
                              self.initial.get("workflow_id"))
        layout.addRow("处理流程",self.target)
        self.result = QComboBox()
        self.pin = QCheckBox("锁定当前版本")
        layout.addRow("成功结果",self.result)
        layout.addRow("",self.pin)
        top.addLayout(layout)
        self.fields = Values("处理器输入")
        self.fields.setMinimumHeight(100)
        top.addWidget(self.fields)
        self.target.currentIndexChanged.connect(self.select)
        self.select()

    def select(self):
        key = self.target.currentData()
        original = self.initial if key==self.initial.get("workflow_id") else {}
        entry = self.items.get(key)
        self.pin.setChecked(bool(original.get("revision")))
        self.pin.setText("锁定当前版本"+("　"+entry.revision[:10] if entry else ""))
        self.result.clear()
        fields = {}
        if entry:
            try:
                signature = contracts.contract(entry.settings)
                fields = contracts.schema(signature,"inputs")
                for v in signature.get("results",[]) or [""]:
                    self.result.addItem(v or "正常完成",v)
                idx = self.result.findData(original.get("result",""))
                if idx>=0:
                    self.result.setCurrentIndex(idx)
            except ValueError:
                self.result.addItem("接口无效，请先修正子图","")
        self.fields.load(fields,original.get("inputs"))

    def read(self):
        item = self.items.get(self.target.currentData())
        if not item:
            raise ValueError("请选择处理流程")
        values = self.fields.collect(expression=False)
        contracts.resolve(values,self.fields.fields,"处理器输入")
        out = dict(workflow_id=item.id,inputs=values)
        if self.result.currentData():
            out["result"] = self.result.currentData()
        if self.pin.isChecked():
            if self.initial.get("workflow_id")==item.id and self.initial.get("revision",item.revision)!=item.revision:
                if QMessageBox.question(self,"处理器已更新","使用已保存的最新处理器版本并重新锁定？")!=QMessageBox.Yes:
                    raise ValueError("请先核对处理器版本")
            out["revision"] = item.revision
        return out


class RuleEditor(QDialog):
    def __init__(self,parent,row):
        super().__init__(parent)
        self.owner = parent
        self.key = row.get("trigger_id","t_"+uuid4().hex)
        self.setWindowTitle("全局触发器　·　编辑规则")
        self.resize(590,510)
        top = QVBoxLayout(self)
        top.setContentsMargins(16,16,16,16)
        top.setSpacing(12)
        self.title = QLineEdit(row.get("name",""))
        self.title.setPlaceholderText("例如　断线后返回主页")
        self.title.setMaxLength(80)
        self.title.setToolTip("稳定编号　"+self.key)
        self.enabled = QCheckBox("启用")
        self.enabled.setChecked(row.get("enabled",False))
        line = QHBoxLayout()
        line.addWidget(self.title,1)
        line.addWidget(self.enabled)
        top.addLayout(line)
        self.tabs = QTabWidget()
        top.addWidget(self.tabs)
        body,form = tab(self.tabs,"触发条件")
        available = {"":"选择本图场景",**parent.scene_names}
        self.scene = choices(available,row.get("scene_id"))
        self.mode = choices(MODES,row.get("mode"))
        self.repeat = choices(REPEAT,row.get("repeat"))
        self.scope = QLineEdit("，".join(row.get("workflow_ids",[])))
        self.scope.setPlaceholderText("留空覆盖整棵调用树，多个工作流 ID 用逗号分隔")
        self.limits = {}
        for k,bounds in trigger_rules.LIMITS.items():
            item = self.limits[k] = spin(bounds)
            item.setValue(row.get(k,bounds[2]))
            if k.endswith("_ms"):
                item.setSuffix(" 毫秒")
        form.addRow("生效流程",self.scope)
        form.addRow("命中场景",self.scene)
        form.addRow("响应",self.mode)
        form.addRow("优先级",self.limits["priority"])
        form.addRow("采样间隔",self.limits["interval_ms"])
        self.limits["confirm_frames"].setSuffix(" 帧")
        form.addRow("连续确认",self.limits["confirm_frames"])
        form.addRow("允许帧龄",self.limits["max_age_ms"])
        hint("优先级越高越先处理。同级按列表顺序。仅观察的规则不会占用输入。",body)
        body.addStretch()
        body,form = tab(self.tabs,"频率与时限")
        form.addRow("触发方式",self.repeat)
        form.addRow("冷却时间",self.limits["cooldown_ms"])
        form.addRow("本轮次数上限",self.limits["max_runs"])
        form.addRow("处理总时限",self.limits["timeout_ms"])
        hint("处理时限包括等待输入释放、处理流程和新画面验证。处理过程中，主流程本地等待计时冻结，会话总时限仍继续。",body)
        body.addStretch()
        body,form = tab(self.tabs,"处理与恢复")
        self.resume = choices(RESUMES,row.get("resume"))
        self.after = choices(available,row.get("resume_scene_id"))
        self.checkpoint = choices({"":"选择根工作流的检查点",**{k:k for k in parent.checkpoints}},
                                  row.get("checkpoint_id"))
        form.addRow("恢复方式",self.resume)
        form.addRow("验证场景",self.after)
        form.addRow("恢复位置",self.checkpoint)
        self.handler = HandlerWidget(parent.items,row.get("handler"))
        body.addWidget(self.handler,1)
        hint("只使用本轮已到达的检查点。原弹窗未消失、处理失败或结果不确定时等待人工接管。",body)
        footer(self,top,"保存规则")
        for box in (self.mode,self.repeat,self.resume):
            box.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        self.tabs.setTabEnabled(2,self.mode.currentData()=="handle")
        self.after.setEnabled(self.resume.currentData()!="manual")
        self.checkpoint.setEnabled(self.resume.currentData()=="checkpoint")
        self.limits["max_runs"].setEnabled(self.repeat.currentData()!="once")
        self.limits["cooldown_ms"].setEnabled(self.repeat.currentData()!="once")
        self.limits["timeout_ms"].setEnabled(self.mode.currentData()=="handle")

    def read(self):
        value = dict(trigger_id=self.key,name=self.title.text().strip(),enabled=self.enabled.isChecked(),
                     scene_id=self.scene.currentData(),mode=self.mode.currentData(),repeat=self.repeat.currentData(),
                     workflow_ids=[k.strip() for k in self.scope.text().replace("，",",").split(",") if k.strip()])
        value.update({k:c.value() for k,c in self.limits.items()})
        if value["repeat"]=="once":
            value["max_runs"] = 1
        if value["mode"]=="handle":
            value.update(handler=self.handler.read(),resume=self.resume.currentData())
            if value["resume"]!="manual":
                value["resume_scene_id"] = self.after.currentData()
            if value["resume"]=="checkpoint":
                value["checkpoint_id"] = self.checkpoint.currentData()
        trigger_rules.validate({**self.owner.settings,"triggers":[value]},self.owner.checkpoints)
        return value

    def accept(self):
        try:
            self.value = self.read()
        except (ValueError,TypeError) as exc:
            QMessageBox.warning(self,"请检查规则",str(exc))
            return
        super().accept()


class TriggerManager(QDialog):
    def __init__(self,controls,graph):
        super().__init__(controls.window)
        self.controls = controls
        self.name = controls.canvas.name
        self.graph = deepcopy(graph)
        self.settings = deepcopy(self.graph.get("settings",{}))
        self.settings.setdefault("workflow_id",project.workflow_id(self.name,self.graph))
        self.scene_names = {k:v["name"] for k,v in scenes.definitions(self.settings).items()}
        self.checkpoints = [n["params"]["checkpoint_id"] for n in graph["nodes"]
                            if n.get("type")=="进度" and n.get("params",{}).get("checkpoint_id")]
        self.items = handler_choices(controls.root,self.name,self.settings)
        self.rows = deepcopy(self.settings.get("triggers",[]))
        self.setWindowTitle("全局触发器　·　"+self.name)
        self.resize(830,475)
        top = QVBoxLayout(self)
        top.setContentsMargins(18,16,18,16)
        top.setSpacing(12)
        line = QHBoxLayout()
        self.summary = QLabel()
        line.addWidget(self.summary,1)
        self.mode = choices({"后台模式":"后台采集","前台模式":"前台采集"},
                            self.settings.get("monitor_target",{}).get("capture_mode"))
        line.addWidget(self.mode)
        top.addLayout(line)
        line = QHBoxLayout()
        self.filters = {}
        for k,label in (("title","窗口标题"),("class_name","窗口类名"),("process_name","进程名")):
            control = QLineEdit(self.settings.get("monitor_target",{}).get(k,""))
            control.setMaxLength(512)
            control.setPlaceholderText(label+"（可选）")
            control.setToolTip(label+" 精确匹配，留空则运行时选择")
            line.addWidget(control)
            self.filters[k] = control
        top.addLayout(line)
        self.table = columns(["规则名称","启用","场景","响应","优先级","最大次数","采样间隔"])
        for i,w in enumerate((55,132,124,70,80,96),1):
            self.table.setColumnWidth(i,w)
        self.table.doubleClicked.connect(lambda _:self.edit(False))
        top.addWidget(self.table,1)
        line = QHBoxLayout()
        button("新增规则",lambda:self.edit(True),line)
        self.buttons = [button("编辑",lambda:self.edit(False),line),button("启用或停用",self.toggle,line),
                        button("上移",lambda:self.move(-1),line),button("下移",lambda:self.move(1),line)]
        line.addStretch()
        self.buttons.append(button("删除",self.remove,line))
        top.addLayout(line)
        hint("所有规则共享本轮绑定的目标窗口。启用后，启动时先核对目标和处理流程。列表顺序决定同优先级的处理次序。修改应用到画布，保存后对下次运行生效。",top)
        footer(self,top,"应用到画布")
        self.refresh(0)

    def refresh(self,index):
        self.summary.setText(f"共 {len(self.rows)} 条规则　已启用 {sum(bool(r.get('enabled')) for r in self.rows)} 条")
        for b in self.buttons:
            b.setEnabled(bool(self.rows))
        fill(self.table,[(r["name"],"开" if r.get("enabled") else "关",self.scene_names.get(r["scene_id"],"引用失效"),
             MODES.get(r.get("mode","observe"),"未知"),r.get("priority",0),r.get("max_runs",1),
             str(r.get("interval_ms",250))+" ms") for r in self.rows])
        if self.rows:
            self.table.selectRow(max(0,min(index,len(self.rows)-1)))

    def toggle(self):
        n = self.table.currentRow()
        if n>=0:
            self.rows[n]["enabled"] = not self.rows[n].get("enabled")
            self.refresh(n)

    def move(self,d):
        n = self.table.currentRow()
        if n>=0 and 0<=n+d<len(self.rows):
            self.rows[n],self.rows[n+d] = self.rows[n+d],self.rows[n]
            self.refresh(n+d)

    def remove(self):
        n = self.table.currentRow()
        if n>=0 and QMessageBox.question(self,"删除触发器","从本图移除选中规则？保留处理流程和场景。")==QMessageBox.Yes:
            self.rows.pop(n)
            self.refresh(n)

    def edit(self,adding):
        n = self.table.currentRow()
        if not self.scene_names:
            QMessageBox.information(self,"尚无场景","请先在场景卡中添加本图的场景。")
            return
        if adding and len(self.rows)>=32:
            QMessageBox.information(self,"已达到上限","本图最多 32 条规则。")
            return
        if not adding and n<0:
            return
        editor = RuleEditor(self,{} if adding else self.rows[n])
        if editor.exec():
            if adding:
                n = len(self.rows)
                self.rows.append(editor.value)
            else:
                self.rows[n] = editor.value
            self.refresh(n)

    def accept(self):
        target = {k:c.text().strip() for k,c in self.filters.items() if c.text().strip()}
        target["capture_mode"] = self.mode.currentData()
        self.settings.update(triggers=self.rows,monitor_target=target)
        try:
            trigger_rules.validate(self.settings,self.checkpoints)
            if self.rows:
                compile_workflow({**self.graph,"settings":self.settings},self.name,str(self.controls.root/self.name))
        except (GraphCompileError,ValueError,TypeError,KeyError,OSError) as exc:
            QMessageBox.warning(self,"无法应用",str(exc)[:1200])
            return
        super().accept()


def edit_rules(controls):
    try:
        controls.canvas.require_idle()
        scene = controls.window.scene
        if not controls.canvas.name or scene is None:
            raise ValueError("请先打开工作流")
        graph = scene.serialize()
        editor = TriggerManager(controls,graph)
        if editor.exec() and controls.window.scene is scene and controls.canvas.name==editor.name:
            controls.canvas.require_idle()
            if scene.serialize()!=graph:
                raise ValueError("画布已变化，请重新检查触发器")
            scene.workflow_settings = editor.settings
            if getattr(scene,"_dirty_callback",None):
                scene._dirty_callback()
    except (ValueError,TypeError,KeyError,OSError) as exc:
        QMessageBox.warning(controls.window,"全局触发器",str(exc))


def confirm_monitor(parent,plan):
    """No persistent HWND and no automatic foreground capture."""
    rows = trigger_rules.enabled(plan.settings)
    from mainapp.script_engine import watchdog_rules as cfg
    watch = plan.settings.get("watchdog",{})
    if not rows and not cfg.window_required(plan.settings):
        return {}
    from .targets import Targets
    from mainapp.script_engine.supervision import verify_window
    target = plan.settings.get("monitor_target",{})
    dialog = QDialog(parent)
    dialog.setWindowTitle("核对运行目标与响应")
    dialog.resize(680,380)
    top = QVBoxLayout(dialog)
    top.setContentsMargins(16,16,16,16)
    top.setSpacing(12)
    hint(f"已启用 {len(rows)} 条触发器{'和运行监护' if watch.get('enabled') else ''}，使用{target.get('capture_mode','后台模式')}观察所选窗口。"
         "处理流程可能发送输入，请先检查窗口和响应。",top)
    table = columns(["触发器或监护规则","优先级","响应","处理流程","上限"])
    table.setColumnWidth(2,126)
    table.setColumnWidth(3,160)
    fill(table,[(r["name"],r.get("priority",0),MODES[r.get("mode","observe")],
                 getattr(plan.children.get(trigger_rules.key(r)),"script_name","—"),r.get("max_runs",1))
                for r in sorted(rows,key=lambda x:-x.get("priority",0))]+
               ([(r["label"],"—",cfg.RESPONSES[r["response"]],
                  getattr(plan.children.get(cfg.HANDLER),"script_name","—") if r["response"]=="recover" else "—",
                  str(r["threshold"])+r["unit"]) for r in cfg.effective(watch)] if watch.get("enabled") else []))
    top.addWidget(table,1)
    instances = Targets()
    line = QHBoxLayout()
    select = QComboBox()
    line.addWidget(select,1)
    def reload():
        select.clear()
        select.addItem("请选择目标游戏窗口","")
        for found in instances.list_windows(limit=100)["windows"]:
            key = found["window_id"]
            item = instances.options[key]
            try:
                verify_window(target,item)
            except ValueError:
                continue
            select.addItem(f"{item['title'][:58]}  ·  {os.path.basename(item.get('process_path',''))}  ·  PID {item['pid']}",key)
    reload()
    button("刷新窗口",reload,line)
    top.addLayout(line)
    footer(dialog,top,"确认并运行")
    while dialog.exec():
        try:
            instances.bind(select.currentData())
            return dict(instances.item)
        except (ValueError,OSError) as exc:
            QMessageBox.warning(dialog,"请重新选择",str(exc))
            reload()
    return None
