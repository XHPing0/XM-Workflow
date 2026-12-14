"""Visible, opt-in demonstration of client clicks. No global keyboard input or hooks."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as wt
from functools import cache
from secrets import token_urlsafe
import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout)

from .targets import _client

BUTTONS = {1: "左键", 2: "右键", 4: "中键"}
KEYS = ["Enter", "Tab", "Esc", "Space", "Up", "Down", "Left", "Right", "Backspace",
        *[f"F{i}" for i in range(1, 13)], *"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"]


class Gesture:
    """Discard incomplete clicks and presses that leave the target."""
    def __init__(self):
        self.ready = False
        self.down = None
        self.path = []

    def tick(self, now, point, buttons):
        if point is None or len(buttons) > 1:
            self.ready = False
            self.down = None
            return
        if self.down:
            start, origin, key = self.down
            if buttons and buttons[0] != key:
                self.ready = False
                self.down = None
                return
            last = self.path[-1][1] if self.path else origin
            if (max(abs(a - b) for a, b in zip(last, point)) > 3
                    and (not self.path or now - self.path[-1][0] >= 50) and len(self.path) < 32):
                self.path.append([now, point])
            if not buttons:
                self.down = None
                return {"start": start, "end": now, "button": key, "point": origin,
                        "path": self.path, "end_point": point}
        elif not buttons:
            self.ready = True
        elif self.ready:
            self.down = now, point, buttons[0]
            self.path = []


@cache
def _user32():
    user = ct.WinDLL("user32")
    user.GetForegroundWindow.restype = wt.HWND
    user.WindowFromPoint.restype = wt.HWND
    user.GetAncestor.restype = wt.HWND
    return user


def _sample(hwnd):
    # Poll mouse *buttons only*, and only while the bound client is under the pointer.
    user = _user32()
    if user.GetForegroundWindow() != hwnd:
        return None, []
    cursor = wt.POINT()
    if not user.GetCursorPos(ct.byref(cursor)):
        return None, []
    under = user.WindowFromPoint(cursor)
    if not under or user.GetAncestor(wt.HWND(under), 2) != hwnd:
        return None, []
    rect = _client(hwnd)
    if rect:
        x, y = cursor.x - rect[0], cursor.y - rect[1]
        if 0 <= x < rect[2] and 0 <= y < rect[3]:
            return [x, y], [name for code, name in BUTTONS.items() if user.GetAsyncKeyState(code) & 0x8000]
    return None, []


class Demonstration(QDialog):
    def __init__(self, parent, targets, seconds, is_busy):
        super().__init__(parent, Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setWindowTitle("XM · 录制示范")
        self.setMinimumWidth(370)
        self.targets = targets
        self.target_id = targets.target_id
        self.is_busy = is_busy
        self.demo_id = token_urlsafe(16)
        self.seconds = seconds
        self.state = "requested"
        self.gesture = Gesture()
        self.steps = []
        self.reason = ""
        self.deadline = time.monotonic() + 120
        panel = QVBoxLayout(self)
        self.heading = QLabel()
        self.heading.setTextFormat(Qt.PlainText)
        self.heading.setWordWrap(True)
        self.heading.setText(f"目标  {targets.item['title'][:60]}  (PID {targets.item['pid']})")
        panel.addWidget(self.heading)
        help_text = QLabel(f"开始后，切换到目标窗口示范点击或拖动，最长 {seconds} 秒。\n"
                          "只记录目标客户区内的鼠标操作。按键请在这里添加。\n"
                          "结束后智能体可读取操作并生成流程预览。")
        panel.addWidget(help_text)
        self.info = QLabel("等待你开始录制")
        panel.addWidget(self.info)
        row = QHBoxLayout()
        self.key = QComboBox()
        self.key.addItems(KEYS)
        self.insert = QPushButton("添加按键")
        self.insert.setEnabled(False)
        self.insert.clicked.connect(self.add_key)
        row.addWidget(self.key)
        row.addWidget(self.insert)
        panel.addLayout(row)
        actions = QHBoxLayout()
        self.start = QPushButton("开始录制")
        self.start.clicked.connect(self.begin)
        self.finish = QPushButton("结束并分享步骤")
        self.finish.setEnabled(False)
        self.finish.clicked.connect(lambda: self.stop())
        cancel = QPushButton("丢弃")
        cancel.clicked.connect(self.reject)
        for button in (self.start, self.finish, cancel):
            actions.addWidget(button)
        panel.addLayout(actions)
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)

    def begin(self):
        if self.state != "requested":
            return
        if self.is_busy():
            self.info.setText("请先停止运行中的工作流。")
            return
        try:
            self.targets.check(self.target_id)
        except ValueError as exc:
            self.stop(str(exc), discard=True)
            return
        self.state = "recording"
        self.started = time.monotonic()
        self.deadline = self.started + self.seconds
        self.start.setEnabled(False)
        self.insert.setEnabled(True)
        self.finish.setEnabled(True)
        self.timer.start(12)
        self.tick()

    def add_key(self):
        if self.state == "recording":
            t = int((time.monotonic() - self.started) * 1000)
            self.append({"key": self.key.currentText(), "start": t, "end": t})

    def append(self, step):
        self.steps.append(step)
        if len(self.steps) >= 100:
            self.stop("已录满 100 个动作。")

    def tick(self):
        now = time.monotonic()
        if now >= self.deadline:
            self.stop("已到时限。", discard=self.state == "requested")
            return
        if self.state != "recording":
            return
        try:
            if self.is_busy():
                raise ValueError("工作流开始运行，示范已取消。")
            window = self.targets.check(self.target_id)
            point, buttons = _sample(window["hwnd"])
            gesture = self.gesture.tick(int((now - self.started) * 1000), point, buttons)
            if gesture:
                self.append(gesture)
            self.info.setText(f"录制中 · 剩余 {int(self.deadline - now) + 1} 秒 · 已收集 {len(self.steps)} 个动作")
        except Exception as exc:
            self.stop(str(exc), discard=True)

    def stop(self, reason="", discard=False):
        self.timer.stop()
        self.reason = reason
        self.state = "cancelled" if discard else "finished"
        if discard:
            self.steps.clear()
        self.hide()

    def reject(self):
        self.stop("本次示范已丢弃。", discard=True)

    def status(self):
        return {"demo_id": self.demo_id, "state": self.state, "step_count": len(self.steps),
                "reason": self.reason, "seconds_left": max(0, round(self.deadline - time.monotonic()))
                if self.timer.isActive() else 0}
