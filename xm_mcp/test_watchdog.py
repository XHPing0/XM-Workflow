"""F10. All action services in these tests are inert."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from unittest.mock import patch
import asyncio
import os
import unittest

from . import workflow
from .test_triggers import example,observer,event,wait_for,KEY
from .test_subworkflows import flow,module,delay,reply,launch
from .test_live import flag,window
from .test_vision import target_window
from .test_stdio import library_session
from .simulation import SimulatedServices,CallStub,WatchdogEvent,Observation
from .test_scenes import scene
from .whitebox import require_program_uses
from mainapp.script_engine import watchdog_rules,bundle


def rule(name,threshold,**options):
    return dict(rule_id=name,threshold=threshold,**options)


def config(*rules,**settings):
    return dict(enabled=True,rules=list(rules),**settings)


def witness(at=0,node="2",**values):
    return WatchdogEvent(before_node=node,t_ms=at,**values)


def recoverable(handler=None,**settings):
    graph = example(rules=[],handler=handler)
    recovery = dict(handler=dict(workflow_id="recover"),scene_id="network",resume="checkpoint",
                    checkpoint_id="home",resume_scene_id="home",timeout_ms=500)
    graph["settings"]["watchdog"] = config(rule("scene_cycle",3,response="recover"),
                                          recovery={**recovery,**settings})
    return graph


def oscillation():
    return [witness(i*50,"3",scene_id=key,frame_id=i+1,scenes={"network":True},
                    verify=dict(frame_id=i+2,t_ms=i*50+40,scenes={"network":False,"home":True}))
            for i,key in enumerate(["home","network"]*3)]


class SafetyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        p = patch.object(workflow,"library",return_value=self.root)
        p.start()
        self.addCleanup(p.stop)

    def test_repeated_target_denies_ninth_and_legacy_unchanged(self):
        graph = flow("root",[("进度",dict(key="签到",checkpoint_id="done"))]+[KEY]*9)
        self.assertEqual(reply(graph)["action_count"],9)
        graph["settings"]["watchdog"] = dict(enabled=True)
        result = reply(graph)
        self.assertEqual(result["action_count"],8)
        self.assertEqual(len(result["incidents"]),1)
        incident = result["incidents"][0]
        self.assertEqual(incident["rules"],["repeated_action"])
        self.assertEqual(incident["hits"][0]["value"],8)
        self.assertEqual(incident["last_progress"]["key"],"签到")
        self.assertTrue(incident["last_action"]["target"])
        self.assertTrue(result["needs_user"])
        self.assertEqual(incident["evidence"],"not_recording")
        self.assertEqual(result["input_queued"],0)
        graph["settings"]["watchdog"].update(response="log")
        result = reply(graph)
        self.assertEqual(result["action_count"],9)
        self.assertEqual([i["status"] for i in result["incidents"]],["logged"])
        graph["settings"]["watchdog"] = config(rule("repeated_action",2,node_ids=["10","11"],target="确认"))
        result = reply(graph)
        self.assertEqual(result["action_count"],9)
        self.assertEqual(result["incidents"][0]["last_action"]["target"],"确认")

    def test_action_scope_survives_concurrent_reads_and_distinguishes_buttons(self):
        from mainapp.script_engine.watch_evidence import Detector
        scoped = config(rule("repeated_action",2,target="背包",workflow_ids=["sort"]))
        detector = Detector({"watchdog":scoped})
        detector.begin("send","8/2","sort","键盘",{})
        for button in ("A","B","A"):
            detector.sent("键盘","8/2","sort",{"按键":button},None,"send")
            self.assertFalse(detector.alarms())
        detector.sent("键盘","8/2","sort",{"按键":"A"},None,"send")
        detector.begin("read","7/2","other","场景",{},bounded=True)
        self.assertFalse(detector.alarms(defer_action=True))
        hit, = detector.alarms()
        self.assertEqual(hit["node_id"],"8/2")
        self.assertEqual(hit["value"],2)
        self.assertEqual(detector.operation["invocation_id"],"send")
        detector.progress(1)
        self.assertFalse(detector.alarms())
        detector.begin("loop","8/2","sort","键盘",{},bounded=True)
        for _ in range(3):
            detector.sent("键盘","8/2","sort",{"按键":"A"},None,"loop")
            detector.begin("read","7/2","other","场景",{})
            self.assertFalse(detector.alarms())

    def test_abab_and_independent_progress(self):
        graph = recoverable()
        graph["settings"]["watchdog"] = config(rule("scene_cycle",3))
        result = reply(graph,watchdog_events=oscillation())
        self.assertEqual(len(result["incidents"]),1)
        self.assertEqual(result["incidents"][0]["sequence"],["home","network"]*3)
        self.assertNotIn("邮件",result["progress"])
        # One image cannot demonstrate three complete round trips. New streams start a new sequence.
        for frame_ids in ([1]*6,[5,4,3,2,1,0],[1,2,3,1,2,3]):
            events = oscillation()
            for i,n in enumerate(frame_ids):
                events[i].frame_id = n
                if frame_ids[-1]==3 and i>=3:
                    events[i].stream_id = "rebound"
            self.assertFalse(reply(graph,watchdog_events=events)["incidents"])
        steps = []
        samples = {}
        for i,key in enumerate(["A","B"]*3):
            samples[str(len(steps)+2)] = [Observation(scenes={"b":True},frame_id=i+1)]
            steps.append(("场景",dict(candidates=[dict(scene_id=key,branch_id="b")]),"场景·b"))
            if key=="B":
                steps.append(("进度",dict(key="结算",require_scene="B")))
        graph = flow("trial",steps,watchdog=config(rule("scene_cycle",3)),scenes=[scene("A"),scene("B")])
        self.assertEqual(len(reply(graph,samples)["incidents"]),0)
        result = reply(graph,samples)
        self.assertEqual(result["progress"]["结算"],3)
        self.assertEqual(result["state"],"COMPLETED")
        result = reply(flow("root",[delay(160)],watchdog=config(rule("no_progress",75))))
        self.assertFalse(result["incidents"])

    def test_merge_lost_window_and_diagnostics(self):
        g = flow("root",[("颜色",{"坐标":"1,1","颜色":"#123456"},"正则"),KEY],
                 watchdog=config(rule("window_invalid",1),rule("no_progress",800),
                                 rule("recognition_failed",1,node_ids=["2"])))
        result = reply(g,watchdog_events=[witness(800,required_hit=False,window_invalid=True)])
        self.assertEqual(result["action_count"],0)
        self.assertEqual(len(result["incidents"]),1)
        item = result["incidents"][0]
        self.assertEqual(item["rule_id"],"window_invalid")
        self.assertEqual(set(item["rules"]),{"window_invalid","no_progress","recognition_failed"})
        self.assertTrue(item["event_seq"])

    def test_new_frame_recovery_failure_timeout_and_stop(self):
        ok = reply(recoverable(),watchdog_events=oscillation())
        self.assertEqual(ok["progress"],{"签到":1,"邮件":1})
        self.assertEqual(ok["incidents"][0]["status"],"recovered")
        self.assertEqual(ok["incidents"][0]["attempts"],1)
        self.assertEqual(ok["incidents"][0]["verified_frame"]["frame_id"],7)
        for defect in ("handler_failure","timeout","no_success","missing_evidence","wrong_stream",
                       "same_frame","backwards_frame","missing_frame","old"):
            with self.subTest(defect=defect):
                samples = oscillation()
                kwargs = {}
                if defect=="handler_failure":
                    kwargs["call_stubs"] = {"wd_recovery":[CallStub(status="failed")]}
                elif defect=="no_success":
                    samples[-1].verify.scenes = {"network":True,"home":False}
                elif defect=="missing_evidence":
                    samples[-1].scenes = {}
                elif defect=="wrong_stream":
                    samples[-1].verify.stream_id = "other"
                elif defect=="same_frame":
                    samples[-1].verify.frame_id = samples[-1].frame_id
                elif defect=="backwards_frame":
                    samples[-1].verify.frame_id = 1
                elif defect=="missing_frame":
                    samples[-1].frame_id = None
                elif defect=="old":
                    samples[-1].age_ms = 6000
                g = recoverable([delay(5000)],timeout_ms=60) if defect=="timeout" else recoverable()
                start = monotonic()
                result = reply(g,watchdog_events=samples,**kwargs)
                self.assertLess(monotonic()-start,2)
                incident = result["incidents"][0]
                self.assertEqual(incident["status"],"waiting",result)
                self.assertEqual(incident["recovery_result"],"timeout" if defect=="timeout" else "failed")
                self.assertLessEqual(incident["attempts"],1)
                self.assertNotIn("邮件",result["progress"])
        service = SimulatedServices({},watchdog_events=oscillation())
        session,_ = launch(recoverable([delay(10000)],timeout_ms=30000),services=service)
        try:
            wait_for(lambda:session.group.active)
            session.stop()
            self.assertTrue(session.wait(2))
            self.assertEqual(session.control.records[-1]["status"],"cancelled")
            self.assertFalse(session.control.sessions or session.control.queued or session.group.active)
        finally:
            session.stop()

    def test_pause_excludes_three_minutes_and_missing_receipt(self):
        g = flow("root",[KEY,KEY],watchdog=config(rule("no_progress",1000)))
        samples = [witness(0,"3",paused=True),witness(180000,"3",paused=False),witness(180100,"3")]
        result = reply(g,watchdog_events=samples)
        self.assertEqual(result["watchdog"]["effective_ms"],100)
        self.assertFalse(result["incidents"])
        samples.append(witness(181100,"3",ack_missing=True))
        result = reply(g,watchdog_events=samples)
        self.assertEqual(result["action_count"],1)
        self.assertTrue(result["pending_action"])
        self.assertEqual(result["incidents"][0]["rules"],["no_progress"])
        self.assertEqual(result["incidents"][0]["last_action"]["node_id"],"2")

    def test_missing_and_recursive_recovery_and_program_preflight(self):
        for opt in (dict(attempts=0),dict(timeout_ms=0),dict(cooldown_ms=-1),dict(handler=dict(workflow_id="unknown")),
                    dict(checkpoint_id="old"),dict(resume_scene_id="old")):
            with self.subTest(opt=opt),self.assertRaises(ValueError):
                reply(recoverable(**opt))
        with self.assertRaisesRegex(ValueError,"循环"):
            reply(recoverable([("调用",dict(workflow_id="root"))]))
        with self.assertRaisesRegex(ValueError,"不能自动重试"):
            reply(recoverable([KEY],attempts=2))
        for options in (rule("scene_cycle",0),rule("invalid",10),rule("repeated_node",2,node_ids=["4/6"])):
            with self.assertRaises(ValueError):
                reply(flow("root",[delay()],watchdog=config(options)))
        g = recoverable([("系统",dict(操作类型="打开程序",程序路径="never.exe"))])
        with self.assertRaisesRegex(ValueError,"wd_recovery/2"):
            require_program_uses(g)
        frozen,_ = bundle.prepare(workflow.compile_workflow(recoverable(),"示例",str(self.root/"示例")))
        check = workflow.compile_workflow(frozen,"独立",str(self.root/"独立"))
        self.assertEqual(set(check.monitor_refs),{"network","home"})
        self.assertEqual(set(check.children),{"wd_recovery"})

    def test_resolved_waits_do_not_consume_progress_budget_or_extend_node_limit(self):
        from datetime import datetime,timedelta
        from xm_mcp import knowledge

        def successful(report):
            self.assertEqual(report["state"],"COMPLETED",report["incidents"])
            self.assertFalse(report["incidents"])
            self.assertGreaterEqual(report["watchdog"]["effective_ms"],280)

        monitor = config(rule("no_progress",120))
        jitter = {"延迟模式":"随机延迟","抖动最小值":320,"抖动最大值":320}
        for step in (("延迟",jitter),("顺序",{"成员":["延迟","延迟"],"成员设置":[jitter,jitter]})):
            successful(reply(flow("root",[step],watchdog=monitor)))
        graph = knowledge.scenario("08")["graph"]
        graph["settings"]["watchdog"] = monitor
        graph["nodes"][3]["params"]["备用时长"] = 320
        for text,fallback in (("00:00:01",False),("未识别",True)):
            report = reply(graph,{"2":[Observation(text=text)]})
            successful(report)
            self.assertEqual(report["nodes"]["4"]["last"]["used_fallback"],fallback)
            self.assertEqual(report["action_count"],1)

        absolute = flow("root",[("延迟",{"延迟模式":"指定时间","目标时间":"12:00:01"})],watchdog=monitor)
        class Clock(datetime):
            @classmethod
            def now(cls):
                return datetime(2026,1,1,12,0,0,640000)+timedelta(seconds=monotonic()-origin)
        with patch("mainapp.script_engine.time_parameters.datetime",Clock):
            origin = monotonic()
            successful(reply(absolute))
        guard = config(rule("no_progress",60),rule("node_timeout",140))
        blocked = reply(flow("root",[("延迟",jitter),KEY],watchdog=guard))
        self.assertEqual(blocked["incidents"][0]["rules"],["node_timeout"])
        self.assertEqual(blocked["action_count"],0)

    def test_clock_limits_and_sliding_p95(self):
        for key in ("node_timeout","workflow_timeout","call_timeout"):
            with self.subTest(key=key):
                if key=="call_timeout":
                    graph = flow("root",[("调用",dict(workflow_id="slow"))],
                                 modules=[module("等待",flow("slow",[delay(10000)]))])
                else:
                    graph = flow("root",[delay(10000)])
                graph["settings"]["watchdog"] = config(rule(key,100))
                start = monotonic()
                result = reply(graph)
                self.assertLess(monotonic()-start,2)
                self.assertEqual(result["incidents"][0]["rule_id"],key)
                self.assertFalse(result["timed_out"])
        graph = flow("root",[delay()],watchdog=config(rule("performance",120,window=4,min_samples=4,consecutive=2)))
        events = [witness(i*10,latency_ms=n) for i,n in enumerate([50,40,500,40,55])]
        self.assertFalse(reply(graph,watchdog_events=events[:4])["incidents"])
        result = reply(graph,watchdog_events=events)
        self.assertEqual(result["incidents"][0]["status"],"logged")
        self.assertEqual(result["watchdog"]["counters"]["performance"],500)
        self.assertEqual(result["state"],"COMPLETED")

    def test_hard_deadline_during_wait_pause_or_recovery_has_priority(self):
        for paused in (False,True):
            g = flow("root",[delay(8000),KEY],timeout_ms=230,watchdog=config(rule("workflow_timeout",8000)))
            service = SimulatedServices({})
            session,gate = launch(g,points=[2] if paused else [],services=service)
            self.assertTrue(session.wait(2))
            self.assertTrue(session.deadline_expired)
            self.assertEqual(service.action_count,0)
            self.assertEqual(session.state,"STOPPED")
            incident, = session.control.records
            self.assertEqual(incident["status"],"stopped")
            self.assertEqual(incident["rule_id"],"workflow_timeout")
            self.assertEqual(incident["hits"][0]["threshold"],230)
            self.assertEqual(incident["attempts"],0)
            self.assertTrue(incident["hard_deadline"])
        g = recoverable([delay(5000),KEY],timeout_ms=10000)
        g["settings"]["timeout_ms"] = 420
        service = SimulatedServices({},watchdog_events=oscillation())
        session,_ = launch(g,services=service)
        self.assertTrue(session.wait(2))
        self.assertEqual(service.action_count,0)
        self.assertFalse(session.group.active)
        self.assertFalse(session.control.sessions)
        self.assertTrue(session.deadline_expired)
        record, = session.control.records
        self.assertIn("workflow_timeout",record["rules"])
        self.assertTrue(record["hard_deadline"])
        self.assertEqual(record["status"],"stopped")
        self.assertEqual(record["attempts"],1)

    def test_status_distinguishes_actual_and_configured_call_budget(self):
        g = flow("root",[("调用",dict(workflow_id="slow",timeout_ms=6000))],
                 modules=[module("受限子流程",flow("slow",[delay(8000)],timeout_ms=3000))],
                 watchdog=config(rule("call_timeout",20000)))
        session,_ = launch(g)
        try:
            wait_for(lambda:len(session.control.detector.running)>=2)
            items = session.control.status()["active_nodes"]
            call = next(n for n in items if n["kind"]=="调用")
            self.assertGreater(call["rule_remaining_ms"],15000)
            self.assertLessEqual(call["remaining_ms"],3000)
            self.assertNotIn("deadline",call)
        finally:
            session.stop()
            self.assertTrue(session.wait(2))

    def test_capture_unavailable_is_not_a_required_miss(self):
        graph = flow("root",[("颜色",{"坐标":"1,1","颜色":"#123456"},"正则"),KEY],
                     watchdog=config(rule("capture_unavailable",400),rule("recognition_failed",1,node_ids=["2"])))
        result = reply(graph,watchdog_events=[witness(capture_ok=False),witness(401,capture_ok=False)])
        self.assertEqual(result["incidents"][0]["rules"],["capture_unavailable"])
        self.assertFalse(result["action_count"])

    def test_monitor_recovers_after_transient_capture_and_bounds_a_long_gap(self):
        from PySide6.QtGui import QImage,QColor
        from mainapp.script_engine import ScriptSession,DefaultNodeExecutor
        from mainapp.script_engine.services import shared
        from mainapp.script_engine.services.base import RuntimeEnvironment
        from mainapp.script_engine.framehub import Source,Unavailable
        image = QImage(280,156,QImage.Format_RGB32)
        image.fill(QColor("#2345BE"))
        for permanent in (False,True):
            tries = []
            def capture():
                tries.append(monotonic())
                if permanent or len(tries)<3:
                    raise Unavailable("temporary sample gap")
                return image,"only-test"
            source = Source((7,"test"),(1,),(0,0,280,156),96,"client",capture)
            graph = flow("root",[delay(600)],scenes=[scene()],triggers=[observer()],
                         watchdog=config(rule("capture_unavailable",300)))
            plan = workflow.compile_workflow(graph,"采集异常",str(self.root/"测试"))
            service = SimulatedServices({})
            service.simulation_only = False
            runtime = RuntimeEnvironment("采集异常",str(self.root/"测试"),target_window={"hwnd":7})
            run = ScriptSession(plan,DefaultNodeExecutor(service),runtime)
            with patch.object(shared,"window_source",return_value=source):
                run.start()
                try:
                    if permanent:
                        wait_for(lambda:run.control.needs_user)
                        self.assertEqual(len(run.control.records),1)
                        self.assertEqual(run.control.records[0]["rule_id"],"capture_unavailable")
                    else:
                        self.assertTrue(run.wait(3))
                        self.assertEqual(run.group.summary()["trigger_count"],1)
                        self.assertEqual(run.state,"COMPLETED")
                        self.assertFalse(run.control.records)
                    self.assertGreater(len(tries),2)
                finally:
                    run.stop()
                    self.assertTrue(run.wait(2))
                    self.assertFalse(run.framehub.status()["subscribers"])

    def test_journal_quota_fault_and_offline_reopen(self):
        from mainapp.xm_control.history import Library,options
        from mainapp.xm_control.incidents import Journal
        from mainapp.xm_control.recorder import Recorder
        from mainapp.script_engine.framehub import Source
        from mainapp.script_engine import ScriptSession,DefaultNodeExecutor
        from mainapp.script_engine.services.base import RuntimeEnvironment
        from PySide6.QtGui import QImage
        art = QImage(64,48,QImage.Format_RGB32)
        art.fill(0xff345678)
        src = Source((1,"fixture"),("synthetic",),(0,0,64,48),96,"client",lambda:(art,"test"))
        lib = Library(self.root/"历史")
        graph = flow("root",[KEY]*9,watchdog=dict(enabled=True))
        plan = workflow.compile_workflow(graph,"故障","")
        store = Journal(self.root)
        try:
            for quota,expected in ((None,"not_recording"),(1024,"quota_exhausted"),(16*1024**2,"playback_available")):
                session = ScriptSession(plan,DefaultNodeExecutor(SimulatedServices({})),RuntimeEnvironment("故障",""))
                item = None
                if quota:
                    item = Recorder(lib,session,src,options([64,48],mode="incident",quota_bytes=quota))
                    item.start(capture=False)
                    if quota==1024:
                        self.assertTrue(item.done.wait(2))
                    else:
                        self.assertTrue(item.ready.wait(2))
                        item.sample(session.framehub.get(src)[0])
                    session.emitter.subscribe(item.observe)
                session.emitter.subscribe(lambda e:store.observe(e,item))
                session.start()
                self.assertTrue(session.wait(2))
                if item:
                    self.assertTrue(item.done.wait(3))
                    store.sealed(item)
                rows = store.query(session_id=session.session_id)
                self.assertEqual(rows["total"],1)
                record = rows["incidents"][0]
                self.assertEqual(record["evidence"],expected,record)
                if expected=="playback_available":
                    self.assertEqual(record["recording_id"],item.key)
                    with lib.open(item.key) as (db,info):
                        self.assertEqual(info["incidents"],1)
                        self.assertEqual(db.execute("select count(*) from pins").fetchone()[0],1)
        finally:
            store.close()
        again = Journal(self.root)
        self.assertEqual(again.query()["total"],3)
        self.assertEqual(again.query(limit=1)["next_cursor"],1)
        self.assertEqual(again.query(rule_id="repeated_action",status="waiting")["total"],3)
        self.assertEqual(again.query(created_to=1)["total"],0)
        history = again.query(recording_id=item.key,library=lib)["incidents"][0]
        self.assertIn("timeline",history["next_actions"])
        self.assertNotIn("check_session",history["next_actions"])
        self.assertEqual(history["session_state"],"STOPPED")
        other = Library(self.root/"另一个历史目录")
        gone = again.query(recording_id=item.key,library=other)["incidents"][0]
        self.assertNotIn("timeline",gone["next_actions"])
        self.assertEqual(gone["evidence"],"recording_unavailable")
        self.assertEqual(again.query(recording_id=item.key,library=lib)["incidents"][0]["evidence"],
                         "playback_available")
        self.assertFalse(again.error)
        again.close()
        self.assertFalse(list(self.root.glob("*.tmp")))
        import json
        invalid = dict(history,created_at=1e35)
        again.path.write_text(json.dumps(dict(schema=1,items=[history,invalid])),encoding="utf-8")
        bad = Journal(self.root)
        self.assertTrue(bad.query()["warning"])
        self.assertFalse(bad.items)
        bad.close()


class LiveWatchdog(unittest.IsolatedAsyncioTestCase):
    async def call(self,client,tool,error=None,**kwargs):
        result = await client.call_tool("xm_"+tool,kwargs)
        self.assertEqual(result.isError,bool(error),str(result.content[0].text)[:900])
        if error:
            self.assertIn(error,result.content[0].text)
        return result.structuredContent

    async def until(self,fn,pred):
        for _ in range(150):
            state = await fn()
            if pred(state):
                return state
            await asyncio.sleep(.04)
        self.fail(str(state)[:950])

    async def test_policy_draft_reject_stale_and_debug(self):
        with TemporaryDirectory() as folder:
            async with library_session(Path(folder)) as client:
                name = "监护策略预览"
                graph = recoverable()
                policy = graph["settings"].pop("watchdog")
                saved = await self.call(client,"create_workflow",name=name,graph=graph)
                opts = dict(name=name,revision=saved["revision"],patch={"settings":{"watchdog":policy}})
                diff = await self.call(client,"update_workflow",**opts)
                self.assertFalse(diff["saved"])
                draft = diff["changes"]["watchdog"]
                self.assertEqual(draft["apply"],"next_session")
                self.assertEqual(draft["rules"][0]["response"],"recover")
                self.assertEqual(draft["recovery"]["handler"]["workflow_id"],"recover")
                self.assertTrue(draft["enabled"] and draft["watch_window"])
                bad = deepcopy(opts)
                bad["patch"]["settings"]["watchdog"]["rules"][0]["threshold"] = -2
                await self.call(client,"update_workflow",error="threshold",**bad)
                bad = deepcopy(opts)
                bad["patch"]["settings"]["watchdog"]["recovery"]["handler"]["workflow_id"] = "root"
                self.assertTrue((await client.call_tool("xm_update_workflow",bad)).isError)
                saved = await self.call(client,"update_workflow",**opts,apply=True)
                await self.call(client,"update_workflow",**opts,apply=True,error="版本已变化")
                test = dict(name=name,revision=saved["revision"],
                            watchdog_events=[e.model_dump(exclude_none=True) for e in oscillation()])
                await self.call(client,"debug_workflow",mode="live",error="监护事件",**test)
                debug = await self.call(client,"debug_workflow",**test)
                self.assertFalse(debug["executed"] or debug["saved"])
                self.assertEqual(debug["attempts"][0]["report"]["incidents"][0]["attempts"],1)

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"真实窗口绑定与权限变化")
    async def test_watch_target_change_and_permission_revocation(self):
        with window() as (folder,root),target_window(folder) as title:
            async with library_session(root) as client:
                async def call(tool,**kwargs):
                    return await self.call(client,tool,**kwargs)
                name = "失效即暂停"
                policy = config(rule("window_invalid",1),watch_window=True)
                graph = flow("root",[delay(6000)],watchdog=policy)
                saved = await call("create_workflow",name=name,graph=graph)
                opts = dict(name=name,revision=saved["revision"])
                await call("open_workflow",name=name)
                await call("run_workflow",error="授权",**opts)
                for cause in ("RESIZE","revoke"):
                    await flag(folder,"observe")
                    windows = await call("list_windows",query=title)
                    bound = await call("bind_window",window_id=windows["windows"][0]["window_id"])
                    run = await call("run_workflow",target_id=bound["target_id"],wait_ms=120,**opts)
                    sid = run["session_id"]
                    self.assertTrue((await call("watchdog_status",session_id=sid))["watch_window"])
                    await flag(folder,cause)
                    await self.until(lambda:call("run_status",name=name),lambda r:r.get("needs_user"))
                    record = await call("list_incidents",session_id=sid)
                    self.assertEqual(record["total"],1)
                    self.assertEqual(record["incidents"][0]["rule_id"],"window_invalid")
                    self.assertEqual(record["incidents"][0]["evidence"],"not_recording")
                    await call("stop_workflow",name=name,session_id=sid)
                    await self.until(lambda:call("run_status",name=name),lambda r:not r["active"])
                    self.assertFalse((folder/"unexpected_input").exists())

    @unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"Windows 测试窗口和录制")
    async def test_real_stdio_marker_lookup_and_read_authorization(self):
        with window() as (folder,root),target_window(folder) as title:
            async with library_session(root) as client:
                async def call(tool,**kwargs):
                    return await self.call(client,tool,**kwargs)
                name = "故障时间线"
                graph = flow("root",[delay(800),delay()],watchdog=config(rule("node_timeout",480)))
                saved = await call("create_workflow",name=name,graph=graph)
                await call("watchdog_status",session_id="old",error="SESSION_MISMATCH")
                await call("list_incidents",cursor=-1,error="INVALID_ARGUMENT")
                await flag(folder,"observe")
                windows = await call("list_windows",query=title)
                bound = await call("bind_window",window_id=windows["windows"][0]["window_id"])
                await flag(folder,"allow_record")
                await call("open_workflow",name=name)
                running = await call("run_workflow",name=name,revision=saved["revision"],breakpoints=[2],wait_ms=200)
                sid = running["session_id"]
                current = await call("watchdog_status",session_id=sid)
                self.assertEqual(current["state"],"paused")
                info = await call("recording_start",session_id=sid,target_id=bound["target_id"],mode="incident",
                                  pre_seconds=2,post_seconds=2,keep_evidence=True)
                key = info["recording_id"]
                await asyncio.sleep(.6)
                self.assertFalse((await call("list_incidents",session_id=sid))["incidents"])
                await call("debug_control",name=name,session_id=sid,action="resume")
                await self.until(lambda:call("run_status",name=name),lambda r:r.get("needs_user"))
                status = await call("watchdog_status",session_id=sid)
                self.assertEqual(status["state"],"waiting",status)
                rows = await call("list_incidents",session_id=sid,recording_id=key,rule_id="node_timeout")
                self.assertEqual(rows["total"],1)
                item = rows["incidents"][0]
                self.assertEqual(status["incident_id"],item["incident_id"])
                self.assertEqual(item["node_id"],"2")
                await call("stop_workflow",name=name,session_id=sid)
                await self.until(lambda:call("editor_status"),lambda x:not x["recording"]["current"]["active"])
                checked = await call("list_incidents",incident_id=item["incident_id"])
                self.assertEqual(checked["incidents"][0]["evidence"],"playback_available")
                notes = await call("diagnose_workflow",name=name,incident_id=item["incident_id"])
                self.assertFalse(notes["can_apply"])
                self.assertTrue({"facts","inference","gaps"}<=notes["incidents"][0].keys())
                events = await call("get_timeline",recording_id=key,kinds=["watchdog.incident"])
                trigger = next(x for x in events["events"] if x.get("seq")==item["event_seq"])
                self.assertEqual(trigger["details"]["rule_id"],"node_timeout")
                self.assertFalse(events["detailed"])
                await call("get_recording_frame",recording_id=key,event_seq=item["event_seq"],error="PERMISSION_DENIED")
                await flag(folder,"history_read")
                shot = await client.call_tool("xm_get_recording_frame",{"recording_id":key,"event_seq":item["event_seq"]})
                self.assertFalse(shot.isError,shot.content[0].text[:400] if shot.isError else "")
                self.assertTrue(any(c.type=="image" for c in shot.content))
                self.assertFalse((folder/"unexpected_input").exists())
