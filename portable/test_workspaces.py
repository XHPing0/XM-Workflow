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
            cases=["library","properties"]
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
