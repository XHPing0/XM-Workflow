"""Table editing of native .jslz sequences. Only the original recorder can capture or play."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from hashlib import sha256
from PySide6.QtCore import Qt,QSignalBlocker,QTimer,QSaveFile,QIODevice
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QInputDialog,QMessageBox,QMenu,QFileDialog
from mainapp.zujian import draft_jslz
from .fusion_kit import (MUTED,INK,ACCENT,Table,select,integer,guarded,label_icon,icon,ellipsis)
from .fusion_node import Draft
from .player import clock

BUTTONS={"left":"左键","right":"右键","middle":"中键","x1":"X1","x2":"X2"}
NAMES={"mouse_move":"移动","mouse_down":"按下","mouse_up":"松开","mouse_wheel":"滚轮",
       "mouse_move_rel":"相对移动","key_down":"按下","key_up":"松开"}
KEYS={8:"Backspace",9:"Tab",13:"Enter",16:"Shift",17:"Ctrl",18:"Alt",27:"Esc",32:"Space",
      37:"←",38:"↑",39:"→",40:"↓",46:"Delete",**{k:f"F{k-111}" for k in range(112,136)}}


def event_rows(events,offset,waits=()):
    """Coalesce only adjacent matching down/up pairs. No timing or event is lost."""
    i=0
    while i<len(events):
        e=events[i]
        t=e["time_ms"]
        if i and (t-events[i-1]["time_ms"]>=400 or i in waits and t>events[i-1]["time_ms"]):
            prev=events[i-1]["time_ms"]
            yield (i,i,"wait",(clock(prev),"等待","延迟",str(t-prev)+" ms"))
        kind=e["type"]
        j=i+1
        mouse=kind.startswith("mouse")
        detail=e.get("text") or ""
        title=NAMES.get(kind,kind)
        if mouse:
            x,y=e.get("x",0)-offset[0],e.get("y",0)-offset[1]
            detail=f"{x}, {y}"
            if kind=="mouse_down" and j<len(events):
                end=events[j]
                if (end.get("type")=="mouse_up" and end.get("button")==e.get("button")
                        and (end.get("x"),end.get("y"))==(e.get("x"),e.get("y"))):
                    j+=1
                    title="单击" if end["time_ms"]-t<500 else "长按"
            if kind=="mouse_wheel":
                detail+="   "+str(e.get("delta",0))
            if kind=="mouse_move_rel":
                detail=f'{e.get("dx",0)}, {e.get("dy",0)}'
            if e.get("button"):
                title=BUTTONS.get(e["button"],e["button"])+title
        else:
            code=e.get("vk",0)
            detail=KEYS.get(code) or detail or (chr(code) if 48<=code<=90 else f"VK {code}")
        yield (i,j,kind,(clock(t),"鼠标" if mouse else "键盘",title,detail))
        i=j


def related(events,i):
    """Find the other half even across a drag or key chord. Do not alter intervening events."""
    item=events[i]
    kind=item["type"]
    if kind not in ("key_down","key_up","mouse_down","mouse_up"):
        return (i,)
    key="vk" if kind.startswith("key_") else "button"
    prefix=kind.split("_")[0]+"_"
    direction=1 if kind.endswith("_down") else -1
    for j in range(i+direction,len(events) if direction>0 else -1,direction):
        e=events[j]
        if e.get(key)==item.get(key) and e["type"] in (prefix+"up",prefix+"down"):
            if e["type"]!=kind:
                return tuple(sorted((i,j)))
            break
    return (i,)


def signature(path):
    if path and path.is_file():
        return sha256(path.read_bytes()).digest()
    return None


def write_file(path,data):
    out=QSaveFile(str(path))
    if not out.open(QIODevice.WriteOnly):
        raise OSError(out.errorString())
    if out.write(data)!=len(data):
        out.cancelWriting()
        raise OSError("动作文件未完整写入")
    if not out.commit():
        raise OSError(out.errorString())


class ActionsPage(Draft):
    def __init__(self,shell,node):
        super().__init__(shell,node)
        self.mounted=False
        self.library=shell.editor.library
        self.params=deepcopy(self.original)
        self.draft=self.original.get("录制数据名","")
        self.source=None
        self.fingerprint=None
        self.events=[]
        self.meta={}
        self.config={}
        self.rows=[]
        self.edits=[]
        self.loading=True
        self.offset=0
        bar=self.surface(325,19,1337,80,True)
        self.action(bar,"返回画布",shell.back,14,14,163,49,"back","plain",21)
        self.divider(bar,185,22,1,32)
        self.title(bar,"键鼠录制",211,12,356,51,25)
        self.action(bar,"开始录制",lambda:guarded(self,lambda:self.native("record")),969,14,172,50,"circle",px=21,
                    tint="#ef5361",tip="打开录制面板，检查目标后开始采集")
        self.action(bar,"保存动作",lambda:guarded(self,self.save),1162,14,160,50,kind="primary",px=21)
        mid=self.surface(325,117,896,735)
        self.title(mid,"动作列表",28,12,127,48,24)
        self.count=self.title(mid,"",151,16,420,42,19,False,MUTED)
        self.extra=self.action(mid,"",self.menu,700,13,50,47,"more","plain",tip="打开、另存和录制选项")
        self.undo=self.action(mid,"",self.revert,761,13,51,47,"undo","plain",tip="撤销动作修改")
        self.erase=self.action(mid,"",self.remove,823,13,51,47,"trash","plain",tip="删除选中动作，包含配对的按下与松开")
        self.table=self.area(Table(mid,["时间","类型","动作","详情"],[22,22,22,34],line=62,px=20),21,82,855,551)
        self.table.currentCellChanged.connect(self.select_row)
        self.table.cellDoubleClicked.connect(self.jump)
        self.empty=self.title(mid,"点击上方开始录制，或从更多菜单打开动作文件",45,288,802,88,20,False,MUTED)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.divider(mid,25,650,850)
        self.play=self.action(mid,"回放动作",lambda:guarded(self,lambda:self.native("play")),25,666,185,50,
                              "play","tint",20,tip="核对目标和参数后在录制面板回放")
        self.note=self.title(mid,"",257,667,461,47,18,False,MUTED)
        self.prev=self.action(mid,"",lambda:self.fill(self.offset-1),747,666,54,47,"left","plain",tip="上一页")
        self.next=self.action(mid,"",lambda:self.fill(self.offset+500),815,666,54,47,"chevron-right","plain",tip="下一页")
        side=self.surface(1233,117,430,735)
        self.title(side,"录制设置",24,12,273,49,24)
        self.action(side,"",lambda:guarded(self,lambda:self.native("settings")),364,12,48,47,
                    "settings","plain",tip="选择绑定窗口和高级录制设置")
        self.options={}
        for i,(key,label,items) in enumerate((("mode","录制模式",["键盘 + 鼠标","仅键盘","仅鼠标"]),
                                              ("scope","录制范围",["绑定窗口","屏幕全局"]),
                                              ("coord","坐标模式",["相对窗口","相对屏幕"]))):
            y=81+i*68
            self.title(side,label,25,y,123,44,20,False)
            item=self.area(select(side,items),151,y,257,44,20)
            self.options[key]=item
            item.currentIndexChanged.connect(lambda _,k=key:self.configure(k))
        self.options["coord"].setToolTip("坐标模式随录制范围切换")
        self.options["coord"].setEnabled(False)
        self.divider(side,24,297,384)
        self.details_icon=self.area(label_icon(side,"mouse",INK,26),27,317,34,48)
        self.title(side,"动作详情",72,317,236,49,23)
        self.x_label=self.title(side,"X",26,387,37,45,20,False)
        self.y_label=self.title(side,"Y",236,387,36,45,20,False)
        self.x_value=self.area(integer(side,0,-1000000,1000000),62,386,151,46,19)
        self.y_value=self.area(integer(side,0,-1000000,1000000),258,386,151,46,19)
        self.key_label=self.title(side,"按键",26,462,101,46,20,False)
        self.key=self.area(select(side,[(title,k) for k,title in BUTTONS.items()]),140,462,269,46,20)
        self.vk=self.area(integer(side,27,1,255),140,462,269,46,20)
        self.key.setToolTip("同时修改按下与松开的鼠标键")
        self.vk.setToolTip("同时修改按下与松开的键码")
        self.hold_label=self.title(side,"按下时长",26,528,114,46,20,False)
        self.hold=self.area(integer(side,0,0,86400000," ms"),140,528,269,46,20)
        self.action(side,"添加等待",self.add_wait,25,657,184,48,"clock","plain",19)
        self.action(side,"打开动作",self.open_file,228,657,180,48,"folder","plain",19)
        for field in (self.x_value,self.y_value,self.hold,self.vk):
            field.valueChanged.connect(self.modify)
        self.key.currentIndexChanged.connect(self.modify)
        self.load([],self.params.get("录制配置",{}),{})
        if self.draft:
            path=draft_jslz.card_draft_path_for(node,self.draft)
            if path:
                try:
                    self.load_file(Path(path),original=True)
                except (ValueError,OSError,KeyError,TypeError) as exc:
                    self.empty.setText("动作文件无法读取，可重新打开或重新录制")
                    self.empty.setToolTip(str(exc))

    def activate(self,visible):
        if visible and not self.mounted:
            self.mounted=True
            self.library.setParent(self)
            self.library.show()
            self.resized()
        elif not visible and self.mounted:
            self.mounted=False
            self.library.setParent(self.shell.editor)
            self.library.show()
            self.shell.editor.arrange()
            self.shell.editor.refresh()

    def resized(self):
        if self.mounted:
            self.library.setGeometry(12,12,round(52+(min(240,298*self.sx)-52)*self.library.width_tween.value),self.height()-24)

    def load(self,events,cfg,meta):
        if not isinstance(cfg,dict) or not isinstance(meta,dict):
            raise ValueError("录制配置格式无效")
        if not isinstance(events,list):
            raise ValueError("动作列表格式无效")
        for key in ("window_rect","target_rect"):
            box=meta.get(key)
            if box and (not isinstance(box,(list,tuple)) or len(box)!=4 or any(type(n) is not int for n in box)):
                raise ValueError("窗口范围无效")
        prev=0
        for e in events:
            if not isinstance(e,dict) or not isinstance(e.get("type"),str) or type(e.get("time_ms")) is not int or e["time_ms"]<prev:
                raise ValueError("动作时间或格式无效")
            for k in ("x","y","vk","dx","dy","delta"):
                if type(e.get(k,0)) is not int:
                    raise ValueError("无效的动作坐标或按键")
            if not isinstance(e.get("button",""),str):
                raise ValueError("无效的鼠标按键")
            prev=e["time_ms"]
        self.loading=True
        self.config,self.meta,self.events=deepcopy(cfg),deepcopy(meta),deepcopy(events)
        for key,box in self.options.items():
            box.setCurrentIndex(max(0,box.findData(cfg.get(key))))
        self.configure("scope",loading=True)
        self.edits=[]
        self.waits=set()
        self.fill(0)
        self.loading=False

    def load_file(self,path,original=False):
        if path.stat().st_size>128*1024**2:
            raise ValueError("录制文件过大")
        raw=path.read_bytes()
        result=draft_jslz.decode_jslz(raw)
        self.load(result["events"],result["config"],result["meta"])
        if original:
            self.source=path
            self.fingerprint=sha256(raw).digest()
        else:
            self.draft=""
            self.dirty=True

    def open_file(self):
        if self.dirty and not self.leave():
            return
        path,_=QFileDialog.getOpenFileName(self,"打开动作",str(self.controls.root/self.workflow),"键鼠动作 (*.jslz)")
        if path:
            guarded(self,lambda:self.load_file(Path(path)))

    def configure(self,key,loading=False):
        if self.loading and not loading:
            return
        if key=="scope":
            bound=self.options["scope"].currentData()=="绑定窗口"
            with QSignalBlocker(self.options["coord"]):
                self.options["coord"].setCurrentIndex(0 if bound else 1)
            self.note.setText("回放前请核对绑定窗口" if bound else "回放将使用屏幕坐标，请确认操作范围")
        self.config.update({k:v.currentData() for k,v in self.options.items()})
        if not loading:
            self.dirty=True
            self.fill(max(0,self.offset+self.table.currentRow()))

    def origin(self):
        rect=self.meta.get("window_rect") or self.meta.get("target_rect") or []
        if self.config.get("coord")=="相对窗口" and len(rect)==4:
            return int(rect[0]),int(rect[1])
        return 0,0

    def fill(self,selected):
        self.rows=list(event_rows(self.events,self.origin(),self.waits))
        selected=max(0,min(selected,len(self.rows)-1))
        self.offset=(selected//500)*500
        self.count.setText(f"{len(self.rows)} 个动作"+(f"　·　第 {self.offset//500+1} 页" if len(self.rows)>500 else ""))
        with QSignalBlocker(self.table):
            self.table.setRowCount(0)
            for idx,(i,j,kind,values) in enumerate(self.rows[self.offset:self.offset+500]):
                r=self.table.add(values,i)
                glyph="clock" if kind=="wait" else "mouse" if kind.startswith("mouse") else "keyboard"
                self.table.item(r,1).setIcon(icon(glyph))
            if self.rows:
                self.table.setCurrentCell(selected-self.offset,0)
        self.empty.setVisible(not self.rows)
        self.erase.setEnabled(bool(self.rows))
        self.play.setEnabled(bool(self.events))
        self.undo.setEnabled(bool(self.edits))
        self.prev.setVisible(self.offset>0)
        self.next.setVisible(len(self.rows)>self.offset+500)
        self.select_row()

    def selected(self):
        i=self.table.currentRow()
        return self.rows[self.offset+i] if i>=0 and self.offset+i<len(self.rows) else None

    def select_row(self,*_):
        row=self.selected()
        i,j,kind,_=row or (0,0,"",())
        keyboard=kind.startswith("key_")
        mouse=kind.startswith("mouse")
        for field in (self.x_value,self.y_value,self.x_label,self.y_label):
            field.setVisible(mouse)
        self.key.setVisible(mouse)
        self.vk.setVisible(keyboard)
        self.key_label.setVisible(mouse or keyboard)
        self.key_label.setText("虚拟键码" if keyboard else "按键")
        self.hold_label.setText("等待时间" if kind=="wait" else "按下时长")
        self.hold.setEnabled(kind=="wait" or j==i+2)
        self.key.setEnabled(kind in ("mouse_down","mouse_up"))
        self.details_icon._glyph=("mouse" if mouse else "keyboard" if keyboard else "clock",INK,26)
        self.position(self.details_icon,(27,317,34,48),None,False)
        if not row:
            return
        old,self.loading=self.loading,True
        e=self.events[i]
        relative=kind=="mouse_move_rel"
        x,y=self.origin()
        self.x_value.setValue(e.get("dx",0) if relative else e.get("x",0)-x)
        self.y_value.setValue(e.get("dy",0) if relative else e.get("y",0)-y)
        self.key.setCurrentIndex(self.key.findData(e.get("button","left")))
        self.vk.setValue(e.get("vk",27))
        self.hold.setValue(e["time_ms"]-self.events[i-1]["time_ms"] if kind=="wait" else
                           self.events[j-1]["time_ms"]-e["time_ms"])
        self.loading=old
        if self.mounted:
            self.library.highlight("键盘" if keyboard else "鼠标" if mouse else "延迟")

    def remember(self,i,j,delta=0,removed=False,indices=None):
        changes=range(i,j) if indices is None else indices
        old=[(k,dict(self.events[k])) for k in changes]
        self.edits.append((i,old,delta,removed,self.offset+self.table.currentRow(),set(self.waits)))
        self.edits=self.edits[-100:]
        self.dirty=True

    def shift(self,i,delta):
        for e in self.events[i:]:
            e["time_ms"]+=delta

    def modify(self,*_):
        row=self.selected()
        if self.loading or not row:
            return
        i,j,kind,_=row
        sender=self.sender()
        if sender is self.hold:
            idx=i if kind=="wait" else j-1
            if idx<=0:
                return
            delta=self.hold.value()-(self.events[idx]["time_ms"]-self.events[idx-1]["time_ms"])
            self.remember(idx,idx,delta)
            self.shift(idx,delta)
            if kind=="wait":
                self.waits.add(idx)
        else:
            indices=related(self.events,i) if sender in (self.key,self.vk) else range(i,j)
            self.remember(i,j,indices=indices)
            x,y=self.origin()
            for k in indices:
                e=self.events[k]
                if sender is self.key:
                    e["button"]=self.key.currentData()
                elif sender is self.vk:
                    e.update(vk=self.vk.value(),text="")
                elif kind=="mouse_move_rel":
                    e.update(dx=self.x_value.value(),dy=self.y_value.value())
                else:
                    e.update(x=x+self.x_value.value(),y=y+self.y_value.value())
        self.fill(self.offset+self.table.currentRow())

    def remove(self):
        row=self.selected()
        if not row:
            return
        i,j,kind,_=row
        if kind=="wait":
            delta=self.events[i-1]["time_ms"]-self.events[i]["time_ms"]
            self.remember(i,i,delta)
            self.shift(i,delta)
        else:
            indices=related(self.events,i)
            self.remember(i,j,removed=True,indices=indices)
            for k in reversed(indices):
                del self.events[k]
                self.waits={index-(index>k) for index in self.waits if index!=k}
        self.fill(self.offset+self.table.currentRow())

    def revert(self):
        if self.edits:
            i,old,dt,removed,idx,self.waits=self.edits.pop()
            if dt:
                self.shift(i,-dt)
            for k,entry in old:
                if removed:
                    self.events.insert(k,entry)
                else:
                    self.events[k]=entry
            self.fill(idx)

    def add_wait(self):
        row=self.selected()
        if not row or row[1]>=len(self.events):
            self.info("请先选择后面还有动作的行")
            return
        amount,ok=QInputDialog.getInt(self,"添加等待","在下一个动作前增加的毫秒数",500,1,86400000)
        if ok:
            i=row[1]
            self.remember(i,i,amount)
            self.shift(i,amount)
            self.waits.add(i)
            self.fill(self.offset+self.table.currentRow()+1)

    def jump(self,i,j):
        if j in (0,2) and self.hold.isEnabled():
            self.hold.setFocus()
            self.hold.selectAll()
        elif self.vk.isVisible():
            self.vk.setFocus()
            self.vk.selectAll()
        elif self.x_value.isVisible():
            self.x_value.setFocus()
            self.x_value.selectAll()

    def menu(self):
        menu=QMenu(self)
        menu.addAction("打开动作文件",self.open_file)
        menu.addAction("另存为",lambda:guarded(self,lambda:self.save(True)))
        menu.addAction("录制与回放设置",lambda:guarded(self,lambda:self.native("settings")))
        menu.exec(self.extra.mapToGlobal(self.extra.rect().bottomLeft()))
        menu.deleteLater()

    def validate(self):
        self.controls.canvas.require_idle()
        if (self.workflow!=self.host.active_script or self.host.scene.nodes.get(self.node.node_id) is not self.node
                or self.node.params!=self.original):
            raise ValueError("原卡片或工作流已经更改，请重新打开录制卡")

    def native(self,mode):
        self.validate()
        from mainapp.zujian.script_recording import ScriptRecordingDialog
        from mainapp.zujian.dialog_behavior import mark_clean
        page=self
        class Session(ScriptRecordingDialog):
            result_data=None

            def _apply_changes_to_draft(self):
                if self._state in ("recording","paused","counting") or self._playback and self._playback.is_running():
                    return False
                params=deepcopy(page.params)
                self.target_selector.save_to_params(params)
                config=self._collect_config()
                events=deepcopy(self._recorder.get_event_dicts())
                meta=deepcopy(page.meta)
                for name,value in (("window_rect",self._window_rect),("target_rect",self._target_rect)):
                    if value:
                        meta[name]=list(value)
                self.result_data=(events,config,meta,params)
                return True

            def _on_save_draft_clicked(self):
                if self._apply_changes_to_draft():
                    mark_clean(self)
                    self.close()

            def _on_play_clicked(self):
                if self._collect_config().get("scope")=="绑定窗口" and self._get_bound_hwnd()<=0:
                    QMessageBox.information(self,"回放动作","请先选择有效的绑定窗口")
                    return
                super()._on_play_clicked()

        dlg=Session(parent=self.host,main_window=self.host)
        dlg._behavior_global_save=False
        dlg.combo_rec_type.setEnabled(False)
        dlg.btn_open_draft.hide()
        dlg.btn_save_draft.setText("应用到动作列表")
        dlg.set_node_item(self.node)
        if not dlg._recorder:
            dlg.deleteLater()
            raise ValueError("录制引擎不可用")
        dlg._recorder.load_events(self.events)
        dlg._apply_config_to_ui(self.config)
        dlg._on_scope_changed()
        dlg.target_selector.load_from_params(self.params)
        dlg._window_rect=self.meta.get("window_rect")
        dlg._target_rect=self.meta.get("target_rect")
        dlg._fill_table_from_engine()
        dlg._refresh_button_states()
        dlg.setWindowTitle({"record":"开始录制","play":"回放动作","settings":"录制选项"}[mode]+" · 请核对目标窗口")
        mark_clean(dlg)
        try:
            dlg.exec()
            if dlg.result_data:
                events,cfg,meta,params=dlg.result_data
                self.load(events,cfg,meta)
                self.params=params
                self.dirty=True
        finally:
            mark_clean(dlg)
            dlg.close()
            dlg.deleteLater()

    def save(self,save_as=False):
        self.validate()
        if not self.events:
            raise ValueError("暂无动作，请先录制或打开动作文件。")
        name=self.draft
        if not name or save_as:
            name,ok=QInputDialog.getText(self,"保存动作","动作名称",text=name or draft_jslz.default_draft_name())
            if not ok:
                return
        name=draft_jslz.sanitize_draft_name(name,fallback="").rstrip(" .")
        if not name:
            raise ValueError("请输入有效的动作名称。")
        path=draft_jslz.card_draft_path_for(self.node,name)
        if not path:
            raise ValueError("没有可用的录制目录")
        path=Path(path)
        if path==self.source and signature(path)!=self.fingerprint:
            raise ValueError("动作文件已经更改，请重新打开或另存为。")
        if path.exists() and path!=self.source and QMessageBox.question(
              self,"覆盖动作",f"覆盖已有的动作文件 {path.name}？",QMessageBox.Yes|QMessageBox.No,
              QMessageBox.No)!=QMessageBox.Yes:
            return
        self.validate()
        meta=dict(self.meta,name=name,source_script=self.workflow,event_count=len(self.events),
                  created_at=datetime.now().isoformat(timespec="seconds"),format="jslz",format_version=1)
        raw=draft_jslz.encode_jslz(meta,self.config,self.events)
        write_file(path,raw)
        params=dict(self.params,录制数据名=name,录制配置=deepcopy(self.config))
        if self.config.get("inject_mode"):
            params["注入模型"]=self.config["inject_mode"]
        self.commit(params)
        self.shell.back()
        self.info(f"已保存 {name}，共 {len(self.events)} 条原始事件")
