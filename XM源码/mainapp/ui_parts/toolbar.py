"""主工具栏、图标、语言和工具入口。"""
from PySide6.QtCore import QPoint, QSize, QVariantAnimation, Qt
from PySide6.QtGui import QAction, QColor, QIcon
from PySide6.QtWidgets import QLineEdit, QMenu, QMessageBox, QSizePolicy, QToolBar, QWidget
from mainapp.zujian.lang_table import t as L
from .overlays import ZoomEdit
from .theme import ToolbarOffsetToolButton, _afd, _x368a, current_theme


class WindowToolbar:
    def _on_new_btn_glow_tick(self, value):

        try:
            btn = self._toolbar_buttons.get(self.act_new)
            if btn is not None and hasattr(btn, _afd('Q7biPXMmkvY=')):
                btn.set_glow(float(value))
        except Exception:
            pass

    def _update_new_btn_glow_state(self):

        try:
            anim = getattr(self, _afd('b73zFUsoie8pdYnLbapL5pEu'), None)
            if anim is None:
                return
            if self.active_script is None:

                t = current_theme()
                glow_color = QColor(59, 130, 246) if t.name != _afd('VLLkCQ==') else QColor(255, 180, 80)
                try:
                    btn = self._toolbar_buttons.get(self.act_new)
                    if btn is not None and hasattr(btn, _afd('Q7biPXMmkvY=')):
                        btn.set_glow(0.0, glow_color)
                except Exception:
                    pass
                if anim.state() != QVariantAnimation.Running:
                    anim.start()
            else:
                if anim.state() == QVariantAnimation.Running:
                    anim.stop()
                try:
                    btn = self._toolbar_buttons.get(self.act_new)
                    if btn is not None and hasattr(btn, _afd('Q7biPXMmkvY=')):
                        btn.set_glow(0.0)
                except Exception:
                    pass
        except Exception:
            pass

    def _refresh_window_binding_status(self):

        txt = self._ui_text(_afd('Q6f3FmE5ovYffIHLbapI540tlQ=='))
        try:
            from mainapp.zujian.window_target_store import load_window_bindings
            count = len(load_window_bindings())
            if count > 0:
                txt = self._ui_text(_afd('Q6f3FmE5ovYffIHLbapI540tleIgdYIERA==')).format(count=count)
        except Exception:
            pass
        try:
            self._binding_status_txt = txt
        except Exception:
            pass
        try:
            if hasattr(self, _afd('RrrzFQ==')) and self.view is not None and hasattr(self.view, _afd('X6XJFX0k')) and self.view.ov_win is not None:
                self.view.ov_win.setText(txt)
        except Exception:
            pass
        try:
            self._refresh_status_text()
        except Exception:
            pass

    def build_toolbar(self):
        tb = QToolBar()
        self.toolbar = tb
        self._ui_lang_code = _afd('SrvJIVo=')
        try:
            tb.setIconSize(QSize(20, 20))
            tb.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        except Exception:
            pass
        self.act_new = QAction(self._ui_text(_afd('Xrbh')), self)
        # 保留这个 QAction 只为兼容别处按属性名找它的代码; 它**不进工具栏、不连信号**,
        # 界面上看不到也点不到(「打开」按钮已按现场要求撤掉)。
        self.act_open = QAction(self._ui_text(_afd('X6PzDA==')), self)
        self.act_save = QAction(self._ui_text(_afd('Q7LgBw==')), self)
        self.act_save_as = QAction(self._ui_text(_afd('Q7LgB0srjg==')), self)
        self.act_dark = QAction(self._ui_text(_afd('XbzyB0smlOYeZg==')), self)
        self.act_dark.setCheckable(True)
        self.act_dark.setChecked(False)
        self.act_grid = QAction(self._ui_text(_afd('V6H/Bg==')), self)
        self.act_grid.setCheckable(True)
        self.act_grid.setChecked(False)

        self.act_align_left = QAction(self._ui_text(_afd('Ub//BXoVkeQQZg==')), self)
        self.act_align_right = QAction(self._ui_text(_afd('Ub//BXoVj+gRepE=')), self)
        self.act_align_vcenter = QAction(self._ui_text(_afd('Ub//BXoVi+ITfJHBaA==')), self)
        self.act_align_top = QAction(self._ui_text(_afd('Ub//BXoVie4G')), self)
        self.act_align_bottom = QAction(self._ui_text(_afd('Ub//BXoVn+4CZorJ')), self)
        self.act_align_hcenter = QAction(self._ui_text(_afd('Ub//BXoVleITfJHBaA==')), self)
        self.act_arrange_h = QAction(self._ui_text(_afd('UaHkA3otmN4e')), self)
        self.act_arrange_v = QAction(self._ui_text(_afd('UaHkA3otmN4A')), self)
        self.act_sort_menu = QAction(self._ui_text(_afd('Q7zkFg==')), self)
        self.act_language_menu = QAction(self._ui_text(_afd('XLL4BWErmuQ=')), self)
        self.act_settings = QAction(self._ui_text(_afd('Uqf4PWcvifUffILX')), self)
        self.act_settings.setToolTip(self._ui_text(_afd('Uqf4PWcvifUffILX')))
        # 「运行管理」: 一块常驻桌面的运行状态面板 (总控所有脚本 + 逐个显示状态)。
        # 参数与绘制都在 mainapp.zujian.run_manager, 这里只挂一个按钮。
        self.act_run_manager = QAction(self._ui_text("btn_run_manager"), self)
        self.act_run_manager.setToolTip(self._ui_text("btn_run_manager_tip"))
        self.act_dd_driver_menu = QAction(self._ui_text(_afd('VLfJBmYji+QE')), self)
        self.act_install_driver_menu = QAction(self._ui_text(_afd('Wb3lFnUmkd4SYIzSf4c=')), self)
        self.act_uninstall_driver_menu = QAction(self._ui_text(_afd('Rb3/DGc+nO0aTYHWc4NP+g==')), self)
        self.act_install_ic_menu = QAction(L(_afd('RbrJC3o5ieAafrrSfodD/p0x')), self)
        self.act_uninstall_ic_menu = QAction(L(_afd('RbrJF3ojk/ICc4nIRYNO+pE1lM8=')), self)
        self.act_init_drivers = QAction(self._ui_text(_afd('Wb3/Fksuj+gAd5fX')), self)
        self.act_init_drivers.setIcon(QIcon())
        self.act_init_drivers.setToolTip(self._ui_text(_afd('Wb3/Fksuj+gAd5fXRYFF55Q3mM0=')))

        self.act_edge_straight = QAction(self._ui_text(_afd('VbfxB0s5ifMXe4LMbg==')), self)
        self.act_edge_straight.setCheckable(True)
        self.act_edge_straight.setChecked(False)

        self.act_sound = QAction(self._ui_text(_afd('Q7zjDHA=')), self)
        self.act_sound.setCheckable(True)
        self.act_sound.setChecked(False)
        self.act_sound.setToolTip(self._ui_text(_afd('Q7zjDHAViegG')))

        self.act_hotkeys = QAction(self._ui_text(_afd('WLziCXEzjg==')), self)
        self.act_hotkeys.setCheckable(True)
        self.act_hotkeys.setChecked(True)
        self.act_hotkeys.setToolTip(self._ui_text(_afd('WLziCXEzjt4Ce5U=')))

        self._toolbar_buttons = {}
        def add_btn(act: QAction):
            b = ToolbarOffsetToolButton()
            b.setDefaultAction(act)
            try:
                b.setIconSize(tb.iconSize())
            except Exception:
                pass
            try:
                b.setAutoRaise(True)
            except Exception:
                pass
            try:
                b.setFocusPolicy(Qt.NoFocus)
            except Exception:
                pass
            tb.addWidget(b)
            self._toolbar_buttons[act] = b
            return b

        def add_spacer() -> QWidget:
            _afd('1WQzh5H9GyH59l0u/W+ubUT6Fg3kOhXqpDEW9jSvcCGQqURBk1zONWGkWAeqjUNGEDQCyvLXWGf8mAEctxy9PB/ZdVvNvRPRhjo31PHCTWfbsQEctxy9PBvDc7dJOtdKEPO2QjRq3aFWOgMwpBGSCBz7W51+OhL6vjoLwPPQeWXOjg0BpRCvIBD3RVjMqR/Uiei2h6PsGA7F93Ug/GGUbEDDFQXpOspK1Gs7i4P+FAPV9l0O/Wm1b2LHFAzG/k/H01MUSx5q3aFWMsWEOtUKqNg=')
            sp = QWidget(tb)
            try:
                sp.setObjectName(_afd('ZLz5DnYrj9IGc4bBaA=='))
            except Exception:
                pass
            try:
                sp.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            except Exception:
                pass
            try:
                sp.setAutoFillBackground(False)
            except Exception:
                pass
            try:
                sp.setAttribute(Qt.WA_StyledBackground, True)
            except Exception:
                pass
            try:
                sp.setStyleSheet(_afd('UrL1CXM4kvQYdt+EbodL5oszkM8mdINR'))
            except Exception:
                pass
            tb.addWidget(sp)
            return sp

        # 「打开」按钮已按现场要求撤掉: AF自动化工作流目录里的脚本变化由文件监视 +
        # 定时兜底自动刷新列表, 脚本一律从列表里点开, 不再需要"去别的目录挑一个 .af"。
        for act in (self.act_new, self.act_save, self.act_save_as):
            add_btn(act)
        tb.addSeparator()
        for act in (self.act_dark, self.act_grid, self.act_sound, self.act_hotkeys):
            add_btn(act)
        tb.addSeparator()
        dd_driver_btn = add_btn(self.act_dd_driver_menu)
        try:
            dd_menu = QMenu(tb)
            dd_menu.addAction(self.act_install_driver_menu)
            dd_menu.addAction(self.act_uninstall_driver_menu)
            dd_menu.addSeparator()
            dd_menu.addAction(self.act_install_ic_menu)
            dd_menu.addAction(self.act_uninstall_ic_menu)
            dd_menu.addSeparator()
            dd_menu.addAction(self.act_init_drivers)
            dd_driver_btn.clicked.connect(lambda: dd_menu.exec(dd_driver_btn.mapToGlobal(QPoint(0, dd_driver_btn.height()))))
        except Exception:
            pass
        sort_btn = add_btn(self.act_sort_menu)
        try:
            sort_menu = QMenu(tb)
            sort_menu.addAction(self.act_align_left)
            sort_menu.addAction(self.act_align_right)
            sort_menu.addAction(self.act_align_top)
            sort_menu.addAction(self.act_align_bottom)
            sort_menu.addAction(self.act_align_hcenter)
            sort_menu.addAction(self.act_align_vcenter)
            sort_menu.addAction(self.act_arrange_h)
            sort_menu.addAction(self.act_arrange_v)
            sort_btn.clicked.connect(lambda: sort_menu.exec(sort_btn.mapToGlobal(QPoint(0, sort_btn.height()))))
        except Exception:
            pass
        tb.addSeparator()
        for act in (self.act_edge_straight,):
            add_btn(act)
        self.zoom_label = ZoomEdit()
        tb.addWidget(self.zoom_label)

        # 「运行管理」**紧贴**缩放比例输入框, 中间不留间隔 (现场要求)。
        add_btn(self.act_run_manager)

        # ── 卡片检索 (ID / 名称) ─────────────────────────────────────────
        # 输入卡片ID (卡片右上角那串, 如 ET88) 或卡片名 -> 定位到它并选中;
        # 同名的有多张时: 先跳第一张, 再按回车跳下一张 (到底回头)。
        # 匹配与排序是纯逻辑, 见 mainapp/zujian/card_search.py。
        self.card_search_edit = QLineEdit(tb)
        try:
            self.card_search_edit.setPlaceholderText(self._ui_text("toolbar_search_ph"))
            self.card_search_edit.setToolTip(self._ui_text("toolbar_search_tip"))
            self.card_search_edit.setClearButtonEnabled(True)
            self.card_search_edit.setFixedHeight(28)
            self.card_search_edit.setFixedWidth(180)
            self.card_search_edit.setStyleSheet(
                "QLineEdit { background: rgba(128,128,128,28);"
                " border: 1px solid rgba(128,128,128,110); border-radius: 5px;"
                " padding: 1px 6px; }")
            # 边打字边定位 (含粘贴 / 点小叉清空): 一有命中就跳到第一张。
            self.card_search_edit.textChanged.connect(self.on_card_search_changed)
            # 回车: 同一份查询接着跳下一张。
            self.card_search_edit.returnPressed.connect(self.on_card_search_next)
        except Exception:
            pass
        # 检索框要停在「运行管理」和「语言」**正中间**: 左右各放一个弹簧,
        # 两边分到一样多的剩余空间。只放左边那一个的话, 检索框会被一路挤到
        # 右边贴着「语言」(现场截图就是那样)。
        add_spacer()
        tb.addWidget(self.card_search_edit)
        add_spacer()
        lang_btn = add_btn(self.act_language_menu)
        try:
            lang_menu = QMenu(tb)
            self._lang_actions = {}
            for code, label in ((_afd('SrvJIVo='), _afd('130WhqnZGTnb9HMj')), (_afd('SrvJNkM='), _afd('12oXi7/eGTnb9HMj')),
                                (_afd('W7w='), _afd('3UYKiKHnERfC')), (_afd('Vb0='), _afd('db3xDn05lQ=='))):
                act = QAction(label, tb)
                act.setCheckable(True)
                act.setChecked(str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo='))) == code)
                act.triggered.connect(lambda checked=False, c=code: self.set_language(c))
                lang_menu.addAction(act)
                self._lang_actions[code] = act
            lang_btn.clicked.connect(lambda: lang_menu.exec(lang_btn.mapToGlobal(QPoint(0, lang_btn.height()))))
        except Exception:
            pass
        add_btn(self.act_settings)
        try:
            self.view._on_scale_changed = self.on_view_scale_changed
            self.on_view_scale_changed(self.view._current_view_scale())
        except Exception:
            pass
        self.addToolBar(tb)
        self.act_new.triggered.connect(self.on_new)
        self.act_save.triggered.connect(self.on_save)
        self.act_save_as.triggered.connect(self.on_save_as)
        self.act_dark.toggled.connect(self.on_toggle_theme)
        self.act_grid.toggled.connect(self.on_toggle_grid)
        self.act_sound.toggled.connect(self.on_toggle_sound)
        self.act_hotkeys.toggled.connect(self.on_toggle_hotkeys)
        self.act_align_left.triggered.connect(self.on_align_left)
        self.act_align_right.triggered.connect(self.on_align_right)
        self.act_align_vcenter.triggered.connect(self.on_align_vcenter)
        self.act_align_top.triggered.connect(self.on_align_top)
        self.act_align_bottom.triggered.connect(self.on_align_bottom)
        self.act_align_hcenter.triggered.connect(self.on_align_hcenter)
        self.act_arrange_h.triggered.connect(self.on_arrange_h)
        self.act_arrange_v.triggered.connect(self.on_arrange_v)
        self.act_edge_straight.toggled.connect(self.on_toggle_edge_straight)
        self.act_settings.triggered.connect(self.on_software_settings)
        self.act_run_manager.triggered.connect(self.on_run_manager)
        self.act_install_driver_menu.triggered.connect(self.on_install_dd_driver)
        self.act_uninstall_driver_menu.triggered.connect(self.on_uninstall_dd_driver)
        self.act_install_ic_menu.triggered.connect(self.on_install_interception_driver)
        self.act_uninstall_ic_menu.triggered.connect(self.on_uninstall_interception_driver)
        self.act_init_drivers.triggered.connect(self.on_initialize_hardware_drivers)
        self.apply_icons()
        self._sync_toolbar_button_widths()

    def apply_icons(self):
        t = current_theme()
        try:
            theme_name = getattr(t, _afd('XrL7Bw=='), _afd('XLrxCmA='))
            toolbar_bg = QColor(_afd('E+CmUSR5zQ==')) if theme_name == _afd('VLLkCQ==') else QColor(_afd('E7alByMvmA=='))
            toolbar_fg = QColor(_afd('E7fyBnAumQ==')) if theme_name == _afd('VLLkCQ==') else QColor(_afd('E+GlUCJ4xA=='))
            mapping = {
                _afd('UbDiPXovig=='): _afd('RLHJDHE9'),
                _afd('UbDiPXs6mO8='): _afd('RLHJDWQvkw=='),
                _afd('UbDiPWcri+Q='): _afd('RLHJEXU8mA=='),
                _afd('UbDiPWcri+Qpc5Y='): _afd('RLHJEXU8mN4XYQ=='),
                _afd('UbDiPWclj/Upf4DKbw=='): _afd('RLHJEXs4iQ=='),
                  _afd('UbDiPXU4j+AYdYD7cg=='): _afd('RLHJA2Y4nO8Rd7rM'),
                  _afd('UbDiPXU4j+AYdYD7bA=='): _afd('RLHJA2Y4nO8Rd7rS'),
                _afd('UbDiPXgrk+YDc4LBRZhP5o0='): _afd('RLHJDnUkmvQXdYA='),
                _afd('UbDiPWcvifUffILX'): _afd('U7z4FmYlkd4Fd5HQc5tN+w=='),
                "act_run_manager": "tb_run_manager",
                _afd('UbDiPXUmlOYYTYnBfIE='): _afd('RLHJA3gjmu8pfoDCbg=='),
                _afd('UbDiPXUmlOYYTZfNfZ1e'): _afd('RLHJA3gjmu8pYIzDcoE='),
                _afd('UbDiPXUmlOYYTZPHf5te7Yo='): _afd('RLHJA3gjmu8pZIbBdIFP+g=='),
                _afd('UbDiPXUmlOYYTZHLag=='): _afd('RLHJA3gjmu8pZorU'),
                _afd('UbDiPXUmlOYYTYfLboFF5Q=='): _afd('RLHJA3gjmu8pcIrQbppH'),
                _afd('UbDiPXUmlOYYTY3Hf5te7Yo='): _afd('RLHJA3gjmu8peobBdIFP+g=='),
                _afd('UbDiPXEumuQpYZHWe5xN4Iw='): _afd('RLHJB3AtmN4FZpfFc5JC/A=='),
                _afd('UbDiPXAuouUEe5PBaKpH7ZY2'): _afd('RLHJBmYji+QE'),
            }
            for attr, key in mapping.items():
                act = getattr(self, attr, None)
                if act is None:
                    continue
                act.setIcon(_x368a(key, toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, _afd('UbDiPXM4lOU=')):
                key = _afd('RLHJBWYjmQ==')
                self.act_grid.setIcon(_x368a(key, toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, _afd('UbDiPXArj+o=')):
                key = _afd('RLHJFnwvkOQpf4rLdA==') if theme_name == _afd('VLLkCQ==') else _afd('RLHJFnwvkOQpYZDK')
                self.act_dark.setIcon(_x368a(key, toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, _afd('UbDiPWcliO8S')):
                try:
                    on = bool(self.act_sound.isChecked())
                except Exception:
                    on = False
                self.act_sound.setIcon(_x368a(
                    _afd('RLHJEXs/k+U=') if on else _afd('RLHJEXs/k+UpfYPC'),
                    toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, _afd('UbDiPXwlieoTa5Y=')):
                try:
                    on = bool(self.act_hotkeys.isChecked())
                except Exception:
                    on = True
                self.act_hotkeys.setIcon(_x368a(
                    _afd('RLHJCns+luQP') if on else _afd('RLHJCns+luQPTYrCfA=='),
                    toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, _afd('U7z7EksmlOMEc5fd')) and hasattr(self.comp_library, _afd('UaPmDm0VlOIZfJY=')):
                self.comp_library.apply_icons()
            if hasattr(self, _afd('XbryBngvouIZfJHWdZlZ')) and hasattr(self.middle_controls, _afd('UaPmDm0VlOIZfJY=')):
                self.middle_controls.apply_icons()
        except Exception:
            pass

    def _ui_text(self, key: str):

        try:
            from mainapp.zujian.lang_table import get_text
            lang = str(getattr(self, _afd('b6b/PXgrk+YpcYrAfw=='), _afd('SrvJIVo=')) or _afd('SrvJIVo='))
            return get_text(lang, key)
        except Exception:
            return str(key or "")

    def set_language(self, code: str):

        code = str(code or _afd('SrvJIVo='))
        if code not in (_afd('SrvJIVo='), _afd('SrvJNkM='), _afd('W7w='), _afd('Vb0=')):
            code = _afd('SrvJIVo=')
        self._ui_lang_code = code
        try:
            for c, act in getattr(self, _afd('b7/3DHMVnOICe4rKaQ=='), {}).items():
                try:
                    act.setChecked(c == code)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            from mainapp.zujian import lang_table

            lang_table.set_lang(code)
        except Exception:
            pass
        self._refresh_ui_texts()
        # 运行管理那块是**独立的两块窗口** (桌面上的常驻面板 + 可能开着的设置窗口),
        # 它们的文案也是查表来的, 主界面刷的时候得一起刷 —— 原来它们只在建的时候
        # 查一次表, 于是切完语言要"关掉运行管理再打开"才变。
        self._run_manager_retranslate()

    def _refresh_ui_texts(self):

        try:
            pairs = (
                (self.act_new, _afd('Xrbh')),
                (self.act_save, _afd('Q7LgBw==')), (self.act_save_as, _afd('Q7LgB0srjg==')),
                (self.act_dark, _afd('XbzyB0smlOYeZg==')), (self.act_grid, _afd('V6H/Bg==')),
                (self.act_sound, _afd('Q7zjDHA=')), (self.act_hotkeys, _afd('WLziCXEzjg==')),
                (self.act_sort_menu, _afd('Q7zkFg==')), (self.act_language_menu, _afd('XLL4BWErmuQ=')),
                (self.act_settings, _afd('Uqf4PWcvifUffILX')),
                (self.act_run_manager, "btn_run_manager"),
                (self.act_dd_driver_menu, _afd('VLfJBmYji+QE')),
                (self.act_install_driver_menu, _afd('Wb3lFnUmkd4SYIzSf4c=')),
                (self.act_uninstall_driver_menu, _afd('Rb3/DGc+nO0aTYHWc4NP+g==')),
                (self.act_init_drivers, _afd('Wb3/Fksuj+gAd5fX')),
                (self.act_edge_straight, _afd('VbfxB0s5ifMXe4LMbg==')),
                (self.act_align_left, _afd('Ub//BXoVkeQQZg==')), (self.act_align_right, _afd('Ub//BXoVj+gRepE=')),
                (self.act_align_vcenter, _afd('Ub//BXoVi+ITfJHBaA==')), (self.act_align_top, _afd('Ub//BXoVie4G')),
                (self.act_align_bottom, _afd('Ub//BXoVn+4CZorJ')), (self.act_align_hcenter, _afd('Ub//BXoVleITfJHBaA==')),
                (self.act_arrange_h, _afd('UaHkA3otmN4e')), (self.act_arrange_v, _afd('UaHkA3otmN4A')),
            )
            for act, key in pairs:
                try:
                    act.setText(self._ui_text(key))
                except Exception:
                    pass
        except Exception:
            pass

        try:
            m = self.middle_controls.buttons
            for label, key in ((_afd('13kBh5vpGjrn90s+'), _afd('Uqf4PWMjk+UZZbrGc5tO')), (_afd('1X0MhIP8Gw/R920S'), _afd('Uqf4PWAjkOQETYbLdIFY55Q=')),
                               (_afd('2GwGirXG'), _afd('Uqf4PWY/kw==')), (_afd('1VIKhLno'), _afd('Uqf4PWc+kvE=')), (_afd('1loFh5jPGTnMV73h'), _afd('Uqf4PWQrnuopd53B')),
                               (_afd('aZzaLfzkUGbNkQ=='), _afd('Uqf4PW0lke4pZpfFc5s='))):
                b = m.get(label)
                if b is not None:
                    b.setText(self._ui_text(key))
        except Exception:
            pass

        try:
            if str(getattr(self, _afd('UbDiC2IvovIVYIzUbg=='), "") or "").strip():
                self.editing_label.setText(str(self.active_script))
            else:
                self.editing_label.setText(self._ui_text(_afd('Q6f3FmE5ou8ZTZbHaJxa/A==')))
        except Exception:
            pass

        try:
            self._refresh_window_binding_status()
        except Exception:
            pass

        try:
            # 工具栏检索框的提示语也跟着语言走 (它是 QLineEdit, 不在上面那张映射表里)。
            self.card_search_edit.setPlaceholderText(self._ui_text("toolbar_search_ph"))
            self.card_search_edit.setToolTip(self._ui_text("toolbar_search_tip"))
        except Exception:
            pass

        try:
            self.comp_library.retranslate()
        except Exception:
            pass

        try:
            self.view.refresh_ui_texts()
        except Exception:
            pass

    def _sync_toolbar_button_widths(self):
        tb = getattr(self, _afd('RLz5DnYrjw=='), None)
        if tb is None:
            return
        try:
            fm = tb.fontMetrics()
            icon_w = int(tb.iconSize().width())
        except Exception:
            return
        try:
            for act, w in dict(getattr(self, _afd('b6f5DXgonPMpcJDQbppE+w=='), {}) or {}).items():
                if act is None or w is None:
                    continue
                text_w = int(fm.horizontalAdvance(str(act.text() or "")))
                w.setMinimumWidth(text_w + icon_w + 18)
        except Exception:
            pass

    def on_window_bind(self):

        try:
            from mainapp.zujian.window_settings_dialog import WindowSettingsDialog
            dlg = WindowSettingsDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            try:
                QMessageBox.warning(self, self._ui_text(_afd('XaDxPWAjjQ==')), self._ui_text(_afd('X6PzDEsolO8STYPFc5k=')))
            except Exception:
                pass
        try:
            self._refresh_window_binding_status()
        except Exception:
            pass

    def on_pack_to_exe(self):
        if getattr(self, "fusion", None):
            return self.fusion.open("package")
        try:
            from mainapp.zujian.package_dialog import PackageExeDialog
            dlg = PackageExeDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                QMessageBox.warning(self, self._ui_text(_afd('XaDxPWAjjQ==')), self._ui_text(_afd('X6PzDEs5mPUCe4vDaapM6ZEv')))
            except Exception:
                pass

    def on_yolo_train(self):

        try:
            from mainapp.zujian.yolo_workbench import YoloWorkbenchDialog
            dlg = getattr(self, '_af_yolo_workbench', None)
            if dlg is None:
                dlg = YoloWorkbenchDialog(self)
                self._af_yolo_workbench = dlg

                def release(*_):
                    if getattr(self, '_af_yolo_workbench', None) is dlg:
                        self._af_yolo_workbench = None
                        self._refresh_run_buttons()

                dlg.finished.connect(release)
                dlg.destroyed.connect(release)
                self.register_follow_window(dlg)
                self._refresh_run_buttons()
            dlg.showNormal()
            dlg.raise_()
            dlg.activateWindow()
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                QMessageBox.warning(self, self._ui_text(_afd('XaDxPWAjjQ==')), self._ui_text(_afd('X6PzDEs5mPUCe4vDaapM6ZEv')))
            except Exception:
                pass
