"""Exercise the recording form in Qt without enumerating windows or starting a recording."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
SOURCE = (Path(sys.executable).resolve().parent if os.environ.get("XM_UI_TEST_INSTALLED") == "1"
          else Path(__file__).resolve().parents[1] / "XM源码")
sys.path.insert(0, str(SOURCE))

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDoubleSpinBox, QFormLayout,
                               QPushButton, QToolTip, QWidget)
from mainapp.xm_control import recording_panel
from mainapp.xm_control.fusion_dialogs import style_dialog

assert Path(recording_panel.__file__).resolve().is_relative_to(SOURCE)


def wheel(widget, delta):
    # Deliver via QWindow so Qt also dispatches ignored wheel events to the scroll area.
    window = widget.window()
    pos = widget.mapTo(window, widget.rect().center())
    QTest.wheelEvent(window.windowHandle(), pos * window.devicePixelRatioF(), QPoint(0, delta))


class RecordingForm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        service = self.service = Mock(arm=None, active=None)
        service.controls.window = QWidget()
        service.controls.window.fusion = True
        service.controls.manager.active_scripts.return_value = ["示例"]
        service.controls.sessions = {"示例": "running"}
        service.library.root = "测试目录"
        service.library.catalog.return_value = dict(total=1, total_bytes=100, protected_count=0,
            recordings=[dict(recording_id="fixture", status="ready", mode="ring", bytes=100,
                             start_ms=100, end_ms=2000)])
        service.replay.permissions = dict(image=set(), export=set())
        p = self.panel = recording_panel.RecordingPanel(service)
        p.targets.list_windows = Mock(return_value={"windows": [
            dict(process="示例", title=str(i), window_id=str(i)) for i in range(40)]})
        p.reload()
        style_dialog(p)
        p.resize(800, 480)
        p.show()
        self.app.processEvents()
        self.area = p.tabs.widget(0)

    def tearDown(self):
        self.panel.close()
        self.panel.deleteLater()
        self.app.sendPostedEvents(None, QEvent.DeferredDelete)
        self.service.local.assert_not_called()

    def test_wheel_scrolls_past_focused_and_unfocused_controls(self):
        p = self.panel
        bar = self.area.verticalScrollBar()
        self.assertGreater(bar.maximum(), 0)
        for control in (p.window_list, p.sessions, p.mode, p.fps, p.quality, p.ring, p.pre, p.post, p.quota):
            value = control.currentIndex if isinstance(control, QComboBox) else control.value
            initial = value()
            for focus in (p.region, control):
                focus.setFocus()
                center = control.mapTo(self.area.widget(), control.rect().center())
                bar.setValue(center.y() - self.area.viewport().height() // 2)
                before = bar.value()
                wheel(control, -120 if before < bar.maximum() else 120)
                self.assertNotEqual(bar.value(), before, control)
                self.assertEqual(value(), initial, control)
        wheel(p.tabs.tabBar(), -120)
        self.assertEqual(p.tabs.currentIndex(), 0)
        QTest.keyClick(p.fps, Qt.Key_Up)
        self.assertEqual(p.fps.value(), 11)
        QTest.keyClick(p.mode, Qt.Key_Down)
        self.assertEqual(p.mode.currentData(), "full")

    def test_open_list_still_scrolls_and_accepts_clicks(self):
        combo = self.panel.window_list
        combo.showPopup()
        self.app.processEvents()
        view = combo.view()
        wheel(view.viewport(), -120)
        self.assertGreater(view.verticalScrollBar().value(), 0)
        self.assertEqual(combo.currentIndex(), 0)
        pos = view.viewport().rect().center()
        row = view.indexAt(pos).row()
        QTest.mouseClick(view.viewport(), Qt.LeftButton, pos=pos)
        self.assertGreater(row, 0)
        self.assertEqual(combo.currentIndex(), row)

    def test_help_follows_selection_and_disappears_on_leave(self):
        p = self.panel
        form = self.area.widget().layout()
        for row in range(form.rowCount()):
            label = form.itemAt(row, QFormLayout.LabelRole)
            if label:
                self.assertTrue(label.widget().toolTip(), label.widget().text())
        for button in p.findChildren(QPushButton):
            self.assertTrue(button.toolTip(), button.text())
        for combo in (p.sessions, p.mode):
            for i in range(combo.count()):
                combo.setCurrentIndex(i)
                self.assertTrue(combo.toolTip())
                self.assertEqual(combo.toolTip(), combo.itemData(i, Qt.ToolTipRole))
        p.sessions.setCurrentIndex(p.sessions.findData("next"))
        self.assertIn("预约", p.begin.toolTip())
        self.assertFalse(p.microphone.isEnabled())
        p.reload()
        self.assertIn("本地历史", p.sessions.toolTip())
        self.assertTrue(p.microphone.isEnabled())
        QTest.mouseMove(p.mode, p.mode.rect().center())
        QTest.qWait(1000)
        self.assertTrue(QToolTip.isVisible())
        self.assertEqual(QToolTip.text(), p.mode.toolTip())
        QTest.mouseMove(p, QPoint(5, 5))
        QTest.qWait(500)
        self.assertFalse(QToolTip.isVisible())

    def test_history_filter_and_export_times(self):
        p = self.panel
        p.tabs.setCurrentIndex(1)
        self.app.processEvents()
        wheel(p.history.period, -120)
        self.assertEqual(p.history.period.currentIndex(), 0)
        self.assertIn("缓存", p.table.item(0, 2).toolTip())
        p.table.selectRow(0)

        def check_export(dialog):
            dialog.show()
            self.app.processEvents()
            fields = dialog.findChildren(QDoubleSpinBox)
            self.assertEqual(len(fields), 2)
            for field, delta in zip(fields, (120, -120)):
                self.assertTrue(field.toolTip())
                before = field.value()
                wheel(field, delta)
                self.assertEqual(field.value(), before)
            dialog.reject()
            return 0

        with patch.object(QDialog, "exec", check_export):
            p.history.local_export()
        self.service.replay.workers.submit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
