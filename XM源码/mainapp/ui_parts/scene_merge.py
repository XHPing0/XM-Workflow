"""组合与顺序卡片的合并、拆分和拖放。"""
from PySide6.QtCore import QPointF, QRectF
from .theme import _afd


class SceneMerge:
    def _standalone_display_name(self, node_item):

        try:
            spec_n = str(getattr(getattr(node_item, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
        except Exception:
            spec_n = ""
        try:
            disp = str(getattr(node_item, _afd('b7f/EWQmnPgpfITJfw=='), "") or "").strip()
        except Exception:
            disp = ""
        if disp and disp != spec_n:
            return disp
        return ""

    def merge_recognition_nodes(self, a, b):
        try:
            recs = {_afd('2XEKip34'), _afd('1UgohZ3N'), _afd('f5DE'), _afd('1VwOh5jc')}
            if getattr(a.spec, _afd('XrL7Bw=='), "") not in recs or getattr(b.spec, _afd('XrL7Bw=='), "") not in recs:
                return False
            pos = (a.pos() + b.pos()) * 0.5
            titles = [getattr(a.spec, _afd('XrL7Bw=='), ""), getattr(b.spec, _afd('XrL7Bw=='), "")]
            displays = [self._standalone_display_name(a), self._standalone_display_name(b)]
            try:
                a_params = dict(getattr(a, _afd('QLLkA3k5'), {}) or {})
            except Exception:
                a_params = {}
            try:
                b_params = dict(getattr(b, _afd('QLLkA3k5'), {}) or {})
            except Exception:
                b_params = {}

            for _, p in list(a.inputs) + list(a.outputs):
                if p.edges:
                    return False
            for _, p in list(b.inputs) + list(b.outputs):
                if p.edges:
                    return False
            for _, p in a.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in a.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = [str(getattr(a, _afd('U7LkBksjmQ=='), "") or ""), str(getattr(b, _afd('U7LkBksjmQ=='), "") or "")]
            self.removeItem(a)
            self.nodes.pop(a.node_id, None)
            self.removeItem(b)
            self.nodes.pop(b.node_id, None)
            n = self.add_node(_afd('12gSh4TC'), pos, getattr(a, _afd('R7zkCXImkvYpfITJfw=='), None) or getattr(b, _afd('R7zkCXImkvYpfITJfw=='), None))
            if n:
                n.params[_afd('1lsGh4XS')] = titles
                n.params[_afd('1lsGh4XStMU=')] = member_ids
                n.params[_afd('1lsGh4XSGxnI9UEe')] = displays
                try:
                    n.params[_afd('1lsGh4XSFS/I9VgK')] = [a_params, b_params]
                except Exception:
                    pass

                try:
                    n.params[_afd('1lsGh4XSGwjP9FYM')] = [
                        str(getattr(a, _afd('b7L4DHs+nPUffYs='), "") or "").strip(),
                        str(getattr(b, _afd('b7L4DHs+nPUffYs='), "") or "").strip(),
                    ]
                except Exception:
                    pass
                n.set_composition_titles(titles)
                try:
                    n.update()
                except Exception:
                    pass
                try:
                    self.recompute_branch_codes()
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def merge_recognition_into_composite(self, comp, rec):
        try:
            if getattr(comp.spec, _afd('XrL7Bw=='), "") != _afd('12gSh4TC'):
                return False
            recs = {_afd('2XEKip34'), _afd('1UgohZ3N'), _afd('f5DE'), _afd('1VwOh5jc')}
            if getattr(rec.spec, _afd('XrL7Bw=='), "") not in recs:
                return False

            rec_has_edges = any(p.edges for _, p in list(rec.inputs) + list(rec.outputs))
            if rec_has_edges:
                return False
            titles = list(comp.params.get(_afd('1lsGh4XS'), []))
            titles.append(getattr(rec.spec, _afd('XrL7Bw=='), ""))
            try:
                settings = comp.params.get(_afd('1lsGh4XSFS/I9VgK'), [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            if len(settings) > len(titles) - 1:
                settings = list(settings[: len(titles) - 1])
            while len(settings) < len(titles) - 1:
                settings.append({})
            try:
                settings.append(dict(getattr(rec, _afd('QLLkA3k5'), {}) or {}))
            except Exception:
                settings.append({})
            try:
                if str(getattr(rec.spec, _afd('XrL7Bw=='), "") or "") == _afd('1UgohZ3N'):
                    used = set()
                    for mp in list(settings or []):
                        if not isinstance(mp, dict):
                            continue
                        try:
                            v = int(mp.get(_afd('1UgohZ3NGxzX9l4S/0+lbXf0'), 0) or 0)
                        except Exception:
                            v = 0
                        if v >= 1:
                            used.add(int(v))
                    from mainapp.zujian.image_recognition import ensure_image_condition_storage
                    ensure_image_condition_storage(comp, member_params=settings[-1], reserved_indices=used)
            except Exception:
                pass
            for _, p in rec.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in rec.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = list(comp.params.get(_afd('1lsGh4XStMU='), []))
            while len(member_ids) < len(titles) - 1:
                member_ids.append("")
            member_ids.append(str(getattr(rec, _afd('U7LkBksjmQ=='), "") or ""))

            displays = list(comp.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles) - 1:
                displays.append("")
            displays.append(self._standalone_display_name(rec))
            self.removeItem(rec)
            self.nodes.pop(rec.node_id, None)
            comp.params[_afd('1lsGh4XS')] = titles
            comp.params[_afd('1lsGh4XStMU=')] = member_ids
            comp.params[_afd('1lsGh4XSGxnI9UEe')] = displays
            try:
                comp.params[_afd('1lsGh4XSFS/I9VgK')] = settings
            except Exception:
                pass

            try:
                annos = list(comp.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                annos.append(str(getattr(rec, _afd('b7L4DHs+nPUffYs='), "") or "").strip())
                comp.params[_afd('1lsGh4XSGwjP9FYM')] = annos
            except Exception:
                pass
            comp.set_composition_titles(titles)
            try:
                comp.update()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def merge_action_nodes(self, a, b):
        try:
            acts = {_afd('12Atha/V'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('1WggiqvV')}
            if getattr(a.spec, _afd('XrL7Bw=='), "") not in acts or getattr(b.spec, _afd('XrL7Bw=='), "") not in acts:
                return False
            pos = (a.pos() + b.pos()) * 0.5
            titles = [getattr(a.spec, _afd('XrL7Bw=='), ""), getattr(b.spec, _afd('XrL7Bw=='), "")]
            displays = [self._standalone_display_name(a), self._standalone_display_name(b)]
            try:
                a_params = dict(getattr(a, _afd('QLLkA3k5'), {}) or {})
            except Exception:
                a_params = {}
            try:
                b_params = dict(getattr(b, _afd('QLLkA3k5'), {}) or {})
            except Exception:
                b_params = {}

            for _, p in list(a.inputs) + list(a.outputs):
                if p.edges:
                    return False
            for _, p in list(b.inputs) + list(b.outputs):
                if p.edges:
                    return False
            for _, p in a.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in a.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = [str(getattr(a, _afd('U7LkBksjmQ=='), "") or ""), str(getattr(b, _afd('U7LkBksjmQ=='), "") or "")]
            self.removeItem(a)
            self.nodes.pop(a.node_id, None)
            self.removeItem(b)
            self.nodes.pop(b.node_id, None)
            n = self.add_node(_afd('2XIsh67F'), pos, getattr(a, _afd('R7zkCXImkvYpfITJfw=='), None) or getattr(b, _afd('R7zkCXImkvYpfITJfw=='), None))
            if n:
                n.params[_afd('1lsGh4XS')] = titles
                n.params[_afd('1lsGh4XStMU=')] = member_ids
                n.params[_afd('1lsGh4XSGxnI9UEe')] = displays
                try:
                    n.params[_afd('1lsGh4XSFS/I9VgK')] = [a_params, b_params]
                except Exception:
                    pass

                try:
                    n.params[_afd('1lsGh4XSGwjP9FYM')] = [
                        str(getattr(a, _afd('b7L4DHs+nPUffYs='), "") or "").strip(),
                        str(getattr(b, _afd('b7L4DHs+nPUffYs='), "") or "").strip(),
                    ]
                except Exception:
                    pass
                n.set_composition_titles(titles)
                try:
                    n.update()
                except Exception:
                    pass
                try:
                    self.recompute_branch_codes()
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def merge_action_into_composite(self, comp, act):
        try:
            if getattr(comp.spec, _afd('XrL7Bw=='), "") != _afd('2XIsh67F'):
                return False
            acts = {_afd('12Atha/V'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('1WggiqvV')}
            if getattr(act.spec, _afd('XrL7Bw=='), "") not in acts:
                return False

            act_has_edges = any(p.edges for _, p in list(act.inputs) + list(act.outputs))
            if act_has_edges:
                return False
            titles = list(comp.params.get(_afd('1lsGh4XS'), []))
            titles.append(getattr(act.spec, _afd('XrL7Bw=='), ""))
            try:
                settings = comp.params.get(_afd('1lsGh4XSFS/I9VgK'), [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            if len(settings) > len(titles) - 1:
                settings = list(settings[: len(titles) - 1])
            while len(settings) < len(titles) - 1:
                settings.append({})
            try:
                settings.append(dict(getattr(act, _afd('QLLkA3k5'), {}) or {}))
            except Exception:
                settings.append({})
            for _, p in act.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in act.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = list(comp.params.get(_afd('1lsGh4XStMU='), []))
            while len(member_ids) < len(titles) - 1:
                member_ids.append("")
            member_ids.append(str(getattr(act, _afd('U7LkBksjmQ=='), "") or ""))

            displays = list(comp.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles) - 1:
                displays.append("")
            displays.append(self._standalone_display_name(act))
            self.removeItem(act)
            self.nodes.pop(act.node_id, None)
            comp.params[_afd('1lsGh4XS')] = titles
            comp.params[_afd('1lsGh4XStMU=')] = member_ids
            comp.params[_afd('1lsGh4XSGxnI9UEe')] = displays
            try:
                comp.params[_afd('1lsGh4XSFS/I9VgK')] = settings
            except Exception:
                pass

            try:
                annos = list(comp.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                annos.append(str(getattr(act, _afd('b7L4DHs+nPUffYs='), "") or "").strip())
                comp.params[_afd('1lsGh4XSGwjP9FYM')] = annos
            except Exception:
                pass
            comp.set_composition_titles(titles)
            try:
                comp.update()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def split_composite_two(self, comp):
        try:
            if getattr(comp.spec, _afd('XrL7Bw=='), "") not in {_afd('12gSh4TC'), _afd('2XIsh67F')}:
                return False
            titles = list(comp.params.get(_afd('1lsGh4XS'), []))
            if len(titles) != 2:
                return False
            try:
                settings = comp.params.get(_afd('1lsGh4XSFS/I9VgK'), [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            if len(settings) < 2:
                settings = list(settings) + [{} for _ in range(2 - len(settings))]
            if len(settings) > 2:
                settings = list(settings[:2])
            pos = comp.pos()
            wf = getattr(comp, _afd('R7zkCXImkvYpfITJfw=='), None)

            member_ids = list(comp.params.get(_afd('1lsGh4XStMU='), []))

            try:
                for _, p in list(getattr(comp, _afd('Wb3mF2A5'), []) or []):
                    for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                        self.delete_edge(e)
                for _, p in list(getattr(comp, _afd('X6biEmE+jg=='), []) or []):
                    for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                        self.delete_edge(e)
            except Exception:
                pass
            self.removeItem(comp)
            self.nodes.pop(comp.node_id, None)
            p1 = pos + QPointF(-26, 0)
            p2 = pos + QPointF(26, 0)
            p1_params = settings[0] if isinstance(settings[0], dict) else None
            p2_params = settings[1] if isinstance(settings[1], dict) else None
            saved_displays = list(comp.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            d1 = str(saved_displays[0] or "").strip() if len(saved_displays) > 0 else ""
            d2 = str(saved_displays[1] or "").strip() if len(saved_displays) > 1 else ""
            n1 = self.add_node(
                titles[0], p1, wf, initial_params=p1_params,
                card_id=(str(member_ids[0] or "").strip() if member_ids and member_ids[0] else None),
                display_name=d1 or None,
            )
            n2 = self.add_node(
                titles[1], p2, wf, initial_params=p2_params,
                card_id=(str(member_ids[1] or "").strip() if len(member_ids) > 1 and member_ids[1] else None),
                display_name=d2 or None,
            )
            try:
                if n1 and isinstance(settings[0], dict):
                    n1.params.update(dict(settings[0]))
                if n2 and isinstance(settings[1], dict):
                    n2.params.update(dict(settings[1]))

                member_annos = list(comp.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                if n1 and len(member_annos) > 0 and member_annos[0]:
                    n1._annotation = str(member_annos[0] or "").strip()
                if n2 and len(member_annos) > 1 and member_annos[1]:
                    n2._annotation = str(member_annos[1] or "").strip()
                if n1:
                    n1.update()
                if n2:
                    n2.update()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _node_has_edges(self, node):
        try:
            for _, p in list(node.inputs) + list(node.outputs):
                if p.edges:
                    return True
        except Exception:
            pass
        return False

    def find_merge_target_node(self, dragged_nodes, preview_pos=None):

        if not dragged_nodes or len(dragged_nodes) != 1:
            return None
        a = dragged_nodes[0]
        try:
            a_name = str(getattr(a.spec, _afd('XrL7Bw=='), "") or "")
        except Exception:
            a_name = ""
        recs = {_afd('2XEKip34'), _afd('1UgohZ3N'), _afd('f5DE')}
        acts = {_afd('12Atha/V'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('1WggiqvV')}
        if a_name in recs:
            valid = set(recs) | {_afd('12gSh4TC')}
        elif a_name in acts:
            valid = set(acts) | {_afd('2XIsh67F')}
        else:
            return None
        try:
            a_id = int(a.node_id)
        except Exception:
            a_id = None
        union = None
        if preview_pos is not None and a_id is not None and a_id in preview_pos:
            try:
                p = preview_pos[a_id]
                br = a.boundingRect()
                union = QRectF(float(p.x()) + float(br.left()), float(p.y()) + float(br.top()),
                               float(br.width()), float(br.height()))
            except Exception:
                union = None
        if union is None:
            try:
                union = a.sceneBoundingRect()
            except Exception:
                union = None
        if union is None or union.isEmpty():
            return None
        best = None
        best_z = -1e9
        for target in list(getattr(self, _afd('XrzyB2c='), {}).values()):
            if target is a:
                continue
            try:
                nm = getattr(target.spec, _afd('XrL7Bw=='), "")
            except Exception:
                continue
            if nm not in valid:
                continue

            if self._node_has_edges(a):
                continue
            if nm not in (_afd('12gSh4TC'), _afd('2XIsh67F')) and self._node_has_edges(target):
                continue
            try:
                gr = target.sceneBoundingRect()
            except Exception:
                continue
            if not gr.intersects(union):
                continue
            try:
                z = target.zValue()
            except Exception:
                z = 0
            if z > best_z:
                best_z = z
                best = target
        return best

    def update_drag_drop_highlight(self, dragged_nodes, preview_pos=None, include_group=True):

        if include_group:
            target_group = self._find_drop_target_group(dragged_nodes, preview_pos)
            prev_group = self._drag_drop_target_group
            if target_group is not prev_group:
                try:
                    if prev_group is not None:
                        prev_group.set_drag_drop_highlight(False)
                except Exception:
                    pass
                try:
                    if target_group is not None:
                        target_group.set_drag_drop_highlight(True)
                except Exception:
                    pass
                self._drag_drop_target_group = target_group

        try:
            target_node = self.find_merge_target_node(dragged_nodes, preview_pos)
        except Exception:
            target_node = None
        prev_node = self._drag_drop_target_node
        if target_node is not prev_node:
            try:
                if prev_node is not None:
                    prev_node.set_drag_drop_highlight(False)
            except Exception:
                pass
            try:
                if target_node is not None:
                    target_node.set_drag_drop_highlight(True)
            except Exception:
                pass
            self._drag_drop_target_node = target_node

    def finalize_drag_drop(self, dragged_nodes):

        target = self._drag_drop_target_group
        try:
            if target is not None:
                target.set_drag_drop_highlight(False)
        except Exception:
            pass
        self._drag_drop_target_group = None
        try:
            if self._drag_drop_target_node is not None:
                self._drag_drop_target_node.set_drag_drop_highlight(False)
        except Exception:
            pass
        self._drag_drop_target_node = None
        if target is None or not dragged_nodes:
            return None
        added_any = False
        for n in dragged_nodes:
            try:
                if n.node_id in target.child_node_ids:
                    continue
                if self.add_node_to_group(int(n.node_id), target.group_id):
                    added_any = True
            except Exception:
                pass
        return target if added_any else None
