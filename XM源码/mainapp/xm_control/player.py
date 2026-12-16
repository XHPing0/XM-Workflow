"""Read-only playback for .xmr. Rendering is asynchronous and keeps only one decoded frame."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor
import json
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QScrollArea, QSlider, QSplitter, QTabWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

from .timeline import recording_frame, track_index

TRACKS = {
    "video": ("画面", "#4384df"), "recognition": ("识别", "#249686"),
    "workflow": ("工作流", "#7e6ec8"), "action": ("动作", "#c28125"),
    "mouse": ("鼠标", "#c67044"), "keyboard": ("按键", "#df664f"),
    "audio": ("讲解", "#258eae"), "transcript": ("字幕", "#3798ad"),
    "performance": ("性能", "#879bb3"), "trigger": ("触发", "#ad659b"),
    "marker": ("标记", "#9569c8"), "incident": ("异常", "#d95353"),
    "gap": ("缺帧", "#dc8941"),
}
NAMES = {"diagnostic.release":"输入释放失败", "diagnostic.fallback":"已切换备用方式", "frame":"取帧", "recognition.end":"识别完成", "node_started":"开始执行",
         "node_finished":"执行结束", "condition_evaluated":"条件判断", "state":"运行状态",
         "node_elapsed":"节点耗时", "edge_traversed":"分支", "node_failed":"执行失败",
         "action.end":"动作已发送", "manual":"手动标记", "combination.sample":"组合判断",
         "scene.enter":"选中场景", "scene.sample":"场景判断", "scene.end":"场景结束",
         "subtitle":"讲解字幕", "microphone_unavailable":"麦克风不可用", "stability.sample":"稳定判定",
         "click":"点击", "drag":"拖动", "key":"手动按键", "move":"移动", "marker":"重点",
         "call.start":"调用子流程","call.end":"调用结束","call.state":"子流程状态","call.timeout":"调用超时",
         "call.return":"子流程返回","workflow.timeout":"会话超时","progress":"记录进度",
         "action.dropped":"动作已撤销","supervision.manual":"人工接管",
         "watchdog.incident":"监护异常","watchdog.updated":"更新异常","watchdog.waiting":"等待接管",
         "watchdog.verified":"恢复已验证","watchdog.recovery":"尝试恢复","watchdog.resolved":"响应完成",
         "watchdog.cancelled":"恢复已取消","trigger.listening":"开始监听","trigger.candidate":"候选触发",
         "trigger.confirmed":"触发已确认","trigger.dropped":"未选中","trigger.queued":"接管排队",
         "trigger.accepted":"触发已接受","trigger.takeover":"开始接管","trigger.resumed":"验证后继续",
         "trigger.manual":"人工接管","trigger.cancelled":"接管已取消","trigger.stop":"触发停止",
         "trigger.clear":"条件消失","trigger.stale_frame":"触发帧过期","trigger.unavailable":"监听不可用",
         "stability.end":"等待结束","stability.baseline":"建立基线","stability.rebound":"更新基线",
         "stability.no_change":"尚未变化","stability.changed":"画面已变化","stability.passed":"条件满足",
         "stability.confirming":"稳定确认","stability.reset":"重置确认","stability.duplicate":"重复帧",
         "stability.invalid":"无效帧","stability.paused":"暂停采样","stability.visible":"目标可见",
         "stability.not_seen":"尚未出现","stability.waiting_target":"等待目标","stability.unstable":"未稳定",
         "stability.target_timeout":"等待超时","stability.no_target_change":"目标未变化"}


def event_title(row):
    if row["track"]=="incident" and row["kind"]=="watchdog.incident":
        return "异常标记"
    return NAMES.get(row["kind"],row["kind"])


def clock(ms):
    ms = max(0, round(ms))
    return f"{ms//60000:02d}:{ms//1000%60:02d}.{ms%1000:03d}"


def nearest(values, target):
    if not values:
        return None
    i = bisect_left(values, target)
    if i == len(values) or i > 0 and target-values[i-1] <= values[i]-target:
        return i-1
    return i


def describe(row, spec):
    data = dict(row.get("details", {}))
    title = event_title(row)
    lines = [f"{title}　{clock(row['t_ms'])}"]
    if data.get("code"):
        from mainapp.script_engine.diagnostics import describe as describe_diagnostic
        lines.append(describe_diagnostic(data))
    if row.get("node_id"):
        lines.append(f"节点 {row['node_id']}　{spec['type'] if spec else '历史卡片缺失'}"
                     f"　执行编号 {row.get('invocation_id') or '—'}")
    if row.get("frame_id") is not None:
        lines.append(f"帧 {row['frame_id']}　采集流 {str(row.get('stream_id') or '')[:12]}")
    if data.get("matched") is not None:
        lines.append("判断　" + ("命中" if data["matched"] else "未命中"))
    if data.get("score") is not None or data.get("threshold") is not None:
        lines.append(f"得分 {data.get('score', '—')}　阈值 {data.get('threshold', '—')}")
    if data.get("frame_origin")=="context":
        lines.append("关联画面仅供参考。请选中识别事件查看原图。")
    if row.get("incident_id"):
        lines.append("异常编号　"+str(row["incident_id"]))
    if data.get("pending_action"):
        lines.append("上次操作结果待确认，请勿直接重复。")
    for key, label in (("trigger_id","触发器"),("scene_id","场景"),("checkpoint_id","检查点"),
                       ("attempts","恢复尝试"),("verification","验证"),("output_port","出口"),
                       ("roi","识别范围"),("box","命中框"),("click_point","动作位置"),
                       ("point","中心点"),("ocr_length","OCR 字符数"),("duration_ms","耗时 ms"),
                       ("source_port","出口"),("target_node","下一节点"),("reason","原因")):
        if data.get(key) is not None:
            lines.append(label+"　"+str(data[key]))
    if row.get("gesture"):
        step = row["gesture"]
        lines.append(str(step.get("button",step.get("key","移动")))+"　"+str(step.get("point","")))
    if spec and spec.get("params"):
        lines.append("\n历史卡片参数")
        lines.extend(f"{key}　{value}" for key, value in spec["params"].items())
    lines.append("\n事件数据\n" + json.dumps(row, indent=2, ensure_ascii=False))
    return "\n".join(lines)


def push(layout, title, handler):
    b = QPushButton(title)
    b.setAutoDefault(False)
    b.clicked.connect(lambda: handler())
    layout.addWidget(b)
    return b


class Strip(QWidget):
    seek = Signal(float)

    def __init__(self):
        super().__init__()
        self.points = {}
        self.start = self.position = 0
        self.duration = 1
        self.setCursor(Qt.PointingHandCursor)

    def load(self, start, end, frames, events, audio=()):
        self.start, self.duration = start, max(1, end-start)
        by_track = {"video": frames}
        if audio:
            by_track["audio"] = audio
        for event in events:
            by_track.setdefault(event["track"], []).append(event["t_ms"])
        self.points = {name: {int(4000*(t-start)/self.duration) for t in by_track[name]}
                       for name in TRACKS if name in by_track}
        self.setFixedHeight(len(self.points)*17 + 8)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            length = max(1, self.width()-70)
            for i, (track, marks) in enumerate(self.points.items()):
                name, color = TRACKS[track]
                y = 4+i*17
                painter.setPen(self.palette().text().color())
                painter.drawText(0, y, 60, 15, Qt.AlignVCenter, name)
                painter.fillRect(62, y+3, length, 10, QColor(125,145,165,38))
                painter.setPen(QPen(QColor(color), 2))
                for val in marks:
                    x = 62+int(val*length/4000)
                    painter.drawLine(x, y+4, x, y+12)
            x = 62+int((self.position-self.start)*length/self.duration)
            painter.setPen(QPen(self.palette().text().color(), 2))
            painter.drawLine(x, 0, x, self.height())
        finally:
            painter.end()

    def mousePressEvent(self, event):
        self.seek.emit(self.start+self.duration * max(0, min(1, (event.position().x()-62)/max(1, self.width()-70))))


class Player(QDialog):
    def __init__(self, parent, library, key):
        super().__init__(parent)
        self.library, self.key = library, key
        self.setWindowTitle("画面回放 · 只读历史")
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.resize(1170, 760)
        self.setStyleSheet("QPushButton { padding: 4px 8px } QToolTip { padding: 5px }")
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="xm-review")
        self.loader = self.pool.submit(track_index, library, key)
        self.ticker = QTimer(self)
        self.ticker.timeout.connect(self.tick)
        self.ticker.start(25)
        self.started = self.picture = self.pending = self.want = self.previous = None
        self.info, self.frames, self.times, self.rows = {}, [], [], []
        self.initial_incident = None
        self.selection = self.active_index = None
        self.position = self.first = self.last = 0
        top = QVBoxLayout(self)
        top.setContentsMargins(14, 14, 14, 14)
        top.setSpacing(10)
        self.heading = QLabel("正在打开索引…")
        self.heading.setTextFormat(Qt.PlainText)
        self.heading.setWordWrap(True)
        top.addWidget(self.heading)
        split = QSplitter()
        top.addWidget(split, 1)
        left = QWidget()
        display = QVBoxLayout(left)
        display.setContentsMargins(0, 0, 8, 0)
        self.image = QLabel("等待画面")
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setStyleSheet("background:#151c26;color:#eef4fb")
        self.scroll = QScrollArea()
        self.scroll.setStyleSheet("QScrollArea {background:#151c26;border:0}")
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(self.image)
        display.addWidget(self.scroll, 1)
        self.caption = QLabel()
        self.caption.setTextFormat(Qt.PlainText)
        self.caption.setWordWrap(True)
        display.addWidget(self.caption)
        split.addWidget(left)
        right = QWidget()
        controls = QVBoxLayout(right)
        controls.setContentsMargins(8,0,0,0)
        filters = QHBoxLayout()
        self.track = QComboBox()
        self.track.addItem("全部事件", "")
        for key_name, (title, _) in TRACKS.items():
            if key_name != "video":
                self.track.addItem(title, key_name)
        self.node = QLineEdit()
        self.node.setPlaceholderText("节点路径，如 2、5/2 或 2#1")
        self.track.currentIndexChanged.connect(self.filter_events)
        self.node.textChanged.connect(self.filter_events)
        filters.addWidget(self.track)
        filters.addWidget(self.node)
        controls.addLayout(filters)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["时间", "事件", "节点", "执行编号"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self.event_selected)
        controls.addWidget(self.table, 3)
        pages = QHBoxLayout()
        push(pages, "上一页", lambda: self.page(-1))
        self.page_info = QLabel()
        pages.addWidget(self.page_info, 1)
        push(pages, "下一页", lambda: self.page(1))
        controls.addLayout(pages)
        tabs = self.details_tabs = QTabWidget()
        self.details, self.graph = QPlainTextEdit(), QPlainTextEdit()
        for panel, title in ((self.details, "本次执行"), (self.graph, "历史工作流")):
            panel.setReadOnly(True)
            tabs.addTab(panel, title)
        controls.addWidget(tabs, 2)
        split.addWidget(right)
        split.setSizes([710, 420])
        self.strip = Strip()
        self.strip.seek.connect(self.seek)
        top.addWidget(self.strip)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.sliderMoved.connect(lambda n: self.seek(self.first+n))
        self.slider.valueChanged.connect(lambda n: self.seek(self.first+n))
        top.addWidget(self.slider)
        bar = QHBoxLayout()
        self.play = push(bar, "播放", self.toggle)
        self.speed = QComboBox()
        self.speed.addItems(["0.5×","1×","2×","4×"])
        self.speed.setCurrentIndex(1)
        self.speed.currentIndexChanged.connect(self.rate)
        bar.addWidget(self.speed)
        for label, fn in (("帧", self.step), ("节点", self.jump_node), ("异常", self.jump_incident)):
            push(bar, "上"+label, lambda f=fn: f(-1))
            push(bar, "下"+label, lambda f=fn: f(1))
        self.time = QLabel("00:00.000")
        bar.addWidget(self.time, 1)
        self.native = QCheckBox("原尺寸")
        self.overlay = QCheckBox("标注")
        self.evidence = QCheckBox("识别原图")
        self.native.toggled.connect(self.render)
        self.overlay.toggled.connect(self.view)
        self.evidence.toggled.connect(self.view)
        for option in (self.native, self.overlay, self.evidence):
            bar.addWidget(option)
        top.addLayout(bar)
        self.filtered = []
        self.offset = 0
        self.table.cellDoubleClicked.connect(self.by_node)
        from .narration import Playback
        self.voice = Playback()
        self.finished.connect(self.shutdown)
        self.listen = QCheckBox("讲解")
        self.listen.setEnabled(False)
        self.listen.toggled.connect(self.voice_sync)
        bar.addWidget(self.listen)
        self.subtitles = QLabel()
        self.subtitles.setAlignment(Qt.AlignCenter)
        self.subtitles.setTextFormat(Qt.PlainText)
        self.subtitles.setWordWrap(True)
        display.insertWidget(1,self.subtitles)
        self.subtitles.hide()
        self.cues = []
        self.controls = bar
        self.setEnabled(False)

    def tick(self):
        if self.voice.error and self.listen.isChecked():
            self.listen.setChecked(False)
            self.heading.setText(self.voice.error)
        if self.loader:
            if self.loader.done():
                future, self.loader = self.loader, None
                try:
                    self.loaded(*future.result())
                except Exception as exc:
                    self.heading.setText("无法读取历史记录　" + str(exc)[:240])
            return
        if self.started is not None:
            position = self.base+(time.monotonic()-self.started)*1000*(.5,1,2,4)[self.speed.currentIndex()]
            self.seek(position, keep=True)
            if self.position >= self.last:
                self.pause()
        if self.pending and self.pending.done():
            future, self.pending = self.pending, None
            try:
                image, data = future.result()
                if self.want and (self.fetching == self.want or
                                  self.started is not None and self.fetching["source"] == "playback"):
                    self.picture = QPixmap.fromImage(image)
                    mode = "原始证据" if data["source"] == "evidence" else "回放"
                    delta = "" if data["exact"] else f"　就近显示，偏差 {data['delta_ms']:+.1f} ms"
                    self.caption.setText(f"{mode}　帧 {data['frame_id']}　{clock(data['actual_ms'])}{delta}")
                    self.render()
            except Exception as exc:
                self.picture = None
                self.image.clear()
                reason = getattr(exc, "data", {}).get("reason", "")
                self.caption.setText("画面缺失　" + str(reason or exc)[:160])
                self.render()
        if self.want and self.previous != self.want and self.pending is None:
            self.previous = self.fetching = self.want
            self.pending = self.pool.submit(recording_frame, self.library, self.key, **self.want)

    def loaded(self, info, frames, events, snapshot, truncated):
        self.info, self.frames, self.rows, self.snapshot = info, frames, events, snapshot
        self.alerts = {r["incident_id"]:r for r in self.rows if r.get("incident_id") and
                       r["kind"]=="watchdog.incident" and r["track"]=="workflow"}
        self.times = [x[0] for x in frames]
        self.listen.setEnabled(bool(info.get("audio")))
        self.cues = info.get("cues") or [r["subtitles"] for r in self.rows if r.get("subtitles")]
        self.cue_times = [r["start_ms"] for r in self.cues]
        self.first = min([info["start_ms"]] + [r["t_ms"] for r in self.rows[:1]])
        self.last = max(info["end_ms"], self.times[-1] if self.times else 0)
        self.strip.load(self.first, self.last, self.times, self.rows, info.get("audio_marks"))
        self.slider.setRange(0, min(2147483647, round(self.last - self.first)))
        flags = "　".join(name for name, value in (("已遮挡", info.get("redacted")),
            ("片段截短", info.get("truncated")), ("显示前 5 万条事件及近期异常",truncated),
            ("部分可用",info["status"] != "ready")) if value)
        self.heading.setText(f"只读回放　{info['name']}　　版本 {info['source_revision'][:10]}　　"
                             f"{len(frames)} 帧　缺帧 {info['dropped_frames']}　标记 {info['incidents']}　{flags}")
        self.graph.setPlainText(json.dumps(snapshot, indent=2, ensure_ascii=False))
        self.setEnabled(True)
        self.filter_events()
        if self.initial_incident is not None:
            self.seek_event(self.initial_incident)
        else:
            self.seek(self.first)

    def seek_incident(self,record):
        self.seek_event(record)

    def seek_event(self, record):
        if not self.info:
            self.initial_incident = record
            return
        self.initial_incident = None
        self.pause()
        if record.get("session_id") and self.info.get("session_id") != record["session_id"]:
            self.details.setPlainText("会话编号与录制不符，已取消定位。")
            return
        self.evidence.setChecked(False)
        seq = record.get("event_seq", record.get("seq"))
        if record.get("incident_id"):
            entry = self.alerts.get(record["incident_id"])
        else:
            entry = next((row for row in self.rows if row.get("seq") == seq), None)
        if entry and seq is not None and entry.get("seq") == seq:
            self.reveal(entry)
        else:
            self.seek(record["t_ms"])
            self.details_tabs.setCurrentIndex(0)
            self.details.setPlainText("原事件未保留，已定位到相邻时间。附近画面不能证明当时的判断。")

    def by_node(self, index, column):
        node = self.filtered[index + self.offset].get("node_id")
        if node:
            self.node.setText(str(node))

    def filter_events(self):
        key = self.node.text().strip()
        track = self.track.currentData()
        self.filtered = [r for r in self.rows if (not key or str(r.get("node_id")) == key) and
                         (not track or track == r["track"])]
        self.offset = 0
        self.page(0)

    def page(self, step):
        self.offset = max(0, min(self.offset+step*200, max(0, (len(self.filtered)-1)//200*200)))
        self.table.blockSignals(True)
        self.table.clearSelection()
        records = self.filtered[self.offset:self.offset+200]
        self.table.setRowCount(len(records))
        for i, row in enumerate(records):
            for j, value in enumerate((clock(row["t_ms"]), event_title(row),
                                       row.get("node_id"), row.get("invocation_id"))):
                item = QTableWidgetItem(str(value if value is not None else ""))
                item.setToolTip(item.text())
                self.table.setItem(i,j,item)
        self.table.blockSignals(False)
        self.table.resizeColumnsToContents()
        from PySide6.QtWidgets import QHeaderView
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        start = self.offset + 1 if records else 0
        self.page_info.setText(f"{start}–{self.offset+len(records)} / {len(self.filtered)}")

    def event_selected(self):
        index = self.table.currentRow() + self.offset
        if self.table.currentRow() >= 0 and index < len(self.filtered):
            self.select(self.filtered[index])

    def reveal(self,row):
        # A direct jump may cross pages or target a row hidden by a previous filter.
        if row not in self.filtered:
            self.track.blockSignals(True)
            self.node.blockSignals(True)
            self.track.setCurrentIndex(0)
            self.node.clear()
            self.track.blockSignals(False)
            self.node.blockSignals(False)
            self.filter_events()
        index = self.filtered.index(row)
        if self.offset!=index//200*200:
            self.offset = index//200*200
            self.page(0)
        local = index-self.offset
        self.table.blockSignals(True)
        try:
            self.table.setCurrentCell(local,0)
            self.table.selectRow(local)
            self.table.scrollToItem(self.table.item(local,0),QAbstractItemView.PositionAtCenter)
        finally:
            self.table.blockSignals(False)
        self.details_tabs.setCurrentIndex(0)
        self.select(row)

    def select(self, row):
        self.pause()
        self.selection = row
        number = str(row.get("node_id", "")).split("#")[0]
        spec = next((n for n in self.snapshot.get("nodes", []) if str(n.get("id")) == number), None)
        self.details.setPlainText(describe(row, spec))
        self.seek(row["t_ms"], keep=True, selected=True)

    def step(self, delta):
        if self.times:
            index = bisect_right(self.times, self.position) if delta > 0 else bisect_left(self.times, self.position)-1
            self.seek(self.times[min(len(self.times)-1, max(0, index))])

    def jump(self, delta, pred):
        rows = self.rows if delta > 0 else reversed(self.rows)
        current = (self.position, self.selection["row_id"] if self.selection else
                   (-1 if delta > 0 else 2**63))
        for row in rows:
            key = (row["t_ms"], row["row_id"])
            if pred(row) and (key > current if delta > 0 else key < current):
                self.reveal(row)
                break

    def jump_node(self, delta):
        self.jump(delta, lambda row: row["kind"] == "node_started")

    def jump_incident(self, delta):
        self.jump(delta, lambda row: (row["track"]=="incident" and row.get("incident_id") not in self.alerts)
                  or (row.get("incident_id") in self.alerts and self.alerts[row["incident_id"]] is row))

    def seek(self, value, keep=False, selected=False):
        if not keep:
            self.pause()
        if not selected:
            self.selection = None
        self.position = min(self.last, max(self.first, value))
        self.strip.position = self.position
        if self.cues:
            index = bisect_right(self.cue_times, self.position)-1
            text = (self.cues[index]["text"] if index >= 0 and self.position < self.cues[index]["end_ms"] else "")
            self.subtitles.setText(text)
            self.subtitles.setVisible(bool(text))
        self.strip.update()
        self.time.setText(clock(self.position)+" / "+clock(self.last))
        self.slider.blockSignals(True)
        self.slider.setValue(round(self.position-self.first))
        self.slider.blockSignals(False)
        self.view()

    def view(self):
        if self.evidence.isChecked() and (not self.selection or self.selection.get("seq") is None):
            self.clear_image("请在事件列表选择有帧引用的识别事件")
            return
        source = "evidence" if self.evidence.isChecked() else "playback"
        if self.selection and self.selection.get("seq") is not None:
            selector = dict(event_seq=self.selection["seq"])
        else:
            index = nearest(self.times, self.position)
            if index is None:
                self.clear_image("没有可用的回放画面")
                return
            selector = dict(t_ms=self.times[index] if self.started is not None else self.position)
        target = dict(source=source, overlay=self.overlay.isChecked(), **selector)
        if self.want != target and (source == "evidence" or self.want and self.want["source"] == "evidence"):
            self.picture = None
            self.image.clear()
            self.caption.setText("读取中…")
        self.want = target

    def clear_image(self, reason):
        self.previous = self.want = self.picture = None
        self.image.clear()
        self.caption.setText(reason)
        self.render()

    def render(self):
        size = self.scroll.viewport().size()
        if self.picture is None:
            self.image.resize(size)
            return
        pixmap = self.picture if self.native.isChecked() else self.picture.scaled(
            size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image.setPixmap(pixmap)
        self.image.resize(pixmap.size())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "scroll"):
            self.render()

    def voice_sync(self):
        self.voice.stop()
        if self.started is not None and self.listen.isChecked():
            self.voice.start(self.library, self.key, self.position, self.last, (.5,1,2,4)[self.speed.currentIndex()])

    def pause(self):
        self.voice.stop()
        self.started = None
        self.play.setText("播放")

    def toggle(self):
        if self.started is not None:
            self.pause()
            return
        if self.position >= self.last:
            self.seek(self.first)
        self.evidence.setChecked(False)
        self.started, self.base = time.monotonic(), self.position
        self.play.setText("暂停")
        self.voice_sync()

    def rate(self):
        if self.started is not None:
            self.started, self.base = time.monotonic(), self.position
            self.voice_sync()

    def shutdown(self):
        self.voice.stop()
        self.ticker.stop()
        self.pool.shutdown(wait=False, cancel_futures=True)
