"""F05. Shared samples with nonuniform time, concurrency, loss, evidence and read-only exports."""
import asyncio
from hashlib import file_digest
import json
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from PySide6.QtGui import QImage
from xm_mcp.test_live import flag, window
from xm_mcp.test_stdio import library_session
from mainapp.script_engine.framehub import Source
from mainapp.xm_control.history import options, Library, Archive, HistoryError
from mainapp.xm_control.recorder import Recorder, encode
from mainapp.xm_control.recording_control import manual_session
from mainapp.xm_control.timeline import recording_frame, timeline, track_index, annotation_rect
from mainapp.xm_control.clips import export_clip
from mainapp.xm_control.player import nearest


def seed(library, count=100):
    session = manual_session()
    source = Source((1, "test"), ("A",), (0, 0, 80, 60), 144, "client", lambda: None)
    settings = options((80, 60), mode="manual", keep_evidence=True)
    recorder = Recorder(library, session, source, settings)
    recorder.info.update(start_ms=0, capture_start_ms=0, name="测试回放", source_revision="abc123")
    archive = Archive(library, recorder.info, {"nodes":[{"id":"2","type":"颜色"}]})
    for i in range(count):
        image = QImage(80,60,QImage.Format_RGB32)
        image.fill(0xff000000 | i)
        t = i*100
        row = dict(t_ms=t, frame_id=i+1, stream_id="a" if i < 50 else "b")
        archive.append(dict(**row, kind="sample", track="video", roi=[0,0,80,60], captured_ms=t,
                            generation=1 if i<50 else 2), encode(image, [0,0,80,60], settings)[0])
        if i%20 == 0:
            number = i//20+1
            for k in (2,3):
                archive.append(dict(**row, kind="node_started", seq=number*10+k, track="workflow",
                                    node_id=str(k), invocation_id=f"{k}-{number}"))
            archive.append(dict(**row, kind="frame", seq=number*10+4, track="recognition",
                                invocation_id=f"2-{number}", node_id="2", roi=[5,5,4,4], evidence="retained",
                                details={"roi":[5,5,4,4],"captured_ms":t}), encode(
                                image.copy(5,5,4,4), [5,5,4,4], settings, True)[0])
            archive.append(dict(**row, kind="recognition.end", seq=number*10+5, track="recognition",
                                invocation_id=f"2-{number}", node_id="2",
                                details={"box":[6,6,2,2],"captured_ms":t,"matched":True,"score":.93}))
    archive.append(dict(t_ms=2450, kind="frame", seq=1001, track="recognition", evidence="redacted",
                        roi=[8,8,4,4], frame_id=999, stream_id="x"))
    archive.append(dict(t_ms=3450, kind="action.end", seq=1002, track="action", details={"click_point":[3,4]}))
    archive.append(dict(t_ms=4400, kind="manual", seq=1003, incident_id="42", track="incident"))
    archive.append(dict(t_ms=4450, kind="queue_full", count=1, end_ms=4490, track="gap"))
    archive.finish(count*100, True, dropped=1)
    session.framehub.close()
    return recorder.key


class TimelineTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="xm-时间线-")
        self.addCleanup(temp.cleanup)
        self.library = Library(Path(temp.name) / "记录")
        self.key = seed(self.library)

    def test_random_seek_and_unique_evidence(self):
        for ms in random.Random(158).sample(range(10000), 20):
            image, meta = recording_frame(self.library, self.key, t_ms=ms)
            self.assertLessEqual(abs(meta["delta_ms"]), 100)
            self.assertEqual(meta["frame_id"], nearest(list(range(0,10000,100)), ms)+1)
            self.assertFalse(image.isNull())
        for i in range(5):
            image, meta = recording_frame(self.library, self.key, event_seq=15+10*i, source="evidence")
            self.assertEqual(image.pixel(0,0), 0xff000000 | i*20)
            self.assertTrue(meta["exact"])
            self.assertEqual(meta["frame_id"], i*20+1)
            self.assertEqual(meta["annotations"]["score"], .93)
        with self.assertRaisesRegex(HistoryError, "redacted"):
            recording_frame(self.library, self.key, event_seq=1001, source="evidence")
        with self.assertRaisesRegex(HistoryError, "not_retained"):
            recording_frame(self.library, self.key, frame_id=10099, stream_id="a")
        ordinary = recording_frame(self.library, self.key, event_seq=1002)[1]
        self.assertFalse(ordinary["exact"])
        self.assertEqual(abs(ordinary["delta_ms"]), 50)
        for invalid in ({}, {"event_seq":15,"t_ms":0}, {"frame_id":1}):
            with self.assertRaisesRegex(HistoryError, "INVALID_ARGUMENT"):
                recording_frame(self.library, self.key, **invalid)

    def test_paging_node_filters_old_graph_and_coordinates(self):
        rows, cursor = [], 0
        while cursor is not None:
            result = timeline(self.library, self.key, cursor=cursor, limit=7)
            rows.extend(result["events"])
            cursor = result["next_cursor"]
        self.assertEqual(len({r["row_id"] for r in rows}), 124)
        self.assertEqual([r["t_ms"] for r in rows], sorted(r["t_ms"] for r in rows))
        self.assertNotIn("click_point", json.dumps(rows))
        events = timeline(self.library, self.key, node_id=2, kinds=["node_started"])["events"]
        self.assertEqual(len(events), 5)
        self.assertEqual(events[-1]["invocation_id"], "2-5")
        self.assertEqual(len(timeline(self.library, self.key, invocation_id="2-5")["events"]), 3)
        info, frames, entries, snap, truncated = track_index(self.library, self.key)
        self.assertFalse(truncated)
        self.assertEqual(snap["nodes"][0]["type"], "颜色")
        self.assertEqual((frames[0][2], frames[-1][2]), ("a","b"))
        rect = annotation_rect([20,40,20,40], [10,20,100,200], 150,300)
        self.assertEqual((rect.x(),rect.y(),rect.width(),rect.height()), (15,30,30,60))

    def test_context_frame_is_not_node_evidence(self):
        with self.library.open(self.key,write=True) as (db,_):
            row = dict(t_ms=40,seq=1005,track="workflow",kind="watchdog.incident",frame_id=1,stream_id="a",
                       invocation_id="2-1",details={"frame_origin":"context"})
            db.execute("insert into events(t,seq,track,kind,data) values(?,?,?,?,?)",
                       (40,1005,"workflow",row["kind"],json.dumps(row)))
        with self.assertRaisesRegex(HistoryError,"no_node_evidence"):
            recording_frame(self.library,self.key,source="evidence",event_seq=1005)
        self.assertFalse(recording_frame(self.library,self.key,event_seq=1005)[0].isNull())

    def test_watchdog_pin_after_index_limit_retains_exact_event(self):
        with self.library.open(self.key,write=True) as (db,_):
            db.executemany("insert into events(t,seq,track,kind,data) values(?,?,?,?,?)",
                ((8000,i,"workflow","node_started",
                  json.dumps(dict(t_ms=8000,seq=i,track="workflow",kind="node_started")))
                 for i in range(2000,53000)))
            for seq,track in ((53001,"workflow"),(53002,"incident")):
                row = dict(seq=seq,track=track,incident_id="late",t_ms=9500,kind="watchdog.incident")
                db.execute("insert into events(t,seq,track,kind,data) values(?,?,?,?,?)",
                           (9500,seq,track,row["kind"],json.dumps(row)))
        _,_,events,_,truncated = track_index(self.library,self.key)
        self.assertTrue(truncated)
        self.assertEqual([r["seq"] for r in events if r.get("incident_id")=="late"],[53001,53002])
        self.assertEqual(len({r["row_id"] for r in events}),len(events))
        self.assertLessEqual(len(events),50512)

    def test_clip_bounds_cancel_integrity(self):
        with self.library.path(self.key).open("rb") as f:
            before = file_digest(f,"sha256").hexdigest()
        result = export_clip(self.library, self.key, 1500,6500, include_evidence=True)
        self.assertEqual(result["frames"], 50)
        self.assertEqual(result["dropped_frames"],1)
        key = result["export_id"]
        with self.library.open(key) as (db, info):
            self.assertTrue(info["protected"])
            self.assertEqual(db.execute("select min(t),max(t) from events").fetchone(),(1500,6400))
            self.assertEqual(db.execute("select count(*) from events where kind='frame' and media is not null").fetchone()[0],3)
        with self.library.path(key).open("rb") as f:
            self.assertEqual(file_digest(f,"sha256").hexdigest(),result["sha256"])
        with self.library.path(self.key).open("rb") as f:
            self.assertEqual(file_digest(f,"sha256").hexdigest(),before)
        with self.assertRaisesRegex(HistoryError,"INVALID_ARGUMENT"):
            export_clip(self.library,self.key,0,11000)
        cancel = Event()
        cancel.set()
        with self.assertRaisesRegex(HistoryError,"CANCELLED"):
            export_clip(self.library,self.key,0,10,cancel=cancel)
        with self.assertRaisesRegex(HistoryError,"PERMISSION_DENIED"):
            export_clip(self.library,self.key,0,10,authorized=lambda:False)
        self.assertFalse(self.library.busy)
        self.library.change(self.key,remove=True)
        with self.assertRaisesRegex(HistoryError,"NOT_FOUND"):
            timeline(self.library,self.key)

    def test_corrupted_media_no_fallback(self):
        with self.library.open(self.key, write=True) as (db, _):
            db.execute("update events set media=x'00' where seq=14")
        with self.assertRaisesRegex(HistoryError,"corrupt_media"):
            recording_frame(self.library,self.key,source="evidence",event_seq=14)
        self.assertTrue(recording_frame(self.library,self.key,source="playback",t_ms=0)[1]["exact"])


class StdioHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_history_only_no_target(self):
        with window() as (folder, root):
            lib = Library(root.with_name(root.name + "-XM画面历史"))
            other = seed(lib)
            key = seed(lib)
            from mainapp.xm_control.narration import save_captions
            save_captions(lib,key,[dict(start_ms=100,end_ms=3800,text="加载完成再点击")],0)
            async with library_session(root) as client:
                async def call(tool, error=None, **params):
                    result = await client.call_tool("xm_"+tool, params)
                    if error:
                        self.assertTrue(result.isError)
                        self.assertIn(error, result.content[0].text)
                        if tool=="get_recording_frame":
                            self.assertEqual(result.structuredContent["recording_id"],params["recording_id"])
                            if "event_seq" in params:
                                self.assertEqual(result.structuredContent["event_seq"],params["event_seq"])
                            self.assertIn("next_action",result.structuredContent)
                        return
                    self.assertFalse(result.isError, result.content[0].text[:300])
                    if tool == "get_recording_frame":
                        self.assertEqual(result.content[1].mimeType, "image/png")
                    return result.structuredContent
                original = await call("get_canvas")
                page = await call("get_timeline", recording_id=key, tracks=["video"], limit=10)
                self.assertEqual(page["next_cursor"],10)
                self.assertFalse(page["detailed"])
                await call("get_recording_frame", error="PERMISSION_DENIED", recording_id=key, event_seq=15)
                await call("get_transcript", error="PERMISSION_DENIED", recording_id=key)
                await flag(folder, "history_read")
                words = await call("get_transcript",recording_id=key)
                self.assertEqual(words["events"][0]["subtitles"]["text"],"加载完成再点击")
                related = await call("get_action_context",recording_id=key,event_seq=1002)
                self.assertEqual(len(related["subtitles"]),1)
                frames = await call("extract_key_frames",recording_id=key)
                self.assertTrue(any(e["seq"] == 14 for e in frames["events"]))
                await call("get_recording_frame", error="PERMISSION_DENIED", recording_id=other, t_ms=0)
                data = await call("get_recording_frame", recording_id=key, event_seq=15, source="evidence")
                self.assertTrue(data["exact"])
                self.assertEqual(data["frame_id"],1)
                await call("get_recording_frame", error="redacted", recording_id=key, event_seq=1001, source="evidence")
                args = dict(recording_id=key, start_ms=1000, end_ms=6000)
                await call("export_clip", error="PERMISSION_DENIED", **args)
                await flag(folder, "history_export")
                job = await call("export_clip", **args)
                for _ in range(80):
                    status = await call("export_clip", recording_id=key, action="status", job_id=job["job_id"])
                    if status["status"] == "ready":
                        break
                    await asyncio.sleep(.02)
                self.assertEqual(status["frames"],50)
                await asyncio.sleep(.15)
                await flag(folder, "check_playback")
                await flag(folder,"history_revoke")
                await call("get_recording_frame", error="PERMISSION_DENIED", recording_id=key, t_ms=0)
                canvas = await call("get_canvas")
                self.assertEqual(canvas,original)
                self.assertFalse((await call("editor_status"))["active"])
