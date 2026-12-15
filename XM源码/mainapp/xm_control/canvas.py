"""Operations on XM's actual GraphScene. Called only by the GUI thread."""
from base64 import b64encode
from collections import deque
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QSignalBlocker, Qt
from PySide6.QtWidgets import QApplication

from mainapp.script_engine.compiler import compile_workflow
from mainapp.qml_canvas.quick_view import SCALE_BASE
from . import documents


class Canvas:
    def __init__(self, window):
        self.window = window
        self.root = Path(window.default_workflow_dir())
        self.undo_stack = deque(maxlen=10)

    @property
    def name(self):
        return self.window.active_script or ""

    def _require_active(self, name):
        documents.validate_name(name)
        if name != self.name:
            raise ValueError("目标不是当前画布，请先读取或打开指定工作流。")

    def require_idle(self):
        if self.window._engine_manager.active_scripts():
            raise ValueError("有工作流正在运行或等待热键，请先停止。")
        if QApplication.activeModalWidget() or QApplication.activePopupWidget() or QApplication.mouseButtons():
            raise ValueError("编辑器有对话框、菜单或拖动操作，请先结束当前操作。")

    def graph(self):
        return self.window.scene.serialize(workflow_name=self.name)

    def version(self, graph):
        return documents.fingerprint({"name": self.name, "graph": graph})

    def selection(self):
        return [i for i, node in self.window.scene.nodes.items() if node.isSelected()]

    def _check(self, name, canvas_revision):
        self._require_active(name)
        graph = self.graph()
        if self.version(graph) != canvas_revision:
            raise ValueError("画布已变化，请重新读取并核对操作。")
        return graph

    def snapshot(self, include_graph=True):
        window = self.window
        graph = self.graph() if self.name else None
        view = window.view.transform()
        result = {"name": self.name, "selected": self.selection(),
                  "zoom_percent": round(view.m11() * 100 / SCALE_BASE, 2),
                  "pan": [view.dx(), view.dy()], "nodes": len(window.scene.nodes), "edges": len(window.scene.edges),
                  "dirty": False, "revision": None, "canvas_revision": None, "can_undo": False}
        if graph is not None:
            try:
                doc = documents.read(self.root, self.name)
            except FileNotFoundError:
                doc = None
            result.update(canvas_revision=self.version(graph), revision=doc.revision if doc else "",
                          dirty=not doc or not window._data_equal(doc.graph, graph))
            result["can_undo"] = bool(self.undo_stack and self.undo_stack[-1][0] == result["canvas_revision"])
        if include_graph:
            result["graph"] = graph
        return result

    def open(self, name):
        self.require_idle()
        window = self.window
        doc = documents.read(self.root, name)
        if self.name == name:
            return self.snapshot()
        if self.name and window._script_needs_save(self.name):
            raise ValueError("当前画布有未保存的改动，已取消切换。")
        self._check_cache(name)
        if any(not isinstance(n, dict) or type(n.get("id")) is not int for n in doc.graph["nodes"]):
            raise ValueError("此文件的节点编号不符合编辑器格式。")
        window._sync_scripts_from_disk()
        window.scripts[name] = deepcopy(doc.graph)
        window._remember_script_signature(name, str(doc.path))
        window.edit_script(name)
        self._require_active(name)
        tree = window.script_list.tree
        with QSignalBlocker(tree):
            for index in range(tree.topLevelItemCount()):
                item = tree.topLevelItem(index)
                if item.text(0) == name:
                    tree.setCurrentItem(item)
                    break
        self.undo_stack.clear()
        return self.snapshot()

    def focus(self, name, node_ids, zoom_percent=None):
        self._require_active(name)
        window = self.window
        if any(i not in window.scene.nodes for i in node_ids):
            raise ValueError("要定位的卡片不存在。")
        if zoom_percent is not None and not 5 <= zoom_percent <= 1000:
            raise ValueError("缩放比例应在 5 到 1000 之间。")
        window.scene.clearSelection()
        bounds = None
        for i in node_ids:
            node = window.scene.nodes[i]
            node.setSelected(True)
            rect = node.sceneBoundingRect()
            bounds = rect if bounds is None else bounds.united(rect)
        if zoom_percent is not None:
            window.set_zoom_percent(zoom_percent)
        if bounds is None:
            if zoom_percent is None:
                window.fit_graph_to_view()
            else:
                window.view.centerOn(window.scene.itemsBoundingRect().center())
        else:
            if zoom_percent is None and len(node_ids) > 1:
                window.view.fitInView(bounds.adjusted(-40, -40, 40, 40), Qt.KeepAspectRatio)
            window.view.centerOn(bounds.center())
        window.view._request_full_refresh()
        return self.snapshot(False)

    def image(self):
        view = self.window.view
        view._do_full_refresh()
        frame = view.grabFramebuffer()
        if frame.isNull():
            raise ValueError("未能获取画布，请将 XM 窗口恢复到可见状态。")
        if frame.width() > 1600 or frame.height() > 1200:
            frame = frame.scaled(1600, 1200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        if not frame.save(buffer, "PNG"):
            raise ValueError("画布图像编码失败。")
        return {"png": b64encode(bytes(buffer.data())).decode("ascii")}

    def _populate(self, graph, selected):
        window = self.window
        scene = window.scene
        scene.deserialize(deepcopy(graph))
        scene.retarget_workflow(self.name)
        for i, node in scene.nodes.items():
            node._refresh_info_rows()
            node.setSelected(i in selected)
        window.view._request_full_refresh()
        window._refresh_window_binding_status()
        window._refresh_run_buttons()
        window._mark_dirty(self.name)

    def _replace(self, graph, before):
        selected = self.selection()
        try:
            self._populate(graph, selected)
            actual = self.graph()
            if not self.window._data_equal(actual, graph):
                raise ValueError("编辑器回读的图与目标不一致，已恢复原画布。")
            return self.version(actual)
        except Exception:
            self._populate(before, selected)
            raise

    def edit(self, name, canvas_revision, graph):
        self.require_idle()
        before = self._check(name, canvas_revision)
        compile_workflow(graph, name, str(self.root / name))
        after = self._replace(graph, before)
        if after != canvas_revision:
            self.undo_stack.append((after, before))
        return self.snapshot(False)

    def undo(self, name, canvas_revision):
        self.require_idle()
        before = self._check(name, canvas_revision)
        if not self.undo_stack or self.undo_stack[-1][0] != canvas_revision:
            raise ValueError("没有可撤销的 MCP 画布修改，或之后已发生手动编辑。")
        self._replace(self.undo_stack[-1][1], before)
        self.undo_stack.pop()
        return self.snapshot(False)

    def _check_cache(self, name):
        window = self.window
        if name in window.script_dirty and window._script_needs_save(name):
            raise ValueError("编辑器中存在未保存的改动，已取消磁盘写入或切换。")

    def _mark_saved(self, name, graph):
        window = self.window
        window.scripts[name] = deepcopy(graph)
        window._remember_script_signature(name)
        window.script_on_disk.add(name)
        window.script_dirty.discard(name)
        if name == self.name:
            window._mark_clean(name)
            self.undo_stack.clear()
        window.status.showMessage(f"MCP 已保存「{name}」", 3000)

    def save(self, name, canvas_revision, revision):
        self.require_idle()
        graph = self._check(name, canvas_revision)
        compile_workflow(graph, name, str(self.root / name))
        if revision == "":
            result = documents.save_new_canvas(self.root, name, graph)
        else:
            doc = documents.read(self.root, name, revision)
            cached = self.window.scripts.get(name)
            if not cached or not self.window._data_equal(cached, doc.graph):
                raise ValueError("原文件已在外部变化，请先在 XM 中核对或另存。")
            # GraphScene serializes only native fields. Do not silently discard
            # extension metadata that was never represented on the visible canvas.
            from mainapp.script_engine.project import EDITABLE
            def extra_settings(data):
                return {k:v for k,v in data.get("settings",{}).items() if k not in EDITABLE}
            if (doc.graph.keys() - graph.keys() or extra_settings(doc.graph)!=extra_settings(graph)
                    or any(n.keys() - {"id", "type", "x", "y", "params", "workflow", "card_id",
                                       "display_name", "annotation"} for n in doc.graph["nodes"])
                    or any(e.keys() - {"from", "to", "params"} for e in doc.graph["edges"])):
                raise ValueError("原文件有画布不能保留的额外字段，请改用文件补丁或另存。")
            result = documents.commit(self.root, name, revision, graph)
        self._mark_saved(name, graph)
        return {**result, "canvas_revision": self.version(graph)}

    def commit(self, name, revision, graph, restore=""):
        """Keep a clean active scene in sync with a file edit. Never replace a dirty scene."""
        self.require_idle()
        doc = documents.read(self.root, name, revision)
        self._check_cache(name)
        before = None
        if self.name == name:
            before = self.graph()
            if not self.window._data_equal(before, doc.graph):
                raise ValueError("当前画布有未保存的改动，已取消磁盘写入。")
            self._replace(graph, before)
        try:
            result = documents.commit(self.root, name, revision, graph, restore=restore)
        except Exception:
            if before is not None:
                self._populate(before, [])
            raise
        self._mark_saved(name, graph)
        return {**result, "canvas_synced": before is not None}
