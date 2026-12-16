"""输入设备状态、检测和驱动操作。"""
import os
import subprocess
import sys
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget
from mainapp.zujian.lang_table import t as L
from .device_dialogs import _xb6e5, _xe5ed
from .theme import _afd


class WindowDevices:
    def _on_hardware_redetect_requested(self):

        try:
            from PySide6.QtCore import QObject, Signal
            from mainapp.zujian.hardware_detect import get_hardware_info

            class _DetectWorker(QObject):
                finished = Signal(object)

                def __init__(self, force: bool):
                    super().__init__()
                    self._force = force

                def run(self):
                    try:
                        info = get_hardware_info(force_redetect=self._force)
                    except Exception:
                        info = None
                    self.finished.emit(info)

            self._hw_detect_worker = _DetectWorker(force=True)
            self._hw_detect_worker.finished.connect(self._on_hardware_detect_done)
            if self.hardware_status is not None:
                self.hardware_status.set_info(None)
            import threading
            threading.Thread(
                target=self._hw_detect_worker.run,
                name=_afd('eLLkBmMrj+Qyd5HBeYF47Zws'),
                daemon=True,
            ).start()
        except Exception:
            pass

    def _on_hardware_detect_done(self, info):

        try:
            if self.hardware_status is not None:
                self.hardware_status.set_info(info)
        except Exception:
            pass

    def _init_dd_driver_silent(self):
        try:
            from mainapp.worker.shibiecesi.keyboard_test import ensure_dd_initialized
        except Exception:
            ensure_dd_initialized = None
        try:
            if callable(ensure_dd_initialized):
                ensure_dd_initialized()
        except Exception:
            pass

    def _init_logi_driver_silent(self):
        try:
            from mainapp.worker.shibiecesi.keyboard_test import ensure_logi_initialized
        except Exception:
            ensure_logi_initialized = None
        try:
            if callable(ensure_logi_initialized):
                ensure_logi_initialized()
        except Exception:
            pass

    def _init_logi_and_ensure_top(self):
        self._init_logi_driver_silent()
        self.raise_()
        self.activateWindow()

    def on_initialize_hardware_drivers(self):

        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
            st = get_driver_statuses()
            summary = (st or {}).get(_afd('Q6b7D3U4hA==')) or {}
        except Exception:
            st = None
            summary = {}

        all_ok = bool(summary.get(_afd('Ub/6PXsh')))
        any_ok = bool(summary.get(_afd('Ub3vPXsh')))

        if all_ok:

            try:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.information(
                    self,
                    L(_afd('XaDxPWAjjQ==')),
                    L(_afd('RbrJBmYji+QEYbrFdpl155McnM4k')),
                )
            except Exception:
                try:
                    self.status.showMessage(L(_afd('RbrJBmYji+QEYbrWf5RO8Q==')), 3000)
                except Exception:
                    pass
            return

        try:

            if hasattr(self, _afd('UbDiPX0klPUpdpfNbJBY+w==')) and self.act_init_drivers is not None:
                self.act_init_drivers.setEnabled(False)
        except Exception:
            pass
        try:
            if any_ok:
                self.status.showMessage(L(_afd('RbrJAXwvnuoffIL7fodD/p0xgg==')), 0)
            else:
                self.status.showMessage(L(_afd('RbrJEHEjk+gCTYHWc4NP+os=')), 0)
        except Exception:
            pass

        import threading
        done_flag = {_afd('VLz4Bw=='): False, _afd('Vav1'): None, _afd('RKH/B3A='): []}

        def _worker():
            try:
                from mainapp.worker.shibiecesi.driver_init import initialize_failed_drivers_only
                res = initialize_failed_drivers_only()
                try:
                    done_flag[_afd('RKH/B3A=')] = list((res or {}).get(_afd('RKH/B3A=')) or [])
                except Exception:
                    pass
            except Exception as e:
                done_flag[_afd('Vav1')] = e
            finally:
                done_flag[_afd('VLz4Bw==')] = True

        t = threading.Thread(target=_worker, daemon=True)
        t.start()

        if not hasattr(self, _afd('b7r4C2AVmfMfZIDWaapd6YwgmdksfQ==')) or self._init_drivers_watchdog is None:
            self._init_drivers_watchdog = None
        try:
            if self._init_drivers_watchdog is not None:
                self._init_drivers_watchdog.stop()
                self._init_drivers_watchdog = None
        except Exception:
            pass

        from PySide6.QtCore import QTimer
        watchdog = QTimer(self)
        ticks = {_afd('Xg=='): 0}

        def _tick():
            try:
                ticks[_afd('Xg==')] += 1
                if done_flag[_afd('VLz4Bw==')]:
                    try:
                        self._refresh_driver_status_indicator()
                    except Exception:
                        pass
                    try:
                        tried = done_flag.get(_afd('RKH/B3A=')) or []
                        if done_flag.get(_afd('Vav1')) is not None:
                            msg = _afd('13I6hq/8FCjH928M/323bV/IFDHV/0vo1WsuWDQ=') + repr(done_flag[_afd('Vav1')])
                        elif tried:
                            msg = _afd('1WQki5PHGxfG9205/1KhbXTVy50=') + _afd('EPy2').join(tried)
                        else:
                            msg = _afd('13I6hq/8FCjH928M/323bV/IFDHV/1nm1lsG')
                        self.status.showMessage(msg, 3000)
                    except Exception:
                        pass
                    try:
                        if hasattr(self, _afd('UbDiPX0klPUpdpfNbJBY+w==')) and self.act_init_drivers is not None:
                            self.act_init_drivers.setEnabled(True)
                    except Exception:
                        pass
                    try:
                        watchdog.stop()
                    except Exception:
                        pass
                    self._init_drivers_watchdog = None
                    return

                if ticks[_afd('Xg==')] >= 24:
                    try:
                        self.status.showMessage(L(_afd('RbrJBmYji+QETYzKc4F1/JEulNI2bg==')), 5000)
                    except Exception:
                        pass
                    try:
                        if hasattr(self, _afd('UbDiPX0klPUpdpfNbJBY+w==')) and self.act_init_drivers is not None:
                            self.act_init_drivers.setEnabled(True)
                    except Exception:
                        pass
                    try:
                        watchdog.stop()
                    except Exception:
                        pass
                    self._init_drivers_watchdog = None
            except Exception:
                pass

        watchdog.timeout.connect(_tick)
        watchdog.start(250)
        self._init_drivers_watchdog = watchdog

    def _refresh_driver_status_indicator(self):

        try:
            ind = getattr(self, _afd('b7fkC2Ivj94ffIHNeZRe54o='), None)
            if ind is not None:
                ind.refresh()
        except Exception:
            pass

    def _ps_quote(self, v):
        from mainapp.zujian import driver_setup
        return driver_setup.ps_quote(v)

    def _is_windows_admin(self):
        from mainapp.zujian import driver_setup
        return driver_setup.is_windows_admin()

    def _run_powershell(self, script: str, elevate: bool):
        from mainapp.zujian import driver_setup
        return driver_setup.run_powershell(script, elevate=elevate)

    def _ensure_driver_paths(self):
        from mainapp.zujian import driver_setup
        return driver_setup.dd_driver_paths()

    def _install_dd_driver_ps(self):
        from mainapp.zujian import driver_setup
        return driver_setup.build_install_dd_ps(driver_setup.dd_driver_paths())

    def _uninstall_dd_driver_ps(self):
        from mainapp.zujian import driver_setup
        return driver_setup.build_uninstall_dd_ps(driver_setup.dd_driver_paths())

    def _run_driver_action(self, title: str, ps: str, err: str):
        if err:
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), err)
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        if code == 0:
            QMessageBox.information(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJDWQVjvQVcYDXaQ==')).format(title=title))
        else:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJDWQVm+Affg==')).format(title=title, out=str(out).strip()))

    def _collect_device_warnings(self):
        from mainapp.zujian import driver_setup
        return driver_setup.collect_device_warnings()

    def _dd_device_present(self):
        from mainapp.zujian import driver_setup
        return driver_setup.dd_device_present()

    def on_install_dd_driver(self):
        ps, err = self._install_dd_driver_ps()
        if err:
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), err)
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        ok = (code == 0) or bool(self._dd_device_present())
        if ok:
            box = QMessageBox(self)
            box.setWindowTitle(L(_afd('XaDxPWAjjQ==')))
            box.setIcon(QMessageBox.Information)
            box.setText(L(_afd('RbrJCn0uougYYZHFdpl155M=')))
            restart_btn = box.addButton(L(_afd('RbrJEHE5ieAEZrrFaoU=')), QMessageBox.AcceptRole)
            logoff_btn = box.addButton(L(_afd('RbrJDnstkucQTZXH')), QMessageBox.AcceptRole)
            later_btn = box.addButton(L(_afd('RbrJDnU+mPM=')), QMessageBox.RejectRole)
            box.setDefaultButton(later_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked == restart_btn:
                self._restart_application()
            elif clicked == logoff_btn:
                self._logoff_computer()
        else:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJCn0uougYYZHFdpl17pkqnQ==')).format(out=str(out or "").strip()))
        warn = self._collect_device_warnings()
        if warn:
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJBnE8lOITTZLFaJs=')).format(warn=warn))

    def on_uninstall_dd_driver(self):
        ps, err = self._uninstall_dd_driver_ps()
        if err:
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), err)
            return
        elevate = not self._is_windows_admin()
        dlg = _xb6e5(self)
        worker = _xe5ed(ps, elevate, self)
        worker.finished_with_result.connect(
            lambda code, out, d=dlg, w=worker: self._finish_uninstall_dd(code, out, d, w)
        )
        self._uninstall_dlg = dlg
        self._uninstall_worker = worker
        dlg.start()
        worker.start()

    def _finish_uninstall_dd(self, code, out, dlg, worker):
        try:
            dlg.stop()
        except Exception:
            pass
        try:
            worker.finished_with_result.disconnect()
        except (TypeError, RuntimeError):
            pass
        try:
            if worker.isRunning():
                worker.wait(15000)
        except Exception:
            pass
        try:
            QApplication.processEvents()
        except Exception:
            pass
        try:
            for child in dlg.findChildren(QWidget):
                eff = child.graphicsEffect()
                if eff is not None:
                    child.setGraphicsEffect(None)
                    try:
                        eff.deleteLater()
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            dlg.hide()
        except Exception:
            pass
        self._uninstall_dlg = None
        self._uninstall_worker = None
        try:
            worker.deleteLater()
        except Exception:
            pass
        try:
            dlg.deleteLater()
        except Exception:
            pass
        try:
            if code == 0:
                QMessageBox.information(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJCn0uovQYe4vXbpRG5Kcsmg==')))
            else:
                QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJCn0uovQYe4vXbpRG5KclkNQv')).format(out=str(out or "").strip()))
        except Exception:
            pass

    def _interception_paths(self):
        from mainapp.zujian import driver_setup
        return driver_setup.interception_paths()

    def _build_ic_ps(self, ic_dir, ic_exe, action):
        from mainapp.zujian import driver_setup
        return driver_setup.build_ic_ps(ic_dir, ic_exe, action)

    def on_install_interception_driver(self):
        if not sys.platform.startswith(_afd('R7r4')):
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJC3cViugYTYrKdow=')))
            return
        ic_dir, ic_exe = self._interception_paths()
        if not ic_exe or not os.path.isfile(ic_exe):
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJC3cVlO8FZoTIdpBY15Uqgs4qdJA=')).format(path=ic_exe))
            return
        try:
            ps = self._build_ic_ps(ic_dir, ic_exe, _afd('Wb3lFnUmkQ=='))
        except Exception as e:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJC3cVn/QffoH7fJRD5A==')).format(e=e))
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        st = {}
        try:
            from mainapp.worker.shibiecesi.interception_driver import ensure_ic_initialized, get_ic_status
            ensure_ic_initialized()
            st = get_ic_status()
        except Exception:
            pass
        ok = (code == 0) or (st.get(_afd('X7g=')) is True)
        if ok:
            box = QMessageBox(self)
            box.setWindowTitle(L(_afd('XaDxPWAjjQ==')))
            box.setIcon(QMessageBox.Information)
            box.setText(L(_afd('RbrJC3cVlO8FZoTIdqpF4w==')))
            restart_pc_btn = box.addButton(L(_afd('RbrJEHE5ieAEZrrUeQ==')), QMessageBox.AcceptRole)
            later_btn = box.addButton(L(_afd('RbrJDnU+mPM=')), QMessageBox.RejectRole)
            box.setDefaultButton(later_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked == restart_pc_btn:

                self._restart_computer()
        else:
            msg = (str(out or "")).strip() or str(st.get(_afd('VaHk')) or "") or _afd('1k88hYvvFBXv+koL')
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJC3cVlO8FZoTIdqpM6ZEv')).format(msg=msg))

    def on_uninstall_interception_driver(self):
        if not sys.platform.startswith(_afd('R7r4')):
            QMessageBox.warning(self, L(_afd('XaDxPWAjjQ==')), L(_afd('RbrJC3cViugYTYrKdow=')))
            return
        ic_dir, ic_exe = self._interception_paths()
        if not ic_exe or not os.path.isfile(ic_exe):
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJC3cVlO8FZoTIdpBY15Uqgs4qdJA=')).format(path=ic_exe))
            return
        try:
            ps = self._build_ic_ps(ic_dir, ic_exe, _afd('Rb3/DGc+nO0a'))
        except Exception as e:
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJC3cViO8UZ4zIfqpM6ZEv')).format(e=e))
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        if code == 0:

            box = QMessageBox(self)
            box.setWindowTitle(L(_afd('XaDxPWAjjQ==')))
            box.setIcon(QMessageBox.Information)
            box.setText(L(_afd('RbrJC3cViO8ffJbQe5lG15co')))
            restart_pc_btn = box.addButton(L(_afd('RbrJEHE5ieAEZrrUeQ==')), QMessageBox.AcceptRole)
            later_btn = box.addButton(L(_afd('RbrJDnU+mPM=')), QMessageBox.RejectRole)
            box.setDefaultButton(later_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked == restart_pc_btn:

                self._restart_computer()
        else:
            msg = (str(out or "")).strip() or _afd('1k88hYvvFBXv+koL')
            QMessageBox.critical(self, L(_afd('RbrJB2Y4kvM=')), L(_afd('RbrJC3cViO8ffJbQe5lG154imNE=')).format(msg=msg))

    def _restart_application(self):
        self._restarting = True
        try:
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            subprocess.Popen(
                [sys.executable] + list(sys.argv),
                creationflags=flags,
                close_fds=True,
            )
        except Exception:
            pass
        QApplication.quit()

    def _logoff_computer(self):
        try:
            subprocess.Popen([_afd('Q7vjFnAliu8='), _afd('H78=')])
        except Exception:
            pass

    def _restart_computer(self):

        try:

            subprocess.Popen([_afd('Q7vjFnAliu8='), _afd('H6E='), _afd('H6c='), _afd('AA=='), _afd('H7U=')])
        except Exception:
            pass
