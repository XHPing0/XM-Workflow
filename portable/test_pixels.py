"""Real Qt pixel picking and lossless source tests. --live uses our off-desktop synthetic HWND only."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

BASE=Path(__file__).resolve().parents[1]
BUNDLED=os.environ.get("XM_UI_TEST_INSTALLED")=="1"
LIVE="--live" in sys.argv
if BUNDLED:
    runtime=Path(sys.executable).resolve().parent
    sys.path.insert(0,str(runtime))
else:
    sys.path.insert(0,str(BASE/"XM源码"))
sys.path.append(str(BASE))
if LIVE:
    from xm_mcp.target_fixture import Sample
else:
    os.environ["QT_QPA_PLATFORM"]="offscreen"
from PySide6.QtCore import Qt,QPoint,QPointF
from PySide6.QtGui import QImage,QColor,QWheelEvent
from PySide6.QtTest import QSignalSpy,QTest
from PySide6.QtWidgets import QApplication
import numpy as np
from mainapp.xm_control import frames,recorder,probe,history
from mainapp.xm_control.fusion_pixels import PixelView
from mainapp.xm_control.fusion_style import score_text
from mainapp.script_engine import color_match
from mainapp.script_engine.services import recognition as native


def rgb(img):
    t=img.convertToFormat(QImage.Format_RGBA8888)
    return np.frombuffer(t.constBits(),np.uint8).reshape(t.height(),t.width(),4)[:,:,:3].copy()


def surface(w,h):
    yy,xx=np.ogrid[:h,:w]
    data=np.empty((h,w,4),np.uint8)
    data[:,:,0]=(xx*7+yy*9)%256
    data[:,:,1]=((xx^yy)&1)*255
    data[:,:,2]=(xx//5+yy*3)%256
    data[:,:,3]=255
    x,y=w-323,h-183
    data[y:y+75,x:x+113,:3]=np.random.default_rng(2560).integers(0,256,(75,113,3),dtype=np.uint8)
    return QImage(data.data,w,h,w*4,QImage.Format_RGB32).copy()


def check_navigation(c):
    pos=QPoint(800,540)
    def wheel(angle,pixels=0):
        event=QWheelEvent(QPointF(pos),QPointF(c.mapToGlobal(pos)),QPoint(0,pixels),QPoint(0,angle),
                          Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False)
        QApplication.sendEvent(c,event)

    region=c.region
    pixel=c.local(QPointF(pos))
    initial=c.ratio()
    wheel(120)
    assert abs(c.ratio()/initial-1.05)<1e-8 and c.local(QPointF(pos))==pixel
    wheel(-120)
    assert abs(c.ratio()-initial)<1e-8
    for _ in range(8):
        wheel(15)
    assert abs(c.ratio()/initial-1.05)<1e-8
    wheel(-120)
    wheel(0,6)
    assert 1<c.ratio()/initial<1.01
    wheel(0,-6)
    assert c.local(QPointF(pos))==pixel and c.region==region

    edits=QSignalSpy(c.editing)
    offset=QPoint(-65,32)
    for mode in ("area","template","point","color","view"):
        c.set_mode(mode,region,pixel if mode in ("point","color") else ())
        before=(c.region,c.point,c.grip,c.zoom)
        start=c.target().topLeft()
        QTest.mousePress(c,Qt.RightButton,pos=pos)
        assert c.cursor().shape()==Qt.ClosedHandCursor
        QTest.mouseMove(c,pos+offset)
        wheel(120)
        QTest.mouseRelease(c,Qt.RightButton,pos=pos+offset)
        assert (c.target().topLeft()-start-QPointF(offset)).manhattanLength()<1e-6
        assert c.local(QPointF(pos+offset))==pixel
        assert edits.count()==0 and (c.region,c.point,c.grip,c.zoom)==before
        c.change_zoom(0)
    c.set_mode("area",region)
    QTest.mousePress(c,Qt.RightButton,pos=pos)
    QTest.mouseMove(c,pos+offset)
    assert not c.pan.isNull()
    QTest.keyClick(c,Qt.Key_Escape)
    QTest.mouseRelease(c,Qt.RightButton,pos=pos+offset)
    assert c.pan.isNull() and c.region==region

    size=c.size()
    c.resize(320,180)
    c.change_zoom(c.minimum_zoom())
    low=c.zoom
    c.resize(size)
    wheel(-120)
    assert c.zoom==low
    wheel(120)
    assert abs(c.zoom/low-1.05)<1e-8
    c.change_zoom(0)


def check_gestures(app):
    c=PixelView(None)
    f=frames.Frame(surface(2560,1440),[0,0,2560,1440],"手势")
    c.resize(1280,720)
    c.show_frame(f,f.rect)
    c.show()
    c.setFocus()
    app.processEvents()
    c.set_mode("area",(960,880,640,200))
    check_navigation(c)
    QTest.mouseClick(c,Qt.LeftButton,pos=QPoint(800,540))
    assert c.grip=="se"
    QTest.keyClick(c,Qt.Key_Left)
    assert c.region==(960,880,639,200)
    QTest.mouseClick(c,Qt.LeftButton,pos=QPoint(480,440))
    QTest.keyClick(c,Qt.Key_Left)
    QTest.keyClick(c,Qt.Key_Up,Qt.ShiftModifier)
    assert c.region==(959,870,640,210)
    for grip,pt in c.handles():
        assert c.hit(pt)==grip
    QTest.keyClick(c,Qt.Key_Control)
    assert c.ratio()>.5
    QTest.keyClick(c,Qt.Key_Alt)
    assert abs(c.ratio()-.5)<1e-5
    before=c.zoom
    QTest.keyClick(c,Qt.Key_A,Qt.ControlModifier)
    assert c.zoom==before
    for _ in range(23):
        QTest.keyClick(c,Qt.Key_Control)
    assert c.zoom==32
    QTest.keyClick(c,Qt.Key_Right)
    assert c.region==(960,870,639,210)
    assert not c.grab().isNull()
    c.change_zoom(0)
    c.set_mode("point")
    QTest.mouseClick(c,Qt.LeftButton,pos=QPoint(500,500))
    assert c.point==(1000,1000)
    QTest.keyClick(c,Qt.Key_Right)
    assert c.point==(1001,1000)
    c.show_frame(f,(652,201,568,352),reset=True)
    c.set_mode("area",(657,210,145,75))
    assert c.local(c.display_rect(c.region).center())==(729,247)
    original=c.region
    QTest.mousePress(c,Qt.LeftButton,pos=QPoint(600,340))
    QTest.mouseMove(c,QPoint(775,390))
    QTest.keyClick(c,Qt.Key_Escape)
    QTest.mouseRelease(c,Qt.LeftButton,pos=QPoint(775,390))
    assert c.region==original and c.drag is None
    c.change_zoom(1.)
    assert abs(c.ratio()*c.devicePixelRatioF()-1)<1e-6
    assert c.local(c.display_rect((1219,552,1,1)).center())==(1219,552)
    c.close()
    print("PASS zoom, arrow nudges, all grips, boundaries, shortcut isolation and rollback at",c.devicePixelRatioF())


def check_source(frame,expected,root,large):
    w,h=frame.image.size().toTuple()
    assert np.array_equal(rgb(frame.image),expected)
    x,y=w-323,h-183
    region=[x,y,113,75]
    v=PixelView(None)
    v.resize(800,460)
    v.show_frame(frame,frame.rect)
    v.set_mode("area",region)
    for zoom in (1,1.5,8,32):
        v.change_zoom(zoom)
        assert not v.grab().isNull()
    assert np.array_equal(rgb(frame.image),expected)
    for r in ([0,0,w,h],[w-3,h-3,3,3],region):
        a,b,rw,rh=r
        desc,raw=frames.crop_template(frame,r,"测试",100)
        sample=frames.save_template(root,desc,raw)["template"]
        path=Path(sample["saved_path"])
        assert raw.startswith(b"\x89PNG") and path.read_bytes()==raw
        want=expected[b:b+rh,a:a+rw]
        assert np.array_equal(want,rgb(QImage(str(path))))
        assert np.array_equal(want,probe._load_image(path)["bgr"][:,:,::-1])
        assert desc["rect"]==r and desc["client_px_per_preview_px"][0]==rw/desc["preview_size"][0]
    for x0,y0 in ((0,0),(w-1,h-1),(x,y),(x+1,y)):
        assert frame.rgb(x0,y0)=="#%02X%02X%02X"%tuple(expected[y0,x0])
    p={"识别范围":f"0,0,{w},{h}","图片列表":[sample],"原图精确匹配":True}
    result=probe.Probe(root).test(frame,"图片",p,annotate=False)
    assert result["matched"] and result["hit_rect"]==region and result["best_hit"]["score"]==1
    if large:
        opts=history.options((w,h),lossless=True)
        raw,_=recorder.encode(frame.image,frame.rect,opts)
        assert np.array_equal(rgb(QImage.fromData(raw)),expected)
    print("PASS",frame.source,w,h,"RGB changed 0 of",w*h,"pixels incl. PNG and match",region,flush=True)


def check_exact(root):
    frame=frames.Frame(surface(740,332).convertToFormat(QImage.Format_RGBA8888),[0,0,740,332],"合成")
    rect=[417,149,113,75]
    desc,raw=frames.crop_template(frame,rect,"template",100)
    item=frames.save_template(root,desc,raw)["template"]
    params={"识别范围":"57,32,682,300","原图精确匹配":True,"图片列表":[item]}
    srv=native.RecognitionService(capture=probe._Pixels(frame))
    env=native.RuntimeEnvironment("像素测试",str(root))
    def execute():
        with patch.object(native.shared,"enabled",return_value=True),patch.object(native.shared,"region",
                   return_value=frame.crop((57,32,682,300))) as grab:
            outcome=srv._recognize_image(params,env,None,native.ParameterPacket.empty())
            grab.assert_called_once()
            assert outcome.details["match_mode"]=="native_color"
            return outcome
    native_result=execute()
    assert native_result.matched and native_result.details["box"]==rect
    rgb0=frame.image.pixelColor(*rect[:2])
    frame.image.setPixelColor(*rect[:2],QColor(rgb0.red()^1,rgb0.green(),rgb0.blue()))
    result=probe.Probe(root).test(frame,"图片",params,annotate=False)
    assert not result["matched"] and not execute().matched
    assert score_text(result["best_candidate"]["score"])=="<100%"
    item["name"]="template-99"
    assert execute().matched
    mask=np.full((75,113),255,np.uint8)
    mask[0,0]=0
    tpl={**probe._load_image(Path(item["saved_path"])),"mask":mask,"threshold":1}
    assert list(color_match.match(frame.image,[tpl])["best_hit"]["rect"])==rect
    mask[:]=0
    assert color_match.match(frame.image,[tpl]).get("error")
    print("PASS live primitive and probe agree on 1-level single-channel mismatch, masked pixels and threshold")


def live(app,root):
    import ctypes
    from ctypes import wintypes
    from mainapp.xm_control.fusion_capture import Source
    from mainapp.xm_control import targets
    from mainapp.zujian import window_binding as wb
    s=Sample(root,"XM-Pixels-"+str(os.getpid()))
    s.timer.stop()
    s.move(min(screen.geometry().left() for screen in app.screens())-6400,-4200)
    try:
        for w,h in ((1920,1080),(2560,1440),(3840,2160)):
            s.resize(round(w/s.devicePixelRatioF()),round(h/s.devicePixelRatioF()))
            img=surface(w,h)
            s.surface=lambda:img
            s.show()
            app.processEvents()
            hwnd=int(s.winId())
            # A logical Qt width of 1707 at 150% becomes 2561 physical pixels.
            # Size only our frameless test window in physical pixels, then check the
            # actual client rect independently. Never resize the sample or capture.
            no_move_zorder_activate=0x0002|0x0004|0x0010
            if not ctypes.windll.user32.SetWindowPos(wintypes.HWND(hwnd),None,0,0,w,h,no_move_zorder_activate):
                raise ctypes.WinError()
            app.processEvents()
            item=dict(hwnd=hwnd,pid=os.getpid(),title=s.windowTitle(),class_name=wb._xcdde(hwnd),
                      process_path=sys.executable)
            details=targets._same_window(item)
            size=details["client_rect"][2:]
            assert size==[w,h],(size,s.devicePixelRatioF())
            print("Physical client",size,"Qt scale",s.devicePixelRatioF(),"DPI",details["dpi"])
            src=Source(item,size,details["dpi"],"PrintWindow",(0,0,w,h))
            s.repaint()
            app.processEvents()
            check_source(src.grab(),rgb(img),root,True)
    finally:
        s.close()
        app.processEvents()


if __name__=="__main__":
    app=QApplication([])
    if BUNDLED:
        assert Path(color_match.__file__).resolve().is_relative_to(runtime)
    with TemporaryDirectory(prefix="xm-pixels-") as folder:
        root=Path(folder)
        if LIVE:
            live(app,root)
        else:
            check_gestures(app)
            check_exact(root)
            if "--gestures" not in sys.argv:
                for w,h in ((1920,1080),(2560,1440),(3840,2160)):
                    image=surface(w,h)
                    frame=frames.Frame(image.convertToFormat(QImage.Format_RGBA8888),[0,0,w,h],"合成")
                    check_source(frame,rgb(image),root,True)
