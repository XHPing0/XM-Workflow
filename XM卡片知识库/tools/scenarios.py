r"""Create XM 2.0.0 reference graphs after real compilation and simulated service checks.

run: ..\yolo\compile_env\python\python.exe -X utf8 -I -B tools/scenarios.py [--check]
No workflow is read from disk or sent to the editor. No hardware services are created.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile
from collections import Counter
from contextlib import chdir
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / 'XM源码'
ENGINE = 'XM源码/mainapp/script_engine/'
RECT = '100,120,160,40'
NOTE = '验证限于原编译器和模拟会话。识别输入为合成数据，键鼠只记录请求，未采集屏幕、校验实物资源或向目标程序发送输入。'


def function_ref(path, function):
    lines = (ROOT.parent / ENGINE / path).read_text(encoding="utf-8-sig").splitlines()
    line = next(n for n, text in enumerate(lines, 1) if text.strip().startswith(f"def {function}("))
    return f"{path}:{line}"


def edge(a, output, b, entry='入口', params=None):
    return {'from': {'node': a, 'port': output}, 'to': {'node': b, 'port': entry}, 'params': params or {}}


def data(a, b, output='参数', entry='参数'):
    return edge(a, output, b, entry)


def loop(node_id, port, count, term=None):
    cfg = {'方式': '次数', '值': count, '强制': False,
           '终止': {'启用': term is not None, '节点': str(term) if term else '', '名称': 'OCR' if term else ''}}
    return edge(node_id, port, node_id, '循环', {'循环设置': cfg})


def key(name):
    return '键盘', {'按键类型': '单一按键', '执行方式': '单击', '按键': name}


def ocr(text='就绪', **params):
    return 'OCR', {'识别范围': RECT, '操作模式': '判断结果', '判断模式': '包含', '识别文本': text, **params}


def group(kind, *members):
    return kind, {'成员': [m[0] for m in members], '成员设置': [m[1] for m in members],
                  '成员ID': [f'M{i+1:03}' for i in range(len(members))]}


def graph(title, members, links, positions=None):
    cards = [('启停', {'启停控制': '直接启动'}), *members]
    nodes = []
    for i, (kind, params) in enumerate(cards, start=1):
        x, y = (positions or {}).get(i, ((i-1)*380, 0))
        nodes.append({'id': i, 'type': kind, 'card_id': f'C{i:03}', 'workflow': title,
                      'params': params, 'x': x, 'y': y, 'annotation': ''})
    return {'nodes': nodes, 'edges': [edge(1, '启动', 2), *links], 'groups': [], 'settings': {}}


def case(label, values, actions, **checks):
    """Values indexed by internal node ID. Lists simulate successive OCR calls."""
    return {'case': label, 'inputs': values, 'expected_actions': actions, **checks}


def demo_module():
    module = graph("整理背包",[("返回",dict(result="完成",values={"count":{"var":"n"}}))],[])
    module["settings"] = dict(workflow_id="bag",contract=dict(inputs=[dict(name="n",type="integer",default=1)],
        outputs=[dict(name="count",type="integer")],results=["完成"]))
    return dict(name="整理背包",graph=module)


def catalog():
    extract = ocr('', 操作模式='提取文字', 参数传出=True, 传输结果文本=True)
    mouse = '鼠标', {'执行方式': '单击', '按键': '左键', '使用传入参数': True}
    color = '颜色', {'取色模式': '单点取色', '坐标': '180,140', '颜色': '#12AB34',
                   'R容差': 4, 'G容差': 4, 'B容差': 4}
    relay_links = [edge(2, '正则', 4), data(2, 3), data(3, 4)]
    relay_pos = {3: (760, 300)}
    number = '中转', {'传入参数类型': '数值', '数据处理方式': '算式计算', '计算算式': '(x+10)/2'}
    delay = '延迟', {'延迟模式': '固定延迟', '时长': 30}
    ready = ocr()
    image = '图片', {'识别范围': RECT, '参数传出': True, '传出结果图片中心位置': True,
                   '图片列表': [{'name': '确认-90', 'file_base': '确认', 'subfolder': '单张截图',
                             'saved_path': '示例素材/确认.png'}]}
    change = '变化', {'侦测模式': '变化侦测', '侦测类型': '文字', '识别范围': RECT,
                    '目标状态': '新状态', '基础条件': {'判断模式': '包含', '识别文本': '准备中'},
                    '目标条件': {'判断模式': '包含', '识别文本': '就绪'},
                    '轮询间隔ms': 200, '确认帧数': 2, '超时模式': '限时', '超时秒数': 5}
    keyboard_text = '键盘', {'按键类型': '输入文本', '文本': '', '使用传入参数': True}
    examples = []

    def add(title, desc, members, links, cases, refs, *, positions=None, resources=()):
        examples.append(({'title': title, 'description': desc,
                          'graph': graph(title, members, links, positions), 'resources': list(resources),
                          'sources': [ENGINE + ref for ref in refs]}, cases))

    add('OCR命中后按键', '屏幕区域包含“就绪”时，沿正则线请求单击 F。负则没有后继，直接结束。',
        [ready, key('F')], [edge(2, '正则', 3)],
        [case('包含目标', {'2': '状态已就绪'}, ['按键 F']), case('未命中', {'2': '加载中'}, [])],
        [function_ref('services/recognition.py','_recognize_ocr'), function_ref('executors/default.py','_recognize')])
    add('OCR点击范围中心', '识别“确定”成功时由 OCR 自带的正则点击请求一次左键操作。坐标取识别范围中心，不定位单个文字框。勿再串联一次鼠标点击。',
        [ocr('确定', 正则点击=True, 正则点击输入模式='前台模式', 正则点击注入模型='普通键鼠')], [],
        [case('命中', {'2': '确定'}, ['左键 (180,140)']), case('未命中', {'2': '取消'}, [])],
        [function_ref('services/recognition.py','_recognize_ocr'), function_ref('executors/default.py','_regex_click_if_enabled')])
    add('图片命中后传递中心', '将图片结果的中心位置传给鼠标卡片，由正则线触发单击。确认-90 表示相似度阈值 90%，模拟命中点与识别范围中心不同。',
        [image, mouse], [edge(2, '正则', 3), data(2, 3)],
        [case('模板命中', {'2': True}, ['左键 (214,132)']), case('未匹配', {'2': False}, [])],
        [function_ref('services/recognition.py','_recognize_image'), function_ref('services/recognition.py','_validated_hits'), function_ref('services/input_actions.py','_run_mouse')],
        resources=['示例素材/确认.png 是占位路径，实际使用前需在图片卡片中重新选择模板并确认识别范围。'])
    add('颜色识别后执行', '在 (180,140) 比较颜色，各通道容差为 4。匹配时按 A，偏差越界时不操作。',
        [color, key('A')], [edge(2, '正则', 3)],
        [case('红通道差 4', {'2': '#16AB34'}, ['按键 A']), case('红通道差 5', {'2': '#17AB34'}, [])],
        [function_ref('services/recognition.py','_recognize_color'), function_ref('services/recognition.py','_x2d38')])
    add('变化检测与分支', '在 5 秒限时内从“准备中”变为“就绪”则按 A，否则按 B。模拟直接提供变化卡片的判断结果，不验证帧间状态机。',
        [change, key('A'), key('B')], [edge(2, '正则', 3), edge(2, '负则', 4)],
        [case('发生变化', {'2': True}, ['按键 A']), case('超时未变化', {'2': False}, ['按键 B'])],
        [function_ref('services/recognition.py','_recognize_change'), function_ref('executors/default.py','_recognize')], positions={4: (760, 300)})
    add('识别失败后有限重试', '负则回到自身的循环口，连线上设置 3 次重试。加上首次识别，最多识别 4 次。正则立即结束重试并按 F。',
        [ready, key('F')], [loop(2, '负则', 3), edge(2, '正则', 3)],
        [case('第三次成功', {'2': ['等待', '等待', '就绪']}, ['按键 F'], count={'2': 3}),
         case('耗尽全部重试', {'2': '等待'}, [], count={'2': 4})],
        ['session.py:655', 'session.py:1010', 'compiler.py:885'])
    add('随机延迟与连续操作', '先按 A，随机等待 10 到 30 毫秒（含两端），再按 B。模拟固定随机种子 158，核对动作顺序与延迟范围。',
        [key('A'), ('延迟', {'延迟模式': '随机延迟', '抖动最小值': 10, '抖动最大值': 30}), key('B')],
        [edge(2, '出口', 3), edge(3, '出口', 4)],
        [case('动作有序', {}, ['按键 A', '按键 B'], delay_range=[10, 30])],
        [function_ref('executors/default.py','_delay'), 'compiler.py:446'])
    add('提取倒计时并动态等待', 'OCR 输出文字，经时间转换生成倒计时。OCR 正则线启动参数延迟，出口触发按键。转换失败时等待备用的 8 毫秒。',
        [extract, ('中转', {'传入参数类型': '文本', '数据处理方式': '时间转换', '时间规则': '倒计时'}),
         ('延迟', {'延迟模式': '参数延迟', '使用传入参数': True, '备用时长': 8}), key('A')],
        [*relay_links, edge(4, '出口', 5)],
        [case('有效时长', {'2': '0.03秒'}, ['按键 A'], delay_ms=30, fallback=False),
         case('文字无效', {'2': '未知'}, ['按键 A'], delay_ms=8, fallback=True)],
        [function_ref('time_parameters.py','execute_time_delay'), function_ref('time_parameters.py','relay'), 'session.py:818'], positions=relay_pos)
    add('提取数字并计算', '输入纯数字文本 x，参数中转计算 (x+10)/2，键盘卡片消费计算后的文本。带单位的混合文本不能直接计算。',
        [extract, number, keyboard_text], relay_links,
        [case('纯数字', {'2': '14'}, ['输入文本 12']), case('全角数字', {'2': '２１'}, ['输入文本 15.5'])],
        ['number_parameters.py:67', function_ref('services/input_actions.py','_run_keyboard')], positions=relay_pos)
    add('多条件组合识别', '组合要求 OCR 与颜色同时命中。正则线触发鼠标，#1 参数传出第一位 OCR 成员的识别范围中心。任一失败时不点击。',
        [group('组合', ocr(参数传出=True, 传输范围中心=True), color), mouse],
        [edge(2, '正则', 3), data(2, 3, '#1 参数')],
        [case('均命中', {'2#1': '就绪', '2#2': '#12AB34'}, ['左键 (180,140)']),
         case('颜色失败', {'2#1': '就绪', '2#2': '#000000'}, [])],
        ['models.py:168', function_ref('executors/default.py','_composite')])
    add('顺序执行多个动作', '顺序卡将成员名称、设置和 ID 按位对应。先按 A，等待 30 毫秒，再按 B。',
        [group('顺序', key('A'), delay, key('B'))], [],
        [case('成员顺序与等待', {}, ['按键 A', '按键 B'], member_delay=30)],
        [function_ref('executors/default.py','_sequence'), 'compiler.py:408'])
    add('循环等待与识别终止', '顺序卡只含一个 30 毫秒延迟成员，自身的出口接回循环口，最多再循环 6 次。延迟卡本身没有循环口。终止引用 OCR 的节点 ID。退出时通过同一 OCR 条件线再次确认，防止耗尽次数后误操作。实际终止检测约每 0.6 秒轮询，示例仅覆盖首次轮询即命中和始终不命中。',
        [group('顺序', delay), ready, key('F')], [loop(2, '出口', 6, 3), edge(2, '出口', 4), edge(3, '条件', 4, '条件')],
        [case('检测命中并提前退出', {'3': '就绪'}, ['按键 F'], termination=True),
         case('次数用尽且条件不成立', {'3': '尚未完成'}, [], termination=False)],
        ['session.py:1099', 'session.py:438', 'compiler.py:979'], positions=relay_pos)
    add('条件线控制动作', '启停直接触发键盘卡。OCR 仅接条件口，未命中时跳过 A，仍沿出口执行后续 B。条件求值不会触发 OCR 的正则点击。',
        [key('A'), ocr(正则点击=True), key('B')], [edge(3, '条件', 2, '条件'), edge(2, '出口', 4)],
        [case('条件通过', {'3': '就绪'}, ['按键 A', '按键 B']),
         case('条件不通过', {'3': '等待'}, ['按键 B'])],
        ['session.py:438', 'executors/default.py:84'], positions={3: (380, 300), 4: (760, 0)})
    add('背包先变后稳', '在 320×240 的背包区域忽略右上角动画，先看到变化，再确认三次相邻帧稳定。超时请求按 B。模拟不执行输入。',
        [('稳定',dict(region=[0,0,320,240],ignore=[[280,0,40,40]],mode='change_then_stable')),key('A'),key('B')],
        [edge(2,'出口',3),edge(2,'超时',4)],
        [case('三次确认',{'2':[0,0,0,.3,.1,.01,.01,.01]},['按键 A']),
         case('一直不变',{'2':[0,0,0,0]},['按键 B'])], ['stability.py:1','executors/stability.py:1'],
        positions={4:(760,300)})
    add('网络提示优先', '同帧出现网络提示和奖励时，等待两次确认，只走网络分支。提示消失且奖励仍在时才走奖励。',
        [('场景',dict(candidates=[dict(branch_id='b_net',scene_id='network',priority=100,confirm_frames=2),
                               dict(branch_id='b_reward',scene_id='reward',priority=80)])),key('A'),key('B')],
        [edge(2,'场景·b_net',3),edge(2,'场景·b_reward',4)],
        [case('弹窗持续',{'2':[dict(b_net=True,b_reward=True)]*2},['按键 A']),
         case('弹窗消失',{'2':[dict(b_net=True,b_reward=True),dict(b_net=False,b_reward=True)]},['按键 B'])],
        ['scenes.py:1','executors/scenes.py:1'],positions={4:(760,300)})
    examples[-1][0]['graph']['settings']['scenes'] = [
        dict(scene_id=sid,name=name,revision=1,assets=[],target_profile={},
             recognizers=[dict(type='颜色',params=dict(坐标=point,颜色=tint))])
        for sid,name,point,tint in (('network','断线提示','125,100','#E99836'),('reward','领取奖励','180,140','#12AB34'))]
    add('同步调用背包模块','把 3 传给整理背包，只有完成分支经过检查点，主图返回接收的数量。',
        [('调用',dict(workflow_id='bag',inputs={'n':3},outputs={'count':'数量'},results=['完成'])),
         ('进度',dict(key='已整理',operation='increment',amount=1,checkpoint_id='整理完成')),
         ('返回',dict(values={'count':{'var':'数量'}}))],
        [edge(2,'结果·完成',3),edge(3,'出口',4)],
        [case('父子返回',{},[],outputs={'count':3},progress={'已整理':1})],
        ['executors/calls.py:1','dependencies.py:1'])
    examples[-1][0]['graph']['settings'] = dict(modules=[demo_module()],
           contract=dict(outputs=[dict(name='count',type='integer')]))
    add('返回任务结果','结束本次任务并交回状态。',[('返回',dict(result='已完成',values={'成功':True}))],[],
        [case('返回布尔值',{},[],outputs={'成功':True})],['contracts.py:1'])
    examples[-1][0]['graph']['settings'] = dict(contract=dict(outputs=[dict(name='成功',type='boolean')],results=['已完成']))
    add('检查点与计数','业务步骤完成后记录次数并设置检查点，未确认的场景不计数。',
        [('进度',dict(key='次数',amount=1,checkpoint_id='首次完成')),
         ('进度',dict(key='次数',amount=1,require_scene='结算'))],[edge(2,'出口',3)],
        [case('无结算不增加',{},[],progress={'次数':1})],['call_state.py:1'])
    module = graph('重连示例',[delay],[])
    module['settings']['workflow_id'] = 'reconnect'
    frames = [dict(before_node='3',frame_id=11,t_ms=200,scenes={'network':True}),
              dict(before_node='3',frame_id=12,t_ms=450,scenes={'network':True},
                   verify=dict(frame_id=13,t_ms=600,scenes={'network':False,'home':True}))]
    add('断线触发器与主页检查点','启用示例触发器后，连续两帧确认断线，调用只含延迟的示例处理器。新帧确认回到主页，从签到之后继续。真实使用前请替换场景和处理流程。',
        [('进度',dict(key='签到',checkpoint_id='home')),delay,('进度',dict(key='邮件'))],
        [edge(2,'出口',3),edge(3,'出口',4)],
        [case('默认关闭',{},[],progress={'签到':1,'邮件':1}),
         case('模拟中启用',{},[],progress={'签到':1,'邮件':1},trigger_count=1,trigger_events=frames)],
        ['trigger_rules.py:1','supervision.py:1'])
    examples[-1][0]['graph']['settings'] = dict(modules=[dict(name='重连示例',graph=module)],
        scenes=[dict(scene_id=k,name=label,revision=1,assets=[],target_profile={},
                     recognizers=[dict(type='颜色',params=dict(坐标='125,100',颜色=color))])
                for k,label,color in [('network','断线','#E99836'),('home','主页','#12AB34')]],
        triggers=[dict(trigger_id='net',name='断线恢复',enabled=False,scene_id='network',mode='handle',
                       priority=100,interval_ms=250,confirm_frames=2,repeat='once',max_runs=1,
                       handler=dict(workflow_id='reconnect'),resume='checkpoint',
                       resume_scene_id='home',checkpoint_id='home')])
    pattern = [dict(before_node='3',scene_id=key,frame_id=i+1,t_ms=(i+1)*250)
               for i,key in enumerate(['home','bag']*3)]
    add('运行监护与页面往返','记录入口检查点，模拟主页和背包交替三轮。示例仅记录一次告警，整理次数没有变化。真实使用前请根据任务选择暂停或恢复策略。',
        [('进度',dict(key='进入任务',checkpoint_id='start')),delay],[edge(2,'出口',3)],
        [case('监护关闭',{},[],progress={'进入任务':1},incident_count=0),
         case('监护只记录',{},[],progress={'进入任务':1},watchdog_events=pattern,incident_count=1)],
        ['watchdog_rules.py:1','watchdog.py:1','watch_evidence.py:1'])
    examples[-1][0]['graph']['settings'] = dict(watchdog=dict(enabled=False,
        rules=[dict(rule_id='scene_cycle',threshold=3,response='log')]))
    return examples


def require(value, context):
    if not value:
        raise AssertionError(context)


class SimulatedServices:
    """Only pure parsers are shared with the real recognition module."""
    simulation_only = True
    def events_at(self,path):
        return self.events.pop(path,[])

    def watch_at(self,path):
        return self.observations.pop(path,[])

    def __init__(self, inputs):
        self.inputs = inputs
        self.calls = Counter()
        self.actions = []
        self.lock = Lock()
        self.scene_results,self.scene_now,self.scene_until = [],{},{}

    def scene_samples(self,node_id,interval):
        for i,hits in enumerate(self.inputs[node_id]):
            self.calls[node_id]+=1
            self.scene_now[node_id] = i*interval
            yield dict(frame=i+1,time=i*interval,scenes=hits,valid=True,stream='fixture',paused=False)

    def stability_samples(self,node_id,params):
        from mainapp.script_engine.stability import Sample
        for i,rate in enumerate(self.inputs[node_id]):
            self.calls[node_id]+=1
            yield Sample(i+1,i*100,change_ratio=rate)

    def recognize(self, kind, params, env, token, packet=None, *, node_id=''):
        from mainapp.script_engine.services import recognition as rec
        from mainapp.script_engine.services.base import RecognitionOutcome
        from mainapp.script_engine.values import ParameterPacket, PointValue, TextValue

        token.throw_if_cancelled()
        with self.lock:
            value = self.inputs[node_id]
            if isinstance(value, list):
                value = value[self.calls[node_id]]
            self.calls[node_id] += 1
        fields, details = {}, {}
        if kind == 'OCR':
            matched = rec._x3a21(params['操作模式'], params['判断模式'], value, params)['matched']
            x, y, w, h = rec.parse_text_rect(params['识别范围'])
            center = PointValue('screen', x + w // 2, y + h // 2)
            details.update(text=value, matched_result_center=center)
            if params.get('参数传出'):
                if params.get('传输结果文本'):
                    fields['text'] = TextValue(value)
                if params.get('传输范围中心'):
                    fields['range_center'] = center
        elif kind == '颜色':
            [(x, y)] = rec._parse_coords(params['坐标'])
            [tokens] = rec._parse_color_groups(params['颜色'], params['取色模式'])
            tolerances = tuple(params[k + '容差'] for k in 'RGB')
            # Use the engine's pure colour matcher with an isolated pixel source.
            # The function receives a private globals dictionary, so no global
            # monkeypatch or actual screen capture can be shared across threads.
            from types import FunctionType
            rgb = rec._parse_tol_hex(value)
            match = FunctionType(rec._x35f6.__code__, dict(vars(rec), _grab_pixel_color=lambda *a, **kw: rgb))
            matched, _ = match(x, y, tokens, tolerances, rec_mode='前台模式', hwnd=0, capture=None)
        elif kind in ('图片', '变化'):
            require(type(value) is bool, (kind, value))
            matched = value
            if kind == '图片' and matched:
                center = PointValue('screen', 214, 132)
                details['matched_result_center'] = center
                if params.get('参数传出') and params.get('传出结果图片中心位置'):
                    fields['matched_image_center'] = center
        else:
            raise AssertionError(f'缺少模拟服务 {kind}')
        return RecognitionOutcome(matched, ParameterPacket(fields=fields), dict(details, matched=matched))

    def execute_action(self, kind, params, env, token, packet=None):
        from mainapp.script_engine.services.base import ActionOutcome
        from mainapp.script_engine.values import PointValue
        if kind == '键盘' and params['按键类型'] == '输入文本':
            [(_, value)] = packet.texts()
            action = '输入文本 ' + value.text
        elif kind == '键盘':
            action = '按键 ' + params['按键']
        elif kind == '鼠标':
            [point] = [p for p in packet.fields.values() if isinstance(p, PointValue)]
            action = f"{params['按键']} ({point.x},{point.y})"
        else:
            raise AssertionError(f'禁止模拟以外的动作 {kind}')
        self.actions.append(action)
        return ActionOutcome(None)

    def release_session_inputs(self, _session_id):
        pass


def simulate(plan, spec, scratch):
    from mainapp.script_engine.events import EventEmitter
    from mainapp.script_engine.executors.default import DefaultNodeExecutor
    from mainapp.script_engine.services.base import RuntimeEnvironment
    from mainapp.script_engine.session import ScriptSession

    service = SimulatedServices(spec['inputs'])
    service.events = {}
    service.observations = {}
    service.virtual_time = bool(spec.get('watchdog_events'))
    if service.virtual_time:
        from copy import deepcopy
        from mainapp.script_engine.compiler import compile_workflow
        edited = deepcopy(dict(plan.snapshot))
        edited['settings']['watchdog']['enabled'] = True
        plan = compile_workflow(edited,plan.script_name,'')
        for row in spec['watchdog_events']:
            service.observations.setdefault(row['before_node'],[]).append(row)
    if spec.get('trigger_events'):
        from copy import deepcopy
        from mainapp.script_engine.compiler import compile_workflow
        edited = deepcopy(dict(plan.snapshot))
        edited['settings']['triggers'][0]['enabled'] = True
        plan = compile_workflow(edited,plan.script_name,'')
        for row in spec['trigger_events']:
            service.events.setdefault(row['before_node'],[]).append(row)
    events, emitter = [], EventEmitter()
    emitter.subscribe(events.append)
    env = RuntimeEnvironment(plan.script_name, scratch, random=random.Random(158))
    session = ScriptSession(plan, DefaultNodeExecutor(service), env, emitter)
    session.start()
    if not session.wait(3):
        session.stop()
        raise TimeoutError(plan.script_name)
    details = [e.details for e in events if e.kind == 'node_finished']
    ctx = (plan.script_name, spec, service.actions, details)
    require(session.state == 'COMPLETED', (ctx, events[-6:]))
    for field in ('outputs','progress','trigger_count'):
        if field in spec:
            require(session.group.summary().get(field)==spec[field],ctx)
    if 'incident_count' in spec:
        require(len(session.group.summary().get('incidents',[]))==spec['incident_count'],ctx)
    require(service.actions == spec['expected_actions'], ctx)
    require(set(spec['inputs']) == set(service.calls), (ctx, service.calls))
    if 'count' in spec:
        require(service.calls == spec['count'], (ctx, service.calls))
    if 'delay_range' in spec:
        [ms] = [d['milliseconds'] for d in details if 'milliseconds' in d]
        lo, hi = spec['delay_range']
        require(lo <= ms <= hi, ctx)
    if 'delay_ms' in spec:
        [wait] = [d for d in details if 'milliseconds' in d]
        require(wait['milliseconds'] == spec['delay_ms'] and wait['used_fallback'] is spec['fallback'], ctx)
    if 'member_delay' in spec:
        [members] = [d['members'] for d in details if 'members' in d]
        require(members[1]['details']['milliseconds'] == spec['member_delay'], ctx)
    if 'termination' in spec:
        require(any(e.kind == 'loop_terminated' and e.details.get('terminated_by') == '3'
                    for e in events) == spec['termination'], ctx)
        require(service.calls['3'] >= 2, ctx)  # Background probe and final condition.
        waits = sum('members' in d for d in details)
        require(1 <= waits < 7 if spec['termination'] else waits == 7, ctx)
    return dict(spec, status='已验证', actual_actions=service.actions)


def counterexamples():
    """Regression probes document compile errors separately from warnings."""
    from mainapp.script_engine.compiler import compile_workflow
    from mainapp.script_engine.errors import GraphCompileError
    checks = []

    def check(name, graph_data, expected, severity='error'):
        try:
            plan = compile_workflow(graph_data, name, '')
            issues = plan.warnings
            require(severity == 'warning', (name, '意外编译通过'))
        except GraphCompileError as exc:
            require(severity == 'error', (name, str(exc)))
            issues = exc.issues
        codes = [i.code for i in issues if i.severity == severity]
        require(expected in codes, (name, expected, codes))
        checks.append({'name': name, 'ok': True, 'severity': severity, 'code': expected,
                       'observed': [{'code': i.code, 'severity': i.severity, 'node': i.node_id,
                                     'port': i.port_name, 'edge': i.edge_index} for i in issues]})

    def bad(name, expected, members, links=(), severity='error'):
        check(name, graph(name, members, links), expected, severity)

    bad('颜色不能作为参数源', 'unknown_source_port', [('颜色', {}), ('鼠标', {})], [data(2, 3)])
    bad('组合中不允许键盘', 'invalid_member_type_for_container', [group('组合', ocr(), key('A'))])
    bad('顺序中不允许识别卡片', 'invalid_member_type_for_container', [group('顺序', key('A'), ocr())])
    bad('缺少必要参数线', 'missing_param_edge', [('鼠标', {'使用传入参数': True})])
    bad('参数不能接流程入口', 'port_incompatible', [ocr(), key('A')], [edge(2, '参数', 3)])
    bad('多个参数源', 'multi_source_data', [ocr(), ocr(), ('鼠标', {})], [data(2, 4), data(3, 4)])
    bad('重复连线会产生警告', 'duplicate_edge', [key('A')], [edge(1, '启动', 2)], 'warning')
    bad('多张启停', 'multiple_start_nodes', [('启停', {})])
    check('缺少启停', {'nodes': [{'id': 2, 'type': '键盘', 'params': {}}], 'edges': []}, 'missing_start_node')
    bad('不存在的判断卡片', 'unknown_node_type', [('判断', {})])
    bad('延迟下界大于上界', 'invalid_random_delay_range',
        [('延迟', {'延迟模式': '随机延迟', '抖动最小值': 20, '抖动最大值': 10})])
    bad('循环终止卡片缺失', 'loop_term_source_missing', [ocr()], [loop(2, '负则', 3, 99)], 'warning')
    bad('循环终止卡片类型错误', 'loop_term_source_type', [ocr(), key('A')],
        [loop(2, '负则', 3, 3), edge(2, '正则', 3)], 'warning')
    bad('缺失循环设置', 'loop_settings_missing', [ocr()], [edge(2, '负则', 2, '循环')], 'warning')
    bad('启动线不能接循环', 'loop_port_not_backedge', [ocr()], [edge(1, '启动', 2, '循环')])
    bad('非法算式', 'invalid_relay_params',
        [ocr(), ('中转', {'传入参数类型': '数值', '数据处理方式': '算式计算', '计算算式': 'x+'})],
        [data(2, 3)])
    return checks


def build(scratch):
    from mainapp.script_engine.compiler import compile_workflow
    from mainapp.script_engine import models
    from mainapp.script_engine.parameters import apply_relay
    from mainapp.script_engine.errors import RelayConfigError
    from mainapp.script_engine.values import TextValue, ParameterPacket

    checks = counterexamples()
    require(tuple(models.NODE_SPECS['延迟'].inputs) == ('入口', '参数'), '延迟扩展未生效')
    checks.append({'name': '延迟卡片扩展参数入口', 'ok': True})
    for text, expr in [('剩余 12', 'x+1'), ('8', 'x/0')]:
        try:
            apply_relay(ParameterPacket(fields={'text': TextValue(text)}),
                        {'传入参数类型': '数值', '数据处理方式': '算式计算', '计算算式': expr})
            raise AssertionError(f'接受了无效的算式或输入 {expr} {text}')
        except RelayConfigError as exc:
            checks.append({'name': f'拒绝计算 {expr}，输入 {text}', 'ok': True, 'reason': str(exc)})

    files, rows = {}, []
    for i, (doc, cases) in enumerate(catalog(), 1):
        title = doc['title']
        # Re-read the JSON representation instead of relying on Python object identity.
        graph_data = json.loads(json.dumps(doc['graph'], ensure_ascii=False, allow_nan=False))
        plan = compile_workflow(graph_data, title, '')
        require(not plan.warnings, (title, plan.warnings))
        results = [simulate(plan, spec, scratch) for spec in cases]
        doc.update(status='已验证', validation={'compiled': True, 'warnings': [], 'scope': NOTE, 'cases': results})
        filename = f'examples/{i:02}-{title}.json'
        files[filename] = doc
        rows.append({'file': filename, 'title': title, 'ok': True, 'status': doc['status'],
                     'compiled': True, 'cases': len(results), 'nodes': len(graph_data['nodes']),
                     'edges': len(graph_data['edges'])})
    files['reports/scenarios.json'] = {
        'examples': rows, 'checks': checks, 'scope': NOTE, 'engine': ENGINE, 'simulations': sum(r['cases'] for r in rows)}
    return files


def main():
    parser = argparse.ArgumentParser(description='生成或复验 XM 合成样例')
    parser.add_argument('--check', action='store_true', help='复验当前文件，不写入知识库')
    args = parser.parse_args()
    require((SRC / 'mainapp/script_engine/compiler.py').is_file(), f'缺少本地源码 {SRC}')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SRC))
    with tempfile.TemporaryDirectory(prefix='af-scenarios-') as scratch, chdir(scratch):
        for key in ('HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'TMP', 'TEMP'):
            os.environ[key] = scratch
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        files = build(scratch)
    for name, doc in files.items():
        path = ROOT / name
        if args.check:
            require(json.loads(path.read_text(encoding='utf-8')) == doc, f'场景或验证报告已过期 {name}')
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
                            encoding='utf-8', newline='\n')
    report = files['reports/scenarios.json']
    print(f"{len(report['examples'])} 个场景，{report['simulations']} 项模拟，{len(report['checks'])} 项额外检查均通过。")


if __name__ == '__main__':
    main()
