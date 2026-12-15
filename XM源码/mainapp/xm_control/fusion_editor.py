"""Floating library and inspector around the native XM Qt Quick canvas."""
from PySide6.QtCore import Qt, QEvent, QPoint, QSize, QTimer
from PySide6.QtWidgets import (QDialog, QFrame, QLabel, QLineEdit, QMenu, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from mainapp import ui
from mainapp.qml_canvas.quick_view import SCALE_BASE
from .fusion_style import ACCENT, INK, MUTED, button, font, icon, shadow
from .fusion_inspector import Inspector
from .fusion_motion import Tween, Button

GROUPS = (
    ("识别", (("图片", "图片条件", "image"), ("颜色", "颜色条件", "palette"),
             ("OCR", "OCR 条件", "ocr"), ("场景", "多场景识别", "layers"))),
    ("操作", (("鼠标", "鼠标操作", "mouse"), ("键盘", "键盘操作", "keyboard"),
             ("延迟", "间隔延迟", "clock"))),
    ("流程", (("稳定", "等待画面稳定", "monitor"), ("调用", "子工作流", "workflow"))),
)
GLYPHS = {"启停": "play", "返回": "stop", "中转": "link", "录制": "film",
          "组合": "layers", "顺序": "list", "变化": "scan", "进度": "activity", "系统": "settings"}


class Card(Button):
    def __init__(self, library, key, title, glyph):
        super().__init__("  " + title)
        self.setProperty("card", True)
        self.setAccessibleName(title)
        self.setCheckable(True)
        self.library, self.key, self.glyph = library, key, glyph
        self._canonical, self.comp_lib = key, library.host.comp_library
        self.setIconSize(QSize(19,19))
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(34)
        self._start = None
        self.clicked.connect(lambda: library.insert(key))
        self.mark(False)

    def mark(self, selected):
        self.setChecked(selected)
        self.setIcon(icon(self.glyph, ACCENT if selected else INK, 19))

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
          #xmLibrary #query {font:15px 'Microsoft YaHei UI'; background:#f6f7f9;
            color:#161a25;padding:0 9px;border:1px solid #d5dae5;border-radius:11px;}
          #xmLibrary #query:focus {border:1px solid #5364ff;}
          #xmLibrary QPushButton[kind],#xmLibrary QPushButton[card] {font:16px 'Microsoft YaHei UI';
            border:0;margin:0;padding:0;color:#10141d;background:white;}
          #xmLibrary QPushButton[card] {padding-left:10px;text-align:left;border-radius:10px;}
          #xmLibrary QPushButton[card]:hover,#xmLibrary QPushButton[kind]:hover {background:#f3f5ff;}
          #xmLibrary QPushButton[card]:checked {background:#e2e6ff;}
          #xmLibrary QPushButton[kind="tab"]:checked {border-bottom:2px solid #4e5eff;color:#4e5eff;}
          #xmLibrary QPushButton[kind="prefs"] {text-align:left;border-radius:9px;font-size:15px;padding-left:10px;}
          #xmLibrary QPushButton[kind="group"] {text-align:left;padding:0 5px;font-size:13px;color:#5c667c;border-radius:5px;}
          #xmLibrary QPushButton[kind="fold"] {border-radius:8px;}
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
        self.query.addAction(icon("search", MUTED, 17), QLineEdit.LeadingPosition)
        self.query.textChanged.connect(self.search)
        self.query.returnPressed.connect(self.first)
        self.scroller = QScrollArea(page)
        self.scroller.setWidgetResizable(True)
        self.scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("cards")
        self.scroller.setWidget(content)
        self.sections = []
        self.cards = {}
        self.labels = {}
        self.active_key = None
        self.index = self.host.fusion.index
        prefs = self.index.prefs
        self.collapsed = prefs.get("cards_collapsed") is True
        self.width_tween = Tween(self, self.reflow, float(not self.collapsed))
        folded = prefs.get("card_groups",[])
        self.folded = set(x for x in folded if isinstance(x,str)) if isinstance(folded,list) else set()
        remaining = {v: k for k, v in self.host.comp_library.display_to_spec.items()}
        for key in ("组合","顺序"):
            if key in ui.NODE_SPECS:
                remaining.setdefault(key,key)
        for title, items in GROUPS:
            for key, _, _ in items:
                remaining.pop(key, None)
        extra = tuple((key, text, GLYPHS.get(key, "box")) for key, text in remaining.items())
        self.content = content
        for title, entries in GROUPS + (("更多卡片", extra),):
            head = button(title, lambda name=title:self.toggle_group(name),kind="group",size=14)
            head.setParent(content)
            head.setToolTip("展开或收起"+title)
            line = QFrame(content)
            line.setStyleSheet("background:#e6eaf1;border:0")
            bucket = QWidget(content)
            buttons = []
            for key,name,glyph in entries:
                item = Card(self,key,name,glyph)
                item.setParent(bucket)
                buttons.append(item)
                self.labels[key]=(name,glyph)
                self.cards[key]=item
            tween = Tween(bucket,lambda _:self.layout_cards(),float(title not in self.folded),155)
            self.sections.append((title,head,line,bucket,buttons,tween))
        self.empty = QLabel("没有匹配的卡片", content)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setFont(font(14))
        self.rule = QLabel(self)
        self.rule.setProperty("rule", True)
        self.fold = button("",self.toggle,"panel-left-close",kind="fold",size=18,tip="收起卡片库")
        self.fold.setParent(self)
        self.fold.setShortcut("Ctrl+B")
        self.prefs = button("  设置", lambda: editor.navigate("settings"), "settings", kind="prefs", size=19,tip="软件设置")
        self.prefs.setParent(self)
        self.rail = None
        self.select(0)
        self.scroller.viewport().installEventFilter(self)
        self.search("")

    def reflow(self, _):
        if self.parentWidget() is self.editor:
            self.editor.arrange()
        else:
            self.parentWidget().resized()

    def toggle(self):
        self.collapsed = not self.collapsed
        self.index.remember("cards_collapsed",self.collapsed)
        self.width_tween.move(not self.collapsed)

    def toggle_group(self, title):
        if self.query.text().strip():
            self.query.clear()
        if title in self.folded:
            self.folded.remove(title)
        else:
            self.folded.add(title)
        self.index.remember("card_groups",sorted(self.folded))
        for name,head,line,bucket,buttons,tween in self.sections:
            if name == title:
                tween.move(name not in self.folded)
                self.layout_cards()
                return

    def select(self, index):
        if index == 1:
            self.tabs[1].setChecked(False)
            self.host.fusion.open("library")
            return
        if self.rail and self.collapsed:
            self.toggle()
        self.stack.setCurrentIndex(0)
        for i, b in enumerate(self.tabs):
            b.setChecked(i == 0)
            b.setIcon(icon(("layers","workflow")[i], ACCENT if i==0 else MUTED,18))

    def resizeEvent(self, event):
        self.arrange()

    def arrange(self):
        width,height=self.width(),self.height()
        mini=width < 160
        self.fold.setGeometry(8,6,36,34)
        self.fold.setIcon(icon("chevrons-right" if self.collapsed else "chevrons-left",INK,19))
        self.fold.setToolTip("展开卡片库" if self.collapsed else "收起卡片库")
        self.fold.setAccessibleName(self.fold.toolTip())
        self.rail=mini
        for i,b in enumerate(self.tabs):
            name=("卡片库","工作流")[i]
            b.setText("" if mini else (" "+name if width>=208 else name))
            b.setIconSize(QSize(18,18) if mini or width>=208 else QSize(0,0))
            b.setToolTip(name)
            b.setAccessibleName(name)
            half=(width-50)//2
            b.setGeometry(7,44+36*i,38,34) if mini else b.setGeometry(44+half*i,4,half,36)
        self.stack.setGeometry(0,116 if mini else 48,width,height-(164 if mini else 96))
        self.query.setVisible(not mini)
        self.query.setGeometry(12,0,width-24,34)
        self.scroller.setGeometry(3 if mini else 8,0 if mini else 42,width-(6 if mini else 16),height-(164 if mini else 138))
        self.rule.setGeometry(9,height-48,width-18,1)
        self.prefs.setText("" if mini else "  设置")
        self.prefs.setGeometry(7,height-41,width-14,34)
        self.prefs.setStyleSheet("padding:0;text-align:center;" if mini else "")
        self.layout_cards()

    def eventFilter(self, obj, event):
        if event.type()==QEvent.Resize and obj is self.scroller.viewport():
            self.layout_cards()
        return super().eventFilter(obj,event)

    def layout_cards(self):
        if not hasattr(self,"rail"):
            return
        mini=self.rail
        needle="" if mini else self.query.text().strip().casefold()
        width=self.scroller.viewport().width()
        y=0
        for title,head,line,bucket,buttons,tween in self.sections:
            top=0
            for item in buttons:
                label=item.accessibleName()
                show=needle in (item.key+label).casefold()
                item.setVisible(show)
                if not show:
                    continue
                if item.property("mini")!=bool(mini):
                    item.setProperty("mini",bool(mini))
                    item.setText("" if mini else "  "+label)
                    item.setToolTip(label if mini else "点击或拖动添加"+label)
                    item.setStyleSheet("padding:0;text-align:center;" if mini else "")
                item.setGeometry(2,top,max(1,width-4),34)
                top+=36
            head.setVisible(top>0 and not mini)
            bucket.setVisible(top>0)
            line.setVisible(top>0 and y>0)
            if not top:
                continue
            line.setGeometry(6,y-4,max(1,width-12),1)
            if not mini:
                head.setGeometry(1,y,width-2,26)
                state=bool(needle or title not in self.folded)
                if head.property("expanded")!=state:
                    head.setProperty("expanded",state)
                    head.setIcon(icon("chevron-down" if state else "chevron-right",MUTED,14))
                y+=26
            h=round((top-2)*(1 if needle or mini else tween.value))
            bucket.setGeometry(0,y,width,h)
            bucket.setEnabled(bool(h))
            y+=h+8
        self.empty.setVisible(not y)
        self.empty.setGeometry(0,16,width,42)
        self.content.setMinimumHeight(y)

    def search(self, query):
        self.layout_cards()
        self.scroller.verticalScrollBar().setValue(0)

    def first(self):
        for key, item in self.cards.items():
            if item.isVisible() and item.isEnabled():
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
        width=w.fusion.index.prefs.get("panel_width",0)
        self.panel_width=width if type(width) is int and 310<=width<=510 else 0
        self.inspector = Inspector(self)
        self.palette = QFrame(self)
        self.palette.setObjectName("palette")
        self.palette.setStyleSheet("""
            #palette {background:white;border:1px solid #e6e9ee;border-radius:12px;}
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
            b = button("", fn, glyph, size=20, tip=tip)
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
        self.zoom = button("", self.zoom_menu, "search", size=17, tip="画布缩放")
        self.zoom.setParent(self)
        self.zoom.setStyleSheet("QPushButton{background:white;color:#1d2030;font:15px 'Microsoft YaHei UI';"
                                "padding:0 19px 0 0;border:1px solid #e0e3ea;border-radius:11px;}"
                                "QPushButton:hover{background:#f0f2ff;}")
        self.arrow = QLabel(self.zoom)
        self.arrow.setStyleSheet("background:transparent;border:0;")
        self.arrow.setPixmap(icon("chevron-down", MUTED, 15).pixmap(15))
        self.arrow.setGeometry(83, 6, 18, 21)
        self.arrow.setAttribute(Qt.WA_TransparentForMouseEvents)
        shadow(self.zoom, 10)
        self.host.scene.selectionChanged.connect(self.selection)
        self.fit_camera = None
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
            self.inspector.clear()
        if self.inspector.isHidden() == bool(node):
            self.inspector.setVisible(bool(node))
            if node:
                from .fusion_motion import reveal
                reveal(self.inspector,135,.3)
            self.arrange()
        self.zoom.setText(f"  {round(100*self.view._zoom/SCALE_BASE)}%")

    def fit(self):
        if self.host.scene.nodes:
            self.view.fit_fusion(self.library.width()+34, 24,
                                 self.inspector.width()+34 if not self.inspector.isHidden() else 24, 90)
            self.fit_camera = self.camera()

    def camera(self):
        return (self.view._zoom, self.view._panX, self.view._panY)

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
        fitted = self.script and self.fit_camera == self.camera()
        self.view.setGeometry(self.rect())
        self.arrange()
        if fitted and event.oldSize().isValid() and event.size()!=event.oldSize():
            self.fit_next.start(65)

    def arrange(self):
        width, height = self.width(), self.height()
        expanded = 212 if width<1120 else 240
        left = round(52+(expanded-52)*self.library.width_tween.value)
        right=min(max(310,width-602),self.panel_width or max(314,min(370,round(width*.25))))
        self.welcome.setGeometry((width+left-420)//2,(height-214)//2,421,194)
        if self.library.parentWidget() is self:
            self.library.setGeometry(12,12,left,height-24)
        self.inspector.setGeometry(width-right-12,12,right,height-24)
        limit = width-(right+22 if not self.inspector.isHidden() else 12)
        zoom_x=left+22
        span=min(274,limit-zoom_x-4)
        x=max(zoom_x,min(width//2-span//2,limit-span))
        self.zoom.setGeometry(zoom_x,height-(114 if x<zoom_x+118 else 63),107,34)
        self.palette.setGeometry(x,height-70,span,48)
        for i,b in enumerate(self.buttons):
            b.setGeometry(round((10+48*i+(22 if i>=3 else 0))*span/274),7,round(37*span/274),34)
        self.line.setGeometry(round(165*span/274),12,1,24)
