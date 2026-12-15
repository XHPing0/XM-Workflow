"""Paired Windows benchmark on generated pixels. No real input, screen or workflow access."""
import argparse
import json
from pathlib import Path
import platform
import statistics as stats
import sys
import time

if __name__ == "__main__" and not (Path(sys.executable).parent / "xm_app.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "XM源码"))

from PySide6.QtGui import QImage, QColor
from PySide6 import __version__ as qt_version
from mainapp.script_engine.events import EngineEvent
from mainapp.xm_control.frames import Frame
from mainapp.xm_control.performance import Performance, statistics
from mainapp.xm_control.probe import Probe
from diaoyong.server_config import APP_VERSION


def run(args):
    image = QImage(1920, 1080, QImage.Format_RGB32)
    image.fill(QColor("#223344"))
    image.setPixelColor(200, 170, QColor("#12AB34"))
    probe = Probe(Path.cwd())
    params = {"颜色": "#12AB34", "识别范围": "100,100,256,128", "正则点击": True}
    perf = Performance()
    info = dict(version=APP_VERSION, os=platform.platform(), python=sys.version, qt=qt_version,
                cpu=platform.processor(), capture="QImage RGB32 1920x1080, ROI 256x128, 1:1, no GPU",
                dpi=96,nodes=1,model="single color, CPU",gpu_measurement=None,
                warmup_s=args.warmup, rounds=args.rounds, seconds=args.seconds, hz=args.hz,
                method="Alternating pairs, fixed image copy to recorded action request, no hardware")
    print(json.dumps(info, ensure_ascii=False), flush=True)
    def sample(on, index):
        perf.enabled = on
        t = time.perf_counter_ns()
        frame = Frame(image.copy(), [0, 0, 1920, 1080], "synthetic")
        result = probe.test(frame, "颜色", params, annotate=False)
        if not result["matched"] or result["external_actions_executed"]:
            raise RuntimeError("synthetic probe failed")
        event = EngineEvent("node_finished", "固定帧", "comparison", "RUNNING", "2",
                            details={"node_type":"颜色", "matched":True, "recognition_ms":result["elapsed_ms"],
                                     "duration_ms":result["elapsed_ms"], "frame_id":frame.frame_id},
                            invocation_id=str(index))
        perf.observe(event)
        request = ("dry_run", frame.frame_id, result["point"])
        if not request[2]:
            raise RuntimeError("missing target")
        return (time.perf_counter_ns()-t)/1e6

    deltas, raw = [], []
    for n in range(args.rounds+1):
        seconds = args.seconds if n else args.warmup
        values = {True:[], False:[]}
        started = time.monotonic()
        step = 0
        while time.monotonic()-started < seconds:
            for enabled in ((True, False) if step % 2 else (False, True)):
                values[enabled].append(sample(enabled, step))
            step += 1
            time.sleep(max(0, started+step/args.hz-time.monotonic()))
        if n:
            off, on = statistics(values[False]), statistics(values[True])
            delta = on["p95_ms"] - off["p95_ms"]
            deltas.append((off["p95_ms"], on["p95_ms"]))
            print(json.dumps(dict(trial=n, off=off, on=on, delta_ms=delta)), flush=True)
            raw.append({"off":values[False], "on":values[True]})
    baseline, enabled = (stats.median(series) for series in zip(*deltas))
    limit = 1 if baseline < 20 else .05*baseline
    passed = enabled - baseline <= limit
    result = {"off_p95":baseline,"on_p95":enabled,"limit_ms":limit,"passed":passed}
    print(json.dumps(result),flush=True)
    if args.out:
        with Path(args.out).open("x", encoding="utf-8") as stream:
            json.dump({"env":info,"samples":raw,"result":result}, stream, ensure_ascii=False)
    return 0 if passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--warmup", type=float, default=30)
    parser.add_argument("--seconds", type=float, default=300)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--hz", type=int, default=10)
    parser.add_argument("--out")
    sys.exit(run(parser.parse_args()))
