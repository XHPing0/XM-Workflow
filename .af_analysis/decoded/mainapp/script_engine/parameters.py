from __future__ import annotations
import base64 as _afb
_afk = b'\xbe\xe1\xcaCb\xbd\xf1\x8f\x86\x8a\xc5\xc9\x18"\x94K2\xbd3+\x141\xf2^'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Optional, Tuple

from .errors import ParameterAccessError, RelayConfigError
from .values import ParameterPacket, PointValue, RectValue, TextValue


_x5517 = Tuple[str, str]


def _x4cc1(value: Any, *, field_name: str, default: int = 0) -> int:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        raise RelayConfigError(f"relay param {field_name!r} must be int, got {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value != value or value in (float('inf'), float('-inf')):
            raise RelayConfigError(f"relay param {field_name!r} must be finite, got {value!r}")
        return int(value)
    s = str(value).strip()
    if not s:
        return default
    try:
        return int(s)
    except ValueError:
        try:
            f = float(s)
            if f != f or f in (float('inf'), float('-inf')):
                raise RelayConfigError(f"relay param {field_name!r} must be finite, got {value!r}")
            return int(f)
        except ValueError as exc:
            raise RelayConfigError(f"relay param {field_name!r} must be int, got {value!r}") from exc


def _x4896(rect: RectValue, op: str, val: int) -> RectValue:
    if op == '范围上移':
        return RectValue(rect.space, rect.x, rect.y - val, rect.width, rect.height)
    if op == '范围下移':
        return RectValue(rect.space, rect.x, rect.y + val, rect.width, rect.height)
    if op == '范围左移':
        return RectValue(rect.space, rect.x - val, rect.y, rect.width, rect.height)
    if op == '范围右移':
        return RectValue(rect.space, rect.x + val, rect.y, rect.width, rect.height)
    if op == '宽度减少':
        width = rect.width - val
        if width <= 0:
            raise RelayConfigError('range width must remain positive')
        return RectValue(rect.space, rect.x, rect.y, width, rect.height)
    if op == '宽度增加':
        return RectValue(rect.space, rect.x, rect.y, rect.width + val, rect.height)
    if op == '高度减少':
        height = rect.height - val
        if height <= 0:
            raise RelayConfigError('range height must remain positive')
        return RectValue(rect.space, rect.x, rect.y, rect.width, height)
    if op == '高度增加':
        return RectValue(rect.space, rect.x, rect.y, rect.width, rect.height + val)
    raise RelayConfigError(f"unknown range reshape op: {op!r}")


def _xe568(point: PointValue, op: str, val: int) -> PointValue:
    if op == '范围上移':
        return PointValue(point.space, point.x, point.y - val)
    if op == '范围下移':
        return PointValue(point.space, point.x, point.y + val)
    if op == '范围左移':
        return PointValue(point.space, point.x - val, point.y)
    if op == '范围右移':
        return PointValue(point.space, point.x + val, point.y)
    if op == '宽度减少':
        raise RelayConfigError('cannot apply width op to PointValue')
    if op == '宽度增加':
        raise RelayConfigError('cannot apply width op to PointValue')
    if op == '高度减少':
        raise RelayConfigError('cannot apply height op to PointValue')
    if op == '高度增加':
        raise RelayConfigError('cannot apply height op to PointValue')
    raise RelayConfigError(f"unknown range reshape op: {op!r}")


_x1242: Tuple[str, ...] = ('范围', '坐标', '文本')
_x50ec: Mapping[str, Tuple[str, ...]] = {
    '坐标': ('坐标偏移',),
    '文本': ('文本前缀', '文本后缀'),
    '范围': ('范围重塑',),
}
_x166d: Tuple[str, ...] = (
    '范围上移',
    '范围下移',
    '范围左移',
    '范围右移',
    '宽度减少',
    '宽度增加',
    '高度减少',
    '高度增加',
)


def validate_relay_params(relay_params: Mapping[str, Any]) -> Tuple[str, str]:
    input_type = str(relay_params.get('传入参数类型', '范围') or '范围')
    if input_type not in _x1242:
        raise RelayConfigError(f"unknown 中传 input_type: {input_type!r}")
    process = str(relay_params.get('数据处理方式', "") or "")
    allowed = _x50ec.get(input_type, ())
    if process not in allowed:
        raise RelayConfigError(
            f"process {process!r} is not allowed for input_type {input_type!r}; allowed: {list(allowed)}"
        )
    if process == '坐标偏移':
        _x4cc1(relay_params.get('X轴偏移', 0), field_name='X轴偏移')
        _x4cc1(relay_params.get('Y轴偏移', 0), field_name='Y轴偏移')
    elif process == '范围重塑':
        op = str(relay_params.get('范围重塑方式', _x166d[0]) or _x166d[0])
        if op not in _x166d:
            raise RelayConfigError(f"unknown 范围重塑方式: {op!r}")
        _x4cc1(relay_params.get('处理值', 0), field_name='处理值')
    return input_type, process


def apply_relay(packet: ParameterPacket, relay_params: Mapping[str, Any]) -> ParameterPacket:
    if not isinstance(packet, ParameterPacket):
        raise ParameterAccessError('apply_relay requires a ParameterPacket')
    if not isinstance(relay_params, Mapping):
        raise RelayConfigError('relay_params must be a mapping')
    input_type, process = validate_relay_params(relay_params)

    if input_type == '坐标' and process == '坐标偏移':
        dx = _x4cc1(relay_params.get('X轴偏移', 0), field_name='X轴偏移')
        dy = _x4cc1(relay_params.get('Y轴偏移', 0), field_name='Y轴偏移')
        result = packet
        for key, value in list(packet.fields.items()):
            if isinstance(value, PointValue):
                new_val = PointValue(value.space, value.x + dx, value.y + dy)
                result = result.with_field(key, new_val)
            elif isinstance(value, RectValue):
                new_val = RectValue(value.space, value.x + dx, value.y + dy, value.width, value.height)
                result = result.with_field(key, new_val)
            elif isinstance(value, TextValue):
                continue
        return result

    if input_type == '范围' and process == '范围重塑':
        op = str(relay_params.get('范围重塑方式', _x166d[0]) or _x166d[0])
        val = _x4cc1(relay_params.get('处理值', 0), field_name='处理值')
        result = packet
        for key, value in list(packet.fields.items()):
            if isinstance(value, RectValue):
                result = result.with_field(key, _x4896(value, op, val))
            elif isinstance(value, PointValue):
                result = result.with_field(key, _xe568(value, op, val))
            elif isinstance(value, TextValue):
                continue
        return result

    if input_type == '文本':
        if process == '文本前缀':
            prefix = str(relay_params.get('文本前缀', "") or "")
            suffix = ""
        elif process == '文本后缀':
            prefix = ""
            suffix = str(relay_params.get('文本后缀', "") or "")
        else:
            raise RelayConfigError(f"unexpected text process: {process!r}")
        result = packet
        for key, value in list(packet.fields.items()):
            if isinstance(value, TextValue):
                result = result.with_field(key, value.wrapped(prefix, suffix))
        return result

    raise RelayConfigError(f"unhandled relay combination: type={input_type!r}, process={process!r}")


@dataclass(frozen=True)
class RuntimeContext:
    _packets: Mapping[_x5517, ParameterPacket] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, '_packets', MappingProxyType(dict(self._packets)))

    def has_packet(self, node_id: str, exact_output_port: str) -> bool:
        return (str(node_id), str(exact_output_port)) in self._packets

    def get_packet(self, node_id: str, exact_output_port: str) -> Optional[ParameterPacket]:
        return self._packets.get((str(node_id), str(exact_output_port)))

    def require_packet(self, node_id: str, exact_output_port: str) -> ParameterPacket:
        packet = self.get_packet(node_id, exact_output_port)
        if packet is None:
            raise ParameterAccessError(
                f"no packet at ({node_id!r}, {exact_output_port!r})"
            )
        return packet

    def with_packet(self, node_id: str, exact_output_port: str, packet: ParameterPacket) -> 'RuntimeContext':
        new_map = dict(self._packets)
        new_map[(str(node_id), str(exact_output_port))] = packet
        return replace(self, _packets=new_map)

    def without_packet(self, node_id: str, exact_output_port: str) -> 'RuntimeContext':
        key = (str(node_id), str(exact_output_port))
        if key not in self._packets:
            return self
        new_map = dict(self._packets)
        new_map.pop(key, None)
        return replace(self, _packets=new_map)

    def merge(self, other: 'RuntimeContext') -> 'RuntimeContext':
        if not isinstance(other, RuntimeContext):
            raise ParameterAccessError('merge expects another RuntimeContext')
        new_map = dict(self._packets)
        for k, v in other._packets.items():
            new_map[k] = v
        return replace(self, _packets=new_map)

    def merged_over(self, base: 'RuntimeContext') -> 'RuntimeContext':
        new_map = dict(base._packets)
        new_map.update(self._packets)
        return replace(base, _packets=new_map)

    def packet_count(self) -> int:
        return len(self._packets)

    def iter_packets(self) -> Iterable[Tuple[_x5517, ParameterPacket]]:
        return tuple(self._packets.items())

    @staticmethod
    def empty() -> 'RuntimeContext':
        return RuntimeContext()
