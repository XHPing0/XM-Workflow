"""窗口设置、主题、界面字体和热键。"""
import os
from PySide6.QtCore import QRect, QTimer
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QApplication, QMessageBox
from .overlays import CanvasRubberBand
from .theme import THEME_DARK, THEME_LIGHT, _afd, _build_ui_font, _x368a, current_theme, set_current_theme


class WindowSettings:
    def _apply_saved_settings(self):

        try:
            from mainapp.zujian import app_settings

            s = app_settings.load_settings()
        except Exception:
            return
        if not s:
            return
        self._saved_settings = dict(s)

        try:

            _theme_explicit = False
            try:
                _theme_path = app_settings.settings_path()
                if os.path.isfile(_theme_path):
                    with open(_theme_path, _afd('Qg=='), encoding=_afd('RafwTyw='), errors=_afd('WbT4DWYv')) as _tf:
                        _theme_explicit = (_afd('1Gsti7bSGynX91kr') in _tf.read())
            except Exception:
                _theme_explicit = False
            if _theme_explicit:
                want_dark = str(s.get(_afd('1Gsti7bSGynX91kr'), "")).strip() in app_settings._DARK_THEME_VALUES
            else:
                want_dark = False
            if want_dark != (current_theme().name == _afd('VLLkCQ==')):
                self.act_dark.setChecked(want_dark)
        except Exception:
            pass

        try:
            if s.get(_afd('124HhLT2GjvJ')) is not None:
                self.act_grid.setChecked(bool(s[_afd('124HhLT2GjvJ')]))
        except Exception:
            pass

        try:
            if s.get(_afd('10giha71')) is not None:
                self.act_edge_straight.setChecked(bool(s[_afd('10giha71')]))
        except Exception:
            pass

        try:
            from mainapp.zujian import app_settings

            _def = app_settings.DEFAULT_SETTINGS
            w = int(s.get(_afd('13kBh5vpGC/L'), _def[_afd('13kBh5vpGC/L')]))
            h = int(s.get(_afd('13kBh5vpFCru'), _def[_afd('13kBh5vpFCru')]))
            x = int(s.get(_afd('13kBh5vppQ=='), _def[_afd('13kBh5vppQ==')]))
            y = int(s.get(_afd('13kBh5vppA=='), _def[_afd('13kBh5vppA==')]))
            if w >= 400 and h >= 300:
                rect = QRect(x, y, w, h)
                on_screen = any(
                    rect.intersects(scr.availableGeometry())
                    for scr in QApplication.screens()
                )
                if on_screen:
                    if x == 0 and y == 0:

                        scr = QApplication.primaryScreen()
                        if scr is not None:
                            ag = scr.availableGeometry()
                            self.setGeometry(
                                ag.center().x() - w // 2,
                                ag.center().y() - h // 2,
                                w, h,
                            )
                        else:
                            self.setGeometry(rect)
                    else:
                        self.setGeometry(rect)
                else:
                    self.resize(w, h)
        except Exception:
            pass
        try:
            # 「快捷键独占」必须**启动时**就生效: 只在软件设置点「应用」时推给
            # hotkeys 的话, 用户关掉它再重启, 进程里仍是模块默认(开) —— 设置了却
            # 不生效。见 mainapp/script_engine/hotkeys.py::set_swallow_enabled。
            from mainapp.script_engine.hotkeys import set_swallow_enabled
            set_swallow_enabled(bool(s.get('快捷键独占', True)))
        except Exception:
            pass
        self._settings_applied = True

        try:
            self.scene._engine_flow_enabled = bool(s.get(_afd('2GwGirXGGxbA9FAl/3CjbXLrFyjL'), True))
        except Exception:
            pass

        try:
            self._apply_hardware_status_visibility(bool(s.get(_afd('1ksohbDwGiDa9l4S/kqLbnns'), True)))
        except Exception:
            pass

        try:
            self.view.set_delete_confirm_enabled(bool(s.get(_afd('1Vs2i43uGTv69EkF/VSEYFbn'), False)))
        except Exception:
            pass
        try:
            self.view.set_low_detail_enabled(bool(s.get(_afd('10cth6zJGTz49V4i8n+oYH/pFDfr/3/t1l40'), True)))
        except Exception:
            pass

        try:
            gs = int(s.get(_afd('10cth6zJGjzn9EUY82KeYE/e'), 40) or 40)
            self.scene.grid_step = gs
            self.view._bridge._set_grid_step(float(gs))
        except Exception:
            pass

        try:
            self._apply_ui_font_size(str(s.get(_afd('10Yai4noGCzh9lg3/1GNbUjM'), _afd('1Gs7')) or _afd('1Gs7')))
        except Exception:
            pass

        try:
            code = str(s.get(_afd('2Hw7irzK'), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
            if code != getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')):
                self.set_language(code)
            else:
                self._refresh_ui_texts()
        except Exception:
            pass

        try:
            if hasattr(self, _afd('UbDiPWcliO8S')):
                want = bool(s.get(_afd('1XAmi4v5Gw7m9UEe'), False))
                if bool(self.act_sound.isChecked()) != want:
                    self.act_sound.setChecked(want)
                self.on_toggle_sound(want)
        except Exception:
            pass

        try:
            self._apply_master_hotkeys()
        except Exception:
            pass

        # 运行管理悬浮控件: 上次勾了「软件启动时自动显示」就补上 (晚了半拍,
        # 等窗口先亮出来再挂面板, 免得面板比主界面还早出现)。
        try:
            if bool(self._run_manager_config().get("启动时显示", False)):
                QTimer.singleShot(600, self, self._run_manager_show)
            else:

                QTimer.singleShot(600, self, self._run_manager_ensure)
        except Exception:
            pass

    def _collect_settings(self):

        s = dict(getattr(self, _afd('b6D3FHEuovITZpHNdJJZ'), {}) or {})
        try:
            s[_afd('1Gsti7bSGynX91kr')] = _afd('1kkBip34') if (current_theme().name == _afd('VLLkCQ==')) else _afd('1Gk4ip34')
        except Exception:
            pass
        try:
            s[_afd('124HhLT2GjvJ')] = bool(getattr(self.scene, _afd('V6H/Bksvk+AUfoDA'), True))
        except Exception:
            pass
        try:
            s[_afd('10giha71')] = bool(getattr(self.scene, _afd('VbfxB0s5ifMXe4LMbg=='), False))
        except Exception:
            pass
        try:
            g = self.geometry()
            s[_afd('13kBh5vppQ==')] = int(g.x())
            s[_afd('13kBh5vppA==')] = int(g.y())
            s[_afd('13kBh5vpGC/L')] = int(g.width())
            s[_afd('13kBh5vpFCru')] = int(g.height())
        except Exception:
            pass

        try:
            s[_afd('2Hw7irzK')] = str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
        except Exception:
            pass
        # 运行管理那一行 (布局 / 样式 / 设置 + 面板位置) 必须按**当下的真实配置**
        # 回填。这份快照 _saved_settings 是启动时的, 而运行管理有它自己的写入口
        # (_run_manager_persist); 不在这里回填, 主窗口每存一次设置就会把用户
        # 刚点完的「应用」和拖好的位置一起盖回启动时的旧值 —— 现场表现就是
        # "运行管理参数设置好、重启软件又全变回默认"。
        try:
            _mod = self._run_manager_module()
            if _mod is not None:
                _rm_cfg = self._run_manager_config()
                if _rm_cfg:
                    s[_mod.CONFIG_KEY] = _mod.config_to_json(_rm_cfg)
        except Exception:
            pass
        # 编译环境路径 / YOLO套件路径 由别的窗口直接写盘 (打包为EXE / YOLO工场),
        # 它们同样不在上面这份快照的更新路径上。不按磁盘现值回填的话, 用户设好
        # 路径、打包成功, 一关软件就被这里盖回空 —— 下次开又得重设一次。
        try:
            from mainapp.zujian import app_settings as _as
            _disk = _as.load_settings()
            for _k in getattr(_as, "EXTERNAL_KEYS", ()):
                if _k in _disk:
                    s[_k] = _disk[_k]
        except Exception:
            pass
        return s

    def _schedule_settings_save(self):

        try:
            if not getattr(self, _afd('b6DzFmAjk+YFTYTUaplD7Zw='), False):
                return
            t = getattr(self, _afd('b6DzFmAjk+YFTZHNd5BY'), None)
            if t is not None:
                t.start()
        except Exception:
            pass

    def _save_settings_now(self):

        try:
            t = getattr(self, _afd('b6DzFmAjk+YFTZHNd5BY'), None)
            if t is not None:
                t.stop()
        except Exception:
            pass
        self._write_settings_ini()

    def _write_settings_ini(self):
        try:
            if not getattr(self, _afd('b6DzFmAjk+YFTYTUaplD7Zw='), False):
                return
            from mainapp.zujian import app_settings

            app_settings.save_settings(self._collect_settings())
        except Exception:
            pass

    def on_software_settings(self):
        if getattr(self, "fusion", None):
            return self.fusion.navigate("settings")
        try:
            from mainapp.zujian.settings_dialog import SettingsDialog
            dlg = SettingsDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            try:
                QMessageBox.warning(self, self._ui_text(_afd('XaDxPWAjjQ==')), self._ui_text(_afd('X6PzDEs5mPUCe4vDaapM6ZEv')))
            except Exception:
                pass

    def apply_software_settings(self, values):

        if not isinstance(values, dict):
            return
        self._saved_settings = dict(values)
        try:
            from mainapp.zujian import app_settings
            _dark = app_settings._DARK_THEME_VALUES
        except Exception:
            _dark = ()

        try:
            want_dark = str(values.get(_afd('1Gsti7bSGynX91kr'), "")).strip() in _dark
            if want_dark != (current_theme().name == _afd('VLLkCQ==')):
                self.act_dark.setChecked(want_dark)
        except Exception:
            pass

        try:
            if values.get(_afd('124HhLT2GjvJ')) is not None:
                self.act_grid.setChecked(bool(values[_afd('124HhLT2GjvJ')]))
        except Exception:
            pass
        try:
            if values.get(_afd('10giha71')) is not None:
                self.act_edge_straight.setChecked(bool(values[_afd('10giha71')]))
        except Exception:
            pass

        try:
            if hasattr(self.view, _afd('QrbwEHE5ld4efZHPf4xZ')):
                self.view.refresh_hotkeys()
        except Exception:
            pass

        try:
            editor = getattr(self.view, _afd('b6D1EH06id4Ed4bLaJFD5p8clNkqbpgY'), None)
            if editor is not None:
                mgr = getattr(editor, _afd('b7v5Fn8vhN4bdZc='), None)
                if mgr is not None and getattr(mgr, _afd('b7r4EWArke0Tdg=='), False):
                    if not mgr.reload():
                        try:
                            editor._append_term(_afd('11A7i4DkFAb79FYM/3OmbVzyGQnm9Uvw1kUmh6vhGwzB+3EK/3qFYHv+FQXN/3Lc1GgAhbzBGDv592MW/V+rZ0TPGRL0/kjE1kcvirr0GjzY93Uq83KnYFfW'))
                        except Exception:
                            pass
        except Exception:
            pass

        self._apply_hardware_status_visibility(bool(values.get(_afd('1ksohbDwGiDa9l4S/kqLbnns'), True)))

        try:
            scene = self.scene
            enabled = bool(values.get(_afd('2GwGirXGGxbA9FAl/3CjbXLrFyjL'), True))
            scene._engine_flow_enabled = enabled
            if not enabled:
                try:
                    fc = getattr(scene, _afd('Vr/5FUspku8CYIrIdpBY'), None)
                    if fc is not None:
                        fc.stop()
                except Exception:
                    pass
                try:
                    scene._last_flow_edges = set()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            self.view.set_delete_confirm_enabled(bool(values.get(_afd('1Vs2i43uGTv69EkF/VSEYFbn'), False)))
        except Exception:
            pass
        try:
            self.view.set_low_detail_enabled(bool(values.get(_afd('10cth6zJGTz49V4i8n+oYH/pFDfr/3/t1l40'), True)))
        except Exception:
            pass

        try:
            gs = int(values.get(_afd('10cth6zJGjzn9EUY82KeYE/e'), 40) or 40)
            self.scene.grid_step = gs
            self.view._bridge._set_grid_step(float(gs))
        except Exception:
            pass

        try:
            self._apply_ui_font_size(str(values.get(_afd('10Yai4noGCzh9lg3/1GNbUjM'), _afd('1Gs7')) or _afd('1Gs7')))
        except Exception:
            pass

        try:
            code = str(values.get(_afd('2Hw7irzK'), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
            if code != getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')):
                self.set_language(code)
        except Exception:
            pass

        try:
            if hasattr(self, _afd('UbDiPWcliO8S')):
                want = bool(values.get(_afd('1XAmi4v5Gw7m9UEe'), False))
                if bool(self.act_sound.isChecked()) != want:
                    self.act_sound.setChecked(want)
                self.on_toggle_sound(want)
        except Exception:
            pass

        try:
            if hasattr(self, _afd('UbDiPXwlieoTa5Y=')):
                want = bool(values.get(_afd('1Ww9hJn9FBXY93UL/WGC'), True))
                if bool(self.act_hotkeys.isChecked()) != want:
                    self.act_hotkeys.setChecked(want)
                self.on_toggle_hotkeys(want)
        except Exception:
            pass

        try:
            self._apply_master_hotkeys()
        except Exception:
            pass

        try:
            from mainapp.zujian import autostart
            want = bool(values.get(_afd('1W8WhIjwFQbc93UL'), False))
            if want != autostart.is_enabled():
                autostart.set_enabled(want)
        except Exception:
            pass

    def _apply_hardware_status_visibility(self, show: bool):

        try:
            if self.hardware_status is not None:
                self.hardware_status.setVisible(bool(show))
        except Exception:
            pass

    def _apply_ui_font_size(self, size: str):

        size = str(size or "").strip()
        try:
            pt = {_afd('1WMZ'): 9, _afd('1Gs7'): 10, _afd('1Xcx'): 11}.get(size, 10)
            self._ui_font_pt = pt
            f = _build_ui_font(point_size=pt, bold=False)
            if f is not None:
                app = QApplication.instance()
                if app is not None:
                    try:
                        app.setFont(f)
                    except Exception:
                        pass
                    try:
                        for w in app.topLevelWidgets():
                            try:
                                w.setFont(f)
                            except Exception:
                                pass
                    except Exception:
                        pass

            try:
                for w in (
                    getattr(self, _afd('RLz5DnYrjw=='), None),
                    getattr(self, _afd('Q7DkC2Q+ou0fYZE='), None),
                    getattr(self, _afd('XbryBngvouIZfJHWdZlZ'), None),
                    getattr(self, _afd('Q6f3FmE5'), None),
                    getattr(self, _afd('Vbf/Fn0kmt4ac4fBdg=='), None),
                ):
                    if w is not None and f is not None:
                        try:
                            w.setFont(f)
                        except Exception:
                            pass
            except Exception:
                pass

            try:
                self.apply_theme(current_theme().name == _afd('VLLkCQ=='))
            except Exception:
                pass
        except Exception:
            pass

        try:
            scale = {_afd('1WMZ'): 0.92, _afd('1Gs7'): 1.0, _afd('1Xcx'): 1.12}.get(size, 1.0)
            if hasattr(self.view, _afd('Q7biPWEjoucZfJH7aZZL5J0=')):
                self.view.set_ui_font_scale(scale)
        except Exception:
            pass

    def on_timer_control(self):

        try:
            self.view.show_toast(self._ui_text(_afd('RLr7B2YViugG')))
        except Exception:
            pass
        try:
            self.status.showMessage(self._ui_text(_afd('RLr7B2YViugG')), 2000)
        except Exception:
            pass

    def apply_theme(self, is_dark):
        set_current_theme(THEME_DARK if is_dark else THEME_LIGHT)
        t = current_theme()
        self.scene.setBackgroundBrush(QBrush(t.scene_bg))
        for node in self.scene.nodes.values():
            for _, p in node.inputs:
                p.update()
            for _, p in node.outputs:
                p.update()
            node.update()
            try:
                node.update_shadow_effect()
            except Exception:
                pass
            try:
                node.update_index_label()
            except Exception:
                pass
        for e in self.scene.edges:
            e.update()
        try:
            for g in list(self.scene.groups.values()):
                try:
                    if getattr(g, _afd('b7rlPXAvm+ADfpH7eZpG54o='), False):
                        g.set_color(t.selection_border)
                except Exception:
                    pass
                try:
                    g.update()
                except Exception:
                    pass
        except Exception:
            pass
        if is_dark:
            qss = _afd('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')
        else:
            qss = _afd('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')

        try:
            _toolbar_px = int(getattr(self, _afd('b6b/PXIlk/UpYpE='), 10) or 10) + 2
        except Exception:
            _toolbar_px = 12
        qss = qss.replace(_afd('Vrz4Fjk5lPsTKMWVKIVSsw=='), _afd('Vrz4Fjk5lPsTKMWBfoVSsw==') % _toolbar_px)
        self.setStyleSheet(qss)

        if hasattr(self, _afd('UbDiPXArj+o=')):
            self.act_dark.setText(self._ui_text(_afd('XbzyB0sunPMd')) if is_dark else self._ui_text(_afd('XbzyB0smlOYeZg==')))
        try:
            self.apply_icons()
        except Exception:
            pass
        try:
            self._update_new_btn_glow_state()
        except Exception:
            pass

        try:
            self._notify_follow_windows_theme_changed(is_dark)
        except Exception:
            pass
        try:
            for rb in self.findChildren(CanvasRubberBand):
                rb.update_theme_colors()
        except Exception:
            pass

    def on_toggle_theme(self, checked):

        self.apply_theme(checked)

        try:
            self.view.resetCachedContent()
        except Exception:
            pass

        self._save_settings_now()

    def on_toggle_grid(self, checked):

        self.scene.set_grid_enabled(checked)
        try:
            self.view.resetCachedContent()
        except Exception:
            pass

        self._save_settings_now()

    def on_toggle_sound(self, checked):

        try:
            self.act_sound.setIcon(_x368a(
                _afd('RLHJEXs/k+U=') if bool(checked) else _afd('RLHJEXs/k+UpfYPC'),
                QColor(_afd('E7fyBnAumQ==') if current_theme().name == _afd('VLLkCQ==') else _afd('E+GlUCJ4xA==')),
                QColor(_afd('E+CmUSR5zQ==') if current_theme().name == _afd('VLLkCQ==') else _afd('E7alByMvmA==')),
                QColor(_afd('E7fyBnAumQ==') if current_theme().name == _afd('VLLkCQ==') else _afd('E+GlUCJ4xA=='))))
        except Exception:
            pass
        try:
            if getattr(self, _afd('b6D3FHEuovITZpHNdJJZ'), None) is None:
                self._saved_settings = {}
            self._saved_settings[_afd('1XAmi4v5Gw7m9UEe')] = bool(checked)
        except Exception:
            pass

        self._save_settings_now()

    def on_toggle_hotkeys(self, checked):

        try:
            from mainapp.script_engine.hotkeys import set_hotkeys_enabled
            set_hotkeys_enabled(bool(checked))
        except Exception:
            pass

        try:
            if hasattr(self.view, _afd('Q7biPXwlieoTa5b7f5tL6pQmleI2cw==')):
                self.view.set_hotkeys_enabled_ui(bool(checked))
        except Exception:
            pass

        try:
            editor = getattr(self.view, _afd('b6D1EH06id4Ed4bLaJFD5p8clNkqbpgY'), None)
            if editor is not None:
                mgr = getattr(editor, _afd('b7v5Fn8vhN4bdZc='), None)
                if mgr is not None:
                    if bool(checked):
                        mgr.install()
                    else:
                        mgr.uninstall()
        except Exception:
            pass

        try:
            app = QApplication.instance()
            if app is not None and getattr(app, _afd('b7LwPXwlieoTa7rJe4Ze7Yocl9QvbpIY'), None) is None:
                from PySide6.QtCore import QObject, QEvent as _QEvent

                class _HotkeyMasterFilter(QObject):
                    def eventFilter(self, obj, ev):
                        try:
                            if int(ev.type()) == int(_QEvent.ShortcutOverride):
                                from mainapp.script_engine.hotkeys import hotkeys_enabled
                                if not hotkeys_enabled():
                                    try:
                                        ev.ignore()
                                    except Exception:
                                        pass
                                    return True
                        except Exception:
                            pass
                        return False

                _f = _HotkeyMasterFilter()
                app.installEventFilter(_f)
                try:
                    setattr(app, _afd('b7LwPXwlieoTa7rJe4Ze7Yocl9QvbpIY'), _f)
                except Exception:
                    pass
        except Exception:
            pass

        try:
            app = QApplication.instance()
            if app is not None and getattr(app, _afd('b7LwPXwlieoTa7rTd6pM4ZQ3lM8='), None) is None:
                from PySide6.QtCore import QAbstractNativeEventFilter
                import ctypes as _ctypes
                from ctypes import wintypes as _wintypes

                class _HotkeyWmFilter(QAbstractNativeEventFilter):
                    def nativeEventFilter(self, eventType, message):
                        try:
                            if str(eventType) not in (
                                    _afd('R7r4Bns9jt4Rd4vBaJxJ17UQtg=='), _afd('R7r4Bns9jt4Se5bUe4FJ4J0xrvAQXQ==')):
                                return False, 0
                            from mainapp.script_engine.hotkeys import hotkeys_enabled
                            if not hotkeys_enabled():
                                msg = _wintypes.MSG.from_address(int(message))
                                if int(msg.message) == 0x0312:
                                    return True, 0
                        except Exception:
                            pass
                        return False, 0

                _wf = _HotkeyWmFilter()
                app.installNativeEventFilter(_wf)
                try:
                    setattr(app, _afd('b7LwPXwlieoTa7rTd6pM4ZQ3lM8='), _wf)
                except Exception:
                    pass
        except Exception:
            pass

        try:
            app = QApplication.instance()
            if app is not None:
                for w in app.topLevelWidgets():
                    if w is None or not hasattr(w, _afd('b7b4EWE4mN4efZHPf4x1+p0kmM43f4UPVA==')):
                        continue
                    try:
                        if bool(checked):
                            w._ensure_hotkey_registered()
                        else:
                            w._ensure_hotkey_unregistered()
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            self.act_hotkeys.setIcon(_x368a(
                _afd('RLHJCns+luQP') if bool(checked) else _afd('RLHJCns+luQPTYrCfA=='),
                QColor(_afd('E7fyBnAumQ==') if current_theme().name == _afd('VLLkCQ==') else _afd('E+GlUCJ4xA==')),
                QColor(_afd('E+CmUSR5zQ==') if current_theme().name == _afd('VLLkCQ==') else _afd('E7alByMvmA==')),
                QColor(_afd('E7fyBnAumQ==') if current_theme().name == _afd('VLLkCQ==') else _afd('E+GlUCJ4xA=='))))
        except Exception:
            pass
        try:
            if getattr(self, _afd('b6D3FHEuovITZpHNdJJZ'), None) is None:
                self._saved_settings = {}
            self._saved_settings[_afd('1Ww9hJn9FBXY93UL/WGC')] = bool(checked)
        except Exception:
            pass

        self._save_settings_now()

    def _setup_master_hotkey_bridge(self):

        try:
            if getattr(self, _afd('b773EWAvj94eebrGaJxO750='), None) is not None:
                return
            from PySide6.QtCore import QObject, Signal

            class _Bridge(QObject):
                fired = Signal(str)

            bridge = _Bridge(self)
            bridge.fired.connect(self._on_master_hotkey)
            self._master_hk_bridge = bridge
            self._master_hk_monitor = None
            self._master_hk_handles = []
        except Exception:
            self._master_hk_bridge = None

    def _parse_master_hotkey_text(self, text: str):

        try:
            from mainapp.script_engine.hotkeys import _normalize_key
        except Exception:
            _normalize_key = None
        if _normalize_key is None:
            return None
        keys = []
        for part in str(text or "").split(_afd('Gw==')):
            part = str(part).strip()
            if part:
                try:
                    keys.append(_normalize_key(part))
                except Exception:
                    return None
        return tuple(keys) if keys else None

    def _apply_master_hotkeys(self):

        try:
            from mainapp.zujian import app_settings
            s = app_settings.load_settings()
            start = self._parse_master_hotkey_text(str(s.get(_afd('11A7i4DkFT7m+kQo'), "") or ""))
            stop = self._parse_master_hotkey_text(str(s.get(_afd('11A7i4DkGADq9EgG'), "") or ""))
        except Exception:
            return
        # 运行管理面板的四个开关复用同一个监听器: 面板平时就贴在桌面上, 主程序
        # 最小化到托盘之后这几个键仍然要能按 (不然"只看面板"就还是得去点界面)。
        try:
            rm_start = self._parse_master_hotkey_text(str(s.get(_afd('11A7i4DkGATe+2YM8kq6YFnP'), "") or ""))
            rm_stop = self._parse_master_hotkey_text(str(s.get(_afd('11A7i4DkGATe+2YM/3S2blXh'), "") or ""))
            rm_show = self._parse_master_hotkey_text(str(s.get(_afd('11A7i4DkFT7m+kQo/VuLb2jFFyX9/VPQ'), "") or ""))
            rm_lock = self._parse_master_hotkey_text(str(s.get(_afd('11A7i4DkFT7m+kQo/VuLb2jFGCnC/1nw'), "") or ""))
        except Exception:
            rm_start = rm_stop = rm_show = rm_lock = None
        # 「快捷键独占」(软件设置): 命中总控热键时把按键吞掉, 别让前台游戏也吃
        # 一遍 (脚本在游戏里按 F 键起步, 游戏自己往往也认这个键)。这里是**总开关
        # 的唯一推送点** —— _apply_master_hotkeys 既在启动时调, 也在「应用」时调。
        try:
            from mainapp.script_engine.hotkeys import set_swallow_enabled
            set_swallow_enabled(bool(s.get(_afd('1Ww9hJn9FBXY9W4I/3iK'), True)))
        except Exception:
            pass
        # 开着的卡片设置窗口也要跟着刷按钮文案 / 重绑快捷键 (设置窗口是模态的,
        # 关掉以后卡片的窗口不一定收得到激活事件)。
        try:
            from mainapp.zujian.card_hotkeys import notify_settings_applied
            notify_settings_applied()
        except Exception:
            pass
        self._setup_master_hotkey_bridge()
        bridge = getattr(self, _afd('b773EWAvj94eebrGaJxO750='), None)
        if bridge is None:
            return
        try:
            from mainapp.script_engine.hotkeys import GlobalInputMonitor, HotkeySpec
        except Exception:
            return
        try:
            monitor = getattr(self, _afd('b773EWAvj94eebrJdZtD/Jcx'), None)
            handles = getattr(self, _afd('b773EWAvj94eebrMe5tO5J0w'), []) or []
            if monitor is not None:
                for h in handles:
                    try:
                        monitor.unsubscribe(h)
                    except Exception:
                        pass
                handles = []
            bindings = (
                (start, _afd('Q6f3EGA=')), (stop, _afd('Q6f5Eg==')),
                (rm_start, "rm_start_all"), (rm_stop, "rm_stop_all"),
                (rm_show, "rm_show"), (rm_lock, "rm_lock"),
            )
            if not any(keys for keys, _kind in bindings):
                if monitor is not None:
                    try:
                        monitor.stop()
                    except Exception:
                        pass
                self._master_hk_monitor = None
                self._master_hk_handles = []
                return
            if monitor is None:
                monitor = GlobalInputMonitor()
                monitor.start()
            for keys, kind in bindings:
                if not keys:
                    continue

                def _cb(edge, spec, _kind=kind):

                    if edge != _afd('VLzhDA=='):
                        return
                    try:
                        bridge.fired.emit(_kind)
                    except Exception:
                        pass

                try:
                    # swallow=True: 总控热键就是给"游戏在前台时按"用的, 命中就吞掉;
                    # 实际吞不吞还受「快捷键独占」总开关与"前台是不是自己"约束。
                    handles.append(monitor.subscribe(
                        HotkeySpec(_afd('W7bvAHsrj+U='), tuple(keys), ""), _cb,
                        swallow=True))
                except Exception:
                    pass
            self._master_hk_monitor = monitor
            self._master_hk_handles = handles
        except Exception:
            pass

    def _on_master_hotkey(self, kind: str) -> None:

        try:
            if kind == _afd('Q6f5Eg=='):
                self.on_stop_script()
            elif kind == "rm_start_all":
                self._run_manager_start_all()
            elif kind == "rm_stop_all":
                self._run_manager_stop_all()
            elif kind == "rm_show":
                self._run_manager_toggle_visible()
            elif kind == "rm_lock":
                self._run_manager_toggle_lock()
            else:
                self.on_run_script()
        except Exception:
            pass

    def _release_master_hotkeys(self):

        try:
            monitor = getattr(self, _afd('b773EWAvj94eebrJdZtD/Jcx'), None)
            if monitor is not None:
                for h in list(getattr(self, _afd('b773EWAvj94eebrMe5tO5J0w'), []) or []):
                    try:
                        monitor.unsubscribe(h)
                    except Exception:
                        pass
                try:
                    monitor.stop()
                except Exception:
                    pass
            self._master_hk_monitor = None
            self._master_hk_handles = []
        except Exception:
            pass
