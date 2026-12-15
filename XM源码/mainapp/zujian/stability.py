"""Shared editor for the native wait card and the post-action setting."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QSpinBox, QVBoxLayout, QWidget)

from mainapp.script_engine.stability import MODES, RANGES, KEYS, validate
from .window_target_selector import WindowTargetSelector


def _parse(text):
    return [int(i.strip()) for i in text.replace("，", ",").split(",")]


def _format(region):
    return ",".join(map(str, region))


class StabilityDialog(QDialog):
    def __init__(self, parent=None, node_item=None, *, post=None):
        super().__init__(parent if isinstance(parent, QWidget) else None)
        self._node_item = node_item
        self.post = post is not None
        self.value = None
        self.setWindowTitle("动作后的画面等待" if self.post else "等待画面稳定")
        self.setMinimumWidth(530)
        root = QVBoxLayout(self)
        root.setContentsMargins(18,16,18,16)
        form = QFormLayout()
        form.setVerticalSpacing(10)
        root.addLayout(form)
        self.target_selector = WindowTargetSelector(self)
        self.target_selector.setup(position_keys=["region", "ignore"])
        if not self.post:
            form.addRow("绑定目标", self.target_selector)
        else:
            self.target_selector.hide()
        self.capture = QComboBox()
        self.capture.addItems(["前台模式", "后台模式"])
        form.addRow("采集方式", self.capture)
        self.mode = QComboBox()
        for key, name in MODES.items():
            self.mode.addItem(name, key)
        form.addRow("等待方式",self.mode)
        self.region = QLineEdit()
        self.region.setPlaceholderText("x,y,宽,高")
        self.ignore = QLineEdit()
        self.ignore.setPlaceholderText("如 280,0,40,60　多个矩形用分号分隔")
        form.addRow("检测区域",self.region)
        form.addRow("忽略区域",self.ignore)
        self.target = QComboBox()
        self.target.addItem("不额外检查目标", None)
        form.addRow("完成条件", self.target)
        self.controls = {}
        for name, title in (("interval_ms","采样间隔"), ("timeout_ms","总超时"),
                            ("pixel_threshold","单通道像素差"), ("confirm_frames","连续确认"),
                            ("hold_ms","最短持续")):
            lo,hi,default = RANGES[name]
            control = self.controls[name] = QSpinBox()
            control.setRange(lo,hi)
            control.setSuffix(" ms" if name.endswith("_ms") else "")
            control.setValue(default)
            form.addRow(title, control)
        row = QHBoxLayout()
        self.changed, self.stable = QDoubleSpinBox(), QDoubleSpinBox()
        for title, control in (("变化至少", self.changed), ("稳定低于", self.stable)):
            if control is self.stable:
                row.addSpacing(16)
            row.addWidget(QLabel(title))
            control.setDecimals(4)
            control.setRange(.0001,100)
            control.setSuffix(" %")
            row.addWidget(control)
        form.addRow("有效像素占比",row)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setMinimumHeight(64)
        root.addWidget(self.hint)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.button(QDialogButtonBox.Ok).setText("确定")
        box.button(QDialogButtonBox.Cancel).setText("取消")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        root.addWidget(box)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.controls["confirm_frames"].valueChanged.connect(self.refresh)
        self.set_node_item(node_item, post)

    def set_node_item(self, node_item, post=None):
        self._node_item = node_item
        params = post if self.post else getattr(node_item, "params", {})
        params = params or {}
        if not self.post:
            self.target_selector.set_node_item(node_item)
            self.target_selector.load_from_params(params)
        self.capture.setCurrentText(params.get("识别模式","前台模式"))
        self.mode.setCurrentIndex(max(0,self.mode.findData(params.get("mode","change_then_stable"))))
        self.region.setText(_format(params.get("region",[0,0,320,240])))
        self.ignore.setText("; ".join(_format(r) for r in params.get("ignore",[])))
        self.target.clear()
        self.target.addItem("不额外检查目标",None)
        scene = node_item.scene() if node_item and hasattr(node_item,"scene") else None
        for number, item in getattr(scene, "nodes", {}).items():
            if item.spec.name in ("图片","颜色","OCR") and not item.params.get("使用传入参数"):
                self.target.addItem(f"{number} · {item.spec.name}　{getattr(item, 'card_id', '')}",int(number))
        if params.get("target_node"):
            index = self.target.findData(params["target_node"])
            if index < 0:
                self.target.addItem(f"缺失节点 {params['target_node']}",params["target_node"])
                index = self.target.count()-1
            self.target.setCurrentIndex(index)
        self.changed.setValue(float(params.get("change_threshold",.05))*100)
        self.stable.setValue(float(params.get("stable_threshold",.02))*100)
        for key, control in self.controls.items():
            control.setValue(params.get(key,RANGES[key][2]))
        self.refresh()

    def refresh(self):
        mode = self.mode.currentData()
        required = self.controls["confirm_frames"].value()
        self.changed.setEnabled(mode in ("change","change_then_stable"))
        self.stable.setEnabled(mode not in ("change","visible"))
        self.controls["confirm_frames"].setEnabled(mode != "change")
        self.controls["hold_ms"].setEnabled(mode != "change")
        message = (f"连续 {required} 张不同画面命中目标后放行。" if mode == "visible" else
                   "与基线相比达到变化门槛后放行。" if mode == "change" else
                   f"连续 {required} 次相邻画面比较合格，至少需要 {required+1} 张不同的采样。")
        self.hint.setText(message+" 区域使用原始像素，绑定时相对客户区。目标条件按同帧识别，不触发点击。")

    def _save_to_node(self):
        params = {}
        params.update(mode=self.mode.currentData(), region=_parse(self.region.text()),
                      ignore=[_parse(s) for s in self.ignore.text().replace("；",";").split(";") if s.strip()],
                      change_threshold=round(self.changed.value()/100,6),
                      stable_threshold=round(self.stable.value()/100,6),
                      pixel_threshold=self.controls["pixel_threshold"].value(),
                      confirm_frames=self.controls["confirm_frames"].value(),
                      interval_ms=self.controls["interval_ms"].value(),
                      hold_ms=self.controls["hold_ms"].value(), timeout_ms=self.controls["timeout_ms"].value())
        params["识别模式"] = self.capture.currentText()
        if self.target.currentData() is not None:
            if self.target.currentText().startswith("缺失"):
                raise ValueError("target_node 目标卡已删除，请重新选择。")
            params["target_node"] = self.target.currentData()
        validate(params)
        if not self.post:
            if self.target_selector.is_enabled() and not self.target_selector.selected_info():
                raise ValueError("请先选择有效目标窗口。")
            self.target_selector.save_to_params(params)
            node = self._node_item
            for key in KEYS | {"绑定目标窗口", "目标窗口"}:
                node.params.pop(key, None)
            node.params.update(params)
            node.update()
            scene = node.scene()
            if getattr(scene, "_dirty_callback", None):
                scene._dirty_callback()
        self.value = params

    def accept(self):
        try:
            self._save_to_node()
        except (ValueError, TypeError) as exc:
            QMessageBox.warning(self, "等待设置无效", str(exc))
            return
        super().accept()


def show_editor(view, node):
    if StabilityDialog(view, node).exec():
        from .dialog_behavior import _trigger_global_save
        _trigger_global_save(view)
