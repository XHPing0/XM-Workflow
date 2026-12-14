"""Isolated editor integration checks; no real recognition or game input."""
import ast
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
PATCHES = ROOT / 'XM工作流编辑器/启动器'
OUTPUT = ROOT / '.xm_analysis/editor_extensions_tests.json'
CHECKS = []


def load(name):
    fullname = 'af_' + name
    if fullname in sys.modules:
        return sys.modules[fullname]
    spec = importlib.util.spec_from_file_location(fullname, PATCHES / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    sys.modules[fullname] = module
    spec.loader.exec_module(module)
    return module


def passed(name):
    CHECKS.append(name)
    OUTPUT.with_name('editor_extensions_progress.json').write_text(json.dumps(CHECKS), encoding='utf-8')


def arithmetic_checks():
    number = load('number_parameters')
    for expression, value, expected in [('x', 4, 4), ('(x+10)/2', 4, 7),
            ('-x + +2', -3, 5), ('x%3', 8, 2), ('x*2-1', 1.25, 1.5), ('x/4', 1, .25)]:
        assert number.calculate(expression, value) == expected
    for expression in ('', 'x**2', 'x//2', 'y+1', 'abs(x)', '__import__("os")',
                       'x.real', 'x[0]', 'True', '[1]', '1e999', '1+' * 260 + 'x'):
        try:
            number.parse_formula(expression)
        except ValueError:
            pass
        else:
            raise AssertionError(expression)
    for expression in ('x/0', 'x%0', '1e308*x'):
        try:
            number.calculate(expression, 100)
        except ValueError:
            pass
        else:
            raise AssertionError(expression)
    passed('arithmetic_operators_ast_security_and_finite_results')


def wait(ms=20):
    from PySide6.QtCore import QEventLoop, QTimer
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def until(predicate, label, timeout=4):
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError('等待超时：' + label)
        wait(10)


def numeric_checks(directory):
    from mainapp.script_engine import parameters
    from mainapp.script_engine.values import ParameterPacket, PointValue, TextValue
    from mainapp.zujian import data_relay, lang_table
    number = load('number_parameters')
    number.install_editor()
    number.install_editor()
    packet = ParameterPacket(fields={'n': 12, 't': TextValue(' １２.５ '), 's': '-3',
                                     'p': PointValue('screen', 3, 4), 'b': True, 'note': TextValue('剩余12')},
                             metadata={'original': 1}, source_node='source', source_port='参数')
    params = {'传入参数类型': '数值', '数据处理方式': '算式计算', '计算算式': '(x+10)/2'}
    output = parameters.apply_relay(packet, params)
    assert output.get('n') == 11 and output.get('t').text == '11.25' and output.get('s') == '3.5'
    assert output.get('p') == packet.get('p') and output.get('b') is True
    assert output.get('note') == packet.get('note') and output.metadata == packet.metadata
    assert output.source_node == packet.source_node and output.source_port == packet.source_port
    assert parameters.apply_relay(output, params).get('n') == 10.5
    for fields in ({'x': TextValue('abc')}, {'x': True}, {'x': float('nan')}, {'x': TextValue('1e999')}):
        try:
            parameters.apply_relay(ParameterPacket(fields), params)
        except Exception as exc:
            assert type(exc).__name__ == 'RelayConfigError', repr(exc)
        else:
            raise AssertionError(fields)
    passed('numeric_packets_texts_metadata_chaining_and_errors')

    class Node:
        card_id = 'NUM1'
        def __init__(self, params):
            self.params = dict(params)
        def update(self):
            pass
    node = Node(params)
    dialog = data_relay.DataRelaySettingsDialog(node_item=node)
    assert dialog.input_type_combo.currentText() == lang_table.v('数值')
    assert dialog.formula_edit.text() == '(x+10)/2'
    for kind, processes in number.PROCESSES.items():
        dialog.input_type_combo.setCurrentText(lang_table.v(kind))
        assert [dialog.process_type_combo.itemText(i) for i in range(dialog.process_type_combo.count())] == [lang_table.v(p) for p in processes]
        for process in processes:
            dialog.process_type_combo.setCurrentText(lang_table.v(process))
            assert node.params['数据处理方式'] == process
            reloaded = data_relay.DataRelaySettingsDialog(node_item=node)
            assert reloaded.process_type_combo.currentText() == lang_table.v(process), (kind, process)
            reloaded.close()
    dialog.input_type_combo.setCurrentText(lang_table.v('数值'))
    dialog.formula_edit.setText('x**2')
    assert dialog.formula_error.text() and node.params['计算算式'] == 'x**2'
    dialog.formula_edit.setText('x+2')
    assert not dialog.formula_error.text()
    dialog.close()
    passed('relay_type_options_round_trip_and_formula_validation')
    time_module = load('time_parameters')
    stage = directory / 'stage'
    stage.mkdir()
    (stage / 'player_main.py').write_text('def main():\n    return 0\n', encoding='utf-8')
    time_module.stage_player(stage)
    time_module.stage_player(stage)
    source = (stage / 'player_main.py').read_text(encoding='utf-8')
    assert source.count('# AF number parameters bootstrap') == 1
    assert (stage / 'mainapp/script_engine/number_parameters.py').read_bytes() == (PATCHES / 'number_parameters.py').read_bytes()
    compile(source, '<player>', 'exec')
    passed('packaged_player_numeric_bootstrap_idempotent')


def port_checks(window, directory):
    from PySide6.QtCore import QEvent, QObject, QPointF, Qt
    from PySide6.QtGui import QCursor, QEnterEvent, QKeyEvent, QMouseEvent
    from PySide6.QtWidgets import QApplication
    scene, view = window.scene, window.view
    data = {'nodes': [{'id': i, 'type': '延迟', 'workflow': '端口测试', 'card_id': f'P{i:03}',
                       'x': x, 'y': y, 'params': {'时长': 1}}
                      for i, x, y in [(1, 0, 0), (2, 400, 0), (3, 400, 220), (4, 400, 440), (5, 0, 440)]],
            'edges': [{'from': {'node': 1, 'port': '出口'}, 'to': {'node': 2, 'port': '入口'}, 'params': {'original': True}}],
            'groups': [], 'settings': {}}
    scene.deserialize(data)
    scene.active_workflow_name = window.active_script = '端口测试'
    view.set_empty_overlay_visible(False)
    view._request_full_refresh()
    view.fitInView(scene.itemsBoundingRect(), Qt.KeepAspectRatio)
    wait(150)
    receiver = view.quickWindow()
    original_cursor = QCursor.pos()

    def mouse(kind, point, button=Qt.NoButton, buttons=Qt.NoButton):
        gp = QPointF(view.mapToGlobal(point.toPoint()))
        QCursor.setPos(gp.toPoint())
        QApplication.sendEvent(receiver, QEnterEvent(point, point, gp))
        QApplication.sendEvent(receiver, QMouseEvent(kind, point, gp, button, buttons, Qt.NoModifier))

    def start(nid=1, label=False):
        point = scene.nodes[nid].outputs[0][1].scenePos()
        point = QPointF(view.mapFromScene(point))
        if label:
            def children(item):
                for child in item.childItems():
                    yield child
                    yield from children(child)
            areas = [item for item in children(view.rootObject()) if item.objectName()]
            area = next((item for item in areas if item.objectName() == f'outputLabelArea:{nid}:0'), None)
            assert area is not None, [item.objectName() for item in areas]
            point = area.mapToScene(QPointF(1, area.height() / 2))
        mouse(QEvent.MouseMove, point)
        wait(70)
        mouse(QEvent.MouseButtonPress, point, Qt.LeftButton, Qt.LeftButton)
        if scene.pending_edge is None:
            window.grab().save(str(directory / 'port_press_failure.png'))
        assert scene.pending_edge is not None, (nid, label, point)
        grab = receiver.mouseGrabberItem()
        assert grab is not None
        if label:
            assert grab.width() == 31, grab.width()
        return point, grab

    def drag(nid, target, label=False):
        point, grab = start(nid, label)
        destination = QPointF(view.mapFromScene(scene.nodes[target].inputs[0][1].scenePos()))
        for i in range(1, 6):
            mouse(QEvent.MouseMove, point + (destination - point) * (i / 5), buttons=Qt.LeftButton)
            wait(20)
            assert receiver.mouseGrabberItem() is grab, '端口刷新丢失鼠标抓取'
        assert view._bridge.property('pendingEdge')
        mouse(QEvent.MouseButtonRelease, destination, Qt.LeftButton)
        wait(70)
        assert scene.pending_edge is None and not view._bridge.property('pendingEdge')
        assert any(e.start_port.node.node_id == nid and e.end_port.node.node_id == target for e in scene.edges)

    try:
        drag(5, 4)
        drag(1, 3)
        drag(1, 4, label=True)
        assert len(scene.edges) == 4 and scene.edges[0].params['original']
        passed('actual_qml_connected_port_and_label_drag_fanout_keep_grab_and_old_edges')
        for cancel in ('escape', 'ungrab', 'deactivate'):
            point, grab = start()
            point += QPointF(80, 70)
            mouse(QEvent.MouseMove, point, buttons=Qt.LeftButton)
            wait(30)
            if cancel == 'escape':
                QApplication.sendEvent(receiver, QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
            elif cancel == 'ungrab':
                grab.ungrabMouse()
            else:
                QApplication.sendEvent(window, QEvent(QEvent.WindowDeactivate))
            wait(30)
            assert scene.pending_edge is None and view._pending_start_port is None
            assert view._connect_snap_port is None and not view._bridge.property('pendingEdge')
            mouse(QEvent.MouseButtonRelease, point, Qt.LeftButton)
            assert len(scene.edges) == 4
        passed('qml_escape_ungrab_deactivate_cancel_preview_without_deleting_edges')
        for dark, straight in ((True, True), (False, False)):
            window.apply_theme(dark)
            scene.set_edge_straight(straight)
            view._apply_zoom_at(.85, view.width() / 2, view.height() / 2)
            view._request_full_refresh()
            wait(100)
            point, _ = start()
            mouse(QEvent.MouseMove, point + QPointF(60, 30), buttons=Qt.LeftButton)
            wait(30)
            assert view._bridge.property('pendingEdge')
            view._af_connections.cancelConnection()
            mouse(QEvent.MouseButtonRelease, point, Qt.LeftButton)
            assert len(scene.edges) == 4
        passed('connected_port_zoom_straight_dark_light_preview')
        assert not view.errors(), [error.toString() for error in view.errors()]
        window.grab().save(str(directory / 'ports_after_fix.png'))
    finally:
        view._af_connections.cancelConnection()
        QCursor.setPos(original_cursor)


def undo_checks(window, directory):
    from PySide6.QtCore import QPointF, Qt, QEvent
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtWidgets import QApplication, QLineEdit
    from mainapp import ui
    from mainapp.zujian.image_recognition import card_image_root_dir
    undo = load('canvas_undo')
    scene, view = window.scene, window.view
    name = '撤销测试'
    data = {'nodes': [{'id': i, 'type': '图片' if i == 3 else '延迟', 'workflow': name,
                       'x': i * 400, 'y': 0, 'card_id': f'A{i:03}', 'params': {'时长': 1}}
                      for i in (1, 2, 3)],
            'edges': [{'from': {'node': 1, 'port': '出口'}, 'to': {'node': 2, 'port': '入口'}, 'params': {'test': 7}},
                      {'from': {'node': 2, 'port': '出口'}, 'to': {'node': 3, 'port': '入口'}, 'params': {'test': 8}}],
            'groups': [{'id': 'GR01', 'name': '组', 'workflow': name, 'child_node_ids': [2, 3],
                        'color': '#8899aa', 'manual_rect': [0, 0, 1000, 300]}], 'settings': {}}
    scene.deserialize(data)
    scene.active_workflow_name = window.active_script = name
    window.scripts[name] = data
    view.set_empty_overlay_visible(False)
    view._request_full_refresh()
    wait()
    assert len(scene.edges) == 2 and len(scene.groups) == 1
    hub = undo.history(scene)
    scene.clearSelection()
    for edge in scene.edges:
        edge.setSelected(True)
    view._delete_selection()
    assert not scene.edges and hub.stack().count() == 1
    assert hub.undo() and sorted(e.params['test'] for e in scene.edges) == [7, 8]
    passed('batch_edge_delete_is_one_undo_and_restores_params')
    scene.clearSelection()
    scene.nodes[2].setSelected(True)
    scene.nodes[3].setSelected(True)
    old = {nid: QPointF(scene.nodes[nid].pos()) for nid in (2, 3)}
    view._nudge_selection(15, 20)
    scene.nodes[2].params['时长'] = 987
    assert hub.undo()
    assert all(scene.nodes[nid].pos() == pos for nid, pos in old.items())
    assert scene.nodes[2].params['时长'] == 987
    passed('multi_nudge_undo_preserves_later_parameter_changes')
    scene.clearSelection()
    scene.nodes[1].setSelected(True)
    before = QPointF(scene.nodes[1].pos())
    view._begin_node_drag(1, 0, 0)
    view._update_node_drag(1, 90, 70)
    view._end_node_drag(1)
    assert scene.nodes[1].pos() != before
    assert hub.undo() and scene.nodes[1].pos() == before
    passed('node_drag_records_once_at_release')
    scene.clearSelection()
    group = scene.groups['GR01']
    group.setSelected(True)
    positions = {nid: QPointF(node.pos()) for nid, node in scene.nodes.items()}
    view._begin_group_drag('GR01', 0, 0)
    view._update_group_drag('GR01', 60, 40)
    view._end_group_drag()
    assert any(node.pos() != positions[nid] for nid, node in scene.nodes.items())
    assert hub.undo() and all(node.pos() == positions[nid] for nid, node in scene.nodes.items())
    passed('group_drag_restores_all_member_positions')
    root = Path(card_image_root_dir(scene.nodes[3]))
    root.mkdir(parents=True, exist_ok=True)
    fixture = root / 'template.png'
    fixture.write_bytes(b'undo-image-fixture')
    scene.clearSelection()
    scene.nodes[3].params['调试断点'] = True
    scene.nodes[3].setSelected(True)
    scene.remove_selected()
    assert 3 not in scene.nodes and 'A003' in scene.pending_card_deletions
    window._do_save(name)
    saved = window.decode_workflow(Path(window._workflow_file_path(name)).read_bytes())
    assert all(n['id'] != 3 for n in saved['nodes'])
    assert not fixture.exists()
    assert hub.undo() and fixture.read_bytes() == b'undo-image-fixture'
    assert scene.nodes[3].params['调试断点'] and 3 in scene.groups['GR01'].child_node_ids
    assert len(scene.edges) == 2 and not scene.pending_card_deletions
    passed('delete_resource_cleanup_then_undo_restores_assets_ids_edges_group_breakpoint')
    from mainapp.zujian.draft_jslz import card_draft_dir_for
    recording = scene.add_node('录制', QPointF(1500, 500), name, card_id='REC1')
    sequence = scene.add_node('顺序', QPointF(1900, 500), name,
                              initial_params={'成员': ['录制'], '成员设置': [{}], '成员ID': ['MEM1']})
    member = SimpleNamespace(card_id='MEM1', workflow_name=name, _display_name='录制')
    files = [Path(card_draft_dir_for(owner)) / 'fixture.jslz' for owner in (recording, member)]
    for path in files:
        path.write_bytes(b'recording-backup-fixture')
    scene.clearSelection()
    recording.setSelected(True)
    sequence.setSelected(True)
    scene.remove_selected()
    window._do_save(name)
    assert all(not path.exists() for path in files)
    assert hub.undo() and all(path.read_bytes() == b'recording-backup-fixture' for path in files)
    assert recording.node_id in scene.nodes and sequence.params['成员ID'] == ['MEM1']
    passed('real_save_then_undo_restores_recording_and_sequence_member_assets')
    scene.clearSelection()
    scene.nodes[3].setSelected(True)
    scene.remove_selected()
    reserved = hub.reserved_ids()
    assert 'A003' in reserved
    original_choice = ui.secrets.choice
    candidates = iter('A003B003')
    ui.secrets.choice = lambda _: next(candidates)
    try:
        assert scene.generate_card_id() == 'B003'
    finally:
        ui.secrets.choice = original_choice
    snapshot = scene.serialize(workflow_name=name)
    window.scripts[name] = snapshot
    window.scripts['另一个'] = {'nodes': [], 'edges': [], 'groups': [], 'settings': {}}
    window._script_needs_save = lambda name: False
    window.edit_script('另一个')
    assert not undo.history(scene).stack().canUndo()
    window.edit_script(name)
    assert hub.undo() and scene.nodes[3].card_id == 'A003' and len(scene.edges) == 2
    assert fixture.read_bytes() == b'undo-image-fixture'
    passed('workflow_switch_keeps_independent_history_and_reserves_card_ids')
    scene.clearSelection()
    scene.nodes[1].setSelected(True)
    view._nudge_selection(5, 0)
    count = hub.stack().index()
    scene.engine_locked = True
    assert not hub.undo() and hub.stack().index() == count
    scene.engine_locked = False
    line = QLineEdit(window)
    line.setText('first')
    line.insert('second')
    QApplication.sendEvent(line, QKeyEvent(QEvent.KeyPress, Qt.Key_Z, Qt.ControlModifier))
    assert line.text() == 'first' and hub.stack().index() == count
    QApplication.sendEvent(view, QKeyEvent(QEvent.KeyPress, Qt.Key_Z, Qt.ControlModifier))
    assert hub.stack().index() == count - 1
    view._nudge_selection(5, 0)
    count = hub.stack().index()
    view.setFocus()
    view.rootObject().forceActiveFocus()
    QApplication.sendEvent(view.quickWindow(), QKeyEvent(QEvent.KeyPress, Qt.Key_Z, Qt.ControlModifier))
    assert hub.stack().index() == count - 1
    from mainapp.script_engine import hotkeys
    before_toggle, original_enabled = hub.stack().index(), hotkeys.hotkeys_enabled
    hotkeys.hotkeys_enabled = lambda: False
    try:
        QApplication.sendEvent(view, QKeyEvent(QEvent.KeyPress, Qt.Key_Z, Qt.ControlModifier))
        assert hub.stack().index() == before_toggle
    finally:
        hotkeys.hotkeys_enabled = original_enabled
    line.close()
    passed('ctrl_z_canvas_scope_text_undo_and_engine_lock')
    for _ in range(103):
        view._nudge_selection(1, 0)
    assert hub.stack().count() == 100
    scene.deserialize(scene.serialize())
    assert not hub.stack().canUndo()
    passed('bounded_history_and_reload_clears_stack')


def debug_checks(window, legacy, directory):
    from dataclasses import replace
    from mainapp.script_engine.compiler import compile_workflow
    from mainapp.script_engine.events import EventEmitter
    from mainapp.script_engine.services.base import RuntimeEnvironment
    from mainapp.script_engine.session import ScriptSession
    debug, bp = load('runtime_debug'), load('breakpoint_debug')
    ctl = debug.install_runtime_debug(window)
    tools = bp.install_editor(window)
    assert bp.install_editor(window) is tools
    tools.enable.setChecked(True)
    sessions = []

    class Services(legacy['FakeServices']):
        def recognize(self, *args, **kwargs):
            capture = debug._CAPTURE.get()
            if capture is not None:
                capture.store.capture_image(capture.ident, legacy['test_frame'](), '模拟实际识别图像')
            return super().recognize(*args, **kwargs)

    def run(specs, edges, name='断点测试', services=None, plan=None):
        services = services or Services()
        plan = plan or compile_workflow(legacy['workflow'](specs, edges, name), name, '')
        emitter = EventEmitter()
        emitter.subscribe(ctl.on_event)
        session = ScriptSession(plan, debug.make_executor(ctl, plan, services), RuntimeEnvironment(name, ''), emitter)
        sessions.append(session)
        session.start()
        return session, services, session._af_debug_gate

    def paused(gate, node=None):
        p, active, permit, frames = gate.snapshot()
        return p and not active and permit is None and any(node is None or f.node.node_id == str(node) for f in frames)

    def step(gate, node):
        until(lambda: paused(gate, node), f'断点 {node}')
        frame = next(f for f in gate.snapshot()[3] if f.node.node_id == str(node))
        assert gate.step(frame.ident)
        return frame

    try:
        for leaf_kind, leaf_params, leaf_port in [
            ('OCR', {}, '正则'), ('图片', {}, '正则'), ('颜色', {}, '正则'), ('变化', {}, '正则'),
            ('键盘', {}, '出口'), ('鼠标', {}, '出口'), ('录制', {}, '出口'), ('系统', {}, '出口'),
            ('延迟', {'时长': 10}, '出口'),
            ('延迟', {'延迟模式': '随机延迟', '抖动最小值': 1, '抖动最大值': 2}, '出口'),
            ('延迟', {'延迟模式': '指定时间', '目标时间': '00:00:00'}, '出口')]:
            leaf_session, leaf_services, leaf_gate = run(
                [(1, leaf_kind, {**leaf_params, '调试断点': True}),
                 (2, '键盘', {'按键': 'next', '调试断点': True})],
                [(0, '启动', 1, '入口'), (1, leaf_port, 2, '入口')])
            step(leaf_gate, 1)
            until(lambda: paused(leaf_gate, 2), '下一张卡 ' + leaf_kind)
            assert ('键盘', 'next') not in leaf_services.calls
            step(leaf_gate, 2)
            until(lambda: leaf_session.done, '卡片矩阵完成')
            assert leaf_session.state == 'COMPLETED', leaf_kind
            passed('pause_matrix_' + leaf_kind + '_' + str(leaf_params.get('延迟模式', 'default')))

        chain_specs = [(1, 'OCR', {'参数传出': True, '传输结果文本': True, '调试断点': True}),
                       (2, '中转', {'传入参数类型': '文本', '数据处理方式': '时间转换',
                                    '时间规则': '倒计时', '调试断点': True}),
                       (3, '延迟', {'延迟模式': '参数延迟', '使用传入参数': True, '备用时长': 0, '调试断点': True}),
                       (4, '键盘', {'按键': 'chain_next', '调试断点': True})]
        chain_edges = [(0, '启动', 1, '入口'), (1, '正则', 3, '入口'),
                       (1, '参数', 2, '参数'), (2, '参数', 3, '参数'), (3, '出口', 4, '入口')]
        chain_session, chain_services, chain_gate = run(chain_specs, chain_edges)
        step(chain_gate, 1)
        until(lambda: paused(chain_gate, 3), '参数延迟执行前')
        delay_frame = next(f for f in chain_gate.snapshot()[3] if f.node.node_id == '3')
        delay_row = next(r for r in ctl.store.snapshot()[1] if r['id'] == delay_frame.record)
        assert json.loads(delay_row['details'])['上游截图执行编号']
        step(chain_gate, 3)
        step(chain_gate, 2)
        step(chain_gate, 3)
        until(lambda: paused(chain_gate, 4), '参数链末尾暂停')
        assert chain_services.calls == [('recognize', '1')], chain_services.calls
        chain_gate.resume()
        until(lambda: chain_session.done, '参数链完成')
        assert chain_session.state == 'COMPLETED'
        passed('ocr_relay_parameter_delay_next_action_all_pause_with_upstream_screenshot')

        specs = [(1, 'OCR', {'调试断点': True}), (2, '键盘', {'按键': 'yes'}), (3, '键盘', {'按键': 'no'})]
        edges = [(0, '启动', 1, '入口'), (1, '正则', 2, '入口'), (1, '负则', 3, '入口')]
        session, services, gate = run(specs, edges)
        until(lambda: paused(gate, 1), '初始断点')
        assert not services.calls and session.state == 'RUNNING'
        independent, other, _ = run([(1, '键盘', {'按键': 'other'})], [(0, '启动', 1, '入口')], '独立工作流')
        until(lambda: independent.done, '其他工作流')
        assert other.calls == [('键盘', 'other')]
        step(gate, 1)
        until(lambda: paused(gate, 2), '识别后停在动作前')
        assert services.calls == [('recognize', '1')]
        rows = ctl.store.snapshot()[1]
        ocr = next(r for r in rows if r['session'] == session.session_id and r['node'] == '1' and r['phase'] == '流程')
        assert ocr.get('screenshot') and '下一条分支' in ocr['details'] and 'target_node' in ocr['details']
        assert not any(c[0] == '键盘' for c in services.calls)
        tools.refresh()
        assert tools.step_button.isEnabled()
        assert ctl.dock.isVisible()
        gate.resume()
        until(lambda: session.done, '继续运行')
        assert services.calls[-1] == ('键盘', 'yes') and session.state == 'COMPLETED'
        passed('break_before_side_effect_step_one_screenshot_actual_branch_other_workflow')

        class Slow(Services):
            def execute_action(self, *args, **kwargs):
                result = super().execute_action(*args, **kwargs)
                time.sleep(.12)
                return result
        session, services, gate = run([(1, '键盘', {'按键': 'slow'}), (2, '键盘', {'按键': 'one', '调试断点': True}),
                                       (3, '键盘', {'按键': 'two'})],
                                      [(0, '启动', 1, '入口'), (0, '启动', 2, '入口'), (0, '启动', 3, '入口')], services=Slow())
        until(lambda: paused(gate, 2), '并行分支全部停住')
        before = list(services.calls)
        step(gate, 2)
        until(lambda: ('键盘', 'one') in services.calls, '并行单步执行')
        until(lambda: not gate.snapshot()[1], '单步完成')
        assert len(services.calls) == len(before) + 1, services.calls
        session.stop()
        until(lambda: session.done, '停止并行暂停')
        passed('parallel_drains_then_single_instance_permission_and_stop')

        specs = [(1, 'OCR', {'调试断点': True}), (2, '键盘', {'按键': 'retry'})]
        edges = [(0, '启动', 1, '入口'), (1, '负则', 2, '入口'), (2, '出口', 1, '入口')]
        session, services, gate = run(specs, edges, services=Services([False, True]))
        step(gate, 1)
        step(gate, 2)
        until(lambda: paused(gate, 1), '循环再次命中')
        assert services.calls == [('recognize', '1'), ('键盘', 'retry')]
        gate.resume()
        until(lambda: session.done, '循环完成')
        assert len(services.calls) == 3
        passed('loop_breakpoint_rehits_without_reexecuting_on_resume')

        session, services, gate = run([(1, 'OCR', {'调试断点': True}), (2, '鼠标', {})],
                                      [(0, '启动', 2, '入口'), (1, '条件', 2, '条件')])
        until(lambda: paused(gate, 1), '按需条件断点')
        assert not services.calls
        step(gate, 1)
        until(lambda: paused(gate, 2), '条件完成父卡等待')
        assert services.calls == [('recognize', '1')]
        step(gate, 2)
        until(lambda: session.done, '动作单步完成')
        assert services.calls == [('recognize', '1'), ('鼠标', '')]
        passed('lazy_condition_breakpoint_no_preview_recognition_or_duplicate_evaluation')

        specs = [(1, 'OCR', {'参数传出': True, '传输结果文本': True}),
                 (2, '中转', {'传入参数类型': '文本', '数据处理方式': '文本前缀', '文本前缀': 'prefix', '调试断点': True}),
                 (3, '键盘', {'使用传入参数': True})]
        edges = [(0, '启动', 1, '入口'), (1, '正则', 3, '入口'), (1, '参数', 2, '参数'), (2, '参数', 3, '参数')]
        session, services, gate = run(specs, edges)
        until(lambda: paused(gate, 2), '中转断点')
        assert services.calls == [('recognize', '1')]
        frame = step(gate, 2)
        until(lambda: paused(gate, 3), '中转完成父卡等待')
        row = next(r for r in ctl.store.snapshot()[1] if r['id'] == frame.record)
        assert 'prefix' in row['details'] and '中转输出' in row['details']
        gate.resume()
        until(lambda: session.done, '中转继续完成')
        assert len(services.calls) == 2 and session.state == 'COMPLETED'
        passed('relay_breakpoint_inspects_input_output_before_consumer_action')

        for kind, params in [('顺序', {'成员': ['键盘', '鼠标'], '成员设置': [{'按键': 'A'}, {}]}),
                             ('组合', {'成员': ['OCR', '图片'], '成员设置': [{}, {}]})]:
            session, services, gate = run([(1, kind, {**params, '调试断点': True}), (2, '键盘', {'按键': 'next'})],
                                          [(0, '启动', 1, '入口'), (1, '正则' if kind == '组合' else '出口', 2, '入口')])
            step(gate, 1)
            until(lambda: paused(gate, 2), kind + '作为整张卡完成')
            assert services.calls and not any(call == ('键盘', 'next') for call in services.calls)
            gate.resume()
            until(lambda: session.done, kind + '继续')
            assert session.state == 'COMPLETED'
        passed('sequence_composite_atomic_steps_keep_member_records')

        composite_specs = [(1, 'OCR', {'参数传出': True, '传输结果文本': True}),
                           (2, '中转', {'传入参数类型': '文本', '数据处理方式': '文本前缀',
                                        '文本前缀': 'once:', '调试断点': True}),
                           (3, '组合', {'成员': ['OCR', '图片'], '成员设置': [{'使用传入参数': True}, {}]}),
                           (4, '键盘', {'按键': 'after_composite'})]
        composite_edges = [(0, '启动', 1, '入口'), (1, '正则', 3, '入口'),
                           (1, '参数', 2, '参数'), (2, '参数', 3, '#1 参数'), (3, '正则', 4, '入口')]
        session, services, gate = run(composite_specs, composite_edges)
        until(lambda: paused(gate, 2), '组合成员参数中转断点')
        step(gate, 2)
        until(lambda: paused(gate, 3), '组合参数完成继续父卡')
        gate.resume()
        until(lambda: session.done, '组合参数流程完成')
        relay_rows = [r for r in ctl.store.snapshot()[1]
                      if r['session'] == session.session_id and r['phase'] == '参数中转']
        assert session.state == 'COMPLETED' and len(relay_rows) == 1, relay_rows
        passed('composite_worker_parameters_resolve_once_on_parent_breakpoint_context')

        class LoopServices(Services):
            def recognize(self, kind, params, env, token, packet=None, *, node_id=''):
                outcome = super().recognize(kind, params, env, token, packet, node_id=node_id)
                return replace(outcome, matched=node_id == '2')
        loop_data = legacy['workflow']([(1, 'OCR', {}), (2, 'OCR', {'调试断点': True})],
            [(0, '启动', 1, '入口'), (1, '负则', 1, '循环')])
        loop_data['edges'][1]['params'] = {'循环设置': {'方式': '次数', '值': 100, '强制': False,
                                                       '终止': {'启用': True, '节点': '2'}}}
        loop_plan = compile_workflow(loop_data, '后台终止条件', '')
        session, services, gate = run([], [], '后台终止条件', LoopServices(), loop_plan)
        until(lambda: paused(gate, 2), '后台终止条件断点')
        assert ('recognize', '2') not in services.calls
        step(gate, 2)
        until(lambda: ('recognize', '2') in services.calls, '后台条件单步执行')
        gate.resume()
        until(lambda: session.done, '后台条件命中结束循环')
        assert services.calls.count(('recognize', '2')) == 1
        passed('background_loop_condition_uses_same_session_gate_and_executes_once')

        fixed_specs = [(nid, kind, dict(params)) for nid, kind, params in chain_specs]
        fixed_specs[0][2]['调试断点'] = False
        fixed_specs[2][2].update({'延迟模式': '固定延迟', '使用传入参数': False, '时长': 0})
        session, services, gate = run(fixed_specs, chain_edges)
        until(lambda: paused(gate, 3), '固定延迟暂停')
        frame = next(f for f in gate.snapshot()[3] if f.node.node_id == '3')
        row = next(r for r in ctl.store.snapshot()[1] if r['id'] == frame.record)
        assert '本次未求值' in row['details']
        step(gate, 3)
        until(lambda: paused(gate, 4), '固定延迟后续暂停')
        assert not any(r['phase'] == '参数中转' and r['session'] == session.session_id for r in ctl.store.snapshot()[1])
        gate.resume()
        until(lambda: session.done, '固定延迟完成')
        passed('fixed_delay_explains_unconsumed_data_without_evaluating_relay')

        terminal_specs = [(1, 'OCR', {'参数传出': True, '传输结果文本': True}),
                          (2, '中转', {'传入参数类型': '文本', '数据处理方式': '文本前缀'}),
                          (3, '延迟', {'时长': 0})]
        terminal_edges = [(0, '启动', 1, '入口'), (1, '参数', 2, '参数'), (2, '参数', 3, '参数')]
        session, services, gate = run(terminal_specs, terminal_edges)
        until(lambda: session.done, '没有后续流程线')
        assert services.calls == [('recognize', '1')]
        row = next(r for r in ctl.store.snapshot()[1] if r['session'] == session.session_id and r['node'] == '1')
        assert '未连接后续流程' in json.loads(row['details'])['流程去向']
        assert '未连接后续流程' in tools.last_message, tools.last_message
        ctl._debug_factory(session.plan, session.env, services)
        assert any(r['status'] == '警告' and '流程不可达' in r['summary'] for r in ctl.store.snapshot()[1])
        bad = legacy['workflow']([(1, 'OCR', {'使用传入参数': True})], [(0, '启动', 1, '入口')])
        try:
            compile_workflow(bad, '缺少参数', '')
        except Exception as exc:
            for issue in exc.issues:
                ctl.record_compile_issue(issue, None, '缺少参数')
        else:
            raise AssertionError('缺少参数连线应被拒绝')
        assert any(r['status'] == '错误' and '参数连线' in r['summary'] and '卡片 1' in r['summary']
                   for r in ctl.store.snapshot()[1])
        passed('terminal_branch_reason_and_chinese_compile_error_warning_status')

        session, services, gate = run([(1, '延迟', {'时长': 0, '调试断点': True})], [(0, '启动', 1, '入口')])
        until(lambda: paused(gate, 1), '暂停计时')
        before = gate.excluded_time()
        wait(160)
        assert gate.excluded_time() - before >= .12
        marker = bp._GATE.set(gate)
        try:
            clock = bp.DebugTime()
            start = clock.monotonic()
            wait(120)
            assert clock.monotonic() - start < .05
        finally:
            bp._GATE.reset(marker)
        tools.enable.setChecked(False)
        until(lambda: session.done, '禁用断点唤醒')
        passed('debug_clock_excludes_pause_disable_resumes_and_state_preserved')
        tools.enable.setChecked(True)
        session, _, gate = run([(1, '键盘', {'调试断点': True})], [(0, '启动', 1, '入口')])
        until(lambda: paused(gate, 1), '停止前断点')
        session.stop()
        until(lambda: session.done, '暂停时停止唤醒')
        assert session.state == 'STOPPED'
        passed('stop_wakes_paused_workers_without_watchdog_delay')

        node = next(iter(window.scene.nodes.values()))
        tools.toggle(node)
        assert node.params['调试断点']
        data = window.scene.serialize()
        window.scene.deserialize(window.decode_workflow(window.encode_workflow(data)))
        restored = window.scene.nodes[node.node_id]
        assert restored.params['调试断点']
        window.view._request_full_refresh()
        wait(120)
        assert '[断点]' in window.view._node_model._role_value(restored, 'title')
        passed('breakpoint_flag_encode_decode_and_qml_mark')
        return tools
    finally:
        for session in sessions:
            if not session.done:
                session.stop()
        for session in sessions:
            until(lambda: session.done, '测试收尾')


def integration():
    from PySide6.QtCore import QTimer, QStandardPaths, Qt
    from PySide6.QtWidgets import QApplication, QDialog
    directory = Path(tempfile.mkdtemp(prefix='editor_extensions_', dir=ROOT / '.xm_analysis'))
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
    for name in ('time_parameters', 'number_parameters', 'workflow_clipboard', 'connection_interaction', 'canvas_undo'):
        load(name).install_editor()
    numeric_checks(directory)
    ui.MainWindow.default_workflow_dir = lambda self: str(directory / 'documents/AF自动化工作流')
    window = ui.MainWindow()
    window._collect_unsaved_scripts = lambda: []
    window.show()
    QApplication.instance()._af_feature_test_window = window
    port_checks(window, directory)
    undo_checks(window, directory)
    legacy_tree = ast.parse((PATCHES / 'test_runtime_debug.py').read_text(encoding='utf-8'))
    end = next(n.lineno for n in legacy_tree.body if isinstance(n, ast.ClassDef) and n.name == 'DebugTestRunner')
    legacy = {'__name__': 'af_legacy_debug_helpers'}
    exec(compile(ast.Module(body=[n for n in legacy_tree.body if n.lineno < end], type_ignores=[]), '<legacy-debug>', 'exec'), legacy)
    tools = debug_checks(window, legacy, directory)
    tools.enable.setChecked(False)
    legacy['run_checks'](window)
    passed('legacy_runtime_debug_regression')
    legacy['run_screenshot_checks'](window)
    passed('legacy_screenshot_ownership_cache_filter_export_regression')
    tools.enable.setChecked(True)
    ctl = window._af_runtime_debug
    ctl.clear()
    sample = SimpleNamespace(node_id='sample', card_id='DEMO', node_type='OCR', display_name='详情布局验证')
    ident = ctl.store.begin('界面验证', 'layout', sample, params={'识别文本': '数字结果'})
    ctl.store.update(ident, {'传入参数': {'数值': 12, '文字': '12'},
                           '下一条分支': [{'输出口': '正则', '目标卡片': 'NEXT', '目标类型': '延迟'}],
                           '长详情': '这是用于检查换行和滚动的隔离测试数据。' * 160})
    ctl.store.capture_image(ident, legacy['test_frame']('布局测试截图'))
    ctl.store.finish(ident, {'matched': True, 'text': '12'})
    ctl.refresh()
    ctl.table.selectRow(0)
    for dark in (True, False):
        window.act_dark.setChecked(dark)
        window.apply_theme(dark)
        window._af_runtime_debug.apply_theme()
        window.resize(1090, 680)
        window._af_runtime_debug.dock.show()
        wait(160)
        ctl = window._af_runtime_debug
        assert ctl.split.orientation() == Qt.Horizontal
        assert ctl.detail.width() >= 280 and ctl.detail.height() >= 160
        assert abs(ctl.detail.height() - ctl.table.height()) <= 2
        assert '长详情' in ctl.detail.toPlainText() and ctl.detail.verticalScrollBar().maximum() > 0
        assert not window.view.errors(), [e.toString() for e in window.view.errors()]
        window.grab().save(str(directory / ('extensions_dark.png' if dark else 'extensions_light.png')))
    passed('qml_dark_light_debug_controls_visuals')
    return directory


if globals().get('EDITOR_STARTUP_EMBEDDED'):
    from PySide6.QtCore import QObject, QMetaObject, QStandardPaths, Qt, Slot
    from PySide6.QtWidgets import QApplication
    directory = Path(tempfile.mkdtemp(prefix='editor_startup_', dir=ROOT / '.xm_analysis'))
    from mainapp.zujian import app_settings
    from mainapp.script_engine.hotkeys import GlobalInputMonitor
    from mainapp.worker.shibiecesi import driver_init
    GlobalInputMonitor.start = lambda self: None
    driver_init.initialize_all_drivers = lambda: None
    app_settings.settings_path = lambda: str(directory / 'settings.ini')
    location = QStandardPaths.writableLocation
    QStandardPaths.writableLocation = lambda kind: str(directory / 'documents') if kind == QStandardPaths.DocumentsLocation else location(kind)
    from mainapp import ui
    ui.MainWindow.default_workflow_dir = lambda self: str(directory / 'documents/AF自动化工作流')
    status = directory / 'startup_status.txt'
    exec(compile((PATCHES / 'offline_start.py').read_text(encoding='utf-8'), '<offline-startup>', 'exec'),
         {'STATUS_PATH': str(status)})

    class StartupVerifier(QObject):
        @Slot()
        def verify(self):
            try:
                assert status.read_text(encoding='utf-8') == 'ready'
                window = QApplication.instance()._af_offline_window
                trace = window._af_runtime_debug
                assert trace.split.orientation() == Qt.Horizontal
                assert trace._af_breakpoints.enable.text() == '启用断点'
                assert window.view._af_connections is not None
                assert ui.GraphScene._af_canvas_undo
                from mainapp.zujian import data_relay
                assert '数值' in data_relay.DataRelaySettingsDialog.INPUT_TYPES
                assert not window.view.errors(), [error.toString() for error in window.view.errors()]
                result = {'ok': True, 'checks': ['exact_offline_startup_payload', 'undo_numeric_breakpoints_connections_loaded',
                                                 'horizontal_debug_panel_and_clean_qml'], 'artifacts': str(directory)}
            except BaseException:
                result = {'ok': False, 'error': traceback.format_exc(), 'artifacts': str(directory)}
            (ROOT / '.xm_analysis/editor_extensions_startup_tests.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    app = QApplication.instance()
    app._af_startup_verifier = StartupVerifier()
    app._af_startup_verifier.moveToThread(app.thread())
    QMetaObject.invokeMethod(app._af_startup_verifier, 'verify', Qt.QueuedConnection)
elif globals().get('EDITOR_EXTENSIONS_EMBEDDED'):
    from PySide6.QtCore import QObject, QMetaObject, Qt, Slot
    from PySide6.QtWidgets import QApplication

    class Runner(QObject):
        @Slot()
        def run(self):
            try:
                arithmetic_checks()
                directory = integration()
                result = {'ok': True, 'checks': CHECKS, 'artifacts': str(directory)}
            except BaseException:
                result = {'ok': False, 'checks': CHECKS, 'error': traceback.format_exc()}
            OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    app = QApplication.instance()
    app._af_editor_extensions_test = Runner()
    app._af_editor_extensions_test.moveToThread(app.thread())
    QMetaObject.invokeMethod(app._af_editor_extensions_test, 'run', Qt.QueuedConnection)
elif __name__ == '__main__':
    arithmetic_checks()
    print(json.dumps({'ok': True, 'checks': CHECKS}))
