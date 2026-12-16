"""Fault, fallback, masking and retention checks without touching real inputs or workflows."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(sys.executable).parent if os.getenv("XM_UI_TEST_INSTALLED") == "1"
                       else Path(__file__).resolve().parents[1]/"XM源码"))
from mainapp.script_engine import telemetry
from mainapp.script_engine.events import EngineEvent
from mainapp.xm_control import recorder, timeline, trace, run_overview, incidents
from mainapp.xm_control.fusion_run_feed import event_track


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.clock = telemetry.RunClock()
        self.session_id = uuid4().hex
        self.node = SimpleNamespace(node_id="4", node_type="OCR")
        self.rows = []

    def _emit(self, kind, node, details):
        seq, t = self.clock.stamp()
        self.rows.append(EngineEvent(kind=kind, script_name="样本", session_id=self.session_id,
                                    seq=seq, t_ms=t, node_id=node.node_id, details=details))

    def test_failure_paths(self):
        with telemetry.invocation(self, self.node) as scope:
            error = RuntimeError("OCR 推理失败 DO_NOT_RECORD")
            error.member_index = 2
            scope.failed(error)
        event, = self.rows
        row = trace.Trace().observe(event)
        self.assertEqual(event_track(row), "incident")
        live = run_overview.event_row(row)
        playback = timeline._entry(json.dumps(recorder.describe(event)), False)["details"]
        for result in (row["details"], live, playback):
            self.assertEqual(result["code"], "XM_OCR")
            self.assertEqual(result["member_index"], 2)
            self.assertTrue(result["advice"])
            self.assertNotIn("DO_NOT_RECORD", str(result))
        with TemporaryDirectory() as temp:
            book = incidents.Journal(Path(temp))
            try:
                book.observe(event)
                book.observe(event)
                self.assertEqual(book.query(rule_id="node_failure")["total"], 1)
            finally:
                book.close()
            self.assertNotIn("DO_NOT_RECORD", book.path.read_text("utf8"))
            again = incidents.Journal(Path(temp))
            try:
                issue, = again.query()["incidents"]
                self.assertEqual(issue["code"], "XM_OCR")
                self.assertEqual(issue["node_id"], "4")
                self.assertEqual(issue["member_index"], 2)
            finally:
                again.close()

    def test_recovery_is_bounded(self):
        with telemetry.invocation(self, self.node):
            for _ in range(300):
                telemetry.fallback("capture", "WGC", "PrintWindow")
            telemetry.fallback("ocr", "sensitive content", "failed")
        recovered, = self.rows
        self.assertEqual(recovered.kind, "diagnostic.fallback")
        self.assertEqual(recovered.details["severity"], "warning")
        self.assertEqual(recovered.details["secondary"], "PrintWindow")
        for i in range(400):
            self.clock.admit(i)
        self.assertEqual(len(self.clock.warnings), 256)


if __name__ == "__main__":
    unittest.main()
