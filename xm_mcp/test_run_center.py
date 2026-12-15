"""Integration contract for the read-only run center and exact-session actions."""
import asyncio
import json
from types import SimpleNamespace
import unittest

from .test_editing import delay_graph
from .test_live import window, flag
from .test_stdio import library_session
from mainapp.xm_control.run_overview import RunIndex
from mainapp.xm_control.trace import Trace


class CenterTests(unittest.IsolatedAsyncioTestCase):
    def test_bounded_rows_concurrency_and_private_values(self):
        index = RunIndex(capacity=3, rows=4)
        manager = SimpleNamespace(session_by_id=lambda sid: None)
        controls = SimpleNamespace(manager=manager, recordings=SimpleNamespace(active=None),
                                   incidents=SimpleNamespace(query=lambda **kw: dict(total=0, incidents=[])),
                                   performance=SimpleNamespace(enabled=False))
        trace = Trace()

        def send(sid, seq, kind="state", state="RUNNING", invocation=None):
            event = SimpleNamespace(script_name="同名", session_id=sid, kind=kind, state=state, seq=seq,
                                    t_ms=seq*100., invocation_id=invocation, node_id="8/12", card_id="等待",
                                    timestamp=10., message="私有提示", details=dict(value="私有输出",
                                    inputs={"token":"私有参数"}, key="私有按键", path="私有路径", frame_id=24))
            index.observe(trace.observe(event), manager)

        send("running", 1)
        for n in range(2, 20):
            send("running", n, "node_started", invocation=str(n))
            send("running", n+30, "node_finished", invocation=str(n))
        send("running", 55, "node_started", invocation="a")
        send("running", 56, "node_started", invocation="b")
        send("running", 57, "node_failed", invocation="b")
        for n in range(10):
            send(str(n), 1, state="COMPLETED")
        result = index.read(controls)
        self.assertEqual(result["session_id"], "running")
        self.assertEqual([r["invocation_id"] for r in result["nodes"]], ["a"])
        self.assertEqual(len(result["events"]), 4)
        self.assertEqual(len(result["sessions"]), 3)
        self.assertTrue(result["events_truncated"])
        self.assertNotIn("私有", json.dumps(result, ensure_ascii=False))
        self.assertIsNone(result["metrics"])
        with self.assertRaisesRegex(ValueError, "SESSION_MISMATCH"):
            index.read(controls, session_id="0")
        send("running", 58, state="STOPPED")
        send("running", 59, state="ARMED")
        stopped = index.read(controls, "running", limit=1)
        self.assertEqual((stopped["state"], stopped["nodes"]), ("STOPPED", []))
        self.assertEqual(len(stopped["events"]), 1)

    def test_cross_card_loop_exit_does_not_leave_an_active_node(self):
        from time import monotonic, sleep
        from .test_subworkflows import flow, delay
        from .simulation import SimulatedServices, Observation
        from mainapp.script_engine import DefaultNodeExecutor, ScriptSession, compile_workflow
        from mainapp.script_engine.services.base import RuntimeEnvironment
        from mainapp.xm_control.performance import Performance
        from mainapp.xm_control.stepping import StepGate

        graph = flow("cross_loop", [("颜色", {"颜色":"#123456", "识别范围":"1,1,10,10"}, "负则"),
                                    delay(1), delay(1)])
        graph["edges"][-1]["from"] = dict(node=2, port="正则")
        graph["edges"].append({"from":dict(node=3,port="出口"), "to":dict(node=2,port="循环"),
                               "params":{"循环设置":{"方式":"次数", "值":2}}})
        plan = compile_workflow(graph, "跨卡循环", "")
        service = SimulatedServices({"2":[Observation(matched=False) for _ in range(4)]})
        session = ScriptSession(plan, DefaultNodeExecutor(service), RuntimeEnvironment("跨卡循环", ""))
        gate = StepGate(graph, ["4"], plan=plan)
        session.before_node = gate.before_node
        index, stats, trace = RunIndex(), Performance(), Trace()
        manager = SimpleNamespace(session_by_id=lambda sid: session)
        controls = SimpleNamespace(manager=manager, recordings=SimpleNamespace(active=None),
                                   incidents=SimpleNamespace(query=lambda **kw: dict(total=0, incidents=[])),
                                   performance=stats)
        session.emitter.subscribe(stats.observe)
        session.emitter.subscribe(lambda e: index.observe(trace.observe(e), manager))
        session.start()
        try:
            end = monotonic()+3
            while not gate.snapshot()["waiting"] and monotonic() < end:
                sleep(.005)
            data = index.read(controls)
            self.assertEqual(data["debug"]["waiting"], ["4"])
            self.assertFalse(data["nodes"])
            status = stats.status(session.session_id)
            self.assertEqual(status["active_invocations"], 0)
            item = stats.report(session.session_id, node_id="2")["items"][0]
            self.assertEqual(item["samples"], 3)
            exited = [e for e in trace.events if e["details"].get("reason") == "loop_exit"]
            self.assertEqual(len(exited), 1)
            self.assertTrue(exited[0]["details"]["skipped"])
            self.assertEqual(service.action_count, 0)
        finally:
            session.stop()
            self.assertTrue(session.wait(2))

    async def test_stdio_center_and_native_controls(self):
        name = "运行中心测试"
        with window() as (folder, root):
            async with library_session(root) as client:
                async def call(tool="run_overview", error="", **args):
                    res = await client.call_tool("xm_"+tool, args)
                    if error:
                        self.assertTrue(res.isError)
                        self.assertIn(error, res.content[0].text)
                        return
                    self.assertFalse(res.isError, str(res.content)[:250])
                    return res.structuredContent

                async def until(pred, **args):
                    for _ in range(80):
                        state = await call(**args)
                        if pred(state):
                            return state
                        await asyncio.sleep(.035)
                    self.fail(str(state)[:600])

                self.assertEqual((await call())["sessions"], [])
                await flag(folder, "center_blank")
                await call(limit=0, error="INVALID_ARGUMENT")
                await call(window_ms=-1, error="INVALID_ARGUMENT")
                await call(session_id="missing", error="SESSION_MISMATCH")
                await flag(folder, "pause")
                await call(error="PERMISSION_DENIED")
                await flag(folder, "resume")

                graph = delay_graph(name)
                graph["nodes"].append({"id":3, "type":"延迟", "params":{"时长":40}, "x":740, "y":20})
                graph["edges"].append({"from":{"node":2,"port":"出口"}, "to":{"node":3,"port":"入口"}})
                created = await call("create_workflow", name=name, graph=graph)
                rev = created["revision"]
                await call("open_workflow", name=name)
                started = await call("run_workflow", name=name, revision=rev, breakpoints=[2], wait_ms=1000)
                sid = started["session_id"]
                await call(session_id=sid, name="名称不符", error="SESSION_MISMATCH")
                current = await call(session_id=sid, name=name)
                self.assertEqual(current["debug"]["waiting"], ["2"])
                self.assertEqual(current["revision"], rev)
                self.assertEqual(current["nodes"], [])
                await flag(folder, "center_step")
                await until(lambda r: r["debug"]["waiting"] == ["3"], session_id=sid)
                await flag(folder, "center_resume")
                done = await until(lambda r: r["state"] == "COMPLETED", session_id=sid)
                self.assertEqual({r["node_id"] for r in done["slow_nodes"]}, {"2","3"})
                await flag(folder, "center_pin")

                change = dict(update_nodes=[dict(id=2, params={"时长":3000})])
                update = await call("update_workflow", name=name, revision=rev, patch=change, apply=True)
                second = await call("run_workflow", name=name, revision=update["revision"])
                next_sid = second["session_id"]
                live = await until(lambda r: bool(r["nodes"]), session_id=next_sid)
                self.assertEqual(live["nodes"][0]["node_id"], "2")
                self.assertEqual(live["nodes"][0]["node_type"], "延迟")
                older = await call(name=name, session_id=sid)
                self.assertFalse(older["active"] or older["current"])
                self.assertEqual(older["revision"], rev)
                self.assertEqual((await call(name=name))["session_id"], next_sid)
                await asyncio.sleep(.8)
                await flag(folder, "center_prior")
                self.assertTrue((await call(session_id=next_sid))["active"])
                await flag(folder, "center_stop")
                await until(lambda r: r["state"] == "STOPPED", session_id=next_sid)

                await flag(folder, "center_local")
                local = await call()
                self.assertTrue(local["active"] and local["debug"]["paused"])
                self.assertNotEqual(local["session_id"], next_sid)
                await flag(folder, "center_stop")
                await until(lambda r: r["state"] == "STOPPED", session_id=local["session_id"])
                self.assertFalse((folder/"unexpected_input").exists())
