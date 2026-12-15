"""One recording owner per editor. Local UI controls grants, target choice and retention."""
from __future__ import annotations

from collections import OrderedDict
from secrets import token_hex
from threading import RLock, Thread
from hashlib import sha256
from pathlib import Path
import time
from types import SimpleNamespace

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QToolButton

from mainapp.script_engine.framehub import FrameHub
from mainapp.script_engine.telemetry import RunClock
from mainapp.script_engine.services.shared import window_source
from .history import HistoryError, Library, options
from .recorder import Recorder


def manual_session():
    clock = RunClock()
    return SimpleNamespace(clock=clock, session_id=token_hex(16), plan=None, framehub=FrameHub(clock.start))


class Recordings:
    def __init__(self, controls, menu):
        self.controls = controls
        self.default_dir = controls.root.with_name(controls.root.name + "-XM画面历史")
        self.preference = QSettings(str(controls.root / ".xm-recordings.ini"), QSettings.IniFormat)
        self.directory_name = "XM画面历史-" + sha256(str(controls.root).encode()).hexdigest()[:12]
        chosen = str(self.preference.value("storage", "") or "")
        place = Path(chosen)
        if place.is_absolute() and len(place.drive) == 2 and place.name == self.directory_name:
            self.library = Library(place)
        else:
            self.library = Library(self.default_dir)
        self.lock = RLock()
        self.active = self.panel = self.arm = None
        from .replay_control import ReplayControl
        self.replay = ReplayControl(self)
        self.closed = False
        self.lease = 0
        self.recent = OrderedDict()
        self.target_id = ""
        self.grant = menu.addAction("允许 MCP 录制当前绑定窗口（本次绑定有效）")
        self.grant.setCheckable(True)
        self.grant.setEnabled(False)
        self.grant.toggled.connect(self._toggle)
        self.button = QToolButton(controls.window.status)
        self.button.setText("画面录制")
        self.button.clicked.connect(self.show)
        controls.window.status.addPermanentWidget(self.button)
        self.timer = QTimer(controls)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(200)
        self.recovery = Thread(target=self.library.recover, name="xm-recover-history", daemon=True)
        self.recovery.start()

    def _toggle(self, checked):
        self.target_id = self.controls.vision.targets.target_id if checked else ""
        if not checked:
            self.revoke()

    def revoke(self):
        self.target_id = ""
        self.grant.setChecked(False)
        current = self.active
        if current and current.owner in ("mcp", "demo"):
            current.stop(reason="permission_revoked")

    def refresh(self):
        v = self.controls.vision
        if not v.allowed or self.target_id and self.target_id != v.targets.target_id:
            self.revoke()
        self.grant.setEnabled(bool(v.allowed and v.targets.item))
        item = self.active
        if item and item.done.is_set() and hasattr(self.controls,"incidents"):
            self.controls.incidents.sealed(item)
        if item and not item.done.is_set():
            text = ("正在封存" if item.stopped.is_set() else
                    "等待首帧" if item.first_frame_ms is None else "● 录制中")
            if item.audio_active:
                text += " · 麦克风"
            if item.owner == "mcp" and not item.stopped.is_set():
                if not item.session.is_active:
                    item.stop(reason="session_ended")
                elif time.monotonic() > self.lease:
                    item.stop(reason="client_disconnected")
        elif self.arm:
            text = "等待工作流录制"
        else:
            text = "画面录制"
            if item and item.info["status"] in ("failed", "partial"):
                text += " · " + ("失败" if item.info["status"] == "failed" else "部分可用")
        self.button.setText(text)
        if self.panel and self.panel.isVisible():
            self.panel.refresh()
            self.panel.history.select()

    def status(self):
        current = self.active
        return {"permission": bool(self.target_id), "armed": bool(self.arm),
                "current": current.summary() if current else None}

    def start(self, session, source, settings, owner):
        with self.lock:
            if self.closed:
                raise HistoryError("CANCELLED", "编辑器正在退出。")
            current = self.active
            if current and not current.done.is_set():
                if (current.session.session_id == session.session_id and owner == current.owner and
                        source == current.source and settings == current.settings and not current.stopped.is_set()):
                    return current
                raise HistoryError("REVISION_CONFLICT", "当前仍有录制或封存任务。", "请先结束已有录制")
            if owner == "mcp" and self.arm:
                raise HistoryError("REVISION_CONFLICT", "本地已预约下一次录制。")
            if current and hasattr(self.controls,"incidents"):
                self.controls.incidents.sealed(current)
            revision = self.controls.runs.get(session.session_id, {}).get("revision")
            item = Recorder(self.library, session, source, settings, revision=revision, owner=owner)
            self.active = item
            item.start()
            if session.plan and not session.is_active:
                item.stop(reason="session_ended")
            return item

    def begin_demo(self, targets):
        source = window_source(targets.item, expected_size=targets.size, expected_dpi=targets.dpi)
        return self.start(manual_session(), source, options(targets.size), "demo")

    def local(self, targets, sid, *, microphone=False, **params):
        targets.check(targets.target_id)
        src = window_source(targets.item, expected_size=targets.size, expected_dpi=targets.dpi)
        settings = options(targets.size, **params)
        if microphone:
            if sid == "next":
                raise ValueError("语音讲解需在本次录制开始时手动开启，不可预约。")
            settings["microphone"] = True
        if sid == "next":
            with self.lock:
                if self.active and not self.active.done.is_set() or self.arm:
                    raise ValueError("已有录制或预约。")
                self.arm = (src, settings)
            return
        session = self.controls.manager.session_by_id(sid) if sid else manual_session()
        if not session or sid and not session.is_active:
            raise ValueError("会话已结束。")
        return self.start(session, src, settings, "local")

    def stop_local(self, save_tail=None):
        with self.lock:
            self.arm = None
            if self.active:
                self.active.stop(save_tail)

    def observe(self, event):
        if self.arm and event.kind == "state" and event.state == "STARTING":
            session = self.controls.manager.session_by_id(event.session_id)
            with self.lock:
                if self.arm and session:
                    src, settings = self.arm
                    self.arm = None
                    self.start(session, src, settings, "local")
        if self.active:
            self.active.observe(event)

    def start_mcp(self, session_id, target_id, **params):
        v = self.controls.vision
        if not v.allowed or not self.target_id or self.target_id != target_id:
            raise HistoryError("PERMISSION_DENIED", "当前目标没有录制授权。",
                               "请用户在编辑器的 MCP 菜单勾选当前绑定窗口的录制授权")
        session = self.controls.manager.session_by_id(session_id)
        if not session or not session.is_active:
            raise HistoryError("SESSION_MISMATCH", "运行会话已结束或不属于此工作流库。", "请查询运行状态")
        try:
            v.targets.check(target_id)
            source = window_source(v.targets.item, expected_size=v.targets.size, expected_dpi=v.targets.dpi)
        except Exception as exc:
            raise HistoryError("FRAME_UNAVAILABLE", "目标窗口无效，请重新绑定。") from exc
        if params.get("auto_clean"):
            raise HistoryError("PERMISSION_DENIED", "自动清理只能由用户在本机开启。")
        settings = options(v.targets.size, **params)
        item = self.start(session, source, settings, "mcp")
        self.lease = time.monotonic() + 15
        self.recent[item.key] = session_id
        if len(self.recent) > 128:
            self.recent.popitem(last=False)
        return {**item.summary(), "effective_settings": settings}

    def pulse(self, recording_id, session_id):
        item = self.active
        ok = bool(item and item.owner == "mcp" and item.key == recording_id and
                  session_id == item.session.session_id and not item.stopped.is_set())
        if ok:
            self.lease = time.monotonic() + 15
        return {"active": ok}

    def stop_mcp(self, recording_id, session_id, save_tail=None):
        if self.recent.get(recording_id) != session_id or not session_id:
            raise HistoryError("SESSION_MISMATCH", "录制不属于该会话或由本地用户管理。")
        if self.active and self.active.key == recording_id:
            return self.active.stop(save_tail)
        with self.library.open(recording_id) as (_, info):
            return {"recording_id": recording_id, "status": info["status"], "active": False}

    def choose_directory(self, parent=None):
        with self.lock:
            if self.arm or self.active and not self.active.done.is_set() or self.library.busy:
                raise ValueError("请先结束录制、预约和导出。")
            path = self.default_dir
            if parent:
                folder = Path(parent).resolve(strict=True)
                if not folder.is_dir() or len(folder.drive) != 2 or folder.is_relative_to(self.controls.root):
                    raise ValueError("请选择个人工作流库以外的本地文件夹。")
                path = folder / self.directory_name
                path.mkdir(exist_ok=True)
                from .documents import _regular
                _regular(path, folder=True)
            self.revoke()
            self.replay.revoke()
            self.library = Library(path)
            self.preference.setValue("storage", str(path) if parent else "")
            self.preference.sync()
            self.active = None
            self.recent.clear()
            self.recovery = Thread(target=self.library.recover, name="xm-recover-history", daemon=True)
            self.recovery.start()

    def show(self):
        panel = self.get_panel()
        if panel.tabs.currentIndex() == 0:
            panel.reload()
        else:
            panel.reload_history()
        panel.show()
        panel.raise_()

    def get_panel(self):
        if self.panel is None:
            from .recording_panel import RecordingPanel
            self.panel = RecordingPanel(self)
        return self.panel

    def show_history(self, session_id=""):
        panel = self.get_panel()
        panel.history.filter_session(session_id)
        if panel.tabs.currentIndex() != 1:
            panel.tabs.setCurrentIndex(1)
        else:
            panel.reload_history()
        panel.show()
        panel.raise_()

    def open_event(self, session_id, row):
        key = row["recording_id"]
        self.library.path(key)
        current = self.active
        if current and current.key == key and not current.done.is_set():
            raise ValueError("本次录制还在采集或封存，请在封存完成后回放。")
        player = self.get_panel().history.play_recording(key)
        player.seek_event(dict(row, session_id=session_id))
        return player

    def close(self):
        self.closed = True
        self.timer.stop()
        self.replay.close()
        self.arm = None
        if self.active:
            self.active.stop(reason="editor_exit")
            self.active.done.wait(2)
