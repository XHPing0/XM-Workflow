from __future__ import annotations
import base64 as _afb
_afk = b'_\x1a\xd9W\xa3{\xa7HI\xe0\xf8\x98:P\x95\x08\x16\x7f\x06\xb6\xe0\xc8\x82\x94'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from collections import defaultdict
from copy import deepcopy
from dataclasses import replace
from types import MappingProxyType
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from .errors import CompileIssue, GraphCompileError, SEVERITY_ERROR, SEVERITY_WARNING
from .models import (
    EdgePlan,
    ExecutionPlan,
    LoopSpec,
    NodePlan,
    NodeType,
    NODE_SPECS,
    PortKind,
    make_issue,
    parse_member_index,
    port_kind_for,
    resolve_node_ports,
    strip_member_prefix,
)
from .parameters import validate_relay_params


def _xdea7(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return str(raw)
    s = str(raw)
    if not s.strip():
        return None
    return s


def _x2584(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _x88b2(value: Any) -> Optional[Mapping[str, Any]]:
    if value is None:
        return None
    if isinstance(value, Mapping):
        return dict(value)
    return None


def _x8487(params: Any) -> Mapping[str, Any]:
    if params is None:
        return {}
    if isinstance(params, Mapping):
        return MappingProxyType(deepcopy(dict(params)))
    return {}


def _x8f9a(raw_nodes: Any) -> List[Mapping[str, Any]]:
    if raw_nodes is None:
        return []
    out: List[Mapping[str, Any]] = []
    if not isinstance(raw_nodes, Iterable) or isinstance(raw_nodes, (str, bytes)):
        return []
    for entry in raw_nodes:
        if isinstance(entry, Mapping):
            out.append(entry)
    return out


def _x090d(raw_edges: Any) -> List[Tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]]:
    
    if raw_edges is None:
        return []
    out: List[Tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]] = []
    if not isinstance(raw_edges, Iterable) or isinstance(raw_edges, (str, bytes)):
        return []
    for entry in raw_edges:
        if not isinstance(entry, Mapping):
            continue
        frm = entry.get(_afd('OWi2Og==')) if _afd('OWi2Og==') in entry else None
        to = entry.get(_afd('K3U=')) if _afd('K3U=') in entry else None
        if not isinstance(frm, Mapping) or not isinstance(to, Mapping):
            frm = entry.get(_afd('LHWsJcAe'), frm) if isinstance(frm, Mapping) else entry.get(_afd('LHWsJcAe'))
            to = entry.get(_afd('K3urMMYP'), to) if isinstance(to, Mapping) else entry.get(_afd('K3urMMYP'))
        if not isinstance(frm, Mapping) or not isinstance(to, Mapping):
            continue
        eparams = entry.get(_afd('L3urNs4I'))
        if not isinstance(eparams, Mapping):
            eparams = {}
        out.append((frm, to, eparams))
    return out


def _x1d2e(source_kind: Optional[str], target_kind: Optional[str]) -> Optional[str]:
    if source_kind == PortKind.CONTROL and target_kind == PortKind.CONTROL:
        return PortKind.CONTROL
    if source_kind == PortKind.DATA and target_kind == PortKind.DATA:
        return PortKind.DATA
    if source_kind == PortKind.CONDITION and target_kind == PortKind.CONDITION:
        return PortKind.CONDITION
    return None


def _xff49(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return value == value and value not in (float(_afd('NnS/')), float(_afd('cnO3MQ==')))
    return False


def _x8b6f(
    value: Any,
    *,
    field_name: str,
    issues: List[CompileIssue],
    node_id: str,
) -> None:
    if isinstance(value, bool):
        issues.append(make_issue(
            _afd('NnSvNs8SwxcgjozHSjHnaXs='),
            f"node {node_id!r}: {field_name!r} must be int, got bool {value!r}",
            node_id=node_id,
        ))
        return
    if isinstance(value, float) and (value != value or value in (float(_afd('NnS/')), float(_afd('cnO3MQ==')))):
        issues.append(make_issue(
            _afd('NnSvNs8SwxcgjozHSjHnaXs='),
            f"node {node_id!r}: {field_name!r} must be finite, got {value!r}",
            node_id=node_id,
        ))
        return
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not value.is_integer():
            issues.append(make_issue(
                _afd('NnSvNs8SwxcgjozHSjHnaXs='),
                f"node {node_id!r}: {field_name!r} must be int, got {value!r}",
                node_id=node_id,
            ))
            return
        issues.append(make_issue(
            _afd('NnSvNs8SwxcgjozHSjHnaXs='),
            f"node {node_id!r}: {field_name!r} must be a non-negative int, got {value!r}",
            node_id=node_id,
        ))
        return
    issues.append(make_issue(
        _afd('NnSvNs8SwxcgjozHSjHnaXs='),
        f"node {node_id!r}: {field_name!r} must be int, got {value!r}",
        node_id=node_id,
    ))


def _xe015(value: Any, *, field_name: str, issues: List[CompileIssue], node_id: str) -> bool:
    if value is None or value == "":
        return False
    if isinstance(value, bool):
        _x8b6f(value, field_name=field_name, issues=issues, node_id=node_id)
        return False
    if isinstance(value, int):
        if value < 0:
            issues.append(make_issue(
                _afd('NnSvNs8SwxcgjozHSjHnaXs='),
                f"node {node_id!r}: {field_name!r} must be non-negative, got {value!r}",
                node_id=node_id,
            ))
            return False
        return True
    if isinstance(value, float):
        if value != value or value in (float(_afd('NnS/')), float(_afd('cnO3MQ=='))) or not value.is_integer():
            _x8b6f(value, field_name=field_name, issues=issues, node_id=node_id)
            return False
        as_int = int(value)
        if as_int < 0:
            issues.append(make_issue(
                _afd('NnSvNs8SwxcgjozHSjHnaXs='),
                f"node {node_id!r}: {field_name!r} must be non-negative, got {value!r}",
                node_id=node_id,
            ))
            return False
        return True
    s = str(value).strip()
    if not s:
        return False
    try:
        parsed = int(s)
        if parsed < 0:
            issues.append(make_issue(
                _afd('NnSvNs8SwxcgjozHSjHnaXs='),
                f"node {node_id!r}: {field_name!r} must be non-negative, got {parsed!r}",
                node_id=node_id,
            ))
            return False
        return True
    except ValueError:
        try:
            parsed_float = float(s)
        except ValueError:
            issues.append(make_issue(
                _afd('NnSvNs8SwxcgjozHSjHnaXs='),
                f"node {node_id!r}: {field_name!r} must be int, got {value!r}",
                node_id=node_id,
            ))
            return False
        _x8b6f(parsed_float, field_name=field_name, issues=issues, node_id=node_id)
        return False


def _x8319(node: NodePlan, issues: List[CompileIssue]) -> Tuple[List[str], List[Mapping[str, Any]]]:
    members = node.params.get(_afd('uZJJsjLj'), []) or []
    settings = node.params.get(_afd('uZJJsjLjT+b3B0U2'), []) or []
    if not isinstance(members, list):
        issues.append(make_issue(
            _afd('NnSvNs8SwxckhZX6XyLm'),
            f"node {node.node_id!r}: '成员' must be a list",
            node_id=node.node_id,
        ))
        return [], []
    if not isinstance(settings, list):
        issues.append(make_issue(
            _afd('NnSvNs8SwxckhZX6XyLKe3MLct+Or/E='),
            f"node {node.node_id!r}: '成员设置' must be a list",
            node_id=node.node_id,
        ))
        return [], []
    if not members:
        issues.append(make_issue(
            _afd('OnepI9okyi0kgp3qSQ=='),
            f"node {node.node_id!r}: '成员' must contain at least one member",
            node_id=node.node_id,
        ))
        return [], []
    if len(members) != len(settings):
        issues.append(make_issue(
            _afd('Mn+0NcYJ+CQsjp/sUg/4YWUSZ8KDoA=='),
            f"node {node.node_id!r}: '成员'(len={len(members)}) and '成员设置'(len={len(settings)}) must have same length",
            node_id=node.node_id,
        ))
    cleaned_members: List[str] = []
    cleaned_settings: List[Mapping[str, Any]] = []
    for idx, m in enumerate(members, start=1):
        if not isinstance(m, str) or not m.strip():
            issues.append(make_issue(
                _afd('NnSvNs8SwxckhZX6XyLKfH8LatM='),
                f"node {node.node_id!r}: 成员[{idx}] must be non-empty string",
                node_id=node.node_id,
            ))
            continue
        cleaned_members.append(m)
        if not NodeType.contains(m):
            issues.append(make_issue(
                _afd('KnSyOcwMyRckhZX6XyLKfG8PYw=='),
                f"node {node.node_id!r}: 成员[{idx}] type {m!r} is unknown",
                node_id=node.node_id,
            ))
        if idx - 1 < len(settings) and isinstance(settings[idx - 1], Mapping):
            cleaned_settings.append(dict(settings[idx - 1]))
        else:
            cleaned_settings.append({})
            if idx - 1 < len(settings):
                issues.append(make_issue(
                    _afd('NnSvNs8SwxckhZX6XyLKe3MLct+Or/HLOnStJdo='),
                    f"node {node.node_id!r}: 成员设置[{idx}] must be a mapping",
                    node_id=node.node_id,
                ))
    return cleaned_members, cleaned_settings


def _xd651(inputs: Sequence[str]) -> List[str]:
    return [p for p in inputs if port_kind_for(p) == PortKind.DATA]


def _x8cdd(inputs: Sequence[str]) -> List[str]:
    return [p for p in inputs if port_kind_for(p) == PortKind.CONDITION]


def _xdbea(cfg: Any) -> bool:
    
    try:
        if not isinstance(cfg, Mapping):
            return False
        mode = str(cfg.get(_afd('uYxgsh/0')) or "")
        value = cfg.get(_afd('uppl'))
        if mode not in (_afd('ubZ4sTbL'), _afd('uY1vvjbE')):
            return False
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        return float(value) > 0
    except Exception:
        return False


def _x93c5(plan: Optional[NodePlan]) -> bool:
    
    if plan is None:
        return False
    return _xdbea((plan.params or {}).get(_afd('uqRzsC3UT+b3B0U2')))


def _x9533(node_ids: Iterable[str], edges: Sequence[Tuple[str, str, Any]]) -> List[List[str]]:
    WHITE, GRAY, BLACK = 0, 1, 2
    nodes = list(node_ids)
    color = {n: WHITE for n in nodes}
    stack: List[str] = []
    cycles: List[List[str]] = []

    def dfs(node: str) -> None:
        if color[node] == GRAY:
            try:
                idx = stack.index(node)
            except ValueError:
                idx = 0
            cycles.append(stack[idx:] + [node])
            return
        if color[node] == BLACK:
            return
        color[node] = GRAY
        stack.append(node)
        for s, t, _ in edges:
            if s == node:
                if t not in color:
                    color[t] = WHITE
                    nodes.append(t)
                dfs(t)
        stack.pop()
        color[node] = BLACK

    for n in nodes:
        if color[n] == WHITE:
            dfs(n)
    return cycles


def _x079f(
    node_path: Sequence[str],
    edges: Sequence[EdgePlan],
) -> List[EdgePlan]:
    if len(node_path) < 2:
        return []
    pairs = set()
    for i in range(len(node_path) - 1):
        pairs.add((node_path[i], node_path[i + 1]))
    matched: List[EdgePlan] = []
    for e in edges:
        if (e.source_node, e.target_node) in pairs or (
            e.target_node,
            e.source_node,
        ) in pairs:
            matched.append(e)
    return matched


def _xfc8c(
    node_path: Sequence[str],
    id_to_plan: Mapping[str, NodePlan],
    edges: Sequence[EdgePlan],
) -> str:
    parts: List[str] = []
    for idx, nid in enumerate(node_path):
        plan = id_to_plan.get(nid)
        if plan is None:
            label = nid
        else:
            disp = str(plan.display_name or "").strip()
            card = str(plan.card_id or "").strip()
            label = f"{plan.node_type}({disp or nid}{('#' + card) if card else ''})"
        parts.append(label)
        if idx < len(node_path) - 1:
            next_id = node_path[idx + 1]
            matched: Optional[EdgePlan] = None
            for e in edges:
                if (
                    e.source_node == nid
                    and e.target_node == next_id
                ) or (
                    e.source_node == next_id
                    and e.target_node == nid
                ):
                    matched = e
                    break
            if matched is not None:
                if matched.source_node == nid and matched.target_node == next_id:
                    parts.append(f"  --[{matched.source_port}->{matched.target_port}]-->  ")
                else:
                    parts.append(f"  --[{matched.target_port}<-{matched.source_port}]-->  ")
            else:
                parts.append(_afd('fzr0ep1bhw=='))
    return "".join(parts)


_x14d8: Tuple[str, ...] = (NodeType.COLOR, NodeType.IMAGE, NodeType.OCR, NodeType.CHANGE)
_x4e56: Tuple[str, ...] = (NodeType.KEYBOARD, NodeType.MOUSE, NodeType.DELAY, NodeType.SYSTEM)


def _x1903(
    node: NodePlan,
    ntype: str,
    cleaned_members: Sequence[str],
    issues: List[CompileIssue],
) -> None:
    allowed: Optional[Tuple[str, ...]]
    if ntype == NodeType.COMPOSITE:
        allowed = _x14d8
    elif ntype == NodeType.SEQUENCE:
        allowed = _x4e56
    else:
        return
    for idx, title in enumerate(cleaned_members, start=1):
        if not NodeType.contains(title):
            continue
        if title not in allowed:
            issues.append(make_issue(
                _afd('NnSvNs8SwxckhZX6XyLKfG8PY+mGp/DLPHW3I8ISyS07'),
                f"node {node.node_id!r}: {ntype} member [{idx}] {title!r} is not allowed (allowed: {list(allowed)})",
                node_id=node.node_id,
            ))


def _xf2c8(
    node: NodePlan,
    inputs: Sequence[str],
    outputs: Sequence[str],
    issues: List[CompileIssue],
) -> None:
    params = node.params
    ntype = node.node_type
    if ntype == NodeType.DELAY:
        mode = _x2584(params.get(_afd('uqFvvxzkQeDoBUQX'), _afd('uoFjsg3hQvP/CEcH'))) or _afd('uoFjsg3hQvP/CEcH')
        if mode == _afd('uoFjsg3hQvP/CEcH'):
            _xe015(params.get(_afd('uY1vvjbE'), 0), field_name=_afd('uY1vvjbE'), issues=issues, node_id=node.node_id)
        elif mode == _afd('toBWsT/BQvP/CEcH'):
            if _xe015(params.get(_afd('uZBPsinTQdTJBUgX39Ap'), 0), field_name=_afd('uZBPsinTQdTJBUgX39Ap'), issues=issues, node_id=node.node_id):
                if _xe015(params.get(_afd('uZBPsinTQdTJBVw/39Ap'), 0), field_name=_afd('uZBPsinTQdTJBVw/39Ap'), issues=issues, node_id=node.node_id):
                    raw_min = params.get(_afd('uZBPsinTQdTJBUgX39Ap'), 0)
                    raw_max = params.get(_afd('uZBPsinTQdTJBVw/39Ap'), 0)
                    if _xff49(raw_min) and _xff49(raw_max):
                        try:
                            mn = int(float(raw_min))
                            mx = int(float(raw_max))
                            if mn > mx:
                                issues.append(make_issue(
                                    _afd('NnSvNs8Swxc7gZb8VT3KbHMTZ8+/uuP6OH8='),
                                    f"node {node.node_id!r}: 抖动最小值({mn}) must be <= 抖动最大值({mx})",
                                    node_id=node.node_id,
                                ))
                        except (TypeError, ValueError):
                            pass
        else:
            issues.append(make_issue(
                _afd('NnSvNs8SwxcthZT5Qw/4Z3Ia'),
                f"node {node.node_id!r}: unknown 延迟模式 {mode!r}",
                node_id=node.node_id,
            ))
    if ntype == NodeType.RELAY:
        try:
            validate_relay_params(params)
        except Exception as exc:
            issues.append(make_issue(
                _afd('NnSvNs8Swxc7hZT5Qw/laWQea8U='),
                f"node {node.node_id!r}: {exc}",
                node_id=node.node_id,
            ))
    if ntype in (NodeType.COMPOSITE, NodeType.SEQUENCE):
        cleaned_members, _settings = _x8319(node, issues)
        if not NodeType.contains(ntype):
            return
        _x1903(node, ntype, cleaned_members, issues)
        if ntype == NodeType.COMPOSITE and cleaned_members:
            from .combination import validate
            try:
                validate(params, len(cleaned_members))
            except ValueError as exc:
                issues.append(make_issue("invalid_combination", f"节点 {node.node_id} 组合参数 {exc}",
                                         node_id=node.node_id))
        allowed_out = NODE_SPECS[ntype].dynamic_output_semantics
        for idx, title in enumerate(cleaned_members, start=1):
            if not NodeType.contains(title):
                continue
            ms = NODE_SPECS[title]
            spec_inputs = ms.inputs
            spec_outputs = ms.outputs
            if ntype == NodeType.COMPOSITE:
                for port in spec_inputs:
                    if strip_member_prefix(port) not in (_afd('upVbsTbL'),):
                        continue
                    pass
                for port in spec_outputs:
                    if strip_member_prefix(port) not in allowed_out:
                        continue
                    pass
            else:
                for port in spec_inputs:
                    if strip_member_prefix(port) not in (_afd('upVbsTbL'), _afd('uYd4sxjN')):
                        continue
                    pass
            _ = spec_outputs
    if params.get(_afd('u6dmsDfTQ/TpBX09398X7oPP'), False):
        data_in_ports = _xd651(inputs)
        if data_in_ports:
            for port in data_in_ports:
                pass
        else:
            issues.append(make_issue(
                _afd('Kmm8JPwLxjoojafvUyT9Z2MLWcaPuvY='),
                f"node {node.node_id!r}: 使用传入参数=True but no 参数 input port",
                node_id=node.node_id,
            ))


def compile_workflow(
    snapshot: Any,
    script_name: str,
    script_dir: str = "",
    *, _project=None, _chain=(), _revision=""
) -> ExecutionPlan:
    if not isinstance(snapshot, Mapping):
        raise GraphCompileError([
            make_issue(_afd('NnSvNs8Swxc6jpnoSTj6fA=='), _afd('LHS4J9ATyDxpjY3rTnD3bTYeJtuBuPL9MX0=')),
        ])
    issues: List[CompileIssue] = []
    name = _x2584(script_name) or _afd('uYZzsjLGQtjEBU893u0J7qP+')
    directory = _x2584(script_dir)

    raw_nodes = _x8f9a(snapshot.get(_afd('MXW9MtA=')))
    raw_edges = _x090d(snapshot.get(_afd('On6+MtA=')))

    node_dict: _afd('O3O6I/gI0zplwJzxWSTOe2INKpahpvvJAg==') = {}
    duplicates: List[Any] = []
    for raw in raw_nodes:
        nid = _xdea7(raw.get(_afd('Nn4=')))
        if nid is None:
            issues.append(make_issue(
                _afd('NnSvNs8Swxcnj5z9ZTnx'),
                _afd('MXW9MoMWzjs6iZb/GiPhen8RYZaJrA=='),
            ))
            continue
        if nid in node_dict:
            duplicates.append(nid)
            continue
        node_dict[nid] = dict(raw)
    for dup in duplicates:
        issues.append(make_issue(
            _afd('O2+pO8oYxjwsv5b3XjXKYXI='),
            f"duplicate node id: {dup!r}",
            node_id=dup,
        ))

    from . import capture_profile
    capture_settings = snapshot.get("settings",{})
    if not isinstance(capture_settings,Mapping):
        capture_settings = {}
    if "capture_default" in capture_settings:
        try:
            capture_profile.normalize(capture_settings["capture_default"])
        except ValueError as exc:
            issues.append(make_issue("invalid_capture",str(exc)))
    id_to_plan: 'dict[str, NodePlan]' = {}
    used_types: _afd('O3O6I/gI0zplwIvsSA0=') = {}
    for nid, raw in node_dict.items():
        ntype = _x2584(raw.get(_afd('K2OpMg==')))
        if not ntype:
            issues.append(make_issue(
                _afd('MnOqJMoVwBcnj5z9ZSTseHM='),
                f"node {nid!r}: missing type",
                node_id=nid,
            ))
            continue
        if not NodeType.contains(ntype):
            issues.append(make_issue(
                _afd('KnSyOcwMyRcnj5z9ZSTseHM='),
                f"node {nid!r}: unknown type {ntype!r}",
                node_id=nid,
            ))
            continue
        if ntype in used_types and used_types[ntype] is not None:
            used_types[ntype] = _afd('O2+pO8oYxjws')
        else:
            used_types[ntype] = nid
        params = _x8487(raw.get("params"))
        try:
            effective = capture_profile.resolve(ntype, params, capture_settings)
            if effective is not params:
                params = _x8487(effective)
        except ValueError as exc:
            issues.append(make_issue("invalid_capture", f"卡片 {nid} · {exc}", node_id=nid))
        inputs, outputs = resolve_node_ports(ntype, dict(params))
        plan = NodePlan(
            node_id=nid,
            card_id=_x2584(raw.get(_afd('PHurM/wSww=='))) or "",
            node_type=ntype,
            display_name=_x2584(raw.get(_afd('O3OqJ88a3hcngZX9'))),
            params=params,
            workflow_name=_x2584(raw.get(_afd('KHWrPMUXyD8='))) or None,
            annotation=_x2584(raw.get(_afd('PnS3ONca0yEmjg=='))),
            inputs=inputs,
            outputs=outputs,
        )
        id_to_plan[nid] = plan

    start_ids = [p.node_id for p in id_to_plan.values() if p.node_type == NodeType.START_STOP]
    if len(start_ids) == 0:
        issues.append(make_issue(
            _afd('MnOqJMoVwBc6lJnqTg/7Z3Ia'),
            _afd('KHWrPMUXyD9pjY3rTnD2Z3gLZ9+O6OfsPnmtO9pbyCYswB0IlbUUlDYRadKF6Kr6MHS8d8UU0iYtyQ=='),
        ))
    elif len(start_ids) > 1:
        for sid in start_ids:
            issues.append(make_issue(
                _afd('Mm+1I8oLyy0Wk4z5SCTKZnkbY8U='),
                f"multiple 启停 nodes found ({start_ids!r})",
                node_id=sid,
            ))

    all_edges_raw: List[Tuple[int, Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]] = []
    for idx, (frm, to, eparams) in enumerate(raw_edges):
        all_edges_raw.append((idx, frm, to, eparams))

    control_edges: List[EdgePlan] = []
    data_edges: List[EdgePlan] = []
    condition_edges: List[EdgePlan] = []
    control_out_map: _afd('O3O6I/gv0jglhaPrTiK5KGULdOvM6M79LG6CA9YLyy0Sk4zqFnDmfGQiW+s=') = defaultdict(list)
    data_in_map: _afd('O3O6I/gv0jglhaPrTiK5KGULdOvM6M79LG6CA9YLyy0Sk4zqFnDmfGQiW+s=') = defaultdict(list)
    condition_in_map: _afd('O3O6I/gv0jglhaPrTiK5KGULdOvM6M79LG6CA9YLyy0Sk4zqFnDmfGQiW+s=') = defaultdict(list)

    seen_edge_signatures: _afd('LH+tDPcO1yQsu4vsSHy1e2INKpaTvPC4f2mtJf4m') = set()
    duplicate_count: Dict[Tuple[str, str, str, str], int] = {}


    edge_params_by_sig: Dict[Tuple[str, str, str, str], Mapping[str, Any]] = {}

    for edge_idx, frm, to, eparams in all_edges_raw:
        src_id = _xdea7(frm.get(_afd('MXW9Mg==')))
        src_port = _x2584(frm.get(_afd('L3WrIw==')))
        tgt_id = _xdea7(to.get(_afd('MXW9Mg==')))
        tgt_port = _x2584(to.get(_afd('L3WrIw==')))
        if not src_id or not tgt_id or not src_port or not tgt_port:
            issues.append(make_issue(
                _afd('Mnu1McwJyi0tv538XTU='),
                f"edge[{edge_idx}] missing endpoint or port",
                edge_index=edge_idx,
            ))
            continue
        signature = (src_id, src_port, tgt_id, tgt_port)
        duplicate_count[signature] = duplicate_count.get(signature, 0) + 1
        if signature in seen_edge_signatures:
            if duplicate_count[signature] == 2:
                issues.append(make_issue(
                    _afd('O2+pO8oYxjwsv538XTU='),
                    f"edge[{edge_idx}] duplicates ({src_id!r}, {src_port!r}) -> ({tgt_id!r}, {tgt_port!r})",
                    node_id=tgt_id,
                    port_name=tgt_port,
                    edge_index=edge_idx,
                    severity=SEVERITY_WARNING,
                ))
            continue
        seen_edge_signatures.add(signature)

        src_plan = id_to_plan.get(src_id)
        tgt_plan = id_to_plan.get(tgt_id)
        if src_plan is None:
            issues.append(make_issue(
                _afd('KnSyOcwMyRc6j43qWTXKZnkbYw=='),
                f"edge[{edge_idx}]: source node {src_id!r} does not exist",
                edge_index=edge_idx,
            ))
            continue
        if tgt_plan is None:
            issues.append(make_issue(
                _afd('KnSyOcwMyRc9gYr/XyTKZnkbYw=='),
                f"edge[{edge_idx}]: target node {tgt_id!r} does not exist",
                edge_index=edge_idx,
            ))
            continue
        if src_port not in src_plan.outputs:
            issues.append(make_issue(
                _afd('KnSyOcwMyRc6j43qWTXKeHkNcg=='),
                f"edge[{edge_idx}]: source port {src_port!r} not in node {src_id!r} outputs {list(src_plan.outputs)!r}",
                node_id=src_id,
                port_name=src_port,
                edge_index=edge_idx,
            ))
            continue
        if tgt_port not in tgt_plan.inputs:
            issues.append(make_issue(
                _afd('KnSyOcwMyRc9gYr/XyTKeHkNcg=='),
                f"edge[{edge_idx}]: target port {tgt_port!r} not in node {tgt_id!r} inputs {list(tgt_plan.inputs)!r}",
                node_id=tgt_id,
                port_name=tgt_port,
                edge_index=edge_idx,
            ))
            continue
        src_kind = port_kind_for(src_port)
        tgt_kind = port_kind_for(tgt_port)
        kind = _x1d2e(src_kind, tgt_kind)
        if kind is None:
            issues.append(make_issue(
                _afd('L3WrI/wSySsmjYj5Tjn3ZHM='),
                f"edge[{edge_idx}]: port kinds incompatible (src={src_kind!r}, tgt={tgt_kind!r})",
                edge_index=edge_idx,
            ))
            continue
        member_index = parse_member_index(src_port) or parse_member_index(tgt_port)
        edge = EdgePlan(
            source_node=src_id,
            source_port=src_port,
            target_node=tgt_id,
            target_port=tgt_port,
            kind=kind,
            member_index=member_index,
            edge_index=edge_idx,
            source_kind=src_kind,
            target_kind=tgt_kind,
        )
        if kind == PortKind.CONTROL:
            control_edges.append(edge)
            control_out_map[(src_id, src_port)].append((tgt_id, tgt_port))
            if eparams:
                edge_params_by_sig[signature] = dict(eparams)
        elif kind == PortKind.DATA:
            data_edges.append(edge)
            data_in_map[(tgt_id, tgt_port)].append((src_id, src_port))
        else:
            condition_edges.append(edge)
            # 一张识别卡只登记一次。旧写法这里连写了两遍 append —— 于是每个挂了
            # 条件边的节点, 每次判断都会把同一个识别卡**并行跑两遍**: 两倍抓图、
            # 两倍匹配、两倍 CPU, 还会让两个线程同时抢前台抓图。现场表现就是
            # "脚本反应慢、识别偶尔失败"。见 tools/activation_flood_check.py。
            condition_in_map[(tgt_id, tgt_port)].append((src_id, src_port))

    from . import dependencies
    from .project import resolve_scenes, fingerprint
    project_settings = snapshot.get("settings",{})
    if not isinstance(project_settings, Mapping):
        project_settings = {}
        issues.append(make_issue("invalid_settings","工作流设置应是对象"))
    scene_refs, deps = {},{}
    lineage = ()
    try:
        current_project,lineage = dependencies.environment(snapshot,name,directory,project_settings,_project,_chain)
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        issues.append(make_issue("invalid_dependency",str(exc)))
    if lineage:
        try:
            scene_refs = resolve_scenes(project_settings,id_to_plan,directory,current_project)
        except (ValueError,TypeError) as exc:
            issues.append(make_issue("invalid_scene",str(exc)))

    if id_to_plan:
        for nid, plan in id_to_plan.items():
            _xf2c8(plan, plan.inputs, plan.outputs, issues)
            from .stability import validate_node
            try:
                validate_node(plan.node_type, plan.params, id_to_plan)
                if plan.node_type == NodeType.SEQUENCE:
                    for member, options in zip(plan.params.get("成员", []), plan.params.get("成员设置", [])):
                        if isinstance(options, dict):
                            validate_node(member, options, id_to_plan)
            except ValueError as exc:
                issues.append(make_issue("invalid_stability", f"节点 {nid} 等待画面稳定参数 {exc}", node_id=nid))

        for plan in id_to_plan.values():
            nid = plan.node_id
            uses_param = bool(plan.params.get(_afd('u6dmsDfTQ/TpBX09398X7oPP'), False))
            for port in _xd651(plan.inputs):
                inc = data_in_map.get((nid, port), [])
                if uses_param and not inc:
                    issues.append(make_issue(
                        _afd('MnOqJMoVwBc5gYr5Vw/wbHEa'),
                        f"node {nid!r} declares 使用传入参数=True but has no 数据 edge into {port!r}",
                        node_id=nid,
                        port_name=port,
                    ))
                if len(inc) > 1:
                    issues.append(make_issue(
                        _afd('Mm+1I8ok1Cc8kpv9ZTT0fHc='),
                        f"node {nid!r} input port {port!r} has {len(inc)} 数据 sources (max 1)",
                        node_id=nid,
                        port_name=port,
                    ))

        member_param_checks: Dict[Tuple[str, str, int], List[EdgePlan]] = defaultdict(list)
        for plan in id_to_plan.values():
            if plan.node_type in (NodeType.COMPOSITE, NodeType.SEQUENCE):
                members = plan.params.get(_afd('uZJJsjLj'), []) or []
                settings = plan.params.get(_afd('uZJJsjLjT+b3B0U2'), []) or []
                for idx, entry in enumerate(settings or [], start=1):
                    if not isinstance(entry, Mapping):
                        continue
                    if not bool(entry.get(_afd('u6dmsDfTQ/TpBX09398X7oPP'), False)):
                        continue
                    if idx - 1 >= len(members) or not members[idx - 1]:
                        continue
                    member_port = f"#{idx} 参数"
                    for e in data_edges:
                        if e.target_node == plan.node_id and e.target_port == member_port:
                            member_param_checks[(plan.node_id, member_port, idx)].append(e)
                    if (plan.node_id, member_port, idx) not in member_param_checks:
                        issues.append(make_issue(
                            _afd('MnOqJMoVwBc5gYr5Vw/wbHEa'),
                            f"node {plan.node_id!r} member 设置[{idx}] 使用传入参数=True but no 数据 edge into {member_port!r}",
                            node_id=plan.node_id,
                            port_name=member_port,
                        ))








    for ce in control_edges:
        if ce.target_port != _afd('uqRzsC3U'):
            continue
        src_plan = id_to_plan.get(ce.source_node)
        tgt_plan = id_to_plan.get(ce.target_node)
        if src_plan is not None and port_kind_for(ce.source_port) != PortKind.CONTROL:
            issues.append(make_issue(
                _afd('M3W2J/wLyDo9v5r5Xg/mZ2MNZdM='),
                f"edge[{ce.edge_index}]: 「循环」端口只能连接控制类出口（出口/正则/负则）",
                node_id=ce.source_node,
                port_name=ce.source_port,
                edge_index=ce.edge_index,
            ))
            continue
        if ce.source_node != ce.target_node:
            continue
        _ekey = (ce.source_node, ce.source_port, ce.target_node, ce.target_port)
        _edge_ok = _xdbea(
            (edge_params_by_sig.get(_ekey) or {}).get(_afd('uqRzsC3UT+b3B0U2')))
        if src_plan is not None and not _edge_ok and not _x93c5(src_plan):
            issues.append(make_issue(
                _afd('M3W2J/wIwjw9iZb/SQ/4YWUMb9iH'),
                f"node {ce.source_node!r}: 自循环缺少循环设置（次数/时长）, 将按单次执行",
                node_id=ce.source_node,
                severity=SEVERITY_WARNING,
            ))

    control_set = {e.source_node for e in control_edges} | {e.target_node for e in control_edges}
    data_set = {e.source_node for e in data_edges} | {e.target_node for e in data_edges}

    loopback_signatures: set[Tuple[str, str, str, str]] = set()
    loop_body_map: Dict[str, List[EdgePlan]] = {}
    if id_to_plan:
        for plan in id_to_plan.values():
            if plan.node_type in (NodeType.COMPOSITE, NodeType.SEQUENCE):
                _x8319(plan, issues)
        # 画布上还没放启停卡时**不能**裸 next(): 那是 StopIteration, 会绕过文件末尾
        # 统一的 error_issues -> GraphCompileError 报错, 变成一句莫名其妙的崩溃
        # (现场: 刚拖了两张卡、还没连启停卡就点运行)。缺启停卡的报错上面已经记下了,
        # 这里给 None, 让它一路走到统一报错。
        start_id = next(
            (p.node_id for p in id_to_plan.values() if p.node_type == NodeType.START_STOP),
            None,
        )
        outgoing_start = [e for e in control_edges if e.source_node == start_id and e.source_port == _afd('uop2sinT')]
        if start_id is not None and not outgoing_start:
            issues.append(make_issue(
                _afd('MXWGJNca1TwWg5f2TiL6ZEkaYtGF'),
                f"启停 node {start_id!r} has no outgoing control edge from '启动'",
                node_id=start_id,
                port_name=_afd('uop2sinT'),
            ))

        control_node_ids = {start_id} | control_set
        control_pairs = [(e.source_node, e.target_node, e) for e in control_edges]
        control_cycles = _x9533(control_node_ids, control_pairs)
        for cyc in control_cycles:
            cycle_edges = _x079f(cyc, control_edges)
            pretty = _xfc8c(cyc, id_to_plan, control_edges)
            if not cycle_edges:
                issues.append(make_issue(
                    _afd('PHW3I9EUyxcqmZv0Xw=='),
                    f"control graph cycle detected: {pretty}",
                    node_id=cyc[0] if cyc else None,
                ))
                continue
            for cycle_edge in cycle_edges:
                loopback_signatures.add((
                    cycle_edge.source_node,
                    cycle_edge.source_port,
                    cycle_edge.target_node,
                    cycle_edge.target_port,
                ))
                if cycle_edge.target_port == _afd('uqRzsC3U'):

                    continue
                issues.append(make_issue(
                    _afd('M3W2J/wZxisiv538XTU='),
                    f"loop-back edge: {cycle_edge.source_node} --[{cycle_edge.source_port}->{cycle_edge.target_port}]--> {cycle_edge.target_node}",
                    node_id=cycle_edge.source_node,
                    port_name=cycle_edge.source_port,
                    severity=SEVERITY_WARNING,
                ))
        if loopback_signatures:
            new_control: List[EdgePlan] = []
            for ce in control_edges:
                key = (ce.source_node, ce.source_port, ce.target_node, ce.target_port)
                if key in loopback_signatures:
                    ce = replace(ce, is_loop_back=True)
                new_control.append(ce)
            control_edges = new_control






        loop_spec_map: Dict[Tuple[str, str, str, str], LoopSpec] = {}
        cross_no_settings_heads: Dict[str, List[str]] = defaultdict(list)
        for ce in control_edges:
            if ce.target_port != _afd('uqRzsC3U'):
                continue
            key = (ce.source_node, ce.source_port, ce.target_node, ce.target_port)
            head = ce.target_node
            is_self = ce.source_node == ce.target_node
            eparams = edge_params_by_sig.get(key) or {}
            settings = dict(eparams.get(_afd('uqRzsC3UT+b3B0U2')) or {})
            if _xdbea(settings):
                settings_ok = True
            else:
                head_plan = id_to_plan.get(head)
                settings = dict((head_plan.params or {}).get(_afd('uqRzsC3UT+b3B0U2')) or {}) \
                    if head_plan is not None else {}
                settings_ok = _xdbea(settings)
            if not settings_ok:
                if not is_self:

                    cross_no_settings_heads[head].append(ce.source_node)
            if is_self:
                body_nodes = frozenset({head})
            else:


                if key not in loopback_signatures:
                    issues.append(make_issue(
                        _afd('M3W2J/wLyDo9v5b3Tg/3aXUUY9KHrQ=='),
                        f"edge[{ce.edge_index}]: 连入「循环」端口的连线必须形成回环 "
                        f"(源节点 {ce.source_node!r} 须在该节点的下游)",
                        node_id=ce.target_node,
                        port_name=ce.target_port,
                        edge_index=ce.edge_index,
                    ))
                    continue
                body: set = set()
                for cyc in control_cycles:
                    if head not in cyc:
                        continue
                    on_path = any(
                        cyc[i] == ce.source_node and cyc[i + 1] == head
                        for i in range(len(cyc) - 1)
                    )
                    if on_path:
                        body.update(cyc)
                if not body:
                    body = {head}
                body_nodes = frozenset(body)
            loop_spec_map[key] = LoopSpec(
                head=head,
                body_nodes=body_nodes,
                settings=settings if settings_ok else {},
                is_self=is_self,
            )
        for head, _srcs in cross_no_settings_heads.items():
            issues.append(make_issue(
                _afd('M3W2J/wIwjw9iZb/SQ/4YWUMb9iH'),
                f"node {head!r}: 大循环缺少循环设置（次数/时长）, 将按单次执行",
                node_id=head,
                severity=SEVERITY_WARNING,
            ))

        loop_body_map: Dict[str, List[EdgePlan]] = {}
        for spec in loop_spec_map.values():
            if spec.is_self:
                continue
            outs = [e for e in control_edges
                    if e.source_node == spec.head and e.target_node in spec.body_nodes]
            bucket = loop_body_map.setdefault(spec.head, [])
            for e in outs:
                if e not in bucket:
                    bucket.append(e)


        _term_source_types = (
            NodeType.IMAGE, NodeType.OCR, NodeType.COLOR,
            NodeType.CHANGE, NodeType.COMPOSITE,
        )
        for plan in id_to_plan.values():
            try:
                _tcfg = dict((dict(plan.params.get(_afd('uqRzsC3UT+b3B0U2')) or {}).get(_afd('uKFRsQ7Z'))) or {})
            except Exception:
                _tcfg = {}
            if not (_tcfg.get(_afd('uop2sDfT')) and _tcfg.get(_afd('t5BbsCHC'))):
                continue
            _src = id_to_plan.get(str(_tcfg.get(_afd('t5BbsCHC'))))
            if _src is None:
                issues.append(make_issue(
                    _afd('M3W2J/wPwjokv4v3TyL2bUkSb8WToezz'),
                    f"node {plan.node_id!r}: 循环终止条件引用的卡片不存在, 终止条件将被忽略",
                    node_id=plan.node_id,
                    severity=SEVERITY_WARNING,
                ))
            elif _src.node_type not in _term_source_types:
                issues.append(make_issue(
                    _afd('M3W2J/wPwjokv4v3TyL2bUkLf8aF'),
                    f"node {plan.node_id!r}: 循环终止条件必须是侦测类卡片"
                    f" (图片/OCR/颜色/变化/组合), 当前 {_src.node_type!r} 无效",
                    node_id=plan.node_id,
                    severity=SEVERITY_WARNING,
                ))

        for _lkey, _lspec in loop_spec_map.items():
            try:
                _tcfg = dict((dict(_lspec.settings or {}).get(_afd('uKFRsQ7Z'))) or {})
            except Exception:
                _tcfg = {}
            if not (_tcfg.get(_afd('uop2sDfT')) and _tcfg.get(_afd('t5BbsCHC'))):
                continue
            _src = id_to_plan.get(str(_tcfg.get(_afd('t5BbsCHC'))))
            if _src is None:
                issues.append(make_issue(
                    _afd('M3W2J/wPwjokv4v3TyL2bUkSb8WToezz'),
                    f"loop edge {_lkey[0]!r}->{_lspec.head!r}: 循环终止条件引用的卡片不存在, 终止条件将被忽略",
                    node_id=_lspec.head,
                    severity=SEVERITY_WARNING,
                ))
            elif _src.node_type not in _term_source_types:
                issues.append(make_issue(
                    _afd('M3W2J/wPwjokv4v3TyL2bUkLf8aF'),
                    f"loop edge {_lkey[0]!r}->{_lspec.head!r}: 循环终止条件必须是侦测类卡片"
                    f" (图片/OCR/颜色/变化/组合), 当前 {_src.node_type!r} 无效",
                    node_id=_lspec.head,
                    severity=SEVERITY_WARNING,
                ))

        data_node_ids = set(id_to_plan.keys()) & data_set
        if data_node_ids:
            data_pairs = [(e.source_node, e.target_node, e) for e in data_edges]
            data_cycles = _x9533(data_node_ids, data_pairs)
            for cyc in data_cycles:
                pretty = _xfc8c(cyc, id_to_plan, data_edges)
                issues.append(make_issue(
                    _afd('O3utNvwY3islhQ=='),
                    f"参数 graph cycle detected: {pretty}",
                    node_id=cyc[0] if cyc else None,
                ))

        connected_ids = set()
        for e in control_edges:
            connected_ids.add(e.source_node)
            connected_ids.add(e.target_node)
        for e in data_edges:
            connected_ids.add(e.source_node)
            connected_ids.add(e.target_node)
        for e in condition_edges:
            connected_ids.add(e.source_node)
            connected_ids.add(e.target_node)
        for nid, plan in id_to_plan.items():
            if nid not in connected_ids:
                issues.append(make_issue(
                    _afd('Nmm2O8IPwiwWjpf8Xw=='),
                    f"node {nid!r} ({plan.node_type!r}) has no edges",
                    node_id=nid,
                    severity=SEVERITY_WARNING,
                ))

        reachable_from_start = _x9108(id_to_plan, control_edges, start_id) if id_to_plan else set()
        if start_id is not None:
            for nid, plan in id_to_plan.items():
                if nid == start_id:
                    continue
                if nid in reachable_from_start:
                    continue
                if plan.node_type in (NodeType.COMPOSITE, NodeType.SEQUENCE):
                    if any(parse_member_index(p) is not None for p in plan.inputs) or any(parse_member_index(p) is not None for p in plan.outputs):
                        continue
                produces_for_condition = {e.source_node for e in condition_edges}
                consumes_from_condition = {e.target_node for e in condition_edges}
                relay_only = plan.node_type == NodeType.RELAY and (nid in produces_for_condition or nid in consumes_from_condition)
                if relay_only:
                    continue
                produces_for_data = {e.source_node for e in data_edges}
                condition_or_data_source_only = (
                    nid in produces_for_condition or nid in produces_for_data
                ) and nid not in {
                    e.target_node for e in control_edges
                }
                if condition_or_data_source_only and plan.node_type in (
                    NodeType.IMAGE, NodeType.OCR, NodeType.COLOR, NodeType.CHANGE, NodeType.COMPOSITE, NodeType.RELAY,
                ):
                    continue
                issues.append(make_issue(
                    _afd('KnSrMsIYzykrjJ3HVD/xbQ=='),
                    f"node {nid!r} ({plan.node_type!r}) is not reachable from 启停 control flow",
                    node_id=nid,
                    severity=SEVERITY_WARNING,
                ))

        for plan in id_to_plan.values():
            if not bool(plan.params.get(_afd('u6dmsDfTQ/TpBX09398X7oPP'), False)):
                continue
            for port in _xd651(plan.inputs):
                for e in data_edges:
                    if e.target_node == plan.node_id and e.target_port == port:
                        _x4a2b(
                            target_node=plan.node_id,
                            edge=e,
                            id_to_plan=id_to_plan,
                            data_in_map=data_in_map,
                            control_out_map=control_out_map,
                            condition_in_map=condition_in_map,
                            issues=issues,
                        )

        for (container_id, port, idx), edges in member_param_checks.items():
            for e in edges:
                _x4a2b(
                    target_node=container_id,
                    edge=e,
                    id_to_plan=id_to_plan,
                    data_in_map=data_in_map,
                    control_out_map=control_out_map,
                    condition_in_map=condition_in_map,
                    issues=issues,
                    member_port=port,
                )

    if lineage and not any(i.severity==SEVERITY_ERROR for i in issues):
        try:
            deps = dependencies.resolve(snapshot,id_to_plan,control_edges,project_settings,current_project,lineage,directory,scene_refs)
        except (ValueError,TypeError,KeyError,AttributeError,OSError,ImportError) as exc:
            issues.append(make_issue("invalid_dependency",str(exc)))
    error_issues = [i for i in issues if i.severity == SEVERITY_ERROR]
    if error_issues:
        raise GraphCompileError(issues)

    sorted_node_ids = sorted(id_to_plan.keys())
    nodes_map: _afd('O3O6I/gI0zplwLb3XjXFZHcRWw==') = {nid: id_to_plan[nid] for nid in sorted_node_ids}
    start_node_id = next((p.node_id for p in id_to_plan.values() if p.node_type == NodeType.START_STOP), None)

    return ExecutionPlan(
        script_name=name,
        script_dir=directory,
        nodes=nodes_map,
        settings=MappingProxyType(deepcopy(dict(project_settings))),
        scene_refs=MappingProxyType(scene_refs),
        workflow_id=lineage[-1][0],revision=_revision or fingerprint(dict(snapshot)),
        snapshot=deepcopy(dict(snapshot)),
        **deps,
        start_node_id=start_node_id,
        control_edges=tuple(control_edges),
        data_edges=tuple(data_edges),
        condition_edges=tuple(condition_edges),
        control_out={k: tuple(v) for k, v in control_out_map.items()},
        data_in={k: tuple(v) for k, v in data_in_map.items()},
        condition_in={k: tuple(v) for k, v in condition_in_map.items()},
        warnings=tuple(i for i in issues if i.severity == SEVERITY_WARNING),
        loop_body_edges={k: tuple(v) for k, v in loop_body_map.items()},
        loop_specs=loop_spec_map,
    )


def _x9108(
    id_to_plan: Mapping[str, NodePlan],
    control_edges: Sequence[EdgePlan],
    start_id: Optional[str],
) -> set[str]:
    if start_id is None or start_id not in id_to_plan:
        return set()
    adjacency: Dict[str, List[str]] = defaultdict(list)
    for e in control_edges:
        adjacency[e.source_node].append(e.target_node)
    seen: set[str] = set()
    stack: List[str] = [start_id]
    while stack:
        nid = stack.pop()
        if nid in seen:
            continue
        seen.add(nid)
        for nxt in adjacency.get(nid, ()):
            if nxt in seen:
                continue
            stack.append(nxt)
    return seen


def _x8744(
    start_node: str,
    start_port: str,
    id_to_plan: Mapping[str, NodePlan],
    data_in_map: Mapping[Tuple[str, str], Sequence[Tuple[str, str]]],
    visiting: set[Tuple[str, str]],
) -> Optional[Tuple[str, str]]:
    if (start_node, start_port) in visiting:
        return None
    visiting.add((start_node, start_port))
    sources = data_in_map.get((start_node, start_port), ())
    if not sources:
        return (start_node, start_port)
    src_node, src_port = sources[0]
    plan = id_to_plan.get(src_node)
    if plan is not None and plan.node_type == NodeType.RELAY:
        return _x8744(src_node, _afd('upVbsTbL'), id_to_plan, data_in_map, visiting)
    return (src_node, src_port)


def _x4a2b(
    *,
    target_node: str,
    edge: EdgePlan,
    id_to_plan: Mapping[str, NodePlan],
    data_in_map: Mapping[Tuple[str, str], Sequence[Tuple[str, str]]],
    control_out_map: Mapping[Tuple[str, str], Sequence[Tuple[str, str]]],
    condition_in_map: Mapping[Tuple[str, str], Sequence[Tuple[str, str]]],
    issues: List[CompileIssue],
    member_port: Optional[str] = None,
) -> None:
    src_node, src_port = edge.source_node, edge.source_port
    producer = _x8744(src_node, src_port, id_to_plan, data_in_map, set())
    if producer is None:
        return
    producer_node, producer_port = producer
    if producer_node == target_node:
        return
    if id_to_plan.get(producer_node) is None:
        return
    forward_adj: Dict[str, List[str]] = defaultdict(list)
    for (s, _sp), outs in control_out_map.items():
        for t, _tp in outs:
            forward_adj[s].append(t)
    start_id = next(
        (nid for nid, plan in id_to_plan.items() if plan.node_type == NodeType.START_STOP),
        None,
    )
    if _x9d89(target_node, start_id, forward_adj) and _x995e(target_node, producer_node, forward_adj):
        return
    condition_source_ids = {c.source_node for c in _xfb1e(condition_in_map)}
    if producer_node in condition_source_ids and start_id is not None and _x995e(target_node, producer_node, forward_adj):
        return
    issues.append(make_issue(
        _afd('KnSqNsUe+Cs7j4vrZTLnaXgcbumQqfD1Mn+tMtE='),
        f"node {target_node!r} uses 参数 but its 数据 source ({producer_node!r}:{producer_port!r}) is not a control ancestor or shared condition source",
        node_id=target_node,
        port_name=member_port or edge.target_port,
        severity=SEVERITY_WARNING,
    ))


def _xfb1e(condition_in_map: Mapping[Tuple[str, str], Sequence[Tuple[str, str]]]):
    for (target_node, target_port), sources in condition_in_map.items():
        for src in sources:
            src_node, src_port = src
            yield EdgePlan(
                source_node=src_node,
                source_port=src_port,
                target_node=target_node,
                target_port=target_port,
                kind=PortKind.CONDITION,
            )


def _x995e(ancestor: str, descendant: str, forward_adj: Mapping[str, Sequence[str]]) -> bool:
    if ancestor == descendant:
        return True
    seen: set[str] = set()
    stack: List[str] = [descendant]
    while stack:
        node = stack.pop()
        if node == ancestor:
            return True
        if node in seen:
            continue
        seen.add(node)
        for nxt in forward_adj.get(node, ()):
            if nxt in seen:
                continue
            seen.add(nxt)
            stack.append(nxt)
    return False


def _x9d89(node_id: str, start_id: Optional[str], forward_adj: Mapping[str, Sequence[str]]) -> bool:
    if start_id is None:
        return False
    if node_id == start_id:
        return True
    visited: set[str] = set()
    stack: List[str] = [start_id]
    while stack:
        nid = stack.pop()
        if nid in visited:
            continue
        visited.add(nid)
        if nid == node_id:
            return True
        for nxt in forward_adj.get(nid, ()):
            if nxt in visited:
                continue
            stack.append(nxt)
    return False
