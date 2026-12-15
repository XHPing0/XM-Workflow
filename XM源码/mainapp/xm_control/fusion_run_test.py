"""Offscreen checks and optional atlas fixture, never imported by the application."""
import tempfile
import time
from types import SimpleNamespace as NS

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QPushButton

from .fusion_run import FusionRun
from .fusion_run_feed import Snapshot, load, decode


def preview_sample(page, image):
    """Render an illustrative historical selection with a caller-supplied sample."""
    page.set_active(False)
    page.clear()
    meta = dict(active=True, session_id="sample", name="每日奖励领取", state="RUNNING",
                revision="test", recording=dict(active=True,dropped_frames=0),
                debug=dict(paused=False))
    events = []
    for i,(first,last,node) in enumerate(((0,5300,"开始"),(7000,14000,"识别领取按钮"),
                                           (14400,19000,"点击领取")),1):
        for kind,t in (("node_started",first),("node_finished",last)):
            events.append(dict(t_ms=t,node_id=str(i),invocation_id=i,kind=kind,details=dict(node_type=node)))
    def hit(a,b):
        return dict(t_ms=a,end_ms=b,node_id="2",kind="recognition.end",
                    details=dict(node_type="识别领取按钮",matched=True,score=.968,threshold=.9,
                                 duration_ms=18,target_node="点击领取"))
    focus = hit(12400,12800)
    events.extend((hit(5600,6900), hit(8900,12450), focus, hit(14800,16100),
                   dict(t_ms=15400,kind="action.end"),dict(t_ms=18800,kind="node_failed")))
    points = [(100*i,i,"test",i) for i in range(201)]
    page.apply(Snapshot(meta,"sample",0,20000,points,sorted(events,key=lambda r:r["t_ms"]),100))
    page.seek(12400,focus)
    page.preview.picture = image
    page.frame_key = page.clip.image_at(12400)
    page.preview.open.hide()
    thumb = image.scaled(144,86,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    page.tracks.thumbs = dict.fromkeys(points,thumb)
    page.tracks.update()
    page.preview.update()
    return page


def test_controls():
    no = NS(isChecked=lambda:False)
    return NS(canvas=NS(name=""), recordings=NS(active=None),enabled=NS(isChecked=lambda:True),
              external=no,visual=no,listener=NS(server=NS(isListening=lambda:True),clients=[1]))


def check_ui(app, page):
    image = QImage(944,432,QImage.Format_RGB32)
    image.fill(Qt.darkBlue)
    preview_sample(page,image)
    app.processEvents()
    assert page.info.fields[1][1].text()=="96.8%" and page.tracks.position==12400
    assert page.tracks.marks and page.preview.live.isVisible()
    page.next.click()
    assert page.tracks.position==12500
    page.back.click()
    assert page.tracks.position==12400
    page.play.click()
    assert page.playtime is not None
    page.preview.live.click()
    assert page.live and page.playtime is None and page.tracks.position==20000
    page.zoom.setValue(4)
    assert page.tracks.bounds()==(16000,4000)
    page.zoom.setValue(0)
    page.info.tabs[1].click()
    page.info.log.itemClicked.emit(page.info.log.item(1))
    assert page.tracks.position==18800 and page.current_event["kind"]=="node_failed"
    page.info.tabs[0].click()
    for w,h in [(1024,590),(800,560),(1672,875)]:
        page.resize(w,h)
        app.processEvents()
        assert not page.preview.geometry().intersects(page.info.geometry())
        assert not page.transport.geometry().intersects(page.info.geometry())
        assert page.nav[7][0].geometry().bottom()<page.nav[8][0].geometry().top()
    page.apply(Snapshot({}))
    assert page.preview.picture.isNull() and not page.tracks.thumbs and not page.command("stop")

def check_controls(page):
    from .stepping import StepGate
    gate = StepGate(dict(nodes=[]),[])
    calls = []
    session = NS(is_active=True, plan=NS(script_name="test"), before_node=gate.before_node, control=None)
    page.controls.manager = NS(session_by_id=lambda sid:session if sid=="A" else None,
                               stop_script=lambda name,expected_session_id:calls.append((name,expected_session_id)))
    page.apply(Snapshot(dict(session_id="A",active=True)))
    assert page.command("pause") and gate.snapshot()["paused"]
    assert page.command("resume") and not gate.snapshot()["paused"]
    assert page.command("stop") and calls==[("test","A")]
    page.apply(Snapshot(dict(session_id="B",active=True)))
    assert not page.command("pause") and not gate.snapshot()["paused"]
    assert not page.command("stop") and len(calls)==1
    page.follow("new")
    assert not page.pinned and not page.data.get("session_id") and page.live
    page.pin("")


def check_review(app, page, rec):
    """Keep a real local incident dialog open while a paused recording grows."""
    from .watchdog_panel import Incidents
    controls = page.controls
    sid = rec.session.session_id
    for session, incident in ((sid,"c"*32),("b"*32,"d"*32)):
        details = dict(session_id=session,incident_id=incident,status="waiting",t_ms=1200,
                       created_at=time.time(),name="回看测试",source_revision="unit",reason="超时",
                       rule_id="timeout",action="pause",attempts=0,event_seq=1,rules=["timeout"],
                       call_stack=[],sequence=[],hits=[])
        controls.incidents.observe(NS(kind="watchdog.incident",session_id=session,details=details),rec)
    assert controls.incidents.query()["total"]==2
    page.play.click()
    assert page.playtime is not None
    page.play.click()
    assert not page.live and page.playtime is None and page.tracks.position==1200
    selected = page.frame_key
    assert selected[0]==1200

    def frozen():
        assert not page.live and page.playtime is None and page.tracks.position==1200
        assert page.frame_key==selected and page.current_event["kind"]=="recognition.end"
        assert page.preview.overlay and page.preview.picture.pixelColor(54,22).red()>245

    def append_frame(t, frame):
        img = QImage(96,64,QImage.Format_RGB32)
        img.fill(Qt.blue)
        assert rec.enqueue(dict(kind="sample",track="video",t_ms=t,roi=[0,0,96,64],
                                stream_id="unit",frame_id=frame),img)
        until = time.monotonic()+5
        while page.clip.end<t and time.monotonic()<until:
            app.processEvents()
            frozen()
            time.sleep(.02)
        assert page.clip.end==t and page.clip.frames[-1][-1]==frame
        assert not rec.stopped.is_set()

    append_frame(2400,12)
    next(b for b,title,_ in page.nav if title=="异常记录").click()
    app.processEvents()
    dialog = controls.incident_panel
    assert isinstance(dialog,Incidents) and dialog.isVisible() and dialog.timer.isActive()
    assert dialog.search.text()==sid and dialog.table.rowCount()==1
    assert dialog.current()["session_id"]==sid and dialog.current()["recording_id"]==rec.key
    assert "超时" in dialog.details.toPlainText()
    append_frame(3000,13)
    next(b for b in dialog.findChildren(QPushButton) if b.text()=="关闭").click()
    app.processEvents()
    assert not dialog.isVisible() and not dialog.timer.isActive() and page.isVisible()
    frozen()
    assert page.preview.live.isVisible()
    page.preview.live.click()
    until = time.monotonic()+5
    while page.frame_key!=page.clip.frames[-1] and time.monotonic()<until:
        app.processEvents()
        time.sleep(.02)
    assert page.live and page.tracks.position==3000 and not page.preview.live.isVisible()
    assert page.frame_key==page.clip.frames[-1] and page.frame_key[-1]==13
    color = page.preview.picture.pixelColor(54,22)
    assert color.blue()>245 and color.red()<5


def check_recording(app, page):
    # No screen or input hooks. Exercise the actual masked JPEG/SQLite writer.
    from .history import Library, options
    from .incidents import Journal
    from .recorder import Recorder
    controls = page.controls
    with tempfile.TemporaryDirectory(prefix="xm-ui-") as folder:
        lib = Library(folder)
        source = NS(rect=(0,0,96,64),dpi=96)
        sess = NS(session_id="a"*32,plan=None,clock=NS(start=time.perf_counter_ns()))
        rec = Recorder(lib,sess,source,options((96,64),redactions=[[0,0,32,32]]))
        controls.recordings.active = rec
        controls.recordings.library = lib
        controls.incidents = Journal(folder)
        controls.manager = NS(session_by_id=lambda sid: None)
        controls.window = page
        rec.start(capture=False)
        try:
            assert rec.ready.wait(3)
            for i in range(12):
                img = QImage(96,64,QImage.Format_RGB32)
                img.fill(Qt.white)
                item = dict(kind="sample",track="video",t_ms=100+i*100,roi=[0,0,96,64],
                            stream_id="unit",frame_id=i)
                assert rec.enqueue(item,img)
            rec.enqueue(dict(kind="recognition.end",track="recognition",t_ms=1200,frame_id=11,
                             stream_id="unit",details=dict(matched=True,score=.95,box=[64,36,12,12])))
            rec.enqueue(dict(kind="action.end",track="action",t_ms=1800))
            page.set_active(True)
            until = time.monotonic()+5
            while time.monotonic()<until:
                app.processEvents()
                if len(page.clip.frames)==12 and len(page.clip.events)==2:
                    page.seek(1200)
                    if page.frame_key and page.tracks.thumbs:
                        break
                time.sleep(.02)
            assert len(page.clip.frames)==12, (rec.summary(),page.message.text())
            assert page.frame_key and page.tracks.thumbs
            assert page.preview.overlay and page.preview.picture.pixelColor(12,12).red()<5
            assert page.preview.picture.pixelColor(54,22).red()>245
            assert page.clip.index(1700) is None
            check_review(app,page,rec)
            page.seek(1100,page.clip.events[0])
            assert page.preview.overlay is None
            try:
                decode(lib,rec.key,"wrong",page.clip.frames[0])
            except ValueError:
                pass
            else:
                raise AssertionError("wrong session accepted")
            page.set_active(False)
            assert not page.tracks.thumbs and page.preview.picture.isNull()
        finally:
            if hasattr(controls,"incident_panel"):
                controls.incident_panel.close()
            controls.incidents.close()
            page.shutdown()
            page.pool.shutdown(wait=True)
            rec.stop()
            assert rec.done.wait(4)
        clip = load(controls,sess.session_id,"")
        assert len(clip.frames)==14 and not clip.data["recording"]["active"]


def main():
    app = QApplication.instance() or QApplication([])
    page = FusionRun(test_controls(),lambda name:None)
    page.resize(1672,875)
    page.show()
    try:
        check_ui(app,page)
        check_controls(page)
        check_recording(app,page)
    finally:
        page.shutdown()
        page.close()
    print("Fusion run page and recording checks passed")


if __name__=="__main__":
    main()
