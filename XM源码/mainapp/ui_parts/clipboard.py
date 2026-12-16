"""共享剪贴板操作。"""
from PySide6.QtCore import QMimeData
from .theme import _afd


def copy_nodes_to_clipboard(scene, nodes):

    try:
        text = scene.build_card_clipboard(nodes)
    except Exception:
        text = ""
    if not text:
        return 0
    try:
        from PySide6.QtWidgets import QApplication
        mime = QMimeData()
        mime.setData(_afd('UaPmDn0pnPUffYuLYthL7tUgkM8n'), text.encode(_afd('RafwTyw=')))
        mime.setText(text)
        QApplication.clipboard().setMimeData(mime)
    except Exception:
        try:
            QApplication.clipboard().setText(text)
        except Exception:
            return 0
    return int(len(list(nodes or [])))

def copy_member_to_clipboard(scene, comp_node, member_index):

    try:
        text = scene.build_member_card_clipboard(comp_node, member_index)
    except Exception:
        text = ""
    if not text:
        return False
    try:
        from PySide6.QtWidgets import QApplication
        mime = QMimeData()
        mime.setData(_afd('UaPmDn0pnPUffYuLYthL7tUgkM8n'), text.encode(_afd('RafwTyw=')))
        mime.setText(text)
        QApplication.clipboard().setMimeData(mime)
    except Exception:
        try:
            QApplication.clipboard().setText(text)
        except Exception:
            return False
    return True

def paste_cards_from_clipboard(scene, pos):

    text = ""
    try:
        from PySide6.QtWidgets import QApplication
        mime = QApplication.clipboard().mimeData()
        if mime is not None and mime.hasFormat(_afd('UaPmDn0pnPUffYuLYthL7tUgkM8n')):
            text = bytes(mime.data(_afd('UaPmDn0pnPUffYuLYthL7tUgkM8n'))).decode(_afd('RafwTyw='), errors=_afd('WbT4DWYv'))
        if not text:
            text = str(QApplication.clipboard().text() or "")
    except Exception:
        pass
    if not text:
        return []
    return scene.paste_card_clipboard(text, pos)
