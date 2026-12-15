"""Optional action setting. The parent dialog owns any uncommitted edits."""
from copy import deepcopy
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QMessageBox, QPushButton
from .dialog_behavior import mark_dirty
from .stability import StabilityDialog


class PostWait(QPushButton):
    def __init__(self, parent):
        super().__init__(parent)
        self.node = self.pending = None
        self.clicked.connect(self.configure)
        self.load(None)

    def load(self, node):
        self.node = node
        self.pending = deepcopy(getattr(node,"params",{}).get("post_wait"))
        self.refresh()

    def refresh(self):
        self.setText("后置等待 · 开" if self.pending else "后置等待")
        self.setToolTip("等待画面变化或稳定，超时或采集失败可单独连线。")

    def configure(self):
        dialog = StabilityDialog(self.window(), self.node, post=self.pending or {})
        disable = dialog.findChild(QDialogButtonBox).addButton("关闭等待", QDialogButtonBox.ActionRole)
        disable.clicked.connect(lambda: dialog.done(2))
        choice = dialog.exec()
        if choice in (2,QDialog.Accepted):
            self.pending = dialog.value if choice == QDialog.Accepted else None
            mark_dirty(self.window())
            self.refresh()

    def save(self, node):
        params = node.params
        old = params.get("post_wait")
        if self.pending == old:
            return True
        if not self.pending:
            linked = [key for key, port in getattr(node,"outputs",()) if key in ("超时","采集失败") and port.edges]
            if linked:
                QMessageBox.warning(self, "等待分支仍有连线", "请先处理端口连线　" + "、".join(linked))
                return False
            params.pop("post_wait", None)
        else:
            params["post_wait"] = deepcopy(self.pending)
        if bool(old) != bool(self.pending) and hasattr(node,"build_ports"):
            node.build_ports()
            node.update()
        return True
