"""F08. Calls, step gates, offline packages and failure isolation."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from unittest.mock import patch
import asyncio
import json
import os
import threading
import unittest

from xm_mcp import workflow
from xm_mcp.simulation import CallStub,Observation,SimulatedServices,simulate,xm_simulate_workflow
from xm_mcp.test_live import window
from xm_mcp.test_stdio import library_session
from xm_mcp.whitebox import inspect_graph, require_program_uses
from mainapp.script_engine import bundle,contracts,dependencies,project
from mainapp.script_engine import DefaultNodeExecutor,ScriptSession
from mainapp.script_engine.errors import GraphCompileError
from mainapp.script_engine.services.base import RuntimeEnvironment
from mainapp.xm_control import documents
from mainapp.xm_control.stepping import StepGate


def flow(key,steps,**settings):
    nodes = [{"id":1,"type":"启停","params":{"启停控制":"直接启动"}}]
    edges = []
    prev = "启动"
    for i,step in enumerate(steps,2):
        kind,p,*port = step
        nodes.append({"id":i,"type":kind,"params":deepcopy(p)})
        edges.append({"from":dict(node=i-1,port=prev),"to":dict(node=i,port="入口")})
        prev = port[0] if port else "出口"
    return dict(nodes=nodes,edges=edges,settings=dict(workflow_id=key,**settings))


def module(name,graph):
    return dict(name=name,graph=graph)


def echo(key="echo",ms=2):
    return flow(key,[("延迟",{"时长":ms}),("返回",dict(result="完成",values={"count":{"var":"n"}}))],
                contract=dict(inputs=[dict(name="n",type="integer")],outputs=[dict(name="count",type="integer")],
                              results=["完成"]))


def delay(ms=3):
    return ("延迟",{"时长":ms})


def caller(key="echo",value=3,**kw):
    return ("调用",dict(workflow_id=key,inputs={"n":value},outputs={"count":"received"},**kw))


def reply(graph,samples=None,**kwargs):
    return xm_simulate_workflow("父图",workflow.Graph.model_validate(graph),samples,**kwargs)["report"]


def launch(graph,points=(),services=None):
    plan = workflow.compile_workflow(graph,"调试","")
    services = services or SimulatedServices({})
    session = ScriptSession(plan,DefaultNodeExecutor(services),RuntimeEnvironment("调试",""))
    gate = StepGate(graph,points,plan=plan)
    session.before_node = gate.before_node
    session.start()
    return session,gate


class CallTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"工作流库"
        self.enterContext(patch.object(workflow,"library",return_value=self.root))

    def test_distinct_receipts_and_failed_stub(self):
        nested = module("整理",echo())
        third = (*caller(value=8),"失败")
        graph = flow("root",[caller(value=3),caller(value=5),third,("返回",dict(result="已处理"))],
                    modules=[nested],contract=dict(results=["已处理"]))
        result = reply(graph,call_stubs={"4":[CallStub(status="failed",outputs={"count":999})]})
        self.assertEqual(result["state"],"COMPLETED")
        self.assertEqual(result["result"],"已处理")
        self.assertEqual([c["outputs"] for c in result["calls"]],[{"count":3},{"count":5},{}])
        self.assertEqual(len({c["call_id"] for c in result["calls"]}),3)
        self.assertEqual(result["stubbed_calls"][0]["node_id"],"4")
        self.assertEqual(result["action_count"],0)
        graph["nodes"][-1].update(type="延迟",params={"时长":1,"bindings":{"时长":"received"}})
        graph["settings"].pop("contract")
        result = reply(graph,call_stubs={"4":[CallStub(status="failed")]})
        self.assertEqual(result["state"],"FAILED")
        self.assertIn("未赋值",str(result["errors"]))

    def test_signature_results_defaults_and_sensitive_reference(self):
        inputs = [dict(name=k,type=k) for k in contracts.TYPES]
        data = dict(string="中文",integer=3,float=1.25,boolean=True,point=[5,8],rect=[0,0,30,20],
                    value={"items":[1,2]},reference="ref:凭据")
        graph = flow("root",[("返回",dict(values={key:{"var":key} for key in data}))],
                     contract=dict(inputs=inputs,outputs=inputs))
        result = reply(graph,inputs=data)
        self.assertEqual(result["outputs"]["reference"],"已隐藏")
        self.assertNotIn("ref:凭据",json.dumps(result,ensure_ascii=False))
        self.assertEqual(result["outputs"]["rect"],[0,0,30,20])
        for key,bad in (("integer",False),("reference","secret"),("point",[1]),("rect",[0,0,0,1]),
                        ("float",float("nan")),("value",{"hwnd":6})):
            with self.subTest(key=key),self.assertRaises(ValueError):
                reply(graph,inputs={**data,key:bad})
        branch = (*caller(results=["完成"]),"结果·完成")
        root = flow("root",[branch,("进度",dict(key="次数",amount=3,checkpoint_id="入口")),
                    ("返回",dict(values={"result":{"progress":"次数"}}))],
                    modules=[module("返回值",echo())],contract=dict(outputs=[dict(name="result",type="integer")]))
        result = reply(root)
        self.assertEqual(result["outputs"]["result"],3)
        self.assertEqual(result["progress"],{"次数":3})
        self.assertEqual(result["checkpoint_id"],"入口")
        self.assertEqual(result["nodes"]["4"]["skipped"],0)

    def test_diagnostics_before_running(self):
        for p,expected in (({"workflow_id":"echo"},"必填"),(caller(value=False)[1],"integer"),
                           (caller(results=["缺失"])[1],"未声明"),(caller(revision="0"*64)[1],"版本"),
                           ({"workflow_id":"missing"},"不存在")):
            graph = flow("p",[("调用",p)],modules=[module("整理",echo())])
            with self.subTest(p=p),self.assertRaisesRegex(ValueError,expected):
                reply(graph)
        graph = flow("a",[("调用",{"workflow_id":"a"})])
        with self.assertRaisesRegex(ValueError,"循环"):
            reply(graph)
        graph = flow("a",[("调用",{"workflow_id":"b"})],modules=[
            module("中间",flow("b",[("调用",{"workflow_id":"c"})])),
            module("末层",flow("c",[("调用",{"workflow_id":"a"})]))])
        with self.assertRaisesRegex(ValueError,"父图.*中间.*末层.*父图"):
            reply(graph)
        depth = flow("0",[("调用",dict(workflow_id="1"))],modules=[
            module(str(i),flow(str(i),[("调用",dict(workflow_id=str(i+1))) if i<9 else delay()])) for i in range(1,10)])
        with self.assertRaisesRegex(ValueError,"8 层"):
            reply(depth)
        bad = echo()
        bad["nodes"][0]["params"] = {"启停控制":"热键控制"}
        with self.assertRaisesRegex(ValueError,"直接启动"):
            reply(flow("p",[caller()],modules=[module("错误",bad)]))

    def test_pure_retries_total_timeout_and_no_write_replay(self):
        graph = flow("top",[caller(retries=1,retry_delay_ms=1),delay()],modules=[module("子图",echo())])
        report = reply(graph,call_stubs={"2":[CallStub(status="failed"),CallStub(status="completed",result="完成",outputs={"count":6})]})
        self.assertEqual([a["attempt"] for a in report["calls"]],[1,2])
        graph["settings"]["modules"][0]["graph"]["nodes"][1].update(type="键盘",params={"按键":"A"})
        with self.assertRaisesRegex(ValueError,"自动重试"):
            reply(graph)
        graph = flow("top",[(*caller(timeout_ms=50),"超时"),delay()],modules=[module("超时",echo(ms=30000))])
        report = reply(graph)
        self.assertEqual(report["calls"][0]["status"],"timeout")
        self.assertEqual(report["nodes"]["3"]["visits"],1)
        graph["nodes"][1]["params"].update(timeout_ms=30000)
        graph["settings"]["timeout_ms"] = 100
        t = monotonic()
        report = reply(graph)
        self.assertTrue(report["timed_out"])
        self.assertLess(monotonic()-t,2)
        self.assertLessEqual(report["calls"][0]["remaining_ms"],100)
        self.assertEqual(report["call_stack"],[])

    def test_nested_whitebox_and_permissions(self):
        cmd = {"操作类型":"打开程序","程序路径":"test-only.exe"}
        leaf = flow("child",[("顺序",{"成员":["延迟","系统"],"成员设置":[{"时长":1},cmd]})])
        graph = flow("parent",[("调用",dict(workflow_id="child"))],modules=[module("子图",leaf)])
        self.assertEqual(inspect_graph(graph)["programs"][0]["node"],"2/2#2")
        with self.assertRaisesRegex(ValueError,"2/2#2"):
            require_program_uses(graph)
        self.assertTrue(workflow.compile_workflow(graph,"父图","").writes)

    def test_progress_requires_verified_scene(self):
        from xm_mcp.test_scenes import sample
        graph = sample()
        graph["nodes"][2].update(type="进度",params={"key":"完成次数","require_scene":"network"})
        graph["nodes"][3].update(type="进度",params={"key":"完成次数","require_scene":"network"})
        for hit in (True,False):
            report = reply(graph,{"2":[Observation(scenes={"net":hit,"reward":True})]*2})
            self.assertEqual(report["progress"].get("完成次数",0),int(hit))

    def test_scoped_modules_do_not_override_sibling(self):
        workflow.publish("库内目标",flow("leaf",[delay()]))
        one = flow("one",[delay()],modules=[module("局部同名",flow("leaf",[("键盘",{"按键":"A"})]))])
        graph = flow("top",[("调用",dict(workflow_id="one")),("调用",dict(workflow_id="leaf"))],
                     modules=[module("甲",one)])
        plan = workflow.compile_workflow(graph,"根图",str(self.root/"根图"))
        self.assertFalse(plan.writes)
        self.assertEqual(plan.children["3"].script_name,"库内目标")
        items = [i.name for _,i in dependencies.walk(graph,self.root,directory=str(self.root/"根图"))]
        self.assertEqual(items,["甲","库内目标"])
        one["nodes"][1].update(type="调用",params=dict(workflow_id="leaf"))
        with self.assertRaisesRegex(GraphCompileError,"不同来源"):
            workflow.compile_workflow(graph,"根图",str(self.root/"根图"))

    def test_no_stale_scene_after_action(self):
        from xm_mcp.test_scenes import scene
        graph = flow("root",[("场景",dict(candidates=[dict(branch_id="b",scene_id="network")]),"场景·b"),
                             ("键盘",{"按键":"A"}),("进度",dict(key="已确认",require_scene="network"))],
                     scenes=[scene()])
        report = reply(graph,{"2":[Observation(scenes={"b":True})]})
        self.assertEqual(report["progress"],{})
        self.assertEqual(report["current_scene"],{})
        from xm_mcp import knowledge
        for kind in ("启停","调用","进度","返回"):
            self.assertIn("settings.contract",knowledge.card(kind)["subworkflow"])

    def test_portable_closure_renaming_and_assets(self):
        from xm_mcp.test_scenes import scene
        from mainapp.zujian import package_builder
        from PySide6.QtGui import QImage
        import ast
        public = flow("owner",[delay()],scenes=[scene()])
        workflow.publish("公共场景",public)
        assets = self.root/".xm-assets"
        assets.mkdir()
        template = assets/"按钮.png"
        image = QImage(10,10,QImage.Format_RGB32)
        image.fill(0xff739027)
        self.assertTrue(image.save(str(template)))
        leaf = flow("leaf",[("场景",dict(candidates=[dict(branch_id="b",scene_id="network",source_id="owner")] ),
                            "场景·b"),("图片",{"图片列表":[dict(saved_path=str(template),name="按钮-95")],
                                          "识别范围":"0,0,80,50"},"正则"),("返回",dict(values={"count":4}))],
                    contract=dict(outputs=[dict(name="count",type="integer")]))
        workflow.publish("子图",leaf)
        parent = flow("root",[("调用",dict(workflow_id="leaf",outputs={"count":"n"})),
                              ("返回",dict(values={"ok":{"var":"n"}}))],
                      contract=dict(outputs=[dict(name="ok",type="integer")]))
        workflow.publish("母图",parent)
        (self.root/"子图").rename(self.root/"更名")
        plan = workflow.compile_workflow(parent,"母图",str(self.root/"母图"))
        self.assertEqual(plan.children["2"].script_name,"更名")
        out = self.root.parent/"隔离运行"/"母图"
        out.parent.mkdir()
        path = bundle.standalone(plan,out)
        with self.assertRaisesRegex(ValueError,"不存在"):
            bundle.standalone(plan,out)
        restored = documents.decode(path.read_bytes())
        self.assertNotIn(str(self.root),json.dumps(restored,ensure_ascii=False))
        self.assertEqual(len(list(out.rglob("*.png"))),1)
        self.assertEqual(restored["settings"]["modules"][0]["graph"]["settings"]["scenes"][0]["scene_id"],"network")
        package_builder.write_embedded_script(str(out/"embedded_script.py"),"母图",restored,{})
        constants = [ast.literal_eval(n.value) for n in ast.parse((out/"embedded_script.py").read_text("utf-8")).body
                     if isinstance(n,ast.Assign)]
        self.assertIn(restored,constants)
        template.unlink()
        with self.assertRaises(GraphCompileError):
            workflow.compile_workflow(parent,"原图",str(self.root/"母图"))
        with patch.object(workflow,"library",return_value=out.parent):
            report = simulate("母图",restored,{"2/2":[Observation(scenes={"b":True})],
                                "2/3":[Observation(matched=True,point=[10,10])]},4000)
            self.assertEqual(report["outputs"],{"ok":4},report)
        self.assertEqual(report["action_count"],0)
        duplicate = deepcopy(restored)
        duplicate["settings"]["modules"][0]["graph"]["nodes"][1]["annotation"]="损坏"
        with self.assertRaisesRegex(GraphCompileError,"快照"):
            workflow.compile_workflow(duplicate,"损坏",str(out))

    def test_50_stops_with_nested_wait_and_no_residual(self):
        graph = flow("root",[caller()],modules=[module("等待",echo(ms=60000))])
        samples = []
        for _ in range(50):
            session,gate = launch(graph,["2/2"])
            try:
                end = monotonic()+2
                while not gate.snapshot()["waiting"] and monotonic()<end:
                    sleep(.001)
                self.assertEqual(gate.snapshot()["waiting"],["2/2"])
                before = monotonic()
                session.stop()
                self.assertTrue(session._token.is_cancelled)
                self.assertTrue(session.wait(2))
                samples.append((monotonic()-before)*1000)
                self.assertEqual(session.state,"STOPPED")
                self.assertEqual(session.group.summary()["call_stack"],[])
                self.assertFalse(session._node_active or session._node_pending or session._loop_term_stop)
                self.assertEqual(session._token.children(),())
                self.assertFalse(gate.snapshot()["waiting"])
            finally:
                session.stop()
        p95 = sorted(samples)[47]
        print("50 nested pauses to full stop P95 ms",round(p95,3),flush=True)
        self.assertLessEqual(p95,200)


def three():
    leaf = flow("leaf",[delay(),("返回",dict(values={"n":{"var":"n"}}))],
                contract=dict(inputs=[dict(name="n",type="integer")],outputs=[dict(name="n",type="integer")]))
    mid = flow("mid",[("调用",dict(workflow_id="leaf",inputs=dict(n={"var":"n"}),outputs={"n":"q"})),
                      ("返回",dict(values={"n":{"var":"q"}}))],contract=leaf["settings"]["contract"])
    return flow("root",[("调用",dict(workflow_id="mid",inputs=dict(n={"var":"n"}),outputs={"n":"q"})),
                        ("返回",dict(values={"n":{"var":"q"}}))],contract=leaf["settings"]["contract"],
                        modules=[module("第二层",mid),module("第三层",leaf)])


class LiveCalls(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"便携版调试窗口")
    async def test_step_in_out_over_and_authorization(self):
        with window() as (folder,root):
            async with library_session(root) as client:
                async def call(tool,err=None,**kwargs):
                    result = await client.call_tool("xm_"+tool,kwargs)
                    self.assertEqual(result.isError,bool(err),str(result.content[0].text)[:700])
                    if err:
                        self.assertIn(err,result.content[0].text)
                    return result.structuredContent
                name = "三层测试"
                doc = await call("create_workflow",name=name,graph=three())
                items = await call("list_subworkflows",name=name,limit=1)
                self.assertEqual(items["subworkflows"][0]["depth"],2)
                read = await call("read_workflow",name=name)
                self.assertEqual(read["dependencies"][0]["workflow_id"],"mid")
                await call("open_workflow",name=name)
                await call("run_workflow",name=name,revision=doc["revision"],err="必填")
                simulated = await call("simulate_workflow",name=name,graph=three(),inputs={"n":5})
                self.assertEqual(simulated["report"]["outputs"]["n"],5)
                for number,mode in enumerate(("step_into","step_over","stop")):
                    points = ["2"] if mode!="step_over" else ["2","2/2/2"]
                    first = await call("run_workflow",name=name,revision=doc["revision"],wait_ms=1500,
                                       breakpoints=points,inputs={"n":number+3})
                    sid = first["session_id"]
                    async def check(path=None):
                        for _ in range(100):
                            result = await call("run_status",name=name)
                            if not path and not result["active"]:
                                return result
                            entries = result["debug"]["entries"]
                            if path and entries and entries[0]["node_id"]==path:
                                return result
                            await asyncio.sleep(.02)
                        self.fail((path,result))
                    async def step(path,action):
                        state = await check(path)
                        instance = state["debug"]["entries"][0]["invocation_id"]
                        await call("debug_control",name=name,session_id=sid,action=action,invocation_id=instance)
                        return state
                    await call("debug_control",name=name,session_id=sid,action="step",invocation_id="missing",err="执行实例")
                    if mode=="step_over":
                        await step("2","step_over")
                    else:
                        await step("2","step_into")
                        await step("2/2","step_into")
                    inner = await check("2/2/2")
                    self.assertEqual(len(inner["call_stack"]),2)
                    self.assertEqual(inner["call_stack"][-1]["inputs"]["n"],number+3)
                    if mode=="stop":
                        await call("stop_workflow",name=name,session_id=sid)
                    else:
                        await step("2/2/2","step_out")
                        await step("2/3","step_out")
                        await step("3","resume")
                    result = await check()
                    self.assertEqual(result["state"],"STOPPED" if mode=="stop" else "COMPLETED",result)
                    self.assertFalse(result["call_stack"])
                    if mode!="stop":
                        self.assertEqual(result["outputs"]["n"],number+3)
                    logs = await call("run_logs",name=name,session_id=sid,node_id="2/2/2")
                    self.assertTrue(any(len(event["details"].get("call_stack",[]))==2 for event in logs["events"]))
                restricted = flow("blocked",[("调用",dict(workflow_id="input"))],
                                  modules=[module("受限",flow("input",[("鼠标",{"执行方式":"移动","移动坐标":"1,1"})]))])
                denied = await call("create_workflow",name="权限测试",graph=restricted)
                await call("run_workflow",err="外部操作",name="权限测试",revision=denied["revision"])
                self.assertFalse((await call("run_status",name="权限测试"))["active"])
                self.assertFalse((folder/"unexpected_input").exists())
