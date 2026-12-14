"""Run in a separate process. Verify generated graphs in offscreen XM scenes."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'reports' / 'roundtrip.json'


def ensure(condition, reason):
    if not condition:
        raise AssertionError(reason)


def links(graph, ids=None, remap_terms=False):
    """Map graph endpoints to card indices or pasted node IDs."""
    result = deepcopy(graph['edges'])
    for edge in result:
        params = edge.setdefault('params', {})
        if ids is None:
            continue
        for end in ('from', 'to'):
            edge[end]['node'] = ids[edge[end]['node']]
        term = params.get('循环设置', {}).get('终止', {})
        if remap_terms and term.get('节点'):
            term['节点'] = str(ids[int(term['节点'])])
    return result


def compare_nodes(src, dst, pasted, notes):
    ensure(len(dst) == len(src), '卡片数变化')
    ensure(len({n['card_id'] for n in dst}) == len(src), '卡片 ID 冲突')
    for before, after in zip(src, dst):
        for attr in ('type', 'x', 'y', 'annotation'):
            ensure(before[attr] == after[attr], (attr, before, after))
        for key, value in before['params'].items():
            observed = after['params'][key]
            if pasted and key == '成员ID':
                ensure(len(observed) == len(set(observed)) == len(value) and all(observed), '成员 ID 异常')
                notes.append('粘贴时重新分配成员 ID，核对数量与唯一性。')
                continue
            if pasted and key == '图片列表':
                # There is deliberately no template in the temporary folder.
                value = [dict(image, saved_path='') for image in value]
                notes.append('占位模板文件不存在，XM 粘贴时清除 saved_path。实际使用前需要重新选择模板。')
            ensure(observed == value, (before['type'], key, value, observed))


def check(ui, title, graph, filename):
    from mainapp.script_engine.compiler import compile_workflow

    notes = []
    source = ui.GraphScene()
    source.active_workflow_name = title
    source.deserialize(deepcopy(graph))
    saved = source.serialize()
    compare_nodes(graph['nodes'], saved['nodes'], False, notes)
    ensure(links(saved) == links(graph), f'{title} 保存后连线或边参数变化')
    ensure(not compile_workflow(saved, title, '').warnings, f'{title} 保存后编译告警')

    # Work only with strings in process memory. No copy/paste UI commands.
    text = source.build_card_clipboard(list(source.nodes.values()))
    data = json.loads(text)
    indices = {n['id']: i for i, n in enumerate(graph['nodes'])}
    ensure(data['af_card_clipboard'] == 1, '卡片协议版本变化')
    ensure([c['source_node_id'] for c in data['cards']] == list(indices), '源节点标识错误')
    ensure(data['edges'] == links(graph, indices), '剪贴板边应使用从 0 起算的卡片下标')

    target = ui.GraphScene()
    target.active_workflow_name = '验证副本'
    target.next_id = 100
    created = target.paste_card_clipboard(text, ui.QPointF(0, 0))
    ensure(len(created) == len(indices), '粘贴时有卡片丢失')
    after = target.serialize()
    compare_nodes(graph['nodes'], after['nodes'], True, notes)
    ids = {before: after['nodes'][i]['id'] for before, i in indices.items()}
    ensure(set(indices).isdisjoint(ids.values()), '未覆盖节点 ID 重新分配')
    ensure(links(after) == links(graph, ids, remap_terms=True), '粘贴后端口、连线或循环终止目标错误')
    if any(e.get('params', {}).get('循环设置', {}).get('终止', {}).get('节点') for e in graph['edges']):
        notes.append('循环终止节点已重映射到新的节点 ID。')
    ensure(not compile_workflow(after, target.active_workflow_name, '').warnings, f'{title} 粘贴后编译告警')
    return {'file': filename, 'title': title, 'ok': True, 'nodes': len(indices), 'edges': len(graph['edges']),
            'scene_reload': True, 'memory_clipboard': True, 'recompiled': True, 'notes': notes}


def main():
    parser = argparse.ArgumentParser(description='离屏核对 XM 场景及卡片剪贴板，仅读取合成样例。')
    parser.add_argument('--check', action='store_true', help='与已保存的报告比较，不写入知识库')
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / 'tools'))
    import probe
    from scenarios import catalog

    # Reuse the panel probe's path and service isolation. Only the report is writable.
    original = Path.cwd()
    report = []
    with tempfile.TemporaryDirectory(prefix='af-roundtrip-') as scratch:
        try:
            tmp = Path(scratch).resolve()
            probe.REPORT = tmp / 'no-output' if args.check else REPORT
            app, ui, _ = probe.isolate(tmp)
            from PySide6.QtGui import QGuiApplication
            from PySide6.QtWidgets import QApplication
            QGuiApplication.clipboard = QApplication.clipboard = staticmethod(probe.forbidden)
            for i, (example, _) in enumerate(catalog(), 1):
                title = example['title']
                filename = f'examples/{i:02}-{title}.json'
                stored = json.loads((ROOT / filename).read_text(encoding='utf-8'))
                # Never load user-edited paths or arbitrary saved workflow data.
                ensure(stored['graph'] == example['graph'], f'样例图与合成数据不一致 {filename}')
                report.append(check(ui, title, example['graph'], filename))
        finally:
            os.chdir(original)
    if args.check:
        ensure(json.loads(REPORT.read_text(encoding='utf-8')) == report, '请更新往返测试报告')
    else:
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(report)} 份样例全部通过离屏场景重载、内存剪贴板往返和两次重新编译。')


if __name__ == '__main__':
    main()
