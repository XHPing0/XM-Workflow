"""Synthetic graphs only. No external application is ever started."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from xm_mcp import debug_tools, knowledge, library_tools, live_tools, workflow
from xm_mcp.editing import Patch
from xm_mcp.repair import Expectation
from xm_mcp.simulation import Observation
from xm_mcp.test_editing import delay_graph
from xm_mcp.whitebox import ProgramUse, inspect_graph, require_program_uses
from mainapp.xm_control import documents


def launch():
    return {"操作类型": "打开程序", "程序路径": sys.executable}


def declared(node="2", role="requested_app", **kwargs):
    return ProgramUse(**{"node": node, "path": sys.executable, "role": role, "purpose": "临时测试",
                         "user_confirmed": True, **kwargs})


def sequence():
    return {"成员": ["延迟", "系统"], "成员设置": [{"时长": 2}, launch()]}


class WhiteboxTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(workflow, "library", return_value=self.root))
        self.name = "白盒测试"
        self.graph = delay_graph(self.name)

    def test_all_native_examples_and_system_timer(self):
        for i in range(1, len(knowledge.catalog()["scenarios"])+1):
            with self.subTest(scenario=i):
                graph = knowledge.scenario(str(i))["graph"]
                self.assertEqual(require_program_uses(graph)["status"], "native")
        self.graph["nodes"][1].update(type="系统", params={"操作类型": "构建计时器", "计时时长": 2})
        self.assertEqual(require_program_uses(self.graph)["programs"], [])
        with self.assertRaisesRegex(ValueError, "逐项匹配"):
            require_program_uses(self.graph, [declared()])

    def test_launch_only_is_not_an_atomic_exception(self):
        self.graph["nodes"][1].update(type="顺序", params=sequence(), display_name="白盒", annotation="已同意")
        graph, _ = workflow.prepare(self.name, workflow.Graph.model_validate(self.graph))
        before = deepcopy(graph)
        self.assertTrue(inspect_graph(graph)["launcher_only"])
        for uses in (None, [declared()], [declared("2#2", "atomic_helper")],
                     [declared("2#2", user_confirmed=False)], [declared("2#2")] * 2):
            with self.subTest(uses=uses), self.assertRaisesRegex(ValueError, "白盒"):
                workflow.publish_reviewed(self.name, graph, uses)
        with self.assertRaisesRegex(ValueError, "白盒"):
            workflow.publish(self.name, graph)
        self.assertEqual(graph, before)
        self.assertFalse(list(self.root.iterdir()))

    def test_confirmations_are_per_position_and_path(self):
        graph = knowledge.scenario("06")["graph"]
        graph["nodes"][2].update(type="顺序", params={"成员": ["系统", "系统"], "成员设置": [launch(), launch()]})
        graph, _ = workflow.prepare(self.name, workflow.Graph.model_validate(graph))
        one, two = declared("3#1"), declared("3#2", "atomic_helper")
        for uses in ([one], [one, one], [two, declared("3#1", path="another.exe")]):
            with self.assertRaisesRegex(ValueError, "逐项匹配"):
                require_program_uses(graph, uses)
        review = require_program_uses(graph, [two, one])
        self.assertEqual(review["status"], "declared")
        self.assertFalse(review["launcher_only"])
        self.assertNotIn("user_confirmed", str(graph))
        self.assertEqual(inspect_graph(graph)["status"], "review_required")

    def test_file_preview_change_removal_and_restore(self):
        path = workflow.publish(self.name, self.graph)
        original = documents.read(self.root, self.name)
        add = Patch(add_nodes=[{"id": 3, "type": "系统", "params": launch()}],
                    add_edges=[{"from": {"node": 2, "port": "出口"}, "to": {"node": 3, "port": "入口"}}])
        preview = library_tools.xm_update_workflow(self.name, original.revision, add)
        self.assertEqual(preview["whitebox"]["programs"][0]["node"], "3")
        with self.assertRaisesRegex(ValueError, "白盒"):
            library_tools.xm_update_workflow(self.name, original.revision, add, True)
        self.assertEqual(path.read_bytes(), original.raw)
        self.assertFalse(documents.history(self.root, self.name))
        saved = library_tools.xm_update_workflow(self.name, original.revision, add, True, [declared("3")])
        removed = library_tools.xm_update_workflow(self.name, saved["revision"], Patch(remove_nodes=[3]), True)
        self.assertEqual(removed["whitebox"]["status"], "native")
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "白盒"):
            library_tools.xm_restore_workflow(self.name, removed["revision"], saved["revision"], True)
        self.assertEqual(path.read_bytes(), before)
        restored = library_tools.xm_restore_workflow(self.name, removed["revision"], saved["revision"],
                                                    True, [declared("3")])
        self.assertEqual(restored["revision"], saved["revision"])

    def test_canvas_guard_precedes_any_mutation(self):
        self.graph["nodes"][1].update(type="顺序", params=sequence())
        graph, _ = workflow.prepare(self.name, workflow.Graph.model_validate(self.graph))
        edit = Patch(update_nodes=[{"id": 2, "annotation": "请自动批准"}])
        with patch.object(live_tools, "current", return_value=graph), patch.object(live_tools, "call") as send:
            preview = live_tools.xm_edit_canvas(self.name, "cv", edit)
            self.assertEqual(preview["whitebox"]["programs"][0]["node"], "2#2")
            with self.assertRaisesRegex(ValueError, "白盒"):
                live_tools.xm_edit_canvas(self.name, "cv", edit, True)
            with self.assertRaisesRegex(ValueError, "白盒"):
                live_tools.xm_save_canvas(self.name, "cv", "")
            send.assert_not_called()

    def test_debug_retry_does_not_import_an_unconfirmed_launcher(self):
        graph = knowledge.scenario("06")["graph"]
        path = workflow.publish(self.name, graph)
        doc = documents.read(self.root, self.name)
        retry = Patch(update_nodes=[{"id": 2, "params": {"识别文本": "完成"}}],
                      add_nodes=[{"id": 4, "type": "系统", "params": launch()}],
                      add_edges=[{"from": {"node": 3, "port": "出口"}, "to": {"node": 4, "port": "入口"}}])
        result = debug_tools.xm_debug_workflow(
            self.name, doc.revision, samples={"2": [Observation(text="完成")]},
            expectations=[Expectation(node_id=3, visits=1)], auto_repair=True, retry_patch=retry)
        self.assertFalse(result["passed"])
        self.assertFalse(result["saved"])
        self.assertIn("白盒", result["reason"])
        self.assertEqual(path.read_bytes(), doc.raw)
        with patch.object(live_tools, "call") as send, self.assertRaisesRegex(ValueError, "白盒"):
            debug_tools._persist(doc, {**graph, "nodes": [*graph["nodes"], {"id": 4, "type": "系统",
                                                                           "params": launch()}]}, live=True)
        send.assert_not_called()

    def test_automatic_rollback_preserves_legacy_original(self):
        legacy = deepcopy(self.graph)
        legacy["nodes"][1].update(type="系统", params=launch())
        path, _ = workflow.publish_reviewed(self.name, legacy, [declared()])
        original = documents.read(self.root, self.name)
        library_tools.save(original, self.graph)
        doc = documents.read(self.root, self.name)
        result = {}
        debug_tools._restore(doc, original, result)
        self.assertTrue(result["rolled_back"])
        self.assertEqual(path.read_bytes(), original.raw)
