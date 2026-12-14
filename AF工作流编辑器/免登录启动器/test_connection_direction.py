"""Alt preview checks, called by the disposable editor integration suite."""
import json
import time
from PySide6.QtCore import QObject, QEvent, Qt, qInstallMessageHandler
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QDialog


def checks(window, directory, results, wait):
    view, scene = window.view, window.scene
    tools = view._af_connections
    flow = view.rootObject().findChild(QObject, 'directionFlow')
    endpoints = view.rootObject().findChild(QObject, 'directionEndpoints')
    assert flow is not None and endpoints is not None
    engine = view.engine()
    engine.globalObject().setProperty('testDirectionFlow', engine.newQObject(flow))
    engine.globalObject().setProperty('testDirectionEndpoints', engine.newQObject(endpoints))
    def js(text):
        result = engine.evaluate(text)
        assert not result.isError(), result.toString()
        return result.toVariant()
    def key(kind, code, modifiers=Qt.AltModifier, repeat=False):
        QApplication.sendEvent(view, QKeyEvent(kind, code, modifiers, '', repeat))
    messages = []
    handler = qInstallMessageHandler(lambda kind, context, message: messages.append(message))
    try:
        scene.clearSelection()
        tools.clearLine()
        tools.port = None
        tools.refresh()
        snapshot = scene.serialize()
        key(QEvent.KeyPress, Qt.Key_Alt)
        assert tools.directionActive
        wait(120)
        assert js('testDirectionFlow.paths.length') == len(scene.edges)
        assert js('testDirectionFlow.visible')
        for node in scene.nodes.values():
            for name in ('inputs', 'outputs'):
                values = view._node_model._role_value(node, name)
                assert [item['trace'] for item in values] == [bool(p.edges) for _, p in getattr(node, name)]
        assert js('testDirectionFlow.paths.every(function(p) { var a=testDirectionFlow.pointAt(p,0), b=testDirectionFlow.pointAt(p,p.length); return Math.abs(a.x-(p.edge.startX*testDirectionFlow.zoom+testDirectionFlow.panX))<0.01 && Math.abs(b.y-(p.edge.endY*testDirectionFlow.zoom+testDirectionFlow.panY))<0.01 })')
        window.grab().save(str(directory / 'alt_light.png'))
        first = view.grabFramebuffer()
        wait(180)
        second = view.grabFramebuffer()
        assert first != second, 'No animated frames'
        assert scene.serialize() == snapshot
        key(QEvent.KeyRelease, Qt.Key_Alt, repeat=True)
        assert tools.directionActive
        key(QEvent.KeyPress, Qt.Key_Alt, repeat=True)
        key(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier)
        assert not tools.directionActive
        wait()
        assert not js('testDirectionFlow.visible')
        results.append('alt_hold_release_repeat_animation_and_exact_ports_without_data_changes')

        key(QEvent.KeyPress, Qt.Key_Alt)
        key(QEvent.KeyPress, Qt.Key_Tab)
        assert not tools.directionActive
        key(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier)
        key(QEvent.KeyPress, Qt.Key_Alt, Qt.AltModifier | Qt.ControlModifier)
        assert not tools.directionActive
        key(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier)
        for kind in (QEvent.WindowDeactivate, QEvent.Hide, QEvent.Close):
            tools.setDirection(True)
            tools.eventFilter(window, QEvent(kind))
            assert not tools.directionActive
        tools.setDirection(True)
        tools.eventFilter(QApplication.instance(), QEvent(QEvent.ApplicationDeactivate))
        assert not tools.directionActive
        dialog = QDialog(window)
        dialog.setModal(True)
        tools.setDirection(True)
        tools.eventFilter(dialog, QEvent(QEvent.Show))
        assert not tools.directionActive
        dialog.deleteLater()
        results.append('alt_combinations_deactivation_hide_close_and_modal_cleanup')

        key(QEvent.KeyPress, Qt.Key_Alt)
        scene.engine_locked = True
        assert tools.directionActive
        assert any(item['trace'] for node in scene.nodes.values() for item in view._node_model._role_value(node, 'inputs'))
        scene.engine_locked = False
        window.apply_theme(True)
        wait()
        window.grab().save(str(directory / 'alt_dark.png'))
        scene.set_edge_straight(True)
        view._request_full_refresh()
        wait()
        assert js('testDirectionFlow.paths.every(function(p) { return p.edge.straight && p.points.length===4 })')
        scene.set_edge_straight(False)
        window.apply_theme(False)
        group = next(iter(scene.groups.values()))
        group.toggle_collapsed()
        view._request_full_refresh()
        wait()
        assert js('testDirectionFlow.paths.some(function(p) { return p.edge.sourceHidden || p.edge.targetHidden })')
        window.grab().save(str(directory / 'alt_collapsed.png'))
        group.toggle_collapsed()
        old_zoom = view._zoom
        view._zoom = 0.5
        view._sync_bridge_transform()
        view._request_full_refresh()
        wait()
        assert js('testDirectionFlow.zoom') == 0.5
        window.grab().save(str(directory / 'alt_zoomed_out.png'))
        view._zoom = old_zoom
        view._sync_bridge_transform()
        key(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier)
        results.append('alt_preview_themes_straight_zoom_collapsed_groups_and_running_state')

        key(QEvent.KeyPress, Qt.Key_Alt)
        view._request_full_refresh()
        wait()
        begin = time.perf_counter()
        count = js('(function() { var original=testDirectionFlow.rawEdges[0], list=[]; for(var i=0;i<1000;i++) {var e=Object.assign({},original); e.itemId=i+1; list.push(e)} testDirectionFlow.rawEdges=list; testDirectionFlow.rebuildCached(); return testDirectionFlow.paths.length })()')
        rebuild_ms = (time.perf_counter() - begin) * 1000
        assert count == 1000 and js('testDirectionFlow.frameInterval') == 66
        original_paths = js('testDirectionFlow.paths.length')
        wait(200)
        # The preview clock paints cached paths; it never re-queries Python per frame.
        assert js('testDirectionFlow.paths.length') == original_paths
        (directory / 'alt_performance.json').write_text(json.dumps({'visible_connections': count, 'rebuild_ms': round(rebuild_ms, 2), 'requested_frame_interval_ms': 66}), encoding='utf-8')
        key(QEvent.KeyRelease, Qt.Key_Alt, Qt.NoModifier)
        results.append('thousand_visible_connections_cached_paths_and_adaptive_frame_interval')
        bad = [message for message in messages if any(word in message for word in ('ReferenceError', 'TypeError', 'is not a function', 'Unable to assign'))]
        assert not bad, bad
    finally:
        tools.setDirection(False)
        qInstallMessageHandler(handler)
        (directory / 'alt_qml_messages.json').write_text(json.dumps(messages, ensure_ascii=False, indent=2), encoding='utf-8')
