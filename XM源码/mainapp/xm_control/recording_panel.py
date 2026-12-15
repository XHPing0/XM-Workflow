"""Local recording controls. Selection never grants the MCP client permission."""
from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTabWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget)

from .targets import Targets

STATES = dict(recording="录制中", finalizing="正在封存", ready="已保存", partial="部分可用", failed="失败")
MODES = dict(manual="手动", full="全程", ring="循环", incident="异常前后")
REASONS = dict(frame_unavailable="目标窗口不可用", permission_revoked="录制授权已撤回",
               editor_exit="编辑器退出", RESOURCE_LIMIT="磁盘配额不足", interrupted="录制意外中断",
               stopped="工作流停止", failed="工作流异常", session_ended="会话已结束",
               storage_error="落盘或编码失败", client_disconnected="MCP 连接已断开")


def rect(text):
    if not text.strip():
        return None
    values = [int(n) for n in text.replace("，", ",").split(",")]
    if len(values) != 4:
        raise ValueError("请填写 x,y,宽,高。")
    return values


def button(text, fn, layout):
    widget = QPushButton(text)
    widget.clicked.connect(lambda: fn())
    layout.addWidget(widget)
    return widget


def spin(minimum, maximum, value, suffix):
    box = QSpinBox()
    box.setRange(minimum, maximum)
    box.setValue(value)
    box.setSuffix(suffix)
    return box


class RecordingPanel(QDialog):
    def __init__(self, service):
        super().__init__(service.controls.window)
        self.service = service
        self.targets = Targets()
        self.setWindowTitle("画面录制与历史")
        self.resize(800, 570)
        self.setObjectName("xmRecordPanel")
        self.setStyleSheet("""
            QDialog#xmRecordPanel QTabBar::tab { padding: 8px 18px }
            QDialog#xmRecordPanel QLineEdit, QDialog#xmRecordPanel QComboBox,
            QDialog#xmRecordPanel QSpinBox { min-height: 26px }
            QDialog#xmRecordPanel QPushButton { padding: 5px 9px }
            QDialog#xmRecordPanel QPushButton#recordStart:enabled {
                color: white; background-color: #147466; border-radius: 4px; padding: 7px 18px }
            QDialog#xmRecordPanel QPushButton#recordStart:hover { background-color: #0d5f53 }
            QDialog#xmRecordPanel QLabel#recStatus { padding: 8px; border-left: 3px solid #158378;
                background-color: rgba(21,131,120,20) }
        """)
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(16, 16, 16, 14)
        self.layout_box.setSpacing(12)
        self.status = QLabel()
        self.status.setObjectName("recStatus")
        self.status.setWordWrap(True)
        self.layout_box.addWidget(self.status)
        self.tabs = QTabWidget()
        self.layout_box.addWidget(self.tabs, 1)
        settings, history = QWidget(), QWidget()
        from PySide6.QtWidgets import QScrollArea
        settings_area=QScrollArea(self.tabs)
        settings_area.setWidgetResizable(True)
        settings_area.setFrameShape(QScrollArea.NoFrame)
        settings_area.setWidget(settings)
        self.tabs.addTab(settings_area, "录制设置")
        self.tabs.addTab(history, "本地历史")
        form = QFormLayout(settings)
        form.setContentsMargins(18, 16, 18, 12)
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(18)
        box = QHBoxLayout()
        box.setSpacing(10)
        self.window_list = QComboBox()
        self.window_list.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.window_list.setMinimumContentsLength(24)
        box.addWidget(self.window_list, 1)
        button("刷新列表", self.reload, box)
        form.addRow("目标窗口", box)
        self.sessions, self.mode = QComboBox(), QComboBox()
        form.addRow("关联工作流", self.sessions)
        for key, title in MODES.items():
            self.mode.addItem(title, key)
        self.fps, self.quality = spin(1, 60, 10, " FPS"), spin(20, 100, 85, "")
        self.quality.setPrefix("画质  ")
        row = QHBoxLayout()
        row.setSpacing(10)
        self.lossless=QCheckBox("无损 PNG")
        self.lossless.setToolTip("以选中范围的原始尺寸保存每帧。会占用更多磁盘，仍遵守遮挡和配额设置。")
        self.lossless.toggled.connect(self.quality.setDisabled)
        for control in (self.mode, self.fps, self.quality, self.lossless):
            row.addWidget(control)
        form.addRow("保存模式", row)
        self.region, self.masks = QLineEdit(), QLineEdit()
        self.region.setPlaceholderText("留空使用客户区，或填写 x,y,宽,高")
        self.masks.setPlaceholderText("如 0,0,100,40　多个区域用分号分隔")
        self.size_note=QLabel()
        self.size_note.setWordWrap(True)
        self.size_note.setStyleSheet("color:#616c83")
        form.addRow("存储提示", self.size_note)
        self.window_list.currentIndexChanged.connect(self.update_estimate)
        self.lossless.toggled.connect(self.update_estimate)
        self.fps.valueChanged.connect(self.update_estimate)
        self.region.textChanged.connect(self.update_estimate)
        self.update_estimate()
        for title,field,is_mask in (("客户区范围",self.region,False),("遮挡区域",self.masks,True)):
            row=QHBoxLayout()
            row.addWidget(field,1)
            select=button("添加遮挡" if is_mask else "大图框选",lambda flag=is_mask:self.select_area(flag),row)
            select.setVisible(bool(getattr(service.controls.window,"fusion",None)))
            form.addRow(title,row)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.ring, self.pre, self.post = spin(1, 86400, 30, " 秒"), spin(0, 86400, 20, " 秒"), spin(0, 3600, 5, " 秒")
        for name, item in zip(("缓存", "标记前", "标记后"), (self.ring, self.pre, self.post)):
            row.addWidget(QLabel(name))
            row.addWidget(item)
        form.addRow("循环与标记", row)
        self.quota = spin(64, 524288, 5120, " MiB")
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(self.quota)
        self.clean = QCheckBox("空间不足时清理最旧且未保护的已完成记录")
        row.addWidget(self.clean)
        form.addRow("本地配额", row)
        self.evidence = QCheckBox("另存同一后台目标的无损识别裁剪，跳过越界或遮挡区")
        form.addRow("识别证据", self.evidence)
        self.demo = QCheckBox("同步记录目标内的鼠标操作和面板添加的按键，最长 120 秒")
        form.addRow("操作示范", self.demo)
        self.microphone = QCheckBox("仅本次录制使用默认麦克风，声音保留在本地历史")
        form.addRow("语音讲解", self.microphone)
        self.sessions.currentIndexChanged.connect(self.update_microphone)
        self.finished.connect(lambda: self.microphone.setChecked(False))
        self.window_list.currentIndexChanged.connect(lambda: self.microphone.setChecked(False))
        hint = QLabel("窗口可见内容可能含隐私，请先设置遮挡区。默认不录声音和键入内容。"
                      "异常模式只保留标记前后的片段。")
        hint.setWordWrap(True)
        hint.setContentsMargins(0, 8, 0, 0)
        form.addRow(hint)
        tools = QHBoxLayout()
        self.begin = button("开始录制", self.start, tools)
        self.begin.setObjectName("recordStart")
        self.sessions.currentIndexChanged.connect(
            lambda: self.begin.setText("预约录制" if self.sessions.currentData() == "next" else "开始录制"))
        self.mark = button("标记此刻", lambda: service.active.mark(), tools)
        self.stop = button("停止录制", service.stop_local, tools)
        tools.addStretch()
        self.discard = button("放弃未标记部分", self.forget, tools)
        self.layout_box.addLayout(tools)
        top = QVBoxLayout(history)
        path = self.path = QLabel("本机目录　" + str(service.library.root))
        path.setWordWrap(True)
        path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        top.addWidget(path)
        self.usage = QLabel()
        self.usage.setTextFormat(Qt.PlainText)
        top.addWidget(self.usage)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["开始时间", "工作流", "模式", "状态", "帧 / 缺口", "标记", "MiB", "保护"])
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        top.addWidget(self.table)
        from .history_actions import HistoryActions
        self.history = HistoryActions(self, service, top)
        self.manage = QHBoxLayout()
        top.addLayout(self.manage)
        self.offset = 0
        button("刷新", self.reload_history, self.manage)
        button("选择目录", lambda: self.directory(False), self.manage)
        button("默认目录", lambda: self.directory(True), self.manage)
        button("上一页", lambda: self.page(-1), self.manage)
        button("下一页", lambda: self.page(1), self.manage)
        button("保护 / 取消保护", lambda: self.change(False), self.manage)
        button("删除所选", lambda: self.change(True), self.manage)
        self.tabs.currentChanged.connect(lambda index: self.reload_history() if index == 1 else self.reload())
        self.refresh()

    def directory(self, reset):
        from PySide6.QtWidgets import QFileDialog
        folder = "" if reset else QFileDialog.getExistingDirectory(self, "选择录制存放位置，旧目录保持不变")
        if not reset and not folder:
            return
        try:
            self.service.choose_directory(folder)
            self.path.setText("本机目录　" + str(self.service.library.root))
            self.offset = 0
            self.reload_history()
        except Exception as exc:
            QMessageBox.warning(self, "无法切换目录", str(exc))

    def reload(self):
        self.sessions.clear()
        self.sessions.addItem("独立录制", "")
        self.sessions.addItem("下一次工作流开始时", "next")
        for name in self.service.controls.manager.active_scripts():
            sid = self.service.controls.sessions.get(name)
            if sid:
                self.sessions.addItem(name, sid)
        self.bound_key = ""
        self.window_list.clear()
        self.window_list.addItem("请选择窗口", "")
        if self.service.controls.execution:
            for w in self.targets.list_windows(limit=100)["windows"]:
                self.window_list.addItem(f"{w['process']} · {w['title'][:80]}", w["window_id"])
                self.window_list.setItemData(self.window_list.count()-1,w.get("client_rect"),Qt.UserRole+1)
        self.update_estimate()

    def update_estimate(self,*_):
        if not self.lossless.isChecked():
            self.size_note.setText("默认保存 JPEG 压缩画面。精确取色或提取模板可选无损 PNG。")
            return
        try:
            size=rect(self.region.text()) or self.window_list.currentData(Qt.UserRole+1)
            if size and min(size[2:])>0:
                gib=size[2]*size[3]*4*self.fps.value()*60/1024**3
                self.size_note.setText(f"原始数据约 {gib:.2f} GiB/分钟，PNG 实际大小随画面变化。可缩小范围或调低帧率。")
                return
        except (TypeError,ValueError):
            pass
        self.size_note.setText("选择目标窗口后可估算数据量。无损录制建议使用较低帧率。")

    def select_area(self,mask):
        from .fusion_capture import Source
        from .targets import _same_window
        from .frames import box
        try:
            key=self.window_list.currentData()
            item=self.targets.item if key and self.bound_key==key else self.targets.options.get(key)
            if not item:
                raise ValueError("请先选择有效的目标窗口")
            current=_same_window(item)
            size=current["client_rect"][2:]
            full=[0,0,*size]
            initial=box(rect(self.region.text()),full)
            source=Source(dict(item),size,current["dpi"],region=tuple(initial if mask else full))
            def apply(frame,region):
                value=",".join(map(str,region))
                parts=[n for n in self.masks.text().replace("；",";").split(";") if n.strip()]
                if mask:
                    if len(parts)>=32:
                        raise ValueError("最多可设置 32 个遮挡区域")
                    self.masks.setText(";".join([*parts,value]))
                else:
                    for part in parts:
                        box(rect(part),region)
                    self.region.setText(value)
            shell=self.service.controls.window.fusion
            page=shell.open("pixels",title="添加遮挡区域" if mask else "录制范围",source=source,
                            region=() if mask else initial,accept=apply,apply_text="确认选取")
            self.hide()
            page.destroyed.connect(self.show)
        except (TypeError,ValueError,KeyError,OSError) as exc:
            QMessageBox.warning(self,"无法框选",str(exc))

    def update_microphone(self):
        allowed = self.sessions.currentData() != "next"
        self.microphone.setChecked(False)
        self.microphone.setEnabled(allowed)

    def start(self):
        try:
            key = self.window_list.currentData()
            if not key or self.bound_key != key:
                self.targets.bind(key)
                self.bound_key = key
            sid = self.sessions.currentData()
            if self.mode.currentData() == "full" and not sid:
                raise ValueError("全程模式请选择当前会话或下一次工作流。")
            if self.demo.isChecked() and (sid or self.mode.currentData() != "manual" or
                                          self.service.controls.manager.active_scripts()):
                raise ValueError("请在无运行任务时选择独立录制和手动模式。")
            item = self.service.local(self.targets, sid, microphone=self.microphone.isChecked(),
                               mode=self.mode.currentData(),
                               fps=self.fps.value(), quality=self.quality.value(), region=rect(self.region.text()),
                               lossless=self.lossless.isChecked(),
                               redactions=[rect(x) for x in self.masks.text().replace("；", ";").split(";") if x.strip()],
                               quota_bytes=self.quota.value()*1024**2, auto_clean=self.clean.isChecked(),
                               ring_seconds=self.ring.value(), pre_seconds=self.pre.value(), post_seconds=self.post.value(),
                               keep_evidence=self.evidence.isChecked())
            self.microphone.setChecked(False)
            if self.demo.isChecked():
                from .demonstration import Demonstration
                self.example = Demonstration(self, self.targets, 120, self.service.controls.manager.active_scripts,
                                             local=item)
                self.example.show()
                self.example.begin()
            self.refresh()
        except Exception as exc:
            QMessageBox.warning(self, "无法开始录制", getattr(exc, "data", {}).get("message", str(exc)))

    def forget(self):
        if QMessageBox.question(self, "停止录制", "仅保存标记范围，放弃其他内容？") == QMessageBox.Yes:
            self.service.stop_local(False)

    def refresh(self):
        service = self.service
        item = service.active
        busy = item is not None and not item.stopped.is_set()
        self.begin.setEnabled(bool(service.controls.execution and not service.arm and (not item or item.done.is_set())))
        self.mark.setEnabled(busy)
        self.discard.setEnabled(busy)
        self.stop.setText("取消预约" if service.arm else "停止录制")
        self.stop.setEnabled(bool(busy or service.arm))
        if service.arm:
            self.status.setText("等待下一次工作流启动。")
        elif item:
            data = item.summary()
            reason = data.get("reason", "")
            elapsed = max(0, int(((item.now() if busy else data["end_ms"])-item.start_ms)/1000))
            voice = "麦克风已开启　" if data["microphone"] else "讲解录制不可用　" if data.get("audio_error") else ""
            first = ("等待首帧" if busy else "未收到画面") if data["first_frame_ms"] is None else f"首帧 {data['first_frame_ms']:.0f} ms"
            self.status.setText(f"{STATES[data['status']]}　{voice}{elapsed//60:02d}:{elapsed%60:02d}　{first}　采样 {data['samples']}　缺帧 {data['dropped_frames']}　"
                                f"标记 {data['incidents']}　{REASONS.get(reason, reason)}")
        else:
            self.status.setText("尚未录制　　历史仅保存在本机。通过 MCP 录制需要单独授权。")

    def page(self, direction):
        self.offset = max(0, self.offset + direction*50)
        self.reload_history()

    def reload_history(self):
        data = self.service.library.catalog(cursor=self.offset, **self.history.filters())
        self.usage.setText(f"筛选结果　{data['total']} 条　占用 {data['total_bytes']/1024**2:.2f} MiB"
                           f"　其中已保护 {data['protected_count']} 条　删除前请核对所选记录")
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)
        self.rows = data["recordings"]
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            values = (datetime.fromtimestamp(r.get("created_at", 0)).strftime("%m-%d %H:%M:%S"), r.get("name", ""),
                      MODES.get(r.get("mode"), ""), STATES.get(r["status"], r["status"]),
                      f"{r.get('frames', 0)} / {r.get('dropped_frames', 0)}", r.get("incidents", 0),
                      round(r["bytes"]/1024**2, 2), "已保护" if r.get("protected") else "")
            for j, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setToolTip(r["recording_id"] + " " + str(r.get("reason", "")))
                self.table.setItem(i, j, cell)
        self.table.blockSignals(False)
        self.history.select()
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)

    def change(self, delete):
        index = self.table.currentRow()
        if index < 0:
            return
        row = self.rows[index]
        if delete and QMessageBox.question(self, "删除历史", "确定永久删除所选记录？") != QMessageBox.Yes:
            return
        try:
            if delete:
                self.service.replay.revoke(row["recording_id"])
            self.service.library.change(row["recording_id"], remove=delete,
                                        protect=None if delete else not row.get("protected"))
            self.reload_history()
        except Exception as exc:
            QMessageBox.warning(self, "无法修改记录", getattr(exc, "data", {}).get("message", str(exc)))
