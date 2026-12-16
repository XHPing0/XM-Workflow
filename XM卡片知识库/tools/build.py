"""Build the offline XM catalogue from the selector tables and isolated evidence."""
from collections import Counter
from pathlib import Path
import hashlib
from catalog import PROFILES, annotate
from extract import (ROOT, PROJECT, SRC, PATCH, FILES, UNRESOLVED, read, write, lit,
                     PANELS, scan, verify_ranges, globals_index, relative, ref, panel)

STATUS=['已验证','仅源码确认','存在冲突','待验证']
CONFLICTS=[]

def get_fields(t,p):
    sites,enums=scan(t)
    fields={}
    for k,e in sites.items():
        if 'save' not in e:
            continue
        seen=[c for c in p['checks'] if c['ok'] and k in c.get('changes',{})]
        defaults=p['defaults']
        field={'status':STATUS[0] if k in defaults or seen else STATUS[1],
               'role':'配置','type':lit(defaults[k]) if k in defaults else lit(seen[0]['changes'][k]) if seen else 'string',
               'evidence':e}
        if k in defaults:
            if k in ['平移速度','移动平滑度','图片存储子文件夹'] or t=='变化' and k in ['基础条件','目标条件']:
                field['uiSample']=defaults[k]
            else:
                field['uiDefault']=defaults[k]
        if seen:
            field['observedIn']=seen[0]['name']
        vals=p['enums'].get(k) or enums.get(k)
        if vals:
            field['enum']=vals
        defaults_seen=[x['fallback'] for x in e.get('engineRead',[]) if x.get('fallback') is not None]
        if defaults_seen and all(x==defaults_seen[0] for x in defaults_seen):
            field['engineDefault']=defaults_seen[0]
        fields[k]=field
    annotate(t,fields,p)
    verify_ranges(t,fields)
    if t in ('鼠标','键盘'):
        fields['后台注入模式']['labels']=p['background_labels']
    if t=='系统':
        fields['提示音文件']['selection']={'系统蜂鸣':'','自定义音频':'可访问的音频路径'}
    if t=='变化':
        for parent in ('基础条件','目标条件'):
            fields[parent]['children']['图片列表']['templateSimilarity']={'uiRange':[50,100],'uiDefault':90,'unit':'%','source':ref(panel('change_recognition'),471)}
    if t=='图片':
        fields['图片列表']['templateSimilarity']={'uiRange':[0,100],'newSingleDefault':90,'unit':'%','source':ref(panel('image_recognition'),1471)}
    if t=='OCR':
        fields['反向判断']['when']='操作模式=判断结果'
    if t=='录制':
        fields['录制配置']['children']['coord']['byScope']={'屏幕全局':'相对屏幕','绑定窗口':'相对窗口'}
        fields['录制配置']['meaning']='scope 为屏幕全局时锁定相对屏幕，为绑定窗口时锁定相对窗口。'

    for k,v in fields.items():
        e=v['evidence']
        # Preserve conditional .get() expressions and distinguish them from static fallbacks.
        if 'engineDefault' not in v and 'engineRead' in e:
            x=e['engineRead'][0]
            if 'expression' in x:
                v['engineFallback']=x['expression']
        if k=='时长' and t=='延迟':
            v['engineDefault']=0
        if 'uiDefault' not in v and 'uiSample' not in v:
            for obs in p['checks']:
                if obs['name'] in ['操作类型=构建计时器','操作类型=语音播报','按键类型=输入文本','启停控制=热键控制','截图模式=YOLO模型','侦测模式=方向侦测','延迟模式=参数延迟','延迟模式=随机延迟','延迟模式=指定时间'] and k in obs.get('changes',{}):
                    v['onModeSwitch']={'mode':obs['name'],'value':obs['changes'][k]}
                    break

    for k,info in fields.items():
        if 'exclude' in info and 'enum' in info:
            info['allowedEnum']=[v for v in info['enum'] if v not in info['exclude']]
    if t=='录制':
        nav=fields['寻路设定']['children']
        nav['goal_xy'].update(type=['array','null'],meaning='目标为 xy 时使用 [x,y]。')
        for key,x in p['pathfinder']['defaults'].items():
            nav[key].update(uiDefault=x,status=STATUS[0])
        fields['寻路设定']['status']=STATUS[0]
        fields['寻路设定']['meaning']='面板只写部分选项，其余设置由引擎默认表补足，更新时保留原值。'
        nav['yolo_icon_conf']['uiRange']=[-1000000,1000000]
        nav['pan_mode']['meaning']='手动切换到鼠标转向时，若原值为 none，面板会选 rmb。'
        nav['goal_mode']['enum']=['last','index','xy']
        nav['goal_index']['when']='goal_mode=index'
        nav['goal_xy']['when']='goal_mode=xy'
        fields['录制配置'].pop('engineDefault',None)
        fields['寻路按键配置']['children']={k:{'type':lit(v),'default':v} for k,v in fields['寻路按键配置']['children'].items()}
    if t=='变化':
        fields['目标状态']['allowedEnum']=[*fields['目标状态']['enum'], '目标出现']
        fields['最小位移px']['engineDefault']=4
    if t=='图片':
        fields['识别引擎']['engineDefault']='模板匹配'
    if t in ['键盘','鼠标']:
        fields['后台注入模式'].update(enum=['top','child','sync','active','raw','both'],meaning='后台窗口路由。选择自动跟随 auto 时移除该键。')
    if t=='中转':
        fields['范围重塑方式']['engineDefault']='范围上移'
        fields['时间规则']['engineDefault']='倒计时'
    # Keys referenced by migration, fallbacks and shared helpers are not extra writable parameters.
    other={k:e for k,e in sites.items() if k not in fields and not (t=='图片' and k in ['成员','成员设置'])}
    if t=='录制':
        for k,(ty,limits) in {'回放速度':('number',[0.05,8]),'循环次数':('integer',[1,999])}.items():
            other[k].update(type=ty,engineRange=limits)
        other['输入模式']={'engineRead':[{'source':ref(SRC/'script_engine/services/pathfinding.py',268),'fallback':'前台模式'}]}
    if t=='系统':
        for line,keys in [(193,'路径 path'),(211,'进程名 PID pid 进程标识'),(225,'声音文件 audio_file 声音')]:
            for key in keys.split():
                other[key]={'engineRead':[{'source':ref(SRC/'script_engine/services/system.py',line)}]}
    return fields,other

def make():
    ui,engine,labels,processors=globals_index()
    probes=read('reports/panels.json')
    snip=read('reports/snippets.json')
    cases=read('reports/scenarios.json')
    rt=read('reports/roundtrip.json')
    ports=read('rules/ports.json')
    params=read('rules/parameters.json')
    rules=[{'file':relative(f).split('/',1)[1],'title':read(f)['title']} for f in sorted((ROOT/'rules').glob('*.json'))]
    diffs=[dict(card=t,feature=k,detail=d,advice=a,evidence=e,status=STATUS[2]) for t,k,d,a,e in CONFLICTS]
    verified=[
        ('延迟','扩展将输入从单入口改为入口和参数，参数延迟仍需控制线。'),
        ('OCR / 图片','正则点击开启后正则显示为出口，端口名仍是正则。'),
        ('颜色','空的多点或多次取色会在重载时转为 #FFFFFF，实际配置请填入色值。'),
        ('键盘','组合按键模式会移除执行方式。输入文本会移除按键和计时项。'),
        ('延迟','面板对倒序上下限自动交换，直接生成图时编译器会拒绝倒序。')]
    cards={}
    for t in PANELS:
        p=probes[t]
        if not all(x['ok'] for x in p['checks']):
            raise ValueError(f'{t} 面板检查失败')
        port=ports['cards'][t]
        if any(port['ui'][k]!=p[k] for k in ['inputs','outputs']):
            raise ValueError(f'{t} 端口表与控件不符')
        fields,other=get_fields(t,p)
        profile=PROFILES[t]
        base={k:engine[t][k] for k in ('inputs','outputs')}
        if t=='延迟':
            base['inputs']=['入口','参数']
        if base!=port['engine']:
            raise ValueError(f'{t} 引擎端口不符')
        related=[]
        for r in cases['examples']:
            nodes=read(r['file'])['graph']['nodes']
            if any(t==n['type'] or t in n['params'].get('成员',[]) for n in nodes):
                related.append(r['file'])
        card={'type':t,'label':labels.get(t,t),**profile,
              'status':STATUS[2] if any(d['card']==t for d in diffs) else STATUS[0],
              'verificationScope':'界面端口、默认写回、报告中列出的模式和正例图编译。字段和模式单独标记，未实测外部动作。',
              'ports':port,'fields':fields,'readOnlyOrLegacy':other,
              'conflicts':[d for d in diffs if d['card']==t],
              'modeChanges':[{'case':ch['name'],'set':ch.get('changes',{}),'remove':ch.get('removed',[]),
                              **({'normalizedOnReload':ch['normalized_on_reload']} if 'normalized_on_reload' in ch else {})}
                              for ch in p['checks'] if ch['ok'] and '=' in ch['name'] and ('changes' in ch or 'removed' in ch)],
              'scenarios':related,'limitations':p['limitations'],
              'panelChecks':len(p['checks']),'panelReport':'reports/panels.json',
              'snippetCompilation':snip[t]}
        card['sources']=[ui[t]['source'],engine[t]['source']]+profile['sources']
        if t in params['producer_flags']:
            card['outputFields']=params['producer_flags'][t]
            if t in ('图片', 'OCR'):
                card['portLabels']=p['display']
        if port['dynamic']:
            if t=='调用':
                card['dynamicExamples']=[dict(type=t,params=PROFILES[t]['examples']['typical'],
                    outputs=['出口','结果·完成','失败','超时'])]
            elif t=='场景':
                card['dynamicExamples']=[dict(type=t,params=PROFILES[t]['examples']['typical'],
                    outputs=['场景·b_net','场景·b_reward','未知画面','超时','采集失败'])]
            else:
                card['dynamicExamples']=[a for a in read('rules/containers.json')['examples'] if a['type']==t]
        cards[t]=card
        write('cards/'+t+'.json',card)
    nav=cards['录制']['fields']['寻路设定']['children']
    indexes={t:{'label':v['label'],'aliases':v['aliases'],'category':v['category'],'purpose':v['purpose'],
             'file':f'cards/{t}.json','manual':f'docs/{t}.md','ports':v['ports']['common'],
             'dynamic':v['ports']['dynamic'],'status':v['status']} for t,v in cards.items()}
    intents=['识别命中后按键','识别文字后点击范围中心','找图结果中心传给鼠标','按颜色决定是否执行','检测画面变化并选择分支','失败后有限重试','随机等待后继续','OCR 读倒计时并等待','提取数字并计算','多个条件全部成立','按顺序执行一组动作','重复执行直到识别成功','仅条件满足才执行动作','等待背包画面先变化后稳定','网络弹窗遮住奖励时优先处理弹窗','传参并同步调用子工作流','结束任务返回业务状态','只在验证成功后记录进度','全局触发器断线后回到主页检查点','运行监护发现页面反复切换且任务无进展']
    examples=[{'intent':i,'file':r['file'],'summary':read(r['file'])['description']} for i,r in zip(intents,cases['examples'],strict=True)]
    manifest={'formatVersion':1,'afVersion':'2.0.0','edition':'便携版，按同项目源码和扩展核对',
        'guide':['按 intent 选择场景。按内部 type 读取卡片及对应规则。','只从 fields 选择配置，检查 when 与 requiredWhen。不可从 readOnlyOrLegacy 推测新参数。','端口取 common，动态端口再按成员展开。跳过 conflicts、exclude、环境生成和派生字段。','示例中的路径、坐标和窗口信息均需按现场提供，缺少时不得虚构。'],
        'cards':indexes,'rules':rules,'scenarios':examples,'reports':['reports/'+n+'.json' for n in ('coverage','differences','panels','scenarios','roundtrip','snippets')]}
    write('manifest.json',manifest)
    write('reports/differences.json',{'conflicts':diffs,'confirmed':[{'card':k,'detail':d,'status':STATUS[0]} for k,d in verified],
        'excluded':[{'keys':['真','假'],'source':ref(SRC/'ui_parts/node_rows.py','NodeRows._show_decision_controls:return False'),'reason':'_show_decision_controls 恒为 False，判断通过端口和参数表达。'}],
        'pending':[{'card':t,'status':STATUS[3],'scope':p['limitations']} for t,p in probes.items()],
        'notes':[
        {'status':STATUS[0],'scope':'循环终止通知','detail':'引擎使用节点对象发送终止事件，场景 12 核对终止通知与实际循环轮数。','sources':[ref(SRC/'script_engine/session.py','ScriptSession._ensure_term_watcher:self._loop_term_hit[loop_key] ='),ref(SRC/'script_engine/session.py','ScriptSession._record_loop_progress:node=self.plan.node(source_node)')]},
        {'status':STATUS[3],'scope':'YOLO 类别缺失提示','detail':'未能解析一个位于类别不匹配错误信息中的文本常量。它不参与参数键、枚举或默认值定义。'}],
        'unresolvedLiterals':sorted(set(UNRESOLVED))})
    stats={t:dict(fields=len(v['fields']),fieldStatus=dict(Counter(f['status'] for f in v['fields'].values())),
                  checks=v['panelChecks'],enums=len(probes[t]['enums']),legacyOrReadOnly=len(v['readOnlyOrLegacy'])) for t,v in cards.items()}
    hashes={**FILES}
    for name in ['time_parameters','number_parameters','workflow_clipboard','breakpoint_debug','pathfinding_turn']:
        path=PATCH/(name+'.py')
        alt=SRC/('zujian' if name in ['workflow_clipboard','breakpoint_debug'] else 'script_engine')/path.name
        if alt.read_bytes()!=path.read_bytes():
            raise ValueError('当前扩展与源码不同，请重新核对 '+name)
        for f in (path,alt):
            hashes[relative(f)]=hashlib.sha256(f.read_bytes()).hexdigest()
    for item in rules+examples:
        for s in read(item['file'])['sources']:
            path=s.rsplit(':',1)[0]
            hashes[path]=hashlib.sha256((PROJECT/path).read_bytes()).hexdigest()
    counts=dict(rangeEvidence=sum('range' in f['evidence'] for c in cards.values() for f in c['fields'].values()),cards=len(cards),fields=sum(a['fields'] for a in stats.values()),panelChecks=sum(a['checks'] for a in stats.values()),
          rules=len(rules),diagnostics=len(read('rules/connections.json')['diagnostics']),positiveSnippets=2*len(snip),
          negativeSnippets=len(snip),invalidButCompiles=sum(v['invalid']['compiled'] for v in snip.values()),
          scenarios=len(examples),simulations=cases['simulations'],additional=len(cases['checks']),roundtrips=sum(v['ok'] for v in rt),
          conflicts=len(diffs),navigationKeys=len(nav),navigationControls=len(probes['录制']['pathfinder']['defaults']))
    coverage={'counts':counts,'byCard':stats,'basis':'字段按卡片顶层持久化键分别计数，包含共享键。嵌套项、只读兼容项及寻路默认表另计。未承诺所有组合均在分发版实测。','sources':dict(sorted(hashes.items()))}
    write('reports/coverage.json',coverage)
    print(counts)
    return cards,manifest,coverage

if __name__=='__main__':
    make()
