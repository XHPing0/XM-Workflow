"""Local recording browser and non-destructive clip export."""
from datetime import datetime
from threading import Event
from PySide6.QtCore import Qt,QTimer,QSignalBlocker,QRectF,QUrl
from PySide6.QtGui import QColor,QPainterPath,QDesktopServices
from PySide6.QtWidgets import QListWidget,QListWidgetItem,QAbstractItemView,QCheckBox,QProgressBar,QMessageBox,QMenu
from .fusion_kit import (Board,ImageView,Switch,INK,MUTED,ACCENT,icon,line_edit,select,guarded)
from .fusion_capture import Job
from .fusion_archive import ListCards,verify
from .fusion_media import Transport,Timestamp,Scale
from .recording_panel import MODES,STATES
from .player import clock
from .timeline import recording_frame
from .clips import export_clip


def tiny(library,row,t=None):
    try:
        start,end=row["start_ms"],row["end_ms"]
        image,_=recording_frame(library,row["recording_id"],t_ms=start+(end-start)*.5 if t is None else t)
        return image.scaled(312,176,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    except (ValueError,OSError,TypeError,KeyError):
        return None


def movie(library,row,event=None):
    import json
    key=row["recording_id"]
    with library.open(key) as (db,info):
        verify(info,event or row)
        if info.get("status") not in ("ready","partial"):
            raise ValueError("请等待录制封存完成")
        times=[t for (t,) in db.execute("select t from events where track='video' order by t,id")]
        exact=False
        if event:
            match=db.execute("select data from events where seq=? and kind='watchdog.incident' and track='workflow' limit 1",
                             (event["event_seq"],)).fetchone()
            if match:
                entry=json.loads(match[0])
                exact=entry.get("incident_id")==event["incident_id"]
        markers=[t for (t,) in db.execute("select t from events where track in ('incident','marker') order by t limit 500")]
    a,b=info["start_ms"],info["end_ms"]
    strip=[tiny(library,info,a+(i+.5)*(b-a)/7) for i in range(7)] if times else []
    return info,times,markers,strip,exact


class RecordRows(ListCards):
    def __init__(self,view,page):
        super().__init__(view,587,169)
        self.page=page

    def content(self,p,index):
        if index>=len(self.page.rows):
            return
        row=self.page.rows[index]
        pic=self.page.thumbs.get(row["recording_id"])
        duration=clock(max(0,row.get("end_ms",0)-row.get("start_ms",0))).split(".")[0]
        thumb=QRectF(24,20,248,128)
        p.save()
        path=QPainterPath()
        path.addRoundedRect(thumb,12,12)
        p.setClipPath(path)
        p.fillRect(thumb,QColor("#e4e9f5"))
        if pic and not pic.isNull():
            scale=max(thumb.width()/pic.width(),thumb.height()/pic.height())
            target=QRectF(0,0,pic.width()*scale,pic.height()*scale)
            target.moveCenter(thumb.center())
            p.drawImage(target,pic)
        else:
            icon("film",MUTED,30).paint(p,QRectF(130,65,30,30).toRect())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(21,32,48,175))
        p.drawRoundedRect(QRectF(207,117,65,32),10,10)
        self.write(p,207,115,65,34,duration,17,False,"white",Qt.AlignCenter)
        p.restore()
        offset=0
        if row.get("protected"):
            icon("shield-check",INK,24).paint(p,QRectF(301,46,26,28).toRect())
            offset=36
        self.write(p,302+offset,37,270-offset,47,row.get("name") or "未知录制",22,True)
        try:
            date=datetime.fromtimestamp(row["created_at"]).strftime("%H:%M")
        except (KeyError,OverflowError,ValueError,OSError):
            date="—"
        suffix="" if row.get("status")=="ready" else "   "+STATES.get(row.get("status"),"")
        self.write(p,302,84,270,39,date+"     "+duration+suffix,19,False,MUTED)


class HistoryPage(Board):
    def __init__(self,shell,sid="",key="",event=None,receiver=None):
        super().__init__(shell)
        self.service=self.controls.recordings
        self.library=self.service.library
        self.sid,self.target,self.incident=sid,key,event
        self.rows=[]
        self.thumbs={}
        self.key=""
        self.index=0
        self.serial=0
        self.version=0
        self.active=False
        self.evidence=False
        self.busy=False
        self.cancel=Event()
        self.catalog_job=Job(self)
        self.movie_job=Job(self)
        self.thumb_job=Job(self)
        self.export_job=Job(self)
        self.delay=QTimer(self,singleShot=True,interval=210)
        self.delay.timeout.connect(self.search)
        self.receiver=receiver
        if receiver or event or shell.tab()!=1 or shell.page_id() in ("demo","incidents"):
            name="视觉工作台" if receiver else "异常记录" if event or shell.page_id()=="incidents" else "操作示范" if shell.page_id()=="demo" else "返回"
            self.action(self,name,shell.back,20,10,181,53,"left","plain",21,size=25)
            self.divider(self,219,24,1,27)
            self.title(self,"选择历史画面" if receiver else "历史回放",249,10,142,51,21,False)
        else:
            self.breadcrumb("历史回放","history")
        self.usage=self.title(self,"",393,12,135,50,18,False)
        self.progress=self.area(QProgressBar(self),523,31,151,12)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet("QProgressBar{border:none;background:#dce1ed;border-radius:6px;}"
                                    "QProgressBar::chunk{border-radius:6px;background:#5266ff;}")
        self.action(self,"打开目录",self.folder,713,14,157,46,"folder",px=20)
        self.filter_session=self.action(self,"会话 "+sid[:8],self.unpin,908,14,209,46,"close","tint",18,tip="取消会话筛选")
        self.filter_session.setVisible(bool(sid))
        self.refresh_button=self.action(self,"",self.reload,1530,13,53,47,"refresh","plain",tip="刷新历史")
        self.more=self.action(self,"",self.menu,1600,13,53,47,"more","plain",tip="更多操作与授权")
        left=self.surface(8,78,618,783)
        self.query=self.area(line_edit(left,"搜索录制",search=True),35,22,354,45,20)
        self.kind=self.area(select(left,[("全部类型","")]+[(v,k) for k,v in MODES.items()]+[("含异常","alerts")]),409,22,187,45,20)
        self.query.textChanged.connect(lambda:self.delay.start())
        self.kind.currentIndexChanged.connect(self.search)
        self.list=self.area(QListWidget(left),18,86,587,564)
        self.list.setResizeMode(QListWidget.Adjust)
        self.list.setMouseTracking(True)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setItemDelegate(RecordRows(self.list,self))
        self.list.currentRowChanged.connect(self.choose)
        self.list.itemDoubleClicked.connect(self.full)
        self.list.verticalScrollBar().valueChanged.connect(self.fill_thumbnails)
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self.row_menu)
        self.counter=self.title(left,"",29,650,409,43,17,False,MUTED)
        self.prev=self.action(left,"",lambda:self.page(-1),468,650,48,41,"left","plain",tip="上一页")
        self.next=self.action(left,"",lambda:self.page(1),536,650,48,41,"chevron-right","plain",tip="下一页")
        self.divider(left,34,698,560)
        self.title(left,"保护录制",34,715,105,45,20,False)
        self.protect=self.area(Switch(left,"保护录制"),142,721,60,32)
        self.protect.toggled.connect(self.lock)
        self.trash=self.action(left,"",self.delete,536,710,56,51,"trash","plain",size=27,tip="删除选中录制")
        right=self.surface(635,78,1029,783)
        self.title(right,"画面预览" if receiver else "回放与选段",32,12,238,55,27)
        self.notice=self.title(right,"",250,17,590,46,18,False,MUTED)
        self.play=self.action(right,"",self.toggle,861,13,48,46,"play","plain",tip="预览选区")
        self.listen=self.action(right,"",self.toggle_sound,911,13,48,46,"volume","plain",tip="播放讲解")
        self.listen.setCheckable(True)
        if receiver or event:
            self.action(right,"",shell.back,961,13,46,46,"close","plain",tip="返回")
        self.image=self.area(ImageView(right,"选择一条录制可预览画面"),43,84,940,359)
        self.image.clicked.connect(self.toggle)
        self.strip=self.area(Scale(right),24,460,979,133)
        self.strip.handles.connect(self.select_range)
        self.transport=Transport(self,self.image)
        self.transport.positionChanged.connect(self.strip.seek)
        self.transport.playingChanged.connect(lambda on:self.play.setIcon(icon("pause" if on else "play")))
        self.strip.sought.connect(self.transport.seek)
        self.title(right,"开始",43,621,61,45,20,False)
        self.title(right,"结束",313,621,61,45,20,False)
        self.start=self.area(Timestamp(right,"片段开始"),103,624,151,42,19)
        self.end=self.area(Timestamp(right,"片段结束"),373,624,156,42,19)
        self.start.changed.connect(lambda x:self.select_range(x,self.end.value))
        self.end.changed.connect(lambda x:self.select_range(self.start.value,x))
        self.divider(right,564,633,1,26)
        self.duration=self.title(right,"",599,621,312,46,19,False,MUTED)
        self.divider(right,33,685,976)
        self.audio=self.area(QCheckBox("包含讲解与字幕",right),39,707,251,47,21)
        self.audio.setStyleSheet("QCheckBox::indicator{width:17px;height:17px;border:2px solid #596075;border-radius:5px;background:white;}QCheckBox::indicator:checked{border:4px solid #5062ff;background:#aeb8ff;}")
        self.demo=self.action(right,"操作示范",self.demonstrate,327,706,173,47,"mic","plain",19)
        self.review=self.action(right,"完整回放",self.full,532,706,162,47,"film","plain",19)
        self.export=self.action(right,"使用此画面" if receiver else "导出片段",self.use_frame if receiver else self.export_clip,
                                806,705,204,52,"check" if receiver else "download","primary",20)
        if receiver:
            for obj in (self.audio,self.demo,self.review,self.more):
                obj.hide()
            self.title(right,"拖动时间轴定位画面，再用于离线识别测试",41,706,738,50,18,False,MUTED)
        self.enable(False)

    def use_frame(self):
        self.transport.pause()
        t=self.transport
        if not t.meta or t.raw is None or t.loaded!=t.wanted or t.key!=self.key:
            return self.info("请等待当前画面加载完成，或选择其他时间点")
        from .timeline import preferred_frame
        current=t.raw
        def done(data,error):
            if not self.active or self.disposed:
                return
            self.export.setEnabled(True)
            if error:
                return self.info(error)
            if current is not t.raw or t.loaded!=t.wanted:
                return self.info("已切换画面，请重新选择")
            try:
                self.receiver(*data)
            except (KeyError,ValueError,TypeError) as exc:
                return self.info(str(exc))
            self.shell.back()
        if self.export_job.submit(preferred_frame,done,t.library,t.raw,t.meta):
            self.export.setEnabled(False)

    def resized(self):
        if hasattr(self,"list"):
            self.list.doItemsLayout()

    def enable(self,ready):
        for obj in (self.export,self.play,self.start,self.end,self.strip,self.demo,self.review):
            obj.setEnabled(ready)
        row=self.current()
        self.protect.setEnabled(ready)
        self.trash.setEnabled(ready and not row.get("protected"))
        self.audio.setEnabled(bool(ready and (row.get("audio") or row.get("has_transcript"))))
        self.listen.setEnabled(bool(ready and row.get("audio")))

    def current(self):
        i=self.list.currentRow()
        return self.rows[i] if 0<=i<len(self.rows) else {}

    def activate(self,visible):
        self.active=visible
        if visible:
            self.reload()
        else:
            self.resume_at=(self.key,self.transport.position,self.start.value,self.end.value,
                            self.list.verticalScrollBar().value()) if self.key and self.transport.loaded is not None else None
            self.delay.stop()
            self.transport.pause()
            self.version+=1
            self.serial+=1

    def shutdown(self):
        super().shutdown()
        self.cancel.set()
        self.transport.close()
        for job in (self.catalog_job,self.movie_job,self.thumb_job,self.export_job):
            job.close()

    def leave(self):
        if self.busy:
            if QMessageBox.question(self,"片段正在导出","确定取消导出并离开？",QMessageBox.Yes|QMessageBox.No,
                                    QMessageBox.No)!=QMessageBox.Yes:
                return False
            self.cancel.set()
        return True

    def unpin(self):
        self.sid=""
        self.filter_session.hide()
        self.search()

    def search(self,*_):
        self.index=0
        self.target=""
        self.incident=None
        self.reload()

    def page(self,direction):
        self.index=max(0,self.index+direction*50)
        self.target=""
        self.incident=None
        self.reload()

    @staticmethod
    def catalog(library,options,target):
        result=library.catalog(**options)
        if target and not any(r["recording_id"]==target for r in result["recordings"]):
            while result["next_cursor"] is not None:
                options["cursor"]=result["next_cursor"]
                result=library.catalog(**options)
                if any(r["recording_id"]==target for r in result["recordings"]):
                    break
        return result,options["cursor"],sum(library.sizes().values())

    def reload(self):
        if not self.active or self.disposed:
            return
        if self.service.library is not self.library:
            self.library=self.service.library
            self.thumbs.clear()
            self.incident=None
            self.target=""
            self.index=0
        self.version+=1
        self.serial+=1
        self.enable(False)
        self.transport.reset()
        if self.catalog_job.future:
            return
        version=self.version
        mode=self.kind.currentData()
        opts=dict(cursor=self.index,session_id=self.sid or None,query=self.query.text().strip(),
                  has_incident=True if mode=="alerts" else None,mode="" if mode=="alerts" else mode)
        def done(out,error):
            if not self.active:
                return
            if version!=self.version or self.service.library is not self.library:
                self.reload()
                return
            if error:
                self.counter.setText("无法读取历史目录")
                self.counter.setToolTip(error)
                self.populate([],None)
                return
            data,self.index,size=out
            self.set_usage(size)
            self.counter.setText("尚无对应录制" if not data["total"] else (
                f"第 {self.index//50+1} 页 · 共 {data['total']} 条" if data["total"]>50 else ""))
            self.prev.setVisible(self.index>0)
            self.next.setVisible(data["next_cursor"] is not None)
            self.populate(data["recordings"],self.target)
        self.catalog_job.submit(self.catalog,done,self.library,opts,self.target)

    def set_usage(self,size):
        panel=self.service.panel
        quota=(panel.quota.value() if panel else 5120)*1024**2
        amount=f"{size/1024**3:.1f} GB" if size>=1024**3 else f"{size/1024**2:.0f} MB"
        title=f"{amount} / {quota/1024**3:g} GB"
        self.usage.setText(title)
        self.usage.setToolTip(title+" · 当前历史目录与录制配额")
        self.progress.setValue(min(100,round(100*size/max(1,quota))))

    def populate(self,rows,target):
        self.rows=rows
        self.thumbs={r["recording_id"]:self.thumbs[r["recording_id"]] for r in rows if r["recording_id"] in self.thumbs}
        focus=-1 if target and self.incident else 0
        with QSignalBlocker(self.list):
            self.list.clear()
            for i,r in enumerate(rows):
                if r["recording_id"]==target:
                    focus=i
                item=QListWidgetItem()
                item.setToolTip(str(r.get("name") or "")+" · "+r["recording_id"]+"\\n"+str(r.get("reason") or ""))
                item.setData(Qt.AccessibleTextRole,r.get("name") or "未知录制")
                self.list.addItem(item)
            self.list.setCurrentRow(focus if rows else -1)
        self.choose()
        self.fill_thumbnails()

    def fill_thumbnails(self,*_):
        if not self.active or not hasattr(self,"list") or self.thumb_job.future or self.disposed:
            return
        rect=self.list.viewport().rect()
        for i,r in enumerate(self.rows):
            key=r["recording_id"]
            item=self.list.item(i)
            if (item and self.list.visualItemRect(item).intersects(rect) and key not in self.thumbs
                    and r.get("status") in ("ready","partial")):
                library=self.library
                def done(image,error):
                    if self.library is library and any(key==o["recording_id"] for o in self.rows):
                        self.thumbs[key]=image
                        self.list.viewport().update()
                    self.fill_thumbnails()
                self.thumb_job.submit(tiny,done,library,r)
                return

    def choose(self,*_):
        self.serial+=1
        if not self.active:
            return
        serial=self.serial
        row=self.current()
        self.enable(False)
        self.transport.reset()
        self.strip.span(0,0)
        self.start.put(0)
        self.end.put(0)
        self.duration.clear()
        self.notice.clear()
        self.audio.setChecked(False)
        self.evidence=False
        self.listen.setChecked(False)
        self.transport.sound=False
        self.key=row.get("recording_id","")
        if self.key:
            self.target=self.key
        with QSignalBlocker(self.protect):
            self.protect.setChecked(row.get("protected",False))
        if not self.key:
            self.image.empty="未找到异常对应的录制" if self.incident else "选择一条录制可预览画面"
            return
        if row.get("status") not in ("ready","partial"):
            self.image.empty=STATES.get(row.get("status"),"暂不可用")
            return
        self.image.empty="正在读取时间轴…"
        if self.movie_job.future:
            return
        event=self.incident if self.incident and self.incident["recording_id"]==self.key else None
        def done(out,error):
            if not self.active:
                return
            if self.library is not self.service.library:
                self.reload()
                return
            if serial!=self.serial:
                if not self.catalog_job.future:
                    self.choose()
                return
            if error:
                self.image.empty="无法读取这条录制"
                self.image.setToolTip(error)
                self.image.update()
                self.info(error)
                return
            info,times,markers,strip,exact=out
            a,b=info["start_ms"],info["end_ms"]
            self.strip.span(a,b)
            self.strip.samples=strip
            self.strip.markers=markers
            remembered=getattr(self,"resume_at",None)
            self.resume_at=None
            restore=remembered and remembered[0]==self.key and a<=remembered[2]<remembered[3]<=b
            stamp=remembered[1] if restore else event["t_ms"] if event else (a+b)/2
            self.transport.bind(self.library,self.key,info,times,stamp)
            if restore:
                self.select_range(remembered[2],remembered[3],seek=False)
                self.list.verticalScrollBar().setValue(remembered[4])
            else:
                self.select_range(a,b,seek=False)
            self.enable(True)
            self.play.setEnabled(bool(times))
            self.export.setEnabled(b>a and not self.busy)
            if event:
                msg="异常位置 "+clock(event["t_ms"]) if exact else "原事件未保留 · 已定位到相邻时间"
                self.notice.setText(msg)
            elif info["status"]=="partial":
                self.notice.setText("仅部分可用 · 缺帧 "+str(info.get("dropped_frames",0)))
        self.movie_job.submit(movie,done,self.library,row,event)

    def select_range(self,a,b,seek=True):
        if not self.transport.first<=a<b<=self.transport.last:
            self.start.put(self.start.value)
            self.end.put(self.end.value)
            if seek:
                self.info("时间区间必须在当前录制内，结束时间应晚于开始时间")
            return
        changed_start=a!=self.start.value
        self.start.put(a)
        self.end.put(b)
        self.strip.selection=(a,b)
        self.strip.update()
        self.duration.setText(f"时长   {(b-a)/1000:.4g} 秒")
        if seek:
            self.transport.seek(a if changed_start else b)

    def toggle(self,*_):
        if self.transport.started is not None:
            self.transport.pause()
        else:
            a,b=self.start.value,self.end.value
            t=self.transport.position
            self.transport.play(t if a<=t<b else a,b)

    def toggle_sound(self):
        self.transport.sound=self.listen.isChecked()
        self.transport.listen()

    def full(self,*_):
        if self.key and self.review.isEnabled():
            self.transport.pause()
            row=self.current()
            item=self.incident if self.incident and self.incident["recording_id"]==self.key else None
            def open_player():
                player=self.service.get_panel().history.play_recording(self.key)
                player.seek_event(item or dict(session_id=row["session_id"],t_ms=self.transport.position))
            guarded(self,open_player)

    def folder(self):
        def open_dir():
            self.library.root.mkdir(exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.library.root))):
                self.info(str(self.library.root))
        guarded(self,open_dir)

    def demonstrate(self):
        if self.key and self.demo.isEnabled():
            self.shell.open("demo",key=self.key,sid=self.current().get("session_id",""))

    def lock(self,value):
        if not self.key or self.busy:
            return
        try:
            self.library.change(self.key,protect=value)
        except Exception as exc:
            self.info(getattr(exc,"data",{}).get("message",str(exc)))
            with QSignalBlocker(self.protect):
                self.protect.setChecked(not value)
            return
        self.current()["protected"]=value
        self.trash.setEnabled(not value)
        self.list.viewport().update()

    def delete(self):
        key=self.key
        if not key or self.current().get("protected") or self.busy:
            return
        if QMessageBox.question(self,"删除本地录制","永久删除所选的录制和字幕？",QMessageBox.Yes|QMessageBox.No,
                                QMessageBox.No)!=QMessageBox.Yes or key!=self.key:
            return
        self.transport.reset()
        try:
            self.library.change(key,remove=True)
            self.service.replay.revoke(key)
            self.target=""
            self.incident=None
            if len(self.rows)==1:
                self.index=max(0,self.index-50)
        except Exception as exc:
            self.info(getattr(exc,"data",{}).get("message",str(exc)))
        self.reload()

    def row_menu(self,pos):
        row=self.list.indexAt(pos).row()
        if row>=0:
            self.list.setCurrentRow(row)
            self.menu()

    def menu(self):
        m=QMenu(self)
        m.addAction("录制与目录设置",self.shell.center.settings)
        m.addAction("历史筛选与高级选项",lambda:self.service.show_history(self.sid))
        if self.key and self.review.isEnabled():
            m.addSeparator()
            retain=m.addAction("导出时保留无损识别证据")
            retain.setCheckable(True)
            retain.setChecked(self.evidence)
            retain.toggled.connect(lambda on:setattr(self,"evidence",on))
            key=self.key
            for scope,title in (("image","允许 MCP 读取本条画面"),("export","允许 MCP 导出本条录制")):
                act=m.addAction(title)
                act.setCheckable(True)
                act.setChecked(key in self.service.replay.permissions[scope])
                act.setEnabled(self.controls.enabled.isChecked())
                act.toggled.connect(lambda on,k=scope:guarded(self,lambda:self.service.replay.grant(key,k,on)))
        m.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        m.deleteLater()

    def export_clip(self):
        if self.busy:
            self.cancel.set()
            return
        if not self.key or not self.strip.selection:
            return
        a,b=self.strip.selection
        self.delay.stop()
        self.cancel=Event()
        self.busy=True
        self.export.setText(" 取消导出")
        self.list.setEnabled(False)
        for w in (self.query,self.kind,self.protect,self.trash,self.strip,self.start,self.end,self.audio,
                  self.filter_session,self.more,self.prev,self.next,self.demo,self.refresh_button):
            w.setEnabled(False)
        self.notice.setText("正在导出到本地历史…")
        def done(result,error):
            self.busy=False
            self.list.setEnabled(True)
            for w in (self.query,self.kind,self.filter_session,self.more,self.prev,self.next,self.refresh_button):
                w.setEnabled(True)
            self.export.setText(" 导出片段")
            if error:
                self.info("已取消导出" if self.cancel.is_set() else error)
            else:
                self.info("片段已保存到本地历史，已开启保护")
                self.incident=None
                self.target=result["export_id"]
                self.index=0
                with QSignalBlocker(self.kind):
                    self.kind.setCurrentIndex(0)
            self.reload()
        def work(library,key,narration,evidence,cancel):
            return export_clip(library,key,a,b,cancel=cancel,narration=narration,include_evidence=evidence)
        self.export_job.submit(work,done,self.library,self.key,self.audio.isChecked(),self.evidence,self.cancel)
