"""运行中的画布高亮、动画、状态和边跟踪。"""
import os
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QGraphicsItem
from mainapp.zujian.lang_table import t as L
from .connections import FlowMarquee
from .theme import _afd


class RunVisuals:
    def _refresh_status_text(self):
        name = str(self.active_script or "").strip()
        if not name:
            txt = _afd('1k88i5TDGwrf91IB/ki2bk3C')
        else:
            bind = str(getattr(self, _afd('b7H/DHAjk+YpYZHFboBZ14w7hQ=='), "") or "").strip()
            if bind:
                txt = f"正在编辑：{name}    {bind}"
            else:
                txt = f"正在编辑：{name}"
        try:
            if hasattr(self, _afd('Vbf/Fn0kmt4ac4fBdg==')) and self.editing_label is not None:
                self.editing_label.setText(txt)
        except Exception:
            pass

    def _refresh_run_buttons(self):
        manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        run_btn = None
        stop_btn = None
        try:
            if hasattr(self, _afd('XbryBngvouIZfJHWdZlZ')) and self.middle_controls is not None:
                run_btn = self.middle_controls.buttons.get(_afd('2GwGirXG'))
                stop_btn = self.middle_controls.buttons.get(_afd('1VIKhLno'))
        except Exception:
            run_btn = None
            stop_btn = None
        active = getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), None)
        active_str = str(active or "").strip() if active else ""
        is_active = False
        cur_state = ""
        if manager is not None and active_str:
            try:
                is_active = bool(manager.is_active(active_str))
            except Exception:
                is_active = False
            try:
                cur_state = str(manager.state(active_str) or "")
            except Exception:
                cur_state = ""
        running_states = {
            getattr(self._engine_session_state, _afd('YobYLF0Eug=='), _afd('YobYLF0Eug==')),
            getattr(self._engine_session_state, _afd('Y4fXMEADs8Y='), _afd('Y4fXMEADs8Y=')),
            getattr(self._engine_session_state, _afd('Y4fZMkQDs8Y='), _afd('Y4fZMkQDs8Y=')),
            getattr(self._engine_session_state, _afd('dprYI1gDp8g4VQ=='), _afd('dprYI1gDp8g4VQ==')),
        }
        armed_state = getattr(self._engine_session_state, _afd('cYHbJ1A='), _afd('cYHbJ1A='))
        try:
            if run_btn is not None:
                run_btn.setEnabled(bool(active_str) and not is_active)
        except Exception:
            pass
        try:
            if stop_btn is not None:
                enable_stop = bool(active_str) and (
                    cur_state in running_states or cur_state == armed_state or is_active
                )
                stop_btn.setEnabled(enable_stop)
        except Exception:
            pass

        # 「搜索选定 / 打包为EXE / YOLO训练」都要先有脚本:
        # 没选中脚本时置灰; 已打开的 YOLO 工作台仍允许恢复。
        try:
            if hasattr(self, _afd('XbryBngvouIZfJHWdZlZ')) and self.middle_controls is not None:
                has_script = bool(active_str)
                for _key in (_afd('13kBh5vpGjrn90s+'), _afd('1loFh5jPGTnMV73h'),
                             _afd('aZzaLfzkUGbNkQ==')):
                    _btn = self.middle_controls.buttons.get(_key)
                    if _btn is not None:
                        _btn.setEnabled(has_script or (
                            _key == _afd('aZzaLfzkUGbNkQ==')
                            and getattr(self, '_af_yolo_workbench', None) is not None))
        except Exception:
            pass

    def _engine_set_tree_mark(self, name: str, marker: str, color: QColor):
        try:
            tree = self.script_list.tree
        except Exception:
            return
        if tree is None:
            return
        name_str = str(name or "").strip()
        if not name_str:
            return
        for i in range(tree.topLevelItemCount()):
            it = tree.topLevelItem(i)
            if it is None:
                continue
            try:
                cur = str(it.text(0) or "")
            except Exception:
                cur = ""
            base_name = cur
            if base_name.startswith(_afd('Gg==')):
                base_name = base_name[1:].lstrip()
            if base_name == name_str:
                try:
                    it.setText(0, name_str)
                except Exception:
                    pass
                try:
                    it.setForeground(0, QBrush(color))
                except Exception:
                    pass
                return

    def _engine_clear_tree_mark(self, name: str):
        try:
            tree = self.script_list.tree
        except Exception:
            return
        if tree is None:
            return
        name_str = str(name or "").strip()
        if not name_str:
            return
        for i in range(tree.topLevelItemCount()):
            it = tree.topLevelItem(i)
            if it is None:
                continue
            try:
                cur = str(it.text(0) or "")
            except Exception:
                cur = ""
            base_name = cur
            if base_name.startswith(_afd('Gg==')):
                base_name = base_name[1:].lstrip()
            if base_name == name_str:
                try:
                    it.setText(0, name_str)
                except Exception:
                    pass
                try:
                    it.setForeground(0, QBrush(QColor(128, 128, 128)))
                except Exception:
                    pass
                return

    def _engine_any_session_active(self) -> bool:

        mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if mgr is None:
            return False
        try:
            names = list(getattr(mgr, _afd('UbDiC2IvovIVYIzUboY='), lambda: ()) or ())
        except Exception:
            names = []
        if names:
            return True
        st_cls = getattr(self, _afd('b7b4BX0kmN4Fd5bXc5pE14s3kMkm'), None)
        running = {
            getattr(st_cls, _afd('YobYLF0Eug=='), _afd('YobYLF0Eug==')),
            getattr(st_cls, _afd('Y4fXMEADs8Y='), _afd('Y4fXMEADs8Y=')),
            getattr(st_cls, _afd('Y4fZMkQDs8Y='), _afd('Y4fZMkQDs8Y=')),
            getattr(st_cls, _afd('dprYI1gDp8g4VQ=='), _afd('dprYI1gDp8g4VQ==')),
            getattr(st_cls, _afd('cYHbJ1A='), _afd('cYHbJ1A=')),
        }
        try:
            for s in list(getattr(mgr, _afd('b6D1EH06ifI='), {}) or {}):
                try:
                    st = str(mgr.state(s) or "")
                    if st in running:
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    def _append_engine_diag(self, msg: str) -> None:

        try:
            import datetime
            import tempfile
            path = os.path.join(tempfile.gettempdir(), _afd('UbXJB3otlO8TTYHNe5IE5Jck'))
            with open(path, _afd('UQ=='), encoding=_afd('RafwTyw=')) as f:
                f.write(_afd('a/blPzRvjos=') % (
                    datetime.datetime.now().strftime(_afd('FYq7R3ln2OVWN62eP7gQras=')), msg))
        except Exception:
            pass

    def _engine_watchdog_tick(self) -> None:

        try:
            scene = getattr(self, _afd('Q7DzDHE='), None)
            if scene is None:
                return
            any_active = False
            try:
                any_active = bool(self._engine_any_session_active())
            except Exception:
                any_active = False
            recovered = False
            try:
                anim_on = bool(getattr(scene, _afd('b7b4BX0kmN4XfIzJe4FD55YckN43c4EP'), False))
            except Exception:
                anim_on = False
            if anim_on and not any_active:
                try:
                    self._engine_set_animation_active(False)
                except Exception:
                    pass
                try:
                    for e in list(scene.edges):
                        e.flow_particles = []
                        e.traversal_particles = []
                        e.update()
                except Exception:
                    pass
                try:
                    v = getattr(self, _afd('RrrzFQ=='), None)
                    if v is not None and getattr(v, _afd('b7HkC3AtmA=='), None) is not None:
                        v._bridge.runtimeStateChanged.emit()
                except Exception:
                    pass
                recovered = True
            try:
                locked = bool(getattr(scene, _afd('Vb3xC3ovou0ZcY7Bfg=='), False))
            except Exception:
                locked = False
            if locked and not any_active:
                try:
                    scene.engine_locked = False
                except Exception:
                    pass
                recovered = True
            if recovered:
                try:
                    ctx = []
                    try:
                        _mgr = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
                        _asc = getattr(_mgr, _afd('UbDiC2IvovIVYIzUboY='), None)
                        if callable(_asc):
                            _as_list = list(_asc() or ())
                        else:
                            _as_list = list(_asc or ())
                        ctx.append(_afd('Ub3/Dyk=') + str(anim_on))
                        ctx.append(_afd('XLz1CXEuwA==') + str(locked))
                        ctx.append(_afd('Ub3vPXUpiegAd9g=') + str(any_active))
                        ctx.append(_afd('UbDiC2IvovIVYIzUboYX') + repr(_as_list))
                        ctx.append(_afd('Qqb4Fn0nmN4FcZfNaoFZtQ==') + repr(sorted(getattr(self, _afd('b7b4BX0kmN4EZ4vQc5hP15kghdQ1f6gZU6H/EmA5'), set()) or set())))
                    except Exception:
                        pass
                    self._append_engine_diag(_afd('U7L4FHU53eADZoqJaJBJ544mg9gnOt8ZRKb1CTQvk+YffICEaYFL/J1qy50=') + _afd('EA==').join(ctx))
                except Exception:
                    pass
                try:
                    self.view.show_toast(L(_afd('RbrJAXUki+AFTYTRbpp1+p0gnssmaA==')), duration=2500)
                except Exception:
                    pass
                try:
                    self._refresh_status_text()
                except Exception:
                    pass
        except Exception:
            pass

    def _engine_lock_canvas(self, locked: bool) -> None:

        if locked:
            try:
                self.scene.engine_locked = True
            except Exception:
                pass
            return

        try:
            if self._engine_any_session_active():
                return
        except Exception:
            pass
        try:
            self.scene.engine_locked = False
        except Exception:
            pass

    def _clear_run_selection(self):

        try:
            self.scene.clearSelection()
        except Exception:
            pass
        try:
            v = getattr(self, _afd('RrrzFQ=='), None)
            if v is not None:
                nm = getattr(v, _afd('b735BnEVkO4Sd4k='), None)
                em = getattr(v, _afd('b7byBXEVkO4Sd4k='), None)
                gm = getattr(v, _afd('b7TkDWE6ouwZdoDI'), None)
                if nm is not None and hasattr(nm, _afd('RLzjAXwVjuQad4bQc5pE+w==')):
                    nm.touch_selections()
                if em is not None and hasattr(em, _afd('RLzjAXwVjuQad4bQc5pE+w==')):
                    em.touch_selections()
                if gm is not None:
                    try:
                        for row in range(len(gm._ids)):
                            gm._emit_data_changed(row, _afd('Q7b6B3c+mOU='))
                    except Exception:
                        pass
        except Exception:
            pass

    def _engine_set_animation_active(self, on: bool) -> None:

        try:
            self.scene._engine_animation_active = bool(on)
            if bool(on):
                try:
                    self.scene.ensure_anim_timer()
                except Exception:
                    pass
                try:
                    nids, cids = self._collect_running_plan_node_ids()
                    self.scene._running_plan_node_ids = nids
                    self.scene._running_plan_card_ids = cids
                except Exception:
                    try:
                        self.scene._running_plan_node_ids = set()
                    except Exception:
                        pass
                    try:
                        self.scene._running_plan_card_ids = set()
                    except Exception:
                        pass

                try:
                    plan_nids = set(getattr(self.scene, _afd('b6HjDHojk+YpYonFdKpE55wmrtQnaQ=='), set()) or set())
                    plan_cids = set(getattr(self.scene, _afd('b6HjDHojk+YpYonFdKpJ6YonrtQnaQ=='), set()) or set())
                    for n in list(self.scene.nodes.values()):
                        try:
                            n_nid = str(getattr(n, _afd('XrzyB0sjmQ=='), "") or "")
                            n_cid = str(getattr(n, _afd('U7LkBksjmQ=='), "") or "")
                            in_plan = (
                                (n_nid and n_nid in plan_nids)
                                or (n_cid and n_cid in plan_cids)
                            )
                            if not in_plan:

                                continue
                            try:

                                if not hasattr(n, _afd('b6D3FHEuouIXcY3BRZhF7J0=')):
                                    n._saved_cache_mode = int(n.cacheMode())
                            except Exception:
                                pass
                            try:
                                n.setCacheMode(QGraphicsItem.NoCache)
                            except Exception:
                                pass
                            try:
                                n.update()
                            except Exception:
                                pass
                        except Exception:
                            pass
                    for e in list(self.scene.edges):
                        try:
                            e.update()
                        except Exception:
                            pass
                except Exception:
                    pass
            else:
                try:
                    self.scene._running_plan_node_ids = set()
                except Exception:
                    pass
                try:
                    self.scene._running_plan_card_ids = set()
                except Exception:
                    pass

                try:
                    for n in list(self.scene.nodes.values()):
                        try:
                            try:
                                saved = getattr(n, _afd('b6D3FHEuouIXcY3BRZhF7J0='), None)
                                if saved is not None:
                                    n.setCacheMode(saved)
                                try:
                                    del n._saved_cache_mode
                                except Exception:
                                    pass
                            except Exception:
                                pass
                            try:
                                n.update()
                            except Exception:
                                pass
                        except Exception:
                            pass
                    for e in list(self.scene.edges):
                        try:
                            e.update()
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass

    def _collect_running_plan_node_ids(self) -> tuple[set, set]:

        node_ids: set = set()
        card_ids: set = set()
        manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if manager is None:
            return node_ids, card_ids

        try:
            active_names = set(getattr(manager, _afd('UbDiC2IvovIVYIzUboY='), lambda: ()) or ())
        except Exception:
            active_names = set()
        try:
            running_states = {
                getattr(self._engine_session_state, _afd('YobYLF0Eug=='), _afd('YobYLF0Eug==')),
                getattr(self._engine_session_state, _afd('Y4fXMEADs8Y='), _afd('Y4fXMEADs8Y=')),
                getattr(self._engine_session_state, _afd('Y4fZMkQDs8Y='), _afd('Y4fZMkQDs8Y=')),
                getattr(self._engine_session_state, _afd('dprYI1gDp8g4VQ=='), _afd('dprYI1gDp8g4VQ==')),
            }
        except Exception:
            running_states = set()

        try:
            scripts = getattr(manager, _afd('b6D1EH06ifI='), {}) or {}
        except Exception:
            scripts = {}
        for name, rec in scripts.items():
            try:
                state = str(manager.state(name) or "")
            except Exception:
                state = ""
            if state not in running_states:
                continue
            try:
                plan = getattr(rec, _afd('QL/3DA=='), None)
                nodes_map = getattr(plan, _afd('XrzyB2c='), {}) or {}
                for nid, plan_node in nodes_map.items():
                    try:
                        node_ids.add(str(nid))
                    except Exception:
                        pass
                    try:
                        cid = str(getattr(plan_node, _afd('U7LkBksjmQ=='), "") or "")
                        if cid:
                            card_ids.add(cid)
                    except Exception:
                        pass
            except Exception:
                continue
        return node_ids, card_ids

    def _engine_apply_running_visual(self, script_name: str, *, start_flow: bool = True) -> None:

        name = str(script_name or "").strip()
        if not name:
            return
        active_str = str(getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), "") or "").strip()
        if active_str != name:

            self._engine_runtime_active_scripts.add(name)
            self._engine_lock_canvas(True)
            return
        self._engine_runtime_active_scripts.add(name)
        self._engine_lock_canvas(True)
        try:
            scene = self.scene
            if start_flow:

                self._engine_set_animation_active(True)

                try:
                    flow_enabled = bool(getattr(scene, _afd('b7b4BX0kmN4QforTRZBE6ZovlNk='), True))
                except Exception:
                    flow_enabled = True
                if flow_enabled:
                    try:
                        fc = getattr(scene, _afd('Vr/5FUspku8CYIrIdpBY'), None)
                        if fc is None:
                            fc = FlowMarquee(scene)
                            scene.flow_controller = fc
                        if not fc.is_active():
                            fc.start()
                    except Exception:
                        pass
        except Exception:
            pass

    def _engine_clear_running_visual(self, script_name: str) -> None:

        name = str(script_name or "").strip()
        if not name:
            return
        self._engine_runtime_active_scripts.discard(name)
        try:
            scene = self.scene
            try:
                fc = getattr(scene, _afd('Vr/5FUspku8CYIrIdpBY'), None)
                if fc is not None:
                    fc.stop()
            except Exception:
                pass
            for e in list(scene.edges):
                try:
                    e.flow_particles = []
                except Exception:
                    pass
                try:
                    e.traversal_particles = []
                except Exception:
                    pass
                try:
                    e.update()
                except Exception:
                    pass
            try:
                for n in list(scene.nodes.values()):
                    try:
                        n.perimeter_particles = []
                    except Exception:
                        pass
                    try:
                        n.update()
                    except Exception:
                        pass
            except Exception:
                pass
        except Exception:
            pass

        try:
            still_running = False
            try:
                for sn in self._engine_runtime_active_scripts:
                    pass
            except Exception:
                still_running = False
            if not still_running:
                self._engine_set_animation_active(False)
        except Exception:
            pass
        try:
            self._engine_lock_canvas(False)
        except Exception:
            pass

    def _engine_find_edge(self, src_node_id, src_port, dst_node_id, dst_port):

        scene = self.scene
        sn = str(src_node_id or "")
        dn = str(dst_node_id or "")
        if not sn and not dn:
            return None
        for e in list(scene.edges):
            try:
                sp = getattr(e, _afd('Q6f3EGAVje4EZg=='), None)
                ep = getattr(e, _afd('Vb3yPWQlj/U='), None)
                if sp is None or ep is None:
                    continue
                sp_node = str(getattr(getattr(sp, _afd('XrzyBw=='), None), _afd('XrzyB0sjmQ=='), "") or "")
                ep_node = str(getattr(getattr(ep, _afd('XrzyBw=='), None), _afd('XrzyB0sjmQ=='), "") or "")
                if sn and sp_node != sn:
                    continue
                if dn and ep_node != dn:
                    continue
                if src_port is not None:
                    if str(getattr(sp, _afd('XrL7Bw=='), "") or "") != str(src_port):
                        continue
                if dst_port is not None:
                    if str(getattr(ep, _afd('XrL7Bw=='), "") or "") != str(dst_port):
                        continue
                return e
            except Exception:
                continue
        return None

    def _engine_handle_edge_traversal(self, details) -> None:

        if not isinstance(details, dict):
            return
        try:
            src_node = details.get(_afd('Q7zjEHcvou8ZdoA='))
            src_port = details.get(_afd('Q7zjEHcvovEZYJE='))
            dst_node = details.get(_afd('RLLkBXE+ou8ZdoA='))
            dst_port = details.get(_afd('RLLkBXE+ovEZYJE='))
        except Exception:
            src_node = src_port = dst_node = dst_port = None
        try:
            e = self._engine_find_edge(src_node, src_port, dst_node, dst_port)
        except Exception:
            e = None
        if e is None:
            return
        try:
            e.push_traversal_particle(duration=0.85)
            e.set_runtime_highlight(True)
        except Exception:
            pass
        try:
            self.scene.ensure_anim_timer()
        except Exception:
            pass

    def _engine_find_node(self, node_id):
        node_id_str = str(node_id or "").strip()
        if not node_id_str:
            return None
        try:
            nodes = getattr(self.scene, _afd('XrzyB2c='), {}) or {}
        except Exception:
            nodes = {}
        for n in nodes.values():
            try:
                if str(getattr(n, _afd('XrzyB0sjmQ=='), "") or "") == node_id_str:
                    return n
            except Exception:
                continue
        return None

    def _engine_flash_node(self, node):

        if node is None:
            return
        try:
            node.begin_runtime_activation()
        except Exception:
            pass
        try:
            node.update()
        except Exception:
            pass

    def _engine_unflash_node(self, node):
        if node is None:
            return
        try:
            node.end_runtime_activation()
        except Exception:
            pass
        try:
            node.update()
        except Exception:
            pass
