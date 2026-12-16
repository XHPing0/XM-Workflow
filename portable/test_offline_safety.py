"""Exercise a temporary editor and local engine with Python Internet connections denied."""
import os
from pathlib import Path
import runpy
import sys
import unittest

RUNTIME = Path(sys.executable).resolve().parent
ROOT = Path(__file__).resolve().parents[1]


class LocalStartup(unittest.TestCase):
    def test_local(self):
        if os.getenv("XM_UI_TEST_INSTALLED") != "1":
            self.fail("Run with XM_UI_TEST_INSTALLED=1 and the packaged interpreter")
        self.assertTrue((RUNTIME / "xm_app.py").exists())
        attempted = []

        def deny(event, args):
            if event in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto"):
                attempted.append(event)
                raise PermissionError("Network disabled during startup test")

        os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
        sys.addaudithook(deny)
        sys.path.insert(0, str(RUNTIME))
        sys.argv[:] = [str(RUNTIME/"xm_app.py"), "--self-test"]
        with self.assertRaises(SystemExit) as context:
            runpy.run_path(sys.argv[0], run_name="__main__")
        self.assertEqual(context.exception.code, 0)
        self.assertEqual(attempted, [])
        self.assertFalse((RUNTIME/"diaoyong").exists())
        self.assertFalse((RUNTIME/"mainapp/zujian/point_consume.py").exists())
        self.assertFalse(any(name.startswith("diaoyong") for name in sys.modules))
        self.assertIn("COMPLETED", (RUNTIME/"XM自检日志.txt").read_text("utf8"))


if __name__ == "__main__":
    unittest.main()
