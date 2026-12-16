"""Public Qt API for the classic view, QML canvas, editor extensions and MCP.

Import all implementations before installing hooks. UI parts never initialize
these hooks themselves. The same class objects are shared by all front ends.
"""
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QDialog, QGraphicsView, QGraphicsScene, QGraphicsItem,
    QGraphicsPathItem, QGraphicsTextItem, QGraphicsSimpleTextItem, QGraphicsRectItem,
    QGraphicsEllipseItem, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QSplitter,
    QLabel, QLineEdit, QPushButton, QToolBar, QToolButton, QFileDialog, QFormLayout, QScrollArea,
    QFrame, QMessageBox, QTreeWidget, QTreeWidgetItem, QMenu, QInputDialog, QSizePolicy,
    QPlainTextEdit, QRubberBand, QAbstractItemView, QGraphicsDropShadowEffect, QComboBox,
    QGraphicsProxyWidget, QStyle, QStyleOptionButton, QStyleOptionToolButton, QStylePainter,
    QToolTip, QProgressDialog,
)
from PySide6.QtCore import (
    Qt, QPointF, QRectF, QMimeData, QByteArray, QDataStream, QIODevice, QStandardPaths, QTimer,
    QPoint, QRect, QEvent, QSize, QFileSystemWatcher, QThread, Signal, Slot,
)
from PySide6.QtGui import (
    QPainter, QPen, QBrush, QColor, QTransform, QAction, QKeySequence, QWheelEvent, QDrag, QFont,
    QFontMetrics, QPainterPathStroker, QCursor, QTextOption, QPainterPath, QIcon, QPixmap,
    QPalette, QLinearGradient, QSurfaceFormat, QPolygon, QPolygonF, QFontDatabase,
)
from PySide6.QtSvg import QSvgRenderer
import json
import sys
import os
import shutil
import gzip
import hashlib
import struct
import secrets
import string
import math
import time
import copy
import subprocess
import weakref
import re
from collections import deque

from mainapp.zujian.dialog_behavior import mark_dirty, mark_clean, _trigger_global_save
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, v_rev as lv_rev
from mainapp.zujian.lang_table import spec_title as lspec, spec_from_title as lspec_rev, spec_display_title as lspec_disp
from mainapp.zujian.lang_table import port_title as lport
from mainapp.group_frame import GroupFrameItem, generate_group_id, pick_contrast_text


from .ui_parts.catalog import (
    ComponentLibraryWidget, DraggableButton, NODE_SPECS, NodeSpec, PORT_SEMANTIC_COLORS,
    _extra_flow, _semantic_color, _x6de8, _xd35c, _xd787,
)
from .ui_parts.clipboard import copy_member_to_clipboard, copy_nodes_to_clipboard, paste_cards_from_clipboard
from .ui_parts.composite import (
    AnnotationEditDialog, CompositeNodeSettingsDialog, _x8ded, open_member_settings_editor,
    show_composite_node_editor,
)
from .ui_parts.connections import EdgeItem, FlowMarquee, PortItem
from .ui_parts.device_dialogs import _xb6e5, _xbf3b, _xe5ed
from .ui_parts.errors import (
    _id_label, _runtime_error_dedup_key, _x3ab5, _x4736, _x4b61, _x4d46, _x5171, _x559c,
    _x9643, _xcceb, _xd116, _xd541,
)
from .ui_parts.graph_scene import GraphScene
from .ui_parts.graph_view import GraphView, QOpenGLWidget
from .ui_parts.library import InspectorWidget, MiddleControlsWidget, ScriptTree, WorkflowLibraryWidget
from .ui_parts.main_window import MainWindow
from .ui_parts.node_item import NodeItem
from .ui_parts.overlays import CanvasRubberBand, NoScriptOverlay, StyledTooltip, ToastNotification, ZoomEdit
from .ui_parts.rows import AnnotationPopup, InfoRowItem, MemberRowItem
from .ui_parts.theme import (
    CenteredIconTextButton, THEME_DARK, THEME_LIGHT, Theme, ToolbarOffsetToolButton, _afc,
    _afb, _afd, _afk, _build_ui_font, _resolve_ui_font_family, _x368a, _x3ee0, _x430b, _x44f0,
    _xcf31, _xd96c, current_theme, set_current_theme,
)


def __getattr__(name):
    # Mutable theme state stays in its owning module.
    if name in ("_xdd97", "_xe1c2"):
        from .ui_parts import theme
        return getattr(theme, name)
    raise AttributeError(name)


from mainapp.script_engine.time_parameters import install_editor as _install_time_parameters_editor
_install_time_parameters_editor()

from mainapp.zujian.editor_extensions import install_editor as _install_editor_extensions
_install_editor_extensions()


def main():
    try:
        app = QApplication(sys.argv)
    except Exception as e:
        raise
    w = MainWindow()
    w.show()
    return app.exec()


if __name__ == _afd('b4z7A30kot4='):
    raise SystemExit(0)
