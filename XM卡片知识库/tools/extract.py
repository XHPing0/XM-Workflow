"""Read XM's current source tree without importing the editor. No eval / exec."""
import ast
import base64
import functools
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
SRC = PROJECT / 'XM源码/mainapp'
PATCH = PROJECT / 'XM工作流编辑器/启动器'
PANELS = dict(zip('启停 中转 OCR 图片 颜色 变化 键盘 鼠标 延迟 录制 系统 组合 顺序 稳定 场景 调用 返回 进度'.split(),
    'start_stop_module data_relay ocr_recognition image_recognition color_recognition change_recognition keyboard_actions mouse_actions delay_interval script_recording system_actions ui ui stability scenes calls calls calls'.split()))
FILES = {}
UNRESOLVED = []
def read(name):
    return json.loads((ROOT/name).read_text('utf-8-sig'))

def write(name, obj):
    path = ROOT/name
    path.parent.mkdir(exist_ok=True, parents=True)
    content = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=2,allow_nan=False)+'\n'
    path.write_text(content,encoding='utf-8',newline='\n')

def relative(p):
    return p.relative_to(PROJECT).as_posix()

def ref(p, line):
    if isinstance(line,str):
        line=source_line(p,line)
    return f'{relative(p)}:{line}'

def panel(m):
    return SRC/('ui_parts/composite.py' if m=='ui' else 'zujian/'+m+'.py')

def constant(n, fallback=None):
    try:
        return ast.literal_eval(n)
    except (ValueError, TypeError, SyntaxError):
        return fallback

@functools.lru_cache(None)
def tree(p):
    data=p.read_bytes()
    FILES[relative(p)] = hashlib.sha256(data).hexdigest()
    t=ast.parse(data.decode('utf-8-sig'),filename=str(p))
    # Resolve only XM's literal string table, retaining the original source coordinates.
    key = next((constant(n.value) for n in t.body if isinstance(n,ast.Assign)
                and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='_afk'),None)
    if p.parent == SRC/'ui_parts' and any(isinstance(n,ast.ImportFrom) and n.level==1 and n.module=='theme'
                                        and any(a.name=='_afd' for a in n.names) for n in t.body):
        key=table(p.with_name('theme.py'),'_afk')
    class Strings(ast.NodeTransformer):
        def visit_Call(self,n):
            if isinstance(n.func,ast.Name) and n.func.id=='_afd' and len(n.args)==1 and isinstance(n.args[0],ast.Constant):
                b=base64.b64decode(n.args[0].value,validate=True)
                try:
                    val=bytes(x^key[i%len(key)] for i,x in enumerate(b)).decode()
                except UnicodeDecodeError:
                    UNRESOLVED.append(ref(p,n.lineno))
                    return n
                return ast.copy_location(ast.Constant(val),n)
            return self.generic_visit(n)
    return Strings().visit(t) if key else t

def assignments(t):
    for n in ast.walk(t):
        if isinstance(n,(ast.Assign,ast.AnnAssign)):
            a=n.targets[0] if isinstance(n,ast.Assign) else n.target
            if n.value is not None:
                yield a,n.value

def named(p,key):
    return next(b for a,b in assignments(tree(p)) if isinstance(a,ast.Name) and a.id==key)

def source_line(p,anchor):
    """Resolve a qualified definition, optionally narrowed to one statement prefix."""
    scope,sep,prefix=anchor.partition(':')
    node=tree(p)
    for name in scope.split('.'):
        choices=[]
        for child in node.body:
            if isinstance(child,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
                if child.name==name:
                    choices.append(child)
            elif isinstance(child,(ast.Assign,ast.AnnAssign)):
                targets=child.targets if isinstance(child,ast.Assign) else [child.target]
                if any(isinstance(t,ast.Name) and t.id==name for t in targets):
                    choices.append(child)
        if len(choices)!=1:
            raise ValueError(f'请复核 {p.name} 的定义 {scope}，匹配 {len(choices)} 处')
        node=choices[0]
    if not sep:
        return node.lineno
    # Restrict matches to real syntax nodes, excluding comments and docstring text.
    lines=source_lines(p)
    matches={n.lineno for n in ast.walk(node) if isinstance(n,(ast.stmt,ast.expr))
             and lines[n.lineno-1].lstrip().startswith(prefix)}
    if len(matches)!=1:
        raise ValueError(f'请复核 {p.name} 的语句 {anchor}，匹配 {len(matches)} 处')
    return matches.pop()

@functools.cache
def source_lines(p):
    return p.read_text(encoding='utf-8-sig').splitlines()

def table(p,key):
    return ast.literal_eval(named(p,key))

def lit(x):
    return 'null' if x is None else {str:'string',bool:'boolean',int:'integer',float:'number',list:'array',dict:'object'}[type(x)]

def globals_index():
    p=SRC/'ui_parts/catalog.py'
    specs=named(p,'NODE_SPECS')
    ui={constant(key):dict(inputs=constant(v.args[1]),outputs=constant(v.args[2]),source=ref(p,key.lineno)) for key,v in zip(specs.keys,specs.values)}
    labels={v:k for k,v in next(ast.literal_eval(b) for a,b in assignments(tree(p)) if isinstance(a,ast.Attribute) and a.attr=='display_to_spec').items()}
    p=SRC/'script_engine/models.py'
    types={a.id:constant(b) for a,b in assignments(tree(p)) if isinstance(a,ast.Name)}
    eng={}
    for n in named(p,'_x4860').elts:
        k,ins,outs=n.elts
        eng[types[k.attr]]=dict(inputs=list(constant(ins)),outputs=list(constant(outs)),source=ref(p,n.lineno))
    if set(ui)!=set(eng) or set(ui)!=set(PANELS):
        raise ValueError(f'需要审查卡片清单，UI {list(ui)}，引擎 {list(eng)}')
    proc=table(PATCH/'number_parameters.py','PROCESSES')
    return ui,eng,labels,proc

def nodes(p, methods=None):
    if not methods:
        yield from ast.walk(tree(p))
    else:
        for f in ast.walk(tree(p)):
            if isinstance(f,ast.FunctionDef) and f.name in methods:
                yield from ast.walk(f)

def as_key(n):
    if isinstance(n,ast.Name):
        return {'PARAM_REC_SPACE':'识别范围坐标系','PARAM_IMG_SPACE':'图片范围坐标系',
                'PARAM_TARGET':'目标窗口','PARAM_ENABLED':'绑定目标窗口'}.get(n.id)
    return constant(n)

def is_params(t):
    return (isinstance(t,ast.Name) and t.id in {'params','relay_params','node_params'}) or (isinstance(t,ast.Attribute) and t.attr=='params')

def stores(p,methods=None):
    for n in nodes(p,methods):
        if isinstance(n,ast.Subscript) and isinstance(n.ctx,ast.Store) and is_params(n.value):
            k=as_key(n.slice)
            if isinstance(k,str):
                yield k,ref(p,n.lineno)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='update' and is_params(n.func.value):
            for kw in n.keywords:
                if kw.arg:
                    yield kw.arg,ref(p,n.lineno)

def reads(p,methods=None):
    for n in nodes(p,methods):
        if not (isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='get'
                and is_params(n.func.value) and n.args):
            continue
        k=as_key(n.args[0])
        if not isinstance(k,str) or k.startswith('__'):
            continue
        obs={'source':ref(p,n.lineno)}
        if len(n.args)>1:
            sentinel=object()
            v=constant(n.args[1],sentinel)
            if v is sentinel:
                obs['expression']=ast.unparse(n.args[1])
            else:
                obs['fallback']=v
        yield k,obs

def runtime(t):
    folder=SRC/'script_engine'
    sd=folder/'services'
    if t in ('调用','返回','进度'):
        yield from reads(folder/'contracts.py',{'调用':['call_options','result_ports'],
                         '返回':['validate_return'],'进度':['progress_options']}[t])
    if t=='场景':
        yield from reads(folder/'scenes.py')
        yield from reads(folder/'executors/scenes.py')
    if t=='稳定':
        yield from reads(folder/'stability.py')
    if t in ('图片','OCR','颜色','变化'):
        fs={'图片':('_recognize_image',),'OCR':('_recognize_ocr',),'颜色':('_recognize_color','_recognize_color_range'),
            '变化':('_recognize_change','_recognize_change_appear','_recognize_direction')}
        yield from reads(sd/'recognition.py',fs[t])
        if t=='图片':
            yield from reads(sd/'recognition.py',['_xc21c','_xa112','_yolo_match_region','_x2d38'])
        if t=='OCR':
            yield from reads(sd/'recognition.py',['_x3a21'])
        if t in ('OCR','图片'):
            yield from reads(folder/'executors/default.py',['_regex_click_if_enabled'])
    if t in ('鼠标','键盘'):
        yield from reads(sd/'input_actions.py',['_run_mouse' if t=='鼠标' else '_run_keyboard'])
        yield from reads(folder/'executors/default.py', ['_action'])
    if t=='录制':
        yield from reads(sd/'recording.py')
    if t=='系统':
        yield from reads(sd/'system.py')
    if t=='启停':
        yield from reads(folder/'manager.py')
        yield from reads(folder/'hotkeys.py')
    if t=='中转':
        yield from reads(folder/'parameters.py')
        yield from reads(PATCH/'number_parameters.py', ['validate','apply_numeric'])
        yield from reads(PATCH/'time_parameters.py',['validate','relay'])
    if t=='延迟':
        yield from reads(folder/'executors/default.py',['_delay'])
        yield from reads(PATCH/'time_parameters.py',['execute_time_delay'])
    if t in ('组合','顺序'):
        yield from reads(folder/'executors/default.py',['_members'])
        if t=='组合':
            yield from reads(folder/'combination.py')

def scan(t):
    p=panel(PANELS[t])
    fields={}
    enums={}
    def add(k,kind,r):
        a=fields.setdefault(k,{}).setdefault(kind,[])
        if r not in a:
            a.append(r)
    def save(path,only=None):
        for k,r in stores(path):
            if only is None or k in only:
                add(k,'save',r)
    if t in ('调用','返回','进度'):
        keys = {'调用':{'workflow_id','revision','inputs','outputs','results','timeout_ms','retries','retry_delay_ms'},
                '返回':{'result','values'},'进度':{'key','operation','amount','require_scene','checkpoint_id'}}
        save(p,keys[t])
    elif t not in ('组合','顺序'):
        save(p)
        for k,o in reads(p):
            add(k,'uiRead',o)
    else:
        fields_to_save={'成员','成员设置','成员ID','成员显示','成员批注'}
        save(p,fields_to_save)
        for module in ('rows','node_ports','scene_merge','graph_scene'):
            save(SRC/'ui_parts'/(module+'.py'),fields_to_save)
        if t=='组合':
            save(panel('combination'))
    if t=='录制':
        save(panel('pathfinding_recording'))
    if t in ('延迟','中转'):
        save(PATCH/'time_parameters.py', {'时间规则'} if t=='中转' else {'延迟模式','使用传入参数','备用时长','目标时间'})
        if t=='中转':
            save(PATCH/'number_parameters.py')
    if t in ('键盘','鼠标'):
        save(panel('post_wait'))
    if t in ('键盘','鼠标','延迟','OCR','图片','颜色'):
        save(panel('interface_editor'),{'bindings'})
    if t in ('OCR','图片','变化','颜色','键盘','鼠标','录制','稳定','场景'):
        save(panel('window_target_selector'))
        for k,o in reads(panel('window_target_store')):
            add(k,'engineRead',o)
    if t in ('图片','OCR','颜色','鼠标','键盘'):
        path=SRC/'xm_control/fusion_vision_fields.py'
        runtime_profile=SRC/'script_engine/capture_profile.py'
        keys=['窗口来源']+(['范围来源'] if t in ('图片','OCR','颜色') else [])
        if t=='图片':
            keys.append('原图精确匹配')
        for key in keys:
            # The compact forms commit partial dictionaries through Form.edit.
            line=min(n.lineno for n in ast.walk(tree(path)) if isinstance(n,ast.Dict)
                     and any(constant(k)==key for k in n.keys))
            add(key,'save',ref(path,line))
        for n in tree(runtime_profile).body:
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name):
                marker=n.targets[0].id
                if marker=='WINDOW_MODES':
                    enums['窗口来源']=list(constant(n.value))
                if marker=='REGION_MODES' and '范围来源' in keys:
                    enums['范围来源']=list(constant(n.value))[:2]+{'图片':[],'OCR':['使用上一步结果'],'颜色':['按点取色']}[t]
    save(PATCH/'breakpoint_debug.py',{'调试断点'})
    if t not in ('启停','中转','系统','延迟','返回'):
        save(panel('loop_settings_dialog'),{'循环设置'})
    for k,o in runtime(t):
        add(k,'engineRead',o)
    if t not in ('组合','顺序'):
        for a,b in assignments(tree(p)):
            if not (isinstance(a,ast.Subscript) and is_params(a.value)):
                continue
            k=as_key(a.slice)
            for call in ast.walk(b):
                if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id in ('lv_rev','rev') and len(call.args)>1:
                    vals=constant(call.args[1])
                    if k and vals and isinstance(vals,(list,tuple)):
                        enums[k]=list(vals)
    return fields,enums

def nav_fields():
    p=panel('navigation/playback')
    cfg=named(p,'DEFAULTS')
    pan=panel('pathfinder_playback_panel')
    groups=table(pan,'_GROUP_MODE')
    spec=named(pan,'_SPEC')
    lang={}
    for d in ast.walk(tree(panel('lang_table'))):
        if isinstance(d,ast.Dict):
            for key,v in zip(d.keys,d.values):
                k=constant(key)
                if isinstance(k,str) and k.startswith('pf_') and isinstance(constant(v),str):
                    lang.setdefault(k,constant(v))
    out={}
    for k,v in zip(cfg.keys,cfg.values):
        key=constant(k)
        x=table(panel('navigation/icon_ncc'),v.attr) if isinstance(v,ast.Attribute) else ast.literal_eval(v)
        unit=next((u for suffix,u in [('_px_s','px/s'),('_deg_s','°/s'),('_deg','°'),('_px','px'),('_s','s'),('_hz','Hz')] if key.endswith(suffix)),None)
        out[key]=dict(type=lit(x),engineDefault=x,source=ref(p,k.lineno),origin='引擎选项，保留原值',status='仅源码确认')
        if unit:
            out[key]['unit']=unit
    for group in spec.elts:
        g=constant(group.elts[0])
        for row in group.elts[2].elts:
            key,kind,label,tip,arg=row.elts
            k=constant(key)
            if k not in out:
                raise ValueError(f'未登记寻路字段 {k}')
            item=out[k]
            item.update(origin=lang.get(g,g),label=lang.get(constant(label),constant(label)),panel=ref(pan,row.lineno))
            if g in groups:
                item['when']='move_mode='+groups[g]
            if constant(kind)=='choice':
                item['enum']=[a for a,_ in constant(arg)]
                item['labels']=[lang.get(b,b) for _,b in constant(arg)]
            elif isinstance(arg,ast.Tuple):
                item['uiRange']=[table(pan,a.id) if isinstance(a,ast.Name) else constant(a) for a in arg.elts[:2]]
    for k in ('yolo_icon_model','yolo_icon_class','yolo_icon_conf'):
        out[k].update(origin='YOLO 图标检测',panel=ref(pan,1414))
    return out

def image_site(call, argument=None):
    path=panel('image_recognition')
    matches=[n.lineno for n in nodes(path) if isinstance(n,ast.Call) and ast.unparse(n.func)==call
             and (argument is None or any(ast.unparse(a)==argument for a in n.args))]
    if len(matches)!=1:
        raise ValueError(f'需要复查图片参数控件 {call} {argument}')
    return matches[0]


# Field to the construction site of the matching Qt validator. Fail on layout drift.
RANGE_SITES = {
    '延迟':{147:'时长 抖动最小值 抖动最大值 备用时长'},
    '键盘':{484:'延迟ms',494:'执行时长',511:'GCD时长',557:'延迟抖动ms'},
    '鼠标':{292:'延迟',308:'长按时长',324:'GCD时长',377:'延迟抖动ms',481:'平移像素',485:'抖动像素',
            677:'X轴偏移最小值',693:'X轴偏移最大值',730:'Y轴偏移最小值',746:'Y轴偏移最大值'},
    '中转':{238:'X轴偏移 Y轴偏移',290:'处理值'},
    '颜色':{1629:'R容差 G容差 B容差'},
    '变化':{304:'确认帧数',314:'超时秒数',408:'最小位移px'},
    '图片':{image_site('self.batch_threshold_input.setRange'):'批量截图阈值',
          image_site('QIntValidator','self.batch_duration_edit'):'批量截图时长',
          image_site('self.yolo_conf_spin.setRange'):'YOLO置信度'},
    '系统':{438:'计时时长',448:'大小宽',454:'大小高',466:'背景透明度',478:'边框粗细',496:'位置X',500:'位置Y',517:'提示音提前秒',534:'连出秒'}}

def numeric(n):
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
        return -numeric(n.operand)
    if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Pow) and constant(n.left)==10 and constant(n.right)==9:
        return 10**9
    if type(constant(n)) not in (int,float):
        raise ValueError('需复查数值表达式 '+ast.unparse(n))
    return constant(n)

def verify_ranges(t, fields):
    p=panel(PANELS[t])
    sites=RANGE_SITES.get(t,{})
    matches=set()
    for n in nodes(p):
        if not isinstance(n,ast.Call) or n.lineno not in sites:
            continue
        op=ast.unparse(n.func).split('.')[-1]
        if op not in ('setRange','QIntValidator','_build_int_input_row'):
            continue
        args=n.args[1:] if op=='_build_int_input_row' else n.args
        limits=[numeric(a) for a in args[:2]]
        for k in sites[n.lineno].split():
            if limits!=fields[k]['uiRange']:
                raise ValueError(f'{t} {k} 范围变化 {limits}')
            fields[k]['evidence']['range']=ref(p,n.lineno)
        matches.add(n.lineno)
    if set(sites)!=matches:
        raise ValueError(f'{t} 需要重新定位参数控件 {set(sites)-matches}')
    if t=='鼠标':
        for k,n in [('平移速度',492),('移动平滑度',611)]:
            fields[k]['evidence'].update(range=ref(p,n),speedLimit=ref(panel('hardware_detect'),70))

if __name__=='__main__':
    print(globals_index()[2])
    for t in PANELS:
        f,e=scan(t)
        print(t,' '.join(k for k,v in f.items() if 'save' in v),'| 只读',' '.join(k for k,v in f.items() if 'save' not in v))
    print('寻路参数',len(nav_fields()),UNRESOLVED)



