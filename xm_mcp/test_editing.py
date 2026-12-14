from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QLockFile

from xm_mcp import knowledge, workflow
from xm_mcp.editing import Patch, apply_patch
from xm_mcp.library_tools import (
    xm_list_workflows, xm_read_workflow, xm_restore_workflow, xm_update_workflow, xm_workflow_history,
)
from mainapp.xm_control import documents


def delay_graph(name="校验"):
    return workflow.prepare(name, workflow.Graph.model_validate({
        "nodes": [{"id": 1, "type": "启停", "params": {"启停控制": "直接启动"}},
                  {"id": 2, "type": "延迟", "params": {"时长": 30}}],
        "edges": [{"from": {"node": 1, "port": "启动"}, "to": {"node": 2, "port": "入口"}}],
    }))[0]


def change(ms):
    return Patch(update_nodes=[{"id": 2, "params": {"时长": ms}}])


class EditingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, self.name = Path(folder.name), "校验"
        self.enterContext(patch.object(workflow, "library", return_value=self.root))
        self.original = delay_graph()
        self.path = workflow.publish(self.name, self.original)
        self.old = self.path.read_bytes()
        self.rev = xm_read_workflow(self.name)["revision"]

    def test_noop_preview_and_invalid(self):
        self.assertFalse(xm_update_workflow(self.name, self.rev, change(59))["saved"])
        self.assertTrue(xm_update_workflow(self.name, self.rev, change(30), True)["unchanged"])
        for edit in (change(-2), Patch(remove_nodes=[2]), Patch(remove_nodes=[9]),
                     Patch(update_nodes=[{"id": 2, "x": 9}]),
                     Patch(update_nodes=[{"id": 2, "params": {"错别字": True}}]),
                     Patch(update_nodes=[{"id": 2}], remove_nodes=[2])):
            with self.assertRaises(ValueError):
                xm_update_workflow(self.name, self.rev, edit, True)
        self.assertEqual(self.path.read_bytes(), self.old)
        self.assertFalse(xm_workflow_history(self.name)["backups"])

    def test_undo_redo_and_tampering(self):
        newer = xm_update_workflow(self.name, self.rev, change(60), True)["revision"]
        preview = xm_restore_workflow(self.name, newer, self.rev)
        self.assertFalse(preview["saved"])
        self.assertEqual(preview["graph"], self.original)
        xm_restore_workflow(self.name, newer, self.rev, True)
        self.assertEqual(self.path.read_bytes(), self.old)
        xm_restore_workflow(self.name, self.rev, newer, True)
        self.assertEqual(len(xm_workflow_history(self.name)["backups"]), 2)
        (self.path.parent / ".xm-history" / (self.rev + ".bak")).write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "备份校验失败"):
            xm_restore_workflow(self.name, newer, self.rev, True)
        self.assertEqual(xm_read_workflow(self.name)["revision"], newer)

    def test_lock_conflict_and_io_failure(self):
        lock = QLockFile(str(self.path.parent / ".xm-write.lock"))
        self.assertTrue(lock.tryLock(0))
        try:
            with self.assertRaisesRegex(ValueError, "正在保存"):
                xm_update_workflow(self.name, self.rev, change(51), True)
        finally:
            lock.unlock()
        with patch.object(documents.os, "replace", side_effect=OSError("磁盘已满")):
            with self.assertRaisesRegex(OSError, "磁盘已满"):
                xm_update_workflow(self.name, self.rev, change(51), True)
        self.assertEqual(self.path.read_bytes(), self.old)
        self.assertFalse(list(self.root.rglob("*.tmp")))
        self.assertEqual(documents.backup_bytes(self.root, self.name, self.rev), self.old)

    def test_external_edit_during_save(self):
        original = documents.backup_bytes
        def external(*args):
            self.path.write_bytes(workflow.MainWindow.encode_workflow(delay_graph("其他版本")))
            return original(*args)
        with patch.object(documents, "backup_bytes", side_effect=external):
            with self.assertRaisesRegex(ValueError, "外部修改"):
                xm_update_workflow(self.name, self.rev, change(222), True)
        self.assertEqual(xm_read_workflow(self.name)["graph"]["nodes"][0]["workflow"], "其他版本")

    def test_file_scope_and_legacy(self):
        for bad in ("..", "_temp", "COM1", "NUL.txt", "a/b", "a\\b", "a:stream", "a.af", "A."):
            with self.assertRaises(ValueError):
                xm_read_workflow(bad)
        with self.assertRaises(ValueError):
            xm_restore_workflow(self.name, self.rev, "../outside")
        link = self.root / "链接"
        try:
            link.symlink_to(self.path.parent, target_is_directory=True)
        except OSError:
            pass
        else:
            with self.assertRaises(ValueError):
                xm_read_workflow(link.name)
        self.path.rename(self.path.parent / "workflow.af")
        self.assertFalse(xm_read_workflow(self.name)["canonical"])
        with self.assertRaisesRegex(ValueError, "另存"):
            xm_update_workflow(self.name, self.rev, change(42), True)
        legacy = self.root / "老脚本"
        legacy.mkdir()
        (legacy / "workflow.json").write_text(json.dumps(self.original), encoding="utf-8")
        self.assertEqual(xm_read_workflow("老脚本")["graph"], self.original)
        self.assertEqual(xm_list_workflows("老")["count"], 1)

    def test_topology_and_relayout(self):
        edit = Patch(add_nodes=[{"id": 5, "type": "延迟", "params": {"时长": 200}}],
                     remove_edges=self.original["edges"],
                     add_edges=[{"from": {"node": a, "port": p}, "to": {"node": b, "port": "入口"}}
                                for a, p, b in ((1, "启动", 5), (5, "出口", 2))],
                     relayout=True)
        graph, warnings = apply_patch(self.name, self.original, edit)
        self.assertFalse(warnings)
        self.assertEqual(len({n["card_id"] for n in graph["nodes"]}), 3)
        self.assertGreater(graph["nodes"][1]["x"], graph["nodes"][2]["x"])
        restored, _ = apply_patch(self.name, graph, Patch(remove_nodes=[5], add_edges=self.original["edges"],
                                                           relayout=True))
        self.assertEqual(restored, self.original)

    def test_preserves_metadata_and_member_ids(self):
        raw = knowledge.scenario("11")["graph"]
        graph, _ = workflow.prepare(self.name, workflow.Graph.model_validate(raw))
        graph["settings"]["extra"] = "保留"
        graph["groups"] = [{"id": "G01", "child_node_ids": [2]}]
        graph["nodes"][0]["extension"] = True
        graph["extension"] = [1, 2]
        before = deepcopy(graph)
        edited, _ = apply_patch(self.name, graph, Patch(update_nodes=[{"id": 2, "annotation": "批注"}]))
        self.assertEqual(graph, before)
        before["nodes"][1]["annotation"] = "批注"
        self.assertEqual(edited, before)
        with self.assertRaisesRegex(ValueError, "已有画布编组"):
            apply_patch(self.name, graph, Patch(relayout=True))

    def test_invalid_source_is_readable_and_repairable(self):
        self.original["nodes"][1]["params"]["错误字段"] = "old"
        self.path.write_bytes(workflow.MainWindow.encode_workflow(self.original))
        bad = xm_read_workflow(self.name)
        self.assertFalse(bad["analysis"]["valid"])
        patch_data = Patch(update_nodes=[{"id": 2, "unset_params": ["错误字段"]}])
        xm_update_workflow(self.name, bad["revision"], patch_data, True)
        self.assertTrue(xm_read_workflow(self.name)["analysis"]["valid"])
