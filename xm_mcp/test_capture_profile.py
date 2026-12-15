"""Workflow defaults persist separately from resolved card parameters."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from xm_mcp import workflow,editing
from xm_mcp.knowledge import scenario
from xm_mcp.checks import check_params
from mainapp.script_engine import capture_profile as profile
from mainapp.script_engine.framehub import Unavailable


def window(**options):
    data=dict(size=[800,450],region=[32,24,108,123],dpi=144,preferred="WGC")
    data.update(options)
    return dict(hwnd=88,pid=20,class_name="X",title="示例",process_path="game.exe",xm_capture=data)


class ProfileTests(TestCase):
    def setUp(self):
        self.settings={"capture_default":window()}

    def test_resolution(self):
        for kind in profile.VISION:
            p={"窗口来源":"工作流","范围来源":"跟随捕获","识别范围":"0,0,800,450"}
            effective=profile.resolve(kind,p,self.settings)
            self.assertEqual(effective["识别范围"],"32,24,108,123")
            self.assertEqual(effective["目标窗口"],window())
            self.assertNotIn("目标窗口",p)
            self.assertEqual(profile.resolve(kind,{},self.settings)["识别范围"],"32,24,108,123")
            small={"识别范围":"35,26,12,14"}
            self.assertEqual(profile.resolve(kind,small,self.settings)["识别范围"],small["识别范围"])
            other={**window(region=[10,12,16,18]),"hwnd":91}
            override={"绑定目标窗口":True,"目标窗口":other}
            self.assertEqual(profile.resolve(kind,override,self.settings)["识别范围"],"10,12,16,18")
            self.assertEqual(profile.resolve(kind,override,self.settings)["目标窗口"],other)
            with self.assertRaises(ValueError):
                profile.resolve(kind,{"识别范围":"32,24,109,123"},self.settings)
            with self.assertRaises(ValueError):
                profile.resolve(kind,p,{})

    def test_color_and_previous(self):
        for value in ("32,24丨139,146","32,24|139,146"):
            p={"坐标":value,"颜色":"#FF0090"}
            actual=profile.resolve("颜色",p,self.settings)
            self.assertNotIn("识别范围",actual)
            self.assertEqual(actual["坐标"],value)
        for value in ("12,24","32,24|140,146","32,147"):
            with self.assertRaises(ValueError):
                profile.resolve("颜色",{"坐标":value},self.settings)
        self.assertNotIn("识别范围",profile.resolve("OCR",{"使用传入参数":True},self.settings))

    def test_legacy(self):
        legacy={"识别范围":"-11,20,300,120","识别范围坐标系":"屏幕"}
        for kind in profile.VISION:
            self.assertIs(profile.resolve(kind,legacy,self.settings),legacy)
            for old in ({"识别范围":"0,0,800,450"},{"绑定目标窗口":True,"目标窗口":{"hwnd":92}}):
                self.assertIs(profile.resolve(kind,old,{}),old)
        for kind in ("键盘","鼠标"):
            p={"按键":"A"}
            self.assertIs(profile.resolve(kind,p,self.settings),p)
            self.assertEqual(profile.resolve(kind,{"窗口来源":"工作流"},self.settings)["目标窗口"],window())

    def test_members_inherit_without_mutating_source(self):
        children={"成员":["颜色","OCR"],"成员设置":[{"颜色":"#113355"},{"操作模式":"提取文字"}]}
        before=deepcopy(children)
        effective=profile.resolve("组合",children,self.settings)
        self.assertEqual(children,before)
        self.assertEqual([row["识别范围"] for row in effective["成员设置"]],["32,24,108,123"]*2)
        self.assertIs(profile.resolve("组合",children,{}),children)

    def test_invalid_window(self):
        for cfg in (window(dpi=True),window(size=[800,0]),window(region=[32,0,800,450]),
                    window(preferred="unknown"),{"pid":1},None):
            with self.assertRaises(ValueError):
                profile.normalize(cfg)
        p={"目标窗口":window(),"绑定目标窗口":True}
        with self.assertRaises(Unavailable):
            profile.guard_window(p,92)
        with patch("mainapp.xm_control.targets._same_window") as same:
            same.return_value={"dpi":96,"client_rect":[0,0,800,450]}
            with self.assertRaises(Unavailable):
                profile.guard_window(p,88)
            same.return_value={"dpi":144,"client_rect":[100,10,800,450]}
            profile.guard_window(p,88)

    def test_mcp_checks(self):
        for kind,p in (("OCR",{"操作模式":"提取文字"}),("颜色",{"颜色":"#CCDD22"}),
                       ("键盘",{"按键":"A","窗口来源":"工作流"}),("鼠标",{"窗口来源":"工作流"})):
            g=dict(settings=self.settings,nodes=[dict(id=1,type=kind,params=p)],edges=[])
            self.assertEqual(check_params(g),([],[]))
        g=scenario("2")["graph"]
        g["settings"]=self.settings
        self.assertTrue(check_params(g)[0])
        with self.assertRaises(workflow.GraphCompileError):
            workflow.compile_workflow(g,"选区错误")

    def test_compile_and_native_roundtrip(self):
        g=scenario("2")["graph"]
        g["settings"]=self.settings
        p=g["nodes"][1]["params"]
        del p["识别范围"]
        p.update(窗口来源="工作流",范围来源="跟随捕获")
        graph,warnings=workflow.prepare("继承",workflow.Graph.model_validate(g))
        self.assertFalse(warnings)
        before=deepcopy(graph)
        plan=workflow.compile_workflow(graph,"继承")
        card=next(n for n in plan.nodes.values() if n.node_type=="OCR")
        self.assertEqual(card.params["识别范围"],"32,24,108,123")
        self.assertEqual(card.params["目标窗口"],window())
        self.assertEqual(graph,before)
        with TemporaryDirectory() as d,patch("xm_mcp.workflow.library",return_value=Path(d)):
            file=workflow.publish("继承",graph)
            self.assertTrue(workflow.MainWindow._snapshot_matches_af(graph,str(file)))

    def test_patch_clear(self):
        graph,_=workflow.prepare("清除",workflow.Graph.model_validate(scenario("7")["graph"]))
        change=editing.Patch.model_validate({"settings":self.settings})
        bound,_=editing.apply_patch("清除",graph,change)
        self.assertEqual(bound["settings"]["capture_default"],window())
        clear=editing.Patch.model_validate({"settings":{"capture_default":None}})
        unbound,_=editing.apply_patch("清除",bound,clear)
        self.assertNotIn("capture_default",unbound["settings"])
        self.assertEqual(bound["settings"]["capture_default"],window())
