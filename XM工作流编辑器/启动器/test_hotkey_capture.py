"""Run in a disposable editor's Qt runtime; settings and output are isolated."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import traceback
from contextlib import contextmanager
from types import SimpleNamespace

from PySide6.QtCore import QEvent, QEventLoop, QObject, QPoint, QRect, Qt, QTimer, QMetaObject, Slot
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QVBoxLayout, QWidget

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / ".xm_analysis" / "hotkey_capture_tests.json"


class FakeMonitor:
    def __init__(self):
        self.callbacks = {}
        self.counter = 0

    def subscribe(self, spec, callback, swallow=True):
        self.counter += 1
        self.callbacks[self.counter] = (spec, callback, swallow)
        return self.counter

    def unsubscribe(self, handle):
        self.callbacks.pop(handle)

    def press(self, key):
        for spec, callback, swallow in tuple(self.callbacks.values()):
            if key in spec.keys:
                callback("down", spec)


def checks():
    from mainapp.zujian import app_settings, card_hotkeys, hotkey_config as hk
    from mainapp.quseqi import fangdaqi as p

    directory = Path(tempfile.mkdtemp(prefix="hotkey_capture_", dir=ROOT / ".xm_analysis"))
    app_settings.settings_path = lambda: str(directory / "settings.ini")
    path = ROOT / "XM工作流编辑器" / "启动器" / "hotkey_capture.py"
    spec = importlib.util.spec_from_file_location("af_hotkey_capture", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    ctl = module.install_hotkey_capture()
    assert module.install_hotkey_capture() is ctl
    acquire_real, release_real = card_hotkeys._acquire_monitor, card_hotkeys._release_monitor
    monitor = FakeMonitor()
    acquired = []
    card_hotkeys._acquire_monitor = lambda: (acquired.append(1) or monitor)
    card_hotkeys._release_monitor = lambda: acquired.pop()
    warnings = []
    module.QMessageBox = SimpleNamespace(warning=lambda owner, title, text: warnings.append(text))
    owner = QDialog()
    QVBoxLayout(owner).addWidget(QLabel("测试窗口"))
    owner.show()
    app = QApplication.instance()
    app.processEvents()
    result = []
    live_start = ctl.start_overlay
    live_capture = ctl.capture_background
    order = []
    frames = []

    def fake_capture(overlay):
        order.append("capture")
        frame = QImage(500, 300, QImage.Format_ARGB32)
        frame.fill(QColor("#d73452"))
        bounds = QRect(-100, -50, 500, 300)
        overlay._bg_screens = [(bounds, QPixmap.fromImage(frame), frame)]
        overlay._bg_virtual_rect = bounds
        overlay._bg_virtual_img = frame
        frames.append(frame)

    def fake_show(overlay):
        order.append("show")
        # Invoke the patched capture method as the real start() does: it must be a no-op.
        overlay._capture_background()

    ctl.capture_background, ctl.start_overlay = fake_capture, fake_show

    def run(name, test):
        try:
            test()
            result.append({"name": name, "ok": True})
        except BaseException:
            result.append({"name": name, "ok": False, "error": traceback.format_exc()})
        finally:
            ctl.shutdown()
            app.processEvents()
            (ROOT / ".xm_analysis" / "hotkey_capture_progress.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    def begin(**kwargs):
        return p.start_screenshot_picker(parent=owner, **kwargs)

    def trigger():
        monitor.press("F12")
        app.processEvents()

    def waiting():
        order.clear()
        session = begin()
        assert session._overlay is None and ctl.state == "waiting"
        assert not order and len(monitor.callbacks) == 2
        assert "F12" in ctl.hint.text()
        assert not ctl.move_check.isChecked() and ctl.delay_spin.value() == 500
        assert ctl.x_edit.text() == ctl.y_edit.text() == ''
        app.processEvents()
        assert ctl.hint.isVisible()
        owner.grab().save(str(directory / "waiting.png"))
        trigger()
        assert order == ["capture", "show"], order
        assert ctl.state == "selecting" and not monitor.callbacks
        ctl.dispatch(ctl.generation, "capture")
        assert order == ["capture", "show"]
        assert session._overlay._grab_screenshot(QRect(0, 0, 10, 10)).isNull()

    run("wait, freeze once before show, repeat ignored, no live fallback", waiting)

    def frozen_result():
        outputs = []
        session = begin(on_picked=outputs.append)
        trigger()
        rect = QRect(10, 20, 40, 30)
        image = session._overlay._frozen_region_image(rect)
        assert image.pixelColor(0, 0).name() == "#d73452"
        session._on_picked_region(rect, image, "屏幕")
        app.processEvents()
        assert len(outputs) == 1 and outputs[0].rect == rect and outputs[0].space == "屏幕"
        assert outputs[0].image.pixelColor(0, 0).name() == "#d73452"
        assert ctl.state == "idle" and not monitor.callbacks

    run("frozen pixels and screen result contract", frozen_result)

    def cancel_replace():
        callbacks = []
        session = begin(on_canceled=lambda: callbacks.append("cancel"))
        old_generation = ctl.generation
        replacement = begin()
        ctl.dispatch(old_generation, "capture")
        assert ctl.session is replacement and ctl.state == "waiting"
        replacement.stop()
        assert not callbacks and not monitor.callbacks
        session = begin(on_canceled=lambda: callbacks.append("cancel"))
        monitor.press("ESC")
        app.processEvents()
        assert callbacks == ["cancel"] and ctl.state == "idle"
        session.stop()
        assert callbacks == ["cancel"]
        begin()
        owner.hide()
        assert ctl.state == "idle" and not monitor.callbacks
        owner.show()
        app.processEvents()

    run("replacement, stale queue, Esc exactly once, hide cleanup", cancel_replace)

    def capture_failure():
        outputs = []
        begin(on_picked=outputs.append)
        def broken(overlay):
            overlay._bg_screens = []
            overlay._bg_virtual_img = QImage()
        ctl.capture_background = broken
        trigger()
        assert ctl.state == "waiting" and "失败" in ctl.hint.text()
        assert not outputs and len(monitor.callbacks) == 2
        ctl.capture_background = fake_capture
        trigger()
        assert ctl.state == "selecting"
        ctl.session._on_picked_region(QRect(800, 800, 10, 10), frames[-1], "屏幕")
        assert not outputs and ctl.state == "idle" and warnings

    run("failed freeze can retry; incomplete screen coverage rejected", capture_failure)

    def settings_test():
        from mainapp.zujian.settings_dialog import SettingsDialog
        dialog = SettingsDialog()
        assert module.SETTING in dialog._capture_buttons
        assert not module.LEGACY_KEYS.intersection(dialog._capture_buttons)
        dialog._capture_buttons[module.SETTING].set_hotkey_text("Ctrl+Shift+F12")
        assert dialog._refresh_conflicts()
        values = dialog._gather_values()
        legacy = hk.HK_CARD_OCR_RECT
        values[legacy] = "F9"
        app_settings.save_settings(values)
        loaded = app_settings.load_settings()
        assert loaded[module.SETTING] == "Ctrl+Shift+F12"
        assert loaded[legacy] == "F9"
        assert module.SETTING in hk.find_hotkey_conflicts({module.SETTING: "Esc"})
        assert module.SETTING in hk.find_hotkey_conflicts({module.SETTING: "F2", "热键重命名": "F2"})
        assert not hk.find_hotkey_conflicts({module.SETTING: "F12", legacy: "F12"})
        dialog.show()
        app.processEvents()
        scroll = dialog.findChild(__import__("PySide6.QtWidgets", fromlist=["QScrollArea"]).QScrollArea)
        scroll.ensureWidgetVisible(dialog._capture_buttons[module.SETTING])
        app.processEvents()
        dialog.grab().save(str(directory / "settings.png"))
        dialog.hide()
        app_settings.save_settings({module.SETTING: "F12"})

    run("settings UI, custom key persistence, legacy preserved, conflicts and Esc", settings_test)

    def binder_test():
        app_settings.save_settings({hk.HK_CARD_OCR_RECT: "F12", module.SETTING: "F12"})
        events = []
        binder = card_hotkeys.bind_card_hotkeys(owner, [(hk.HK_CARD_OCR_RECT, lambda: events.append(1))],
                                               [(hk.HK_CARD_OCR_RECT, lambda v: events.append("label"))])
        binder.bind()
        assert not monitor.callbacks and events == ["label"]
        assert card_hotkeys.hotkey_suffix_text("框选", hk.HK_CARD_OCR_RECT) == "框选"
        binder.release()

    run("legacy rectangle subscriptions removed; label-only binder stays passive", binder_test)

    def next_key():
        begin()
        app_settings.save_settings({module.SETTING: "F9"})
        trigger()
        assert ctl.state == "selecting"
        ctl.shutdown()
        begin()
        assert "F9" in ctl.hint.text()
        trigger()
        assert ctl.state == "waiting"
        monitor.press("F9")
        app.processEvents()
        assert ctl.state == "selecting"
        ctl.shutdown()
        app_settings.save_settings({module.SETTING: "F12"})

    run("key changes affect the next wait, not the armed session", next_key)

    def point_and_destroy():
        begin()
        original = p.ScreenPickSession._start_overlay_now
        starts = []
        try:
            p.ScreenPickSession._start_overlay_now = lambda session: starts.append(session._mode)
            point = p.start_color_picker(parent=owner)
            assert starts == ["color"] and ctl.state == "idle" and not monitor.callbacks
            point.stop()
        finally:
            p.ScreenPickSession._start_overlay_now = original
        temporary_owner = QDialog()
        QVBoxLayout(temporary_owner)
        p.start_screenshot_picker(parent=temporary_owner)
        from shiboken6 import delete
        delete(temporary_owner)
        assert ctl.state == "idle" and not monitor.callbacks

    run("single-point picker stays immediate; destroying owner clears pending selection", point_and_destroy)

    def real_monitor():
        fake_acquire, fake_release = card_hotkeys._acquire_monitor, card_hotkeys._release_monitor
        card_hotkeys._acquire_monitor, card_hotkeys._release_monitor = acquire_real, release_real
        try:
            begin()
            actual = ctl.monitor
            assert actual is not None and len(actual._subscriptions) == 2
            actual._process_key("F12", True)
            actual._process_key("F12", True)
            app.processEvents()
            assert ctl.state == "selecting", warnings
            assert not actual._subscriptions
            assert card_hotkeys._USERS == 0 and card_hotkeys._MONITOR is None
            ctl.shutdown()
        finally:
            ctl.shutdown()
            card_hotkeys._acquire_monitor, card_hotkeys._release_monitor = fake_acquire, fake_release

    run("real global monitor subscribes, dispatches once and fully releases", real_monitor)

    def client_contract():
        with fake_pointer() as pointer:
            outputs = []
            order.clear()
            session = begin(on_picked=outputs.append, bound_hwnd=123)
            assert not ctl.move_check.isChecked()
            started = time.perf_counter()
            trigger()
            assert ctl.state == 'preparing' and ctl.timer.interval() == 60
            assert session._overlay is None and not order and not ctl.options.isEnabled()
            trigger()
            assert pointer['calls'] == ['activate'] and len(monitor.callbacks) == 2
            wait(100)
            assert time.perf_counter() - started >= .06
            assert order == ['capture', 'show'] and ctl.state == 'selecting'
            assert not monitor.callbacks and pointer['point'] == QPoint()
            session._overlay._client_rect_screen = QRect(100, 100, 200, 100)
            rect = QRect(10, 10, 20, 20)
            session._on_picked_region(rect, frames[-1].copy(0, 0, 20, 20), "客户区")
            app.processEvents()
            assert outputs[0].rect == rect and outputs[0].space == "客户区"

    def wait(ms):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    @contextmanager
    def fake_pointer():
        from mainapp.worker.shibiecesi import mouse_test
        original_move = mouse_test._send_mouse_move_foreground_inject
        native = p.ctypes.windll.user32
        names = ('_x6cc4', '_x0140', '_x6619', '_bring_window_to_front', '_get_client_rect_screen')
        originals = {name: getattr(p, name) for name in names}
        is_window, foreground = native.IsWindow, native.GetForegroundWindow
        state = {'point': QPoint(), 'alive': True, 'blocked': False, 'sent': True, 'modes': [], 'foreground': 999,
                 'activate_ok': True,
                 'rect': QRect(100, 80, 200, 100), 'calls': []}
        def move(x, y):
            state['calls'].append('move')
            if not state['blocked']:
                state['point'] = QPoint(x, y)
        def activate(hwnd):
            state['calls'].append('activate')
            if state['activate_ok']:
                state['foreground'] = hwnd
            state['rect'] = QRect(300, 200, 200, 100)
        p._x6cc4 = move
        def card_move(x, y, mode, tick=0):
            state['modes'].append(mode)
            move(x, y)
            return state['sent']
        mouse_test._send_mouse_move_foreground_inject = card_move
        p._x0140 = lambda: QPoint(state['point'])
        p._x6619 = lambda: [QRect(-800, 0, 800, 600), QRect(0, 0, 1000, 700)]
        p._bring_window_to_front = activate
        p._get_client_rect_screen = lambda hwnd: QRect(state['rect']) if state['alive'] else None
        native.IsWindow = lambda hwnd: state['alive']
        native.GetForegroundWindow = lambda: state['foreground']
        try:
            yield state
        finally:
            for name, value in originals.items():
                setattr(p, name, value)
            native.IsWindow, native.GetForegroundWindow = is_window, foreground
            mouse_test._send_mouse_move_foreground_inject = original_move

    run('bound window activates without mouse movement, waits 60ms, freezes once and returns client coordinates', client_contract)

    def bound_failures():
        with fake_pointer() as pointer:
            for failure in ('invalid', 'activation', 'closed-during-wait', 'focus-during-wait'):
                order.clear()
                pointer.update(alive=failure != 'invalid', activate_ok=failure != 'activation',
                               foreground=999, calls=[])
                session = begin(bound_hwnd=123)
                trigger()
                if failure.endswith('during-wait'):
                    assert ctl.state == 'preparing'
                    if failure == 'closed-during-wait':
                        pointer['alive'] = False
                    else:
                        pointer['foreground'] = 999
                    wait(100)
                assert ctl.state == 'waiting' and ctl.options.isEnabled(), failure
                assert not order and session._overlay is None and len(monitor.callbacks) == 2
                assert '重试' in ctl.hint.text()
                pointer.update(alive=True, activate_ok=True)
                trigger()
                assert ctl.state == 'preparing'
                wait(100)
                assert ctl.state == 'selecting' and order == ['capture', 'show'], failure
                ctl.shutdown()

    run('invalid window, activation denial, closing or losing focus during wait prevent capture and allow retry', bound_failures)

    def bound_custom_key():
        with fake_pointer() as pointer:
            app_settings.save_settings({module.SETTING: 'Ctrl+Shift+F12'})
            try:
                for start in (p.start_screenshot_picker, p.start_region_picker):
                    order.clear()
                    pointer['calls'].clear()
                    session = start(parent=owner, bound_hwnd=123)
                    spec, callback, swallow = next(iter(monitor.callbacks.values()))
                    assert spec.keys == ('CTRL', 'SHIFT', 'F12') and swallow
                    callback('down', spec)
                    app.processEvents()
                    assert ctl.state == 'preparing' and session._overlay is None
                    wait(100)
                    assert ctl.state == 'selecting' and pointer['calls'] == ['activate']
                    assert order == ['capture', 'show']
                    ctl.shutdown()
            finally:
                app_settings.save_settings({module.SETTING: 'F12'})

    run('custom start key activates bound windows for screenshot and region sessions', bound_custom_key)

    def activation_reentry():
        with fake_pointer():
            activate = p._bring_window_to_front
            for action in ('capture', 'cancel', 'replace'):
                order.clear()
                session = begin(bound_hwnd=123)
                generation = ctl.generation
                def reenter(hwnd):
                    activate(hwnd)
                    if action == 'replace':
                        begin()
                    else:
                        ctl.dispatch(generation, action)
                p._bring_window_to_front = reenter
                trigger()
                wait(100)
                if action == 'capture':
                    assert ctl.state == 'selecting' and order == ['capture', 'show']
                else:
                    assert not order and session._overlay is None
                    assert ctl.state == ('waiting' if action == 'replace' else 'idle')
                ctl.shutdown()

    run('repeat, cancel and replace during window activation cannot revive an old session', activation_reentry)

    def enable_move(x, y, ms=40):
        ctl.move_check.setChecked(True)
        ctl.x_edit.setText(str(x))
        ctl.y_edit.setText(str(y))
        ctl.delay_spin.setValue(ms)
        ctl.inject_combo.setCurrentIndex(ctl.inject_combo.findData('普通键鼠'))

    def hover_sequence():
        with fake_pointer() as pointer:
            order.clear()
            session = begin(bound_hwnd=123)
            assert not ctl.move_check.isChecked()
            enable_move(10, 20, 80)
            started = time.perf_counter()
            trigger()
            assert ctl.state == 'hovering' and session._overlay is None
            assert pointer['calls'] == ['activate', 'move']
            assert pointer['point'] == QPoint(310, 220)
            assert not order and len(monitor.callbacks) == 2
            trigger()
            assert pointer['calls'] == ['activate', 'move']
            wait(120)
            assert time.perf_counter() - started >= .08
            assert order == ['capture', 'show'] and ctl.state == 'selecting'
            ctl.shutdown()
            begin()
            assert not ctl.move_check.isChecked()
            assert (ctl.x_edit.text(), ctl.y_edit.text(), ctl.delay_spin.value()) == ('10', '20', 80)
            owner.grab().save(str(directory / 'hover_options.png'))

    run('activate then resolve current client origin, move, wait once, freeze; last values remembered', hover_sequence)

    def negative_and_zero():
        with fake_pointer() as pointer:
            order.clear()
            begin()
            enable_move(-120, 30, 0)
            trigger()
            wait(10)
            assert pointer['point'] == QPoint(-120, 30) and pointer['calls'] == ['move']
            assert order == ['capture', 'show'] and ctl.state == 'selecting'

    run('unbound negative physical screen coordinate and zero delay', negative_and_zero)

    def hover_cancel():
        with fake_pointer():
            for moving in (False, True):
                for action in ('Esc', 'QtEscape', 'replace', 'hide', 'close', 'destroy', 'shutdown'):
                    order.clear()
                    window = QDialog()
                    QVBoxLayout(window)
                    window.show()
                    app.processEvents()
                    session = p.start_screenshot_picker(parent=window, bound_hwnd=123)
                    if moving:
                        enable_move(10, 20, 40)
                    generation = ctl.generation
                    trigger()
                    assert ctl.state == ('hovering' if moving else 'preparing')
                    if action == 'Esc':
                        monitor.press('ESC')
                        app.processEvents()
                    elif action == 'QtEscape':
                        from PySide6.QtGui import QKeyEvent
                        app.sendEvent(ctl.x_edit, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
                        assert window.isVisible(), 'Esc must cancel selection without closing its settings dialog'
                    elif action == 'replace':
                        begin()
                    elif action == 'hide':
                        window.hide()
                    elif action == 'close':
                        window.close()
                    elif action == 'destroy':
                        from shiboken6 import delete
                        delete(window)
                    else:
                        ctl.shutdown()
                    wait(100)
                    ctl.capture(generation)
                    assert not order, (moving, action, order)
                    assert session._overlay is None
                    ctl.shutdown()
                    if action != 'destroy':
                        window.hide()

    run('Esc, Qt Escape, replace, hide, close, destruction and shutdown cancel both activation and hover timers', hover_cancel)

    def bad_hover_targets():
        with fake_pointer() as pointer:
            for label, hwnd, x, y, alive, blocked in (
                ('blank', 0, '', '', True, False),
                ('offscreen', 0, 2000, 2000, True, False),
                ('client-outside', 123, 201, 20, True, False),
                ('invalid-window', 123, 10, 20, False, False),
                ('move-failed', 0, 10, 20, True, True),
            ):
                pointer.update(alive=alive, blocked=blocked, point=QPoint())
                order.clear()
                begin(bound_hwnd=hwnd)
                enable_move(x, y)
                ctl.dispatch(ctl.generation, 'capture')
                assert ctl.state == 'waiting' and not order, label
                assert '重试' in ctl.hint.text()
                ctl.shutdown()
            pointer.update(alive=True, blocked=False)
            for change in ('cursor', 'window', 'focus'):
                order.clear()
                begin(bound_hwnd=123)
                enable_move(10, 20)
                ctl.dispatch(ctl.generation, 'capture')
                ctl.timer.stop()
                if change == 'cursor': pointer['point'] = QPoint()
                if change == 'window': pointer['alive'] = False
                if change == 'focus': pointer['foreground'] = 999
                ctl.capture(ctl.generation)
                assert ctl.state == 'waiting' and not order, change
                pointer['alive'] = True
                pointer['foreground'] = 123
                ctl.shutdown()

    run('invalid coordinates/window/move and changed cursor/window/focus prevent capture', bad_hover_targets)

    def hover_capture_retry():
        with fake_pointer():
            order.clear()
            begin()
            enable_move(10, 20, 10)
            def broken(overlay):
                overlay._bg_screens = []
                overlay._bg_virtual_img = QImage()
            ctl.capture_background = broken
            try:
                ctl.dispatch(ctl.generation, 'capture')
                ctl.timer.stop()
                ctl.capture(ctl.generation)
                assert ctl.state == 'waiting' and ctl.options.isEnabled()
                assert ctl.move_check.isChecked() and not order
            finally:
                ctl.capture_background = fake_capture
            ctl.dispatch(ctl.generation, 'capture')
            ctl.timer.stop()
            ctl.capture(ctl.generation)
            assert ctl.state == 'selecting' and order == ['capture', 'show']

    run('hover freeze failure returns to editable waiting state and retries', hover_capture_retry)

    def mouse_card_injection():
        with fake_pointer() as pointer:
            from mainapp.zujian.mouse_actions import MouseActionsSettingsDialog
            begin()
            assert [ctl.inject_combo.itemData(i) for i in range(ctl.inject_combo.count())] == list(MouseActionsSettingsDialog._INJECT_MODE_FRONT_OPTIONS)
            ctl.shutdown()
            for mode in MouseActionsSettingsDialog._INJECT_MODE_FRONT_OPTIONS:
                order.clear()
                begin()
                enable_move(10, 20)
                ctl.inject_combo.setCurrentIndex(ctl.inject_combo.findData(mode))
                ctl.dispatch(ctl.generation, 'capture')
                assert pointer['modes'][-1] == mode and ctl.state == 'hovering'
                ctl.timer.stop()
                assert json.loads(app_settings.load_settings()[module.HOVER_SETTING])['inject_mode'] == mode
                pointer['point'] = QPoint(12, 19)
                ctl.capture(ctl.generation)
                assert ctl.state == 'selecting' and order == ['capture', 'show']
                ctl.shutdown()
            begin()
            enable_move(10, 20)
            pointer['sent'] = False
            ctl.dispatch(ctl.generation, 'capture')
            assert ctl.state == 'waiting' and '接口执行失败' in ctl.hint.text()

    run('same mouse-card injection choices and function, saved mode, 2px tolerance and send failure', mouse_card_injection)

    def entrances():
        from mainapp.zujian.ocr_recognition import OcrRecognitionSettingsDialog
        from mainapp.zujian.image_recognition import ImageRecognitionSettingsDialog
        from mainapp.zujian.color_recognition import ColorRecognitionSettingsDialog
        from mainapp.zujian.change_recognition import ChangeRecognitionSettingsDialog
        from mainapp.zujian.yolo_workbench import PageCapture
        rect = QRect(10, 20, 40, 30)
        image = frames[-1].copy(0, 0, 40, 30)

        def exercise(dialog, action, verify):
            dialog.show()
            dialog.activateWindow()
            app.processEvents()
            action()
            assert ctl.state == "waiting", type(dialog).__name__
            app.processEvents()
            dialog.grab().save(str(directory / (type(dialog).__name__ + "_waiting.png")))
            trigger()
            assert ctl.state == "selecting"
            ctl.session._on_picked_region(rect, image, "屏幕")
            app.processEvents()
            verify()
            dialog._behavior_dirty = False
            dialog.hide()

        ocr = OcrRecognitionSettingsDialog()
        assert 'F12' not in ocr.btn_recognize.text()
        ocr._run_ocr_on_qimage = lambda image: "悬停提示测试"
        exercise(ocr, ocr._on_recognize_clicked, lambda: (
            require(ocr.range_edit.text() == "10,20,40,30"), require(ocr.text_edit.text() == "悬停提示测试")))
        img = ImageRecognitionSettingsDialog()
        assert 'F12' not in img.pick_range_btn.text() and 'F12' not in img.screenshot_btn.text()
        exercise(img, img._start_pick_rec_range, lambda: require(img.rec_range_edit.text() == "10,20,40,30"))
        images = []
        img._capture_once_to_ui = lambda **kw: images.append(kw.get("pixmap"))
        exercise(img, img._start_pick_img_range, lambda: (
            require(img.img_range_edit.text() == "10,20,40,30"), require(images and not images[0].isNull())))
        color = ColorRecognitionSettingsDialog()
        assert 'F12' not in color.rec_range_pick_btn.text()
        exercise(color, color._start_pick_rec_range, lambda: require(color.rec_range_edit.text() == "10,20,40,30"))
        color.mode_combo.setCurrentIndex(1)
        exercise(color, color._start_pick_color, lambda: require(color._region_rect == rect))
        change = ChangeRecognitionSettingsDialog()
        exercise(change, change._start_pick_batch_range, lambda: require(change.batch_range_edit.text() == "10,20,40,30"))
        # OCR monitoring uses a rectangle; the other modes can use a single point.
        change._current_type = lambda: "OCR"
        exercise(change, change._start_pick_range, lambda: require(change.range_edit.text() == "10,20,40,30"))
        wb = QDialog()
        QVBoxLayout(wb)
        page = PageCapture(wb)
        wb.layout().addWidget(page)
        exercise(wb, page._pick_region, lambda: require(page._region == (10, 20, 40, 30)))

    run("OCR, image range/screenshot, color range/multipoint, change ranges, YOLO callbacks", entrances)

    def hover_snapshot():
        class HoverWindow(QWidget):
            def __init__(self):
                super().__init__()
                self.setWindowTitle("悬停画面冻结验证")
                self.resize(400, 240)
                self.move(300, 250)
                self.tip = QLabel("悬停提示：失焦即消失", self)
                self.tip.setGeometry(20, 30, 320, 120)
                self.tip.setStyleSheet("background:#d73452;color:white;font-size:20px")
            def event(self, event):
                if event.type() in (QEvent.WindowDeactivate, QEvent.Leave) and hasattr(self, "tip"):
                    self.tip.hide()
                return super().event(event)

        target = HoverWindow()
        target.show()
        target.activateWindow()
        app.processEvents()
        target.tip.show()
        target.repaint()
        app.processEvents()
        settled = QEventLoop()
        QTimer.singleShot(400, settled.quit)
        settled.exec()
        outputs = []
        session = p.start_screenshot_picker(parent=target, on_picked=outputs.append)
        target.tip.show()
        target.repaint()
        app.processEvents()
        ctl.capture_background, ctl.start_overlay = live_capture, live_start
        logical_point = target.mapToGlobal(QPoint(30, 50))
        dpr = target.screen().devicePixelRatio()
        point = QPoint(round(logical_point.x() * dpr), round(logical_point.y() * dpr))
        p._flush_compositor()
        trigger()
        app.processEvents()
        assert ctl.state == "selecting", warnings
        assert not target.tip.isVisible(), "selection must deactivate the hover window"
        session._overlay._bg_virtual_img.save(str(directory / "frozen_desktop.png"))
        bounds = QRect(point, QPoint(point.x() + 200, point.y() + 40))
        image = session._overlay._frozen_region_image(bounds)
        assert image.pixelColor(2, 2).name() == "#d73452", image.pixelColor(2, 2).name()
        image.save(str(directory / "frozen_hover.png"))
        session._on_picked_region(bounds, image, "屏幕")
        app.processEvents()
        assert len(outputs) == 1 and outputs[0].image.pixelColor(2, 2).name() == "#d73452"
        target.hide()
        ctl.capture_background, ctl.start_overlay = fake_capture, fake_show

    run("real desktop grab retains hover content lost when selection takes focus", hover_snapshot)

    def automatic_hover_snapshot():
        class HoverTarget(QWidget):
            def __init__(self):
                super().__init__()
                self.setWindowTitle('自动移动悬停测试')
                self.resize(400, 240)
                self.move(300, 250)
                self.tip = QLabel('移动后显示，失焦即消失', self)
                self.tip.setGeometry(20, 30, 320, 120)
                self.tip.setStyleSheet('background:#d73452;color:white;font-size:20px')
                self.tip.hide()
                self.poll = QTimer(self)
                self.poll.setInterval(20)
                self.poll.timeout.connect(self.update_hover)
                self.poll.start()
            def update_hover(self):
                rect = p._get_client_rect_screen(int(self.winId()))
                local = p._x0140() - rect.topLeft() if rect else QPoint(-1, -1)
                self.tip.setVisible(self.isActiveWindow() and 25 <= local.x() < 400 and 38 <= local.y() < 185)
            def event(self, event):
                if event.type() == QEvent.WindowDeactivate and hasattr(self, 'tip'):
                    self.tip.hide()
                return super().event(event)

        previous_cursor = p._x0140()
        target = HoverTarget()
        try:
            target.show()
            wait(400)
            owner.show()
            owner.activateWindow()
            wait(250)
            outputs = []
            session = p.start_screenshot_picker(parent=owner, bound_hwnd=int(target.winId()), on_picked=outputs.append)
            enable_move(40, 65, 500)
            app.processEvents()
            owner.grab().save(str(directory / 'automatic_hover_options.png'))
            ctl.capture_background, ctl.start_overlay = live_capture, live_start
            trigger()
            assert ctl.state == 'hovering', ctl.hint.text() if ctl.hint else warnings
            assert session._overlay is None
            wait(650)
            assert ctl.state == 'selecting', ctl.hint.text() if ctl.hint else warnings
            assert not target.tip.isVisible()
            rect = p._get_client_rect_screen(int(target.winId()))
            screen_bounds = QRect(rect.x() + 40, rect.y() + 65, 320, 100)
            image = session._overlay._frozen_region_image(screen_bounds)
            assert image.pixelColor(2, 2).name() == '#d73452', image.pixelColor(2, 2).name()
            image.save(str(directory / 'automatic_hover_frozen.png'))
            session._on_picked_region(QRect(40, 65, 320, 100), image, '客户区')
            app.processEvents()
            assert len(outputs) == 1 and outputs[0].rect == QRect(40, 65, 320, 100)
        finally:
            ctl.shutdown()
            ctl.capture_background, ctl.start_overlay = fake_capture, fake_show
            target.poll.stop()
            target.hide()
            p._x6cc4(previous_cursor.x(), previous_cursor.y())

    run('real 125% DPI target activation, mouse movement, hover delay and frozen client result', automatic_hover_snapshot)

    def bound_snapshot():
        previous_cursor = p._x0140()
        target = QWidget()
        target.setWindowTitle('F12 绑定窗口自动切换验证')
        target.setGeometry(300, 250, 400, 240)
        target.setStyleSheet('background:#d73452')
        captured_foregrounds = []
        hwnd = int(target.winId())
        def capture_target(overlay):
            captured_foregrounds.append(int(p.ctypes.windll.user32.GetForegroundWindow() or 0))
            assert captured_foregrounds[-1] == hwnd
            assert not p.ctypes.windll.user32.IsIconic(p.wintypes.HWND(hwnd))
            live_capture(overlay)
        try:
            for minimized in (False, True):
                target.show()
                wait(150)
                if minimized:
                    target.showMinimized()
                    wait(100)
                    assert p.ctypes.windll.user32.IsIconic(p.wintypes.HWND(hwnd))
                owner.show()
                owner.move(300, 250)
                p._bring_window_to_front(int(owner.winId()))
                wait(150)
                assert int(p.ctypes.windll.user32.GetForegroundWindow() or 0) == int(owner.winId())
                outputs = []
                session = p.start_screenshot_picker(parent=owner, bound_hwnd=hwnd, on_picked=outputs.append)
                assert not ctl.move_check.isChecked()
                ctl.capture_background, ctl.start_overlay = capture_target, live_start
                trigger()
                assert ctl.state == 'preparing' and session._overlay is None
                assert ctl.timer.interval() == (300 if minimized else 60)
                wait(400)
                assert ctl.state == 'selecting', ctl.hint.text() if ctl.hint else warnings
                rect = p._get_client_rect_screen(hwnd)
                image = session._overlay._frozen_region_image(QRect(rect.x() + 20, rect.y() + 20, 40, 30))
                image.save(str(directory / ('bound_minimized.png' if minimized else 'bound_normal.png')))
                session._overlay._bg_virtual_img.save(str(directory / ('bound_minimized_desktop.png' if minimized else 'bound_normal_desktop.png')))
                assert not image.isNull() and image.pixelColor(2, 2).name() == '#d73452', (
                    minimized, str(rect), image.pixelColor(2, 2).name())
                session._on_picked_region(QRect(20, 20, 40, 30), image, '客户区')
                app.processEvents()
                assert len(outputs) == 1 and outputs[0].rect == QRect(20, 20, 40, 30)
                assert outputs[0].space == '客户区' and outputs[0].image.pixelColor(2, 2).name() == '#d73452'
                assert len(captured_foregrounds) == (2 if minimized else 1)
        finally:
            ctl.shutdown()
            ctl.capture_background, ctl.start_overlay = fake_capture, fake_show
            target.hide()
            p._x6cc4(previous_cursor.x(), previous_cursor.y())

    run('real normal and minimized bound windows activate without mouse movement and return their frozen pixels', bound_snapshot)
    ctl.shutdown()
    owner.hide()
    require(not monitor.callbacks and not acquired)
    return {"ok": all(x["ok"] for x in result), "checks": result,
            "artifacts": str(directory), "warnings": warnings,
            "screens": [{"geometry": str(s.geometry()), "dpr": s.devicePixelRatio()} for s in app.screens()]}


def require(condition):
    assert condition


class RunChecks(QObject):
    @Slot()
    def run(self):
        try:
            (ROOT / ".xm_analysis" / "hotkey_capture_progress.json").write_text("[]", encoding="utf-8")
            app = QApplication.instance()
            app.setQuitOnLastWindowClosed(False)
            for window in app.topLevelWidgets():
                for timer in window.findChildren(QTimer):
                    timer.stop()
                window.hide()
                if isinstance(window, QDialog):
                    window.setModal(False)
                    window.setWindowModality(Qt.NonModal)
            output = checks()
        except BaseException:
            output = {"ok": False, "error": traceback.format_exc()}
        OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")


app = QApplication.instance()
app._af_capture_test_runner = RunChecks()
app._af_capture_test_runner.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_capture_test_runner, "run", Qt.QueuedConnection)
