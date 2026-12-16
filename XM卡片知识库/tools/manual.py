"""Render the portable, Chinese reference manual from the same JSON consumed by AI."""
import json
from pathlib import Path
from extract import read,write

def fmt(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('|','&#124;')

def code(x):
    return '`'+fmt(x)+'`'

def block(x):
    return '\n```json\n'+json.dumps(x,ensure_ascii=False,indent=2)+'\n```\n'

def label(v):
    return '、'.join(v) or '无'

def value(f,kind):
    if kind in f:
        return code(f[kind])
    if kind=='uiDefault':
        if 'uiSample' in f:
            return '样本 '+code(f['uiSample'])
        if 'onModeSwitch' in f:
            item=f['onModeSwitch']
            return item['mode']+' 时 '+code(item['value'])
    if kind=='engineDefault' and 'engineFallback' in f:
        return '`'+f['engineFallback']+'`'
    return '—'

def describe(f):
    parts=[]
    for key in ['requiredWhen','when','meaning']:
        if f.get(key):
            parts.append(('必填条件为' if key=='requiredWhen' else '')+f[key])
    if f.get('role','配置')!='配置':
        parts.append(f['role'])
    if 'exclude' in f:
        parts.append('不生成 '+code(f['exclude']))
    return ' '.join(parts).replace('|','&#124;') or '—'

def card_page(c):
    t=c['type']
    ports=c['ports']['common']
    rows=['[返回目录](../README.md) · [卡片 JSON](../cards/'+t+'.json) · [通用规则](规则.md)',
        f"# {c['label']} · {t}",c['purpose'],c['behavior'],
        '## 连接与数据','**输入**　'+label(ports['inputs'])+'　　**输出**　'+label(ports['outputs']),c['transfer'],c['resources']]
    if c.get('outputFields'):
        rows.append(' | '.join(k+' → `'+v['field']+'` ('+v['type']+')' for k,v in c['outputFields'].items()))
    if c.get('dynamicExamples'):
        rows.append('以下是按实际参数展开的端口示例。'+block(c['dynamicExamples'][0]))
    for d in c['conflicts']:
        rows.append('> **'+d['feature']+'**　'+d['detail']+d['advice'])
    rows.extend(['## 参数速查','界面列取空白卡片写回值，模式切换值和设备样本另注。引擎列取源码读取时的缺省值，后续仍可能校验或转换。破折号表示未确定或不适用，不能当作空值。'])
    table=['|保存键|存储类型与单位|界面|引擎读取|选项或界面范围|条件及用途|证据|','|---|---|---|---|---|---|---|']
    nested=[]
    for k,f in c['fields'].items():
        options=label([str(i) for i in f.get('itemEnum',f.get('enum',[]))])
        if 'uiRange' in f:
            options='–'.join(map(str,f['uiRange']))
        if options=='无':
            options='—'
        ty=f['type'] if isinstance(f['type'],str) else '/'.join(f['type'])
        table.append('|'+ '|'.join(['`'+k+'`',ty+' '+f.get('unit',''),value(f,'uiDefault'),value(f,'engineDefault'),options,describe(f),f['status']])+'|')
        for attr in ['children','optionsByInput','optionsByMode','labels','selection']:
            if attr in f:
                if k=='寻路设定':
                    nested.append('### 寻路设定\n\n见[寻路参数手册](寻路参数.md)。')
                else:
                    nested.append('### '+k+'\n'+block(f[attr]))
    rows.append('\n'.join(table))
    if nested:
        rows+=['## 子字段与联动']+nested
    if c['readOnlyOrLegacy']:
        rows+=['**读取兼容项**　'+label(c['readOnlyOrLegacy'].keys())+'。这些键见于读取路径，不能直接当作当前面板的写入字段。']
    if c['modeChanges']:
        rows+=['## 切换模式时的写回差异','以下变更相对于空白面板。仅列出键名，完整观察值见 JSON 的 modeChanges。派生目录、假窗口、示例坐标不可当作固定值。']
        mode=['|测试场景|新增或变更|移除|','|---|---|---|']
        for entry in c['modeChanges']:
            mode.append('|'+entry['case']+'|'+label(entry['set'].keys())+'|'+label(entry['remove'])+'|')
        rows.append('\n'.join(mode))
    rows+=['## 示例片段','以下内容仅为节点的 `params`，需配套启停、上游、连线和资源。']
    for k,name in [('minimal','最小配置'),('typical','典型配置'),('invalid','错误示例')]:
        example=c['examples'][k]
        validation=c['snippetCompilation'][k]
        desc=('搭配 '+' → '.join(validation['context'])+' 的测试图，编译无警告。' if k!='invalid'
              else example['reason']+validation['interpretation'])
        rows.append('### '+name+'\n\n'+desc+'\n'+block(example['params'] if k=='invalid' else example))
    if c['scenarios']:
        rows+=['## 相关场景','\n'.join('- ['+Path(s).stem+'](../'+s+')' for s in c['scenarios'])]
    rows+=['## 验证范围',f"本卡有 {c['panelChecks']} 项隔离检查。"+c['verificationScope'],'\n'.join('- '+s for s in c['limitations']),
          '源码位置相对于 XM-Workflow。每个字段的写入、读取位置见卡片 JSON 的 evidence。','\n'.join('- `'+s+'`' for s in c['sources'])]
    write('docs/'+t+'.md','\n\n'.join(rows)+'\n')

def render():
    m=read('manifest.json')
    totals=read('reports/coverage.json')['counts']
    out=["# XM工作流编辑器 · 卡片知识库 " + m['afVersion'],'Windows 便携版 · 简体中文',
        f"收录 **{totals['cards']} 类卡片、{totals['fields']} 个顶层字段、{totals['rules']} 份通用规则和 {totals['scenarios']} 个合成场景**。共享字段按每种卡片分别计数，嵌套字段单列。",
        '先看[场景手册](docs/场景手册.md)，按目标选例子。要核对参数可打开下方卡片，排查连线或编译问题请看[通用规则](docs/规则.md)和[编译诊断](docs/编译诊断.md)。',
        '## 卡片目录']
    index=['|界面名称|内部类型|用途|顶层字段|','|---|---|---|---:|']
    cards={k:read(v['file']) for k,v in m['cards'].items()}
    for k,c in cards.items():
        card_page(c)
        index.append(f"|[{c['label']}](docs/{k}.md)|[{k}](cards/{k}.json)|{c['purpose']}|{len(c['fields'])}|")
    out.append('\n'.join(index))
    out+=['## 先区分三类连线','- **流程线**决定谁先执行。识别命中走「正则」，未命中走「负则」。\n- **条件线**决定一个已被调度的动作是否执行。多来源默认任一命中，要全部满足可先用组合。\n- **参数线**传值。取倒计时的例子需要 OCR → 中转 → 延迟的参数线，还需要 OCR 正则 → 延迟入口的流程线。',
        '## 验证摘要',
        f"{totals['panelChecks']} 项面板与端口检查，{totals['positiveSnippets']} 个正例片段编译无警告。{totals['negativeSnippets']} 个错误片段中有 {totals['invalidButCompiles']} 个能通过编译，仍需检查参数和资源。{totals['simulations']} 项模拟与 {totals['additional']} 项附加检查通过，{totals['roundtrips']} 张场景图已在离屏画布和内存剪贴板中往返。",
        '知识库测试采用同项目源码和当前扩展，仅在离屏画布与模拟环境中进行。便携版的独立自检另见仓库的发布说明。样例资源均为占位。JSON 是知识库数据，不能直接改名为 .af。',
        '### 端口兼容性','方向侦测可输出当前点，组合允许变化成员。目标状态兼容“出现”和“目标出现”。最小位移 0 会保留，静止不计为移动。']
    dif=read('reports/differences.json')
    out.append('\n'.join(f"- **{d['card']} · {d['feature']}**　{d['detail']}{d['advice']}" for d in dif['conflicts']))
    out.append('**其他边界**　场景 12 核对循环终止通知和实际重复次数。YOLO 类别不匹配提示中有一个未解析的文本常量，不涉及字段定义。')
    out+=['[覆盖率](reports/coverage.json) · [差异和待验证范围](reports/differences.json) · [面板观察](reports/panels.json) · [编译片段](reports/snippets.json) · [场景报告](reports/scenarios.json) · [画布往返](reports/roundtrip.json)',
        '## 给 AI 的读取顺序','1. 读取 [manifest.json](manifest.json)，按场景意图、内部名称或别名选择卡片。\n2. 读取所需卡片的 fields、ports.common、examples 和 conflicts。容器再按 [成员规则](rules/containers.json) 展开端口。\n3. 识别条件、传值和动作分别接线。按 [资源规则](rules/resources.json) 核对窗口、坐标及文件。不得复用样例标识或虚构实际资源。\n4. 确认节点 ID、成员索引及循环终止目标的引用，参照[存储格式](rules/workflow-format.json)区分工作流图和剪贴板。未验证的功能保留为待确认项。',
        '## 字段与可信度',
        '字段以 XM 实际存储类型为准。uiDefault 来自空白面板保存，uiSample 是设备或卡片相关样本，onModeSwitch 是切换模式时观察到的值。engineDefault 和 engineFallback 表示代码的缺省读取，可能与 UI 不同。缺失信息不补零。evidence.save、uiRead、engineRead 指向源码路径及行号，根目录为 XM-Workflow。',
        '已验证表示通过标注范围内的检查，仅源码确认表示有定义但未实际触发，存在冲突表示配置有限制，待验证表示仍需目标环境。卡片状态不覆盖字段或子模式自身的限制。报告中的 ok 表示测试通过，片段编译表中的 compiled 表示编译器是否接受。',
        '## 更新与复验',
        '在知识库目录打开 PowerShell。第一条命令只核对现有数据和源文件指纹，第二条附加复验模拟场景与剪贴板往返，第三条重新运行离屏验证并重建本目录的生成物。',
        '```powershell\npy -3.11 -B tools/run.py --check\npy -3.11 -B tools/run.py --verify\npy -3.11 -B tools/run.py --rebuild\n```',
        '从同级 XM源码、XM工作流编辑器/启动器 和 xm_mcp 读取当前版本的定义。规则按类、函数、常量和指定范围内的唯一语句定位，来源找不到或出现歧义时停止生成。默认使用 yolo/compile_env/python 下的解释器，也可用 XM_PYTHON 指定已安装 PySide6 和 jsonschema 的 Python 3.11。仅查阅已生成的知识库无需运行提取工具。',
        '更新版本时先核对 tools/catalog.py 中的语义和 tools/rules.py 中的来源行号，再重建。新增卡片、未知字段或跨版本差异须复核。生成的 JSON 和手册会被重写。测试使用独立临时目录，所有样例均为合成数据，不加载个人工作流。']
    write('README.md','\n\n'.join(out)+'\n')
    rules=['# 连线、参数与工作流规则','[返回目录](../README.md) · [编译诊断](编译诊断.md)']
    for ref in m['rules']:
        d=read(ref['file'])
        rules+=['## '+d['title'],d['summary']+'　[结构化定义和源码依据](../'+ref['file']+')']
        for sect in d['sections']:
            rules+=['### '+sect['title'],'\n'.join('- '+i for i in sect['items'])]
    write('docs/规则.md','\n\n'.join(rules)+'\n')
    diag=['# 编译诊断','[返回目录](../README.md) · [来源](../rules/connections.json)','',
          '|诊断代码|级别|原因|修复|','|---|---|---|---|']
    for d in read('rules/connections.json')['diagnostics']:
        diag.append('|'+ '|'.join([d[k].replace('|','&#124;') for k in ['code','severity','cause','fix']])+'|')
    write('docs/编译诊断.md','\n'.join(diag)+'\n')
    nav=['# 录制卡 · 寻路参数','[返回录制](录制.md) · [查看原始结构](../cards/录制.json)','',
        '按面板与引擎分组。「已验证」表示已核对离屏面板读写，未验证实际寻路。仅引擎定义的选项应保留配置。范围为控件接收范围，不代表算法有效区间。','']
    cfg=cards['录制']['fields']['寻路设定']['children']
    for group in dict.fromkeys(f['origin'] for f in cfg.values()):
        nav.extend(['## '+group,'','|保存键|名称|引擎默认|取值与条件|状态|','|---|---|---|---|---|'])
        for k,f in cfg.items():
            if f['origin']!=group:
                continue
            options='、'.join(f.get('enum',[])) or '–'.join(map(str,f.get('uiRange',[])))
            nav.append('|'+ '|'.join(['`'+k+'`',f.get('label','—'),code(f['engineDefault']),options+' '+f.get('unit','')+' '+f.get('when',''),f['status']])+'|')
        nav.append('')
    write('docs/寻路参数.md','\n'.join(nav))
    pages=['# 场景手册','[返回目录](../README.md)','以下场景用模拟服务核对分支和动作请求。动作名称是测试预期，不会操作键盘或鼠标。']
    for i,r in enumerate(m['scenarios'],1):
        d=read(r['file'])
        g=d['graph']
        names={n['id']:str(n['id'])+' '+n['type'] for n in g['nodes']}
        pages+=[f"## {i:02}　{r['intent']}",d['description']+'　[查看场景 JSON](../'+r['file']+')']
        edges=[]
        for edge in g['edges']:
            a,b=edge['from'],edge['to']
            edges.append('- '+names[a['node']]+' · '+a['port']+' → '+names[b['node']]+' · '+b['port'])
        pages+=['\n'.join(edges),'\n'.join('- '+x['case']+' → '+(' → '.join(x['actual_actions']) or '无动作') for x in d['validation']['cases'])]
    write('docs/场景手册.md','\n\n'.join(pages)+'\n')

if __name__=='__main__':
    render()
