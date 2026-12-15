"""Validate newly authored XM params against the bundled knowledge base, without Qt."""
from __future__ import annotations

import json
import os
import re
import stat
from functools import cache
from pathlib import Path
import sys

_SOURCE=str(Path(__file__).resolve().parents[1]/"XM源码")
if _SOURCE not in sys.path:
    sys.path.insert(0,_SOURCE)

_KB = Path(__file__).resolve().parents[1] / "XM卡片知识库"
_TYPES = {"string": (str,), "integer": (int,), "number": (int, float),
          "boolean": (bool,), "object": (dict,), "array": (list,)}


@cache
def _knowledge():
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    # Only filenames in the repository are read. Never interpolate an AI-supplied type.
    index = read(_KB / "manifest.json")
    cards = {kind: read(_KB / item["file"])["fields"] for kind, item in index["cards"].items()}
    return cards, read(_KB / "rules/containers.json"), read(_KB / "rules/parameters.json")


def _fields(params, specs, loc, errors):
    """Check stored JSON types, including integer strings used by keyboard panels."""
    before = len(errors)
    if not isinstance(params, dict):
        errors.append(f"{loc} 参数必须是对象")
        return False
    for key, value in params.items():
        path = f"{loc}.{key}"
        if key not in specs:
            errors.append(f"{path} 未知字段，请核对卡片参数名")
            continue
        spec = specs[key]
        if isinstance(spec, str):
            spec = {"type": spec}
        kind = spec.get("type")
        kinds = kind if isinstance(kind, list) else [kind]
        if all(t in _TYPES for t in kinds) and not any(type(value) in _TYPES[t] for t in kinds):
            errors.append(f"{path} 需要 {' 或 '.join(kinds)} 类型")
            continue
        options = spec.get("allowedEnum", spec.get("enum"))
        if options and value not in options:
            errors.append(f"{path} 只能是 {'、'.join(map(str, options))}")
        elif value in spec.get("exclude", []):
            errors.append(f"{path} 与当前引擎冲突。{spec.get('meaning', '')}")
        bounds = spec.get("uiRange")
        if bounds and value != "":
            lo, hi = bounds
            try:
                number = int(value) if isinstance(value, str) else value
                if not lo <= number <= hi:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{path} 必须在 {lo} 至 {hi} 之间")
        children = spec.get("children")
        if children and isinstance(value, dict) and not _fields(value, children, path, errors):
            continue
        if key == "YOLO目标类别" and not all(isinstance(item, str) and item.strip() for item in value):
            errors.append(f"{path} 必须是类别名称列表")
        if key == "循环设置":
            limits = children["值"]["rangeByMode"].get(value.get("方式", "次数"))
            if limits and (type(value.get("值")) is not int or not limits[0] <= value["值"] <= limits[1]):
                errors.append(f"{path}.值 需要 {limits[0]} 至 {limits[1]} 的整数")
            term = value.get("终止")
            if isinstance(term, dict) and term.get("启用") and not term.get("节点"):
                errors.append(f"{path}.终止 缺少目标节点 ID")
    return len(errors) == before


def _local_file(path):
    """Return None when checking would require resolving a name, share or link."""
    if not path.is_absolute() or ".." in path.parts or path.as_posix().startswith("//"):
        return None
    if os.name == "nt":
        if not re.fullmatch(r"[A-Za-z]:", path.drive) or path.is_reserved():
            return None
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) != 3:  # DRIVE_FIXED
            return None
    try:
        for part in (*reversed(path.parents), path):
            info = part.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                return None
        return stat.S_ISREG(info.st_mode)
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return None


def _resource(value, label, errors, warnings):
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} 缺少资源，请提供实际文件或资源名称")
    elif any(word in value for word in ("示例素材", "示例片段", "示例模型", "示例.png", "占位", "XM_TEST_ONLY")):
        errors.append(f"{label} 是样例占位资源，请替换为实际资源")
    else:
        found = _local_file(Path(value))
        if found is None:
            warnings.append(f"{label} 未核实，请在 XM 中确认路径或资源名称可用")
        elif not found:
            errors.append(f"{label} 文件不存在或不是普通文件")


def _image(params, loc, yolo, errors, warnings):
    if yolo:
        _resource(params.get("YOLO模型"), f"{loc}.YOLO模型", errors, warnings)
        return
    templates = params.get("图片列表")
    if not templates:
        errors.append(f"{loc}.图片列表 缺少模板")
        return
    schema = _knowledge()[0]["图片"]["图片列表"]["children"]
    for i, item in enumerate(templates, 1):
        path = f"{loc}.图片列表[{i}]"
        if _fields(item, schema, path, errors):
            _resource(item.get("saved_path"), f"{path}.saved_path", errors, warnings)


def _geometry(value, loc, errors, point=False):
    try:
        numbers = [int(part) for part in value.replace("，", ",").split(",")]
        if len(numbers) == (2 if point else 4) and all(n > 0 for n in numbers[2:]):
            return
    except ValueError:
        pass
    expected = "x,y" if point else "x,y,宽,高，宽高必须为正"
    errors.append(f"{loc} 请填写整数坐标 {expected}")


def _change(p, loc, errors, warnings):
    direction = p.get("侦测模式") == "方向侦测"
    kind = p.get("侦测类型", "图片")
    if direction and kind == "文字":
        errors.append(f"{loc} 方向侦测不支持文字")
    if p.get("输出中心坐标") and not direction:
        errors.append(f"{loc} 仅方向侦测支持输出中心坐标")
    if p.get("超时模式") == "限时" and not p.get("超时秒数"):
        errors.append(f"{loc} 限时侦测缺少超时秒数")
    if kind != "YOLO" or p.get("识别范围"):
        _geometry(p.get("识别范围", ""), f"{loc}.识别范围", errors, point=kind == "颜色" and not direction)
    required = [] if direction or p.get("目标状态") in ("出现", "目标出现") else ["基础条件"]
    if direction or p.get("目标状态") != "目标消失":
        required.append("目标条件")
    for key in required:
        cond = p.get(key, {})
        if kind in ("图片", "YOLO"):
            _image(cond, f"{loc}.{key}", kind == "YOLO", errors, warnings)
        else:
            field = "色值" if kind == "颜色" else "识别文本"
            if not cond.get(field, "").strip():
                errors.append(f"{loc}.{key} 缺少{field}")


def _members(kind, params, loc, errors, warnings):
    rule = _knowledge()[1]
    members = params.get("成员", [])
    limit = rule["member_count"]
    if not limit["min"] <= len(members) <= limit["max"]:
        errors.append(f"{loc} 成员数量必须在 {limit['min']} 至 {limit['max']} 之间")
        return
    if kind == "组合":
        from mainapp.script_engine.combination import validate
        try:
            validate(params, len(members))
        except ValueError as exc:
            errors.append(f"{loc}.{exc}")
    settings = params.get("成员设置", [])
    for key in rule["aligned_arrays"]:
        if (key == "成员设置" or key in params) and len(params.get(key, [])) != len(members):
            errors.append(f"{loc}.{key} 必须与成员数量一致")
    ids = params.get("成员ID", [])
    if any(not isinstance(item, str) or not item.strip() for item in ids) or len(set(ids)) != len(ids):
        errors.append(f"{loc}.成员ID 必须是非空且不重复的字符串")
    for index, (name, child) in enumerate(zip(members, settings), 1):
        if name not in rule["allowed_members"][kind]:
            errors.append(f"{loc} 第 {index} 个成员不支持此类型，可用 {'、'.join(rule['allowed_members'][kind])}")
        else:
            _card(name, child, f"{loc}.成员设置[{index}]({name})", errors, warnings)


def _card(kind, p, loc, errors, warnings):
    cards, containers, data = _knowledge()
    if not isinstance(kind, str) or kind not in cards:
        errors.append(f"{loc} 未知卡片类型")
        return
    specs=cards[kind]
    if kind in ("图片","OCR","颜色","鼠标","键盘"):
        from mainapp.script_engine.capture_profile import WINDOW_MODES, REGION_MODES
        specs={**specs,"窗口来源":{"type":"string","enum":WINDOW_MODES}}
        window=specs.get("目标窗口")
        if window:
            specs["目标窗口"]={**window,"children":{**window["children"],"xm_capture":"object"}}
        if kind in ("图片","OCR","颜色"):
            specs["范围来源"]={"type":"string","enum":REGION_MODES}
    if not _fields(p, specs, loc, errors):
        return

    def require(key):
        if not p.get(key) or (isinstance(p[key], str) and not p[key].strip()):
            errors.append(f"{loc} 缺少{key}")

    if p.get("图片存储子文件夹") in ("图片_P001", "侦测_P001"):
        errors.append(f"{loc}.图片存储子文件夹 使用了样例编号 P001，请移除此字段并由 XM 分配")
    if p.get("绑定目标窗口"):
        target = p.get("目标窗口", {})
        hwnd = target.get("hwnd")
        if type(hwnd) is not int or hwnd <= 0:
            errors.append(f"{loc} 绑定目标窗口需要正整数 目标窗口.hwnd")
        elif target.get("title") == "XM_TEST_ONLY":
            errors.append(f"{loc} 绑定了知识库占位窗口，请重新选择实际窗口")
    elif any(p.get(key) == "后台模式" for key in ("输入模式", "识别模式", "识图模式", "正则点击输入模式")):
        warnings.append(f"{loc} 后台模式需要在运行环境中绑定有效窗口")

    if kind in ("调用","返回","进度"):
        from mainapp.script_engine.contracts import call_options, validate_return, progress_options
        try:
            {"调用":call_options,"返回":validate_return,"进度":progress_options}[kind](p)
        except ValueError as exc:
            errors.append(f"{loc} {exc}")
    if kind=="场景":
        from mainapp.script_engine.scenes import validate
        try:
            validate(p)
        except ValueError as exc:
            errors.append(f"{loc} {exc}")
    if kind == "稳定" or kind in ("键盘","鼠标") and "post_wait" in p:
        from mainapp.script_engine.stability import validate
        try:
            validate(p if kind == "稳定" else p["post_wait"])
        except ValueError as exc:
            errors.append(f"{loc}.等待画面稳定 {exc}")
    if kind in containers["allowed_members"]:
        _members(kind, p, loc, errors, warnings)
    elif kind == "启停":
        if p.get("启停控制") == "热键控制" and p.get("启停热键") in ("键盘单键", "键盘组合键"):
            require("启停按键")
    elif kind == "键盘":
        if p.get("按键类型") != "输入文本":
            require("按键")
        elif not p.get("使用传入参数") and not p.get("文本"):
            errors.append(f"{loc} 输入文本需要文本或传入参数")
    elif kind == "鼠标":
        if p.get("移动坐标") or (p.get("执行方式") == "移动" and not p.get("使用传入参数")):
            _geometry(p.get("移动坐标", ""), f"{loc}.移动坐标", errors, point=True)
        for axis in ("X", "Y"):
            minimum = p.get(f"{axis}轴偏移最小值", 0)
            if minimum > p.get(f"{axis}轴偏移最大值", minimum):
                errors.append(f"{loc} {axis}轴偏移最小值不能大于最大值")
    elif kind == "OCR":
        if not p.get("使用传入参数"):
            _geometry(p.get("识别范围", ""), f"{loc}.识别范围", errors)
        if p.get("操作模式") != "提取文字":
            require("识别文本")
    elif kind == "颜色":
        if p.get("识别范围"):
            _geometry(p["识别范围"], f"{loc}.识别范围", errors)
        else:
            for point in re.split("[丨|]", p.get("坐标", "")):
                _geometry(point, f"{loc}.坐标", errors, point=True)
        if not all(re.fullmatch(r"#?(?:[a-fA-F0-9]{3}){1,2}(?:\s*-\s*[a-fA-F0-9]{6})?", s.strip())
                   for s in re.split("[丨,，]", p.get("颜色", ""))):
            errors.append(f"{loc}.颜色 请填写有效的十六进制色值，如 #12AB34")
    elif kind == "图片":
        yolo = "YOLO模型" in (p.get("截图模式"), p.get("识别引擎"))
        if not yolo or p.get("识别范围"):
            _geometry(p.get("识别范围", ""), f"{loc}.识别范围", errors)
        _image(p, loc, yolo, errors, warnings)
    elif kind == "变化":
        _change(p, loc, errors, warnings)
    elif kind == "延迟":
        mode = p.get("延迟模式", "固定延迟")
        if mode == "随机延迟" and p.get("抖动最小值", 0) > p.get("抖动最大值", 0):
            errors.append(f"{loc} 抖动最小值不能大于抖动最大值")
        if mode == "指定时间" and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d", p.get("目标时间", "")):
            errors.append(f"{loc}.目标时间 需要本地时间 HH:mm:ss")
        if (mode == "参数延迟") != p.get("使用传入参数", False):
            errors.append(f"{loc} 仅参数延迟模式需要启用使用传入参数")
    elif kind == "中转":
        source = p.get("传入参数类型", "范围")
        if p.get("数据处理方式") not in data["relay_processes"][source]:
            errors.append(f"{loc} {source}的处理方式只能是 {'、'.join(data['relay_processes'][source])}")
    elif kind == "录制":
        key = "寻路录制路径" if p.get("录制类型") == "3D寻路录制" else "录制数据名"
        _resource(p.get(key), f"{loc}.{key}", errors, warnings)
    elif kind == "系统":
        action = p.get("操作类型")
        require("操作类型")
        if action in ("打开程序", "语音播报"):
            field = "程序路径" if action == "打开程序" else "音频文件"
            _resource(p.get(field), f"{loc}.{field}", errors, warnings)
        elif action == "结束进程":
            require("结束程序")
            if p.get("结束程序") == "XM_TEST_ONLY.exe":
                errors.append(f"{loc}.结束程序 是知识库占位进程，请改为实际目标")
        elif action == "构建计时器":
            require("计时时长")
            if p.get("提示音播报") and p.get("提示音文件"):
                _resource(p["提示音文件"], f"{loc}.提示音文件", errors, warnings)
        if action in ("关机", "重启", "打开程序", "结束进程"):
            warnings.append(f"{loc} 将执行“{action}”，运行前请确认目标和操作")

    if kind in data["producer_flags"] and kind != "变化":
        flags = data["producer_flags"][kind]
        if any(p.get(key) for key in flags) != p.get("参数传出", False):
            errors.append(f"{loc} 参数传出需同时开启总开关并选择至少一项输出内容")


def check_params(graph: dict) -> tuple[list[str], list[str]]:
    """Check a structurally validated XM graph. The native compiler checks topology."""
    errors, warnings = [], []
    from mainapp.script_engine.capture_profile import resolve,normalize
    settings=graph.get("settings",{})
    if "capture_default" in settings:
        try:
            normalize(settings["capture_default"])
        except ValueError as exc:
            errors.append(str(exc))
    for node in graph["nodes"]:
        label=f"节点 {node['id']}（{node['type']}）"
        try:
            params=resolve(node["type"],node["params"],settings)
            _card(node["type"],params,label,errors,warnings)
        except ValueError as exc:
            errors.append(f"{label} {exc}")
    from mainapp.script_engine.scenes import definitions
    try:
        for key,scene in definitions(graph.get("settings",{})).items():
            for i,cond in enumerate(scene["recognizers"]):
                kind,p = cond["type"],dict(cond["params"])
                if kind=="YOLO":
                    kind,p["识别引擎"] = "图片","YOLO模型"
                _card(kind,p,f"场景 {key}.recognizers[{i}]",errors,warnings)
    except (ValueError,TypeError,AttributeError) as exc:
        errors.append(f"场景配置错误 {exc}")
    loop = _knowledge()[0]["OCR"]["循环设置"]
    for i, edge in enumerate(graph.get("edges", []), 1):
        if edge.get("params"):
            _fields(edge["params"], {"循环设置": loop}, f"连线 {i}", errors)
    return errors, warnings
