"""Exercise player events and packaged dependencies without starting drivers, hooks or input."""
from types import SimpleNamespace
from unittest.mock import patch
from tempfile import TemporaryDirectory
import time
import unittest

from mainapp.script_engine import manager,EngineEvent,SessionState
from mainapp.script_engine.signals import EngineSignalBridge
from player.player_main import PlayerWindow


def graph(*,timed=False,debug=False):
    def flow(key,kind,p,**more):
        return dict(nodes=[dict(id=1,type="启停",params={"启停控制":"直接启动"}),dict(id=2,type=kind,params=p)],
                    edges=[{"from":dict(node=1,port="启动"),"to":dict(node=2,port="入口")}],
                    settings=dict(workflow_id=key,**more))
    sub = flow("sub","延迟",{"时长":5000 if timed else 20,"调试断点":debug})
    return flow("player","调用",dict(workflow_id="sub"),modules=[dict(name="子任务",graph=sub)],
                watchdog=dict(enabled=True,rules=[dict(rule_id="node_timeout",node_ids=["2/2"],threshold=200)]))


class Standalone(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = folder.name
        service = SimpleNamespace(release_session_inputs=lambda sid:None)
        hotkeys = SimpleNamespace(start=lambda:None,stop=lambda:None)
        with patch.object(manager,"install_process_guards"),patch.object(manager,"register_release_hook"):
            self.engine = manager.EngineManager(services=service,hotkey_monitor=hotkeys,editor_breakpoints=False)
        self.addCleanup(self.engine.shutdown_all)
        self.events,self.state,self.messages = [],[],[]
        self.engine.subscribe(self.events.append)
        # Use the real handler, detached from all physical hardware and the full window constructor.
        window = self.window = PlayerWindow.__new__(PlayerWindow)
        window.script_name = "离线演示"
        window.SessionState = SessionState
        window._manager = self.engine
        window.chk_sound = SimpleNamespace(isChecked=lambda:False)
        window._set_state = lambda text,state:self.state.append((text,state))
        window._log = lambda text,level:self.messages.append((text,level))
        window.T = lambda text:text

    def test_nested_saved_editor_breakpoints_do_not_pause_standalone(self):
        session = self.engine.run_script(graph(debug=True),self.window.script_name,self.directory)
        self.assertTrue(session.wait(3))
        self.assertEqual(session.state,SessionState.COMPLETED)
        self.assertTrue(any(e.kind=="node_started" and e.node_id=="2/2" for e in self.events))
        self.assertFalse(session.control.records)

    def test_player_pause_reason_and_stop(self):
        session = self.engine.run_script(graph(timed=True),self.window.script_name,self.directory)
        end = time.monotonic()+4
        while not session.control.needs_user and time.monotonic()<end:
            time.sleep(.02)
        self.assertTrue(session.control.needs_user)
        for e in tuple(self.events):
            if e.kind.startswith("watchdog."):
                self.window._on_engine_event(e)
                if e.kind=="watchdog.waiting":
                    self.assertTrue(EngineSignalBridge._is_critical(e))
        self.assertEqual(self.state[-1][0],"等待人工接管")
        self.assertTrue(any("节点执行超时" in text for text,_ in self.messages))
        self.assertTrue(self.engine.stop_script(self.window.script_name))
        self.assertTrue(session.wait(3))
        self.assertEqual(session.state,SessionState.STOPPED)
        self.assertFalse(session.group.active or session.control.sessions)
        # Late notifications cannot turn a stopped session into an active one.
        self.window._on_engine_event(EngineEvent("trigger.resumed",self.window.script_name,session.session_id))
        self.assertEqual(self.state[-1][0],"等待人工接管")


if __name__=="__main__":
    unittest.main()
