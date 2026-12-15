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
    START_STOP = _afd('Xdj15hZe')
    RELAY = _afd('XPD36ypu')
    IMAGE = _afd('XdPk5B5F')
    OCR = _afd('9wsI')
    COLOR = _afd('UerG6x5w')
    CHANGE = _afd('XcfC5htU')
    KEYBOARD = _afd('Udz05Axa')
    MOUSE = _afd('UfT65TdF')
    DELAY = _afd('XfPs6yhd')
    STABILITY = "稳定"
    SCENE = "场景"
    CALL = "调用"
    RETURN = "返回"
    PROGRESS = "进度"
    RECORDING = _afd('XfXP5h90')
    SYSTEM = _afd('X/vh5Cxd')
    COMPOSITE = _afd('X/Pe5gdK')
    SEQUENCE = _afd('Ueng5i1N')

    _ALL: Tuple[str, ...] = (
        START_STOP,
        RELAY,
        IMAGE,
        OCR,
        COLOR,
        CHANGE,
        KEYBOARD,
        MOUSE,
        DELAY, STABILITY, SCENE, CALL, RETURN, PROGRESS,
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
    (NodeType.START_STOP, (), (_afd('Xdj15h1q'),)),
    (NodeType.RELAY, (_afd('XcfY5QJy'),), (_afd('XcfY5QJy'),)),
    (NodeType.IMAGE, (_afd('Xc3/5hhh'), _afd('Xfbw5Blt')), (_afd('XuX55h9b'), _afd('UPzF5h9b'), _afd('XcfY5QJy'), _afd('XtX75yx0'))),
    (NodeType.OCR, (_afd('Xc3/5hhh'), _afd('XcfY5QJy'), _afd('Xfbw5Blt')), (_afd('XuX55h9b'), _afd('UPzF5h9b'), _afd('XcfY5QJy'), _afd('XtX75yx0'))),
    (NodeType.COLOR, (_afd('Xc3/5hhh'), _afd('Xfbw5Blt')), (_afd('XuX55h9b'), _afd('UPzF5h9b'), _afd('XtX75yx0'))),
    (NodeType.CHANGE, ("入口", "循环"), ("正则", "负则", "参数", "条件")),
    (NodeType.KEYBOARD, (_afd('Xc3/5hhh'), _afd('XcfY5QJy'), _afd('XtX75yx0'), _afd('Xfbw5Blt')), (_afd('Xc/g5hhh'),)),
    (NodeType.MOUSE, (_afd('Xc3/5hhh'), _afd('XcfY5QJy'), _afd('XtX75yx0'), _afd('Xfbw5Blt')), (_afd('Xc/g5hhh'),)),
    (NodeType.DELAY, (_afd('Xc3/5hhh'),), (_afd('Xc/g5hhh'),)),
    (NodeType.STABILITY, ("入口", "循环"), ("出口", "超时", "采集失败")),
    (NodeType.SCENE, ("入口", "循环"), ("未知画面", "超时", "采集失败")),
    (NodeType.CALL, ("入口","循环"), ("出口","失败","超时")),
    (NodeType.RETURN, ("入口",), ()),
    (NodeType.PROGRESS, ("入口","循环"), ("出口","未验证")),
    (NodeType.RECORDING, (_afd('Xc3/5hhh'), _afd('XtX75yx0'), _afd('Xfbw5Blt')), (_afd('Xc/g5hhh'),)),
    (NodeType.SYSTEM, (_afd('Xc3/5hhh'), _afd('XtX75yx0')), (_afd('Xc/g5hhh'),)),
    (NodeType.COMPOSITE, (_afd('Xc3/5hhh'), _afd('XcfY5QJy'), _afd('Xfbw5Blt')), (_afd('XuX55h9b'), _afd('UPzF5h9b'), _afd('XcfY5QJy'), _afd('XtX75yx0'))),
    (NodeType.SEQUENCE, (_afd('Xc3/5hhh'), _afd('XtX75yx0'), _afd('XcfY5QJy'), _afd('Xfbw5Blt')), (_afd('Xc/g5hhh'),)),
)


NODE_SPECS: _afd('3CE5d8yxCV3bURA0Sn/yqOFdxQ==') = {
    name: NodeSpec(
        name=name,
        inputs=tuple(inputs),
        outputs=tuple(outputs),
        allows_dynamic_inputs=name in (NodeType.COMPOSITE, NodeType.SEQUENCE),
        allows_dynamic_outputs=name == NodeType.COMPOSITE,
        dynamic_input_semantics=(
            (_afd('XcfY5QJy'),) if name == NodeType.COMPOSITE else (_afd('XcfY5QJy'), _afd('XtX75yx0'))
        ),
        dynamic_output_semantics=(_afd('XcfY5QJy'),) if name == NodeType.COMPOSITE else (),
    )
    for name, inputs, outputs in _x4860
}


class PortKind:
    CONTROL = _afd('2yc0d+WtEQ==')
    DATA = _afd('3CkuYg==')
    CONDITION = _afd('2yc0Z/62FECZ')


_xab8e: _afd('3CE5d8yxCV3bUS0vXEc=') = {
    _afd('Xdj15h1q'): PortKind.CONTROL,
    _afd('Xc3/5hhh'): PortKind.CONTROL,
    _afd('Xc/g5hhh'): PortKind.CONTROL,
    _afd('XuX55h9b'): PortKind.CONTROL,
    _afd('UPzF5h9b'): PortKind.CONTROL,
    _afd('XcfY5QJy'): PortKind.DATA,
    _afd('XtX75yx0'): PortKind.CONDITION,
    _afd('Xfbw5Blt'): PortKind.CONTROL,
    "失败": PortKind.CONTROL,
    "未验证": PortKind.CONTROL,
    "未知画面": PortKind.CONTROL,
    "超时": PortKind.CONTROL,
    "采集失败": PortKind.CONTROL,
}


def strip_member_prefix(port_name: str) -> str:
    t = str(port_name or "").strip()
    if not t.startswith(_afd('mw==')):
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
    if not t.startswith(_afd('mw==')):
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
    if base.startswith(("场景·","结果·")):
        return PortKind.CONTROL
    return _xab8e.get(base)


def port_is_dynamic_member(port_name: str) -> bool:
    t = str(port_name or "").strip()
    if not t.startswith(_afd('mw==')):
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
    if spec.name == NodeType.CALL:
        from .contracts import result_ports
        outputs = list(result_ports(params))
    if spec.name == NodeType.SCENE:
        from .scenes import ports
        outputs = list(ports(params))
    if spec.name in (NodeType.KEYBOARD, NodeType.MOUSE) and params.get("post_wait"):
        outputs += ["超时","采集失败"]
    if spec.name in (NodeType.COMPOSITE, NodeType.SEQUENCE):
        titles = list(params.get(_afd('XsDK5gZa'), []) or [])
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



            dyn_in = [_afd('XcfY5QJy')]
        if spec.name == NodeType.SEQUENCE:
            dyn_data = [x for x in dyn_in if strip_member_prefix(x) == _afd('XcfY5QJy')]
            dyn_cmd = [x for x in dyn_in if strip_member_prefix(x) == _afd('XtX75yx0')]


            inputs = [_afd('Xc3/5hhh'), _afd('XtX75yx0')] + dyn_data + dyn_cmd + [_afd('Xfbw5Blt')]
        else:
            inputs = [_afd('Xc3/5hhh')] + dyn_in + [_afd('Xfbw5Blt')]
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
                dyn_out = [_afd('XcfY5QJy')]
            outputs = [_afd('XuX55h9b'), _afd('UPzF5h9b')] + dyn_out + [_afd('XtX75yx0')]
        else:
            outputs = [_afd('Xc/g5hhh')]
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
            object.__setattr__(self, _afd('yCkoYvqx'), MappingProxyType(dict(self.params)))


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
    settings: Mapping[str, Any] = field(default_factory=dict)
    scene_refs: Mapping[str, Mapping] = field(default_factory=dict)
    workflow_id: str = ""
    revision: str = ""
    children: Mapping[str, Any] = field(default_factory=dict)
    checkpoints: Mapping[str, str] = field(default_factory=dict)
    monitor_refs: Mapping[str, tuple] = field(default_factory=dict)
    snapshot: Mapping[str, Any] = field(default_factory=dict, repr=False)
    depth: int = 0
    writes: bool = False

    loop_body_edges: Mapping[str, Tuple[EdgePlan, ...]] = field(default_factory=dict)




    loop_specs: Mapping[LoopEdgeKey, LoopSpec] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.nodes, MappingProxyType):
            object.__setattr__(self, _afd('1ic+ZuQ='), MappingProxyType(dict(self.nodes)))
        if not isinstance(self.control_out, MappingProxyType):
            object.__setattr__(self, _afd('2yc0d+WtEXCYBCo='), _x4435(self.control_out))
        if not isinstance(self.data_in, MappingProxyType):
            object.__setattr__(self, _afd('3CkuYsirEw=='), _x4435(self.data_in))
        if not isinstance(self.condition_in, MappingProxyType):
            object.__setattr__(self, _afd('2yc0Z/62FECZLjc1'), _x4435(self.condition_in))
        if not isinstance(self.loop_body_edges, MappingProxyType):
            object.__setattr__(
                self, _afd('1Cc1c8igEkuOLjs/SX/S'),
                MappingProxyType({k: tuple(v) for k, v in dict(self.loop_body_edges).items()}))
        if not isinstance(self.loop_specs, MappingProxyType):
            object.__setattr__(
                self, _afd('1Cc1c8ixDUqUAg=='),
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
