"""Edit local, time-coded narration and inspect recorded actions without replaying inputs."""
from bisect import bisect_left
from threading import Event
from PySide6.QtCore import Qt,QSize,QTimer,QSignalBlocker,QRectF
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QListWidget,QListWidgetItem,QAbstractItemView,QMenu,QMessageBox,
                               QInputDialog,QSlider)
from . import narration
from .player import clock,NAMES
from .timeline import track_index
from .fusion_kit import (Board,Segments,ImageView,ACCENT,MUTED,INK,icon,label_icon,font,ellipsis,btn,guarded)
from .fusion_style import mcp_text
from .fusion_capture import Job
from .fusion_archive import ListCards
from .fusion_media import Timestamp,Scale,Transport,waveform


def read_demo(library,key,sid):
    if not key:
        docs=library.catalog(session_id=sid or None,limit=50)["recordings"]
        ready=[row for row in docs if row["status"] in ("ready","partial")]
        if not ready:
            return None
        key=next((row["recording_id"] for row in ready if row.get("audio") or row.get("has_transcript")
                  or row.get("mode")=="manual"),ready[0]["recording_id"])
    info,frames,events,_,truncated=track_index(library,key)
    if sid and info.get("session_id")!=sid:
        raise ValueError("示范录制的会话编号不一致。")
    actions=[r for r in events if r["track"] in ("mouse","keyboard","action","marker") or
             r["kind"] in ("manual","stability.end","stability.waiting_target")]
    cues=info.get("cues",[])
    wave=waveform(library,key,info["start_ms"],info["end_ms"],140) if info.get("audio") else []
    return info,[f[0] for f in frames],actions,cues,wave,truncated


def action_info(row):
    kind=row.get("kind")
    gesture=row.get("gesture") or {}
    d=row.get("details") or {}
    if kind in ("marker","manual"):
        return "flag","标记",row.get("label") or "手动标记"
    if kind in ("stability.end","stability.waiting_target"):
        return "clock","等待",NAMES.get(kind,"")
    if kind=="key":
        return "keyboard","按键",str(gesture.get("key") or "手动按键")
    title=NAMES.get(kind,kind or "—")
    xy=gesture.get("point") or d.get("click_point") or d.get("point")
    name=d.get("action_kind") or title
    if xy:
        name+=f"   ({', '.join(map(str,xy))})"
    return "mouse",title,name


class CueRows(ListCards):
    def __init__(self,view,page):
        super().__init__(view,779,82)
        self.page=page

    def sizeHint(self,option,index):
        size=super().sizeHint(option,index)
        if not self.page.tabs.index() and self.page.index==index.row():
            size.setHeight(round(size.height()*1.69))
        return size

    def content(self,p,i):
        page=self.page
        if not 0<=i<len(page.visible_rows):
            return
        row=page.visible_rows[i]
        cue=not page.tabs.index()
        selected=cue and i==page.index
        if selected:
            p.scale(1,1/1.69)
        if cue:
            stamp=row["start_ms"]
            label=row["text"]
            j=bisect_left(page.action_times,stamp)
            action=page.actions[j] if j<len(page.actions) and page.action_times[j]<row["end_ms"] else None
            glyph,title,_=action_info(action) if action else ("","—","")
        else:
            glyph,title,label=action_info(row)
            stamp=row["t_ms"]
        self.write(p,32,10,95,58,clock(stamp).split(".")[0],21,False,MUTED)
        p.setPen(QColor("#c8cee0"))
        p.drawLine(130,25,130,52)
        self.write(p,164,10,444 if not selected else 417,58,label,22,False,INK)

        if glyph:
            icon(glyph,INK,25).paint(p,QRectF(637,27,25,25).toRect())
        self.write(p,674,10,100,58,title,20,False,INK)


class DemoPage(Board):
    def __init__(self,shell,key="",sid=""):
        super().__init__(shell)
        self.service=self.controls.recordings
        self.library=self.service.library
        self.key,self.sid=key,sid
        self.data={}
        self.cues,self.actions,self.markers,self.action_times=[],[],[],[]
        self.visible_rows=[]
        self.index=-1
        self.dirty=False
        self.job=Job(self)
        self.cancellation=Event()
        self.recording=None
        self.generation=0
        self.active=False
        self.rerecord=False
        self.timer=QTimer(self,interval=450)
        self.timer.timeout.connect(self.poll)
        if key or shell.tab()!=1:
            self.back=self.action(self,"",shell.back,15,11,52,48,"left","plain",tip="返回",size=28)
            self.title(self,"操作示范",84,10,140,52,26)
        else:
            self.breadcrumb("操作示范","mic")
        self.divider(self,226,23,1,26)
        self.name_label=self.title(self,"",254,12,390,49,21,False,MUTED)
        self.local=self.action(self,"仅本地",self.history,659,13,155,45,"lock","plain",18,tint=MUTED,tip="查看本地历史")
        self.note=self.title(self,"",829,12,441,48,17,False,MUTED)
        self.record=self.action(self,"录制示范",self.record_new,1303,13,175,48,"mic",px=20)
        self.save=self.action(self,"保存字幕",lambda:guarded(self,self.commit),1500,13,151,48,kind="primary",px=21)
        left=self.surface(8,78,827,742)
        self.image=self.area(ImageView(left,"点击录制示范，或从本地历史中选择一条录制"),23,24,784,361)
        self.transport=Transport(self,self.image)
        self.image.clicked.connect(self.toggle)
        self.first=self.action(left,"",lambda:self.transport.seek(self.transport.first),53,402,57,46,
                               "undo","plain",tip="回到片头")
        for x in (130,388,676):
            self.divider(left,x,413,1,24)
        self.prev=self.action(left,"",lambda:self.transport.step(-1),154,402,56,46,"skip-back","plain",tip="上一帧")
        self.play=self.action(left,"",self.toggle,241,402,44,44,"play","primary",tip="播放或暂停")
        self.next=self.action(left,"",lambda:self.transport.step(1),314,402,56,46,"skip-forward","plain",tip="下一帧")
        self.time=self.title(left,"00:00.000 / 00:00.000",418,401,255,47,19,False)
        self.rate=self.action(left," 1×",self.rate_menu,704,402,95,46,"chevron-down","plain",19,tip="播放速度")
        self.divider(left,23,462,783)
        self.area(label_icon(left,"mic",INK,25),28,475,30,43)
        self.title(left,"语音讲解",69,474,180,45,21,False)
        self.volume=self.area(QSlider(Qt.Horizontal,left),675,476,132,39)
        self.volume.setRange(0,100)
        self.volume.setValue(75)
        self.volume.setAccessibleName("本段录音音量")
        self.volume.valueChanged.connect(self.volume_changed)
        self.volume.sliderReleased.connect(self.transport.listen)
        self.mute=self.action(left,"",self.toggle_mute,616,474,50,44,"volume","plain",tip="试听讲解")
        self.mute.setCheckable(True)
        self.wave=self.area(Scale(left,audio=True),30,523,774,158)
        self.wave.sought.connect(self.transport.seek)
        self.transport.positionChanged.connect(self.show_position)
        self.transport.playingChanged.connect(lambda on:self.play.setIcon(icon("pause" if on else "play","white")))
        self.mark=self.action(left,"添加标记",self.marker,19,685,147,47,"flag","plain",19)
        self.divider(left,170,697,1,24)
        self.listen=self.action(left,"试听选段",self.preview,181,685,166,47,"headphones","plain",19)
        self.history_button=self.action(left,"本地历史",self.history,638,685,167,47,"folder","plain",19)
        right=self.surface(842,78,822,742)
        self.tabs=self.area(Segments(right,[" 讲解字幕"," 操作记录"],tabs=True),21,9,383,65)
        self.tabs.controls[0].setIcon(icon("captions",ACCENT))
        self.tabs.controls[1].setIcon(icon("mouse"))
        self.tabs.changed.connect(self.switch)
        self.auto=self.action(right,"离线转写",self.transcribe,642,15,162,50,"activity","plain",20)
        self.divider(right,23,75,775)
        self.list=self.area(QListWidget(right),21,90,779,511)
        self.list.setMouseTracking(True)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setResizeMode(QListWidget.Adjust)
        self.list.setItemDelegate(CueRows(self.list,self))
        self.list.currentRowChanged.connect(self.choose)
        self.list.itemDoubleClicked.connect(self.edit)
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self.context)
        self.empty=self.title(right,"暂无字幕",43,243,735,91,20,False,MUTED)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setAttribute(Qt.WA_TransparentForMouseEvents)
        parent=self.list.viewport()
        self.begin=Timestamp(parent,"字幕开始")
        self.end=Timestamp(parent,"字幕结束")
        self.dash=label_icon(parent,"minus",MUTED,18)
        self.segment=btn(parent,"",self.preview,"play",tip="试听此字幕时段")
        self.erase=btn(parent,"",self.remove,"trash","plain",tip="删除此条字幕")
        self.pen=btn(parent,"",self.edit,"edit","plain",tip="编辑字幕")
        self.fields=[self.begin,self.dash,self.end,self.segment,self.erase,self.pen]
        self.begin.changed.connect(lambda v:self.retime(v,self.end.value))
        self.end.changed.connect(lambda v:self.retime(self.begin.value,v))
        self.list.verticalScrollBar().valueChanged.connect(self.layout_fields)
        self.add=self.action(right,"添加字幕",self.add_cue,22,626,780,55,"plus",px=21,tint=ACCENT)
        self.add.setStyleSheet("QPushButton{color:#4554ff;}")
        self.area(label_icon(self,"shield-check",MUTED,25),26,824,34,46)
        self.sharing=self.title(self,"未共享",68,824,670,46,18,False,MUTED)
        self.mcp=self.action(self,"",lambda:shell.navigate("mcp"),1443,823,210,46,"signal","plain",18,tip="MCP 权限")
        self.fill()
        self.update_controls()

    def resized(self):
        if not hasattr(self,"fields"):
            return
        self.list.doItemsLayout()
        self.layout_fields()
        self.play.setStyleSheet(f"QPushButton{{border-radius:{max(9,self.play.height()//2)}px;}}")
        ellipsis(self.name_label,self.data.get("name",""))
        width=self.name_label.fontMetrics().horizontalAdvance(self.name_label.text())
        self.local.move(self.name_label.x()+width+round(12*self.sx),self.local.y())

    def activate(self,visible):
        self.active=visible
        if visible:
            self.timer.start()
            if not self.data and not self.job.future:
                self.load()
            self.poll()
        else:
            self.transport.pause()
            self.timer.stop()

    def shutdown(self):
        super().shutdown()
        self.cancellation.set()
        self.job.close()
        self.transport.close()

    def leave(self):
        if self.dirty and QMessageBox.question(self,"未保存的示范","放弃本次字幕和标记修改？",
                        QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return False
        return True

    def load(self):
        self.note.setText("正在读取本地录制…")
        self.job.submit(read_demo,self.loaded,self.library,self.key,self.sid)
        self.update_controls()

    def loaded(self,result,error):
        self.note.clear()
        if result:
            self.data,times,self.actions,self.cues,peaks,trunc=result
            self.key=self.data["recording_id"]
            self.sid=self.data["session_id"]
            self.wave.span(self.data["start_ms"],self.data["end_ms"])
            self.wave.samples=peaks
            self.transport.bind(self.library,self.key,self.data,times)
            self.transport.sound=False
            self.volume_changed()
            self.volume.setEnabled(bool(self.data.get("audio")))
            self.mute.setChecked(False)
            self.record.setText(" 重新录制")
            self.dirty=False
            self.markers=[]
            self.tabs.setIndex(0)
            self.fill()
            if trunc:
                self.note.setText("展示前 5 万条事件及近期异常")
            self.resized()
        elif error:
            self.info(error)
            self.note.setText("录制不可用，请在本地历史中重新选择")
        self.update_controls()

    def poll(self):
        self.mcp.setText(" "+mcp_text(self.controls))
        shared=[name for key,name in (("image","读取画面与字幕"),("export","导出片段"))
                if self.key in self.service.replay.permissions[key]]
        self.sharing.setText("已允许 MCP "+"、".join(shared) if shared else "未共享")
        if self.rerecord:
            item=self.service.active
            if item and item is not self.recording and item.owner=="local" and not item.session.plan:
                if item.done.is_set() and not self.job.future:
                    self.rerecord=False
                    self.key=item.key
                    self.sid=item.session.session_id
                    self.data={}
                    self.transport.reset()
                    self.load()
                else:
                    self.note.setText("录制中，结束录制后可编辑字幕")
            elif self.service.panel and not self.service.panel.isVisible():
                self.rerecord=False
                self.note.clear()

    def record_new(self):
        if not self.leave():
            return
        self.transport.pause()
        self.recording=self.service.active
        self.rerecord=True
        self.shell.center.settings()
        panel=self.service.get_panel()
        panel.sessions.setCurrentIndex(0)
        panel.mode.setCurrentIndex(panel.mode.findData("manual"))
        panel.demo.setChecked(True)
        panel.microphone.setChecked(False)

    def history(self):
        self.transport.pause()
        if len(self.shell.stack)>1 and self.shell.stack[-2][0]=="history":
            self.shell.back()
        else:
            self.shell.open("history",key=self.key)

    def update_controls(self):
        ready=bool(self.data) and not self.job.future
        edit=ready and not self.data.get("protected")
        for obj in (self.prev,self.next,self.play,self.first,self.rate,self.wave,self.list):
            obj.setEnabled(ready)
        for obj in (self.save,self.mark,self.add,self.begin,self.end,self.erase,self.pen):
            obj.setEnabled(edit)
        for obj in (self.mute,self.volume):
            obj.setEnabled(bool(ready and self.data.get("audio")))
        self.auto.setEnabled(bool((edit and self.data.get("audio")) or self.auto.text().strip()=="取消转写"))
        self.record.setEnabled(not self.job.future)
        if self.data.get("protected"):
            self.note.setText("录制已保护，请先在本地历史中取消保护")
        self.listen.setEnabled(ready and bool(self.cues) and not self.tabs.index())

    def layout_fields(self,*_):
        if not hasattr(self,"fields"):
            return
        selected=self.list.item(self.index) if not self.tabs.index() and self.index>=0 else None
        for w in self.fields:
            w.setVisible(bool(selected))
        if not selected:
            return
        rect=self.list.visualItemRect(selected)
        scale=rect.width()/779
        for w,x,y,width,h in zip(self.fields,(151,293,333,492,588,574),(79,79,79,79,79,18),
                                 (137,32,137,59,46,45),(42,42,42,42,42,43)):
            w.setGeometry(round(x*scale),rect.y()+round(y*scale),round(width*scale),round(h*scale))
            w.setFont(font(max(11,18*scale)))
            if hasattr(w,"setIconSize"):
                w.setIconSize(QSize(round(22*scale),round(22*scale)))
            w.raise_()

    def fill(self,index=0):
        self.actions.sort(key=lambda r:r["t_ms"])
        self.action_times=[r["t_ms"] for r in self.actions]
        self.wave.markers=[r["t_ms"] for r in self.actions if r["kind"] in ("marker","manual")]
        self.visible_rows=self.actions if self.tabs.index() else self.cues
        with QSignalBlocker(self.list):
            self.list.clear()
            for row in self.visible_rows:
                label=row.get("text") or action_info(row)[2]
                item=QListWidgetItem()
                item.setToolTip(str(label))
                item.setData(Qt.AccessibleTextRole,str(label))
                self.list.addItem(item)
            i=min(max(index,0),len(self.visible_rows)-1)
            self.list.setCurrentRow(i)
        self.empty.setText("暂无操作记录" if self.tabs.index() else "暂无讲解字幕，可手动添加或离线转写")
        self.empty.setVisible(not self.visible_rows)
        self.choose(i,False)
        self.update_controls()

    def switch(self,i):
        self.add.setVisible(i==0)
        self.fill()

    def choose(self,index,seek=True):
        if not hasattr(self,"fields"):
            return
        self.index=index
        self.wave.selection=None
        if 0<=index<len(self.visible_rows):
            row=self.visible_rows[index]
            if self.tabs.index():
                t=row["t_ms"]
            else:
                t=row["start_ms"]
                self.begin.put(t)
                self.end.put(row["end_ms"])
                self.wave.selection=(t,row["end_ms"])
            if seek:
                self.transport.seek(t)
        self.list.doItemsLayout()
        if index>=0 and self.list.item(index):
            self.list.scrollToItem(self.list.item(index))
        self.layout_fields()
        self.list.viewport().update()
        self.wave.update()

    def show_position(self,t):
        self.time.setText(f"{clock(t)} / {clock(self.transport.last)}")
        self.wave.seek(t)

    def toggle(self,*_):
        self.transport.play()

    def preview(self):
        if not self.tabs.index() and self.wave.selection:
            if self.data.get("audio"):
                self.mute.setChecked(True)
                self.transport.sound=True
            self.transport.play(*self.wave.selection)

    def volume_changed(self,*_):
        self.transport.volume=self.volume.value()/100
        if not self.volume.isSliderDown():
            self.transport.listen()

    def toggle_mute(self):
        self.transport.sound=self.mute.isChecked()
        self.transport.listen()

    def rate_menu(self):
        m=QMenu(self)
        def change(rate):
            self.transport.pause()
            self.transport.rate=rate
            self.rate.setText(f" {rate:g}×")
        for rate in (.5,1,1.5,2,4):
            m.addAction(f"{rate:g}×",lambda checked=False,r=rate:change(r))
        m.exec(self.rate.mapToGlobal(self.rate.rect().bottomLeft()))
        m.deleteLater()

    def writable(self):
        return bool(self.data) and not self.job.future and not self.data.get("protected")

    def retime(self,a,b):
        if not self.writable() or self.tabs.index() or not 0<=self.index<len(self.cues):
            return
        if not self.transport.first<=a<b<=self.transport.last:
            self.info("字幕时间必须在录制范围内，结束时间应晚于开始时间")
            self.choose(self.index,False)
            return
        row=self.cues[self.index]
        row.update(start_ms=a,end_ms=b)
        self.reorder(row)

    def reorder(self,row):
        self.dirty=True
        self.cues.sort(key=lambda r:r["start_ms"])
        self.fill(next(i for i,value in enumerate(self.cues) if value is row))
        self.transport.seek(row["start_ms"])

    def edit(self,*_):
        if not self.writable() or self.tabs.index() or not 0<=self.index<len(self.cues):
            return
        cue=self.cues[self.index]
        label,ok=QInputDialog.getMultiLineText(self,"编辑字幕","讲解内容",cue["text"])
        if ok and 0<len(label.strip())<=2000:
            cue["text"]=label.strip()
            cue.pop("confidence",None)
            self.dirty=True
            self.fill(self.index)
        elif ok:
            self.info("字幕需要 1 到 2000 个字符")

    def add_cue(self):
        if not self.writable():
            return
        t=self.transport
        start=min(t.position,max(t.first,t.last-1000))
        end=min(t.last,start+3000,next((r["start_ms"] for r in self.cues if r["start_ms"]>start),t.last))
        if start>=end:
            self.info("当前录制没有可用时长")
            return
        label,ok=QInputDialog.getMultiLineText(self,"添加字幕","讲解内容")
        if ok and 0<len(label.strip())<=2000:
            row=dict(text=label.strip(),start_ms=start,end_ms=end)
            self.cues.append(row)
            self.reorder(row)
        elif ok:
            self.info("字幕需要 1 到 2000 个字符")

    def remove(self):
        if self.writable() and not self.tabs.index() and 0<=self.index<len(self.cues):
            self.cues.pop(self.index)
            self.dirty=True
            self.fill(self.index)

    def context(self,pos):
        if not self.writable() or self.tabs.index():
            return
        idx=self.list.indexAt(pos).row()
        if idx<0:
            return
        self.list.setCurrentRow(idx)
        menu=QMenu(self)
        menu.addAction("编辑字幕",self.edit)
        menu.addAction("删除字幕",self.remove)
        menu.exec(self.list.viewport().mapToGlobal(pos))
        menu.deleteLater()

    def marker(self):
        if not self.writable():
            return
        self.transport.pause()
        text,ok=QInputDialog.getText(self,"添加标记","标记说明",text="重点")
        if ok and 0<len(text.strip())<=120:
            mark=dict(t_ms=self.transport.position,label=text.strip(),kind="marker",track="marker")
            self.markers.append(mark)
            self.actions.append(mark)
            self.dirty=True
            self.fill(self.index)
            self.info("已添加标记，点击保存字幕后写入本地录制")
        elif ok:
            self.info("标记需要 1 到 120 个字符")

    def commit(self):
        if not self.writable():
            return
        revision=self.data.get("transcript_revision",0)
        if not self.cues and self.data.get("has_transcript") and QMessageBox.question(
               self,"清除字幕","确定清除这条录制中的全部字幕？")!=QMessageBox.Yes:
            return
        if self.library is not self.service.library:
            raise ValueError("历史目录已切换，请重新选择录制")
        self.data["transcript_revision"]=narration.save_captions(self.library,self.key,self.cues,revision,markers=self.markers)
        self.data["has_transcript"]=bool(self.cues)
        self.service.replay.revoke(self.key)
        self.markers=[]
        self.dirty=False
        self.poll()
        self.info("已保存字幕和标记，已撤销此录制的旧 MCP 授权")

    def transcribe(self):
        if self.job.future:
            self.cancellation.set()
            return
        if not self.writable():
            return
        if self.cues and QMessageBox.question(self,"转写讲解","以新的转写结果替换当前字幕草稿？")!=QMessageBox.Yes:
            return
        self.cancellation=Event()
        def complete(rows,error):
            self.auto.setText(" 离线转写")
            if rows and not self.cancellation.is_set():
                self.cues=rows
                self.tabs.setIndex(0)
                self.add.show()
                self.dirty=True
                self.fill()
                self.info("已生成字幕草稿，请核对时间和内容后保存")
            elif not self.cancellation.is_set():
                self.info(error or "没有识别出文字，可手动添加字幕")
            self.update_controls()
        self.auto.setText(" 取消转写")
        self.job.submit(narration.transcribe,complete,self.library,self.key,self.cancellation)
        self.update_controls()
