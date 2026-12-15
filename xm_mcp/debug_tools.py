"""Simulate, diagnose, patch and re-run. Never call a live tool in simulation mode."""
from __future__ import annotations

import time
from typing import Any, Literal

from . import live_tools, workflow
from .editing import Patch, apply_patch, difference
from .library_tools import _commit, save
from .whitebox import ProgramUse, require_program_uses
from .repair import Expectation, plan
from .simulation import Samples, TriggerEvent, WatchdogEvent, simulate
from mainapp.xm_control import documents
from mainapp.xm_control.editor import external_actions


def _context(name, revision, session_id, expectations):
    doc = documents.read(workflow.library(), name, revision)
    report = None
    if session_id:
        report = live_tools.call("report", name=name, session_id="" if session_id == "latest" else session_id)
    if expectations and not report:
        raise ValueError("验证运行预期时请提供 session_id，或使用 xm_debug_workflow 运行验证。")
    candidate, assessment = plan(name, doc.graph, report, expectations)
    if report and report.get("revision") != doc.revision:
        assessment.update(can_apply=False, passed=False,
                          reason="缺少可核实的运行版本或磁盘已变化，不能据此自动写入。")
    return doc, candidate, {"name": name, "revision": doc.revision, "report": report, **assessment}


def xm_diagnose_workflow(name: str, session_id: str = "",
                         expectations: list[Expectation] | None = None,incident_id: str = "") -> dict[str, Any]:
    """分析磁盘图、编译错误及历史证据，不运行或改写。传 session_id 或 latest 查询运行报告。
    可用 incident_id 单独分析本库异常，区分事实、推断与缺失证据。"""
    report = _context(name,None,"" if incident_id and not expectations else session_id,expectations)[2]
    if not (incident_id or session_id):
        return report
    sid = session_id if session_id and session_id!="latest" else (report.get("report") or {}).get("session_id")
    listing = live_tools.call("list_incidents",session_id=sid or None,incident_id=incident_id or None,limit=20)
    notes = []
    for row in listing["incidents"]:
        if row["name"]!=name:
            continue
        gaps = []
        if row["source_revision"]!=report.get("revision"):
            gaps.append("工作流版本已变化，只能按异常发生时的记录判断。")
        if row["evidence"]!="playback_available":
            gaps.append("没有已封存的回放画面　"+row["evidence"])
        if row.get("pending_action"):
            gaps.append("上一次外部操作缺少结果确认。")
        if row.get("frame_id") is None:
            gaps.append("无法关联精确的识别帧。")
        elif row.get("frame_origin")!="node":
            gaps.append("仅有关联画面，请按识别事件编号核对实际输入图。")
        guess = {"repeated_action":"目标可能不可操作，或步骤缺少结算确认。",
                 "scene_cycle":"可能在两个页面间重复跳转，请检查退出条件和进度卡。",
                 "performance":"可能存在持续耗时过高的步骤，可按节点查看性能报告。",
                 "recognition_failed":"请核实区域、识别素材与必需目标是否匹配。",
                 "window_invalid":"目标可能已关闭、最小化或重绑。"}
        notes.append(dict(facts=row,inference=guess.get(row["rule_id"],"当前证据不足以定位唯一原因。"),gaps=gaps))
    if incident_id and not notes:
        raise ValueError("异常不存在或不属于指定工作流和会话")
    report["incidents"] = notes
    if incident_id:
        report["can_apply"] = False
    return report


def xm_repair_workflow(name: str, revision: str, session_id: str = "",
                       expectations: list[Expectation] | None = None, apply: bool = False,
                       program_uses: list[ProgramUse] | None = None) -> dict[str, Any]:
    """预览确定性修复，apply=true 才备份写回。不运行。运行偏差须附同版本的会话和明确的预期值。
    无法确定的识别、坐标、素材和条件问题保留给用户确认。"""
    doc, candidate, result = _context(name, revision, session_id, expectations)
    result.update(executed=False, saved=False)
    if result["can_apply"]:
        if apply:
            result.update(save(doc, candidate, program_uses=program_uses))
        else:
            result["graph"] = candidate
    return result


def _external(graph):
    from mainapp.script_engine.dependencies import walk
    if external_actions(graph):
        return True
    if workflow.project_needed(graph):
        return any(external_actions(item.graph) for _,item in walk(graph,workflow.library()))
    return False


def _live(doc, timeout_ms, outcome, observe_target="",enabled_triggers=None):
    result = live_tools.start_run(doc.name,doc.revision,run_timeout_ms=timeout_ms,observe_target=observe_target,
                                  enabled_triggers=enabled_triggers)
    sid = result["session_id"]
    outcome.update(executed=True, session_id=sid)
    deadline = time.monotonic() + timeout_ms / 1000 + 3
    while result["active"]:
        if live_tools.cancelled() or time.monotonic() >= deadline:
            live_tools.xm_stop_workflow(doc.name, sid)
            raise TimeoutError("已请求停止取消或超时的调试会话，请查询 xm_run_status 确认终态。")
        time.sleep(.04)
        result = live_tools.xm_run_status(doc.name)
        if result["session_id"] != sid:
            raise ValueError("运行会话已变化，已停止调试。")
    # The engine publishes its terminal event immediately after signalling done.
    for _ in range(10):
        report = live_tools.call("report", name=doc.name, session_id=sid)
        if report["state"] in ("COMPLETED", "STOPPED", "FAILED"):
            break
        time.sleep(.02)
    if report.get("revision") != doc.revision:
        raise ValueError("运行证据与目标文件不匹配。")
    report["mode"] = "live"
    return report


def _persist(doc, candidate, *, live=False, program_uses=None):
    if live_tools.cancelled():
        raise RuntimeError("请求已取消，不再写入修复。")
    if live:
        require_program_uses(candidate, program_uses)
        status = live_tools.xm_editor_status()
        if not status.get("enabled") or not status.get("debugging"):
            raise ValueError("需要运行支持调试的 XM 便携版，未写入候选修改。")
        if external_actions(candidate) and not status.get("external_actions"):
            raise ValueError("编辑器未授权外部操作，未写入候选修改。")
        result = live_tools.call("commit", name=doc.name, revision=doc.revision, graph=candidate)
    else:
        result = save(doc, candidate, program_uses=program_uses)
    return documents.read(workflow.library(), doc.name, result["revision"])


def _restore(doc, original, result):
    """A failed live retry must never overwrite a later user edit."""
    try:
        # Roll back the exact pre-session bytes even if they contained a legacy launcher.
        restored = _commit(doc, original.graph, restore=original.revision)
        result.update(rolled_back=True, saved=False, revision=restored["revision"])
    except (ValueError, OSError, RuntimeError) as exc:
        result.update(rolled_back=False, saved=True, rollback_error=str(exc),
                      recovery="自动还原受阻，请先读回现场。核对后可用 backup_revision 还原。")


def xm_debug_workflow(name: str, revision: str, mode: Literal["simulate", "live"] = "simulate",
                      samples: Samples | None = None, expectations: list[Expectation] | None = None,
                      auto_repair: bool = False, timeout_ms: int = 5000, max_attempts: int = 3,
                      retry_patch: Patch | None = None, allow_external_retry: bool = False,
                      program_uses: list[ProgramUse] | None = None,trigger_events: list[TriggerEvent] | None = None,
                      target_id: str = "",enabled_triggers: list[str] | None = None,
                      watchdog_events: list[WatchdogEvent] | None = None) -> dict[str, Any]:
    """验证已有工作流。默认仅模拟。每轮检查、运行、观察、核对预期，返回报告与修复依据。

    auto_repair=true 才允许自动修复、复跑和保存。模拟只在最终通过后落盘。live 会执行真实操作，
    仅在明确要求实机调试时使用，限直接启动。重复外部动作还需 allow_external_retry=true。
    例 expectations=[{"node_id":2,"milliseconds":500}]。样本格式同 xm_simulate_workflow。
    每次限时 100 至 30000 毫秒，最多 3 轮。可选 retry_patch 仅在失败且没有内置修复时尝试一次。
    """
    if mode not in ("simulate", "live") or not 1 <= max_attempts <= 3 or not 100 <= timeout_ms <= 30000:
        raise ValueError("请使用 simulate 或 live 模式，1 至 3 轮，每轮 100 至 30000 毫秒。")
    if mode == "live" and (samples or trigger_events or watchdog_events):
        raise ValueError("实机调试不接受模拟识别样本、触发器或监护事件。")
    if retry_patch and not auto_repair:
        raise ValueError("使用失败补丁需要显式启用 auto_repair。")
    root = workflow.library()
    doc = original = documents.read(root, name, revision)
    graph = original.graph
    result = {"name": name, "mode": mode, "passed": False, "saved": False, "revision": revision,
              "attempts": [], "executed": False, "simulated": False}
    tried = set()
    external_ran = False
    try:
        for attempt in range(1, max_attempts + 1):
            if live_tools.cancelled():
                raise RuntimeError("调试已取消。")
            documents.read(root, name, doc.revision)
            tried.add(documents.fingerprint(graph))
            candidate, check = plan(name, graph, expectations=expectations)
            item = {"attempt": attempt, **check}
            result["attempts"].append(item)
            if check["analysis"]["valid"]:
                if mode == "simulate":
                    report = simulate(name, graph, samples or {}, timeout_ms,trigger_events=trigger_events,
                                      watchdog_events=watchdog_events)
                    result["simulated"] = True
                else:
                    if not any(n["type"] == "启停" and n.get("params", {}).get("启停控制") == "直接启动"
                               for n in graph["nodes"]):
                        result["reason"] = "实机自动调试只支持直接启动模式。"
                        break
                    report = _live(doc,timeout_ms,result,observe_target=target_id,enabled_triggers=enabled_triggers)
                    result["executed"] = True
                    external_ran = _external(graph)
                candidate, check = plan(name, graph, report, expectations)
                item.update(check, report=report)
                if check["passed"]:
                    documents.read(root, name, doc.revision)
                    if mode == "simulate" and graph is not original.graph:
                        doc = _persist(doc, graph, program_uses=program_uses)
                    result.update(passed=True, saved=doc.revision != revision, revision=doc.revision)
                    if result["saved"]:
                        result["backup_revision"] = original.revision
                    return result
                if (report["state"] == "STOPPED" or report.get("timed_out") or report.get("truncated")
                        or report.get("missing_samples")):
                    result["reason"] = "运行中止、超时或证据不完整，未继续重试。"
                    break
            if not auto_repair or attempt == max_attempts:
                result["reason"] = "未启用修复。" if not auto_repair else "达到本次调试轮数上限。"
                break
            if not check["can_apply"]:
                if not retry_patch:
                    result["reason"] = "没有可验证的自动修复，请核对诊断项和实际环境。"
                    break
                candidate, _ = apply_patch(name, graph, retry_patch)
                item["retry_patch"] = difference(graph, candidate)
                retry_patch = None
            if documents.fingerprint(candidate) in tried:
                result["reason"] = "候选版本已尝试，停止重复修改。"
                break
            if mode == "live":
                if result["executed"] and (external_ran or _external(candidate)) and not allow_external_retry:
                    result["reason"] = "需明确授权后才能重复外部操作，已保留原文件。"
                    break
                doc = _persist(doc, candidate, live=True, program_uses=program_uses)
                result.update(saved=True, revision=doc.revision, backup_revision=original.revision)
            graph = candidate
    except (ValueError, OSError, RuntimeError) as exc:
        result.update(reason=str(exc), error=type(exc).__name__)
    finally:
        if not result["passed"] and mode == "live" and doc.revision != original.revision:
            _restore(doc, original, result)
    return result
