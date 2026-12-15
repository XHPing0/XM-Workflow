"""Native combination controls. Member checkboxes invert only valid observations."""
from PySide6.QtWidgets import QComboBox, QGridLayout, QLabel, QSpinBox, QWidget

from mainapp.script_engine.combination import OPERATORS, RANGES, validate


class CombinationPanel(QWidget):
    def __init__(self, params, changed, parent=None):
        super().__init__(parent)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        self.mode = QComboBox()
        for key, label in OPERATORS.items():
            self.mode.addItem(label, key)
        self.mode.setCurrentIndex(max(0, self.mode.findData(params.get("operator", "all"))))
        grid.addWidget(QLabel("判断方式"), 0, 0)
        grid.addWidget(self.mode, 0, 1)
        self.numbers = {}
        labels = ["至少命中", "连续新帧", "持续毫秒", "时序窗口毫秒", "间隔毫秒", "总超时毫秒"]
        for i, (key, (lo, hi, default)) in enumerate(RANGES.items(), 1):
            control = QSpinBox()
            control.setRange(lo, hi)
            control.setValue(int(params.get(key, default)))
            control.valueChanged.connect(changed)
            self.numbers[key] = control
            grid.addWidget(QLabel(labels[i-1]), i//2, i%2*2)
            grid.addWidget(control, i//2, i%2*2+1)
        self.mode.currentIndexChanged.connect(self._refresh)
        self.mode.currentIndexChanged.connect(changed)
        grid.addWidget(QLabel("勾选成员可取反。采集失败时不会因取反而命中。"), 4, 0, 1, 4)
        self._refresh()

    def _refresh(self):
        op = self.mode.currentData()
        self.numbers["min_hits"].setEnabled(op == "at_least")
        self.numbers["sequence_window_ms"].setEnabled(op == "sequence")
        for key in ("confirm_frames", "hold_ms"):
            self.numbers[key].setEnabled(op != "sequence")

    def values(self, flags, previous):
        op = self.mode.currentData()
        params = {}
        params.update(operator=op, negate=list(flags),
                      min_hits=self.numbers["min_hits"].value() if op == "at_least" else 1,
                      confirm_frames=self.numbers["confirm_frames"].value() if op != "sequence" else 1,
                      hold_ms=self.numbers["hold_ms"].value() if op != "sequence" else 0,
                      sequence_window_ms=self.numbers["sequence_window_ms"].value(),
                      interval_ms=self.numbers["interval_ms"].value(), timeout_ms=self.numbers["timeout_ms"].value())
        if flags:
            validate(params, len(flags))
        defaults = {key: r[2] for key, r in RANGES.items()}
        defaults.update(operator="all", negate=[False] * len(flags))
        return {k: v for k, v in params.items() if v != defaults[k] or k in previous}
