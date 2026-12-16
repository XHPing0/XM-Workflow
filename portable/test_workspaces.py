"""Test the actual workspaces in a disposable Windows library. Optional screenshots for atlas review."""
import os
from pathlib import Path
import sys
from datetime import datetime, timedelta
from copy import deepcopy
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE / "portable"))
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QML_DISABLE_DISK_CACHE="1")
from PySide6.QtCore import Qt, QSize, QTimer, QRect, QPoint, QEvent
from PySide6.QtGui import QFont, QFontDatabase, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QDialog, QMessageBox
from test_fusion import Window, isolated_window, Controls, FusionShell, texture
from mainapp.xm_control import documents
from mainapp.qml_canvas.fusion_graph import sample_graph, position_sample

from mainapp.zujian.window_target_store import load_window_bindings as READ_TEST_BINDINGS

CREATE_MANAGER=Window._run_manager_ensure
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
            painter=QPainter(self.template)
            painter.fillRect(0,0,170,80,QColor("#f34662"))
            painter.fillRect(90,45,125,72,QColor("#fbed61"))
            painter.end()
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
        def check_numeric_widths():
            from mainapp.xm_control.fusion_kit import Spin
            page=self.shell.pages.currentWidget()
            library=self.shell.editor.library
            if library.workflows.isVisible():
                flows=library.workflows
                assert self.shell.pages.currentWidget() is self.shell.editor and self.window.view.isVisible()
                assert flows.rect().contains(flows.rows.geometry())
                assert not flows.create.geometry().intersects(flows.rows.geometry())
            if self.shell.page_id()=="settings":
                assert page.aside.geometry().right()<page.panel.x() and page.rect().contains(page.panel.geometry())
                for ctrl in page.live.values():
                    if ctrl.isVisible():
                        assert ctrl.parentWidget().rect().contains(ctrl.geometry()),(ctrl.accessibleName(),ctrl.geometry())
            for box in widget.findChildren(Spin):
                if not box.isVisibleTo(widget):
                    continue
                line=box.lineEdit()
                for value in (box.minimum(),box.maximum()):
                    label=box.prefix()+box.textFromValue(value)+box.suffix()
                    required=line.fontMetrics().horizontalAdvance(label)+4
                    assert line.width()>=required,(index,widget.size(),label,line.width(),required)
        def grab(filename):
            self.app.processEvents()
            image = widget.grab()
            assert not image.isNull()
            self.check()
            if self.output:
                assert image.save(str(self.output/(filename+".png")))
        prefix = f"{index:02d}-{NAMES[index-1]}" if isinstance(index,int) else index
        grab(prefix)
        check_numeric_widths()
        if small:
            for size in ((1280,720),(1024,640),(960,510)):
                widget.resize(*size)
                QTest.qWait(90)
                assert widget.size() == QSize(*size), widget.size()
                check_numeric_widths()
                if size[0]==1280:
                    grab(prefix+"-small")
                self.check()
            widget.resize(original)
            QTest.qWait(110)
            check_numeric_widths()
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
        library=self.shell.editor.library
        w=self.window
        before=self.controls.canvas.snapshot(False)
        library.tabs[1].click()
        page=library.workflows
        assert self.shell.page_id()=="editor" and not self.shell.stack
        assert page.isVisible() and w.view.isVisible() and library.tabs[1].isChecked()
        page.choose("每日任务")
        self.snap(3)
        anchor=library.fold.mapTo(w,QPoint(0,0))
        library.fold.click()
        self.wait(lambda:library.width()==52)
        assert library.fold.mapTo(w,QPoint(0,0))==anchor
        assert library.fold.isVisible() and library.tabs[1].isVisible()
        library.tabs[1].click()
        self.wait(lambda:library.width()==240)
        assert page.rows.count()==5
        page.search.setText("签到")
        assert page.rows.count()==1 and page.rows.item(0).text()=="每日签到"
        assert self.controls.canvas.snapshot(False)==before

        def click(name,more=False):
            row=page.rows.findItems(name,Qt.MatchExactly)[0]
            page.rows.scrollToItem(row)
            rect=page.rows.visualItemRect(row)
            pos=QPoint(rect.right()-12,rect.center().y()) if more else rect.center()
            QTest.mouseClick(page.rows.viewport(),Qt.LeftButton,pos=pos)
            QTest.qWait(160)
            self.check()

        click("每日签到",more=True)
        menu=self.app.activePopupWidget()
        assert menu and w.active_script==self.name
        favorite=next(a for a in menu.actions() if a.text()=="收藏")
        favorite.trigger()
        menu.close()
        page.search.clear()
        page.choose("@stars")
        assert page.rows.count()==1 and page.rows.item(0).text()=="每日签到"
        page.assign("每日签到","公共流程")
        page.choose("公共流程")
        assert page.rows.count()==1
        with patch.object(QInputDialog,"getText",return_value=("周末签到",True)):
            page.edit_name("每日签到",True)
        assert documents.read(self.root,"周末签到").graph["nodes"][0]["workflow"]=="周末签到"
        with patch.object(QInputDialog,"getText",return_value=("周末签到记录",True)):
            page.edit_name("周末签到",False)
        assert (self.root/"周末签到记录"/"周末签到记录.af").is_file()
        assert (self.root/"每日签到"/"每日签到.af").is_file()
        assert self.controls.canvas.snapshot(False)==before
        w.activateWindow()
        QTest.qWait(40)
        with patch.object(w,"_prompt_save_before_leave",return_value="save"):
            click("每日签到")
        assert w.active_script=="每日签到" and len(w.scene.nodes)==12
        assert self.shell.pages.currentWidget() is self.shell.editor and page.isVisible()
        assert self.shell.index.recent[0]=="每日签到"
        page.choose("")
        w.scene.add_node("延迟",w.scene._get_fast_place_position(w.active_script,w.view),w.active_script)
        edited=self.controls.canvas.snapshot(False)
        assert len(w.scene.nodes)==13 and w._script_needs_save(w.active_script)
        with patch.object(w,"_prompt_save_before_leave",return_value="cancel") as prompt:
            click("每日签到")
            prompt.assert_not_called()
            click(self.name)
            prompt.assert_called_once_with("每日签到")
            existing=w._tree_script_names()
            page.create.click()
            assert w._tree_script_names()==existing and w.active_script in w.script_on_disk
        with patch.object(w,"_prompt_save_before_leave",return_value="save"), \
                patch.object(w,"_workflow_file_path",return_value=str(self.root)), \
                patch.object(QMessageBox,"critical") as error:
            click(self.name)
            error.assert_called_once()
        assert self.controls.canvas.snapshot(False)==edited and w.active_script=="每日签到"
        assert page.rows.currentItem().text()==w.active_script
        page.search.setFocus()
        assert page.search.hasFocus()
        QTest.keyClick(page.search,Qt.Key_S,Qt.ControlModifier)
        assert len(documents.read(self.root,"每日签到").graph["nodes"])==13
        page.search.setText("奖励")
        with patch.object(w,"_prompt_save_before_leave",return_value="cancel") as prompt:
            QTest.keyClick(page.search,Qt.Key_Return)
            prompt.assert_not_called()
        assert w.active_script==self.name and len(w.scene.nodes)==4
        library.tabs[0].click()
        assert self.shell.page_id()=="editor" and library.query.isVisible()
        assert self.controls.canvas.snapshot(False)["canvas_revision"]==before["canvas_revision"]
        self.check()
        print("PASS inline workflow list, search, folders, file actions, click, unsaved cancellation and Ctrl+S")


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
        assert shell.page_id()=="editor" and shell.editor.inspector.node is mouse
        shell.editor.inspector.controls["workspace"].click()
        page=shell.pages.currentWidget()
        assert shell.page_id()=="properties"
        self.snap(4)
        page.key.controls[1].click()
        page.cancel()
        assert mouse.params["按键"]=="左键" and w.view.parent() is shell.editor
        mouse.params.update({"X轴偏移最小值":-4,"X轴偏移最大值":13})
        shell.open("properties",node=mouse)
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
        # Verify the arrow hit targets in the narrowest layout without sending OS input.
        self.window.resize(960,510)
        QTest.qWait(100)
        coord=rec.roi.fields[0]
        before=coord.value()
        for y,value in ((coord.height()//4,before+1),(3*coord.height()//4,before)):
            QTest.mouseClick(coord,Qt.LeftButton,Qt.NoModifier,QPoint(coord.width()-9,y))
            assert coord.value()==value,(coord.value(),value)
        self.window.resize(1672,941)
        QTest.qWait(100)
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
        self.shell.bar.undo.click()
        assert "capture_default" not in self.window.scene.workflow_settings
        self.shell.capture_source=None
        self.window._refresh_window_binding_status()
        self.shell.switch(0)
        self.check()

    def pixels(self):
        from mainapp.xm_control.frames import Frame
        self.editor()
        page,window=self.shell,self.window
        node=window.scene.nodes[2]
        original=deepcopy(node.params)
        assets=set(self.path.parent.glob("*"))
        frame=Frame(self.frame.convertToFormat(QImage.Format_RGBA8888),[0,0,783,357],"合成数据")
        window.view._open_node_editor(node.node_id)
        panel=page.editor.inspector
        assert panel.node is node
        panel.preview.expand_button.click()
        viewer=page.pages.currentWidget()
        assert viewer.action_mode=="view" and viewer.frame.image.size()==self.template.size()
        viewer.cancel_button.click()
        lab=panel.workspace("template",sample=frame)
        assert lab.action_mode=="template" and not lab.slide.goal
        assert page.status()["visual"]==dict(mode="template",test_panel_open=False,has_sample=True,read_only=False)
        lab.picked([315,215,198,64])
        lab.scope.setCurrentIndex(1)
        lab.scope_action(1)
        lab.pick('template')
        center=lab.image.rect().center()
        QTest.mousePress(lab.image,Qt.RightButton,pos=center)
        QTest.mouseRelease(lab.image,Qt.RightButton,pos=center+QPoint(40,16))
        assert not lab.image.pan.isNull() and lab.zoom.currentIndex()==0
        lab.zoom.activated.emit(0)
        assert lab.image.pan.isNull()
        presets=lab.zoom.count()
        for z in (0.525,0.55125,1.05,1.1025):
            lab.image.change_zoom(z)
            assert lab.zoom.count()==presets+1 and lab.zoom.currentData()==z
        lab.zoom.setCurrentIndex(lab.zoom.findData(2.))
        assert lab.zoom.count()==presets
        lab.panel_button.click()
        QTest.qWait(300)
        assert lab.image.zoom==2 and lab.image.region==(315,215,198,64) and lab.dock.isVisible()
        assert page.status()["visual"]["test_panel_open"] and page.status()["pending_edits"]
        lab.thumbnail.expand_button.click()
        enlarged=page.pages.currentWidget()
        assert enlarged.frame.image==frame.crop((315,215,198,64))
        enlarged.cancel_button.click()
        lab.panel_button.click()
        QTest.qWait(280)
        assert lab.frame is frame and not lab.dock.isVisible()
        with patch("mainapp.xm_control.frames.save_template",side_effect=AssertionError("试测不应写入模板")):
            lab.test.click()
            self.wait(lambda:lab.work.future is None,15000)
        assert lab.result.get("hit_rect")==[315,215,198,64],(lab.result,lab.failure.text())
        assert lab.result["frame_id"]==frame.frame_id and not lab.result["external_actions_executed"]
        # Selection changes only the template being edited. The whole list is tested.
        lab.engine.setCurrentIndex(1)
        lab.threshold.setValue(100)
        lab.template_list.setCurrentIndex(0)
        lab.threshold.setValue(100)
        lab.picked((245,46,343,268))
        lab.compare()
        self.wait(lambda:lab.work.future is None,15000)
        assert lab.result.get("hit_rect")==[315,215,198,64],(lab.result,lab.failure.text())
        assert lab.result["hit_count"]==1 and lab.selection==0
        for width in (960,1060,1240,1320,1440,1672):
            window.resize(width,max(510,width*9//16))
            QTest.qWait(65)
            for bar in (lab.header,lab.footer):
                assert bar.layout().minimumSize().width()<=bar.width(),(width,bar.objectName(),bar.layout().minimumSize())
        lab.full.click()
        assert window.isFullScreen()
        QTest.keyClick(lab.image,Qt.Key_Escape)
        QTest.qWait(100)
        assert not window.isFullScreen() and page.page_id()=="editor"
        assert node.params==original and set(self.path.parent.glob("*"))==assets
        lab=panel.workspace("area",sample=frame)
        lab.picked([240,49,337,254])
        self.snap("Pixels-Focus")
        before=lab.roi.value()
        QTest.keyClick(lab.image,Qt.Key_Up)
        assert lab.roi.value()==(240,48,337,254) and before!=(240,48,337,254)
        QTest.keyClick(lab.image,Qt.Key_Return)
        assert node.params["识别范围"]=="240,48,337,254"
        page.bar.undo.click()
        assert node.params==original
        lab=panel.workspace("area",sample=frame)
        lab.picked((250,48,337,254))
        lab.set_frame(frame,replace_range=True,temporary=True)
        assert lab.roi.value()==tuple(frame.rect) and lab.values()["识别范围"]=="250,48,337,254"
        lab.tab(2)
        lab.tab(0)
        lab.set_frame(frame,replace_range=True,temporary=False)
        assert lab.roi.value()==(250,48,337,254)
        def enter_x(x):
            field=lab.roi.fields[0]
            field.setFocus()
            field.selectAll()
            QTest.keyClicks(field,str(x))
        enter_x(242)
        QTest.mouseClick(lab.test,Qt.LeftButton)
        self.wait(lambda:lab.work.future is None,15000)
        assert lab.result.get("region")==[242,48,337,254],(lab.result,lab.failure.text())
        enter_x(241)
        QTest.mouseClick(lab.save,Qt.LeftButton)
        assert node.params["识别范围"]=="241,48,337,254",node.params
        page.bar.undo.click()
        assert node.params==original
        lab=panel.workspace("area",sample=frame)
        lab.drafts["OCR"]={"匹配文本":"确认","使用传入参数":True}
        lab.drafts["颜色"]={"识别坐标":"320,220","色值":"#112233"}
        lab.tab(1)
        lab.compare()
        assert not lab.work.future and "上一步" in lab.failure.text()
        assert lab.values()["使用传入参数"] and lab.values()["识别文本"]=="确认"
        lab.picked((245,46,343,268))
        assert not lab.values()["使用传入参数"]
        lab.tab(2)
        lab.tolerance[0].setValue(17)
        assert lab.values()["坐标"]=="320,220" and lab.values()["颜色"]=="#112233"
        lab.cancel()
        print("PASS single frozen sample, preview, slide, fullscreen restore, Esc rollback and one-step undo")

    def capture(self):
        from mainapp.xm_control.fusion_capture import Source,set_default,local_source
        from mainapp.xm_control.frames import Frame
        from mainapp.zujian import window_target_store
        from types import SimpleNamespace
        self.editor()
        frame=Frame(self.frame.convertToFormat(QImage.Format_RGBA8888),[0,0,783,357],"测试")
        row=dict(pid=44,hwnd=80,title="合成窗口",process_path="sample.exe",class_name="Demo",
                 client_rect=[0,0,783,357],window_id="0",minimized=False,dpi=96)
        provider=SimpleNamespace(options={"0":row},list_windows=lambda *a:dict(windows=[row]))
        node=self.window.scene.nodes[2]
        before=deepcopy(node.params)
        saved=[]
        target=(315,215,198,64)
        assert frame.crop(target).save(str(self.path))
        with patch.object(Source,"grab",return_value=frame) as grab,patch.object(Source,"validate",return_value=row), \
                patch.object(window_target_store,"load_window_bindings",return_value=saved), \
                patch.object(window_target_store,"add_window_binding",side_effect=saved.append):
            for original,initial,roi,match in [("",0,(0,0,260,200),False),("0,0,783,357",1,(0,0,260,200),False),
                                              ("",1,(254,58,314,238),True)]:
                node.params["识别范围"]=original
                rec=self.shell.open("recognition",node=node)
                page=self.shell.open("window",provider=provider,receiver=rec.use_sample)
                page.windows.setCurrentRow(0)
                self.wait(lambda:page.frame is not None)
                page.scope.setCurrentIndex(initial)
                page.live_control.click()
                assert page.live.isActive()
                picker=page.enlarge()
                previous=page.roi.value()
                picker.picked(roi)
                assert not page.live.isActive() and page.roi.value()==previous
                picker.save.click()
                assert self.shell.pages.currentWidget() is page and page.roi.value()==roi
                assert not page.live.isActive() and page.scope.currentIndex()==1
                page.confirm_button.click()
                self.check()
                assert not saved and "capture_default" not in self.window.scene.workflow_settings
                assert rec.image.image.size().toTuple()==roi[2:] and rec.roi.value()==roi
                assert rec.image.origin==roi[:2]
                rec.viewport.controls[1].click()
                assert rec.image.image.size().toTuple()==(783,357) and rec.image.boxes[0][0]==roi
                rec.test.click()
                self.wait(lambda:rec.work.future is None,15000)
                assert rec.result.get("region")==list(roi),rec.failure.toolTip()
                assert rec.result.get("matched") is match,rec.result
                assert not rec.result["external_actions_executed"]
                rec.viewport.controls[0].click()
                if match:
                    assert rec.result["hit_rect"]==list(target)
                    for zoom in (0,1):
                        rec.zoom.setCurrentIndex(zoom)
                        rect=rec.image.display_rect(target)
                        assert rec.image.local(rect.center())==(414,247)
                    rec.zoom.setCurrentIndex(0)
                    self.snap("05-Scoped")
                    rec.tab(2)
                    rec.point((100,90))
                    assert rec.failure.isVisible()
                    rec.point((343,235))
                    rec.compare()
                    self.wait(lambda:rec.work.future is None)
                    assert rec.result["matched"] and rec.result["point"]==[343,235]
                    count=grab.call_count
                    rec.auto.click()
                    self.wait(lambda:grab.call_count>=count+2)
                    rec.auto.click()
                    self.wait(lambda:rec.work.future is None)
                    assert not rec.continuous.isActive()
                rec.cancel()
                assert node.params["识别范围"]==original
            node.params=before
            page=self.shell.open("window",provider=provider)
            page.windows.setCurrentRow(0)
            self.wait(lambda:page.frame is not None)
            page.picked(roi)
            assert page.as_default.isChecked()
            page.confirm_button.click()
            assert len(saved)==1 and local_source(self.shell).region==roi
            again=self.shell.open("window",provider=provider)
            self.wait(lambda:again.frame is not None)
            assert again.roi.value()==roi and again.scope.currentIndex()==1
            self.shell.back()
            set_default(self.shell,None)
            assert local_source(self.shell) is None
            self.shell.bar.undo.click()
            assert local_source(self.shell).region==roi
            self.shell.bar.undo.click()
            assert local_source(self.shell) is None
        self.shell.capture_source=None
        self.window._refresh_window_binding_status()
        assert self.template.save(str(self.path))
        print("PASS scoped capture: excluded, included, temporary, coordinates, inheritance, refresh, undo",flush=True)

    def binding_disk(self):
        from mainapp.xm_control.fusion_capture import Source,workflow_source
        from mainapp.xm_control.frames import Frame
        from mainapp.zujian import window_target_store as store
        from types import SimpleNamespace
        self.editor()
        s,w=self.shell,self.window
        w.on_save()
        name="窗口保存验证"
        self.create(name,sample_graph(self.path,name))
        self.controls.canvas.open(name)
        QTest.qWait(100)
        path=self.root/"合成窗口绑定.json"
        frame=Frame(self.frame.convertToFormat(QImage.Format_RGBA8888),[0,0,783,357],"测试")
        row=dict(pid=44,hwnd=80,title="合成窗口",process_path="sample.exe",class_name="Demo",
                 client_rect=[0,0,783,357],window_id="0",minimized=False,dpi=144)
        provider=SimpleNamespace(options={"0":row},list_windows=lambda *a:dict(windows=[row]))
        roi=(254,58,314,238)
        with patch.object(store,"window_bindings_path",return_value=str(path)), \
                patch.object(store,"load_window_bindings",READ_TEST_BINDINGS), \
                patch.object(Source,"grab",return_value=frame),patch.object(Source,"validate",return_value=row):
            page=s.open("window",provider=provider)
            page.windows.setCurrentRow(0)
            self.wait(lambda:page.frame is not None)
            page.multi.setChecked(True)
            page.picked(roi)
            page.confirm_button.click()
            assert path.is_file() and store.load_window_bindings()[0]["xm_capture"]["region"]==list(roi)
            original=path.read_bytes()
            node=w.scene.nodes[2]
            s.edit_card(node)
            s.editor.inspector.controls["范围来源"].setCurrentIndex(0)
            w.on_save()
            self.controls.canvas.open(self.name)
            assert workflow_source(s) is None
            self.controls.canvas.open(name)
            QTest.qWait(120)
            assert workflow_source(s).region==roi and workflow_source(s).dpi==144
            node=w.scene.nodes[2]
            assert node.params["范围来源"]=="跟随捕获" and not node.params.get("识别范围")
            s.edit_card(node)
            s.editor.inspector.more.click()
            rec=s.pages.currentWidget()
            self.wait(lambda:rec.frame is not None)
            assert rec.roi.value()==roi and rec.image.image.size().toTuple()==roi[2:]
            assert rec.image.origin==roi[:2] and not rec.temporary
            rec.cancel()
            s.switch(2)
            s.tools.cards["recognition"].click()
            rec=s.pages.currentWidget()
            self.wait(lambda:rec.frame is not None)
            assert rec.bounds==roi and not rec.save.isEnabled()
            rec.cancel()
            assert path.read_bytes()==original
            self.controls.canvas.open(self.name)
            s.capture_source=None
        self.window._refresh_window_binding_status()
        self.editor()
        print("PASS binding file and native .af round trip, card and toolbox crop restored",flush=True)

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
        self.shell.edit_card(node)
        assert self.shell.page_id()=="editor" and self.shell.editor.inspector.node is node
        self.shell.editor.inspector.controls["workspace"].click()
        page=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="scenes"
        page.table.setCurrentCell(1,0)
        page.preview(Frame(self.frame,[0,0,783,357],"测试"))
        self.wait(lambda:page.work.future is None)
        assert page.results["reward"]["matched"]
        page.image.expand_button.click()
        assert self.shell.page_id()=="pixels" and self.shell.pages.currentWidget().frame is page.frame
        self.shell.back()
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
        self.shell.edit_card(node)
        assert self.shell.page_id()=="editor" and self.shell.editor.inspector.node is node
        self.shell.editor.inspector.controls["workspace"].click()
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

    def collapse(self):
        from mainapp.xm_control.fusion_run_test import preview_sample
        self.shell.switch(1)
        center=preview_sample(self.shell.center,self.frame)
        center.preview.overlay = ((314,219,193,59),(0,0,783,357),.968)
        width=center.preview.width()
        anchor=center.collapse.mapTo(self.window,QPoint(0,0))
        center.collapse.click()
        self.wait(lambda:center.sidebar.width()==52)
        assert center.sidebar.isVisible() and center.expand.isVisible() and center.collapsed
        assert center.collapse.mapTo(self.window,QPoint(0,0))==anchor
        assert center.preview.width()>width
        self.snap(9)
        if center.collapsed:
            center.expand.click()
        self.wait(lambda:center.sidebar.width()==200)
        assert center.sidebar.isVisible() and center.tracks.position==12400
        self.editor()

    def navigation(self):
        from mainapp.xm_control.fusion_run_rail import MODULES
        from mainapp.xm_control.fusion_library import Index
        from PySide6.QtWidgets import QMessageBox
        s,w=self.shell,self.window
        self.editor()
        s.switch(1)
        center=s.center
        rail=center.sidebar
        QTest.qWait(240)
        if center.collapsed:
            center.expand.click()
            self.wait(lambda:rail.width()==200)
        anchor=rail.fold.mapTo(w,QPoint(0,0))
        for i in (1,2,3,4,5,6,7,8,0):
            slug=MODULES[i]
            rail.buttons[i].click()
            self.app.processEvents()
            self.check()
            assert s.page_id()==slug and len(s.stack)==int(bool(i)),(s.page_id(),slug)
            assert rail.isVisible() and rail.buttons[i].marked and sum(b.marked for b in rail.buttons)==1
            assert rail.fold.mapTo(w,QPoint(0,0))==anchor
            assert self.controls.status()["workspace"]["navigation_module"]==slug
            rail.fold.click()
            self.wait(lambda:rail.width()==52)
            assert rail.fold.mapTo(w,QPoint(0,0))==anchor and all(b.isVisible() for b in rail.buttons)
            assert self.controls.status()["workspace"]["navigation_collapsed"]
            assert Index(self.controls).prefs["run_rail_collapsed"] is True
            if slug=="debug":
                self.snap("Debug-mini",small=False)
            rail.fold.click()
            self.wait(lambda:rail.width()==200)
            assert rail.fold.mapTo(w,QPoint(0,0))==anchor
        rail.buttons[6].click()
        active=s.pages.currentWidget()
        active.dirty=True
        with patch.object(QMessageBox,"question",return_value=QMessageBox.No):
            rail.buttons[2].click()
            assert s.pages.currentWidget() is active and active.dirty and rail.buttons[6].marked
        active.dirty=False
        rail.buttons[0].click()
        assert s.page_id()=="run"
        rail.fold.click()
        QTest.qWait(45)
        rail.fold.click()
        self.wait(lambda:rail.width()==200)
        QTest.keyClick(w,Qt.Key_B,Qt.ControlModifier)
        self.wait(lambda:rail.width()==52)
        rail.buttons[1].click()
        assert s.page_id()=="debug" and rail.width()==52
        QTest.keyClick(w,Qt.Key_B,Qt.ControlModifier)
        self.wait(lambda:rail.width()==200)
        w.resize(960,510)
        self.wait(lambda:rail.width()==52)
        rail.fold.click()
        self.wait(lambda:rail.width()==200)
        assert all(a.geometry().bottom()<b.y() for a,b in zip(rail.buttons,rail.buttons[1:]))
        rail.buttons[2].click()
        self.wait(lambda:rail.width()==52)
        assert s.page_id()=="performance"
        w.resize(1280,720)
        self.wait(lambda:rail.width()==200)
        assert rail.fold.mapTo(w,QPoint(0,0))==anchor
        self.editor()
        assert not s.parked and not rail.isVisible()
        print("PASS 9 run routes, anchored fold, compact rail, rapid reversal, shortcuts, dirty guard",flush=True)

    def debug(self):
        from mainapp.script_engine import DefaultNodeExecutor, ScriptSession, compile_workflow
        from mainapp.script_engine.services.base import RuntimeEnvironment, RecognitionOutcome, ActionOutcome
        from mainapp.script_engine.values import ParameterPacket, PointValue
        from mainapp.xm_control.stepping import StepGate
        from mainapp.xm_control.fusion_run_feed import Snapshot
        actions=[]
        class Inert:
            simulation_only=True
            def recognize(self,kind,params,env,token,packet=None,*,node_id=""):
                pt=PointValue("screen",960,690)
                return RecognitionOutcome(True,ParameterPacket({"matched_image_center":pt}),
                                          dict(matched_result_center=pt,score=.968))
            def execute_action(self,kind,params,env,token,packet=None):
                actions.append(kind)
                return ActionOutcome(None,dict(simulated=True))
            def release_session_inputs(self,sid):
                pass
        graph=deepcopy(self.base)
        graph["nodes"][2]["params"]["长按时长"]=50
        plan=compile_workflow(graph,self.name,str(self.path.parent))
        runtime=ScriptSession(plan,DefaultNodeExecutor(Inert()),RuntimeEnvironment(self.name,str(self.path.parent)))
        sid=runtime.session_id
        gate=StepGate(graph,["3"],pause_timeout=30,plan=plan)
        runtime.before_node=gate.before_node
        runtime.emitter.subscribe(self.controls.observe)
        with patch.object(self.controls.manager,"session_by_id",side_effect=lambda key:runtime if key==sid else None):
            runtime.start()
            try:
                self.wait(lambda:gate.snapshot()["waiting"] or not runtime.is_active)
                assert gate.snapshot()["waiting"]==["3"],self.controls.trace.select(self.name,sid)[0][-3:]
                self.shell.switch(1)
                self.shell.center.set_active(False)
                self.shell.center.apply(Snapshot({"session_id":sid,"name":self.name}))
                self.shell.center.nav[1][0].click()
                p=self.shell.pages.currentWidget()
                self.wait(lambda: p.invocation is not None)
                assert not actions and p.params.item(0,1).text()=="960, 690"
                assert "point" not in gate.snapshot()["entries"][0]
                assert "variables" not in gate.snapshot()["entries"][0]
                assert p.steps[0].isEnabled() and not p.steps[2].isEnabled()
                self.snap(10)
                p.search.setText("暂停")
                assert p.log.rowCount()==1
                self.shell.center.nav[2][0].click()
                perf=self.shell.pages.currentWidget()
                assert not p.timer.isActive() and perf.sid==sid and self.shell.run_sid()==sid
                self.shell.center.nav[1][0].click()
                assert self.shell.pages.currentWidget() is p and p.search.text()=="暂停" and not perf.timer.isActive()
                self.wait(lambda:p.session_data.get("session_id")==sid)
                assert p.session_data["debug"]["paused"] and self.shell.bar.shown_session==sid
                p.search.clear()
                p.tab.controls[1].click()
                assert p.tab.index()==1
                p.tab.controls[0].click()
                p.pane.controls[1].click()
                p.view.opened.emit(2)
                self.wait(lambda: p.stack.count()==2)
                assert set(gate.snapshot()["breakpoints"])=={"2","3"}
                p.view.opened.emit(2)
                p.invocation="obsolete"
                assert not p.command("step_into") and not actions
                self.wait(lambda: p.invocation!="obsolete")
                p.steps[0].click()
                self.wait(lambda:not runtime.is_active)
                assert len(actions)==1 and gate.local_inputs("2")=={}
                p.refresh()
                self.wait(lambda:not p.session_data.get("active"))
                assert not p.play.isEnabled()
                self.shell.back()
                old=self.shell.open("debug",sid="nonexistent")
                self.wait(lambda: not old.job.future)
                assert not old.session_data and not old.command("stop")
                self.editor()
            finally:
                runtime.stop()
                assert runtime.wait(3)

    def performance(self):
        from types import SimpleNamespace
        from math import sin
        import json
        from PySide6.QtWidgets import QFileDialog
        from mainapp.xm_control.fusion_run_feed import Snapshot
        from mainapp.xm_control import performance
        sid="perf-session"
        def push(kind,i=0,details=None,state="RUNNING"):
            event=SimpleNamespace(script_name=self.name,session_id=sid,kind=kind,state=state,
                                  seq=i,t_ms=i*100,invocation_id=str(i),node_id=str(i%4+1),card_id=str(i%4+1),
                                  timestamp=10.,message="",details=details or {})
            self.controls.performance.observe(event)
            self.controls.overview.observe(self.controls.trace.observe(event),self.controls.manager)
        with patch.object(performance,"time",SimpleNamespace(monotonic=lambda:t)):
            t=1000.
            push("state")
            for i in range(1,601):
                t=1000.+i/10
                elapsed=(50,13,4,9)[i%4]
                push("node_finished",i,dict(node_type=("等待画面稳定","识别领取按钮","点击领取","确认弹窗")[i%4],
                     duration_ms=elapsed+(i%7),frame_id=i,recognition_ms=14+sin(i/2)+sin(i/12)+(5 if i%90<6 else 0),
                     capture_ms=5+sin(i/3)*.25,queue_ms=1))
            push("state",601,state="COMPLETED")
        self.shell.switch(1)
        self.shell.center.set_active(False)
        self.shell.center.apply(Snapshot({"session_id":sid,"name":self.name}))
        self.shell.center.nav[2][0].click()
        page=self.shell.pages.currentWidget()
        self.wait(lambda:page.payload)
        assert page.metrics[0].text()=="10.0 FPS" and page.metrics[2].text()=="600"
        assert page.table.rowCount()==4 and page.table.item(0,0).text()=="等待画面稳定"
        self.snap(11)
        page.ranges.controls[0].click()
        self.wait(lambda:page.payload and page.payload["status"]["window_ms"]==10000)
        assert 100<=page.payload["status"]["retained"]<=101
        page.freeze.click()
        assert page.frozen and not page.ranges.isEnabled()
        output=self.root/"临时导出.json"
        with patch.object(QFileDialog,"getSaveFileName",return_value=(str(output),"")):
            page.export.click()
        obj=json.loads(output.read_text(encoding="utf-8"))
        assert obj["status"]["session_id"]==sid and obj["report"]["total"]==4 and "start" not in obj["status"]
        assert len(obj["trend"]["mean"]["queue_ms"])==120 and None in obj["trend"]["mean"]["queue_ms"]
        page.freeze.click()
        page.ranges.controls[2].click()
        self.wait(lambda:page.payload and page.payload["status"]["window_ms"]==0)
        self.shell.center.nav[0][0].click()
        assert self.shell.page_id()=="run"
        self.editor()

    def policy(self):
        from mainapp.script_engine import scenes
        from mainapp.xm_control.fusion_policy import set_option
        from mainapp.script_engine.errors import GraphCompileError
        self.editor()
        name="每日奖励领取 · 监护"
        graph=sample_graph(self.path,name)
        defs=[]
        for k,title,rect in (("bag","背包已满",QRect(757,272,340,163)), ("tasks","任务列表",QRect(758,616,341,153))):
            path=self.path.parent/(k+".png")
            assert texture(self.atlas,"12-Triggers.png",rect).save(str(path))
            defs.append(scenes.from_card(k,title,"图片",dict(识别范围="0,0,1920,1080",识别引擎="模板匹配",
                              图片列表=[{"name":k+"-90","file_base":k,"subfolder":"单张截图","saved_path":str(path)}])))
        for key,title in (("reward","奖励弹窗"),("network","网络提示"),("ad","活动公告")):
            defs.append(scenes.from_card(key,title,"颜色",dict(坐标="55,10",颜色="#123456")))
        for key,title in (("sort","整理背包任务"),("close","关闭弹窗")):
            sub=sample_graph(self.path,title)
            sub["settings"].update(workflow_id=key)
            self.create(title,sub)
        rows=[dict(trigger_id=k,name=n,enabled=i<2,scene_id=k,priority=[100,80,40][i],mode="observe")
              for i,(k,n) in enumerate((("bag","背包已满"),("network","网络提示"),("ad","活动公告")))]
        rows[0].update(mode="handle",handler=dict(workflow_id="sort",result="无奖励"),
                       resume="same_scene",resume_scene_id="tasks",repeat="edge",max_runs=1)
        watchdog=dict(enabled=True,rules=[dict(rule_id=k,response=r) for k,r in (
                      ("repeated_action","recover"),("no_progress","pause"),("scene_stay","log"),("window_invalid","pause"))],
                      recovery=dict(handler=dict(workflow_id="close",result="无奖励"),scene_id="reward",resume="same_scene",
                                    resume_scene_id="tasks"))
        graph["settings"].update(workflow_id="root_policy",scenes=defs,triggers=rows,watchdog=watchdog)
        self.create(name,graph)
        self.window.on_save()
        self.controls.canvas.open(name)
        QTest.qWait(120)
        scene=self.window.scene
        self.shell.switch(1)
        self.shell.center.nav[6][0].click()
        page=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="triggers" and not page.dirty
        assert not page.before.image.isNull() and not page.after.image.isNull()
        self.snap(12)
        page.add()
        assert not page.current()["enabled"] and len(page.rows)==4
        page.remove()
        page.move(2,1)
        page.toggles[1].click()
        page.limits["priority"].setValue(49)
        set_option(page.fields["mode"],"stop")
        page.commit()
        self.shell.back()
        setting=scene.workflow_settings["triggers"][1]
        assert setting["priority"]==49 and setting["enabled"] and setting["mode"]=="stop"
        self.shell.edit(False)
        assert scene.workflow_settings["triggers"][1]["trigger_id"]=="network"
        self.shell.edit(True)
        assert scene.workflow_settings["triggers"][1]==setting
        self.shell.center.nav[7][0].click()
        page=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="watchdog" and not page.dirty
        self.snap(13)
        page.tabs.controls[1].click()
        assert page.limits["attempts"].isVisible()
        page.limits["attempts"].setValue(2)
        try:
            page.commit()
            raise AssertionError("handler with effects must not be retried")
        except (GraphCompileError,ValueError) as exc:
            assert "不能自动重试" in str(exc),str(exc)
        page.limits["attempts"].setValue(1)
        page.tabs.controls[0].click()
        page.toggles[2].click()
        page.commit()
        self.shell.back()
        assert scene.workflow_settings["watchdog"]["rules"][2]["enabled"] is False
        self.shell.edit(False)
        assert scene.workflow_settings["watchdog"]["rules"][2].get("enabled",True)
        p=self.shell.open("watchdog")
        scene.workflow_settings["monitor_target"]={"title":"变化"}
        try:
            p.commit()
            raise AssertionError("stale settings applied")
        except ValueError as exc:
            assert "变化" in str(exc)
        scene.workflow_settings.pop("monitor_target")
        p.cancel()
        self.editor()
        self.window.on_save()
        self.controls.canvas.open(self.name)

    def archive(self,name,image,end=20000,events=(),audio=False,created=None):
        from mainapp.xm_control.history import Archive,options
        from mainapp.xm_control.recorder import Recorder,encode
        from mainapp.script_engine import compile_workflow
        from mainapp.script_engine.telemetry import RunClock
        from types import SimpleNamespace
        from uuid import uuid4
        from math import sin
        from array import array
        source=SimpleNamespace(rect=(0,0,image.width(),image.height()),dpi=96)
        plan=compile_workflow(self.base,self.name,str(self.path.parent))
        session=SimpleNamespace(plan=plan,clock=RunClock(),session_id=uuid4().hex)
        opts=options([image.width(),image.height()])
        rec=Recorder(self.controls.recordings.library,session,source,opts)
        data,_=encode(image,source.rect,opts)
        rec.info.update(name=name,start_ms=0,capture_start_ms=0,audio=audio)
        if created:
            rec.info["created_at"]=created
        writer=Archive(rec.library,rec.info,rec.snapshot)
        try:
            for i in range(0,end+1,1000):
                writer.append(dict(kind="sample",track="video",t_ms=i,frame_id=i//1000,stream_id="test",roi=list(source.rect)),data)
            for e in events:
                writer.append(e)
            if audio:
                for t in range(0,end,100):
                    raw=array("h",(int(21000*sin(i*.16)*(sin(t/812)**4+.15)*(.58+.39*sin(t/147))) for i in range(1600))).tobytes()
                    writer.append(dict(kind="pcm16",track="audio",t_ms=t,end_ms=t+100),raw)
            writer.finish(end,True)
        finally:
            writer.close()
        return rec

    def incidents(self):
        from mainapp.xm_control.fusion_run_feed import Snapshot
        from mainapp.xm_control.fusion_archive import incident_context,graph_view
        from types import SimpleNamespace
        from uuid import uuid4
        pic=texture(self.atlas,"14-Incidents.png",QRect(691,242,945,345))
        ident=uuid4().hex
        event=dict(incident_id=ident,seq=28,t_ms=8000,frame_id=8,stream_id="test",kind="watchdog.incident",track="workflow",node_id="3")
        rec=self.archive(self.name,pic,events=[event,{**event,"track":"incident","seq":None}])
        sid=rec.session.session_id
        for i,(h,m,s,k,status) in enumerate(((9,12,40,"window_invalid","stopped"),(11,9,2,"no_progress","recovered"),
                                               (14,25,18,"repeated_action","stopped"))):
            row=dict(incident_id=ident if i==2 else uuid4().hex,session_id=sid,name=self.name,source_revision=rec.info["source_revision"],
                     created_at=datetime.now().replace(hour=h,minute=m,second=s).timestamp(),t_ms=8000,event_seq=28,rule_id=k,
                     rules=[k],reason="恢复验证失败，任务已停止。",action="pause",status=status,
                     hits=[dict(rule_id=k,value=8,threshold=8,unit="次")],node_id="3",checkpoint_id="任务列表",
                     call_stack=[],sequence=[],attempts=1,evidence="playback_available" if i==2 else "not_recording",
                     recording_id=rec.key if i==2 else None)
            self.controls.incidents.observe(SimpleNamespace(kind="watchdog.incident",details=row))
        self.shell.switch(1)
        self.shell.center.set_active(False)
        self.shell.center.apply(Snapshot({"session_id":sid,"name":self.name}))
        self.shell.center.nav[3][0].click()
        p=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="incidents"
        p.when.setCurrentIndex(1)
        self.wait(lambda:p.play.isEnabled())
        assert p.list.count()==3 and p.current()["incident_id"]==ident
        assert not p.frame.image.isNull() and not p.near.isVisible()
        assert len(graph_view(p.snapshot,"")["nodes"])==4
        self.controls._last_notified=self.controls.incidents.changed
        self.shell.notice.hide()
        self.snap(14)
        p.frame.expand_button.click()
        assert self.shell.page_id()=="pixels" and self.shell.pages.currentWidget().frame.image==p.frame.image
        self.shell.back()
        self.wait(lambda:p.play.isEnabled())
        p.list.setCurrentRow(1)
        assert not p.play.isEnabled() and p.frame.image.isNull()
        p.toggle_search()
        p.search.setText(ident)
        self.wait(lambda:p.workflow.isEnabled())
        assert len(p.rows)==1
        for updates in (dict(session_id="z"*32),dict(source_revision="wrong")):
            try:
                incident_context(rec.library,dict(row,**updates))
                raise AssertionError("wrong incident accepted")
            except ValueError as exc:
                assert "不一致" in str(exc)
        assert "相邻" in incident_context(rec.library,dict(row,event_seq=900))[2]
        p.play.click()
        hist=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="history"
        self.wait(lambda:hist.transport.loaded is not None)
        assert hist.key==rec.key and hist.transport.position==8000 and hist.notice.text().endswith("08.000")
        self.shell.back()
        self.wait(lambda:p.play.isEnabled())
        self.shell.back()
        self.editor()

    def history(self):
        from mainapp.xm_control import narration,timeline
        from mainapp.xm_control.fusion_media import parse
        from PySide6.QtWidgets import QMessageBox
        defaults=[]
        date=datetime.now()
        for i,(name,duration,rect) in enumerate((("任务巡检",42000,QRect(51,586,246,126)),
                  ("整理背包",68000,QRect(51,416,246,126)),(self.name,20000,QRect(679,229,939,356)))):
            frame=texture(self.atlas,"16-History.png",rect)
            rec=self.archive(name,frame,duration,created=date.timestamp()+i*600,audio=i==2)
            defaults.append(rec.key)
        library=rec.library
        library.change(rec.key,protect=True)
        sandbox=self.shell.open("recognition")
        sandbox.history_frame()
        pick=self.shell.pages.currentWidget()
        self.wait(lambda:bool(pick.key) and pick.transport.loaded is not None)
        pick.export.click()
        self.wait(lambda:self.shell.pages.currentWidget() is sandbox)
        self.check()
        assert self.shell.pages.currentWidget() is sandbox and "历史画面" in sandbox.frame.source
        assert sandbox.frame.rect==list(sandbox.bounds) and not sandbox.bound_source
        assert "JPEG" in sandbox.quality
        sandbox.cancel()
        assert parse("01:15.123")==75123 and parse("5.0")==5000
        self.shell.switch(1)
        self.shell.center.set_active(False)
        from mainapp.xm_control.fusion_run_feed import Snapshot
        self.shell.center.apply(Snapshot({}))
        self.shell.center.nav[4][0].click()
        p=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="history"
        self.wait(lambda:p.transport.loaded is not None and len(p.thumbs)>=3)
        assert p.key==rec.key and p.protect.isChecked() and not p.trash.isEnabled()
        p.strip.handles.emit(5000,15000)
        assert p.start.value==5000 and p.end.value==15000
        self.snap(16)
        p.transport.seek(7000)
        self.wait(lambda:p.transport.loaded==p.transport.wanted)
        p.image.expand_button.click()
        viewer=self.shell.pages.currentWidget()
        assert self.shell.page_id()=="pixels" and viewer.frame.image==p.transport.raw
        assert not p.active and "JPEG" in viewer.quality
        viewer.cancel_button.click()
        self.wait(lambda:p.transport.loaded==7000)
        assert p.strip.selection==(5000,15000)
        self.shell.center.nav[3][0].click()
        assert not p.active and not p.transport.timer.isActive()
        self.shell.center.nav[4][0].click()
        assert self.shell.pages.currentWidget() is p
        self.wait(lambda:p.transport.loaded is not None)
        assert p.transport.position==7000 and p.strip.selection==(5000,15000)
        p.transport.seek(5000)
        p.start.changed.emit(15001)
        assert p.strip.selection==(5000,15000)
        p.play.click()
        self.wait(lambda:p.transport.position>5000)
        p.play.click()
        assert p.transport.started is None
        p.protect.click()
        assert p.trash.isEnabled()
        p.audio.setChecked(True)
        p.export.click()
        self.wait(lambda:not p.busy and p.key!=rec.key and bool(p.key) and p.transport.loaded is not None)
        key=p.key
        with library.open(key) as (_,info):
            assert info["protected"] and info["audio"] and info["start_ms"]==5000 and info["end_ms"]==15000
            assert info["frames"]==10
        assert not p.trash.isEnabled()
        p.protect.click()
        with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes):
            p.trash.click()
        self.wait(lambda:p.key and p.key!=key and p.transport.loaded is not None)
        assert key not in library.sizes() and rec.key in library.sizes()
        p.query.setText("整理背包")
        self.wait(lambda:len(p.rows)==1 and p.key==defaults[1] and p.transport.loaded is not None)
        p.query.clear()
        self.wait(lambda:len(p.rows)>=3)
        self.editor()

    def demo(self):
        from mainapp.xm_control import narration,timeline
        from PySide6.QtWidgets import QMessageBox
        events=[dict(kind=k,track="mouse" if k=="click" else "workflow",t_ms=t,end_ms=t+50,
                    gesture={"point":[440,237]} if k=="click" else {}) for k,t in
                    (("click",1100),("stability.end",5100),("click",12400),("click",15500),("click",18100))]
        rec=self.archive(self.name,self.frame,events=events,audio=True)
        library=rec.library
        rows=[dict(text=text,start_ms=a*1000,end_ms=b*1000) for a,b,text in (
            (1,4,"先打开任务列表。"),(5,9,"等页面加载完成。"),(10,15,"看到领取按钮再点击。"),
            (15,18,"有弹窗就点确定。"),(18,20,"没有奖励就返回主页。"))]
        narration.save_captions(library,rec.key,rows,0)
        self.shell.switch(1)
        page=self.shell.open("demo",key=rec.key,sid=rec.session.session_id)
        self.wait(lambda:page.transport.loaded is not None)
        assert len(page.cues)==5 and len(page.actions)==5 and any(page.wave.samples)
        page.list.setCurrentRow(2)
        page.wave.sought.emit(12400)
        self.wait(lambda:page.transport.loaded==12000)
        assert page.wave.selection==(10000,15000)
        self.snap(15)
        page.image.expand_button.click()
        assert self.shell.page_id()=="pixels" and page.transport.started is None
        self.shell.back()
        assert page.transport.position==12400 and page.wave.selection==(10000,15000)
        page.tabs.controls[1].click()
        page.list.setCurrentRow(2)
        assert page.transport.position==12400 and not page.add.isVisible()
        page.tabs.controls[0].click()
        page.list.setCurrentRow(2)
        page.begin.changed.emit(9999)
        assert page.cues[2]["start_ms"]==9999
        page.end.changed.emit(400)
        assert page.cues[2]["end_ms"]==15000
        with patch.object(QInputDialog,"getMultiLineText",return_value=("确认领取。",True)):
            page.edit()
            page.add_cue()
        assert len(page.cues)==6
        page.remove()
        assert len(page.cues)==5 and page.dirty
        page.transport.seek(5200)
        with patch.object(QInputDialog,"getText",return_value=("核对加载",True)):
            page.marker()
        with patch.object(page.transport.voice,"start") as output:
            page.preview()
            assert output.called
            page.transport.pause()
        self.controls.recordings.replay.grant(rec.key,"image",True)
        page.commit()
        assert rec.key not in self.controls.recordings.replay.permissions["image"]
        assert not page.dirty
        out=timeline.timeline(library,rec.key,detailed=True,tracks=["marker"])["events"]
        assert len(out)==1 and out[0]["label"]=="核对加载"
        with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes), \
             patch.object(narration,"transcribe",return_value=[dict(text="本地识别结果",start_ms=6000,end_ms=13000)]):
            page.auto.click()
            self.wait(lambda:not page.job.future)
        assert len(page.cues)==1 and page.dirty
        narration.save_captions(library,rec.key,rows,2)
        try:
            page.commit()
            raise AssertionError("stale cue revision")
        except ValueError as e:
            assert "REVISION_CONFLICT" in str(e)
        with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes):
            self.shell.back()
        library.change(rec.key,protect=True)
        page=self.shell.open("demo",key=rec.key)
        self.wait(lambda:bool(page.data))
        assert not page.save.isEnabled() and not page.auto.isEnabled()
        page.remove()
        assert len(page.cues)==5
        self.editor()

    def actions(self):
        from mainapp.zujian import draft_jslz,script_recording
        from PySide6.QtCore import QPointF
        from unittest.mock import Mock
        self.editor()
        node=self.window.scene.add_node("录制",QPointF(1100,280),self.name)
        self.shell.edit_card(node)
        assert self.shell.page_id()=="editor" and self.shell.editor.inspector.node is node
        self.shell.editor.inspector.controls["workspace"].click()
        assert self.shell.page_id()=="actions"
        p=self.shell.pages.currentWidget()
        actions=[dict(type=t,time_ms=at,x=1060,y=790,button=b,vk=vk) for t,at,b,vk in (
            ("mouse_move",0,"",0),("mouse_down",320,"left",0),("mouse_up",370,"left",0),
            ("key_down",870,"",27),("key_up",960,"",27))]
        config=dict(mode="键盘 + 鼠标",coord="相对窗口",scope="绑定窗口")
        p.load(actions,config,dict(window_rect=[100,100,1900,1080]))
        p.table.setCurrentCell(1,0)
        assert p.x_value.value()==960 and p.hold.value()==50
        self.snap(17)
        assert len(p.rows)==5
        p.x_value.setValue(966)
        p.hold.setValue(72)
        assert p.events[2]["x"]==1066 and p.events[-1]["time_ms"]==982
        p.undo.click()
        assert p.events[-1]["time_ms"]==960
        p.erase.click()
        assert len(p.events)==3
        p.undo.click()
        assert p.events[2]["x"]==1066
        p.table.setCurrentCell(2,0)
        p.hold.setValue(650)
        assert p.events[3]["time_ms"]==1020 and p.events[-1]["time_ms"]==1110
        p.table.setCurrentCell(4,0)
        p.vk.setValue(65)
        assert [e["vk"] for e in p.events[-2:]]==[65,65]
        p.erase.click()
        assert len(p.events)==3
        p.undo.click()
        p.undo.click()
        assert [e["vk"] for e in p.events[-2:]]==[27,27]
        p.table.setCurrentCell(0,0)
        with patch.object(QInputDialog,"getInt",return_value=(20,True)):
            p.add_wait()
        assert p.rows[1][2]=="wait" and p.hold.value()==340
        p.undo.click()
        assert len(p.rows)==5
        target=Path(draft_jslz.card_draft_path_for(node,"test"))
        assert target.is_relative_to(self.root/self.name),target
        def exercise(widget):
            assert widget._recorder.get_event_count()==5
            assert widget._apply_changes_to_draft()
            return 0
        with patch.object(QInputDialog,"getText",return_value=("test",True)), \
             patch.object(script_recording.ScriptRecordingDialog,"exec",new=exercise):
            p.native("settings")
            p.save()
            assert self.shell.page_id()=="editor" and node.params["录制数据名"]=="test"
            assert self.shell.editor.library.parent() is self.shell.editor
            obj=draft_jslz.decode_jslz(target.read_bytes())
            assert obj["events"][2]["x"]==1066 and obj["events"][-1]["time_ms"]==1110
            p=self.shell.open("actions",node=node)
            assert p.rows[1][3][-1]=="966, 690"
            original=target.read_bytes()
            target.write_bytes(original+b"changed")
            try:
                p.save()
                raise AssertionError("outdated draft overwritten")
            except ValueError as e:
                assert "已经更改" in str(e)
            target.write_bytes(original)
            p.cancel()
        self.editor()

    def routes(self):
        from mainapp.zujian import draft_jslz,pathfinder_core
        from mainapp.script_engine.services.pathfinding import PARAM_KIND,CARD_KIND
        from mainapp.xm_control.fusion_routes import TOOL_OBSTACLE,TOOL_POINT,TOOL_ROAD
        from PySide6.QtCore import QPointF
        self.editor()
        node=self.window.scene.add_node("录制",QPointF(1430,280),self.name,initial_params={PARAM_KIND:CARD_KIND})
        self.shell.edit_card(node)
        assert self.shell.page_id()=="editor" and self.shell.editor.inspector.node is node
        self.shell.editor.inspector.controls["workspace"].click()
        assert self.shell.page_id()=="routes"
        p=self.shell.pages.currentWidget()
        terrain=texture(self.atlas,"18-Routes.png",QRect(18,233,590,354))
        path=self.path.parent/"底图.png"
        assert terrain.save(str(path))
        p.load(path)
        e=p.editor
        h,w=e._bgr.shape[:2]
        def pt(x,y):
            return QPointF(x*w,y*h)
        p.layer(TOOL_ROAD)
        e.on_canvas_press(pt(.32,.68))
        for x,y in ((.40,.775),(.51,.81),(.60,.76),(.72,.75),(.82,.80)):
            e.on_canvas_move(pt(x,y))
        e.on_canvas_release(pt(.82,.80))
        p.layer(TOOL_OBSTACLE)
        e.on_canvas_press(pt(.78,.56))
        e.on_canvas_move(pt(.84,.51))
        e.on_canvas_release(pt(.84,.51))
        e._flush()
        assert e._obstacle.any()
        p.layer(TOOL_POINT)
        for name,x,y in (("村口",.40,.775),("石桥",.60,.76),("广场",.82,.80)):
            e.on_canvas_press(pt(x,y))
            e.names[e._points[-1]]=name
        e._add_point(10,10)
        p.revert()
        assert len(e._points)==3
        e._set_start(.32*w,.68*h,"")
        p.mode=TOOL_ROAD
        p.choose(0)
        p.refresh_modes()
        p.sync()
        self.snap(18)
        p.move(0,1)
        assert e.names[e._points[0]]=="石桥"
        p.revert()
        assert e.names[e._points[0]]=="村口"
        e._apply_crop(19,13,w-20,h-14)
        e._flush()
        assert e._obstacle.shape==e._bgr.shape[:2]
        assert e._align["image_xy"]==[.32*w-19,.68*h-13]
        first=e._points[0]
        assert e.names[first]=="村口"
        route_dir=Path(draft_jslz.card_draft_dir_for(node))
        assert route_dir.is_relative_to(self.root/self.name),route_dir
        with patch.object(QInputDialog,"getText",return_value=("路网",True)):
            p.save()
        assert self.shell.page_id()=="editor" and (route_dir/"路网.bmp").is_file()
        rd=pathfinder_core.RecData.load(str(route_dir/"路网.pfz"))
        assert rd.marks[0]["label"]=="村口" and len(rd.marks)==3
        assert node.params["寻路录制路径"]==str(route_dir/"路网.pfz")
        self.shell.edit_card(node)
        assert self.shell.page_id()=="editor" and self.shell.editor.inspector.node is node
        self.shell.editor.inspector.controls["workspace"].click()
        p=self.shell.pages.currentWidget()
        assert p.editor._points[0]==first and p.editor.names[first]=="村口"
        assert p.editor._obstacle.any()
        p.cancel()
        self.editor()

    def yolo(self):
        from mainapp.zujian import yolo_dataset as yd
        from mainapp.zujian import yolo_workbench
        from PySide6.QtWidgets import QMessageBox
        wd=self.root/"yolo-fixture"
        wd.mkdir(exist_ok=True)
        with patch.object(yd,"yolo_root",return_value=str(wd)), \
             patch.object(yolo_workbench.YoloWorkbenchDialog,"probe_kit_async",return_value=None):
            ds=yd.YoloDataset("任务奖励")
            assert ds.save_classes(["领取按钮","奖励弹窗"])
            for i in range(20):
                name=f"img-{i:02d}.jpg"
                assert self.frame.save(ds.image_path(name))
                if i<12:
                    assert ds.write_labels(name,[(0,.523,.695,.246,.15)])
            self.shell.switch(2)
            self.shell.tools.launch("yolo")
            self.check()
            assert self.shell.page_id()=="yolo"
            p=self.shell.pages.currentWidget()
            assert p.workbench.ds.name=="任务奖励" and p.mode==1
            p.go(11)
            self.app.processEvents()
            assert p.progress.value()==60 and len(p.canvas.boxes())==1
            self.snap(19)
            assert len(p.eyes)==1
            previous=p.canvas.boxes()
            p.precise_edit.click()
            viewer=self.shell.pages.currentWidget()
            assert self.shell.page_id()=="pixels" and "JPEG" in viewer.quality
            viewer.picked([301,201,175,71])
            viewer.cancel_button.click()
            assert p.canvas.boxes()==previous and not p.dirty
            p.precise_edit.click()
            viewer=self.shell.pages.currentWidget()
            viewer.picked([301,201,175,71])
            QTest.keyClick(viewer.image,Qt.Key_Right)
            viewer.save.click()
            assert p.canvas.boxes()==[dict(cls=0,x1=302,y1=201,x2=477,y2=272)]
            assert p.dirty and p.save()
            p.eyes[0].click()
            assert p.canvas.hidden=={0}
            p.eyes[0].click()
            p.go(12)
            p.tool(1)
            p.categories.setCurrentRow(1)
            a=p.canvas._img_to_widget(120,100).toPoint()
            b=p.canvas._img_to_widget(330,205).toPoint()
            QTest.mousePress(p.canvas,Qt.LeftButton,pos=a)
            QTest.mouseMove(p.canvas,b)
            QTest.mouseRelease(p.canvas,Qt.LeftButton,pos=b)
            assert p.dirty and len(p.canvas.boxes())==1
            assert p.save() and ds.read_labels(p.names[12])[0][0]==1
            assert p.progress.value()==65
            p.go(13)
            p.background.click()
            assert p.save() and ds.has_label(p.names[13]) and not ds.read_labels(p.names[13])
            p.go(14)
            ds.write_labels(p.names[14],[])
            try:
                p.save()
                raise AssertionError("stale labels overwritten")
            except ValueError as exc:
                assert "已改变" in str(exc)
            p.tabs.controls[0].click()
            self.check()
            assert p.current_page==0 and p.workbench.pages[0].isVisible()
            self.snap("YOLO-Dataset",small=False)
            p.tabs.controls[2].click()
            self.check()
            assert p.mode==2 and p.current_page>=1
            self.snap("YOLO-Training",small=False)
            p.tabs.controls[1].click()
            self.check()
            assert p.mode==1
            self.editor()

    def floating(self):
        from PySide6.QtWidgets import QWidget,QLabel
        from PySide6.QtGui import QPixmap
        from mainapp.zujian import run_manager as rm
        from mainapp.xm_control.fusion_floating import Panel
        self.editor()
        real=CREATE_MANAGER(self.window)
        assert real and isinstance(real.panel,Panel)
        cfg=dict(rm.DEFAULT_CONFIG,宽度=658,行高=72,字体大小=21,圆角=25,不透明度=98,强调色="#4e5eff")
        overlay=self.shell.manager_overlay(cfg)
        bg=QWidget()
        bg.resize(1672,941)
        art=QLabel(bg)
        art.setGeometry(bg.rect())
        art.setScaledContents(True)
        # Keep the translucent overlay as a real top-level. Offscreen Qt cannot capture
        # multiple windows together, so place its Qt-rendered grab over the fixture.
        art.setPixmap(QPixmap.fromImage(self.frame))
        calls=[]
        overlay.on_toggle=lambda s:calls.append(s)
        overlay.on_start_all=lambda:calls.append("run")
        overlay.on_stop_all=lambda:calls.append("stop")
        rows=[dict(name=self.name,state="running",active=True,elapsed=84),
              dict(name="背包整理",state="armed",active=True,elapsed=0),
              dict(name="返回主页",state="idle",active=False,elapsed=0)]
        overlay.set_rows(rows)
        bg.show()
        overlay.show()
        QTest.qWait(110)
        panel=overlay.panel
        assert panel.width()==658 and len(panel.rows)==3 and panel.active_count==1
        view=QLabel(bg)
        view.setGeometry(945-overlay._margin,104-overlay._margin,overlay.width(),overlay.height())
        view.setPixmap(overlay.grab())
        view.show()
        self.snap(20,bg,small=False)
        bg.resize(1280,720)
        art.setGeometry(bg.rect())
        view.move(1280-panel.width()-55-overlay._margin,80-overlay._margin)
        self.snap("20-Floating-small",bg,small=False)
        panel.rows[self.name].start.click()
        panel.all.click()
        panel.stop.click()
        assert calls==[self.name,"run","stop"]
        overlay.set_preview(True,rows)
        panel.all.click()
        panel.stop.click()
        panel.rows[self.name].start.click()
        assert len(calls)==3
        overlay.set_rows(rows[:2])
        overlay.set_preview(False)
        assert len(panel.rows)==2 and panel.active_count==1
        height=panel.height()
        panel.fold.click()
        assert panel.height()<height
        panel.fold.click()
        assert panel.height()==height
        for width in (220,315,475,760):
            overlay.apply_config(dict(cfg,宽度=width,最大高度=365))
            overlay.set_rows([dict(name=f"流程{i}",state="idle") for i in range(12)])
            self.app.processEvents()
            assert panel.width()==width and panel.height()<=365
            assert panel.scroll.verticalScrollBar().maximum()>0
            assert not panel.title.geometry().intersects(panel.pin.geometry())
            overlay.apply_config(dict(cfg,宽度=width,最大高度=140))
            self.app.processEvents()
            assert panel.height()<=140 and panel.scroll.height()>=52
        overlay.set_locked(True)
        assert overlay.is_locked()
        overlay.hide()
        overlay.deleteLater()
        bg.close()
        bg.deleteLater()
        self.check()

    def package(self):
        from mainapp.zujian import app_settings,build_kit,package_builder
        from PySide6.QtWidgets import QMessageBox
        self.editor()
        with patch.object(app_settings,"settings_folder",return_value=str(self.root.parent/"test-settings")), \
             patch.object(app_settings,"update_setting"),patch.object(package_builder,"build_package") as compile_exe:
            self.window.on_pack_to_exe()
            assert self.shell.page_id()=="package"
            p=self.shell.pages.currentWidget()
            self.wait(lambda:p.jobs.future is None)
            if self.name in self.window.script_dirty:
                assert not p.valid and "先保存" in p.checks[0][1].text()
                self.window.act_save.trigger()
                self.wait(lambda:p.jobs.future is None)
            assert p.valid, [v.toolTip() for _,v in p.checks]
            assert not p.start.isEnabled() and not p.dlg.ready
            p.output.setText(str(self.root.parent/"XM"/"输出"))
            p.res.setCurrentText("1920 × 1080")
            p.dpi.setCurrentText("100%")
            with patch.object(build_kit,"check_env",return_value={"ok":True,"detail":"测试用编译环境"}):
                p.dlg.edit_env_path.setText(str(self.root.parent/"kit"))
                p.retry.click()
                self.wait(p.start.isEnabled)
                p.output.setText(r"D:\XM\输出")
                self.shell.notice.hide()
                self.snap(21)
                p.output.setText(str(self.root.parent/"XM"/"输出"))
                assert p.lines[0].text()==self.name+".exe"
                assert p.lines[1].text()==self.name+"_数据"
                p.fold.click()
                assert not p.lines[0].isVisible()
                p.fold.click()
                p.mode.controls[1].click()
                assert p.folder.text()=="输出",p.folder.text()
                p.filename.setText("示例.exe")
                assert p.lines[0].text()=="示例.exe"
                # Stop at the local builder boundary after normal path and workflow checks.
                from mainapp.zujian.package_dialog import PackageExeDialog
                with patch.object(PackageExeDialog,"_start_build",autospec=True) as gate:
                    p.start.click()
                    self.check()
                    gate.assert_called_once_with(p.dlg)
                    assert p.dlg.edit_exe_name.text()=="示例"
                    assert p.dlg.spin_w.value()==1920 and p.dlg.spin_h.value()==1080
                    assert p.dlg.cmb_mode.currentData()=="onefile"
                    p.output.setText(str(self.root))
                    with patch.object(QMessageBox,"warning") as msg:
                        p.start.click()
                        msg.assert_called_once()
                    gate.assert_called_once()
                    compile_exe.assert_not_called()
                seq=p.dlg._env_seq
                p.dlg.edit_env_path.clear()
                p.dlg._on_env_checked({"ok":True,"_seq":seq})
                assert not p.start.isEnabled()
            self.editor()
            self.shell.switch(2)
            self.shell.tools.launch("package")
            assert self.shell.page_id()=="package"
            self.shell.back()
            assert self.shell.page_id()=="tools"
            self.editor()

    def settings(self):
        from mainapp.zujian import app_settings,autostart
        from mainapp.xm_control.fusion_library import Index
        from PySide6.QtWidgets import QMessageBox
        from PySide6.QtGui import QCloseEvent
        self.editor()
        c=self.controls
        c.enabled.setChecked(True)
        c.external.setChecked(False)
        c.visual.setChecked(False)
        self.window.act_settings.trigger()
        self.check()
        assert self.shell.page_id()=="settings"
        p=self.shell.pages.currentWidget()
        assert p.active=="general"
        for tag in ("general","appearance","shortcuts","window","recording","about","mcp"):
            p.buttons[tag].click()
            assert p.active==tag
            if tag!="mcp" and self.output:
                self.snap("Settings-"+tag,small=False)
        self.snap(22)
        point=p.fold.mapTo(self.window,QPoint(0,0))
        p.fold.click()
        self.wait(lambda:p.aside.width()==52)
        assert all(b.isVisible() for b in p.buttons.values()) and p.fold.mapTo(self.window,QPoint(0,0))==point
        assert p.rect().contains(p.panel.geometry())
        p.fold.click()
        self.wait(lambda:p.aside.width()==230)
        self.check()
        assert p.live["enabled"].isChecked() and not p.live["external"].isChecked()
        assert c.status()["workspace"]["module"]=="settings"
        p.live["visual"].click()
        assert c.visual.isChecked() and not c.external.isChecked()
        c.vision.targets.item={"hwnd":110,"pid":123,"title":"预览"}
        c.vision.targets.target_id="test"
        c._refresh()
        p.refresh_live()
        assert p.live["grant"].isVisible()
        p.live["grant"].click()
        assert c.recordings.target_id=="test"
        p.release.click()
        assert not c.vision.targets.item and not c.recordings.grant.isChecked()
        p.live["external"].click()
        assert c.external.isChecked()
        p.live["enabled"].click()
        assert not c.enabled.isChecked() and not c.visual.isChecked() and not c.external.isChecked()
        assert not p.live["external"].isEnabled() and not p.live["visual"].isEnabled()
        p.live["enabled"].click()
        assert c.enabled.isChecked() and not c.visual.isChecked()
        p.search.setText("mCp")
        assert p.buttons["general"].isHidden() and p.buttons["mcp"].isVisible()
        p.search.setText("不存在项")
        assert p.empty.isVisible() and not p.pages.isVisible()
        p.search.setText("低细节")
        assert p.active=="appearance"
        p.search.clear()
        dots=self.window.view.fusion_dots
        p.fields["点阵背景"].click()
        assert p.changes=={"点阵背景"}
        with patch.object(self.window,"_ask_close_action",return_value="exit"), \
             patch.object(QMessageBox,"question",return_value=QMessageBox.Cancel):
            ev=QCloseEvent()
            self.window.closeEvent(ev)
            assert not ev.isAccepted() and self.shell.page_id()=="settings"
            assert not self.shell.switch(2)
        p.apply_btn.click()
        assert self.window.view.fusion_dots!=dots and Index(c).dots!=dots
        self.shell.set_dots(dots)
        p.select("general")
        key="运行前自动保存"
        old=p.fields[key].isChecked()
        p.fields[key].click()
        p.revert_button.click()
        assert p.fields[key].isChecked()==old and not p.changes
        p.fields[key].click()
        with patch.object(autostart,"is_enabled",return_value=app_settings.load_settings()["开机自启"]), \
             patch.object(autostart,"set_enabled") as register,patch.object(self.window,"_apply_master_hotkeys"):
            p.apply_btn.click()
            self.check()
            register.assert_not_called()
            assert app_settings.load_settings()[key]!=old and not p.changes
            p.fields[key].click()
            p.apply_btn.click()
            assert app_settings.load_settings()[key]==old
        p.select("shortcuts")
        p.hotkeys["热键停止"].set_hotkey_text(p.hotkeys["热键运行"].hotkey_text() or "F3")
        p.edited("热键停止")
        if not p.hotkeys["热键运行"].hotkey_text():
            p.hotkeys["热键运行"].set_hotkey_text("F3")
            p.edited("热键运行")
        assert p.conflicts and not p.apply_btn.isEnabled()
        p.revert_button.click()
        assert not p.changes
        self.shell.navigate("mcp")
        assert p.active=="mcp" and len(self.shell.stack)==1
        self.shell.back()
        self.shell.switch(2)
        self.shell.tools.launch("mcp")
        assert self.shell.pages.currentWidget().active=="mcp"
        self.shell.back()
        assert self.shell.page_id()=="tools"
        self.editor()

    def inline(self):
        from PySide6.QtCore import QPointF
        from PySide6.QtWidgets import QPushButton
        from mainapp import ui
        from mainapp.xm_control.frames import Frame
        from mainapp.xm_control.fusion_capture import Source,set_default
        from mainapp.script_engine import capture_profile as profiles
        self.editor()
        s,w=self.shell,self.window
        w.on_save()
        name="内联编辑验证"
        graph=sample_graph(self.path,name)
        graph.setdefault("settings",{}).setdefault("contract",{})["results"]=["无奖励","完成"]
        self.create(name,graph)
        self.controls.canvas.open(name)
        QTest.qWait(100)
        scene=w.scene
        nodes={n.spec.name:n for n in scene.nodes.values()}
        fixtures={"组合":{"成员":["OCR","颜色"],"成员设置":[{"识别文本":"甲"},{"颜色":"#334455","坐标":"4,5"}]},
                  "顺序":{"成员":["延迟","键盘"],"成员设置":[{"时长":7},{"按键":"A"}]},
                  "颜色":{"坐标":"343,235","颜色":"#AABBCC"},"OCR":{"识别文本":"确认"},
                  "系统":{"操作类型":"构建计时器","计时时长":2},
                  "稳定":{"region":[3,4,110,50]},"键盘":{"按键":"F","延迟ms":"4"},
                  "变化":{"侦测类型":"文字","目标状态":"新状态","基础条件":{"识别文本":"甲"},"目标条件":{"识别文本":"乙"}}}
        for i,kind in enumerate(ui.NODE_SPECS):
            if kind not in nodes:
                nodes[kind]=scene.add_node(kind,QPointF(240*i,800),name,initial_params=fixtures.get(kind,{}))
        p=s.editor.inspector
        def select_card(kind):
            n=nodes[kind]
            w.view._open_node_editor(n.node_id)
            self.app.processEvents()
            self.check()
            assert s.page_id()=="editor" and p.node is n and p.card_type==kind
            assert not QApplication.activeModalWidget()
            return n
        def exercise(key,fn):
            n=p.node
            before=deepcopy(n.params)
            ctrl=p.controls[key]
            fn(ctrl)
            self.app.processEvents()
            self.check()
            assert s.page_id()=="editor" and n.params!=before,(n.spec.name,key,before,n.params)
            after=deepcopy(n.params)
            s.edit(False)
            assert n.params==before,(key,n.params,before)
            s.edit(True)
            assert n.params==after
            s.edit(False)
            assert n.params==before

        changes={"延迟":"延迟模式","中转":"传入参数类型","键盘":"按键类型","鼠标":"执行方式",
                 "图片":"识别引擎","OCR":"操作模式","颜色":"取色模式","系统":"操作类型","变化":"侦测类型",
                 "启停":"启停控制","录制":"录制类型","组合":"operator","稳定":"mode","进度":"operation","场景":"on_no_match"}
        with patch.object(w.view,"_open_native_node_editor",side_effect=AssertionError("unexpected dialog")) as native:
            for kind in ui.NODE_SPECS:
                n=select_card(kind)
                before=deepcopy(n.params)
                if "高级设置" in p.sections:
                    p.advanced.click()
                    assert p.sections["高级设置"].expanded
                    assert s.page_id()=="editor" and n.params==before
                if kind=="OCR":
                    text_field=p.controls["识别文本"]
                    old=text_field.text()
                    text_field.setText("待应用的草稿")
                    status=s.status()
                    assert status["pending_edits"] and "待应用的草稿" not in str(status)
                    text_field.setText(old)
                    assert not s.status()["pending_edits"] and n.params==before
                if kind=="变化":
                    assert p.controls["确认帧数"].value()==n.params.get("确认帧数",3)
                if kind in changes:
                    exercise(changes[kind],lambda control:control.setCurrentIndex((control.currentIndex()+1)%control.count()))
                elif kind=="调用":
                    exercise("retries",lambda control:control.setValue(2))
                elif kind=="返回":
                    control=p.controls["result"]
                    if hasattr(control,"currentIndex"):
                        assert control.count()>=2,(scene.workflow_settings,control.currentText())
                        exercise("result",lambda field:field.setCurrentIndex((field.currentIndex()+1)%field.count()))
                    else:
                        exercise("result",lambda field:(field.setText("完成"),s.verify_editor()))
                    signature=scene.workflow_settings.pop("contract",None)
                    p.render()
                    exercise("result",lambda field:(field.setText("未声明"),s.verify_editor()))
                    if signature:
                        scene.workflow_settings["contract"]=signature
                    p.render()
                if kind in ("组合","顺序"):
                    w.view._open_member_editor(n.node_id,0)
                    self.check()
                    assert p.member==0 and p.card_type==n.params["成员"][0]
                    key="识别文本" if kind=="组合" else "时长"
                    exercise(key,(lambda control:(control.setText("新内容"),s.verify_editor())) if kind=="组合"
                             else (lambda control:control.setValue(17)))
                    p.show_member(None)
                    assert p.card_type==kind
                    if kind=="顺序":
                        start=dict(nodes["OCR"].outputs)["参数"]
                        end=dict(n.inputs)["#1 参数"]
                        scene.start_connection(start)
                        assert scene.finish_connection(end),getattr(scene,"_last_connection_reason","")
                        edge=end.edges[-1]
                        p.controls["成员0.1"].click()
                        self.check()
                        assert edge.end_port.name=="#2 参数" and n.params["成员"][1]=="延迟"
                        moved=deepcopy(n.params)
                        p.controls["成员1.0"].click()
                        assert n.params==moved and edge.end_port.name=="#2 参数"
                        s.edit(False)
                        assert n.params==before and edge.end_port.name=="#1 参数"
                        s.edit(True)
                        assert n.params==moved and edge.end_port.name=="#2 参数"
                        s.edit(False)
                assert n.params==before,(kind,n.params,before)
                if kind in ("图片","OCR","颜色","键盘","稳定"):
                    self.snap("Inline-"+kind,small=kind in ("图片","颜色"))
                    for control in p.findChildren(QPushButton):
                        if control.isVisibleTo(p):
                            assert control.x()+control.width()<=control.parentWidget().width()+1,(kind,control.text())
            # Legacy graphs may omit member settings. Opening and closing an
            # untouched member must leave both the graph and undo stack alone.
            n=select_card("顺序")
            original=n.params.pop("成员设置",None)
            p.display(n,p.kind_title,p.glyph)
            missing=deepcopy(n.params)
            p.show_member(0)
            assert p.member==0 and n.params==missing
            exercise("时长",lambda control:control.setValue(31))
            p.show_member(None)
            assert n.params==missing
            if original is not None:
                n.params["成员设置"]=original
            native.assert_not_called()
        source=Source(dict(hwnd=80,pid=44,title="合成窗口",class_name="Demo",process_path="sample.exe"),
                      [783,357],96,region=(254,58,314,238))
        frame=Frame(self.frame.convertToFormat(QImage.Format_RGBA8888),[0,0,783,357],"合成数据")
        set_default(s,source.native())
        with patch.object(Source,"grab",return_value=frame) as grab,patch.object(Source,"validate",return_value={"client_rect":[120,40,783,357]}):
            def pick(key,value,cancel=False):
                p.controls[key+".pick"].click()
                lab=s.pages.currentWidget()
                assert s.page_id()=="pixels",key
                self.wait(lambda:lab.frame is not None and lab.work.future is None)
                assert lab.frame is frame
                if len(value)==2:
                    lab.point(value)
                else:
                    lab.picked(value)
                (lab.cancel_button if cancel else lab.save).click()
                self.wait(lambda:p.isVisible())
                self.check()
            n=select_card("鼠标")
            if n.params.get("使用传入参数"):
                p.controls["使用传入参数"].click()
            old=deepcopy(n.params)
            pick("移动坐标",(423,287),cancel=True)
            assert n.params==old
            pick("移动坐标",(423,287))
            assert n.params["移动坐标"]=="423,287" and n.params["窗口来源"]=="工作流"
            n=select_card("稳定")
            pick("region",[300,100,192,110])
            pick("ignore",[310,105,40,18])
            assert n.params["region"]==[300,100,192,110] and n.params["ignore"]==[[310,105,40,18]]
            assert n.params["目标窗口"]["xm_capture"]["region"]==list(source.region)
            n=select_card("变化")
            pick("识别范围",[320,80,128,54])
            pick("批量截图范围",[304,110,147,73])
            assert n.params["识别范围"]=="320,80,128,54" and n.params["批量截图范围"]=="304,110,147,73"
            n=select_card("录制")
            from mainapp.script_engine.services.pathfinding import PARAM_KIND,CARD_KIND
            p.controls[PARAM_KIND].setCurrentText(CARD_KIND)
            pick("寻路录制配置.offset",[300,108,65,62])
            cfg=n.params["寻路录制配置"]
            assert cfg["offset"]==[300,108,65,62] and cfg["rect"]==dict(x=420,y=148,w=65,h=62)
            print("PASS original client coordinates, wait masks, tracking, navigation and cancellation")
            n=select_card("图片")
            p.controls["范围来源"].setCurrentIndex(0)
            assert "识别范围" not in n.params and profiles.scope("图片",n.params)=="跟随捕获"
            previous=deepcopy(n.params)
            lab=p.visual.request("template")
            self.wait(lambda:lab.work.future is None)
            assert lab.action_mode=="template" and not lab.dock.isVisible()
            lab.picked([315,215,198,64])
            assert n.params==previous and lab.crops
            lab.save.click()
            self.wait(lambda:p.isVisible() and n.params!=previous)
            p.test.click()
            self.wait(lambda:p.work.future is None,15000)
            assert p.result and p.result["hit_rect"]==[315,215,198,64],p.visual.feedback.text()
            assert p.result["point"]==[414,247] and not p.result["external_actions_executed"]
            assert p.visual.view.origin==(254,58)
            self.snap("Inline-result")
            count=grab.call_count
            p.test.click()
            self.wait(lambda:p.work.future is None)
            assert grab.call_count==count+1 and p.result["matched"]
            n=select_card("颜色")
            lab=p.visual.request("point")
            self.wait(lambda:lab.work.future is None)
            lab.point((343,235))
            lab.save.click()
            self.wait(lambda:p.isVisible())
            assert n.params["坐标"]=="343,235" and n.params["颜色"]==frame.rgb(343,235)
            p.test.click()
            self.wait(lambda:p.work.future is None)
            assert p.result["matched"] and p.result["point"]==[343,235]
            n=select_card("组合")
            old=deepcopy(n.params)
            p.show_member(1)
            assert p.more.isVisible()
            lab=p.visual.request("point")
            self.wait(lambda:lab.work.future is None)
            lab.point((343,235))
            lab.save.click()
            self.wait(lambda:p.isVisible())
            assert n.params["成员设置"][1]["坐标"]=="343,235" and n.params["成员设置"][0]==old["成员设置"][0]
            s.bar.undo.click()
            assert n.params==old
            n=select_card("OCR")
            p.controls["识别文本"].setText("确认新值")
            w.act_save.trigger()
            assert n.params["识别文本"]=="确认新值"
            p.controls["识别文本"].setText("换卡保留")
            select_card("进度")
            assert n.params["识别文本"]=="换卡保留"
        w.on_save()
        self.controls.canvas.open(self.name)
        self.editor()
        print("PASS 18 inline cards, embedded members, immediate comparison, save, undo and redo",flush=True)

    def auxiliary(self):
        """Show real secondary forms with capture, driver and device entry points stubbed."""
        from contextlib import ExitStack
        from PySide6.QtCore import QPointF
        from PySide6.QtWidgets import QDialogButtonBox,QComboBox,QMessageBox
        from mainapp import ui
        from mainapp.zujian import (change_recognition,color_recognition,data_relay,delay_interval,
            image_recognition,keyboard_actions,mouse_actions,ocr_recognition,script_recording,
            start_stop_module,system_actions,timer_overlay,card_hotkeys,hardware_detect,dialog_behavior)
        from mainapp.zujian.stability import StabilityDialog
        from mainapp.zujian.scenes import SceneDialog
        from mainapp.zujian.calls import CallDialog,ReturnDialog,ProgressDialog
        from mainapp.xm_control.targets import Targets
        self.editor()
        classes={"调用":CallDialog,"返回":ReturnDialog,"进度":ProgressDialog,"场景":SceneDialog,
                 "稳定":StabilityDialog,"启停":start_stop_module.StartStopModuleSettingsDialog,
                 "中转":data_relay.DataRelaySettingsDialog,"图片":image_recognition.ImageRecognitionSettingsDialog,
                 "OCR":ocr_recognition.OcrRecognitionSettingsDialog,"颜色":color_recognition.ColorRecognitionSettingsDialog,
                 "变化":change_recognition.ChangeRecognitionSettingsDialog,"键盘":keyboard_actions.KeyboardActionsSettingsDialog,
                 "鼠标":mouse_actions.MouseActionsSettingsDialog,"延迟":delay_interval.DelayIntervalSettingsDialog,
                 "录制":script_recording.ScriptRecordingDialog,"系统":system_actions.SystemActionsSettingsDialog,
                 "组合":ui.CompositeNodeSettingsDialog,"顺序":ui.CompositeNodeSettingsDialog}
        assert set(classes)==set(ui.NODE_SPECS)
        assert set(classes)<=self.shell.editor.library.cards.keys(),set(classes)-self.shell.editor.library.cards.keys()
        with ExitStack() as stack:
            for cls,method in ((card_hotkeys,"bind_card_hotkeys"),
                               (classes["OCR"],"_schedule_ocr_warmup"),
                               (classes["图片"],"_refresh_yolo_models"),
                               (classes["变化"],"_refresh_yolo_models"),
                               (classes["系统"],"_load_installed_programs"),
                               (script_recording._x078c,"install"),
                               (script_recording._x078c,"uninstall"),
                               (timer_overlay.TimerBuilderWindow,"show"),
                               (timer_overlay.TimerBuilderWindow,"raise_"),
                               (dialog_behavior,"_trigger_global_save")):
                stack.enter_context(patch.object(cls,method,return_value=None))
            stack.enter_context(patch.object(timer_overlay,"_ctypes",None))
            stack.enter_context(patch.object(hardware_detect,"detect_monitor_refresh_hz",return_value=(60,"fixture")))
            stack.enter_context(patch.object(Targets,"list_windows",return_value={"windows":[]}))
            sample="表单与旧图检查"
            self.window.on_save()
            self.create(sample,sample_graph(self.path,sample))
            self.controls.canvas.open(sample)
            QTest.qWait(120)
            scene=self.window.scene
            nodes={n.spec.name:n for n in scene.nodes.values()}
            for i,kind in enumerate(classes):
                if kind not in nodes:
                    item=scene.add_node(kind,QPointF((i%5)*550,840+(i//5)*540),sample)
                    assert item,kind
                    nodes[kind]=item
            self.shell.editor.fit()
            QTest.qWait(110)
            self.check()
            self.shell.notice.hide()
            self.snap("Card-collection",small=False)
            for kind,cls in classes.items():
                node=nodes[kind]
                scene.clearSelection()
                node.setSelected(True)
                self.shell.refresh()
                assert self.shell.editor.inspector.node is node
                if kind=="延迟":
                    inspector=self.shell.editor.inspector
                    before=deepcopy(node.params)
                    self.snap("Delay-inspector",small=False)
                    inspector.debug.click()
                    assert node.params["调试断点"]
                    self.shell.edit(False)
                    assert node.params==before
                    inspector.expand.click()
                    assert self.shell.page_id()=="detail"
                    self.snap("Delay-detail",small=False)
                    assert list(self.shell.pages.currentWidget().graph.boxes)==[node.node_id]
                    self.shell.back()
                if kind=="录制":
                    dlg=cls(parent=self.window,main_window=self.window)
                    dlg.set_node_item(node)
                else:
                    dlg=cls(parent=self.window,node_item=node)
                dlg.show()
                QTest.qWait(65)
                self.check()
                assert dlg.isVisible() and dlg.property("xmAux") and "/* xm-aux */" in dlg.styleSheet(),kind
                if hasattr(dlg,"_xm_scroll"):
                    scroll=dlg._xm_scroll
                    assert scroll.widget() and dlg.layout().count()==1
                    scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
                    self.app.processEvents()
                assert not dlg.grab().isNull()
                dialog_behavior.mark_clean(dlg)
                dlg.hide()
                dlg.deleteLater()
                self.app.processEvents()
                print("PASS native",kind,flush=True)
            self.controls.recordings.show()
            panel=self.controls.recordings.get_panel()
            QTest.qWait(100)
            self.check()
            assert panel.property("xmAux")
            self.snap("Recording-settings",panel,small=False)
            panel.lossless.click()
            panel.region.setText("0,0,2560,1440")
            assert not panel.quality.isEnabled() and "GiB" in panel.size_note.text()
            panel.lossless.click()
            assert panel.quality.isEnabled()
            panel.region.clear()
            panel.hide()
            self.window.on_save()
            self.controls.canvas.open(self.name)
            self.editor()
    def ports(self):
        from PySide6.QtCore import QPointF
        from mainapp.qml_canvas.fusion_graph import wire_label
        self.editor()
        w,s,v=self.window,self.window.scene,self.window.view
        w.on_save()
        name="端口验证"
        self.create(name,sample_graph(self.path,name))
        self.controls.canvas.open(name)
        self.editor()
        for i,node in enumerate(s.nodes.values()):
            node.setPos(-3000+i*220,400)
        def add(kind,x,y,params,title):
            n=s.add_node(kind,v.mapToScene(QPointF(x,y)),name,initial_params=params)
            n._display_name=title
            return n
        def pin(port):
            return v.mapFromScene(port.scenePos()).toPoint()
        def tap(n):
            pos=v.mapFromScene(n.scenePos()+QPointF(78,-32)).toPoint()
            QTest.mouseClick(v,Qt.LeftButton,pos=pos)
            QTest.qWait(155)
            self.check()
            return v.port_panels.active.get(n.node_id)
        def link(a,out,b):
            s.start_connection(dict(a.outputs)[out])
            assert s.finish_connection(dict(b.inputs)["入口"])
        labels=["任务背景","任务标题","领取按钮","剩余次数","奖励图标","领取状态"]
        group=add("组合",690,603,{"成员":["图片","OCR"]*3,"成员显示":labels,"成员设置":[{} for _ in labels]},"组合识别")
        mouse=add("鼠标",1080,390,{},"点击领取")
        start=add("启停",361,603,{},"开始")
        end=add("返回",1080,666,{},"结束流程")
        link(start,"启动",group)
        link(group,"正则",mouse)
        link(group,"负则",end)
        v._do_full_refresh()
        QTest.qWait(180)
        point=group.pos()
        original=s.serialize()
        panel=tap(group)
        assert len(panel.pins)==11 and s.serialize()==original
        output=dict(group.outputs)["#3 参数"]
        dest=dict(mouse.inputs)["参数"]
        a=panel.locations[output].toPoint()
        q=pin(dest)-panel.pos()
        QTest.mousePress(panel,Qt.LeftButton,pos=a)
        QTest.mouseMove(panel,q,16)
        assert v._connect_snap_port is dest
        QTest.mouseRelease(panel,Qt.LeftButton,pos=q)
        QTest.qWait(190)
        QTest.mouseMove(panel,a)
        assert output.edges and output.edges[0].end_port is dest
        if self.output:
            QTest.qWait(2600)  # Let the preceding workflow's save toast fade before a documentation shot.
        self.snap("Ports-open",small=False)
        assert tap(group) is None and group.pos()==point
        assert wire_label(output.edges[0])=="#3 领取按钮"
        self.snap("Ports-closed",small=False)
        group.setPos(-2260,0)
        names=["识别项目"+str(i+1) for i in range(31)]+["最终奖励"]
        n=add("组合",690,603,{"成员":["OCR"]*32,"成员显示":names,"成员设置":[{} for _ in names]},"多条件")
        image=add("图片",343,465,{},"任务标题")
        v._do_full_refresh()
        QTest.qWait(110)
        assert n.boundingRect()==mouse.boundingRect()
        panel=tap(n)
        assert panel.scroll.maximum()>0 and len(panel.pins)==66
        panel.search.setText("最终奖励")
        assert len(panel.filtered)==1
        panel.search.clear()
        panel.scroll.setValue(panel.scroll.maximum())
        panel.search.setText("#32")
        assert len(panel.filtered)==1 and panel.filtered[0][0].row==31
        QTest.mouseClick(v,Qt.LeftButton,pos=QPoint(420,40))
        assert not v.port_panels.active
        src=dict(image.outputs)["参数"]
        QTest.mouseMove(v,v.mapFromScene(image.scenePos()+QPointF(110,45)).toPoint())
        QTest.qWait(60)
        QTest.mouseMove(v,pin(src))
        QTest.mousePress(v,Qt.LeftButton,pos=pin(src))
        QTest.mouseMove(v,v.mapFromScene(n.scenePos()+QPointF(50,53)).toPoint(),20)
        QTest.qWait(120)
        panel=v.port_panels.active[n.node_id]
        assert panel.automatic and len(panel.allowed)==32
        panel.scroll.setValue(panel.scroll.maximum())
        target=dict(n.inputs)["#32 参数"]
        pt=panel.pos()+panel.locations[target].toPoint()
        QTest.mouseMove(v,pt,20)
        assert v._connect_snap_port is target
        self.snap("Ports-32",small=False)
        QTest.mouseRelease(v,Qt.LeftButton,pos=pt)
        QTest.qWait(130)
        assert not v.port_panels.active and target.edges and target.edges[-1].start_port is src
        assert wire_label(target.edges[-1])=="#32 最终奖励"
        n.setPos(-2260,750)
        seq=add("顺序",590,440,{"成员":["鼠标","延迟","键盘"],"成员显示":["点开","等动画","提交"],
                                "成员设置":[{},{},{}]},"顺序")
        v._do_full_refresh()
        panel=tap(seq)
        pins=[p for p in panel.pins if p.row==0]
        assert len(pins)==2 and panel.locations[pins[0].port]!=panel.locations[pins[1].port]
        QTest.mouseDClick(panel,Qt.LeftButton,pos=QPoint(180,round(panel.locations[pins[0].port].y())))
        QTest.qWait(150)
        inspector=self.shell.editor.inspector
        assert inspector.member==0 and not v.port_panels.active
        inspector.show_member(None)
        seq.setPos(-2000,0)
        scene=add("场景",590,440,{"candidates":[dict(branch_id=f"b_{i}",label=f"场景{i}",scene_id=f"s{i}")
                                                for i in range(7)]},"多分支")
        v._do_full_refresh()
        other=tap(scene)
        assert scene._fusion_visual["branchCount"]==7
        assert {p.port.name for p in other.pins}>={"场景·b_0","场景·b_6","未知画面","采集失败","循环"}
        QTest.keyClick(other,Qt.Key_Escape)
        assert not v.port_panels.active

        # At minimum window size the inspector and library leave just one panel's
        # width. Even an automatically opened panel must leave the main input free.
        saved=w.size()
        w.resize(960,510)
        QTest.qWait(150)
        for i,node in enumerate(s.nodes.values()):
            node.setPos(-3000+i*220,400)
        v._apply_zoom_at(.40/v._zoom,425,195)
        compact=add("组合",425,195,{"成员":["OCR"]*32,"成员显示":names,"成员设置":[{} for _ in names]},"紧凑组合")
        sender=add("鼠标",300,195,{},"流程来源")
        v._do_full_refresh()
        QTest.qWait(150)
        entry=dict(compact.inputs)["入口"]
        output=dict(sender.outputs)["出口"]
        btn=v.mapFromScene(compact.scenePos()+QPointF(78,-32)).toPoint()
        panel=tap(compact)
        assert panel and not panel.geometry().contains(btn)
        assert not panel.geometry().contains(pin(entry))
        assert not panel.geometry().intersects(self.shell.editor.palette.geometry())
        panel.search.setText("#32")
        assert dict(compact.inputs)["#32 参数"] in panel.locations
        assert tap(compact) is None
        QTest.mouseMove(v,v.mapFromScene(sender.scenePos()+QPointF(95,54)).toPoint())
        QTest.qWait(40)
        QTest.mouseMove(v,pin(output))
        QTest.mousePress(v,Qt.LeftButton,pos=pin(output))
        QTest.mouseMove(v,v.mapFromScene(compact.scenePos()+QPointF(90,54)).toPoint(),20)
        assert compact.node_id in v.port_panels.active
        QTest.mouseMove(v,pin(entry),20)
        assert v._connect_snap_port is entry
        QTest.mouseRelease(v,Qt.LeftButton,pos=pin(entry))
        QTest.qWait(80)
        assert entry.edges and entry.edges[-1].start_port is output
        v._apply_zoom_at(.24/v._zoom,425,195)
        QTest.qWait(90)
        for y in (54,0,-5,-18,-32):
            QTest.mouseMove(v,v.mapFromScene(compact.scenePos()+QPointF(78,y)).toPoint(),15)
            QTest.qWait(25)
        assert tap(compact)
        assert tap(compact) is None
        w.resize(saved)
        print("PASS folded wires, 32-member filtering, live drag in both directions, sequence and scene panels, compact flow and low zoom")


def run(atlas=None,output=None,only=()):
    app = QApplication([])
    for face in ("msyh.ttc","msyhbd.ttc","arial.ttf","arialbd.ttf","seguisym.ttf"):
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
            cases=["library","properties","vision","pixels","capture","binding_disk","scenes","calls","collapse","navigation","debug","performance","policy","incidents","history","demo","actions","routes","yolo","floating","package","settings","inline","auxiliary","ports"]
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
