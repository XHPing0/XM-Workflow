"""Trigger rules, still validated by the engine and compiled with the entire root workflow."""
from copy import deepcopy
from uuid import uuid4
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QInputDialog,QMenu
from mainapp.script_engine import trigger_rules
from .fusion_policy import PolicyPage, Rules, choice, set_option
from .fusion_kit import ACCENT, INK, MUTED, ImageView, integer, guarded, recolor, ellipsis
from .fusion_diagram import picture,show_template
from .trigger_panel import MODES, REPEAT, RuleEditor


class TriggerPage(PolicyPage):
    def __init__(self,shell):
        super().__init__(shell,"全局触发器","layers")
        self.rows=deepcopy(self.settings.get("triggers",[]))
        left=self.surface(12,94,471,766)
        self.title(left,"触发规则",28,11,280,48,26)
        self.action(left,"",self.add,399,16,45,43,"plus",tip="新建规则")
        self.divider(left,22,73,426)
        self.table=self.area(Rules(left,self,["","名称","优先级","启用"],[13,45,22,20],drag=True),14,88,443,575)
        self.table.horizontalHeader().hide()
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.context)
        self.action(left,"新建规则",self.add,24,686,424,56,"plus",px=21)
        self.panel=panel=self.surface(499,94,1164,766)
        self.blank=self.title(self,"",543,262,1070,250,23,False,MUTED)
        self.blank.setAlignment(Qt.AlignCenter)
        self.blank.setWordWrap(True)
        self.blank.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.caption_label=self.title(panel,"",27,14,364,50,27)
        self.rename_button=self.action(panel,"",self.rename,386,17,48,43,"edit","plain",tip="重命名规则")
        self.extra=self.action(panel,"",self.menu,446,17,48,43,"more","plain",tip="高级设置、监视窗口与删除规则")
        self.title(panel,"优先级",888,16,88,43,21,False)
        self.limits={}
        def limit(key,x,y,w,suffix=""):
            lo,hi,val=trigger_rules.LIMITS[key]
            field=self.area(integer(panel,val,lo,hi,suffix),x,y,w,44,20)
            field.valueChanged.connect(lambda v:self.update_value(key,v))
            self.limits[key]=field
        limit("priority",976,17,162)
        self.divider(panel,25,81,1113)
        for i,(title,y) in enumerate((("触发条件",133),("处理方式",346),("恢复条件",476))):
            marker=self.title(panel,str(i+1),43,y,38,38,21,True)
            marker.setAlignment(Qt.AlignCenter)
            recolor(marker,"white",ACCENT,18)
            if i<2:
                self.divider(panel,61,y+48,2,158 if not i else 78)
            self.title(panel,title,105,y-4,148,45,25)
        self.before=self.area(ImageView(panel),257,110,343,166)
        self.after=self.area(ImageView(panel),257,455,343,156)
        for view in (self.before,self.after):
            view.expandable(lambda v=view:guarded(self,lambda:show_template(self.shell,self.controls.root,v.template)),
                            "查看场景模板原图")
        for label,y in (("场景",134),("连续确认",203),("成功场景",478),("继续位置",547)):
            self.title(panel,label,653,y,126,45,21,False)
        self.divider(panel,88,307,1050)
        self.divider(panel,88,425,1050)
        self.divider(panel,25,640,1113)
        self.fields={}
        def combo(key,options,x,y,w=330):
            c=self.area(choice(panel,options),x,y,w,44,20)
            c.currentIndexChanged.connect(lambda:self.update_value(key,c.currentData()))
            self.fields[key]=c
            return c
        combo("scene_id",self.scene_options,787,133)
        limit("confirm_frames",787,203,330," 帧")
        combo("mode",MODES,258,345,337)
        self.handler=combo("handler",self.handlers,634,345,335)
        self.arguments=self.action(panel,"",lambda:guarded(self,self.inputs),983,345,49,44,"braces","plain",tip="处理流程的输入、结果与版本")
        combo("resume_scene_id",self.scene_options,787,477)
        resumes={"manual":"等待人工确认","same_scene":"确认回到原场景"}
        resumes.update({"checkpoint/"+key:"检查点 · "+key for key in self.checkpoints})
        combo("resume",resumes,787,547)
        self.title(panel,"冷却时间",40,676,112,45,21,False)
        limit("cooldown_ms",157,676,255," ms")
        self.divider(panel,457,682,1,31)
        self.title(panel,"触发上限",501,676,112,45,21,False)
        limit("max_runs",624,676,204," 次")
        combo("repeat",REPEAT,848,676,289)
        self.fill()

    def resized(self):
        super().resized()
        if hasattr(self,"caption_label"):
            self.arrange()

    def arrange(self):
        name=(self.current() or {}).get("name","")
        ellipsis(self.caption_label,name)
        x=min(392,38+self.caption_label.fontMetrics().horizontalAdvance(name)/max(.1,self.sx))
        self.rename_button.move(round(x*self.sx),self.rename_button.y())
        self.extra.move(round((x+49)*self.sx),self.extra.y())

    def entry(self,i,row):
        title=row.get("name","")
        self.table.add(("",title,row.get("priority",0),""),row.get("trigger_id"),glyph="grip",tint=INK)
        self.table.item(i,0).setToolTip("拖动修改同级规则的处理顺序")
        self.table.item(i,2).setTextAlignment(Qt.AlignCenter)
        self.add_toggle(i,row.get("enabled",False),title)

    def show_row(self):
        row=self.current()
        self.loading=True
        self.panel.setVisible(bool(row))
        self.blank.setVisible(not row)
        self.blank.setText("选择「新建规则」配置触发条件" if self.scene_names else
                           "请先在画布的场景卡里创建本图场景，再来添加触发规则。")
        if row:
            for key,box in self.fields.items():
                value=row.get(key,{"mode":"observe","repeat":"once","resume":"manual"}.get(key,""))
                if key=="handler":
                    value=(value or {}).get("workflow_id","")
                if key=="resume" and value=="checkpoint":
                    value+="/"+row.get("checkpoint_id","")
                set_option(box,value)
            for key,box in self.limits.items():
                box.setValue(row.get(key,trigger_rules.LIMITS[key][2]))
            self.arrange()
            self.sync()
        self.loading=False

    def sync(self):
        row=self.current() or {}
        handle=row.get("mode")=="handle"
        automatic=handle and row.get("resume","manual")!="manual"
        self.handler.setEnabled(handle)
        self.arguments.setEnabled(handle)
        self.fields["resume"].setEnabled(handle)
        self.fields["resume_scene_id"].setEnabled(automatic)
        repeat=row.get("repeat","once")!="once"
        for key in ("cooldown_ms","max_runs"):
            self.limits[key].setEnabled(repeat)
        for view,field in ((self.before,"scene_id"),(self.after,"resume_scene_id")):
            d=self.defs.get(row.get(field),{}) if view is self.before or automatic else {}
            recognizers=d.get("recognizers",[])
            item=next((r for r in recognizers if r.get("type")=="图片"),None)
            view.empty=(d.get("name") or ("选择成功场景" if automatic else "无需自动恢复")
                        if view is self.after else d.get("name") or "选择触发场景")
            view.template=(item["params"].get("图片列表") or [None])[0] if item else None
            view.set_image(picture(self.controls.root,item) if item else None)

    def update_value(self,key,value):
        row=self.current()
        if self.loading or not row:
            return
        self.dirty=True
        if key=="handler":
            row["handler"]={"workflow_id":value,"inputs":{}}
        elif key=="resume":
            mode,_,cp=value.partition("/")
            row["resume"]=mode
            if cp:
                row["checkpoint_id"]=cp
            else:
                row.pop("checkpoint_id",None)
        else:
            row[key]=value
        if key=="priority":
            self.table.item(self.table.currentRow(),2).setText(str(value))
        if key=="repeat" and value=="once":
            self.limits["max_runs"].setValue(1)
        if key in ("scene_id","mode","resume","resume_scene_id","repeat"):
            self.sync()

    def inputs(self):
        row=self.current()
        args=self.edit_handler(row.get("handler"))
        if args:
            row["handler"]=args
            self.dirty=True
            self.show_row()

    def add(self):
        if not self.scene_names:
            self.info("还没有可用场景，请在场景卡里添加本图场景。")
            return
        if len(self.rows)>=32:
            self.info("本图最多可以添加 32 条触发规则。")
            return
        scene_id=next(iter(self.scene_names))
        self.rows.append(dict(trigger_id="t_"+uuid4().hex,name="新规则 "+str(len(self.rows)+1),
                              scene_id=scene_id,enabled=False,mode="observe",repeat="once"))
        self.dirty=True
        self.fill(len(self.rows)-1)

    def rename(self):
        row=self.current()
        if not row:
            return
        name,ok=QInputDialog.getText(self,"重命名规则","规则名称",text=row["name"])
        if ok and 1<=len(name.strip())<=80:
            row["name"]=name.strip()
            self.dirty=True
            self.fill(self.table.currentRow())
        elif ok:
            self.info("名称需要 1 到 80 个字符")

    def advanced(self):
        if self.current():
            i=self.table.currentRow()
            editor=RuleEditor(self,deepcopy(self.current()))
            if editor.exec():
                self.rows[i]=editor.value
                self.dirty=True
                self.fill(i)

    def context(self,pos):
        cell=self.table.indexAt(pos)
        if cell.isValid():
            self.table.setCurrentCell(cell.row(),1)
            self.menu()

    def menu(self):
        m=QMenu(self)
        i=self.table.currentRow()
        for label,fn in (("高级设置",self.advanced),("监视窗口",self.monitor),
                         ("上移",lambda:self.move(i,i-1)),("下移",lambda:self.move(i,i+1)),("删除规则",self.remove)):
            m.addAction(label,fn)
        m.exec(self.extra.mapToGlobal(self.extra.rect().bottomLeft()))
        m.deleteLater()

    def read(self):
        rows=deepcopy(self.rows)
        for row in rows:
            if row.get("mode")!="handle":
                for k in ("handler","resume","resume_scene_id","checkpoint_id"):
                    row.pop(k,None)
            if row.get("resume","manual")=="manual":
                row.pop("resume_scene_id",None)
            if row.get("resume")!="checkpoint":
                row.pop("checkpoint_id",None)
        settings=dict(self.settings,triggers=rows)
        trigger_rules.validate(settings,self.checkpoints)
        return settings
