"""Operation-local undo and guarded redo for the existing Qt/QML canvas."""
import copy
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QKeySequence, QUndoCommand, QUndoStack
from PySide6.QtWidgets import QMessageBox


def edge_data(edge):
    return (edge.start_port.node.node_id, edge.start_port.name,
            edge.end_port.node.node_id, edge.end_port.name, copy.deepcopy(edge.params))


def group_data(group):
    return (set(group.child_node_ids), set(group.child_group_ids), group.parent_group_id,
            QPointF(group.pos()), QRectF(group._manual_rect) if group._manual_rect is not None else None)


def refresh(scene):
    for edge in scene.edges:
        edge.update_path()
        for port in (edge.start_port, edge.end_port):
            port.recalc_return_connection()
            port.recalc_connection_state()
    for group in scene.groups.values():
        group._recompute_bounds()
    scene.recompute_branch_codes()
    if scene._dirty_callback:
        scene._dirty_callback()
    view = getattr(scene, '_quick_view', None)
    if view is not None:
        tools = getattr(view, '_af_connections', None)
        if tools is not None:
            tools.edge = tools.port = None
        view._request_full_refresh()


class EditCommand(QUndoCommand):
    def __init__(self, history, before, label):
        super().__init__(label)
        self.history = history
        scene = history.scene
        nodes, edges, groups, positions, memberships, pending = before
        self.nodes = {nid: node for nid, node in nodes.items() if nid not in scene.nodes}
        self.edges = [data for edge, data in edges if edge not in scene.edges]
        self.groups = {gid: group for gid, group in groups.items() if gid not in scene.groups}
        self.positions = {nid: pos for nid, pos in positions.items()
                          if nid in scene.nodes and pos != scene.nodes[nid].pos()}
        self.memberships = {gid: data for gid, data in memberships.items()
                            if gid in self.groups or gid in scene.groups and data != group_data(scene.groups[gid])}
        self.pending = {cid: info for cid, info in scene.pending_card_deletions.items()
                        if cid not in pending}
        self.card_ids = {str(node.card_id) for node in self.nodes.values()} | set(self.pending)
        self.backup = None
        self.resources = []
        self.applied = True
        # Only pure card translations can be replayed. Restoring a deletion may
        # involve disk resources, links or groups that must not be deleted again.
        self.destinations = {}
        if (label == '移动' and self.positions and not self.memberships
                and nodes.keys() == scene.nodes.keys() and groups.keys() == scene.groups.keys()
                and not self.edges and len(edges) == len(scene.edges) and not self.pending):
            self.destinations = {nid: (nodes[nid].card_id, QPointF(scene.nodes[nid].pos()))
                                 for nid in self.positions}

    def _backup_resources(self):
        from mainapp.zujian.image_recognition import card_image_base_dir
        from mainapp.zujian.draft_jslz import card_draft_base_dir
        self.backup = tempfile.TemporaryDirectory(prefix='af-undo-')
        owners = list(self.nodes.values())
        for cid, info in self.pending.items():
            owners.append(SimpleNamespace(card_id=cid, workflow_name=info.get('workflow_name'),
                                          _display_name=info.get('display_name', '')))
        seen = set()
        for owner in owners:
            cid = str(owner.card_id)
            for base in (card_image_base_dir(owner), card_draft_base_dir(owner)):
                root = Path(base)
                if not root.is_dir():
                    continue
                for source in root.iterdir():
                    if source.is_dir() and source.name.endswith('_' + cid) and source not in seen:
                        seen.add(source)
                        target = Path(self.backup.name) / str(len(self.resources))
                        shutil.copytree(source, target)
                        self.resources.append((source, target))

    def changed(self):
        return bool(self.nodes or self.edges or self.groups or self.positions or self.memberships)

    def prepare(self):
        scene = self.history.scene
        if any(nid in scene.nodes for nid in self.nodes) or any(gid in scene.groups for gid in self.groups):
            raise ValueError('原卡片或编组 ID 已被占用，无法撤销')
        available = scene.nodes.keys() | self.nodes.keys()
        if any(a not in available or b not in available for a, _, b, _, _ in self.edges):
            raise ValueError('连线端点已被其他操作移除，无法撤销')
        for source, backup in self.resources:
            # Never overwrite a resource changed outside this undo operation.
            shutil.copytree(backup, source, dirs_exist_ok=True,
                            copy_function=lambda src, dst: dst if Path(dst).exists() else shutil.copy2(src, dst))

    def can_redo(self):
        scene = self.history.scene
        return (not self.applied and bool(self.destinations)
                and all(nid in scene.nodes and scene.nodes[nid].card_id == card_id
                        and scene.nodes[nid].pos() == self.positions[nid]
                        for nid, (card_id, _) in self.destinations.items()))

    def redo(self):
        # QUndoStack.push() also invokes redo, after the original canvas handler.
        if self.applied or not self.can_redo():
            return
        scene = self.history.scene
        with self.history.suspend():
            for nid, (_, pos) in self.destinations.items():
                scene.nodes[nid].setPos(pos)
            refresh(scene)
        self.applied = True

    def undo(self):
        from mainapp import ui
        scene = self.history.scene
        with self.history.suspend():
            for nid, node in self.nodes.items():
                scene.addItem(node)
                scene.nodes[nid] = node
                scene.used_card_ids.add(node.card_id)
                scene.next_id = max(scene.next_id, nid + 1)
                node.setSelected(True)
            for gid, group in self.groups.items():
                scene.addItem(group)
                scene.groups[gid] = group
                scene.used_group_ids.add(gid)
            for nid, pos in self.positions.items():
                if nid in scene.nodes:
                    scene.nodes[nid].setPos(pos)
            for gid, data in self.memberships.items():
                group = scene.groups.get(gid)
                if group is None:
                    continue
                children, subgroups, parent, pos, rect = data
                if gid in self.groups:
                    group.child_node_ids, group.child_group_ids = set(children), set(subgroups)
                else:
                    group.child_node_ids.update(children & self.nodes.keys())
                    group.child_group_ids.update(subgroups & self.groups.keys())
                group.parent_group_id = parent
                group.setPos(pos)
                group._manual_rect = QRectF(rect) if rect is not None else None
            for a, ap, b, bp, params in self.edges:
                def pick(pairs, name):
                    return next((port for label, port in pairs if label == name), None)
                start = pick(scene.nodes[a].outputs, ap)
                end = pick(scene.nodes[b].inputs, bp)
                if start is None or end is None:
                    continue
                edge = ui.EdgeItem(start, end)
                edge.params = copy.deepcopy(params)
                scene.addItem(edge)
                scene.edges.append(edge)
                start.edges.append(edge)
                end.edges.append(edge)
            for cid in self.card_ids:
                scene.pending_card_deletions.pop(cid, None)
            refresh(scene)
        self.applied = False


class CanvasHistory:
    def __init__(self, scene):
        self.scene = scene
        self.stacks = {}
        self.depth = 0
        self.switching = 0

    @contextmanager
    def suspend(self):
        self.depth += 1
        try:
            yield
        finally:
            self.depth -= 1

    def stack(self, name=None):
        name = name or self.scene.active_workflow_name
        if name not in self.stacks:
            stack = QUndoStack(self.scene)
            stack.setUndoLimit(100)
            self.stacks[name] = stack
        return self.stacks[name]

    def snapshot(self):
        scene = self.scene
        return (dict(scene.nodes), [(e, edge_data(e)) for e in scene.edges], dict(scene.groups),
                {nid: QPointF(node.pos()) for nid, node in scene.nodes.items()},
                {gid: group_data(group) for gid, group in scene.groups.items()},
                dict(scene.pending_card_deletions))

    @contextmanager
    def operation(self, label):
        if self.depth or self.switching or self.scene.engine_locked:
            yield
            return
        before = self.snapshot()
        with self.suspend():
            yield
        command = EditCommand(self, before, label)
        if command.changed():
            if command.nodes:
                try:
                    command._backup_resources()
                except OSError as exc:
                    command.undo()
                    QMessageBox.warning(None, '删除已取消', f'无法备份卡片资源，已恢复卡片。\n{exc}')
                    return
            self.stack().push(command)

    def undo(self):
        if self.depth or self.switching or self.scene.engine_locked:
            return False
        stack = self.stack()
        if not stack.canUndo():
            return False
        command = stack.command(stack.index() - 1)
        try:
            command.prepare()
        except (OSError, ValueError) as exc:
            QMessageBox.warning(None, '无法撤销', str(exc))
            return False
        stack.undo()
        if callable(getattr(command, 'can_redo', None)) and command.can_redo():
            command._af_redo_revision = self._revision()
        return True

    def _revision(self):
        # Some edits bypass QUndoStack. Keep only a digest, not a second copy of
        # the workflow, and compare it before replaying any command.
        try:
            data = json.dumps(self.scene.serialize(), ensure_ascii=False, sort_keys=True)
            return hashlib.sha256(data.encode('utf-8')).digest()
        except (TypeError, ValueError, RuntimeError):
            return None

    def can_redo(self):
        if self.depth or self.switching or self.scene.engine_locked:
            return False
        stack = self.stacks.get(self.scene.active_workflow_name)
        if stack is None or not stack.canRedo():
            return False
        command = stack.command(stack.index())
        expected = getattr(command, '_af_redo_revision', None)
        return expected is not None and command.can_redo() and expected == self._revision()

    def redo(self):
        if not self.can_redo():
            return False
        self.stack().redo()
        return True

    def clear(self, name=None):
        stack = self.stacks.pop(name or self.scene.active_workflow_name, None)
        if stack is not None:
            stack.clear()
            stack.deleteLater()

    def reserved_ids(self):
        stack = self.stacks.get(self.scene.active_workflow_name)
        if stack is None:
            return set()
        return {cid for i in range(stack.count()) for cid in stack.command(i).card_ids}


def history(scene):
    if not hasattr(scene, '_af_history'):
        scene._af_history = CanvasHistory(scene)
    return scene._af_history


def install_editor():
    from mainapp import ui
    from mainapp.qml_canvas import quick_view as quick
    if getattr(ui.GraphScene, '_af_canvas_undo', False):
        return

    def wrap_operation(cls, name, label, scene_of):
        original = getattr(cls, name)
        def wrapped(self, *args, **kwargs):
            with history(scene_of(self)).operation(label):
                return original(self, *args, **kwargs)
        setattr(cls, name, wrapped)

    for name in ('remove_selected', 'delete_edge', 'delete_group_cascade'):
        wrap_operation(ui.GraphScene, name, '删除', lambda scene: scene)
    wrap_operation(quick.QuickGraphView, '_delete_selection', '删除', lambda view: view._scene)
    wrap_operation(quick.QuickGraphView, '_nudge_selection', '移动', lambda view: view._scene)

    for begin, end in (('_begin_node_drag', '_end_node_drag'), ('_begin_group_drag', '_end_group_drag')):
        def install_drag(begin, end):
            start, finish = getattr(quick.QuickGraphView, begin), getattr(quick.QuickGraphView, end)
            attribute = '_af_undo' + begin
            def begin_drag(self, *args, **kwargs):
                hub = history(self._scene)
                setattr(self, attribute, None if hub.depth or self._scene.engine_locked else hub.snapshot())
                return start(self, *args, **kwargs)
            def end_drag(self, *args, **kwargs):
                hub = history(self._scene)
                before = getattr(self, attribute, None)
                setattr(self, attribute, None)
                with hub.suspend():
                    result = finish(self, *args, **kwargs)
                # shortcut: drag-to-merge is a structural edit; add merge commands when merge undo is needed.
                if before is not None and set(before[0]) == set(self._scene.nodes):
                    command = EditCommand(hub, before, '移动')
                    if command.changed():
                        hub.stack().push(command)
                return result
            setattr(quick.QuickGraphView, begin, begin_drag)
            setattr(quick.QuickGraphView, end, end_drag)
        install_drag(begin, end)

    original_key = quick.QuickGraphView.keyPressEvent
    def key(self, event):
        redo = event.matches(QKeySequence.Redo)
        if redo or event.matches(QKeySequence.Undo):
            from mainapp.script_engine.hotkeys import hotkeys_enabled
            if hotkeys_enabled():
                hub = history(self._scene)
                hub.redo() if redo else hub.undo()
                event.accept()
                return
        return original_key(self, event)
    quick.QuickGraphView.keyPressEvent = key
    original_action = quick.QuickGraphView._key_action
    def action(self, name):
        if str(name).lower() in ('redo', 'ctrl_y'):
            return history(self._scene).redo()
        if str(name).lower() in ('undo', 'ctrl_z'):
            return history(self._scene).undo()
        return original_action(self, name)
    quick.QuickGraphView._key_action = action

    generate = ui.GraphScene.generate_card_id
    def generate_id(self):
        reserved = history(self).reserved_ids() - self.used_card_ids
        self.used_card_ids.update(reserved)
        try:
            return generate(self)
        finally:
            self.used_card_ids.difference_update(reserved)
    ui.GraphScene.generate_card_id = generate_id

    clear = ui.GraphScene.clear_graph
    def clear_graph(self):
        hub = history(self)
        if not hub.switching and not hub.depth:
            hub.clear()
        with hub.suspend():
            return clear(self)
    ui.GraphScene.clear_graph = clear_graph

    edit = ui.MainWindow.edit_script
    def edit_script(self, name):
        hub = history(self.scene)
        same = name == self.active_script
        hub.switching += 1
        try:
            result = edit(self, name)
            if same:
                hub.clear(name)
            return result
        finally:
            hub.switching -= 1
    ui.MainWindow.edit_script = edit_script

    for name in ('_discard_script_changes', '_remove_script_item'):
        def install_clear(name):
            original = getattr(ui.MainWindow, name)
            def cleared(self, workflow, *args, **kwargs):
                history(self.scene).clear(workflow)
                return original(self, workflow, *args, **kwargs)
            setattr(ui.MainWindow, name, cleared)
        install_clear(name)
    ui.GraphScene._af_canvas_undo = True
