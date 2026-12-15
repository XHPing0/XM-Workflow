"""Virtual folders and previews for native .af files. Browsing never switches the editing document."""
import json
from datetime import datetime
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from uuid import uuid4

from PySide6.QtCore import Qt,QSignalBlocker,QTimer,QSize
from PySide6.QtWidgets import QInputDialog, QMenu, QMessageBox, QListWidget, QListWidgetItem
from . import documents
from .fusion_kit import (Board, Table, ACCENT, MUTED, icon, font, line_edit, guarded, ellipsis)
from .fusion_diagram import Diagram, visible_wires
from .fusion_motion import Tween,reveal


class Index:
    def __init__(self, controls):
        self.controls = controls
        self.path = controls.root / ".xm-library-ui.json"
        self.recent, self.stars, self.folders = [], [], {}
        self.readonly = False
        self.dots = True
        self.prefs = {}
        try:
            if documents._regular(self.path):
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                def strings(values):
                    if not isinstance(values, list) or not all(isinstance(x, str) for x in values):
                        raise ValueError("无效的工作流分组")
                    return list(dict.fromkeys(values))
                if isinstance(saved.get("prefs"), dict):
                    self.prefs = saved["prefs"]
                self.dots = saved.get("dots",True) is not False
                self.recent = strings(saved["recent"])[:80]
                self.stars = strings(saved["stars"])
                self.folders = {name: strings(values) for name,values in saved["folders"].items()}
        except (ValueError, OSError, KeyError, AttributeError, TypeError):
            self.readonly = True

    def save(self):
        if self.readonly:
            self.controls.window.status.showMessage("工作流分组文件无法读取，本次调整仅在内存中生效", 5000)
            return
        try:
            raw = json.dumps(dict(recent=self.recent, stars=self.stars, folders=self.folders, dots=self.dots, prefs=self.prefs),
                             ensure_ascii=False).encode()
            with documents.staged(self.path.parent, raw) as path:
                path.replace(self.path)
        except OSError as exc:
            self.controls.window.status.showMessage(f"无法保存工作流分组　{exc}", 5000)

    def remember(self, key, value):
        if self.prefs.get(key) != value:
            self.prefs[key] = value
            self.save()

    def touch(self, name):
        if self.recent[:1] != [name]:
            self.recent = [name] + [n for n in self.recent if n != name][:79]
            self.save()

    def assign(self, name, folder):
        if folder and folder not in self.folders:
            raise ValueError("找不到分组")
        for names in self.folders.values():
            if name in names:
                names.remove(name)
        if folder:
            self.folders[folder].insert(0, name)
        self.save()

    def rename(self, old, new=None):
        for names in [self.recent,self.stars,*self.folders.values()]:
            if old in names:
                i = names.index(old)
                names.remove(old)
                if new and new not in names:
                    names.insert(i, new)
        self.save()


def clone(root, source, name):
    """Publish the new folder once, only after copying resources and verifying the new graph."""
    documents.validate_name(name)
    old, new = root/source, root/name
    if new.exists() or new.is_symlink():
        raise ValueError("同名工作流或文件夹已存在")
    original = documents.read(root,source)
    graph = original.graph
    # Clones are independent modules even when their start-card IDs match.
    graph.setdefault("settings", {})["workflow_id"]="wf_"+uuid4().hex
    for obj in graph.get("nodes", []) + graph.get("groups", []):
        if "workflow" in obj:
            obj["workflow"] = name

    def relocate(entry):
        if isinstance(entry, dict):
            for k, v in entry.items():
                if k in ("saved_path","file_path","path","template_path") and isinstance(v,str):
                    path = Path(v)
                    if path.is_relative_to(old) and ".." not in path.parts:
                        entry[k] = str(new / path.relative_to(old))
                else:
                    relocate(v)
        elif isinstance(entry,list):
            for row in entry:
                relocate(row)
    relocate(graph)

    def skipped(directory, names):
        skip = set()
        for file in names:
            path = Path(directory)/file
            if (path == original.path or file == ".xm-history" or
                    path.parent == old and path.suffix.lower() == ".af"):
                skip.add(file)
                continue
            if not documents._regular(path, folder=path.is_dir()):
                raise ValueError("素材已被移除，请重新复制")
        return skip
    with TemporaryDirectory(dir=root,prefix=".xm-copy-") as temp:
        candidate = Path(temp)/name
        shutil.copytree(old,candidate,ignore=skipped)
        documents.save_new_canvas(Path(temp),name,graph)
        documents.read(root,source,original.revision)
        if new.exists():
            raise ValueError("复制期间出现了同名工作流")
        candidate.rename(new)


class LibraryPage(Board):
    def __init__(self,shell):
        super().__init__(shell)
        self.index = shell.index
        self.picked = self.host.active_script
        self.bucket = ""
        self.counts = {}
        self.timer = QTimer(self, interval=12)
        self.timer.timeout.connect(self.load_counts)
        left=self.side=self.surface(11,17,298,835,True)
        self.closed=self.index.prefs.get("folders_collapsed") is True
        self.slide=Tween(self,lambda _:self.resized(),float(not self.closed))
        self.fold=self.action(left,"",self.toggle,7,5,36,34,"chevrons-left","plain",tip="收起文件夹")
        self.fold.setShortcut("Ctrl+B")
        self.cards=self.action(left," 卡片库",shell.back,16,4,122,55,"layers","tab",21)
        self.flows=active=self.action(left," 工作流",lambda:self.choose(""),157,4,125,55,"workflow","tab",21,tint=ACCENT)
        active.setCheckable(True)
        active.setChecked(True)
        active.clicked.connect(lambda: active.setChecked(True))
        self.search = self.area(line_edit(left,"搜索工作流",search=True),19,76,260,42,18)
        self.search.textChanged.connect(self.reload_rows)
        self.search.returnPressed.connect(self.open_selected)
        self.recent = self.action(left,"  最近打开",lambda:self.choose("@recent"),15,140,268,47,"clock","nav",21)
        self.stars = self.action(left,"  我的收藏",lambda:self.choose("@stars"),15,190,268,47,"star","nav",21)
        for b in (self.recent,self.stars):
            b.setCheckable(True)
        self.line_a=self.divider(left,16,261,263)
        self.folder_label=self.title(left,"文件夹",22,272,131,37,19,False,MUTED)
        self.all=self.action(left,"全部",lambda:self.choose(""),208,273,65,36,"","link",16)
        self.groups = self.area(QListWidget(left),15,318,268,434,20)
        self.groups.setStyleSheet("QListWidget::item{border:0;border-radius:9px;padding:9px 12px;}"
                                  "QListWidget::item:selected{background:#e6eaff;color:#263baa;}")
        self.groups.itemClicked.connect(lambda item:self.choose(item.text().strip()))
        self.groups.itemActivated.connect(lambda item:self.choose(item.text().strip()))
        self.groups.setContextMenuPolicy(Qt.CustomContextMenu)
        self.groups.customContextMenuRequested.connect(self.folder_menu)
        self.line_b=self.divider(left,16,765,263)
        self.add_folder=self.action(left," 新建文件夹",self.create_folder,14,773,259,52,"plus","nav",19)

        middle=self.middle=self.surface(321,18,851,834)
        self.caption = self.title(middle,"全部工作流",28,23,535,58,28)
        self.action(middle," 新建工作流",self.new,637,30,187,47,"plus","primary",20)
        self.rows = self.area(Table(middle,["名称","卡片数","修改时间"],[51,19,30],line=53,px=18),
                              25,108,801,697)
        self.rows.itemSelectionChanged.connect(self.preview)
        self.rows.itemActivated.connect(lambda _:self.open_selected())
        self.rows.setContextMenuPolicy(Qt.CustomContextMenu)
        self.rows.customContextMenuRequested.connect(self.row_menu)
        self.empty = self.title(middle,"没有匹配的工作流",107,293,632,55,21,False,MUTED)
        self.empty.setAlignment(Qt.AlignCenter)

        right=self.right=self.surface(1185,18,477,834)
        self.title(right,"工作流预览",28,25,336,54,27)
        self.star = self.action(right,"",self.favorite,396,29,51,48,"star","plain",tip="收藏或移除收藏")
        self.star.setCheckable(True)
        self.graph = self.area(Diagram(right,self.controls.root),25,101,430,289)
        self.graph.opened.connect(lambda n:self.open_selected(n))
        self.file = self.action(right,"",self.open_selected,25,407,427,48,"file","nav",21)
        self.detail = self.title(right,"",28,455,421,42,18,False,MUTED)
        self.open_button = self.action(right,"打开工作流",self.open_selected,25,531,430,52,"","primary",22)
        self.copy_button = self.action(right," 复制",self.copy_selected,25,611,208,50,"copy","outline",20)
        self.rename_button = self.action(right," 重命名",self.rename_selected,247,611,208,50,"edit","outline",20)
        self.move = self.action(right," 移入文件夹",self.move_menu,25,686,208,47,"folder","plain",18)
        self.more = self.action(right,"更多",self.show_menu,247,686,208,47,"more","plain",18)
        self.reload()

    def toggle(self):
        self.closed=not self.closed
        self.index.remember("folders_collapsed",self.closed)
        self.slide.move(float(not self.closed))

    def resized(self):
        if not hasattr(self,"more"):
            return
        width,height=self.width(),self.height()-24
        side=round(52+((212 if width<1120 else 240)-52)*self.slide.value)
        mini=side<178
        self.side.setGeometry(12,12,side,height)
        self.fold.setGeometry(8,6,36,34)
        self.fold.setIconSize(QSize(19,19))
        self.fold.setIcon(icon("chevrons-right" if self.closed else "chevrons-left",size=19))
        self.fold.setToolTip(("展开" if self.closed else "收起")+"文件夹 (Ctrl+B)")
        self.fold.setAccessibleName(self.fold.toolTip())
        half=(side-50)//2
        for i,(control,name) in enumerate(((self.cards,"卡片库"),(self.flows,"工作流"))):
            control.setFont(font(15))
            control.setToolTip(name)
            control.setIconSize(QSize(18,18) if mini or side>=218 else QSize(0,0))
            control.setText("" if mini else " "+name)
            control.setGeometry(7,44+i*36,38,34) if mini else control.setGeometry(44+half*i,4,half,36)
        self.search.setVisible(not mini)
        self.search.setGeometry(11,48,side-22,34)
        self.search.setFont(font(14))
        first=119 if mini else 90
        for i,(b,name) in enumerate(((self.recent,"最近打开"),(self.stars,"我的收藏"),(self.add_folder,"新建文件夹"))):
            b.setIconSize(QSize(18,18))
            b.setToolTip(name)
            b.setFont(font(15))
            b.setGeometry(7,first+i*36 if i<2 else height-42,side-14,34)
            b.setText("" if mini else "  "+name)
            b.setStyleSheet("text-align:center;padding:0;" if mini else "text-align:left;padding-left:11px;")
        self.line_a.setGeometry(9,first+77,side-18,1)
        self.line_b.setGeometry(9,height-49,side-18,1)
        self.folder_label.setVisible(not mini)
        self.folder_label.setGeometry(17,first+84,95,30)
        self.folder_label.setFont(font(14))
        self.all.setGeometry(side-53 if not mini else 7,first+84,40,30)
        self.all.setFont(font(13))
        self.groups.setGeometry(7,first+119,side-14,max(20,height-first-173))
        self.groups.setFont(font(14))
        self.groups.setIconSize(QSize(18,18))
        self.groups.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        pad=6 if mini else 12
        self.groups.setStyleSheet("QListWidget::item{border:0;border-radius:8px;padding:6px "+str(pad)+"px;}"
                                  "QListWidget::item:selected{background:#e6eaff;color:#263baa;}")
        right=self.right.width()
        x=side+24
        self.middle.setGeometry(x,12,width-right-x-24,height)
        self.resize_surface(self.middle,x,width-right-x-24,851)
        self.right.move(width-12-right,12)
        self.right.resize(right,height)
        self.caption.setFont(font(18,True))

    def activate(self, visible):
        if not visible:
            self.timer.stop()
        elif self.pending:
            self.timer.start()

    def choose(self, bucket):
        self.bucket = bucket
        reveal(self.rows)
        if bucket not in self.index.folders:
            self.groups.clearSelection()
        self.reload_rows()

    def reload(self):
        self.host._sync_scripts_from_disk()
        self.items = {item["name"]:item for item in documents.list_documents(self.controls.root)}
        for name in self.host._tree_script_names():
            self.items.setdefault(name,dict(name=name,modified_ns=0))
        self.groups.clear()
        for name in self.index.folders:
            item = QListWidgetItem(icon("folder"),"  "+name,self.groups)
            item.setToolTip(name)
            if name==self.bucket:
                self.groups.setCurrentItem(item)
        self.reload_rows()

    def reload_rows(self, *_):
        name = self.picked
        term = self.search.text().casefold().strip()
        group = self.bucket
        self.recent.setChecked(group=="@recent")
        self.stars.setChecked(group=="@stars")
        self.caption.setText({"@recent":"最近打开","@stars":"我的收藏","":"全部工作流"}.get(group,group))
        entries = {"@recent":self.index.recent,"@stars":self.index.stars}.get(group,self.index.folders.get(group))
        names = entries if entries is not None else sorted(self.items,key=lambda n:-self.items[n]["modified_ns"])
        self.pending = []
        with QSignalBlocker(self.rows):
            self.rows.setRowCount(0)
            for n in names:
                if n not in self.items or term not in n.casefold():
                    continue
                stamp = self.items[n]["modified_ns"]
                dirty = n in self.host.script_dirty or not stamp
                modified = datetime.fromtimestamp(stamp/1e9) if stamp else None
                if dirty:
                    date = "未保存"
                else:
                    days=(datetime.now().date()-modified.date()).days
                    date=modified.strftime(("今天 " if not days else "昨天 ")+"%H:%M" if days in (0,1) else "%Y-%m-%d")
                count = self.counts.get((n,stamp),"…")
                row = self.rows.add(["  "+n,str(count),date],n,glyph="star" if n in self.index.stars else "workflow")
                if dirty or count=="…":
                    self.pending.append((row,n,stamp))
            if self.rows.rowCount() and not self.rows.choose(name):
                self.rows.setCurrentCell(0,0)
        self.empty.setVisible(not self.rows.rowCount())
        self.preview()
        if self.pending:
            self.timer.start()

    def load_counts(self):
        for _ in range(min(3,len(self.pending))):
            i,n,stamp = self.pending.pop(0)
            try:
                value = len(self.document(n).get("nodes",[]))
            except (ValueError,OSError,TypeError):
                value="—"
            self.counts[n,stamp]=value
            self.rows.item(i,1).setText(str(value))
        if not self.pending:
            self.timer.stop()

    def document(self,name):
        if name == self.host.active_script:
            return self.controls.canvas.graph()
        if name in self.host.script_dirty or not self.items[name]["modified_ns"]:
            return self.host.scripts.get(name) or {}
        return documents.read(self.controls.root,name).graph

    def preview(self):
        self.picked = n = self.rows.selected()
        ok = bool(n)
        self.graph.reason = "选择左侧工作流" if not n else "空工作流"
        self.graph.set_graph({})
        self.detail.clear()
        if n:
            try:
                data = self.document(n)
                links = len(visible_wires(data))
                actual = len(data["edges"]) if "edges" in data else 0
                focus = next((row["id"] for row in data.get("nodes",[]) if row.get("type")=="图片"),None)
                self.graph.set_graph(data,focus)
                self.detail.setText(f"{len(data.get('nodes',[]))} 张卡片  ·  " +
                                    (f"{links} 条路径  ·  {actual} 条连线" if links!=actual else f"{actual} 条连线"))
            except (ValueError,OSError,TypeError,KeyError,AttributeError) as exc:
                ok=False
                self.graph.reason="无法读取此工作流"
                ellipsis(self.detail,str(exc),409)
        self.star.setChecked(n in self.index.stars)
        self.file.setText("  "+n+".af" if n else "")
        self.file.setToolTip(n or "")
        for b in (self.star,self.move,self.open_button,self.file,self.copy_button,self.rename_button,self.more):
            b.setEnabled(ok)

    def favorite(self):
        if self.picked in self.index.stars:
            self.index.stars.remove(self.picked)
        elif self.picked:
            self.index.stars.insert(0,self.picked)
        self.index.save()
        self.reload_rows()

    def new(self):
        old = self.host.active_script
        self.host.on_new()
        if self.host.active_script and self.host.active_script!=old:
            if self.bucket in self.index.folders:
                self.index.assign(self.host.active_script,self.bucket)
            self.shell.switch(0)
        else:
            self.reload()

    def open_selected(self, node_id=None):
        n=self.picked
        if not n:
            return
        if self.host.active_script!=n:
            self.host.edit_script(n)
        if self.host.active_script == n:
            self.index.touch(n)
            if self.shell.switch(0) and node_id is not None and node_id in self.host.scene.nodes:
                self.shell.editor.fit_next.stop()
                self.controls.canvas.focus(n,[node_id])

    def create_folder(self, old=""):
        title = "重命名文件夹" if old else "新建文件夹"
        value, ok = QInputDialog.getText(self,title,"虚拟文件夹名称",text=old)
        value = value.strip()
        if not ok or not value or value==old:
            return
        if value in self.index.folders or value.startswith("@") or len(value)>48:
            return self.info("文件夹名称已存在、过长或以 @ 开头")
        self.index.folders[value] = self.index.folders.pop(old,[])
        self.index.save()
        self.bucket=value
        self.reload()

    def folder_menu(self,pos):
        item = self.groups.itemAt(pos)
        if not item:
            return
        group = item.text().strip()
        menu = QMenu(self)
        menu.addAction("重命名文件夹",lambda:self.create_folder(group))
        def ungroup():
            self.index.folders.pop(group,None)
            self.index.save()
            self.bucket=""
            self.reload()
        menu.addAction("移除分组并保留工作流",ungroup)
        menu.exec(self.groups.viewport().mapToGlobal(pos))

    def move_menu(self):
        menu = QMenu(self)
        for group in ["",*self.index.folders]:
            menu.addAction(group or "移出文件夹",lambda checked=False,g=group:self.assign(g))
        menu.addSeparator()
        menu.addAction("新建文件夹",self.create_folder)
        menu.exec(self.move.mapToGlobal(self.move.rect().bottomLeft()))

    def assign(self,group):
        if self.picked:
            self.index.assign(self.picked,group)
            self.reload_rows()

    def edit_name(self,duplicate):
        source=self.picked
        if not source:
            return
        if self.controls.manager.active_scripts():
            return self.info("请先停止运行，再处理工作流文件")
        name,ok = QInputDialog.getText(self,"复制工作流" if duplicate else "重命名工作流","工作流名称",
                                       text=(self.host._pick_unique_script_name(source+" 副本") if duplicate else source))
        if not ok or not name.strip() or name.strip()==source:
            return
        name=name.strip()
        documents.validate_name(name)
        if name.casefold() in {n.casefold() for n in self.items} or (self.controls.root/name).exists():
            raise ValueError("同名工作流或文件夹已存在")
        if source in self.host.script_dirty and duplicate:
            raise ValueError("请保存工作流后再复制，避免遗漏尚未保存的素材")
        if duplicate:
            clone(self.controls.root,source,name)
            if self.bucket in self.index.folders:
                self.index.assign(name,self.bucket)
            else:
                self.bucket=""
        else:
            if self.items[source]["modified_ns"]:
                documents.locate(self.controls.root,source)
            self.host.rename_script(source,name)
            self.host._rename_script_in_ui(source,name)
            self.index.rename(source,name)
        self.picked=name
        self.reload()

    def rename_selected(self):
        guarded(self,lambda:self.edit_name(False))

    def copy_selected(self):
        guarded(self,lambda:self.edit_name(True))

    def show_menu(self):
        self.row_menu(self.rows.viewport().mapFromGlobal(self.more.mapToGlobal(self.more.rect().bottomLeft())))

    def row_menu(self,pos):
        item = self.rows.itemAt(pos)
        if item:
            self.rows.setCurrentItem(item)
        n = self.picked
        if not n:
            return
        menu = QMenu(self)
        menu.addAction("打开",lambda:self.open_selected())
        menu.addAction("移除收藏" if n in self.index.stars else "收藏",self.favorite)
        menu.addAction("移入文件夹",self.move_menu)
        menu.addAction("复制",self.copy_selected)
        menu.addAction("重命名",self.rename_selected)
        menu.addAction("打包",lambda:self.host.script_list._pack_script_to_exe(n))
        def remove():
            if self.controls.manager.active_scripts():
                return self.info("请先停止工作流")
            if QMessageBox.question(self,"删除工作流",f"删除「{n}」与工作流目录内的资源？",
                                    QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
                self.host.delete_script(n)
                self.index.rename(n)
                self.reload()
        menu.addAction("删除…",remove)
        menu.exec(self.rows.viewport().mapToGlobal(pos))
