"""Root watchdog policy. The engine shares one recovery contract across recoverable rules."""
from copy import deepcopy
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox,QMenu,QMessageBox
from mainapp.script_engine import watchdog_rules as cfg
from .fusion_kit import (Switch, Segments, ACCENT, INK, MUTED, integer, guarded,
                         label_icon, recolor)
from .fusion_policy import PolicyPage, Rules, choice, set_option
from .watchdog_panel import PolicyRule


GLYPHS={"window_invalid":"app-window", "capture_unavailable":"camera", "repeated_action":"crosshair",
        "repeated_node":"workflow", "scene_cycle":"refresh","scene_stay":"pause", "no_progress":"clock",
        "recognition_failed":"scan","performance":"activity","call_timeout":"layers"}


class WatchPage(PolicyPage):
    def __init__(self,shell):
        super().__init__(shell,"运行监护器","shield-check")
        data=deepcopy(self.settings.get("watchdog",{}))
        self.rows=cfg.rules(data)
        self.recovery=data.get("recovery",{})
        left=self.surface(11,94,954,758)
        self.title(left,"启用运行监护",32,29,179,50,26)
        self.enabled=self.area(Switch(left,"启用运行监护",data.get("enabled",False)),214,38,60,31)
        self.enabled.toggled.connect(self.change)
        self.more=self.action(left,"",self.menu,710,30,47,46,"more","plain",tip="规则选项与监视窗口")
        self.action(left,"新增规则",lambda:self.advanced(True),772,31,158,45,"plus",px=20)
        self.tabs=self.area(Segments(left,["规则与范围","恢复限制"],tabs=True),28,105,302,62)
        self.tabs.changed.connect(self.swap)
        self.divider(left,29,166,900)
        self.table=self.area(Rules(left,self,["监护内容","阈值","响应","启用"],[38,21,28,13],line=96),
                             27,195,902,464)
        self.table.setToolTip("双击规则可编辑阈值、响应和作用范围")
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.context)
        self.divider(left,29,680,902)
        self.area(label_icon(left,"info",MUTED,23),34,692,28,44)
        self.title(left,"统计仅包含有效运行时间",77,691,536,45,19,False,MUTED)
        self.advanced_widgets=[]
        def option(obj):
            self.advanced_widgets.append(obj)
            return obj
        self.watch=option(self.area(QCheckBox("检查绑定窗口与画面",left),42,196,376,48,20))
        self.watch.setChecked(data.get("watch_window",False))
        self.watch.toggled.connect(self.change)
        option(self.title(left,"默认响应",438,196,116,48,20,False))
        self.default=option(self.area(choice(left,{"":"按规则推荐值",**cfg.RESPONSES}),565,196,341,46,20))
        set_option(self.default,data.get("response",""))
        self.default.currentIndexChanged.connect(self.update_default)
        self.limits={}
        for idx,(key,label) in enumerate((("timeout_ms","处理总时限"),("attempts","恢复尝试"),
                 ("cooldown_ms","冷却时间"),("max_runs","本次运行上限"),("max_age_ms","最大帧龄"))):
            y=267+idx*69
            option(self.title(left,label,46,y,330,46,20,False))
            lo,hi,value=cfg.RECOVERY_LIMITS[key]
            control=option(self.area(integer(left,self.recovery.get(key,value),lo,hi,
                           " ms" if key.endswith("_ms") else " 次"),380,y,526,46,19))
            control.valueChanged.connect(self.change)
            self.limits[key]=control
        option(self.title(left,"所有“调用恢复流程”规则共用这组限制和同一个处理流程。",44,609,864,45,18,False,MUTED))
        right=self.surface(985,94,677,758)
        self.title(right,"恢复流程",32,13,237,54,27)
        self.use=self.area(Switch(right,"启用工作流共用的恢复流程",bool(self.recovery)),577,24,59,31)
        self.use.toggled.connect(self.switch)
        self.selected=self.title(right,"",32,58,592,41,20,False,MUTED)
        self.divider(right,31,109,617)
        self.scope=self.action(right,"全部",self.advanced,196,143,453,48,"chevron-down",px=20,
                               tip="配置当前规则的作用范围")
        self.scope.setStyleSheet("QPushButton{text-align:left;padding-left:16px;}")
        for i,label in enumerate(("适用范围","前置场景","处理流程","成功场景","继续位置")):
            self.title(right,label,31,143+83*i,145,49,21,False)
        self.fields={}
        def combo(key,options,y,initial="",width=453):
            box=self.area(choice(right,options),196,y,width,49,20)
            set_option(box,initial)
            self.fields[key]=box
            box.currentIndexChanged.connect(self.change)
        combo("scene_id",self.scene_options,225,self.recovery.get("scene_id",""))
        combo("handler",self.handlers,308,self.recovery.get("handler",{}).get("workflow_id",""),397)
        self.fields["handler"].currentIndexChanged.connect(self.select_handler)
        self.args=self.action(right,"",lambda:guarded(self,self.inputs),601,308,48,49,"braces","plain",
                              tip="处理流程的输入、结果与版本")
        combo("resume_scene_id",self.scene_options,391,self.recovery.get("resume_scene_id",""))
        where={"same_scene":"确认回到原场景",**{"checkpoint/"+k:"检查点 · "+k for k in self.checkpoints}}
        initial="checkpoint/"+self.recovery.get("checkpoint_id","") if self.recovery.get("resume")=="checkpoint" else "same_scene"
        combo("resume",where,474,initial)
        self.tip=self.title(right,"",31,569,618,78,19,False)
        self.tip.setAlignment(Qt.AlignCenter)
        self.tip.setWordWrap(True)
        recolor(self.tip,INK,"#edf1ff",10)
        self.area(label_icon(right,"shield-check",ACCENT,28),45,580,43,53)
        self.edit_rule=self.action(right,"编辑规则",self.advanced,31,670,173,47,"edit",kind="plain",px=19)
        self.action(right,"监视窗口",self.monitor,467,670,180,47,"monitor","plain")
        self.swap(0)
        self.fill()
        self.switch(self.use.isChecked())
        self.loading=False

    def change(self,*args):
        if not self.loading:
            self.dirty=True

    def swap(self,index):
        for widget in self.advanced_widgets:
            widget.setVisible(index==1)
        self.table.setVisible(not index)

    def update_default(self):
        self.change()
        self.fill(self.table.currentRow())

    def switch(self,on):
        self.change()
        for widget in [*self.fields.values(),*self.limits.values(),self.args]:
            widget.setEnabled(on)
        self.tip.setText("验证成功后继续，失败时等待人工接管。" if on else "开启后可配置共享的恢复流程。")
        self.tip.setToolTip("此流程供所有选择“调用恢复流程”的监护规则使用。")

    def select_handler(self):
        key=self.fields["handler"].currentData()
        self.recovery["handler"]=dict(workflow_id=key,inputs={})

    def inputs(self):
        args=self.edit_handler(self.recovery.get("handler"))
        if args:
            set_option(self.fields["handler"],args["workflow_id"])
            self.recovery["handler"]=args
            self.change()

    def entry(self,i,row):
        k=row["rule_id"]
        label,unit,_,_,value,policy=cfg.RULES[k]
        mode=row.get("response",policy if k=="performance" else self.default.currentData() or policy)
        v=row.get("threshold",value)
        display="—" if k=="window_invalid" else f"{v//1000} 秒" if unit=="毫秒" and not v%1000 else f"{v} {unit}"
        self.table.add(("   "+label,display,cfg.RESPONSES[mode],""),i,glyph=GLYPHS.get(k,"clock"),tint=INK)
        self.add_toggle(i,row.get("enabled",True),label)

    def show_row(self):
        row=self.current() or {}
        self.selected.setText(cfg.RULES[row["rule_id"]][0] if row else "尚无规则")
        self.scope.setEnabled(bool(row))
        self.edit_rule.setEnabled(bool(row))
        parts=[label+" "+", ".join(row[k]) for k,label in (("node_ids","节点"),("workflow_ids","工作流"),("scene_ids","场景")) if row.get(k)]
        desc="  ·  ".join(parts) or "全部"
        self.scope.setText("  "+self.scope.fontMetrics().elidedText(desc,Qt.ElideRight,max(20,self.scope.width()-72)))
        self.scope.setToolTip(desc+"，点击编辑规则")

    def resized(self):
        super().resized()
        if hasattr(self,"scope"):
            self.show_row()

    def advanced(self,add=False):
        index=self.table.currentRow()
        if add and len(self.rows)>=64:
            self.info("监护规则最多支持 64 条")
            return
        if not add and not self.current():
            return
        dialog=PolicyRule(self,{} if add else deepcopy(self.current()))
        if dialog.exec():
            if add:
                index=len(self.rows)
                self.rows.append(dialog.value)
            else:
                self.rows[index]=dialog.value
            self.change()
            self.fill(index)
            if dialog.value.get("response")=="recover":
                self.use.setChecked(True)
            self.tabs.setIndex(0)
            self.swap(0)

    def context(self,pos):
        row=self.table.indexAt(pos).row()
        if row>=0:
            self.table.setCurrentCell(row,0)
            self.menu()

    def menu(self):
        m=QMenu(self)
        for name,fn in (("编辑规则",self.advanced),("删除规则",self.remove),
                        ("恢复建议规则",self.defaults),("监视窗口",self.monitor)):
            m.addAction(name,fn)
        m.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        m.deleteLater()

    def defaults(self):
        if QMessageBox.question(self,"恢复建议规则","替换当前规则列表和默认响应？")==QMessageBox.Yes:
            self.rows=cfg.rules({})
            set_option(self.default,"")
            self.fill()
            self.change()

    def read(self):
        policy=dict(enabled=self.enabled.isChecked(),watch_window=self.watch.isChecked(),rules=deepcopy(self.rows))
        if self.default.currentData():
            policy["response"]=self.default.currentData()
        if self.use.isChecked():
            mode,_,target=self.fields["resume"].currentData().partition("/")
            rec=dict(handler=deepcopy(self.recovery.get("handler",{})),resume=mode,
                     scene_id=self.fields["scene_id"].currentData(),
                     resume_scene_id=self.fields["resume_scene_id"].currentData(),
                     **{k:f.value() for k,f in self.limits.items()})
            if mode=="checkpoint":
                rec["checkpoint_id"]=target
            policy["recovery"]=rec
        settings=dict(self.settings,watchdog=policy)
        cfg.validate(settings,self.checkpoints)
        return settings
