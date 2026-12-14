"""Suppress original startup windows before Qt maps them onto the desktop."""
import builtins as _sv_builtins
import sys as _sv_sys
import weakref as _sv_weakref

_sv_import = _sv_builtins.__import__
_sv_installed = False
_sv_installing = False
_sv_ready = False
_sv_hidden = _sv_weakref.WeakSet()


def _af_finish_startup_visibility():
    global _sv_ready
    _sv_ready = True


def _sv_install():
    global _sv_installed, _sv_installing
    if _sv_installed or _sv_installing:
        return
    widgets = _sv_sys.modules.get('PySide6.QtWidgets')
    if widgets is None or not hasattr(widgets, 'QMessageBox'):
        return
    _sv_installing = True
    try:
        from PySide6.QtCore import Qt

        def blocked(widget):
            root = widget.window()
            if not _sv_ready or root in _sv_hidden:
                return True
            while root is not None:
                if type(root).__name__ in ('LoginWindow', 'AgreementWindow'):
                    return True
                root = root.parentWidget()
            return False

        def wrap(original):
            def show(widget, *args, **kwargs):
                if blocked(widget):
                    root = widget.window()
                    _sv_hidden.add(root)
                    root.setAttribute(Qt.WA_DontShowOnScreen, True)
                return original(widget, *args, **kwargs)
            return show

        for name in ('show', 'showNormal', 'showMaximized', 'showMinimized',
                     'showFullScreen', 'setVisible'):
            setattr(widgets.QWidget, name, wrap(getattr(widgets.QWidget, name)))
        for cls in (widgets.QDialog, widgets.QMessageBox):
            for name in ('exec', 'open'):
                setattr(cls, name, wrap(getattr(cls, name)))
        _sv_installed = True
        if _sv_builtins.__import__ is _sv_import_hook:
            _sv_builtins.__import__ = _sv_import
    finally:
        _sv_installing = False


def _sv_import_hook(*args, **kwargs):
    result = _sv_import(*args, **kwargs)
    _sv_install()
    return result


_sv_builtins.__import__ = _sv_import_hook
_sv_install()

import types as _sv_types
from pathlib import Path as _sv_path
_sv_module = _sv_types.ModuleType('af_startup_visibility')
_sv_module.finish = _af_finish_startup_visibility
_sv_sys.modules[_sv_module.__name__] = _sv_module
_sv_path(STATUS_PATH).write_text('ready', encoding='utf-8')
