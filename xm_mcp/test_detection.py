"""Detection contracts, no player input or user workflows."""
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from xm_mcp import workflow
from xm_mcp.editing import Patch, apply_patch
from xm_mcp.simulation import Observation, xm_simulate_workflow
from xm_mcp.test_stdio import library_session
from mainapp.script_engine.cancellation import CancellationToken
from mainapp.script_engine.detection import Direction, DetectorState, one_step
from mainapp.script_engine.services.base import RuntimeEnvironment, NodeExecutionError
from mainapp.script_engine.services.recognition import RecognitionService


def direction():
    return {"侦测模式": "方向侦测", "侦测类型": "颜色", "识别范围": "10,20,200,100",
            "目标条件": {"色值": "#FF0000"}, "判定方向": "向右", "最小位移px": 0,
            "确认帧数": 1, "输出中心坐标": True, "超时模式": "限时", "超时秒数": 1}


def spec(group=False, branch="正则"):
    nodes = [{"id": 1, "type": "启停", "params": {"启停控制": "直接启动"}},
             {"id": 2, "type": "变化", "params": direction()},
             {"id": 3, "type": "鼠标", "params": {"执行方式": "移动", "使用传入参数": True,
                                                "移动坐标": "5,2"}}]
    if group:
        nodes[1].update(type="组合", params={"成员": ["变化", "颜色"], "成员设置": [
            direction(), {"坐标": "1,2", "颜色": "#FF0000"}]})
    return {"nodes": nodes, "edges": [
        {"from": {"node": 1, "port": "启动"}, "to": {"node": 2, "port": "入口"}},
        {"from": {"node": 2, "port": branch}, "to": {"node": 3, "port": "入口"}},
        {"from": {"node": 2, "port": "#1 参数" if group else "参数"}, "to": {"node": 3, "port": "参数"}}]}


class DetectionTests(unittest.TestCase):
    def test_direction_gap_duplicate_and_stationary(self):
        d = Direction()
        self.assertFalse(d.step((100, 80), "向右", 0, 1, 1))
        self.assertFalse(d.step((110, 80), "向右", 0, 1, 1))
        self.assertFalse(d.step((100, 80), "向右", 0, 1, 2))
        self.assertTrue(d.step((112, 80), "向右", 0, 1, 3))
        packet, info = d.result(direction(), True, "client")
        self.assertEqual(packet.expect_point().x, 112)
        self.assertEqual(info["previous_point"], (100, 80))
        self.assertEqual(info["dx"], 12)
        self.assertFalse(d.step(None, "向右", 0, 1, 4))
        packet, info = d.result(direction(), False, "client")
        self.assertNotIn("direction_center", packet.fields)
        self.assertIsNone(info["current_point"])
        self.assertFalse(d.step((120, 80), "向右", 0, 1, 5))

    def test_native_service_per_invocation_and_member(self):
        svc = RecognitionService()
        env = RuntimeEnvironment("方向", "")
        token = CancellationToken.root()
        with patch.object(svc, "_direction_locate_center", side_effect=[(1, 2), (2, 2), (3, 2), (9, 1)]):
            state = DetectorState()
            for expected in (False, True):
                with one_step(state):
                    result = svc._recognize_direction(direction(), env, token, None, node_id="2")
                self.assertEqual(result.matched, expected)
                self.assertEqual(state.pending, not expected)
            self.assertEqual(result.packet.expect_point().x, 12)
            self.assertEqual(result.packet.expect_point().y, 22)
            for _ in range(2):
                with one_step(DetectorState()):
                    self.assertFalse(svc._recognize_direction(direction(), env, token, None, node_id="2").matched)

    def test_appear_aliases_and_missing_image(self):
        svc = RecognitionService()
        env = RuntimeEnvironment("出现", "")
        token = CancellationToken.root()
        for value in ("出现", "目标出现"):
            params = {"目标状态": value, "侦测类型": "颜色", "识别范围": "90,60",
                      "目标条件": {"色值": "#FF0000"}, "确认帧数": 1}
            with patch.object(svc, "_color_cond_ok", return_value=True):
                self.assertTrue(svc._recognize_change(params, env, token, None).matched)
            params["目标条件"]["反向判断"] = True
            with patch("mainapp.script_engine.services.recognition._grab_pixel_color", return_value=None):
                with self.assertRaisesRegex(NodeExecutionError, "取色失败"):
                    svc._recognize_change(params, env, token, None)

    def test_no_fallback_mouse_on_negative_or_missing_position(self):
        for data in ([Observation(point=[3, 1]), Observation(visible=False)], [Observation(matched=True)]):
            report = xm_simulate_workflow("失效", workflow.Graph.model_validate(spec(branch="负则")), {"2": data})
            self.assertEqual(report["report"]["action_count"], 0)
            self.assertEqual(report["report"]["state"], "COMPLETED")
        self.assertFalse(report["passed"])
        self.assertEqual(report["report"]["missing_samples"], ["2"])

    def test_reorder_preserves_member_ports_and_rejects_dangling(self):
        graph, _ = workflow.prepare("顺序", workflow.Graph.model_validate(spec(True)))
        node = graph["nodes"][1]
        order = {key: values[::-1] for key, values in node["params"].items()}
        updated, _ = apply_patch("顺序", graph, Patch(update_nodes=[{"id": 2, "params": order}]))
        self.assertEqual(updated["edges"][2]["from"]["port"], "#2 参数")
        self.assertEqual(graph["edges"][2]["from"]["port"], "#1 参数")
        with self.assertRaisesRegex(ValueError, "仍有连线"):
            apply_patch("顺序", graph, Patch(update_nodes=[{"id": 2, "params": {
                key: values[:1] for key, values in order.items()}}]))


class StdioDetectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_stdio_composite_direction(self):
        with TemporaryDirectory() as temp:
            async with library_session(temp) as client:
                for group in (False, True):
                    samples = {"2#1" if group else "2": [
                        {"point": [100, 80], "frame_id": 1}, {"point": [112, 80], "frame_id": 2}]}
                    if group:
                        samples["2#2"] = [{"matched": True}]
                    result = await client.call_tool("xm_simulate_workflow", {
                        "name": "模拟侦测", "graph": spec(group), "samples": samples})
                    self.assertFalse(result.isError, result.content)
                    self.assertTrue(result.structuredContent["passed"], result.structuredContent)
                    report = result.structuredContent["report"]
                    self.assertEqual(report["actions"], ["鼠标"])
                    self.assertEqual(report["evidence"][-1]["dx"], 12)
                    self.assertFalse(report["external_actions_executed"])

    async def test_preview_reorder_save_and_read_member_output(self):
        with TemporaryDirectory() as temp:
            async with library_session(temp) as client:
                name = "跨版本侦测组合"
                async def invoke(tool,**args):
                    result = await client.call_tool("xm_"+tool,dict(name=name,**args))
                    self.assertFalse(result.isError,result.content)
                    return result.structuredContent
                saved = await invoke("create_workflow",graph=spec(True))
                doc = await invoke("read_workflow")
                first = doc["graph"]["nodes"][1]["params"]
                order = {k:first[k][::-1] for k in ("成员","成员设置","成员ID")}
                req = dict(revision=saved["revision"],patch={"update_nodes":[{"id":2,"params":order}]})
                rejected = await client.call_tool("xm_update_workflow",dict(name=name,**req))
                self.assertTrue(rejected.isError)
                self.assertIn("成员ID",rejected.content[0].text)
                order.update({k:first[k][::-1] for k in ("成员显示","成员批注")})
                draft = await invoke("update_workflow",**req)
                self.assertFalse(draft["saved"])
                self.assertEqual((await invoke("read_workflow"))["revision"],saved["revision"])
                changed = await invoke("update_workflow",**req,apply=True)
                latest = await invoke("read_workflow")
                self.assertEqual(latest["revision"],changed["revision"])
                ports = [e["from"]["port"] for e in latest["graph"]["edges"] if e["to"]["port"]=="参数"]
                self.assertEqual(ports,["#2 参数"])
                self.assertEqual(latest["graph"]["nodes"][1]["params"]["成员设置"][1]["最小位移px"],0)
                samples = {"2#2":[dict(point=[100,80],frame_id=1),dict(point=[112,80],frame_id=2)],
                           "2#1":[dict(matched=True)]}
                result = await invoke("debug_workflow",revision=latest["revision"],samples=samples)
                report = result["attempts"][0]["report"]
                self.assertTrue(result["passed"] and result["simulated"])
                self.assertFalse(result["executed"] or report["external_actions_executed"])
                self.assertEqual(report["actions"],["鼠标"])
                self.assertEqual(report["evidence"][-1]["dx"],12)
