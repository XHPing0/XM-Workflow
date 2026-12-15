"""Cooperative card-boundary breakpoints, scoped to a workflow session."""
import contextvars
from contextlib import contextmanager
from dataclasses import dataclass
import functools
import itertools
import threading
import time

from PySide6.QtCore import QEvent, QObject, QTimer, Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel, QMenu, QPushButton


_FRAME = contextvars.ContextVar('af_breakpoint_frame', default=None)
_GATE = contextvars.ContextVar('af_breakpoint_gate', default=None)


@dataclass
class WaitingCard:
    ident: int
    node: object
    record: int
    phase: str
    continuation: bool = False


class DebugGate:
    def __init__(self, session, controller):
        self.session, self.controller = session, controller
        self.condition = threading.Condition(threading.RLock())
        self.ids = itertools.count(1)
        self.active = set()
        self.waiting = {}
        self.paused = False
        self.cancelled = False
        self.permit = None
        self.frozen_at = None
        self.frozen_total = 0.0

    def _freeze(self):
        if self.paused and not self.active and self.permit is None and self.frozen_at is None:
            self.frozen_at = time.monotonic()

    def _thaw(self):
        if self.frozen_at is not None:
            self.frozen_total += time.monotonic() - self.frozen_at
            self.frozen_at = None

    def excluded_time(self):
        with self.condition:
            return self.frozen_total + (time.monotonic() - self.frozen_at if self.frozen_at is not None else 0)

    def snapshot(self):
        with self.condition:
            return self.paused, len(self.active), self.permit, list(self.waiting.values())

    def resume(self):
        with self.condition:
            self._thaw()
            self.paused = False
            self.permit = None
            self.condition.notify_all()

    def step(self, ident):
        with self.condition:
            if not self.paused or self.active or self.permit is not None or ident not in self.waiting:
                return False
            self._thaw()
            self.permit = ident
            self.condition.notify_all()
            return True

    def cancel(self):
        with self.condition:
            self.cancelled = True
            self._thaw()
            self.condition.notify_all()

    def _input_details(self, node, context, packet):
        result = {}
        for (nid, port), sources in self.session.plan.data_in.items():
            if nid != node.node_id:
                continue
            values = []
            for source, output in sources:
                value = context.get_packet(source, output) if context is not None else None
                values.append({'来源卡片': source, '输出口': output,
                               '参数': value if value is not None else '尚未求值'})
            result[port] = values
        source_ids = {source for (nid, _), sources in self.session.plan.data_in.items()
                      if nid == node.node_id for source, _ in sources}
        # Follow data relays without evaluating them or invoking recognition.
        pending = list(source_ids)
        while pending:
            source = pending.pop()
            for upstream, _ in self.session.plan.data_in.get((source, '参数'), ()):
                if upstream not in source_ids:
                    source_ids.add(upstream)
                    pending.append(upstream)
        store = self.controller.trace.store
        with store.lock:
            images = [row['id'] for row in store.rows.values()
                      if row['session'] == self.session.session_id and row['node'] in source_ids
                      and row.get('screenshot')]
        details = {'传入参数': packet if packet is not None else result or '没有已产生的传入参数',
                   '上游截图执行编号': images[-16:]}
        if node.node_type == '延迟' and result and node.params.get('延迟模式', '固定延迟') != '参数延迟':
            details['参数说明'] = '当前延迟模式不读取传入参数，已连接的参数中转本次未求值'
        return details

    def _wait(self, frame, token):
        store = self.controller.trace.store
        started = time.perf_counter()
        parked = False
        with self.condition:
            self.waiting[frame.ident] = frame
            while self.paused and self.permit != frame.ident:
                if self.cancelled or token.is_cancelled:
                    break
                if not parked:
                    store.update(frame.record, status='已暂停', summary='等待单步／继续')
                    parked = True
                self._freeze()
                self.condition.wait(0.05)
            self.waiting.pop(frame.ident, None)
            if self.cancelled or token.is_cancelled:
                from mainapp.script_engine.cancellation import CancelledError
                raise CancelledError('调试会话已停止')
            if self.permit == frame.ident:
                self.permit = None
            self.active.add(frame.ident)
        if parked:
            elapsed = time.perf_counter() - started
            with store.lock:
                row = store.rows.get(frame.record)
                if row is not None:
                    row['started'] += elapsed
            store.update(frame.record, status='运行中', summary='继续执行' if frame.continuation else '执行卡片')

    @contextmanager
    def card(self, node, context, token, record, phase, packet=None):
        parent = _FRAME.get() if _GATE.get() is self else None
        if node is None or '#' in str(node.node_id) or parent is not None and parent.node.node_id == node.node_id:
            yield
            return
        frame = WaitingCard(next(self.ids), node, record, phase)
        gate_marker = _GATE.set(self)
        frame_marker = _FRAME.set(frame)
        try:
            with self.condition:
                if parent is not None:
                    self.active.discard(parent.ident)
                if self.controller.enabled and node.params.get('调试断点', False):
                    self.paused = True
            self.controller.trace.store.update(record, self._input_details(node, context, packet))
            self._wait(frame, token)
            try:
                yield
            except BaseException:
                # Retiring an old activation leaves the root debugger available for the new checkpoint.
                if not (getattr(self.session,"_restart",None) and getattr(token,"reason","")=="checkpoint_redirect"):
                    self.cancel()
                raise
            finally:
                with self.condition:
                    self.active.discard(frame.ident)
                    self._freeze()
                    self.condition.notify_all()
        finally:
            _FRAME.reset(frame_marker)
            _GATE.reset(gate_marker)
        if parent is not None:
            parent.continuation = True
            started = time.perf_counter()
            self._wait(parent, token)
            with self.controller.trace.store.lock:
                row = self.controller.trace.store.rows.get(record)
                if row is not None:
                    row['started'] += time.perf_counter() - started

    def execute(self, fn, request, phase, record):
        with self.card(request.node, request.context, request.token, record, phase):
            result = fn(request)
            self.controller.trace.store.update(record, {'输出端口': result.control_ports,
                                                       '输出参数': result.packets})
            return result


class DebugTime:
    """Only engine-local clocks exclude time spent fully paused."""
    def __getattr__(self, name):
        return getattr(time, name)

    def monotonic(self):
        gate = _GATE.get()
        return time.monotonic() - (gate.excluded_time() if gate is not None else 0)

    def perf_counter(self):
        gate = _GATE.get()
        return time.perf_counter() - (gate.excluded_time() if gate is not None else 0)


class BreakpointController(QObject):
    def __init__(self, trace):
        super().__init__(trace.dock)
        self.trace = trace
        self.enabled = False
        self.gates = {}
        self.lock = threading.RLock()
        self.menu_node = None
        self.last_waiting = set()
        self.last_message = ''
        self._build_controls()
        QApplication.instance().installEventFilter(self)
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()

    def _build_controls(self):
        layout = self.trace.dock.widget().layout()
        row = QHBoxLayout()
        self.enable = QCheckBox('启用断点')
        self.enable.setToolTip('断点随工作流保存；仅编辑器启用后暂停')
        self.pending = QComboBox()
        self.pending.setMinimumWidth(160)
        self.pending.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.pending.setAccessibleName('待执行卡片实例')
        self.continue_button = QPushButton('继续')
        self.step_button = QPushButton('执行一张卡')
        self.stop_button = QPushButton('停止')
        for widget in (self.enable, self.pending, self.continue_button, self.step_button, self.stop_button):
            row.addWidget(widget, 1 if widget is self.pending else 0)
        self.state = QLabel('断点未启用')
        self.state.setWordWrap(True)
        layout.insertLayout(0, row)
        layout.insertWidget(1, self.state)
        self.enable.toggled.connect(self.set_enabled)
        self.pending.currentIndexChanged.connect(self.select_waiting)
        self.continue_button.clicked.connect(self.resume_selected)
        self.step_button.clicked.connect(self.step_selected)
        self.stop_button.clicked.connect(self.stop_selected)
        for button in (self.continue_button, self.step_button, self.stop_button):
            button.setEnabled(False)

    def current_gate(self):
        return _GATE.get()

    def attach(self, session):
        gate = DebugGate(session, self)
        session._af_debug_gate = session.executor._af_debug_gate = gate
        with self.lock:
            self.gates[session.session_id] = gate
            self.last_message = ''
        return gate

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if not enabled:
            with self.lock:
                gates = list(self.gates.values())
            for gate in gates:
                gate.resume()

    def selected(self):
        data = self.pending.currentData()
        if not data:
            return None, None
        with self.lock:
            return self.gates.get(data[0]), data[1]

    def resume_selected(self):
        gate, _ = self.selected()
        if gate is not None:
            gate.resume()
        self.refresh()

    def step_selected(self):
        gate, ident = self.selected()
        if gate is not None:
            gate.step(ident)
        self.refresh()

    def stop_selected(self):
        gate, _ = self.selected()
        if gate is not None:
            self.trace.manager.stop_script(gate.session.plan.script_name)
        self.refresh()

    def select_waiting(self, *_):
        gate, ident = self.selected()
        if gate is None:
            return
        _, _, _, waiting = gate.snapshot()
        frame = next((frame for frame in waiting if frame.ident == ident), None)
        if frame is None:
            return
        self.trace.refresh()
        for i, row in enumerate(self.trace.model.rows):
            if row['id'] == frame.record:
                index = self.trace.proxy.mapFromSource(self.trace.model.index(i, 0))
                if index.isValid():
                    self.trace.table.selectRow(index.row())
                    self.trace.table.scrollTo(index)
                break

    def refresh(self):
        with self.lock:
            for sid, gate in list(self.gates.items()):
                if gate.session.done:
                    gate.cancel()
                    del self.gates[sid]
            gates = list(self.gates.values())
        items, draining = [], 0
        for gate in gates:
            paused, active, permit, frames = gate.snapshot()
            if paused:
                draining += active
                for frame in frames:
                    key = (gate.session.session_id, frame.ident)
                    text = (f'{gate.session.plan.script_name} · {frame.node.card_id or frame.node.node_id}'
                            f' · {frame.phase} #{frame.ident}' + ('（继续）' if frame.continuation else ''))
                    items.append((text, key))
        keys = {key for _, key in items}
        if keys != self.last_waiting:
            selected = self.pending.currentData()
            self.pending.blockSignals(True)
            self.pending.clear()
            for text, key in items:
                self.pending.addItem(text, key)
            index = self.pending.findData(selected)
            if index >= 0:
                self.pending.setCurrentIndex(index)
            self.pending.blockSignals(False)
            new = keys - self.last_waiting
            self.last_waiting = keys
            if new:
                self.trace.pause.setChecked(False)
                self.trace.errors.setChecked(False)
                self.trace.query.clear()
                self.trace.workflows.setCurrentIndex(0)
                self.trace.dock.show()
                self.trace.dock.raise_()
            self.select_waiting()
        gate, ident = self.selected()
        paused, active, permit, frames = gate.snapshot() if gate else (False, 0, None, [])
        self.continue_button.setEnabled(paused)
        self.step_button.setEnabled(paused and not active and permit is None and any(f.ident == ident for f in frames))
        self.stop_button.setEnabled(gate is not None and gate.session.is_active)
        if draining:
            text = f'正在暂停：等待 {draining} 张已开始的卡片完成。'
        elif items:
            text = '已暂停：选择卡片实例后执行一张卡，或继续运行；截图见本次及上游执行记录。'
        else:
            text = self.last_message or ('断点已启用，等待命中。' if self.enabled else '断点未启用')
        self.state.setText(text)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Show and isinstance(watched, QMenu) and self.menu_node is not None:
            if not watched.property('afBreakpointMenu'):
                watched.setProperty('afBreakpointMenu', True)
                node = self.menu_node
                action = watched.addAction('取消断点' if node.params.get('调试断点') else '设置断点')
                action.triggered.connect(lambda *_: self.toggle(node))
        return False

    def toggle(self, node):
        node.params['调试断点'] = not node.params.get('调试断点', False)
        scene = node.scene()
        if scene is not None:
            if scene._dirty_callback:
                scene._dirty_callback()
            view = getattr(scene, '_quick_view', None)
            if view is not None:
                view._request_full_refresh()
        node.update()

    def close(self):
        self.timer.stop()
        QApplication.instance().removeEventFilter(self)
        with self.lock:
            gates = list(self.gates.values())
            self.gates.clear()
        for gate in gates:
            gate.cancel()


def install_hooks():
    from mainapp.script_engine import session as module
    from mainapp.script_engine.executors import default
    if getattr(module.ScriptSession, '_af_breakpoint_debug', False):
        return
    initialize, stop = module.ScriptSession.__init__, module.ScriptSession.stop

    @functools.wraps(initialize)
    def init(self, *args, **kwargs):
        initialize(self, *args, **kwargs)
        trace = getattr(self.executor, 'debug_controller', None)
        controller = getattr(trace, '_af_breakpoints', None)
        if controller is not None:
            controller.attach(self)

    @functools.wraps(stop)
    def stopped(self, *args, **kwargs):
        gate = getattr(self, '_af_debug_gate', None)
        if gate is not None:
            gate.cancel()
        return stop(self, *args, **kwargs)

    module.ScriptSession.__init__, module.ScriptSession.stop = init, stopped
    # Use a session's clock even when called by the background loop watcher.
    for name in ('_request', '_loop_continue'):
        def install_clock(name):
            original = getattr(module.ScriptSession, name)
            @functools.wraps(original)
            def with_clock(self, *args, **kwargs):
                marker = _GATE.set(getattr(self, '_af_debug_gate', None))
                try:
                    return original(self, *args, **kwargs)
                finally:
                    _GATE.reset(marker)
            setattr(module.ScriptSession, name, with_clock)
        install_clock(name)
    module.time = default.time = DebugTime()
    module.ScriptSession._af_breakpoint_debug = True


def install_editor(window):
    from mainapp import ui
    from mainapp.qml_canvas import quick_view as quick
    trace = window._af_runtime_debug
    if hasattr(trace, '_af_breakpoints'):
        return trace._af_breakpoints
    install_hooks()
    controller = trace._af_breakpoints = BreakpointController(trace)
    if not getattr(ui.NodeItem, '_af_breakpoint_menu', False):
        menu, role = ui.NodeItem.contextMenuEvent, quick.NodeListModel._role_value
        def context_menu(node, event):
            scene = node.scene()
            view = getattr(scene, '_quick_view', None)
            host = view.window() if view is not None else None
            trace = getattr(host, '_af_runtime_debug', None)
            tools = getattr(trace, '_af_breakpoints', None)
            if tools is None:
                return menu(node, event)
            tools.menu_node = node
            try:
                return menu(node, event)
            finally:
                tools.menu_node = None
        def marked_title(model, node, name):
            value = role(model, node, name)
            if name == 'title' and node.params.get('调试断点'):
                return str(value) + ' [断点]'
            return value
        ui.NodeItem.contextMenuEvent = context_menu
        quick.NodeListModel._role_value = marked_title
        ui.NodeItem._af_breakpoint_menu = True
    original_close = trace.close
    def close():
        controller.close()
        original_close()
    trace.close = close
    return controller
