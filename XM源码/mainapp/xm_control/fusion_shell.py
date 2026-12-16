"""One window, one native document and one run controller for the three workspaces."""
from PySide6.QtCore import Qt, QPoint, QSize, QTimer
from PySide6.QtWidgets import QFrame, QLabel, QMenu, QStackedWidget, QVBoxLayout, QWidget

from mainapp.zujian.canvas_undo import history
from .fusion_style import HEADER, INK, button, font, icon, shadow


class TitleBar(QFrame):
    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        self.host = w = shell.host
        self.setObjectName("xmHeader")
        self.setFixedHeight(HEADER)
        self.setStyleSheet("""
            #xmHeader { background:#fdfdff; border:0; border-bottom:1px solid #dde2ec; }
            #xmHeader QLabel { background:transparent; color:#131621; border:0; padding:0; }
            #xmHeader QPushButton { font:16px 'Microsoft YaHei UI'; background:transparent;
                color:#11141d; padding:0; margin:0; border:0; border-radius:10px; }
            #xmHeader QPushButton:hover { background:#e9ecf6; }
            #xmHeader QPushButton:pressed { background:#dce0f2; }
            #xmHeader QPushButton[kind="tab"] { border-radius:16px; }
            #xmHeader QPushButton[kind="tab"]:checked { color:#121726; background:transparent; }
            #xmHeader QPushButton[kind="run"] { color:white;background:#5363ff; border-radius:12px; }
            #xmHeader QPushButton[kind="run"]:hover { background:#384be8; }
            #xmHeader QPushButton[kind="stop"] { color:#aa241d;background:#ffe7e6; border-radius:16px; }
            #xmHeader QPushButton[kind="stop"]:hover {background:#ffd2d1;}
            #xmHeader QPushButton[kind="pause"] {background:white;border:1px solid #d6dcef;border-radius:16px;}
            #xmHeader QPushButton[kind="close"]:hover { background:#ffc8c5; }
            #xmHeader QPushButton[kind="file"] { text-align:left; padding-left:8px; }
            #xmHeader QPushButton[kind="xm"] { font:bold 25px 'Arial'; color:#090a0e; }
            #xmHeader #navWell { background:#eef0f6; border:0; border-radius:19px; }
            #xmHeader #separator { background:#d6dbe7; }
        """)

        def make(text, action, glyph="", tip="", kind="plain", color=INK, size=24):
            b = button(text, action, glyph, color=color, size=size, tip=tip, kind=kind)
            b.setParent(self)
            return b

        from .fusion_motion import Tween
        self.logo = make("XM", shell.file_menu, tip="应用菜单", kind="xm")
        self.filename = make("", shell.picker, tip="切换工作流", kind="file")
        self.arrow = QLabel(self.filename)
        self.arrow.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.arrow.setPixmap(icon("chevron-down", INK, 16).pixmap(16))
        self.saved = QLabel(self)
        self.saved.setAlignment(Qt.AlignCenter)
        self.well = QFrame(self)
        self.well.setObjectName("navWell")
        self.highlight = QFrame(self)
        self.highlight.setStyleSheet("background:white;border:1px solid #e4e7f0;border-radius:15px")
        self.highlight.setAttribute(Qt.WA_TransparentForMouseEvents)
        shadow(self.highlight, 6, 1)
        self.slide = Tween(self.highlight, self.move_tab, duration=150)
        self.tabs = []
        for i, (name, glyph) in enumerate((("编排", "workflow"), ("运行中心", "activity"), ("工具箱", "toolbox"))):
            b = make(" " + name, lambda n=i: shell.switch(n), glyph, name, "tab", size=18)
            b.setCheckable(True)
            b.setAutoExclusive(True)
            self.tabs.append(b)
        self.undo = make("", lambda: shell.edit(False), "undo", "撤销", size=19)
        self.redo = make("", lambda: shell.edit(True), "redo", "重做", size=19)
        self.save = make("", shell.save_document, "save", "保存到本机 (Ctrl+S)", size=20)
        self.capture = make("", shell.controls.recordings.show, tip="画面录制")
        self.capture.setStyleSheet("#xmHeader QPushButton{font:13px 'Microsoft YaHei UI';"
                                   "background:#fff0ef;color:#b42322;border-radius:8px;}")
        self.run = make(" 运行", shell.start, "play", "运行当前工作流", "run", "white", 17)
        self.state = QLabel(self)
        self.state.setFont(font(15))
        self.pause = make("", shell.pause, "pause", "暂停", "pause", size=17)
        self.stop = make(" 停止", lambda: shell.command("stop"), "stop", "停止当前会话", "stop", "#a0291a", 17)
        self.system = [make("", w.showMinimized, "minus", "最小化",size=18),
                       make("", self.maximize, "maximize", "最大化",size=17),
                       make("", w.close, "close", "关闭",size=18)]
        self.rules = [QFrame(self) for _ in range(3)]
        for rule in self.rules:
            rule.setObjectName("separator")
        self.state_key = None
        self.shown_session = None

    def move_tab(self, left):
        self.highlight.setGeometry(round(left),10,self.segment,32)

    def refresh(self):
        shell, w = self.shell, self.host
        data = shell.selected_data()
        session = shell.tab() == 1
        display = (data or shell.center.data or {}) if session else {}
        name = display.get("name") if session else w.active_script
        name = name or ""
        sid = display.get("session_id") or ""
        paused = bool((data.get("debug") or {}).get("paused"))
        breakpoint = (data.get("debug") or {}).get("reason") == "breakpoint" and paused
        self.shown_session = data.get("session_id")
        recording = shell.controls.recordings.button.text()
        if recording == "画面录制":
            recording = ""
        active = bool(w.active_script and shell.controls.manager.is_active(w.active_script))
        key = (shell.tab(), self.width(), name, w.isMaximized(), name in w.script_dirty,
               bool(data.get("active")), paused, bool(data.get("debug")), recording, active,
               breakpoint, sid, display.get("state"), shell.page_id(), bool(w.active_script))
        if key == self.state_key:
            return
        previous = self.state_key
        self.state_key = key
        idx, width, name, maximized, dirty, running, paused, debug, recording, active, breakpoint = key[:11]
        compact = width < 1230
        small = width < 1080
        self.system[1].setIcon(icon("restore" if maximized else "maximize", size=17))
        self.system[1].setToolTip("还原" if maximized else "最大化")
        x = width - 7
        for b in reversed(self.system):
            step = 33 if small else 39 if compact else 44
            x -= step
            b.setGeometry(x, 9, step, 34)
        x -= 6
        self.rules[2].setGeometry(x, 16, 1, 20)
        x -= 9
        self.rules[1].hide()
        for b in (self.pause, self.stop, self.state):
            b.setVisible(running)
        for b in (self.undo, self.redo, self.save):
            b.setVisible(not session and not running and not (small and b != self.save))
        self.run.setVisible(idx == 0 and not running)
        self.run.setEnabled(bool(w.active_script))
        self.run.setText(" 查看" if active else " 运行")
        self.run.setToolTip("查看当前会话" if active else "运行当前工作流" if w.active_script else "请先新建或选择工作流")
        self.run.setIcon(icon("activity" if active else "play", "white", 17))
        if running:
            step = 70 if compact else 85
            x -= step
            self.stop.setGeometry(x, 9, step, 34)
            x -= 40
            self.pause.setGeometry(x, 9, 34, 34)
            self.pause.setEnabled(debug)
            self.pause.setIcon(icon("play" if paused else "pause", INK, 17))
            self.pause.setToolTip(("继续" if paused else "暂停") if debug else "此会话未开启调试")
            state = "断点暂停" if breakpoint else "已暂停" if paused else "运行中"
            self.state.setText('<span style="color:%s">●</span> %s' % ("#be7906" if paused else "#078751", state))
            x -= 89
            self.state.setGeometry(x, 9, 88, 34)
        elif not session:
            if idx == 0:
                step = 76 if compact else 88
                x -= step
                self.run.setGeometry(x, 9, step, 34)
                x -= 12
                self.rules[1].setGeometry(x, 16, 1, 20)
                self.rules[1].setVisible(not small)
                x -= 9
            for b in (self.save, self.redo, self.undo):
                if not b.isHidden():
                    x -= 37
                    b.setGeometry(x, 9, 35, 34)
        self.segment = 96 if small else 106 if compact else 120
        total = self.segment*3 + 8
        left = (width-total)//2
        self.well.setGeometry(left,6,total,40)
        for i,b in enumerate(self.tabs):
            b.setChecked(idx == i)
            b.setGeometry(left+4+i*self.segment,10,self.segment,32)
            b.setIconSize(QSize(17,17))
            b.setText((" " if not small else "")+b.toolTip())
        self.slide.move(left+4+idx*self.segment, instant=not previous or previous[1] != width)
        self.logo.setGeometry(9, 8, 61, 36)
        self.rules[0].setGeometry(77,16,1,20)
        start = 87
        self.capture.setVisible(bool(recording))
        if recording:
            length = min(132, max(58, left-start-185))
            self.capture.setText(recording if length >= 130 else "麦克风" if "麦克风" in recording else "录制中")
            self.capture.setToolTip(recording + "，点击管理")
            self.capture.setGeometry(left-length-8, 10, length, 32)
            left -= length+8
        show = bool(not session and name and left-start >= 230)
        self.saved.setVisible(show)
        if show:
            self.saved.setText("未保存" if dirty else "已保存")
            self.saved.setStyleSheet("font:13px 'Microsoft YaHei UI';color:"+("#986000;" if dirty else "#5a6576;"))
            self.saved.setToolTip("尚未保存到本机" if dirty else "已保存到本机")
        prefix = "会话 · " if session and name else ""
        suffix = "  #"+sid[:6] if sid else ""
        space = left - start - (110 if show else 45)
        fm = self.filename.fontMetrics()
        title = name or ("选择运行会话" if session else "选择工作流")
        display = prefix+fm.elidedText(title,Qt.ElideMiddle,max(24,space-fm.horizontalAdvance(prefix+suffix)))+suffix
        length = min(left-start-7, fm.horizontalAdvance(display)+39)
        self.filename.setGeometry(start,8,length,36)
        self.filename.setText(display.replace("&","&&"))
        self.arrow.setGeometry(length-23,10,16,16)
        action = "切换运行会话" if session else "切换工作流"
        self.filename.setToolTip(action + ("\n" + name + (" · "+sid if sid else "") if name else ""))
        self.filename.setAccessibleName(action+" "+title)
        self.saved.setGeometry(start+length+5,9,55,34)

    def resizeEvent(self, event):
        self.refresh()

    def maximize(self):
        w = self.host
        w.showNormal() if w.isMaximized() else w.showMaximized()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.maximize()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.host.windowHandle():
            self.host.windowHandle().startSystemMove()


class ResizeGrip(QWidget):
    def __init__(self, shell, edge, cursor):
        super().__init__(shell)
        self.edge = edge
        self.setCursor(cursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemResize(self.edge)


class FusionShell(QWidget):
    def __init__(self, controls):
        from .fusion_editor import FusionEditor
        from .fusion_run import FusionRun
        from .fusion_tools import FusionTools
        w = controls.window
        super().__init__(w)
        self.controls, self.host = controls, w
        from .fusion_dialogs import DialogTheme
        self.dialog_theme = DialogTheme(w)
        w._xm_fusion = True
        w.fusion = self
        self.setObjectName("xmShell")
        self.setStyleSheet("#xmShell { background:#f5f6fa; }")
        self.original = w.takeCentralWidget()
        self.original.setParent(w)
        self.original.hide()
        w.toolbar.hide()
        w.status.hide()
        w.setWindowFlag(Qt.FramelessWindowHint)
        w.setMinimumSize(960, 510)
        self.pages = QStackedWidget()
        self.stack = []
        self.parked={}
        self.origin = 0
        self._last_workflow = ""
        from .fusion_library import Index
        self.index = Index(controls)
        from .fusion_motion import system_reduced
        w.setProperty('xmReduceMotion',self.index.prefs.get('reduce_motion',system_reduced()) is True)
        self.editor = FusionEditor(controls, self.navigate)
        w.view.set_fusion_dots(self.index.dots)
        self.center = FusionRun(controls, self.navigate)
        self.tools = FusionTools(controls, self.navigate)
        for page in (self.editor, self.center, self.tools):
            self.pages.addWidget(page)
        self.bar = TitleBar(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.bar)
        from .fusion_run_rail import RunDeck
        self.deck=RunDeck(self)
        layout.addWidget(self.deck,1)
        self.notice = QLabel(self)
        self.notice.setStyleSheet("background:#262d44;color:white;border:0;border-radius:10px;"
                                   "font:16px 'Microsoft YaHei UI';padding:9px 16px;")
        self.notice.hide()
        self.timeout = QTimer(self, singleShot=True)
        self.timeout.timeout.connect(self.notice.hide)
        w.status.messageChanged.connect(self.message)
        self.grips = []
        for h in (Qt.LeftEdge, Qt.Edges(), Qt.RightEdge):
            for v in (Qt.TopEdge, Qt.Edges(), Qt.BottomEdge):
                if h or v:
                    pointer = (Qt.SizeFDiagCursor if bool(h == Qt.LeftEdge) == bool(v == Qt.TopEdge)
                               else Qt.SizeBDiagCursor) if h and v else Qt.SizeHorCursor if h else Qt.SizeVerCursor
                    self.grips.append(ResizeGrip(self, h | v, pointer))
        w.setCentralWidget(self)
        self.show()
        self.timer = QTimer(self, interval=200)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.switch(0)

    def resizeEvent(self, event):
        for grip in self.grips:
            e = grip.edge
            x = 0 if e & Qt.LeftEdge else self.width()-5 if e & Qt.RightEdge else 5
            y = 0 if e & Qt.TopEdge else self.height()-5 if e & Qt.BottomEdge else 5
            grip.setGeometry(x, y, 5 if e & (Qt.LeftEdge | Qt.RightEdge) else self.width()-10,
                             5 if e & (Qt.TopEdge | Qt.BottomEdge) else self.height()-10)
            grip.setVisible(not self.host.isMaximized())

    def message(self, message):
        if not message:
            return self.notice.hide()
        self.notice.setTextFormat(Qt.PlainText)
        self.notice.setText(self.notice.fontMetrics().elidedText(message, Qt.ElideRight, self.width()-100))
        self.notice.setToolTip(message)
        self.notice.adjustSize()
        self.notice.move((self.width()-self.notice.width())//2, HEADER+14)
        self.notice.show()
        self.notice.raise_()
        self.timeout.start(4000)

    def tab(self):
        return self.stack[-1][1] if self.stack else max(0, self.pages.currentIndex())

    def page_id(self):
        return self.stack[-1][0] if self.stack else ("editor", "run", "tools")[self.tab()]

    def run_route(self):
        if self.page_id() in ("recognition", "pixels"):
            return None
        from .fusion_run_rail import MODULES
        if self.tab()!=1:
            return None
        return next((key for key,tab,widget in reversed(self.stack) if tab==1 and key in MODULES),"run")

    def run_sid(self):
        if self.stack:
            page=self.stack[-1][-1]
            data=getattr(page,"session_data",{}) or {}
            source=getattr(page,"rail_key",())
            if data.get("session_id"):
                return data["session_id"]
            if source:
                return source[-1]
        return (self.center.data or {}).get("session_id") or self.center.pinned or ""

    def visit(self,slug,*,session=None):
        """Select a peer page without adding navigation history for every click."""
        from .fusion_pages import create
        from .fusion_run_rail import MODULES
        if slug not in MODULES:
            return False
        if session is None and self.page_id()==slug and self.tab()==1:
            return True
        if not self.verify_editor() or not self.can_leave():
            self.refresh()
            return False
        sid=session if session is not None else self.run_sid()
        if slug=="run":
            if not self.switch(1,checked=True):
                return False
            if session is not None or sid and sid!=(self.center.data or {}).get("session_id"):
                self.center.pin(sid)
            return True
        key=(self.host.active_script,slug,sid)
        cached=self.parked.pop(slug,None)
        widget=None
        if cached:
            if cached[0]==key:
                widget=cached[1]
            else:
                self.dispose_parked(cached[1])
        if widget is None:
            args={"sid":sid} if slug in ("debug","performance","history","incidents","demo") else {}
            widget,_=create(self,slug,**args)
            if widget is None:
                return False
        while self.stack:
            self.drop(park=True)
        self.origin=1
        if session is not None:
            self.center.pin(session)
        widget.rail_key=key
        self.push(slug,1,widget)
        return True

    def choose_session(self,sid):
        current=self.run_route()
        slug=current if current in ("debug","performance","incidents","history") else "run"
        return self.visit(slug,session=sid)

    def open(self, page, **args):
        if page=="library":
            if self.page_id()=="editor" or self.switch(0):
                self.editor.library.select(1)
                return self.editor.library.workflows
            return None
        from .fusion_pages import create
        if self.stack and self.page_id()==page and not args:
            return self.pages.currentWidget()
        widget,tab=create(self,page,**args)
        if widget is None:
            return None
        return self.push(page,tab,widget)

    def push(self,page,tab,widget):
        if self.stack:
            self.pages.currentWidget().activate(False)
        self.center.set_active(False)
        self.notice.hide()
        self.stack.append((page,tab,widget))
        self.pages.addWidget(widget)
        self.pages.setCurrentWidget(widget)
        self.deck.select(self.run_route())
        widget.activate(True)
        self.refresh()
        from .fusion_motion import reveal
        reveal(widget)
        return widget

    def dispose_parked(self,widget):
        widget.shutdown()
        widget.deleteLater()

    def clear_parked(self):
        for _,widget in self.parked.values():
            self.dispose_parked(widget)
        self.parked.clear()

    def drop(self,park=False):
        name,_,current=self.stack.pop()
        keep=(park and name in ("debug","performance","history","incidents") and
              hasattr(current,"rail_key") and not getattr(current,"busy",False))
        if keep:
            current.activate(False)
            self.pages.removeWidget(current)
            if name in self.parked:
                self.dispose_parked(self.parked[name][1])
            self.parked[name]=(current.rail_key,current)
        else:
            current.shutdown()
            self.pages.removeWidget(current)
            current.deleteLater()

    def back(self):
        if not self.stack or not self.pages.currentWidget().leave():
            return
        self.drop()
        if self.stack:
            page = self.stack[-1][-1]
            self.pages.setCurrentWidget(page)
            page.activate(True)
            self.refresh()
            from .fusion_motion import reveal
            reveal(page)
        else:
            self.switch(self.origin)

    def can_leave(self):
        return all(page.leave() for _,_,page in reversed(tuple(self.stack)))

    def switch(self,index,*,checked=False):
        if not checked and (not self.verify_editor() or not self.can_leave()):
            self.bar.state_key = None
            self.bar.refresh()
            return False
        while self.stack:
            self.drop(park=index==1)
        if index!=1:
            self.clear_parked()
        changed = self.origin != index or self.pages.currentIndex()!=index
        self.origin = index
        self.notice.hide()
        self.pages.setCurrentIndex(index)
        self.deck.select(self.run_route())
        if changed:
            from .fusion_motion import reveal
            reveal(self.pages.currentWidget())
        self.center.set_active(index == 1)
        if index == 0:
            self.host.view.setFocus()
        elif index == 2:
            self.tools.refresh()
        self.refresh()
        return True

    def refresh(self):
        name = self.host.active_script or ""
        if self._last_workflow != name:
            self.clear_parked()
            self._last_workflow = name
            if name:
                self.index.touch(name)
        immersive = self.page_id() in ("recognition", "pixels")
        self.bar.setVisible(not immersive)
        self.deck.select(self.run_route())
        self.bar.refresh()
        if self.pages.currentIndex() == 0:
            self.editor.refresh()

    def set_dots(self, enabled):
        self.host.view.set_fusion_dots(bool(enabled))
        self.index.dots = bool(enabled)
        self.index.save()

    def navigate(self, page):
        if page in ("settings", "mcp"):
            section = "mcp" if page == "mcp" else "general"
            if any(name=="settings" for name,_,_ in self.stack):
                while self.page_id() != "settings":
                    count = len(self.stack)
                    self.back()
                    if len(self.stack) == count:
                        return
                self.pages.currentWidget().select(section)
                return self.pages.currentWidget()
            return self.open("settings", section=section)
        else:
            self.switch({"editor": 0, "run": 1, "center": 1, "tools": 2, "toolbox": 2}[page])

    def edit_card(self, node, *, member=None, advanced=False):
        if self.host.scene.engine_locked or self.host.scene.nodes.get(node.node_id) is not node:
            self.message("当前卡片不可编辑")
            return
        if not self.verify_editor():
            return
        if self.stack or self.tab()!=0:
            if not self.switch(0):
                return
        if self.host._selected_nodes()!=[node]:
            self.host.scene.clearSelection()
            node.setSelected(True)
        self.editor.refresh()
        panel=self.editor.inspector
        if panel.node is node:
            if member!=panel.member:
                panel.show_member(member)
            if advanced and "高级设置" in panel.sections:
                section=panel.sections["高级设置"]
                if not section.expanded:
                    section.toggle()
                panel.scroll.ensureWidgetVisible(section.button)
            panel.setFocus(Qt.OtherFocusReason)
            from .fusion_motion import reveal
            reveal(panel)

    def edit(self, redo):
        if not self.verify_editor():
            return
        canvas = history(self.host.scene)
        if not (canvas.redo() if redo else canvas.undo()):
            self.message("暂无可重做的操作" if redo else "暂无可撤销的操作")
        self.refresh()

    def status(self):
        """Read-only navigation context. Never include draft fields, recording IDs or media."""
        module = self.page_id()
        workspace = {
            "page": ("editor","run","tools")[self.tab()],
            "module": module,
            "pending_edits": self.editor.inspector.has_pending() or any(
                bool(getattr(w,"dirty",False) or getattr(w,"changes",False)) for _,_,w in self.stack),
        }
        if module in ("recognition","pixels"):
            page=self.pages.currentWidget()
            workspace["visual"]={"mode":page.action_mode,"test_panel_open":bool(page.lab and page.slide.goal),
                                 "has_sample":page.frame is not None,"read_only":page.action_mode=="view"}
            if page.action_mode!="view" and not page.lab:
                workspace["pending_edits"]=True
        if self.tab()==1:
            workspace.update(navigation_collapsed=self.center.collapsed,navigation_module=self.run_route())
        if module == "run":
            workspace.update(session_id=(self.center.data or {}).get("session_id"),
                             following_live=self.center.live, position_ms=self.center.tracks.position,
                             navigation_collapsed=self.center.collapsed)
        elif module == "settings":
            workspace["section"] = self.pages.currentWidget().active
        elif self.selected_data():
            workspace["session_id"] = self.selected_data().get("session_id")
        return workspace

    def selected_data(self):
        if self.stack:
            page=self.stack[-1][-1]
            if getattr(page,"session_data",None):
                return page.session_data
            if self.tab()!=1:
                return {}
            sid=self.run_sid()
            if not sid:
                return {}
            row=next((r for r in self.controls.overview.available() if r["session_id"]==sid),None)
            if not row:
                return {}
            from .fusion_session import current_session
            runtime,gate=current_session(self.controls,sid)
            return dict(row,active=bool(runtime and runtime.is_active),debug=gate.snapshot() if gate else None)
        if self.pages.currentIndex() == 1:
            return self.center.data or {}
        return {}

    def pause(self):
        paused = (self.selected_data().get("debug") or {}).get("paused")
        self.command("resume" if paused else "pause")

    def command(self, action):
        data = self.selected_data()
        if self.bar.shown_session != data.get("session_id"):
            self.refresh()
            self.message("运行会话已切换，请核对后重新操作")
        elif data.get("active"):
            if self.stack:
                page=self.stack[-1][-1]
                if getattr(page,"session_data",None) and hasattr(page,"command"):
                    page.command(action)
                else:
                    from .run_overview import control_run
                    try:
                        control_run(self.controls.manager,data["session_id"],action)
                    except (ValueError,RuntimeError) as exc:
                        self.message(str(exc))
            else:
                self.center.command(action)
            self.refresh()

    def start(self):
        if self.stack and not self.switch(self.origin):
            return
        if not self.host.active_script:
            self.switch(0)
            self.editor.library.select(1)
            return self.message("先新建或打开一个工作流")
        name = self.host.active_script
        before = self.controls.overview.available()
        if not self.controls.manager.is_active(name):
            self.host.on_run_script()
        if self.controls.manager.is_active(name) or any(
                row["name"] == name and row not in before for row in self.controls.overview.available()):
            self.center.follow(name)
            self.switch(1)

    def manager_overlay(self, cfg):
        from .fusion_floating import create_overlay
        return create_overlay(self.host,cfg)

    def show_manager(self):
        self.host._run_manager_show()
        if self.host._run_manager_overlay is None:
            self.message("无法显示运行管理")

    def verify_editor(self):
        editor = getattr(self.editor, "inspector", None)
        return not hasattr(editor,"finish") or editor.finish()

    def save_document(self):
        if self.verify_editor():
            self.host.act_save.trigger()

    def menu(self, origin):
        menu = QMenu(self)
        menu.setStyleSheet("QMenu{background:white;color:#202433;font:14px 'Microsoft YaHei UI';"
                           "border:1px solid #dfe2ec;padding:5px} QMenu::item{padding:7px 24px 7px 14px}"
                           "QMenu::item:disabled{color:#687488} QMenu::separator{height:1px;background:#e7ebf2;margin:5px 7px;}"
                           "QMenu::item:selected{background:#e6eaff;border-radius:6px;}")
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.aboutToShow.connect(lambda: menu.setMinimumWidth(206))
        menu._origin = origin
        return menu

    def popup(self,menu):
        from .fusion_motion import reduced
        origin = menu._origin
        menu.popup(origin.mapToGlobal(QPoint(0, origin.height()+4)))
        if not reduced(self):
            from .fusion_motion import reveal
            reveal(menu, 100, .26)

    def choose_workflow(self, name):
        if not self.switch(0):
            return
        if name != self.host.active_script:
            self.host.edit_script(name)
        self.refresh()

    def picker(self):
        if self.tab() == 1:
            return self.center.sessions(self.bar.filename)
        from PySide6.QtWidgets import QWidgetAction, QLineEdit
        w = self.host
        w._sync_scripts_from_disk()
        names = list(dict.fromkeys(w._tree_script_names()))
        ordered = list(dict.fromkeys([w.active_script, *self.index.recent, *names]))
        menu = self.menu(self.bar.filename)
        search = QLineEdit(menu)
        search.setPlaceholderText("搜索工作流")
        search.setClearButtonEnabled(True)
        search.setStyleSheet("font:14px 'Microsoft YaHei UI';padding:6px 9px;margin:3px 4px 6px;"
                             "border-radius:7px;border:1px solid #d5dbe6;background:#f7f9fd")
        search.setMinimumWidth(280)
        query = QWidgetAction(menu)
        query.setDefaultWidget(search)
        menu.addAction(query)
        records = []
        for name in ordered:
            if name and (name in names or name == w.active_script):
                label = search.fontMetrics().elidedText(name,Qt.ElideMiddle,282)
                a = menu.addAction(label.replace("&","&&"),lambda checked=False,n=name: self.choose_workflow(n))
                a.setCheckable(True)
                a.setChecked(name == w.active_script)
                a.setToolTip(name)
                records.append((name, a))
        menu.setToolTipsVisible(True)
        empty = menu.addAction("没有匹配的工作流")
        empty.setEnabled(False)
        menu.addSeparator()
        menu.addAction("新建工作流",lambda:self.switch(0) and w.act_new.trigger())
        menu.addAction("管理工作流", lambda:self.open("library"))
        def filter_rows(raw=""):
            seen = 0
            for name,action in records:
                show = seen < 9 and raw.strip().casefold() in name.casefold()
                action.setVisible(show)
                seen += int(show)
            empty.setVisible(not seen)
        def accept():
            selected = next((n for n,a in records if a.isVisible()),None)
            if selected:
                menu.close()
                self.choose_workflow(selected)
        search.returnPressed.connect(accept)
        search.textChanged.connect(filter_rows)
        filter_rows()
        self.popup(menu)
        search.setFocus()

    def file_menu(self):
        w = self.host
        menu = self.menu(self.bar.logo)
        files = menu.addMenu("文件")
        files.addAction("新建工作流",lambda:self.switch(0) and w.act_new.trigger())
        if self.tab()!=1:
            files.addAction("保存",self.save_document)
            files.addAction(w.act_save_as)
        files.addAction("打包为 EXE",lambda:self.open("package"))
        edit = menu.addMenu("编辑与画布")
        edit.addAction("撤销",lambda:self.edit(False))
        edit.addAction("重做",lambda:self.edit(True))
        edit.addSeparator()
        dots = edit.addAction("点阵背景")
        dots.setCheckable(True)
        dots.setChecked(w.view.fusion_dots)
        dots.toggled.connect(self.set_dots)
        edit.addActions([w.act_grid,w.act_edge_straight])
        align = edit.addMenu(w.act_sort_menu.text())
        align.addActions([w.act_align_left,w.act_align_right,w.act_align_top,w.act_align_bottom,
                          w.act_align_hcenter,w.act_align_vcenter,w.act_arrange_h,w.act_arrange_v])
        run = menu.addMenu("任务与调试")
        run.addAction("显示运行管理", self.show_manager)
        run.addAction("运行管理设置", w.on_run_manager)
        breakpoints = run.addAction("启用编排断点")
        breakpoints.setCheckable(True)
        breakpoints.setChecked(self.controls.manager.fusion_breakpoints)
        breakpoints.toggled.connect(lambda value:setattr(self.controls.manager,"fusion_breakpoints",value))
        run.addSeparator()
        run.addActions(self.controls.task_menu.actions())
        menu.addAction("画面录制", self.controls.recordings.show)
        menu.addMenu("MCP 与录制").addActions(self.controls.button.menu().actions())
        menu.addSeparator()
        drivers = menu.addMenu(w.act_dd_driver_menu.text())
        drivers.addActions([w.act_install_driver_menu,w.act_uninstall_driver_menu,
                            w.act_install_ic_menu,w.act_uninstall_ic_menu,w.act_init_drivers])
        languages = menu.addMenu(w.act_language_menu.text())
        languages.addActions(list(w._lang_actions.values()))
        menu.addActions([w.act_sound,w.act_hotkeys])
        menu.addAction("软件设置",lambda:self.navigate("settings"))
        self.popup(menu)

    def shutdown(self):
        self.dialog_theme.stop()
        self.timer.stop()
        self.timeout.stop()
        while self.stack:
            self.drop()
        self.clear_parked()
        self.editor.inspector.shutdown()
        self.center.shutdown()
