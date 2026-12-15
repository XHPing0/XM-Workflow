"""Local scene definition editing. Only an explicit acceptance changes the caller's draft."""
from copy import deepcopy
import json
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox,QDialog,QDialogButtonBox,QFormLayout,QHBoxLayout,
    QInputDialog,QLabel,QLineEdit,QListWidget,QListWidgetItem,QMessageBox,QPlainTextEdit,
    QPushButton,QVBoxLayout,QWidget)

from mainapp.script_engine import scenes, project


def buttons(layout, specs):
    row = QHBoxLayout()
    layout.addLayout(row)
    for text,action in specs:
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(lambda _,fn=action:fn())
        row.addWidget(button)
    return row


def library_folder(node):
    from mainapp.ui import MainWindow
    for view in node.scene().views() if node and node.scene() else ():
        win = view.window()
        if hasattr(win,"_script_dir") and node.workflow_name:
            return Path(win._script_dir(node.workflow_name)).parent
    return Path(MainWindow.default_workflow_dir(None))


def choices(node):
    return [n for n in getattr(node.scene(),"nodes",{}).values()
            if n.spec.name in ("图片","颜色","OCR","组合")]


def from_node(parent, node, key=None, title=""):
    available = choices(node)
    if not available:
        raise ValueError("请先在当前图配置一张图片、颜色、OCR 或组合卡，再从该卡提取场景。")
    labels = [f"{n.node_id}　{n.spec.name}　{getattr(n,'_display_name','')}　{getattr(n,'_annotation','')[:35]}"
              for n in available]
    source,ok = QInputDialog.getItem(parent,"从识别卡提取","保留识别条件，移除点击和窗口绑定",labels,0,False)
    if not ok:
        return
    item = available[labels.index(source)]
    if not title:
        title,ok = QInputDialog.getText(parent,"新场景","用于分支显示的名称",
                                      text=getattr(item,"_display_name","") or item.spec.name)
        if not ok:
            return
    return scenes.from_card(key or "s_"+uuid4().hex[:12],title.strip(),item.spec.name,item.params)


class LibraryDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.owner = parent
        self.node = parent._node_item
        self.items = deepcopy(parent.local)
        self.index = None
        self.resize(760,490)
        self.setWindowTitle("本图场景库")
        top = QVBoxLayout(self)
        top.addWidget(QLabel("识别条件独立保存。修改来源卡后可在此重新提取。场景名称可改，内部编号保持不变。"))
        box = QHBoxLayout()
        top.addLayout(box,1)
        self.list = QListWidget()
        self.list.setMinimumWidth(190)
        box.addWidget(self.list,1)
        view = QVBoxLayout()
        box.addLayout(view,2)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.PlainText)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        view.addWidget(self.summary)
        view.addWidget(self.detail)
        self.list.currentRowChanged.connect(self.render)
        buttons(top,[("从卡片新建",self.create),("重新提取",self.replace),
                     ("重命名",self.rename),("复制",self.duplicate),("查看引用",self.refs),("删除",self.remove)])
        ok = buttons(top,[("应用到草稿",self.accept),("取消",self.reject)])
        ok.insertStretch(0)
        self.refresh()

    def refresh(self,key=None):
        self.list.clear()
        for k,value in self.items.items():
            item = QListWidgetItem(f"{value['name']}　v{value['revision']}")
            item.setData(Qt.UserRole,k)
            self.list.addItem(item)
        if self.items:
            self.list.setCurrentRow(list(self.items).index(key) if key in self.items else 0)
        else:
            self.render()

    def render(self):
        item = self.list.currentItem()
        self.index = item.data(Qt.UserRole) if item else None
        selected = self.items.get(self.index)
        if not selected:
            self.summary.setText("还没有场景。请从已配置的识别卡新建。")
            self.detail.clear()
            return
        kinds = "、".join(r["type"] for r in selected["recognizers"])
        self.summary.setText(f"{selected['name']}　{self.index}　共 {len(selected['recognizers'])} 项条件　{kinds}")
        self.detail.setPlainText(json.dumps(selected,ensure_ascii=False,indent=2))

    def refs(self):
        if not self.index:
            return []
        root = library_folder(self.node)
        catalog = project.Project(root)
        graph = self.node.scene().serialize()
        wf = self.node.workflow_name
        key = project.workflow_id(wf or "",graph)
        refs = catalog.refs().get((key,self.index),[])
        locations = [f"{x['name']} · 节点 {x['node_id']} · {x['branch_id']}" for x in refs if x["name"]!=wf]
        for n in graph["nodes"]:
            rows = self.owner.rows() if n["id"]==self.node.node_id else n["params"].get("candidates",[])
            for r in rows:
                if r.get("scene_id")==self.index and not r.get("source_id"):
                    locations.append(f"本图 · 节点 {n['id']} · {r['branch_id']}")
        QMessageBox.information(self,"场景引用",("\n".join(locations[:50]) or "未找到引用。")+
                                (f"\n另有 {len(catalog.failed)} 份工作流无法读取。" if catalog.failed else ""))
        return locations

    def insert(self,value):
        if value:
            key = value["scene_id"]
            value["revision"] = self.owner.original.get(key,{}).get("revision",0)+1
            self.items[key] = value
            self.refresh(key)

    def create(self):
        try:
            self.insert(from_node(self,self.node))
        except ValueError as exc:
            QMessageBox.warning(self,"无法新建",str(exc))

    def replace(self):
        if self.index:
            try:
                self.refs()
                self.insert(from_node(self,self.node,self.index,self.items[self.index]["name"]))
            except (ValueError,OSError) as exc:
                QMessageBox.warning(self,"无法更新",str(exc))

    def rename(self):
        if self.index:
            name,ok = QInputDialog.getText(self,"重命名","名称",text=self.items[self.index]["name"])
            if ok and name.strip():
                self.insert(dict(self.items[self.index],name=name.strip()[:80]))

    def duplicate(self):
        if self.index:
            source = deepcopy(self.items[self.index])
            self.insert(dict(source,scene_id="s_"+uuid4().hex[:12],name=source["name"][:77]+" 副本"))

    def remove(self):
        if self.index:
            try:
                places = self.refs()
                if QMessageBox.question(self,"删除场景",
                        f"删除后 {len(places)} 处引用需重新指定，旧连线不会改接其他场景。确认删除？") == QMessageBox.Yes:
                    del self.items[self.index]
                    self.refresh()
            except (ValueError,OSError) as exc:
                QMessageBox.warning(self,"不能删除",str(exc))


def preview_once(sources,options,cancel):
    from mainapp.script_engine.framehub import FrameHub
    from mainapp.script_engine.services.capture import WindowCapture
    from mainapp.script_engine.services import shared
    from mainapp.script_engine.services.base import RuntimeEnvironment
    from mainapp.xm_control.scene_probe import evaluate,View
    env = RuntimeEnvironment("场景预览","").with_target_window(options)
    hwnd = env.bound_hwnd()
    if not hwnd:
        raise ValueError("请先绑定要预览的目标窗口。")
    source = shared.resolve(options["识别模式"],hwnd,WindowCapture())
    hub = FrameHub()
    try:
        frame,_ = hub.get(source,token=cancel)
        data = evaluate(View(frame),sources,cancel.throw_if_cancelled)
        source.check()
        return scenes.Selector(options).tick(frame.frame_id,0,data,frame.stream_id)
    finally:
        hub.close()
