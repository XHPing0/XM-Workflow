"""Run write/read stages in separate disposable editor processes."""
import importlib.util
import json
from pathlib import Path
import sys
import textwrap
import traceback
from types import SimpleNamespace

from PySide6.QtCore import QObject, QMetaObject, Qt, Slot
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout

ROOT = Path(__file__).resolve().parents[2]
STAGE = globals().get("CAPTURE_STAGE", "read")


class RestartCheck(QObject):
    @Slot()
    def run(self):
        try:
            from mainapp.zujian import app_settings, card_hotkeys, hotkey_config as hk
            from mainapp.quseqi import fangdaqi
            previous = json.loads((ROOT / ".xm_analysis/hotkey_capture_tests.json").read_text(encoding="utf-8"))
            settings_file = Path(previous["artifacts"]) / "settings.ini"
            app_settings.settings_path = lambda: str(settings_file)
            bootstrap = (ROOT / "XM工作流编辑器/启动器/offline_start.py").read_text(encoding="utf-8")
            begin = bootstrap.index('            capture_path = ')
            end = bootstrap.index('            app.setApplicationVersion', begin)
            exec(compile(textwrap.dedent(bootstrap[begin:end]), "<capture-bootstrap-test>", "exec"), globals())
            module = sys.modules["af_hotkey_capture"]
            if STAGE == "write":
                values = app_settings.load_settings()
                values[module.SETTING] = "Ctrl+Shift+F12"
                values[hk.HK_CARD_OCR_RECT] = "F7"
                values[module.HOVER_SETTING] = json.dumps({"x": -120, "y": 65, "wait_ms": 750, "inject_mode": "HID驱动"})
                app_settings.save_settings(values)
            values = app_settings.load_settings()
            assert values[module.SETTING] == "Ctrl+Shift+F12"
            assert values[hk.HK_CARD_OCR_RECT] == "F7"
            assert json.loads(values[module.HOVER_SETTING]) == {"x": -120, "y": 65, "wait_ms": 750, "inject_mode": "HID驱动"}
            keys = []
            def subscribe(spec, callback, swallow=True):
                keys.append(spec.keys)
                return len(keys)
            card_hotkeys._acquire_monitor = lambda: SimpleNamespace(subscribe=subscribe, unsubscribe=lambda h: None)
            card_hotkeys._release_monitor = lambda: None
            owner = QDialog()
            QVBoxLayout(owner)
            session = fangdaqi.start_screenshot_picker(parent=owner)
            assert keys == [("CTRL", "SHIFT", "F12"), ("ESC",)], keys
            assert QApplication.instance()._af_hotkey_capture.state == "waiting"
            ctl = QApplication.instance()._af_hotkey_capture
            assert not ctl.move_check.isChecked()
            assert (ctl.x_edit.text(), ctl.y_edit.text(), ctl.delay_spin.value()) == ('-120', '65', 750)
            assert ctl.inject_combo.currentData() == 'HID驱动'
            session.stop()
            output = {"ok": True, "stage": STAGE, "saved_key": values[module.SETTING],
                      "legacy_key": values[hk.HK_CARD_OCR_RECT], "settings_file": str(settings_file),
                      "hover_defaults": json.loads(values[module.HOVER_SETTING]),
                      "startup_loader": "offline_start.py exact capture loader block"}
        except BaseException:
            output = {"ok": False, "stage": STAGE, "error": traceback.format_exc()}
        target = ROOT / ".xm_analysis" / ("hotkey_capture_restart_" + STAGE + ".json")
        target.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")


app = QApplication.instance()
app._af_restart_check = RestartCheck()
app._af_restart_check.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_restart_check, "run", Qt.QueuedConnection)
