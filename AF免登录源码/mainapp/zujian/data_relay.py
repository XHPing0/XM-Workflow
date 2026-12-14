import base64 as _afb
_afk = b'\\EZA\x1cf\x1e\x9a\x18\xff\xbbk#Fr?\xe0\xbb6\x07\x9f\xadX\xaa'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from PySide6.QtCore import Qt, QPoint, QTimer, QEvent
from PySide6.QtGui import QColor, QIntValidator, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QStyle,
    QStyleOptionComboBox,
    QVBoxLayout,
    QWidget,
)
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev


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
                painter.drawPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass


class DataRelaySettingsDialog(QDialog):
    INPUT_TYPES = [_afd('tMnZpIfS'), _afd('udjKp7zh'), _afd('utPdp4DK')]
    PROCESS_TYPES = [_afd('udjKp7zh+xuXGBzQ'), _afd('tMnZpIfS9x2VGhr6'), _afd('utPdp4DK+xOVGAfr'), _afd('utPdp4DK+wqWGAfr')]
    RANGE_RESHAPE_OPS = [_afd('tMnZpIfS+iKSGBzQ'), _afd('tMnZpIfS+iKTGBzQ'), _afd('tMnZpIfS+y2+GBzQ'), _afd('tMnZpIfS+xWrGBzQ'), _afd('uevnpKbA+x2XGgv6'), _afd('uevnpKbA+ziGGjHL'), _afd('te7CpKbA+x2XGgv6'), _afd('te7CpKbA+ziGGjHL')]

    def __init__(self, parent=None, node_item=None):
        super().__init__(parent)
        self._node_item = None
        self._loading = False
        self._theme_apply_running = False
        self._theme_apply_pending = False
        self._last_theme_key = None

        self._base_title = L(_afd('OCkFNXUScv8='))
        self.setWindowTitle(self._base_title)
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        top_group = QGroupBox(L(_afd('OCkFJm4Ja+o=')))
        top_layout = QVBoxLayout()
        top_layout.setContentsMargins(8, 8, 8, 8)
        top_layout.setSpacing(8)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        self.input_type_combo = _ArrowComboBox()
        try:
            self.input_type_combo.addItems([lv(x) for x in self.INPUT_TYPES])
        except Exception:
            pass
        self.process_type_combo = _ArrowComboBox()
        try:
            self.process_type_combo.addItems([lv(x) for x in self.PROCESS_TYPES])
        except Exception:
            pass

        form.addRow(L(_afd('OCkFKHIWa+5Hi8IbRg==')), self.input_type_combo)
        form.addRow(L(_afd('OCkFMW4Jff9rjOQfWjYX')), self.process_type_combo)
        top_layout.addLayout(form)

        self.coord_area = self._build_coord_area()
        self.range_area = self._build_range_area()
        self.prefix_area = self._build_prefix_area()
        self.suffix_area = self._build_suffix_area()

        top_layout.addWidget(self.coord_area)
        top_layout.addWidget(self.range_area)
        top_layout.addWidget(self.prefix_area)
        top_layout.addWidget(self.suffix_area)

        top_group.setLayout(top_layout)
        root.addWidget(top_group)
        self.setLayout(root)

        self.input_type_combo.currentTextChanged.connect(self._on_input_type_changed)
        self.process_type_combo.currentTextChanged.connect(self._on_process_type_changed)

        try:
            app = QApplication.instance()
            if app is not None:
                app.installEventFilter(self)
        except Exception:
            pass

        try:
            self._apply_theme_now()
        except Exception:
            pass

        if node_item is not None:
            self.set_node_item(node_item)

        self._refresh_mode_ui()

    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        return super().showEvent(event)

    def closeEvent(self, event):
        try:
            app = QApplication.instance()
            if app is not None:
                app.removeEventFilter(self)
        except Exception:
            pass
        return super().closeEvent(event)

    def eventFilter(self, obj, event):
        try:
            et = event.type()
            if et in (QEvent.ApplicationPaletteChange, QEvent.PaletteChange, QEvent.StyleChange, QEvent.ThemeChange):
                self._request_theme_apply()
        except Exception:
            pass
        return super().eventFilter(obj, event)

    def set_node_item(self, node_item):
        self._node_item = node_item
        params = getattr(node_item, _afd('LCQoIHEV'), {}) or {}
        self._load_from_params(params)
        self._apply_title_with_card_id()

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, _afd('PyQoJUMPeg=='), "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

    def _build_coord_area(self):
        w = QWidget()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)

        self.coord_dx_le = QLineEdit()
        self.coord_dy_le = QLineEdit()
        v = QIntValidator(-10**9, 10**9, self)
        try:
            self.coord_dx_le.setValidator(v)
            self.coord_dy_le.setValidator(v)
        except Exception:
            pass
        try:
            self.coord_dx_le.setPlaceholderText(L(_afd('OCkFMXQ5cP9/ns8CVSM=')))
            self.coord_dy_le.setPlaceholderText(L(_afd('OCkFMXQ5cP9/ns8CVSM=')))
        except Exception:
            pass

        form.addRow(L(_afd('OCk9HnEJa+l9oNQNRTUXS7/D')), self.coord_dx_le)
        form.addRow(L(_afd('OCk9HnEJa+l9oNQNRTUXS7/C')), self.coord_dy_le)

        w.setLayout(form)

        self.coord_dx_le.textChanged.connect(self._save_to_node)
        self.coord_dy_le.textChanged.connect(self._save_to_node)

        return w

    def _build_range_area(self):
        w = QWidget()
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        lab = QLabel(L(_afd('OCkFM30Ief9HkMs=')))
        self.range_op_combo = _ArrowComboBox()
        try:
            self.range_op_combo.addItems([lv(x) for x in self.RANGE_RESHAPE_OPS])
        except Exception:
            pass

        row.addWidget(lab)
        row.addWidget(self.range_op_combo, 1)
        lay.addLayout(row)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)
        self.range_value_le = QLineEdit()
        try:
            self.range_value_le.setPlaceholderText(L(_afd('OCkFMXQ5cP9/ns8CVSM=')))
        except Exception:
            pass
        try:
            self.range_value_le.setValidator(QIntValidator(-10**9, 10**9, self))
        except Exception:
            pass
        form.addRow(L(_afd('OCkFN30Ka/8=')), self.range_value_le)
        lay.addLayout(form)

        w.setLayout(lay)

        self.range_op_combo.currentTextChanged.connect(self._save_to_node)
        self.range_value_le.textChanged.connect(self._save_to_node)

        return w

    def _build_prefix_area(self):
        w = QWidget()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)
        self.prefix_le = QLineEdit()
        try:
            self.prefix_le.setPlaceholderText(L(_afd('OCkFMXQ5buh9mdIT')))
        except Exception:
            pass
        form.addRow(L(_afd('OCkFMW4DePNg')), self.prefix_le)
        w.setLayout(form)
        self.prefix_le.textChanged.connect(self._save_to_node)
        return w

    def _build_suffix_area(self):
        w = QWidget()
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)
        self.suffix_le = QLineEdit()
        try:
            self.suffix_le.setPlaceholderText(L(_afd('OCkFMXQ5be9+mdIT')))
        except Exception:
            pass
        form.addRow(L(_afd('OCkFMmkAePNg')), self.suffix_le)
        w.setLayout(form)
        self.suffix_le.textChanged.connect(self._save_to_node)
        return w

    def _load_from_params(self, params: dict):
        self._loading = True
        try:
            input_t = str(params.get(_afd('uPn6pJnD+xWaGS7bxPfJ2n4w'), _afd('tMnZpIfS')) or _afd('tMnZpIfS'))
            idx = self.input_type_combo.findText(lv(input_t))
            if idx >= 0:
                self.input_type_combo.setCurrentIndex(idx)

            proc_t = str(params.get(_afd('utDqp5HI+z6cGCvtxdDL2lw0'), _afd('tMnZpIfS9x2VGhr6')) or _afd('tMnZpIfS9x2VGhr6'))
            idx = self.process_type_combo.findText(lv(proc_t))
            if idx >= 0:
                self.process_type_combo.setCurrentIndex(idx)

            try:
                self.coord_dx_le.setText(str(params.get(_afd('BK3n9fnnkX2/RA=='), "") or ""))
            except Exception:
                pass
            try:
                self.coord_dy_le.setText(str(params.get(_afd('Ba3n9fnnkX2/RA=='), "") or ""))
            except Exception:
                pass

            op = str(params.get(_afd('tMnZpIfS9x2VGhr6xdDL2lw0'), self.RANGE_RESHAPE_OPS[0]) or self.RANGE_RESHAPE_OPS[0])
            idx = self.range_op_combo.findText(lv(op))
            if idx >= 0:
                self.range_op_combo.setCurrentIndex(idx)
            try:
                self.range_value_le.setText(str(params.get(_afd('ueHepozg+xqk'), "") or ""))
            except Exception:
                pass

            try:
                self.prefix_le.setText(str(params.get(_afd('utPdp4DK+xOVGAfr'), "") or ""))
            except Exception:
                pass
            try:
                self.suffix_le.setText(str(params.get(_afd('utPdp4DK+wqWGAfr'), "") or ""))
            except Exception:
                pass
        finally:
            self._loading = False
        self._refresh_mode_ui()

    def _valid_process_for_input(self, input_type: str):
        if input_type == _afd('udjKp7zh'):
            return {_afd('udjKp7zh+xuXGBzQ')}
        if input_type == _afd('utPdp4DK'):
            return {_afd('utPdp4DK+xOVGAfr'), _afd('utPdp4DK+wqWGAfr')}
        return {_afd('tMnZpIfS9x2VGhr6')}

    def _refresh_mode_ui(self):
        try:
            input_type = lv_rev(str(self.input_type_combo.currentText() or ""), list(self.INPUT_TYPES))
        except Exception:
            input_type = ""
        try:
            proc = lv_rev(str(self.process_type_combo.currentText() or ""), list(self.PROCESS_TYPES))
        except Exception:
            proc = ""
        valid = self._valid_process_for_input(input_type)
        if proc not in valid:
            try:
                self.process_type_combo.setCurrentText(lv(sorted(valid)[0]))
            except Exception:
                pass
            try:
                proc = lv_rev(str(self.process_type_combo.currentText() or ""), list(self.PROCESS_TYPES))
            except Exception:
                proc = ""

        is_coord = proc == _afd('udjKp7zh+xuXGBzQ')
        is_range = proc == _afd('tMnZpIfS9x2VGhr6')
        is_prefix = proc == _afd('utPdp4DK+xOVGAfr')
        is_suffix = proc == _afd('utPdp4DK+wqWGAfr')
        try:
            self.coord_area.setVisible(bool(is_coord))
        except Exception:
            pass
        try:
            self.range_area.setVisible(bool(is_range))
        except Exception:
            pass
        try:
            self.prefix_area.setVisible(bool(is_prefix))
        except Exception:
            pass
        try:
            self.suffix_area.setVisible(bool(is_suffix))
        except Exception:
            pass

    def _on_input_type_changed(self, _=None):
        self._refresh_mode_ui()
        self._save_to_node()

    def _on_process_type_changed(self, _=None):
        self._refresh_mode_ui()
        self._save_to_node()

    def _save_to_node(self):
        if bool(getattr(self, _afd('Ayk1IHgPcP0='), False)):
            return
        ni = getattr(self, _afd('Ays1JXk5d+59kg=='), None)
        if ni is None:
            return
        params = getattr(ni, _afd('LCQoIHEV'), None)
        if params is None:
            try:
                ni.params = {}
            except Exception:
                return
            params = ni.params

        try:
            params[_afd('uPn6pJnD+xWaGS7bxPfJ2n4w')] = lv_rev(str(self.input_type_combo.currentText() or ""), list(self.INPUT_TYPES)) or _afd('tMnZpIfS')
        except Exception:
            pass
        try:
            params[_afd('utDqp5HI+z6cGCvtxdDL2lw0')] = lv_rev(str(self.process_type_combo.currentText() or ""), list(self.PROCESS_TYPES)) or _afd('tMnZpIfS9x2VGhr6')
        except Exception:
            pass

        try:
            params[_afd('BK3n9fnnkX2/RA==')] = str(self.coord_dx_le.text() or "")
        except Exception:
            pass
        try:
            params[_afd('Ba3n9fnnkX2/RA==')] = str(self.coord_dy_le.text() or "")
        except Exception:
            pass

        try:
            params[_afd('tMnZpIfS9x2VGhr6xdDL2lw0')] = lv_rev(str(self.range_op_combo.currentText() or ""), list(self.RANGE_RESHAPE_OPS)) or self.RANGE_RESHAPE_OPS[0]
        except Exception:
            pass
        try:
            params[_afd('ueHepozg+xqk')] = str(self.range_value_le.text() or "")
        except Exception:
            pass

        try:
            params[_afd('utPdp4DK+xOVGAfr')] = str(self.prefix_le.text() or "")
        except Exception:
            pass
        try:
            params[_afd('utPdp4DK+wqWGAfr')] = str(self.suffix_le.text() or "")
        except Exception:
            pass

        try:
            ni.update()
        except Exception:
            pass

    def _request_theme_apply(self):
        try:
            self._apply_theme_now()
            return
        except Exception:
            pass
        if getattr(self, _afd('AzEyJHEDQftoj9cSfDYXUYTSWGA='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('AzEyJHEDQftoj9cSfDQHUY7SWGA='), False):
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
            if (_afd('PiQ5KnsUce92m4FLAHQTDYGJVw==') in ss) or (_afd('f3c7c31Ufw==') in ss):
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
            popup_bg = _afd('f3c7c31Ufw==')
            popup_border = _afd('f3M7d31Qfw==')
            popup_text = _afd('fyE+JXgCeg==')
            popup_hover_bg = _afd('f3A7dXhVeg==')
            popup_hover_text = _afd('fyE+JXgCeg==')
            combo_bg = _afd('f3Q8cHpXeA==')
            combo_border = _afd('LiI4IDRUK68034leFmpSDdWOGiennXE=')
            combo_border_hover = _afd('LiI4IDRUK68034leFmpSDdWOGieun2iD')
            combo_border_focus = _afd('LiI4IDRUK68034leFmpSDdWOGieumWiD')
            combo_drop_hover = _afd('LiI4IDRUK68034leFmpSDdWOGieulXE=')
            combo_arrow = QColor(221, 221, 221)
            group_ss = (
                _afd('DQIoLmkWXPVg38BLQSkAW4XJDCeu3SCKLyo2KHhGPaJ+x91TRX1SXY/JUmLtgCrLOCwvMiZGKupgxJsGQjQVVo6WQmjvl3ibbDUiejwbT91qkM4bYSkKBdrPX3PzyHjRfDYvI38JcO5qkNdGTDQbWInVDCfyzCrNNSthYW8TfPl3kc8ZTCpfT4/IX3P2wjaQfDE1MTwKe/xsxJsHRiAGBcCDRn+kjSjLOCEzL3tcPqo4ycsTGGYP')
            )
        else:
            popup_bg = _afd('fyM8J3oAeA==')
            popup_border = _afd('fyc8IikFew==')
            popup_text = _afd('f3dpcypUJw==')
            popup_hover_bg = _afd('fyA7Jy8AeA==')
            popup_hover_text = _afd('f3dpcypUJw==')
            combo_bg = _afd('fyM8J3oAeA==')
            combo_border = _afd('fyc8IikFew==')
            combo_border_hover = _afd('f3w7IC8ELA==')
            combo_border_focus = _afd('f3w7IC8ELA==')
            combo_drop_hover = _afd('LiI4IDRXK7Y4zYhHA3JAE8CDHw==')
            combo_arrow = QColor(0x89, 0x89, 0x8A)
            group_ss = (
                _afd('DQIoLmkWXPVg38BLQSkAW4XJDCeu3SCKLyo2KHhGPfh+nI4IRn1SXY/JUmLtgCrLOCwvMiZGKupgxJsGQjQVVo6WQmjvl3ibbDUiejwbT91qkM4bYSkKBdrPX3PzyHjRfDYvI38JcO5qkNdGTDQbWInVDCfyzCrNNSthYW8TfPl3kc8ZTCpfT4/IX3P2wjaQfDE1MTwKe/xsxJsHRiAGBcCDRn+kjSjLOCEzL3tcPqo4ycsTGGYP')
            )

        theme_key = (is_dark, popup_bg, popup_border, popup_text, popup_hover_bg, popup_hover_text)
        if getattr(self, _afd('Ayk7Mmg5avJ9kt40SCML'), None) == theme_key:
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
            "QLineEdit {"
            f" background: {combo_bg};"
            f" color: {popup_text};"
            f" border: 1px solid {combo_border};"
            " border-radius: 3px;"
            " padding: 2px 8px;"
            " min-height: 22px;"
            " }"
            f"QLineEdit:hover {{ border: 1px solid {combo_border_hover}; }}"
            f"QLineEdit:focus {{ border: 1px solid {combo_border_focus}; }}"
            "QLabel {"
            f" color: {popup_text};"
            " }"
            f"{group_ss}"
        )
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


def show_data_relay_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = DataRelaySettingsDialog(parent=view.window() or view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._data_relay_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    try:
        host = view.window()
        if host is not None and hasattr(host, _afd('LiA9KG8Se+hHmdQHTykFYJfSWGPw2g==')):
            host.register_follow_window(dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
