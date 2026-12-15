"""Unit boundaries + optional real Windows app/stdio/portable integration, no device input."""
import asyncio
from base64 import b64decode
from contextlib import contextmanager
from pathlib import Path
from secrets import token_hex
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from PySide6.QtGui import QColor, QImage

from xm_mcp import vision_tools as tools, workflow
from xm_mcp.test_live import flag, window
from xm_mcp.test_stdio import ROOT, library_session
from mainapp.xm_control import frames, targets
from mainapp.xm_control.demonstration import Gesture


def graph(kind, params):
    return {"nodes": [{"id": 1, "type": "启停", "params": {"启停控制": "直接启动"}},
                      {"id": 2, "type": kind, "params": params}],
            "edges": [{"from": {"node": 1, "port": "启动"}, "to": {"node": 2, "port": "入口"}}]}


class GuardTests(unittest.TestCase):
    def test_frame_coordinates_and_expiry(self):
        data = QImage(70, 35, QImage.Format_RGB32)
        data.fill(QColor("#fe3412"))
        frame = frames.Frame(data, [50, 40, 70, 35], "test")
        self.assertEqual(frame.rgb(119, 74), "#FE3412")
        for bad in ([50, 40, 0, 1], [49, 40, 2, 2], [119, 74, 2, 2], [50, 40, 1, False], [-1, 0, 3, 1]):
            with self.assertRaisesRegex(ValueError, "客户区"):
                frame.crop(bad)
        cache = frames.FrameCache()
        cache.add(frame)
        with patch("time.monotonic", return_value=frame.created + frames.LIFETIME + 1):
            with self.assertRaisesRegex(ValueError, "过期"):
                cache.get(frame.frame_id)
        for _ in range(15):
            cache.add(frames.Frame(data, frame.rect, "test"))
        self.assertEqual(len(cache.frames), 12)
        large = QImage(2000, 1000, QImage.Format_RGB32)
        large.fill(QColor("navy"))
        result = frames.preview(large, [120, 80, 2000, 1000])
        self.assertEqual(result["preview_size"], [1440, 720])
        self.assertEqual(result["client_px_per_preview_px"], [2000 / 1440, 1000 / 720])
        self.assertTrue(result["preview_scaled"])
        self.assertEqual(result["source_size"],[2000,1000])

    def test_template_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = QImage(20, 20, QImage.Format_RGB32)
            image.fill(QColor("red"))
            f = frames.Frame(image, [0, 0, 20, 20], "test")
            for name in ("../bad", "CON", "C:foo", "长" * 49, "bad.png"):
                with self.assertRaises(ValueError):
                    frames.crop_template(f, f.rect, name)
            for path in (root.parent / "other.png", root / "other.jpg", root / "a/图片存储/../../x.png",
                         root / ".xm-assets/secret.ini", root / "a/图片存储/no.png:secret.png"):
                with self.assertRaises(ValueError):
                    frames.safe_template(root, str(path))
            fake = {"name": "测试", "threshold": 90, "sha256": "a" * 64}
            folder = root / ".xm-assets"
            folder.mkdir()
            existing = folder / ("测试_" + "a" * 16 + ".png")
            existing.write_bytes(b"hello")
            with self.assertRaisesRegex(ValueError, "拒绝覆盖"):
                frames.save_template(root, fake, b"bad")
            self.assertEqual(existing.read_bytes(), b"hello")

    def test_reject_unknown_and_expired_windows(self):
        target = targets.Targets()
        with self.assertRaises(ValueError):
            target.bind("arbitrary")
        target.options["off"] = {"hwnd": 1}
        target.listed_at = time.monotonic() - 130
        with self.assertRaises(ValueError):
            target.bind("off")
        with self.assertRaises(ValueError):
            target.check("off")

    def test_gesture_and_graph(self):
        g = Gesture()
        g.tick(20, [1, 1], ["左键"])
        self.assertIsNone(g.tick(30, [1, 1], []))  # Already held before activation.
        g.tick(40, [1, 1], ["左键"])
        g.tick(55, None, [])
        self.assertIsNone(g.tick(100, [10, 14], []))
        g.tick(120, [10, 14], ["左键"])
        g.tick(185, [30, 40], ["左键"])
        drag = g.tick(230, [40, 50], [])
        self.assertEqual(drag["end_point"], [40, 50])
        spec = tools.demonstration_graph([drag, {"key": "F6", "start": 340, "end": 340}], {})
        compiled, _ = workflow.prepare("拖动测试", spec)
        self.assertEqual([n["params"].get("执行方式") for n in compiled["nodes"] if n["type"] == "鼠标"],
                         ["按住", "移动", "移动", "松开"])
        self.assertEqual(compiled["nodes"][-1]["params"]["按键"], "F6")
        with self.assertRaises(ValueError):
            tools.demonstration_graph([], {})

    def test_observation_failure_does_not_retry(self):
        from unittest.mock import Mock
        doc = Mock(graph=graph("延迟", {"时长": 35}))
        with (patch.object(workflow, "library", return_value=Path()),
              patch.object(tools.documents, "read", return_value=doc),
              patch.object(tools, "_job", side_effect=[{"png": "AA=="}, ValueError("目标已关闭")]),
              patch.object(tools.debug_tools, "_live", return_value={"state": "COMPLETED"}) as execute):
            result = tools.xm_run_observed("测试", "1", "target", settle_ms=0).structuredContent
            self.assertIn("目标已关闭", result["error"])
            self.assertFalse(result["compared"])
            self.assertEqual(execute.call_count, 1)


@contextmanager
def target_window(folder):
    title = "XM-vision-" + token_hex(12)
    process = subprocess.Popen([sys.executable, "-B", "-X", "utf8", str(ROOT / "xm_mcp/target_fixture.py"),
                                str(folder), title], cwd=folder)
    try:
        deadline = time.monotonic() + 10
        while not (folder / "target_ready").exists():
            if process.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("测试目标窗口未就绪。")
            time.sleep(.03)
        yield title
    finally:
        (folder / "quit_target").touch()
        try:
            process.wait(6)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(5)
            raise
        if process.returncode:
            raise RuntimeError(f"测试目标异常退出 {process.returncode}")


@unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"), "需要在已构建的便携版上运行")
class WindowTests(unittest.IsolatedAsyncioTestCase):
    async def test_observe_recognize_tune_and_build(self):
        with window() as (folder, root), target_window(folder) as title:
            async with library_session(root) as client:
                async def call(tool, *, error="", images=0, evidence="", **kwargs):
                    reply = await client.call_tool("xm_" + tool, kwargs)
                    if error:
                        self.assertTrue(reply.isError, tool)
                        self.assertIn(error, reply.content[0].text)
                        if tool=="node_benchmark":
                            self.assertTrue({"code","message","retryable","next_action"}<=reply.structuredContent.keys())
                        return
                    self.assertFalse(reply.isError, str(reply.content[0])[:500])
                    self.assertEqual(len(reply.content), images + 1)
                    for index, picture in enumerate(reply.content[1:], 1):
                        self.assertEqual(picture.mimeType, "image/png")
                        self.assertFalse(QImage.fromData(b64decode(picture.data)).isNull())
                        if evidence and os.environ.get("XM_TEST_EVIDENCE"):
                            output = Path(os.environ["XM_TEST_EVIDENCE"])
                            output.mkdir(parents=True, exist_ok=True)
                            (output / f"{evidence}-{index}.png").write_bytes(b64decode(picture.data))
                    self.assertIsNotNone(reply.structuredContent)
                    return reply.structuredContent

                status = await call("editor_status")
                self.assertFalse(status["vision"]["enabled"])
                await call("list_windows", query=title, error="观察")
                await flag(folder, "observe")
                windows = (await call("list_windows", query=title))["windows"]
                self.assertEqual([w["title"] for w in windows], [title])
                await call("bind_window", window_id="invalid", error="编号")
                bound = await call("bind_window", window_id=windows[0]["window_id"])
                target = {"target_id": bound["target_id"]}
                await call("capture_window", target_id="stale", error="绑定")
                await call("capture_window", **target, rect=[0, 0, 9999, 9999], error="矩形")
                before = await call("capture_window", **target, images=1)
                self.assertEqual(before["client_size"], windows[0]["client_rect"][2:])
                print("capture", before["source"], before["client_size"], before["dpi"], flush=True)
                frame = {**target, "frame_id": before["frame_id"]}
                self.assertEqual(before["frame_number"], 1)
                fetched = await call("capture_window", **frame, images=1)
                self.assertEqual(fetched["frame_id"], before["frame_id"])
                self.assertTrue(fetched["cache_hit"])
                detail=await call("capture_window",**frame,rect=[110,70,87,53],images=1)
                self.assertEqual(detail["frame_rect"],before["rect"])
                self.assertEqual(detail["frame_id"],before["frame_id"])
                self.assertEqual(detail["rect"],[110,70,87,53])
                self.assertFalse(detail["preview_scaled"])
                self.assertEqual(detail["client_px_per_preview_px"],[1.0,1.0])
                await call("capture_window", **target, frame_id="missing", error="过期")
                sample = await call("sample_colors", **frame, points=[[116, 76], [42, 20]])
                self.assertEqual(sample["colors"], ["#2345BE", "#F4F5F6"])
                multi = await call("test_card", **frame, card_type="颜色", params=sample["params"], images=1)
                self.assertEqual(multi["stream_id"], before["stream_id"])
                self.assertEqual(multi["frame_number"], before["frame_number"])
                self.assertTrue(multi["matched"])
                await call("sample_colors", **frame, points=[[9999, 8]], error="矩形")
                await call("crop_template", **frame, rect=[10, 10, 8, 9], name="纯色", error="纯色")
                crop = {**frame, "rect": [109, 69, 142, 62], "name": "测试按钮"}
                dry = await call("crop_template", **crop, images=1)
                self.assertFalse(dry["saved"])
                self.assertFalse((root / ".xm-assets").exists())
                saved = await call("crop_template", **crop, apply=True, images=1)
                self.assertEqual(saved["sha256"], dry["sha256"])
                self.assertTrue((await call("crop_template", **crop, apply=True, images=1))["reused"])
                template = saved["template"]
                self.assertEqual((await call("list_templates", query="按钮"))["templates"], [template])
                lookup = {**bound["binding"], "识别范围": "15,20,300,120", "图片列表": [template],
                          "识图模式": "后台模式", "识别范围坐标系": "客户区"}
                found = await call("test_card", **frame, card_type="图片", params=lookup, images=1, evidence="match")
                self.assertTrue(found["matched"])
                self.assertEqual(found["point"], [180, 100])
                self.assertEqual(found["hit_rect"], crop["rect"])
                self.assertFalse(found["external_actions_executed"])
                exact={**lookup,"原图精确匹配":True,"图片列表":[{**template,"client_rect":crop["rect"],
                                                       "name":"按钮-100"}]}
                result=await call("test_card",**frame,card_type="图片",params=exact,images=1)
                self.assertTrue(result["matched"] and saved["lossless"])
                self.assertEqual(result["match_mode"],"native_color")
                self.assertEqual(result["best_hit"]["score"],1.)
                self.assertEqual(result["hit_rect"],crop["rect"])
                text = {**bound["binding"], "识别模式": "后台模式", "识别范围": "114,76,121,48",
                        "识别文本": "READY", "正则点击": True}
                ocr = await call("test_card", **frame, card_type="OCR", params=text, images=1, evidence="ocr")
                self.assertEqual(ocr["text"], "READY")
                self.assertTrue(ocr["matched"])
                self.assertFalse(ocr["external_actions_executed"])
                print("probe", found["point"], found["best_hit"]["score"], ocr["text"], ocr["scores"], flush=True)
                # Reuse the same authorized frame; the crop must not change the returned origin.
                profile=bound["capture_default"]
                self.assertEqual(profile["xm_capture"]["size"],before["client_size"])
                profile["xm_capture"]["region"]=[75,46,226,110]
                inherited={"图片列表":[template],"识图模式":"后台模式","窗口来源":"工作流","范围来源":"跟随捕获"}
                spec=graph("图片",inherited)
                spec["settings"]={"capture_default":profile}
                created=await call("create_workflow",name="默认捕获",graph=spec)
                opened=await call("open_workflow",name="默认捕获")
                self.assertEqual(opened["graph"]["settings"]["capture_default"],profile)
                scoped=await call("test_card",**frame,card_type="图片",params=inherited,images=1)
                self.assertEqual(scoped["region"],[75,46,226,110])
                self.assertEqual(scoped["hit_rect"],crop["rect"])
                self.assertFalse(scoped["external_actions_executed"])
                inherited_bench=dict(**target,name="默认捕获",revision=created["revision"],node_id=2,
                                     sample_refs=[before["frame_id"]],warmup=0,iterations=1)
                scoped_bench=await call("node_benchmark",**inherited_bench)
                self.assertEqual(scoped_bench["timings"]["samples"],1)
                await call("node_benchmark",**inherited_bench,overrides={"识别范围":"0,0,430,240"},error="捕获区域")
                excluded=[235,155,180,80]
                outside=graph("图片",inherited)
                outside["settings"]={"capture_default":{**profile,"xm_capture":{**profile["xm_capture"],"region":excluded}}}
                excluded_doc=await call("create_workflow",name="排除目标",graph=outside)
                actual = await call("create_workflow", name="实测模板", graph=graph("图片", lookup))
                self.assertTrue(actual["verified"])
                real = await call("open_workflow", name="实测模板")
                self.assertTrue(real["graph"]["nodes"][1]["params"]["绑定目标窗口"])
                bench = dict(**target, name="实测模板", revision=actual["revision"], node_id=2,
                             sample_refs=[before["frame_id"]])
                result = await call("node_benchmark", **bench, warmup=5, iterations=50,
                                    overrides={"识别范围": "15,20,303,120"})
                self.assertEqual(result["timings"]["samples"], 50)
                self.assertIsNone(result["accuracy"])
                self.assertFalse(result["saved"] or result["external_actions_executed"])
                await call("node_benchmark", **bench, overrides={"正则点击":True}, error="识别字段")
                await call("node_benchmark", **{**bench, "sample_refs":["gone"]}, error="画面")
                self.assertEqual((await call("get_canvas"))["canvas_revision"], real["canvas_revision"])
                self.assertEqual((await call("read_workflow", name="实测模板"))["revision"], actual["revision"])
                await call("run_workflow", name="实测模板", revision=actual["revision"], error="授权")
                # Only the isolated test editor. This graph has a single bound, background
                # image condition. There is no click, activation, input, or system action.
                await flag(folder, "enable_recognition")
                try:
                    native = await call("run_observed", **target, name="实测模板", revision=actual["revision"],
                                        images=3)
                    self.assertEqual(native["report"]["state"], "COMPLETED")
                    self.assertEqual(native["report"]["nodes"]["2"]["hits"], 1, native["report"])
                    for title2,doc,area,hits in (("默认捕获",created,[75,46,226,110],1),("排除目标",excluded_doc,excluded,0)):
                        observed=await call("run_observed",**target,name=title2,revision=doc["revision"],images=3)
                        self.assertEqual(observed["before"]["rect"],area)
                        self.assertEqual(observed["after"]["rect"],area)
                        self.assertEqual(observed["report"]["state"],"COMPLETED",observed["report"])
                        self.assertEqual(observed["report"]["nodes"]["2"]["hits"],hits,observed["report"])
                        print("workflow capture",area,"hits",hits,flush=True)
                finally:
                    await flag(folder, "disable_recognition")
                await flag(folder, "WAIT")
                await asyncio.sleep(.1)
                second = await call("capture_window", **target, images=1)
                different = {"before_id": before["frame_id"], "after_id": second["frame_id"]}
                comparison = await call("compare_frames", **target, **different, images=1)
                self.assertEqual(comparison["before"]["stream_id"], comparison["after"]["stream_id"])
                self.assertLess(comparison["before"]["frame_number"], comparison["after"]["frame_number"])
                self.assertEqual(comparison["change_box"], [110, 70, 140, 60])
                self.assertGreater(comparison["changed_pixels"], 6500)
                self.assertFalse((await call("test_card", **target, frame_id=second["frame_id"],
                                             card_type="图片", params=lookup, images=1))["matched"])
                samples = [{"frame_id": before["frame_id"], "matched": True},
                           {"frame_id": second["frame_id"], "matched": False}]
                for kind, params, values in (("图片", lookup, [88, 95]), ("OCR", text, [1, 3])):
                    tuned = await call("tune_card", **target, card_type=kind, params=params,
                                       samples=samples, candidates=values)
                    self.assertTrue(tuned["passed_on_samples"])
                    self.assertFalse(tuned["recommended_changes"])
                await flag(folder, "TINT")
                third = await call("capture_window", **target, rect=[50, 30, 280, 110], images=1)
                params = {"坐标": "116,76", "颜色": "#2345BE"}
                samples.append({"frame_id": third["frame_id"], "matched": True})
                tune = await call("tune_card", **target, card_type="颜色", params=params,
                                  samples=samples, candidates=[0, 2, 4, 5, 10])
                self.assertTrue(tune["passed_on_samples"])
                self.assertEqual(tune["recommended_changes"]["R容差"], 5)
                print("comparison", comparison["change_box"], "tune", tune["recommended_changes"], flush=True)
                improved = await call("test_card", **target, frame_id=third["frame_id"], card_type="颜色",
                                      params={**params, **tune["recommended_changes"]}, images=1)
                self.assertTrue(improved["matched"])
                initial = await call("create_workflow", name="颜色优化", graph=graph("颜色", {
                    **params, **bound["binding"], "识别模式": "后台模式"}))
                tuning = {**target, "name": initial["name"], "revision": initial["revision"],
                          "node_id": 2, "samples": samples[1:], "candidates": [0, 5, 10]}
                wrong = [{**samples[0], "matched": False}]
                rejected = await call("optimize_node", **tuning, validation=wrong, apply=True)
                self.assertFalse(rejected["saved"])
                self.assertFalse(rejected["can_apply"])
                dry = await call("optimize_node", **tuning, validation=samples[:1])
                self.assertTrue(dry["can_apply"])
                self.assertFalse(dry["saved"])
                updated = await call("optimize_node", **tuning, validation=samples[:1], apply=True)
                self.assertTrue(updated["saved"])
                self.assertEqual(updated["backup_revision"], initial["revision"])
                read = await call("read_workflow", name=initial["name"])
                self.assertEqual(read["graph"]["nodes"][1]["params"]["B容差"], 5)
                await call("optimize_node", **tuning, apply=True, error="版本已变化")
                restored = await call("restore_workflow", name=initial["name"], revision=read["revision"],
                                      backup_revision=initial["revision"], apply=True)
                self.assertEqual(restored["revision"], initial["revision"])
                await call("tune_card", **target, card_type="颜色", params=params, samples=samples[:1], error="标注")
                await call("compare_frames", **target, before_id=before["frame_id"],
                           after_id=third["frame_id"], error="共同区域")
                await call("compare_frames", **target, before_id=before["frame_id"],
                           after_id=third["frame_id"], rect=third["rect"], images=1)
                saved = await call("create_workflow", name="临时观察", graph=graph("延迟", {"时长": 100}))
                observe = {"name": saved["name"], "revision": saved["revision"], **target}
                observed = await call("run_observed", **observe, images=3)
                self.assertTrue(observed["executed"])
                self.assertEqual(observed["report"]["state"], "COMPLETED")
                self.assertEqual(observed["difference"]["changed_pixels"], 0)
                changed = await call("create_workflow", name="临时变化", graph=graph("延迟", {"时长": 250}))
                await flag(folder, "change_during_run")
                observed = await call("run_observed", **target, name=changed["name"],
                                      revision=changed["revision"], images=3, evidence="observed")
                self.assertTrue(observed["executed"])
                self.assertEqual(observed["report"]["state"], "COMPLETED")
                self.assertEqual(observed["difference"]["change_box"], [110, 70, 140, 60])
                await call("run_observed", **{**observe, "revision": "old"}, error="版本已变化")

                await flag(folder, "allow_record")
                requested = await call("record_demo", **target, action="request")
                self.assertEqual(requested["state"], "requested")
                demo = {**target, "demo_id": requested["demo_id"]}
                await flag(folder, "demo_archive")
                await flag(folder, "demo_input")
                self.assertEqual((await call("record_demo", **demo, action="status"))["step_count"], 2)
                await asyncio.sleep(.3)
                completed = await call("record_demo", **demo, action="finish")
                self.assertEqual(completed["state"], "finished")
                self.assertTrue(completed["recording_id"])
                for _ in range(50):
                    if not (await call("editor_status"))["recording"]["current"]["active"]:
                        break
                    await asyncio.sleep(.04)
                sync = await call("get_timeline", recording_id=completed["recording_id"], tracks=["mouse","keyboard"])
                self.assertEqual([e["track"] for e in sync["events"]], ["keyboard", "mouse"])
                preview = await call("demo_to_workflow", **demo, name="示范成果")
                self.assertFalse(preview["saved"])
                self.assertTrue(preview["compiled"])
                nodes = preview["graph"]["nodes"]
                self.assertEqual([n["type"] for n in nodes], ["启停", "键盘", "延迟", "鼠标"])
                self.assertEqual(nodes[-1]["params"]["移动坐标"], "120,80")
                self.assertEqual(nodes[-1]["params"]["目标窗口"]["hwnd"], windows[0]["hwnd"])
                publication = await call("demo_to_workflow", **demo, name="示范成果", apply=True)
                self.assertFalse(publication["executed"])
                self.assertTrue(publication["saved"])
                self.assertEqual((await call("read_workflow", name="示范成果"))["revision"], publication["revision"])
                await call("record_demo", **demo, action="discard")
                await call("demo_to_workflow", **demo, name="过期", error="完成")
                await flag(folder, "RESIZE")
                await call("capture_window", **target, error="重新绑定")
                await call("release_window", **target)
                await call("sample_colors", **frame, points=[[116, 76]], error="绑定")
                bound2 = await call("bind_window", window_id=(await call("list_windows", query=title))["windows"][0]["window_id"])
                await call("sample_colors", target_id=bound2["target_id"], frame_id=before["frame_id"],
                           points=[[116, 76]], error="过期")
                await flag(folder, "revoke")
                await call("capture_window", target_id=bound2["target_id"], error="观察")
                self.assertFalse((await call("editor_status"))["vision"]["bound"])
