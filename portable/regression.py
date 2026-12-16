"""Run stable regression groups with a supplied, freshly packaged editor."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("runtime", type=Path, help="新包 XM_Workflow/runtime/python.exe")
    cli.add_argument("--live", action="store_true", help="增加屏幕外专用窗口原图对照测试")
    args = cli.parse_args()
    py = args.runtime.resolve(strict=True)
    if not (py.parent/"xm_app.py").is_file() or not __debug__ or sys.flags.optimize:
        cli.error("需要包内解释器并开启 Python 断言")
    env = dict(os.environ, XM_UI_TEST_INSTALLED="1", XM_TEST_SOURCE="0", XM_TEST_RUNTIME=str(py),
               XM_PYTHON=sys.executable, QML_DISABLE_DISK_CACHE="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONOPTIMIZE", None)

    def run(exe, *params):
        start = time.monotonic()
        label = " ".join(params)
        p = subprocess.run([exe, "-B", "-X", "utf8", *params], cwd=ROOT, env=env, timeout=450,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
        if p.returncode:
            print(label, p.stdout[-4500:], flush=True)
            raise RuntimeError(f"{label} exited {p.returncode}")
        if "skipped=" in p.stdout or "NO TESTS RAN" in p.stdout:
            raise RuntimeError(f"存在跳过的测试 {label}")
        counts = [s for s in p.stdout.splitlines() if s.startswith(("Ran ", "PASS PrintWindow"))]
        print(f"OK {time.monotonic()-start:.1f}s {label}", *counts, flush=True)

    def desktop():
        for name in ("fusion", "workspaces", "pixels", "recording_panel", "center_layout", "player_watchdog", "yolo_install"):
            run(py, "portable/test_"+name+".py")
        if args.live:
            run(py, "portable/test_pixels.py", "--live")
        for case in sorted((ROOT/"portable").glob("test_*_safety.py")):
            run(py, "portable/"+case.name)

    def knowledge():
        run(sys.executable, "XM卡片知识库/tools/run.py", "--verify")
        run(sys.executable, "xm_mcp/verify_canvas.py")
        run(py, "portable/test_fusion_tools.py")
        run(py, "portable/test_fusion_dialogs.py", "-", "--full")

    run(sys.executable, "portable/quality.py")
    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = [pool.submit(desktop), pool.submit(knowledge),
                 pool.submit(run, sys.executable, "-m", "unittest", "discover", "-s", "xm_mcp", "-t", ".", "-q")]
        for task in tasks:
            task.result()
    print("XM regression complete", flush=True)


if __name__ == "__main__":
    main()
