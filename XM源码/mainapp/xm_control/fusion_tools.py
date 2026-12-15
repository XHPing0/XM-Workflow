"""Tool launcher for the XM light workspace. The six PNGs are only the tool glyphs."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QFrame, QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton,
    QScrollArea, QWidget,
)

from mainapp.script_engine.services.pathfinding import CARD_KIND, PARAM_KIND, is_pathfinding_card
from .fusion_motion import Button,Tween,reveal
from .fusion_style import ACCENT, BORDER, INK, MUTED, PAPER, TINT, binding, font, icon, mcp_text, shadow


_CATEGORIES = (
    ("全部工具", "grid-2x2"), ("视觉识别", "crosshair"),
    ("录制与寻路", "mouse"), ("构建发布", "box"),
)
_TOOLS = (
    ("window", 1, "窗口绑定", "选择窗口和采集区域", "绑定 窗口设置 捕获 截图 window"),
    ("recognition", 1, "视觉工作台", "图片、OCR 与颜色识别", "单卡 模板 识别测试 取色 图片 文字 框选"),
    ("yolo", 1, "YOLO 工作台", "标注数据与训练模型", "数据集 预训练 自动标注"),
    ("actions", 2, "键鼠录制", "录制和编辑操作序列", "键盘 鼠标 回放 动作 jslz"),
    ("routes", 2, "寻路地图", "编辑路线与目标点", "路线 导航 障碍物 道路 地图 pfz"),
    ("package", 3, "EXE 打包", "构建独立运行程序", "发布 导出 便携版 编译"),
)
_SHORTCUTS = (("manager", "运行管理", "monitor-play"), ("history", "历史回放", "history"),
              ("settings", "软件设置", "settings"))
_RECOGNITION = ("图片", "OCR", "颜色")


def _pick_card(controls, tool):
    """Let the user explicitly choose an existing card or create one for its resources."""
    window, canvas = controls.window, controls.canvas
    scene = window.scene
    canvas.require_idle()
    script = canvas.name
    if not script or script != scene.active_workflow_name:
        raise ValueError("请先在编排页新建或打开工作流，再选择卡片。")
    mapping = {
        "recognition": ("视觉工作台", {"图片": "图片条件", "OCR": "OCR 条件", "颜色": "颜色条件"}),
        "actions": ("键鼠录制", {"录制": "键鼠录制卡片"}),
        "routes": ("寻路地图", {"录制": "寻路录制卡片"}),
    }
    label, kinds = mapping[tool]
    labels = []
    choices = {}
    current = 0
    for node in scene.nodes.values():
        if node.spec.name not in kinds:
            continue
        if node.spec.name == "录制" and is_pathfinding_card(node.params) != (tool == "routes"):
            continue
        if node.isSelected():
            current = len(labels)
        text = f"#{node.node_id}　{node.effective_title()}"
        labels.append(text)
        choices[text] = (node.node_id, node)
    create = {"新建" + title: kind for kind, title in kinds.items()}
    chosen, ok = QInputDialog.getItem(window, label, "选择当前工作流中的卡片",
                                       labels + list(create), current, False)
    if not ok:
        return None
    canvas.require_idle()
    if canvas.name != script or scene.active_workflow_name != script or window.scene is not scene:
        raise ValueError("工作流已切换，请重新选择。")
    if chosen in choices:
        card_id, node = choices[chosen]
        if scene.nodes.get(card_id) is not node:
            raise ValueError("卡片已更改，请重新选择。")
        return node
    position = scene._get_fast_place_position(script, window.view)
    params = {PARAM_KIND: CARD_KIND} if tool == "routes" else {}
    node = scene.add_node(create[chosen], position, script, initial_params=params)
    if node is None:
        raise ValueError("未能创建卡片，请先检查当前工作流。")
    return node


def open_recognition(controls, node=None):
    """Open native single-card test settings without acquiring or sending any input."""
    try:
        if node is None:
            node = _pick_card(controls, "recognition")
            if node is None:
                return
        controls.canvas.require_idle()
        window = controls.window
        if node.spec.name not in _RECOGNITION or window.scene.nodes.get(node.node_id) is not node:
            raise ValueError("请选择当前工作流里的图片条件、OCR 条件或颜色条件卡片。")
        if getattr(window,"fusion",None):
            window.fusion.open("recognition",node=node)
        else:
            window.view._open_node_editor(node.node_id)
    except (ValueError, RuntimeError) as exc:
        QMessageBox.information(controls.window, "视觉工作台", str(exc))


class _ToolButton(Button):
    """Keep the visible label, tab focus and keyboard activation of a real button."""
    def __init__(self, tool, parent):
        key, _, title, self.description, _ = tool
        super().__init__(title, parent)
        self.setObjectName("tool-" + key)
        self.setAccessibleDescription(self.description)
        self.setAutoDefault(False)
        self.setCursor(Qt.PointingHandCursor)
        self.art = QPixmap(str(Path(__file__).with_name("assets") / f"tool-{key}.png"))
        self.setAttribute(Qt.WA_Hover)
        shadow(self, 10, 2)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        scale = min(w / 420, h / 316, 1.18)
        pad = max(12, round(29 * scale))
        pen = QPainter(self)
        pen.setRenderHint(QPainter.Antialiasing)
        pen.setRenderHint(QPainter.SmoothPixmapTransform)
        edge = ACCENT if self.underMouse() or self.hasFocus() else BORDER
        pen.setPen(QPen(QColor(edge), 2 if self.hasFocus() else 1))
        level=self._wash.value if self._wash else 0
        pen.setBrush(QColor(255-round(9*level),255-round(7*level),255))
        radius = max(11, round(17 * scale))
        pen.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), radius, radius)
        size = max(19, round(25 * scale))
        padding = max(12, round(23 * scale))
        title_h = max(25, round(36 * scale))
        desc_h = max(22, round(32 * scale))
        desc_y = h - padding - desc_h
        title_y = desc_y - title_h - round(3 * scale)
        if not self.art.isNull():
            target = self.art.size().scaled(w - 2 * pad, title_y - round(14 * scale), Qt.KeepAspectRatio)
            pen.drawPixmap(QRect((w - target.width()) // 2, (title_y - target.height() + padding) // 2 - round(2 * scale),
                                 target.width(), target.height()), self.art)
        icon("arrow-up-right", INK if edge == BORDER else edge, size).paint(
            pen, w - padding - size, padding, size, size)
        for y, height, text, px, color, bold in (
            (title_y, title_h, self.text(), max(15, min(18, 23 * scale)), "#10131b", True),
            (desc_y, desc_h, self.description, max(13, min(15,19 * scale)), "#515b70", False),
        ):
            pen.setFont(font(px, bold))
            pen.setPen(QColor(color))
            shown = pen.fontMetrics().elidedText(text, Qt.ElideRight, w - pad * 2)
            pen.drawText(QRect(pad, y, w - pad * 2, height), Qt.AlignVCenter | Qt.AlignLeft, shown)
        pen.end()


class FusionTools(QWidget):
    """Toolbox page, with local category/search filtering and real native launch actions."""
    def __init__(self, controls, navigate):
        super().__init__()
        self.controls = controls
        self.navigate = navigate
        self.category = 0
        self.index=getattr(getattr(controls.window,"fusion",None),"index",None)
        self._compact=bool(self.index and self.index.prefs.get("tool_rail_collapsed"))
        self.slide=Tween(self,lambda _:self._arrange(),float(not self._compact))
        self._visible = []
        self.setObjectName("fusionTools")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(f"""
            QWidget#fusionTools {{ background: {PAPER}; }}
            QFrame#toolSide {{ background: white; border-radius: 18px; border:1px solid #e9ecf2; }}
            QLabel {{ color: {INK}; background: transparent; border: none; }}
            QLabel#quickTitle {{ color: {MUTED}; }}
            QFrame#rule {{ background: {BORDER}; border:none; }}
            QPushButton[navItem="true"] {{ background:transparent; border:1px solid transparent;
                text-align:left; color:{INK}; border-radius:10px; }}
            QPushButton[navItem="true"]:hover {{ background:#f0f2fa; }}
            QPushButton[navItem="true"]:checked {{ background:{TINT}; color:#3547dd; }}
            QPushButton[navItem="true"]:focus {{ border:1px solid {ACCENT}; }}
            QPushButton#sideToggle {{ text-align:center; }}
            QPushButton#sideToggle:focus {{ background:#f0f2fa; border-color:transparent; }}
            QLineEdit#toolSearch {{ background:#fafbfe; border:1px solid #cbd2e1;
                border-radius:11px; padding:0 9px; color:{INK}; selection-background-color:{ACCENT}; }}
            QLineEdit#toolSearch:focus {{ border-color:{ACCENT}; background:white; }}
            QFrame#toolFoot {{ background:#fafbfe; border:none; border-top:1px solid #e4e7ef; }}
            QScrollArea#toolScroll {{ border:none; background:transparent; }}
            QScrollArea#toolScroll > QWidget > QWidget {{ background:transparent; }}
        """)
        self.side = QFrame(self)
        self.side.setObjectName("toolSide")
        shadow(self.side)
        self.heading = QLabel("工具箱", self.side)
        self.fold = self._nav(self.side, "", self._fold)
        self.fold.setObjectName("sideToggle")
        self.fold.setShortcut("Ctrl+B")
        self.categories = []
        for idx, (name, _) in enumerate(_CATEGORIES):
            btn = self._nav(self.side, name, lambda i=idx: self.set_category(i))
            btn.setCheckable(True)
            self.categories.append(btn)
        self.quick_title = QLabel("快捷入口", self.side)
        self.quick_title.setObjectName("quickTitle")
        self.rules = [QFrame(self.side) for _ in range(2)]
        for rule in self.rules:
            rule.setObjectName("rule")
        self.shortcuts = [self._nav(self.side, name, lambda k=key: self.launch(k))
                          for key, name, _ in _SHORTCUTS]
        self.title = QLabel(self)
        self.search = QLineEdit(self)
        self.search.setObjectName("toolSearch")
        self.search.setPlaceholderText("搜索工具")
        self.search.setAccessibleName("搜索工具")
        self.search.setClearButtonEnabled(True)
        palette = self.search.palette()
        palette.setColor(QPalette.PlaceholderText, QColor(MUTED))
        self.search.setPalette(palette)
        self.search_icon = QLabel(self.search)
        self.search_icon.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.search.textChanged.connect(self._layout_cards)
        self.search.returnPressed.connect(self._first)
        self.search.installEventFilter(self)
        focus = QShortcut("Ctrl+F", self)
        focus.setContext(Qt.WindowShortcut)
        focus.activated.connect(self._focus_search)

        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("toolScroll")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.board = QWidget()
        self.scroll.setWidget(self.board)
        self.cards = {}
        for tool in _TOOLS:
            key = tool[0]
            btn = _ToolButton(tool, self.board)
            btn.clicked.connect(lambda checked=False, k=key: self.launch(k))
            btn.installEventFilter(self)
            self.cards[key] = btn
        self.empty = QLabel("没有匹配的工具，试试其他关键词或分类。", self.board)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        self.empty.setFont(font(17))
        self.foot = QFrame(self)
        self.foot.setObjectName("toolFoot")
        self.bound = QLabel("未绑定",self.foot)
        self.bound.setAlignment(Qt.AlignVCenter|Qt.AlignLeft)
        self.target = self._nav(self.foot, "绑定窗口", lambda: self.launch("window"))
        self.agent = self._nav(self.foot, "MCP", lambda: self.launch("mcp"))
        self.foot_rule = QFrame(self.foot)
        self.foot_rule.setObjectName("rule")
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh)
        self._arrange()

    @staticmethod
    def _nav(parent, text, callback):
        btn = Button(text,parent)
        btn.setAutoDefault(False)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setProperty("navItem", True)
        btn.setAccessibleName(text)
        btn.clicked.connect(lambda checked=False: callback())
        return btn

    def _fold(self):
        self._compact=not self._is_compact()
        if self.index:
            self.index.remember("tool_rail_collapsed",self._compact)
        self.slide.move(float(not self._compact))
        self._arrange()

    def _is_compact(self):
        return self.width()<650 or self._compact

    def set_category(self, index):
        self.category = index
        self.search.clear()
        self._arrange()
        self.scroll.verticalScrollBar().setValue(0)
        reveal(self.board)

    def _focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def _first(self):
        if self._visible:
            self._visible[0].click()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.KeyPress and obj is self.search and event.key() == Qt.Key_Escape:
            self.search.clear()
            return True
        if obj in self._visible:
            if event.type() == QEvent.FocusIn:
                self.scroll.ensureWidgetVisible(obj, 5, 5)
            if event.type() == QEvent.KeyPress:
                moves = {Qt.Key_Left: -1, Qt.Key_Right: 1,
                         Qt.Key_Up: -self.columns, Qt.Key_Down: self.columns}
                if event.key() in moves:
                    dest = self._visible.index(obj) + moves[event.key()]
                    if 0 <= dest < len(self._visible):
                        self._visible[dest].setFocus(Qt.TabFocusReason)
                    return True
                if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                    obj.click()
                    return True
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._arrange()

    def showEvent(self, event):
        super().showEvent(event)
        self.setFocus()
        self._arrange()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def _arrange(self):
        w, h = self.width(), self.height()
        compact=self._is_compact()
        sidebar=52 if w<650 else round(52+148*self.slide.value)
        self.side.setGeometry(12,12,sidebar,h-24)
        self.heading.setFont(font(16,True))
        self.heading.setGeometry(49,6,max(1,sidebar-54),34)
        self.heading.setVisible(not compact and sidebar>118)
        toggle="展开工具分类" if compact else "收起工具分类"
        self.fold.setToolTip(toggle+" (Ctrl+B)")
        self.fold.setAccessibleName(toggle)
        self.fold.setIcon(icon("chevrons-right" if compact else "chevrons-left",INK,19))
        self.fold.setIconSize(QSize(19,19))
        self.fold.setGeometry(8,6,36,34)
        self.fold.setEnabled(w>=650)
        self.quick_title.setFont(font(13))
        self.quick_title.setGeometry(18,221,max(0,sidebar-22),28)
        self.quick_title.setVisible(sidebar>=130)
        self.rules[0].setGeometry(10,217,sidebar-20,1)
        self.rules[1].setGeometry(10,self.side.height()-52,sidebar-20,1)
        for i,b in enumerate(self.categories+self.shortcuts):
            if i<len(_CATEGORIES):
                name,glyph=_CATEGORIES[i]
                b.setChecked(i==self.category)
                y=50+i*41
            else:
                _,name,glyph=_SHORTCUTS[i-len(_CATEGORIES)]
                y=252+(i-4)*41 if i<6 else self.side.height()-47
            b.setGeometry(6,y,sidebar-12,39)
            b.setFont(font(15))
            b.setText("" if sidebar<145 else "    "+name)
            b.setToolTip(name)
            style="text-align:left;padding-left:9px;"
            if b.styleSheet()!=style:
                b.setStyleSheet(style)
            b.setIcon(icon(glyph,ACCENT if b.isChecked() else INK,20))
            b.setIconSize(QSize(20,20))

        start=self.side.geometry().right()+1
        avail=w-start
        self.title.setFont(font(19,True))
        self.title.setText(_CATEGORIES[self.category][0])
        self.title.setGeometry(start+21,12,avail//2-56,40)
        self.search.setFont(font(14))
        search_width=min(avail//2,310)
        self.search.setGeometry(w-17-search_width,14,search_width,34)
        self.search.setTextMargins(24,0,0,0)
        self.search_icon.setGeometry(11,8,18,18)
        self.search_icon.setPixmap(icon("search",MUTED,18).pixmap(18))
        self.foot.setGeometry(start,h-47,avail,47)
        for b in (self.bound,self.target,self.agent):
            b.setFont(font(14))
        for b in (self.target,self.agent):
            b.setIconSize(QSize(18,18))
        self.bound.setGeometry(19,6,85,35)
        self.foot_rule.setGeometry(108,13,1,20)
        self.target.setIcon(icon("app-window",INK,18))
        self.target.setGeometry(122,6,min(410,max(0,avail-292)),35)
        self.agent.setGeometry(avail-145,6,138,35)
        self.scroll.setGeometry(start,54,avail,max(0,h-101))
        self._layout_cards()
        self.refresh()

    def _layout_cards(self):
        query = self.search.text().strip().casefold().split()
        visible = []
        for key, category, name, description, extra in _TOOLS:
            terms = " ".join([key, name, description, extra]).casefold()
            match = self.category in (0, category) and all(word in terms for word in query)
            self.cards[key].setVisible(match)
            if match:
                visible.append(self.cards[key])
        self._visible = visible
        gap = 14
        top = 9
        left = 16
        width = self.scroll.width() - left - 16
        self.columns = columns = min(3, max(1, (width+gap) // (205 + gap)))
        rows = max(2, (len(visible) + columns - 1) // columns)
        height=max(155,min(342,(self.scroll.height()-top-gap-16)//2))
        full_h = top + (height + gap) * rows
        scroll_bar = self.scroll.verticalScrollBar().sizeHint().width() if full_h > self.scroll.height() else 0
        self.board.resize(max(1, self.scroll.width() - scroll_bar), max(full_h, self.scroll.height()))
        available = width - scroll_bar - (columns - 1) * gap
        for idx, btn in enumerate(visible):
            row, col = divmod(idx, columns)
            x = col * available // columns
            btn.setGeometry(left + x + col * gap, top + row * (height + gap),
                            (col + 1) * available // columns - x, height)
        self.empty.setGeometry(self.board.rect().adjusted(left, top, -left, -top))
        self.empty.setVisible(not visible)

    def refresh(self):
        window=self.controls.window
        settings=getattr(window.scene,"workflow_settings",{}) or {}
        entry=settings.get("capture_default") or {}
        if self.index and getattr(window,"active_script",None):
            target=entry.get("title","") or ("工作流默认窗口" if entry else "")
            if entry:
                area=entry.get("xm_capture",{}).get("region",[])
                if len(area)==4:
                    target+=f" · {area[2]} × {area[3]}"
        else:
            target=binding(window)
        state = mcp_text(self.controls)
        label = target or "绑定窗口"
        self.target.setText(self.target.fontMetrics().elidedText(
            "  " + label, Qt.ElideRight,
            max(0, self.target.width() - self.target.iconSize().width() - 8)))
        self.target.setToolTip(target or "绑定窗口")
        self.target.setAccessibleName(label)
        self.bound.setText("●  已绑定" if target else "●  未绑定")
        self.bound.setStyleSheet("color:#188657;" if target else "color:#6b768e;")
        self.agent.setText(" " + state)
        for btn, active in ((self.agent, state not in ("MCP 已暂停", "MCP 未连接")),):
            btn.setAccessibleName(btn.text().strip())
            if btn.property("active") == active:
                continue
            btn.setProperty("active", active)
            dot = QPixmap(40, 40)
            dot.fill(Qt.transparent)
            painter = QPainter(dot)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#23bd68" if active else "#9da5b5"))
            painter.drawEllipse(8, 8, 24, 24)
            painter.end()
            btn.setIcon(QIcon(dot))

    def launch(self, key):
        window = self.controls.window
        try:
            shell = getattr(window, "fusion", None)
            if shell and key == "window":
                shell.open("window")
            elif shell and key == "recognition":
                shell.open("recognition")
            elif key in ("settings", "mcp"):
                self.navigate(key)
            elif key == "manager":
                shell.show_manager() if shell else window.on_run_manager()
            elif key == "history":
                shell.open("history") if shell else self.controls.recordings.show_history()
            elif key == "window":
                window.on_window_bind()
            elif key == "yolo":
                shell.open("yolo") if shell else window.on_yolo_train()
            elif key == "package":
                shell.open("package") if shell else window.on_pack_to_exe()
            elif key in ("recognition", "actions", "routes"):
                node = _pick_card(self.controls, key)
                if node is None:
                    return
                if not shell or key != "recognition":
                    self.navigate("editor")
                if key == "recognition":
                    open_recognition(self.controls, node)
                elif shell:
                    shell.open(key,node=node)
                elif key == "routes":
                    from mainapp.zujian.pathfinding_recording import show_pathfinding_recording_editor
                    editor = show_pathfinding_recording_editor(window.view, node)
                    if editor is not None:
                        editor.tabs.setCurrentIndex(2)
                else:
                    from mainapp.zujian.script_recording import show_script_recording_editor
                    show_script_recording_editor(window.view, node)
            self.refresh()
        except (ValueError, OSError, RuntimeError, ImportError) as exc:
            QMessageBox.warning(window, "工具箱", str(exc))
