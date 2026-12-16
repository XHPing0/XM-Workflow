from __future__ import annotations
import base64 as _afb
_afk = b'\\\xda\xc1 \xa9@p\x13\xf0[%\xffU)\xf5[nP\x15D\xb6\x0e\t\xfe'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import concurrent.futures
import threading
import time
import uuid
from dataclasses import replace
from typing import Any, Dict, Optional

from . import telemetry
from .framehub import FrameHub
from .cancellation import CancelledError, CancellationToken
from .events import EngineEvent, EventEmitter, SessionState, is_terminal
from .executors import ExecutionRequest, NodeExecutionResult, NodeExecutor
from .models import ExecutionPlan, LoopSpec, NodePlan, NodeType, port_is_dynamic_member
from .parameters import RuntimeContext, apply_relay
from .services import NodeExecutionError, RuntimeEnvironment
from .values import ParameterPacket, is_negative_parameter_source


_xd3c4 = (NodeType.KEYBOARD, NodeType.MOUSE, NodeType.RECORDING, NodeType.SYSTEM)


_x5d8a = LoopSpec(head="", body_nodes=frozenset(), settings={}, is_self=False)





_xc4e3 = (
    NodeType.IMAGE,
    NodeType.OCR,
    NodeType.COLOR,
    NodeType.CHANGE,
    NodeType.COMPOSITE,
)


class _SessionCancellationToken(CancellationToken):
    def child(self) -> _afd('A4mkU9opH32zOkucMEWZOho5eiriYWKbMg=='):
        with self._lock:
            child = _SessionCancellationToken(parent=self)
            self._children.append(child)
            return child

    def wait(self, timeout: Optional[float] = None) -> bool:
        if self.is_cancelled:
            return True
        with self._cond:
            if self._cancelled:
                return True
            return bool(self._cond.wait(timeout=timeout)) or self._cancelled


class ScriptSession:
    def __init__(
        self,
        plan: ExecutionPlan,
        executor: NodeExecutor,
        env: RuntimeEnvironment,
        emitter: Optional[EventEmitter] = None,
        workers: int = 8,
        *, parent=None, parent_token=None, inputs=None, call_id="", call_node="", deadline=None,
    ) -> None:
        self.plan = plan
        self.executor = executor
        self.env = env
        self.emitter = emitter or EventEmitter()
        self.session_id = uuid.uuid4().hex
        from .call_state import Group
        self.parent = parent
        self.root = parent.root if parent else self
        self.path = parent.path+str(call_node)+"/" if parent else ""
        self.call_id = call_id
        self.call_stack = (*parent.call_stack,call_id) if parent else ()
        self.clock = parent.clock if parent else telemetry.RunClock()
        self.framehub = parent.framehub if parent else FrameHub(self.clock.start)
        self.inputs = {} if inputs is None else inputs
        self.returned = None
        self.hard_ms = 0
        self.started = 0
        self.deadline = deadline
        self.deadline_expired = False
        self.group = parent.group if parent else Group(self)
        self.authorized = None
        self.control = parent.root.control if parent else None
        self.handler_role = parent.handler_role if parent else ""
        self._restart = None
        self.scene_cooldowns = {}
        self.current_scene = {}
        self._workers = max(1, int(workers))
        self._lock = threading.RLock()
        self._state = SessionState.IDLE
        self._generation = 0
        self._outstanding = 0
        self._pool: Optional[concurrent.futures.ThreadPoolExecutor] = None
        self._token = parent_token.child() if parent_token else _SessionCancellationToken()
        self._done = threading.Event()
        self._failure: Optional[BaseException] = None
        self._loop_counters: Dict[Tuple[str, str, str, str], int] = {}
        # 同一节点同一时刻只允许一次激活在跑; 忙的时候只留"最后一次"请求 (合并),
        # 不再往线程池里堆任务。没有这两条, "条件不成立就从出口继续往下走" + "出口
        # 又扇出回到自己" 的图形会让激活数每绕一圈翻一倍: 8 个 worker 几秒内被
        # 淹没, 现场表现就是"颜色成立了却没反应, 过一会儿又动一下"。
        # 回归见 tools/activation_flood_check.py。
        self._node_active: 'set[str]' = set()
        self._node_pending: Dict[str, tuple] = {}
        self.before_node = None  # Optional per-session debugger, on flow boundaries only.


        self._loop_iter: Dict[Tuple[str, str, str, str], int] = {}
        self._loop_starts: Dict[Tuple[str, str, str, str], float] = {}


        self._loop_done: Dict[Tuple[str, str, str, str], bool] = {}

        self._loop_term_hit: Dict[Tuple[str, str, str, str], float] = {}
        self._loop_term_stop: Dict[Tuple[str, str, str, str], threading.Event] = {}
        self._stop_requested = False
        self._finalizing = False
        self._stop_watchdog_armed = False
        self._start_error: Optional[BaseException] = None
        self.env = env.with_session_id(self.session_id)

    @property
    def state(self) -> str:
        with self._lock:
            return self._state

    @property
    def is_running(self) -> bool:
        return self.state in (
            SessionState.STARTING,
            SessionState.RUNNING,
            SessionState.STOPPING,
        )

    @property
    def is_active(self) -> bool:
        with self._lock:
            state = self._state
            return state in (
                SessionState.STARTING,
                SessionState.RUNNING,
                SessionState.STOPPING,
                SessionState.FINALIZING,
            ) or (state == SessionState.FAILED and not self._done.is_set())

    @property
    def finalizing(self) -> bool:
        with self._lock:
            return self._finalizing

    @property
    def done(self) -> bool:
        return self._done.is_set()

    def start(self) -> _afd('D7mzSdk0I3aDKEyQOw=='):
        with self._lock:
            if self._state != SessionState.IDLE:
                raise RuntimeError(_afd('L7+yU8AvHjOTOkvfOkeZIk4ycGTFemiMKL+lAMYuE3Y='))
            if not self.parent:
                from . import supervision
                self.control = supervision.create(self)
            from . import call_state
            call_state.start(self)
            self._state = SessionState.VALIDATING
            self._emit(_afd('L66gVMw='), state=SessionState.VALIDATING)
            start_id = self.plan.start_node_id
            if not start_id or start_id not in self.plan.nodes:
                self._state = SessionState.FAILED
                self._failure = NodeExecutionError(_afd('OaKkQ9w0GXyee1WTNEfVMw8jNSrZLnqKPai1AMcvFHY='))
                self._done.set()
                self._emit(_afd('L66gVMw='), state=SessionState.FAILED)
                self._finalizing = True
                return self
            self._generation += 1
            generation = self._generation
            # 换代就清空激活记账: 上一代残留的"活跃"标记会把新会话的节点永久锁死。
            self._node_active.clear()
            self._node_pending.clear()
            self._state = SessionState.STARTING
            self._emit(_afd('L66gVMw='), state=SessionState.STARTING)
            self._pool = concurrent.futures.ThreadPoolExecutor(
                max_workers=self._workers,
                thread_name_prefix=f"script-{self.plan.script_name}",
            )
            targets = self.plan.control_out.get((start_id, _afd('uUpuxSPo')), ())
            reserved = len(targets)
            for _ in range(reserved):
                self._outstanding += 1
            self._state = SessionState.RUNNING
            self._emit(_afd('L66gVMw='), state=SessionState.RUNNING)
            if self.control:
                self.control.enter(self)
            futures: list[concurrent.futures.Future] = []
            submit_errors: list[BaseException] = []
            for target_node, target_port in targets:
                token = self._token.child()
                try:
                    future = self._pool.submit(
                        self._measure_activation, time.perf_counter_ns(), target_node, target_port,
                        RuntimeContext(variables=self.inputs), token, generation,
                        None, start_id,
                    )
                except BaseException as exc:
                    submit_errors.append(exc)
                    continue
                futures.append(future)
                future.add_done_callback(
                    lambda completed, sid=self.session_id, gen=generation,
                    node_id=target_node, port=target_port: self._activation_done(
                        completed, sid, gen, node_id, port
                    )
                )
        if submit_errors:
            with self._lock:
                self._outstanding = max(0, self._outstanding - len(submit_errors))
            self._start_error = submit_errors[0]
            with self._lock:
                if self._failure is None:
                    self._failure = submit_errors[0]
                    self._state = SessionState.FAILED
                    self._token.cancel(_afd('L7+yU8AvHjOWOkyTME3VLwFwZjDXfH0='))
                    self._emit(
                        _afd('OaizT9s='),
                        state=SessionState.FAILED,
                        message=str(submit_errors[0]),
                        details={_afd('OaizT9s='): repr(submit_errors[0])},
                        node=self.plan.node(start_id),
                    )
            with self._lock:
                if self._outstanding == 0 and not self._finalizing:
                    self._begin_finalize_locked()
        else:
            with self._lock:
                if self._outstanding == 0 and not self._finalizing:
                    self._begin_finalize_locked()
        return self

    def stop(self) -> bool:
        with self._lock:
            if is_terminal(self._state) and self._done.is_set():
                return False
            if self._state in (SessionState.IDLE, SessionState.VALIDATING, SessionState.STARTING):
                self._state = SessionState.STOPPED
                self._stop_requested = True
                self._token.cancel(_afd('L7+yU8AvHjODL0qPJUyReww1cyvEaymNKLuzVA=='))
                self._failure = None
                self._emit(_afd('L66gVMw='), state=SessionState.STOPPED)
                self._done.set()
                return True
            if self._state == SessionState.RUNNING:
                self._state = SessionState.STOPPING
                self._stop_requested = True
                self._emit(_afd('L66gVMw='), state=SessionState.STOPPING)
                self._arm_stop_watchdog_locked()
            else:
                self._stop_requested = True
                self._arm_stop_watchdog_locked()
            self._token.cancel(_afd('L7+yU8AvHjODL0qPJUyR'))
            if self._outstanding == 0 and not self._finalizing:
                self._begin_finalize_locked()
            return True








    _STOP_RELEASE_AFTER_S = 3.0
    _STOP_FORCE_FINALIZE_AFTER_S = 15.0

    def _arm_stop_watchdog_locked(self) -> None:
        if getattr(self, _afd('A6m1T9kfB3KEOE2bOk6qOhw9cCA='), False):
            return
        self._stop_watchdog_armed = True
        threading.Thread(
            target=self._stop_watchdog_run,
            name=f"script-stop-watchdog-{self.plan.script_name}",
            daemon=True,
        ).start()

    def _stop_watchdog_run(self) -> None:
        try:
            if self._done.wait(timeout=self._STOP_RELEASE_AFTER_S):
                return
            services = getattr(self.executor, _afd('L7+zVsAjFWA='), None)
            if services is not None:
                self._release_owned(services)
            try:
                self._emit(
                    _afd('K7uzTsAuFw=='),
                    state=self._state,
                    message=_afd('uW1kxBTclqZxvqRjs4RXs9jV89MA4bVkulNmyAjMl6lPvI10sr9kv9Ls8MkX6KRFs2ZNxR7yla9Kvq1JvK5/vfru88026JV3ulZIxBTPl4l0val2vL1b'),
                    details={_afd('K7u1Q8EkH3Q='): _afd('L66uUPYyFX+VOlaa')},
                )
            except Exception:
                pass
            remaining = max(
                0.0, self._STOP_FORCE_FINALIZE_AFTER_S - self._STOP_RELEASE_AFTER_S
            )
            if self._done.wait(timeout=remaining):
                return
            with self._lock:
                if self._done.is_set() or self._finalizing:
                    return
                self._emit(
                    _afd('K7uzTsAuFw=='),
                    state=self._state,
                    message=_afd('uW1kxBTclqZxvqRjs4RXsvvv89MA555Kuk1hxTrNlalktJllsJ5HvtLq8MwA6bJtukdexBXamLxttJl3sKRUvcPr8t4y6bNBu3JKxRnGmYl/s5hQsZJDsu7Q8MMM6LF7u0pHzxXJ'),
                    details={_afd('K7u1Q8EkH3Q='): _afd('OrWzQ8wfFnqeOkmWL0w=')},
                )
                self._begin_finalize_locked()
        except Exception:
            pass

    def wait(self, timeout: Optional[float] = None) -> bool:
        return self._done.wait(timeout)

    def redirect(self, checkpoint):
        """Retire the old generation. No activation or packet can cross this boundary."""
        with self._lock:
            if (self.parent or self._state!=SessionState.RUNNING or self._finalizing or self._token.is_cancelled
                    or self._restart or not checkpoint or checkpoint[0]!=self.plan.workflow_id):
                return False
            _,node_id,context = checkpoint
            targets = self.plan.control_out.get((node_id,"出口"),())
            if not targets:
                return False
            self._restart = (node_id,targets,RuntimeContext(variables=dict(context.variables)))
            for handle in tuple(self._loop_term_stop):
                self._stop_term_watcher(handle)
            self._outstanding -= len(self._node_pending)
            self._node_pending.clear()
            for token in self._token.children():
                token.cancel("checkpoint_redirect")
            return True

    def _drained_locked(self):
        if self._outstanding or self._finalizing:
            return
        restart,self._restart = self._restart,None
        if restart and self._accepting(self._generation):
            self._generation += 1
            gen = self._generation
            for table in (self._loop_counters,self._loop_iter,self._loop_starts,self._loop_done,
                          self._loop_term_hit,self._node_active,self.scene_cooldowns):
                table.clear()
            origin,targets,context = restart
            # Keep a reservation during submission, even for zero-duration branches.
            self._outstanding += 1
            try:
                for key,port in targets:
                    self._submit_with_origin(key,port,context,gen,origin_node=origin)
            finally:
                self._outstanding -= 1
        if not self._outstanding and not self._finalizing:
            self._begin_finalize_locked()

    def reserve_recovery(self):
        with self._lock:
            if not self._accepting(self._generation) or self._finalizing or self._outstanding<1:
                return False
            self._outstanding += 1
            return True

    def finish_recovery(self):
        with self._lock:
            self._outstanding -= 1
            self._drained_locked()

    def _submit(self, node_id: str, input_port: str, context: RuntimeContext, generation: int) -> bool:
        return self._submit_with_origin(node_id, input_port, context, generation)

    def _submit_with_origin(
        self,
        node_id: str,
        input_port: str,
        context: RuntimeContext,
        generation: int,
        via_loop: Optional[Tuple[str, str, str, str]] = None,
        origin_node: Optional[str] = None,
    ) -> bool:
        key = str(node_id)
        with self._lock:
            if not self._accepting(generation):
                return False
            if self._pool is None:
                return False
            if key in self._node_active:
                # 节点正忙: 不排队, 只记下"最后一次请求"(合并)。环形图里的重复
                # 触发于是自己收敛, 而不是每绕一圈翻一倍。
                if key not in self._node_pending:
                    self._outstanding += 1
                self._node_pending[key] = (input_port, context, via_loop, origin_node)
                return True
            self._node_active.add(key)
            self._outstanding += 1
        return self._start_activation(
            key, node_id, input_port, context, generation, via_loop, origin_node)

    def _accepting(self, generation: int) -> bool:
        # 会话是否还接受新的激活 (调用方需持有 self._lock)。
        return (generation == self._generation
                and self._state == SessionState.RUNNING
                and self._restart is None and not self._token.is_cancelled)

    def _start_activation(
        self,
        key: str,
        node_id: str,
        input_port: str,
        context: RuntimeContext,
        generation: int,
        via_loop: Optional[Tuple[str, str, str, str]] = None,
        origin_node: Optional[str] = None,
    ) -> bool:
        # 把一次"已经记过账"的激活真正提交到线程池 (active/outstanding 已占好)。
        future: Optional[concurrent.futures.Future] = None
        token: Optional[CancellationToken] = None
        with self._lock:
            pool = self._pool
            if not self._accepting(generation) or pool is None:
                self._release_activation_locked(key)
                return False
            token = self._token.child()
            try:
                future = pool.submit(
                    self._measure_activation, time.perf_counter_ns(), node_id, input_port, context, token, generation,
                    via_loop, origin_node,
                )
            except BaseException:
                self._release_activation_locked(key)
                raise
        assert future is not None and token is not None
        future.add_done_callback(
            lambda completed, sid=self.session_id, gen=generation,
            nid=node_id, port=input_port: self._activation_done(
                completed, sid, gen, nid, port
            )
        )
        return True

    def _release_activation_locked(self, key: str) -> None:
        # 撤销一次没能真正跑起来的激活, 并在欠账归零时按原语义收尾。
        self._node_active.discard(key)
        self._node_pending.pop(key, None)
        self._outstanding = max(0, self._outstanding - 1)
        self._drained_locked()

    def _measure_activation(self, queued, node_id, *args):
        node = self.plan.node(node_id)
        with telemetry.invocation(self, node, queued) as scope:
            try:
                return self._run_activation(node_id, *args)
            except CancelledError:
                raise
            except Exception as exc:
                scope.failed(exc)
                raise
            finally:
                if self.control and hasattr(self.control,"end_invocation"):
                    self.control.end_invocation(scope.id)
                args[2].detach()

    def _run_activation(
        self,
        node_id: str,
        input_port: str,
        context: RuntimeContext,
        token: CancellationToken,
        generation: int,
        via_loop: Optional[Tuple[str, str, str, str]] = None,
        origin_node: Optional[str] = None,
    ) -> None:
        token.throw_if_cancelled()
        node = self.plan.node(node_id)
        if node is None:
            raise NodeExecutionError(f"unknown activation node {node_id!r}")
        if node.node_type in (NodeType.START_STOP, NodeType.RELAY):
            raise NodeExecutionError(f"node {node_id!r} cannot receive flow activation")
        try:
            if self.control:
                self.control.boundary(self,node,token,begin=True)
            if self.before_node is not None:
                hook = self.before_node
                if getattr(hook, "accepts_activation", False):
                    hook(node, token, context)
                else:
                    hook(node, token)
            if self.control:
                self.control.boundary(self,node,token)
                context = context.refreshed(self.control.epoch)
            scope = telemetry.active.get()
            if scope is not None:
                scope.started = time.perf_counter_ns()
            self._emit(
                _afd('MrWlRfYzBHKCL0Cb'),
                node=node,
                input_port=input_port,
                details={_afd('NbSxVd0fAHyCLw=='): input_port},
            )



            if input_port == _afd('uWRrxyfv') and via_loop is not None:
                spec = self.plan.loop_specs.get(via_loop)
                if spec is not None and not spec.is_self:
                    if via_loop in self._loop_done:

                        self._emit(
                            _afd('MrWlRfYmGX2ZKE2aMQ=='),
                            node=node,
                            input_port=input_port,
                            details={_afd('L7GoUNklFA=='): True, _afd('Mbu1Q8ElFA=='): False,
                                     _afd('PbiyT9siFXevN0qQJQ=='): True},
                        )
                        return
                    self._maybe_arm_term_watcher(via_loop, spec)
                    if via_loop in self._loop_term_hit or \
                            not self._loop_continue(via_loop, spec):
                        # The loop guard consumed this activation without executing the card.
                        self._emit("node_finished", node=node, input_port=input_port,
                                   details={"node_type": node.node_type, "skipped": True,
                                            "matched": False, "reason": "loop_exit"})
                        self._dispatch_loop_exits(node, spec, via_loop, context, generation)
                        return
            _node_t0 = time.perf_counter()
            current = context
            skipped = False
            if node.node_type in _xd3c4:
                passed, packet, packet_bindings = self._evaluate_conditions(node, _afd('ukdgxBL2'), current, token)
                for source_node, source_port, bound_packet in packet_bindings:
                    current = current.with_packet(source_node, source_port, bound_packet)
                if not passed:
                    result = NodeExecutionResult((_afd('uV17xSbj'),), matched=False, skipped=True)
                    skipped = True
                else:
                    self._emit_system_timer_event(node, input_port)
                    result = self._execute_node(node, current, token)
            else:
                self._emit_system_timer_event(node, input_port)
                result = self._execute_node(node, current, token)
            if self.control:
                self.control.boundary(self,node,token,finish=result)
                current = current.refreshed(self.control.epoch)
            output_context = current.assign(result.assignments,result.cleared) if result.assignments or result.cleared else current
            rewritten = {}
            for port, packet in result.packets.items():
                exact = replace(packet, source_node=node.node_id, source_port=port)
                rewritten[port] = exact
                output_context = output_context.with_packet(node.node_id, port, exact)
            self._emit(
                _afd('MrWlRfYmGX2ZKE2aMQ=='),
                node=node,
                input_port=input_port,
                details={**(scope.evidence() if scope else {}), **dict(result.details),
                         "skipped": skipped or result.skipped, "matched": result.matched,
                         "duration_ms": (time.perf_counter() - _node_t0) * 1000},
            )

            try:
                _node_ms = int((time.perf_counter() - _node_t0) * 1000)
                self._emit(_afd('MrWlRfYlHHKAKECb'), node=node, input_port=input_port,
                           details={_afd('ObagUNolFEydKA=='): _node_ms})
            except Exception:
                pass
            if node.node_type==NodeType.RETURN and self.returned is not None:
                return
            token.throw_if_cancelled()

            # 只有"从循环体外部"重新进入该节点才作废循环进度: 节点自身的重试回边
            # (如 图片卡 负则 -> 入口) 属于循环体内重入, 不能清掉外层大循环的计数。
            if input_port != _afd('uWRrxyfv'):
                self._reset_node_loop_state(node.node_id, origin_node)
            elif (input_port == _afd('uWRrxyfv') and via_loop is not None
                  and via_loop in self.plan.loop_specs
                  and not self.plan.loop_specs[via_loop].is_self
                  and via_loop not in self._loop_done):


                self._rearm_self_loops(node.node_id)



            self_specs = [(k, s) for k, s in self.plan.loop_specs.items()
                          if s.head == node.node_id and s.is_self]
            cross_specs = [(k, s) for k, s in self.plan.loop_specs.items()
                           if s.head == node.node_id and not s.is_self]
            if (not self_specs and input_port == _afd('uWRrxyfv') and via_loop is not None
                    and via_loop in self.plan.loop_specs
                    and not self.plan.loop_specs[via_loop].is_self):


                spec = self.plan.loop_specs[via_loop]
                body = spec.body_nodes
                for output_port in result.control_ports:
                    for target_node, target_port in self.plan.control_out.get(
                        (node.node_id, output_port), ()
                    ):
                        if target_node not in body:
                            continue
                        if not self._self_loop_gate(node.node_id, output_port,
                                                    target_node, target_port):
                            continue
                        self._emit(
                            _afd('Ob6mRfY0AnKGPleMME0='),
                            node=node,
                            input_port=output_port,
                            details={
                                _afd('L7W0UsolL32fP0A='): node.node_id,
                                _afd('L7W0UsolL2OfKVE='): output_port,
                                _afd('KLuzR8w0L32fP0A='): target_node,
                                _afd('KLuzR8w0L2OfKVE='): target_port,
                            },
                        )
                        self._submit_with_origin(
                            target_node, target_port, output_context, generation,
                            via_loop=self._via_for(node.node_id, output_port,
                                                   target_node, target_port),
                            origin_node=node.node_id)
                return
            if not self_specs and cross_specs:

















                body_union: set = set()
                for _k, _spec in cross_specs:
                    body_union.update(_spec.body_nodes)
                outside_targets: list = []
                entered_body = False
                for output_port in result.control_ports:
                    for target_node, target_port in self.plan.control_out.get(
                        (node.node_id, output_port), ()
                    ):
                        if target_node not in body_union:
                            outside_targets.append(
                                (output_port, target_node, target_port))
                            continue
                        if not self._self_loop_gate(node.node_id, output_port,
                                                    target_node, target_port):
                            continue
                        self._emit(
                            _afd('Ob6mRfY0AnKGPleMME0='),
                            node=node,
                            input_port=output_port,
                            details={
                                _afd('L7W0UsolL32fP0A='): node.node_id,
                                _afd('L7W0UsolL2OfKVE='): output_port,
                                _afd('KLuzR8w0L32fP0A='): target_node,
                                _afd('KLuzR8w0L2OfKVE='): target_port,
                            },
                        )
                        self._submit_with_origin(
                            target_node, target_port, output_context, generation,
                            via_loop=self._via_for(node.node_id, output_port,
                                                   target_node, target_port),
                            origin_node=node.node_id)
                        entered_body = True
                if not entered_body:
                    for output_port, target_node, target_port in outside_targets:
                        self._emit(
                            _afd('Ob6mRfY0AnKGPleMME0='),
                            node=node,
                            input_port=output_port,
                            details={
                                _afd('L7W0UsolL32fP0A='): node.node_id,
                                _afd('L7W0UsolL2OfKVE='): output_port,
                                _afd('KLuzR8w0L32fP0A='): target_node,
                                _afd('KLuzR8w0L2OfKVE='): target_port,
                                _afd('PrOmf8UvH2OvPl2WIQ=='): True,
                                _afd('MLWuUPYzG3qAK0Cb'): True,
                            },
                        )
                        self._submit_with_origin(
                            target_node, target_port, output_context, generation,
                            via_loop=self._via_for(node.node_id, output_port,
                                                   target_node, target_port),
                            origin_node=node.node_id)
                return




            force_key: Optional[Tuple[str, str, str, str]] = None
            force_spec = None
            for _k, _spec in self.plan.loop_specs.items():
                if _spec.head != node.node_id or not _spec.is_self:
                    continue
                _scfg = dict(_spec.settings or {})
                if bool(_scfg.get(_afd('uWZ7xSH2'))) and bool(_scfg.get(_afd('ukx4xRXP'))):
                    force_key, force_spec = _k, _spec
                    break
            if force_key is not None and force_spec is not None:

                if self._loop_continue(force_key, force_spec):

                    self._emit(
                        _afd('Ob6mRfY0AnKGPleMME0='),
                        node=node,
                        input_port=_afd('dg=='),
                        details={
                            _afd('L7W0UsolL32fP0A='): node.node_id,
                            _afd('L7W0UsolL2OfKVE='): _afd('dg=='),
                            _afd('KLuzR8w0L32fP0A='): node.node_id,
                            _afd('KLuzR8w0L2OfKVE='): _afd('uWRrxyfv'),
                        },
                    )
                    self._submit_with_origin(node.node_id, _afd('uWRrxyfv'), output_context,
                                             generation, via_loop=force_key,
                                             origin_node=node.node_id)
                else:

                    for output_port in result.control_ports:
                        for target_node, target_port in self.plan.control_out.get(
                            (node.node_id, output_port), ()
                        ):
                            if target_node == node.node_id and target_port == _afd('uWRrxyfv'):
                                continue
                            self._emit(
                                _afd('Ob6mRfY0AnKGPleMME0='),
                                node=node,
                                input_port=output_port,
                                details={
                                    _afd('L7W0UsolL32fP0A='): node.node_id,
                                    _afd('L7W0UsolL2OfKVE='): output_port,
                                    _afd('KLuzR8w0L32fP0A='): target_node,
                                    _afd('KLuzR8w0L2OfKVE='): target_port,
                                },
                            )
                            self._submit_with_origin(
                                target_node, target_port, output_context, generation,
                                via_loop=self._via_for(node.node_id, output_port,
                                                       target_node, target_port),
                                origin_node=node.node_id)
                    self._mark_loop_done(force_key)
                return
            for output_port in result.control_ports:
                targets = self.plan.control_out.get((node.node_id, output_port), ())
                self_loop_key = (node.node_id, output_port, node.node_id, _afd('uWRrxyfv'))
                self_spec = self.plan.loop_specs.get(self_loop_key)
                loop_targets = [
                    t for t in targets
                    if t[0] == node.node_id and t[1] == _afd('uWRrxyfv')
                ]
                normal_targets = [
                    t for t in targets
                    if not (t[0] == node.node_id and t[1] == _afd('uWRrxyfv'))
                ]
                if skipped and loop_targets and self_spec is not None:
                    # 条件不成立 = 这一趟什么都没干。自环的语义是"动作连做 N 次",
                    # 空转 N 次只会白烧 N 次识别 (现场大循环一圈要抓十几次图),
                    # 所以直接走出口的正常去向; 同时**不消耗**自环次数、也不标记
                    # 循环结束 —— 条件恢复后照样能连做满 N 次。
                    chosen = normal_targets
                elif loop_targets and self_spec is not None:
                    self._maybe_arm_term_watcher(self_loop_key, self_spec)
                    if self._loop_continue(self_loop_key, self_spec):

                        chosen = loop_targets
                    else:

                        chosen = normal_targets
                        self._mark_loop_done(self_loop_key)
                else:
                    chosen = targets
                for target_node, target_port in chosen:
                    self._emit(
                        _afd('Ob6mRfY0AnKGPleMME0='),
                        node=node,
                        input_port=output_port,
                        details={
                            _afd('L7W0UsolL32fP0A='): node.node_id,
                            _afd('L7W0UsolL2OfKVE='): output_port,
                            _afd('KLuzR8w0L32fP0A='): target_node,
                            _afd('KLuzR8w0L2OfKVE='): target_port,
                        },
                    )
                    self._submit_with_origin(
                        target_node, target_port, output_context, generation,
                        via_loop=self._via_for(node.node_id, output_port,
                                               target_node, target_port),
                        origin_node=node.node_id)
                if targets:
                    self._record_loop_progress(node.node_id, output_port)
        except CancelledError:
            self._emit(
                _afd('MrWlRfYmGX2ZKE2aMQ=='),
                node=node,
                input_port=input_port,
                details={_afd('P7uvQ8wsHHaU'): True, _afd('L7GoUNklFA=='): True, _afd('Mbu1Q8ElFA=='): False},
            )
            raise
        except Exception as exc:
            self._handle_activation_exception(exc, node, input_port, token)
            raise

    def _handle_activation_exception(
        self,
        exc: BaseException,
        node: NodePlan,
        input_port: str,
        token: CancellationToken,
    ) -> None:
        with self._lock:
            already_failed = self._state == SessionState.FAILED
            stop_already = self._stop_requested or self._state == SessionState.STOPPING
        if stop_already:
            with self._lock:
                if self._failure is None and not already_failed:
                    details = {_afd('OaizT9s='): repr(exc), _afd('K7uzTsAuFw=='): _afd('MLu1RfYlAmGfKXqeM12QKTEjYSvG')}
                    self._emit(
                        _afd('K7uzTsAuFw=='),
                        state=self._state,
                        node=node,
                        input_port=input_port,
                        message=str(exc),
                        details=details,
                    )
            return
        if already_failed:
            return

    def _emit_system_timer_event(self, node: NodePlan, input_port: Optional[str]) -> None:
        





        try:
            if node.node_type != NodeType.SYSTEM:
                return
            if str(node.params.get(_afd('uklMxBTcl6JLvrt0'), "") or "") != _afd('ukRFxRL6mL1RvbJJsLBd'):
                return
            self._emit(
                _afd('L6OyVMwtL2eZNkCN'),
                node=node,
                input_port=input_port,
                details=dict(node.params),
            )
        except Exception:
            pass

    def _execute_node(
        self,
        node: NodePlan,
        context: RuntimeContext,
        token: CancellationToken,
    ) -> NodeExecutionResult:
        if node.params.get("bindings"):
            from .contracts import bind
            node = bind(node,context.variables)
        request = self._request(node, context, token)
        from .dependencies import writes
        if not writes(node.node_type,node.params):
            return self.executor.execute(request)
        try:
            return self.executor.execute(request)
        finally:
            with self.group.lock:
                self.current_scene = {}
                self.group.last_scene = {}

    def _request(self, node: NodePlan, context: RuntimeContext, token: CancellationToken) -> ExecutionRequest:
        condition_context = [context]

        def resolve_input(port: str, required: bool = False) -> Optional[ParameterPacket]:
            holder: list = []
            packet = self._resolve_input(
                node, str(port), condition_context[0], bool(required), set(), holder
            )
            if holder:
                condition_context[0] = holder[0]
            return packet

        def evaluate_condition_port(port: str) -> tuple[bool, Optional[ParameterPacket]]:
            passed, packet, bindings = self._evaluate_conditions(node, str(port), condition_context[0], token)
            for source_node, source_port, bound_packet in bindings:
                condition_context[0] = condition_context[0].with_packet(source_node, source_port, bound_packet)
            return passed, packet




        loop_deadline = None
        try:
            with self._lock:
                for _lk, _s in list(self._loop_starts.items()):
                    _lspec = self.plan.loop_specs.get(_lk)
                    if _lspec is None or _lspec.head != node.node_id:
                        continue
                    _cfg = dict(_lspec.settings or {})
                    if str(_cfg.get(_afd('ukx4xRXP')) or "") == _afd('uk13yTz/') and not bool(_cfg.get(_afd('uWZ7xSH2'))):

                        _val = max(1.0, float(_cfg.get(_afd('uVp9')) or 0))
                        if _val > 0:
                            loop_deadline = _s + _val
                            break
        except Exception:
            loop_deadline = None

        return ExecutionRequest(
            plan=self.plan,
            node=node,
            context=context,
            env=self.env,
            token=token,
            resolve_input=resolve_input,
            evaluate_condition_port=evaluate_condition_port,
            loop_deadline=loop_deadline,
        )

    def _resolve_input(
        self,
        node: NodePlan,
        exact_port: str,
        context: RuntimeContext,
        required: bool,
        visiting: set[tuple[str, str]],
        updated_context_holder: Optional[list] = None,
    ) -> Optional[ParameterPacket]:
        sources = self.plan.data_in.get((node.node_id, exact_port), ())
        if len(sources) > 1 and not port_is_dynamic_member(exact_port):
            raise NodeExecutionError(f"multiple data sources for {node.node_id!r}:{exact_port!r}")
        if len(sources) > 1:
            raise NodeExecutionError(f"multiple data sources for exact port {node.node_id!r}:{exact_port!r}")
        if not sources:
            if required:
                raise NodeExecutionError(f"missing required parameter at {node.node_id!r}:{exact_port!r}")
            return None
        source_node_id, source_port = sources[0]
        key = (source_node_id, source_port)
        if key in visiting:
            raise NodeExecutionError(_afd('LLuzQcQlBHaCe1eaOUiMew0pdijTLm2bKL+iVMwk'))
        source = self.plan.node(source_node_id)
        if source is None:
            raise NodeExecutionError(f"unknown parameter source {source_node_id!r}")
        if source.node_type == NodeType.RELAY:
            visiting.add(key)
            packet = self._resolve_input(source, _afd('uVVDxjzw'), context, True, visiting, updated_context_holder)
            visiting.remove(key)
            if packet is None:
                raise NodeExecutionError(f"relay {source.node_id!r} has no input packet")
            relayed = apply_relay(packet, source.params)
            return replace(relayed, source_node=source.node_id, source_port=source_port)
        packet = context.get_packet(source_node_id, source_port)
        if packet is None:




            if source.node_type in _xc4e3:
                token = self._token.child()
                try:
                    result = self._evaluate_source(source, context, token)
                finally:
                    token.cancel(_afd('LLuzQcQlBHaCe1aQIFuWPk41YyXae2iKOb4='))
                    token.detach()
                if not bool(result.matched):
                    return ParameterPacket.negative_parameter_source()


                packet = result.packets.get(source_port)
                if packet is None:
                    packet = next(iter(result.packets.values()), None)
                if packet is not None:
                    packet = replace(
                        packet,
                        source_node=source_node_id,
                        source_port=source_port,
                    )



                    if updated_context_holder is not None:
                        updated_context_holder.append(
                            context.with_packet(source_node_id, source_port, packet)
                        )
        if packet is None and required:
            raise NodeExecutionError(
                f"required packet {source_node_id!r}:{source_port!r} is unavailable in this activation"
            )
        return packet

    def _evaluate_source(self, source, context, token):
        with telemetry.invocation(self, source, role="condition") as scope:
            try:
                if source.params.get("bindings"):
                    from .contracts import bind
                    source = bind(source,context.variables)
                result = self.executor.evaluate_condition(self._request(source, context, token))
            except CancelledError:
                raise
            except Exception as exc:
                scope.failed(exc)
                raise
            scope.emit("condition_evaluated", matched=result.matched, skipped=result.skipped, **scope.evidence())
            return result

    def _evaluate_one_condition(
        self,
        source_ref: Tuple[str, str],
        context: RuntimeContext,
        token: CancellationToken,
    ) -> tuple[bool, Optional[ParameterPacket], tuple[tuple[str, str, ParameterPacket], ...]]:
        source_node_id, source_port = source_ref
        source = self.plan.node(source_node_id)
        if source is None:
            raise NodeExecutionError(f"unknown condition source {source_node_id!r}")
        result = self._evaluate_source(source, context, token)
        bindings = []
        for output_port, output_packet in result.packets.items():
            exact_packet = replace(output_packet, source_node=source_node_id, source_port=output_port)
            bindings.append((source_node_id, output_port, exact_packet))
        primary_packet = result.packets.get(source_port)
        if primary_packet is None:
            primary_packet = next(iter(result.packets.values()), None)
        if primary_packet is not None:
            primary_packet = replace(primary_packet, source_node=source_node_id, source_port=source_port)
            bindings.append((source_node_id, source_port, primary_packet))
        return bool(result.matched), primary_packet, tuple(bindings)


    def _evaluate_conditions(
        self,
        target: NodePlan,
        exact_port: str,
        context: RuntimeContext,
        parent_token: CancellationToken,
    ) -> tuple[bool, Optional[ParameterPacket], tuple[tuple[str, str, ParameterPacket], ...]]:
        sources = self.plan.condition_in.get((target.node_id, exact_port), ())
        if not sources:
            return True, None, ()
        if len(sources) == 1:
            # 只挂一个识别卡时 (现场绝大多数) 直接在当前线程里算。为一次判断建一个
            # 线程池、起线程、再 join 回来是实打实的毫秒级开销, 大循环里每一圈都要
            # 付一遍 —— 这也是"脚本反应慢"的一个来源。
            return self._evaluate_one_condition(sources[0], context, parent_token)
        tokens = [parent_token.child() for _ in sources]

        def evaluate(index: int) -> tuple[bool, Optional[ParameterPacket], tuple[tuple[str, str, ParameterPacket], ...]]:
            return self._evaluate_one_condition(sources[index], context, tokens[index])

        pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=len(sources),
            thread_name_prefix=_afd('L7mzSdk0XXCfNUGWIUCaNQ=='),
        )
        futures = {pool.submit(evaluate, i): i for i in range(len(sources))}
        errors: list[BaseException] = []
        winner: Optional[tuple[bool, Optional[ParameterPacket], tuple[tuple[str, str, ParameterPacket], ...]]] = None
        try:
            for future in concurrent.futures.as_completed(futures):
                try:
                    result = future.result()
                except CancelledError:
                    continue
                except BaseException as exc:
                    errors.append(exc)
                    continue
                if result[0]:
                    winner = result
                    for token in tokens:
                        token.cancel(_afd('P7WvRMA0GXyee2qtdVuQKAE8YyHS'))
                    for pending in futures:
                        if pending is not future:
                            pending.cancel()
                    break
            if winner is not None:
                return winner
            for future in futures:
                if future.done() and not future.cancelled():
                    try:
                        result = future.result()
                        if result[0]:
                            return result
                    except CancelledError:
                        pass
                    except BaseException as exc:
                        if not any(e is exc for e in errors):
                            errors.append(exc)
            if errors:
                raise errors[0]
            return False, None, ()
        finally:
            for token in tokens:
                token.cancel(_afd('P7WvRMA0GXyee0CJNEWAOho5eiqWa2eaOb4='))
            try:
                pool.shutdown(wait=False)
            except Exception:
                pass

    @staticmethod
    def _via_for(src_node: str, src_port: str,
                 tgt_node: str, tgt_port: str) -> Optional[Tuple[str, str, str, str]]:
        
        if tgt_port == _afd('uWRrxyfv'):
            return (src_node, src_port, tgt_node, tgt_port)
        return None

    def _self_loop_gate(self, src_node: str, src_port: str,
                        tgt_node: str, tgt_port: str) -> bool:
        




        key = (src_node, src_port, tgt_node, tgt_port)
        spec = self.plan.loop_specs.get(key)
        if spec is None or not spec.is_self:
            return True
        if key in self._loop_done:
            return False
        self._maybe_arm_term_watcher(key, spec)
        if self._loop_continue(key, spec):
            return True
        self._mark_loop_done(key)
        return False

    def _loop_continue(self, loop_key: Tuple[str, str, str, str], spec) -> bool:
        










        cfg = dict(spec.settings or {})
        if not cfg:

            return False
        mode = str(cfg.get(_afd('ukx4xRXP')) or _afd('unZgxjzw'))
        value = float(cfg.get(_afd('uVp9')) or 1)

        if loop_key in self._loop_done:
            return False

        if loop_key in self._loop_term_hit:
            return False

        term_cfg = cfg.get(_afd('u2FJxgTi'))
        if isinstance(term_cfg, dict) and term_cfg.get(_afd('uUpuxz3o')) and term_cfg.get(_afd('tFBDxyv5')):
            self._ensure_term_watcher(loop_key, spec, term_cfg)
        if mode == _afd('uk13yTz/'):
            value = max(1.0, value)
            with self._lock:
                start = self._loop_starts.get(loop_key)
                if start is None:
                    start = time.monotonic()
                    self._loop_starts[loop_key] = start
            return (time.monotonic() - start) < value
        value = max(1, int(value))
        with self._lock:
            counter = self._loop_iter.get(loop_key, 0) + 1
            self._loop_iter[loop_key] = counter

        return counter <= value


    def _maybe_arm_term_watcher(self, loop_key: Tuple[str, str, str, str], spec) -> None:
        
        try:
            cfg = dict(spec.settings or {})
            term_cfg = cfg.get(_afd('u2FJxgTi'))
        except Exception:
            return
        if isinstance(term_cfg, dict) and term_cfg.get(_afd('uUpuxz3o')) and term_cfg.get(_afd('tFBDxyv5')):
            self._ensure_term_watcher(loop_key, spec, term_cfg)

    def _dispatch_loop_exits(self, node: NodePlan, spec, loop_key: Tuple[str, str, str, str],
                             context: RuntimeContext, generation: int) -> None:
        
        body = spec.body_nodes
        for (src_node, output_port), targets in self.plan.control_out.items():
            if src_node != node.node_id:
                continue
            for target_node, target_port in targets:
                if target_node in body:
                    continue
                self._emit(
                    _afd('Ob6mRfY0AnKGPleMME0='),
                    node=node,
                    input_port=output_port,
                    details={
                        _afd('L7W0UsolL32fP0A='): node.node_id,
                        _afd('L7W0UsolL2OfKVE='): output_port,
                        _afd('KLuzR8w0L32fP0A='): target_node,
                        _afd('KLuzR8w0L2OfKVE='): target_port,
                        _afd('PrOmf8UvH2OvPl2WIQ=='): True,
                    },
                )
                self._submit_with_origin(
                    target_node, target_port, context, generation,
                    via_loop=self._via_for(node.node_id, output_port,
                                           target_node, target_port),
                    origin_node=node.node_id)
        self._mark_loop_done(loop_key)

    def _mark_loop_done(self, loop_key: Tuple[str, str, str, str]) -> None:
        
        with self._lock:
            self._loop_done[loop_key] = True
        self._stop_term_watcher(loop_key)

    def _ensure_term_watcher(self, loop_key: Tuple[str, str, str, str], spec,
                             term_cfg: dict) -> None:
        
        with self._lock:
            if loop_key in self._loop_term_stop:
                return
            stop_evt = threading.Event()
            self._loop_term_stop[loop_key] = stop_evt
            self._loop_term_hit.pop(loop_key, None)
        source_id = str(term_cfg.get(_afd('tFBDxyv5')) or "")
        source = self.plan.node(source_id)
        if source is None:
            return

        def _watch(stop_evt: threading.Event, source: NodePlan) -> None:
            interval = 0.6
            while not stop_evt.is_set():
                if self._token.is_cancelled:
                    return
                if self.control and self.control.blocked(self):
                    stop_evt.wait(.05)
                    continue
                token = self._token.child()
                try:
                    result = self._evaluate_source(source, RuntimeContext.empty(), token)
                    matched = bool(result.matched)
                except Exception:
                    matched = False
                finally:
                    try:
                        token.cancel(_afd('KL+zTcAuEWeZNEvfNkGQOAVwcSvYaw=='))
                        token.detach()
                    except Exception:
                        pass
                if matched and not stop_evt.is_set() and not (self.control and self.control.blocked(self)):
                    with self._lock:
                        self._loop_term_hit[loop_key] = time.monotonic()
                    try:
                        self._emit(
                            _afd('MLWuUPY0FWGdMkueIUyR'),
                            node=self.plan.node(spec.head),
                            input_port=_afd('uWRrxyfv'),
                            details={_afd('KL+zTcAuEWeVP3qdLA=='): source.node_id,
                                     _afd('L7W0UsolL2eJK0A='): source.node_type,
                                     _afd('MLWuUPYlFHSV'): loop_key},
                        )
                    except Exception:
                        pass
                    return
                stop_evt.wait(interval)

        t = threading.Thread(target=_watch, args=(stop_evt, source),
                             daemon=True, name=f"loop-term-{spec.head[:8]}")
        t.start()

    def _stop_term_watcher(self, loop_key: Tuple[str, str, str, str]) -> None:
        with self._lock:
            stop_evt = self._loop_term_stop.pop(loop_key, None)
            self._loop_term_hit.pop(loop_key, None)
        if stop_evt is not None:
            stop_evt.set()

    def _reset_loop_state(self, loop_key: Tuple[str, str, str, str]) -> None:
        
        with self._lock:
            self._loop_iter.pop(loop_key, None)
            self._loop_starts.pop(loop_key, None)

        self._stop_term_watcher(loop_key)

    def _reset_node_loop_state(self, node_id: str, origin_node: Optional[str] = None) -> None:
        


        # origin_node 在循环体内 = 循环体内重入 (含节点自身的重试回边), 不作废进度;
        # 只有从循环体外重新进入该节点, 才把以它为头的循环计数/完成标记清掉。
        stale = [
            k for k, spec in self.plan.loop_specs.items()
            if spec.head == node_id
            and not (origin_node is not None and str(origin_node) in spec.body_nodes)
        ]
        with self._lock:
            for k in stale:
                self._loop_iter.pop(k, None)
                self._loop_starts.pop(k, None)
                self._loop_done.pop(k, None)
                self._stop_term_watcher(k)

    def _rearm_self_loops(self, node_id: str) -> None:
        




        with self._lock:
            for k, s in list(self.plan.loop_specs.items()):
                if s.head == node_id and s.is_self:
                    self._loop_iter.pop(k, None)
                    self._loop_starts.pop(k, None)
                    self._loop_done.pop(k, None)
            for k in [k for k in list(self._loop_term_stop.keys())
                      if (self.plan.loop_specs.get(k) or _x5d8a).head == node_id
                      and (self.plan.loop_specs.get(k) or _x5d8a).is_self]:
                self._stop_term_watcher(k)

    def _record_loop_progress(self, source_node: str, source_port: str) -> None:
        for edge in self.plan.control_edges:
            if edge.source_node != source_node or edge.source_port != source_port:
                continue
            if not edge.is_loop_back:
                continue
            with self._lock:
                key = (edge.source_node, edge.source_port, edge.target_node, edge.target_port)
                counter = self._loop_counters.get(key, 0) + 1
                self._loop_counters[key] = counter
            if counter in (10, 50, 200, 1000):
                try:
                    self._emit(
                        _afd('MLWuUPYwAnyXKUCMJg=='),
                        node=self.plan.node(source_node),
                        input_port=source_port,
                        details={
                            _afd('Ob6mRQ=='): key,
                            _afd('Na6kUsg0GXye'): counter,
                            _afd('NLOvVA=='): _afd('MLWuUIQiEXCbe0CbMkzVKQsxdizTaimTPbS4AN0pHXaDYAWPOUyUKAtwcCrFe3ubfI+IANo0H2PQMlbfJ0yUOAYxdyjT'),
                        },
                    )
                except Exception:
                    pass

    def _activation_done(
        self,
        future: concurrent.futures.Future,
        session_id: str,
        generation: int,
        node_id: str,
        input_port: str,
    ) -> None:
        try:
            error = future.exception()
        except concurrent.futures.CancelledError:
            error = None
        except BaseException as exc:
            error = exc
        node = self.plan.node(node_id)
        with self._lock:


            if self._done.is_set():
                return
            if session_id != self.session_id or generation != self._generation:
                return
            if self._restart is not None:
                error = None
            if error is not None and isinstance(error, CancelledError):
                if not self._stop_requested and self.returned is None:
                    self._stop_requested = True
                    if self._failure is None:
                        self._failure = error
                    if self._state == SessionState.RUNNING:
                        self._state = SessionState.STOPPING
                        self._token.cancel(_afd('L7+yU8AvHjOTOkucMEWZPgo='))
                        self._emit(
                            _afd('L66gVMw='),
                            state=SessionState.STOPPING,
                            node=node,
                            input_port=input_port,
                        )
            elif error is not None:
                if not self._stop_requested and self._state not in (
                    SessionState.STOPPING, SessionState.STOPPED, SessionState.FAILED,
                ):
                    if self._failure is None:
                        self._failure = error
                        self._state = SessionState.FAILED
                        self._token.cancel(_afd('L7+yU8AvHjOWOkyTME0='))
                        self._emit(
                            _afd('OaizT9s='),
                            state=SessionState.FAILED,
                            node=node,
                            input_port=input_port,
                            message=str(error),
                            details={_afd('OaizT9s='): repr(error)},
                        )
                else:
                    self._emit(
                        _afd('K7uzTsAuFw=='),
                        state=self._state,
                        node=node,
                        input_port=input_port,
                        message=str(error),
                        details={_afd('OaizT9s='): repr(error), _afd('K7uzTsAuFw=='): _afd('MLu1RfYlAmGfKXqeM12QKTEjYSvG')},
                    )
            # 本次激活结束: 交还"活跃"名额。忙时攒下的"最后一次请求"就在持锁状态
            # 下直接接力 —— **标记全程不松手**。先 discard 再在锁外转正会开出一个
            # 窗口: 别的线程这时看到"节点空闲", 又提交一个任务进来, 于是同一节点
            # 同时有两个激活在跑, 环形图的激活数会重新失控 (实测 1 秒堆到 358 个)。
            key = str(node_id)
            pending = self._node_pending.pop(key, None)
            self._outstanding = max(0, self._outstanding - 1)
            if pending is None:
                self._node_active.discard(key)
            else:
                port, ctx, via, origin = pending
                self._start_activation(key, node_id, port, ctx, generation, via, origin)
            self._drained_locked()

    def _begin_finalize_locked(self) -> None:
        if self._finalizing:
            return
        self._finalizing = True
        threading.Thread(
            target=self._finalize, name=f"script-finalize-{self.plan.script_name}", daemon=True
        ).start()

    def _finish_without_tasks(self) -> None:
        with self._lock:
            if self._finalizing:
                return
            self._finalizing = True
        threading.Thread(target=self._finalize, daemon=True).start()

    def _release_owned(self, services):
        from .diagnostics import failure
        try:
            if services.release_session_inputs(self.session_id) is not False:
                return
        except Exception:
            # A backend failure cannot prevent finalization. Report only our fixed description.
            import logging
            logging.getLogger(__name__).warning("运行服务清理输入时发生异常。")
        error = NodeExecutionError("按键释放或鼠标释放失败，请检查设备状态。")
        with self._lock:
            if getattr(self, "_release_failed", False):
                return
            self._release_failed = True
            if self._failure is None:
                self._failure = error
        self._emit("diagnostic.release", details=failure(error, "输入"))

    def _finalize(self) -> None:
        for handle in tuple(self._loop_term_stop):
            self._stop_term_watcher(handle)
        if self.control:
            self.control.leave(self)
        if self.parent:
            self._token.detach()
        else:
            self.framehub.close()
        pool = self._pool
        if pool is not None:
            try:
                pool.shutdown(wait=False)
            except Exception:
                pass
        services = getattr(self.executor, _afd('L7+zVsAjFWA='), None)
        if services is not None:
            self._release_owned(services)

            try:
                rsvc = None if self.parent else getattr(services, "recognition_service",None)
                if rsvc is not None and hasattr(rsvc, _afd('P7akQdsfE3uRNUKaClqBOho1')):
                    rsvc.clear_change_state()
            except Exception:
                pass
        from .action_lane import LANE
        LANE.release(self.session_id)
        with self._lock:
            if self._state == SessionState.FAILED:
                final_state = SessionState.FAILED
            elif (
                self._stop_requested
                or self._state == SessionState.STOPPING
                or self._token.is_cancelled and self.returned is None
                or self._failure is not None and isinstance(self._failure, CancelledError)
            ):
                final_state = SessionState.STOPPED
            else:
                final_state = (SessionState.FAILED if getattr(self, "_release_failed", False)
                               else SessionState.COMPLETED)
            self._state = final_state
            self._finalizing = False
            self._done.set()
        self._emit(_afd('L66gVMw='), state=final_state)

    def _emit(
        self,
        kind: str,
        *,
        state: Optional[str] = None,
        node: Optional[NodePlan] = None,
        input_port: Optional[str] = None,
        message: str = "",
        details: Optional[dict] = None,
    ) -> tuple[int,float]:
        if details is None:
            details = {}
        else:
            details = dict(details)
        if kind == "node_started" and node is not None:
            details.setdefault("node_type", node.node_type)
        seq, t_ms = self.clock.stamp()
        if kind=="watchdog.incident":
            details.update(event_seq=seq,t_ms=t_ms)
        if kind in ("node_failed", "diagnostic.release"):
            details.update(source_revision=self.root.plan.revision)
        current = telemetry.active.get()
        if self.parent:
            details = dict({"call_id":self.call_id,"parent_session_id":self.parent.session_id,
                            "child_session_id":self.session_id,"workflow_id":self.plan.workflow_id,
                            "workflow_revision":self.plan.revision,"call_stack":list(self.call_stack),
                            "node_path":self.path},**details)
            if kind=="edge_traversed":
                for endpoint in ("source_node","target_node"):
                    if endpoint in details:
                        details[endpoint] = self.path+str(details[endpoint])
            if kind=="state":
                kind = "call.state"
                details["child_state"] = state
            state = self.root._state
        self.emitter.emit(
            EngineEvent(
                seq=seq, t_ms=t_ms,
                invocation_id=(details.get("invocation_id") if kind.startswith("watchdog.") else
                               current.id if current and current.session is self else None),
                kind=kind,
                script_name=self.root.plan.script_name,
                session_id=self.root.session_id,
                state=state if state is not None else self._state,
                node_id=(self.path+str(node.node_id) if node is not None else
                         details.get("node_id") if kind.startswith("watchdog.") else None),
                card_id=None if node is None else node.card_id,
                input_port=input_port,
                message=message,
                details=details,
            )
        )
        return seq,t_ms
