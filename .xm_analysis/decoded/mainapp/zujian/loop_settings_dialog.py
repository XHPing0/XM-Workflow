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

LOOP_MODES = ('次数', '时长')


TERM_SOURCE_TYPES = ('图片', 'OCR', '颜色', '变化', '组合')


def load_loop_settings(node):
    
    try:
        cfg = dict((getattr(node, 'params', None) or {}).get('循环设置') or {})
    except Exception:
        cfg = {}
    mode = str(cfg.get('方式') or '次数')
    if mode not in LOOP_MODES:
        mode = '次数'
    try:
        value = int(float(cfg.get('值') or 1))
    except (TypeError, ValueError):
        value = 1
    return mode, max(1, value), bool(cfg.get('强制'))


def load_term_settings(node):
    
    try:
        cfg = dict((getattr(node, 'params', None) or {}).get('循环设置') or {})
        term = dict(cfg.get('终止') or {})
    except Exception:
        term = {}
    enabled = bool(term.get('启用'))
    node_id = str(term.get('节点') or "")
    label = str(term.get('名称') or "")
    if not node_id:
        enabled = False
    return enabled, node_id, label


def save_loop_settings(node, mode, value, force=False, term_enabled=False,
                       term_node_id="", term_label=""):
    
    try:
        params = getattr(node, 'params', None)
        if not isinstance(params, dict):
            params = {}
            node.params = params
        term = {
            '启用': bool(term_enabled and term_node_id),
            '节点': str(term_node_id or ""),
            '名称': str(term_label or ""),
        }
        params['循环设置'] = {
            '方式': '次数' if str(mode or "") == '次数' else '时长',
            '值': int(max(1, int(value))),
            '强制': bool(force),
            '终止': term,
        }
    except Exception:
        pass


class _x027c(QFrame):
    





    def __init__(self, label, mode='次数', value=1, force=False,
                 candidates=None, term_enabled=False, term_node_id="", parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        try:
            self.setStyleSheet(
                '_LoopGroup { border: 1px solid #cbd5e1; border-radius: 6px; background: transparent; }')
        except Exception:
            pass
        self._candidates = [(str(n), str(lab)) for n, lab in (candidates or [])]

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(6)


        src = QLabel(str(label or L('loop_source_default')))
        src.setWordWrap(True)
        f = src.font()
        f.setBold(True)
        src.setFont(f)
        root.addWidget(src)


        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        mode_row.addWidget(QLabel(L('loop_mode')))
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem(L('loop_mode_count'), '次数')
        self.cmb_mode.addItem(L('loop_mode_duration'), '时长')
        mode_row.addWidget(self.cmb_mode, 1)
        root.addLayout(mode_row)


        self.row_count = QHBoxLayout()
        self.row_count.setSpacing(8)
        self.row_count.addWidget(QLabel(L('loop_count_label')))
        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 999999)
        self.spin_count.setValue(int(max(1, int(value))) if str(mode or "") == '次数' else 1)
        self.row_count.addWidget(self.spin_count, 1)
        root.addLayout(self.row_count)


        self.row_duration = QHBoxLayout()
        self.row_duration.setSpacing(8)
        self.row_duration.addWidget(QLabel(L('loop_duration_label')))
        self.spin_duration = QSpinBox()
        self.spin_duration.setRange(1, 86400)
        self.spin_duration.setValue(int(max(1, int(value))) if str(mode or "") != '次数' else 60)
        self.row_duration.addWidget(self.spin_duration, 1)
        root.addLayout(self.row_duration)


        self.chk_force = QCheckBox(L('loop_force'))
        root.addWidget(self.chk_force)


        self.chk_term = QCheckBox(L('loop_term_enable'))
        root.addWidget(self.chk_term)
        term_row = QHBoxLayout()
        term_row.setSpacing(8)
        term_row.addWidget(QLabel(L('loop_term_source')))
        self.cmb_term = QComboBox()
        if not self._candidates:
            self.cmb_term.addItem(L('loop_term_none'), "")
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

        idx = self.cmb_mode.findData('次数' if str(mode or "") == '次数' else '时长')
        self.cmb_mode.setCurrentIndex(idx if idx >= 0 else 0)
        self.chk_force.setChecked(bool(force))
        self.cmb_mode.currentIndexChanged.connect(lambda *_: self._sync_mode())
        self.chk_term.toggled.connect(lambda *_: self._sync_term())
        self._sync_mode()
        self._sync_term()

    def _sync_mode(self):
        
        is_count = str(self.cmb_mode.currentData() or "") == '次数'
        for lay, visible in ((self.row_count, is_count), (self.row_duration, not is_count)):
            for i in range(lay.count()):
                w = lay.itemAt(i).widget()
                if w is not None:
                    w.setVisible(visible)

    def _sync_term(self):
        on = self.chk_term.isChecked()
        self.cmb_term.setEnabled(on and bool(self._candidates))

    def result(self):
        
        mode = str(self.cmb_mode.currentData() or '次数')
        if mode == '次数':
            value = max(1, int(self.spin_count.value()))
        else:
            value = max(1, int(self.spin_duration.value()))
        term_node_id = str(self.cmb_term.currentData() or "")
        term_enabled = bool(self.chk_term.isChecked() and term_node_id)
        return {
            'mode': mode,
            'value': value,
            'force': bool(self.chk_force.isChecked()),
            'term_enabled': term_enabled,
            'term_node_id': term_node_id,
            'term_label': str(self.cmb_term.currentText() or "") if term_enabled else "",
        }


class LoopSettingsDialog(QDialog):
    








    def __init__(self, parent=None, groups=None, candidates=None):
        super().__init__(parent)
        self.setWindowTitle(L('loop_title'))
        self.setModal(True)
        self.setMinimumWidth(400)
        self._candidates = [(str(n), str(lab)) for n, lab in (candidates or [])]

        groups = list(groups or [])
        if not groups:
            groups = [{'label': L('loop_node_default'), 'mode': '次数', 'value': 1,
                       'force': False, 'term_enabled': False, 'term_node_id': ""}]

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)


        self._groups = []
        for g in groups:
            grp = _x027c(
                str(g.get('label') or L('loop_source_default')),
                mode=str(g.get('mode') or '次数'),
                value=int(g.get('value') or 1),
                force=bool(g.get('force')),
                candidates=self._candidates,
                term_enabled=bool(g.get('term_enabled')),
                term_node_id=str(g.get('term_node_id') or ""),
                parent=self,
            )
            self._groups.append(grp)
            root.addWidget(grp)


        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_cancel = QPushButton(L('btn_cancel'))
        self.btn_apply = QPushButton(L('btn_apply'))
        self.btn_apply.setDefault(True)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_apply)
        root.addLayout(btn_row)

    def result_groups(self):
        
        return [g.result() for g in self._groups]
