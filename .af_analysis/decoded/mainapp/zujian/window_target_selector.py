import base64 as _afb
_afk = b"\xd5\xb5\x0c\x89\x1fG\x00\x0e6\xe8+\xd1 \xfa:'\xc9_/\xc1n(}O"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv











from typing import Callable, Iterable, List, Mapping, Optional

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QStyle,
    QStyleOptionComboBox,
    QWidget,
)

from mainapp.zujian.window_target_store import (
    PARAM_ENABLED,
    PARAM_TARGET,
    load_window_bindings,
    resolve_card_target_hwnd,
)

from mainapp.zujian.lang_table import t as L


def _window_label(info: Mapping, dup_base: bool = False) -> str:
    try:
        title = str(info.get('title', "") or "").strip()
    except Exception:
        title = ""
    base = title
    if not base:
        try:
            hwnd = int(info.get('hwnd', 0) or 0)
        except Exception:
            hwnd = 0
        if hwnd > 0:
            base = L('dlg_wts_unnamed_window').format(hwnd=hwnd)
        else:
            base = L('dlg_wts_unknown_window')


    if dup_base:
        try:
            pid = int(info.get('pid', 0) or 0)
        except Exception:
            pid = 0
        rect = info.get('rect')
        pos = ""
        try:
            if isinstance(rect, (list, tuple)) and len(rect) == 4:
                pos = f" · ({int(rect[0])},{int(rect[1])})"
        except Exception:
            pos = ""
        if pid > 0:
            base = f"{base}  [PID {pid}{pos}]"
        elif pos:
            base = f"{base}  [{pos.strip(' ·')}]"
    try:
        if bool(info.get('多开', False)):
            base = f"{base}  [{L('wb_multi_tag')}]"
    except Exception:
        pass
    return base


def _dup_base_keys(items: List[Mapping]) -> set:
    
    seen = {}
    for info in items:
        try:
            key = (
                str(info.get('process_path', "") or "").strip().lower(),
                str(info.get('title', "") or "").strip().lower(),
                str(info.get('class_name', "") or "").strip().lower(),
            )
        except Exception:
            continue
        seen[key] = seen.get(key, 0) + 1
    return {k for k, n in seen.items() if n > 1}


class _ArrowComboBox(QComboBox):
    

    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None

    def set_arrow_color(self, color):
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


            from PySide6.QtCore import QPoint
            from PySide6.QtGui import QPainter, QPolygon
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
                if is_popup_open:
                    pts = QPolygon([
                        QPoint(cx - half, cy + max(1, height // 2)),
                        QPoint(cx + half, cy + max(1, height // 2)),
                        QPoint(cx, cy - height),
                    ])
                else:
                    pts = QPolygon([
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ])
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


class WindowTargetSelector(QWidget):
    

    def __init__(self, parent=None):
        super().__init__(parent)
        self._position_keys: List[str] = []
        self._has_data_callback: Optional[Callable[[], bool]] = None
        self._clear_callback: Optional[Callable[[], None]] = None
        self._dirty_callback: Optional[Callable[[], None]] = None
        self._node_item = None
        self._loading = False
        self._skip_change_prompt = False

        self.checkbox = QCheckBox(L('dlg_wts_bind_checkbox'))
        self.checkbox.toggled.connect(self._on_toggled)
        self.label = QLabel(L('dlg_wts_target_label'))
        self.combo = _ArrowComboBox()
        self.combo.setEnabled(False)

        self.combo.setMinimumWidth(240)

        self._combo_opacity = None
        try:
            self._combo_opacity = QGraphicsOpacityEffect(self.combo)
            self._combo_opacity.setOpacity(1.0)
            self.combo.setGraphicsEffect(self._combo_opacity)
        except Exception:
            self._combo_opacity = None
        self._label_opacity = None
        try:
            self._label_opacity = QGraphicsOpacityEffect(self.label)
            self._label_opacity.setOpacity(1.0)
            self.label.setGraphicsEffect(self._label_opacity)
        except Exception:
            self._label_opacity = None


        try:
            from PySide6.QtWidgets import QSizePolicy
            self.combo.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        except Exception:
            pass
        try:
            self.combo.currentIndexChanged.connect(self._on_combo_changed)
        except Exception:
            pass

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.checkbox, 0, Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(self.label, 0, Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(self.combo, 1, Qt.AlignLeft | Qt.AlignVCenter)
        layout.addStretch(1)
        self.setLayout(layout)

        self._update_enabled_state()



    def setup(self, position_keys: Iterable[str] = (),
              has_data_callback: Optional[Callable[[], bool]] = None,
              clear_callback: Optional[Callable[[], None]] = None,
              dirty_callback: Optional[Callable[[], None]] = None,
              align_ref: Optional[Callable[[], Optional[QWidget]]] = None) -> None:
        








        self._position_keys = [str(k) for k in position_keys]
        self._has_data_callback = has_data_callback
        self._clear_callback = clear_callback
        self._dirty_callback = dirty_callback
        self._align_ref = align_ref
        try:
            QTimer.singleShot(0, self._align_combo_right)
        except Exception:
            pass

    def load_from_params(self, params: Optional[Mapping]) -> None:
        
        self._loading = True
        try:
            enabled = False
            saved = None
            if isinstance(params, Mapping):
                try:
                    enabled = bool(params.get(PARAM_ENABLED, False))
                except Exception:
                    enabled = False
                try:
                    saved = params.get(PARAM_TARGET)
                except Exception:
                    saved = None
            self.checkbox.setChecked(bool(enabled))
            self._reload_windows()
            if enabled and isinstance(saved, Mapping):
                self._select_saved(dict(saved))
        finally:
            self._loading = False
        self._update_enabled_state()

    def save_to_params(self, params: dict) -> None:
        
        if not isinstance(params, dict):
            return
        if self.is_enabled():
            info = self.selected_info()
            if info is not None:
                params[PARAM_ENABLED] = True
                params[PARAM_TARGET] = dict(info)
                return
        params.pop(PARAM_ENABLED, None)
        params.pop(PARAM_TARGET, None)

    def refresh(self) -> None:
        
        self._reload_windows()
        self._update_enabled_state()



    def is_enabled(self) -> bool:
        try:
            return bool(self.checkbox.isChecked())
        except Exception:
            return False

    def selected_info(self) -> Optional[Mapping]:
        
        if not self.is_enabled():
            return None
        try:
            idx = self.combo.currentIndex()
        except Exception:
            return None
        if idx < 0:
            return None
        try:
            data = self.combo.itemData(idx)
        except Exception:
            return None
        return dict(data) if isinstance(data, Mapping) else None

    def bound_hwnd(self) -> int:
        
        info = self.selected_info()
        if info is None:
            return 0
        return int(resolve_card_target_hwnd({PARAM_ENABLED: True, PARAM_TARGET: info}) or 0)



    def _has_existing_params(self) -> bool:
        





        if self._has_data_callback is not None:
            try:
                return bool(self._has_data_callback())
            except Exception:
                return False
        ni = self._node_item
        params = None
        if ni is not None:
            try:
                params = getattr(ni, 'params', None)
            except Exception:
                params = None
        if not isinstance(params, Mapping):
            return False
        for key in self._position_keys:
            try:
                value = params.get(key)
            except Exception:
                value = None
            if value not in (None, "", [], {}):
                return True
        return False

    def _clear_position_params(self) -> None:
        

        if self._clear_callback is not None:
            try:
                self._clear_callback()
            except Exception:
                pass
        ni = self._node_item
        if ni is not None:
            try:
                params = getattr(ni, 'params', None)
            except Exception:
                params = None
            if isinstance(params, dict):
                for key in self._position_keys:
                    try:
                        params.pop(key, None)
                    except Exception:
                        pass
            try:
                ni.update()
            except Exception:
                pass
        if self._dirty_callback is not None:
            try:
                self._dirty_callback()
            except Exception:
                pass

        try:
            from mainapp.zujian.dialog_behavior import _trigger_global_save
            w = self.window()
            if w is not None:
                _trigger_global_save(w)
        except Exception:
            pass

    def _confirm_clear(self) -> bool:
        
        parent = self.window() if self.window() is not None else None
        try:
            ret = QMessageBox.question(
                parent, L('msg_tip'), L('dlg_wts_warn_clear'),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
            )
        except Exception:
            ret = QMessageBox.Yes
        return ret == QMessageBox.Yes

    def _on_toggled(self, checked: bool) -> None:
        if self._loading:
            return
        if checked and self._has_existing_params():
            if not self._confirm_clear():
                self._loading = True
                try:
                    self.checkbox.setChecked(False)
                finally:
                    self._loading = False
                self._update_enabled_state()
                return
            self._clear_position_params()
        if checked:
            self._reload_windows()
        self._update_enabled_state()

    def _on_combo_changed(self, _index: int) -> None:
        self._sync_combo_tooltip()
        
        if self._loading or self._skip_change_prompt:
            return
        if not self.is_enabled():
            return
        try:
            if self.combo.currentIndex() < 0:
                return
        except Exception:
            return
        if self._has_existing_params():
            if not self._confirm_clear():

                try:
                    prev = self.combo.itemData(self.combo.currentIndex() - 1)
                except Exception:
                    prev = None
                return
            self._clear_position_params()

    def _reload_windows(self) -> None:
        self._skip_change_prompt = True
        try:
            current_idx = self.combo.currentIndex()
        except Exception:
            current_idx = -1
        try:
            current_data = self.combo.itemData(current_idx) if current_idx >= 0 else None
        except Exception:
            current_data = None
        self.combo.blockSignals(True)
        try:
            self.combo.clear()
            items = load_window_bindings()
            dup_keys = _dup_base_keys(items)
            for info in items:
                try:
                    dup = False
                    key = (
                        str(info.get('process_path', "") or "").strip().lower(),
                        str(info.get('title', "") or "").strip().lower(),
                        str(info.get('class_name', "") or "").strip().lower(),
                    )
                    dup = key in dup_keys
                    self.combo.addItem(_window_label(info, dup_base=dup), dict(info))
                except Exception:
                    continue
            if self.combo.count() == 0:
                self.combo.addItem(L('dlg_wts_no_binding'), None)
        finally:
            self.combo.blockSignals(False)
        self._skip_change_prompt = False
        self._fit_combo_popup()

        if isinstance(current_data, Mapping):
            self._select_saved(dict(current_data))
        self._sync_combo_tooltip()


    def _fit_combo_popup(self) -> None:
        # 下拉弹层按最长条目撑开。默认弹层宽度跟着组合框走, 而组合框在卡片设置里
        # 只有两百来像素 —— "MuMu安卓设备  [PID 7928 · (17,45)]" 这种长文本会被
        # 截成 "MuMu安卓设备... [PID", 根本分不清要选哪一个。
        try:
            from PySide6.QtGui import QFontMetrics
            fm = QFontMetrics(self.combo.font())
            wmax = 0
            for i in range(self.combo.count()):
                wmax = max(wmax, int(fm.horizontalAdvance(self.combo.itemText(i))))
            if wmax > 0:
                self.combo.view().setMinimumWidth(min(760, wmax + 56))
        except Exception:
            pass


    def _sync_combo_tooltip(self) -> None:
        # 收起状态下文字仍可能被省略号截断 -> 悬停给出完整文本
        try:
            self.combo.setToolTip(str(self.combo.currentText() or ""))
        except Exception:
            pass

    def _select_saved(self, saved: Mapping) -> None:
        try:
            saved_key = (
                int(saved.get('hwnd', 0) or 0),
                str(saved.get('process_path', "") or "").lower(),
                str(saved.get('title', "") or "").lower(),
                str(saved.get('class_name', "") or "").lower(),
            )
        except Exception:
            saved_key = None
        found = -1
        for i in range(self.combo.count()):
            try:
                data = self.combo.itemData(i)
            except Exception:
                data = None
            if not isinstance(data, Mapping):
                continue
            try:
                key = (
                    int(data.get('hwnd', 0) or 0),
                    str(data.get('process_path', "") or "").lower(),
                    str(data.get('title', "") or "").lower(),
                    str(data.get('class_name', "") or "").lower(),
                )
            except Exception:
                key = None
            if key == saved_key:
                found = i
                break
        if found >= 0:
            try:
                self.combo.setCurrentIndex(found)
                return
            except Exception:
                pass

        self._skip_change_prompt = True
        try:
            self.combo.addItem(_window_label(saved), dict(saved))
            self.combo.setCurrentIndex(self.combo.count() - 1)
        except Exception:
            pass
        finally:
            self._skip_change_prompt = False

    def _update_enabled_state(self) -> None:
        checked = self.is_enabled()
        self.combo.setEnabled(checked)
        self.label.setEnabled(checked)

        for eff in (self._combo_opacity, self._label_opacity):
            if eff is not None:
                try:
                    eff.setOpacity(1.0 if checked else 0.45)
                except Exception:
                    pass
        if not checked:
            try:
                self.combo.setCurrentIndex(-1)
            except Exception:
                pass

    def _align_combo_right(self) -> None:
        
        ref = None
        if getattr(self, '_align_ref', None) is not None:
            try:
                ref = self._align_ref() if callable(self._align_ref) else self._align_ref
            except Exception:
                ref = None
        if ref is None:
            return
        try:
            if not ref.isVisible():
                return
            right = ref.mapToGlobal(QPoint(ref.width(), 0)).x()
            left = self.combo.mapToGlobal(QPoint(0, 0)).x()
            w = int(right - left)
            if w < 150:
                return
            self.combo.setFixedWidth(w)
        except Exception:
            pass

    def set_node_item(self, node_item) -> None:
        
        self._node_item = node_item





def _x6a67() -> bool:
    

    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        ss = (app.styleSheet() if app is not None else "") or ""
        if ('background: #2a2a2a' in ss) or ('#2a2a2a' in ss):
            return True
        # 装了主题样式表, 而且不是深色样式表 -> 就是亮色主题, 到此为止。
        # 旧实现不在这里收口, 而是继续去闻系统调色板: Windows 深色模式 +
        # 软件亮色主题时调色板是深色, 于是下拉框被刷成深色, 与软件主题不符。
        if ss.strip():
            return False
    except Exception:
        pass
    # 没有应用级主题样式表时, 先用软件自己的主题状态, 最后才看系统调色板。
    try:
        from mainapp.ui import THEME_DARK, current_theme
        return current_theme() is THEME_DARK
    except Exception:
        pass
    try:
        from PySide6.QtGui import QPalette
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is None:
            return False
        return app.palette().color(QPalette.Window).lightness() < 128
    except Exception:
        return False


def is_dark_theme() -> bool:
    """当前「软件主题」是否为深色。

    其它模块要判断主题时统一走这里 —— 既不要自己闻 app.styleSheet(), 也不要
    看 self.palette(): Windows 深色模式 + 软件亮色主题时系统调色板是深色,
    照着它刷出来的下拉框 / 进度条会和软件主题对不上。
    """
    return _x6a67()


def apply_dialog_popup_theme(dialog) -> None:
    




    if dialog is None:
        return
    dark = _x6a67()
    if dark:
        popup_bg, popup_border = '#2a2a2a', '#6a6a6a'
        popup_text = '#dddddd'
        popup_hover_bg, popup_hover_text = '#5a4d3d', '#dddddd'
        combo_bg = '#1f1f1f'
        combo_border = 'rgba(255, 255, 255, 80)'
        combo_border_hover = 'rgba(255, 255, 255, 120)'
        combo_border_focus = 'rgba(255, 255, 255, 140)'
        combo_drop_hover = 'rgba(255, 255, 255, 18)'
        arrow_color = QColor(221, 221, 221)
    else:
        popup_bg, popup_border = '#ffffff', '#bfc5ce'
        popup_text = '#232629'
        popup_hover_bg, popup_hover_text = '#eaf3ff', '#232629'
        combo_bg = '#ffffff'
        combo_border = '#bfc5ce'
        combo_border_hover = '#9aa3b2'
        combo_border_focus = '#9aa3b2'
        combo_drop_hover = 'rgba(15, 23, 42, 8)'
        arrow_color = QColor(0x89, 0x89, 0x8A)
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
        "QComboBox QAbstractItemView::item { padding: 4px 12px; }"
        f"QComboBox QAbstractItemView::item:hover {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
        f"QComboBox QAbstractItemView::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
        f"QMenu {{ background: {popup_bg}; color: {popup_text}; border: 1px solid {popup_border}; }}"
        "QMenu::item { padding: 5px 22px; }"
        f"QMenu::item:selected {{ background: {popup_hover_bg}; color: {popup_hover_text}; }}"
    )
    # 拼上全软件统一的控件皮肤 (下拉框/微调框/滚动条/列表/文本域…),
    # 这样卡片类弹窗里的控件和其它界面长得一模一样, 不会一半现代一半原生。
    _skin_applied = False
    try:
        from login_window import control_skin_qss
        ss = ss + control_skin_qss(bool(dark))
        _skin_applied = True
    except Exception:
        pass

    try:
        dialog.setStyleSheet(ss)
    except Exception:
        pass

    # 只写样式表还不够保险: 若下拉框在样式表生效之前就被 polish 过 (或被系统
    # 深色模式带进来的深色调色板污染), Qt 可能只应用了 background 而没应用 color,
    # 于是「Windows 深色 + 软件亮色」下变成白底白字 —— 选中的选项看不见。
    # 这里把调色板也按同一套主题色钉死, 保证文字在任何情况下都可见。
    try:
        _groups = (QPalette.Active, QPalette.Inactive, QPalette.Disabled)
        _fg = QColor(popup_text)
        _hl = QColor(popup_hover_bg)
        _hlt = QColor(popup_hover_text)
        _combo_bg = QColor(combo_bg)
        _popup_bg = QColor(popup_bg)

        def _pin(w, base=None) -> None:
            q = QPalette(w.palette())
            for g in _groups:
                if base is not None:
                    q.setColor(g, QPalette.Base, base)
                q.setColor(g, QPalette.Text, _fg)
                q.setColor(g, QPalette.ButtonText, _fg)
                q.setColor(g, QPalette.WindowText, _fg)
                q.setColor(g, QPalette.PlaceholderText, _fg)
                q.setColor(g, QPalette.Highlight, _hl)
                q.setColor(g, QPalette.HighlightedText, _hlt)
            w.setPalette(q)

        # 窗口本身只钉"文字色", 背景仍旧交给已有的主题样式表 / 应用调色板。
        try:
            _pin(dialog)
        except Exception:
            pass
        # 下拉框: 背景 + 文字一起钉死, 杜绝"白底白字"。
        for _cb in dialog.findChildren(QComboBox):
            try:
                _pin(_cb, base=_combo_bg)
            except Exception:
                pass
            try:
                _view = _cb.view()
            except Exception:
                _view = None
            if _view is not None:
                try:
                    _pin(_view, base=_popup_bg)
                except Exception:
                    pass
    except Exception:
        pass

    # 注意: 项目里有两个 _ArrowComboBox (本模块一个, image_recognition 一个),
    # 只按本模块的类 findChildren 会漏掉另一套下拉框 —— 这里统一按"有没有
    # _arrow_color"来认, 两套都能覆盖到。
    try:
        for cb in dialog.findChildren(QComboBox):
            if not hasattr(cb, "_arrow_color"):
                continue
            # 皮肤里已经带了箭头图片, 再自绘会叠成双箭头
            try:
                cb.use_stylesheet_arrow = bool(_skin_applied)
                cb.set_arrow_color(None if _skin_applied else arrow_color)
            except Exception:
                pass
    except Exception:
        pass
