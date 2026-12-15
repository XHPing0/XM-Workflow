"""End-to-end daily task in an isolated Windows editor. The action adapter only records paths."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import asyncio
import os
import unittest

from .test_live import flag,window
from .test_vision import target_window
from .test_stdio import library_session
from .test_subworkflows import flow,module,delay
from .test_triggers import trigger,observer
from .test_scenes import scene


PALETTE = {"home":"#123456","bag":"#743992","network":"#CE3011","reward":"#CE3011",
           "mail":"#762012","sign":"#3A865C","loading":"#5A6573","result":"#157173",
           "stuck":"#898720","done":"#B48115"}


def screen(key):
    spec = scene(key,key)
    spec["recognizers"][0]["params"]["颜色"] = PALETTE[key]
    return spec

def wait_page(*keys):
    return ("场景",dict(candidates=[dict(scene_id=k,branch_id=k) for k in keys],
                    poll_ms=90,timeout_ms=8500,识别模式="后台模式"),"场景·"+keys[0])


def action(button,post=None):
    return ("键盘",dict(按键=button,输入模式="后台模式",**({"post_wait":post} if post else {})))


def daily():
    def sub(name,key,steps,targets):
        return module(name,flow(key,[*steps,("返回",dict(result="完成"))],
                           contract=dict(results=["完成"]),scenes=[screen(k) for k in targets]))
    def call(key):
        return ("调用",dict(workflow_id=key,results=["完成"],timeout_ms=12000),"结果·完成")
    post = dict(mode="change_then_stable",region=[100,60,200,90],interval_ms=75,
                confirm_frames=2,hold_ms=100,timeout_ms=5000,识别模式="后台模式")
    initial = sub("返回主页","back",[wait_page("bag"),wait_page("home")],["bag","home"])
    signin = sub("签到","sign",[action("S",post),wait_page("sign")],["sign"])
    mail = sub("领取邮件","mail",[wait_page("mail"),action("B")],["mail"])
    challenge = sub("挑战","battle",[wait_page("loading"),wait_page("result"),
                                     ("进度",dict(key="结算",require_scene="result"))],["loading","result"])
    # After the first attempt, the scene card branches to either the receipt or further attempts.
    check = dict(mode="visible",region=[12,12,26,26],interval_ms=60,target_node=16,
                 confirm_frames=2,timeout_ms=1800,识别模式="后台模式")
    # Confirm the same bag scene *before* the first write. Leave a ninth attempt in the graph.
    organize = sub("整理背包","sort",[wait_page("stuck"),action("A",check),delay(340),
                   wait_page("stuck","done")]+[action("A",check)]*8+
                   [("进度",dict(key="整理",require_scene="done"))],["stuck","done"])
    bag = organize["graph"]
    bag["edges"].append({"from":dict(node=5,port="场景·done"),"to":dict(node=14,port="入口")})
    bag["nodes"].append(dict(id=16,type="颜色",params={"坐标":"18,18","颜色":"#F4F5F6","识别模式":"后台模式"}))
    reconnect = module("断线返回",flow("reconnect",[delay(920)]))
    failed = module("尝试恢复",flow("fallback",[delay(220),("返回",dict(result="失败"))],
                   contract=dict(results=["完成","失败"])))
    listeners = [trigger(handler=dict(workflow_id="reconnect"),workflow_ids=["mail"],interval_ms=75,confirm_frames=2),
                 observer("reward",scene_id="reward",mode="pause",priority=10,workflow_ids=["mail"],interval_ms=75)]
    settings = dict(enabled=True,watch_window=True,
        rules=[dict(rule_id="repeated_action",threshold=8,workflow_ids=["sort"],response="recover",target="整理按钮"),
               dict(rule_id="no_progress",threshold=12000),dict(rule_id="window_invalid")],
        recovery=dict(handler=dict(workflow_id="fallback",result="完成"),scene_id="stuck",
                      resume="checkpoint",resume_scene_id="home",checkpoint_id="home",timeout_ms=1600,max_runs=1))
    return flow("daily",[call("back"),call("sign"),("进度",dict(key="签到",checkpoint_id="home")),
                         call("mail"),call("battle"),call("battle"),call("sort"),("进度",dict(key="全程"))],
                scenes=[screen(k) for k in ("network","reward","home","stuck")],
                modules=[initial,signin,mail,challenge,organize,reconnect,failed],
                triggers=list(reversed(listeners)),watchdog=settings)

@unittest.skipUnless(os.environ.get("XM_TEST_RUNTIME"),"Windows 便携版和真实采集")
class DailyTests(unittest.IsolatedAsyncioTestCase):
    async def call(self,tool,**kwargs):
        r = await self.client.call_tool("xm_"+tool,kwargs)
        self.assertFalse(r.isError,tool+" "+str(getattr(r.content[0],"text",""))[:1200])
        return r.structuredContent

    async def until(self,read,pred,seconds=6):
        end = monotonic()+seconds
        while monotonic()<end:
            data = await read()
            if pred(data):
                return data
            await asyncio.sleep(.04)
        self.fail("未达到期望状态 "+str(data)[:1100])

    async def stage(self,folder,running,fault):
        name,sid = "每日流程",running["session_id"]
        seen = []
        cursor = 0
        async def collect():
            nonlocal cursor
            page = await self.call("run_logs",name=name,session_id=sid,after=cursor,limit=200)
            seen.extend(page["events"])
            cursor = page["next_cursor"]
            return [(r["kind"],r["node_id"]) for r in seen]
        async def expect(path,count=1,kind="node_started"):
            try:
                await self.until(collect,lambda rows:rows.count((kind,path))>=count)
            except AssertionError:
                current = await self.call("run_status",name=name)
                print("stage",kind,path,count,current.get("state"),current.get("pause_reason"),current.get("last_unverified"),
                      [(r["kind"],r["node_id"],r["details"].get("reason"),r.get("message","")[:60]) for r in seen[-20:]],flush=True)
                raise
        async def status():
            return await self.call("run_status",name=name)
        await expect("2/3")
        await flag(folder,"DEMO_HOME")
        await expect("3/2",kind="action.end")
        await asyncio.sleep(.30)
        await flag(folder,"DEMO_SIGN")
        await expect("5/2")
        await flag(folder,"DEMO_ALARM")
        await self.until(status,lambda r:r.get("handler")=="net" and
                         any(entry["role"]=="trigger" for entry in r.get("call_stack",[])))
        self.assertNotIn("5/3",[x.get("node_id") for x in seen])
        await flag(folder,"DEMO_HOME")
        await expect("5/2",2)
        await flag(folder,"DEMO_MAIL")
        for path,delay_s in (("6",.12),("7",.65)):
            await expect(path+"/2")
            await flag(folder,"DEMO_LOADING")
            await expect(path+"/3")
            await asyncio.sleep(delay_s)
            await flag(folder,"DEMO_RESULT")
        await expect("8/2")
        await flag(folder,"DEMO_STUCK")
        await expect("8/3",kind="action.end")
        if not fault:
            await flag(folder,"DEMO_DONE")
        if fault:
            pending = await self.until(status,lambda r:r.get("needs_user"))
            self.assertTrue(pending["active"])
            overview = await self.call("run_overview", name=name, session_id=sid, window_ms=0)
            self.assertTrue(overview["active"] and overview["needs_user"])
            self.assertEqual(overview["watchdog"]["state"], "waiting")
            self.assertEqual(overview["incident_count"], 1)
            self.assertEqual(overview["progress"]["结算"], 2)
            self.assertTrue(overview["triggers"])
            self.assertEqual(overview["incidents"][0]["rule_id"], "repeated_action")
            self.assertGreater(overview["recording"]["samples"], 0)
            self.assertIsNotNone(overview["recording"]["first_frame_ms"])
            rows = (await self.call("list_incidents",session_id=sid))["incidents"]
            self.assertEqual(len(rows),1,rows)
            self.assertEqual(rows[0]["attempts"],1,rows)
            self.assertEqual(rows[0]["status"],"waiting")
            self.assertEqual(rows[0]["recovery_result"],"failed")
            self.assertIn("返回「失败」，预期「完成」",rows[0]["verification"])
            self.assertEqual(rows[0]["last_progress"]["value"],2)
            self.assertEqual(rows[0]["rule_id"],"repeated_action")
            await flag(folder, "center_fault")
            if pending.get("debug"):
                denied = await self.client.call_tool("xm_debug_control", dict(name=name,session_id=sid,action="resume"))
                self.assertTrue(denied.isError)
                self.assertIn("人工接管", denied.content[0].text)
            await self.call("stop_workflow",name=name,session_id=sid)
        state = await self.until(status,lambda r:not r["active"])
        self.assertEqual(state["progress"].get("结算"),2,state)
        self.assertEqual(state["progress"]["签到"],1)
        self.assertEqual(state["state"],"STOPPED" if fault else "COMPLETED")
        self.assertEqual(state["progress"].get("全程",0),int(not fault))
        self.assertEqual(state["progress"].get("整理",0),int(not fault))
        self.assertFalse(state["call_stack"] or state["input_queued"] or state["input_owner"] or state["listener_active"])
        await collect()
        self.assertEqual([r["node_id"] for r in seen if r["kind"]=="action.end" and
                          not r["node_id"].startswith("8/")],["3/2","5/3"])
        self.assertEqual(sum(1 for x in seen if x["kind"]=="action.end" and x["node_id"].startswith("8/")),
                         8 if fault else 1)
        self.assertEqual(sum(1 for x in seen if x["kind"]=="trigger.resumed"),1)
        self.assertTrue(any(x["kind"]=="trigger.dropped" and x["details"].get("reason") in
                               ("lower_priority","higher_confirming") for x in seen))
        stable = next(r["details"] for r in seen if r["kind"]=="stability.end" and r["node_id"]=="3/2")
        self.assertEqual(stable["status"],"completed")
        self.assertNotEqual(stable["first_frame_id"],stable["frame_id"])
        timing = await self.call("performance_status",session_id=sid,window_ms=0)
        perf = await self.call("performance_report",session_id=sid,node_id="7/3")
        self.assertGreater(timing["fps"],0)
        overview = await self.call("run_overview", session_id=sid, window_ms=0, limit=80)
        self.assertFalse(overview["active"] or overview["nodes"])
        self.assertEqual(overview["state"], state["state"])
        self.assertEqual(overview["progress"], state["progress"])
        self.assertEqual(overview["incident_count"], int(fault))
        self.assertEqual(overview["metrics"]["fps"], timing["fps"])
        self.assertTrue(any(r["node_id"] == "7/3" for r in overview["slow_nodes"]))
        self.assertGreater(perf["items"][0]["p95_ms"],500)
        self.assertEqual(perf["items"][0]["path"],"7")
        rec = (await self.until(lambda:self.call("editor_status"),
                lambda r:not r["recording"]["current"]["active"]))["recording"]["current"]
        self.assertGreater(rec["frames"],10)
        timeline = await self.call("get_timeline",recording_id=rec["recording_id"],tracks=["trigger","incident"],limit=200)
        self.assertEqual(sum(e["kind"]=="trigger.resumed" for e in timeline["events"]),1)
        self.assertEqual(sum(e["track"]=="incident" for e in timeline["events"]),int(fault))
        self.assertEqual(len((await self.call("list_incidents",session_id=sid))["incidents"]),int(fault))
        self.assertFalse((folder/"unexpected_input").exists())
        print("daily",state["state"],state["progress"],rec["frames"],timing["fps"],perf["items"][0]["p95_ms"],flush=True)
        return rec["recording_id"]

    async def test_daily_control_and_fault_then_offline_player(self):
        with TemporaryDirectory(prefix="xm-control-test-") as temp:
            folder = Path(temp)
            with window(folder) as (_,root),target_window(folder) as title:
                async with library_session(root) as self.client:
                    await flag(folder,"inert_actions")
                    await flag(folder,"observe")
                    await flag(folder,"enable_recognition")
                    wins = await self.call("list_windows",query=title)
                    target = await self.call("bind_window",window_id=wins["windows"][0]["window_id"])
                    await flag(folder,"allow_record")
                    name = "每日流程"
                    graph = daily()
                    doc = await self.call("create_workflow",name=name,graph=graph)
                    await self.call("open_workflow",name=name)
                    await flag(folder,"verify_policy")
                    for source in ("editor","stdio"):
                        for fault in (False,True):
                            await flag(folder,"DEMO_BAG")
                            if source=="editor":
                                await flag(folder,"daily_local")
                                running = await self.call("run_status",name=name)
                            else:
                                running = await self.call("run_workflow",name=name,revision=doc["revision"],
                                    target_id=target["target_id"],enabled_triggers=["reward","net"],
                                    breakpoints=["2/2"],wait_ms=160)
                                sid = running["session_id"]
                                await self.call("recording_start",session_id=sid,target_id=target["target_id"],
                                                mode="ring",fps=10,ring_seconds=30,keep_evidence=True)
                                await self.call("debug_control",name=name,session_id=sid,action="resume")
                            key = await self.stage(folder,running,fault)
                            if not fault:
                                await flag(folder, "center_history")
                                await asyncio.sleep(.35)
                                await flag(folder, "center_checked")
                            if fault:
                                fault_id = key
                    changes = await self.call("update_workflow",name=name,revision=doc["revision"],
                              patch={"remove_nodes":[8,9],"settings":{"timeout_ms":90000,"watchdog":{"enabled":False}}},apply=True)
                    self.assertNotEqual(changes["revision"],doc["revision"])
                    calls = (folder/"action_requests").read_text(encoding="utf-8")
                    self.assertEqual(len(calls.splitlines()),2*(3+10))
            with window(folder) as (_,root):
                async with library_session(root) as self.client:
                    loaded = await self.call("open_workflow",name=name)
                    self.assertNotIn(8,[n["id"] for n in loaded["graph"]["nodes"]])
                    await self.call("edit_canvas",name=name,canvas_revision=loaded["canvas_revision"],apply=True,
                                    patch={"update_nodes":[{"id":4,"annotation":"未保存的测试批注"}]})
                    current = await self.call("get_canvas")
                    self.assertTrue(current["dirty"])
                    rows = await self.call("list_incidents",recording_id=fault_id)
                    self.assertEqual(rows["total"],1)
                    row = rows["incidents"][0]
                    self.assertEqual(row["source_revision"],doc["revision"])
                    self.assertEqual(row["session_state"],"STOPPED")
                    self.assertNotIn("check_session",row["next_actions"])
                    diagnosis = await self.call("diagnose_workflow",name=name,incident_id=row["incident_id"])
                    self.assertTrue(any("版本" in s for s in diagnosis["incidents"][0]["gaps"]))
                    await flag(folder,"incident_browser")
                    await asyncio.sleep(.5)
                    await flag(folder,"incident_check")
                    await flag(folder,"history_read")
                    self.assertEqual(row["frame_origin"],"node")
                    self.assertTrue(row["invocation_id"])
                    direct = await self.call("get_recording_frame",recording_id=fault_id,
                                             source="evidence",event_seq=row["event_seq"])
                    self.assertTrue(direct["exact"])
                    self.assertEqual(direct["frame_id"],row["frame_id"])
                    frames = await self.call("get_timeline",recording_id=fault_id,kinds=["frame"],limit=200)
                    evidence = next(item for item in frames["events"] if item["node_id"]=="8/5")
                    shot = await self.call("get_recording_frame",recording_id=fault_id,
                                           source="evidence",event_seq=evidence["seq"])
                    self.assertTrue(shot["exact"])
                    self.assertEqual(shot["frame_id"],evidence["frame_id"])
                    self.assertEqual(shot["stream_id"],evidence["stream_id"])
                    await flag(folder,"history_export")
                    first = max(1000,int(min(evidence["t_ms"]-200,row["t_ms"]-2400)))
                    last = int(row["t_ms"])+100
                    job = await self.call("export_clip",recording_id=fault_id,
                                          start_ms=first,end_ms=last,include_evidence=True)
                    clip = await self.until(lambda:self.call("export_clip",recording_id=fault_id,
                                     action="status",job_id=job["job_id"]),lambda r:r["status"]=="ready")
                    self.assertGreater(clip["frames"],0)
                    exported = clip["export_id"]
                    events = await self.call("get_timeline",recording_id=exported,kinds=["watchdog.incident"])
                    self.assertEqual(sorted(e["track"] for e in events["events"]),["incident","workflow"])
                    marker = next(e for e in events["events"] if e["track"]=="workflow")
                    self.assertEqual({e["incident_id"] for e in events["events"]},{row["incident_id"]})
                    self.assertEqual((marker["incident_id"],marker["seq"]),(row["incident_id"],row["event_seq"]))
                    self.assertLessEqual(first,marker["t_ms"])
                    self.assertLess(marker["t_ms"],last)
                    ref = dict(recording_id=exported,source="evidence",event_seq=evidence["seq"])
                    denied = await self.client.call_tool("xm_get_recording_frame",ref)
                    self.assertTrue(denied.isError)
                    self.assertIn("PERMISSION_DENIED",denied.content[0].text)
                    await flag(folder,"history_revoke")
                    await flag(folder,"history_read")
                    copied = await self.call("get_recording_frame",**ref)
                    self.assertTrue(copied["exact"])
                    self.assertEqual(copied["sha256"],shot["sha256"])
                    self.assertEqual(await self.call("get_canvas"),current)
                    self.assertEqual((await self.call("read_workflow",name=name))["revision"],changes["revision"])
                    await self.call("undo_canvas",name=name,canvas_revision=current["canvas_revision"])
                    self.assertEqual((folder/"action_requests").read_text(encoding="utf-8"),calls)
                    self.assertFalse((folder/"unexpected_input").exists())
