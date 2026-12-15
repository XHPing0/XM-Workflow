from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from xm_mcp import debug_tools, knowledge, workflow
from xm_mcp.debug_tools import xm_debug_workflow, xm_diagnose_workflow, xm_repair_workflow
from xm_mcp.editing import Patch
from xm_mcp.repair import Expectation
from xm_mcp.simulation import Observation,TriggerEvent,WatchdogEvent,xm_simulate_workflow
from xm_mcp.test_editing import delay_graph
from mainapp.script_engine import CancellationToken, CancelledError, EngineEvent
from mainapp.xm_control import documents
from mainapp.xm_control.stepping import StepGate
from mainapp.xm_control.trace import Trace


class TraceTests(unittest.TestCase):
    def test_bounded_redacted_filtered_pages(self):
        trace = Trace(capacity=4)
        for i in range(6):
            trace.observe(EngineEvent("node_finished", "测试", "session", "RUNNING", node_id=str(i % 2),
                                      details={"text": "private", "pixels": b"raw", "milliseconds": i}))
        first = trace.page("测试", limit=2)
        self.assertTrue(first["truncated"])
        self.assertTrue(first["has_more"])
        self.assertNotIn("private", json.dumps(first))
        self.assertEqual([e["cursor"] for e in first["events"]], [3, 4])
        more = trace.page("测试", after=first["next_cursor"])
        self.assertFalse(more["truncated"])
        self.assertEqual([e["cursor"] for e in more["events"]], [5, 6])
        self.assertEqual(len(trace.page("测试", node_id="0")["events"]), 2)
        self.assertTrue(trace.report("测试")["truncated"])
        self.assertEqual(trace.page("测试", session_id="old")["events"], [])
        self.assertTrue(trace.page("测试", after=10)["cursor_reset"])
        with self.assertRaises(ValueError):
            trace.page("测试", limit=50000)

    def test_pause_timeout_cancels_instead_of_resuming(self):
        gate = StepGate(delay_graph(), [2], pause_timeout=.01)
        with self.assertRaises(CancelledError):
            gate.before_node(SimpleNamespace(node_id="2"), CancellationToken())
        self.assertTrue(gate.snapshot()["expired"])
        self.assertFalse(gate.snapshot()["waiting"])


class DebugTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.name = "诊断"
        self.enterContext(patch.object(workflow, "library", return_value=self.root))

    def publish(self, graph):
        path = workflow.publish(self.name, graph)
        self.before = path.read_bytes()
        self.rev = documents.read(self.root, self.name).revision
        return path

    def debug(self, **kwargs):
        return xm_debug_workflow(self.name, self.rev, **kwargs)

    def test_builtin_static_fixes_and_history(self):
        graph = delay_graph()
        graph["nodes"][1]["params"] = {"延迟模式": "随机延迟", "抖动最小值": 3, "抖动最大值": 1}
        graph["edges"].append(deepcopy(graph["edges"][0]))
        graph["edges"][0]["to"]["port"] = " 入口"
        path = self.publish(graph)
        diagnostic = xm_diagnose_workflow(self.name)
        self.assertFalse(diagnostic["analysis"]["valid"])
        self.assertTrue(diagnostic["can_apply"])
        self.assertEqual(len(diagnostic["fixes"]), 4)
        preview = xm_repair_workflow(self.name, self.rev)
        self.assertFalse(preview["executed"])
        self.assertFalse(preview["saved"])
        self.assertEqual(path.read_bytes(), self.before)
        applied = xm_repair_workflow(self.name, self.rev, apply=True)
        self.assertEqual(applied["backup_revision"], self.rev)
        self.assertTrue(xm_diagnose_workflow(self.name)["analysis"]["valid"])

    def test_preview_failing_expectation_then_auto_repair(self):
        path = self.publish(delay_graph(self.name))
        checks = [Expectation(node_id=2, milliseconds=15)]
        preview = self.debug(expectations=checks)
        self.assertFalse(preview["passed"])
        self.assertFalse(preview["executed"])
        self.assertTrue(preview["simulated"])
        self.assertEqual(path.read_bytes(), self.before)
        result = self.debug(expectations=checks, auto_repair=True)
        self.assertTrue(result["saved"])
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["attempts"]), 2)
        self.assertEqual(result["attempts"][0]["issues"][0]["actual"], 30)
        self.assertEqual(result["attempts"][-1]["report"]["nodes"]["2"]["last"]["milliseconds"], 15)
        self.assertEqual(documents.backup_bytes(self.root, self.name, self.rev), self.before)

    def test_no_unverified_writes(self):
        path = self.publish(delay_graph(self.name))
        result = self.debug(expectations=[Expectation(node_id=2, milliseconds=12, visits=3)], auto_repair=True)
        self.assertFalse(result["passed"])
        self.assertFalse(result["saved"])
        self.assertEqual(path.read_bytes(), self.before)
        with self.assertRaisesRegex(ValueError, "版本已变化"):
            xm_debug_workflow(self.name, "old", auto_repair=True)

    def test_timeout_stops_and_preserves(self):
        graph = delay_graph(self.name)
        graph["nodes"][1]["params"] = {"时长": 5000}
        path = self.publish(graph)
        result = self.debug(timeout_ms=120, auto_repair=True)
        self.assertFalse(result["passed"])
        self.assertTrue(result["attempts"][0]["report"]["timed_out"])
        self.assertEqual(path.read_bytes(), self.before)

    def test_correct_retry_count_from_actual_negative_branch(self):
        graph = knowledge.scenario("06")["graph"]
        self.publish(graph)
        result = self.debug(expectations=[Expectation(node_id=2, visits=2, matched=False)],
                            samples={"2": [Observation(text="等待")]}, auto_repair=True)
        self.assertTrue(result["passed"])
        self.assertEqual([e["report"]["nodes"]["2"]["misses"] for e in result["attempts"]], [4, 2])
        self.assertEqual(result["attempts"][-1]["report"]["action_count"], 0)

    def test_custom_repair_and_missing_evidence(self):
        graph = knowledge.scenario("06")["graph"]
        path = self.publish(graph)
        checks = [Expectation(node_id=3, visits=1)]
        missing = self.debug(auto_repair=True, expectations=checks)
        self.assertFalse(missing["passed"])
        self.assertEqual(missing["attempts"][0]["report"]["missing_samples"], ["2"])
        self.assertEqual(path.read_bytes(), self.before)
        result = self.debug(auto_repair=True, expectations=checks, samples={"2": [Observation(text="完成")]},
                            retry_patch=Patch(update_nodes=[{"id": 2, "params": {"识别文本": "完成"}}]))
        self.assertTrue(result["passed"])
        self.assertFalse(result["executed"])
        self.assertEqual(result["attempts"][-1]["report"]["actions"], ["键盘"])

    def test_no_external_retry_without_permission(self):
        graph = knowledge.scenario("06")["graph"]
        path = self.publish(graph)
        evidence = {"state": "COMPLETED", "errors": [], "nodes": {"2": {"visits": 4}}}
        with patch.object(debug_tools, "_live", return_value=evidence) as live:
            result = self.debug(mode="live", auto_repair=True, expectations=[Expectation(node_id=2, visits=3)])
        self.assertEqual(live.call_count, 1)
        self.assertFalse(result["passed"])
        self.assertFalse(result["saved"])
        self.assertEqual(path.read_bytes(), self.before)

    def test_stale_live_evidence_is_not_applied(self):
        path = self.publish(delay_graph(self.name))
        evidence = {"state": "COMPLETED", "errors": [], "revision": "old",
                    "nodes": {"2": {"visits": 1, "last": {"milliseconds": 30}}}}
        with patch.object(debug_tools.live_tools, "call", return_value=evidence):
            result = xm_repair_workflow(self.name, self.rev, "session", [Expectation(node_id=2, milliseconds=4)], True)
        self.assertFalse(result["can_apply"])
        self.assertFalse(result["saved"])
        self.assertEqual(path.read_bytes(), self.before)

    def test_simulation_engine_all_reference_cases(self):
        cases = Path(__file__).resolve().parents[1] / "XM卡片知识库/examples"
        count = 0
        for file in sorted(cases.glob("*.json")):
            data = json.loads(file.read_text(encoding="utf-8"))
            graph = data["graph"]
            if file.name.startswith("03"):
                # File existence check only. Synthetic recognition never reads its contents.
                fixture = self.root / "fixture.png"
                fixture.write_bytes(b"unused")
                graph["nodes"][1]["params"]["图片列表"][0]["saved_path"] = str(fixture)
            for case in data["validation"]["cases"]:
                with self.subTest(file=file.name, case=case["case"]):
                    samples = {}
                    for key, v in case["inputs"].items():
                        if isinstance(v,list) and v and isinstance(v[0],dict):
                            values = [Observation(scenes=x,frame_id=i,t_ms=i*200) for i,x in enumerate(v)]
                        elif isinstance(v,list) and v and isinstance(v[0], (int,float)):
                            values = [Observation(change_ratio=x,frame_id=i,t_ms=i*100) for i,x in enumerate(v)]
                        elif isinstance(v, bool):
                            values = [Observation(matched=v, point=[214, 132])]
                        elif isinstance(v, str) and v.startswith("#"):
                            values = [Observation(matched=v in ("#16AB34", "#12AB34"))]
                        else:
                            values = [Observation(text=t) for t in (v if isinstance(v, list) else [v])]
                        samples[key] = values
                    trial = deepcopy(graph)
                    events = [TriggerEvent.model_validate(e) for e in case.get("trigger_events",[])]
                    if events:
                        trial["settings"]["triggers"][0]["enabled"] = True
                    watch = [WatchdogEvent.model_validate(e) for e in case.get("watchdog_events",[])]
                    if watch:
                        trial["settings"]["watchdog"]["enabled"] = True
                    result = xm_simulate_workflow("模拟",workflow.Graph.model_validate(trial),samples,
                                                  trigger_events=events,watchdog_events=watch)
                    self.assertTrue(result["passed"], result)
                    report = result["report"]
                    for field in ("progress","outputs","trigger_count"):
                        if field in case:
                            self.assertEqual(report[field],case[field])
                    if "incident_count" in case:
                        self.assertEqual(len(report.get("incidents",[])),case["incident_count"])
                    self.assertEqual(report["action_count"], len(case["expected_actions"]))
                    self.assertFalse(report["external_actions_executed"])
                    if "fallback" in case:
                        self.assertEqual(report["nodes"]["4"]["last"]["used_fallback"], case["fallback"])
                    count += 1
        totals = json.loads((cases.parent/"reports/scenarios.json").read_text("utf-8"))
        self.assertEqual(count,totals["simulations"])
        self.assertGreaterEqual(count,35)
