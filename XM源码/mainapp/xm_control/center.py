"""Modeless run center. Refreshes never select or mutate a canvas or capture a window."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout,
                               QHeaderView, QLabel, QPushButton, QSizePolicy, QTabBar, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from mainapp.script_engine import watchdog_rules
from . import documents
from .player import NAMES, clock
from .recording_panel import STATES as RECORDING
from .run_overview import control_run
from .watchdog_panel import MEDIA, STATES as INCIDENT, open_incidents

STATES = dict(RUNNING="运行中", COMPLETED="已完成", STOPPED="已停止", STOPPING="停止中",
              FAILED="失败", STARTING="启动中", VALIDATING="校验中", FINALIZING="收尾中")
WATCH = dict(disabled="未开启", watching="监护中", handling="处理中", paused="已暂停",
             ended="已结束", waiting="待接管")
TRIGGER = dict(idle="待命", inactive="未监听", disabled="未启用", outside_scope="范围外",
               candidate="确认中", clear="未命中", unavailable="不可用", stale_frame="画面过期",
               confirmed="已确认", observed="已观察", accepted="已触发", user_paused="用户暂停",
               self_suppressed="处理自身", cooldown="冷却中", limit="次数用尽", still_visible="仍可见",
               merged="已合并", higher_confirming="等待高优先级", lower_priority="低优先级")
TABS = (
    ("运行事件", ("时间", "事件", "节点路径", "详情", "耗时 ms", "录制"), "启动工作流后，这里会显示最近的运行事件。"),
    ("卡片耗时", ("路径", "卡片", "调用", "P95 ms", "平均 ms", "最长 ms", "错误"), "暂无卡片样本。请在运行性能中检查采集开关。"),
    ("触发与监护", ("类型", "规则", "状态", "条件", "响应", "次数"), "当前工作流没有配置触发器或监护规则。"),
    ("异常记录", ("时间", "节点路径", "规则", "状态", "回放"), "本次会话没有监护异常。可打开全部异常查看以前的记录。"),
)


def number(value):
    return "—" if value is None else f"{value:.2f}"


def rule_name(key):
    return watchdog_rules.RULES.get(key, (key,))[0]


def rows_for(tab, data):
    if tab == 0:
        for row in data.get("events", ()):
            kind = row["kind"]
            detail = STATES.get(row["state"], row["state"]) if kind == "state" else " · ".join(
                str(row[k]) for k in ("node_type", "scene_id", "trigger_id", "checkpoint_id") if row.get(k))
            if row.get("rule_id"):
                detail = rule_name(row["rule_id"])
            if kind in ("condition_evaluated", "recognition.end", "scene.sample") and row.get("matched") is not None:
                detail += " 命中" if row["matched"] else " 未命中"
            yield row["seq"], row, (clock(row["t_ms"] or 0), NAMES.get(kind, kind), row["node_id"] or "—",
                                    detail or "—", number(row.get("duration_ms")), "已关联" if row["recording_id"] else "—")
    elif tab == 1:
        for row in data.get("slow_nodes", ()):
            yield (row["node_id"], row["role"]), row, (
                row["node_id"], row["node_type"] or "—", row["calls"], number(row["p95_ms"]),
                number(row["avg_ms"]), number(row["max_ms"]), row["errors"])
    elif tab == 2:
        for row in data.get("triggers", ()):
            mode = {"observe":"仅观察", "handle":"处理后继续", "stop":"停止", "pause":"暂停"}.get(row["mode"], row["mode"])
            yield ("t",row["trigger_id"]), row, ("触发器", row["trigger_id"], TRIGGER.get(row["status"],row["status"]),
                                                  row["scene_id"], mode, row["count"])
        watch = data.get("watchdog", {})
        for i, row in enumerate(watch.get("rules", ())):
            key = row["rule_id"]
            unit = watchdog_rules.RULES[key][1]
            active = any(r["rule_id"] == key and r["status"] in ("waiting", "recovering", "pending")
                         for r in data.get("incidents", ()))
            status = WATCH[watch["state"]] if active or watch["state"] == "ended" else "已启用"
            yield ("w",i), row, ("监护", rule_name(key), status, str(row["threshold"]) + " " + unit,
                                 watchdog_rules.RESPONSES.get(row["response"], row["response"]), "—")
    else:
        for row in data.get("incidents", ()):
            yield row["incident_id"], row, (clock(row["t_ms"]), row.get("node_id") or "—", rule_name(row["rule_id"]),
                                            INCIDENT[row["status"]], MEDIA.get(row.get("evidence"), "不可用"))


def label(text="", style=""):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setObjectName(style)
    item.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return item


def button(row, text, fn, style=""):
    item = QPushButton(text)
    item.setAutoDefault(False)
    item.setObjectName(style)
    item.clicked.connect(lambda: fn())
    row.addWidget(item)
    return item


class RunCenter(QDialog):
    def __init__(self, controls):
        super().__init__(controls.window)
        self.controls = controls
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="xm-overview")
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.refresh)
        self.pending = None
        self.generation = 0
        self.data, self.rows, self.chosen = {}, [], None
        self.setWindowTitle("运行中心 · XM")
        self.resize(1010, 670)
        self.setMinimumSize(770, 515)
        self.setObjectName("runCenter")
        self.setStyleSheet("""
            QDialog#runCenter { background: #f5f7fa; color: #182837; }
            QLabel, QCheckBox { color: #24384b; background: transparent; }
            QLabel#title { font-size: 20px; font-weight: bold; }
            QLabel#sub { color: #52687b; font-size: 12px; }
            QLabel#stat { font-size: 18px; font-weight: bold; }
            QFrame#stats { border: 1px solid #dce4ea; border-radius: 7px; background: #ffffff; }
            QFrame#divider { background: #e2e9ee; border: none; }
            QComboBox, QPushButton { color: #253c50; background: white; border: 1px solid #cdd9e1;
                                      border-radius: 5px; padding: 5px 9px; min-height: 18px; }
            QComboBox { min-width: 94px; padding-right: 16px; }
            QPushButton:hover { border-color: #158075; background: #f1fbf9; }
            QPushButton:pressed { background: #d7eeea; }
            QPushButton#primary:enabled { color: white; background: #08766c; border-color: #08766c; }
            QPushButton#primary:hover { background: #095c57; }
            QPushButton#stop:enabled { color: #ad3542; border-color: #e5b9bd; }
            QPushButton#stop:hover { background: #fff3f2; }
            QPushButton:disabled, QComboBox:disabled { color: #94a1ae; background: #f1f4f7; border-color: #e1e7ec; }
            QTabBar::tab { padding: 7px 13px; color: #556b7f; border-bottom: 2px solid transparent; }
            QTabBar::tab:selected { color: #086c64; border-color: #08766c; font-weight: bold; }
            QTableWidget { border: 1px solid #dae4ec; border-radius: 4px; background: white;
                           alternate-background-color: #f8fafc; color: #21364b;
                           selection-background-color: #def2ef; selection-color: #094e4b; }
            QTableWidget::item { padding-left: 6px; padding-right: 6px; }
            QHeaderView::section { color: #475e73; padding: 7px; border: 0;
                                   background: #eaf0f5; font-weight: bold; }
            QLabel#empty { background: white; border: 1px solid #dce4ea; color: #536c80; border-radius: 5px; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 13)
        root.setSpacing(10)
        bar = QHBoxLayout()
        title = label("运行中心", "title")
        title.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        title.setMinimumWidth(100)
        bar.addWidget(title)
        self.picker = self.combo("选择运行会话")
        self.follow = QCheckBox("跟随最新")
        self.follow.setChecked(True)
        bar.addWidget(self.picker, 1)
        bar.addWidget(self.follow)
        self.period = QComboBox()
        for text, ms in (("近 10 秒", 10000), ("近 60 秒", 60000), ("本次运行", 0)):
            self.period.addItem(text, ms)
        self.period.setToolTip("统计窗口影响采集帧率和卡片耗时")
        bar.addWidget(self.period)
        root.addLayout(bar)
        box = QFrame()
        box.setObjectName("stats")
        stats = QHBoxLayout(box)
        stats.setContentsMargins(15, 12, 15, 12)
        stats.setSpacing(15)
        self.values = []
        for i, name in enumerate(("会话状态", "当前节点", "采集帧率", "监护异常")):
            if i:
                line = QFrame()
                line.setObjectName("divider")
                line.setFixedWidth(1)
                stats.addWidget(line)
            col = QVBoxLayout()
            col.setSpacing(3)
            value, extra = label("—", "stat"), label("—", "sub")
            self.values.append((value, extra))
            for item in (label(name, "sub"), value, extra):
                col.addWidget(item)
            stats.addLayout(col, 1)
        root.addWidget(box)
        self.progress = label()
        root.addWidget(self.progress)
        actions = QHBoxLayout()
        self.instances = self.combo("卡片执行前暂停，可选等待实例")
        actions.addWidget(self.instances, 1)
        self.commands = {}
        for key, text in (("pause","暂停"), ("resume","继续"), ("step_into","单步进入"),
                          ("step_over","跨过"), ("step_out","跳出"), ("stop","停止")):
            style = "stop" if key == "stop" else "primary" if key == "resume" else ""
            self.commands[key] = button(actions, text, partial(self.command, key), style)
        self.calls = button(actions, "调用栈与断点", self.show_calls)
        root.addLayout(actions)
        tabs = QHBoxLayout()
        self.tabs = QTabBar()
        self.tabs.setDrawBase(False)
        self.tabs.setUsesScrollButtons(False)
        self.tabs.setExpanding(False)
        self.tabs.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        for title, _, _ in TABS:
            self.tabs.addTab(title)
        tabs.addWidget(self.tabs)
        tabs.addStretch()
        self.perf = button(tabs, "运行性能", self.performance)
        button(tabs, "全部异常", lambda: open_incidents(controls, ""))
        button(tabs, "本地历史", lambda: controls.recordings.show_history())
        root.addLayout(tabs)
        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(31)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        root.addWidget(self.table, 1)
        self.empty = label("", "empty")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        root.addWidget(self.empty, 1)
        self.detail = label("", "sub")
        root.addWidget(self.detail)
        below = QHBoxLayout()
        self.media = label()
        below.addWidget(self.media, 1)
        self.locate = button(below, "定位画布", self.focus_node)
        self.play = button(below, "回放此刻", self.replay, "primary")
        self.history = button(below, "本次录制", self.show_history)
        root.addLayout(below)
        self.note = label("", "sub")
        self.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        root.addWidget(self.note)
        self.tabs.currentChanged.connect(self.change_tab)
        self.table.itemSelectionChanged.connect(self.choose)
        self.picker.activated.connect(self.pin)
        self.instances.currentIndexChanged.connect(self.update_buttons)
        self.follow.toggled.connect(self.reset)
        self.period.currentIndexChanged.connect(self.reset)
        self.change_tab()
        self.render({})

    @staticmethod
    def combo(placeholder):
        box = QComboBox()
        box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        box.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        box.setPlaceholderText(placeholder)
        return box

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start()
        self.refresh()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def shutdown(self):
        self.timer.stop()
        self.pool.shutdown(wait=False, cancel_futures=True)

    def pin(self):
        if self.follow.isChecked():
            self.follow.setChecked(False)
        else:
            self.reset()

    def reset(self):
        self.generation += 1
        self.chosen = None
        self.render({})
        self.refresh()

    def refresh(self):
        if not self.isVisible() or self.picker.view().isVisible() or self.instances.view().isVisible():
            return
        if any(btn.isDown() for btn in self.findChildren(QPushButton)):
            return
        if self.pending:
            if not self.pending.done():
                return
            job, self.pending = self.pending, None
            if self.generation == self.request:
                try:
                    self.render(job.result())
                except Exception as exc:
                    self.render({"sessions": self.controls.overview.available()})
                    self.message(str(exc))
        sid = "" if self.follow.isChecked() else self.picker.currentData()
        if sid is None:
            return
        self.request = self.generation
        self.pending = self.pool.submit(self.controls.overview.read, self.controls, sid, "",
                                        self.period.currentData(), 80)

    def message(self, text):
        self.note.setText(text)
        self.note.setToolTip(text)

    def stat(self, index, value, extra, color="#1c364d"):
        main, note = self.values[index]
        main.setStyleSheet("color: " + color)
        for item, text in ((main, value), (note, extra)):
            item.setText(text)
            item.setToolTip(text)

    def render(self, data):
        last = self.data
        self.data = data
        sid = data.get("session_id")
        if last.get("session_id") != sid:
            self.chosen = None
            self.message("选择一条事件可查看关联节点和录制。未开启录制时仍可查看运行统计。")
        if "sessions" in data:
            runs = data["sessions"]
            keys = [r["session_id"] for r in runs]
            if keys != [self.picker.itemData(i) for i in range(self.picker.count())]:
                self.picker.clear()
                for r in runs:
                    self.picker.addItem(f"{r['name']}   ·   {r['session_id'][:10]}", r["session_id"])
            self.picker.setCurrentIndex(self.picker.findData(sid) if sid else -1)
            self.picker.setToolTip((data.get("name", "") + "  " + (sid or "")).strip())
        debug = data.get("debug") or {}
        entries = debug.get("entries", [])
        ids = [e["invocation_id"] for e in entries]
        if ids != [self.instances.itemData(i) for i in range(self.instances.count())]:
            selected = self.instances.currentData()
            self.instances.blockSignals(True)
            self.instances.clear()
            for entry in entries:
                self.instances.addItem(f"{entry['name']}  ·  {entry['node_id']}  ·  实例 {entry['invocation_id']}",
                                       entry["invocation_id"])
            self.instances.setCurrentIndex(max(0, self.instances.findData(selected)))
            self.instances.blockSignals(False)
        self.instances.setEnabled(bool(entries))
        state = STATES.get(data.get("state"), "等待运行")
        manual = data.get("active") and data.get("needs_user")
        if manual:
            state = "待人工接管"
        elif data.get("active") and data.get("handler"):
            state = "触发器处理中"
        elif debug.get("paused"):
            state = "断点暂停" if entries else "等待暂停"
        version = data.get("revision") or ""
        if not data.get("current", True):
            state += " · 历史"
        self.stat(0, state, ("版本 " + version[:12]) if version else "选择或启动工作流",
                  "#ad4e1c" if manual or state == "失败" else "#08766c")
        nodes = data.get("nodes", [])
        paths = [str(r["node_id"]) for r in entries + nodes]
        self.stat(1, "、".join(paths) if paths else "—",
                  f"执行中 {len(nodes)}   等待 {len(entries)}   调用 {len(data.get('calls', []))}")
        metrics = data.get("metrics") or {}
        fps = metrics.get("fps")
        self.stat(2, number(fps) + " FPS" if fps is not None else "—",
                  (f"已采集 {metrics['unique_frames']} 帧" + (" · 部分样本" if metrics.get("truncated") else ""))
                  if metrics else "无采集数据" if data.get("statistics_enabled", True) else "统计已关闭")
        count = data.get("incident_count", 0)
        watch = data.get("watchdog", {}).get("state", "disabled")
        self.stat(3, f"{count} 次" if sid else "—", f"{WATCH.get(watch, watch)}   触发 {data.get('trigger_count', 0)} 次",
                  "#b44432" if count else "#1c364d")
        progress = "    ".join(f"{k} {v}" for k, v in data.get("progress", {}).items())
        text = (f"进度    {progress or '暂无'}      ·      检查点    {data.get('checkpoint_id') or '—'}"
                f"      ·      场景    {data.get('scene_id') or '—'}")
        if manual:
            text = "请核查现场并停止本次任务。    " + text
        self.progress.setText(text)
        self.progress.setToolTip(text)
        rec = data.get("recording")
        if rec:
            first = rec["first_frame_ms"]
            first_text = f"首帧 {first:.0f} ms" if first is not None else "等待首帧" if rec["active"] else "未采到画面"
            media = f"{RECORDING.get(rec['status'], rec['status'])}    {first_text}    采样 {rec['samples']}    缺帧 {rec['dropped_frames']}"
        else:
            media = "可按会话查找本地录制" if sid else "本地历史可查看以前的录制"
        self.media.setText(media)
        self.media.setToolTip(media)
        self.fill()

    def change_tab(self):
        self.chosen = None
        tab = self.tabs.currentIndex()
        columns = TABS[tab][1]
        self.table.setColumnCount(len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.fill()

    def fill(self):
        tab = self.tabs.currentIndex()
        rows = list(rows_for(tab, self.data))
        if rows != self.rows:
            self.rows = rows
            self.table.blockSignals(True)
            self.table.setUpdatesEnabled(False)
            try:
                self.table.setRowCount(len(rows))
                index = None
                for i, (key, _, values) in enumerate(rows):
                    if key == self.chosen:
                        index = i
                    for j, value in enumerate(values):
                        cell = self.table.item(i, j)
                        if not cell:
                            cell = QTableWidgetItem()
                            self.table.setItem(i, j, cell)
                        if cell.text() != str(value):
                            cell.setText(str(value))
                            cell.setToolTip(str(value))
                if index is None:
                    self.table.clearSelection()
                    self.table.setCurrentCell(-1, -1)
                    self.chosen = None
                else:
                    self.table.selectRow(index)
            finally:
                self.table.blockSignals(False)
                self.table.setUpdatesEnabled(True)
        self.empty.setText(TABS[tab][2])
        self.empty.setVisible(not rows)
        self.table.setVisible(bool(rows))
        self.update_buttons()

    def choose(self):
        i = self.table.currentRow()
        self.chosen = self.rows[i][0] if 0 <= i < len(self.rows) and self.table.selectedItems() else None
        self.update_buttons()

    def row(self):
        i = self.table.currentRow()
        if 0 <= i < len(self.rows) and self.rows[i][0] == self.chosen:
            return self.rows[i][1]
        return {}

    def update_buttons(self):
        data, row = self.data, self.row()
        sid = data.get("session_id")
        debug = data.get("debug") or {}
        enabled = bool(data.get("active") and debug and not data.get("needs_user"))
        instance = self.instances.currentData()
        key = next((e["node_id"] for e in debug.get("entries", []) if instance == e["invocation_id"]), "")
        self.commands["stop"].setEnabled(bool(data.get("active") and data.get("state") not in ("STOPPING", "FINALIZING")))
        self.commands["pause"].setEnabled(enabled and not debug.get("paused"))
        self.commands["resume"].setEnabled(enabled and bool(debug.get("paused")))
        for name in ("step_into", "step_over", "step_out"):
            self.commands[name].setEnabled(bool(enabled and key and (name != "step_out" or "/" in key)))
        self.calls.setEnabled(bool(data.get("current")))
        self.history.setEnabled(bool(sid))
        node = str(row.get("node_id") or key)
        self.locate.setEnabled(bool(sid and node.partition("/")[0].isdecimal()))
        rec = data.get("recording") or {}
        writing = rec.get("active") and rec.get("recording_id") == row.get("recording_id")
        self.play.setEnabled(bool(sid and not writing and row.get("recording_id") and row.get("t_ms") is not None))
        self.play.setToolTip("录制封存后可回放" if writing else "定位所选事件的录制时间")
        tab = self.tabs.currentIndex()
        hint = (f"最近 {len(self.rows)} 条关键事件，按时间倒序显示", "按 P95 从高到低，含主动等待，最多显示 20 项",
                "触发次数按本次运行累计", "仅显示本次运行的最近 20 条监护异常")[tab]
        if row:
            hint = "   ·   ".join(self.table.item(self.table.currentRow(), j).text()
                                  for j in range(self.table.columnCount()))
        self.detail.setText(hint)
        self.detail.setToolTip(hint)

    def command(self, action):
        try:
            control_run(self.controls.manager, self.data.get("session_id"), action, self.instances.currentData())
            self.message({"stop":"已请求停止本次运行。", "pause":"将在下一张卡片执行前暂停。",
                          "resume":"已继续本次运行。"}.get(action, "已请求单步执行。"))
            self.generation += 1
            self.refresh()
        except ValueError as exc:
            self.message(str(exc))

    def show_calls(self):
        from .call_panel import open_calls
        try:
            open_calls(self.controls, self.data["session_id"])
        except ValueError as exc:
            self.message(str(exc))

    def performance(self):
        try:
            sid = self.data.get("session_id")
            if sid and self.data.get("statistics_enabled"):
                self.controls.show_performance(sid, self.period.currentData())
            else:
                self.controls.show_performance()
        except ValueError as exc:
            self.message(str(exc))

    def show_history(self):
        try:
            self.controls.recordings.show_history(self.data["session_id"])
        except (OSError, ValueError) as exc:
            self.message(str(exc))

    def replay(self):
        try:
            self.controls.recordings.open_event(self.data["session_id"], self.row())
            self.message("已打开只读回放。请核对事件编号和证据标识。")
        except (ValueError, OSError, RuntimeError, KeyError) as exc:
            self.message("无法定位回放，请核对本次录制。  " + str(exc)[:130])

    def focus_node(self):
        data = self.data
        row = self.row()
        node = row.get("node_id")
        if not node:
            debug = data.get("debug") or {}
            node = next((r["node_id"] for r in debug.get("entries", [])
                         if r["invocation_id"] == self.instances.currentData()), "")
        try:
            root = str(node).partition("/")[0]
            if not root.isdecimal():
                raise ValueError("该节点不在根画布，请从调用栈或录制中查看。")
            canvas = self.controls.canvas
            if canvas.name != data["name"]:
                raise ValueError("请先打开相同名称的工作流，当前画布保持不变。")
            current = canvas.snapshot(False)
            revision = data.get("revision")
            if current["dirty"] or not revision or (current["revision"] != revision and
                                                    documents.fingerprint(canvas.graph()) != revision):
                raise ValueError("当前画布与运行版本不一致，请通过本次录制查看当时的节点。")
            canvas.focus(data["name"], [int(root)])
            self.message(f"已选中根图调用卡 {root}，完整路径 {node}。" if "/" in str(node) else f"已选中节点 {root}。")
        except (ValueError, OSError, RuntimeError) as exc:
            self.message(str(exc))
