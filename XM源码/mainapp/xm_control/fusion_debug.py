"""Interactive inspection and per-invocation controls for the immutable running plan."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QAbstractItemView
from .fusion_kit import (Segments, Table, line_edit, icon, ACCENT, INK, MUTED, AMBER,
                         GREEN)
from .fusion_diagram import DebugDiagram, node_title, number, CARD_ICONS
from .fusion_session import SessionBoard, current_session
from .player import clock, NAMES
from .center import STATES


def fields(node, data):
    p = node.get("params") or {}
    if node.get("type") == "鼠标":
        if p.get("使用传入参数"):
            xy = data.get("point")
            yield "传入坐标", "%s, %s" % xy if xy else "等待传入"
        else:
            yield "移动坐标", p.get("移动坐标") or "当前位置"
        yield "鼠标按键", p.get("按键") or "—"
        if p.get("执行方式") in ("单击","双击","长按"):
            yield "按下时长", str(p.get("长按时长",0))+" ms"
        return
    for key in ("识别引擎","识别范围","输入模式","执行方式","按键","延迟时间","最大等待时间","result","scene_id"):
        if key in p and type(p[key]) in (str,int,float,bool):
            yield {"result":"返回结果","scene_id":"场景"}.get(key,key), str(p[key])[:120]


def description(event):
    d = event.get("details") or {}
    if event.get("kind")=="state":
        return STATES.get(event.get("state"), event.get("state") or "")
    if type(d.get("matched")) is bool:
        score = d.get("score")
        return ("命中" if d["matched"] else "未命中")+(f" {score:.1%}" if type(score) in (int,float) else "")
    if event.get("message"):
        return str(event["message"])
    if d.get("duration_ms") is not None:
        return f'{d["duration_ms"]:.1f} ms'
    return str(d.get("method") or d.get("reason") or d.get("phase") or d.get("node_type") or "—")


class DebugPage(SessionBoard):
    def __init__(self, shell, sid=""):
        super().__init__(shell,sid,interval=360)
        self.view = self.area(DebugDiagram(self,self.controls.root),0,0,1140,560)
        self.view.selected.connect(self.select_node)
        self.view.opened.connect(self.breakpoint)
        self.view.reason = "正在读取会话…"
        self.path, self.model, self.inspect = "", None, ""
        self.payload = {}
        self.last_log = self.last_stack = self.last_inputs = None
        bar=self.surface(35,28,685,66,True)
        self.play = self.action(bar,"继续",self.toggle,18,11,129,44,"play","primary",21)
        self.divider(bar,178,18,1,30)
        self.steps=[]
        for action,title,x,w,glyph in (("step_into","单步进入",196,159,"step-in"),
                                        ("step_over","跨过",386,134,"step-over"),
                                        ("step_out","跳出",543,122,"step-out")):
            self.steps.append(self.action(bar,title,lambda a=action:self.command(a),x,9,w,48,glyph,"plain",20))
        side=self.surface(1146,16,514,531,True)
        self.pane=self.area(Segments(side,[" 调用栈"," 断点"],tabs=True),20,9,268,53)
        for b,g in zip(self.pane.controls,("layers","mouse")):
            b.setIcon(icon(g,ACCENT if g=="layers" else INK))
        self.pane.changed.connect(self.refresh_view)
        self.action(side,"",shell.back,450,11,46,44,"back","plain",tip="返回运行中心")
        self.stack=self.area(QListWidget(side),22,78,470,120,20)
        self.stack.itemClicked.connect(self.pick)
        self.stack.itemDoubleClicked.connect(self.remove)
        self.stack.setToolTip("选择等待中的卡片查看输入。双击画布卡片切换断点")
        self.divider(side,23,207,469)
        self.title(side,"输入参数",28,219,250,44,21)
        self.params = self.area(Table(side,["参数","值"],[45,55],line=49,px=20),23,270,469,239)
        self.params.horizontalHeader().hide()
        lower=self.surface(10,561,1652,303,True)
        self.tab=self.area(Segments(lower,[" 执行记录"," 变量"," 输出"],tabs=True),20,7,419,57)
        for b,g in zip(self.tab.controls,("list","braces","terminal")):
            b.setIcon(icon(g,ACCENT if g=="list" else INK))
        self.tab.changed.connect(self.logs)
        self.search=self.area(line_edit(lower,"过滤事件",search=True),1289,14,341,44,19)
        self.search.textChanged.connect(self.logs)
        self.divider(lower,20,71,1612)
        self.log=self.area(Table(lower,["时间","节点","事件","详情"],[215,437,373,573],line=49,px=20),
                           20,77,1612,214)
        self.log.setStyleSheet("QHeaderView::section{background:white;color:#151a26;padding-left:12px;"
                               "border:0;border-bottom:1px solid #dfe3ed;}")
        self.log.setVerticalScrollMode(QAbstractItemView.ScrollPerItem)
        self.log.cellClicked.connect(self.inspect_row)
        self.placeholder=self.title(lower,"",50,161,1552,52,18,False,MUTED)
        self.placeholder.setAlignment(Qt.AlignCenter)
        self.placeholder.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.controls_enabled(False,False)

    def resized(self):
        space = self.log.height()-self.log.horizontalHeader().height()-2
        self.log.verticalHeader().setDefaultSectionSize(max(28,space//(3 if space>=84 else 2)))
        self.stack.setIconSize(QSize(round(25*self.scale),round(25*self.scale)))
        self.stack.setStyleSheet("QListWidget::item{height:%dpx;border:0;border-radius:9px;}"%round(44*self.scale))

    @staticmethod
    def collect(controls,data,gate):
        events = controls.trace.select(data["name"],data["session_id"])[0]
        locals_ = {}
        for e in (data.get("debug") or {}).get("entries",()):
            if gate:
                locals_[e["invocation_id"]]=gate.local_inputs(e["invocation_id"])
        return dict(events=[r for r in events[-600:] if r["kind"] not in ("frame","edge_traversed","node_elapsed")][-120:],
                    local=locals_)

    def empty(self,error):
        self.graphs = {}
        self.view.reason = "暂无可调试的运行，请先运行工作流" if not self.sid else "当前会话已结束或不可用"
        self.view.set_graph(None)
        self.model = None
        self.render({"events":[],"local":{}})
        self.placeholder.setToolTip(error)

    def render(self,payload):
        self.payload=payload
        data=self.session_data
        entries=(data.get("debug") or {}).get("entries",[])
        entry=next((e for e in entries if e["invocation_id"]==self.invocation),entries[0] if entries else {})
        if self.invocation!=entry.get("invocation_id"):
            self.inspect=""
        self.invocation=entry.get("invocation_id")
        self.refresh_view()
        self.logs()

    def toggle(self):
        self.command("resume" if (self.session_data.get("debug") or {}).get("paused") else "pause")

    def controls_enabled(self,ready,paused):
        self.play.setEnabled(ready)
        self.play.setText(" 继续" if paused else " 暂停")
        self.play.setIcon(icon("play" if paused else "pause","white"))
        for i,b in enumerate(self.steps):
            b.setEnabled(ready and paused and self.invocation is not None and not self.inspecting_other and (i!=2 or bool(self.waiting_path)))

    def refresh_view(self,*_):
        data=self.session_data
        debug=data.get("debug") or {}
        entries=debug.get("entries",[])
        entry=next((e for e in entries if e["invocation_id"]==self.invocation),{})
        self.inspecting_other=bool(self.inspect and self.inspect!=entry.get("node_id"))
        self.waiting_path=entry.get("node_id","").rpartition("/")[0]
        local=self.payload.get("local",{}).get(self.invocation,{})
        events=self.payload.get("events",[])
        self.controls_enabled(bool(data.get("active") and debug and not data.get("needs_user")),debug.get("paused"))
        key = self.inspect or entry.get("node_id") or next((r["node_id"] for r in reversed(events) if r.get("node_id")),"")
        self.path,_,leaf=str(key).rpartition("/")
        graph=self.graphs.get(self.path)
        if graph is not self.model:
            self.model=graph
            self.view.set_graph(graph)
        if data.get("session_id") and not graph:
            self.view.reason="未保留此次运行的画布快照"
        def ids(names):
            result=set()
            for path in names:
                root,_,last=str(path).rpartition("/")
                if root==self.path and last.isdecimal() and len(last)<12:
                    result.add(int(last))
            return result
        self.view.visited=ids(e.get("node_id") for e in events if e.get("kind")!="node_failed")
        self.view.breakpoints=ids(debug.get("breakpoints",()))
        self.view.focus=int(leaf) if leaf.isdecimal() and len(leaf)<12 else None
        self.view.update()
        names=debug.get("breakpoints",[]) if self.pane.index() else [e["node_id"] for e in entries]
        stack_key=(self.pane.index(),tuple(names),self.invocation,tuple(e["invocation_id"] for e in entries),
                   data.get("name"),data.get("state"),self.inspect,tuple(c["call_id"] for c in data.get("calls",[])))
        if stack_key!=self.last_stack:
            self.last_stack=stack_key
            self.stack.clear()
            def row(title,glyph,meta,tint=INK):
                item=QListWidgetItem(icon(glyph,tint),title)
                item.setToolTip(title)
                item.setData(Qt.UserRole,meta)
                self.stack.addItem(item)
                return item
            if not self.pane.index():
                row("  "+str(data.get("name") or self.name or "尚未选择会话"),"workflow",("",""))
                for c in data.get("calls",[]):
                    row("     └ "+str(c.get("workflow_name") or c["call_id"]),"layers",("path",str(c.get("node_path") or "")))
            if not names:
                msg = "双击画布卡片设置断点" if self.pane.index() else (
                    "等待下个断点" if data.get("active") else STATES.get(data.get("state"),"暂无运行"))
                row("  "+msg,"info",None,MUTED)
            for i,k in enumerate(names):
                n=self.lookup(k)
                title="  "+(node_title(n)+"   "+number(n) if n else str(k))
                if self.pane.index():
                    row(title,"circle",("break",k),"#f24752")
                else:
                    ident=entries[i]["invocation_id"]
                    item=row("     └ "+title+(f"   · {ident}" if len(entries)>1 else ""),
                             CARD_ICONS.get(n.get("type"),"box"),("entry",ident))
                    if self.invocation==ident:
                        self.stack.setCurrentItem(item)
        items=list(fields(self.lookup(key),local if key==entry.get("node_id") else {}))
        if not items:
            items=[("节点路径",str(key or "—"))]
        if items!=self.last_inputs:
            self.last_inputs=items
            self.params.setRowCount(0)
            for pair in items:
                i=self.params.add(pair)
                self.params.item(i,1).setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)

    def full_key(self,k):
        return (self.path+"/" if self.path else "")+str(k)

    def select_node(self,k):
        self.inspect=self.full_key(k)
        self.refresh_view()

    def inspect_row(self,i,_):
        key=self.log.item(i,0).data(Qt.UserRole)
        if key:
            self.inspect=str(key)
            self.refresh_view()

    def pick(self,item):
        meta=item.data(Qt.UserRole)
        if not meta:
            return
        kind,value=meta
        if kind=="entry":
            self.invocation=value
            self.inspect=""
        else:
            self.inspect=value
        self.refresh_view()
        self.logs()

    def remove(self,item):
        meta=item.data(Qt.UserRole)
        if meta and meta[0]=="break":
            self.change_point(meta[1])

    def breakpoint(self,k):
        self.change_point(self.full_key(k))

    def change_point(self,key):
        _,gate=current_session(self.controls,self.sid)
        if not gate:
            self.info("本次运行没有可用的调试会话")
            return
        try:
            self.session_data["debug"]=gate.toggle_point(key)
            self.restart()
        except ValueError as e:
            self.info(e)

    def logs(self,*_):
        tab=self.tab.index()
        debug=self.session_data.get("debug") or {}
        entries=debug.get("entries",[])
        events=self.payload.get("events",[])
        local=self.payload.get("local",{})
        search=self.search.text().casefold().strip()
        changes=(tab,search,self.invocation,tuple(e.get("cursor") for e in events),
                 tuple(e["invocation_id"] for e in entries), self.session_data.get("progress"),debug.get("reason"))
        if changes==self.last_log:
            return
        self.last_log=changes
        rows=[]
        if tab==1:
            for k,v in local.get(self.invocation,{}).get("variables",()):
                rows.append((None,"",("—",k,"当前变量",v)))
            for k,v in self.session_data.get("progress",{}).items():
                rows.append((None,"",("—",k,"任务进度",v)))
        else:
            for e in events:
                kind=e["kind"]
                if tab==2 and not (e.get("message") or kind in ("node_failed","action.end","call.return","node_finished","recognition.end")):
                    continue
                key=e.get("node_id")
                d=e.get("details") or {}
                title=node_title(self.lookup(key)) or d.get("node_type") or str(key or "—")
                event_title="识别完成" if kind=="node_finished" and type(d.get("matched")) is bool else NAMES.get(kind,kind)
                rows.append((key,kind,(clock(e.get("t_ms") or 0),title,event_title,description(e))))
            if not tab:
                for e in entries:
                    key=e["node_id"]
                    ms=local.get(e["invocation_id"],{}).get("t_ms")
                    rows.append((key,"break",(clock(ms) if ms is not None else "—",node_title(self.lookup(key)) or key,
                                 "断点暂停" if debug.get("reason")=="breakpoint" else "暂停","等待继续")))
        scroll=self.log.verticalScrollBar()
        follow=scroll.value()>=scroll.maximum()-2
        old=scroll.value()
        self.log.setUpdatesEnabled(False)
        self.log.setRowCount(0)
        for key,kind,values in rows:
            if search and search not in " ".join(map(str,values)).casefold():
                continue
            i=self.log.add(values,key)
            if key:
                c=self.lookup(key).get("type")
                self.log.item(i,1).setIcon(icon(CARD_ICONS.get(c,"box"),ACCENT if c=="图片" else INK))
            if kind=="break":
                for col in range(4):
                    self.log.item(i,col).setBackground(QColor("#fff4d6"))
                self.log.item(i,2).setIcon(icon("pause",AMBER))
            elif kind in ("node_finished","recognition.end"):
                self.log.item(i,2).setIcon(icon("circle-check",GREEN))
            elif kind=="node_started":
                self.log.item(i,2).setIcon(icon("play",INK))
        self.log.setUpdatesEnabled(True)
        if follow:
            self.log.scrollToBottom()
        else:
            scroll.setValue(old)
        self.placeholder.setVisible(not self.log.rowCount())
        self.placeholder.setText("没有匹配的事件" if search else ("暂无执行记录","暂无变量或进度","暂无输出")[tab])
