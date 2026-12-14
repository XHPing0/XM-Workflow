"""Run in a separate editor process; workers and account services are simulated."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import traceback

from PySide6.QtCore import QObject, QMetaObject, Qt, Slot, QTimer, QEventLoop, QPoint, QPointF, QEvent, QCoreApplication
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
from shiboken6 import isValid

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / '.xm_analysis/yolo_parallel_tests.json'


class Checks(list):
    def append(self, text):
        super().append(text)
        (ROOT / '.xm_analysis/yolo_parallel_progress.json').write_text(json.dumps(self), encoding='utf-8')


def wait(ms=80):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def mouse(widget, kind, pos, button, buttons):
    QApplication.sendEvent(widget, QMouseEvent(kind, QPointF(pos), QPointF(widget.mapToGlobal(pos)),
                                             button, buttons, Qt.NoModifier))


class Job:
    def __init__(self, python):
        self.done = threading.Event()
        self.cancelled = 0
        self.output = {'ok': False, 'error': 'cancelled'}

    def start(self, job, on_event, on_log):
        self.tick = 0
        self.timer = QTimer()
        def advance():
            self.tick += 1
            on_event({'type': 'progress', 'done': self.tick, 'total': 1000})
            on_log('training tick ' + str(self.tick))
        self.timer.timeout.connect(advance)
        self.timer.start(20)
        return True

    def cancel(self):
        self.cancelled += 1
        self.complete({'ok': False, 'error': 'cancelled'})

    def complete(self, result):
        self.output = result
        self.timer.stop()
        self.done.set()

    def wait(self):
        self.done.wait()

    def result(self):
        return self.output


def checks():
    from mainapp.zujian import app_settings, yolo_kit
    from mainapp.script_engine.hotkeys import GlobalInputMonitor
    from diaoyong.auth_client import AuthClient
    import diaoyong.huodong
    GlobalInputMonitor.start = lambda self: None
    AuthClient._ensure_connected = lambda self: (_ for _ in ()).throw(RuntimeError('isolated test'))
    diaoyong.huodong.check_huodong = lambda parent=None: None
    directory = Path(tempfile.mkdtemp(prefix='yolo_parallel_', dir=ROOT / '.xm_analysis'))
    app_settings.settings_path = lambda: str(directory / 'settings.ini')
    from mainapp.ui import MainWindow
    from mainapp.zujian.yolo_workbench import PageTrain, YoloWorkbenchDialog

    # Construct and wire a legacy window first, exercising live installation too.
    window = MainWindow()
    window._collect_unsaved_scripts = lambda: []
    window._cleanup_temp_and_exit = lambda event: event.accept()
    window.show()
    path = ROOT / 'XM工作流编辑器/启动器/yolo_parallel.py'
    spec = importlib.util.spec_from_file_location('af_yolo_parallel', path)
    patch = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = patch
    spec.loader.exec_module(patch)
    legacy = YoloWorkbenchDialog(window)
    legacy._kit_checked = True
    QTimer.singleShot(0, lambda: patch.install_yolo_parallel(window))
    legacy.exec()
    patch.install_yolo_parallel(window)
    wait()
    assert window._af_yolo_workbench is legacy
    assert legacy.windowModality() == Qt.NonModal
    assert legacy.windowFlags() & Qt.WindowMinimizeButtonHint
    assert QApplication.activeModalWidget() is None, repr(QApplication.activeModalWidget())
    button = next(b for b in window.middle_controls.buttons.values() if 'YOLO' in b.text().upper())
    button.click()
    assert window._af_yolo_workbench is legacy
    results = Checks()
    results.append('live adoption, nonmodal flags, idempotence and existing button connection')

    original_job = yolo_kit.KitJob
    original_question = QMessageBox.question
    yolo_kit.KitJob = Job
    answers = []
    QMessageBox.question = lambda *args, **kwargs: answers.append(args) or QMessageBox.No
    try:
        dialog = legacy
        page = next(p for p in dialog.pages if isinstance(p, PageTrain))
        dialog.ds = object()
        dialog.kit_ok = lambda: True
        dialog.kit_state = {'python': 'test-python'}
        dialog.refresh_steps = lambda: None
        page._build_job = lambda: {'task': 'train'}
        page._consume_points = lambda: (True, {})
        successes = []
        page._on_success = successes.append
        dialog.steps.blockSignals(True)
        dialog.steps.setCurrentRow(dialog.pages.index(page))
        dialog.steps.blockSignals(False)
        dialog.stack.setCurrentIndex(dialog.pages.index(page))
        page._start()
        job = page.runner
        wait(150)
        assert job.tick > 0 and page.progress.value() > 0
        before = job.tick
        dialog.showMinimized()
        wait(150)
        assert dialog.isMinimized() and dialog.isVisible()
        assert job.tick > before and not job.cancelled
        button.click()
        wait()
        assert window._af_yolo_workbench is dialog and not dialog.isMinimized(), (window._af_yolo_workbench is dialog, str(dialog.windowState()), button.isEnabled(), button.isVisible())
        assert page.runner is job and 'training tick' in page.logw.toPlainText()
        assert len([w for w in QApplication.topLevelWidgets() if isinstance(w, YoloWorkbenchDialog)]) == 1
        results.append('ongoing worker, minimize, logs and single-instance restoration')
        window.active_script = '并行测试'
        window.scene.active_workflow_name = window.active_script
        window.view.set_empty_overlay_visible(False)
        window._refresh_run_buttons()

        window.scene.deserialize({'nodes': [{'id': 1, 'type': '延迟', 'card_id': '0001',
            'params': {'延迟时间': 100}, 'x': 0, 'y': 0}], 'edges': [], 'groups': [], 'settings': {}})
        node = window.scene.nodes[1]
        window.view.centerOn(node)
        dialog.move(window.pos() + QPoint(-700, 0))
        window.raise_()
        window.activateWindow()
        wait()
        center = window.view.mapFromScene(node.sceneBoundingRect().center())
        mouse(window.view.viewport(), QEvent.MouseButtonPress, center, Qt.LeftButton, Qt.LeftButton)
        mouse(window.view.viewport(), QEvent.MouseButtonRelease, center, Qt.LeftButton, Qt.NoButton)
        assert node.isSelected()
        old_pos = node.pos()
        center = window.view.mapFromScene(node.pos() + QPointF(80, 18))
        window.view._bridge.beginNodeDrag(node.node_id, old_pos.x(), old_pos.y())
        window.view._bridge.updateNodeDrag(node.node_id, old_pos.x() + 45, old_pos.y() + 25)
        window.view._bridge.endNodeDrag(node.node_id)
        assert node.pos() != old_pos
        results.append('Qt canvas click and selection; QML bridge drag during training')
        from mainapp.zujian.delay_interval import DelayIntervalSettingsDialog
        node.open_editor(window.view)
        wait()
        editor = window.view._delay_interval_editor
        assert isinstance(editor, DelayIntervalSettingsDialog) and editor.isVisible()
        editor.duration_le.setText('321')
        editor.apply_to_node()
        assert 321 in node.params.values()
        editor._behavior_dirty = False
        editor.close()
        wait()
        assert page.runner is job and not job.cancelled
        results.append('open card editor and apply parameter while training continues')
        dialog.grab().save(str(directory / 'workbench.png'))
        window.grab().save(str(directory / 'canvas.png'))

        assert dialog.close() is False
        assert page.runner is job and not job.cancelled and answers
        results.append('close cancelled preserves worker')
        job.complete({'ok': True})
        wait(150)
        assert page.runner is None and page.progress.value() == 100 and successes
        page._start()
        page.runner.complete({'ok': False, 'error': 'test failure'})
        wait(150)
        assert page.runner is None and 'test failure' in page.logw.toPlainText()
        page._start()
        QMessageBox.question = lambda *args, **kwargs: QMessageBox.Yes
        cancelled = page.runner
        page._cancel()
        wait(150)
        assert cancelled.cancelled == 1 and page.runner is None
        results.append('worker success, failure and explicit cancellation')

        page._start()
        dialog.showMinimized()
        QMessageBox.question = lambda *args, **kwargs: QMessageBox.No
        window._tray_quit_requested = True
        assert window.close() is False
        assert page.runner is not None and not page.runner.cancelled
        window._quit_from_tray()
        assert window.isVisible() and not window._tray_quit_requested
        results.append('minimized training rejects main close and tray exit')
        dialog.hide()
        hidden_job = page.runner
        window._tray_quit_requested = True
        assert window.close() is False
        assert page.runner is hidden_job and not hidden_job.cancelled
        dialog.showMinimized()
        # Tray minimization must leave training running.
        window._tray_quit_requested = False
        window._ask_close_action = lambda: 'tray'
        assert window.close() is False
        assert not window.isVisible() and page.runner is not None
        window.show()
        results.append('hide to tray keeps training')

        QMessageBox.question = lambda *args, **kwargs: QMessageBox.Yes
        cancelled = page.runner
        assert dialog.close()
        assert cancelled.cancelled == 1 and window._af_yolo_workbench is None
        wait(150)
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert not isValid(dialog)
        button.click()
        new_dialog = window._af_yolo_workbench
        assert new_dialog is not dialog
        new_dialog._kit_checked = True
        assert new_dialog.windowModality() == Qt.NonModal
        assert new_dialog.close()
        wait()
        results.append('confirmed close cancels worker, releases instance and permits reopening')

        # New main windows wire the replaced methods directly, as on restart.
        fresh = MainWindow()
        fresh.on_yolo_train()
        fresh_dialog = fresh._af_yolo_workbench
        fresh_dialog._kit_checked = True
        assert fresh_dialog.windowModality() == Qt.NonModal
        fresh._collect_unsaved_scripts = lambda: []
        fresh._cleanup_temp_and_exit = lambda event: event.accept()
        fresh_page = next(p for p in fresh_dialog.pages if isinstance(p, PageTrain))
        fresh_dialog.ds = object()
        fresh_dialog.kit_ok = lambda: True
        fresh_dialog.kit_state = {'python': 'test-python'}
        fresh_dialog.refresh_steps = lambda: None
        fresh_page._build_job = lambda: {'task': 'train'}
        fresh_page._consume_points = lambda: (True, {})
        fresh_page._start()
        final_job = fresh_page.runner
        fresh_dialog.showMinimized()
        fresh._tray_quit_requested = True
        assert fresh.close() and final_job.cancelled == 1
        assert fresh._af_yolo_workbench is None
        results.append('new-window startup path')
        results.append('confirmed main exit stops minimized training')
    finally:
        yolo_kit.KitJob = original_job
        QMessageBox.question = original_question
        window.hide()
    return {'ok': True, 'checks': results, 'artifacts': str(directory), 'real_training_executed': False}


class RunChecks(QObject):
    @Slot()
    def run(self):
        try:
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
            output = {'ok': False, 'error': traceback.format_exc()}
        OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf-8')


app = QApplication.instance()
app._af_yolo_parallel_test = RunChecks()
app._af_yolo_parallel_test.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_yolo_parallel_test, 'run', Qt.QueuedConnection)
