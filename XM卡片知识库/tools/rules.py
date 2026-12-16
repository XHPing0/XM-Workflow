"""从 XM 当前源码和编辑器扩展提取跨卡片规则，写入 rules/。

在知识库目录执行 py -3.11 -B tools/rules.py。只解析文本和 Python 语法树，
不导入 XM，不启动工作流。源码变动后须复核人工解释，定位器重新计算行号。
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    from extract import globals_index, ref, source_lines, tree
finally:
    sys.path.pop(0)

APP = "XM源码/mainapp/"
ENGINE = APP + "script_engine/"
UI = APP + "ui_parts/"
MODEL = ENGINE + "models.py"
COMPILER = ENGINE + "compiler.py"
SESSION = ENGINE + "session.py"
EXECUTOR = ENGINE + "executors/default.py"
SERVICES = ENGINE + "services/"
RECOGNITION = SERVICES + "recognition.py"
INPUT = SERVICES + "input_actions.py"
PANEL = APP + "zujian/"
EXT = "XM工作流编辑器/启动器/"
TIME = EXT + "time_parameters.py"
NUMBER = EXT + "number_parameters.py"
CLIP = EXT + "workflow_clipboard.py"


def assignment(module, name):
    """定位模块或类中的常量定义，不执行表达式。"""
    for node in module.body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            return node.value
    raise ValueError(f"找不到定义 {name}")


def refs(*groups):
    return [ref(PROJECT / path, anchor) for path, *anchors in groups for anchor in anchors]


def section(title, *items):
    return {"title": title, "items": list(items)}


def document(title, summary, sources, sections, *, status="仅源码确认", **data):
    return dict(title=title, summary=summary, sources=sources, status=status,
                sections=sections, **data)


def ports():
    ui, engine, _, _ = globals_index()
    for specs in (ui, engine):
        for spec in specs.values():
            spec.pop("source", None)
    if ui.keys() != engine.keys() or len(ui) != 18:
        raise ValueError("卡片清单已改变，请复核端口表和容器规则")
    # 当前扩展会同时更新两个注册表。要求两份赋值都在，再覆盖原始声明。
    for token in ["inputs=('入口', '参数')", "ui.NODE_SPECS['延迟'].inputs = ['入口', '参数']"]:
        if not any(token in line for line in source_lines(PROJECT / TIME)):
            raise ValueError("延迟端口扩展已变化，请复核")
    ui["延迟"]["inputs"] = engine["延迟"]["inputs"] = ["入口", "参数"]
    if ui != engine:
        raise ValueError("端口冲突集合已变，请复核")
    matrix = {}
    for name in ui:
        usable = {side: [port for port in ui[name][side] if port in engine[name][side]]
                  for side in ["inputs", "outputs"]}
        matrix[name] = dict(ui=ui[name], engine=engine[name], common=usable,
                            dynamic=name in ["组合", "顺序", "场景", "调用"])
    return document(
        "端口名称与双端声明",
        "流程、条件与数据端口。生成连线前检查画布与引擎的共同声明，再按成员和设置展开端口。",
        refs((UI + "catalog.py", "NODE_SPECS", "ComponentLibraryWidget.__init__:self.display_to_spec ="),
             (UI + "node_ports.py", "NodePorts.build_ports"),
             (UI + "scene_connections.py", "SceneConnections._can_connect_ports"),
             (MODEL, "NodeType", "_x4860", "PortKind", "strip_member_prefix", "resolve_node_ports",
              "_x4860:(NodeType.CHANGE,", "_x4860:(NodeType.STABILITY,"),
             (TIME, "install_engine:models.NODE_SPECS['延迟']", "install_editor:ui.NODE_SPECS['延迟']"),
             (EXT + "test_time_parameters.py", "runtime_checks:assert ui.NODE_SPECS['延迟'].inputs"),
             (EXECUTOR, "DefaultNodeExecutor._output_packet"), (COMPILER, "compile_workflow:if tgt_port not in")),
        [
            section("按方向选择端口",
                    "启停从「启动」发出流程信号。普通步骤由「入口」接收，动作完成后由「出口」继续。",
                    "调用卡按 results 生成「结果·编号」，未单列的业务结果走出口，失败和超时单独分流。返回卡结束本次调用。进度卡未验证时不计数。",
                    "场景按候选的 branch_id 生成「场景·编号」，并有未知画面、超时、采集失败三个固定出口。改名或重排不改变连线。",
                    "稳定卡成功走出口，超时走超时，窗口不可用走采集失败。鼠标和键盘启用 post_wait 后同样增加超时与采集失败出口。",
                    "识别卡命中走「正则」，未命中走「负则」。这里表示两条控制分支，与正则表达式语法无关。",
                    "「循环」是回边专用输入。只有声明了循环口的卡片才可作为循环头。",
                    "「参数」传递数据，「条件」触发按需判断，均须按方向和种类配对。"),
            section("读取端口表",
                    "ui 与 engine 已叠加当前扩展。common 为共同的固定端口。dynamic 为 true 时还要按实例设置计算端口。",
                    "延迟原始输入只有入口，扩展增加参数。即使固定延迟也显示参数口，但参数延迟才消费中转时间结果。",
                    "「侦测」保存为「变化」，方向侦测可开启输出中心坐标，经参数线传给鼠标。"),
        ],
        status="已验证", cards=matrix,
        kinds={"control": ["启动", "入口", "出口", "正则", "负则", "循环", "场景·<branch_id>","结果·<result>","失败","未验证", "未知画面", "超时", "采集失败"],
               "data": ["参数"], "condition": ["条件"]},
        conflicts=[])


FIXES = {
    "invalid_capture": ("默认捕获设置或卡片识别范围无效", "检查绑定窗口、尺寸、DPI 和客户区坐标，选择跟随捕获或在选区内重新框选。"),
    "invalid_dependency": ("依赖、输入输出或检查点无效", "检查调用路径、直接启动入口、参数类型、版本、素材及递归诊断。"),
    "invalid_combination": ("组合设置无效", "核对成员数量、反向标志、阈值、确认帧和顺序窗口。"),
    "invalid_stability": ("画面稳定等待配置无效", "核对有效范围、变化与稳定阈值、目标引用及后置参数。"),
    "invalid_scene": ("候选或场景引用无效", "核对 settings.scenes、来源工作流、分支编号和使用的版本。"),
    "invalid_settings": ("工作流设置类型错误", "settings 应为对象。"),
    "invalid_snapshot": ("工作流根值不是对象", "提交含 nodes 和 edges 的图对象，先拆开剪贴板外壳。"),
    "invalid_node_id": ("节点缺少有效 id", "在画布图中为每张卡分配唯一整数 id，并更新引用。"),
    "duplicate_node_id": ("节点 id 重复", "分配新 id，重定向相关边、编组和终止目标。"),
    "missing_node_type": ("节点没有类型", "填写注册表中的 type。"),
    "unknown_node_type": ("类型未注册", "将面板标签换成内部类型，例如把侦测写为变化。"),
    "missing_start_node": ("图中缺少启停", "完整工作流补一个启停并连接启动端口。"),
    "multiple_start_nodes": ("存在多个启停", "保留一个启停，从同一启动端口分出需要的流程。"),
    "no_start_control_edge": ("启停没有发出流程线", "从启动连到第一步的入口。"),
    "malformed_edge": ("连线端点字段缺失", "为 from 和 to 分别补齐 node 与 port。"),
    "duplicate_edge": ("同一组节点和端口重复连线", "合并配置并只保留一条，后续重复线会被跳过。"),
    "unknown_source_node": ("连线起点不存在", "检查 from.node 是否引用有效节点 id。"),
    "unknown_target_node": ("连线终点不存在", "检查 to.node 是否引用有效节点 id。"),
    "unknown_source_port": ("起点没有指定输出", "按引擎和画布共有输出重新连线，核实成员编号。"),
    "unknown_target_port": ("终点没有指定输入", "检查目标类型及其动态输入，保留编号后的空格。"),
    "port_incompatible": ("两端种类不一致", "流程、参数、条件三类线分别连接。"),
    "control_cycle": ("控制图出现无法定位边的环", "检查控制路径，移除误连，重建有明确循环口的回路。"),
    "loop_back_edge": ("控制环中的边未指向循环口", "核对整条回路。保留正常前向入口，只把需要计次的返回线接到循环口。"),
    "loop_port_bad_source": ("循环口来源不合法", "只用出口、正则、负则、超时或采集失败返回循环口。"),
    "loop_port_not_backedge": ("循环输入未形成回路", "确保来源在循环头下游。首次进入应接入口。"),
    "loop_settings_missing": ("循环缺少有效限制", "在回边写入方式及正值，否则不额外重复。"),
    "loop_term_source_missing": ("终止目标不存在", "重新指定同一图中侦测节点的 id，或停用终止检测。"),
    "loop_term_source_type": ("终止目标不支持判断", "选择图片、OCR、颜色、变化或组合。"),
    "uses_param_without_port": ("卡片启用传入参数却没有数据口", "关闭此开关或选择支持参数输入的卡片。"),
    "missing_param_edge": ("需要数据但没有相应参数线", "向具体参数口接入一条数据线，容器按成员编号检查。"),
    "multi_source_data": ("同一参数输入有多个来源", "每个精确输入口仅保留一个来源。"),
    "data_cycle": ("参数依赖形成环", "从实际数据源单向传递，删除回到上游的参数线。"),
    "unsafe_cross_branch_parameter": ("编译器未确认当前分支能取得数据", "检查生产者到消费者的流程路径及按需识别来源，确认各分支都能提供同类型数据。"),
    "invalid_int_param": ("时间字段不满足整数要求", "以毫秒写非负整数，不填写布尔值、小数或单位字符串。"),
    "invalid_random_delay_range": ("随机延迟最小值超过最大值", "令抖动最小值小于或等于抖动最大值。"),
    "invalid_delay_mode": ("延迟模式或其配置无效", "核对四种模式，检查本地目标时间、备用时长及参数延迟开关。"),
    "invalid_relay_params": ("中转类型与处理规则不匹配", "核对传入参数类型、处理方式、时间规则或算式。"),
    "invalid_members": ("成员不是列表", "将成员写成卡片内部类型的数组。"),
    "invalid_member_settings": ("成员设置不是列表", "改成与成员逐项对应的对象数组。"),
    "empty_members": ("容器没有成员", "至少添加一个允许的成员或删除空容器。"),
    "member_length_mismatch": ("成员数与设置数不同", "为每项补齐一个设置对象，没有设置时用空对象。"),
    "invalid_member_title": ("成员名称为空或类型错误", "使用非空的内部类型字符串。"),
    "unknown_member_type": ("成员类型未注册", "按端口表查找正式名称。"),
    "invalid_member_settings_entry": ("单项成员设置不是对象", "按成员顺序将该项改成对象。"),
    "invalid_member_type_for_container": ("容器禁止该类型", "按容器白名单替换，变化可加入组合。"),
    "isolated_node": ("节点完全没有连线", "判断是否专供循环终止引用，否则补线或移除。"),
    "unreachable_node": ("节点无法由启动流程到达", "检查控制路径，并区分仅供条件、参数或终止引用的节点。"),
}


def diagnostics():
    result = {}
    for path in (COMPILER, TIME):
        for node in sorted((n for n in ast.walk(tree(PROJECT/path)) if isinstance(n, ast.Call)),
                           key=lambda n: n.lineno):
            if not (isinstance(node.func, ast.Name) and node.func.id == "make_issue"
                    or isinstance(node.func, ast.Attribute) and node.func.attr == "make_issue"):
                continue
            code = ast.literal_eval(node.args[0])
            sev = next((kw.value.id for kw in node.keywords if kw.arg == "severity"), "SEVERITY_ERROR")
            severity = {"SEVERITY_WARNING": "warning", "SEVERITY_ERROR": "error"}[sev]
            cause, fix = FIXES[code]
            row = result.setdefault(code, dict(code=code, severity=severity, cause=cause, fix=fix, sources=[]))
            if row["severity"] != severity:
                raise ValueError(f"同一诊断码有不同级别 {code}")
            row["sources"].append(f"{path}:{node.lineno}")
    if result.keys() != FIXES.keys():
        raise ValueError(f"诊断码与修复表不一致 {result.keys() ^ FIXES.keys()}")
    return sorted(result.values(), key=lambda r: (r["severity"], r["code"]))


def connections():
    issues = diagnostics()
    counts = {s: sum(x["severity"] == s for x in issues) for s in ("error", "warning")}
    return document(
        "连接约束和编译诊断",
        f"流程、参数、条件各自连线。收录编译器和延迟扩展声明的 {counts['error']} 种错误、{counts['warning']} 种警告及修复建议。",
        refs((UI + "scene_connections.py", "SceneConnections._can_connect_ports"),
             (UI + "graph_scene.py", "GraphScene.deserialize:def pick("),
             (MODEL, "PortKind", "resolve_node_ports"),
             (COMPILER, "_x090d", "_x1d2e", "compile_workflow:if len(start_ids) == 0",
              "compile_workflow:if signature in seen_edge_signatures", "compile_workflow:if src_port not in",
              "compile_workflow:inc = data_in_map.get", "compile_workflow:outgoing_start =",
              "compile_workflow:error_issues =", "_xf2c8:data_in_ports ="),
             (TIME, "install_engine.compile_params:issues.append(models.make_issue('invalid_delay_mode'"),
             (CLIP, "install_editor.paste:for node in created", "install_editor.paste:raise ValueError('无效端点')"),
             (SESSION, "ScriptSession._run_activation:self_loop_key =")),
        [
            section("连接顺序",
                    "完整工作流恰有一个启停，启动至少接一个入口。复制的局部卡片可以不含启停，需放入完整画布后再检查。",
                    "先按节点类型取得实际输出与输入，再按下方配对表检查。成员口先验证完整名称，再提取参数或条件这一基础语义。",
                    "一条流程输出可以分给多个目标。若动作必须先后完成，逐步串联或放入顺序卡。",
                    "四项完全相同的边仅取第一条，后续重复边会产生警告。改变边参数不能区分重复线。"),
            section("如何判断可用",
                    "同色或同类只是第一步。启动和循环同属流程类，但画布不允许启动直连循环。参数线与条件线均不能启动动作。",
                    "编译器按实际端口名精确匹配。画布载入或粘贴时可能回退到首个同语义端口，须核对成员编号以免连接错位。",
                    "错误会引发 GraphCompileError。无错误时警告随执行计划返回。诊断表统计源代码声明的唯一代码，不能用零警告证明资源和现场坐标有效。"),
        ],
        allowed_targets={"启动": ["入口"], "出口": ["入口", "循环"], "正则": ["入口", "循环"],
                         "负则": ["入口", "循环"], "参数": ["参数"], "条件": ["条件"],
                         **{name:["入口","循环"] for name in ("超时","采集失败","未知画面","场景·<branch_id>","结果·<result>","失败","未验证")}},
        edge_key=["from.node", "from.port", "to.node", "to.port"],
        diagnostic_counts=counts, diagnostics=issues)


def parameters():
    return document(
        "参数的生产、转换和消费",
        "参数线按需传递一个数据包。连接同名端口后仍要确认包内字段、数量、来源和坐标空间都符合下游要求。",
        refs((MODEL, "resolve_node_ports"),
             (COMPILER, "_xf2c8:data_in_ports =", "compile_workflow:inc = data_in_map.get",
              "compile_workflow:member_param_checks:", "compile_workflow:data_node_ids =", "_x4a2b", "_x995e"),
             (SESSION, "_xc4e3", "ScriptSession._resolve_input", "ScriptSession._resolve_input:packet = context.get_packet"),
             (EXECUTOR, "DefaultNodeExecutor._recognize", "DefaultNodeExecutor._action",
              "DefaultNodeExecutor._sequence:if param_port in"),
             (ENGINE + "values.py", "ParameterPacket", "is_negative_parameter_source"),
             (ENGINE + "parameters.py", "_x166d", "validate_relay_params", "apply_relay", "RuntimeContext"),
             (RECOGNITION, "RecognitionService._recognize_image:data_transfer =", "RecognitionService._recognize_image:if transfer_result_rect",
              "RecognitionService._recognize_ocr:use_param =", "RecognitionService._recognize_ocr:if transfer_range:",
              "RecognitionService._recognize_ocr:details['matched_result_center'] ="),
             (INPUT, "InputActionService._run_keyboard:if key_type ==", "InputActionService._run_mouse:if not is_pan_mode and input_packet"),
             (SERVICES + "base.py", "unique_point_from_packet"), (NUMBER, "PROCESSES", "parse_formula", "apply_numeric", "install_engine.validate"),
             (TIME, "RULES", "parse_time_text", "execute_time_delay", "install_engine.validate", "install_engine.compile_params"),
             (EXT + "test_time_parameters.py", "runtime_checks.snapshot"), (EXT + "test_editor_extensions.py", "debug_checks:chain_specs =")),
        [
            section("接线与取值",
                    "发起动作需要控制路径。图片和 OCR 设置「参数传出」并选择字段，方向侦测直接勾选「输出中心坐标」。中转只接参数线，由消费者取值时触发。",
                    "同一精确参数输入最多一个来源。启用「使用传入参数」时必须有对应输入和连线，成员设置指向 #n 参数。数据图禁止回环。",
                    "按来源节点 id 和精确输出口读取当前分支中的包。若没有包，支持按需识别的上游会作为条件重新求值。未命中时可能跳过下游动作。",
                    "建议让生产者位于消费者的上游，并检查 unsafe_cross_branch_parameter 警告。关掉「使用传入参数」未必阻止所有取值，彻底停用时应移除数据线。"),
            section("检查数据类型",
                    "图片的识别范围和命中图片范围都是矩形。OCR 启用传入时必须恰有一个 RectValue，同时传两个矩形会报错。",
                    "OCR 的「传输范围中心」输出整个识别矩形的中心。需要精确点击时应缩小识别范围，或选用图片匹配的目标中心。",
                    "鼠标非视角动作优先取唯一 PointValue，取不到时可能回退到手填坐标或当前位置。键盘的「输入文本」使用唯一 TextValue，缺少文本时读取手填文本。"),
            section("中转和时间链",
                    "坐标偏移可同时移动点和矩形。范围重塑可移动点和矩形，但宽高变更只适用于矩形，调整后宽高应保持正值。文本前缀与后缀作用于 TextValue。",
                    "算式计算对数字和纯数字文本逐项处理，算式只用变量 x、数字、括号与 + - * / %。非有限值、除零或没有可计算字段会失败。",
                    "OCR 传输结果文本，经文本中转的时间转换写入 metadata.time_conversion。倒计时按持续时间处理，正常时间指当天钟点，已过则立即继续。",
                    "参数延迟须启用传入。转换无效时取备用时长、时长、1000 毫秒中的首个已配置值。独立的指定时间模式使用本地目标时间。"),
        ],
        max_sources_per_data_input=1, allows_data_cycles=False,
        producer_flags={
            "变化": {"输出中心坐标": {"field": "direction_center", "type": "PointValue"}},
            "OCR": {
                "传输识别范围": {"field": "recognition_rect", "type": "RectValue"},
                "传输范围中心": {"field": "range_center", "type": "PointValue"},
                "传输结果文本": {"field": "text", "type": "TextValue"}},
            "图片": {
                "传出识别范围": {"field": "recognition_rect", "type": "RectValue"},
                "传出结果图片范围": {"field": "matched_image_rect", "type": "RectValue"},
                "传出结果图片中心位置": {"field": "matched_image_center", "type": "PointValue"}}},
        relay_processes=ast.literal_eval(assignment(tree(PROJECT / NUMBER), "PROCESSES")),
        reshape_modes=ast.literal_eval(assignment(tree(PROJECT / ENGINE / "parameters.py"), "_x166d")),
        time_rules=ast.literal_eval(assignment(tree(PROJECT / TIME), "RULES")),
        delay_modes=ast.literal_eval(assignment(tree(PROJECT / TIME), "MODES")),
        example={"control": ["启停.启动 → OCR.入口", "OCR.正则 → 延迟.入口"],
                 "data": ["OCR.参数 → 中转.参数", "中转.参数 → 延迟.参数"],
                 "params": {"OCR": {"操作模式": "提取文字", "参数传出": True, "传输结果文本": True},
                            "中转": {"传入参数类型": "文本", "数据处理方式": "时间转换", "时间规则": "倒计时"},
                            "延迟": {"延迟模式": "参数延迟", "使用传入参数": True, "备用时长": 1000}},
                 "note": "仅展示参数链，OCR 范围需按实际场景设置。"})


def conditions():
    return document(
        "识别分支与条件输入",
        "用正则和负则选择接下来的路径，用条件口决定是否执行已被流程触发的动作。同一条件口接多个来源时任一命中即通过。",
        refs((MODEL, "_x4860", "resolve_node_ports"), (UI + "node_rows.py", "NodeRows._show_decision_controls"),
             (SESSION, "_xd3c4", "ScriptSession._run_activation:if node.node_type in _xd3c4",
              "ScriptSession._evaluate_one_condition", "ScriptSession._evaluate_conditions",
              "ScriptSession._evaluate_conditions:pending.cancel()", "ScriptSession._evaluate_conditions:if errors:"),
             (EXECUTOR, "DefaultNodeExecutor.evaluate_condition", "DefaultNodeExecutor._recognize",
              "DefaultNodeExecutor._regex_click_if_enabled", "DefaultNodeExecutor._composite:result = group.step",
              "DefaultNodeExecutor._sequence:passed, _packet = request.evaluate_condition_port(_",
              "DefaultNodeExecutor._sequence:if condition_port in"),
             (RECOGNITION, "RecognitionService._recognize_ocr:details['matched_result_center'] ="),
             (EXT + "test_editor_extensions.py", "debug_checks:until(lambda: paused(gate, 2), '识别后停在动作前'", "debug_checks:session, services, gate = run([(1, 'OCR'"),
             (EXT + "test_runtime_debug.py", "run_checks:condition = workflow")),
        [
            section("先确认想要的行为",
                    "需要成功和失败时分别走不同步骤，用识别卡的正则、负则输出接下游入口。无需创建名为「判断」的卡，旧界面的真、假控件已禁用。",
                    "需要可选动作，流程接目标入口，识别卡的条件输出接目标条件。条件本身不调度目标。条件不通过时键盘、鼠标、录制、系统跳过动作，仍沿出口继续。",
                    "顺序卡先检查整组条件，再检查各成员自己的条件。某个成员不通过时只跳过该成员。"),
            section("多来源与副作用",
                    "未连接条件时默认通过。单一来源直接求值，多个来源并发求值，首个命中者胜出并尝试取消其余任务。若无人命中且有异常，可能上抛异常。",
                    "多个条件来源不可依赖画布位置或接线顺序决定胜者。要求全部成立时，先用允许的识别卡构成组合，再把组合的条件口接入目标。",
                    "条件求值和终止检测不会执行识别卡的正则点击。直接作为流程卡执行时若启用正则点击并命中且有中心，注意避免又接鼠标造成两次点击。"),
        ],
        sources_allowed=["图片", "OCR", "颜色", "变化", "组合"],
        targets_allowed=["键盘", "鼠标", "录制", "系统", "顺序"],
        evaluation={"zero_sources": True, "multiple_sources": "OR", "composite_members": "AND",
                    "emits_control_on_condition_edge": False, "allows_regex_click": False},
        example={"control": "启停.启动 → 鼠标.入口", "guard": "OCR.条件 → 鼠标.条件",
                 "on_miss": "跳过鼠标动作，仍沿鼠标出口继续。"})


def loops():
    return document(
        "循环回边、次数与终止",
        "循环设置由有效的回边配置优先决定，缺失时读取循环头节点。时长以秒计，次数按回跳判断计数。",
        refs((PANEL + "loop_settings_dialog.py", "LOOP_MODES", "save_loop_settings",
              "_x027c.__init__:self.spin_count.setRange", "_x027c.__init__:self.spin_duration.setRange", "_x027c.result"),
             (UI + "scene_connections.py", "SceneConnections._loop_term_candidates:if tname not in",
              "SceneConnections._loop_term_candidates:out.append((nid, label))", "SceneConnections._open_loop_settings"),
             (COMPILER, "_xdbea", "compile_workflow:if ce.source_node != ce.target_node", "compile_workflow:control_cycles =",
              "compile_workflow:loop_spec_map:", "compile_workflow:_term_source_types ="),
             (SESSION, "ScriptSession._run_activation:spec = self.plan.loop_specs.get(via_loop)",
              "ScriptSession._run_activation:self._reset_node_loop_state(", "ScriptSession._run_activation:if (not self_specs",
              "ScriptSession._run_activation:body_union:", "ScriptSession._run_activation:force_key:",
              "ScriptSession._run_activation:self_loop_key =", "ScriptSession._request:loop_deadline = _s + _val",
              "ScriptSession._loop_continue", "ScriptSession._dispatch_loop_exits", "ScriptSession._ensure_term_watcher",
              "ScriptSession._reset_node_loop_state"),
             (EXECUTOR, "DefaultNodeExecutor._sequence:_deadline ="), (CLIP, "install_editor.paste:failed ="),
             (EXT + "test_runtime_debug.py", "run_checks:loop = workflow")),
        [
            section("配置位置和回路",
                    "首次从入口进入，重试用出口、正则、负则、超时或采集失败回到循环输入。可以是自环，也可从下游返回上游。连到循环口但未形成回路会报错。",
                    "配置放在回边 params.循环设置 中。若方式或值无效，编译器回退到循环头的 params.循环设置。两者都无效时产生警告并按单次执行。",
                    "每条回边按两端节点和端口分别计数。仅设置节点参数不会凭空产生回路。直接返回入口可能形成不受次数限制的控制环。"),
            section("次数、时长与强制",
                    "次数 N 允许计数器从 1 到 N 的回跳。若每次都触发同一自环且没有提前终止，首次执行加 N 次重试，最多 N+1 次。只执行一次应省略回边。",
                    "时长按第一次循环判断起的单调时钟计秒。该限制在循环判断点生效，不承诺中断正在执行的动作。非强制计时下，顺序卡还会检查剩余成员的截止时间。",
                    "普通自环仅在对应输出分支出现时触发。普通动作因条件不通过而跳过时不消耗该自环次数。",
                    "强制自环在限额内优先重复，即使本轮命中的不是连向自环的输出。限制结束才按本轮结果走非自环出口。跨卡循环没有这条强制分支逻辑。"),
            section("终止和退出",
                    "终止.节点存同图节点 id 的字符串形式，名称仅作显示。候选为图片、OCR、颜色、变化或组合。目标缺失或类型错误会有警告。",
                    "启用后用空上下文在后台求值。未命中时等待约 0.6 秒再检查，异常视作未命中。命中后在循环判断时退出，仍应设置有限次数或时长。",
                    "跨卡回边达到限制时，调度循环头指向循环体外的控制连接。不要把这种出口当成最后一次识别命中的证明。"),
        ],
        settings_order=["edge.params.循环设置", "head.params.循环设置"],
        ui_limits={"次数": {"min": 1, "max": 999999, "unit": "次"},
                   "时长": {"min": 1, "max": 86400, "unit": "秒"}},
        termination_sources=["图片", "OCR", "颜色", "变化", "组合"],
        example_edge={"from": {"node": 2, "port": "负则"}, "to": {"node": 2, "port": "循环"},
                      "params": {"循环设置": {"方式": "次数", "值": 3, "强制": False,
                                           "终止": {"启用": True, "节点": "3", "名称": "辅助识别"}}}},
        example_note="节点 2 为 OCR，节点 3 为同图中的独立侦测卡。负则最多额外重试三次。")


def containers():
    limit = ast.literal_eval(assignment(tree(PROJECT / EXECUTOR), "_MAX_COMPOSITE_MEMBERS"))
    return document(
        "组合、顺序与成员端口",
        "组合在同一轮识别，默认全部满足。顺序逐个执行动作。成员序号从 1 开始，传参和条件连线按序号展开。",
        refs((UI + "rows.py", "MemberRowItem.contextMenuEvent:settings[idx0], settings[j] ="),
             (UI + "node_ports.py", "NodePorts.build_ports"),
             (UI + "scene_assets.py", "SceneAssets.paste_card_clipboard:ids = list(p.get"),
             (UI + "scene_merge.py", "SceneMerge.merge_recognition_nodes:member_ids ="),
             (UI + "graph_scene.py", "GraphScene.serialize:rows = list(getattr(node,"),
             (UI + "composite.py", "CompositeNodeSettingsDialog._allowed_members",
              "CompositeNodeSettingsDialog._on_move:self._settings[idx],"),
             (MODEL, "NODE_SPECS", "strip_member_prefix", "resolve_node_ports"),
             (COMPILER, "_x8319", "_x14d8", "_xf2c8:validate(params, len(cleaned_members))",
              "compile_workflow:member_param_checks:", "_x1903"),
             (EXECUTOR, "_x645a", "_MAX_COMPOSITE_MEMBERS", "DefaultNodeExecutor._composite",
              "DefaultNodeExecutor._composite.evaluate", "DefaultNodeExecutor._composite:result = group.step",
              "DefaultNodeExecutor._sequence", "DefaultNodeExecutor._sequence:member = NodePlan(", "DefaultNodeExecutor._members"),
             (ENGINE + "combination.py", "validate", "Combination.step"),
             (EXT + "test_editor_extensions.py", "debug_checks:for kind, params in [('顺序'", "debug_checks:composite_specs ="),
             (EXT + "test_time_parameters.py", "runtime_checks.snapshot", "runtime_checks:assert compiler.compile_workflow(json.loads(encoded)")),
        [
            section("成员身份",
                    f"成员和成员设置是等长数组，每个成员设置都是对象。编译器要求至少 1 项，执行器最多支持 {limit} 项。录制与容器自身均不在可用成员表。",
                    "成员ID 对应成员的卡片标识。调整顺序时同步调整成员设置、成员ID、成员显示、成员批注，再重建端口引用。",
                    "成员序号、成员ID 与顶层节点 id 作用不同。运行日志中可能出现 父节点id#序号，外部连线仍指向父节点和完整端口。"),
            section("组合",
                    "组合支持图片、颜色、OCR、变化。每轮同源共享一帧。negate 逐成员取反后，operator 选 all、any、at_least 或 sequence。未知值不能靠取反成立。",
                    "min_hits 在 1 与成员数之间。持续模式同时检查 confirm_frames 与 hold_ms。sequence 每个新帧推进一步，sequence_window_ms 超时清零。",
                    "变化成员按轮采样，建议为变化设置限时。重排时同步调整 negate。无效成员影响结论时停止，不走负则。",
                    "输入为入口、成员参数输入、循环。输出为正则、负则、成员参数输出、条件。仅展开成员实际拥有的参数口，某一方向没有可展开口时保留普通参数口。"),
            section("顺序",
                    "允许键盘、鼠标、延迟、系统。按成员排列执行，结束后统一走出口。组条件作用于全组，#n 条件仅约束对应成员。",
                    "输入顺序为入口、组条件、各成员参数、各成员条件、循环。仅展开成员拥有的参数和条件。没有任何可展开输入时保留普通参数口。",
                    "序号按成员原位置计算。第一项没有参数口时，第二项仍叫 #2 参数。当前扩展的延迟成员拥有参数口。"),
        ],
        status="已验证", member_count={"min": 1, "max": limit},
        aligned_arrays=["成员", "成员设置", "成员ID", "成员显示", "成员批注"],
        allowed_members={"组合": ["颜色", "图片", "OCR", "变化"], "顺序": ["键盘", "鼠标", "延迟", "系统"]},
        conflicts=[],
        examples=[
            {"type": "组合", "members": ["颜色", "OCR", "图片"], "inputs": ["入口", "#2 参数", "循环"],
             "outputs": ["正则", "负则", "#2 参数", "#3 参数", "条件"]},
            {"type": "顺序", "members": ["系统", "延迟", "键盘"],
             "inputs": ["入口", "条件", "#2 参数", "#3 参数", "#1 条件", "#3 条件", "循环"],
             "outputs": ["出口"]}])


def resources():
    return document(
        "坐标、窗口与本地资源",
        "先确定屏幕或客户区坐标、制作和运行环境，再核对模板、模型、录制与寻路文件。图能编译不能保证这些资源可用。",
        refs((ENGINE + "values.py", "CoordinateSpace", "PointValue", "RectValue"), (SERVICES + "capture.py", "parse_text_rect"),
             (ENGINE + "visual.py", "local_rect", "valid_frame", "template_data", "match_templates", "infer_ocr", "match_geometry"),
             (SERVICES + "base.py", "ensure_bound_window", "RuntimeEnvironment.with_target_window"),
             (PANEL + "window_target_store.py", "PARAM_ENABLED", "card_target_window"),
             (PANEL + "window_target_selector.py", "WindowTargetSelector.save_to_params"),
             (PANEL + "window_binding.py", "resolve_bound_hwnd"),
             (PANEL + "run_prechecks.py", "collect_window_problems", "collect_all_problems"),
             (RECOGNITION, "_yolo_match_region", "RecognitionService._recognize_image:if engine !=",
              "RecognitionService._recognize_image:workspace_screen_rect = RectValue(",
              "RecognitionService._recognize_ocr:rects = input_packet.rects()", "RecognitionService._recognize_ocr:screen_rect = to_rect(int(cx)",
              "RecognitionService._recognize_ocr:if transfer_range:"),
             (INPUT, "InputActionService._run_mouse:if not is_pan_mode and input_packet",
              "InputActionService._run_mouse:point = PointValue(ws_space, x, y)"),
             (ENGINE + "coord_scale.py", "clear", "scale_point", "scale_rect"),
             ("XM源码/player/player_main.py", "PlayerWindow._env_mismatch_text", "PlayerWindow._apply_resolution_policy"),
             (UI + "scene_assets.py", "SceneAssets._copy_card_local_files", "SceneAssets._copy_image_card_files"),
             (UI + "graph_scene.py", "GraphScene.add_node:from mainapp.zujian.image_recognition"),
             (UI + "main_window.py", "MainWindow.__init__:coord_scale.clear()"),
             (UI + "workflow_storage.py", "WorkflowStorage._ensure_script_folder"),
             (UI + "workflow_manager.py", "WorkflowManager.on_open"),
             (PANEL + "image_recognition.py", "card_image_base_dir", "card_folder_name"),
             (PANEL + "yolo_dataset.py", "resolve_model_reference"),
             (SERVICES + "recording.py", "RecordingService.play_recording", "_xefa7", "_resolve_jslz_path"),
             (SERVICES + "pathfinding.py", "PARAM_ROUTE", "ROUTE_EXT", "_capture_geometry", "run_pathfinding_recording"),
             (CLIP, "_relocate", "paste_workflow:for filename in payload['files']")),
        [
            section("坐标与分辨率",
                    "画布 x、y 只定位卡片。真实识别范围按左上角 x,y,宽,高填写，宽高必须为正。鼠标移动坐标按 x,y 填写。",
                    "未绑定时通常使用屏幕坐标。绑定窗口且能定位客户区时，识别范围和手填移动坐标使用客户区左上角为原点。传参时需确认上下游指向同一窗口和坐标空间。",
                    "OCR 使用传入矩形时取其四个数字，并按当前窗口计算屏幕位置。不同窗口间不要直接转用客户区坐标。",
                    "记录制作时屏幕分辨率、DPI 缩放、目标客户区尺寸及截图裁剪范围。当前编辑器和播放器初始化均清除缩放，不能假设自动适配新分辨率。换环境应重新标定并检查范围是否越界。"),
            section("窗口选择",
                    "「绑定目标窗口」为布尔开关，「目标窗口」为选择器保存的对象。独立绑定优先使用卡片的目标。设置工作流默认窗口时，未独立绑定的图片、OCR、颜色卡可继承默认捕获区域。",
                    "选择器保存的窗口信息需含正整数 hwnd。运行时还要解析或重新匹配窗口，缺失绑定可能触发预检查或运行错误。使用编辑器重新选择窗口，勿将其他机器的句柄当作通用默认值。"),
            section("工作流目录与资源",
                    "工作流目录包含 .af、图片存储和录制存储等内容。迁移时带上工作流文件夹，保留原有卡片子目录和资源引用。",
                    "模板匹配检查图片列表的 saved_path 和实际文件。复制卡片时会尝试复制图片并更新路径，找不到源文件时路径可能被清空。变化卡等使用其他资源的模式须逐项复查。",
                    "YOLO模型可引用现有文件或已注册的模型名，也可在工作流的 YOLO模型 目录中查找。核实实际加载的 ONNX 文件和目标类别。",
                    "普通录制优先取录制数据名查找 .jslz，候选包括工作流的录制存储子目录和显式路径。3D 寻路另走 .pfz 路线和图标等资源，捕捉范围优先用客户区 offset，兼容旧屏幕 rect。",
                    "整工作流粘贴只重定位源目录内的绝对路径。检查相对路径是否仍能解析，自行确认外部依赖。纯 JSON 不包含图片、模型或录制文件本体。"),
        ],
        coordinate_spaces=["screen", "window", "client", "virtual"],
        geometry={"识别范围": {"format": "x,y,width,height", "units": "px", "example": "100,120,260,64"},
                  "移动坐标": {"format": "x,y", "units": "px", "example": "230,152"}},
        binding={"enabled": "绑定目标窗口", "target": "目标窗口", "handle": "hwnd"},
        environment_checklist=["屏幕分辨率", "系统缩放", "目标窗口", "客户区尺寸", "坐标原点", "截图裁剪范围"],
        resource_checks=[
            {"mode": "模板匹配", "reference": "图片列表[].saved_path", "folder": "图片存储"},
            {"mode": "YOLO", "reference": "YOLO模型", "example": "YOLO模型/<模型名>/model.onnx"},
            {"mode": "键鼠录制", "reference": "录制数据名", "example": "录制存储/<卡片目录>/<名称>.jslz"},
            {"mode": "3D寻路录制", "extension": ".pfz", "path_keys": ["寻路录制路径", "寻路大地图路径"],
             "related": ["寻路图标模板", "寻路录制配置"]}])


def workflow_format():
    return document(
        "工作流图、卡片剪贴板和整工作流复制",
        "完整图的连线引用节点 id，卡片剪贴板的连线引用从 0 开始的数组下标，整工作流剪贴板还携带源目录和文件清单。",
        refs((ENGINE + "capture_profile.py", "normalize", "resolve"),
             (APP + "xm_control/fusion_vision_fields.py", "window_fields"),
             (UI + "scene_assets.py", "SceneAssets.build_card_clipboard", "SceneAssets.paste_card_clipboard",
              "SceneAssets.paste_card_clipboard:ids = list(p.get"),
             (UI + "graph_scene.py", "GraphScene.generate_card_id", "GraphScene.serialize", "GraphScene.deserialize",
              "GraphScene.deserialize:saved_id =", "GraphScene.deserialize:for e in data.get"),
             (UI + "clipboard.py", "copy_nodes_to_clipboard", "paste_cards_from_clipboard"),
             (UI + "workflow_storage.py", "WorkflowStorage.encode_workflow"), (APP + "group_frame.py", "GroupFrameItem.serialize"),
             (COMPILER, "_xdea7", "_x090d", "compile_workflow"),
             (CLIP, "WORKFLOW_MIME", "_workflow_payload", "copy_workflow", "_relocate", "paste_workflow",
              "install_editor:original_paste =", "install_editor.build:return json.dumps", "install_editor.paste:failed =",
              "install_editor.paste:for node in created", "install_editor.paste:raise ValueError('无效端点')"),
             (EXT + "test_workflow_clipboard.py", "checks:recording = source /", "checks:existing = target.add_node(",
              "checks:partial = json.loads", "checks:term_data = json.loads"),
             (APP + "xm_control/run_overview.py", "RunIndex", "RunIndex.read"),
             (APP + "xm_control/center.py", "RunCenter", "RunCenter.focus_node"),
             ("xm_mcp/watchdog_tools.py", "xm_run_overview")),
        [
            section("完整工作流图",
                    "nodes 记录卡片类型、参数和绝对画布坐标。edges 使用 from 和 to 两个端点，各含 node 和 port。边的 params 可保存循环设置。",
                    "画布加载使用整数 id 计算下一个编号，连线也要使用同型值。编译器会把节点标识统一转为字符串，整数 7 与字符串 7 在编译时重复。",
                    "card_id 是可见短标识。编辑器新建时生成四位大写字母或数字，载入缺失或重复的标识时重新生成。成员ID 是成员标识数组。两者都不能替代节点 id 作为边端点。",
                    "groups 存放画布编组，child_node_ids 引用节点，child_group_ids 和 parent_group_id 引用编组。组合与顺序则是节点。保留 settings 和已有附加字段。",
                    "磁盘 .af 由编辑器编码保存。仅把 JSON 文件改成 .af 后缀无法得到有效工作流。"),
            section("默认窗口与识别范围",
                    "settings.capture_default 可用 xm_bind_window 返回的 capture_default，保留 hwnd、pid、title、class_name 和 process_path，xm_capture 包含 size、dpi、preferred 和 region。保存工作流需显式确认写入。仅绑定 MCP 不会修改工作流。",
                    "region 为 [x,y,宽,高]，使用窗口内容的物理像素。图片、OCR、颜色卡的窗口来源可选工作流、独立窗口或原设置，已有独立绑定优先。键鼠卡只有显式选择工作流时才继承。",
                    "视觉工作台和 MCP 共用客户区原图。frame_rect 是原帧范围，rect 是当前预览范围。preview_scaled 为真时，预览坐标需按 client_px_per_preview_px 换算并加上 rect 原点。用同一 frame_id 可继续查看局部。",
                    "图片卡的原图精确匹配是布尔字段，搭配模板匹配。需要逐像素相同时用无损 PNG 模板和相似度 100。录制默认 JPEG，lossless=true 选择无损 PNG，会增加磁盘占用。",
                    "组合、顺序和多场景的额外端口可展开。连线仍使用 #序号 参数、#序号 条件或场景·branch_id 等原生名称。搜索和收起列表不改动成员序号或连线。",
                    "范围来源可选跟随捕获或自定义区域。原有识别范围继续使用，越界需重新选择。按点取色与使用上一步结果仅限对应卡片。部分预览的坐标不从零重新编号。"),
            section("子工作流与进度",
                    "settings.workflow_id 为稳定标识，settings.contract 声明 inputs、outputs、results。直接启动的已保存图可作调用目标。设置 timeout_ms 可限制整次运行。",
                    "调用使用 workflow_id，可用 revision 锁定目标版本。按名称传入字面量、var 变量或 progress 计数，返回值映射到调用图局部变量。失败或超时清空本次目标变量。",
                    "最多嵌套 8 层。运行前检查完整调用链、资源和外部动作授权。进度按根会话保存，require_scene 需要最近一次场景验证，外部动作后须重新判断。",
                    "settings.modules 是独立导出的模块快照，资源按模块隔离。直接使用工作流库时省略 modules，以便后续运行使用已保存的最新版本。"),
            section("根会话触发器",
                    "settings.triggers 按 trigger_id 标识。每轮只启用根工作流的规则。共用运行时绑定窗口，monitor_target 可限制标题、类名、进程名称和采集模式。定义按 scene_id 引用本图场景，workflow_ids 留空覆盖所有子任务。",
                    "enabled 默认关闭。mode 为 observe、handle、pause 或 stop。按 priority 从高到低，再按列表顺序仲裁。interval_ms 控制采样，confirm_frames 只统计不同有效帧。repeat 支持 once、edge、continuous，重复需显式设置 max_runs 和合适的 cooldown_ms。",
                    "handle 引用 handler.workflow_id、inputs 和成功业务结果 result。处理器及其子流程沿用现有输入授权。resume 支持 manual、same_scene、checkpoint。自动恢复必须验证新帧中原条件消失且 resume_scene_id 成立，checkpoint_id 需在本轮已经到达。",
                    "使用 xm_list_triggers 查询状态。实机运行前核对 target_id 和 enabled_triggers。xm_scenario(19) 含关闭的示例以及可用于模拟的 trigger_events。"),
            section("运行监护",
                    "settings.watchdog 默认关闭，只在根会话启用。rules 整表预览，条目使用 rule_id、threshold 和 response。可按 workflow_ids、node_ids 或 scene_ids 限定范围。填写 node_ids 时使用 5/2 等完整调用路径。重复动作可用 target 指定同一业务目标。",
                    "repeated_action、repeated_node、scene_cycle、recognition_failed、window_invalid 按次数或往返轮数。recognition_failed 需指定必需节点。scene_stay、no_progress、capture_unavailable、node_timeout、call_timeout、workflow_timeout 和 performance 的阈值为毫秒。performance 另有 window、min_samples、consecutive。",
                    "响应为 log、pause、stop 或 recover。监看窗口需 watch_window 和本次运行观察授权。恢复需 recovery.handler.workflow_id、scene_id、resume_scene_id、resume 和可选 checkpoint_id。attempts、max_runs、timeout_ms 与 cooldown_ms 限制尝试。仅在新帧验证后恢复。结果未确认或目标失效时保留事故，交由用户处理。",
                    "通过 xm_watchdog_status 查询计数和预算，xm_list_incidents 查询事故，xm_diagnose_workflow 按 incident_id 只读诊断。xm_scenario(20) 返回默认关闭的示例，模拟副本可启用并传入 watchdog_events。"),
            section("运行中心",
                    "融合界面通过 xm_editor_status 的 workspace 只读报告所在工作区、模块、是否有待应用修改和运行中心回看位置。回看时间轴不改变执行位置。观察、外部操作、录制与历史授权分别由用户在本机控制。",
                    "使用 xm_run_overview 查询会话列表、当前卡片、进度、统计、触发状态和异常摘要。先核对 name、session_id 和 revision，再按同一个运行编号查询。运行中心保留最近 12 个会话，重启后请查本地异常和录制。",
                    "执行中的 nodes 和停在断点前的 debug.entries 分开记录。调试并发卡片要核对 invocation_id。旧记录无权停止同名新任务，needs_user 时须人工接管。",
                    "节点路径 8/12 在根画布定位调用卡 8。版本不符时查看旧录制。仅有相邻画面不能确认识别命中，读取画面、字幕、详细上下文和导出仍需相应授权。"),
            section("卡片局部复制",
                    "卡片剪贴板用 af_card_clipboard=1 和 cards。复制时第一张卡为相对原点，dx、dy 是其余卡片的偏移。粘贴需要活动工作流，优先读取专用 MIME，缺少该格式时可读取普通文本。",
                    "扩展只复制两端都在选区内的边。edges 的 node 为 cards 数组的零基整数下标，source_node_id 保存源节点标识供终止引用重映射。",
                    "粘贴会重新分配节点和卡片标识，并为非空成员标识生成新值。原始复制不保留卡片 display_name，组合和顺序的成员显示会被移除。",
                    "有边时扩展分别重映射节点与边上的循环终止目标。选区外目标会被清空并停用。无边或空边列表走原始粘贴逻辑，须另行核对终止引用。",
                    "无效卡片和连线可能被跳过。粘贴后检查卡片数量、连线、成员端口、资源路径和终止目标。"),
            section("整工作流复制",
                    "工作流库读取 application/x-af-workflow 中的 UTF-8 JSON。af_workflow_clipboard=1，graph 包含完整图，source 是原工作流目录，files 为相对文件清单。",
                    "粘贴前核对源目录、文件是否存在和目录边界。新建带副本后缀的工作流，更新 nodes 和 groups 的 workflow，并由编辑器编码保存。"),
        ],
        graph={"keys": ["nodes", "edges", "groups", "settings"],
               "node_fields": ["id", "type", "x", "y", "params", "workflow", "card_id", "display_name", "annotation"],
               "group_fields": ["id", "name", "color", "child_node_ids", "child_group_ids", "parent_group_id",
                                "manual_rect", "workflow", "x", "y", "is_default_color", "collapsed"],
               "edge_reference": "nodes[].id", "position": ["x", "y"]},
        card_clipboard={"marker": {"af_card_clipboard": 1}, "mime": "application/x-af-card",
                        "text_fallback": True, "keys": ["af_card_clipboard", "cards", "edges"],
                        "card_fields": ["type", "params", "annotation", "dx", "dy", "src_workflow",
                                        "src_folders", "source_node_id"],
                        "edge_reference": "cards[index]", "index_base": 0, "position": ["dx", "dy"]},
        workflow_clipboard={"marker": {"af_workflow_clipboard": 1}, "mime": "application/x-af-workflow",
                            "text_fallback": False, "keys": ["af_workflow_clipboard", "name", "graph",
                                                             "source", "source_existed", "files"]},
        reference_example={
            "graph_node_ids": [7, 42],
            "graph_edge": {"from": {"node": 7, "port": "启动"}, "to": {"node": 42, "port": "入口"}},
            "card_clipboard_edge": {"from": {"node": 0, "port": "启动"}, "to": {"node": 1, "port": "入口"}, "params": {}}})


def build():
    docs = {"ports": ports(), "connections": connections(), "parameters": parameters(),
            "conditions": conditions(), "loops": loops(), "containers": containers(),
            "resources": resources(), "workflow-format": workflow_format()}
    for doc in docs.values():
        for ref in doc["sources"]:
            path, number = ref.rsplit(":", 1)
            lines = source_lines(PROJECT / path)
            if not 1 <= int(number) <= len(lines) or not lines[int(number) - 1].strip():
                raise ValueError(f"来源位置失效 {ref}")
    return docs


def main():
    docs = build()
    target = ROOT / "rules"
    target.mkdir(exist_ok=True)
    for name, doc in docs.items():
        data = json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False)
        (target / f"{name}.json").write_text(data + "\n", encoding="utf-8", newline="\n")
    print(f"Generated {len(docs)} rules, {len(docs['connections']['diagnostics'])} diagnostics.")


if __name__ == "__main__":
    main()
