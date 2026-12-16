"""Reviewed semantics. Dictionaries use the spelling of *stored* XM parameters."""
from extract import PATCH, SRC, table, panel, nav_fields, ref

P = '前台模式'
B = '后台模式'
RECT = '100,80,240,64'
DRIVERS = table(panel('keyboard_actions'),'_INJECT_MODE_FRONT_OPTIONS')
JUDGE = table(panel('change_recognition'),'_x05cd')
FILES = {'name':'模板名，单张截图的相似度百分比编码为名称末尾 -N，无后缀按 100',
         'file_base':'文件基名','subfolder':'模板所在子目录','saved_path':'由 XM 管理的实际资源路径'}
SAMPLE = {'name':'示例-90','file_base':'示例','subfolder':'单张截图','saved_path':'图片存储/示例/单张截图/示例.png'}
TEXT = dict(识别范围=RECT,识别文本='确定')
CLK = dict(操作模式='提取文字',识别范围=RECT,参数传出=True,传输结果文本=True)
TIMER = dict(操作类型='构建计时器',计时时长=3)
PROFILES = {}

def profile(name,category,aka,purpose,logic,packet,resources,minimum,typical,bad,why,src):
    PROFILES[name]=dict(category=category,aliases=aka.split(),purpose=purpose,behavior=logic,
        transfer=packet,resources=resources,examples=dict(minimal=minimum,typical=typical,
        invalid={'params':bad,'reason':why}),sources=[ref(SRC/(f+'.py'),site) for f,site in src])

REC='script_engine/services/recognition'
ACT='script_engine/services/input_actions'
EX='script_engine/executors/default'
profile('启停','流程控制','起点 开始 启动 热键','建立唯一的流程起点，支持立即启动和热键控制。',
 '完整流程恰有一个启停。从启动口连入第一张执行卡的入口，直接启动时面板移除热键专用字段。','无参数输入或输出。','热键方式需配置有效且不冲突的触发键。',
 {'启停控制':'直接启动'},dict(启停控制='热键控制',启停热键='键盘单键',启停模式='点击',启停按键='F8'),
 dict(启停控制='热键控制',启停热键='键盘单键',启停按键=''),'键盘触发没有指定按键。',[('script_engine/manager','EngineManager.run_script'),('script_engine/hotkeys','HotkeySpec.from_params')])
profile('中转','数据','参数中转 计算 转换 偏移','对传入范围、坐标、文本或数值进行一次变换，可串联。',
 '下游消费参数时才求值。按字段类型应用变换，时间转换附加元数据，数值模式支持数字和纯数字文本。','参数 → 参数。需由上游识别卡输出对应字段，消费卡另接流程线。','无外部文件。',
 dict(传入参数类型='文本',数据处理方式='文本前缀',文本前缀='编号'),dict(传入参数类型='数值',数据处理方式='算式计算',计算算式='(x+10)/2'),
 dict(传入参数类型='数值',数据处理方式='时间转换'),'时间转换要求文本输入。',[('script_engine/parameters','validate_relay_params'),('script_engine/session','ScriptSession._resolve_input'),('script_engine/number_parameters','install_engine.validate'),('script_engine/time_parameters','install_engine.relay')])
profile('OCR','识别','文字识别 读字 文本判断 文字提取','读取矩形内的文字，按内容分支、传出结果或点击区域中心。',
 '判断结果模式按比较器和反向判断选择正则或负则。提取文字模式清空识别文本，使用版本扩展的提取语义。正则点击在命中且有中心时执行。',
 '启用传入参数时要求恰好一个矩形。可输出 recognition_rect、range_center、text。中心取整个识别区域中心，不能定位到单个词。','OCR 模型与可用画面。后台识别需有效的窗口绑定。',
 TEXT,CLK,dict(使用传入参数=True,操作模式='判断结果',识别文本='确定'),'未接入唯一的矩形参数时失败。',[(REC,'RecognitionService._recognize_ocr'),(REC,'_x3a21'),(EX,'DefaultNodeExecutor._regex_click_if_enabled'),('script_engine/time_parameters','install_engine.match')])
profile('图片','识别','找图 图像识别 模板匹配 原图精确匹配 视觉工作台 YOLO','用模板或已配置的 YOLO 模型识别目标并分支。',
 '模板匹配可启用原图精确匹配，按原始大小比较彩色像素。单张新模板默认相似度 90，批量截图阈值控制采集帧变化量。','可输出识别矩形、结果矩形、结果中心。给 OCR 传输时只选一个矩形，给鼠标传输时选择中心。',
 '模板需指向实际图片，YOLO 需要可载入的模型及对应类别。示例路径仅作占位。',
 dict(识别范围=RECT,图片列表=[SAMPLE]),dict(识别范围=RECT,截图模式='YOLO模型',识别引擎='YOLO模型',YOLO模型='示例模型',YOLO目标类别=['按钮'],YOLO置信度=35,参数传出=True,传出结果图片中心位置=True),
 dict(截图模式='YOLO模型',YOLO模型=''),'缺少模型。',[(REC,'_xa112'),(REC,'RecognitionService._recognize_image'),('zujian/image_recognition','ImageRecognitionSettingsDialog._with_default_single_shot_similarity'),(EX,'DefaultNodeExecutor._regex_click_if_enabled')])
profile('颜色','识别','找色 比色 单点 多点 多次取色','按坐标或区域检查颜色，应用 RGB 容差。',
 '有有效识别范围时走区域识别，否则逐点匹配。多点颜色用 丨 分组，多次取色可在一组内以逗号列候选色。','输出正则、负则、条件。内部结果包含点位也不代表有参数输出端口。','需要与画面坐标系一致的色值及位置。',
 dict(坐标='120,90',颜色='#12AB34'),dict(取色模式='多点取色',坐标='120,90丨125,95',颜色='#12AB34丨#FFFFFF',R容差=5,G容差=5,B容差=5),
 dict(坐标='',颜色='#123456'),'未提供坐标或有效范围。',[(REC,'RecognitionService._recognize_color'),(REC,'_parse_color_groups')])
profile('变化','识别','侦测 变化检测 方向检测 状态变化','在轮询窗口中判断状态迁移、目标消失或移动方向。',
 '出现只用目标条件，目标消失只用基础条件，新状态使用两者。方向侦测使用可定位的目标，位移按相邻有效帧计算。',
 '方向侦测开启输出中心坐标后，可用参数线传出一个已确认的当前点。消失、超时或无有效坐标时跳过依赖该点的动作。','按侦测类型准备颜色、文字、模板或模型。方向侦测不支持文字。',
 dict(侦测模式='变化侦测',侦测类型='文字',识别范围=RECT,目标状态='目标消失',基础条件={'判断模式':'包含','识别文本':'加载中'},超时模式='限时',超时秒数=5),
 dict(侦测模式='变化侦测',侦测类型='文字',识别范围=RECT,目标状态='新状态',基础条件={'判断模式':'包含','识别文本':'加载中'},目标条件={'判断模式':'包含','识别文本':'已完成'},轮询间隔ms=200,确认帧数=2,超时模式='限时',超时秒数=10),
 dict(侦测模式='方向侦测',侦测类型='文字'),'方向侦测无法使用文字定位，界面会改回图片。',[(REC,'RecognitionService._recognize_change'),(REC,'RecognitionService._recognize_direction'),('zujian/change_recognition','ChangeRecognitionSettingsDialog._sync_ui_visibility')])
profile('键盘','操作','按键 热键组合 打字 文本输入','发送单键、组合键或输入文本。',
 '输入文本保存文本和参数开关，清除按键与按键计时字段。组合按键不保存单键执行方式。条件口可约束执行。','文本模式消费一个 TextValue，未传递时使用静态文本。无参数输出。','依赖输入模式、目标窗口及所选输入通道。',
 dict(按键='F'),dict(按键类型='输入文本',使用传入参数=True,文本=''),dict(按键类型='组合按键',按键=''),'空字符串不是组合键。',[(ACT,'InputActionService._run_keyboard'),('zujian/keyboard_actions','KeyboardActionsSettingsDialog._save_to_node')])
profile('鼠标','操作','单击 双击 移动 滚轮 拖动','执行鼠标按键、定位、滚动或视角平移。',
 '非视角操作可使用移动坐标或输入点。平滑和闪现选项的取值与转动模式不同。按住和松开需考虑配对。','接入一个 PointValue 后使用点坐标。普通控制线只决定执行顺序。','后台模式需窗口绑定。平滑速度依赖当前环境。',
 dict(执行方式='移动',移动坐标='120,90'),dict(执行方式='单击',按键='左键',使用传入参数=True,移动方式='平滑',移动平滑度=60),
 dict(执行方式='移动',移动坐标='120'),'坐标缺少 Y 值且无上游点，可能回退到 (0,0)。',[(ACT,'InputActionService._run_mouse'),('zujian/mouse_actions','MouseActionsSettingsDialog._save_to_node')])
profile('延迟','时间','等待 间隔 暂停 倒计时','按固定时长、随机范围、当天时间或传入的时间结果等待。',
 '指定时间已过立即继续。参数延迟在卡片开始时读取一次，转换无效时依次取备用时长、时长、1000 毫秒。0 有效。','只有参数延迟消费 time_conversion 元数据。仍需入口线，未连接参数与转换失败的处理不同。','指定时间使用运行电脑本地时钟。',
 dict(延迟模式='固定延迟',时长=500),dict(延迟模式='参数延迟',使用传入参数=True,备用时长=1000),dict(延迟模式='随机延迟',抖动最小值=800,抖动最大值=500),'下限超过上限。',[(EX,'DefaultNodeExecutor._delay'),('script_engine/time_parameters','execute_time_delay'),('script_engine/time_parameters','install_engine.compile_params')])
profile('录制','操作','回放 键鼠录制 寻路 3D寻路录制','根据现有键鼠录制或寻路路线资源回放。',
 '普通录制按数据名及工作流资源目录定位 .jslz。寻路录制区分大地图与路线，回放配置由默认表叠加卡片设定。','支持流程、条件与循环入口，不提供通用参数口。','需要真实录制资源。寻路依赖路线、捕捉区域、图标或模型等，2D 设置还需导航盘。',
 dict(录制数据名='示例片段'),dict(录制数据名='示例片段',录制配置={'mode':'仅键盘','scope':'屏幕全局','coord':'相对屏幕'},注入模型='普通键鼠'),
 dict(录制类型='3D寻路录制',寻路录制路径=''),'没有可回放的路线文件。',[('script_engine/services/recording','_resolve_jslz_path'),('script_engine/services/pathfinding','run_pathfinding_recording'),('zujian/pathfinding_recording','PathfindingRecordingDialog._write_node_params')])
profile('系统','操作','系统操作 计时器 播报','选择计时器、音频播报、程序管理或电源操作。',
 '六种操作互斥。计时时长用秒计，提前连出会缩短等待。程序、进程、电源操作具有外部副作用，必须明确用户意图，测试不执行。','支持条件口和流程入口，无参数输入。','程序、音频必须可访问，进程目标来自当前设备。',TIMER,dict(**TIMER,计时方式='倒计时',提示音播报=False,到时连出=True,连出秒=2),
 dict(操作类型='语音播报',音频文件=''),'缺少音频文件。',[('script_engine/services/system','SystemActionService.execute_system'),('zujian/system_actions','SystemActionsSettingsDialog._save_to_node')])
profile('组合','容器','并行识别 多条件 全部 任一 至少N项 取反 时序 连续命中','同一轮判断多项条件，默认全部满足，支持任一、计数、持续和时序。',
 '组合支持图片、颜色、OCR、变化。变化成员按轮采样，建议设置限时。','动态输入输出按成员从 1 编号。参数端口依成员实际能力产生。','继承每个成员的图片、模型或识别区域需求。',
 dict(成员=['OCR','颜色'],成员设置=[TEXT,{'颜色':'#FFFFFF','坐标':'1,2'}]),dict(成员=['OCR','图片'],成员设置=[TEXT,{'图片列表':[SAMPLE],'识别范围':RECT}],成员ID=['A001','A002']),
 dict(成员=['OCR','键盘'],成员设置=[TEXT,{'按键':'A'}]),'组合只接受识别条件。',[(EX,'DefaultNodeExecutor._composite'),(EX,'DefaultNodeExecutor._output_packet'),('script_engine/compiler','_x14d8')])
profile('顺序','容器','顺序编组 动作序列','按成员顺序执行键盘、鼠标、延迟、系统操作。',
 '可对整组或指定成员设置条件。成员设置和成员列表按下标对齐，执行完毕走出口。','整组条件与 #N 条件不同，参数通过 #N 参数传给指定成员。','继承成员的窗口、输入设备或文件依赖。',
 dict(成员=['延迟','延迟'],成员设置=[{'时长':100},{'时长':200}]),dict(成员=['键盘','延迟','键盘'],成员设置=[{'按键':'A'},{'时长':500},{'按键':'B'}]),
 dict(成员=['键盘','延迟'],成员设置=[{}]),'成员设置长度与成员数量不同。',[(EX,'DefaultNodeExecutor._sequence'),(EX,'DefaultNodeExecutor._members'),('script_engine/compiler','_x1903')])

profile('稳定','流程控制','等待画面稳定 等待变化 连续出现 目标消失 加载完成','在指定区域等待变化、稳定或目标状态。',
 '默认先变化后稳定。变化对比基线，稳定对比相邻有效帧。忽略区剔除，同帧不累计。仅稳定不保证目标存在。',
 '出口表示完成，超时与采集失败为独立流程出口。','目标条件引用同图颜色、图片或 OCR 节点，不执行该节点点击。',
 dict(region=[0,0,320,240]),dict(region=[0,0,640,360],ignore=[[540,0,100,50]],mode='change_then_stable',confirm_frames=3),
 dict(region=[0,0,80,60],ignore=[[0,0,80,60]]),'ignore 覆盖全部区域。',[('script_engine/stability','validate'),('script_engine/executors/stability','wait')])

profile('场景','流程控制','多场景识别 场景库 优先级 候选 弹窗','同帧检查多个场景，只执行一个胜出分支。',
 '按优先级降序、同级列表顺序选择。高层待确认时不点击下层，未命中可等待或走未知画面。只识别，不执行成员点击。',
 '每行按稳定 branch_id 输出 场景·<branch_id>。另有未知画面、超时和采集失败。判定记录返回命中框与位置。',
 '在 settings.scenes 保存 scene_id、name、revision、recognizers、target_profile 和 assets。引用其他已保存工作流时传 source_id。参见示例 15。',
 dict(candidates=[dict(branch_id='b_net',scene_id='network')]),
 dict(candidates=[dict(branch_id='b_net',scene_id='network',priority=100,confirm_frames=2),
                  dict(branch_id='b_reward',scene_id='reward',priority=80)],poll_ms=200,timeout_ms=15000),
 dict(candidates=[]),'至少启用一个候选。',[('script_engine/scenes','validate'),('script_engine/executors/scenes','select_scene')])

profile('调用','流程控制','调用工作流 子任务 子工作流 调用栈','同步调用直接启动的工作流。',
 '按 workflow_id 解析已保存的工作流，运行前冻结版本，拒绝递归和超过八层嵌套。每次调用独立变量。',
 'inputs 为目标字段到常量、{var:变量名} 或 {progress:计数器} 的映射。outputs 将子图返回字段写入父图变量。失败和超时清空本次输出。',
 '使用 xm_list_subworkflows 查 ID 和类型，示例 16 使用包内版本。只读子流程允许有限重试。',
 dict(workflow_id='bag'),dict(workflow_id='bag',inputs={'n':3},outputs={'count':'数量'},results=['完成']),
 dict(workflow_id='',retries=-1),'缺少标识，重试不能为负数。',[('script_engine/contracts','call_options'),('script_engine/executors/calls','execute_call')])
profile('返回','流程控制','返回工作流结果 结束调用 输出参数','在本图结束处交回声明的字段和业务结果。',
 '定义在 settings.contract.outputs 和 results。正常返回结束当前调用，根图返回会结束根任务。',
 '映射支持字面值、变量与进度。敏感信息只用 reference 类型的 ref:名称。','无需外部操作。',
 dict(values={}),dict(result='完成',values={'count':3}),dict(values=[]),'values 应为对象。',
 [('script_engine/contracts','validate_return'),('script_engine/executors/calls','return_values')])
profile('进度','流程控制','记录任务进度 检查点 完成次数','记录已验证的业务进度和恢复检查点。',
 '仅在本次运行中有效。可要求最近确认的场景。确认失败时走未验证，不改变计数。','返回值映射可按 progress 字段读取当前计数。',
 '请接到任务完成信号之后，防止无效操作重复计数。',dict(key='完成次数'),dict(key='完成次数',operation='increment',amount=1,checkpoint_id='下一步'),
 dict(key='完成次数',operation='increment',amount=0),'增量必须为正。',[('script_engine/contracts','progress_options'),('script_engine/call_state','Group.advance')])


def annotate(t,fields,probe):
    """Describe constraints that require context beyond the literal save/load sites."""
    def put(keys, **values):
        for k in keys.split():
            fields[k].update(values)
    def when(keys,text):
        put(keys,when=text)
    def need(keys,text):
        put(keys,requiredWhen=text)
    def note(keys,text):
        put(keys,meaning=text)
    def number(keys,lo,hi,unit='',kind='integer'):
        put(keys,type=kind,uiRange=[lo,hi])
        if unit:
            put(keys,unit=unit)
    def enum(k,items):
        put(k,enum=items)
    def nested(key,spec,where):
        put(key,children=spec,nestedSource=where)
    put('调试断点',type='boolean',engineDefault=False,role='编辑器',meaning='在编辑器启用断点后按卡片边界暂停。')
    if '循环设置' in fields:
        put('循环设置',type='object',when='回环目标卡，检查回边自身是否保存循环设置',meaning='见 rules/loops.json。终止引用使用节点 ID。')
        nested('循环设置',{'方式':{'type':'string','enum':['次数','时长'],'default':'次数'},
            '值':{'type':'integer','rangeByMode':{'次数':[1,999999],'时长':[1,86400]},'unit':'次或秒'},
            '强制':{'type':'boolean','default':False},'终止':{'type':'object','children':{'启用':'boolean','节点':'string','名称':'string'}}},ref(panel('loop_settings_dialog'),84))
    if '目标窗口' in fields:
        put('绑定目标窗口',type='boolean',meaning='仅在目标窗口有效时与窗口信息一同保存。')
        put('目标窗口',type='object',role='环境提供',requiredWhen='绑定目标窗口=true',meaning='保留编辑器生成的完整绑定对象。不可从另一台电脑复制句柄。')
        nested('目标窗口',dict(hwnd='integer',pid='integer',title='string',class_name='string',process_path='string',bound_at='string',多开='boolean'),ref(panel('window_target_store'),143))
        fields['目标窗口']['children']['xm_capture']={'type':'object','children':dict(size='array',dpi='integer',region='array',preferred='string')}
    if '窗口来源' in fields:
        put('窗口来源',type='string',meaning='工作流使用 settings.capture_default。独立窗口使用卡片的目标窗口。原设置保留原运行环境。键盘与鼠标仅在显式选择工作流时继承。')
    if '范围来源' in fields:
        put('范围来源',type='string',meaning='跟随捕获时使用绑定的裁剪范围。自定义区域填写客户区物理坐标，不得越界。按点取色仅用于颜色卡，使用上一步结果需要 OCR 使用传入参数。')
    if 'bindings' in fields:
        put('bindings',type='object',meaning='可选。允许用入口变量或前序调用输出覆盖受支持字段，按字段名映射变量名。禁止动态程序路径。')
    if t=='调用':
        put('workflow_id',type='string',meaning='从 xm_list_subworkflows 获取稳定工作流编号，不能填显示名称。')
        need('workflow_id','始终')
        put('revision',type='string',meaning='可选，锁定 64 位版本摘要。')
        put('inputs outputs',type='object',meaning='inputs 传值，outputs 把子图输出字段映射到当前图变量。')
        put('results',type='array',meaning='子图声明的业务结果编号列表，输出为 结果·编号。')
        number('timeout_ms',1,86400000,'ms')
        number('retries',0,10,'次')
        number('retry_delay_ms',0,60000,'ms')
    if t=='返回':
        put('values',type='object',meaning='与入口输出约定一致的返回值映射。')
        put('result',type='string',meaning='声明的业务结果 ID，没有声明时留空。')
    if t=='进度':
        put('key checkpoint_id require_scene',type='string',meaning='计数器名、检查点编号、前置场景编号。')
        need('key','始终')
        put('operation',type='string',enum=['increment','set','checkpoint'])
        number('amount',0,2147483647,'次')
    if t=='场景':
        put('candidates',type='array',meaning='最多 32 行。branch_id 唯一，scene_id 指向定义。可设 source_id、revision、priority、enabled、confirm_frames、hold_ms、label。')
        need('candidates','所有模式')
        put('识别模式',type='string',enum=[P,B])
        put('tie_breaker',type='string',enum=['list_order'],meaning='优先级相同时按声明顺序。')
        put('on_no_match',type='string',enum=['wait','unknown'],meaning='未命中时继续等待或走未知画面。')
        number('poll_ms',10,60000,'ms')
        number('timeout_ms',1,86400000,'ms')
        number('cooldown_ms',0,86400000,'ms')
    if t=='稳定':
        put('mode',type='string',enum=['change_then_stable','stable','change','visible','gone_then_stable'])
        note('mode','先变化后稳定、仅稳定、等待变化、目标连续出现或先见目标再消失后稳定。')
        put('region ignore',type='array',meaning='region 为 [x,y,宽,高]。ignore 是同一坐标系下的矩形数组，不能覆盖全部区域。')
        need('region','所有模式')
        put('识别模式',type='string',enum=[P,B])
        put('target_node',type='integer',meaning='同图识别卡节点编号。须使用同一目标，无传入参数，不触发点击。')
        need('target_node','mode=visible 或 gone_then_stable')
        number('interval_ms',10,60000,'ms')
        number('timeout_ms',1,86400000,'ms')
        number('pixel_threshold',0,254,'RGB')
        number('confirm_frames',1,1000,'次')
        number('hold_ms',0,3600000,'ms')
        put('change_threshold stable_threshold',type='number',meaning='在 (0,1] 内，变化阈值需大于稳定阈值。')
        note('confirm_frames','稳定按相邻帧比较次数，默认 3 需要 4 张不同画面。连续出现按命中帧数。')
    if t in ('键盘','鼠标'):
        put('post_wait',type='object',meaning='默认关闭。使用稳定卡配置，沿用动作窗口。先变化模式使用动作前基线，开启后增加超时和采集失败出口，顺序内失败会终止。')
        nested('post_wait',dict(mode='string',region='array',ignore='array',识别模式='string',target_node='integer',
               interval_ms='integer',timeout_ms='integer',pixel_threshold='integer',confirm_frames='integer',
               hold_ms='integer',change_threshold='number',stable_threshold='number'),ref(panel('post_wait'),35))
    if t in ('OCR','图片','颜色','变化'):
        note('识别范围','矩形文本 x,y,w,h，宽高为正。变化的颜色点位模式可使用 x,y。' if t=='变化' else '矩形文本 x,y,w,h，宽高必须为正。')
        put('识别范围',unit='px')
        note('识图模式' if t=='图片' else '识别模式','前台取可见画面，后台依赖可用的绑定窗口。')
    if t in ('OCR','图片','颜色'):
        note('反向判断','将判断结果取反，不能据此假定存在可供点击的匹配点。')
    if t in ('OCR','图片'):
        note('参数传出','控制各输出内容开关，传值还需要连接参数线。')
        note('正则点击','作为流程节点命中且取得中心时点击。画布显示出口，连线仍使用正则。')
        when('正则点击输入模式 正则点击注入模型','正则点击=true')
        note('正则点击注入模型','后台模式仅使用普通键鼠。')
    if t in ('键盘','鼠标'):
        enum('后台注入模式', 'auto top child sync active raw both'.split())
        when('后台注入模式','输入模式=后台模式')
        note('后台注入模式','后台窗口路由值，auto 表示跟随设置。可选项见 worker/shibiecesi/bg_modes.py。')
        note('注入模型','前台按设备选择。后台切换时界面锁定注入模型，默认用普通键鼠。后台注入模式为独立设置。')
        note('GCD时长','动作后等待时间。')
        note('延迟抖动ms','执行前延迟的随机抖动量。')
        number('延迟抖动ms',0,500,'ms','string' if t=='键盘' else 'integer')
    if t=='启停':
        when('启停模式 启停热键','启停控制=热键控制')
        need('启停按键','启停控制=热键控制且启停热键为键盘单键或键盘组合键')
        note('启停按键','组合键用 + 连接。直接启动会删除热键字段。')
    elif t=='中转':
        p=table(PATCH/'number_parameters.py','PROCESSES')
        put('数据处理方式',optionsByInput=p,requiredWhen='使用中转')
        when('X轴偏移 Y轴偏移','数据处理方式=坐标偏移')
        when('范围重塑方式 处理值','数据处理方式=范围重塑')
        number('X轴偏移 Y轴偏移 处理值',-10**9,10**9,'px','string')
        for k in ['文本前缀','文本后缀']:
            when(k,'数据处理方式='+k)
        when('时间规则','数据处理方式=时间转换')
        note('时间规则','倒计时读取分秒或时分秒。正常时间使用当天本地时钟，传给参数延迟。')
        when('计算算式','数据处理方式=算式计算')
        note('计算算式','不超过 512 字符，仅 x、数字、括号、正负号与 + - * / %。需有可转换的数字，除零及非有限结果报错。')
    elif t=='OCR':
        when('判断模式 识别文本','操作模式=判断结果')
        need('识别文本','判断结果需要比较目标时，提取文字会将此项清空')
        need('识别范围','不使用传入矩形时，缺少有效矩形会得到 empty_recognition_rect')
        note('使用传入参数','启用后上游必须恰好提供一个矩形，替代本地识别范围。')
        when('传输识别范围 传输范围中心 传输结果文本','参数传出=true')
        note('传输范围中心','识别范围中心点，非文字边界框。')
    elif t=='图片':
        when('批量截图阈值 批量截图时长','截图模式=批量截图')
        number('批量截图阈值',1,50,'%')
        note('批量截图阈值','采集时的帧变化比例，与模板匹配相似度分开。')
        need('识别范围','使用模板匹配时，YOLO 模式可尝试默认窗口区域')
        put('批量截图时长',uiRange=[1,86400],unit='s',type=['integer','string'],meaning='正整数秒，空串表示手动停止。')
        enum('识别引擎',['模板匹配','YOLO模型'])
        note('识别引擎','原图精确匹配使用模板匹配引擎和独立的布尔配置。')
        put('原图精确匹配',type='boolean',engineDefault=False,when='识别引擎为模板匹配，截图模式非 YOLO模型',
            meaning='使用原始分辨率 RGB 比较，分数为 1 减去归一化均方根误差。模板名末尾 -100 要求未遮蔽像素逐通道一致。')
        note('图片范围','采集模板的矩形 x,y,w,h，识别范围决定搜索区域。')
        put('图片范围',unit='px')
        put('识别范围坐标系 图片范围坐标系',enum=['客户区','屏幕'],role='环境提供')
        put('图片条件序号',type='integer',role='编辑器',meaning='由编辑器分配的序号，避免跨卡片复用。')
        need('图片列表','模板匹配，至少一份实际可解析的模板')
        nested('图片列表',{**{k:{'type':'string','meaning':v} for k,v in FILES.items()},
                     'client_rect':{'type':'array','meaning':'可选，视觉工作台上次截取位置 [x,y,宽,高]，仅用于恢复选区。'}},
                     ref(panel('image_recognition'),3196))
        when('传出识别范围 传出结果图片范围 传出结果图片中心位置','参数传出=true')
        when(' '.join(k for k in fields if k.startswith('YOLO')),'截图模式=YOLO模型')
        need('YOLO模型','使用 YOLO 识别')
        number('YOLO置信度',5,90,'%')
        put('YOLO置信度',engineDefault=25,meaning='界面 5–90，保存和推理按 1–99 限幅。')
        put('YOLO目标类别',type='array',meaning='模型类别名列表，空列表不筛选。')
        put('YOLO显示类别框 YOLO显示类名 YOLO显示置信度 YOLO显示全部目标 YOLO屏幕叠加',type='boolean',role='显示')
    elif t=='颜色':
        number('R容差 G容差 B容差',0,255)
        note('坐标','x,y 文本，多点用 丨 分隔。有效识别范围优先于逐点路径。')
        need('坐标','没有有效识别范围时')
        need('颜色','取色判断')
        note('颜色','建议 #RRGGBB。多点以 丨 分隔，另支持颜色与六位容差拼接。')
        put('X Y 坐标X 坐标Y',role='派生',meaning='首个坐标的兼容副本，使用坐标字段配置。')
        put('_截图区域',type='object',children={'x':'integer','y':'integer','w':'integer','h':'integer'})
        put('_截图区域 _截图数据',role='编辑器',when='多点取色且有预览图',meaning='编辑器保留预览，图像采用 PNG 的 Base64 文本。')
    elif t=='变化':
        need('识别范围','变化侦测颜色时提供点位，方向侦测或图片、文字时需矩形，YOLO 可尝试窗口范围')
        note('批量截图范围','采集模板时的矩形范围，独立于侦测搜索区域。')
        when('批量截图范围','侦测类型=图片')
        note('确认帧数','用于确认侦测结果的帧数。')
        number('确认帧数',1,10,'帧')
        number('超时秒数',1,36000,'s')
        when('超时秒数','超时模式=限时')
        when('判定方向 最小位移px 输出中心坐标','侦测模式=方向侦测')
        number('最小位移px',0,200,'px')
        note('最小位移px','0 表示不加位移门槛，静止不算方向。')
        put('输出中心坐标',type='boolean',role='配置',meaning='仅方向确认成功后输出唯一的当前中心点，不需要另设参数传出。')
        put('侦测类型',optionsByMode={'方向侦测':['图片','颜色','YOLO'],'变化侦测':['图片','颜色','文字','YOLO']})
        note('目标状态','兼容读取目标出现。新图保存为出现。')
        put('轮询间隔ms',unit='ms')
        put('YOLO模型',role='派生',meaning='从目标条件提升供打包，实际识别使用条件内部的模型。')
        need('基础条件','变化侦测的新状态或目标消失')
        need('目标条件','新状态、出现或方向侦测')
        children={'反向判断':{'type':'boolean'},'图片列表':{'type':'array','when':'图片','children':FILES},
          '图片存储子文件夹':{'type':'string','when':'图片'},'YOLO模型':{'type':'string','when':'YOLO'},
          'YOLO目标类别':{'type':'array','when':'YOLO'},'YOLO置信度':{'type':'integer','uiRange':[5,90],'unit':'%','when':'YOLO'},
          '色值':{'type':'string','when':'颜色'}, **{c+'容差':{'type':'integer','uiRange':[0,255],'when':'颜色'} for c in 'RGB'},
          '判断模式':{'type':'string','when':'文字','enum':JUDGE},'识别文本':{'type':'string','when':'文字'}}
        nested('基础条件 目标条件',children,ref(panel('change_recognition'),2428))
    elif t=='键盘':
        when('按键 注入模型 延迟ms 延迟抖动ms GCD时长 执行时长','单一按键或组合按键')
        need('按键','单一按键或组合按键')
        when('执行方式','按键类型=单一按键，组合按键删除该字段')
        when('文本 使用传入参数','按键类型=输入文本')
        need('文本','输入文本且无传入文本')
        number('延迟ms 执行时长 GCD时长',0,10000000,'ms','string')
        note('执行时长','按键持续时间，以十进制文本存储，按住与组合按键均可保存。')
        note('按键','使用 XM 识别的键名，组合例 Ctrl+A。')
    elif t=='鼠标':
        number('延迟 GCD时长 长按时长',0,10**9,'ms')
        number('平移像素',-20000,20000,'px')
        number('抖动像素',0,20000,'px')
        number('平移速度 移动平滑度',1,table(panel('hardware_detect'),'_xc04c'),'步/秒')
        note('平移速度 移动平滑度','默认取屏幕刷新率的三倍，有上限。面板使用 60 Hz 样本。')
        when('移动坐标','未使用传入参数，执行移动或左、右键操作，且非松开、视角模式')
        when('按键','执行方式不为移动、左右视角或上下视角')
        when('长按时长','单击或双击，且不是滚轮')
        when('延迟','非视角操作')
        when('平移速度','左右视角或上下视角，转动模式=平滑移动')
        when('平移像素 抖动像素 按住左键 按住右键 转动模式','执行方式为左右视角或上下视角')
        when('移动平滑度 随机轨迹','移动方式=平滑')
        note('移动坐标','文本 x,y。非视角模式可由传入点代替。缺少有效坐标时移动可能落到 (0,0)，前台点击可能沿用光标当前位置。')
        note('使用传入参数','上游提供唯一 PointValue。未解析到有效点时注意本地坐标回退。')
        number('X轴偏移最小值 X轴偏移最大值 Y轴偏移最小值 Y轴偏移最大值',0,10**9,'px')
        note('X轴偏移最大值 Y轴偏移最大值','同一轴的最大值不应小于最小值。')
    elif t=='延迟':
        when('时长','延迟模式=固定延迟')
        when('抖动最小值 抖动最大值','延迟模式=随机延迟，下限不得大于上限')
        number('时长 抖动最小值 抖动最大值 备用时长',0,10**9,'ms')
        when('目标时间','延迟模式=指定时间')
        need('目标时间','指定时间，使用本地 HH:mm:ss')
        when('备用时长','延迟模式=参数延迟')
        put('备用时长',engineFallbackOrder=['备用时长','时长',1000])
        put('使用传入参数',meaning='参数延迟必须为 true，其他模式写入 false。')
    elif t=='录制':
        put('录制类型',enum=['键鼠录制','3D寻路录制'],meaning='普通录制可省略。寻路模式另有路线文件。')
        put('注入模型',enum=DRIVERS,meaning='特定拖动模式选项可能收窄。')
        when(' '.join(k for k in fields if k.startswith('寻路')),'录制类型=3D寻路录制')
        put('寻路设定 寻路录制配置 寻路按键配置 寻路图标四向',type='object')
        note('寻路按键配置','按键配置先写入引擎默认表，再应用寻路设定。auto_sprint 为真会打开 sprint_enable。')
        note('寻路大地图路径','录制得到的大地图，区别于地图编辑后用于回放的路线。')
        note('寻路图标模板 寻路图标四向','Base64 图标。四向版本为按角度字符串索引的字典。')
        need('寻路录制路径','回放寻路路线 .pfz')
        need('录制数据名','按数据名定位 .jslz 资源')
        cfg={k:{'type':'integer' if k=='interval_ms' else 'boolean'} for k in 'interval_ms filter_move record_wheel record_mod auto_pause_focuslost beep hide_on_record'.split()}
        cfg.update(mode=dict(type='string',enum=['键盘 + 鼠标','仅键盘','仅鼠标']),scope=dict(type='string',enum=['屏幕全局','绑定窗口']),
            coord=dict(type='string',enum=['相对窗口','相对屏幕']),inject_mode=dict(type='string',enum=DRIVERS),min_interval_ms={'type':'integer','when':'硬件缓存有效'})
        nested('录制配置',cfg,ref(panel('script_recording'),3718))
        dims={'x':'integer','y':'integer','w':'integer','h':'integer'}
        nested('寻路录制配置',dict(follow_window='boolean',capture_shape={'type':'string','enum':['circle','rect']},mini_transparent={'type':'boolean','default':True},fps={'type':'integer','enum':[5,10,15],'default':10},
              offset='integer[]',region=dims,rect=dims,nav_disc={'offset':'integer[]','inner_ratio':'number','rot_deg':'number'}),ref(panel('pathfinding_recording'),3763))
        nested('寻路按键配置',{**table(panel('pathfinding_recording'),'DEFAULT_PATH_KEYS'),'自动加速':False},ref(panel('pathfinding_recording'),1976))
        nested('寻路图标四向',{str(a):'string' for a in (0,90,180,270)},ref(panel('pathfinding_recording'),1888))
        nested('寻路设定',nav_fields(),ref(panel('pathfinder_playback'),131))
    elif t=='系统':
        for key,action in [('程序路径','打开程序'),('结束程序','结束进程'),('音频文件','语音播报')]:
            need(key,'操作类型='+action)
        when(' '.join(k for k in fields if k not in ['操作类型','程序路径','结束程序','音频文件','调试断点']),'操作类型=构建计时器')
        number('计时时长 连出秒',1,86400,'s')
        number('提示音提前秒',1,3600,'s')
        number('大小宽',80,4000,'px')
        number('大小高',40,2000,'px')
        number('位置X 位置Y',0,99999,'px')
        number('边框粗细',0,20,'px')
        number('背景透明度',0,100,'%')
        enum('屏幕位置',['正中','自定义位置'])
        put('提示音播报 到时连出',type='boolean')
        when('位置X 位置Y','构建计时器且屏幕位置=自定义位置')
        when('提示音提前秒 提示音文件','构建计时器且提示音播报=true，提示音文件为空使用系统蜂鸣')
        when('连出秒','构建计时器且到时连出=true，执行等待取连出秒和计时时长的较小值')
        note('背景颜色 字体颜色 边框颜色','颜色文本 #RRGGBB。')
        need('操作类型','所有系统操作。避免根据空白界面初值选择动作。')
    elif t in ('组合','顺序'):
        put('成员 成员设置 成员显示 成员ID 成员批注',type='array',meaning='按成员位置对齐。端口从 #1 开始编号。')
        put('成员',itemEnum=['颜色','图片','OCR','变化'] if t=='组合' else ['键盘','鼠标','延迟','系统'],maxItems=32)
        fields['成员'].pop('enum',None)
        need('成员 成员设置','容器必须有成员，两个数组长度一致')
        note('成员设置','每项为同下标成员类型的 params 字典。')
        note('成员显示','显示别名列表，复制卡片时会移除。')
        if t=='组合':
            enum('operator',['all','any','at_least','sequence'])
            note('operator','默认 all。any 任一，at_least 至少 N 项，sequence 限时按顺序。')
            put('negate',type='array',meaning='与成员对齐的布尔数组。true 先取反。无效帧不参与取反。')
            number('min_hits',1,32,'项')
            when('min_hits','operator=at_least，不能超过成员数')
            number('confirm_frames',1,1000,'帧')
            number('hold_ms',0,3600000,'ms')
            when('confirm_frames hold_ms','非时序模式同时满足连续新帧数与经过时间')
            number('sequence_window_ms',1,3600000,'ms')
            when('sequence_window_ms','operator=sequence。每个新帧至多推进一步，超窗清零。')
            number('interval_ms',10,60000,'ms')
            number('timeout_ms',1,86400000,'ms')
            note('timeout_ms','时序和持续模式默认 5000ms。普通组合仍按成员轮询，显式指定总超时可截断轮询。')
    if '图片存储子文件夹' in fields:
        put('图片存储子文件夹',role='派生',meaning='由卡片名称和 ID 生成，不能将样例 P001 作为固定值。')

