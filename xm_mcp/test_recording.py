"""Synthetic F04 scenarios. No desktop input, microphone, or user files."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from threading import Event
import time
import unittest
from unittest.mock import patch

from PySide6.QtGui import QImage
from xm_mcp.test_live import flag, window
from xm_mcp.test_editing import delay_graph
from xm_mcp.test_stdio import library_session
from xm_mcp.test_vision import target_window
from mainapp.script_engine.framehub import Source
from mainapp.xm_control.history import options, Library, Archive, HistoryError
from mainapp.xm_control.recorder import Recorder, encode
from mainapp.xm_control.recording_control import manual_session


class RecordingTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="xm-画面-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "历史"
        self.lib = Library(self.root)
        self.session = manual_session()
        self.addCleanup(self.session.framehub.close)
        self.image = QImage(64, 48, QImage.Format_RGB32)
        self.image.fill(0xff2266cc)
        self.src = Source((1, "test"), ("test",), (0, 0, 64, 48), 96, "client", lambda: (self.image, "test"))

    def recording(self, mode="manual", **opts):
        item = Recorder(self.lib, self.session, self.src, options([64, 48], mode=mode, **opts))
        item.info["capture_start_ms"] = item.info["start_ms"] = item.start_ms = 0
        return item

    def sample(self, i, when=None):
        image = self.session.framehub.get(self.src)[0]
        return replace(image, captured_ms=100*i if when is None else when, frame_id=i+1)

    def test_four_modes_and_marker_windows(self):
        for mode, count in (("manual", 600), ("full", 600), ("ring", 400), ("incident", 250)):
            item = self.recording(mode)
            item.start(capture=False)
            self.assertTrue(item.ready.wait(1))
            for i in range(600):
                if i == 400:
                    item.mark("test", 40000)
                self.assertTrue(item.sample(self.sample(i)))
            with patch.object(item, "now", return_value=60000):
                item.stop()
                item.stop(False)
            self.assertTrue(item.done.wait(5))
            self.assertEqual(item.info["status"], "ready", item.info)
            with self.lib.open(item.key) as (db, info):
                self.assertEqual(info["frames"], count, mode)
                self.assertEqual(info["incidents"], 1)
                if mode == "incident":
                    self.assertEqual(db.execute("select min(t),max(t) from events where track='video'").fetchone(),
                                     (20000, 44900))
                    self.assertEqual(db.execute("select t from pins").fetchone(), (40000,))
        self.assertEqual(self.lib.catalog(limit=2)["next_cursor"], 2)
        self.assertEqual(len(self.lib.catalog(cursor=2)["recordings"]), 2)
        self.assertNotIn(str(self.root), str(self.lib.catalog()))

    def test_early_revoke_overlapping_markers(self):
        item = self.recording("incident")
        item.start(capture=False)
        for i in range(40):
            item.sample(self.sample(i))
        item.mark("event", 3000)
        item.mark("event", 3100)
        with patch.object(item, "now", return_value=4000):
            item.stop(reason="permission_revoked")
        self.assertFalse(item.sample(self.sample(41)))
        self.assertTrue(item.done.wait(2))
        with self.lib.open(item.key) as (db, info):
            self.assertEqual((info["status"], info["frames"], info["incidents"]), ("partial", 40, 2))
            self.assertTrue(info["truncated"])
            self.assertTrue(info["tail_truncated"])
            self.assertLess(db.execute("select max(t) from events").fetchone()[0], 4000)

    def test_exact_evidence_between_video_samples_and_redactions(self):
        item = self.recording(fps=5, keep_evidence=True, redactions=[[0, 0, 20, 20]])
        item.start(capture=False)
        for i in (0, 2):
            item.sample(self.sample(i))
        for seq, roi in enumerate(([30, 30, 4, 4], [10, 10, 4, 4], [63, 47, 2, 2]), 1):
            item.enqueue(dict(track="recognition", kind="frame", seq=seq, t_ms=50*seq, roi=roi,
                              frame_id=21+seq, stream_id="s"), self.image.copy(*roi))
        item.stop()
        self.assertTrue(item.done.wait(2))
        with self.lib.open(item.key) as (db, info):
            self.assertTrue(info["redacted"])
            rows = db.execute("select data,media from events where track='recognition' order by seq").fetchall()
            self.assertEqual([json.loads(row[0])["evidence"] for row in rows], ["retained","redacted","outside_region"])
            self.assertIsNone(rows[1][1])
            self.assertIsNone(rows[2][1])
            self.assertEqual(QImage.fromData(rows[0][1]).pixel(1, 1), self.image.pixel(31, 31))
            video = db.execute("select media from events where track='video' limit 1").fetchone()[0]
            self.assertLess(QImage.fromData(video).pixelColor(3, 3).value(), 8)

    def test_lossless_and_evidence_quality(self):
        from mainapp.xm_control.timeline import recording_frame,preferred_frame
        for lossless,redacted in ((True,False),(True,True),(False,False)):
            item=self.recording(lossless=lossless,keep_evidence=True,
                                redactions=[[0,0,8,8]] if redacted else [])
            item.start(capture=False)
            frame=self.sample(0)
            item.sample(frame)
            item.enqueue(dict(track="recognition",kind="frame",seq=11,t_ms=0,roi=[0,0,64,48],
                              stream_id=frame.stream_id,frame_id=frame.frame_id),self.image)
            item.stop()
            self.assertTrue(item.done.wait(3))
            sample,info=recording_frame(self.lib,item.key,t_ms=0)
            self.assertEqual(info["encoding"],"png" if lossless else "jpeg")
            self.assertEqual(info["lossless"],lossless)
            self.assertEqual(info["redacted"],redacted)
            if lossless:
                self.assertEqual(sample.pixel(7,7),0xff000000 if redacted else self.image.pixel(7,7))
                self.assertEqual(sample.pixel(8,7),self.image.pixel(8,7))
            _,chosen=preferred_frame(self.lib,sample,info)
            self.assertEqual(chosen["source"],"playback" if lossless else "evidence")
            self.assertTrue(chosen["lossless"])
            self.assertEqual(preferred_frame(self.lib,sample,dict(info,rect=[0,0,32,24]))[1]["source"],"playback")
        with self.assertRaises(HistoryError):
            self.recording(lossless="yes")

    def test_limits_recovery_and_corruption(self):
        for bad in ({"fps": 0}, {"ring_seconds": 1}, {"redactions": [[60, 40, 6, 10]]}):
            with self.assertRaises(HistoryError):
                self.recording(**bad)
        item = self.recording(quota_bytes=1024)
        item.start()
        self.assertTrue(item.done.wait(1))
        self.assertEqual(item.info["reason"], "RESOURCE_LIMIT")
        item = self.recording()
        store = Archive(self.lib, item.info, {})
        store.append(dict(track="video", t_ms=40, kind="sample"), encode(self.image, [0,0,64,48], item.settings)[0])
        store.flush()
        store.close()
        self.lib.recover()
        with self.lib.open(item.key) as (db, info):
            self.assertEqual((info["status"], info["reason"], info["frames"]), ("partial", "interrupted", 1))
        self.lib.change(item.key, protect=True)
        with self.assertRaises(HistoryError):
            self.lib.change(item.key, remove=True)
        with self.assertRaises(HistoryError):
            self.lib.allowance("other", 131072, True, 131072)
        bad = self.root / ("a"*32 + ".xmr")
        bad.write_bytes(b"bad")
        self.assertEqual(self.lib.catalog(status="failed")["total"], 1)
        self.assertTrue(self.lib.path(item.key).exists())
        with self.assertRaises(HistoryError):
            self.lib.path("../test")
        self.lib.change(item.key, protect=False)
        # Even a corrupt 3-byte file consumes quota. It cannot be auto-purged.
        self.assertEqual(self.lib.allowance("other", 150000, True, 149997), 149997)
        self.assertEqual(self.lib.catalog()["total"], 1)
        self.assertTrue(bad.is_file())

    def test_slow_disk_and_failure(self):
        item = self.recording()
        entered, resume = Event(), Event()
        def slow(*args):
            entered.set()
            resume.wait(3)
            return encode(*args)
        with patch("mainapp.xm_control.recorder.encode", slow), patch("mainapp.xm_control.recorder.RAW_BUDGET", 13000):
            item.start(capture=False)
            item.sample(self.sample(0))
            self.assertTrue(entered.wait(1))
            for i in range(1, 20):
                item.sample(self.sample(i))
            start = time.monotonic()
            item.stop()
            elapsed = time.monotonic()-start
            resume.set()
            self.assertLess(elapsed, .2)
            self.assertGreater(item.dropped, 0)
            self.assertTrue(item.done.wait(2))
        with self.lib.open(item.key) as (db, info):
            self.assertEqual(info["status"], "partial")
            self.assertEqual(db.execute("select count(*) from events where track='gap'").fetchone()[0], 1)
        item = self.recording()
        with patch.object(Archive, "append", side_effect=OSError("injected")):
            item.start(capture=False)
            item.sample(self.sample(1))
            self.assertTrue(item.done.wait(2))
        self.assertEqual(item.info["reason"], "storage_error")
        self.assertFalse(self.lib.busy)


@unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"), "需要便携 Windows 合成窗口")
class RecordingStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_live_frame_evidence(self):
        with window() as (folder, root), target_window(folder) as title:
            async with library_session(root) as client:
                async def call(tool, **args):
                    result = await client.call_tool("xm_" + tool, args)
                    self.assertFalse(result.isError, result.content[0].text[:350])
                    return result.structuredContent
                await flag(folder, "observe")
                candidates = await call("list_windows", query=title)
                bound = await call("bind_window", window_id=candidates["windows"][0]["window_id"])
                await flag(folder, "allow_record")
                await flag(folder, "enable_recognition")
                name = "取色证据"
                graph = delay_graph(name)
                graph["nodes"][1].update(type="颜色", params={**bound["binding"], "识别模式": "后台模式",
                    "颜色": "#2345BE", "坐标": "116,76"})
                doc = await call("create_workflow", name=name, graph=graph)
                await call("open_workflow", name=name)
                run = await call("run_workflow", name=name, revision=doc["revision"], breakpoints=[2], wait_ms=1000)
                sid = run["session_id"]
                args = dict(session_id=sid, target_id=bound["target_id"], mode="full", keep_evidence=True, lossless=True)
                record = await call("recording_start", **args)
                self.assertTrue(record["effective_settings"]["lossless"])
                await call("debug_control", name=name, session_id=sid, action="resume")
                for _ in range(200):
                    current = (await call("editor_status"))["recording"]["current"]
                    if not current["active"]:
                        break
                    await asyncio.sleep(.03)
                self.assertFalse(current["active"], current)
                status = await call("run_status", name=name)
                self.assertEqual(status["state"], "COMPLETED")
                history = Library(root.with_name(root.name + "-XM画面历史"))
                with history.open(record["recording_id"]) as (db, info):
                    result = db.execute("select data,media from events where kind='frame'").fetchone()
                    self.assertIsNotNone(result, info)
                    row, raw = result
                    self.assertEqual(json.loads(row)["evidence"], "retained")
                    self.assertEqual(QImage.fromData(raw).pixel(0,0), 0xff2345be)
                    self.assertEqual(info["source_revision"], doc["revision"])
                    count = db.execute("select count(*) from events where kind='recognition.end'").fetchone()[0]
                    self.assertEqual(count, 1)
                logs = await call("run_logs", name=name, session_id=sid, kind="frame")
                self.assertEqual(logs["events"][0]["recording_id"], record["recording_id"])

    async def test_closed_target_cannot_start_recording(self):
        with window() as (folder,root):
            async with library_session(root) as client:
                async def call(tool,**args):
                    result = await client.call_tool("xm_"+tool,args)
                    self.assertFalse(result.isError,result.content[0].text[:350])
                    return result.structuredContent
                name = "录制前窗口关闭"
                saved = await call("create_workflow",name=name,graph=delay_graph(name))
                await call("open_workflow",name=name)
                with target_window(folder) as title:
                    await flag(folder,"observe")
                    entries = await call("list_windows",query=title)
                    target = await call("bind_window",window_id=entries["windows"][0]["window_id"])
                    await flag(folder,"allow_record")
                    run = await call("run_workflow",name=name,revision=saved["revision"],breakpoints=[2],wait_ms=400)
                rejected = await client.call_tool("xm_recording_start",
                    dict(session_id=run["session_id"],target_id=target["target_id"],mode="ring"))
                self.assertTrue(rejected.isError)
                self.assertIn(rejected.structuredContent["code"],("FRAME_UNAVAILABLE","PERMISSION_DENIED"))
                self.assertEqual((await call("list_recordings"))["total"],0)
                await call("stop_workflow",name=name,session_id=run["session_id"])
                self.assertFalse((folder/"unexpected_input").exists())

    async def test_recording_lifecycle(self):
        with window() as (folder, root), target_window(folder) as title:
            async with library_session(root) as client:
                async def call(tool, error=None, **args):
                    result = await client.call_tool("xm_" + tool, args)
                    if error:
                        self.assertTrue(result.isError)
                        self.assertIn(error, result.content[0].text)
                        return
                    self.assertFalse(result.isError, result.content[0].text[:350])
                    return result.structuredContent
                await flag(folder, "record_panel")
                await flag(folder, "observe")
                candidates = await call("list_windows", query=title)
                bound = await call("bind_window", window_id=candidates["windows"][0]["window_id"])
                name = "录制断点"
                doc = await call("create_workflow", name=name, graph=delay_graph(name))
                await call("open_workflow", name=name)
                run = await call("run_workflow", name=name, revision=doc["revision"], breakpoints=[2], wait_ms=1000)
                sid = run["session_id"]
                args = dict(session_id=sid, target_id=bound["target_id"], mode="ring")
                await call("recording_start", error="PERMISSION_DENIED", **args)
                self.assertEqual((await call("list_recordings"))["total"], 0)
                await flag(folder, "allow_record")
                await call("recording_start", error="PERMISSION_DENIED", **{**args, "target_id": "stale"})
                await call("recording_start", error="SESSION_MISMATCH", **{**args, "session_id": "stale"})
                await call("recording_start", error="INVALID_ARGUMENT", **args, pre_seconds=31)
                first = await call("recording_start", **args)
                rid = first["recording_id"]
                self.assertEqual(rid, (await call("recording_start", **args))["recording_id"])
                await call("recording_start", error="REVISION_CONFLICT", fps=15, **args)
                await call("recording_stop", error="SESSION_MISMATCH", session_id="stale", recording_id=rid)
                for _ in range(120):
                    live = (await call("editor_status"))["recording"]["current"]
                    if live["frames"] > 0 or not live["active"]:
                        break
                    await asyncio.sleep(.05)
                self.assertGreater(live["frames"], 0, live)
                for _ in range(2):
                    await call("recording_stop", session_id=sid, recording_id=rid)
                for _ in range(100):
                    listing = await call("list_recordings", session_id=sid, limit=1)
                    if listing["recordings"] and listing["recordings"][0]["status"] in ("ready", "partial"):
                        break
                    await asyncio.sleep(.03)
                self.assertEqual(listing["total"], 1)
                self.assertGreater(listing["recordings"][0]["frames"], 0)
                self.assertNotIn(str(root), str(listing))
                self.assertTrue((await call("run_status", name=name))["active"])
                second = await call("recording_start", **args)
                await flag(folder, "revoke")
                for _ in range(80):
                    state = (await call("editor_status"))["recording"]["current"]
                    if not state["active"]:
                        break
                    await asyncio.sleep(.04)
                self.assertEqual(state["recording_id"], second["recording_id"])
                self.assertEqual(state["reason"], "permission_revoked")
                await call("stop_workflow", name=name, session_id=sid)
