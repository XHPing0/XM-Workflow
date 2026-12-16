"""Exercise live recognition, card properties, workbench and MCP with one offline sample."""
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

BASE = Path(__file__).resolve().parents[1]
os.environ["QT_QPA_PLATFORM"] = "offscreen"
RUNTIME = Path(sys.executable).parent if os.getenv("XM_UI_TEST_INSTALLED") == "1" else BASE / "XM源码"
sys.path.insert(0, str(RUNTIME))

import numpy as np
from PySide6.QtGui import QImage
from mainapp.script_engine import telemetry, visual
from mainapp.script_engine.framehub import Unavailable
from mainapp.script_engine.services import recognition as native, shared
from mainapp.script_engine.services.facade import DefaultRuntimeServices
from mainapp.xm_control import frames
from mainapp.xm_control.fusion_recognition import limited, run_probe
from mainapp.xm_control.fusion_vision_fields import probe_frame
from mainapp.xm_control.probe import Probe
from mainapp.xm_control.vision import Vision


class Parity(unittest.TestCase):
    def setUp(self):
        self.assertTrue(Path(visual.__file__).resolve().is_relative_to(RUNTIME))
        self.root = Path(self.enterContext(TemporaryDirectory()))
        rng = np.random.default_rng(33)
        pixels = rng.integers(0, 256, (130, 240, 4), dtype=np.uint8)
        pixels[:, :, 3] = 255
        image = QImage(pixels.data, 240, 130, 960, QImage.Format_RGBA8888).copy()
        self.frame = frames.Frame(image, [0, 0, 240, 130], "fixture")
        self.sample = limited(self.frame, (50, 40, 170, 84))
        self.region = "71,52,131,65"
        self.box = [111, 67, 47, 35]
        desc, raw = frames.crop_template(self.frame, self.box, "sample", 90)
        self.item = frames.save_template(self.root, desc, raw)["template"]
        self.source = SimpleNamespace(grab=lambda: self.frame, region=self.sample.rect)
        self.probe = Probe(self.root)
        self.cache = frames.FrameCache()
        self.cache.add(self.sample)
        self.engine = Mock()
        service = native.RecognitionService()
        service._acquire_ocr_engine = Mock(return_value=self.engine)
        self.probe.ocr = self.engine
        self.runtime = DefaultRuntimeServices(recognition=service)
        self.env = native.RuntimeEnvironment("synthetic", str(self.root))
        self.enterContext(patch.object(native, "_x5a5b", side_effect=AssertionError("window activation")))

    def execute(self, kind, params):
        def sample(capture, mode, hwnd, x, y, w, h, *args, **kwargs):
            return self.sample.crop((x, y, w, h))
        with patch.object(shared, "enabled", return_value=True), patch.object(shared, "region", side_effect=sample):
            return self.runtime.recognize(kind, {"识别模式":"后台模式", **params}, self.env, None)

    def probes(self, kind, params):
        # MCP's prepared request consumes the same frame_id. No service or user target is opened.
        adapter = SimpleNamespace(frames=self.cache, probe=self.probe)
        task, save = Vision._prepare(adapter, "test", "fixture", cancel=Event(),
                                     card_type=kind, frame_id=self.sample.frame_id, params=params)
        self.assertFalse(save)
        return [task, lambda: probe_frame(self.source, self.probe, kind, params, {})[1],
                lambda: run_probe(self.probe, self.sample, kind, params, {})]

    def compare(self, kind, params):
        executed = self.execute(kind, params)
        for run in self.probes(kind, params):
            result = run()
            self.assertEqual(result["matched"], executed.matched)
            self.assertEqual(result["raw_match"], executed.details["raw_match"])
            self.assertFalse(result["external_actions_executed"])
            if kind == "图片":
                self.assertEqual(result["hit_rect"], executed.details["box"])
                self.assertEqual(result["best_hit"]["threshold"], executed.details["threshold"])
                self.assertAlmostEqual(result["best_hit"]["score"], executed.details["score"])
            if kind == "OCR":
                self.assertEqual(result["text"], executed.details["text"])
            if kind == "颜色":
                self.assertEqual(result["points"], list(executed.details["per_point"]))
            else:
                center = executed.details["matched_result_center"]
                self.assertEqual(result["point"], [center.x, center.y])
        return executed

    def test_match_at_nonzero_client_origin(self):
        for precise in (True, False):
            params = {"识别范围":self.region, "图片列表":[self.item], "原图精确匹配":precise}
            result = self.compare("图片", params)
            self.assertEqual(result.details["box"], self.box)
            self.assertTrue(result.matched)
            self.assertFalse(self.compare("图片", {**params, "反向判断":True}).matched)

    def test_transparent_template_and_draft_share_pixels(self):
        image = self.sample.crop(self.box)
        image.setPixel(0, 0, 0)
        path = Path(self.item["saved_path"])
        self.assertTrue(image.save(str(path)))
        params = {"识别范围":self.region, "图片列表":[self.item], "原图精确匹配":True}
        saved = self.compare("图片", params)
        draft = run_probe(self.probe, self.sample, "图片", params, {0:(image,90)})
        self.assertEqual(draft["hit_rect"], saved.details["box"])
        self.assertAlmostEqual(draft["best_hit"]["score"], saved.details["score"])

    def test_invalid_template_response_never_matches(self):
        from mainapp.worker.shibiecesi import image_test
        params = {"识别范围":self.region, "图片列表":[self.item], "反向判断":True}
        for response in (None, {"hits":[{}]}, {"hits":[], "error":"private image data"}):
            with patch.object(image_test, "_match_templates", return_value=response):
                with self.assertRaises(Unavailable) as error:
                    self.execute("图片", params)
                for run in self.probes("图片", params):
                    with self.assertRaises(ValueError) as probe_error:
                        run()
                    self.assertEqual(str(probe_error.exception), str(error.exception))
                    self.assertNotIn("private", str(probe_error.exception))

    def test_real_image_miss_reverses(self):
        params = {"识别范围":"70,45,80,60", "图片列表":[self.item], "原图精确匹配":True, "反向判断":True}
        self.assertTrue(self.execute("图片", params).matched)
        for run in self.probes("图片", params):
            result = run()
            self.assertFalse(result["raw_match"])
            self.assertTrue(result["matched"])
            self.assertIsNone(result["hit_rect"])

    def test_live_and_offline_ocr_fallback(self):
        self.engine.side_effect = lambda img, **opts: (SimpleNamespace(txts=[]) if opts
                                                      else SimpleNamespace(txts=["re", "ady"]))
        params = {"识别范围":self.region, "匹配文本":"re\nady", "反向判断":"false"}
        self.assertTrue(self.compare("OCR", params).matched)
        self.engine.side_effect = lambda *a, **k: SimpleNamespace(txts=None)
        self.assertFalse(self.compare("OCR", params).matched)

    def test_failure_cannot_be_inverted_or_leak_ocr_input(self):
        self.engine.side_effect = RuntimeError("private OCR data")
        params = {"识别范围":self.region, "反向判断":True}
        with self.assertRaises(Unavailable) as error:
            self.execute("OCR", params)
        for run in self.probes("OCR", params):
            with self.assertRaises(ValueError) as probe_error:
                run()
            self.assertEqual(str(probe_error.exception), str(error.exception))
            self.assertNotIn("private", str(probe_error.exception))

    def test_legacy_color_and_unavailable_pixels(self):
        params = {"识别坐标":"201,116", "色值":self.frame.rgb(201,116)}
        self.assertTrue(self.compare("颜色", params).matched)
        self.assertFalse(self.compare("颜色", {**params, "反向判断":"true"}).matched)
        invalid = {**params, "色值":"invalid", "反向判断":True}
        with self.assertRaises(Unavailable):
            self.execute("颜色", invalid)
        for run in self.probes("颜色", invalid):
            with self.assertRaisesRegex(ValueError, "颜色"):
                run()

    def test_offline_color_isolated_from_active_session(self):
        caller = SimpleNamespace(session=SimpleNamespace(framehub=object()))
        key = telemetry.active.set(caller)
        try:
            with patch.object(shared, "region", side_effect=AssertionError("attempted live capture")):
                for run in self.probes("颜色", {"坐标":"111,67", "颜色":self.frame.rgb(111,67)}):
                    self.assertTrue(run()["matched"])
                    self.assertIs(telemetry.active.get(), caller)
        finally:
            telemetry.active.reset(key)

    def test_invalid_sample_never_padded_or_rescaled(self):
        with self.assertRaisesRegex(ValueError, "尺寸"):
            frames.Frame(self.frame.image, [0,0,239,130], "invalid")
        self.assertEqual(self.sample.crop(self.box), self.frame.crop(self.box))
        with self.assertRaises(ValueError):
            self.sample.crop([49,40,5,2])


if __name__ == "__main__":
    unittest.main()
