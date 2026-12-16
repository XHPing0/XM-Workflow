"""Isolated recognition faults. No desktop capture, input, user assets or downloaded models."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

BASE = Path(__file__).resolve().parents[1]
os.environ["QT_QPA_PLATFORM"] = "offscreen"
BUNDLED = os.environ.get("XM_UI_TEST_INSTALLED") == "1"
sys.path.insert(0, str(Path(sys.executable).parent if BUNDLED else BASE / "XM源码"))

from PySide6.QtCore import QRect
from PySide6.QtGui import QImage
from mainapp.script_engine import telemetry
from mainapp.script_engine.cancellation import CancelledError
from mainapp.script_engine.services import recognition as native, shared
from mainapp.script_engine.services.capture import WindowCapture
from mainapp.script_engine.services.facade import DefaultRuntimeServices
from mainapp.worker.capture import wgc_capture
from mainapp.xm_control import targets


def image(width=6, height=4):
    result = QImage(width, height, QImage.Format_RGB32)
    result.fill(0xFF123456)
    return result


class VisionSafety(unittest.TestCase):
    def setUp(self):
        self.frame = image()
        self.capture = Mock(spec=WindowCapture)
        self.capture.capture_screen_region.return_value = self.frame
        self.capture.capture_window_client.return_value = self.frame
        self.capture.get_client_rect_screen.return_value = QRect(15, 10, 6, 4)
        self.svc = native.RecognitionService(capture=self.capture)
        self.env = native.RuntimeEnvironment("test", "")
        self.packet = native.ParameterPacket.empty()
        self.params = {"识别范围": "0,0,6,4", "识别文本": "ready", "反向判断": True}
        self.engine = Mock()
        self.svc._acquire_ocr_engine = Mock(return_value=self.engine)
        self.warning = self.enterContext(patch.object(telemetry, "fallback", create=True))
        self.enabled = self.enterContext(patch.object(shared, "enabled", return_value=False))
        self.region = self.enterContext(patch.object(shared, "region", return_value=self.frame))
        self.enterContext(patch.object(native, "_x5a5b"))  # Never activate a window.
        self.bounds = self.enterContext(patch.object(native, "_xa53d", return_value=(15, 10, 6, 4)))
        self.enterContext(patch.object(native, "_x31cb", return_value=None))
        self.matcher = Mock(return_value={"hits": []})
        self.image_test = SimpleNamespace(_match_templates=self.matcher,
                                          _grab_region_image=Mock(return_value=self.frame))
        self.enterContext(patch.object(native, "_xa17a", return_value=self.image_test))
        self.templates = self.enterContext(patch.object(native, "_x2d38", return_value=([{}], [], False)))
        self.fast = self.enterContext(patch.object(wgc_capture, "capture_client_region", return_value=None))

    def ocr(self):
        return self.svc._recognize_ocr(self.params, self.env, None, self.packet)

    def test_ocr_engine_or_frame_unavailable(self):
        for sharing in (False, True):
            self.enabled.return_value = sharing
            self.svc._acquire_ocr_engine.return_value = None
            with self.assertRaises(shared.Unavailable):
                self.ocr()
            self.svc._acquire_ocr_engine.return_value = self.engine
            self.region.return_value = self.capture.capture_screen_region.return_value = QImage()
            with self.assertRaises(shared.Unavailable):
                self.ocr()
        self.engine.assert_not_called()

    def test_ocr_cannot_reverse_failed_inference(self):
        for sharing in (False, True):
            self.enabled.return_value = sharing
            for error in (RuntimeError("private-message"), None, object()):
                with self.subTest(sharing=sharing, error=type(error)):
                    self.engine.side_effect = [error, error]
                    with self.assertRaisesRegex(shared.Unavailable, "OCR") as caught:
                        self.ocr()
                    self.assertNotIn("private-message", str(caught.exception))
        self.warning.assert_not_called()

    def test_ocr_empty_text_is_a_real_negative(self):
        self.engine.return_value = SimpleNamespace(txts=[])
        result = self.ocr()
        self.assertTrue(result.matched)
        self.assertFalse(result.details["raw_match"])
        self.warning.assert_not_called()

    def test_ocr_recovers_with_detector(self):
        self.engine.side_effect = [RuntimeError("private-message"), SimpleNamespace(txts=["ready"])]
        self.assertFalse(self.ocr().matched)
        self.warning.assert_called_once_with("ocr", "recognize", "detect")

    def test_cancelled_inference_is_not_retried(self):
        self.engine.side_effect = CancelledError()
        with self.assertRaises(CancelledError):
            self.ocr()
        self.engine.assert_called_once()
        self.warning.assert_not_called()

    def test_ocr_missing_pixels_never_reaches_model(self):
        with patch.object(native, "_local_qimage_to_bgr", return_value=None):
            with self.assertRaisesRegex(shared.Unavailable, "OCR"):
                self.ocr()
        self.engine.assert_not_called()

    def test_bound_color_propagates_client_coordinates(self):
        self.capture.capture_screen_region.return_value = image(1, 1)
        with patch.object(native.RuntimeEnvironment, "bound_hwnd", return_value=47):
            result = self.svc._recognize_color({"坐标":"2,1", "颜色":"#123456"}, self.env, None, self.packet)
        self.assertTrue(result.matched)
        self.capture.capture_screen_region.assert_called_once_with(17, 11, 1, 1)
        point = result.packet.fields["matched_point"]
        self.assertEqual((point.space, point.x, point.y), (native.CoordinateSpace.CLIENT, 2, 1))

    def test_lost_client_origin_stops_capture(self):
        self.bounds.return_value = self.capture.get_client_rect_screen.return_value = None
        with patch.object(native.RuntimeEnvironment, "bound_hwnd", return_value=47):
            with self.assertRaises(shared.Unavailable):
                self.ocr()
        self.capture.capture_screen_region.assert_not_called()

    def test_background_old_screen_rect_uses_normalized_client_offset(self):
        params = {**self.params, "识图模式":"后台模式", "识别范围":"17,11,2,2", "识别范围坐标系":"屏幕"}
        self.fast.return_value = image(2,2)
        with patch.object(native.RuntimeEnvironment, "bound_hwnd", return_value=47):
            outcome = self.svc._recognize_image(params, self.env, None, self.packet)
        self.assertTrue(outcome.matched)
        self.fast.assert_called_once_with(47,2,1,2,2)
        self.capture.capture_screen_region.assert_not_called()

    def test_color_point_without_pixel_is_not_a_miss(self):
        self.capture.capture_screen_region.return_value = None
        with self.assertRaises(shared.Unavailable):
            self.svc._recognize_color({"坐标": "1,1", "颜色": "#111111", "反向判断": True},
                                      self.env, None, self.packet)

    def test_color_invalid_config_does_not_trigger_reverse(self):
        for invalid in ({"颜色":"invalid"}, {"识别范围":"bad"}):
            with self.subTest(invalid=invalid), self.assertRaises(shared.Unavailable):
                self.svc._recognize_color({"坐标":"1,1", "颜色":"#123456", "反向判断":True, **invalid},
                                          self.env, None, self.packet)

    def test_color_range_without_frame_is_not_a_miss(self):
        self.capture.capture_screen_region.return_value = QImage()
        with self.assertRaises(shared.Unavailable):
            self.svc._recognize_color({**self.params, "颜色":"#111111"}, self.env, None, self.packet)

    def test_never_substitute_desktop_for_lost_background(self):
        self.capture.capture_window_client.return_value = None
        rect = native.to_rect(15,10,6,4)
        with self.assertRaises(shared.Unavailable):
            self.svc._ocr_invoke(rect,"后台模式",47,0,0,6,4,None)
        with self.assertRaises(shared.Unavailable):
            self.svc._capture_region_image("后台模式",47,0,0,6,4,rect)
        with self.assertRaises(shared.Unavailable):
            native._grab_pixel_color(1,1,rec_mode="后台模式",hwnd=47,capture=self.capture)
        self.capture.capture_screen_region.assert_not_called()
        self.image_test._grab_region_image.assert_not_called()

    def test_client_fallback_is_strict_and_records_success_only(self):
        rect = native.to_rect(16,11,3,2)
        self.fast.return_value = self.frame  # Driver ignored ROI, cannot use directly.
        actual = self.svc._capture_region_image("后台模式",47,1,1,3,2,rect)
        self.assertEqual(actual, self.frame.copy(1,1,3,2))
        self.warning.assert_called_once_with("capture", "region", "client")
        self.warning.reset_mock()
        self.fast.return_value = None
        with self.assertRaises(shared.Unavailable):
            self.svc._capture_region_image("后台模式",47,5,3,3,2,rect)
        self.warning.assert_not_called()

    def test_fallback_wgc_to_print_and_total_failure(self):
        with patch.object(targets, "_same_window", return_value={"dpi":96, "client_rect":[0,0,6,4]}), \
                patch.object(targets.ct.windll.user32, "IsHungAppWindow", return_value=0), \
                patch.object(targets, "_wgc", side_effect=OSError("private-message")), \
                patch.object(targets, "_print_client", return_value=self.frame) as backup:
            item = {"hwnd": 47}
            self.assertEqual(targets.grab(item,[6,4],96,preferred="WGC"),(self.frame,"PrintWindow"))
            self.warning.assert_called_once_with("capture","WGC","PrintWindow")
            self.warning.reset_mock()
            backup.return_value = QImage()
            with self.assertRaisesRegex(ValueError, "WGC.*PrintWindow") as caught:
                targets.grab(item,[6,4],96,preferred="WGC")
            self.assertNotIn("private-message", str(caught.exception))
            self.warning.assert_not_called()

    def test_window_capture_preserves_freshness_and_checks_geometry(self):
        cap = WindowCapture()
        first = QRect(15, 10, 6, 4)
        moved = first.translated(10, 0)
        with patch.object(cap, "get_client_rect_screen", side_effect=[first, first, first, moved, first]), \
                patch.object(targets.ct.windll.user32, "IsHungAppWindow", return_value=0), \
                patch.object(targets, "_off_monitor", return_value=False), \
                patch.object(targets, "_wgc", side_effect=[self.frame, None, None]) as fresh, \
                patch.object(targets, "_print_client", side_effect=[self.frame, None]):
            self.assertEqual(cap.capture_window_client(47), self.frame)
            with self.assertRaisesRegex(shared.Unavailable, "移动"):
                cap.capture_window_client(47)
            with self.assertRaisesRegex(shared.Unavailable, "采集失败"):
                cap.capture_window_client(47)
            self.assertEqual(fresh.call_count, 3)
            self.warning.assert_not_called()

    def test_window_capture_records_gdi_recovery(self):
        cap = WindowCapture()
        with patch.object(wgc_capture, "capture_window", side_effect=OSError("private-message")), \
                patch.object(wgc_capture, "_capture_via_gdi_window", return_value=self.frame) as gdi:
            self.assertEqual(cap.capture_window(47), self.frame)
            self.warning.assert_called_once_with("capture", "WGC", "GDI")
            gdi.return_value = None
            with self.assertRaisesRegex(shared.Unavailable, "WGC.*GDI") as failed:
                cap.capture_window(47)
            self.assertNotIn("private-message", str(failed.exception))
            self.assertEqual(self.warning.call_count, 1)

    def test_image_error_and_invalid_return_cannot_be_reversed(self):
        self.enabled.return_value = True
        for invalid in (None, {}, {"error":"private-message"}, {"hits":None}):
            self.matcher.return_value = invalid
            with self.subTest(invalid=invalid):
                with self.assertRaises(shared.Unavailable) as caught:
                    self.svc._recognize_image(self.params,self.env,None,self.packet)
                self.assertNotIn("private-message", str(caught.exception))
        self.matcher.return_value = {"hits":[]}
        self.assertTrue(self.svc._recognize_image(self.params,self.env,None,self.packet).matched)

    def test_failed_detector_not_inverted(self):
        self.matcher.return_value = {"error":"private-message"}
        with self.assertRaises(shared.Unavailable):
            self.svc._image_cond_ok(self.params,self.frame,self.env)
        with patch.object(native, "_yolo_match_region", return_value={"error":"bad model"}):
            with self.assertRaises(shared.Unavailable):
                self.svc._yolo_frame_cond_ok({**self.params,"YOLO模型":"test"},self.frame,self.env)

    def test_capture_error_before_a_frame_cannot_drive_a_branch(self):
        runtime = DefaultRuntimeServices(recognition=self.svc)
        with self.assertRaises(shared.Unavailable):
            runtime.recognize("OCR", {}, self.env, None)
        member = SimpleNamespace(role="member", frame=None)
        outcome = native.RecognitionOutcome(False,self.packet,{"error":"no_frame"})
        key = telemetry.active.set(member)
        try:
            self.assertTrue(shared.evidence(outcome).details["error"])
        finally:
            telemetry.active.reset(key)


if __name__ == "__main__":
    unittest.main()
