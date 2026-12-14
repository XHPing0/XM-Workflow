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
import threading
import time
from dataclasses import replace
from types import MappingProxyType
from typing import Any, Mapping, Optional

from ..cancellation import CancelledError, CancellationToken
from ..models import NodePlan, NodeType, port_is_dynamic_member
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
        if node_type == NodeType.DELAY:
            return self._delay(request)
        if node_type in _x645a:
            return self._recognize(request)
        if node_type in _x6885:
            return self._action(request)
        if node_type == NodeType.RECORDING:
            outcome = self._services.play_recording(
                self._with_runtime_fields(request),
                request.env,
                request.token,
            )
            return NodeExecutionResult((_afd('PiN1FgjC'),), details=outcome.details)
        if node_type == NodeType.SYSTEM:
            outcome = self._services.execute_system(
                self._with_runtime_fields(request),
                request.env,
                request.token,
            )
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
        seconds = max(0, milliseconds) / 1000.0
        deadline = time.monotonic() + seconds
        while True:
            request.token.throw_if_cancelled()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.02, remaining))
        return NodeExecutionResult((_afd('PiN1FgjC'),), details={_afd('ts2jn+4SfSBMW5UJ'): milliseconds})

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
        exact = replace(outcome.packet, source_node=request.node.node_id, source_port=_afd('PitNFRLR'))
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
        click_packet = ParameterPacket(fields={'识别结果中心': center})
        self._services.execute_action(
            NodeType.MOUSE, click_params, env, request.token, click_packet,
        )

    def _action(self, request: ExecutionRequest) -> NodeExecutionResult:
        required = bool(request.node.params.get(_afd('PxlwFBPJ/P+D0HTfPlg7pv6X'), False))
        packet = self._resolve(request, _afd('PitNFRLR'), required=required) if _afd('PitNFRLR') in request.node.inputs else None

        if is_negative_parameter_source(packet):
            return _x602f()
        outcome = self._services.execute_action(
            request.node.node_type,
            request.node.params,
            request.env,
            request.token,
            packet,
        )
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



        for idx in range(len(members)):
            port = f"#{idx + 1} 参数"
            if port not in request.node.inputs:
                continue
            try:
                packet = self._resolve(request, port, required=False)
            except Exception:
                packet = None
            if is_negative_parameter_source(packet):
                return _x602f()
        output_ports = tuple(request.node.outputs)
        member_output_ports: list[str] = []
        for idx in range(len(members)):
            member_output_ports.append(f"#{idx + 1} 参数")
        requested_member_ports = tuple(p for p in output_ports if port_is_dynamic_member(p) and _afd('PitNFRLR') in p)
        member_output_set = set(member_output_ports)
        fallback_only = not any(p in output_ports for p in member_output_ports)
        tokens = [request.token.child() for _ in members]
        latest: list[Any] = [None] * len(members)
        latest_lock = threading.Lock()
        all_ready = threading.Event()
        ended = threading.Event()

        def run(index: int) -> None:
            member_type = members[index]
            params = settings[index]
            port = f"#{index + 1} 参数"
            required = bool(params.get(_afd('PxlwFBPJ/P+D0HTfPlg7pv6X'), False))
            packet = self._resolve(request, port, required=required)
            idle = self._composite_member_idle
            while not ended.is_set():
                tokens[index].throw_if_cancelled()

                member_node_id = f"{request.node.node_id}#{index + 1}"
                outcome = self._services.recognize(
                    member_type, params, request.env, tokens[index], packet,
                    node_id=str(member_node_id),
                )
                with latest_lock:
                    latest[index] = outcome
                    if all(value is not None for value in latest):
                        all_ready.set()
                if idle > 0:
                    ended.wait(idle)

        pool_workers = max(1, len(members))
        pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=pool_workers,
            thread_name_prefix=_afd('qMe9mvcVNSBMWIEVqL7NJQ=='),
        )
        futures = [pool.submit(run, i) for i in range(len(members))]
        snapshot: Optional[tuple[Any, ...]] = None
        try:
            while not all_ready.wait(0.01):
                request.token.throw_if_cancelled()
            with latest_lock:
                snapshot = tuple(latest)
        finally:
            ended.set()
            for token in tokens:
                token.cancel(_afd('uMuig+gScTdGFZQUv7Ld'))
            for future in futures:
                try:
                    future.cancel()
                except Exception:
                    pass
            try:
                pool.shutdown(wait=False)
            except Exception:
                pass
        if snapshot is None or any(outcome is None for outcome in snapshot):
            raise NodeExecutionError(_afd('uMuig+gScTdGFZQUv7LdYAlCkbEQt29CrcG9iqcMfS5BUINaq6XWJB5EkrpCs29Vvte6n/M='))
        matched = all(bool(outcome.matched) for outcome in snapshot)
        packets: dict[str, ParameterPacket] = {}
        if fallback_only:
            if _afd('PitNFRLR') in output_ports:
                first_packet = snapshot[0].packet
                aggregate = replace(first_packet, source_node=request.node.node_id, source_port=_afd('PitNFRLR'))
                packets[_afd('PitNFRLR')] = aggregate
        else:
            for idx, outcome in enumerate(snapshot):
                port_name = f"#{idx + 1} 参数"
                if port_name in requested_member_ports or port_name in member_output_set:
                    packets[port_name] = replace(
                        outcome.packet,
                        source_node=request.node.node_id,
                        source_port=port_name,
                    )
        return NodeExecutionResult(
            (_afd('PQlsFg/4') if matched else _afd('MxBQFg/4'),),
            packets,
            matched=matched,
            details={_afd('tsGikeITaw=='): tuple(outcome.details for outcome in snapshot)},
        )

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