"""Safe single-value arithmetic shared by the editor and packaged player."""
import ast
from functools import lru_cache
import math
import operator
import re
import unicodedata


PROCESSES = {'范围': ('范围重塑',), '坐标': ('坐标偏移',),
             '文本': ('文本前缀', '文本后缀', '时间转换'), '数值': ('算式计算',)}
OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
             ast.Div: operator.truediv, ast.Mod: operator.mod,
             ast.UAdd: operator.pos, ast.USub: operator.neg}
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')


def finite(value):
    try:
        valid = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('数值和计算结果必须是有限数字')
    return value


@lru_cache(maxsize=128)
def parse_formula(formula):
    if not isinstance(formula, str) or not formula.strip() or len(formula) > 512:
        raise ValueError('请输入不超过 512 字符的算式，例如 (x+10)/2')
    try:
        tree = ast.parse(formula.strip(), mode='eval')
    except (SyntaxError, RecursionError) as exc:
        raise ValueError('算式语法错误，请检查运算符和括号') from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > 128:
        raise ValueError('算式过长，请简化计算')
    for node in nodes:
        if isinstance(node, ast.Constant):
            finite(node.value)
        elif isinstance(node, ast.Name):
            if node.id != 'x':
                raise ValueError('算式只允许变量 x')
        elif type(node) not in (ast.Expression, ast.Load, ast.BinOp, ast.UnaryOp, *OPERATORS):
            raise ValueError('算式只支持 x、数字、括号和 + - * / %')
    return tree.body


def calculate(formula, value):
    def visit(node):
        if isinstance(node, ast.Constant):
            return finite(node.value)
        if isinstance(node, ast.Name):
            return finite(value)
        if isinstance(node, ast.UnaryOp):
            return finite(OPERATORS[type(node.op)](visit(node.operand)))
        return finite(OPERATORS[type(node.op)](visit(node.left), visit(node.right)))
    try:
        return visit(parse_formula(formula))
    except ZeroDivisionError as exc:
        raise ValueError('算式不能除以 0 或对 0 取余') from exc
    except OverflowError as exc:
        raise ValueError('计算结果超出有限数字范围') from exc


def apply_numeric(packet, params):
    from mainapp.script_engine.values import ParameterPacket, TextValue
    if not isinstance(packet, ParameterPacket):
        raise ValueError('算式计算需要有效的传入参数包')
    formula = params.get('计算算式', 'x')
    parse_formula(formula)
    result, count = packet, 0
    for key, original in packet.fields.items():
        value = original
        text = isinstance(value, (str, TextValue))
        if text:
            value = unicodedata.normalize('NFKC', value.text if isinstance(value, TextValue) else value).strip()
            if not NUMBER.fullmatch(value):
                continue
            value = float(value) if any(c in value.lower() for c in '.e') else int(value)
        elif type(value) not in (int, float):
            continue
        output = calculate(formula, finite(value))
        if text:
            output = str(output) if type(output) is int else format(output, '.15g')
            if isinstance(original, TextValue):
                output = original.with_text(output)
        result = result.with_field(key, output)
        count += 1
    if not count:
        raise ValueError('传入参数中没有数字或纯数字文本，无法计算')
    return result


def install_engine():
    from mainapp import script_engine as engine
    from mainapp.script_engine import compiler, parameters, session
    from mainapp.script_engine.errors import RelayConfigError
    if getattr(parameters, '_af_number_parameters', False):
        return
    old_validate, old_relay = parameters.validate_relay_params, parameters.apply_relay

    def validate(params):
        if params.get('传入参数类型') == '数值' or params.get('数据处理方式') == '算式计算':
            if params.get('传入参数类型') != '数值' or params.get('数据处理方式') != '算式计算':
                raise RelayConfigError('数值类型需要选择算式计算')
            try:
                parse_formula(params.get('计算算式', 'x'))
            except ValueError as exc:
                raise RelayConfigError(str(exc)) from exc
            return '数值', '算式计算'
        return old_validate(params)

    def relay(packet, params):
        if params.get('数据处理方式') != '算式计算':
            return old_relay(packet, params)
        validate(params)
        try:
            return apply_numeric(packet, params)
        except (ValueError, OverflowError) as exc:
            raise RelayConfigError(str(exc)) from exc

    parameters.validate_relay_params = compiler.validate_relay_params = engine.validate_relay_params = validate
    parameters.apply_relay = session.apply_relay = engine.apply_relay = relay
    parameters._af_number_parameters = True


def install_editor():
    install_engine()
    from PySide6.QtCore import QSignalBlocker
    from PySide6.QtWidgets import QFormLayout, QLabel, QLineEdit, QWidget
    from mainapp.zujian import data_relay, lang_table
    if getattr(data_relay, '_af_number_parameters', False):
        return
    lv, rev = lang_table.v, lang_table.v_rev

    class NumericRelayDialog(data_relay.DataRelaySettingsDialog):
        INPUT_TYPES = list(PROCESSES)
        PROCESS_TYPES = [p for values in PROCESSES.values() for p in values]

        def __init__(self, parent=None, node_item=None):
            self.number_area = None
            super().__init__(parent, None)
            self.number_area = QWidget()
            form = QFormLayout(self.number_area)
            self.formula_edit = QLineEdit('x')
            self.formula_edit.setMaxLength(512)
            self.formula_edit.setPlaceholderText('例如 (x+10)/2')
            form.addRow('计算算式', self.formula_edit)
            self.formula_error = QLabel()
            self.formula_error.setWordWrap(True)
            form.addRow(self.formula_error)
            hint = QLabel('x 为传入数值，支持 + - * / % 和括号；纯数字文本也可计算。')
            hint.setWordWrap(True)
            form.addRow(hint)
            self.layout().itemAt(0).widget().layout().addWidget(self.number_area)
            self.formula_edit.textChanged.connect(self._save_to_node)
            if node_item is not None:
                self.set_node_item(node_item)
            self._refresh_mode_ui()

        def _valid_process_for_input(self, input_type):
            return set(PROCESSES.get(input_type, PROCESSES['范围']))

        def _refresh_mode_ui(self):
            kind = rev(self.input_type_combo.currentText(), self.INPUT_TYPES)
            options = PROCESSES.get(kind, PROCESSES['范围'])
            current = rev(self.process_type_combo.currentText(), self.PROCESS_TYPES)
            with QSignalBlocker(self.process_type_combo):
                self.process_type_combo.clear()
                self.process_type_combo.addItems([lv(p) for p in options])
                self.process_type_combo.setCurrentText(lv(current if current in options else options[0]))
            super()._refresh_mode_ui()
            if self.number_area is not None:
                self.number_area.setVisible(kind == '数值')

        def _load_from_params(self, params):
            with QSignalBlocker(self.formula_edit):
                self.formula_edit.setText(params.get('计算算式', 'x'))
            super()._load_from_params(params)
            self._check_formula()

        def _check_formula(self):
            try:
                parse_formula(self.formula_edit.text())
                self.formula_error.clear()
                return True
            except ValueError as exc:
                self.formula_error.setText(str(exc))
                return False

        def _save_to_node(self, *_):
            super()._save_to_node()
            if self.number_area is not None and self._node_item is not None and not self._loading:
                # Keep invalid edits visible; compilation must reject them rather than run a stale formula.
                self._node_item.params['计算算式'] = self.formula_edit.text()
                self._check_formula()
                scene = self._node_item.scene() if hasattr(self._node_item, 'scene') else None
                if scene is not None and scene._dirty_callback:
                    scene._dirty_callback()

    data_relay.DataRelaySettingsDialog = NumericRelayDialog
    data_relay._af_number_parameters = True
