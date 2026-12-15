"""Real stdio client -> server -> same-user channel -> real QML window and delay engine."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from xm_mcp.test_stdio import ROOT, library_session
from xm_mcp.test_editing import delay_graph
from xm_mcp.knowledge import scenario, catalog
from xm_mcp import workflow
from xm_mcp.editing import apply_patch, Patch
from mainapp.xm_control import channel, documents
from mainapp.xm_control.editor import external_actions


@contextmanager
def window(reuse=None):
    from contextlib import nullcontext
    owner = tempfile.TemporaryDirectory(prefix="xm-control-test-") if reuse is None else nullcontext(reuse)
    with owner as temp:
        folder = Path(temp)
        if reuse is not None:
            assert folder.name.startswith("xm-control-test-") and folder.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
            for leaf in ("ready","quit"):
                (folder/leaf).unlink(missing_ok=True)
        exe = os.environ.get("XM_TEST_RUNTIME") or sys.executable
        with (folder / "window.log").open("wb") as stream:
            process = subprocess.Popen([exe, "-I", "-B", "-X", "utf8", str(ROOT / "xm_mcp/window_fixture.py"),
                                        temp], cwd=temp, stdout=stream, stderr=stream)
        try:
            ready = folder / "ready"
            deadline = time.monotonic() + 20
            while not ready.exists() and time.monotonic() < deadline and process.poll() is None:
                time.sleep(.03)
            if not ready.exists():
                raise RuntimeError("测试窗口未就绪")
            yield folder, Path(ready.read_text(encoding="utf-8"))
        finally:
            (folder / "quit").touch()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
                raise
            log = (folder / "window.log").read_text(encoding="utf-8", errors="replace")
            if process.returncode or "Traceback" in log:
                raise RuntimeError(f"测试窗口异常 {process.returncode}\n{log}")


async def flag(folder, name):
    signal = folder / name
    signal.touch()
    for _ in range(100):
        if not signal.exists():
            return
        await asyncio.sleep(.02)
    raise TimeoutError(name)


class LiveTests(unittest.IsolatedAsyncioTestCase):
    def test_native_scenes(self):
        with window() as (_, root), patch.object(workflow, "library", return_value=root):
            for i in range(1, len(catalog()["scenarios"])+1):
                sample = scenario(str(i))
                name, spec = sample["title"], sample["graph"]
                if i == 3:
                    # Resource check only, no image recognition is run.
                    resource = root.parent / "template.png"
                    resource.write_bytes(b"unused")
                    spec["nodes"][1]["params"]["图片列表"][0]["saved_path"] = str(resource)
                with self.subTest(name=name):
                    graph, _ = workflow.prepare(name, workflow.Graph.model_validate(spec))
                    workflow.publish(name, graph)
                    opened = channel.request(root, "open", name=name)
                    self.assertFalse(opened["dirty"])
                    edit = Patch(update_nodes=[{"id": 2, "annotation": "临时批注"}])
                    modified, _ = apply_patch(name, opened["graph"], edit)
                    edited = channel.request(root, "edit", name=name, canvas_revision=opened["canvas_revision"],
                                             graph=modified)
                    saved = channel.request(root, "save", name=name, canvas_revision=edited["canvas_revision"],
                                            revision=opened["revision"])
                    self.assertEqual(documents.read(root, name, saved["revision"]).graph, modified)
                    self.assertFalse(channel.request(root, "canvas")["dirty"])

    async def test_live_debug_and_recovery(self):
        name = "调试验收"
        with window() as (folder, root):
            async with library_session(root) as client:
                async def call(tool, **args):
                    response = await client.call_tool("xm_" + tool, {"name": name, **args})
                    self.assertFalse(response.isError, response.content)
                    return response.structuredContent

                graph = delay_graph(name)
                graph["nodes"].append({"id": 3, "type": "延迟", "params": {"时长": 12}, "x": 720, "y": 0})
                graph["edges"].append({"from": {"node": 2, "port": "出口"}, "to": {"node": 3, "port": "入口"}})
                created = await call("create_workflow", graph=graph)
                rev = created["revision"]
                await call("open_workflow")
                first = await call("run_workflow", revision=rev, breakpoints=[2], wait_ms=1000)
                self.assertEqual(first["debug"]["waiting"], ["2"])
                sid = first["session_id"]
                await call("debug_control", session_id=sid, action="step")
                for _ in range(50):
                    state = await call("run_status")
                    if state["debug"]["waiting"] == ["3"]:
                        break
                    await asyncio.sleep(.02)
                self.assertEqual(state["debug"]["waiting"], ["3"])
                partial = await call("run_logs", session_id=sid, kind="node_finished")
                self.assertEqual([e["node_id"] for e in partial["events"]], ["2"])
                await flag(folder,"pause_metrics")
                await call("debug_control", session_id=sid, action="resume")
                for _ in range(50):
                    state = await call("run_status")
                    if not state["active"]:
                        break
                    await asyncio.sleep(.02)
                self.assertEqual(state["state"], "COMPLETED")
                tail = await call("run_logs", session_id=sid, after=partial["next_cursor"])
                self.assertEqual(tail["events"][-1]["state"], "COMPLETED")
                page = await client.call_tool("xm_performance_report", {"session_id":sid, "limit":1})
                self.assertFalse(page.isError, page.content)
                self.assertTrue(page.structuredContent["has_more"])
                self.assertEqual(page.structuredContent["items"][0]["samples"], 1)
                self.assertIsNotNone(page.structuredContent["items"][0]["slowest_invocation_id"])
                await flag(folder,"export_metrics")
                saved = json.loads((folder/"统计.json").read_text("utf-8"))
                report = await client.call_tool("xm_performance_report",{"session_id":sid,"limit":200})
                self.assertFalse(report.isError,report.content)
                self.assertEqual(saved["report"],report.structuredContent)
                perf = await client.call_tool("xm_performance_status", {"session_id":sid})
                self.assertEqual(perf.structuredContent["state"], "COMPLETED")
                self.assertEqual(perf.structuredContent["active_invocations"], 0)
                bad = await client.call_tool("xm_performance_status", {"session_id":"stale"})
                self.assertTrue(bad.isError)
                self.assertEqual(bad.structuredContent["code"],"NOT_FOUND")
                self.assertFalse(bad.structuredContent["retryable"])
                malformed = await client.call_tool("xm_performance_report",{"session_id":sid,"limit":201})
                self.assertTrue(malformed.isError)
                self.assertEqual(malformed.structuredContent["code"],"INVALID_ARGUMENT")
                self.assertIsNotNone(partial["events"][0]["t_ms"])
                self.assertIsNotNone(partial["events"][0]["invocation_id"])
                checks = [{"node_id": 2, "milliseconds": 18}, {"node_id": 3, "visits": 1}]
                report = await call("diagnose_workflow", session_id=sid, expectations=checks)
                self.assertFalse(report["passed"])
                self.assertEqual(report["report"]["branches"][0]["to"], "3")
                preview = await call("repair_workflow", revision=rev, session_id=sid, expectations=checks)
                self.assertTrue(preview["can_apply"])
                self.assertFalse(preview["saved"])
                self.assertEqual(preview["fixes"][0]["after"], 18)

                result = await call("debug_workflow", mode="live", revision=rev, expectations=checks, auto_repair=True)
                self.assertTrue(result["passed"], result)
                self.assertTrue(result["executed"])
                self.assertTrue(result["saved"])
                self.assertEqual(len(result["attempts"]), 2)
                self.assertEqual(result["backup_revision"], rev)
                fixed = result["revision"]
                self.assertEqual((await call("read_workflow"))["revision"], fixed)
                self.assertEqual(result["attempts"][-1]["report"]["nodes"]["2"]["last"]["milliseconds"], 18)
                stale = await call("repair_workflow", revision=fixed, session_id=sid, expectations=checks, apply=True)
                self.assertFalse(stale["saved"])
                bad = [{"node_id": 2, "milliseconds": 11}, {"node_id": 3, "visits": 3}]
                retry = await call("debug_workflow", mode="live", revision=fixed, expectations=bad, auto_repair=True)
                self.assertFalse(retry["passed"], retry)
                self.assertTrue(retry["rolled_back"], retry)
                self.assertEqual((await call("read_workflow"))["revision"], fixed)
                self.assertEqual(channel.request(root, "canvas")["revision"], fixed)

                limited = await call("run_workflow", revision=fixed, breakpoints=[2], run_timeout_ms=200)
                self.assertEqual(limited["state"], "RUNNING")
                for _ in range(60):
                    state = await call("run_status")
                    if not state["active"]:
                        break
                    await asyncio.sleep(.02)
                self.assertEqual(state["state"], "STOPPED")
                self.assertTrue(state["timed_out"])
                # A pending wait must not monopolize this same stdio connection.
                slow = await call("update_workflow", revision=fixed,
                                  patch={"update_nodes": [{"id": 2, "params": {"时长": 4000}}]}, apply=True)
                pending = asyncio.create_task(call("run_workflow", revision=slow["revision"], wait_ms=5000))
                for _ in range(40):
                    await asyncio.sleep(.025)
                    running = await call("run_status")
                    if running["active"]:
                        break
                self.assertTrue(running["active"])
                await call("stop_workflow", session_id=running["session_id"])
                self.assertEqual((await pending)["state"], "STOPPED")
                demo = await call("simulate_workflow", graph=scenario("06")["graph"],
                                  samples={"2": [{"text": "继续等待"}, {"text": "就绪"}]})
                self.assertTrue(demo["passed"], demo)
                self.assertEqual(demo["report"]["observations"], {"2": 2})
                self.assertEqual(demo["report"]["actions"], ["键盘"])
                self.assertFalse(demo["report"]["external_actions_executed"])

    def test_control_boundaries(self):
        graph = delay_graph()
        self.assertEqual(external_actions(graph), [])
        graph["nodes"][1].update(type="顺序", params={"成员": ["延迟", "键盘", "系统"]})
        self.assertEqual(external_actions(graph), ["系统", "键盘"])
        graph["nodes"][0]["params"]["启停控制"] = "热键控制"
        self.assertIn("热键", external_actions(graph))
        with self.assertRaises(ValueError):
            channel._decode(b'{"protocol":0}\n')
        with patch.object(channel, "LIMIT", 16), self.assertRaises(ValueError):
            channel._encode({"data": "12345678"})

    async def test_live(self):
        name = "临时等待"
        with window() as (folder, root):
            self.assertTrue(channel.request(root, "status")["connected"])
            with self.assertRaisesRegex(ValueError, "不支持"):
                channel.request(root, "not-an-operation")
            async with library_session(root) as client:
                async def call(tool, error="", image=False, **kwargs):
                    result = await client.call_tool("xm_" + tool, kwargs)
                    if error:
                        self.assertTrue(result.isError, result.content)
                        self.assertIn(error, result.content[0].text)
                    else:
                        self.assertFalse(result.isError, result.content)
                        if image:
                            self.assertEqual(result.content[0].mimeType, "image/png")
                            self.assertGreater(len(result.content[0].data), 500)
                        return result.structuredContent

                self.assertTrue((await call("editor_status"))["enabled"])
                self.assertFalse((await call("get_canvas"))["name"])
                gated = delay_graph("只检查权限")
                gated["nodes"][0]["params"] = {"启停控制": "热键控制", "启停热键": "键盘单键", "启停按键": "F1"}
                protected = await call("create_workflow", name="只检查权限", graph=gated)
                await call("run_workflow", name="只检查权限", revision=protected["revision"], error="授权")
                self.assertFalse((await call("run_status", name="只检查权限"))["active"])
                saved = await call("create_workflow", name=name, graph=delay_graph(name))
                other = "其他"
                await call("create_workflow", name=other, graph=delay_graph(other))
                rev = saved["revision"]
                view = await call("open_workflow", name=name)
                self.assertEqual(view["revision"], rev)
                self.assertFalse(view["dirty"])
                state = await call("focus_canvas", name=name, node_ids=[2], zoom_percent=110)
                self.assertEqual(state["selected"], [2])
                self.assertAlmostEqual(state["zoom_percent"], 110, delta=1)
                await call("focus_canvas", name=name, node_ids=[99], error="不存在")
                self.assertFalse((await call("focus_canvas", name=name, node_ids=[]))["selected"])
                await call("canvas_preview", image=True)
                cv = view["canvas_revision"]
                edit = {"update_nodes": [{"id": 2, "params": {"时长": 42}, "x": 520, "y": 10}]}
                preview = await call("edit_canvas", name=name, canvas_revision=cv, patch=edit)
                self.assertFalse(preview["applied"])
                edited = await call("edit_canvas", name=name, canvas_revision=cv, patch=edit, apply=True)
                self.assertTrue(edited["dirty"])
                self.assertTrue(edited["can_undo"])
                await call("open_workflow", name=other, error="未保存")
                await call("update_workflow", name=name, revision=rev, patch=edit, apply=True, error="未保存")
                await call("run_workflow", name=name, revision=rev, error="未保存")
                await call("undo_canvas", name=name, canvas_revision=cv, error="变化")
                undo = await call("undo_canvas", name=name, canvas_revision=edited["canvas_revision"])
                self.assertEqual(undo["canvas_revision"], cv)
                self.assertFalse(undo["dirty"])
                await call("edit_canvas", name=name, canvas_revision=cv,
                           patch={"remove_nodes": [2]}, apply=True, error="edges")
                edited = await call("edit_canvas", name=name, canvas_revision=cv, patch=edit, apply=True)
                changed = await call("save_canvas", name=name, canvas_revision=edited["canvas_revision"], revision=rev)
                self.assertEqual(changed["backup_revision"], rev)
                self.assertFalse((await call("get_canvas"))["dirty"])
                await call("run_workflow", name=name, revision=rev, error="版本已变化")
                ran = await call("run_workflow", name=name, revision=changed["revision"], wait_ms=3000)
                self.assertEqual(ran["state"], "COMPLETED")
                self.assertTrue(ran["session_id"])
                change = {"update_nodes": [{"id": 2, "params": {"时长": 5000}}]}
                written = await call("update_workflow", name=name, revision=changed["revision"], patch=change, apply=True)
                self.assertTrue(written["canvas_synced"])
                self.assertEqual((await call("get_canvas"))["graph"]["nodes"][1]["params"]["时长"], 5000)
                started = await call("run_workflow", name=name, revision=written["revision"])
                self.assertTrue(started["active"])
                await call("stop_workflow", name=name, session_id=ran["session_id"], error="会话已变化")
                await call("update_workflow", name=name, revision=written["revision"], patch=edit, apply=True,
                           error="正在运行")
                stopped = await call("stop_workflow", name=name, session_id=started["session_id"])
                self.assertTrue(stopped["stop_requested"])
                for _ in range(50):
                    state = await call("run_status", name=name)
                    if not state["active"]:
                        break
                    await asyncio.sleep(.03)
                self.assertEqual(state["state"], "STOPPED")
                await call("restore_workflow", name=name, revision=written["revision"], backup_revision=rev, apply=True)
                self.assertEqual((await call("get_canvas"))["revision"], rev)
                await flag(folder, "pause")
                self.assertFalse((await call("editor_status"))["enabled"])
                await call("update_workflow", name=name, revision=rev, patch=edit, apply=True, error="暂停")
                await flag(folder, "resume")
                self.assertEqual((await call("get_canvas"))["revision"], rev)
                await call("open_workflow", name=other)
                self.assertEqual((await call("get_canvas"))["name"], other)
                await flag(folder, "new")
                new = await call("get_canvas")
                self.assertEqual(new["revision"], "")
                spec = delay_graph(new["name"])
                filled = await call("edit_canvas", name=new["name"], canvas_revision=new["canvas_revision"],
                                    patch={"add_nodes": spec["nodes"], "add_edges": spec["edges"]}, apply=True)
                first = await call("save_canvas", name=new["name"], canvas_revision=filled["canvas_revision"],
                                   revision="")
                self.assertTrue(first["saved"])
                self.assertFalse((await call("get_canvas"))["dirty"])

    async def test_fusion_status(self):
        """Actual stdio and Qt local channels, not a synthetic status object."""
        from xm_mcp.toolset import VERSION
        with patch.dict(os.environ,{"XM_TEST_FUSION":"1"}),window() as (folder,root):
            async with library_session(root) as client:
                async def status():
                    result=await client.call_tool("xm_editor_status",{})
                    self.assertFalse(result.isError,result.content)
                    return result.structuredContent
                first=await status()
                self.assertEqual(first["version"],VERSION)
                self.assertEqual(first["workspace"],{"page":"editor","module":"editor","pending_edits":False})
                await flag(folder,"fusion_run")
                run=(await status())["workspace"]
                self.assertEqual(run["module"],"run")
                self.assertIn("position_ms",run)
                self.assertFalse(run["navigation_collapsed"])
                await flag(folder,"fusion_fold")
                self.assertTrue((await status())["workspace"]["navigation_collapsed"])
                await flag(folder,"fusion_debug")
                debug=(await status())["workspace"]
                self.assertEqual((debug["page"],debug["module"],debug["navigation_module"]),("run","debug","debug"))
                self.assertTrue(debug["navigation_collapsed"])
                await flag(folder,"fusion_fold")
                self.assertFalse((await status())["workspace"]["navigation_collapsed"])
                await flag(folder,"fusion_tools")
                await flag(folder,"fusion_prefs")
                await flag(folder,"fusion_draft")
                prefs=await status()
                self.assertEqual(prefs["workspace"],{"page":"tools","module":"settings","section":"mcp","pending_edits":True})
                self.assertFalse(prefs["external_actions"])
                self.assertFalse(prefs["vision"]["enabled"])
                await flag(folder,"fusion_disconnect")
                paused=await status()
                self.assertIsNone(paused["workspace"])
                self.assertIsNone(paused["canvas"])
                self.assertFalse(paused["enabled"])
                await flag(folder,"fusion_disconnect")
                self.assertTrue((await status())["enabled"])
                self.assertFalse((folder/"unexpected_input").exists())

    async def test_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            async with library_session(folder) as client:
                result = await client.call_tool("xm_editor_status", {})
                self.assertFalse(result.structuredContent["connected"])
                self.assertTrue((await client.call_tool("xm_get_canvas", {})).isError)

    async def test_external_program_in_canvas_sequence(self):
        name = "临时白盒画布"
        with window() as (_, root):
            async with library_session(root) as client:
                async def call(method, **args):
                    return await client.call_tool("xm_" + method, {"name": name, **args})

                doc = (await call("create_workflow", graph=delay_graph(name))).structuredContent
                opened = (await call("open_workflow")).structuredContent
                position = opened["canvas_revision"]
                patch_data = {
                    "add_nodes": [{"id": 3, "type": "顺序", "params": {
                        "成员": ["系统"], "成员设置": [{"操作类型": "打开程序", "程序路径": sys.executable}]}}],
                    "add_edges": [{"from": {"node": 2, "port": "出口"}, "to": {"node": 3, "port": "入口"}}],
                }
                edit = {"canvas_revision": position, "patch": patch_data, "apply": True}
                rejected = await call("edit_canvas", **edit)
                self.assertTrue(rejected.isError)
                self.assertIn("3#1", rejected.content[0].text)
                self.assertEqual(channel.request(root, "canvas")["canvas_revision"], position)
                uses = [{"node": "3#1", "path": sys.executable, "role": "requested_app",
                         "purpose": "指定应用启动测试", "user_confirmed": True}]
                changed = await call("edit_canvas", **edit, program_uses=uses)
                self.assertFalse(changed.isError, changed.content)
                save = {"canvas_revision": changed.structuredContent["canvas_revision"], "revision": doc["revision"]}
                self.assertTrue((await call("save_canvas", **save)).isError)
                self.assertEqual(documents.read(root, name).revision, doc["revision"])
                saved = await call("save_canvas", **save, program_uses=uses)
                self.assertFalse(saved.isError, saved.content)
                self.assertTrue(saved.structuredContent["saved"])
                self.assertNotIn("user_confirmed", str(documents.read(root, name).graph))
