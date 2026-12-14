import base64 as _afb
_afk = b"'LANOdmd\x06J\x16N<\xc1S\xde\xb0_\x9e\x1ci\xff\xb5{"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv







from PySide6.QtCore import Qt, QEvent, QRect, QTimer
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QRubberBand,
    QStyledItemDelegate,
    QStyle,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QTableWidgetSelectionRange,
    QVBoxLayout,
)

from mainapp.zujian.window_target_store import (
    load_window_bindings,
    remove_window_bindings,
)
from mainapp.zujian.lang_table import t as L

try:
    from mainapp.zujian.window_binding import select_window
except Exception:
    select_window = None


class NoFocusDelegate(QStyledItemDelegate):
    






    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        opt.state &= ~QStyle.State_HasFocus
        super().paint(painter, opt, index)


class WindowSettingsDialog(QDialog):
    

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(L(_afd('UC4eOiYQAQE=')))
        try:


            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass
        self.resize(560, 380)

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        tip = QLabel(L(_afd('UC4eOiYU')))
        tip.setWordWrap(True)
        root.addWidget(tip)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            L(_afd('UC4eLSAIMglzJmIn')),   # 多开
            L(_afd('UC4eLSAIMgpnJ3M=')),   # 窗口名
            L(_afd('UC4eLSAIMhRpOQ==')),   # 位置
            L(_afd('UC4eLSAIMhBvJ3M=')),   # 绑定时间
            L(_afd('UC4eLSAIMhR0JXU=')),   # 进程
            L(_afd('UC4eLSAIMgxxJHI=')),   # HWND
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        try:
            self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        except Exception:
            pass
        try:
            self.table.verticalHeader().setVisible(False)
        except Exception:
            pass
        try:
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)   # 多开
            header.setSectionResizeMode(1, QHeaderView.Stretch)            # 窗口名
            header.setSectionResizeMode(2, QHeaderView.ResizeToContents)   # 位置
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)   # 绑定时间
            header.setSectionResizeMode(4, QHeaderView.Stretch)            # 进程
            header.setSectionResizeMode(5, QHeaderView.ResizeToContents)   # HWND
        except Exception:
            pass




        try:
            self._request_theme_apply()
        except Exception:
            pass
        try:

            self.table.setItemDelegate(NoFocusDelegate(self.table))
        except Exception:
            pass
        root.addWidget(self.table, 1)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)
        self.add_btn = QPushButton(L(_afd('UC4eLysA')))
        self.remove_btn = QPushButton(L(_afd('UC4ePCoJAhJj')))
        self.close_btn = QPushButton(L(_afd('RTgvESwIAhdj')))
        self.multi_cb = QCheckBox(L(_afd('UC4eIzoIGQ0=')))
        try:
            self.multi_cb.setToolTip(L(_afd('UC4eIzoIGQ1ZPn8+')))
        except Exception:
            pass
        btn_row.addWidget(self.multi_cb)
        btn_row.addWidget(self.add_btn)
        btn_row.addWidget(self.remove_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

        self.setLayout(root)

        self._rb = None
        self._rb_origin = None
        try:
            self.table.viewport().installEventFilter(self)
        except Exception:
            pass
        try:
            self.table.setContextMenuPolicy(Qt.CustomContextMenu)
            self.table.customContextMenuRequested.connect(self._on_table_context_menu)
        except Exception:
            pass

        self._windows: list = []
        self._refresh()

        self.add_btn.clicked.connect(self._on_add)
        self.remove_btn.clicked.connect(self._on_remove)
        self.close_btn.clicked.connect(self.accept)



    def showEvent(self, event):
        try:
            self._request_theme_apply()
        except Exception:
            pass
        super().showEvent(event)

    def changeEvent(self, event):
        try:
            t = event.type()
            theme_ev = getattr(QEvent, _afd('cyQkIyonBQVoLXM='), None)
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
        if getattr(self, _afd('eDgpKyIBMgV2Ono3Y7E2sNQ28Hs='), False):
            return
        self._theme_apply_pending = True
        try:
            QTimer.singleShot(0, self._apply_theme_now)
        except Exception:
            self._apply_theme_now()

    def _apply_theme_now(self):
        self._theme_apply_pending = False
        if getattr(self, _afd('eDgpKyIBMgV2Ono3Y7MmsN428Hs='), False):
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
            if (_afd('RS0iJSgWAhFoLixuH/My7NFt/w==') in ss) or (_afd('BH4gfC5WDA==') in ss):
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
            table_bg = _afd('BH9yfXxXXg==')
            table_text = _afd('BCl0K3gBDw==')
            sel_bg = _afd('BH8jdn0CWw==')
            sel_text = _afd('BConKCkCCw==')
            header_bg = _afd('BH8gfS5XDA==')
            header_text = _afd('BCl0K3gBDw==')
            border = _afd('BHgje3pSXg==')
            sb_handle = _afd('VSsjL2dWWFEqaiR7Ce1z7IVqsjxfz5w=')
            sb_handle_hover = _afd('VSsjL2dWWFEqaiR7Ce1z7IVqsjxRy5w=')
        else:
            table_bg = _afd('BConKCkCCw==')
            table_text = _afd('BH5yfHlWVA==')
            sel_bg = _afd('BCgjKy4CCA==')
            sel_text = _afd('BH0nfHZXWg==')
            header_bg = _afd('BCpyKHsCWw==')
            header_text = _afd('BH5yfHlWVA==')
            border = _afd('BC4nLXoHCA==')
            sb_handle = _afd('VSsjL2dVWEgmeCViHPVh8pBrrjU=')
            sb_handle_hover = _afd('VSsjL2dVWEgmeCViHPVh8pBpqjU=')

        theme_key = (is_dark, table_bg, table_text, sel_bg, sel_text, header_bg, header_text)
        if getattr(self, _afd('eCAgPTs7GQxjJ3MRV6Qq'), None) == theme_key:
            return
        self._last_theme_key = theme_key

        ss = (
            "QTableWidget {"
            f" background: {table_bg};"
            f" color: {table_text};"
            f" gridline-color: {border};"
            f" selection-background-color: {sel_bg};"
            f" selection-color: {sel_text};"
            " }"
            f"QTableWidget::item:selected {{ background: {sel_bg}; color: {sel_text}; }}"
            f"QTableWidget::item:selected:active {{ background: {sel_bg}; color: {sel_text}; }}"
            f"QHeaderView::section {{ background: {header_bg}; color: {header_text};"
            f" border: none; border-right: 1px solid {border}; border-bottom: 1px solid {border};"
            " padding: 4px 6px; }"
            "QScrollBar:vertical { background: transparent; width: 8px; margin: 0px; }"
            f"QScrollBar::handle:vertical {{ background: {sb_handle}; min-height: 28px; border-radius: 4px; }}"
            f"QScrollBar::handle:vertical:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:vertical:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            "QScrollBar:horizontal { background: transparent; height: 8px; margin: 0px; }"
            f"QScrollBar::handle:horizontal {{ background: {sb_handle}; min-width: 28px; border-radius: 4px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {sb_handle_hover}; }}"
            f"QScrollBar::handle:horizontal:pressed {{ background: {sb_handle_hover}; }}"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; background: transparent; }"
            "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }"
        )
        try:
            self.table.setStyleSheet(ss)
        except Exception:
            pass



    def _refresh(self) -> None:
        self._windows = load_window_bindings()
        try:
            self.table.setRowCount(0)
            self.table.setRowCount(len(self._windows))
        except Exception:
            return
        for i, w in enumerate(self._windows):
            title = str(w.get(_afd('UyU1Iio='), "") or "")
            hwnd = str(w.get(_afd('TzsvKg=='), "") or "")
            proc = str(w.get(_afd('Vz4uLSoXHjt2K2Im'), "") or "")
            bound_at = str(w.get(_afd('RSM0ICs7DBA='), "") or "")
            pos = ""
            try:
                _r = w.get(_afd('VSkiOg=='), None)
                if isinstance(_r, (list, tuple)) and len(_r) == 4:
                    pos = "%d,%d" % (int(_r[0]), int(_r[1]))
            except Exception:
                pos = ""
            self.table.setItem(i, 0, QTableWidgetItem(
                "✓" if bool(w.get(_afd('wujbq/Pk'), False)) else ""))
            self.table.setItem(i, 1, QTableWidgetItem(title))
            self.table.setItem(i, 2, QTableWidgetItem(pos))
            self.table.setItem(i, 3, QTableWidgetItem(bound_at))
            self.table.setItem(i, 4, QTableWidgetItem(proc))
            self.table.setItem(i, 5, QTableWidgetItem(hwnd))
        try:
            self.table.resizeColumnsToContents()
        except Exception:
            pass
        try:
            self.table.setColumnWidth(0, 44)
        except Exception:
            pass

    def eventFilter(self, obj, ev):
        # 表格里拖拽框选多行 (与主界面 ScriptTree 同一套做法)
        try:
            if obj is self.table.viewport():
                et = ev.type()
                if et == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                    self._rb_origin = ev.pos()
                    return False
                if et == QEvent.MouseMove and (ev.buttons() & Qt.LeftButton):
                    if self._rb_origin is not None:
                        rect = QRect(self._rb_origin, ev.pos()).normalized()
                        if self._rb is None:
                            self._rb = QRubberBand(QRubberBand.Rectangle,
                                                   self.table.viewport())
                            self._rb.show()
                        self._rb.setGeometry(rect)
                        first = last = None
                        vw = int(self.table.viewport().width())
                        for row in range(self.table.rowCount()):
                            it = self.table.item(row, 0)
                            if it is None:
                                continue
                            r0 = self.table.visualItemRect(it)
                            row_rect = QRect(0, int(r0.top()), vw, int(r0.height()))
                            if rect.intersects(row_rect):
                                if first is None:
                                    first = int(row)
                                last = int(row)
                        self.table.clearSelection()
                        if first is not None:
                            self.table.setRangeSelected(
                                QTableWidgetSelectionRange(
                                    first, 0, last, max(0, self.table.columnCount() - 1)),
                                True)
                    return False
                if et == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                    if self._rb is not None:
                        self._rb.hide()
                        self._rb.deleteLater()
                        self._rb = None
                    self._rb_origin = None
                    return False
        except Exception:
            pass
        return super().eventFilter(obj, ev)

    def _on_table_context_menu(self, pos) -> None:
        # 右键: 点在哪一行就选中哪一行 (已在多选里则保留整片选区), 再弹「移除绑定」
        try:
            item = self.table.itemAt(pos)
        except Exception:
            item = None
        if item is not None:
            try:
                row = int(item.row())
                sel = {int(r.row()) for r in self.table.selectionModel().selectedRows()}
                if row not in sel:
                    self.table.clearSelection()
                    self.table.selectRow(row)
            except Exception:
                pass
        try:
            menu = QMenu(self)
            act_remove = menu.addAction(L(_afd('UC4ePCoJAhJj')))
            chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        except Exception:
            return
        if chosen is act_remove:
            self._on_remove()

    def _selected_windows(self) -> list:
        out = []
        try:
            rows = sorted({r.row() for r in self.table.selectionModel().selectedRows()})
        except Exception:
            rows = []
        for row in rows:
            try:
                if 0 <= row < len(self._windows):
                    out.append(dict(self._windows[row]))
            except Exception:
                continue
        return out



    def _on_add(self) -> None:
        






        if select_window is None:
            QMessageBox.warning(self, L(_afd('Sj8mETsNHQ==')), L(_afd('UC4ePSoICAdyJWQRSa8yqNE28n0Lk9A=')))
            return
        info = None
        try:
            info = select_window(parent=None)
        except Exception:
            info = None

        try:
            self.raise_()
            self.activateWindow()
            from PySide6.QtWidgets import QApplication
            QApplication.setActiveWindow(self)
        except Exception:
            pass
        if not isinstance(info, dict):
            return
        try:
            info[_afd('wujbq/Pk')] = bool(self.multi_cb.isChecked())
        except Exception:
            pass
        try:
            from mainapp.zujian.window_target_store import add_window_binding
            items = add_window_binding(info)
        except Exception:
            QMessageBox.warning(self, L(_afd('Sj8mETsNHQ==')), L(_afd('UC4ePS4SCDtgK38i')))
            return
        self._windows = list(items)
        self._refresh()
        try:
            title = str(info.get(_afd('UyU1Iio='), "") or "").strip()
        except Exception:
            title = ""
        tip_text = L(_afd('UC4eLCARAwBZJX0RWqwn')).format(title=title) if title else L(_afd('UC4eLCARAwBZJX0='))
        try:

            QMessageBox.information(None, L(_afd('Sj8mETsNHQ==')), tip_text)
        except Exception:
            pass
        self._notify_changed()



    def _on_remove(self) -> None:
        selected = self._selected_windows()
        if not selected:
            QMessageBox.information(self, L(_afd('Sj8mETsNHQ==')), L(_afd('UC4ePSoICAdyFXAnTrIn')))
            return
        try:
            items = remove_window_bindings(selected)
        except Exception:
            QMessageBox.warning(self, L(_afd('Sj8mETsNHQ==')), L(_afd('UC4ePCoJAhJjFXAvVa0=')))
            return
        self._windows = list(items)
        self._refresh()
        self._notify_changed()

    def _notify_changed(self) -> None:
        
        try:
            parent = self.parent()
            if parent is not None and hasattr(parent, _afd('eD4kKD0BHgxZPX8gWK4kgdI28HgAkdIkVDggOjoX')):
                parent._refresh_window_binding_status()
        except Exception:
            pass
