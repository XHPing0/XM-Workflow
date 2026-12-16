"""Project nodes, ports, groups and wires onto the QML canvas."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor
from mainapp.zujian.lang_table import port_title as lport, v as lv
from .quick_style import _port_label, clamp, input_fill, output_fill, smooth_step, wire_color


def port_rows(node, kind: str):
    out = []
    plist = getattr(node, 'inputs', []) if kind == 'input' else getattr(node, 'outputs', [])
    if not plist:
        return out
    for i, entry in enumerate(plist):
        try:
            if isinstance(entry, tuple) and len(entry) >= 2:
                name = str(entry[0])
                port = entry[1]
            else:
                name = str(getattr(entry, 'name', ""))
                port = entry
        except Exception:
            continue
        x_local = 0
        y_local = 0
        try:
            p = port
            if p is not None and hasattr(p, 'pos'):
                pp = p.pos()
                x_local = float(pp.x())
                y_local = float(pp.y())
        except Exception:
            pass
        try:
            connected = bool(getattr(port, 'edges', []) or [])
        except Exception:
            connected = False

        sub = ""
        try:
            if name == '循环':
                def _cfg_text(_cfg):
                    _mode = str(_cfg.get('方式') or "")
                    try:
                        _val = int(float(_cfg.get('值') or 0))
                    except (TypeError, ValueError):
                        return ""
                    if _mode not in ('次数', '时长') or _val <= 0:
                        return ""
                    _t = f"{_val}次" if _mode == '次数' else f"{_val}秒"
                    _term = dict(_cfg.get('终止') or {})
                    if _term.get('启用') and _term.get('名称'):
                        _t += '·止'
                    return _t

                _texts = []
                for _cfg in [dict((getattr(node, 'params', None) or {}).get('循环设置') or {})] + [
                    dict((getattr(_e, 'params', None) or {}).get('循环设置') or {})
                    for _e in list(getattr(port, 'edges', []) or [])
                ]:
                    _t = _cfg_text(_cfg)
                    if _t and _t not in _texts:
                        _texts.append(_t)
                if _texts:
                    sub = '/'.join(_texts)
        except Exception:
            sub = ""
        out.append({

            'name': lport(name),
            # 显示名 (NodeCard.qml 的 portLabel 优先用它): 勾了「正则点击」时
            # 「正则」端点显示为「出口」; 上面的 name 仍是端口真名, 不改语义。
            'label': _port_label(node, name),
            'index': i,
            'x': x_local,
            'y': y_local,
            'color': wire_color(name, input_fill() if kind == 'input' else output_fill()),
            'connected': connected,
            'sub': sub,
        })
        if getattr(node, "_fusion_rect", None):
            from .fusion_graph import port_data
            out[-1].update(port_data(name, port))
            if name == "负则":
                out[-1]["label"] = "未命中"
            elif name == "正则" and not node.params.get("正则点击"):
                out[-1]["label"] = "命中"
    return out


def info_rows(node):
    out = []
    try:
        for r in list(getattr(node, 'info_rows', []) or []):
            key = getattr(r, '_param_key', None)
            value = getattr(r, '_full_value', getattr(r, '_value', ""))
            options = list(getattr(r, '_options', None) or [])
            out.append({

                'text': str(lv(value) or ""),
                'key': str(key or ""),
                'options': options,
                'hasArrows': bool(key and len(options) >= 2),
            })
    except Exception:
        pass
    return out


def member_rows(node):
    out = []
    try:
        for index, row in enumerate(list(getattr(node, 'composition_rows', []) or [])):
            text_item = getattr(row, '_text', None)
            text = text_item.text() if text_item is not None and hasattr(text_item, 'text') else str(text_item or "")
            member_card_id = ""
            try:
                member_card_id = str(getattr(row, '_member_card_id', "") or "").strip()
            except Exception:
                member_card_id = ""
            out.append({
                'text': str(text or ""),
                'index': index,
                'annotation': str(getattr(row, '_annotation', "") or ""),
                'memberCardId': member_card_id,
            })
    except Exception:
        pass
    return out


def _scene_relation_maps(scene):

    selected_nodes = set()
    try:
        sel_fn = getattr(scene, 'selectedItems', None)
        for it in list(sel_fn() or []) if sel_fn is not None else []:
            if (hasattr(it, 'node_id')
                    and hasattr(it, 'inputs')
                    and hasattr(it, 'outputs')):
                selected_nodes.add(it)
    except Exception:
        selected_nodes = set()
    related_nodes = {}
    related_edges = set()
    if not selected_nodes:
        return related_nodes, related_edges
    for edge in list(getattr(scene, 'edges', []) or []):
        try:
            sn = getattr(getattr(edge, 'start_port', None), 'node', None)
            en = getattr(getattr(edge, 'end_port', None), 'node', None)
        except Exception:
            continue
        if sn is None or en is None:
            continue
        start_sel = sn in selected_nodes
        end_sel = en in selected_nodes
        if start_sel or end_sel:
            related_edges.add(edge)
            other = en if start_sel else sn
            if other is not None:
                try:
                    related_nodes[int(getattr(other, 'node_id', 0) or 0)] = True
                except Exception:
                    pass
    return related_nodes, related_edges


def node_visible(node):
    try:
        if hasattr(node, 'isVisible') and callable(node.isVisible):
            return bool(node.isVisible())
    except Exception:
        pass
    return True


def node_signature(node):

    parts = []
    if hasattr(node, "_fusion_visual"):
        parts.append(str(node._fusion_visual))
    try:
        parts.append(str(getattr(node, '_display_name', "") or ""))
    except Exception:
        pass
    try:
        parts.append(str(getattr(node, 'card_id', "") or ""))
    except Exception:
        pass
    try:
        for r in list(getattr(node, 'info_rows', []) or []):
            parts.append(str(getattr(r, '_param_key', "") or ""))
            parts.append(str(getattr(r, '_full_value', getattr(r, '_value', "")) or ""))
            options = list(getattr(r, '_options', None) or [])
            parts.append(str([str(o) for o in options]))
    except Exception:
        pass
    try:
        for row in list(getattr(node, 'composition_rows', []) or []):
            ti = getattr(row, '_text', None)
            parts.append(str(ti.text() if ti is not None and hasattr(ti, 'text') else str(ti or "")))
            parts.append(str(getattr(row, '_annotation', "") or ""))
            parts.append(str(getattr(row, '_member_card_id', "") or ""))
    except Exception:
        pass
    try:
        for lst in (getattr(node, 'inputs', []) or [], getattr(node, 'outputs', []) or []):
            for entry in lst:
                try:
                    if isinstance(entry, tuple) and len(entry) >= 2:
                        nm = str(entry[0])
                        p = entry[1]
                    else:
                        nm = str(getattr(entry, 'name', "") or "")
                        p = entry
                    parts.append(nm + '#' + str(bool(getattr(p, 'edges', None) or [])))
                except Exception:
                    pass
    except Exception:
        pass
    try:
        parts.append(str(getattr(node, '_annotation', "") or ""))
    except Exception:
        pass
    try:
        parts.append('1' if node.isVisible() else '0')
    except Exception:
        pass
    return '|'.join(parts)


def scene_position(item):
    try:
        return item.scenePos()
    except Exception:
        try:
            return item.pos()
        except Exception:
            return QPointF(0.0, 0.0)


def node_size(node):
    try:
        br = node.boundingRect()
        w = float(br.width())
        h = float(br.height())
        return w, h
    except Exception:
        return 0.0, 0.0


def edge_endpoints(edge):
    p1 = None
    p2 = None
    effective = None
    try:
        effective = getattr(edge, '_effective_port_pos', None)
    except Exception:
        effective = None

    try:
        sp = getattr(edge, 'start_port', None)
        if sp is not None:
            if effective is not None:
                p1 = effective(sp)
            if p1 is None:
                p1 = sp.scenePos()
    except Exception:
        p1 = None
    try:
        ep = getattr(edge, 'end_port', None)
        if ep is not None:
            if effective is not None:
                p2 = effective(ep)
            if p2 is None:
                p2 = ep.scenePos()
        else:
            try:
                pp = edge.path().pointAtPercent(1.0)
                p2 = QPointF(float(pp.x()), float(pp.y()))
            except Exception:
                p2 = None
    except Exception:
        p2 = None
    if p1 is None:
        p1 = QPointF(0.0, 0.0)
    if p2 is None:
        p2 = QPointF(0.0, 0.0)
    return p1, p2


def port_direction(port, default: float) -> float:
    t = getattr(port, 'port_type', None)
    if t == 'output':
        return 1.0
    if t == 'input':
        return -1.0
    return float(default)


def edge_curve(p1, p2, start_dir_sign, end_dir_sign, grid_step=20.0, straight=False):
    p1x = float(p1.x())
    p1y = float(p1.y())
    p2x = float(p2.x())
    p2y = float(p2.y())
    dx = p2x - p1x
    dy = p2y - p1y
    abs_dx = abs(dx)
    if straight:
        handle = max(3.0, grid_step * 0.45)
        h1x = p1x + start_dir_sign * handle
        h1y = p1y
        h2x = p2x + end_dir_sign * handle
        h2y = p2y

        if (p2x - p1x) * start_dir_sign < -40.0 and abs(dy) < 40.0:
            h1y = h1y - 5.0
            h2y = h2y - 5.0
        return {
            'straight': True,
            'c1x': h1x,
            'c1y': h1y,
            'c2x': h2x,
            'c2y': h2y,
        }
    band = 90.0
    signed_forward = dx * start_dir_sign
    t = clamp((band - signed_forward) / (2.0 * band), 0.0, 1.0)
    t = smooth_step(t)
    base_fwd = clamp(abs_dx * 0.5, 65.0, 220.0)
    base_rev = clamp(abs_dx * 0.32, 70.0, 145.0)
    base = base_fwd * (1.0 - t) + base_rev * t
    extra = (14.0 + clamp(abs_dx * 0.05, 0.0, 18.0)) * t
    handle = clamp((base + extra) * 1.15, 70.0, 200.0)
    tilt = clamp(dy * 0.18, -42.0, 42.0)
    c1x = p1x + start_dir_sign * handle
    c1y = p1y + tilt
    c2x = p2x + end_dir_sign * handle
    c2y = p2y - tilt

    if signed_forward < -60.0 and abs(dy) < 40.0:
        c1y = c1y - 5.0
        c2y = c2y - 5.0
    return {
        'straight': False,
        'c1x': c1x,
        'c1y': c1y,
        'c2x': c2x,
        'c2y': c2y,
    }


def _xf8f7(edge, geom):

    try:
        eid = int(id(edge))
    except Exception:
        eid = 0
    from .fusion_graph import wire_label
    return {
        "memberLabel":wire_label(edge) if getattr(edge.start_port.node, "_fusion_panel", None) or getattr(edge.end_port.node, "_fusion_panel", None) else "",
        'itemId': eid,
        'startX': geom['startX'],
        'startY': geom['startY'],
        'endX': geom['endX'],
        'endY': geom['endY'],
        'c1x': geom['c1x'],
        'c1y': geom['c1y'],
        'c2x': geom['c2x'],
        'c2y': geom['c2y'],
        'color': geom['color'],
        'straight': bool(geom.get('straight', False)),
        'visible': True,

        'top': self_connection(edge),
    }


def self_connection(edge):

    try:
        return (getattr(getattr(edge, 'start_port', None), 'node', None)
                is getattr(getattr(edge, 'end_port', None), 'node', None))
    except Exception:
        return False


def group_bounds(group):
    try:
        if hasattr(group, 'mapRectToScene'):
            r = getattr(group, '_rect', None)
            if r is not None:
                return group.mapRectToScene(QRectF(r))
    except Exception:
        pass
    try:
        pos = group.pos()
        rect = group.boundingRect()
        return QRectF(float(pos.x()), float(pos.y()), float(rect.width()), float(rect.height()))
    except Exception:
        return QRectF(0.0, 0.0, 0.0, 0.0)


def group_color(group):
    try:
        c = getattr(group, 'color', None)
        if c is None:
            return '#3B82F6'
        if isinstance(c, QColor):
            if not c.isValid():
                return '#3B82F6'
            return c.name()
        return str(c)
    except Exception:
        return '#3B82F6'


def group_fill(group):
    try:
        bg = QColor(group_color(group))
        if not bg.isValid():
            bg = QColor('#3B82F6')
        lum = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
        if lum > 175:
            return '#141414'
        return '#F5F5F5'
    except Exception:
        return '#141414'
