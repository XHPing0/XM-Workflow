"""Context menus and editors for cards, members, groups and the canvas."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMenu
from mainapp.zujian.lang_table import t as L, spec_title as lspec


class _ContextEvent:
    def __init__(self, screen_pos: QPoint, scene_pos: QPointF, accept=True):
        self._screen_pos = QPoint(int(screen_pos.x()), int(screen_pos.y()))
        self._scene_pos = QPointF(scene_pos)
        self._accepted = accept

    def accept(self):
        self._accepted = True

    def ignore(self):
        self._accepted = False

    def isAccepted(self):
        return self._accepted

    def screenPos(self):
        return QPoint(self._screen_pos.x(), self._screen_pos.y())

    def globalPos(self):
        return self.screenPos()

    def scenePos(self):
        return QPointF(self._scene_pos.x(), self._scene_pos.y())

    def pos(self):
        return self.scenePos()


def _menu_shortcut(setting_key: str, fallback: str):

    try:
        from mainapp.zujian import app_settings
        from mainapp.zujian.hotkey_config import hotkey_to_qkeysequence
        s = app_settings.load_settings()
        ks = hotkey_to_qkeysequence(s.get(setting_key))
        if ks is not None:
            return ks
    except Exception:
        pass
    try:
        return QKeySequence(fallback)
    except Exception:
        return None


class CanvasMenus:
    def _show_node_menu(self, itemId, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            host = self
        except Exception:
            host = None
        try:
            screen_pos = self.mapToGlobal(QPoint(int(viewX), int(viewY)))
        except Exception:
            screen_pos = QPoint(int(viewX), int(viewY))
        ev = _ContextEvent(screen_pos, sp)
        ev._accepted = False
        try:
            handler = getattr(node, 'contextMenuEvent', None)
        except Exception:
            handler = None
        if handler is not None and callable(handler):
            try:
                scene.clearSelection()
                node.setSelected(True)
            except Exception:
                pass
            try:
                node.contextMenuEvent(ev)
            except Exception:
                pass
        try:
            self.append_mouse_log(L('cv_context_menu'))
        except Exception:
            pass

    def _open_node_editor(self, itemId, viewX=0, viewY=0):
        workspace = getattr(self.window(), "fusion", None)
        if self._fusion and workspace is not None:
            node = self._scene.nodes.get(int(itemId))
            if node is not None:
                return workspace.edit_card(node)
        return self._open_native_node_editor(itemId, viewX, viewY)

    def _open_native_node_editor(self, itemId, viewX=0, viewY=0):

        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        try:
            if bool(getattr(scene, 'engine_locked', False)):
                self.show_toast(L('cv_running_locked'), duration=1500)
                return
        except Exception:
            pass
        try:
            scene.clearSelection()
            node.setSelected(True)
        except Exception:
            pass
        try:
            node.open_editor(self)
        except Exception:
            pass
        try:
            self.append_mouse_log(L('cv_dbl_click_card'))
        except Exception:
            pass

    def _open_member_editor(self, itemId, memberIndex, viewX=0, viewY=0):

        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        try:
            if bool(getattr(scene, 'engine_locked', False)):
                self.show_toast(L('cv_running_locked'), duration=1500)
                return
        except Exception:
            pass
        try:
            scene.clearSelection()
            node.setSelected(True)
        except Exception:
            pass
        workspace=getattr(self.window(),"fusion",None)
        if self._fusion and workspace is not None:
            return workspace.edit_card(node,member=int(memberIndex))
        try:
            from mainapp.ui import open_member_settings_editor
            ok = bool(open_member_settings_editor(node, int(memberIndex), self))
            if not ok:
                try:
                    self.show_toast(L('cv_member_no_settings'), duration=1500)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.append_mouse_log(L('cv_dbl_click_member'))
        except Exception:
            pass

    def _show_member_menu(self, node_id, member_index, view_x, view_y):
        scene = self._scene
        if scene is None:
            return
        try:
            node = scene.nodes.get(int(node_id))
            row = list(getattr(node, 'composition_rows', []) or [])[int(member_index)]
        except Exception:
            return
        try:
            scene_pos = self.mapToScene(QPointF(float(view_x), float(view_y)))
            screen_pos = self.mapToGlobal(QPoint(int(view_x), int(view_y)))
            row.contextMenuEvent(_ContextEvent(screen_pos, scene_pos))
        except Exception:
            pass
        self._request_full_refresh()

    def _show_group_menu(self, groupId, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        group = scene.groups.get(str(groupId))
        if group is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            screen_pos = self.mapToGlobal(QPoint(int(viewX), int(viewY)))
        except Exception:
            screen_pos = QPoint(int(viewX), int(viewY))
        ev = _ContextEvent(screen_pos, sp)
        ev._accepted = False
        try:
            handler = getattr(group, 'contextMenuEvent', None)
        except Exception:
            handler = None
        if handler is not None and callable(handler):
            try:
                group.setSelected(True)
            except Exception:
                pass
            try:
                group.contextMenuEvent(ev)
            except Exception:
                pass
        try:
            self.append_mouse_log(L('cv_context_menu'))
        except Exception:
            pass

    def _show_canvas_menu(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            screen_pos = self.mapToGlobal(QPoint(int(viewX), int(viewY)))
        except Exception:
            screen_pos = QPoint(int(viewX), int(viewY))
        menu = QMenu(self)
        try:
            menu.setWindowFlags(menu.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        try:
            locked = bool(getattr(scene, 'engine_locked', False))
        except Exception:
            locked = False
        try:

            from mainapp.ui import NODE_SPECS
        except Exception:
            NODE_SPECS = None
        try:
            a_add = QMenu(L('cv_add_card'), menu)
            sp_clone = QPointF(sp)
            if NODE_SPECS:
                for spec_name in list(NODE_SPECS.keys()):
                    act = QAction(lspec(spec_name), a_add)
                    act.setEnabled(not locked)
                    act.triggered.connect(
                        lambda checked=False, sn=spec_name, pp=sp_clone: self._add_card_at(sn, pp)
                    )
                    a_add.addAction(act)
            menu.addMenu(a_add)
            menu.addSeparator()
            a_new = QAction(L('cv_new_group'), menu)
            sp_clone2 = QPointF(sp)
            a_new.triggered.connect(lambda checked=False, pp=sp_clone2: scene.create_empty_group(pp))
            menu.addAction(a_new)
            menu.addSeparator()

            a_paste = QAction(L('cv_paste'), menu)
            a_paste.setShortcut(_menu_shortcut('热键粘贴', 'Ctrl+V'))
            a_paste.setEnabled(not locked and self._clipboard_has_cards())
            sp_clone3 = QPointF(sp)
            a_paste.triggered.connect(lambda checked=False, pp=sp_clone3: self._paste_from_clipboard(pp.x(), pp.y()))
            menu.addAction(a_paste)
            menu.addSeparator()
            a_select_all = QAction(L('cv_select_all'), menu)
            a_select_all.setShortcut(_menu_shortcut('热键全选', 'Ctrl+A'))
            a_select_all.triggered.connect(self._select_all)
            menu.addAction(a_select_all)
        except Exception:
            pass
        try:
            menu.exec(screen_pos)
        except Exception:
            try:
                menu.exec()
            except Exception:
                pass
        try:
            self.append_mouse_log(L('cv_context_menu'))
        except Exception:
            pass

    def _add_card_at(self, spec_name, scene_pos):

        scene = self._scene
        if scene is None:
            return
        wf = str(getattr(scene, 'active_workflow_name', "") or "").strip()
        if not wf:
            try:
                self.show_toast(L('cv_need_script'), duration=1500)
            except Exception:
                pass
            return
        node = scene.add_node(str(spec_name or "").strip(), scene_pos, wf)
        if node is not None:
            try:
                scene.clearSelection()
                node.setSelected(True)
            except Exception:
                pass
