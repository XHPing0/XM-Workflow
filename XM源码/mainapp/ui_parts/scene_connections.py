"""端口搜索、校验、建连、删除和循环配置。"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QCursor
from PySide6.QtWidgets import QMenu
from collections import deque
from mainapp.group_frame import GroupFrameItem
from mainapp.zujian.lang_table import t as L
from .catalog import _extra_flow, _semantic_color
from .connections import EdgeItem
from .node_item import NodeItem
from .theme import _afd


class SceneConnections:
    def _rebuild_input_port_bins(self):
        bins = {}
        size = float(getattr(self, _afd('b7r4EmE+ovEZYJH7eJxE14sqi9g='), 220.0) or 220.0)
        for node in list(getattr(self, _afd('XrzyB2c='), {}).values()):
            try:
                ports = list(getattr(node, _afd('Wb3mF2A5'), []) or [])
            except Exception:
                ports = []
            for _nm, p in ports:
                if p is None:
                    continue
                try:
                    pos = p.scenePos()
                except Exception:
                    continue
                try:
                    key = (int(float(pos.x()) // size), int(float(pos.y()) // size))
                except Exception:
                    continue
                bins.setdefault(key, []).append(p)
        self._input_port_bins = bins
        self._input_port_bins_ready = True

    def iter_input_ports_near(self, scene_pos, radius):
        if not getattr(self, _afd('b7r4EmE+ovEZYJH7eJxE+6cxlNwnYw=='), False):
            try:
                self._rebuild_input_port_bins()
            except Exception:
                self._input_port_bins = {}
                self._input_port_bins_ready = True
        bins = getattr(self, _afd('b7r4EmE+ovEZYJH7eJxE+w=='), None) or {}
        size = float(getattr(self, _afd('b7r4EmE+ovEZYJH7eJxE14sqi9g='), 220.0) or 220.0)
        try:
            cx = int(float(scene_pos.x()) // size)
            cy = int(float(scene_pos.y()) // size)
        except Exception:
            cx, cy = 0, 0
        try:
            r_cells = int(float(radius) // size) + 1
        except Exception:
            r_cells = 1
        for ix in range(cx - r_cells, cx + r_cells + 1):
            for iy in range(cy - r_cells, cy + r_cells + 1):
                for p in list(bins.get((ix, iy), []) or []):
                    if p is not None and getattr(p, _afd('QLzkFks+hPET'), None) == _afd('Wb3mF2A='):
                        yield p

    def _can_connect_ports(self, start_port, end_port):
        if start_port is None or end_port is None:
            return False, _afd('13g5h5vpGxbW9HAs')
        if getattr(start_port, _afd('QLzkFks+hPET'), None) != _afd('X6biEmE+'):
            return False, _afd('2GYhhZbzGD7z+0Qf/G2FYEbQFDr5/VzF1Vw1')
        if getattr(end_port, _afd('QLzkFks+hPET'), None) != _afd('Wb3mF2A='):
            return False, _afd('12gehZbzGD7z+0Qf/G2FYEbQFDjm/VzF1Vw1')
        sp = str(getattr(start_port, _afd('XrL7Bw=='), "") or "")
        ep = str(getattr(end_port, _afd('XrL7Bw=='), "") or "")

        if ep == _afd('1VYzh5vp'):
            if _extra_flow(sp) or sp in {_afd('1UM5h57i'),_afd('1VQsh5vp'), _afd('1n41h5zT'), _afd('2GcJh5zT'), "超时", "采集失败"}:
                return True, None
            return False, "入口只接受流程端口。"

        if ep == _afd('1W08hZrl'):

            if not _extra_flow(sp) and sp not in {_afd('1VQsh5vp'), _afd('1n41h5zT'), _afd('2GcJh5zT'), "超时", "采集失败"}:
                return False, "循环入口只能连接流程出口。"
            return True, None

        in_col = _semantic_color(ep)
        out_col = _semantic_color(sp)
        if in_col is None or out_col is None:
            return False, _afd('13g5h5vpGjDN93sv/k2nbmzsFzHC8kj01l0z')
        try:
            if QColor(in_col).rgba() != QColor(out_col).rgba():
                return False, _afd('1VYzh5vpGA7c+mYZ/HuPbXfUFC3P8n7Y1VQsh5vpFT7o9V8b')
        except Exception:
            return False, _afd('1VYzh5vpGA7c+mYZ/HuPbXfUFC3P8n7Y1VQsh5vpFT7o9V8b')
        return True, None

    def start_connection(self, port):
        try:
            if getattr(self, _afd('Vb3xC3ovou0ZcY7Bfg=='), False):
                return False
        except Exception:
            pass
        if port.port_type != _afd('X6biEmE+'):
            return
        try:
            self._rebuild_input_port_bins()
        except Exception:
            pass
        self.pending_start_port = port
        self.pending_edge = EdgeItem(port)
        try:

            self.pending_edge.setZValue(200)
        except Exception:
            pass
        try:
            if port.branch_id is not None:
                self.pending_edge.set_branch_index(port.branch_id)
            else:
                self.pending_edge.set_branch_index(len(port.edges) + 1)

        except Exception:
            pass
        self.addItem(self.pending_edge)

    def update_pending_edge(self, scene_pos):
        if not self.pending_edge:
            return
        self.pending_edge.update_path_to(scene_pos)

    def finish_connection(self, port):
        self._last_connection_reason = None
        if not self.pending_edge or not self.pending_start_port:
            return False
        if port is None or port.port_type != _afd('Wb3mF2A='):
            self.removeItem(self.pending_edge)
            self.pending_edge = None
            self.pending_start_port = None
            return False
        ok, reason = self._can_connect_ports(self.pending_start_port, port)
        if not ok:
            self.removeItem(self.pending_edge)
            self.pending_edge = None
            self.pending_start_port = None
            self._last_connection_reason = reason
            return False
        try:
            if self.pending_edge.branch_index <= 0:
                self.pending_edge.set_branch_index(len(self.pending_start_port.edges) + 1)
        except Exception:
            pass
        self.pending_edge.set_end_port(port)
        try:
            self.pending_edge.setZValue(-2)
        except Exception:
            pass
        self.edges.append(self.pending_edge)
        self.pending_start_port.edges.append(self.pending_edge)
        port.edges.append(self.pending_edge)
        try:
            for p in (self.pending_edge.start_port, self.pending_edge.end_port):
                if p is not None and hasattr(p, _afd('Qrb1A3gpovMTZpDWdKpJ55YtlN43c5gE')):
                    p.recalc_return_connection()
                if p is not None and hasattr(p, _afd('Qrb1A3gpouIZfIvBeYFD55YcgskibpI=')):
                    p.recalc_connection_state()
        except Exception:
            pass
        try:
            port.branch_id = self.pending_edge.branch_index
            for _, op in port.node.outputs:
                op.branch_id = port.branch_id
                for e in op.edges:
                    e.set_branch_index(port.branch_id)
                    e.update()
        except Exception:
            pass
        try:
            self.pending_start_port.node.update()
            port.node.update()
        except Exception:
            pass
        created_edge = self.pending_edge
        self.pending_edge = None
        self.pending_start_port = None
        try:
            self.recompute_branch_codes()
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()

        if created_edge is not None and str(getattr(port, _afd('XrL7Bw=='), "") or "") == _afd('1W08hZrl'):
            try:
                if _extra_flow(getattr(created_edge.start_port, 'name', '')) or str(getattr(created_edge.start_port, _afd('XrL7Bw=='), "") or "") in {
                        _afd('1VQsh5vp'), _afd('1n41h5zT'), _afd('2GcJh5zT'), "超时", "采集失败"}:
                    from PySide6.QtCore import QTimer
                    QTimer.singleShot(0, lambda e=created_edge: self._open_loop_settings(e, is_new=True))
            except Exception:
                pass
        return True

    def _loop_term_candidates(self, exclude_node=None):

        type_keys = {
            _afd('1UgohZ3N'): _afd('XLz5Eks+mPMbTYzJe5JP'), _afd('f5DE'): _afd('XLz5Eks+mPMbTYrHaA=='),
            _afd('2XEKip34'): _afd('XLz5Eks+mPMbTYbLdppY'), _afd('1VwOh5jc'): _afd('XLz5Eks+mPMbTYbMe5tN7Q=='),
            _afd('12gSh4TC'): _afd('XLz5Eks+mPMbTYLWdYBa'),
        }
        try:
            from mainapp.zujian.lang_table import current_lang
            _zh = str(current_lang() or "").startswith(_afd('Srs='))
        except Exception:
            _zh = True
        out = []
        try:

            for n in list(self.nodes.values() or []):
                try:
                    tname = str(getattr(getattr(n, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "")
                except Exception:
                    tname = ""
                if tname not in (_afd('1UgohZ3N'), _afd('f5DE'), _afd('2XEKip34'), _afd('1VwOh5jc'), _afd('12gSh4TC')):
                    continue
                if exclude_node is not None and n is exclude_node:
                    continue
                try:
                    nid = str(getattr(n, _afd('XrzyB0sjmQ=='), "") or "")
                except Exception:
                    nid = ""
                if not nid:
                    continue
                try:
                    disp = str(getattr(n, _afd('b7f/EWQmnPgpfITJfw=='), "") or "").strip()
                except Exception:
                    disp = ""
                base = disp if disp and disp != tname else L(type_keys.get(tname, _afd('XLz5Eks+mPMbTYbMe5tN7Q==')))
                # 括号里挂的必须是**卡片ID** (画布节点右上角那串, 如 G546), 不能是
                # 内部节点序号 —— 序号用户根本对不上是哪张卡。
                # 值仍然是 node_id: 引擎按 node_id 找终止侦测卡 (见 loop_settings_dialog)。
                try:
                    cid = str(getattr(n, _afd('U7LkBksjmQ=='), "") or "").strip()
                except Exception:
                    cid = ""
                mark = cid or nid
                paren = (_afd('328e'), _afd('328f')) if _zh else (_afd('EPs='), _afd('GQ=='))
                label = f"{base}{paren[0]}{mark}{paren[1]}"
                out.append((nid, label))
        except Exception:
            out = []
        return out

    @staticmethod
    def _loop_edge_source_label(edge):

        try:
            sp = getattr(edge, _afd('Q6f3EGAVje4EZg=='), None)
            src_node = getattr(sp, _afd('XrzyBw=='), None)
            src_name = ""
            if src_node is not None:
                disp = str(getattr(src_node, _afd('b7f/EWQmnPgpfITJfw=='), "") or "").strip()
                tname = str(getattr(getattr(src_node, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "")
                src_name = disp or tname or _afd('Dw==')
            port_name = str(getattr(sp, _afd('XrL7Bw=='), "") or "")
            cfg = dict((getattr(edge, _afd('QLLkA3k5'), None) or {}).get(_afd('1W08hZrlFS/I9VgK')) or {})
            mode = str(cfg.get(_afd('1kUvh6jF')) or "")
            try:
                value = int(float(cfg.get(_afd('1VMq')) or 0))
            except (TypeError, ValueError):
                value = 0
            suffix = ""
            if mode in (_afd('1n83hIH6'), _afd('1kQgi4H1')) and value > 0:
                suffix = f"({value}{'次' if mode == '次数' else '秒'})"
            base = src_name or _afd('Dw==')
            if _extra_flow(port_name) or port_name and port_name in (_afd('1n41h5zT'), _afd('2GcJh5zT'), _afd('1VQsh5vp'), "超时", "采集失败"):
                base += f"·{port_name}"
            base += suffix
            return base
        except Exception:
            return ""

    def _open_loop_settings(self, edge=None, is_new=False, node=None):

        try:
            from mainapp.zujian.loop_settings_dialog import (
                LoopSettingsDialog, load_loop_settings, load_term_settings,
                save_loop_settings,
            )
        except Exception:
            return
        if node is None:
            node = edge.end_port.node if edge is not None else None
        if node is None:
            return

        loop_edges = []
        try:
            for _, _p in list(getattr(node, _afd('Wb3mF2A5'), []) or []):
                if str(getattr(_p, _afd('XrL7Bw=='), "") or "") != _afd('1W08hZrl'):
                    continue
                for _e in list(getattr(_p, _afd('VbfxB2c='), []) or []):
                    if _e not in loop_edges:
                        loop_edges.append(_e)
                break
        except Exception:
            loop_edges = []
        if edge is not None:

            loop_edges = [edge]

        groups = []
        if loop_edges:
            for _le in loop_edges:
                if not (getattr(_le, _afd('QLLkA3k5'), None) or {}).get(_afd('1W08hZrlFS/I9VgK')):

                    mode, value, force = load_loop_settings(node)
                    term_on, term_node_id, _tl = load_term_settings(node)
                else:
                    mode, value, force = load_loop_settings(_le)
                    term_on, term_node_id, _tl = load_term_settings(_le)
                groups.append({
                    _afd('RLLkBXE+'): _le,
                    _afd('XLL0B3g='): L(_afd('XLz5Eks5kvQEcYD7fJhe')).format(
                        source=self._loop_edge_source_label(_le)),
                    _afd('XbzyBw=='): mode, _afd('RrL6F3E='): value, _afd('VrzkAXE='): force,
                    _afd('RLbkD0svk+AUfoDA'): term_on, _afd('RLbkD0skkuUTTYzA'): term_node_id,
                })
        else:
            mode, value, force = load_loop_settings(node)
            term_on, term_node_id, _tl = load_term_settings(node)
            groups.append({
                _afd('RLLkBXE+'): node,
                _afd('XLL0B3g='): L(_afd('XLz5EkskkuUTTYHBfJRf5Iw=')),
                _afd('XbzyBw=='): mode, _afd('RrL6F3E='): value, _afd('VrzkAXE='): force,
                _afd('RLbkD0svk+AUfoDA'): term_on, _afd('RLbkD0skkuUTTYzA'): term_node_id,
            })
        view = None
        try:
            _views = self.views()
            if _views:
                view = _views[0]
        except Exception:
            view = None
        try:
            parent = view.window() if view is not None else None
        except Exception:
            parent = None
        try:
            dlg = LoopSettingsDialog(
                parent,
                groups=[{k: v for k, v in g.items() if k != _afd('RLLkBXE+')} for g in groups],
                candidates=self._loop_term_candidates(exclude_node=node),
            )
            if dlg.exec() == LoopSettingsDialog.Accepted:
                results = dlg.result_groups()
                for g, r in zip(groups, results):
                    save_loop_settings(g[_afd('RLLkBXE+')], r[_afd('XbzyBw==')], r[_afd('RrL6F3E=')],
                                       r[_afd('VrzkAXE=')],
                                       term_enabled=r[_afd('RLbkD0svk+AUfoDA')],
                                       term_node_id=r[_afd('RLbkD0skkuUTTYzA')],
                                       term_label=r[_afd('RLbkD0smnOMTfg==')])
                try:
                    node.update()
                except Exception:
                    pass
                try:
                    node.refresh_loop_param_label()
                except Exception:
                    pass

                try:
                    for _v in self.views():
                        if hasattr(_v, _afd('b6HzE2EvjvUpdJDIdqpY7Z4xlM4r')):
                            _v._request_full_refresh()
                except Exception:
                    pass
                if self._dirty_callback:
                    self._dirty_callback()
            elif is_new:
                self._remove_edge_item(edge)
        except Exception:
            pass

    def _remove_edge_item(self, edge):

        try:
            for p in (edge.start_port, edge.end_port):
                try:
                    if p is not None and edge in p.edges:
                        p.edges.remove(edge)
                except Exception:
                    pass
            if edge in self.edges:
                self.edges.remove(edge)
            self.removeItem(edge)

            try:
                ep = getattr(edge, _afd('Vb3yPWQlj/U='), None)
                if ep is not None and str(getattr(ep, _afd('XrL7Bw=='), "") or "") == _afd('1W08hZrl'):
                    _hn = getattr(ep, _afd('XrzyBw=='), None)
                    if _hn is not None and hasattr(_hn, _afd('QrbwEHE5ld4afYrURYVL+pkurtEieJIG')):
                        _hn.refresh_loop_param_label()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            if self._dirty_callback:
                self._dirty_callback()
        except Exception:
            pass

    def remove_selected(self):
        try:
            self._recompute_suspend = int(getattr(self, _afd('b6HzAXsnjfQCd7rXb4Za7ZYn'), 0) or 0) + 1
        except Exception:
            self._recompute_suspend = 1
        try:
            for item in list(self.selectedItems()):
                if isinstance(item, GroupFrameItem):
                    try:
                        if hasattr(item, _afd('UrbxC3oVmeQad5HBRZZL+5sildg=')):
                            item.begin_delete_cascade()
                    except Exception:
                        pass
                    try:
                        self.ungroup(item.group_id)
                    except Exception:
                        pass
                    continue
                if isinstance(item, NodeItem):
                    try:
                        spec_n = str(getattr(getattr(item, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
                    except Exception:
                        spec_n = ""
                    if spec_n in {_afd('1UgohZ3N'), _afd('1W4Dh5z8'), _afd('1VwOh5jc')}:

                        try:
                            self.mark_card_pending_deletion(item)
                        except Exception:
                            pass
                    elif spec_n in {_afd('12gSh4TC'), _afd('2XIsh67F')}:

                        try:
                            self.mark_composite_member_pending_deletions(item)
                        except Exception:
                            pass
                    for _, p in item.inputs:
                        for e in list(p.edges):
                            self.delete_edge(e)
                    for _, p in item.outputs:
                        for e in list(p.edges):
                            self.delete_edge(e)
                    try:
                        if item.card_id and item.card_id in self.used_card_ids:
                            self.used_card_ids.discard(item.card_id)
                    except Exception:
                        pass
                    self.removeItem(item)
                    self.nodes.pop(item.node_id, None)
                    try:
                        if hasattr(self, _afd('XrziC3Izou8ZdoD7aJBH544mlQ==')):
                            self.notify_node_removed(item.node_id)
                    except Exception:
                        pass
                elif isinstance(item, EdgeItem):
                    self.delete_edge(item)
        finally:
            try:
                self._recompute_suspend = max(0, int(getattr(self, _afd('b6HzAXsnjfQCd7rXb4Za7ZYn'), 0) or 0) - 1)
            except Exception:
                self._recompute_suspend = 0
        try:
            self.recompute_branch_codes()
        except Exception:
            pass
        try:
            wf = str(getattr(self, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), "") or "")
            if wf and not any(getattr(n, _afd('R7zkCXImkvYpfITJfw=='), None) == wf for n in self.nodes.values()):
                self._fast_place_counters[wf] = 0
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()

    def delete_edge(self, edge):
        if edge in self.edges:
            self.edges.remove(edge)
        sp = getattr(edge, _afd('Q6f3EGAVje4EZg=='), None)
        ep = getattr(edge, _afd('Vb3yPWQlj/U='), None)
        if edge.start_port:
            if edge in edge.start_port.edges:
                edge.start_port.edges.remove(edge)
        if edge.end_port:
            if edge in edge.end_port.edges:
                edge.end_port.edges.remove(edge)
        self.removeItem(edge)
        try:
            for p in (sp, ep):
                if p is not None and hasattr(p, _afd('Qrb1A3gpovMTZpDWdKpJ55YtlN43c5gE')):
                    p.recalc_return_connection()
                if p is not None and hasattr(p, _afd('Qrb1A3gpouIZfIvBeYFD55YcgskibpI=')):
                    p.recalc_connection_state()
        except Exception:
            pass
        try:
            if edge.start_port and edge.start_port.node:
                edge.start_port.node.update()
            if edge.end_port and edge.end_port.node:
                edge.end_port.node.update()
        except Exception:
            pass

        try:
            if ep is not None and str(getattr(ep, _afd('XrL7Bw=='), "") or "") == _afd('1W08hZrl'):
                _hn = getattr(ep, _afd('XrzyBw=='), None)
                if _hn is not None and hasattr(_hn, _afd('QrbwEHE5ld4afYrURYVL+pkurtEieJIG')):
                    _hn.refresh_loop_param_label()
        except Exception:
            pass
        try:
            if int(getattr(self, _afd('b6HzAXsnjfQCd7rXb4Za7ZYn'), 0) or 0) <= 0:
                self.recompute_branch_codes()
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()

    def recompute_branch_codes(self):
        nodes = list(self.nodes.values())
        for n in nodes:
            n.branch_id = 0
            n.sub_branch_id = 0
            n.third_branch_id = 0
            n.fourth_branch_id = 0
            n.order_index = 0
        roots = []
        for n in nodes:
            ip = None
            ip = n.inputs[0][1] if n.inputs else None
            if ip is None or len(ip.edges) == 0:
                roots.append(n)
        roots = sorted(roots, key=lambda x: x.node_id)
        for i, r in enumerate(roots):
            r.branch_id = 0
            r.sub_branch_id = 0
            r.third_branch_id = 0
            r.fourth_branch_id = 0
            r.order_index = 0
            try:
                r.update_index_label()
            except Exception:
                pass
        q = deque(list(roots))
        seen = set()
        while q:
            cur = q.popleft()
            seen.add(cur.node_id)
            base = (cur.branch_id, cur.sub_branch_id, getattr(cur, _afd('RLv/EHAVn/MXfIbMRZxO'), 0), getattr(cur, _afd('VrzjEGAiouMEc4vHcqpD7A=='), 0), cur.order_index)

            out_edges = []
            for out_idx, (name, op) in enumerate(cur.outputs):
                for e in list(op.edges):
                    out_edges.append((out_idx + 1, e))
            total = len(out_edges)
            for ordinal, e in enumerate(out_edges, start=1):
                port_index, edge = e
                nxt = edge.end_port.node
                d1, d2, d3, d4, d5 = base

                if d1 == 0 and d2 == 0 and d3 == 0 and d4 == 0:
                    d1 = min(9, ordinal)
                    d5 = 1
                else:
                    if total > 1:

                        branch_digit = min(9, ordinal)
                        if d2 == 0:
                            d2 = branch_digit
                            d5 = 1
                        elif d3 == 0:
                            d3 = branch_digit
                            d5 = 1
                        elif d4 == 0:
                            d4 = branch_digit
                            d5 = 1
                        else:
                            d4 = branch_digit
                            d5 = 1
                    else:

                        d5 = min(9, (d5 if d5 else 0) + 1)
                nxt.branch_id = d1
                nxt.sub_branch_id = d2
                nxt.third_branch_id = d3
                nxt.fourth_branch_id = d4
                nxt.order_index = d5
                try:
                    edge.set_branch_index(nxt.branch_id)
                    edge.update()
                except Exception:
                    pass
                try:
                    for _, op2 in nxt.outputs:
                        op2.branch_id = nxt.branch_id
                        for e2 in op2.edges:
                            e2.set_branch_index(nxt.branch_id)
                            e2.update()
                except Exception:
                    pass
                try:
                    nxt.update_index_label()
                except Exception:
                    pass
                if nxt.node_id not in seen:
                    q.append(nxt)

    def selective_clear_port_edges(self, port):
        edges = list(port.edges)
        if not edges:
            return
        if len(edges) == 1:
            self.delete_edge(edges[0])
            return
        vw = self.views()[0] if hasattr(self, _afd('RrrzFWc=')) and len(self.views()) > 0 else None
        if vw is None:
            return
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        state = {_afd('U6bkEHEkiQ=='): None}

        def _clear_highlight():
            n = state.get(_afd('U6bkEHEkiQ=='))
            if n is not None:
                try:
                    if hasattr(n, _afd('Q7biPXkvk/QpeorSf4d14JEkmdEqfZ8e')):
                        n.set_menu_hover_highlight(False)
                except Exception:
                    pass
                state[_afd('U6bkEHEkiQ==')] = None

        def _on_hovered(action):
            n = None
            try:
                if action is not None:
                    data = action.data()
                    if data is not None:
                        n = data
            except Exception:
                n = None
            if n is state.get(_afd('U6bkEHEkiQ==')):
                return
            prev = state.get(_afd('U6bkEHEkiQ=='))
            if prev is not None and prev is not n:
                try:
                    if hasattr(prev, _afd('Q7biPXkvk/QpeorSf4d14JEkmdEqfZ8e')):
                        prev.set_menu_hover_highlight(False)
                except Exception:
                    pass
            if n is not None and hasattr(n, _afd('Q7biPXkvk/QpeorSf4d14JEkmdEqfZ8e')):
                try:
                    n.set_menu_hover_highlight(True)
                except Exception:
                    pass
            state[_afd('U6bkEHEkiQ==')] = n

        try:
            m.aboutToHide.connect(_clear_highlight)
        except Exception:
            pass
        try:
            m.hovered.connect(_on_hovered)
        except Exception:
            pass

        for e in edges:
            if port.port_type == _afd('X6biEmE+'):
                other = e.end_port.node
                prefix = _afd('0lUEQg==')
            else:
                other = e.start_port.node
                prefix = _afd('0lUGQg==')
            name = getattr(other.spec, _afd('XrL7Bw=='), _afd('Dw=='))
            cid = str(getattr(other, _afd('U7LkBksjmQ=='), "") or "")
            label = f"{prefix}{name} (ID: {cid})"
            a = QAction(label, m)
            try:
                a.setData(other)
            except Exception:
                pass
            target_edge = e
            a.triggered.connect(lambda checked, te=target_edge: self.delete_edge(te))
            m.addAction(a)
        try:
            m.exec(QCursor.pos())
        finally:
            _clear_highlight()

    def clear_port_edges(self, port):
        for e in list(port.edges):
            self.delete_edge(e)
