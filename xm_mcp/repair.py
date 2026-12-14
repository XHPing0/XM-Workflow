"""Evidence-based diagnostics and narrowly scoped deterministic repairs."""
from __future__ import annotations

from copy import deepcopy
import re
from typing import Any

from pydantic import Field

from .workflow import Input
from .editing import analyze, difference
from mainapp.xm_control.documents import fingerprint


class Expectation(Input):
    node_id: int = Field(gt=0, description="流程节点 ID。只提供编号时要求实际执行至少一次。")
    visits: int | None = Field(None, ge=0, description="实际执行次数，不含跳过。")
    matched: bool | None = Field(None, description="最后一次识别是否命中。")
    milliseconds: int | None = Field(None, ge=0, description="最后一次计划等待毫秒数，不含系统调度耗时。")
    used_fallback: bool | None = Field(None, description="最后一次是否用了备用延迟。")


def validate_expectations(graph: dict, expectations: list[Expectation]):
    targets = {n["id"]: n["type"] for n in graph["nodes"]}
    seen = set()
    for check in expectations:
        key = check.node_id
        if key not in targets or key in seen or targets[key] in ("启停", "中转"):
            raise ValueError(f"验收节点 {key} 不存在、重复或没有流程执行事件。")
        seen.add(key)
        if (check.milliseconds is not None or check.used_fallback is not None) and targets[key] != "延迟":
            raise ValueError(f"节点 {key} 不是延迟卡。")
        if check.matched is not None and targets[key] not in ("OCR", "图片", "变化", "颜色", "组合"):
            raise ValueError(f"节点 {key} 不是识别或组合卡。")
        if check.visits == 0 and any(x is not None for x in (check.matched, check.used_fallback, check.milliseconds)):
            raise ValueError(f"节点 {key} 要求执行 0 次，不能同时要求执行结果。")


def assess(report: dict, expectations: list[Expectation]) -> list[dict]:
    issues = []

    def add(code, message, node_id=None, **fields):
        issues.append({"code": code, "node_id": node_id, "message": message, **fields})

    if report.get("timed_out"):
        add("timeout", "超过调试时限，已请求停止。请检查等待时长、循环和外部依赖。")
    elif report["state"] != "COMPLETED":
        add("state", f"会话状态为 {report['state']}，尚未成功完成。")
    if report.get("truncated"):
        add("truncated", "日志已部分淘汰，无法可靠地核对执行次数。")
    for event in report["errors"]:
        if event["kind"] == "error":
            add("runtime", event["message"], event["node_id"])
    for key in report.get("missing_samples", []):
        add("sample", f"请为节点 {key} 提供识别样本再验证。", key)
    for expected in expectations:
        key = str(expected.node_id)
        row = report["nodes"].get(key, {})
        visits = row.get("visits", 0)
        if expected.visits is None and not visits:
            add("not_reached", f"节点 {key} 未执行，请检查上游分支、条件线和跳过记录。", key)
        for field in ("visits", "matched", "milliseconds", "used_fallback"):
            target = getattr(expected, field)
            if target is None:
                continue
            actual = visits if field == "visits" else row.get("last", {}).get(field)
            if actual != target:
                label = {"visits": "执行次数", "matched": "识别命中", "milliseconds": "等待毫秒数",
                         "used_fallback": "使用备用延迟"}[field]
                add(field, f"节点 {key} 的{label}与预期不符。", key, expected=target, actual=actual)
    return issues


def _static(graph: dict, fixes: list):
    def card(key, kind, p):
        def change(field, value, why):
            if p.get(field) != value:
                fixes.append({"node_id": key, "field": field, "before": p.get(field),
                              "after": value, "reason": why})
                p[field] = value
        if kind == "延迟":
            mode = p.get("延迟模式", "固定延迟")
            lo, hi = p.get("抖动最小值"), p.get("抖动最大值")
            if mode == "随机延迟" and type(lo) is int and type(hi) is int and lo > hi:
                change("抖动最小值", hi, "随机延迟上下限颠倒")
                change("抖动最大值", lo, "随机延迟上下限颠倒")
            if mode == "指定时间":
                text = str(p.get("目标时间", ""))
                if re.fullmatch(r"\d{1,2}:\d{1,2}:\d{1,2}", text):
                    change("目标时间", ":".join(v.zfill(2) for v in text.split(":")), "规范本地时间格式")
            if mode == "参数延迟" or p.get("使用传入参数"):
                change("使用传入参数", mode == "参数延迟", "对齐延迟模式与参数开关")
        if kind in ("OCR", "图片"):
            fields = (("传输结果文本", "传输识别范围", "传输范围中心") if kind == "OCR" else
                      ("传出识别范围", "传出结果图片范围", "传出结果图片中心位置"))
            if any(p.get(i) is True for i in fields):
                change("参数传出", True, "已选输出字段，开启总开关")
        if kind in ("顺序", "组合"):
            for i, (child, setting) in enumerate(zip(p.get("成员", []), p.get("成员设置", [])), 1):
                if isinstance(setting, dict) and child not in ("组合", "顺序"):
                    card(f"{key}#{i}", child, setting)

    for node in graph["nodes"]:
        card(str(node["id"]), node["type"], node.get("params", {}))
    unique = {}
    for index, edge in enumerate(graph["edges"]):
        for direction in ("from", "to"):
            port = edge[direction]["port"]
            if isinstance(port, str) and port.strip() != port:
                fixes.append({"edge_index": index, "field": direction + ".port", "before": port,
                              "after": port.strip(), "reason": "清除端口名首尾空白"})
                edge[direction]["port"] = port.strip()
        digest = fingerprint(edge)
        if digest in unique:
            fixes.append({"edge_index": index, "reason": "删除完全相同的重复连线"})
        else:
            unique[digest] = edge
    graph["edges"] = list(unique.values())


def _observed(graph, report, issues, fixes):
    if (not report or report["state"] != "COMPLETED" or report.get("truncated")
            or report.get("timed_out") or report.get("missing_samples")):
        return
    nodes = {str(n["id"]): n for n in graph["nodes"]}
    for issue in issues:
        if issue["code"] not in ("visits", "milliseconds") or issue["actual"] is None:
            continue
        key = issue["node_id"]
        node = nodes[key]
        p = node["params"]
        target = issue["expected"]
        if issue["code"] == "milliseconds" and node["type"] == "延迟":
            field = None
            if p.get("延迟模式", "固定延迟") == "固定延迟":
                field = "时长"
            elif p.get("延迟模式") == "参数延迟" and report["nodes"][key]["last"].get("used_fallback"):
                field = "备用时长"
            if field:
                fixes.append({"node_id": key, "field": field, "before": p.get(field), "after": target,
                              "reason": "按本次实际等待和指定的毫秒数调整"})
                p[field] = target
        elif issue["code"] == "visits" and target > 1:
            loops = [e for e in graph["edges"] if e["to"]["port"] == "循环" and
                     e["from"]["node"] == e["to"]["node"] == node["id"]]
            if len(loops) != 1:
                continue
            cfg = loops[0].get("params", {}).get("循环设置", {})
            if (cfg.get("方式") == "次数" and not cfg.get("终止", {}).get("启用")
                    and cfg.get("值") == issue["actual"] - 1):
                fixes.append({"node_id": key, "field": "连线.循环设置.值", "before": cfg["值"],
                              "after": target - 1, "reason": "已完整执行固定次数自循环，回跳次数等于期望次数减一"})
                cfg["值"] = target - 1


def plan(name: str, graph: dict, report: dict | None = None, expectations: list[Expectation] | None = None
         ) -> tuple[dict, dict[str, Any]]:
    """Propose only repairs justified by a failing constraint or an observed assertion."""
    expectations = expectations or []
    validate_expectations(graph, expectations)
    initial = analyze(name, graph)
    issues = assess(report, expectations) if report else []
    candidate, fixes = deepcopy(graph), []
    if not initial["valid"]:
        _static(candidate, fixes)
    if issues:
        _observed(candidate, report, issues, fixes)
    after = analyze(name, candidate) if fixes else initial
    return candidate, {"analysis": initial, "issues": issues, "fixes": fixes,
                       "changes": difference(graph, candidate), "candidate_analysis": after,
                       "can_apply": bool(fixes and after["valid"]),
                       "passed": initial["valid"] and not issues and (bool(report) or not expectations)}
