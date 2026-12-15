"""Parser checks run standalone; integration checks run in a disposable editor."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace
from datetime import datetime, timedelta
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / 'XM工作流编辑器/启动器/time_parameters.py'


def load_module():
    spec = importlib.util.spec_from_file_location('af_time_parameters', MODULE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parser_checks(module):
    cases = {'4:27': 267000, '1:02:03': 3723000, '2分钟30秒': 150000,
             '2m30s': 150000, '90': 90000, '1.5秒': 1500, '：4:27': 267000,
             '-4:27': 267000, '剩余【０４：２７】': 267000, 'O4:2I': 261000,
             '04;27': 267000, '1天2小时3分4秒': 93784000, '25:00:00': 90000000,
             '90:00': 5400000, '0': 0, '1.125': 1125, '500ms': 500,
             '剩余 04:27，下次 15:30': 267000, '99:99 02:03': 123000,
             '2 hours 30 minutes': 9000000, '00:00.125': 125, '.5秒': 500}
    for raw, expected in cases.items():
        result = module.parse_time_text(raw)
        assert not result['error'] and result['duration_ms'] == expected, (raw, result)
    clocks = {'14:30': '14:30:00', '14:30:25': '14:30:25', '14时30分': '14:30:00',
              '：4:27': '04:27:00', '25:99:00 然后 15:30': '15:30:00', '0:00': '00:00:00'}
    for raw, expected in clocks.items():
        result = module.parse_time_text(raw, '正常时间')
        assert result.get('clock_time') == expected, (raw, result)
    invalid_count = 0
    for rule, values in [('倒计时', ['', '文字', '1:99:30', '1:2:3:4', '99:60', 'I:OO', '编号90',
                                  '4.5:27', '1.2.3:40', '12::34:56', '1.5.2秒']),
                         ('正常时间', ['1430', '24:00', '14:60', '25时30分', '1:2:3:4'])]:
        for raw in values:
            assert module.parse_time_text(raw, rule)['error'], (raw, rule)
            invalid_count += 1
    return len(cases) + len(clocks) + invalid_count


@contextmanager
def patched(owner, name, value):
    previous = getattr(owner, name)
    setattr(owner, name, value)
    try:
        yield
    finally:
        setattr(owner, name, previous)


def runtime_checks(module, directory):
    from PySide6.QtCore import QTime
    from PySide6.QtWidgets import QApplication
    from mainapp import ui
    from mainapp.zujian import data_relay, delay_interval, lang_table
    from mainapp.script_engine import compiler, parameters, models
    from mainapp.script_engine.values import ParameterPacket, TextValue
    from mainapp.script_engine.cancellation import CancellationToken, CancelledError
    from mainapp.script_engine.executors.default import DefaultNodeExecutor
    from mainapp.script_engine.services import recognition
    from mainapp.script_engine.services.base import RuntimeEnvironment, RecognitionOutcome, ActionOutcome
    from mainapp.script_engine.events import EventEmitter
    from mainapp.script_engine.session import ScriptSession

    module.install_editor()
    module.install_editor()
    checks = ['install_idempotent']
    assert ui.NODE_SPECS['延迟'].inputs == ['入口', '参数']
    assert models.NODE_SPECS['延迟'].inputs == ('入口', '参数')
    assert recognition._x3a21('提取文字', '等于', '4:27', {})['matched']
    checks.append('ports_and_ocr_alias')

    class Node:
        card_id = 'TIME'
        def __init__(self, params):
            self.params = dict(params)
        def update(self):
            pass

    relay_node = Node({'传入参数类型': '文本', '数据处理方式': '时间转换', '时间规则': '正常时间'})
    relay_dialog = data_relay.DataRelaySettingsDialog(node_item=relay_node)
    assert relay_dialog.process_type_combo.currentText() == lang_table.v('时间转换')
    assert relay_dialog.time_rule_combo.currentText() == lang_table.v('正常时间')
    relay_dialog.time_rule_combo.setCurrentText(lang_table.v('倒计时'))
    assert relay_node.params['时间规则'] == '倒计时'
    delay_node = Node({'延迟模式': '固定延迟', '时长': 35})
    delay_dialog = delay_interval.DelayIntervalSettingsDialog(node_item=delay_node)
    delay_dialog.mode_combo.setCurrentText(lang_table.v('参数延迟'))
    assert delay_dialog.duration_le.text() == '35'
    delay_dialog.duration_le.setText('12')
    delay_dialog.apply_to_node()
    assert delay_node.params['使用传入参数'] and delay_node.params['备用时长'] == 12
    reloaded = delay_interval.DelayIntervalSettingsDialog(node_item=delay_node)
    assert reloaded.duration_le.text() == '12'
    delay_dialog.mode_combo.setCurrentText(lang_table.v('指定时间'))
    delay_dialog.target_edit.setTime(QTime(14, 30, 25))
    delay_dialog.apply_to_node()
    assert delay_node.params['目标时间'] == '14:30:25' and not delay_node.params['使用传入参数']
    delay_dialog.mode_combo.setCurrentText(lang_table.v('固定延迟'))
    delay_dialog.apply_to_node()
    assert delay_node.params['延迟模式'] == '固定延迟' and not delay_node.params['使用传入参数']
    fresh = delay_interval.DelayIntervalSettingsDialog(node_item=Node({}))
    fresh.mode_combo.setCurrentText(lang_table.v('参数延迟'))
    assert fresh.duration_le.text() == '1000'
    fresh.duration_le.setText('0')
    fresh.apply_to_node()
    assert fresh._node_item.params['备用时长'] == 0
    checks.append('dialogs_rule_modes_fallback_and_reload')
    for name, dialog in [('relay', relay_dialog), ('delay', delay_dialog), ('reloaded', reloaded)]:
        dialog.show()
        QApplication.processEvents()
        assert dialog.grab().save(str(directory / (name + '.png')))
        dialog.hide()
    for dialog in (relay_dialog, delay_dialog, reloaded, fresh):
        dialog.deleteLater()

    original = ParameterPacket(fields={'text': TextValue('：4:27'), 'extra': 7}, metadata={'keep': True})
    converted = parameters.apply_relay(original, relay_node.params)
    assert converted.fields == original.fields and converted.metadata['keep']
    assert converted.metadata['time_conversion']['duration_ms'] == 267000
    assert 'time_conversion' not in original.metadata
    invalid = parameters.apply_relay(ParameterPacket.empty(), relay_node.params)
    assert invalid.metadata['time_conversion']['error']
    checks.append('immutable_packet_preservation_and_invalid_result')

    def snapshot(sequence=False, raw='0.02秒', rule='倒计时'):
        delay_params = {'延迟模式': '参数延迟', '使用传入参数': True, '备用时长': 8}
        nodes = [{'id': '0', 'type': '启停', 'params': {'启停控制': '直接启动'}},
                 {'id': '1', 'type': 'OCR', 'params': {'参数传出': True, '传输结果文本': True, '操作模式': '提取文字'}},
                 {'id': '2', 'type': '中转', 'params': {'传入参数类型': '文本', '数据处理方式': '时间转换', '时间规则': rule}},
                 {'id': '3', 'type': '顺序' if sequence else '延迟', 'params':
                  {'成员': ['延迟'], '成员设置': [delay_params]} if sequence else delay_params},
                 {'id': '4', 'type': '键盘', 'params': {'按键': 'TEST_ONLY'}}]
        links = [('0', '启动', '1', '入口'), ('1', '正则', '3', '入口'), ('1', '参数', '2', '参数'),
                 ('2', '参数', '3', '#1 参数' if sequence else '参数'), ('3', '出口', '4', '入口')]
        return {'nodes': nodes, 'edges': [{'from': {'node': a, 'port': b}, 'to': {'node': c, 'port': d}}
                                       for a, b, c, d in links], 'groups': [], 'settings': {}}

    class Services:
        def __init__(self, raw):
            self.raw, self.calls = raw, []
        def recognize(self, kind, params, env, token, packet=None, *, node_id=''):
            return RecognitionOutcome(True, ParameterPacket(fields={'text': TextValue(self.raw)}), {'text': self.raw})
        def execute_action(self, *args, **kwargs):
            self.calls.append('next_card')
            return ActionOutcome(None)
        def release_session_inputs(self, *_):
            pass

    for sequence, raw, rule, fallback in [(False, '0.02秒', '倒计时', False), (False, '', '倒计时', True),
                                           (False, '乱码', '倒计时', True), (True, '0.01秒', '倒计时', False),
                                           (False, '00:00', '正常时间', False)]:
        plan = compiler.compile_workflow(snapshot(sequence), 'time_test', '')
        services = Services(raw)
        emitter, events = EventEmitter(), []
        emitter.subscribe(events.append)
        session = ScriptSession(plan, DefaultNodeExecutor(services), RuntimeEnvironment('time_test', ''), emitter)
        session.start()
        assert session.wait(3), 'session timeout'
        assert session.state == 'COMPLETED' and services.calls == ['next_card'], (session.state, events)
        details = [dict(event.details) for event in events if event.node_id == '3' and 'milliseconds' in event.details]
        if not sequence:
            assert details and details[-1]['used_fallback'] == fallback, details
    checks.append('ocr_relay_delay_flow_fallback_clock_and_sequence')
    graph = snapshot()
    graph['edges'] = graph['edges'][:-2] + graph['edges'][-1:]
    try:
        compiler.compile_workflow(graph, 'time_test', '')
        raise AssertionError('missing parameter edge accepted')
    except compiler.GraphCompileError:
        pass
    checks.append('missing_parameter_edge_rejected')

    # Exercise waits without sleeping or changing the real system clock.
    class FakeClock:
        def __init__(self, now, jumps=(), cancel_after=None):
            self.wall, self.mono, self.jumps = now, 0., list(jumps)
            self.cancel_after = cancel_after
        def monotonic(self):
            return self.mono
        def sleep(self, amount):
            self.mono += amount
            self.wall += timedelta(seconds=amount + (self.jumps.pop(0) if self.jumps else 0))
            if self.cancel_after is not None and self.mono >= self.cancel_after:
                raise CancelledError('test stop')
        def now(self):
            return self.wall

    executor = DefaultNodeExecutor(Services(''))
    def fake_wait(now, target='12:00:01', jumps=(), cancel_after=None, conversion=None):
        clock = FakeClock(now, jumps, cancel_after)
        params = {'延迟模式': '指定时间', '目标时间': target}
        if conversion is not None:
            params = {'延迟模式': '参数延迟', '使用传入参数': True, '备用时长': 5}
        request = SimpleNamespace(node=SimpleNamespace(params=params), token=CancellationToken.root(),
                                  resolve_input=lambda *a, **kw: ParameterPacket(metadata={'time_conversion': conversion}))
        with patched(module, 'time', clock), patched(module, 'datetime', SimpleNamespace(now=clock.now, combine=datetime.combine)):
            outcome = module.execute_time_delay(executor, request)
        return clock.mono, outcome
    for target in ('11:59:59', '12:00:00'):
        elapsed, _ = fake_wait(datetime(2026, 10, 23, 12), target)
        assert elapsed == 0
    elapsed, _ = fake_wait(datetime(2026, 10, 23, 12))
    assert .99 <= elapsed <= 1.03
    elapsed, _ = fake_wait(datetime(2026, 10, 23, 23, 59, 58), '23:59:59', jumps=(5,))
    assert elapsed < .03
    elapsed, _ = fake_wait(datetime(2026, 10, 23, 12), jumps=(-1,))
    assert 1.99 <= elapsed <= 2.03
    elapsed, _ = fake_wait(datetime(2026, 10, 23, 12), jumps=(100,), conversion=module.parse_time_text('1秒'))
    assert .99 <= elapsed <= 1.03
    try:
        fake_wait(datetime(2026, 10, 23, 12), cancel_after=.1)
        raise AssertionError('cancel swallowed')
    except CancelledError:
        pass
    checks.append('controlled_clock_past_equal_future_midnight_adjustment_and_cancel')

    graph = snapshot(True)
    encoded = json.dumps(graph, ensure_ascii=False)
    assert compiler.compile_workflow(json.loads(encoded), 'time_test', '').node('3').inputs[-1] == '循环'
    checks.append('serialized_sequence_parameter_roundtrip')
    for sequence in (False, True):
        data = snapshot(sequence)
        for index, node in enumerate(data['nodes']):
            node.update(id=int(node['id']), x=index * 180, y=0, workflow='time_test')
        for edge in data['edges']:
            edge['from']['node'] = int(edge['from']['node'])
            edge['to']['node'] = int(edge['to']['node'])
        scene = ui.GraphScene()
        scene.deserialize(data)
        serialized = scene.serialize()
        assert len(serialized['edges']) == 5, serialized
        reloaded_scene = ui.GraphScene()
        reloaded_scene.deserialize(json.loads(json.dumps(serialized)))
        assert len(reloaded_scene.serialize()['edges']) == 5
        assert compiler.compile_workflow(reloaded_scene.serialize(), 'time_test', '')
        scene.clear_graph()
        reloaded_scene.clear_graph()
    checks.append('real_canvas_parameter_edges_save_reload')
    for code in ('en', 'zh_TW', 'ko', 'zh_CN'):
        lang_table.set_lang(code)
        local_node = Node({'延迟模式': '参数延迟', '使用传入参数': True, '备用时长': 0})
        local_dialog = delay_interval.DelayIntervalSettingsDialog(node_item=local_node)
        local_dialog.apply_to_node()
        assert local_node.params['延迟模式'] == '参数延迟' and local_node.params['备用时长'] == 0
        local_dialog.deleteLater()
    checks.append('localized_modes_roundtrip')

    spec = importlib.util.spec_from_file_location('af_runtime_debug', MODULE.with_name('runtime_debug.py'))
    debug = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = debug
    spec.loader.exec_module(debug)
    debug.install_session_observers()
    plan = compiler.compile_workflow(snapshot(), 'time_test', '')
    controller = SimpleNamespace(store=debug.TraceStore(), manager=SimpleNamespace(_scripts={}))
    emitter = EventEmitter()
    emitter.subscribe(lambda event: debug.DebugController.on_event(controller, event))
    session = ScriptSession(plan, debug.make_executor(controller, plan, Services('乱码')),
                            RuntimeEnvironment('time_test', ''), emitter)
    session.start()
    assert session.wait(3) and session.state == 'COMPLETED'
    rows = controller.store.snapshot()[1]
    relay_row = next(row for row in rows if row['phase'] == '参数中转')
    delay_row = next(row for row in rows if row['node'] == '3')
    assert '乱码' in relay_row['details'] and 'time_conversion' in relay_row['details']
    assert 'used_fallback' in delay_row['details'] and '备用延迟' in delay_row['summary']
    checks.append('live_debug_raw_conversion_fallback_and_wait')

    from mainapp.zujian import package_builder
    stage = directory / 'stage'
    stage.mkdir()
    (stage / 'player_main.py').write_text('from __future__ import annotations\n\ndef main():\n    return 0\n', encoding='utf-8')
    onefile = package_builder._x5b66('python.exe', str(stage), str(stage / 'build'), 'time', 'onefile', False)
    module.stage_player(stage)
    staged_source = (stage / 'player_main.py').read_text(encoding='utf-8')
    compile(staged_source, str(stage / 'player_main.py'), 'exec')
    assert staged_source.count('# AF time parameters bootstrap') == 1
    assert (stage / 'mainapp/script_engine/time_parameters.py').read_bytes() == MODULE.read_bytes()
    assert '--onefile' in onefile and '--include-package=mainapp.script_engine' in onefile
    checks.append('standalone_staging_shared_module_and_onefile_arguments')
    for params in ({'延迟模式': '固定延迟', '时长': 1},
                   {'延迟模式': '随机延迟', '抖动最小值': 1, '抖动最大值': 1}):
        data = {'nodes': [{'id': '0', 'type': '启停', 'params': {'启停控制': '直接启动'}},
                          {'id': '1', 'type': '延迟', 'params': params}],
                'edges': [{'from': {'node': '0', 'port': '启动'}, 'to': {'node': '1', 'port': '入口'}}]}
        plan = compiler.compile_workflow(data, 'legacy_delay', '')
        session = ScriptSession(plan, DefaultNodeExecutor(Services('')), RuntimeEnvironment('legacy_delay', ''))
        session.start()
        assert session.wait(3) and session.state == 'COMPLETED'
    checks.append('legacy_fixed_and_random_delay')

    import textwrap
    bootstrap = MODULE.with_name('offline_start.py').read_text(encoding='utf-8')
    begin = bootstrap.index('            time_path = ')
    # Only load the time extension. The current launcher configures the app version before this block.
    end = bootstrap.index('            number_path = ', begin)
    launcher = SimpleNamespace(executable=str(MODULE.parents[1] / "XM.exe"), modules=sys.modules)
    previous_class = delay_interval.DelayIntervalSettingsDialog
    exec(compile(textwrap.dedent(bootstrap[begin:end]), '<time-startup>', 'exec'),
         {'Path': Path, 'sys': launcher, 'importlib': importlib})
    assert delay_interval.DelayIntervalSettingsDialog is previous_class
    checks.append('exact_offline_startup_loader')
    return checks


if globals().get('TIME_TEST_EMBEDDED'):
    from PySide6.QtCore import QObject, QMetaObject, Qt, Slot
    from PySide6.QtWidgets import QApplication

    class Runner(QObject):
        @Slot()
        def run(self):
            directory = Path(tempfile.mkdtemp(prefix='time_parameters_', dir=ROOT / '.xm_analysis'))
            try:
                from mainapp.zujian import app_settings
                app_settings.settings_path = lambda: str(directory / 'settings.ini')
                module = load_module()
                count = parser_checks(module)
                checks = runtime_checks(module, directory)
                result = {'ok': True, 'parser_cases': count, 'checks': checks, 'artifacts': str(directory)}
            except BaseException:
                result = {'ok': False, 'error': traceback.format_exc(), 'artifacts': str(directory)}
            (ROOT / '.xm_analysis/time_parameters_tests.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

    app = QApplication.instance()
    app._af_time_test = Runner()
    app._af_time_test.moveToThread(app.thread())
    QMetaObject.invokeMethod(app._af_time_test, 'run', Qt.QueuedConnection)
elif __name__ == '__main__' and sys.argv[1:] == ['--portable']:
    import os
    from contextlib import chdir
    from unittest.mock import patch
    os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
    from PySide6.QtCore import QStandardPaths
    from PySide6.QtWidgets import QApplication

    with tempfile.TemporaryDirectory(prefix="xm-test-clock-") as folder, chdir(folder), \
            patch.dict(os.environ, {key: folder for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA")}), \
            patch.object(QStandardPaths, "writableLocation", staticmethod(lambda kind: folder)):
        app = QApplication([])
        from mainapp.zujian import app_settings
        with patch.object(app_settings, "settings_path", lambda: str(Path(folder) / "settings.ini")):
            module = load_module()
            count = parser_checks(module)
            checks = runtime_checks(module, Path(folder))
            print(json.dumps(dict(parser_cases=count, checks=checks, ok=True)))
elif __name__ == '__main__':
    print(json.dumps({'parser_cases': parser_checks(load_module()), 'ok': True}))
