"""Synchronize scene changes, frame ticks, selection and localized text."""
from __future__ import annotations

import shiboken6
import time
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from .quick_style import current_theme_name


class CanvasRefresh:
    def _refresh_theme_state(self):
        try:
            theme_name = current_theme_name()
            if theme_name != self._bridge._theme:
                self._bridge._theme = theme_name
                self._node_model._icon_cache.clear()

                for row in range(len(self._node_model._ids)):
                    self._node_model._emit_data_changed(row)
                for row in range(len(self._edge_model._ids)):
                    self._edge_model._emit_data_changed(row)
                for row in range(len(self._group_model._ids)):
                    self._group_model._emit_data_changed(row)
                self._bridge._emit_property('themeChanged')

                try:
                    self._bridge.edgePaintDataChanged.emit()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            scene = self._scene
            if scene is not None:
                ge = bool(getattr(scene, 'grid_enabled', True))
                gs = float(getattr(scene, 'grid_step', 20) or 20)
                if ge != self._bridge._gridEnabled:
                    self._bridge._gridEnabled = ge
                    self._bridge._emit_property('gridChanged')
                if abs(gs - self._bridge._gridStep) > 1e-9:
                    self._bridge._gridStep = gs
                    self._bridge._emit_property('gridChanged')
                el = bool(getattr(scene, 'engine_locked', False))
                if el != self._bridge._engineLocked:
                    self._bridge._engineLocked = el
                    self._bridge._emit_property('engineLockChanged')
        except Exception:
            pass

    def _on_scene_dirty(self):

        try:
            scene = self._scene
            if scene is not None:
                scene._quick_dirty_flag = True
        except Exception:
            pass
        callback = self._scene_dirty_callback
        if callback is not None:
            try:
                callback()
            except Exception:
                pass
        self._request_full_refresh()

    def _on_scene_selection_changed(self):

        try:
            if not shiboken6.isValid(self._node_model) or not shiboken6.isValid(self._edge_model):
                return
        except Exception:
            return
        self._node_model.touch_selections()
        self._edge_model.touch_selections()
        try:
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row, 'selected')
        except Exception:
            pass
        self.update_mouse_status()

    def _scene_tick(self):

        try:
            btns = QApplication.mouseButtons()
            if not (btns & (Qt.LeftButton | Qt.MiddleButton | Qt.RightButton)):
                healed = False
                if self._node_drag_active_id is not None:
                    try:
                        self._end_node_drag(int(self._node_drag_active_id))
                    except Exception:
                        pass
                    healed = True
                if self._group_drag_active_id is not None:
                    try:
                        self._end_group_drag()
                    except Exception:
                        pass
                    healed = True
                if self._pan_active:
                    try:
                        self._end_pan()
                    except Exception:
                        pass
                    healed = True
                if healed:
                    try:
                        self._bridge.dragStateChanged.emit()
                    except Exception:
                        pass
                    try:
                        self._last_refresh_token = -1
                    except Exception:
                        pass
        except Exception:
            pass

        if (self._node_drag_active_id is None and self._group_drag_active_id is None
                and not self._pan_active
                and not bool(getattr(self._scene, '_engine_animation_active', False))):

            skip_refresh = False
            try:
                scene = self._scene
                dirty = bool(getattr(scene, '_quick_dirty_flag', False))
                try:
                    scene._quick_dirty_flag = False
                except Exception:
                    pass

                if (not dirty
                        and not bool(getattr(scene, '_engine_animation_active', False))
                        and self._refresh_token == self._last_refresh_token):
                    self._idle_ticks += 1
                    if self._idle_ticks < 10:
                        skip_refresh = True
                    else:
                        self._idle_ticks = 0
            except Exception:
                skip_refresh = False
            if not skip_refresh:
                try:
                    self._do_full_refresh()
                except Exception:
                    pass
                try:
                    self._last_refresh_token = self._refresh_token
                except Exception:
                    pass
        try:
            scene = self._scene

            plan_set = getattr(scene, '_running_plan_node_ids', set()) or set()
            card_set = getattr(scene, '_running_plan_card_ids', set()) or set()
            flow_set = getattr(scene, '_last_flow_edges', set()) or set()
            sig_key = (
                bool(getattr(scene, '_engine_animation_active', False)),
                id(plan_set), id(card_set), id(flow_set),
                len(plan_set), len(card_set), len(flow_set),
            )
            sig_cache = getattr(self, '_runtime_sig_cache', None)
            if sig_cache is not None and sig_cache[0] == sig_key:
                signature = sig_cache[1]
            else:
                signature = (
                    bool(getattr(scene, '_engine_animation_active', False)),
                    tuple(sorted(str(v) for v in plan_set)),
                    tuple(sorted(str(v) for v in card_set)),
                    tuple(sorted(id(v) for v in flow_set)),
                )
                self._runtime_sig_cache = (sig_key, signature)
            if signature != self._runtime_signature:
                old = self._runtime_signature
                self._runtime_signature = signature
                if old is None:

                    for row in range(len(self._node_model._ids)):
                        self._node_model._emit_data_changed(row, 'running')
                    for row in range(len(self._edge_model._ids)):
                        self._edge_model._emit_data_changed(row, 'active')
                else:

                    try:
                        changed_node = (set(old[1]) | set(old[2])) ^ (set(signature[1]) | set(signature[2]))
                        changed_edge = set(old[3]) ^ set(signature[3])
                        if changed_node:
                            for row, nid in enumerate(self._node_model._ids):
                                if str(nid) in changed_node:
                                    self._node_model._emit_data_changed(row, 'running')
                        if changed_edge:
                            for row, eid in enumerate(self._edge_model._ids):
                                if eid in changed_edge:
                                    self._edge_model._emit_data_changed(row, 'active')
                    except Exception:
                        for row in range(len(self._node_model._ids)):
                            self._node_model._emit_data_changed(row, 'running')
                        for row in range(len(self._edge_model._ids)):
                            self._edge_model._emit_data_changed(row, 'active')

                try:
                    self._bridge.runtimeStateChanged.emit()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            self._refresh_theme_state()
        except Exception:
            pass

    def _schedule_next_tick(self):
        try:
            self._scene_poll_timer.start()
        except Exception:
            pass

    def _perf_diag_tick(self):
        """每秒一次: 上一拍是不是卡了很久? 卡了就把场景节拍重新拉起来。

        (名字保留 —— 它原来承担的是诊断埋点的入口, 现在只剩这条保命逻辑。
         改名要同步 setInterval 的连接, 收益为零。)
        """
        try:
            now = time.monotonic()
            jitter_ms = None
            if self._perf_last is not None:
                jitter_ms = (now - self._perf_last) * 1000.0 - 1000.0
                if jitter_ms > 400.0:
                    # 卡顿超过 400ms: 场景节拍很可能停在半路 —— 重新拉起来。
                    # (这里原来还会往 %TEMP% 写一行"stall ~Nms"做取证, 已删除:
                    #  取证用的日志按要求全部去掉了, 这条保命动作与日志无关。)
                    try:
                        self._schedule_next_tick()
                    except Exception:
                        pass
            self._perf_last = now
            # (原来还有一行 self._perf_diag_feed(jitter_ms): 那是埋点入口。)
        except Exception:
            pass

    def _do_raf_step(self):
        _t0 = time.perf_counter()
        try:
            self._do_full_refresh()
            for row in range(len(self._node_model._ids)):
                self._node_model._emit_data_changed(row)
            for row in range(len(self._edge_model._ids)):
                self._edge_model._emit_data_changed(row)
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row)

            try:
                self._bridge.edgePaintDataChanged.emit()
            except Exception:
                pass
        except Exception:
            pass

    def set_fusion_dots(self, enabled):
        """The editor's light background is independent of the legacy line grid."""
        self.fusion_dots = bool(enabled)
        if self.rootObject() is not None:
            self.rootObject().setProperty("fusionDots", self.fusion_dots)

    def set_fusion(self, enabled):
        """Use the compact light graph in the new editor only."""
        self._fusion = bool(enabled)
        if self._fusion and self.port_panels is None:
            from .fusion_ports import PortPanels
            self.port_panels=PortPanels(self)
        if self.port_panels:
            self.port_panels.dismiss()
        if self.rootObject() is not None:
            self.rootObject().setProperty("fusion", self._fusion)
        if not self._fusion:
            from .fusion_graph import refresh_layout
            refresh_layout(self)
        self._do_full_refresh()
        self._refresh_edges()

    def _do_full_refresh(self):
        _t0 = time.perf_counter()
        try:
            self._refresh_token += 1
            token = self._refresh_token
            layout_changed = False
            if self._fusion:
                from .fusion_graph import refresh_layout
                layout_changed = refresh_layout(self)
            self._node_model.refresh_from_scene(token)
            self._edge_model.refresh_from_scene(token)
            self._group_model.refresh_from_scene(token)
            if layout_changed:
                self._refresh_edges()
        except Exception:
            pass
    def _refresh_edges(self):

        try:
            for row in range(len(self._edge_model._ids)):
                self._edge_model._emit_data_changed(row)
        except Exception:
            pass

        try:
            self._bridge.edgePaintDataChanged.emit()
        except Exception:
            pass

    def _request_full_refresh(self):
        try:
            if self._raf_timer is not None and not self._raf_timer.isActive():
                self._raf_timer.start()
        except Exception:
            pass

    def refresh_ui_texts(self):

        scene = self._scene
        if scene is not None:
            for node in list(getattr(scene, 'nodes', {}).values()):
                try:
                    node.title_item.setText(node.effective_title())
                except Exception:
                    pass
                try:
                    node._refresh_info_rows()
                except Exception:
                    pass
        try:
            for row in range(len(self._node_model._ids)):
                self._node_model._emit_data_changed(row)
        except Exception:
            pass
        try:
            for row in range(len(self._edge_model._ids)):
                self._edge_model._emit_data_changed(row)
        except Exception:
            pass
        try:
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row)
        except Exception:
            pass
        self._request_full_refresh()
