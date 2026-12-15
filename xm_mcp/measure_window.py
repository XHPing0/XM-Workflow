"""One minute of live Windows capture in the isolated fixture, including cold startup."""
import asyncio
from collections import Counter
import json
import math
import os
import time

from xm_mcp.test_editing import delay_graph
from xm_mcp.test_live import flag, window
from xm_mcp.test_stdio import library_session
from xm_mcp.test_vision import target_window
from mainapp.xm_control.history import Library


async def measure():
    if not os.environ.get("XM_TEST_RUNTIME"):
        raise RuntimeError("请用 XM_TEST_RUNTIME 指定便携版的 runtime/python.exe。")
    with window() as (folder, root), target_window(folder) as title:
        async with library_session(root) as client:
            async def call(tool, **args):
                result = await client.call_tool("xm_" + tool, args)
                if result.isError:
                    raise RuntimeError(result.content[0].text[:250])
                return result.structuredContent

            await flag(folder, "DEMO_HOME")
            await flag(folder, "observe")
            candidates = (await call("list_windows", query=title))["windows"]
            assert len(candidates) == 1 and candidates[0]["title"] == title
            target = await call("bind_window", window_id=candidates[0]["window_id"])
            name = "采集验证"
            doc = await call("create_workflow", name=name, graph=delay_graph(name))
            await call("open_workflow", name=name)
            run = await call("run_workflow", name=name, revision=doc["revision"], breakpoints=[2], wait_ms=1000)
            sid = run["session_id"]
            await flag(folder, "allow_record")
            started = time.perf_counter()
            first = await call("recording_start", session_id=sid, target_id=target["target_id"], mode="full", fps=10)
            rid = first["recording_id"]
            await asyncio.sleep(60)
            await call("recording_stop", recording_id=rid, session_id=sid)
            elapsed = time.perf_counter() - started
            for _ in range(120):
                rec = (await call("editor_status"))["recording"]["current"]
                if not rec["active"]:
                    break
                await asyncio.sleep(.05)
            assert not rec["active"] and rec["recording_id"] == rid
            assert (await call("run_status", name=name))["active"]
            await call("stop_workflow", name=name, session_id=sid)
            with Library(root.with_name(root.name+"-XM画面历史")).open(rid) as (db, info):
                frames = [json.loads(data) for data, in db.execute(
                    "select data from events where track='video' and media is not null order by t,id")]
                gaps = [json.loads(data) for data, in db.execute("select data from events where track='gap' order by t,id")]
                missing = sum(item["count"] for item in gaps)
                assert info["frames"] == len(frames) and missing == info["dropped_frames"] and not info["reason"]
                assert len({f["frame_id"] for f in frames}) == len(frames)
                assert all(b["t_ms"] > a["t_ms"] for a,b in zip(frames, frames[1:]))
                expected = len(frames) + missing
                assert 595 <= expected <= 615, expected
                ages = sorted(f["age_ms"] for f in frames)
                output = dict(elapsed_s=round(elapsed, 3), fps=10, resolution=target["window"]["client_rect"][2:],
                              dpi=target["window"]["dpi"], methods=dict(Counter(f["source"] for f in frames)),
                              frames=len(frames), planned=expected, dropped=missing, loss_rate=round(missing/expected, 6),
                              first_sample_ms=rec["first_frame_ms"],
                              first_ms=frames[0]["age_ms"], p95_ms=ages[math.ceil(len(ages)*.95)-1],
                              gaps=[dict(t_ms=g["t_ms"], count=g["count"], reason=g["kind"]) for g in gaps])
                print(json.dumps(output), flush=True)
                assert rec["samples"] == len(frames) and rec["first_frame_ms"] is not None
                assert missing/expected <= .01, output


if __name__ == "__main__":
    asyncio.run(measure())
