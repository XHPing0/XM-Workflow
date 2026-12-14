import base64 as _afb
_afk = b"\x80Ng\x98a\x1f\xb4k\xfbWo1_\\\xce\\\x8c\xe3'\xb2r\xc9L\x1a"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from mainapp.zujian.dialog_behavior import setup_dialog_behavior, mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev

from PySide6.QtCore import Qt, QPoint, QEvent, QTimer
from PySide6.QtGui import QColor, QIntValidator, QPainter, QPalette, QPolygon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
)


class _ArrowComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None

    def set_arrow_color(self, color: QColor | None):
        self._arrow_color = QColor(color) if color is not None else None
        try:
            self.update()
        except Exception:
            pass

    #: 主题样式表里已经有箭头图片时置 True —— 这时不再自绘, 否则叠成两个箭头
    use_stylesheet_arrow = False

    def paintEvent(self, event):
        super().paintEvent(event)
        if getattr(self, "use_stylesheet_arrow", False):
            return
        try:
            opt = QStyleOptionComboBox()
            try:
                self.initStyleOption(opt)
            except Exception:
                pass
            r = self.style().subControlRect(QStyle.CC_ComboBox, opt, QStyle.SC_ComboBoxArrow, self)
            if not r.isValid():
                return
            c = self._arrow_color
            if c is None:
                try:
                    c = self.palette().color(QPalette.ButtonText)
                except Exception:
                    return
            try:
                is_popup_open = bool(self.view().isVisible())
            except Exception:
                is_popup_open = False
            try:
                is_active = bool(self.hasFocus()) or bool(is_popup_open)
            except Exception:
                is_active = bool(is_popup_open)
            if is_active:
                try:
                    factor = 120 if is_popup_open else 115
                    if c.lightness() > 128:
                        c = c.darker(factor)
                    else:
                        c = c.lighter(factor)
                except Exception:
                    pass
            painter = QPainter(self)
            try:
                painter.setRenderHint(QPainter.Antialiasing, True)
                painter.setPen(Qt.NoPen)
                painter.setBrush(c)
                s = max(1, min(int(r.width()), int(r.height())))
                half = max(3, int(s * 0.22))
                height = max(2, int(s * 0.18))
                cx = int(r.center().x())
                cy = int(r.center().y())
                pts = QPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


class DelayIntervalSettingsDialog(QDialog):
    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._duration_opacity = None
        self._jitter_min_opacity = None
        self._jitter_max_opacity = None
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None

        self._base_title = L(_afd('5CIAxwV62AqCCBtYKzCr'))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        self.mode_combo = _ArrowComboBox()
        try:
            self.mode_combo.addItems([lv(x) for x in [_afd('ZdXdfc+FUdBNv9Cu'), _afd('adTofv2lUdBNv9Cu')]])
        except Exception:
            pass
        self.duration_le = QLineEdit()
        self.jitter_min_le = QLineEdit()
        self.jitter_max_le = QLineEdit()

        v = QIntValidator(0, 10**9, self)
        try:
            self.duration_le.setValidator(v)
            self.jitter_min_le.setValidator(v)
            self.jitter_max_le.setValidator(v)
        except Exception:
            pass

        try:
            self.duration_le.setPlaceholderText(L(_afd('5CIAxwV62AqCCAJCACym')))
            self.jitter_min_le.setPlaceholderText(L(_afd('5CIAxwV62AqCCAJCACym')))
            self.jitter_max_le.setPlaceholderText(L(_afd('5CIAxwV62AqCCAJCACym')))
        except Exception:
            pass

        form.addRow(QLabel(L(_afd('5CIAxwV62AqCCAtELT26NeON'))), self.duration_le)
        form.addRow(QLabel(L(_afd('5CIAxwV62AqCCAJeOzk='))), self.mode_combo)
        form.addRow(QLabel(L(_afd('5CIAxwV62AqCCAVYKyirLtOOTtw='))), self.jitter_min_le)
        form.addRow(QLabel(L(_afd('5CIAxwV62AqCCAVYKyirLtOORso='))), self.jitter_max_le)
        try:
            self._duration_opacity = QGraphicsOpacityEffect(self.duration_le)
            self._duration_opacity.setOpacity(1.0)
            self.duration_le.setGraphicsEffect(self._duration_opacity)
        except Exception:
            self._duration_opacity = None
        try:
            self._jitter_min_opacity = QGraphicsOpacityEffect(self.jitter_min_le)
            self._jitter_min_opacity.setOpacity(1.0)
            self.jitter_min_le.setGraphicsEffect(self._jitter_min_opacity)
        except Exception:
            self._jitter_min_opacity = None
        try:
            self._jitter_max_opacity = QGraphicsOpacityEffect(self.jitter_max_le)
            self._jitter_max_opacity.setOpacity(1.0)
            self.jitter_max_le.setGraphicsEffect(self._jitter_max_opacity)
        except Exception:
            self._jitter_max_opacity = None

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(10)
        btn_row.addStretch(1)
        self.apply_btn = QPushButton(L(_afd('4joJxwBvxAeC')))
        self.close_btn = QPushButton(L(_afd('4joJxwJz2xie')))
        btn_row.addWidget(self.apply_btn)
        btn_row.addWidget(self.close_btn)

        root.addLayout(form)
        root.addLayout(btn_row)
        self.setLayout(root)

        self.apply_btn.clicked.connect(self.apply_to_node)
        self.apply_btn.clicked.connect(lambda: mark_clean(self))
        self.apply_btn.clicked.connect(lambda: _trigger_global_save(self))
        self.close_btn.clicked.connect(self.close)
        self.mode_combo.currentTextChanged.connect(self._update_jitter_enabled)
        self.duration_le.textChanged.connect(lambda _: mark_dirty(self))
        self.jitter_min_le.textChanged.connect(lambda _: mark_dirty(self))
        self.jitter_max_le.textChanged.connect(lambda _: mark_dirty(self))

        if node_item is not None:
            self.set_node_item(node_item)
        else:
            self._update_jitter_enabled()
        self._request_theme_apply()
        setup_dialog_behavior(self, self.apply_to_node)

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        super().showEvent(event)

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('1CYC9QRc3AqVMAo='), None)
            if t in {QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, theme_ev}:
                self._request_theme_apply()
        except Exception:
            pass
        super().changeEvent(event)

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, _afd('3zoP/Qx66wqLJwNIACyrMuiKSdU='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('3zoP/Qx66wqLJwNIAC67MuKKSdU='), False):
            return
        self._theme_apply_running = True
        try:
            self._apply_theme_style()
        except Exception:
            pass
        self._theme_apply_running = False

    def _apply_theme_style(self):
        is_dark = False
        try:
            app = QApplication.instance()
            ss = (app.styleSheet() if app is not None else "") or ""
            if (_afd('4i8E8wZt2x6VM1URfG6vbu3RRg==') in ss) or (_afd('o3wGqgAt1Q==') in ss):
                is_dark = True
        except Exception:
            is_dark = False
        if not is_dark:
            try:
                c = self.palette().color(QPalette.Window)
                is_dark = c.lightness() < 128
            except Exception:
                is_dark = False

        if is_dark:
            popup_bg = _afd('o3wGqgAt1Q==')
            popup_border = _afd('o3gGrgAp1Q==')
            popup_text = _afd('oyoD/AV70A==')
            popup_hover_bg = _afd('o3sGrAUs0A==')
            popup_hover_text = _afd('oyoD/AV70A==')
            combo_bg = _afd('o38BqQcu0g==')
            combo_border = _afd('8ikF+UktgV7Xd10EanDubrnWC5JK+WU=')
            combo_border_hover = _afd('8ikF+UktgV7Xd10EanDubrnWC5JD+3wz')
            combo_border_focus = _afd('8ikF+UktgV7Xd10EanDubrnWC5JD/Xwz')
            combo_drop_hover = _afd('8ikF+UktgV7Xd10EanDubrnWC5JD8WU=')
            combo_arrow = QColor(221, 221, 221)
            sb_handle = _afd('8ikF+UktgV7Xd10EanDubrnWC5JE+WU=')
            sb_handle_hover = _afd('8ikF+UktgV7Xd10EanDubrnWC5JK/WU=')
        else:
            popup_bg = _afd('oygB/gd50g==')
            popup_border = _afd('oywB+1R80Q==')
            popup_text = _afd('o3xUqlctjQ==')
            popup_hover_bg = _afd('oysG/lJ50g==')
            popup_hover_text = _afd('o3xUqlctjQ==')
            combo_bg = _afd('oygB/gd50g==')
            combo_border = _afd('oywB+1R80Q==')
            combo_border_hover = _afd('o3cG+VJ9hg==')
            combo_border_focus = _afd('o3cG+VJ9hg==')
            combo_drop_hover = _afd('8ikF+UkugUfbZVwdf2j8cKzbDg==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            sb_handle = _afd('8ikF+UkugUfbZVwdf2j8cKzXF5s=')
            sb_handle_hover = _afd('8ikF+UkugUfbZVwdf2j8cKzVE5s=')

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('3yIG6xVAwAOeOgpuNDm3'), None) == theme_key:
            return
        self._last_theme_key = theme_key

        ss = (
            "QComboBox {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 26px 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QComboBox:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QComboBox:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QComboBox::drop-down {"
            " subcontrol-origin: padding;"
            " subcontrol-position: top right;"
            " width: 22px;"
            f" border-left: 1px solid {combo_border};"
            " background: transparent;"
            " }"
            f"QComboBox::drop-down:hover {{ background: {combo_drop_hover}; }}"
            "QComboBox::down-arrow { image: none; }"
            "QComboBox QAbstractItemView {"
            f" background: {popup_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {popup_border};"
            " outline: 0;"
            " }"
            "QComboBox QAbstractItemView::item { padding: 4px 10px; }"
            f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
            "QScrollBar:vertical { background: transparent; width: 6px; margin: 0px; }"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 6px; margin: 0px; }"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 3px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; background: transparent; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
        )
        old_updates = None
        try:
            old_updates = bool(self.updatesEnabled())
            self.setUpdatesEnabled(False)
        except Exception:
            old_updates = None
        # 拼上全软件统一的控件皮肤 (下拉框/微调框/滚动条/列表/文本域…):
        # 本弹窗自己那份只保留卡片特有的部分, 控件样式一律以皮肤为准。
        _skin_applied = False
        try:
            from login_window import control_skin_qss
            ss = ss + control_skin_qss(bool(is_dark))
            _skin_applied = True
        except Exception:
            pass
        try:
            self.setStyleSheet(ss)
        except Exception:
            pass
        if old_updates is not None:
            try:
                self.setUpdatesEnabled(bool(old_updates))
                self.update()
            except Exception:
                pass
        try:
            for cb in self.findChildren(_ArrowComboBox):
                try:
                    # 皮肤里已经带了箭头图片, 关掉自绘避免双箭头
                    cb.use_stylesheet_arrow = bool(_skin_applied)
                    cb.set_arrow_color(None if _skin_applied else combo_arrow)
                except Exception:
                    pass
        except Exception:
            pass

    def set_node_item(self, node_item):
        self._node_item = node_item
        self._apply_title_with_card_id()
        params = getattr(node_item, _afd('8C8V+Qxs'), {}) or {}
        d = params.get(_afd('ZtnRcfSg'), params.get(_afd('ZfXRcN6A'), 0))
        jmin = params.get(_afd('ZsTxfeu3Uvd7st++utxy'), params.get(_afd('ZsTxfeu3Uvd7st++'), 0))
        jmax = params.get(_afd('ZsTxfeu3Uvd7ssuWutxy'), params.get(_afd('ZsTxfeu3Uvd7ssuW'), 0))
        mode = params.get(_afd('ZfXRcN6AUsNastO+'), None)
        if not str(mode or "").strip():
            try:
                any_jitter = int(jmin or 0) != 0 or int(jmax or 0) != 0
            except Exception:
                any_jitter = False
            mode = _afd('adTofv2lUdBNv9Cu') if any_jitter else _afd('ZdXdfc+FUdBNv9Cu')
        try:
            self.duration_le.setText(str(int(d) if str(d).strip() != "" else 0))
        except Exception:
            self.duration_le.setText(_afd('sA=='))
        try:
            self.jitter_min_le.setText(str(int(jmin) if str(jmin).strip() != "" else 0))
        except Exception:
            self.jitter_min_le.setText(_afd('sA=='))
        try:
            self.jitter_max_le.setText(str(int(jmax) if str(jmax).strip() != "" else 0))
        except Exception:
            self.jitter_max_le.setText(_afd('sA=='))
        try:
            idx = self.mode_combo.findText(lv(str(mode)))
            if idx >= 0:
                self.mode_combo.setCurrentIndex(idx)
        except Exception:
            pass
        self._update_jitter_enabled()

    def _update_jitter_enabled(self, _=None):
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('ZdXdfc+FUdBNv9Cu'), _afd('adTofv2lUdBNv9Cu')])
        except Exception:
            mode = ""
        dur_enabled = mode == _afd('ZdXdfc+FUdBNv9Cu')
        jitter_enabled = mode == _afd('adTofv2lUdBNv9Cu')
        try:
            self.duration_le.setReadOnly(not bool(dur_enabled))
            self.duration_le.setEnabled(bool(dur_enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('3yoS6gBr3QSVCABBPj+nKPU='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(dur_enabled) else 0.45)
        except Exception:
            pass
        try:
            self.jitter_min_le.setReadOnly(not bool(jitter_enabled))
            self.jitter_min_le.setEnabled(bool(jitter_enabled))
        except Exception:
            pass
        try:
            self.jitter_max_le.setReadOnly(not bool(jitter_enabled))
            self.jitter_max_le.setEnabled(bool(jitter_enabled))
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('3yQO7BV6xjSWPgFuMCyvP+WXXg=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(jitter_enabled) else 0.45)
        except Exception:
            pass
        try:
            eff = getattr(self, _afd('3yQO7BV6xjSWNhduMCyvP+WXXg=='), None)
            if eff is not None:
                eff.setOpacity(1.0 if bool(jitter_enabled) else 0.45)
        except Exception:
            pass

    def _read_int(self, le):
        try:
            s = str(le.text() or "").strip()
        except Exception:
            s = ""
        if s == "":
            return 0
        try:
            return max(0, int(float(s)))
        except Exception:
            return 0

    def apply_to_node(self):
        n = self._node_item
        if n is None:
            return
        try:
            mode = lv_rev(str(self.mode_combo.currentText() or ""), [_afd('ZdXdfc+FUdBNv9Cu'), _afd('adTofv2lUdBNv9Cu')]) or _afd('ZdXdfc+FUdBNv9Cu')
        except Exception:
            mode = _afd('ZdXdfc+FUdBNv9Cu')
        dur = self._read_int(self.duration_le)
        jmin = self._read_int(self.jitter_min_le)
        jmax = self._read_int(self.jitter_max_le)
        if jmin > jmax:
            jmin, jmax = jmax, jmin
            try:
                self.jitter_min_le.setText(str(jmin))
                self.jitter_max_le.setText(str(jmax))
            except Exception:
                pass
        try:
            n.params[_afd('ZfXRcN6AUsNastO+')] = mode
            if mode == _afd('ZdXdfc+FUdBNv9Cu'):
                n.params[_afd('ZtnRcfSg')] = int(dur)
                n.params.pop(_afd('ZsTxfeu3Uvd7st++utxy'), None)
                n.params.pop(_afd('ZsTxfeu3Uvd7ssuWutxy'), None)
            else:
                n.params[_afd('ZsTxfeu3Uvd7st++utxy')] = int(jmin)
                n.params[_afd('ZsTxfeu3Uvd7ssuWutxy')] = int(jmax)
                n.params.pop(_afd('ZtnRcfSg'), None)
        except Exception:
            pass
        try:
            n.update()
        except Exception:
            pass

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('4y8V/D520A=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass


def show_delay_interval_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = DelayIntervalSettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._delay_interval_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('8isA8RJr0RmkMQBdMzO5A/uKSdYdvg==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
