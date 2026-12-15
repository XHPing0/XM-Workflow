"""F07 scene arbitration, versioning, real MCP, authorized frames and no real inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import asyncio
import os
import unittest

from xm_mcp import workflow
from xm_mcp.editing import Patch,apply_patch
from xm_mcp.simulation import Observation,xm_simulate_workflow
from xm_mcp.test_stdio import library_session
from xm_mcp.test_live import flag,window
from xm_mcp.test_vision import target_window
from mainapp.script_engine import scenes,project
from mainapp.xm_control import documents


def scene(key="network",name="断线提示",revision=1):
    return dict(scene_id=key,name=name,revision=revision,assets=[],target_profile={},
                recognizers=[dict(type="颜色",params={"坐标":"116,76","颜色":"#2345BE"})])


def sample(*, actions=False, binding=None, owner=None):
    rows = [dict(branch_id="net",scene_id="network",priority=100,confirm_frames=2),
            dict(branch_id="reward",scene_id="reward",priority=80)]
    definitions = [scene(),scene("reward","奖励")]
    if owner:
        for r in rows:
            r["source_id"] = owner
        definitions = []
    cfg = dict(candidates=rows,poll_ms=50)
    if binding:
        cfg.update(**binding,识别模式="后台模式")
    nodes = [dict(id=1,type="启停",params={"启停控制":"直接启动"}),dict(id=2,type="场景",params=cfg)]
    edges = [{"from":{"node":1,"port":"启动"},"to":{"node":2,"port":"入口"}}]
    for i,row in enumerate(rows,3):
        if actions:
            nodes.append(dict(id=i,type="键盘",params={"按键":"A" if i==3 else "B"}))
        else:
            nodes.append(dict(id=i,type="延迟",params={"时长":10}))
        edges.append({"from":{"node":2,"port":scenes.port(row["branch_id"])},"to":{"node":i,"port":"入口"}})
    return dict(nodes=nodes,edges=edges,settings=dict(scenes=definitions))


class SceneTests(unittest.TestCase):
    def test_priority_hold_and_generation(self):
        params = sample()["nodes"][1]["params"]
        selector = scenes.Selector(params)
        both = dict(net=True,reward=True)
        self.assertEqual(selector.tick(1,0,both)["reason"],"confirming")
        self.assertEqual(selector.tick(1,400,both)["reason"],"duplicate")
        self.assertEqual(selector.tick(1,500,both,"b")["status"],"wait")
        result = selector.tick(2,600,both,"b")
        self.assertEqual(result["output_port"],"场景·net")
        self.assertEqual(result["candidates"][1]["reason"],"lower_priority")
        params["candidates"][0]["hold_ms"] = 800
        selector = scenes.Selector(params)
        for i in range(8):
            self.assertEqual(selector.tick(i,i*100,both)["status"],"wait")
        self.assertEqual(selector.tick(8,800,both)["status"],"matched")
        self.assertEqual(selector.tick(9,900,dict(net=None,reward=True))["status"],"unavailable")
        self.assertEqual(selector.tick(10,1000,both,valid=False)["reason"],"invalid_frame")
        self.assertEqual(selector.tick(11,1100,dict(net=False,reward=True))["branch_id"],"reward")

    def test_one_winner_tie_no_rewire(self):
        graph = sample(actions=True)
        rows = graph["nodes"][1]["params"]["candidates"]
        rows[0].update(confirm_frames=1,priority=80)
        for winner in ("net","reward"):
            report = xm_simulate_workflow("同级",workflow.Graph.model_validate(graph),
                                {"2":[Observation(scenes=dict(net=True,reward=True))]})["report"]
            self.assertEqual([r["branch_id"] for r in report["scenes"]],[winner])
            self.assertEqual(report["scenes"][0]["reason"],"list_order")
            self.assertEqual(report["action_count"],1)
            self.assertFalse(report["external_actions_executed"])
            rows.reverse()
        original,_ = workflow.prepare("测试",workflow.Graph.model_validate(graph))
        with self.assertRaisesRegex(ValueError,"断开连线"):
            apply_patch("测试",original,Patch(update_nodes=[dict(id=2,params=dict(candidates=rows[:1]))]))
        with self.assertRaisesRegex(ValueError,"重复"):
            scenes.validate(dict(candidates=rows*2))

    def test_loading_and_virtual_deadline(self):
        for expected,time_ms,extra in (("matched",8000,True),("timeout",15000,False)):
            samples = [Observation(t_ms=i*200,scenes={"net":False,"reward":False}) for i in range(40)]
            if extra:
                samples.append(Observation(t_ms=8000,scenes={"net":False,"reward":True}))
            report = xm_simulate_workflow("加载",workflow.Graph.model_validate(sample()),{"2":samples})["report"]
            self.assertEqual(report["state"],"COMPLETED")
            item = report["scenes"][0]
            self.assertEqual((item["status"],item["elapsed_ms"],item["retry_count"]),(expected,time_ms,0))
        invalid = sample()
        invalid["settings"]["scenes"] = []
        with self.assertRaisesRegex(ValueError,"已失效"):
            workflow.prepare("失效",workflow.Graph.model_validate(invalid))

    def test_copy_and_invalid_assets(self):
        from types import SimpleNamespace
        original = scene()
        draft = SimpleNamespace(workflow_settings=dict(scenes=[original]))
        row = {"scene_id":"network"}
        scenes.paste(draft,[row],[scene(name="其他条件")])
        self.assertNotEqual(row["scene_id"],original["scene_id"])
        self.assertEqual(len(draft.workflow_settings["scenes"]),2)
        extracted = scenes.from_card("x","判断","组合",dict(成员=["颜色","OCR"],成员设置=[
            dict(坐标="1,1",颜色="#ff0011"),dict(识别范围="10,20,40,80",识别文本="OK",正则点击=True)]))
        self.assertNotIn("正则点击",extracted["recognizers"][1]["params"])
        self.assertIsNone(scenes.combine(dict(extracted,negate=[True,False]),[
            dict(matched=None),dict(matched=True)])["matched"])
        with self.assertRaisesRegex(ValueError,"独立"):
            scenes.from_card("fake","非法","键盘",{})


class StdioScenes(unittest.IsolatedAsyncioTestCase):
    async def call(self,client,tool,error=None,**kwargs):
        result = await client.call_tool("xm_"+tool,kwargs)
        self.assertEqual(result.isError,bool(error),str(result.content[0].text)[:600])
        if error:
            self.assertIn(error,result.content[0].text)
        return result.structuredContent

    async def test_project_versions_and_stale_submission(self):
        with TemporaryDirectory(prefix="xm-scenes-") as folder:
            root = Path(folder)
            async with library_session(root) as client:
                owner = "公共场景"
                initial = await self.call(client,"create_workflow",name=owner,graph=sample())
                first = await self.call(client,"list_scenes",limit=1)
                self.assertEqual(first["next_cursor"],1)
                key = first["scenes"][0]["source_id"]
                await self.call(client,"create_workflow",name="引用",graph=sample(owner=key))
                graph = documents.read(root,"引用").graph
                frozen = workflow.compile_workflow(graph,"引用",str(root/"引用"))
                change = dict(scene_id="network",expected_revision=1,value=scene(name="更新",revision=2))
                data = dict(name=owner,revision=initial["revision"],patch=dict(scene_changes=[change]))
                preview = await self.call(client,"update_workflow",**data)
                self.assertEqual({x["name"] for x in preview["changes"]["affected"]["network"]},{owner,"引用"})
                self.assertFalse(preview["saved"])
                changed = await self.call(client,"update_workflow",**data,apply=True)
                await self.call(client,"update_workflow",error="版本已变化",**data,apply=True)
                data["revision"] = changed["revision"]
                await self.call(client,"update_workflow",error="REVISION_CONFLICT",**data,apply=True)
                self.assertEqual(frozen.scene_refs["2"]["net"][0]["revision"],1)
                self.assertEqual(workflow.compile_workflow(graph,"引用",str(root/"引用")).scene_refs["2"]["net"][0]["revision"],2)
                await self.call(client,"test_scene",error="REVISION_CONFLICT",name=owner,
                                scene_id="network",revision=1,target_id="offline",frame_id="offline")
                status = await self.call(client,"list_scenes",name=owner,query="更新")
                self.assertEqual(status["scenes"][0]["reference_count"],2)
                document = await self.call(client,"simulate_workflow",name="冲突",graph=sample(actions=True,owner=key),
                     samples={"2":[{"scenes":{"net":True,"reward":True}}]*2})
                result = document["report"]
                self.assertEqual(result["action_count"],1)
                self.assertEqual(result["scenes"][0]["branch_id"],"net")
                self.assertTrue(result["scenes"][0]["simulated"])
                (root/owner).rename(root/"公共副本")
                self.assertEqual(project.Project(root).resolve(key).name,"公共副本")

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"需要便携版识别服务")
    async def test_authorized_frame_and_live_competition(self):
        with window() as (folder,root),target_window(folder) as title:
            async with library_session(root) as client:
                await self.call(client,"test_scene",error="PERMISSION_DENIED",definition=scene(),
                                target_id="none",frame_id="none")
                await flag(folder,"observe")
                wins = await self.call(client,"list_windows",query=title)
                bound = await self.call(client,"bind_window",window_id=wins["windows"][0]["window_id"])
                target = dict(target_id=bound["target_id"])
                before = await self.call(client,"capture_window",**target)
                frame = dict(**target,frame_id=before["frame_id"])
                first = scene()
                first["recognizers"][0]["params"]["正则点击"] = True
                second = scene("reward","奖励")
                await self.call(client,"test_scene",error="FRAME_UNAVAILABLE",**target,frame_id="expired",definition=first)
                candidates = [dict(branch_id="net",definition=first,priority=100,confirm_frames=2),
                              dict(branch_id="reward",definition=second,priority=80)]
                observed = await self.call(client,"test_scene",**frame,candidates=candidates)
                self.assertFalse(observed["simulated"] or observed["external_actions_executed"])
                self.assertTrue(observed["needs_more_frames"],observed)
                self.assertEqual(observed["candidates"][0]["point"],[116,76])
                broken = scene()
                broken["assets"] = ["图片存储/missing.png"]
                pending = await self.call(client,"test_scene",**frame,definition=broken,action="start")
                for _ in range(50):
                    result = await self.call(client,"test_scene",**target,action="status",job_id=pending["job_id"])
                    if not result.get("pending"):
                        break
                    await asyncio.sleep(.02)
                self.assertEqual(result["status"],"unavailable")
                self.assertIn("error",result["candidates"][0])
                self.assertFalse(result["external_actions_executed"])
                await flag(folder,"enable_recognition")
                name = "实测场景仲裁"
                graph = sample(binding=bound["binding"])
                doc = await self.call(client,"create_workflow",name=name,graph=graph)
                await self.call(client,"open_workflow",name=name)
                result = await self.call(client,"run_workflow",name=name,revision=doc["revision"],wait_ms=5000)
                self.assertEqual(result["state"],"COMPLETED",result)
                events = (await self.call(client,"run_logs",name=name,session_id=result["session_id"]))["events"]
                end = [e["details"] for e in events if e["kind"]=="scene.end"]
                self.assertEqual(end[0].get("branch_id"),"net",end)
                self.assertEqual(end[0]["confirmed"],2)
                self.assertFalse(any(e["kind"]=="action.end" for e in events))
                self.assertNotIn("4",{e.get("node_id") for e in events})
                # A real template extracted from the synthetic window is also a safe scene input.
                crop = await self.call(client,"crop_template",**frame,rect=[109,69,142,62],name="场景标志",apply=True)
                data = scene()
                data["recognizers"] = [dict(type="图片",params={"识别范围":"0,0,400,230",
                        "图片列表":[crop["template"]],"正则点击":True})]
                result = await self.call(client,"test_scene",**frame,definition=data)
                self.assertTrue(result["matched"],result)
                self.assertIsNotNone(result["score"])
                self.assertFalse(result["external_actions_executed"])
                data["recognizers"].append(dict(type="OCR",params={"识别范围":"114,76,121,48",
                                              "识别文本":"READY","正则点击":True}))
                both = await self.call(client,"test_scene",**frame,definition=data)
                self.assertTrue(both["matched"],both)
                self.assertFalse(both["external_actions_executed"])
                self.assertNotIn("READY",str(both))
                from xm_mcp.yolo_fixture import model_bytes
                directory = root/name/"YOLO模型"/"提示"
                directory.mkdir(parents=True)
                (directory/"model.onnx").write_bytes(model_bytes())
                p = {"YOLO模型":"提示","识别范围":"10,20,100,100","正则点击":True}
                data["recognizers"] = [dict(type="YOLO",params=p)]
                detected = await self.call(client,"test_scene",**frame,name=name,definition=data)
                self.assertTrue(detected["matched"],detected)
                self.assertEqual(detected["box"],[50,65,20,10])
                self.assertAlmostEqual(detected["score"],.91,places=4)
                p["YOLO目标类别"] = ["不存在"]
                missing = await self.call(client,"test_scene",**frame,name=name,definition=data)
                self.assertEqual(missing["status"],"unavailable")
                p["YOLO模型"] = "../outside.onnx"
                refused = await self.call(client,"test_scene",**frame,name=name,definition=data)
                self.assertEqual(refused["status"],"unavailable")
                self.assertFalse(refused["external_actions_executed"])
