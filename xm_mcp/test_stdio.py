"""Run an actual MCP session against a temporary library. Never run a workflow."""
from contextlib import asynccontextmanager
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from jsonschema import Draft202012Validator
from mcp import ClientSession, StdioServerParameters, types
from xm_mcp.toolset import BASE_240, TOOL_NAMES, VERSION
from xm_mcp.workflow import MainWindow

ROOT = Path(__file__).resolve().parents[1]
GAP = {"feature": "读取浏览器当前网址", "gap": "地址栏可能只显示部分网址",
       "native_alternative": "使用 OCR 读取地址栏", "limitation": "窗口布局会影响识别"}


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
async def session(args, **callbacks):
    params = StdioServerParameters(command=sys.executable, args=["-I", "-B", "-X", "utf8", *args])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer, **callbacks) as client:
            await client.initialize()
            yield client


def library_session(root):
    # The test entry point overrides the library *only* in this child process.
    bootstrap = ("import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]);"
                 "from xm_mcp import workflow, server;"
                 "workflow.library=lambda:Path(sys.argv[2]);server.server.run()")
    return session(["-c", bootstrap, str(ROOT), str(root)])


class StdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_server_entrypoint(self):
        # Use the registered entry point for discovery. Writes stay in test_mcp's sandbox.
        async with session([str(ROOT / "xm_mcp/server.py")]) as client:
            schemas = {t.name: t.inputSchema for t in (await client.list_tools()).tools}
            self.assertEqual(set(schemas), TOOL_NAMES)
            # Validate documentation as data only. Never issue a request from an example.
            docs = ROOT / "docs"
            table = (ROOT / "xm_mcp/README.md").read_text(encoding="utf-8")
            listed = re.findall(r"^\| `(xm_[a-z0-9_]+)` \|", table, re.M)
            self.assertCountEqual(listed, schemas.keys())
            saved = json.loads((docs / "mcp-inputs-v2.14.json").read_text(encoding="utf-8"))
            saved.update(json.loads((docs / "mcp-inputs-v3.0.json").read_text(encoding="utf-8")))
            self.assertEqual(set(saved), TOOL_NAMES - BASE_240)
            # Freeze the v3.3 optional input alongside the unchanged historical manifests.
            saved["xm_recording_start"]["properties"]["lossless"]={"type":"boolean","default":False}
            lossless=schemas["xm_recording_start"]["properties"]["lossless"]
            self.assertEqual(lossless["type"],"boolean")
            self.assertIs(lossless["default"],False)
            for name, schema in saved.items():
                with self.subTest(tool=name):
                    Draft202012Validator.check_schema(schema)
                    self.assertEqual(set(schema["properties"]), set(schemas[name]["properties"]))
                    self.assertEqual(set(schema.get("required", ())), set(schemas[name].get("required", ())))
            covered = set()
            for file in ("mcp-v2.md", "monitoring.md", "mcp-v3.md"):
                contents = (docs / file).read_text(encoding="utf-8")
                for block in re.findall(r"```jsonl\n(.*?)\n```", contents, flags=re.S):
                    for row in block.splitlines():
                        data = json.loads(row)
                        name, args = data["name"], data["arguments"]
                        with self.subTest(file=file, tool=name):
                            self.assertTrue(set(args) <= schemas[name]["properties"].keys())
                            Draft202012Validator(schemas[name]).validate(args)
                            if name in saved:
                                Draft202012Validator(saved[name]).validate(args)
                                covered.add(name)
            self.assertEqual(covered, set(saved))
            catalog = await client.call_tool("xm_catalog", {})
            self.assertFalse(catalog.isError, catalog.content)
            self.assertIn("白盒优先", catalog.structuredContent["guide"][0])
            self.assertEqual(catalog.structuredContent["mcpVersion"],VERSION)
            for term in ("工作区","时间轴","权限"):
                page=await client.call_tool("xm_catalog",{"query":term})
                self.assertIn("workflow-format",{r["name"] for r in page.structuredContent["rules"]})
            center = await client.call_tool("xm_catalog", {"query":"运行中心"})
            self.assertIn("workflow-format", {r["name"] for r in center.structuredContent["rules"]})
            self.assertIn("白盒优先", catalog.structuredContent["guide"][0])

    async def test_capability_form_has_no_implicit_yes(self):
        answers = [
            (types.ElicitResult(action="decline"), "declined"),
            (types.ElicitResult(action="cancel"), "cancelled"),
            (types.ElicitResult(action="accept", content={"add_feature": False}), "declined"),
            (types.ElicitResult(action="accept", content={}), "ask_user"),
            (types.ElicitResult(action="accept", content={"add_feature": True}), "approved"),
        ]
        prompts = []

        async def answer(context, params):
            prompts.append(params)
            return answers[len(prompts) - 1][0]

        async with session([str(ROOT / "xm_mcp/server.py")], elicitation_callback=answer) as client:
            for index, (_, decision) in enumerate(answers, 1):
                reply = await client.call_tool("xm_ask_capability", GAP)
                self.assertFalse(reply.isError, reply.content)
                self.assertEqual(reply.structuredContent["decision"], decision)
                self.assertFalse(reply.structuredContent["changed"])
                self.assertEqual(len(prompts), index)
                self.assertEqual(prompts[-1].message, reply.structuredContent["question"])
                self.assertNotIn("default", prompts[-1].requestedSchema["properties"]["add_feature"])

    async def test_whitebox_stdio(self):
        with TemporaryDirectory() as temp:
            async with library_session(temp) as client:
                reply = await client.call_tool("xm_ask_capability", GAP)
                self.assertFalse(reply.isError, reply.content)
                self.assertEqual(reply.structuredContent["decision"], "ask_user")
                for value in GAP.values():
                    self.assertIn(value, reply.structuredContent["question"])
                self.assertTrue((await client.call_tool("xm_ask_capability", {**GAP, "gap": " "})).isError)
                app = {"操作类型": "打开程序", "程序路径": sys.executable}
                request = example()
                request["graph"]["nodes"][1].update(type="系统", params=app, annotation="用户已确认")
                preview = await client.call_tool("xm_validate_workflow", request)
                self.assertTrue(preview.structuredContent["whitebox"]["launcher_only"])
                self.assertEqual(preview.structuredContent["whitebox"]["status"], "review_required")
                blocked = await client.call_tool("xm_create_workflow", request)
                self.assertTrue(blocked.isError)
                self.assertIn("白盒", blocked.content[0].text)
                use = {"node": "2", "path": sys.executable, "role": "requested_app",
                       "purpose": "仅启动指定程序", "user_confirmed": True}
                for values in ({"user_confirmed": False}, {"role": "atomic_helper"}, {"node": "3"},
                               {"path": "different.exe"}, {"role": "whole_workflow"}):
                    rejected = await client.call_tool("xm_create_workflow",
                                                      {**request, "program_uses": [{**use, **values}]})
                    self.assertTrue(rejected.isError, values)
                self.assertFalse(list(Path(temp).iterdir()))
                created = await client.call_tool("xm_create_workflow", {**request, "program_uses": [use]})
                self.assertFalse(created.isError, created.content)
                self.assertEqual(created.structuredContent["whitebox"]["status"], "declared")
                self.assertFalse(created.structuredContent["executed"])
                reread = await client.call_tool("xm_read_workflow", {"name": request["name"]})
                self.assertEqual(reread.structuredContent["analysis"]["whitebox"]["status"], "review_required")
                self.assertNotIn("user_confirmed", str(reread.structuredContent["graph"]))

    async def test_mcp(self):
        with TemporaryDirectory() as temp:
            async with library_session(temp) as client:
                tools = {t.name for t in (await client.list_tools()).tools}
                self.assertEqual(tools, TOOL_NAMES)
                for fn, args in (("xm_catalog", {}), ("xm_card", {"name": "间隔延迟"}),
                                 ("xm_rule", {"name": "循环"}), ("xm_scenario", {"name": "06"}),
                                 ("xm_validate_workflow", example())):
                    result = await client.call_tool(fn, args)
                    self.assertFalse(result.isError, result.content)
                    self.assertTrue(result.structuredContent)
                    if fn == "xm_catalog":
                        self.assertEqual(result.structuredContent["mcpVersion"], VERSION)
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
