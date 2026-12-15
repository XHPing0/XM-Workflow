from __future__ import annotations
import base64 as _afb
_afk = b'+r.\x865\x88\xac\x99\xcej\\\xf5\x007\x83\x83\x95\x01\x99\x94\xfe\xaf\x05{'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping, Optional, Protocol, runtime_checkable

from ..cancellation import CancellationToken
from ..models import ExecutionPlan, NodePlan
from ..parameters import RuntimeContext
from ..services.base import RuntimeEnvironment
from ..values import ParameterPacket


@dataclass(frozen=True)
class NodeExecutionResult:
    control_ports: tuple[str, ...] = ()
    packets: Mapping[str, ParameterPacket] = field(default_factory=dict)
    matched: Optional[bool] = None
    skipped: bool = False
    details: Mapping[str, Any] = field(default_factory=dict)
    assignments: Mapping[str, Any] = field(default_factory=dict)
    cleared: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        packet_map = dict(self.packets)
        if any(not isinstance(v, ParameterPacket) for v in packet_map.values()):
            raise TypeError(_afd('WxNN7VD837m4CzCAZUSj7uBy7bScyiUrSgBP61D8yeueCz+eZUOj6vty7fWQzGAI'))
        object.__setattr__(self, _afd('SB1A8kfnwMa+BS6Bcw=='), tuple(str(v) for v in self.control_ports))
        object.__setattr__(self, _afd('WxNN7VD83w=='), MappingProxyType(packet_map))
        object.__setattr__(self, _afd('Txda51zk3w=='), MappingProxyType(dict(self.details)))


@dataclass(frozen=True)
class ExecutionRequest:
    plan: ExecutionPlan
    node: NodePlan
    context: RuntimeContext
    env: RuntimeEnvironment
    token: CancellationToken
    resolve_input: Callable[..., Optional[ParameterPacket]]
    evaluate_condition_port: Callable[..., tuple[bool, Optional[ParameterPacket]]]


    loop_deadline: Optional[float] = None


@runtime_checkable
class NodeExecutor(Protocol):
    def execute(self, request: ExecutionRequest) -> NodeExecutionResult:
        ...

    def evaluate_condition(self, request: ExecutionRequest) -> NodeExecutionResult:
        ...
