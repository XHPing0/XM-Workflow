"""Thin MCP clients for the portable editor's single-window observation session."""
import json
import time
from typing import Any, Literal

from mcp.types import CallToolResult, ImageContent, TextContent

from . import checks, debug_tools, live_tools, workflow
from .editing import NodeEdit, Patch
from .library_tools import xm_update_workflow
from .whitebox import ProgramUse
from mainapp.xm_control import documents


def _call(operation, **data):
    return live_tools.call("vision", operation=operation, **data)


def _job(operation, target_id, **data):
    if live_tools.cancelled():
        raise RuntimeError("已取消观察请求。")
    key = _call(operation, target_id=target_id, **data)["job_id"]
    deadline = time.monotonic() + 55
    while time.monotonic() < deadline and not live_tools.cancelled():
        time.sleep(.04)
        result = _call("poll", target_id=target_id, job_id=key)
        if not result.get("pending"):
            return result
    _call("cancel", target_id=target_id, job_id=key)
    raise TimeoutError("观察任务超时或已取消，请检查编辑器状态。")


def _media(data, pictures=None):
    if pictures is None:
        pictures = [data.pop("png")]
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return CallToolResult(structuredContent=data, content=[
        TextContent(type="text", text=text),
        *(ImageContent(type="image", mimeType="image/png", data=png) for png in pictures)
    ])


def xm_list_windows(query: str = "", limit: int = 50) -> dict[str, Any]:
    """列出可见应用窗口的标题、进程、客户区屏幕位置与尺寸、DPI。需本次观察授权。
    优先按标题或进程名过滤，最多 100 项。只用最新查询的 window_id 绑定，编号有效 120 秒。
    """
    return _call("windows", query=query, limit=limit)


def xm_bind_window(window_id: str) -> dict[str, Any]:
    """锁定一个枚举结果，返回 target_id 和可合入卡片 params 的 binding。切换清空旧画面与示范。
    capture_default 可显式合入工作流 settings，xm_capture.region 为默认区域。仅绑定不修改工作流。客户区物理像素从左上角开始，矩形为 [x,y,宽,高]。
    """
    return _call("bind", window_id=window_id)


def xm_release_window(target_id: str) -> dict[str, Any]:
    """释放本次窗口，清空临时画面、未保存的示范与待取结果。保留已保存的模板和工作流。"""
    return _call("release", target_id=target_id)


def xm_capture_window(target_id: str, rect: list[int] | None = None, frame_id: str | None = None) -> CallToolResult:
    """仅截取已绑定窗口的客户区或指定 [x,y,宽,高]。返回 PNG 和临时 frame_id。
    rect 是原始客户区物理像素，预览坐标须按 client_px_per_preview_px 换算后加上 rect 原点。
    省略 frame_id 重新采集。指定时可按 rect 查看该帧内的局部，保持编号，frame_rect 为缓存范围。过期或绑定变化报错。
    preview_scaled 表示是否缩放预览。取色、裁剪、识别使用缓存中的原始尺寸画面。frame_number 是同一流的帧序。
    不保存、不激活、不回退桌面。临时画面最长保留 10 分钟，最多 12 张、192 MiB。
    """
    return _media(_job("capture", target_id, rect=rect, frame_id=frame_id))


def xm_sample_colors(target_id: str, frame_id: str, points: list[list[int]]) -> dict[str, Any]:
    """读取画面内 1 至 32 个客户区 [x,y] 像素，返回十六进制色值及颜色卡参数。"""
    return _call("sample", target_id=target_id, frame_id=frame_id, points=points)


def xm_crop_template(target_id: str, frame_id: str, rect: list[int], name: str,
                     threshold: int = 90, apply: bool = False) -> CallToolResult:
    """预览裁剪找图素材，rect 为客户区坐标。仅明确要求保存时传 apply=true。
    从原始帧裁剪无损 PNG，预览可能缩放。阈值 100 搭配图片卡原图精确匹配可逐像素核对。
    保存到库内 .xm-assets，按名称与内容摘要去重。返回可放入图片列表的 template。不会修改工作流。
    """
    return _media(_job("crop", target_id, frame_id=frame_id, rect=rect, name=name,
                       threshold=threshold, apply=apply))


def xm_list_templates(query: str = "", limit: int = 50) -> dict[str, Any]:
    """在当前库按名称查找 MCP 保存的模板。返回图片列表项，默认相似度 90，可改 name 末尾的 -N。"""
    return _call("templates", query=query, limit=limit)


def _effective(kind,params,*,target_id=None,settings=None):
    """Freeze a profile for this read-only probe without editing the stored card."""
    from mainapp.script_engine.capture_profile import resolve
    if settings is None and (params.get("窗口来源")=="工作流" or
            params.get("范围来源")=="跟随捕获" and not params.get("绑定目标窗口")):
        if target_id is None:
            raise ValueError("缺少已授权目标窗口。")
        settings=_call("capture_settings",target_id=target_id)
    effective=resolve(kind,params,settings or {})
    if effective is not params and effective.get("绑定目标窗口"):
        effective["窗口来源"]="独立窗口"
        if effective.get("识别范围"):
            effective["范围来源"]="自定义区域"
    return effective


def _check(card_type, params):
    if card_type == "图片" and "YOLO模型" in (params.get("截图模式"), params.get("识别引擎")):
        raise ValueError("单卡测试支持模板图片。YOLO 请使用已配置的实机工作流。")
    errors, warnings = checks.check_params({"nodes": [{"id": 1, "type": card_type, "params": params}]})
    if errors:
        raise ValueError("\n".join(errors))
    return warnings


def xm_test_card(target_id: str, frame_id: str, card_type: Literal["图片", "OCR", "颜色"],
                 params: dict[str, Any]) -> CallToolResult:
    """在指定真实画面上单独测试模板图片、OCR 或颜色卡，params 按 xm_card 填写。
    图片卡可设置识别引擎为模板匹配、原图精确匹配为 true，按原尺寸比较颜色。模板名末尾 -100 要求匹配像素完全一致。
    返回匹配、候选分数、文字或色差以及标注图。黄色为范围，绿色为命中。只读取库内模板。
    窗口来源为工作流时读取当前画布的默认选区，目标必须与已授权窗口一致。不会改变绑定。
    不触发正则点击、后续卡片或任何输入。OCR 返回范围中心，非单字定位。
    """
    params=_effective(card_type,params,target_id=target_id)
    warnings = _check(card_type, params)
    result = _job("test", target_id, frame_id=frame_id, card_type=card_type, params=params)
    return _media({**result, "warnings": warnings})


def xm_compare_frames(target_id: str, before_id: str, after_id: str, rect: list[int] | None = None,
                      tolerance: int = 12) -> CallToolResult:
    """比较同一绑定下的两张画面或指定共同区域，返回变化数、占比、客户区包围框和红色差异图。
    任一 RGB 通道变化大于 tolerance (0 至 255) 即计入。像素变化不能单独证明业务成功。
    """
    return _media(_job("compare", target_id, before_id=before_id, after_id=after_id,
                       rect=rect, tolerance=tolerance))


class Label(workflow.Input):
    frame_id: str
    matched: bool


def xm_tune_card(target_id: str, card_type: Literal["图片", "OCR", "颜色"], params: dict[str, Any],
                 samples: list[Label], candidates: list[int] | None = None) -> dict[str, Any]:
    """在 2 到 8 张带有正负标签的独立截图上比较原配置与候选配置，返回 recommended_changes，不写文件。
    图片用单模板相似度百分比，颜色用各通道统一容差，OCR 用范围各边扩展像素（负数内缩）。
    可指定至多 12 个候选值。先新图复测，再把建议合入 xm_update_workflow 的 update_nodes[].params。
    """
    params=_effective(card_type,params,target_id=target_id)
    warnings = _check(card_type, params)
    result = _job("tune", target_id, card_type=card_type, params=params,
                  frame_ids=[s.frame_id for s in samples], expected=[s.matched for s in samples],
                  candidates=candidates)
    return {**result, "warnings": warnings}


def xm_optimize_node(name: str, revision: str, node_id: int, target_id: str, samples: list[Label],
                     candidates: list[int] | None = None, validation: list[Label] | None = None,
                     apply: bool = False, program_uses: list[ProgramUse] | None = None) -> dict[str, Any]:
    """读取指定版本的卡片并调优。可给独立 validation 画面复验。默认仅预览，不启动工作流。
    只有改善原配置且全部样本通过才提供修改。明确要求写回才传 apply=true，写回前校验版本并备份。
    """
    doc = documents.read(workflow.library(), name, revision)
    node = next((n for n in doc.graph["nodes"] if n["id"] == node_id), None)
    if not node or node["type"] not in ("图片", "OCR", "颜色"):
        raise ValueError("请指定图片、OCR 或颜色卡片的节点编号。")
    validation = validation or []
    ids = [s.frame_id for s in samples + validation]
    if len(validation) > 8 or len(ids) != len(set(ids)):
        raise ValueError("复验图最多 8 张，且不能重复使用同一画面。")
    kind=node["type"]
    params=_effective(kind,node["params"],settings=doc.graph.get("settings",{}))
    tuning = xm_tune_card(target_id, kind, params, samples, candidates)
    changes = tuning["recommended_changes"]
    result = {"name": name, "revision": revision, "node_id": node_id, "tuning": tuning, "validation": [],
              "saved": False, "executed": False, "can_apply": False}
    if not tuning["passed_on_samples"]:
        return {**result, "reason": "没有可通过全部样本的配置。"}
    if not changes:
        return {**result, "reason": "原配置已满足样本预期，无需修改。"}
    candidate = {**params, **changes}
    _check(kind, candidate)
    for sample in validation:
        tested = _job("test", target_id, frame_id=sample.frame_id, card_type=kind, params=candidate)
        result["validation"].append({"frame_id": sample.frame_id, "matched": tested["matched"],
                                     "expected": sample.matched})
    if any(v["expected"] != v["matched"] for v in result["validation"]):
        return {**result, "reason": "独立画面复验未通过，保留原文件。"}
    if live_tools.cancelled():
        raise RuntimeError("已取消调参，未写入。")
    if "识别范围" in changes and node["params"].get("范围来源")=="跟随捕获":
        changes={**changes,"范围来源":"自定义区域"}
    patch = Patch(update_nodes=[NodeEdit(id=node_id, params=changes)])
    update = xm_update_workflow(name, revision, patch, apply=apply, program_uses=program_uses)
    result.update(update, can_apply=True, independently_tested=bool(validation))
    return result


def xm_run_observed(name: str, revision: str, target_id: str, rect: list[int] | None = None,
                    timeout_ms: int = 10000,settle_ms: int = 250,tolerance: int = 12,
                    enabled_triggers: list[str] | None = None) -> CallToolResult:
    """仅在明确要求实机观察运行时使用。对指定窗口截图，按原有绑定真实运行一次已保存的直接启动流程，
    再截图并对比。设置了默认窗口的图只观察该窗口的捕获区域，可用 rect 指定更小范围。启用触发器时需明确传入 enabled_triggers 并共用该目标。普通流程按原有绑定执行。
    超时 100 至 30000 毫秒，结束后等待 0 至 5000 毫秒。不自动重试，失败时先查询会话状态。
    """
    if not (100 <= timeout_ms <= 30000 and 0 <= settle_ms <= 5000 and 0 <= tolerance <= 255):
        raise ValueError("请核对运行时限、稳定等待和像素容差。")
    doc = documents.read(workflow.library(), name, revision)
    if not any(n["type"] == "启停" and n.get("params", {}).get("启停控制") == "直接启动"
               for n in doc.graph["nodes"]):
        raise ValueError("自动观察仅支持直接启动。热键工作流请分别截图和比较。")
    default=doc.graph.get("settings",{}).get("capture_default")
    options={}
    if default is not None:
        from mainapp.script_engine.capture_profile import normalize,rectangle
        options["profile"]=normalize(default)
        area=options["profile"]["xm_capture"]["region"]
        rect=list(rectangle(rect if rect is not None else area,area))
    before = _job("capture", target_id, rect=rect,**options)
    pictures = [before.pop("png")]
    result = {"name": name, "revision": revision, "before": before, "executed": None, "compared": False}
    try:
        report = debug_tools._live(doc,timeout_ms,result,observe_target=target_id,enabled_triggers=enabled_triggers)
        result["report"] = report
        time.sleep(settle_ms / 1000)
        after = _job("capture", target_id, rect=rect,**options)
        pictures.append(after.pop("png"))
        result["after"] = after
        diff = _job("compare", target_id, before_id=before["frame_id"], after_id=after["frame_id"],
                    rect=rect, tolerance=tolerance)
        pictures.append(diff.pop("png"))
        result.update(compared=True, difference=diff)
    except (ValueError, OSError, RuntimeError) as exc:
        result.update(error=str(exc), advice="观察不完整。先查运行状态与日志，禁止据此重复执行。")
    return _media(result, pictures)


def xm_record_demo(target_id: str, action: Literal["request", "status", "finish", "discard"],
                   demo_id: str = "", seconds: int = 30) -> dict[str, Any]:
    """请求显示示范面板。用户在本机点击开始后，记录目标客户区的鼠标点击与拖动，按键由面板显式添加。
    5 到 120 秒，最多 100 个动作。除 request 外均传 demo_id。finished 后可用 xm_demo_to_workflow。
    同步保存画面须用户另外勾选。recording_id 可查对应本地历史，读取和导出画面仍需分别授权。
    """
    return _call("demo", target_id=target_id, action=action, demo_id=demo_id, seconds=seconds)


def demonstration_graph(steps, binding, keep_timing=True):
    if not steps:
        raise ValueError("示范没有完整动作，请重新录制。")
    nodes, edges = [], []

    def add(kind, params, note):
        i = len(nodes) + 1
        if i > 500:
            raise ValueError("展开后超过 500 张卡，请分段示范。")
        nodes.append({"id": i, "type": kind, "params": params, "annotation": note})
        if i > 1:
            edges.append({"from": {"node": i - 1, "port": "启动" if i == 2 else "出口"},
                          "to": {"node": i, "port": "入口"}})

    def wait(ms):
        if keep_timing and ms >= 10:
            add("延迟", {"延迟模式": "固定延迟", "时长": ms}, "示范间隔")

    def pointer(mode, key, point, duration=0):
        add("鼠标", {**binding, "执行方式": mode, "按键": key, "移动坐标": f"{point[0]},{point[1]}",
                     "长按时长": duration, "输入模式": "前台模式"}, f"示范 · {mode}{key if mode != '移动' else ''}")

    add("启停", {"启停控制": "直接启动"}, "示范回放，运行前核对窗口与坐标")
    last = steps[0]["start"]
    for step in steps:
        wait(step["start"] - last)
        if "key" in step:
            add("键盘", {**binding, "按键": step["key"], "按键类型": "单一按键", "执行方式": "单击",
                         "输入模式": "前台模式"}, "示范 · 手动添加按键")
        elif step.get("path"):
            pointer("按住", step["button"], step["point"])
            at = step["start"]
            for t, point in step["path"]:
                wait(t - at)
                pointer("移动", step["button"], point)
                at = t
            wait(step["end"] - at)
            if step["end_point"] != step["path"][-1][1]:
                pointer("移动", step["button"], step["end_point"])
            pointer("松开", step["button"], step["end_point"])
        else:
            pointer("单击", step["button"], step["point"], step["end"] - step["start"] if keep_timing else 0)
        last = step["end"]
    return workflow.Graph.model_validate({"nodes": nodes, "edges": edges})


def xm_demo_to_workflow(target_id: str, demo_id: str, name: str, keep_timing: bool = True,
                        apply: bool = False) -> dict[str, Any]:
    """将已结束的示范转为带窗口绑定的可编辑鼠标、按键和延迟卡片。默认预览，明确要求新建后传 apply=true。
    跳过第一步前等待，保留后续操作间隔。拖动为采样路径，回放前请核对。不会覆盖同名文件或实机执行。
    """
    data = _call("steps", target_id=target_id, demo_id=demo_id)
    spec = demonstration_graph(data["steps"], data["binding"], keep_timing)
    graph, warnings = workflow.prepare(name, spec)
    result = {"name": name, "compiled": True, "saved": False, "executed": False,
              "graph": graph, "warnings": warnings, "steps": len(data["steps"])}
    if apply:
        path = workflow.publish(name, graph)
        result.update(file=str(path), saved=True, revision=documents.read(path.parent.parent, name).revision)
    return result
