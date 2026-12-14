"""Real stdio client -> server -> same-user channel -> real QML window and delay engine."""
import asyncio
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from xm_mcp.test_stdio import ROOT, session
from xm_mcp.test_editing import delay_graph
from mainapp.xm_control import channel
from mainapp.xm_control.editor import external_actions


@contextmanager
def window():
    with tempfile.TemporaryDirectory(prefix="xm-control-test-") as temp:
        folder = Path(temp)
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


def library_session(root):
    bootstrap = ("import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]);"
                 "from xm_mcp import workflow, server;"
                 "workflow.library=lambda:Path(sys.argv[2]);server.server.run()")
    return session(["-c", bootstrap, str(ROOT), str(root)])


async def flag(folder, name):
    signal = folder / name
    signal.touch()
    for _ in range(100):
        if not signal.exists():
            return
        await asyncio.sleep(.02)
    raise TimeoutError(name)


class LiveTests(unittest.IsolatedAsyncioTestCase):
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

    async def test_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            async with library_session(folder) as client:
                result = await client.call_tool("xm_editor_status", {})
                self.assertFalse(result.structuredContent["connected"])
                self.assertTrue((await client.call_tool("xm_get_canvas", {})).isError)
