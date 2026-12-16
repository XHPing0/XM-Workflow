"""工作流树、侧栏控制与经典属性检查器。"""
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QAction, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QRubberBand,
    QScrollArea, QSizePolicy, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)
from mainapp.zujian.lang_table import t as L
from .node_item import NodeItem
from .theme import CenteredIconTextButton, _afd, _x368a, _x430b, current_theme


class WorkflowLibraryWidget(QWidget):
    __module__ = "mainapp.ui"

    def __init__(self, scene, main):
        super().__init__()
        self.scene = scene
        self.main = main
        self.tree = ScriptTree()
        self.tree.setHeaderHidden(True)
        self.tree.setFocusPolicy(Qt.NoFocus)
        self.tree.setExpandsOnDoubleClick(False)
        self.workflow_count = 1
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self.tree)
        self.setLayout(layout)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.itemSelectionChanged.connect(self.on_selection_changed)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.on_tree_context)

    def _top_level_workflow_names(self):
        names = set()
        try:
            n = int(self.tree.topLevelItemCount())
        except Exception:
            n = 0
        for i in range(n):
            try:
                it = self.tree.topLevelItem(i)
            except Exception:
                it = None
            if it is None:
                continue
            try:
                t = str(it.text(0) or "").strip()
            except Exception:
                t = ""
            if t:
                names.add(t)
        return names

    def _pick_new_workflow_name(self, base: str = None):
        base = str(base or "").strip() or L(_afd('R7/JDHE9ovIVYIzUbg=='))
        names = self._top_level_workflow_names()
        try:
            if self.main is not None and hasattr(self.main, _afd('b7f/EX8VjuIEe5XQRZtL5Z0w')):
                names |= set(self.main._disk_script_names() or set())
        except Exception:
            pass
        k = 1
        while True:
            cand = f"{base}{k}"
            if cand not in names:
                return cand
            k += 1

    def add_new_workflow(self):
        name = self._pick_new_workflow_name(L(_afd('R7/JDHE9ovIVYIzUbg==')))
        self.main.edit_script(name)
        if self.main.active_script != name:
            return

        root = QTreeWidgetItem([name])
        root.setFlags(root.flags() & ~Qt.ItemIsEditable)
        root.setExpanded(True)
        self.tree.addTopLevelItem(root)
        try:
            self.tree.setCurrentItem(root)
        except Exception:
            pass
        return name

    def add_workflow_with_name(self, name):
        name = str(name or "").strip()
        if not name:
            return

        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it is not None and str(it.text(0) or "").strip() == name:
                return
        root = QTreeWidgetItem([name])
        root.setFlags(root.flags() & ~Qt.ItemIsEditable)
        root.setExpanded(True)
        self.tree.addTopLevelItem(root)

    def on_item_double_clicked(self, item, column):
        if item.parent() is None:
            self.main.edit_script(item.text(column))
            return

    def on_item_clicked(self, item, column):
        if item and item.parent() is None:
            self.main.edit_script(item.text(column))

    def on_selection_changed(self):
        sel = self.tree.selectedItems()
        if not sel:

            if not self.main._maybe_save_current():

                name = str(self.main.active_script or "").strip()
                if name:
                    for i in range(self.tree.topLevelItemCount()):
                        it = self.tree.topLevelItem(i)
                        if it is not None and str(it.text(0) or "").strip() == name:
                            self.tree.blockSignals(True)
                            self.tree.setCurrentItem(it)
                            self.tree.blockSignals(False)
                            break
                return
            self.main.clear_active_script()

    def on_tree_context(self, pos):
        item = self.tree.itemAt(pos)
        if not item:
            return
        root = item
        while root.parent():
            root = root.parent()
        menu = QMenu(self)
        try:
            menu.setWindowFlags(menu.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        act_rename = QAction(L(_afd('RbrJEHEknOwT')), self)
        act_del = QAction(L(_afd('RbrJBnEmmPUTTZbHaJxa/A==')), self)
        act_up = QAction(L(_afd('RbrJD3s8mN4DYg==')), self)
        act_down = QAction(L(_afd('RbrJD3s8mN4SfZLK')), self)
        act_pack = QAction(L(_afd('Uqf4PWQrnuopd53B')), self)
        menu.addAction(act_rename)
        menu.addAction(act_del)
        menu.addAction(act_up)
        menu.addAction(act_down)
        menu.addSeparator()
        menu.addAction(act_pack)
        act_rename.triggered.connect(lambda: self.rename_script(root))
        act_del.triggered.connect(lambda: self.delete_selected_or_one(root))
        act_up.triggered.connect(lambda: self.move_top_level(root, -1))
        act_down.triggered.connect(lambda: self.move_top_level(root, 1))
        act_pack.triggered.connect(lambda: self._pack_script_to_exe(root.text(0)))
        menu.exec(self.tree.mapToGlobal(pos))

    def _pack_script_to_exe(self, name):

        try:
            from mainapp.zujian.package_dialog import PackageExeDialog
            dlg = PackageExeDialog(self)
            try:
                idx = dlg.cmb_script.findText(str(name or "").strip())
                if idx >= 0:
                    dlg.cmb_script.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                host = getattr(self, _afd('XbL/DA=='), None) or self
                if host is not self and hasattr(host, _afd('QrbxC2c+mPMpdIrIdppd148qn9ksbQ==')):
                    host.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            import traceback
            traceback.print_exc()

    def move_top_level(self, root, delta):
        idx = self.tree.indexOfTopLevelItem(root)
        new_idx = idx + delta
        if new_idx < 0 or new_idx >= self.tree.topLevelItemCount():
            return
        self.tree.takeTopLevelItem(idx)
        self.tree.insertTopLevelItem(new_idx, root)
        root.setExpanded(True)

    def rename_script(self, root):
        old = root.text(0)
        from mainapp.zujian.dialog_behavior import ask_rename
        text, ok = ask_rename(self, L(_afd('U77JEHEknOwTTZbHaJxa/A==')), L(_afd('U77JEXc4lPECTYvFd5A=')), text=old)
        if ok and text.strip():
            root.setText(0, text.strip())
            self.main.rename_script(old, text.strip())

    def delete_selected_or_one(self, root):
        sels = [it for it in self.tree.selectedItems() if it.parent() is None]
        if len(sels) > 1:
            for it in sels:
                self.main.delete_script(it.text(0))
        else:
            self.main.delete_script(root.text(0))

class ScriptTree(QTreeWidget):
    __module__ = "mainapp.ui"

    def __init__(self):
        super().__init__()
        try:
            self.setSelectionMode(QAbstractItemView.ExtendedSelection)
            self.setSelectionBehavior(QAbstractItemView.SelectRows)
        except Exception:
            pass
        self._rb = None
        self._rb_origin = None
        self.viewport().installEventFilter(self)

    def mousePressEvent(self, event):
        it = self.itemAt(event.pos())
        if it is None:
            self.clearSelection()
        super().mousePressEvent(event)

    def eventFilter(self, obj, ev):
        if obj is self.viewport():
            if ev.type() == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                self._rb_origin = ev.pos()
                return False
            if ev.type() == QEvent.MouseMove and (ev.buttons() & Qt.LeftButton):
                if self._rb_origin is not None:
                    rect = QRect(self._rb_origin, ev.pos()).normalized()
                    if self._rb is None:
                        self._rb = QRubberBand(QRubberBand.Rectangle, self.viewport())
                        self._rb.show()
                    self._rb.setGeometry(rect)
                    for i in range(self.topLevelItemCount()):
                        it = self.topLevelItem(i)
                        r = self.visualItemRect(it)
                        it.setSelected(rect.intersects(r))
                return False
            if ev.type() == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                if self._rb is not None:
                    self._rb.hide()
                    self._rb.deleteLater()
                    self._rb = None
                self._rb_origin = None
                return False
        return super().eventFilter(obj, ev)

class MiddleControlsWidget(QWidget):
    __module__ = "mainapp.ui"

    def __init__(self):
        super().__init__()
        self.buttons = {}
        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        for text in [_afd('13kBh5vpGjrn90s+')]:
            btn = CenteredIconTextButton(text)
            self.buttons[text] = btn
            f = QFont()
            f.setPointSize(9)
            btn.setFont(f)
            btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
            try:
                btn.setMinimumWidth(0)
                btn.setStyleSheet(_afd('QLLyBn0kmrtWJpXcOsNa8MM='))
            except Exception:
                pass
            layout.addWidget(btn)
        layout.setStretch(0, 1)
        row = QHBoxLayout()
        run_btn = CenteredIconTextButton(_afd('2GwGirXG'))
        stop_btn = CenteredIconTextButton(_afd('1VIKhLno'))
        self.buttons[_afd('2GwGirXG')] = run_btn
        self.buttons[_afd('1VIKhLno')] = stop_btn
        f = QFont()
        f.setPointSize(9)
        for b in (run_btn, stop_btn):
            b.setFont(f)
            b.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
            try:
                b.setMinimumWidth(0)
                b.setStyleSheet(_afd('QLLyBn0kmrtWJpXcOsNa8MM='))
            except Exception:
                pass
        row.addWidget(run_btn)
        row.addWidget(stop_btn)
        layout.addLayout(row)
        layout.setStretch(1, 1)
        hotkey_btn = CenteredIconTextButton(_afd('1loFh5jPGTnMV73h'))
        self.buttons[_afd('1loFh5jPGTnMV73h')] = hotkey_btn
        hf = QFont()
        hf.setPointSize(9)
        hotkey_btn.setFont(hf)
        hotkey_btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
        try:
            hotkey_btn.setMinimumWidth(0)
            hotkey_btn.setStyleSheet(_afd('QLLyBn0kmrtWJpXcOsNa8MM='))
        except Exception:
            pass
        layout.addWidget(hotkey_btn)
        layout.setStretch(2, 1)
        yolo_btn = CenteredIconTextButton(_afd('aZzaLfzkUGbNkQ=='))
        self.buttons[_afd('aZzaLfzkUGbNkQ==')] = yolo_btn
        yf = QFont()
        yf.setPointSize(9)
        yolo_btn.setFont(yf)
        yolo_btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
        try:
            yolo_btn.setMinimumWidth(0)
            yolo_btn.setStyleSheet(_afd('QLLyBn0kmrtWJpXcOsNa8MM='))
        except Exception:
            pass
        layout.addWidget(yolo_btn)
        layout.setStretch(3, 1)
        self.setLayout(layout)
        self.apply_icons()

    def apply_icons(self):
        t = current_theme()
        theme_name = getattr(t, _afd('XrL7Bw=='), _afd('XLrxCmA='))
        transparent_bg = QColor(0, 0, 0, 0)
        mapping = {
            _afd('13kBh5vpGjrn90s+'): _afd('U7z4FmYlkd4Be4vAdYJ16pEtlQ=='),
            _afd('2GwGirXG'): _afd('U7z4FmYlkd4EZ4s='),
            _afd('1VIKhLno'): _afd('U7z4FmYlkd4FZorU'),
            _afd('1loFh5jPGTnMV73h'): _afd('U7z4FmYlkd4Gc4bPe5JP'),
            _afd('aZzaLfzkUGbNkQ=='): _afd('U7z4FmYlkd4PfYnL'),
        }
        for label, btn in self.buttons.items():
            key = mapping.get(label)
            if not key:
                continue
            bg, fg, accent = _x430b(key, theme_name)
            btn.setIcon(_x368a(key, fg, transparent_bg, accent, hover_bg_color=bg))
            btn.setIconSize(QSize(22, 22))
            try:
                btn.setStyleSheet(_afd('QLLyBn0kmrtWJpXcOsNa8MM='))
            except Exception:
                pass

class InspectorWidget(QWidget):
    __module__ = "mainapp.ui"

    def __init__(self, scene):
        super().__init__()
        self.scene = scene
        self.form = QFormLayout()
        container = QWidget()
        container.setObjectName(_afd('eb3lEnEpie4EUYrKbpRD5p0x'))
        container.setLayout(self.form)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(container)
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self.scroll)
        self.setLayout(layout)
        self.scene.selectionChanged.connect(self.refresh)
        self.current_node = None

    def refresh(self):
        while self.form.rowCount():
            self.form.removeRow(0)
        sel = self.scene.selectedItems()
        self.current_node = None
        for it in sel:
            if isinstance(it, NodeItem):
                self.current_node = it
                break
        if not self.current_node:
            return
        for k, v in self.current_node.params.items():
            le = QLineEdit(str(v))
            le.editingFinished.connect(lambda k=k, le=le: self.on_edit(k, le.text()))
            self.form.addRow(QLabel(k), le)

    def on_edit(self, key, val):
        if not self.current_node:
            return
        try:
            if val.isdigit():
                self.current_node.params[key] = int(val)
            else:
                self.current_node.params[key] = float(val)
        except:
            self.current_node.params[key] = val
        if hasattr(getattr(self, _afd('Q7DzDHE='), None), _afd('b7f/EGAzouIXfonGe5ZB')) and self.scene._dirty_callback:
            self.scene._dirty_callback()
        self.current_node.update()
