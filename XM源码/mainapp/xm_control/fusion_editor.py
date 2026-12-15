"""Floating library and inspector around the native XM Qt Quick canvas."""
from PySide6.QtCore import Qt, QEvent, QPoint, QSize, QTimer
from PySide6.QtWidgets import (QDialog, QFrame, QLabel, QLineEdit, QMenu, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from mainapp import ui
from mainapp.qml_canvas.quick_view import SCALE_BASE
from .fusion_style import ACCENT, INK, MUTED, button, font, icon, shadow
from .fusion_inspector import Inspector

GROUPS = (
    ("识别", (("图片", "图片条件", "image"), ("颜色", "颜色条件", "palette"),
             ("OCR", "OCR 条件", "ocr"), ("场景", "多场景识别", "layers"))),
    ("操作", (("鼠标", "鼠标操作", "mouse"), ("键盘", "键盘操作", "keyboard"),
             ("延迟", "间隔延迟", "clock"))),
    ("流程", (("稳定", "等待画面稳定", "monitor"), ("调用", "子工作流", "workflow"))),
)
GLYPHS = {"启停": "play", "返回": "stop", "中转": "link", "录制": "film",
          "组合": "layers", "顺序": "list", "变化": "scan", "进度": "activity", "系统": "settings"}


class Card(QPushButton):
    def __init__(self, library, key, title, glyph):
        super().__init__("  " + title)
        self.setProperty("card", True)
        self.setAccessibleName(title)
        self.setCheckable(True)
        self.library, self.key, self.glyph = library, key, glyph
        self._canonical, self.comp_lib = key, library.host.comp_library
        self.setIconSize(QSize(26, 26))
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(44)
        self._start = None
        self.clicked.connect(lambda: library.insert(key))
        self.mark(False)

    def mark(self, selected):
        self.setChecked(selected)
        self.setIcon(icon(self.glyph, ACCENT if selected else INK, 26))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._start = event.position()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (self._start is not None and event.buttons() & Qt.LeftButton and
                (event.position()-self._start).manhattanLength() > 6):
            self._start = None
            self.setDown(False)
            if self.library.ready(drag=True):
                ui.DraggableButton.start_drag(self, event)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._start = None
        super().mouseReleaseEvent(event)


class Library(QFrame):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor, self.host = editor, editor.host
        self.setObjectName("xmLibrary")
        self.setStyleSheet("""
          #xmLibrary {background:white;border:1px solid #edeff4;border-radius:18px;}
          #xmLibrary QStackedWidget,#xmLibrary QScrollArea,#xmLibrary #cards {border:0;background:white;}
          #xmLibrary #cards QLabel {color:#62697b;background:white;border:0;}
          #xmLibrary QLabel[rule="true"] {background:#e3e6ee; border:0;}
          #xmLibrary #query {font:19px 'Microsoft YaHei UI'; background:#f6f7f9;
            color:#161a25;padding:0 9px;border:1px solid #d5dae5;border-radius:11px;}
          #xmLibrary #query:focus {border:1px solid #5364ff;}
          #xmLibrary QPushButton[kind],#xmLibrary QPushButton[card] {font:21px 'Microsoft YaHei UI';
            border:0;margin:0;padding:0;color:#10141d;background:white;}
          #xmLibrary QPushButton[card] {padding-left:17px;text-align:left;border-radius:10px;}
          #xmLibrary QPushButton[card]:hover,#xmLibrary QPushButton[kind]:hover {background:#f3f5ff;}
          #xmLibrary QPushButton[card]:checked {background:#e2e6ff;}
          #xmLibrary QPushButton[kind="tab"]:checked {border-bottom:2px solid #4e5eff;color:#4e5eff;}
          #xmLibrary QPushButton[kind="prefs"] {text-align:left;border-radius:9px;font-size:18px;}
          #xmLibrary QScrollBar:vertical {background:transparent;width:5px;}
          #xmLibrary QScrollBar::handle:vertical {background:#e6e8ef;min-height:28px;border-radius:2px;}
          #xmLibrary QScrollBar::sub-line:vertical,#xmLibrary QScrollBar::add-line:vertical {height:0;}
        """)
        shadow(self)
        self.tabs = []
        for n, title in enumerate(("卡片库", "工作流")):
            b = button(" " + title, lambda i=n: self.select(i), kind="tab")
            b.setParent(self)
            b.setIconSize(QSize(25, 25))
            b.setCheckable(True)
            self.tabs.append(b)
        self.stack = QStackedWidget(self)
        page = QWidget()
        page.setObjectName("xmCardTab")
        page.setStyleSheet("#xmCardTab{background:white;}")
        self.stack.addWidget(page)
        self.stack.addWidget(self.host.script_list)
        self.query = QLineEdit(page)
        self.query.setObjectName("query")
        self.query.setClearButtonEnabled(True)
        self.query.setPlaceholderText("搜索卡片")
        self.query.addAction(icon("search", MUTED, 21), QLineEdit.LeadingPosition)
        self.query.textChanged.connect(self.search)
        self.query.returnPressed.connect(self.first)
        self.scroller = QScrollArea(page)
        self.scroller.setWidgetResizable(True)
        self.scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("cards")
        self.scroller.setWidget(content)
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self.sections = []
        self.cards = {}
        self.labels = {}
        self.active_key = None
        remaining = {v: k for k, v in self.host.comp_library.display_to_spec.items()}
        for key in ("组合","顺序"):
            if key in ui.NODE_SPECS:
                remaining.setdefault(key,key)
        for title, items in GROUPS:
            for key, _, _ in items:
                remaining.pop(key, None)
        extra = tuple((key, text, GLYPHS.get(key, "box")) for key, text in remaining.items())
        for title, entries in GROUPS + (("更多卡片", extra),):
            group = QWidget()
            rows = QVBoxLayout(group)
            rows.setContentsMargins(0, 0, 0, 0)
            rows.setSpacing(5)
            divider = QLabel()
            divider.setStyleSheet("background:#e2e5ed; border:none;")
            divider.setFixedHeight(1)
            rows.addWidget(divider)
            heading = QLabel(" " + title)
            heading.setFont(font(19))
            heading.setFixedHeight(39)
            rows.addWidget(heading)
            buttons = []
            for key, name, glyph in entries:
                item = Card(self, key, name, glyph)
                rows.addWidget(item)
                buttons.append(item)
                self.labels[key] = (name, glyph)
                self.cards[key] = item
            rows.addSpacing(17 if title != "流程" else 36)
            self.sections.append((group, divider, buttons))
            column.addWidget(group)
        self.empty = QLabel("没有匹配的卡片")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setFont(font(17))
        column.addWidget(self.empty)
        column.addStretch()
        self.rule = QLabel(self)
        self.rule.setProperty("rule", True)
        self.prefs = button("  设置", lambda: editor.navigate("settings"), "settings", kind="prefs", size=24)
        self.prefs.setParent(self)
        self.select(0)
        self.search("")

    def select(self, index):
        if index == 1:
            self.tabs[1].setChecked(False)
            self.host.fusion.open("library")
            return
        self.stack.setCurrentIndex(index)
        for i, b in enumerate(self.tabs):
            b.setChecked(i == index)
            b.setIcon(icon(("layers", "workflow")[i], ACCENT if i == index else MUTED, 25))

    def resizeEvent(self, event):
        width, height = self.width(), self.height()
        half = width//2
        tight=width<255
        for i, b in enumerate(self.tabs):
            b.setGeometry((6 if tight else 17)+i*half,4,half-(12 if tight else 32),55)
            b.setStyleSheet("font-size:15px" if tight else "")
            b.setIconSize(QSize(16,16) if tight else QSize(25,25))
        for item in self.cards.values():
            item.setStyleSheet("font-size:15px;padding-left:5px" if tight else "")
            item.setIconSize(QSize(18,18) if tight else QSize(26,26))
            item.setFixedHeight(32 if tight else 44)
        self.query.setStyleSheet("font-size:14px;padding:0 3px" if tight else "")
        self.prefs.setStyleSheet("font-size:15px" if tight else "")
        self.stack.setGeometry(18, 71, width-33, height-139)
        self.query.setGeometry(2, 5, width-39, 42)
        self.scroller.setGeometry(0, 65, width-33, height-211)
        self.rule.setGeometry(18, height-63, width-38, 1)
        self.prefs.setGeometry(22, height-56, width-44, 43)

    def search(self, query):
        needle = query.casefold().strip()
        seen = False
        for group, divider, items in self.sections:
            visible = False
            for item in items:
                show = needle in (item.key + item.text()).casefold()
                item.setVisible(show)
                visible |= show
            divider.setVisible(seen)
            group.setVisible(visible)
            seen |= visible
        self.empty.setVisible(not seen)
        self.scroller.verticalScrollBar().setValue(0)

    def first(self):
        for key, item in self.cards.items():
            if item.isVisible():
                self.insert(key)
                break

    def ready(self, drag=False):
        if not self.host.active_script:
            self.select(1)
            self.host.status.showMessage("请先新建或打开工作流", 4000)
            return False
        try:
            if drag:
                # Native drag starts with a button held. The MCP idle check rejects
                # precisely that state, so check the run lock directly here.
                if self.host.scene.engine_locked or self.editor.controls.manager.active_scripts():
                    raise ValueError("运行期间不能添加卡片")
            else:
                self.editor.controls.canvas.require_idle()
            return True
        except ValueError as exc:
            self.host.status.showMessage(str(exc), 4000)
            return False

    def insert(self, key):
        if self.host.fusion.page_id()=="actions" and not self.host.fusion.switch(0):
            return
        self.highlight(self.active_key, force=True)
        if not self.ready():
            return
        w = self.host
        pos = w.scene._get_fast_place_position(w.active_script, w.view)
        node = w.scene.add_node(key, pos, w.active_script)
        if node:
            w.scene.clearSelection()
            node.setSelected(True)
            w.view._request_full_refresh()
            self.editor.refresh()
            self.editor.fit()

    def highlight(self, key, force=False):
        if force or self.active_key != key:
            self.active_key = key
            for name, item in self.cards.items():
                item.mark(name == key)


class FusionEditor(QWidget):
    def __init__(self, controls, navigate):
        super().__init__()
        self.controls, self.navigate = controls, navigate
        self.host = w = controls.window
        self.view = w.view
        self.view.setParent(self)
        self.view.set_fusion(True)
        self.view.show()
        self.dragging = False
        self.view.viewport().installEventFilter(self)
        self.script = None
        self.library = Library(self)
        self.inspector = Inspector(self)
        self.palette = QFrame(self)
        self.palette.setObjectName("palette")
        self.palette.setStyleSheet("""
            #palette {background:white;border:1px solid #e6e9ee;border-radius:17px;}
            #palette QPushButton {border:0;background:transparent;border-radius:9px;padding:0;}
            #palette QPushButton:hover {background:#ecefff;}
            #palette QPushButton:checked {background:#5162ff;}
            #palette QLabel {background:#e2e5ec;}
        """)
        shadow(self.palette)
        self.buttons = []
        for i, (fn, glyph, tip) in enumerate(((lambda: self.pan(False), "cursor", "选择"),
                   (lambda: self.pan(True), "hand", "平移画布"),
                   (w.act_edge_straight.trigger, "link", "切换直线与曲线"),
                   (self.fit, "scan", "适应可见画布"), (self.note, "note", "编辑卡片注释"))):
            b = button("", fn, glyph, size=26, tip=tip)
            b.setParent(self.palette)
            b.setCheckable(i < 2)
            self.buttons.append(b)
        self.line = QLabel(self.palette)
        self.pan(False)
        self.welcome = QFrame(self)
        self.welcome.setObjectName("welcome")
        self.welcome.setStyleSheet("""
            #welcome{background:white;border:1px solid #e3e7f2;border-radius:18px;}
            #welcome QLabel {background:transparent;border:none;color:#182034;}
            #welcome QPushButton {background:#f0f2fa;border:0;color:#35415c;border-radius:10px;
                font:17px 'Microsoft YaHei UI';}
            #welcome QPushButton:hover {background:#e6eaff;}
            #welcome QPushButton[kind="create"] {background:#5162ff;color:white;}
            #welcome QPushButton[kind="create"]:hover {background:#3f4fe8;}
        """)
        shadow(self.welcome)
        heading = QLabel("开始编排", self.welcome)
        heading.setFont(font(24, True))
        heading.setGeometry(30, 20, 250, 40)
        help_text = QLabel("新建工作流，或从左侧工作流列表继续编辑。", self.welcome)
        help_text.setFont(font(16))
        help_text.setStyleSheet("QLabel{color:#656d81;}")
        help_text.setGeometry(30, 64, 378, 34)
        self.create = button(" 新建工作流", w.act_new.trigger, "plus", color="white", kind="create")
        self.create.setParent(self.welcome)
        self.create.setGeometry(30, 119, 174, 45)
        choose = button(" 工作流列表", lambda: self.library.select(1), "workflow")
        choose.setParent(self.welcome)
        choose.setGeometry(217, 119, 174, 45)
        self.zoom = button("", self.zoom_menu, "search", size=22, tip="画布缩放")
        self.zoom.setParent(self)
        self.zoom.setStyleSheet("QPushButton{background:white;color:#1d2030;font:18px 'Microsoft YaHei UI';"
                                "padding:0 19px 0 0;border:1px solid #e0e3ea;border-radius:11px;}"
                                "QPushButton:hover{background:#f0f2ff;}")
        self.arrow = QLabel(self.zoom)
        self.arrow.setStyleSheet("background:transparent;border:0;")
        self.arrow.setPixmap(icon("chevron-down", MUTED, 18).pixmap(18))
        self.arrow.setGeometry(105, 9, 21, 22)
        self.arrow.setAttribute(Qt.WA_TransparentForMouseEvents)
        shadow(self.zoom, 10)
        self.host.scene.selectionChanged.connect(self.selection)
        self.fit_next = QTimer(self, singleShot=True)
        self.fit_next.timeout.connect(self.fit)

    def selection(self):
        if self.isVisible():
            self.refresh()

    def refresh(self):
        w = self.host
        if self.view._empty_overlay is not None and not self.view._empty_overlay.isHidden():
            self.view._empty_overlay.hide()
        self.welcome.setVisible(not w.active_script)
        if self.script != w.active_script:
            self.script = w.active_script
            if self.script:
                self.fit_next.start(40)
        nodes = w._selected_nodes()
        node = nodes[0] if len(nodes) == 1 else None
        self.library.highlight(node.spec.name if node else None)
        if node:
            self.inspector.display(node, *self.library.labels.get(node.spec.name, (node.spec.name, "box")))
        else:
            self.inspector.node = self.inspector.key = None
        if self.inspector.isHidden() == bool(node):
            self.inspector.setVisible(bool(node))
            self.arrange()
        self.zoom.setText(f"  {round(100*self.view._zoom/SCALE_BASE)}%")

    def fit(self):
        if self.host.scene.nodes:
            self.view.fit_fusion(self.library.width()+34, 24,
                                 self.inspector.width()+34 if not self.inspector.isHidden() else 24, 110)

    def note(self):
        nodes = self.host._selected_nodes()
        if len(nodes) != 1 or self.host.scene.engine_locked:
            self.host.status.showMessage("请在停止运行后选择一张卡片", 3000)
            return
        node = nodes[0]
        dlg = ui.AnnotationEditDialog(self.view, text=node._annotation)
        if (dlg.exec() == QDialog.Accepted and self.host.scene.nodes.get(node.node_id) is node
                and not self.host.scene.engine_locked):
            node._annotation = dlg.get_text().strip()
            self.host._mark_dirty()
            self.view._request_full_refresh()

    def zoom_menu(self):
        menu = QMenu(self)
        for percent in (25, 50, 75, 100, 125, 150, 200):
            menu.addAction(f"{percent}%", lambda checked=False, p=percent: self.view._apply_zoom_at(
                p*SCALE_BASE/100/self.view._zoom, self.view.width()/2, self.view.height()/2))
        menu.addAction("适应画布", self.fit)
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(self.zoom.mapToGlobal(QPoint(0, -menu.sizeHint().height())))

    def pan(self, enabled):
        for i, glyph in enumerate(("cursor", "hand")):
            b = self.buttons[i]
            b.setChecked(i == int(enabled))
            b.setIcon(icon(glyph, "white" if b.isChecked() else INK, 26))
        self.view.viewport().setCursor(Qt.OpenHandCursor if enabled else Qt.ArrowCursor)

    def eventFilter(self, obj, event):
        if obj is self.view.viewport() and hasattr(self, "buttons") and len(self.buttons) > 1:
            if self.buttons[1].isChecked():
                kind = event.type()
                if kind == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                    self.dragging = True
                    self.view._begin_pan(event.position().x(), event.position().y())
                    return True
                if kind == QEvent.MouseMove and self.dragging:
                    self.view._update_pan(event.position().x(), event.position().y())
                    return True
                if kind == QEvent.MouseButtonRelease and self.dragging:
                    self.dragging = False
                    self.view._end_pan()
                    return True
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        self.view.setGeometry(self.rect())
        self.arrange()
        if self.script and event.oldSize().isValid() and event.size() != event.oldSize():
            self.fit_next.start(75)

    def arrange(self):
        width, height = self.width(), self.height()
        left = max(260, min(298, round(width*.18)))
        right = max(278, min(377, round(width*.23)))
        self.welcome.setGeometry((width+left-420)//2, (height-214)//2, 421, 194)
        self.library.setGeometry(11, 17, left, height-40)
        self.inspector.setGeometry(width-right-10, 17, right, height-40)
        limit = width - (right+18 if not self.inspector.isHidden() else 12)
        zoom_x = left+22
        span = min(356, limit-zoom_x-6)
        x = max(zoom_x, min(width//2-span//2, limit-span))
        if x < zoom_x+145:
            self.zoom.setGeometry(zoom_x, height-146, 135, 41)
        else:
            self.zoom.setGeometry(zoom_x, height-77, 135, 41)
        self.palette.setGeometry(x, height-96, span, 61)
        for i, b in enumerate(self.buttons):
            b.setGeometry(round((18+61*i+(31 if i>=3 else 0))*span/356), 10, round(46*span/356), 40)
        self.line.setGeometry(round(209*span/356), 16, 1, 29)
