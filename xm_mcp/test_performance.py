"""Reproducible percentile, isolation and side-effect boundaries."""
from threading import Event
from unittest.mock import patch
import unittest

from xm_mcp import workflow  # source path
from mainapp.script_engine import EngineEvent
from mainapp.xm_control.performance import Performance, statistics
from mainapp.xm_control.probe import Probe
from mainapp.xm_control.trace import Trace


def sample(n, sid="run", error=False, node="2", **extra):
    details = dict(duration_ms=n, node_type="颜色", status="error" if error else "ok",
                   matched=n % 2 == 0, queue_ms=n, **extra)
    return EngineEvent("node_finished", "测试", sid, "RUNNING", node, invocation_id=str(n), details=details)


class MetricsTest(unittest.TestCase):
    def test_percentiles_and_denominators(self):
        service = Performance()
        for i in range(1, 101):
            service.observe(sample(i))
        for i in (101, 102):
            service.observe(sample(i, error=True))
        row = service.report("run")["items"][0]
        self.assertEqual([row[k] for k in ("calls","samples","avg_ms","p50_ms","p95_ms","errors","hit_rate")],
                         [102,100,50.5,50,95,2,.5])
        self.assertEqual(row["stages"]["queue_ms"]["avg_ms"], 50.5)
        self.assertIsNone(statistics([None, -1, float("nan"), True])["p95_ms"])

    def test_concurrent_invocations_separate_queue_and_recognition(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        service = Performance()
        ready,go = Barrier(3),Event()
        def worker(job,queued,recognition):
            service.observe(EngineEvent("node_started","图","id","RUNNING","5/2",invocation_id=job))
            ready.wait(3)
            self.assertTrue(go.wait(3))
            service.observe(EngineEvent("node_finished","图","id","RUNNING","5/2",invocation_id=job,
                details={"node_type":"颜色","duration_ms":recognition,"recognition_ms":recognition,"queue_ms":queued}))
        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(worker,"queued",500,7),pool.submit(worker,"busy",0,19)]
            ready.wait(3)
            self.assertEqual(service.status("id")["active_invocations"],2)
            go.set()
            for f in pending:
                f.result(timeout=3)
        row, = service.report("id")["items"]
        self.assertEqual(row["path"],"5")
        self.assertEqual(row["slowest_invocation_id"],"busy")
        self.assertEqual(row["slowest_queue_invocation_id"],"queued")
        self.assertEqual(row["stages"]["queue_ms"]["max_ms"],500)
        self.assertEqual(row["stages"]["recognition_ms"]["max_ms"],19)
        self.assertFalse(service.status("id")["active_invocations"])

    def test_truncation_roles_and_sessions(self):
        service = Performance(capacity=2, sessions=2)
        service.observe(sample(1))
        service.observe(sample(5, role="condition", frame_id=5, stream_id="a"))
        service.observe(sample(500, role="flow", frame_id=5, stream_id="a"))
        service.observe(sample(2, "separate"))
        report = service.report("run", limit=1)
        self.assertTrue(report["truncated"])
        self.assertEqual(report["items"][0]["slowest_invocation_id"], "500")
        self.assertEqual(service.report("run", cursor=report["next_cursor"])["items"][0]["role"], "condition")
        self.assertEqual(service.status("run", 0)["unique_frames"], 1)
        service.observe(sample(3, "other"))
        with self.assertRaisesRegex(ValueError, "未找到"):
            service.status("run")
        for kwargs in (dict(limit=201), dict(sort_by="other"), dict(window_ms=-1), dict(cursor=-1)):
            with self.assertRaises(ValueError):
                service.report("other", **kwargs)

    def test_redaction_and_ids(self):
        trace = Trace()
        trace.observe(sample(5, text="sensitive", frame_id="f1", score=.9, pixels=b"data"))
        row = trace.page("测试")["events"][0]
        self.assertEqual(row["invocation_id"], "5")
        self.assertEqual(row["details"]["frame_id"], "f1")
        self.assertNotIn("sensitive", str(row))
        self.assertNotIn("pixels", str(row))

    def test_cancel_and_labels(self):
        probe = Probe(None)
        cancel = Event()
        with patch.object(probe, "test", return_value={"matched": True}) as test:
            res = probe.benchmark([1], "OCR", {"正则点击":True}, 5, 50, None, cancel)
            self.assertEqual(test.call_count, 55)
            self.assertEqual(res["timings"]["samples"], 50)
            self.assertIsNone(res["accuracy"])
            self.assertFalse(res["external_actions_executed"])
            self.assertEqual(probe.benchmark([1,2], "颜色", {}, 0, 2, [True,False], cancel)["accuracy"], .5)
            cancel.set()
            with self.assertRaisesRegex(ValueError, "取消"):
                probe.benchmark([1], "颜色", {}, 0, 1, None, cancel)
            with self.assertRaisesRegex(ValueError, "基准"):
                probe.benchmark([1], "鼠标", {}, 0, 1, None, cancel)
