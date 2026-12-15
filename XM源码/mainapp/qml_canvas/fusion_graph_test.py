"""Qt smoke test for the optional graph, entirely inside a temporary library."""
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace


def run():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_QUICK_BACKEND", "software")
    from PySide6.QtCore import Qt, QPoint, qInstallMessageHandler
    from PySide6.QtGui import QImage
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    if os.name == "nt":
        # The portable interpreter does not inherit the XM launcher's DLL path.
        import ctypes
        import PySide6
        ctypes.WinDLL(str(Path(PySide6.__file__).parent / "Qt6QuickShapes.dll"))
    app = QApplication.instance() or QApplication([])
    from mainapp.ui import GraphScene
    from .quick_view import QuickGraphView
    from .fusion_graph import sample_graph

    messages = []
    handler = qInstallMessageHandler(lambda _, __, message: messages.append(message))
    try:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            asset = root / ".xm-assets" / "按钮.png"
            asset.parent.mkdir()
            image = QImage(320, 120, QImage.Format_RGB32)
            image.fill(Qt.darkBlue)
            assert image.save(str(asset))
            scene = GraphScene()
            scene.set_grid_enabled(False)
            view = QuickGraphView(scene)
            view._xm_controls = SimpleNamespace(root=root)
            assert not view.errors(), [e.toString() for e in view.errors()]
            view.resize(1672, 875)
            view.show()
            graph = sample_graph(asset)
            scene.deserialize(graph)
            before = scene.serialize()
            card = scene.nodes[2]
            old_bounds, old_pin = card.boundingRect(), card.outputs[0][1].pos()
            view.set_fusion(True)
            view.fit_fusion()
            QTest.qWait(100)
            from .fusion_graph import glyph
            assert glyph("图片").startswith("data:image/svg+xml;base64,")
            view.set_fusion_dots(False)
            assert not view.rootObject().property("fusionDots")
            view.set_fusion_dots(True)
            assert view.rootObject().property("fusionDots") and not scene.grid_enabled
            assert card._fusion_visual["detail"].endswith("90%")
            assert scene.serialize() == before
            for node in scene.nodes.values():
                rect = node.sceneBoundingRect()
                assert view.mapFromScene(rect.topLeft()).x() >= 320
                assert view.mapFromScene(rect.bottomRight()).x() <= view.width() - 400

            def visible_edges():
                return sum(view._edge_model._compute_edge_geometry(e)["visible"] for e in scene.edges)

            assert visible_edges() == 3 and len(scene.edges) == 4
            view._af_connections.setDirection(True)
            assert visible_edges() == 4
            view._af_connections.setDirection(False)
            view.set_fusion(False)
            assert card.boundingRect() == old_bounds and card.outputs[0][1].pos() == old_pin
            assert scene.serialize() == before
            view.set_fusion(True)
            app.processEvents()
            source = view.mapFromScene(card.outputs[0][1].scenePos()).toPoint()
            target = view.mapFromScene(scene.nodes[3].inputs[0][1].scenePos()).toPoint()
            QTest.mouseClick(view, Qt.RightButton, Qt.NoModifier, source)
            QTest.qWait(100)
            assert len(scene.edges) == 3 and visible_edges() == 3
            QTest.mousePress(view, Qt.LeftButton, Qt.NoModifier, source)
            QTest.mouseMove(view, target)
            QTest.qWait(50)
            assert view._bridge.pendingEdge.get("snapped")
            QTest.mouseRelease(view, Qt.LeftButton, Qt.NoModifier, target)
            QTest.mouseMove(view, QPoint(20, 20))
            QTest.qWait(80)
            assert len(scene.edges) == 4 and visible_edges() == 3
            assert not view._bridge.pendingEdge
            # Narrow legacy spacing must not grow a thumbnail over the action.
            graph["nodes"][2].update(x=514, y=200)
            scene.deserialize(graph)
            view.fit_fusion()
            app.processEvents()
            assert not scene.nodes[2].sceneBoundingRect().intersects(scene.nodes[3].sceneBoundingRect())
            scene.clearSelection()
            view.close()
            view.deleteLater()
            QTest.qWait(50)
            issues = [m for m in messages if ".qml:" in m]
            assert not issues, issues
    finally:
        qInstallMessageHandler(handler)


if __name__ == "__main__":
    run()
    print("Fusion graph checks passed")
