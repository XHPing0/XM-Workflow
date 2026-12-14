"""Run an actual MCP session against a temporary library. Never run a workflow."""
from contextlib import asynccontextmanager
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from xm_mcp.workflow import MainWindow

ROOT = Path(__file__).resolve().parents[1]


def example():
    return {
        "name": "XM-MCP 等待示例",
        "graph": {
            "nodes": [
                {"id": 1, "type": "启停", "params": {"启停控制": "直接启动"}},
                {"id": 2, "type": "延迟", "display_name": "1 秒", "annotation": "等待 1 秒",
                 "params": {"延迟模式": "固定延迟", "时长": 1000}},
                {"id": 3, "type": "延迟", "display_name": "随机", "annotation": "随机等待 200 至 500 毫秒",
                 "params": {"延迟模式": "随机延迟", "抖动最小值": 200, "抖动最大值": 500}},
                {"id": 4, "type": "延迟", "display_name": "0.5 秒", "annotation": "最后等待半秒",
                 "params": {"延迟模式": "固定延迟", "时长": 500}},
            ],
            "edges": [{"from": {"node": i, "port": "启动" if i == 1 else "出口"},
                       "to": {"node": i + 1, "port": "入口"}} for i in (1, 2, 3)],
        },
    }


@asynccontextmanager
async def session(args):
    params = StdioServerParameters(command=sys.executable, args=["-I", "-B", "-X", "utf8", *args])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            yield client


class StdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_server_entrypoint(self):
        # Use the registered entry point for discovery. Writes stay in test_mcp's sandbox.
        async with session([str(ROOT / "xm_mcp/server.py")]) as client:
            self.assertEqual({t.name for t in (await client.list_tools()).tools}, {
                "xm_catalog", "xm_card", "xm_rule", "xm_scenario",
                "xm_validate_workflow", "xm_create_workflow",
                "xm_list_workflows", "xm_read_workflow", "xm_workflow_history",
                "xm_update_workflow", "xm_restore_workflow",
                "xm_editor_status", "xm_get_canvas", "xm_open_workflow", "xm_focus_canvas",
                "xm_canvas_preview", "xm_edit_canvas", "xm_save_canvas", "xm_undo_canvas",
                "xm_run_status", "xm_run_workflow", "xm_stop_workflow",
                "xm_run_logs", "xm_debug_control", "xm_simulate_workflow", "xm_diagnose_workflow",
                "xm_repair_workflow", "xm_debug_workflow",
                "xm_list_windows", "xm_bind_window", "xm_release_window", "xm_capture_window",
                "xm_sample_colors", "xm_crop_template", "xm_list_templates", "xm_test_card",
                "xm_compare_frames", "xm_tune_card", "xm_run_observed", "xm_record_demo", "xm_demo_to_workflow",
                "xm_optimize_node",
            })
            catalog = await client.call_tool("xm_catalog", {})
            self.assertFalse(catalog.isError, catalog.content)
            self.assertIn("启停", catalog.structuredContent["cards"])

    async def test_mcp(self):
        # The test entry point overrides the library *only* in this child process.
        with TemporaryDirectory() as temp:
            bootstrap = ("import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]);"
                         "from xm_mcp import workflow, server;"
                         "workflow.library=lambda:Path(sys.argv[2]);server.server.run()")
            async with session(["-c", bootstrap, str(ROOT), temp]) as client:
                tools = {t.name for t in (await client.list_tools()).tools}
                self.assertEqual(len(tools), 42)
                for fn, args in (("xm_catalog", {}), ("xm_card", {"name": "间隔延迟"}),
                                 ("xm_rule", {"name": "循环"}), ("xm_scenario", {"name": "06"}),
                                 ("xm_validate_workflow", example())):
                    result = await client.call_tool(fn, args)
                    self.assertFalse(result.isError, result.content)
                    self.assertTrue(result.structuredContent)
                invalid = example()
                invalid["graph"]["nodes"][1]["params"]["错别字"] = 50
                result = await client.call_tool("xm_create_workflow", invalid)
                self.assertTrue(result.isError)
                self.assertFalse(list(Path(temp).iterdir()))
                result = await client.call_tool("xm_create_workflow", example())
                self.assertFalse(result.isError, result.content)
                path = Path(result.structuredContent["file"])
                self.assertEqual(path.parent.parent, Path(temp))
                raw = path.read_bytes()
                self.assertEqual(len(MainWindow.decode_workflow(raw)["nodes"]), 4)
                self.assertTrue((await client.call_tool("xm_create_workflow", example())).isError)
                self.assertEqual(path.read_bytes(), raw)

                async def call(tool, **kwargs):
                    response = await client.call_tool(tool, {"name": example()["name"], **kwargs})
                    self.assertFalse(response.isError, response.content)
                    return response.structuredContent

                listing = await client.call_tool("xm_list_workflows", {"query": "等待"})
                self.assertEqual(listing.structuredContent["count"], 1)
                old = (await call("xm_read_workflow"))["revision"]
                self.assertEqual(result.structuredContent["revision"], old)
                patch = {"update_nodes": [{"id": 2, "params": {"时长": 247}}]}
                preview = await call("xm_update_workflow", revision=old, patch=patch)
                self.assertEqual(preview["graph"]["nodes"][1]["params"]["时长"], 247)
                self.assertEqual(path.read_bytes(), raw)
                saved = await call("xm_update_workflow", revision=old, patch=patch, apply=True)
                self.assertTrue(saved["verified"])
                self.assertEqual((await call("xm_workflow_history"))["backups"][0]["revision"], old)
                stale = await client.call_tool("xm_update_workflow", {"name": example()["name"],
                                               "revision": old, "patch": patch, "apply": True})
                self.assertTrue(stale.isError)
                await call("xm_restore_workflow", revision=saved["revision"], backup_revision=old, apply=True)
                self.assertEqual(path.read_bytes(), raw)
