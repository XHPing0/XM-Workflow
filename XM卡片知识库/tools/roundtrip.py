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
    ensure(saved.get('settings')==graph.get('settings'), f"{title} 工作流设置丢失")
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
    if graph["settings"].get("triggers"):
        restored = ui.GraphScene()
        restored.active_workflow_name = title
        restored.deserialize(deepcopy(saved))
        copy = restored.serialize()
        ensure(copy["settings"]==graph["settings"],"整图重载后触发器和场景必须完整")
        ensure("triggers" not in after["settings"],"局部粘贴不能安装全局触发器")
        ensure(not compile_workflow(copy,title,'').warnings,"重载后触发依赖应可解析")
        notes.append("整图保留触发器、场景和处理器。仅粘贴卡片不安装原图监听。")
    if graph["settings"].get("watchdog"):
        restored = ui.GraphScene()
        restored.active_workflow_name = title
        restored.deserialize(deepcopy(saved))
        ensure(restored.serialize()["settings"]==graph["settings"],"整图重载后监护设置必须完整")
        ensure("watchdog" not in after["settings"],"粘贴卡片不能安装运行监护策略")
        notes.append("重载保留根监护策略，局部复制不启用监护。")
    if any(n["type"]=="场景" for n in graph["nodes"]):
        ensure(after["settings"]["scenes"]==graph["settings"]["scenes"], "跨图粘贴场景必须完整")
        node = source.nodes[2]
        node.params["candidates"].reverse()
        source.workflow_settings["scenes"][0]["name"] = "重命名后"
        node.build_ports()
        source.deserialize(source.serialize())
        ensure(links(source.serialize())==links(graph),"场景改名或排序导致连线变更")
        ensure(node.params["candidates"][0]["branch_id"]=="b_reward","未重排场景")
        notes.append("复制本图场景、重排候选及改名后核对内部连线。")
    return {'file': filename, 'title': title, 'ok': True, 'nodes': len(indices), 'edges': len(graph['edges']),
            'scene_reload': True, 'memory_clipboard': True, 'recompiled': True, 'notes': notes}


def check_member_links(ui):
    from unittest.mock import patch
    from scenarios import graph, edge, data
    from mainapp.script_engine.compiler import compile_workflow
    from PySide6.QtWidgets import QMessageBox
    direction = {"侦测模式": "方向侦测", "侦测类型": "颜色", "识别范围": "10,20,200,100",
                 "目标条件": {"色值": "#FF0000"}, "判定方向": "向右", "最小位移px": 0,
                 "确认帧数": 1, "输出中心坐标": True, "超时模式": "限时", "超时秒数": 1}
    group = ("组合", {"成员": ["变化", "颜色"], "成员ID": ["D001", "C210"],
                     "operator": "at_least", "min_hits": 2, "negate": [False, True], "confirm_frames": 3,
                     "成员批注": ["目标", "颜色"], "成员设置": [direction, {"坐标": "1,2", "颜色": "#FF0000"}]})
    name = "组合重排"
    source = graph(name, [group, ("鼠标", {"使用传入参数": True})],
                   [edge(2, "正则", 3), data(2, 3, "#1 参数")])
    scene = ui.GraphScene()
    scene.active_workflow_name = name
    scene.deserialize(source)
    dialog = ui.CompositeNodeSettingsDialog(node_item=scene.nodes[2])
    dialog.listw.setCurrentRow(0)
    with patch.object(QMessageBox, "warning", return_value=QMessageBox.Ok) as warning:
        dialog._on_del()
        ensure(warning.called and len(dialog._titles) == 2, "带参数线的成员不可静默删除")
    dialog._on_move(1)
    ensure(scene.nodes[2].params["成员ID"][0] == "D001", "预览不改原成员")
    with patch.object(ui, "_trigger_global_save"):
        dialog._on_apply()
    saved = scene.serialize()
    ensure(scene.nodes[2].params["成员ID"][1] == "D001", "重排后成员编号丢失")
    ensure(scene.nodes[2].params["成员批注"][1] == "目标", "重排后批注丢失")
    ensure(scene.nodes[2].params["negate"] == [True, False], "取反未随成员移动")
    ensure(scene.nodes[2].params["confirm_frames"] == 3, "确认帧数丢失")
    ensure(any(e["from"]["port"] == "#2 参数" for e in saved["edges"]), "组合参数线未随成员移动")
    ensure(not compile_workflow(saved, name, "").warnings, "重排后编译异常")
    dialog.close()


def check_post_wait(ui):
    from unittest.mock import patch
    from PySide6.QtWidgets import QMessageBox
    from mainapp.zujian.post_wait import PostWait
    from mainapp.script_engine.compiler import compile_workflow
    from scenarios import graph, edge
    source = graph("后置等待", [("键盘", {"按键":"A","post_wait":{"region":[0,0,80,60]}}),
                                 ("延迟",{"时长":5})], [edge(2,"超时",3)])
    scene = ui.GraphScene()
    scene.active_workflow_name = "后置等待"
    scene.deserialize(source)
    node = scene.nodes[2]
    ensure("超时" in dict(node.outputs), "动作后等待的动态端口未加载")
    control = PostWait(None)
    control.load(node)
    control.pending = None
    with patch.object(QMessageBox, "warning", return_value=QMessageBox.Ok):
        ensure(not control.save(node), "不应删除占用中的等待端口")
    scene.deserialize(scene.serialize())
    ensure(len(scene.edges) == 2, "重载后等待分支丢失")
    ensure(not compile_workflow(scene.serialize(), "后置等待", "").warnings, "后置等待编译失败")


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
            check_member_links(ui)
            check_post_wait(ui)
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
