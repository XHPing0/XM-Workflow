import base64 as _afb
_afk = b'0\xd3\x96b\x14J\xfd\x81v\x12\xe5\xa4\x1a\xf5*\x88\xf8C\xf1\xbdC\x1a\xf7j'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv

from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QDialog, QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsPathItem, QGraphicsTextItem, QGraphicsSimpleTextItem, QGraphicsRectItem, QGraphicsEllipseItem, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QSplitter, QLabel, QLineEdit, QPushButton, QToolBar, QToolButton, QFileDialog, QFormLayout, QScrollArea, QFrame, QMessageBox, QTreeWidget, QTreeWidgetItem, QMenu, QInputDialog, QSizePolicy, QPlainTextEdit, QRubberBand, QAbstractItemView, QGraphicsDropShadowEffect, QComboBox, QGraphicsProxyWidget, QStyle, QStyleOptionButton, QStyleOptionToolButton, QStylePainter, QToolTip, QProgressDialog
from PySide6.QtCore import Qt, QPointF, QRectF, QMimeData, QByteArray, QDataStream, QIODevice, QStandardPaths, QTimer, QPoint, QRect, QEvent, QSize, QFileSystemWatcher, QThread, Signal, Slot
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QTransform, QAction, QKeySequence, QWheelEvent, QDrag, QFont, QFontMetrics, QPainterPathStroker, QCursor, QTextOption, QPainterPath, QIcon, QPixmap, QPalette, QLinearGradient, QSurfaceFormat, QPolygon, QPolygonF, QFontDatabase
from PySide6.QtSvg import QSvgRenderer
import json
import sys, time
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

try:
    from PySide6.QtOpenGLWidgets import QOpenGLWidget
except Exception:
    QOpenGLWidget = None


def _xcf31(setting_key, fallback):
    
    try:
        from mainapp.zujian import app_settings
        from mainapp.zujian.hotkey_config import hotkey_to_qkeysequence
        s = app_settings.load_settings()
        ks = hotkey_to_qkeysequence(s.get(setting_key))
        if ks is not None:
            return ks
    except Exception:
        pass
    try:
        return QKeySequence(fallback)
    except Exception:
        return None


class Theme:
    def __init__(self, name, scene_bg, node_bg, node_header, node_border, selection_border, input_port_fill, output_port_fill, port_border, text_color, flow_particle=None, flow_particle_halo=None):
        self.name = name
        self.scene_bg = scene_bg
        self.node_bg = node_bg
        self.node_header = node_header
        self.node_border = node_border
        self.selection_border = selection_border
        self.input_port_fill = input_port_fill
        self.output_port_fill = output_port_fill
        self.port_border = port_border
        self.text_color = text_color


        self.flow_particle = flow_particle or QColor(255, 235, 120)
        self.flow_particle_halo = flow_particle_halo or QColor(255, 215, 80)


THEME_DARK = Theme(
    'dark',
    QColor(32, 32, 32),
    QColor(45, 45, 45),
    QColor(58, 58, 58),
    QColor(96, 96, 96),
    QColor(0, 120, 215),
    QColor(220, 220, 220),
    QColor(150, 190, 255),
    QColor(120, 120, 120),
    QColor(220, 220, 220),
    flow_particle=QColor(96, 165, 250),
    flow_particle_halo=QColor(96, 165, 250),
)

THEME_LIGHT = Theme(
    'light',
    QColor(255, 255, 255),
    QColor(255, 255, 255),
    QColor(240, 240, 240),
    QColor(200, 200, 200),
    QColor(0, 120, 215),
    QColor(220, 220, 220),
    QColor(150, 190, 255),
    QColor(160, 160, 160),
    QColor(32, 32, 32),
    flow_particle=QColor(0, 120, 215),
    flow_particle_halo=QColor(0, 120, 215),
)

_xdd97 = THEME_LIGHT

def current_theme():
    return _xdd97

def set_current_theme(theme):
    global _xdd97
    _xdd97 = theme


_x44f0 = ('Microsoft YaHei', '微软雅黑', 'Microsoft YaHei UI', 'PingFang SC', 'Noto Sans CJK SC', 'Source Han Sans SC', 'WenQuanYi Micro Hei')
_xe1c2 = None


def _resolve_ui_font_family() -> str:
    
    global _xe1c2
    if _xe1c2 is not None:
        return _xe1c2
    try:
        families = list(QFontDatabase().families())
    except Exception:
        families = []
    families_set = set(families)
    chosen = ""

    for cand in _x44f0:
        if cand and cand in families_set:
            chosen = cand
            break

    if not chosen and families:
        keywords = ('yahei', '雅黑', 'hei', 'sans', 'noto', 'pingfang', 'han', '微米黑')
        for fam in families:
            low = fam.lower()
            if any(k in low or k in fam for k in keywords):
                chosen = fam
                break

    if not chosen:
        chosen = _x44f0[0]
    _xe1c2 = chosen
    return chosen


def _build_ui_font(point_size: int = 10, bold: bool = True):
    
    family = _resolve_ui_font_family()
    try:
        f = QFont(family)
        try:
            f.setPointSize(int(point_size))
        except Exception:
            pass
        if bold:
            try:
                f.setBold(True)
                f.setWeight(QFont.Bold)
            except Exception:
                pass
        try:
            f.setStyleStrategy(QFont.PreferMatch)
        except Exception:
            pass
        return f
    except Exception:
        f = QFont()
        try:
            f.setPointSize(int(point_size))
        except Exception:
            pass
        if bold:
            try:
                f.setBold(True)
            except Exception:
                pass
        return f

_xd96c = {
    'module_power': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.85) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v7"/><path d="M17.5 7a7.5 7.5 0 1 1-11 0"/></g></svg>',
    'module_logic': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5l7 7-7 7-7-7z"/><path d="M12 3v2"/><path d="M21 12h-2"/><path d="M12 21v-2"/><path d="M3 12h2"/></g></svg>',
    'module_image': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="6" width="10.5" height="10" rx="2"/><path d="M6.5 14l2.2-2.2 2.2 2.2 1.8-1.8 2.1 2.1"/><circle cx="16.8" cy="15.8" r="2.6"/><path d="M18.6 17.6L20 19"/></g></svg>',
    'module_ocr': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 5h7l3 3v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/><path d="M14 5v4h4"/><path d="M8 12h8"/><path d="M8 15h8"/><path d="M8 18h5"/></g></svg>',
    'module_color': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 5l5 5"/><path d="M13 6l-6.5 6.5a2.2 2.2 0 0 0 0 3.1l3 3a2.2 2.2 0 0 0 3.1 0L19 14"/><path d="M8.5 12.5l3 3"/></g><circle cx="18.5" cy="8.5" r="1.2" fill="{accent}"/></svg>',
    'module_delay': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7"/><path d="M12 8v4l2.6 1.7"/></g></svg>',
    'module_system': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.85) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="2.6"/><path d="M12 4v2.3"/><path d="M12 17.7V20"/><path d="M4 12h2.3"/><path d="M17.7 12H20"/><path d="M6 6l1.6 1.6"/><path d="M16.4 16.4L18 18"/><path d="M18 6l-1.6 1.6"/><path d="M7.6 16.4L6 18"/></g></svg>',
    'module_keyboard': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="8" width="14" height="8" rx="2"/><path d="M7.5 10.5h0.5"/><path d="M10 10.5h0.5"/><path d="M12.5 10.5h0.5"/><path d="M15 10.5h0.5"/><path d="M7.5 13.5h9"/></g></svg>',
    'module_mouse': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5a5 5 0 0 1 5 5v5a5 5 0 0 1-10 0v-5a5 5 0 0 1 5-5z"/><path d="M12 5v5"/></g></svg>',
    'module_composite': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="6" width="10" height="8" rx="1.5"/><rect x="9" y="9" width="10" height="8" rx="1.5"/></g></svg>',
    'module_sequence': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 8l4-2v10"/><path d="M10 9l4-2v10"/><path d="M15 8l4-2v10"/></g></svg>',
    'module_record': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7"/></g><circle cx="12" cy="12" r="3" fill="{accent}"/></svg>',
    'module_change': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8l-3 3 3 3"/><path d="M3 11h9"/><path d="M18 16l3-3-3-3"/><path d="M21 13h-9"/></g></svg>',
    'control_window_bind': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="6.5" width="10" height="8" rx="1.5"/><path d="M5 9h10"/><path d="M14.5 12.5a3 3 0 0 1 4.2 0"/><path d="M13.8 13.2l-1.4 1.4a3 3 0 0 0 4.2 4.2l1.4-1.4"/></g></svg>',
    'control_record': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7"/></g><circle cx="12" cy="12" r="3" fill="{accent}"/></svg>',
    'control_run': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(-0.85 0)"><path d="M10 8l8 4-8 4z" fill="{fg}"/></g></svg>',
    'control_stop': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><rect x="8" y="8" width="8" height="8" rx="1.2" fill="{fg}"/></svg>',
    'control_package': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 9l7-3.5L19 9l-7 3.5z"/><path d="M5 9v8l7 3.5 7-3.5V9"/><path d="M12 12.5V20.5"/></g></svg>',
    'control_yolo': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 8V6a1.5 1.5 0 0 1 1.5-1.5H9"/><path d="M15 4.5h2.5A1.5 1.5 0 0 1 19 6v2"/><path d="M19 16v2a1.5 1.5 0 0 1-1.5 1.5H15"/><path d="M9 19.5H6.5A1.5 1.5 0 0 1 5 18v-2"/><rect x="8.5" y="8.5" width="7" height="7" rx="1.2"/></g><circle cx="12" cy="12" r="1.4" fill="{accent}"/></svg>',
    'control_settings': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8h8"/><circle cx="16.5" cy="8" r="1.7" fill="{accent}" stroke="none"/><path d="M6 16h5"/><circle cx="12.5" cy="16" r="1.7" fill="{accent}" stroke="none"/><path d="M17 16h1"/></g></svg>',
    'tb_new': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 7v10"/><path d="M7 12h10"/></g></svg>',
    'tb_open': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.88) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7h6l2 2h10v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M3 11h18"/></g></svg>',
    'tb_save': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(0.6 -0.8)"><g transform="translate(12 12) scale(0.80) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h12l2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><path d="M7 4v6h10V4"/><path d="M8 20v-6h8v6"/></g></g></svg>',
    'tb_save_as': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(0.8 -0.2)"><g transform="translate(12 12) scale(0.80) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h12l2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><path d="M7 4v6h10V4"/><path d="M9 16l6-6"/><path d="M13 10h2v2"/></g></g></svg>',
    'tb_theme_sun': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.75) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3.5"/><path d="M12 2v2.5"/><path d="M12 19.5V22"/><path d="M2 12h2.5"/><path d="M19.5 12H22"/><path d="M4.2 4.2l1.8 1.8"/><path d="M18 18l1.8 1.8"/><path d="M19.8 4.2L18 6"/><path d="M6 18l-1.8 1.8"/></g></svg>',
    'tb_theme_moon': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.88) translate(-12 -12)"><circle cx="13.2" cy="11.5" r="6.3" fill="{fg}"/><circle cx="16.4" cy="9.6" r="6.3" fill="{bg}"/><circle cx="7.8" cy="8.2" r="1.0" fill="{fg}" fill-opacity="0.95"/><circle cx="9.2" cy="14.9" r="0.8" fill="{fg}" fill-opacity="0.75"/></g></svg>',
    'tb_grid': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.90) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 8h14"/><path d="M5 12h14"/><path d="M5 16h14"/><path d="M8 5v14"/><path d="M12 5v14"/><path d="M16 5v14"/></g></svg>',
    'tb_align_left': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6v12"/><rect x="9" y="7" width="9" height="3" rx="1"/><rect x="9" y="14" width="7" height="3" rx="1"/></g></svg>',
    'tb_align_right': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6v12"/><rect x="6" y="7" width="9" height="3" rx="1"/><rect x="8" y="14" width="7" height="3" rx="1"/></g></svg>',
    'tb_align_vcenter': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6v12"/><rect x="7" y="7" width="10" height="3" rx="1"/><rect x="8" y="14" width="8" height="3" rx="1"/></g></svg>',
    'tb_align_top': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6h12"/><rect x="7" y="9" width="3" height="9" rx="1"/><rect x="14" y="9" width="3" height="7" rx="1"/></g></svg>',
    'tb_align_bottom': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 18h12"/><rect x="7" y="6" width="3" height="9" rx="1"/><rect x="14" y="8" width="3" height="7" rx="1"/></g></svg>',
    'tb_align_hcenter': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 12h12"/><rect x="7" y="7" width="3" height="10" rx="1"/><rect x="14" y="8" width="3" height="8" rx="1"/></g></svg>',
    'tb_edge_straight': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="7" cy="12" r="2.2"/><circle cx="17" cy="12" r="2.2"/><path d="M9.6 12h4.2"/><path d="M13.8 12h1.6"/></g></svg>',
    'tb_group': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="6.5" width="9" height="7" rx="1.5"/><rect x="11.5" y="10.5" width="9" height="7" rx="1.5"/></g></svg>',
    'tb_ungroup': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="6.5" width="9" height="7" rx="1.5"/><rect x="11.5" y="10.5" width="9" height="7" rx="1.5"/><path d="M8 3.5l2 1.5-2 1.5"/><path d="M16 20.5l-2-1.5 2-1.5"/></g></svg>',
    'module_group': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="6.5" width="9" height="7" rx="1.5"/><rect x="11.5" y="10.5" width="9" height="7" rx="1.5"/></g></svg>',
    'tb_sort': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 7h10"/><path d="M7 12h7"/><path d="M7 17h4"/></g></svg>',
    'tb_language': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="6.8"/><path d="M5.2 12h13.6"/><path d="M12 5.2c2.2 2.4 2.2 11.2 0 13.6"/><path d="M12 5.2c-2.2 2.4-2.2 11.2 0 13.6"/></g></svg>',
    'tb_arrange_h': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="8" width="4" height="8" rx="1"/><rect x="10" y="6" width="4" height="12" rx="1"/><rect x="15" y="9" width="4" height="6" rx="1"/></g></svg>',
    'tb_arrange_v': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="5" width="8" height="4" rx="1"/><rect x="6" y="10" width="12" height="4" rx="1"/><rect x="9" y="15" width="6" height="4" rx="1"/></g></svg>',
    'tb_driver': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="7" width="10" height="10" rx="2"/><path d="M10 4v3"/><path d="M14 4v3"/><path d="M10 17v3"/><path d="M14 17v3"/><path d="M4 10h3"/><path d="M4 14h3"/><path d="M17 10h3"/><path d="M17 14h3"/></g></svg>',
    'tb_sound': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 10v4h3l4 3.5v-11L8 10z"/><path d="M15.5 9a4 4 0 0 1 0 6"/><path d="M17.8 6.8a7.5 7.5 0 0 1 0 10.4"/></g></svg>',
    'tb_sound_off': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 10v4h3l4 3.5v-11L8 10z"/><path d="M15.5 12l3.5-3.5"/><path d="M19 12l-3.5 3.5"/></g></svg>',
    'tb_hotkey': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4.5" y="8.5" width="12" height="7" rx="1.8"/><path d="M8 12h1.5"/><path d="M11.2 12h1.5"/><path d="M14.4 12h1.5"/></g><circle cx="19" cy="6" r="2.4" fill="{accent}"/></svg>',
    'tb_hotkey_off': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4.5" y="8.5" width="12" height="7" rx="1.8"/><path d="M8 12h1.5"/><path d="M11.2 12h1.5"/><path d="M14.4 12h1.5"/></g><path d="M6.5 15.5L16.5 8.5" stroke="{accent}" stroke-width="2.2" stroke-linecap="round"/></svg>',
}

def _x3ee0(name):
    


    tpl = _xd96c.get(name, "")
    try:
        icons_dir = os.path.join(os.path.dirname(__file__), '..', 'icons')
        path = os.path.join(icons_dir, f"{name}.svg")
        if os.path.isfile(path):
            with open(path, 'r', encoding='utf-8') as f:
                tpl = f.read()
    except Exception:
        pass
    return tpl


def _x368a(name, fg_color: QColor, bg_color: QColor, accent_color=None, icon_sizes=(16, 18, 20, 22, 24), hover_bg_color=None):
    tpl = _x3ee0(name)
    if not tpl:
        return QIcon()
    def _svg_color(v):
        if v is None:
            return 'none'
        if isinstance(v, QColor):
            try:
                if v.alpha() == 0:
                    return 'none'
            except Exception:
                pass
            return v.name()
        return str(v)

    def _render_icon(bg, mode=QIcon.Normal):
        svg = tpl.format(
            fg=_svg_color(fg_color),
            bg=_svg_color(bg),
            accent=_svg_color(accent_color if accent_color is not None else fg_color),
            stroke=_svg_color(fg_color),
        )
        data = QByteArray(svg.encode('utf-8'))
        renderer = QSvgRenderer(data)
        for s in icon_sizes:
            pm = QPixmap(s, s)
            pm.fill(Qt.transparent)
            p = QPainter(pm)
            try:
                renderer.render(p)
            finally:
                p.end()
            icon.addPixmap(pm, mode)

    icon = QIcon()
    _render_icon(bg_color, QIcon.Normal)
    if hover_bg_color is not None:
        _render_icon(hover_bg_color, QIcon.Active)
    return icon

def _x430b(key: str, theme_name: str):
    light = {
        'module_power': (QColor('#E8F5E9'), QColor('#16A34A'), QColor('#16A34A')),
        'module_logic': (QColor('#EEF2FF'), QColor('#4F46E5'), QColor('#4F46E5')),
        'module_image': (QColor('#EFF6FF'), QColor('#2563EB'), QColor('#2563EB')),
        'module_ocr': (QColor('#ECFEFF'), QColor('#0891B2'), QColor('#0891B2')),
        'module_color': (QColor('#FFF7ED'), QColor('#EA580C'), QColor('#F97316')),
        'module_delay': (QColor('#F1F5F9'), QColor('#334155'), QColor('#334155')),
        'module_system': (QColor('#F3E8FF'), QColor('#7C3AED'), QColor('#7C3AED')),
        'module_keyboard': (QColor('#F0FDFA'), QColor('#0F766E'), QColor('#0F766E')),
        'module_mouse': (QColor('#FDF2F8'), QColor('#BE185D'), QColor('#BE185D')),
        'module_composite': (QColor('#FFF7ED'), QColor('#B45309'), QColor('#FB923C')),
        'module_sequence': (QColor('#EFF6FF'), QColor('#2563EB'), QColor('#2563EB')),
        'module_record': (QColor('#FEF2F2'), QColor('#991B1B'), QColor('#EF4444')),
        'module_change': (QColor('#F5F3FF'), QColor('#6D28D9'), QColor('#8B5CF6')),
        'control_window_bind': (QColor('#EFF6FF'), QColor('#2563EB'), QColor('#2563EB')),
        'control_record': (QColor('#FEF2F2'), QColor('#991B1B'), QColor('#EF4444')),
        'control_run': (QColor('#ECFDF5'), QColor('#16A34A'), QColor('#16A34A')),
        'control_stop': (QColor('#FEF2F2'), QColor('#B91C1C'), QColor('#B91C1C')),
        'control_package': (QColor('#FFFBEB'), QColor('#B45309'), QColor('#B45309')),
        'control_yolo': (QColor('#F5F3FF'), QColor('#7C3AED'), QColor('#7C3AED')),
        'control_settings': (QColor('#F1F5F9'), QColor('#334155'), QColor('#60A5FA')),
        'tb_new': (QColor('#E8F5E9'), QColor('#16A34A'), QColor('#16A34A')),
        'tb_open': (QColor('#EFF6FF'), QColor('#2563EB'), QColor('#2563EB')),
        'tb_save': (QColor('#EEF2FF'), QColor('#4F46E5'), QColor('#4F46E5')),
        'tb_save_as': (QColor('#FFF7ED'), QColor('#EA580C'), QColor('#F97316')),
        'tb_theme_sun': (QColor('#FFFBEB'), QColor('#B45309'), QColor('#B45309')),
        'tb_group': (QColor('#DBEAFE'), QColor('#3B82F6'), QColor('#3B82F6')),
        'tb_ungroup': (QColor('#F3F4F6'), QColor('#6B7280'), QColor('#6B7280')),
        'module_group': (QColor('#DBEAFE'), QColor('#3B82F6'), QColor('#3B82F6')),
        'tb_theme_moon': (QColor('#EEF2FF'), QColor('#4F46E5'), QColor('#4F46E5')),
        'tb_grid': (QColor('#EFF6FF'), QColor('#2563EB'), QColor('#2563EB')),
        'tb_driver': (QColor('#EEF2FF'), QColor('#6366F1'), QColor('#6366F1')),
    }
    dark = {
        'module_power': (QColor('#0D2A1B'), QColor('#34D399'), QColor('#34D399')),
        'module_logic': (QColor('#171A3A'), QColor('#A5B4FC'), QColor('#A5B4FC')),
        'module_image': (QColor('#102548'), QColor('#93C5FD'), QColor('#93C5FD')),
        'module_ocr': (QColor('#083344'), QColor('#67E8F9'), QColor('#67E8F9')),
        'module_color': (QColor('#3A1D0B'), QColor('#FDBA74'), QColor('#FB923C')),
        'module_delay': (QColor('#111827'), QColor('#E5E7EB'), QColor('#E5E7EB')),
        'module_system': (QColor('#2A0E3B'), QColor('#D8B4FE'), QColor('#D8B4FE')),
        'module_keyboard': (QColor('#022C22'), QColor('#5EEAD4'), QColor('#5EEAD4')),
        'module_mouse': (QColor('#3B0A2A'), QColor('#F9A8D4'), QColor('#F9A8D4')),
        'module_composite': (QColor('#3A1D0B'), QColor('#FDBA74'), QColor('#FB923C')),
        'module_sequence': (QColor('#102548'), QColor('#93C5FD'), QColor('#93C5FD')),
        'module_record': (QColor('#3A0B0B'), QColor('#FCA5A5'), QColor('#F87171')),
        'module_change': (QColor('#1E1B4B'), QColor('#C4B5FD'), QColor('#A78BFA')),
        'control_window_bind': (QColor('#102548'), QColor('#93C5FD'), QColor('#93C5FD')),
        'control_record': (QColor('#3A0B0B'), QColor('#FCA5A5'), QColor('#F87171')),
        'control_run': (QColor('#052E1B'), QColor('#6EE7B7'), QColor('#6EE7B7')),
        'control_stop': (QColor('#3A0B0B'), QColor('#FCA5A5'), QColor('#FCA5A5')),
        'control_package': (QColor('#3B2A08'), QColor('#FCD34D'), QColor('#FCD34D')),
        'control_yolo': (QColor('#2A0E3B'), QColor('#D8B4FE'), QColor('#D8B4FE')),
        'control_settings': (QColor('#0B1220'), QColor('#E5E7EB'), QColor('#60A5FA')),
        'tb_new': (QColor('#0D2A1B'), QColor('#34D399'), QColor('#34D399')),
        'tb_open': (QColor('#102548'), QColor('#93C5FD'), QColor('#93C5FD')),
        'tb_save': (QColor('#171A3A'), QColor('#A5B4FC'), QColor('#A5B4FC')),
        'tb_save_as': (QColor('#3A1D0B'), QColor('#FDBA74'), QColor('#FB923C')),
        'tb_group': (QColor('#102548'), QColor('#60A5FA'), QColor('#60A5FA')),
        'tb_ungroup': (QColor('#1F2937'), QColor('#9CA3AF'), QColor('#9CA3AF')),
        'module_group': (QColor('#102548'), QColor('#60A5FA'), QColor('#60A5FA')),
        'tb_theme_sun': (QColor('#3B2A08'), QColor('#FCD34D'), QColor('#FCD34D')),
        'tb_theme_moon': (QColor('#171A3A'), QColor('#A5B4FC'), QColor('#A5B4FC')),
        'tb_grid': (QColor('#102548'), QColor('#93C5FD'), QColor('#93C5FD')),
        'tb_driver': (QColor('#1E1B4B'), QColor('#A5B4FC'), QColor('#A5B4FC')),
    }
    table = dark if theme_name == 'dark' else light
    return table.get(key, (QColor('#E5E7EB'), QColor('#111827'), QColor('#111827')))

class CenteredIconTextButton(QPushButton):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._icon_text_spacing = 6
        self._text_baseline_offset = 0
        self._align_left = False

    def set_icon_text_spacing(self, spacing: int):
        self._icon_text_spacing = max(0, int(spacing))
        self.update()

    def set_text_baseline_offset(self, offset: int):
        self._text_baseline_offset = int(offset)
        self.update()

    def set_align_left(self, on: bool):
        
        self._align_left = bool(on)
        self.update()

    def paintEvent(self, event):
        p = QStylePainter(self)
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        base = QStyleOptionButton(opt)
        base.text = ""
        base.icon = QIcon()
        p.drawControl(QStyle.CE_PushButton, base)
        content = self.style().subElementRect(QStyle.SE_PushButtonContents, opt, self)
        icon = opt.icon
        text = opt.text or ""
        has_icon = not icon.isNull()
        has_text = bool(text)
        spacing = self._icon_text_spacing if (has_icon and has_text) else 0
        icon_size = opt.iconSize if has_icon else QSize(0, 0)
        fm = p.fontMetrics()
        text_w = fm.horizontalAdvance(text) if has_text else 0
        text_h = fm.height() if has_text else 0
        total_w = icon_size.width() + spacing + text_w
        total_h = max(icon_size.height(), text_h)
        if total_w <= 0 or total_h <= 0:
            return
        if self._align_left:
            x0 = content.x()
        else:
            x0 = content.x() + int((content.width() - total_w) / 2)
        y0 = content.y() + int((content.height() - total_h) / 2)
        cy = y0 + total_h / 2.0
        if has_icon:
            if not self.isEnabled():
                mode = QIcon.Disabled
            elif opt.state & QStyle.State_MouseOver:
                mode = QIcon.Active
            else:
                mode = QIcon.Normal
            state = QIcon.On if (opt.state & QStyle.State_On) else QIcon.Off
            pm = icon.pixmap(icon_size, mode, state)
            ix = x0
            iy = y0 + int((total_h - icon_size.height()) / 2)
            p.drawPixmap(QRect(ix, iy, icon_size.width(), icon_size.height()), pm)
        if has_text:
            tx = x0 + (icon_size.width() + spacing if has_icon else 0)
            p.setPen(opt.palette.color(QPalette.ButtonText))
            baseline = int(cy + (fm.ascent() - fm.descent()) / 2.0 + self._text_baseline_offset)
            p.drawText(QPoint(tx, baseline), text)


class ToolbarOffsetToolButton(QToolButton):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._text_baseline_offset = 0
        self._glow_opacity = 0.0
        self._glow_color = QColor(59, 130, 246)
        try:
            self.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        except Exception:
            pass

    def set_glow(self, opacity: float, color: QColor = None):
        self._glow_opacity = max(0.0, min(1.0, float(opacity)))
        if color is not None:
            self._glow_color = QColor(color)
        self.update()

    def event(self, event):
        if event.type() == QEvent.ToolTip:
            return True
        return super().event(event)

    def set_text_baseline_offset(self, offset: int):
        self._text_baseline_offset = int(offset)
        self.update()

    def paintEvent(self, event):
        p = QStylePainter(self)
        opt = QStyleOptionToolButton()
        self.initStyleOption(opt)
        base = QStyleOptionToolButton(opt)
        base.text = ""
        base.icon = QIcon()
        p.drawComplexControl(QStyle.CC_ToolButton, base)
        content = self.style().subControlRect(QStyle.CC_ToolButton, opt, QStyle.SC_ToolButton, self)
        if not content.isValid() or content.isEmpty():
            content = opt.rect
        icon = opt.icon
        text = opt.text or ""
        has_icon = not icon.isNull()
        has_text = bool(text)
        spacing = 6 if (has_icon and has_text) else 0
        icon_size = opt.iconSize if has_icon else QSize(0, 0)
        fm = p.fontMetrics()
        text_w = fm.horizontalAdvance(text) if has_text else 0
        text_h = fm.height() if has_text else 0
        total_w = icon_size.width() + spacing + text_w
        total_h = max(icon_size.height(), text_h)
        if total_w <= 0 or total_h <= 0:
            return
        x0 = content.x() + int((content.width() - total_w) / 2)
        y0 = content.y() + int((content.height() - total_h) / 2)
        cy = y0 + total_h / 2.0
        if has_icon:
            if not self.isEnabled():
                mode = QIcon.Disabled
            elif opt.state & QStyle.State_MouseOver:
                mode = QIcon.Active
            else:
                mode = QIcon.Normal
            state = QIcon.On if (opt.state & QStyle.State_On) else QIcon.Off
            pm = icon.pixmap(icon_size, mode, state)
            ix = x0
            iy = y0 + int((total_h - icon_size.height()) / 2)
            p.drawPixmap(QRect(ix, iy, icon_size.width(), icon_size.height()), pm)
        if has_text:
            tx = x0 + (icon_size.width() + spacing if has_icon else 0)
            p.setPen(opt.palette.color(QPalette.ButtonText))
            baseline = int(cy + (fm.ascent() - fm.descent()) / 2.0 + self._text_baseline_offset)
            p.drawText(QPoint(tx, baseline), text)


        if self._glow_opacity > 0.01:
            glow_rect = self.rect().adjusted(3, 3, -3, -3)
            gc = QColor(self._glow_color)
            gc.setAlpha(int(self._glow_opacity * 220))
            pen = QPen(gc, 1.8, Qt.DashLine)
            pen.setDashPattern([5, 4])
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(glow_rect, 5, 5)

class NodeSpec:
    def __init__(self, name, inputs, outputs, params):
        self.name = name
        self.inputs = inputs
        self.outputs = outputs
        self.params = params


PORT_SEMANTIC_COLORS = {
    '启动': QColor('#0FDC78'),
    '入口': QColor('#0FDC78'),
    '出口': QColor('#FFD700'),
    '参数': QColor('#3EC8F8'),
    '正则': QColor('#EA5704'),
    '负则': QColor('#FAFAFA'),
    '条件': QColor('#FF69B4'),
    '循环': QColor('#EC651F'),
}








_x6de8 = {
    '出口': '#FB7185',
    '参数': '#38BDF8',
    '正则': '#A855F7',
    '负则': '#1E3A8A',
    '条件': '#FFD700',
    '循环': '#EC651F',
}


def _semantic_color(name):
    norm = _xd787(name)
    if current_theme().name != 'dark' and norm in _x6de8:
        return QColor(_x6de8[norm])
    c = PORT_SEMANTIC_COLORS.get(norm)
    if c is None:
        return None
    try:
        return QColor(c)
    except Exception:
        return c


def _xd35c(port_name):
    t = str(port_name or "").strip()
    if not t.startswith('#'):
        return t
    parts = t.split(None, 1)
    if len(parts) != 2:
        return t
    head = str(parts[0])[1:]
    if not head.isdigit():
        return t
    return str(parts[1]).strip()


def _xd787(port_name):
    base = _xd35c(port_name)
    if base in PORT_SEMANTIC_COLORS:
        return base
    try:
        keys = sorted(PORT_SEMANTIC_COLORS.keys(), key=lambda x: len(str(x)), reverse=True)
    except Exception:
        keys = list(PORT_SEMANTIC_COLORS.keys())
    for k in keys:
        ks = str(k)
        if ks and str(base).startswith(ks):
            return ks
    return base


NODE_SPECS = {
    '启停': NodeSpec('启停', [], ['启动'], {}),
    '中转': NodeSpec('中转', ['参数'], ['参数'], {}),
    '图片': NodeSpec('图片', ['入口', '循环'], ['正则', '负则', '参数', '条件'], {}),
    'OCR': NodeSpec('OCR', ['入口', '参数', '循环'], ['正则', '负则', '参数', '条件'], {}),
    '颜色': NodeSpec('颜色', ['入口', '循环'], ['正则', '负则', '条件'], {}),
    '变化': NodeSpec('变化', ['入口', '循环'], ['正则', '负则', '参数', '条件'], {}),
    '键盘': NodeSpec('键盘', ['入口', '参数', '条件', '循环'], ['出口'], {},),
    '鼠标': NodeSpec('鼠标', ['入口', '参数', '条件', '循环'], ['出口'], {}),
    '延迟': NodeSpec('延迟', ['入口'], ['出口'], {}),
    '录制': NodeSpec('录制', ['入口', '条件', '循环'], ['出口'], {}),
    '系统': NodeSpec('系统', ['入口', '条件'], ['出口'], {}),
    '组合': NodeSpec('组合', ['入口', '参数', '循环'], ['正则', '负则', '参数', '条件'], {}),
    '顺序': NodeSpec('顺序', ['入口', '条件', '参数', '循环'], ['出口'], {}),
}


class EdgeItem(QGraphicsPathItem):
    HANDLE_SCALE = 1.15
    HANDLE_MIN = 70.0
    HANDLE_MAX = 200.0

    def __init__(self, start_port, end_port=None):
        super().__init__()
        self.setZValue(-2)
        self.start_port = start_port
        self.end_port = end_port
        self.branch_index = 0
        self._shape_cache = None


        self.params = {}


        self._cached_path_length = 0.0



        self._port_pos_override = {}











        self._runtime_highlight = False
        self.traversal_particles = []
        self.flow_particles = []
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, False)
        self.setVisible(True)
        self.update_path()

    def _port_dir_sign(self, port, default_sign: float):
        t = getattr(port, 'port_type', None)
        if t == 'output':
            return 1.0
        if t == 'input':
            return -1.0
        return float(default_sign)

    def _build_comfyui_path(self, p1: QPointF, p2: QPointF, start_dir_sign: float, end_dir_sign: float):
        dx = float(p2.x() - p1.x())
        dy = float(p2.y() - p1.y())
        abs_dx = abs(dx)
        def clamp(v, lo, hi):
            if v < lo:
                return lo
            if v > hi:
                return hi
            return v

        signed_forward = dx * float(start_dir_sign)
        band = 90.0
        t = clamp((band - signed_forward) / (2.0 * band), 0.0, 1.0)
        t = t * t * (3.0 - 2.0 * t)

        base_fwd = clamp(abs_dx * 0.5, 65.0, 220.0)
        base_rev = clamp(abs_dx * 0.32, 70.0, 145.0)
        base = base_fwd * (1.0 - t) + base_rev * t
        extra = (14.0 + clamp(abs_dx * 0.05, 0.0, 18.0)) * t
        handle = clamp((base + extra) * float(self.HANDLE_SCALE), float(self.HANDLE_MIN), float(self.HANDLE_MAX))

        tilt = dy * 0.18
        tilt = clamp(tilt, -42.0, 42.0)
        c1 = QPointF(p1.x() + start_dir_sign * handle, p1.y() + tilt)
        c2 = QPointF(p2.x() + end_dir_sign * handle, p2.y() - tilt)



        if signed_forward < -60.0 and abs(dy) < 40.0:
            c1 = QPointF(c1.x(), c1.y() - 5.0)
            c2 = QPointF(c2.x(), c2.y() - 5.0)
        path = QPainterPath()
        path.moveTo(p1)
        path.cubicTo(c1, c2, p2)
        return path

    def _build_straight_path(self, p1: QPointF, p2: QPointF, start_dir_sign: float, end_dir_sign: float):
        grid_step = 20.0
        try:
            sc = self.scene()
            if sc is not None:
                grid_step = float(getattr(sc, 'grid_step', 20) or 20)
        except Exception:
            grid_step = 20.0
        handle = max(3.0, grid_step * 0.45)
        dy = float(p2.y() - p1.y())
        h1 = QPointF(p1.x() + start_dir_sign * handle, p1.y())
        h2 = QPointF(p2.x() + end_dir_sign * handle, p2.y())


        if (p2.x() - p1.x()) * start_dir_sign < -40.0 and abs(dy) < 40.0:
            h1 = QPointF(h1.x(), h1.y() - 5.0)
            h2 = QPointF(h2.x(), h2.y() - 5.0)
        path = QPainterPath()
        path.moveTo(p1)
        path.lineTo(h1)
        path.lineTo(h2)
        path.lineTo(p2)
        return path

    def _build_path(self, p1: QPointF, p2: QPointF, start_dir_sign: float, end_dir_sign: float):
        use_straight = False
        try:
            use_straight = bool(getattr(self.scene(), 'edge_straight', False))
        except Exception:
            use_straight = False
        if use_straight:
            return self._build_straight_path(p1, p2, start_dir_sign, end_dir_sign)
        return self._build_comfyui_path(p1, p2, start_dir_sign, end_dir_sign)

    def set_end_port(self, end_port):
        self.end_port = end_port
        self.update_path()

    def set_runtime_highlight(self, on: bool) -> None:


        return

    def mouseDoubleClickEvent(self, event):
        
        try:
            ep = getattr(self, 'end_port', None)
            sp = getattr(self, 'start_port', None)
            if ep is not None and sp is not None and str(getattr(ep, 'name', "") or "") == '循环':
                if str(getattr(sp, 'name', "") or "") in {'出口', '正则', '负则'}:
                    scene = self.scene()
                    if scene is not None and hasattr(scene, '_open_loop_settings'):
                        try:
                            event.accept()
                        except Exception:
                            pass

                        from PySide6.QtCore import QTimer
                        QTimer.singleShot(0, lambda: scene._open_loop_settings(self, is_new=False))
                        return
        except Exception:
            pass
        super().mouseDoubleClickEvent(event)

    def push_traversal_particle(self, duration: float = 1.0) -> None:


        return

    def set_branch_index(self, idx):
        self.branch_index = max(1, int(idx))
        try:
            if self.end_port and hasattr(self.end_port, 'node'):
                self.end_port.node.update_branch_from_input()
        except Exception:
            pass

    def is_return_edge(self):
        return False

    def _effective_port_pos(self, port):
        

        if port is None:
            return None
        fn = None
        try:
            fn = self._port_pos_override.get(port)
        except Exception:
            fn = None
        if fn is not None:
            try:
                p = fn(port)
                if p is not None:
                    return QPointF(p)
            except Exception:
                pass
        try:
            return port.scenePos()
        except Exception:
            return None

    def set_port_pos_override(self, port, fn):
        
        try:
            if fn is None:
                self._port_pos_override.pop(port, None)
            else:
                self._port_pos_override[port] = fn
        except Exception:
            pass
        try:
            print(f"[EdgeItem.set_port_pos_override] edge={id(self)} port={port.name if port else None} "
                  f"fn_set={fn is not None}")
        except Exception:
            pass
        self.update_path()

    def update_path(self):
        if self.start_port is None:
            return
        p1 = self._effective_port_pos(self.start_port)
        p2 = self._effective_port_pos(self.end_port) if self.end_port else p1
        if p1 is None:
            return
        if p2 is None:
            p2 = p1
        start_dir_sign = self._port_dir_sign(self.start_port, 1.0)
        if self.end_port is not None:
            end_dir_sign = self._port_dir_sign(self.end_port, -start_dir_sign)
        else:
            end_dir_sign = -start_dir_sign
        if start_dir_sign == end_dir_sign:
            end_dir_sign = -start_dir_sign
        try:
            self.prepareGeometryChange()
        except Exception:
            pass
        new_path = self._build_path(p1, p2, start_dir_sign, end_dir_sign)
        self.setPath(new_path)
        self._shape_cache = None
        try:
            self._cached_path_length = float(new_path.length())
        except Exception:
            self._cached_path_length = 0.0

    def update_path_to(self, p2):
        if self.start_port is None:
            return
        p1 = self._effective_port_pos(self.start_port)
        if p1 is None:
            return
        start_dir_sign = self._port_dir_sign(self.start_port, 1.0)
        end_dir_sign = -start_dir_sign
        try:
            self.prepareGeometryChange()
        except Exception:
            pass
        new_path = self._build_path(p1, p2, start_dir_sign, end_dir_sign)
        self.setPath(new_path)
        self._shape_cache = None
        try:
            self._cached_path_length = float(new_path.length())
        except Exception:
            self._cached_path_length = 0.0

    def paint(self, painter, option, widget):
        if self.start_port is None:
            return
        path = self.path()
        if path is None or path.isEmpty():
            return

        base = None
        try:
            base = _semantic_color(getattr(self.start_port, 'name', None))
        except Exception:
            base = None
        if base is None:
            base = QColor(current_theme().selection_border)
        else:
            base = QColor(base)

        try:
            low_detail = bool(getattr(self.scene(), 'low_detail', False))
        except Exception:
            low_detail = False

        w = 1.0 if low_detail else 1.2

        main = QColor(base)
        main.setAlpha(220 if low_detail else 235)

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        pen_main = QPen(main, w)
        pen_main.setJoinStyle(Qt.RoundJoin)
        pen_main.setCapStyle(Qt.RoundCap)
        painter.setPen(pen_main)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        if self.end_port is None:
            end_pt = path.pointAtPercent(1.0)
            r = 3.0
            painter.setPen(QPen(main, 1.0))
            painter.setBrush(QBrush(main))
            painter.drawEllipse(QRectF(end_pt.x() - r, end_pt.y() - r, r * 2.0, r * 2.0))

        painter.restore()

    def hoverEnterEvent(self, event):
        s = self.scene()
        if getattr(s, 'is_panning', False) or getattr(s, 'low_detail', False):
            return
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        super().hoverLeaveEvent(event)

    def itemChange(self, change, value):
        return super().itemChange(change, value)

    def shape(self):
        path = self.path()
        if path is None or path.isEmpty():
            return QPainterPath()
        try:
            key = (path.elementCount(), int(self.isSelected()))
            if self._shape_cache is not None and isinstance(self._shape_cache, tuple) and self._shape_cache[0] == key:
                return QPainterPath(self._shape_cache[1])
        except Exception:
            key = None
        w = 10.0
        if self.isSelected():
            w = 13.0
        stroker = QPainterPathStroker()
        stroker.setWidth(w)
        stroker.setCapStyle(Qt.RoundCap)
        stroker.setJoinStyle(Qt.RoundJoin)
        shp = stroker.createStroke(path)
        try:
            self._shape_cache = (key, QPainterPath(shp))
        except Exception:
            self._shape_cache = None
        return shp


class PortItem(QGraphicsEllipseItem):
    def __init__(self, node, name, port_type):
        super().__init__(-3, -3, 6, 6)
        self.node = node
        self.name = name
        self.port_type = port_type
        self.edges = []
        self.branch_id = None
        self.hovered = False
        self.pulse_active = False
        self.pulse_phase = 0.0
        self._has_return_connection_flag = False
        self._has_connection_flag = False
        self._color_base = None
        self._brush_fill = None
        self._brush_disconnected = None
        self._brush_return = QBrush(QColor(255, 0, 0))
        self._pen_idle = None
        self._pen_fill = None
        self._pen_theme = None
        self._connect_hover = False
        self._setup_visuals()
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemSendsScenePositionChanges, True)
        self._apply_visual_state()

    def _setup_visuals(self):
        t = current_theme()
        base = _semantic_color(self.name)
        if base is None:
            if self.port_type == 'input':
                base = QColor(t.input_port_fill)
            else:
                base = QColor(t.output_port_fill)
        base_c = QColor(base)
        self._color_base = base_c
        self._brush_fill = QBrush(base_c)
        self._brush_disconnected = QBrush(Qt.NoBrush)
        self._pen_idle = QPen(base_c, 1.4)
        self._pen_fill = QPen(base_c, 1.4)
        self._pen_theme = t.name
        self.setBrush(self._brush_disconnected)
        self.setPen(self._pen_idle)

    def _apply_visual_state(self):
        try:
            connected = bool(self.edges)
        except Exception:
            connected = False
        if connected != self._has_connection_flag:
            self._has_connection_flag = connected

        if self._has_return_connection_flag:
            desired_brush = self._brush_return
            desired_pen = self._pen_fill or self._pen_idle
        elif self.hovered and self._has_connection_flag:
            desired_brush = self._brush_disconnected
            desired_pen = self._pen_idle
        elif self.hovered or self._connect_hover or self._has_connection_flag:
            desired_brush = self._brush_fill
            desired_pen = self._pen_fill or self._pen_idle
        else:
            desired_brush = self._brush_disconnected
            desired_pen = self._pen_idle
        try:
            if self.brush() != desired_brush:
                self.setBrush(desired_brush)
        except Exception:
            self.setBrush(desired_brush)
        try:
            if self.pen() != desired_pen:
                self.setPen(desired_pen)
        except Exception:
            pass

    def recalc_connection_state(self):
        self._apply_visual_state()
        self.update()

    def recalc_return_connection(self):
        has = False
        if has != self._has_return_connection_flag:
            self._has_return_connection_flag = has
            self._apply_visual_state()
            self.update()
        return has

    def hoverEnterEvent(self, event):
        if getattr(self.scene(), 'is_panning', False) or getattr(self.scene(), 'low_detail', False):
            return
        self.hovered = True
        try:

            if hasattr(self.node, '_destroy_anno_popup'):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        try:
            s = self.scene()
            if s is not None and hasattr(s, '_hovered_ports'):
                s._hovered_ports.add(self)
            if s is not None and hasattr(s, 'ensure_anim_timer'):
                s.ensure_anim_timer()
        except Exception:
            pass
        self._apply_visual_state()
        self.update()

    def hoverLeaveEvent(self, event):
        self.hovered = False
        try:
            s = self.scene()
            if s is not None and hasattr(s, '_hovered_ports'):
                s._hovered_ports.discard(self)
        except Exception:
            pass
        self._apply_visual_state()
        self.update()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemScenePositionHasChanged:
            for e in self.edges:
                e.update_path()
        return super().itemChange(change, value)

    def paint(self, painter, option, widget):
        t = current_theme()
        if self._pen_theme != t.name:
            self._setup_visuals()
            self._apply_visual_state()
        super().paint(painter, option, widget)

    def contextMenuEvent(self, event):

        scene = self.scene()
        try:
            if scene is not None and bool(getattr(scene, 'engine_locked', False)):
                try:
                    event.accept()
                except Exception:
                    pass
                try:
                    vw = None
                    try:
                        if hasattr(scene, 'views'):
                            vw = scene.views()[0] if scene.views() else None
                    except Exception:
                        vw = None
                    if vw is not None and hasattr(vw, 'show_toast'):
                        vw.show_toast(L('cv_running_locked'), duration=1500)
                except Exception:
                    pass
                return
        except Exception:
            pass



        try:
            if str(getattr(self, 'name', "") or "") == '循环':
                from PySide6.QtWidgets import QMenu
                m = QMenu()
                act = QAction(L('loop_title'), m)
                act.triggered.connect(
                    lambda *_: QTimer.singleShot(
                        0, lambda: scene._open_loop_settings(None, is_new=False, node=self.node)))
                m.addAction(act)
                m.exec(QCursor.pos())
                event.accept()
                return
        except Exception:
            pass
        if hasattr(scene, 'selective_clear_port_edges'):
            scene.selective_clear_port_edges(self)
        elif hasattr(scene, 'clear_port_edges'):
            scene.clear_port_edges(self)
        event.accept()

    def shape(self):
        if self.port_type == 'input':
            path = QPainterPath()
            path.addEllipse(QRectF(-6, -6, 12, 12))
            return path
        return super().shape()


class MemberRowItem(QGraphicsItem):
    def __init__(self, node, text, w, h, index=None, display_name=None, member_card_id=""):
        super().__init__(node)
        self.node = node
        self._w = int(w)
        self._h = int(h)
        self._hover = False
        self._annotation = ""
        self._anno_popup = None
        self._last_hover_global = None
        self._member_card_id = str(member_card_id or "").strip()
        shown_text = str(display_name or text)
        try:
            base_text = str(text or "").strip()
            disp_text = str(display_name or "").strip()
            if base_text and disp_text and disp_text != base_text:
                shown_text = f"{base_text}：{disp_text}"
            else:
                shown_text = base_text or disp_text
        except Exception:
            shown_text = str(display_name or text)
        self._text = QGraphicsSimpleTextItem(shown_text, self)
        self._index = index
        self._index_text = QGraphicsSimpleTextItem("" if index is None else f"#{int(index)}", self)
        ps = 10
        try:
            ps = int(node.title_item.font().pointSize())
            if ps <= 0:
                ps = 10
        except Exception:
            pass
        try:
            mf = QFont()
            mf.setFamily(_resolve_ui_font_family())
            mf.setPointSize(ps)
            mf.setBold(True)
            mf.setWeight(QFont.Bold)
            try:
                mf.setStyleStrategy(QFont.PreferMatch)
            except Exception:
                pass
        except Exception:
            mf = None
        if mf is not None:
            self._text.setFont(mf)
            self._index_text.setFont(mf)
            try:
                self._text.update()
                self._index_text.update()
            except Exception:
                pass
        self._text.setPos(6, max(0, int((self._h - self._text.boundingRect().height()) * 0.5)))
        self._index_text.setPos(max(0, int(self._w - self._index_text.boundingRect().width() - 6)), max(0, int((self._h - self._index_text.boundingRect().height()) * 0.5)))
        try:
            ct = current_theme()
            col = QColor(255, 255, 255) if ct.name == 'dark' else ct.text_color
            self._text.setBrush(QBrush(col))
            self._index_text.setBrush(QBrush(col))
        except Exception:
            pass
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemIsMovable, False)

    def boundingRect(self):
        return QRectF(0, 0, self._w, self._h)

    def paint(self, painter, option, widget):
        t = current_theme()
        r = self.boundingRect()
        try:
            col = QColor(255, 255, 255) if t.name == 'dark' else t.text_color
            self._text.setBrush(QBrush(col))
            self._index_text.setBrush(QBrush(col))
        except Exception:
            pass
        if self.isSelected():
            painter.setBrush(QBrush(QColor(t.selection_border)))
        elif self._hover:
            c = QColor(t.selection_border)
            c.setAlpha(60)
            painter.setBrush(QBrush(c))
        else:
            painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(t.node_border), 0))
        painter.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))

    def _show_annotation_tooltip(self):
        
        anno = str(getattr(self, '_annotation', "") or "").strip()
        if not anno:
            self._destroy_anno_popup()
            return
        try:
            s = self.node.scene() if self.node else None
            view = s.views()[0] if s and s.views() else None
            if view:
                br = self.node.sceneBoundingRect()
                right_center = br.right(), br.center().y()
                global_pos = view.mapToGlobal(view.mapFromScene(QPointF(right_center[0] + 8, right_center[1])))
                gp = QPoint(int(global_pos.x()), int(global_pos.y() - 10))
                if self._anno_popup is None:
                    self._anno_popup = AnnotationPopup(anno, gp)
                else:
                    self._anno_popup.update_position(gp)
                self._last_hover_global = gp
        except Exception:
            pass

    def _destroy_anno_popup(self):
        if self._anno_popup is not None:
            try:
                self._anno_popup.destroy()
            except Exception:
                pass
            self._anno_popup = None
            self._last_hover_global = None

    def hoverEnterEvent(self, event):
        self._hover = True
        self.update()

        try:
            if hasattr(self.node, '_destroy_anno_popup'):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        self._show_annotation_tooltip()

    def hoverMoveEvent(self, event):
        
        try:
            s = self.node.scene() if self.node else None
            view = s.views()[0] if s and s.views() else None
            if view:
                cur_gp = view.mapToGlobal(view.mapFromScene(event.scenePos()))
                last = self._last_hover_global
                if last is None:
                    self._show_annotation_tooltip()
                else:
                    dx = abs(cur_gp.x() - last.x())
                    dy = abs(cur_gp.y() - last.y())
                    if dx > 15 or dy > 15:
                        self._show_annotation_tooltip()
        except Exception:
            pass

    def hoverLeaveEvent(self, event):
        self._hover = False
        self.update()
        self._destroy_anno_popup()

    def mousePressEvent(self, event):

        try:
            if hasattr(self.node, '_suppress_annotation'):
                self.node._suppress_annotation = True
            if hasattr(self.node, '_destroy_anno_popup'):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        self._destroy_anno_popup()
        s = self.node.scene()
        if hasattr(s, 'dragging_node'):
            s.dragging_node = self.node
        self.node._drag_start_scene_pos = event.scenePos()
        self.node._drag_start_item_pos = self.node.pos()
        try:
            sels = [it for it in s.selectedItems() if isinstance(it, NodeItem)]
            if len(sels) > 1:
                s.dragging_multi = True
                s.multi_drag_origins = {n: n.pos() for n in sels}
            else:
                s.dragging_multi = False
                s.multi_drag_origins = {}
        except Exception:
            pass
        try:
            for r in list(getattr(self.node, 'composition_rows', [])):
                if r is not self:
                    r.setSelected(False)
        except Exception:
            pass
        try:
            self.setSelected(True)
        except Exception:
            pass
        if not self.node.isSelected():
            try:
                self.node.setSelected(True)
            except Exception:
                pass
        event.accept()

    def mouseMoveEvent(self, event):
        if self.node._drag_start_scene_pos is not None:
            d = event.scenePos() - self.node._drag_start_scene_pos
            s = self.node.scene()
            if hasattr(s, 'dragging_multi') and s.dragging_multi and isinstance(getattr(s, 'multi_drag_origins', None), dict):
                try:
                    for n, pos in list(s.multi_drag_origins.items()):
                        n.setPos(pos + d)
                except Exception:
                    pass
            else:
                self.node.setPos(self.node._drag_start_item_pos + d)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        try:
            self.node.mouseReleaseEvent(event)
        except Exception:
            pass

        try:
            if hasattr(self.node, '_suppress_annotation'):
                self.node._suppress_annotation = False
        except Exception:
            pass
        event.accept()

    def contextMenuEvent(self, event):

        try:
            if hasattr(self.node, '_suppress_annotation'):
                self.node._suppress_annotation = True
            if hasattr(self.node, '_destroy_anno_popup'):
                self.node._destroy_anno_popup()
        except Exception:
            pass
        s = self.node.scene()
        try:
            for r in list(getattr(self.node, 'composition_rows', [])):
                if r is not self:
                    r.setSelected(False)
            self.setSelected(True)
        except Exception:
            pass
        vw = s.views()[0] if hasattr(s, 'views') and len(s.views()) > 0 else None
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        a_del = QAction(L('ui_del_card'), m)
        a_cfg = QAction(L('ui_card_settings'), m)
        a_rename = QAction(L('ui_rename'), m)
        a_anno = QAction(L('ui_annotation'), m)
        a_release = QAction(L('ui_release_card'), m)
        a_up = QAction(L('ui_move_up'), m)
        a_down = QAction(L('ui_move_down'), m)
        a_copy = QAction(L('ui_copy'), m)
        a_copy.setShortcut(_xcf31('热键复制', 'Ctrl+C'))
        m.addAction(a_cfg)
        m.addAction(a_rename)
        m.addAction(a_anno)
        m.addAction(a_copy)
        m.addAction(a_up)
        m.addAction(a_down)
        m.addAction(a_del)
        m.addAction(a_release)

        def _ensure_member_settings(titles):
            try:
                settings = self.node.params.get('成员设置', [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            try:
                target_len = len(list(titles or []))
            except Exception:
                target_len = 0
            if len(settings) > target_len:
                settings = list(settings[:target_len])
            while len(settings) < target_len:
                settings.append({})
            try:
                self.node.params['成员设置'] = settings
            except Exception:
                pass
            return settings

        def _resolve_index(titles):
            idx = getattr(self, '_index', None)
            try:
                if isinstance(idx, int) and 1 <= idx <= len(titles):
                    return int(idx) - 1
            except Exception:
                pass
            t = self._text.text()
            for i, x in enumerate(list(titles)):
                if str(x) == str(t) or lspec(str(x)) == str(t):
                    return int(i)
            return -1

        def do_remove():
            t = self._text.text()
            titles = list(self.node.params.get('成员', []))
            settings = _ensure_member_settings(titles)
            removed = False
            removed_idx = -1
            removed_spec = ""
            removed_display = ""
            try:
                idx = getattr(self, '_index', None)
                if isinstance(idx, int) and 1 <= idx <= len(titles):
                    try:
                        removed_idx = int(idx) - 1
                        removed_spec = str(titles[removed_idx] or "").strip()
                        titles.pop(removed_idx)
                        removed = True
                    except Exception:
                        pass
                if not removed:
                    for i, x in enumerate(list(titles)):
                        if str(x) == str(t) or lspec(str(x)) == str(t):
                            try:
                                removed_idx = int(i)
                                removed_spec = str(titles[i] or "").strip()
                                titles.pop(i)
                                removed = True
                            except Exception:
                                pass
                            break
            except Exception:
                pass

            if removed and removed_idx >= 0:

                try:
                    displays = list(self.node.params.get('成员显示', []) or [])
                    if 0 <= removed_idx < len(displays):
                        removed_display = str(displays[removed_idx] or "").strip()
                except Exception:
                    removed_display = ""
                saved_ids = list(self.node.params.get('成员ID', []))
                if removed_idx < len(saved_ids):
                    removed_id = saved_ids.pop(removed_idx)
                    self.node.params['成员ID'] = saved_ids

                    try:
                        sc = self.node.scene()
                        if sc and removed_id and hasattr(sc, 'used_card_ids'):
                            sc.used_card_ids.discard(removed_id)
                    except Exception:
                        pass


                    if removed_spec in {'图片', '录制'}:
                        try:
                            sc = self.node.scene()
                            if sc is not None and hasattr(sc, 'mark_member_pending_deletion'):
                                sc.mark_member_pending_deletion(
                                    removed_id,
                                    removed_display or removed_spec,
                                    workflow_name=getattr(self.node, 'workflow_name', None),
                                )
                        except Exception:
                            pass
            if removed and isinstance(settings, list) and removed_idx >= 0:
                try:
                    if removed_idx < len(settings):
                        settings.pop(removed_idx)
                except Exception:
                    pass

                try:
                    annos = list(self.node.params.get('成员批注', []) or [])
                    if removed_idx < len(annos):
                        annos.pop(removed_idx)
                        self.node.params['成员批注'] = annos
                except Exception:
                    pass

                try:
                    displays = list(self.node.params.get('成员显示', []) or [])
                    if not isinstance(displays, list):
                        displays = []
                    if 0 <= removed_idx < len(displays):
                        displays.pop(removed_idx)
                    self.node.params['成员显示'] = displays
                except Exception:
                    pass
            if len(titles) == 0:
                sc = self.node.scene()
                try:
                    for _, p in self.node.inputs:
                        for e in list(p.edges):
                            sc.delete_edge(e)
                    for _, p in self.node.outputs:
                        for e in list(p.edges):
                            sc.delete_edge(e)
                except Exception:
                    pass
                try:
                    sc.removeItem(self.node)
                    sc.nodes.pop(self.node.node_id, None)
                except Exception:
                    pass
                try:
                    sc.recompute_branch_codes()
                except Exception:
                    pass
                return
            self.node.params['成员'] = titles
            try:
                self.node.params['成员设置'] = settings
            except Exception:
                pass
            self.node.set_composition_titles(titles)
            try:
                self.node.update()
            except Exception:
                pass

        def do_cfg():
            if vw is None:
                return
            titles = list(self.node.params.get('成员', []))
            settings = _ensure_member_settings(titles)
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                return
            if idx0 >= len(settings):
                settings = _ensure_member_settings(titles)
            try:
                entry = settings[idx0]
            except Exception:
                entry = {}
                try:
                    settings[idx0] = entry
                except Exception:
                    pass
            if not isinstance(entry, dict):
                entry = {}
                try:
                    settings[idx0] = entry
                except Exception:
                    pass
            try:
                self.node.params['成员设置'] = settings
            except Exception:
                pass
            name = str(titles[idx0])
            saved_ids = list(self.node.params.get('成员ID', []) or [])
            member_card_id = ""
            try:
                if 0 <= idx0 < len(saved_ids):
                    member_card_id = str(saved_ids[idx0] or "").strip()
            except Exception:
                member_card_id = ""


            member_display = ""
            try:
                displays = list(self.node.params.get('成员显示', []) or [])
                if 0 <= idx0 < len(displays):
                    member_display = str(displays[idx0] or "").strip()
            except Exception:
                member_display = ""

            class _MemberProxy:
                def __init__(self, comp_node, member_params, member_card_id, member_title, member_display=""):
                    self._comp_node = comp_node
                    self.params = member_params
                    self.workflow_name = getattr(comp_node, 'workflow_name', None)
                    self.card_id = member_card_id
                    self._display_name = str(member_display or "").strip() or str(member_title or "").strip()
                    try:
                        self.spec = NODE_SPECS.get(str(member_title or "").strip())
                    except Exception:
                        self.spec = None
                def update(self):
                    try:
                        self._comp_node.update()
                    except Exception:
                        pass

            proxy = _MemberProxy(self.node, entry, member_card_id, name, member_display)
            try:
                if name == '颜色':
                    from mainapp.zujian.color_recognition import show_color_recognition_editor
                    QTimer.singleShot(0, lambda: show_color_recognition_editor(vw, proxy))
                elif name == '图片':
                    from mainapp.zujian.image_recognition import show_image_recognition_editor
                    QTimer.singleShot(0, lambda: show_image_recognition_editor(vw, proxy))
                elif name == 'OCR':
                    from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
                    QTimer.singleShot(0, lambda: show_ocr_recognition_editor(vw, proxy))
                elif name == '变化':
                    from mainapp.zujian.change_recognition import show_change_recognition_editor
                    QTimer.singleShot(0, lambda: show_change_recognition_editor(vw, proxy))
                elif name == '键盘':
                    from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
                    QTimer.singleShot(0, lambda: show_keyboard_actions_editor(vw, proxy))
                elif name == '鼠标':
                    from mainapp.zujian.mouse_actions import show_mouse_actions_editor
                    QTimer.singleShot(0, lambda: show_mouse_actions_editor(vw, proxy))
                elif name == '延迟':
                    from mainapp.zujian.delay_interval import show_delay_interval_editor
                    QTimer.singleShot(0, lambda: show_delay_interval_editor(vw, proxy))
                elif name == '系统':
                    from mainapp.zujian.system_actions import show_system_actions_editor
                    QTimer.singleShot(0, lambda: show_system_actions_editor(vw, proxy))
            except Exception:
                pass

        def do_move(delta: int):
            titles = list(self.node.params.get('成员', []))
            if len(titles) <= 1:
                return
            settings = _ensure_member_settings(titles)
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                return
            j = int(idx0) + int(delta)
            if j < 0 or j >= len(titles):
                return
            try:
                titles[idx0], titles[j] = titles[j], titles[idx0]
            except Exception:
                return
            try:
                if isinstance(settings, list) and idx0 < len(settings) and j < len(settings):
                    settings[idx0], settings[j] = settings[j], settings[idx0]
            except Exception:
                pass
            try:
                displays = list(self.node.params.get('成员显示', []) or [])
            except Exception:
                displays = []
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles):
                displays.append("")
            try:
                displays[idx0], displays[j] = displays[j], displays[idx0]
            except Exception:
                pass

            try:
                saved_ids = list(self.node.params.get('成员ID', []) or [])
                while len(saved_ids) < len(titles):
                    saved_ids.append("")
                saved_ids[idx0], saved_ids[j] = saved_ids[j], saved_ids[idx0]
                self.node.params['成员ID'] = saved_ids[: len(titles)]
            except Exception:
                pass
            try:
                self.node.params['成员'] = titles
            except Exception:
                pass
            try:
                self.node.params['成员设置'] = settings
            except Exception:
                pass
            try:
                self.node.params['成员显示'] = displays
            except Exception:
                pass
            try:
                self.node.set_composition_titles(titles)
            except Exception:
                pass
            try:
                self.node.update()
            except Exception:
                pass
            try:
                sc = self.node.scene()
                if sc is not None and hasattr(sc, 'recompute_branch_codes'):
                    sc.recompute_branch_codes()
            except Exception:
                pass

        def do_release():
            orig = list(self.node.params.get('成员', []))
            if len(orig) == 2 and hasattr(s, 'split_composite_two'):
                s.split_composite_two(self.node)
                return
            titles = list(self.node.params.get('成员', []))
            settings = _ensure_member_settings(titles)
            idx0 = _resolve_index(titles)
            member_params = {}

            saved_ids = list(self.node.params.get('成员ID', []))
            released_id = str(saved_ids[idx0]) if 0 <= idx0 < len(saved_ids) and saved_ids[idx0] else ""
            try:
                if 0 <= idx0 < len(settings) and isinstance(settings[idx0], dict):
                    member_params = dict(settings[idx0])
            except Exception:
                member_params = {}
            t = titles[idx0] if 0 <= idx0 < len(titles) else self._text.text()

            released_display = ""
            try:
                displays = list(self.node.params.get('成员显示', []) or [])
                if 0 <= idx0 < len(displays):
                    released_display = str(displays[idx0] or "").strip()
            except Exception:
                released_display = ""

            member_annotation = ""
            try:
                annos = list(self.node.params.get('成员批注', []) or [])
                if 0 <= idx0 < len(annos):
                    member_annotation = str(annos[idx0] or "").strip()
            except Exception:
                pass
            do_remove()
            try:
                vw = s.views()[0] if hasattr(s, 'views') and len(s.views()) > 0 else None
                if vw is not None and hasattr(vw, 'suggest_center_position'):
                    pos = vw.suggest_center_position()
                else:
                    pos = self.node.pos() + QPointF(24, 24)
                n = s.add_node(
                    t, pos, getattr(self.node, 'workflow_name', None),
                    initial_params=member_params, card_id=released_id or None,
                    display_name=released_display or None,
                )

                if n and member_annotation:
                    n._annotation = member_annotation
                try:
                    if n is not None:
                        n.update()
                except Exception:
                    pass
                try:
                    s.recompute_branch_codes()
                except Exception:
                    pass
            except Exception:
                pass
        def do_rename_member():
            
            titles = list(self.node.params.get('成员', []))
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                return
            spec_name = str(titles[idx0] or "")
            try:
                displays = list(self.node.params.get('成员显示', []) or [])
            except Exception:
                displays = []
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles):
                displays.append("")
            old_display = str(displays[idx0] or "").strip() or spec_name
            from mainapp.zujian.dialog_behavior import ask_rename
            val, ok = ask_rename(
                vw,
                L('cm_rename_member'),
                L('cm_rename_member_label').format(spec=lspec(spec_name)),
                text=old_display,
            )
            if not ok:
                return
            new_text = str(val or "").strip()
            if not new_text or new_text == spec_name:

                displays[idx0] = ""
            else:
                displays[idx0] = new_text
            try:
                self.node.params['成员显示'] = displays
            except Exception:
                pass

            if spec_name == '图片':
                try:
                    saved_ids = list(self.node.params.get('成员ID', []) or [])
                    member_cid = ""
                    if 0 <= idx0 < len(saved_ids):
                        member_cid = str(saved_ids[idx0] or "").strip()
                    if member_cid:
                        from mainapp.zujian.image_recognition import (
                            card_folder_name,
                            rename_card_image_storage,
                            card_root_dir_for_folder,
                            relocate_image_list_saved_paths,
                        )

                        class _FakeMember:
                            pass

                        def _fake_node(disp):
                            f = _FakeMember()
                            f.workflow_name = getattr(self.node, 'workflow_name', None)
                            f.card_id = member_cid
                            f._display_name = str(disp or "").strip()
                            return f

                        new_display = str(displays[idx0] or "").strip() or spec_name
                        old_folder = card_folder_name(_fake_node(old_display))
                        new_folder = card_folder_name(_fake_node(new_display))
                        if old_folder and new_folder and old_folder != new_folder:
                            moved = rename_card_image_storage(_fake_node(new_display), old_folder)


                            try:
                                settings = list(self.node.params.get('成员设置', []) or [])
                                while len(settings) <= idx0:
                                    settings.append({})
                                entry = settings[idx0]
                                if isinstance(entry, dict):
                                    entry['图片存储子文件夹'] = new_folder
                                    if moved:
                                        wf = getattr(self.node, 'workflow_name', None)
                                        old_root = card_root_dir_for_folder(wf, old_folder)
                                        new_root = card_root_dir_for_folder(wf, new_folder)
                                        imgs = list(entry.get('图片列表', []) or [])
                                        entry['图片列表'] = relocate_image_list_saved_paths(imgs, old_root, new_root)
                                    self.node.params['成员设置'] = settings
                            except Exception:
                                pass
                except Exception:
                    pass
            self.node.set_composition_titles(titles)
            try:
                self.node.update()
            except Exception:
                pass
            s = self.node.scene()
            if s and hasattr(s, '_dirty_callback') and s._dirty_callback:
                s._dirty_callback()

        def do_annotate_member():
            
            dlg = AnnotationEditDialog(vw, text=str(getattr(self, '_annotation', "") or ""))
            if dlg.exec() == QDialog.Accepted:
                self._annotation = dlg.get_text().strip()

                try:
                    idx = getattr(self, '_index', None)
                    if isinstance(idx, int) and idx >= 1:
                        annos = list(self.node.params.get('成员批注', []) or [])
                        while len(annos) < idx:
                            annos.append("")
                        annos[idx - 1] = self._annotation
                        self.node.params['成员批注'] = annos
                except Exception:
                    pass
                s = self.node.scene() if self.node else None
                if s and hasattr(s, '_dirty_callback') and s._dirty_callback:
                    s._dirty_callback()

        a_del.triggered.connect(do_remove)
        a_cfg.triggered.connect(do_cfg)
        a_rename.triggered.connect(do_rename_member)
        a_anno.triggered.connect(do_annotate_member)
        a_up.triggered.connect(lambda: do_move(-1))
        a_down.triggered.connect(lambda: do_move(1))
        a_release.triggered.connect(do_release)

        def do_copy_member():
            
            try:
                locked = bool(getattr(s, 'engine_locked', False))
            except Exception:
                locked = False
            if locked:
                try:
                    if vw is not None and hasattr(vw, 'show_toast'):
                        vw.show_toast(L('cv_running_locked'), duration=1500)
                except Exception:
                    pass
                return
            titles = list(self.node.params.get('成员', []))
            idx0 = _resolve_index(titles)
            if idx0 < 0 or idx0 >= len(titles):
                try:
                    if vw is not None and hasattr(vw, 'show_toast'):
                        vw.show_toast(L('ui_copy_fail'), duration=1500)
                except Exception:
                    pass
                return
            try:
                ok = copy_member_to_clipboard(s, self.node, idx0)
            except Exception:
                ok = False
            try:
                if vw is not None and hasattr(vw, 'show_toast'):
                    vw.show_toast(L('ui_copied_member') if ok else L('ui_copy_fail'), duration=1500)
            except Exception:
                pass

        a_copy.triggered.connect(do_copy_member)
        m.exec(QCursor.pos())

        try:
            if hasattr(self.node, '_suppress_annotation'):
                self.node._suppress_annotation = False
        except Exception:
            pass

class InfoRowItem(QGraphicsItem):
    def __init__(self, node, value, w, h, param_key=None, options=None):
        super().__init__(node)
        self.node = node
        self._w = int(w)
        self._h = int(h)
        self._hover = False
        self._hover_arrow = None
        self._param_key = str(param_key) if param_key is not None else None
        self._options = list(options or []) if options else None
        self._value = "" if value is None else str(value)
        self._full_value = self._value


        self._text = QGraphicsSimpleTextItem(lv(self._value), self)
        ps = 10
        try:
            ps = int(node.title_item.font().pointSize())
            if ps <= 0:
                ps = 10
        except Exception:
            pass
        try:
            mf = QFont()
            mf.setFamily(_resolve_ui_font_family())
            mf.setPointSize(ps)
            mf.setBold(True)
            mf.setWeight(QFont.Bold)
            try:
                mf.setStyleStrategy(QFont.PreferMatch)
            except Exception:
                pass
        except Exception:
            mf = None
        if mf is not None:
            self._text.setFont(mf)
            try:
                self._text.update()
            except Exception:
                pass
        try:
            ct = current_theme()
            col = QColor(255, 255, 255) if ct.name == 'dark' else ct.text_color
            self._text.setBrush(QBrush(col))
        except Exception:
            pass
        self._reposition_text()
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        self.setFlag(QGraphicsItem.ItemIsMovable, False)

    def _reposition_text(self):
        try:
            arrow_pad = 18 if self._has_arrows() else 8
            max_w = max(0, int(self._w - arrow_pad * 2))
            try:
                fm = QFontMetrics(self._text.font())
                s = fm.elidedText(str(lv(self._full_value) or ""), Qt.ElideRight, max_w) if max_w > 0 else ""
            except Exception:
                s = str(lv(self._full_value) or "")
            try:
                if str(self._text.text() or "") != str(s or ""):
                    self._text.setText(str(s or ""))
            except Exception:
                pass
            br = self._text.boundingRect()
            cx = max(0, int((self._w - br.width()) * 0.5))
            cx = max(arrow_pad, min(int(self._w - br.width() - arrow_pad), cx))
            cy = max(0, int((self._h - br.height()) * 0.5))
            self._text.setPos(cx, cy)
        except Exception:
            pass

    def _has_arrows(self):
        try:
            return bool(self._options) and len(self._options) >= 2 and bool(self._param_key)
        except Exception:
            return False

    def boundingRect(self):
        return QRectF(0, 0, self._w, self._h)

    def paint(self, painter, option, widget):
        t = current_theme()
        r = self.boundingRect()
        try:
            col = QColor(255, 255, 255) if t.name == 'dark' else t.text_color
            self._text.setBrush(QBrush(col))
        except Exception:
            pass
        try:
            bg = QColor(t.node_bg)
            bg.setAlpha(255)
            if t.name == 'dark':
                bg = bg.darker(220 if self._hover else 140)
            else:
                bg = bg.darker(165 if self._hover else 102)
            bg.setAlpha(255)
        except Exception:
            bg = QColor(0, 0, 0, 255)
        painter.setBrush(QBrush(bg))
        if self._hover:
            painter.setPen(QPen(QColor(t.selection_border), 1))
        else:
            painter.setPen(QPen(QColor(t.node_border), 0))
        painter.drawRect(r.adjusted(0.5, 0.5, -0.5, -0.5))

        if not self._has_arrows():
            return
        if t.name == 'dark':
            arrow_col = QColor(245, 245, 245)
        else:
            arrow_col = QColor(t.text_color)
            try:
                arrow_col.setAlpha(140)
            except Exception:
                pass
        arrow_hover_col = QColor(t.selection_border)
        painter.save()
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
        except Exception:
            pass
        painter.setPen(Qt.NoPen)
        cy = float(self._h) * 0.5
        arrow_h = 5.5
        arrow_w = 8.0
        inset = 10.5

        left = QPainterPath()
        left.moveTo(inset + arrow_w, cy - arrow_h)
        left.lineTo(inset, cy)
        left.lineTo(inset + arrow_w, cy + arrow_h)
        left.closeSubpath()
        painter.setBrush(QBrush(arrow_hover_col if self._hover_arrow == 'left' else arrow_col))
        painter.drawPath(left)

        rx = float(self._w) - inset
        right = QPainterPath()
        right.moveTo(rx - arrow_w, cy - arrow_h)
        right.lineTo(rx, cy)
        right.lineTo(rx - arrow_w, cy + arrow_h)
        right.closeSubpath()
        painter.setBrush(QBrush(arrow_hover_col if self._hover_arrow == 'right' else arrow_col))
        painter.drawPath(right)
        painter.restore()

    def hoverEnterEvent(self, event):
        self._hover = True
        try:

            if hasattr(self.node, '_show_annotation_tooltip'):
                self.node._show_annotation_tooltip()
        except Exception:
            pass
        self.update()

    def hoverLeaveEvent(self, event):
        self._hover = False
        self._hover_arrow = None
        self.update()

    def hoverMoveEvent(self, event):
        if not self._has_arrows():
            return
        try:
            x = float(event.pos().x())
        except Exception:
            x = -1
        ha = None
        if x <= 20:
            ha = 'left'
        elif x >= (self._w - 20):
            ha = 'right'
        if ha != self._hover_arrow:
            self._hover_arrow = ha
            self.update()

    def mousePressEvent(self, event):
        if not self._has_arrows():
            event.ignore()
            return
        try:
            x = float(event.pos().x())
        except Exception:
            x = -1
        step = 0
        if x <= 20:
            step = -1
        elif x >= (self._w - 20):
            step = 1
        if step == 0:
            event.ignore()
            return
        if str(self._param_key or "") == '反向判断':
            try:
                cur = '反' if bool((getattr(self.node, 'params', {}) or {}).get('反向判断', False)) else '正'
            except Exception:
                cur = '正'
        else:
            try:
                cur = str((getattr(self.node, 'params', {}) or {}).get(self._param_key, "") or "")
            except Exception:
                cur = ""
        opts = list(self._options or [])
        if not opts:
            return
        try:
            idx = opts.index(cur)
        except Exception:
            idx = 0
        idx = (idx + step) % len(opts)
        try:
            v = str(opts[idx])
            try:
                if v == '后台模式' and str(self._param_key or "") in {'输入模式', '识别模式', '识图模式'}:
                    name = ""
                    try:
                        name = str(getattr(self.node, 'workflow_name', None) or "").strip()
                    except Exception:
                        name = ""
                    if not name:
                        try:
                            sc = self.node.scene()
                            name = str(getattr(sc, 'active_workflow_name', None) or "").strip() if sc is not None else ""
                        except Exception:
                            name = ""
                    try:
                        from mainapp.zujian.window_target_store import load_window_bindings
                        if not load_window_bindings():
                            try:
                                QMessageBox.warning(None, L('msg_tip'), L('cv_bind_target_tip'))
                            except Exception:
                                pass
                            event.accept()
                            return
                    except Exception:
                        pass
            except Exception:
                pass
            if str(self._param_key or "") == '反向判断':
                self.node.params['反向判断'] = (v == '反')
            else:
                self.node.params[self._param_key] = v
            try:
                if str(getattr(getattr(self.node, 'spec', None), 'name', "") or "") == '延迟' and str(self._param_key or "") == '延迟模式':
                    if v == '固定延迟':
                        self.node.params.pop('抖动最小值', None)
                        self.node.params.pop('抖动最大值', None)
                    else:
                        self.node.params.pop('时长', None)
            except Exception:
                pass
            try:
                if str(getattr(getattr(self.node, 'spec', None), 'name', "") or "") == 'OCR' and str(self._param_key or "") == '操作模式':
                    if v in {'提取文字', '提取文本'}:
                        self.node.params.pop('识别文本', None)
            except Exception:
                pass
        except Exception:
            pass

        try:
            sc = self.node.scene()
            if sc is not None and hasattr(sc, '_dirty_callback') and sc._dirty_callback:
                sc._dirty_callback()
        except Exception:
            pass
        try:
            self.node.update()
        except Exception:
            pass
        event.accept()

class AnnotationPopup:
    
    def __init__(self, text: str, global_pos):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._container.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._container.setAttribute(Qt.WA_NoMousePropagation, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)
        self._label.setWordWrap(False)
        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._label.setStyleSheet(
            'QLabel {  background: rgba(255, 248, 220, 235);  color: #5D4037;  padding: 8px 14px;  border-radius: 8px;  border: 1px solid #E8D5A3;  font-size: 10pt;}'
        )
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)

        fm = QFontMetrics(self._label.font())
        lines = text.split('\n')
        max_w = 0
        for line in lines:
            w = int(fm.boundingRect(line).width())
            if w > max_w:
                max_w = w
        label_w = max_w + 28 + 2 + 6
        self._label.setFixedWidth(label_w)

        self._container.adjustSize()
        self._container.move(QPoint(global_pos.x() - 12, global_pos.y() - 12))
        self._container.show()

    def update_position(self, global_pos):
        try:
            self._container.move(QPoint(global_pos.x() - 12, global_pos.y() - 12))
        except Exception:
            pass

    def destroy(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass


class NodeItem(QGraphicsItem):
    CONTENT_TOP_GAP = 16
    PORTS_TOP_GAP = 22
    BOTTOM_PADDING = 10
    DEFAULT_WIDTH = 155
    RECOGNITION_WIDTH = 235
    NARROW_WIDTH = 158
    ACTION_WIDTH = 200
    COMPACT_ACTION_WIDTH = 176
    WIDE_NODE_NAMES = {'组合', '顺序'}
    NARROW_NODE_NAMES = {'启停', '延迟', '中转'}
    ACTION_NODE_NAMES = {'图片', 'OCR', '颜色', '变化', '键盘', '鼠标', '系统', '录制'}
    COMPACT_ACTION_NODE_NAMES = {'OCR', '键盘', '鼠标'}

    def __init__(self, node_id, spec):
        super().__init__()
        self.node_id = node_id
        self.spec = spec
        self.width = int(self.DEFAULT_WIDTH)
        try:
            nm = getattr(spec, 'name', None)
            if nm in self.COMPACT_ACTION_NODE_NAMES:
                self.width = int(self.COMPACT_ACTION_WIDTH)
            elif nm in self.NARROW_NODE_NAMES:
                self.width = int(self.NARROW_WIDTH)
            elif nm in self.ACTION_NODE_NAMES:
                self.width = int(self.ACTION_WIDTH)
            elif nm in self.WIDE_NODE_NAMES:
                self.width = int(self.RECOGNITION_WIDTH)
        except Exception:
            pass
        self.header_height = 20
        self.margin = 6
        self.port_spacing = 16
        self.params = dict(spec.params)
        self.inputs = []
        self.outputs = []
        self.workflow_name = None
        self.card_id = None
        self._display_name = spec.name
        self._annotation = ""
        self._anno_popup = None
        self._last_hover_global = None
        self._suppress_annotation = False
        self.hovered = False
        self.hover_phase = 0.0
        self.pulse_active = False
        self.branch_id = 0
        self.sub_branch_id = 0
        self.third_branch_id = 0
        self.fourth_branch_id = 0
        self.order_index = 0
        try:
            _title_font = QFont(_resolve_ui_font_family())
            _title_font.setPointSize(10)
            _title_font.setBold(True)
            try:
                _title_font.setWeight(QFont.Bold)
            except Exception:
                pass
            try:
                _title_font.setStyleStrategy(QFont.PreferMatch)
            except Exception:
                pass
        except Exception:
            _title_font = None
        self.title_item = QGraphicsSimpleTextItem(self.effective_title(), self)
        if _title_font is not None:
            try:
                self.title_item.setFont(_title_font)
                self.title_item.update()
            except Exception:
                pass
        try:
            br = self.title_item.boundingRect()
            header_h = float(self.margin + self.header_height)

            title_y = 1.5 + (header_h - float(br.height())) * 0.5
            self.title_item.setPos(self.margin + 24, title_y)
        except Exception:
            self.title_item.setPos(self.margin + 6, self.margin + 4)
        try:
            self.title_item.setAcceptedMouseButtons(Qt.NoButton)
            self.title_item.setFlag(QGraphicsItem.ItemIsSelectable, False)
            self.title_item.setFlag(QGraphicsItem.ItemIsMovable, False)
            self.title_item.setZValue(-0.5)
        except Exception:
            pass
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges)
        self.setZValue(0)
        self.setAcceptHoverEvents(True)
        self.setCacheMode(QGraphicsItem.DeviceCoordinateCache)
        self._custom_drag = True
        try:
            self.setHandlesChildEvents(False)
        except Exception:
            pass
        self._comp_height = 0
        self._controls_h = 8
        self._dec_true_label = None
        self._dec_false_label = None
        self._dec_true_proxy = None
        self._dec_false_proxy = None
        self._dec_true_combo = None
        self._dec_false_combo = None
        self._dec_true_arrow = None
        self._dec_false_arrow = None
        self._drag_start_scene_pos = None
        self._drag_start_item_pos = None
        try:
            self.setFlag(QGraphicsItem.ItemIsMovable, False)
        except Exception:
            pass
        self.composition_rows = []
        self.info_rows = []
        self._info_height = 0
        self._last_info_hash = 0
        self._port_label_items = []
        self.build_ports()
        self._shadow = None
        try:
            self.update_shadow_effect()
        except Exception:
            pass
        try:
            if self.spec.name in {'组合', '顺序'}:
                self.set_composition_titles(self.params.get('成员', []))
        except Exception:
            pass



        self._low_detail = False
        try:
            self._refresh_info_rows()
        except Exception:
            pass
        self._menu_hover_highlight = False

        self._drag_drop_highlight = False



        self._runtime_highlight = False
        self._runtime_active_count = 0


        self.perimeter_particles: list[dict] = []


    def _ports_start_y(self):
        return float(self.margin + self.header_height + self.PORTS_TOP_GAP)

    def effective_title(self):
        try:
            spec_name = str(getattr(getattr(self, 'spec', None), 'name', "") or "").strip()
        except Exception:
            spec_name = ""
        try:
            disp = str(getattr(self, '_display_name', "") or "").strip()
        except Exception:
            disp = ""

        return lspec_disp(spec_name, disp)

    def _ports_height(self):
        max_ports = max(len(self.inputs), len(self.outputs))
        if max_ports <= 0:
            return 0.0
        return float((max_ports - 1) * self.port_spacing + 8)

    def _content_start_y(self):
        return self._ports_start_y() + self._ports_height() + float(self.CONTENT_TOP_GAP)

    def contextMenuEvent(self, event):

        try:
            if getattr(self.scene(), 'engine_locked', False):
                try:
                    event.accept()
                except Exception:
                    pass
                try:
                    if hasattr(self.scene(), 'views'):
                        v = self.scene().views()[0] if self.scene().views() else None
                        if v is not None and hasattr(v, 'show_toast'):
                            v.show_toast(L('cv_running_locked'), duration=1500)
                except Exception:
                    pass
                return
        except Exception:
            pass
        self._suppress_annotation = True
        self._destroy_anno_popup()
        s = self.scene()
        if s is None:
            return
        try:
            for it in list(s.selectedItems()):
                it.setSelected(False)
        except Exception:
            pass
        try:
            self.setSelected(True)
        except Exception:
            pass
        vw = s.views()[0] if hasattr(s, 'views') and len(s.views()) > 0 else None
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        a_edit = QAction(L('ui_edit_card'), m)
        a_rename = QAction(L('ui_rename'), m)
        a_anno = QAction(L('ui_annotation'), m)
        a_uncombine = QAction(L('ui_uncombine'), m)
        a_del = QAction(L('ui_del_card'), m)
        m.addAction(a_edit)



        _loop_port = None
        try:
            for _, _p in list(getattr(self, 'inputs', []) or []):
                if str(getattr(_p, 'name', "") or "") != '循环':
                    continue
                _loop_port = _p
                break
        except Exception:
            _loop_port = None
        if _loop_port is not None:
            _s = s
            _n = self
            a_loop = QAction(L('loop_title'), m)
            a_loop.triggered.connect(
                lambda *_: QTimer.singleShot(
                    0, lambda: _s._open_loop_settings(None, is_new=False, node=_n)))
            m.insertAction(a_rename, a_loop)

        a_load_action = None
        try:
            if str(getattr(self.spec, 'name', "") or "") == '录制':
                a_load_action = QAction(L('ui_load_action'), m)
                def _do_load_action():
                    try:
                        from mainapp.zujian.script_recording import load_draft_into_node
                    except Exception:
                        return
                    try:
                        host = vw.window() if vw is not None else None
                    except Exception:
                        host = None
                    try:


                        QTimer.singleShot(0, lambda: load_draft_into_node(self, host, parent=vw))
                    except Exception:
                        pass
                a_load_action.triggered.connect(_do_load_action)
                m.addAction(a_load_action)
        except Exception:
            pass
        m.addAction(a_rename)
        m.addAction(a_anno)
        try:
            if str(getattr(self.spec, 'name', "") or "") in {'顺序', '组合'}:
                m.addAction(a_uncombine)
        except Exception:
            pass
        try:
            groups_map = getattr(s, 'groups', {}) or {}
            my_groups = [g for g in groups_map.values() if self.node_id in getattr(g, 'child_node_ids', set())]
            if my_groups:
                m.addSeparator()
                a_remove = QAction(L('ui_remove_from_group'), m)
                def _do_remove():


                    host = my_groups[0] if my_groups else None
                    for g in my_groups:
                        try:
                            if g is not None and getattr(g, 'is_collapsed', lambda: False)():
                                g.toggle_collapsed()
                        except Exception:
                            pass
                    target_x = None
                    target_y = None
                    if host is not None:
                        try:
                            gr_scene = host.mapRectToScene(host._rect)
                            cur = self.scenePos()
                            cur_w = 0.0
                            cur_h = 0.0
                            try:
                                br = self.sceneBoundingRect()
                                cur_w = float(br.width())
                                cur_h = float(br.height())
                            except Exception:
                                pass
                            margin = 10.0
                            target_x = cur.x()
                            if target_x + cur_w > gr_scene.right() - margin:
                                target_x = gr_scene.right() - cur_w - margin
                            if target_x < gr_scene.left() + margin:
                                target_x = gr_scene.left() + margin
                            target_y = gr_scene.bottom() + margin
                        except Exception:
                            target_x = target_y = None
                    for g in my_groups:
                        try:
                            g.remove_node(self.node_id)
                        except Exception:
                            pass

                    if target_x is not None and target_y is not None:
                        try:
                            self.setPos(QPointF(float(target_x), float(target_y)))
                        except Exception:
                            pass
                    if s and hasattr(s, '_dirty_callback') and s._dirty_callback:
                        try:
                            s._dirty_callback()
                        except Exception:
                            pass
                a_remove.triggered.connect(_do_remove)
                m.addAction(a_remove)
        except Exception:
            pass
        try:
            groups_map = getattr(s, 'groups', {}) or {}
            my_groups = [g for g in groups_map.values() if self.node_id in getattr(g, 'child_node_ids', set())]
            other_groups = [g for g in groups_map.values() if self.node_id not in getattr(g, 'child_node_ids', set())]
            if other_groups:
                m.addSeparator()
                add_menu = m.addMenu('📁 添加到组…')
                for g in other_groups:
                    a = QAction(f"📦 {getattr(g, 'name', '')} #{g.group_id}", add_menu)
                    a.triggered.connect(lambda checked, gid=g.group_id: s.add_node_to_group(self.node_id, gid))
                    add_menu.addAction(a)
        except Exception:
            pass

        a_copy = QAction(L('ui_copy'), m)
        a_copy.setShortcut(_xcf31('热键复制', 'Ctrl+C'))

        def do_copy():
            try:
                locked = bool(getattr(s, 'engine_locked', False))
            except Exception:
                locked = False
            if locked:
                try:
                    if vw is not None and hasattr(vw, 'show_toast'):
                        vw.show_toast(L('cv_running_locked'), duration=1500)
                except Exception:
                    pass
                return
            selected = []
            try:
                for it in list(s.selectedItems() or []):
                    if hasattr(it, 'node_id') and hasattr(it, 'spec') and hasattr(it, 'params'):
                        selected.append(it)
            except Exception:
                selected = []
            if self not in selected:
                selected = [self]
            n = copy_nodes_to_clipboard(s, selected)
            try:
                if vw is not None and hasattr(vw, 'show_toast'):
                    vw.show_toast(L('cv_copied').format(count=n), duration=1500)
            except Exception:
                pass

        a_copy.triggered.connect(do_copy)
        m.addAction(a_copy)
        m.addAction(a_del)

        def do_edit():
            self.open_editor(vw)

        def do_delete():
            try:
                for it in list(s.selectedItems()):
                    it.setSelected(False)
            except Exception:
                pass
            try:
                self.setSelected(True)
            except Exception:
                pass
            try:
                if hasattr(s, 'remove_selected'):
                    s.remove_selected()
            except Exception:
                pass
            try:
                if hasattr(s, 'recompute_branch_codes'):
                    s.recompute_branch_codes()
            except Exception:
                pass

        def do_uncombine():
            try:
                name = str(getattr(self.spec, 'name', "") or "")
            except Exception:
                name = ""
            if name not in {'顺序', '组合'}:
                return
            try:
                params = getattr(self, 'params', {}) or {}
            except Exception:
                params = {}
            titles = params.get('成员', [])
            if not isinstance(titles, list):
                titles = []
            try:
                settings = params.get('成员设置', [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            while len(settings) < len(titles):
                settings.append({})
            if len(settings) > len(titles):
                settings = list(settings[: len(titles)])
            if not titles:
                return
            try:
                for _, p in list(getattr(self, 'inputs', []) or []):
                    for e in list(getattr(p, 'edges', []) or []):
                        s.delete_edge(e)
                for _, p in list(getattr(self, 'outputs', []) or []):
                    for e in list(getattr(p, 'edges', []) or []):
                        s.delete_edge(e)
            except Exception:
                pass
            pos = self.pos()
            wf = getattr(self, 'workflow_name', None)
            try:
                s.removeItem(self)
                s.nodes.pop(self.node_id, None)
            except Exception:
                pass
            n = len(titles)
            spacing = 70.0
            start_x = float(pos.x()) - (float(n - 1) * spacing * 0.5)
            saved_ids = list(params.get('成员ID', []))
            saved_displays = list(params.get('成员显示', []) or [])
            for i, t in enumerate(list(titles)):
                try:
                    mp = settings[i] if (i < len(settings) and isinstance(settings[i], dict)) else {}
                except Exception:
                    mp = {}
                try:
                    p = QPointF(start_x + float(i) * spacing, float(pos.y()))
                except Exception:
                    p = QPointF(float(pos.x()), float(pos.y()))
                nn = None
                try:
                    cid = str(saved_ids[i] or "").strip() if i < len(saved_ids) else ""
                    dn = str(saved_displays[i] or "").strip() if i < len(saved_displays) else ""
                    nn = s.add_node(
                        str(t), p, wf, initial_params=mp,
                        card_id=cid or None, display_name=dn or None,
                    )
                except Exception:
                    nn = None
                if nn is None:
                    continue
                if isinstance(mp, dict) and mp:
                    try:
                        nn.params.update(dict(mp))
                    except Exception:
                        pass

                try:
                    member_annos = list(params.get('成员批注', []) or [])
                    if i < len(member_annos) and member_annos[i]:
                        nn._annotation = str(member_annos[i] or "").strip()
                except Exception:
                    pass
                try:
                    nn.update()
                except Exception:
                    pass
            try:
                if hasattr(s, 'recompute_branch_codes'):
                    s.recompute_branch_codes()
            except Exception:
                pass

        def do_annotate():
            dlg = AnnotationEditDialog(vw, text=str(getattr(self, '_annotation', "") or ""))
            if dlg.exec() == QDialog.Accepted:
                self._annotation = dlg.get_text().strip()
                s = self.scene()
                if s and hasattr(s, '_dirty_callback') and s._dirty_callback:
                    s._dirty_callback()

        def do_rename():
            try:
                old = str(getattr(self, '_display_name', "") or "")
            except Exception:
                old = ""
            from mainapp.zujian.dialog_behavior import ask_rename
            val, ok = ask_rename(vw, L('dlg_rename_title'), L('dlg_rename_label'), text=old)
            if ok and str(val or "").strip():
                spec_name = ""
                try:
                    spec_name = str(getattr(getattr(self, 'spec', None), 'name', "") or "").strip()
                except Exception:
                    spec_name = ""
                old_folder_for_rename = ""
                if spec_name in {'图片', '录制', '变化'}:
                    # 老名字要取**磁盘上实际在用的那一份**: 文件夹名里的标题会随
                    # 界面语言变 (录制 / Record / 녹화), 拿当前语言算出来的名字去找
                    # 老目录会找不到人 —— 改名就等于没搬, 数据留在旧目录里。
                    try:
                        if spec_name == '录制':
                            from mainapp.zujian.draft_jslz import (
                                resolve_card_draft_folder_name,
                            )
                            old_folder_for_rename = resolve_card_draft_folder_name(self)
                        else:
                            from mainapp.zujian.image_recognition import (
                                card_image_base_dir,
                                resolve_card_folder_name,
                            )
                            _base = card_image_base_dir(self)
                            old_folder_for_rename = resolve_card_folder_name(_base, self)
                    except Exception:
                        old_folder_for_rename = ""
                self._display_name = str(val).strip()
                self.title_item.setText(self.effective_title())
                self.update()
                if spec_name in ('图片', '变化') and old_folder_for_rename:
                    try:
                        from mainapp.zujian.image_recognition import (
                            card_folder_name,
                            rename_card_image_storage,
                            card_root_dir_for_folder,
                            relocate_image_list_saved_paths,
                        )
                        new_folder = card_folder_name(self)
                        if new_folder and new_folder != old_folder_for_rename:
                            moved = rename_card_image_storage(self, old_folder_for_rename)
                            try:
                                if not isinstance(self.params, dict):
                                    self.params = {}
                                self.params['图片存储子文件夹'] = new_folder

                                if moved:
                                    wf = getattr(self, 'workflow_name', None)
                                    old_root = card_root_dir_for_folder(wf, old_folder_for_rename)
                                    new_root = card_root_dir_for_folder(wf, new_folder)
                                    imgs = list(self.params.get('图片列表', []) or [])
                                    self.params['图片列表'] = relocate_image_list_saved_paths(imgs, old_root, new_root)
                            except Exception:
                                pass
                    except Exception:
                        pass
                elif spec_name == '录制' and old_folder_for_rename:
                    try:
                        from mainapp.zujian.image_recognition import card_folder_name
                        from mainapp.zujian.draft_jslz import rename_card_draft_dir
                        new_folder = card_folder_name(self)
                        if new_folder and new_folder != old_folder_for_rename:

                            rename_card_draft_dir(self, old_folder_for_rename)
                    except Exception:
                        pass
                s = self.scene()
                if s and hasattr(s, '_dirty_callback') and s._dirty_callback:
                    s._dirty_callback()

        a_anno.triggered.connect(do_annotate)
        a_rename.triggered.connect(do_rename)
        a_edit.triggered.connect(do_edit)
        a_uncombine.triggered.connect(do_uncombine)
        a_del.triggered.connect(do_delete)
        m.exec(QCursor.pos())
        self._suppress_annotation = False
        try:
            event.accept()
        except Exception:
            pass

    def open_editor(self, host=None):
        



        vw = host
        if vw is None:
            try:
                s = self.scene()
                if s is not None and hasattr(s, 'views') and len(s.views()) > 0:
                    vw = s.views()[0]
            except Exception:
                vw = None
        if vw is None:
            return
        try:
            name = getattr(self.spec, 'name', "")
            if name == '颜色':
                from mainapp.zujian.color_recognition import show_color_recognition_editor
                QTimer.singleShot(0, lambda: show_color_recognition_editor(vw, self))
            elif name == '图片':
                from mainapp.zujian.image_recognition import show_image_recognition_editor
                QTimer.singleShot(0, lambda: show_image_recognition_editor(vw, self))
            elif name == 'OCR':
                from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
                QTimer.singleShot(0, lambda: show_ocr_recognition_editor(vw, self))
            elif name == '变化':
                from mainapp.zujian.change_recognition import show_change_recognition_editor
                QTimer.singleShot(0, lambda: show_change_recognition_editor(vw, self))
            elif name == '键盘':
                from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
                QTimer.singleShot(0, lambda: show_keyboard_actions_editor(vw, self))
            elif name == '延迟':
                from mainapp.zujian.delay_interval import show_delay_interval_editor
                QTimer.singleShot(0, lambda: show_delay_interval_editor(vw, self))
            elif name == '鼠标':
                from mainapp.zujian.mouse_actions import show_mouse_actions_editor
                QTimer.singleShot(0, lambda: show_mouse_actions_editor(vw, self))
            elif name == '中转':
                from mainapp.zujian.data_relay import show_data_relay_editor
                QTimer.singleShot(0, lambda: show_data_relay_editor(vw, self))
            elif name == '系统':
                from mainapp.zujian.system_actions import show_system_actions_editor
                QTimer.singleShot(0, lambda: show_system_actions_editor(vw, self))
            elif name == '录制':
                from mainapp.zujian.script_recording import show_script_recording_editor
                QTimer.singleShot(0, lambda: show_script_recording_editor(vw, self))
            elif name == '启停':
                from mainapp.zujian.start_stop_module import show_start_stop_module_editor
                QTimer.singleShot(0, lambda: show_start_stop_module_editor(vw, self))
            elif name in {'顺序', '组合'}:
                QTimer.singleShot(0, lambda: show_composite_node_editor(vw, self))
        except Exception:
            pass

    # ---- 「正则点击」: 勾上后「正则」支路已自动替用户点了, 显示成「出口」 ------
    # 端口名本身仍然是「正则」(引擎与连线都按它走), 这里只改**显示名**。
    _REGEX_CLICK_TYPES = ('图片', 'OCR')

    def _regex_click_on(self) -> bool:
        try:
            spec_name = str(getattr(getattr(self, 'spec', None), 'name', "") or "")
            if spec_name not in self._REGEX_CLICK_TYPES:
                return False
            return bool((getattr(self, 'params', {}) or {}).get('正则点击', False))
        except Exception:
            return False

    def output_port_display_name(self, name) -> str:
        try:
            if str(name or "") == '正则' and self._regex_click_on():
                from mainapp.zujian.lang_table import port_title
                return str(port_title('出口'))
        except Exception:
            pass
        try:
            return str(lport(str(name or "")))
        except Exception:
            return str(name or "")

    def refresh_output_port_labels(self) -> bool:
        """刷新输出端口显示名; 返回是否**真的变了** (变了才需要重画画布)。"""
        changed = False
        for name, p in list(getattr(self, 'outputs', []) or []):
            lab = getattr(p, 'label_item', None)
            if lab is None:
                continue
            try:
                want = self.output_port_display_name(name)
                if str(lab.text() or "") == want:
                    continue
                lab.setText(want)
                br = lab.boundingRect()
                lab.setPos(p.pos().x() - 10 - br.width(),
                           p.pos().y() - br.height() * 0.5)
                changed = True
            except Exception:
                pass
        return changed

    def build_ports(self):
        sc = None
        try:
            sc = self.scene()
        except Exception:
            sc = None
        old_ports = []
        try:
            old_ports.extend([p for _n, p in list(getattr(self, 'inputs', []) or [])])
            old_ports.extend([p for _n, p in list(getattr(self, 'outputs', []) or [])])
        except Exception:
            old_ports = []

        spec_name = str(getattr(self.spec, 'name', "") or "")
        is_composite = spec_name in {'组合', '顺序'}
        saved_edges = {}
        seen = set()
        for p in list(old_ports):
            if p is None or id(p) in seen:
                continue
            seen.add(id(p))
            if is_composite:

                for e in list(getattr(p, 'edges', []) or []):
                    key = (p.name, p.port_type)
                    if key not in saved_edges:
                        saved_edges[key] = []
                    if p.port_type == 'input':
                        saved_edges[key].append((e, e.start_port))
                    else:
                        saved_edges[key].append((e, e.end_port))

                    try:
                        p.edges.remove(e)
                    except Exception:
                        pass
            else:

                try:
                    if sc is not None and hasattr(sc, 'delete_edge'):
                        for e in list(getattr(p, 'edges', []) or []):
                            sc.delete_edge(e)
                except Exception:
                    pass
            try:
                if sc is not None:
                    sc.removeItem(p)
                else:
                    p.setParentItem(None)
            except Exception:
                try:
                    p.setParentItem(None)
                except Exception:
                    pass
        for it in list(getattr(self, '_port_label_items', []) or []):
            try:
                if sc is not None:
                    sc.removeItem(it)
                else:
                    it.setParentItem(None)
            except Exception:
                pass
        self._port_label_items = []
        y_base = self._ports_start_y()
        inset = int(self.margin + 8)
        x_in = inset
        x_out = int(self.width) - inset
        self.inputs = []
        self.outputs = []
        f = QFont()
        try:
            f.setFamily('SimSun')
        except Exception:
            pass
        f.setPointSize(9)
        in_names = list(getattr(self.spec, 'inputs', []) or [])
        out_names = list(getattr(self.spec, 'outputs', []) or [])
        try:
            spec_name = str(getattr(self.spec, 'name', "") or "")
            if spec_name in {'组合', '顺序'}:
                titles = list(self.params.get('成员', []) or [])
                allowed_dyn_in = {'参数'} if spec_name == '组合' else {'参数', '条件'}
                dyn_in = []
                for idx, title in enumerate(list(titles), start=1):
                    ms = NODE_SPECS.get(str(title or ""))
                    if ms is None:
                        continue
                    try:
                        for raw in list(getattr(ms, 'inputs', []) or []):
                            nm = str(raw or "").strip()
                            if not nm:
                                continue
                            if _xd787(nm) not in allowed_dyn_in:
                                continue
                            want = f"#{idx} {nm}"
                            if want in dyn_in:
                                k = 2
                                while f"#{idx} {nm}{k}" in dyn_in:
                                    k += 1
                                want = f"#{idx} {nm}{k}"
                            dyn_in.append(want)
                    except Exception:
                        pass
                if not dyn_in:



                    dyn_in = ['参数']
                if spec_name == '顺序':
                    dyn_data = [x for x in dyn_in if _xd787(x) == '参数']
                    dyn_cmd = [x for x in dyn_in if _xd787(x) == '条件']


                    in_names = ['入口', '条件'] + dyn_data + dyn_cmd + ['循环']
                else:
                    in_names = ['入口'] + dyn_in + ['循环']
                if spec_name == '组合':
                    dyn_out = []
                    for idx, title in enumerate(list(titles), start=1):
                        ms = NODE_SPECS.get(str(title or ""))
                        if ms is None:
                            continue
                        try:
                            for raw in list(getattr(ms, 'outputs', []) or []):
                                nm = str(raw or "").strip()
                                if not nm:
                                    continue
                                if _xd787(nm) != '参数':
                                    continue
                                want = f"#{idx} {nm}"
                                if want in dyn_out:
                                    k = 2
                                    while f"#{idx} {nm}{k}" in dyn_out:
                                        k += 1
                                    want = f"#{idx} {nm}{k}"
                                dyn_out.append(want)
                        except Exception:
                            pass
                    if not dyn_out:
                        dyn_out = ['参数']
                    out_names = ['正则', '负则'] + dyn_out + ['条件']
                else:
                    out_names = ['出口']
        except Exception:
            pass
        for i, n in enumerate(list(in_names or [])):
            p = PortItem(self, n, 'input')
            p.setParentItem(self)
            p.setPos(x_in, y_base + i * self.port_spacing)
            lab = QGraphicsSimpleTextItem(lport(str(n)), self)
            lab.setFont(f)
            try:
                lab.setAcceptedMouseButtons(Qt.NoButton)
                lab.setFlag(QGraphicsItem.ItemIsSelectable, False)
                lab.setFlag(QGraphicsItem.ItemIsMovable, False)
                lab.setZValue(-0.4)
                lab._port_label = True
            except Exception:
                pass
            try:
                br = lab.boundingRect()
                lab.setPos(p.pos().x() + 10, p.pos().y() - br.height() * 0.5)
            except Exception:
                pass
            try:
                p.label_item = lab
            except Exception:
                pass
            self._port_label_items.append(lab)
            self.inputs.append((n, p))
        for i, n in enumerate(list(out_names or [])):
            p = PortItem(self, n, 'output')
            p.setParentItem(self)
            p.setPos(x_out, y_base + i * self.port_spacing)
            lab = QGraphicsSimpleTextItem(self.output_port_display_name(n), self)
            lab.setFont(f)
            try:
                lab.setAcceptedMouseButtons(Qt.NoButton)
                lab.setFlag(QGraphicsItem.ItemIsSelectable, False)
                lab.setFlag(QGraphicsItem.ItemIsMovable, False)
                lab.setZValue(-0.4)
                lab._port_label = True
            except Exception:
                pass
            try:
                br = lab.boundingRect()
                lab.setPos(p.pos().x() - 10 - br.width(), p.pos().y() - br.height() * 0.5)
            except Exception:
                pass
            try:
                p.label_item = lab
            except Exception:
                pass
            self._port_label_items.append(lab)
            self.outputs.append((n, p))

        self.refresh_output_port_labels()

        if is_composite and saved_edges:
            for (pname, ptype), edges_info in saved_edges.items():
                ports_list = self.inputs if ptype == 'input' else self.outputs

                for name, new_port in ports_list:
                    if name == pname:
                        for e, other_port in edges_info:
                            if ptype == 'input':
                                e.end_port = new_port
                            else:
                                e.start_port = new_port
                            new_port.edges.append(e)

                            if sc and e not in sc.edges:
                                sc.edges.append(e)
                                sc.addItem(e)
                            try:
                                e.update_path()
                            except Exception:
                                pass
                            try:
                                new_port.recalc_return_connection()
                                new_port.recalc_connection_state()
                            except Exception:
                                pass
                            try:
                                if other_port and hasattr(other_port, 'recalc_return_connection'):
                                    other_port.recalc_return_connection()
                                if other_port and hasattr(other_port, 'recalc_connection_state'):
                                    other_port.recalc_connection_state()
                            except Exception:
                                pass
                            if sc and hasattr(sc, '_dirty_callback') and sc._dirty_callback:
                                sc._dirty_callback()
                        break
                else:

                    for e, _ in edges_info:
                        if sc and hasattr(sc, 'delete_edge'):
                            try:
                                sc.delete_edge(e)
                            except Exception:
                                pass
        try:
            self.update_decision_controls()
        except Exception:
            pass
        try:
            self.refresh_loop_param_label()
        except Exception:
            pass

    def refresh_loop_param_label(self):
        





        try:
            old = getattr(self, '_loop_param_item', None)
            self._loop_param_item = None
            if old is not None:
                try:
                    sc = self.scene()
                    if sc is not None:
                        sc.removeItem(old)
                    else:
                        old.setParentItem(None)
                except Exception:
                    try:
                        old.setParentItem(None)
                    except Exception:
                        pass
                try:
                    if old in self._port_label_items:
                        self._port_label_items.remove(old)
                except Exception:
                    pass
            lab = None
            loop_edges = []
            for nm, p in list(getattr(self, 'inputs', []) or []):
                try:
                    nm_s = str(nm or "")
                    if nm_s == '循环' or _xd787(nm_s) == '循环':
                        lab = getattr(p, 'label_item', None)
                        for _e in list(getattr(p, 'edges', []) or []):
                            loop_edges.append(_e)
                        break
                except Exception:
                    continue
            if lab is None:
                return

            def _cfg_text(cfg):
                try:
                    mode = str(cfg.get('方式') or "")
                    value = int(float(cfg.get('值') or 0))
                except (TypeError, ValueError):
                    return ""
                if mode not in ('次数', '时长') or value <= 0:
                    return ""
                text = f"{value}次" if mode == '次数' else f"{value}秒"
                try:
                    _term = dict(cfg.get('终止') or {})
                    if _term.get('启用') and _term.get('名称'):
                        text += '·止'
                except Exception:
                    pass
                return text

            texts = []
            for cfg in [dict((self.params or {}).get('循环设置') or {})] + \
                    [dict((getattr(_e, 'params', None) or {}).get('循环设置') or {})
                     for _e in loop_edges]:
                t = _cfg_text(cfg)
                if t and t not in texts:
                    texts.append(t)
            if not texts:
                return
            text = '/'.join(texts)
            item = QGraphicsSimpleTextItem(text, self)
            try:
                f = QFont()
                try:
                    f.setFamily('SimSun')
                except Exception:
                    pass
                f.setPointSize(7)
                item.setFont(f)
            except Exception:
                pass
            try:
                item.setBrush(QBrush(QColor(140, 140, 140)))
            except Exception:
                pass
            try:
                item.setAcceptedMouseButtons(Qt.NoButton)
                item.setFlag(QGraphicsItem.ItemIsSelectable, False)
                item.setFlag(QGraphicsItem.ItemIsMovable, False)
                item.setZValue(-0.4)
            except Exception:
                pass
            try:
                lbr = lab.boundingRect()
                ibr = item.boundingRect()
                item.setPos(lab.pos().x() + lbr.width() + 3,
                            lab.pos().y() + (lbr.height() - ibr.height()) * 0.5)
            except Exception:
                pass
            self._loop_param_item = item
            try:
                self._port_label_items.append(item)
            except Exception:
                pass
        except Exception:
            pass

    def set_composition_titles(self, titles):
        try:
            settings = self.params.get('成员设置', [])
        except Exception:
            settings = []
        if not isinstance(settings, list):
            settings = []
        try:
            target_len = len(list(titles or []))
        except Exception:
            target_len = 0
        if len(settings) > target_len:
            settings = list(settings[:target_len])
        while len(settings) < target_len:
            settings.append({})
        try:
            self.params['成员设置'] = settings
        except Exception:
            pass
        try:
            self.params['成员'] = list(titles or [])
        except Exception:
            pass

        try:
            displays = self.params.get('成员显示', [])
        except Exception:
            displays = []
        if not isinstance(displays, list):
            displays = []
        if len(displays) > target_len:
            displays = list(displays[:target_len])
        while len(displays) < target_len:
            displays.append("")
        try:
            self.params['成员显示'] = displays
        except Exception:
            pass
        try:
            self.build_ports()
        except Exception:
            pass
        for it in list(self.composition_rows):
            try:
                sc = self.scene()
                if sc is not None:
                    sc.removeItem(it)
                else:
                    it.setParentItem(None)
            except Exception:
                pass
        self.composition_rows = []
        x = self.margin + 4
        row_gap = 8
        y = self._content_start_y()
        row_h = 26
        avail_w = max(0, int(self.width - self.margin * 2 - 8))
        saved_ids = list(self.params.get('成员ID', []) or [])
        for i, t in enumerate(list(titles), start=1):
            raw_t = str(t or "")
            disp_name = ""
            try:
                if i - 1 < len(displays):
                    disp_name = str(displays[i - 1] or "").strip()
            except Exception:
                disp_name = ""

            if disp_name and disp_name == raw_t:
                disp_name = ""
            member_cid = ""
            try:
                if (i - 1) < len(saved_ids):
                    member_cid = str(saved_ids[i - 1] or "").strip()
            except Exception:
                member_cid = ""

            r = MemberRowItem(self, lspec(raw_t), avail_w, row_h, i, display_name=(disp_name or None), member_card_id=member_cid)
            r.setPos(x, y)
            self.composition_rows.append(r)
            y += (row_h + row_gap)

        try:
            member_annos = list(self.params.get('成员批注', []) or [])
            for i, r in enumerate(self.composition_rows):
                if i < len(member_annos) and member_annos[i]:
                    r._annotation = str(member_annos[i] or "").strip()
        except Exception:
            pass
        try:
            try:
                self.prepareGeometryChange()
            except Exception:
                pass
            n = len(self.composition_rows)
            self._comp_height = max(0, ((n * row_h) + (max(0, n - 1) * row_gap)))
            y_base2 = self._ports_start_y()
            inset = int(self.margin + 8)
            x_in = inset
            x_out = int(self.width) - inset
            for i, (_, p) in enumerate(self.inputs):
                p.setPos(x_in, y_base2 + i * self.port_spacing)
                try:
                    lab = getattr(p, 'label_item', None)
                    if lab is not None:
                        br = lab.boundingRect()
                        lab.setPos(p.pos().x() + 10, p.pos().y() - br.height() * 0.5)
                except Exception:
                    pass
            y = y_base2
            for i, (_, p) in enumerate(self.outputs):
                p.setPos(x_out, y + i * self.port_spacing)
                try:
                    lab = getattr(p, 'label_item', None)
                    if lab is not None:
                        br = lab.boundingRect()
                        lab.setPos(p.pos().x() - 10 - br.width(), p.pos().y() - br.height() * 0.5)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.update()
        except Exception:
            pass
        try:
            self.update_decision_controls()
        except Exception:
            pass

    def boundingRect(self):
        ports_end_y = self._ports_start_y() + self._ports_height()
        content_end_y = float(ports_end_y)
        if max(0, int(getattr(self, '_comp_height', 0) or 0)) > 0:
            content_end_y = float(self._content_start_y() + float(self._comp_height))
        if max(0, int(getattr(self, '_info_height', 0) or 0)) > 0:
            content_end_y = max(float(content_end_y), float(self._content_start_y() + float(self._info_height)))
        base_h = max(float(ports_end_y), float(content_end_y)) + float(self.BOTTOM_PADDING)
        ctrl = self._controls_h if self._show_decision_controls() else 0
        h = max(base_h, float(self.margin + self.header_height + self.BOTTOM_PADDING + ctrl))
        return QRectF(0, 0, self.width, h)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            try:
                s = self.scene()
                new_pos = value



                if s is not None and getattr(s, '_group_drag_target', None) is not None:
                    pass
                elif s is not None and isinstance(new_pos, QPointF):
                    br = self.boundingRect()
                    new_scene_rect = QRectF(
                        float(new_pos.x()) + float(br.left()),
                        float(new_pos.y()) + float(br.top()),
                        float(br.width()),
                        float(br.height()),
                    )
                    groups_map = getattr(s, 'groups', {}) or {}
                    for g in list(groups_map.values()):
                        try:
                            if int(self.node_id) in getattr(g, 'child_node_ids', set()):
                                g._expand_to_include_scene_rect(new_scene_rect)
                        except Exception:
                            pass
            except Exception:
                pass
        if change == QGraphicsItem.ItemScenePositionHasChanged:
            s = self.scene()
            if s is not None and getattr(s, '_dirty_callback', None):
                s._dirty_callback()
            try:
                if s is not None and hasattr(s, 'notify_node_moved'):
                    s.notify_node_moved(self)
            except Exception:
                pass
        return super().itemChange(change, value)

    def _get_icon_key(self):
        
        spec_name = str(getattr(self.spec, 'name', "") or "")
        mapping = {
            '启停': 'module_power',
            '中转': 'module_logic',
            '图片': 'module_image',
            'OCR': 'module_ocr',
            '颜色': 'module_color',
            '变化': 'module_change',
            '延迟': 'module_delay',
            '系统': 'module_system',
            '键盘': 'module_keyboard',
            '鼠标': 'module_mouse',
            '组合': 'module_composite',
            '顺序': 'module_sequence',
            '录制': 'module_record',
        }
        return mapping.get(spec_name, "")

    def update(self, *args, **kwargs):



        try:
            new_hash = hash(str(sorted(getattr(self, 'params', {}).items())))
            if new_hash != getattr(self, '_last_info_hash', 0):
                self._last_info_hash = new_hash
                self._refresh_info_rows()
        except Exception:
            pass
        # 「正则点击」会改变输出端口的显示名 (正则 -> 出口): 参数一变就跟着刷新。
        # 画布现在是 QML 卡片 (端口文案由 quick_view 的模型喂给 NodeCard.qml),
        # 所以显示名真的变了还要让视图重建一次模型, 否则界面上看不出变化。
        try:
            if self.refresh_output_port_labels():
                sc = self.scene()
                views = list(sc.views()) if sc is not None else []
                for v in views:
                    fn = getattr(v, '_request_full_refresh', None)
                    if callable(fn):
                        fn()
        except Exception:
            pass
        return super().update(*args, **kwargs)

    def _info_rows_count_hint(self):
        spec_name = ""
        try:
            spec_name = str(getattr(getattr(self, 'spec', None), 'name', "") or "")
        except Exception:
            spec_name = ""
        if spec_name == '启停':
            try:
                ctrl = str((getattr(self, 'params', {}) or {}).get('启停控制', '直接启动') or '直接启动')
            except Exception:
                ctrl = '直接启动'
            n = 1
            if ctrl != '直接启动':
                n += 2
                try:
                    hk = str((getattr(self, 'params', {}) or {}).get('启停热键', '左键') or '左键')
                except Exception:
                    hk = '左键'
                if hk in {'键盘单键', '键盘组合键'}:
                    try:
                        keys = str((getattr(self, 'params', {}) or {}).get('启停按键', "") or "").strip()
                    except Exception:
                        keys = ""
                    if keys:
                        n += 1
            return n
        if spec_name == '录制':
            return 2
        if spec_name == '键盘':
            return 3
        if spec_name == '系统':
            return 2
        if spec_name == '鼠标':
            try:
                params = getattr(self, 'params', {}) or {}
            except Exception:
                params = {}
            try:
                exec_mode = str(params.get('执行方式', '单击') or '单击')
            except Exception:
                exec_mode = '单击'
            return 3
        if spec_name == '图片':
            return 2
        if spec_name == '颜色':
            return 2
        if spec_name == '变化':
            return 2
        if spec_name == 'OCR':
            try:
                params = getattr(self, 'params', {}) or {}
            except Exception:
                params = {}
            try:
                op_mode = str(params.get('操作模式', '判断结果') or '判断结果')
            except Exception:
                op_mode = '判断结果'
            return 3
        return 0

    def _refresh_info_rows(self):
        spec_name = ""
        try:
            spec_name = str(getattr(getattr(self, 'spec', None), 'name', "") or "")
        except Exception:
            spec_name = ""
        for it in list(getattr(self, 'info_rows', []) or []):
            try:
                sc = self.scene()
                if sc is not None:
                    sc.removeItem(it)
                else:
                    it.setParentItem(None)
            except Exception:
                pass
        self.info_rows = []
        self._info_height = 0
        if spec_name in {'延迟', '中转'}:
            return
        try:
            params = getattr(self, 'params', {}) or {}
        except Exception:
            params = {}
        rows = []
        if spec_name == '启停':
            try:
                ctrl = str(params.get('启停控制', '直接启动') or '直接启动')
            except Exception:
                ctrl = '直接启动'
            rows.append(('启停控制', ctrl, ['直接启动', '热键控制']))
            if ctrl != '直接启动':
                try:
                    mode = str(params.get('启停模式', '点击') or '点击')
                except Exception:
                    mode = '点击'
                try:
                    hk = str(params.get('启停热键', '左键') or '左键')
                except Exception:
                    hk = '左键'
                rows.append(('启停模式', mode, ['按住', '点击']))
                rows.append(('启停热键', hk, ['左键', '右键', '中键', '前侧键', '后侧键', '键盘单键', '键盘组合键']))
                if hk in {'键盘单键', '键盘组合键'}:
                    try:
                        keys = str(params.get('启停按键', "") or "").strip()
                    except Exception:
                        keys = ""
                    if keys:
                        rows.append((None, keys, None))
        elif spec_name == '录制':
            try:
                draft_name = str(params.get('录制数据名', "") or "").strip()
            except Exception:
                draft_name = ""
            try:
                inject_mode = str(params.get('注入模型', '普通键鼠') or '普通键鼠')
            except Exception:
                inject_mode = '普通键鼠'
            if inject_mode not in {'普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动'}:
                inject_mode = '普通键鼠'
            rows.append(('数据名', draft_name, None))
            rows.append(('注入模型', inject_mode, ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']))
        elif spec_name == '颜色':
            try:
                rec_mode = str(params.get('识别模式', '前台模式') or '前台模式')
            except Exception:
                rec_mode = '前台模式'
            color_text = ""
            try:
                color_text = str(params.get('颜色', "") or "").strip()
            except Exception:
                color_text = ""
            rows.append(('识别模式', rec_mode, ['前台模式', '后台模式']))
            rows.append((None, color_text, None))
        elif spec_name == 'OCR':
            try:
                rec_mode = str(params.get('识别模式', '前台模式') or '前台模式')
            except Exception:
                rec_mode = '前台模式'
            try:
                op_mode = str(params.get('操作模式', '判断结果') or '判断结果')
            except Exception:
                op_mode = '判断结果'
            rows.append(('识别模式', rec_mode, ['前台模式', '后台模式']))
            rows.append(('操作模式', op_mode, ['判断结果', '提取文字']))
            try:
                judge_mode = str(params.get('判断模式', '等于') or '等于')
            except Exception:
                judge_mode = '等于'
            rows.append(('判断模式', judge_mode, ['包含', '等于', '大于', '小于', '大于等于', '小于等于']))
        elif spec_name == '图片':
            try:
                mode = str(params.get('识图模式', '前台模式') or '前台模式')
            except Exception:
                mode = '前台模式'
            try:
                range_text = str(params.get('识别范围', "") or "").strip()
            except Exception:
                range_text = ""
            rows.append(('识图模式', mode, ['前台模式', '后台模式']))
            rows.append((None, range_text, None))
        elif spec_name == '变化':
            try:
                d_type = str(params.get('侦测类型', '图片') or '图片')
            except Exception:
                d_type = '图片'
            try:
                rec_mode = str(params.get('识别模式', '前台模式') or '前台模式')
            except Exception:
                rec_mode = '前台模式'
            rows.append(('侦测类型', d_type, ['图片', '颜色', '文字']))
            rows.append(('识别模式', rec_mode, ['前台模式', '后台模式']))
        elif spec_name == '系统':
            try:
                op = str(params.get('操作类型', '打开程序') or '打开程序')
            except Exception:
                op = '打开程序'
            rows.append(('操作类型', op, ['打开程序', '结束进程', '关机', '重启', '构建计时器', '语音播报']))
            detail = ""
            if op == '打开程序':
                try:
                    detail = str(params.get('程序路径', "") or "").strip()
                except Exception:
                    detail = ""
                if not detail:
                    detail = '未选择程序'
            elif op == '结束进程':
                try:
                    detail = str(params.get('结束程序', "") or "").strip()
                except Exception:
                    detail = ""
                if (not detail) or detail in {'加载中...', '未找到程序'}:
                    detail = '未选择程序'
            elif op == '构建计时器':
                try:
                    mode = str(params.get('计时方式', '倒计时') or '倒计时')
                except Exception:
                    mode = '倒计时'
                try:
                    dur = int(float(str(params.get('计时时长', 0) or 0)))
                except Exception:
                    dur = 0
                detail = f"{mode} {dur}秒" if dur > 0 else '未设置时长'
                try:
                    if bool(params.get('到时连出', False)):
                        early = int(float(str(params.get('连出秒', 0) or 0)))
                        if early > 0:
                            detail += f" · {early}秒连出"
                except Exception:
                    pass
            elif op == '语音播报':
                try:
                    detail = str(params.get('音频文件', "") or "").strip()
                except Exception:
                    detail = ""
                if not detail:
                    detail = '未选择音频'
                else:
                    try:
                        import os as _os
                        detail = _os.path.basename(detail)
                    except Exception:
                        pass
            else:
                detail = '无需额外参数'
            rows.append((None, detail, None))
        elif spec_name == '键盘':
            try:
                input_mode = str(params.get('输入模式', '前台模式') or '前台模式')
            except Exception:
                input_mode = '前台模式'
            try:
                exec_mode = str(params.get('执行方式', '单击') or '单击')
            except Exception:
                exec_mode = '单击'
            try:
                inject_mode = str(params.get('注入模型', '普通键鼠') or '普通键鼠')
            except Exception:
                inject_mode = '普通键鼠'
            back_opts = ['普通键鼠', '虚拟驱动']
            front_opts = ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']
            if str(input_mode) == '后台模式':
                inject_opts = list(back_opts)
            else:
                inject_opts = list(front_opts)
            if inject_mode not in inject_opts:
                inject_mode = '普通键鼠'
                params['注入模型'] = '普通键鼠'
            rows.append(('输入模式', input_mode, ['前台模式', '后台模式']))
            rows.append(('执行方式', exec_mode, ['单击', '双击', '按住', '松开', '输入文本']))
            rows.append(('注入模型', inject_mode, inject_opts))
        elif spec_name == '鼠标':
            try:
                input_mode = str(params.get('输入模式', '前台模式') or '前台模式')
            except Exception:
                input_mode = '前台模式'
            try:
                exec_mode = str(params.get('执行方式', '单击') or '单击')
            except Exception:
                exec_mode = '单击'
            try:
                inject_mode = str(params.get('注入模型', '普通键鼠') or '普通键鼠')
            except Exception:
                inject_mode = '普通键鼠'
            back_opts = ['普通键鼠', '虚拟驱动']
            front_opts = ['普通键鼠', 'HID驱动', '罗技驱动', '虚拟驱动']
            if str(input_mode) == '后台模式':
                inject_opts = list(back_opts)
            else:
                inject_opts = list(front_opts)
            if inject_mode not in inject_opts:
                inject_mode = '普通键鼠'
                params['注入模型'] = '普通键鼠'
            rows.append(('输入模式', input_mode, ['前台模式', '后台模式']))
            rows.append(('执行方式', exec_mode, ['单击', '双击', '按住', '松开', '移动', '左右视角', '上下视角']))
            rows.append(('注入模型', inject_mode, inject_opts))

        row_gap = 8
        row_h = 28
        avail_w = max(0, int(self.width - self.margin * 2 - 8))
        x = self.margin + 4
        y = self._content_start_y()
        low = False
        try:
            low = bool(getattr(self.scene(), 'low_detail', False)) or bool(getattr(self, '_low_detail', False))
        except Exception:
            low = False
        for key, value, options in list(rows):
            r = InfoRowItem(self, value, avail_w, row_h, param_key=key, options=options)
            r.setPos(x, y)
            try:
                r.setVisible(not low)
            except Exception:
                pass
            self.info_rows.append(r)
            y += (row_h + row_gap)
        try:
            self._low_detail = bool(low)
        except Exception:
            pass
        n = len(self.info_rows)
        if n > 0:
            self._info_height = (n * row_h) + (max(0, n - 1) * row_gap)

    def _show_decision_controls(self):
        nm = getattr(self.spec, 'name', "")
        return False

    def create_decision_controls(self):
        if not self._show_decision_controls():
            return
        try:
            if self._dec_true_label is None:
                self._dec_true_label = QGraphicsSimpleTextItem('真', self)
            if self._dec_false_label is None:
                self._dec_false_label = QGraphicsSimpleTextItem('假', self)
            if self._dec_true_combo is None:
                self._dec_true_combo = QComboBox()
                self._dec_true_combo.addItems(['传', '转'])
                self._dec_true_combo.setFixedWidth(42)
                self._dec_true_proxy = QGraphicsProxyWidget(self)
                self._dec_true_proxy.setWidget(self._dec_true_combo)
                def on_true(text):
                    self.params['真'] = text
                self._dec_true_combo.currentTextChanged.connect(on_true)
            if self._dec_false_combo is None:
                self._dec_false_combo = QComboBox()
                self._dec_false_combo.addItems(['传', '转'])
                self._dec_false_combo.setFixedWidth(42)
                self._dec_false_proxy = QGraphicsProxyWidget(self)
                self._dec_false_proxy.setWidget(self._dec_false_combo)
                def on_false(text):
                    self.params['假'] = text
                self._dec_false_combo.currentTextChanged.connect(on_false)
            if self._dec_true_arrow is None:
                self._dec_true_arrow = QGraphicsSimpleTextItem('▾', self)
                self._dec_true_arrow.setAcceptedMouseButtons(Qt.NoButton)
            if self._dec_false_arrow is None:
                self._dec_false_arrow = QGraphicsSimpleTextItem('▾', self)
                self._dec_false_arrow.setAcceptedMouseButtons(Qt.NoButton)
            t = current_theme()
            col = QColor(255, 255, 255) if t.name == 'dark' else t.text_color
            self._dec_true_label.setBrush(QBrush(col))
            self._dec_false_label.setBrush(QBrush(col))
            arr_col = QColor(255, 255, 255) if t.name == 'dark' else QColor(102, 102, 102)
            self._dec_true_arrow.setBrush(QBrush(arr_col))
            self._dec_false_arrow.setBrush(QBrush(arr_col))
            self._dec_true_combo.setCurrentText(str(self.params.get('真', '传')))
            self._dec_false_combo.setCurrentText(str(self.params.get('假', '传')))
            if t.name == 'dark':
                ss = (
                    'QComboBox { color: #ffffff; background-color: #2b2b2b; border: 1px solid #6a6a6a; border-radius: 3px; padding: 0px 12px 0px 3px; min-height: 16px; } QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 10px; border-left: 1px solid #6a6a6a; background-color: #3a3a3a; border-top-right-radius: 3px; border-bottom-right-radius: 3px; } QComboBox::down-arrow { image: none; } QComboBox QAbstractItemView { background-color: #2b2b2b; color: #dddddd; selection-background-color: #5a4d3d; }'
                )
            else:
                ss = (
                    'QComboBox { color: #232629; background-color: #ffffff; border: 1px solid #bfc5ce; border-radius: 3px; padding: 0px 12px 0px 3px; min-height: 16px; } QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 10px; border-left: 1px solid #bfc5ce; background-color: #f5f7fa; border-top-right-radius: 3px; border-bottom-right-radius: 3px; } QComboBox::down-arrow { image: none; } QComboBox QAbstractItemView { background-color: #ffffff; color: #232629; selection-background-color: #eaf3ff; }'
                )
            self._dec_true_combo.setStyleSheet(ss)
            self._dec_false_combo.setStyleSheet(ss)
        except Exception:
            pass

    def update_decision_controls(self):
        if not self._show_decision_controls():
            return
        try:
            y_base2 = self._ports_start_y()
            
            try:
                for i, (_, p) in enumerate(self.outputs):
                    inset = int(self.margin + 8)
                    x_out = int(self.width) - inset
                    p.setPos(x_out, y_base2 + i * self.port_spacing)
            except Exception:
                pass
            in1 = None
            in2 = None
            if len(self.inputs) >= 2:
                in1 = self.inputs[0][1]
                in2 = self.inputs[1][1]
            if in1 is not None and in2 is not None:
                mid = (in1.pos().y() + in2.pos().y()) * 0.5
            else:
                mid = y_base2 + 0.5 * self.port_spacing
            y = mid - 8
            x0 = float(self.title_item.pos().x())
            col_w = 42
            gap = 12
            l_off = 18

            self._dec_true_label.setPos(x0, y)
            self._dec_true_proxy.setPos(x0 + l_off, y - 4)

            x1 = x0 + l_off + col_w + gap
            self._dec_false_label.setPos(x1, y)
            self._dec_false_proxy.setPos(x1 + l_off, y - 4)

            try:
                tp = self._dec_true_proxy.pos()
                fp = self._dec_false_proxy.pos()
                self._dec_true_arrow.setPos(tp.x() + col_w - 9, tp.y() + 0)
                self._dec_false_arrow.setPos(fp.x() + col_w - 9, fp.y() + 0)
            except Exception:
                pass
        except Exception:
            pass

    def paint(self, painter, option, widget):
        t = current_theme()
        try:
            if getattr(self.scene(), 'low_detail', False):
                rect = self.boundingRect()
                r = rect.adjusted(0.5, 0.5, -0.5, -0.5)
                radius = 4
                inner = r.adjusted(1.0, 1.0, -1.0, -1.0)

                painter.setBrush(QBrush(t.node_bg))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(r, radius, radius)

                header_h = float(self.margin + self.header_height)
                header_rect = QRectF(r.left(), r.top(), r.width(), header_h + 1.0)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(t.node_header))
                painter.drawRect(QRectF(header_rect.left(), header_rect.top() + radius, header_rect.width(), header_rect.height() - radius))

                try:
                    line_col = QColor(t.node_border)
                    painter.setPen(QPen(line_col, 1))
                    painter.drawLine(QPointF(inner.left(), header_rect.bottom()), QPointF(inner.right(), header_rect.bottom()))
                except Exception:
                    pass

                try:
                    bar_col = QColor(t.node_border)
                    bar_col.setAlpha(90)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(bar_col))
                    line_count = 0
                    try:
                        if str(getattr(self.spec, 'name', "") or "") in {'组合', '顺序'}:
                            line_count = len(list(getattr(self, 'composition_rows', []) or []))
                            if line_count <= 0:
                                mem = getattr(self, 'params', {}).get('成员', [])
                                if isinstance(mem, list):
                                    line_count = len(mem)
                    except Exception:
                        line_count = 0
                    try:
                        info_count = int(self._info_rows_count_hint())
                    except Exception:
                        info_count = 0
                    line_count = int(line_count) + int(info_count)
                    if line_count > 0:
                        x0 = float(inner.left() + 10)
                        max_w = float(max(0.0, inner.width() - 20.0))
                        y = float(self._content_start_y() + 10)
                        h = 10
                        step = 14.0
                        w = max(8.0, max_w * 1)
                        bar_n = min(int(line_count), 12)
                        for i in range(bar_n):
                            painter.drawRect(QRectF(x0, y, w, h))
                            y += step
                except Exception:
                    pass

                painter.setPen(QPen(t.node_border, 1))
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(r, radius, radius)
                if self.isSelected() or getattr(self, '_drag_drop_highlight', False):
                    painter.setPen(QPen(t.selection_border, 2))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
                return
        except Exception:
            pass
        rect = self.boundingRect()
        r = rect.adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 4
        inner = r.adjusted(1.0, 1.0, -1.0, -1.0)

        painter.setBrush(QBrush(t.node_bg))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r, radius, radius)

        header_h = float(self.margin + self.header_height)
        header_rect = QRectF(r.left(), r.top(), r.width(), header_h + 1.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(t.node_header))
        painter.drawRect(QRectF(header_rect.left(), header_rect.top() + radius, header_rect.width(), header_rect.height() - radius))

        try:
            line_col = QColor(t.node_border)
            painter.setPen(QPen(line_col, 1))
            painter.drawLine(QPointF(inner.left(), header_rect.bottom()), QPointF(inner.right(), header_rect.bottom()))
        except Exception:
            pass

        painter.setPen(QPen(t.node_border, 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(r, radius, radius)

        try:
            icon_key = self._get_icon_key()
            if icon_key:
                icon_size = 16
                icon_x = inner.left() + 4
                icon_y = inner.top() + (header_h - icon_size) * 0.5
                icon_rect = QRectF(icon_x, icon_y, icon_size, icon_size)
                try:
                    icon_tpl = _x3ee0(icon_key)
                    if icon_tpl:
                        palette = _x430b(icon_key, t.name)
                        fg_col = palette[1]
                        bg_col = palette[0]
                        accent_col = palette[2] if len(palette) > 2 else fg_col
                        svg = icon_tpl.format(
                            fg=fg_col.name(),
                            bg=bg_col.name(),
                            accent=accent_col.name(),
                            stroke=fg_col.name(),
                        )
                        renderer = QSvgRenderer(QByteArray(svg.encode('utf-8')))
                        if renderer.isValid():
                            renderer.render(painter, icon_rect)
                except Exception:
                    pass
            title_br = self.title_item.boundingRect()
            title_y = float(inner.top() + (header_h - float(title_br.height())) * 0.5)
            title_x = self.margin + 24
            self.title_item.setPos(title_x, title_y)
        except Exception:
            pass

        if self.card_id:
            painter.save()
            id_font = QFont()
            id_font.setPointSize(6)
            painter.setFont(id_font)
            id_col = QColor(t.text_color)
            id_col.setAlpha(160)
            painter.setPen(id_col)
            id_x = inner.right() - 45
            id_w = 40
            id_rect = QRectF(id_x, inner.top() + 2, id_w, header_h - 4)
            painter.drawText(id_rect, Qt.AlignRight | Qt.AlignVCenter, self.card_id)
            painter.restore()

        if self.isSelected() or getattr(self, '_drag_drop_highlight', False):
            painter.setPen(QPen(t.selection_border, 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
        elif getattr(self, '_menu_hover_highlight', False):
            painter.setPen(QPen(QColor(t.selection_border), 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)
        elif self.hovered:
            painter.setPen(QPen(QColor(t.selection_border), 1))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(r.adjusted(1, 1, -1, -1), radius, radius)

        for child in self.childItems():
            if isinstance(child, QGraphicsSimpleTextItem):
                col = t.text_color
                try:
                    if t.name == 'dark':
                        p = child.parentItem()
                        if isinstance(p, MemberRowItem):
                            col = QColor(255, 255, 255)
                    if getattr(child, '_port_label', False):
                        col = QColor(col)
                        col.setAlpha(200 if t.name == 'dark' else 170)
                except Exception:
                    pass
                child.setBrush(QBrush(col))

    def _apply_decision_styles(self, t):
        try:
            col = QColor(255, 255, 255) if t.name == 'dark' else t.text_color
            arr_col = QColor(255, 255, 255) if t.name == 'dark' else QColor(102, 102, 102)
            if hasattr(self, '_dec_true_label') and self._dec_true_label is not None:
                self._dec_true_label.setBrush(QBrush(col))
            if hasattr(self, '_dec_false_label') and self._dec_false_label is not None:
                self._dec_false_label.setBrush(QBrush(col))
            if hasattr(self, '_dec_true_arrow') and self._dec_true_arrow is not None:
                self._dec_true_arrow.setBrush(QBrush(arr_col))
            if hasattr(self, '_dec_false_arrow') and self._dec_false_arrow is not None:
                self._dec_false_arrow.setBrush(QBrush(arr_col))
            if t.name == 'dark':
                ss = (
                    'QComboBox { color: #ffffff; background-color: #2b2b2b; border: 1px solid #6a6a6a; border-radius: 3px; padding: 0px 12px 0px 3px; min-height: 16px; } QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 10px; border-left: 1px solid #6a6a6a; background-color: #3a3a3a; border-top-right-radius: 3px; border-bottom-right-radius: 3px; } QComboBox::down-arrow { image: none; } QComboBox QAbstractItemView { background-color: #2b2b2b; color: #dddddd; selection-background-color: #5a4d3d; }'
                )
            else:
                ss = (
                    'QComboBox { color: #232629; background-color: #ffffff; border: 1px solid #bfc5ce; border-radius: 3px; padding: 0px 12px 0px 3px; min-height: 16px; } QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 10px; border-left: 1px solid #bfc5ce; background-color: #f5f7fa; border-top-right-radius: 3px; border-bottom-right-radius: 3px; } QComboBox::down-arrow { image: none; } QComboBox QAbstractItemView { background-color: #ffffff; color: #232629; selection-background-color: #eaf3ff; }'
                )
            if hasattr(self, '_dec_true_combo') and self._dec_true_combo is not None:
                self._dec_true_combo.setStyleSheet(ss)
            if hasattr(self, '_dec_false_combo') and self._dec_false_combo is not None:
                self._dec_false_combo.setStyleSheet(ss)
            self._last_theme_name = t.name
        except Exception:
            pass

    def update_shadow_effect(self):
        if self._shadow is not None:
            self.setGraphicsEffect(None)
            self._shadow = None

    def set_menu_hover_highlight(self, on: bool):
        on = bool(on)
        if bool(getattr(self, '_menu_hover_highlight', False)) == on:
            return
        self._menu_hover_highlight = on
        try:
            self.update()
        except Exception:
            pass

    def _card_has_any_edge(self) -> bool:
        























        scene = self.scene() if hasattr(self, 'scene') else None
        if scene is None:
            return False

        try:
            cached = getattr(self, '_card_has_edge_cache', None)
            plan_nids = getattr(scene, '_running_plan_node_ids', None)
            plan_cids = getattr(scene, '_running_plan_card_ids', None)
            plan_n_len = len(plan_nids) if plan_nids is not None else -1
            plan_c_len = len(plan_cids) if plan_cids is not None else -1
            edges_len = len(getattr(scene, 'edges', []) or [])
            cache_key = (id(plan_nids) if plan_nids is not None else -1,
                         plan_n_len,
                         id(plan_cids) if plan_cids is not None else -1,
                         plan_c_len,
                         edges_len)
            if cached is not None:
                k, v = cached
                if k == cache_key:
                    return bool(v)
        except Exception:
            pass
        my_obj = self
        my_nid = str(getattr(self, 'node_id', "") or "")
        my_cid = str(getattr(self, 'card_id', "") or "")
        result = False

        if my_cid:
            try:
                plan_cids = getattr(scene, '_running_plan_card_ids', None)
                if plan_cids is not None and my_cid in plan_cids:
                    result = True
            except Exception:
                pass

        if not result and my_nid:
            try:
                plan_ids = getattr(scene, '_running_plan_node_ids', None)
                if plan_ids is not None and my_nid in plan_ids:
                    result = True
            except Exception:
                pass

        if not result:
            try:
                edges = list(getattr(scene, 'edges', []) or [])
            except Exception:
                edges = []
            for e in edges:
                try:
                    sp = getattr(e, 'start_port', None)
                    ep = getattr(e, 'end_port', None)
                except Exception:
                    sp = ep = None
                if sp is None or ep is None:
                    continue

                if my_nid:
                    try:
                        sp_nid = str(getattr(getattr(sp, 'node', None), 'node_id', "") or "")
                        ep_nid = str(getattr(getattr(ep, 'node', None), 'node_id', "") or "")
                        if my_nid and (sp_nid == my_nid or ep_nid == my_nid):
                            result = True
                            break
                    except Exception:
                        pass

                try:
                    if getattr(sp, 'node', None) is my_obj or getattr(ep, 'node', None) is my_obj:
                        result = True
                        break
                except Exception:
                    pass

        try:
            self._card_has_edge_cache = (cache_key, bool(result))
        except Exception:
            pass
        return result




    def set_runtime_highlight(self, on: bool) -> None:
        return

    def begin_runtime_activation(self) -> None:


        try:
            s = self.scene()
            if s is not None and hasattr(s, 'ensure_anim_timer'):
                s.ensure_anim_timer()
        except Exception:
            pass

    def end_runtime_activation(self) -> None:
        return

    def has_return_connection(self):
        try:
            for _, p in self.inputs:
                for e in p.edges:
                    if hasattr(e, 'is_return_edge') and e.is_return_edge():
                        return True
            for _, p in self.outputs:
                for e in p.edges:
                    if hasattr(e, 'is_return_edge') and e.is_return_edge():
                        return True
        except Exception:
            pass
        return False

    def update_index_label(self):
        return

    def update_branch_from_input(self):
        try:
            self.update_index_label()
        except Exception:
            pass

    def set_shadow_enabled(self, enabled):
        pass

    def hoverEnterEvent(self, event):
        s = self.scene()
        if getattr(s, 'is_panning', False) or getattr(s, 'low_detail', False):
            return
        self.hovered = True
        self.pulse_active = True
        try:
            if hasattr(s, '_hovered_nodes'):
                s._hovered_nodes.add(self)
        except Exception:
            pass
        try:
            s.ensure_anim_timer()
        except Exception:
            pass
        try:
            recs = {'颜色', '图片', 'OCR', '变化'}
            acts = {'系统', '键盘', '鼠标', '延迟'}
            dn = getattr(self.scene(), 'dragging_node', None)
            if dn is not None and dn is not self:
                dn_name = getattr(dn.spec, 'name', "")
                self_name = getattr(self.spec, 'name', "")
                if dn_name in recs:
                    tgt_ok = (self_name in recs) or (self_name == '组合')
                elif dn_name in acts:
                    tgt_ok = (self_name in acts) or (self_name == '顺序')
                else:
                    tgt_ok = False
                if tgt_ok:
                    self._drag_recognition_pulse = True
                    self.pulse_active = True
                    if hasattr(s, 'ensure_anim_timer'):
                        s.ensure_anim_timer()
        except Exception:
            pass

        if not self._suppress_annotation:
            self._show_annotation_tooltip()
        self.update()

    def _show_annotation_tooltip(self):
        
        anno = str(getattr(self, '_annotation', "") or "").strip()
        if not anno:
            self._destroy_anno_popup()
            return
        try:
            view = self.scene().views()[0] if self.scene().views() else None
            if view:
                br = self.sceneBoundingRect()
                right_center = br.right(), br.center().y()
                global_pos = view.mapToGlobal(view.mapFromScene(QPointF(right_center[0] + 8, right_center[1])))
                gp = QPoint(int(global_pos.x()), int(global_pos.y() - 10))
                if self._anno_popup is None:
                    self._anno_popup = AnnotationPopup(anno, gp)
                else:
                    self._anno_popup.update_position(gp)
                self._last_hover_global = gp
        except Exception:
            pass

    def _destroy_anno_popup(self):
        if self._anno_popup is not None:
            try:
                self._anno_popup.destroy()
            except Exception:
                pass
            self._anno_popup = None
            self._last_hover_global = None

    def hoverMoveEvent(self, event):
        
        if self._suppress_annotation:
            super().hoverMoveEvent(event)
            self.update()
            return
        try:
            view = self.scene().views()[0] if self.scene().views() else None
            if view:
                cur_gp = view.mapToGlobal(view.mapFromScene(event.scenePos()))
                last = self._last_hover_global
                if last is None:
                    self._show_annotation_tooltip()
                else:
                    dx = abs(cur_gp.x() - last.x())
                    dy = abs(cur_gp.y() - last.y())
                    if dx > 15 or dy > 15:
                        self._show_annotation_tooltip()
        except Exception:
            pass
        super().hoverMoveEvent(event)
        self.update()

    def hoverLeaveEvent(self, event):
        self.hovered = False
        self.pulse_active = False
        s = self.scene()
        try:
            if hasattr(s, '_hovered_nodes'):
                s._hovered_nodes.discard(self)
        except Exception:
            pass
        try:
            self._drag_recognition_pulse = False
        except Exception:
            pass
        self._destroy_anno_popup()
        self.update()

    def itemChange(self, change, value):
        if change in (
            QGraphicsItem.ItemPositionChange,
            QGraphicsItem.ItemPositionHasChanged,
        ):
            try:
                s = self.scene()
                if s is not None and getattr(s, 'engine_locked', False):
                    return value if change == QGraphicsItem.ItemPositionChange else self.pos()
            except Exception:
                pass
        if change == QGraphicsItem.ItemPositionHasChanged:
            now = time.monotonic()
            if getattr(self, '_last_path_update', 0) + 0.016 < now:
                self._last_path_update = now
                for _, p in self.inputs:
                    for e in p.edges:
                        e.update_path()
                for _, p in self.outputs:
                    for e in p.edges:
                        e.update_path()
            try:
                s = self.scene()
                if hasattr(s, 'dragging_node') and s.dragging_node is self:
                    recs = {'颜色', '图片', 'OCR', '变化'}
                    acts = {'系统', '键盘', '鼠标', '延迟'}
                    cur_name = getattr(self.spec, 'name', "")
                    if cur_name in recs:
                        valid = set(recs) | {'组合'}
                    elif cur_name in acts:
                        valid = set(acts) | {'顺序'}
                    else:
                        valid = set()
                    if valid:
                        olds = getattr(s, '_drag_recognition_targets', set())
                        news = set()
                        for it in self.collidingItems():
                            if isinstance(it, NodeItem) and it is not self:
                                name = getattr(it.spec, 'name', "")
                                if name in valid:
                                    news.add(it)
                        for it in list(olds - news):
                            it.pulse_active = False
                            it._drag_recognition_pulse = False
                            it.update()
                        for it in list(news - olds):
                            it.pulse_active = True
                            it._drag_recognition_pulse = True
                            if hasattr(s, 'ensure_anim_timer'):
                                s.ensure_anim_timer()
                        s._drag_recognition_targets = news
            except Exception:
                pass
        return super().itemChange(change, value)

    def mousePressEvent(self, event):

        try:
            if getattr(self.scene(), 'engine_locked', False):
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        self._suppress_annotation = True
        self._destroy_anno_popup()
        try:
            if event.button() == Qt.LeftButton:
                s = self.scene()
                if hasattr(s, 'dragging_node'):
                    s.dragging_node = self
                self._drag_start_scene_pos = event.scenePos()
                self._drag_start_item_pos = self.pos()
                try:
                    sels = [it for it in s.selectedItems() if isinstance(it, NodeItem)]
                    if len(sels) > 1:
                        s.dragging_multi = True
                        s.multi_drag_origins = {n: n.pos() for n in sels}
                    else:
                        s.dragging_multi = False
                        s.multi_drag_origins = {}
                except Exception:
                    pass
                if not self.isSelected():
                    try:
                        self.setSelected(True)
                    except Exception:
                        pass
                event.accept()
                return
        except Exception:
            pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        try:
            if self._drag_start_scene_pos is not None:
                d = event.scenePos() - self._drag_start_scene_pos
                s = self.scene()
                if hasattr(s, 'dragging_multi') and s.dragging_multi and isinstance(getattr(s, 'multi_drag_origins', None), dict):
                    try:
                        for n, pos in list(s.multi_drag_origins.items()):
                            n.setPos(pos + d)
                    except Exception:
                        pass
                    try:
                        dragged = [nn for nn in s.multi_drag_origins.keys() if isinstance(nn, NodeItem)]
                        if hasattr(s, 'update_drag_drop_highlight'):
                            s.update_drag_drop_highlight(dragged)
                    except Exception:
                        pass
                else:
                    self.setPos(self._drag_start_item_pos + d)
                    try:
                        if hasattr(s, 'update_drag_drop_highlight'):
                            s.update_drag_drop_highlight([self])
                    except Exception:
                        pass
                event.accept()
                return
        except Exception:
            pass
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._suppress_annotation = False
        try:
            s = self.scene()
            was_dragging = (hasattr(s, 'dragging_node') and s.dragging_node is self)
            was_multi = getattr(s, 'dragging_multi', False)
            recs = {'颜色', '图片', 'OCR', '变化'}
            acts = {'系统', '键盘', '鼠标', '延迟'}
            target = None
            if was_dragging and (not was_multi):
                try:
                    target = s.find_merge_target_node([self]) if hasattr(s, 'find_merge_target_node') else None
                except Exception:
                    target = None
            if target is not None:
                if getattr(self.spec, 'name', "") in recs:
                    if getattr(target.spec, 'name', "") == '组合' and hasattr(s, 'merge_recognition_into_composite'):
                        s.merge_recognition_into_composite(target, self)
                    elif hasattr(s, 'merge_recognition_nodes'):
                        s.merge_recognition_nodes(self, target)
                elif getattr(self.spec, 'name', "") in acts:
                    if getattr(target.spec, 'name', "") == '顺序' and hasattr(s, 'merge_action_into_composite'):
                        s.merge_action_into_composite(target, self)
                    elif hasattr(s, 'merge_action_nodes'):
                        s.merge_action_nodes(self, target)
            self._drag_start_scene_pos = None
            self._drag_start_item_pos = None
            try:
                if was_dragging and hasattr(s, 'finalize_drag_drop'):
                    dragged = []
                    if was_multi and isinstance(getattr(s, 'multi_drag_origins', None), dict):
                        dragged = [nn for nn in s.multi_drag_origins.keys() if isinstance(nn, NodeItem)]
                    else:
                        dragged = [self]
                    target = s.finalize_drag_drop(dragged)
                    if target is not None and hasattr(s, '_dirty_callback') and s._dirty_callback:
                        try:
                            s._dirty_callback()
                        except Exception:
                            pass
            except Exception:
                pass
            if hasattr(s, 'dragging_node'):
                s.dragging_node = None
            if hasattr(s, 'dragging_multi'):
                s.dragging_multi = False
            if hasattr(s, 'multi_drag_origins'):
                s.multi_drag_origins = {}
            if hasattr(s, '_drag_recognition_targets'):
                for it in list(s._drag_recognition_targets):
                    it.pulse_active = False
                    it._drag_recognition_pulse = False
                    it.update()
                s._drag_recognition_targets = set()
            if was_dragging and (not was_multi):
                try:
                    s.clearSelection()
                except Exception:
                    pass




            if was_dragging:
                try:
                    groups_map = getattr(s, 'groups', {}) or {}
                    nid = int(getattr(self, 'node_id', 0) or 0)
                    for g in list(groups_map.values()):
                        if nid in getattr(g, 'child_node_ids', set()):
                            try:
                                g._recompute_bounds()
                            except Exception:
                                pass
                except Exception:
                    pass
        except Exception:
            pass
        super().mouseReleaseEvent(event)

    def set_drag_drop_highlight(self, on):
        
        on = bool(on)
        if bool(getattr(self, '_drag_drop_highlight', False)) == on:
            return
        self._drag_drop_highlight = on
        try:
            self.update()
        except Exception:
            pass

    def set_low_detail(self, on: bool):
        on = bool(on)
        if bool(getattr(self, '_low_detail', False)) == on:
            return
        self._low_detail = on
        try:
            self.title_item.setVisible(not on)
        except Exception:
            pass
        try:
            for it in list(getattr(self, '_port_label_items', []) or []):
                try:
                    it.setVisible(not on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for it in list(getattr(self, 'composition_rows', []) or []):
                try:
                    it.setVisible(not on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for it in list(getattr(self, 'info_rows', []) or []):
                try:
                    it.setVisible(not on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if getattr(self, '_dec_true_label', None) is not None:
                self._dec_true_label.setVisible(not on)
            if getattr(self, '_dec_false_label', None) is not None:
                self._dec_false_label.setVisible(not on)
            if getattr(self, '_dec_true_proxy', None) is not None:
                self._dec_true_proxy.setVisible(not on)
            if getattr(self, '_dec_false_proxy', None) is not None:
                self._dec_false_proxy.setVisible(not on)
            if getattr(self, '_dec_true_arrow', None) is not None:
                self._dec_true_arrow.setVisible(not on)
            if getattr(self, '_dec_false_arrow', None) is not None:
                self._dec_false_arrow.setVisible(not on)
        except Exception:
            pass
        try:
            if on:
                self.set_shadow_enabled(False)
            else:
                s = self.scene()
                if not getattr(s, 'is_panning', False):
                    self.set_shadow_enabled(True)
        except Exception:
            pass
        try:
            self.pulse_active = False
            self.hovered = False
        except Exception:
            pass
        try:
            super().update()
        except Exception:
            pass


class FlowMarquee:
    









    def __init__(self, scene: 'GraphScene') -> None:
        self.scene = scene
        self._active = False

    def start(self) -> bool:
        self._active = True
        return True

    def stop(self) -> None:
        self._active = False
        try:
            for e in list(getattr(self.scene, 'edges', []) or []):
                try:
                    e.flow_particles = []
                except Exception:
                    pass
                try:
                    e.traversal_particles = []
                except Exception:
                    pass
                try:
                    e.update()
                except Exception:
                    pass
            for n in list((getattr(self.scene, 'nodes', {}) or {}).values()):
                try:
                    n.perimeter_particles = []
                except Exception:
                    pass
                try:
                    n.update()
                except Exception:
                    pass
        except Exception:
            pass

    def tick(self) -> None:

        return

    def is_active(self) -> bool:
        return bool(self._active)


class GraphScene(QGraphicsScene):
    def __init__(self):
        super().__init__()
        self.setBackgroundBrush(QBrush(current_theme().scene_bg))
        self.setSceneRect(QRectF(-100000, -100000, 200000, 200000))
        try:
            self.setItemIndexMethod(QGraphicsScene.BspTreeIndex)
        except Exception:
            pass
        self.nodes = {}
        self.edges = []
        self.next_id = 1
        self.used_card_ids = set()
        self.pending_edge = None
        self.pending_start_port = None
        self.active_workflow_name = None
        self.grid_enabled = True
        self.grid_step = 40
        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(40)
        self.anim_timer.timeout.connect(self.tick_anim)
        self.pulse_phase = 0.0
        self.engine_locked = False

        self.groups = {}
        self.used_group_ids = set()
        self.next_group_id = 1
        self._group_drag_target = None
        self._group_drag_origins = {}
        self._hovered_groups = set()
        self._selected_groups = set()
        try:
            self.selectionChanged.connect(self.on_selection_changed)
        except Exception:
            pass
        self._last_active_nodes = set()
        self._last_active_ports = set()


        self._last_flow_edges = set()
        self._hovered_nodes = set()
        self._hovered_ports = set()
        self._selected_nodes = set()
        self._last_connection_reason = None
        self._dirty_callback = None
        self.dragging_node = None
        self._drag_recognition_targets = set()
        self.dragging_multi = False
        self.multi_drag_origins = {}
        self._drag_drop_target_group = None
        self._drag_drop_target_excluded_ids = set()

        self._drag_drop_target_node = None
        self._fast_place_counters = {}
        self.is_panning = False
        self.low_detail = False
        self.edge_straight = False
        self._input_port_bin_size = 220.0
        self._input_port_bins = {}
        self._input_port_bins_ready = False
        self._recompute_suspend = 0

        self.last_saved_card_folders: dict[str, str] = {}
        self._last_saved_workflow_name: str = ""



        self.pending_card_deletions: dict[str, dict] = {}


        self.flow_controller: 'FlowMarquee | None' = None


        self._engine_animation_active: bool = False




        self._running_plan_node_ids: set[str] = set()
        self._running_plan_card_ids: set[str] = set()

    def views(self):
        quick_view = getattr(self, '_quick_view', None)
        if quick_view is not None:
            return [quick_view]
        return super().views()

    def _card_storage_bases_of(self, node_item):
        """该卡片可能用到的存储父目录 (图片存储 / 录制存储)。"""
        out = []
        try:
            from mainapp.zujian.image_recognition import card_image_base_dir
            out.append(card_image_base_dir(node_item))
        except Exception:
            pass
        try:
            spec_n = str(getattr(getattr(node_item, 'spec', None), 'name', "") or "").strip()
        except Exception:
            spec_n = ""
        if spec_n == '录制':
            try:
                from mainapp.zujian.draft_jslz import card_draft_base_dir
                out.append(card_draft_base_dir(node_item))
            except Exception:
                pass
        return out

    def _card_storage_folder_of(self, node_item) -> str:
        """卡片在磁盘上**实际在用**的存储文件夹名 (跨语言稳定)。

        card_folder_name() 算出来的名字会跟着界面语言变 (标题被本地化:
        录制 / Record / 녹화)。名字一旦对不上, "按名字办事"的几处就会出错:
          * 没保存就退出的清理找不到目录, 留下一份垃圾目录;
          * 切语言后 saved/current 一比就当成"卡片改名了", 把图片目录整个搬走
            —— 卡片里存的绝对路径 (saved_path) 随即全部失配, 用户看到的是
            "切了个语言, 图片就没了";
          * 复制卡片时按名字找源目录, 找不到就悄悄复制出一个空壳。
        所以先按卡片ID把磁盘上已经在用的那一份认回来, 一份都没有才用当前语言
        算出来的新名字 (与 card_image_root_dir / card_draft_dir_for 同一套规则)。
        """
        try:
            from mainapp.zujian.image_recognition import (
                card_folder_name,
                resolve_card_folder_name,
            )
        except Exception:
            return ""
        for _base in self._card_storage_bases_of(node_item):
            if not _base:
                continue
            try:
                got = str(resolve_card_folder_name(_base, node_item) or "").strip()
            except Exception:
                got = ""
            try:
                if got and os.path.isdir(os.path.join(_base, got)):
                    return got
            except Exception:
                continue
        try:
            return str(card_folder_name(node_item) or "")
        except Exception:
            return ""

    def _iter_card_folders(self):
        



        from mainapp.zujian.image_recognition import card_folder_name
        LOCAL_SPECS = {'图片', '录制', '变化'}
        out = []
        seen = set()
        for n in list(self.nodes.values() or []):
            try:
                spec_n = str(getattr(getattr(n, 'spec', None), 'name', "") or "").strip()
            except Exception:
                spec_n = ""
            if spec_n in LOCAL_SPECS:
                try:
                    cid = str(getattr(n, 'card_id', "") or "").strip()
                except Exception:
                    cid = ""
                if not cid or cid in seen:
                    pass
                else:
                    try:
                        folder = self._card_storage_folder_of(n)
                    except Exception:
                        folder = ""
                    if folder:
                        out.append((cid, folder))
                        seen.add(cid)
                continue
            if spec_n not in {'组合', '顺序'}:
                continue

            try:
                params = getattr(n, 'params', {}) or {}
            except Exception:
                params = {}
            try:
                members = list(params.get('成员', []) or [])
            except Exception:
                members = []
            try:
                member_ids = list(params.get('成员ID', []) or [])
            except Exception:
                member_ids = []
            try:
                member_displays = list(params.get('成员显示', []) or [])
            except Exception:
                member_displays = []
            try:
                wf = str(getattr(n, 'workflow_name', "") or "").strip()
            except Exception:
                wf = ""
            for i, mt in enumerate(list(members)):
                if str(mt or "").strip() not in LOCAL_SPECS:
                    continue
                try:
                    mid = str(member_ids[i] or "").strip() if i < len(member_ids) else ""
                except Exception:
                    mid = ""
                if not mid or mid in seen:
                    continue

                class _FakeMember:
                    pass
                fake = _FakeMember()
                try:
                    fake.workflow_name = wf
                except Exception:
                    pass
                try:
                    fake.card_id = mid
                except Exception:
                    pass
                try:

                    disp = str(member_displays[i] or "").strip() if i < len(member_displays) else ""
                    fake._display_name = disp or str(mt or "").strip()
                except Exception:
                    pass
                try:
                    folder = self._card_storage_folder_of(fake)
                except Exception:
                    folder = ""
                if folder:
                    out.append((mid, folder))
                    seen.add(mid)
        return out















    def _card_local_folders_of(self, node):
        

        from mainapp.zujian.image_recognition import card_folder_name
        out = []
        try:
            spec_n = str(getattr(getattr(node, 'spec', None), 'name', "") or "").strip()
        except Exception:
            spec_n = ""
        if spec_n in ('图片', '录制'):
            try:
                f = self._card_storage_folder_of(node)
            except Exception:
                f = ""
            if f:
                out.append(f)
            return out
        if spec_n not in ('组合', '顺序'):
            return out
        try:
            params = getattr(node, 'params', {}) or {}
            members = list(params.get('成员', []) or [])
            ids = list(params.get('成员ID', []) or [])
            displays = list(params.get('成员显示', []) or [])
            wf = str(getattr(node, 'workflow_name', "") or "").strip()
        except Exception:
            return out
        for i, mt in enumerate(members):
            if str(mt or "").strip() not in ('图片', '录制'):
                continue
            try:
                mid = str(ids[i] or "").strip() if i < len(ids) else ""
            except Exception:
                mid = ""
            if not mid:
                continue
            class _FakeMember:
                pass
            fake = _FakeMember()
            try:
                fake.workflow_name = wf
            except Exception:
                pass
            try:
                fake.card_id = mid
            except Exception:
                pass
            try:
                disp = str(displays[i] or "").strip() if i < len(displays) else ""
            except Exception:
                disp = ""
            try:
                fake._display_name = disp or str(mt or "").strip()
            except Exception:
                pass
            try:
                f = card_folder_name(fake)
            except Exception:
                f = ""
            if f:
                out.append(f)
        return out

    def build_card_clipboard(self, nodes):
        
        import json as _json
        from copy import deepcopy
        out = []
        base = None
        for node in list(nodes or []):
            try:
                spec_name = str(getattr(getattr(node, 'spec', None), 'name', "") or "").strip()
            except Exception:
                spec_name = ""
            if not spec_name:
                continue
            try:
                p = deepcopy(getattr(node, 'params', {}) or {})
            except Exception:
                p = {}
            if spec_name in ('组合', '顺序'):
                try:
                    p.pop('成员显示', None)
                except Exception:
                    pass
            dx = dy = 0.0
            try:
                pos = node.pos()
                if base is None:
                    base = pos
                else:
                    dx = float(pos.x() - base.x())
                    dy = float(pos.y() - base.y())
            except Exception:
                pass
            out.append({
                'type': spec_name,
                'params': p,
                'annotation': str(getattr(node, '_annotation', "") or ""),
                'dx': dx,
                'dy': dy,
                'src_workflow': str(getattr(node, 'workflow_name', "") or "").strip(),
                'src_folders': self._card_local_folders_of(node),
            })
        if not out:
            return ""
        return _json.dumps({'af_card_clipboard': 1, 'cards': out}, ensure_ascii=False)

    def build_member_card_clipboard(self, comp_node, member_index):
        
        import json as _json
        from copy import deepcopy
        try:
            params = getattr(comp_node, 'params', {}) or {}
            titles = list(params.get('成员', []) or [])
            idx = int(member_index)
            if idx < 0 or idx >= len(titles):
                return ""
            spec_name = str(titles[idx] or "").strip()
            if not spec_name:
                return ""
            settings = list(params.get('成员设置', []) or [])
            member_params = {}
            if idx < len(settings) and isinstance(settings[idx], dict):
                try:
                    member_params = deepcopy(settings[idx])
                except Exception:
                    member_params = dict(settings[idx])
            annos = list(params.get('成员批注', []) or [])
            annotation = str(annos[idx] or "") if idx < len(annos) else ""
            wf = str(getattr(comp_node, 'workflow_name', "") or "").strip()
            src_folders = []
            if spec_name in ('图片', '录制'):
                try:
                    from mainapp.zujian.image_recognition import card_folder_name
                    ids = list(params.get('成员ID', []) or [])
                    displays = list(params.get('成员显示', []) or [])
                    mid = str(ids[idx] or "").strip() if idx < len(ids) else ""
                    disp = str(displays[idx] or "").strip() if idx < len(displays) else ""
                    class _FakeMember:
                        pass
                    fake = _FakeMember()
                    fake.workflow_name = wf
                    fake.card_id = mid
                    fake._display_name = disp or spec_name
                    f = card_folder_name(fake)
                    if f:
                        src_folders.append(f)
                except Exception:
                    pass
        except Exception:
            return ""
        item = {
            'type': spec_name,
            'params': member_params,
            'annotation': annotation,
            'dx': 0.0,
            'dy': 0.0,
            'src_workflow': wf,
            'src_folders': src_folders,
        }
        return _json.dumps({'af_card_clipboard': 1, 'cards': [item]}, ensure_ascii=False)

    @staticmethod
    def _card_local_root(store_name, workflow, folder):
        
        try:
            from PySide6.QtCore import QStandardPaths
            docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        except Exception:
            docs = ""
        return os.path.join(docs or "", 'AF自动化工作流', str(workflow or '未命名工作流'), store_name, str(folder or ""))

    def paste_card_clipboard(self, json_text, pos):
        



        import json as _json
        from copy import deepcopy
        try:
            data = _json.loads(json_text or "")
        except Exception:
            return []
        if not isinstance(data, dict) or data.get('af_card_clipboard') != 1:
            return []
        cards = data.get('cards') or []
        if not isinstance(cards, list) or not cards:
            return []
        wf = str(getattr(self, 'active_workflow_name', "") or "").strip()
        if not wf:
            return []
        base_pos = QPointF(pos) if pos is not None else QPointF(0.0, 0.0)
        new_nodes = []
        for item in cards:
            try:
                spec_name = str(item.get('type', "") or "").strip()
                if spec_name not in NODE_SPECS:
                    continue
                src_params = item.get('params', {}) or {}
                p = deepcopy(src_params) if isinstance(src_params, dict) else {}
                annotation = str(item.get('annotation', "") or "")
                try:
                    dx = float(item.get('dx', 0) or 0)
                    dy = float(item.get('dy', 0) or 0)
                except Exception:
                    dx = dy = 0.0
                src_workflow = str(item.get('src_workflow', "") or "").strip()
                src_folders = list(item.get('src_folders', []) or [])
                if spec_name in ('组合', '顺序'):

                    try:
                        p.pop('成员显示', None)
                    except Exception:
                        pass
                    ids = list(p.get('成员ID', []) or [])
                    if isinstance(ids, list):
                        new_ids = []
                        for mid in ids:
                            mid = str(mid or "").strip()
                            if mid:
                                try:
                                    mid = self.generate_card_id()
                                except Exception:
                                    mid = ""
                            new_ids.append(mid)
                        try:
                            p['成员ID'] = new_ids
                        except Exception:
                            pass
                node = self.add_node(
                    spec_name,
                    QPointF(base_pos.x() + dx, base_pos.y() + dy),
                    wf,
                    initial_params=p,
                    card_id=None,
                    display_name=None,
                )
                if node is None:
                    continue
                if spec_name in ('组合', '顺序'):


                    try:
                        node.set_composition_titles(list(node.params.get('成员', []) or []))
                    except Exception:
                        pass


                    try:
                        node.params.pop('成员显示', None)
                    except Exception:
                        pass
                if annotation:
                    try:
                        node._annotation = annotation
                    except Exception:
                        pass
                self._copy_card_local_files(
                    spec_name, src_params, src_workflow, src_folders, node, p
                )


                try:
                    if isinstance(p, dict):
                        for _k, _v in p.items():
                            node.params[_k] = _v
                except Exception:
                    pass
                try:
                    node.update()
                except Exception:
                    pass
                new_nodes.append(node)
            except Exception:
                continue
        return new_nodes

    def _copy_card_local_files(self, spec_name, src_params, src_workflow, src_folders, new_node, new_params):
        




        try:
            if spec_name == '图片':
                self._copy_image_card_files(src_params, new_node, new_params)
            elif spec_name == '录制':
                self._copy_draft_card_files(src_workflow, src_folders, new_node)
            elif spec_name in ('组合', '顺序'):
                self._copy_composite_member_files(src_workflow, src_folders, new_node, new_params)
        except Exception:
            pass

    def _copy_image_card_files(self, src_params, new_node, new_params):
        
        import shutil
        try:
            from mainapp.zujian.image_recognition import _card_subdir
        except Exception:
            _card_subdir = None
        try:
            imgs = list(src_params.get('图片列表', []) or [])
        except Exception:
            imgs = []
        out = []
        for it in imgs:
            try:
                d = dict(it)
            except Exception:
                continue
            saved = str(d.get('saved_path', "") or "").strip()
            if saved and os.path.isfile(saved):
                if _card_subdir is not None:
                    try:
                        sub = str(d.get('subfolder', "") or "")
                        tdir = _card_subdir(new_node, sub)
                        os.makedirs(tdir, exist_ok=True)
                        dst = os.path.join(tdir, os.path.basename(saved))
                        shutil.copy2(saved, dst)
                        d['saved_path'] = dst
                    except Exception:
                        d['saved_path'] = ""
                else:
                    d['saved_path'] = ""
            else:
                d['saved_path'] = ""
            out.append(d)
        try:
            new_params['图片列表'] = out
        except Exception:
            pass

    def _copy_draft_card_files(self, src_workflow, src_folders, new_node):
        
        import shutil
        try:
            from mainapp.zujian.draft_jslz import card_draft_dir_for
        except Exception:
            return
        src_folder = src_folders[0] if src_folders else ""
        if not src_folder:
            return
        src_dir = self._card_local_root('录制存储', src_workflow, src_folder)
        if not src_dir or not os.path.isdir(src_dir):
            return
        try:
            dst_dir = card_draft_dir_for(new_node)
        except Exception:
            dst_dir = ""
        if not dst_dir or os.path.normcase(dst_dir) == os.path.normcase(src_dir):
            return
        try:
            os.makedirs(dst_dir, exist_ok=True)
            for fn in os.listdir(src_dir):
                s = os.path.join(src_dir, fn)
                if os.path.isfile(s):
                    try:
                        shutil.copy2(s, os.path.join(dst_dir, fn))
                    except Exception:
                        pass
        except Exception:
            pass

    def _copy_composite_member_files(self, src_workflow, src_folders, new_node, new_params):
        

        import shutil
        try:
            from mainapp.zujian.image_recognition import card_folder_name, _card_subdir
        except Exception:
            return
        try:
            members = list(new_params.get('成员', []) or [])
        except Exception:
            members = []
        try:
            new_ids = list(new_params.get('成员ID', []) or [])
        except Exception:
            new_ids = []
        try:
            settings = list(new_params.get('成员设置', []) or [])
        except Exception:
            settings = []
        try:
            wf = str(getattr(new_node, 'workflow_name', "") or "").strip()
        except Exception:
            wf = ""
        folder_idx = 0
        for i, mt in enumerate(members):
            if str(mt or "").strip() not in ('图片', '录制'):
                continue
            if folder_idx >= len(src_folders):
                break
            src_folder = src_folders[folder_idx]
            folder_idx += 1
            try:
                mid = str(new_ids[i] or "").strip() if i < len(new_ids) else ""
            except Exception:
                mid = ""
            if not mid:
                continue
            class _FakeMember:
                pass
            fake = _FakeMember()
            try:
                fake.workflow_name = wf
            except Exception:
                pass
            try:
                fake.card_id = mid
            except Exception:
                pass
            try:
                fake._display_name = str(mt or "").strip()
            except Exception:
                pass
            try:
                new_folder = card_folder_name(fake)
            except Exception:
                new_folder = ""
            if not new_folder:
                continue
            store = '图片存储' if str(mt or "").strip() == '图片' else '录制存储'
            src_root = self._card_local_root(store, src_workflow, src_folder)
            dst_root = self._card_local_root(store, wf, new_folder)
            if src_root and os.path.isdir(src_root):
                try:
                    os.makedirs(dst_root, exist_ok=True)
                    for fn in os.listdir(src_root):
                        s = os.path.join(src_root, fn)
                        t = os.path.join(dst_root, fn)
                        try:
                            if os.path.isdir(s):
                                shutil.copytree(s, t, dirs_exist_ok=True)
                            elif os.path.isfile(s):
                                shutil.copy2(s, t)
                        except Exception:
                            pass
                except Exception:
                    pass

            if str(mt or "").strip() == '图片' and i < len(settings) and isinstance(settings[i], dict):
                try:
                    member_setting = settings[i]
                    imgs = list(member_setting.get('图片列表', []) or [])
                except Exception:
                    imgs = []
                if imgs:
                    new_imgs = []
                    for it in imgs:
                        try:
                            d = dict(it)
                        except Exception:
                            continue
                        saved = str(d.get('saved_path', "") or "").strip()
                        if saved and os.path.isfile(saved):
                            try:
                                sub = str(d.get('subfolder', "") or "")
                                tdir = _card_subdir(fake, sub)
                                os.makedirs(tdir, exist_ok=True)
                                dst = os.path.join(tdir, os.path.basename(saved))
                                shutil.copy2(saved, dst)
                                d['saved_path'] = dst
                            except Exception:
                                d['saved_path'] = ""
                        else:
                            d['saved_path'] = ""
                        new_imgs.append(d)
                    try:
                        member_setting['图片列表'] = new_imgs
                    except Exception:
                        pass

    def snapshot_saved_card_folders(self):
        
        try:
            self.last_saved_card_folders = {
                cid: folder for cid, folder in self._iter_card_folders()
            }
        except Exception:
            self.last_saved_card_folders = {}
        try:
            self._last_saved_workflow_name = str(getattr(self, 'active_workflow_name', "") or "")
        except Exception:
            self._last_saved_workflow_name = ""

    def mark_card_pending_deletion(self, node_item):
        



        if node_item is None:
            return
        try:
            cid = str(getattr(node_item, 'card_id', "") or "").strip()
        except Exception:
            cid = ""
        if not cid:
            return
        try:
            wf = str(getattr(node_item, 'workflow_name', "") or "").strip()
        except Exception:
            wf = ""
        if not wf:
            try:
                wf = str(getattr(self, 'active_workflow_name', "") or "").strip()
            except Exception:
                wf = ""
        if not wf:
            wf = '未命名工作流'
        try:
            disp = str(getattr(node_item, '_display_name', "") or "").strip()
        except Exception:
            disp = ""
        if not disp:
            try:
                disp = str(getattr(getattr(node_item, 'spec', None), 'name', "") or "").strip()
            except Exception:
                disp = ""
        try:
            self.pending_card_deletions[cid] = {
                'workflow_name': wf,
                'display_name': disp,
            }
        except Exception:
            pass

    def mark_member_pending_deletion(self, member_card_id, member_display_name, workflow_name=None):
        




        try:
            cid = str(member_card_id or "").strip()
        except Exception:
            cid = ""
        if not cid:
            return
        try:
            wf = str(workflow_name or "").strip()
        except Exception:
            wf = ""
        if not wf:
            try:
                wf = str(getattr(self, 'active_workflow_name', "") or "").strip()
            except Exception:
                wf = ""
        if not wf:
            wf = '未命名工作流'
        try:
            disp = str(member_display_name or "").strip()
        except Exception:
            disp = ""
        try:
            self.pending_card_deletions[cid] = {
                'workflow_name': wf,
                'display_name': disp,
            }
        except Exception:
            pass

    def mark_composite_member_pending_deletions(self, comp_node):
        


        if comp_node is None:
            return
        try:
            params = getattr(comp_node, 'params', {}) or {}
        except Exception:
            params = {}
        try:
            members = list(params.get('成员', []) or [])
        except Exception:
            members = []
        try:
            member_ids = list(params.get('成员ID', []) or [])
        except Exception:
            member_ids = []
        try:
            member_displays = list(params.get('成员显示', []) or [])
        except Exception:
            member_displays = []
        try:
            wf = str(getattr(comp_node, 'workflow_name', "") or "").strip()
        except Exception:
            wf = ""
        LOCAL_SPECS = {'图片', '录制', '变化'}
        for i, mt in enumerate(list(members)):
            if str(mt or "").strip() not in LOCAL_SPECS:
                continue
            try:
                mid = str(member_ids[i] or "").strip() if i < len(member_ids) else ""
            except Exception:
                mid = ""
            if not mid:
                continue
            try:

                disp = str(member_displays[i] or "").strip() if i < len(member_displays) else ""
                self.mark_member_pending_deletion(mid, disp or str(mt or "").strip(), workflow_name=wf)
            except Exception:
                pass

    def execute_pending_card_deletions(self):
        






        try:
            from mainapp.zujian.image_recognition import cleanup_card_image_storage
        except Exception:
            cleanup_card_image_storage = None
        try:
            from mainapp.zujian.image_recognition import cleanup_card_storage_by_id
        except Exception:
            cleanup_card_storage_by_id = None
        try:
            from mainapp.zujian.draft_jslz import cleanup_card_draft_dir
        except Exception:
            cleanup_card_draft_dir = None
        if not hasattr(self, 'pending_card_deletions'):
            self.pending_card_deletions = {}
        for cid, info in list(self.pending_card_deletions.items()):
            try:
                class _FakeNode:
                    pass
                fake = _FakeNode()
                try:
                    fake.workflow_name = str((info or {}).get('workflow_name', "") or "")
                except Exception:
                    pass
                try:
                    fake.card_id = cid
                except Exception:
                    pass
                try:
                    fake._display_name = str((info or {}).get('display_name', "") or "")
                except Exception:
                    pass
                if cleanup_card_image_storage is not None:
                    try:
                        cleanup_card_image_storage(fake)
                    except Exception:
                        pass
                if cleanup_card_draft_dir is not None:
                    try:
                        cleanup_card_draft_dir(fake)
                    except Exception:
                        pass

                if cleanup_card_storage_by_id is not None:
                    try:
                        cleanup_card_storage_by_id(
                            str((info or {}).get('workflow_name', "") or ""), cid)
                    except Exception:
                        pass
            except Exception:
                pass
        self.pending_card_deletions = {}

    def clear_pending_card_deletions(self):
        
        try:
            self.pending_card_deletions = {}
        except Exception:
            pass

    def cleanup_unsaved_card_folders(self):
        






        from mainapp.zujian.image_recognition import cleanup_card_image_storage
        from mainapp.zujian.draft_jslz import cleanup_card_draft_dir
        if not hasattr(self, 'last_saved_card_folders'):
            self.last_saved_card_folders = {}
        saved = dict(self.last_saved_card_folders)
        if not saved:
            for cid, folder in list(self._iter_card_folders() or []):
                try:
                    class _FakeNode:
                        pass
                    fake = _FakeNode()
                    try:
                        fake.workflow_name = str(getattr(self, 'active_workflow_name', "") or "")
                    except Exception:
                        pass
                    try:
                        fake.card_id = cid
                    except Exception:
                        pass
                    try:
                        fake._display_name = folder.rsplit('_', 1)[0]
                    except Exception:
                        pass
                    try:
                        cleanup_card_image_storage(fake)
                    except Exception:
                        pass
                    try:
                        cleanup_card_draft_dir(fake)
                    except Exception:
                        pass
                except Exception:
                    pass
            self.last_saved_card_folders = {}
            self.clear_pending_card_deletions()
            return
        current = {cid: folder for cid, folder in self._iter_card_folders()}
        for cid in current.keys():
            if cid not in saved:
                try:
                    class _FakeNode:
                        pass
                    fake = _FakeNode()
                    try:
                        fake.workflow_name = str(getattr(self, 'active_workflow_name', "") or "")
                    except Exception:
                        pass
                    try:
                        fake.card_id = cid
                    except Exception:
                        pass
                    try:
                        fake._display_name = current[cid].rsplit('_', 1)[0]
                    except Exception:
                        pass
                    try:
                        cleanup_card_image_storage(fake)
                    except Exception:
                        pass
                    try:
                        cleanup_card_draft_dir(fake)
                    except Exception:
                        pass
                except Exception:
                    pass
        for cid, old_folder in saved.items():
            cur_folder = current.get(cid)
            if cur_folder and cur_folder != old_folder:
                try:
                    docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
                    wf = str(getattr(self, '_last_saved_workflow_name', "") or "").strip() or '未命名工作流'
                    base = os.path.join(docs, 'AF自动化工作流', wf, '图片存储')
                    old_root = os.path.join(base, old_folder)
                    new_root = os.path.join(base, cur_folder)
                    if os.path.isdir(old_root) and not os.path.exists(new_root):
                        import shutil
                        shutil.move(old_root, new_root)
                except Exception:
                    pass
        self.last_saved_card_folders = {}
        self.clear_pending_card_deletions()

    def generate_card_id(self):
        chars = string.ascii_uppercase + string.digits
        for _ in range(200):
            cid = ''.join(secrets.choice(chars) for _ in range(4))
            if cid not in self.used_card_ids:
                self.used_card_ids.add(cid)
                return cid
        raise RuntimeError('无法生成唯一卡片ID')

    def _iter_nodes_for_overlap_check(self, workflow_name=None):
        wf = ""
        try:
            wf = str(workflow_name or "").strip()
        except Exception:
            wf = ""
        if not wf:
            try:
                wf = str(getattr(self, 'active_workflow_name', "") or "").strip()
            except Exception:
                wf = ""
        for n in list(getattr(self, 'nodes', {}).values()):
            if wf:
                try:
                    n_wf = str(getattr(n, 'workflow_name', "") or "").strip()
                except Exception:
                    n_wf = ""
                if n_wf != wf:
                    continue
            yield n

    def _find_non_overlapping_node_pos(self, node, desired_pos, workflow_name=None):
        try:
            br = node.boundingRect()
            w = float(br.width())
            h = float(br.height())
        except Exception:
            w = 160.0
            h = 100.0

        try:
            x0 = float(desired_pos.x())
            y0 = float(desired_pos.y())
        except Exception:
            x0 = 0.0
            y0 = 0.0

        pad = 12.0

        def cand_rect(px, py):
            return QRectF(float(px), float(py), float(w), float(h))

        def overlaps(px, py):
            r = cand_rect(px, py)
            for other in self._iter_nodes_for_overlap_check(workflow_name):
                try:
                    rr = other.sceneBoundingRect()
                except Exception:
                    continue
                if r.intersects(rr.adjusted(-pad, -pad, pad, pad)):
                    return True
            return False

        if not overlaps(x0, y0):
            return QPointF(x0, y0)

        try:
            step = float(getattr(self, 'grid_step', 40) or 40)
        except Exception:
            step = 40.0
        step = max(12.0, min(80.0, step))

        max_r = 60
        for r in range(1, max_r + 1):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if (abs(dx) != r) and (abs(dy) != r):
                        continue
                    px = x0 + float(dx) * step
                    py = y0 + float(dy) * step
                    if not overlaps(px, py):
                        return QPointF(px, py)
        return QPointF(x0, y0)

    def _get_fast_place_position(self, workflow_name, view):
        wf = str(workflow_name or '_default_')
        count = self._fast_place_counters.get(wf, 0)
        self._fast_place_counters[wf] = count + 1
        try:
            vp_rect = view.viewport().rect()
            tl = view.mapToScene(QPoint(0, 0))
            br = view.mapToScene(QPoint(vp_rect.width(), 0))
            visible_w = abs(br.x() - tl.x())
        except Exception:
            tl = QPointF(0, 0)
            visible_w = 800
        step_x = 180.0
        step_y = 130.0
        cols = max(1, int(visible_w // step_x))
        col = count % cols
        row = count // cols
        return QPointF(tl.x() + col * step_x + 10, tl.y() + row * step_y + 10)

    def _rebuild_input_port_bins(self):
        bins = {}
        size = float(getattr(self, '_input_port_bin_size', 220.0) or 220.0)
        for node in list(getattr(self, 'nodes', {}).values()):
            try:
                ports = list(getattr(node, 'inputs', []) or [])
            except Exception:
                ports = []
            for _nm, p in ports:
                if p is None:
                    continue
                try:
                    pos = p.scenePos()
                except Exception:
                    continue
                try:
                    key = (int(float(pos.x()) // size), int(float(pos.y()) // size))
                except Exception:
                    continue
                bins.setdefault(key, []).append(p)
        self._input_port_bins = bins
        self._input_port_bins_ready = True

    def iter_input_ports_near(self, scene_pos, radius):
        if not getattr(self, '_input_port_bins_ready', False):
            try:
                self._rebuild_input_port_bins()
            except Exception:
                self._input_port_bins = {}
                self._input_port_bins_ready = True
        bins = getattr(self, '_input_port_bins', None) or {}
        size = float(getattr(self, '_input_port_bin_size', 220.0) or 220.0)
        try:
            cx = int(float(scene_pos.x()) // size)
            cy = int(float(scene_pos.y()) // size)
        except Exception:
            cx, cy = 0, 0
        try:
            r_cells = int(float(radius) // size) + 1
        except Exception:
            r_cells = 1
        for ix in range(cx - r_cells, cx + r_cells + 1):
            for iy in range(cy - r_cells, cy + r_cells + 1):
                for p in list(bins.get((ix, iy), []) or []):
                    if p is not None and getattr(p, 'port_type', None) == 'input':
                        yield p

    def set_edge_straight(self, on: bool):
        self.edge_straight = bool(on)
        try:
            for e in list(getattr(self, 'edges', []) or []):
                try:
                    e.update_path()
                    e.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            pe = getattr(self, 'pending_edge', None)
            if pe is not None and hasattr(pe, 'update_path'):
                pe.update_path()
        except Exception:
            pass

    def set_panning(self, on: bool):
        self.is_panning = bool(on)
        if not self.is_panning:
            return
        try:
            for it in list(getattr(self, '_hovered_nodes', set()) or []):
                try:
                    it.hovered = False
                    it.update()
                except Exception:
                    pass
            try:
                self._hovered_nodes = set()
            except Exception:
                pass
            try:
                self._hovered_ports = set()
            except Exception:
                pass
            for n in list(getattr(self, 'nodes', {}).values()):
                try:
                    for _, p in list(getattr(n, 'inputs', []) or []):
                        if getattr(p, 'hovered', False):
                            p.hovered = False
                            p.update()
                    for _, p in list(getattr(n, 'outputs', []) or []):
                        if getattr(p, 'hovered', False):
                            p.hovered = False
                            p.update()
                except Exception:
                    pass
        except Exception:
            pass

    def set_low_detail(self, on: bool):
        on = bool(on)
        if bool(getattr(self, 'low_detail', False)) == on:
            return
        self.low_detail = on
        try:
            if self.anim_timer.isActive():
                self.anim_timer.stop()
        except Exception:
            pass
        try:
            self.pulse_phase = 0.0
        except Exception:
            pass
        try:
            for n in list(getattr(self, '_hovered_nodes', set()) or []):
                try:
                    n.hovered = False
                    n.pulse_active = False
                    n.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._hovered_nodes = set()
            self._hovered_ports = set()
            self._last_active_nodes = set()
            self._last_active_ports = set()
            if hasattr(self, '_last_flow_edges'):
                self._last_flow_edges = set()
        except Exception:
            pass
        try:
            for n in list(getattr(self, 'nodes', {}).values()):
                try:
                    if hasattr(n, 'set_low_detail'):
                        n.set_low_detail(on)
                except Exception:
                    pass
                try:
                    for _, p in list(getattr(n, 'inputs', []) or []):
                        p.pulse_active = False
                        p.hovered = False
                        p.update()
                    for _, p in list(getattr(n, 'outputs', []) or []):
                        p.pulse_active = False
                        p.hovered = False
                        p.update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for g in list(getattr(self, 'groups', {}).values()):
                try:
                    if hasattr(g, 'set_low_detail'):
                        g.set_low_detail(on)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.update()
        except Exception:
            pass

    def _can_connect_ports(self, start_port, end_port):
        if start_port is None or end_port is None:
            return False, '端口无效'
        if getattr(start_port, 'port_type', None) != 'output':
            return False, '起点必须是输出端口'
        if getattr(end_port, 'port_type', None) != 'input':
            return False, '终点必须是输入端口'
        sp = str(getattr(start_port, 'name', "") or "")
        ep = str(getattr(end_port, 'name', "") or "")

        if ep == '入口':
            if sp in {'启动','出口', '正则', '负则'}:
                return True, None
            return False, '入口只接受启动/出口/正则/负则'

        if ep == '循环':




            if sp not in {'出口', '正则', '负则'}:
                return False, '循环入口只能连接出口/正则/负则'
            return True, None

        in_col = _semantic_color(ep)
        out_col = _semantic_color(sp)
        if in_col is None or out_col is None:
            return False, '端口类型不支持连接'
        try:
            if QColor(in_col).rgba() != QColor(out_col).rgba():
                return False, '入口只能接受同色出口连线'
        except Exception:
            return False, '入口只能接受同色出口连线'
        return True, None

    def _standalone_display_name(self, node_item):
        


        try:
            spec_n = str(getattr(getattr(node_item, 'spec', None), 'name', "") or "").strip()
        except Exception:
            spec_n = ""
        try:
            disp = str(getattr(node_item, '_display_name', "") or "").strip()
        except Exception:
            disp = ""
        if disp and disp != spec_n:
            return disp
        return ""

    def merge_recognition_nodes(self, a, b):
        try:
            recs = {'颜色', '图片', 'OCR', '变化'}
            if getattr(a.spec, 'name', "") not in recs or getattr(b.spec, 'name', "") not in recs:
                return False
            pos = (a.pos() + b.pos()) * 0.5
            titles = [getattr(a.spec, 'name', ""), getattr(b.spec, 'name', "")]
            displays = [self._standalone_display_name(a), self._standalone_display_name(b)]
            try:
                a_params = dict(getattr(a, 'params', {}) or {})
            except Exception:
                a_params = {}
            try:
                b_params = dict(getattr(b, 'params', {}) or {})
            except Exception:
                b_params = {}

            for _, p in list(a.inputs) + list(a.outputs):
                if p.edges:
                    return False
            for _, p in list(b.inputs) + list(b.outputs):
                if p.edges:
                    return False
            for _, p in a.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in a.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = [str(getattr(a, 'card_id', "") or ""), str(getattr(b, 'card_id', "") or "")]
            self.removeItem(a)
            self.nodes.pop(a.node_id, None)
            self.removeItem(b)
            self.nodes.pop(b.node_id, None)
            n = self.add_node('组合', pos, getattr(a, 'workflow_name', None) or getattr(b, 'workflow_name', None))
            if n:
                n.params['成员'] = titles
                n.params['成员ID'] = member_ids
                n.params['成员显示'] = displays
                try:
                    n.params['成员设置'] = [a_params, b_params]
                except Exception:
                    pass

                try:
                    n.params['成员批注'] = [
                        str(getattr(a, '_annotation', "") or "").strip(),
                        str(getattr(b, '_annotation', "") or "").strip(),
                    ]
                except Exception:
                    pass
                n.set_composition_titles(titles)
                try:
                    n.update()
                except Exception:
                    pass
                try:
                    self.recompute_branch_codes()
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def merge_recognition_into_composite(self, comp, rec):
        try:
            if getattr(comp.spec, 'name', "") != '组合':
                return False
            recs = {'颜色', '图片', 'OCR', '变化'}
            if getattr(rec.spec, 'name', "") not in recs:
                return False


            rec_has_edges = any(p.edges for _, p in list(rec.inputs) + list(rec.outputs))
            if rec_has_edges:
                return False
            titles = list(comp.params.get('成员', []))
            titles.append(getattr(rec.spec, 'name', ""))
            try:
                settings = comp.params.get('成员设置', [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            if len(settings) > len(titles) - 1:
                settings = list(settings[: len(titles) - 1])
            while len(settings) < len(titles) - 1:
                settings.append({})
            try:
                settings.append(dict(getattr(rec, 'params', {}) or {}))
            except Exception:
                settings.append({})
            try:
                if str(getattr(rec.spec, 'name', "") or "") == '图片':
                    used = set()
                    for mp in list(settings or []):
                        if not isinstance(mp, dict):
                            continue
                        try:
                            v = int(mp.get('图片条件序号', 0) or 0)
                        except Exception:
                            v = 0
                        if v >= 1:
                            used.add(int(v))
                    from mainapp.zujian.image_recognition import ensure_image_condition_storage
                    ensure_image_condition_storage(comp, member_params=settings[-1], reserved_indices=used)
            except Exception:
                pass
            for _, p in rec.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in rec.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = list(comp.params.get('成员ID', []))
            while len(member_ids) < len(titles) - 1:
                member_ids.append("")
            member_ids.append(str(getattr(rec, 'card_id', "") or ""))

            displays = list(comp.params.get('成员显示', []) or [])
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles) - 1:
                displays.append("")
            displays.append(self._standalone_display_name(rec))
            self.removeItem(rec)
            self.nodes.pop(rec.node_id, None)
            comp.params['成员'] = titles
            comp.params['成员ID'] = member_ids
            comp.params['成员显示'] = displays
            try:
                comp.params['成员设置'] = settings
            except Exception:
                pass

            try:
                annos = list(comp.params.get('成员批注', []) or [])
                annos.append(str(getattr(rec, '_annotation', "") or "").strip())
                comp.params['成员批注'] = annos
            except Exception:
                pass
            comp.set_composition_titles(titles)
            try:
                comp.update()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def merge_action_nodes(self, a, b):
        try:
            acts = {'系统', '键盘', '鼠标', '延迟'}
            if getattr(a.spec, 'name', "") not in acts or getattr(b.spec, 'name', "") not in acts:
                return False
            pos = (a.pos() + b.pos()) * 0.5
            titles = [getattr(a.spec, 'name', ""), getattr(b.spec, 'name', "")]
            displays = [self._standalone_display_name(a), self._standalone_display_name(b)]
            try:
                a_params = dict(getattr(a, 'params', {}) or {})
            except Exception:
                a_params = {}
            try:
                b_params = dict(getattr(b, 'params', {}) or {})
            except Exception:
                b_params = {}

            for _, p in list(a.inputs) + list(a.outputs):
                if p.edges:
                    return False
            for _, p in list(b.inputs) + list(b.outputs):
                if p.edges:
                    return False
            for _, p in a.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in a.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in b.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = [str(getattr(a, 'card_id', "") or ""), str(getattr(b, 'card_id', "") or "")]
            self.removeItem(a)
            self.nodes.pop(a.node_id, None)
            self.removeItem(b)
            self.nodes.pop(b.node_id, None)
            n = self.add_node('顺序', pos, getattr(a, 'workflow_name', None) or getattr(b, 'workflow_name', None))
            if n:
                n.params['成员'] = titles
                n.params['成员ID'] = member_ids
                n.params['成员显示'] = displays
                try:
                    n.params['成员设置'] = [a_params, b_params]
                except Exception:
                    pass

                try:
                    n.params['成员批注'] = [
                        str(getattr(a, '_annotation', "") or "").strip(),
                        str(getattr(b, '_annotation', "") or "").strip(),
                    ]
                except Exception:
                    pass
                n.set_composition_titles(titles)
                try:
                    n.update()
                except Exception:
                    pass
                try:
                    self.recompute_branch_codes()
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def merge_action_into_composite(self, comp, act):
        try:
            if getattr(comp.spec, 'name', "") != '顺序':
                return False
            acts = {'系统', '键盘', '鼠标', '延迟'}
            if getattr(act.spec, 'name', "") not in acts:
                return False


            act_has_edges = any(p.edges for _, p in list(act.inputs) + list(act.outputs))
            if act_has_edges:
                return False
            titles = list(comp.params.get('成员', []))
            titles.append(getattr(act.spec, 'name', ""))
            try:
                settings = comp.params.get('成员设置', [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            if len(settings) > len(titles) - 1:
                settings = list(settings[: len(titles) - 1])
            while len(settings) < len(titles) - 1:
                settings.append({})
            try:
                settings.append(dict(getattr(act, 'params', {}) or {}))
            except Exception:
                settings.append({})
            for _, p in act.inputs:
                for e in list(p.edges):
                    self.delete_edge(e)
            for _, p in act.outputs:
                for e in list(p.edges):
                    self.delete_edge(e)

            member_ids = list(comp.params.get('成员ID', []))
            while len(member_ids) < len(titles) - 1:
                member_ids.append("")
            member_ids.append(str(getattr(act, 'card_id', "") or ""))

            displays = list(comp.params.get('成员显示', []) or [])
            if not isinstance(displays, list):
                displays = []
            while len(displays) < len(titles) - 1:
                displays.append("")
            displays.append(self._standalone_display_name(act))
            self.removeItem(act)
            self.nodes.pop(act.node_id, None)
            comp.params['成员'] = titles
            comp.params['成员ID'] = member_ids
            comp.params['成员显示'] = displays
            try:
                comp.params['成员设置'] = settings
            except Exception:
                pass

            try:
                annos = list(comp.params.get('成员批注', []) or [])
                annos.append(str(getattr(act, '_annotation', "") or "").strip())
                comp.params['成员批注'] = annos
            except Exception:
                pass
            comp.set_composition_titles(titles)
            try:
                comp.update()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def split_composite_two(self, comp):
        try:
            if getattr(comp.spec, 'name', "") not in {'组合', '顺序'}:
                return False
            titles = list(comp.params.get('成员', []))
            if len(titles) != 2:
                return False
            try:
                settings = comp.params.get('成员设置', [])
            except Exception:
                settings = []
            if not isinstance(settings, list):
                settings = []
            if len(settings) < 2:
                settings = list(settings) + [{} for _ in range(2 - len(settings))]
            if len(settings) > 2:
                settings = list(settings[:2])
            pos = comp.pos()
            wf = getattr(comp, 'workflow_name', None)

            member_ids = list(comp.params.get('成员ID', []))

            try:
                for _, p in list(getattr(comp, 'inputs', []) or []):
                    for e in list(getattr(p, 'edges', []) or []):
                        self.delete_edge(e)
                for _, p in list(getattr(comp, 'outputs', []) or []):
                    for e in list(getattr(p, 'edges', []) or []):
                        self.delete_edge(e)
            except Exception:
                pass
            self.removeItem(comp)
            self.nodes.pop(comp.node_id, None)
            p1 = pos + QPointF(-26, 0)
            p2 = pos + QPointF(26, 0)
            p1_params = settings[0] if isinstance(settings[0], dict) else None
            p2_params = settings[1] if isinstance(settings[1], dict) else None
            saved_displays = list(comp.params.get('成员显示', []) or [])
            d1 = str(saved_displays[0] or "").strip() if len(saved_displays) > 0 else ""
            d2 = str(saved_displays[1] or "").strip() if len(saved_displays) > 1 else ""
            n1 = self.add_node(
                titles[0], p1, wf, initial_params=p1_params,
                card_id=(str(member_ids[0] or "").strip() if member_ids and member_ids[0] else None),
                display_name=d1 or None,
            )
            n2 = self.add_node(
                titles[1], p2, wf, initial_params=p2_params,
                card_id=(str(member_ids[1] or "").strip() if len(member_ids) > 1 and member_ids[1] else None),
                display_name=d2 or None,
            )
            try:
                if n1 and isinstance(settings[0], dict):
                    n1.params.update(dict(settings[0]))
                if n2 and isinstance(settings[1], dict):
                    n2.params.update(dict(settings[1]))

                member_annos = list(comp.params.get('成员批注', []) or [])
                if n1 and len(member_annos) > 0 and member_annos[0]:
                    n1._annotation = str(member_annos[0] or "").strip()
                if n2 and len(member_annos) > 1 and member_annos[1]:
                    n2._annotation = str(member_annos[1] or "").strip()
                if n1:
                    n1.update()
                if n2:
                    n2.update()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            return True
        except Exception:
            return False

    def add_node(self, spec_name, pos, workflow_name=None, initial_params=None, card_id=None, display_name=None):
        spec = NODE_SPECS.get(spec_name)
        if not spec:
            return None
        node = NodeItem(self.next_id, spec)
        self.next_id += 1


        saved_cid = str(card_id or "").strip() if card_id else ""
        if saved_cid:
            node.card_id = saved_cid
            try:
                self.used_card_ids.add(saved_cid)
            except Exception:
                pass
        else:
            node.card_id = self.generate_card_id()

        saved_dn = str(display_name or "").strip() if display_name else ""
        if saved_dn:
            node._display_name = saved_dn
            try:
                node.title_item.setText(node.effective_title())
            except Exception:
                pass
        node.setPos(pos)
        node.workflow_name = workflow_name
        try:
            if isinstance(initial_params, dict) and initial_params:
                try:
                    node.params.update(dict(initial_params))
                except Exception:
                    try:
                        node.params = dict(initial_params)
                    except Exception:
                        pass
        except Exception:
            pass
        self.addItem(node)
        if isinstance(initial_params, dict) and initial_params:
            try:
                node.update()
            except Exception:
                pass
        try:
            node.setPos(self._find_non_overlapping_node_pos(node, pos, workflow_name))
        except Exception:
            pass
        self.nodes[node.node_id] = node
        try:
            node.refresh_loop_param_label()
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()
        if spec_name in ('图片', '变化'):
            try:
                from mainapp.zujian.image_recognition import (
                    ensure_card_image_storage,
                    card_folder_name,
                )
                ensure_card_image_storage(node)
                try:
                    node.params['图片存储子文件夹'] = card_folder_name(node)
                except Exception:
                    pass
            except Exception:
                pass
        elif spec_name == '录制':
            try:
                from mainapp.zujian.draft_jslz import card_draft_dir_for


                try:
                    d = card_draft_dir_for(node)
                except Exception:
                    d = ""
            except Exception:
                pass


        try:
            if (spec_name in {'图片', '录制', '变化'}
                    and hasattr(self, 'pending_card_deletions')
                    and node.card_id in self.pending_card_deletions):
                del self.pending_card_deletions[node.card_id]
        except Exception:
            pass
        return node

    def start_connection(self, port):
        try:
            if getattr(self, 'engine_locked', False):
                return False
        except Exception:
            pass
        if port.port_type != 'output':
            return
        try:
            self._rebuild_input_port_bins()
        except Exception:
            pass
        self.pending_start_port = port
        self.pending_edge = EdgeItem(port)
        try:

            self.pending_edge.setZValue(200)
        except Exception:
            pass
        try:
            if port.branch_id is not None:
                self.pending_edge.set_branch_index(port.branch_id)
            else:
                self.pending_edge.set_branch_index(len(port.edges) + 1)
            
        except Exception:
            pass
        self.addItem(self.pending_edge)

    def update_pending_edge(self, scene_pos):
        if not self.pending_edge:
            return
        self.pending_edge.update_path_to(scene_pos)

    def finish_connection(self, port):
        self._last_connection_reason = None
        if not self.pending_edge or not self.pending_start_port:
            return False
        if port is None or port.port_type != 'input':
            self.removeItem(self.pending_edge)
            self.pending_edge = None
            self.pending_start_port = None
            return False
        ok, reason = self._can_connect_ports(self.pending_start_port, port)
        if not ok:
            self.removeItem(self.pending_edge)
            self.pending_edge = None
            self.pending_start_port = None
            self._last_connection_reason = reason
            return False
        try:
            if self.pending_edge.branch_index <= 0:
                self.pending_edge.set_branch_index(len(self.pending_start_port.edges) + 1)
        except Exception:
            pass
        self.pending_edge.set_end_port(port)
        try:
            self.pending_edge.setZValue(-2)
        except Exception:
            pass
        self.edges.append(self.pending_edge)
        self.pending_start_port.edges.append(self.pending_edge)
        port.edges.append(self.pending_edge)
        try:
            for p in (self.pending_edge.start_port, self.pending_edge.end_port):
                if p is not None and hasattr(p, 'recalc_return_connection'):
                    p.recalc_return_connection()
                if p is not None and hasattr(p, 'recalc_connection_state'):
                    p.recalc_connection_state()
        except Exception:
            pass
        try:
            port.branch_id = self.pending_edge.branch_index
            for _, op in port.node.outputs:
                op.branch_id = port.branch_id
                for e in op.edges:
                    e.set_branch_index(port.branch_id)
                    e.update()
        except Exception:
            pass
        try:
            self.pending_start_port.node.update()
            port.node.update()
        except Exception:
            pass
        created_edge = self.pending_edge
        self.pending_edge = None
        self.pending_start_port = None
        try:
            self.recompute_branch_codes()
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()






        if created_edge is not None and str(getattr(port, 'name', "") or "") == '循环':
            try:
                if str(getattr(created_edge.start_port, 'name', "") or "") in {
                        '出口', '正则', '负则'}:
                    from PySide6.QtCore import QTimer
                    QTimer.singleShot(0, lambda e=created_edge: self._open_loop_settings(e, is_new=True))
            except Exception:
                pass
        return True

    def _loop_term_candidates(self, exclude_node=None):
        




        type_keys = {
            '图片': 'loop_term_image', 'OCR': 'loop_term_ocr',
            '颜色': 'loop_term_color', '变化': 'loop_term_change',
            '组合': 'loop_term_group',
        }
        try:
            from mainapp.zujian.lang_table import current_lang
            _zh = str(current_lang() or "").startswith('zh')
        except Exception:
            _zh = True
        out = []
        try:


            for n in list(self.nodes.values() or []):
                try:
                    tname = str(getattr(getattr(n, 'spec', None), 'name', "") or "")
                except Exception:
                    tname = ""
                if tname not in ('图片', 'OCR', '颜色', '变化', '组合'):
                    continue
                if exclude_node is not None and n is exclude_node:
                    continue
                try:
                    nid = str(getattr(n, 'node_id', "") or "")
                except Exception:
                    nid = ""
                if not nid:
                    continue
                try:
                    disp = str(getattr(n, '_display_name', "") or "").strip()
                except Exception:
                    disp = ""
                base = disp if disp and disp != tname else L(type_keys.get(tname, 'loop_term_change'))
                # 括号里挂的必须是**卡片ID** (画布节点右上角那串, 如 G546), 不能是
                # 内部节点序号 —— 序号用户根本对不上是哪张卡。
                # 值仍然是 node_id: 引擎按 node_id 找终止侦测卡 (见 loop_settings_dialog)。
                try:
                    cid = str(getattr(n, 'card_id', "") or "").strip()
                except Exception:
                    cid = ""
                mark = cid or nid
                paren = ('（', '）') if _zh else (' (', ')')
                label = f"{base}{paren[0]}{mark}{paren[1]}"
                out.append((nid, label))
        except Exception:
            out = []
        return out

    @staticmethod
    def _loop_edge_source_label(edge):
        


        try:
            sp = getattr(edge, 'start_port', None)
            src_node = getattr(sp, 'node', None)
            src_name = ""
            if src_node is not None:
                disp = str(getattr(src_node, '_display_name', "") or "").strip()
                tname = str(getattr(getattr(src_node, 'spec', None), 'name', "") or "")
                src_name = disp or tname or '?'
            port_name = str(getattr(sp, 'name', "") or "")
            cfg = dict((getattr(edge, 'params', None) or {}).get('循环设置') or {})
            mode = str(cfg.get('方式') or "")
            try:
                value = int(float(cfg.get('值') or 0))
            except (TypeError, ValueError):
                value = 0
            suffix = ""
            if mode in ('次数', '时长') and value > 0:
                suffix = f"({value}{'次' if mode == '次数' else '秒'})"
            base = src_name or '?'
            if port_name and port_name in ('正则', '负则', '出口'):
                base += f"·{port_name}"
            base += suffix
            return base
        except Exception:
            return ""

    def _open_loop_settings(self, edge=None, is_new=False, node=None):
        










        try:
            from mainapp.zujian.loop_settings_dialog import (
                LoopSettingsDialog, load_loop_settings, load_term_settings,
                save_loop_settings,
            )
        except Exception:
            return
        if node is None:
            node = edge.end_port.node if edge is not None else None
        if node is None:
            return

        loop_edges = []
        try:
            for _, _p in list(getattr(node, 'inputs', []) or []):
                if str(getattr(_p, 'name', "") or "") != '循环':
                    continue
                for _e in list(getattr(_p, 'edges', []) or []):
                    if _e not in loop_edges:
                        loop_edges.append(_e)
                break
        except Exception:
            loop_edges = []
        if edge is not None:

            loop_edges = [edge]

        groups = []
        if loop_edges:
            for _le in loop_edges:
                if not (getattr(_le, 'params', None) or {}).get('循环设置'):

                    mode, value, force = load_loop_settings(node)
                    term_on, term_node_id, _tl = load_term_settings(node)
                else:
                    mode, value, force = load_loop_settings(_le)
                    term_on, term_node_id, _tl = load_term_settings(_le)
                groups.append({
                    'target': _le,
                    'label': L('loop_source_fmt').format(
                        source=self._loop_edge_source_label(_le)),
                    'mode': mode, 'value': value, 'force': force,
                    'term_enabled': term_on, 'term_node_id': term_node_id,
                })
        else:
            mode, value, force = load_loop_settings(node)
            term_on, term_node_id, _tl = load_term_settings(node)
            groups.append({
                'target': node,
                'label': L('loop_node_default'),
                'mode': mode, 'value': value, 'force': force,
                'term_enabled': term_on, 'term_node_id': term_node_id,
            })
        view = None
        try:
            _views = self.views()
            if _views:
                view = _views[0]
        except Exception:
            view = None
        try:
            parent = view.window() if view is not None else None
        except Exception:
            parent = None
        try:
            dlg = LoopSettingsDialog(
                parent,
                groups=[{k: v for k, v in g.items() if k != 'target'} for g in groups],
                candidates=self._loop_term_candidates(exclude_node=node),
            )
            if dlg.exec() == LoopSettingsDialog.Accepted:
                results = dlg.result_groups()
                for g, r in zip(groups, results):
                    save_loop_settings(g['target'], r['mode'], r['value'],
                                       r['force'],
                                       term_enabled=r['term_enabled'],
                                       term_node_id=r['term_node_id'],
                                       term_label=r['term_label'])
                try:
                    node.update()
                except Exception:
                    pass
                try:
                    node.refresh_loop_param_label()
                except Exception:
                    pass

                try:
                    for _v in self.views():
                        if hasattr(_v, '_request_full_refresh'):
                            _v._request_full_refresh()
                except Exception:
                    pass
                if self._dirty_callback:
                    self._dirty_callback()
            elif is_new:
                self._remove_edge_item(edge)
        except Exception:
            pass

    def _remove_edge_item(self, edge):
        
        try:
            for p in (edge.start_port, edge.end_port):
                try:
                    if p is not None and edge in p.edges:
                        p.edges.remove(edge)
                except Exception:
                    pass
            if edge in self.edges:
                self.edges.remove(edge)
            self.removeItem(edge)

            try:
                ep = getattr(edge, 'end_port', None)
                if ep is not None and str(getattr(ep, 'name', "") or "") == '循环':
                    _hn = getattr(ep, 'node', None)
                    if _hn is not None and hasattr(_hn, 'refresh_loop_param_label'):
                        _hn.refresh_loop_param_label()
            except Exception:
                pass
            try:
                self.recompute_branch_codes()
            except Exception:
                pass
            if self._dirty_callback:
                self._dirty_callback()
        except Exception:
            pass

    def remove_selected(self):
        try:
            self._recompute_suspend = int(getattr(self, '_recompute_suspend', 0) or 0) + 1
        except Exception:
            self._recompute_suspend = 1
        try:
            for item in list(self.selectedItems()):
                if isinstance(item, GroupFrameItem):
                    try:
                        if hasattr(item, 'begin_delete_cascade'):
                            item.begin_delete_cascade()
                    except Exception:
                        pass
                    try:
                        self.ungroup(item.group_id)
                    except Exception:
                        pass
                    continue
                if isinstance(item, NodeItem):
                    try:
                        spec_n = str(getattr(getattr(item, 'spec', None), 'name', "") or "").strip()
                    except Exception:
                        spec_n = ""
                    if spec_n in {'图片', '录制', '变化'}:






                        try:
                            self.mark_card_pending_deletion(item)
                        except Exception:
                            pass
                    elif spec_n in {'组合', '顺序'}:



                        try:
                            self.mark_composite_member_pending_deletions(item)
                        except Exception:
                            pass
                    for _, p in item.inputs:
                        for e in list(p.edges):
                            self.delete_edge(e)
                    for _, p in item.outputs:
                        for e in list(p.edges):
                            self.delete_edge(e)
                    try:
                        if item.card_id and item.card_id in self.used_card_ids:
                            self.used_card_ids.discard(item.card_id)
                    except Exception:
                        pass
                    self.removeItem(item)
                    self.nodes.pop(item.node_id, None)
                    try:
                        if hasattr(self, 'notify_node_removed'):
                            self.notify_node_removed(item.node_id)
                    except Exception:
                        pass
                elif isinstance(item, EdgeItem):
                    self.delete_edge(item)
        finally:
            try:
                self._recompute_suspend = max(0, int(getattr(self, '_recompute_suspend', 0) or 0) - 1)
            except Exception:
                self._recompute_suspend = 0
        try:
            self.recompute_branch_codes()
        except Exception:
            pass
        try:
            wf = str(getattr(self, 'active_workflow_name', "") or "")
            if wf and not any(getattr(n, 'workflow_name', None) == wf for n in self.nodes.values()):
                self._fast_place_counters[wf] = 0
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()

    def delete_edge(self, edge):
        if edge in self.edges:
            self.edges.remove(edge)
        sp = getattr(edge, 'start_port', None)
        ep = getattr(edge, 'end_port', None)
        if edge.start_port:
            if edge in edge.start_port.edges:
                edge.start_port.edges.remove(edge)
        if edge.end_port:
            if edge in edge.end_port.edges:
                edge.end_port.edges.remove(edge)
        self.removeItem(edge)
        try:
            for p in (sp, ep):
                if p is not None and hasattr(p, 'recalc_return_connection'):
                    p.recalc_return_connection()
                if p is not None and hasattr(p, 'recalc_connection_state'):
                    p.recalc_connection_state()
        except Exception:
            pass
        try:
            if edge.start_port and edge.start_port.node:
                edge.start_port.node.update()
            if edge.end_port and edge.end_port.node:
                edge.end_port.node.update()
        except Exception:
            pass

        try:
            if ep is not None and str(getattr(ep, 'name', "") or "") == '循环':
                _hn = getattr(ep, 'node', None)
                if _hn is not None and hasattr(_hn, 'refresh_loop_param_label'):
                    _hn.refresh_loop_param_label()
        except Exception:
            pass
        try:
            if int(getattr(self, '_recompute_suspend', 0) or 0) <= 0:
                self.recompute_branch_codes()
        except Exception:
            pass
        if self._dirty_callback:
            self._dirty_callback()

    def recompute_branch_codes(self):
        nodes = list(self.nodes.values())
        for n in nodes:
            n.branch_id = 0
            n.sub_branch_id = 0
            n.third_branch_id = 0
            n.fourth_branch_id = 0
            n.order_index = 0
        roots = []
        for n in nodes:
            ip = None
            ip = n.inputs[0][1] if n.inputs else None
            if ip is None or len(ip.edges) == 0:
                roots.append(n)
        roots = sorted(roots, key=lambda x: x.node_id)
        for i, r in enumerate(roots):
            r.branch_id = 0
            r.sub_branch_id = 0
            r.third_branch_id = 0
            r.fourth_branch_id = 0
            r.order_index = 0
            try:
                r.update_index_label()
            except Exception:
                pass
        q = deque(list(roots))
        seen = set()
        while q:
            cur = q.popleft()
            seen.add(cur.node_id)
            base = (cur.branch_id, cur.sub_branch_id, getattr(cur, 'third_branch_id', 0), getattr(cur, 'fourth_branch_id', 0), cur.order_index)

            out_edges = []
            for out_idx, (name, op) in enumerate(cur.outputs):
                for e in list(op.edges):
                    out_edges.append((out_idx + 1, e))
            total = len(out_edges)
            for ordinal, e in enumerate(out_edges, start=1):
                port_index, edge = e
                nxt = edge.end_port.node
                d1, d2, d3, d4, d5 = base

                if d1 == 0 and d2 == 0 and d3 == 0 and d4 == 0:
                    d1 = min(9, ordinal)
                    d5 = 1
                else:
                    if total > 1:

                        branch_digit = min(9, ordinal)
                        if d2 == 0:
                            d2 = branch_digit
                            d5 = 1
                        elif d3 == 0:
                            d3 = branch_digit
                            d5 = 1
                        elif d4 == 0:
                            d4 = branch_digit
                            d5 = 1
                        else:
                            d4 = branch_digit
                            d5 = 1
                    else:

                        d5 = min(9, (d5 if d5 else 0) + 1)
                nxt.branch_id = d1
                nxt.sub_branch_id = d2
                nxt.third_branch_id = d3
                nxt.fourth_branch_id = d4
                nxt.order_index = d5
                try:
                    edge.set_branch_index(nxt.branch_id)
                    edge.update()
                except Exception:
                    pass
                try:
                    for _, op2 in nxt.outputs:
                        op2.branch_id = nxt.branch_id
                        for e2 in op2.edges:
                            e2.set_branch_index(nxt.branch_id)
                            e2.update()
                except Exception:
                    pass
                try:
                    nxt.update_index_label()
                except Exception:
                    pass
                if nxt.node_id not in seen:
                    q.append(nxt)

    def set_grid_enabled(self, enabled):
        self.grid_enabled = enabled
        self.update()

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        if not self.grid_enabled:
            return
        t = current_theme()
        if t.name == 'dark':
            bg = t.scene_bg
            r = min(bg.red() + 28, 255)
            g = min(bg.green() + 28, 255)
            b = min(bg.blue() + 28, 255)
            col = QColor(r, g, b, 110)
        else:
            c = t.port_border
            col = QColor(c.red(), c.green(), c.blue(), 90)
        painter.save()

        sx = 1.0
        try:
            sx = max(0.0001, abs(painter.worldTransform().m11()))
        except Exception:
            sx = 1.0
        step = max(4.0, float(self.grid_step))
        if step * sx >= 7.0:
            r = 1.1 / sx
            col.setAlpha(max(50, int(col.alpha() * 0.75)))

            base = step
            s = base
            nx = int(rect.width() / s) + 1
            ny = int(rect.height() / s) + 1
            if nx * ny > 3600:
                s = base * 2
                nx = int(rect.width() / s) + 1
                ny = int(rect.height() / s) + 1
            if nx * ny > 3600:
                s = base * 4
                nx = int(rect.width() / s) + 1
                ny = int(rect.height() / s) + 1
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(Qt.NoPen)
            painter.setBrush(col)
            x = int(rect.left() // s) * s
            while x <= rect.right():
                y = int(rect.top() // s) * s
                while y <= rect.bottom():
                    painter.drawEllipse(QRectF(x - r, y - r, r * 2.0, r * 2.0))
                    y += s
                x += s
        painter.restore()

    def ensure_anim_timer(self):
        if getattr(self, 'low_detail', False):
            try:
                if self.anim_timer.isActive():
                    self.anim_timer.stop()
            except Exception:
                pass
            return
        if not self.anim_timer.isActive():
            self.anim_timer.start()

    def tick_anim(self):
        if getattr(self, 'low_detail', False):
            try:
                if self.anim_timer.isActive():
                    self.anim_timer.stop()
            except Exception:
                pass
            try:
                self._last_active_nodes.clear()
                self._last_active_ports.clear()
                if hasattr(self, '_last_flow_edges'):
                    self._last_flow_edges.clear()
            except Exception:
                pass
            return

        try:
            fc = getattr(self, 'flow_controller', None)
            if fc is not None:
                fc.tick()
        except Exception:
            pass




        engine_flow_active = bool(getattr(self, '_engine_animation_active', False))

        if engine_flow_active:
            try:
                engine_flow_active = bool(getattr(self, '_engine_flow_enabled', True))
            except Exception:
                pass
        flow_edges = set()
        if engine_flow_active:
            try:
                plan_ids = set(getattr(self, '_running_plan_node_ids', set()) or set())
            except Exception:
                plan_ids = set()
            if plan_ids:
                for e in list(getattr(self, 'edges', []) or []):
                    try:
                        sp = getattr(e, 'start_port', None)
                        ep = getattr(e, 'end_port', None)
                    except Exception:
                        sp = ep = None
                    if sp is None or ep is None:
                        continue
                    try:
                        sp_nid = str(getattr(getattr(sp, 'node', None), 'node_id', "") or "")
                        ep_nid = str(getattr(getattr(ep, 'node', None), 'node_id', "") or "")
                    except Exception:
                        sp_nid = ep_nid = ""
                    if (sp_nid and sp_nid in plan_ids) or (ep_nid and ep_nid in plan_ids):
                        flow_edges.add(e)

        active_nodes = set()
        try:
            hovered_ports = set(getattr(self, '_hovered_ports', set()) or [])
        except Exception:
            hovered_ports = set()
        active_ports = set(hovered_ports)

        try:
            extra_nodes = set(self._drag_recognition_targets)
        except Exception:
            extra_nodes = set()
        try:
            extra_nodes.update({n for n in set(getattr(self, '_hovered_nodes', set()) or []) if getattr(n, '_drag_recognition_pulse', False)})
        except Exception:
            pass
        try:
            hovered_nodes = set(getattr(self, '_hovered_nodes', set()) or [])
        except Exception:
            hovered_nodes = set()

        pulse_nodes = set(extra_nodes) | set(active_nodes) | set(hovered_nodes)

        any_active = bool(active_ports) or bool(pulse_nodes) or bool(flow_edges)

        for p in list(self._last_active_ports - active_ports):
            try:
                p.pulse_active = False
                p.update()
            except Exception:
                pass

        for n in list(self._last_active_nodes - pulse_nodes):
            try:
                n.pulse_active = False
                n.update()
            except Exception:
                pass
        for n in list(pulse_nodes):
            try:
                if not getattr(n, 'pulse_active', False):
                    n.pulse_active = True
                    n.update()
            except Exception:
                pass

        if any_active:
            self.pulse_phase = (self.pulse_phase + 0.18) % (math.pi * 2.0)

            for e in list(flow_edges):
                try:
                    e.update()
                except Exception:
                    pass
            for p in list(active_ports):
                try:
                    p.pulse_active = True
                    p.update()
                except Exception:
                    pass
            for n in list(pulse_nodes):
                try:
                    n.update()
                except Exception:
                    pass

            self._last_active_ports = set(active_ports)
            self._last_active_nodes = set(pulse_nodes)
            try:
                self._last_flow_edges = set(flow_edges)
            except Exception:
                pass
        else:
            if self.anim_timer.isActive():
                self.anim_timer.stop()
            self._last_active_nodes.clear()
            self._last_active_ports.clear()
            try:
                self._last_flow_edges.clear()
            except AttributeError:
                pass

    def on_selection_changed(self):
        try:
            sels = self.selectedItems()
        except Exception:
            sels = []
        try:
            self._selected_nodes = {it for it in sels if isinstance(it, NodeItem)}
            self._selected_groups = {it for it in sels if isinstance(it, GroupFrameItem)}
        except Exception:
            self._selected_nodes = set()
            self._selected_groups = set()
        if any(isinstance(it, NodeItem) for it in sels):
            self.ensure_anim_timer()
        self._raise_selected_node()

    def _raise_selected_node(self):
        
        try:
            sels = [it for it in self.selectedItems() if isinstance(it, NodeItem)]
            if len(sels) == 1:
                for n in self.nodes.values():
                    n.setZValue(0)
                sels[0].setZValue(100)
        except Exception:
            pass

    def selective_clear_port_edges(self, port):
        edges = list(port.edges)
        if not edges:
            return
        if len(edges) == 1:
            self.delete_edge(edges[0])
            return
        vw = self.views()[0] if hasattr(self, 'views') and len(self.views()) > 0 else None
        if vw is None:
            return
        m = QMenu(vw)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        state = {'current': None}

        def _clear_highlight():
            n = state.get('current')
            if n is not None:
                try:
                    if hasattr(n, 'set_menu_hover_highlight'):
                        n.set_menu_hover_highlight(False)
                except Exception:
                    pass
                state['current'] = None

        def _on_hovered(action):
            n = None
            try:
                if action is not None:
                    data = action.data()
                    if data is not None:
                        n = data
            except Exception:
                n = None
            if n is state.get('current'):
                return
            prev = state.get('current')
            if prev is not None and prev is not n:
                try:
                    if hasattr(prev, 'set_menu_hover_highlight'):
                        prev.set_menu_hover_highlight(False)
                except Exception:
                    pass
            if n is not None and hasattr(n, 'set_menu_hover_highlight'):
                try:
                    n.set_menu_hover_highlight(True)
                except Exception:
                    pass
            state['current'] = n

        try:
            m.aboutToHide.connect(_clear_highlight)
        except Exception:
            pass
        try:
            m.hovered.connect(_on_hovered)
        except Exception:
            pass

        for e in edges:
            if port.port_type == 'output':
                other = e.end_port.node
                prefix = '→ '
            else:
                other = e.start_port.node
                prefix = '← '
            name = getattr(other.spec, 'name', '?')
            cid = str(getattr(other, 'card_id', "") or "")
            label = f"{prefix}{name} (ID: {cid})"
            a = QAction(label, m)
            try:
                a.setData(other)
            except Exception:
                pass
            target_edge = e
            a.triggered.connect(lambda checked, te=target_edge: self.delete_edge(te))
            m.addAction(a)
        try:
            m.exec(QCursor.pos())
        finally:
            _clear_highlight()

    def clear_port_edges(self, port):
        for e in list(port.edges):
            self.delete_edge(e)




    def generate_group_id(self) -> str:
        try:
            used = set(self.used_group_ids or [])
            for ch in 'gG':
                used.add(ch)
            gid = generate_group_id(used)
            self.used_group_ids.add(gid)
            return gid
        except Exception:
            return ""

    def _add_group_to_scene(self, group: GroupFrameItem):
        try:
            self.addItem(group)
        except Exception:
            pass
        try:
            self.groups[group.group_id] = group
        except Exception:
            pass
        try:
            self._selected_groups.add(group)
        except Exception:
            pass

    def create_empty_group(self, pos, name=None, workflow_name=None, size=None):
        try:
            gid = self.generate_group_id()
            if not gid:
                return None
            wf = workflow_name if workflow_name is not None else self.active_workflow_name
            display_name = name or L('grp_default_name')
            color = current_theme().selection_border
            grp = GroupFrameItem(self, gid, display_name, color, wf)
            if size is not None:
                try:
                    w, h = float(size[0]), float(size[1])
                    grp._rect = QRectF(0, 0, max(grp.MIN_WIDTH, w), max(grp.MIN_HEIGHT, h))
                except Exception:
                    pass
            try:
                grp.setPos(QPointF(float(pos.x()), float(pos.y())))
            except Exception:
                pass
            self._add_group_to_scene(grp)
            if self._dirty_callback:
                try:
                    self._dirty_callback()
                except Exception:
                    pass
            return grp
        except Exception:
            return None

    def create_group_from_selection(self, name=None, workflow_name=None):
        node_ids = set()
        group_ids = set()
        inferred_wf = workflow_name
        for it in list(self.selectedItems()):
            if isinstance(it, GroupFrameItem):
                group_ids.add(it.group_id)
                if inferred_wf is None:
                    inferred_wf = getattr(it, 'workflow_name', None)
            elif isinstance(it, NodeItem):
                node_ids.add(it.node_id)
                if inferred_wf is None:
                    inferred_wf = getattr(it, 'workflow_name', None)
        if not node_ids and not group_ids:
            return None
        try:
            union = None
            for it in list(self.selectedItems()):
                if not isinstance(it, NodeItem):
                    continue
                br = it.sceneBoundingRect()
                union = br if union is None else union.united(br)
            for gid in list(group_ids):
                g = self.groups.get(gid)
                if g is None:
                    continue
                br = g.mapRectToScene(g._rect)
                union = br if union is None else union.united(br)
            if union is None:
                return None
            top_left = union.topLeft()
            grp = self.create_empty_group(
                pos=top_left,
                name=name or L('grp_default_name'),
                workflow_name=inferred_wf,
            )
            if grp is None:
                return None
            for nid in node_ids:
                grp.add_node(int(nid))
            for gid in group_ids:
                g = self.groups.get(gid)
                if g is not None and g is not grp:
                    grp.add_group(gid)
                    g.parent_group_id = grp.group_id
            grp._recompute_bounds()
            if self._dirty_callback:
                try:
                    self._dirty_callback()
                except Exception:
                    pass
            return grp
        except Exception:
            return None

    def ungroup_selected(self) -> int:
        cnt = 0
        try:
            for g in list(self._selected_groups):
                if isinstance(g, GroupFrameItem):
                    self.ungroup(g.group_id)
                    cnt += 1
        except Exception:
            pass
        return cnt

    def ungroup(self, group_id: str) -> bool:
        g = self.groups.get(group_id)
        if g is None:
            return False
        try:
            for parent_id in list(self.groups.keys()):
                parent = self.groups.get(parent_id)
                if parent is None or parent is g:
                    continue
                if group_id in parent.child_group_ids:
                    parent.remove_group(group_id)
        except Exception:
            pass
        try:
            g.child_node_ids.clear()
            g.child_group_ids.clear()
        except Exception:
            pass
        try:
            self.removeItem(g)
        except Exception:
            pass
        try:
            del self.groups[group_id]
        except Exception:
            pass
        try:
            self.used_group_ids.discard(group_id)
        except Exception:
            pass
        try:
            self._selected_groups.discard(g)
        except Exception:
            pass
        try:
            self._hovered_groups.discard(g)
        except Exception:
            pass
        if self._dirty_callback:
            try:
                self._dirty_callback()
            except Exception:
                pass
        return True

    def delete_group_cascade(self, group_id: str, confirm_callback=None) -> bool:
        g = self.groups.get(group_id)
        if g is None:
            return False
        node_ids = list(g.child_node_ids)
        if node_ids and confirm_callback:
            try:
                if not confirm_callback(len(node_ids)):
                    return False
            except Exception:
                pass
        for nid in node_ids:
            n = self.nodes.get(nid)
            if n is not None:
                try:
                    for _, p in list(getattr(n, 'inputs', []) or []):
                        for e in list(getattr(p, 'edges', []) or []):
                            self.delete_edge(e)
                    for _, p in list(getattr(n, 'outputs', []) or []):
                        for e in list(getattr(p, 'edges', []) or []):
                            self.delete_edge(e)
                    try:
                        if n.card_id and n.card_id in self.used_card_ids:
                            self.used_card_ids.discard(n.card_id)
                    except Exception:
                        pass
                    self.removeItem(n)
                    self.nodes.pop(nid, None)
                except Exception:
                    pass
        return self.ungroup(group_id)

    def add_node_to_group(self, node_id: int, group_id: str) -> bool:
        g = self.groups.get(group_id)
        if g is None:
            return False
        n = self.nodes.get(node_id)
        if n is None:
            return False
        for other in list(self.groups.values()):
            if other is g:
                continue
            if other.parent_group_id is None and self._would_create_cycle(g, other, node_id):
                return False
        for other in list(self.groups.values()):
            if node_id in other.child_node_ids and other is not g:
                other.remove_node(node_id)
        g.add_node(node_id)
        if self._dirty_callback:
            try:
                self._dirty_callback()
            except Exception:
                pass
        return True

    def remove_node_from_group(self, node_id: int) -> bool:
        changed = False
        for g in list(self.groups.values()):
            if node_id in g.child_node_ids:
                g.remove_node(node_id)
                changed = True
        if changed and self._dirty_callback:
            try:
                self._dirty_callback()
            except Exception:
                pass
        return changed

    def _would_create_cycle(self, target_group, source_group, node_id) -> bool:
        if target_group is source_group:
            return True
        for gid in list(getattr(target_group, 'child_group_ids', set()) or []):
            child = self.groups.get(gid)
            if child is None:
                continue
            if child is source_group:
                return True
            if self._would_create_cycle(child, source_group, node_id):
                return True
        return False

    def find_groups_of_node(self, node_id: int):
        out = []
        for g in list(self.groups.values()):
            if node_id in g.child_node_ids:
                out.append(g)
        return out

    def find_root_group_of_node(self, node_id: int):
        for g in list(self.groups.values()):
            if g.parent_group_id is not None:
                continue
            if node_id in g.child_node_ids:
                return g
        return None

    def _find_drop_target_group(self, dragged_nodes, preview_pos=None):
        








        if not dragged_nodes:
            return None
        try:
            from mainapp.group_frame import GroupFrameItem
        except Exception:
            GroupFrameItem = None

        already_in = set()
        for n in dragged_nodes:
            try:
                already_in.update(self.find_groups_of_node(int(n.node_id)))
            except Exception:
                pass

        union = None
        for n in dragged_nodes:
            try:
                nid = int(n.node_id)
                if preview_pos is not None and nid in preview_pos:
                    p = preview_pos[nid]
                    br = n.boundingRect()
                    br_scene = QRectF(
                        float(p.x()) + float(br.left()),
                        float(p.y()) + float(br.top()),
                        float(br.width()),
                        float(br.height()),
                    )
                else:
                    br_scene = n.sceneBoundingRect()
            except Exception:
                continue
            union = br_scene if union is None else union.united(br_scene)
        if union is None or union.isEmpty():
            return None
        best = None
        best_z = -1e9
        for g in list(self.groups.values()):
            if GroupFrameItem is not None and not isinstance(g, GroupFrameItem):
                continue
            try:
                gr = g.mapRectToScene(g._rect)
            except Exception:
                continue
            if not gr.intersects(union):
                continue
            if g in already_in:
                continue
            try:
                z = g.zValue()
            except Exception:
                z = 0
            if z > best_z:
                best_z = z
                best = g
        return best

    def _node_has_edges(self, node):
        try:
            for _, p in list(node.inputs) + list(node.outputs):
                if p.edges:
                    return True
        except Exception:
            pass
        return False

    def find_merge_target_node(self, dragged_nodes, preview_pos=None):
        












        if not dragged_nodes or len(dragged_nodes) != 1:
            return None
        a = dragged_nodes[0]
        try:
            a_name = str(getattr(a.spec, 'name', "") or "")
        except Exception:
            a_name = ""
        recs = {'颜色', '图片', 'OCR'}
        acts = {'系统', '键盘', '鼠标', '延迟'}
        if a_name in recs:
            valid = set(recs) | {'组合'}
        elif a_name in acts:
            valid = set(acts) | {'顺序'}
        else:
            return None
        try:
            a_id = int(a.node_id)
        except Exception:
            a_id = None
        union = None
        if preview_pos is not None and a_id is not None and a_id in preview_pos:
            try:
                p = preview_pos[a_id]
                br = a.boundingRect()
                union = QRectF(float(p.x()) + float(br.left()), float(p.y()) + float(br.top()),
                               float(br.width()), float(br.height()))
            except Exception:
                union = None
        if union is None:
            try:
                union = a.sceneBoundingRect()
            except Exception:
                union = None
        if union is None or union.isEmpty():
            return None
        best = None
        best_z = -1e9
        for target in list(getattr(self, 'nodes', {}).values()):
            if target is a:
                continue
            try:
                nm = getattr(target.spec, 'name', "")
            except Exception:
                continue
            if nm not in valid:
                continue



            if self._node_has_edges(a):
                continue
            if nm not in ('组合', '顺序') and self._node_has_edges(target):
                continue
            try:
                gr = target.sceneBoundingRect()
            except Exception:
                continue
            if not gr.intersects(union):
                continue
            try:
                z = target.zValue()
            except Exception:
                z = 0
            if z > best_z:
                best_z = z
                best = target
        return best

    def update_drag_drop_highlight(self, dragged_nodes, preview_pos=None, include_group=True):
        




        if include_group:
            target_group = self._find_drop_target_group(dragged_nodes, preview_pos)
            prev_group = self._drag_drop_target_group
            if target_group is not prev_group:
                try:
                    if prev_group is not None:
                        prev_group.set_drag_drop_highlight(False)
                except Exception:
                    pass
                try:
                    if target_group is not None:
                        target_group.set_drag_drop_highlight(True)
                except Exception:
                    pass
                self._drag_drop_target_group = target_group


        try:
            target_node = self.find_merge_target_node(dragged_nodes, preview_pos)
        except Exception:
            target_node = None
        prev_node = self._drag_drop_target_node
        if target_node is not prev_node:
            try:
                if prev_node is not None:
                    prev_node.set_drag_drop_highlight(False)
            except Exception:
                pass
            try:
                if target_node is not None:
                    target_node.set_drag_drop_highlight(True)
            except Exception:
                pass
            self._drag_drop_target_node = target_node

    def finalize_drag_drop(self, dragged_nodes):
        
        target = self._drag_drop_target_group
        try:
            if target is not None:
                target.set_drag_drop_highlight(False)
        except Exception:
            pass
        self._drag_drop_target_group = None
        try:
            if self._drag_drop_target_node is not None:
                self._drag_drop_target_node.set_drag_drop_highlight(False)
        except Exception:
            pass
        self._drag_drop_target_node = None
        if target is None or not dragged_nodes:
            return None
        added_any = False
        for n in dragged_nodes:
            try:
                if n.node_id in target.child_node_ids:
                    continue
                if self.add_node_to_group(int(n.node_id), target.group_id):
                    added_any = True
            except Exception:
                pass
        return target if added_any else None

    def notify_node_moved(self, node):
        try:
            nid = int(node.node_id)
        except Exception:
            return
        for g in list(self.groups.values()):
            if nid in g.child_node_ids:
                g._recompute_bounds()

    def notify_node_removed(self, node_id: int):
        try:
            nid = int(node_id)
        except Exception:
            return
        for g in list(self.groups.values()):
            if nid in g.child_node_ids:
                g.child_node_ids.discard(nid)
                g._recompute_bounds()

    def notify_group_moved(self, group):
        try:
            gid = str(group.group_id)
        except Exception:
            return
        for parent in list(self.groups.values()):
            if parent is group:
                continue
            if gid in parent.child_group_ids:
                parent._recompute_bounds()

    def workflow_ownership(self):
        """当前画布上每张卡片/每个编组"属于哪个脚本"的快照(另存为/导出临时改归属后还原用)。"""
        out = {"nodes": {}, "groups": {}}
        try:
            for nid, n in (self.nodes or {}).items():
                try:
                    out["nodes"][nid] = getattr(n, 'workflow_name', None)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for gid, g in (self.groups or {}).items():
                try:
                    out["groups"][gid] = getattr(g, 'workflow_name', None)
                except Exception:
                    pass
        except Exception:
            pass
        return out

    def restore_workflow_ownership(self, snap):
        """把 workflow_ownership() 的快照还原回画布。"""
        if not isinstance(snap, dict):
            return
        try:
            for nid, wf in (snap.get("nodes") or {}).items():
                n = (self.nodes or {}).get(nid)
                if n is not None:
                    try:
                        n.workflow_name = wf
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            for gid, wf in (snap.get("groups") or {}).items():
                g = (self.groups or {}).get(gid)
                if g is not None:
                    try:
                        g.workflow_name = wf
                    except Exception:
                        pass
        except Exception:
            pass

    def retarget_workflow(self, name):
        """把画布上的卡片**和编组**一起改归到 name 这个脚本名下。

        凡是"这个场景现在代表哪个脚本了"的地方 (切换/打开脚本、另存为、重命名) 都必须
        走这里, 少改一样就出事: 序列化是按 workflow 字段筛的, 编组字段一旦落在旧名字上,
        下一次保存就会把编组整组漏掉 —— 用户看到的是"编组没了"(卡片还在)。
        """
        name = str(name or "").strip()
        for g in list((self.groups or {}).values()):
            try:
                g.workflow_name = name
            except Exception:
                pass
        for node in list((self.nodes or {}).values()):
            try:
                node.workflow_name = name
            except Exception:
                pass

    def serialize(self, workflow_name=None):
        data = {'nodes': [], 'edges': [], 'groups': [], 'settings': {}}
        included_ids = set()


        for node_id, node in self.nodes.items():
            if workflow_name is None or node.workflow_name == workflow_name:
                node_params = copy.deepcopy(node.params)

                try:
                    rows = list(getattr(node, 'composition_rows', []) or [])
                    if rows:
                        node_params['成员批注'] = [
                            str(getattr(r, '_annotation', "") or "").strip()
                            for r in rows
                        ]
                except Exception:
                    pass
                data['nodes'].append({
                    'id': node_id,
                    'type': node.spec.name,
                    'x': node.pos().x(),
                    'y': node.pos().y(),
                    'params': node_params,
                    'workflow': node.workflow_name,
                    'card_id': str(getattr(node, 'card_id', "") or ""),
                    'display_name': str(getattr(node, '_display_name', "") or ""),
                    'annotation': str(getattr(node, '_annotation', "") or ""),
                })
                included_ids.add(node_id)
        for e in self.edges:
            a = e.start_port.node.node_id
            b = e.end_port.node.node_id
            if (not included_ids) or (a in included_ids and b in included_ids):
                entry = {
                    'from': {'node': a, 'port': e.start_port.name},
                    'to': {'node': b, 'port': e.end_port.name},
                }

                try:
                    if getattr(e, 'params', None):
                        entry['params'] = copy.deepcopy(dict(e.params))
                except Exception:
                    pass
                data['edges'].append(entry)
        try:
            # 编组的归属判断要**宽**: 只认 gw 会把字段过期(复制脚本目录 / 另存为后没跟着
            # 改)的编组整组丢掉 —— 卡片照旧在, 编组却没了, 现场就是"新脚本没有编组了"。
            # 组里只要还有属于本脚本的卡片, 就说明这个组就是本脚本的。
            member_ids = set()
            for _nid, _n in (self.nodes or {}).items():
                try:
                    if workflow_name is None or getattr(_n, 'workflow_name', None) == workflow_name:
                        member_ids.add(int(_nid))
                except Exception:
                    continue
            for gid, g in (self.groups or {}).items():
                gw = getattr(g, 'workflow_name', None)
                owns_node = False
                try:
                    owns_node = bool(set(g.child_node_ids or set()) & member_ids)
                except Exception:
                    owns_node = False
                if workflow_name is None or gw is None or gw == workflow_name or owns_node:
                    try:
                        ser = g.serialize()
                    except Exception:
                        ser = None
                    if ser is not None:
                        data['groups'].append(ser)
        except Exception:
            pass
        return data

    def clear_graph(self):
        # 清空前后要自己补一次脏通知（见函数末尾）：卡片是直接用 QGraphicsScene.removeItem
        # 摘掉的，不像 delete_edge / remove_selected 那样会发脏标记。
        try:
            had_content = bool(self.edges) or bool(self.nodes) or bool(self.groups)
        except Exception:
            had_content = True
        for e in list(self.edges):
            self.delete_edge(e)
        for node in list(self.nodes.values()):
            self.removeItem(node)
        self.nodes.clear()
        try:
            for g in list(self.groups.values()):
                try:
                    self.removeItem(g)
                except Exception:
                    pass
            self.groups.clear()
            self.used_group_ids.clear()
            self._selected_groups.clear()
            self._hovered_groups.clear()
            self._group_drag_target = None
            self._group_drag_origins = {}
        except Exception:
            pass
        try:
            wf = str(getattr(self, 'active_workflow_name', "") or "")
            if wf:
                self._fast_place_counters[wf] = 0
        except Exception:
            pass
        self.used_card_ids.clear()
        # 清空必须补一次脏通知: 卡片是直接用 QGraphicsScene.removeItem 摘掉的, 不像
        # delete_edge / remove_selected 那样会发脏标记。画布侧空闲时的刷新是**节流**的
        # (quick_view._scene_tick: 没有脏标记时每 10 拍, 即 500ms 才强制刷一次),
        # 所以一条连线都没有的脚本被清空时没人通知 —— 卡片模型要等下一次兜底刷新才
        # 更新, 现场表现为「取消选中脚本后卡片还赖在画布上, 过一会儿才消失」。
        if had_content:
            try:
                if self._dirty_callback:
                    self._dirty_callback()
            except Exception:
                pass

    def deserialize(self, data):
        self.clear_graph()
        id_to_node = {}


        for n in data.get('nodes', []):
            spec = NODE_SPECS.get(n.get('type'))
            if not spec:
                continue
            node = NodeItem(n.get('id', self.next_id), spec)
            self.next_id = max(self.next_id, node.node_id + 1)
            node.setPos(QPointF(float(n.get('x', 0)), float(n.get('y', 0))))
            node.params = dict(n.get('params', {}))
            try:
                node.refresh_loop_param_label()
            except Exception:
                pass
            node.workflow_name = n.get('workflow')
            try:
                if getattr(node.spec, 'name', "") in {'组合', '顺序'}:
                    node.set_composition_titles(node.params.get('成员', []))
            except Exception:
                pass

            try:
                member_annos = list(node.params.get('成员批注', []) or [])
                rows = list(getattr(node, 'composition_rows', []) or [])
                for i, row in enumerate(rows):
                    if i < len(member_annos):
                        row._annotation = str(member_annos[i] or "").strip()
            except Exception:
                pass
            self.addItem(node)
            self.nodes[node.node_id] = node

            saved_id = str(n.get('card_id', "") or "").strip()
            if saved_id and saved_id not in self.used_card_ids:
                node.card_id = saved_id
                self.used_card_ids.add(saved_id)
            else:
                node.card_id = self.generate_card_id()

            saved_dn = str(n.get('display_name', "") or "").strip()
            if saved_dn:
                node._display_name = saved_dn
                node.title_item.setText(node.effective_title())

            node._annotation = str(n.get('annotation', "") or "").strip()
            id_to_node[node.node_id] = node
        for e in data.get('edges', []):
            f = e.get('from', {})
            t = e.get('to', {})
            fn = id_to_node.get(f.get('node'))
            tn = id_to_node.get(t.get('node'))
            if not fn or not tn:
                continue

            def pick(pairs, want):
                want_s = str(want or "")
                want_base = _xd787(want_s)
                found_first_base = None
                for nm, pp in list(pairs or []):
                    if nm == want_s:
                        return pp
                    if found_first_base is None and _xd787(nm) == want_base:
                        found_first_base = pp
                return found_first_base

            def pick_output(node, saved_name):
                out_pairs = getattr(node, 'outputs', []) or []
                p = pick(out_pairs, saved_name)
                return p

            def pick_input(node, saved_name):
                in_pairs = getattr(node, 'inputs', []) or []
                p = pick(in_pairs, saved_name)
                return p

            fp = pick_output(fn, f.get('port'))
            tp = pick_input(tn, t.get('port'))
            if fp and tp:
                edge = EdgeItem(fp, tp)

                try:
                    _ep = e.get('params')
                    if isinstance(_ep, dict) and _ep:
                        edge.params = dict(_ep)
                except Exception:
                    pass
                self.addItem(edge)
                edge.update_path()
                self.edges.append(edge)
                fp.edges.append(edge)
                tp.edges.append(edge)
                try:
                    if hasattr(fp, 'recalc_return_connection'):
                        fp.recalc_return_connection()
                    if hasattr(tp, 'recalc_return_connection'):
                        tp.recalc_return_connection()
                    if hasattr(fp, 'recalc_connection_state'):
                        fp.recalc_connection_state()
                    if hasattr(tp, 'recalc_connection_state'):
                        tp.recalc_connection_state()
                except Exception:
                    pass
        try:
            group_specs = list(data.get('groups', []) or [])
            id_to_group = {}
            for gd in group_specs:
                try:
                    gid = str(gd.get('id', "") or "").strip() or self.generate_group_id()
                except Exception:
                    gid = self.generate_group_id()
                if not gid:
                    continue
                if gid in self.used_group_ids:
                    gid = self.generate_group_id()
                if not gid:
                    continue
                self.used_group_ids.add(gid)
                try:
                    gname = str(gd.get('name', "") or "").strip() or f"组 {gid}"
                except Exception:
                    gname = f"组 {gid}"
                try:
                    gcolor = QColor(str(gd.get('color', "") or current_theme().selection_border.name()))
                    if not gcolor.isValid():
                        gcolor = current_theme().selection_border
                except Exception:
                    gcolor = current_theme().selection_border
                try:
                    grp = GroupFrameItem(self, gid, gname, gcolor, gd.get('workflow'))
                except Exception:
                    continue
                try:
                    if 'is_default_color' in gd:
                        grp._is_default_color = bool(gd.get('is_default_color'))
                except Exception:
                    pass
                try:
                    grp._saved_collapsed = bool(gd.get('collapsed'))
                except Exception:
                    grp._saved_collapsed = False
                try:
                    grp.child_node_ids = {int(x) for x in (gd.get('child_node_ids', []) or []) if x is not None}
                except Exception:
                    grp.child_node_ids = set()
                try:
                    grp.child_group_ids = {str(x) for x in (gd.get('child_group_ids', []) or []) if x}
                except Exception:
                    grp.child_group_ids = set()
                try:
                    grp.parent_group_id = gd.get('parent_group_id') or None
                except Exception:
                    grp.parent_group_id = None
                try:
                    mr = gd.get('manual_rect')
                    if mr and isinstance(mr, (list, tuple)) and len(mr) == 4:
                        grp._manual_rect = QRectF(float(mr[0]), float(mr[1]), float(mr[2]), float(mr[3]))


                        grp._rect = QRectF(grp._manual_rect)
                except Exception:
                    pass
                try:
                    x = float(gd.get('x', 0))
                    y = float(gd.get('y', 0))
                    grp.setPos(QPointF(x, y))
                except Exception:
                    pass
                self.addItem(grp)
                self.groups[grp.group_id] = grp
                id_to_group[grp.group_id] = grp
            for gd in group_specs:
                gid = str(gd.get('id', "") or "")
                grp = self.groups.get(gid)
                if grp is None:
                    continue
                for parent_id in (gd.get('parent_group_id'),):
                    if parent_id and parent_id in self.groups:
                        grp.parent_group_id = parent_id
            for grp in list(self.groups.values()):
                try:
                    grp._recompute_bounds()
                except Exception:
                    pass
                try:
                    grp.update()
                except Exception:
                    pass
                try:
                    if getattr(grp, '_saved_collapsed', False):
                        grp.toggle_collapsed()
                except Exception:
                    pass
        except Exception:
            pass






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
        mime.setData('application/x-af-card', text.encode('utf-8'))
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
        mime.setData('application/x-af-card', text.encode('utf-8'))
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
        if mime is not None and mime.hasFormat('application/x-af-card'):
            text = bytes(mime.data('application/x-af-card')).decode('utf-8', errors='ignore')
        if not text:
            text = str(QApplication.clipboard().text() or "")
    except Exception:
        pass
    if not text:
        return []
    return scene.paste_card_clipboard(text, pos)


class NoScriptOverlay(QWidget):
    
    def __init__(self, view):
        super().__init__(view.viewport())
        self._view = view
        self.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)

        self._labels = []
        for text in ('请先选中一个工作流','或者点击「新建」创建一个工作流'):
            lbl = QLabel(text, self)
            lbl.setAlignment(Qt.AlignCenter)
            f = QFont()
            f.setPointSize(36)
            f.setBold(True)
            lbl.setFont(f)
            layout.addWidget(lbl)
            self._labels.append(lbl)

    def paintEvent(self, event):
        painter = QPainter(self)
        t = current_theme()
        if t.name == 'dark':
            bg = QColor(32, 32, 32, 110)
            text_color = QColor(180, 180, 185)
        else:
            bg = QColor(255, 255, 255, 46)
            text_color = QColor(80, 80, 90)
        painter.fillRect(self.rect(), bg)


        if self._labels:
            union = self._labels[0].geometry()
            for lbl in self._labels[1:]:
                union = union.united(lbl.geometry())
            margin = 18
            dash_rect = union.adjusted(-margin, -margin, margin, margin)
            pen = QPen(QColor(120, 120, 130, 180), 1.5, Qt.DashLine)
            pen.setDashPattern([6, 4])
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(dash_rect, 8, 8)




        theme_key = str(t.name)
        if getattr(self, '_styled_theme', None) != theme_key:
            try:
                self._styled_theme = theme_key
                stylesheet = f"color: {text_color.name()}; background: transparent;"
                for lbl in self._labels:
                    lbl.setStyleSheet(stylesheet)
            except Exception:
                pass
        super().paintEvent(event)

    def mousePressEvent(self, event):
        event.accept()

    def mouseMoveEvent(self, event):
        event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()

    def wheelEvent(self, event):
        event.accept()


class CanvasRubberBand(QWidget):
    





    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._border_color = QColor('#6087c3')
        self._fill_color = QColor(96, 135, 195, 48)

    def update_theme_colors(self):
        t = current_theme()
        if t.name == 'dark':
            self._border_color = QColor('#c08840')
            self._fill_color = QColor(192, 136, 64, 44)
        else:
            self._border_color = QColor('#6087c3')
            self._fill_color = QColor(96, 135, 195, 48)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        w = max(1, self.width())
        h = max(1, self.height())
        if w <= 0 or h <= 0:
            return
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(self._fill_color))
        painter.drawRect(0, 0, w, h)
        pen = QPen(self._border_color)
        pen.setWidthF(1.5)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(0.5, 0.5, w - 1.0, h - 1.0))


class ToastNotification(QWidget):
    
    def __init__(self, view, text, duration=2000, parent=None):
        # parent 给了就挂在它上面 (软件设置这类对话框要用同款提示);
        # 没给还是老规矩: 挂在画布 viewport 上, 顶部居中。
        if parent is not None:
            super().__init__(parent)
        else:
            super().__init__(view.viewport())
        self._view = view
        self._duration = duration
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setVisible(False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)
        self._label = QLabel(text)
        f = QFont()
        f.setPointSize(10)
        self._label.setFont(f)
        self._label.setStyleSheet(
            'QLabel {  background: rgba(255, 248, 220, 235);  color: #5D4037;  padding: 8px 14px;  border-radius: 8px;  border: 1px solid #E8D5A3;}'
        )
        layout.addWidget(self._label)
        self.adjustSize()

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)

    def show_toast(self):
        vp = self.parent()
        x = (vp.width() - self.width()) // 2
        y = 20
        self.move(x, y)
        self.setVisible(True)
        self.raise_()
        QTimer.singleShot(self._duration, self.hide)

class GraphView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        try:
            if QOpenGLWidget is not None:
                glw = QOpenGLWidget()
                try:
                    fmt = QSurfaceFormat()
                    fmt.setSamples(8)
                    glw.setFormat(fmt)
                except Exception:
                    pass
                self.setViewport(glw)
        except Exception:
            pass
        try:
            self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform | QPainter.HighQualityAntialiasing)
        except Exception:
            self.setRenderHint(QPainter.Antialiasing)
        self.setViewportUpdateMode(QGraphicsView.MinimalViewportUpdate)
        try:
            self.setOptimizationFlags(
                QGraphicsView.DontSavePainterState |
                QGraphicsView.DontAdjustForAntialiasing
            )
        except Exception:
            pass
        self.setCacheMode(QGraphicsView.CacheBackground)
        self.setTransformationAnchor(QGraphicsView.AnchorViewCenter)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAcceptDrops(True)
        self._drag_start_time = None
        self.pan = False
        self.last_mouse = None
        self._box_rubber_band = None
        self._box_origin = None
        self._box_from_right = False
        self._box_start_scene = None
        self._box_press_global = None


        self._suppress_next_context_menu = False
        self._overlay_enabled = False
        self.overlay = QWidget(self.viewport())
        self.overlay.setObjectName('BottomOverlay')
        self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        ov_layout = QHBoxLayout()
        ov_layout.setContentsMargins(10, 10, 10, 8)
        ov_layout.setSpacing(9)
        self.ov_win = QLabel(self._ui_text('status_window_bound'))
        self.ov_win.setObjectName('OverlayLabel')
        self.ov_log = QPlainTextEdit()
        self.ov_log.setObjectName('OverlayLog')
        self.ov_log.setReadOnly(True)
        self.ov_log.setMaximumBlockCount(200)
        self.ov_log.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ov_log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ov_log.setFrameShape(QFrame.NoFrame)
        try:
            self.ov_log.document().setDocumentMargin(2)
        except Exception:
            pass
        try:
            self.ov_log.setWordWrapMode(QTextOption.NoWrap)
        except Exception:
            pass
        self.drop_pulse_active = False
        self.ov_log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._log_lines = []
        self._log_max_lines = 200
        self._log_visible_lines = 4
        self._log_preferred_lines = 4
        f = QFont()
        f.setPointSize(9)
        self.ov_win.setFont(f)
        self.ov_log.setFont(f)
        ov_layout.addWidget(self.ov_win, 0, Qt.AlignLeft | Qt.AlignVCenter)
        ov_layout.addStretch(1)
        ov_layout.addWidget(self.ov_log, 1, Qt.AlignRight | Qt.AlignVCenter)
        self.overlay.setLayout(ov_layout)
        self._overlay_h = 100
        self.update_overlay_geometry()
        try:
            self.overlay.raise_()
        except Exception:
            pass
        try:
            self.overlay.hide()
        except Exception:
            pass
        self.scene().selectionChanged.connect(self.update_mouse_status)
        self._connect_snap_port = None
        self._low_detail_threshold = 0.80
        self._pan_low_detail_active = False
        self._on_scale_changed = None
        self._wheel_pending_steps = 0
        self._wheel_anchor_view_pos = None
        self._wheel_zoom_timer = QTimer(self)
        self._wheel_zoom_timer.setSingleShot(True)
        self._wheel_zoom_timer.setInterval(16)
        self._wheel_zoom_timer.timeout.connect(self._apply_pending_wheel_zoom)
        self._wheel_finalize_timer = QTimer(self)
        self._wheel_finalize_timer.setSingleShot(True)
        self._wheel_finalize_timer.setInterval(90)
        self._wheel_finalize_timer.timeout.connect(self._finalize_wheel_zoom)
        try:
            QTimer.singleShot(0, self._sync_low_detail_mode)
        except Exception:
            pass


        self._empty_overlay = NoScriptOverlay(self)
        self._empty_overlay.setVisible(False)


        self._toast = None

    def _sync_low_detail_mode(self):
        try:
            scale = self._current_view_scale()
        except Exception:
            scale = 1.0
        try:
            on = bool(float(scale) < float(self._low_detail_threshold))
        except Exception:
            on = False
        try:
            s = self.scene()
            if s is not None and hasattr(s, 'set_low_detail'):
                s.set_low_detail(on)
        except Exception:
            pass
        try:
            self._notify_scale_changed()
        except Exception:
            pass

    def _notify_scale_changed(self):
        cb = getattr(self, '_on_scale_changed', None)
        if cb is None:
            return
        try:
            scale = float(self._current_view_scale())
        except Exception:
            scale = 1.0
        cb(scale)

    def _current_view_scale(self):
        try:
            return float(self.transform().m11())
        except Exception:
            return 1.0

    def _apply_pending_wheel_zoom(self):
        try:
            steps = int(getattr(self, '_wheel_pending_steps', 0) or 0)
        except Exception:
            steps = 0
        try:
            self._wheel_pending_steps = 0
        except Exception:
            pass
        if steps == 0:
            return
        try:
            cur = float(self._current_view_scale())
        except Exception:
            cur = 1.0
        if cur <= 0:
            cur = 1.0
        step_scale = 0.05

        snapped = round(cur / step_scale) * step_scale
        want = snapped + float(steps) * float(step_scale)
        want = max(0.05, min(10.00, want))
        apply_factor = float(want) / float(cur)
        if abs(apply_factor - 1.0) > 1e-6:
            ap = None
            try:
                posf = getattr(self, '_wheel_anchor_view_pos', None)
                if posf is not None:
                    ap = posf.toPoint()
            except Exception:
                ap = None
            if ap is None:
                try:
                    ap = self.viewport().rect().center()
                except Exception:
                    ap = QPoint(0, 0)
            try:
                if not self.viewport().rect().contains(ap):
                    ap = self.viewport().rect().center()
            except Exception:
                pass
            before = self.mapToScene(ap)
            self.scale(apply_factor, apply_factor)
            after = self.mapToScene(ap)
            try:
                delta = after - before
                self.translate(delta.x(), delta.y())
            except Exception:
                pass
        try:
            self._sync_low_detail_mode()
        except Exception:
            pass
        try:
            more = int(getattr(self, '_wheel_pending_steps', 0) or 0)
        except Exception:
            more = 0
        if more != 0:
            try:
                if not self._wheel_zoom_timer.isActive():
                    self._wheel_zoom_timer.start()
            except Exception:
                pass

    def _finalize_wheel_zoom(self):
        try:
            self._apply_pending_wheel_zoom()
        except Exception:
            pass
        try:
            self._sync_low_detail_mode()
        except Exception:
            pass

    def _snap_radius_scene(self):
        scale = self._current_view_scale()
        if scale <= 0:
            scale = 1.0
        return 14.0 / scale

    def _set_connect_snap_port(self, port):
        if port is self._connect_snap_port:
            return
        if self._connect_snap_port is not None:
            try:
                self._connect_snap_port.pulse_active = False
                self._connect_snap_port._connect_hover = False
                self._connect_snap_port._apply_visual_state()
                self._connect_snap_port.update()
            except Exception:
                pass
        self._connect_snap_port = port
        if self._connect_snap_port is not None:
            try:
                self._connect_snap_port.pulse_active = True
                self._connect_snap_port._connect_hover = True
                self._connect_snap_port._apply_visual_state()
                self._connect_snap_port.update()
                s = self.scene()
                if s is not None and hasattr(s, 'ensure_anim_timer'):
                    s.ensure_anim_timer()
            except Exception:
                pass

    def _clear_connect_snap_port(self):
        self._set_connect_snap_port(None)

    def _pick_connect_snap_port(self, scene_pos):
        scene = self.scene()
        sp = getattr(scene, 'pending_start_port', None)
        if sp is None:
            return None
        radius = self._snap_radius_scene()
        nearest = None
        nd = 1e18
        try:
            cands = scene.iter_input_ports_near(scene_pos, radius)
        except Exception:
            cands = None
        if cands is None:
            try:
                cands = []
                for node in scene.nodes.values():
                    for _, p in node.inputs:
                        cands.append(p)
            except Exception:
                cands = []
        for p in cands:
            ok, _reason = scene._can_connect_ports(sp, p)
            if not ok:
                continue
            pp = p.scenePos()
            dx = pp.x() - scene_pos.x()
            dy = pp.y() - scene_pos.y()
            d = (dx * dx + dy * dy) ** 0.5
            if d <= radius and d < nd:
                nd = d
                nearest = p
        return nearest

    def append_mouse_log(self, msg):
        self._log_lines.append(msg)
        if len(self._log_lines) > self._log_max_lines:
            self._log_lines = self._log_lines[-self._log_max_lines:]
        if not self._overlay_enabled:
            return
        self.ov_log.setPlainText('\n'.join(self._log_lines[-self._log_visible_lines:]))

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        try:
            steps = int(delta / 120)
        except Exception:
            steps = 0
        if steps == 0:
            if delta > 0:
                steps = 1
            elif delta < 0:
                steps = -1
        if steps != 0:
            try:
                self._wheel_anchor_view_pos = event.position()
            except Exception:
                self._wheel_anchor_view_pos = None
            try:
                self._wheel_pending_steps = int(getattr(self, '_wheel_pending_steps', 0) or 0) + int(steps)
            except Exception:
                try:
                    self._wheel_pending_steps = int(steps)
                except Exception:
                    self._wheel_pending_steps = 0
            try:
                if not self._wheel_zoom_timer.isActive():
                    self._wheel_zoom_timer.start()
            except Exception:
                pass
            try:
                self._wheel_finalize_timer.start()
            except Exception:
                pass
        try:
            event.accept()
        except Exception:
            pass

    def mousePressEvent(self, event):
        try:
            scene = self.scene()
            if scene is not None and getattr(scene, 'engine_locked', False):

                if event.button() == Qt.LeftButton:
                    self.pan = True
                    self.last_mouse = event.position()
                    try:
                        self.viewport().setCursor(Qt.ClosedHandCursor)
                    except Exception:
                        pass
                    event.accept()
                    return
                super().mousePressEvent(event)
                return
        except Exception:
            pass
        if event.button() == Qt.RightButton:
            pos = self.mapToScene(event.position().toPoint())
            raw_items = self.scene().items(pos)
            items = self._filter_outer_group_items(raw_items, pos)
            for it in items:
                if isinstance(it, PortItem):
                    self.scene().selective_clear_port_edges(it)
                    self.append_mouse_log(f"清空端口连线：{it.node.spec.name}")
                    event.accept()
                    return
            for it in items:
                if isinstance(it, NodeItem):
                    super().mousePressEvent(event)
                    return
            for it in items:
                if isinstance(it, GroupFrameItem):
                    try:
                        if hasattr(it, 'contextMenuEvent'):
                            it.contextMenuEvent(event)
                            event.accept()
                            return
                    except Exception:
                        pass
            try:
                self._box_origin = event.position().toPoint()
                self._box_start_scene = pos
                try:
                    self._box_press_global = event.globalPosition().toPoint()
                except Exception:
                    self._box_press_global = QCursor.pos()
                self._box_rubber_band = CanvasRubberBand(self.viewport())
                self._box_rubber_band.update_theme_colors()
                self._box_rubber_band.setGeometry(QRect(self._box_origin, QSize()))
                self._box_rubber_band.show()
                self._box_from_right = True
                self.append_mouse_log('右键框选启停')
            except Exception:
                pass
            event.accept()
            return
        elif event.button() == Qt.LeftButton:
            pos = self.mapToScene(event.position().toPoint())
            raw_items = self.scene().items(pos)
            items = self._filter_outer_group_items(raw_items, pos)
            for it in items:
                if isinstance(it, PortItem):
                    self.scene().start_connection(it)
                    self.append_mouse_log(f"启停连接：{it.node.spec.name}")
                    event.accept()
                    return
            if len(items) == 0:
                if event.modifiers() & Qt.ShiftModifier:
                    self._box_origin = event.position().toPoint()
                    self._box_rubber_band = CanvasRubberBand(self.viewport())
                    self._box_rubber_band.update_theme_colors()
                    self._box_rubber_band.setGeometry(QRect(self._box_origin, QSize()))
                    self._box_rubber_band.show()
                    self._box_from_right = False
                    self.append_mouse_log('框选启停')
                else:
                    try:
                        if self.scene().selectedItems():
                            self.scene().clearSelection()
                            self.append_mouse_log('清除选中')
                    except Exception:
                        pass
                    self.pan = True
                    self.last_mouse = event.position()
                    self._pan_low_detail_active = False
                    self.setCursor(Qt.ClosedHandCursor)





                    try:
                        self.viewport().setCursor(Qt.ClosedHandCursor)
                    except Exception:
                        pass
                    self.append_mouse_log('拖动画布启停')
                    try:
                        if hasattr(self.scene(), 'set_panning'):
                            self.scene().set_panning(True)
                    except Exception:
                        pass
                    try:
                        self.overlay.raise_()
                    except Exception:
                        pass
                event.accept()
                return
        super().mousePressEvent(event)

    def _show_canvas_context_menu(self, event, scene_pos):
        m = QMenu(self)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        a_new = QAction(L('cv_new_group'), m)
        a_new.triggered.connect(lambda: self.scene().create_empty_group(scene_pos))
        m.addAction(a_new)
        m.addSeparator()
        a_select_all = QAction(L('cv_select_all'), m)
        a_select_all.setShortcut(_xcf31('热键全选', 'Ctrl+A'))
        a_select_all.triggered.connect(lambda: self._select_all_items())
        m.addAction(a_select_all)
        try:
            m.exec(QCursor.pos())
        except Exception:
            pass

    def _show_canvas_context_menu_at(self, global_pos):
        m = QMenu(self)
        try:
            m.setWindowFlags(m.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        scene_pos = self._box_start_scene
        if scene_pos is None:
            try:
                scene_pos = self.mapToScene(self.viewport().mapFromGlobal(global_pos))
            except Exception:
                scene_pos = None
        a_new = QAction(L('cv_new_group'), m)
        if scene_pos is not None:
            a_new.triggered.connect(lambda: self.scene().create_empty_group(scene_pos))
        else:
            a_new.setEnabled(False)
        m.addAction(a_new)
        m.addSeparator()
        a_select_all = QAction(L('cv_select_all'), m)
        a_select_all.setShortcut(_xcf31('热键全选', 'Ctrl+A'))
        a_select_all.triggered.connect(lambda: self._select_all_items())
        m.addAction(a_select_all)
        try:
            m.exec(global_pos)
        except Exception:
            pass

    def _select_all_items(self):
        try:
            for it in self.scene().items():
                if isinstance(it, (NodeItem, EdgeItem, GroupFrameItem)):
                    it.setSelected(True)
        except Exception:
            pass

    def _filter_outer_group_items(self, items, scene_pos):
        









        if not items:
            return items
        out = []
        for it in items:
            if isinstance(it, GroupFrameItem):
                try:
                    local_pos = it.mapFromScene(QPointF(scene_pos))
                    if not it.shape().contains(local_pos):


                        continue
                except Exception:
                    pass
            out.append(it)
        return out

    def mouseMoveEvent(self, event):
        if self.pan and self.last_mouse is not None:
            delta = event.position() - self.last_mouse
            self.last_mouse = event.position()
            try:
                if (not self._pan_low_detail_active) and (abs(float(delta.x())) > 2.0 or abs(float(delta.y())) > 2.0):
                    s = self.scene()
                    if s is not None and hasattr(s, 'set_low_detail'):
                        s.set_low_detail(True)
                    self._pan_low_detail_active = True
            except Exception:
                pass
            h = self.horizontalScrollBar()
            v = self.verticalScrollBar()
            h.setValue(h.value() - int(delta.x()))
            v.setValue(v.value() - int(delta.y()))
            event.accept()
            return
        if self._box_rubber_band is not None and self._box_origin is not None:
            cur = event.position().toPoint()
            rect = QRect(self._box_origin, cur).normalized()
            self._box_rubber_band.setGeometry(rect)
            event.accept()
            return
        pos = self.mapToScene(event.position().toPoint())
        if self.scene().pending_start_port is not None:
            snap = self._pick_connect_snap_port(pos)
            self._set_connect_snap_port(snap)
            if snap is not None:
                self.scene().update_pending_edge(snap.scenePos())
            else:
                self.scene().update_pending_edge(pos)
        else:
            self._clear_connect_snap_port()
            self.scene().update_pending_edge(pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.pan:
            self.pan = False
            self.setCursor(Qt.ArrowCursor)

            try:
                self.viewport().setCursor(Qt.ArrowCursor)
            except Exception:
                pass
            self.append_mouse_log('拖动画布中转')
            try:
                if hasattr(self.scene(), 'set_panning'):
                    self.scene().set_panning(False)
            except Exception:
                pass
            try:
                if self._pan_low_detail_active:
                    self._sync_low_detail_mode()
            except Exception:
                pass
            self._pan_low_detail_active = False
            try:
                self.overlay.raise_()
            except Exception:
                pass
            try:
                self.resetCachedContent()
            except Exception:
                pass
            event.accept()
            return
        if event.button() == Qt.LeftButton and self._box_rubber_band is not None and not self._box_from_right:
            rect = self._box_rubber_band.geometry()
            self._box_rubber_band.hide()
            self._box_rubber_band.deleteLater()
            self._box_rubber_band = None
            self._box_origin = None
            self._box_from_right = False
            if rect.width() > 4 or rect.height() > 4:
                self.scene().clearSelection()
                top_left = self.mapToScene(rect.topLeft())
                bottom_right = self.mapToScene(rect.bottomRight())
                scene_rect = QRectF(top_left, bottom_right).normalized()
                for it in self.scene().items(scene_rect, Qt.IntersectsItemShape):
                    if isinstance(it, (NodeItem, EdgeItem, GroupFrameItem)):
                        it.setSelected(True)
                sel = self.scene().selectedItems()
                nodes = sum(1 for i in sel if isinstance(i, NodeItem))
                edges = sum(1 for i in sel if isinstance(i, EdgeItem))
                self.append_mouse_log(f"框选中转：选中卡片{nodes} 个，连线{edges} 条")
            else:
                self.append_mouse_log('框选取消')
            event.accept()
            return
        if event.button() == Qt.RightButton and self._box_rubber_band is not None and self._box_from_right:
            rect = self._box_rubber_band.geometry()
            self._box_rubber_band.hide()
            self._box_rubber_band.deleteLater()
            self._box_rubber_band = None
            press_global = self._box_press_global
            self._box_origin = None
            self._box_from_right = False
            self._box_press_global = None
            if rect.width() > 4 or rect.height() > 4:

                self._suppress_next_context_menu = True
                self.scene().clearSelection()
                top_left = self.mapToScene(rect.topLeft())
                bottom_right = self.mapToScene(rect.bottomRight())
                scene_rect = QRectF(top_left, bottom_right).normalized()
                for it in self.scene().items(scene_rect, Qt.IntersectsItemShape):
                    if isinstance(it, (NodeItem, EdgeItem, GroupFrameItem)):
                        it.setSelected(True)
                sel = self.scene().selectedItems()
                nodes = sum(1 for i in sel if isinstance(i, NodeItem))
                edges = sum(1 for i in sel if isinstance(i, EdgeItem))
                self.append_mouse_log(f"右键框选中转：选中卡片{nodes} 个，连线{edges} 条")
            else:
                try:
                    self._show_canvas_context_menu_at(press_global)
                except Exception:
                    pass
                self.append_mouse_log('右键菜单')
            event.accept()
            return
        if event.button() == Qt.LeftButton:
            pos = self.mapToScene(event.position().toPoint())
            items = self.scene().items(pos)
            for it in items:
                if isinstance(it, PortItem):
                    startp = self.scene().pending_start_port
                    ok = self.scene().finish_connection(it)
                    self._clear_connect_snap_port()
                    if startp:
                        if ok:
                            self.append_mouse_log(f"完成连接：{startp.node.spec.name} → {it.node.spec.name}")
                        else:
                            reason = self.scene()._last_connection_reason or '连接被拒绝'
                            self.append_mouse_log(f"连接被拒绝：{reason}")
                    event.accept()
                    return
            startp = self.scene().pending_start_port
            if startp:
                snap = self._connect_snap_port
                if snap is None:
                    snap = self._pick_connect_snap_port(pos)
                if snap is not None:
                    ok = self.scene().finish_connection(snap)
                    self._clear_connect_snap_port()
                    if ok:
                        self.append_mouse_log(f"完成连接：{startp.node.spec.name} → {snap.node.spec.name}")
                    else:
                        reason = self.scene()._last_connection_reason or '连接被拒绝'
                        self.append_mouse_log(f"连接被拒绝：{reason}")
                    event.accept()
                    return
            had_pending = (self.scene().pending_edge is not None and self.scene().pending_start_port is not None)
            self.scene().finish_connection(None)
            self._clear_connect_snap_port()
            if had_pending:
                self.append_mouse_log('取消连接')
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):


        if self._suppress_next_context_menu:
            self._suppress_next_context_menu = False
            try:
                event.accept()
            except Exception:
                pass
            return
        super().contextMenuEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_overlay_geometry()
        self._update_empty_overlay()

    def _update_empty_overlay(self):
        r = self.viewport().rect()
        self._empty_overlay.setGeometry(r)

    def set_empty_overlay_visible(self, visible: bool):
        if visible and not self._empty_overlay.isVisible():
            self.resetTransform()
            self.centerOn(0, 0)
        self._empty_overlay.setVisible(visible)

    def show_toast(self, text, duration=2000):
        if self._toast is None:
            self._toast = ToastNotification(self, text, duration)
        else:
            self._toast._label.setText(text)
            self._toast._duration = duration
            self._toast.adjustSize()
        self._toast.show_toast()

    def update_overlay_geometry(self):
        if not self._overlay_enabled:
            return
        r = self.viewport().rect()
        h = min(self._overlay_h, max(60, int(r.height() * 0.26)))
        self.overlay.setGeometry(0, r.height() - h, r.width(), h)
        lh = self.ov_log.fontMetrics().lineSpacing()
        avail = max(28, h - 14)
        visible_raw = max(3, int(avail / lh))
        self._log_visible_lines = min(self._log_preferred_lines, visible_raw)
        try:
            docm = int(self.ov_log.document().documentMargin())
        except Exception:
            docm = 2
        fw = int(self.ov_log.frameWidth())
        self.ov_log.setFixedHeight(self._log_visible_lines * lh + docm * 2 + fw * 2 + 2)
        self.ov_log.setPlainText('\n'.join(self._log_lines[-self._log_visible_lines:]))

    def dragEnterEvent(self, event):
        md = event.mimeData()
        if md.hasFormat('application/x-af-spec'):
            event.acceptProposedAction()
            self.drop_pulse_active = True
            self.viewport().update()
            self._drag_start_time = time.time()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        md = event.mimeData()
        if md.hasFormat('application/x-af-spec'):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        if self.drop_pulse_active:
            self.drop_pulse_active = False
            self.viewport().update()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        md = event.mimeData()
        if md.hasFormat('application/x-af-spec'):

            event.acceptProposedAction()
            self.drop_pulse_active = False
            self.viewport().update()

            data = md.data('application/x-af-spec')
            try:
                spec_name = bytes(data).decode('utf-8')
            except Exception:
                spec_name = str(data)
            if self.scene().active_workflow_name:
                pos = self.mapToScene(event.pos())

                try:
                    vp_rect = self.viewport().rect()
                    tl = self.mapToScene(vp_rect.topLeft())
                    br = self.mapToScene(vp_rect.bottomRight())
                    visible_rect = QRectF(tl, br)
                    node_w = 200.0
                    node_h = 260.0
                    margin = 10.0
                    clamped_x = max(visible_rect.left() + margin,
                                    min(pos.x(), visible_rect.right() - node_w - margin))
                    clamped_y = max(visible_rect.top() + margin,
                                    min(pos.y(), visible_rect.bottom() - node_h - margin))
                    pos = QPointF(clamped_x, clamped_y)
                except Exception:
                    pass
                self.scene().add_node(spec_name, pos, self.scene().active_workflow_name)
            self._drag_start_time = None
        else:
            super().dropEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)

    def suggest_center_position(self):
        base = self.mapToScene(self.viewport().rect().center())
        center = base + QPointF(-72, -54)
        scene = self.scene()
        cand = [QPointF(0, 0), QPointF(-36, -24), QPointF(24, -24), QPointF(-36, 24), QPointF(24, 24), QPointF(-60, 0), QPointF(60, 0), QPointF(0, -60), QPointF(0, 60)]
        def overlaps(p):
            for n in scene.nodes.values():
                nc = n.mapToScene(n.boundingRect().center())
                dx = abs(p.x() - nc.x())
                dy = abs(p.y() - nc.y())
                if dx < 80 and dy < 50:
                    return True
            return False
        for off in cand:
            p = center + off
            if not overlaps(p):
                return p
        return center

    def update_mouse_status(self):
        sel = self.scene().selectedItems()
        if not sel:
            self.append_mouse_log('鼠标：未选中')
            return
        if len(sel) == 1:
            it = sel[0]
            if isinstance(it, NodeItem):
                self.append_mouse_log(f"选中卡片：{it.spec.name}")
            elif isinstance(it, EdgeItem):
                a = it.start_port.node.spec.name if it.start_port else '?'
                b = it.end_port.node.spec.name if it.end_port else '?'
                self.append_mouse_log(f"选中连线：{a} → {b}")
            else:
                self.append_mouse_log('鼠标：选中项')
        else:
            nodes = sum(1 for i in sel if isinstance(i, NodeItem))
            edges = sum(1 for i in sel if isinstance(i, EdgeItem))
            self.append_mouse_log(f"选中卡片{nodes} 个，连线{edges} 条")

    def keyPressEvent(self, event):

        try:
            if getattr(self.scene(), 'engine_locked', False):
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            from mainapp.script_engine.hotkeys import hotkeys_enabled
            if not hotkeys_enabled():
                try:
                    super().keyPressEvent(event)
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            mods = event.modifiers()
            if (mods & Qt.ControlModifier) and event.key() == Qt.Key_G:
                if mods & Qt.ShiftModifier:
                    cnt = self.scene().ungroup_selected()
                    self.append_mouse_log(f"解组：{cnt} 个组")
                    try:
                        if cnt > 0:
                            self.show_toast(L('cv_ungrouped').format(count=cnt), duration=1500)
                    except Exception:
                        pass
                else:
                    grp = self.scene().create_group_from_selection()
                    if grp is not None:
                        self.append_mouse_log(f"新建组：{grp.name}")
                        try:
                            self.show_toast(L('cv_group_created').format(name=grp.name), duration=1500)
                        except Exception:
                            pass
                    else:
                        try:
                            self.show_toast(L('cv_group_first'), duration=1500)
                        except Exception:
                            pass
                event.accept()
                return
            if event.key() == Qt.Key_F2:
                for it in self.scene().selectedItems():
                    if isinstance(it, GroupFrameItem):
                        try:
                            it.begin_rename(self)
                        except Exception:
                            pass
                        event.accept()
                        return
            if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
                step = 10.0 if (mods & Qt.ShiftModifier) else 1.0
                dx, dy = 0.0, 0.0
                if event.key() == Qt.Key_Up:
                    dy = -step
                elif event.key() == Qt.Key_Down:
                    dy = step
                elif event.key() == Qt.Key_Left:
                    dx = -step
                elif event.key() == Qt.Key_Right:
                    dx = step
                consumed = False
                for it in self.scene().selectedItems():
                    if isinstance(it, GroupFrameItem):
                        try:
                            it.nudge(dx, dy)
                            consumed = True
                        except Exception:
                            pass
                if consumed:
                    event.accept()
                    return
            if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
                sel = self.scene().selectedItems()
                nodes = sum(1 for i in sel if isinstance(i, NodeItem))
                edges = sum(1 for i in sel if isinstance(i, EdgeItem))
                groups = sum(1 for i in sel if isinstance(i, GroupFrameItem))
                self.scene().remove_selected()
                self.append_mouse_log(f"删除：卡片{nodes} 个，连线{edges} 条，组{groups} 个")
                event.accept()
                return
        except Exception:
            pass
        super().keyPressEvent(event)


class WorkflowLibraryWidget(QWidget):
    def __init__(self, scene, main):
        super().__init__()
        self.scene = scene
        self.main = main
        self.tree = ScriptTree()
        self.tree.setHeaderHidden(True)
        self.tree.setFocusPolicy(Qt.NoFocus)
        self.tree.setExpandsOnDoubleClick(False)
        self.workflow_count = 1
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self.tree)
        self.setLayout(layout)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.itemSelectionChanged.connect(self.on_selection_changed)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.on_tree_context)

    def _top_level_workflow_names(self):
        names = set()
        try:
            n = int(self.tree.topLevelItemCount())
        except Exception:
            n = 0
        for i in range(n):
            try:
                it = self.tree.topLevelItem(i)
            except Exception:
                it = None
            if it is None:
                continue
            try:
                t = str(it.text(0) or "").strip()
            except Exception:
                t = ""
            if t:
                names.add(t)
        return names

    def _pick_new_workflow_name(self, base: str = None):
        base = str(base or "").strip() or L('wl_new_script')
        names = self._top_level_workflow_names()
        try:
            if self.main is not None and hasattr(self.main, '_disk_script_names'):
                names |= set(self.main._disk_script_names() or set())
        except Exception:
            pass
        k = 1
        while True:
            cand = f"{base}{k}"
            if cand not in names:
                return cand
            k += 1

    def add_new_workflow(self):
        name = self._pick_new_workflow_name(L('wl_new_script'))


        root = QTreeWidgetItem([name])
        root.setFlags(root.flags() & ~Qt.ItemIsEditable)
        root.setExpanded(True)
        self.tree.addTopLevelItem(root)
        try:
            self.tree.setCurrentItem(root)
        except Exception:
            pass
        try:
            self.main.edit_script(root.text(0))
        except Exception:
            pass

    def add_workflow_with_name(self, name):
        name = str(name or "").strip()
        if not name:
            return

        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it is not None and str(it.text(0) or "").strip() == name:
                return
        root = QTreeWidgetItem([name])
        root.setFlags(root.flags() & ~Qt.ItemIsEditable)
        root.setExpanded(True)
        self.tree.addTopLevelItem(root)

    def on_item_double_clicked(self, item, column):
        if item.parent() is None:
            self.main.edit_script(item.text(column))
            return

    def on_item_clicked(self, item, column):
        if item and item.parent() is None:
            self.main.edit_script(item.text(column))

    def on_selection_changed(self):
        sel = self.tree.selectedItems()
        if not sel:


            if not self.main._maybe_save_current():

                name = str(self.main.active_script or "").strip()
                if name:
                    for i in range(self.tree.topLevelItemCount()):
                        it = self.tree.topLevelItem(i)
                        if it is not None and str(it.text(0) or "").strip() == name:
                            self.tree.blockSignals(True)
                            self.tree.setCurrentItem(it)
                            self.tree.blockSignals(False)
                            break
                return
            self.main.clear_active_script()

    def on_tree_context(self, pos):
        item = self.tree.itemAt(pos)
        if not item:
            return
        root = item
        while root.parent():
            root = root.parent()
        menu = QMenu(self)
        try:
            menu.setWindowFlags(menu.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        act_rename = QAction(L('ui_rename'), self)
        act_del = QAction(L('ui_delete_script'), self)
        act_up = QAction(L('ui_move_up'), self)
        act_down = QAction(L('ui_move_down'), self)
        act_pack = QAction(L('btn_pack_exe'), self)
        menu.addAction(act_rename)
        menu.addAction(act_del)
        menu.addAction(act_up)
        menu.addAction(act_down)
        menu.addSeparator()
        menu.addAction(act_pack)
        act_rename.triggered.connect(lambda: self.rename_script(root))
        act_del.triggered.connect(lambda: self.delete_selected_or_one(root))
        act_up.triggered.connect(lambda: self.move_top_level(root, -1))
        act_down.triggered.connect(lambda: self.move_top_level(root, 1))
        act_pack.triggered.connect(lambda: self._pack_script_to_exe(root.text(0)))
        menu.exec(self.tree.mapToGlobal(pos))

    def _pack_script_to_exe(self, name):
        
        try:
            from mainapp.zujian.package_dialog import PackageExeDialog
            dlg = PackageExeDialog(self)
            try:
                idx = dlg.cmb_script.findText(str(name or "").strip())
                if idx >= 0:
                    dlg.cmb_script.setCurrentIndex(idx)
            except Exception:
                pass
            try:
                host = getattr(self, 'main', None) or self
                if host is not self and hasattr(host, 'register_follow_window'):
                    host.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            import traceback
            traceback.print_exc()

    def move_top_level(self, root, delta):
        idx = self.tree.indexOfTopLevelItem(root)
        new_idx = idx + delta
        if new_idx < 0 or new_idx >= self.tree.topLevelItemCount():
            return
        self.tree.takeTopLevelItem(idx)
        self.tree.insertTopLevelItem(new_idx, root)
        root.setExpanded(True)

    def rename_script(self, root):
        old = root.text(0)
        from mainapp.zujian.dialog_behavior import ask_rename
        text, ok = ask_rename(self, L('cm_rename_script'), L('cm_script_name'), text=old)
        if ok and text.strip():
            root.setText(0, text.strip())
            self.main.rename_script(old, text.strip())

    def delete_selected_or_one(self, root):
        sels = [it for it in self.tree.selectedItems() if it.parent() is None]
        if len(sels) > 1:
            for it in sels:
                self.main.delete_script(it.text(0))
        else:
            self.main.delete_script(root.text(0))

class ScriptTree(QTreeWidget):
    def __init__(self):
        super().__init__()
        try:
            self.setSelectionMode(QAbstractItemView.ExtendedSelection)
            self.setSelectionBehavior(QAbstractItemView.SelectRows)
        except Exception:
            pass
        self._rb = None
        self._rb_origin = None
        self.viewport().installEventFilter(self)

    def mousePressEvent(self, event):
        it = self.itemAt(event.pos())
        if it is None:
            self.clearSelection()
        super().mousePressEvent(event)

    def eventFilter(self, obj, ev):
        if obj is self.viewport():
            if ev.type() == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                self._rb_origin = ev.pos()
                return False
            if ev.type() == QEvent.MouseMove and (ev.buttons() & Qt.LeftButton):
                if self._rb_origin is not None:
                    rect = QRect(self._rb_origin, ev.pos()).normalized()
                    if self._rb is None:
                        self._rb = QRubberBand(QRubberBand.Rectangle, self.viewport())
                        self._rb.show()
                    self._rb.setGeometry(rect)
                    for i in range(self.topLevelItemCount()):
                        it = self.topLevelItem(i)
                        r = self.visualItemRect(it)
                        it.setSelected(rect.intersects(r))
                return False
            if ev.type() == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                if self._rb is not None:
                    self._rb.hide()
                    self._rb.deleteLater()
                    self._rb = None
                self._rb_origin = None
                return False
        return super().eventFilter(obj, ev)

class ComponentLibraryWidget(QWidget):

    _LABEL_KEYS = {
        '启停模块': 'ml_power',
        '参数中转': 'ml_relay',
        '键鼠录制': 'ml_record',
        '图片条件': 'ml_image',
        'OCR条件': 'ml_ocr',
        '颜色条件': 'ml_color',
        '侦测': 'ml_change',
        '间隔延迟': 'ml_delay',
        '系统操作': 'ml_system',
        '键盘操作': 'ml_keyboard',
        '鼠标操作': 'ml_mouse',
    }

    def __init__(self, scene):
        super().__init__()
        self.scene = scene
        self.buttons = {}
        self.display_to_spec = {
            '启停模块': '启停',
            '参数中转': '中转',
            '键鼠录制': '录制',
            '图片条件': '图片',
            'OCR条件': 'OCR',
            '颜色条件': '颜色',
            '侦测': '变化',
            '间隔延迟': '延迟',
            '系统操作': '系统',
            '键盘操作': '键盘',
            '鼠标操作': '鼠标',
        }
        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        names = [
            '启停模块',
            '间隔延迟',
            '颜色条件',
            'OCR条件',
            '图片条件',
            '侦测',
            '键盘操作',
            '鼠标操作',
            '系统操作',
            '参数中转',
            '键鼠录制',
        ]
        for i, n in enumerate(names):
            btn = DraggableButton(n, self)
            self.buttons[n] = btn
            f = QFont()
            f.setPointSize(9)
            btn.setFont(f)
            btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
            try:
                btn.setMinimumWidth(0)
                btn.setStyleSheet('padding: 4px 6px;')
            except Exception:
                pass
            btn.clicked.connect(lambda checked=False, d=n: self.on_add(d))
            layout.addWidget(btn)
            layout.setStretch(i, 1)
        self.setLayout(layout)
        self.retranslate()
        self.apply_icons()

    def retranslate(self):
        




        align_left = False
        try:
            from mainapp.zujian.lang_table import current_lang
            align_left = str(current_lang() or "") in ('en', 'ko')
        except Exception:
            align_left = False
        for n, btn in self.buttons.items():
            k = self._LABEL_KEYS.get(str(n or ""))
            if not k:
                continue
            try:
                btn.setText(L(k))
            except Exception:
                pass
            try:
                if hasattr(btn, 'set_align_left'):
                    btn.set_align_left(align_left)
            except Exception:
                pass

    def set_locked(self, locked: bool) -> None:
        for btn in self.buttons.values():
            try:
                btn.setEnabled(not locked)
            except Exception:
                pass

    def apply_icons(self):
        t = current_theme()
        theme_name = getattr(t, 'name', 'light')
        transparent_bg = QColor(0, 0, 0, 0)
        mapping = {
            '启停模块': 'module_power',
            '参数中转': 'module_logic',
            '键鼠录制': 'module_record',
            '图片条件': 'module_image',
            'OCR条件': 'module_ocr',
            '颜色条件': 'module_color',
            '侦测': 'module_change',
            '间隔延迟': 'module_delay',
            '系统操作': 'module_system',
            '键盘操作': 'module_keyboard',
            '鼠标操作': 'module_mouse',
        }
        for label, btn in self.buttons.items():
            key = mapping.get(label)
            if not key:
                continue
            try:
                bg, fg, accent = _x430b(key, theme_name)
            except Exception:
                continue
            btn.setIcon(_x368a(key, fg, transparent_bg, accent, hover_bg_color=bg))
            btn.setIconSize(QSize(22, 22))
            try:
                btn.setStyleSheet('padding: 4px 6px;')
            except Exception:
                pass

    def on_add(self, display_name):
        spec_name = self.display_to_spec.get(display_name, display_name)
        if not self.scene.active_workflow_name:
            return
        view = self.scene.views()[0] if self.scene.views() else None
        if not view:
            return
        pos = self.scene._get_fast_place_position(self.scene.active_workflow_name, view)
        self.scene.add_node(spec_name, pos, self.scene.active_workflow_name)


class DraggableButton(CenteredIconTextButton):
    def __init__(self, label, comp_lib):
        super().__init__(label)
        self.comp_lib = comp_lib

        self._canonical = str(label or "")
        self._press_pos = None
        self._dragging = False

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press_pos = event.pos()
            self._dragging = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_pos is not None and (event.buttons() & Qt.LeftButton):
            delta = event.pos() - self._press_pos
            if not self._dragging and (abs(delta.x()) > 3 or abs(delta.y()) > 3):
                self._dragging = True
                self.start_drag(event)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._press_pos = None
        self._dragging = False
        super().mouseReleaseEvent(event)

    def start_drag(self, event):
        if not self.comp_lib.scene.active_workflow_name:
            self._press_pos = None
            self._dragging = False
            return

        display_name = str(getattr(self, '_canonical', "") or self.text())
        drag = QDrag(self)
        mime = QMimeData()
        spec_name = self.comp_lib.display_to_spec.get(display_name, display_name)
        try:
            mime.setData('application/x-af-spec', QByteArray(spec_name.encode('utf-8')))
        except Exception:
            mime.setText(spec_name)
        drag.setMimeData(mime)
        try:
            icon = self.icon()
            pm = icon.pixmap(self.iconSize()) if not icon.isNull() else QPixmap()
            if not pm.isNull():
                drag.setPixmap(pm)
                drag.setHotSpot(QPoint(pm.width() // 2, pm.height() // 2))
        except Exception:
            pass
        drag.exec(Qt.CopyAction)

    

class MiddleControlsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.buttons = {}
        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        for text in ['窗口绑定']:
            btn = CenteredIconTextButton(text)
            self.buttons[text] = btn
            f = QFont()
            f.setPointSize(9)
            btn.setFont(f)
            btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
            try:
                btn.setMinimumWidth(0)
                btn.setStyleSheet('padding: 4px 6px;')
            except Exception:
                pass
            layout.addWidget(btn)
        layout.setStretch(0, 1)
        row = QHBoxLayout()
        run_btn = CenteredIconTextButton('运行')
        stop_btn = CenteredIconTextButton('停止')
        self.buttons['运行'] = run_btn
        self.buttons['停止'] = stop_btn
        f = QFont()
        f.setPointSize(9)
        for b in (run_btn, stop_btn):
            b.setFont(f)
            b.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
            try:
                b.setMinimumWidth(0)
                b.setStyleSheet('padding: 4px 6px;')
            except Exception:
                pass
        row.addWidget(run_btn)
        row.addWidget(stop_btn)
        layout.addLayout(row)
        layout.setStretch(1, 1)
        hotkey_btn = CenteredIconTextButton('打包为EXE')
        self.buttons['打包为EXE'] = hotkey_btn
        hf = QFont()
        hf.setPointSize(9)
        hotkey_btn.setFont(hf)
        hotkey_btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
        try:
            hotkey_btn.setMinimumWidth(0)
            hotkey_btn.setStyleSheet('padding: 4px 6px;')
        except Exception:
            pass
        layout.addWidget(hotkey_btn)
        layout.setStretch(2, 1)
        yolo_btn = CenteredIconTextButton('YOLO训练')
        self.buttons['YOLO训练'] = yolo_btn
        yf = QFont()
        yf.setPointSize(9)
        yolo_btn.setFont(yf)
        yolo_btn.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Expanding)
        try:
            yolo_btn.setMinimumWidth(0)
            yolo_btn.setStyleSheet('padding: 4px 6px;')
        except Exception:
            pass
        layout.addWidget(yolo_btn)
        layout.setStretch(3, 1)
        self.setLayout(layout)
        self.apply_icons()

    def apply_icons(self):
        t = current_theme()
        theme_name = getattr(t, 'name', 'light')
        transparent_bg = QColor(0, 0, 0, 0)
        mapping = {
            '窗口绑定': 'control_window_bind',
            '运行': 'control_run',
            '停止': 'control_stop',
            '打包为EXE': 'control_package',
            'YOLO训练': 'control_yolo',
        }
        for label, btn in self.buttons.items():
            key = mapping.get(label)
            if not key:
                continue
            bg, fg, accent = _x430b(key, theme_name)
            btn.setIcon(_x368a(key, fg, transparent_bg, accent, hover_bg_color=bg))
            btn.setIconSize(QSize(22, 22))
            try:
                btn.setStyleSheet('padding: 4px 6px;')
            except Exception:
                pass


class InspectorWidget(QWidget):
    def __init__(self, scene):
        super().__init__()
        self.scene = scene
        self.form = QFormLayout()
        container = QWidget()
        container.setObjectName('InspectorContainer')
        container.setLayout(self.form)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(container)
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self.scroll)
        self.setLayout(layout)
        self.scene.selectionChanged.connect(self.refresh)
        self.current_node = None

    def refresh(self):
        while self.form.rowCount():
            self.form.removeRow(0)
        sel = self.scene.selectedItems()
        self.current_node = None
        for it in sel:
            if isinstance(it, NodeItem):
                self.current_node = it
                break
        if not self.current_node:
            return
        for k, v in self.current_node.params.items():
            le = QLineEdit(str(v))
            le.editingFinished.connect(lambda k=k, le=le: self.on_edit(k, le.text()))
            self.form.addRow(QLabel(k), le)

    def on_edit(self, key, val):
        if not self.current_node:
            return
        try:
            if val.isdigit():
                self.current_node.params[key] = int(val)
            else:
                self.current_node.params[key] = float(val)
        except:
            self.current_node.params[key] = val
        if hasattr(getattr(self, 'scene', None), '_dirty_callback') and self.scene._dirty_callback:
            self.scene._dirty_callback()
        self.current_node.update()


class CompositeNodeSettingsDialog(QDialog):
    def __init__(self, parent=None, view=None, node_item=None):
        super().__init__(parent)
        self._view = view
        self._node_item = node_item

        self._base_title = L('ui_card_settings')
        self.setWindowTitle(self._base_title)
        self._apply_title_with_card_id()
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

    def _apply_title_with_card_id(self):
        try:
            card_id = str(getattr(self._node_item, 'card_id', "") or "").strip()
            if card_id:
                self.setWindowTitle(f"{self._base_title} · ID:{card_id}")
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        self.listw = QListWidget()
        try:
            self.listw.setSelectionMode(QAbstractItemView.SingleSelection)
        except Exception:
            pass
        root.addWidget(self.listw, 1)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)

        self.btn_add = QPushButton(L('cm_add'))
        self.btn_del = QPushButton(L('cm_delete'))
        self.btn_up = QPushButton(L('cm_up'))
        self.btn_down = QPushButton(L('cm_down'))
        self.btn_cfg = QPushButton(L('cm_config'))
        self.btn_apply = QPushButton(L('btn_apply'))
        self.btn_close = QPushButton(L('btn_close'))

        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(self.btn_del)
        btn_row.addWidget(self.btn_up)
        btn_row.addWidget(self.btn_down)
        btn_row.addWidget(self.btn_cfg)
        btn_row.addStretch(1)
        btn_row.addWidget(self.btn_apply)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        self.setLayout(root)

        self._titles = []
        self._settings = []
        self._displays = []
        self._dirty = False
        self._load_from_node()
        self._refresh_list()

        self.btn_add.clicked.connect(self._on_add)
        self.btn_del.clicked.connect(self._on_del)
        self.btn_up.clicked.connect(lambda: self._on_move(-1))
        self.btn_down.clicked.connect(lambda: self._on_move(1))
        self.btn_cfg.clicked.connect(self._on_cfg)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_close.clicked.connect(self._on_close_clicked)
        try:
            self.listw.itemDoubleClicked.connect(lambda *_: self._on_cfg())
        except Exception:
            pass

    def _node_kind(self):
        try:
            return str(getattr(getattr(self._node_item, 'spec', None), 'name', "") or "")
        except Exception:
            return ""

    def _allowed_members(self):
        kind = self._node_kind()
        if kind == '顺序':
            return ['键盘', '鼠标', '延迟', '系统']
        if kind == '组合':
            return ['颜色', '图片', 'OCR', '变化']
        return []

    def _ensure_member_settings(self, titles):
        settings = list(self._settings or [])
        try:
            target_len = len(list(titles or []))
        except Exception:
            target_len = 0
        if len(settings) > target_len:
            settings = list(settings[:target_len])
        while len(settings) < target_len:
            settings.append({})
        self._settings = settings
        return settings

    def _ensure_member_displays(self, titles):
        try:
            displays = list(self._displays or [])
        except Exception:
            displays = []
        if not isinstance(displays, list):
            displays = []
        try:
            target_len = len(list(titles or []))
        except Exception:
            target_len = 0
        if len(displays) > target_len:
            displays = list(displays[:target_len])
        while len(displays) < target_len:
            displays.append("")
        self._displays = displays
        return displays

    def _load_from_node(self):
        n = self._node_item
        if n is None:
            self._titles = []
            self._settings = []
            self._displays = []
            return
        params = getattr(n, 'params', {}) or {}
        titles = list(params.get('成员', []) or [])
        raw_settings = params.get('成员设置', [])
        if not isinstance(raw_settings, list):
            raw_settings = []
        settings = []
        for i in range(len(titles)):
            entry = {}
            try:
                if i < len(raw_settings) and isinstance(raw_settings[i], dict):
                    entry = copy.deepcopy(raw_settings[i])
            except Exception:
                entry = dict(raw_settings[i]) if (i < len(raw_settings) and isinstance(raw_settings[i], dict)) else {}
            settings.append(entry)
        self._titles = titles
        self._settings = settings
        self._ensure_member_settings(self._titles)

        try:
            raw_displays = list(params.get('成员显示', []) or [])
        except Exception:
            raw_displays = []
        if not isinstance(raw_displays, list):
            raw_displays = []
        displays = []
        for i in range(len(titles)):
            try:
                v = str(raw_displays[i] or "").strip() if i < len(raw_displays) else ""
            except Exception:
                v = ""
            displays.append(v)
        self._displays = displays
        self._ensure_member_displays(self._titles)

    def _selected_index(self):
        try:
            r = self.listw.currentRow()
            return int(r)
        except Exception:
            return -1

    def _refresh_list(self):
        try:
            self.listw.clear()
        except Exception:
            return
        for i, t in enumerate(list(self._titles or []), start=1):
            item = QListWidgetItem(f"#{i} {lspec(t)}")
            self.listw.addItem(item)
        try:
            if self.listw.count() > 0 and self._selected_index() < 0:
                self.listw.setCurrentRow(0)
        except Exception:
            pass

    def closeEvent(self, event):
        if self._dirty:
            try:
                from mainapp.zujian.dialog_behavior import show_unsaved_changes_prompt
                choice = show_unsaved_changes_prompt(self)
            except Exception:
                choice = 'cancel'
            if choice == 'apply':
                self._on_apply()
                _trigger_global_save(self)
                event.accept()
            elif choice == 'discard':
                event.accept()
            else:
                event.ignore()
                return
        else:
            event.accept()
        super().closeEvent(event)

    def _on_close_clicked(self):
        if self._dirty:
            try:
                from mainapp.zujian.dialog_behavior import show_unsaved_changes_prompt
                choice = show_unsaved_changes_prompt(self)
            except Exception:
                choice = 'cancel'
            if choice == 'apply':
                self._on_apply()
                _trigger_global_save(self)
                self.close()
            elif choice == 'discard':
                self.close()
        else:
            self.close()

    def _on_add(self):
        allowed = self._allowed_members()
        if not allowed:
            return
        try:

            allowed_displays = [lspec(a) for a in allowed]
            val, ok = QInputDialog.getItem(self, L('cm_add_member'), L('cm_type'), allowed_displays, 0, False)
        except Exception:
            ok = False
            val = ""
        if not ok:
            return
        t = lspec_rev(str(val or "").strip())
        if t not in allowed:
            t = ""
        if not t:
            return
        self._titles.append(t)
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        try:
            if t == '图片' and isinstance(self._settings, list) and self._settings:
                entry = self._settings[-1] if isinstance(self._settings[-1], dict) else {}
                if not isinstance(self._settings[-1], dict):
                    self._settings[-1] = entry
                used = set()
                for mp in list(self._settings or []):
                    if not isinstance(mp, dict):
                        continue
                    try:
                        v = int(mp.get('图片条件序号', 0) or 0)
                    except Exception:
                        v = 0
                    if v >= 1:
                        used.add(int(v))
                from mainapp.zujian.image_recognition import ensure_image_condition_storage
                ensure_image_condition_storage(self._node_item, member_params=entry, reserved_indices=used)
        except Exception:
            pass
        self._refresh_list()
        self._dirty = True
        try:
            self.listw.setCurrentRow(max(0, len(self._titles) - 1))
        except Exception:
            pass

    def _on_del(self):
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._titles):
            return


        try:
            removed_spec = str(self._titles[idx] or "").strip()
        except Exception:
            removed_spec = ""

        removed_display = ""
        try:
            if 0 <= idx < len(self._displays):
                removed_display = str(self._displays[idx] or "").strip()
        except Exception:
            removed_display = ""
        try:
            saved_ids = list(self._node_item.params.get('成员ID', []) or [])
            removed_id = str(saved_ids[idx] or "").strip() if 0 <= idx < len(saved_ids) else ""
        except Exception:
            removed_id = ""
        try:
            self._titles.pop(idx)
        except Exception:
            return
        try:
            if idx < len(self._settings):
                self._settings.pop(idx)
        except Exception:
            pass
        try:
            if 0 <= idx < len(self._displays):
                self._displays.pop(idx)
        except Exception:
            pass

        try:
            saved_ids2 = list(self._node_item.params.get('成员ID', []) or [])
            if 0 <= idx < len(saved_ids2):
                saved_ids2.pop(idx)
                self._node_item.params['成员ID'] = saved_ids2
                try:
                    sc0 = self._node_item.scene()
                    if sc0 is not None and removed_id and hasattr(sc0, 'used_card_ids'):
                        sc0.used_card_ids.discard(removed_id)
                except Exception:
                    pass
        except Exception:
            pass
        if removed_spec in {'图片', '录制'} and removed_id:
            try:
                sc = self._node_item.scene() if self._node_item is not None else None
                if sc is not None and hasattr(sc, 'mark_member_pending_deletion'):
                    sc.mark_member_pending_deletion(
                        removed_id,
                        removed_display or removed_spec,
                        workflow_name=getattr(self._node_item, 'workflow_name', None),
                    )
            except Exception:
                pass
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        self._refresh_list()
        self._dirty = True
        try:
            self.listw.setCurrentRow(min(idx, max(0, self.listw.count() - 1)))
        except Exception:
            pass

    def _on_move(self, delta: int):
        idx = self._selected_index()
        j = int(idx) + int(delta)
        if idx < 0 or j < 0:
            return
        if idx >= len(self._titles) or j >= len(self._titles):
            return
        try:
            self._titles[idx], self._titles[j] = self._titles[j], self._titles[idx]
        except Exception:
            return
        try:
            if idx < len(self._settings) and j < len(self._settings):
                self._settings[idx], self._settings[j] = self._settings[j], self._settings[idx]
        except Exception:
            pass
        try:
            self._ensure_member_displays(self._titles)
            if idx < len(self._displays) and j < len(self._displays):
                self._displays[idx], self._displays[j] = self._displays[j], self._displays[idx]
        except Exception:
            pass

        try:
            saved_ids2 = list(self._node_item.params.get('成员ID', []) or [])
            while len(saved_ids2) < len(self._titles):
                saved_ids2.append("")
            saved_ids2[idx], saved_ids2[j] = saved_ids2[j], saved_ids2[idx]
            self._node_item.params['成员ID'] = saved_ids2[: len(self._titles)]
        except Exception:
            pass
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        self._refresh_list()
        self._dirty = True
        try:
            self.listw.setCurrentRow(j)
        except Exception:
            pass

    def _open_member_editor(self, name: str, proxy):
        vw = self._view
        if vw is None:
            return
        try:
            if name == '颜色':
                from mainapp.zujian.color_recognition import show_color_recognition_editor
                show_color_recognition_editor(vw, proxy)
                return
            if name == '图片':
                from mainapp.zujian.image_recognition import show_image_recognition_editor
                show_image_recognition_editor(vw, proxy)
                return
            if name == 'OCR':
                from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
                show_ocr_recognition_editor(vw, proxy)
                return
            if name == '变化':
                from mainapp.zujian.change_recognition import show_change_recognition_editor
                show_change_recognition_editor(vw, proxy)
                return
            if name == '键盘':
                from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
                show_keyboard_actions_editor(vw, proxy)
                return
            if name == '鼠标':
                from mainapp.zujian.mouse_actions import show_mouse_actions_editor
                show_mouse_actions_editor(vw, proxy)
                return
            if name == '延迟':
                from mainapp.zujian.delay_interval import show_delay_interval_editor
                show_delay_interval_editor(vw, proxy)
                return
        except Exception:
            pass
        try:
            QMessageBox.information(self, L('msg_tip'), L('cv_member_no_settings'))
        except Exception:
            pass

    def _on_cfg(self):
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._titles):
            return
        try:
            self._ensure_member_settings(self._titles)
        except Exception:
            pass
        vw = self._view
        if vw is None:
            return
        try:
            open_member_settings_editor(self._node_item, idx, vw)
        except Exception:
            pass

    def _on_apply(self):
        n = self._node_item
        if n is None:
            return
        self._ensure_member_settings(self._titles)
        self._ensure_member_displays(self._titles)
        try:
            used = set()
            for mp in list(self._settings or []):
                if not isinstance(mp, dict):
                    continue
                try:
                    v = int(mp.get('图片条件序号', 0) or 0)
                except Exception:
                    v = 0
                if v >= 1:
                    used.add(int(v))
            for title, mp in zip(list(self._titles or []), list(self._settings or [])):
                if str(title or "") != '图片':
                    continue
                if not isinstance(mp, dict):
                    continue
                from mainapp.zujian.image_recognition import ensure_image_condition_storage
                ensure_image_condition_storage(n, member_params=mp, reserved_indices=used)
        except Exception:
            pass
        try:
            n.params['成员'] = list(self._titles or [])
            n.params['成员设置'] = list(self._settings or [])

            try:
                cleaned_displays = []
                for d in list(self._displays or []):
                    if d is None:
                        cleaned_displays.append("")
                    else:
                        s = str(d).strip()
                        cleaned_displays.append(s)
            except Exception:
                cleaned_displays = []
            while len(cleaned_displays) < len(self._titles):
                cleaned_displays.append("")
            if any(d for d in cleaned_displays):
                n.params['成员显示'] = list(cleaned_displays[: len(self._titles)])
            else:
                try:
                    if '成员显示' in n.params:
                        del n.params['成员显示']
                except Exception:
                    pass
        except Exception:
            pass
        try:
            n.set_composition_titles(list(self._titles or []))
        except Exception:
            pass
        try:
            n.update()
        except Exception:
            pass
        try:
            sc = n.scene()
            if sc is not None and hasattr(sc, 'recompute_branch_codes'):
                sc.recompute_branch_codes()
        except Exception:
            pass

        try:
            sc2 = n.scene()
            if sc2 is not None and hasattr(sc2, '_dirty_callback') and sc2._dirty_callback:
                sc2._dirty_callback()
        except Exception:
            pass
        self._dirty = False
        _trigger_global_save(self)


class AnnotationEditDialog(QDialog):
    def __init__(self, parent=None, text=""):
        super().__init__(parent)
        self.setWindowTitle(L('ui_annotation_editor'))
        self.setFixedSize(350, 250)
        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)
        self.editor = QPlainTextEdit()
        self.editor.setPlainText(text)
        root.addWidget(self.editor, 1)
        btn_row = QHBoxLayout()
        btn_save = QPushButton(L('btn_apply'))
        btn_cancel = QPushButton(L('btn_cancel'))
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_cancel)
        root.addLayout(btn_row)
        self.setLayout(root)
        btn_save.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)

    def get_text(self):
        return self.editor.toPlainText()


def show_composite_node_editor(view, node_item):
    if view is None or node_item is None:
        return
    try:
        from mainapp.zujian.dialog_behavior import close_all_card_editors
        close_all_card_editors(view)
    except Exception:
        pass
    dlg = CompositeNodeSettingsDialog(parent=view.window() or view, view=view, node_item=node_item)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        view._composite_node_editor = dlg
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        position_editor_inside_view(view, dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass


class _x8ded:
    



    def __init__(self, comp_node, member_index, member_title, member_params, member_card_id="", member_display=""):
        self._comp_node = comp_node
        self._member_index = int(member_index)
        self.params = member_params
        self.workflow_name = getattr(comp_node, 'workflow_name', None)
        self.card_id = str(member_card_id or "").strip()
        self._display_name = str(member_display or "").strip() or str(member_title or "").strip()
        try:
            self.spec = NODE_SPECS.get(str(member_title or "").strip())
        except Exception:
            self.spec = None
    def update(self):
        try:
            self._comp_node.update()
        except Exception:
            pass


def open_member_settings_editor(comp_node, member_index, view):
    



    if comp_node is None or view is None:
        return False
    try:
        idx = int(member_index)
    except Exception:
        return False
    try:
        titles = list(getattr(comp_node, 'params', {}).get('成员', []) or [])
    except Exception:
        titles = []
    if idx < 0 or idx >= len(titles):
        return False
    name = str(titles[idx] or "")
    try:
        settings = list(getattr(comp_node, 'params', {}).get('成员设置', []) or [])
    except Exception:
        settings = []
    while len(settings) < len(titles):
        settings.append({})
    try:
        comp_node.params['成员设置'] = settings
    except Exception:
        pass
    if idx >= len(settings) or (not isinstance(settings[idx], dict)):
        settings[idx] = {}
    entry = settings[idx]

    member_card_id = ""
    try:
        saved_ids = list(getattr(comp_node, 'params', {}).get('成员ID', []) or [])
        if 0 <= idx < len(saved_ids):
            member_card_id = str(saved_ids[idx] or "").strip()
    except Exception:
        member_card_id = ""

    member_display = ""
    try:
        displays = list(getattr(comp_node, 'params', {}).get('成员显示', []) or [])
        if 0 <= idx < len(displays):
            member_display = str(displays[idx] or "").strip()
    except Exception:
        member_display = ""

    proxy = _x8ded(comp_node, idx, name, entry, member_card_id, member_display)

    try:
        if name == '颜色':
            from mainapp.zujian.color_recognition import show_color_recognition_editor
            show_color_recognition_editor(view, proxy)
            return True
        if name == '图片':
            from mainapp.zujian.image_recognition import show_image_recognition_editor
            show_image_recognition_editor(view, proxy)
            return True
        if name == 'OCR':
            from mainapp.zujian.ocr_recognition import show_ocr_recognition_editor
            show_ocr_recognition_editor(view, proxy)
            return True
        if name == '变化':
            from mainapp.zujian.change_recognition import show_change_recognition_editor
            show_change_recognition_editor(view, proxy)
            return True
        if name == '键盘':
            from mainapp.zujian.keyboard_actions import show_keyboard_actions_editor
            show_keyboard_actions_editor(view, proxy)
            return True
        if name == '鼠标':
            from mainapp.zujian.mouse_actions import show_mouse_actions_editor
            show_mouse_actions_editor(view, proxy)
            return True
        if name == '延迟':
            from mainapp.zujian.delay_interval import show_delay_interval_editor
            show_delay_interval_editor(view, proxy)
            return True
    except Exception:
        pass
    try:
        QMessageBox.information(view.window() if hasattr(view, 'window') else None, L('msg_tip'), L('cv_member_no_settings'))
    except Exception:
        pass
    return False


class StyledTooltip:
    
    def __init__(self, text: str, global_pos):
        self._container = QWidget()
        self._container.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self._container.setAttribute(Qt.WA_TranslucentBackground)
        self._container.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._container.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._container.setAttribute(Qt.WA_NoMousePropagation, True)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self._label = QLabel(text)
        self._label.setWordWrap(False)
        self._label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._label.setStyleSheet(
            'QLabel {  background: rgba(255, 248, 220, 235);  color: #5D4037;  padding: 8px 14px;  border-radius: 8px;  border: 1px solid #E8D5A3;  font-size: 10pt;}'
        )
        layout.addWidget(self._label)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        self._container.setGraphicsEffect(shadow)

        fm = QFontMetrics(self._label.font())
        lines = str(text or "").split('\n')
        max_w = 0
        for line in lines:
            w = int(fm.boundingRect(line).width())
            if w > max_w:
                max_w = w
        label_w = max_w + 28 + 2 + 6
        self._label.setFixedWidth(int(label_w))

        self._container.adjustSize()
        self._container.move(QPoint(global_pos.x() - 12, global_pos.y() - 12))
        self._container.show()

    def hide(self):
        try:
            self._container.hide()
            self._container.deleteLater()
        except Exception:
            pass


class ZoomEdit(QLineEdit):
    def __init__(self, parent=None):
        super().__init__('100%', parent)
        self._cached_value = '100%'
        self.setAlignment(Qt.AlignCenter)
        self.setFixedWidth(60)
        self.setFixedHeight(28)
        self.setReadOnly(True)
        self.setFrame(False)
        self.setToolTip("")
        self.setCursor(QCursor(Qt.PointingHandCursor))
        try:
            f = self.font()
            f.setPointSize(10)
            self.setFont(f)
        except Exception:
            pass
        self.editingFinished.connect(self._on_editing_finished)
        self._update_style()

    def _update_style(self, hover=False, editing=False):
        if editing:
            self.setStyleSheet(
                'QLineEdit { background: rgba(128,128,128,40); border: 1px solid rgba(128,128,128,120); border-radius: 5px; }'
            )
        elif hover:
            self.setStyleSheet(
                'QLineEdit { background: rgba(128,128,128,20); border: 1px solid rgba(128,128,128,80); border-radius: 5px; }'
            )
        else:
            self.setStyleSheet(
                'QLineEdit { background: transparent; border: none; }'
            )

    def enterEvent(self, event):
        if self.isReadOnly():
            self._update_style(hover=True)
            try:
                self._popup.hide()
            except Exception:
                pass
            pos = self.mapToGlobal(QPoint(0, self.height() + 4))
            self._popup = StyledTooltip('点击输入缩放百分比 (30-1000%)，回车应用', pos)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isReadOnly():
            self._update_style(hover=False)
            try:
                self._popup.hide()
            except Exception:
                pass
        super().leaveEvent(event)

    def _on_editing_finished(self):
        if self.isReadOnly():
            return
        txt = self.text().strip().rstrip('%')
        try:
            pct = int(float(txt))
        except Exception:
            pct = 0
        pct = max(30, min(1000, pct))
        self.setText(f"{pct}%")
        self._cached_value = f"{pct}%"
        self.setReadOnly(True)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self._update_style(hover=False)
        mw = self.window()
        if mw and hasattr(mw, 'set_zoom_percent'):
            mw.set_zoom_percent(pct)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.isReadOnly():
            self._cached_value = self.text()
            self.setReadOnly(False)
            self.setCursor(QCursor(Qt.IBeamCursor))
            self._update_style(editing=True)
            self.selectAll()
            event.accept()
            return
        super().mousePressEvent(event)

    def focusOutEvent(self, event):
        if not self.isReadOnly():
            self._on_editing_finished()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and not self.isReadOnly():
            self.setText(self._cached_value)
            self.setReadOnly(True)
            self.setCursor(QCursor(Qt.PointingHandCursor))
            self._update_style(hover=False)
            event.accept()
            return
        super().keyPressEvent(event)





_xcceb = re.compile("node '?([^']+?)'?: '?([^']+?)'?\\s+must be\\s+(.+?),\\s+got\\s+(.+?)$")
_xd541 = re.compile('^#(\\d+)')


def _x3ab5(scene, node_id: str) -> str:
    



    if scene is None or not node_id:
        return ""
    try:
        nodes = getattr(scene, 'nodes', None)
        if not nodes:
            return ""
        node = nodes.get(node_id)
        if node is None:
            try:
                node = nodes.get(int(node_id))
            except (TypeError, ValueError):
                pass
        if node is None:
            return ""
        return str(getattr(node, 'card_id', "") or "").strip()
    except Exception:
        return ""


def _x4736(issue, scene=None) -> str:
    




    code = str(getattr(issue, 'code', "") or "")
    nid = str(getattr(issue, 'node_id', "") or "")
    port = str(getattr(issue, 'port_name', "") or "")
    cid = _x3ab5(scene, nid)
    formatter = _xd116.get(code)
    if formatter is not None:
        try:
            text = formatter(nid, cid, port, issue)
            if text:
                return text
        except Exception:
            pass
    raw = str(getattr(issue, 'message', "") or "")
    id_label = f"卡片 ID: {cid}" if cid else (f"卡片编号 {nid}" if nid else "")
    if id_label:
        return f"工作流有问题（{id_label}）：{raw}"
    return f"工作流有问题：{raw}"


def _id_label(nid: str, cid: str) -> str:
    
    if cid:
        return f"卡片 ID: {cid}"
    if nid:
        return f"卡片编号 {nid}"
    return ""


def _runtime_error_dedup_key(event, script_name: str = "",
                             message: str = "") -> tuple:
    









    sid = str(getattr(event, 'session_id', "") or "")
    if not sid:
        try:
            details = getattr(event, 'details', None) or {}
            sid = str(details.get('session_id', "") or "")
        except Exception:
            sid = ""
    name = str(script_name or getattr(event, 'script_name', "") or "")
    msg = str(message or getattr(event, 'message', "") or "")
    return (name, sid, msg)


def _x559c(event, scene=None) -> str:
    



    msg = str(getattr(event, 'message', "") or '执行出错')
    cid = str(getattr(event, 'card_id', "") or "")
    nid = str(getattr(event, 'node_id', "") or "")
    port = str(getattr(event, 'input_port', "") or "")

    if not cid and nid:
        cid = _x3ab5(scene, nid)
    label = _id_label(nid, cid)
    if label and port:
        return f"出错位置：{label}（入口：{port}）\n原因：{msg}"
    if label:
        return f"出错位置：{label}\n原因：{msg}"
    return f"出错原因：{msg}"


def _x5171(nid: str, cid: str, port: str, _issue) -> str:
    label = _id_label(nid, cid) or '?'
    if port:
        m = _xd541.match(port)
        if m:
            idx = int(m.group(1))
            return (
                f"出错位置：组合/顺序卡片 {label} → 第 {idx} 个成员\n"
                f"原因：该成员勾选了「使用传入参数」但是没有参数数据源，"
                f"请把成员参数端口（{port}）连上一条参数线"
            )
        return (
            f"出错位置：{label}\n"
            f"原因：该卡片勾选了「使用传入参数」但是没有参数数据源，"
            f"请把「{port}」端口连上一条参数线"
        )
    return (
        f"出错位置：{label}\n"
        f"原因：该卡片勾选了「使用传入参数」但是没有参数数据源"
    )


def _x4b61(nid: str, cid: str, port: str, issue) -> str:
    raw = str(getattr(issue, 'message', "") or "")
    allowed_items: list[str] = []
    m = re.search('allowed:\\s*\\[([^\\]]+)\\]', raw)
    if m:

        for item in re.findall('\'([^\']+)\'|\\"([^\\"]+)\\"', m.group(1)):
            allowed_items.append(item[0] or item[1])
    label = _id_label(nid, cid) or '?'
    container = ""
    if '顺序' in raw:
        container = '顺序'
    elif '组合' in raw:
        container = '组合'
    if allowed_items and container:
        allowed_str = '、'.join(allowed_items)
        return (
            f"出错位置：{container}卡片 {label}\n"
            f"原因：有不允许的成员类型（允许的类型：{allowed_str}）"
        )
    return f"出错位置：组合/顺序卡片 {label}，原因：有不允许的成员类型"



_x9643 = {
    'int': '整数',
    'finite': '有限的数字',
    'non-negative int': '非负整数',
    'a non-negative int': '非负整数',
    'non-negative': '非负数',
}


def _x4d46(nid: str, cid: str, port: str, issue) -> str:
    raw = str(getattr(issue, 'message', "") or "")
    m = _xcceb.match(raw)
    label = _id_label(nid, cid) or '?'
    if m:
        _nid, field, requirement, value = m.groups()
        zh_req = _x9643.get(requirement.strip(), requirement)
        return (
            f"出错位置：{label}\n"
            f"原因：字段「{field}」必须是 {zh_req}，"
            f"当前值是 {value}，请重新设置"
        )
    return f"出错位置：{label}，原因：数字参数设置有问题（{raw}）"


_xd116 = {
    'invalid_snapshot': lambda nid, cid, port, i: (
        '工作流数据格式异常，无法运行；请重新打开文件再试一次'
    ),
    'invalid_node_id': lambda nid, cid, port, i: (
        '工作流里有卡片缺少唯一编号，请删掉有问题的卡片后重试'
    ),
    'duplicate_node_id': lambda nid, cid, port, i: (
        f"工作流里有两张卡片的编号重复（编号：{_id_label(nid, cid) or '?'}），请重新打开文件"
    ),
    'missing_node_type': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：缺少类型信息，无法识别"
    ),
    'unknown_node_type': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：类型不在支持列表中"
    ),
    'missing_start_node': lambda nid, cid, port, i: (
        '工作流中缺少「启停」卡片，请添加一个后再运行'
    ),
    'multiple_start_nodes': lambda nid, cid, port, i: (
        '工作流里有多个「启停」卡片，只能保留一个，请删掉多余的'
    ),
    'malformed_edge': lambda nid, cid, port, i: (
        '有一条连线数据格式有误，请删除这条连线后重新连接'
    ),
    'duplicate_edge': lambda nid, cid, port, i: (
        f"存在重复的连线（{port or '?'}），已自动忽略"
    ),
    'unknown_source_node': lambda nid, cid, port, i: (
        f"有一条连线的起点找不到对应卡片（编号：{_id_label(nid, cid) or '?'}），请检查工作流"
    ),
    'unknown_target_node': lambda nid, cid, port, i: (
        f"有一条连线的终点找不到对应卡片（编号：{_id_label(nid, cid) or '?'}），请检查工作流"
    ),
    'unknown_source_port': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：没有名为「{port}」的输出端口，连线无效"
    ),
    'unknown_target_port': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：没有名为「{port}」的输入端口，连线无效"
    ),
    'port_incompatible': lambda nid, cid, port, i: (
        '有一条连线两端的端口类型不兼容（例如把控制线和参数线接在了一起），请检查'
    ),
    'missing_param_edge': _x5171,
    'multi_source_data': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：「{port}」端口只能连一个参数数据源，请只保留一条"
    ),
    'no_start_control_edge': lambda nid, cid, port, i: (
        '「启停」卡片的「启动」端口必须连出一条控制线，否则工作流无法启动'
    ),
    'control_cycle': lambda nid, cid, port, i: (
        '控制流形成了死循环，工作流会一直跑下去停不下来；请检查控制线是否有环'
    ),
    'data_cycle': lambda nid, cid, port, i: (
        '参数连线形成了死循环；请检查参数连接'
    ),
    'uses_param_without_port': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：勾选了「使用传入参数」，但卡片本身没有参数输入端口可连，请取消勾选"
    ),
    'invalid_members': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：成员数据格式异常"
    ),
    'invalid_member_settings': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：成员设置数据格式异常"
    ),
    'empty_members': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片必须至少添加一个成员才能运行"
    ),
    'member_length_mismatch': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片成员数量与设置数量不一致"
    ),
    'invalid_member_title': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片里有成员名称为空"
    ),
    'unknown_member_type': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片里有成员类型无法识别"
    ),
    'invalid_member_settings_entry': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片里有成员设置格式异常"
    ),
    'invalid_member_type_for_container': _x4b61,
    'invalid_random_delay_range': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：延迟卡片「最小值」必须小于等于「最大值」，请调整"
    ),
    'invalid_delay_mode': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：延迟卡片延迟模式设置异常"
    ),
    'invalid_relay_params': lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：中转卡片参数设置异常"
    ),
    'invalid_int_param': _x4d46,
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        app = QApplication.instance()
        ver = app.applicationVersion() if app else ""
        # "预览版" 字样由 diaoyong/server_config.py 的「标题后缀」控制:
        # 预览版 = "_预览版", 正式版 = ""。
        try:
            from diaoyong import server_config as _cfg
            _title_suffix = str(getattr(_cfg, "标题后缀", "") or "")
        except Exception:
            _title_suffix = ""
        self.setWindowTitle(L('title') + (f" v{ver}" if ver else "") + _title_suffix)
        self.resize(1600, 900)
        self.scene = GraphScene()
        self.scene._dirty_callback = self._mark_dirty
        from mainapp.qml_canvas.quick_view import QuickGraphView
        self.view = QuickGraphView(self.scene)
        self.comp_library = ComponentLibraryWidget(self.scene)
        self.script_list = WorkflowLibraryWidget(self.scene, self)
        left_splitter = QSplitter(Qt.Vertical)
        left_top = QFrame()
        left_top.setObjectName('SectionPanel')
        lt_layout = QVBoxLayout()
        lt_layout.setContentsMargins(6, 6, 6, 6)
        lt_layout.addWidget(self.comp_library)
        left_top.setLayout(lt_layout)
        left_mid = QFrame()
        left_mid.setObjectName('SectionPanel')
        lm_layout = QVBoxLayout()
        lm_layout.setContentsMargins(6, 6, 6, 6)
        self.middle_controls = MiddleControlsWidget()
        try:
            b = self.middle_controls.buttons.get('窗口绑定')
            if b is not None:
                b.clicked.connect(self.on_window_bind)
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get('打包为EXE')
            if b is not None:
                b.clicked.connect(self.on_pack_to_exe)
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get('YOLO训练')
            if b is not None:
                b.clicked.connect(self.on_yolo_train)
        except Exception:
            pass
        lm_layout.addWidget(self.middle_controls)
        left_mid.setLayout(lm_layout)
        left_bottom = QFrame()
        left_bottom.setObjectName('SectionPanel')
        lb_layout = QVBoxLayout()
        lb_layout.setContentsMargins(6, 6, 6, 6)
        lb_layout.addWidget(self.script_list)
        left_bottom.setLayout(lb_layout)
        left_splitter.addWidget(left_top)
        left_splitter.addWidget(left_mid)
        left_splitter.addWidget(left_bottom)
        left_splitter.setHandleWidth(2)
        left_splitter.setSizes([300, 168, 240])



        center_frame = QFrame()
        center_frame.setObjectName('SectionPanel')
        cf_layout = QVBoxLayout()
        cf_layout.setContentsMargins(6, 6, 6, 6)
        cf_layout.addWidget(self.view)
        center_frame.setLayout(cf_layout)

        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.addWidget(left_splitter)
        main_splitter.addWidget(center_frame)
        main_splitter.setHandleWidth(2)
        main_splitter.setSizes([80, 1500])
        main_splitter.setStretchFactor(1, 1)
        self.setCentralWidget(main_splitter)
        self.scripts = {}
        self.script_dirty = set()
        self.script_on_disk = set()
        self.active_script = None
        self.build_toolbar()
        try:
            self.act_grid.setChecked(True)
            self.on_toggle_grid(True)
        except Exception:
            pass
        self.status = self.statusBar()
        try:
            self.status.setSizeGripEnabled(False)
        except Exception:
            pass
        self.editing_label = QLabel(self._ui_text('status_no_script'))
        try:
            f = QFont()
            f.setPointSize(9)
            self.editing_label.setFont(f)
        except Exception:
            pass
        self.status.addPermanentWidget(self.editing_label, 1)



        self.hardware_status = None
        try:
            from mainapp.ui_widgets.hardware_status_widget import HardwareStatusWidget
            hw = HardwareStatusWidget(self.status)
            try:
                hw.setToolTip("")
            except Exception:
                pass
            self.status.addPermanentWidget(hw)
            self.hardware_status = hw
            try:
                hw.redetect_requested.connect(self._on_hardware_redetect_requested)
            except Exception:
                pass
        except Exception:
            self.hardware_status = None

        try:
            if self.hardware_status is not None:
                from mainapp.zujian import app_settings
                _s = app_settings.load_settings()
                self.hardware_status.setVisible(bool(_s.get('显示硬件信息', True)))
        except Exception:
            pass


        try:
            from mainapp.zujian.hardware_detect import get_hardware_info
            _info = get_hardware_info()
            if self.hardware_status is not None:
                self.hardware_status.set_info(_info)
        except Exception:
            pass


        self._driver_indicator = None
        try:
            from mainapp.ui_widgets.driver_status_indicator import DriverStatusIndicator
            ind = DriverStatusIndicator(self.status)
            try:
                ind.setToolTip("")
            except Exception:
                pass
            self.status.addPermanentWidget(ind)
            self._driver_indicator = ind
            ind.refresh()
        except Exception:
            self._driver_indicator = None
        self._binding_status_txt = self._ui_text('status_window_bound')
        try:
            self._refresh_status_text()
        except Exception:
            pass
        self.apply_theme(False)
        try:
            os.makedirs(self.default_workflow_dir(), exist_ok=True)
        except Exception:
            pass



        self._settings_timer = QTimer(self)
        self._settings_timer.setSingleShot(True)
        self._settings_timer.setInterval(400)
        self._settings_timer.timeout.connect(self._write_settings_ini)
        self._settings_applied = False
        try:
            self._apply_saved_settings()
        except Exception:
            pass
        # 运行中"盘上的脚本文件被换掉了"的检测表: {脚本名: (mtime, size)}
        self._script_signatures = {}
        # 上一次看到的脚本目录内容, 给定时兜底扫描比对用
        self._last_disk_scan = None
        self._workflow_fs_watcher = QFileSystemWatcher(self)
        try:
            self._workflow_fs_watcher.addPath(self.default_workflow_dir())
        except Exception:
            pass
        try:
            self._workflow_fs_watcher.directoryChanged.connect(self._on_workflow_root_dir_changed)
        except Exception:
            pass
        # 定时兜底: 文件监视在 Windows 上对被**整个复制进来**的文件夹并不可靠(有时只报
        # 一次、有时干脆不报), 现场表现就是"从外面复制脚本进目录, 列表不自动刷新, 得重启
        # 软件"。这里每秒轻量扫一次目录名, 和上次不一样才真正走同步 —— 名字没变时几乎零开销。
        try:
            self._fs_poll_timer = QTimer(self)
            self._fs_poll_timer.setInterval(1000)
            self._fs_poll_timer.timeout.connect(self._poll_workflow_dir)
            self._fs_poll_timer.start()
        except Exception:
            self._fs_poll_timer = None
        try:
            def _initial_sync():
                try:
                    self._sync_scripts_from_disk()
                finally:
                    try:
                        self._last_disk_scan = set(self._disk_script_names() or set())
                    except Exception:
                        pass
            QTimer.singleShot(0, _initial_sync)
        except Exception:
            pass
        try:
            QTimer.singleShot(500, self._cleanup_orphan_dirs_on_startup)
        except Exception:
            pass
        self._logi_driver_init_started = False

        QTimer.singleShot(0, lambda: self.view.set_empty_overlay_visible(self.active_script is None))
        self._follow_windows = {}
        self._follow_updating = False


        from PySide6.QtCore import QEasingCurve, QVariantAnimation
        self._new_btn_glow_anim = QVariantAnimation(self)
        self._new_btn_glow_anim.setDuration(1800)
        self._new_btn_glow_anim.setLoopCount(-1)
        self._new_btn_glow_anim.setEasingCurve(QEasingCurve.InOutSine)

        self._new_btn_glow_anim.setKeyValues([(0.0, 0.0), (0.5, 1.0), (1.0, 0.0)])
        self._new_btn_glow_anim.valueChanged.connect(self._on_new_btn_glow_tick)


        try:
            app = QApplication.instance()
            if app is not None:
                app._af_main_window = self
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get('运行')
            if b is not None:
                try:
                    b.clicked.disconnect()
                except Exception:
                    pass
                b.clicked.connect(self.on_run_script)
        except Exception:
            pass
        try:
            b = self.middle_controls.buttons.get('停止')
            if b is not None:
                try:
                    b.clicked.disconnect()
                except Exception:
                    pass
                b.clicked.connect(self.on_stop_script)
        except Exception:
            pass

        from mainapp.script_engine import EngineManager, EngineEvent, SessionState
        from mainapp.script_engine.signals import EngineSignalBridge
        from mainapp.script_engine.errors import GraphCompileError
        self._engine_session_state = SessionState
        self._engine_graph_compile_error_cls = GraphCompileError
        self._engine_manager = EngineManager(workers=8)


        try:
            from mainapp.script_engine import coord_scale
            coord_scale.clear()
        except Exception:
            pass


        try:
            self._engine_manager.pre_start_check = self._engine_pre_start_check
        except Exception:
            pass
        self._engine_bridge = EngineSignalBridge(self)
        try:
            self._engine_bridge.attach(self._engine_manager)
        except Exception:
            pass
        try:
            self._engine_bridge.event_received.connect(self._on_engine_event)
        except Exception:
            pass
        self._engine_subscribed = True

        try:
            from mainapp.script_engine.services.audio import warm_up
            warm_up()
        except Exception:
            pass





        try:
            self._engine_state_watchdog = QTimer(self)
            self._engine_state_watchdog.setInterval(1500)
            self._engine_state_watchdog.timeout.connect(self._engine_watchdog_tick)
            self._engine_state_watchdog.start()
        except Exception:
            pass

        self._suppress_hk_start = False
        self._suppress_hk_stop = False
        self._engine_tree_marks: dict[str, str] = {}


        self._engine_runtime_active_scripts: set[str] = set()
        try:
            self._refresh_run_buttons()
        except Exception:
            pass





        self._tray_quit_requested = False
        self._setup_tray()



    def _setup_tray(self):
        
        try:
            from PySide6.QtWidgets import QSystemTrayIcon, QMenu
            from PySide6.QtGui import QAction
            if not QSystemTrayIcon.isSystemTrayAvailable():
                self._tray = None
                return
            tray = QSystemTrayIcon(self.windowIcon(), self)
            tray.setToolTip(self.windowTitle())
            menu = QMenu()
            act_show = QAction('显示窗口', menu)
            act_show.triggered.connect(self._show_from_tray)
            act_quit = QAction('退出', menu)
            act_quit.triggered.connect(self._quit_from_tray)
            menu.addAction(act_show)
            menu.addSeparator()
            menu.addAction(act_quit)
            tray.setContextMenu(menu)
            tray.activated.connect(self._on_tray_activated)
            tray.show()
            self._tray = tray
        except Exception:
            self._tray = None

    def _on_tray_activated(self, reason):
        try:
            from PySide6.QtWidgets import QSystemTrayIcon
            if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
                self._show_from_tray()
        except Exception:
            pass

    def _show_from_tray(self):
        try:
            app = QApplication.instance()
            if app is not None:

                app.setQuitOnLastWindowClosed(True)
            self.show()
            self.raise_()
            self.activateWindow()
        except Exception:
            pass

    def _hide_to_tray(self):
        

        try:
            app = QApplication.instance()
            if app is not None:
                app.setQuitOnLastWindowClosed(False)
            self.hide()
        except Exception:
            pass

    def _quit_from_tray(self):
        
        try:

            self._tray_quit_requested = True
            self.close()
            app = QApplication.instance()
            if app is not None:
                app.quit()
        except Exception:
            pass



    _AF_MAGIC = b'AF01'
    _AF_VERSION = 1
    _AF_FLAG_ENCRYPTED = 0x0001
        
    def register_follow_window(self, w):
        if w is None or w is self:
            return
        try:
            key = int(id(w))
        except Exception:
            return
        try:
            off = w.pos() - self.pos()
        except Exception:
            off = QPoint(0, 0)
        try:
            ref = weakref.ref(w, lambda *_args, _k=key: self._follow_windows.pop(_k, None))
        except Exception:
            ref = None
        self._follow_windows[key] = {'ref': ref, 'obj': (None if ref is not None else w), 'offset': off}
        try:
            w.installEventFilter(self)
        except Exception:
            pass
        try:
            w.destroyed.connect(lambda *_args, _k=key: self._follow_windows.pop(_k, None))
        except Exception:
            pass

    def _sync_follow_windows(self):
        if bool(getattr(self, '_follow_updating', False)):
            return
        try:
            self._follow_updating = True
            base = self.pos()
            for k, data in list(getattr(self, '_follow_windows', {}).items()):
                try:
                    ref = data.get('ref')
                    w = ref() if ref is not None else data.get('obj')
                except Exception:
                    w = None
                if w is None:
                    try:
                        self._follow_windows.pop(k, None)
                    except Exception:
                        pass
                    continue
                try:
                    if not bool(w.isVisible()):
                        continue
                except Exception:
                    continue
                try:
                    w.move(base + (data.get('offset') or QPoint(0, 0)))
                except Exception:
                    pass
        finally:
            try:
                self._follow_updating = False
            except Exception:
                pass

    def _notify_follow_windows_theme_changed(self, is_dark):
        




        try:
            for k, data in list(getattr(self, '_follow_windows', {}).items()):
                try:
                    ref = data.get('ref')
                    w = ref() if ref is not None else data.get('obj')
                except Exception:
                    w = None
                if w is None:
                    continue
                try:
                    if not bool(w.isVisible()):
                        continue
                except Exception:
                    continue

                try:
                    if hasattr(w, '_last_theme_key'):
                        w._last_theme_key = None
                except Exception:
                    pass

                try:
                    fn = getattr(w, '_apply_theme_now', None)
                    if callable(fn):
                        try:
                            fn()
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass

    def moveEvent(self, event):
        super().moveEvent(event)
        try:
            self._sync_follow_windows()
        except Exception:
            pass

        if self._settings_remember_geometry():
            self._schedule_settings_save()

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self._settings_remember_geometry():
            self._schedule_settings_save()

    def _settings_remember_geometry(self) -> bool:
        
        try:
            s = getattr(self, '_saved_settings', None) or {}
            return bool(s.get('记住窗口位置', True))
        except Exception:
            return True

    def eventFilter(self, obj, event):
        try:
            et = event.type() if event is not None else None
        except Exception:
            et = None
        if et in (QEvent.Move, QEvent.Show):
            try:
                k = int(id(obj))
                data = self._follow_windows.get(k)
            except Exception:
                data = None
            if data is not None and (not bool(getattr(self, '_follow_updating', False))):
                try:
                    data['offset'] = obj.pos() - self.pos()
                except Exception:
                    pass
        elif et == QEvent.Close:
            try:
                self._follow_windows.pop(int(id(obj)), None)
            except Exception:
                pass
        return super().eventFilter(obj, event)



    def _mark_dirty(self, name: str = None):
        name = str(name or self.active_script or "").strip()
        if not name:
            return
        # 画布刚载入脚本时会发一堆"脏"通知(卡片状态刷新等), 那不是用户的改动。不看内容
        # 就打脏标记的话, 刚打开的脚本也变成"未保存", 切脚本/打开别的脚本就会莫名跳出
        # "要不要保存" —— 现场看起来就是"打开另一个脚本和已打开的那个打架"。
        # 这里按"当前画布内容 vs 盘上那份"判定: 一样就不是脏, 有别的改动照样记脏。
        try:
            if name == str(self.active_script or "").strip():
                _saved = self.scripts.get(name)
                if _saved is not None:
                    _cur = self.scene.serialize(workflow_name=name)
                    _ref = dict(_saved)
                    if isinstance(_ref.get('settings'), dict):
                        _ref['settings'] = {
                            k: v for k, v in _ref['settings'].items()
                            if k not in ('theme_dark', 'grid_enabled',
                                         'edge_straight')}
                    if MainWindow._data_equal(_cur, _ref):
                        self.script_dirty.discard(name)
                        return
        except Exception:
            pass
        self.script_dirty.add(name)

    def _mark_clean(self, name: str = None):
        name = str(name or self.active_script or "").strip()
        self.script_dirty.discard(name)
        if name:
            self.script_on_disk.add(name)
        try:
            sc = getattr(self, 'scene', None)
            if sc is not None and hasattr(sc, 'snapshot_saved_card_folders'):
                sc.snapshot_saved_card_folders()
        except Exception:
            pass

    def _cleanup_unsaved_card_folders(self):
        
        try:
            sc = getattr(self, 'scene', None)
            if sc is not None and hasattr(sc, 'cleanup_unsaved_card_folders'):
                sc.cleanup_unsaved_card_folders()
        except Exception:
            pass





    def _apply_saved_settings(self):
        
        try:
            from mainapp.zujian import app_settings

            s = app_settings.load_settings()
        except Exception:
            return
        if not s:
            return
        self._saved_settings = dict(s)

        try:

            _theme_explicit = False
            try:
                _theme_path = app_settings.settings_path()
                if os.path.isfile(_theme_path):
                    with open(_theme_path, 'r', encoding='utf-8', errors='ignore') as _tf:
                        _theme_explicit = ('主题模式' in _tf.read())
            except Exception:
                _theme_explicit = False
            if _theme_explicit:
                want_dark = str(s.get('主题模式', "")).strip() in app_settings._DARK_THEME_VALUES
            else:
                try:
                    from login_window import is_dark_mode
                    want_dark = bool(is_dark_mode())
                except Exception:
                    want_dark = False
            if want_dark != (current_theme().name == 'dark'):
                self.act_dark.setChecked(want_dark)
        except Exception:
            pass

        try:
            if s.get('网格线') is not None:
                self.act_grid.setChecked(bool(s['网格线']))
        except Exception:
            pass

        try:
            if s.get('直线') is not None:
                self.act_edge_straight.setChecked(bool(s['直线']))
        except Exception:
            pass


        try:
            from mainapp.zujian import app_settings

            _def = app_settings.DEFAULT_SETTINGS
            w = int(s.get('窗口宽', _def['窗口宽']))
            h = int(s.get('窗口高', _def['窗口高']))
            x = int(s.get('窗口X', _def['窗口X']))
            y = int(s.get('窗口Y', _def['窗口Y']))
            if w >= 400 and h >= 300:
                rect = QRect(x, y, w, h)
                on_screen = any(
                    rect.intersects(scr.availableGeometry())
                    for scr in QApplication.screens()
                )
                if on_screen:
                    if x == 0 and y == 0:

                        scr = QApplication.primaryScreen()
                        if scr is not None:
                            ag = scr.availableGeometry()
                            self.setGeometry(
                                ag.center().x() - w // 2,
                                ag.center().y() - h // 2,
                                w, h,
                            )
                        else:
                            self.setGeometry(rect)
                    else:
                        self.setGeometry(rect)
                else:
                    self.resize(w, h)
        except Exception:
            pass
        try:
            # 「快捷键独占」必须**启动时**就生效: 只在软件设置点「应用」时推给
            # hotkeys 的话, 用户关掉它再重启, 进程里仍是模块默认(开) —— 设置了却
            # 不生效。见 mainapp/script_engine/hotkeys.py::set_swallow_enabled。
            from mainapp.script_engine.hotkeys import set_swallow_enabled
            set_swallow_enabled(bool(s.get('快捷键独占', True)))
        except Exception:
            pass
        self._settings_applied = True

        try:
            self.scene._engine_flow_enabled = bool(s.get('运行时流光动效', True))
        except Exception:
            pass

        try:
            self._apply_hardware_status_visibility(bool(s.get('显示硬件信息', True)))
        except Exception:
            pass

        try:
            self.view.set_delete_confirm_enabled(bool(s.get('删除二次确认', False)))
        except Exception:
            pass
        try:
            self.view.set_low_detail_enabled(bool(s.get('画布低细节自动切换', True)))
        except Exception:
            pass

        try:
            gs = int(s.get('画布网格间距', 40) or 40)
            self.scene.grid_step = gs
            self.view._bridge._set_grid_step(float(gs))
        except Exception:
            pass

        try:
            self._apply_ui_font_size(str(s.get('界面字体大小', '中') or '中'))
        except Exception:
            pass


        try:
            code = str(s.get('语言', 'zh_CN') or 'zh_CN')
            if code != getattr(self, '_ui_lang_code', 'zh_CN'):
                self.set_language(code)
            else:
                self._refresh_ui_texts()
        except Exception:
            pass

        try:
            if hasattr(self, 'act_sound'):
                want = bool(s.get('声音提示', False))
                if bool(self.act_sound.isChecked()) != want:
                    self.act_sound.setChecked(want)
                self.on_toggle_sound(want)
        except Exception:
            pass

        try:
            self._apply_master_hotkeys()
        except Exception:
            pass

        # 运行管理悬浮控件: 上次勾了「软件启动时自动显示」就补上 (晚了半拍,
        # 等窗口先亮出来再挂面板, 免得面板比主界面还早出现)。
        try:
            if bool(self._run_manager_config().get("启动时显示", False)):
                QTimer.singleShot(600, self._run_manager_show)
            else:


                QTimer.singleShot(600, self._run_manager_ensure)
        except Exception:
            pass

    def _collect_settings(self):
        
        s = dict(getattr(self, '_saved_settings', {}) or {})
        try:
            s['主题模式'] = '暗色' if (current_theme().name == 'dark') else '亮色'
        except Exception:
            pass
        try:
            s['网格线'] = bool(getattr(self.scene, 'grid_enabled', True))
        except Exception:
            pass
        try:
            s['直线'] = bool(getattr(self.scene, 'edge_straight', False))
        except Exception:
            pass
        try:
            g = self.geometry()
            s['窗口X'] = int(g.x())
            s['窗口Y'] = int(g.y())
            s['窗口宽'] = int(g.width())
            s['窗口高'] = int(g.height())
        except Exception:
            pass


        try:
            s['语言'] = str(getattr(self, '_ui_lang_code', 'zh_CN') or 'zh_CN')
        except Exception:
            pass
        # 运行管理那一行 (布局 / 样式 / 设置 + 面板位置) 必须按**当下的真实配置**
        # 回填。这份快照 _saved_settings 是启动时的, 而运行管理有它自己的写入口
        # (_run_manager_persist); 不在这里回填, 主窗口每存一次设置就会把用户
        # 刚点完的「应用」和拖好的位置一起盖回启动时的旧值 —— 现场表现就是
        # "运行管理参数设置好、重启软件又全变回默认"。
        try:
            _mod = self._run_manager_module()
            if _mod is not None:
                _rm_cfg = self._run_manager_config()
                if _rm_cfg:
                    s[_mod.CONFIG_KEY] = _mod.config_to_json(_rm_cfg)
        except Exception:
            pass
        # 编译环境路径 / YOLO套件路径 由别的窗口直接写盘 (打包为EXE / YOLO工场),
        # 它们同样不在上面这份快照的更新路径上。不按磁盘现值回填的话, 用户设好
        # 路径、打包成功, 一关软件就被这里盖回空 —— 下次开又得重设一次。
        try:
            from mainapp.zujian import app_settings as _as
            _disk = _as.load_settings()
            for _k in getattr(_as, "EXTERNAL_KEYS", ()):
                if _k in _disk:
                    s[_k] = _disk[_k]
        except Exception:
            pass
        return s

    def _schedule_settings_save(self):
        
        try:
            if not getattr(self, '_settings_applied', False):
                return
            t = getattr(self, '_settings_timer', None)
            if t is not None:
                t.start()
        except Exception:
            pass

    def _save_settings_now(self):
        
        try:
            t = getattr(self, '_settings_timer', None)
            if t is not None:
                t.stop()
        except Exception:
            pass
        self._write_settings_ini()

    def _write_settings_ini(self):
        try:
            if not getattr(self, '_settings_applied', False):
                return
            from mainapp.zujian import app_settings

            app_settings.save_settings(self._collect_settings())
        except Exception:
            pass



    @staticmethod
    def _data_equal(a, b) -> bool:
        
        if type(a) is not type(b):
            return False
        if isinstance(a, float):
            return abs(a - b) < 0.001
        if isinstance(a, dict):
            if a.keys() != b.keys():
                return False
            return all(MainWindow._data_equal(a[k], b[k]) for k in a)
        if isinstance(a, (list, tuple)):
            if len(a) != len(b):
                return False
            return all(MainWindow._data_equal(x, y) for x, y in zip(a, b))
        return a == b

    @staticmethod
    def _derive_key() -> bytes:
        h = hashlib.sha256()
        h.update(b'\x41\x46\x5f\x41\x75\x74\x6f\x46\x6c\x6f\x77')
        h.update(b'\x57\x6f\x72\x6b\x66\x6c\x6f\x77\x5f\x32\x30\x32\x35')
        h.update(b'\x73\x61\x6c\x74\x5f\x61\x66\x5f\x76\x31')
        return h.digest()

    @classmethod
    def _xor_stream(cls, data: bytes, key: bytes) -> bytes:
        key_len = len(key)
        return bytes(b ^ key[i % key_len] for i, b in enumerate(data))

    @classmethod
    def encode_workflow(cls, data: dict, encrypt: bool = True) -> bytes:
        json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
        compressed = gzip.compress(json_bytes, compresslevel=6)
        if encrypt:
            key = cls._derive_key()
            compressed = cls._xor_stream(compressed, key)
        flags = cls._AF_FLAG_ENCRYPTED if encrypt else 0
        header = cls._AF_MAGIC + struct.pack('<HH', cls._AF_VERSION, flags)
        return header + compressed

    @classmethod
    def decode_workflow(cls, raw: bytes) -> dict:
        if len(raw) < 8:
            raise ValueError('文件太短，不是有效的 .af 格式')
        magic = raw[:4]
        if magic != cls._AF_MAGIC:
            raise ValueError('文件魔数不匹配，不是有效的 .af 格式')
        version, flags = struct.unpack('<HH', raw[4:8])
        if version != cls._AF_VERSION:
            raise ValueError(f".af 版本 {version} 不受支持（当前版本 {cls._AF_VERSION}）")
        payload = raw[8:]
        if flags & cls._AF_FLAG_ENCRYPTED:
            key = cls._derive_key()
            payload = cls._xor_stream(payload, key)
        try:
            json_bytes = gzip.decompress(payload)
        except Exception:
            raise ValueError('解压失败，文件可能已损坏或格式不正确')
        return json.loads(json_bytes.decode('utf-8'))



    def _workflow_file_path(self, name: str) -> str:
        
        safe = str(name or "").strip()
        if not safe:
            safe = '未命名'
        return os.path.join(self._script_dir(name), f"{safe}.af")

    def _workflow_json_path(self, name: str) -> str:
        
        safe = str(name or "").strip() or '未命名'
        script_dir = self._script_dir(name)
        new_af = os.path.join(script_dir, f"{safe}.af")
        if os.path.isfile(new_af):
            return new_af
        old_af = os.path.join(script_dir, 'workflow.af')
        if os.path.isfile(old_af):
            return old_af
        old_json = os.path.join(script_dir, 'workflow.json')
        if os.path.isfile(old_json):
            return old_json
        return new_af



    def _mark_dirty_from_node_change(self):
        
        try:
            app = QApplication.instance()
            mw = getattr(app, '_af_main_window', None)
            if mw is not None and hasattr(mw, '_mark_dirty'):
                mw._mark_dirty()
        except Exception:
            pass



    @staticmethod
    def _snapshot_matches_af(snapshot, af_path) -> bool:
        





        try:
            if snapshot is None or af_path is None:
                return False
            if isinstance(snapshot, dict):
                snap = copy.deepcopy(snapshot)
                if isinstance(snap.get('settings'), dict):
                    for _k in ('theme_dark', 'grid_enabled', 'edge_straight'):
                        snap['settings'].pop(_k, None)
            else:
                snap = snapshot
            if not os.path.isfile(af_path):
                return False
            with open(af_path, 'rb') as f:
                saved = MainWindow.decode_workflow(f.read())
            return MainWindow._data_equal(snap, saved)
        except Exception:
            return False

    def _workflow_matches_saved(self, name: str) -> bool:
        
        try:
            name = str(name or "").strip()
            if not name:
                return False
            snapshot = self.scene.serialize(workflow_name=name)
            return MainWindow._snapshot_matches_af(
                snapshot, self._workflow_file_path(name)
            )
        except Exception:
            return False

    def _collect_unsaved_scripts(self):
        """退出提示要列的"真的有没保存改动"的脚本名单(按语言无关的稳定顺序)。"""
        out = []
        try:
            names = list(self.script_dirty)
        except Exception:
            names = []
        for name in names:
            try:
                if self._script_needs_save(name):
                    out.append(name)
            except Exception:
                try:
                    if os.path.isdir(self._script_dir(name)):
                        out.append(name)
                except Exception:
                    pass
        # 当前正在编辑的脚本单独看一眼: 它可能刚被改过而脏标记还没落上(见 _mark_dirty
        # 的说明), 漏掉它就会出现"明明改了却不说要保存"。
        try:
            active = str(self.active_script or "").strip()
            if active and active not in out and self._script_needs_save(active):
                out.append(active)
        except Exception:
            pass
        return out

    def _script_needs_save(self, name) -> bool:
        """这个脚本现在是否真的有"没保存的改动"? (退出提示 / 切换提示 / 列表都用它判)

        只看 script_dirty 会误报: 打开一个脚本时画布会发一堆脏通知, 内存里的拷贝也会
        被人改一下 —— 用户明明没动过, 退出时却被问"要不要保存"。这里以**盘上那份**为准,
        只多一条: 盘上压根没有这个脚本(新建/导入还没落盘)时, 一律算需要保存。
        """
        try:
            name = str(name or "").strip()
            if not name:
                return False
            if not os.path.isfile(self._workflow_file_path(name)):
                return True
            if name == str(self.active_script or "").strip():
                return not self._workflow_matches_saved(name)
            snap = self.scripts.get(name)
            if isinstance(snap, dict) and snap:
                try:
                    _ref = dict(snap)
                    if isinstance(_ref.get('settings'), dict):
                        _ref['settings'] = {
                            k: v for k, v in _ref['settings'].items()
                            if k not in ('theme_dark', 'grid_enabled',
                                         'edge_straight')}
                    return not MainWindow._snapshot_matches_af(_ref, self._workflow_file_path(name))
                except Exception:
                    return True
            return name in self.script_dirty
        except Exception:
            return True

    def _engine_pre_start_check(self, script_name, snapshot) -> bool:
        





        try:
            name = str(script_name or "").strip()
            if not name:
                return True
            if snapshot is None:
                return True
            return MainWindow._snapshot_matches_af(
                snapshot, self._workflow_file_path(name)
            )
        except Exception:
            return True

    def _on_new_btn_glow_tick(self, value):
        
        try:
            btn = self._toolbar_buttons.get(self.act_new)
            if btn is not None and hasattr(btn, 'set_glow'):
                btn.set_glow(float(value))
        except Exception:
            pass

    def _update_new_btn_glow_state(self):
        
        try:
            anim = getattr(self, '_new_btn_glow_anim', None)
            if anim is None:
                return
            if self.active_script is None:

                t = current_theme()
                glow_color = QColor(59, 130, 246) if t.name != 'dark' else QColor(255, 180, 80)
                try:
                    btn = self._toolbar_buttons.get(self.act_new)
                    if btn is not None and hasattr(btn, 'set_glow'):
                        btn.set_glow(0.0, glow_color)
                except Exception:
                    pass
                if anim.state() != QVariantAnimation.Running:
                    anim.start()
            else:
                if anim.state() == QVariantAnimation.Running:
                    anim.stop()
                try:
                    btn = self._toolbar_buttons.get(self.act_new)
                    if btn is not None and hasattr(btn, 'set_glow'):
                        btn.set_glow(0.0)
                except Exception:
                    pass
        except Exception:
            pass



    def _remove_script_item(self, name: str):
        
        try:
            tree = self.script_list.tree if hasattr(self, 'script_list') and self.script_list is not None else None
            if tree is None:
                return
            for i in range(tree.topLevelItemCount()):
                if str(tree.topLevelItem(i).text(0) or "").strip() == str(name or "").strip():
                    tree.takeTopLevelItem(i)
                    break
        except Exception:
            pass

    def _workflow_root_dir(self) -> str:
        try:
            return str(self.default_workflow_dir() or "")
        except Exception:
            return ""

    def _workflow_root_norm(self) -> str:
        """系统脚本目录(文档\AF自动化工作流)的规范化绝对路径, 取不到时返回空串。"""
        try:
            base = str(self._workflow_root_dir() or "").strip()
            if not base:
                return ""
            return os.path.normcase(os.path.normpath(os.path.abspath(base)))
        except Exception:
            return ""

    def _is_inside_workflow_root(self, path) -> bool:
        """path 是否就在系统脚本目录里面 (脚本是否能被直接打开的唯一判据)。"""
        root = self._workflow_root_norm()
        if not root:
            return False
        try:
            p = os.path.normcase(os.path.normpath(os.path.abspath(str(path or ""))))
            return p == root or p.startswith(root + os.sep)
        except Exception:
            return False

    @staticmethod
    def _normalize_folder_path(text) -> str:
        """把用户手输/粘贴的路径收拾成目录路径。输入是个 .af/.json 文件时去掉文件名。"""
        s = str(text or "").strip().strip('"').strip()
        if not s:
            return ""
        s = os.path.expanduser(s)
        try:
            if os.path.isfile(s) or os.path.splitext(s)[1].lower() in ('.af', 'rif'):
                s = os.path.dirname(os.path.abspath(s))
        except Exception:
            pass
        try:
            return os.path.normpath(os.path.abspath(s))
        except Exception:
            return s

    @staticmethod
    def _find_script_file_in(folder) -> str:
        """脚本文件夹里的脚本文件: 优先「文件夹名.af」, 再 workflog.af/.json, 最后任意 .af。"""
        try:
            folder = str(folder or "")
            if not folder or not os.path.isdir(folder):
                return ""
            base = os.path.basename(os.path.normpath(folder))
            candidates = [
                os.path.join(folder, f"{base}{'.af'}"),
                os.path.join(folder, 'workflow.af'),
                os.path.join(folder, 'workflow.json'),
            ]
            for p in candidates:
                if os.path.isfile(p):
                    return p
            for n in sorted(os.listdir(folder)):
                if n.lower().endswith(('.af', 'rif')):  # .af / .json
                    p = os.path.join(folder, n)
                    if os.path.isfile(p):
                        return p
        except Exception:
            pass
        return ""

    def _copy_script_folder_as(self, src_dir, dst_dir, target_name) -> bool:
        """把整个脚本文件夹复制成「名为 target_name 的脚本」, 返回是否成功。

        关键点(现场踩过的坑):
          * 复制的是**整个文件夹**(含 图片存储 / 录制存储 里的卡片数据), 不是单个 .af;
          * 复制过来的 .af 文件名必须是「文件夹名.af」—— _disk_script_names /
            _load_workflow_from_disk_if_needed 都按这个规矩认脚本, 名字对不上就认不出来;
          * 复制完要把旧名字的 .af 删掉, 否则一个文件夹里两份脚本文件, 认哪份看运气;
          * 源目录 == 目标目录时只改脚本文件名(卡片数据原地保留, 不做无谓搬运)。
        """
        try:
            src_dir = os.path.normpath(os.path.abspath(str(src_dir or "")))
            dst_dir = os.path.normpath(os.path.abspath(str(dst_dir or "")))
            target_name = str(target_name or "").strip()
            if not src_dir or not target_name or not os.path.isdir(src_dir):
                return False
            same_dir = (os.path.normcase(src_dir) == os.path.normcase(dst_dir))
            if not same_dir:
                try:
                    # 目标父目录可能是自动建出来的空壳(比如用户在对话框里手打了一个不存在的
                    # 子目录): 复制失败时把空壳清掉, 别在系统目录里留下一堆空文件夹。
                    parent = os.path.dirname(dst_dir)
                    if parent and not os.path.isdir(parent):
                        os.makedirs(parent, exist_ok=True)
                        self._copy_created_parent = parent
                except Exception:
                    pass
                try:
                    if os.path.isdir(dst_dir):
                        shutil.rmtree(dst_dir, ignore_errors=True)
                    elif os.path.exists(dst_dir):
                        os.remove(dst_dir)
                except Exception:
                    pass
                try:
                    shutil.copytree(src_dir, dst_dir)
                except Exception:
                    self._drop_empty_created_parent()
                    raise
            self._copy_created_parent = ""
            af_new = os.path.join(dst_dir, f"{target_name}{'.af'}")
            found = self._find_script_file_in(dst_dir)
            if found and os.path.normcase(found) != os.path.normcase(af_new):
                shutil.copy2(found, af_new)
                # 旧名字的那份必须删掉: 一个文件夹里留两份脚本文件, 加载时认哪份看运气。
                try:
                    os.remove(found)
                except Exception:
                    pass
            return os.path.isfile(af_new)
        except Exception:
            self._drop_empty_created_parent()
            return False

    def _drop_empty_created_parent(self):
        """把 _copy_script_folder_as 临时建出来的空父目录收掉(只收自己建的、还是空的那个)。"""
        parent = str(getattr(self, '_copy_created_parent', "") or "")
        self._copy_created_parent = ""
        if not parent:
            return
        try:
            if os.path.isdir(parent) and not os.listdir(parent):
                os.rmdir(parent)
        except Exception:
            pass

    def _script_dir(self, name: str) -> str:
        base = self._workflow_root_dir()
        return os.path.join(base, str(name or "").strip())

    def _ensure_script_folder(self, name: str):
        root = self._script_dir(name)
        if not root:
            return
        os.makedirs(os.path.join(root, '图片存储'), exist_ok=True)


        os.makedirs(os.path.join(root, '录制存储'), exist_ok=True)

    def _disk_script_names(self):
        base = self._workflow_root_dir()
        if not base or not os.path.isdir(base):
            return set()
        names = set()
        try:
            for n in os.listdir(base):
                p = os.path.join(base, n)
                if not os.path.isdir(p):
                    continue
                nn = str(n or "").strip()
                if not nn:
                    continue

                has_new = os.path.isfile(os.path.join(p, f"{nn}.af"))
                has_old = os.path.isfile(os.path.join(p, 'workflow.af')) or os.path.isfile(os.path.join(p, 'workflow.json'))
                if not has_new and not has_old:
                    try:
                        has_new = any(f.lower().endswith('.af') for f in os.listdir(p))
                    except Exception:
                        has_new = False
                if has_new or has_old:
                    names.add(nn)
        except Exception:
            pass
        return names

    def _tree_script_names(self):
        names = set()
        try:
            n = int(self.script_list.tree.topLevelItemCount())
        except Exception:
            n = 0
        for i in range(n):
            try:
                it = self.script_list.tree.topLevelItem(i)
            except Exception:
                it = None
            if it is None:
                continue
            try:
                t = str(it.text(0) or "").strip()
            except Exception:
                t = ""
            if t:
                names.add(t)
        return names

    def _rename_script_in_ui(self, old: str, new: str):
        old = str(old or "").strip()
        new = str(new or "").strip()
        if not old or not new or old == new:
            return
        try:
            for i in range(self.script_list.tree.topLevelItemCount()):
                it = self.script_list.tree.topLevelItem(i)
                if it is not None and str(it.text(0) or "") == old:
                    it.setText(0, new)
                    break
        except Exception:
            pass
        if old in self.scripts and new not in self.scripts:
            try:
                self.scripts[new] = self.scripts.pop(old)
            except Exception:
                pass

        if old in self.script_dirty and new not in self.script_dirty:
            self.script_dirty.discard(old)
            self.script_dirty.add(new)
        if old in self.script_on_disk and new not in self.script_on_disk:
            self.script_on_disk.discard(old)
            self.script_on_disk.add(new)
        if self.active_script == old:
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self.active_script = new
            try:
                self.scene.active_workflow_name = new
            except Exception:
                pass
            try:
                for node in self.scene.nodes.values():
                    node.workflow_name = new
            except Exception:
                pass
            try:
                self._refresh_status_text()
            except Exception:
                pass

    def _sync_scripts_from_disk(self):
        disk = self._disk_script_names()
        tree = self._tree_script_names()
        # 当前正在编辑的脚本也要出现在列表里(用户可能是直接用「打开」进来的, 列表里
        # 一个都没选中): 不补进去的话, 运行中在资源管理器里把它改个名, 软件就认不出
        # 这是改名, 旧名字一直挂着 —— 再打开哪个脚本都像"和已经打开的那个打架"。
        active = str(self.active_script or "").strip()
        in_active_only = bool(active) and active not in tree
        if in_active_only:
            tree = set(tree) | {active}
            try:
                self.script_list.add_workflow_with_name(active)
            except Exception:
                pass
        removed = set(tree - disk)
        # 盘上连文件夹都没有的名字 = 新建后还没保存过的脚本, 绝不能被"同步"删掉。
        # 这里必须看**磁盘**, 不能只看 script_on_disk: 新建时它会被标成"已落盘"
        # (为了不弹未保存提示), 只看那个的话, 新建的脚本会在第一次同步时原地消失。
        def _never_saved(n):
            # "从没落到过盘上"= 目录里没有脚本文件, 而且内存里也没有它(打开/保存过就会有)。
            # 只看文件在不在是不够的: 用户把文件夹改名后, 旧名字的目录当然也不存在,
            # 那样会把它误保护起来, 改名就认不出来了。
            try:
                if self._find_script_file_in(self._script_dir(n)):
                    return False
            except Exception:
                pass
            try:
                if self.scripts.get(n):
                    return False
            except Exception:
                pass
            return True
        protected = {n for n in removed if n not in self.script_on_disk or _never_saved(n)}
        removed -= protected
        added = set(disk - tree)

        renamed = False
        if len(removed) == 1 and len(added) == 1:
            old = next(iter(removed))
            new = next(iter(added))
            # 只有"旧的真的从盘上消失了"才算改名。判断不能只看脚本名表: 运行中把一个
            # 脚本文件夹**复制**进目录时, 旧脚本明明还在, 只看名字表却也是"少一个多一个",
            # 于是软件会把原脚本当成改了名 —— 列表里旧名字消失、原脚本的数据被记到新名字
            # 头上, 再点开哪个脚本都像"和已打开的脚本打架"。这里用文件夹/脚本文件是否还在
            # 来兜底, 只有旧的确实没了才走改名。
            try:
                folder_gone = not os.path.isdir(self._script_dir(old))
            except Exception:
                folder_gone = False
            try:
                file_gone = self._find_script_file_in(self._script_dir(old)) == ""
            except Exception:
                file_gone = False
            if folder_gone or file_gone:
                self._rename_script_in_ui(old, new)
                try:
                    self._ensure_script_folder(new)
                except Exception:
                    pass
                if in_active_only and active == old:
                    # 界面上还是旧名字: 列表里没有它, 得自己把当前脚本指到新名字上。
                    self.active_script = new
                    try:
                        self.scene.active_workflow_name = new
                    except Exception:
                        pass
                    try:
                        self.scene.retarget_workflow(new)
                    except Exception:
                        pass
                    try:
                        self.scripts[new] = self.scripts.get(new) or self.scripts.get(old, {})
                    except Exception:
                        pass
                    try:
                        self.scripts[new] = self.scripts.get(new) or self.scripts.get(old, {})
                    except Exception:
                        pass
                    try:
                        self._refresh_status_text()
                    except Exception:
                        pass
                    try:
                        _tr = self.script_list.tree
                        for _i in range(_tr.topLevelItemCount()):
                            _it = _tr.topLevelItem(_i)
                            if _it is not None and str(_it.text(0) or "").strip() == new:
                                _tr.blockSignals(True)
                                _tr.setCurrentItem(_it)
                                _tr.blockSignals(False)
                                break
                    except Exception:
                        pass
                renamed = True
        if not renamed:
            for n in sorted(removed):
                try:
                    self.delete_script(n)
                except Exception:
                    pass
            for n in sorted(added):
                try:
                    self.script_list.add_workflow_with_name(n)
                except Exception:
                    pass
                try:
                    self._ensure_script_folder(n)
                except Exception:
                    pass
        # 脏标记只对"还存在的脚本"有意义, 否则脏集合会一直挂着早就没有了的名字。
        # 注意别把**新建后还没保存**的脚本也清掉: 它的文件夹在、脚本文件还没有, 名字不会
        # 出现在 disk 名单里 —— 它恰恰最需要保住"未保存"这个状态。
        try:
            for _n in list(self.script_dirty):
                if _n in disk:
                    continue
                try:
                    if os.path.isdir(self._script_dir(_n)):
                        continue
                except Exception:
                    pass
                self.script_dirty.discard(_n)
        except Exception:
            pass


    def _poll_workflow_dir(self):
        """定时兜底: 脚本目录的内容变了就同步一次列表(文件监视漏报时的保险)。"""
        try:
            if bool(getattr(self, '_suppress_fs_sync', False)):
                return
        except Exception:
            pass
        try:
            disk = set(self._disk_script_names() or set())
        except Exception:
            return
        if self._last_disk_scan == disk:
            return
        self._last_disk_scan = disk
        # 目录内容确实变了: 把被外面换过内容的脚本丢掉内存缓存, 再同步列表
        try:
            for _n in list(self.scripts.keys()):
                self._invalidate_script_if_disk_changed(_n)
        except Exception:
            pass
        try:
            self._sync_scripts_from_disk()
        except Exception:
            pass
        # 目录被整体替换过时, 监视器挂的路径可能已经失效 —— 顺手补挂一次(重复挂是无害的)
        try:
            self._workflow_fs_watcher.addPath(self.default_workflow_dir())
        except Exception:
            pass

    def _on_workflow_root_dir_changed(self, _path: str = ""):
        if bool(getattr(self, '_suppress_fs_sync', False)):
            return
        # 先认"哪些脚本文件被外面换掉了": 用户运行中把文件夹复制/覆盖进脚本目录时,
        # 列表里名字没变, 但内容已经不是内存里那份了 —— 不丢缓存就会"打开的和
        # 已经打开的那个打架"。有未保存改动的脚本不动。
        try:
            for _n in list(self.scripts.keys()):
                self._invalidate_script_if_disk_changed(_n)
        except Exception:
            pass
        try:
            self._sync_scripts_from_disk()
        except Exception:
            pass

    @staticmethod
    def _script_file_signature(path):
        """脚本文件的"指纹"(修改时间, 大小); 读不到返回 None。"""
        try:
            if not path or not os.path.isfile(path):
                return None
            return (round(float(os.path.getmtime(path)), 3), int(os.path.getsize(path)))
        except Exception:
            return None

    def _remember_script_signature(self, name, path=None):
        try:
            name = str(name or "").strip()
            if not name:
                return
            p = path or self._workflow_file_path(name)
            sig = self._script_file_signature(p)
            if sig is None:
                self._script_signatures.pop(name, None)
            else:
                self._script_signatures[name] = sig
        except Exception:
            pass

    def _invalidate_script_if_disk_changed(self, name) -> bool:
        """运行中脚本文件被别的程序换掉了(复制/覆盖/改名), 就把内存里那份丢缓存。

        不丢的话, 用户把文件夹复制进脚本目录再打开, 看到的还是内存里的旧内容 ——
        现场就是"打开的脚本和已经打开的那个打架"。返回 True 表示确实丢了缓存。
        """
        try:
            name = str(name or "").strip()
            if not name:
                return False
            if name not in self.scripts or not self.scripts.get(name):
                return False
            if name in self.script_dirty:
                return False          # 有没保存的改动: 谁也别覆盖用户手里的东西
            path = self._workflow_file_path(name)
            if not os.path.isfile(path):
                path = self._workflow_json_path(name)
            sig = self._script_file_signature(path)
            if sig is None:
                return False
            old_sig = self._script_signatures.get(name)
            if old_sig is None:
                self._script_signatures[name] = sig
                return False
            if tuple(old_sig) == tuple(sig):
                return False
            del self.scripts[name]
            self.script_on_disk.discard(name)
            self._script_signatures[name] = sig
            return True
        except Exception:
            return False

    def _load_workflow_from_disk_if_needed(self, name: str):
        name = str(name or "").strip()
        if not name:
            return
        if name in self.scripts and self.scripts.get(name):
            return

        script_dir = self._script_dir(name)
        safe_name = str(name or "").strip() or '未命名'
        new_af = os.path.join(script_dir, f"{safe_name}.af")
        old_af = os.path.join(script_dir, 'workflow.af')
        json_path = os.path.join(script_dir, 'workflow.json')
        if os.path.isfile(new_af):
            path = new_af
        elif os.path.isfile(old_af):
            path = old_af
        elif os.path.isfile(json_path):
            path = json_path
        else:

            path = None
            if os.path.isdir(script_dir):
                try:
                    for f in os.listdir(script_dir):
                        if f.lower().endswith('.af'):
                            path = os.path.join(script_dir, f)
                            break
                except Exception:
                    pass
        if path is None:
            return
        try:
            if path.endswith('.af'):
                with open(path, 'rb') as f:
                    data = MainWindow.decode_workflow(f.read())
            else:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            if isinstance(data, dict):
                self.scripts[name] = data
                self.script_on_disk.add(name)
                self.script_dirty.discard(name)
                self._remember_script_signature(name, path)
        except Exception:
            return

    def _refresh_status_text(self):
        name = str(self.active_script or "").strip()
        if not name:
            txt = '未选择工作流'
        else:
            bind = str(getattr(self, '_binding_status_txt', "") or "").strip()
            if bind:
                txt = f"正在编辑：{name}    {bind}"
            else:
                txt = f"正在编辑：{name}"
        try:
            if hasattr(self, 'editing_label') and self.editing_label is not None:
                self.editing_label.setText(txt)
        except Exception:
            pass

    def _refresh_run_buttons(self):
        manager = getattr(self, '_engine_manager', None)
        run_btn = None
        stop_btn = None
        try:
            if hasattr(self, 'middle_controls') and self.middle_controls is not None:
                run_btn = self.middle_controls.buttons.get('运行')
                stop_btn = self.middle_controls.buttons.get('停止')
        except Exception:
            run_btn = None
            stop_btn = None
        active = getattr(self, 'active_script', None)
        active_str = str(active or "").strip() if active else ""
        is_active = False
        cur_state = ""
        if manager is not None and active_str:
            try:
                is_active = bool(manager.is_active(active_str))
            except Exception:
                is_active = False
            try:
                cur_state = str(manager.state(active_str) or "")
            except Exception:
                cur_state = ""
        running_states = {
            getattr(self._engine_session_state, 'RUNNING', 'RUNNING'),
            getattr(self._engine_session_state, 'STARTING', 'STARTING'),
            getattr(self._engine_session_state, 'STOPPING', 'STOPPING'),
            getattr(self._engine_session_state, 'FINALIZING', 'FINALIZING'),
        }
        armed_state = getattr(self._engine_session_state, 'ARMED', 'ARMED')
        try:
            if run_btn is not None:
                run_btn.setEnabled(bool(active_str) and not is_active)
        except Exception:
            pass
        try:
            if stop_btn is not None:
                enable_stop = bool(active_str) and (
                    cur_state in running_states or cur_state == armed_state or is_active
                )
                stop_btn.setEnabled(enable_stop)
        except Exception:
            pass

        # 「搜索选定 / 打包为EXE / YOLO训练」都要先有脚本:
        # 没选中任何脚本时与「运行 / 停止」一样置灰, 不给点。
        try:
            if hasattr(self, 'middle_controls') and self.middle_controls is not None:
                has_script = bool(active_str)
                for _key in ('窗口绑定', '打包为EXE',
                             'YOLO训练'):
                    _btn = self.middle_controls.buttons.get(_key)
                    if _btn is not None:
                        _btn.setEnabled(has_script)
        except Exception:
            pass

    # ── 运行管理 (顶部工具栏「运行管理」) ─────────────────────────────────
    # 一块常驻桌面的小面板: 总控 (全部运行 / 全部停止) + 每个脚本一行状态。
    # 主程序最小化 / 收进托盘时它照样挂在桌面上, 所以"只看它就够"。
    # 外观与配置都在 mainapp.zujian.run_manager 里 (存 软件设置.ini 的「运行管理」一行);
    # 这里只做三件事: 拿引擎的真实状态喂给它、把它的点击翻译成启停、管它的生老病死。
    def _run_manager_module(self):
        try:
            from mainapp.zujian import run_manager
            return run_manager
        except Exception:
            return None

    def _run_manager_config(self):
        cached = getattr(self, "_run_manager_cfg", None)
        if isinstance(cached, dict) and cached:
            return dict(cached)
        mod = self._run_manager_module()
        cfg = {}
        if mod is not None:
            try:
                cfg = mod.load_config()
            except Exception:
                cfg = {}
        self._run_manager_cfg = dict(cfg or {})
        return dict(self._run_manager_cfg)

    def _run_manager_ensure(self):
        """拿到那块面板 (第一次调用时才建)。失败返回 None, 一切调用点都要容错。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            return overlay
        mod = self._run_manager_module()
        if mod is None:
            return None
        cfg = self._run_manager_config()
        try:
            overlay = mod.RunManagerOverlay(cfg)
        except Exception:
            return None
        overlay.on_toggle = self._run_manager_toggle
        overlay.on_start_all = self._run_manager_start_all
        overlay.on_stop_all = self._run_manager_stop_all
        overlay.on_close = self._run_manager_hide
        overlay.on_activate_main = self._run_manager_activate_main
        overlay.on_setup = self.on_run_manager
        overlay.on_position_changed = self._run_manager_position_changed
        self._run_manager_overlay = overlay
        return overlay

    def on_run_manager(self):
        """工具栏「运行管理」: 打开设置窗口 —— 那块真身同时切进"编辑中"当预览。"""
        dlg = getattr(self, "_run_manager_dialog", None)
        try:
            if dlg is not None and dlg.isVisible():
                dlg.raise_()
                dlg.activateWindow()
                return
        except Exception:
            pass
        mod = self._run_manager_module()
        overlay = self._run_manager_ensure()
        if overlay is not None:
            try:
                overlay.show()
                overlay.raise_()
            except Exception:
                pass
        self._run_manager_refresh()
        if overlay is not None:
            self._run_manager_start_timer()
        if mod is None:
            return
        try:
            dlg = mod.open_settings(host=self, overlay=overlay,
                                    config=self._run_manager_config(),
                                    on_apply=self._run_manager_apply_config)
        except Exception:
            return
        self._run_manager_dialog = dlg
        try:
            dlg.finished.connect(lambda _r=0: self._run_manager_on_dialog_closed())
        except Exception:
            pass

    def _run_manager_on_dialog_closed(self):
        self._run_manager_dialog = None
        cfg = self._run_manager_config()
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.apply_config(cfg, keep_position=True)
            except Exception:
                pass
        self._run_manager_apply_visibility(cfg)
        # 关掉设置窗口 = 面板退出预览态: 必须**立刻重灌一遍真实脚本列表**。
        # 面板自己会把记下的真实数据摆回来 (见 RunManagerPanel.set_rows), 但宿主
        # 这层"内容没变就不灌"的去重缓存也要作废 —— 它记的是预览期间灌过的内容,
        # 不清掉的话下一拍会被整段跳过, 列表就得等到某个脚本状态变了才冒出来
        # (现场报的正是"应用完要手动跑一次脚本才刷得出来")。
        # 脚本名那份 2 秒缓存一起作废: 设置窗口开着的时候工作流可能已经改了名。
        self._run_manager_last_rows = None
        self._run_manager_names_cache = None
        self._run_manager_refresh()

    def _run_manager_retranslate(self):
        """换语言: 把运行管理那块 (常驻面板 + 已打开的设置窗口) 的文字重刷一遍。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.retranslate()
            except Exception:
                pass
        dlg = getattr(self, "_run_manager_dialog", None)
        if dlg is not None:
            try:
                dlg.retranslate()
            except Exception:
                pass

    def _run_manager_persist(self, cfg):
        """运行管理配置落盘 —— 只有这里能写这一行。

        为什么不能直接调 mod.save_config: 主窗口那份 软件设置.ini 是**从启动时的
        内存快照 _saved_settings 拼**出来的 (_collect_settings -> _write_settings_ini),
        而运行管理有自己的写入口。不同步的话, 用户刚在运行管理里点完「应用」、
        刚把面板拖到位, 下一次主窗口存设置就把这一行盖回启动时的旧值 ——
        现场表现就是"参数设置好、重启软件又全变回默认, 位置也忘了"。
        所以这里写完盘, 顺手把快照里那一行也更新掉。
        """
        mod = self._run_manager_module()
        if mod is None:
            return False
        try:
            cfg = mod.normalize_config(cfg)
        except Exception:
            return False
        self._run_manager_cfg = dict(cfg)
        ok = False
        try:
            ok = bool(mod.save_config(cfg))
        except Exception:
            ok = False
        try:
            self._saved_settings[mod.CONFIG_KEY] = mod.config_to_json(cfg)
        except Exception:
            pass
        return ok

    def _run_manager_apply_config(self, cfg):
        """设置窗口点「应用」: 落盘 + 立刻生效。返回 False 表示没存成。"""
        mod = self._run_manager_module()
        if mod is None:
            return False
        try:
            cfg = mod.normalize_config(cfg)
        except Exception:
            return False
        if self._run_manager_persist(cfg) is False:
            return False
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.apply_config(cfg, keep_position=True)
                overlay.set_locked(bool(cfg.get("锁定", False)))
            except Exception:
                pass
        self._run_manager_apply_visibility(cfg)
        try:
            t = getattr(self, "_run_manager_timer", None)
            if t is not None:
                t.setInterval(max(1, int(cfg.get("刷新间隔", 1000))))
        except Exception:
            pass
        return True

    def _run_manager_apply_visibility(self, cfg=None):
        if cfg is None:
            cfg = self._run_manager_config()
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is None:
            return
        try:
            if bool(cfg.get("显示控件", True)):
                overlay.show()
                overlay.raise_()
                self._run_manager_start_timer()
            else:
                overlay.hide()
                self._run_manager_stop_timer()
        except Exception:
            pass

    def _run_manager_show(self):
        overlay = self._run_manager_ensure()
        if overlay is None:
            return
        try:
            overlay.apply_config(self._run_manager_config(), keep_position=True)
        except Exception:
            pass
        try:
            overlay.show()
            overlay.raise_()
        except Exception:
            pass
        self._run_manager_refresh()
        self._run_manager_start_timer()

    def _run_manager_toggle_visible(self):
        """快捷键: 显示 / 隐藏面板 (藏起来的那次也存进配置, 下次启动跟着走)。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                if overlay.isVisible():
                    cfg = self._run_manager_config()
                    cfg["显示控件"] = False
                    self._run_manager_persist(cfg)
                    self._run_manager_hide()
                    return
            except Exception:
                pass
        cfg = self._run_manager_config()
        cfg["显示控件"] = True
        self._run_manager_persist(cfg)
        self._run_manager_show()
        self._run_manager_toast("rm_toast_shown")

    def _run_manager_toggle_lock(self):
        """快捷键: 锁定 / 解锁 —— 锁上就拖不动, 免得误拖。"""
        overlay = self._run_manager_ensure()
        if overlay is None:
            return
        locked = True
        try:
            locked = not bool(overlay.is_locked())
            overlay.set_locked(locked)
        except Exception:
            return
        cfg = self._run_manager_config()
        cfg["锁定"] = bool(locked)
        self._run_manager_persist(cfg)
        self._run_manager_toast("rm_toast_locked" if locked else "rm_toast_unlocked")
        # 设置窗口正开着的话, 那个勾也得跟着翻 (否则关窗时又被写回去)
        try:
            dlg = getattr(self, "_run_manager_dialog", None)
            if dlg is not None and dlg.isVisible():
                dlg.chk_locked.blockSignals(True)
                dlg.chk_locked.setChecked(bool(locked))
                dlg.chk_locked.blockSignals(False)
                dlg._cfg["锁定"] = bool(locked)
                dlg._saved_cfg["锁定"] = bool(locked)
        except Exception:
            pass

    def _run_manager_hide(self):
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.hide()
            except Exception:
                pass
        self._run_manager_stop_timer()
        self._run_manager_toast("rm_toast_hidden")

    def _run_manager_activate_main(self):
        """把主界面从托盘 / 最小化里叫回来 (面板标题栏那颗绿点 / 双击标题)。"""
        try:
            self._show_from_tray()
        except Exception:
            pass
        try:
            if bool(self.isMinimized()):
                self.showNormal()
        except Exception:
            pass
        try:
            self.raise_()
            self.activateWindow()
        except Exception:
            pass

    def _run_manager_position_changed(self, x, y):
        """用户把面板拖到别处 —— 立刻记住 (下次开软件还在那儿)。

        这是**唯一**的位置来源: 九宫格与"精确坐标"两个设置项已经删了,
        没拖过就摆屏幕正中 (见 run_manager.resolve_position)。
        """
        cfg = self._run_manager_config()
        cfg["位置已保存"] = True
        cfg["位置X"] = int(x)
        cfg["位置Y"] = int(y)
        self._run_manager_persist(cfg)

    # ── 状态 ─────────────────────────────────────────────────────────
    def _run_manager_state_key(self, name):
        mgr = getattr(self, '_engine_manager', None)
        st = getattr(self, '_engine_session_state', None)
        if mgr is None or st is None:
            return "idle"
        try:
            state = str(mgr.state(name) or "")
        except Exception:
            return "idle"
        table = (
            (getattr(st, "RUNNING", None), "running"),
            (getattr(st, "STARTING", None), "starting"),
            (getattr(st, "VALIDATING", None), "starting"),
            (getattr(st, "STOPPING", None), "stopping"),
            (getattr(st, "FINALIZING", None), "finalizing"),
            (getattr(st, "ARMED", None), "armed"),
            (getattr(st, "FAILED", None), "failed"),
            (getattr(st, "COMPLETED", None), "completed"),
            (getattr(st, "STOPPED", None), "stopped"),
        )
        for value, key in table:
            if value is not None and state == value:
                return key
        return "idle"

    def _run_manager_is_active(self, name):
        mgr = getattr(self, '_engine_manager', None)
        if mgr is None:
            return False
        try:
            if bool(mgr.is_active(name)):
                return True
        except Exception:
            pass
        return self._run_manager_state_key(name) in (
            "running", "starting", "stopping", "finalizing", "armed")

    def _run_manager_script_names(self):
        """面板里要列哪些脚本: 先把"活动的"排前面, 再补磁盘上 / 树里的。"""
        names = []
        seen = set()

        def _add(raw):
            s = str(raw or "").strip()
            if s and s not in seen:
                seen.add(s)
                names.append(s)

        mgr = getattr(self, '_engine_manager', None)
        if mgr is not None:
            try:
                for n in (mgr.active_scripts() or ()):
                    _add(n)
            except Exception:
                pass
        # 内存里的工作流缓存**每拍都读** —— 就是一次 dict.keys(), 但"刚新建 /
        # 刚打开的脚本"必须立刻出现在面板上, 不能等缓存。
        # 注意: 这里是主窗口的 self.scripts; 引擎那边叫 _scripts ——
        # 两个名字看着几乎一样, 用错了就一个脚本都列不出来。
        try:
            for n in sorted((getattr(self, "scripts", {}) or {}).keys()):
                _add(n)
        except Exception:
            pass
        # 磁盘 + 目录树要 os.listdir / 遍历控件树, 慢得多, 而刷新间隔最低 50ms ——
        # 这两份缓存 2 秒。它们只影响"别处新建的脚本多久冒出来", 慢一点没关系。
        try:
            import time as _time
            now = _time.monotonic()
        except Exception:
            now = 0.0
        cached = getattr(self, "_run_manager_names_cache", None)
        if cached is None or (now - cached[0]) > 2.0:
            rest = []
            try:
                rest.extend(sorted(self._disk_script_names() or ()))
            except Exception:
                pass
            try:
                rest.extend(sorted(self._tree_script_names() or ()))
            except Exception:
                pass
            cached = (now, tuple(rest))
            self._run_manager_names_cache = cached
        for n in cached[1]:
            _add(n)
        return names

    def _run_manager_rows(self):
        cfg = self._run_manager_config()
        started = getattr(self, "_run_manager_started", None)
        if not isinstance(started, dict):
            started = {}
            self._run_manager_started = started
        try:
            import time as _time
            now = _time.monotonic()
        except Exception:
            now = 0.0
        rows = []
        for name in self._run_manager_script_names():
            key = self._run_manager_state_key(name)
            active = key in ("running", "starting", "stopping", "finalizing", "armed")
            elapsed = 0.0
            if active or key == "completed":
                t0 = started.get(name)
                if t0 is None:
                    t0 = started[name] = now
                try:
                    elapsed = max(0.0, float(now) - float(t0))
                except Exception:
                    elapsed = 0.0
            else:
                started.pop(name, None)
            rows.append({"name": name, "state": key,
                         "active": active, "elapsed": elapsed})
        if str(cfg.get("显示范围") or "") == "仅活动脚本":
            rows = [r for r in rows if r.get("active")]
        return rows

    # ── 刷新 ─────────────────────────────────────────────────────────
    def _run_manager_start_timer(self):
        t = getattr(self, "_run_manager_timer", None)
        if t is None:
            t = QTimer(self)
            t.timeout.connect(self._run_manager_refresh)
            self._run_manager_timer = t
        try:
            # 下限 1ms: 现场要拿它验证"折叠顿挫是不是刷新率造成的"。
            # 不夹 200 了 —— 夹住的话设置 1ms 也只会按 200ms 跑, 测了个假的。
            t.setInterval(max(1, int(self._run_manager_config().get("刷新间隔", 1000))))
        except Exception:
            try:
                t.setInterval(1000)
            except Exception:
                return
        try:
            if not t.isActive():
                t.start()
        except Exception:
            pass

    def _run_manager_stop_timer(self):
        try:
            t = getattr(self, "_run_manager_timer", None)
            if t is not None and t.isActive():
                t.stop()
        except Exception:
            pass

    def _run_manager_refresh(self):
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is None:
            return
        try:
            if not overlay.isVisible():
                self._run_manager_stop_timer()
                return
        except Exception:
            pass
        try:
            rows = self._run_manager_rows()
        except Exception:
            rows = []
        # 刷新间隔最低可以设到 1ms: 那种频率下"每拍都灌一遍"纯属白烧。
        # 内容 (名字/状态/耗时) 和上一拍完全一样就直接跳过。
        try:
            if rows == getattr(self, "_run_manager_last_rows", None):
                return
            self._run_manager_last_rows = rows
        except Exception:
            pass
        try:
            overlay.set_rows(rows)
        except Exception:
            pass

    def _run_manager_on_engine_event(self, event):
        """引擎事件 -> 面板。事件很密, 这里按时间戳限流 (200ms 一次足够)。"""
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is None:
            return
        visible = False
        try:
            visible = bool(overlay.isVisible())
        except Exception:
            visible = False
        try:
            import time as _time
            now = _time.monotonic()
        except Exception:
            now = 0.0
        state = ""
        try:
            state = str(getattr(event, 'state', "") or "")
        except Exception:
            state = ""
        st = getattr(self, '_engine_session_state', None)
        live = False
        if st is not None and state:
            live = state in {
                getattr(st, "RUNNING", None),
                getattr(st, "STARTING", None),
                getattr(st, "ARMED", None),
                getattr(st, "FINALIZING", None),
            }
        # 有脚本真的跑起来了 -> 面板还没露脸就把它叫出来 (用户要的就是这个)
        if live and not visible:
            try:
                if bool(self._run_manager_config().get("自动弹出", False)):
                    self._run_manager_show()
                    visible = True
            except Exception:
                pass
        if not visible:
            return
        last = float(getattr(self, "_run_manager_event_ts", 0.0) or 0.0)
        if now and (now - last) < 0.2 and not live:
            return
        self._run_manager_event_ts = now
        self._run_manager_refresh()

    # ── 启停 ─────────────────────────────────────────────────────────
    def _run_manager_toast(self, key, **kwargs):
        try:
            from mainapp.zujian.lang_table import get_text
            lang = str(getattr(self, '_ui_lang_code', 'zh_CN') or 'zh_CN')
            text = get_text(lang, key)
        except Exception:
            text = str(key)
        try:
            if kwargs:
                text = str(text).format(**kwargs)
        except Exception:
            pass
        try:
            self.view.show_toast(text, duration=1800)
        except Exception:
            pass
        try:
            if hasattr(self, 'status') and self.status is not None:
                self.status.showMessage(text, 2200)
        except Exception:
            pass

    def _run_manager_start(self, name):
        """启动一个脚本。当前正在编辑的那个走老路子 (自动保存/自检/报错弹窗都在里面)。"""
        name = str(name or "").strip()
        mgr = getattr(self, '_engine_manager', None)
        if mgr is None or not name:
            return False
        try:
            if bool(mgr.is_active(name)):
                return True
        except Exception:
            pass
        active = str(getattr(self, 'active_script', "") or "").strip()
        if name == active:
            try:
                self.on_run_script()
            except Exception:
                return False
            return True
        try:
            self._load_workflow_from_disk_if_needed(name)
        except Exception:
            pass
        snapshot = None
        try:
            snapshot = (getattr(self, "scripts", {}) or {}).get(name)
        except Exception:
            snapshot = None
        if not isinstance(snapshot, dict):
            self._run_manager_toast("rm_toast_bad_script", name=name)
            return False
        try:
            script_dir = self._script_dir(name)
        except Exception:
            script_dir = ""
        try:
            mgr.run_script(snapshot, name, script_dir)
        except Exception as exc:
            try:
                self._append_engine_diag("run manager: start %r failed: %r" % (name, exc))
            except Exception:
                pass
            self._run_manager_toast("rm_toast_start_fail", name=name)
            return False
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        self._run_manager_toast("rm_toast_started", name=name)
        return True

    def _run_manager_stop(self, name):
        name = str(name or "").strip()
        mgr = getattr(self, '_engine_manager', None)
        if mgr is None or not name:
            return False
        active = str(getattr(self, 'active_script', "") or "").strip()
        if name == active:
            try:
                self.on_stop_script()
            except Exception:
                return False
            return True
        try:
            done = bool(mgr.stop_script(name))
        except Exception:
            done = False
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        return done

    def _run_manager_toggle(self, name):
        name = str(name or "").strip()
        if not name:
            return
        if self._run_manager_is_active(name):
            self._run_manager_stop(name)
        else:
            self._run_manager_start(name)
        self._run_manager_refresh()

    def _run_manager_start_all(self):
        names = self._run_manager_script_names()
        if not names:
            self._run_manager_toast("rm_toast_no_script")
            return
        started = 0
        for name in names:
            try:
                if self._run_manager_is_active(name):
                    continue
                if self._run_manager_start(name):
                    started += 1
            except Exception:
                continue
        if started:
            self._run_manager_toast("rm_toast_all_started", count=started)
        self._run_manager_refresh()

    def _run_manager_stop_all(self):
        names = self._run_manager_script_names()
        stopped = 0
        for name in names:
            try:
                if not self._run_manager_is_active(name):
                    continue
                if self._run_manager_stop(name):
                    stopped += 1
            except Exception:
                continue
        if stopped:
            self._run_manager_toast("rm_toast_all_stopped", count=stopped)
        else:
            self._run_manager_toast("rm_toast_none_active")
        self._run_manager_refresh()

    def shutdown_run_manager(self):
        self._run_manager_stop_timer()
        dlg = getattr(self, "_run_manager_dialog", None)
        if dlg is not None:
            try:
                dlg.close()
            except Exception:
                pass
        self._run_manager_dialog = None
        overlay = getattr(self, "_run_manager_overlay", None)
        if overlay is not None:
            try:
                overlay.hide()
            except Exception:
                pass
            try:
                overlay.deleteLater()
            except Exception:
                pass
        self._run_manager_overlay = None

    def _engine_set_tree_mark(self, name: str, marker: str, color: QColor):
        try:
            tree = self.script_list.tree
        except Exception:
            return
        if tree is None:
            return
        name_str = str(name or "").strip()
        if not name_str:
            return
        for i in range(tree.topLevelItemCount()):
            it = tree.topLevelItem(i)
            if it is None:
                continue
            try:
                cur = str(it.text(0) or "")
            except Exception:
                cur = ""
            base_name = cur
            if base_name.startswith('*'):
                base_name = base_name[1:].lstrip()
            if base_name == name_str:
                try:
                    it.setText(0, name_str)
                except Exception:
                    pass
                try:
                    it.setForeground(0, QBrush(color))
                except Exception:
                    pass
                return

    def _engine_clear_tree_mark(self, name: str):
        try:
            tree = self.script_list.tree
        except Exception:
            return
        if tree is None:
            return
        name_str = str(name or "").strip()
        if not name_str:
            return
        for i in range(tree.topLevelItemCount()):
            it = tree.topLevelItem(i)
            if it is None:
                continue
            try:
                cur = str(it.text(0) or "")
            except Exception:
                cur = ""
            base_name = cur
            if base_name.startswith('*'):
                base_name = base_name[1:].lstrip()
            if base_name == name_str:
                try:
                    it.setText(0, name_str)
                except Exception:
                    pass
                try:
                    it.setForeground(0, QBrush(QColor(128, 128, 128)))
                except Exception:
                    pass
                return

    def _engine_any_session_active(self) -> bool:
        



        mgr = getattr(self, '_engine_manager', None)
        if mgr is None:
            return False
        try:
            names = list(getattr(mgr, 'active_scripts', lambda: ()) or ())
        except Exception:
            names = []
        if names:
            return True
        st_cls = getattr(self, '_engine_session_state', None)
        running = {
            getattr(st_cls, 'RUNNING', 'RUNNING'),
            getattr(st_cls, 'STARTING', 'STARTING'),
            getattr(st_cls, 'STOPPING', 'STOPPING'),
            getattr(st_cls, 'FINALIZING', 'FINALIZING'),
            getattr(st_cls, 'ARMED', 'ARMED'),
        }
        try:
            for s in list(getattr(mgr, '_scripts', {}) or {}):
                try:
                    st = str(mgr.state(s) or "")
                    if st in running:
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    def _append_engine_diag(self, msg: str) -> None:
        
        try:
            import datetime
            import tempfile
            path = os.path.join(tempfile.gettempdir(), 'af_engine_diag.log')
            with open(path, 'a', encoding='utf-8') as f:
                f.write('[%s] %s\n' % (
                    datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), msg))
        except Exception:
            pass

    def _engine_watchdog_tick(self) -> None:
        









        try:
            scene = getattr(self, 'scene', None)
            if scene is None:
                return
            any_active = False
            try:
                any_active = bool(self._engine_any_session_active())
            except Exception:
                any_active = False
            recovered = False
            try:
                anim_on = bool(getattr(scene, '_engine_animation_active', False))
            except Exception:
                anim_on = False
            if anim_on and not any_active:
                try:
                    self._engine_set_animation_active(False)
                except Exception:
                    pass
                try:
                    for e in list(scene.edges):
                        e.flow_particles = []
                        e.traversal_particles = []
                        e.update()
                except Exception:
                    pass
                try:
                    v = getattr(self, 'view', None)
                    if v is not None and getattr(v, '_bridge', None) is not None:
                        v._bridge.runtimeStateChanged.emit()
                except Exception:
                    pass
                recovered = True
            try:
                locked = bool(getattr(scene, 'engine_locked', False))
            except Exception:
                locked = False
            if locked and not any_active:
                try:
                    scene.engine_locked = False
                except Exception:
                    pass
                recovered = True
            if recovered:
                try:
                    ctx = []
                    try:
                        _mgr = getattr(self, '_engine_manager', None)
                        _asc = getattr(_mgr, 'active_scripts', None)
                        if callable(_asc):
                            _as_list = list(_asc() or ())
                        else:
                            _as_list = list(_asc or ())
                        ctx.append('anim=' + str(anim_on))
                        ctx.append('locked=' + str(locked))
                        ctx.append('any_active=' + str(any_active))
                        ctx.append('active_scripts=' + repr(_as_list))
                        ctx.append('runtime_scripts=' + repr(sorted(getattr(self, '_engine_runtime_active_scripts', set()) or set())))
                    except Exception:
                        pass
                    self._append_engine_diag('canvas auto-recovered (stuck engine state): ' + ' '.join(ctx))
                except Exception:
                    pass
                try:
                    self.view.show_toast(L('ui_canvas_auto_recover'), duration=2500)
                except Exception:
                    pass
                try:
                    self._refresh_status_text()
                except Exception:
                    pass
        except Exception:
            pass

    def _engine_lock_canvas(self, locked: bool) -> None:
        








        if locked:
            try:
                self.scene.engine_locked = True
            except Exception:
                pass
            return

        try:
            if self._engine_any_session_active():
                return
        except Exception:
            pass
        try:
            self.scene.engine_locked = False
        except Exception:
            pass

    def _clear_run_selection(self):
        





        try:
            self.scene.clearSelection()
        except Exception:
            pass
        try:
            v = getattr(self, 'view', None)
            if v is not None:
                nm = getattr(v, '_node_model', None)
                em = getattr(v, '_edge_model', None)
                gm = getattr(v, '_group_model', None)
                if nm is not None and hasattr(nm, 'touch_selections'):
                    nm.touch_selections()
                if em is not None and hasattr(em, 'touch_selections'):
                    em.touch_selections()
                if gm is not None:
                    try:
                        for row in range(len(gm._ids)):
                            gm._emit_data_changed(row, 'selected')
                    except Exception:
                        pass
        except Exception:
            pass

    def _engine_set_animation_active(self, on: bool) -> None:
        



















        try:
            self.scene._engine_animation_active = bool(on)
            if bool(on):
                try:
                    self.scene.ensure_anim_timer()
                except Exception:
                    pass
                try:
                    nids, cids = self._collect_running_plan_node_ids()
                    self.scene._running_plan_node_ids = nids
                    self.scene._running_plan_card_ids = cids
                except Exception:
                    try:
                        self.scene._running_plan_node_ids = set()
                    except Exception:
                        pass
                    try:
                        self.scene._running_plan_card_ids = set()
                    except Exception:
                        pass




                try:
                    plan_nids = set(getattr(self.scene, '_running_plan_node_ids', set()) or set())
                    plan_cids = set(getattr(self.scene, '_running_plan_card_ids', set()) or set())
                    for n in list(self.scene.nodes.values()):
                        try:
                            n_nid = str(getattr(n, 'node_id', "") or "")
                            n_cid = str(getattr(n, 'card_id', "") or "")
                            in_plan = (
                                (n_nid and n_nid in plan_nids)
                                or (n_cid and n_cid in plan_cids)
                            )
                            if not in_plan:

                                continue
                            try:

                                if not hasattr(n, '_saved_cache_mode'):
                                    n._saved_cache_mode = int(n.cacheMode())
                            except Exception:
                                pass
                            try:
                                n.setCacheMode(QGraphicsItem.NoCache)
                            except Exception:
                                pass
                            try:
                                n.update()
                            except Exception:
                                pass
                        except Exception:
                            pass
                    for e in list(self.scene.edges):
                        try:
                            e.update()
                        except Exception:
                            pass
                except Exception:
                    pass
            else:
                try:
                    self.scene._running_plan_node_ids = set()
                except Exception:
                    pass
                try:
                    self.scene._running_plan_card_ids = set()
                except Exception:
                    pass

                try:
                    for n in list(self.scene.nodes.values()):
                        try:
                            try:
                                saved = getattr(n, '_saved_cache_mode', None)
                                if saved is not None:
                                    n.setCacheMode(saved)
                                try:
                                    del n._saved_cache_mode
                                except Exception:
                                    pass
                            except Exception:
                                pass
                            try:
                                n.update()
                            except Exception:
                                pass
                        except Exception:
                            pass
                    for e in list(self.scene.edges):
                        try:
                            e.update()
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass

    def _collect_running_plan_node_ids(self) -> tuple[set, set]:
        





        node_ids: set = set()
        card_ids: set = set()
        manager = getattr(self, '_engine_manager', None)
        if manager is None:
            return node_ids, card_ids



        try:
            active_names = set(getattr(manager, 'active_scripts', lambda: ()) or ())
        except Exception:
            active_names = set()
        try:
            running_states = {
                getattr(self._engine_session_state, 'RUNNING', 'RUNNING'),
                getattr(self._engine_session_state, 'STARTING', 'STARTING'),
                getattr(self._engine_session_state, 'STOPPING', 'STOPPING'),
                getattr(self._engine_session_state, 'FINALIZING', 'FINALIZING'),
            }
        except Exception:
            running_states = set()

        try:
            scripts = getattr(manager, '_scripts', {}) or {}
        except Exception:
            scripts = {}
        for name, rec in scripts.items():
            try:
                state = str(manager.state(name) or "")
            except Exception:
                state = ""
            if state not in running_states:
                continue
            try:
                plan = getattr(rec, 'plan', None)
                nodes_map = getattr(plan, 'nodes', {}) or {}
                for nid, plan_node in nodes_map.items():
                    try:
                        node_ids.add(str(nid))
                    except Exception:
                        pass
                    try:
                        cid = str(getattr(plan_node, 'card_id', "") or "")
                        if cid:
                            card_ids.add(cid)
                    except Exception:
                        pass
            except Exception:
                continue
        return node_ids, card_ids

    def _engine_apply_running_visual(self, script_name: str, *, start_flow: bool = True) -> None:
        






        name = str(script_name or "").strip()
        if not name:
            return
        active_str = str(getattr(self, 'active_script', "") or "").strip()
        if active_str != name:

            self._engine_runtime_active_scripts.add(name)
            self._engine_lock_canvas(True)
            return
        self._engine_runtime_active_scripts.add(name)
        self._engine_lock_canvas(True)
        try:
            scene = self.scene
            if start_flow:

                self._engine_set_animation_active(True)



                try:
                    flow_enabled = bool(getattr(scene, '_engine_flow_enabled', True))
                except Exception:
                    flow_enabled = True
                if flow_enabled:
                    try:
                        fc = getattr(scene, 'flow_controller', None)
                        if fc is None:
                            fc = FlowMarquee(scene)
                            scene.flow_controller = fc
                        if not fc.is_active():
                            fc.start()
                    except Exception:
                        pass
        except Exception:
            pass

    def _engine_clear_running_visual(self, script_name: str) -> None:
        



        name = str(script_name or "").strip()
        if not name:
            return
        self._engine_runtime_active_scripts.discard(name)
        try:
            scene = self.scene
            try:
                fc = getattr(scene, 'flow_controller', None)
                if fc is not None:
                    fc.stop()
            except Exception:
                pass
            for e in list(scene.edges):
                try:
                    e.flow_particles = []
                except Exception:
                    pass
                try:
                    e.traversal_particles = []
                except Exception:
                    pass
                try:
                    e.update()
                except Exception:
                    pass
            try:
                for n in list(scene.nodes.values()):
                    try:
                        n.perimeter_particles = []
                    except Exception:
                        pass
                    try:
                        n.update()
                    except Exception:
                        pass
            except Exception:
                pass
        except Exception:
            pass

        try:
            still_running = False
            try:
                for sn in self._engine_runtime_active_scripts:
                    pass
            except Exception:
                still_running = False
            if not still_running:
                self._engine_set_animation_active(False)
        except Exception:
            pass
        try:
            self._engine_lock_canvas(False)
        except Exception:
            pass

    def _engine_find_edge(self, src_node_id, src_port, dst_node_id, dst_port):
        



        scene = self.scene
        sn = str(src_node_id or "")
        dn = str(dst_node_id or "")
        if not sn and not dn:
            return None
        for e in list(scene.edges):
            try:
                sp = getattr(e, 'start_port', None)
                ep = getattr(e, 'end_port', None)
                if sp is None or ep is None:
                    continue
                sp_node = str(getattr(getattr(sp, 'node', None), 'node_id', "") or "")
                ep_node = str(getattr(getattr(ep, 'node', None), 'node_id', "") or "")
                if sn and sp_node != sn:
                    continue
                if dn and ep_node != dn:
                    continue
                if src_port is not None:
                    if str(getattr(sp, 'name', "") or "") != str(src_port):
                        continue
                if dst_port is not None:
                    if str(getattr(ep, 'name', "") or "") != str(dst_port):
                        continue
                return e
            except Exception:
                continue
        return None

    def _engine_handle_edge_traversal(self, details) -> None:
        
        if not isinstance(details, dict):
            return
        try:
            src_node = details.get('source_node')
            src_port = details.get('source_port')
            dst_node = details.get('target_node')
            dst_port = details.get('target_port')
        except Exception:
            src_node = src_port = dst_node = dst_port = None
        try:
            e = self._engine_find_edge(src_node, src_port, dst_node, dst_port)
        except Exception:
            e = None
        if e is None:
            return
        try:
            e.push_traversal_particle(duration=0.85)
            e.set_runtime_highlight(True)
        except Exception:
            pass
        try:
            self.scene.ensure_anim_timer()
        except Exception:
            pass

    def _engine_find_node(self, node_id):
        node_id_str = str(node_id or "").strip()
        if not node_id_str:
            return None
        try:
            nodes = getattr(self.scene, 'nodes', {}) or {}
        except Exception:
            nodes = {}
        for n in nodes.values():
            try:
                if str(getattr(n, 'node_id', "") or "") == node_id_str:
                    return n
            except Exception:
                continue
        return None

    def _engine_flash_node(self, node):
        




        if node is None:
            return
        try:
            node.begin_runtime_activation()
        except Exception:
            pass
        try:
            node.update()
        except Exception:
            pass

    def _engine_unflash_node(self, node):
        if node is None:
            return
        try:
            node.end_runtime_activation()
        except Exception:
            pass
        try:
            node.update()
        except Exception:
            pass

    def _on_engine_event(self, event):
        manager = getattr(self, '_engine_manager', None)
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        try:
            self._run_manager_on_engine_event(event)
        except Exception:
            pass
        if event is None:
            return
        try:
            kind = str(getattr(event, 'kind', "") or "")
        except Exception:
            kind = ""
        try:
            state = str(getattr(event, 'state', "") or "")
        except Exception:
            state = ""
        try:
            script_name = str(getattr(event, 'script_name', "") or "").strip()
        except Exception:
            script_name = ""
        try:
            node_id = getattr(event, 'node_id', None)
        except Exception:
            node_id = None
        try:
            message = str(getattr(event, 'message', "") or "")
        except Exception:
            message = ""
        try:
            details = getattr(event, 'details', None) or {}
        except Exception:
            details = {}
        SessionStateCls = getattr(self, '_engine_session_state', None)
        running_states = {
            getattr(SessionStateCls, 'RUNNING', 'RUNNING'),
            getattr(SessionStateCls, 'STARTING', 'STARTING'),
            getattr(SessionStateCls, 'STOPPING', 'STOPPING'),
            getattr(SessionStateCls, 'FINALIZING', 'FINALIZING'),
        }
        terminal_states = {
            getattr(SessionStateCls, 'COMPLETED', 'COMPLETED'),
            getattr(SessionStateCls, 'STOPPED', 'STOPPED'),
            getattr(SessionStateCls, 'FAILED', 'FAILED'),
        }
        armed_state = getattr(SessionStateCls, 'ARMED', 'ARMED')






        try:
            if kind == 'system_timer':
                from mainapp.zujian.timer_overlay import show_timer_overlay
                show_timer_overlay(details)
            elif kind == 'yolo_overlay':


                from mainapp.zujian.yolo_overlay import show_yolo_overlay
                show_yolo_overlay(details)
            elif kind == 'state' and state in terminal_states:
                from mainapp.zujian.timer_overlay import hide_timer_overlay
                hide_timer_overlay()
                from mainapp.zujian.yolo_overlay import hide_yolo_overlay
                hide_yolo_overlay()
        except Exception:
            pass

        try:
            highlight_id = None
            if node_id:
                highlight_id = str(node_id)
            elif isinstance(details, dict):
                v = details.get('node_id')
                if v is not None:
                    highlight_id = str(v)
            if not highlight_id and isinstance(details, dict):
                v = details.get('card_id')
                if v is not None:
                    cid = str(v)
                    try:
                        nodes = getattr(self.scene, 'nodes', {}) or {}
                    except Exception:
                        nodes = {}
                    for n in nodes.values():
                        try:
                            if str(getattr(n, 'card_id', "") or "") == cid:
                                try:
                                    nid = str(getattr(n, 'node_id', "") or "")
                                except Exception:
                                    nid = ""
                                if nid:
                                    highlight_id = nid
                                break
                        except Exception:
                            continue
            if highlight_id:
                nd = self._engine_find_node(highlight_id)
                if nd is not None:
                    self._engine_flash_node(nd)
        except Exception:
            pass





        try:
            if kind == 'node_started' and node_id:
                nd = self._engine_find_node(str(node_id))
                if nd is not None:
                    try:
                        nd.begin_runtime_activation()
                    except Exception:
                        pass
                    try:
                        nd.update()
                    except Exception:
                        pass
            elif kind == 'node_finished':

                try:
                    details_node = None
                    if isinstance(details, dict):
                        details_node = details.get('node_id')
                    target_nid = str(node_id) if node_id else (str(details_node) if details_node else "")
                    if target_nid:
                        nd = self._engine_find_node(target_nid)
                        if nd is not None:
                            try:
                                nd.end_runtime_activation()
                            except Exception:
                                pass
                            try:
                                nd.update()
                            except Exception:
                                pass
                except Exception:
                    pass
        except Exception:
            pass


        try:
            if kind == 'edge_traversed' and isinstance(details, dict):
                self._engine_handle_edge_traversal(details)
        except Exception:
            pass

        if kind == 'state':
            if state in running_states:

                try:
                    if state == getattr(SessionStateCls, 'STARTING', 'STARTING'):
                        from mainapp.zujian.sound_effects import play_cue
                        if getattr(self, '_suppress_hk_start', False):
                            self._suppress_hk_start = False
                        else:
                            play_cue('hk_start')
                except Exception:
                    pass
                if script_name:
                    try:
                        self._engine_set_tree_mark(script_name, '*', QColor(220, 60, 60))
                    except Exception:
                        pass
                if script_name and str(self.active_script or "").strip() == script_name:
                    try:
                        self.editing_label.setText(L('ui_running_fmt').format(name=script_name))
                    except Exception:
                        pass

                if script_name:
                    try:
                        self._engine_apply_running_visual(script_name, start_flow=True)
                    except Exception:
                        pass
            elif state == armed_state:
                if script_name and str(self.active_script or "").strip() == script_name:
                    try:
                        self.editing_label.setText(L('ui_wait_hotkey_fmt').format(name=script_name))
                    except Exception:
                        pass
                if script_name:
                    try:
                        self._engine_set_tree_mark(script_name, '*', QColor(220, 130, 60))
                    except Exception:
                        pass


                if script_name:
                    try:
                        self._engine_apply_running_visual(script_name, start_flow=False)
                    except Exception:
                        pass
            elif state in terminal_states:

                try:
                    from mainapp.zujian.sound_effects import play_cue
                    if getattr(self, '_suppress_hk_stop', False):
                        self._suppress_hk_stop = False
                    else:
                        play_cue('hk_stop')
                except Exception:
                    pass
                if script_name:
                    try:
                        self._engine_clear_tree_mark(script_name)
                    except Exception:
                        pass

                if script_name:
                    try:
                        self._engine_clear_running_visual(script_name)
                    except Exception:
                        pass

                try:
                    from mainapp.zujian import app_settings
                    if bool(app_settings.load_settings().get('运行结束提示', True)):
                        st = str(state or "")
                        if st.endswith('FAILED'):
                            self.show_toast(L('ui_run_failed_fmt').format(name=script_name), duration=3000)
                        elif st.endswith('STOPPED'):
                            self.show_toast(L('ui_stopped_fmt').format(name=script_name), duration=2000)
                        elif st.endswith('COMPLETED'):
                            self.show_toast(L('ui_run_done_fmt').format(name=script_name), duration=2000)
                except Exception:
                    pass



                try:
                    if script_name and str(self.active_script or "").strip() == script_name:
                        self._clear_run_selection()
                except Exception:
                    pass
                if script_name and str(self.active_script or "").strip() == script_name:
                    try:
                        self._refresh_status_text()
                    except Exception:
                        pass
                if state == getattr(SessionStateCls, 'FAILED', 'FAILED'):
                    try:
                        if hasattr(self, 'status') and self.status is not None:
                            self.status.showMessage(L('ui_script_failed_fmt').format(name=script_name, message=message), 5000)
                    except Exception:
                        pass
                elif state == getattr(SessionStateCls, 'COMPLETED', 'COMPLETED'):
                    try:
                        if hasattr(self, 'status') and self.status is not None:
                            self.status.showMessage(L('ui_script_done_fmt').format(name=script_name), 3000)
                    except Exception:
                        pass
                elif state == getattr(SessionStateCls, 'STOPPED', 'STOPPED'):
                    try:
                        if hasattr(self, 'status') and self.status is not None:
                            self.status.showMessage(L('ui_script_stopped_fmt').format(name=script_name), 3000)
                    except Exception:
                        pass

                    try:
                        det = details if isinstance(details, dict) else {}
                        if str(det.get('blocked', "") or "") == 'unsaved_changes':
                            QMessageBox.warning(
                                self,
                                L('ui_unsaved_title'),
                                L('ui_unsaved_hotkey_msg').format(name=script_name),
                            )
                    except Exception:
                        pass
        elif kind == 'error':
            try:
                if hasattr(self, 'status') and self.status is not None:
                    self.status.showMessage(L('ui_engine_error_fmt').format(message=message), 5000)
            except Exception:
                pass
            if state == getattr(SessionStateCls, 'FAILED', 'FAILED'):
                try:

                    _err_key = _runtime_error_dedup_key(event, script_name, message)
                    shown = bool(getattr(self, '_engine_last_error_shown', None) == _err_key)
                except Exception:
                    _err_key = None
                    shown = False
                if not shown:
                    try:
                        self._engine_last_error_shown = _err_key
                    except Exception:
                        pass
                    try:

                        runtime_text = _x559c(event, getattr(self, 'scene', None))
                        QMessageBox.critical(self, L('ui_exec_fail_title'), runtime_text)
                    except Exception:
                        try:
                            QMessageBox.critical(self, L('ui_exec_fail_title'), message or L('ui_exec_fail_title'))
                        except Exception:
                            pass
        elif kind == 'info':
            if message:
                try:
                    self.view.show_toast(message)
                except Exception:
                    pass
                try:
                    self.status.showMessage(message, 3000)
                except Exception:
                    pass

    def _show_compile_errors(self, exc) -> None:
        
        lines = []
        flash_node = None
        warn_count = 0
        try:
            for issue in getattr(exc, 'issues', []) or []:
                try:
                    sev = str(getattr(issue, 'severity', "") or "")
                    if sev and sev != 'error':
                        warn_count += 1
                        continue
                    text = _x4736(issue, getattr(self, 'scene', None))
                    if lines:
                        lines.append("")
                    lines.append(text)
                    nid = getattr(issue, 'node_id', None)
                    if flash_node is None and nid:
                        flash_node = str(nid)
                except Exception:
                    lines.append(str(issue))
        except Exception:
            pass
        if warn_count and lines:
            lines.append("")
            lines.append(f"（另有 {warn_count} 条提示可忽略，不影响运行）")
        text = '\n'.join(lines) if lines else str(exc)
        try:
            QMessageBox.warning(self, L('ui_cannot_run'), text)
        except Exception:
            pass
        try:
            if flash_node is not None:
                self._engine_flash_node(flash_node, 1500)
        except Exception:
            pass

    def _run_precheck_gate(self, active_str: str) -> bool:
        '开跑前的预检查闸门。True = 放行, False = 已拦住(该弹的窗都弹过了)。\n\n        绑定窗口没打开**不再拦住启动**：自动上号这类工作流第一步跑的是桌面 /\n        加速器 / 登录器，游戏窗口要到登录成功之后才出现 —— 拦在启动处等于整条\n        工作流都跑不了。真正要用那个窗口的卡片，执行到它的时候由引擎停下并报明\n        是哪张卡片、哪个窗口（script_engine.services.base.ensure_bound_window），\n        前面已经跑完的步骤照常生效。\n\n        驱动没就绪（HID / 罗技 / 虚拟驱动）仍然拦住：那是整条链路的前提。\n        绑定窗口没开只给一句**非阻塞**提示（状态栏 + 浮层），不打扰操作。\n        '
        try:
            from mainapp.zujian import run_prechecks
            problems = run_prechecks.collect_all_problems(
                self.scene.serialize(workflow_name=active_str))
            blocking, pending = run_prechecks.split_problems(problems)
            if blocking:
                from mainapp.zujian.lang_table import get_text as _gt
                lang = str(getattr(self, '_ui_lang_code', 'zh_CN') or 'zh_CN')
                title = _gt(lang, 'ui_blocked_run')
                body = run_prechecks.format_problems(blocking, lang)
                QMessageBox.warning(self, title or L('ui_cannot_run'), body)
                return False
            if pending:
                from mainapp.zujian.lang_table import get_text as _gt2
                lang2 = str(getattr(self, '_ui_lang_code', 'zh_CN') or 'zh_CN')
                note = run_prechecks.format_window_pending(pending, lang2)
                if note:
                    try:
                        self.status.showMessage(note, 8000)
                    except Exception:
                        pass
                    try:
                        self.view.show_toast(note, 6000)
                    except Exception:
                        pass
        except Exception:
            pass
        return True

    def on_run_script(self):
        manager = getattr(self, '_engine_manager', None)
        if manager is None:
            return
        active = getattr(self, 'active_script', None)
        active_str = str(active or "").strip() if active else ""
        if not active_str:
            try:
                QMessageBox.warning(self, L('msg_tip'), L('ui_select_script_first'))
            except Exception:
                pass
            return

        try:
            if bool(manager.is_active(active_str)):
                return
        except Exception:
            pass

        try:
            from mainapp.zujian.sound_effects import play_cue
            play_cue('btn_start')
        except Exception:
            pass



        try:
            self._suppress_hk_start = True
        except Exception:
            pass




        try:
            if not self._workflow_matches_saved(active_str):
                auto_save = True
                try:
                    from mainapp.zujian import app_settings
                    auto_save = bool(app_settings.load_settings().get('运行前自动保存', True))
                except Exception:
                    auto_save = True
                if auto_save:
                    try:
                        self._do_save(active_str)
                    except Exception:
                        pass
                    if not self._workflow_matches_saved(active_str):
                        try:
                            QMessageBox.warning(self, L('ui_unsaved_title'), L('ui_autosave_fail'))
                        except Exception:
                            pass
                        return
                else:
                    box = QMessageBox(self)
                    box.setWindowTitle(L('ui_unsaved_title'))
                    box.setText(L('ui_unsaved_ask').format(name=active_str))
                    box.setIcon(QMessageBox.Question)
                    save_btn = box.addButton(L('ui_save_and_run'), QMessageBox.AcceptRole)
                    cancel_btn = box.addButton(L('btn_cancel'), QMessageBox.RejectRole)
                    box.setDefaultButton(save_btn)
                    box.exec()
                    if box.clickedButton() != save_btn:
                        return
                    try:
                        self._do_save(active_str)
                    except Exception:
                        pass
                    if not self._workflow_matches_saved(active_str):

                        try:
                            QMessageBox.warning(self, L('ui_unsaved_title'), L('ui_save_fail_run'))
                        except Exception:
                            pass
                        return
        except Exception:
            pass


        if not self._run_precheck_gate(active_str):
            return



        try:
            from mainapp.zujian import run_prechecks as _rp2
            elev = _rp2.collect_elevation_problems(
                self.scene.serialize(workflow_name=active_str))
            if elev:
                from mainapp.zujian.lang_table import get_text as _gt
                lang = str(getattr(self, '_ui_lang_code', 'zh_CN') or 'zh_CN')
                title = _gt(lang, 'ui_block_elev_title') or '权限提示'
                body = _rp2.format_elevation_problems(elev, lang)
                box = QMessageBox(self)
                box.setWindowTitle(title)
                box.setText(body)
                box.setIcon(QMessageBox.Warning)
                relaunch_btn = box.addButton(
                    _gt(lang, 'ui_elev_relaunch') or '以管理员身份重新启动',
                    QMessageBox.AcceptRole)
                cont_btn = box.addButton(
                    _gt(lang, 'ui_elev_continue') or '仍然继续运行',
                    QMessageBox.RejectRole)
                box.setDefaultButton(relaunch_btn)
                box.exec()
                if box.clickedButton() == relaunch_btn:
                    try:
                        _rp2.relaunch_as_admin()
                    except Exception:
                        pass
                    return
        except Exception:
            pass





        try:
            self._engine_lock_canvas(True)
        except Exception:
            pass






        try:
            from mainapp.ui import NodeItem as _RunNI
        except Exception:
            _RunNI = None
        try:
            sc = self.scene
            if sc is not None and _RunNI is not None:
                for it in sc.items():
                    try:
                        if isinstance(it, _RunNI):
                            it.setSelected(True)
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            v = getattr(self, 'view', None)
            if v is not None:
                nm = getattr(v, '_node_model', None)
                em = getattr(v, '_edge_model', None)
                gm = getattr(v, '_group_model', None)
                if nm is not None and hasattr(nm, 'touch_selections'):
                    nm.touch_selections()
                if em is not None and hasattr(em, 'touch_selections'):
                    em.touch_selections()
                if gm is not None and hasattr(gm, 'touch_selections'):
                    gm.touch_selections()
        except Exception:
            pass
        try:
            snapshot = self.scene.serialize(workflow_name=active_str)
        except Exception as exc:
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            try:
                QMessageBox.critical(self, L('ui_error'), L('ui_serialize_fail').format(e=exc))
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return



        try:
            for _n in (snapshot.get('nodes') or []):
                if isinstance(_n, dict) and str(_n.get('type', _n.get('node_type', "")) or "") == '启停':
                    _ctrl = str((_n.get('params') or {}).get('启停控制', '热键控制') or '热键控制')
                    if _ctrl == '热键控制':
                        self._suppress_hk_start = False
                    break
        except Exception:
            pass
        try:
            script_dir = self._script_dir(active_str)
        except Exception:
            script_dir = ""



        try:
            from mainapp.script_engine.compiler import compile_workflow
            compile_workflow(snapshot, active_str, script_dir)
        except self._engine_graph_compile_error_cls as exc:
            self._show_compile_errors(exc)
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return
        except Exception as exc:
            try:
                QMessageBox.critical(self, L('ui_cannot_run'), L('ui_precheck_fail').format(e=exc))
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return

        preload_dialog = QProgressDialog(L('ui_loading_resources'), L('btn_cancel'), 0, 100, self)
        preload_dialog.setWindowTitle(L('ui_loading_script'))
        preload_dialog.setAutoClose(False)
        preload_dialog.setAutoReset(False)
        preload_dialog.setMinimumDuration(0)
        preload_dialog.show()
        QApplication.processEvents()
        def _preload_progress(done, total):
            try:
                value = int(done) if total else 100
            except Exception:
                value = 100


            preload_dialog.setValue(max(0, min(100, int(value))))
            try:
                if int(value) < 50:
                    label = L('ui_loading_resources_fmt').format(value=value)
                elif int(value) < 100:
                    label = L('ui_extracting_fingerprints_fmt').format(value=value)
                else:
                    label = L('ui_finishing_start')
            except Exception:
                label = L('ui_loading_resources')
            preload_dialog.setLabelText(label)
            QApplication.processEvents()
        try:
            session = manager.run_script(snapshot, active_str, script_dir, _preload_progress)
            preload_dialog.close()
            if session is None:

                try:
                    self._suppress_hk_start = False
                except Exception:
                    pass
                try:
                    self.view.show_toast(L('ui_armed_hotkey'))
                except Exception:
                    pass
                try:
                    self.status.showMessage(self._ui_text('status_wait_hotkey'), 2000)
                except Exception:
                    pass
                return
        except self._engine_graph_compile_error_cls as exc:

            preload_dialog.close()
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            self._show_compile_errors(exc)
            return
        except RuntimeError as exc:
            try:
                preload_dialog.close()
            except Exception:
                pass
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            try:

                text = L('ui_start_script_fail_fmt').format(e=exc)
                QMessageBox.critical(self, L('ui_run_failed_title'), text)
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return
        except Exception as exc:
            try:
                preload_dialog.close()
            except Exception:
                pass
            try:
                self._suppress_hk_start = False
            except Exception:
                pass
            try:
                text = L('ui_start_script_fail_fmt').format(e=exc)
                QMessageBox.critical(self, L('ui_run_failed_title'), text)
            except Exception:
                pass
            try:
                self._engine_lock_canvas(False)
            except Exception:
                pass
            return
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def on_stop_script(self):
        manager = getattr(self, '_engine_manager', None)
        if manager is None:
            return
        active = getattr(self, 'active_script', None)
        active_str = str(active or "").strip() if active else ""
        if not active_str:
            return

        try:
            from mainapp.zujian.sound_effects import play_cue
            play_cue('btn_stop')
        except Exception:
            pass
        try:
            is_active = bool(manager.is_active(active_str))
        except Exception:
            is_active = False
        if is_active:


            try:
                self._suppress_hk_stop = True
            except Exception:
                pass
            try:
                manager.stop_script(active_str)
            except Exception:
                try:
                    self._suppress_hk_stop = False
                except Exception:
                    pass
        else:
            try:
                if hasattr(self, 'status') and self.status is not None:
                    self.status.showMessage(L('ui_not_running'), 2000)
            except Exception:
                pass
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def shutdown_engine(self):
        try:
            self.shutdown_run_manager()
        except Exception:
            pass
        manager = getattr(self, '_engine_manager', None)
        if manager is not None:
            try:
                manager.shutdown_all(timeout=2.0)
            except Exception:
                pass
        bridge = getattr(self, '_engine_bridge', None)
        if bridge is not None:
            try:
                bridge.detach()
            except Exception:
                pass

        try:
            self._release_master_hotkeys()
        except Exception:
            pass

    def _refresh_window_binding_status(self):
        
        txt = self._ui_text('status_window_bound')
        try:
            from mainapp.zujian.window_target_store import load_window_bindings
            count = len(load_window_bindings())
            if count > 0:
                txt = self._ui_text('status_window_bound_count').format(count=count)
        except Exception:
            pass
        try:
            self._binding_status_txt = txt
        except Exception:
            pass
        try:
            if hasattr(self, 'view') and self.view is not None and hasattr(self.view, 'ov_win') and self.view.ov_win is not None:
                self.view.ov_win.setText(txt)
        except Exception:
            pass
        try:
            self._refresh_status_text()
        except Exception:
            pass

    def _pick_unique_script_name(self, base: str) -> str:
        base = str(base or "").strip() or '工作流'
        existing = self._disk_script_names() | self._tree_script_names()
        if base not in existing:
            return base
        k = 2
        while True:
            cand = f"{base}{k}"
            if cand not in existing:
                return cand
            k += 1

    def showEvent(self, event):
        super().showEvent(event)




        try:
            if not getattr(self, '_huodong_checked', False):
                self._huodong_checked = True
                from diaoyong.huodong import check_huodong
                check_huodong(self)
        except Exception:
            pass



        try:
            QTimer.singleShot(50, self._refresh_driver_status_indicator)
        except Exception:
            pass


        try:
            if not hasattr(self, '_driver_indicator_timer') or self._driver_indicator_timer is None:
                t = QTimer(self)
                t.setInterval(1000)
                t.timeout.connect(self._refresh_driver_status_indicator)
                t.start()
                self._driver_indicator_timer = t
        except Exception:
            pass

    def _on_hardware_redetect_requested(self):
        




        try:
            from PySide6.QtCore import QObject, Signal
            from mainapp.zujian.hardware_detect import get_hardware_info

            class _DetectWorker(QObject):
                finished = Signal(object)

                def __init__(self, force: bool):
                    super().__init__()
                    self._force = force

                def run(self):
                    try:
                        info = get_hardware_info(force_redetect=self._force)
                    except Exception:
                        info = None
                    self.finished.emit(info)

            self._hw_detect_worker = _DetectWorker(force=True)
            self._hw_detect_worker.finished.connect(self._on_hardware_detect_done)
            if self.hardware_status is not None:
                self.hardware_status.set_info(None)
            import threading
            threading.Thread(
                target=self._hw_detect_worker.run,
                name='HardwareDetectRedo',
                daemon=True,
            ).start()
        except Exception:
            pass

    def _on_hardware_detect_done(self, info):
        
        try:
            if self.hardware_status is not None:
                self.hardware_status.set_info(info)
        except Exception:
            pass

    def _init_dd_driver_silent(self):
        try:
            from mainapp.worker.shibiecesi.keyboard_test import ensure_dd_initialized
        except Exception:
            ensure_dd_initialized = None
        try:
            if callable(ensure_dd_initialized):
                ensure_dd_initialized()
        except Exception:
            pass

    def _init_logi_driver_silent(self):
        try:
            from mainapp.worker.shibiecesi.keyboard_test import ensure_logi_initialized
        except Exception:
            ensure_logi_initialized = None
        try:
            if callable(ensure_logi_initialized):
                ensure_logi_initialized()
        except Exception:
            pass

    def _init_logi_and_ensure_top(self):
        self._init_logi_driver_silent()
        self.raise_()
        self.activateWindow()

    def on_initialize_hardware_drivers(self):
        














        try:
            from mainapp.worker.shibiecesi.driver_init import get_driver_statuses
            st = get_driver_statuses()
            summary = (st or {}).get('summary') or {}
        except Exception:
            st = None
            summary = {}

        all_ok = bool(summary.get('all_ok'))
        any_ok = bool(summary.get('any_ok'))

        if all_ok:

            try:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.information(
                    self,
                    L('msg_tip'),
                    L('ui_drivers_all_ok_msg'),
                )
            except Exception:
                try:
                    self.status.showMessage(L('ui_drivers_ready'), 3000)
                except Exception:
                    pass
            return


        try:

            if hasattr(self, 'act_init_drivers') and self.act_init_drivers is not None:
                self.act_init_drivers.setEnabled(False)
        except Exception:
            pass
        try:
            if any_ok:
                self.status.showMessage(L('ui_checking_drivers'), 0)
            else:
                self.status.showMessage(L('ui_reinit_drivers'), 0)
        except Exception:
            pass

        import threading
        done_flag = {'done': False, 'exc': None, 'tried': []}

        def _worker():
            try:
                from mainapp.worker.shibiecesi.driver_init import initialize_failed_drivers_only
                res = initialize_failed_drivers_only()
                try:
                    done_flag['tried'] = list((res or {}).get('tried') or [])
                except Exception:
                    pass
            except Exception as e:
                done_flag['exc'] = e
            finally:
                done_flag['done'] = True

        t = threading.Thread(target=_worker, daemon=True)
        t.start()


        if not hasattr(self, '_init_drivers_watchdog') or self._init_drivers_watchdog is None:
            self._init_drivers_watchdog = None
        try:
            if self._init_drivers_watchdog is not None:
                self._init_drivers_watchdog.stop()
                self._init_drivers_watchdog = None
        except Exception:
            pass

        from PySide6.QtCore import QTimer
        watchdog = QTimer(self)
        ticks = {'n': 0}

        def _tick():
            try:
                ticks['n'] += 1
                if done_flag['done']:
                    try:
                        self._refresh_driver_status_indicator()
                    except Exception:
                        pass
                    try:
                        tried = done_flag.get('tried') or []
                        if done_flag.get('exc') is not None:
                            msg = '硬件驱动初始化异常: ' + repr(done_flag['exc'])
                        elif tried:
                            msg = '已重新初始化: ' + ' / '.join(tried)
                        else:
                            msg = '硬件驱动初始化完成'
                        self.status.showMessage(msg, 3000)
                    except Exception:
                        pass
                    try:
                        if hasattr(self, 'act_init_drivers') and self.act_init_drivers is not None:
                            self.act_init_drivers.setEnabled(True)
                    except Exception:
                        pass
                    try:
                        watchdog.stop()
                    except Exception:
                        pass
                    self._init_drivers_watchdog = None
                    return

                if ticks['n'] >= 24:
                    try:
                        self.status.showMessage(L('ui_driver_init_timeout'), 5000)
                    except Exception:
                        pass
                    try:
                        if hasattr(self, 'act_init_drivers') and self.act_init_drivers is not None:
                            self.act_init_drivers.setEnabled(True)
                    except Exception:
                        pass
                    try:
                        watchdog.stop()
                    except Exception:
                        pass
                    self._init_drivers_watchdog = None
            except Exception:
                pass

        watchdog.timeout.connect(_tick)
        watchdog.start(250)
        self._init_drivers_watchdog = watchdog

    def _refresh_driver_status_indicator(self):
        




        try:
            ind = getattr(self, '_driver_indicator', None)
            if ind is not None:
                ind.refresh()
        except Exception:
            pass

    def build_toolbar(self):
        tb = QToolBar()
        self.toolbar = tb
        self._ui_lang_code = 'zh_CN'
        try:
            tb.setIconSize(QSize(20, 20))
            tb.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        except Exception:
            pass
        self.act_new = QAction(self._ui_text('new'), self)
        # 保留这个 QAction 只为兼容别处按属性名找它的代码; 它**不进工具栏、不连信号**,
        # 界面上看不到也点不到(「打开」按钮已按现场要求撤掉)。
        self.act_open = QAction(self._ui_text('open'), self)
        self.act_save = QAction(self._ui_text('save'), self)
        self.act_save_as = QAction(self._ui_text('save_as'), self)
        self.act_dark = QAction(self._ui_text('mode_light'), self)
        self.act_dark.setCheckable(True)
        self.act_dark.setChecked(False)
        self.act_grid = QAction(self._ui_text('grid'), self)
        self.act_grid.setCheckable(True)
        self.act_grid.setChecked(False)

        self.act_align_left = QAction(self._ui_text('align_left'), self)
        self.act_align_right = QAction(self._ui_text('align_right'), self)
        self.act_align_vcenter = QAction(self._ui_text('align_vcenter'), self)
        self.act_align_top = QAction(self._ui_text('align_top'), self)
        self.act_align_bottom = QAction(self._ui_text('align_bottom'), self)
        self.act_align_hcenter = QAction(self._ui_text('align_hcenter'), self)
        self.act_arrange_h = QAction(self._ui_text('arrange_h'), self)
        self.act_arrange_v = QAction(self._ui_text('arrange_v'), self)
        self.act_sort_menu = QAction(self._ui_text('sort'), self)
        self.act_language_menu = QAction(self._ui_text('language'), self)
        self.act_settings = QAction(self._ui_text('btn_settings'), self)
        self.act_settings.setToolTip(self._ui_text('btn_settings'))
        # 「运行管理」: 一块常驻桌面的运行状态面板 (总控所有脚本 + 逐个显示状态)。
        # 参数与绘制都在 mainapp.zujian.run_manager, 这里只挂一个按钮。
        self.act_run_manager = QAction(self._ui_text("btn_run_manager"), self)
        self.act_run_manager.setToolTip(self._ui_text("btn_run_manager_tip"))
        self.act_dd_driver_menu = QAction(self._ui_text('dd_driver'), self)
        self.act_install_driver_menu = QAction(self._ui_text('install_driver'), self)
        self.act_uninstall_driver_menu = QAction(self._ui_text('uninstall_driver'), self)
        self.act_install_ic_menu = QAction(L('ui_install_vdriver'), self)
        self.act_uninstall_ic_menu = QAction(L('ui_uninstall_vdriver'), self)
        self.act_init_drivers = QAction(self._ui_text('init_drivers'), self)
        self.act_init_drivers.setIcon(QIcon())
        self.act_init_drivers.setToolTip(self._ui_text('init_drivers_tooltip'))

        self.act_edge_straight = QAction(self._ui_text('edge_straight'), self)
        self.act_edge_straight.setCheckable(True)
        self.act_edge_straight.setChecked(False)


        self.act_sound = QAction(self._ui_text('sound'), self)
        self.act_sound.setCheckable(True)
        self.act_sound.setChecked(False)
        self.act_sound.setToolTip(self._ui_text('sound_tip'))



        self.act_hotkeys = QAction(self._ui_text('hotkeys'), self)
        self.act_hotkeys.setCheckable(True)
        self.act_hotkeys.setChecked(True)
        self.act_hotkeys.setToolTip(self._ui_text('hotkeys_tip'))

        self._toolbar_buttons = {}
        def add_btn(act: QAction):
            b = ToolbarOffsetToolButton()
            b.setDefaultAction(act)
            try:
                b.setIconSize(tb.iconSize())
            except Exception:
                pass
            try:
                b.setAutoRaise(True)
            except Exception:
                pass
            try:
                b.setFocusPolicy(Qt.NoFocus)
            except Exception:
                pass
            tb.addWidget(b)
            self._toolbar_buttons[act] = b
            return b

        def add_spacer() -> QWidget:
            '工具栏上的弹簧 —— 占满剩余空间, 用来把中间的控件顶到正中间。\n\n            (放一个 = 后面的东西全贴右边; 左右各放一个 = 中间那个真的居中。)\n            '
            sp = QWidget(tb)
            try:
                sp.setObjectName('ToolbarSpacer')
            except Exception:
                pass
            try:
                sp.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            except Exception:
                pass
            try:
                sp.setAutoFillBackground(False)
            except Exception:
                pass
            try:
                sp.setAttribute(Qt.WA_StyledBackground, True)
            except Exception:
                pass
            try:
                sp.setStyleSheet('background: transparent;')
            except Exception:
                pass
            tb.addWidget(sp)
            return sp

        # 「打开」按钮已按现场要求撤掉: AF自动化工作流目录里的脚本变化由文件监视 +
        # 定时兜底自动刷新列表, 脚本一律从列表里点开, 不再需要"去别的目录挑一个 .af"。
        for act in (self.act_new, self.act_save, self.act_save_as):
            add_btn(act)
        tb.addSeparator()
        for act in (self.act_dark, self.act_grid, self.act_sound, self.act_hotkeys):
            add_btn(act)
        tb.addSeparator()
        dd_driver_btn = add_btn(self.act_dd_driver_menu)
        try:
            dd_menu = QMenu(tb)
            dd_menu.addAction(self.act_install_driver_menu)
            dd_menu.addAction(self.act_uninstall_driver_menu)
            dd_menu.addSeparator()
            dd_menu.addAction(self.act_install_ic_menu)
            dd_menu.addAction(self.act_uninstall_ic_menu)
            dd_menu.addSeparator()
            dd_menu.addAction(self.act_init_drivers)
            dd_driver_btn.clicked.connect(lambda: dd_menu.exec(dd_driver_btn.mapToGlobal(QPoint(0, dd_driver_btn.height()))))
        except Exception:
            pass
        sort_btn = add_btn(self.act_sort_menu)
        try:
            sort_menu = QMenu(tb)
            sort_menu.addAction(self.act_align_left)
            sort_menu.addAction(self.act_align_right)
            sort_menu.addAction(self.act_align_top)
            sort_menu.addAction(self.act_align_bottom)
            sort_menu.addAction(self.act_align_hcenter)
            sort_menu.addAction(self.act_align_vcenter)
            sort_menu.addAction(self.act_arrange_h)
            sort_menu.addAction(self.act_arrange_v)
            sort_btn.clicked.connect(lambda: sort_menu.exec(sort_btn.mapToGlobal(QPoint(0, sort_btn.height()))))
        except Exception:
            pass
        tb.addSeparator()
        for act in (self.act_edge_straight,):
            add_btn(act)
        self.zoom_label = ZoomEdit()
        tb.addWidget(self.zoom_label)

        # 「运行管理」**紧贴**缩放比例输入框, 中间不留间隔 (现场要求)。
        add_btn(self.act_run_manager)

        # ── 卡片检索 (ID / 名称) ─────────────────────────────────────────
        # 输入卡片ID (卡片右上角那串, 如 ET88) 或卡片名 -> 定位到它并选中;
        # 同名的有多张时: 先跳第一张, 再按回车跳下一张 (到底回头)。
        # 匹配与排序是纯逻辑, 见 mainapp/zujian/card_search.py。
        self.card_search_edit = QLineEdit(tb)
        try:
            self.card_search_edit.setPlaceholderText(self._ui_text("toolbar_search_ph"))
            self.card_search_edit.setToolTip(self._ui_text("toolbar_search_tip"))
            self.card_search_edit.setClearButtonEnabled(True)
            self.card_search_edit.setFixedHeight(28)
            self.card_search_edit.setFixedWidth(180)
            self.card_search_edit.setStyleSheet(
                "QLineEdit { background: rgba(128,128,128,28);"
                " border: 1px solid rgba(128,128,128,110); border-radius: 5px;"
                " padding: 1px 6px; }")
            # 边打字边定位 (含粘贴 / 点小叉清空): 一有命中就跳到第一张。
            self.card_search_edit.textChanged.connect(self.on_card_search_changed)
            # 回车: 同一份查询接着跳下一张。
            self.card_search_edit.returnPressed.connect(self.on_card_search_next)
        except Exception:
            pass
        # 检索框要停在「运行管理」和「语言」**正中间**: 左右各放一个弹簧,
        # 两边分到一样多的剩余空间。只放左边那一个的话, 检索框会被一路挤到
        # 右边贴着「语言」(现场截图就是那样)。
        add_spacer()
        tb.addWidget(self.card_search_edit)
        add_spacer()
        lang_btn = add_btn(self.act_language_menu)
        try:
            lang_menu = QMenu(tb)
            self._lang_actions = {}
            for code, label in (('zh_CN', '简体中文'), ('zh_TW', '繁體中文'),
                                ('ko', '한국어'), ('en', 'English')):
                act = QAction(label, tb)
                act.setCheckable(True)
                act.setChecked(str(getattr(self, '_ui_lang_code', 'zh_CN')) == code)
                act.triggered.connect(lambda checked=False, c=code: self.set_language(c))
                lang_menu.addAction(act)
                self._lang_actions[code] = act
            lang_btn.clicked.connect(lambda: lang_menu.exec(lang_btn.mapToGlobal(QPoint(0, lang_btn.height()))))
        except Exception:
            pass
        add_btn(self.act_settings)
        try:
            self.view._on_scale_changed = self.on_view_scale_changed
            self.on_view_scale_changed(self.view._current_view_scale())
        except Exception:
            pass
        self.addToolBar(tb)
        self.act_new.triggered.connect(self.on_new)
        self.act_save.triggered.connect(self.on_save)
        self.act_save_as.triggered.connect(self.on_save_as)
        self.act_dark.toggled.connect(self.on_toggle_theme)
        self.act_grid.toggled.connect(self.on_toggle_grid)
        self.act_sound.toggled.connect(self.on_toggle_sound)
        self.act_hotkeys.toggled.connect(self.on_toggle_hotkeys)
        self.act_align_left.triggered.connect(self.on_align_left)
        self.act_align_right.triggered.connect(self.on_align_right)
        self.act_align_vcenter.triggered.connect(self.on_align_vcenter)
        self.act_align_top.triggered.connect(self.on_align_top)
        self.act_align_bottom.triggered.connect(self.on_align_bottom)
        self.act_align_hcenter.triggered.connect(self.on_align_hcenter)
        self.act_arrange_h.triggered.connect(self.on_arrange_h)
        self.act_arrange_v.triggered.connect(self.on_arrange_v)
        self.act_edge_straight.toggled.connect(self.on_toggle_edge_straight)
        self.act_settings.triggered.connect(self.on_software_settings)
        self.act_run_manager.triggered.connect(self.on_run_manager)
        self.act_install_driver_menu.triggered.connect(self.on_install_dd_driver)
        self.act_uninstall_driver_menu.triggered.connect(self.on_uninstall_dd_driver)
        self.act_install_ic_menu.triggered.connect(self.on_install_interception_driver)
        self.act_uninstall_ic_menu.triggered.connect(self.on_uninstall_interception_driver)
        self.act_init_drivers.triggered.connect(self.on_initialize_hardware_drivers)
        self.apply_icons()
        self._sync_toolbar_button_widths()

    def apply_icons(self):
        t = current_theme()
        try:
            theme_name = getattr(t, 'name', 'light')
            toolbar_bg = QColor('#303030') if theme_name == 'dark' else QColor('#e3e7ee')
            toolbar_fg = QColor('#dddddd') if theme_name == 'dark' else QColor('#232629')
            mapping = {
                'act_new': 'tb_new',
                'act_open': 'tb_open',
                'act_save': 'tb_save',
                'act_save_as': 'tb_save_as',
                'act_sort_menu': 'tb_sort',
                  'act_arrange_h': 'tb_arrange_h',
                  'act_arrange_v': 'tb_arrange_v',
                'act_language_menu': 'tb_language',
                'act_settings': 'control_settings',
                "act_run_manager": "tb_run_manager",
                'act_align_left': 'tb_align_left',
                'act_align_right': 'tb_align_right',
                'act_align_vcenter': 'tb_align_vcenter',
                'act_align_top': 'tb_align_top',
                'act_align_bottom': 'tb_align_bottom',
                'act_align_hcenter': 'tb_align_hcenter',
                'act_edge_straight': 'tb_edge_straight',
                'act_dd_driver_menu': 'tb_driver',
            }
            for attr, key in mapping.items():
                act = getattr(self, attr, None)
                if act is None:
                    continue
                act.setIcon(_x368a(key, toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, 'act_grid'):
                key = 'tb_grid'
                self.act_grid.setIcon(_x368a(key, toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, 'act_dark'):
                key = 'tb_theme_moon' if theme_name == 'dark' else 'tb_theme_sun'
                self.act_dark.setIcon(_x368a(key, toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, 'act_sound'):
                try:
                    on = bool(self.act_sound.isChecked())
                except Exception:
                    on = False
                self.act_sound.setIcon(_x368a(
                    'tb_sound' if on else 'tb_sound_off',
                    toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, 'act_hotkeys'):
                try:
                    on = bool(self.act_hotkeys.isChecked())
                except Exception:
                    on = True
                self.act_hotkeys.setIcon(_x368a(
                    'tb_hotkey' if on else 'tb_hotkey_off',
                    toolbar_fg, toolbar_bg, toolbar_fg))
            if hasattr(self, 'comp_library') and hasattr(self.comp_library, 'apply_icons'):
                self.comp_library.apply_icons()
            if hasattr(self, 'middle_controls') and hasattr(self.middle_controls, 'apply_icons'):
                self.middle_controls.apply_icons()
        except Exception:
            pass

    def _ui_text(self, key: str):
        
        try:
            from mainapp.zujian.lang_table import get_text
            lang = str(getattr(self, '_ui_lang_code', 'zh_CN') or 'zh_CN')
            return get_text(lang, key)
        except Exception:
            return str(key or "")

    def set_language(self, code: str):
        



        code = str(code or 'zh_CN')
        if code not in ('zh_CN', 'zh_TW', 'ko', 'en'):
            code = 'zh_CN'
        self._ui_lang_code = code
        try:
            for c, act in getattr(self, '_lang_actions', {}).items():
                try:
                    act.setChecked(c == code)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            from mainapp.zujian import lang_table

            lang_table.set_lang(code)
        except Exception:
            pass
        self._refresh_ui_texts()
        # 运行管理那块是**独立的两块窗口** (桌面上的常驻面板 + 可能开着的设置窗口),
        # 它们的文案也是查表来的, 主界面刷的时候得一起刷 —— 原来它们只在建的时候
        # 查一次表, 于是切完语言要"关掉运行管理再打开"才变。
        self._run_manager_retranslate()

    def _refresh_ui_texts(self):
        
        try:
            pairs = (
                (self.act_new, 'new'),
                (self.act_save, 'save'), (self.act_save_as, 'save_as'),
                (self.act_dark, 'mode_light'), (self.act_grid, 'grid'),
                (self.act_sound, 'sound'), (self.act_hotkeys, 'hotkeys'),
                (self.act_sort_menu, 'sort'), (self.act_language_menu, 'language'),
                (self.act_settings, 'btn_settings'),
                (self.act_run_manager, "btn_run_manager"),
                (self.act_dd_driver_menu, 'dd_driver'),
                (self.act_install_driver_menu, 'install_driver'),
                (self.act_uninstall_driver_menu, 'uninstall_driver'),
                (self.act_init_drivers, 'init_drivers'),
                (self.act_edge_straight, 'edge_straight'),
                (self.act_align_left, 'align_left'), (self.act_align_right, 'align_right'),
                (self.act_align_vcenter, 'align_vcenter'), (self.act_align_top, 'align_top'),
                (self.act_align_bottom, 'align_bottom'), (self.act_align_hcenter, 'align_hcenter'),
                (self.act_arrange_h, 'arrange_h'), (self.act_arrange_v, 'arrange_v'),
            )
            for act, key in pairs:
                try:
                    act.setText(self._ui_text(key))
                except Exception:
                    pass
        except Exception:
            pass

        try:
            m = self.middle_controls.buttons
            for label, key in (('窗口绑定', 'btn_window_bind'), ('定时控制', 'btn_timer_control'),
                               ('运行', 'btn_run'), ('停止', 'btn_stop'), ('打包为EXE', 'btn_pack_exe'),
                               ('YOLO训练', 'btn_yolo_train')):
                b = m.get(label)
                if b is not None:
                    b.setText(self._ui_text(key))
        except Exception:
            pass

        try:
            if str(getattr(self, 'active_script', "") or "").strip():
                self.editing_label.setText(str(self.active_script))
            else:
                self.editing_label.setText(self._ui_text('status_no_script'))
        except Exception:
            pass

        try:
            self._refresh_window_binding_status()
        except Exception:
            pass

        try:
            # 工具栏检索框的提示语也跟着语言走 (它是 QLineEdit, 不在上面那张映射表里)。
            self.card_search_edit.setPlaceholderText(self._ui_text("toolbar_search_ph"))
            self.card_search_edit.setToolTip(self._ui_text("toolbar_search_tip"))
        except Exception:
            pass

        try:
            self.comp_library.retranslate()
        except Exception:
            pass

        try:
            self.view.refresh_ui_texts()
        except Exception:
            pass

    def _sync_toolbar_button_widths(self):
        tb = getattr(self, 'toolbar', None)
        if tb is None:
            return
        try:
            fm = tb.fontMetrics()
            icon_w = int(tb.iconSize().width())
        except Exception:
            return
        try:
            for act, w in dict(getattr(self, '_toolbar_buttons', {}) or {}).items():
                if act is None or w is None:
                    continue
                text_w = int(fm.horizontalAdvance(str(act.text() or "")))
                w.setMinimumWidth(text_w + icon_w + 18)
        except Exception:
            pass

    # ── 工具栏「ID/名称搜索」 ─────────────────────────────────────────────
    # 匹配/排序/回车循环都在 mainapp.zujian.card_search 里 (纯逻辑, 可离线自检);
    # 这里只负责: 拿画布上的卡片 -> 定位 -> 选中。
    def _card_search_state(self):
        '回车循环用的状态机 (第一次用到时才建; 拿不到就退化成"每次都跳第一张")。'
        walker = getattr(self, "_card_search_walker", None)
        if walker is None:
            try:
                from mainapp.zujian.card_search import CardSearchWalker
                walker = CardSearchWalker()
            except Exception:
                walker = None
            try:
                self._card_search_walker = walker
            except Exception:
                pass
        return walker

    def _card_search_visible_items(self):
        '当前画布上的**卡片 + 编组** (没打开脚本 / 没有画布时返回空表)。\n\n        编组也要能搜: 编组有自己的 4 位编号 (画布上显示成 #XXXX) 和名字\n        (默认叫「编组」, 可以重命名), 与卡片一起参与匹配与排序。\n        '
        try:
            scene = self.view._scene
        except Exception:
            return []
        out = []
        try:
            out.extend(list(getattr(scene, 'nodes', {}).values()))
        except Exception:
            pass
        try:
            out.extend(list(getattr(scene, 'groups', {}).values()))
        except Exception:
            pass
        return [it for it in out if it is not None]

    def _card_search_toast(self, key, *args):
        try:
            text = self._ui_text(key)
            if args:
                text = str(text).format(*args)
            self.view.show_toast(text, duration=1800)
        except Exception:
            pass

    def on_card_search_changed(self, _text=""):
        '输入框内容一变: 丢掉旧进度, 直接跳到第一张命中卡片。'
        walker = self._card_search_state()
        if walker is not None:
            try:
                walker.reset()
            except Exception:
                pass
        self._card_search_jump(announce=False)

    def on_card_search_next(self):
        '回车: 同一份查询 -> 跳下一张 (到底回头); 换了查询 -> 从第一张开始。'
        self._card_search_jump(announce=True)

    def _card_search_jump(self, announce=True):
        try:
            query = str(self.card_search_edit.text() or "")
        except Exception:
            query = ""
        hits = []
        try:
            from mainapp.zujian.card_search import find_items
            hits = find_items(self._card_search_visible_items(), query)
        except Exception:
            hits = []
        if not hits:
            # 打字打一半没命中是常态, 不打扰; 敲了回车还没找到才提示一下。
            if announce and query.strip():
                self._card_search_toast("toolbar_search_none", query.strip())
            return
        walker = self._card_search_state()
        try:
            index = walker.next(query, hits) if walker is not None else 0
        except Exception:
            index = 0
        if index < 0 or index >= len(hits):
            index = 0
        self._locate_item(hits[index])

    def _locate_item(self, item):
        '把一张卡片或一个编组滚到视口中间并选中它 (等价于在画布上点它一下)。'
        view = getattr(self, 'view', None)
        if item is None or view is None:
            return
        is_group = hasattr(item, "group_id")
        try:
            if is_group:
                # 编组走 group_id (字符串)。这里**不能**借 view._select_item_or_point:
                # 它先按 int(item_id) 找卡片, 纯数字的编组编号会先撞上同号的卡片。
                scene = getattr(view, "_scene", None)
                if scene is not None:
                    scene.clearSelection()
                item.setSelected(True)
                view._node_model.touch_selections()
                view._edge_model.touch_selections()
                for row in range(len(view._group_model._ids)):
                    view._group_model._emit_data_changed(row, 'selected')
                view.update_mouse_status()
            else:
                # 与画布点击同一套: 清空选择 + 通知两个模型刷新选中态。
                view._select_item_or_point(str(int(getattr(item, 'node_id', 0) or 0)), 0.0, 0.0, 0)
        except Exception:
            try:
                scene = getattr(view, "_scene", None)
                if scene is not None:
                    scene.clearSelection()
                item.setSelected(True)
            except Exception:
                pass
        try:
            view.centerOn(item.sceneBoundingRect().center())
        except Exception:
            try:
                pos = item.pos()
                view.centerOn(pos.x(), pos.y())
            except Exception:
                pass

    def _selected_nodes(self):
        try:
            sels = self.scene.selectedItems()
        except Exception:
            sels = []
        out = []
        for it in list(sels or []):
            if isinstance(it, NodeItem):
                out.append(it)
        return out

    def _group_all_node_ids(self, group):
        '编组(含嵌套子编组)里的全部卡片 id。'
        try:
            fn = getattr(group, "_all_descendant_node_ids", None)
            ids = fn() if callable(fn) else set(getattr(group, 'child_node_ids', set()) or set())
        except Exception:
            ids = set(getattr(group, 'child_node_ids', set()) or set())
        out = set()
        for nid in ids:
            try:
                out.add(int(nid))
            except Exception:
                continue
        return out

    def _group_all_group_ids(self, group):
        '编组里嵌套的全部子编组 (不含自己)。'
        groups = getattr(self.scene, 'groups', {}) or {}
        out = []
        seen = {str(getattr(group, "group_id", ""))}
        stack = [group]
        while stack:
            cur = stack.pop()
            for cid in (getattr(cur, 'child_group_ids', set()) or set()):
                try:
                    cid = str(cid)
                except Exception:
                    continue
                if cid in seen:
                    continue
                seen.add(cid)
                g = groups.get(cid)
                if g is not None:
                    out.append(g)
                    stack.append(g)
        return out

    def _group_contains_node(self, group, node) -> bool:
        try:
            return int(getattr(node, 'node_id', 0) or 0) in self._group_all_node_ids(group)
        except Exception:
            return False

    def _group_contains_group(self, outer, inner) -> bool:
        try:
            inner_id = str(getattr(inner, "group_id", ""))
        except Exception:
            return False
        if not inner_id:
            return False
        for g in self._group_all_group_ids(outer):
            if str(getattr(g, "group_id", "")) == inner_id:
                return True
        return False

    def _selected_items(self):
        '选中的**卡片 + 编组**, 并剔除"已经被某个选中编组带着走"的成员。\n\n        拖动 / 对齐 / 排列都按这个集合算:\n          * 编组里的卡片跟着编组一起走, 不能再自己算一次位移 (否则会被移两次);\n          * 嵌套的子编组同理 (它跟着外层编组走)。\n        '
        try:
            sels = self.scene.selectedItems()
        except Exception:
            sels = []
        groups = []
        nodes = []
        for it in list(sels or []):
            if isinstance(it, GroupFrameItem):
                groups.append(it)
            elif isinstance(it, NodeItem):
                nodes.append(it)
        top_groups = []
        for g in groups:
            if any(other is not g and self._group_contains_group(other, g) for other in groups):
                continue
            top_groups.append(g)
        out = list(top_groups)
        for n in nodes:
            if any(self._group_contains_node(g, n) for g in top_groups):
                continue
            out.append(n)
        return out

    def _groups_of_node_item(self, node):
        '这张卡片直接所属的编组 (没有就空表)。'
        out = []
        try:
            nid = int(getattr(node, 'node_id', 0) or 0)
        except Exception:
            return out
        try:
            for g in list((getattr(self.scene, 'groups', {}) or {}).values()):
                if nid in (getattr(g, 'child_node_ids', set()) or set()):
                    out.append(g)
        except Exception:
            pass
        return out

    def _move_item_tree(self, item, dx: float, dy: float):
        '按 (dx, dy) 移动一张卡片或一个编组。\n\n        编组: 外框 + 里面全部卡片 + 嵌套子编组一起平移 —— 相对几何没变, 不用重算,\n        只通知外层编组重新贴合; 卡片: 只动它自己, 它所属的编组重新贴合。\n        '
        try:
            dx = float(dx)
            dy = float(dy)
        except Exception:
            return
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return
        delta = QPointF(dx, dy)
        if isinstance(item, GroupFrameItem):
            moved_groups = [item] + self._group_all_group_ids(item)
            for nid in self._group_all_node_ids(item):
                n = (getattr(self.scene, 'nodes', {}) or {}).get(nid)
                if n is None:
                    continue
                try:
                    n.setPos(n.pos() + delta)
                except Exception:
                    pass
            for g in moved_groups:
                try:
                    g.setPos(g.pos() + delta)
                except Exception:
                    pass
            for g in moved_groups:
                try:
                    if hasattr(self.scene, "notify_group_moved"):
                        self.scene.notify_group_moved(g)
                except Exception:
                    pass
            return
        try:
            item.setPos(item.pos() + delta)
        except Exception:
            pass
        for g in self._groups_of_node_item(item):
            try:
                g._recompute_bounds()
            except Exception:
                pass

    def _align_items(self, mode: str):
        nodes = self._selected_items()
        if len(nodes) <= 0:
            return
        rects = []
        for n in list(nodes):
            try:
                rects.append(n.sceneBoundingRect())
            except Exception:
                pass
        if not rects:
            return
        try:
            left = min(r.left() for r in rects)
            right = max(r.right() for r in rects)
            top = min(r.top() for r in rects)
            bottom = max(r.bottom() for r in rects)
        except Exception:
            return
        cx = (left + right) * 0.5
        cy = (top + bottom) * 0.5
        for n in list(nodes):
            try:
                r = n.sceneBoundingRect()
            except Exception:
                continue
            dx = 0.0
            dy = 0.0
            if mode == 'left':
                dx = float(left - r.left())
            elif mode == 'right':
                dx = float(right - r.right())
            elif mode == 'vcenter':
                dy = float(cy - r.center().y())
            elif mode == 'top':
                dy = float(top - r.top())
            elif mode == 'bottom':
                dy = float(bottom - r.bottom())
            elif mode == 'hcenter':
                dx = float(cx - r.center().x())
            else:
                continue
            try:
                self._move_item_tree(n, dx, dy)
            except Exception:
                pass


        self._mark_dirty()
        try:
            v = getattr(self, 'view', None)
            if v is not None and hasattr(v, '_request_full_refresh'):
                v._request_full_refresh()
        except Exception:
            pass

    def on_align_left(self):
        self._align_items('left')

    def on_align_right(self):
        self._align_items('right')

    def on_align_vcenter(self):
        self._align_items('vcenter')

    def on_align_top(self):
        self._align_items('top')

    def on_align_bottom(self):
        self._align_items('bottom')

    def on_align_hcenter(self):
        self._align_items('hcenter')

    def _arrange_items(self, mode: str):
        items = self._selected_items()
        if len(items) <= 1:
            return
        # 一律按**场景外框**排: 卡片的 pos 就是它的左上角, 编组的 pos 却不是
        # (外框的 _rect 原点在标题上方, y 是负的) —— 混着用 pos 排会让编组
        # 跟卡片差出半个标题的高度, 看起来就是"没对齐"。
        entries = []
        for it in list(items):
            try:
                entries.append((it, it.sceneBoundingRect()))
            except Exception:
                continue
        if len(entries) <= 1:
            return
        if mode == 'h':
            try:
                entries.sort(key=lambda t: (float(t[1].x()), float(t[1].y())))
            except Exception:
                pass
            try:
                ys = [float(r.y()) for _it, r in entries]
                ys.sort()
                y = ys[len(ys) // 2] if ys else 0.0
            except Exception:
                y = 0.0
            try:
                x = min(float(r.x()) for _it, r in entries)
            except Exception:
                x = 0.0
            gap = 28.0
            for it, r in entries:
                try:
                    self._move_item_tree(it, float(x) - float(r.x()), float(y) - float(r.y()))
                except Exception:
                    pass
                x += max(60.0, float(r.width())) + gap
        elif mode == 'v':
            try:
                entries.sort(key=lambda t: (float(t[1].y()), float(t[1].x())))
            except Exception:
                pass
            try:
                xs = [float(r.x()) for _it, r in entries]
                xs.sort()
                x = xs[len(xs) // 2] if xs else 0.0
            except Exception:
                x = 0.0
            try:
                y = min(float(r.y()) for _it, r in entries)
            except Exception:
                y = 0.0
            gap = 22.0
            for it, r in entries:
                try:
                    self._move_item_tree(it, float(x) - float(r.x()), float(y) - float(r.y()))
                except Exception:
                    pass
                y += max(60.0, float(r.height())) + gap
        self._mark_dirty()
        try:
            v = getattr(self, 'view', None)
            if v is not None and hasattr(v, '_request_full_refresh'):
                v._request_full_refresh()
        except Exception:
            pass

    def on_arrange_h(self):
        self._arrange_items('h')

    def on_arrange_v(self):
        self._arrange_items('v')

    def on_toggle_edge_straight(self, checked: bool):

        try:
            if hasattr(self.scene, 'set_edge_straight'):
                self.scene.set_edge_straight(bool(checked))
            else:
                self.scene.edge_straight = bool(checked)
        except Exception:
            pass

        try:
            view = getattr(self, 'view', None)
            if view is not None and hasattr(view, '_refresh_edges'):
                view._refresh_edges()
        except Exception:
            pass

        self._save_settings_now()

    def on_view_scale_changed(self, scale):

        try:
            from mainapp.qml_canvas.quick_view import SCALE_BASE

            _base = float(SCALE_BASE or 1.0)
        except Exception:
            _base = 1.0
        try:
            pct = int(round(float(scale) / _base * 100.0))
        except Exception:
            pct = 100
        if pct <= 0:
            pct = 1
        try:
            if hasattr(self, 'zoom_label') and self.zoom_label is not None:
                txt = f"{pct}%"
                self.zoom_label.setText(txt)
                self.zoom_label._cached_value = txt
        except Exception:
            pass

    def set_zoom_percent(self, pct):
        try:
            factor = max(0.05, min(10.00, float(pct) / 100.0))
            self.view.resetTransform()
            self.view.scale(factor, factor)
            if hasattr(self.view, '_sync_low_detail_mode'):
                self.view._sync_low_detail_mode()
        except Exception:
            pass

    def _ps_quote(self, v):
        from mainapp.zujian import driver_setup
        return driver_setup.ps_quote(v)

    def _is_windows_admin(self):
        from mainapp.zujian import driver_setup
        return driver_setup.is_windows_admin()

    def _run_powershell(self, script: str, elevate: bool):
        from mainapp.zujian import driver_setup
        return driver_setup.run_powershell(script, elevate=elevate)


    def _ensure_driver_paths(self):
        from mainapp.zujian import driver_setup
        return driver_setup.dd_driver_paths()

    def _install_dd_driver_ps(self):
        from mainapp.zujian import driver_setup
        return driver_setup.build_install_dd_ps(driver_setup.dd_driver_paths())

    def _uninstall_dd_driver_ps(self):
        from mainapp.zujian import driver_setup
        return driver_setup.build_uninstall_dd_ps(driver_setup.dd_driver_paths())

    def _run_driver_action(self, title: str, ps: str, err: str):
        if err:
            QMessageBox.warning(self, L('msg_tip'), err)
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        if code == 0:
            QMessageBox.information(self, L('msg_tip'), L('ui_op_success').format(title=title))
        else:
            QMessageBox.critical(self, L('ui_error'), L('ui_op_fail').format(title=title, out=str(out).strip()))

    def _collect_device_warnings(self):
        from mainapp.zujian import driver_setup
        return driver_setup.collect_device_warnings()

    def _dd_device_present(self):
        from mainapp.zujian import driver_setup
        return driver_setup.dd_device_present()

    def on_install_dd_driver(self):
        ps, err = self._install_dd_driver_ps()
        if err:
            QMessageBox.warning(self, L('msg_tip'), err)
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        ok = (code == 0) or bool(self._dd_device_present())
        if ok:
            box = QMessageBox(self)
            box.setWindowTitle(L('msg_tip'))
            box.setIcon(QMessageBox.Information)
            box.setText(L('ui_hid_install_ok'))
            restart_btn = box.addButton(L('ui_restart_app'), QMessageBox.AcceptRole)
            logoff_btn = box.addButton(L('ui_logoff_pc'), QMessageBox.AcceptRole)
            later_btn = box.addButton(L('ui_later'), QMessageBox.RejectRole)
            box.setDefaultButton(later_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked == restart_btn:
                self._restart_application()
            elif clicked == logoff_btn:
                self._logoff_computer()
        else:
            QMessageBox.critical(self, L('ui_error'), L('ui_hid_install_fail').format(out=str(out or "").strip()))
        warn = self._collect_device_warnings()
        if warn:
            QMessageBox.warning(self, L('msg_tip'), L('ui_device_warn').format(warn=warn))

    def on_uninstall_dd_driver(self):
        ps, err = self._uninstall_dd_driver_ps()
        if err:
            QMessageBox.warning(self, L('msg_tip'), err)
            return
        elevate = not self._is_windows_admin()
        dlg = _xb6e5(self)
        worker = _xe5ed(ps, elevate, self)
        worker.finished_with_result.connect(
            lambda code, out, d=dlg, w=worker: self._finish_uninstall_dd(code, out, d, w)
        )
        self._uninstall_dlg = dlg
        self._uninstall_worker = worker
        dlg.start()
        worker.start()

    def _finish_uninstall_dd(self, code, out, dlg, worker):
        try:
            dlg.stop()
        except Exception:
            pass
        try:
            worker.finished_with_result.disconnect()
        except (TypeError, RuntimeError):
            pass
        try:
            if worker.isRunning():
                worker.wait(15000)
        except Exception:
            pass
        try:
            QApplication.processEvents()
        except Exception:
            pass
        try:
            for child in dlg.findChildren(QWidget):
                eff = child.graphicsEffect()
                if eff is not None:
                    child.setGraphicsEffect(None)
                    try:
                        eff.deleteLater()
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            dlg.hide()
        except Exception:
            pass
        self._uninstall_dlg = None
        self._uninstall_worker = None
        try:
            worker.deleteLater()
        except Exception:
            pass
        try:
            dlg.deleteLater()
        except Exception:
            pass
        try:
            if code == 0:
                QMessageBox.information(self, L('msg_tip'), L('ui_hid_uninstall_ok'))
            else:
                QMessageBox.critical(self, L('ui_error'), L('ui_hid_uninstall_fail').format(out=str(out or "").strip()))
        except Exception:
            pass



    def _interception_paths(self):
        from mainapp.zujian import driver_setup
        return driver_setup.interception_paths()

    def _build_ic_ps(self, ic_dir, ic_exe, action):
        from mainapp.zujian import driver_setup
        return driver_setup.build_ic_ps(ic_dir, ic_exe, action)

    def on_install_interception_driver(self):
        if not sys.platform.startswith('win'):
            QMessageBox.warning(self, L('msg_tip'), L('ui_ic_win_only'))
            return
        ic_dir, ic_exe = self._interception_paths()
        if not ic_exe or not os.path.isfile(ic_exe):
            QMessageBox.critical(self, L('ui_error'), L('ui_ic_installer_missing').format(path=ic_exe))
            return
        try:
            ps = self._build_ic_ps(ic_dir, ic_exe, 'install')
        except Exception as e:
            QMessageBox.critical(self, L('ui_error'), L('ui_ic_build_fail').format(e=e))
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        st = {}
        try:
            from mainapp.worker.shibiecesi.interception_driver import ensure_ic_initialized, get_ic_status
            ensure_ic_initialized()
            st = get_ic_status()
        except Exception:
            pass
        ok = (code == 0) or (st.get('ok') is True)
        if ok:
            box = QMessageBox(self)
            box.setWindowTitle(L('msg_tip'))
            box.setIcon(QMessageBox.Information)
            box.setText(L('ui_ic_install_ok'))
            restart_pc_btn = box.addButton(L('ui_restart_pc'), QMessageBox.AcceptRole)
            later_btn = box.addButton(L('ui_later'), QMessageBox.RejectRole)
            box.setDefaultButton(later_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked == restart_pc_btn:

                self._restart_computer()
        else:
            msg = (str(out or "")).strip() or str(st.get('err') or "") or '未知错误'
            QMessageBox.critical(self, L('ui_error'), L('ui_ic_install_fail').format(msg=msg))

    def on_uninstall_interception_driver(self):
        if not sys.platform.startswith('win'):
            QMessageBox.warning(self, L('msg_tip'), L('ui_ic_win_only'))
            return
        ic_dir, ic_exe = self._interception_paths()
        if not ic_exe or not os.path.isfile(ic_exe):
            QMessageBox.critical(self, L('ui_error'), L('ui_ic_installer_missing').format(path=ic_exe))
            return
        try:
            ps = self._build_ic_ps(ic_dir, ic_exe, 'uninstall')
        except Exception as e:
            QMessageBox.critical(self, L('ui_error'), L('ui_ic_unbuild_fail').format(e=e))
            return
        elevate = not self._is_windows_admin()
        code, out = self._run_powershell(ps, elevate=elevate)
        if code == 0:

            box = QMessageBox(self)
            box.setWindowTitle(L('msg_tip'))
            box.setIcon(QMessageBox.Information)
            box.setText(L('ui_ic_uninstall_ok'))
            restart_pc_btn = box.addButton(L('ui_restart_pc'), QMessageBox.AcceptRole)
            later_btn = box.addButton(L('ui_later'), QMessageBox.RejectRole)
            box.setDefaultButton(later_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked == restart_pc_btn:

                self._restart_computer()
        else:
            msg = (str(out or "")).strip() or '未知错误'
            QMessageBox.critical(self, L('ui_error'), L('ui_ic_uninstall_fail').format(msg=msg))

    def _restart_application(self):
        self._restarting = True
        try:
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            subprocess.Popen(
                [sys.executable] + list(sys.argv),
                creationflags=flags,
                close_fds=True,
            )
        except Exception:
            pass
        QApplication.quit()

    def _logoff_computer(self):
        try:
            subprocess.Popen(['shutdown', '/l'])
        except Exception:
            pass

    def _restart_computer(self):
        
        try:

            subprocess.Popen(['shutdown', '/r', '/t', '0', '/f'])
        except Exception:
            pass

    def on_new(self):
        self.script_list.add_new_workflow()
        # 新建出来的是**新脚本**: 它还没有盘上文件, 按"未保存"对待 —— 这样切走/关软件
        # 时该提示保存, 也不会被"跟磁盘同步"当成旧脚本清掉。
        try:
            name = str(self.active_script or "").strip()
            if name:
                self.script_dirty.add(name)
                self.script_on_disk.discard(name)
        except Exception:
            pass
        self._update_new_btn_glow_state()

    def on_open(self):
        '打开脚本。\n\n        规矩(现场要求): 只有系统脚本目录「文档\\AF自动化工作流」里面的脚本才直接打开;\n        选到别处的脚本一律走"导入"—— 连**整个脚本文件夹**一起复制进来。卡片数据\n        (图片存储 / 录制存储) 是跟着脚本文件夹走的, 只把 .af 拷进来只会得到一个空壳。\n        '
        path, _ = QFileDialog.getOpenFileName(
            self, '打开自动化工作流', self.default_workflow_dir(),
            'AF 自动化工作流 (*.af *.json);;AF 工作流 (*.af);;JSON 工作流 (*.json)')
        if not path:
            return
        try:
            # ① 系统目录以外的脚本不直接打开: 先连整个脚本文件夹导入进来(重名时导入器已经
            #    换好名字了), 再按返回的新位置加载。导入器不复制成第二个脚本。
            if not self._is_inside_workflow_root(path):
                path, name = self._import_script_from_folder(path)
                if not path:
                    return
                if str(path).lower().endswith('.af'):
                    with open(path, 'rb') as f:
                        data = MainWindow.decode_workflow(f.read())
                else:
                    with open(path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
            # ② 系统目录里的 .af: 它**就是**那个脚本, 按文件名直接打开 —— 共享一种内容读出
            #    两份、列表里冒出"B 和 B2"两个脚本的事故。
            elif str(path).lower().endswith('.af'):
                name = os.path.splitext(os.path.basename(path))[0]
                if not name:
                    return
                self.edit_script(name)
                return
            # ③ 老版 .json: 读出来另起一个名字, 在系统目录里落成 .af(旧文件不动)。
            else:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                name = self._pick_unique_script_name(os.path.splitext(os.path.basename(path))[0])
                self._ensure_script_folder(name)
                try:
                    raw = MainWindow.encode_workflow(data, encrypt=True)
                    with open(self._workflow_file_path(name), 'wb') as wf:
                        wf.write(raw)
                except Exception:
                    pass
            self.scripts[name] = data
            self.script_on_disk.add(name)
            self.script_dirty.discard(name)
            self.status.showMessage(L('ui_script_loaded'), 2000)
            try:
                self.script_list.add_workflow_with_name(name)
            except Exception:
                pass
            # 打开就是打开: 之前只把脚本挂进列表, 界面上还停在原来那个脚本上,
            # 用户看到的是"点了打开, 什么都没发生"。
            try:
                self.edit_script(name)
            except Exception:
                pass
            # 列表要**当场**重画: 只改数据的话 Qt 要等到下一次布局/重绘才显示出来,
            # 现场表现就是"新打开的脚本不在列表里, 得拖一下软件窗口才冒出来"。
            try:
                tr = self.script_list.tree
                for _i in range(tr.topLevelItemCount()):
                    _it = tr.topLevelItem(_i)
                    if _it is not None and str(_it.text(0) or "").strip() == name:
                        tr.blockSignals(True)
                        tr.setCurrentItem(_it)
                        tr.scrollToItem(_it)
                        tr.blockSignals(False)
                        break
                tr.viewport().update()
                tr.repaint()
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, L('ui_error'), str(e))

    def _import_script_from_folder(self, af_path):
        '把系统目录**之外**的脚本(整个脚本文件夹)导入系统脚本目录。\n\n        返回 (导入后 .af 的新路径, 导入后的脚本名); 用户取消或失败时返回 ("", "")。\n        脚本名**必须**带回去: 调用方按返回的文件名再起一次名, 就会在系统目录里多出一个\n        D2 —— 明明只导入了一次, 列表里却冒出两个脚本。\n        选到的是散装 .af (旁边没有同名脚本文件夹) 时只导入这一个文件 —— 这种情况下\n        没有卡片数据可搬, 提示里必须说清楚, 别让用户以为数据也一起搬过来了。\n        '
        try:
            af_path = os.path.abspath(str(af_path or ""))
            src_dir = os.path.dirname(af_path)
            base = os.path.splitext(os.path.basename(af_path))[0]
            src_base = os.path.basename(os.path.normpath(src_dir))
            same_folder = (os.path.normcase(src_base) == os.path.normcase(base))
            folder_file = self._find_script_file_in(src_dir) if same_folder else ""
            whole_folder = bool(folder_file) and os.path.normcase(folder_file) == os.path.normcase(af_path)
            name_hint = src_base if whole_folder else base
            new_name = self._pick_unique_script_name(name_hint)

            ask_key = 'ui_select_script_first' if whole_folder else 'ui_selecb_synced'
            ask = L(ask_key).format(path=af_path, name=new_name)
            btn = QMessageBox.question(
                self, L('ui_selec`'), ask,
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if btn != QMessageBox.Yes:
                return "", ""

            wf_root = self._workflow_root_norm()
            dest_dir = os.path.join(wf_root, new_name)
            if whole_folder:
                if not self._copy_script_folder_as(src_dir, dest_dir, new_name):
                    QMessageBox.critical(self, L('ui_error'),
                                         L('ui_selecb_synced').format(path=src_dir))
                    return "", ""
                new_path = os.path.join(dest_dir, f"{new_name}{'.af'}")
            else:
                self._ensure_script_folder(new_name)
                new_path = os.path.join(self._script_dir(new_name), f"{new_name}{'.af'}")
                try:
                    shutil.copy2(af_path, new_path)
                except Exception:
                    QMessageBox.critical(self, L('ui_error'),
                                         L('ui_selecb_synced').format(path=af_path))
                    return "", ""
            # 内存里那份缓存必须清掉: 导入的脚本内容以刚复制进来的文件为准。
            self.scripts.pop(new_name, None)
            self.script_on_disk.add(new_name)
            try:
                self.script_list.add_workflow_with_name(new_name)
            except Exception:
                pass
            try:
                self.view.show_toast(L('ui_selec`').format(name=new_name))
            except Exception:
                pass
            return new_path, new_name
        except Exception as e:
            QMessageBox.critical(self, L('ui_error'), str(e))
            return "", ""

    def on_save(self):
        name = str(self.active_script or "").strip()
        if not name:
            QMessageBox.warning(self, L('msg_tip'), L('cv_need_script'))
            return
        self._do_save(name)

    def _do_save(self, name: str):
        name = str(name or "").strip()
        if not name:
            return
        try:
            self._ensure_script_folder(name)




            try:
                sc = getattr(self, 'scene', None)
                if sc is not None and hasattr(sc, 'execute_pending_card_deletions'):
                    if name == self.active_script:
                        sc.execute_pending_card_deletions()
            except Exception:
                pass
            data = self.scene.serialize(workflow_name=name) if name == self.active_script else self.scripts.get(name, {})

            try:
                if isinstance(data.get('settings'), dict):
                    for _k in ('theme_dark', 'grid_enabled', 'edge_straight'):
                        data['settings'].pop(_k, None)
            except Exception:
                pass
            raw = MainWindow.encode_workflow(data, encrypt=True)
            with open(self._workflow_file_path(name), 'wb') as f:
                f.write(raw)
            self.scripts[name] = data
            self._mark_clean(name)
            try:
                self._remember_script_signature(name)
            except Exception:
                pass
            self.status.showMessage(L('ui_saved_fmt').format(name=name), 2000)
            try:
                self.view.show_toast(L('ui_saved_ok'))
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, L('ui_error'), str(e))

    def on_save_as(self):
        old_name = str(self.active_script or "").strip()
        if not old_name:
            QMessageBox.warning(self, L('msg_tip'), L('ui_select_script_first'))
            return

        default_path = os.path.join(self.default_workflow_dir(), f"{old_name}.af")
        path, _ = QFileDialog.getSaveFileName(
            self, L('ui_save_as_title'), default_path,
            L('ui_save_as_filter'))
        if not path:
            return

        src_dir = self._script_dir(old_name)
        base_name = os.path.splitext(os.path.basename(path))[0]
        target_dir = os.path.dirname(os.path.abspath(path))
        in_workflow = self._is_inside_workflow_root(target_dir)
        same_folder = False
        try:
            same_folder = (os.path.normcase(os.path.normpath(target_dir))
                           == os.path.normcase(os.path.normpath(src_dir)))
        except Exception:
            same_folder = False

        msg = ""
        try:
            if in_workflow and same_folder:
                name = old_name
            elif in_workflow:
                # 重名(哪怕是在别的子文件夹里)一律换名, 并落到系统目录的**根**下:
                # 脚本的"家"只有一个, 文件对话框里手滑选进子文件夹也不会造出第二份。
                name = self._pick_unique_script_name(base_name)
            else:
                name = str(base_name or "").strip()
            if not name:
                QMessageBox.warning(self, L('msg_tip'), L('ui_save_as_title'))
                return

            # 先把还没落盘的删除动作做掉, 免得复制出来的文件夹里还留着已经删掉的卡片数据。
            try:
                sc = getattr(self, 'scene', None)
                if sc is not None and hasattr(sc, 'execute_pending_card_deletions'):
                    sc.execute_pending_card_deletions()
            except Exception:
                pass

            # 关键: 序列化新脚本的内容要"临时"把卡片/编组的归属改成新名字(否则编组会被
            # 筛掉), 但改完**必须还原** —— 现场事故: 另存为之后内存里的原脚本归属变成了
            # 新名字, 画布看起来被清空, 用户一保存就把原脚本写成了空的。
            snap = None
            try:
                snap = self.scene.workflow_ownership()
            except Exception:
                snap = None
            data = None
            try:
                self.scene.retarget_workflow(name)
                data = self.scene.serialize(workflow_name=name)
            finally:
                try:
                    self.scene.restore_workflow_ownership(snap)
                except Exception:
                    pass
            if data is None:
                data = {}

            was_dirty = False
            try:
                was_dirty = bool(self._script_needs_save(old_name))
            except Exception:
                was_dirty = old_name in self.script_dirty

            # 原脚本"未保存的那部分"得留在内存里: 待会儿要切到新脚本, 画布会被清掉,
            # 不先把当前画布(含没保存的改动)存回原脚本的内存拷贝, 用户切回去就丢了改动。
            # 注意存的是**原脚本自己的名字**, 和上面写出去的那份互不影响。
            if not same_folder:
                try:
                    self.scripts[old_name] = self.scene.serialize(workflow_name=old_name)
                except Exception:
                    pass

            if in_workflow:
                dest_dir = self._script_dir(name)
                if same_folder:
                    os.makedirs(dest_dir, exist_ok=True)
                elif not self._copy_script_folder_as(src_dir, dest_dir, name):
                    # 源文件夹不在(还没保存过 / 被人删了)就退化成"新建一个脚本文件夹" ——
                    # 编组/卡片数据本来也没落盘, 没有东西可复制。
                    os.makedirs(dest_dir, exist_ok=True)
                af_path = os.path.join(dest_dir, f"{name}{'.af'}")
                with open(af_path, 'wb') as f:
                    f.write(MainWindow.encode_workflow(data, encrypt=True))
                if same_folder:
                    self.scripts[old_name] = data
                    self._mark_clean(old_name)
                else:
                    # 另一份脚本: 当前画布存过去, **原脚本这边什么都不动**。
                    # 原脚本刚才是未保存的话, 现在还是未保存 —— 它磁盘上的内容一个字没变。
                    self.scripts[name] = data
                    self._mark_clean(name)
                    try:
                        self.script_list.add_workflow_with_name(name)
                    except Exception:
                        pass
                    if was_dirty:
                        try:
                            self.script_dirty.add(old_name)
                        except Exception:
                            pass
                    self.active_script = name
                    try:
                        self.edit_script(name)
                    except Exception:
                        pass
                af_show = os.path.join(dest_dir, f"{name}{'.af'}")
                msg = (L('ui_saved_fmt').format(name=name) if same_folder
                       else L('ui_save_as_title').format(path=af_show))
            else:
                # 导出到系统目录之外: 整个脚本文件夹复制过去, 再把**当前(可能还没保存的)**
                # 内容写进导出的那份 .af。原脚本的文件夹和内存状态都不动。
                dest_dir = os.path.join(target_dir, name)
                try:
                    if os.path.exists(dest_dir) and not os.path.samefile(src_dir, dest_dir):
                        if QMessageBox.question(
                                self, L('ui_export_overwrite_title'),   # ui_export_overwrite_title
                                L('ui_export_overwrite_ask').format(path=dest_dir),
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                            return
                except Exception:
                    pass
                if not self._copy_script_folder_as(src_dir, dest_dir, name):
                    QMessageBox.critical(self, L('ui_error'),
                                         L('ui_export_overwrite_ask').format(path=dest_dir))
                    return
                af_show = os.path.join(dest_dir, f"{name}{'.af'}")
                with open(af_show, 'wb') as f:
                    f.write(MainWindow.encode_workflow(data, encrypt=True))
                msg = L('ui_export_done_fmt').format(path=dest_dir)   # ui_export_done_fmt
                try:
                    QMessageBox.information(
                        self, L('ui_export_title'),   # ui_export_title
                        L('ui_export_done_fmt').format(path=dest_dir)   # ui_export_done_fmt
                        + "\n\n" + L('ui_export_tip'))                # ui_export_tip
                except Exception:
                    pass

            self.status.showMessage(msg, 3000)
            try:
                self.view.show_toast(msg)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, L('ui_error'), str(e))

    def _ensure_bound_window_running(self, name):
        
        return True

    def edit_script(self, name):
        name = str(name or "").strip()
        if not name:
            return


        self.view.set_empty_overlay_visible(False)


        if self.active_script and self.active_script != name:
            _current = self.scene.serialize(workflow_name=self.active_script)
            _saved_raw = self.scripts.get(self.active_script)


            if _saved_raw is not None:
                _saved = dict(_saved_raw)
                if isinstance(_saved.get('settings'), dict):
                    _saved['settings'] = {k: v for k, v in _saved['settings'].items() if k not in ('theme_dark', 'grid_enabled', 'edge_straight')}
            else:
                _saved = None
            _is_empty = (not _current.get('nodes') and not _current.get('edges'))
            _need_save = False
            # 要不要提示保存, 判定以**盘上那份**为准(和退出提示同一把尺子): 只比内存拷贝
            # 会把"打开过、其实一模一样"的脚本也当成有未保存改动, 用户明明没动就被问。
            try:
                _need_save = bool(self._script_needs_save(self.active_script))
            except Exception:
                _need_save = False
            if not _need_save and _saved is None and not _is_empty:
                # 内存里没有它的底稿(通常是新建后还没保存过): 画布上有东西就得问。
                _need_save = True
            if _need_save:
                action = self._prompt_save_before_leave(self.active_script)
                if action == 'cancel':
                    return
                elif action == 'save':
                    self._do_save(self.active_script)
                elif action == 'discard':
                    self._discard_script_changes(self.active_script)
            else:
                self.script_dirty.discard(self.active_script)
        try:
            self._cleanup_unsaved_card_folders()
        except Exception:
            pass
        self.active_script = name
        self.scene.active_workflow_name = name
        self.scene.clear_graph()
        try:
            self._ensure_script_folder(name)
        except Exception:
            pass
        try:
            self._load_workflow_from_disk_if_needed(name)
        except Exception:
            pass
        data = self.scripts.get(name)
        if data:
            self.scene.deserialize(data)
            # 编组跟着一起认到当前脚本名下: .af 里存的归属可能是别的名字(脚本目录是复制来的、
            # 或者文件是老版本写的), 只改卡片的话, 下次保存这句 serialize 就会漏掉编组。
            try:
                self.scene.retarget_workflow(name)
            except Exception:
                pass
            for node in self.scene.nodes.values():
                try:
                    node._refresh_info_rows()
                except Exception:
                    pass


            self.fit_graph_to_view()
            try:
                self.scene.snapshot_saved_card_folders()
            except Exception:
                pass
        try:
            self._refresh_status_text()
        except Exception:
            pass
        try:
            self._refresh_window_binding_status()
        except Exception:
            pass


        self.script_dirty.discard(name)
        self._update_new_btn_glow_state()
        try:
            self._refresh_run_buttons()
        except Exception:
            pass
        # 收尾再确认一次"这个脚本是干净的": 载入过程里画布会发一堆脏通知, 任何一个漏网
        # 都会让刚打开的脚本变成"未保存", 下一次切脚本就弹出莫名其妙的"要不要保存"。
        # 但**新建的脚本没有盘上文件**, 不能记成"已落盘"——否则同步列表时会把它当成
        # "盘上已经没有的旧脚本"删掉(现场就是"点了新建, 列表里马上又没了")。
        try:
            self.script_dirty.discard(name)
            try:
                has_file = bool(self._find_script_file_in(self._script_dir(name)))
            except Exception:
                has_file = False
            if has_file:
                self.script_on_disk.add(name)
            else:
                self.script_on_disk.discard(name)
        except Exception:
            pass

    def on_window_bind(self):
        
        try:
            from mainapp.zujian.window_settings_dialog import WindowSettingsDialog
            dlg = WindowSettingsDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            try:
                QMessageBox.warning(self, self._ui_text('msg_tip'), self._ui_text('open_bind_fail'))
            except Exception:
                pass
        try:
            self._refresh_window_binding_status()
        except Exception:
            pass

    def on_pack_to_exe(self):
        
        try:
            from mainapp.zujian.package_dialog import PackageExeDialog
            dlg = PackageExeDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                QMessageBox.warning(self, self._ui_text('msg_tip'), self._ui_text('open_settings_fail'))
            except Exception:
                pass

    def on_yolo_train(self):
        
        try:
            from mainapp.zujian.yolo_workbench import YoloWorkbenchDialog
            dlg = YoloWorkbenchDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            import traceback
            traceback.print_exc()
            try:
                QMessageBox.warning(self, self._ui_text('msg_tip'), self._ui_text('open_settings_fail'))
            except Exception:
                pass

    def on_software_settings(self):
        



        try:
            from mainapp.zujian.settings_dialog import SettingsDialog
            dlg = SettingsDialog(self)
            try:
                self.register_follow_window(dlg)
            except Exception:
                pass
            dlg.exec()
        except Exception:
            try:
                QMessageBox.warning(self, self._ui_text('msg_tip'), self._ui_text('open_settings_fail'))
            except Exception:
                pass

    def apply_software_settings(self, values):
        
        if not isinstance(values, dict):
            return
        self._saved_settings = dict(values)
        try:
            from mainapp.zujian import app_settings
            _dark = app_settings._DARK_THEME_VALUES
        except Exception:
            _dark = ()

        try:
            want_dark = str(values.get('主题模式', "")).strip() in _dark
            if want_dark != (current_theme().name == 'dark'):
                self.act_dark.setChecked(want_dark)
        except Exception:
            pass

        try:
            if values.get('网格线') is not None:
                self.act_grid.setChecked(bool(values['网格线']))
        except Exception:
            pass
        try:
            if values.get('直线') is not None:
                self.act_edge_straight.setChecked(bool(values['直线']))
        except Exception:
            pass

        try:
            if hasattr(self.view, 'refresh_hotkeys'):
                self.view.refresh_hotkeys()
        except Exception:
            pass

        try:
            editor = getattr(self.view, '_script_recording_editor', None)
            if editor is not None:
                mgr = getattr(editor, '_hotkey_mgr', None)
                if mgr is not None and getattr(mgr, '_installed', False):
                    if not mgr.reload():
                        try:
                            editor._append_term('热键重注册失败：新快捷键可能与其他程序冲突，请修改设置后重试')
                        except Exception:
                            pass
        except Exception:
            pass

        self._apply_hardware_status_visibility(bool(values.get('显示硬件信息', True)))

        try:
            scene = self.scene
            enabled = bool(values.get('运行时流光动效', True))
            scene._engine_flow_enabled = enabled
            if not enabled:
                try:
                    fc = getattr(scene, 'flow_controller', None)
                    if fc is not None:
                        fc.stop()
                except Exception:
                    pass
                try:
                    scene._last_flow_edges = set()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            self.view.set_delete_confirm_enabled(bool(values.get('删除二次确认', False)))
        except Exception:
            pass
        try:
            self.view.set_low_detail_enabled(bool(values.get('画布低细节自动切换', True)))
        except Exception:
            pass

        try:
            gs = int(values.get('画布网格间距', 40) or 40)
            self.scene.grid_step = gs
            self.view._bridge._set_grid_step(float(gs))
        except Exception:
            pass

        try:
            self._apply_ui_font_size(str(values.get('界面字体大小', '中') or '中'))
        except Exception:
            pass

        try:
            code = str(values.get('语言', 'zh_CN') or 'zh_CN')
            if code != getattr(self, '_ui_lang_code', 'zh_CN'):
                self.set_language(code)
        except Exception:
            pass

        try:
            if hasattr(self, 'act_sound'):
                want = bool(values.get('声音提示', False))
                if bool(self.act_sound.isChecked()) != want:
                    self.act_sound.setChecked(want)
                self.on_toggle_sound(want)
        except Exception:
            pass

        try:
            if hasattr(self, 'act_hotkeys'):
                want = bool(values.get('快捷键启用', True))
                if bool(self.act_hotkeys.isChecked()) != want:
                    self.act_hotkeys.setChecked(want)
                self.on_toggle_hotkeys(want)
        except Exception:
            pass

        try:
            self._apply_master_hotkeys()
        except Exception:
            pass

        try:
            from mainapp.zujian import autostart
            want = bool(values.get('开机自启', False))
            if want != autostart.is_enabled():
                autostart.set_enabled(want)
        except Exception:
            pass

    def _apply_hardware_status_visibility(self, show: bool):
        
        try:
            if self.hardware_status is not None:
                self.hardware_status.setVisible(bool(show))
        except Exception:
            pass

    def _apply_ui_font_size(self, size: str):
        







        size = str(size or "").strip()
        try:
            pt = {'小': 9, '中': 10, '大': 11}.get(size, 10)
            self._ui_font_pt = pt
            f = _build_ui_font(point_size=pt, bold=False)
            if f is not None:
                app = QApplication.instance()
                if app is not None:
                    try:
                        app.setFont(f)
                    except Exception:
                        pass
                    try:
                        for w in app.topLevelWidgets():
                            try:
                                w.setFont(f)
                            except Exception:
                                pass
                    except Exception:
                        pass

            try:
                for w in (
                    getattr(self, 'toolbar', None),
                    getattr(self, 'script_list', None),
                    getattr(self, 'middle_controls', None),
                    getattr(self, 'status', None),
                    getattr(self, 'editing_label', None),
                ):
                    if w is not None and f is not None:
                        try:
                            w.setFont(f)
                        except Exception:
                            pass
            except Exception:
                pass

            try:
                self.apply_theme(current_theme().name == 'dark')
            except Exception:
                pass
        except Exception:
            pass

        try:
            scale = {'小': 0.92, '中': 1.0, '大': 1.12}.get(size, 1.0)
            if hasattr(self.view, 'set_ui_font_scale'):
                self.view.set_ui_font_scale(scale)
        except Exception:
            pass

    def on_timer_control(self):
        
        try:
            self.view.show_toast(self._ui_text('timer_wip'))
        except Exception:
            pass
        try:
            self.status.showMessage(self._ui_text('timer_wip'), 2000)
        except Exception:
            pass


    def fit_graph_to_view(self):
        rect = self.scene.itemsBoundingRect()
        if rect.isNull():
            return
        rect = rect.adjusted(-60, -60, 60, 60)
        viewport_size = self.view.viewport().size()
        if viewport_size.width() > 0 and viewport_size.height() > 0:
            scale_x = viewport_size.width() / rect.width()
            scale_y = viewport_size.height() / rect.height()
            fit_scale = min(scale_x, scale_y)
            if fit_scale >= 1.0:
                self.view.resetTransform()
                self.view.scale(1.0, 1.0)
            else:
                self.view.fitInView(rect, Qt.KeepAspectRatio)
        else:
            self.view.fitInView(rect, Qt.KeepAspectRatio)
        self.view.centerOn(rect.center())
        try:
            if hasattr(self.view, '_sync_low_detail_mode'):
                self.view._sync_low_detail_mode()
        except Exception:
            pass

    def delete_script(self, name):
        try:
            manager = getattr(self, '_engine_manager', None)
            if manager is not None and name:
                try:
                    manager.stop_script(name)
                except Exception:
                    pass
        except Exception:
            pass
        for i in range(self.script_list.tree.topLevelItemCount()):
            it = self.script_list.tree.topLevelItem(i)
            if it.text(0) == name:
                self.script_list.tree.takeTopLevelItem(i)
                break
        if self.active_script == name:
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self.scene.clear_graph()
            self.active_script = None
            self.scene.active_workflow_name = None
            self.view.set_empty_overlay_visible(True)
            try:
                self._refresh_window_binding_status()
            except Exception:
                pass
        try:
            base_dir = str(self.default_workflow_dir() or "")
        except Exception:
            base_dir = ""
        if base_dir:
            try:
                folder = os.path.join(base_dir, str(name or "").strip())
                if os.path.isdir(folder):
                    shutil.rmtree(folder, ignore_errors=True)
            except Exception:
                pass
        if name in self.scripts:
            del self.scripts[name]
        self.script_dirty.discard(name)
        self.script_on_disk.discard(name)
        try:
            self._refresh_run_buttons()
        except Exception:
            pass


    def _maybe_save_current(self) -> bool:
        
        if not self.active_script:
            return True
        _current = self.scene.serialize(workflow_name=self.active_script)
        _saved_raw = self.scripts.get(self.active_script)
        if _saved_raw is not None:
            _saved = dict(_saved_raw)
            if isinstance(_saved.get('settings'), dict):
                _saved['settings'] = {k: v for k, v in _saved['settings'].items() if k not in ('theme_dark',)}
        else:
            _saved = None
        _is_empty = (not _current.get('nodes') and not _current.get('edges'))
        _need_save = False
        if _saved is None:
            _need_save = not _is_empty
        else:
            _need_save = not MainWindow._data_equal(_current, _saved)
        if not _need_save:
            self.script_dirty.discard(self.active_script)
            return True
        action = self._prompt_save_before_leave(self.active_script)
        if action == 'cancel':
            return False
        elif action == 'save':
            self._do_save(self.active_script)
            return True
        elif action == 'discard':
            self._discard_script_changes(self.active_script)
            return True
        return True
    def clear_active_script(self):


        try:
            manager = getattr(self, '_engine_manager', None)
            active = getattr(self, 'active_script', None)
            if manager is not None and active:
                try:
                    manager.stop_script(active)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self._cleanup_unsaved_card_folders()
        except Exception:
            pass
        self.scene.clear_graph()
        self.active_script = None
        self.scene.active_workflow_name = None
        self.status.showMessage(self._ui_text('status_no_script'), 1500)
        self.view.set_empty_overlay_visible(True)
        try:
            self._refresh_window_binding_status()
        except Exception:
            pass
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def rename_script(self, old, new):
        if old == new:
            return
        try:
            manager = getattr(self, '_engine_manager', None)
            if manager is not None and old:
                try:
                    manager.stop_script(old)
                except Exception:
                    pass
        except Exception:
            pass
        if old in self.scripts:
            self.scripts[new] = self.scripts.pop(old)

        if old in self.script_dirty and new not in self.script_dirty:
            self.script_dirty.discard(old)
            self.script_dirty.add(new)
        if old in self.script_on_disk and new not in self.script_on_disk:
            self.script_on_disk.discard(old)
            self.script_on_disk.add(new)

        self._suppress_fs_sync = True
        try:
            self._rename_workflow_folder(old, new)
        except Exception:
            pass
        finally:
            self._suppress_fs_sync = False
        if self.active_script == old:
            self.active_script = new
            self.scene.active_workflow_name = new
            for node in self.scene.nodes.values():
                node.workflow_name = new
            try:
                self._refresh_status_text()
            except Exception:
                pass
        try:
            self._refresh_run_buttons()
        except Exception:
            pass

    def _rename_workflow_folder(self, old: str, new: str):
        base_dir = ""
        try:
            base_dir = str(self.default_workflow_dir() or "")
        except Exception:
            base_dir = ""
        if not base_dir:
            return
        old_name = str(old or "").strip()
        new_name = str(new or "").strip()
        if not old_name or not new_name or old_name == new_name:
            return
        old_dir = os.path.join(base_dir, old_name)
        new_dir = os.path.join(base_dir, new_name)
        if not os.path.isdir(old_dir):
            return
        if os.path.abspath(old_dir) == os.path.abspath(new_dir):
            return
        if not os.path.exists(new_dir):
            try:
                os.rename(old_dir, new_dir)

                _af_old = os.path.join(new_dir, f"{old_name}.af")
                _af_new = os.path.join(new_dir, f"{new_name}.af")
                for _src, _dst in ((_af_old, _af_new),
                                   (os.path.join(new_dir, 'workflow.af'), _af_new)):
                    if os.path.isfile(_src) and not os.path.isfile(_dst):
                        try:
                            os.rename(_src, _dst)
                        except Exception:
                            pass
                        break
                try:
                    self.status.showMessage(L('ui_folder_renamed'), 2000)
                except Exception:
                    pass
                return
            except Exception:
                pass
        os.makedirs(new_dir, exist_ok=True)

        def _pick_unique_dest(path: str) -> str:
            if not os.path.exists(path):
                return path
            base, ext = os.path.splitext(path)
            k = 2
            while True:
                cand = f"{base}_{k}{ext}"
                if not os.path.exists(cand):
                    return cand
                k += 1

        try:
            for name in os.listdir(old_dir):
                src = os.path.join(old_dir, name)
                dst = os.path.join(new_dir, name)
                dst = _pick_unique_dest(dst)
                try:
                    shutil.move(src, dst)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if not os.listdir(old_dir):
                os.rmdir(old_dir)
        except Exception:
            pass
        try:
            self.status.showMessage(L('ui_folder_synced'), 2000)
        except Exception:
            pass

    

    def apply_theme(self, is_dark):
        set_current_theme(THEME_DARK if is_dark else THEME_LIGHT)
        t = current_theme()
        self.scene.setBackgroundBrush(QBrush(t.scene_bg))
        for node in self.scene.nodes.values():
            for _, p in node.inputs:
                p.update()
            for _, p in node.outputs:
                p.update()
            node.update()
            try:
                node.update_shadow_effect()
            except Exception:
                pass
            try:
                node.update_index_label()
            except Exception:
                pass
        for e in self.scene.edges:
            e.update()
        try:
            for g in list(self.scene.groups.values()):
                try:
                    if getattr(g, '_is_default_color', False):
                        g.set_color(t.selection_border)
                except Exception:
                    pass
                try:
                    g.update()
                except Exception:
                    pass
        except Exception:
            pass
        if is_dark:
            qss = '\n            QWidget { background: #2a2a2a; color: #dddddd; }\n            QLineEdit, QListWidget, QTreeWidget, QScrollArea { background: #3a3a3a; color: #dddddd; border: 1px solid #6a6a6a; }\n            QLineEdit:focus { border: 1px solid #ffb450; }\n            QScrollArea QWidget { background: #3a3a3a; }\n            QScrollArea > QWidget > QWidget { background: #3a3a3a; }\n            QToolBar { background-color: #303030; border: 0; border-bottom: 1px solid #6a6a6a; }\n            QToolBar QToolButton { background: transparent; border: none; padding: 3px 6px; margin: 1px; border-radius: 4px; color: #dddddd; font-size: 12px; }\n            QToolBar QLabel { background: transparent; border: none; padding: 3px 6px; margin: 1px; color: #dddddd; font-size: 12px; }\n            QToolBar QLineEdit { background: transparent; border: none; color: #dddddd; }\n            QToolBar QToolButton:hover { background-color: rgba(255, 180, 80, 50); }\n            QToolBar QToolButton:pressed { background-color: rgba(255, 180, 80, 85); }\n            QToolBar QToolButton:checked { background-color: rgba(255, 180, 80, 115); }\n            QFrame#SectionPanel { background: #3a3a3a; border: 1px solid #6a6a6a; }\n            QSplitter::handle { background: #6a6a6a; }\n            QMenu { background: #3a3a3a; color: #dddddd; border: 1px solid #6a6a6a; border-radius: 0; }\n            QMenu::item { padding: 5px 22px; min-width: 96px; }\n            QMenu::item:selected { background: #5a4d3d; }\n            QMenu::separator { height: 1px; background: #6a6a6a; margin: 4px 0; }\n            QTreeWidget { outline: 0; }\n            QTreeWidget::item { padding: 4px 6px; }\n            QTreeWidget::item:hover { background: #5a4d3d; }\n            QTreeWidget::item:selected { background: #6b5a46; }\n            QPushButton { background: #3a3a3a; border: 1px solid #6a6a6a; padding: 6px 10px; border-radius: 4px; color: #dddddd; }\n            QPushButton:hover { background: #5a4d3d; border-color: #ffb450; }\n            QPushButton:pressed, QPushButton:checked { background: #7a5c45; border-color: #ffc46a; padding-top: 8px; padding-bottom: 4px; }\n            QRubberBand { border: 1px solid #ffb450; background: rgba(255, 180, 80, 60); }\n            QGroupBox { border: 1px solid #8f8f8f; border-radius: 4px; margin-top: 10px; }\n            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 6px; }\n            QWidget#BottomOverlay { background: rgba(60,60,60,160); border-top: 1px solid #6a6a6a; }\n            QLabel#OverlayLabel { background: transparent; }\n            QPlainTextEdit#OverlayLog { background: transparent; border: none; color: #dddddd; }\n            QStatusBar { background: transparent; border-top: 1px solid #6a6a6a; }\n            QStatusBar QLabel { color: #dddddd; }\n            '
        else:
            qss = '\n            QWidget { background: #f7f8fa; color: #232629; }\n            QLineEdit, QListWidget, QTreeWidget, QScrollArea { background: #ffffff; color: #232629; border: 1px solid #bfc5ce; }\n            QScrollArea QWidget { background: #ffffff; }\n            QScrollArea > QWidget > QWidget { background: #ffffff; }\n            QToolBar { background-color: #e3e7ee; border: 0; border-bottom: 1px solid #bfc5ce; }\n            QToolBar QToolButton { background: transparent; border: none; padding: 3px 6px; margin: 1px; border-radius: 4px; color: #232629; font-size: 12px; }\n            QToolBar QLabel { background: transparent; border: none; padding: 3px 6px; margin: 1px; color: #232629; font-size: 12px; }\n            QToolBar QLineEdit { background: transparent; border: none; color: #232629; }\n            QToolBar QToolButton:hover { background-color: rgba(59, 130, 246, 35); }\n            QToolBar QToolButton:pressed { background-color: rgba(59, 130, 246, 65); }\n            QToolBar QToolButton:checked { background-color: rgba(59, 130, 246, 95); }\n            QFrame#SectionPanel { background: #ffffff; border: 1px solid #bfc5ce; }\n            QSplitter::handle { background: #d9dee5; }\n            QMenu { background: #ffffff; color: #232629; border: 1px solid #bfc5ce; border-radius: 0; }\n            QMenu::item { padding: 5px 22px; min-width: 96px; }\n            QMenu::item:selected { background: #eaf3ff; }\n            QMenu::separator { height: 1px; background: #bfc5ce; margin: 4px 0; }\n            QTreeWidget { outline: 0; }\n            QTreeWidget::item { padding: 4px 6px; }\n            QTreeWidget::item:hover { background: #f0f7ff; }\n            QTreeWidget::item:selected { background: #dbeafe; color: #1f2937; }\n            QWidget#BottomOverlay { background: rgba(255,255,255,210); border-top: 1px solid #bfc5ce; }\n            QLabel#OverlayLabel { background: transparent; color: #232629; }\n            QPlainTextEdit#OverlayLog { background: transparent; border: none; color: #232629; }\n            QPushButton { background: #ffffff; border: 1px solid #bfc5ce; padding: 6px 10px; border-radius: 4px; }\n            QPushButton:hover { background: #dbeafe; border-color: #60a5fa; }\n            QPushButton:pressed { background: #bfdbfe; border-color: #60a5fa; }\n            QRubberBand { border: 1px solid #3b82f6; background: rgba(59, 130, 246, 56); }\n            QGroupBox { border: 1px solid #bfc5ce; border-radius: 4px; margin-top: 10px; }\n            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 8px; padding: 0 6px; }\n            QStatusBar { background: transparent; border-top: 1px solid #bfc5ce; }\n            QStatusBar QLabel { color: #232629; }\n            '

        try:
            _toolbar_px = int(getattr(self, '_ui_font_pt', 10) or 10) + 2
        except Exception:
            _toolbar_px = 12
        qss = qss.replace('font-size: 12px;', 'font-size: %dpx;' % _toolbar_px)
        self.setStyleSheet(qss)


        try:
            from login_window import set_app_theme_qss
            set_app_theme_qss(QApplication.instance(), bool(is_dark))
        except Exception:
            pass
        if hasattr(self, 'act_dark'):
            self.act_dark.setText(self._ui_text('mode_dark') if is_dark else self._ui_text('mode_light'))
        try:
            self.apply_icons()
        except Exception:
            pass
        try:
            self._update_new_btn_glow_state()
        except Exception:
            pass

        try:
            self._notify_follow_windows_theme_changed(is_dark)
        except Exception:
            pass
        try:
            for rb in self.findChildren(CanvasRubberBand):
                rb.update_theme_colors()
        except Exception:
            pass

    def on_toggle_theme(self, checked):

        self.apply_theme(checked)

        try:
            self.view.resetCachedContent()
        except Exception:
            pass

        self._save_settings_now()

    def on_toggle_grid(self, checked):

        self.scene.set_grid_enabled(checked)
        try:
            self.view.resetCachedContent()
        except Exception:
            pass

        self._save_settings_now()

    def on_toggle_sound(self, checked):
        



        try:
            self.act_sound.setIcon(_x368a(
                'tb_sound' if bool(checked) else 'tb_sound_off',
                QColor('#dddddd' if current_theme().name == 'dark' else '#232629'),
                QColor('#303030' if current_theme().name == 'dark' else '#e3e7ee'),
                QColor('#dddddd' if current_theme().name == 'dark' else '#232629')))
        except Exception:
            pass
        try:
            if getattr(self, '_saved_settings', None) is None:
                self._saved_settings = {}
            self._saved_settings['声音提示'] = bool(checked)
        except Exception:
            pass

        self._save_settings_now()

    def on_toggle_hotkeys(self, checked):
        







        try:
            from mainapp.script_engine.hotkeys import set_hotkeys_enabled
            set_hotkeys_enabled(bool(checked))
        except Exception:
            pass

        try:
            if hasattr(self.view, 'set_hotkeys_enabled_ui'):
                self.view.set_hotkeys_enabled_ui(bool(checked))
        except Exception:
            pass

        try:
            editor = getattr(self.view, '_script_recording_editor', None)
            if editor is not None:
                mgr = getattr(editor, '_hotkey_mgr', None)
                if mgr is not None:
                    if bool(checked):
                        mgr.install()
                    else:
                        mgr.uninstall()
        except Exception:
            pass


        try:
            app = QApplication.instance()
            if app is not None and getattr(app, '_af_hotkey_master_filter', None) is None:
                from PySide6.QtCore import QObject, QEvent as _QEvent

                class _HotkeyMasterFilter(QObject):
                    def eventFilter(self, obj, ev):
                        try:
                            if int(ev.type()) == int(_QEvent.ShortcutOverride):
                                from mainapp.script_engine.hotkeys import hotkeys_enabled
                                if not hotkeys_enabled():
                                    try:
                                        ev.ignore()
                                    except Exception:
                                        pass
                                    return True
                        except Exception:
                            pass
                        return False

                _f = _HotkeyMasterFilter()
                app.installEventFilter(_f)
                try:
                    setattr(app, '_af_hotkey_master_filter', _f)
                except Exception:
                    pass
        except Exception:
            pass


        try:
            app = QApplication.instance()
            if app is not None and getattr(app, '_af_hotkey_wm_filter', None) is None:
                from PySide6.QtCore import QAbstractNativeEventFilter
                import ctypes as _ctypes
                from ctypes import wintypes as _wintypes

                class _HotkeyWmFilter(QAbstractNativeEventFilter):
                    def nativeEventFilter(self, eventType, message):
                        try:
                            if str(eventType) not in (
                                    'windows_generic_MSG', 'windows_dispatcher_MSG'):
                                return False, 0
                            from mainapp.script_engine.hotkeys import hotkeys_enabled
                            if not hotkeys_enabled():
                                msg = _wintypes.MSG.from_address(int(message))
                                if int(msg.message) == 0x0312:
                                    return True, 0
                        except Exception:
                            pass
                        return False, 0

                _wf = _HotkeyWmFilter()
                app.installNativeEventFilter(_wf)
                try:
                    setattr(app, '_af_hotkey_wm_filter', _wf)
                except Exception:
                    pass
        except Exception:
            pass


        try:
            app = QApplication.instance()
            if app is not None:
                for w in app.topLevelWidgets():
                    if w is None or not hasattr(w, '_ensure_hotkey_registered'):
                        continue
                    try:
                        if bool(checked):
                            w._ensure_hotkey_registered()
                        else:
                            w._ensure_hotkey_unregistered()
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            self.act_hotkeys.setIcon(_x368a(
                'tb_hotkey' if bool(checked) else 'tb_hotkey_off',
                QColor('#dddddd' if current_theme().name == 'dark' else '#232629'),
                QColor('#303030' if current_theme().name == 'dark' else '#e3e7ee'),
                QColor('#dddddd' if current_theme().name == 'dark' else '#232629')))
        except Exception:
            pass
        try:
            if getattr(self, '_saved_settings', None) is None:
                self._saved_settings = {}
            self._saved_settings['快捷键启用'] = bool(checked)
        except Exception:
            pass

        self._save_settings_now()




    def _setup_master_hotkey_bridge(self):
        
        try:
            if getattr(self, '_master_hk_bridge', None) is not None:
                return
            from PySide6.QtCore import QObject, Signal

            class _Bridge(QObject):
                fired = Signal(str)

            bridge = _Bridge(self)
            bridge.fired.connect(self._on_master_hotkey)
            self._master_hk_bridge = bridge
            self._master_hk_monitor = None
            self._master_hk_handles = []
        except Exception:
            self._master_hk_bridge = None

    def _parse_master_hotkey_text(self, text: str):
        
        try:
            from mainapp.script_engine.hotkeys import _normalize_key
        except Exception:
            _normalize_key = None
        if _normalize_key is None:
            return None
        keys = []
        for part in str(text or "").split('+'):
            part = str(part).strip()
            if part:
                try:
                    keys.append(_normalize_key(part))
                except Exception:
                    return None
        return tuple(keys) if keys else None

    def _apply_master_hotkeys(self):
        
        try:
            from mainapp.zujian import app_settings
            s = app_settings.load_settings()
            start = self._parse_master_hotkey_text(str(s.get('热键运行', "") or ""))
            stop = self._parse_master_hotkey_text(str(s.get('热键停止', "") or ""))
        except Exception:
            return
        # 运行管理面板的四个开关复用同一个监听器: 面板平时就贴在桌面上, 主程序
        # 最小化到托盘之后这几个键仍然要能按 (不然"只看面板"就还是得去点界面)。
        try:
            rm_start = self._parse_master_hotkey_text(str(s.get('热键全部运行', "") or ""))
            rm_stop = self._parse_master_hotkey_text(str(s.get('热键全部停止', "") or ""))
            rm_show = self._parse_master_hotkey_text(str(s.get('热键运行管理显示', "") or ""))
            rm_lock = self._parse_master_hotkey_text(str(s.get('热键运行管理锁定', "") or ""))
        except Exception:
            rm_start = rm_stop = rm_show = rm_lock = None
        # 「快捷键独占」(软件设置): 命中总控热键时把按键吞掉, 别让前台游戏也吃
        # 一遍 (脚本在游戏里按 F 键起步, 游戏自己往往也认这个键)。这里是**总开关
        # 的唯一推送点** —— _apply_master_hotkeys 既在启动时调, 也在「应用」时调。
        try:
            from mainapp.script_engine.hotkeys import set_swallow_enabled
            set_swallow_enabled(bool(s.get('快捷键独占', True)))
        except Exception:
            pass
        # 开着的卡片设置窗口也要跟着刷按钮文案 / 重绑快捷键 (设置窗口是模态的,
        # 关掉以后卡片的窗口不一定收得到激活事件)。
        try:
            from mainapp.zujian.card_hotkeys import notify_settings_applied
            notify_settings_applied()
        except Exception:
            pass
        self._setup_master_hotkey_bridge()
        bridge = getattr(self, '_master_hk_bridge', None)
        if bridge is None:
            return
        try:
            from mainapp.script_engine.hotkeys import GlobalInputMonitor, HotkeySpec
        except Exception:
            return
        try:
            monitor = getattr(self, '_master_hk_monitor', None)
            handles = getattr(self, '_master_hk_handles', []) or []
            if monitor is not None:
                for h in handles:
                    try:
                        monitor.unsubscribe(h)
                    except Exception:
                        pass
                handles = []
            bindings = (
                (start, 'start'), (stop, 'stop'),
                (rm_start, "rm_start_all"), (rm_stop, "rm_stop_all"),
                (rm_show, "rm_show"), (rm_lock, "rm_lock"),
            )
            if not any(keys for keys, _kind in bindings):
                if monitor is not None:
                    try:
                        monitor.stop()
                    except Exception:
                        pass
                self._master_hk_monitor = None
                self._master_hk_handles = []
                return
            if monitor is None:
                monitor = GlobalInputMonitor()
                monitor.start()
            for keys, kind in bindings:
                if not keys:
                    continue

                def _cb(edge, spec, _kind=kind):


                    if edge != 'down':
                        return
                    try:
                        bridge.fired.emit(_kind)
                    except Exception:
                        pass

                try:
                    # swallow=True: 总控热键就是给"游戏在前台时按"用的, 命中就吞掉;
                    # 实际吞不吞还受「快捷键独占」总开关与"前台是不是自己"约束。
                    handles.append(monitor.subscribe(
                        HotkeySpec('keyboard', tuple(keys), ""), _cb,
                        swallow=True))
                except Exception:
                    pass
            self._master_hk_monitor = monitor
            self._master_hk_handles = handles
        except Exception:
            pass

    def _on_master_hotkey(self, kind: str) -> None:
        
        try:
            if kind == 'stop':
                self.on_stop_script()
            elif kind == "rm_start_all":
                self._run_manager_start_all()
            elif kind == "rm_stop_all":
                self._run_manager_stop_all()
            elif kind == "rm_show":
                self._run_manager_toggle_visible()
            elif kind == "rm_lock":
                self._run_manager_toggle_lock()
            else:
                self.on_run_script()
        except Exception:
            pass

    def _release_master_hotkeys(self):
        
        try:
            monitor = getattr(self, '_master_hk_monitor', None)
            if monitor is not None:
                for h in list(getattr(self, '_master_hk_handles', []) or []):
                    try:
                        monitor.unsubscribe(h)
                    except Exception:
                        pass
                try:
                    monitor.stop()
                except Exception:
                    pass
            self._master_hk_monitor = None
            self._master_hk_handles = []
        except Exception:
            pass

    def default_workflow_dir(self):
        docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        return os.path.join(docs, 'AF自动化工作流')



    def _ask_close_action(self):
        





        try:
            from mainapp.zujian import app_settings
            s = app_settings.load_settings()
            if bool(s.get('关闭窗口记住选择', False)):
                return 'exit' if str(s.get('关闭窗口默认动作', '最小化到托盘')) == '退出' else 'tray'
        except Exception:
            pass
        from PySide6.QtWidgets import QCheckBox
        box = QMessageBox(self)
        box.setWindowTitle(L('cls_ask_title'))
        box.setText(L('cls_ask_text'))
        box.setIcon(QMessageBox.Question)
        btn_exit = box.addButton(L('cls_exit'), QMessageBox.AcceptRole)
        btn_tray = box.addButton(L('cls_to_tray'), QMessageBox.ActionRole)
        box.addButton(L('btn_cancel'), QMessageBox.RejectRole)
        cb = QCheckBox(L('cls_remember'))
        box.setCheckBox(cb)
        box.exec()
        clicked = box.clickedButton()
        if clicked == btn_exit:
            action = 'exit'
        elif clicked == btn_tray:
            action = 'tray'
        else:
            return 'cancel'
        try:
            if cb.isChecked():
                from mainapp.zujian import app_settings
                s = app_settings.load_settings()
                s['关闭窗口默认动作'] = '退出' if action == 'exit' else '最小化到托盘'
                s['关闭窗口记住选择'] = True
                app_settings.save_settings(s)
                # 关键: 关窗时还会走 _save_settings_now -> _collect_settings,
                # 而它是从 **启动时的内存快照** _saved_settings 拼的。不同步的话,
                # 刚记住的"退出"会被这份旧快照原样盖回"不记住",
                # 于是下次开机点关闭又弹窗 (选"最小化到托盘"时不退出进程,
                # 没有这次回写, 所以只有"退出"这一支会丢)。
                try:
                    self._saved_settings = dict(s)
                except Exception:
                    pass
        except Exception:
            pass
        return action

    def closeEvent(self, event):
        


        if not getattr(self, '_tray_quit_requested', False):
            try:
                from mainapp.zujian import app_settings
                _ask = bool(app_settings.load_settings().get('关闭窗口时提示', True))
            except Exception:
                _ask = True
            if _ask:
                _choice = self._ask_close_action()
                if _choice == 'tray':
                    self._hide_to_tray()
                    event.ignore()
                    return
                if _choice == 'cancel':
                    event.ignore()
                    return

        try:
            self._save_settings_now()
        except Exception:
            pass
        try:
            self.shutdown_engine()
        except Exception:
            pass
        worker = getattr(self, '_uninstall_worker', None)
        if worker is not None and worker.isRunning():
            event.ignore()
            return
        for key, data in list(self._follow_windows.items()):
            try:
                ref = data.get('ref')
                w = ref() if ref is not None else data.get('obj')
            except Exception:
                w = None
            if w is None:
                continue
            try:
                visible = bool(w.isVisible())
            except Exception:
                visible = False
            if not visible:
                continue
            try:
                w.close()
            except Exception:
                pass
            try:
                if bool(w.isVisible()):
                    event.ignore()
                    return
            except Exception:
                pass



        try:
            from PySide6.QtWidgets import QApplication as _QApp
            for _w in list(_QApp.topLevelWidgets()):
                if _w is self or _w is None:
                    continue
                try:
                    if bool(_w.isVisible()):
                        _w.close()
                except Exception:
                    pass
                try:
                    if bool(_w.isVisible()):
                        _w.hide()
                        _w.deleteLater()
                except Exception:
                    pass
        except Exception:
            pass

        # 只列"真的有没保存的改动"的脚本: 光看脏标记会把只是被打开过、内容其实和盘上
        # 一模一样的脚本也算进去, 用户没动过任何东西却被问"要不要保存"(现场问题)。
        unsaved = self._collect_unsaved_scripts()
        if not unsaved:
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self._cleanup_temp_and_exit(event)
            return

        names_text = '\n'.join(f"  • {n}" for n in unsaved)
        msg = QMessageBox(self)
        msg.setWindowTitle(L('ui_exit_confirm'))
        msg.setText(L('ui_unsaved_list_fmt').format(names=names_text))
        msg.setInformativeText(L('ui_exit_ask'))
        msg.setIcon(QMessageBox.Warning)
        save_btn = msg.addButton(L('ui_save_and_exit'), QMessageBox.AcceptRole)
        discard_btn = msg.addButton(L('ui_discard'), QMessageBox.DestructiveRole)
        cancel_btn = msg.addButton(L('btn_cancel'), QMessageBox.RejectRole)
        msg.setDefaultButton(save_btn)
        msg.exec()

        clicked = msg.clickedButton()
        if clicked == save_btn:
            for name in unsaved:
                try:
                    if name == self.active_script:
                        self._do_save(name)
                    else:
                        prev = self.active_script
                        self.edit_script(name)
                        self._do_save(name)
                        if prev and prev != name:
                            self.edit_script(prev)
                except Exception:
                    pass
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self._cleanup_temp_and_exit(event)
        elif clicked == discard_btn:
            for name in unsaved:
                if name in self.script_on_disk:
                    self._discard_script_changes(name)
                else:
                    self._discard_script(name)
            try:
                self._cleanup_unsaved_card_folders()
            except Exception:
                pass
            self._cleanup_temp_and_exit(event)
        else:
            event.ignore()

    def _cleanup_temp_and_exit(self, event):
        
        base = self.default_workflow_dir()
        temp_dir = os.path.join(base, '_temp')
        if os.path.isdir(temp_dir):
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass
        event.accept()

    def _prompt_save_before_leave(self, name: str) -> str:
        
        msg = QMessageBox(self)
        msg.setWindowTitle(L('ui_unsaved_title'))
        msg.setText(L('ui_unsaved_script_fmt').format(name=name))
        msg.setInformativeText(L('ui_switch_ask'))
        msg.setIcon(QMessageBox.Warning)
        save_btn = msg.addButton(L('save'), QMessageBox.AcceptRole)
        discard_btn = msg.addButton(L('ui_discard'), QMessageBox.DestructiveRole)
        cancel_btn = msg.addButton(L('btn_cancel'), QMessageBox.RejectRole)
        msg.setDefaultButton(save_btn)
        msg.exec()
        clicked = msg.clickedButton()
        if clicked == save_btn:
            return 'save'
        elif clicked == discard_btn:
            return 'discard'
        return 'cancel'

    def _discard_script_changes(self, name: str):
        
        self.script_dirty.discard(name)
        try:
            self._load_workflow_from_disk_if_needed(name)
        except Exception:
            pass

    def _discard_script(self, name: str):
        
        script_dir = self._script_dir(name)
        if os.path.isdir(script_dir):
            try:
                shutil.rmtree(script_dir, ignore_errors=True)
            except Exception:
                pass
        self.script_dirty.discard(name)
        self.script_on_disk.discard(name)
        self.scripts.pop(name, None)


        if self.active_script == name:
            self.active_script = None
            self.scene.clear_graph()
        self._remove_script_item(name)

    def _protected_workflow_subdirs(self) -> set:
        





        names = {'yolo训练'}
        try:
            base = os.path.normcase(os.path.normpath(self.default_workflow_dir()))
            from mainapp.zujian import yolo_dataset
            root = os.path.normpath(yolo_dataset.yolo_root())
            if os.path.normcase(os.path.dirname(root)) == base:
                names.add(os.path.normcase(os.path.basename(root)))
        except Exception:
            pass
        return names

    def _dir_has_any_file(self, path: str) -> bool:
        



        try:
            for _root, _dirs, files in os.walk(path):
                if files:
                    return True
        except Exception:
            return True
        return False

    def _cleanup_orphan_dirs_on_startup(self):
        











        base = self.default_workflow_dir()
        if not os.path.isdir(base):
            return
        try:
            protected = self._protected_workflow_subdirs()
        except Exception:
            protected = {'yolo训练'}
        try:
            for name in os.listdir(base):
                script_dir = os.path.join(base, name)
                if not os.path.isdir(script_dir):
                    continue
                if name.startswith('_'):
                    continue
                if os.path.normcase(str(name or "").strip()) in protected:
                    continue

                if self._dir_has_any_file(script_dir):
                    continue
                nn = str(name or "").strip()
                has_af = os.path.isfile(os.path.join(script_dir, 'workflow.af')) or \
                         os.path.isfile(os.path.join(script_dir, f"{nn}.af"))
                if not has_af:
                    try:
                        has_af = any(f.lower().endswith('.af') for f in os.listdir(script_dir))
                    except Exception:
                        has_af = False
                has_json = os.path.isfile(os.path.join(script_dir, 'workflow.json'))
                if not has_af and not has_json:
                    shutil.rmtree(script_dir, ignore_errors=True)
        except Exception:
            pass

    def populate_demo(self):
        a = self.scene.add_node('Load Image', QPointF(50, 80))
        b = self.scene.add_node('CLIP Text', QPointF(50, 240))
        c = self.scene.add_node('KSampler', QPointF(360, 160))
        d = self.scene.add_node('VAE Decode', QPointF(680, 160))
        e = self.scene.add_node('Save Image', QPointF(960, 160))
        if a and c:
            ao = a.outputs[0][1]
            ci = None
            for name, p in c.inputs:
                if name == 'latent':
                    ci = p
            if ci:
                edge = EdgeItem(ao, ci)
                self.scene.addItem(edge)
                self.scene.edges.append(edge)
                ao.edges.append(edge)
                ci.edges.append(edge)
        if c and d:
            co = None
            for name, p in c.outputs:
                if name == 'latent':
                    co = p
            di = None
            for name, p in d.inputs:
                if name == 'latent':
                    di = p
            if co and di:
                edge = EdgeItem(co, di)
                self.scene.addItem(edge)
                self.scene.edges.append(edge)
                co.edges.append(edge)
                di.edges.append(edge)
        if d and e:
            do = d.outputs[0][1]
            ei = e.inputs[0][1]
            edge = EdgeItem(do, ei)
            self.scene.addItem(edge)
            self.scene.edges.append(edge)
            do.edges.append(edge)
            ei.edges.append(edge)






class _xbf3b(QWidget):
    

    TICK_MS = 80
    CYCLE_TICKS = 32

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self.setMinimumHeight(16)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def start(self):
        self._timer.start(self.TICK_MS)
        self.update()

    def stop(self):
        self._timer.stop()

    def _on_tick(self):
        self._phase = (self._phase + 1) % self.CYCLE_TICKS
        self.update()

    def paintEvent(self, _):
        if not self._timer.isActive():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()
        cy = h / 2.0
        margin_x = 2.0
        track_left = margin_x
        track_right = w - margin_x
        line_thickness = 1.5


        p.setPen(QPen(QColor(0, 100, 140, 120), line_thickness))
        p.drawLine(QPointF(track_left, cy), QPointF(track_right, cy))


        cap_pen = QPen(QColor(0, 180, 220, 200), 1.0)
        p.setPen(cap_pen)
        cap_h = 6
        p.drawLine(QPointF(track_left, cy - cap_h / 2), QPointF(track_left, cy + cap_h / 2))
        p.drawLine(QPointF(track_right, cy - cap_h / 2), QPointF(track_right, cy + cap_h / 2))


        track_w = track_right - track_left
        beam_w = track_w * 0.30
        t = self._phase / float(self.CYCLE_TICKS)
        cx = track_left - beam_w + t * (track_w + beam_w * 2)
        beam_left = cx
        beam_right = cx + beam_w


        p.setPen(QPen(QColor(100, 220, 255, 50), line_thickness + 6))
        p.drawLine(QPointF(beam_left, cy), QPointF(beam_right, cy))


        grad = QLinearGradient(QPointF(beam_left, 0), QPointF(beam_right, 0))
        grad.setColorAt(0.0, QColor(0, 160, 220, 0))
        grad.setColorAt(0.5, QColor(150, 240, 255, 255))
        grad.setColorAt(1.0, QColor(0, 160, 220, 0))
        p.setPen(QPen(QBrush(grad), line_thickness))
        p.drawLine(QPointF(beam_left, cy), QPointF(beam_right, cy))


class _xb6e5(QDialog):
    

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(L('ui_uninstall_hid_title'))
        self.setModal(True)
        self.setWindowFlags(
            Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._build_ui()
        self._elapsed = 0
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.timeout.connect(self._tick_elapsed)

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addStretch(1)

        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addStretch(1)

        card = QFrame()
        card.setObjectName('UninstallCard')
        card.setFixedSize(540, 220)
        card.setStyleSheet(
            'QFrame#UninstallCard { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0d2236, stop:1 #061322); border: 1px solid rgba(0, 210, 255, 200); border-radius: 10px; }'
        )
        glow = QGraphicsDropShadowEffect(card)
        glow.setBlurRadius(28)
        glow.setColor(QColor(0, 200, 255, 180))
        glow.setOffset(0, 0)
        card.setGraphicsEffect(glow)

        cl = QVBoxLayout(card)
        cl.setContentsMargins(32, 26, 32, 24)
        cl.setSpacing(10)

        title = QLabel(L('ui_uninstalling_hid'))
        title.setAlignment(Qt.AlignCenter)
        title_font = QFont('Consolas')
        title_font.setStyleHint(QFont.Monospace)
        title_font.setPointSize(15)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(
            'color: #d4f3ff;background: transparent;letter-spacing: 3px;'
        )
        title_glow = QGraphicsDropShadowEffect(title)
        title_glow.setBlurRadius(10)
        title_glow.setColor(QColor(0, 220, 255, 200))
        title_glow.setOffset(0, 0)
        title.setGraphicsEffect(title_glow)
        cl.addWidget(title)

        subtitle = QLabel(L('ui_uninstall_keep_still'))
        subtitle.setAlignment(Qt.AlignCenter)
        warn_font = QFont()
        warn_font.setPointSize(11)
        warn_font.setBold(True)
        subtitle.setFont(warn_font)
        subtitle.setStyleSheet(
            'color: #ffb86b;background: transparent;letter-spacing: 2px;'
        )
        cl.addWidget(subtitle)

        cl.addSpacing(8)

        self._bar = _xbf3b()
        self._bar.setFixedHeight(16)
        cl.addWidget(self._bar)

        self._status_label = QLabel(L('ui_elapsed_fmt').format(m=0, s=0))
        self._status_label.setAlignment(Qt.AlignCenter)
        status_font = QFont('Consolas')
        status_font.setStyleHint(QFont.Monospace)
        status_font.setPointSize(10)
        self._status_label.setFont(status_font)
        self._status_label.setStyleSheet(
            'color: rgba(120, 200, 255, 170);background: transparent;'
        )
        cl.addWidget(self._status_label)

        h.addWidget(card)
        h.addStretch(1)
        outer.addLayout(h)
        outer.addStretch(1)

    def start(self):
        self._bar.start()
        self._elapsed_timer.start(1000)
        self.show()
        QApplication.processEvents()

    def stop(self):
        self._stopped = True
        self._bar.stop()
        self._elapsed_timer.stop()

    def _tick_elapsed(self):
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self._status_label.setText(L('ui_elapsed_fmt').format(m=m, s=s))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            event.ignore()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        event.ignore()

    def paintEvent(self, _):
        if getattr(self, '_stopped', False):
            return
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 170))

    def showEvent(self, event):
        super().showEvent(event)
        parent = self.parent()
        if parent is not None:
            try:
                self.setGeometry(parent.geometry())
            except Exception:
                pass


class _xe5ed(QThread):
    finished_with_result = Signal(int, str)

    def __init__(self, script, elevate, main_window, parent=None):
        super().__init__(parent)
        self._script = script
        self._elevate = elevate
        self._main_window = main_window

    def run(self):
        try:
            mw = self._main_window
            if mw is not None and hasattr(mw, '_run_powershell'):
                code, out = mw._run_powershell(self._script, elevate=self._elevate)
            else:
                code, out = 1, '无法调用 PowerShell'
        except Exception as e:
            code, out = 1, str(e)
        try:
            self.finished_with_result.emit(int(code or 0), str(out or ""))
        except Exception:
            pass

def main():
    try:
        app = QApplication(sys.argv)
    except Exception as e:
        raise
    w = MainWindow()
    w.show()
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(0)