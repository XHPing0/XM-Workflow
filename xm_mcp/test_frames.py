"""Deterministic F01-C/D and F03 tests. No live desktop capture or input."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from PySide6.QtGui import QImage

from xm_mcp import workflow
from xm_mcp.simulation import Observation, xm_simulate_workflow
from xm_mcp.test_stdio import library_session
from mainapp.script_engine import DefaultNodeExecutor, EventEmitter, ScriptSession
from mainapp.script_engine.framehub import FrameHub, Round, Source, Unavailable
from mainapp.script_engine.services.base import RuntimeEnvironment
from mainapp.script_engine.combination import Combination


def graph(**params):
    opts = {"成员": ["颜色"] * 3, "成员设置": [{"颜色": "#123456", "坐标": "1,1"}] * 3, **params}
    return {"nodes": [{"id": 1, "type": "启停", "params": {"启停控制": "直接启动"}},
                      {"id": 2, "type": "组合", "params": opts}],
            "edges": [{"from": {"node": 1, "port": "启动"}, "to": {"node": 2, "port": "入口"}}]}


def series(rows):
    return {f"2#{i+1}": [{"frame_id": number, "t_ms": ms, "matched": values[i], "valid": values[i] is not None}
                         for number, ms, values in rows] for i in range(3)}


class SharedTests(unittest.TestCase):
    def setUp(self):
        self.hub, self.calls = FrameHub(), 0
        self.image = QImage(12, 10, QImage.Format_RGB32)
        self.image.fill(0xff123456)
        self.src = Source((1, "test"), ("a",), (6, 7, 12, 10), 96, "client", self.grab)

    def tearDown(self):
        self.hub.close()

    def grab(self):
        self.calls += 1
        return self.image, "synthetic"

    def test_ten_readers_100_frames_and_bounded_loss(self):
        readers = [self.hub.subscribe(self.src, max_age_ms=5000) for _ in range(10)]
        slow = self.hub.subscribe(self.src, max_age_ms=5000)
        for i in range(100):
            batch = [r.next(force=True) for r in readers]
            self.assertEqual({s.frame_id for s in batch}, {i+1})
            patch_image = batch[0].crop((1, 1, 5, 5))
            patch_image.fill(0)
            self.assertEqual(batch[-1].crop().pixel(1, 1), 0xff123456)
            if i in (0, 99):
                self.assertEqual(slow.next(force=True).frame_id, i+1)
        self.assertEqual(self.calls, 100)
        self.assertEqual(slow.skipped, 98)
        self.assertEqual(self.hub.status()["queued"], 0)
        for r in readers + [slow]:
            r.close()
        self.assertEqual(self.hub.status()["streams"], 0)
        with self.assertRaises(Unavailable):
            slow.next()

    def test_round_inference_and_snapshot_immutable(self):
        batch, computed = Round(), []
        def call(region=(1, 1, 3, 3), version=1, confidence=0.5):
            frame, _ = batch.get(self.hub, self.src)
            def model():
                computed.append(1)
                return [{"x": 7}]
            return frame.infer(region, ("test", version), (320, 320), "bgr", confidence, model)
        with ThreadPoolExecutor(max_workers=8) as pool:
            values = list(pool.map(lambda _: call(), range(10)))
        self.assertEqual(len(computed), 1)
        self.assertEqual(sum(not hit for _, hit in values), 1)
        values[0][0][0]["x"] = 50
        self.assertEqual(call()[0][0]["x"], 7)
        for options in ({"region": (2, 2, 3, 3)}, {"version": 2}, {"confidence": 0.6}):
            self.assertFalse(call(**options)[1])
        self.assertEqual(len(computed), 4)
        self.assertEqual(self.calls, 1)
        self.image.fill(0)
        self.assertEqual(batch.get(self.hub, self.src)[0].crop().pixel(1, 1), 0xff123456)

    def test_late_capture_does_not_cross_barrier(self):
        entered, finish = Event(), Event()
        def grab():
            entered.set()
            self.assertTrue(finish.wait(2))
            return self.grab()
        with ThreadPoolExecutor(max_workers=2) as pool:
            future = pool.submit(self.hub.get, replace(self.src, grab=grab))
            self.assertTrue(entered.wait(2))
            barrier = self.hub.after_action()
            finish.set()
            frame, hit = future.result(2)
        self.assertFalse(hit)
        self.assertEqual(frame.frame_id, 2)
        self.assertGreaterEqual(frame.started_ns, barrier)
        self.assertNotIn("verified", frame.info())
        self.assertEqual(self.hub.status()["skipped"], 1)

    def test_rebind_and_independent_sources(self):
        a, _ = self.hub.get(self.src)
        b, _ = self.hub.get(replace(self.src, key=(2, "test")))
        c, _ = self.hub.get(replace(self.src, dpi=144))
        self.assertEqual(len({a.stream_id, b.stream_id, c.stream_id}), 3)
        self.assertEqual(c.info()["dip_to_px"], 1.5)
        with self.assertRaises(Unavailable):
            self.hub.validate(a.stream_id)
        with self.assertRaises(Unavailable):
            self.hub.validate(b.stream_id, 1)
        self.hub.validate(b.stream_id, 2)
        with self.assertRaises(Unavailable):
            self.hub.get(replace(self.src, rect=(0, 0, 3, 3)))

    def test_rgb32_empty_alpha_only_and_sparse_color(self):
        from mainapp.xm_control.targets import _nonblack
        image = self.image.copy()
        image.fill(0xff000000)
        self.assertFalse(_nonblack(b""))
        self.assertFalse(_nonblack(image.constBits()))
        image.setPixel(3, 4, 0xff000100)
        self.assertTrue(_nonblack(image.constBits()))
        with patch.dict("sys.modules", {"numpy": None}):
            self.assertTrue(_nonblack(image.constBits()))
            image.fill(0xff000000)
            self.assertFalse(_nonblack(image.constBits()))

    def test_off_monitor_hint_requires_live_window_and_allows_fallback(self):
        from mainapp.xm_control import targets
        user = targets.ct.windll.user32
        item = dict(hwnd=101, pid=20, class_name="test", title="test")
        geom = dict(client_rect=[-3000, -2000, 12, 10], dpi=96)
        with patch.object(targets, "_same_window", return_value=geom), \
                patch.object(user, "IsHungAppWindow", return_value=0), \
                patch.object(user, "IsWindow", return_value=1) as valid, \
                patch.object(user, "MonitorFromWindow", return_value=0) as monitor, \
                patch.object(targets, "_wgc", return_value=self.image) as wgc, \
                patch.object(targets, "_print_client", side_effect=[self.image, None]) as paint:
            self.assertEqual(targets.grab(item, [12,10], 96)[1], "PrintWindow")
            self.assertFalse(wgc.called)
            self.assertEqual(targets.grab(item, [12,10], 96)[1], "WGC")
            self.assertEqual(paint.call_count, 2)
            self.assertEqual(targets.grab(item, [12,10], 96, preferred="WGC")[1], "WGC")
            monitor.return_value = 42
            self.assertEqual(targets.grab(item, [12,10], 96)[1], "WGC")
            valid.return_value = 0
            monitor.reset_mock()
            self.assertFalse(targets._off_monitor(item["hwnd"]))
            monitor.assert_not_called()

    def test_prefer_successful_backend_reprobe_on_failure_and_generation_change(self):
        from mainapp.script_engine.services import shared
        from mainapp.xm_control import targets
        item = dict(hwnd=101, pid=20, class_name="test", title="test")
        geom = dict(client_rect=[0, 0, 12, 10], dpi=96)
        black = self.image.copy()
        black.fill(0xff000000)
        with patch.object(targets, "_same_window", return_value=geom), \
                patch.object(targets.ct.windll.user32, "IsHungAppWindow", return_value=0), \
                patch.object(targets, "_wgc", side_effect=[None, self.image, None, self.image, None]) as wgc, \
                patch.object(targets, "_print_client", side_effect=[self.image, self.image, black, self.image, None]) as paint:
            def capture():
                # A new reader can construct its own equivalent source on every round.
                return self.hub.get(shared.window_source(item))[0]
            self.assertEqual(capture().source, "PrintWindow")
            self.hub.after_action()
            self.assertEqual(capture().source, "PrintWindow")
            self.assertEqual((wgc.call_count, paint.call_count), (1, 2))
            self.assertEqual(capture().source, "WGC")
            self.assertEqual(capture().source, "PrintWindow")
            geom["dpi"] = 144
            self.assertEqual(capture().source, "WGC")
            self.assertEqual((wgc.call_count, paint.call_count), (4, 4))
            with self.assertRaises(Unavailable):
                capture()
            self.assertEqual(self.hub.status()["queued"], 0)

    def test_screen_to_client_offset_and_resize(self):
        from types import SimpleNamespace
        from mainapp.script_engine import telemetry
        from mainapp.script_engine.services import shared
        from mainapp.script_engine.detection import DetectorState
        events = []
        scope = SimpleNamespace(session=SimpleNamespace(framehub=self.hub), emit=lambda *args, **kw: events.append(kw))
        key = telemetry.active.set(scope)
        state = DetectorState(count=2)
        try:
            with patch.object(shared, "resolve", return_value=self.src):
                screen = SimpleNamespace(x=7, y=8)
                rgb = shared.region(None, "后台模式", 1, 0, 0, 1, 1, screen).pixel(0, 0)
                self.assertEqual(rgb, 0xff123456)
                self.assertEqual(events[-1]["roi"], [1, 1, 1, 1])
                state.observe_stream()
            scope.round = None
            with patch.object(shared, "resolve", return_value=replace(self.src, dpi=144)):
                shared.region(None, "后台模式", 1, 1, 1, 1, 1)
                state.observe_stream()
            self.assertEqual(state.count, 0)
        finally:
            telemetry.active.reset(key)

    def test_runtime_shares_color_frame(self):
        events, done = [], Event()
        emitter = EventEmitter()
        def observe(event):
            events.append(event)
            if event.kind == "state" and event.state in ("COMPLETED", "FAILED", "STOPPED"):
                done.set()
        emitter.subscribe(observe)
        data, _ = workflow.prepare("同帧", workflow.Graph.model_validate(graph()))
        screen = replace(self.src, key=(0, "前台模式"), rect=(0, 0, 12, 10), space="screen")
        with patch("mainapp.script_engine.services.shared.resolve", return_value=screen):
            engine = ScriptSession(workflow.compile_workflow(data, "同帧", ""), DefaultNodeExecutor(),
                                   RuntimeEnvironment("同帧", ""), emitter)
            engine.start()
            self.assertTrue(done.wait(3))
        self.assertEqual(events[-1].state, "COMPLETED", [(e.kind, e.message) for e in events])
        self.assertEqual(self.calls, 1)
        observations = [e.details for e in events if e.kind == "condition_evaluated"]
        self.assertEqual(len(observations), 3)
        self.assertTrue(all(o["matched"] for o in observations))
        self.assertEqual(sum(bool(o["cache_hit"]) for o in observations), 2)
        self.assertEqual(engine.framehub.status()["streams"], 0)


class LogicTests(unittest.TestCase):
    def simulate(self, rows, **params):
        samples = {key: [Observation(**r) for r in values] for key, values in series(rows).items()}
        result = xm_simulate_workflow("按帧", workflow.Graph.model_validate(graph(**params)), samples)
        self.assertTrue(result["passed"], result)
        return result["report"]["combinations"]

    def test_truth_table_and_unavailable(self):
        for options, expected in (({}, False), ({"operator": "any"}, True),
                                  ({"operator": "at_least", "min_hits": 2}, True),
                                  ({"negate": [False, True, False]}, True)):
            self.assertIs(self.simulate([(1, 0, [True, False, True])], **options)[0]["matched"], expected)
        self.assertIsNone(Combination({"negate": [True]}, 1).step([None], 1, 0)["matched"])
        self.assertTrue(Combination({"operator": "any"}, 2).step([None, True], 1, 0)["matched"])
        self.assertFalse(Combination({}, 2).step([None, False], 1, 0)["matched"])

    def test_duplicates_time_and_reset(self):
        rounds = self.simulate([(f, t, [True]*3) for f, t in zip((7, 7, 8, 9), (0, 10, 20, 30))],
                               confirm_frames=3, hold_ms=30)
        self.assertEqual([s["confirmed"] for s in rounds], [1, 1, 2, 3])
        self.assertEqual([s["matched"] for s in rounds], [False, False, False, True])
        for end, result in ((400, True), (600, False)):
            track = Combination({"operator": "sequence", "sequence_window_ms": 500}, 2)
            self.assertFalse(track.step([True, True], 7, 0)["matched"])
            self.assertFalse(track.step([True, True], 7, 20)["matched"])
            self.assertIs(track.step([False, True], 8, end)["matched"], result)
            self.assertEqual(track.progress, 2 if result else 0)
        track = Combination({"confirm_frames": 2}, 1)
        track.step([True], 1, 0, "a")
        self.assertFalse(track.step([True], 2, 100, "b")["matched"])

    def test_reject_invalid(self):
        for params in ({"min_hits": 4}, {"confirm_frames": 0}, {"negate": [1, 0, 0]},
                       {"operator": "sequence", "sequence_window_ms": 0}):
            with self.assertRaises(ValueError):
                workflow.prepare("组合", workflow.Graph.model_validate(graph(**params)))


class StdioCombinationTests(unittest.IsolatedAsyncioTestCase):
    async def test_new_fields_and_clock(self):
        with TemporaryDirectory() as temp:
            async with library_session(temp) as client:
                reply = await client.call_tool("xm_simulate_workflow", {"name": "同轮",
                    "graph": graph(operator="sequence", sequence_window_ms=500),
                    "samples": series([(i, i*200, [True]*3) for i in range(3)])})
                self.assertFalse(reply.isError, reply.content)
                result = reply.structuredContent["report"]["combinations"]
                self.assertEqual([s["progress"] for s in result], [1, 2, 3])
                self.assertEqual(result[-1]["output_port"], "正则")
                bad = await client.call_tool("xm_simulate_workflow", {"name": "错误", "graph": graph(min_hits=4)})
                self.assertTrue(bad.isError)
                self.assertIn("min_hits", bad.content[0].text)
