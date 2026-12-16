"""Run the actual three workspaces on a disposable library, optionally export review screenshots."""
import os
from pathlib import Path
from unittest.mock import patch
import sys

BASE = Path(__file__).resolve().parents[1]
BUNDLED = os.environ.get("XM_UI_TEST_INSTALLED") == "1"
if BUNDLED:
    # The shipped interpreter supplies mainapp, QML, assets and startup_test.
    # Only the test fixture comes from the checkout. Never fall back to source for a missing app file.
    from importlib.util import module_from_spec, spec_from_file_location
    runtime = Path(sys.executable).resolve().parent
    assert (runtime/"xm_app.py").is_file()
    sys.path.insert(0, str(runtime))
    sys.path.append(str(BASE))
else:
    sys.path[:0] = [str(BASE / "XM源码"), str(BASE / "portable"), str(BASE)]
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QML_DISABLE_DISK_CACHE="1",
                  XM_TEST_SOURCE="0" if BUNDLED else "1")
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QImage, QImageReader, QFontDatabase, QFont
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from xm_mcp.window_fixture import Window, isolated_window, Controls
from mainapp import ui
from mainapp.xm_control import documents
from mainapp.xm_control.fusion_shell import FusionShell
from mainapp.qml_canvas.fusion_graph import sample_graph, position_sample
if BUNDLED:
    assert Path(ui.__file__).resolve().is_relative_to(runtime)
    spec = spec_from_file_location("mainapp.xm_control.fusion_run_test",
                                   BASE/"XM源码/mainapp/xm_control/fusion_run_test.py")
    fixtures = module_from_spec(spec)
    sys.modules[spec.name] = fixtures
    spec.loader.exec_module(fixtures)
from mainapp.xm_control.fusion_run_test import preview_sample


def gestures(window, editor):
    view, scene = window.view, window.scene
    assert len(editor.buttons) == 4
    view.setFocus()
    QTest.qWait(35)
    node = scene.nodes[2]
    spot = view.mapFromScene(node.sceneBoundingRect().center()).toPoint()
    start = node.pos()
    camera = editor.camera()

    def drag(pt, delta):
        QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, pt)
        QTest.mouseMove(view, pt + delta)
        QTest.qWait(25)
        QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, pt + delta)
        QTest.qWait(25)

    QTest.keyPress(view, Qt.Key_Space)
    assert editor.space_pan
    drag(spot, QPoint(31, 28))
    QTest.keyRelease(view, Qt.Key_Space)
    assert node.pos() == start and node.isSelected()
    assert editor.camera()[1:] == (camera[1]+31, camera[2]+28)
    assert not editor.space_pan and not editor.dragging
    drag(QPoint(290, 160), QPoint(-31, -28))
    assert node.isSelected() and editor.camera() == camera


def check_repeated_drops(window):
    from mainapp.qml_canvas.fusion_graph import SIZES
    scene, view = window.scene, window.view
    assert set(SIZES) == set(ui.NODE_SPECS)
    for kind, size in SIZES.items():
        scene.clear_graph()
        view._do_full_refresh()
        window.set_zoom_percent(100)
        # Drop to the left at legacy spacing, then repeat before the next paint.
        for index, x in enumerate((640, 500, 500), 1):
            view._handle_drop(kind, QPoint(x, 320))
            assert len(scene.nodes) == index, kind
            if index == 1:
                view._do_full_refresh()
        graph = scene.serialize()
        for reopen in (False, True):
            if reopen:
                scene.deserialize(graph)
            view._do_full_refresh()
            rects = []
            for node in scene.nodes.values():
                rect = node.sceneBoundingRect()
                assert (rect.width(), rect.height()) == size, (kind, reopen, rect)
                assert node._fusion_visual["kind"] == kind
                assert not any(rect.intersects(other) for other in rects), kind
                rects.append(rect)
            assert scene.serialize() == graph, kind
        scene.clear_graph()
        view._handle_drop(kind, view.rect().bottomRight())
        view._do_full_refresh()
        node, = scene.nodes.values()
        corner = view.mapFromScene(node.sceneBoundingRect().bottomRight())
        assert view.rect().contains(corner.toPoint()), (kind, corner)


def texture(source, filename, rect):
    # Read only the game artwork inside the example. No XM controls are baked into the UI.
    if source:
        reader = QImageReader(str(source / filename))
        reader.setClipRect(rect)
        image = reader.read()
        assert not image.isNull(), reader.errorString()
        return image
    result = QImage(rect.size(), QImage.Format_RGB32)
    result.fill(Qt.blue)
    return result


def run(source=None, output=None):
    app = QApplication([])
    for face in ("msyh.ttc", "msyhbd.ttc", "arial.ttf", "arialbd.ttf", "seguisym.ttf"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + face)
    app.setFont(QFont("Microsoft YaHei", 10))
    errors = []

    def record(*args):
        errors.append(str(args[1]))
        if len(errors) <= 3:
            sys.__excepthook__(*args)

    sys.excepthook = record
    if output:
        output.mkdir(exist_ok=True, parents=True)
    with isolated_window(app, Window) as (w, base):
        controls = Controls(w)
        w._xm_controls = controls
        shell = None
        try:
            assert controls.root.is_relative_to(base)
            shell = FusionShell(controls)
            w.resize(1672, 941)
            w.show()
            QTest.qWait(150)
            assert shell.pages.size().height() == 889

            def capture(name):
                QTest.qWait(135)
                shell.refresh()
                app.processEvents()
                assert not errors, errors[:2]
                assert not w.view.errors(), w.view.errors()
                if output:
                    assert w.grab().save(str(output / (name + ".png")))

            capture("empty")
            assert shell.editor.welcome.isVisible()
            shell.bar.logo.click()
            QTest.qWait(30)
            menu = app.activePopupWidget()
            assert menu and any(a.text() == "画面录制" for a in menu.actions())
            assert not any(a.text()=="工作流列表" for a in menu.actions())
            menu.close()
            QTest.qWait(20)
            shell.bar.filename.click()
            QTest.qWait(20)
            menu=app.activePopupWidget()
            assert menu and any(a.text()=="管理工作流" for a in menu.actions())
            menu.close()
            QTest.qWait(20)
            assert not errors, errors[:1]
            name = "每日奖励领取"
            path = controls.root / ".xm-assets" / "领取.png"
            path.parent.mkdir(exist_ok=True)
            asset = texture(source, "01-Editor.png", QRect(1310, 228, 334, 127))
            assert asset.save(str(path))
            (controls.root / name).mkdir()
            documents.save_new_canvas(controls.root, name, sample_graph(path))
            controls.canvas.open(name)
            QTest.qWait(220)
            position_sample(w)
            capture("01-Editor")
            gestures(w, shell.editor)
            lib=shell.editor.library
            def visible_cards():
                vp=lib.scroller.viewport()
                return sum(0<=b.mapTo(vp,QPoint(0,0)).y()<=vp.height()-b.height()
                           for b in lib.cards.values() if b.isVisible() and b.isEnabled())
            assert visible_cards()>=16 and lib.width()==240
            center=lib.fold.mapTo(w,lib.fold.rect().center())
            previous=shell.editor.camera()
            lib.fold.click()
            QTest.qWait(220)
            assert lib.width()==52 and lib.fold.mapTo(w,lib.fold.rect().center())==center
            assert lib.cards["图片"].toolTip()=="图片条件"
            lib.fold.click()
            QTest.qWait(50)
            lib.fold.click()
            QTest.qWait(50)
            lib.fold.click()
            QTest.qWait(210)
            assert lib.width()==240 and shell.editor.camera()==previous
            lib.toggle_group("识别")
            QTest.qWait(185)
            assert not lib.cards["图片"].isEnabled()
            lib.query.setText("图片条件")
            assert lib.cards["图片"].isEnabled()
            lib.query.clear()
            lib.toggle_group("识别")
            QTest.qWait(185)
            assert visible_cards()>=16
            shell.bar.filename.click()
            QTest.qWait(25)
            chooser=app.activePopupWidget()
            assert chooser and name in [a.text() for a in chooser.actions()]
            chooser.close()
            QTest.qWait(25)
            assert len(w.scene.nodes) == 4 and len(w.scene.edges) == 4
            camera = controls.canvas.snapshot(False)
            shell.bar.tabs[1].click()
            frame = texture(source, "15-Demo.png", QRect(32, 170, 783, 357))
            preview_sample(shell.center, frame)
            shell.center.preview.overlay = ((314, 219, 193, 59), (0, 0, 783, 357), .968)
            capture("23-Run-navigation")
            status = controls.status()["workspace"]
            assert status["page"] == "run" and not status["following_live"] and status["position_ms"] == 12400
            shell.bar.tabs[2].click()
            capture("24-Toolbox")
            shell.bar.tabs[0].click()
            assert controls.canvas.snapshot(False)["canvas_revision"] == camera["canvas_revision"]
            assert w.scene.nodes[2].isSelected()
            assert controls.status()["workspace"]["page"] == "editor"
            props = shell.editor.inspector
            props.slider.setValue(84)
            assert w.scene.nodes[2].params["图片列表"][0]["name"] == "领取-84"
            shell.bar.undo.click()
            assert props.slider.value() == 90
            shell.bar.redo.click()
            assert props.slider.value() == 84
            props.reverse.click()
            assert controls.canvas.graph()["nodes"][1]["params"]["反向判断"]
            shell.bar.undo.click()
            assert not props.reverse.isChecked()
            shell.bar.undo.click()
            assert props.slider.value() == 90
            for size in ((1280, 720), (1024, 640), (960, 600), (960, 510)):
                w.resize(*size)
                for i in range(3):
                    shell.bar.tabs[i].click()
                    QTest.qWait(45)
                    assert (w.width(), w.height()) == size, w.minimumSizeHint()
                    assert shell.pages.currentIndex() == i
                    if i==0:
                        assert visible_cards()>={720:10,640:9,600:8,510:6}[size[1]]
                        shell.editor.fit()
                    assert abs(shell.bar.well.geometry().center().x()-shell.bar.width()/2)<=1
                    assert shell.bar.filename.geometry().right()<shell.bar.well.x()
                    if output and size[0] == 1280:
                        if i == 1:
                            preview_sample(shell.center, frame)
                            shell.center.preview.overlay = ((314, 219, 193, 59), (0, 0, 783, 357), .968)
                        capture(f"small-{i}")
            shell.switch(0)
            library = shell.editor.library
            library.select(1)
            assert shell.page_id()=="editor" and library.workflows.isVisible() and w.view.isVisible()
            assert library.workflows.rows.count()==1
            assert not shell.stack
            library.select(0)
            library.query.setText("延迟")
            assert library.cards["延迟"].isVisible() and not library.cards["图片"].isVisible()
            item = library.cards["延迟"]
            with patch.object(ui.DraggableButton, "start_drag") as start_drag:
                QTest.mousePress(item, Qt.LeftButton, Qt.NoModifier, QPoint(12, 18))
                QTest.mouseMove(item, QPoint(85, 18))
                QTest.mouseRelease(item, Qt.LeftButton, Qt.NoModifier, QPoint(85, 18))
                assert start_drag.call_count == 1
            library.first()
            QTest.qWait(110)
            assert len(w.scene.nodes) == 5
            w.activateWindow()
            QTest.qWait(40)
            spin=shell.editor.inspector.controls["时长"]
            spin.setFocus()
            assert spin.hasFocus()
            spin.selectAll()
            QTest.keyClicks(spin,"178")
            with patch.object(w,"_do_save",wraps=w._do_save) as save:
                QTest.keyClick(spin,Qt.Key_S,Qt.ControlModifier)
                save.assert_called_once_with(name)
            QTest.qWait(70)
            saved=documents.read(controls.root,name).graph["nodes"]
            assert len(saved)==5 and saved[-1]["params"]["时长"]==178
            assert not shell.status()["pending_edits"] and name not in w.script_dirty
            w.view.setFocus()
            with patch.object(w,"_do_save",wraps=w._do_save) as save:
                QTest.keyClick(w.view,Qt.Key_S,Qt.ControlModifier)
                save.assert_called_once_with(name)
                shell.bar.save.click()
                assert save.call_count==2
            shell.editor.create.click()
            QTest.qWait(160)
            assert w.active_script and w.active_script != name
            check_repeated_drops(w)
            assert not errors, errors[:3]
            print("PASS shell, 3 workspaces, navigation, real .af, editing, undo/redo, repeated drops and resizing")
        finally:
            if shell is not None:
                shell.shutdown()
            controls.close()
    assert not errors, errors[:3]


if __name__ == "__main__":
    run(*(Path(p).resolve() for p in sys.argv[1:]))
