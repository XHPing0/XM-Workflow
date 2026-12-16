"""Exercise the native toolbox and movement history without starting a game or an MCP server."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "XM源码"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QGraphicsView, QInputDialog, QWidget

from mainapp.ui import EdgeItem, GraphScene, MainWindow
from mainapp.qml_canvas.quick_view import QuickGraphView
from mainapp.script_engine.services.pathfinding import is_pathfinding_card
from mainapp.xm_control.fusion_node import ParamsEdit
from mainapp.xm_control.fusion_tools import FusionTools, _pick_card
from mainapp.zujian import window_target_store
from mainapp.zujian.canvas_undo import history
from mainapp.zujian.window_settings_dialog import WindowSettingsDialog


def exercise_binding_dialog(page, window):
    """Click through MainWindow's real modal handler using an isolated bindings file."""
    seen = []

    def dismiss():
        dialog = QApplication.activeModalWidget()
        try:
            if isinstance(dialog, WindowSettingsDialog) and dialog.isVisible():
                seen.append((dialog.table.rowCount(), dialog.table.item(0, 1).text()))
        finally:
            if dialog is not None:
                dialog.reject()

    window.on_window_bind = MainWindow.on_window_bind.__get__(window)
    window._refresh_window_binding_status = MainWindow._refresh_window_binding_status.__get__(window)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "bindings.json"
        # A multi-instance entry skips live window/process checks.
        initial = '[{"title":"XM fixture","多开":true}]'.encode("utf-8")
        path.write_bytes(initial)
        before = window.scene.serialize()
        with patch.object(window_target_store, "window_bindings_path", return_value=str(path)):
            QTimer.singleShot(0, dismiss)
            QTest.mouseClick(page.cards["window"], Qt.LeftButton)
            QApplication.processEvents()
        assert seen == [(1, "XM fixture")]
        assert QApplication.activeModalWidget() is None and page.isVisible()
        assert "已绑定" in page.bound.text() and page.cards["window"].isEnabled()
        assert window.scene.serialize() == before and path.read_bytes() == initial


def exercise_toolbox(scene):
    events = []
    window = QWidget()
    window._binding_status_txt = "窗口绑定：1 个窗口"
    window._ui_text = lambda key: "窗口绑定：{count} 个窗口"
    window.scene = scene
    window.view = QGraphicsView(scene, window)
    window.view._open_node_editor = events.append
    window.on_run_manager = lambda: events.append("manager")
    window.on_yolo_train = lambda: events.append("yolo")
    window.on_pack_to_exe = lambda: events.append("package")
    controls = SimpleNamespace(
        window=window, canvas=SimpleNamespace(name=scene.active_workflow_name, require_idle=lambda: None),
        recordings=SimpleNamespace(show_history=lambda: events.append("history")),
        listener=SimpleNamespace(server=SimpleNamespace(isListening=lambda: False)),
    )
    page = FusionTools(controls, events.append)
    page.show()
    for width, height in [(850, 450), (1024, 640), (1366, 702), (1672, 875)]:
        page.resize(width, height)
        QApplication.processEvents()
        assert page.title.geometry().right() < page.search.geometry().left()
        assert not page.shortcuts[-1].geometry().intersects(page.shortcuts[-2].geometry())
        for card in page.cards.values():
            assert card.isVisible() and not card.art.isNull()
            assert page.board.rect().contains(card.geometry())
            assert not any(other.geometry().intersects(card.geometry())
                           for other in page.cards.values() if other is not card)
    assert page.columns == 3 and len(page.cards) == 6
    assert "已绑定" in page.bound.text() and "未连接" in page.agent.text()
    window._binding_status_txt = "窗口绑定：未绑定"
    page.refresh()
    assert "未绑定" in page.bound.text()
    point=page.fold.mapTo(page,QPointF(0,0))
    page.fold.click()
    QTest.qWait(240)
    assert page.heading.isHidden() and page.side.width()==52 and page.fold.mapTo(page,QPointF(0,0))==point
    page.fold.click()
    QTest.qWait(240)
    assert page.side.width()==200 and page.fold.mapTo(page,QPointF(0,0))==point
    for i, count in [(2, 2), (3, 1), (1, 3), (0, 6)]:
        page.categories[i].click()
        assert sum(b.isVisible() for b in page.cards.values()) == count
    page.cards["window"].setFocus()
    QTest.keyClick(page.cards["window"], Qt.Key_Right)
    assert page.cards["recognition"].hasFocus()
    QTest.keyClick(page.cards["recognition"], Qt.Key_F, Qt.ControlModifier)
    assert page.search.hasFocus()
    page.search.setText("没有此工具")
    assert page.empty.isVisible()
    QTest.keyClick(page.search, Qt.Key_Escape)
    assert not page.search.text()
    page.search.setText("oCr")
    assert [c.text() for c in page.cards.values() if c.isVisible()] == ["视觉工作台"]
    page.search.setText("识别测试")
    assert [k for k,c in page.cards.items() if c.isVisible()]==["recognition"]
    with patch.object(QInputDialog, "getItem", side_effect=lambda *a: (a[3][0], True)):
        QTest.keyClick(page.search, Qt.Key_Return)
        assert events == ["editor", 1]
    with patch.object(QInputDialog, "getItem", return_value=("", False)):
        page.launch("routes")
        assert len(scene.nodes) == 3
    with patch.object(QInputDialog, "getItem", side_effect=lambda *a: (a[3][-1], True)):
        route = _pick_card(controls, "routes")
        actions = _pick_card(controls, "actions")
        assert is_pathfinding_card(route.params) and not is_pathfinding_card(actions.params)
    with patch.object(QInputDialog, "getItem", side_effect=lambda *a: (a[3][0], True)):
        assert _pick_card(controls, "routes") is route
        assert _pick_card(controls, "actions") is actions
    page.search.clear()
    exercise_binding_dialog(page, window)
    for btn in [page.cards["yolo"], page.cards["package"],
                *page.shortcuts, page.agent]:
        btn.click()
    assert events[2:] == ["yolo", "package", "manager", "history", "settings", "mcp"]
    page.close()
    assert not page.timer.isActive()


def exercise_history(scene):
    a, b = scene.nodes[1], scene.nodes[2]
    hub = history(scene)
    before = a.pos(), b.pos()
    with hub.operation("移动"):
        a.setPos(80, 140)
    with hub.operation("移动"):
        a.setPos(130, 160)
        b.setPos(420, 160)
    after = a.pos(), b.pos()
    assert hub.undo() and hub.undo() and (a.pos(), b.pos()) == before
    assert QuickGraphView._key_action(SimpleNamespace(_scene=scene), "redo")
    assert a.pos() == QPointF(80, 140)
    scene.engine_locked = True
    assert not hub.can_redo() and not hub.redo() and not hub.undo()
    scene.engine_locked = False
    assert hub.redo() and (a.pos(), b.pos()) == after and not hub.can_redo()
    assert hub.undo()
    b.params["外部变化"] = True
    assert not hub.can_redo() and not hub.redo()
    with hub.operation("移动"):
        b.setPos(400, 210)
    assert not hub.can_redo()

    hub.stack().push(ParamsEdit(scene,a,{**a.params,"置信度":.8},"调整置信度"))
    assert hub.undo() and hub.redo() and a.params["置信度"] == 0.8
    start, end = a.outputs[0][1], b.inputs[0][1]
    edge = EdgeItem(start, end)
    scene.addItem(edge)
    scene.edges.append(edge)
    start.edges.append(edge)
    end.edges.append(edge)
    with hub.operation("删除"):
        scene.delete_edge(edge)
    assert not scene.edges and hub.undo() and not hub.redo() and len(scene.edges) == 1


def main():
    app = QApplication.instance() or QApplication([])
    scene = GraphScene()
    scene.active_workflow_name = "test"
    for i, kind in enumerate(("图片", "OCR", "颜色")):
        scene.add_node(kind, QPointF(i * 320, 60), scene.active_workflow_name)
    exercise_toolbox(scene)
    exercise_history(scene)
    app.processEvents()
    print("OK: toolbox, binding dialog round-trip, card selection, keyboard navigation, guarded undo/redo")


if __name__ == "__main__":
    main()
