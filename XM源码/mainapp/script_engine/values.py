from __future__ import annotations
import base64 as _afb
_afk = b'mJ\xa7\r>\xefY\x03\xebM, c\x15\x14A0\xe4?\xa5\xa8^\x04\x01'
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
from typing import Any, Iterable, List, Mapping, Optional, Tuple, Union

from .errors import ParameterAccessError


class CoordinateSpace:
    SCREEN = _afd('HinVaFuB')
    WINDOW = _afd('GiPJaVGY')
    CLIENT = _afd('DibOaFCb')
    VIRTUAL = _afd('GyPVeUuONQ==')

    _ALL: Tuple[str, ...] = (SCREEN, WINDOW, CLIENT, VIRTUAL)

    @classmethod
    def all(cls) -> Tuple[str, ...]:
        return cls._ALL

    @classmethod
    def coerce(cls, value: Any) -> str:
        if isinstance(value, cls):
            return value
        s = str(value or "")
        if s in cls._ALL:
            return s
        return cls.SCREEN


@dataclass(frozen=True)
class PointValue:
    space: str = CoordinateSpace.SCREEN
    x: int = 0
    y: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.x, int) or not isinstance(self.y, int):
            raise ParameterAccessError(_afd('PSXOY0q5OG+eKAxDDHpmJVmKXtHNLSRsGDnTLVyKeWqFOQ=='))
        if self.space not in CoordinateSpace.all():
            raise ParameterAccessError(f"unknown coordinate space: {self.space!r}")

    def offset(self, dx: int, dy: int) -> _afd('PSXOY0q5OG+eKA=='):
        return PointValue(self.space, int(self.x) + int(dx), int(self.y) + int(dy))

    def translated(self, *, x: Optional[int] = None, y: Optional[int] = None) -> _afd('PSXOY0q5OG+eKA=='):
        return PointValue(
            self.space,
            int(self.x) if x is None else int(x),
            int(self.y) if y is None else int(y),
        )


@dataclass(frozen=True)
class RectValue:
    space: str = CoordinateSpace.SCREEN
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.x, int) or not isinstance(self.y, int):
            raise ParameterAccessError(_afd('Py/EeWiONXaObU9PDGdwKF6FS8Dbfml0Hj6Hb1vPMG2f'))
        if not isinstance(self.width, int) or not isinstance(self.height, int):
            raise ParameterAccessError(_afd('Py/EeWiONXaObV9JGXA0LEWXS4XKOyRoAz4='))
        if self.space not in CoordinateSpace.all():
            raise ParameterAccessError(f"unknown coordinate space: {self.space!r}")
        if self.width <= 0 or self.height <= 0:
            raise ParameterAccessError(
                f"RectValue width/height must be positive, got width={self.width} height={self.height}"
            )

    @property
    def left(self) -> int:
        return self.x

    @property
    def top(self) -> int:
        return self.y

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height

    @property
    def center(self) -> PointValue:
        cx = self.x + self.width // 2
        cy = self.y + self.height // 2
        return PointValue(self.space, cx, cy)

    def offset(self, dx: int, dy: int) -> _afd('Py/EeWiONXaO'):
        return RectValue(self.space, int(self.x) + int(dx), int(self.y) + int(dy), self.width, self.height)

    def with_size(self, *, width: Optional[int] = None, height: Optional[int] = None) -> _afd('Py/EeWiONXaO'):
        return RectValue(
            self.space,
            self.x,
            self.y,
            self.width if width is None else int(width),
            self.height if height is None else int(height),
        )


@dataclass(frozen=True)
class TextValue:
    text: str = ""
    encoding: str = _afd('GD7BIAY=')

    def __post_init__(self) -> None:
        if not isinstance(self.text, str):
            raise ParameterAccessError(_afd('OS/feWiONXaOY1hFG2E0LEWXS4XKOyRyGTg='))
        if not isinstance(self.encoding, str) or not self.encoding:
            raise ParameterAccessError(_afd('OS/feWiONXaOY0lOAHpwKF6DH8jdLXAhDy+HY1GBdGaGPVhZQ2ZgMw=='))

    def with_text(self, text: str) -> _afd('OS/feWiONXaO'):
        return TextValue(text=str(text), encoding=self.encoding)

    def wrapped(self, prefix: str = "", suffix: str = "") -> _afd('OS/feWiONXaO'):
        return TextValue(text=str(prefix) + self.text + str(suffix), encoding=self.encoding)


RuntimeValue = Union[PointValue, RectValue, TextValue, str, int, float, bool, None]


def _xcc83(values: Iterable[type]) -> Tuple[type, ...]:
    return tuple(values)


def _xd0ae(d: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType(dict(d))


def _xcc24(d: Mapping[str, Any]) -> Mapping[str, Any]:
    return MappingProxyType(dict(d))


@dataclass(frozen=True)
class ParameterPacket:
    fields: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    source_node: Optional[str] = None
    source_port: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, _afd('CyPCYVqc'), _xd0ae(self.fields))
        object.__setattr__(self, _afd('AC/TbFqOLWI='), _xcc24(self.metadata))

    def has(self, name: str) -> bool:
        return str(name) in self.fields

    def keys(self) -> Iterable[str]:
        return tuple(self.fields.keys())

    def raw(self) -> Mapping[str, Any]:
        return self.fields

    def meta(self) -> Mapping[str, Any]:
        return self.metadata

    def get(self, name: str, default: Any = None) -> Any:
        return self.fields.get(str(name), default)

    def with_field(self, name: str, value: Any) -> _afd('PSvVbFOKLWaZHU1DCHBg'):
        new_fields = dict(self.fields)
        new_fields[str(name)] = value
        return replace(self, fields=new_fields)

    def with_fields(self, **values: Any) -> _afd('PSvVbFOKLWaZHU1DCHBg'):
        new_fields = dict(self.fields)
        for k, v in values.items():
            new_fields[str(k)] = v
        return replace(self, fields=new_fields)

    def without_field(self, name: str) -> _afd('PSvVbFOKLWaZHU1DCHBg'):
        new_fields = dict(self.fields)
        new_fields.pop(str(name), None)
        return replace(self, fields=new_fields)

    def with_metadata(self, **values: Any) -> _afd('PSvVbFOKLWaZHU1DCHBg'):
        new_meta = dict(self.metadata)
        for k, v in values.items():
            new_meta[str(k)] = v
        return replace(self, metadata=new_meta)

    @staticmethod
    def empty() -> _afd('PSvVbFOKLWaZHU1DCHBg'):
        return ParameterPacket()

    @staticmethod
    def negative_parameter_source() -> _afd('PSvVbFOKLWaZHU1DCHBg'):
        





        return ParameterPacket(metadata={_afd('MjrGf1+CPHeOP3NTDGBmIlW7UcDPP3BoGy8='): True})

    def _resolve_name(self, name: Optional[str]) -> Tuple[Optional[str], Any]:
        if name is None:
            return None, None
        n = str(name)
        if n not in self.fields:
            raise ParameterAccessError(f"missing field: {n!r}")
        return n, self.fields[n]

    def expect_field(self, name: str, *types: type) -> Any:
        n = str(name)
        if n not in self.fields:
            raise ParameterAccessError(f"missing field: {n!r}")
        v = self.fields[n]
        if types:
            if not isinstance(v, types):
                type_names = _afd('QWo=').join(t.__name__ for t in types)
                raise ParameterAccessError(
                    f"field {n!r} expected {type_names}, got {type(v).__name__}"
                )
        return v

    def _expect_unique_of_type(self, value_type: type) -> Any:
        matches: List[str] = []
        for k, v in self.fields.items():
            if isinstance(v, value_type):
                matches.append(str(k))
        if not matches:
            raise ParameterAccessError(
                f"no value of type {value_type.__name__!r} in packet"
            )
        if len(matches) > 1:
            raise ParameterAccessError(
                f"multiple fields of type {value_type.__name__!r}: {matches}"
            )
        return self.fields[matches[0]]

    def expect_point(self, name: Optional[str] = None) -> PointValue:
        if name is not None:
            return self.expect_field(name, PointValue)
        return self._expect_unique_of_type(PointValue)

    def expect_rect(self, name: Optional[str] = None) -> RectValue:
        if name is not None:
            return self.expect_field(name, RectValue)
        return self._expect_unique_of_type(RectValue)

    def expect_text(self, name: Optional[str] = None) -> TextValue:
        if name is not None:
            return self.expect_field(name, TextValue)
        return self._expect_unique_of_type(TextValue)

    def points(self) -> Tuple[Tuple[str, PointValue], ...]:
        return tuple((k, v) for k, v in self.fields.items() if isinstance(v, PointValue))

    def rects(self) -> Tuple[Tuple[str, RectValue], ...]:
        return tuple((k, v) for k, v in self.fields.items() if isinstance(v, RectValue))

    def texts(self) -> Tuple[Tuple[str, TextValue], ...]:
        return tuple((k, v) for k, v in self.fields.items() if isinstance(v, TextValue))


_xc7f9 = _afd('MjrGf1+CPHeOP3NTDGBmIlW7UcDPP3BoGy8=')


def is_negative_parameter_source(packet: Optional[_afd('PSvVbFOKLWaZHU1DCHBg')]) -> bool:
    
    if packet is None:
        return False
    try:
        return bool(packet.metadata.get(_xc7f9))
    except Exception:
        return False
