"""1080p/10 Hz paired benchmark. Prefer the portable runtime's own XM modules."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace

if not (Path(sys.executable).parent/"xm_app.py").is_file():
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"XM源码"))
from PySide6.QtGui import QImage, QColor
from PySide6 import __version__ as qt_version
from mainapp.script_engine.telemetry import RunClock
from mainapp.script_engine.framehub import FrameHub, Source
from mainapp.xm_control.performance import statistics, Performance
from mainapp.xm_control.recorder import Recorder
from mainapp.xm_control.history import Library, options
from mainapp.xm_control.probe import Probe
from mainapp.xm_control.frames import Frame
from mainapp.script_engine.events import EngineEvent
from diaoyong.server_config import APP_VERSION


def main(args, path):
    rgb = QImage(1920, 1080, QImage.Format_RGB32)
    rgb.fill(QColor("#223344"))
    rgb.setPixelColor(200, 170, QColor("#12AB34"))
    probe = Probe(path)
    params = {"颜色": "#12AB34", "识别范围": "100,100,256,128", "正则点击": True}
    clock = RunClock()
    source = Source((1, "synthetic"), (101, "sample"), (0, 0, 1920, 1080), 96,
                    "client", lambda: (rgb, "QImage 1080p"))
    session = SimpleNamespace(session_id="fixed", plan=None, clock=clock, framehub=FrameHub(clock.start))
    stat = Performance()
    recorder = Recorder(Library(path), session, source, options((1920, 1080), mode="ring"))
    recorder.start(capture=False)
    if not recorder.ready.wait(3):
        raise TimeoutError("encoder unavailable")
    meta = dict(version=APP_VERSION, python=sys.version, qt=qt_version, os=platform.platform(),
                cpu=platform.processor(), capture="1920x1080 RGB32, 96dpi, 10Hz, CPU color, JPEG 85",
                dpi=96,hz=10,nodes=1,model="single color, CPU",gpu_measurement=None,
                method="paired capture to inert request with telemetry. Ring 30s. No desktop or input.",
                warmup=args.warmup, seconds=args.seconds, rounds=args.rounds)
    print(json.dumps(meta, ensure_ascii=False), flush=True)

    def tick(enabled, seq):
        now = time.perf_counter_ns()
        frame = session.framehub.get(source)[0]
        if enabled and not recorder.sample(frame):
            if recorder.done.is_set():
                raise RuntimeError(recorder.summary())
        sample = Frame(frame.crop((100, 100, 256, 128)), [100, 100, 256, 128], "synthetic")
        response = probe.test(sample, "颜色", params, annotate=False)
        if not response["matched"] or response["external_actions_executed"]:
            raise RuntimeError("invalid input probe")
        event = EngineEvent("node_finished", "固定帧", "fixed", "RUNNING", "2", seq=seq,
                            t_ms=frame.captured_ms, invocation_id=str(seq),
                            details=dict(node_type="颜色", matched=True, frame_id=frame.frame_id,
                                         stream_id=frame.stream_id, recognition_ms=response["elapsed_ms"]))
        stat.observe(event)
        if enabled:
            recorder.observe(event)
        dry_request = (frame.frame_id, response["point"])
        if not dry_request[1]:
            raise RuntimeError("missing action point")
        return (time.perf_counter_ns()-now)/1e6

    samples, pairs, count, late = [], [], 0, 0
    try:
        for trial in range(args.rounds+1):
            seconds = args.seconds if trial else args.warmup
            values = {True: [], False: []}
            start = time.monotonic()
            for n in range(round(10 * seconds)):
                if time.monotonic()-start > (n+1)/10:
                    late += 1
                for enabled in ((True, False) if n % 2 else (False, True)):
                    values[enabled].append(tick(enabled, count))
                count += 1
                time.sleep(max(0, start+(n+1)/10-time.monotonic()))
            if trial:
                on, off = statistics(values[True]), statistics(values[False])
                pairs.append((off["p95_ms"], on["p95_ms"]))
                samples.append(dict(on=values[True], off=values[False]))
                print(json.dumps(dict(trial=trial, off=off, on=on, dropped=recorder.dropped)), flush=True)
    finally:
        recorder.stop()
        if not recorder.done.wait(10):
            raise TimeoutError("encoder blocked")
        session.framehub.close()
    off, on = (median(x) for x in zip(*pairs))
    limit = 3 if off < 20 else .15*off
    ok = (on-off <= limit and (recorder.dropped+late)/count <= .01 and
          recorder.info["status"] == "ready" and recorder.info["frames"] > 0)
    result = dict(off=off, on=on, limit=limit, scheduled=count, dropped=recorder.dropped,
                  late=late, retained=recorder.info["frames"], passed=ok)
    print(json.dumps(result), flush=True)
    if args.out:
        with Path(args.out).open("x", encoding="utf-8") as stream:
            json.dump(dict(env=meta, samples=samples, result=result), stream)
    return 0 if ok else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--warmup", type=float, default=30)
    parser.add_argument("--seconds", type=float, default=300)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--out")
    with TemporaryDirectory(prefix="xm-ring-") as temp:
        sys.exit(main(parser.parse_args(), Path(temp)))
