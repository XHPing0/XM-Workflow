"""卡片本体、绘制、鼠标交互和运行高亮。"""
import time
from PySide6.QtCore import QByteArray, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QGraphicsItem, QGraphicsSimpleTextItem
from mainapp.zujian.lang_table import spec_display_title as lspec_disp
from .node_menu import NodeMenu
from .node_ports import NodePorts
from .node_rows import NodeRows
from .rows import AnnotationPopup, MemberRowItem
from .theme import _afd, _resolve_ui_font_family, _x3ee0, _x430b, current_theme


class NodeItem(NodeMenu, NodePorts, NodeRows, QGraphicsItem):
    __module__ = "mainapp.ui"
    CONTENT_TOP_GAP = 16

    PORTS_TOP_GAP = 22

    BOTTOM_PADDING = 10

    DEFAULT_WIDTH = 155

    RECOGNITION_WIDTH = 235

    NARROW_WIDTH = 158

    ACTION_WIDTH = 200

    COMPACT_ACTION_WIDTH = 176

    WIDE_NODE_NAMES = {_afd('12gSh4TC'), _afd('2XIsh67F')}

    NARROW_NODE_NAMES = {_afd('1UM5h5XW'), _afd('1WggiqvV'), _afd('1Gs7iqnm')}

    ACTION_NODE_NAMES = {_afd('1UgohZ3N'), _afd('f5DE'), _afd('2XEKip34'), _afd('1VwOh5jc'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('12Atha/V'), _afd('1W4Dh5z8')}

    COMPACT_ACTION_NODE_NAMES = {_afd('f5DE'), _afd('2Uc4hY/S'), _afd('2W82hLTN')}

    def __init__(self, node_id, spec):
        super().__init__()
        self.node_id = node_id
        self.spec = spec
        self.width = int(self.DEFAULT_WIDTH)
        try:
            nm = getattr(spec, _afd('XrL7Bw=='), None)
            if nm in self.COMPACT_ACTION_NODE_NAMES:
                self.width = int(self.COMPACT_ACTION_WIDTH)
            elif nm in self.NARROW_NODE_NAMES:
                self.width = int(self.NARROW_WIDTH)
            elif nm in self.ACTION_NODE_NAMES:
                self.width = int(self.ACTION_WIDTH)
            elif nm in self.WIDE_NODE_NAMES:
                self.width = int(self.RECOGNITION_WIDTH)
        except Exception:
            pass
        self.header_height = 20
        self.margin = 6
        self.port_spacing = 16
        self.params = dict(spec.params)
        self.inputs = []
        self.outputs = []
        self.workflow_name = None
        self.card_id = None
        self._display_name = spec.name
        self._annotation = ""
        self._anno_popup = None
        self._last_hover_global = None
        self._suppress_annotation = False
        self.hovered = False
        self.hover_phase = 0.0
        self.pulse_active = False
        self.branch_id = 0
        self.sub_branch_id = 0
        self.third_branch_id = 0
        self.fourth_branch_id = 0
        self.order_index = 0
        try:
            _title_font = QFont(_resolve_ui_font_family())
            _title_font.setPointSize(10)
            _title_font.setBold(True)
            try:
                _title_font.setWeight(QFont.Bold)
            except Exception:
                pass
            try:
                _title_font.setStyleStrategy(QFont.PreferMatch)
            except Exception:
                pass
        except Exception:
            _title_font = None
        self.title_item = QGraphicsSimpleTextItem(self.effective_title(), self)
        if _title_font is not None:
            try:
                self.title_item.setFont(_title_font)
                self.title_item.update()
            except Exception:
                pass
        try:
            br = self.title_item.boundingRect()
            header_h = float(self.margin + self.header_height)

            title_y = 1.5 + (header_h - float(br.height())) * 0.5
            self.title_item.setPos(self.margin + 24, title_y)
        except Exception:
            self.title_item.setPos(self.margin + 6, self.margin + 4)
        try:
            self.title_item.setAcceptedMouseButtons(Qt.NoButton)
            self.title_item.setFlag(QGraphicsItem.ItemIsSelectable, False)
            self.title_item.setFlag(QGraphicsItem.ItemIsMovable, False)
            self.title_item.setZValue(-0.5)
        except Exception:
            pass
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges)
        self.setZValue(0)
        self.setAcceptHoverEvents(True)
        self.setCacheMode(QGraphicsItem.DeviceCoordinateCache)
        self._custom_drag = True
        try:
            self.setHandlesChildEvents(False)
        except Exception:
            pass
        self._comp_height = 0
        self._controls_h = 8
        self._dec_true_label = None
        self._dec_false_label = None
        self._dec_true_proxy = None
        self._dec_false_proxy = None
        self._dec_true_combo = None
        self._dec_false_combo = None
        self._dec_true_arrow = None
        self._dec_false_arrow = None
        self._drag_start_scene_pos = None
        self._drag_start_item_pos = None
        try:
            self.setFlag(QGraphicsItem.ItemIsMovable, False)
        except Exception:
            pass
        self.composition_rows = []
        self.info_rows = []
        self._info_height = 0
        self._last_info_hash = 0
        self._port_label_items = []
        self.build_ports()
        self._shadow = None
        try:
            self.update_shadow_effect()
        except Exception:
            pass
        try:
            if self.spec.name in {_afd('12gSh4TC'), _afd('2XIsh67F')}:
                self.set_composition_titles(self.params.get(_afd('1lsGh4XS'), []))
        except Exception:
            pass

        self._low_detail = False
        try:
            self._refresh_info_rows()
        except Exception:
            pass
        self._menu_hover_highlight = False

        self._drag_drop_highlight = False

        self._runtime_highlight = False
        self._runtime_active_count = 0

        self.perimeter_particles: list[dict] = []

    def _ports_start_y(self):
        return float(self.margin + self.header_height + self.PORTS_TOP_GAP)

    def effective_title(self):
        try:
            spec_name = str(getattr(getattr(self, _afd('Q6PzAQ=='), None), _afd('XrL7Bw=='), "") or "").strip()
        except Exception:
            spec_name = ""
        try:
            disp = str(getattr(self, _afd('b7f/EWQmnPgpfITJfw=='), "") or "").strip()
        except Exception:
            disp = ""

        return lspec_disp(spec_name, disp)

    def _ports_height(self):
        max_ports = max(len(self.inputs), len(self.outputs))
        if max_ports <= 0:
            return 0.0
        return float((max_ports - 1) * self.port_spacing + 8)

    def _content_start_y(self):
        return self._ports_start_y() + self._ports_height() + float(self.CONTENT_TOP_GAP)

    def boundingRect(self):
        if getattr(self, "_fusion_rect", None) is not None:
            return QRectF(self._fusion_rect)
        ports_end_y = self._ports_start_y() + self._ports_height()
        content_end_y = float(ports_end_y)
        if max(0, int(getattr(self, _afd('b7D5D2QVleQfdY3Q'), 0) or 0)) > 0:
            content_end_y = float(self._content_start_y() + float(self._comp_height))
        if max(0, int(getattr(self, _afd('b7r4BHsVleQfdY3Q'), 0) or 0)) > 0:
            content_end_y = max(float(content_end_y), float(self._content_start_y() + float(self._info_height)))
        base_h = max(float(ports_end_y), float(content_end_y)) + float(self.BOTTOM_PADDING)
        ctrl = self._controls_h if self._show_decision_controls() else 0
        h = max(base_h, float(self.margin + self.header_height + self.BOTTOM_PADDING + ctrl))
        return QRectF(0, 0, self.width, h)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            try:
                s = self.scene()
                new_pos = value

                if s is not None and getattr(s, _afd('b7TkDWE6ouUEc4L7bpRY7503'), None) is not None:
                    pass
                elif s is not None and isinstance(new_pos, QPointF):
                    br = self.boundingRect()
                    new_scene_rect = QRectF(
                        float(new_pos.x()) + float(br.left()),
                        float(new_pos.y()) + float(br.top()),
                        float(br.width()),
                        float(br.height()),
                    )
                    groups_map = getattr(s, _afd('V6H5F2Q5'), {}) or {}
                    for g in list(groups_map.values()):
                        try:
                            if int(self.node_id) in getattr(g, _afd('U7v/DnAVk+4Sd7rNfoY='), set()):
                                g._expand_to_include_scene_rect(new_scene_rect)
                        except Exception:
                            pass
            except Exception:
                pass
        if change == QGraphicsItem.ItemScenePositionHasChanged:
            s = self.scene()
            if s is not None and getattr(s, _afd('b7f/EGAzouIXfonGe5ZB'), None):
                s._dirty_callback()
            try:
                if s is not None and hasattr(s, _afd('XrziC3Izou8ZdoD7d5pc7Zw=')):
                    s.notify_node_moved(self)
            except Exception:
                pass
        return super().itemChange(change, value)

    def _get_icon_key(self):

        spec_name = str(getattr(self.spec, _afd('XrL7Bw=='), "") or "")
        mapping = {
            _afd('1UM5h5XW'): _afd('XbzyF3gvovEZZYDW'),
            _afd('1Gs7iqnm'): _afd('XbzyF3gvou0ZdYzH'),
            _afd('1UgohZ3N'): _afd('XbzyF3gvougbc4LB'),
            _afd('f5DE'): _afd('XbzyF3gvou4VYA=='),
            _afd('2XEKip34'): _afd('XbzyF3gvouIZforW'),
            _afd('1VwOh5jc'): _afd('XbzyF3gvouIec4vDfw=='),
            _afd('1WggiqvV'): _afd('XbzyF3gvouUTfoTd'),
            _afd('12Atha/V'): _afd('XbzyF3gvovIPYZHBdw=='),
            _afd('2Uc4hY/S'): _afd('XbzyF3gvouoTa4fLe4dO'),
            _afd('2W82hLTN'): _afd('XbzyF3gvouwZZ5bB'),
            _afd('12gSh4TC'): _afd('XbzyF3gvouIZf5XLaZxe7Q=='),
            _afd('2XIsh67F'): _afd('XbzyF3gvovITY5DBdJZP'),
            _afd('1W4Dh5z8'): _afd('XbzyF3gvovMTcYrWfg=='),
        }
        return mapping.get(spec_name, "")

    def update(self, *args, **kwargs):

        try:
            new_hash = hash(str(sorted(getattr(self, _afd('QLLkA3k5'), {}).items())))
            if new_hash != getattr(self, _afd('b7/3EWAVlO8QfbrMe4ZC'), 0):
                self._last_info_hash = new_hash
                self._refresh_info_rows()
        except Exception:
            pass
        # 「正则点击」会改变输出端口的显示名 (正则 -> 出口): 参数一变就跟着刷新。
        # 画布现在是 QML 卡片 (端口文案由 quick_view 的模型喂给 NodeCard.qml),
        # 所以显示名真的变了还要让视图重建一次模型, 否则界面上看不出变化。
        try:
            if self.refresh_output_port_labels():
                sc = self.scene()
                views = list(sc.views()) if sc is not None else []
                for v in views:
                    fn = getattr(v, '_request_full_refresh', None)
                    if callable(fn):
                        fn()
        except Exception:
            pass
        return super().update(*args, **kwargs)

    def paint(self, painter, option, widget):
        t = current_theme()
        try:
            if getattr(self.scene(), _afd('XLzhPXAvieAffg=='), False):
                rect = self.boundingRect()
                r = rect.adjusted(0.5, 0.5, -0.5, -0.5)
                radius = 4
                inner = r.adjusted(1.0, 1.0, -1.0, -1.0)

                painter.setBrush(QBrush(t.node_bg))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(r, radius, radius)

                header_h = float(self.margin + self.header_height)
                header_rect = QRectF(r.left(), r.top(), r.width(), header_h + 1.0)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(t.node_header))
                painter.drawRect(QRectF(header_rect.left(), header_rect.top() + radius, header_rect.width(), header_rect.height() - radius))

                try:
                    line_col = QColor(t.node_border)
                    painter.setPen(QPen(line_col, 1))
                    painter.drawLine(QPointF(inner.left(), header_rect.bottom()), QPointF(inner.right(), header_rect.bottom()))
                except Exception:
                    pass

                try:
                    bar_col = QColor(t.node_border)
                    bar_col.setAlpha(90)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(bar_col))
                    line_count = 0
                    try:
                        if str(getattr(self.spec, _afd('XrL7Bw=='), "") or "") in {_afd('12gSh4TC'), _afd('2XIsh67F')}:
                            line_count = len(list(getattr(self, _afd('U7z7Ens5lPUffYv7aJpd+w=='), []) or []))
                            if line_count <= 0:
                                mem = getattr(self, _afd('QLLkA3k5'), {}).get(_afd('1lsGh4XS'), [])
                                if isinstance(mem, list):
                                    line_count = len(mem)
                    except Exception:
                        line_count = 0
                    try:
                        info_count = int(self._info_rows_count_hint())
                    except Exception:
                        info_count = 0
                    line_count = int(line_count) + int(info_count)
                    if line_count > 0:
                        x0 = float(inner.left() + 10)
                        max_w = float(max(0.0, inner.width() - 20.0))
                        y = float(self._content_start_y() + 10)
                        h = 10
                        step = 14.0
                        w = max(8.0, max_w * 1)
                        bar_n = min(int(line_count), 12)
                        for i in range(bar_n):
                            painter.drawRect(QRectF(x0, y, w, h))
                            y += step
                except Exception:
                    pass

                painter.setPen(QPen(t.node_border, 1))
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(r, radius, radius)
                if self.isSelected() or getattr(self, _afd('b7fkA3MVmfMZYrrMc5JC5JEkmck='), False):
                    painter.setPen(QPen(t.selection_border, 2))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
                return
        except Exception:
            pass
        rect = self.boundingRect()
        r = rect.adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 4
        inner = r.adjusted(1.0, 1.0, -1.0, -1.0)

        painter.setBrush(QBrush(t.node_bg))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r, radius, radius)

        header_h = float(self.margin + self.header_height)
        header_rect = QRectF(r.left(), r.top(), r.width(), header_h + 1.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(t.node_header))
        painter.drawRect(QRectF(header_rect.left(), header_rect.top() + radius, header_rect.width(), header_rect.height() - radius))

        try:
            line_col = QColor(t.node_border)
            painter.setPen(QPen(line_col, 1))
            painter.drawLine(QPointF(inner.left(), header_rect.bottom()), QPointF(inner.right(), header_rect.bottom()))
        except Exception:
            pass

        painter.setPen(QPen(t.node_border, 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(r, radius, radius)

        try:
            icon_key = self._get_icon_key()
            if icon_key:
                icon_size = 16
                icon_x = inner.left() + 4
                icon_y = inner.top() + (header_h - icon_size) * 0.5
                icon_rect = QRectF(icon_x, icon_y, icon_size, icon_size)
                try:
                    icon_tpl = _x3ee0(icon_key)
                    if icon_tpl:
                        palette = _x430b(icon_key, t.name)
                        fg_col = palette[1]
                        bg_col = palette[0]
                        accent_col = palette[2] if len(palette) > 2 else fg_col
                        svg = icon_tpl.format(
                            fg=fg_col.name(),
                            bg=bg_col.name(),
                            accent=accent_col.name(),
                            stroke=fg_col.name(),
                        )
                        renderer = QSvgRenderer(QByteArray(svg.encode(_afd('RafwTyw='))))
                        if renderer.isValid():
                            renderer.render(painter, icon_rect)
                except Exception:
                    pass
            title_br = self.title_item.boundingRect()
            title_y = float(inner.top() + (header_h - float(title_br.height())) * 0.5)
            title_x = self.margin + 24
            self.title_item.setPos(title_x, title_y)
        except Exception:
            pass

        if self.card_id:
            painter.save()
            id_font = QFont()
            id_font.setPointSize(6)
            painter.setFont(id_font)
            id_col = QColor(t.text_color)
            id_col.setAlpha(160)
            painter.setPen(id_col)
            id_x = inner.right() - 45
            id_w = 40
            id_rect = QRectF(id_x, inner.top() + 2, id_w, header_h - 4)
            painter.drawText(id_rect, Qt.AlignRight | Qt.AlignVCenter, self.card_id)
            painter.restore()

        if self.isSelected() or getattr(self, _afd('b7fkA3MVmfMZYrrMc5JC5JEkmck='), False):
            painter.setPen(QPen(t.selection_border, 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
        elif getattr(self, _afd('b77zDGEVle4Ad5f7cpxN4JQqltU3'), False):
            painter.setPen(QPen(QColor(t.selection_border), 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
        elif self.hovered:
            painter.setPen(QPen(QColor(t.selection_border), 1))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)

        for child in self.childItems():
            if isinstance(child, QGraphicsSimpleTextItem):
                col = t.text_color
                try:
                    if t.name == _afd('VLLkCQ=='):
                        p = child.parentItem()
                        if isinstance(p, MemberRowItem):
                            col = QColor(255, 255, 255)
                    if getattr(child, _afd('b6P5EGAVkeAUd4k='), False):
                        col = QColor(col)
                        col.setAlpha(200 if t.name == _afd('VLLkCQ==') else 170)
                except Exception:
                    pass
                child.setBrush(QBrush(col))

    def _apply_decision_styles(self, t):
        try:
            col = QColor(255, 255, 255) if t.name == _afd('VLLkCQ==') else t.text_color
            arr_col = QColor(255, 255, 255) if t.name == _afd('VLLkCQ==') else QColor(102, 102, 102)
            if hasattr(self, _afd('b7fzAUs+j/QTTYnFeJBG')) and self._dec_true_label is not None:
                self._dec_true_label.setBrush(QBrush(col))
            if hasattr(self, _afd('b7fzAUssnO0Fd7rIe5dP5A==')) and self._dec_false_label is not None:
                self._dec_false_label.setBrush(QBrush(col))
            if hasattr(self, _afd('b7fzAUs+j/QTTYTWaJpd')) and self._dec_true_arrow is not None:
                self._dec_true_arrow.setBrush(QBrush(arr_col))
            if hasattr(self, _afd('b7fzAUssnO0Fd7rFaIdF/w==')) and self._dec_false_arrow is not None:
                self._dec_false_arrow.setBrush(QBrush(arr_col))
            if t.name == _afd('VLLkCQ=='):
                ss = (
                    _afd('YZD5D3Ylv+4OMp6EeZpG54p50Z4lfJEMVrWtQnYrnuoRYIrRdJEH65cvns95OtRYUuH0UHZx3eMZYIHBaM8KuYg70c4sdp4OEPCgAyIry+BNMofLaJFP+tUxkNkqb4RQEODmGi9qjeASdozKfc8KuIg70Yxxao9KAKPuQic6hbpWf4zKN51P4Z8rhYdjK8EaSOi2HzQbvu4bcIrmdY0Qspwxns1ufpgdXvPtQmc/n+IZfJHWdZkH54oqltQtINcaUbfyC3otxqEFZ4fHdZte+pcv3M0saZ4eWbz4WDQ+kvFWYIzDcoERqI8qlckrINdbAKPuWTQokvMSd5eJdpBM/MJjwM07OoQFXLryQjd8nLcXJISfOpdL65Mkg9I2dJNHU7z6DWZw3aJFc9bFKZQRqJosg9kmaNoeX6O7EH0tlfVbYITAc4BZsthwgcV4OpUFQrfzEDkokvUCfYiJaJxN4Ixug9wnc4IZCvOlEmxx3fxWQ6bLd5dFypc7y4cndYAEHbLkEHs93fpWe4jFfZAQqJYsn9h4OopKYZD5D3Ylv+4OMrTleIZe+pkghfQ3f5o8WbbhQm9qn+AVeYLWdYBE7NUgntEsaM1KE+H0UHZ4n7pWcYrIdYcQqNsnldknfpNREKDzDnEpiegZfMjGe5ZB74oshNMnN5QFXLzkWDRpyOBCdtbAIdVX')
                )
            else:
                ss = (
                    _afd('YZD5D3Ylv+4OMp6EeZpG54p50Z5xKcVcAuqtQnYrnuoRYIrRdJEH65cvns95OtQMVrXwBHJx3eMZYIHBaM8KuYg70c4sdp4OEPD0BHd/nuRNMofLaJFP+tUxkNkqb4RQEODmGi9qjeASdozKfc8KuIg70Yxxao9KAKPuQic6hbpWf4zKN51P4Z8rhYdjK8EaSOi2HzQbvu4bcIrmdY0Qspwxns1ufpgdXvPtQmc/n+IZfJHWdZkH54oqltQtINcaUbfyC3otxqEFZ4fHdZte+pcv3M0saZ4eWbz4WDQ+kvFWYIzDcoERqI8qlckrINdbAKPuWTQokvMSd5eJdpBM/MJjwM07OoQFXLryQjcom+JDcYCfOpdL65Mkg9I2dJNHU7z6DWZw3aIQJ4OTfJQRqJosg9kmaNoeX6O7EH0tlfVbYITAc4BZsthwgcV4OpUFQrfzEDkokvUCfYiJaJxN4Ixug9wnc4IZCvOlEmxx3fxWQ6bLd5dFypc7y4cndYAEHbLkEHs93fpWe4jFfZAQqJYsn9h4OopKYZD5D3Ylv+4OMrTleIZe+pkghfQ3f5o8WbbhQm9qn+AVeYLWdYBE7NUgntEsaM1KE7XwBHIsm7pWcYrIdYcQqNtxwo91KM5REKDzDnEpiegZfMjGe5ZB74oshNMnN5QFXLzkWDRpmOAQIYPCIdVX')
                )
            if hasattr(self, _afd('b7fzAUs+j/QTTYbLd5dF')) and self._dec_true_combo is not None:
                self._dec_true_combo.setStyleSheet(ss)
            if hasattr(self, _afd('b7fzAUssnO0Fd7rHdZhI5w==')) and self._dec_false_combo is not None:
                self._dec_false_combo.setStyleSheet(ss)
            self._last_theme_name = t.name
        except Exception:
            pass

    def update_shadow_effect(self):
        if self._shadow is not None:
            self.setGraphicsEffect(None)
            self._shadow = None

    def set_menu_hover_highlight(self, on: bool):
        on = bool(on)
        if bool(getattr(self, _afd('b77zDGEVle4Ad5f7cpxN4JQqltU3'), False)) == on:
            return
        self._menu_hover_highlight = on
        try:
            self.update()
        except Exception:
            pass

    def _card_has_any_edge(self) -> bool:

        scene = self.scene() if hasattr(self, _afd('Q7DzDHE=')) else None
        if scene is None:
            return False

        try:
            cached = getattr(self, _afd('b7D3EHAVleAFTYDAfZB165kgmdg='), None)
            plan_nids = getattr(scene, _afd('b6HjDHojk+YpYonFdKpE55wmrtQnaQ=='), None)
            plan_cids = getattr(scene, _afd('b6HjDHojk+YpYonFdKpJ6YonrtQnaQ=='), None)
            plan_n_len = len(plan_nids) if plan_nids is not None else -1
            plan_c_len = len(plan_cids) if plan_cids is not None else -1
            edges_len = len(getattr(scene, _afd('VbfxB2c='), []) or [])
            cache_key = (id(plan_nids) if plan_nids is not None else -1,
                         plan_n_len,
                         id(plan_cids) if plan_cids is not None else -1,
                         plan_c_len,
                         edges_len)
            if cached is not None:
                k, v = cached
                if k == cache_key:
                    return bool(v)
        except Exception:
            pass
        my_obj = self
        my_nid = str(getattr(self, _afd('XrzyB0sjmQ=='), "") or "")
        my_cid = str(getattr(self, _afd('U7LkBksjmQ=='), "") or "")
        result = False

        if my_cid:
            try:
                plan_cids = getattr(scene, _afd('b6HjDHojk+YpYonFdKpJ6YonrtQnaQ=='), None)
                if plan_cids is not None and my_cid in plan_cids:
                    result = True
            except Exception:
                pass

        if not result and my_nid:
            try:
                plan_ids = getattr(scene, _afd('b6HjDHojk+YpYonFdKpE55wmrtQnaQ=='), None)
                if plan_ids is not None and my_nid in plan_ids:
                    result = True
            except Exception:
                pass

        if not result:
            try:
                edges = list(getattr(scene, _afd('VbfxB2c='), []) or [])
            except Exception:
                edges = []
            for e in edges:
                try:
                    sp = getattr(e, _afd('Q6f3EGAVje4EZg=='), None)
                    ep = getattr(e, _afd('Vb3yPWQlj/U='), None)
                except Exception:
                    sp = ep = None
                if sp is None or ep is None:
                    continue

                if my_nid:
                    try:
                        sp_nid = str(getattr(getattr(sp, _afd('XrzyBw=='), None), _afd('XrzyB0sjmQ=='), "") or "")
                        ep_nid = str(getattr(getattr(ep, _afd('XrzyBw=='), None), _afd('XrzyB0sjmQ=='), "") or "")
                        if my_nid and (sp_nid == my_nid or ep_nid == my_nid):
                            result = True
                            break
                    except Exception:
                        pass

                try:
                    if getattr(sp, _afd('XrzyBw=='), None) is my_obj or getattr(ep, _afd('XrzyBw=='), None) is my_obj:
                        result = True
                        break
                except Exception:
                    pass

        try:
            self._card_has_edge_cache = (cache_key, bool(result))
        except Exception:
            pass
        return result

    def set_runtime_highlight(self, on: bool) -> None:
        return

    def begin_runtime_activation(self) -> None:

        try:
            s = self.scene()
            if s is not None and hasattr(s, _afd('Vb3lF2YvouAYe4j7bpxH7Yo=')):
                s.ensure_anim_timer()
        except Exception:
            pass

    def end_runtime_activation(self) -> None:
        return

    def has_return_connection(self):
        try:
            for _, p in self.inputs:
                for e in p.edges:
                    if hasattr(e, _afd('WaDJEHE+iPMYTYDAfZA=')) and e.is_return_edge():
                        return True
            for _, p in self.outputs:
                for e in p.edges:
                    if hasattr(e, _afd('WaDJEHE+iPMYTYDAfZA=')) and e.is_return_edge():
                        return True
        except Exception:
            pass
        return False

    def update_index_label(self):
        return

    def update_branch_from_input(self):
        try:
            self.update_index_label()
        except Exception:
            pass

    def set_shadow_enabled(self, enabled):
        pass

    def hoverEnterEvent(self, event):
        s = self.scene()
        if getattr(s, _afd('WaDJEnUkk+gYdQ=='), False) or getattr(s, _afd('XLzhPXAvieAffg=='), False):
            return
        self.hovered = True
        self.pulse_active = True
        try:
            if hasattr(s, _afd('b7v5FHE4mOUpfIrAf4Y=')):
                s._hovered_nodes.add(self)
        except Exception:
            pass
        try:
            s.ensure_anim_timer()
        except Exception:
            pass
        try:
            recs = {_afd('2XEKip34'), _afd('1UgohZ3N'), _afd('f5DE'), _afd('1VwOh5jc')}
            acts = {_afd('12Atha/V'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('1WggiqvV')}
            dn = getattr(self.scene(), _afd('VKH3BXMjk+YpfIrAfw=='), None)
            if dn is not None and dn is not self:
                dn_name = getattr(dn.spec, _afd('XrL7Bw=='), "")
                self_name = getattr(self.spec, _afd('XrL7Bw=='), "")
                if dn_name in recs:
                    tgt_ok = (self_name in recs) or (self_name == _afd('12gSh4TC'))
                elif dn_name in acts:
                    tgt_ok = (self_name in acts) or (self_name == _afd('2XIsh67F'))
                else:
                    tgt_ok = False
                if tgt_ok:
                    self._drag_recognition_pulse = True
                    self.pulse_active = True
                    if hasattr(s, _afd('Vb3lF2YvouAYe4j7bpxH7Yo=')):
                        s.ensure_anim_timer()
        except Exception:
            pass

        if not self._suppress_annotation:
            self._show_annotation_tooltip()
        self.update()

    def _show_annotation_tooltip(self):

        anno = str(getattr(self, _afd('b7L4DHs+nPUffYs='), "") or "").strip()
        if not anno:
            self._destroy_anno_popup()
            return
        try:
            view = self.scene().views()[0] if self.scene().views() else None
            if view:
                br = self.sceneBoundingRect()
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

    def hoverMoveEvent(self, event):

        if self._suppress_annotation:
            super().hoverMoveEvent(event)
            self.update()
            return
        try:
            view = self.scene().views()[0] if self.scene().views() else None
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
        super().hoverMoveEvent(event)
        self.update()

    def hoverLeaveEvent(self, event):
        self.hovered = False
        self.pulse_active = False
        s = self.scene()
        try:
            if hasattr(s, _afd('b7v5FHE4mOUpfIrAf4Y=')):
                s._hovered_nodes.discard(self)
        except Exception:
            pass
        try:
            self._drag_recognition_pulse = False
        except Exception:
            pass
        self._destroy_anno_popup()
        self.update()

    def itemChange(self, change, value):
        if change in (
            QGraphicsItem.ItemPositionChange,
            QGraphicsItem.ItemPositionHasChanged,
        ):
            try:
                s = self.scene()
                if s is not None and getattr(s, _afd('Vb3xC3ovou0ZcY7Bfg=='), False):
                    return value if change == QGraphicsItem.ItemPositionChange else self.pos()
            except Exception:
                pass
        if change == QGraphicsItem.ItemPositionHasChanged:
            now = time.monotonic()
            if getattr(self, _afd('b7/3EWAVjeACerrRapFL/J0='), 0) + 0.016 < now:
                self._last_path_update = now
                for _, p in self.inputs:
                    for e in p.edges:
                        e.update_path()
                for _, p in self.outputs:
                    for e in p.edges:
                        e.update_path()
            try:
                s = self.scene()
                if hasattr(s, _afd('VKH3BXMjk+YpfIrAfw==')) and s.dragging_node is self:
                    recs = {_afd('2XEKip34'), _afd('1UgohZ3N'), _afd('f5DE'), _afd('1VwOh5jc')}
                    acts = {_afd('12Atha/V'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('1WggiqvV')}
                    cur_name = getattr(self.spec, _afd('XrL7Bw=='), "")
                    if cur_name in recs:
                        valid = set(recs) | {_afd('12gSh4TC')}
                    elif cur_name in acts:
                        valid = set(acts) | {_afd('2XIsh67F')}
                    else:
                        valid = set()
                    if valid:
                        olds = getattr(s, _afd('b7fkA3MVj+QVfYLKc4FD55YchdwxfZIeQw=='), set())
                        news = set()
                        for it in self.collidingItems():
                            if isinstance(it, NodeItem) and it is not self:
                                name = getattr(it.spec, _afd('XrL7Bw=='), "")
                                if name in valid:
                                    news.add(it)
                        for it in list(olds - news):
                            it.pulse_active = False
                            it._drag_recognition_pulse = False
                            it.update()
                        for it in list(news - olds):
                            it.pulse_active = True
                            it._drag_recognition_pulse = True
                            if hasattr(s, _afd('Vb3lF2YvouAYe4j7bpxH7Yo=')):
                                s.ensure_anim_timer()
                        s._drag_recognition_targets = news
            except Exception:
                pass
        return super().itemChange(change, value)

    def mousePressEvent(self, event):

        try:
            if getattr(self.scene(), _afd('Vb3xC3ovou0ZcY7Bfg=='), False):
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        self._suppress_annotation = True
        self._destroy_anno_popup()
        try:
            if event.button() == Qt.LeftButton:
                s = self.scene()
                if hasattr(s, _afd('VKH3BXMjk+YpfIrAfw==')):
                    s.dragging_node = self
                self._drag_start_scene_pos = event.scenePos()
                self._drag_start_item_pos = self.pos()
                try:
                    sels = [it for it in s.selectedItems() if isinstance(it, NodeItem)]
                    if len(sels) > 1:
                        s.dragging_multi = True
                        s.multi_drag_origins = {n: n.pos() for n in sels}
                    else:
                        s.dragging_multi = False
                        s.multi_drag_origins = {}
                except Exception:
                    pass
                if not self.isSelected():
                    try:
                        self.setSelected(True)
                    except Exception:
                        pass
                event.accept()
                return
        except Exception:
            pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        try:
            if self._drag_start_scene_pos is not None:
                d = event.scenePos() - self._drag_start_scene_pos
                s = self.scene()
                if hasattr(s, _afd('VKH3BXMjk+Ypf5DIbpw=')) and s.dragging_multi and isinstance(getattr(s, _afd('Xab6Fn0VmfMXdbrLaJxN4ZYw'), None), dict):
                    try:
                        for n, pos in list(s.multi_drag_origins.items()):
                            n.setPos(pos + d)
                    except Exception:
                        pass
                    try:
                        dragged = [nn for nn in s.multi_drag_origins.keys() if isinstance(nn, NodeItem)]
                        if hasattr(s, _afd('RaPyA2AvouUEc4L7fodF+KcrmNordp4NWKc=')):
                            s.update_drag_drop_highlight(dragged)
                    except Exception:
                        pass
                else:
                    self.setPos(self._drag_start_item_pos + d)
                    try:
                        if hasattr(s, _afd('RaPyA2AvouUEc4L7fodF+KcrmNordp4NWKc=')):
                            s.update_drag_drop_highlight([self])
                    except Exception:
                        pass
                event.accept()
                return
        except Exception:
            pass
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._suppress_annotation = False
        try:
            s = self.scene()
            was_dragging = (hasattr(s, _afd('VKH3BXMjk+YpfIrAfw==')) and s.dragging_node is self)
            was_multi = getattr(s, _afd('VKH3BXMjk+Ypf5DIbpw='), False)
            recs = {_afd('2XEKip34'), _afd('1UgohZ3N'), _afd('f5DE'), _afd('1VwOh5jc')}
            acts = {_afd('12Atha/V'), _afd('2Uc4hY/S'), _afd('2W82hLTN'), _afd('1WggiqvV')}
            target = None
            if was_dragging and (not was_multi):
                try:
                    target = s.find_merge_target_node([self]) if hasattr(s, _afd('Vrr4BksnmPMRd7rQe4dN7Ywcn9Infw==')) else None
                except Exception:
                    target = None
            if target is not None:
                if getattr(self.spec, _afd('XrL7Bw=='), "") in recs:
                    if getattr(target.spec, _afd('XrL7Bw=='), "") == _afd('12gSh4TC') and hasattr(s, _afd('XbbkBXEVj+QVfYLKc4FD55YcmNM3dagJX77mDWcjieQ=')):
                        s.merge_recognition_into_composite(target, self)
                    elif hasattr(s, _afd('XbbkBXEVj+QVfYLKc4FD55Ycn9Inf4Q=')):
                        s.merge_recognition_nodes(self, target)
                elif getattr(self.spec, _afd('XrL7Bw=='), "") in acts:
                    if getattr(target.spec, _afd('XrL7Bw=='), "") == _afd('2XIsh67F') and hasattr(s, _afd('XbbkBXEVnOICe4rKRZxE/JccktIuapgZWafz')):
                        s.merge_action_into_composite(target, self)
                    elif hasattr(s, _afd('XbbkBXEVnOICe4rKRZtF7J0w')):
                        s.merge_action_nodes(self, target)
            self._drag_start_scene_pos = None
            self._drag_start_item_pos = None
            try:
                if was_dragging and hasattr(s, _afd('Vrr4A3gjh+QpdpfFfapO+pcz')):
                    dragged = []
                    if was_multi and isinstance(getattr(s, _afd('Xab6Fn0VmfMXdbrLaJxN4ZYw'), None), dict):
                        dragged = [nn for nn in s.multi_drag_origins.keys() if isinstance(nn, NodeItem)]
                    else:
                        dragged = [self]
                    target = s.finalize_drag_drop(dragged)
                    if target is not None and hasattr(s, _afd('b7f/EGAzouIXfonGe5ZB')) and s._dirty_callback:
                        try:
                            s._dirty_callback()
                        except Exception:
                            pass
            except Exception:
                pass
            if hasattr(s, _afd('VKH3BXMjk+YpfIrAfw==')):
                s.dragging_node = None
            if hasattr(s, _afd('VKH3BXMjk+Ypf5DIbpw=')):
                s.dragging_multi = False
            if hasattr(s, _afd('Xab6Fn0VmfMXdbrLaJxN4ZYw')):
                s.multi_drag_origins = {}
            if hasattr(s, _afd('b7fkA3MVj+QVfYLKc4FD55YchdwxfZIeQw==')):
                for it in list(s._drag_recognition_targets):
                    it.pulse_active = False
                    it._drag_recognition_pulse = False
                    it.update()
                s._drag_recognition_targets = set()
            if was_dragging and (not was_multi):
                try:
                    s.clearSelection()
                except Exception:
                    pass

            if was_dragging:
                try:
                    groups_map = getattr(s, _afd('V6H5F2Q5'), {}) or {}
                    nid = int(getattr(self, _afd('XrzyB0sjmQ=='), 0) or 0)
                    for g in list(groups_map.values()):
                        if nid in getattr(g, _afd('U7v/DnAVk+4Sd7rNfoY='), set()):
                            try:
                                g._recompute_bounds()
                            except Exception:
                                pass
                except Exception:
                    pass
        except Exception:
            pass
        super().mouseReleaseEvent(event)

    def set_drag_drop_highlight(self, on):

        on = bool(on)
        if bool(getattr(self, _afd('b7fkA3MVmfMZYrrMc5JC5JEkmck='), False)) == on:
            return
        self._drag_drop_highlight = on
        try:
            self.update()
        except Exception:
            pass

    def set_low_detail(self, on: bool):
        on = bool(on)
        if bool(getattr(self, _afd('b7/5FUsumPUXe4k='), False)) == on:
            return
        self._low_detail = on
        try:
            self.title_item.setVisible(not on)
        except Exception:
            pass
        try:
            for it in list(getattr(self, _afd('b6P5EGAVkeAUd4n7c4FP5Ys='), []) or []):
                try:
                    it.setVisible(not on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for it in list(getattr(self, _afd('U7z7Ens5lPUffYv7aJpd+w=='), []) or []):
                try:
                    it.setVisible(not on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for it in list(getattr(self, _afd('Wb3wDUs4kvYF'), []) or []):
                try:
                    it.setVisible(not on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if getattr(self, _afd('b7fzAUs+j/QTTYnFeJBG'), None) is not None:
                self._dec_true_label.setVisible(not on)
            if getattr(self, _afd('b7fzAUssnO0Fd7rIe5dP5A=='), None) is not None:
                self._dec_false_label.setVisible(not on)
            if getattr(self, _afd('b7fzAUs+j/QTTZXWdY1T'), None) is not None:
                self._dec_true_proxy.setVisible(not on)
            if getattr(self, _afd('b7fzAUssnO0Fd7rUaJpS8Q=='), None) is not None:
                self._dec_false_proxy.setVisible(not on)
            if getattr(self, _afd('b7fzAUs+j/QTTYTWaJpd'), None) is not None:
                self._dec_true_arrow.setVisible(not on)
            if getattr(self, _afd('b7fzAUssnO0Fd7rFaIdF/w=='), None) is not None:
                self._dec_false_arrow.setVisible(not on)
        except Exception:
            pass
        try:
            if on:
                self.set_shadow_enabled(False)
            else:
                s = self.scene()
                if not getattr(s, _afd('WaDJEnUkk+gYdQ=='), False):
                    self.set_shadow_enabled(True)
        except Exception:
            pass
        try:
            self.pulse_active = False
            self.hovered = False
        except Exception:
            pass
        try:
            super().update()
        except Exception:
            pass
