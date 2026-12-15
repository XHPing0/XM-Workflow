"""Read-only performance dashboard. Never infer unobserved timings."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog,
                               QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)
from diaoyong.server_config import APP_VERSION


def display(number):
    return "—" if number is None else f"{number:.2f}"


class PerformancePanel(QDialog):
    def __init__(self, parent, service):
        super().__init__(parent)
        self.setWindowTitle("运行性能 · XM")
        self.resize(1040, 500)
        self.service = service
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="xm-stats")
        self.pending = self.payload = None
        root = QVBoxLayout(self)
        choices = QHBoxLayout()
        self.run = QComboBox()
        self.range = QComboBox()
        for title, ms in (("本次会话", 0), ("近 10 秒", 10000), ("近 60 秒", 60000)):
            self.range.addItem(title, ms)
        self.pause = QCheckBox("暂停刷新")
        self.enabled = QCheckBox("采集统计")
        self.enabled.setChecked(service.enabled)
        self.enabled.toggled.connect(self.toggle)
        self.save = QPushButton("导出 JSON")
        self.save.setEnabled(False)
        self.save.clicked.connect(self.export)
        choices.addWidget(self.run, 1)
        for item in (self.range, self.enabled, self.pause, self.save):
            choices.addWidget(item)
        root.addLayout(choices)
        self.summary = QLabel("等待运行。可在此查看各卡片的耗时。")
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)
        titles = ["节点", "卡片", "调用", "样本", "平均", "P50", "P95", "最大", "累计", "命中率", "异常", "排队", "采集", "推理", "识别", "动作", "等待"]
        self.table = QTableWidget(0, len(titles))
        self.table.setHorizontalHeaderLabels(titles)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        root.addWidget(self.table)
        root.addWidget(QLabel("毫秒 · 阶段列显示平均耗时，可相互包含。命中率只统计有判定的样本。— 表示未采集。"))
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh)
        self.pinned = ""
        self.run.activated.connect(lambda *_: setattr(self, "pinned", self.run.currentData() or ""))
        self.run.currentIndexChanged.connect(self.reset_view)
        self.range.currentIndexChanged.connect(self.reset_view)

    def select_run(self, session_id, window_ms=None):
        runs = self.service.available()
        if session_id not in (row[0] for row in runs):
            raise ValueError("本次运行没有统计数据，或已从统计中淘汰。")
        self.pinned = session_id
        self.pause.setChecked(False)
        if window_ms is not None and self.range.findData(window_ms) >= 0:
            self.range.blockSignals(True)
            self.range.setCurrentIndex(self.range.findData(window_ms))
            self.range.blockSignals(False)
        self.populate(runs, session_id)
        self.reset_view()

    def populate(self, runs, sid):
        self.run.blockSignals(True)
        self.run.clear()
        for key, name, _ in runs:
            self.run.addItem(f"{name} · {key[:8]}", key)
        self.run.setCurrentIndex(self.run.findData(sid) if sid else 0)
        self.run.blockSignals(False)

    def toggle(self, enabled):
        self.service.enabled = enabled
        self.reset_view()

    def reset_view(self):
        self.table.setRowCount(0)
        self.save.setEnabled(False)
        self.payload = None
        self.summary.setText("正在读取…" if self.service.enabled else "已停止采集统计，工作流不受影响。")
        self.refresh()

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

    def read(self, sid, ms):
        return {"version": APP_VERSION, "status": self.service.status(sid, ms),
                "report": self.service.report(sid, ms, limit=200)}

    def refresh(self):
        if self.pause.isChecked() or not self.service.enabled:
            return
        runs = self.service.available()
        if not runs:
            self.summary.setText("尚无运行数据。请先运行一个工作流。")
            return
        if [self.run.itemData(i) for i in range(self.run.count())] != [r[0] for r in runs]:
            previous = self.run.currentData()
            self.populate(runs, self.pinned)
            if previous != self.run.currentData():
                self.table.setRowCount(0)
                self.save.setEnabled(False)
                self.payload = None
                self.summary.setText("正在读取…")
        if not self.run.currentData():
            self.summary.setText("所选会话已淘汰，请选择其他会话。")
            return
        key = (self.run.currentData(), self.range.currentData())
        if self.pending is not None:
            if not self.pending.done():
                return
            try:
                data = self.pending.result()
                if self.key == key:
                    self.render(data)
            except Exception as exc:
                self.summary.setText(f"无法读取统计：{exc}")
        self.key = key
        self.pending = self.pool.submit(self.read, *key)

    def render(self, data):
        self.payload = data
        status = data["status"]
        report = data["report"]
        self.save.setEnabled(True)
        note = f" · 已淘汰 {status['dropped']} 项" if status["truncated"] else ""
        mem = status["rss_bytes"]
        if report["has_more"]:
            note += " · 仅显示前 200 项"
        self.summary.setText(f"{status['state']}   执行中 {status['active_invocations']}   "
                             f"新帧 {display(status['fps'])} FPS   识别 {display(status['recognition_hz'])} 次/秒   "
                             f"进程 CPU {display(status['process_cpu_pct'])}%   内存 {display(mem/1048576 if mem else None)} MiB   "
                             f"GPU {status['gpu_note'] if status.get('gpu_pct') is None else display(status['gpu_pct'])+'%'}"
                             + note)
        self.table.setRowCount(len(report["items"]))
        for r, row in enumerate(report["items"]):
            hit = row["hit_rate"]
            columns = [row["node_id"], row["node_type"], str(row["calls"]), str(row["samples"])]
            columns += [display(row[k]) for k in ("avg_ms", "p50_ms", "p95_ms", "max_ms", "total_ms")]
            columns += ["—" if hit is None else f"{100*hit:.1f}%", str(row["errors"])]
            columns += [display(row["stages"].get(k, {}).get("avg_ms")) for k in
                        ("queue_ms", "capture_ms", "inference_ms", "recognition_ms", "action_ms", "wait_ms")]
            for c, value in enumerate(columns):
                item = QTableWidgetItem(value)
                item.setToolTip(f"调用路径 {row['path'] or '主流程'} · {row['role']} · 最慢执行编号 {row['slowest_invocation_id'] or '—'}"
                                f" · 最长排队编号 {row.get('slowest_queue_invocation_id') or '—'}")
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)

    def export(self):
        data = self.payload
        if not data:
            return
        name, _ = QFileDialog.getSaveFileName(self, "导出当前统计", "XM运行性能.json", "JSON (*.json)")
        if name:
            try:
                Path(name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError as exc:
                QMessageBox.warning(self, "导出失败", str(exc))
