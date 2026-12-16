"""卡片菜单和编辑入口。"""
from PySide6.QtCore import QPointF, QTimer, Qt
from PySide6.QtGui import QAction, QCursor
from PySide6.QtWidgets import QDialog, QMenu
from mainapp.zujian.lang_table import t as L
from .clipboard import copy_nodes_to_clipboard
from .composite import AnnotationEditDialog, show_composite_node_editor
from .theme import _afd, _xcf31


class NodeMenu:
    def contextMenuEvent(self, event):

        try:
            if getattr(self.scene(), _afd('Vb3xC3ovou0ZcY7Bfg=='), False):
                try:
                    event.accept()
                except Exception:
                    pass
                try:
                    if hasattr(self.scene(), _afd('RrrzFWc=')):
                        v = self.scene().views()[0] if self.scene().views() else None
                        if v is not None and hasattr(v, _afd('Q7v5FUs+kuAFZg==')):
                            v.show_toast(L(_afd('U6XJEGEkk+gYdbrIdZZB7Zw=')), duration=1500)
                except Exception:
                    pass
                return
        except Exception:
            pass
        self._suppress_annotation = True
        self._destroy_anno_popup()
        s = self.scene()
        if s is None:
            return
        try:
            for it in list(s.selectedItems()):
                it.setSelected(False)
        except Exception:
            pass
        try:
            self.setSelected(True)
        except Exception:
            pass
        vw = s.views()[0] if hasattr(s, _afd('RrrzFWc=')) and len(s.views()) > 0 else None
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        a_edit = QAction(L(_afd('RbrJB3Ajid4Vc5fA')), m)
        a_rename = QAction(L(_afd('RbrJEHEknOwT')), m)
        a_anno = QAction(L(_afd('RbrJA3okkvUXZozLdA==')), m)
        a_uncombine = QAction(L(_afd('RbrJF3opkuwUe4vB')), m)
        a_del = QAction(L(_afd('RbrJBnEmouIXYIE=')), m)
        m.addAction(a_edit)

        _loop_port = None
        try:
            for _, _p in list(getattr(self, _afd('Wb3mF2A5'), []) or []):
                if str(getattr(_p, _afd('XrL7Bw=='), "") or "") != _afd('1W08hZrl'):
                    continue
                _loop_port = _p
                break
        except Exception:
            _loop_port = None
        if _loop_port is not None:
            _s = s
            _n = self
            a_loop = QAction(L(_afd('XLz5Eks+lPUadw==')), m)
            a_loop.triggered.connect(
                lambda *_: QTimer.singleShot(
                    0, lambda: _s._open_loop_settings(None, is_new=False, node=_n)))
            m.insertAction(a_rename, a_loop)

        a_load_action = None
        try:
            if str(getattr(self.spec, _afd('XrL7Bw=='), "") or "") == _afd('1W4Dh5z8'):
                a_load_action = QAction(L(_afd('RbrJDnsrmd4XcZHNdZs=')), m)
                def _do_load_action():
                    try:
                        from mainapp.zujian.script_recording import load_draft_into_node
                    except Exception:
                        return
                    try:
                        host = vw.window() if vw is not None else None
                    except Exception:
                        host = None
                    try:

                        QTimer.singleShot(0, lambda: load_draft_into_node(self, host, parent=vw))
                    except Exception:
                        pass
                a_load_action.triggered.connect(_do_load_action)
                m.addAction(a_load_action)
        except Exception:
            pass
        m.addAction(a_rename)
        m.addAction(a_anno)
        try:
            if str(getattr(self.spec, _afd('XrL7Bw=='), "") or "") in {_afd('2XIsh67F'), _afd('12gSh4TC')}:
                m.addAction(a_uncombine)
        except Exception:
            pass
        try:
            groups_map = getattr(s, _afd('V6H5F2Q5'), {}) or {}
            my_groups = [g for g in groups_map.values() if self.node_id in getattr(g, _afd('U7v/DnAVk+4Sd7rNfoY='), set())]
            if my_groups:
                m.addSeparator()
                a_remove = QAction(L(_afd('RbrJEHEnkvcTTYPWdZh174oshM0=')), m)
                def _do_remove():

                    host = my_groups[0] if my_groups else None
                    for g in my_groups:
                        try:
                            if g is not None and getattr(g, _afd('WaDJAXsmkeAGYYDA'), lambda: False)():
                                g.toggle_collapsed()
                        except Exception:
                            pass
                    target_x = None
                    target_y = None
                    if host is not None:
                        try:
                            gr_scene = host.mapRectToScene(host._rect)
                            cur = self.scenePos()
                            cur_w = 0.0
                            cur_h = 0.0
                            try:
                                br = self.sceneBoundingRect()
                                cur_w = float(br.width())
                                cur_h = float(br.height())
                            except Exception:
                                pass
                            margin = 10.0
                            target_x = cur.x()
                            if target_x + cur_w > gr_scene.right() - margin:
                                target_x = gr_scene.right() - cur_w - margin
                            if target_x < gr_scene.left() + margin:
                                target_x = gr_scene.left() + margin
                            target_y = gr_scene.bottom() + margin
                        except Exception:
                            target_x = target_y = None
                    for g in my_groups:
                        try:
                            g.remove_node(self.node_id)
                        except Exception:
                            pass

                    if target_x is not None and target_y is not None:
                        try:
                            self.setPos(QPointF(float(target_x), float(target_y)))
                        except Exception:
                            pass
                    if s and hasattr(s, _afd('b7f/EGAzouIXfonGe5ZB')) and s._dirty_callback:
                        try:
                            s._dirty_callback()
                        except Exception:
                            pass
                a_remove.triggered.connect(_do_remove)
                m.addAction(a_remove)
        except Exception:
            pass
        try:
            groups_map = getattr(s, _afd('V6H5F2Q5'), {}) or {}
            my_groups = [g for g in groups_map.values() if self.node_id in getattr(g, _afd('U7v/DnAVk+4Sd7rNfoY='), set())]
            other_groups = [g for g in groups_map.values() if self.node_id not in getattr(g, _afd('U7v/DnAVk+4Sd7rNfoY='), set())]
            if other_groups:
                m.addSeparator()
                add_menu = m.addMenu(_afd('wEwF4zSsSjqTmEVBkkXNM3yhcRs='))
                for g in other_groups:
                    a = QAction(f"📦 {getattr(g, 'name', '')} #{g.group_id}", add_menu)
                    a.triggered.connect(lambda checked, gid=g.group_id: s.add_node_to_group(self.node_id, gid))
                    add_menu.addAction(a)
        except Exception:
            pass

        a_copy = QAction(L(_afd('RbrJAXs6hA==')), m)
        a_copy.setShortcut(_xcf31(_afd('11A7i4DkGCX7920S'), _afd('c6fkDj8J')))

        def do_copy():
            try:
                locked = bool(getattr(s, _afd('Vb3xC3ovou0ZcY7Bfg=='), False))
            except Exception:
                locked = False
            if locked:
                try:
                    if vw is not None and hasattr(vw, _afd('Q7v5FUs+kuAFZg==')):
                        vw.show_toast(L(_afd('U6XJEGEkk+gYdbrIdZZB7Zw=')), duration=1500)
                except Exception:
                    pass
                return
            selected = []
            try:
                for it in list(s.selectedItems() or []):
                    if hasattr(it, _afd('XrzyB0sjmQ==')) and hasattr(it, _afd('Q6PzAQ==')) and hasattr(it, _afd('QLLkA3k5')):
                        selected.append(it)
            except Exception:
                selected = []
            if self not in selected:
                selected = [self]
            n = copy_nodes_to_clipboard(s, selected)
            try:
                if vw is not None and hasattr(vw, _afd('Q7v5FUs+kuAFZg==')):
                    vw.show_toast(L(_afd('U6XJAXs6lOQS')).format(count=n), duration=1500)
            except Exception:
                pass

        a_copy.triggered.connect(do_copy)
        m.addAction(a_copy)
        m.addAction(a_del)

        def do_edit():
            self.open_editor(vw)

        def do_delete():
            try:
                for it in list(s.selectedItems()):
                    it.setSelected(False)
            except Exception:
                pass
            try:
                self.setSelected(True)
            except Exception:
                pass
            try:
                if hasattr(s, _afd('Qrb7DWIvovITfoDHbpBO')):
                    s.remove_selected()
            except Exception:
                pass
            try:
                if hasattr(s, _afd('Qrb1DXk6iPUTTYfWe5tJ4KcgntkmaQ==')):
                    s.recompute_branch_codes()
            except Exception:
                pass

        def do_uncombine():
            try:
                name = str(getattr(self.spec, _afd('XrL7Bw=='), "") or "")
            except Exception:
                name = ""
            if name not in {_afd('2XIsh67F'), _afd('12gSh4TC')}:
                return
            try:
                params = getattr(self, _afd('QLLkA3k5'), {}) or {}
            except Exception:
                params = {}
            titles = params.get(_afd('1lsGh4XS'), [])
            if not isinstance(titles, list):
                titles = []
            try:
                settings = params.get(_afd('1lsGh4XSFS/I9VgK'), [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            while len(settings) < len(titles):
                settings.append({})
            if len(settings) > len(titles):
                settings = list(settings[: len(titles)])
            if not titles:
                return
            try:
                for _, p in list(getattr(self, _afd('Wb3mF2A5'), []) or []):
                    for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                        s.delete_edge(e)
                for _, p in list(getattr(self, _afd('X6biEmE+jg=='), []) or []):
                    for e in list(getattr(p, _afd('VbfxB2c='), []) or []):
                        s.delete_edge(e)
            except Exception:
                pass
            pos = self.pos()
            wf = getattr(self, _afd('R7zkCXImkvYpfITJfw=='), None)
            try:
                s.removeItem(self)
                s.nodes.pop(self.node_id, None)
            except Exception:
                pass
            n = len(titles)
            spacing = 70.0
            start_x = float(pos.x()) - (float(n - 1) * spacing * 0.5)
            saved_ids = list(params.get(_afd('1lsGh4XStMU='), []))
            saved_displays = list(params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            for i, t in enumerate(list(titles)):
                try:
                    mp = settings[i] if (i < len(settings) and isinstance(settings[i], dict)) else {}
                except Exception:
                    mp = {}
                try:
                    p = QPointF(start_x + float(i) * spacing, float(pos.y()))
                except Exception:
                    p = QPointF(float(pos.x()), float(pos.y()))
                nn = None
                try:
                    cid = str(saved_ids[i] or "").strip() if i < len(saved_ids) else ""
                    dn = str(saved_displays[i] or "").strip() if i < len(saved_displays) else ""
                    nn = s.add_node(
                        str(t), p, wf, initial_params=mp,
                        card_id=cid or None, display_name=dn or None,
                    )
                except Exception:
                    nn = None
                if nn is None:
                    continue
                if isinstance(mp, dict) and mp:
                    try:
                        nn.params.update(dict(mp))
                    except Exception:
                        pass

                try:
                    member_annos = list(params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                    if i < len(member_annos) and member_annos[i]:
                        nn._annotation = str(member_annos[i] or "").strip()
                except Exception:
                    pass
                try:
                    nn.update()
                except Exception:
                    pass
            try:
                if hasattr(s, _afd('Qrb1DXk6iPUTTYfWe5tJ4KcgntkmaQ==')):
                    s.recompute_branch_codes()
            except Exception:
                pass

        def do_annotate():
            dlg = AnnotationEditDialog(vw, text=str(getattr(self, _afd('b7L4DHs+nPUffYs='), "") or ""))
            if dlg.exec() == QDialog.Accepted:
                self._annotation = dlg.get_text().strip()
                s = self.scene()
                if s and hasattr(s, _afd('b7f/EGAzouIXfonGe5ZB')) and s._dirty_callback:
                    s._dirty_callback()

        def do_rename():
            try:
                old = str(getattr(self, _afd('b7f/EWQmnPgpfITJfw=='), "") or "")
            except Exception:
                old = ""
            from mainapp.zujian.dialog_behavior import ask_rename
            val, ok = ask_rename(vw, L(_afd('VL/xPWYvk+Abd7rQc4FG7Q==')), L(_afd('VL/xPWYvk+Abd7rIe5dP5A==')), text=old)
            if ok and str(val or "").strip():
                spec_name = ""
                try:
                    spec_name = str(getattr(getattr(self, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
                except Exception:
                    spec_name = ""
                old_folder_for_rename = ""
                if spec_name in {_afd('1UgohZ3N'), _afd('1W4Dh5z8'), _afd('1VwOh5jc')}:
                    # 老名字要取**磁盘上实际在用的那一份**: 文件夹名里的标题会随
                    # 界面语言变 (录制 / Record / 녹화), 拿当前语言算出来的名字去找
                    # 老目录会找不到人 —— 改名就等于没搬, 数据留在旧目录里。
                    try:
                        if spec_name == _afd('1W4Dh5z8'):
                            from mainapp.zujian.draft_jslz import (
                                resolve_card_draft_folder_name,
                            )
                            old_folder_for_rename = resolve_card_draft_folder_name(self)
                        else:
                            from mainapp.zujian.image_recognition import (
                                card_image_base_dir,
                                resolve_card_folder_name,
                            )
                            _base = card_image_base_dir(self)
                            old_folder_for_rename = resolve_card_folder_name(_base, self)
                    except Exception:
                        old_folder_for_rename = ""
                self._display_name = str(val).strip()
                self.title_item.setText(self.effective_title())
                self.update()
                if spec_name in (_afd('1UgohZ3N'), _afd('1VwOh5jc')) and old_folder_for_rename:
                    try:
                        from mainapp.zujian.image_recognition import (
                            card_folder_name,
                            rename_card_image_storage,
                            card_root_dir_for_folder,
                            relocate_image_list_saved_paths,
                        )
                        new_folder = card_folder_name(self)
                        if new_folder and new_folder != old_folder_for_rename:
                            moved = rename_card_image_storage(self, old_folder_for_rename)
                            try:
                                if not isinstance(self.params, dict):
                                    self.params = {}
                                self.params[_afd('1UgohZ3NGCzu92cM/1i6bm7EFQb1/1PT')] = new_folder

                                if moved:
                                    wf = getattr(self, _afd('R7zkCXImkvYpfITJfw=='), None)
                                    old_root = card_root_dir_for_folder(wf, old_folder_for_rename)
                                    new_root = card_root_dir_for_folder(wf, new_folder)
                                    imgs = list(self.params.get(_afd('1UgohZ3NGAnh+kQM'), []) or [])
                                    self.params[_afd('1UgohZ3NGAnh+kQM')] = relocate_image_list_saved_paths(imgs, old_root, new_root)
                            except Exception:
                                pass
                    except Exception:
                        pass
                elif spec_name == _afd('1W4Dh5z8') and old_folder_for_rename:
                    try:
                        from mainapp.zujian.image_recognition import card_folder_name
                        from mainapp.zujian.draft_jslz import rename_card_draft_dir
                        new_folder = card_folder_name(self)
                        if new_folder and new_folder != old_folder_for_rename:

                            rename_card_draft_dir(self, old_folder_for_rename)
                    except Exception:
                        pass
                s = self.scene()
                if s and hasattr(s, _afd('b7f/EGAzouIXfonGe5ZB')) and s._dirty_callback:
                    s._dirty_callback()

        a_anno.triggered.connect(do_annotate)
        a_rename.triggered.connect(do_rename)
        a_edit.triggered.connect(do_edit)
        a_uncombine.triggered.connect(do_uncombine)
        a_del.triggered.connect(do_delete)
        m.exec(QCursor.pos())
        self._suppress_annotation = False
        try:
            event.accept()
        except Exception:
            pass

    def open_editor(self, host=None):

        vw = host
        if vw is None:
            try:
                s = self.scene()
                if s is not None and hasattr(s, _afd('RrrzFWc=')) and len(s.views()) > 0:
                    vw = s.views()[0]
            except Exception:
                vw = None
        if vw is None:
            return
        try:
            name = getattr(self.spec, _afd('XrL7Bw=='), "")
            if name == _afd('2XEKip34'):
                from mainapp.zujian.color_recognition import show_color_recognition_editor
                QTimer.singleShot(0, lambda: show_color_recognition_editor(vw, self))
            elif name == _afd('1UgohZ3N'):
                from mainapp.zujian.image_recognition import show_image_recognition_editor
                QTimer.singleShot(0, lambda: show_image_recognition_editor(vw, self))
            elif name == _afd('f5DE'):
                from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
                QTimer.singleShot(0, lambda: show_ocr_recognition_editor(vw, self))
            elif name == _afd('1VwOh5jc'):
                from mainapp.zujian.change_recognition import show_change_recognition_editor
                QTimer.singleShot(0, lambda: show_change_recognition_editor(vw, self))
            elif name == _afd('2Uc4hY/S'):
                from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
                QTimer.singleShot(0, lambda: show_keyboard_actions_editor(vw, self))
            elif name in ("调用","返回","进度"):
                from mainapp.zujian.calls import show_editor
                QTimer.singleShot(0, lambda: show_editor(vw,self))
            elif name == "场景":
                from mainapp.zujian.scenes import show_editor
                QTimer.singleShot(0, lambda: show_editor(vw, self))
            elif name == "稳定":
                from mainapp.zujian.stability import show_editor
                QTimer.singleShot(0, lambda: show_editor(vw, self))
            elif name == _afd('1WggiqvV'):
                from mainapp.zujian.delay_interval import show_delay_interval_editor
                QTimer.singleShot(0, lambda: show_delay_interval_editor(vw, self))
            elif name == _afd('2W82hLTN'):
                from mainapp.zujian.mouse_actions import show_mouse_actions_editor
                QTimer.singleShot(0, lambda: show_mouse_actions_editor(vw, self))
            elif name == _afd('1Gs7iqnm'):
                from mainapp.zujian.data_relay import show_data_relay_editor
                QTimer.singleShot(0, lambda: show_data_relay_editor(vw, self))
            elif name == _afd('12Atha/V'):
                from mainapp.zujian.system_actions import show_system_actions_editor
                QTimer.singleShot(0, lambda: show_system_actions_editor(vw, self))
            elif name == _afd('1W4Dh5z8'):
                from mainapp.zujian.script_recording import show_script_recording_editor
                QTimer.singleShot(0, lambda: show_script_recording_editor(vw, self))
            elif name == _afd('1UM5h5XW'):
                from mainapp.zujian.start_stop_module import show_start_stop_module_editor
                QTimer.singleShot(0, lambda: show_start_stop_module_editor(vw, self))
            elif name in {_afd('2XIsh67F'), _afd('12gSh4TC')}:
                QTimer.singleShot(0, lambda: show_composite_node_editor(vw, self))
        except Exception:
            pass
