# -*- coding: utf-8 -*-
import base64 as _afb
_afk = b'\xf7\xacmKry\xd3\x90\x96\x02\xa0}\xe3\xd4\x94\x90,F\x95w-\xed:\xf0'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv








import threading
from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout,
)

ANN_TYPE_AD = _afd('lsg=')


class _xf3a4(QObject):
    
    triggered = Signal(object, str, str)


_bridge = _xf3a4()


_x52a7 = threading.Lock()
_xef79 = False


def fetch_ad_announcement():
    



    try:
        from diaoyong.api import invoke
        from diaoyong.server_config import 服务器
        token = ""
        try:
            from PySide6.QtWidgets import QApplication
            app = QApplication.instance()
            if app is not None:
                token = getattr(app, _afd('qM0LFB4WtPn4XdQSiLH6'), "") or ""
        except Exception:
            pass
        code, _msg, data = invoke(_afd('lsIDJAcXsPX7Z84JkA=='), {
            _afd('ltwdFBsd'): 服务器[_afd('ltwdFBsd')],
            _afd('g9UdLg=='): ANN_TYPE_AD,
            _afd('g8MGLhw='): token,
        })
        if code != 0 or not isinstance(data, dict):
            return "", ""
        items = data.get(_afd('ntgIJgE=')) or []
        if not items:
            return "", ""
        top = items[0]
        title = str(top.get(_afd('g8UZJxc='), "") or "").strip()
        content = str(top.get(_afd('lMMDPxcXpw=='), "") or "").strip()
        return title, content
    except Exception:
        return "", ""


def check_huodong(parent=None):
    

    global _xef79
    with _x52a7:
        if _xef79:
            return
        _xef79 = True

    def _on_trigger(par, title, content):
        _xeb4e(par, title, content)

    try:
        _bridge.triggered.disconnect(_on_trigger)
    except Exception:
        pass
    _bridge.triggered.connect(_on_trigger)

    def _run():
        title, content = fetch_ad_announcement()
        if content:
            _bridge.triggered.emit(parent, title, content)

    threading.Thread(target=_run, daemon=True).start()


def _x56d2():
    
    try:
        from mainapp.zujian.lang_table import app_title as _at
        return _at()
    except Exception:
        return _afd('tuqI/NedbgxwtyGaX0J8Lr2jDN8=')


def _xeb4e(parent, title, content):
    



    dlg = QDialog(parent)
    dlg.setWindowTitle(str(title or "").strip() or _x56d2())
    dlg.setWindowFlags(dlg.windowFlags() & ~Qt.WindowContextHelpButtonHint)
    dlg.setFixedSize(420, 320)

    layout = QVBoxLayout()
    layout.setContentsMargins(12, 12, 12, 12)
    layout.setSpacing(8)

    text = QTextEdit()
    text.setReadOnly(True)
    text.setPlainText(content)

    btn = QPushButton(_afd('EineouXU'))
    btn.setFixedWidth(100)
    btn.clicked.connect(dlg.accept)

    btn_row = QHBoxLayout()
    btn_row.addStretch()
    btn_row.addWidget(btn)
    btn_row.addStretch()

    layout.addWidget(text)
    layout.addLayout(btn_row)
    dlg.setLayout(layout)

    dlg.exec()
