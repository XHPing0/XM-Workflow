"""Exercise the packaged run center with synthetic events and no editor library or devices."""
import json
import os
from pathlib import Path
from time import monotonic, sleep
from types import SimpleNamespace

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QWidget

from diaoyong.server_config import APP_VERSION
from mainapp.script_engine import EngineEvent
from mainapp.xm_control.center import RunCenter
from mainapp.xm_control.performance import Performance
from mainapp.xm_control.run_overview import RunIndex
from mainapp.xm_control.trace import Trace


def check_layout(panel, size):
    panel.resize(*size)
    QApplication.processEvents()
    title = panel.findChild(QLabel, "title")
    assert title.geometry().right() < panel.picker.geometry().left()
    assert title.fontMetrics().horizontalAdvance(title.text()) <= title.width()
    assert panel.tabs.tabRect(3).right() < panel.tabs.width()
    assert panel.tabs.geometry().right() < panel.perf.geometry().left()
    for button in panel.findChildren(QPushButton):
        assert panel.rect().contains(button.geometry()), button.text()
        assert button.fontMetrics().horizontalAdvance(button.text()) <= button.width(), button.text()
    shot = panel.grab()
    assert not shot.isNull() and shot.deviceIndependentSize().width() >= panel.width() - 1
    return [panel.width(), panel.height(), shot.width(), shot.height()]


def main():
    app = QApplication([])
    font_path = Path(os.environ.get("WINDIR", "C:/Windows"))/"Fonts/msyh.ttc"
    if font_path.is_file():
        key = QFontDatabase.addApplicationFont(str(font_path))
        app.setFont(QFont(QFontDatabase.applicationFontFamilies(key)[0], 10))
    trace, overview, perf = Trace(), RunIndex(), Performance()
    manager = SimpleNamespace(session_by_id=lambda sid: None)
    controls = SimpleNamespace(window=QWidget(), manager=manager, performance=perf, overview=overview,
                               recordings=SimpleNamespace(active=None),
                               incidents=SimpleNamespace(query=lambda **kw: dict(total=0, incidents=[])))

    def send(event):
        perf.observe(event)
        overview.observe(trace.observe(event), manager)

    sid, name = "1"*32, "合成工作流"
    for i in range(10000):
        send(EngineEvent("node_finished", name, sid, "RUNNING", str(i%256 + 2), seq=i+1, t_ms=i,
                         invocation_id=str(i+1), details=dict(node_type="延迟", duration_ms=i%50+1)))
    send(EngineEvent("state", name, sid, "COMPLETED", seq=10001, t_ms=10000))
    panel = RunCenter(controls)
    gaps = []

    def wait(predicate):
        before = monotonic()
        end = before + 6
        while monotonic() < end:
            app.processEvents()
            now = monotonic()
            gaps.append((now-before)*1000)
            before = now
            if predicate():
                return
            sleep(.01)
        raise TimeoutError(panel.note.text())

    try:
        panel.period.setCurrentIndex(2)
        panel.show()
        wait(lambda: panel.data.get("session_id") == sid)
        assert panel.data["metrics"]["retained"] == 8192 and panel.data["metrics"]["truncated"]
        assert len(panel.rows) == 80 and panel.data["event_count"] == 10001
        panel.tabs.setCurrentIndex(1)
        assert len(panel.rows) == 20 and not panel.commands["stop"].isEnabled()
        sizes = [check_layout(panel, size) for size in ((1010,670), (785,550))]
        panel.follow.setChecked(False)
        wait(lambda: panel.data.get("session_id") == sid)
        for n in range(12):
            send(EngineEvent("state", name, f"{n+20:032x}", "COMPLETED", seq=1, t_ms=0))
        wait(lambda: "SESSION_MISMATCH" in panel.note.text())
        assert panel.picker.currentIndex() == -1 and not panel.data.get("session_id")
        assert not panel.rows and not any(b.isEnabled() for b in panel.commands.values())
        panel.follow.setChecked(True)
        wait(lambda: panel.data.get("session_id") == f"{31:032x}")
        print(json.dumps(dict(version=APP_VERSION, scale=panel.devicePixelRatioF(), sizes=sizes,
                              max_pump_gap_ms=round(max(gaps),2), retained_samples=8192,
                              retained_events=80, eviction="no implicit switch", passed=True)))
    finally:
        panel.hide()
        panel.shutdown()
        app.processEvents()


if __name__ == "__main__":
    main()
