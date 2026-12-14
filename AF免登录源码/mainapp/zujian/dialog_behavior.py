import base64 as _afb
_afk = b'\xb3\xc3\x8f\x13\x81\xa7\x91\xc1m\x84cU\xb5\xbf\xa7\x87\xfa\xe7\xbc\x17F\xf7p\xaf'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv




from PySide6.QtCore import QEvent, QObject, QPoint
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout

from mainapp.zujian.lang_table import t as L


def show_unsaved_changes_prompt(parent, title=None, text=None):
    
    if title is None:
        title = L(_afd('16/oTPTJ4qAb4QcKwdbT658='))
    if text is None:
        text = L(_afd('16/oTPTJ4qAb4QcKwdrf8w=='))
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    box.setIcon(QMessageBox.Question)
    apply_btn = box.addButton(L(_afd('0bfhTODX4a0U')), QMessageBox.AcceptRole)
    discard_btn = box.addButton(L(_afd('16/oTOXO4qIM9gc=')), QMessageBox.DestructiveRole)
    cancel_btn = box.addButton(L(_afd('0bfhTOLG/6II6A==')), QMessageBox.RejectRole)
    box.setDefaultButton(apply_btn)
    box.exec()
    clicked = box.clickedButton()
    if clicked == apply_btn:
        return _afd('0rP/f/g=')
    if clicked == discard_btn:
        return _afd('16r8cODV9Q==')
    return _afd('0KLhcOTL')


def setup_dialog_behavior(dialog, apply_callback=None, global_save=True):
    













    dialog._behavior_dirty = False
    dialog._behavior_apply_callback = apply_callback
    # global_save=False 的窗口 (运行管理设置) 只应用**自己**的参数:
    # 关窗提示里点「应用」时不要去调主窗口的 on_save —— 那是"保存当前工作流",
    # 没选中脚本时会弹「请先选择脚本」, 用户看到的是"我点了应用, 它却让我选脚本"。
    dialog._behavior_global_save = bool(global_save)

    orig_close = getattr(dialog, _afd('0K/gYOTi56QD8A=='), None)

    state = {_afd('0qDsdvHT9KU='): True}

    def new_close_event(event):
        if getattr(dialog, _afd('7KHqe+DR+K4f2wc8x8ve'), False):
            choice = show_unsaved_changes_prompt(dialog)
            if choice == _afd('0rP/f/g='):



                cb = getattr(dialog, _afd('7KHqe+DR+K4f2wIlxdPe2JmG0HsklhPE'), None)
                apply_ok = True
                if cb is not None:
                    try:
                        ret = cb()
                        if ret is False:
                            apply_ok = False
                    except Exception:

                        apply_ok = True
                if not apply_ok:
                    state[_afd('0qDsdvHT9KU=')] = False
                    event.ignore()
                    return

                if bool(getattr(dialog, "_behavior_global_save", True)):
                    _trigger_global_save(dialog)
                state[_afd('0qDsdvHT9KU=')] = True
            elif choice == _afd('16r8cODV9Q=='):
                state[_afd('0qDsdvHT9KU=')] = True
            else:
                state[_afd('0qDsdvHT9KU=')] = False
                event.ignore()
                return
        else:
            state[_afd('0qDsdvHT9KU=')] = True

        if state[_afd('0qDsdvHT9KU=')]:
            if event.isAccepted():

                if orig_close is not None:
                    try:
                        orig_close(event)
                    except Exception:
                        pass
            else:
                event.accept()
                if orig_close is not None:
                    try:
                        orig_close(event)
                    except Exception:
                        pass

    dialog.closeEvent = new_close_event


def mark_dirty(dialog):
    
    try:
        dialog._behavior_dirty = True
    except Exception:
        pass



RENAME_DIALOG_SIZE = (380, 150)


class RenameDialog(QDialog):
    





    def __init__(self, parent=None, title=None, label=None, text=""):
        super().__init__(parent)
        if title is None:
            title = L(_afd('16/oTPPC/6AA4Twh3MvL4g=='))
        if label is None:
            label = L(_afd('16/oTPPC/6AA4Tw51N3C6w=='))
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedSize(*RENAME_DIALOG_SIZE)
        root = QVBoxLayout()
        root.setContentsMargins(12, 14, 12, 12)
        root.setSpacing(10)
        self.lab = QLabel(label)
        root.addWidget(self.lab)
        self.edit = QLineEdit()
        self.edit.setText(text or "")
        self.edit.selectAll()
        root.addWidget(self.edit)
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)
        btn_row.addStretch(1)
        btn_save = QPushButton(L(_afd('wKL5dg==')))
        btn_cancel = QPushButton(L(_afd('0bfhTOLG/6II6A==')))
        btn_save.setFixedWidth(84)
        btn_cancel.setFixedWidth(84)
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_cancel)
        root.addLayout(btn_row)
        self.setLayout(root)
        btn_save.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)
        try:
            self.edit.setAutoDefault(False)
            btn_save.setDefault(True)
            btn_save.setAutoDefault(True)
        except Exception:
            pass
        self.edit.returnPressed.connect(self.accept)
        try:
            self.edit.setFocus()
        except Exception:
            pass

    def get_text(self):
        return str(self.edit.text() or "")


def ask_rename(parent=None, title=None, label=None, text=""):
    
    if title is None:
        title = L(_afd('16/oTPPC/6AA4Twh3MvL4g=='))
    if label is None:
        label = L(_afd('16/oTPPC/6AA4Tw51N3C6w=='))
    dlg = RenameDialog(parent=parent, title=title, label=label, text=text)
    if dlg.exec() != QDialog.Accepted:
        return "", False
    val = dlg.get_text().strip()
    if not val:
        return "", False
    return val, True


def mark_clean(dialog):
    
    try:
        dialog._behavior_dirty = False
    except Exception:
        pass


def _trigger_global_save(dialog):
    
    try:
        p = getattr(dialog, _afd('w6L9du/T'), None)
        if p is None:
            return
        p = p()
        while p is not None:
            if hasattr(p, _afd('3K3QYODR9A==')):
                p.on_save()
                return
            p = getattr(p, _afd('w6L9du/T'), None)
            if p is not None:
                p = p()
    except Exception:
        pass


def position_editor_inside_view(view, dlg):
    




    try:
        if view is None or dlg is None:
            return
        try:
            dlg.adjustSize()
        except Exception:
            pass
        rect = view.viewport().rect()
        top_right = view.viewport().mapToGlobal(QPoint(rect.width(), 0))
        dlg.move(top_right + QPoint(-dlg.width() - 8, 8))
    except Exception:
        pass


def position_editor_right_of(host, dlg):
    




    try:
        if dlg is None:
            return
        hw = None
        try:
            hw = host.window() if host is not None else None
        except Exception:
            hw = None
        if hw is None:
            return
        try:
            dlg.adjustSize()
        except Exception:
            pass
        x = int(hw.x()) + int(hw.width()) + 12
        y = int(hw.y())
        scr = None
        try:
            scr = hw.screen()
        except Exception:
            scr = None
        if scr is not None:
            try:
                sg = scr.availableGeometry()
            except Exception:
                sg = None
            if sg is not None:
                if x + int(dlg.width()) > int(sg.right()):
                    x = max(int(sg.left()), int(hw.x()) - int(dlg.width()) - 12)
                if y + int(dlg.height()) > int(sg.bottom()):
                    y = max(int(sg.top()), int(sg.bottom()) - int(dlg.height()))
                x = max(int(sg.left()), x)
                y = max(int(sg.top()), y)
        try:
            dlg.move(int(x), int(y))
        except Exception:
            pass
        _x5464(hw, dlg)
    except Exception:
        pass


class _x0eca(QObject):
    





    def __init__(self, host, dlg):
        super().__init__(dlg)
        self._host = host
        self._dlg = dlg
        try:
            self._offset = QPoint(int(dlg.x()) - int(host.x()),
                                  int(dlg.y()) - int(host.y()))
        except Exception:
            self._offset = QPoint(0, 0)
        try:
            host.installEventFilter(self)
        except Exception:
            pass

    def eventFilter(self, obj, event):
        try:
            if obj is self._host and event.type() == QEvent.Move:
                try:
                    self._dlg.move(self._host.pos() + self._offset)
                except Exception:
                    pass
        except Exception:
            pass
        return False


def _x5464(host, dlg):
    
    try:
        existing = getattr(dlg, _afd('7KXgf+3I5p4F6xAh6tLI8Z+V'), None)
        if existing is not None:
            return
        mover = _x0eca(host, dlg)
        dlg._follow_host_mover = mover
    except Exception:
        pass

_x588f = _afd('7KbrevXI4w==')


def close_all_card_editors(view):
    







    if view is None:
        return
    seen = set()
    try:
        names = list(vars(view).keys())
    except Exception:
        names = []
    try:
        for n in names:
            if not isinstance(n, str):
                continue
            if not n.startswith(_afd('7A==')):
                continue
            if not n.endswith(_x588f):
                continue
            if n in seen:
                continue
            seen.add(n)
            try:
                dlg = getattr(view, n, None)
            except Exception:
                dlg = None
            if dlg is None:
                continue
            try:
                if bool(getattr(dlg, _afd('2rDZevLO860I'), lambda: False)()):
                    dlg.close()
            except Exception:
                pass
            try:
                setattr(view, n, None)
            except Exception:
                pass
    except Exception:
        pass
