import base64 as _afb
_afk = b'$\x01\xa1#\xe0\x7f"s\xff\xddr\xf3\xfd\xef\x03.)\xb7\xba\xb0\xcc6\x05o'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv












from PySide6.QtCore import Qt, QPointF, QRectF, QTimer, QByteArray
from PySide6.QtGui import QAction, QBrush, QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QGraphicsItem,
    QMenu,
)
import math
import secrets
import string

from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import spec_title as lspec


def _x32b9(setting_key, fallback):
    
    try:
        from mainapp.zujian import app_settings
        from mainapp.zujian.hotkey_config import normalize_hotkey_text
        norm = normalize_hotkey_text(app_settings.load_settings().get(setting_key))
        if norm:
            return norm
    except Exception:
        pass
    return fallback


CHARSET = string.ascii_uppercase + string.digits


def generate_group_id(used_ids):
    
    used = used_ids or set()
    for _ in range(2000):
        cand = "".join(secrets.choice(CHARSET) for _ in range(4))
        if cand not in used:
            return cand
    return 'G' + "".join(secrets.choice(CHARSET) for _ in range(3))


def pick_contrast_text(bg_color):
    
    try:
        r, g, b, _a = bg_color.getRgb()
    except Exception:
        r, g, b = bg_color.red(), bg_color.green(), bg_color.blue()
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return QColor(20, 20, 20) if luminance > 175 else QColor(245, 245, 245)


class GroupFrameItem(QGraphicsItem):
    







    HEADER_HEIGHT = 30
    PADDING = 10
    AUTO_PADDING = 22
    RADIUS = 8
    EDGE_HIT_MARGIN = 14
    EDGE_INNER_MARGIN = 5
    MIN_WIDTH = 80
    MIN_HEIGHT = 60
    DEFAULT_WIDTH = 260
    DEFAULT_HEIGHT = 180
    Z_BASE = -1.0
    Z_DRAGGING = 50.0
    Z_SELECTED = 2.0
    ARROW_HIT_WIDTH = 22

    def __init__(self, scene, group_id, name, color, workflow_name=None):
        super().__init__()
        self.scene_ref = scene
        self.group_id = group_id
        self.name = str(name or L('grp_default_name'))
        self.color = QColor(color) if isinstance(color, QColor) else QColor(color or '#3B82F6')
        self.workflow_name = workflow_name

        self.child_node_ids = set()
        self.child_group_ids = set()
        self.parent_group_id = None

        self._rect = QRectF(0, 0, self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)



        self._manual_rect = None

        self.hovered = False
        self.is_resizing = False
        self._resize_handle_index = -1
        self._drag_start_pos = None
        self._drag_press_group_pos = QPointF(0, 0)
        self._drag_start_rect = None
        self._low_detail = False
        self._recompute_pending = False
        self._renaming_active = False
        self._menu_hover_highlight = False
        self._drag_drop_highlight = False
        self._is_default_color = self._check_is_default_color(self.color)
        self._collapsed = False
        self._expanded_rect = None
        self._collapsed_height = max(self.MIN_HEIGHT, self.HEADER_HEIGHT + 8)







        self._rerouted_overrides = []
        self._hidden_edges = []
        self._collapsed_port_anchors = []

        self.setZValue(self.Z_BASE)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)
        self.setCacheMode(QGraphicsItem.DeviceCoordinateCache)
        try:
            self.setHandlesChildEvents(False)
        except Exception:
            pass
        try:
            self.setFlag(QGraphicsItem.ItemIsMovable, False)
        except Exception:
            pass




    def boundingRect(self):
        try:
            return QRectF(self._rect)
        except Exception:
            return QRectF(0, 0, self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)

    def shape(self):
        





        path = QPainterPath()
        r = self._rect
        m_out = self.EDGE_HIT_MARGIN
        m_in = self.EDGE_INNER_MARGIN
        path.setFillRule(Qt.OddEvenFill)
        path.addRect(r.adjusted(-m_out, -m_out, m_out, m_out))
        path.addRect(r.adjusted(m_in, m_in, -m_in, -m_in))
        path.addRect(self._header_rect())
        return path

    def _header_rect(self):
        return QRectF(self._rect.left(), self._rect.top(),
                      self._rect.width(), self.HEADER_HEIGHT)

    def _hit_resize_zone(self, local_pos):
        




        m = self.EDGE_HIT_MARGIN
        r = self._rect
        x = local_pos.x()
        y = local_pos.y()
        if x < r.left() - m or x > r.right() + m:
            return -1
        if y < r.top() - m or y > r.bottom() + m:
            return -1

        if self._is_in_header(local_pos):
            return -1
        on_left = abs(x - r.left()) <= m
        on_right = abs(x - r.right()) <= m
        on_top = abs(y - r.top()) <= m
        on_bottom = abs(y - r.bottom()) <= m
        if on_left and on_top:
            return 0
        if on_right and on_top:
            return 2
        if on_right and on_bottom:
            return 4
        if on_left and on_bottom:
            return 6
        if on_top:
            return 1
        if on_bottom:
            return 5
        if on_left:
            return 7
        if on_right:
            return 3
        return -1

    def _is_in_header(self, local_pos):
        return self._header_rect().contains(local_pos)





    def itemChange(self, change, value):
        return super().itemChange(change, value)




    def add_node(self, node_id):
        self.child_node_ids.add(int(node_id))
        if self._collapsed:

            self._apply_collapsed_reroute()
        self._schedule_recompute()

    def remove_node(self, node_id):
        self.child_node_ids.discard(int(node_id))
        if self._collapsed:

            self._clear_collapsed_reroute()
            self._apply_collapsed_reroute()
        self._schedule_recompute()

    def add_group(self, group_id):
        self.child_group_ids.add(str(group_id))
        if self._collapsed:
            self._clear_collapsed_reroute()
            self._apply_collapsed_reroute()
        self._schedule_recompute()

    def remove_group(self, group_id):
        self.child_group_ids.discard(str(group_id))
        if self._collapsed:
            self._clear_collapsed_reroute()
            self._apply_collapsed_reroute()
        self._schedule_recompute()

    def has_nodes(self):
        return bool(self.child_node_ids) or bool(self.child_group_ids)

    def all_member_scene_rects(self):
        
        rects = []
        s = self.scene_ref
        if s is None:
            return rects
        for nid in list(self.child_node_ids):
            n = s.nodes.get(nid)
            if n is not None:
                try:
                    rects.append(n.sceneBoundingRect())
                except Exception:
                    pass
        for gid in list(self.child_group_ids):
            g = s.groups.get(gid) if hasattr(s, 'groups') else None
            if g is not None:
                try:
                    rects.append(g.mapRectToScene(g._rect))
                except Exception:
                    pass
        return rects

    def _schedule_recompute(self):
        if self._recompute_pending:
            return
        self._recompute_pending = True
        try:
            QTimer.singleShot(0, self._do_recompute)
        except Exception:
            self._recompute_pending = False
            self._recompute_bounds()

    def _do_recompute(self):
        self._recompute_pending = False
        self._recompute_bounds()

    def _current_padding(self):
        

        return self.AUTO_PADDING if self._manual_rect is None else self.PADDING

    def _recompute_bounds(self):
        if self._collapsed:
            return
        rects = self.all_member_scene_rects()
        if not rects:

            if self._manual_rect is not None:
                self._set_rect(QRectF(self._manual_rect))
            return
        try:
            union = rects[0]
            for r in rects[1:]:
                union = union.united(r)
        except Exception:
            return
        if union.isEmpty():
            return
        try:
            local_union = self.mapRectFromScene(union)
        except Exception:
            return
        pad = self._current_padding()
        new_rect = QRectF(
            local_union.left() - pad,
            local_union.top() - pad - self.HEADER_HEIGHT,
            max(self.MIN_WIDTH, local_union.width() + 2 * pad),
            max(self.MIN_HEIGHT, local_union.height() + 2 * pad + self.HEADER_HEIGHT),
        )
        if self._manual_rect is not None:



            self._set_rect(self._manual_rect.united(new_rect))
            self._manual_rect = QRectF(self._rect)
        else:

            self._set_rect(new_rect)
        self._expanded_rect = QRectF(self._rect)

    def _expand_to_include_scene_rect(self, scene_rect):
        








        if scene_rect is None or self._collapsed:
            return
        pad = self._current_padding()
        try:
            local_scene_rect = self.mapRectFromScene(QRectF(scene_rect))
        except Exception:
            local_scene_rect = None

        if self._manual_rect is not None:

            if local_scene_rect is not None and self._rect.contains(local_scene_rect):
                return
            if local_scene_rect is None:
                return
            desired_rect = QRectF(
                local_scene_rect.left() - pad,
                local_scene_rect.top() - pad - self.HEADER_HEIGHT,
                max(self.MIN_WIDTH, local_scene_rect.width() + 2 * pad),
                max(self.MIN_HEIGHT, local_scene_rect.height() + 2 * pad + self.HEADER_HEIGHT),
            )
            new_rect = self._rect.united(desired_rect)
            if new_rect == self._rect:
                return
            self._set_rect(new_rect)
            self._manual_rect = QRectF(self._rect)
            return


        rects = self.all_member_scene_rects()
        try:
            rects.append(QRectF(scene_rect))
        except Exception:
            return
        if not rects:
            return
        try:
            union = rects[0]
            for r in rects[1:]:
                union = union.united(r)
        except Exception:
            return
        if union.isEmpty():
            return
        try:
            local_union = self.mapRectFromScene(union)
        except Exception:
            return
        new_rect = QRectF(
            local_union.left() - pad,
            local_union.top() - pad - self.HEADER_HEIGHT,
            max(self.MIN_WIDTH, local_union.width() + 2 * pad),
            max(self.MIN_HEIGHT, local_union.height() + 2 * pad + self.HEADER_HEIGHT),
        )
        self._set_rect(new_rect)

    def _set_rect(self, new_rect):
        new_rect = QRectF(
            new_rect.left(),
            new_rect.top(),
            max(self.MIN_WIDTH, new_rect.width()),
            max(self.MIN_HEIGHT, new_rect.height()),
        )
        if new_rect == self._rect:
            return
        self.prepareGeometryChange()
        self._rect = new_rect
        self.update()




    def paint(self, painter, option, widget):
        from mainapp.ui import current_theme
        t = current_theme()
        r = self._rect
        radius = self.RADIUS

        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        is_dark = (t.name == 'dark')
        fill_alpha = 30 if is_dark else 22
        border_alpha = 240 if self.isSelected() else 170
        border_width = 2 if self.isSelected() else 1

        fill = QColor(self.color)
        fill.setAlpha(fill_alpha)
        painter.setBrush(QBrush(fill))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r, radius, radius)

        border = QColor(self.color)
        border.setAlpha(border_alpha)
        pen = QPen(border, border_width)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

        header_rect = self._header_rect()
        hc = QColor(self.color)
        hc.setAlpha(220 if not is_dark else 200)
        painter.setBrush(QBrush(hc))
        painter.setPen(Qt.NoPen)
        hp_path = self._header_path(header_rect, radius)
        painter.drawPath(hp_path)

        text_col = pick_contrast_text(hc)
        title_font = QFont()
        title_font.setPointSize(11)
        title_font.setBold(True)
        painter.setFont(title_font)
        title_x = r.left() + 10
        title_w = r.width() - 10 - self.ARROW_HIT_WIDTH - 60
        dot_count = len(getattr(self, '_collapsed_port_anchors', []) or []) if self._collapsed else 0
        if dot_count > 0:
            title_w -= dot_count * 12 + 8
        title_w = max(20, title_w)
        title_rect = QRectF(title_x, r.top(), title_w, self.HEADER_HEIGHT)
        painter.setPen(QPen(text_col, 1))
        elided_name = self._elide_text(painter, self.name, title_rect.width())
        painter.drawText(title_rect, int(Qt.AlignVCenter | Qt.AlignLeft), elided_name)

        if self.group_id:
            id_font = QFont()
            id_font.setPointSize(7)
            painter.setFont(id_font)
            id_col = QColor(text_col)
            id_col.setAlpha(190)
            painter.setPen(QPen(id_col, 1))
            id_rect = QRectF(r.right() - 60 - self.ARROW_HIT_WIDTH, r.top(),
                              50, self.HEADER_HEIGHT)
            painter.drawText(id_rect, int(Qt.AlignVCenter | Qt.AlignRight), '#' + self.group_id)

        if self._collapsed:
            self._draw_collapsed_port_dots(painter, text_col)

        self._draw_collapse_arrow(painter, text_col)

        if self._drag_drop_highlight:
            hl = QColor(self.color)
            hl.setAlpha(110)
            painter.setBrush(QBrush(hl))
            painter.setPen(QPen(QColor(self.color), 2))
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)

    def _header_path(self, header_rect, radius):
        path = QPainterPath()
        rr = min(radius, header_rect.height() * 0.5)
        if rr < 0.1:
            rr = 0.1
        path.moveTo(header_rect.left(), header_rect.bottom())
        path.lineTo(header_rect.left(), header_rect.top() + rr)
        path.quadTo(header_rect.left(), header_rect.top(),
                    header_rect.left() + rr, header_rect.top())
        path.lineTo(header_rect.right() - rr, header_rect.top())
        path.quadTo(header_rect.right(), header_rect.top(),
                    header_rect.right(), header_rect.top() + rr)
        path.lineTo(header_rect.right(), header_rect.bottom())
        path.closeSubpath()
        return path




    def _arrow_hit_rect(self):
        
        return QRectF(
            self._rect.right() - self.ARROW_HIT_WIDTH,
            self._rect.top(),
            self.ARROW_HIT_WIDTH,
            self.HEADER_HEIGHT,
        )

    def _draw_collapse_arrow(self, painter, text_col):
        
        hit = self._arrow_hit_rect()
        cx = (hit.left() + hit.right()) / 2.0
        cy = (hit.top() + hit.bottom()) / 2.0

        pen = QPen(QColor(text_col), 1.6)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        s = min(hit.width(), hit.height()) * 0.28
        path = QPainterPath()
        if self._collapsed:
            path.moveTo(cx - s * 0.5, cy - s)
            path.lineTo(cx + s * 0.5, cy)
            path.lineTo(cx - s * 0.5, cy + s)
        else:
            path.moveTo(cx - s, cy - s * 0.5)
            path.lineTo(cx, cy + s * 0.5)
            path.lineTo(cx + s, cy - s * 0.5)
        painter.drawPath(path)

    def _collapsed_anchor_scene_pos(self, idx, total):
        







        title_font = QFont()
        title_font.setPointSize(11)
        title_font.setBold(True)
        fm = QFontMetrics(title_font)



        available_w = self._rect.width() - 10 - self.ARROW_HIT_WIDTH - 60.0
        if total > 0:
            available_w -= total * 12.0 + 8.0
        available_w = max(20.0, available_w)


        elided_name = fm.elidedText(self.name or "", Qt.ElideRight, int(available_w))
        name_w = fm.horizontalAdvance(elided_name)


        gap = 8.0
        cur_left = self._rect.left() + 10.0 + name_w + gap
        cur_y = self._rect.top() + self.HEADER_HEIGHT * 0.5
        cur_cx = cur_left + idx * 12.0 + 12.0 * 0.5


        return QPointF(float(self.pos().x()) + cur_cx,
                       float(self.pos().y()) + cur_y)

    def _draw_collapsed_port_dots(self, painter, header_text_col):
        





        anchors = getattr(self, '_collapsed_port_anchors', []) or []
        if not anchors:
            return
        from mainapp.ui import current_theme
        try:
            t = current_theme()
            border_col = QColor(t.port_border) if hasattr(t, 'port_border') else QColor('#ffffff')
        except Exception:
            border_col = QColor('#ffffff')
        dot_radius = 4.5
        pen_w = 1.4
        for port, idx, color in anchors:

            scene_pt = self._collapsed_anchor_scene_pos(idx, len(anchors))
            cx = scene_pt.x() - float(self.pos().x())
            cy = scene_pt.y() - float(self.pos().y())
            try:
                col = QColor(color) if color is not None else QColor('#3B82F6')
            except Exception:
                col = QColor('#3B82F6')
            if not col.isValid():
                col = QColor('#3B82F6')

            bg = QColor(self.color)
            border = QColor(bg)
            try:
                border = pick_contrast_text(bg)
            except Exception:
                pass
            painter.setPen(QPen(border, pen_w))
            painter.setBrush(QBrush(col))



            r = dot_radius
            painter.drawEllipse(QRectF(cx - r, cy - r, r * 2.0, r * 2.0))

    def toggle_collapsed(self):
        if self._collapsed:
            self._collapsed = False
            if self._expanded_rect is not None:
                self._set_rect(QRectF(self._expanded_rect))
            self._expanded_rect = None
            self._set_members_visible(True)

            self._clear_collapsed_reroute()
        else:
            self._collapsed = True

            self._expanded_rect = QRectF(self._rect)
            collapsed_rect = QRectF(
                self._rect.left(),
                self._rect.top(),
                self._rect.width(),
                self._collapsed_height,
            )
            self._set_rect(collapsed_rect)
            self._set_members_visible(False)

            self._apply_collapsed_reroute()
        self.update()

    def is_collapsed(self):
        return bool(self._collapsed)

    def _set_members_visible(self, visible):
        
        s = self.scene_ref
        if s is None:
            return
        for nid in list(self.child_node_ids):
            n = s.nodes.get(nid) if hasattr(s, 'nodes') else None
            if n is not None:
                try:
                    n.setVisible(bool(visible))
                except Exception:
                    pass
        for gid in list(self.child_group_ids):
            g = s.groups.get(gid) if hasattr(s, 'groups') else None
            if g is not None:
                try:
                    g.setVisible(bool(visible))
                except Exception:
                    pass




    def _all_descendant_node_ids(self):
        
        result = set(self.child_node_ids)
        s = self.scene_ref
        if s is None:
            return result
        for gid in list(self.child_group_ids):
            g = s.groups.get(gid) if hasattr(s, 'groups') else None
            if g is not None and hasattr(g, '_all_descendant_node_ids'):
                try:
                    result.update(g._all_descendant_node_ids())
                except Exception:
                    pass
        return result

    def _get_collapsed_anchor_pos(self, port):
        






        try:
            header_w = float(self._rect.width())
            header_y = float(self.pos().y())
            port_type = getattr(port, 'port_type', None)
            if port_type == 'input':
                x = float(self.pos().x()) + header_w * 0.28
            elif port_type == 'output':
                x = float(self.pos().x()) + header_w * 0.72
            else:
                x = float(self.pos().x()) + header_w * 0.5
            return QPointF(x, header_y)
        except Exception:
            try:
                return QPointF(self.pos().x() + self._rect.width() * 0.5, self.pos().y())
            except Exception:
                return QPointF(0.0, 0.0)

    def _apply_collapsed_reroute(self):
        





        s = self.scene_ref
        if s is None:
            return
        inside_ids = self._all_descendant_node_ids()
        overrides = []
        hidden = []
        seen_edges = set()

        port_external_edges = {}

        for nid in list(inside_ids):
            n = s.nodes.get(int(nid))
            if n is None:
                continue
            port_lists = []
            try:
                port_lists.append(getattr(n, 'inputs', []) or [])
            except Exception:
                pass
            try:
                port_lists.append(getattr(n, 'outputs', []) or [])
            except Exception:
                pass
            for plist in port_lists:
                for entry in plist:
                    try:
                        if isinstance(entry, tuple) and len(entry) >= 2:
                            p = entry[1]
                        else:
                            p = entry
                    except Exception:
                        continue
                    if p is None:
                        continue
                    for e in list(getattr(p, 'edges', []) or []):
                        if e is None or id(e) in seen_edges:
                            continue
                        seen_edges.add(id(e))
                        try:
                            other_port = e.end_port if e.start_port is p else e.start_port
                        except Exception:
                            other_port = None
                        other_node = getattr(other_port, 'node', None) if other_port is not None else None
                        other_in = (
                            other_node is not None
                            and int(getattr(other_node, 'node_id', -1)) in inside_ids
                        )
                        if other_in:
                            try:
                                e.setVisible(False)
                            except Exception:
                                pass
                            hidden.append(e)
                        else:
                            port_external_edges.setdefault(p, []).append(e)
                            overrides.append((e, p))




        dot_pitch = 12.0
        right_reserved = float(self.ARROW_HIT_WIDTH) + 60.0

        available_w = max(0.0, float(self._rect.width()) - 10.0 - right_reserved)

        max_dots = max(0, int((available_w - 30.0) // dot_pitch))




        port_representative = {}
        for p, edges in port_external_edges.items():
            xs, ys = [], []
            for e in edges:
                try:
                    other = e.end_port if e.start_port is p else e.start_port
                except Exception:
                    other = None
                if other is None:
                    continue
                try:
                    sp = other.scenePos()
                    xs.append(float(sp.x()))
                    ys.append(float(sp.y()))
                except Exception:
                    pass
            if xs:
                rep_x = sum(xs) / len(xs)
                rep_y = sum(ys) / len(ys) if ys else 0.0
            else:

                try:
                    sp = p.scenePos()
                    rep_x = float(sp.x())
                    rep_y = float(sp.y())
                except Exception:
                    rep_x, rep_y = 0.0, 0.0
            port_representative[p] = (rep_x, rep_y)

        def _port_sort_key(p):
            





            rep_x, rep_y = port_representative.get(p, (0.0, 0.0))
            return (
                0 if getattr(p, 'port_type', None) == 'input' else 1,
                rep_x,
                rep_y,
                id(p),
            )

        sorted_ports = sorted(
            port_external_edges.keys(),
            key=_port_sort_key,
        )
        if len(sorted_ports) > max_dots:
            sorted_ports = sorted_ports[:max_dots]

        n = len(sorted_ports)
        anchors = []
        for idx, p in enumerate(sorted_ports):





            def _make_fn(g, idx, total):
                def _fn(_port=None):
                    return g._collapsed_anchor_scene_pos(idx, total)
                return _fn
            anchor_fn = _make_fn(self, idx, n)
            for e in port_external_edges.get(p, []):
                try:
                    if hasattr(e, 'set_port_pos_override'):
                        e.set_port_pos_override(p, anchor_fn)
                except Exception:
                    pass
            anchors.append((p, idx, self._get_port_color(p)))

        self._collapsed_port_anchors = anchors
        self._rerouted_overrides = overrides
        self._hidden_edges = hidden

    def _get_port_color(self, port):
        
        try:
            c = getattr(port, '_color_base', None)
            if c is not None:
                return QColor(c)
        except Exception:
            pass
        try:
            from mainapp.ui import current_theme, _semantic_color
            t = current_theme()
            sem = _semantic_color(getattr(port, 'name', None))
            if sem is not None:
                return QColor(sem)
            if getattr(port, 'port_type', None) == 'input':
                return QColor(t.input_port_fill)
            return QColor(t.output_port_fill)
        except Exception:
            return QColor('#3B82F6')

    def _clear_collapsed_reroute(self):
        
        for e, p in list(getattr(self, '_rerouted_overrides', []) or []):
            try:
                if e is not None and p is not None and hasattr(e, 'set_port_pos_override'):
                    e.set_port_pos_override(p, None)
            except Exception:
                pass
        for e in list(getattr(self, '_hidden_edges', []) or []):
            try:
                if e is not None:
                    e.setVisible(True)
            except Exception:
                pass
        self._rerouted_overrides = []
        self._hidden_edges = []
        self._collapsed_port_anchors = []

    def _elide_text(self, painter, text, max_width):
        if not text:
            return ""
        try:
            fm = painter.fontMetrics()
        except Exception:
            return text
        try:
            return fm.elidedText(text, Qt.ElideRight, int(max_width))
        except Exception:
            return text




    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        local_pos = event.pos()

        if self._is_in_header(local_pos) and self._arrow_hit_rect().contains(local_pos):
            self.toggle_collapsed()
            try:
                event.accept()
            except Exception:
                pass
            return
        handle = self._hit_resize_zone(local_pos)
        if handle >= 0:
            self._resize_handle_index = handle
            self._drag_start_pos = event.scenePos()
            self._drag_start_rect = QRectF(self._rect)
            self.is_resizing = True
            try:
                event.accept()
            except Exception:
                pass
            return
        if self._is_in_header(local_pos):
            s = self.scene()
            if s is not None:
                try:
                    self._group_drag_init(s)
                except Exception:
                    pass
            self._drag_start_pos = event.scenePos()



            self._drag_press_group_pos = QPointF(self.pos())
            try:
                self.setCursor(Qt.ClosedHandCursor)
            except Exception:
                pass
            try:
                if not self.isSelected():
                    self.setSelected(True)
                event.accept()
            except Exception:
                pass
            return
        return super().mousePressEvent(event)

    def _group_drag_init(self, scene):
        
        scene._group_drag_target = self
        origins = {}
        for nid in list(self.child_node_ids):
            n = scene.nodes.get(nid)
            if n is not None:
                origins[id(n)] = n.scenePos()
        for gid in list(self.child_group_ids):
            g = scene.groups.get(gid) if hasattr(scene, 'groups') else None
            if g is not None:
                origins[id(g)] = g.scenePos()
        scene._group_drag_origins = origins

    def mouseMoveEvent(self, event):
        if self.is_resizing and self._resize_handle_index >= 0:
            try:
                self._apply_resize(event.scenePos())
                event.accept()
            except Exception:
                pass
            return
        if self._drag_start_pos is not None:
            try:
                s = self.scene()
                if s is not None and getattr(s, '_group_drag_target', None) is self:

                    total_delta = event.scenePos() - self._drag_start_pos
                    self.setPos(self._drag_press_group_pos + total_delta)
                    self._apply_drag_to_members(s, total_delta)

                else:
                    delta = event.scenePos() - self._drag_start_pos
                    self.setPos(self.pos() + delta)
                    self._drag_start_pos = event.scenePos()
                event.accept()
            except Exception:
                pass
            return
        return super().mouseMoveEvent(event)

    def _apply_drag_to_members(self, scene, delta):
        origins = getattr(scene, '_group_drag_origins', {}) or {}
        moved_groups = set()
        for nid in list(self.child_node_ids):
            n = scene.nodes.get(nid)
            if n is None:
                continue
            base = origins.get(id(n))
            if base is None:
                base = n.scenePos()
            try:
                n.setPos(base + delta)
            except Exception:
                pass
        for gid in list(self.child_group_ids):
            g = scene.groups.get(gid) if hasattr(scene, 'groups') else None
            if g is None or gid in moved_groups:
                continue
            base = origins.get(id(g))
            if base is None:
                base = g.scenePos()
            try:
                g.setPos(base + delta)
            except Exception:
                pass
            moved_groups.add(gid)

    def _apply_resize(self, scene_pos):
        if self._drag_start_rect is None:
            return
        local = self.mapFromScene(scene_pos)
        start = self._drag_start_rect
        new = QRectF(start)
        idx = self._resize_handle_index
        min_w = self.MIN_WIDTH
        min_h = self.MIN_HEIGHT
        pad = self._current_padding()

        member_min_left, member_max_right, member_min_top, member_max_bottom = self._member_local_bounds()







        if idx in (0, 6, 7):
            target = local.x()
            if member_min_left is not None and target > start.left():
                target = min(target, member_min_left - pad)
            new.setLeft(min(start.right() - min_w, target))
        if idx in (2, 3, 4):
            target = local.x()
            if member_max_right is not None and target < start.right():
                target = max(target, member_max_right + pad)
            new.setRight(max(start.left() + min_w, target))
        if idx in (0, 1, 2):
            target = local.y()
            if member_min_top is not None and target > start.top():
                target = min(target, member_min_top - pad - self.HEADER_HEIGHT)
            new.setTop(min(start.bottom() - min_h, target))
        if idx in (4, 5, 6):
            target = local.y()
            if member_max_bottom is not None and target < start.bottom():
                target = max(target, member_max_bottom + pad)
            new.setBottom(max(start.top() + min_h, target))
        self._set_rect(new)
        self._manual_rect = QRectF(self._rect)



    def _member_local_bounds(self):
        


        s = self.scene()
        if s is None:
            return (None, None, None, None)
        min_left = None
        max_right = None
        min_top = None
        max_bottom = None
        for nid in list(self.child_node_ids):
            n = s.nodes.get(nid)
            if n is None:
                continue
            try:
                local_rect = self.mapRectFromScene(n.sceneBoundingRect())
            except Exception:
                continue
            if min_left is None or local_rect.left() < min_left:
                min_left = local_rect.left()
            if max_right is None or local_rect.right() > max_right:
                max_right = local_rect.right()
            if min_top is None or local_rect.top() < min_top:
                min_top = local_rect.top()
            if max_bottom is None or local_rect.bottom() > max_bottom:
                max_bottom = local_rect.bottom()
        for gid in list(self.child_group_ids):
            g = s.groups.get(gid) if hasattr(s, 'groups') else None
            if g is None:
                continue
            try:
                local_rect = self.mapRectFromScene(g.mapRectToScene(g._rect))
            except Exception:
                continue
            if min_left is None or local_rect.left() < min_left:
                min_left = local_rect.left()
            if max_right is None or local_rect.right() > max_right:
                max_right = local_rect.right()
            if min_top is None or local_rect.top() < min_top:
                min_top = local_rect.top()
            if max_bottom is None or local_rect.bottom() > max_bottom:
                max_bottom = local_rect.bottom()
        return (min_left, max_right, min_top, max_bottom)

    def _inner_contain_rect(self):
        

        pad = self._current_padding()
        return self._rect.adjusted(
            pad,
            pad + self.HEADER_HEIGHT,
            -pad,
            -pad,
        )

    def _clamp_members_into_rect(self):
        
        s = self.scene()
        if s is None:
            return
        r = self._inner_contain_rect()
        for nid in list(self.child_node_ids):
            n = s.nodes.get(nid)
            if n is None:
                continue
            try:
                local = self.mapRectFromScene(n.sceneBoundingRect())
            except Exception:
                continue
            dx = dy = 0.0
            if local.right() > r.right():
                dx = r.right() - local.right()
            elif local.left() < r.left():
                dx = r.left() - local.left()
            if local.bottom() > r.bottom():
                dy = r.bottom() - local.bottom()
            elif local.top() < r.top():
                dy = r.top() - local.top()
            if dx or dy:
                try:
                    n.setPos(n.pos() + QPointF(dx, dy))
                except Exception:
                    pass
        for gid in list(self.child_group_ids):
            g = s.groups.get(gid) if hasattr(s, 'groups') else None
            if g is None:
                continue
            try:
                local = self.mapRectFromScene(g.mapRectToScene(g._rect))
            except Exception:
                continue
            dx = dy = 0.0
            if local.right() > r.right():
                dx = r.right() - local.right()
            elif local.left() < r.left():
                dx = r.left() - local.left()
            if local.bottom() > r.bottom():
                dy = r.bottom() - local.bottom()
            elif local.top() < r.top():
                dy = r.top() - local.top()
            if dx or dy:
                try:
                    g.setPos(g.pos() + QPointF(dx, dy))
                except Exception:
                    pass

    def _all_members_within_rect(self):
        
        s = self.scene()
        if s is None:
            return True
        r = self._inner_contain_rect()
        for nid in list(self.child_node_ids):
            n = s.nodes.get(nid)
            if n is None:
                continue
            try:
                local = self.mapRectFromScene(n.sceneBoundingRect())
            except Exception:
                continue
            if not r.contains(local):
                return False
        for gid in list(self.child_group_ids):
            g = s.groups.get(gid) if hasattr(s, 'groups') else None
            if g is None:
                continue
            try:
                local = self.mapRectFromScene(g.mapRectToScene(g._rect))
            except Exception:
                continue
            if not r.contains(local):
                return False
        return True

    def mouseReleaseEvent(self, event):
        was_resizing = self.is_resizing
        was_dragging = self._drag_start_pos is not None
        self.is_resizing = False
        self._resize_handle_index = -1
        self._drag_start_pos = None
        self._drag_start_rect = None
        s = self.scene()
        if s is not None:
            try:
                if getattr(s, '_group_drag_target', None) is self:
                    s._group_drag_target = None
                    s._group_drag_origins = {}
            except Exception:
                pass
            try:
                if hasattr(s, '_dirty_callback') and s._dirty_callback:
                    s._dirty_callback()
            except Exception:
                pass
        try:
            self.unsetCursor()
        except Exception:
            pass
        if was_dragging or was_resizing:
            try:
                event.accept()
            except Exception:
                pass
            if was_resizing:




                if not self._all_members_within_rect():
                    self._recompute_bounds()
            else:


                self._recompute_bounds()
            return
        return super().mouseReleaseEvent(event)




    def hoverEnterEvent(self, event):
        self.hovered = True
        s = self.scene()
        if s is not None and hasattr(s, '_hovered_groups'):
            try:
                s._hovered_groups.add(self)
            except Exception:
                pass
        self.update()

    def hoverLeaveEvent(self, event):
        self.hovered = False
        self.unsetCursor()
        s = self.scene()
        if s is not None and hasattr(s, '_hovered_groups'):
            try:
                s._hovered_groups.discard(self)
            except Exception:
                pass
        self.update()

    def hoverMoveEvent(self, event):
        local = event.pos()
        handle = self._hit_resize_zone(local)
        if handle in (0, 4):
            self.setCursor(Qt.SizeFDiagCursor)
        elif handle in (2, 6):
            self.setCursor(Qt.SizeBDiagCursor)
        elif handle in (1, 5):
            self.setCursor(Qt.SizeVerCursor)
        elif handle in (3, 7):
            self.setCursor(Qt.SizeHorCursor)
        elif self._rect.contains(local):



            self.unsetCursor()
        else:
            self.unsetCursor()




    def set_color(self, color):
        try:
            c = QColor(color)
        except Exception:
            return
        self.color = c
        self._is_default_color = self._check_is_default_color(c)
        self.update()
        try:
            s = self.scene()
            if s is not None and hasattr(s, '_dirty_callback') and s._dirty_callback:
                s._dirty_callback()
        except Exception:
            pass

    @staticmethod
    def _check_is_default_color(c):
        
        try:
            from mainapp.ui import current_theme
            try:
                if c.rgb() == current_theme().selection_border.rgb():
                    return True
            except Exception:
                pass
            try:
                from mainapp.ui import THEME_DARK, THEME_LIGHT
                if c.rgb() == THEME_DARK.selection_border.rgb():
                    return True
                if c.rgb() == THEME_LIGHT.selection_border.rgb():
                    return True
            except Exception:
                pass
        except Exception:
            pass
        return False

    def set_name(self, name):
        self.name = str(name or self.name or L('grp_default_name'))
        self.update()
        try:
            s = self.scene()
            if s is not None and hasattr(s, '_dirty_callback') and s._dirty_callback:
                s._dirty_callback()
        except Exception:
            pass

    def begin_rename(self, parent_widget=None):
        if self._renaming_active:
            return
        self._renaming_active = True
        try:
            vw = parent_widget
            if vw is None and self.scene() is not None:
                views = self.scene().views()
                vw = views[0] if views else None
            val, ok = "", False
            try:
                from mainapp.zujian.dialog_behavior import ask_rename
                val, ok = ask_rename(vw, L('grp_rename_title'), L('dlg_rename_label'), text=self.name)
            except Exception:
                pass
            if ok:
                self.set_name(val)
        finally:
            self._renaming_active = False

    def set_low_detail(self, on):
        on = bool(on)
        if self._low_detail == on:
            return
        self._low_detail = on
        self.update()

    def nudge(self, dx, dy):
        try:
            self.setPos(self.pos() + QPointF(float(dx), float(dy)))
        except Exception:
            pass

    def _fit_to_members_once(self):
        










        if self._collapsed:
            return
        rects = self.all_member_scene_rects()
        if not rects:
            new_rect = QRectF(0, 0, self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)
        else:
            try:
                union = rects[0]
                for r in rects[1:]:
                    union = union.united(r)
            except Exception:
                return
            if union.isEmpty():
                new_rect = QRectF(0, 0, self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)
            else:
                try:
                    local_union = self.mapRectFromScene(union)
                except Exception:
                    return
                pad = self._current_padding()
                new_rect = QRectF(
                    local_union.left() - pad,
                    local_union.top() - pad - self.HEADER_HEIGHT,
                    max(self.MIN_WIDTH, local_union.width() + 2 * pad),
                    max(self.MIN_HEIGHT, local_union.height() + 2 * pad + self.HEADER_HEIGHT),
                )
        try:
            new_pos = QPointF(
                float(self.pos().x()) + float(new_rect.left()),
                float(self.pos().y()) + float(new_rect.top()),
            )
        except Exception:
            new_pos = self.pos()



        self._manual_rect = None
        self._set_rect(QRectF(new_rect))
        try:
            self.setPos(new_pos)
        except Exception:
            pass


        self._rect = QRectF(0, 0, self._rect.width(), self._rect.height())


        self._manual_rect = QRectF(self._rect)
        try:
            self._expanded_rect = QRectF(self._rect)
        except Exception:
            pass
        if self._collapsed:

            self.update()
        else:
            self.update()
        try:
            s = self.scene()
            if s is not None and hasattr(s, '_dirty_callback') and s._dirty_callback:
                s._dirty_callback()
        except Exception:
            pass

    def set_menu_hover_highlight(self, on):
        on = bool(on)
        if self._menu_hover_highlight == on:
            return
        self._menu_hover_highlight = on
        self.update()

    def set_drag_drop_highlight(self, on):
        on = bool(on)
        if self._drag_drop_highlight == on:
            return
        self._drag_drop_highlight = on
        self.update()

    def _animate_node_into_group(self, node, scene):
        





        if node is None or scene is None or node.scene() is None:
            return
        try:
            nid = int(node.node_id)
        except Exception:
            return
        if nid in self.child_node_ids:
            return
        start = QPointF(node.pos())
        gr_top_y = self.pos().y() + self.HEADER_HEIGHT + 6
        gr_left_x = self.pos().x() + self.PADDING
        gr_right_x = self.pos().x() + self._rect.width() - self.PADDING
        node_w = 120.0
        try:
            node_w = float(getattr(node, 'WIDTH', 120) or 120)
        except Exception:
            pass
        target_x = max(gr_left_x, min((gr_left_x + gr_right_x) / 2.0 - node_w / 2.0, gr_right_x - node_w))
        target = QPointF(target_x, gr_top_y)
        duration_ms = 360
        interval_ms = 16
        steps = max(1, duration_ms // interval_ms)
        step = [0]
        def _tick():
            step[0] += 1
            t = min(1.0, step[0] / steps)
            eased = 1.0 - (1.0 - t) ** 3
            x = start.x() + (target.x() - start.x()) * eased
            y = start.y() + (target.y() - start.y()) * eased
            try:
                node.setPos(QPointF(x, y))
            except Exception:
                pass
            if step[0] >= steps:
                try:
                    timer.stop()
                except Exception:
                    pass
                try:
                    scene.add_node_to_group(nid, self.group_id)
                except Exception:
                    pass
        timer = QTimer()
        timer.setInterval(interval_ms)
        timer.timeout.connect(_tick)
        timer.start()
        try:
            self._node_enter_timer = timer
        except Exception:
            pass
        return timer




    def contextMenuEvent(self, event):
        from mainapp.ui import NodeItem
        s = self.scene_ref
        if s is None:
            return
        vw = None
        try:
            vw = s.views()[0] if hasattr(s, 'views') and len(s.views()) > 0 else None
        except Exception:
            vw = None
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        try:
            for it in list(s.selectedItems()):
                it.setSelected(False)
        except Exception:
            pass
        try:
            self.setSelected(True)
        except Exception:
            pass

        a_rename = QAction(L('grp_rename').format(hk=_x32b9('热键重命名', 'F2')), m)
        a_rename.triggered.connect(lambda: self.begin_rename(vw))
        m.addAction(a_rename)

        color_menu = m.addMenu(L('grp_change_color'))
        try:
            from mainapp.ui import current_theme as _ct
            sel = _ct().selection_border
        except Exception:
            sel = QColor('#3B82F6')
        palette = [
            (L('grp_color_blue'), sel),
            (L('grp_color_green'), QColor('#10B981')),
            (L('grp_color_orange'), QColor('#F59E0B')),
            (L('grp_color_red'), QColor('#EF4444')),
            (L('grp_color_purple'), QColor('#8B5CF6')),
            (L('grp_color_pink'), QColor('#EC4899')),
            (L('grp_color_cyan'), QColor('#06B6D4')),
            (L('grp_color_gray'), QColor('#6B7280')),
        ]
        for label, col in palette:
            a = QAction(label, color_menu)
            a.triggered.connect(lambda checked, c=col: self.set_color(c))
            color_menu.addAction(a)







        a_fit = QAction(L('grp_fit'), m)
        a_fit.setToolTip(L('grp_fit_tip'))
        a_fit.triggered.connect(self._fit_to_members_once)
        m.addAction(a_fit)

        add_menu = m.addMenu(L('grp_add_cards'))
        has_candidates = False
        try:
            for n in list(s.nodes.values()):
                if n.node_id in self.child_node_ids:
                    continue
                name = getattr(getattr(n, 'spec', None), 'name', '?')
                cid = str(getattr(n, 'card_id', "") or "")
                a = QAction(f"➕ {lspec(str(name))} ({cid})", add_menu)
                a.triggered.connect(lambda checked, nid=n.node_id: self._animate_node_into_group(s.nodes.get(nid), s))
                add_menu.addAction(a)
                has_candidates = True
        except Exception:
            pass
        if not has_candidates:
            a_empty = QAction(L('grp_nothing_add'), add_menu)
            a_empty.setEnabled(False)
            add_menu.addAction(a_empty)

        m.addSeparator()
        a_collapse = QAction(L('grp_collapse') if not self._collapsed else L('grp_expand'), m)
        a_collapse.triggered.connect(self.toggle_collapsed)
        m.addAction(a_collapse)

        a_ungroup = QAction(L('grp_ungroup').format(hk=_x32b9('热键解组', 'Ctrl+Shift+G')), m)
        a_ungroup.triggered.connect(lambda: s.ungroup(self.group_id))
        m.addAction(a_ungroup)

        a_del = QAction(L('grp_delete'), m)
        a_del.triggered.connect(lambda: self._confirm_and_delete_cascade(s, vw))
        m.addAction(a_del)

        try:
            from PySide6.QtGui import QCursor
            m.exec(QCursor.pos())
        except Exception:
            try:
                m.exec(event.screenPos())
            except Exception:
                pass

    def _confirm_and_delete_cascade(self, scene, view):
        n = len(self.child_node_ids)
        msg = L('grp_delete_msg').format(name=self.name, count=n)
        try:
            from PySide6.QtWidgets import QMessageBox
            r = QMessageBox.question(view, L('grp_delete_title'), msg,
                                     QMessageBox.Yes | QMessageBox.No,
                                     QMessageBox.No)
            if r != QMessageBox.Yes:
                return
        except Exception:
            pass
        try:
            scene.delete_group_cascade(self.group_id)
        except Exception:
            pass




    def serialize(self):
        rect = self._manual_rect if self._manual_rect is not None else self._rect
        return {
            'id': self.group_id,
            'name': self.name,
            'color': self.color.name(QColor.HexArgb),
            'child_node_ids': sorted(int(x) for x in self.child_node_ids),
            'child_group_ids': sorted(str(x) for x in self.child_group_ids),
            'parent_group_id': self.parent_group_id,
            'manual_rect': (
                [rect.x(), rect.y(), rect.width(), rect.height()]
                if rect is not None else None
            ),
            'workflow': self.workflow_name,
            'x': self.pos().x(),
            'y': self.pos().y(),
            'is_default_color': bool(getattr(self, '_is_default_color', False)),
            'collapsed': bool(self._collapsed),
        }
