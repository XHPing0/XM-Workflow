"""Read-only performance tools. Benchmarks are restricted to authorized, cached pixels."""
from typing import Any, Literal

from . import live_tools, vision_tools, workflow
from mainapp.xm_control import documents


def xm_performance_status(session_id: str, window_ms: int = 10000) -> dict[str, Any]:
    """查看指定会话的性能、采样缺口、进程和帧频。窗口毫秒，0 表示本次会话。缺测值为 null。"""
    return live_tools.call("performance_status", session_id=session_id, window_ms=window_ms)


def xm_performance_report(session_id: str, node_id: int | str | None = None, window_ms: int = 0,
                          sort_by: Literal["p95_ms", "max_ms", "total_ms", "calls", "error_rate"] = "p95_ms",
                          cursor: int = 0, limit: int = 50) -> dict[str, Any]:
    """按卡片或组合成员获取计时、P50/P95、命中率和异常。阶段可能重叠。truncated 时只覆盖保留的样本。"""
    return live_tools.call("performance_report", session_id=session_id, node_id=node_id, window_ms=window_ms,
                           sort_by=sort_by, cursor=cursor, limit=limit)


OVERRIDES = {"颜色": {"R容差", "G容差", "B容差", "颜色", "识别范围", "坐标"},
             "OCR": {"识别范围", "识别文本", "判断模式"},
             "图片": {"识别范围", "图片列表"}}


def xm_node_benchmark(name: str, revision: str, node_id: int, target_id: str, sample_refs: list[str],
                      warmup: int = 5, iterations: int = 50, overrides: dict[str, Any] | None = None,
                      expected: list[bool] | None = None) -> dict[str, Any]:
    """在已授权的目标截图上计时。提供保存版本、节点 ID 和 1 至 12 个 frame_id，循环取样，默认预热 5 次再测 50 次。
    只读支持颜色、模板和 OCR，不执行正则点击。可临时覆盖识别范围、颜色容差、模板或文字条件。不提供标签时无准确率。
    """
    doc = documents.read(workflow.library(), name, revision)
    node = next((n for n in doc.graph["nodes"] if n["id"] == node_id), None)
    if not node or node["type"] not in OVERRIDES:
        raise ValueError("节点不存在或不支持纯识别测试。")
    kind = node["type"]
    changes = overrides or {}
    if not changes.keys() <= OVERRIDES[kind]:
        raise ValueError("临时参数仅允许覆盖识别字段，不能修改窗口、操作或程序。")
    if not 1 <= len(sample_refs) <= 12 or not 0 <= warmup <= 50 or not 1 <= iterations <= 1000:
        raise ValueError("请提供 1 到 12 个样本，预热 0 到 50 次，测试 1 到 1000 次。")
    params = {**node["params"], **changes}
    if "识别范围" in changes and params.get("范围来源")=="跟随捕获":
        params["范围来源"]="自定义区域"
    params=vision_tools._effective(kind,params,settings=doc.graph.get("settings",{}))
    warnings = vision_tools._check(kind, params)
    result = vision_tools._job("benchmark", target_id, frame_ids=sample_refs, params=params, card_type=kind,
                               warmup=warmup, iterations=iterations, expected=expected)
    return {**result, "node_id": node_id, "revision": revision, "warnings": warnings,
            "overridden_fields": sorted(changes), "overrides": changes}
