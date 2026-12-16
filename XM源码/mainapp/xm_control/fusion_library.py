"""Virtual folders and the in-canvas workflow list for native .af files."""
import json
from datetime import datetime
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from uuid import uuid4

from PySide6.QtCore import Qt, QTimer, QSize, QEvent
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QInputDialog, QMessageBox, QListWidget, QListWidgetItem, QLineEdit,
                               QLabel, QStyledItemDelegate, QStyle, QWidget)
from . import documents
from .fusion_kit import guarded
from .fusion_style import ACCENT, INK, MUTED, button, icon, font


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


class WorkflowRow(QStyledItemDelegate):
    """The active document stays highlighted while browsing or opening a menu."""
    def __init__(self, panel):
        super().__init__(panel.rows)
        self.panel = panel

    def sizeHint(self, option, index):
        return QSize(1, 55)

    def paint(self, painter, option, index):
        panel = self.panel
        name = index.data()
        active = name == panel.host.active_script
        focused = option.state & (QStyle.State_MouseOver | QStyle.State_HasFocus)
        rect = option.rect.adjusted(1, 1, -1, -1)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        if active or focused:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#e8ebff" if active else "#f4f6fb"))
            painter.drawRoundedRect(rect, 10, 10)
        tone = ACCENT if active else MUTED
        star = name in panel.index.stars
        glyph = icon("star", "#bd7810", 17) if star else icon("workflow", tone, 17)
        glyph.paint(painter, rect.x()+9, rect.y()+9, 17, 17)
        icon("more", tone, 17).paint(painter, rect.right()-23, rect.y()+18, 17, 17)
        painter.setFont(font(14, active))
        painter.setPen(QColor("#3042ca" if active else INK))
        text = rect.adjusted(33, 6, -29, -25)
        painter.drawText(text, Qt.AlignVCenter, painter.fontMetrics().elidedText(name, Qt.ElideMiddle, text.width()))
        painter.setPen(QColor(MUTED))
        painter.setFont(font(12))
        detail = panel.description(name)
        text.translate(0, 20)
        painter.drawText(text, Qt.AlignVCenter, painter.fontMetrics().elidedText(detail, Qt.ElideRight, text.width()))
        painter.restore()


class WorkflowList(QWidget):
    """Workflow tab inside the editor rail. Only explicit activation changes the canvas."""
    def __init__(self, library):
        super().__init__(library)
        self.host = library.host
        self.shell = self.host.fusion
        self.index = self.shell.index
        self.controls = self.shell.controls
        self.bucket = ""
        self.items = {}
        self.counts = {}
        self.state = None
        self.setObjectName("xmWorkflows")
        self.setStyleSheet("""
            #xmWorkflows, #xmWorkflows QListWidget {background:white;border:0;outline:none;}
            #xmWorkflows QPushButton[kind=filter] {text-align:left;padding-left:6px;border-radius:7px;
                color:#464f65;font-size:14px;}
            #xmWorkflows QPushButton[kind=refresh] {border-radius:7px;}
            #xmWorkflows QPushButton[kind=new] {border-radius:9px;background:#eef0ff;color:#3547dc;font-size:14px;}
            #xmWorkflows QPushButton[kind=new]:hover {background:#e1e6ff;}
        """)
        self.search = QLineEdit(self)
        self.search.setObjectName("query")
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("搜索工作流")
        self.search.setAccessibleName("搜索工作流")
        self.search.addAction(icon("search", MUTED, 17), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(self.reload_rows)
        self.search.returnPressed.connect(self.open_first)
        self.filter = button("", self.folder_menu, "chevron-down", size=15, color=MUTED, kind="filter")
        self.refresh_button = button("", self.reload, "refresh", size=16, color=MUTED, kind="refresh", tip="刷新工作流列表")
        self.create = button(" 新建工作流", self.new, "plus", size=17, color=ACCENT, kind="new", tip="新建工作流")
        for control in (self.filter, self.refresh_button, self.create):
            control.setParent(self)
        self.rows = QListWidget(self)
        self.rows.setAccessibleName("工作流列表")
        self.rows.setItemDelegate(WorkflowRow(self))
        self.rows.setUniformItemSizes(True)
        self.rows.setMouseTracking(True)
        self.rows.setCursor(Qt.PointingHandCursor)
        self.rows.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.rows.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.rows.itemClicked.connect(lambda item: self.open_selected(item.text()))
        self.rows.itemActivated.connect(lambda item: self.open_selected(item.text()))
        self.rows.setContextMenuPolicy(Qt.CustomContextMenu)
        self.rows.customContextMenuRequested.connect(self.row_menu)
        self.rows.viewport().installEventFilter(self)
        self.empty = QLabel(self)
        self.empty.setFont(font(14))
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setStyleSheet("color:#687187;background:transparent;")
        self.timer = QTimer(self, interval=20)
        self.timer.timeout.connect(self.load_counts)
        # The native file watcher updates the original tree, including files added by MCP.
        self.rescan = QTimer(self, interval=100, singleShot=True)
        self.rescan.timeout.connect(self.reload)
        model = self.host.script_list.tree.model()
        for signal in (model.rowsInserted, model.rowsRemoved, model.dataChanged, model.modelReset):
            signal.connect(self.schedule_reload)
        self.host.act_save.triggered.connect(self.schedule_reload)

    def resizeEvent(self, event):
        w, h = self.width(), self.height()
        mini = w < 160
        for ctrl in (self.search, self.filter, self.refresh_button, self.rows):
            ctrl.setVisible(not mini)
        self.search.setGeometry(12, 0, w-24, 34)
        self.filter.setGeometry(9, 42, w-52, 29)
        self.refresh_button.setGeometry(w-40, 42, 29, 29)
        self.rows.setGeometry(7, 76, w-14, max(1, h-124))
        self.empty.setGeometry(5, 95, w-10, 42)
        self.create.setText("" if mini else " 新建工作流")
        if mini:
            self.create.setGeometry(8, 5, 36, 34)
        else:
            self.create.setGeometry(12, h-42, w-24, 34)
        self.label()

    def label(self):
        title = {"": "全部工作流", "@recent": "最近打开", "@stars": "我的收藏"}.get(self.bucket, self.bucket)
        self.filter.setToolTip(title+" · 切换列表或管理文件夹")
        self.filter.setAccessibleName(title)
        label = self.filter.fontMetrics().elidedText(title, Qt.ElideRight, max(1, self.filter.width()-36))
        self.filter.setText(" "+label.replace("&","&&"))
        self.empty.setVisible(self.width()>=160 and not self.rows.count())
        self.empty.setText("没有匹配的工作流" if self.search.text() else "暂无工作流")

    def showEvent(self, event):
        self.reload()

    def hideEvent(self, event):
        self.timer.stop()
        self.rescan.stop()

    def schedule_reload(self, *_):
        if self.isVisible():
            self.rescan.start()

    def refresh(self):
        if not self.isVisible():
            return
        name = self.host.active_script
        state = (name, name in self.host.script_dirty, len(self.host.scene.nodes))
        if self.state != state:
            if self.state and (self.state[0]!=name or (self.state[1] and not state[1])):
                self.schedule_reload()
            self.state = state
            self.rows.viewport().update()

    def reload(self):
        self.host._sync_scripts_from_disk()
        self.rescan.stop()
        self.items = {item["name"]:item for item in documents.list_documents(self.controls.root)}
        for name in self.host._tree_script_names():
            self.items.setdefault(name,dict(name=name,modified_ns=0))
        self.counts = {(n,stamp):count for (n,stamp),count in self.counts.items()
                       if n in self.items and stamp==self.items[n]["modified_ns"]}
        self.reload_rows()

    def choose(self, bucket):
        self.bucket = bucket
        self.reload_rows()

    def reload_rows(self, *_):
        term = self.search.text().casefold().strip()
        group = self.bucket
        names = {"@recent":self.index.recent,"@stars":self.index.stars}.get(group,self.index.folders.get(group))
        if names is None:
            names = sorted(self.items, key=lambda n:(-self.items[n]["modified_ns"], n.casefold()))
        self.pending = []
        self.rows.clear()
        for name in names:
            if name not in self.items or term not in name.casefold():
                continue
            item = QListWidgetItem(name, self.rows)
            item.setToolTip(name)
            if name==self.host.active_script:
                self.rows.setCurrentItem(item)
            stamp = self.items[name]["modified_ns"]
            if name!=self.host.active_script and (name,stamp) not in self.counts:
                self.pending.append((name,stamp))
        self.label()
        if self.pending and self.isVisible():
            self.timer.start()

    def load_counts(self):
        for name,stamp in self.pending[:3]:
            try:
                graph = documents.read(self.controls.root,name).graph if stamp else self.host.scripts.get(name,{})
                self.counts[name,stamp] = len(graph.get("nodes",[]))
            except (ValueError,OSError,TypeError):
                self.counts[name,stamp] = "—"
        del self.pending[:3]
        self.rows.viewport().update()
        if not self.pending:
            self.timer.stop()

    def description(self,name):
        stamp = self.items[name]["modified_ns"]
        count = len(self.host.scene.nodes) if name==self.host.active_script else self.counts.get((name,stamp),"…")
        if name in self.host.script_dirty or not stamp:
            date = "未保存"
        else:
            modified = datetime.fromtimestamp(stamp/1e9)
            days = (datetime.now().date()-modified.date()).days
            date = modified.strftime(("今天 " if not days else "昨天 ")+"%H:%M" if days in (0,1) else "%Y-%m-%d")
        return f"{count} 张卡片 · {date}"

    def open_first(self):
        if self.rows.count():
            self.open_selected(self.rows.item(0).text())

    def open_selected(self, name):
        if name not in self.items:
            return self.info("工作流列表已变化，请刷新后重试")
        if name != self.host.active_script and self.items[name]["modified_ns"]:
            try:
                documents.read(self.controls.root, name)
            except (OSError,ValueError,TypeError) as exc:
                self.shell.message(f"无法打开工作流　{exc}")
                return
        self.shell.choose_workflow(name)
        for item in self.rows.findItems(self.host.active_script or "", Qt.MatchExactly):
            self.rows.setCurrentItem(item)

    def new(self):
        if not self.shell.switch(0):
            return
        old = self.host.active_script
        self.host.on_new()
        name = self.host.active_script
        if name and name!=old:
            if self.bucket in self.index.folders:
                self.index.assign(name,self.bucket)
            else:
                self.bucket=""
            self.search.clear()
        self.shell.refresh()
        self.reload()

    def favorite(self, name):
        if name in self.index.stars:
            self.index.stars.remove(name)
        else:
            self.index.stars.insert(0,name)
        self.index.save()
        self.reload_rows()

    def info(self, message):
        self.shell.message(message)

    def folder_menu(self):
        menu = self.shell.menu(self.filter)
        def add(key, title, glyph):
            action = menu.addAction(icon(glyph, MUTED, 16), title.replace("&","&&"))
            action.setCheckable(True)
            action.setChecked(key==self.bucket)
            action.triggered.connect(lambda: self.choose(key))
        add("", "全部工作流", "workflow")
        add("@recent", "最近打开", "clock")
        add("@stars", "我的收藏", "star")
        if self.index.folders:
            menu.addSeparator()
            for group in self.index.folders:
                add(group, group, "folder")
        menu.addSeparator()
        menu.addAction("新建文件夹", lambda: self.create_folder())
        if self.bucket in self.index.folders:
            menu.addAction("重命名当前文件夹", lambda: self.create_folder(self.bucket))
            menu.addAction("移除分组并保留工作流", self.ungroup)
        self.shell.popup(menu)

    def ungroup(self):
        self.index.folders.pop(self.bucket,None)
        self.index.save()
        self.choose("")

    def create_folder(self, old="", move=""):
        title = "重命名文件夹" if old else "新建文件夹"
        value, ok = QInputDialog.getText(self,title,"虚拟文件夹名称",text=old)
        value = value.strip()
        if not ok or not value or value==old:
            return
        if value in self.index.folders or value.startswith("@") or len(value)>48:
            return self.info("文件夹名称已存在、过长或以 @ 开头")
        self.index.folders[value] = self.index.folders.pop(old,[])
        if move:
            self.index.assign(move,value)
        else:
            self.index.save()
        self.choose(value)

    def assign(self, name, group):
        self.index.assign(name,group)
        self.reload_rows()

    def edit_name(self,source,duplicate):
        if not self.shell.verify_editor():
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
        self.search.clear()
        self.shell.refresh()
        self.reload()
        for item in self.rows.findItems(name,Qt.MatchExactly):
            self.rows.scrollToItem(item)

    def eventFilter(self, obj, event):
        if (obj is self.rows.viewport() and event.type()==QEvent.MouseButtonPress
                and event.button()==Qt.LeftButton and event.position().x()>=obj.width()-31):
            self.row_menu(event.position().toPoint())
            return True
        return super().eventFilter(obj,event)

    def row_menu(self,pos):
        item = self.rows.itemAt(pos)
        if not item:
            return
        n = item.text()
        menu = self.shell.menu(self.rows)
        menu.addAction("打开",lambda:self.open_selected(n))
        menu.addAction("移除收藏" if n in self.index.stars else "收藏",lambda:self.favorite(n))
        move = menu.addMenu("移入文件夹")
        for group in self.index.folders:
            move.addAction(group.replace("&","&&"),lambda checked=False,g=group:self.assign(n,g))
        move.addAction("新建文件夹",lambda:self.create_folder(move=n))
        if any(n in names for names in self.index.folders.values()):
            move.addAction("移出文件夹",lambda:self.assign(n,""))
        menu.addSeparator()
        menu.addAction("复制",lambda:guarded(self,lambda:self.edit_name(n,True)))
        menu.addAction("重命名",lambda:guarded(self,lambda:self.edit_name(n,False)))
        menu.addAction("打包",lambda:self.host.script_list._pack_script_to_exe(n))
        menu.addAction("删除…",lambda:self.remove(n))
        menu.popup(self.rows.viewport().mapToGlobal(pos))

    def remove(self,n):
        if self.controls.manager.active_scripts():
            return self.info("请先停止工作流")
        if not self.shell.verify_editor():
            return
        if QMessageBox.question(self,"删除工作流",f"删除「{n}」与工作流目录内的资源？",
                                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            self.host.delete_script(n)
            self.index.rename(n)
            self.shell.refresh()
            self.reload()
