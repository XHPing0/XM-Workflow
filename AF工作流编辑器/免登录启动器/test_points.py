"""Check all points gates inside the editor; no training or build worker is launched."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog
from diaoyong import api
from mainapp.zujian import point_consume, yolo_kit
from mainapp.zujian.yolo_workbench import PageTrain, _PageTrain, YoloWorkbenchDialog
from mainapp.zujian.package_dialog import PackageExeDialog
from mainapp.zujian.pathfinding_recording import PathfindingRecordingDialog


def run():
    here = Path(__file__).resolve().parent
    source = ast.parse((here / "offline_start.py").read_text(encoding="utf-8"))
    patches = [node for node in ast.walk(source) if isinstance(node, ast.Assign)
               and any(isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                       and target.value.id == "point_consume" for target in node.targets)]
    assert len(patches) == 2

    def forbidden_charge(*args, **kwargs):
        raise AssertionError("Features must not query, charge, or show a points result")

    saved = (api.make_client, api.consume_point, point_consume.current_token,
             point_consume._info, point_consume._warn, yolo_kit.KitJob,
             QMessageBox.warning, QInputDialog.getText)
    starts, warnings, results = [], [], []

    class Sink:
        def __getattr__(self, name):
            return lambda *args, **kwargs: None

    class Job:
        def __init__(self, python):
            assert python == "test-python"

        def start(self, job, **callbacks):
            starts.append(job)
            return False  # Exercise startup without a real training worker.

        def result(self):
            return {"ok": False, "error": "test-worker-not-started"}

    try:
        api.make_client = api.consume_point = point_consume.current_token = forbidden_charge
        point_consume._info = point_consume._warn = forbidden_charge
        yolo_kit.KitJob = Job
        QMessageBox.warning = lambda *args: warnings.append(args)
        for key in (point_consume.FEATURE_PACK, point_consume.FEATURE_YOLO,
                    point_consume.FEATURE_RECORD, "unlisted-feature"):
            assert point_consume.consume(None, key) == (True, {})
            assert point_consume.show_result(None, key, {"deducted": 1}, ok=False) is None
        package = SimpleNamespace(_pack_points={"deducted": 1})
        assert PackageExeDialog._consume_pack_points(package) is True
        assert package._pack_points == {}
        PackageExeDialog._report_pack_points(package, True)
        page = SimpleNamespace(_points_data={})
        assert PageTrain._consume_points(page) == (True, {})
        _PageTrain._report_points(page, True)
        _PageTrain._report_points(page, False)

        wb = SimpleNamespace(ds=object(), kit_ok=lambda: True, kit_state={"python": "test-python"})
        page = SimpleNamespace(runner=None, wb=wb, _build_job=lambda: {"task": "train"},
            _consume_points=lambda: PageTrain._consume_points(None), _set_busy=lambda value: None,
            _finish=results.append, _kit_need_msg=lambda: "kit missing",
            logw=Sink(), lbl_stage=Sink(), btn_start=Sink(), btn_cancel=Sink(), stack=Sink(),
            _bridge=SimpleNamespace(event=Sink(), log=Sink()))
        _PageTrain._start(page)
        assert starts == [{"task": "train"}] and len(results) == 1
        assert page._points_data == {}
        page.runner = None
        wb.ds = None
        _PageTrain._start(page)
        wb.ds = object()
        wb.kit_ok = lambda: False
        _PageTrain._start(page)
        assert len(warnings) == 2 and len(starts) == 1
        wb.kit_ok = lambda: True
        page._build_job = lambda: None
        _PageTrain._start(page)
        assert len(starts) == 1

        with TemporaryDirectory(prefix="af-points-test-") as directory:
            image = QImage(2, 2, QImage.Format_ARGB32)
            image.fill(0)
            QInputDialog.getText = lambda *args, **kwargs: ("points_test_map", True)
            saved_maps = []
            recorder = SimpleNamespace(
                _stitcher=SimpleNamespace(render_with_origin=lambda: (image, 0, 0)),
                _card_dir=lambda: directory, _write_node_params=lambda *args: saved_maps.append(args),
                lbl_rec_status=Sink(), btn_rec_save=Sink(), _notify_saved=lambda *args: None,
                _report_record_points=lambda ok: PathfindingRecordingDialog._report_record_points(recorder, ok))
            PathfindingRecordingDialog._on_record_save(recorder)
            assert len(saved_maps) == 1 and QImage(saved_maps[0][1]).size() == image.size()
            assert recorder._record_points == {}
            recorder._stitcher.render_with_origin = lambda: (None, 0, 0)
            PathfindingRecordingDialog._on_record_save(recorder)
            assert len(warnings) == 3 and len(saved_maps) == 1
    finally:
        (api.make_client, api.consume_point, point_consume.current_token,
         point_consume._info, point_consume._warn, yolo_kit.KitJob,
         QMessageBox.warning, QInputDialog.getText) = saved

    app = QApplication.instance()
    dialog = YoloWorkbenchDialog(app._af_main_window)
    training_page = next(page for page in dialog.pages if isinstance(page, PageTrain))
    assert training_page._consume_points() == (True, {})
    dialog.deleteLater()
    result = {"points_gates_removed": ["pack", "yolo", "record"], "account_or_charge_requests": 0,
              "training_worker_boundary_reached": True, "missing_dataset_still_blocked": True,
              "missing_kit_still_blocked": True, "invalid_job_still_blocked": True,
              "workbench_constructed": True, "real_training_executed": False,
              "package_gate_passed": True, "recording_png_saved": True,
              "empty_map_still_blocked": True}
    (here / "积分验证结果.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    run()
