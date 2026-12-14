from __future__ import annotations
import base64 as _afb
_afk = b'R[[_\x9c\x9fu\tM\xfa\xc9t\x03a\xe0\xa4\xfc\xf49\xe4\xa2\t\xea\xb4'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from dataclasses import dataclass
from typing import Optional, Sequence, Tuple


SEVERITY_ERROR = _afd('NykpMO4=')
SEVERITY_WARNING = _afd('JTopMfXxEg==')


@dataclass(frozen=True)
class CompileIssue:
    code: str
    message: str
    severity: str = SEVERITY_ERROR
    node_id: Optional[str] = None
    port_name: Optional[str] = None
    edge_index: Optional[int] = None


class ScriptEngineError(Exception):
    pass


class GraphCompileError(ScriptEngineError):
    def __init__(self, issues: Sequence[CompileIssue]):
        self.issues: Tuple[CompileIssue, ...] = tuple(issues)
        msgs = [str(i.message) for i in self.issues]
        summary = _afd('JTQpNPrzGn5tmaYZcwiMxYidVoqCb4vdPj4/')
        if msgs:
            summary = _afd('aXs=').join(msgs)
        super().__init__(summary)
        self._issues = self.issues

    @property
    def errors(self) -> Tuple[CompileIssue, ...]:
        return tuple(i for i in self.issues if i.severity == SEVERITY_ERROR)

    @property
    def warnings(self) -> Tuple[CompileIssue, ...]:
        return tuple(i for i in self.issues if i.severity == SEVERITY_WARNING)


class ParameterAccessError(ScriptEngineError):
    pass


class RelayConfigError(ScriptEngineError):
    pass


class ResourceError(ScriptEngineError):
    pass


class ResourceTimeoutError(ResourceError):
    pass
