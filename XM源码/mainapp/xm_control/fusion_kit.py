"""Common Qt workspace components. Positions use logical pixels at the atlas reference size."""
from contextlib import contextmanager
from pathlib import Path
from PySide6.QtCore import Qt, QSize, QRectF, QPointF, QEvent, Signal, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath, QImage, QPixmap
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QCheckBox, QComboBox, QFrame,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
                               QAbstractItemView, QWidget, QVBoxLayout)
from .fusion_motion import Button, Tween
from .fusion_style import INK, MUTED, ACCENT, PAPER, BORDER, TINT, GREEN, font, icon, shadow

RED = "#d34044"
AMBER = "#b76515"
BLUE = "#3448ef"

STYLE = """
QWidget#fusionPage {background:#f5f6fa; color:#151924;}
#fusionPage QFrame[paper=true] {background:#fff; border:1px solid #dfe4ee; border-radius:16px;}
#fusionPage QLabel {background:transparent; border:0; color:#161b29;padding:0;margin:0;}
#fusionPage QFrame[line=true] {background:#e2e6ef;border:0;}
#fusionPage QPushButton {background:white; color:#1a1d2a; border:1px solid #cfd5e1;
                       border-radius:10px; padding:0 6px;margin:0;}
#fusionPage QPushButton[kind=plain],#fusionPage QPushButton[kind=tab],
#fusionPage QPushButton[kind=nav],#fusionPage QPushButton[kind=link] {border:0;background:transparent;}
#fusionPage QPushButton[kind=link] {color:#374bff;}
#fusionPage QPushButton[kind=nav] {text-align:left;padding-left:14px;}
#fusionPage QPushButton:hover {background:#eef0ff;border-color:#b9c1ff;}
#fusionPage QPushButton:pressed {background:#dfe4ff;}
#fusionPage QPushButton:checked,#fusionPage QPushButton[kind=tint] {background:#e4e8ff;color:#354bff;border:0;}
#fusionPage QPushButton[kind=tint]:hover {background:#d2d8ff;}
#fusionPage QPushButton[kind=tab] {border-radius:0;}
#fusionPage QPushButton[kind=tab]:checked {background:transparent;border-bottom:3px solid #4f61ff;color:#3d50ff;}
#fusionPage QPushButton[kind=primary] {border:0;color:white;background:#5163ff;}
#fusionPage QPushButton[kind=primary]:hover {background:#374de8;}
#fusionPage QPushButton[kind=primary]:pressed {background:#3244d5;}
#fusionPage QPushButton[kind=danger] {background:#ffeaea;color:#c13030;border:0;}
#fusionPage QPushButton[kind=danger]:hover {background:#ffdbdb;}
#fusionPage QPushButton:disabled {color:#939caf;background:#f2f4f8; border-color:#e1e5ef;}
#fusionPage QPushButton[kind=primary]:disabled {background:#e6e9f5;color:#8992ad;}
#fusionPage QComboBox,#fusionPage QLineEdit,#fusionPage QSpinBox,#fusionPage QDoubleSpinBox,
#fusionPage QPlainTextEdit,#fusionPage QTextEdit {background:#f8f9fc;color:#181c28;
                     border:1px solid #cfd6e4;border-radius:9px;padding:3px 11px;selection-background-color:#5264fe;}
#fusionPage QComboBox:focus,#fusionPage QLineEdit:focus,#fusionPage QSpinBox:focus {border-color:#5565ff;}
#fusionPage QComboBox:disabled,#fusionPage QLineEdit:disabled,#fusionPage QSpinBox:disabled {color:#7d869c;background:#f2f4f8;}
#fusionPage QComboBox::drop-down {width:32px; border:none; background:transparent;}
#fusionPage QSpinBox::up-button,#fusionPage QSpinBox::down-button {width:30px;border:0;background:transparent;}
#fusionPage QComboBox QAbstractItemView {color:#181c28;background:white;selection-background-color:#e4e8ff;
                                      selection-color:#263bc5;border:1px solid #d7ddea;padding:4px;}
#fusionPage QCheckBox,#fusionPage QRadioButton {background:transparent;color:#1c2334;spacing:8px;}
#fusionPage QAbstractScrollArea {background:#fff; border:none; border-radius:10px;}
#fusionPage QTableView,#fusionPage QTreeView,#fusionPage QListView {background:white; color:#182031;
                     border:0;outline:0;selection-background-color:#e6eaff;selection-color:#141b32;}
#fusionPage QTableView::item,#fusionPage QTreeView::item,#fusionPage QListView::item {
                     padding:2px 8px; border:0;border-bottom:1px solid #e6eaf1;}
#fusionPage QTableView::item:hover,#fusionPage QTreeView::item:hover,#fusionPage QListView::item:hover {background:#f1f4ff;}
#fusionPage QTableView::item:selected,#fusionPage QTreeView::item:selected,#fusionPage QListView::item:selected {
                     background:#e7eaff;color:#19223b;}
#fusionPage QHeaderView {background:white; border:0;}
#fusionPage QHeaderView::section {background:#f2f4f8;color:#555d70;padding:2px 9px;border:0;}
#fusionPage QHeaderView::section:first {border-top-left-radius:9px;border-bottom-left-radius:9px;}
#fusionPage QHeaderView::section:last {border-top-right-radius:9px;border-bottom-right-radius:9px;}
#fusionPage QScrollBar:vertical {background:transparent;width:7px;margin:0;}
#fusionPage QScrollBar:horizontal {background:transparent;height:7px;margin:0;}
#fusionPage QScrollBar::handle {background:#c6cdde;border-radius:3px;min-height:26px;min-width:26px;}
#fusionPage QScrollBar::add-line,#fusionPage QScrollBar::sub-line {height:0;width:0;}
#fusionPage QSlider {background:transparent;}
#fusionPage QSlider::groove:horizontal {height:7px;background:#e7eaf3;border-radius:3px;}
#fusionPage QSlider::handle:horizontal {width:20px;background:white;border:1px solid #cbd1e0;margin:-7px 0;border-radius:10px;}
#fusionPage QSlider::sub-page:horizontal {background:#5365ff;border-radius:3px;}
"""


def recolor(widget, fg=INK, bg="transparent", radius=0):
    widget.setStyleSheet(f"QLabel{{color:{fg};background:{bg};border:0;border-radius:{radius}px;}}")


def text(parent, value="", px=18, bold=False, color=INK, align=Qt.AlignLeft | Qt.AlignVCenter):
    obj = QLabel(str(value), parent)
    obj.setTextFormat(Qt.PlainText)
    obj.setFont(font(px, bold))
    obj.setAlignment(align)
    if color != INK:
        recolor(obj, color)
    return obj


def label_icon(parent, glyph, tint=INK, size=24, background=None):
    obj = text(parent, align=Qt.AlignCenter)
    obj.setPixmap(icon(glyph, tint, size).pixmap(size))
    if background:
        recolor(obj, tint, background, 10)
    obj._glyph = (glyph, tint, size)
    return obj


def btn(parent, title, fn=None, glyph="", kind="outline", *, tip="", tint=None, size=23, px=19):
    obj = Button((" " if glyph and title else "") + title, parent)
    obj.setProperty("kind", kind)
    obj.setAutoDefault(False)
    obj.setFont(font(px))
    obj.setCursor(Qt.PointingHandCursor)
    if tip or title:
        obj.setAccessibleName(tip or title)
        obj.setToolTip(tip or title)
    if glyph:
        color = tint or ("white" if kind == "primary" else RED if kind == "danger"
                         else ACCENT if kind in ("tint", "link") else INK)
        obj.setIcon(icon(glyph, color, size))
        obj.setIconSize(QSize(size, size))
        obj._symbol = size
    if fn:
        obj.clicked.connect(lambda checked=False: fn())
    return obj


def rule(parent):
    obj = QFrame(parent)
    obj.setProperty("line", True)
    return obj


def panel(parent, raised=False):
    obj = QFrame(parent)
    obj.setProperty("paper", True)
    if raised:
        shadow(obj, 13, 3)
    return obj


def line_edit(parent, prompt="", value="", search=False):
    obj = QLineEdit(str(value), parent)
    obj.setPlaceholderText(prompt)
    obj.setAccessibleName(prompt)
    obj.setFont(font(18))
    if search:
        obj.setClearButtonEnabled(True)
        obj.addAction(icon("search", MUTED, 21), QLineEdit.LeadingPosition)
    return obj


class Combo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.fillRect(self.width()-28, 4, 21, self.height()-8, QColor("#f8f9fc"))
        icon("chevron-down",MUTED,18).paint(p,self.width()-27,self.height()//2-9,18,18)
        p.end()


class Spin(QSpinBox):
    _step_width = 30

    def fit_value(self):
        # The edit, margins and stepper share one rectangle. Reserve the widest legal
        # value, including its sign and unit, before fitting the buttons to a small window.
        edit = self.lineEdit()
        fm = edit.fontMetrics()
        needed = max(fm.horizontalAdvance(self.prefix()+self.textFromValue(n)+self.suffix())
                     for n in (self.minimum(), self.maximum())) + 4
        room = self.width() - needed
        width = 30 if room >= 54 else 24 if room >= 36 else 18 if room >= 26 else 15
        if width == self._step_width:
            return
        self._step_width = width
        pad = {24: 8, 18: 5, 15: 2}.get(width, 0)
        self.setStyleSheet("" if width == 30 else (
            f"QSpinBox{{padding:0 0 0 {pad}px;}}"
            f"QSpinBox::up-button,QSpinBox::down-button{{width:{width}px;}}"))

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        h = self.height()//2
        width = self._step_width
        p.fillRect(self.width()-width+1, 4, width-5, self.height()-8, QColor("#f8f9fc"))
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(MUTED),1.6 if width >= 24 else 1.3))
        arm = min(5, width/5)
        for direction in (1,-1):
            x,y = self.width()-width/2-2,h+direction*max(2,h//4)
            p.drawPolyline([QPointF(x-arm,y),QPointF(x,y+direction*arm*.8),QPointF(x+arm,y)])
        p.end()


def select(parent, options, value=None):
    obj = Combo(parent)
    obj.setFont(font(18))
    for item in options:
        if isinstance(item, tuple):
            obj.addItem(item[0], item[1])
        else:
            obj.addItem(str(item), item)
    if value is not None:
        i = obj.findData(value)
        if i < 0:
            i = obj.findText(str(value))
        if i < 0:
            obj.addItem(str(value), value)
            i = obj.count()-1
        obj.setCurrentIndex(i)
    return obj


def integer(parent, value, low=0, high=3600000, suffix=""):
    obj = Spin(parent)
    obj.setRange(low, high)
    obj.setValue(int(value))
    obj.setSuffix(suffix)
    obj.setFont(font(18))
    obj.setKeyboardTracking(False)
    obj.setAccelerated(True)
    return obj


def row_layout(parent, gap=12, margin=0, vertical=False):
    layout = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(gap)
    return layout


def scroll_content(parent):
    scroll = QScrollArea(parent)
    body = QWidget()
    body.setObjectName("scrollBody")
    body.setStyleSheet("#scrollBody{background:white;}")
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setWidget(body)
    return scroll, body


def guarded(parent, fn, title="无法完成操作"):
    try:
        return fn()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, IndexError) as exc:
        QMessageBox.warning(parent, title, str(exc))
        return None


def ellipsis(obj, value, width=None):
    raw = str(value or "")
    obj.setToolTip(raw)
    obj.setText(obj.fontMetrics().elidedText(raw, Qt.ElideRight, max(12, width or obj.width())))


class Switch(QAbstractButton):
    def __init__(self, parent, title, checked=False):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(bool(checked))
        self.slide = Tween(self, lambda _: self.update(), float(bool(checked)), 140)
        self.toggled.connect(self.slide.move)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(title)
        self.setToolTip(title)

    def sizeHint(self):
        return QSize(56, 30)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if not self.isEnabled():
            p.setOpacity(.48)
        h = min(self.height(), self.width() * .57)
        x, y = 0, (self.height() - h)/2
        p.setBrush(QColor(ACCENT if self.isChecked() else "#d3d8e1"))
        p.drawRoundedRect(QRectF(x, y, self.width(), h), h/2, h/2)
        p.setBrush(Qt.white)
        p.drawEllipse(QRectF(3 + self.slide.value*(self.width()-h), y+3, h-6, h-6))
        if self.hasFocus():
            p.setPen(QPen(QColor("#3649c4"),1.4))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(1,y+1,self.width()-2,h-2),h/2,h/2)
        p.end()


class Segments(QFrame):
    changed = Signal(int)

    def __init__(self, parent, labels, index=0, tabs=False):
        super().__init__(parent)
        self.controls = []
        self.tabs = tabs
        self.group = QButtonGroup(self)
        layout = row_layout(self, 0, 0 if tabs else 3)
        if tabs:
            self.setStyleSheet("QFrame{background:transparent;border:0;}")
        else:
            self.setStyleSheet("QFrame{background:#f2f4fa;border:1px solid #dce1eb;border-radius:10px;}")
        for i, value in enumerate(labels):
            control = btn(self, value, kind="tab" if tabs else "plain")
            control.setCheckable(True)
            self.group.addButton(control, i)
            self.controls.append(control)
            layout.addWidget(control, 1)
        self.setIndex(index)
        self.group.idClicked.connect(self.changed.emit)

    def index(self):
        return self.group.checkedId()

    def setIndex(self, index):
        if index in range(len(self.controls)):
            self.controls[index].setChecked(True)

    def resizeEvent(self, event):
        for obj in self.controls:
            obj.setFixedHeight(max(22, self.height()-(0 if self.tabs else 6)))
            if not obj.icon().isNull():
                side=max(16,round(self.height()*.46))
                obj.setIconSize(QSize(side,side))
            obj.setFont(font(max(12, min(16, self.height()*.43))))


class Table(QTableWidget):
    """Single-selection, non-sorting table. Store keys on items, never infer identity from view text."""
    def __init__(self, parent, titles, widths, *, line=58, px=18):
        super().__init__(0, len(titles), parent)
        self.widths, self.line, self.px = widths, line, px
        self.setHorizontalHeaderLabels(titles)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setMouseTracking(True)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.verticalHeader().hide()
        self.horizontalHeader().setDefaultAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.horizontalHeader().setStretchLastSection(False)
        self.horizontalHeader().setMinimumSectionSize(24)
        self.setTextElideMode(Qt.ElideRight)
        self.configure(1)

    def configure(self, s):
        self.setFont(font(max(12, min(15, self.px*s))))
        self.horizontalHeader().setFont(font(max(12, min(15, self.px*s))))
        self.horizontalHeader().setFixedHeight(round(max(28, min(37, 47*s))))
        self.verticalHeader().setDefaultSectionSize(round(max(31, min(self.line*.76 if self.line < 78 else self.line, self.line*s))))
        self.setIconSize(QSize(min(22,round(29*s)), min(22,round(29*s))))
        self.columns()

    def columns(self):
        w = self.viewport().width()
        x=0
        for i, share in enumerate(self.widths):
            size=round(w*share/sum(self.widths)) if i<len(self.widths)-1 else max(1,w-x)
            self.setColumnWidth(i, size)
            x+=size

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.columns()

    def add(self, fields, key=None, *, glyph="", tint=ACCENT):
        i = self.rowCount()
        self.insertRow(i)
        for j, field in enumerate(fields):
            item = QTableWidgetItem(str(field))
            item.setToolTip(str(field))
            item.setData(Qt.UserRole, key)
            if not j and glyph:
                item.setIcon(icon(glyph, tint, 30))
            self.setItem(i, j, item)
        return i

    def selected(self):
        item = self.item(self.currentRow(), 0)
        return item.data(Qt.UserRole) if item else None

    def choose(self, key):
        for i in range(self.rowCount()):
            if self.item(i, 0).data(Qt.UserRole) == key:
                self.setCurrentCell(i, 0)
                return True
        return False


class Board(QWidget):
    """An atlas layout on a resizable Qt surface. Controls keep real focus, tab order and actions."""
    def __init__(self, shell, *, size=(1672, 875), parent=None):
        super().__init__(parent)
        self.shell = shell
        self.controls = shell.controls
        self.host = shell.host
        self.design = size
        self.setObjectName("fusionPage")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(STYLE)
        self.areas = []
        self.scale = self.sx = self.sy = 1.
        self.disposed = False

    def area(self, obj, x, y, w, h, px=None, bold=False):
        self.areas.append((obj, (x, y, w, h), px, bold))
        self.position(obj, (x, y, w, h), px, bold)
        return obj

    def position(self, obj, rect, px=None, bold=False):
        x, y, w, h = rect
        obj.setGeometry(round(x*self.sx), round(y*self.sy),
                        max(1, round(w*self.sx)), max(1, round(h*self.sy)))
        if px:
            limit = 21 if px >= 27 else 18 if px >= 23 else 16 if px >= 19 else 15
            size = max(12, min(limit, round(px*self.scale)))
            if self.scale < .7 and px <= 18:
                size = max(11, round(px*self.scale))
            obj.setFont(font(size, bold))
        if isinstance(obj, QSpinBox) and px:
            obj.lineEdit().setFont(obj.font())
            if isinstance(obj, Spin):
                obj.fit_value()
        if hasattr(obj, "_glyph"):
            glyph, tint, size = obj._glyph
            side = max(12, round(size*self.scale))
            obj.setPixmap(icon(glyph, tint, side).pixmap(side))
        if hasattr(obj, "_symbol"):
            side = max(13, min(21, round(obj._symbol*self.scale)))
            obj.setIconSize(QSize(side, side))
        if isinstance(obj, Table):
            obj.configure(self.scale)

    def title(self, parent, name, x, y, w, h=44, px=24, bold=True, color=INK):
        return self.area(text(parent, name, px, bold, color), x, y, w, h, px, bold)

    def action(self, parent, name, fn, x, y, w, h=45, glyph="", kind="outline", px=19, **kw):
        return self.area(btn(parent, name, fn, glyph, kind, **kw), x, y, w, h, px)

    def surface(self, x, y, w, h, raised=False):
        return self.area(panel(self, raised), x, y, w, h)

    def divider(self, parent, x, y, w, h=1):
        return self.area(rule(parent), x, y, w, h)

    def breadcrumb(self,title,glyph,origin="运行中心",back=None):
        if origin=="运行中心" and self.shell.tab()==1 and back is None:
            self.area(label_icon(self,glyph,INK,26),25,20,37,46)
            return self.title(self,title,75,13,530,59,26)
        self.back=self.action(self,origin,back or self.shell.back,22,18,148,52,"left","plain",21,size=26)
        self.divider(self,191,30,1,29)
        self.area(label_icon(self,glyph,INK,32),226,23,38,42)
        return self.title(self,title,278,14,530,60,29)

    def heading(self, title, width=500, *, back=True, y=12):
        if back:
            self.back = self.action(self, "", self.shell.back, 15, y+3, 50, 46, "back",
                                    "plain", tip="返回", size=26)
        return self.title(self, title, 76 if back else 30, y, width, 54, 26)

    def resizeEvent(self, event):
        self.sx = self.width()/self.design[0]
        self.sy = self.height()/self.design[1]
        self.scale = max(.56, min(1.3, self.sx, self.sy))
        for row in self.areas:
            self.position(*row)
        self.resized()

    def resize_surface(self,paper,x,width,design_width):
        # Restretch a content surface when a sibling rail is animated. Keep vertical
        # sizes, fonts and the icon column stable instead of scaling the entire page.
        paper.setGeometry(x,paper.y(),width,paper.height())
        original=self.sx
        try:
            self.sx=width/design_width
            for widget,rect,px,bold in self.areas:
                if widget is not paper and paper.isAncestorOf(widget):
                    self.position(widget,rect,px,bold)
        finally:
            self.sx=original

    def resized(self):
        pass

    def activate(self, visible):
        pass

    def leave(self):
        return True

    def shutdown(self):
        self.disposed = True
        self.activate(False)

    def info(self, value):
        self.shell.message(str(value))


class ImageView(QWidget):
    """Full frame with optional read-only overlay and client-coordinate ROI selection."""
    picked = Signal(object)
    clicked = Signal(object)

    def __init__(self, parent, empty="暂无画面"):
        super().__init__(parent)
        self.image = QImage()
        self.empty = empty
        self.boxes = []
        self.selecting = False
        self.begin = self.end = None
        self.zoom = 1.
        self.offset = QPointF()
        self.radius = 12
        self.backdrop = "#edf1f8"
        self.expand_button = None

    def expandable(self, fn, tip="点击查看大图", *, click=True):
        """Delegate opening to the owner, which retains the full resolution source."""
        self.expand_button = btn(self, "", fn, "scan", "outline", size=16, tip=tip)
        self.expand_button.setFixedSize(29, 29)
        self.expand_button.setStyleSheet("padding:0;border-radius:7px;background:rgba(255,255,255,230);")
        self.expand_button.setVisible(not self.image.isNull())
        self.expand_button.move(max(0,self.width()-35),6)
        if click:
            self.setToolTip(tip)
            self.setCursor(Qt.PointingHandCursor)
            self.clicked.connect(lambda point:fn())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.expand_button:
            self.expand_button.move(max(0,self.width()-35),6)

    def set_image(self, image):
        self.image = image.toImage() if isinstance(image, QPixmap) else image
        if self.image is None:
            self.image = QImage()
        if self.expand_button:
            self.expand_button.setVisible(not self.image.isNull())
        self.begin = self.end = None
        self.update()

    def target(self):
        if self.image.isNull():
            return QRectF()
        w, h = self.image.width(), self.image.height()
        ratio = min(self.width()/w, self.height()/h) * self.zoom
        r = QRectF(0, 0, w*ratio, h*ratio)
        r.moveCenter(QRectF(self.rect()).center()+self.offset)
        return r

    def local(self, pos, clamp=False):
        rect = self.target()
        if rect.isEmpty() or not clamp and not rect.contains(pos):
            return None
        x = round((pos.x()-rect.x())*self.image.width()/rect.width())
        y = round((pos.y()-rect.y())*self.image.height()/rect.height())
        return (max(0, min(x, self.image.width() if clamp else self.image.width()-1)),
                max(0, min(y, self.image.height() if clamp else self.image.height()-1)))

    def display_rect(self, box):
        r = self.target()
        if r.isEmpty():
            return QRectF()
        sx = r.width()/self.image.width()
        sy = r.height()/self.image.height()
        x,y,w,h = box
        return QRectF(r.x()+sx*x, r.y()+sy*y, sx*w, sy*h)

    def selection(self):
        if self.begin is None or self.end is None:
            return None
        x, y = self.begin
        a, b = self.end
        return (min(x,a), min(y,b), abs(x-a), abs(y-b))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = self.local(event.position())
            if pos is not None:
                if self.selecting:
                    self.begin = self.end = pos
                    self.update()
                else:
                    self.clicked.emit(pos)

    def mouseMoveEvent(self, event):
        if self.selecting and self.begin is not None:
            self.end = self.local(event.position(), True)
            self.update()

    def mouseReleaseEvent(self, event):
        if self.selecting and self.begin is not None:
            self.end = self.local(event.position(), True)
            box = self.selection()
            self.begin = self.end = None
            if box and min(box[2:]) > 1:
                self.picked.emit(box)
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)
            p.setClipPath(path)
            p.fillRect(self.rect(), QColor(self.backdrop))
            if self.image.isNull():
                p.setFont(font(17))
                p.setPen(QColor(MUTED))
                p.drawText(self.rect(), Qt.AlignCenter, self.empty)
                return
            p.drawImage(self.target(), self.image)
            boxes = list(self.boxes)
            if self.selection():
                boxes = [(self.selection(), "", ACCENT)]
            for box, label, tint in boxes:
                r = self.display_rect(box)
                if r.isEmpty():
                    continue
                p.setPen(QPen(QColor(tint), 2))
                p.setBrush(Qt.NoBrush)
                p.drawRect(r)
                p.setPen(QPen(QColor(tint), 5))
                length = min(15, r.width()/4, r.height()/4)
                for i in (-1, 1):
                    for j in (-1, 1):
                        a = r.center()+QPointF(i*r.width()/2, j*r.height()/2)
                        p.drawLine(a, a-QPointF(i*length, 0))
                        p.drawLine(a, a-QPointF(0, j*length))
                if label:
                    p.setFont(font(max(12, min(19, self.width()/48)), True))
                    width = p.fontMetrics().horizontalAdvance(label)+20
                    tag = QRectF(max(0, min(self.width()-width, r.right()-width)), max(0, r.top()-34), width, 29)
                    p.setBrush(QColor("#115042" if tint == "#60f8a7" else tint))
                    p.setPen(Qt.NoPen)
                    p.drawRoundedRect(tag, 5, 5)
                    p.setPen(Qt.white)
                    p.drawText(tag, Qt.AlignCenter, label)
        finally:
            p.end()
