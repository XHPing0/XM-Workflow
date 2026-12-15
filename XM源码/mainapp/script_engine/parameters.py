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
        if value != value or value in (float(_afd('14+s')), float(_afd('k4ikJQ=='))):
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
            if f != f or f in (float(_afd('14+s')), float(_afd('k4ikJQ=='))):
                raise RelayConfigError(f"relay param {field_name!r} must be finite, got {value!r}")
            return int(f)
        except ValueError as exc:
            raise RelayConfigError(f"relay param {field_name!r} must be int, got {value!r}") from exc


def _x4896(rect: RectValue, op: str, val: int) -> RectValue:
    if op == _afd('Vm1JpvkJFTcMbWJy'):
        return RectValue(rect.space, rect.x, rect.y - val, rect.width, rect.height)
    if op == _afd('Vm1JpvkJFTcNbWJy'):
        return RectValue(rect.space, rect.x, rect.y + val, rect.width, rect.height)
    if op == _afd('Vm1JpvkJFDggbWJy'):
        return RectValue(rect.space, rect.x - val, rect.y, rect.width, rect.height)
    if op == _afd('Vm1JpvkJFAA1bWJy'):
        return RectValue(rect.space, rect.x + val, rect.y, rect.width, rect.height)
    if op == _afd('W093ptgbFAgJb3VY'):
        width = rect.width - val
        if width <= 0:
            raise RelayConfigError(_afd('zICkJAedhubi/q3pdVfnPxLPVkZ1WJx+zo65KhbUh+o='))
        return RectValue(rect.space, rect.x, rect.y, width, rect.height)
    if op == _afd('W093ptgbFC0Yb09p'):
        return RectValue(rect.space, rect.x, rect.y, rect.width + val, rect.height)
    if op == _afd('V0pSptgbFAgJb3VY'):
        height = rect.height - val
        if height <= 0:
            raise RelayConfigError(_afd('zICkJAedmerv7a29OE/hOEadQU55UJswnpGlMAvJmPnj'))
        return RectValue(rect.space, rect.x, rect.y, rect.width, height)
    if op == _afd('V0pSptgbFC0Yb09p'):
        return RectValue(rect.space, rect.x, rect.y, rect.width, rect.height + val)
    raise RelayConfigError(f"unknown range reshape op: {op!r}")


def _xe568(point: PointValue, op: str, val: int) -> PointValue:
    if op == _afd('Vm1JpvkJFTcMbWJy'):
        return PointValue(point.space, point.x, point.y - val)
    if op == _afd('Vm1JpvkJFTcNbWJy'):
        return PointValue(point.space, point.x, point.y + val)
    if op == _afd('Vm1JpvkJFDggbWJy'):
        return PointValue(point.space, point.x - val, point.y)
    if op == _afd('Vm1JpvkJFAA1bWJy'):
        return PointValue(point.space, point.x + val, point.y)
    if op == _afd('W093ptgbFAgJb3VY'):
        raise RelayConfigError(_afd('3YCkLQ3J0e72+qmwOFX9L0bVE0RkEYYxnrGlKgzJp+7q/6A='))
    if op == _afd('W093ptgbFC0Yb09p'):
        raise RelayConfigError(_afd('3YCkLQ3J0e72+qmwOFX9L0bVE0RkEYYxnrGlKgzJp+7q/6A='))
    if op == _afd('V0pSptgbFAgJb3VY'):
        raise RelayConfigError(_afd('3YCkLQ3J0e72+qmwOErxIlXVRwt7QdIq0cGaLAvThdnn5rCs'))
    if op == _afd('V0pSptgbFC0Yb09p'):
        raise RelayConfigError(_afd('3YCkLQ3J0e72+qmwOErxIlXVRwt7QdIq0cGaLAvThdnn5rCs'))
    raise RelayConfigError(f"unknown range reshape op: {op!r}")


_x1242: Tuple[str, ...] = (_afd('Vm1JpvkJ'), _afd('W3xapcI6'), _afd('WHdNpf4R'))
_x50ec: Mapping[str, Tuple[str, ...]] = {
    _afd('W3xapcI6'): (_afd('W3xapcI6FA4JbWJy'),),
    _afd('WHdNpf4R'): (_afd('WHdNpf4RFAYLbXlJ'), _afd('WHdNpf4RFB8IbXlJ')),
    _afd('Vm1JpvkJ'): (_afd('Vm1JpvkJGAgLb2RY'),),
}
_x166d: Tuple[str, ...] = (
    _afd('Vm1JpvkJFTcMbWJy'),
    _afd('Vm1JpvkJFTcNbWJy'),
    _afd('Vm1JpvkJFDggbWJy'),
    _afd('Vm1JpvkJFAA1bWJy'),
    _afd('W093ptgbFAgJb3VY'),
    _afd('W093ptgbFC0Yb09p'),
    _afd('V0pSptgbFAgJb3VY'),
    _afd('V0pSptgbFC0Yb09p'),
)


def validate_relay_params(relay_params: Mapping[str, Any]) -> Tuple[str, str]:
    input_type = str(relay_params.get(_afd('Wl1qpucYFAAEbFB5/5Mvrqw2'), _afd('Vm1JpvkJ')) or _afd('Vm1JpvkJ'))
    if input_type not in _x1242:
        raise RelayConfigError(f"unknown 中传 input_type: {input_type!r}")
    process = str(relay_params.get(_afd('WHR6pe8TFCsCbVVP/rQtro4y'), "") or "")
    allowed = _x50ec.get(input_type, ())
    if process not in allowed:
        raise RelayConfigError(
            f"process {process!r} is not allowed for input_type {input_type!r}; allowed: {list(allowed)}"
        )
    if process == _afd('W3xapcI6FA4JbWJy'):
        _x4cc1(relay_params.get(_afd('5gl394c8fmghMQ=='), 0), field_name=_afd('5gl394c8fmghMQ=='))
        _x4cc1(relay_params.get(_afd('5wl394c8fmghMQ=='), 0), field_name=_afd('5wl394c8fmghMQ=='))
    elif process == _afd('Vm1JpvkJGAgLb2RY'):
        op = str(relay_params.get(_afd('Vm1JpvkJGAgLb2RY/rQtro4y'), _x166d[0]) or _x166d[0])
        if op not in _x166d:
            raise RelayConfigError(f"unknown 范围重塑方式: {op!r}")
        _x4cc1(relay_params.get(_afd('W0VOpPI7FA86'), 0), field_name=_afd('W0VOpPI7FA86'))
    return input_type, process


def apply_relay(packet: ParameterPacket, relay_params: Mapping[str, Any]) -> ParameterPacket:
    if not isinstance(packet, ParameterPacket):
        raise ParameterAccessError(_afd('35G6Lxvig+rq67zpakflPlvPVlg0UNIO35OrLgfJlP3W66aifVY='))
    if not isinstance(relay_params, Mapping):
        raise RelayConfigError(_afd('zISmIhvige7066i6OE/hOEadUU40UNIz35G6Kgza'))
    input_type, process = validate_relay_params(relay_params)

    if input_type == _afd('W3xapcI6') and process == _afd('W3xapcI6FA4JbWJy'):
        dx = _x4cc1(relay_params.get(_afd('5gl394c8fmghMQ=='), 0), field_name=_afd('5gl394c8fmghMQ=='))
        dy = _x4cc1(relay_params.get(_afd('5wl394c8fmghMQ=='), 0), field_name=_afd('5wl394c8fmghMQ=='))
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

    if input_type == _afd('Vm1JpvkJ') and process == _afd('Vm1JpvkJGAgLb2RY'):
        op = str(relay_params.get(_afd('Vm1JpvkJGAgLb2RY/rQtro4y'), _x166d[0]) or _x166d[0])
        val = _x4cc1(relay_params.get(_afd('W0VOpPI7FA86'), 0), field_name=_afd('W0VOpPI7FA86'))
        result = packet
        for key, value in list(packet.fields.items()):
            if isinstance(value, RectValue):
                result = result.with_field(key, _x4896(value, op, val))
            elif isinstance(value, PointValue):
                result = result.with_field(key, _xe568(value, op, val))
            elif isinstance(value, TextValue):
                continue
        return result

    if input_type == _afd('WHdNpf4R'):
        if process == _afd('WHdNpf4RFAYLbXlJ'):
            prefix = str(relay_params.get(_afd('WHdNpf4RFAYLbXlJ'), "") or "")
            suffix = ""
        elif process == _afd('WHdNpf4RFB8IbXlJ'):
            prefix = ""
            suffix = str(relay_params.get(_afd('WHdNpf4RFB8IbXlJ'), "") or "")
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
    variables: Mapping[str, Any] = field(default_factory=dict)
    input_epoch: int = 0

    def refreshed(self,epoch):
        # Keep declared business variables but force recognition of any screen-derived inputs.
        return self if self.input_epoch==epoch else RuntimeContext(variables=self.variables,input_epoch=epoch)

    def assign(self, assignments, cleared=()):
        local = {k:v for k,v in self.variables.items() if k not in cleared}
        local.update(assignments)
        return replace(self,variables=local)
    def __post_init__(self) -> None:
        object.__setattr__(self, _afd('4ZGrIAnYhfw='), MappingProxyType(dict(self._packets)))
        object.__setattr__(self, "variables", MappingProxyType(dict(self.variables)))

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

    def with_packet(self, node_id: str, exact_output_port: str, packet: ParameterPacket) -> _afd('7JSkNwvQlMzp5LGsYFY='):
        new_map = dict(self._packets)
        new_map[(str(node_id), str(exact_output_port))] = packet
        return replace(self, _packets=new_map)

    def without_packet(self, node_id: str, exact_output_port: str) -> _afd('7JSkNwvQlMzp5LGsYFY='):
        key = (str(node_id), str(exact_output_port))
        if key not in self._packets:
            return self
        new_map = dict(self._packets)
        new_map.pop(key, None)
        return replace(self, _packets=new_map)

    def merge(self, other: _afd('7JSkNwvQlMzp5LGsYFY=')) -> _afd('7JSkNwvQlMzp5LGsYFY='):
        if not isinstance(other, RuntimeContext):
            raise ParameterAccessError(_afd('04S4JAedlPf276a9awL1JV3JW05mEaAr0JWjLgf+nuHy7729'))
        new_map = dict(self._packets)
        for k, v in other._packets.items():
            new_map[k] = v
        return replace(self, _packets=new_map, variables={**self.variables,**other.variables})

    def merged_over(self, base: _afd('7JSkNwvQlMzp5LGsYFY=')) -> _afd('7JSkNwvQlMzp5LGsYFY='):
        new_map = dict(base._packets)
        new_map.update(self._packets)
        return replace(base, _packets=new_map, variables={**base.variables,**self.variables})

    def packet_count(self) -> int:
        return len(self._packets)

    def iter_packets(self) -> Iterable[Tuple[_x5517, ParameterPacket]]:
        return tuple(self._packets.items())

    @staticmethod
    def empty() -> _afd('7JSkNwvQlMzp5LGsYFY='):
        return RuntimeContext()
