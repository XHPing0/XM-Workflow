from __future__ import annotations
import base64 as _afb
_afk = b'\xb8HZ\x03\x97\xc2}/\xf7q^[.\x1a\xa1\xd8\x84>\x98Z.^F\x1f'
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
from typing import Any, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

from .errors import CompileIssue, SEVERITY_ERROR, SEVERITY_WARNING


class NodeType:
    START_STOP = '启停'
    RELAY = '中转'
    IMAGE = '图片'
    OCR = 'OCR'
    COLOR = '颜色'
    CHANGE = '变化'
    KEYBOARD = '键盘'
    MOUSE = '鼠标'
    DELAY = '延迟'
    RECORDING = '录制'
    SYSTEM = '系统'
    COMPOSITE = '组合'
    SEQUENCE = '顺序'

    _ALL: Tuple[str, ...] = (
        START_STOP,
        RELAY,
        IMAGE,
        OCR,
        COLOR,
        CHANGE,
        KEYBOARD,
        MOUSE,
        DELAY,
        RECORDING,
        SYSTEM,
        COMPOSITE,
        SEQUENCE,
    )

    @classmethod
    def all(cls) -> Tuple[str, ...]:
        return cls._ALL

    @classmethod
    def contains(cls, value: Any) -> bool:
        return str(value or "") in cls._ALL


@dataclass(frozen=True)
class NodeSpec:
    name: str
    inputs: Tuple[str, ...]
    outputs: Tuple[str, ...]
    allows_dynamic_inputs: bool = False
    allows_dynamic_outputs: bool = False
    dynamic_input_semantics: Tuple[str, ...] = ()
    dynamic_output_semantics: Tuple[str, ...] = ()


_x4860: Tuple[Tuple[str, Tuple[str, ...], Tuple[str, ...]], ...] = (
    (NodeType.START_STOP, (), ('启动',)),
    (NodeType.RELAY, ('参数',), ('参数',)),
    (NodeType.IMAGE, ('入口', '循环'), ('正则', '负则', '参数', '条件')),
    (NodeType.OCR, ('入口', '参数', '循环'), ('正则', '负则', '参数', '条件')),
    (NodeType.COLOR, ('入口', '循环'), ('正则', '负则', '条件')),
    (NodeType.CHANGE, ('入口', '循环'), ('正则', '负则', '条件')),
    (NodeType.KEYBOARD, ('入口', '参数', '条件', '循环'), ('出口',)),
    (NodeType.MOUSE, ('入口', '参数', '条件', '循环'), ('出口',)),
    (NodeType.DELAY, ('入口',), ('出口',)),
    (NodeType.RECORDING, ('入口', '条件', '循环'), ('出口',)),
    (NodeType.SYSTEM, ('入口', '条件'), ('出口',)),
    (NodeType.COMPOSITE, ('入口', '参数', '循环'), ('正则', '负则', '参数', '条件')),
    (NodeType.SEQUENCE, ('入口', '条件', '参数', '循环'), ('出口',)),
)


NODE_SPECS: 'dict[str, NodeSpec]' = {
    name: NodeSpec(
        name=name,
        inputs=tuple(inputs),
        outputs=tuple(outputs),
        allows_dynamic_inputs=name in (NodeType.COMPOSITE, NodeType.SEQUENCE),
        allows_dynamic_outputs=name == NodeType.COMPOSITE,
        dynamic_input_semantics=(
            ('参数',) if name == NodeType.COMPOSITE else ('参数', '条件')
        ),
        dynamic_output_semantics=('参数',) if name == NodeType.COMPOSITE else (),
    )
    for name, inputs, outputs in _x4860
}


class PortKind:
    CONTROL = 'control'
    DATA = 'data'
    CONDITION = 'condition'


_xab8e: 'dict[str, str]' = {
    '启动': PortKind.CONTROL,
    '入口': PortKind.CONTROL,
    '出口': PortKind.CONTROL,
    '正则': PortKind.CONTROL,
    '负则': PortKind.CONTROL,
    '参数': PortKind.DATA,
    '条件': PortKind.CONDITION,
    '循环': PortKind.CONTROL,
}


def strip_member_prefix(port_name: str) -> str:
    t = str(port_name or "").strip()
    if not t.startswith('#'):
        return t
    parts = t.split(None, 1)
    if len(parts) != 2:
        return t
    head = str(parts[0])[1:]
    if not head.isdigit():
        return t
    return str(parts[1]).strip()


def parse_member_index(port_name: str) -> Optional[int]:
    t = str(port_name or "").strip()
    if not t.startswith('#'):
        return None
    parts = t.split(None, 1)
    if len(parts) != 2:
        return None
    head = str(parts[0])[1:]
    if not head.isdigit():
        return None
    try:
        return int(head)
    except ValueError:
        return None


def port_kind_for(port_name: str) -> Optional[str]:
    base = strip_member_prefix(port_name)
    return _xab8e.get(base)


def port_is_dynamic_member(port_name: str) -> bool:
    t = str(port_name or "").strip()
    if not t.startswith('#'):
        return False
    parts = t.split(None, 1)
    if len(parts) != 2:
        return False
    head = str(parts[0])[1:]
    return head.isdigit()


def resolve_node_ports(node_type: str, params: Mapping[str, Any]) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    spec = NODE_SPECS.get(str(node_type or ""))
    if spec is None:
        return ((), ())
    inputs = list(spec.inputs)
    outputs = list(spec.outputs)
    if spec.name in (NodeType.COMPOSITE, NodeType.SEQUENCE):
        titles = list(params.get('成员', []) or [])
        allowed_in = set(spec.dynamic_input_semantics)
        dyn_in: List[str] = []
        for idx, title in enumerate(titles, start=1):
            ms = NODE_SPECS.get(str(title or ""))
            if ms is None:
                continue
            for raw in ms.inputs:
                nm = str(raw or "").strip()
                if not nm:
                    continue
                if strip_member_prefix(nm) not in allowed_in:
                    continue
                want = f"#{idx} {nm}"
                k = 2
                while want in dyn_in:
                    want = f"#{idx} {nm}{k}"
                    k += 1
                dyn_in.append(want)
        if not dyn_in:



            dyn_in = ['参数']
        if spec.name == NodeType.SEQUENCE:
            dyn_data = [x for x in dyn_in if strip_member_prefix(x) == '参数']
            dyn_cmd = [x for x in dyn_in if strip_member_prefix(x) == '条件']


            inputs = ['入口', '条件'] + dyn_data + dyn_cmd + ['循环']
        else:
            inputs = ['入口'] + dyn_in + ['循环']
        if spec.allows_dynamic_outputs:
            dyn_out: List[str] = []
            allowed_out = set(spec.dynamic_output_semantics)
            for idx, title in enumerate(titles, start=1):
                ms = NODE_SPECS.get(str(title or ""))
                if ms is None:
                    continue
                for raw in ms.outputs:
                    nm = str(raw or "").strip()
                    if not nm:
                        continue
                    if strip_member_prefix(nm) not in allowed_out:
                        continue
                    want = f"#{idx} {nm}"
                    k = 2
                    while want in dyn_out:
                        want = f"#{idx} {nm}{k}"
                        k += 1
                    dyn_out.append(want)
            if not dyn_out:
                dyn_out = ['参数']
            outputs = ['正则', '负则'] + dyn_out + ['条件']
        else:
            outputs = ['出口']
    return (tuple(inputs), tuple(outputs))


@dataclass(frozen=True)
class NodePlan:
    node_id: str
    card_id: str
    node_type: str
    display_name: str
    params: Mapping[str, Any]
    workflow_name: Optional[str] = None
    annotation: str = ""
    inputs: Tuple[str, ...] = ()
    outputs: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.params, MappingProxyType):
            object.__setattr__(self, 'params', MappingProxyType(dict(self.params)))


@dataclass(frozen=True)
class EdgePlan:
    source_node: str
    source_port: str
    target_node: str
    target_port: str
    kind: str
    member_index: Optional[int] = None
    edge_index: int = 0
    source_kind: Optional[str] = None
    target_kind: Optional[str] = None
    is_loop_back: bool = False




LoopEdgeKey = Tuple[str, str, str, str]


@dataclass(frozen=True)
class LoopSpec:
    





    head: str
    body_nodes: FrozenSet[str]
    settings: Mapping[str, Any]
    is_self: bool = False


def _x4435(mapping: Mapping[Tuple[str, str], Sequence[Tuple[str, str]]]) -> Mapping[Tuple[str, str], Tuple[Tuple[str, str], ...]]:
    return MappingProxyType(
        {k: tuple(v) for k, v in dict(mapping).items()}
    )


@dataclass(frozen=True)
class ExecutionPlan:
    script_name: str
    script_dir: str
    nodes: Mapping[str, NodePlan]
    start_node_id: Optional[str]
    control_edges: Tuple[EdgePlan, ...]
    data_edges: Tuple[EdgePlan, ...]
    condition_edges: Tuple[EdgePlan, ...]
    control_out: Mapping[Tuple[str, str], Tuple[Tuple[str, str], ...]]
    data_in: Mapping[Tuple[str, str], Tuple[Tuple[str, str], ...]]
    condition_in: Mapping[Tuple[str, str], Tuple[Tuple[str, str], ...]]
    warnings: Tuple[CompileIssue, ...]



    loop_body_edges: Mapping[str, Tuple[EdgePlan, ...]] = field(default_factory=dict)




    loop_specs: Mapping[LoopEdgeKey, LoopSpec] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.nodes, MappingProxyType):
            object.__setattr__(self, 'nodes', MappingProxyType(dict(self.nodes)))
        if not isinstance(self.control_out, MappingProxyType):
            object.__setattr__(self, 'control_out', _x4435(self.control_out))
        if not isinstance(self.data_in, MappingProxyType):
            object.__setattr__(self, 'data_in', _x4435(self.data_in))
        if not isinstance(self.condition_in, MappingProxyType):
            object.__setattr__(self, 'condition_in', _x4435(self.condition_in))
        if not isinstance(self.loop_body_edges, MappingProxyType):
            object.__setattr__(
                self, 'loop_body_edges',
                MappingProxyType({k: tuple(v) for k, v in dict(self.loop_body_edges).items()}))
        if not isinstance(self.loop_specs, MappingProxyType):
            object.__setattr__(
                self, 'loop_specs',
                MappingProxyType({
                    tuple(k): LoopSpec(
                        head=v.head,
                        body_nodes=frozenset(v.body_nodes),
                        settings=MappingProxyType(dict(v.settings)),
                        is_self=bool(v.is_self),
                    ) for k, v in dict(self.loop_specs).items()
                }))

    def node(self, node_id: str) -> Optional[NodePlan]:
        return self.nodes.get(str(node_id))

    def iter_nodes(self) -> Iterable[NodePlan]:
        return tuple(self.nodes.values())

    def edges_by_kind(self, kind: str) -> Tuple[EdgePlan, ...]:
        if kind == PortKind.CONTROL:
            return self.control_edges
        if kind == PortKind.DATA:
            return self.data_edges
        if kind == PortKind.CONDITION:
            return self.condition_edges
        return ()


def make_issue(code: str, message: str, *, node_id: Any = None, port_name: Any = None, edge_index: Any = None, severity: str = SEVERITY_ERROR) -> CompileIssue:
    return CompileIssue(
        code=str(code),
        message=str(message),
        severity=severity,
        node_id=None if node_id is None else str(node_id),
        port_name=None if port_name is None else str(port_name),
        edge_index=edge_index,
    )
