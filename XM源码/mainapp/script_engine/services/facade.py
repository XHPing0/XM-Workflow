from __future__ import annotations
import base64 as _afb
_afk = b'\x1b\x18\x13u?jH\xbbM\x17\xf1\xf4\x97\xabV\x06\x15\xab\x0cr\xf8k,\x94'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from dataclasses import replace
from types import MappingProxyType
from typing import Any, Mapping, Optional

from mainapp.script_engine.cancellation import CancelledError, CancellationToken
from mainapp.script_engine.telemetry import active, timed
from . import shared
from mainapp.script_engine.errors import ScriptEngineError
from mainapp.script_engine.values import ParameterPacket

from .base import (
    ActionOutcome,
    InputLedger,
    NodeExecutionError,
    RecognitionOutcome,
    RuntimeEnvironment,
)
from .input_actions import InputActionService
from .recognition import RecognitionService
from .recording import RecordingService
from .system import SystemActionService


class RuntimeServices:
    def recognize(self, node_type: str, params: Mapping[str, Any],
                  env: RuntimeEnvironment, token: Optional[CancellationToken],
                  input_packet: Optional[ParameterPacket] = None) -> RecognitionOutcome:
        raise NotImplementedError

    def execute_action(self, node_type: str, params: Mapping[str, Any],
                       env: RuntimeEnvironment, token: Optional[CancellationToken],
                       input_packet: Optional[ParameterPacket] = None) -> ActionOutcome:
        raise NotImplementedError

    def play_recording(self, params: Mapping[str, Any],
                       env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> ActionOutcome:
        raise NotImplementedError

    def execute_system(self, params: Mapping[str, Any],
                       env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> ActionOutcome:
        raise NotImplementedError

    def release_session_inputs(self, session_id: str) -> Optional[bool]:
        raise NotImplementedError


class DefaultRuntimeServices(RuntimeServices):
    def __init__(self, *,
                 recognition: Optional[RecognitionService] = None,
                 input_actions: Optional[InputActionService] = None,
                 recording: Optional[RecordingService] = None,
                 system_actions: Optional[SystemActionService] = None,
                 input_ledger: Optional[InputLedger] = None) -> None:
        self._recognition = recognition or RecognitionService()
        if input_actions is not None:
            if input_ledger is not None and input_actions.ledger is not input_ledger:
                raise NodeExecutionError(_afd('cnZjAEs1Kdg5fp6a5Is3aHGLZRyIHljLd313EloYaNY4ZIXU5MM3dHCLYxydS2X6a21nOVoOL94/'))
            self._input_actions = input_actions
            self._input_ledger = input_actions.ledger
        else:
            self._input_ledger = input_ledger or InputLedger()
            self._input_actions = InputActionService(ledger=self._input_ledger)
        self._recording = recording or RecordingService()
        self._system = system_actions or SystemActionService()

    @timed("recognition_ms")
    def recognize(self, node_type: str, params: Mapping[str, Any],
                  env: RuntimeEnvironment, token: Optional[CancellationToken],
                  input_packet: Optional[ParameterPacket] = None,
                  *, node_id: str = "") -> RecognitionOutcome:
        try:
            scope = active.get()
            if scope is not None:
                scope.token = token
            outcome = self._recognition.recognize(
                node_type, params, env, token, input_packet, node_id=node_id,
            )
            return shared.evidence(outcome)
        except (ScriptEngineError, CancelledError):
            raise
        except Exception as exc:
            raise NodeExecutionError(f"recognition failed: {exc}") from exc

    @timed("action_ms")
    def execute_action(self, node_type: str, params: Mapping[str, Any],
                       env: RuntimeEnvironment, token: Optional[CancellationToken],
                       input_packet: Optional[ParameterPacket] = None) -> ActionOutcome:
        try:
            if env.input_ledger is not self._input_ledger:
                env = replace(env, input_ledger=self._input_ledger)
            shared.validate(input_packet, env.with_target_window(params))
            result = self._input_actions.execute_action(node_type, params, env, token, input_packet)
            shared.sent(input_packet, result.details, node_type)
            return result
        except (ScriptEngineError, CancelledError):
            raise
        except Exception as exc:
            raise NodeExecutionError(f"action execution failed: {exc}") from exc

    @timed("action_ms")
    def play_recording(self, params: Mapping[str, Any],
                       env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> ActionOutcome:
        try:
            outcome = self._recording.play_recording(params, env, token)
            shared.sent()
            return outcome
        except (ScriptEngineError, CancelledError):
            raise
        except Exception as exc:
            raise NodeExecutionError(f"recording playback failed: {exc}") from exc

    @timed("action_ms")
    def execute_system(self, params: Mapping[str, Any],
                       env: RuntimeEnvironment,
                       token: Optional[CancellationToken]) -> ActionOutcome:
        try:
            outcome = self._system.execute_system(params, env, token)
            shared.sent()
            return outcome
        except (ScriptEngineError, CancelledError):
            raise
        except Exception as exc:
            raise NodeExecutionError(f"system action failed: {exc}") from exc

    def release_session_inputs(self, session_id: str) -> Optional[bool]:
        # Older/custom backends return None on success.
        try:
            check = getattr(self._input_actions, "release_verified", None)
            if callable(check):
                return check(session_id)
            return self._input_actions.release_session_inputs(session_id) is not False
        except Exception:
            import logging
            logging.getLogger(__name__).warning("会话输入清理异常，请检查按键和鼠标状态。")
            return False

    @property
    def recognition_service(self) -> RecognitionService:
        return self._recognition

    @property
    def input_action_service(self) -> InputActionService:
        return self._input_actions

    @property
    def recording_service(self) -> RecordingService:
        return self._recording

    @property
    def system_action_service(self) -> SystemActionService:
        return self._system
