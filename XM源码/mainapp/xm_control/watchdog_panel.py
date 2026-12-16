"""Native runtime supervision settings and an evidence-only incident browser."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime,timedelta

from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QCheckBox,QDialog,QFormLayout,QHBoxLayout,QLabel,QLineEdit,
                               QMessageBox,QPlainTextEdit,QSpinBox,QTabWidget,QVBoxLayout)

from mainapp.script_engine import project,scenes,watchdog_rules as cfg
from mainapp.script_engine.compiler import compile_workflow
from mainapp.script_engine.errors import GraphCompileError
from mainapp.zujian.calls import spin,hint
from mainapp.zujian.interface_editor import button,footer
from .trigger_panel import HandlerWidget,choices,columns,fill,handler_choices,tab

NAMES = {k:v[0] for k,v in cfg.RULES.items()}
INCIDENT_NAMES = {**NAMES, "node_failure":"卡片执行失败"}
STATES = {"pending":"已触发","logged":"仅记录","recovering":"恢复中","waiting":"待人工接管",
          "stopped":"已终止","cancelled":"已取消","recovered":"已恢复"}
MEDIA = {"not_recording":"未开启录制","recording_stopped":"录制已停止","quota_exhausted":"空间不足",
         "recording_failed":"录制失败","recording":"录制或封存中","playback_available":"有回放",
         "recording_unavailable":"当前目录无记录","no_frames":"无画面"}

class PolicyRule(QDialog):
    def __init__(self,parent,row):
        super().__init__(parent)
        self.setWindowTitle("编辑监护规则")
        self.resize(520,420)
        self.original = row
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        form = QFormLayout()
        form.setVerticalSpacing(9)
        layout.addLayout(form)
        self.kind = choices(NAMES,row.get("rule_id","repeated_action"))
        self.enabled = QCheckBox("启用本规则")
        self.enabled.setChecked(row.get("enabled",True))
        form.addRow("监护内容",self.kind)
        form.addRow("",self.enabled)
        self.limit = QSpinBox()
        form.addRow("阈值",self.limit)
        self.action = choices({"":"跟随默认策略",**cfg.RESPONSES},row.get("response",""))
        form.addRow("触发时",self.action)
        self.scope = {}
        for key,label,placeholder in (("node_ids","节点路径","如 2，3/4。必需目标需指定识别卡"),
                                      ("workflow_ids","工作流 ID","留空覆盖主流程和所有子流程"),
                                      ("scene_ids","场景 ID","留空适用所有场景")):
            control = self.scope[key] = QLineEdit("，".join(row.get(key,[])))
            control.setPlaceholderText(placeholder)
            form.addRow(label,control)
        self.target = QLineEdit(row.get("target",""))
        self.target.setPlaceholderText("留空按动作语义和识别来源区分目标")
        form.addRow("目标标识",self.target)
        self.ignore = QCheckBox("排除画布中已明确限次或限时的循环")
        self.ignore.setChecked(row.get("ignore_bounded_loops",True))
        form.addRow("",self.ignore)
        self.perf = {}
        for k,label,limits in (("window","窗口样本数",(3,2000,50)),("min_samples","最少样本",(3,2000,20)),
                               ("consecutive","连续超限窗口",(1,50,3))):
            c = self.perf[k] = spin(limits)
            c.setValue(row.get(k,limits[2]))
            form.addRow(label,c)
        self.perf["min_samples"].setMaximum(self.perf["window"].value())
        self.perf["window"].valueChanged.connect(self.perf["min_samples"].setMaximum)
        layout.addStretch()
        self.note = hint("配置作用范围时，局部策略优先于同类全局策略。",layout)
        self.form = form
        footer(self,layout,"保存规则")
        self.kind.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        k = self.kind.currentData()
        _,unit,lo,hi,initial,_ = cfg.RULES[k]
        self.limit.setRange(lo,hi)
        self.limit.setSuffix(" "+unit)
        self.limit.setValue(self.original.get("threshold",initial) if self.original.get("rule_id")==k else initial)
        for c in self.perf.values():
            self.form.setRowVisible(c,k=="performance")
        self.form.setRowVisible(self.target,k=="repeated_action")
        self.form.setRowVisible(self.ignore,k in ("repeated_action","repeated_node","scene_cycle"))
        self.note.setText("按最近一组节点执行用时计算 P95。默认只记录告警。" if k=="performance" else
                          "窗口失效时禁止继续输入，无法自动重新绑定。" if k=="window_invalid" else
                          "局部策略优先于同类全局策略。多个编号请用逗号分隔。")

    def read(self):
        key = self.kind.currentData()
        data = dict(rule_id=key,threshold=self.limit.value(),enabled=self.enabled.isChecked())
        if self.action.currentData():
            data["response"] = self.action.currentData()
        if key=="performance":
            data.update({k:c.value() for k,c in self.perf.items()})
        if key in ("repeated_node","repeated_action","scene_cycle"):
            data["ignore_bounded_loops"] = self.ignore.isChecked()
        if key=="repeated_action" and self.target.text().strip():
            data["target"] = self.target.text().strip()
        for k,c in self.scope.items():
            if c.text().strip():
                data[k] = [v.strip() for v in c.text().replace("，",",").split(",") if v.strip()]
        return data

    def accept(self):
        value = self.read()
        try:
            cfg.validate({"watchdog":{"rules":[{**value,"response":"log"}]}},{})
        except (TypeError,ValueError) as exc:
            QMessageBox.warning(self,"无法保存",str(exc))
            return
        self.value = value
        super().accept()


class Policy(QDialog):
    def __init__(self,controls,graph):
        super().__init__(controls.window)
        self.name = controls.canvas.name
        self.root = controls.root
        self.graph = deepcopy(graph)
        self.settings = deepcopy(graph.get("settings",{}))
        self.settings.setdefault("workflow_id",project.workflow_id(self.name,self.graph))
        policy = self.settings.get("watchdog",{})
        self.rules = deepcopy(cfg.rules(policy))
        self.setWindowTitle("运行监护器　·　"+self.name)
        self.resize(830,550)
        top = QVBoxLayout(self)
        top.setContentsMargins(16,16,16,16)
        top.setSpacing(10)
        line = QHBoxLayout()
        self.enabled = QCheckBox("启用运行监护")
        self.enabled.setChecked(policy.get("enabled",False))
        self.window_check = QCheckBox("检查绑定窗口与画面")
        self.window_check.setChecked(policy.get("watch_window",False))
        self.response = choices({"":"按规则推荐值",**cfg.RESPONSES},policy.get("response",""))
        line.addWidget(self.enabled)
        line.addWidget(self.window_check)
        line.addStretch()
        line.addWidget(QLabel("默认响应"))
        line.addWidget(self.response)
        top.addLayout(line)
        self.tabs = QTabWidget()
        top.addWidget(self.tabs)
        page,form = tab(self.tabs,"规则与范围")
        self.table = columns(["监护内容","启用","阈值","响应","适用范围"])
        self.table.setColumnWidth(1,58)
        self.table.setColumnWidth(2,112)
        self.table.setColumnWidth(3,145)
        self.table.setColumnWidth(4,190)
        self.table.doubleClicked.connect(lambda _:self.edit(False))
        page.addWidget(self.table,1)
        row = QHBoxLayout()
        button("新增规则",lambda:self.edit(True),row)
        button("编辑",lambda:self.edit(False),row)
        button("停用或启用",self.toggle,row)
        button("移除",self.remove,row)
        row.addStretch()
        button("恢复建议设置",self.defaults,row)
        page.addLayout(row)
        hint("进度卡增加计数或首次到达检查点时更新有效进度。普通点击、无关动画和触发器处理成功均不计入。",page)
        self.build_recovery(policy.get("recovery",{}))
        hint("监护仅适用于此根工作流启动的新会话。异常摘要在本地保留，画面只来自主动开启的录制。",top)
        footer(self,top,"应用到画布")
        self.response.currentIndexChanged.connect(lambda _:self.refresh(self.table.currentRow()))
        self.refresh(0)

    def build_recovery(self,rec):
        options = {"":"选择本图场景",**{k:s["name"] for k,s in scenes.definitions(self.settings).items()}}
        points = {n["params"]["checkpoint_id"]:n["params"]["checkpoint_id"] for n in self.graph["nodes"]
                  if n["type"]=="进度" and n["params"].get("checkpoint_id")}
        page,form = tab(self.tabs,"恢复流程")
        self.use_recovery = QCheckBox("配置恢复流程，运行时需绑定窗口")
        self.use_recovery.setChecked(bool(rec))
        form.addRow("",self.use_recovery)
        self.scene = choices(options,rec.get("scene_id"))
        self.after = choices(options,rec.get("resume_scene_id"))
        self.resume = choices({"checkpoint":"从检查点之后继续","same_scene":"验证回到原场景"},rec.get("resume"))
        self.point = choices({"":"选择本轮已到达的检查点",**points},rec.get("checkpoint_id"))
        row = QHBoxLayout()
        row.addWidget(self.scene)
        row.addWidget(QLabel("成功场景"))
        row.addWidget(self.after)
        form.addRow("前置场景",row)
        row = QHBoxLayout()
        row.addWidget(self.resume)
        row.addWidget(self.point)
        form.addRow("继续位置",row)
        self.resume.currentIndexChanged.connect(lambda _:self.point.setEnabled(self.resume.currentData()=="checkpoint"))
        self.point.setEnabled(self.resume.currentData()=="checkpoint")
        self.handler = HandlerWidget(handler_choices(self.root,self.name,self.settings),rec.get("handler"))
        page.addWidget(self.handler,1)
        page,form = tab(self.tabs,"恢复限制")
        self.options = {}
        for k,label in (("attempts","每次异常最多尝试"),("max_runs","本轮最多恢复"),("timeout_ms","一次恢复总时限"),
                        ("cooldown_ms","恢复冷却"),("max_age_ms","验证帧龄上限")):
            limits = cfg.RECOVERY_LIMITS[k]
            c = self.options[k] = spin(limits)
            c.setValue(rec.get(k,limits[2]))
            c.setSuffix(" 毫秒" if k.endswith("_ms") else " 次")
            form.addRow(label,c)
        hint("含外部动作的恢复流程只允许尝试一次。待确认动作、证据不足或恢复失败时需人工接管。",page)
        page.addStretch()

    def refresh(self,n):
        rows = []
        for r in self.rules:
            k = r["rule_id"]
            label,unit,_,_,limit,policy = cfg.RULES[k]
            mode = r.get("response",policy if k=="performance" else self.response.currentData() or policy)
            parts = [label+" "+",".join(r[f]) for label,f in (("卡","node_ids"),("图","workflow_ids"),("场景","scene_ids"))
                     if r.get(f)]
            rows.append((label,"开" if r.get("enabled",True) else "关",f"{r.get('threshold',limit)} {unit}",
                         cfg.RESPONSES[mode],"　".join(parts) or "全部"))
        fill(self.table,rows)
        if rows:
            self.table.selectRow(max(0,min(len(rows)-1,n)))

    def edit(self,add):
        n = self.table.currentRow()
        if n<0 and not add:
            return
        dialog = PolicyRule(self,{} if add else self.rules[n])
        if dialog.exec():
            if add:
                n = len(self.rules)
                self.rules.append(dialog.value)
            else:
                self.rules[n] = dialog.value
            self.refresh(n)

    def toggle(self):
        n = self.table.currentRow()
        if n>=0:
            row = self.rules[n]
            row["enabled"] = not row.get("enabled",True)
            self.refresh(n)

    def remove(self):
        n = self.table.currentRow()
        if n>=0:
            self.rules.pop(n)
            self.refresh(n)

    def defaults(self):
        if QMessageBox.question(self,"恢复建议规则","替换当前规则列表和默认响应？")==QMessageBox.Yes:
            self.rules = cfg.rules({})
            self.response.setCurrentIndex(self.response.findData("pause"))
            self.refresh(0)

    def read(self):
        policy = dict(enabled=self.enabled.isChecked(),watch_window=self.window_check.isChecked(),rules=self.rules)
        if self.response.currentData():
            policy["response"] = self.response.currentData()
        if self.use_recovery.isChecked():
            r = dict(handler=self.handler.read(),scene_id=self.scene.currentData(),
                     resume=self.resume.currentData(),resume_scene_id=self.after.currentData(),
                     **{k:c.value() for k,c in self.options.items()})
            if r["resume"]=="checkpoint":
                r["checkpoint_id"] = self.point.currentData()
            policy["recovery"] = r
        settings = dict(self.settings,watchdog=policy)
        compile_workflow({**self.graph,"settings":settings},self.name,str(self.root/self.name))
        return settings

    def accept(self):
        try:
            self.value = self.read()
        except (ValueError,OSError,TypeError,KeyError,GraphCompileError) as exc:
            QMessageBox.warning(self,"请检查监护规则",str(exc)[:1200])
            return
        super().accept()

def edit(controls):
    try:
        controls.canvas.require_idle()
        scene = controls.window.scene
        if scene is None or not controls.canvas.name:
            raise ValueError("请先打开工作流")
        graph = scene.serialize()
        dialog = Policy(controls,graph)
        if dialog.exec():
            controls.canvas.require_idle()
            if scene is not controls.window.scene or controls.canvas.name!=dialog.name or scene.serialize()!=graph:
                raise ValueError("画布已有变化，请核对后再应用")
            scene.workflow_settings = dialog.value
            if getattr(scene,"_dirty_callback",None):
                scene._dirty_callback()
    except (KeyError,TypeError,ValueError,OSError) as exc:
        QMessageBox.warning(controls.window,"运行监护器",str(exc))


def status_text(row):
    if row.get("status")=="waiting" and row.get("session_state")=="STOPPED":
        return "等待时已停止"
    return STATES.get(row["status"],"未知")


def summary(row):
    sections = [row["reason"],f"工作流　{row['name']}　版本 {row['source_revision'][:10]}",
                f"发生时间　{row['t_ms']/1000:.3f} 秒　　步骤 {row.get('node_id') or '—'}　　场景 {row.get('scene_id') or '未知'}"]
    if row.get("member_index"):
        sections.append(f"成员　#{row['member_index']}")
    if row.get("code"):
        sections += ["错误编号　"+row["code"],"建议　"+row.get("advice","")]
    for item in row["hits"]:
        sections.append(f"{NAMES.get(item['rule_id'],item['rule_id'])}　{item['value']} / {item['threshold']} {item['unit']}")
    progress = row.get("last_progress") or {}
    last = f"{progress['key']} {progress['value']}" if progress else "尚无记录"
    sections.append(f"上次进展　{last}　　检查点 {row.get('checkpoint_id') or '无'}")
    if row.get("call_stack"):
        sections.append("调用路径　"+" → ".join(row["call_stack"]))
    if row.get("sequence"):
        sections.append("最近场景　"+" → ".join(row["sequence"]))
    if row.get("hard_deadline"):
        sections.append("已到会话硬时限，未继续执行。")
    if row.get("pending_action"):
        sections.append("上一次外部操作的结果仍需确认。请勿直接重复。")
    if row.get("last_action"):
        sections.append("最近操作　"+row["last_action"].get("target",""))
    terminal = {"FAILED":"失败","STOPPED":"已停止","COMPLETED":"正常结束"}.get(row.get("session_state"))
    if terminal:
        sections.append("会话最终状态　"+terminal)
    sections += [f"响应　{cfg.RESPONSES.get(row['action'],'未知')}　尝试 {row['attempts']} 次　{status_text(row)}",
                 "验证　"+row.get("verification","无")+"　　画面　"+MEDIA.get(row.get("evidence"),"不可用"),
                 "异常编号　"+row["incident_id"]]
    return "\n".join(sections)

class Incidents(QDialog):
    def __init__(self,controls):
        super().__init__(controls.window)
        self.controls = controls
        self.setWindowTitle("异常记录与回放")
        self.resize(915,630)
        top = QVBoxLayout(self)
        top.setContentsMargins(16,16,16,16)
        top.setSpacing(10)
        row = QHBoxLayout()
        self.kind = choices({"":"全部规则",**INCIDENT_NAMES})
        self.state = choices({"":"全部状态",**STATES})
        self.when = choices({"":"全部日期","1":"今天","7":"最近七天","30":"最近三十天"})
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("工作流、录制编号或异常编号")
        for c in (self.kind,self.state,self.when):
            c.setMinimumContentsLength(9)
            row.addWidget(c)
        row.addWidget(self.search,1)
        top.addLayout(row)
        self.table = columns(["工作流","日期与时间","规则","节点","状态","回放"])
        for i,w in enumerate((164,164,74,110,118),1):
            self.table.setColumnWidth(i,w)
        top.addWidget(self.table,2)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText("选择异常，查看最后进展和处理结果。")
        top.addWidget(self.details,2)
        row = QHBoxLayout()
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        row.addWidget(self.info,1)
        self.stop = button("停止本轮",self.stop_current,row)
        self.play = button("定位回放",self.jump,row)
        button("关闭",self.close,row)
        top.addLayout(row)
        self.rows = []
        self.generation = -1
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.update_status)
        self.table.itemSelectionChanged.connect(self.select)
        self.table.doubleClicked.connect(lambda _:self.jump())
        for c in (self.kind,self.state,self.when):
            c.currentIndexChanged.connect(self.reload)
        self.search.textChanged.connect(self.reload)
        self.reload()

    def showEvent(self,event):
        super().showEvent(event)
        self.reload()
        self.timer.start()

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)

    def update_status(self):
        if self.generation!=self.controls.incidents.changed:
            self.reload()
        else:
            self.update_buttons()

    def current(self):
        n = self.table.currentRow()
        return self.rows[n] if 0<=n<len(self.rows) else None

    def reload(self):
        journal = self.controls.incidents
        self.generation = journal.changed
        current = (self.current() or {}).get("incident_id")
        days = int(self.when.currentData() or 0)
        start = (datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=days-1)).timestamp() if days else None
        params = dict(rule_id=self.kind.currentData(),status=self.state.currentData(),created_from=start,
                      library=self.controls.recordings.library,limit=200)
        reply = journal.query(**params)
        rows = reply["incidents"]
        if reply["next_cursor"]:
            rows += journal.query(**params,cursor=reply["next_cursor"])["incidents"]
        q = self.search.text().casefold().strip()
        self.rows = [r for r in rows if not q or any(q in str(r.get(k) or "").casefold()
                     for k in ("name","recording_id","session_id","incident_id"))]
        self.table.blockSignals(True)
        fill(self.table,[(r["name"],datetime.fromtimestamp(r["created_at"]).strftime("%Y-%m-%d %H:%M:%S"),
            INCIDENT_NAMES.get(r["rule_id"],r["rule_id"]),r.get("node_id") or "—",status_text(r),
            MEDIA.get(r.get("evidence"),"不可用")) for r in self.rows])
        if self.rows:
            self.table.selectRow(next((i for i,r in enumerate(self.rows) if r["incident_id"]==current),0))
        self.table.blockSignals(False)
        self.info.setText(reply["warning"] or (f"找到 {len(self.rows)} 条异常" if self.rows else "暂无符合条件的异常"))
        self.select()

    def update_buttons(self):
        row = self.current()
        session = self.controls.manager.session_by_id(row["session_id"]) if row else None
        self.stop.setEnabled(bool(session and session.is_active))
        self.play.setEnabled(bool(row and row.get("recording_id") and row.get("evidence")=="playback_available"))

    def select(self):
        row = self.current()
        self.details.setPlainText(summary(row) if row else "")
        self.update_buttons()

    def stop_current(self):
        row = self.current()
        if row:
            try:
                self.controls.stop(row["name"],row["session_id"])
            except ValueError as exc:
                self.info.setText(str(exc))

    def jump(self):
        row = self.current()
        if not row or not self.play.isEnabled():
            return
        try:
            self.controls.recordings.open_event(row["session_id"], row)
        except (ValueError,OSError,RuntimeError) as exc:
            self.reload()
            self.info.setText("回放不可用　"+str(exc)[:140])


def open_incidents(controls, session_id=None):
    if not hasattr(controls,"incident_panel"):
        controls.incident_panel = Incidents(controls)
    panel = controls.incident_panel
    if session_id is not None:
        for field in (panel.kind, panel.state, panel.when):
            field.setCurrentIndex(0)
        panel.search.setText(session_id)
        panel.reload()
    panel.show()
    panel.raise_()
