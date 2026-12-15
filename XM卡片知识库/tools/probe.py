"""XM 面板探针。请以独立进程 -B -I 运行。仅读写临时假节点，不运行工作流。"""
from __future__ import annotations

import copy
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "XM源码"
REPORT = ROOT / "reports" / "panels.json"


def inactive(*args, **kwargs):
    return None


def forbidden(*args, **kwargs):
    raise RuntimeError("面板检查禁止启动任务或访问外部设备")


def isolate(tmp):
    """只调用 UI 构造和写回方法。额外禁止网络、外部进程和临时目录外的数据写入。"""
    os.chdir(tmp)
    os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software",
                      QT_ENABLE_HIGHDPI_SCALING="0", QT_SCALE_FACTOR="1")
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
        os.environ[key] = str(tmp)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SRC))

    def audit(event, args):
        if event.startswith(("socket.", "subprocess.", "os.startfile", "os.exec", "os.spawn")) or event in {
            "os.system", "winreg.SetValue", "winreg.CreateKey", "winreg.DeleteKey", "winreg.DeleteValue"
        }:
            raise PermissionError(event)
        if event == "open":
            path, _, flags = args
            if isinstance(path, int) or not flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                return
            paths = [path]
        elif event in {"os.mkdir", "os.remove", "os.rmdir", "os.chmod", "os.truncate"}:
            paths = args[:1]
        elif event in {"os.rename", "os.link", "os.symlink"}:
            paths = args[:2]
        else:
            return
        for path in paths:
            if isinstance(path, int):
                continue
            dest = Path(os.fsdecode(path)).resolve()
            if not dest.is_relative_to(tmp) and not (event == "open" and dest == REPORT):
                raise PermissionError("禁止在沙盒外写入 " + event)

    sys.addaudithook(audit)
    from PySide6.QtCore import QProcess, QStandardPaths, QThread, QTimer
    from PySide6.QtGui import QDesktopServices, QScreen, QCursor
    from PySide6.QtWidgets import QApplication, QMessageBox, QDialog
    QStandardPaths.writableLocation = staticmethod(lambda kind: str(tmp))
    app = QApplication(["XM-PanelProbe", "-platform", "offscreen"])
    if app.platformName() != "offscreen":
        raise RuntimeError("Qt 未处于离屏模式")
    # 不进入事件循环，不调度后台识别、全局热键、截图、驱动或真实动作。
    QTimer.singleShot = staticmethod(inactive)
    QThread.start = threading.Thread.start = forbidden
    QProcess.start = QProcess.startDetached = QDesktopServices.openUrl = forbidden
    QCursor.setPos = QScreen.grabWindow = forbidden
    QDialog.exec = forbidden
    QMessageBox.exec = lambda self: 0
    for name in ("question", "warning", "information", "critical"):
        setattr(QMessageBox, name, staticmethod(lambda *a, **kw: QMessageBox.Cancel))

    from mainapp.zujian import app_settings, lang_table, window_target_store, dialog_behavior
    app_settings.settings_path = lambda: str(tmp / "settings.ini")
    app_settings.update_setting = app_settings.save_settings = inactive
    window_target_store.load_window_bindings = lambda: []
    window_target_store.save_window_bindings = inactive
    dialog_behavior._trigger_global_save = inactive
    lang_table.set_lang("zh_CN")
    from mainapp.zujian import hardware_detect, card_hotkeys
    hardware_detect.get_cached_hardware_info = inactive
    hardware_detect.get_hardware_info = forbidden
    hardware_detect.detect_monitor_refresh_hz = lambda: (60, "offline fixture")
    card_hotkeys.bind_card_hotkeys = inactive
    from mainapp import ui  # 此版本 ui 自动加载时间、数值和编辑器扩展。
    from mainapp.script_engine import hotkeys
    hotkeys.GlobalInputMonitor.start = forbidden
    from mainapp.zujian import (change_recognition, color_recognition, data_relay, delay_interval,
                                image_recognition, keyboard_actions, mouse_actions, ocr_recognition,
                                script_recording, start_stop_module, system_actions)
    ocr_recognition.OcrRecognitionSettingsDialog._schedule_ocr_warmup = inactive
    image_recognition.ImageRecognitionSettingsDialog._refresh_yolo_models = inactive
    change_recognition.ChangeRecognitionSettingsDialog._refresh_yolo_models = inactive
    script_recording.get_recorder_engine = script_recording.get_recording_overlay = inactive
    script_recording.RecordingPlayback = None
    script_recording._x078c.install = forbidden
    from mainapp.zujian import timer_overlay
    system_actions.SystemActionsSettingsDialog._load_installed_programs = inactive
    # 计时器构建器在初始化时向坐标输入框回填数值。仅关闭其显示，不跳过同步。
    timer_overlay._ctypes = None
    timer_overlay.TimerBuilderWindow.show = inactive
    timer_overlay.TimerBuilderWindow.raise_ = inactive
    timer_overlay.TimerOverlayWindow.start = forbidden
    from mainapp.zujian.stability import StabilityDialog
    from mainapp.zujian.scenes import SceneDialog
    from mainapp.zujian.calls import CallDialog,ReturnDialog,ProgressDialog
    classes = {
        "调用":CallDialog,"返回":ReturnDialog,"进度":ProgressDialog,
        "场景": SceneDialog,
        "稳定": StabilityDialog,
        "启停": start_stop_module.StartStopModuleSettingsDialog,
        "中转": data_relay.DataRelaySettingsDialog,
        "图片": image_recognition.ImageRecognitionSettingsDialog,
        "OCR": ocr_recognition.OcrRecognitionSettingsDialog,
        "颜色": color_recognition.ColorRecognitionSettingsDialog,
        "变化": change_recognition.ChangeRecognitionSettingsDialog,
        "键盘": keyboard_actions.KeyboardActionsSettingsDialog,
        "鼠标": mouse_actions.MouseActionsSettingsDialog,
        "延迟": delay_interval.DelayIntervalSettingsDialog,
        "录制": script_recording.ScriptRecordingDialog,
        "系统": system_actions.SystemActionsSettingsDialog,
        "组合": ui.CompositeNodeSettingsDialog,
        "顺序": ui.CompositeNodeSettingsDialog,
    }
    if set(classes) != set(ui.NODE_SPECS):
        raise ValueError("面板表与 UI 声明不符 " + repr(set(classes) ^ set(ui.NODE_SPECS)))
    return app, ui, classes


class Sample:
    """使用固定 ID 和临时工作流名。图片存储子文件夹属于样例的派生值。"""
    card_id = "P001"
    node_id = 1
    workflow_name = "XM面板检查"
    _display_name = ""
    scene = update = set_composition_titles = inactive

    def __init__(self, spec, params):
        self.spec = spec
        self.params = copy.deepcopy(params)


@contextmanager
def sample_panel(cls, spec, params, bound=False):
    import shiboken6
    if spec.name=="调用":
        params = {"workflow_id":"bag",**params}
    if spec.name=="场景" and not params.get("candidates"):
        params = {**params,"candidates":[dict(branch_id="b_net",scene_id="network")]}
    node = Sample(spec, params)
    if spec.name == "录制":
        dlg = cls()
        dlg.set_node_item(node)
    else:
        dlg = cls(node_item=node)
    if spec.name == "系统":
        dlg.kill_program_combo.clear()
        dlg.kill_program_combo.addItem("XM_TEST_ONLY.exe")
    try:
        if bound:
            # 模拟选择了窗口，只走参数面板的绑定校验，不传真实窗口句柄。
            selector = dlg.target_selector
            selector.is_enabled = lambda: True
            selector.selected_info = lambda: {"title": "XM_TEST_ONLY"}
            selector.bound_hwnd = lambda: 1
            dlg.set_node_item(node)
        yield dlg, node
    finally:
        builder = getattr(dlg, "_builder", None)
        if builder is not None and shiboken6.isValid(builder):
            shiboken6.delete(builder)
        shiboken6.delete(dlg)


def save(dlg, node):
    if node.spec.name == "延迟":
        dlg.apply_to_node()
    elif node.spec.name in ("组合", "顺序"):
        dlg._on_apply()
    else:
        dlg._save_to_node()
    return json.loads(json.dumps(node.params, ensure_ascii=False, allow_nan=False))


def probe_ports(ui, kind, member_names=None):
    item = ui.NodeItem(1, ui.NODE_SPECS[kind])
    if item._show_decision_controls():
        raise ValueError("判断控件已启用，需更新字段清单")
    if member_names is not None:
        item.params.update(成员=member_names, 成员设置=[{} for _ in member_names])
        item.set_composition_titles(member_names)
    ports = {d: [p.name for _, p in getattr(item, d)] for d in ("inputs", "outputs")}
    if kind in ("图片", "OCR"):
        names = []
        for value in (False, True):
            item.params["正则点击"] = value
            item.refresh_output_port_labels()
            names.append({"正则点击": value, "内部名": next(p.name for k, p in item.outputs if k == "正则"),
                          "显示名": item.output_port_display_name("正则")})
        ports["display"] = names
    return ports


# 字段和控件名按中文键匹配。每次仅更改一个选项及其必要的前置模式，
# 两次保存之间销毁整个窗口并将参数经 JSON 复制到另一个假节点。
BACKEND = {"OCR": "rec_mode_combo", "图片": "mode_combo", "颜色": "rec_mode_combo",
           "变化": "rec_mode_combo", "鼠标": "input_mode_combo", "键盘": "input_mode_combo"}
OPTIONS = {
    "启停": [("启停控制", "control_combo"), ("启停模式", "mode_combo", {"control_combo": "热键控制"}),
           ("启停热键", "hotkey_combo", {"control_combo": "热键控制"})],
    "中转": [("传入参数类型", "input_type_combo"), ("范围重塑方式", "range_op_combo"),
           ("时间规则", "time_rule_combo", {"input_type_combo": "文本", "process_type_combo": "时间转换"})],
    "图片": [("截图模式", "shot_mode_combo")],
    "OCR": [("操作模式", "op_mode_combo"), ("判断模式", "judge_mode_combo")],
    "颜色": [("取色模式", "mode_combo")],
    "变化": [("侦测模式", "mode_combo"), ("侦测类型", "type_combo"), ("超时模式", "timeout_combo"),
           ("目标状态", "tgt_mode_combo"), ("轮询间隔ms", "interval_combo"),
           ("判定方向", "dir_combo", {"mode_combo": "方向侦测"}),
           ("基础条件.判断模式", "base_judge_combo", {"type_combo": "文字"}),
           ("目标条件.判断模式", "tgt_judge_combo", {"type_combo": "文字"})],
    "键盘": [("按键类型", "key_type_combo"), ("执行方式", "exec_mode_combo"), ("注入模型", "inject_mode_combo")],
    "鼠标": [("执行方式", "exec_mode_combo"), ("按键", "key_combo"), ("注入模型", "inject_mode_combo"),
           ("转动模式", "pan_mode_combo", {"exec_mode_combo": "左右视角"}),
           ("移动方式", "move_mode_combo", {"exec_mode_combo": "移动"})],
    "延迟": [("延迟模式", "mode_combo")],
    "录制": [("录制配置.mode", "combo_mode"), ("录制配置.scope", "combo_scope"), ("录制配置.inject_mode", "combo_inject_mode")],
    "系统": [("操作类型", "action_type_combo"),
           ("计时方式", "timer_mode_combo", {"action_type_combo": "构建计时器"}),
           ("字体粗细", "timer_weight_combo", {"action_type_combo": "构建计时器"})],
}
LIMITS = {
    "调用": "使用合成 ID 检查调用设置写回。独立测试覆盖版本与返回映射。",
    "返回": "面板重载无契约的结束卡。带输出示例另做虚拟会话测试。",
    "进度": "检查计数模式和检查点写回，不执行外部动作。",
    "场景": "面板使用合成候选，不读取个人场景库，不取帧。另用样例 15 测试冲突和重排。",
    "稳定": "保存重载设置和阈值。帧差与时间由虚拟样本单独验证。",
    "启停": "仅保存热键类别，未注册或监听实际热键。",
    "中转": "仅验证配置写回，不计算实际输入数据包。",
    "图片": "使用空图片列表及空模型列表，图片存储子文件夹由样例卡 ID P001 派生。",
    "OCR": "禁用引擎预热，不截图、不识别、不点击。",
    "颜色": "未采集真实色点和图像。多点或多次取色无样本时，切换后保存为空色值，重载会归一为 #FFFFFF。",
    "变化": "图片存储子文件夹由样例卡 ID P001 派生，未加载真实图片及 YOLO 模型。",
    "键盘": "未发送按键或加载驱动。",
    "鼠标": "平移速度、移动平滑度按模拟的 60 Hz 取值，未移动鼠标或加载驱动。",
    "延迟": "仅验证参数，无等待和计时。",
    "录制": "defaults 来自键鼠录制，无硬件缓存。另测寻路设定页，未进入抓帧、键位控制、地图编辑、录制或回放。",
    "系统": "结束程序使用 XM_TEST_ONLY.exe 占位，不枚举程序、不显示或运行计时器。默认计时位置依赖离屏尺寸。",
    "组合": "只检查成员列表、参数结构和端口，未加载图片资源。",
    "顺序": "只检查成员列表、参数结构和端口，未执行成员。",
}


def select(dlg, selections):
    from mainapp.zujian.lang_table import v
    for attr, value in selections.items():
        control = getattr(dlg, attr)
        if isinstance(value, bool):
            control.setChecked(value)
        else:
            i = control.findData(value) if attr == "bg_mode_combo" else control.findText(v(str(value)))
            if i < 0:
                raise ValueError(f"{attr} 无选项 {value}")
            control.setCurrentIndex(i)


def matches(dlg, selections):
    from mainapp.zujian.lang_table import v
    for attr, value in selections.items():
        control = getattr(dlg, attr)
        if isinstance(value, bool):
            ok = control.isChecked() == value
        elif attr == "bg_mode_combo":
            ok = control.currentData() == value
        else:
            ok = control.currentText() == v(str(value))
        if not ok:
            return False
    return True


def probe_modes(spec, cls, result):
    kind, defaults = spec.name, result["defaults"]
    result["limitations"].append(LIMITS[kind])
    checks, enums = result["checks"], result["enums"]

    def check(name, cfg, expected, *, bound=False, initial=None, verify=None):
        with sample_panel(cls, spec, initial or {}, bound) as (dlg, node):
            select(dlg, cfg)
            val = save(dlg, node)
            ok = matches(dlg, cfg) and (verify is None or verify(dlg))
        with sample_panel(cls, spec, val, bound) as (dlg, node):
            restored = matches(dlg, cfg) and (verify is None or verify(dlg))
            again = save(dlg, node)
        for key, want in expected.items():
            got = val
            for part in key.split("."):
                got = got.get(part) if isinstance(got, dict) else None
            ok = ok and got == want
        # XM 多点、重复取色的空颜色在重载时被面板转换为白色。明确验证转换，保留两次取值。
        expected_reload = val
        if kind == "颜色" and val["取色模式"] in ("多点取色", "多次取色") and val["颜色"] == "":
            expected_reload = {**val, "颜色": "#FFFFFF"}
        entry = {"name": name, "ok": bool(ok and restored and again == expected_reload)}
        if expected_reload != val:
            entry["normalized_on_reload"] = {"颜色": again["颜色"]}
        changes = {k: v for k, v in val.items() if k not in defaults or v != defaults[k]}
        if changes:
            entry["changes"] = changes
        if defaults.keys() - val.keys():
            entry["removed"] = sorted(defaults.keys() - val.keys())
        if not entry["ok"]:
            entry["diagnostic"] = dict(selected=cfg, expected=expected, restored=restored, saved=val, reloaded=again)
        checks.append(entry)

    def options(field, attr, conditions=None):
        conditions = conditions or {}
        with sample_panel(cls, spec, {}) as (dlg, _):
            select(dlg, conditions)
            widget = getattr(dlg, attr)
            choices = [widget.itemText(i) for i in range(widget.count())]
        if not choices:
            raise ValueError(f"{kind}.{field} 没有可测选项")
        for text in choices:
            # 中文显示也有别名，尤其图片、变化的 YOLO 标签对应不同的内部值。
            value = {("截图模式", "YOLO"): "YOLO模型", ("传入参数类型", "识别文本"): "文本"}.get(
                (field, text), int(text) if field == "轮询间隔ms" else text)
            if value not in enums.setdefault(field, []):
                enums[field].append(value)
            bound = (attr == BACKEND.get(kind) and text == "后台模式") or text == "绑定窗口"
            check(f"{field}={value}", {**conditions, attr: value}, {field: value}, bound=bound)

    if kind=="调用":
        check("总超时",{},{"timeout_ms":500},initial={"timeout_ms":500})
    if kind=="进度":
        check("业务计数",{},{"amount":3},initial={"amount":3})
        check("仅通过检查点",{},{"checkpoint_id":"home"},initial={"operation":"checkpoint","checkpoint_id":"home"})
    if kind=="场景":
        for key,value in (("on_no_match","unknown"),("poll_ms",240),("cooldown_ms",500)):
            check(key, {}, {key:value},initial={key:value})
    if kind == "稳定":
        for mode in ("change_then_stable","stable","change"):
            check("mode="+mode, {}, {"mode":mode}, initial={"mode":mode})
        check("矩形遮罩", {}, {"ignore":[[0,0,10,10]]}, initial={"ignore":[[0,0,10,10]]})
    if kind in ("键盘","鼠标"):
        entry = {"mode":"stable","region":[10,20,30,40]}
        check("post_wait=稳定", {}, {"post_wait":entry}, initial={"post_wait":entry})
    for definition in OPTIONS.get(kind, []):
        options(*definition)
    if kind in BACKEND:
        field = "输入模式" if kind in ("键盘", "鼠标") else "识图模式" if kind == "图片" else "识别模式"
        options(field, BACKEND[kind])
        if kind in ("键盘", "鼠标"):
            with sample_panel(cls, spec, {}, bound=True) as (dlg, node):
                select(dlg, {"input_mode_combo":"后台模式"})
                val = save(dlg, node)
                checks.append({"name":"后台锁定注入模型","ok":not dlg.inject_mode_combo.isEnabled() and val.get("注入模型")=="普通键鼠"})
        result["limitations"].append("后台配置使用模拟窗口，仅核对模式写回，未验证窗口或注入通道。")
        with sample_panel(cls, spec, {}) as (dlg, node):
            select(dlg, {BACKEND[kind]: "后台模式"})
            actual = save(dlg, node)[field]
            checks.append({"name": "无绑定时切换后台回到前台", "ok": actual == "前台模式", "observed": actual})
    if kind in ("键盘", "鼠标"):
        with sample_panel(cls, spec, {}, bound=True) as (dlg, _):
            dlg.input_mode_combo.setCurrentText("后台模式")
            widget = dlg.bg_mode_combo
            labels = {widget.itemData(i): widget.itemText(i) for i in range(widget.count())}
        result["background_labels"] = labels
        enums["后台注入模式"] = [key for key in labels if key != "auto"]
        for key in labels:
            cfg = {"input_mode_combo": "后台模式", "bg_mode_combo": key}
            if key == "auto":
                check("后台自动判断不保存后台注入模式", cfg, {"输入模式": "后台模式"}, bound=True,
                      verify=lambda d: "后台注入模式" not in d._node_item.params)
            else:
                check(f"后台注入模式={key}", cfg, {"输入模式": "后台模式", "后台注入模式": key}, bound=True)
    if kind in ("图片", "OCR"):
        options("正则点击输入模式", "regex_input_mode_combo", {"regex_click_cb": True})
        options("正则点击注入模型", "regex_inject_combo", {"regex_click_cb": True})
        check("开启正则点击", {"regex_click_cb": True}, {"正则点击": True})
    if kind == "中转":
        for category in enums["传入参数类型"]:
            options("数据处理方式", "process_type_combo", {"input_type_combo": category})
    elif kind == "OCR":
        check("提取文字禁用判断、反向判断和文本框，并清空识别文本", {"op_mode_combo": "提取文字"},
              {"操作模式": "提取文字", "识别文本": ""}, initial={"识别文本": "确定"},
              verify=lambda d: not any(w.isEnabled() for w in (d.judge_mode_combo, d.reverse_judge_cb, d.text_edit)))
    elif kind == "变化":
        check("方向侦测保留零位移", {}, {"最小位移px": 0, "输出中心坐标": True},
              initial={"侦测模式": "方向侦测", "最小位移px": 0, "输出中心坐标": True},
              verify=lambda d: d.min_move_spin.value() == 0 and d.output_center_cb.isChecked())
        check("兼容旧版目标出现", {}, {"目标状态": "出现"},
              initial={"目标状态": "目标出现"}, verify=lambda d: d._current_target_mode() == "出现")
        for value in ["图片", "颜色", "YOLO"]:
            check(f"方向侦测/{value}", {"mode_combo": "方向侦测", "type_combo": value},
                  {"侦测类型": value, "侦测模式": "方向侦测", "基础条件": {}},
                  verify=lambda d: not d.tgt_mode_combo.isEnabled())
        with sample_panel(cls, spec, {}) as (dlg, node):
            select(dlg, {"mode_combo": "方向侦测", "type_combo": "文字"})
            actual = save(dlg, node)["侦测类型"]
            checks.append({"name": "方向侦测选文字时切回图片", "ok": actual == "图片", "observed": actual})
    elif kind in ("顺序", "组合"):
        if kind == "组合":
            for mode in ("any", "at_least", "sequence"):
                check(f"组合方式 {mode}", {}, {"operator": mode, "negate": [True]},
                      initial={"成员": ["颜色"], "成员设置": [{}], "operator": mode, "negate": [True]})
        for member in enums["成员"]:
            params = {"成员": [member], "成员设置": [{}]}
            check(f"成员={member}", {}, {"成员": [member]}, initial=params)
    elif kind == "录制":
        result["limitations"].append("绑定窗口模式使用模拟窗口。")
        for scope, coord in [("屏幕全局", "相对屏幕"), ("绑定窗口", "相对窗口")]:
            check(f"{scope}自动锁定{coord}", {"combo_scope": scope}, {"录制配置.coord": coord},
                  bound=scope == "绑定窗口", verify=lambda d: not d.combo_coord.isEnabled())
        probe_pathfinder(result)
    elif kind == "颜色":
        for mode, colors in [("单点取色", "#1A2B3C"), ("多点取色", "#1A2B3C丨#C0FFEE"),
                             ("多次取色", "#1A2B3C, #C0FFEE 丨 #40CAFF")]:
            coords = "12, 13" if mode == "单点取色" else "12, 13丨23, 25"
            check(f"{mode}显式色值和坐标", {"mode_combo": mode}, {"颜色": colors, "坐标": coords},
                  initial={"取色模式": mode, "颜色": colors, "坐标": coords, "坐标X": "12", "坐标Y": "13"})
    elif kind == "系统":
        pos = {"位置X": 140, "位置Y": 170, "屏幕位置": "自定义位置"}
        check("不显示计时器但保留坐标同步", {"action_type_combo": "构建计时器"}, pos,
              initial={"操作类型": "构建计时器", **pos})
        for sound, filename in [("系统蜂鸣", ""), ("自定义音频", "XM_TEST_ONLY.wav")]:
            check(f"计时提示音/{sound}", {"action_type_combo": "构建计时器", "timer_sound_combo": sound},
                  {"提示音文件": filename}, initial={"操作类型": "构建计时器", "提示音文件": filename})
        result["limitations"].append("若跳过构建器初始化，坐标输入框未同步会把已保存的位置写回为 0,0。保留同步后按显式位置回读。")
    elif kind == "键盘":
        check("组合按键禁用执行方式且不保存该字段", {"key_type_combo": "组合按键"}, {"按键类型": "组合按键"},
              verify=lambda d: not d.exec_mode_combo.isEnabled() and "执行方式" not in d._node_item.params)
    elif kind == "延迟":
        check("随机延迟倒序数值自动交换", {"mode_combo": "随机延迟"},
              {"抖动最小值": 20, "抖动最大值": 70},
              initial={"延迟模式": "随机延迟", "抖动最小值": 70, "抖动最大值": 20})
        check("指定时间保存与重载", {"mode_combo": "指定时间"}, {"目标时间": "14:30:25"},
              initial={"延迟模式": "指定时间", "目标时间": "14:30:25"})



def probe_pathfinder(result):
    """隔离检查「录制」的寻路设定子页，构建器只含 Qt 控件，无回放控制器。"""
    import shiboken6
    from mainapp.zujian import pathfinder_playback_panel as pf
    pf.PathfinderSettingsPanel._refresh_yolo_models = inactive
    pf.pyolo.model_classes = lambda *_: []
    pf.PlaybackController.start = pf.PlaybackController.grab_start_frames = forbidden
    pf.run_playback_blocking = forbidden
    panel = pf.PathfinderSettingsPanel()
    again = pf.PathfinderSettingsPanel()
    checks = result["checks"]
    try:
        defaults = panel.write_to_params({})["寻路设定"]
        result["pathfinder"] = {"panel": "PathfinderSettingsPanel", "defaults": defaults, "enums": {}}
        enums = result["pathfinder"]["enums"]
        checks.append({"name": "寻路控件默认值与引擎逐项核对", "ok": len(defaults) == 53 and all(
            k in pf.pb.DEFAULTS and v == pf.pb.DEFAULTS[k] for k, v in defaults.items())})
        again.load_from_params({"寻路设定": defaults})
        checks.append({"name": "寻路默认值重载", "ok": again.settings() == defaults})
        for key, (w, kind) in panel._widgets.items():
            if kind != "choice":
                continue
            enums[key] = [w.itemData(i) for i in range(w.count())]
            for idx, choice in enumerate(enums[key]):
                cfg = dict(defaults)
                if key == "steer_2d":
                    cfg["move_mode"] = "2d"
                panel.apply_settings(cfg)
                w.setCurrentIndex(idx)
                saved = panel.write_to_params({})
                again.load_from_params(json.loads(json.dumps(saved)))
                got = saved["寻路设定"]
                ok = got[key] == choice and again.settings() == got
                if key == "move_mode":
                    ok = ok and all(box.isHidden() == bool(mode and mode != choice)
                                    for box, mode in again._mode_boxes.values())
                checks.append({"name": f"寻路设定.{key}={choice}", "ok": ok})
        base = {"寻路设定": {"nav_outer_px": 66, "nav_inner_px": 12, "view_anchor_x": 320, "view_anchor_y": 240}}
        merged = panel.write_to_params(base)
        checks.append({"name": "寻路写回保留导航盘设定", "ok": merged["寻路设定"] == {
            **base["寻路设定"], **panel.settings()}})
        panel.apply_settings({**defaults, "turn_mode": "keys", "pan_mode": "none"})
        widget = panel._widgets["turn_mode"][0]
        widget.setCurrentIndex(widget.findData("mouse"))
        checks.append({"name": "手动切换鼠标转向时补选右键", "ok": panel.settings()["pan_mode"] == "rmb"})
    finally:
        shiboken6.delete(panel)
        shiboken6.delete(again)



def probe(ui, kind, cls):
    spec = ui.NODE_SPECS[kind]
    with sample_panel(cls, spec, {}) as (dlg, node):
        defaults = save(dlg, node)
        result = dict(defaults=defaults, **probe_ports(ui, kind), checks=[], enums={}, limitations=[])
        if not defaults:
            raise ValueError("面板未写回 " + kind)
        with sample_panel(cls, spec, defaults) as (again, reloaded):
            result["checks"].append({"name": "默认写回与重载", "ok": save(again, reloaded) == defaults})
        if kind in ("组合", "顺序"):
            members = dlg._allowed_members()
            result["enums"] = {"成员": members}
            result["member_ports"] = {**probe_ports(ui, kind, members), "成员": members}
    probe_modes(spec, cls, result)
    if "display" in result:
        result["checks"].append({"name": "正则点击仅改变显示名",
                                 "ok": [x["显示名"] for x in result["display"]] == ["正则", "出口"]
                                     and all(x["内部名"] == "正则" for x in result["display"])})
    return result


def main():
    original = Path.cwd()
    report = {}
    with tempfile.TemporaryDirectory(prefix="probe_", dir=ROOT / "tools") as d:
        try:
            app, ui, classes = isolate(Path(d).resolve())
            for name, cls in classes.items():
                print("检查", name, flush=True)
                report[name] = probe(ui, name, cls)
        finally:
            os.chdir(original)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    failures = [(k, c) for k, v in report.items() for c in v["checks"] if not c["ok"]]
    print(len(report), "类卡片，", sum(len(v["checks"]) for v in report.values()), "项检查，失败", failures)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())

