"""组合成员行、卡片信息行和注释悬浮窗。"""
from PySide6.QtCore import QPoint, QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QCursor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QDialog, QGraphicsDropShadowEffect, QGraphicsItem, QGraphicsSimpleTextItem, QLabel, QMenu,
    QMessageBox, QVBoxLayout, QWidget,
)
from mainapp.zujian.lang_table import t as L, spec_title as lspec, v as lv
from .catalog import NODE_SPECS
from .clipboard import copy_member_to_clipboard
from .composite import AnnotationEditDialog
from .theme import _afd, _resolve_ui_font_family, _xcf31, current_theme


class MemberRowItem(QGraphicsItem):
    __module__ = "mainapp.ui"

    def __init__(self, node, text, w, h, index=None, display_name=None, member_card_id=""):
        super().__init__(node)
        self.node = node
        self._w = int(w)
        self._h = int(h)
        self._hover = False
        self._annotation = ""
        self._anno_popup = None
        self._last_hover_global = None
        self._member_card_id = str(member_card_id or "").strip()
        shown_text = str(display_name or text)
        try:
            base_text = str(text or "").strip()
            disp_text = str(display_name or "").strip()
            if base_text and disp_text and disp_text != base_text:
                shown_text = f"{base_text}：{disp_text}"
            else:
                shown_text = base_text or disp_text
        except Exception:
            shown_text = str(display_name or text)
        self._text = QGraphicsSimpleTextItem(shown_text, self)
        self._index = index
        self._index_text = QGraphicsSimpleTextItem("" if index is None else f"#{int(index)}", self)
        ps = 10
        try:
            ps = int(node.title_item.font().pointSize())
            if ps <= 0:
                ps = 10
        except Exception:
            pass
        try:
            mf = QFont()
            mf.setFamily(_resolve_ui_font_family())
            mf.setPointSize(ps)
            mf.setBold(True)
            mf.setWeight(QFont.Bold)
            try:
                mf.setStyleStrategy(QFont.PreferMatch)
            except Exception:
                pass
        except Exception:
            mf = None
        if mf is not None:
            self._text.setFont(mf)
            self._index_text.setFont(mf)
            try:
                self._text.update()
                self._index_text.update()
            except Exception:
                pass
        self._text.setPos(6, max(0, int((self._h - self._text.boundingRect().height()) * 0.5)))
        self._index_text.setPos(max(0, int(self._w - self._index_text.boundingRect().width() - 6)), max(0, int((self._h - self._index_text.boundingRect().height()) * 0.5)))
        try:
            ct = current_theme()
            col = QColor(255, 255, 255) if ct.name == _afd('VLLkCQ==') else ct.text_color
            self._text.setBrush(QBrush(col))
            self._index_text.setBrush(QBrush(col))
        except Exception:
            pass
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemIsMovable, False)

    def boundingRect(self):
        return QRectF(0, 0, self._w, self._h)

    def paint(self, painter, option, widget):
        t = current_theme()
        r = self.boundingRect()
        try:
            col = QColor(255, 255, 255) if t.name == _afd('VLLkCQ==') else t.text_color
            self._text.setBrush(QBrush(col))
            self._index_text.setBrush(QBrush(col))
        except Exception:
            pass
        if self.isSelected():
            painter.setBrush(QBrush(QColor(t.selection_border)))
        elif self._hover:
            c = QColor(t.selection_border)
            c.setAlpha(60)
            painter.setBrush(QBrush(c))
        else:
            painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(t.node_border), 0))
        painter.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))

    def _show_annotation_tooltip(self):

        anno = str(getattr(self, _afd('b7L4DHs+nPUffYs='), "") or "").strip()
        if not anno:
            self._destroy_anno_popup()
            return
        try:
            s = self.node.scene() if self.node else None
            view = s.views()[0] if s and s.views() else None
            if view:
                br = self.node.sceneBoundingRect()
                right_center = br.right(), br.center().y()
                global_pos = view.mapToGlobal(view.mapFromScene(QPointF(right_center[0] + 8, right_center[1])))
                gp = QPoint(int(global_pos.x()), int(global_pos.y() - 10))
                if self._anno_popup is None:
                    self._anno_popup = AnnotationPopup(anno, gp)
                else:
                    self._anno_popup.update_position(gp)
                self._last_hover_global = gp
        except Exception:
            pass

    def _destroy_anno_popup(self):
        if self._anno_popup is not None:
            try:
                self._anno_popup.destroy()
            except Exception:
                pass
            self._anno_popup = None
            self._last_hover_global = None

    def hoverEnterEvent(self, event):
        self._hover = True
        self.update()

        try:
            if hasattr(self.node, _afd('b7fzEWA4kvgpc4vKdapa54g2gQ==')):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        self._show_annotation_tooltip()

    def hoverMoveEvent(self, event):

        try:
            s = self.node.scene() if self.node else None
            view = s.views()[0] if s and s.views() else None
            if view:
                cur_gp = view.mapToGlobal(view.mapFromScene(event.scenePos()))
                last = self._last_hover_global
                if last is None:
                    self._show_annotation_tooltip()
                else:
                    dx = abs(cur_gp.x() - last.x())
                    dy = abs(cur_gp.y() - last.y())
                    if dx > 15 or dy > 15:
                        self._show_annotation_tooltip()
        except Exception:
            pass

    def hoverLeaveEvent(self, event):
        self._hover = False
        self.update()
        self._destroy_anno_popup()

    def mousePressEvent(self, event):

        try:
            if hasattr(self.node, _afd('b6DjEmQ4mPIFTYTKdJpe6YwqntM=')):
                self.node._suppress_annotation = True
            if hasattr(self.node, _afd('b7fzEWA4kvgpc4vKdapa54g2gQ==')):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        self._destroy_anno_popup()
        s = self.node.scene()
        if hasattr(s, _afd('VKH3BXMjk+YpfIrAfw==')):
            s.dragging_node = self.node
        self.node._drag_start_scene_pos = event.scenePos()
        self.node._drag_start_item_pos = self.node.pos()
        try:
            from .node_item import NodeItem
            sels = [it for it in s.selectedItems() if isinstance(it, NodeItem)]
            if len(sels) > 1:
                s.dragging_multi = True
                s.multi_drag_origins = {n: n.pos() for n in sels}
            else:
                s.dragging_multi = False
                s.multi_drag_origins = {}
        except Exception:
            pass
        try:
            for r in list(getattr(self.node, _afd('U7z7Ens5lPUffYv7aJpd+w=='), [])):
                if r is not self:
                    r.setSelected(False)
        except Exception:
            pass
        try:
            self.setSelected(True)
        except Exception:
            pass
        if not self.node.isSelected():
            try:
                self.node.setSelected(True)
            except Exception:
                pass
        event.accept()

    def mouseMoveEvent(self, event):
        if self.node._drag_start_scene_pos is not None:
            d = event.scenePos() - self.node._drag_start_scene_pos
            s = self.node.scene()
            if hasattr(s, _afd('VKH3BXMjk+Ypf5DIbpw=')) and s.dragging_multi and isinstance(getattr(s, _afd('Xab6Fn0VmfMXdbrLaJxN4ZYw'), None), dict):
                try:
                    for n, pos in list(s.multi_drag_origins.items()):
                        n.setPos(pos + d)
                except Exception:
                    pass
            else:
                self.node.setPos(self.node._drag_start_item_pos + d)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        try:
            self.node.mouseReleaseEvent(event)
        except Exception:
            pass

        try:
            if hasattr(self.node, _afd('b6DjEmQ4mPIFTYTKdJpe6YwqntM=')):
                self.node._suppress_annotation = False
        except Exception:
            pass
        event.accept()

    def contextMenuEvent(self, event):

        try:
            if hasattr(self.node, _afd('b6DjEmQ4mPIFTYTKdJpe6YwqntM=')):
                self.node._suppress_annotation = True
            if hasattr(self.node, _afd('b7fzEWA4kvgpc4vKdapa54g2gQ==')):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        s = self.node.scene()
        try:
            for r in list(getattr(self.node, _afd('U7z7Ens5lPUffYv7aJpd+w=='), [])):
                if r is not self:
                    r.setSelected(False)
            self.setSelected(True)
        except Exception:
            pass
        vw = s.views()[0] if hasattr(s, _afd('RrrzFWc=')) and len(s.views()) > 0 else None
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        a_del = QAction(L(_afd('RbrJBnEmouIXYIE=')), m)
        a_cfg = QAction(L(_afd('RbrJAXU4md4Fd5HQc5tN+w==')), m)
        a_rename = QAction(L(_afd('RbrJEHEknOwT')), m)
        a_anno = QAction(L(_afd('RbrJA3okkvUXZozLdA==')), m)
        a_release = QAction(L(_afd('RbrJEHEmmOAFd7rHe4dO')), m)
        a_up = QAction(L(_afd('RbrJD3s8mN4DYg==')), m)
        a_down = QAction(L(_afd('RbrJD3s8mN4SfZLK')), m)
        a_copy = QAction(L(_afd('RbrJAXs6hA==')), m)
        a_copy.setShortcut(_xcf31(_afd('11A7i4DkGCX7920S'), _afd('c6fkDj8J')))
        m.addAction(a_cfg)
        m.addAction(a_rename)
        m.addAction(a_anno)
        m.addAction(a_copy)
        m.addAction(a_up)
        m.addAction(a_down)
        m.addAction(a_del)
        m.addAction(a_release)

        def _ensure_member_settings(titles):
            try:
                settings = self.node.params.get(_afd('1lsGh4XSFS/I9VgK'), [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            try:
                target_len = len(list(titles or []))
            except Exception:
                target_len = 0
            if len(settings) > target_len:
                settings = list(settings[:target_len])
            while len(settings) < target_len:
                settings.append({})
            try:
                self.node.params[_afd('1lsGh4XSFS/I9VgK')] = settings
            except Exception:
                pass
            return settings

        def _resolve_index(titles):
            idx = getattr(self, _afd('b7r4BnEy'), None)
            try:
                if isinstance(idx, int) and 1 <= idx <= len(titles):
                    return int(idx) - 1
            except Exception:
                pass
            t = self._text.text()
            for i, x in enumerate(list(titles)):
                if str(x) == str(t) or lspec(str(x)) == str(t):
                    return int(i)
            return -1

        def do_remove():
            t = self._text.text()
            titles = list(self.node.params.get(_afd('1lsGh4XS'), []))
            settings = _ensure_member_settings(titles)
            removed = False
            removed_idx = -1
            removed_spec = ""
            removed_display = ""
            try:
                idx = getattr(self, _afd('b7r4BnEy'), None)
                if isinstance(idx, int) and 1 <= idx <= len(titles):
                    try:
                        removed_idx = int(idx) - 1
                        removed_spec = str(titles[removed_idx] or "").strip()
                        titles.pop(removed_idx)
                        removed = True
                    except Exception:
                        pass
                if not removed:
                    for i, x in enumerate(list(titles)):
                        if str(x) == str(t) or lspec(str(x)) == str(t):
                            try:
                                removed_idx = int(i)
                                removed_spec = str(titles[i] or "").strip()
                                titles.pop(i)
                                removed = True
                            except Exception:
                                pass
                            break
            except Exception:
                pass

            if removed and removed_idx >= 0:

                try:
                    displays = list(self.node.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
                    if 0 <= removed_idx < len(displays):
                        removed_display = str(displays[removed_idx] or "").strip()
                except Exception:
                    removed_display = ""
                saved_ids = list(self.node.params.get(_afd('1lsGh4XStMU='), []))
                if removed_idx < len(saved_ids):
                    removed_id = saved_ids.pop(removed_idx)
                    self.node.params[_afd('1lsGh4XStMU=')] = saved_ids

                    try:
                        sc = self.node.scene()
                        if sc and removed_id and hasattr(sc, _afd('RaDzBkspnPMSTYzAaQ==')):
                            sc.used_card_ids.discard(removed_id)
                    except Exception:
                        pass

                    if removed_spec in {_afd('1UgohZ3N'), _afd('1W4Dh5z8')}:
                        try:
                            sc = self.node.scene()
                            if sc is not None and hasattr(sc, _afd('XbLkCUsnmOwUd5f7apBE7JEtluInf5sPRLr5DA==')):
                                sc.mark_member_pending_deletion(
                                    removed_id,
                                    removed_display or removed_spec,
                                    workflow_name=getattr(self.node, _afd('R7zkCXImkvYpfITJfw=='), None),
                                )
                        except Exception:
                            pass
            if removed and isinstance(settings, list) and removed_idx >= 0:
                try:
                    if removed_idx < len(settings):
                        settings.pop(removed_idx)
                except Exception:
                    pass

                try:
                    annos = list(self.node.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                    if removed_idx < len(annos):
                        annos.pop(removed_idx)
                        self.node.params[_afd('1lsGh4XSGwjP9FYM')] = annos
                except Exception:
                    pass

                try:
                    displays = list(self.node.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
                    if not isinstance(displays, list):
                        displays = []
                    if 0 <= removed_idx < len(displays):
                        displays.pop(removed_idx)
                    self.node.params[_afd('1lsGh4XSGxnI9UEe')] = displays
                except Exception:
                    pass
            if len(titles) == 0:
                sc = self.node.scene()
                try:
                    for _, p in self.node.inputs:
                        for e in list(p.edges):
                            sc.delete_edge(e)
                    for _, p in self.node.outputs:
                        for e in list(p.edges):
                            sc.delete_edge(e)
                except Exception:
                    pass
                try:
                    sc.removeItem(self.node)
                    sc.nodes.pop(self.node.node_id, None)
                except Exception:
                    pass
                try:
                    sc.recompute_branch_codes()
                except Exception:
                    pass
                return
            self.node.params[_afd('1lsGh4XS')] = titles
            try:
                self.node.params[_afd('1lsGh4XSFS/I9VgK')] = settings
            except Exception:
                pass
            self.node.set_composition_titles(titles)
            try:
                self.node.update()
            except Exception:
                pass

        def do_cfg():
            if vw is None:
                return
            titles = list(self.node.params.get(_afd('1lsGh4XS'), []))
            settings = _ensure_member_settings(titles)
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                return
            if idx0 >= len(settings):
                settings = _ensure_member_settings(titles)
            try:
                entry = settings[idx0]
            except Exception:
                entry = {}
                try:
                    settings[idx0] = entry
                except Exception:
                    pass
            if not isinstance(entry, dict):
                entry = {}
                try:
                    settings[idx0] = entry
                except Exception:
                    pass
            try:
                self.node.params[_afd('1lsGh4XSFS/I9VgK')] = settings
            except Exception:
                pass
            name = str(titles[idx0])
            saved_ids = list(self.node.params.get(_afd('1lsGh4XStMU='), []) or [])
            member_card_id = ""
            try:
                if 0 <= idx0 < len(saved_ids):
                    member_card_id = str(saved_ids[idx0] or "").strip()
            except Exception:
                member_card_id = ""

            member_display = ""
            try:
                displays = list(self.node.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
                if 0 <= idx0 < len(displays):
                    member_display = str(displays[idx0] or "").strip()
            except Exception:
                member_display = ""

            class _MemberProxy:
                def __init__(self, comp_node, member_params, member_card_id, member_title, member_display=""):
                    self._comp_node = comp_node
                    self.params = member_params
                    self.workflow_name = getattr(comp_node, _afd('R7zkCXImkvYpfITJfw=='), None)
                    self.card_id = member_card_id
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

            proxy = _MemberProxy(self.node, entry, member_card_id, name, member_display)
            try:
                if name == _afd('2XEKip34'):
                    from mainapp.zujian.color_recognition import show_color_recognition_editor
                    QTimer.singleShot(0, lambda: show_color_recognition_editor(vw, proxy))
                elif name == _afd('1UgohZ3N'):
                    from mainapp.zujian.image_recognition import show_image_recognition_editor
                    QTimer.singleShot(0, lambda: show_image_recognition_editor(vw, proxy))
                elif name == _afd('f5DE'):
                    from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
                    QTimer.singleShot(0, lambda: show_ocr_recognition_editor(vw, proxy))
                elif name == _afd('1VwOh5jc'):
                    from mainapp.zujian.change_recognition import show_change_recognition_editor
                    QTimer.singleShot(0, lambda: show_change_recognition_editor(vw, proxy))
                elif name == _afd('2Uc4hY/S'):
                    from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
                    QTimer.singleShot(0, lambda: show_keyboard_actions_editor(vw, proxy))
                elif name == _afd('2W82hLTN'):
                    from mainapp.zujian.mouse_actions import show_mouse_actions_editor
                    QTimer.singleShot(0, lambda: show_mouse_actions_editor(vw, proxy))
                elif name == _afd('1WggiqvV'):
                    from mainapp.zujian.delay_interval import show_delay_interval_editor
                    QTimer.singleShot(0, lambda: show_delay_interval_editor(vw, proxy))
                elif name == _afd('12Atha/V'):
                    from mainapp.zujian.system_actions import show_system_actions_editor
                    QTimer.singleShot(0, lambda: show_system_actions_editor(vw, proxy))
            except Exception:
                pass

        def do_move(delta: int):
            titles = list(self.node.params.get(_afd('1lsGh4XS'), []))
            if len(titles) <= 1:
                return
            settings = _ensure_member_settings(titles)
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                return
            j = int(idx0) + int(delta)
            if j < 0 or j >= len(titles):
                return
            try:
                titles[idx0], titles[j] = titles[j], titles[idx0]
            except Exception:
                return
            try:
                if isinstance(settings, list) and idx0 < len(settings) and j < len(settings):
                    settings[idx0], settings[j] = settings[j], settings[idx0]
            except Exception:
                pass
            try:
                displays = list(self.node.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            except Exception:
                displays = []
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles):
                displays.append("")
            try:
                displays[idx0], displays[j] = displays[j], displays[idx0]
            except Exception:
                pass

            try:
                saved_ids = list(self.node.params.get(_afd('1lsGh4XStMU='), []) or [])
                while len(saved_ids) < len(titles):
                    saved_ids.append("")
                saved_ids[idx0], saved_ids[j] = saved_ids[j], saved_ids[idx0]
                self.node.params[_afd('1lsGh4XStMU=')] = saved_ids[: len(titles)]
            except Exception:
                pass
            try:
                self.node.params[_afd('1lsGh4XS')] = titles
            except Exception:
                pass
            try:
                self.node.params[_afd('1lsGh4XSFS/I9VgK')] = settings
            except Exception:
                pass
            try:
                self.node.params[_afd('1lsGh4XSGxnI9UEe')] = displays
            except Exception:
                pass
            try:
                self.node.set_composition_titles(titles)
            except Exception:
                pass
            try:
                self.node.update()
            except Exception:
                pass
            try:
                sc = self.node.scene()
                if sc is not None and hasattr(sc, _afd('Qrb1DXk6iPUTTYfWe5tJ4KcgntkmaQ==')):
                    sc.recompute_branch_codes()
            except Exception:
                pass

        def do_release():
            orig = list(self.node.params.get(_afd('1lsGh4XS'), []))
            if len(orig) == 2 and hasattr(s, _afd('Q6P6C2AVnu4bYorXc4FP14w0ng==')):
                s.split_composite_two(self.node)
                return
            titles = list(self.node.params.get(_afd('1lsGh4XS'), []))
            settings = _ensure_member_settings(titles)
            idx0 = _resolve_index(titles)
            member_params = {}

            saved_ids = list(self.node.params.get(_afd('1lsGh4XStMU='), []))
            released_id = str(saved_ids[idx0]) if 0 <= idx0 < len(saved_ids) and saved_ids[idx0] else ""
            try:
                if 0 <= idx0 < len(settings) and isinstance(settings[idx0], dict):
                    member_params = dict(settings[idx0])
            except Exception:
                member_params = {}
            t = titles[idx0] if 0 <= idx0 < len(titles) else self._text.text()

            released_display = ""
            try:
                displays = list(self.node.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
                if 0 <= idx0 < len(displays):
                    released_display = str(displays[idx0] or "").strip()
            except Exception:
                released_display = ""

            member_annotation = ""
            try:
                annos = list(self.node.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                if 0 <= idx0 < len(annos):
                    member_annotation = str(annos[idx0] or "").strip()
            except Exception:
                pass
            do_remove()
            try:
                vw = s.views()[0] if hasattr(s, _afd('RrrzFWc=')) and len(s.views()) > 0 else None
                if vw is not None and hasattr(vw, _afd('Q6bxBXE5id4Vd4vQf4d1+JcwmMkqdZk=')):
                    pos = vw.suggest_center_position()
                else:
                    pos = self.node.pos() + QPointF(24, 24)
                n = s.add_node(
                    t, pos, getattr(self.node, _afd('R7zkCXImkvYpfITJfw=='), None),
                    initial_params=member_params, card_id=released_id or None,
                    display_name=released_display or None,
                )

                if n and member_annotation:
                    n._annotation = member_annotation
                try:
                    if n is not None:
                        n.update()
                except Exception:
                    pass
                try:
                    s.recompute_branch_codes()
                except Exception:
                    pass
            except Exception:
                pass
        def do_rename_member():

            titles = list(self.node.params.get(_afd('1lsGh4XS'), []))
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                return
            spec_name = str(titles[idx0] or "")
            try:
                displays = list(self.node.params.get(_afd('1lsGh4XSGxnI9UEe'), []) or [])
            except Exception:
                displays = []
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles):
                displays.append("")
            old_display = str(displays[idx0] or "").strip() or spec_name
            from mainapp.zujian.dialog_behavior import ask_rename
            val, ok = ask_rename(
                vw,
                L(_afd('U77JEHEknOwTTYjBd5dP+g==')),
                L(_afd('U77JEHEknOwTTYjBd5dP+qcvkN8mdg==')).format(spec=lspec(spec_name)),
                text=old_display,
            )
            if not ok:
                return
            new_text = str(val or "").strip()
            if not new_text or new_text == spec_name:

                displays[idx0] = ""
            else:
                displays[idx0] = new_text
            try:
                self.node.params[_afd('1lsGh4XSGxnI9UEe')] = displays
            except Exception:
                pass

            if spec_name == _afd('1UgohZ3N'):
                try:
                    saved_ids = list(self.node.params.get(_afd('1lsGh4XStMU='), []) or [])
                    member_cid = ""
                    if 0 <= idx0 < len(saved_ids):
                        member_cid = str(saved_ids[idx0] or "").strip()
                    if member_cid:
                        from mainapp.zujian.image_recognition import (
                            card_folder_name,
                            rename_card_image_storage,
                            card_root_dir_for_folder,
                            relocate_image_list_saved_paths,
                        )

                        class _FakeMember:
                            pass

                        def _fake_node(disp):
                            f = _FakeMember()
                            f.workflow_name = getattr(self.node, _afd('R7zkCXImkvYpfITJfw=='), None)
                            f.card_id = member_cid
                            f._display_name = str(disp or "").strip()
                            return f

                        new_display = str(displays[idx0] or "").strip() or spec_name
                        old_folder = card_folder_name(_fake_node(old_display))
                        new_folder = card_folder_name(_fake_node(new_display))
                        if old_folder and new_folder and old_folder != new_folder:
                            moved = rename_card_image_storage(_fake_node(new_display), old_folder)

                            try:
                                settings = list(self.node.params.get(_afd('1lsGh4XSFS/I9VgK'), []) or [])
                                while len(settings) <= idx0:
                                    settings.append({})
                                entry = settings[idx0]
                                if isinstance(entry, dict):
                                    entry[_afd('1UgohZ3NGCzu92cM/1i6bm7EFQb1/1PT')] = new_folder
                                    if moved:
                                        wf = getattr(self.node, _afd('R7zkCXImkvYpfITJfw=='), None)
                                        old_root = card_root_dir_for_folder(wf, old_folder)
                                        new_root = card_root_dir_for_folder(wf, new_folder)
                                        imgs = list(entry.get(_afd('1UgohZ3NGAnh+kQM'), []) or [])
                                        entry[_afd('1UgohZ3NGAnh+kQM')] = relocate_image_list_saved_paths(imgs, old_root, new_root)
                                    self.node.params[_afd('1lsGh4XSFS/I9VgK')] = settings
                            except Exception:
                                pass
                except Exception:
                    pass
            self.node.set_composition_titles(titles)
            try:
                self.node.update()
            except Exception:
                pass
            s = self.node.scene()
            if s and hasattr(s, _afd('b7f/EGAzouIXfonGe5ZB')) and s._dirty_callback:
                s._dirty_callback()

        def do_annotate_member():

            dlg = AnnotationEditDialog(vw, text=str(getattr(self, _afd('b7L4DHs+nPUffYs='), "") or ""))
            if dlg.exec() == QDialog.Accepted:
                self._annotation = dlg.get_text().strip()

                try:
                    idx = getattr(self, _afd('b7r4BnEy'), None)
                    if isinstance(idx, int) and idx >= 1:
                        annos = list(self.node.params.get(_afd('1lsGh4XSGwjP9FYM'), []) or [])
                        while len(annos) < idx:
                            annos.append("")
                        annos[idx - 1] = self._annotation
                        self.node.params[_afd('1lsGh4XSGwjP9FYM')] = annos
                except Exception:
                    pass
                s = self.node.scene() if self.node else None
                if s and hasattr(s, _afd('b7f/EGAzouIXfonGe5ZB')) and s._dirty_callback:
                    s._dirty_callback()

        a_del.triggered.connect(do_remove)
        a_cfg.triggered.connect(do_cfg)
        a_rename.triggered.connect(do_rename_member)
        a_anno.triggered.connect(do_annotate_member)
        a_up.triggered.connect(lambda: do_move(-1))
        a_down.triggered.connect(lambda: do_move(1))
        a_release.triggered.connect(do_release)

        def do_copy_member():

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
            titles = list(self.node.params.get(_afd('1lsGh4XS'), []))
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                try:
                    if vw is not None and hasattr(vw, _afd('Q7v5FUs+kuAFZg==')):
                        vw.show_toast(L(_afd('RbrJAXs6hN4Qc4zI')), duration=1500)
                except Exception:
                    pass
                return
            try:
                ok = copy_member_to_clipboard(s, self.node, idx0)
            except Exception:
                ok = False
            try:
                if vw is not None and hasattr(vw, _afd('Q7v5FUs+kuAFZg==')):
                    vw.show_toast(L(_afd('RbrJAXs6lOQSTYjBd5dP+g==')) if ok else L(_afd('RbrJAXs6hN4Qc4zI')), duration=1500)
            except Exception:
                pass

        a_copy.triggered.connect(do_copy_member)
        m.exec(QCursor.pos())

        try:
            if hasattr(self.node, _afd('b6DjEmQ4mPIFTYTKdJpe6YwqntM=')):
                self.node._suppress_annotation = False
        except Exception:
            pass

class InfoRowItem(QGraphicsItem):
    __module__ = "mainapp.ui"

    def __init__(self, node, value, w, h, param_key=None, options=None):
        super().__init__(node)
        self.node = node
        self._w = int(w)
        self._h = int(h)
        self._hover = False
        self._hover_arrow = None
        self._param_key = str(param_key) if param_key is not None else None
        self._options = list(options or []) if options else None
        self._value = "" if value is None else str(value)
        self._full_value = self._value

        self._text = QGraphicsSimpleTextItem(lv(self._value), self)
        ps = 10
        try:
            ps = int(node.title_item.font().pointSize())
            if ps <= 0:
                ps = 10
        except Exception:
            pass
        try:
            mf = QFont()
            mf.setFamily(_resolve_ui_font_family())
            mf.setPointSize(ps)
            mf.setBold(True)
            mf.setWeight(QFont.Bold)
            try:
                mf.setStyleStrategy(QFont.PreferMatch)
            except Exception:
                pass
        except Exception:
            mf = None
        if mf is not None:
            self._text.setFont(mf)
            try:
                self._text.update()
            except Exception:
                pass
        try:
            ct = current_theme()
            col = QColor(255, 255, 255) if ct.name == _afd('VLLkCQ==') else ct.text_color
            self._text.setBrush(QBrush(col))
        except Exception:
            pass
        self._reposition_text()
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        self.setFlag(QGraphicsItem.ItemIsMovable, False)

    def _reposition_text(self):
        try:
            arrow_pad = 18 if self._has_arrows() else 8
            max_w = max(0, int(self._w - arrow_pad * 2))
            try:
                fm = QFontMetrics(self._text.font())
                s = fm.elidedText(str(lv(self._full_value) or ""), Qt.ElideRight, max_w) if max_w > 0 else ""
            except Exception:
                s = str(lv(self._full_value) or "")
            try:
                if str(self._text.text() or "") != str(s or ""):
                    self._text.setText(str(s or ""))
            except Exception:
                pass
            br = self._text.boundingRect()
            cx = max(0, int((self._w - br.width()) * 0.5))
            cx = max(arrow_pad, min(int(self._w - br.width() - arrow_pad), cx))
            cy = max(0, int((self._h - br.height()) * 0.5))
            self._text.setPos(cx, cy)
        except Exception:
            pass

    def _has_arrows(self):
        try:
            return bool(self._options) and len(self._options) >= 2 and bool(self._param_key)
        except Exception:
            return False

    def boundingRect(self):
        return QRectF(0, 0, self._w, self._h)

    def paint(self, painter, option, widget):
        t = current_theme()
        r = self.boundingRect()
        try:
            col = QColor(255, 255, 255) if t.name == _afd('VLLkCQ==') else t.text_color
            self._text.setBrush(QBrush(col))
        except Exception:
            pass
        try:
            bg = QColor(t.node_bg)
            bg.setAlpha(255)
            if t.name == _afd('VLLkCQ=='):
                bg = bg.darker(220 if self._hover else 140)
            else:
                bg = bg.darker(165 if self._hover else 102)
            bg.setAlpha(255)
        except Exception:
            bg = QColor(0, 0, 0, 255)
        painter.setBrush(QBrush(bg))
        if self._hover:
            painter.setPen(QPen(QColor(t.selection_border), 1))
        else:
            painter.setPen(QPen(QColor(t.node_border), 0))
        painter.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))

        if not self._has_arrows():
            return
        if t.name == _afd('VLLkCQ=='):
            arrow_col = QColor(245, 245, 245)
        else:
            arrow_col = QColor(t.text_color)
            try:
                arrow_col.setAlpha(140)
            except Exception:
                pass
        arrow_hover_col = QColor(t.selection_border)
        painter.save()
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
        except Exception:
            pass
        painter.setPen(Qt.NoPen)
        cy = float(self._h) * 0.5
        arrow_h = 5.5
        arrow_w = 8.0
        inset = 10.5

        left = QPainterPath()
        left.moveTo(inset + arrow_w, cy - arrow_h)
        left.lineTo(inset, cy)
        left.lineTo(inset + arrow_w, cy + arrow_h)
        left.closeSubpath()
        painter.setBrush(QBrush(arrow_hover_col if self._hover_arrow == _afd('XLbwFg==') else arrow_col))
        painter.drawPath(left)

        rx = float(self._w) - inset
        right = QPainterPath()
        right.moveTo(rx - arrow_w, cy - arrow_h)
        right.lineTo(rx, cy)
        right.lineTo(rx - arrow_w, cy + arrow_h)
        right.closeSubpath()
        painter.setBrush(QBrush(arrow_hover_col if self._hover_arrow == _afd('QrrxCmA=') else arrow_col))
        painter.drawPath(right)
        painter.restore()

    def hoverEnterEvent(self, event):
        self._hover = True
        try:

            if hasattr(self.node, _afd('b6D+DWMVnO8YfZHFbpxF5qc3ntIvbp4a')):
                self.node._show_annotation_tooltip()
        except Exception:
            pass
        self.update()

    def hoverLeaveEvent(self, event):
        self._hover = False
        self._hover_arrow = None
        self.update()

    def hoverMoveEvent(self, event):
        if not self._has_arrows():
            return
        try:
            x = float(event.pos().x())
        except Exception:
            x = -1
        ha = None
        if x <= 20:
            ha = _afd('XLbwFg==')
        elif x >= (self._w - 20):
            ha = _afd('QrrxCmA=')
        if ha != self._hover_arrow:
            self._hover_arrow = ha
            self.update()

    def mousePressEvent(self, event):
        if not self._has_arrows():
            event.ignore()
            return
        try:
            x = float(event.pos().x())
        except Exception:
            x = -1
        step = 0
        if x <= 20:
            step = -1
        elif x >= (self._w - 20):
            step = 1
        if step == 0:
            event.ignore()
            return
        if str(self._param_key or "") == _afd('1Vwbh4TbGAnS9HMJ'):
            try:
                cur = _afd('1Vwb') if bool((getattr(self.node, _afd('QLLkA3k5'), {}) or {}).get(_afd('1Vwbh4TbGAnS9HMJ'), False)) else _afd('1n41')
            except Exception:
                cur = _afd('1n41')
        else:
            try:
                cur = str((getattr(self.node, _afd('QLLkA3k5'), {}) or {}).get(self._param_key, "") or "")
            except Exception:
                cur = ""
        opts = list(self._options or [])
        if not opts:
            return
        try:
            idx = opts.index(cur)
        except Exception:
            idx = 0
        idx = (idx + step) % len(opts)
        try:
            v = str(opts[idx])
            try:
                if v == _afd('1UMYh5v6GynX91kr') and str(self._param_key or "") in {_afd('2G0Fh5HvGynX91kr'), _afd('2HwQh5zhGynX91kr'), _afd('2HwQh4/0GynX91kr')}:
                    name = ""
                    try:
                        name = str(getattr(self.node, _afd('R7zkCXImkvYpfITJfw=='), None) or "").strip()
                    except Exception:
                        name = ""
                    if not name:
                        try:
                            sc = self.node.scene()
                            name = str(getattr(sc, _afd('UbDiC2IvovYZYI7Cdppd15YinNg='), None) or "").strip() if sc is not None else ""
                        except Exception:
                            name = ""
                    try:
                        from mainapp.zujian.window_target_store import load_window_bindings
                        if not load_window_bindings():
                            try:
                                QMessageBox.warning(None, L(_afd('XaDxPWAjjQ==')), L(_afd('U6XJAH0kmd4Cc5fDf4F1/JEz')))
                            except Exception:
                                pass
                            event.accept()
                            return
                    except Exception:
                        pass
            except Exception:
                pass
            if str(self._param_key or "") == _afd('1Vwbh4TbGAnS9HMJ'):
                self.node.params[_afd('1Vwbh4TbGAnS9HMJ')] = (v == _afd('1Vwb'))
            else:
                self.node.params[self._param_key] = v
            try:
                if str(getattr(getattr(self.node, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "") == _afd('1WggiqvV') and str(self._param_key or "") == _afd('1WggiqvVGynX91kr'):
                    if v == _afd('1Ugsh7rQGDrA+lo7'):
                        self.node.params.pop(_afd('1lkAh57iGx3291Ur/3WW'), None)
                        self.node.params.pop(_afd('1lkAh57iGx3290ED/3WW'), None)
                    else:
                        self.node.params.pop(_afd('1kQgi4H1'), None)
            except Exception:
                pass
            try:
                if str(getattr(getattr(self.node, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "") == _afd('f5DE') and str(self._param_key or "") == _afd('1kAbhqnWGynX91kr'):
                    if v in {_afd('1lwGh5vcGxfx90gz'), _afd('1lwGh5vcGxfx9HkI')}:
                        self.node.params.pop(_afd('2HwQh5zhGxfx9HkI'), None)
            except Exception:
                pass
        except Exception:
            pass

        try:
            sc = self.node.scene()
            if sc is not None and hasattr(sc, _afd('b7f/EGAzouIXfonGe5ZB')) and sc._dirty_callback:
                sc._dirty_callback()
        except Exception:
            pass
        try:
            self.node.update()
        except Exception:
            pass
        event.accept()

class AnnotationPopup:

    __module__ = "mainapp.ui"

    def __init__(self, text: str, global_pos):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._container.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._container.setAttribute(Qt.WA_NoMousePropagation, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)
        self._label.setWordWrap(False)
        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._label.setStyleSheet(
            _afd('YZ/3AHEm3fpWMofFeZ5N+pc2n9l5OoUNUrK+UCF/0aFEJt2IOscYuNRjw452M8xKELD5Dns4x6FVJ6GQKsYds9hjgdwnfp4EV+m2WmQy3bBCYp2fOtVI54onlM9uaJYOWablWDRyjflNMsXGdYdO7Yp50YwzYtcZX7//BjRpuLkyJ6SXIdUK7pcthZAwc40PCvOnUmQ+xvw=')
        )
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)

        fm = QFontMetrics(self._label.font())
        lines = text.split(_afd('Og=='))
        max_w = 0
        for line in lines:
            w = int(fm.boundingRect(line).width())
            if w > max_w:
                max_w = w
        label_w = max_w + 28 + 2 + 6
        self._label.setFixedWidth(label_w)

        self._container.adjustSize()
        self._container.move(QPoint(global_pos.x() - 12, global_pos.y() - 12))
        self._container.show()

    def update_position(self, global_pos):
        try:
            self._container.move(QPoint(global_pos.x() - 12, global_pos.y() - 12))
        except Exception:
            pass

    def destroy(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass
