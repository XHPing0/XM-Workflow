"""Run inside the editor's Python/Qt runtime; every automation service is simulated."""
import json
import threading
import time
import traceback
from dataclasses import replace
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QObject, QMetaObject, Qt, Slot, QTimer
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from mainapp.script_engine.compiler import compile_workflow
from mainapp.script_engine.events import EventEmitter
from mainapp.script_engine.executors.default import DefaultNodeExecutor
from mainapp.script_engine.services.base import ActionOutcome, RecognitionOutcome, RuntimeEnvironment
from mainapp.script_engine.session import ScriptSession
from mainapp.script_engine.values import ParameterPacket, PointValue, TextValue


class FakeServices:
    def __init__(self, matches=None, fail_mouse=False, fail_member=False):
        self.matches = list(matches or [True])
        self.calls = []
        self.fail_mouse = fail_mouse
        self.fail_member = fail_member

    def recognize(self, kind, params, env, token, packet=None, *, node_id=""):
        self.calls.append(("recognize", node_id))
        if self.fail_member and "#" in node_id:
            raise RuntimeError("模拟组合成员识别失败")
        matched = self.matches.pop(0) if self.matches else True
        data = {"matched": matched, "text": "裂隙已被削弱" if matched else "",
                "matched_result_center": PointValue("screen", 100, 200)}
        if kind == "图片":
            data.update(matched_image_name="测试图片", matched_image_score=0.96, matched_image_threshold=0.9)
            if params.get("识别引擎") == "YOLO模型":
                data["yolo_detections"] = [{"class_name": "rift", "confidence": 0.96, "box": [90, 180, 20, 40]}]
        return RecognitionOutcome(matched, ParameterPacket(fields={
            "range_center": PointValue("screen", 100, 200), "text": TextValue(data["text"])}), data)

    def execute_action(self, kind, params, env, token, packet=None):
        self.calls.append((kind, params.get("按键", "")))
        if self.fail_mouse and kind == "鼠标":
            raise RuntimeError("模拟鼠标发送失败")
        return ActionOutcome(ParameterPacket(metadata={"keys": params.get("按键"), "action": "send"}),
                             {"exec_mode": params.get("执行方式", "单击"), "input_mode": "前台模式"})

    def play_recording(self, params, env, token):
        self.calls.append(("录制", "simulated"))
        return ActionOutcome(None, details={"played_events": 3})

    def execute_system(self, params, env, token):
        self.calls.append(("系统", "simulated"))
        return ActionOutcome(None, details={"action": "simulation", "result": "完成"})

    def release_session_inputs(self, session_id):
        pass


def workflow(specs, edges, name="调试模拟"):
    nodes = [{"id": "0", "type": "启停", "card_id": "STRT", "params": {"启停控制": "直接启动"},
              "x": 0, "y": 0, "workflow": name}]
    for nid, kind, params in specs:
        nodes.append({"id": str(nid), "type": kind, "card_id": str(nid).zfill(4),
                      "display_name": kind, "params": params, "x": int(nid) * 200, "y": 0, "workflow": name})
    links = [{"from": {"node": str(a), "port": b}, "to": {"node": str(c), "port": d}}
             for a, b, c, d in edges]
    return {"nodes": nodes, "edges": links, "groups": [], "settings": {}}


def test_frame(text="测试画面", color="#31576e"):
    image = QImage(320, 64, QImage.Format_RGB32)
    image.fill(QColor(color))
    painter = QPainter(image)
    painter.setPen(QColor("white"))
    painter.drawText(12, 38, text)
    painter.end()
    return image


@contextmanager
def patched(owner, name, value):
    original = getattr(owner, name)
    setattr(owner, name, value)
    try:
        yield
    finally:
        setattr(owner, name, original)


def run_screenshot_checks(window):
    import af_runtime_debug as debug
    from mainapp.script_engine.services import recognition
    from mainapp.script_engine.services.capture import to_rect
    from mainapp.worker.shibiecesi import image_test
    from mainapp.worker.capture import wgc_capture
    checks = []
    debug.install_screenshot_observers()
    hooks = list(debug._IMAGE_HOOKS)
    debug.install_screenshot_observers()
    assert debug._IMAGE_HOOKS == hooks
    source = threading.local()

    class Frames(FakeServices):
        def __init__(self, count=1, color="#31576e"):
            super().__init__()
            self.color = color
            self.frames = [test_frame(f"实际输入 {i + 1}", color) for i in range(count)]
            self.service = recognition.RecognitionService(capture=self)
            self.service._acquire_ocr_engine = lambda: self.ocr

        def capture_screen_region(self, *rect):
            self.calls.append(("capture", rect))
            return self.frames.pop(0)

        def ocr(self, bgr, **kwargs):
            self.calls.append(("ocr", bgr.shape, bgr[0, 0].tolist()))
            return SimpleNamespace(txts=["实际输入"])

        def recognize(self, kind, params, env, token, packet=None, *, node_id=""):
            source.frames = self
            if not self.frames:
                self.frames = [test_frame("实际输入 1", self.color)]
            self.calls.append(("recognize", kind))
            rect = to_rect(0, 0, 320, 64, "screen")
            if kind == "OCR" or params.get("text_change"):
                self.service._ocr_invoke(rect, "前台模式", 0, 0, 0, 320, 64, token)
            elif kind == "颜色" and params.get("pixel"):
                recognition._grab_pixel_color(0, 0, rec_mode="前台模式", hwnd=0, capture=self)
            else:
                while self.frames:
                    if kind == "图片":
                        image = self.capture_screen_region(0, 0, 320, 64)
                    else:
                        image = self.service._capture_region_image("前台模式", 0, 0, 0, 320, 64, rect)
                    if params.get("yolo"):
                        recognition._yolo_match_region({}, env, image)
                    else:
                        image_test._match_templates(image, [])
                        if kind == "变化":
                            image_test._match_templates(image, [])
                            recognition._yolo_match_region({}, env, image)
            if params.get("fail"):
                raise RuntimeError("截图后识别异常")
            return RecognitionOutcome(True, ParameterPacket.empty(), {"text": "实际输入",
                "matched_result_center": PointValue("screen", 100, 200)})

    plan = SimpleNamespace(node=lambda nid: SimpleNamespace(
        node_id=nid, card_id="SHOT" + nid, node_type="OCR", display_name="截图测试"))
    def invoke(kind, params=None, count=1, color="#31576e", traced=True):
        ctl = SimpleNamespace(store=debug.TraceStore())
        frames = Frames(count, color)
        service = debug.DebugServices(frames, ctl, plan) if traced else frames
        try:
            result = service.recognize(kind, params or {}, RuntimeEnvironment("截图测试", ""), None, node_id="1")
        except RuntimeError:
            if not (params or {}).get("fail"):
                raise
            result = None
        assert debug._CAPTURE.get() is None
        return ctl.store, frames.calls, result

    with patched(image_test, "_grab_region_image", lambda rect: source.frames.capture_screen_region(
            rect.x(), rect.y(), rect.width(), rect.height())):
        for kind, params, count in (("OCR", {}, 1), ("图片", {}, 1), ("图片", {"yolo": True}, 1),
                                     ("颜色", {}, 1), ("颜色", {"pixel": True}, 1),
                                     ("变化", {}, 3), ("变化", {"text_change": True}, 1)):
            store, calls, result = invoke(kind, params, count)
            _, baseline_calls, baseline_result = invoke(kind, params, count, traced=False)
            assert calls == baseline_calls and result.matched == baseline_result.matched, (kind, calls)
            row = store.snapshot()[1][0]
            assert row["screenshot"]["帧数"] == count, (kind, row)
            image = store.image(row["id"])
            assert image is not None and store.failures == 0, (kind, row)
            if params.get("pixel"):
                assert image.size().width() == image.size().height() == 1
                assert row["screenshot"]["类型"] == "1×1 取色像素"
            else:
                assert image == test_frame(f"实际输入 {count}")
            assert "QImage" not in row["details"]
        store, _, _ = invoke("OCR", {"fail": True})
        row = store.snapshot()[1][0]
        assert row["status"] == "错误" and store.image(row["id"]) is not None
        with patched(debug.TraceStore, "capture_image", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("记录故障"))):
            failed_store, failed_calls, result = invoke("OCR")
            _, baseline_calls, _ = invoke("OCR", traced=False)
            assert result.matched and failed_calls == baseline_calls and failed_store.failures == 1
    checks.append("actual_input_hooks_ocr_template_yolo_color_change_no_extra_calls")

    # Exercise the compiled OCR crop/fallback paths with entirely simulated WGC/window pixels.
    full = test_frame("后台原图")
    rect = to_rect(0, 0, 20, 10, "screen")
    for wgc_result in (full.copy(2, 3, 20, 10), None):
        frames = Frames()
        frames.capture_window_client = lambda hwnd: full
        store = debug.TraceStore()
        ident = store.begin("后台", "background")
        marker = debug._CAPTURE.set(SimpleNamespace(store=store, ident=ident, node_type="OCR"))
        try:
            with patched(wgc_capture, "capture_client_region", lambda *a: wgc_result), \
                 patched(image_test, "_is_capture_full_window_image", lambda *a: False):
                frames.service._ocr_invoke(rect, "后台模式", 123, 2, 3, 20, 10, None)
        finally:
            debug._CAPTURE.reset(marker)
        assert store.image(ident) == full.copy(2, 3, 20, 10)
        assert store.snapshot()[1][0]["screenshot"]["帧数"] == 1
    checks.append("background_wgc_and_window_crop_use_same_frame")

    image = test_frame()
    store = debug.TraceStore(limit=2, image_limit=100000)
    one = store.begin("缓存", "one")
    store.capture_image(one, image)
    frozen = store.snapshot()[1][0]
    original_bytes = store.image_bytes
    store.capture_image(one, image)
    assert store.image_bytes == original_bytes and frozen["screenshot"]["帧数"] == 1
    image.fill(QColor("red"))
    assert store.image(one) != image
    two = store.begin("缓存", "two")
    store.capture_image(two, image)
    assert store.image(one) is None and store.image_bytes <= store.image_limit
    assert store.rows[one]["screenshot"]["状态"] == "截图已淘汰"
    assert store.rows[one]["details"] == frozen["details"]
    three = store.begin("缓存", "three")
    assert one not in store.rows and store.image(two) is not None
    store.capture_image(three, QImage(400, 400, QImage.Format_RGB32))
    assert store.rows[three]["screenshot"]["状态"] == "截图过大，未保留"
    store.capture_image(three, QImage())
    assert store.image_bytes <= store.image_limit
    store.clear()
    store.capture_image(two, image)
    assert not store.images and not store.rows and store.image_bytes == 0
    checks.append("image_ownership_replace_eviction_oversize_clear_late_callbacks")

    colors = ("#31576e", "#934225", "#227755", "#663399")
    barrier = threading.Barrier(len(colors))
    shared = debug.TraceStore()
    errors = []
    def concurrent_frame(i):
        try:
            ident = shared.begin(f"并发{i}", str(i))
            ctl = SimpleNamespace(store=shared)
            marker = debug._CURRENT.set((ctl, ident, str(i)))
            try:
                barrier.wait(timeout=3)
                debug.DebugServices(Frames(color=colors[i]), ctl, plan).recognize(
                    "OCR", {}, RuntimeEnvironment(f"并发{i}", ""), None, node_id=str(i))
            finally:
                debug._CURRENT.reset(marker)
        except BaseException:
            errors.append(traceback.format_exc())
    workers = [threading.Thread(target=concurrent_frame, args=(i,)) for i in range(len(colors))]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(5)
    assert not errors, errors
    for row in shared.snapshot()[1]:
        assert shared.image(row["id"]).pixelColor(0, 0).name() == colors[int(row["session"])]
        assert row["screenshot"]["帧数"] == 1
    checks.append("concurrent_recognition_context_does_not_mix_frames")

    def run_frames(data, frames):
        plan = compile_workflow(data, "截图路径", "")
        ctl = SimpleNamespace(store=debug.TraceStore(), manager=SimpleNamespace(
            _scripts={"截图路径": SimpleNamespace(plan=plan)}))
        emitter = EventEmitter()
        emitter.subscribe(lambda event: debug.DebugController.on_event(ctl, event))
        session = ScriptSession(plan, debug.make_executor(ctl, plan, frames), RuntimeEnvironment("截图路径", ""), emitter)
        session.start()
        if not session.wait(3):
            session.stop()
            raise AssertionError("截图路径执行超时")
        return ctl.store.snapshot()[1], frames.calls, session.state

    data = workflow([(1, "组合", {"成员": ["OCR", "OCR"], "成员设置": [{}, {}],
                                 "成员ID": ["OCR1", "OCR2"]})], [(0, "启动", 1, "入口")])
    rows, _, state = run_frames(data, Frames())
    assert state == "COMPLETED" and {r["card"] for r in rows if r.get("screenshot")} == {"OCR1", "OCR2"}
    condition = workflow([(1, "OCR", {}), (2, "键盘", {"按键": "A"})],
                         [(0, "启动", 2, "入口"), (1, "条件", 2, "条件")])
    rows, _, state = run_frames(condition, Frames())
    assert state == "COMPLETED" and all(r["phase"] == "条件判断" for r in rows if r.get("screenshot"))
    click = workflow([(1, "OCR", {"正则点击": True})], [(0, "启动", 1, "入口")])
    frames = Frames()
    frames.fail_mouse = True
    rows, calls, state = run_frames(click, frames)
    assert state == "FAILED" and sum(c[0] == "capture" for c in calls) == 1
    assert any(r["phase"] == "识别结果" and r.get("screenshot") for r in rows)
    assert all(r["phase"] != "自动点击" for r in rows if r.get("screenshot"))
    assert any(r["phase"] == "自动点击" and r["status"] == "错误" for r in rows)
    checks.append("screenshots_follow_group_condition_recognition_not_auto_click")

    ctl = window._af_runtime_debug
    ctl.clear()
    ctl.dock.show()
    a = ctl.store.begin("截图界面", "A", SimpleNamespace(card_id="IMAGE-A", node_type="OCR"))
    b = ctl.store.begin("截图界面", "B", SimpleNamespace(card_id="IMAGE-B", node_type="OCR"))
    ctl.store.capture_image(a, test_frame("截图 A"))
    ctl.store.capture_image(b, test_frame("截图 B"))
    ctl.refresh()
    ctl.query.setText("IMAGE-B")
    assert ctl.proxy.rowCount() == 1 and ctl.model.columnCount() == 8
    ctl.table.selectRow(0)
    ctl.show_screenshot(ctl.proxy.index(0, 6))
    assert ctl.preview_id == b and "IMAGE-B" in ctl.preview_info.text()
    assert ctl.preview_image.pixmap().toImage() == ctl.store.image(b)
    ctl.pause.setChecked(True)
    ctl.store.capture_image(b, test_frame("暂停中继续采集"))
    ctl.refresh()
    assert ctl.store.rows[b]["screenshot"]["帧数"] == 2
    ctl.pause.setChecked(False)
    assert ctl.preview_frame == (b, 2)
    output = Path(__file__).resolve().parents[2].joinpath(".xm_analysis/debug_screenshot_export.txt")
    if output.exists():
        output.unlink()
    ctl.export_to(output)
    exported = output.read_text(encoding="utf-8")
    assert '"实际截图"' in exported and '"帧数": 2' in exported and "IMAGE-A" not in exported
    ctl.store.image_limit = 100000
    ctl.store.capture_image(a, test_frame())
    ctl.refresh()
    assert ctl.preview_id is None and ctl.preview_image.pixmap().isNull()
    ctl.store.image_limit = debug.IMAGE_LIMIT
    ctl.query.clear()
    ctl.clear()
    assert ctl.store.image_bytes == 0
    checks.append("screenshot_filter_preview_pause_export_eviction_clear")
    return checks


def run_checks(window):
    import af_runtime_debug as debug
    checks = []

    def run(data, services=None, traced=True, cancel_after=None, plan=None):
        services = services or FakeServices()
        plan = plan or compile_workflow(data, "调试模拟", "")
        ctl = SimpleNamespace(store=debug.TraceStore(), manager=SimpleNamespace(
            _scripts={"调试模拟": SimpleNamespace(plan=plan)}))
        emitter = EventEmitter()
        if traced:
            emitter.subscribe(lambda event: debug.DebugController.on_event(ctl, event))
        executor = debug.make_executor(ctl, plan, services) if traced else DefaultNodeExecutor(services)
        session = ScriptSession(plan, executor, RuntimeEnvironment("调试模拟", ""), emitter)
        session.start()
        if cancel_after is not None:
            time.sleep(cancel_after)
            session.stop()
        if not session.wait(3):
            session.stop()
            raise AssertionError("模拟执行超时")
        return ctl.store.snapshot()[1], services.calls, session.state

    retry = workflow([
        (1, "OCR", {"识别文本": "裂隙已被削弱"}),
        (2, "键盘", {"按键": "1"}), (3, "键盘", {"按键类型": "组合按键", "按键": "Alt+C"})],
        [(0, "启动", 1, "入口"), (1, "负则", 2, "入口"), (2, "出口", 1, "入口"), (1, "正则", 3, "入口")])
    rows, calls, state = run(retry, FakeServices([False, False, True]))
    _, baseline, _ = run(retry, FakeServices([False, False, True]), traced=False)
    assert calls == baseline == [("recognize", "1"), ("键盘", "1"), ("recognize", "1"),
                                 ("键盘", "1"), ("recognize", "1"), ("键盘", "Alt+C")], calls
    ocr_rows = [r for r in rows if r["card"] == "0001" and r["phase"] == "流程"]
    assert [r["status"] for r in ocr_rows] == ["未命中", "未命中", "命中"]
    assert len({r["id"] for r in rows}) == len(rows)
    assert state == "COMPLETED" and all(r["elapsed"] is not None for r in ocr_rows)
    assert "识别文本" in ocr_rows[-1]["details"] and "经过的端口" in ocr_rows[-1]["details"]
    checks.append("retry_order_and_no_extra_calls")

    for kind in ("OCR", "图片", "颜色", "变化", "键盘", "鼠标", "延迟", "录制", "系统"):
        params = {"时长": 1} if kind == "延迟" else {}
        data = workflow([(1, kind, params)], [(0, "启动", 1, "入口")])
        records, _, state = run(data)
        card = next(r for r in records if r["card"] == "0001" and r["phase"] == "流程")
        assert card["status"] in ("命中", "完成"), (kind, card)
        assert card["elapsed"] is not None and state == "COMPLETED"
    checks.append("all_leaf_card_types")
    yolo = workflow([(1, "图片", {"识别引擎": "YOLO模型", "YOLO模型": "simulated.pt"})], [(0, "启动", 1, "入口")])
    rows, _, state = run(yolo)
    assert state == "COMPLETED" and any("yolo_detections" in r["details"] and "confidence" in r["details"] for r in rows)

    condition = workflow([(1, "OCR", {}), (2, "鼠标", {})],
                         [(0, "启动", 2, "入口"), (1, "条件", 2, "条件")])
    rows, calls, _ = run(condition, FakeServices([False]))
    assert all(c[0] != "鼠标" for c in calls)
    assert any(r["card"] == "0002" and r["status"] == "跳过" for r in rows)
    assert any(r["phase"] == "条件判断" and r["status"] == "未命中" for r in rows)
    condition["nodes"][1]["params"]["正则点击"] = True
    _, calls, _ = run(condition, FakeServices([True]))
    assert sum(c[0] == "鼠标" for c in calls) == 1, calls
    checks.append("condition_skip_and_no_automatic_click")

    click = workflow([(1, "OCR", {"正则点击": True})], [(0, "启动", 1, "入口")])
    rows, calls, state = run(click, FakeServices(fail_mouse=True))
    assert state == "FAILED" and calls == [("recognize", "1"), ("鼠标", "左键")]
    assert any(r["phase"] == "自动点击" and r["status"] == "错误" for r in rows)
    assert any(r["phase"] == "识别结果" and r["status"] == "命中" for r in rows)
    parent = next(r for r in rows if r["phase"] == "流程")
    assert '"matched": true' in parent["details"] and "异常堆栈" in parent["details"]
    assert parent["elapsed"] is not None
    class NoCenterServices(FakeServices):
        def recognize(self, *args, **kwargs):
            result = super().recognize(*args, **kwargs)
            return replace(result, details={k: v for k, v in result.details.items() if k != "matched_result_center"})
    rows, calls, state = run(click, NoCenterServices())
    assert state == "COMPLETED" and calls == [("recognize", "1")], (state, calls, rows)
    assert any(r["phase"] == "自动点击" and r["status"] == "跳过" for r in rows)
    checks.append("recognition_success_click_failure")

    sequence = workflow([(1, "顺序", {"成员": ["键盘", "延迟", "鼠标"],
        "成员设置": [{"按键": "A"}, {"时长": 1}, {}], "成员ID": ["KEY1", "WAIT", "MOU1"]})], [(0, "启动", 1, "入口")])
    rows, calls, state = run(sequence)
    assert state == "COMPLETED" and {"KEY1", "WAIT", "MOU1"}.issubset({r["card"] for r in rows})
    sequence["nodes"][1]["params"].pop("成员ID")
    rows, _, state = run(sequence)
    assert state == "COMPLETED" and {"0001 #1", "0001 #2", "0001 #3"}.issubset({r["card"] for r in rows})
    composite = workflow([(1, "组合", {"成员": ["OCR", "图片"], "成员设置": [{}, {}],
                                      "成员ID": ["OCR1", "IMG1"]})], [(0, "启动", 1, "入口")])
    rows, _, state = run(composite)
    assert state == "COMPLETED" and {"OCR1", "IMG1"}.issubset({r["card"] for r in rows})
    rows, _, state = run(composite, FakeServices(fail_member=True), cancel_after=0.08)
    assert any(r["phase"] == "组合成员" and r["status"] == "错误" for r in rows)
    assert state == "STOPPED"
    checks.append("groups_member_ids_and_member_failure")

    relay = workflow([(1, "OCR", {"参数传出": True, "传输范围中心": True}),
        (2, "中转", {"传入参数类型": "坐标", "数据处理方式": "坐标偏移", "X轴偏移": 5}),
        (3, "鼠标", {"使用传入参数": True})], [(0, "启动", 1, "入口"),
        (1, "正则", 3, "入口"), (1, "参数", 2, "参数"), (2, "参数", 3, "参数")])
    rows, _, state = run(relay)
    record = next(r for r in rows if r["phase"] == "参数中转")
    assert state == "COMPLETED" and record["card"] == "0002" and "中转输入" in record["details"]
    assert '"x": 105' in record["details"]
    unused = {**relay, "edges": [e for e in relay["edges"] if e["to"]["port"] != "入口" or e["to"]["node"] != "3"]}
    unused_rows, _, _ = run(unused)
    assert not any(r["phase"] == "参数中转" for r in unused_rows)
    plan = compile_workflow(relay, "调试模拟", "")
    nodes = dict(plan.nodes)
    nodes["2"] = replace(nodes["2"], params={**dict(nodes["2"].params), "X轴偏移": "bad"})
    rows, _, state = run(relay, plan=replace(plan, nodes=nodes))
    assert state == "FAILED" and any(r["card"] == "0002" and r["status"] == "错误" for r in rows)
    checks.append("relay_transformation_and_failure")

    loop = workflow([(1, "OCR", {}), (2, "OCR", {})], [(0, "启动", 1, "入口"), (1, "负则", 1, "循环")])
    loop["edges"][1]["params"] = {"循环设置": {"方式": "次数", "值": 3, "强制": False,
        "终止": {"启用": True, "节点": "2"}}}
    rows, _, _ = run(loop, FakeServices([False, True, False, True]))
    assert any(r["phase"] == "循环判断" for r in rows)
    assert any(r["phase"] == "循环终止检测" for r in rows)
    delay = workflow([(1, "延迟", {"时长": 1000})], [(0, "启动", 1, "入口")])
    rows, _, state = run(delay, cancel_after=0.03)
    assert state == "STOPPED" and any(r["status"] == "取消" and r["card"] == "0001" for r in rows)
    checks.append("loop_termination_and_cancellation")

    sample = debug.TraceStore(3)
    for i in range(5):
        ident = sample.begin("session", str(i), params={"text": "x" * 100000, "pixels": b"abc"})
        sample.finish(ident, {"text": str(i)})
    assert len(sample.snapshot()[1]) == 3 and sample.evicted == 2
    for row in sample.snapshot()[1]:
        assert len(row["details"].encode("utf-8")) <= debug.DETAIL_LIMIT
        assert "二进制内容已省略" in row["details"]
    sample.clear()
    sample.finish(ident, {"text": "late"})
    assert not sample.snapshot()[1]
    huge = debug.bounded_details({str(i): "中" * 4096 for i in range(64)})
    assert len(huge.encode("utf-8")) <= debug.DETAIL_LIMIT and "已截断" in huge
    concurrent = debug.TraceStore()
    def produce_session(label):
        for i in range(30):
            ident = concurrent.begin(label, label)
            concurrent.finish(ident, {"text": label})
    workers = [threading.Thread(target=produce_session, args=(f"session-{i}",)) for i in range(4)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    concurrent_rows = concurrent.snapshot()[1]
    assert len(concurrent_rows) == 120
    assert [r["id"] for r in concurrent_rows] == list(range(1, 121))
    assert all(r["session"] == r["workflow"] and r["session"] in r["summary"] for r in concurrent_rows)
    checks.append("retention_details_bounds_clear_during_execution")

    original_safe_value = debug.safe_value
    def broken_debug_value(*args, **kwargs):
        raise RuntimeError("模拟调试采集故障")
    try:
        debug.safe_value = broken_debug_value
        _, faulty_calls, faulty_state = run(retry, FakeServices([False, False, True]))
        assert faulty_calls == baseline and faulty_state == "COMPLETED"
    finally:
        debug.safe_value = original_safe_value
    checks.append("diagnostic_failure_does_not_change_execution")

    from mainapp.script_engine.errors import CompileIssue, GraphCompileError
    from mainapp.zujian import run_prechecks
    original_collect = run_prechecks.collect_all_problems
    original_calls = []
    fake_window = SimpleNamespace(active_script="错误验证", scene=SimpleNamespace(nodes={
        "1": SimpleNamespace(node_id="1", card_id="FAIL", node_type="OCR", display_name="测试 OCR")}))
    fake_window._show_compile_errors = lambda exc: original_calls.append(exc)
    error_ctl = SimpleNamespace(store=debug.TraceStore(), window=fake_window)
    try:
        run_prechecks.collect_all_problems = lambda data: [("driver", ("卡片 FAIL", "模拟驱动未就绪"))]
        debug.DebugController._observe_window_errors(error_ctl)
        error = GraphCompileError([CompileIssue("test", "模拟卡片参数错误", node_id="1")])
        fake_window._show_compile_errors(error)
        assert original_calls == [error]
        assert run_prechecks.collect_all_problems({"nodes": [{"id": "1", "card_id": "FAIL", "type": "OCR"}]}) == [("driver", ("卡片 FAIL", "模拟驱动未就绪"))]
        records = error_ctl.store.snapshot()[1]
        assert any(r["card"] == "FAIL" and r["status"] == "错误" for r in records)
        assert any(r["phase"] == "运行预检查" and r["status"] == "错误" and r["card"] == "FAIL" for r in records)
    finally:
        run_prechecks.collect_all_problems = original_collect
    checks.append("compile_and_precheck_errors_preserve_original")

    ctl = debug.install_runtime_debug(window)
    assert debug.install_runtime_debug(window) is ctl
    assert ctl.manager._emitter.listeners_snapshot().count(ctl.on_event) == 1
    ctl.clear()
    ident = ctl.store.begin("筛选测试", "session-A", SimpleNamespace(
        node_id="id", card_id="CARD", node_type="OCR", display_name="识别测试"))
    ctl.store.finish(ident, {"matched": False, "text": "OCR 原文"})
    ctl.refresh()
    ctl.query.setText("card")
    assert ctl.proxy.rowCount() == 1
    ctl.errors.setChecked(True)
    assert ctl.proxy.rowCount() == 0
    ctl.errors.setChecked(False)
    ctl.pause.setChecked(True)
    size = len(ctl.model.rows)
    ident = ctl.store.begin("筛选测试", "session-B")
    ctl.store.finish(ident, {"error": "模拟错误"})
    ctl.refresh()
    assert len(ctl.model.rows) == size and len(ctl.store.snapshot()[1]) > size
    ctl.pause.setChecked(False)
    ctl.query.clear()
    ctl.errors.setChecked(True)
    output = Path(__file__).resolve().parents[2].joinpath(".xm_analysis/debug_export_test.txt")
    if output.exists():
        output.unlink()
    ctl.export_to(output)
    text = output.read_text(encoding="utf-8")
    assert "模拟错误" in text and "OCR 原文" not in text
    count = len(ctl.store.snapshot()[1])
    try:
        ctl.export_to(output.parent / "nonexistent-directory" / "log.txt")
    except OSError:
        pass
    else:
        raise AssertionError("invalid export should fail")
    assert len(ctl.store.snapshot()[1]) == count
    ctl.errors.setChecked(False)
    ctl.clear()
    checks.append("ui_filters_pause_export_and_idempotency")
    return checks


class DebugTestRunner(QObject):
    @Slot()
    def run(self):
        try:
            self.window = QApplication.instance()._af_offline_window
            self.checks = run_checks(self.window)
            self.checks.extend(run_screenshot_checks(self.window))
            self.ctl = self.window._af_runtime_debug
            self.saved_size = self.window.size()
            self.saved_title = self.window.windowTitle()
            self.saved_dark = self.window.act_dark.isChecked()
            self.ctl.dock.show()
            self.done = threading.Event()
            self.ticks = []
            self.last_tick = time.perf_counter()
            self.started = self.last_tick
            self.producer_error = None
            self.poll = QTimer(self)
            self.poll.setInterval(20)
            self.poll.timeout.connect(self.check_performance)
            self.poll.start()
            threading.Thread(target=self.produce, name="AFDebugSimulatedLoad", daemon=True).start()
        except BaseException:
            self.finish({"ok": False, "error": traceback.format_exc()})

    def produce(self):
        try:
            node = SimpleNamespace(node_id="load", card_id="LOAD", node_type="OCR", display_name="性能模拟")
            image = QImage(160, 40, QImage.Format_RGB32)
            image.fill(QColor("#31576e"))
            start = time.perf_counter()
            for i in range(10000):
                ident = self.ctl.store.begin("性能验证（模拟）", "simulated-load", node, params={"识别文本": "测试"})
                self.ctl.store.capture_image(ident, image)
                self.ctl.store.finish(ident, {"matched": bool(i % 2), "text": f"模拟文字 {i}"})
                delay = start + (i + 1) / 1000 - time.perf_counter()
                if delay > 0:
                    time.sleep(delay)
        except BaseException:
            self.producer_error = traceback.format_exc()
        finally:
            self.done.set()

    @Slot()
    def check_performance(self):
        try:
            now = time.perf_counter()
            self.ticks.append((now - self.last_tick) * 1000)
            self.last_tick = now
            if not self.done.is_set():
                return
            self.poll.stop()
            assert not self.producer_error, self.producer_error
            self.ctl.refresh()
            assert len(self.ctl.store.snapshot()[1]) == 5000
            assert len(self.ctl.model.rows) == 5000 and self.ctl.store.evicted == 5000
            assert self.ctl.store.failures == 0
            assert self.ctl.store.images_evicted > 0 and self.ctl.store.image_bytes <= self.ctl.store.image_limit
            assert max(self.ticks) < 1000, max(self.ticks)
            self.metrics = {"records": 10000, "seconds": round(now - self.started, 2),
                "retained": 5000, "evicted": 5000, "gui_max_gap_ms": round(max(self.ticks), 2),
                "image_cache_bytes": self.ctl.store.image_bytes, "images_evicted": self.ctl.store.images_evicted,
                "gui_p95_gap_ms": round(sorted(self.ticks)[int(len(self.ticks) * .95)], 2)}
            self.checks.append("1000_records_per_second_10_seconds")
            self.prepare_visuals()
        except BaseException:
            self.finish({"ok": False, "error": traceback.format_exc()})

    def prepare_visuals(self):
        self.ctl.clear()
        self.window.setWindowTitle(self.saved_title + " · 调试界面验证（模拟数据）")
        samples = [
            ("RLB9", "OCR", "流程", {"识别文本": "裂隙已被削弱", "判断模式": "包含"}, {"matched": False, "text": "", "control_ports": ["负则"]}),
            ("TYSE", "键盘 1", "流程", {"按键": "1", "执行方式": "单击"}, {"message": "按键发送完成", "control_ports": ["出口"]}),
            ("RLB9", "OCR", "流程", {"识别文本": "裂隙已被削弱"}, {"matched": True, "text": "裂隙已被削弱", "control_ports": ["正则"]}),
            ("H2HV", "键盘", "流程", {"按键": "Alt+C", "执行方式": "单击"}, {"message": "组合键发送完成"}),
            ("N84N", "OCR", "条件判断", {"识别文本": "传送至激活的1级裂隙"}, {"matched": True, "text": "传送至激活的1级裂隙"}),
            ("N84N", "OCR", "自动点击", {"按键": "左键"}, {"error": "模拟鼠标发送失败", "screen_point": [1063, 254]}),
            ("WAIT", "延迟", "流程", {"时长": 1000}, {"cancelled": True, "reason": "用户停止工作流"}),
        ]
        for cid, kind, phase, params, result in samples:
            node = SimpleNamespace(node_id=cid, card_id=cid, node_type=kind, display_name=kind)
            ident = self.ctl.store.begin("界面验证（模拟）", "simulated-visual", node, phase, params)
            if kind == "OCR" and phase != "自动点击":
                self.ctl.store.capture_image(ident, test_frame(result.get("text") or "本次 OCR 未识别到文字"))
            self.ctl.store.finish(ident, result)
        self.ctl.refresh()
        self.ctl.table.selectRow(2)
        self.variants = [(True, 1366, 768), (False, 1366, 768), (True, 2560, 1440), (False, 2560, 1440)]
        self.images = []
        self.visual_sizes = []
        self.next_visual()

    def next_visual(self):
        try:
            if not self.variants:
                self.ctl.dock.setFloating(True)
                self.ctl.dock.resize(1000, 420)
                QTimer.singleShot(150, self.capture_floating)
                return
            self.variant = self.variants.pop(0)
            dark, width, height = self.variant
            self.window.act_dark.blockSignals(True)
            self.window.act_dark.setChecked(dark)
            self.window.act_dark.blockSignals(False)
            self.window.apply_theme(dark)
            self.ctl.apply_theme()
            ratio = self.window.devicePixelRatioF()
            self.window.resize(round(width / ratio), round(height / ratio))
            QTimer.singleShot(150, self.capture_visual)
        except BaseException:
            self.finish({"ok": False, "error": traceback.format_exc()})

    def capture_visual(self):
        try:
            dark, width, height = self.variant
            path = Path(__file__).resolve().parents[2].joinpath(f".xm_analysis/debug_{'dark' if dark else 'light'}_{width}.png")
            screenshot = self.window.grab()
            # Windows reserves frame/taskbar space when a requested size fills the display.
            assert abs(screenshot.width() - width) <= 2 and height - 80 <= screenshot.height() <= height + 2, (width, height, screenshot.size())
            assert self.ctl.table.height() >= 140 and self.ctl.detail.height() >= 70
            assert screenshot.save(str(path))
            self.images.append(str(path))
            self.ctl.show_screenshot(self.ctl.proxy.index(2, 6))
            preview_path = Path(__file__).resolve().parents[2].joinpath(f".xm_analysis/debug_preview_{'dark' if dark else 'light'}_{width}.png")
            assert self.ctl.preview.grab().save(str(preview_path))
            self.images.append(str(preview_path))
            self.ctl.preview.close()
            self.visual_sizes.append({"target": [width, height], "client_pixels": [screenshot.width(), screenshot.height()]})
            self.next_visual()
        except BaseException:
            self.finish({"ok": False, "error": traceback.format_exc()})

    def capture_floating(self):
        try:
            path = Path(__file__).resolve().parents[2].joinpath(".xm_analysis/debug_floating.png")
            assert self.ctl.dock.grab().save(str(path))
            self.images.append(str(path))
            self.ctl.dock.setFloating(False)
            self.window.addDockWidget(Qt.BottomDockWidgetArea, self.ctl.dock)
            self.ctl.dock.close()
            assert not self.ctl.dock.isVisible()
            self.ctl.action.trigger()
            assert self.ctl.dock.isVisible()
            self.checks.append("dark_light_both_resolutions_float_close_reopen")
            self.finish({"ok": True, "checks": self.checks, "performance": self.metrics,
                         "screenshots": self.images, "visual_sizes": self.visual_sizes})
        except BaseException:
            self.finish({"ok": False, "error": traceback.format_exc()})

    def finish(self, result):
        if hasattr(self, "poll"):
            self.poll.stop()
        if hasattr(self, "saved_size"):
            self.window.resize(self.saved_size)
            self.window.setWindowTitle(self.saved_title)
            self.window.act_dark.blockSignals(True)
            self.window.act_dark.setChecked(self.saved_dark)
            self.window.act_dark.blockSignals(False)
            self.window.apply_theme(self.saved_dark)
            self.ctl.apply_theme()
            self.ctl.clear()
            self.ctl.dock.hide()
        Path(__file__).resolve().parents[2].joinpath(".xm_analysis/runtime_debug_tests.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


app = QApplication.instance()
app._af_debug_tests = DebugTestRunner()
app._af_debug_tests.moveToThread(app.thread())
QMetaObject.invokeMethod(app._af_debug_tests, "run", Qt.QueuedConnection)
