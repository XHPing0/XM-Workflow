"""Scene candidates, local and shared definitions, and a read-only single frame preview."""
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4
from PySide6.QtCore import Qt, QSignalBlocker, QTimer
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QMenu,
                               QMessageBox, QWidget)
from mainapp.script_engine import project, scenes
from mainapp.zujian.scene_editor import LibraryDialog, from_node
from .fusion_kit import (Table, Switch, ImageView, Segments, ACCENT, MUTED, INK, GREEN, TINT, font,
                         label_icon, line_edit, integer, select, row_layout, guarded, ellipsis)
from .fusion_node import Draft, outgoing
from .fusion_style import mcp_text, binding
from .fusion_diagram import picture,show_template
from .fusion_capture import Job, local_source
from .scene_probe import evaluate


class Candidates(Table):
    def __init__(self,parent,page):
        super().__init__(parent,["","候选场景","","优先级 ↓","确认帧","分支","启用"],
                         [6,25,17,14,12,18,8],line=127,px=20)
        self.page=page
        self.drag_row=-1

    def mousePressEvent(self,e):
        a=self.indexAt(e.position().toPoint())
        self.drag_row=a.row() if a.column()==0 and e.button()==Qt.LeftButton else -1
        super().mousePressEvent(e)

    def mouseReleaseEvent(self,e):
        old=self.drag_row
        self.drag_row=-1
        new=self.indexAt(e.position().toPoint()).row()
        super().mouseReleaseEvent(e)
        if old>=0 and new>=0 and new!=old:
            self.page.move(old,new)


class ScenesPage(Draft):
    def __init__(self,shell,node):
        super().__init__(shell,node)
        self._node_item=node
        self.settings=deepcopy(self.host.scene.workflow_settings)
        self.local=scenes.definitions(self.settings)
        self.external={}
        self.params=deepcopy(self.original)
        self.candidates=deepcopy(self.original.get("candidates",[]))
        self.frame=None
        self.results={}
        self.work=Job(self)
        self.version=0
        self.selected_index=-1
        self.loading=False
        self.action(self," 返回画布",shell.back,16,18,157,53,"left","plain",21)
        self.divider(self,191,29,1,30)
        self.area(label_icon(self,"layers",INK,30),228,25,35,39)
        self.title(self,"多场景识别",279,15,448,57,27)
        self.preview_button=self.action(self," 测试一次",lambda:guarded(self,self.preview),
                                        1287,20,181,49,"camera","outline",21)
        self.action(self,"应用到画布",lambda:guarded(self,self.apply),1486,20,164,49,"","primary",20)
        left=self.surface(11,94,1106,767,True)
        self.tabs=self.area(Segments(left,["本图场景库","公共场景"],tabs=True),28,7,298,59)
        self.tabs.changed.connect(self.tab)
        self.search=self.area(line_edit(left,"搜索场景",search=True),601,16,231,44,17)
        self.search.textChanged.connect(self.filter)
        self.action(left,"",self.options,838,16,51,44,"more","outline",tip="场景库与候选操作")
        self.add_button=self.action(left," 新建场景",self.add_menu,930,16,151,44,"plus")
        self.table=self.area(Candidates(left,self),22,85,1060,557)
        self.table.itemSelectionChanged.connect(self.show_selected)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.row_menu)
        self.empty=self.title(left,"从识别卡提取场景，或从场景库添加候选",103,279,916,73,20,False,MUTED)
        self.empty.setAlignment(Qt.AlignCenter)
        self.area(label_icon(left,"info",MUTED,21),30,650,26,34)
        self.tip=self.title(left,"优先级越高越先匹配，同级按列表顺序。",68,647,977,41,18,False,MUTED)
        self.divider(left,30,697,1049)
        self.title(left,"其他分支",30,704,156,45,21)
        for i,k in enumerate(scenes.PORTS):
            self.action(left," "+k,lambda key=k:self.branch(key),196+i*258,703,208,48,"workflow","plain",20)
        right=self.surface(1136,94,528,767,True)
        self.title(right,"场景设置",30,9,300,44,23)
        self.action(right,"",self.cancel,462,9,44,43,"close","plain",tip="取消编辑")
        self.divider(right,28,60,469)
        self.name=self.title(right,"选择场景",32,70,347,44,23)
        self.rename=self.action(right,"",self.rename_scene,374,70,48,44,"edit","plain",tip="重命名场景")
        self.remove_button=self.action(right,"",self.remove,444,70,48,44,"trash","plain",tip="移除当前候选")
        self.image=self.area(ImageView(right,"选择一个场景查看条件"),32,125,466,202)
        self.image.expandable(lambda:guarded(self,self.enlarge),"查看场景原图")
        self.condition=self.action(right,"",self.library,25,333,473,43,"image","nav",18,tip="查看场景定义")
        self.fields={}
        for i,(k,label) in enumerate((("priority","优先级"),("confirm_frames","确认帧数"),
                                       ("hold_ms","保持时间"),("branch_id","分支编号"))):
            self.title(right,label,32,388+i*50,246,40,19,False)
            self.divider(right,32,431+i*50,466)
            if k=="branch_id":
                obj=line_edit(right,"唯一编号")
                obj.textEdited.connect(self.update_row)
            else:
                lo,hi,val=scenes.BRANCH[k]
                obj=integer(right,val,lo,hi," ms" if k=="hold_ms" else "")
                obj.valueChanged.connect(self.update_row)
            self.fields[k]=self.area(obj,308,389+i*50,190,38,18)
        self.action(right," 卡片属性",self.advanced,24,598,193,52,"chevron-down","plain")
        self.action(right,"管理场景库",self.library,313,598,182,52,"layers","plain",17)
        self.divider(right,30,682,470)
        self.bound=self.action(right,"",lambda:shell.open("window"),18,689,255,47,"monitor","plain",17)
        self.mcp=self.action(right,"",lambda:shell.navigate("mcp"),306,689,204,47,"circle-check","plain",17,tint=GREEN)
        if any(r.get("source_id") for r in self.candidates):
            self.load_public()
        self.populate()

    def activate(self,visible):
        if visible:
            self.bound.setText("  "+(binding(self.host) or "绑定窗口"))
            self.mcp.setText("  "+mcp_text(self.controls))

    def shutdown(self):
        super().shutdown()
        self.work.close()

    def load_public(self):
        self.external.clear()
        catalog=project.Project(self.controls.root).scan()
        for entry in catalog.entries:
            if entry.name==self.workflow or len(catalog.by_id[entry.id])!=1:
                continue
            try:
                for key,item in scenes.definitions(entry.settings).items():
                    self.external[(entry.id,key)]=(entry.name,item)
            except ValueError:
                continue

    def definition(self,row):
        src=row.get("source_id")
        key=row.get("scene_id")
        if not src or src==self.settings.get("workflow_id"):
            return self.local.get(key,{})
        return self.external.get((src,key),("",{}))[1]

    def tab(self,i):
        if i:
            self.load_public()
        self.add_button.setText(" 加入候选" if i else " 新建场景")
        self.search.clear()
        self.populate()

    def changes(self):
        self.dirty=True
        self.version+=1
        self.results={}

    def rows(self):
        return deepcopy(self.candidates)

    def populate(self,selected=0):
        public=self.tabs.index()==1
        self.listed=([dict(scene_id=k,source_id=src,label=d["name"]) for (src,k),(_,d) in self.external.items()]
                     if public else self.candidates)
        self.selected_index=-1
        with QSignalBlocker(self.table):
            self.table.setRowCount(0)
            self.thumbs=[]
            self.toggles=[]
            for i,row in enumerate(self.listed):
                d=self.definition(row)
                name=d.get("name",row.get("label") or row.get("scene_id",""))
                self.table.add(["","",name,row.get("priority",0) if not public else "—",
                                row.get("confirm_frames",1) if not public else "—",
                                row.get("branch_id","共享"),""],i,glyph="list",tint=MUTED)
                self.table.item(i,0).setToolTip("拖动改变同级候选的匹配顺序")
                for col in (3,4):
                    self.table.item(i,col).setTextAlignment(Qt.AlignCenter)
                self.table.item(i,2).setFont(font(max(13,20*self.scale),True))
                if public:
                    self.table.item(i,5).setText(self.external[(row["source_id"],row["scene_id"])][0])
                content=QWidget()
                content.setStyleSheet("background:transparent;")
                lay=row_layout(content,0,9)
                shot=ImageView(content,"暂无素材")
                shot.setAttribute(Qt.WA_TransparentForMouseEvents)
                content.setAttribute(Qt.WA_TransparentForMouseEvents)
                lay.addWidget(shot)
                self.table.setCellWidget(i,1,content)
                self.thumbs.append(shot)
                if not public:
                    holder=QWidget()
                    holder.setStyleSheet("background:transparent;")
                    layout=row_layout(holder,0,0)
                    toggle=Switch(holder,"启用 "+name,row.get("enabled",True))
                    layout.addWidget(toggle,0,Qt.AlignCenter)
                    toggle.toggled.connect(lambda on,index=i:self.toggle(index,on))
                    self.table.setCellWidget(i,6,holder)
                    self.toggles.append(toggle)
                else:
                    self.table.item(i,6).setIcon(icon("plus",ACCENT))
                self.set_thumb(shot,row)
            if self.listed:
                self.table.setCurrentCell(min(max(selected,0),len(self.listed)-1),0)
        self.empty.setText("其它已保存的工作流中没有公共场景" if public else "从识别卡提取场景，或从场景库添加候选")
        self.filter(self.search.text())
        self.resized()
        self.show_selected()

    def resized(self):
        if hasattr(self,"table"):
            for i in range(self.table.rowCount()):
                self.table.item(i,2).setFont(font(max(12,20*self.scale),True))
        for toggle in getattr(self,"toggles",[]):
            toggle.setFixedSize(round(55*self.scale),round(29*self.scale))

    def enlarge(self):
        if not 0<=self.selected_index<len(self.listed):
            return
        row=self.listed[self.selected_index]
        result=self.results.get(row.get("branch_id"))
        if result and self.frame:
            page=self.shell.open("pixels",frame=self.frame,title="场景测试",mode="view")
            if result.get("matched") and result.get("box"):
                page.image.boxes=[(result["box"],"命中","#60f8a7")]
            return page
        for item in self.definition(row).get("recognizers",[]):
            if item.get("type")=="图片" and item["params"].get("图片列表"):
                return show_template(self.shell,self.controls.root,item["params"]["图片列表"][0])

    def set_thumb(self,view,row):
        d=self.definition(row)
        recognizers=d.get("recognizers",[])
        view.empty=" / ".join(r["type"] for r in recognizers) or "场景已失效"
        result=self.results.get(row.get("branch_id"))
        view.boxes=[]
        if result and self.frame and (view is self.image or not any(r["type"]=="图片" for r in recognizers)):
            view.set_image(self.frame.image)
            if result.get("matched") and result.get("box"):
                x,y,w,h=result["box"]
                view.boxes=[((x-self.frame.rect[0],y-self.frame.rect[1],w,h),"","#60f8a7")]
        else:
            p=next((picture(self.controls.root,r) for r in recognizers if r["type"]=="图片"),None)
            view.set_image(p)

    def filter(self,query):
        first=None
        for i in range(self.table.rowCount()):
            found=query.casefold() in (self.table.item(i,2).text()+" "+self.table.item(i,5).text()).casefold()
            self.table.setRowHidden(i,not found)
            if found and first is None:
                first=i
        if first is not None and self.table.isRowHidden(self.table.currentRow()):
            self.table.setCurrentCell(first,0)
        self.empty.setVisible(first is None)

    def toggle(self,i,on):
        self.candidates[i]["enabled"]=on
        self.changes()
        self.table.setCurrentCell(i,0)
        self.show_selected()

    def show_selected(self):
        i=self.table.currentRow()
        self.selected_index=i
        valid=0<=i<len(self.listed)
        public=bool(self.tabs.index())
        for obj in (*self.fields.values(),self.remove_button):
            obj.setEnabled(valid and not public)
        self.rename.setEnabled(valid and not public and not self.listed[i].get("source_id") if valid else False)
        if not valid:
            self.name.setText("选择场景")
            self.image.set_image(None)
            self.condition.setText(" 从识别卡提取场景")
            return
        row=self.listed[i]
        d=self.definition(row)
        self.loading=True
        for k,field in self.fields.items():
            with QSignalBlocker(field):
                if k=="branch_id":
                    field.setText(row.get(k,""))
                else:
                    field.setValue(row.get(k,scenes.BRANCH[k][2]))
        self.loading=False
        ellipsis(self.name,d.get("name",row.get("label","未找到场景")))
        self.set_thumb(self.image,row)
        self.condition.setText("  "+" + ".join(r["type"]+"识别" for r in d.get("recognizers",[])))
        self.condition.setToolTip(str(d.get("scene_id",""))+"　版本 "+str(d.get("revision","—")))

    def update_row(self,*_):
        i=self.selected_index
        if self.loading or self.tabs.index() or i<0:
            return
        row=self.candidates[i]
        for k,field in self.fields.items():
            row[k]=field.text().strip() if k=="branch_id" else field.value()
        for col,k in ((3,"priority"),(4,"confirm_frames"),(5,"branch_id")):
            self.table.item(i,col).setText(str(row[k]))
        self.changes()

    def move(self,i,j):
        if self.tabs.index() or not (0<=i<len(self.candidates) and 0<=j<len(self.candidates)):
            return
        self.candidates.insert(j,self.candidates.pop(i))
        self.changes()
        self.populate(j)

    def insert(self, row):
        if len(self.candidates)>=32:
            return self.info("一张卡最多添加 32 个候选")
        self.candidates.append(dict(row,branch_id="b_"+uuid4().hex[:10]))
        self.changes()
        self.tabs.setIndex(0)
        self.add_button.setText(" 新建场景")
        self.search.clear()
        self.populate(len(self.candidates)-1)

    def from_card(self):
        item=from_node(self,self.node)
        if item:
            self.local[item["scene_id"]]=item
            self.insert({"scene_id":item["scene_id"]})

    def add_menu(self):
        if self.tabs.index():
            if self.selected_index>=0:
                self.insert(self.listed[self.selected_index])
            return
        menu=QMenu(self)
        menu.addAction("从识别卡提取",lambda:guarded(self,self.from_card))
        for key,d in self.local.items():
            menu.addAction(d["name"],lambda checked=False,k=key:self.insert(dict(scene_id=k)))
        menu.exec(self.add_button.mapToGlobal(self.add_button.rect().bottomLeft()))

    def remove(self):
        i=self.selected_index
        if self.tabs.index() or i<0:
            return
        if scenes.port(self.candidates[i]["branch_id"]) in outgoing(self.node):
            return self.info("此分支仍有连线，请先在画布断开")
        self.candidates.pop(i)
        self.changes()
        self.populate(i)

    def rename_scene(self):
        row=self.candidates[self.selected_index]
        current=self.definition(row)
        if not current or row.get("source_id"):
            return
        value,ok=QInputDialog.getText(self,"重命名场景","显示名称",text=current["name"])
        if ok and value.strip() and value.strip()!=current["name"]:
            current["name"]=value.strip()
            current["revision"]+=1
            self.changes()
            self.populate(self.selected_index)

    def library(self):
        # The native manager works on the same draft, with no implicit commit.
        dialog=LibraryDialog(self)
        dialog.owner=SimpleNamespace(original=scenes.definitions(self.settings),rows=self.rows)
        if dialog.exec():
            self.local=dialog.items
            self.changes()
            self.populate(self.selected_index)

    def options(self):
        menu=QMenu(self)
        menu.addAction("管理本图场景库",self.library)
        if self.selected_index>=0 and not self.tabs.index():
            i=self.selected_index
            menu.addAction("上移",lambda:self.move(i,i-1))
            menu.addAction("下移",lambda:self.move(i,i+1))
            menu.addAction("移除候选",self.remove)
        menu.exec(self.add_button.mapToGlobal(self.add_button.rect().bottomLeft()))

    def row_menu(self,pos):
        idx=self.table.indexAt(pos)
        if idx.isValid():
            self.table.setCurrentCell(idx.row(),0)
        self.options()

    def branch(self,k):
        self.info(f"{k}　"+("已连接" if k in outgoing(self.node) else "可在画布连接此分支"))

    def draft(self):
        if self.settings!=self.host.scene.workflow_settings:
            raise ValueError("工作流设置已更改，请重新打开场景编辑")
        settings=deepcopy(self.settings)
        params=dict(self.params,candidates=self.rows(),tie_breaker="list_order")
        scenes.validate(params)
        if outgoing(self.node)-set(scenes.ports(params)):
            raise ValueError("分支仍有连线，请先断开再改编号或移除")
        settings["scenes"]=list(self.local.values())
        if self.local and "workflow_id" not in settings:
            settings["workflow_id"]=project.workflow_id(self.workflow,self.host.scene.serialize())
        nodes={str(n.node_id):SimpleNamespace(node_type="场景",params=params if n is self.node else n.params)
               for n in self.host.scene.nodes.values() if n.spec.name=="场景"}
        resolved=project.resolve_scenes(settings,nodes,self.controls.root/self.workflow)
        return params,settings,resolved[str(self.node.node_id)]

    def preview(self,frame=None,source=None):
        params,_,defs=self.draft()
        source=source or local_source(self.shell)
        if not frame and not source:
            self.shell.open("window",receiver=lambda f,s:guarded(self,lambda:self.preview(f,s)))
            return
        marker=self.version
        def calc():
            from .fusion_recognition import limited
            sample=frame or source.grab()
            if source and source.region:
                sample=limited(sample,source.region)
            found=evaluate(sample,defs,lambda:None)
            status=scenes.Selector(params).tick(1,0,found)
            return sample,found,status
        def done(result,error):
            self.preview_button.setEnabled(True)
            if self.disposed or marker!=self.version:
                return
            if error:
                return self.info(error)
            self.frame,self.results,report=result
            reason=next((d["error"] for d in self.results.values() if d.get("error")),None)
            msg="本帧命中　"+report["branch_id"] if report.get("matched") else "本帧未选出分支，可能需要继续确认"
            ellipsis(self.tip,reason or msg)
            self.populate(self.selected_index)
        if self.work.submit(calc,done):
            self.preview_button.setEnabled(False)

    def apply(self):
        params,settings,_=self.draft()
        self.commit(params,settings)
        self.shell.back()
