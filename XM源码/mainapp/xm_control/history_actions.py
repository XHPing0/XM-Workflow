"""UI for individual history grants, filtering, playback and local clip selection."""
from __future__ import annotations

from datetime import datetime, timedelta
import math
from threading import Event

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressDialog, QPushButton)

from .clips import export_clip
from .player import Player, push


class HistoryActions:
    def __init__(self, panel, service, layout):
        self.panel, self.service = panel, service
        self.key = None
        self.job = None
        self.players = {}
        self.query, self.version = QLineEdit(), QLineEdit()
        self.query.setPlaceholderText("工作流名称")
        self.query.setToolTip("输入工作流名称的一部分，按回车查找对应录像。")
        self.version.setPlaceholderText("版本摘要前缀")
        self.version.setToolTip("同一个工作流改过多次时，可填版本标识开头的几位来区分。\n不知道版本标识就留空。")
        self.period = QComboBox()
        self.period.addItems(["全部时间","今天","最近 7 天","最近 30 天"])
        self.period.setToolTip("按开始录制的时间查找，选好后点「筛选」。")
        self.session = QCheckBox()
        self.session.hide()
        self.session_id = ""
        self.session.toggled.connect(self.search)
        self.incidents = QCheckBox("只看异常")
        self.incidents.setToolTip("只列出带标记的录像，包括自动标记的异常和手动标记的片段。")
        row = QHBoxLayout()
        for item in (self.session, self.query, self.version, self.period, self.incidents):
            row.addWidget(item)
        layout.insertLayout(1, row)
        push(row, "筛选", self.search).setToolTip("只显示符合上面条件的录像，其他录像仍保留在电脑上。")
        self.query.returnPressed.connect(self.search)
        self.version.returnPressed.connect(self.search)
        group = QHBoxLayout()
        self.open = push(group, "打开回放", self.play)
        self.open.setToolTip("查看选中录像的画面和事件。也可以双击列表中的录像。")
        self.words = push(group, "讲解字幕", self.subtitles)
        self.words.setToolTip("为选中的录像查看或编辑讲解字幕。")
        self.export = push(group, "导出片段", self.local_export)
        self.export.setToolTip("截取一段录像，另存为受保护的 XM 回放文件。原录像保持不变。")
        group.addStretch()
        self.read = QCheckBox("允许 MCP 读取画面、字幕和详情")
        self.write = QCheckBox("允许 MCP 导出所选记录")
        for scope, switch in (("image",self.read), ("export",self.write)):
            switch.toggled.connect(lambda on, s=scope: self.grant(s, on))
            group.addWidget(switch)
            permission = "查看这条录像的画面、字幕和详情" if scope == "image" else "从这条录像导出片段"
            switch.setToolTip(f"允许通过 MCP 连接的外部助手{permission}。\n仅对所选记录有效，取消勾选、退出或断开连接后授权失效。")
        layout.addLayout(group)
        panel.table.itemSelectionChanged.connect(self.select)
        panel.table.cellDoubleClicked.connect(lambda *_: self.play())
        self.select()
        self.timer = QTimer(panel)
        self.timer.timeout.connect(self.check_job)
        self.timer.setInterval(150)

    def filter_session(self, session_id):
        self.panel.offset = 0
        self.session_id = session_id
        self.session.blockSignals(True)
        self.session.setText("会话 " + session_id[:8])
        self.session.setToolTip("只显示这一次运行的录像。取消勾选可查看其他运行。\n运行编号 " + session_id)
        self.session.setChecked(bool(session_id))
        self.session.setVisible(bool(session_id))
        self.session.blockSignals(False)
        self.query.clear()
        self.version.clear()
        self.period.setCurrentIndex(0)
        self.incidents.setChecked(False)

    def filters(self):
        days = (None, 0, 7, 30)[self.period.currentIndex()]
        since = None
        if days is not None:
            now = datetime.now()
            since = (datetime(now.year,now.month,now.day) if days == 0 else now - timedelta(days=days)).timestamp()
        return dict(session_id=self.session_id if self.session.isChecked() else None,
                    query=self.query.text().strip(), source_revision=self.version.text().strip(),
                    created_from=since, has_incident=True if self.incidents.isChecked() else None)

    def search(self):
        self.panel.offset = 0
        self.panel.reload_history()

    def select(self):
        i = self.panel.table.currentRow()
        rows = getattr(self.panel, "rows", [])
        row = rows[i] if 0 <= i < len(rows) else {}
        self.key = row.get("recording_id") if row.get("status") in ("ready","partial") else None
        self.open.setEnabled(bool(self.key))
        self.words.setEnabled(bool(self.key))
        self.export.setEnabled(bool(self.key and self.job is None))
        for scope, switch in (("image", self.read), ("export", self.write)):
            switch.blockSignals(True)
            switch.setChecked(self.key in self.service.replay.permissions[scope])
            switch.setEnabled(bool(self.key and self.service.controls.enabled.isChecked()))
            switch.blockSignals(False)

    def grant(self, scope, enabled):
        if self.key:
            try:
                self.service.replay.grant(self.key, scope, enabled)
            except Exception as exc:
                self.select()
                QMessageBox.warning(self.panel, "无法授权", str(exc))

    def subtitles(self):
        from .caption_panel import Captions
        key = self.key
        if key:
            try:
                dialog = Captions(self.panel,self.service,key)
                if dialog.exec():
                    if key in self.players:
                        self.players[key].close()
                    self.panel.reload_history()
            except Exception as exc:
                QMessageBox.warning(self.panel,"无法打开字幕",str(exc))

    def play(self):
        key = self.key
        if not key:
            return
        self.play_recording(key)

    def play_recording(self,key):
        if key not in self.players:
            widget = Player(self.panel, self.service.library, key)
            self.players[key] = widget
            widget.destroyed.connect(lambda *_: self.players.pop(key, None))
        self.players[key].show()
        self.players[key].raise_()
        return self.players[key]

    def local_export(self):
        if not self.key or self.job:
            return
        key = self.key
        row = self.panel.rows[self.panel.table.currentRow()]
        dialog = QDialog(self.panel)
        dialog.setWindowTitle("导出本地回放片段")
        form = QFormLayout(dialog)
        start, end = QDoubleSpinBox(), QDoubleSpinBox()
        for title, control, value, tip in (
            ("起点（含）", start, row["start_ms"], "从这一刻开始保留画面。1000 毫秒（ms）等于 1 秒。"),
            ("终点（不含）", end, row["end_ms"], "保留到这一刻之前，恰好在这个时间点的画面不会导出。"),
        ):
            control.setRange(math.floor(row["start_ms"]), math.ceil(row["end_ms"])+1)
            control.setDecimals(3)
            control.setSuffix(" ms")
            control.setValue(value)
            control.installEventFilter(self.panel)
            control.setToolTip(tip)
            form.addRow(title, control)
            form.labelForField(control).setToolTip(tip)
        evidence = QCheckBox("保留区间内的无损识别证据")
        evidence.setToolTip("如果录制时另存了识别用的小图，也把这段时间内的小图一起导出。")
        form.addRow(evidence)
        narration = QCheckBox("包含区间内的讲解音频及完整字幕")
        narration.setToolTip("同时导出这一段的讲解和完整字幕。分享前请检查是否有隐私内容。")
        narration.setEnabled(bool(row.get("audio") or row.get("has_transcript")))
        form.addRow(narration)
        form.addRow(QLabel("在本地历史目录新增受保护的 .xmr 片段。"))
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(dialog.accept)
        box.rejected.connect(dialog.reject)
        form.addRow(box)
        if not dialog.exec() or self.key != key:
            return
        self.cancel = Event()
        self.busy = QProgressDialog("正在生成片段…", "取消", 0, 0, self.panel)
        self.busy.canceled.connect(self.cancel.set)
        self.busy.show()
        self.job = self.service.replay.workers.submit(export_clip, self.service.library, key,
            start.value(), end.value(), include_evidence=evidence.isChecked(), cancel=self.cancel,
            narration=narration.isChecked())
        self.timer.start()
        self.select()

    def check_job(self):
        if not self.job.done():
            return
        self.timer.stop()
        job, self.job = self.job, None
        self.busy.close()
        self.busy.deleteLater()
        try:
            result = job.result()
            self.panel.reload_history()
            QMessageBox.information(self.panel, "导出完成", f"已保存到本地历史。\n{result['export_id']}.xmr")
        except Exception as exc:
            QMessageBox.warning(self.panel, "导出未完成", getattr(exc, "data", {}).get("message", str(exc)))
        self.select()
