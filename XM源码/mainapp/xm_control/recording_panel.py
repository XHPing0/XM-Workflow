"""Local recording controls. Selection never grants the MCP client permission."""
from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTabWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget)

from .targets import Targets

STATES = dict(recording="录制中", finalizing="正在封存", ready="已保存", partial="部分可用", failed="失败")
MODES = dict(manual="手动", full="全程", ring="循环", incident="异常前后")
MODE_TIPS = {
    "manual": "保留从开始到停止的画面。单独录时记得点「停止录制」。\n关联工作流后，运行结束也会自动停止。",
    "full": "跟着工作流录，运行结束自动停止。\n想从头录，请先选「下一次工作流开始时」并预约。",
    "ring": "只保留最近一段画面和做过标记的片段。\n比如「缓存」设为 30 秒，就能回看最后 30 秒。",
    "incident": "只保留自动或手动标记前后的画面。\n如果没有标记，结束后就没有画面可回看。",
}
START_TIP = "立即录下所选窗口的画面。不会启动工作流。"
STOP_TIP = "按所选模式保存已录的画面，工作流可以继续运行。"
REASONS = dict(frame_unavailable="目标窗口不可用", permission_revoked="录制授权已撤回",
               editor_exit="编辑器退出", RESOURCE_LIMIT="磁盘配额不足", interrupted="录制意外中断",
               stopped="工作流停止", failed="工作流异常", session_ended="会话已结束",
               invalid_index="无法读取录像信息", event_overload="事件太多，部分记录未保存",
               capture_error="获取画面失败", source_partial="原录像不完整",
               storage_error="无法编码或保存画面", client_disconnected="MCP 连接已断开")


def rect(text):
    if not text.strip():
        return None
    values = [int(n) for n in text.replace("，", ",").split(",")]
    if len(values) != 4:
        raise ValueError("请填写 x,y,宽,高。")
    return values


def button(text, fn, layout, tip):
    widget = QPushButton(text)
    widget.setToolTip(tip)
    widget.clicked.connect(lambda: fn())
    layout.addWidget(widget)
    return widget


def setting(form, title, field, tip, *controls):
    """Make the row name and its input equally useful hover targets."""
    form.addRow(title, field)
    form.labelForField(field).setToolTip(tip)
    if isinstance(field, QWidget):
        field.setToolTip(tip)
    for control in controls:
        control.setToolTip(tip)


def choice(combo, title, value, tip):
    combo.addItem(title, value)
    combo.setItemData(combo.count() - 1, tip, Qt.ToolTipRole)
    if combo.count() == 1:
        combo.setToolTip(tip)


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
            QDialog#xmRecordPanel QToolTip { background-color: #263149; color: white;
                border: 1px solid #263149; padding: 5px 8px; font: 14px "Microsoft YaHei UI" }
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
        self.status.setToolTip("首帧时间表示等了多久才录到第一张画面。\n采样是录到的画面数，缺帧是漏掉的画面数。\n自己在这里录制，无需给外部助手（MCP）授权。")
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
        self.tabs.setTabToolTip(0, "选择要录的窗口，决定什么时候开始、保留哪些画面。")
        self.tabs.setTabToolTip(1, "查看这台电脑上保存的录像，也可以回放、导出或清理。")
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
        button("刷新列表", self.reload, box, "新打开的窗口没出现时点这里。\n刷新后需要重新选择窗口和关联工作流。")
        setting(form, "目标窗口", box, "选要录的程序窗口。比如想看游戏画面，就选游戏窗口。\n录制前请先遮住不想保留的内容。", self.window_list)
        self.sessions, self.mode = QComboBox(), QComboBox()
        setting(form, "关联工作流", self.sessions, "想在运行概览里回看，请选正在运行的工作流。\n还没开始运行时，选「下一次工作流开始时」并预约。")
        for combo in (self.sessions, self.mode):
            combo.currentIndexChanged.connect(
                lambda _, box=combo: box.setToolTip(box.currentData(Qt.ToolTipRole) or ""))
        for key, title in MODES.items():
            choice(self.mode, title, key, MODE_TIPS[key])
        self.fps, self.quality = spin(1, 60, 10, " FPS"), spin(20, 100, 85, "")
        self.fps.setToolTip("FPS 是每秒计划录几张画面。10 FPS 就是每秒约 10 张。\n数值越高，回放越流畅，也更占空间。")
        self.quality.setPrefix("画质  ")
        self.quality.setToolTip("数字越大，压缩后的画面越清楚，文件也越大。\n一般用 85 就够了。选「无损 PNG」后这项不生效。")
        row = QHBoxLayout()
        row.setSpacing(10)
        self.lossless=QCheckBox("无损 PNG")
        self.lossless.setToolTip("按原尺寸保存每张画面，适合精确取色或截取模板。\n比普通录制更占空间，设置的遮挡仍会生效。")
        self.lossless.toggled.connect(self.quality.setDisabled)
        for control in (self.mode, self.fps, self.quality, self.lossless):
            row.addWidget(control)
        setting(form, "保存模式", row, "决定录完后留下哪些画面。一般用「手动」就够了。\n展开列表，停在各个模式上可以查看区别。")
        self.region, self.masks = QLineEdit(), QLineEdit()
        self.region.setPlaceholderText("留空使用客户区，或填写 x,y,宽,高")
        self.masks.setPlaceholderText("如 0,0,100,40　多个区域用分号分隔")
        self.size_note=QLabel()
        self.size_note.setWordWrap(True)
        self.size_note.setStyleSheet("color:#616c83")
        setting(form, "存储提示", self.size_note, "普通回看用默认画质更省空间。\n无损录制显示的是压缩前的估算，实际大小随画面变化。")
        self.window_list.currentIndexChanged.connect(self.update_estimate)
        self.lossless.toggled.connect(self.update_estimate)
        self.fps.valueChanged.connect(self.update_estimate)
        self.region.textChanged.connect(self.update_estimate)
        self.update_estimate()
        for title,field,is_mask in (("客户区范围",self.region,False),("遮挡区域",self.masks,True)):
            row=QHBoxLayout()
            row.addWidget(field,1)
            tip = ("框住账号、聊天等隐私内容。录像中这里会变黑，原窗口不受影响。\n可添加多块遮挡，清空输入框即可取消全部遮挡。"
                   if is_mask else "留空会录下窗口内的全部内容。只想录一部分，就点「大图框选」。\n手动填写时，从内容区左上角算，依次填向右、向下、宽、高的像素数。")
            select=button("添加遮挡" if is_mask else "大图框选",lambda flag=is_mask:self.select_area(flag),row,tip)
            select.setVisible(bool(getattr(service.controls.window,"fusion",None)))
            setting(form, title, row, tip, field)
        row = QHBoxLayout()
        row.setSpacing(10)
        self.ring, self.pre, self.post = spin(1, 86400, 30, " 秒"), spin(0, 86400, 20, " 秒"), spin(0, 3600, 5, " 秒")
        for name, item, tip in (
            ("缓存", self.ring, "循环和异常模式暂时保留最近多少秒的画面。\n设为 30 秒时，较早且未标记的画面会被清掉。"),
            ("标记前", self.pre, "从标记时刻往前保留多少秒，方便回看出错前发生了什么。\n不能超过「缓存」的秒数。"),
            ("标记后", self.post, "从标记时刻往后保留多少秒。比如填 5，就保留接下来 5 秒。\n如果提前停止，只能保留实际录到的部分。"),
        ):
            label = QLabel(name)
            label.setToolTip(tip)
            item.setToolTip(tip)
            row.addWidget(label)
            row.addWidget(item)
        setting(form, "循环与标记", row, "点「标记此刻」可以留住重要片段。卡片失败等情况也会自动标记。\n例如标记前 20 秒、后 5 秒，合起来最多保留 25 秒。")
        self.quota = spin(64, 524288, 5120, " MiB")
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(self.quota)
        self.clean = QCheckBox("空间不足时清理最旧且未保护的已完成记录")
        self.clean.setToolTip("勾选后，配额不足时会自动永久删除未保护的旧录像。\n重要录像请先在「本地历史」中设为保护。")
        row.addWidget(self.clean)
        setting(form, "本地配额", row, "限制当前目录下所有录像的总大小。5120 MiB 等于 5 GiB。\n达到上限且未开启自动清理时，录制可能无法开始或会中断。", self.quota)
        self.evidence = QCheckBox("另存同一后台目标的无损识别裁剪，跳过越界或遮挡区")
        setting(form, "识别证据", self.evidence, "想查为什么识别错了，可以另存识别时实际用的小图。\n只保存同一后台窗口的图，超出录制范围或碰到遮挡就跳过。")
        self.demo = QCheckBox("同步记录目标内的鼠标操作和面板添加的按键，最长 120 秒")
        setting(form, "操作示范", self.demo, "想演示操作步骤时才勾选。记录窗口里的鼠标操作，按键需在面板里添加。\n先停止运行中的工作流，再选「独立录制」和「手动」。")
        self.microphone = QCheckBox("仅本次录制使用默认麦克风，声音保留在本地历史")
        setting(form, "语音讲解", self.microphone, "想边录边解说时勾选，电脑会用默认麦克风录下周围声音。\n只对这一次有效，预约录制时不能开启。")
        self.sessions.currentIndexChanged.connect(self.update_session)
        self.finished.connect(lambda: self.microphone.setChecked(False))
        self.window_list.currentIndexChanged.connect(lambda: self.microphone.setChecked(False))
        hint = QLabel("窗口可见内容可能含隐私，请先设置遮挡区。默认不录声音和键入内容。"
                      "异常模式只保留标记前后的片段。")
        hint.setToolTip("即使没录按键，屏幕上显示的文字也可能被录进去。\n请用「添加遮挡」盖住敏感信息。")
        hint.setWordWrap(True)
        hint.setContentsMargins(0, 8, 0, 0)
        form.addRow(hint)
        tools = QHBoxLayout()
        self.begin = button("开始录制", self.start, tools, START_TIP)
        self.begin.setObjectName("recordStart")
        self.mark = button("标记此刻", lambda: service.active.mark(), tools,
                           "记下这一刻，方便回放时找到它。录制会继续。\n在循环或异常模式下，还会保留标记前后的画面。")
        self.stop = button("停止录制", service.stop_local, tools, STOP_TIP)
        tools.addStretch()
        self.discard = button("放弃未标记部分", self.forget, tools,
                              "确认后立即停止录制，只保留标记前后的片段。\n没有标记时，所有画面都会被丢弃。")
        self.layout_box.addLayout(tools)
        top = QVBoxLayout(history)
        path = self.path = QLabel("本机目录　" + str(service.library.root))
        path.setToolTip("这是保存录像的文件夹。可以选中文字复制路径，或点下方「选择目录」更换位置。")
        path.setWordWrap(True)
        path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        top.addWidget(path)
        self.usage = QLabel()
        self.usage.setTextFormat(Qt.PlainText)
        self.usage.setToolTip("这里只统计符合当前筛选条件的录像。清空筛选后可查看整个目录的用量。")
        top.addWidget(self.usage)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["开始时间", "工作流", "模式", "状态", "帧 / 缺口", "标记", "MiB", "保护"])
        for column, tip in enumerate((
            "这次录制开始的日期和时间。", "录制关联的工作流名称。", "这次录制采用的画面保存方式。",
            "「部分可用」表示只保存了部分内容。等保存完成后再打开回放。",
            "左边是保存的画面数，右边是漏掉的画面数。", "手动标记和自动标记的次数。",
            "这条录像占用的磁盘空间。1024 MiB 等于 1 GiB。", "受保护的录像不会被自动清理，手动删除前也要先取消保护。",
        )):
            self.table.horizontalHeaderItem(column).setToolTip(tip)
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
        button("刷新", self.reload_history, self.manage, "按当前筛选条件重新加载录像列表。")
        button("选择目录", lambda: self.directory(False), self.manage, "更换录像的保存位置。旧录像留在原目录，切回去就能看到。")
        button("默认目录", lambda: self.directory(True), self.manage, "恢复原来的默认保存位置。已录好的文件不会移动。")
        button("上一页", lambda: self.page(-1), self.manage, "查看较新的 50 条录像。")
        button("下一页", lambda: self.page(1), self.manage, "查看较早的 50 条录像。")
        button("保护 / 取消保护", lambda: self.change(False), self.manage, "保护选中的录像，防止自动清理或手动删除。再点一次取消保护。")
        button("删除所选", lambda: self.change(True), self.manage, "确认后会永久删除选中的本地录像，无法撤销。")
        for control in (self.tabs.tabBar(), *self.findChildren(QComboBox), *self.findChildren(QSpinBox)):
            control.installEventFilter(self)
        self.tabs.currentChanged.connect(lambda index: self.reload_history() if index == 1 else self.reload())
        self.refresh()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Wheel:
            # Skip the control's wheel handler but let Qt scroll the parent viewport.
            event.ignore()
            return True
        return super().eventFilter(watched, event)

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
        choice(self.sessions, "独立录制", "", "单独录下窗口画面，在「本地历史」里回看。\n想在运行概览里看到画面，请选正在运行的工作流或预约下一次。")
        choice(self.sessions, "下一次工作流开始时", "next", "点「预约录制」后，下一个启动的工作流会自动关联录像。\n只录一次，工作流结束就停。")
        for name in self.service.controls.manager.active_scripts():
            sid = self.service.controls.sessions.get(name)
            if sid:
                choice(self.sessions, name, sid, "从现在开始录，工作流结束时自动停止。\n之前的画面无法补录。")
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

    def update_session(self):
        scheduled = self.sessions.currentData() == "next"
        self.begin.setText("预约录制" if scheduled else "开始录制")
        self.begin.setToolTip("只预约一次。请接着启动想录的工作流，避免其他工作流先启动。"
                              if scheduled else START_TIP)
        self.microphone.setChecked(False)
        self.microphone.setEnabled(not scheduled)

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
        stop_text = "取消预约" if service.arm else "停止录制"
        if self.stop.text() != stop_text:
            self.stop.setText(stop_text)
            self.stop.setToolTip("撤销这次预约，下一次运行将不会自动录制。" if service.arm else STOP_TIP)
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
            reason = str(r.get("reason") or "")
            details = "录像编号 " + r["recording_id"]
            if reason:
                details = "结束原因 " + REASONS.get(reason, reason) + "\n" + details
            for j, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                tip = self.table.horizontalHeaderItem(j).toolTip()
                if j == 2:
                    tip = MODE_TIPS.get(r.get("mode"), tip)
                cell.setToolTip(tip + "\n" + details)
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
