"""Compile the minimal, typical and bad configuration from each XM card profile."""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
import sys
import tempfile
from contextlib import chdir

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'reports' / 'snippets.json'


def context(kind, params, invalid):
    """Keep the sample intact, supplying only the nodes needed for its ports."""
    from scenarios import data, edge, graph, ocr

    name = '片段验证_' + kind
    if kind == '启停':
        fixture = graph(name, [('延迟', {'时长': 0})], [])
        fixture['nodes'][0]['params'] = params
        return fixture, 1

    card = kind, params
    if kind in ("调用","返回"):
        from scenarios import demo_module
        fixture = graph(name,[card],[])
        if kind=="调用":
            fixture["settings"] = dict(modules=[demo_module()])
        elif params.get("result"):
            fixture["settings"] = dict(contract=dict(results=["完成"],outputs=[dict(name="count",type="integer")]))
        return fixture,2
    if kind=="场景":
        fixture = graph(name, [card], [])
        fixture["settings"]["scenes"] = [dict(scene_id=key,name=key,revision=1,
            recognizers=[dict(type="颜色",params=dict(坐标="40,50",颜色="#12AB34"))])
            for key in ("network","reward")]
        return fixture,2
    producer = ocr('', 操作模式='提取文字', 参数传出=True, 传输结果文本=True)
    if kind == '中转':
        consumer = ('键盘', {'按键类型': '输入文本', '使用传入参数': True})
        return graph(name, [producer, card, consumer],
                     [edge(2, '正则', 4), data(2, 3), data(3, 4)]), 3

    if not invalid and params.get('使用传入参数'):
        if kind == '延迟':
            converter = ('中转', {'传入参数类型': '文本', '数据处理方式': '时间转换', '时间规则': '倒计时'})
            return graph(name, [producer, converter, card],
                         [edge(2, '正则', 4), data(2, 3), data(3, 4)]), 4
        if kind == '鼠标':
            producer = ocr(参数传出=True, 传输范围中心=True)
        if kind == 'OCR':
            producer = ocr(参数传出=True, 传输识别范围=True)
        return graph(name, [producer, card], [edge(2, '正则', 3), data(2, 3)]), 3
    return graph(name, [card], []), 2


def verify(kind, example, config):
    from mainapp.script_engine.compiler import compile_workflow
    from mainapp.script_engine.errors import GraphCompileError

    invalid = example == 'invalid'
    params = config['params'] if invalid else config
    snapshot, card_id = context(kind, params, invalid)
    canonical = json.dumps(snapshot, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(',', ':'))
    actual = next(n for n in snapshot['nodes'] if n['id'] == card_id)
    if actual['params'] != params or actual['type'] != kind:
        raise ValueError(f'{kind} {example} 的待检片段被改变')
    try:
        plan = compile_workflow(snapshot, '片段验证_' + kind, '')
        compiled = True
        issues = plan.warnings
    except GraphCompileError as error:
        compiled = False
        issues = error.issues

    # "ok" describes the compiler verdict, not the viability of real actions.
    result = {'ok': compiled, 'compiled': compiled, 'issues': [asdict(i) for i in issues],
              'graph_sha256': hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
              'target_node': card_id, 'context': [n['type'] for n in snapshot['nodes']],
              'scope': '仅编译图结构、端口及编译器支持的参数约束，未运行或检查外部资源。'}
    if invalid:
        result.update(reason=config['reason'],
                      interpretation=('编译器接受，仍须按字段规则、界面或运行前检查排除。' if compiled else '编译器拒绝。'))
    return result


def main():
    parser = argparse.ArgumentParser(description='在独立合成图中复验卡片参数片段，仅编译。')
    parser.add_argument('--check', action='store_true', help='比较现存报告，不写文件')
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(ROOT / 'tools'), str(ROOT.parent / 'XM源码')]
    from catalog import PROFILES
    with tempfile.TemporaryDirectory(prefix='af-snippets-') as directory, chdir(directory):
        from mainapp.script_engine.models import NODE_SPECS
        if set(PROFILES) != set(NODE_SPECS):
            raise ValueError('未覆盖的类型或过期类型 ' + repr(set(PROFILES) ^ set(NODE_SPECS)))
        report = {name: {ex: verify(name, ex, profile['examples'][ex])
                         for ex in ('minimal', 'typical', 'invalid')} for name, profile in PROFILES.items()}
    failed = [(name, ex, row['issues']) for name, tests in report.items() for ex, row in tests.items()
              if ex != 'invalid' and (not row['ok'] or row['issues'])]
    if failed:
        raise ValueError(f'正例出现编译错误或告警 {failed}')
    if args.check:
        if json.loads(REPORT.read_text(encoding='utf-8')) != report:
            raise ValueError('片段验证报告已过期')
    else:
        REPORT.parent.mkdir(exist_ok=True)
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
                          encoding='utf-8', newline='\n')
    rejected = [name for name, tests in report.items() if not tests['invalid']['compiled']]
    print(f'{len(report)*2} 份正例编译通过，无告警。{len(report)} 份反例中，编译器拒绝了 {len(rejected)} 份。')
    print('编译拒绝的卡片有 ' + '、'.join(rejected))


if __name__ == '__main__':
    main()
