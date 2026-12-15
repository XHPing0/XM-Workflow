"""Test the actual workspaces in a disposable Windows library. Optional screenshots for atlas review."""
import os
from pathlib import Path
import sys
from datetime import datetime, timedelta
from copy import deepcopy
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / "XM源码"), str(BASE / "portable"), str(BASE)]
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QML_DISABLE_DISK_CACHE="1",
                  XM_TEST_SOURCE="1")
from PySide6.QtCore import Qt, QSize, QTimer, QRect, QPoint, QEvent
from PySide6.QtGui import QFont, QFontDatabase, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QDialog
from test_fusion import Window, isolated_window, Controls, FusionShell, texture
from mainapp.xm_control import documents
from mainapp.qml_canvas.fusion_graph import sample_graph, position_sample

NAMES = "Editor Nodes Library Properties Recognition Window Scenes Subflows Run-center Debug Performance Triggers Watchdog Incidents Demo History Actions Routes YOLO Floating Package Settings Run-navigation Toolbox".split()


class Case:
    def __init__(self, app, window, controls, atlas, output, errors):
        self.app, self.window, self.controls = app, window, controls
        self.root = controls.root
        window._xm_controls = controls
        self.shell = FusionShell(controls)
        self.atlas, self.output, self.errors = atlas, output, errors
        self.name = "每日奖励领取"
        self.path = self.root / ".xm-assets" / "领取.png"
        self.path.parent.mkdir(exist_ok=True)
        self.template = texture(atlas,"01-Editor.png",QRect(1310,228,334,127))
        self.frame = texture(atlas,"15-Demo.png",QRect(32,170,783,357))
        if not atlas:
            # Non-uniform calibration target for crop, offset and DPI checks without atlas assets.
            from PySide6.QtGui import QPainter, QColor
            painter=QPainter(self.frame)
            painter.fillRect(315,215,198,64,QColor("#56c8e5"))
            painter.fillRect(330,220,48,44,QColor("#2572d1"))
            painter.fillRect(405,240,105,15,QColor("#13314c"))
            painter.end()
        assert self.template.save(str(self.path))
        self.base = sample_graph(self.path)
        window.resize(1672,941)
        window.show()
        QTest.qWait(150)
        self.create(self.name,self.base)
        self.controls.canvas.open(self.name)
        QTest.qWait(250)
        position_sample(self.window)
        QTest.qWait(100)
        self.check()

    def create(self, name, graph):
        (self.root/name).mkdir(exist_ok=True)
        documents.save_new_canvas(self.root,name,graph)

    def check(self):
        assert not self.errors, self.errors[:3]
        assert not self.window.view.errors(), self.window.view.errors()

    def snap(self, index, widget=None, *, small=True):
        widget = widget or self.window
        QTest.qWait(130)
        self.shell.refresh()
        self.app.processEvents()
        self.check()
        original = widget.size()
        assert widget.isVisible()
        def grab(filename):
            self.app.processEvents()
            image = widget.grab()
            assert not image.isNull()
            self.check()
            if self.output:
                assert image.save(str(self.output/(filename+".png")))
        prefix = f"{index:02d}-{NAMES[index-1]}" if isinstance(index,int) else index
        grab(prefix)
        if small:
            for size in ((1280,720),(1024,640),(960,510)):
                widget.resize(*size)
                QTest.qWait(90)
                assert widget.size() == QSize(*size), widget.size()
                if size[0]==1280:
                    grab(prefix+"-small")
                self.check()
            widget.resize(original)
            QTest.qWait(110)
        print("PASS",prefix,flush=True)

    def editor(self):
        self.shell.switch(0)
        self.window.resize(1672,941)
        QTest.qWait(130)
        position_sample(self.window)
        QTest.qWait(100)
        self.check()

    def library(self):
        names=[self.name,"每日签到","任务巡检","整理背包","返回主页"]
        for i,name in enumerate(names[1:]):
            graph=sample_graph(self.path,name)
            for j in range([8,14,4,2][i]):
                graph["nodes"].append(dict(id=5+j,type="延迟",params={"时长":30},card_id=f"D{j+1:03d}",
                                           workflow=name,x=1200+250*j,y=465))
            self.create(name,graph)
            stamp=(datetime.now()-timedelta(hours=i*18+1)).timestamp()
            os.utime(self.root/name/(name+".af"),(stamp,stamp))
        index = self.shell.index
        index.folders={"每日任务":names[:],"识别工具":[],"公共流程":[]}
        index.save()
        self.shell.editor.library.tabs[1].click()
        page=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="library"
        page.choose("每日任务")
        page.groups.setCurrentRow(0)
        before = self.controls.canvas.snapshot(False)
        self.snap(3)
        assert page.rows.rowCount()==5
        page.search.setText("签到")
        assert page.picked=="每日签到" and page.rows.rowCount()==1
        assert self.controls.canvas.snapshot(False)==before
        page.star.click()
        page.search.clear()
        page.stars.click()
        assert page.picked=="每日签到" and page.rows.rowCount()==1
        page.assign("公共流程")
        page.choose("公共流程")
        assert page.rows.rowCount()==1
        with patch.object(QInputDialog,"getText",return_value=("周末签到",True)):
            page.copy_button.click()
        assert documents.read(self.root,"周末签到").graph["nodes"][0]["workflow"]=="周末签到"
        with patch.object(QInputDialog,"getText",return_value=("周末签到记录",True)):
            page.rename_button.click()
        assert (self.root/"周末签到记录"/"周末签到记录.af").is_file()
        assert (self.root/"每日签到"/"每日签到.af").is_file()
        page.choose("每日任务")
        page.rows.choose(self.name)
        page.open_button.click()
        assert self.shell.tab()==0 and self.shell.page_id()=="editor"
        assert self.controls.canvas.snapshot(False)["canvas_revision"]==before["canvas_revision"]
        self.check()


    def properties(self):
        self.editor()
        w=self.window
        shell=self.shell
        w.scene.clearSelection()
        w.scene.nodes[2].setSelected(True)
        shell.editor.inspector.expand.click()
        result=dict(matched=True,threshold=.9,score=.968,duration_ms=18,box=[1,1,300,100])
        page=shell.pages.currentWidget()
        assert shell.page_id()=="detail"
        page.show_result(result)
        self.snap(2)
        page.point.click()
        assert self.controls.manager.fusion_breakpoints
        assert w.scene.nodes[2].params["调试断点"]
        page.point.click()
        shell.back()
        w.scene.clearSelection()
        mouse=w.scene.nodes[3]
        mouse.params.update({"X轴偏移最小值":0,"X轴偏移最大值":0,"长按时长":50})
        mouse.setSelected(True)
        QTest.qWait(120)
        w.view._open_node_editor(3)
        page=shell.pages.currentWidget()
        assert shell.page_id()=="properties"
        self.snap(4)
        page.key.controls[1].click()
        page.cancel()
        assert mouse.params["按键"]=="左键" and w.view.parent() is shell.editor
        mouse.params.update({"X轴偏移最小值":-4,"X轴偏移最大值":13})
        w.view._open_node_editor(3)
        page=shell.pages.currentWidget()
        assert page.offsets[0].text()=="-4 ~ 13 px"
        page.key.controls[2].click()
        page.offsets[1].setText("-9 ~ 2")
        page.tab(2)
        assert "没有发送" in page.diagnosis.text()
        page.apply_button.click()
        assert mouse.params["按键"]=="中键" and mouse.params["X轴偏移最大值"]==13
        assert mouse.params["Y轴偏移最小值"]==-9
        assert len(w.scene.edges)==4
        shell.bar.undo.click()
        assert mouse.params["按键"]=="左键" and "Y轴偏移最小值" not in mouse.params
        shell.bar.undo.click()
        self.check()

    def wait(self, check, ms=5000):
        from time import monotonic, sleep
        deadline=monotonic()+ms/1000
        while not check() and monotonic()<deadline:
            self.app.processEvents()
            sleep(.01)
            self.check()
        assert check(), "UI job timeout"

    def vision(self):
        from mainapp.xm_control.fusion_capture import Source
        from mainapp.xm_control.frames import Frame
        from mainapp.zujian import window_target_store
        import types
        frame=Frame(self.frame.convertToFormat(QImage.Format_RGBA8888),[0,0,783,357],"测试")
        self.editor()
        self.shell.open("detail",node=self.window.scene.nodes[2])
        detail=self.shell.pages.currentWidget()
        detail.test.click()
        rec=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="recognition"
        rec.set_frame(frame)
        rec.picked([245,46,343,268])
        rec.pick("template")
        rec.picked([315,215,198,64])
        rec.test.click()
        self.wait(lambda:rec.work.future is None,15000)
        assert rec.result.get("matched"),rec.failure.text()
        assert rec.result["hit_rect"]==[315,215,198,64],rec.result.get("hit_rect")
        original=rec.result["frame_id"]
        self.snap(5)
        rec.paint.controls[0].click()
        assert not rec.image.boxes
        rec.reverse.click()
        rec.compare()
        self.wait(lambda:rec.work.future is None)
        assert not rec.result["matched"] and rec.result["raw_match"]
        rec.reverse.click()
        rec.tab(2)
        rec.point((343,235))
        rec.compare()
        self.wait(lambda:rec.work.future is None)
        assert rec.result.get("matched") and rec.result["frame_id"]==original,rec.failure.text()
        rec.tab(0)
        rec.compare()
        self.wait(lambda:rec.work.future is None)
        assert rec.result["frame_id"]==original
        rec.save.click()
        assert self.shell.page_id()=="detail"
        assert detail.result.get("matched") and "识别模板" in self.window.scene.nodes[2].params["图片列表"][0]["name"]
        self.shell.back()
        self.shell.bar.undo.click()
        assert self.window.scene.nodes[2].params["图片列表"][0]["name"]=="领取-90"
        self.shell.switch(2)
        names=["游戏窗口","资源管理器","记事本"]
        rows=[dict(pid=44+i,hwnd=80+i,title=name,process_path="sample.exe",class_name="Demo",
                   client_rect=[0,0,783,357],window_id=str(i),minimized=False,dpi=96) for i,name in enumerate(names)]
        provider=types.SimpleNamespace(options={r["window_id"]:r for r in rows},
                                       list_windows=lambda *args:dict(windows=rows))
        saved=[]
        def save(entry):
            saved.append(entry)
        with patch.object(Source,"grab",return_value=frame),patch.object(Source,"validate",return_value=rows[0]), \
                patch.object(window_target_store,"load_window_bindings",return_value=saved), \
                patch.object(window_target_store,"add_window_binding",side_effect=save):
            page=self.shell.open("window",provider=provider)
            page.windows.setCurrentRow(0)
            self.wait(lambda:page.frame is not None)
            for zoom in (0,1,3):
                page.zoom.setCurrentIndex(zoom)
                area=page.preview.display_rect((310,140,20,14))
                assert page.preview.local(area.center())==(320,147)
            page.zoom.setCurrentIndex(0)
            page.picked((254,58,314,238))
            self.snap(6)
            page.confirm_button.click()
            assert saved[0]["xm_capture"]["region"]==[254,58,314,238]
            assert self.shell.page_id()=="tools"
            assert not self.controls.visual.isChecked() and not self.controls.recordings.grant.isChecked()
        self.shell.capture_source=None
        self.window._refresh_window_binding_status()
        self.shell.switch(0)
        self.check()

    def scenes(self):
        from mainapp.script_engine import scenes
        from mainapp.xm_control.frames import Frame
        from PySide6.QtCore import QPointF
        self.editor()
        graph=self.window.scene
        names=["背包已满","奖励弹窗","任务列表","游戏主页"]
        keys=["bag_full","reward","tasks","home"]
        settings=graph.workflow_settings
        entries=[]
        for i,(name,key) in enumerate(zip(names,keys)):
            args={"坐标":"377,228","颜色":self.frame.pixelColor(377,228).name() if i==1 else "#ff0000"}
            entries.append(scenes.from_card(key,name,"颜色",args))
        settings["scenes"]=entries
        settings["workflow_id"]="test_task"
        values=[dict(branch_id=k,scene_id=k,priority=100-20*i,confirm_frames=[1,2,2,3][i],
                     hold_ms=300 if i==1 else 0,enabled=True) for i,k in enumerate(keys)]
        node=graph.add_node("场景",QPointF(1300,120),self.name,initial_params=dict(candidates=values))
        self.window.view._open_node_editor(node.node_id)
        page=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="scenes"
        page.table.setCurrentCell(1,0)
        page.preview(Frame(self.frame,[0,0,783,357],"测试"))
        self.wait(lambda:page.work.future is None)
        assert page.results["reward"]["matched"]
        self.snap(7)
        page.fields["priority"].setValue(91)
        page.move(1,0)
        page.toggles[2].click()
        page.apply()
        assert node.params["candidates"][0]["priority"]==91
        assert node.params["candidates"][0]["branch_id"]=="reward"
        assert not node.params["candidates"][2]["enabled"]
        assert "场景·reward" in dict(node.outputs)
        self.shell.bar.undo.click()
        assert node.params["candidates"][1]["priority"]==80
        assert "场景·reward" in dict(node.outputs)
        self.shell.bar.redo.click()
        assert node.params["candidates"][0]["priority"]==91
        self.shell.bar.undo.click()
        self.check()

    def calls(self):
        from PySide6.QtCore import QPointF
        self.editor()
        graph=self.window.scene
        graph.workflow_settings["contract"]={"inputs":[dict(name="目标区域",type="rect")],"results":["无奖励"]}
        names=["领取奖励","整理背包子流程","确认弹窗","返回主界面"]
        for i,name in enumerate(names):
            sub=sample_graph(self.path,name)
            sub["settings"].update(workflow_id=f"child{i}",contract={
                "inputs":[dict(name="识别区域",type="rect"),dict(name="次数上限",type="integer")],
                "outputs":[dict(name="领取数量",type="integer")],"results":["无奖励"]})
            sub["nodes"][-1]["params"]["values"]={"领取数量":2}
            self.create(name,sub)
        values=dict(workflow_id="child0",inputs={"识别区域":{"var":"目标区域"},"次数上限":3},
                    outputs={"领取数量":"已领取"},results=["无奖励"],timeout_ms=30000)
        node=graph.add_node("调用",QPointF(1650,230),self.name,initial_params=deepcopy(values))
        self.window.view._open_node_editor(node.node_id)
        page=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="subflows" and page.params()["inputs"]==values["inputs"]
        self.snap(8)
        page.retry.setCurrentIndex(1)
        try:
            page.params()
            raise AssertionError("unsafe retries")
        except ValueError as exc:
            assert "外部动作" in str(exc),str(exc)
        page.retry.setCurrentIndex(0)
        page.current["inputs"]["次数上限"]="错误类型"
        page.validate()
        assert "请检查" in page.valid.text()
        page.current["inputs"]["次数上限"]=7
        page.lock.setChecked(True)
        page.apply()
        assert node.params["inputs"]["次数上限"]==7 and len(node.params["revision"])==64
        self.shell.bar.undo.click()
        assert node.params["inputs"]["次数上限"]==3 and "revision" not in node.params
        self.check()

def run(atlas=None,output=None,only=()):
    app = QApplication([])
    for face in ("msyh.ttc","msyhbd.ttc","arial.ttf","arialbd.ttf"):
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/"+face)
    app.setFont(QFont("Microsoft YaHei",10))
    errors=[]
    def record(*args):
        errors.append(str(args[1]))
        if len(errors)<=3:
            sys.__excepthook__(*args)
    sys.excepthook=record
    if output:
        output.mkdir(exist_ok=True,parents=True)
    with isolated_window(app,Window,show=False) as (window,base):
        controls=Controls(window)
        assert controls.root.is_relative_to(base)
        case=None
        try:
            case=Case(app,window,controls,atlas,output,errors)
            cases=["library","properties","vision","scenes","calls"]
            for item in only or cases:
                getattr(case,item)()
                case.check()
        finally:
            if case:
                case.shell.shutdown()
            controls.close()
    assert not errors,errors[:2]


if __name__=="__main__":
    paths=[Path(p).resolve() if p!="-" else None for p in sys.argv[1:3]]
    run(*paths,only=sys.argv[3:])
