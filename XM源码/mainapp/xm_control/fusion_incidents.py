"""Incident journal with session-safe navigation into local recordings."""
from datetime import datetime,timedelta
from PySide6.QtCore import Qt, QTimer, QSignalBlocker, QRectF
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QAbstractItemView,QMessageBox
from .fusion_kit import (Board, ImageView, ACCENT, MUTED, GREEN, RED, INK, select, icon,
                         label_icon, line_edit, recolor, ellipsis, guarded)
from .fusion_capture import Job
from .fusion_archive import ListCards, incident_context, show_snapshot
from .watchdog_panel import MEDIA, STATES, INCIDENT_NAMES as NAMES, summary, status_text


def stamp(row,full=False):
    try:
        return datetime.fromtimestamp(row["created_at"]).strftime("%Y-%m-%d %H:%M:%S" if full else "%H:%M:%S")
    except (OSError,ValueError,OverflowError):
        return "—"


class IncidentRows(ListCards):
    def __init__(self,view,page):
        super().__init__(view,617,102)
        self.page=page

    def content(self,p,index):
        if not 0<=index<len(self.page.rows):
            return
        row=self.page.rows[index]
        ok=row["status"]=="recovered"
        self.write(p,28,21,116,60,stamp(row),21)
        icon("circle-check" if ok else "triangle-alert", GREEN if ok else "#f5a000",36).paint(
            p,QRectF(153,31,36,36).toRect())
        label=NAMES.get(row["rule_id"],row["rule_id"])
        self.write(p,213,12,287,42,label,22,True)
        self.write(p,213,51,287,35,row["name"],19,False,MUTED)
        color=GREEN if ok else RED if row["status"]=="stopped" else ACCENT
        badge=QColor(color)
        badge.setAlpha(28)
        p.setBrush(badge)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(498,31,105,39),18,18)
        value=status_text(row)
        self.write(p,499,31,103,39,value,18 if len(value)<=5 else 15,True,color,Qt.AlignCenter)


class IncidentsPage(Board):
    def __init__(self,shell,sid=""):
        super().__init__(shell)
        self.sid=sid
        self.generation=-1
        self.rows=[]
        self.snapshot={}
        self.job=Job(self)
        self.serial=0
        self.active=False
        self.breadcrumb("异常记录","clock")
        self.action(self,"只读历史",self.all_events,1486,22,165,46,"history",tip="打开本地历史")
        left=self.surface(12,94,644,766)
        self.kind=self.area(select(left,[("全部规则","")]+[(v,k) for k,v in NAMES.items()]),25,17,215,46,20)
        self.divider(left,264,25,1,31)
        self.when=self.area(select(left,[("全部时间",0),("今天",1),("近 7 天",7),("近 30 天",30)]),289,17,168,46,20)
        self.filters=self.action(left,"",self.toggle_filter,504,17,49,46,"filter","plain",tip="筛选状态与会话")
        self.search_btn=self.action(left,"",self.toggle_search,562,17,55,46,"search",tip="搜索工作流或编号")
        self.search=self.area(line_edit(left,"名称、异常或录制编号",search=True),24,77,594,44,19)
        self.state=self.area(select(left,[("全部状态","")]+[(v,k) for k,v in STATES.items()]),25,77,226,44,19)
        self.session=self.area(select(left,[("当前会话",sid),("全部会话","")] if sid else [("全部会话","")]),272,77,345,44,19)
        self.search.hide()
        self.state.hide()
        self.session.hide()
        self.list=QListWidget(left)
        self.list.setMouseTracking(True)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setResizeMode(QListWidget.Adjust)
        self.list.setItemDelegate(IncidentRows(self.list,self))
        self.list.currentRowChanged.connect(self.load)
        self.list.itemDoubleClicked.connect(self.details)
        self.status=self.title(left,"",27,710,593,41,17,False,MUTED)
        self.panel=right=self.surface(667,94,995,766)
        self.title(right,"异常现场",30,9,340,55,27)
        self.media=self.title(right,"",465,11,492,51,20,False)
        self.media.setAlignment(Qt.AlignVCenter|Qt.AlignRight)
        self.divider(right,29,67,940)
        self.frame=self.area(ImageView(right,"尚未选择记录"),23,81,948,347)
        self.frame_meta={}
        self.frame.expandable(self.enlarge,"查看异常画面")
        self.near=self.title(right,"",56,380,881,35,17,False)
        self.near.setAlignment(Qt.AlignCenter)
        recolor(self.near,"white","rgba(20,26,42,200)",7)
        self.near.hide()
        self.lines=[]
        for i in range(4):
            y=440+42*i
            self.lines.append((self.title(right,"",35,y,250,42,19,False,MUTED),
                               self.title(right,"",307,y,636,42,20,False)))
            self.divider(right,30,y+41,938)
        self.reason=self.action(right,"",self.details,30,622,941,52,"info","plain",19,tip="查看完整异常详情")
        self.reason.setStyleSheet("QPushButton{background:#f1f3f8;color:#46506b;text-align:left;padding-left:19px;}"
                                  "QPushButton:hover{background:#e7ecff;}")
        self.stop=self.action(right,"停止该会话",self.stop_session,31,696,196,47,"stop","danger")
        self.workflow=self.action(right,"查看历史工作流",self.flow,521,696,248,47,"workflow",px=20)
        self.play=self.action(right,"定位回放",self.jump,792,696,179,47,"play","primary",20)
        self.timer=QTimer(self,interval=950)
        self.timer.timeout.connect(self.poll)
        for obj in (self.kind,self.when,self.state,self.session):
            obj.currentIndexChanged.connect(self.reload)
        self.search.textChanged.connect(self.reload)
        self.reload()

    def resized(self):
        if not hasattr(self,"list"):
            return
        y=133 if not self.search.isHidden() or not self.state.isHidden() else 80
        self.position(self.list,(14,y,617,703-y),None,False)
        self.list.doItemsLayout()
        self.reason_text()

    def toggle_filter(self):
        visible=self.state.isHidden()
        self.search.hide()
        self.state.setVisible(visible)
        self.session.setVisible(visible)
        self.resized()

    def toggle_search(self):
        self.state.hide()
        self.session.hide()
        self.search.setVisible(self.search.isHidden())
        if not self.search.isHidden():
            self.search.setFocus()
        self.resized()

    def activate(self,visible):
        self.active=visible
        if visible:
            self.timer.start()
            self.reload()
        else:
            self.serial+=1
            self.timer.stop()

    def shutdown(self):
        super().shutdown()
        self.job.close()

    def poll(self):
        self.controls.incidents.sealed(self.controls.recordings.active)
        if self.generation!=self.controls.incidents.changed:
            self.reload()
        else:
            self.update_stop()

    def current(self):
        i=self.list.currentRow()
        return self.rows[i] if 0<=i<len(self.rows) else None

    def reload(self,*_):
        current=(self.current() or {}).get("incident_id")
        journal=self.controls.incidents
        self.generation=journal.changed
        days=self.when.currentData() or 0
        start=(datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)-timedelta(days=days-1)).timestamp() if days else None
        kwargs=dict(session_id=self.session.currentData(),rule_id=self.kind.currentData(),
                    status=self.state.currentData(),created_from=start,limit=200)
        result=journal.query(**kwargs)
        rows=result["incidents"]
        if result["next_cursor"]:
            rows.extend(journal.query(cursor=result["next_cursor"],**kwargs)["incidents"])
        query=self.search.text().casefold().strip()
        self.rows=[r for r in rows if not query or any(query in str(r.get(k) or "").casefold()
                   for k in ("name","session_id","recording_id","incident_id","reason","node_id"))]
        info=[]
        if self.session.currentData():
            info.append("当前会话 "+self.sid[:8])
        if self.state.currentData():
            info.append(self.state.currentText())
        if query:
            info.append("搜索 “"+query[:20]+"”")
        if info or not self.rows:
            info.append(f"共 {len(self.rows)} 条" if self.rows else "暂无符合条件的异常")
        self.status.setText(result["warning"] or "  ·  ".join(info))
        with QSignalBlocker(self.list):
            self.list.clear()
            index=0
            for i,row in enumerate(self.rows):
                if row["incident_id"]==current:
                    index=i
                item=QListWidgetItem()
                item.setToolTip(stamp(row,True)+" · "+row["reason"])
                item.setData(Qt.AccessibleTextRole,NAMES.get(row["rule_id"],row["rule_id"])+" "+status_text(row))
                self.list.addItem(item)
            if self.rows:
                self.list.setCurrentRow(index)
        self.resized()
        self.load()

    def update_stop(self):
        row=self.current()
        session=self.controls.manager.session_by_id(row["session_id"]) if row else None
        self.stop.setVisible(bool(session and session.is_active))

    def load(self,*_):
        self.serial+=1
        row=self.current()
        self.snapshot={}
        self.workflow.setEnabled(False)
        self.workflow.setText("查看历史工作流")
        self.play.setEnabled(False)
        self.near.hide()
        self.update_stop()
        self.frame.set_image(None)
        self.frame.empty="暂无异常现场"
        self.reason_text()
        for k,v in self.lines:
            k.clear()
            v.clear()
        self.media.clear()
        if not row:
            return
        self.media.setText(MEDIA.get(row.get("evidence"),"无回放"))
        if row.get("code") and str(row.get("node_id") or "").partition("/")[0].isdecimal():
            self.workflow.setText("定位卡片")
            self.workflow.setEnabled(True)
        self.frame.empty=self.media.text()
        hit=next((h for h in row["hits"] if h["rule_id"]==row["rule_id"]),{})
        metric=f'{hit["value"]} {hit["unit"]}' if hit else "—"
        label="重复次数" if row["rule_id"] in ("repeated_node","repeated_action") else "触发值"
        path=str(row.get("node_id") or "—")
        if row.get("member_index"):
            path+=f" · 成员 #{row['member_index']}"
        for pair,content in zip(self.lines,[("发生时间",stamp(row)),("节点路径",path),
                                  (label,metric),("最近检查点",row.get("checkpoint_id") or "—")]):
            pair[0].setText(content[0])
            pair[1].setText(str(content[1]))
            pair[1].setToolTip(str(content[1]))
        if self.active and "timeline" in row["next_actions"] and not self.job.future:
            serial=self.serial
            self.frame.empty="正在加载画面…"
            library=self.controls.recordings.library
            def done(result,error):
                if not self.active:
                    return
                if serial!=self.serial or library is not self.controls.recordings.library:
                    self.load()
                    return
                if error:
                    self.frame.empty="无法读取回放"
                    self.frame.setToolTip(error)
                    self.media.setText("回放不可用")
                    self.frame.update()
                    return
                self.snapshot,image,note,self.frame_meta=result
                self.frame.empty=note or "没有可用画面"
                self.frame.setToolTip(note)
                self.frame.set_image(image)
                self.near.setText(note)
                self.near.setVisible(bool(note and image is not None))
                self.play.setEnabled(True)
                if self.snapshot.get("nodes"):
                    self.workflow.setText("查看历史工作流")
                    self.workflow.setEnabled(True)
            self.job.submit(incident_context,done,library,row)

    def enlarge(self):
        from .fusion_media import inspect_frame
        return inspect_frame(self.shell,self.frame.image,self.frame_meta,"异常画面")

    def reason_text(self):
        row=self.current()
        value=row["reason"] if row else "选择左侧记录可查看详情"
        self.reason.setToolTip(value)
        self.reason.setText("  "+self.reason.fontMetrics().elidedText(value,Qt.ElideRight,max(20,self.reason.width()-85)))
        self.reason.setEnabled(bool(row))

    def stop_session(self):
        row=self.current()
        if row:
            guarded(self,lambda:self.controls.stop(row["name"],row["session_id"]))
            self.update_stop()

    def details(self,*_):
        if self.current():
            dlg=QMessageBox(self)
            dlg.setTextFormat(Qt.PlainText)
            dlg.setWindowTitle("异常记录")
            dlg.setText(summary(self.current()))
            dlg.exec()

    def flow(self):
        if self.current() and self.snapshot.get("nodes"):
            show_snapshot(self,self.snapshot,self.current().get("node_id"))
        elif self.current() and self.current().get("code"):
            guarded(self, self.focus_failed_node)

    def focus_failed_node(self):
        from .documents import fingerprint
        row=self.current()
        canvas=self.controls.canvas
        if canvas.name!=row["name"]:
            raise ValueError("请先打开此异常对应的工作流。")
        doc=canvas.snapshot(False)
        rev=row["source_revision"]
        if not rev or doc["dirty"] or rev not in (doc["revision"],fingerprint(canvas.graph())):
            raise ValueError("工作流版本已变化，请通过历史回放查看原始卡片。")
        canvas.focus(row["name"],[int(str(row["node_id"]).partition("/")[0])])
        self.shell.switch(0)

    def jump(self):
        row=self.current()
        if row and self.play.isEnabled():
            self.shell.open("history",sid=row["session_id"],key=row["recording_id"],event=row)

    def all_events(self):
        self.shell.open("history",sid=self.session.currentData() or "")
