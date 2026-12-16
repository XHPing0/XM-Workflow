from __future__ import annotations
import base64 as _afb
_afk = b"\xdb\xa4\xcf\xf3\x87a\x18C#5\xf1z\xdb\xd7\xb9@k'\xf7\xdeb\xd2O'"
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import concurrent.futures
import time
from dataclasses import replace
from types import MappingProxyType
from typing import Any, Mapping, Optional

from ..cancellation import CancelledError, CancellationToken
from .. import telemetry
from ..combination import Combination
from ..framehub import Round, Unavailable
from ..services.base import RecognitionOutcome
from ..detection import DetectorState, one_step
from ..models import NodePlan, NodeType
from ..services import DefaultRuntimeServices, NodeExecutionError, RuntimeServices
from ..values import ParameterPacket, is_negative_parameter_source
from .base import ExecutionRequest, NodeExecutionResult


_x645a = (NodeType.COLOR, NodeType.IMAGE, NodeType.OCR, NodeType.CHANGE)
_x6885 = (NodeType.KEYBOARD, NodeType.MOUSE)
_x3878 = (NodeType.KEYBOARD, NodeType.MOUSE, NodeType.DELAY, NodeType.SYSTEM)
_MAX_COMPOSITE_MEMBERS = 32


def _x602f() -> NodeExecutionResult:
    
    return NodeExecutionResult(
        (_afd('PiN1FgjC'),),
        matched=False,
        skipped=True,
        details={_afd('qM+mg/cEfBxBTK4KuqXYLQ5Tkqw9oSBSqceq'): True},
    )


from ..action_lane import send
from ..supervision import local_time, wait_boundary, wait_delay


class DefaultNodeExecutor:
    def __init__(self, services: Optional[RuntimeServices] = None, *, composite_workers: int = 8,
                 composite_member_idle_ms: int = 5) -> None:
        self._services = services or DefaultRuntimeServices()
        self._composite_workers = max(1, int(composite_workers))
        self._composite_member_idle = max(0.0, int(composite_member_idle_ms)) / 1000.0

    @property
    def services(self) -> RuntimeServices:
        return self._services

    def execute(self, request: ExecutionRequest) -> NodeExecutionResult:
        request.token.throw_if_cancelled()
        node_type = request.node.node_type
        if node_type == NodeType.RELAY:
            raise NodeExecutionError(_afd('qcGjkv5BdixHUIJauLbXLgRT17wH8ipfvse6h+IFOCJQFZcWtKCZLgRDkq0='))
        if node_type == NodeType.START_STOP:
            raise NodeExecutionError(_afd('qNCugfNBdixHUIJauLbXLgRT17wH8ipfvse6h+IFOCJQFZ4Iv77XIRle17ANtipU'))
        if node_type in (NodeType.CALL,NodeType.RETURN,NodeType.PROGRESS):
            from .calls import dispatch
            return dispatch(self._services,request)
        if node_type == NodeType.SCENE:
            from .scenes import select_scene
            return select_scene(self._services,request)
        if node_type == NodeType.STABILITY:
            from .stability import wait
            return wait(self._services, request, request.node.params)
        if node_type == NodeType.DELAY:
            return telemetry.call("wait_ms", self._delay, request)
        if node_type in _x645a:
            return self._recognize(request)
        if node_type in _x6885:
            return self._action(request)
        if node_type == NodeType.RECORDING:
            p = self._with_runtime_fields(request)
            outcome = send(request,lambda:self._services.play_recording(p,request.env,request.token),
                           node_type,p,request.env)
            return NodeExecutionResult(("出口",), details=outcome.details)
        if node_type == NodeType.SYSTEM:
            p = self._with_runtime_fields(request)
            outcome = send(request,lambda:self._services.execute_system(p,request.env,request.token),
                           node_type,p,request.env)
            return NodeExecutionResult((_afd('PiN1FgjC'),), details=outcome.details)
        if node_type == NodeType.COMPOSITE:
            return self._composite(request)
        if node_type == NodeType.SEQUENCE:
            return self._sequence(request)
        raise NodeExecutionError(f"unsupported node type: {node_type!r}")

    def evaluate_condition(self, request: ExecutionRequest) -> NodeExecutionResult:
        if request.node.node_type in _x645a:
            # 条件求值 (循环终止侦测 / 条件口) 只判"匹配没匹配", 绝不代用户点鼠标:
            # 「正则点击」只在卡片作为流程节点真正执行时才动手 (终止侦测是后台
            # 轮询的, 若在这里点, 会每 0.6 秒点一次, 现场就是"鼠标自己乱点")。
            return self._recognize(request, allow_click=False)
        if request.node.node_type == NodeType.COMPOSITE:
            return self._composite(request)
        raise NodeExecutionError(f"node {request.node.node_id!r} cannot be used as a condition")

    def _with_runtime_fields(self, request: ExecutionRequest) -> Mapping[str, Any]:
        node = request.node
        params: Any = node.params
        if not isinstance(params, Mapping):
            params = {}
        updated = dict(params)
        updated.setdefault(_afd('hPurmvQRdCJaap8btrI='), str(node.display_name or ""))
        updated.setdefault(_afd('hPuskvUFRypH'), str(node.card_id or ""))
        updated.setdefault(_afd('hPuhnOMERypH'), str(node.node_id or ""))
        return MappingProxyType(updated)

    def _resolve(self, request: ExecutionRequest, port: str, required: bool = False) -> Optional[ParameterPacket]:
        try:
            return request.resolve_input(port, required=required)
        except TypeError:
            packet = request.resolve_input(port)
            if required and packet is None:
                raise NodeExecutionError(f"missing required parameter at {request.node.node_id!r}:{port!r}")
            return packet

    @property
    def supervised_delay(self):
        scope = telemetry.active.get()
        session = getattr(scope, "session", None)
        return wait_delay if getattr(session, "control", None) is not None else None

    def _delay(self, request: ExecutionRequest) -> NodeExecutionResult:
        params = request.node.params
        mode = str(params.get(_afd('Ph95Gzj+/uuC0E31'), _afd('Pj91Fin7/fiV3U7l')) or _afd('Pj91Fin7/fiV3U7l'))
        if mode == _afd('Mj5AFRvb/fiV3U7l'):
            lo = self._int(params.get(_afd('PS5ZFg3J/t+j0EH1PlcF'), 0), _afd('PS5ZFg3J/t+j0EH1PlcF'))
            hi = self._int(params.get(_afd('PS5ZFg3J/t+j0FXdPlcF'), 0), _afd('PS5ZFg3J/t+j0FXdPlcF'))
            lo, hi = min(lo, hi), max(lo, hi)
            milliseconds = request.env.random.randint(lo, hi)
        else:
            milliseconds = self._int(params.get(_afd('PTN5GhLe'), 0), _afd('PTN5GhLe'))
        wait_delay(request.token, milliseconds)
        return NodeExecutionResult((_afd('PiN1FgjC'),), details={_afd('ts2jn+4SfSBMW5UJ'): milliseconds})

    @staticmethod
    def _output_packet(kind, outcome, node_id, port):
        packet = outcome.packet
        if kind == NodeType.CHANGE:
            # A missing target must replace even a previously cached packet.
            # Do not let a fallback mouse position turn a miss into a click.
            if not outcome.matched or "direction_center" not in packet.fields:
                packet = ParameterPacket.negative_parameter_source()
        return replace(packet, source_node=node_id, source_port=port)

    def _recognize(self, request: ExecutionRequest, *,
                   allow_click: bool = True) -> NodeExecutionResult:
        required = bool(request.node.params.get(_afd('PxlwFBPJ/P+D0HTfPlg7pv6X'), False))
        packet = self._resolve(request, _afd('PitNFRLR'), required=required) if _afd('PitNFRLR') in request.node.inputs else None



        if is_negative_parameter_source(packet):
            return _x602f()
        outcome = self._services.recognize(
            request.node.node_type,
            request.node.params,
            request.env,
            request.token,
            packet,
            node_id=str(request.node.node_id or ""),
        )
        if bool(allow_click) and bool(outcome.matched):
            self._regex_click_if_enabled(request, outcome)
        exact = self._output_packet(request.node.node_type, outcome, request.node.node_id, "参数")
        packets = {_afd('PitNFRLR'): exact} if _afd('PitNFRLR') in request.node.outputs else {}
        return NodeExecutionResult(
            (_afd('PQlsFg/4') if outcome.matched else _afd('MxBQFg/4'),),
            packets,
            matched=bool(outcome.matched),
            details=outcome.details,
        )

    def _regex_click_if_enabled(self, request: ExecutionRequest, outcome) -> None:
        """图片/OCR 卡片的「正则点击」: 命中时在识别结果中心点一下左键。

        注入通道与输入模式由卡片自己的两个参数决定 (与键盘/鼠标卡片同一套语义):
          * 正则点击输入模式: 前台模式 / 后台模式
          * 正则点击注入模型: 普通键鼠 / HID驱动 / 罗技驱动 / 虚拟驱动
        后台输入只支持普通键鼠通道 —— 这里再兜一次底, 免得手改脚本参数绕过设置窗。
        点击坐标用识别服务给出的 matched_result_center (绑定了窗口就是客户区坐标)。
        """
        params = request.node.params
        try:
            enabled = bool(params.get('正则点击', False))
        except Exception:
            enabled = False
        if not enabled:
            return
        try:
            center = outcome.details.get('matched_result_center')
        except Exception:
            center = None
        if center is None:
            # 命中但拿不到中心 (例如反向判断命中 = 没识别到) -> 不点, 也不报错
            return

        input_mode = str(params.get('正则点击输入模式', '前台模式') or '前台模式')
        if input_mode not in ('前台模式', '后台模式'):
            input_mode = '前台模式'
        inject_mode = str(params.get('正则点击注入模型', '普通键鼠') or '普通键鼠')
        if inject_mode not in ('普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动'):
            inject_mode = '普通键鼠'
        if input_mode == '后台模式' and inject_mode != '普通键鼠':
            inject_mode = '普通键鼠'

        env = request.env
        try:
            env = env.with_target_window(params)
        except Exception:
            pass
        # 「按住 + 长按时长 10ms」而不是「单击」: 正则点击在界面上没有时长控件,
        # 而瞬时(0ms)的按下→抬起在模拟器/游戏里经常整个丢失 (主机一秒才轮询几次输入),
        # 所以这里给一个固定 10ms 的按住时长 —— 足够被判到, 又远短于人能感知的点击。
        click_params = MappingProxyType({
            '执行方式': '按住',
            '长按时长': 10,
            '按键': '左键',
            '输入模式': input_mode,
            '注入模型': inject_mode,
            '移动方式': '闪现',
        })
        click_packet = ParameterPacket(fields={'识别结果中心': center}, metadata=outcome.packet.metadata)
        send(request,lambda:self._services.execute_action(NodeType.MOUSE,click_params,env,request.token,click_packet),
             NodeType.MOUSE,click_params,env,click_packet)

    def _action(self, request: ExecutionRequest) -> NodeExecutionResult:
        required = bool(request.node.params.get(_afd('PxlwFBPJ/P+D0HTfPlg7pv6X'), False))
        packet = self._resolve(request, _afd('PitNFRLR'), required=required) if _afd('PitNFRLR') in request.node.inputs else None

        if is_negative_parameter_source(packet):
            return _x602f()
        def action():
            return send(request,lambda:self._services.execute_action(request.node.node_type,request.node.params,
                        request.env,request.token,packet),request.node.node_type,request.node.params,request.env,packet)
        if "post_wait" in request.node.params:
            from .stability import wait
            return wait(self._services, request, request.node.params["post_wait"], action=action)
        outcome = action()
        return NodeExecutionResult((_afd('PiN1FgjC'),), details=outcome.details)

    def _composite(self, request: ExecutionRequest) -> NodeExecutionResult:
        members, settings = self._members(request.node)
        if any(member not in _x645a for member in members):
            raise NodeExecutionError(_afd('uMuig+gScTdGFZwftrXcMhgHmqsRpm9FvoSsnOsOam8DXJwbvLKVYARV15EhgA=='))
        if not members:
            raise NodeExecutionError(_afd('uMuig+gScTdGFZkbqPfXL0tKkrMAtz1U'))
        if len(members) > _MAX_COMPOSITE_MEMBERS:
            raise NodeExecutionError(
                f"composite exceeds {_MAX_COMPOSITE_MEMBERS} members (got {len(members)})"
            )

        inputs = []
        for index, params in enumerate(settings, 1):
            port = f"#{index} 参数"
            packet = self._resolve(request, port, required=bool(params.get("使用传入参数"))) if port in request.node.inputs else None
            if is_negative_parameter_source(packet):
                return _x602f()
            inputs.append(packet)
        states = [DetectorState() for _ in members]
        indices = range(len(members))
        token = request.token.child()
        started = local_time()

        parent = telemetry.active.get()
        group = Combination(request.node.params, len(members))
        virtual = getattr(self._services, "combo_frame", None)
        number = 0

        def evaluate(i):
            token.throw_if_cancelled()
            member_id = f"{request.node.node_id}#{i+1}"
            with one_step(states[i]):
                if parent is None:
                    return self._services.recognize(members[i], settings[i], request.env, token,
                                                    inputs[i], node_id=member_id)
                member = replace(request.node, node_id=member_id, node_type=members[i], params=settings[i])
                with telemetry.invocation(parent.session, member, role="member") as scope:
                    scope.round = current
                    try:
                        outcome = self._services.recognize(members[i], settings[i], request.env, token,
                                                           inputs[i], node_id=member_id)
                    except Unavailable as exc:
                        outcome = RecognitionOutcome(False, ParameterPacket.empty(),
                                                     {"status": "unavailable", "error": str(exc)})
                    scope.emit("condition_evaluated", matched=outcome.matched, parent_id=parent.id,
                               status="error" if outcome.details.get("error") else "ok", **scope.evidence())
                    return outcome

        # One round at a time: never merge a slow member's previous result
        # with a fast member's following result. Polling belongs to the parent.
        pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=min(self._composite_workers, len(members)), thread_name_prefix="xm-condition")
        try:
            while True:
                token.throw_if_cancelled()
                if wait_boundary(token):
                    states = [DetectorState() for _ in members]
                    group = Combination(request.node.params,len(members))
                number += 1
                current = Round()
                snapshot = tuple(pool.map(evaluate, indices))
                token.throw_if_cancelled()
                pending = [i for i in indices if states[i].pending]
                sources = tuple(o.details.get("stream_id") for o in snapshot)
                if virtual:
                    stamp, elapsed, more = virtual(request.node.node_id, members, number, group.interval)
                else:
                    stamp = tuple(o.details.get("frame_id") for o in snapshot)
                    if not any(stamp):
                        stamp = number
                    elapsed, more = (local_time() - started) * 1000, True
                if number == 1:
                    origin = elapsed if virtual else 0
                values = [None if o.details.get("error") or o.details.get("status") in ("unavailable", "error")
                          else bool(o.matched) for o in snapshot]
                result = group.step(values, stamp, elapsed, sources)
                members_log = tuple({**o.details, "matched": values[i], "effective": result["effective"][i],
                                     "negated": group.negate[i], "index": i+1} for i, o in enumerate(snapshot))
                if parent is not None and sources[0]:
                    parent.frame = {k: snapshot[0].details[k] for k in ("frame_id", "stream_id", "captured_ms")
                                    if k in snapshot[0].details}
                remaining = min((float(settings[i].get("超时秒数", 0))*1000 - (elapsed-origin)
                                 for i in pending if settings[i].get("超时模式") == "限时"), default=None)
                if group.temporal or "timeout_ms" in request.node.params:
                    limit = group.timeout - (elapsed-origin)
                    remaining = min(remaining, limit) if remaining is not None else limit
                timed_out = remaining is not None and remaining <= 0
                if timed_out and result["matched"] is not None:
                    result.update(matched=False, reason="timeout", output_port="负则")
                if virtual:
                    self._services.combinations.append(dict(node_id=str(request.node.node_id), frame_id=stamp,
                        t_ms=elapsed, raw=values, **result))
                if parent is not None:
                    parent.emit("combination.sample", members=members_log, **result)
                if result["matched"] is None:
                    fault = Unavailable("组合需要的画面或识别结果不可用，已阻止按未命中执行。")
                    missing = next((i for i,value in enumerate(values,1) if value is None), None)
                    if missing:
                        fault.member_index = missing
                    raise fault
                if result["matched"] or timed_out or not more or not (pending or group.temporal):
                    break
                if not virtual:
                    interval = max([group.interval if group.temporal else 10] +
                                   [int(settings[i].get("轮询间隔ms", 200)) for i in pending])
                    token.wait((min(interval, remaining) if remaining is not None else interval) / 1000)
        finally:
            token.cancel("组合判定结束")
            pool.shutdown(wait=False, cancel_futures=True)
        request.token.throw_if_cancelled()
        matched = result["matched"]
        packets = {}
        for i, outcome in enumerate(snapshot):
            port = f"#{i+1} 参数"
            if port in request.node.outputs:
                packets[port] = (self._output_packet(members[i], outcome, request.node.node_id, port)
                                 if values[i] is not None and not group.negate[i] and
                                 (values[i] or group.op == "all") else ParameterPacket.negative_parameter_source())
        if "参数" in request.node.outputs:
            packets["参数"] = (self._output_packet(members[0], snapshot[0], request.node.node_id, "参数")
                               if values[0] is not None and not group.negate[0] and
                               (values[0] or group.op == "all") else ParameterPacket.negative_parameter_source())
        return NodeExecutionResult(("正则" if matched else "负则",), packets, matched=matched,
                                   details={**result, "members": members_log})

    def _sequence(self, request: ExecutionRequest) -> NodeExecutionResult:
        members, settings = self._members(request.node)
        if any(member not in _x3878 for member in members):
            raise NodeExecutionError(_afd('qMG+huIPeyYDVp4Ur7bQLhgHlrBCpyFUrtS/nPUVfScDWJQXubLL'))
        if len(members) > _MAX_COMPOSITE_MEMBERS:
            raise NodeExecutionError(
                f"sequence exceeds {_MAX_COMPOSITE_MEMBERS} members (got {len(members)})"
            )


        if _afd('PTluFzzX') in request.node.inputs:
            passed, _packet = request.evaluate_condition_port(_afd('PTluFzzX'))
            if not passed:
                return NodeExecutionResult(
                    (_afd('PiN1FgjC'),),
                    matched=False,
                    skipped=True,
                    details={_afd('tsGikeITaw=='): (), _afd('qM+mg/cEfBxBTK4dqbjMMDREmLAGuztOtMo='): True},
                )
        member_details: list[dict[str, Any]] = []

        _deadline = getattr(request, _afd('t8ugg9gFfSJHWZgUvg=='), None)
        for index, (member_type, params) in enumerate(zip(members, settings), start=1):
            request.token.throw_if_cancelled()
            if _deadline is not None and time.monotonic() >= _deadline:

                member_details.append({
                    _afd('ssqrlv8='): index, _afd('qM+mg/cEfA=='): True, _afd('qM+mg/cEfBxBTK4WtLjJHw9ClroOuyFC'): True,
                })
                continue
            condition_port = f"#{index} 条件"
            if condition_port in request.node.inputs:
                passed, _packet = request.evaluate_condition_port(condition_port)
                if not passed:
                    member_details.append({_afd('ssqrlv8='): index, _afd('qM+mg/cEfA=='): True})
                    continue
            param_port = f"#{index} 参数"


            if param_port in request.node.inputs:
                try:
                    source_packet = self._resolve(request, param_port, required=False)
                except Exception:
                    source_packet = None
                if is_negative_parameter_source(source_packet):
                    member_details.append(
                        {_afd('ssqrlv8='): index, _afd('qM+mg/cEfA=='): True, _afd('qM+mg/cEfBxBTK4KuqXYLQ5Tkqw9oSBSqceq'): True}
                    )
                    continue
            member_params = dict(params)
            member_params.setdefault(_afd('hPurmvQRdCJaap8btrI='), f"{request.node.display_name}#{index}")
            member_params.setdefault(_afd('hPuskvUFRypH'), str(request.node.card_id or ""))
            member_params.setdefault(_afd('hPuhnOMERypH'), f"{request.node.node_id}#{index}")
            member = NodePlan(
                node_id=f"{request.node.node_id}#{index}",
                card_id=request.node.card_id,
                node_type=member_type,
                display_name=f"{request.node.display_name}#{index}",
                params=MappingProxyType(member_params),
                inputs=(_afd('PiFqFgjC'), _afd('PitNFRLR'), _afd('PTluFzzX')),
                outputs=(_afd('PiN1FgjC'),),
            )

            def resolve_member(port: str, required: bool = False, n: int = index) -> Optional[ParameterPacket]:
                if port != _afd('PitNFRLR'):
                    return None
                return self._resolve(request, f"#{n} 参数", required=required)

            child_request = replace(request, node=member, resolve_input=resolve_member)
            try:
                result = self.execute(child_request)
            except CancelledError:
                member_details.append({_afd('ssqrlv8='): index, _afd('uMWhkOINdCZH'): True})
                raise
            except Exception as exc:
                exc.member_index = index
                raise
            if "post_wait" in member_params and not result.skipped and result.control_ports != ("出口",):
                fault = NodeExecutionError(f"顺序成员 {index} 后置等待未完成，已停止后续动作。")
                fault.member_index = index
                raise fault
            member_details.append({_afd('ssqrlv8='): index, _afd('v8G7ku4Naw=='): result.details})
        return NodeExecutionResult((_afd('PiN1FgjC'),), details={_afd('tsGikeITaw=='): tuple(member_details)})

    def _members(self, node: NodePlan) -> tuple[list[str], list[Mapping[str, Any]]]:
        raw_members = node.params.get(_afd('PSxfFhb5'), []) or []
        raw_settings = node.params.get(_afd('PSxfFhb58O2d0kzU'), []) or []
        if not isinstance(raw_members, list) or not isinstance(raw_settings, list):
            raise NodeExecutionError(_afd('PSxfFhb5OCJNUdGcU0dc0fPPWWCFb+EHttG8h6cDfWNPXIIOqA=='))
        if len(raw_members) != len(raw_settings):
            raise NodeExecutionError(_afd('PSxfFhb5OCJNUdGcU0dc0fPPWWCFb+EHt8GhlPMJa2NHXJccvqU='))
        members = [str(value or "") for value in raw_members]
        settings = [dict(value) if isinstance(value, Mapping) else {} for value in raw_settings]
        return members, settings

    def _int(self, value: Any, name: str) -> int:
        try:
            return int(float(value or 0))
        except Exception as exc:
            raise NodeExecutionError(f"{name!r} must be an integer") from exc
