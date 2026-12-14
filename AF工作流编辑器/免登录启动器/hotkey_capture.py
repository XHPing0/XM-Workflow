"""Arm rectangle pickers with optional mouse hover before freezing the desktop."""
from __future__ import annotations

import json

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QIntValidator, QRegion
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QSpinBox, QVBoxLayout, QWidget,
)

from mainapp.quseqi import fangdaqi as picker
from mainapp.script_engine.hotkeys import HotkeySpec, hotkeys_enabled
from mainapp.zujian import app_settings, card_hotkeys, hotkey_config as hk

SETTING = "框选开始热键"
DEFAULT = "F12"
HOVER_SETTING = "框选悬停设置"
LEGACY_KEYS = {
    hk.HK_CARD_OCR_RECT, hk.HK_CARD_IMG_RANGE, hk.HK_CARD_IMG_SHOT,
    hk.HK_CARD_COLOR_RECT, hk.HK_CARD_COLOR_RANGE,
}


def valid_start_key(text):
    parts = hk.parse_hotkey(text)
    return bool(parts and "ESC" not in parts and "ESCAPE" not in parts)


def cursor_near(actual, target):
    return abs(actual.x() - target.x()) <= 2 and abs(actual.y() - target.y()) <= 2


class CaptureController(QObject):
    requested = Signal(int, str)

    def __init__(self, app):
        super().__init__(app)
        self.session = None
        self.owner = None
        self.hint = None
        self.options = None
        self.move_check = None
        self.timer = None
        self.hover_point = None
        self.monitor = None
        self.handles = []
        self.generation = 0
        self.state = "idle"
        self.requested.connect(self.dispatch, Qt.QueuedConnection)
        app.aboutToQuit.connect(self.shutdown)

    def arm(self, session):
        owner = session._overlay_parent
        if not isinstance(owner, QWidget):
            owner = QApplication.activeModalWidget() or QApplication.activeWindow()
        if isinstance(owner, QWidget):
            owner = owner.window()
        self.shutdown()
        self.generation += 1
        self.session, self.owner, self.state = session, owner, "waiting"
        QApplication.instance().installEventFilter(self)
        values = app_settings.load_settings()
        if owner is not None:
            owner.installEventFilter(self)
            owner.destroyed.connect(self.owner_destroyed)
            if owner.layout() is not None:
                self.build_options(owner, values, session._bound_hwnd)
                self.hint = QLabel(owner)
                self.hint.setWordWrap(True)
                self.hint.setAccessibleName("框选状态")
                owner.layout().addWidget(self.hint)
                self.hint.show()
        text = values.get(SETTING, DEFAULT)
        if not valid_start_key(text):
            self.fail("请在软件设置中配置有效的框选开始热键，Esc 只能用于取消。")
            return
        values[SETTING] = hk.normalize_hotkey_text(text)
        if SETTING in hk.find_hotkey_conflicts(values):
            self.fail("框选开始热键与其他快捷键冲突，请在软件设置中修改。")
            return
        if not hotkeys_enabled():
            self.fail("快捷键已关闭，请先开启快捷键后重试。")
            return
        self.set_hint(f"等待 {hk.normalize_hotkey_text(text)} 开始框选，Esc 取消")
        generation = self.generation
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(lambda: self.capture(generation))
        try:
            self.monitor = card_hotkeys._acquire_monitor()
            for keys, action in ((hk.parse_hotkey(text), "capture"), (("ESC",), "cancel")):
                def callback(edge, spec, action=action):
                    if edge == "down":
                        self.requested.emit(generation, action)
                    elif edge == "hook_install_failed":
                        self.requested.emit(generation, "error")
                handle = self.monitor.subscribe(
                    HotkeySpec("keyboard", tuple(keys), ""), callback, swallow=True)
                self.handles.append(handle)
        except Exception as exc:
            self.fail(f"无法监听框选热键：{exc}")

    def build_options(self, owner, values, hwnd):
        try:
            saved = json.loads(values.get(HOVER_SETTING, "") or "{}")
            if not isinstance(saved, dict):
                saved = {}
        except (ValueError, TypeError):
            saved = {}
        self.options = QWidget(owner)
        layout = QVBoxLayout(self.options)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(6)
        self.move_check = QCheckBox("截图前移动鼠标", self.options)
        layout.addWidget(self.move_check)
        fields = QWidget(self.options)
        form = QFormLayout(fields)
        form.setContentsMargins(0, 0, 0, 0)
        coords = QHBoxLayout()
        self.x_edit, self.y_edit = QLineEdit(), QLineEdit()
        for name, edit in (("X", self.x_edit), ("Y", self.y_edit)):
            edit.setValidator(QIntValidator(-2147483648, 2147483647, edit))
            edit.setText(str(saved.get(name.lower(), "")))
            edit.setPlaceholderText("坐标")
            edit.setAccessibleName("目标坐标 " + name)
            lab = QLabel(name)
            lab.setBuddy(edit)
            coords.addWidget(lab)
            coords.addWidget(edit)
        form.addRow("目标坐标", coords)
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 10000)
        self.delay_spin.setSingleStep(100)
        self.delay_spin.setSuffix(" ms")
        self.delay_spin.setAccessibleName("移动后等待毫秒数")
        delay = saved.get("wait_ms", 500)
        self.delay_spin.setValue(delay if type(delay) is int else 500)
        form.addRow("移动后等待", self.delay_spin)
        from mainapp.zujian.mouse_actions import MouseActionsSettingsDialog, _ArrowComboBox
        from mainapp.zujian.lang_table import v as lv
        self.inject_combo = _ArrowComboBox()
        for mode in MouseActionsSettingsDialog._INJECT_MODE_FRONT_OPTIONS:
            self.inject_combo.addItem(lv(mode), mode)
        index = self.inject_combo.findData(saved.get("inject_mode", "普通键鼠"))
        self.inject_combo.setCurrentIndex(max(0, index))
        self.inject_combo.setAccessibleName("鼠标注入模型")
        form.addRow("注入模型", self.inject_combo)
        space = "绑定窗口客户区坐标（物理像素）" if hwnd else "屏幕坐标（物理像素，支持副屏负坐标）"
        space_label = QLabel(space)
        space_label.setWordWrap(True)
        form.addRow(space_label)
        layout.addWidget(fields)
        fields.setEnabled(False)
        self.move_check.toggled.connect(fields.setEnabled)
        note = QLabel("修改开始热键：软件设置 → 快捷键 → 屏幕框选")
        note.setWordWrap(True)
        layout.addWidget(note)
        owner.layout().addWidget(self.options)
        self.options.show()

    def set_hint(self, text):
        if self.hint is not None:
            self.hint.setText(text)

    def release_keys(self):
        monitor, handles = self.monitor, self.handles
        self.monitor, self.handles = None, []
        if monitor is not None:
            try:
                for handle in handles:
                    monitor.unsubscribe(handle)
            finally:
                card_hotkeys._release_monitor()

    def dispatch(self, generation, action):
        if generation != self.generation or self.state not in ("waiting", "preparing", "hovering"):
            return
        if action == "cancel":
            self.cancel()
            return
        if action == "error":
            self.fail("全局键盘监听失败，请检查权限或重新启动编辑器。")
            return
        if self.state != "waiting":
            return
        move_mouse = self.move_check is not None and self.move_check.isChecked()
        try:
            if move_mouse:
                if not self.x_edit.hasAcceptableInput() or not self.y_edit.hasAcceptableInput():
                    raise ValueError("请填写有效的整数坐标 X 和 Y")
                x, y = int(self.x_edit.text()), int(self.y_edit.text())
            hwnd = self.session._bound_hwnd
            self.state = "preparing"
            if self.options is not None:
                self.options.setEnabled(False)
            wait_ms = 60
            if hwnd:
                if not picker.ctypes.windll.user32.IsWindow(picker.wintypes.HWND(hwnd)):
                    raise ValueError("绑定窗口已失效，请重新绑定")
                # shortcut: allow 300 ms for restore animation; detect readiness if slower restores need support.
                if picker.ctypes.windll.user32.IsIconic(picker.wintypes.HWND(hwnd)):
                    wait_ms = 300
                picker._bring_window_to_front(hwnd)
                if generation != self.generation:
                    return
                if int(picker.ctypes.windll.user32.GetForegroundWindow() or 0) != hwnd:
                    raise ValueError("无法激活绑定窗口，请先切换到目标窗口后重试")
            if move_mouse:
                point = QPoint(x, y)
                if hwnd:
                    rect = picker._get_client_rect_screen(hwnd)
                    if rect is None or rect.isEmpty() or not (0 <= x < rect.width() and 0 <= y < rect.height()):
                        raise ValueError("坐标超出绑定窗口客户区，请重新填写")
                    point += rect.topLeft()
                if not any(rect.contains(point) for rect in picker._x6619()):
                    raise ValueError("坐标不在任何显示器内，请重新填写")
                from mainapp.worker.shibiecesi import mouse_test
                mode = self.inject_combo.currentData()
                # Use the same foreground move and driver fallback as the mouse card.
                if not mouse_test._send_mouse_move_foreground_inject(
                        point.x(), point.y(), mode, mouse_test._get_tick_ms()):
                    raise ValueError("鼠标卡片移动接口执行失败，请检查注入模型、驱动或权限")
                if not cursor_near(picker._x0140(), point):
                    raise ValueError("鼠标未能移动到目标位置，请检查鼠标限制或权限")
                self.hover_point = point
                self.state = "hovering"
                self.options.setEnabled(False)
                wait_ms = self.delay_spin.value()
                saved = json.dumps({"x": x, "y": y, "wait_ms": wait_ms, "inject_mode": mode}, ensure_ascii=False)
                app_settings.update_setting(HOVER_SETTING, saved)
                self.set_hint(f"鼠标已移动，等待 {wait_ms} 毫秒后截图，Esc 取消")
                self.timer.start(wait_ms)
            elif hwnd:
                self.set_hint("已切换到绑定窗口，等待画面刷新后截图，Esc 取消")
                self.timer.start(wait_ms)
            else:
                self.capture(generation)
        except Exception as exc:
            if generation == self.generation:
                self.retry(str(exc))

    def retry(self, message):
        if self.session is None:
            return
        if self.timer is not None:
            self.timer.stop()
        self.state = "waiting"
        self.hover_point = None
        if self.options is not None:
            self.options.setEnabled(True)
        self.set_hint(f"{message}。请再次按开始热键重试，Esc 取消")

    def capture(self, generation):
        if generation != self.generation or self.state not in ("waiting", "preparing", "hovering"):
            return
        session = self.session
        try:
            if session._bound_hwnd:
                if not picker.ctypes.windll.user32.IsWindow(picker.wintypes.HWND(session._bound_hwnd)):
                    raise ValueError("绑定窗口已失效，请重新绑定")
                if int(picker.ctypes.windll.user32.GetForegroundWindow() or 0) != session._bound_hwnd:
                    raise ValueError("等待期间目标窗口已变化，请重新开始")
            if self.state == "hovering":
                if not cursor_near(picker._x0140(), self.hover_point):
                    raise ValueError("等待期间鼠标位置发生变化")
                if session._bound_hwnd:
                    rect = picker._get_client_rect_screen(session._bound_hwnd)
                    expected = QPoint(int(self.x_edit.text()), int(self.y_edit.text()))
                    if rect is None or rect.isEmpty() or rect.topLeft() + expected != self.hover_point:
                        raise ValueError("等待期间目标窗口已变化，请重新开始")
            session._ensure_overlay()
            overlay = session._overlay
            self.capture_background(overlay)
            if not overlay._bg_screens or not overlay._frozen_ready():
                raise RuntimeError("未取得有效的屏幕画面")
        except Exception as exc:
            self.retry(f"截图失败：{exc}")
            return
        self.state = "selecting"
        self.release_keys()
        if self.hint is not None:
            self.hint.hide()
        if self.options is not None:
            self.options.hide()
        overlay._af_frame_locked = True
        try:
            self.start_overlay(overlay)
        except Exception as exc:
            self.fail(f"无法开始框选：{exc}")

    def finish(self, session):
        if self.session is not session:
            return
        self.session, self.state = None, "idle"
        QApplication.instance().removeEventFilter(self)
        self.generation += 1
        if self.timer is not None:
            self.timer.stop()
            self.timer.deleteLater()
            self.timer = None
        self.hover_point = None
        self.release_keys()
        if self.owner is not None:
            try:
                self.owner.removeEventFilter(self)
                self.owner.destroyed.disconnect(self.owner_destroyed)
            except RuntimeError:
                pass
        self.owner = None
        if self.hint is not None:
            try:
                self.hint.hide()
                self.hint.deleteLater()
            except RuntimeError:
                pass
        self.hint = None
        if self.options is not None:
            try:
                self.options.hide()
                self.options.deleteLater()
            except RuntimeError:
                pass
        self.options = self.move_check = None

    def cancel(self):
        session = self.session
        if session is not None:
            # Clean up before callbacks, which may open another picker.
            session.stop()
            session.canceled.emit()

    def shutdown(self):
        if self.session is not None:
            self.session.stop()

    def fail(self, message):
        owner = self.owner
        self.shutdown()
        QMessageBox.warning(owner, "框选未开始", message)

    def owner_destroyed(self, *_):
        self.owner = None
        self.hint = None
        self.options = self.move_check = None
        self.shutdown()

    def eventFilter(self, obj, event):
        if (self.state in ("waiting", "preparing", "hovering") and event.type() == QEvent.KeyPress
                and event.key() == Qt.Key_Escape):
            self.cancel()
            return True
        if obj is self.owner and event.type() in (QEvent.Hide, QEvent.Close):
            self.shutdown()
        return False


def _install_settings():
    from mainapp.zujian import settings_dialog as settings

    hk.HOTKEY_SETTING_KEYS = (*hk.HOTKEY_SETTING_KEYS, SETTING)
    hk.DEFAULT_HOTKEYS[SETTING] = DEFAULT
    app_settings.KEY_ORDER = (*app_settings.KEY_ORDER, SETTING)
    app_settings.DEFAULT_SETTINGS[SETTING] = DEFAULT
    app_settings._x7e69.add(SETTING)
    app_settings.EXTERNAL_KEYS = (*app_settings.EXTERNAL_KEYS, SETTING)
    app_settings.KEY_ORDER = (*app_settings.KEY_ORDER, HOVER_SETTING)
    app_settings.DEFAULT_SETTINGS[HOVER_SETTING] = ""
    app_settings.EXTERNAL_KEYS = (*app_settings.EXTERNAL_KEYS, HOVER_SETTING)

    original_conflicts = hk.find_hotkey_conflicts

    def conflicts(values):
        current = {k: hk.normalize_hotkey_text(v) for k, v in values.items()
                   if k not in LEGACY_KEYS}
        result = original_conflicts(current)
        if SETTING in current and not valid_start_key(current[SETTING]):
            result.add(SETTING)
        return result

    hk.find_hotkey_conflicts = settings.find_hotkey_conflicts = conflicts
    cls = settings.SettingsDialog
    cls._COLOR_HOTKEY_NAMES = tuple(p for p in cls._COLOR_HOTKEY_NAMES if p[0] not in LEGACY_KEYS)
    cls._IMAGE_HOTKEY_NAMES = tuple(p for p in cls._IMAGE_HOTKEY_NAMES if p[0] not in LEGACY_KEYS)
    cls._OCR_HOTKEY_NAMES = ((SETTING, "hk_capture_start"),)
    original_t = cls._t

    def translate(self, key):
        if key == "sub_card_hotkeys_ocr":
            return "屏幕框选（所有识别与 YOLO 采集）"
        if key == "hk_capture_start":
            return "框选开始热键"
        return original_t(self, key)

    cls._t = translate
    original_row = cls._hotkey_row

    def row(self, layout, key, name, last=False):
        original_row(self, layout, key, name, last=last)
        if key == SETTING:
            label = QLabel("点击框选后等待此热键；默认 F12，Esc 取消。不能与其他快捷键重复。")
            label.setWordWrap(True)
            layout.addWidget(label)
            self._capture_buttons[key].setToolTip("先点击框选，再按此键冻结画面。Esc 只能用于取消。")

    cls._hotkey_row = row

    original_text = card_hotkeys.hotkey_suffix_text

    def suffix(base, key, values=None):
        if key in LEGACY_KEYS:
            return str(base or "")
        return original_text(base, key, values)

    card_hotkeys.hotkey_suffix_text = suffix
    original_label = card_hotkeys.set_hotkey_label

    def label(button, base, key, values=None):
        result = original_label(button, base, key, values)
        if key in LEGACY_KEYS:
            button.setToolTip("点击后等待框选开始热键，Esc 取消。")
        return result

    card_hotkeys.set_hotkey_label = label

    original_init = card_hotkeys.CardHotkeyBinder.__init__

    def binder_init(self, dialog, actions=None, labels=None):
        actions = [(k, cb) for k, cb in actions or () if k not in LEGACY_KEYS]
        labels = [(SETTING if k in LEGACY_KEYS else k, cb) for k, cb in labels or ()]
        original_init(self, dialog, actions, labels)

    card_hotkeys.CardHotkeyBinder.__init__ = binder_init

    def bind(self):
        self.release()
        pairs = self._read_pairs()
        if pairs is None:
            return
        self._signature = pairs
        self.refresh_labels()
        # Label-only keys must not install a listener outside a pending selection.
        items = [(key, hk.parse_hotkey(text)) for key, text in pairs if key in self._actions]
        items = [(key, parts) for key, parts in items if parts]
        if not items:
            return
        try:
            self._monitor = card_hotkeys._acquire_monitor()
        except Exception:
            return
        for key, parts in items:
            def callback(edge, spec, key=key):
                if edge == "down":
                    self._fired.emit(key)
            try:
                self._handles.append(self._monitor.subscribe(
                    HotkeySpec("keyboard", tuple(parts), ""), callback, swallow=True))
            except Exception:
                continue
        if not self._handles:
            self.release()

    card_hotkeys.CardHotkeyBinder.bind = bind


def install_hotkey_capture():
    app = QApplication.instance()
    existing = getattr(app, "_af_hotkey_capture", None)
    if existing is not None:
        return existing
    controller = CaptureController(app)
    cls = picker.ScreenPickSession
    overlay_cls = picker._xd5c8
    original_start, original_stop = cls.start, cls.stop
    original_picked = cls._on_picked_region
    controller.capture_background = overlay_cls._capture_background
    controller.start_overlay = overlay_cls.start

    def start(self):
        if self._mode == "color":
            controller.shutdown()
            return original_start(self)
        controller.arm(self)

    def stop(self):
        controller.finish(self)
        return original_stop(self)

    def picked(self, rect, image, space=""):
        overlay = self._overlay
        if overlay is not None and getattr(overlay, "_af_frame_locked", False):
            screen_rect = rect.translated(overlay._client_rect_screen.topLeft()) if (
                space == "客户区" and overlay._client_rect_screen is not None) else rect
            missing = QRegion(screen_rect)
            for bounds, pixmap, frame in overlay._bg_screens:
                if not frame.isNull():
                    missing -= QRegion(bounds)
            if image.isNull() or not missing.isEmpty():
                controller.fail("所选区域没有完整的冻结画面，请重新点击框选。")
                return
        return original_picked(self, rect, image, space)

    def background(self):
        if not getattr(self, "_af_frame_locked", False):
            controller.capture_background(self)

    original_live_grab = overlay_cls._grab_screenshot

    def live_grab(self, rect):
        if getattr(self, "_af_frame_locked", False):
            return QImage()
        return original_live_grab(self, rect)

    _install_settings()
    cls.start, cls.stop, cls._on_picked_region = start, stop, picked
    overlay_cls._capture_background, overlay_cls._grab_screenshot = background, live_grab
    app._af_hotkey_capture = controller
    return controller
