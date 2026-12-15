"""F06. Test the same reducer for a card, action setting, virtual time and actual Qt frames."""
import asyncio
import os
import time
import unittest
from tempfile import TemporaryDirectory

from xm_mcp import workflow
from xm_mcp.simulation import Observation, xm_simulate_workflow
from xm_mcp.test_stdio import library_session
from xm_mcp.test_live import flag, window
from xm_mcp.test_vision import target_window
from mainapp.script_engine.stability import Stability, Sample, validate

BASE = dict(region=[0,0,320,180])
RATES = [0,0,0,0,.30,.10,.01,.01,.01]


def graph(config, post=False, branch="出口"):
    nodes = [{"id":1,"type":"启停","params":{"启停控制":"直接启动"}},
             {"id":2,"type":"键盘" if post else "稳定",
              "params":{"按键":"A","post_wait":config} if post else config},
             {"id":3,"type":"键盘","params":{"按键":"B"}}]
    if config.get("target_node") == 4:
        nodes.append({"id":4,"type":"颜色","params":{"坐标":"116,76","颜色":"#2345BE"}})
    return {"nodes":nodes, "edges":[{"from":{"node":1,"port":"启动"},"to":{"node":2,"port":"入口"}},
                                   {"from":{"node":2,"port":branch},"to":{"node":3,"port":"入口"}}]}


def simulate(params, data, post=False, branch="出口"):
    samples = [Observation(**row) if isinstance(row,dict) else Observation(
        frame_id=i+1,t_ms=i*100,change_ratio=row) for i,row in enumerate(data)]
    result = xm_simulate_workflow("稳定测试",workflow.Graph.model_validate(graph(params, post, branch)),{"2":samples})
    if not result["passed"]:
        raise AssertionError(result)
    return result["report"]


class StableTests(unittest.TestCase):
    def test_delayed_animation_and_postwait(self):
        for post in (False,True):
            report = simulate(BASE,RATES,post)
            status = report["stability"][0]
            self.assertEqual((status["frame_id"],status["elapsed_ms"],status["confirmed"]), (9,800,3))
            self.assertEqual(status["output_port"],"出口")
            self.assertEqual(report["action_count"],1+int(post))
            self.assertFalse(report["external_actions_executed"])
            timeout = simulate(BASE,[0]*10,post,"超时")
            self.assertEqual(timeout["stability"][0]["reason"],"no_target_change")
            self.assertEqual(timeout["action_count"],1+int(post))
            error = simulate(BASE,[{"valid":False}],post,"采集失败")
            self.assertEqual(error["action_count"],1)

    def test_no_movement_visibility_and_minimum_time(self):
        status = simulate(dict(BASE,mode="stable",hold_ms=400),[0]*5)["stability"][0]
        self.assertEqual(status["frame_id"],5)
        visible = [{"target_visible":v,"change_ratio":0} for v in (True,False,True,True,True)]
        result = simulate(dict(BASE,mode="visible",target_node=4),visible)
        self.assertEqual(result["stability"][0]["frame_id"],5)
        gone = [{"target_visible":v, "change_ratio":0} for v in (False,True,False,False,False,False)]
        result = simulate(dict(BASE,mode="gone_then_stable",target_node=4),gone)
        self.assertEqual(result["stability"][0]["frame_id"],6)
        result = simulate(dict(BASE,mode="stable",target_node=4),gone)
        self.assertEqual(result["action_count"],0)

    def test_mask_union_thresholds_and_missing_reference(self):
        self.assertEqual(validate(dict(BASE,ignore=[[0,0,100,180],[80,0,40,180]])),200*180)
        for invalid in (dict(ignore=[[0,0,200,180],[180,0,140,180]]),
                        dict(ignore=[[300,0,25,40]]),dict(stable_threshold=.07),dict(hold_ms=-1),
                        dict(mode="visible"),dict(target_node=3),dict(change_threshold=0)):
            with self.subTest(fields=invalid), self.assertRaises(ValueError):
                workflow.prepare("非法",workflow.Graph.model_validate(graph(dict(BASE,**invalid))))

    def test_repeat_invalid_pause_rebind(self):
        reducer = Stability(dict(BASE,mode="stable",timeout_ms=1200))
        for frame, extra, expected in ((1,{},0),(2,{},1),(2,{},1),(3,{"valid":False},0),
                                       (4,{},0),(5,{},1),(6,{"paused":True},0),(7,{},0),(8,{},1)):
            reducer.tick(Sample(frame,frame*100,"a",change_ratio=0,**extra))
            self.assertEqual(reducer.count,expected)
        self.assertEqual(reducer.tick(Sample(9,900,"b",change_ratio=0)),"rebound")
        self.assertEqual(reducer.count,0)
        reducer.tick(Sample(10,1200,"b",change_ratio=0))
        self.assertEqual(reducer.status,"timeout")


class StabilityStdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_virtual_branch_and_schema(self):
        with TemporaryDirectory() as temp:
            async with library_session(temp) as client:
                card = await client.call_tool("xm_card",{"name":"稳定"})
                self.assertFalse(card.isError,card.content)
                self.assertIn("ignore",card.structuredContent["fields"])
                for action in (False,True):
                    run = await client.call_tool("xm_simulate_workflow",{"name":"虚拟背包",
                        "graph":graph(BASE,action),"samples":{"2":[{"frame_id":i+1,"t_ms":i*100,"change_ratio":v}
                            for i,v in enumerate(RATES)]}})
                    self.assertFalse(run.isError,run.content)
                    self.assertEqual(run.structuredContent["report"]["stability"][0]["output_port"],"出口")
                bad = await client.call_tool("xm_validate_workflow",{"name":"非法遮罩",
                    "graph":graph(dict(BASE,ignore=[BASE["region"]]))})
                self.assertTrue(bad.isError)
                self.assertIn("ignore",bad.content[0].text)

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"), "便携版帧差及合成窗口")
    async def test_real_capture_no_input_and_cancel(self):
        with window() as (folder,root), target_window(folder) as title:
            async with library_session(root) as client:
                async def call(tool, **params):
                    result = await client.call_tool("xm_"+tool, params)
                    self.assertFalse(result.isError,result.content[0].text[:300])
                    return result.structuredContent
                await flag(folder,"observe")
                await flag(folder,"enable_recognition")
                windows = await call("list_windows",query=title)
                binding = (await call("bind_window",window_id=windows["windows"][0]["window_id"]))["binding"]
                for number, (mode,stop) in enumerate((("stable",False),("change",True))):
                    config = dict(BASE,**binding,识别模式="后台模式",mode=mode,interval_ms=40,
                                  ignore=[[0,0,50,40]],timeout_ms=10000)
                    spec = graph(config)
                    spec["nodes"].pop()
                    spec["edges"].pop()
                    name = "等待实测"+str(number)
                    saved = await call("create_workflow", name=name, graph=spec)
                    await call("open_workflow", name=name)
                    result = await call("run_workflow",name=name,revision=saved["revision"],wait_ms=250 if stop else 8000)
                    sid = result["session_id"]
                    if stop:
                        self.assertTrue(result["active"])
                        await call("stop_workflow",name=name,session_id=sid)
                        for _ in range(50):
                            state = await call("run_status",name=name)
                            if not state["active"]:
                                break
                            await asyncio.sleep(.05)
                        self.assertEqual(state["state"],"STOPPED")
                    else:
                        self.assertEqual(result["state"],"COMPLETED",result)
                        rows = (await call("run_logs",name=name,session_id=sid,kind="stability.end"))["events"]
                        self.assertEqual(rows[0]["details"]["confirmed"],3)
                        self.assertGreaterEqual(rows[0]["details"]["frame_id"],4)
                spec = graph(dict(BASE,**binding,识别模式="后台模式",mode="change",interval_ms=50,timeout_ms=8000),
                             branch="采集失败")
                spec["nodes"][2].update(type="延迟",params={"时长":10})
                name = "等待窗口关闭"
                saved = await call("create_workflow",name=name,graph=spec)
                await call("open_workflow",name=name)
                active = await call("run_workflow",name=name,revision=saved["revision"],wait_ms=200)
                self.assertTrue(active["active"])
                (folder/"quit_target").touch()
                for _ in range(120):
                    state = await call("run_status",name=name)
                    if not state["active"]:
                        break
                    await asyncio.sleep(.05)
                self.assertEqual(state["state"],"COMPLETED",state)
                logs = (await call("run_logs",name=name,session_id=active["session_id"],kind="stability.end"))["events"]
                self.assertEqual(logs[-1]["details"]["output_port"],"采集失败")
