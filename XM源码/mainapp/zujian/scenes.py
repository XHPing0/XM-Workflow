"""A candidate table with immutable port IDs and explicit single-frame preview."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QAbstractItemView,QCheckBox,QComboBox,QDialog,QHBoxLayout,
    QHeaderView,QLabel,QMessageBox,QSpinBox,QTableWidget,QTableWidgetItem,QVBoxLayout,QWidget)

from mainapp.script_engine import project,scenes
from mainapp.script_engine.cancellation import CancellationToken
from .scene_editor import buttons, library_folder, LibraryDialog, preview_once
from .window_target_selector import WindowTargetSelector


def spin(limits,suffix=""):
    box = QSpinBox()
    box.setRange(*limits[:2])
    box.setValue(limits[2])
    box.setSuffix(suffix)
    return box


class SceneDialog(QDialog):
    def __init__(self,parent=None,node_item=None):
        super().__init__(parent if isinstance(parent,QWidget) else None)
        self.setWindowTitle("多场景识别")
        self.resize(820,530)
        self.local,self.external,self.original = {},{},{}
        self._node_item = node_item
        self.job = None
        top = QVBoxLayout(self)
        top.setContentsMargins(18,16,18,16)
        top.setSpacing(10)
        line = QHBoxLayout()
        top.addLayout(line)
        self.target_selector = WindowTargetSelector(self)
        self.target_selector.setup(position_keys=[])
        line.addWidget(self.target_selector,1)
        self.capture = QComboBox()
        self.capture.addItems(["前台模式","后台模式"])
        line.addWidget(self.capture)
        line = QHBoxLayout()
        top.addLayout(line)
        line.addWidget(QLabel("场景来源"))
        self.choices = QComboBox()
        line.addWidget(self.choices,1)
        for text,action in (("添加分支",self.add),("本图场景库",self.library),("加载其他工作流",self.refresh_external)):
            from PySide6.QtWidgets import QPushButton
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _,fn=action:fn())
            line.addWidget(button)
        self.table = QTableWidget(0,6)
        self.table.setHorizontalHeaderLabels(["启用","候选场景","优先级","确认帧","保持时间","分支编号"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        for col,width in enumerate((52,200,100,75,115,125)):
            self.table.setColumnWidth(col,width)
        top.addWidget(self.table,1)
        row = buttons(top,[("上移",lambda:self.move(-1)),("下移",lambda:self.move(1)),
                           ("换为所选场景",self.replace_row),("移除分支",self.remove),("预览一帧",self.preview)])
        row.insertStretch(4)
        line = QHBoxLayout()
        top.addLayout(line)
        self.times = {}
        for name,key in (("检测间隔","poll_ms"),("总超时","timeout_ms"),("再次触发间隔","cooldown_ms")):
            line.addWidget(QLabel(name))
            control = self.times[key] = spin(scenes.LIMITS[key]," ms")
            line.addWidget(control,1)
        self.missing = QComboBox()
        self.missing.addItem("未命中时等待","wait")
        self.missing.addItem("转到未知画面","unknown")
        line.addWidget(self.missing)
        self.status = QLabel()
        self.status.setMinimumHeight(44)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        top.addWidget(self.status)
        buttons(top,[("确定",self.accept),("取消",self.reject)]).insertStretch(0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.finished.connect(self.close_job)
        self.set_node_item(node_item)

    def set_node_item(self,node):
        self._node_item = node
        params = getattr(node,"params",{})
        self.target_selector.set_node_item(node)
        self.target_selector.load_from_params(params)
        self.capture.setCurrentText(params.get("识别模式","前台模式"))
        for key,control in self.times.items():
            control.setValue(params.get(key,scenes.LIMITS[key][2]))
        self.missing.setCurrentIndex(int(params.get("on_no_match")=="unknown"))
        self.settings = deepcopy(getattr(node.scene() if node else None,"workflow_settings",{}))
        self.local = scenes.definitions(self.settings)
        self.original = deepcopy(self.local)
        self.load(params.get("candidates",[]))
        if not self.local:
            self.status.setText("在本图场景库从识别卡新建场景，或加载其他已保存工作流。按优先级降序匹配，同级按表格顺序。")

    def load(self,rows):
        self.choices.clear()
        for key,scene in self.local.items():
            self.choices.addItem(f"本图 · {scene['name']}　v{scene['revision']}",{"scene_id":key})
        for (src,key),(name,scene) in self.external.items():
            self.choices.addItem(f"{name} · {scene['name']}　v{scene['revision']}",
                                 dict(scene_id=key,source_id=src,label=scene["name"]))
        self.table.setRowCount(0)
        for row in rows:
            self.append(row)
        self.status.setText("数字越大越优先。同级按表格顺序选择。前一项待确认时，下一项不会获得点击。")

    def append(self,row):
        i = self.table.rowCount()
        self.table.insertRow(i)
        enabled = QTableWidgetItem()
        enabled.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable|Qt.ItemIsSelectable)
        enabled.setCheckState(Qt.Checked if row.get("enabled",True) else Qt.Unchecked)
        self.table.setItem(i,0,enabled)
        key = row.get("scene_id","")
        src = row.get("source_id")
        if src:
            name,value = self.external.get((src,key),("公共场景",{}))
            title = name+" · "+(value.get("name") or row.get("label") or key)
        else:
            title = self.local.get(key,{}).get("name","缺失 · "+key)
        label = QTableWidgetItem(title)
        label.setData(Qt.UserRole,deepcopy(row))
        label.setToolTip(f"场景 {key}　来源 {src or '本图'}")
        self.table.setItem(i,1,label)
        for j,field in enumerate(("priority","confirm_frames","hold_ms"),2):
            control = spin(scenes.BRANCH[field]," ms" if j==4 else "")
            control.setValue(row.get(field,scenes.BRANCH[field][2]))
            self.table.setCellWidget(i,j,control)
        self.table.setItem(i,5,QTableWidgetItem(row.get("branch_id","")))
        self.table.selectRow(i)

    def rows(self):
        result = []
        for i in range(self.table.rowCount()):
            entry = self.table.item(i,1).data(Qt.UserRole)
            entry.update(enabled=self.table.item(i,0).checkState()==Qt.Checked,
                         priority=self.table.cellWidget(i,2).value(),confirm_frames=self.table.cellWidget(i,3).value(),
                         hold_ms=self.table.cellWidget(i,4).value())
            result.append(entry)
        return result

    def add(self):
        if not self.choices.currentData():
            self.status.setText("请先新建场景或加载工作流。")
            return
        if self.table.rowCount()>=32:
            self.status.setText("每张卡最多 32 个候选。")
            return
        self.append({**self.choices.currentData(),"branch_id":"b_"+uuid4().hex[:10]})

    def replace_row(self):
        i = self.table.currentRow()
        if i>=0 and self.choices.currentData():
            rows = self.rows()
            row = {k:v for k,v in rows[i].items() if k not in ("revision","label","source_id","scene_id")}
            rows[i] = {**row,**self.choices.currentData()}
            self.load(rows)
            self.table.selectRow(i)

    def move(self,delta):
        i = self.table.currentRow()
        rows = self.rows()
        if i>=0 and 0<=i+delta<len(rows):
            rows[i],rows[i+delta] = rows[i+delta],rows[i]
            self.load(rows)
            self.table.selectRow(i+delta)

    def remove(self):
        i = self.table.currentRow()
        if i>=0:
            self.table.removeRow(i)

    def library(self):
        dialog = LibraryDialog(self)
        if dialog.exec():
            self.local = dialog.items
            self.load(self.rows())

    def refresh_external(self):
        rows = self.rows()
        self.external.clear()
        catalog = project.Project(library_folder(self._node_item)).scan()
        for doc in catalog.entries:
            if doc.name == self._node_item.workflow_name or len(catalog.by_id[doc.id])!=1:
                continue
            try:
                for key,scene in scenes.definitions(doc.settings).items():
                    self.external[(doc.id,key)] = doc.name,scene
            except ValueError:
                catalog.failed.append(doc.name)
        self.load(rows)
        self.status.setText(f"已载入 {len(self.external)} 个公共场景，{len(catalog.failed)} 份工作流无法读取。运行时采用开始前保存的版本。")

    def draft(self):
        params = {}
        params.update(candidates=self.rows(),poll_ms=self.times["poll_ms"].value(),
                      timeout_ms=self.times["timeout_ms"].value(),cooldown_ms=self.times["cooldown_ms"].value(),
                      tie_breaker="list_order",on_no_match=self.missing.currentData())
        params["识别模式"] = self.capture.currentText()
        if self.target_selector.is_enabled() and not self.target_selector.selected_info():
            raise ValueError("请选择有效目标窗口。")
        self.target_selector.save_to_params(params)
        scenes.validate(params)
        node = self._node_item
        settings = dict(self.settings)
        if self.local or "scenes" in settings:
            settings["scenes"] = list(self.local.values())
        candidates = {str(node.node_id):SimpleNamespace(node_type="场景",params=params)}
        return params,settings,candidates

    def preview(self):
        if self.job is not None:
            return
        try:
            params,settings,nodes = self.draft()
            if not self.target_selector.is_enabled():
                raise ValueError("请先绑定要预览的目标窗口。预览只取一帧，不发出任何动作。")
            node = self._node_item
            folder = library_folder(node)/(node.workflow_name or "_draft")
            sources = project.resolve_scenes(settings,nodes,folder)[str(node.node_id)]
            self.cancel = CancellationToken()
            self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix="xm-scene-preview")
            self.job = self.pool.submit(preview_once,sources,params,self.cancel)
            self.status.setText("正在读取目标窗口的一帧画面…")
            self.timer.start(100)
        except (OSError,ValueError) as exc:
            self.status.setText(str(exc))

    def close_job(self):
        self.timer.stop()
        if self.job is not None:
            self.cancel.cancel()
            self.pool.shutdown(wait=False,cancel_futures=True)
            self.job = None

    def poll(self):
        if self.job is None or not self.job.done():
            return
        try:
            result = self.job.result()
            lines = []
            for r in result["candidates"]:
                label = r.get("error") or ("命中" if r.get("matched") else "未命中")
                lines.append(f"{r['branch_id']} {label}　{r.get('elapsed_ms')} ms")
            winner = result["output_port"] or "等待后续帧确认"
            self.status.setText("单帧预览　"+winner+"　"+"　".join(lines[:3]))
            self.status.setToolTip("\n".join(lines))
        except Exception as exc:
            self.status.setText("预览失败　"+str(exc)[:200])
        finally:
            self.close_job()

    def _save_to_node(self):
        params,settings,nodes = self.draft()
        node = self._node_item
        graph = node.scene()
        if graph is not None:
            port_names = scenes.ports(params)
            for key,p in getattr(node,"outputs",[]):
                if key not in port_names and p.edges:
                    raise ValueError(f"{key} 仍有 {len(p.edges)} 条连线。请先明确断开。")
            for i,other in getattr(graph,"nodes",{}).items():
                if other.spec.name=="场景" and other is not node:
                    nodes[str(i)] = SimpleNamespace(node_type="场景",params=other.params)
            path = library_folder(node)/(node.workflow_name or "_draft")
            project.resolve_scenes(settings,nodes,path)
            if self.local and "workflow_id" not in settings:
                settings["workflow_id"] = project.workflow_id(node.workflow_name or "",graph.serialize())
            graph.workflow_settings = settings
        for key in ("绑定目标窗口","目标窗口"):
            node.params.pop(key,None)
        node.params.update(params)
        if hasattr(node,"build_ports"):
            node.build_ports()
        node.update()
        for item in getattr(graph,"nodes",{}).values():
            if item.spec.name=="场景":
                item.refresh_output_port_labels()
        if getattr(graph,"_dirty_callback",None):
            graph._dirty_callback()

    def accept(self):
        try:
            self._save_to_node()
        except (TypeError,ValueError,OSError) as exc:
            QMessageBox.warning(self,"场景设置无效",str(exc))
            return
        super().accept()


def show_editor(view,node):
    if SceneDialog(view,node).exec():
        from .dialog_behavior import _trigger_global_save
        _trigger_global_save(view)
