"""OCR time conversion shared by the editor and packaged players."""
from __future__ import annotations

import ast
from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, time as clock_time
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import shutil
import time
import unicodedata

RULES = ('倒计时', '正常时间')
MODES = ('固定延迟', '随机延迟', '指定时间', '参数延迟')
_DIGITS = r'[0-9OoIl|]+(?:[.,][0-9OoIl|]+)*'
_COLON = re.compile(rf'{_DIGITS}(?:\s*[:;]+\s*{_DIGITS})+')
_NUMBER = r'(?:[0-9]+(?:[.,][0-9]+)*|[.,][0-9]+)'
_UNIT = r'(?:毫秒|milliseconds?|ms|小时|hours?|hr|h|分钟|minutes?|min|m|秒钟|秒|seconds?|sec|s|天|days?|d|时|分)'
_UNIT_PART = re.compile(rf'({_NUMBER})\s*({_UNIT})', re.I)
_UNITS = re.compile(rf'{_NUMBER}\s*{_UNIT}(?:\s*{_NUMBER}\s*{_UNIT})*', re.I)
_CORRECTIONS = str.maketrans({'O': '0', 'o': '0', 'I': '1', 'l': '1', '|': '1', ',': '.'})


def _normalized(total_ms):
    seconds, milliseconds = divmod(total_ms, 1000)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}' + (f'.{milliseconds:03}' if milliseconds else '')


def _unit_seconds(unit):
    unit = unit.lower()
    if unit in ('毫秒', 'ms', 'millisecond', 'milliseconds'):
        return Decimal('.001')
    if unit in ('天', 'd', 'day', 'days'):
        return Decimal(86400)
    if unit in ('小时', '时', 'h', 'hr', 'hour', 'hours'):
        return Decimal(3600)
    if unit in ('分钟', '分', 'm', 'min', 'minute', 'minutes'):
        return Decimal(60)
    return Decimal(1)


def parse_time_text(raw_text, rule='倒计时'):
    """Return a result even on bad OCR, so consumers can apply their fallback."""
    result = {'rule': rule, 'raw_text': str(raw_text or ''), 'normalized': '', 'error': ''}
    if rule not in RULES:
        result['error'] = '未知时间转换规则'
        return result
    text = unicodedata.normalize('NFKC', result['raw_text'])
    candidates = [(m.start(), m.end(), 'colon', m.group()) for m in _COLON.finditer(text)]
    candidates += [(m.start(), m.end(), 'units', m.group()) for m in _UNITS.finditer(text)]
    candidates.sort(key=lambda item: (item[0], -item[1]))
    edge_cleaned = text.strip(' \t\r\n-−—–+：:;；[]【】()（）<>《》"\'')
    if not candidates and rule == '倒计时' and re.fullmatch(_NUMBER, edge_cleaned):
        candidates.append((0, len(text), 'number', edge_cleaned))
    occupied_end = -1
    for start, end, kind, candidate in candidates:
        if start < occupied_end:
            continue
        occupied_end = end
        try:
            if kind == 'colon':
                if not re.search(r'[0-9]', candidate):
                    continue
                parts = re.split(r'\s*[:;]\s*', candidate.translate(_CORRECTIONS))
                if len(parts) not in (2, 3):
                    continue
                if any(not re.fullmatch(r'[0-9]+', part) for part in parts[:-1]):
                    continue
                values = [Decimal(part) for part in parts]
                if any(v >= 60 for v in values[1:]):
                    continue
                if rule == '倒计时':
                    seconds = sum(v * factor for v, factor in zip(reversed(values), (1, 60, 3600)))
                else:
                    if any(v != int(v) for v in values):
                        continue
                    hours, minutes = map(int, values[:2])
                    seconds_part = int(values[2]) if len(values) == 3 else 0
                    normalized = clock_time(hours, minutes, seconds_part).isoformat()
            elif kind == 'units':
                values = [(Decimal(n.replace(',', '.')), _unit_seconds(u))
                          for n, u in _UNIT_PART.findall(candidate)]
                factors = [factor for _, factor in values]
                if factors != sorted(set(factors), reverse=True):
                    continue
                if rule == '倒计时':
                    seconds = sum(n * factor for n, factor in values)
                else:
                    if any(f not in (3600, 60, 1) or n != int(n) for n, f in values):
                        continue
                    if not any(f == 3600 for _, f in values):
                        continue
                    components = {int(f): int(n) for n, f in values}
                    normalized = clock_time(components.get(3600, 0), components.get(60, 0),
                                            components.get(1, 0)).isoformat()
            else:
                seconds = Decimal(candidate.replace(',', '.'))
            if rule == '倒计时':
                milliseconds = int(seconds * 1000)
                if milliseconds < 0 or not float(milliseconds / 1000) < float('inf'):
                    continue
                result.update(kind='countdown', duration_ms=milliseconds, normalized=_normalized(milliseconds))
            else:
                result.update(kind='clock', clock_time=normalized, normalized=normalized)
            return result
        except (ValueError, OverflowError, InvalidOperation):
            continue
    result['error'] = '未找到有效时间' if text.strip() else 'OCR 文本为空'
    return result


def _nonnegative_int(value, name):
    if isinstance(value, bool) or not re.fullmatch(r'[0-9]+', str(value)):
        raise ValueError(f'{name}必须是非负整数')
    number = int(value)
    try:
        if number / 1000 < float('inf'):
            return number
    except OverflowError:
        pass
    raise ValueError(f'{name}过大')


def execute_time_delay(executor, request):
    from mainapp.script_engine.executors.base import NodeExecutionResult

    params = request.node.params
    mode = params.get('延迟模式', '固定延迟')
    conversion = {}
    fallback = False
    if mode == '参数延迟':
        packet = executor._resolve(request, '参数', required=False)
        incoming = packet.metadata.get('time_conversion', {}) if packet is not None else {}
        conversion = dict(incoming) if isinstance(incoming, Mapping) else {}
        if not conversion or conversion.get('error'):
            fallback = True
        elif conversion.get('kind') == 'countdown':
            try:
                milliseconds = _nonnegative_int(conversion.get('duration_ms'), '转换时长')
            except ValueError:
                fallback = True
        elif conversion.get('kind') == 'clock':
            try:
                target_clock = clock_time.fromisoformat(conversion.get('clock_time', ''))
                if target_clock.tzinfo is not None:
                    fallback = True
            except (ValueError, TypeError):
                fallback = True
        else:
            fallback = True
        if fallback:
            milliseconds = _nonnegative_int(params.get('备用时长', params.get('时长', 1000)), '备用时长')
    else:
        target_clock = clock_time.fromisoformat(params.get('目标时间', '00:00:00'))

    started = time.monotonic()
    target = None
    if not fallback and (mode == '指定时间' or conversion.get('kind') == 'clock'):
        now = datetime.now()
        target = datetime.combine(now.date(), target_clock)
        milliseconds = max(0, int((target - now).total_seconds() * 1000))
    # Legacy launchers have no supervisor. Retain their own clock and cancellation path.
    supervised = getattr(executor, 'supervised_delay', None)
    if supervised is not None:
        supervised(request.token, milliseconds, clock_remaining=(
            (lambda: (target - datetime.now()).total_seconds()) if target is not None else None))
    else:
        deadline = started + milliseconds / 1000
        while True:
            request.token.throw_if_cancelled()
            remaining = (target - datetime.now()).total_seconds() if target is not None else deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(.02, remaining))
    return NodeExecutionResult(('出口',), details={
        'milliseconds': milliseconds, 'actual_wait_ms': round((time.monotonic() - started) * 1000),
        'time_conversion': conversion, 'target_time': target.isoformat() if target else '',
        'used_fallback': fallback,
        'fallback_reason': conversion.get('error', '') or ('没有有效的时间转换结果' if fallback else ''),
    })


def install_engine():
    from mainapp import script_engine as engine
    from mainapp.script_engine import compiler, models, parameters, session
    from mainapp.script_engine.errors import RelayConfigError
    from mainapp.script_engine.executors.default import DefaultNodeExecutor
    from mainapp.script_engine.services import recognition

    if getattr(parameters, '_af_time_parameters', False):
        return
    old_validate = parameters.validate_relay_params
    old_relay = parameters.apply_relay
    old_delay = DefaultNodeExecutor._delay
    old_compile_params = compiler._xf2c8
    old_match = recognition._x3a21

    def validate(params):
        if params.get('数据处理方式') == '时间转换':
            if params.get('传入参数类型') != '文本' or params.get('时间规则', RULES[0]) not in RULES:
                raise RelayConfigError('时间转换需要文本输入及有效的时间规则')
            return '文本', '时间转换'
        return old_validate(params)

    def relay(packet, params):
        if params.get('数据处理方式') != '时间转换':
            return old_relay(packet, params)
        validate(params)
        raw_text = '\n'.join(value.text for _, value in packet.texts())
        return packet.with_metadata(time_conversion=parse_time_text(raw_text, params.get('时间规则', RULES[0])))

    def delay(self, request):
        if request.node.params.get('延迟模式') in MODES[2:]:
            return execute_time_delay(self, request)
        return old_delay(self, request)

    def compile_params(node, inputs, outputs, issues):
        params = node.params
        mode = params.get('延迟模式', MODES[0])
        if node.node_type == models.NodeType.DELAY and mode in MODES[2:]:
            try:
                if mode == '指定时间':
                    value = clock_time.fromisoformat(params.get('目标时间', ''))
                    if value.tzinfo is not None:
                        raise ValueError('目标时间必须是本地时间')
                else:
                    _nonnegative_int(params.get('备用时长', params.get('时长', 1000)), '备用时长')
                    if not params.get('使用传入参数'):
                        raise ValueError('参数延迟必须启用使用传入参数')
            except (ValueError, TypeError) as exc:
                issues.append(models.make_issue('invalid_delay_mode', str(exc), node_id=node.node_id))
            # Delegate other existing validation without rejecting the two new modes.
            node = replace(node, params={**params, '延迟模式': '固定延迟', '时长': 0})
        return old_compile_params(node, inputs, outputs, issues)

    def match(op_mode, judge_mode, ocr_text, params):
        return old_match('提取文本' if op_mode == '提取文字' else op_mode, judge_mode, ocr_text, params)

    models.NODE_SPECS['延迟'] = replace(models.NODE_SPECS['延迟'], inputs=('入口', '参数'))
    parameters.validate_relay_params = compiler.validate_relay_params = engine.validate_relay_params = validate
    parameters.apply_relay = session.apply_relay = engine.apply_relay = relay
    DefaultNodeExecutor._delay = delay
    compiler._xf2c8 = compile_params
    recognition._x3a21 = match
    parameters._af_time_parameters = True


def stage_player(staging_dir):
    """Install into the build's copy, leaving the original encrypted bundle intact."""
    staging = Path(staging_dir)
    player = staging / 'player_main.py'
    for module, marker in (('time_parameters', '# AF time parameters bootstrap'),
                           ('pathfinding_turn', '# AF pathfinding turn bootstrap'),
                           ('number_parameters', '# AF number parameters bootstrap')):
        target = staging / 'mainapp' / 'script_engine' / (module + '.py')
        target.parent.mkdir(parents=True, exist_ok=True)
        source_path = Path(__file__).with_name(module + '.py')
        if source_path.resolve() != target.resolve():
            shutil.copy2(source_path, target)
        source = player.read_text(encoding='utf-8')
        if marker not in source:
            tree = ast.parse(source)
            main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
            lines = source.splitlines(keepends=True)
            lines.insert(main.lineno - 1, marker + f'\nfrom mainapp.script_engine.{module} import install_engine\ninstall_engine()\n\n')
            player.write_text(''.join(lines), encoding='utf-8')


def install_packaging():
    from mainapp.zujian import package_builder
    if getattr(package_builder, '_af_time_parameters', False):
        return
    original = package_builder._x5b66

    def arguments(py_exe, staging_dir, *args, **kwargs):
        stage_player(staging_dir)
        return original(py_exe, staging_dir, *args, **kwargs)

    package_builder._x5b66 = arguments
    package_builder._af_time_parameters = True


def install_editor():
    install_engine()
    from PySide6.QtCore import QTime
    from PySide6.QtWidgets import QLabel, QFormLayout, QTimeEdit, QWidget
    from mainapp import ui
    from mainapp.zujian import data_relay, delay_interval, lang_table

    if getattr(data_relay, '_af_time_parameters', False):
        return
    install_packaging()
    ui.NODE_SPECS['延迟'].inputs = ['入口', '参数']

    # Existing translation helpers also round-trip the new persisted mode names.
    translations = {
        'iv_time_convert': ('时间转换', '時間轉換', 'Time conversion', '시간 변환'),
        'iv_time_countdown': ('倒计时', '倒計時', 'Countdown', '카운트다운'),
        'iv_time_clock': ('正常时间', '正常時間', 'Clock time', '시각'),
        'iv_delay_clock': ('指定时间', '指定時間', 'At a time', '지정 시각'),
        'iv_delay_parameter': ('参数延迟', '參數延遲', 'From parameter', '매개변수 지연'),
        'time_rule': ('时间规则', '時間規則', 'Time rule', '시간 규칙'),
        'time_target': ('目标时间', '目標時間', 'Target time', '목표 시각'),
        'time_fallback': ('备用延迟（毫秒）', '備用延遲（毫秒）', 'Fallback delay (ms)', '대체 지연 (ms)'),
        'time_hint': ('取首个有效时间；倒计时按分:秒或时:分:秒，正常时间按当天时:分:秒。',
                      '取首個有效時間；倒計時按分:秒或時:分:秒，正常時間按當天時:分:秒。',
                      'First valid time. Countdown: m:s or h:m:s. Clock: today, h:m:s.',
                      '첫 유효 시간. 카운트다운: 분:초 또는 시:분:초. 시각: 오늘.'),
        'time_delay_hint': ('参数延迟自动使用倒计时或当天钟点；无有效结果时使用备用延迟。目标时间已到或已过会立即继续。',
                            '參數延遲自動使用倒計時或當天鐘點；無有效結果時使用備用延遲。目標時間已到或已過會立即繼續。',
                            'Uses a countdown or today’s clock time. Invalid input uses the fallback delay. Past targets continue immediately.',
                            '카운트다운 또는 오늘 시각을 사용합니다. 잘못된 입력에는 대체 지연을 사용하며 지난 목표는 즉시 계속합니다.'),
    }
    for key, values in translations.items():
        for table, value in zip((lang_table._ZH_CN, lang_table._ZH_TW, lang_table._EN, lang_table._KO), values):
            table[key] = value
    # v()/v_rev() use this canonical-value lookup table.
    value_table = lang_table.OPTION_DISPLAY_KEYS
    for key, values in list(translations.items())[:5]:
        value_table[values[0]] = key
    lv, rev, label = lang_table.v, lang_table.v_rev, lang_table.t

    class TimeRelayDialog(data_relay.DataRelaySettingsDialog):
        PROCESS_TYPES = data_relay.DataRelaySettingsDialog.PROCESS_TYPES + ['时间转换']

        def __init__(self, parent=None, node_item=None):
            self.time_area = None
            super().__init__(parent, None)
            self.time_area = QWidget()
            layout = QFormLayout(self.time_area)
            self.time_rule_combo = data_relay._ArrowComboBox()
            self.time_rule_combo.use_stylesheet_arrow = self.input_type_combo.use_stylesheet_arrow
            self.time_rule_combo.addItems([lv(rule) for rule in RULES])
            layout.addRow(label('time_rule'), self.time_rule_combo)
            hint = QLabel(label('time_hint'))
            hint.setWordWrap(True)
            layout.addRow(hint)
            self.layout().itemAt(0).widget().layout().addWidget(self.time_area)
            self.time_rule_combo.currentTextChanged.connect(self._save_to_node)
            if node_item is not None:
                self.set_node_item(node_item)
            self._refresh_mode_ui()

        def _valid_process_for_input(self, input_type):
            valid = super()._valid_process_for_input(input_type)
            return valid | {'时间转换'} if input_type == '文本' else valid

        def _refresh_mode_ui(self):
            super()._refresh_mode_ui()
            if self.time_area is not None:
                self.time_area.setVisible(rev(self.process_type_combo.currentText(), self.PROCESS_TYPES) == '时间转换')

        def _load_from_params(self, params):
            self.time_rule_combo.blockSignals(True)
            self.time_rule_combo.setCurrentText(lv(params.get('时间规则', RULES[0])))
            self.time_rule_combo.blockSignals(False)
            super()._load_from_params(params)

        def _save_to_node(self, *_):
            super()._save_to_node()
            if self._node_item is not None and not self._loading:
                self._node_item.params['时间规则'] = rev(self.time_rule_combo.currentText(), list(RULES))

    class TimeDelayDialog(delay_interval.DelayIntervalSettingsDialog):
        def __init__(self, parent=None, node_item=None):
            self.target_edit = None
            self._last_mode = None
            super().__init__(parent, None)
            self.mode_combo.addItems([lv(mode) for mode in MODES[2:]])
            self.target_edit = QTimeEdit()
            self.target_edit.setDisplayFormat('HH:mm:ss')
            form = self.layout().itemAt(0).layout()
            self.duration_label = form.labelForField(self.duration_le)
            self.target_label = QLabel(label('time_target'))
            form.addRow(self.target_label, self.target_edit)
            self.hint = QLabel(label('time_delay_hint'))
            self.hint.setWordWrap(True)
            form.addRow(self.hint)
            self.target_edit.timeChanged.connect(lambda *_: delay_interval.mark_dirty(self))
            if node_item is not None:
                self.set_node_item(node_item)
            self._update_jitter_enabled()

        def set_node_item(self, node_item):
            super().set_node_item(node_item)
            params = node_item.params
            if params.get('延迟模式') == '参数延迟':
                self.duration_le.setText(str(params.get('备用时长', params.get('时长', 1000))))
            self.target_edit.setTime(QTime.fromString(params.get('目标时间', '00:00:00'), 'HH:mm:ss'))
            self._update_jitter_enabled()

        def _update_jitter_enabled(self, *_):
            super()._update_jitter_enabled()
            if self.target_edit is None:
                return
            mode = rev(self.mode_combo.currentText(), list(MODES))
            parameter = mode == '参数延迟'
            if parameter and self._last_mode != mode and self._node_item is not None:
                params = self._node_item.params
                self.duration_le.setText(str(params.get('备用时长', params.get('时长', 1000))))
            self._last_mode = mode
            self.duration_le.setEnabled(mode in ('固定延迟', '参数延迟'))
            self.duration_le.setReadOnly(mode not in ('固定延迟', '参数延迟'))
            self._duration_opacity.setOpacity(1 if mode in ('固定延迟', '参数延迟') else .45)
            self.duration_label.setText(label('time_fallback') if parameter else label('dlg_delay_duration'))
            self.target_edit.setVisible(mode == '指定时间')
            self.target_label.setVisible(mode == '指定时间')
            self.hint.setVisible(mode in MODES[2:])
            if parameter and not self.duration_le.text().strip():
                self.duration_le.setText('1000')

        def apply_to_node(self):
            if self._node_item is None:
                return
            mode = rev(self.mode_combo.currentText(), list(MODES))
            if mode not in MODES[2:]:
                super().apply_to_node()
                self._node_item.params['使用传入参数'] = False
                return
            params = self._node_item.params
            params.update(延迟模式=mode, 使用传入参数=mode == '参数延迟')
            if mode == '指定时间':
                params['目标时间'] = self.target_edit.time().toString('HH:mm:ss')
            else:
                params['备用时长'] = self._read_int(self.duration_le)
            self._node_item.update()

    data_relay.DataRelaySettingsDialog = TimeRelayDialog
    delay_interval.DelayIntervalSettingsDialog = TimeDelayDialog
    data_relay._af_time_parameters = True
