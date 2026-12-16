"""图片卡片复用控件、缩略图和浮动注释。"""
from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QGuiApplication, QPainter, QPalette, QPolygon
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QGraphicsDropShadowEffect, QLabel, QStyle,
    QStyleOptionComboBox, QStyledItemDelegate, QVBoxLayout, QWidget,
)


class _xeb53:

    __module__ = "mainapp.zujian.image_recognition"

    def __init__(self, text: str, global_pos):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)
        self._label.setWordWrap(False)
        self._label.setStyleSheet(
            'QLabel {  background: rgba(255, 248, 220, 235);  color: #5D4037;  padding: 8px 14px;  border-radius: 8px;  border: 1px solid #E8D5A3;  font-size: 10pt;}'
        )
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)

        fm = QFontMetrics(self._label.font())
        lines = str(text or "").split('\n')
        max_w = 0
        for line in lines:

            w = int(fm.boundingRect(line).width())
            if w > max_w:
                max_w = w
        label_w = max_w + 28 + 2 + 6
        self._label.setFixedWidth(int(label_w))

        self._container.adjustSize()
        self._container.move(QPoint(int(global_pos.x()) - 12, int(global_pos.y()) - 12))
        self._container.show()

    def update_position(self, global_pos):
        try:
            self._container.move(QPoint(int(global_pos.x()) - 12, int(global_pos.y()) - 12))
        except Exception:
            pass

    def destroy(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass

_COMBO_POPUP_ITEM_PAD_V = 4
_COMBO_POPUP_ITEM_PAD_H = 12

class _xf3a9(QStyledItemDelegate):

    __module__ = "mainapp.zujian.image_recognition"

    def __init__(self, pad_v: int = 4, pad_h: int = 12, parent=None):
        super().__init__(parent)
        self._pad_v = int(pad_v)
        self._pad_h = int(pad_h)

    def sizeHint(self, option, index):
        s = super().sizeHint(option, index)
        try:
            return QSize(int(s.width()) + 2 * int(self._pad_h),
                         int(s.height()) + 2 * int(self._pad_v))
        except Exception:
            return s

class _ArrowComboBox(QComboBox):
    #: 主题样式表里已经有箭头图片时置 True —— 这时 paintEvent 不再自绘,
    #: 否则会和样式表的箭头叠成"两个箭头"(看起来偏粗/错位)。
    __module__ = "mainapp.zujian.image_recognition"

    use_stylesheet_arrow = False

    def __init__(self, parent=None):
        super().__init__(parent)
        self._arrow_color = None
        self._popup_pad_v = int(_COMBO_POPUP_ITEM_PAD_V)
        self._popup_pad_h = int(_COMBO_POPUP_ITEM_PAD_H)
        try:

            self.setItemDelegate(_xf3a9(
                self._popup_pad_v, self._popup_pad_h, self))
        except Exception:
            pass

    def set_arrow_color(self, color: QColor | None):
        self._arrow_color = QColor(color) if color is not None else None
        try:
            self.update()
        except Exception:
            pass

    def showPopup(self):
        super().showPopup()
        try:
            self._fix_popup_geometry()
        except Exception:
            pass

    def _fix_popup_geometry(self):
        view = self.view()
        if view is None:
            return
        try:
            container = view.window()
        except Exception:
            container = None
        if container is None or container is self:
            return
        rows = int(self.count())
        try:
            rows = min(rows, max(1, int(self.maxVisibleItems())))
        except Exception:
            pass
        if rows <= 0:
            return
        try:
            row_h = int(view.sizeHintForRow(0) or 0)
        except Exception:
            row_h = 0
        if row_h <= 0:
            try:
                row_h = int(view.fontMetrics().height())
            except Exception:
                row_h = 16

        if int(row_h) <= 0:
            row_h = 16
        if not isinstance(view.itemDelegate(), _xf3a9):
            row_h = int(row_h) + 2 * int(getattr(self, '_popup_pad_v', 0) or 0)
        try:
            frame = int(view.frameWidth() or 0) * 2
        except Exception:
            frame = 2
        need_h = int(row_h) * int(rows) + int(frame) + 2
        try:
            col_w = int(view.sizeHintForColumn(0) or 0)
            if not isinstance(view.itemDelegate(), _xf3a9):
                col_w += 2 * int(getattr(self, '_popup_pad_h', 0) or 0)
            need_w = max(int(self.width()), int(col_w) + int(frame) + 2)
        except Exception:
            need_w = int(self.width())

        scr_geo = None
        try:
            scr = self.screen() or QGuiApplication.primaryScreen()
            if scr is not None:
                scr_geo = scr.availableGeometry()
        except Exception:
            scr_geo = None
        if scr_geo is not None:
            try:
                avail_h = max(80, int(scr_geo.height()) - 24)
                need_h = min(int(need_h), int(avail_h))
            except Exception:
                pass
        try:
            g = container.geometry()
        except Exception:
            return
        new_w = int(max(g.width(), need_w))
        new_h = int(max(g.height(), need_h))
        new_x = int(g.x())
        new_y = int(g.y())
        if scr_geo is not None:
            try:
                if new_y + new_h > int(scr_geo.bottom()):
                    new_y = max(int(scr_geo.top()), int(scr_geo.bottom()) - new_h)
                if new_x + new_w > int(scr_geo.right()):
                    new_x = max(int(scr_geo.left()), int(scr_geo.right()) - new_w)
                if new_x < int(scr_geo.left()):
                    new_x = int(scr_geo.left())
                if new_y < int(scr_geo.top()):
                    new_y = int(scr_geo.top())
            except Exception:
                pass
        if (new_w, new_h, new_x, new_y) == (int(g.width()), int(g.height()),
                                            int(g.x()), int(g.y())):
            return
        try:
            container.setGeometry(int(new_x), int(new_y), int(new_w), int(new_h))
        except Exception:
            pass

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
                pts = QPolygon(
                    [
                        QPoint(cx - half, cy - max(1, height // 2)),
                        QPoint(cx + half, cy - max(1, height // 2)),
                        QPoint(cx, cy + height),
                    ]
                )
                painter.drawPolygon(pts)
            finally:
                try:
                    painter.end()
                except Exception:
                    pass
        except Exception:
            pass

class _xf7d4(QLabel):
    __module__ = "mainapp.zujian.image_recognition"

    def __init__(self, owner, image_index=None, parent=None, object_name=""):
        super().__init__("", parent)
        self._owner = owner
        self._image_index = image_index
        if object_name:
            try:
                self.setObjectName(object_name)
            except Exception:
                pass
        try:
            self.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        except Exception:
            pass

    def set_image_index(self, idx):
        self._image_index = idx

    def image_index(self):
        return self._image_index

    def mousePressEvent(self, event):
        try:
            if event.button() == Qt.LeftButton:
                self._owner._select_image_by_label(self)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        return super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        try:
            try:
                self._owner._select_image_by_label(self)
            except Exception:
                pass
            self._owner._show_image_context_menu(self, event.globalPos())
            return
        except Exception:
            pass
        return super().contextMenuEvent(event)

class _x52ac(QFrame):

    __module__ = "mainapp.zujian.image_recognition"

    BORDER_W = 2
    clicked = Signal(int)

    def __init__(self, idx: int, owner, side: int = 50, parent=None):
        super().__init__(parent)
        self._idx = int(idx)
        self._owner = owner
        self._side = max(20, int(side))
        self.setObjectName('BatchCell')
        try:
            self.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        try:
            self.setFixedSize(self._side, self._side)
        except Exception:
            pass
        try:
            self.setProperty('selected', False)
        except Exception:
            pass
        try:
            self.setProperty('empty', True)
        except Exception:
            pass
        self._img_lab = QLabel(self)
        try:
            self._img_lab.setAlignment(Qt.AlignCenter)
            self._img_lab.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self._img_lab.setGeometry(self.BORDER_W, self.BORDER_W,
                                      self._side - 2 * self.BORDER_W,
                                      self._side - 2 * self.BORDER_W)
        except Exception:
            pass
        self._empty_text = ""

    def mousePressEvent(self, event):
        try:
            if event is not None and event.button() == Qt.LeftButton:
                real_idx = int(self._idx)
                try:
                    real_idx = int(self.image_index())
                except Exception:
                    pass
                try:
                    self.clicked.emit(int(real_idx))
                except Exception:
                    pass
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            super().mousePressEvent(event)
        except Exception:
            pass

    def set_empty_text(self, text: str):
        self._empty_text = str(text or "")
        try:
            if self.property('empty'):
                self._img_lab.setText(self._empty_text)
                self._img_lab.setAlignment(Qt.AlignCenter)
        except Exception:
            pass

    def set_image_index(self, idx: int):
        self._idx = int(idx)

    def image_index(self) -> int:
        return self._idx

    def set_pixmap(self, pm):
        try:
            self.setProperty('empty', False)
        except Exception:
            pass
        try:
            self._img_lab.setText("")
        except Exception:
            pass
        if pm is None:
            return
        try:
            iw = max(1, int(pm.width() or 1))
            ih = max(1, int(pm.height() or 1))
            avail = max(1, self._side - 2 * self.BORDER_W)
            scaled = pm.scaled(avail, avail, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._img_lab.setPixmap(scaled)
        except Exception:
            pass

    def clear_image(self):
        try:
            self._img_lab.clear()
            self._img_lab.setText(self._empty_text)
        except Exception:
            pass
        try:
            self.setProperty('empty', True)
        except Exception:
            pass

    def set_selected(self, selected: bool):
        try:
            self.setProperty('selected', bool(selected))
            self.style().unpolish(self)
            self.style().polish(self)
        except Exception:
            pass

    def mousePressEvent(self, event):
        try:
            is_empty = bool(self.property('empty'))
        except Exception:
            is_empty = False
        if is_empty:
            try:
                event.accept()
            except Exception:
                pass
            return
        try:
            btn = event.button()
            mods = QApplication.keyboardModifiers()
            if btn == Qt.LeftButton:
                if mods & Qt.ControlModifier:
                    self._owner._toggle_image_selection(int(self._idx))
                else:
                    self._owner._select_only(int(self._idx))
                try:
                    event.accept()
                except Exception:
                    pass
                return
            if btn == Qt.RightButton:
                self._owner._on_batch_cell_right_clicked(int(self._idx), event.globalPos())
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        return super().mousePressEvent(event)
