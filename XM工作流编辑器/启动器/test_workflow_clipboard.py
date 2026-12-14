"""Integration checks in a disposable editor, with isolated settings and resources."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import traceback

from PySide6.QtCore import QObject, QMetaObject, Qt, Slot, QTimer, QEventLoop, QPointF, QPoint, QStandardPaths, QEvent
from PySide6.QtGui import QKeyEvent, QMouseEvent, QEnterEvent, QCursor
from PySide6.QtWidgets import QApplication, QMenu, QLineEdit, QMessageBox, QDialog

ROOT = Path(__file__).resolve().parents[2]
PATCHES = ROOT / 'XM工作流编辑器/启动器'
OUTPUT = ROOT / '.xm_analysis/clipboard_connection_tests.json'


class Checks(list):
    def append(self, value):
        super().append(value)
        OUTPUT.with_name('clipboard_progress.json').write_text(json.dumps(self), encoding='utf-8')


def load(name):
    spec = importlib.util.spec_from_file_location('af_' + name, PATCHES / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def wait(ms=100):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def key_click(widget, key):
    QApplication.sendEvent(widget, QKeyEvent(QEvent.KeyPress, key, Qt.NoModifier))
    QApplication.sendEvent(widget, QKeyEvent(QEvent.KeyRelease, key, Qt.NoModifier))


def mouse(widget, kind, point, button=Qt.NoButton, buttons=Qt.NoButton):
    receiver = widget.quickWindow()
    global_point = QPointF(widget.mapToGlobal(point.toPoint()))
    QApplication.sendEvent(receiver, QEnterEvent(point, point, global_point))
    QApplication.sendEvent(receiver, QMouseEvent(kind, point, global_point, button, buttons, Qt.NoModifier))


def checks(directory):
    for widget in QApplication.topLevelWidgets():
        for timer in widget.findChildren(QTimer):
            timer.stop()
        widget.hide()
        if isinstance(widget, QDialog):
            widget.setModal(False)
            widget.setWindowModality(Qt.NonModal)
    import diaoyong.huodong
    diaoyong.huodong.check_huodong = lambda parent=None: None
    diaoyong.huodong._xeb4e = lambda *args: None
    from mainapp.zujian import app_settings
    from mainapp.script_engine.hotkeys import GlobalInputMonitor
    GlobalInputMonitor.start = lambda self: None
    app_settings.settings_path = lambda: str(directory / 'settings.ini')
    location = QStandardPaths.writableLocation
    QStandardPaths.writableLocation = lambda kind: str(directory / 'documents') if kind == QStandardPaths.DocumentsLocation else location(kind)
    from mainapp import ui
    from mainapp.qml_canvas import quick_view as quick
    clipboard, connections = load('workflow_clipboard'), load('connection_interaction')
    clipboard.install_editor()
    connections.install_editor()
    previous = quick.QuickGraphView._setup_qml
    clipboard.install_editor()
    connections.install_editor()
    assert quick.QuickGraphView._setup_qml is previous
    results = Checks()
    results.append('idempotent_install')
    guard = QTimer(QApplication.instance())
    def dismiss_dialogs():
        for widget in QApplication.topLevelWidgets():
            if isinstance(widget, QMessageBox) and widget.isVisible():
                OUTPUT.with_name('clipboard_dialogs.txt').write_text(widget.text(), encoding='utf-8')
                widget.reject()
    guard.timeout.connect(dismiss_dialogs)
    guard.start(200)
    source_name = '测试流程'
    root = directory / 'documents/AF自动化工作流'
    root.mkdir(parents=True)
    ui.MainWindow.default_workflow_dir = lambda self: str(root)
    window = ui.MainWindow()
    window._collect_unsaved_scripts = lambda: []
    window._cleanup_temp_and_exit = lambda event: event.accept()
    window.show()
    source = root / source_name
    (source / '图片存储/卡片').mkdir(parents=True)
    image = source / '图片存储/卡片/template.png'
    image.write_bytes(b'image fixture')
    (source / '录制存储/成员').mkdir(parents=True)
    recording = source / '录制存储/成员/test.jslz'
    recording.write_bytes(b'recording fixture')
    data = {'nodes': [{'id': i, 'type': {1: '启停', 2: '鼠标'}.get(i, '延迟'), 'workflow': source_name,
                       'x': x, 'y': y, 'card_id': f'A{i:03}', 'params': {'时长': i}, 'annotation': f'注释{i}'}
                      for i, x, y in [(1, 0, 0), (2, 350, 0), (3, 700, -180), (4, 700, 200)]],
            'edges': [{'from': {'node': a, 'port': p}, 'to': {'node': b, 'port': q}, 'params': {'次数': 7}}
                      for a, p, b, q in [(1, '启动', 2, '入口'), (2, '出口', 3, '入口'),
                                        (2, '出口', 4, '入口'), (3, '出口', 2, '循环')]],
            'groups': [{'id': 'G001', 'name': '测试编组', 'workflow': source_name, 'child_node_ids': [1],
                        'color': '#8899aa', 'manual_rect': [-30, -50, 250, 220]}],
            'settings': {'fixture_setting': 17}}
    data['nodes'][1]['params']['图片列表'] = [{'saved_path': str(image)}]
    scene = window.scene
    scene.deserialize(data)
    scene.active_workflow_name = source_name
    window.active_script = source_name
    window.view.set_empty_overlay_visible(False)
    window.scripts[source_name] = json.loads(json.dumps(data))
    window.script_dirty.add(source_name)
    window.script_list.add_workflow_with_name(source_name)
    assert len(scene.edges) == 4, scene.serialize()
    scene.nodes[2].params['时长'] = 12345
    window.view._request_full_refresh()
    window.view.fitInView(scene.itemsBoundingRect(), Qt.KeepAspectRatio)
    wait()
    assert not window.view.errors(), [e.toString() for e in window.view.errors()]
    assert window.view.rootObject() is not None
    results.append('real_qml_load')

    original_nodes = list(scene.nodes.values())
    assert ui.copy_nodes_to_clipboard(scene, original_nodes) == 4
    target = ui.GraphScene()
    target.active_workflow_name = '目标'
    existing = target.add_node('延迟', QPointF(900, 900), '目标')
    new = ui.paste_cards_from_clipboard(target, QPointF(100, 100))
    assert len(new) == 4 and len(target.edges) == 4
    assert all(e.start_port.node in new and e.end_port.node in new for e in target.edges)
    assert all(e.start_port.node is not existing and e.end_port.node is not existing for e in target.edges)
    assert all(e.params == {'次数': 7} for e in target.edges)
    assert new[1].pos() - new[0].pos() == original_nodes[1].pos() - original_nodes[0].pos()
    new2 = ui.paste_cards_from_clipboard(target, QPointF(100, 100))
    assert len(new2) == 4 and len(target.edges) == 8
    assert set(n.card_id for n in new).isdisjoint(n.card_id for n in new2)
    loaded = ui.GraphScene()
    loaded.deserialize(target.serialize())
    assert len(loaded.edges) == 8
    results.append('shared_clipboard_cross_workflow_branches_loops_repeated_ids_reload')
    partial = json.loads(scene.build_card_clipboard(original_nodes[:2]))
    assert len(partial['edges']) == 1
    partial.pop('edges')
    assert len(target.paste_card_clipboard(json.dumps(partial), QPointF())) == 2
    results.append('partial_selection_and_legacy_clipboard')
    bad = json.loads(scene.build_card_clipboard(original_nodes[:2]))
    bad['cards'][0]['type'] = 'unknown'
    notices = []
    clipboard._notice = lambda scene, text: notices.append(text)
    before = len(target.edges)
    assert len(target.paste_card_clipboard(json.dumps(bad), QPointF())) == 1
    wait()
    assert len(target.edges) == before and notices
    results.append('skipped_card_does_not_miswire_and_failure_notice')
    term_data = json.loads(scene.build_card_clipboard(original_nodes))
    term_data['edges'][-1]['params']['循环设置'] = {'终止': {'启用': True, '节点': '4', '名称': '延迟'}}
    term_nodes = target.paste_card_clipboard(json.dumps(term_data), QPointF())
    assert target.edges[-1].params['循环设置']['终止']['节点'] == str(term_nodes[-1].node_id)
    term_data['edges'][-1]['params']['循环设置']['终止']['节点'] = '999999'
    target.paste_card_clipboard(json.dumps(term_data), QPointF())
    wait()
    assert not target.edges[-1].params['循环设置']['终止']['启用']
    assert '终止目标' in notices[-1]
    results.append('loop_termination_references_remapped_and_missing_target_reported')

    clipboard.copy_workflow(window.script_list, source_name)
    name = clipboard.paste_workflow(window.script_list)
    assert name == source_name + '副本'
    graph = ui.MainWindow.decode_workflow((root / name / (name + '.af')).read_bytes())
    assert len(graph['edges']) == 4 and graph['groups'][0]['workflow'] == name
    assert graph['nodes'][1]['params']['时长'] == 12345
    assert graph['settings']['fixture_setting'] == 17
    copied_image = Path(graph['nodes'][1]['params']['图片列表'][0]['saved_path'])
    assert copied_image == root / name / image.relative_to(source)
    assert copied_image.read_bytes() == image.read_bytes()
    assert (root / name / recording.relative_to(source)).read_bytes() == recording.read_bytes()
    copied_image.write_bytes(b'changed copy')
    assert image.read_bytes() == b'image fixture'
    assert window.active_script == source_name and source_name in window.script_dirty
    assert scene.nodes[2].params['时长'] == 12345 and not (source / (source_name + '.af')).exists()
    assert clipboard.paste_workflow(window.script_list) == source_name + '副本2'
    (root / (source_name + '副本3')).mkdir()
    assert clipboard.paste_workflow(window.script_list) == source_name + '副本4'
    results.append('workflow_unsaved_snapshot_groups_settings_resources_independence_unique_names')
    clipboard.copy_workflow(window.script_list, name)
    assert clipboard.paste_workflow(window.script_list) == name + '副本'
    results.append('inactive_workflow_copy')
    clipboard.copy_workflow(window.script_list, source_name)
    recording.unlink()
    count = len(list(root.iterdir()))
    try:
        clipboard.paste_workflow(window.script_list)
        raise AssertionError('missing resource accepted')
    except FileNotFoundError:
        pass
    assert len(list(root.iterdir())) == count
    recording.write_bytes(b'recording fixture')
    copytree = clipboard.shutil.copytree
    clipboard.shutil.copytree = lambda *a, **kw: (_ for _ in ()).throw(OSError('simulated write failure'))
    try:
        try:
            clipboard.paste_workflow(window.script_list)
            raise AssertionError('write failure accepted')
        except OSError:
            pass
    finally:
        clipboard.shutil.copytree = copytree
    assert len(list(root.iterdir())) == count
    results.append('missing_resource_and_copy_failure_rollback')
    empty_name = '空流程'
    window.scripts[empty_name] = {'nodes': [], 'edges': [], 'groups': [], 'settings': {}}
    window.script_list.add_workflow_with_name(empty_name)
    clipboard.copy_workflow(window.script_list, empty_name)
    assert clipboard.paste_workflow(window.script_list) == empty_name + '副本'
    results.append('empty_unsaved_workflow')
    menus = []
    def capture_menu():
        for menu in QApplication.topLevelWidgets():
            if isinstance(menu, QMenu) and menu.isVisible():
                menus.append([(a.text(), a.isEnabled()) for a in menu.actions()])
                menu.close()
    try:
        QTimer.singleShot(100, capture_menu)
        window.script_list.on_tree_context(QPoint(10000, 10000))
        assert ('粘贴工作流', True) in menus[-1]
        QApplication.clipboard().setText('invalid')
        QTimer.singleShot(100, capture_menu)
        window.script_list.on_tree_context(QPoint(10000, 10000))
        assert ('粘贴工作流', False) in menus[-1]
        tree = window.script_list.tree
        QTimer.singleShot(100, capture_menu)
        window.script_list.on_tree_context(tree.visualItemRect(tree.topLevelItem(0)).center())
        assert any(text == '复制工作流' for text, _ in menus[-1])
    finally:
        capture_menu()
    results.append('workflow_and_blank_area_context_menus')

    view = window.view
    window.raise_()
    window.activateWindow()
    view._sync_bridge_transform()
    wait(180)
    tools = view._af_connections
    edge = scene.edges[1]
    geom = view._edge_model._compute_edge_geometry(edge)
    point = QPointF(.125 * geom['startX'] + .375 * geom['c1x'] + .375 * geom['c2x'] + .125 * geom['endX'],
                    .125 * geom['startY'] + .375 * geom['c1y'] + .375 * geom['c2y'] + .125 * geom['endY'])
    assert connections.hit_edge(view, point) is edge
    tools.hoverAt(point.x(), point.y())
    assert tools.edge is edge
    assert view._node_model._role_value(edge.start_port.node, 'related')
    assert view._node_model._role_value(edge.end_port.node, 'related')
    assert quick._xf8f7(edge, geom)['emphasis']
    tools.clearLine()
    assert not view._node_model._role_value(edge.end_port.node, 'related')
    tools.hoverPort(str(edge.start_port.node.node_id), 'output', 0, True)
    assert sum(tools.highlights(e) for e in scene.edges) == 2
    tools.hoverPort(str(edge.start_port.node.node_id), 'output', 0, False)
    assert not any(tools.highlights(e) for e in scene.edges)
    results.append('line_hover_highlights_two_cards_and_port_hover_highlights_exact_branches')
    local = view.mapFromScene(point)
    mouse(view, QEvent.MouseMove, QPointF(local))
    wait()
    if tools.edge is not edge:
        debug = {'local': str(local), 'point': str(point), 'source': view.source().toString(),
                 'transform': [view._zoom, view._panX, view._panY],
                 'qml_transform': [view.rootObject().property(k) for k in ('zoom', 'panX', 'panY')],
                 'context': str(view.rootContext().contextProperty('afConnectionTools')), 'areas': []}
        for item in view.rootObject().findChildren(QObject):
            if 'MouseArea' in item.metaObject().className():
                debug['areas'].append({k: str(item.property(k)) for k in ('objectName', 'x', 'y', 'width', 'height', 'enabled', 'visible', 'containsMouse', 'mouseX', 'mouseY', 'hoverEnabled')})
        (directory / 'hover_failure.json').write_text(json.dumps(debug, ensure_ascii=False, indent=2), encoding='utf-8')
        raise AssertionError('QML line hover did not reach tools')
    window.grab().save(str(directory / 'hover_connection.png'))
    port_point = view.mapFromScene(QPointF(geom['startX'], geom['startY']))
    mouse(view, QEvent.MouseMove, QPointF(port_point))
    wait()
    assert tools.port is not None and tools.port[0] == edge.start_port.node.node_id, (tools.port, port_point)
    assert sum(tools.highlights(e) for e in scene.edges) == 2
    window.grab().save(str(directory / 'hover_port.png'))
    results.append('actual_qml_mouse_line_and_port_hover')
    original_zoom = view._zoom
    scene.set_edge_straight(True)
    straight = view._edge_model._compute_edge_geometry(edge)
    assert straight['straight']
    straight_point = QPointF((straight['c1x'] + straight['c2x']) / 2, (straight['c1y'] + straight['c2y']) / 2)
    for zoom in (0.4, 2.0):
        view._zoom = zoom
        assert connections.hit_edge(view, straight_point) is edge
    view._zoom = original_zoom
    scene.set_edge_straight(False)
    window.apply_theme(True)
    tools.hoverAt(point.x(), point.y())
    assert quick._xf8f7(edge, geom)['color'] == '#22d3ee'
    wait()
    window.grab().save(str(directory / 'hover_connection_dark.png'))
    window.apply_theme(False)
    results.append('straight_connections_zoom_and_dark_theme')
    mouse(view, QEvent.MouseMove, QPointF(local))
    mouse(view, QEvent.MouseButtonPress, QPointF(local), Qt.LeftButton, Qt.LeftButton)
    mouse(view, QEvent.MouseButtonRelease, QPointF(local), Qt.LeftButton)
    wait()
    assert scene.selectedItems() == [edge]
    assert quick._xf8f7(edge, geom)['emphasis']
    window.grab().save(str(directory / 'selected_connection.png'))
    view.set_delete_confirm_enabled(True)
    view.setFocus()
    view.rootObject().forceActiveFocus()
    key_click(view, Qt.Key_Backspace)
    wait()
    assert edge not in scene.edges and len(scene.edges) == 3
    assert len(scene.nodes) == 4
    results.append('actual_qml_backspace_deletes_only_selected_connection_without_prompt')
    remaining = scene.edges[0]
    remaining.setSelected(True)
    scene.engine_locked = True
    view._delete_selection()
    assert remaining in scene.edges
    scene.engine_locked = False
    edit = QLineEdit(window)
    edit.setText('abc')
    edit.show()
    edit.setFocus()
    key_click(edit, Qt.Key_Backspace)
    assert edit.text() == 'ab' and remaining in scene.edges
    results.append('engine_lock_and_text_backspace_preserve_connections')
    import textwrap
    bootstrap = (PATCHES / 'offline_start.py').read_text(encoding='utf-8')
    begin = bootstrap.index('            clipboard_path = ')
    end = bootstrap.index('            app.setApplicationVersion', begin)
    previous = ui.GraphScene.build_card_clipboard
    exec(compile(textwrap.dedent(bootstrap[begin:end]), '<clipboard-startup>', 'exec'),
         {'Path': Path, 'sys': sys, 'importlib': importlib})
    assert ui.GraphScene.build_card_clipboard is previous
    results.append('exact_offline_startup_loader')
    load('test_connection_direction').checks(window, directory, results, wait)
    target.clear_graph()
    loaded.clear_graph()
    window.hide()
    return results


class Runner(QObject):
    @Slot()
    def run(self):
        directory = Path(tempfile.mkdtemp(prefix='clipboard_connections_', dir=ROOT / '.xm_analysis'))
        cursor = QCursor.pos()
        import faulthandler
        trace = (directory / 'stacks.txt').open('w')
        faulthandler.dump_traceback_later(10, repeat=True, file=trace)
        try:
            result = {'ok': True, 'checks': checks(directory), 'artifacts': str(directory)}
        except BaseException:
            result = {'ok': False, 'error': traceback.format_exc(), 'artifacts': str(directory)}
        finally:
            QCursor.setPos(cursor)
        OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        faulthandler.cancel_dump_traceback_later()
        trace.close()


app = QApplication.instance()
app._af_clipboard_test = Runner()
app._af_clipboard_test.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_clipboard_test, 'run', Qt.QueuedConnection)
