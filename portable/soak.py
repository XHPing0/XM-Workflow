"""Sustained, real-time integration check using an isolated synthetic source and inert actions.

Run with the freshly extracted Windows portable runtime. Set XM_TEST_SOURCE=1 to
test a working tree using that runtime's dependencies. No capture of real windows,
desktop inputs, microphone, network access or user workflow library.
"""
import argparse
import ctypes as ct
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from threading import Event,active_count
from types import SimpleNamespace
from time import monotonic,process_time,sleep
from unittest.mock import patch

TEST_SOURCE = os.environ.get("XM_TEST_SOURCE")=="1"
if TEST_SOURCE:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"XM源码"))

from PySide6 import __version__ as qt_version
from PySide6.QtGui import QImage,QColor
from diaoyong.server_config import APP_VERSION
from mainapp.script_engine import DefaultNodeExecutor,ScriptSession,compile_workflow
from mainapp.script_engine.framehub import Source
from mainapp.script_engine.services import shared
from mainapp.script_engine.services.base import ActionOutcome,RuntimeEnvironment
from mainapp.xm_control.history import Library,options
from mainapp.xm_control.incidents import Journal
from mainapp.xm_control.recorder import Recorder
from mainapp.xm_control.timeline import recording_frame
from mainapp.xm_control.run_overview import RunIndex
from mainapp.xm_control.trace import Trace
from mainapp.xm_control.performance import Performance


SIZE = 480,270
FPS = 5
QUOTA = 64 * 1024**2
TARGET = {"title":"synthetic-only","hwnd":-7}


def require(ok,message):
    if not ok:
        raise AssertionError(message)


def usage():
    result = dict(process_cpu_s=round(process_time(),3),threads=active_count())
    if os.name=="nt":
        class Stats(ct.Structure):
            _fields_ = [("cb",ct.c_uint32),("faults",ct.c_uint32),
                        ("peak",ct.c_size_t),("rss",ct.c_size_t),("extra",ct.c_size_t*6)]
        get_self = ct.windll.kernel32.GetCurrentProcess
        get_self.restype = ct.c_void_p
        handle = ct.c_void_p(get_self())
        info = Stats(cb=ct.sizeof(Stats))
        handles = ct.c_uint32()
        if ct.windll.psapi.GetProcessMemoryInfo(handle,ct.byref(info),info.cb):
            result.update(rss_bytes=info.rss,peak_rss_bytes=info.peak)
        if ct.windll.kernel32.GetProcessHandleCount(handle,ct.byref(handles)):
            result.update(handles=handles.value)
    return result


def workflow():
    def edge(a,port,b,entry="入口",**params):
        return {"from":dict(node=a,port=port),"to":dict(node=b,port=entry),"params":params}
    start = dict(id=1,type="启停",params={"启停控制":"直接启动"})
    sub = dict(nodes=[start,dict(id=2,type="键盘",params={"按键":"A","输入模式":"后台模式"}),
                      dict(id=3,type="进度",params={"key":"test"}),
                      dict(id=4,type="延迟",params={"时长":4000})],
               edges=[edge(1,"启动",2),edge(2,"出口",3),edge(3,"出口",4)],
               settings=dict(workflow_id="task"))
    scene = dict(scene_id="alarm",name="合成场景",revision=1,assets=[],target_profile={},
                 recognizers=[dict(type="颜色",params={"坐标":"116,76","颜色":"#CE3011"})])
    monitor = dict(enabled=True,watch_window=True,
                   rules=[dict(rule_id="window_invalid"),dict(rule_id="capture_unavailable"),
                          dict(rule_id="node_timeout",node_ids=["2/2"],threshold=380,response="log"),
                          dict(rule_id="call_timeout",threshold=15000),dict(rule_id="repeated_action")])
    trigger = dict(trigger_id="alert",name="合成告警",enabled=True,scene_id="alarm",mode="observe",
                   interval_ms=250,confirm_frames=2,repeat="edge",max_runs=10000,cooldown_ms=2000)
    settings = dict(workflow_id="main",modules=[dict(name="合成子任务",graph=sub)],
                    watchdog=monitor,scenes=[scene],triggers=[trigger])
    repeat = {"方式":"次数","值":9500,"强制":False}
    return dict(nodes=[start,dict(id=2,type="调用",params=dict(workflow_id="task"))],
                edges=[edge(1,"启动",2),edge(2,"出口",2,"循环",循环设置=repeat)],settings=settings)


class Fixture:
    def __init__(self,seconds,interval):
        self.seconds,self.interval = seconds,interval
        self.begin = self.inject_at = self.flash_until = 0
        self.injected = self.count = self.grabs = self.invalid = 0
        self.source = Source((-7,"后台模式"),(1,"test"),(0,0,*SIZE),96,"client",self.grab)
        self.colors = [QColor("#123456"),QColor("#CE3011")]

    def grab(self):
        self.grabs += 1
        image = QImage(*SIZE,QImage.Format_RGB32)
        image.fill(self.colors[monotonic()<self.flash_until])
        image.setPixelColor(4,4,QColor(self.grabs%256,(self.grabs//256)%256,24))
        return image,"synthetic"

    def execute_action(self,kind,params,env,token,packet=None):
        token.throw_if_cancelled()
        if kind!="键盘" or env.target_window!=TARGET:
            self.invalid += 1
            raise AssertionError("wrong target or action")
        now = monotonic()
        if self.inject_at<=now-self.begin<self.seconds-4:
            self.injected += 1
            self.inject_at += self.interval
            self.flash_until = now+2
            token.wait(.72)
            token.throw_if_cancelled()
        self.count += 1
        shared.sent(packet,{},kind)
        return ActionOutcome(None,dict(simulated=True))

    def release_session_inputs(self,session_id):
        pass


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def exercise(root,seconds,interval,report):
    graph = workflow()
    plan = compile_workflow(graph,"合成长稳",str(root/"合成长稳"))
    probe = Fixture(seconds,interval)
    env = RuntimeEnvironment(plan.script_name,plan.script_dir,target_window=TARGET)
    session = ScriptSession(plan,DefaultNodeExecutor(probe),env)
    library,journal = Library(root),Journal(root)
    config = options(SIZE,mode="ring",fps=FPS,ring_seconds=15,pre_seconds=2,post_seconds=2,quota_bytes=QUOTA)
    capture = Recorder(library,session,probe.source,config)
    session.emitter.subscribe(capture.observe)
    session.emitter.subscribe(lambda e:journal.observe(e,capture))
    trace, stats, index = Trace(), Performance(), RunIndex()
    manager = SimpleNamespace(session_by_id=lambda sid: session if sid == session.session_id else None)
    controls = SimpleNamespace(manager=manager, incidents=journal, recordings=SimpleNamespace(active=capture),
                               performance=stats)
    session.emitter.subscribe(stats.observe)
    indexed = Event()

    def update(event):
        index.observe(trace.observe(event,capture.key), manager)
        if event.kind == "state" and event.state == "STOPPED":
            indexed.set()

    session.emitter.subscribe(update)
    started = monotonic()
    report("start",version=APP_VERSION,utc=stamp(),seconds=seconds,interval=interval,settings=config,
           source=TEST_SOURCE,capture="QImage RGB32, 96dpi, 480x270",model="CPU single pixel",
           nodes=6,python=platform.python_version(),qt=qt_version,platform=platform.platform(),
           cpu=platform.processor(),test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),**usage())
    high = dict(threads=0,tokens=0,queue_bytes=0,archive_bytes=0)
    last_action = last_report = 0
    with patch.object(shared,"window_source",return_value=probe.source), \
         patch.object(RuntimeEnvironment,"bound_hwnd",lambda env:env.target_window["hwnd"] if env.target_window else 0):
        try:
            capture.start()
            require(capture.ready.wait(8),"encoder startup timeout")
            probe.begin = started = monotonic()
            session.start()
            last_seen = started
            while True:
                now = monotonic()
                elapsed = now-started
                if elapsed>=seconds:
                    break
                summary = session.group.summary()
                overview = index.read(controls, session.session_id, limit=12)
                require(overview["active"] and overview["session_id"] == session.session_id, overview["state"])
                require(len(overview["events"]) <= 12 and len(overview["nodes"]) <= 12, "unbounded run index")
                require(not session.done,(session.state,session._failure,summary["calls"][-1:]))
                require(not summary["needs_user"] and not probe.invalid,summary["pause_reason"])
                require(not capture.done.is_set(),capture.summary())
                require(not journal.error,journal.error)
                if probe.count!=last_action:
                    last_action,last_seen = probe.count,now
                require(now-last_seen<15,"main task stopped advancing")
                info = dict(queue_bytes=capture.pending_bytes,tokens=len(session._token.children()),
                            threads=active_count(),archive_bytes=sum(library.sizes().values()))
                for key,n in info.items():
                    high[key] = max(high[key],n)
                require(info["archive_bytes"]<=QUOTA and info["tokens"]<=12 and info["threads"]<45,info)
                if elapsed-last_report>=min(300,max(5,seconds/6)):
                    report("progress",utc=stamp(),elapsed_s=round(elapsed,2),requests=probe.count,
                           triggers=summary["trigger_count"],injections=probe.injected,incidents=len(journal.items),
                           samples=capture.samples,dropped=capture.dropped,hub=session.framehub.status(),
                           center_events=overview["event_count"],running_nodes=len(overview["nodes"]),
                           high=high,**usage())
                    last_report = elapsed
                sleep(min(1,max(0,seconds-elapsed)))
        finally:
            shutdown = monotonic()
            session.stop()
            require(session.wait(10),"session did not stop")
            stop_ms = round(1000*(monotonic()-shutdown),2)
            require(indexed.wait(2), "missing final run index event")
            capture.stop()
            require(capture.done.wait(10),"encoder did not close")
            capture.reader.join(3)
            journal.sealed(capture)
            journal.close()
    final = session.group.summary()
    finish = index.read(controls, session.session_id, limit=12)
    require(not finish["active"] and finish["state"] == "STOPPED" and not finish["nodes"], "stale run")
    require(finish["incident_count"] == probe.injected and finish["progress"] == final["progress"],
            "overview counters diverged")
    hub = session.framehub.status()
    require(session.state=="STOPPED",session.state)
    require(not (final["input_owner"] or final["input_queued"] or final["listener_active"] or
                 final["call_stack"] or session.control.sessions or hub["subscribers"] or hub["streams"] or
                 session._token.children() or capture.reader.is_alive() or capture.pending_bytes),hub)
    require(final["progress"].get("test",0) in (probe.count,probe.count-1) and probe.count>=seconds//6,probe.count)
    require(not probe.invalid and capture.samples>=seconds*FPS*.98 and not capture.lost_events,capture.summary())
    require(capture.dropped<=seconds*FPS*.01,capture.dropped)
    require(0<sum(library.sizes().values())<=QUOTA,library.sizes())
    require(0<capture.info["frames"]<=FPS*(18+5*probe.injected),capture.summary())
    if seconds>60:
        require(capture.info["frames"]<capture.samples,"old samples were not evicted")
    require(not journal.error,journal.error)
    reopened = Journal(root)
    try:
        cases = reopened.query(recording_id=capture.key,limit=200)
        require(not cases["warning"],cases["warning"])
        require(probe.injected==cases["total"]==capture.info["incidents"]==final["trigger_count"]>0,
                (probe.injected,cases["total"],capture.info["incidents"],final["trigger_count"],
                 list(session.control.arbiter.history)[-8:]))
        for incident in cases["incidents"]:
            require(incident["evidence"]=="playback_available" and incident["rule_id"]=="node_timeout",incident)
            frame,meta = recording_frame(library,capture.key,event_seq=incident["event_seq"])
            require(not frame.isNull() and meta["read_only"],"incident missing image")
    finally:
        reopened.close()
    report("complete",utc=stamp(),elapsed_s=round(shutdown-started,3),stop_ms=stop_ms,passed=True,
           requests=probe.count,verified=final["progress"]["test"],external_actions=0,invalid_target=probe.invalid,
           injections=probe.injected,triggers=final["trigger_count"],incident_playbacks=cases["total"],
           samples=capture.samples,dropped=capture.dropped,retained=capture.info["frames"],events_lost=capture.lost_events,
           center_events=finish["event_count"],first_frame_ms=capture.first_frame_ms,
           high=high,hub=hub,archive_bytes=sum(library.sizes().values()),**usage())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds",type=int,default=1800)
    parser.add_argument("--interval",type=int,default=300)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    if not (10<=args.seconds<=28800 and args.interval>=max(20,args.seconds/190)):
        parser.error("duration must be 10..28800 seconds with at most 190 injections at least 20 seconds apart")
    with args.out.open("x",encoding="utf-8") as stream:
        def report(stage,**row):
            line = json.dumps(dict(stage=stage,**row),ensure_ascii=False,separators=(",",":"))
            print(line,file=stream,flush=True)
            print(line,flush=True)
        with TemporaryDirectory(prefix="xm-soak-") as scratch:
            exercise(Path(scratch),args.seconds,args.interval,report)


if __name__=="__main__":
    main()
