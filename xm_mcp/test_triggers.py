"""F09. Trigger edges, cancellation, real stdio and synthetic input writers only."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from unittest.mock import patch
import asyncio
import os
import threading
import unittest

from . import workflow
from .test_subworkflows import flow,module,delay,reply,launch
from .test_scenes import scene
from .test_live import window,flag
from .test_stdio import library_session
from .test_vision import target_window
from .simulation import SimulatedServices,TriggerEvent,Observation
from .whitebox import require_program_uses
from mainapp.script_engine import bundle,trigger_rules
from mainapp.script_engine.action_lane import LANE
from mainapp.script_engine.services.base import ActionOutcome


def trigger(key="net",scene_id="network",**options):
    row = dict(trigger_id=key,name=key,scene_id=scene_id,enabled=True,mode="handle",confirm_frames=1,
               interval_ms=50,priority=100,handler=dict(workflow_id="recover"),resume="checkpoint",
               checkpoint_id="home",resume_scene_id="home")
    row.update(options)
    return row


def observer(key="alert",**options):
    row = dict(trigger_id=key,name="只读通知",scene_id="network",enabled=True,interval_ms=50,confirm_frames=1)
    return {**row,**options}


def event(path="3",i=1,t=0,**options):
    item = dict(before_node=path,frame_id=i,t_ms=t,scenes=dict(network=True,reward=True),
                verify=dict(t_ms=t+100,frame_id=i+1,scenes=dict(network=False,home=True,reward=False)))
    item.update(options)
    return TriggerEvent(**item)


def example(*,rules=None,handler=None,steps=None,children=()):
    return flow("root",steps or [("进度",dict(key="签到",checkpoint_id="home")),delay(3),("进度",dict(key="邮件"))],
                modules=[module("重连",flow("recover",handler or [delay()])),*children],
                scenes=[scene(),scene("home","主页"),scene("reward","奖励")],
                triggers=[trigger()] if rules is None else rules)


def wait_for(fn,timeout=3):
    end = monotonic()+timeout
    while monotonic()<end:
        if fn():
            return
        sleep(.005)
    raise AssertionError("未在期限内到达预期状态")


KEY = ("键盘",{"按键":"A"})


class TriggerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        p = patch.object(workflow,"library",return_value=self.root)
        p.start()
        self.addCleanup(p.stop)

    def test_priority_child_and_checkpoint(self):
        graph = example(rules=[trigger("other","reward",priority=10),trigger(workflow_ids=["mail"])],
                 steps=[("进度",dict(key="签到",checkpoint_id="home")),("调用",dict(workflow_id="mail"))],
                 children=[module("邮件",flow("mail",[delay(),KEY,("场景",dict(candidates=[dict(scene_id="ok",branch_id="a")]))],
                            scenes=[scene("ok","邮件验证")]))])
        result = reply(graph,{"3/4":[Observation(scenes={"a":True})]},trigger_events=[event("3/2")])
        self.assertEqual(result["state"],"COMPLETED",result)
        self.assertEqual(result["progress"],{"签到":1})
        self.assertEqual(result["action_count"],1)
        self.assertEqual([x["count"] for x in result["triggers"]],[0,1])
        self.assertTrue(any(e.get("reason")=="lower_priority" for e in result["trigger_events"]))
        verified = [e for e in result["trigger_events"] if e["phase"]=="resumed"]
        self.assertEqual([e["frame_id"] for e in verified],[2])
        self.assertFalse(result["pending_action"] or result["call_stack"] or result["input_owner"])
        self.assertEqual(result["nodes"]["3/3"]["visits"],1)

    def test_cooldown_edges_and_limit(self):
        rule = observer(repeat="edge",cooldown_ms=10000,max_runs=2)
        events = []
        for idx,t in enumerate((0,3000,11000,25000)):
            events += [event(i=idx*3+1,t=t),event(i=idx*3+2,t=t+100),event(i=idx*3+3,t=t+200,scenes=dict(network=False))]
        result = reply(example(rules=[rule]),trigger_events=events)
        self.assertEqual([e["observed_ms"] for e in result["trigger_events"] if e["phase"]=="accepted"],[0,11000])
        reasons = {e.get("reason") for e in result["trigger_events"]}
        self.assertTrue({"cooldown","limit","still_visible"}<=reasons,reasons)
        rule.update(confirm_frames=2)
        samples = [event(i=1),event(i=1,t=100),event(i=2,t=200,age_ms=900),event(i=3,t=300)]
        self.assertEqual(reply(example(rules=[rule]),trigger_events=samples)["trigger_count"],0)
        samples = [event(i=6),event(i=2,t=100)]
        self.assertEqual(reply(example(rules=[rule]),trigger_events=samples)["trigger_count"],0)
        samples.append(event(i=7,t=200))
        self.assertEqual(reply(example(rules=[rule]),trigger_events=samples)["trigger_count"],1)
        rule.update(confirm_frames=1,repeat="continuous")
        self.assertEqual(reply(example(rules=[rule]),trigger_events=[event(),event(i=2,t=11000)])["trigger_count"],2)

    def test_high_confirmation_blocks_lower_and_no_repeated_pending_action(self):
        high,lower = trigger(confirm_frames=2),trigger("reward","reward",priority=20)
        result = reply(example(rules=[lower,high]),trigger_events=[event(),event(i=2,t=80)])
        accepted = [e["trigger_id"] for e in result["trigger_events"] if e["phase"]=="accepted"]
        self.assertEqual(accepted,["net"])
        self.assertIn("higher_confirming",[e.get("reason") for e in result["trigger_events"]])
        graph = example(steps=[("进度",dict(key="签到",checkpoint_id="home")),KEY,delay(),KEY])
        result = reply(graph,trigger_events=[event("4")])
        self.assertTrue(result["needs_user"] and result["pending_action"])
        self.assertEqual(result["last_unverified"]["node_id"],"3")
        self.assertEqual(result["action_count"],1)
        self.assertFalse(result["calls"])

    def test_fail_closed_and_preflight(self):
        for e in (event("2"),event(verify=None),event(verify=dict(frame_id=1,t_ms=300,scenes={"home":True})),
                  event(i=6,verify=dict(frame_id=4,t_ms=300,scenes={"home":True,"network":False})),
                  event(verify=dict(frame_id=2,t_ms=300,scenes={"home":True,"network":True})),
                  event(verify=dict(frame_id=2,t_ms=50000,scenes={"home":True,"network":False}))):
            result = reply(example(),trigger_events=[e])
            self.assertTrue(result["needs_user"],result)
            self.assertFalse(result["timed_out"])
            self.assertNotIn("邮件",result["progress"])
        for r in (trigger(interval_ms=-1),trigger(checkpoint_id="gone"),trigger(scene_id="gone"),
                  trigger(workflow_ids=["unknown"]),trigger(repeat="continuous"),trigger(handler=dict(workflow_id="root"))):
            with self.assertRaises(ValueError):
                reply(example(rules=[r]))
        graph = example(handler=[("调用",dict(workflow_id="root"))])
        with self.assertRaisesRegex(ValueError,"循环调用.*父图.*重连.*父图"):
            reply(graph)
        graph = example(handler=[("系统",dict(操作类型="打开程序",程序路径="denied.exe"))])
        with self.assertRaisesRegex(ValueError,"tg_net/2"):
            require_program_uses(graph)
        plan = workflow.compile_workflow(example(),"运行",str(self.root/"运行"))
        restored,_ = bundle.prepare(plan)
        check = workflow.compile_workflow(restored,"运行",str(self.root/"隔离"))
        self.assertEqual(set(check.monitor_refs),{"network","home"})
        self.assertEqual(set(check.children),{"tg_net"})

    def test_self_suppression_manual_and_emergency(self):
        result = reply(example(),trigger_events=[event(),event("tg_net/2",i=2,t=100)])
        self.assertEqual(result["trigger_count"],1)
        self.assertIn("self_suppressed",[e.get("reason") for e in result["trigger_events"]])
        emergency = observer("urgent",mode="stop",scene_id="reward",priority=999)
        result = reply(example(rules=[trigger(),emergency],handler=[delay(5000)]),
                       trigger_events=[event(scenes=dict(network=True,reward=False)),event("tg_net/2",i=2,t=100)])
        self.assertEqual(result["state"],"STOPPED",result)
        self.assertFalse(result["handler"] or result["listener_active"] or result["call_stack"])
        self.assertEqual(result["input_queued"],0)
        result = reply(example(),trigger_events=[event(paused=True)])
        self.assertEqual(result["trigger_count"],0)
        self.assertIn("user_paused",[e.get("reason") for e in result["trigger_events"]])

    def test_same_scene_freezes_wait_and_manual_pause_wins(self):
        start = ("场景",dict(candidates=[dict(scene_id="home",branch_id="b")]),"场景·b")
        graph = example(steps=[start,delay(280),("进度",dict(key="完成"))],handler=[delay(180)])
        row = graph["settings"]["triggers"][0]
        row.update(resume="same_scene")
        del row["checkpoint_id"]
        for pause in (False,True):
            begin = monotonic()
            session,gate = launch(graph,services=SimulatedServices({"2":[Observation(scenes={"b":True})]}))
            try:
                wait_for(lambda: session.group.last_scene and "3" in session._node_active)
                session.control.feed(event().model_dump(exclude_none=True),live=True)
                wait_for(lambda:session.group.active)
                if pause:
                    gate.control("pause")
                    sleep(.07)
                    session.stop()
                self.assertTrue(session.wait(2))
                if pause:
                    self.assertEqual(session.state,"STOPPED")
                    self.assertTrue(gate.snapshot()["paused"])
                    self.assertFalse(session.group.progress)
                else:
                    self.assertGreater(monotonic()-begin,.42)
                    self.assertEqual(session.group.progress,{"完成":1})
                    self.assertEqual(session.state,"COMPLETED")
                self.assertEqual(session.control.sessions,{})
                self.assertFalse(session.control.worker.is_alive())
            finally:
                session.stop()

    def test_queued_click_does_not_survive_redirect(self):
        # First branch asks for an input. After restoration the new scene leads to a safe exit.
        gate = ("场景",dict(candidates=[dict(scene_id="reward",branch_id="r")],on_no_match="unknown"),"场景·r")
        graph = example(steps=[("进度",dict(key="已完成",checkpoint_id="home")),gate,KEY])
        service = SimulatedServices({"3":[Observation(scenes={"r":True}),Observation(scenes={"r":False})]})
        old = threading.Event()
        release = threading.Event()
        class Blocker(SimulatedServices):
            def execute_action(self,kind,params,env,token,packet=None):
                old.set()
                release.wait(3)
                return super().execute_action(kind,params,env,token,packet)
        other,_ = launch(flow("busy",[KEY]),services=Blocker({}))
        session = None
        try:
            self.assertTrue(old.wait(2))
            session,_ = launch(graph,services=service)
            wait_for(lambda:session.control.queued==1)
            session.control.feed(event().model_dump(exclude_none=True))
            release.set()
            self.assertTrue(session.wait(3))
            self.assertEqual(service.action_count,0)
            self.assertEqual(session.group.progress,{"已完成":1})
            self.assertEqual(service.calls["3"],2)
            self.assertEqual(session.state,"COMPLETED")
            self.assertFalse(session.control.queued)
        finally:
            release.set()
            other.stop()
            other.wait(2)
            if session:
                session.stop()
                session.wait(2)

    def test_fifty_interrupt_stops(self):
        graph = example(handler=[delay(30000)],steps=[("进度",dict(key="已签",checkpoint_id="home")),delay(30000),KEY])
        times = []
        for _ in range(50):
            service = SimulatedServices({},trigger_events=[event()])
            session,_ = launch(graph,services=service)
            try:
                wait_for(lambda:len(session.control.sessions)==2)
                before = monotonic()
                session.stop()
                self.assertTrue(session.wait(2))
                times.append((monotonic()-before)*1000)
                self.assertEqual(session.state,"STOPPED")
                self.assertFalse(service.action_count or session.control.queued or session.control.sessions)
                self.assertFalse(session.control.recovery or session.group.active or session._token.children())
                self.assertFalse(LANE.owner or LANE.waiters or LANE.held)
            finally:
                session.stop()
        p95 = sorted(times)[47]
        print("50 trigger stops P95 ms",round(p95,3),flush=True)
        self.assertLessEqual(p95,200)

    def test_exclusive_with_readers_and_revocation(self):
        class Counting(SimulatedServices):
            count = 0
            high = 0
            def execute_action(self,kind,params,env,token,packet=None):
                Counting.count += 1
                Counting.high = max(Counting.count,Counting.high)
                sleep(.06)
                Counting.count -= 1
                return super().execute_action(kind,params,env,token,packet)
        sessions = [launch(flow(str(i),[KEY,KEY]),services=Counting({}))[0] for i in range(2)]
        try:
            wait_for(lambda:Counting.count==1)
            self.assertEqual(reply(example(rules=[observer()]),trigger_events=[event()])["trigger_count"],1)
            self.assertTrue(all(s.wait(3) for s in sessions))
            self.assertTrue(all(s.executor.services.action_count==2 for s in sessions))
            self.assertEqual(Counting.high,1)
            self.assertFalse(LANE.owner or LANE.waiters or LANE.held)
        finally:
            for session in sessions:
                session.stop()
        g = example(handler=[KEY],steps=[("进度",dict(key="计数",checkpoint_id="home")),delay(800)])
        session,_ = launch(g)
        try:
            session.authorized = lambda writing:not writing
            wait_for(lambda:bool(session.group.current_checkpoint))
            session.control.feed(event().model_dump(exclude_none=True))
            self.assertTrue(session.wait(2))
            self.assertFalse(session.executor.services.action_count)
            self.assertTrue(session.control.needs_user)
        finally:
            session.stop()


class LiveTriggers(unittest.IsolatedAsyncioTestCase):
    async def call(self,client,tool,error=None,**kwargs):
        result = await client.call_tool("xm_"+tool,kwargs)
        self.assertEqual(result.isError,bool(error),str(result.content[0].text)[:850])
        if error:
            self.assertIn(error,result.content[0].text)
        return result.structuredContent

    async def test_list_preview_apply_reload_and_simulation(self):
        with TemporaryDirectory() as folder:
            async with library_session(Path(folder)) as client:
                name = "重连与奖励"
                graph = example(rules=[observer(enabled=False)])
                initial = await self.call(client,"create_workflow",name=name,graph=graph)
                info = await self.call(client,"list_triggers",name=name,enabled_only=True)
                self.assertEqual(info["total"],0)
                rules = [trigger(),observer()]
                opts = dict(name=name,revision=initial["revision"],patch={"settings":{"triggers":rules}})
                diff = await self.call(client,"update_workflow",**opts)
                self.assertEqual(diff["changes"]["triggers"]["enabled"],["net","alert"])
                self.assertFalse(diff["saved"])
                await self.call(client,"update_workflow",**opts,apply=True)
                await self.call(client,"update_workflow",**opts,apply=True,error="版本已变化")
                page = await self.call(client,"list_triggers",name=name,limit=1)
                self.assertEqual(page["next_cursor"],1)
                self.assertIsNone(page["triggers"][0]["authorized"])
                await self.call(client,"list_triggers",name=name,limit=999,error="INVALID_ARGUMENT")
                result = await self.call(client,"simulate_workflow",name="合成",graph=example(),
                                         trigger_events=[event().model_dump(exclude_none=True)])
                self.assertTrue(result["passed"],result)
                self.assertEqual(result["report"]["progress"],{"签到":1,"邮件":1})

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"合成窗口与实际订阅")
    async def test_readonly_listener_stale_session_and_revocation(self):
        with window() as (folder,root),target_window(folder) as title:
            async with library_session(root) as client:
                name = "监听目标"
                graph = flow("root",[delay(8000)],scenes=[scene()],triggers=[observer(confirm_frames=2)])
                data = await self.call(client,"create_workflow",name=name,graph=graph)
                await self.call(client,"open_workflow",name=name)
                opts = dict(name=name,revision=data["revision"])
                await self.call(client,"run_workflow",**opts,error="enabled_triggers")
                opts.update(enabled_triggers=["alert"])
                await self.call(client,"run_workflow",**opts,error="授权")
                await self.call(client,"run_workflow",**opts,target_id="missing",error="观察")
                await flag(folder,"observe")
                wins = await self.call(client,"list_windows",query=title)
                result = await self.call(client,"bind_window",window_id=wins["windows"][0]["window_id"])
                opts.update(target_id=result["target_id"])
                reply = await self.call(client,"run_workflow",**opts,wait_ms=200)
                sid = reply["session_id"]
                await self.call(client,"list_triggers",session_id="wrong",error="SESSION_MISMATCH")
                for _ in range(50):
                    current = await self.call(client,"list_triggers",session_id=sid)
                    item = current["triggers"][0]
                    if item["count"]==1:
                        break
                    await asyncio.sleep(.05)
                self.assertEqual(item["count"],1,item)
                self.assertTrue(item["authorized"])
                logs = await self.call(client,"run_logs",session_id=sid,name=name)
                self.assertTrue(any(e["kind"]=="trigger.confirmed" and e["details"].get("frame_id")
                                    for e in logs["events"]),logs)
                await flag(folder,"revoke")
                for _ in range(50):
                    current = await self.call(client,"run_status",name=name)
                    if not current["listener_active"]:
                        break
                    await asyncio.sleep(.04)
                self.assertFalse(current["listener_active"])
                after = await self.call(client,"list_triggers",session_id=sid)
                self.assertFalse(after["triggers"][0]["authorized"])
                await self.call(client,"stop_workflow",name=name,session_id=sid)
                self.assertFalse((folder/"unexpected_input").exists())

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"真实 Windows 采集与合成变色窗口")
    async def test_interrupt_recapture_then_restart_after_checkpoint(self):
        with window() as (folder,root),target_window(folder) as title:
            async with library_session(root) as client:
                await flag(folder,"observe")
                wins = await self.call(client,"list_windows",query=title)
                bound = await self.call(client,"bind_window",window_id=wins["windows"][0]["window_id"])
                graph = example(rules=[trigger(confirm_frames=2,interval_ms=70)],
                                handler=[delay(800)],steps=[("进度",dict(key="签到",checkpoint_id="home")),
                                                    delay(1600),("进度",dict(key="邮件"))])
                graph["settings"]["scenes"][0]["recognizers"][0]["params"]["颜色"] = "#D34C37"
                graph["settings"]["monitor_target"] = dict(title=title)
                name = "窗口重连"
                data = await self.call(client,"create_workflow",name=name,graph=graph)
                await self.call(client,"open_workflow",name=name)
                params = dict(name=name,revision=data["revision"],enabled_triggers=["net"],target_id=bound["target_id"])
                async def until(test):
                    for _ in range(130):
                        item = await self.call(client,"run_status",name=name)
                        if test(item):
                            return item
                        await asyncio.sleep(.04)
                    self.fail(str(item)[:850])
                for kind in ("ok","timeout","pause","stop"):
                    await flag(folder,"READY")
                    result = await self.call(client,"run_workflow",**params,wait_ms=80)
                    sid = result["session_id"]
                    await until(lambda s:s["progress"].get("签到")==1)
                    await flag(folder,"WAIT")
                    busy = await until(lambda s:s.get("handler")=="net" and s.get("call_stack"))
                    self.assertEqual(busy["call_stack"][0]["role"],"trigger")
                    if kind=="pause":
                        await self.call(client,"debug_control",name=name,session_id=sid,action="pause")
                    if kind!="timeout":
                        await flag(folder,"READY")
                    if kind in ("timeout","pause"):
                        pending = await until(lambda s:s["needs_user"])
                        self.assertTrue(pending["active"])
                        self.assertNotIn("邮件",pending["progress"])
                        self.assertEqual(pending["debug"]["paused"],kind=="pause")
                    if kind!="ok":
                        await self.call(client,"stop_workflow",name=name,session_id=sid)
                    final = await until(lambda s:not s["active"])
                    self.assertFalse(final["listener_active"] or final["input_queued"] or final["call_stack"])
                    self.assertEqual(final["trigger_count"],1)
                    if final["state"]!=("COMPLETED" if kind=="ok" else "STOPPED"):
                        trace = (await self.call(client,"run_logs",name=name,session_id=sid,limit=200))["events"]
                        print("unexpected state",kind,final,[(e["kind"],e["state"],e.get("node_id"),
                              e["details"].get("reason"),e["details"].get("cancelled")) for e in trace],flush=True)
                    self.assertEqual(final["state"],"COMPLETED" if kind=="ok" else "STOPPED")
                    self.assertEqual(final["progress"].get("签到"),1)
                    self.assertEqual(final["progress"].get("邮件",0),int(kind=="ok"))
                    rows = (await self.call(client,"run_logs",name=name,session_id=sid,limit=200))["events"]
                    selected = [e["details"] for e in rows if e["kind"]=="trigger.takeover"]
                    self.assertEqual(len(selected),1)
                    if kind=="ok":
                        evidence = next(e["details"] for e in rows if e["kind"]=="trigger.resumed")
                        self.assertGreater(evidence["frame_id"],selected[0]["frame_id"])
                        self.assertEqual(evidence["scene_id"],"home")
                    self.assertFalse((folder/"unexpected_input").exists())
