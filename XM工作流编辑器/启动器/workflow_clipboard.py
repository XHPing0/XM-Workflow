"""Card connections and whole-workflow clipboard support for the offline editor."""
import copy
import json
import os
from pathlib import Path
import shutil

WORKFLOW_MIME = 'application/x-af-workflow'


def _notice(scene, text):
    for view in scene.views():
        if hasattr(view, 'show_toast'):
            view.show_toast(text, duration=4000)
            return
    from PySide6.QtWidgets import QMessageBox
    QMessageBox.warning(None, '复制粘贴', text)


def _workflow_payload():
    from PySide6.QtWidgets import QApplication
    mime = QApplication.clipboard().mimeData()
    if mime is None or not mime.hasFormat(WORKFLOW_MIME):
        return None
    try:
        data = json.loads(bytes(mime.data(WORKFLOW_MIME)).decode('utf-8'))
        name = data['name']
        if (data.get('af_workflow_clipboard') != 1 or not isinstance(name, str)
                or not name.strip() or name in ('.', '..')
                or any(c in name for c in '<>:"/\\|?*')
                or name.endswith((' ', '.'))):
            return None
        graph = data['graph']
        if not isinstance(graph, dict):
            return None
        for key in ('nodes', 'edges', 'groups'):
            if not isinstance(graph.get(key, []), list) or not all(isinstance(i, dict) for i in graph.get(key, [])):
                return None
        if not isinstance(data['files'], list) or not all(isinstance(p, str) for p in data['files']):
            return None
        return data
    except (ValueError, KeyError, TypeError, UnicodeError):
        return None


def copy_workflow(library, name):
    from PySide6.QtCore import QMimeData
    from PySide6.QtWidgets import QApplication
    main = library.main
    if name == main.active_script:
        graph = main.scene.serialize(workflow_name=name)
        graph['settings'] = {**main.scripts.get(name, {}).get('settings', {}),
                             **graph.get('settings', {})}
    else:
        main._load_workflow_from_disk_if_needed(name)
        graph = main.scripts.get(name)
        if not isinstance(graph, dict):
            raise ValueError('无法读取源工作流')
    source = Path(main._script_dir(name)).resolve()
    files = []
    if source.is_dir():
        def walk_error(error):
            raise error
        for directory, _, names in os.walk(source, onerror=walk_error):
            for filename in names:
                path = Path(directory) / filename
                if path.parent == source and (path.suffix.lower() == '.af' or path.name == 'workflow.json'):
                    continue
                files.append(str(path.relative_to(source)))
    payload = {'af_workflow_clipboard': 1, 'name': name, 'graph': graph,
               'source': str(source), 'source_existed': source.is_dir(), 'files': files}
    mime = QMimeData()
    mime.setData(WORKFLOW_MIME, json.dumps(payload, ensure_ascii=False).encode('utf-8'))
    QApplication.clipboard().setMimeData(mime)
    main.status.showMessage(f'已复制工作流：{name}', 2500)


def _relocate(value, source, destination):
    """Only relocate paths inside this workflow, never arbitrary matching text."""
    if isinstance(value, dict):
        return {key: _relocate(item, source, destination) for key, item in value.items()}
    if isinstance(value, list):
        return [_relocate(item, source, destination) for item in value]
    if isinstance(value, str) and os.path.isabs(value):
        try:
            relative = Path(value).resolve().relative_to(source)
        except ValueError:
            return value
        if not Path(value).exists():
            raise FileNotFoundError(f'源资源不存在：{value}')
        return str(destination / relative)
    return value


def paste_workflow(library):
    from mainapp.ui import MainWindow
    payload = _workflow_payload()
    if payload is None:
        raise ValueError('剪贴板中没有有效工作流')
    main = library.main
    source = Path(main._script_dir(payload['name'])).resolve()
    if os.path.normcase(str(source)) != os.path.normcase(payload.get('source', '')):
        raise ValueError('源工作流目录已改变，请重新复制')
    if payload.get('source_existed') and not source.is_dir():
        raise FileNotFoundError('源工作流目录已删除，请重新复制')
    for filename in payload['files']:
        path = (source / filename).resolve()
        if not path.is_relative_to(source) or not path.is_file():
            raise FileNotFoundError(f'源资源不存在或路径无效：{filename}')
    names = library._top_level_workflow_names() | set(main._disk_script_names()) | set(main.scripts)
    base = payload['name'] + '副本'
    name, suffix = base, 2
    while name in names or os.path.lexists(main._script_dir(name)):
        name, suffix = f'{base}{suffix}', suffix + 1
    destination = Path(main._script_dir(name)).resolve()
    graph = _relocate(payload['graph'], source, destination)
    from uuid import uuid4
    graph.setdefault("settings",{})["workflow_id"] = "wf_"+uuid4().hex
    for item in graph.get('nodes', []) + graph.get('groups', []):
        item['workflow'] = name
    raw = MainWindow.encode_workflow(graph, encrypt=True)
    # Exclusive creation is essential: the legacy copy helper deletes its destination.
    destination.mkdir()
    try:
        if source.is_dir():
            def ignore(directory, names):
                return [n for n in names if Path(directory) == source
                        and (n.lower().endswith('.af') or n == 'workflow.json')]
            shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)
        (destination / f'{name}.af').write_bytes(raw)
    except BaseException:
        shutil.rmtree(destination)
        raise
    main.scripts[name] = graph
    main._mark_clean(name)
    main._remember_script_signature(name)
    library.add_workflow_with_name(name)
    main.status.showMessage(f'已粘贴工作流：{name}', 4000)
    return name


def install_editor():
    from PySide6.QtWidgets import QMenu, QMessageBox
    from mainapp import ui
    if getattr(ui.GraphScene, '_af_workflow_clipboard', False):
        return
    original_build = ui.GraphScene.build_card_clipboard
    original_paste = ui.GraphScene.paste_card_clipboard

    def build(self, nodes):
        nodes = [n for n in nodes or [] if str(getattr(getattr(n, 'spec', None), 'name', '') or '').strip()]
        text = original_build(self, nodes)
        if not text:
            return text
        data = json.loads(text)
        indices = {node.node_id: index for index, node in enumerate(nodes)}
        for card, node in zip(data['cards'], nodes):
            card['source_node_id'] = node.node_id
        data['edges'] = []
        for edge in self.edges:
            start, end = edge.start_port, edge.end_port
            if start.node.node_id in indices and end.node.node_id in indices:
                data['edges'].append({'from': {'node': indices[start.node.node_id], 'port': start.name},
                                      'to': {'node': indices[end.node.node_id], 'port': end.name},
                                      'params': copy.deepcopy(edge.params)})
        return json.dumps(data, ensure_ascii=False)

    def paste(self, text, pos):
        try:
            data = json.loads(text)
        except (ValueError, TypeError):
            return []
        if not isinstance(data, dict) or not data.get('edges'):
            return original_paste(self, text, pos)
        if data.get('af_card_clipboard') != 1 or not isinstance(data.get('cards'), list):
            return []
        if not isinstance(data['edges'], list):
            _notice(self, '剪贴板连线数据无效')
            return []
        pos = ui.QPointF(pos) if pos is not None else ui.QPointF()
        created, mapping = [], {}
        for index, card in enumerate(data['cards']):
            nodes = original_paste(self, json.dumps({'af_card_clipboard': 1, 'cards': [card]}), pos)
            if nodes:
                mapping[index] = nodes[0]
                # add_node may move overlapping cards; a copied layout must stay intact.
                try:
                    dx, dy = float(card.get('dx', 0) or 0), float(card.get('dy', 0) or 0)
                except (ValueError, TypeError):
                    dx = dy = 0
                nodes[0].setPos(pos.x() + dx, pos.y() + dy)
                created.extend(nodes)
        failed = 0
        missing_terms = 0
        node_ids = {str(data['cards'][i].get('source_node_id')): str(node.node_id)
                    for i, node in mapping.items() if 'source_node_id' in data['cards'][i]}
        def remap_term(params):
            nonlocal missing_terms
            config = params.get('循环设置')
            term = config.get('终止') if isinstance(config, dict) else None
            if isinstance(term, dict) and term.get('节点'):
                new_id = node_ids.get(str(term['节点']))
                if new_id:
                    term['节点'] = new_id
                else:
                    if term.get('启用'):
                        missing_terms += 1
                    term.update({'启用': False, '节点': '', '名称': ''})
        for node in created:
            remap_term(node.params)
            for opts in (node.params,node.params.get("post_wait")):
                if isinstance(opts,dict) and type(opts.get("target_node")) is int:
                    opts["target_node"] = int(node_ids.get(str(opts["target_node"]),0))
        def pick(ports, name):
            exact = next((p for n, p in ports if n == name), None)
            return exact or next((p for n, p in ports if ui._xd787(n) == ui._xd787(name)), None)
        for saved in data['edges']:
            edge = None
            try:
                start, end = saved['from'], saved['to']
                if type(start['node']) is not int or type(end['node']) is not int:
                    raise ValueError('无效端点')
                fp = pick(mapping[start['node']].outputs, start['port'])
                tp = pick(mapping[end['node']].inputs, end['port'])
                if fp is None or tp is None or any(e.start_port is fp and e.end_port is tp for e in self.edges):
                    raise ValueError('无效或重复端口')
                if not self._can_connect_ports(fp, tp)[0]:
                    raise ValueError('端口类型不匹配')
                params = saved.get('params', {})
                if not isinstance(params, dict):
                    raise ValueError('无效连线参数')
                edge = ui.EdgeItem(fp, tp)
                edge.params = copy.deepcopy(params)
                remap_term(edge.params)
                self.addItem(edge)
                edge.update_path()
                self.edges.append(edge)
                fp.edges.append(edge)
                tp.edges.append(edge)
                for port in (fp, tp):
                    port.recalc_return_connection()
                    port.recalc_connection_state()
                tp.node.refresh_loop_param_label()
            except Exception:
                if edge is not None:
                    self.delete_edge(edge)
                failed += 1
        self.recompute_branch_codes()
        if self._dirty_callback and created:
            self._dirty_callback()
        if failed or missing_terms:
            message = '；'.join(part for part in (
                f'{failed} 条无效连线未恢复' if failed else '',
                f'{missing_terms} 个循环终止目标未复制，已停用对应终止条件' if missing_terms else '') if part)
            ui.QTimer.singleShot(0, lambda: _notice(self, '已粘贴卡片：' + message))
        return created

    def tree_context(self, pos):
        item = self.tree.itemAt(pos)
        root = item
        while root is not None and root.parent() is not None:
            root = root.parent()
        menu = QMenu(self)
        menu.setWindowFlags(menu.windowFlags() | ui.Qt.NoDropShadowWindowHint)
        def guarded(action):
            try:
                action()
            except Exception as error:
                QMessageBox.warning(self, '复制粘贴失败', str(error))
        if root is not None:
            menu.addAction('复制工作流', lambda: guarded(lambda: copy_workflow(self, root.text(0))))
        action = menu.addAction('粘贴工作流', lambda: guarded(lambda: paste_workflow(self)))
        action.setEnabled(_workflow_payload() is not None)
        if root is not None:
            menu.addSeparator()
            for label, callback in (
                (ui.L('ui_rename'), lambda: self.rename_script(root)),
                (ui.L('ui_delete_script'), lambda: self.delete_selected_or_one(root)),
                (ui.L('ui_move_up'), lambda: self.move_top_level(root, -1)),
                (ui.L('ui_move_down'), lambda: self.move_top_level(root, 1)),
            ):
                menu.addAction(label, callback)
            menu.addSeparator()
            menu.addAction(ui.L('btn_pack_exe'), lambda: self._pack_script_to_exe(root.text(0)))
        menu.exec(self.tree.mapToGlobal(pos))

    ui.GraphScene.build_card_clipboard = build
    ui.GraphScene.paste_card_clipboard = paste
    ui.GraphScene._af_workflow_clipboard = True
    ui.WorkflowLibraryWidget.on_tree_context = tree_context
