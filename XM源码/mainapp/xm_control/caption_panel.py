"""User-approved local transcription and time correction, always preview before writing."""
from __future__ import annotations

from threading import Event
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)
from .narration import transcribe, captions, save_captions
from .player import push


class Captions(QDialog):
    def __init__(self, parent, service, key):
        super().__init__(parent)
        self.setWindowTitle("讲解字幕 · 本地校订")
        self.resize(820,470)
        self.key, self.service = key, service
        self.library = service.library
        self.job, self.cancel = None, Event()
        with self.library.open(key) as (db,info):
            rows = captions(db)
        self.revision = info.get("transcript_revision",0)
        self.start, self.end = info["start_ms"], info["end_ms"]
        top = QVBoxLayout(self)
        self.note = QLabel(f"时间范围 {self.start:.3f} 至 {self.end:.3f} 毫秒。"
                           "转写仅使用本机 Windows 听写，可能有误，请双击修改后保存。")
        self.note.setTextFormat(Qt.PlainText)
        self.note.setWordWrap(True)
        top.addWidget(self.note)
        self.table = QTableWidget(0,3)
        self.table.setHorizontalHeaderLabels(["起点 ms", "终点 ms", "讲解文字"])
        self.table.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        top.addWidget(self.table,1)
        self.populate(rows)
        bar = QHBoxLayout()
        self.auto = push(bar,"本地转写",self.generate)
        self.auto.setEnabled(bool(info.get("audio")))
        self.add = push(bar,"添加",self.insert)
        self.remove = push(bar,"移除所选",lambda: self.table.removeRow(self.table.currentRow()))
        bar.addStretch()
        self.save = push(bar,"保存字幕",self.commit)
        push(bar,"取消",self.reject)
        top.addLayout(bar)
        self.timer = QTimer(self)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self.check_job)

    def populate(self, rows):
        self.table.setRowCount(0)
        for row in rows:
            self.insert(row)

    def insert(self, row=None):
        n = self.table.rowCount()
        self.table.setRowCount(n+1)
        if row is None:
            start = self.start
            if n:
                try:
                    start = float(self.table.item(n-1,1).text())
                except ValueError:
                    pass
            row = dict(start_ms=start,end_ms=min(start+2000,self.end),text="")
        for j,key in enumerate(("start_ms","end_ms","text")):
            self.table.setItem(n,j,QTableWidgetItem(str(row[key])))
        self.table.setCurrentCell(n,2)

    def generate(self):
        if self.table.rowCount() and QMessageBox.question(
                self,"替换预览","替换当前字幕草稿？保存前不会改动历史记录。") != QMessageBox.Yes:
            return
        self.job = self.service.replay.workers.submit(transcribe,self.library,self.key,self.cancel)
        self.note.setText("正在使用本地语音引擎。可随时取消。")
        for widget in (self.auto,self.add,self.remove,self.save,self.table):
            widget.setEnabled(False)
        self.timer.start()

    def check_job(self):
        if not self.job.done():
            return
        self.timer.stop()
        for widget in (self.auto,self.add,self.remove,self.save,self.table):
            widget.setEnabled(True)
        try:
            rows = self.job.result()
            if rows:
                self.populate(rows)
                self.note.setText(f"已生成 {len(rows)} 条草稿，请复核文字和时间。")
            else:
                self.note.setText("未识别出有效文字，仍可手动添加。")
        except Exception as exc:
            self.note.setText(str(exc))

    def commit(self):
        try:
            rows = [dict(start_ms=float(self.table.item(i,0).text()),
                         end_ms=float(self.table.item(i,1).text()), text=self.table.item(i,2).text())
                    for i in range(self.table.rowCount())]
            if not rows and self.revision and QMessageBox.question(
                    self,"清除字幕","确定删除该条记录的全部字幕？") != QMessageBox.Yes:
                return
            save_captions(self.library,self.key,rows,self.revision)
            self.service.replay.revoke(self.key)
        except Exception as exc:
            QMessageBox.warning(self,"无法保存字幕",getattr(exc,"data",{}).get("message",str(exc)))
            return
        self.accept()

    def reject(self):
        self.cancel.set()
        self.timer.stop()
        super().reject()
