"""Read XM's checked-in knowledge base. Only the manifest selects files."""

import json
from pathlib import Path
from typing import Any

from . import whitebox
from .toolset import VERSION


_ROOT = Path(__file__).resolve().parents[1] / "XM卡片知识库"
_RULE_LABELS = {
    "conditions": "条件", "connections": "连线", "containers": "容器",
    "loops": "循环", "parameters": "参数", "ports": "端口",
    "resources": "资源", "workflow-format": "工作流格式",
}
_EVIDENCE = {
    "sources", "source", "evidence", "nestedSource", "observedIn", "uiSample",
    "panel", "origin", "panelReport", "panelChecks", "snippetCompilation",
    "readOnlyOrLegacy", "modeChanges",
}


def _read(file: str = "manifest.json") -> dict:
    path = (_ROOT / file).resolve()
    if not path.is_relative_to(_ROOT) or path.suffix != ".json":
        raise ValueError("知识库索引包含无效路径")
    return json.loads(path.read_text(encoding="utf-8"))


def _key(name: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("请输入非空名称")
    return name.strip().casefold()


def _compact(value):
    if isinstance(value, dict):
        return {k: _compact(v) for k, v in value.items() if k not in _EVIDENCE}
    if isinstance(value, list):
        return [_compact(v) for v in value]
    return value


def _rules(index):
    for item in index["rules"]:
        name = Path(item["file"]).stem
        yield {"name": name, "label": _RULE_LABELS.get(name, item["title"]), **item}


def _scenarios(index):
    for item in index["scenarios"]:
        number, name = Path(item["file"]).stem.split("-", 1)
        yield {"id": number, "name": name, **item}


def catalog(query: str = "") -> dict[str, Any]:
    """按类型、别名、用途、参数、规则或场景关键词检索。先查原生能力，空查询列出全部目录和白盒规则。"""
    if not isinstance(query, str):
        raise ValueError("查询必须是字符串")
    index = _read()
    terms = query.casefold().split()

    def matches(*values):
        text = " ".join(values).casefold()
        return not terms or any(term in text for term in terms)

    cards = {}
    for kind, meta in index["cards"].items():
        if not matches(kind, meta["label"], meta["category"], meta["purpose"], *meta["aliases"]):
            fields = _read(meta["file"])["fields"]
            options = [v for field in fields.values() for v in field.get("enum", []) if isinstance(v, str)]
            if not matches(*fields, *options):
                continue
        cards[kind] = {k: v for k, v in meta.items() if k not in ("file", "manual", "ports")}
    rules = [{"name": r["name"], "label": r["label"], "title": r["title"]}
             for r in _rules(index) if matches(r["name"], r["label"], r["title"],
                                              *(("运行中心", "监护", "触发器", "会话", "回放", "时间轴", "工作区", "权限", "工具箱", "融合界面", "视觉工作台", "无损录制", "端口面板")
                                                if r["name"] == "workflow-format" else ()))]
    if matches(*whitebox.RULE.values(), "原生", "黑盒", "灰盒", "反向推动", "外部能力", "能力缺口"):
        rules.append(whitebox.RULE.copy())
    scenarios = [{k: v for k, v in s.items() if k != "file"}
                 for s in _scenarios(index) if matches(s["id"], s["name"], s["intent"], s["summary"])]
    guide = [whitebox.GUIDE, *index["guide"],
             "全局触发器见工作流格式与示例 19。先查 xm_list_triggers，实机执行前核对目标和已启用规则。",
             "工作流默认窗口用 settings.capture_default，仅使用用户选定窗口的真实返回值。图片、OCR 和颜色卡可跟随捕获区域，单独指定时使用客户区物理坐标。详细规则见工作流格式。",
             "编排前检查 xm_editor_status 的 workspace。若 pending_edits 为真，先核对待应用的本机修改。回看游标不是执行位置。",
             "组合、顺序、场景的端口面板只改变显示。连线使用原生端口名。预览图按 rect 和 client_px_per_preview_px 换算，原图精确匹配用布尔字段。",
             "运行中心用 xm_run_overview 先核对会话、版本、节点、进度与瓶颈，继续查询时固定 session_id。"
             "只根据真实保留的事件和证据判断，不能用邻近帧替代识别输入。",
             "运行监护见工作流格式与示例 20。xm_watchdog_status 查询运行预算，xm_list_incidents 列出可供诊断的事故。",
             "便携版可在用户授权后观察指定窗口。先核对 xm_editor_status 的 vision，然后按名称查询和绑定。"
             "以客户区物理像素为准，取样后用 xm_test_card 核对。示范需本机开始。观察、写入、真实执行分别确认。"]
    if terms and not (cards or rules or scenarios):
        guide.append("关键词未命中不代表缺少能力。先空查询、换用别名并核对组合，缺环境信息时向用户确认。")
    return {"mcpVersion": VERSION, "afVersion": index["afVersion"], "guide": guide,
            "cards": cards, "rules": rules, "scenarios": scenarios}


def card(name: str) -> dict[str, Any]:
    """用内部类型、界面名称或别名查可用端口、配置字段和冲突。"""
    key = _key(name)
    for kind, meta in _read()["cards"].items():
        if key not in {v.casefold() for v in (kind, meta["label"], *meta["aliases"])}:
            continue
        data = _read(meta["file"])
        ports = data["ports"]
        data["ports"] = {"common": ports["common"], "dynamic": ports["dynamic"]}
        if kind=="场景":
            data["scene_definition"] = {"settings.scenes":scenario("15")["graph"]["settings"]["scenes"],
                    "candidate_fields":["scene_id","source_id","revision","branch_id","priority","enabled",
                                        "confirm_frames","hold_ms","label"],
                    "branches":"场景·<branch_id>，本图省略 source_id。使用 xm_list_scenes 查公共定义。",
                    "combine":"recognizers 支持颜色、图片、OCR、YOLO。operator 支持 all、any、at_least，可逐项 negate。"}
        if kind in ("启停","调用","返回","进度"):
            example = scenario("16")["graph"]
            data["subworkflow"] = {"settings.contract":example["settings"]["modules"][0]["graph"]["settings"]["contract"],
                    "params":next(n["params"] for n in example["nodes"] if n["type"]==kind),
                    "guide":"先用 xm_list_subworkflows 核对 ID、端口与版本。按 xm_scenario(16) 的变量映射编排。"
                            "子图使用唯一直接启动入口，含外部动作时禁止自动重试。"}
        if kind in ("键盘", "鼠标"):
            data["ports"]["post_wait"] = {"outputs": ["出口", "超时", "采集失败"]}
        data["scenarios"] = [Path(file).stem for file in data["scenarios"]]
        # The recording card also lists internal defaults that the panel never writes.
        pathfinder = data["fields"].get("寻路设定")
        if pathfinder:
            pathfinder["children"] = {k: v for k, v in pathfinder["children"].items() if "panel" in v}
            pathfinder["note"] = "只列面板可配置的寻路参数，更新时保留其他引擎设置。"
        data["guide"] = "新建只填写 role 为配置的字段，遵守 when 和 requiredWhen，避开 exclude 和 conflicts。示例素材、窗口和坐标需按实际环境核对。"
        if kind in ("系统", "顺序"):
            data["guide"] += whitebox.GUIDE
        return _compact(data)
    raise ValueError("未找到卡片，请用目录中的类型、界面名称或别名")


def rule(name: str) -> dict[str, Any]:
    """用规则名、中文简称或完整标题查约束。"""
    key = _key(name)
    if key in whitebox.RULE.values():
        return whitebox.rule()
    for item in _rules(_read()):
        if key in (item["name"], item["label"], item["title"]):
            return {"name": item["name"], **_compact(_read(item["file"]))}
    raise ValueError("未找到规则，请用目录中的规则名或标题")


def scenario(name: str) -> dict[str, Any]:
    """按编号、名称或意图返回无改动的合成工作流图与素材说明。"""
    key = _key(name)
    for item in _scenarios(_read()):
        aliases = (item["id"], item["id"].lstrip("0"), item["name"], item["intent"],
                   Path(item["file"]).stem)
        if key in {v.casefold() for v in aliases}:
            data = _read(item["file"])
            return {
                "id": item["id"], "intent": item["intent"], "title": data["title"],
                "description": data["description"], "graph": data["graph"],
                "resources": data["resources"], "status": data["status"],
                **{k:v for row in data["validation"]["cases"] for k,v in row.items() if k in ("trigger_events","watchdog_events")},
                "verificationScope": data["validation"]["scope"],
                "guide": "这是合成示例。请为新图分配标识并同步引用，按用户环境确认素材、窗口和坐标。",
            }
    raise ValueError("未找到场景，请用目录中的序号、名称或意图")
