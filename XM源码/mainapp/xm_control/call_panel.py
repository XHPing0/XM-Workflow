"""Call stack and task progress controls scoped to one concrete session."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
from pathlib import Path

from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QAbstractItemView,QComboBox,QDialog,QFileDialog,QHBoxLayout,
    QHeaderView,QInputDialog,QLabel,QLineEdit,QMenu,QMessageBox,QPlainTextEdit,QPushButton,
    QTableWidget,QTableWidgetItem,QToolButton,QVBoxLayout)

from mainapp.script_engine.compiler import compile_workflow
from mainapp.script_engine.bundle import standalone
from mainapp.zujian.interface_editor import button,edit_bindings
from .stepping import StepGate


class CallPanel(QDialog):
    def __init__(self,controls):
        super().__init__(controls.window)
        self.controls = controls
        self.job = self.pool = None
        self.setWindowTitle("工作流调用与进度")
        self.resize(850,555)
        top = QVBoxLayout(self)
        top.setContentsMargins(16,14,16,14)
        self.picker = QComboBox()
        row = QHBoxLayout()
        row.addWidget(self.picker,1)
        button("刷新会话",self.reload,row)
        button("导出含依赖的工作流",self.export,row)
        top.addLayout(row)
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        top.addWidget(self.summary)
        self.calls = QTableWidget(0,5)
        self.calls.setHorizontalHeaderLabels(["调用路径","工作流","状态","结果","用时"])
        self.calls.verticalHeader().hide()
        self.calls.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        self.calls.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.calls.setSelectionMode(QAbstractItemView.SingleSelection)
        self.calls.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.calls.setAlternatingRowColors(True)
        top.addWidget(self.calls,2)
        self.data = QPlainTextEdit()
        self.data.setReadOnly(True)
        self.data.setPlaceholderText("运行调用卡后可查看输入、输出、调用编号和版本。")
        top.addWidget(self.data,1)
        self.instances = QComboBox()
        self.points = QLineEdit()
        self.points.setPlaceholderText("如 2，2/3　用逗号分隔")
        row = QHBoxLayout()
        row.addWidget(self.instances,1)
        row.addWidget(self.points,1)
        self.set_points = button("设置断点",partial(self.control,"breakpoints"),row)
        top.addLayout(row)
        row = QHBoxLayout()
        self.buttons = {}
        for key,text in (("pause","暂停"),("resume","继续"),("step_into","进入"),
                         ("step_over","跨过"),("step_out","跳出"),("stop","停止")):
            self.buttons[key] = button(text,partial(self.control,key),row)
        top.addLayout(row)
        self.note = QLabel("断点在下一张卡片前生效。跨过时仍会在子图的显式断点停下。")
        self.note.setTextFormat(Qt.PlainText)
        self.note.setWordWrap(True)
        top.addWidget(self.note)
        self.rows = []
        self.identity = None
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.refresh)
        self.calls.itemSelectionChanged.connect(self.display)
        self.picker.currentIndexChanged.connect(self.refresh)
        self.reload()

    def showEvent(self,event):
        self.reload()
        self.timer.start()
        super().showEvent(event)

    def hideEvent(self,event):
        if not self.job:
            self.timer.stop()
        super().hideEvent(event)

    def reload(self):
        prior = self.picker.currentData()
        self.picker.blockSignals(True)
        self.picker.clear()
        with self.controls._lock:
            entries = list(self.controls.sessions.items())
        for name,sid in reversed(entries):
            if sid:
                self.picker.addItem(name+"　"+sid[:10],sid)
        self.picker.setCurrentIndex(max(0,self.picker.findData(prior)))
        self.picker.blockSignals(False)
        self.refresh()

    def session(self):
        return self.controls.manager.session_by_id(self.picker.currentData() or "")

    def refresh(self):
        if self.job and self.job.done():
            try:
                self.note.setText("导出已完成　"+str(self.job.result()))
            except Exception as exc:
                self.note.setText("导出失败　"+str(exc)[:240])
            self.job = None
            self.pool.shutdown(wait=False)
            if not self.isVisible():
                self.timer.stop()
        s = self.session()
        active = bool(s and s.is_active)
        gate = getattr(getattr(s,"before_node",None),"__self__",None)
        debug = gate.snapshot() if active and isinstance(gate,StepGate) else {}
        status = s.group.summary() if s else {}
        entries = debug.get("entries",[])
        ids = [e["invocation_id"] for e in entries]
        if [self.instances.itemData(i) for i in range(self.instances.count())]!=ids:
            self.instances.clear()
            for item in entries:
                self.instances.addItem(f"{item['name']}　{item['node_id']}　执行 {item['invocation_id']}",item["invocation_id"])
        self.instances.setPlaceholderText("无等待中的卡片")
        debug_allowed = bool(debug and not status.get("needs_user"))
        self.set_points.setEnabled(debug_allowed)
        for key,btn in self.buttons.items():
            btn.setEnabled(active if key=="stop" else debug_allowed and
                           (bool(entries) if key.startswith("step") else bool(debug.get("paused"))==(key=="resume")))
        progress = "　".join(f"{k} {v}" for k,v in status.get("progress",{}).items())
        label = "已暂停" if debug.get("paused") else {
            "RUNNING":"运行中","COMPLETED":"已完成","FAILED":"失败","STOPPED":"已停止","STOPPING":"停止中"
        }.get(getattr(s,"state",None),"尚未运行")
        if active and status.get("needs_user"):
            label = "待人工接管　"+status["pause_reason"]+"　请核实现场并停止当前会话"
        elif active and status.get("handler"):
            label = "触发器处理中　"+status["handler"]
        if status.get("trigger_count") is not None:
            label += f"　触发 {status['trigger_count']} 次　输入排队 {status.get('input_queued',0)}"
        self.summary.setText(f"{label}　进度　{progress or '无记录'}　检查点　{status.get('checkpoint_id') or '无'}"
                             f"　断点　{'、'.join(debug.get('breakpoints',[])) or '无'}")
        rows = status.get("call_stack",[])+status.get("calls",[])[::-1]
        stamp = (self.picker.currentData(),[(item["call_id"],item.get("status")) for item in rows])
        if stamp==self.identity:
            return
        self.rows,self.identity = rows,stamp
        self.calls.blockSignals(True)
        self.calls.setRowCount(len(rows))
        for i,r in enumerate(rows):
            state = {"completed":"完成","timeout":"超时","failed":"失败","cancelled":"取消"}.get(r.get("status"),"执行中")
            for j,value in enumerate((r["node_path"],r["workflow_name"],state,r.get("result") or "—",
                                      str(r["duration_ms"])+" ms" if "duration_ms" in r else "—")):
                self.calls.setItem(i,j,QTableWidgetItem(value))
        self.calls.blockSignals(False)
        if rows:
            self.calls.selectRow(0)
        self.display()

    def display(self):
        i = self.calls.currentRow()
        if not 0<=i<len(self.rows):
            self.data.clear()
            return
        row = self.rows[i]
        lines = [f"调用编号  {row['call_id']}",f"版本  {row['workflow_revision']}",
                 "输入  "+json.dumps(row.get("inputs",{}),ensure_ascii=False),
                 "输出  "+json.dumps(row.get("outputs",{}),ensure_ascii=False)]
        self.data.setPlainText("\n".join(lines))

    def select_run(self, session_id):
        self.reload()
        index = self.picker.findData(session_id)
        if index < 0 or not self.controls.manager.session_by_id(session_id):
            raise ValueError("该会话已归档，无法再操作它的调用栈。")
        self.picker.setCurrentIndex(index)
        self.refresh()

    def control(self,action):
        session = self.session()
        if not session or not session.is_active:
            self.note.setText("该会话已结束，请刷新列表。")
            return
        try:
            if action=="stop":
                session.stop()
            else:
                gate = getattr(session.before_node,"__self__",None)
                if not isinstance(gate,StepGate):
                    raise ValueError("该任务请使用原有运行调试面板。")
                ids = [s.strip() for s in self.points.text().replace("，",",").split(",") if s.strip()]
                gate.control(action,ids,self.instances.currentData())
            self.refresh()
        except ValueError as exc:
            self.note.setText(str(exc))

    def export(self):
        if self.job:
            return
        from . import documents
        name = self.controls.canvas.name
        try:
            self.controls.canvas.require_idle()
            doc = documents.read(self.controls.root,name)
            self.controls.canvas._check_cache(name)
            if not self.controls.window._workflow_matches_saved(name):
                raise ValueError("请先保存当前工作流。")
            folder = QFileDialog.getExistingDirectory(self,"选择导出父目录，将创建新的同名工作流文件夹")
            if not folder:
                return
            def export_saved():
                plan = compile_workflow(doc.graph,name,str(doc.path.parent))
                return standalone(plan,Path(folder)/name)
            self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix="xm-project-export")
            self.job = self.pool.submit(export_saved)
            self.note.setText("正在核对已保存的工作流、公共场景及依赖…")
        except (OSError,ValueError) as exc:
            self.note.setText("无法导出　"+str(exc)[:200])


def open_calls(controls, session_id=""):
    if not hasattr(controls, "calls_panel"):
        controls.calls_panel = CallPanel(controls)
    if session_id:
        controls.calls_panel.select_run(session_id)
    controls.calls_panel.show()
    controls.calls_panel.raise_()


def install(controls):
    window = controls.window
    tool = QToolButton(window.status)
    tool.setText("任务")
    tool.setPopupMode(QToolButton.InstantPopup)
    menu = QMenu(tool)
    tool.setMenu(menu)
    def bindings():
        try:
            controls.canvas.require_idle()
            edit_bindings(window)
        except ValueError as exc:
            QMessageBox.warning(window,"变量映射",str(exc))
    def workspace(page, fallback):
        shell=getattr(window,"fusion",None)
        if shell:
            if page=="run":
                shell.switch(1)
            else:
                shell.open(page)
        else:
            fallback()
    menu.addAction("运行中心…").triggered.connect(lambda:workspace("run",controls.show_center))
    menu.addAction("运行性能…").triggered.connect(lambda:workspace("performance",controls.show_performance))
    menu.addAction("调用栈、进度与导出").triggered.connect(lambda: open_calls(controls))
    menu.addAction("卡片变量映射").triggered.connect(bindings)
    from .trigger_panel import edit_rules
    menu.addAction("全局触发器…").triggered.connect(lambda:workspace("triggers",lambda:edit_rules(controls)))
    from .watchdog_panel import edit,open_incidents
    menu.addAction("运行监护器…").triggered.connect(lambda:workspace("watchdog",lambda:edit(controls)))
    controls.incident_action = menu.addAction("异常记录与回放…")
    controls.incident_action.triggered.connect(lambda:workspace("incidents",lambda:open_incidents(controls)))
    window.status.addPermanentWidget(tool)
    controls.task_button = tool
    controls.task_menu = menu
