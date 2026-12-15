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
        self.version.setPlaceholderText("版本摘要前缀")
        self.period = QComboBox()
        self.period.addItems(["全部时间","今天","最近 7 天","最近 30 天"])
        self.session = QCheckBox()
        self.session.hide()
        self.session_id = ""
        self.session.toggled.connect(self.search)
        self.incidents = QCheckBox("只看异常")
        row = QHBoxLayout()
        for item in (self.session, self.query, self.version, self.period, self.incidents):
            row.addWidget(item)
        layout.insertLayout(1, row)
        push(row, "筛选", self.search)
        self.query.returnPressed.connect(self.search)
        self.version.returnPressed.connect(self.search)
        group = QHBoxLayout()
        self.open = push(group, "打开回放", self.play)
        self.words = push(group, "讲解字幕", self.subtitles)
        self.export = push(group, "导出片段", self.local_export)
        group.addStretch()
        self.read = QCheckBox("允许 MCP 读取画面、字幕和详情")
        self.write = QCheckBox("允许 MCP 导出所选记录")
        for scope, switch in (("image",self.read), ("export",self.write)):
            switch.toggled.connect(lambda on, s=scope: self.grant(s, on))
            group.addWidget(switch)
            switch.setToolTip("仅对选中的这一条记录生效。可随时取消，退出或关闭 MCP 连接时清除。")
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
        self.session.setToolTip(session_id)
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
        for control, value in ((start,row["start_ms"]), (end,row["end_ms"])):
            control.setRange(math.floor(row["start_ms"]), math.ceil(row["end_ms"])+1)
            control.setDecimals(3)
            control.setSuffix(" ms")
            control.setValue(value)
        form.addRow("起点（含）", start)
        form.addRow("终点（不含）", end)
        evidence = QCheckBox("保留区间内的无损识别证据")
        form.addRow(evidence)
        narration = QCheckBox("包含区间内的讲解音频及完整字幕")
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
