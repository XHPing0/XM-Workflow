"""Run with the editor's runtime/python.exe. All settings, kits and downloads are isolated."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import URLError
from zipfile import ZipFile, ZipInfo

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication, QFileDialog
from mainapp.zujian import app_settings, lang_table, yolo_install as setup, yolo_kit
from mainapp.zujian.yolo_workbench import YoloKitDialog


def zipped(entries):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for name, data in entries:
            z.writestr(name, data)
    return buf.getvalue()


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Response(io.BytesIO):
    status = 200

    def __init__(self, data, content_type="application/octet-stream"):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data)), "Content-Type": content_type}


class Installation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="XM 训练测试 ")
        self.addCleanup(folder.cleanup)
        self.parent = Path(folder.name)
        self.zip = self.parent / "kit.zip"
        self.data = zipped([("python.exe", b"fixture"), ("weights/yolo11n.pt", b"11"),
                            ("weights/yolo26n.pt", b"26"), ("cpu/torch.py", b""),
                            ("python311._pth", b".\ncpu\n"), ("xm-yolo-kit.json", b"{}")])
        self.zip.write_bytes(self.data)
        self.parts = {"kit.zip.001": self.data[:100], "kit.zip.002": self.data[100:]}
        self.manifest = dict(name=self.zip.name, size=len(self.data), version="1.0.0",
                             unpacked=1000, sha256=digest(self.data), parts=[
                                 dict(name=n, size=len(d), sha256=digest(d)) for n, d in self.parts.items()])
        self.calls = []
        self.patcher(app_settings, "settings_path", return_value=str(self.parent / "test.ini"))
        self.patcher(lang_table, "_CUR_LANG", "zh_CN")
        self.patcher(setup, "_manifest", return_value=self.manifest)
        self.open = self.patcher(setup, "build_opener").return_value.open
        self.open.side_effect = self.download
        self.probe = self.patcher(yolo_kit, "check_kit", side_effect=self.good)

    def patcher(self, obj, key, *args, **kwargs):
        stub = patch.object(obj, key, *args, **kwargs)
        self.addCleanup(stub.stop)
        return stub.start()

    def download(self, req, timeout):
        name = req.full_url.rsplit("/", 1)[-1]
        self.calls.append((req.host, name))
        return Response(self.parts[name])

    @staticmethod
    def good(path, **kwargs):
        py = yolo_kit.find_kit_python(path)
        assert py and Path(py).read_bytes() == b"fixture"
        return dict(ok=True, python=py, torch="2.11.0", ultralytics="8.4.37", device="CPU")

    def clean(self):
        self.assertFalse(list(self.parent.glob(".xm-*")))
        self.assertFalse((self.parent / "yolo_kit").exists())

    def test_package_pins_and_languages(self):
        data = json.loads(Path(setup.__file__).with_name("yolo_kit_manifest.json").read_text("utf-8"))
        self.assertEqual(sum(p["size"] for p in data["parts"]), data["size"])
        self.assertEqual(data["sha256"], "bccb7c0cd2f073ac4238916b5b23396fa5efa3dd66c1d9ef5ac13048fc81d264")
        for i, part in enumerate(data["parts"], 1):
            self.assertEqual(part["name"], f"{data['name']}.{i:03d}")
            self.assertEqual(len(bytes.fromhex(part["sha256"])), 32)
        for lang, table in lang_table._TEXTS.items():
            for key in lang_table._ZH_CN:
                if key.startswith("yl_kit_"):
                    self.assertIn(key, table, lang)
                    table[key].format(torch="2", ultra="8", dev="CPU", done=1, total=2,
                                      gib=1, path="D", errors="error", err="err", source="A", name="file")
            self.assertNotIn("yl_kit_open_page", table)

    def test_failover_on_outage_corruption_truncation_and_html(self):
        for problem in ("offline", "corrupt", "truncated", "html"):
            with self.subTest(problem=problem):
                def respond(req, timeout):
                    original = self.download(req, timeout)
                    if req.host == "gitee.com":
                        return original
                    if problem == "offline":
                        raise URLError("offline")
                    if problem == "html":
                        return Response(original.getvalue(), "text/html")
                    if problem == "truncated":
                        original.truncate(10)
                        return original
                    return Response(b"x" * len(original.getvalue()))

                self.calls.clear()
                self.open.side_effect = respond
                dest = self.parent / problem
                dest.mkdir()
                state = setup.install(dest)
                self.assertTrue(Path(state["python"]).is_file())
                self.assertEqual(Path(state["path"]), dest / "yolo_kit")
                self.assertEqual([c[0] for c in self.calls], ["github.com", "gitee.com", "gitee.com"])
                self.assertFalse(list(dest.glob(".xm-*")))

    def test_mid_download_switch_and_return_to_primary(self):
        def respond(req, timeout):
            response = self.download(req, timeout)
            if req.host == "gitee.com" and req.full_url.endswith("002"):
                raise TimeoutError
            return response
        self.open.side_effect = respond
        setup.install(self.parent, gitee_first=True)
        self.assertEqual(self.calls, [("gitee.com", "kit.zip.001"), ("gitee.com", "kit.zip.002"),
                                      ("github.com", "kit.zip.002")])

    def test_both_sources_failed(self):
        self.open.side_effect = URLError("offline")
        with self.assertRaises(RuntimeError) as error:
            setup.install(self.parent)
        self.assertIn("GitHub", str(error.exception))
        self.assertIn("Gitee", str(error.exception))
        self.assertEqual(self.open.call_count, 2)
        self.probe.assert_not_called()
        self.clean()

    def test_whole_archive_hash_required_before_execution(self):
        self.manifest["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            setup.install(self.parent)
        self.probe.assert_not_called()
        self.clean()

    def test_redirect_allowlist(self):
        for base in ("https://release-assets.githubusercontent.com/a", "https://foruda.gitee.com/b"):
            setup._check_url(base)
        for url in ("http://github.com/x", "https://gitee.com.example.org", "https://gitee.com:8080",
                    "file:///c:/windows", "https://127.0.0.1", "https://test@gitee.com"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                setup._Redirect().redirect_request(None, None, 302, "", {}, url)

    def test_cancellation_does_not_fallback_or_publish(self):
        for phase in ("download", "verify", "extract", "check"):
            with self.subTest(phase=phase):
                self.calls.clear()
                event = threading.Event()
                def report(stage, done, total, source):
                    if stage == phase and (done or not total):
                        event.set()
                with self.assertRaises(setup.Cancelled):
                    setup.install(self.parent, cancel=event.is_set, progress=report)
                self.assertFalse(any(host == "gitee.com" for host, _ in self.calls))
                self.clean()

    def test_no_disk_space_or_existing_target(self):
        with patch.object(setup.shutil, "disk_usage") as usage:
            usage.return_value.free = 0
            with self.assertRaises(OSError):
                setup.install(self.parent)
        target = self.parent / "yolo_kit"
        target.mkdir()
        old = target / "original.txt"
        old.write_bytes(b"do not replace")
        with self.assertRaises(FileExistsError):
            setup.install(self.parent)
        self.assertEqual(old.read_bytes(), b"do not replace")
        self.open.assert_not_called()
        self.probe.assert_not_called()

    def test_bad_zip_paths_and_links(self):
        link = ZipInfo("symlink")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for name in ("../escape", r"..\escape", "C:/a", "/absolute", "x:stream", "con.txt", "a./x", link):
            with self.subTest(name=name):
                bad = self.parent / "bad.zip"
                bad.write_bytes(zipped([("python.exe", b"fixture"), (name, b"bad")]))
                with self.assertRaises(ValueError):
                    setup.install(self.parent, archive=bad)
                self.assertFalse((self.parent / "escape").exists())
                self.clean()
        self.probe.assert_not_called()

    def test_local_archive_and_first_part(self):
        first = self.parent / "kit.zip.001"
        first.write_bytes(self.parts["kit.zip.001"])
        with self.assertRaisesRegex(ValueError, "002"):
            setup.install(self.parent, archive=first)
        self.clean()
        first.with_suffix(".002").write_bytes(self.parts["kit.zip.002"])
        result = setup.install(self.parent, archive=first)
        self.assertTrue(Path(result["python"]).exists())
        legacy = self.parent / "legacy.zip"
        legacy.write_bytes(zipped([("wrapper/python/python.exe", b"fixture")]))
        other = self.parent / "other"
        other.mkdir()
        result = setup.install(other, archive=legacy)
        self.assertEqual(Path(result["python"]), other / "yolo_kit/python/python.exe")
        self.open.assert_not_called()

    def test_failed_probe_leaves_no_installed_kit(self):
        self.probe.side_effect = lambda *a, **k: dict(ok=False, detail="no_torch")
        with self.assertRaisesRegex(RuntimeError, "PyTorch"):
            setup.install(self.parent, archive=self.zip)
        self.clean()

    def test_cuda_uses_verified_wheels_and_separate_directory(self):
        wheel = zipped([("torch/cuda.py", b"fixture")])
        self.patcher(setup, "CUDA_WHEELS", (("cuda.whl", len(wheel), digest(wheel)),))
        self.parts["cuda.whl"] = wheel
        self.probe.side_effect = lambda path, **kw: dict(self.good(path), cuda=True)
        result = setup.install(self.parent, archive=self.zip, cuda=True)
        root = Path(result["path"])
        self.assertEqual(root.name, "yolo_kit_cuda128")
        self.assertTrue((root / "cuda/torch/cuda.py").exists())
        self.assertFalse((root / "cpu").exists())
        self.assertEqual((root / "python311._pth").read_text("ascii").splitlines(), [".", "cuda"])
        self.assertEqual(self.calls, [("download.pytorch.org", "cuda.whl")])

    def test_dialog_selects_once_saves_only_success_and_reopens(self):
        app = QApplication.instance() or QApplication([])
        previous = str(self.parent / "old")
        self.assertTrue(yolo_kit.save_kit_path(previous))
        dlg = YoloKitDialog()
        dlg.show()
        picker = self.patcher(QFileDialog, "getExistingDirectory", return_value=str(self.parent))
        ready = []
        dlg.kitReady.connect(ready.append)
        dlg.btn_install.click()
        self.assertTrue(dlg._busy)
        self.assertFalse(dlg.btn_install.isEnabled())
        self.assertEqual(yolo_kit.load_kit_path(), previous)
        self.wait(app, dlg)
        picker.assert_called_once()
        self.assertEqual(len(ready), 1)
        self.assertEqual(yolo_kit.load_kit_path(), str(self.parent / "yolo_kit"))
        self.assertTrue(dlg.btn_install.isEnabled())
        dlg.btn_install.click()
        self.wait(app, dlg)
        self.assertIn("已存在", dlg.lbl_dl.text())
        self.assertEqual(yolo_kit.load_kit_path(), ready[0]["path"])
        dlg.close()
        other = YoloKitDialog()
        self.wait(app, other)
        self.assertEqual(other.edit_path.text(), ready[0]["path"])
        self.assertIn("已就绪", other.lbl_state.text())
        other.close()

    def test_dialog_reject_and_cancel_preserve_configuration(self):
        app = QApplication.instance() or QApplication([])
        previous = str(self.parent / "old")
        yolo_kit.save_kit_path(previous)
        self.patcher(QFileDialog, "getExistingDirectory", return_value=str(self.parent))
        def hold(path, **kwargs):
            while not kwargs["cancel"]():
                time.sleep(.005)
            raise setup.Cancelled()
        self.patcher(setup, "install", side_effect=hold)
        for closing in (False, True):
            dlg = YoloKitDialog()
            dlg.show()
            dlg.btn_install.click()
            dlg._progress("cuda", 2400000000, 2753148611, "PyTorch")
            self.assertEqual(dlg.progress.value(), 87)
            dlg.reject() if closing else dlg.btn_close.click()
            self.wait(app, dlg)
            self.assertEqual(yolo_kit.load_kit_path(), previous)
            self.assertEqual(dlg.isVisible(), not closing)
            dlg.close()

    def test_existing_directory_and_manual_entry(self):
        app = QApplication.instance() or QApplication([])
        existing = self.parent / "existing"
        existing.mkdir()
        (existing / "python.exe").write_bytes(b"fixture")
        dlg = YoloKitDialog()
        dlg.show()
        self.patcher(QFileDialog, "getExistingDirectory", return_value=str(existing))
        dlg.btn_dir.click()
        self.wait(app, dlg)
        self.assertEqual(yolo_kit.load_kit_path(), str(existing))
        other = self.parent / "another"
        other.mkdir()
        (other / "python.exe").write_bytes(b"fixture")
        dlg.edit_path.selectAll()
        dlg.edit_path.insert(str(other))
        dlg.btn_close.click()
        self.wait(app, dlg)
        self.assertEqual(yolo_kit.load_kit_path(), str(other))
        self.assertFalse(dlg.isVisible())
        self.open.assert_not_called()

    def test_dialog_settings_failure_does_not_report_ready(self):
        app = QApplication.instance() or QApplication([])
        dlg = YoloKitDialog()
        dlg.show()
        self.patcher(QFileDialog, "getExistingDirectory", return_value=str(self.parent))
        self.patcher(app_settings, "update_setting", return_value=True)
        ready = []
        dlg.kitReady.connect(ready.append)
        dlg.btn_install.click()
        self.wait(app, dlg)
        self.assertIn("保存失败", dlg.lbl_dl.text())
        self.assertTrue((self.parent / "yolo_kit/python.exe").is_file())
        self.assertFalse(ready)
        dlg.close()

    def wait(self, app, dlg):
        limit = time.monotonic() + 5
        while dlg._busy and time.monotonic() < limit:
            app.processEvents()
            time.sleep(.005)
        self.assertFalse(dlg._busy)


if __name__ == "__main__":
    unittest.main(verbosity=2)
