"""执行事件分发和编译错误展示。"""
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QMessageBox
from mainapp.zujian.lang_table import t as L
from .errors import _runtime_error_dedup_key, _x4736, _x559c
from .theme import _afd


class EngineEvents:
    def _on_engine_event(self, event):
        manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        try:
            self._run_manager_on_engine_event(event)
        except Exception:
            pass
        if event is None:
            return
        try:
            kind = str(getattr(event, _afd('W7r4Bg=='), "") or "")
        except Exception:
            kind = ""
        try:
            state = str(getattr(event, _afd('Q6f3FnE='), "") or "")
        except Exception:
            state = ""
        try:
            script_name = str(getattr(event, _afd('Q7DkC2Q+ou8Xf4A='), "") or "").strip()
        except Exception:
            script_name = ""
        try:
            node_id = getattr(event, _afd('XrzyB0sjmQ=='), None)
        except Exception:
            node_id = None
        try:
            message = str(getattr(event, _afd('XbblEXUtmA=='), "") or "")
        except Exception:
            message = ""
        try:
            details = getattr(event, _afd('VLbiA30mjg=='), None) or {}
        except Exception:
            details = {}
        SessionStateCls = getattr(self, _afd('b7b4BX0kmN4Fd5bXc5pE14s3kMkm'), None)
        running_states = {
            getattr(SessionStateCls, _afd('YobYLF0Eug=='), _afd('YobYLF0Eug==')),
            getattr(SessionStateCls, _afd('Y4fXMEADs8Y='), _afd('Y4fXMEADs8Y=')),
            getattr(SessionStateCls, _afd('Y4fZMkQDs8Y='), _afd('Y4fZMkQDs8Y=')),
            getattr(SessionStateCls, _afd('dprYI1gDp8g4VQ=='), _afd('dprYI1gDp8g4VQ==')),
        }
        terminal_states = {
            getattr(SessionStateCls, _afd('c5zbMlgPqcQy'), _afd('c5zbMlgPqcQy')),
            getattr(SessionStateCls, _afd('Y4fZMkQPuQ=='), _afd('Y4fZMkQPuQ==')),
            getattr(SessionStateCls, _afd('dpLfLlEO'), _afd('dpLfLlEO')),
        }
        armed_state = getattr(SessionStateCls, _afd('cYHbJ1A='), _afd('cYHbJ1A='))

        try:
            if kind == _afd('Q6rlFnEnovUff4DW'):
                from mainapp.zujian.timer_overlay import show_timer_overlay
                show_timer_overlay(details)
            elif kind == _afd('Sbz6DUsli+QEfoTd'):

                from mainapp.zujian.yolo_overlay import show_yolo_overlay
                show_yolo_overlay(details)
            elif kind == _afd('Q6f3FnE=') and state in terminal_states:
                from mainapp.zujian.timer_overlay import hide_timer_overlay
                hide_timer_overlay()
                from mainapp.zujian.yolo_overlay import hide_yolo_overlay
                hide_yolo_overlay()
        except Exception:
            pass

        try:
            highlight_id = None
            if node_id:
                highlight_id = str(node_id)
            elif isinstance(details, dict):
                v = details.get(_afd('XrzyB0sjmQ=='))
                if v is not None:
                    highlight_id = str(v)
            if not highlight_id and isinstance(details, dict):
                v = details.get(_afd('U7LkBksjmQ=='))
                if v is not None:
                    cid = str(v)
                    try:
                        nodes = getattr(self.scene, _afd('XrzyB2c='), {}) or {}
                    except Exception:
                        nodes = {}
                    for n in nodes.values():
                        try:
                            if str(getattr(n, _afd('U7LkBksjmQ=='), "") or "") == cid:
                                try:
                                    nid = str(getattr(n, _afd('XrzyB0sjmQ=='), "") or "")
                                except Exception:
                                    nid = ""
                                if nid:
                                    highlight_id = nid
                                break
                        except Exception:
                            continue
            if highlight_id:
                nd = self._engine_find_node(highlight_id)
                if nd is not None:
                    self._engine_flash_node(nd)
        except Exception:
            pass

        try:
            if kind == _afd('XrzyB0s5ieAEZoDA') and node_id:
                nd = self._engine_find_node(str(node_id))
                if nd is not None:
                    try:
                        nd.begin_runtime_activation()
                    except Exception:
                        pass
                    try:
                        nd.update()
                    except Exception:
                        pass
            elif kind == _afd('XrzyB0sslO8fYY3Bfg=='):

                try:
                    details_node = None
                    if isinstance(details, dict):
                        details_node = details.get(_afd('XrzyB0sjmQ=='))
                    target_nid = str(node_id) if node_id else (str(details_node) if details_node else "")
                    if target_nid:
                        nd = self._engine_find_node(target_nid)
                        if nd is not None:
                            try:
                                nd.end_runtime_activation()
                            except Exception:
                                pass
                            try:
                                nd.update()
                            except Exception:
                                pass
                except Exception:
                    pass
        except Exception:
            pass

        try:
            if kind == _afd('VbfxB0s+j+AAd5fXf5E=') and isinstance(details, dict):
                self._engine_handle_edge_traversal(details)
        except Exception:
            pass

        if kind == _afd('Q6f3FnE='):
            if state in running_states:

                try:
                    if state == getattr(SessionStateCls, _afd('Y4fXMEADs8Y='), _afd('Y4fXMEADs8Y=')):
                        from mainapp.zujian.sound_effects import play_cue
                        if getattr(self, _afd('b6DjEmQ4mPIFTY3PRYZe6Yo3'), False):
                            self._suppress_hk_start = False
                        else:
                            play_cue(_afd('WLjJEWArj/U='))
                except Exception:
                    pass
                if script_name:
                    try:
                        self._engine_set_tree_mark(script_name, _afd('Gg=='), QColor(220, 60, 60))
                    except Exception:
                        pass
                if script_name and str(self.active_script or "").strip() == script_name:
                    try:
                        self.editing_label.setText(L(_afd('RbrJEGEkk+gYdbrCd4E=')).format(name=script_name))
                    except Exception:
                        pass

                if script_name:
                    try:
                        self._engine_apply_running_visual(script_name, start_flow=True)
                    except Exception:
                        pass
            elif state == armed_state:
                if script_name and str(self.active_script or "").strip() == script_name:
                    try:
                        self.editing_label.setText(L(_afd('RbrJFXUjid4efZHPf4x17pU3')).format(name=script_name))
                    except Exception:
                        pass
                if script_name:
                    try:
                        self._engine_set_tree_mark(script_name, _afd('Gg=='), QColor(220, 130, 60))
                    except Exception:
                        pass

                if script_name:
                    try:
                        self._engine_apply_running_visual(script_name, start_flow=False)
                    except Exception:
                        pass
            elif state in terminal_states:

                try:
                    from mainapp.zujian.sound_effects import play_cue
                    if getattr(self, _afd('b6DjEmQ4mPIFTY3PRYZe54g='), False):
                        self._suppress_hk_stop = False
                    else:
                        play_cue(_afd('WLjJEWAljQ=='))
                except Exception:
                    pass
                if script_name:
                    try:
                        self._engine_clear_tree_mark(script_name)
                    except Exception:
                        pass

                if script_name:
                    try:
                        self._engine_clear_running_visual(script_name)
                    except Exception:
                        pass

                try:
                    from mainapp.zujian import app_settings
                    if bool(app_settings.load_settings().get(_afd('2GwGirXGGjrl9Hg7/Hq6b1z5'), True)):
                        st = str(state or "")
                        if st.endswith(_afd('dpLfLlEO')):
                            self.show_toast(L(_afd('RbrJEGEkoucXe4nBfqpM5Yw=')).format(name=script_name), duration=3000)
                        elif st.endswith(_afd('Y4fZMkQPuQ==')):
                            self.show_toast(L(_afd('RbrJEWAljfETdrrCd4E=')).format(name=script_name), duration=2000)
                        elif st.endswith(_afd('c5zbMlgPqcQy')):
                            self.show_toast(L(_afd('RbrJEGEkouUZfID7fJhe')).format(name=script_name), duration=2000)
                except Exception:
                    pass

                try:
                    if script_name and str(self.active_script or "").strip() == script_name:
                        self._clear_run_selection()
                except Exception:
                    pass
                if script_name and str(self.active_script or "").strip() == script_name:
                    try:
                        self._refresh_status_text()
                    except Exception:
                        pass
                if state == getattr(SessionStateCls, _afd('dpLfLlEO'), _afd('dpLfLlEO')):
                    try:
                        if hasattr(self, _afd('Q6f3FmE5')) and self.status is not None:
                            self.status.showMessage(L(_afd('RbrJEXc4lPECTYPFc5lP7KclnMk=')).format(name=script_name, message=message), 5000)
                    except Exception:
                        pass
                elif state == getattr(SessionStateCls, _afd('c5zbMlgPqcQy'), _afd('c5zbMlgPqcQy')):
                    try:
                        if hasattr(self, _afd('Q6f3FmE5')) and self.status is not None:
                            self.status.showMessage(L(_afd('RbrJEXc4lPECTYHLdJB17pU3')).format(name=script_name), 3000)
                    except Exception:
                        pass
                elif state == getattr(SessionStateCls, _afd('Y4fZMkQPuQ=='), _afd('Y4fZMkQPuQ==')):
                    try:
                        if hasattr(self, _afd('Q6f3FmE5')) and self.status is not None:
                            self.status.showMessage(L(_afd('RbrJEXc4lPECTZbQdYVa7Zwcl9A3')).format(name=script_name), 3000)
                    except Exception:
                        pass

                    try:
                        det = details if isinstance(details, dict) else {}
                        if str(det.get(_afd('Ur/5AX8vmQ=='), "") or "") == _afd('Rb3lA2Ivmd4VeoTKfZBZ'):
                            QMessageBox.warning(
                                self,
                                L(_afd('RbrJF3o5nPcTdrrQc4FG7Q==')),
                                L(_afd('RbrJF3o5nPcTdrrMdYFB7YEcnM4k')).format(name=script_name),
                            )
                    except Exception:
                        pass
        elif kind == _afd('VaHkDWY='):
            try:
                if hasattr(self, _afd('Q6f3FmE5')) and self.status is not None:
                    self.status.showMessage(L(_afd('RbrJB3otlO8TTYDWaJpY154uhQ==')).format(message=message), 5000)
            except Exception:
                pass
            if state == getattr(SessionStateCls, _afd('dpLfLlEO'), _afd('dpLfLlEO')):
                try:

                    _err_key = _runtime_error_dedup_key(event, script_name, message)
                    shown = bool(getattr(self, _afd('b7b4BX0kmN4ac5bQRZBY+pcxrs4rdYAE'), None) == _err_key)
                except Exception:
                    _err_key = None
                    shown = False
                if not shown:
                    try:
                        self._engine_last_error_shown = _err_key
                    except Exception:
                        pass
                    try:

                        runtime_text = _x559c(event, getattr(self, _afd('Q7DzDHE='), None))
                        QMessageBox.critical(self, L(_afd('RbrJB2wvnt4Qc4zIRYFD/JQm')), runtime_text)
                    except Exception:
                        try:
                            QMessageBox.critical(self, L(_afd('RbrJB2wvnt4Qc4zIRYFD/JQm')), message or L(_afd('RbrJB2wvnt4Qc4zIRYFD/JQm')))
                        except Exception:
                            pass
        elif kind == _afd('Wb3wDQ=='):
            if message:
                try:
                    self.view.show_toast(message)
                except Exception:
                    pass
                try:
                    self.status.showMessage(message, 3000)
                except Exception:
                    pass

    def _show_compile_errors(self, exc) -> None:

        lines = []
        flash_node = None
        warn_count = 0
        try:
            for issue in getattr(exc, _afd('WaDlF3E5'), []) or []:
                try:
                    sev = str(getattr(issue, _afd('Q7bgB2Yjifg='), "") or "")
                    if sev and sev != _afd('VaHkDWY='):
                        warn_count += 1
                        continue
                    text = _x4736(issue, getattr(self, _afd('Q7DzDHE='), None))
                    if lines:
                        lines.append("")
                    lines.append(text)
                    nid = getattr(issue, _afd('XrzyB0sjmQ=='), None)
                    if flash_node is None and nid:
                        flash_node = str(nid)
                except Exception:
                    lines.append(str(issue))
        except Exception:
            pass
        if warn_count and lines:
            lines.append("")
            lines.append(f"（另有 {warn_count} 条提示可忽略，不影响运行）")
        text = _afd('Og==').join(lines) if lines else str(exc)
        try:
            QMessageBox.warning(self, L(_afd('RbrJAXUkk+4CTZfRdA==')), text)
        except Exception:
            pass
        try:
            if flash_node is not None:
                self._engine_flash_node(flash_node, 1500)
        except Exception:
            pass
