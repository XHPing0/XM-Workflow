"""Build an XM graph, validate with XM and publish a new native document."""
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
import secrets
import string
import sys
from tempfile import NamedTemporaryFile
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .checks import check_params
from . import knowledge
from .whitebox import ProgramUse, require_program_uses
from .parameters import check_parameters

# Use exactly the engine, editor extensions and file codec of this checkout.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "XM源码"))
from mainapp.script_engine.compiler import compile_workflow
from mainapp.script_engine.errors import GraphCompileError
from mainapp.ui import MainWindow
from mainapp.xm_control.documents import validate_name


class Input(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Node(Input):
    id: int = Field(gt=0, description="图中唯一的正整数。")
    type: str = Field(description="XM 内部类型，例如 启停、OCR、延迟。")
    params: dict[str, Any] = Field(default_factory=dict, description="按 xm_card 返回的字段填写。")
    annotation: str = ""
    display_name: str = ""
    x: float | None = None
    y: float | None = None
    # Accept an example graph verbatim. Always regenerate these two fields.
    card_id: str | None = None
    workflow: str | None = None


class Endpoint(Input):
    node: int = Field(gt=0)
    port: str = Field(min_length=1, description="端口的完整中文名称，成员端口如 #1 参数。")


class Edge(Input):
    source: Endpoint = Field(alias="from")
    to: Endpoint
    params: dict[str, Any] = Field(default_factory=dict, description="仅循环回边需要填写循环设置。")


class Recognizer(Input):
    type: Literal["图片","颜色","OCR","YOLO"]
    params: dict[str, Any]


class Scene(Input):
    scene_id: str = Field(min_length=1,max_length=64)
    name: str = Field(min_length=1,max_length=80)
    revision: int = Field(ge=1)
    target_profile: dict[str,int] = Field(default_factory=dict)
    assets: list[str] = Field(default_factory=list,max_length=256)
    recognizers: list[Recognizer] = Field(min_length=1,max_length=32)
    operator: Literal["all","any","at_least"] = "all"
    min_hits: int = Field(default=1,ge=1,le=32)
    negate: list[bool] | None = None


class WorkflowField(Input):
    name: str
    type: Literal["string","integer","float","boolean","point","rect","value","reference"]
    required: bool = True
    default: Any = None
    description: str = ""
    sensitive: bool = False


class Contract(Input):
    inputs: list[WorkflowField] = Field(default_factory=list,max_length=64)
    outputs: list[WorkflowField] = Field(default_factory=list,max_length=64)
    results: list[str] = Field(default_factory=list,max_length=32)


class Module(Input):
    isolated: bool = False
    name: str
    graph: dict[str,Any]
    revision: str | None = None


class MonitorTarget(Input):
    title: str | None = Field(None,max_length=512)
    class_name: str | None = Field(None,max_length=512)
    process_name: str | None = Field(None,max_length=512)
    capture_mode: Literal["后台模式","前台模式"] = "后台模式"


class Handler(Input):
    workflow_id: str
    inputs: dict[str,Any] = Field(default_factory=dict)
    result: str | None = None
    revision: str | None = Field(None,pattern=r"^[0-9a-f]{64}$")


class Trigger(Input):
    trigger_id: str = Field(min_length=1,max_length=64)
    name: str = Field(min_length=1,max_length=80)
    enabled: bool = False
    scene_id: str = Field(description="本工作流定义的场景。每轮只读同一帧。")
    workflow_ids: list[str] = Field(default_factory=list,max_length=32)
    mode: Literal["observe","handle","pause","stop"] = "observe"
    priority: int = Field(default=0,ge=-1000000,le=1000000)
    interval_ms: int = Field(default=250,ge=20,le=60000)
    confirm_frames: int = Field(default=2,ge=1,le=1000)
    max_age_ms: int = Field(default=500,ge=10,le=60000)
    repeat: Literal["once","edge","continuous"] = "once"
    cooldown_ms: int = Field(default=10000,ge=0,le=86400000)
    max_runs: int = Field(default=1,ge=1,le=10000)
    timeout_ms: int = Field(default=15000,ge=1,le=3600000)
    handler: Handler | None = None
    resume: Literal["manual","same_scene","checkpoint"] | None = None
    resume_scene_id: str | None = None
    checkpoint_id: str | None = None


class WatchRule(Input):
    rule_id: Literal["repeated_node","repeated_action","scene_cycle","scene_stay","no_progress",
                     "recognition_failed","window_invalid","capture_unavailable","performance",
                     "node_timeout","call_timeout","workflow_timeout"]
    enabled: bool = True
    threshold: int | None = Field(None,ge=1,le=86400000,description="次数、往返轮数或毫秒。详见工作流格式。")
    response: Literal["log","pause","stop","recover"] | None = None
    workflow_ids: list[str] = Field(default_factory=list,max_length=32)
    node_ids: list[str] = Field(default_factory=list,max_length=128)
    scene_ids: list[str] = Field(default_factory=list,max_length=32)
    target: str | None = Field(None,max_length=64)
    ignore_bounded_loops: bool = True
    window: int | None = Field(None,ge=3,le=2000)
    min_samples: int | None = Field(None,ge=3,le=2000)
    consecutive: int | None = Field(None,ge=1,le=50)


class Recovery(Input):
    handler: Handler
    scene_id: str
    resume: Literal["same_scene","checkpoint"]
    resume_scene_id: str
    checkpoint_id: str | None = None
    timeout_ms: int = Field(default=15000,ge=10,le=3600000)
    attempts: int = Field(default=1,ge=1,le=3)
    max_runs: int = Field(default=1,ge=1,le=1000)
    cooldown_ms: int = Field(default=30000,ge=0,le=86400000)
    max_age_ms: int = Field(default=500,ge=10,le=60000)


class Watchdog(Input):
    enabled: bool = False
    watch_window: bool = False
    response: Literal["log","pause","stop","recover"] = "pause"
    rules: list[WatchRule] | None = Field(None,max_length=64)
    recovery: Recovery | None = None


class RuntimeSettings(Input):
    capture_default: dict[str,Any] | None = Field(None,description="本工作流默认窗口及捕获区域。用 xm_bind_window 返回的 capture_default，区域为客户区物理像素。编辑时传 null 可取消默认绑定。")
    watchdog: Watchdog = Field(default_factory=Watchdog,description="可选监护规则与受限恢复，默认关闭。")
    triggers: list[Trigger] = Field(default_factory=list,max_length=32)
    monitor_target: MonitorTarget = Field(default_factory=MonitorTarget)
    contract: Contract = Field(default_factory=Contract)
    timeout_ms: int = Field(default=0,ge=0,le=86400000)
    modules: list[Module] = Field(default_factory=list,max_length=128,description="随图保存的独立依赖快照。引用工作流库时省略。")


class Settings(RuntimeSettings):
    workflow_id: str | None = Field(None,description="工作流稳定标识。新建可留空，不以名称跨图引用。")
    scenes: list[Scene] = Field(default_factory=list, max_length=512)


class Graph(Input):
    nodes: list[Node] = Field(min_length=1)
    edges: list[Edge] = Field(min_length=1)
    groups: list = Field(default_factory=list, max_length=0, description="新建时留空。")
    settings: Settings = Field(default_factory=Settings, description="本图的场景定义与工作流设置。")


def _check_flow(nodes, edges):
    by_id = {n["id"]: n for n in nodes}
    if len(nodes) != len(by_id):
        raise ValueError("节点 id 重复，请使用不同的正整数。")
    incoming = {key: set() for key in by_id}
    needed = {key for key, n in by_id.items() if n["type"] == "启停"}
    if len(needed) != 1:
        raise ValueError("每份完整工作流需要且仅允许一张启停卡。")
    dependencies = defaultdict(set)
    for node in nodes:
        p = node["params"]
        members = p.get("成员设置")
        for options in [p] + (members if isinstance(members,list) else []):
            if not isinstance(options, dict):
                continue
            for config in (options, options.get("post_wait")):
                if isinstance(config, dict) and type(config.get("target_node")) is int:
                    dependencies[node["id"]].add(config["target_node"])
    for e in edges:
        a, b = e["from"]["node"], e["to"]["node"]
        port = e["to"]["port"]
        if a not in by_id or b not in by_id:
            raise ValueError(f"连线 {a} → {b} 引用了不存在的节点。")
        if port == "入口":
            incoming[b].add(a)
        elif port != "循环":
            dependencies[b].add(a)
        if port != "循环" and e.get("params"):
            raise ValueError(f"连线 {a} → {b} 的循环设置只能用于循环输入。")
        if port == "循环":
            cfg = e.get("params", {}).get("循环设置") or by_id[b]["params"].get("循环设置", {})
            if cfg.get("方式") not in ("次数", "时长") or not cfg.get("值"):
                raise ValueError(f"连线 {a} → {b} 需要明确的循环方式与上限。")
            term = cfg.get("终止", {})
            if term.get("启用"):
                key = term.get("节点", "")
                if not re.fullmatch(r"[1-9][0-9]*", key) or int(key) not in by_id:
                    raise ValueError(f"连线 {a} → {b} 的循环终止节点无效，请填入同图的节点 ID 字符串。")
                dependencies[b].add(int(key))
    try:
        for key in TopologicalSorter(incoming).static_order():
            if incoming[key] & needed:
                needed.add(key)
    except CycleError:
        raise ValueError("入口线形成无界回路。请将返回线接到循环口，并填写有限次数或时长。") from None
    pending = list(needed)
    while pending:
        for key in dependencies[pending.pop()] - needed:
            needed.add(key)
            pending.append(key)
    unused = by_id.keys() - needed
    if unused:
        raise ValueError(f"节点 {sorted(unused)} 没有可达的流程或被使用的条件、参数、终止引用。")


def _layout(nodes, edges):
    """Layer dependencies left to right, excluding loopbacks."""
    if any(n["x"] is not None or n["y"] is not None for n in nodes):
        if any(n["x"] is None or n["y"] is None for n in nodes):
            raise ValueError("请同时指定所有节点的 x、y，或全部省略以自动排版。")
        return
    parents = {n["id"]: set() for n in nodes}
    for e in edges:
        if e["to"]["port"] != "循环":
            parents[e["to"]["node"]].add(e["from"]["node"])
    columns = {}
    try:
        for key in TopologicalSorter(parents).static_order():
            columns[key] = max((columns[p] + 1 for p in parents[key]), default=0)
    except CycleError:  # A condition dependency can point back across a control path.
        columns = {key: i for i, key in enumerate(parents)}
    heights = defaultdict(float)
    for n in sorted(nodes, key=lambda node: node["type"] != "启停"):
        col = columns[n["id"]]
        n["x"], n["y"] = 340.0 * col, heights[col]
        # Compound ports float over the canvas. Their member count no longer changes card height.
        heights[col] += 250.0


def fresh_id(ids: set) -> str:
    while True:
        key = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(4))
        if key not in ids:
            ids.add(key)
            return key


def canonical_detection(kind, params):
    if kind == "变化" and params.get("目标状态") == "目标出现":
        params["目标状态"] = "出现"
    if kind == "组合":
        for item, child in zip(params.get("成员") or [], params.get("成员设置") or []):
            if isinstance(child, dict) and item == "变化":
                canonical_detection(item, child)


def initialize_nodes(name, nodes, ids):
    for node in nodes:
        node.update(workflow=name, card_id=fresh_id(ids), annotation=node["annotation"].strip(),
                    display_name=node["display_name"].strip() or node["type"])
        params = node["params"]
        canonical_detection(node["type"], params)
        if node["type"] in ("组合", "顺序") and isinstance(params.get("成员"), list):
            count = len(params["成员"])
            params["成员ID"] = [fresh_id(ids) for _ in range(count)]
            for field in ("成员批注", "成员显示"):
                values = params.setdefault(field, [""] * count)
                if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                    raise ValueError(f"节点 {node['id']} 的{field}应为字符串数组。")
                params[field] = [v.strip() for v in values]


def _normalize(name: str, spec: Graph):
    graph = spec.model_dump(by_alias=True)
    graph["settings"] = spec.settings.model_dump(exclude_unset=True,exclude_none=True)
    if graph["settings"] or any(n["type"] in ("调用","返回","进度") for n in graph["nodes"]):
        graph["settings"].setdefault("workflow_id","wf_"+secrets.token_hex(16))
    json.dumps(graph, allow_nan=False)
    initialize_nodes(name, graph["nodes"], set())
    for edge in graph["edges"]:
        if not edge["params"]:
            del edge["params"]
    return graph


def _diagnostic(issue, fixes):
    prefix = f"节点 {issue.node_id} " if issue.node_id else ""
    if issue.edge_index is not None:
        prefix += f"连线索引 {issue.edge_index} "
    return f"{prefix}[{issue.code}] {issue.message} {fixes.get(issue.code, '')}".strip()


def validate_graph(name: str, graph: dict, *, layout=False):
    validate_name(name)
    errors, warnings = check_params(graph)
    if errors:
        raise ValueError("\n".join(errors))
    _check_flow(graph["nodes"], graph["edges"])
    if layout:
        _layout(graph["nodes"], graph["edges"])
    fixes = {d["code"]: d["fix"] for d in knowledge.rule("connections")["diagnostics"]}
    try:
        plan = compile_workflow(graph, name, str(library()/name) if project_needed(graph) else "")
    except GraphCompileError as exc:
        raise ValueError("\n".join(_diagnostic(i, fixes) for i in exc.issues)) from exc
    from mainapp.script_engine.trigger_rules import enabled
    from mainapp.script_engine import watchdog_rules
    if watchdog_rules.active(plan.settings):
        warnings.append("本轮启用运行监护器，请核对响应方式和预设恢复权限。")
    if enabled(plan.settings):
        warnings.append("运行前核对目标窗口和触发器　"+"、".join(r["name"] for r in enabled(plan.settings)))
    if plan.children:
        from mainapp.script_engine.dependencies import traverse
        for path,sub in traverse(plan):
            nested = sub.snapshot
            for node in nested.get("nodes",[]):
                node.setdefault("params",{})
            problems,hints = check_params(nested)
            packet_errors,packet_hints = check_parameters(nested)
            if problems or packet_errors:
                raise ValueError(f"子工作流 {path} {sub.script_name}　"+"，".join(problems+packet_errors))
            warnings.extend(f"子工作流 {path} {tip}" for tip in hints+packet_hints)
    errors, extra = check_parameters(graph)
    warnings.extend(extra)
    for issue in plan.warnings:
        blocking = issue.code in {"duplicate_edge", "loop_settings_missing",
                                  "loop_term_source_missing", "loop_term_source_type"}
        (errors if blocking else warnings).append(_diagnostic(issue, fixes))
    if errors:
        raise ValueError("\n".join(errors))
    return warnings


def project_needed(graph):
    return bool(graph.get("settings",{}).get("triggers") or graph.get("settings",{}).get("watchdog")) or any(
               n.get("type")=="调用" or n.get("type")=="场景" and any(isinstance(item,dict) and item.get("source_id")
               for item in n.get("params",{}).get("candidates",[]) or [])
               for n in graph.get("nodes",[]))


def prepare(name: str, spec: Graph):
    graph = _normalize(name, spec)
    return graph, validate_graph(name, graph, layout=True)


def library() -> Path:
    folder = Path(MainWindow.default_workflow_dir(None))
    if not folder.is_absolute():
        raise RuntimeError("未能定位 XM 工作流目录。")
    return folder


def publish(name: str, graph: dict) -> Path:
    """Native graphs, including those produced by the demonstration converter."""
    path, _ = publish_reviewed(name, graph)
    return path


def publish_reviewed(name: str, graph: dict, program_uses: list[ProgramUse] | None = None) -> tuple[Path, dict]:
    """Never open an existing workflow for writing. XM watches this directory."""
    validate_name(name)
    if graph.get("settings",{}).get("workflow_id"):
        from mainapp.script_engine.project import Project
        if Project(library()).scan().by_id.get(graph["settings"]["workflow_id"]):
            raise ValueError("工作流 ID 已存在，复制时请分配新 ID。")
    review = require_program_uses(graph, program_uses)
    raw = MainWindow.encode_workflow(graph, encrypt=True)
    folder = library() / name
    target = folder / f"{name}.af"
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise ValueError(f"已存在同名目录「{name}」，请改用新名称，原文件未改动。") from None
    stage = None
    try:
        with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as stream:
            stage = Path(stream.name)
            stream.write(raw)
        if not MainWindow._snapshot_matches_af(graph, str(stage)):
            raise ValueError("XM 编码后回读不一致，已取消保存。")
        # On Windows rename is atomic and fails if the target already exists.
        stage.rename(target)
    except BaseException:
        if stage is not None:
            stage.unlink(missing_ok=True)
        try:
            folder.rmdir()  # Only the empty directory created by this request.
        except OSError:
            pass
        raise
    return target, review
