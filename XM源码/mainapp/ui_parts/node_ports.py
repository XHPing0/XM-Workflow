"""卡片端口、循环标签及组合标题。"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import QGraphicsItem, QGraphicsSimpleTextItem
from mainapp.zujian.lang_table import port_title as lport, spec_title as lspec
from .catalog import NODE_SPECS, _xd787
from .connections import PortItem
from .rows import MemberRowItem
from .theme import _afd


class NodePorts:
    # ---- 「正则点击」: 勾上后「正则」支路已自动替用户点了, 显示成「出口」 ------
    # 端口名本身仍然是「正则」(引擎与连线都按它走), 这里只改**显示名**。
    _REGEX_CLICK_TYPES = ('图片', 'OCR')

    def _regex_click_on(self) -> bool:
        try:
            spec_name = str(getattr(getattr(self, 'spec', None), 'name', "") or "")
            if spec_name not in self._REGEX_CLICK_TYPES:
                return False
            return bool((getattr(self, 'params', {}) or {}).get('正则点击', False))
        except Exception:
            return False

    def output_port_display_name(self, name) -> str:
        if str(name).startswith("场景·"):
            for candidate in self.params.get("candidates",[]):
                if not isinstance(candidate,dict) or candidate.get("branch_id")!=name[3:]:
                    continue
                title = candidate.get("label") or candidate.get("scene_id") or name[3:]
                if not candidate.get("source_id"):
                    definitions = getattr(self.scene(), "workflow_settings",{}).get("scenes",[])
                    title = next((s.get("name") for s in definitions if isinstance(s,dict) and
                                  s.get("scene_id")==candidate.get("scene_id")),title)
                return ("" if candidate.get("enabled",True) else "停用 ") + str(title)[:12]
        try:
            if str(name or "") == '正则' and self._regex_click_on():
                from mainapp.zujian.lang_table import port_title
                return str(port_title('出口'))
        except Exception:
            pass
        try:
            return str(lport(str(name or "")))
        except Exception:
            return str(name or "")

    def refresh_output_port_labels(self) -> bool:
        """刷新输出端口显示名; 返回是否**真的变了** (变了才需要重画画布)。"""
        changed = False
        for name, p in list(getattr(self, 'outputs', []) or []):
            lab = getattr(p, 'label_item', None)
            if lab is None:
                continue
            try:
                want = self.output_port_display_name(name)
                if str(lab.text() or "") == want:
                    continue
                lab.setText(want)
                br = lab.boundingRect()
                lab.setPos(p.pos().x() - 10 - br.width(),
                           p.pos().y() - br.height() * 0.5)
                changed = True
            except Exception:
                pass
        return changed

    def build_ports(self):
        sc = None
        try:
            sc = self.scene()
        except Exception:
            sc = None
        old_ports = []
        try:
            old_ports.extend([p for _n, p in list(getattr(self, _afd('Wb3mF2A5'), []) or [])])
            old_ports.extend([p for _n, p in list(getattr(self, _afd('X6biEmE+jg=='), []) or [])])
        except Exception:
            old_ports = []

        spec_name = str(getattr(self.spec, _afd('XrL7Bw=='), "") or "")
        is_composite = spec_name in {_afd('12gSh4TC'), _afd('2XIsh67F')} or spec_name in ("键盘","鼠标","场景","调用")
        saved_edges = {}
        seen = set()
        for p in list(old_ports):
            if p is None or id(p) in seen:
                continue
            seen.add(id(p))
            if is_composite:

                for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                    key = (getattr(self, "_member_port_map", {}).get(p.name, p.name), p.port_type)
                    if key not in saved_edges:
                        saved_edges[key] = []
                    if p.port_type == _afd('Wb3mF2A='):
                        saved_edges[key].append((e, e.start_port))
                    else:
                        saved_edges[key].append((e, e.end_port))

                    try:
                        p.edges.remove(e)
                    except Exception:
                        pass
            else:

                try:
                    if sc is not None and hasattr(sc, _afd('VLb6B2AvouQSdYA=')):
                        for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                            sc.delete_edge(e)
                except Exception:
                    pass
            try:
                if sc is not None:
                    sc.removeItem(p)
                else:
                    p.setParentItem(None)
            except Exception:
                try:
                    p.setParentItem(None)
                except Exception:
                    pass
        for it in list(getattr(self, _afd('b6P5EGAVkeAUd4n7c4FP5Ys='), []) or []):
            try:
                if sc is not None:
                    sc.removeItem(it)
                else:
                    it.setParentItem(None)
            except Exception:
                pass
        self._port_label_items = []
        y_base = self._ports_start_y()
        inset = int(self.margin + 8)
        x_in = inset
        x_out = int(self.width) - inset
        self.inputs = []
        self.outputs = []
        f = QFont()
        try:
            f.setFamily(_afd('Y7r7MWEk'))
        except Exception:
            pass
        f.setPointSize(9)
        in_names = list(getattr(self.spec, _afd('Wb3mF2A5'), []) or [])
        out_names = list(getattr(self.spec, _afd('X6biEmE+jg=='), []) or [])
        if spec_name == "调用":
            from mainapp.script_engine.contracts import result_ports
            out_names = list(result_ports(getattr(self,"params",{})))
        if spec_name == "场景":
            from mainapp.script_engine.scenes import ports
            out_names = list(ports(getattr(self,"params",{})))
        if spec_name in ("键盘","鼠标") and getattr(self, "params", {}).get("post_wait"):
            out_names += ["超时", "采集失败"]
        try:
            spec_name = str(getattr(self.spec, _afd('XrL7Bw=='), "") or "")
            if spec_name in {_afd('12gSh4TC'), _afd('2XIsh67F')}:
                titles = list(self.params.get(_afd('1lsGh4XS'), []) or [])
                allowed_dyn_in = {_afd('1VwUhIH6')} if spec_name == _afd('12gSh4TC') else {_afd('1VwUhIH6'), _afd('1k43hq/8')}
                dyn_in = []
                for idx, title in enumerate(list(titles), start=1):
                    ms = NODE_SPECS.get(str(title or ""))
                    if ms is None:
                        continue
                    try:
                        for raw in list(getattr(ms, _afd('Wb3mF2A5'), []) or []):
                            nm = str(raw or "").strip()
                            if not nm:
                                continue
                            if _xd787(nm) not in allowed_dyn_in:
                                continue
                            want = f"#{idx} {nm}"
                            if want in dyn_in:
                                k = 2
                                while f"#{idx} {nm}{k}" in dyn_in:
                                    k += 1
                                want = f"#{idx} {nm}{k}"
                            dyn_in.append(want)
                    except Exception:
                        pass
                if not dyn_in:

                    dyn_in = [_afd('1VwUhIH6')]
                if spec_name == _afd('2XIsh67F'):
                    dyn_data = [x for x in dyn_in if _xd787(x) == _afd('1VwUhIH6')]
                    dyn_cmd = [x for x in dyn_in if _xd787(x) == _afd('1k43hq/8')]

                    in_names = [_afd('1VYzh5vp'), _afd('1k43hq/8')] + dyn_data + dyn_cmd + [_afd('1W08hZrl')]
                else:
                    in_names = [_afd('1VYzh5vp')] + dyn_in + [_afd('1W08hZrl')]
                if spec_name == _afd('12gSh4TC'):
                    dyn_out = []
                    for idx, title in enumerate(list(titles), start=1):
                        ms = NODE_SPECS.get(str(title or ""))
                        if ms is None:
                            continue
                        try:
                            for raw in list(getattr(ms, _afd('X6biEmE+jg=='), []) or []):
                                nm = str(raw or "").strip()
                                if not nm:
                                    continue
                                if _xd787(nm) != _afd('1VwUhIH6'):
                                    continue
                                want = f"#{idx} {nm}"
                                if want in dyn_out:
                                    k = 2
                                    while f"#{idx} {nm}{k}" in dyn_out:
                                        k += 1
                                    want = f"#{idx} {nm}{k}"
                                dyn_out.append(want)
                        except Exception:
                            pass
                    if not dyn_out:
                        dyn_out = [_afd('1VwUhIH6')]
                    out_names = [_afd('1n41h5zT'), _afd('2GcJh5zT')] + dyn_out + [_afd('1k43hq/8')]
                else:
                    out_names = [_afd('1VQsh5vp')]
        except Exception:
            pass
        for i, n in enumerate(list(in_names or [])):
            p = PortItem(self, n, _afd('Wb3mF2A='))
            p.setParentItem(self)
            p.setPos(x_in, y_base + i * self.port_spacing)
            lab = QGraphicsSimpleTextItem(lport(str(n)), self)
            lab.setFont(f)
            try:
                lab.setAcceptedMouseButtons(Qt.NoButton)
                lab.setFlag(QGraphicsItem.ItemIsSelectable, False)
                lab.setFlag(QGraphicsItem.ItemIsMovable, False)
                lab.setZValue(-0.4)
                lab._port_label = True
            except Exception:
                pass
            try:
                br = lab.boundingRect()
                lab.setPos(p.pos().x() + 10, p.pos().y() - br.height() * 0.5)
            except Exception:
                pass
            try:
                p.label_item = lab
            except Exception:
                pass
            self._port_label_items.append(lab)
            self.inputs.append((n, p))
        for i, n in enumerate(list(out_names or [])):
            p = PortItem(self, n, _afd('X6biEmE+'))
            p.setParentItem(self)
            p.setPos(x_out, y_base + i * self.port_spacing)
            lab = QGraphicsSimpleTextItem(self.output_port_display_name(n), self)
            lab.setFont(f)
            try:
                lab.setAcceptedMouseButtons(Qt.NoButton)
                lab.setFlag(QGraphicsItem.ItemIsSelectable, False)
                lab.setFlag(QGraphicsItem.ItemIsMovable, False)
                lab.setZValue(-0.4)
                lab._port_label = True
            except Exception:
                pass
            try:
                br = lab.boundingRect()
                lab.setPos(p.pos().x() - 10 - br.width(), p.pos().y() - br.height() * 0.5)
            except Exception:
                pass
            try:
                p.label_item = lab
            except Exception:
                pass
            self._port_label_items.append(lab)
            self.outputs.append((n, p))

        self.refresh_output_port_labels()

        if is_composite and saved_edges:
            for (pname, ptype), edges_info in saved_edges.items():
                ports_list = self.inputs if ptype == _afd('Wb3mF2A=') else self.outputs

                for name, new_port in ports_list:
                    if name == pname:
                        for e, other_port in edges_info:
                            if ptype == _afd('Wb3mF2A='):
                                e.end_port = new_port
                            else:
                                e.start_port = new_port
                            new_port.edges.append(e)

                            if sc and e not in sc.edges:
                                sc.edges.append(e)
                                sc.addItem(e)
                            try:
                                e.update_path()
                            except Exception:
                                pass
                            try:
                                new_port.recalc_return_connection()
                                new_port.recalc_connection_state()
                            except Exception:
                                pass
                            try:
                                if other_port and hasattr(other_port, _afd('Qrb1A3gpovMTZpDWdKpJ55YtlN43c5gE')):
                                    other_port.recalc_return_connection()
                                if other_port and hasattr(other_port, _afd('Qrb1A3gpouIZfIvBeYFD55YcgskibpI=')):
                                    other_port.recalc_connection_state()
                            except Exception:
                                pass
                            if sc and hasattr(sc, _afd('b7f/EGAzouIXfonGe5ZB')) and sc._dirty_callback:
                                sc._dirty_callback()
                        break
                else:

                    for e, _ in edges_info:
                        if sc and hasattr(sc, _afd('VLb6B2AvouQSdYA=')):
                            try:
                                sc.delete_edge(e)
                            except Exception:
                                pass
        try:
            self.update_decision_controls()
        except Exception:
            pass
        try:
            self.refresh_loop_param_label()
        except Exception:
            pass

    def refresh_loop_param_label(self):

        try:
            old = getattr(self, _afd('b7/5DWQVjeAEc4j7c4FP5Q=='), None)
            self._loop_param_item = None
            if old is not None:
                try:
                    sc = self.scene()
                    if sc is not None:
                        sc.removeItem(old)
                    else:
                        old.setParentItem(None)
                except Exception:
                    try:
                        old.setParentItem(None)
                    except Exception:
                        pass
                try:
                    if old in self._port_label_items:
                        self._port_label_items.remove(old)
                except Exception:
                    pass
            lab = None
            loop_edges = []
            for nm, p in list(getattr(self, _afd('Wb3mF2A5'), []) or []):
                try:
                    nm_s = str(nm or "")
                    if nm_s == _afd('1W08hZrl') or _xd787(nm_s) == _afd('1W08hZrl'):
                        lab = getattr(p, _afd('XLL0B3gVlPUTfw=='), None)
                        for _e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                            loop_edges.append(_e)
                        break
                except Exception:
                    continue
            if lab is None:
                return

            def _cfg_text(cfg):
                try:
                    mode = str(cfg.get(_afd('1kUvh6jF')) or "")
                    value = int(float(cfg.get(_afd('1VMq')) or 0))
                except (TypeError, ValueError):
                    return ""
                if mode not in (_afd('1n83hIH6'), _afd('1kQgi4H1')) or value <= 0:
                    return ""
                text = f"{value}次" if mode == _afd('1n83hIH6') else f"{value}秒"
                try:
                    _term = dict(cfg.get(_afd('12gehLno')) or {})
                    if _term.get(_afd('1UM5hYDi')) and _term.get(_afd('1UMbhbP6')):
                        text += _afd('8mRwz7Y=')
                except Exception:
                    pass
                return text

            texts = []
            for cfg in [dict((self.params or {}).get(_afd('1W08hZrlFS/I9VgK')) or {})] + \
                    [dict((getattr(_e, _afd('QLLkA3k5'), None) or {}).get(_afd('1W08hZrlFS/I9VgK')) or {})
                     for _e in loop_edges]:
                t = _cfg_text(cfg)
                if t and t not in texts:
                    texts.append(t)
            if not texts:
                return
            text = _afd('Hw==').join(texts)
            item = QGraphicsSimpleTextItem(text, self)
            try:
                f = QFont()
                try:
                    f.setFamily(_afd('Y7r7MWEk'))
                except Exception:
                    pass
                f.setPointSize(7)
                item.setFont(f)
            except Exception:
                pass
            try:
                item.setBrush(QBrush(QColor(140, 140, 140)))
            except Exception:
                pass
            try:
                item.setAcceptedMouseButtons(Qt.NoButton)
                item.setFlag(QGraphicsItem.ItemIsSelectable, False)
                item.setFlag(QGraphicsItem.ItemIsMovable, False)
                item.setZValue(-0.4)
            except Exception:
                pass
            try:
                lbr = lab.boundingRect()
                ibr = item.boundingRect()
                item.setPos(lab.pos().x() + lbr.width() + 3,
                            lab.pos().y() + (lbr.height() - ibr.height()) * 0.5)
            except Exception:
                pass
            self._loop_param_item = item
            try:
                self._port_label_items.append(item)
            except Exception:
                pass
        except Exception:
            pass

    def set_composition_titles(self, titles):
        try:
            settings = self.params.get(_afd('1lsGh4XSFS/I9VgK'), [])
        except Exception:
            settings = []
        if not isinstance(settings, list):
            settings = []
        try:
            target_len = len(list(titles or []))
        except Exception:
            target_len = 0
        if len(settings) > target_len:
            settings = list(settings[:target_len])
        while len(settings) < target_len:
            settings.append({})
        try:
            self.params[_afd('1lsGh4XSFS/I9VgK')] = settings
        except Exception:
            pass
        try:
            self.params[_afd('1lsGh4XS')] = list(titles or [])
        except Exception:
            pass

        try:
            displays = self.params.get(_afd('1lsGh4XSGxnI9UEe'), [])
        except Exception:
            displays = []
        if not isinstance(displays, list):
            displays = []
        if len(displays) > target_len:
            displays = list(displays[:target_len])
        while len(displays) < target_len:
            displays.append("")
        try:
            self.params[_afd('1lsGh4XSGxnI9UEe')] = displays
        except Exception:
            pass
        try:
            self.build_ports()
        except Exception:
            pass
        for it in list(self.composition_rows):
            try:
                sc = self.scene()
                if sc is not None:
                    sc.removeItem(it)
                else:
                    it.setParentItem(None)
            except Exception:
                pass
        self.composition_rows = []
        x = self.margin + 4
        row_gap = 8
        y = self._content_start_y()
        row_h = 26
        avail_w = max(0, int(self.width - self.margin * 2 - 8))
        saved_ids = list(self.params.get(_afd('1lsGh4XStMU='), []) or [])
        for i, t in enumerate(list(titles), start=1):
            raw_t = str(t or "")
            disp_name = ""
            try:
                if i - 1 < len(displays):
                    disp_name = str(displays[i - 1] or "").strip()
            except Exception:
                disp_name = ""

            if disp_name and disp_name == raw_t:
                disp_name = ""
            member_cid = ""
            try:
                if (i - 1) < len(saved_ids):
                    member_cid = str(saved_ids[i - 1] or "").strip()
            except Exception:
                member_cid = ""

            r = MemberRowItem(self, lspec(raw_t), avail_w, row_h, i, display_name=(disp_name or None), member_card_id=member_cid)
            r.setPos(x, y)
            self.composition_rows.append(r)
            y += (row_h + row_gap)

        try:
            member_annos = list(self.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
            for i, r in enumerate(self.composition_rows):
                if i < len(member_annos) and member_annos[i]:
                    r._annotation = str(member_annos[i] or "").strip()
        except Exception:
            pass
        try:
            try:
                self.prepareGeometryChange()
            except Exception:
                pass
            n = len(self.composition_rows)
            self._comp_height = max(0, ((n * row_h) + (max(0, n - 1) * row_gap)))
            y_base2 = self._ports_start_y()
            inset = int(self.margin + 8)
            x_in = inset
            x_out = int(self.width) - inset
            for i, (_, p) in enumerate(self.inputs):
                p.setPos(x_in, y_base2 + i * self.port_spacing)
                try:
                    lab = getattr(p, _afd('XLL0B3gVlPUTfw=='), None)
                    if lab is not None:
                        br = lab.boundingRect()
                        lab.setPos(p.pos().x() + 10, p.pos().y() - br.height() * 0.5)
                except Exception:
                    pass
            y = y_base2
            for i, (_, p) in enumerate(self.outputs):
                p.setPos(x_out, y + i * self.port_spacing)
                try:
                    lab = getattr(p, _afd('XLL0B3gVlPUTfw=='), None)
                    if lab is not None:
                        br = lab.boundingRect()
                        lab.setPos(p.pos().x() - 10 - br.width(), p.pos().y() - br.height() * 0.5)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.update()
        except Exception:
            pass
        try:
            self.update_decision_controls()
        except Exception:
            pass
