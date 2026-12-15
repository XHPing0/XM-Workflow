from __future__ import annotations
import base64 as _afb
_afk = b'OQ\xf1\x085X\xb0\xab\xf4l\xf2\x89\xc1\x97\r\x83l8\x07\x9eH\xa6)\xb4'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Optional

from .compiler import compile_workflow
from .events import EngineEvent, EventEmitter, SessionState
from .executors import DefaultNodeExecutor, NodeExecutor
from .hotkeys import GlobalInputMonitor, HotkeySpec
from .input_safety import install_process_guards, register_release_hook, release_all_now
from .models import ExecutionPlan
from .resources import ResourceArbiter
from .services import DefaultRuntimeServices, InputLedger, RuntimeEnvironment, RuntimeServices
from .session import ScriptSession


@dataclass
class _xfe63:
    plan: ExecutionPlan
    armed: bool = False
    hotkey_handle: Optional[int] = None
    hotkey_mode: str = _afd('qNNI7bLj')
    session: Optional[ScriptSession] = None
    session_generation: int = 0
    next_generation: int = 1
    pending_start: bool = False
    pending_stop: bool = False
    reserved: bool = False
    start_lock: threading.Lock = field(default_factory=threading.Lock)
    last_edge_at: float = 0.0



    snapshot: Optional[Mapping[str, Any]] = None
    target: Optional[Mapping[str, Any]] = None
    authorized: Optional[Callable] = None


class EngineManager:
    def __init__(
        self,
        *,
        services: Optional[RuntimeServices] = None,
        executor: Optional[NodeExecutor] = None,
        executor_factory: Optional[Callable[..., NodeExecutor]] = None,
        hotkey_monitor: Optional[GlobalInputMonitor] = None,
        resource_arbiter: Optional[ResourceArbiter] = None,
        workers: int = 8,
        editor_breakpoints: bool = True,
    ) -> None:
        self._lock = threading.RLock()
        self._emitter = EventEmitter()
        self._arbiter = resource_arbiter or ResourceArbiter()
        self._ledger = InputLedger()
        self._services = services or DefaultRuntimeServices(input_ledger=self._ledger)
        self._executor = executor
        self._executor_factory = executor_factory
        self._monitor = hotkey_monitor or GlobalInputMonitor()
        self._workers = max(1, int(workers))
        self._editor_breakpoints = editor_breakpoints
        self.interactive_debug = False
        self.fusion_breakpoints = False
        self._scripts: dict[str, _xfe63] = {}
        self._closed = False



        self._release_hook = lambda: self.release_all_inputs()
        register_release_hook(self._release_hook)
        install_process_guards()

        self.pre_start_check: Optional[Callable[[str, Any], bool]] = None
        self._monitor.start()

    def subscribe(self, listener: Callable[[EngineEvent], Any]) -> Callable[[EngineEvent], Any]:
        return self._emitter.subscribe(listener)

    def unsubscribe(self, listener: Callable[[EngineEvent], Any]) -> bool:
        return self._emitter.unsubscribe(listener)

    def run_script(
        self,
        snapshot: Mapping[str, Any],
        script_name: str,
        script_dir: str = "",
        progress_callback: Optional[Callable[[int, int], Any]] = None,
        *,
        before_node: Optional[Callable] = None,
        inputs=None, hard_ms=0, prepared=None, target=None, authorized=None,
    ) -> Optional[ScriptSession]:
        plan = prepared or compile_workflow(snapshot,script_name,script_dir)
        from .contracts import contract, schema, resolve
        normalized_inputs = resolve({} if inputs is None else inputs,schema(contract(plan.settings),"inputs"),"inputs")
        start = plan.node(plan.start_node_id or "")
        if start is None:
            raise RuntimeError(_afd('OD6DY1M039zUBJP64fliox9MZuw8hkfbKzQ='))
        control = str(start.params.get(_afd('qsFe7bTEViVTiXo/'), _afd('qMpF7rv9VTtbiXgh')) or _afd('qMpF7rv9VTtbiXgh'))
        self._preload_plan(plan, progress_callback)
        if control == _afd('qNJc4aH2ViVTiXo/'):
            if inputs or hard_ms:
                raise ValueError("热键入口无法接受本次输入或会话限时，请改为直接启动")
            self.arm_script(snapshot,script_name,script_dir,progress_callback,prepared=plan,
                            target=target,authorized=authorized)
            return None
        session, record = self._reserve_run_slot(plan)
        try:
            if before_node is not None:
                session.before_node = before_node
            session.inputs = normalized_inputs
            self._set_scope(session,target,authorized)
            session.hard_ms = hard_ms
            session.start()
        except Exception:
            self._release_slot_after_failure(record)
            raise
        return session

    @staticmethod
    def _set_scope(session,target,authorized):
        from dataclasses import replace
        if target:
            session.env = replace(session.env,target_window=dict(target))
        session.authorized = authorized

    def arm_script(
        self,
        snapshot: Mapping[str, Any],
        script_name: str,
        script_dir: str = "",
        progress_callback: Optional[Callable[[int, int], Any]] = None,
        *, prepared=None, target=None, authorized=None,
    ) -> None:
        plan = prepared or compile_workflow(snapshot, script_name, script_dir)
        from .contracts import contract,schema,resolve
        resolve({},schema(contract(plan.settings),"inputs"),"inputs")
        start = plan.node(plan.start_node_id or "")
        if start is None:
            raise RuntimeError(_afd('OD6DY1M039zUBJP64fliox9MZuw8hkfbKzQ='))
        control = str(start.params.get(_afd('qsFe7bTEViVTiXo/'), _afd('qMpF7rv9VTtbiXgh')) or _afd('qMpF7rv9VTtbiXgh'))
        self._preload_plan(plan, progress_callback)
        if control != _afd('qNJc4aH2ViVTiXo/'):
            raise RuntimeError(
                "arm_script requires 启停控制='热键控制', got "
                f"{control!r}; use run_script for 直接启动"
            )
        spec = HotkeySpec.from_params(start.params)
        mode = str(start.params.get(_afd('qsFe7bTEVgNViU4G'), _afd('qNNI7bLj')) or _afd('qNNI7bLj'))
        with self._lock:
            if self._closed:
                raise RuntimeError(_afd('IjCfaVI9woudH9Lqrfh+5gg='))
            existing = self._scripts.get(plan.script_name)
            if existing is not None and self._record_active(existing):
                raise RuntimeError(f"script {plan.script_name!r} already has an active instance")
            record = _xfe63(plan=plan,armed=True,hotkey_mode=mode,snapshot=snapshot,
                            target=target,authorized=authorized)
            # 「快捷键独占」(软件设置): 命中启停热键时把按键吞掉, 别让前台游戏也吃一遍
            # (脚本在游戏里按 F 键起步, 游戏自己往往也认这个键)。
            #   * 键盘键一律独占;
            #   * 鼠标只独占**侧键**(前侧/后侧) —— 左/中/右键是游戏的主操作,
            #     吞掉等于把游戏和整个桌面一起废掉, 宁可让它漏一次。
            handle = self._monitor.subscribe(
                spec,
                lambda edge, _spec=None, name=plan.script_name: self._on_hotkey(name, edge, _spec),
                swallow=_hotkey_spec_swallowable(spec),
            )
            record.hotkey_handle = handle
            self._scripts[plan.script_name] = record
        self._emitter.emit(
            EngineEvent(_afd('PCWQfFA='), plan.script_name, state=SessionState.ARMED, details={_afd('Ij6VbQ=='): mode})
        )

    def _preload_plan(self, plan: ExecutionPlan, progress_callback=None) -> None:
        service = getattr(self._services, _afd('PTSSZ1I22d+dA5zWsvJ/9QVbYg=='), None)
        preload = getattr(service, _afd('PyOUZFo51PSEAJPn'), None)
        if callable(preload):
            if plan.children:
                from .dependencies import traverse
                seen = set()
                for _, child in traverse(plan):
                    if child.workflow_id not in seen:
                        preload(child, progress_callback=None)
                        seen.add(child.workflow_id)
            preload(plan, progress_callback=progress_callback)

    def stop_script(self, script_name: str, *, expected_session_id: Optional[str] = None) -> bool:
        name = str(script_name)
        session_to_stop: Optional[ScriptSession] = None
        session_was_running = False
        record_was_armed = False
        with self._lock:
            if self._closed:
                return False
            record = self._scripts.get(name)
            if record is None:
                return False
            # Check ownership under the same lock as disarming and choosing the stop target.
            if expected_session_id is not None and (
                    not expected_session_id or record.session is None
                    or record.session.session_id != expected_session_id):
                raise ValueError("SESSION_MISMATCH 运行会话已变化，未停止其他任务。")
            changed = False
            record_was_armed = bool(record.armed)
            if record.armed:
                record.armed = False
                if record.hotkey_handle is not None:
                    self._monitor.unsubscribe(record.hotkey_handle)
                    record.hotkey_handle = None
                changed = True
            session = record.session
            session_id_snapshot = session.session_id if session is not None else ""
            if session is not None and session.is_active:
                session_was_running = True
                session_to_stop = session
        if session_to_stop is not None:
            session_to_stop.stop()
        if not changed and not session_was_running and session_to_stop is None:
            return False
        if not session_was_running and record_was_armed:
            self._emitter.emit(
                EngineEvent(_afd('PCWQfFA='), name, session_id_snapshot, SessionState.STOPPED)
            )
        return True

    def state(self, script_name: str) -> str:
        with self._lock:
            if self._closed:
                return SessionState.IDLE
            record = self._scripts.get(str(script_name))
            if record is None:
                return SessionState.IDLE
            session = record.session
            session_id = session.session_id if session is not None else ""
            armed = record.armed
        if session is not None:
            try:
                session_state = session.state
            except Exception:
                session_state = SessionState.IDLE
            if session_state in (
                SessionState.STARTING,
                SessionState.RUNNING,
                SessionState.STOPPING,
                SessionState.FINALIZING,
            ):
                return session_state
            if session_state == SessionState.FAILED and not session.done:
                return session_state
            if armed:
                return SessionState.ARMED
            return session_state
        if armed:
            return SessionState.ARMED
        return SessionState.IDLE

    def is_active(self, script_name: str) -> bool:
        with self._lock:
            record = self._scripts.get(str(script_name))
            if record is None:
                return False
            armed = record.armed
            session = record.session
        if session is not None and session.is_active:
            return True
        return armed

    def active_scripts(self) -> tuple[str, ...]:
        with self._lock:
            items = [(name, record) for name, record in self._scripts.items()]
        result: list[str] = []
        for name, record in items:
            session = record.session
            armed = record.armed
            if session is not None and session.is_active:
                result.append(name)
            elif armed:
                result.append(name)
        return tuple(sorted(result))

    def session_by_id(self, session_id):
        with self._lock:
            return next((record.session for record in self._scripts.values()
                         if record.session is not None and record.session.session_id == session_id), None)

    def release_all_inputs(self) -> None:
        





        try:
            session_ids = self._ledger.known_sessions()
        except Exception:
            session_ids = ()
        for sid in session_ids:
            try:
                self._services.release_session_inputs(sid)
            except Exception:
                pass

    def shutdown_all(self, timeout: float = 2.0) -> dict[str, Any]:
        with self._lock:
            if self._closed:
                return {_afd('Oj+XYVsxw8ORCA=='): (), _afd('PDKDYUUsww=='): tuple(self._scripts.keys())}
            self._closed = True
            records = tuple(self._scripts.values())
            sessions_to_stop: list[tuple[str, ScriptSession]] = []
            for record in records:
                record.armed = False
                if record.hotkey_handle is not None:
                    self._monitor.unsubscribe(record.hotkey_handle)
                    record.hotkey_handle = None
                if record.session is not None and record.session.is_active:
                    sessions_to_stop.append((record.plan.script_name, record.session))
        for name, session in sessions_to_stop:
            try:
                session.stop()
            except Exception:
                pass
        deadline = time.monotonic() + max(0.0, float(timeout))
        unfinished: list[str] = []
        for name, session in sessions_to_stop:
            remaining = max(0.0, deadline - time.monotonic())
            if remaining <= 0:
                if not session.done:
                    unfinished.append(name)
                continue
            session.wait(remaining)
            if not session.done:
                unfinished.append(name)


        self.release_all_inputs()
        self._monitor.stop()
        return {_afd('Oj+XYVsxw8ORCA=='): tuple(unfinished), _afd('PDKDYUUsww=='): tuple(r.plan.script_name for r in records)}

    def _reserve_run_slot(self, plan: ExecutionPlan) -> tuple[ScriptSession, _xfe63]:
        with self._lock:
            if self._closed:
                raise RuntimeError(_afd('IjCfaVI9woudH9Lqrfh+5gg='))
            existing = self._scripts.get(plan.script_name)
            if existing is not None and self._record_active(existing):
                raise RuntimeError(f"script {plan.script_name!r} already has an active instance")
            record = _xfe63(plan=plan, reserved=True)
            session = self._create_session(plan)
            record.session = session
            record.session_generation = record.next_generation
            record.next_generation += 1
            self._scripts[plan.script_name] = record
        return session, record

    def _release_slot_after_failure(self, record: _xfe63) -> None:
        with self._lock:
            current = self._scripts.get(record.plan.script_name)
            if current is record:
                self._scripts.pop(record.plan.script_name, None)

    def _make_event_sink(self, plan: ExecutionPlan):
        





        def _sink(kind: str, details) -> None:
            try:
                self._emitter.emit(EngineEvent(
                    kind=str(kind or ""),
                    script_name=plan.script_name,
                    details=dict(details or {}),
                ))
            except Exception:
                pass
        return _sink

    def _create_session(self, plan: ExecutionPlan) -> ScriptSession:
        env = RuntimeEnvironment(
            script_name=plan.script_name,
            script_dir=plan.script_dir,
            resource_arbiter=self._arbiter,
            input_ledger=self._ledger,
            event_sink=self._make_event_sink(plan),
        )
        if self._executor_factory is not None:
            try:
                executor = self._executor_factory(plan, env, self._services)
            except TypeError:
                executor = self._executor_factory()
        else:
            executor = self._executor or DefaultNodeExecutor(self._services)
        emitter = EventEmitter()
        emitter.subscribe(self._on_session_event)
        session = ScriptSession(plan,executor,env,emitter,self._workers)
        uses_plan_gate = plan.children or any(
            plan.settings.get(k) for k in ("contract", "triggers", "watchdog"))
        if self._editor_breakpoints and (self.interactive_debug or uses_plan_gate):
            from mainapp.xm_control.stepping import StepGate
            from .dependencies import traverse
            points = [path+n.node_id for path,owner in
                      [("",plan),*((key+"/",p) for key,p in traverse(plan))]
                      for n in owner.nodes.values() if (uses_plan_gate or self.fusion_breakpoints) and n.node_type not in ("启停","中转")
                      and n.params.get("调试断点")]
            session.before_node = StepGate(plan.snapshot,points,plan=plan).before_node
        return session

    def _on_session_event(self, event: EngineEvent) -> None:
        if event.session_id:
            with self._lock:
                record = self._scripts.get(event.script_name)
                if record is not None and record.session is not None and record.session.session_id != event.session_id:
                    return
        emit_armed = False
        with self._lock:
            record = self._scripts.get(event.script_name)
            if record is not None and event.state in (
                SessionState.COMPLETED, SessionState.STOPPED, SessionState.FAILED,
            ):
                if (
                    record.session is not None
                    and record.session.session_id == event.session_id
                ):
                    record.reserved = False
                if event.state == SessionState.COMPLETED:
                    if (
                        record.session is not None
                        and record.session.session_id == event.session_id
                        and record.armed
                    ):
                        emit_armed = True
        self._emitter.emit(event)
        if emit_armed:
            self._emitter.emit(
                EngineEvent(_afd('PCWQfFA='), event.script_name, event.session_id, SessionState.ARMED)
            )

    def _hotkey_is_engine_echo(self, spec: Optional[HotkeySpec], edge: str) -> bool:
        








        try:
            if spec is None or str(getattr(spec, _afd('JDifbA=='), "")) != _afd('Ij6Ee1A='):
                return False
            if edge not in (_afd('Kz6GZg=='), _afd('OiE=')):
                return False
            button = str(getattr(spec, _afd('LSSFfFo2'), "") or "")
            if not button:
                return False
            for sid in self._ledger.known_sessions():
                for rec in self._ledger.snapshot_buttons(sid):
                    if str(rec.value) == button:
                        return True
        except Exception:
            return False
        return False

    def _on_hotkey(self, script_name: str, edge: str,
                   spec: Optional[HotkeySpec] = None) -> None:
        if edge == _afd('Jz6eY2ox3tiADZ7lnvFs6gBdYw=='):
            self._emitter.emit(EngineEvent(
                kind=_afd('KiODZ0c='),
                script_name=script_name,
                state=SessionState.FAILED,
                message=_afd('GDifbFovw4sR6VpscBfqAMHRkzChNIBR4sEUprywEy4RyENhdTLiP+DQqCmuBalS0PQXlbaxKTsS5GRgRhrlLPk='),
                details={_afd('PTSQe1o2'): _afd('Jz6eY2ox3tiADZ7lnvFs6gBdYw==')},
            ))
            return
        if self._hotkey_is_engine_echo(spec, edge):
            return
        record_snapshot: Optional[_xfe63] = None
        plan_to_start: Optional[ExecutionPlan] = None
        session_to_stop: Optional[ScriptSession] = None
        now = time.monotonic()
        with self._lock:
            if self._closed:
                return
            record = self._scripts.get(script_name)
            if record is None or not record.armed:
                return
            record_snapshot = record
            session = record.session
            running = session is not None and session.is_active
            last_edge_at = getattr(record, _afd('IzCCfGo91MyRM5P9'), 0.0)
            if record.hotkey_mode == _afd('qd147IjX'):
                if edge == _afd('Kz6GZg==') and not running:
                    if record.pending_start:
                        return
                    if now - last_edge_at < 0.15:
                        return
                    record.last_edge_at = now
                    record.pending_start = True
                    record.pending_stop = False
                    plan_to_start = record.plan
                elif edge == _afd('OiE='):
                    record.last_edge_at = now
                    record.pending_start = False
                    if running:
                        record.pending_stop = True
                        session_to_stop = session
            else:
                if edge == _afd('OiE='):
                    return
                if record.pending_start or record.pending_stop:
                    return
                if now - last_edge_at < 0.2:
                    return
                record.last_edge_at = now
                if running:
                    record.pending_stop = True
                    session_to_stop = session
                else:
                    record.pending_start = True
                    plan_to_start = record.plan
            if plan_to_start is not None:



                if self.pre_start_check is not None:
                    blocked = False
                    try:
                        check_ok = bool(self.pre_start_check(
                            script_name,
                            getattr(record_snapshot, _afd('PD+QeEYw398='), None),
                        ))
                    except Exception:
                        check_ok = True
                    if not check_ok:
                        blocked = True
                        with self._lock:
                            record_snapshot.armed = False
                            record_snapshot.pending_start = False
                            record_snapshot.pending_stop = False
                            if record_snapshot.hotkey_handle is not None:
                                self._monitor.unsubscribe(record_snapshot.hotkey_handle)
                                record_snapshot.hotkey_handle = None
                        self._emitter.emit(EngineEvent(
                            kind=_afd('PCWQfFA='),
                            script_name=script_name,
                            state=SessionState.STOPPED,
                            message=_afd('quZU7IjEVh51im4AJwunZ9Ol4jPQQbMwqcpF7qHhXxd4hF0+JBKFZ9Ol4jPQQ7k6qtd84IrIWAp4'),
                            details={_afd('LT2ea1491A=='): _afd('Oj+CaUM91PSXBJPnpvJ+')},
                        ))
                        return
                record.session_generation = record.next_generation
                record.next_generation += 1
        new_session: Optional[ScriptSession] = None
        if plan_to_start is not None:
            new_session = self._create_session(plan_to_start)
            self._set_scope(new_session,record_snapshot.target,record_snapshot.authorized)
            with record_snapshot.start_lock:
                with self._lock:
                    if record_snapshot.session is not None and record_snapshot.session.is_active:
                        new_session = None
                    else:
                        record_snapshot.session = new_session
                record_snapshot.pending_start = False
        if session_to_stop is not None:
            session_to_stop.stop()
            with self._lock:
                record_snapshot.pending_stop = False
        if new_session is not None:
            try:
                new_session.start()
            except Exception:
                with self._lock:
                    if record_snapshot.session is new_session:
                        record_snapshot.session = None

    def _record_active(self, record: _xfe63) -> bool:
        if record.armed:
            return True
        if record.reserved:
            return True
        session = record.session
        if session is not None and session.is_active:
            return True
        return False


def _hotkey_spec_swallowable(spec) -> bool:
    """这个启停热键该不该"独占"(命中时从系统钩子里吞掉)?

    键盘键: 该。脚本就是要在游戏里按键起步的, 漏给游戏等于按一下触发两个功能。
    鼠标键: 只有**侧键**(前侧键/后侧键)才独占 —— 左/中/右键是游戏与桌面的主操作,
    吞掉它们等于把游戏和资源管理器一起废掉, 那种"独占"没人想要。
    """
    try:
        kind = str(getattr(spec, 'kind', "") or "")
        if kind == "keyboard":
            return True
        if kind == "mouse":
            return str(getattr(spec, 'button', "") or "") in ("前侧键", "后侧键")
    except Exception:
        pass
    return False
