"""组合卡片、成员和注释的编辑对话框。"""
import copy
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QInputDialog, QListWidget, QListWidgetItem,
    QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout,
)
from mainapp.zujian.dialog_behavior import _trigger_global_save
from mainapp.zujian.lang_table import t as L, spec_title as lspec, spec_from_title as lspec_rev
from .catalog import NODE_SPECS


class CompositeNodeSettingsDialog(QDialog):
    __module__ = "mainapp.ui"

    def __init__(self, parent=None, view=None, node_item=None):
        super().__init__(parent)
        self._view = view
        self._node_item = node_item

        self._base_title = L('ui_card_settings')
        self.setWindowTitle(self._base_title)
        self._apply_title_with_card_id()
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, 'card_id', "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        self.listw = QListWidget()
        try:
            self.listw.setSelectionMode(QAbstractItemView.SingleSelection)
        except Exception:
            pass
        root.addWidget(self.listw, 1)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)

        self.btn_add = QPushButton(L('cm_add'))
        self.btn_del = QPushButton(L('cm_delete'))
        self.btn_up = QPushButton(L('cm_up'))
        self.btn_down = QPushButton(L('cm_down'))
        self.btn_cfg = QPushButton(L('cm_config'))
        self.btn_apply = QPushButton(L('btn_apply'))
        self.btn_close = QPushButton(L('btn_close'))

        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(self.btn_del)
        btn_row.addWidget(self.btn_up)
        btn_row.addWidget(self.btn_down)
        btn_row.addWidget(self.btn_cfg)
        btn_row.addStretch(1)
        btn_row.addWidget(self.btn_apply)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        self.setLayout(root)

        self._titles = []
        self._settings = []
        self._displays = []
        self._dirty = False
        self._load_from_node()
        self._order = list(range(len(self._titles)))
        self._negate = [False] * len(self._titles)
        self.logic = None
        if self._node_kind() == "组合":
            from mainapp.zujian.combination import CombinationPanel
            params = getattr(self._node_item, "params", {})
            self.logic = CombinationPanel(params, lambda *_: setattr(self, "_dirty", True), self)
            root.insertWidget(0, self.logic)
            self._negate = (list(params.get("negate", [])) + self._negate)[:len(self._titles)]
            self.listw.itemChanged.connect(self._negated)
        self._refresh_list()

        self.btn_add.clicked.connect(self._on_add)
        self.btn_del.clicked.connect(self._on_del)
        self.btn_up.clicked.connect(lambda: self._on_move(-1))
        self.btn_down.clicked.connect(lambda: self._on_move(1))
        self.btn_cfg.clicked.connect(self._on_cfg)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close.clicked.connect(self._on_close_clicked)
        try:
            self.listw.itemDoubleClicked.connect(lambda *_: self._on_cfg())
        except Exception:
            pass

    def _node_kind(self):
        try:
            return str(getattr(getattr(self._node_item, 'spec', None), 'name', "") or "")
        except Exception:
            return ""

    def _allowed_members(self):
        kind = self._node_kind()
        if kind == '顺序':
            return ['键盘', '鼠标', '延迟', '系统']
        if kind == '组合':
            return ['颜色', '图片', 'OCR', '变化']
        return []

    def _ensure_member_settings(self, titles):
        settings = list(self._settings or [])
        try:
            target_len = len(list(titles or []))
        except Exception:
            target_len = 0
        if len(settings) > target_len:
            settings = list(settings[:target_len])
        while len(settings) < target_len:
            settings.append({})
        self._settings = settings
        return settings

    def _ensure_member_displays(self, titles):
        try:
            displays = list(self._displays or [])
        except Exception:
            displays = []
        if not isinstance(displays, list):
            displays = []
        try:
            target_len = len(list(titles or []))
        except Exception:
            target_len = 0
        if len(displays) > target_len:
            displays = list(displays[:target_len])
        while len(displays) < target_len:
            displays.append("")
        self._displays = displays
        return displays

    def _load_from_node(self):
        n = self._node_item
        if n is None:
            self._titles = []
            self._settings = []
            self._displays = []
            return
        params = getattr(n, 'params', {}) or {}
        titles = list(params.get('成员', []) or [])
        raw_settings = params.get('成员设置', [])
        if not isinstance(raw_settings, list):
            raw_settings = []
        settings = []
        for i in range(len(titles)):
            entry = {}
            try:
                if i < len(raw_settings) and isinstance(raw_settings[i], dict):
                    entry = copy.deepcopy(raw_settings[i])
            except Exception:
                entry = dict(raw_settings[i]) if (i < len(raw_settings) and isinstance(raw_settings[i], dict)) else {}
            settings.append(entry)
        self._titles = titles
        self._settings = settings
        self._ensure_member_settings(self._titles)

        try:
            raw_displays = list(params.get('成员显示', []) or [])
        except Exception:
            raw_displays = []
        if not isinstance(raw_displays, list):
            raw_displays = []
        displays = []
        for i in range(len(titles)):
            try:
                v = str(raw_displays[i] or "").strip() if i < len(raw_displays) else ""
            except Exception:
                v = ""
            displays.append(v)
        self._displays = displays
        self._ensure_member_displays(self._titles)

    def _selected_index(self):
        try:
            r = self.listw.currentRow()
            return int(r)
        except Exception:
            return -1

    def _negated(self, item):
        index = self.listw.row(item)
        if 0 <= index < len(self._negate):
            self._negate[index] = item.checkState() == Qt.Checked
            self._dirty = True

    def _refresh_list(self):
        try:
            self.listw.clear()
        except Exception:
            return
        for i, t in enumerate(list(self._titles or []), start=1):
            item = QListWidgetItem(f"#{i} {lspec(t)}")
            if self.logic is not None:
                item.setCheckState(Qt.Checked if self._negate[i-1] else Qt.Unchecked)
                item.setToolTip("勾选以反转该成员的有效识别结果")
            self.listw.addItem(item)
        try:
            if self.listw.count() > 0 and self._selected_index() < 0:
                self.listw.setCurrentRow(0)
        except Exception:
            pass

    def closeEvent(self, event):
        if self._dirty:
            try:
                from mainapp.zujian.dialog_behavior import show_unsaved_changes_prompt
                choice = show_unsaved_changes_prompt(self)
            except Exception:
                choice = 'cancel'
            if choice == 'apply':
                if self._on_apply() is False:
                    event.ignore()
                    return
                _trigger_global_save(self)
                event.accept()
            elif choice == 'discard':
                event.accept()
            else:
                event.ignore()
                return
        else:
            event.accept()
        super().closeEvent(event)

    def _on_close_clicked(self):
        if self._dirty:
            try:
                from mainapp.zujian.dialog_behavior import show_unsaved_changes_prompt
                choice = show_unsaved_changes_prompt(self)
            except Exception:
                choice = 'cancel'
            if choice == 'apply':
                if self._on_apply() is False:
                    return
                _trigger_global_save(self)
                self.close()
            elif choice == 'discard':
                self.close()
        else:
            self.close()

    def _on_add(self):
        allowed = self._allowed_members()
        if not allowed:
            return
        try:

            allowed_displays = [lspec(a) for a in allowed]
            val, ok = QInputDialog.getItem(self, L('cm_add_member'), L('cm_type'), allowed_displays, 0, False)
        except Exception:
            ok = False
            val = ""
        if not ok:
            return
        t = lspec_rev(str(val or "").strip())
        if t not in allowed:
            t = ""
        if not t:
            return
        self._titles.append(t)
        self._order.append(None)
        self._negate.append(False)
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        try:
            if t == '图片' and isinstance(self._settings, list) and self._settings:
                entry = self._settings[-1] if isinstance(self._settings[-1], dict) else {}
                if not isinstance(self._settings[-1], dict):
                    self._settings[-1] = entry
                used = set()
                for mp in list(self._settings or []):
                    if not isinstance(mp, dict):
                        continue
                    try:
                        v = int(mp.get('图片条件序号', 0) or 0)
                    except Exception:
                        v = 0
                    if v >= 1:
                        used.add(int(v))
                from mainapp.zujian.image_recognition import ensure_image_condition_storage
                ensure_image_condition_storage(self._node_item, member_params=entry, reserved_indices=used)
        except Exception:
            pass
        self._refresh_list()
        self._dirty = True
        try:
            self.listw.setCurrentRow(max(0, len(self._titles) - 1))
        except Exception:
            pass

    def _on_del(self):
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._titles):
            return
        old = self._order[idx]
        if old is not None:
            linked = self._linked_ports(old)
            if linked:
                QMessageBox.warning(self, "成员仍有连线", "请先处理这些端口的连线：" + "、".join(linked))
                return
        for items in (self._order, self._titles, self._settings, self._displays, self._negate):
            items.pop(idx)
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        self._refresh_list()
        self._dirty = True
        try:
            self.listw.setCurrentRow(min(idx, max(0, self.listw.count() - 1)))
        except Exception:
            pass

    def _on_move(self, delta: int):
        idx = self._selected_index()
        j = int(idx) + int(delta)
        if idx < 0 or j < 0:
            return
        if idx >= len(self._titles) or j >= len(self._titles):
            return
        try:
            self._titles[idx], self._titles[j] = self._titles[j], self._titles[idx]
        except Exception:
            return
        try:
            if idx < len(self._settings) and j < len(self._settings):
                self._settings[idx], self._settings[j] = self._settings[j], self._settings[idx]
        except Exception:
            pass
        try:
            self._ensure_member_displays(self._titles)
            if idx < len(self._displays) and j < len(self._displays):
                self._displays[idx], self._displays[j] = self._displays[j], self._displays[idx]
        except Exception:
            pass

        self._order[idx], self._order[j] = self._order[j], self._order[idx]
        self._negate[idx], self._negate[j] = self._negate[j], self._negate[idx]
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        self._refresh_list()
        self._dirty = True
        try:
            self.listw.setCurrentRow(j)
        except Exception:
            pass

    def _open_member_editor(self, name: str, proxy):
        vw = self._view
        if vw is None:
            return
        try:
            if name == '颜色':
                from mainapp.zujian.color_recognition import show_color_recognition_editor
                show_color_recognition_editor(vw, proxy)
                return
            if name == '图片':
                from mainapp.zujian.image_recognition import show_image_recognition_editor
                show_image_recognition_editor(vw, proxy)
                return
            if name == 'OCR':
                from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
                show_ocr_recognition_editor(vw, proxy)
                return
            if name == '变化':
                from mainapp.zujian.change_recognition import show_change_recognition_editor
                show_change_recognition_editor(vw, proxy)
                return
            if name == '键盘':
                from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
                show_keyboard_actions_editor(vw, proxy)
                return
            if name == '鼠标':
                from mainapp.zujian.mouse_actions import show_mouse_actions_editor
                show_mouse_actions_editor(vw, proxy)
                return
            if name == '延迟':
                from mainapp.zujian.delay_interval import show_delay_interval_editor
                show_delay_interval_editor(vw, proxy)
                return
        except Exception:
            pass
        try:
            QMessageBox.information(self, L('msg_tip'), L('cv_member_no_settings'))
        except Exception:
            pass

    def _on_cfg(self):
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._titles):
            return
        try:
            self._ensure_member_settings(self._titles)
        except Exception:
            pass
        vw = self._view
        if vw is None:
            return
        try:
            if self._dirty:
                QMessageBox.information(self, "配置成员", "请先应用成员列表的改动，再配置成员。")
                return
            open_member_settings_editor(self._node_item, idx, vw)
            self._load_from_node()
        except Exception:
            pass

    def _linked_ports(self, old):
        n = self._node_item
        return [name for side in ("inputs", "outputs") for name, port in getattr(n, side, ())
                if name.startswith(f"#{old+1} ") and port.edges]

    def _commit_order(self):
        n = self._node_item
        old = list(n.params.get("成员", []))
        removed = set(range(len(old))) - set(self._order)
        for i in removed:
            linked = self._linked_ports(i)
            if linked:
                QMessageBox.warning(self, "成员仍有连线", "请先处理这些端口的连线：" + "、".join(linked))
                return False
        # Existing edges are reattached by exact name in build_ports(). Keep
        # member identities and pending changes local until the user applies.
        n._member_port_map = {f"#{i+1} {port}": f"#{j+1} {port}"
                              for j, i in enumerate(self._order) if i is not None
                              for port in ("参数", "条件")}
        ids = list(n.params.get("成员ID", []))
        labels = list(n.params.get("成员显示", []))
        scene = n.scene()
        for i in removed:
            if i < len(ids) and ids[i] and scene is not None:
                scene.used_card_ids.discard(ids[i])
                if old[i] in ("图片", "变化"):
                    label = (labels[i] if i < len(labels) else "") or old[i]
                    scene.mark_member_pending_deletion(ids[i], label, workflow_name=n.workflow_name)
        for key in ("成员ID", "成员批注"):
            existing = n.params.get(key, [])
            if existing or (key == "成员ID" and scene is not None):
                def entry(i):
                    if i is not None and i < len(existing) and existing[i]:
                        return existing[i]
                    return scene.generate_card_id() if scene is not None and key == "成员ID" else ""
                n.params[key] = [entry(i) for i in self._order]
        self._order = list(range(len(self._titles)))
        return True

    def _on_apply(self):
        n = self._node_item
        if n is None:
            return
        try:
            options = self.logic.values(self._negate, n.params) if self.logic is not None else {}
        except ValueError as exc:
            QMessageBox.warning(self, "组合参数无效", str(exc))
            return False
        if not self._commit_order():
            return False
        n.params.update(options)
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        try:
            used = set()
            for mp in list(self._settings or []):
                if not isinstance(mp, dict):
                    continue
                try:
                    v = int(mp.get('图片条件序号', 0) or 0)
                except Exception:
                    v = 0
                if v >= 1:
                    used.add(int(v))
            for title, mp in zip(list(self._titles or []), list(self._settings or [])):
                if str(title or "") != '图片':
                    continue
                if not isinstance(mp, dict):
                    continue
                from mainapp.zujian.image_recognition import ensure_image_condition_storage
                ensure_image_condition_storage(n, member_params=mp, reserved_indices=used)
        except Exception:
            pass
        try:
            n.params['成员'] = list(self._titles or [])
            n.params['成员设置'] = list(self._settings or [])

            try:
                cleaned_displays = []
                for d in list(self._displays or []):
                    if d is None:
                        cleaned_displays.append("")
                    else:
                        s = str(d).strip()
                        cleaned_displays.append(s)
            except Exception:
                cleaned_displays = []
            while len(cleaned_displays) < len(self._titles):
                cleaned_displays.append("")
            if any(d for d in cleaned_displays):
                n.params['成员显示'] = list(cleaned_displays[: len(self._titles)])
            else:
                try:
                    if '成员显示' in n.params:
                        del n.params['成员显示']
                except Exception:
                    pass
        except Exception:
            pass
        try:
            n.set_composition_titles(list(self._titles or []))
        finally:
            n._member_port_map = {}
        try:
            n.update()
        except Exception:
            pass
        try:
            sc = n.scene()
            if sc is not None and hasattr(sc, 'recompute_branch_codes'):
                sc.recompute_branch_codes()
        except Exception:
            pass

        try:
            sc2 = n.scene()
            if sc2 is not None and hasattr(sc2, '_dirty_callback') and sc2._dirty_callback:
                sc2._dirty_callback()
        except Exception:
            pass
        self._dirty = False
        _trigger_global_save(self)

class AnnotationEditDialog(QDialog):
    __module__ = "mainapp.ui"

    def __init__(self, parent=None, text=""):
        super().__init__(parent)
        self.setWindowTitle(L('ui_annotation_editor'))
        self.setFixedSize(350, 250)
        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)
        self.editor = QPlainTextEdit()
        self.editor.setPlainText(text)
        root.addWidget(self.editor, 1)
        btn_row = QHBoxLayout()
        btn_save = QPushButton(L('btn_apply'))
        btn_cancel = QPushButton(L('btn_cancel'))
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_cancel)
        root.addLayout(btn_row)
        self.setLayout(root)
        btn_save.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)

    def get_text(self):
        return self.editor.toPlainText()

def show_composite_node_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = CompositeNodeSettingsDialog(parent=view.window() or view, view=view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._composite_node_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass

class _x8ded:

    __module__ = "mainapp.ui"

    def __init__(self, comp_node, member_index, member_title, member_params, member_card_id="", member_display=""):
        self._comp_node = comp_node
        self._member_index = int(member_index)
        self.params = member_params
        self.workflow_name = getattr(comp_node, 'workflow_name', None)
        self.card_id = str(member_card_id or "").strip()
        self._display_name = str(member_display or "").strip() or str(member_title or "").strip()
        try:
            self.spec = NODE_SPECS.get(str(member_title or "").strip())
        except Exception:
            self.spec = None
    def update(self):
        try:
            self._comp_node.update()
        except Exception:
            pass

def open_member_settings_editor(comp_node, member_index, view):

    if comp_node is None or view is None:
        return False
    try:
        idx = int(member_index)
    except Exception:
        return False
    try:
        titles = list(getattr(comp_node, 'params', {}).get('成员', []) or [])
    except Exception:
        titles = []
    if idx < 0 or idx >= len(titles):
        return False
    name = str(titles[idx] or "")
    try:
        settings = list(getattr(comp_node, 'params', {}).get('成员设置', []) or [])
    except Exception:
        settings = []
    while len(settings) < len(titles):
        settings.append({})
    try:
        comp_node.params['成员设置'] = settings
    except Exception:
        pass
    if idx >= len(settings) or (not isinstance(settings[idx], dict)):
        settings[idx] = {}
    entry = settings[idx]

    member_card_id = ""
    try:
        saved_ids = list(getattr(comp_node, 'params', {}).get('成员ID', []) or [])
        if 0 <= idx < len(saved_ids):
            member_card_id = str(saved_ids[idx] or "").strip()
    except Exception:
        member_card_id = ""

    member_display = ""
    try:
        displays = list(getattr(comp_node, 'params', {}).get('成员显示', []) or [])
        if 0 <= idx < len(displays):
            member_display = str(displays[idx] or "").strip()
    except Exception:
        member_display = ""

    proxy = _x8ded(comp_node, idx, name, entry, member_card_id, member_display)

    try:
        if name == '颜色':
            from mainapp.zujian.color_recognition import show_color_recognition_editor
            show_color_recognition_editor(view, proxy)
            return True
        if name == '图片':
            from mainapp.zujian.image_recognition import show_image_recognition_editor
            show_image_recognition_editor(view, proxy)
            return True
        if name == 'OCR':
            from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
            show_ocr_recognition_editor(view, proxy)
            return True
        if name == '变化':
            from mainapp.zujian.change_recognition import show_change_recognition_editor
            show_change_recognition_editor(view, proxy)
            return True
        if name == '键盘':
            from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
            show_keyboard_actions_editor(view, proxy)
            return True
        if name == '鼠标':
            from mainapp.zujian.mouse_actions import show_mouse_actions_editor
            show_mouse_actions_editor(view, proxy)
            return True
        if name == '延迟':
            from mainapp.zujian.delay_interval import show_delay_interval_editor
            show_delay_interval_editor(view, proxy)
            return True
    except Exception:
        pass
    try:
        QMessageBox.information(view.window() if hasattr(view, 'window') else None, L('msg_tip'), L('cv_member_no_settings'))
    except Exception:
        pass
    return False
