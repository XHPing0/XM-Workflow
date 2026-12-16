"""Exercise input failures with isolated drivers, fake windows and no OS input."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from threading import Barrier
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (Path(sys.executable).resolve().parent if os.environ.get("XM_UI_TEST_INSTALLED") == "1"
          else ROOT / "XM源码")
sys.path.insert(0, str(SOURCE))
from mainapp.script_engine.cancellation import CancelledError
from mainapp.script_engine.services import input_actions as actions

assert Path(actions.__file__).resolve().is_relative_to(SOURCE)
FG, BG, MODE = "前台模式", "后台模式", "普通键鼠"
SID, HWND = "fixture", 724
TARGET = actions.PointValue(actions.CoordinateSpace.SCREEN, 155, 239)
CLIENT = actions.PointValue(actions.CoordinateSpace.CLIENT, 45, 72)


class InputSafety(unittest.TestCase):
    def setUp(self):
        self.service = actions.InputActionService()
        self.events = []
        self.env = actions.RuntimeEnvironment("fixture", "", session_id=SID,
            event_sink=lambda kind, details: self.events.append((kind, details)))
        self.key = Mock(return_value=True)
        self.button = Mock(return_value=True)
        self.move = Mock(return_value=True)
        keyboard = SimpleNamespace(_send_key_foreground_inject=self.key, _send_key_background=self.key,
                                   release_all_driver_keys=Mock())
        mouse = SimpleNamespace(_send_mouse_button_background=self.button, _send_mouse_button_foreground_inject=self.button,
                                _send_mouse_movemove_background=self.move,
                                release_all_driver_buttons=Mock())
        self.enterContext(patch.dict(sys.modules, {
            "mainapp.worker.shibiecesi.keyboard_test": keyboard,
            "mainapp.worker.shibiecesi.mouse_test": mouse,
        }))
        self.win = self.enterContext(patch.object(actions, "ctypes", Mock(ArgumentError=ValueError)))
        self.enterContext(patch.object(actions.RuntimeEnvironment, "bound_hwnd", return_value=HWND))
        self.enterContext(patch.object(actions, "_x019c", return_value=keyboard))
        self.enterContext(patch.object(actions, "_import_mouse", return_value=mouse))
        self.enterContext(patch.object(actions, "_is_key_down", return_value=False))
        self.sleep = self.enterContext(patch.object(actions, "interruptible_sleep"))
        self.convert = self.enterContext(patch.object(self.service, "_screen_to_client", return_value=CLIENT))
        self.verify = self.enterContext(patch.object(self.service, "_verify_key_pressed"))
        self.enterContext(patch.object(self.service, "_sync_background_modifier_state"))
        self.enterContext(patch.object(self.service, "_mouse_move_to"))
        self.enterContext(patch.object(self.service, "_wait_cursor_arrival", return_value=True))
        self.enterContext(patch.object(self.service, "_ensure_click_window_active", return_value=True))

    def press(self, keys=(65,), mode=FG, hold=False):
        self.service._do_press_release(list(keys), input_mode=mode, inject_mode=MODE,
                                       env=self.env, duration_ms=0, token=None, hold_until_release=hold)

    def click(self, operation="单击", delay=20, mods=None):
        self.service._mouse_button_action(button="左键", exec_mode=operation, duration_ms=delay, target=TARGET,
                                         input_mode=BG, inject_mode=MODE, env=self.env, token=None, mods=mods)

    @property
    def pending(self):
        return [item.value for item in self.service.ledger.snapshot_keys(SID)]

    def test_release_false_keeps_only_failed_key_for_cleanup(self):
        self.key.side_effect = [True, True, False, True, True]
        with self.assertRaisesRegex(actions.NodeExecutionError, "按键释放"):
            self.press((65, 66))
        self.assertEqual([c.args[0] for c in self.key.call_args_list], [65, 66, 66, 65])
        self.assertEqual(self.pending, [66])
        self.service.release_session_inputs(SID)
        self.key.assert_called_with(66, False, MODE)
        self.assertFalse(self.pending)

    def test_background_release_exception_is_sanitized(self):
        self.key.side_effect = [True, OSError("private-input")]
        with self.assertRaisesRegex(actions.NodeExecutionError, "按键释放") as error:
            self.press(mode=BG)
        self.assertNotIn("private-input", str(error.exception) + repr(self.events))
        self.assertEqual(self.pending, [65])

    def test_cancel_is_not_replaced_by_cleanup_failure(self):
        self.key.side_effect = [True, False]
        self.sleep.side_effect = CancelledError("stop")
        with self.assertRaises(CancelledError):
            self.press()
        self.assertEqual(self.pending, [65])
        self.assertIn("按键释放", repr(self.events))

    def test_failed_press_in_hold_rolls_back_partial_chord(self):
        self.key.side_effect = [True, False, True]
        with self.assertRaises(actions.NodeExecutionError):
            self.press((65, 66), hold=True)
        self.key.assert_called_with(65, False, MODE)
        self.assertFalse(self.pending)

    def test_verification_failure_preserves_original_exception_and_ledger(self):
        failure = actions.NodeExecutionError("verification")
        self.verify.side_effect = failure
        self.key.side_effect = [True, False]
        with self.assertRaises(actions.NodeExecutionError) as err:
            self.press(hold=True)
        self.assertIs(err.exception, failure)
        self.assertEqual(self.pending, [65])
        self.key.assert_called_with(65, False, MODE)

    def test_hold_and_explicit_release(self):
        self.press(hold=True)
        self.assertEqual(self.key.call_count, 1)
        self.assertEqual(self.pending, [65])
        self.service._do_release([65], input_mode=FG, inject_mode=MODE, env=self.env)
        self.assertFalse(self.pending)

    def test_explicit_release_finishes_other_keys_on_failure(self):
        self.press((65, 66), hold=True)
        self.key.side_effect = [False, True]
        with self.assertRaisesRegex(actions.NodeExecutionError, "按键释放"):
            self.service._do_release([65, 66], input_mode=FG, inject_mode=MODE, env=self.env)
        self.assertEqual(self.pending, [66])

    def test_bad_coordinates_prevent_background_down(self):
        self.convert.side_effect = OSError("private-title")
        with self.assertRaisesRegex(actions.NodeExecutionError, "坐标转换") as err:
            self.click()
        self.button.assert_not_called()
        self.assertNotIn("private-title", str(err.exception) + repr(self.events))

    def test_valid_origin_and_double_click(self):
        self.convert.return_value = actions.PointValue(actions.CoordinateSpace.CLIENT, 0, 0)
        self.click("双击")
        self.assertEqual([c.args[2:5] for c in self.button.call_args_list],
                         [(True, 0, 0), (False, 0, 0)] * 2)
        self.assertFalse(self.service.ledger.snapshot_buttons(SID))

    def test_conversion_failure_on_up_still_releases(self):
        self.convert.side_effect = [CLIENT, OSError("window changed")]
        self.click()
        self.assertEqual([c.args[2:5] for c in self.button.call_args_list],
                         [(True, 45, 72), (False, 45, 72)])
        self.assertFalse(self.service.ledger.snapshot_buttons(SID))

    def test_cancel_during_click_releases_button(self):
        self.sleep.side_effect = CancelledError("stop")
        with self.assertRaises(CancelledError):
            self.click()
        self.assertEqual([c.args[2] for c in self.button.call_args_list], [True, False])
        self.assertFalse(self.service.ledger.snapshot_buttons(SID))

    def test_failed_mouse_up_preserves_stop_and_ledger(self):
        self.sleep.side_effect = CancelledError("stop")
        self.button.side_effect = [True, OSError("private-title"), True]
        with self.assertRaises(CancelledError):
            self.click("按住")
        self.assertEqual(len(self.service.ledger.snapshot_buttons(SID)), 1)
        self.service.release_session_inputs(SID)
        self.assertFalse(self.service.ledger.snapshot_buttons(SID))
        self.assertNotIn("private-title", repr(self.events))

    def test_modifier_release_failure_is_reported(self):
        self.key.side_effect = [True, False]
        with self.assertRaisesRegex(actions.NodeExecutionError, "按键释放"):
            self.click(mods=["ALT"])
        self.assertEqual(self.pending, [0xA4])

    def test_session_cleanup_failure_can_be_retried(self):
        self.press(hold=True)
        self.click("按住", 0)
        self.key.side_effect = [False, True]
        self.button.side_effect = [OSError("private-title"), True]
        self.service.release_session_inputs(SID)
        self.assertEqual(self.key.call_count, 3)
        self.assertEqual([c.args[2:5] for c in self.button.call_args_list],
                         [(True, 45, 72), (False, 45, 72), (False, 45, 72)])
        self.assertFalse(self.service.ledger.known_sessions())

    def test_permanent_cleanup_failure_bounded_and_sanitized(self):
        self.press(hold=True)
        self.click("按住", 0)
        self.key.side_effect = self.button.side_effect = OSError("private-driver-error")
        with self.assertLogs(actions.__name__, "WARNING") as events:
            self.service.release_session_inputs(SID)
        self.assertNotIn("private-driver-error", repr(events.output))
        self.service.release_session_inputs(SID)
        self.assertEqual((self.key.call_count, self.button.call_count), (3, 3))
        self.assertFalse(self.service.ledger.known_sessions())
        self.assertFalse(self.service._mouse_pressed)

    def test_final_release_failure_reaches_journal_without_raw_driver_text(self):
        from mainapp.script_engine.services.facade import DefaultRuntimeServices
        from mainapp.script_engine.session import ScriptSession
        from threading import Lock
        from unittest.mock import Mock
        from types import SimpleNamespace
        self.press(hold=True)
        self.key.side_effect = OSError("private-driver-error")
        session = SimpleNamespace(session_id=SID, _lock=Lock(), _emit=Mock(), _failure=None)
        backend = DefaultRuntimeServices(input_actions=self.service)
        with self.assertLogs(actions.__name__, "WARNING"):
            ScriptSession._release_owned(session, backend)
        ScriptSession._release_owned(session, backend)
        session._emit.assert_called_once()
        args, kw = session._emit.call_args
        self.assertEqual(args, ("diagnostic.release",))
        self.assertEqual(kw["details"]["code"], "XM_RELEASE")
        self.assertNotIn("private-driver-error", str(kw))

    def test_session_cleanup_defers_shared_inputs_to_last_owner(self):
        self.press(hold=True)
        self.click("按住", 0)
        ledger = self.service.ledger
        ledger.record_key("other", 65, FG, 0, MODE)
        ledger.record_button("other", "左键", BG, HWND, MODE)
        ledger.record_key("other", 66, FG, 0, MODE)
        self.key.reset_mock()
        self.button.reset_mock()
        self.service.release_session_inputs(SID)
        self.key.assert_not_called()
        self.button.assert_not_called()
        self.assertEqual(ledger.known_sessions(), ("other",))
        self.service.release_session_inputs("other")
        self.assertEqual(self.key.call_count, 2)
        self.button.assert_called_once()
        self.assertFalse(ledger.known_sessions())

    def test_modifier_down_failure_undoes_partial_hold_without_click(self):
        self.key.side_effect = [True, False, True]
        with self.assertRaisesRegex(actions.NodeExecutionError, "修饰键按下"):
            self.click(mods=["CTRL"])
        self.button.assert_not_called()
        self.assertFalse(self.pending)

    def test_activation_failure_does_not_send_extra_click(self):
        self.service._ensure_click_window_active.return_value = False
        with self.assertRaisesRegex(actions.NodeExecutionError, "激活失败"):
            self.service._mouse_button_action(button="左键", exec_mode="单击", duration_ms=0, target=TARGET,
                                              input_mode=FG, inject_mode=MODE, env=self.env, token=None)
        self.button.assert_not_called()

    def test_repeat_hold_tracks_only_one_release(self):
        self.press(hold=True)
        self.press(hold=True)
        self.service._do_release([65], input_mode=FG, inject_mode=MODE, env=self.env)
        self.service.release_session_inputs(SID)
        self.assertEqual([c.args[1] for c in self.key.call_args_list], [True, True, False])
        self.assertFalse(self.service.ledger.known_sessions())

    def test_failed_smooth_conversion_never_uses_screen_as_client(self):
        self.convert.side_effect = [CLIENT, actions.NodeExecutionError("坐标转换失败")]
        with self.assertRaisesRegex(actions.NodeExecutionError, "坐标转换"):
            actions.InputActionService._mouse_move_to(self.service, TARGET, input_mode=BG, inject_mode=MODE,
                                                       mode="平滑", env=self.env, token=None)
        self.move.assert_not_called()

    def test_pan_cursor_failure_never_starts_drag(self):
        self.win.windll.user32.GetCursorPos.return_value = False
        with self.assertRaisesRegex(actions.NodeExecutionError, "鼠标位置"):
            self.service._mouse_pan("水平平移", "平滑", 8, 60, input_mode=BG, inject_mode=MODE,
                                    env=self.env, token=None, hold_left=True)
        self.move.assert_not_called()
        self.button.assert_not_called()

    def test_concurrent_stop_claims_each_hold_once(self):
        self.press(hold=True)
        self.click("按住", 0)
        gate = Barrier(2, timeout=5)

        def stop():
            gate.wait()
            self.service.release_session_inputs(SID)

        with ThreadPoolExecutor(max_workers=2) as pool:
            stops = [pool.submit(stop) for _ in range(2)]
            for pending in stops:
                pending.result(timeout=6)
        self.assertEqual((self.key.call_count, self.button.call_count), (2, 2))
        self.assertFalse(self.service.ledger.known_sessions())


if __name__ == "__main__":
    unittest.main()
