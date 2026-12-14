# -*- coding: utf-8 -*-


















from __future__ import annotations
import base64 as _afb
_afk = b'\x1a+\xe8\x0f\x80a\xcf\xcb\xec\xa6\xa2p\xae\x95x\x9f\xe7\x1b\xdb\xd1\xa1w\xf1\xaf'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from mainapp.zujian.lang_table import t as L

LOOP_MODES = (_afd('/IdJ6RXR'), _afd('/Lxe5hXe'))


TERM_SOURCE_TYPES = (_afd('/7BW6Anm'), _afd('VWi6'), _afd('84l05wnT'), _afd('/6Rw6gz3'), _afd('/ZBs6hDp'))


def load_loop_settings(node):
    
    try:
        cfg = dict((getattr(node, _afd('akqabu0S'), None) or {}).get(_afd('/5VC6A7OJ2VSQR/e')) or {})
    except Exception:
        cfg = {}
    mode = str(cfg.get(_afd('/L1R6jzu')) or _afd('/IdJ6RXR'))
    if mode not in LOOP_MODES:
        mode = _afd('/IdJ6RXR')
    try:
        value = int(float(cfg.get(_afd('/6tU')) or 1))
    except (TypeError, ValueError):
        value = 1
    return mode, max(1, value), bool(cfg.get(_afd('/5dS6gjX')))


def load_term_settings(node):
    
    try:
        cfg = dict((getattr(node, _afd('akqabu0S'), None) or {}).get(_afd('/5VC6A7OJ2VSQR/e')) or {})
        term = dict(cfg.get(_afd('/ZBg6S3D')) or {})
    except Exception:
        term = {}
    enabled = bool(term.get(_afd('/7tH6BTJ')))
    node_id = str(term.get(_afd('8qFq6ALY')) or "")
    label = str(term.get(_afd('/7tl6CfR')) or "")
    if not node_id:
        enabled = False
    return enabled, node_id, label


def save_loop_settings(node, mode, value, force=False, term_enabled=False,
                       term_node_id="", term_label=""):
    
    try:
        params = getattr(node, _afd('akqabu0S'), None)
        if not isinstance(params, dict):
            params = {}
            node.params = params
        term = {
            _afd('/7tH6BTJ'): bool(term_enabled and term_node_id),
            _afd('8qFq6ALY'): str(term_node_id or ""),
            _afd('/7tl6CfR'): str(term_label or ""),
        }
        params[_afd('/5VC6A7OJ2VSQR/e')] = {
            _afd('/L1R6jzu'): _afd('/IdJ6RXR') if str(mode or "") == _afd('/IdJ6RXR') else _afd('/Lxe5hXe'),
            _afd('/6tU'): int(max(1, int(value))),
            _afd('/5dS6gjX'): bool(force),
            _afd('/ZBg6S3D'): term,
        }
    except Exception:
        pass


class _x027c(QFrame):
    





    def __init__(self, label, mode=_afd('/IdJ6RXR'), value=1, force=False,
                 candidates=None, term_enabled=False, term_node_id="", parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        try:
            self.setStyleSheet(
                _afd('RWeHYPAmvaSZ1oILjvcX7YN+qeuBRoHXOliHY+kF7+iPxMZFy6RDv4V0qbXEBdzde0+BevNb7/2c3plQzPQb9IBptKTPE8uPblmJYfMRrrmJyNZLjug='))
        except Exception:
            pass
        self._candidates = [(str(n), str(lab)) for n, lab in (candidates or [])]

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)


        src = QLabel(str(label or L(_afd('dkSHf98SoL6exccvyvAe/pJ3rw=='))))
        src.setWordWrap(True)
        f = src.font()
        f.setBold(True)
        src.setFont(f)
        root.addWidget(src)


        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        mode_row.addWidget(QLabel(L(_afd('dkSHf98MoK+J'))))
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem(L(_afd('dkSHf98MoK+J+cEf2/sM')), _afd('/IdJ6RXR'))
        self.cmb_mode.addItem(L(_afd('dkSHf98MoK+J+cYF3PQM9oh1')), _afd('/Lxe5hXe'))
        mode_row.addWidget(self.cmb_mode, 1)
        root.addLayout(mode_row)


        self.row_count = QHBoxLayout()
        self.row_count.setSpacing(8)
        self.row_count.addWidget(QLabel(L(_afd('dkSHf98CoL6C0v0cz/cd8w=='))))
        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 999999)
        self.spin_count.setValue(int(max(1, int(value))) if str(mode or "") == _afd('/IdJ6RXR') else 1)
        self.row_count.addWidget(self.spin_count, 1)
        root.addLayout(self.row_count)


        self.row_duration = QHBoxLayout()
        self.row_duration.setSpacing(8)
        self.row_duration.addWidget(QLabel(L(_afd('dkSHf98FurmN0ssfwMoU/oV+tw=='))))
        self.spin_duration = QSpinBox()
        self.spin_duration.setRange(1, 86400)
        self.spin_duration.setValue(int(max(1, int(value))) if str(mode or "") != _afd('/IdJ6RXR') else 60)
        self.row_duration.addWidget(self.spin_duration, 1)
        root.addLayout(self.row_duration)


        self.chk_force = QCheckBox(L(_afd('dkSHf98HoLmPww==')))
        root.addWidget(self.chk_force)


        self.chk_term = QCheckBox(L(_afd('dkSHf98VqrmB+ccez/cU+g==')))
        root.addWidget(self.chk_term)
        term_row = QHBoxLayout()
        term_row.setSpacing(8)
        term_row.addWidget(QLabel(L(_afd('dkSHf98VqrmB+dEf2+cb+g=='))))
        self.cmb_term = QComboBox()
        if not self._candidates:
            self.cmb_term.addItem(L(_afd('dkSHf98VqrmB+cwfwPA=')), "")
        else:
            for nid, lab in self._candidates:
                self.cmb_term.addItem(lab, nid)
        term_row.addWidget(self.cmb_term, 1)
        root.addLayout(term_row)
        try:
            idx = self.cmb_term.findData(str(term_node_id or ""))
            if idx >= 0:
                self.cmb_term.setCurrentIndex(idx)
        except Exception:
            pass
        self.chk_term.setChecked(bool(term_enabled) and bool(self._candidates))

        idx = self.cmb_mode.findData(_afd('/IdJ6RXR') if str(mode or "") == _afd('/IdJ6RXR') else _afd('/Lxe5hXe'))
        self.cmb_mode.setCurrentIndex(idx if idx >= 0 else 0)
        self.chk_force.setChecked(bool(force))
        self.cmb_mode.currentIndexChanged.connect(lambda *_: self._sync_mode())
        self.chk_term.toggled.connect(lambda *_: self._sync_term())
        self._sync_mode()
        self._sync_term()

    def _sync_mode(self):
        
        is_count = str(self.cmb_mode.currentData() or "") == _afd('/IdJ6RXR')
        for lay, visible in ((self.row_count, is_count), (self.row_duration, not is_count)):
            for i in range(lay.count()):
                w = lay.itemAt(i).widget()
                if w is not None:
                    w.setVisible(visible)

    def _sync_term(self):
        on = self.chk_term.isChecked()
        self.cmb_term.setEnabled(on and bool(self._candidates))

    def result(self):
        
        mode = str(self.cmb_mode.currentData() or _afd('/IdJ6RXR'))
        if mode == _afd('/IdJ6RXR'):
            value = max(1, int(self.spin_count.value()))
        else:
            value = max(1, int(self.spin_duration.value()))
        term_node_id = str(self.cmb_term.currentData() or "")
        term_enabled = bool(self.chk_term.isChecked() and term_node_id)
        return {
            _afd('d0SMag=='): mode,
            _afd('bEqEeuU='): value,
            _afd('fESabOU='): bool(self.chk_force.isChecked()),
            _afd('bk6aYt8EoaqOyscU'): term_enabled,
            _afd('bk6aYt8PoK+J+csU'): term_node_id,
            _afd('bk6aYt8NrqmJyg=='): str(self.cmb_term.currentText() or "") if term_enabled else "",
        }


class LoopSettingsDialog(QDialog):
    








    def __init__(self, parent=None, groups=None, candidates=None):
        super().__init__(parent)
        self.setWindowTitle(L(_afd('dkSHf98Vpr+Aww==')))
        self.setModal(True)
        self.setMinimumWidth(400)
        self._candidates = [(str(n), str(lab)) for n, lab in (candidates or [])]

        groups = list(groups or [])
        if not groups:
            groups = [{_afd('dkqKauw='): L(_afd('dkSHf98PoK+J+cYVyPQN85M=')), _afd('d0SMag=='): _afd('/IdJ6RXR'), _afd('bEqEeuU='): 1,
                       _afd('fESabOU='): False, _afd('bk6aYt8EoaqOyscU'): False, _afd('bk6aYt8PoK+J+csU'): ""}]

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)


        self._groups = []
        for g in groups:
            grp = _x027c(
                str(g.get(_afd('dkqKauw=')) or L(_afd('dkSHf98SoL6exccvyvAe/pJ3rw=='))),
                mode=str(g.get(_afd('d0SMag==')) or _afd('/IdJ6RXR')),
                value=int(g.get(_afd('bEqEeuU=')) or 1),
                force=bool(g.get(_afd('fESabOU='))),
                candidates=self._candidates,
                term_enabled=bool(g.get(_afd('bk6aYt8EoaqOyscU'))),
                term_node_id=str(g.get(_afd('bk6aYt8PoK+J+csU')) or ""),
                parent=self,
            )
            self._groups.append(grp)
            root.addWidget(grp)


        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_cancel = QPushButton(L(_afd('eF+GUOMAoaiJyg==')))
        self.btn_apply = QPushButton(L(_afd('eF+GUOERv6eV')))
        self.btn_apply.setDefault(True)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_apply)
        root.addLayout(btn_row)

    def result_groups(self):
        
        return [g.result() for g in self._groups]
