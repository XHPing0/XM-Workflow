"""预检、启动、停止和执行引擎关闭。"""
from PySide6.QtWidgets import QApplication, QMessageBox, QProgressDialog
from mainapp.zujian.lang_table import t as L
from .theme import _afd


class Execution:
    def _run_precheck_gate(self, active_str: str) -> bool:
        _afd('1W8WiqPbGAj79X8g81eublvDFyLm82DS2UQ+gZTIqfMDd8WZOhO+NhDifZFjXJYGQ7a2XzSvSjOQmUNAp3oCYFfmFAH6/W3u13kBi5f3GD3P+loj/k+soRvDc7dJOtdKEPO2QjStRhCTvH9DsGLPB1ulQxylk2SPjFO8SPDycGTwnwMvvBGXBx3TXljJst1A328MipPgGAve9l0u/3qdYEfaFgz4/0DP1G4KhKHLGi3a9l0k/FiPYE/SFifH/G/F1nIai4no3a58MsWEOtUKqNimex2qmmiPqXu2TTStZDqTr3BBg13FNHSlSQWlkniNmkRz7beiWwCTmlVDg07PNW2leS2mkGiOiVhz8pqsdAyTlV9DlEUKanjXEz3XOhHhljYKyvHaUmT8ugAAnhKHARz5f1vWrhH3kdm2QjRq3aFWMgATvxGXFB72cFTApx/doTcu7/Dwe2L2kAI4hROHKxDlcFrXsh7okzcuyPPgamT5sQI+nhCnKR/KdlL/lhHjlzs37vHCTWTYkQI+nhO9Ph3DaFrXqxLWpTUF7PHLYWXOmQAdrBOgLR7bf7djOtdKEPO2QvLSUmTluAAYuhCnKR/Kdl7DmxL5mjcuyPPgamT5sQoYkoZJ+pEzheImdJADXra4EXE4i+gVd5aKeJRZ7dYmn842aJI1UrzjDHAViugYdorT9UmjZ0TP+51jOtdKEPO2h53HFBzU91IW/U6lYE/SFBPP/W3u1n4zi77uGgTR910c/WG1bm3LEj3BEP1KEPO2QjRq3WjfowAushOYKR3zQFr4sBjWuJvfJjRl3WbLhQMumtUFqBDaa1vIhR7DgTYcyvv2dGXNnwIgrBOhLhz+flL/gB7okzUOzfLfSWfrsww3pB2dJx/ZdVjKlxHloDAW4B5q3aFWMsWEOhKRGR3ta1rpjRLlkzUkw/H2fWT5uAIfgxGSCB3MVJdp82r02Usth7XU16uQnXVDvk/FNHCkewulmnaMkFy2STSsSC+To2dLpnzFNHSnSTClk2SMuWNw8ZmuQB2VkmeuOtUKqNhj0Z0=')
        try:
            from mainapp.zujian import run_prechecks
            problems = run_prechecks.collect_all_problems(
                self.scene.serialize(workflow_name=active_str))
            blocking, pending = run_prechecks.split_problems(problems)
            if blocking:
                from mainapp.zujian.lang_table import get_text as _gt
                lang = str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
                title = _gt(lang, _afd('RbrJAHglnuoTdrrWb5s='))
                body = run_prechecks.format_problems(blocking, lang)
                QMessageBox.warning(self, title or L(_afd('RbrJAXUkk+4CTZfRdA==')), body)
                return False
            if pending:
                from mainapp.zujian.lang_table import get_text as _gt2
                lang2 = str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
                note = run_prechecks.format_window_pending(pending, lang2)
                if note:
                    try:
                        self.status.showMessage(note, 8000)
                    except Exception:
                        pass
                    try:
                        self.view.show_toast(note, 6000)
                    except Exception:
                        pass
        except Exception:
            pass
        return True

    def on_run_script(self):
        manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if manager is None:
            return
        active = getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), None)
        active_str = str(active or "").strip() if active else ""
        if not active_str:
            try:
                QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJEXEmmOICTZbHaJxa/KclmM8wbg==')))
            except Exception:
                pass
            return

        try:
            if bool(manager.is_active(active_str)):
                return
        except Exception:
            pass

        try:
            from mainapp.zujian.sound_effects import play_cue
            play_cue(_afd('Uqf4PWc+nPMC'))
        except Exception:
            pass

        try:
            self._suppress_hk_start = True
        except Exception:
            pass

        try:
            if not self._workflow_matches_saved(active_str):
                auto_save = True
                try:
                    from mainapp.zujian import app_settings
                    auto_save = bool(app_settings.load_settings().get(_afd('2GwGirXGGAj7+mIO/3+CbEfeFBDb'), True))
                except Exception:
                    auto_save = True
                if auto_save:
                    try:
                        self._do_save(active_str)
                    except Exception:
                        pass
                    if not self._workflow_matches_saved(active_str):
                        try:
                            QMessageBox.warning(self, L(_afd('RbrJF3o5nPcTdrrQc4FG7Q==')), L(_afd('RbrJA2E+kvIXZID7fJRD5A==')))
                        except Exception:
                            pass
                        return
                else:
                    box = QMessageBox(self)
                    box.setWindowTitle(L(_afd('RbrJF3o5nPcTdrrQc4FG7Q==')))
                    box.setText(L(_afd('RbrJF3o5nPcTdrrFaZ4=')).format(name=active_str))
                    box.setIcon(QMessageBox.Question)
                    save_btn = box.addButton(L(_afd('RbrJEXU8mN4XfIH7aIBE')), QMessageBox.AcceptRole)
                    cancel_btn = box.addButton(L(_afd('Uqf4PXcrk+ITfg==')), QMessageBox.RejectRole)
                    box.setDefaultButton(save_btn)
                    box.exec()
                    if box.clickedButton() != save_btn:
                        return
                    try:
                        self._do_save(active_str)
                    except Exception:
                        pass
                    if not self._workflow_matches_saved(active_str):

                        try:
                            QMessageBox.warning(self, L(_afd('RbrJF3o5nPcTdrrQc4FG7Q==')), L(_afd('RbrJEXU8mN4Qc4zIRYdf5g==')))
                        except Exception:
                            pass
                        return
        except Exception:
            pass

        if not self._run_precheck_gate(active_str):
            return

        try:
            from mainapp.zujian import run_prechecks as _rp2
            elev = _rp2.collect_elevation_problems(
                self.scene.serialize(workflow_name=active_str))
            if elev:
                from mainapp.zujian.lang_table import get_text as _gt
                lang = str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
                title = _gt(lang, _afd('RbrJAHglnuopd4nBbKpe4YwvlA==')) or _afd('1k4Vi43aGw7m9UEe')
                body = _rp2.format_elevation_problems(elev, lang)
                box = QMessageBox(self)
                box.setWindowTitle(title)
                box.setText(body)
                box.setIcon(QMessageBox.Warning)
                relaunch_btn = box.addButton(
                    _gt(lang, _afd('RbrJB3gvi94Ed4nFb5tJ4A==')) or _afd('1GgzhbrrGhHw93Q88k+BbEP+GDrO/GHa1UM5h57i'),
                    QMessageBox.AcceptRole)
                cont_btn = box.addButton(
                    _gt(lang, _afd('RbrJB3gvi94VfYvQc5tf7Q==')) or _afd('1GgbhZD8GjrR9V4J8kq6YFnP'),
                    QMessageBox.RejectRole)
                box.setDefaultButton(relaunch_btn)
                box.exec()
                if box.clickedButton() == relaunch_btn:
                    try:
                        _rp2.relaunch_as_admin()
                    except Exception:
                        pass
                    return
        except Exception:
            pass

        try:
            self._engine_lock_canvas(True)
        except Exception:
            pass

        try:
            from mainapp.ui import NodeItem as _RunNI
        except Exception:
            _RunNI = None
        try:
            sc = self.scene
            if sc is not None and _RunNI is not None:
                for it in sc.items():
                    try:
                        if isinstance(it, _RunNI):
                            it.setSelected(True)
                    except Exception:
                        pass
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
                if gm is not None and hasattr(gm, _afd('RLzjAXwVjuQad4bQc5pE+w==')):
                    gm.touch_selections()
        except Exception:
            pass
        try:
            snapshot = self.scene.serialize(workflow_name=active_str)
        except Exception as exc:
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            try:
                QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJEXE4lOAae5/BRZNL4ZQ=')).format(e=exc))
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return

        try:
            for _n in (snapshot.get(_afd('XrzyB2c=')) or []):
                if isinstance(_n, dict) and str(_n.get(_afd('RKrmBw=='), _n.get(_afd('XrzyB0s+hPET'), "")) or "") == _afd('1UM5h5XW'):
                    _ctrl = str((_n.get(_afd('QLLkA3k5')) or {}).get(_afd('1UM5h5XWGw/R920S'), _afd('11A7i4DkGw/R920S')) or _afd('11A7i4DkGw/R920S'))
                    if _ctrl == _afd('11A7i4DkGw/R920S'):
                        self._suppress_hk_start = False
                    break
        except Exception:
            pass
        try:
            script_dir = self._script_dir(active_str)
        except Exception:
            script_dir = ""

        try:
            from mainapp.script_engine.compiler import compile_workflow
            from mainapp.zujian.interface_editor import ask_inputs
            from mainapp.script_engine.dependencies import traverse
            prepared = compile_workflow(snapshot, active_str, script_dir)
            for _,child in traverse(prepared):
                if child.script_name in self.script_dirty and self._script_needs_save(child.script_name):
                    raise ValueError(f"子工作流 {child.script_name} 尚未保存，请先核对并保存修改。")
            from mainapp.xm_control.trigger_panel import confirm_monitor
            monitor_target = confirm_monitor(self,prepared)
            run_values = ask_inputs(self,prepared) if monitor_target is not None else None
            if run_values is None:
                self._engine_lock_canvas(False)
                return
        except self._engine_graph_compile_error_cls as exc:
            self._show_compile_errors(exc)
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return
        except Exception as exc:
            try:
                QMessageBox.critical(self, L(_afd('RbrJAXUkk+4CTZfRdA==')), L(_afd('RbrJEmYvnukTcY77fJRD5A==')).format(e=exc))
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return

        preload_dialog = QProgressDialog(L(_afd('RbrJDnsrmegYdbrWf4ZF/YoglM4=')), L(_afd('Uqf4PXcrk+ITfg==')), 0, 100, self)
        preload_dialog.setWindowTitle(L(_afd('RbrJDnsrmegYdbrXeYdD+Iw=')))
        preload_dialog.setAutoClose(False)
        preload_dialog.setAutoReset(False)
        preload_dialog.setMinimumDuration(0)
        preload_dialog.show()
        QApplication.processEvents()
        def _preload_progress(done, total):
            try:
                value = int(done) if total else 100
            except Exception:
                value = 100

            preload_dialog.setValue(max(0, min(100, int(value))))
            try:
                if int(value) < 50:
                    label = L(_afd('RbrJDnsrmegYdbrWf4ZF/YoglM4cfJoe')).format(value=value)
                elif int(value) < 100:
                    label = L(_afd('RbrJB2w+j+AVZozKfapM4ZYklM8zaJ4ERKDJBHk+')).format(value=value)
                else:
                    label = L(_afd('RbrJBH0klPIee4vDRYZe6Yo3'))
            except Exception:
                label = L(_afd('RbrJDnsrmegYdbrWf4ZF/YoglM4='))
            preload_dialog.setLabelText(label)
            QApplication.processEvents()
        try:
            session = manager.run_script(snapshot,active_str,script_dir,_preload_progress,
                                         inputs=run_values,prepared=prepared,target=monitor_target)
            preload_dialog.close()
            if session is None:

                try:
                    self._suppress_hk_start = False
                except Exception:
                    pass
                try:
                    self.view.show_toast(L(_afd('RbrJA2YnmOUpeorQcZBT')))
                except Exception:
                    pass
                try:
                    self.status.showMessage(self._ui_text(_afd('Q6f3FmE5ovYXe5H7cppe4506')), 2000)
                except Exception:
                    pass
                return
        except self._engine_graph_compile_error_cls as exc:

            preload_dialog.close()
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            self._show_compile_errors(exc)
            return
        except RuntimeError as exc:
            try:
                preload_dialog.close()
            except Exception:
                pass
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            try:

                text = L(_afd('RbrJEWArj/UpYYbWc4Ve154imNEcfJoe')).format(e=exc)
                QMessageBox.critical(self, L(_afd('RbrJEGEkoucXe4nBfqpe4YwvlA==')), text)
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return
        except Exception as exc:
            try:
                preload_dialog.close()
            except Exception:
                pass
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            try:
                text = L(_afd('RbrJEWArj/UpYYbWc4Ve154imNEcfJoe')).format(e=exc)
                QMessageBox.critical(self, L(_afd('RbrJEGEkoucXe4nBfqpe4YwvlA==')), text)
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def on_stop_script(self):
        manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if manager is None:
            return
        active = getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), None)
        active_str = str(active or "").strip() if active else ""
        if not active_str:
            return

        try:
            from mainapp.zujian.sound_effects import play_cue
            play_cue(_afd('Uqf4PWc+kvE='))
        except Exception:
            pass
        try:
            is_active = bool(manager.is_active(active_str))
        except Exception:
            is_active = False
        if is_active:

            try:
                self._suppress_hk_stop = True
            except Exception:
                pass
            try:
                manager.stop_script(active_str)
            except Exception:
                try:
                    self._suppress_hk_stop = False
                except Exception:
                    pass
        else:
            try:
                if hasattr(self, _afd('Q6f3FmE5')) and self.status is not None:
                    self.status.showMessage(L(_afd('RbrJDHs+ovMDfIvNdJI=')), 2000)
            except Exception:
                pass
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def shutdown_engine(self):
        try:
            self.shutdown_run_manager()
        except Exception:
            pass
        manager = getattr(self, _afd('b7b4BX0kmN4bc4vFfZBY'), None)
        if manager is not None:
            try:
                manager.shutdown_all(timeout=2.0)
            except Exception:
                pass
        bridge = getattr(self, _afd('b7b4BX0kmN4UYIzAfZA='), None)
        if bridge is not None:
            try:
                bridge.detach()
            except Exception:
                pass

        try:
            self._release_master_hotkeys()
        except Exception:
            pass
