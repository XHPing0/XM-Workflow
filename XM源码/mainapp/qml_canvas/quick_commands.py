"""Selection, keyboard actions, clipboard, card drops and shortcuts."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from mainapp.zujian.lang_table import t as L
from .quick_style import SCALE_BASE


HOTKEY_SETTINGS = {
    'group': '热键编组',
    'ungroup': '热键解组',
    'copy': '热键复制',
    'paste': '热键粘贴',
    'select_all': '热键全选',
    'rename': '热键重命名',
    'delete': '热键删除',
}


class CanvasCommands:
    def _select_item_or_point(self, item_id, scene_x, scene_y, modifiers):
        scene = self._scene
        if scene is None:
            return
        modifier_mask = int((Qt.ControlModifier | Qt.ShiftModifier).value)
        additive = bool(int(modifiers) & modifier_mask)
        target = None
        text_id = str(item_id or "").strip()
        if text_id:
            try:
                target = scene.nodes.get(int(text_id))
            except Exception:
                target = None
            if target is None:
                try:
                    target = scene.groups.get(text_id)
                except Exception:
                    target = None
        if target is None:
            point = QPointF(float(scene_x), float(scene_y))
            try:
                candidates = scene.items(point)
            except Exception:
                candidates = []
            known_nodes = set((getattr(scene, 'nodes', {}) or {}).values())
            known_edges = set(getattr(scene, 'edges', []) or [])
            known_groups = set((getattr(scene, 'groups', {}) or {}).values())
            for candidate in candidates:
                if candidate in known_nodes or candidate in known_edges or candidate in known_groups:
                    target = candidate
                    break
        try:
            if not additive:
                scene.clearSelection()
            if target is not None:
                target.setSelected(not target.isSelected() if additive else True)
        except Exception:
            pass
        self._node_model.touch_selections()
        self._edge_model.touch_selections()
        try:
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row, 'selected')
        except Exception:
            pass
        self.update_mouse_status()

    def _select_at(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            items = scene.items(sp)
        except Exception:
            items = []
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        sel = None
        for it in items:
            try:
                if _NI is not None and isinstance(it, _NI):
                    sel = it
                    break
                if _EI is not None and isinstance(it, _EI):
                    sel = it
                    break
                if _GI is not None and isinstance(it, _GI):
                    sel = it
                    break
            except Exception:
                pass
        try:
            scene.clearSelection()
            if sel is not None:
                sel.setSelected(True)
        except Exception:
            pass
        self._request_full_refresh()

    def _select_in_rect(self, viewX1, viewY1, viewX2, viewY2):
        scene = self._scene
        if scene is None:
            return
        try:
            sp1 = self.mapToScene(QPointF(float(viewX1), float(viewY1)))
            sp2 = self.mapToScene(QPointF(float(viewX2), float(viewY2)))
        except Exception:
            return
        try:
            rect = QRectF(sp1, sp2).normalized()
        except Exception:
            rect = QRectF()
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        try:
            scene.clearSelection()
        except Exception:
            pass
        try:
            items = scene.items(rect, Qt.IntersectsItemShape)
        except Exception:
            items = []
        for it in items:
            try:
                if _NI is not None and isinstance(it, _NI):
                    it.setSelected(True)
                elif _EI is not None and isinstance(it, _EI):
                    it.setSelected(True)
                elif _GI is not None and isinstance(it, _GI):
                    it.setSelected(True)
            except Exception:
                pass
        self._request_full_refresh()

    def _delete_selection(self):
        scene = self._scene
        if scene is None:
            return

        try:
            if bool(getattr(self, '_delete_confirm_enabled', False)):
                from PySide6.QtWidgets import QMessageBox
                ret = QMessageBox.question(self, L('cv_delete_title'), L('cv_delete_confirm'))
                if ret != QMessageBox.Yes:
                    return
        except Exception:
            pass
        try:
            if hasattr(scene, 'remove_selected'):
                scene.remove_selected()
        except Exception:
            pass
        self._request_full_refresh()

    def set_delete_confirm_enabled(self, enabled: bool):

        try:
            self._delete_confirm_enabled = bool(enabled)
        except Exception:
            pass

    def set_low_detail_enabled(self, enabled: bool):

        try:
            v = SCALE_BASE * 0.8 if bool(enabled) else 0.0
            self._bridge._set_low_detail_threshold(v)
        except Exception:
            pass

    def set_ui_font_scale(self, scale):

        try:
            self._bridge._set_ui_font_scale(float(scale))
        except Exception:
            pass

    def _select_all(self):
        scene = self._scene
        if scene is None:
            return
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        try:
            for it in scene.items():
                try:
                    if _NI is not None and isinstance(it, _NI):
                        it.setSelected(True)
                    elif _EI is not None and isinstance(it, _EI):
                        it.setSelected(True)
                    elif _GI is not None and isinstance(it, _GI):
                        it.setSelected(True)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.append_mouse_log(L('cv_select_all'))
        except Exception:
            pass
        self._request_full_refresh()

    def _create_group_at(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        try:
            sel = scene.selectedItems()
        except Exception:
            sel = []
        if not sel:
            try:
                self.show_toast(L('cv_group_first'), duration=1500)
            except Exception:
                pass
            return
        try:
            grp = scene.create_group_from_selection()
            if grp is not None:
                self.show_toast(L('cv_group_created').format(name=getattr(grp, 'name', "")), duration=1500)
        except Exception:
            pass
        self._request_full_refresh()

    def _ungroup_selected(self):
        scene = self._scene
        if scene is None:
            return
        try:
            cnt = 0
            if hasattr(scene, 'ungroup_selected'):
                cnt = int(scene.ungroup_selected() or 0)
        except Exception:
            cnt = 0
        try:
            if cnt > 0:
                self.show_toast(L('cv_ungrouped').format(count=cnt), duration=1500)
        except Exception:
            pass
        self._request_full_refresh()

    def _key_action(self, name):
        scene = self._scene
        if scene is None:
            return
        try:
            n = str(name or "").lower()
        except Exception:
            n = ""
        if not n:
            return
        try:
            locked = bool(getattr(scene, 'engine_locked', False))
        except Exception:
            locked = False
        if locked:
            try:
                self.show_toast(L('cv_running_locked'), duration=1500)
            except Exception:
                pass
            return
        if n in ('delete', 'del', 'backspace'):
            self._delete_selection()
            return
        if n in ('select_all', 'selectall', 'ctrl_a'):
            self._select_all()
            return
        if n in ('copy', 'ctrl_c'):
            self._copy_selection()
            return
        if n in ('paste', 'ctrl_v'):
            self._paste_from_clipboard()
            return
        if n in ('group', 'ctrl_g'):
            self._create_group_at(0.0, 0.0)
            return
        if n in ('ungroup', 'ctrl_shift_g'):
            self._ungroup_selected()
            return
        if n == 'f2':
            for item in list(scene.selectedItems() or []):
                if hasattr(item, 'begin_rename'):
                    try:
                        item.begin_rename(self)
                    except Exception:
                        pass
                    break
            return
        if n in ('arrow_up', 'up', 'up_10'):
            try:
                self._nudge_selection(0.0, -10.0 if n.endswith('_10') else -1.0)
            except Exception:
                pass
            return
        if n in ('arrow_down', 'down', 'down_10'):
            try:
                self._nudge_selection(0.0, 10.0 if n.endswith('_10') else 1.0)
            except Exception:
                pass
            return
        if n in ('arrow_left', 'left', 'left_10'):
            try:
                self._nudge_selection(-10.0 if n.endswith('_10') else -1.0, 0.0)
            except Exception:
                pass
            return
        if n in ('arrow_right', 'right', 'right_10'):
            try:
                self._nudge_selection(10.0 if n.endswith('_10') else 1.0, 0.0)
            except Exception:
                pass
            return
        if n == 'fit':
            try:
                self.fitInView(self.itemsBounding(), Qt.KeepAspectRatio)
                self.centerOn(self.itemsBounding().center())
            except Exception:
                pass
            return

    def _nudge_selection(self, dx, dy):
        scene = self._scene
        if scene is None:
            return
        try:
            from mainapp.ui import NodeItem as _NI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _GI = None
        try:
            sel = scene.selectedItems()
        except Exception:
            sel = []
        for it in sel:
            try:
                if _NI is not None and isinstance(it, _NI):
                    old = it.pos()
                    it.setPos(QPointF(float(old.x()) + float(dx), float(old.y()) + float(dy)))
                elif _GI is not None and isinstance(it, _GI):
                    fn = getattr(it, 'nudge', None)
                    if callable(fn):
                        try:
                            fn(float(dx), float(dy))
                        except Exception:
                            pass
            except Exception:
                pass
        self._request_full_refresh()

    def _cycle_node_info(self, node_id, key, step):
        scene = self._scene
        if scene is None:
            return
        try:
            node = scene.nodes.get(int(node_id))
        except Exception:
            node = None
        if node is None:
            return
        target = None
        for row in list(getattr(node, 'info_rows', []) or []):
            if str(getattr(row, '_param_key', "") or "") == str(key or ""):
                target = row
                break
        if target is None:
            return
        options = list(getattr(target, '_options', None) or [])
        if not options:
            return
        params = getattr(node, 'params', None)
        if not isinstance(params, dict):
            params = {}
            node.params = params
        if str(key) == '反向判断':
            current = '反' if bool(params.get('反向判断', False)) else '正'
        else:
            current = str(params.get(str(key), "") or "")
        try:
            index = options.index(current)
        except Exception:
            index = 0
        value = str(options[(index + int(step)) % len(options)])
        try:
            if value == '后台模式' and str(key or "") in {'输入模式', '识别模式', '识图模式'}:
                name = ""
                try:
                    name = str(getattr(node, 'workflow_name', None) or "").strip()
                except Exception:
                    name = ""
                if not name:
                    try:
                        sc = node.scene()
                        name = str(getattr(sc, 'active_workflow_name', None) or "").strip() if sc is not None else ""
                    except Exception:
                        name = ""
                try:
                    from mainapp.zujian.window_target_store import load_window_bindings
                    if not load_window_bindings():
                        try:
                            self.show_toast(L('cv_bind_target_tip'), duration=2000)
                        except Exception:
                            pass
                        return
                except Exception:
                    pass
        except Exception:
            pass
        if str(key) == '反向判断':
            params['反向判断'] = value == '反'
        else:
            params[str(key)] = value
        try:
            if str(getattr(getattr(node, 'spec', None), 'name', "") or "") == '延迟' and str(key or "") == '延迟模式':
                if value == '固定延迟':
                    params.pop('抖动最小值', None)
                    params.pop('抖动最大值', None)
                else:
                    params.pop('时长', None)
        except Exception:
            pass
        try:
            if str(getattr(getattr(node, 'spec', None), 'name', "") or "") == 'OCR' and str(key or "") == '操作模式':
                if value in {'提取文字', '提取文本'}:
                    params.pop('识别文本', None)
        except Exception:
            pass
        try:
            node.update()
        except Exception:
            pass
        try:
            callback = getattr(scene, '_dirty_callback', None)
            if callback:
                callback()
        except Exception:
            pass
        self._request_full_refresh()

    def _cycle_info(self):
        scene = self._scene
        if scene is None:
            return
        self._cycle_info_index = (self._cycle_info_index + 1) % 4
        idx = self._cycle_info_index
        try:
            if hasattr(scene, 'set_low_detail'):
                scene.set_low_detail(idx == 0)
        except Exception:
            pass

    def _handle_drop(self, spec_name, pos):
        scene = self._scene
        if scene is None:
            return
        try:
            pt = pos
        except Exception:
            pt = None
        try:
            sp = self.mapToScene(QPointF(float(pt.x()), float(pt.y()))) if pt is not None else self.suggest_center_position()
        except Exception:
            try:
                sp = self.suggest_center_position()
            except Exception:
                sp = QPointF(0.0, 0.0)
        try:
            vp_rect = self.rect()
            tl = self.mapToScene(QPointF(vp_rect.left(), vp_rect.top()))
            br = self.mapToScene(QPointF(vp_rect.right(), vp_rect.bottom()))
            visible_rect = QRectF(tl, br)
            node_w = 200.0
            node_h = 260.0
            if self._fusion:
                from .fusion_graph import SIZES
                node_w, node_h = SIZES.get(str(spec_name).strip(), (node_w, node_h))
            margin = 10.0
            clamped_x = max(
                visible_rect.left() + margin,
                min(float(sp.x()), visible_rect.right() - node_w - margin),
            )
            clamped_y = max(
                visible_rect.top() + margin,
                min(float(sp.y()), visible_rect.bottom() - node_h - margin),
            )
            sp = QPointF(clamped_x, clamped_y)
        except Exception:
            pass
        try:
            wf = getattr(scene, 'active_workflow_name', None)
            node = scene.add_node(str(spec_name or "").strip(), sp, wf)
            if node is None:
                self._request_full_refresh()
        except Exception:
            pass

    def _copy_selection(self):

        scene = self._scene
        if scene is None:
            return
        try:
            locked = bool(getattr(scene, 'engine_locked', False))
        except Exception:
            locked = False
        if locked:
            return
        nodes = []
        for it in list(scene.selectedItems() or []):
            if hasattr(it, 'node_id') and hasattr(it, 'spec') and hasattr(it, 'params'):
                nodes.append(it)
        if not nodes:
            return
        from mainapp.ui import copy_nodes_to_clipboard
        n = copy_nodes_to_clipboard(scene, nodes)
        if n > 0:
            try:
                self.show_toast(L('cv_copied').format(count=n), duration=1500)
            except Exception:
                pass

    def _paste_from_clipboard(self, scene_x=None, scene_y=None):

        scene = self._scene
        if scene is None:
            return
        try:
            locked = bool(getattr(scene, 'engine_locked', False))
        except Exception:
            locked = False
        if locked:
            try:
                self.show_toast(L('cv_running_locked'), duration=1500)
            except Exception:
                pass
            return
        wf = str(getattr(scene, 'active_workflow_name', "") or "").strip()
        if not wf:
            try:
                self.show_toast(L('cv_need_script'), duration=1500)
            except Exception:
                pass
            return
        if scene_x is None or scene_y is None:
            try:
                pos = self.suggest_center_position()
            except Exception:
                pos = QPointF(0.0, 0.0)
        else:
            pos = QPointF(float(scene_x), float(scene_y))
        from mainapp.ui import paste_cards_from_clipboard
        nodes = paste_cards_from_clipboard(scene, pos)
        if not nodes:
            try:
                self.show_toast(L('cv_clipboard_empty'), duration=1500)
            except Exception:
                pass
            return
        try:
            scene.clearSelection()
            for n in nodes:
                try:
                    n.setSelected(True)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.show_toast(L('cv_pasted').format(count=len(nodes)), duration=1500)
        except Exception:
            pass

    def _clipboard_has_cards(self):

        try:
            import json as _json
            from PySide6.QtWidgets import QApplication
            mime = QApplication.clipboard().mimeData()
            text = ""
            if mime is not None and mime.hasFormat('application/x-af-card'):
                text = bytes(mime.data('application/x-af-card')).decode('utf-8', errors='ignore')
            if not text:
                text = str(QApplication.clipboard().text() or "")
            data = _json.loads(text or "")
            return isinstance(data, dict) and data.get('af_card_clipboard') == 1 and bool(data.get('cards'))
        except Exception:
            return False

    def refresh_hotkeys(self):

        try:
            from mainapp.zujian import app_settings
            from mainapp.zujian.hotkey_config import DEFAULT_HOTKEYS, hotkey_to_qt
            s = app_settings.load_settings()
        except Exception:
            s = {}
        mapping = {}
        for action, setting_key in HOTKEY_SETTINGS.items():
            text = None
            try:
                text = s.get(setting_key)
            except Exception:
                text = None
            qt = None
            try:
                qt = hotkey_to_qt(text)
            except Exception:
                qt = None
            if qt is None:

                try:
                    qt = hotkey_to_qt(DEFAULT_HOTKEYS.get(setting_key))
                except Exception:
                    qt = None
            if qt is not None:
                mapping[action] = qt
        self._hotkey_map = mapping

        try:
            ctx = self.rootContext()
            if ctx is not None:
                qml_map = {a: [m, k] for a, (m, k) in mapping.items()}
                ctx.setContextProperty('afHotkeyMap', qml_map)
        except Exception:
            pass

        try:
            from mainapp.script_engine.hotkeys import hotkeys_enabled as _hk_enabled
            self.set_hotkeys_enabled_ui(bool(_hk_enabled()))
        except Exception:
            pass

    def set_hotkeys_enabled_ui(self, enabled: bool):

        try:
            ctx = self.rootContext()
            if ctx is not None:
                ctx.setContextProperty('afHotkeysEnabled', bool(enabled))
        except Exception:
            pass

    def _match_hotkey(self, event):

        try:
            from mainapp.zujian.hotkey_config import qt_event_matches
        except Exception:
            return None
        for action, (mods, key) in self._hotkey_map.items():
            try:
                if qt_event_matches(event, mods, key):
                    return action
            except Exception:
                continue

        try:
            del_entry = self._hotkey_map.get('delete')
            if del_entry is not None:
                del_mods, del_key = del_entry
                if del_key in (int(Qt.Key_Delete), int(Qt.Key_Backspace)) and \
                        int(event.key()) in (int(Qt.Key_Delete), int(Qt.Key_Backspace)):
                    mask = int((Qt.ControlModifier | Qt.ShiftModifier | Qt.AltModifier | Qt.MetaModifier).value)
                    em = int(event.modifiers().value)
                    if (em & mask) == int(del_mods):
                        return 'delete'
        except Exception:
            pass
        return None

    def _dispatch_hotkey_action(self, action, event):

        scene = self._scene
        try:
            if action == 'group':
                self._create_group_at(0.0, 0.0)
            elif action == 'ungroup':
                self._ungroup_selected()
            elif action == 'copy':
                self._copy_selection()
            elif action == 'paste':
                self._paste_from_clipboard()
            elif action == 'select_all':
                self._select_all()
            elif action == 'rename':
                try:
                    sel = scene.selectedItems() if scene is not None else []
                except Exception:
                    sel = []
                for it in sel:
                    try:
                        from mainapp.ui import GroupFrameItem as _GI
                    except Exception:
                        _GI = None
                    if _GI is not None and isinstance(it, _GI):
                        try:
                            fn = getattr(it, 'begin_rename', None)
                            if callable(fn):
                                fn(self)
                        except Exception:
                            pass
                        break
            elif action == 'delete':
                self._delete_selection()
        except Exception:
            pass

    def _event_has_shift(self, event) -> bool:

        try:
            return bool(int(event.modifiers().value) & int(Qt.ShiftModifier.value))
        except Exception:
            return False
