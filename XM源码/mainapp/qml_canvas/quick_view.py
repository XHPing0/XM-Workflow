from __future__ import annotations
import base64 as _afb
_afk = b'[x\x1f,ly\xc7\xb8\x89\x9f\xa4\xbcv/V0\xba\x96$\xdd\xb43\x8d!'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import base64
import math
import os
import re as _re
import time
from typing import Any, List, Optional

import shiboken6
from mainapp.zujian.lang_table import t as L
from mainapp.zujian.lang_table import v as lv, spec_title as lspec, port_title as lport

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QEvent,
    QMimeData,
    QModelIndex,
    QObject,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Property,
    Signal,
    Slot,
)
from PySide6.QtGui import QTransform
from PySide6.QtGui import (
    QAction,
    QColor,
    QCursor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QImage,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QPainterPath,
    QPainter,
    QPen,
    QPixmap,
    QTextOption,
    QTransform,
    QWheelEvent,
)
from PySide6.QtQuickWidgets import QQuickWidget

# Python's isolated Windows runtime does not add the Qt bin directory to
# the QML plugin loader's search path. Load the matching packaged dependency
# by absolute path, without changing PATH or searching the working directory.
if os.name == "nt":
    import ctypes
    import PySide6
    _shapes_path = os.path.join(os.path.dirname(PySide6.__file__), "Qt6QuickShapes.dll")
    if os.path.isfile(_shapes_path):
        _qt_shapes = ctypes.WinDLL(_shapes_path)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsItem,
    QGraphicsScene,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPlainTextEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


_x932f = os.path.dirname(os.path.abspath(__file__))
_x7527 = os.path.abspath(os.path.join(_x932f, _afd('dVY='), _afd('dVY=')))
_x4804 = [
    os.path.join(_x7527, _afd('MhtwQh8=')),
    os.path.join(os.path.dirname(_x932f), _afd('MhtwQh8=')),
    os.path.join(_x932f, _afd('dVY='), _afd('dVY='), _afd('MhtwQh8=')),
]


def _x2dba() -> Optional[str]:
    for cand in _x4804:
        try:
            if os.path.isdir(cand):
                return cand
        except Exception:
            pass
    return None


def _x014d(v, lo, hi):
    try:
        v = float(v)
    except Exception:
        return lo
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def _xda9c(t):
    t = _x014d(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _x31e5(svg_text: str) -> str:
    b64 = base64.b64encode(svg_text.encode(_afd('Lgx5AVQ='))).decode(_afd('Ogt8RQU='))
    return _afd('PxlrTVYQqtnu+ovPAEh9SNf6H7/VQOgXb1Q=') + b64














SCALE_BASE = 0.8


def _xa94e(theme, *names, default=None):
    if theme is None:
        return default
    for n in names:
        try:
            v = getattr(theme, n, None)
        except Exception:
            v = None
        if v is not None:
            return v
    return default


def _x9b85(c) -> str:
    if c is None:
        return _afd('eEgvHFxJ9w==')
    try:
        if isinstance(c, QColor):
            if not c.isValid():
                return _afd('eEgvHFxJ9w==')
            return c.name()
    except Exception:
        pass
    try:
        return str(c)
    except Exception:
        return _afd('eEgvHFxJ9w==')


def _xfd22():
    try:
        import sys as _sys
        mod = _sys.modules.get(_afd('Nhl2Qg0Jt5b89g=='))
        if mod is not None and hasattr(mod, _afd('OA1tXgkXs+f998HREw==')):
            return mod.current_theme()
    except Exception:
        pass
    try:
        from mainapp.ui import current_theme as _ct
        return _ct()
    except Exception:
        try:
            from mainapp import ui as _ui
            return _ui.current_theme()
        except Exception:
            return None


def _semantic_color(name):
    try:
        import sys as _sys
        mod = _sys.modules.get(_afd('Nhl2Qg0Jt5b89g=='))
        if mod is not None and hasattr(mod, _afd('BAt6QQ0Xs9HqwMfTGkAk')):
            return mod._semantic_color(name)
    except Exception:
        pass
    try:
        from mainapp.ui import _semantic_color as _sc
        return _sc(name)
    except Exception:
        return None


def _port_label(node, name) -> str:
    """端口的**显示名** (与端口真名分开: 真名仍用于连线/引擎路由)。

    图片/OCR 卡勾了「正则点击」时, 命中那一支已经自动替用户点过鼠标了, 它就等价
    于出口 —— 卡片上继续写「正则」会让人以为还要自己接一条命中支路。
    """
    try:
        if str(name) == '正则':
            spec_name = str(getattr(getattr(node, 'spec', None), 'name', "") or "")
            if spec_name in ('图片', 'OCR') and bool(
                    (getattr(node, 'params', {}) or {}).get('正则点击', False)):
                return str(lport('出口'))
    except Exception:
        pass
    try:
        return str(lport(name))
    except Exception:
        return str(name)


def _x9fb0(start_port_name: str, fallback_hex: str = _afd('eEtdFF4/8Q==')) -> str:
    sc = None
    try:
        sc = _semantic_color(start_port_name)
    except Exception:
        sc = None
    if sc is not None:
        return _x9b85(sc)
    return fallback_hex


def _xb9e0() -> str:
    t = _xfd22()
    nm = _xa94e(t, _afd('NRlySQ=='), default=_afd('NxF4RBg='))
    return str(nm or _afd('NxF4RBg='))


def _xc661() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('KBt6Qgkmpd8='), default=_afd('eD4ralo//g=='))
    return _x9b85(bg)


def _xea92() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('NRd7STMboA=='), default=_afd('eD5Zaio/gQ=='))
    return _x9b85(bg)


def _x5616() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('NRd7STMRotnt+tY='), default=_afd('eD0naS8/9Q=='))
    return _x9b85(bg)


def _x51eb() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('NRd7STMbqMrt+tY='), default=_afd('eDpZb1k6gg=='))
    return _x9b85(bg)


def _xc236() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('KB1zSQ8NrtfnwMbTBEszQg=='), default=_afd('eEtdFF4/8Q=='))
    return _x9b85(bg)


def _xe23c() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('MhZvWRgmt9f76/vaH0M6'), default=_afd('eD1daS48hQ=='))
    return _x9b85(bg)


def _x3a3b() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('NA1rXBkNmMjm7dDjEEY6XA=='), default=_afd('eEFab1k/gQ=='))
    return _x9b85(bg)


def _x6297() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('KxdtWDMbqMrt+tY='), default=_afd('eDonb1w6hA=='))
    return _x9b85(bg)


def _xbe0b() -> str:
    t = _xfd22()
    bg = _xa94e(t, _afd('Lx1nWDMaqNTm7Q=='), default=_afd('eElZHlVK8A=='))
    return _x9b85(bg)


def _xde11(key: str, theme_name: str):
    light = {
        _afd('Nhd7WQAcmMjm6MHO'): (_afd('eD0nalk8/g=='), _afd('eEkpbV9Nhg==')),
        _afd('Nhd7WQAcmNTm+M3f'): (_afd('eD1aal4/gQ=='), _afd('eExZGFo88g==')),
        _afd('Nhd7WQAcmNHk/sPZ'): (_afd('eD1Zalo/gQ=='), _afd('eEoqGl88hQ==')),
        _afd('Nhd7WQAcmNfq7Q=='): (_afd('eD1caik/gQ=='), _afd('eEgnFV079Q==')),
        _afd('Nhd7WQAcmNvm88vO'): (_afd('eD5Zals8gw=='), _afd('eD1eGVRJhA==')),
        _afd('Nhd7WQAcmNzs88XF'): (_afd('eD4ualk//g=='), _afd('eEssGF1M8g==')),
        _afd('Nhd7WQAcmMvw7NDZGw=='): (_afd('eD4saVQ/gQ=='), _afd('eE9cHy08gw==')),
        _afd('Nhd7WQAcmNPs5sbTF10y'): (_afd('eD4vaig/hg=='), _afd('eEhZG1pPgg==')),
        _afd('Nhd7WQAcmNXm6tfZ'): (_afd('eD5bal4//w=='), _afd('eDpaHVRMgw==')),
        _afd('Nhd7WQAcmNvm8tTTBUYiVQ=='): (_afd('eD5Zals8gw=='), _afd('eDorGV9J/g==')),
        _afd('Nhd7WQAcmMvs7tHZGEwz'): (_afd('eD1Zalo/gQ=='), _afd('eEoqGl88hQ==')),
        _afd('Nhd7WQAcmMrs/MvOEg=='): (_afd('eD5aal4/9Q=='), _afd('eEEmHS5IhQ==')),
        _afd('Nhd7WQAcmNvh/srbEw=='): (_afd('eD4qal8/gQ=='), _afd('eE5bHlQ9/g==')),
        _afd('OBdxWB4Wq+f+9srYGVgJUtP4QA=='): (_afd('eD1Zalo/gQ=='), _afd('eEoqGl88hQ==')),
        _afd('OBdxWB4Wq+f7+sfTBEs='): (_afd('eD5aal4/9Q=='), _afd('eEEmHS5IhQ==')),
        _afd('OBdxWB4Wq+f76so='): (_afd('eD1caig/8g=='), _afd('eEkpbV9Nhg==')),
        _afd('OBdxWB4Wq+f668vM'): (_afd('eD5aal4/9Q=='), _afd('eDomHS9IhA==')),
        _afd('OBdxWB4Wq+f5/sfXF0gz'): (_afd('eD5Zai48hQ=='), _afd('eDorGV9J/g==')),
        _afd('OBdxWB4Wq+f6+tDIH0ExQw=='): (_afd('eD4ualk//g=='), _afd('eEssGF1M8g==')),
        _afd('LxpAQgkO'): (_afd('eD0nalk8/g=='), _afd('eEkpbV9Nhg==')),
        _afd('LxpAQxwcqQ=='): (_afd('eD1Zalo/gQ=='), _afd('eEoqGl88hQ==')),
        _afd('LxpAXw0Pog=='): (_afd('eD1aal4/gQ=='), _afd('eExZGFo88g==')),
        _afd('LxpAXw0Poufo7A=='): (_afd('eD5Zals8gw=='), _afd('eD1eGVRJhA==')),
        _afd('LxpAWAQcqt3W7NHS'): (_afd('eD5Zai48hQ=='), _afd('eDorGV9J/g==')),
        _afd('LxpASx4Wssg='): (_afd('eDxdaS0/gg=='), _afd('eEtdFF4/8Q==')),
        _afd('LxpAWQIetdf87w=='): (_afd('eD4salg/8Q=='), _afd('eE5dG15B9w==')),
        _afd('Nhd7WQAcmN/78NHM'): (_afd('eDxdaS0/gg=='), _afd('eEtdFF4/8Q==')),
        _afd('LxpAWAQcqt3W8svTGA=='): (_afd('eD1aal4/gQ=='), _afd('eExZGFo88g==')),
        _afd('LxpASx4Qow=='): (_afd('eD1Zalo/gQ=='), _afd('eEoqGl88hQ==')),
        _afd('LxpASB4Qsd37'): (_afd('eD1aal4/gQ=='), _afd('eE4sGlo/9g==')),
    }
    dark = {
        _afd('Nhd7WQAcmMjm6MHO'): (_afd('eEhbHi1IhQ=='), _afd('eEsraF9A/g==')),
        _afd('Nhd7WQAcmNTm+M3f'): (_afd('eEkoHS1Khg=='), _afd('eDkqblg/hA==')),
        _afd('Nhd7WQAcmNHk/sPZ'): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('Nhd7WQAcmNfq7Q=='): (_afd('eEgnH19N8w=='), _afd('eE4oaVQ//g==')),
        _afd('Nhd7WQAcmNvm88vO'): (_afd('eEteHShJhQ=='), _afd('eD5bbi1O8w==')),
        _afd('Nhd7WQAcmNzs88XF'): (_afd('eEkuHVRL8A=='), _afd('eD0qaVs8hQ==')),
        _afd('Nhd7WQAcmMvw7NDZGw=='): (_afd('eEpeHClKhQ=='), _afd('eDwnblg/gg==')),
        _afd('Nhd7WQAcmNPs5sbTF10y'): (_afd('eEgtHi9L9Q=='), _afd('eE1aaS098w==')),
        _afd('Nhd7WQAcmNXm6tfZ'): (_afd('eEtdHC1Lhg=='), _afd('eD4mbVQ98w==')),
        _afd('Nhd7WQAcmNvm8tTTBUYiVQ=='): (_afd('eEteHShJhQ=='), _afd('eD5bbi1O8w==')),
        _afd('Nhd7WQAcmMvs7tHZGEwz'): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('Nhd7WQAcmMrs/MvOEg=='): (_afd('eEteHC1Jhg=='), _afd('eD5cbVk48g==')),
        _afd('Nhd7WQAcmNvh/srbEw=='): (_afd('eElaHS5NhQ=='), _afd('eDsrblk/gw==')),
        _afd('OBdxWB4Wq+f+9srYGVgJUtP4QA=='): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('OBdxWB4Wq+f7+sfTBEs='): (_afd('eEteHC1Jhg=='), _afd('eD5cbVk48g==')),
        _afd('OBdxWB4Wq+f76so='): (_afd('eEhbHi1IhQ=='), _afd('eEsraF9A/g==')),
        _afd('OBdxWB4Wq+f668vM'): (_afd('eEteHC1Jhg=='), _afd('eD5cbVk48g==')),
        _afd('OBdxWB4Wq+f5/sfXF0gz'): (_afd('eEteHShJhQ=='), _afd('eD5bbi1O8w==')),
        _afd('OBdxWB4Wq+f6+tDIH0ExQw=='): (_afd('eEkuHVRL8A=='), _afd('eD0qaVs8hQ==')),
        _afd('LxpAQgkO'): (_afd('eEhbHi1IhQ=='), _afd('eEsraF9A/g==')),
        _afd('LxpAQxwcqQ=='): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('LxpAXw0Pog=='): (_afd('eEkoHS1Khg=='), _afd('eDkqblg/hA==')),
        _afd('LxpAXw0Poufo7A=='): (_afd('eEteHShJhQ=='), _afd('eD5bbi1O8w==')),
        _afd('LxpAWAQcqt3W7NHS'): (_afd('eEteHShJhQ=='), _afd('eD5bbi1O8w==')),
        _afd('LxpASx4Wssg='): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('LxpAWQIetdf87w=='): (_afd('eElZHlVK8A=='), _afd('eEFcbV84gQ==')),
        _afd('Nhd7WQAcmN/78NHM'): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('LxpAWAQcqt3W8svTGA=='): (_afd('eEkoHS1Khg=='), _afd('eDkqblg/hA==')),
        _afd('LxpASx4Qow=='): (_afd('eEkvHllN/w=='), _afd('eEEsb1k/gw==')),
        _afd('LxpASB4Qsd37'): (_afd('eEkoHS1Khg=='), _afd('eDkqblg/hA==')),
    }
    if (theme_name or _afd('NxF4RBg=')) == _afd('PxltRw=='):
        return dark.get(key, (_afd('eEkuHVRL8A=='), _afd('eD0qaVs8hQ==')))
    return light.get(key, (_afd('eD4ualk//g=='), _afd('eEssGF1M8g==')))


_x70fc = _re.compile(_afd('BwM3TgsFod/1/sffE0EiTMniVrLfVqR9Jg=='))


def _x7cc7(template: str, fg: str, bg: str, accent: Optional[str] = None) -> str:
    if accent is None:
        accent = fg

    def _sub(m):
        key = m.group(1)
        if key == _afd('OR8='):
            return bg
        if key == _afd('PR8='):
            return fg
        if key == _afd('Oht8SQIN'):
            return accent
        if key == _afd('KAxtQwcc'):
            return fg
        return m.group(0)

    try:
        return _x70fc.sub(_sub, template)
    except Exception:
        return template


_x2bd6 = {}


def _xe667(name: str) -> str:
    cached = _x2bd6.get(name)
    if cached is not None:
        return cached
    icons_dir = _x2dba()
    template = ""
    if icons_dir:
        path = os.path.join(icons_dir, name + _afd('dQtpSw=='))
        if os.path.isfile(path):
            try:
                with open(path, _afd('KQ=='), encoding=_afd('Lgx5AVQ=')) as f:
                    template = f.read()
            except Exception:
                pass
    if not template:
        template = _x27ab.get(name, "")
    _x2bd6[name] = template
    return template


_x27ab = {
    _afd('Nhd7WQAcmMjm6MHO'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DBgLptb6+cvOGxJ0RMj3Sq7YUvlEc0ktDF1L7pj6/MXQEwdmHoKjDf3AQexPKBR+WAlR6om7v4mNRAZ0ENz/SLGJEeNONR09DB8Ntdfi+pmeDUkxTZi2V6nGXOZEdg92SBgR+pq7vYTPAl05W9+7SLTaVu5AK0U9XgMMqdyrv9fIBEA9VZf6TbPRWeJINUU9XgMMqdyroZjMF1s+EN6rBpCFAa0VLU89A1JFt9n994TYSw0bAY24Ef2DUroPblgoAllZ95i4v5WRRx52AJi5GuGbVLMddAtpS1I='),
    _afd('Nhd7WQAcmNTm+M3f'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFROgx3DAhE5fW4rYSJGhh2B5ehBOqZBKAWIVowElBWoIa1sNfKERE='),
    _afd('Nhd7WQAcmNHk/sPZ'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFTPhtrDBRE5Y2rv92BVBl0EM3/QKncDq8Qa1YqDkwRotHu99CBVB5mEprkXOCWAa8OZURvTRgR59y0vemKWBp2AY76FvOGHr8PaVgtAl5Z9Za7v5WSTgJnHoK2FvOFE78PalowElBWoIa1sNfKERE='),
    _afd('Nhd7WQAcmNfq7Q=='): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFROgx3DAhE5fW+v5HUQUNlEIngFezVAa0Te0g/HExI6oqpreyLFx12ApqmBO2UAqATdkpJGw1L54qpr4SMVh52ApekXv+bDbFROgx3DAhE5fW4q4SJABs+BJi5GuGbVLMddAtpS1I='),
    _afd('Nhd7WQAcmNvm88vO'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFROgx3DAhE5fW4q4SJGhp2BZi5GuHEUvlJexwiDiFI9Ji/84mKWBp2BpSjRe+aAa0TdUo/HExJ54ipr4SPWB46A5qlRe+aAa0TdUo/HExJ54iprIqNVh8aAYO2FemWHLMddB8hEEMKsd+3'),
    _afd('Nhd7WQAcmNzs88XF'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFCMgp8QAlZpMC0vZWOVA81SYe0Fe+WE/8ceU89A1JFt9n994TYSw0bAYi2HKuAX78PbVguAltb6Ia1sMOCSgAlRt2o'),
    _afd('Nhd7WQAcmMvw7NDZGw=='): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFCMgp8QAlZpMC0vZWOVA81SYe0Fe+WE/8ceUoxGk5W+YSm+JqAWVwgV4Q='),
    _afd('Nhd7WQAcmNPs5sbTF10y'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFTPhtrDBRE5Y2rv92BVBd0EM3/QKncDq8Qb1o/RAkQoND9ooaEVA8kSIe0Fv+bDbEOPEYjAx8PoIY='),
    _afd('Nhd7WQAcmNXm6tfZ'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFROgx3DAhE5fW4rYSJFxp2BZqmBO2UAq0Ue01pGQ1M542pr4SMVh57AYq2FKuZBuwUe00/HExJ54mpqomJDA15Doa5Q+OIHP5XPEY='),
    _afd('Nhd7WQAcmNvm8tTTBUYiVQ=='): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFTPhtrDBRE5Yyrv92BVBl0EM3/QKncDq8Qa1o/RAkQoND9ooaEVA8kSIe0FfOBEaIfZwp6TxhZv4WrpoacDxJ0CZi2U7TQR+UceUkvDkwRotHu99CBVBd0EMjuGf+FHbgDdEYjAwtH+5f66cOC'),
    _afd('Nhd7WQAcmMvs7tHZGEwz'): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFROgx3DAhE5fW8v5zQQgJkRoumBvKKD/1ALxA/SFFbiom5v53QQgJkRoumBvKKD/1ALxA/SFFbiom8v5zQQgJkRoumBvKKD6JGZUQwXxoe+Q=='),
    _afd('Nhd7WQAcmMrs/MvOEg=='): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFCMgp8QAlZpMC0vZWOVA81SYe0Fe+WE/8ceU89A1JF6N+3o8fVBEw6VZr1XOCWAr8DextmEU5I9Zqp7ZmeRQ12VtP6SOCWSOxCOB1xWBFb6Ia1sNfKERE='),
    _afd('Nhd7WQAcmNvh/srbEw=='): _afd('ZwtpS0wBqtTn7JmeHlsiQIC5C6rDRKNWaFZwXgtW9Yi5r4vPAEh0EMz/Qar2XPUceUg/HExL85i7q4aCSl0zU862XOCWAq8BIkU9HU5ZsNHt68yBVB1kEpr+QbTTW/kceUotDkwLv4WrqoacEEY6XIe0X7/TTq8OZUR4DAoQq9S0vcrTGEp0EMniVrLfVrADIB54UU5ZtMz78M/ZW1g/VM7+Gf+GEa1SLwpwRwlUq9Hn+sfdBhJ0QtXjSrmWE/5VKRd0SUEVrtbs9cvVGBJ0QtXjSrmWDbFROgx3DAhE5fW/v5zQWxx2A5qlBO6WHLMdKxlrREwd+prErISNR0dvEpWoGK3VR+UBP0U9YV1B54m/85eRRQJlHYm0C+OIQ+xVM1h7EU409YmprpfUWxZ0H4SqC7qKD6JSLR8h'),
}


def _x851d(icon_key: str) -> str:
    if not icon_key:
        return ""
    theme_name = _xb9e0()
    palette = _xde11(icon_key, theme_name)
    bg, fg = palette[0], palette[1]
    tpl = _xe667(icon_key)
    if not tpl:
        return ""
    svg = _x7cc7(tpl, fg, bg, accent=fg)
    return _x31e5(svg)


def _xf2e8(node) -> str:
    spec = getattr(node, _afd('KAh6Tw=='), None)
    sn = str(getattr(spec, _afd('NRlySQ=='), "") or "")
    mapping = {
        _afd('vuiwye3l'): _afd('Nhd7WQAcmMjm6MHO'),
        _afd('v8CyxNHV'): _afd('Nhd7WQAcmNTm+M3f'),
        _afd('vuOhy+X+'): _afd('Nhd7WQAcmNHk/sPZ'),
        _afd('FDtN'): _afd('Nhd7WQAcmNfq7Q=='),
        _afd('stqDxOXL'): _afd('Nhd7WQAcmNvm88vO'),
        _afd('vveHyeDv'): _afd('Nhd7WQAcmNvh/srbEw=='),
        _afd('vsOpxNPm'): _afd('Nhd7WQAcmNzs88XF'),
        _afd('vMuky9fm'): _afd('Nhd7WQAcmMvw7NDZGw=='),
        _afd('suyxy/fh'): _afd('Nhd7WQAcmNPs5sbTF10y'),
        _afd('ssS/ysz+'): _afd('Nhd7WQAcmNXm6tfZ'),
        _afd('vMObyfzx'): _afd('Nhd7WQAcmNvm8tTTBUYiVQ=='),
        _afd('stmlydb2'): _afd('Nhd7WQAcmMvs7tHZGEwz'),
        _afd('vsWKyeTP'): _afd('Nhd7WQAcmMrs/MvOEg=='),
    }
    return mapping.get(sn, "")


def _x66c2(node, kind: str):
    out = []
    plist = getattr(node, _afd('MhZvWRgK'), []) if kind == _afd('MhZvWRg=') else getattr(node, _afd('NA1rXBkNtA=='), [])
    if not plist:
        return out
    for i, entry in enumerate(plist):
        try:
            if isinstance(entry, tuple) and len(entry) >= 2:
                name = str(entry[0])
                port = entry[1]
            else:
                name = str(getattr(entry, _afd('NRlySQ=='), ""))
                port = entry
        except Exception:
            continue
        x_local = 0
        y_local = 0
        try:
            p = port
            if p is not None and hasattr(p, _afd('Kxds')):
                pp = p.pos()
                x_local = float(pp.x())
                y_local = float(pp.y())
        except Exception:
            pass
        try:
            connected = bool(getattr(port, _afd('Phx4SR8='), []) or [])
        except Exception:
            connected = False


        sub = ""
        try:
            if name == _afd('vsa1y+LW'):
                def _cfg_text(_cfg):
                    _mode = str(_cfg.get(_afd('ve6mydD2')) or "")
                    try:
                        _val = int(float(_cfg.get(_afd('vvij')) or 0))
                    except (TypeError, ValueError):
                        return ""
                    if _mode not in (_afd('vdS+yvnJ'), _afd('ve+pxfnG')) or _val <= 0:
                        return ""
                    _t = f"{_val}次" if _mode == _afd('vdS+yvnJ') else f"{_val}秒"
                    _term = dict(_cfg.get(_afd('vMOXysHb')) or {})
                    if _term.get(_afd('vuiwy/jR')) and _term.get(_afd('vuiSy8vJ')):
                        _t += _afd('mc/5gc4=')
                    return _t

                _texts = []
                for _cfg in [dict((getattr(node, _afd('KxltTQEK'), None) or {}).get(_afd('vsa1y+LWLxY3eBkS')) or {})] + [
                    dict((getattr(_e, _afd('KxltTQEK'), None) or {}).get(_afd('vsa1y+LWLxY3eBkS')) or {})
                    for _e in list(getattr(port, _afd('Phx4SR8='), []) or [])
                ]:
                    _t = _cfg_text(_cfg)
                    if _t and _t not in _texts:
                        _texts.append(_t)
                if _texts:
                    sub = _afd('dA==').join(_texts)
        except Exception:
            sub = ""
        out.append({

            _afd('NRlySQ=='): lport(name),
            # 显示名 (NodeCard.qml 的 portLabel 优先用它): 勾了「正则点击」时
            # 「正则」端点显示为「出口」; 上面的 name 仍是端口真名, 不改语义。
            'label': _port_label(node, name),
            _afd('MhZ7SRQ='): i,
            _afd('Iw=='): x_local,
            _afd('Ig=='): y_local,
            _afd('OBdzQx4='): _x9fb0(name, _xe23c() if kind == _afd('MhZvWRg=') else _x3a3b()),
            _afd('OBdxQgkas93t'): connected,
            _afd('KA19'): sub,
        })
        if getattr(node, "_fusion_rect", None):
            from .fusion_graph import port_data
            out[-1].update(port_data(name, port))
            if name == "负则":
                out[-1]["label"] = "未命中"
            elif name == "正则" and not node.params.get("正则点击"):
                out[-1]["label"] = "命中"
    return out


def _xf713(node):
    out = []
    try:
        for r in list(getattr(node, _afd('MhZ5QzMLqM/6'), []) or []):
            key = getattr(r, _afd('BAh+Xg0UmNPs5g=='), None)
            value = getattr(r, _afd('BB5qQAAmsdnl6sE='), getattr(r, _afd('BA5+QBkc'), ""))
            options = list(getattr(r, _afd('BBdvWAUWqcs='), None) or [])
            out.append({

                _afd('Lx1nWA=='): str(lv(value) or ""),
                _afd('MB1m'): str(key or ""),
                _afd('NAhrRQMXtA=='): options,
                _afd('MxlsbR4LqM/6'): bool(key and len(options) >= 2),
            })
    except Exception:
        pass
    return out


def _x5a41(node):
    out = []
    try:
        for index, row in enumerate(list(getattr(node, _afd('OBdyXAMKrszg8MrjBEAhQw=='), []) or [])):
            text_item = getattr(row, _afd('BAx6VBg='), None)
            text = text_item.text() if text_item is not None and hasattr(text_item, _afd('Lx1nWA==')) else str(text_item or "")
            member_card_id = ""
            try:
                member_card_id = str(getattr(row, _afd('BBV6QQ4ctefq/tbYKUYy'), "") or "").strip()
            except Exception:
                member_card_id = ""
            out.append({
                _afd('Lx1nWA=='): str(text or ""),
                _afd('MhZ7SRQ='): index,
                _afd('OhZxQxgYs9Hm8Q=='): str(getattr(row, _afd('BBlxQgMNpszg8Mo='), "") or ""),
                _afd('Nh1yTgkLhNn7++3Y'): member_card_id,
            })
    except Exception:
        pass
    return out


def _scene_relation_maps(scene):
    

    selected_nodes = set()
    try:
        sel_fn = getattr(scene, _afd('KB1zSQ8NotzA68HRBQ=='), None)
        for it in list(sel_fn() or []) if sel_fn is not None else []:
            if (hasattr(it, _afd('NRd7STMQow=='))
                    and hasattr(it, _afd('MhZvWRgK'))
                    and hasattr(it, _afd('NA1rXBkNtA=='))):
                selected_nodes.add(it)
    except Exception:
        selected_nodes = set()
    related_nodes = {}
    related_edges = set()
    if not selected_nodes:
        return related_nodes, related_edges
    for edge in list(getattr(scene, _afd('Phx4SR8='), []) or []):
        try:
            sn = getattr(getattr(edge, _afd('KAx+Xhgmt9f76w=='), None), _afd('NRd7SQ=='), None)
            en = getattr(getattr(edge, _afd('PhZ7cxwWtcw='), None), _afd('NRd7SQ=='), None)
        except Exception:
            continue
        if sn is None or en is None:
            continue
        start_sel = sn in selected_nodes
        end_sel = en in selected_nodes
        if start_sel or end_sel:
            related_edges.add(edge)
            other = en if start_sel else sn
            if other is not None:
                try:
                    related_nodes[int(getattr(other, _afd('NRd7STMQow=='), 0) or 0)] = True
                except Exception:
                    pass
    return related_nodes, related_edges


def _x80f2(node):
    try:
        if hasattr(node, _afd('MgtJRR8QpdTs')) and callable(node.isVisible):
            return bool(node.isVisible())
    except Exception:
        pass
    return True


def _xeebd(node):
    

    parts = []
    if hasattr(node, "_fusion_visual"):
        parts.append(str(node._fusion_visual))
    try:
        parts.append(str(getattr(node, _afd('BBx2XxwVpsHW8cXREw=='), "") or ""))
    except Exception:
        pass
    try:
        parts.append(str(getattr(node, _afd('OBltSDMQow=='), "") or ""))
    except Exception:
        pass
    try:
        for r in list(getattr(node, _afd('MhZ5QzMLqM/6'), []) or []):
            parts.append(str(getattr(r, _afd('BAh+Xg0UmNPs5g=='), "") or ""))
            parts.append(str(getattr(r, _afd('BB5qQAAmsdnl6sE='), getattr(r, _afd('BA5+QBkc'), "")) or ""))
            options = list(getattr(r, _afd('BBdvWAUWqcs='), None) or [])
            parts.append(str([str(o) for o in options]))
    except Exception:
        pass
    try:
        for row in list(getattr(node, _afd('OBdyXAMKrszg8MrjBEAhQw=='), []) or []):
            ti = getattr(row, _afd('BAx6VBg='), None)
            parts.append(str(ti.text() if ti is not None and hasattr(ti, _afd('Lx1nWA==')) else str(ti or "")))
            parts.append(str(getattr(row, _afd('BBlxQgMNpszg8Mo='), "") or ""))
            parts.append(str(getattr(row, _afd('BBV6QQ4ctefq/tbYKUYy'), "") or ""))
    except Exception:
        pass
    try:
        for lst in (getattr(node, _afd('MhZvWRgK'), []) or [], getattr(node, _afd('NA1rXBkNtA=='), []) or []):
            for entry in lst:
                try:
                    if isinstance(entry, tuple) and len(entry) >= 2:
                        nm = str(entry[0])
                        p = entry[1]
                    else:
                        nm = str(getattr(entry, _afd('NRlySQ=='), "") or "")
                        p = entry
                    parts.append(nm + _afd('eA==') + str(bool(getattr(p, _afd('Phx4SR8='), None) or [])))
                except Exception:
                    pass
    except Exception:
        pass
    try:
        parts.append(str(getattr(node, _afd('BBlxQgMNpszg8Mo='), "") or ""))
    except Exception:
        pass
    try:
        parts.append(_afd('ag==') if node.isVisible() else _afd('aw=='))
    except Exception:
        pass
    return _afd('Jw==').join(parts)


def _x298f(item):
    try:
        return item.scenePos()
    except Exception:
        try:
            return item.pos()
        except Exception:
            return QPointF(0.0, 0.0)


def _x5e6c(node):
    try:
        br = node.boundingRect()
        w = float(br.width())
        h = float(br.height())
        return w, h
    except Exception:
        return 0.0, 0.0


def _xf4cc(edge):
    p1 = None
    p2 = None
    effective = None
    try:
        effective = getattr(edge, _afd('BB15Sgkas9H/+vvMGV0ib8r5Vw=='), None)
    except Exception:
        effective = None

    try:
        sp = getattr(edge, _afd('KAx+Xhgmt9f76w=='), None)
        if sp is not None:
            if effective is not None:
                p1 = effective(sp)
            if p1 is None:
                p1 = sp.scenePos()
    except Exception:
        p1 = None
    try:
        ep = getattr(edge, _afd('PhZ7cxwWtcw='), None)
        if ep is not None:
            if effective is not None:
                p2 = effective(ep)
            if p2 is None:
                p2 = ep.scenePos()
        else:
            try:
                pp = edge.path().pointAtPercent(1.0)
                p2 = QPointF(float(pp.x()), float(pp.y()))
            except Exception:
                p2 = None
    except Exception:
        p2 = None
    if p1 is None:
        p1 = QPointF(0.0, 0.0)
    if p2 is None:
        p2 = QPointF(0.0, 0.0)
    return p1, p2


def _x3610(port, default: float) -> float:
    t = getattr(port, _afd('KxdtWDMNvsjs'), None)
    if t == _afd('NA1rXBkN'):
        return 1.0
    if t == _afd('MhZvWRg='):
        return -1.0
    return float(default)


def _x0578(p1, p2, start_dir_sign, end_dir_sign, grid_step=20.0, straight=False):
    p1x = float(p1.x())
    p1y = float(p1.y())
    p2x = float(p2.x())
    p2y = float(p2.y())
    dx = p2x - p1x
    dy = p2y - p1y
    abs_dx = abs(dx)
    if straight:
        handle = max(3.0, grid_step * 0.45)
        h1x = p1x + start_dir_sign * handle
        h1y = p1y
        h2x = p2x + end_dir_sign * handle
        h2y = p2y


        if (p2x - p1x) * start_dir_sign < -40.0 and abs(dy) < 40.0:
            h1y = h1y - 5.0
            h2y = h2y - 5.0
        return {
            _afd('KAxtTQUer8w='): True,
            _afd('OEln'): h1x,
            _afd('OElm'): h1y,
            _afd('OEpn'): h2x,
            _afd('OEpm'): h2y,
        }
    band = 90.0
    signed_forward = dx * start_dir_sign
    t = _x014d((band - signed_forward) / (2.0 * band), 0.0, 1.0)
    t = _xda9c(t)
    base_fwd = _x014d(abs_dx * 0.5, 65.0, 220.0)
    base_rev = _x014d(abs_dx * 0.32, 70.0, 145.0)
    base = base_fwd * (1.0 - t) + base_rev * t
    extra = (14.0 + _x014d(abs_dx * 0.05, 0.0, 18.0)) * t
    handle = _x014d((base + extra) * 1.15, 70.0, 200.0)
    tilt = _x014d(dy * 0.18, -42.0, 42.0)
    c1x = p1x + start_dir_sign * handle
    c1y = p1y + tilt
    c2x = p2x + end_dir_sign * handle
    c2y = p2y - tilt


    if signed_forward < -60.0 and abs(dy) < 40.0:
        c1y = c1y - 5.0
        c2y = c2y - 5.0
    return {
        _afd('KAxtTQUer8w='): False,
        _afd('OEln'): c1x,
        _afd('OElm'): c1y,
        _afd('OEpn'): c2x,
        _afd('OEpm'): c2y,
    }


def _xf8f7(edge, geom):
    



    try:
        eid = int(id(edge))
    except Exception:
        eid = 0
    from .fusion_graph import wire_label
    return {
        "memberLabel":wire_label(edge) if getattr(edge.start_port.node, "_fusion_panel", None) or getattr(edge.end_port.node, "_fusion_panel", None) else "",
        _afd('Mgx6QSUd'): eid,
        _afd('KAx+Xhgh'): geom[_afd('KAx+Xhgh')],
        _afd('KAx+Xhgg'): geom[_afd('KAx+Xhgg')],
        _afd('PhZ7dA=='): geom[_afd('PhZ7dA==')],
        _afd('PhZ7dQ=='): geom[_afd('PhZ7dQ==')],
        _afd('OEln'): geom[_afd('OEln')],
        _afd('OElm'): geom[_afd('OElm')],
        _afd('OEpn'): geom[_afd('OEpn')],
        _afd('OEpm'): geom[_afd('OEpm')],
        _afd('OBdzQx4='): geom[_afd('OBdzQx4=')],
        _afd('KAxtTQUer8w='): bool(geom.get(_afd('KAxtTQUer8w='), False)),
        _afd('LRFsRQ4Vog=='): True,

        _afd('Lxdv'): _x919e(edge),
    }


def _x919e(edge):
    
    try:
        return (getattr(getattr(edge, _afd('KAx+Xhgmt9f76w=='), None), _afd('NRd7SQ=='), None)
                is getattr(getattr(edge, _afd('PhZ7cxwWtcw='), None), _afd('NRd7SQ=='), None))
    except Exception:
        return False


def _xf0a1(group):
    try:
        if hasattr(group, _afd('Nhlvfgkas+zmzMfZGEo=')):
            r = getattr(group, _afd('BAp6Txg='), None)
            if r is not None:
                return group.mapRectToScene(QRectF(r))
    except Exception:
        pass
    try:
        pos = group.pos()
        rect = group.boundingRect()
        return QRectF(float(pos.x()), float(pos.y()), float(rect.width()), float(rect.height()))
    except Exception:
        return QRectF(0.0, 0.0, 0.0, 0.0)


def _x728d(group):
    try:
        c = getattr(group, _afd('OBdzQx4='), None)
        if c is None:
            return _afd('eEtdFF4/8Q==')
        if isinstance(c, QColor):
            if not c.isValid():
                return _afd('eEtdFF4/8Q==')
            return c.name()
        return str(c)
    except Exception:
        return _afd('eEtdFF4/8Q==')


def _x8948(group):
    try:
        bg = QColor(_x728d(group))
        if not bg.isValid():
            bg = QColor(_afd('eEtdFF4/8Q=='))
        lum = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
        if lum > 175:
            return _afd('eEkrHVhI8w==')
        return _afd('eD4qalk/8g==')
    except Exception:
        return _afd('eEkrHVhI8w==')


class _x16ff(QAbstractListModel):
    def __init__(self, scene, view, parent=None):
        super().__init__(parent)
        self._scene = scene
        self._view = view
        self._items = []
        self._ids = []
        self._role_names = {}
        self._roles_by_name = {}
        self._roles_by_index = {}
        self._id_to_row = {}
        self._last_refresh_token = -1
        self._relation_nodes = {}
        self._relation_edges = set()
        self._diag = None



        self._drag_frame = 0
        self._build_role_table()

    def begin_drag_update(self):
        self._drag_frame += 1
        if self._drag_frame > 0x7FFFFFFF:
            self._drag_frame = 1

    def _update_relations(self):
        





        try:
            token = self._last_refresh_token
            view = self._view
            shared = getattr(view, _afd('BAp6QDMKpNnnwMfdFUcz'), None) if view is not None else None
            if shared is not None and shared[0] == token:
                rel_nodes, rel_edges = shared[1], shared[2]
            else:
                rel_nodes, rel_edges = _scene_relation_maps(self._scene)
                if view is not None:
                    try:
                        view._rel_scan_cache = (token, rel_nodes, rel_edges)
                    except Exception:
                        pass
        except Exception:
            rel_nodes, rel_edges = {}, set()
        try:
            self._relation_nodes = rel_nodes
            self._relation_edges = rel_edges
        except Exception:
            pass

    def _emit_related_changed(self):
        for row in range(len(self._ids)):
            self._emit_data_changed(row, _afd('KR1zTRgcow=='))

    def roleNames(self):
        return dict(self._role_names)

    def _build_role_table(self):
        names = getattr(self, _afd('BCpQYCkmifnE2vc='), ())
        self._roles_by_name = {}
        self._roles_by_index = {}
        base = int(Qt.UserRole) + 1
        for i, n in enumerate(names):
            r = base + i
            self._roles_by_name[n] = r
            self._role_names[r] = n.encode(_afd('Lgx5AVQ='))
            self._roles_by_index[r] = n
            setattr(self, _afd('BCpQYCkm') + n, r)

    def _index_for_id(self, item_id):
        return self._id_to_row.get(item_id, -1)

    def _rebuild_id_to_row(self):
        self._id_to_row = {iid: i for i, iid in enumerate(self._ids)}

    def _emit_data_changed(self, row, role_name=None, role_names=None):
        _diag = self._diag
        if _diag is not None:
            _diag._n_data += 1
        if row < 0 or row >= len(self._ids):
            return
        idx = self.index(row, 0)
        if role_names is not None:
            roles = []
            for n in role_names:
                r = self._roles_by_name.get(n)
                if r is not None:
                    roles.append(r)
            if roles:
                self.dataChanged.emit(idx, idx, roles)
            else:
                self.dataChanged.emit(idx, idx)
            return
        if role_name is None:
            self.dataChanged.emit(idx, idx)
        else:
            r = self._roles_by_name.get(role_name)
            if r is None:
                self.dataChanged.emit(idx, idx)
            else:
                self.dataChanged.emit(idx, idx, [r])

    def _emit_rows_inserted(self, first, last):
        if last < first:
            return
        try:
            self.rowsInserted.emit(self.index(first, 0), first, last)
        except Exception:
            pass

    def _emit_rows_removed(self, first, last):
        if last < first:
            return
        try:
            self.rowsRemoved.emit(self.index(first, 0), first, last)
        except Exception:
            pass

    def _reset_all(self):
        self.beginResetModel()
        self._items = []
        self._ids = []
        self._id_to_row = {}
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self._ids)

    def _role_value(self, item, role_name):
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = int(index.row())
        if row < 0 or row >= len(self._items):
            return None
        item = self._items[row]
        if role == Qt.DisplayRole:
            return self._role_value(item, None)
        name = self._roles_by_index.get(role)
        if name is None:
            return None
        return self._role_value(item, name)


class NodeListModel(_x16ff):
    _ROLE_NAMES = (
        _afd('Mgx6QSUd'), _afd('Iw=='), _afd('Ig=='), _afd('LBF7WAQ='), _afd('Mx12SwQN'), _afd('LxFrQAk='), _afd('OBltSCUd'),
        _afd('KAh6TyIYqt0='), _afd('MhtwQj8Wssrq+g=='), _afd('MhtwQi8Wq9f7'), _afd('KB1zSQ8Notw='), _afd('NxdoaAkNptHl'), _afd('KQ1xQgUXoA=='),
        _afd('MhZvWRgK'), _afd('NA1rXBkNtA=='), _afd('KRdoXw=='), _afd('Nh1yTgkLtA=='), _afd('OhZxQxgYs9Hm8Q=='), _afd('LRFsRQ4Vog=='),
        _afd('KR1zTRgcow=='), _afd('KBZ+XDwWtcw='), _afd('Nh1tSwktpsru+tA='), _afd('Pwp+SwsQqd8='),
        # 「抬到最上层」: 选中的卡片, 以及**被选中编组里的全部卡片** (见 card 的 z)。
        "raised",
        "fusionFace",
    )

    def __init__(self, scene, view, parent=None):
        super().__init__(scene, view, parent)
        self._icon_cache = {}
        self._snap_ports = {}
        # 被选中编组(含嵌套)里的卡片 id: 它们要跟着编组一起抬到最上层。
        self._raised_nodes = set()

    def _collect_items(self):
        out = []
        scene = self._scene
        if scene is None:
            return out
        for nid, node in list(getattr(scene, _afd('NRd7SR8='), {}).items()):
            try:
                out.append((int(nid), node))
            except Exception:
                continue
        out.sort(key=lambda x: x[0])
        return out

    def refresh_from_scene(self, token: int):
        if token == self._last_refresh_token:
            return
        self._last_refresh_token = token
        self._update_relations()
        current = self._collect_items()
        current_ids = [t[0] for t in current]
        prev_ids = list(self._ids)
        sig_cache = getattr(self, _afd('BBx+WA0mtNHu7A=='), None)
        if sig_cache is None:
            self._data_sigs = {}
            sig_cache = self._data_sigs
        if current_ids == prev_ids:
            self._items = [t[1] for t in current]


            for i, (nid, node) in enumerate(current):
                sig = _xeebd(node)
                if sig_cache.get(nid) != sig:
                    sig_cache[nid] = sig
                    self._emit_data_changed(i)
            return
        sig_cache.clear()
        new_set = set(current_ids)
        removed = []
        i = 0
        while i < len(self._ids):
            if self._ids[i] not in new_set:
                removed.append(i)
                i += 1
            else:
                i += 1
        for ridx in reversed(removed):
            self.beginRemoveRows(QModelIndex(), ridx, ridx)
            del self._ids[ridx]
            del self._items[ridx]
            self.endRemoveRows()
        for idx_after_removal, (nid, node) in enumerate(current):
            try:
                cur = self._ids.index(nid)
            except ValueError:
                sig_cache[nid] = _xeebd(node)
                self.beginInsertRows(QModelIndex(), idx_after_removal, idx_after_removal)
                self._ids.insert(idx_after_removal, nid)
                self._items.insert(idx_after_removal, node)
                self.endInsertRows()
            else:
                self._items[cur] = node
                self._emit_data_changed(cur)
        self._rebuild_id_to_row()

    def _collect_raised_node_ids(self):
        """被选中编组(连同嵌套子编组)里的**全部卡片** id。

        选中一张卡片时它会被抬到最上层 (NodeCard.qml 的 z); 选中一个编组时,
        编组外框和它里面的卡片要一起抬上去 —— 否则框在最上层、卡片还在下面,
        被别的卡片压住的样子很怪。
        """
        out = set()
        scene = self._scene
        if scene is None:
            return out
        for group in list(getattr(scene, "groups", {}).values()):
            try:
                if not group.isSelected():
                    continue
            except Exception:
                continue
            try:
                fn = getattr(group, "_all_descendant_node_ids", None)
                ids = fn() if callable(fn) else set(getattr(group, "child_node_ids", set()) or set())
            except Exception:
                ids = set(getattr(group, "child_node_ids", set()) or set())
            for nid in ids:
                try:
                    out.add(int(nid))
                except Exception:
                    continue
        return out

    def _update_relations(self):
        super()._update_relations()
        try:
            self._raised_nodes = self._collect_raised_node_ids()
        except Exception:
            self._raised_nodes = set()

    def _role_value(self, node, role_name):
        if role_name == "fusionFace":
            return getattr(node, "_fusion_visual", {})
        if role_name in (None, _afd('Mgx6QSUd')):
            try:
                return int(getattr(node, _afd('NRd7STMQow=='), 0) or 0)
            except Exception:
                return 0
        if role_name == _afd('Iw=='):
            try:
                node_id = int(getattr(node, _afd('NRd7STMQow=='), 0) or 0)
                preview = getattr(self._view, _afd('BBZwSAkmt8rs6c3ZAXAmX8n/ULTbXf4='), {}).get(node_id)
                return float(preview.x()) if preview is not None else float(_x298f(node).x())
            except Exception:
                return 0.0
        if role_name == _afd('Ig=='):
            try:
                node_id = int(getattr(node, _afd('NRd7STMQow=='), 0) or 0)
                preview = getattr(self._view, _afd('BBZwSAkmt8rs6c3ZAXAmX8n/ULTbXf4='), {}).get(node_id)
                return float(preview.y()) if preview is not None else float(_x298f(node).y())
            except Exception:
                return 0.0
        if role_name == _afd('LBF7WAQ='):
            try:
                return _x5e6c(node)[0]
            except Exception:
                return 0.0
        if role_name == _afd('Mx12SwQN'):
            try:
                return _x5e6c(node)[1]
            except Exception:
                return 0.0
        if role_name == _afd('LxFrQAk='):
            try:
                et = node.effective_title()
                if et:
                    return str(et)
            except Exception:
                pass
            dn = str(getattr(node, _afd('BBx2XxwVpsHW8cXREw=='), "") or "")
            if not dn:
                dn = str(getattr(getattr(node, _afd('KAh6Tw=='), None), _afd('NRlySQ=='), "") or "")
            return dn
        if role_name == _afd('OBltSCUd'):
            try:
                return str(getattr(node, _afd('OBltSDMQow=='), "") or "")
            except Exception:
                return ""
        if role_name == _afd('KAh6TyIYqt0='):
            try:
                return str(getattr(getattr(node, _afd('KAh6Tw=='), None), _afd('NRlySQ=='), "") or "")
            except Exception:
                return ""
        if role_name == _afd('MhtwQj8Wssrq+g=='):
            if getattr(node, "_fusion_rect", None):
                from .fusion_graph import glyph
                return glyph(node.spec.name)
            key = _xf2e8(node)
            if not key:
                return ""
            cached = self._icon_cache.get(key)
            if cached is None:
                cached = _x851d(key)
                self._icon_cache[key] = cached
            return cached
        if role_name == _afd('MhtwQi8Wq9f7'):

            key = _xf2e8(node)
            if not key:
                return ""
            try:
                return _xde11(key, _xb9e0())[1]
            except Exception:
                return ""
        if role_name == _afd('KB1zSQ8Notw='):
            try:
                return bool(node.isSelected())
            except Exception:
                return False
        if role_name == _afd('NxdoaAkNptHl'):
            try:
                return bool(getattr(self._scene, _afd('Nxdocwgcs9ng8w=='), False))
            except Exception:
                return False
        if role_name == _afd('KQ1xQgUXoA=='):
            try:
                plan_ids = {str(v) for v in (getattr(self._scene, _afd('BApqQgIQqd/W78jdGHA4X97ze7TQQA=='), None) or set())}
                card_ids = {str(v) for v in (getattr(self._scene, _afd('BApqQgIQqd/W78jdGHA1Ucjye7TQQA=='), None) or set())}
                return str(getattr(node, _afd('NRd7STMQow=='), 0) or 0) in plan_ids or str(getattr(node, _afd('OBltSDMQow=='), "") or "") in card_ids
            except Exception:
                return False
        if role_name == _afd('MhZvWRgK'):
            return _x66c2(node, _afd('MhZvWRg='))
        if role_name == _afd('NA1rXBkNtA=='):
            return _x66c2(node, _afd('NA1rXBkN'))
        if role_name == _afd('KRdoXw=='):
            return _xf713(node)
        if role_name == _afd('Nh1yTgkLtA=='):
            return _x5a41(node)
        if role_name == _afd('OhZxQxgYs9Hm8Q=='):
            return str(getattr(node, _afd('BBlxQgMNpszg8Mo='), "") or "")
        if role_name == _afd('LRFsRQ4Vog=='):
            try:
                return _x80f2(node)
            except Exception:
                return True
        if role_name == _afd('KR1zTRgcow=='):
            try:
                return bool(self._relation_nodes.get(int(getattr(node, _afd('NRd7STMQow=='), 0) or 0), False))
            except Exception:
                return False
        if role_name == _afd('KBZ+XDwWtcw='):
            try:
                return self._snap_ports.get(int(getattr(node, _afd('NRd7STMQow=='), 0) or 0), -1)
            except Exception:
                return -1
        if role_name == _afd('Nh1tSwktpsru+tA='):
            try:
                return bool(getattr(self._scene, _afd('BBxtTQsmo8rm7/vIF10xVc7JSrLQVg=='), None) is node)
            except Exception:
                return False
        if role_name == _afd('Pwp+SwsQqd8='):
            try:
                active = getattr(self._view, _afd('BBZwSAkmo8ro+PvdFVs/Rt/JTbk='), None)
                return active is not None and int(active) == int(getattr(node, _afd('NRd7STMQow=='), 0))
            except Exception:
                return False
        if role_name == "raised":
            # 选中的卡片自己抬起来; 被选中编组里的卡片也跟着抬 (与编组外框一起)。
            try:
                if node.isSelected():
                    return True
            except Exception:
                pass
            try:
                return int(getattr(node, "node_id", 0) or 0) in getattr(self, "_raised_nodes", set())
            except Exception:
                return False
        return None

    def touch_position(self, item_id):
        row = self._index_for_id(int(item_id))
        if row >= 0:
            self._emit_data_changed(row, role_names=[_afd('Iw=='), _afd('Ig==')])

    def touch_selections(self):
        self._update_relations()
        for r in range(len(self._ids)):
            # 一次把三样都通知到 (选中态 / 关联高亮 / 抬到最上层)。
            self._emit_data_changed(r, role_names=[_afd('KB1zSQ8Notw='), _afd('KR1zTRgcow=='), "raised"])

    def set_snap_ports(self, port_map):
        
        try:
            changed = set(self._snap_ports) | set(port_map or {})
            self._snap_ports = {int(k): int(v) for k, v in (port_map or {}).items()}
            for node_id in changed:
                row = self._index_for_id(int(node_id))
                if row >= 0:
                    self._emit_data_changed(row, _afd('KBZ+XDwWtcw='))
        except Exception:
            pass


class EdgeListModel(_x16ff):
    _ROLE_NAMES = (
        _afd('Mgx6QSUd'), _afd('KAx+Xhgh'), _afd('KAx+Xhgg'), _afd('PhZ7dA=='), _afd('PhZ7dQ=='),
        _afd('OEln'), _afd('OElm'), _afd('OEpn'), _afd('OEpm'),
        _afd('OBdzQx4='), _afd('KB1zSQ8Notw='), _afd('OhtrRRoc'), _afd('LRFsRQ4Vog=='), _afd('KAxtTQUer8w='),
    )

    def _collect_items(self):
        out = []
        scene = self._scene
        if scene is None:
            return out
        for edge in list(getattr(scene, _afd('Phx4SR8='), []) or []):
            try:
                eid = id(edge)
                out.append((eid, edge))
            except Exception:
                continue
        return out

    def refresh_from_scene(self, token: int):
        if token == self._last_refresh_token:
            return
        self._last_refresh_token = token
        self._update_relations()
        current = self._collect_items()
        current_ids = [t[0] for t in current]
        prev_ids = list(self._ids)
        if current_ids == prev_ids:
            self._items = [t[1] for t in current]
            return
        new_set = set(current_ids)
        i = 0
        while i < len(self._ids):
            if self._ids[i] not in new_set:
                self.beginRemoveRows(QModelIndex(), i, i)
                del self._ids[i]
                del self._items[i]
                self.endRemoveRows()
            else:
                i += 1
        for idx_new, (eid, edge) in enumerate(current):
            try:
                cur = self._ids.index(eid)
            except ValueError:
                self.beginInsertRows(QModelIndex(), idx_new, idx_new)
                self._ids.insert(idx_new, eid)
                self._items.insert(idx_new, edge)
                self.endInsertRows()
            else:
                self._items[cur] = edge
                self._emit_data_changed(cur)
        self._rebuild_id_to_row()

    def _edge_straight_mode(self):
        try:
            return bool(getattr(self._scene, _afd('Phx4STMKs8ro9sPUAg=='), False))
        except Exception:
            return False

    def _grid_step(self):
        try:
            v = getattr(self._scene, _afd('PAp2SDMKs935'), 20)
            return float(v if v else 20)
        except Exception:
            return 20.0

    def _compute_edge_geometry(self, edge, frame=None):
        











        if frame is None:
            frame = self._drag_frame
        try:
            p1, p2 = _xf4cc(edge)
        except Exception:
            p1 = QPointF(0.0, 0.0)
            p2 = QPointF(0.0, 0.0)
        try:
            previews = getattr(self._view, _afd('BBZwSAkmt8rs6c3ZAXAmX8n/ULTbXf4='), {}) or {}
            start_node = getattr(getattr(edge, _afd('KAx+Xhgmt9f76w=='), None), _afd('NRd7SQ=='), None)
            end_node = getattr(getattr(edge, _afd('PhZ7cxwWtcw='), None), _afd('NRd7SQ=='), None)
            start_id = int(getattr(start_node, _afd('NRd7STMQow=='), 0) or 0)
            end_id = int(getattr(end_node, _afd('NRd7STMQow=='), 0) or 0)



            start_overridden = bool(getattr(edge, _afd('BAhwXhgmt9f6wMvKE10kWd7z'), {}).get(getattr(edge, _afd('KAx+Xhgmt9f76w=='), None)))
            end_overridden = bool(getattr(edge, _afd('BAhwXhgmt9f6wMvKE10kWd7z'), {}).get(getattr(edge, _afd('PhZ7cxwWtcw='), None)))





            child_node_ids = getattr(self._view, _afd('BB9tQxkJmNz7/sPjFUc/XN7JSrLQVtJIPws='), None) or set()
            top_collapsed = bool(getattr(getattr(self._scene, _afd('BB9tQxkJmNz7/sPjAk4kV9/i'), None), _afd('BBtwQAAYt8vs+w=='), False))
            start_needs_delta = (not start_overridden) or (
                start_overridden and start_id in child_node_ids and not top_collapsed
            )
            end_needs_delta = (not end_overridden) or (
                end_overridden and end_id in child_node_ids and not top_collapsed
            )
            if start_id in previews and start_needs_delta:
                base = _x298f(start_node)
                delta = previews[start_id] - base
                p1 = p1 + delta
            if end_id in previews and end_needs_delta:
                base = _x298f(end_node)
                delta = previews[end_id] - base
                p2 = p2 + delta
        except Exception:
            pass
        panels=self._view.port_panels
        if panels and panels.active:
            p1=panels.anchor(edge.start_port,p1)
            p2=panels.anchor(edge.end_port,p2)
        start_sign = _x3610(getattr(edge, _afd('KAx+Xhgmt9f76w=='), None), 1.0)
        ep = getattr(edge, _afd('PhZ7cxwWtcw='), None)
        end_sign = -start_sign
        if ep is not None:
            end_sign = _x3610(ep, -start_sign)
            if start_sign == end_sign:
                end_sign = -start_sign
        extras = _x0578(
            p1, p2, start_sign, end_sign,
            grid_step=self._grid_step(),
            straight=self._edge_straight_mode(),
        )
        name = ""
        try:
            sp = getattr(edge, _afd('KAx+Xhgmt9f76w=='), None)
            name = getattr(sp, _afd('NRlySQ=='), "") if sp is not None else ""
            color = _x9fb0(str(name or ""), _xc236())
        except Exception:
            color = _xc236()

        try:
            if hasattr(edge, _afd('MgtJRR8QpdTs')) and callable(edge.isVisible):
                visible = bool(edge.isVisible())
            else:
                visible = True
        except Exception:
            visible = True

        try:
            straight = bool(extras.get(_afd('KAxtTQUer8w='), False))
        except Exception:
            straight = False
        if self._view._fusion:
            from .fusion_graph import bundled, connection_style
            color = connection_style(p1, p2, name, extras)
            if visible and bundled(edge) and not edge.isSelected():
                tools = getattr(self._view, "_af_connections", None)
                visible = bool(tools and (tools.directionActive or tools.highlights(edge)))
        return {
            _afd('KAx+Xhgh'): float(p1.x()),
            _afd('KAx+Xhgg'): float(p1.y()),
            _afd('PhZ7dA=='): float(p2.x()),
            _afd('PhZ7dQ=='): float(p2.y()),
            _afd('OEln'): float(extras["c1x"]),
            _afd('OElm'): float(extras["c1y"]),
            _afd('OEpn'): float(extras["c2x"]),
            _afd('OEpm'): float(extras["c2y"]),
            _afd('KAxtTQUer8w='): straight,
            _afd('LRFsRQ4Vog=='): visible,
            _afd('OBdzQx4='): str(color),
        }

    def _role_value(self, edge, role_name):
        if role_name in (None, _afd('Mgx6QSUd')):
            try:
                return int(id(edge))
            except Exception:
                return 0
        if role_name in (_afd('KAx+Xhgh'), _afd('KAx+Xhgg'), _afd('PhZ7dA=='), _afd('PhZ7dQ=='), _afd('OEln'), _afd('OElm'), _afd('OEpn'), _afd('OEpm')):
            frame = self._drag_frame
            cache = getattr(edge, _afd('BB96QwEmpNnq98E='), None)
            if cache is not None and cache[0] == frame:
                p1, p2, c1x, c1y, c2x, c2y = cache[1], cache[2], cache[3], cache[4], cache[5], cache[6]
            else:
                geom = self._compute_edge_geometry(edge, frame)
                if geom is None:
                    return 0.0
                p1 = QPointF(geom[_afd('KAx+Xhgh')], geom[_afd('KAx+Xhgg')])
                p2 = QPointF(geom[_afd('PhZ7dA==')], geom[_afd('PhZ7dQ==')])
                c1x = geom[_afd('OEln')]
                c1y = geom[_afd('OElm')]
                c2x = geom[_afd('OEpn')]
                c2y = geom[_afd('OEpm')]
                try:
                    edge._geom_cache = (frame, p1, p2, c1x, c1y, c2x, c2y)
                except Exception:
                    pass
            if role_name == _afd('KAx+Xhgh'):
                return float(p1.x())
            if role_name == _afd('KAx+Xhgg'):
                return float(p1.y())
            if role_name == _afd('PhZ7dA=='):
                return float(p2.x())
            if role_name == _afd('PhZ7dQ=='):
                return float(p2.y())
            if role_name == _afd('OEln'):
                return c1x
            if role_name == _afd('OElm'):
                return c1y
            if role_name == _afd('OEpn'):
                return c2x
            if role_name == _afd('OEpm'):
                return c2y
        if role_name == _afd('OBdzQx4='):
            try:
                sp = getattr(edge, _afd('KAx+Xhgmt9f76w=='), None)
                name = ""
                if sp is not None:
                    name = getattr(sp, _afd('NRlySQ=='), "") or ""
                return _x9fb0(str(name), _xc236())
            except Exception:
                return _xc236()
        if role_name == _afd('KB1zSQ8Notw='):
            try:
                return bool(edge.isSelected())
            except Exception:
                return False
        if role_name == _afd('OhtrRRoc'):
            try:
                active = set(getattr(self._scene, _afd('BBR+XxgmodTm6PvZEkgzQw=='), None) or set())
                return bool(getattr(self._scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False)) and edge in active
            except Exception:
                return False
        if role_name == _afd('LRFsRQ4Vog=='):
            try:
                if hasattr(edge, _afd('MgtJRR8QpdTs')) and callable(edge.isVisible):
                    return bool(edge.isVisible())
            except Exception:
                pass
            return True
        if role_name == _afd('KAxtTQUer8w='):
            try:
                return self._edge_straight_mode()
            except Exception:
                return False
        return None



    _GEOMETRY_ROLE_NAMES = (_afd('KAx+Xhgh'), _afd('KAx+Xhgg'), _afd('PhZ7dA=='), _afd('PhZ7dQ=='), _afd('OEln'), _afd('OElm'), _afd('OEpn'), _afd('OEpm'))

    def _emit_data_changed(self, row, role_name=None, role_names=None):







        if 0 <= row < len(self._items):
            should_invalidate_geom = (
                role_name is None
                or (role_names is not None and any(
                    n in self._GEOMETRY_ROLE_NAMES for n in role_names
                ))
            )
            if should_invalidate_geom:
                try:
                    edge = self._items[row]
                    if edge is not None:
                        if hasattr(edge, _afd('BB96QwEmpNnq98E=')):
                            del edge._geom_cache
                        if hasattr(edge, _afd('BBl5cwscqNU=')):
                            del edge._af_geom
                except Exception:
                    pass
        super()._emit_data_changed(row, role_name, role_names)

    def touch_edge(self, edge_or_id):
        row = -1
        try:
            eid = int(edge_or_id)
            row = self._id_to_row.get(eid, -1)
            if row < 0:

                pass
        except Exception:
            e = edge_or_id
            if e is not None:
                row = self._id_to_row.get(id(e), -1)
                if row < 0:
                    for i, it in enumerate(self._items):
                        if it is e:
                            row = i
                            break
        if row >= 0:
            self._emit_data_changed(row, role_names=list(self._GEOMETRY_ROLE_NAMES))

    def touch_selections(self):
        self._update_relations()
        for r in range(len(self._ids)):
            self._emit_data_changed(r, _afd('KB1zSQ8Notw='))


class GroupListModel(_x16ff):
    _ROLE_NAMES = (
        _afd('Mgx6QSUd'), _afd('Iw=='), _afd('Ig=='), _afd('LBF7WAQ='), _afd('Mx12SwQN'), _afd('NRlySQ=='),
        _afd('OBdzQx4='), _afd('Lx1nWC8Wq9f7'), _afd('KB1zSQ8Notw='), _afd('OBdzQA0JtN3t'), _afd('KxdtWC0XpNDm7dc='),
        _afd('PwpwXDgYtd/s6w=='), _afd('NxdoaAkNptHl'),
    )

    def _collect_items(self):
        out = []
        scene = self._scene
        if scene is None:
            return out
        groups = getattr(scene, _afd('PApwWRwK'), None) or {}
        for gid, g in list(groups.items()):
            try:
                out.append((str(gid), g))
            except Exception:
                continue
        return out

    def refresh_from_scene(self, token: int):
        if token == self._last_refresh_token:
            return
        self._last_refresh_token = token
        current = self._collect_items()
        current_ids = [t[0] for t in current]
        prev_ids = list(self._ids)
        if current_ids == prev_ids:
            self._items = [t[1] for t in current]
            return
        new_set = set(current_ids)
        i = 0
        while i < len(self._ids):
            if self._ids[i] not in new_set:
                self.beginRemoveRows(QModelIndex(), i, i)
                del self._ids[i]
                del self._items[i]
                self.endRemoveRows()
            else:
                i += 1
        for idx_new, (gid, g) in enumerate(current):
            try:
                cur = self._ids.index(gid)
            except ValueError:
                self.beginInsertRows(QModelIndex(), idx_new, idx_new)
                self._ids.insert(idx_new, gid)
                self._items.insert(idx_new, g)
                self.endInsertRows()
            else:
                self._items[cur] = g
                self._emit_data_changed(cur)
        self._rebuild_id_to_row()

    def _role_value(self, group, role_name):
        if role_name in (None, _afd('Mgx6QSUd')):
            try:
                return str(getattr(group, _afd('PApwWRwmrtw='), ""))
            except Exception:
                return ""
        actual_rect = QRectF(0.0, 0.0, 0.0, 0.0)
        try:
            if hasattr(group, _afd('Nhlvfgkas+zmzMfZGEo=')):
                r = getattr(group, _afd('BAp6Txg='), None)
                if r is not None:
                    actual_rect = group.mapRectToScene(QRectF(r))
        except Exception:
            pass
        rect = actual_rect


        try:
            gid = str(getattr(group, _afd('PApwWRwmrtw='), ""))
            preview = getattr(self._view, _afd('BB9tQxkJmMj7+tLVE1gJQNXlTandXONS'), {}).get(gid)
            if preview is not None:
                rect = QRectF(
                    float(actual_rect.x()) + float(preview.x()),
                    float(actual_rect.y()) + float(preview.y()),
                    float(actual_rect.width()),
                    float(actual_rect.height()),
                )
        except Exception:
            pass
        if role_name == _afd('Iw=='):
            return float(rect.x())
        if role_name == _afd('Ig=='):
            return float(rect.y())
        if role_name == _afd('LBF7WAQ='):
            return float(rect.width())
        if role_name == _afd('Mx12SwQN'):
            return float(rect.height())
        if role_name == _afd('NRlySQ=='):
            return str(getattr(group, _afd('NRlySQ=='), "") or "")
        if role_name == _afd('OBdzQx4='):
            return _x728d(group)
        if role_name == _afd('Lx1nWC8Wq9f7'):
            return _x8948(group)
        if role_name == _afd('KB1zSQ8Notw='):
            try:
                return bool(group.isSelected())
            except Exception:
                return False
        if role_name == _afd('PwpwXDgYtd/s6w=='):
            try:
                return bool(getattr(self._view, _afd('BBxtTQsmo8rm7/vIF10xVc7JQ6/bRv0='), None) is group)
            except Exception:
                return False
        if role_name == _afd('OBdzQA0JtN3t'):
            try:
                fn = getattr(group, _afd('MgtATwMVq9n57MHY'), None)
                if fn is not None and callable(fn):
                    return bool(fn())
            except Exception:
                pass
            return bool(getattr(group, _afd('BBtwQAAYt8vs+w=='), False))
        if role_name == _afd('NxdoaAkNptHl'):
            try:
                return bool(getattr(self._scene, _afd('Nxdocwgcs9ng8w=='), False))
            except Exception:
                return False
        if role_name == _afd('KxdtWC0XpNDm7dc='):


            try:
                collapsed = bool(getattr(group, _afd('BBtwQAAYt8vs+w=='), False))
                anchors = getattr(group, _afd('BBtwQAAYt8vs+/vMGV0ib9v4R7XbQf4='), None) or []
                if not collapsed or not anchors:
                    return []
                out = []


                rx = float(actual_rect.x())
                ry = float(actual_rect.y())
                for port, idx, color in anchors:
                    try:
                        sp = group._collapsed_anchor_scene_pos(idx, len(anchors))
                        col = QColor(color) if color is not None else QColor(_afd('eEtdFF4/8Q=='))
                        if not col.isValid():
                            col = QColor(_afd('eEtdFF4/8Q=='))
                        out.append({
                            _afd('Iw=='): float(sp.x()) - rx,
                            _afd('Ig=='): float(sp.y()) - ry,
                            _afd('OBdzQx4='): _x9b85(col),
                        })
                    except Exception:
                        continue
                return out
            except Exception:
                return []
        return None

    def touch_group(self, group_id):
        row = self._index_for_id(str(group_id))
        if row >= 0:
            self._emit_data_changed(row, role_names=[_afd('Iw=='), _afd('Ig=='), _afd('LBF7WAQ='), _afd('Mx12SwQN'), _afd('KB1zSQ8Notw=')])


class _x1f55:
    def __init__(self, screen_pos: QPoint, scene_pos: QPointF, accept=True):
        self._screen_pos = QPoint(int(screen_pos.x()), int(screen_pos.y()))
        self._scene_pos = QPointF(scene_pos)
        self._accepted = accept

    def accept(self):
        self._accepted = True

    def ignore(self):
        self._accepted = False

    def isAccepted(self):
        return self._accepted

    def screenPos(self):
        return QPoint(self._screen_pos.x(), self._screen_pos.y())

    def globalPos(self):
        return self.screenPos()

    def scenePos(self):
        return QPointF(self._scene_pos.x(), self._scene_pos.y())

    def pos(self):
        return self.scenePos()


class CanvasBridge(QObject):
    nodeModelChanged = Signal()
    edgeModelChanged = Signal()
    groupModelChanged = Signal()
    transformChanged = Signal()




    zoomChanged = Signal()
    themeChanged = Signal()
    gridChanged = Signal()
    engineLockChanged = Signal()
    pendingEdgeChanged = Signal()
    portPanelsChanged = Signal()

    @Property("QVariantList",notify=portPanelsChanged)
    def portPanels(self):
        panels=self._view.port_panels
        return list(panels.active) if panels else []

    @Slot(int)
    def togglePorts(self,node_id):
        if self._view.port_panels:
            self._view.port_panels.toggle(node_id)
    requestedContextMenu = Signal(_afd('Ci5+XgUYqcw='))
    requestedGroupMenu = Signal(_afd('Ci5+XgUYqcw='), _afd('Ci5+XgUYqcw='))
    requestedCanvasMenu = Signal(_afd('Ci5+XgUYqcw='))
    overlayTextRequested = Signal(str, int)
    highlightToast = Signal(str)
    requestResize = Signal()
    dragStateChanged = Signal()


    panStateChanged = Signal()


    breathNeedChanged = Signal()


    edgePaintDataChanged = Signal()


    runtimeStateChanged = Signal()

    uiFontScaleChanged = Signal()

    def __init__(self, view):
        super().__init__()
        self._view = view
        self._zoom = 1.0
        self._panX = 0.0
        self._panY = 0.0
        self._theme = _xb9e0()
        self._gridEnabled = True
        self._gridStep = 20.0

        self._lowDetailThreshold = SCALE_BASE * 0.8
        self._engineLocked = False
        self._pending_edge = {}
        self._node_model = None
        self._edge_model = None
        self._group_model = None
        self._drag_active = False
        self._pan_active = False
        self._breath_need_count = 0
        self._uiFontScale = 1.0

    def set_models(self, node_model, edge_model, group_model):
        self._node_model = node_model
        self._edge_model = edge_model
        self._group_model = group_model



        try:
            if edge_model is not None:
                edge_model.rowsInserted.connect(self._emit_edge_model_changed)
                edge_model.rowsRemoved.connect(self._emit_edge_model_changed)
                edge_model.modelReset.connect(self._emit_edge_model_changed)
        except Exception:
            pass

    def _emit_edge_model_changed(self, *args, **kwargs):
        try:
            self.edgeModelChanged.emit()
        except Exception:
            pass

    def _emit_property(self, sig_name):
        try:
            sig = getattr(self, sig_name)
            sig.emit()
        except Exception:
            pass

    @Property(QObject, notify=nodeModelChanged)
    def nodeModel(self):
        return self._node_model

    @Property(QObject, notify=edgeModelChanged)
    def edgeModel(self):
        return self._edge_model

    @Property(QObject, notify=groupModelChanged)
    def groupModel(self):
        return self._group_model

    def _get_runtime_active(self):


        try:
            scene = getattr(self._view, _afd('BAt8SQIc'), None)
            return bool(getattr(scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False))
        except Exception:
            return False

    runtimeActive = Property(bool, _get_runtime_active, notify=runtimeStateChanged)

    @Slot(result=_afd('Ci5+XgUYqcw='))
    def runtimeEdges(self):
        










        try:
            scene = getattr(self._view, _afd('BAt8SQIc'), None)
            if scene is None:
                return []
            if not bool(getattr(scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False)):
                return []
            plan_ids = {str(v) for v in (getattr(scene, _afd('BApqQgIQqd/W78jdGHA4X97ze7TQQA=='), None) or set())}
            if not plan_ids:
                return []
            edge_model = getattr(self._view, _afd('BB17Swkmqtft+sg='), None)
            if edge_model is None:
                return []
            out = []
            for edge in list(getattr(edge_model, _afd('BBFrSQEK'), []) or []):
                try:
                    sp = getattr(edge, _afd('KAx+Xhgmt9f76w=='), None)
                    ep = getattr(edge, _afd('PhZ7cxwWtcw='), None)
                except Exception:
                    sp = ep = None
                if sp is None or ep is None:
                    continue
                try:
                    sp_nid = str(getattr(getattr(sp, _afd('NRd7SQ=='), None), _afd('NRd7STMQow=='), "") or "")
                    ep_nid = str(getattr(getattr(ep, _afd('NRd7SQ=='), None), _afd('NRd7STMQow=='), "") or "")
                except Exception:
                    sp_nid = ep_nid = ""
                if not ((sp_nid and sp_nid in plan_ids) or (ep_nid and ep_nid in plan_ids)):
                    continue
                try:
                    geom = edge_model._compute_edge_geometry(edge)
                except Exception:
                    geom = None
                if geom is None or not geom.get(_afd('LRFsRQ4Vog=='), True):
                    continue
                out.append(_xf8f7(edge, geom))
            return out
        except Exception:
            return []

    def _get_zoom(self):
        return self._zoom

    def _set_zoom(self, value):
        try:
            v = float(value)
        except Exception:
            v = 1.0
        if abs(v - self._zoom) < 1e-9:
            return
        self._zoom = v



        self._emit_property(_afd('IRdwQS8Rptbu+sA='))
        self._emit_property(_afd('Lwp+Qh8fqMrk3MzdGEgzVA=='))

    zoom = Property(float, _get_zoom, _set_zoom, notify=zoomChanged)

    def _get_panX(self):
        return self._panX

    def _set_panX(self, value):
        try:
            v = float(value)
        except Exception:
            v = 0.0
        if abs(v - self._panX) < 1e-9:
            return
        self._panX = v
        self._emit_property(_afd('Lwp+Qh8fqMrk3MzdGEgzVA=='))

    panX = Property(float, _get_panX, _set_panX, notify=transformChanged)

    def _get_panY(self):
        return self._panY

    def _set_panY(self, value):
        try:
            v = float(value)
        except Exception:
            v = 0.0
        if abs(v - self._panY) < 1e-9:
            return
        self._panY = v
        self._emit_property(_afd('Lwp+Qh8fqMrk3MzdGEgzVA=='))

    panY = Property(float, _get_panY, _set_panY, notify=transformChanged)

    def _get_theme(self):
        return self._theme

    def _set_theme(self, value):
        s = str(value or _afd('NxF4RBg='))
        if s == self._theme:
            return
        self._theme = s
        self._emit_property(_afd('LxB6QQk6r9nn+MHY'))

    theme = Property(str, _get_theme, _set_theme, notify=themeChanged)

    def _get_grid_enabled(self):
        return bool(self._gridEnabled)

    def _set_grid_enabled(self, value):
        b = bool(value)
        if b == self._gridEnabled:
            return
        self._gridEnabled = b
        self._emit_property(_afd('PAp2SC8Rptbu+sA='))

    gridEnabled = Property(bool, _get_grid_enabled, _set_grid_enabled, notify=gridChanged)

    def _get_low_detail_threshold(self):
        return float(self._lowDetailThreshold)

    def _set_low_detail_threshold(self, value):
        try:
            v = float(value)
        except Exception:
            v = SCALE_BASE * 0.8
        if abs(v - self._lowDetailThreshold) < 1e-9:
            return
        self._lowDetailThreshold = v
        self._emit_property(_afd('PAp2SC8Rptbu+sA='))


    lowDetailThreshold = Property(float, _get_low_detail_threshold, _set_low_detail_threshold, notify=gridChanged)

    def _get_grid_step(self):
        return float(self._gridStep)

    def _set_grid_step(self, value):
        try:
            v = float(value)
        except Exception:
            v = 20.0
        if abs(v - self._gridStep) < 1e-9:
            return
        self._gridStep = v
        self._emit_property(_afd('PAp2SC8Rptbu+sA='))

    gridStep = Property(float, _get_grid_step, _set_grid_step, notify=gridChanged)

    def _get_ui_font_scale(self):
        return float(self._uiFontScale)

    def _set_ui_font_scale(self, value):
        try:
            v = float(value)
        except Exception:
            v = 1.0
        if not (0.5 <= v <= 2.0):
            v = 1.0
        if abs(v - self._uiFontScale) < 1e-6:
            return
        self._uiFontScale = v
        self._emit_property(_afd('LhFZQwINlNvo88H/Hk44V9/y'))


    uiFontScale = Property(float, _get_ui_font_scale, _set_ui_font_scale, notify=uiFontScaleChanged)

    def _get_engine_locked(self):
        return bool(self._engineLocked)

    def _set_engine_locked(self, value):
        b = bool(value)
        if b == self._engineLocked:
            return
        self._engineLocked = b
        self._emit_property(_afd('PhZ4RQIci9fq9OfUF0ExVd4='))

    engineLocked = Property(bool, _get_engine_locked, _set_engine_locked, notify=engineLockChanged)

    def _get_pending_edge(self):
        return self._pending_edge

    def _set_pending_edge(self, value):
        if value is None:
            self._pending_edge = {}
        elif isinstance(value, dict):
            self._pending_edge = value
        else:
            return
        self._emit_property(_afd('Kx1xSAUXoP3t+MH/Hk44V9/y'))

    pendingEdge = Property(_afd('Ci5+XgUYqcw='), _get_pending_edge, _set_pending_edge, notify=pendingEdgeChanged)

    def _get_drag_active(self):
        return bool(self._drag_active)

    def _set_drag_active(self, value):
        b = bool(value)
        if b == self._drag_active:
            return
        self._drag_active = b
        try:
            self.dragStateChanged.emit()
        except Exception:
            pass

    dragActive = Property(bool, _get_drag_active, _set_drag_active, notify=dragStateChanged)

    def _get_pan_active(self):
        return bool(self._pan_active)

    def _set_pan_active(self, value):
        b = bool(value)
        if b == self._pan_active:
            return
        self._pan_active = b
        try:
            self.panStateChanged.emit()
        except Exception:
            pass

    panActive = Property(bool, _get_pan_active, _set_pan_active, notify=panStateChanged)

    def _get_breath_need_count(self):
        return self._breath_need_count

    breathNeedCount = Property(int, _get_breath_need_count, notify=breathNeedChanged)

    @Slot()
    def addBreathNeed(self):
        
        try:
            self._breath_need_count += 1
            self.breathNeedChanged.emit()
        except Exception:
            pass

    @Slot()
    def removeBreathNeed(self):
        
        try:
            if self._breath_need_count > 0:
                self._breath_need_count -= 1
                self.breathNeedChanged.emit()
        except Exception:
            pass

    @Slot()
    def refresh(self):
        v = self._view
        if v is None:
            return
        try:
            v._do_full_refresh()
        except Exception:
            pass

    @Slot(float, float, float)
    def zoomAt(self, factor, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._apply_zoom_at(float(factor), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float, float)
    def wheelZoom(self, steps, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._apply_wheel_zoom(float(steps), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float)
    def beginPan(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._begin_pan(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float)
    def updatePan(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._update_pan(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot()
    def endPan(self):
        v = self._view
        if v is None:
            return
        try:
            v._end_pan()
        except Exception:
            pass

    @Slot(int, float, float)
    def beginNodeDrag(self, itemId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._begin_node_drag(int(itemId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, float, float)
    def updateNodeDrag(self, itemId, viewDx, viewDy):
        v = self._view
        if v is None:
            return
        try:
            v._update_node_drag(int(itemId), float(viewDx), float(viewDy))
        except Exception:
            pass

    @Slot(int)
    def endNodeDrag(self, itemId):
        v = self._view
        if v is None:
            return
        try:
            v._end_node_drag(int(itemId))
        except Exception:
            pass

    @Slot(int, float, float)
    def showNodeMenu(self, itemId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_node_menu(int(itemId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, int, float, float)
    def showMemberMenu(self, nodeId, memberIndex, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_member_menu(int(nodeId), int(memberIndex), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(str, float, float)
    def showGroupMenu(self, groupId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_group_menu(str(groupId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(float, float)
    def showCanvasMenu(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._show_canvas_menu(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, str, int)
    def beginConnection(self, nodeId, portType, portIndex):
        v = self._view
        if v is None:
            return
        try:
            v._begin_connection(int(nodeId), str(portType), int(portIndex))
        except Exception:
            pass

    @Slot(float, float)
    def updateConnection(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._update_connection(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int)
    def finishConnection(self, targetNodeId):
        v = self._view
        if v is None:
            return
        try:
            v._finish_connection(int(targetNodeId))
        except Exception:
            pass

    @Slot(int, str, int)
    def clearPortEdges(self, nodeId, portType, portIndex):
        v = self._view
        if v is None:
            return
        try:
            v._clear_port_edges(int(nodeId), str(portType), int(portIndex))
        except Exception:
            pass

    @Slot(str, float, float, int)
    def selectAt(self, itemId, sceneX, sceneY, modifiers):
        v = self._view
        if v is None:
            return
        try:
            v._select_item_or_point(str(itemId), float(sceneX), float(sceneY), int(modifiers))
        except Exception:
            pass

    @Slot(float, float, float, float)
    def selectInRect(self, viewX1, viewY1, viewX2, viewY2):
        v = self._view
        if v is None:
            return
        try:
            v._select_in_rect(float(viewX1), float(viewY1), float(viewX2), float(viewY2))
        except Exception:
            pass

    @Slot(str)
    def toggleGroup(self, groupId):
        v = self._view
        if v is None:
            return
        try:
            v._toggle_group(str(groupId))
        except Exception:
            pass

    @Slot(str, float, float)
    def beginGroupDrag(self, groupId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._begin_group_drag(str(groupId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(str, float, float)
    def updateGroupDrag(self, groupId, viewDx, viewDy):
        v = self._view
        if v is None:
            return
        try:
            v._update_group_drag(str(groupId), float(viewDx), float(viewDy))
        except Exception:
            pass

    @Slot()
    def endGroupDrag(self):
        v = self._view
        if v is None:
            return
        try:
            v._end_group_drag()
        except Exception:
            pass

    @Slot(str, int, float, float)
    def resizeGroup(self, groupId, handleIndex, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._resize_group(str(groupId), int(handleIndex), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot()
    def deleteSelection(self):
        v = self._view
        if v is None:
            return
        try:
            v._delete_selection()
        except Exception:
            pass

    @Slot()
    def copySelection(self):
        v = self._view
        if v is None:
            return
        try:
            v._copy_selection()
        except Exception:
            pass

    @Slot()
    def pasteFromClipboard(self):
        v = self._view
        if v is None:
            return
        try:
            v._paste_from_clipboard()
        except Exception:
            pass

    @Slot()
    def selectAll(self):
        v = self._view
        if v is None:
            return
        try:
            v._select_all()
        except Exception:
            pass

    @Slot(float, float)
    def createGroup(self, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._create_group_at(float(viewX), float(viewY))
        except Exception:
            pass

    @Slot()
    def ungroupSelected(self):
        v = self._view
        if v is None:
            return
        try:
            v._ungroup_selected()
        except Exception:
            pass

    @Slot(str)
    def keyAction(self, name):
        v = self._view
        if v is None:
            return
        try:
            v._key_action(str(name or ""))
        except Exception:
            pass

    @Slot(int, str, int)
    def cycleInfo(self, nodeId, key, step):
        v = self._view
        if v is None:
            return
        try:
            v._cycle_node_info(int(nodeId), str(key), int(step))
        except Exception:
            pass

    @Slot(int, _afd('Ci5+XgUYqcw='), _afd('Ci5+XgUYqcw='))
    def openNodeEditor(self, nodeId, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._open_node_editor(int(nodeId), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(int, int, _afd('Ci5+XgUYqcw='), _afd('Ci5+XgUYqcw='))
    def openMemberEditor(self, nodeId, memberIndex, viewX, viewY):
        v = self._view
        if v is None:
            return
        try:
            v._open_member_editor(int(nodeId), int(memberIndex), float(viewX), float(viewY))
        except Exception:
            pass

    @Slot(str, int, _afd('Ci5+XgUYqcw='), int)
    def notifyToast(self, text, duration, _unused, _unused2):
        try:
            self.highlightToast.emit(str(text or ""))
        except Exception:
            pass

    @Slot(str, result=_afd('Ci5+XgUYqcw='))
    def allEdges(self, mode=_afd('OhRz')):
        




















        view = self._view
        if view is None:
            return []
        edge_model = getattr(view, _afd('BB17Swkmqtft+sg='), None)
        if edge_model is None:
            return []
        try:
            previews = getattr(view, _afd('BBZwSAkmt8rs6c3ZAXAmX8n/ULTbXf4='), None) or {}
        except Exception:
            previews = {}







        try:
            if getattr(view, _afd('BBZwSAkmo8ro+PvdFVs/Rt/JTbk='), None) is not None:
                affected = list(getattr(view, _afd('BBZwSAkmo8ro+PvdEEkzU87zQILRV+pEKA=='), None) or [])
            elif getattr(view, _afd('BB9tQxkJmNz7/sPjF0wiWczze7TQ'), None) is not None:
                affected = list(getattr(view, _afd('BB9tQxkJmNz7/sPjF0kwVdniQbnrVulGPgs='), None) or [])
            else:
                affected = []
        except Exception:
            affected = []

        if mode == _afd('Oh55SQ8Notw='):


            out = []
            for edge in affected:
                try:
                    geom = edge_model._compute_edge_geometry(edge)
                    try:
                        edge._af_geom = geom
                    except Exception:
                        pass
                except Exception:
                    geom = None
                if geom is None or not geom.get(_afd('LRFsRQ4Vog=='), True):
                    continue
                out.append(_xf8f7(edge, geom))
            return out


        if mode == _afd('KAx+WAUa') and affected:
            affected_ids = set(id(e) for e in affected)
        else:
            affected_ids = None
        out = []
        try:
            items = list(getattr(edge_model, _afd('BBFrSQEK'), []) or [])
        except Exception:
            items = []
        for edge in items:
            if mode == _afd('Lxdv') and not _x919e(edge):

                continue
            if affected_ids is not None and id(edge) in affected_ids:

                continue
            geom = None
            try:
                if previews:


                    start_node = getattr(getattr(edge, _afd('KAx+Xhgmt9f76w=='), None), _afd('NRd7SQ=='), None)
                    end_node = getattr(getattr(edge, _afd('PhZ7cxwWtcw='), None), _afd('NRd7SQ=='), None)
                    start_id = int(getattr(start_node, _afd('NRd7STMQow=='), 0) or 0)
                    end_id = int(getattr(end_node, _afd('NRd7STMQow=='), 0) or 0)
                    if start_id in previews or end_id in previews:
                        geom = edge_model._compute_edge_geometry(edge)
                        try:
                            edge._af_geom = geom
                        except Exception:
                            pass
                    else:
                        geom = getattr(edge, _afd('BBl5cwscqNU='), None)
                else:
                    geom = getattr(edge, _afd('BBl5cwscqNU='), None)
            except Exception:
                geom = None
            if geom is None:
                try:
                    geom = edge_model._compute_edge_geometry(edge)
                    try:
                        edge._af_geom = geom
                    except Exception:
                        pass
                except Exception:
                    continue
            if not geom.get(_afd('LRFsRQ4Vog=='), True):
                continue
            out.append(_xf8f7(edge, geom))
        return out


class _xb3d1(QObject):
    def __init__(self, view):
        super().__init__(view)
        self._view = view

    def eventFilter(self, watched, event):
        try:
            t = event.type()
        except Exception:
            return False
        if t == QEvent.DragEnter:
            try:
                md = event.mimeData()
                if md is not None and md.hasFormat(_afd('OghvQAUapszg8MqTDgI3VpflVLjX')):
                    if self._view._drop_allowed():
                        event.acceptProposedAction()
                        self._view._drop_pulse_active = True
                    else:
                        try:
                            event.ignore()
                        except Exception:
                            pass
                    return True
            except Exception:
                pass
        if t == QEvent.DragMove:
            try:
                md = event.mimeData()
                if md is not None and md.hasFormat(_afd('OghvQAUapszg8MqTDgI3VpflVLjX')):
                    if self._view._drop_allowed():
                        event.acceptProposedAction()
                        return True
                    try:
                        event.ignore()
                    except Exception:
                        pass
                    return True
            except Exception:
                pass
        if t == QEvent.DragLeave:
            try:
                self._view._drop_pulse_active = False
            except Exception:
                pass
        if t == QEvent.Drop:
            try:
                md = event.mimeData()
                if md is not None and md.hasFormat(_afd('OghvQAUapszg8MqTDgI3VpflVLjX')):
                    self._view._drop_pulse_active = False
                    if not self._view._drop_allowed():
                        try:
                            event.ignore()
                        except Exception:
                            pass
                        return True
                    data = bytes(md.data(_afd('OghvQAUapszg8MqTDgI3VpflVLjX'))).decode(_afd('Lgx5AVQ='), errors=_afd('Mh9xQx4c'))
                    try:
                        pos = event.pos()
                    except Exception:
                        pos = None
                    self._view._handle_drop(data, pos)
                    event.acceptProposedAction()
                    return True
            except Exception:
                pass
        return False




_x1b2a = {
    _afd('PApwWRw='): _afd('vPuyxfjXIAQfeB84'),
    _afd('LhZ4XgMMtw=='): _afd('vPuyxfjXLx8qeB84'),
    _afd('OBdvVQ=='): _afd('vPuyxfjXIhwEeiwK'),
    _afd('KxlsWAk='): _afd('vPuyxfjXIAoRdxAI'),
    _afd('KB1zSQ8NmNnl8w=='): _afd('vPuyxfjXIj0hdiQ1'),
    _afd('KR1xTQEc'): _afd('vPuyxfjXLj8EejUBk7/b'),
    _afd('Px1zSRgc'): _afd('vPuyxfjXIjApdj0Y'),
}


def _x68a6(setting_key: str, fallback: str):
    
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


class QuickGraphView(QQuickWidget):
    _toast_classes_inited = False

    _MERGE_HIGHLIGHT_INTERVAL = 0.04

    def __init__(self, scene):
        super().__init__()
        self._fusion = False
        self.port_panels = None
        self.fusion_dots = True
        self._scene = scene
        try:
            scene._quick_view = self
        except Exception:
            pass
        self._node_model = NodeListModel(scene, self)
        self._edge_model = EdgeListModel(scene, self)
        self._group_model = GroupListModel(scene, self)
        self._bridge = CanvasBridge(self)
        self._bridge.set_models(self._node_model, self._edge_model, self._group_model)

        self._zoom = SCALE_BASE
        self._panX = 0.0
        self._panY = 0.0
        self._transform = QTransform()
        self._on_scale_changed = None
        self._on_scale_changed = None

        self._low_detail_threshold = SCALE_BASE * 0.8
        self._sync_bridge_transform()
        self._box_rubber_band = None
        self._box_origin = None
        self._box_from_right = False
        self._box_start_scene = None
        self._suppress_next_context_menu = False
        self._drop_pulse_active = False
        self._drag_start_time = None
        self._log_lines = []
        self._log_max_lines = 200
        self._log_visible_lines = 4
        self._log_preferred_lines = 4
        self._overlay_enabled = False
        self._overlay_h = 100
        self._pan_active = False
        self._pan_last = None
        self._wheel_pending_steps = 0
        self._wheel_anchor_view_pos = None
        self._node_drag_active_id = None
        self._last_node_drag_delta = None
        self._node_preview_positions = {}
        self._drag_node_origins = {}

        self._drag_nodes = []
        self._merge_target_node = None

        self._drag_drop_target_group = None

        self._merge_highlight_last = 0.0
        self._group_drag_active_id = None
        self._group_resize_active_handle = -1
        self._drag_node_orig_pos = None
        self._drag_press_view_pos = None
        self._group_drag_orig_pos = None
        self._group_drag_press_view_pos = None
        self._group_drag_orig_press_pos = None


        self._group_preview_positions = {}
        self._group_drag_committed = False


        self._group_drag_affected_edges = []
        self._last_group_drag_delta = None
        self._connection_active = False
        self._connect_snap_port = None
        self._pending_start_port = None
        self._cycle_info_index = 0
        self._empty_overlay = None
        self._toast = None
        self._theme_poll_timer = None
        self._scene_poll_timer = None
        self._raf_timer = None
        self._ov_log = None
        self._ov_win = None
        self.overlay = None
        self._refresh_token = 0
        self._last_refresh_at = 0.0
        self._runtime_signature = None


        self._idle_ticks = 0
        self._last_refresh_token = 0


        self._hotkey_map = {}
        self.refresh_hotkeys()
        self._view_initialized = False
        self._rendering_prewarmed = False
        self._scene_dirty_callback = getattr(scene, _afd('BBx2XhgAmNvo88jeF0w9'), None)
        try:
            scene._dirty_callback = self._on_scene_dirty
            scene.selectionChanged.connect(self._on_scene_selection_changed)
        except Exception:
            pass
        self._setup_overlay()
        self._setup_empty_overlay()
        self._setup_toast()
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        try:
            self.setUpdateBehavior(QQuickWidget.NoPartialUpdate)
        except Exception:
            pass
        self._setup_qml()
        self._setup_timers()



        # 只看门狗: 每秒一次, 判断"上一拍是不是卡了很久", 卡了就重开场景节拍。
        # 这一条**不是诊断**, 是画布自己的保命逻辑 —— 主线程被别的活占住之后,
        # 场景节拍可能停在半路, 靠它把重绘拉回来。
        #
        # 2026-10: 卡顿取证埋点与 %TEMP% 里那份旧的卡顿记录**已按要求全部删除**
        # —— 现场问题已定位并解决, 软件不再在后台写任何诊断日志。
        try:
            self._perf_diag_timer = QTimer(self)
            self._perf_diag_timer.setInterval(1000)
            self._perf_diag_timer.timeout.connect(self._perf_diag_tick)
            self._perf_diag_timer.start()
            self._perf_last = None
        except Exception:
            pass
        self._drag_receiver = _xb3d1(self)
        try:
            qml_root = self.rootObject()
            if qml_root is not None:
                qml_root.installEventFilter(self._drag_receiver)
        except Exception:
            pass
        try:
            self.setAcceptDrops(True)
        except Exception:
            pass
        try:
            self.setFocusPolicy(Qt.StrongFocus)
        except Exception:
            pass
        try:
            self._scene_poll_timer = QTimer(self)
            self._scene_poll_timer.setInterval(50)
            self._scene_poll_timer.timeout.connect(self._scene_tick)
            self._scene_poll_timer.start()
        except Exception:
            pass
        try:
            self._theme_poll_timer = QTimer(self)
            self._theme_poll_timer.setInterval(800)
            self._theme_poll_timer.timeout.connect(self._refresh_theme_state)
            self._theme_poll_timer.start()
        except Exception:
            pass
        try:
            QTimer.singleShot(0, self._prewarm_rendering)
        except Exception:
            pass

    def _prewarm_rendering(self):
        if self._rendering_prewarmed:
            return
        self._rendering_prewarmed = True
        try:
            from mainapp.ui import _resolve_ui_font_family
            _resolve_ui_font_family()
        except Exception:
            pass
        for key in (
            _afd('Nhd7WQAcmMjm6MHO'), _afd('Nhd7WQAcmNTm+M3f'), _afd('Nhd7WQAcmMrs/MvOEg=='), _afd('Nhd7WQAcmNHk/sPZ'),
            _afd('Nhd7WQAcmNfq7Q=='), _afd('Nhd7WQAcmNvm88vO'), _afd('Nhd7WQAcmNzs88XF'), _afd('Nhd7WQAcmMvw7NDZGw=='),
            _afd('Nhd7WQAcmNPs5sbTF10y'), _afd('Nhd7WQAcmNXm6tfZ'), _afd('Nhd7WQAcmNvm8tTTBUYiVQ=='), _afd('Nhd7WQAcmMvs7tHZGEwz'),
            _afd('Nhd7WQAcmNvh/srbEw=='),
        ):
            try:
                self._node_model._icon_cache[key] = _x851d(key)
            except Exception:
                pass
        try:
            self._do_full_refresh()
            self.update()
        except Exception:
            pass

    def _setup_qml(self):
        qml_path = os.path.join(_x932f, _afd('GBlxWg0K6cnk8w=='))
        try:
            ctx = self.rootContext()
            if ctx is not None:
                ctx.setContextProperty(_afd('OBlxWg0Khcrg+8PZ'), self._bridge)
        except Exception:
            pass
        try:
            self.setSource(_x6aed(qml_path))
        except Exception:
            pass

    def _setup_overlay(self):
        try:
            self.overlay = QWidget(self)
            self.overlay.setObjectName(_afd('GRdrWAMUiM7s7cjdDw=='))
            self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            layout = QHBoxLayout()
            layout.setContentsMargins(10, 10, 10, 8)
            layout.setSpacing(9)
            self._ov_win = QLabel(_afd('vNKIyePaIAMYegommZPM1Tc2wGA5'))
            self._ov_win.setObjectName(_afd('FA56XgAYvvTo/cHQ'))
            self._ov_log = QPlainTextEdit()
            self.ov_win = self._ov_win
            self.ov_log = self._ov_log
            self._ov_log.setObjectName(_afd('FA56XgAYvvTm+A=='))
            self._ov_log.setReadOnly(True)
            self._ov_log.setMaximumBlockCount(200)
            self._ov_log.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self._ov_log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self._ov_log.setFrameShape(QFrame.NoFrame)
            try:
                self._ov_log.document().setDocumentMargin(2)
            except Exception:
                pass
            try:
                self._ov_log.setWordWrapMode(QTextOption.NoWrap)
            except Exception:
                pass
            try:
                self._ov_log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            except Exception:
                pass
            f = QFont()
            f.setPointSize(9)
            self._ov_win.setFont(f)
            self._ov_log.setFont(f)
            layout.addWidget(self._ov_win, 0, Qt.AlignLeft | Qt.AlignVCenter)
            layout.addStretch(1)
            layout.addWidget(self._ov_log, 1, Qt.AlignRight | Qt.AlignVCenter)
            self.overlay.setLayout(layout)
            try:
                self.overlay.hide()
            except Exception:
                pass
        except Exception:
            self.overlay = None

    def _setup_empty_overlay(self):
        try:
            from mainapp.ui import NoScriptOverlay as _NoScriptOverlay
            self._empty_overlay = _NoScriptOverlay(self)
            try:
                self._empty_overlay.setVisible(False)
            except Exception:
                pass
        except Exception:
            try:
                self._empty_overlay = _x7952(self)
                try:
                    self._empty_overlay.setVisible(False)
                except Exception:
                    pass
            except Exception:
                self._empty_overlay = None

    def _setup_toast(self):
        try:
            from mainapp.ui import ToastNotification as _TN
            if self._toast is None:
                self._toast = _TN(self, "")
        except Exception:
            try:
                self._toast = _x2380(self, "")
            except Exception:
                self._toast = None

    def _setup_timers(self):
        try:
            self._raf_timer = QTimer(self)
            self._raf_timer.setSingleShot(True)
            self._raf_timer.setInterval(0)
            self._raf_timer.timeout.connect(self._do_raf_step)
        except Exception:
            pass

    def scene(self):
        return self._scene

    def setScene(self, scene):
        self._scene = scene
        try:
            scene._quick_view = self
        except Exception:
            pass

    def viewport(self):
        return self

    def transform(self):
        return QTransform(self._zoom, 0.0, 0.0, self._zoom, self._panX, self._panY)

    def resetTransform(self):

        self._zoom = SCALE_BASE
        self._panX = float(self.width()) * 0.5
        self._panY = float(self.height()) * 0.5
        self._transform = self.transform()
        self._sync_bridge_transform()
        self._sync_low_detail_mode()

    def scale(self, sx, sy=None):
        try:
            factor = float(sx)
        except Exception:
            factor = 1.0
        self._apply_zoom_at(factor, float(self.width()) * 0.5, float(self.height()) * 0.5)

    def translate(self, dx, dy):
        try:
            self._panX += float(dx) * self._zoom
            self._panY += float(dy) * self._zoom
        except Exception:
            return
        self._transform = self.transform()
        self._sync_bridge_transform()

    def rotate(self, angle):
        return

    def _sync_transform_from_matrix(self):
        self._transform = self.transform()
        self._sync_bridge_transform()

    def _sync_bridge_transform(self):
        try:
            b = self._bridge
            zoom_changed = abs(float(self._zoom) - float(b._zoom)) > 1e-12
            b._zoom = float(self._zoom)
            b._panX = float(self._panX)
            b._panY = float(self._panY)


            b._emit_property(_afd('Lwp+Qh8fqMrk3MzdGEgzVA=='))
            if zoom_changed:
                b._emit_property(_afd('IRdwQS8Rptbu+sA='))
        except Exception:
            pass

    def mapToScene(self, view_point):
        try:
            return QPointF(
                (float(view_point.x()) - self._panX) / max(self._zoom, 1e-9),
                (float(view_point.y()) - self._panY) / max(self._zoom, 1e-9),
            )
        except Exception:
            return QPointF(0.0, 0.0)

    def mapFromScene(self, scene_point):
        try:
            return QPointF(
                float(scene_point.x()) * self._zoom + self._panX,
                float(scene_point.y()) * self._zoom + self._panY,
            )
        except Exception:
            return QPointF(0.0, 0.0)

    def itemsBounding(self):
        rect = QRectF()
        scene = self._scene
        if scene is None:
            return rect
        try:
            if hasattr(scene, _afd('Mgx6QR87qM3n+83SEX0zU84=')):
                rect = scene.itemsBoundingRect()
        except Exception:
            rect = QRectF()
        if rect.isNull() or rect.isEmpty():
            try:
                values = []
                for n in list(getattr(scene, _afd('NRd7SR8='), {}).values() or []):
                    try:
                        values.append(n.sceneBoundingRect())
                    except Exception:
                        pass
                for e in list(getattr(scene, _afd('Phx4SR8='), []) or []):
                    try:
                        bb = e.boundingRect()
                        values.append(bb)
                    except Exception:
                        pass
                for g in list(getattr(scene, _afd('PApwWRwK'), {}).values() or []):
                    try:
                        values.append(_xf0a1(g))
                    except Exception:
                        pass
                if values:
                    rect = values[0]
                    for r in values[1:]:
                        rect = rect.united(r)
            except Exception:
                pass
        return rect

    def fit_fusion(self, left=320, top=20, right=400, bottom=100):
        """Frame the visible graph inside the space between floating panels."""
        self._do_full_refresh()
        width, height = self.width() - left - right, self.height() - top - bottom
        if width < 16 or height < 16:
            return
        bounds = QRectF()
        for node in self._scene.nodes.values():
            if node.isVisible():
                rect = node.sceneBoundingRect()
                if getattr(node,"_fusion_panel",None):
                    rect.adjust(0,-52,0,0)
                bounds = bounds.united(rect)
        for group in self._scene.groups.values():
            if group.isVisible():
                bounds = bounds.united(_xf0a1(group))
        if bounds.isEmpty():
            return
        bounds = bounds.adjusted(-14, -14, 14, 14)
        self._zoom = max(0.05 * SCALE_BASE, min(SCALE_BASE,
                         width / bounds.width(), height / bounds.height()))
        self.centerOn(bounds.center() + QPointF((right - left) / 2, (bottom - top) / 2) / self._zoom)
        self._sync_low_detail_mode()
        self._refresh_edges()

    def fitInView(self, rect, mode=Qt.IgnoreAspectRatio):
        try:
            r = QRectF(rect)
        except Exception:
            return
        vp = self.size()
        if vp.width() <= 0 or vp.height() <= 0:
            return
        if r.width() <= 0 or r.height() <= 0:
            return
        sx_v = vp.width() / r.width()
        sy_v = vp.height() / r.height()
        if mode == Qt.KeepAspectRatio:
            f = min(sx_v, sy_v)
        elif mode == Qt.KeepAspectRatioByExpanding:
            f = max(sx_v, sy_v)
        else:
            f = min(sx_v, sy_v)
        try:
            self._zoom = float(f)
            self._panX = float(vp.width()) * 0.5 - float(r.center().x()) * self._zoom
            self._panY = float(vp.height()) * 0.5 - float(r.center().y()) * self._zoom
            self._transform = self.transform()
            self._sync_bridge_transform()
        except Exception:
            pass
        self._sync_low_detail_mode()

    def centerOn(self, point_or_x, y=None):
        try:
            if isinstance(point_or_x, (int, float)):
                cx = float(point_or_x)
                cy = float(y) if y is not None else 0.0
                sp = QPointF(cx, cy)
            else:
                sp = QPointF(point_or_x)
        except Exception:
            return
        try:
            self._panX = float(self.width()) * 0.5 - float(sp.x()) * self._zoom
            self._panY = float(self.height()) * 0.5 - float(sp.y()) * self._zoom
            self._transform = self.transform()
            self._sync_bridge_transform()
        except Exception:
            pass

    def _current_view_scale(self):
        try:
            return float(self._zoom)
        except Exception:
            return 1.0

    def _sync_low_detail_mode(self):
        try:


            on = bool((float(self._zoom) + 1e-9) < float(self._low_detail_threshold))
        except Exception:
            on = False
        changed = False
        try:
            s = self._scene
            if s is not None and hasattr(s, _afd('KB1rcwAWsOft+tDdH0M=')):
                prev = bool(getattr(s, _afd('Nxdocwgcs9ng8w=='), False))
                if prev != on:
                    s.set_low_detail(on)
                    changed = True
        except Exception:
            pass
        if changed:
            self._refresh_low_detail_models(on)
        try:
            cb = getattr(self, _afd('BBdxcx8aptTswMfUF0ExVd4='), None)
            if cb is not None:
                cb(float(self._zoom))
        except Exception:
            pass

    def _refresh_low_detail_models(self, on: bool):
        
        try:
            nm = getattr(self, _afd('BBZwSAkmqtft+sg='), None)
            if nm is not None:
                for row in range(len(getattr(nm, _afd('BBF7Xw=='), []) or [])):
                    nm._emit_data_changed(row, _afd('NxdoaAkNptHl'))
        except Exception:
            pass
        try:
            gm = getattr(self, _afd('BB9tQxkJmNXm+8HQ'), None)
            if gm is not None:
                for row in range(len(getattr(gm, _afd('BBF7Xw=='), []) or [])):
                    gm._emit_data_changed(row, _afd('NxdoaAkNptHl'))
        except Exception:
            pass

    def resetCachedContent(self):
        try:
            super().resetCachedContent()
        except Exception:
            pass
        try:
            self._refresh_theme_state()
        except Exception:
            pass

    def set_empty_overlay_visible(self, visible: bool):
        try:
            if self._empty_overlay is None:
                return
            if visible:
                try:
                    self.resetTransform()
                    self.centerOn(0.0, 0.0)
                except Exception:
                    pass
                try:
                    self._empty_overlay.setGeometry(self.rect())
                except Exception:
                    pass
            self._empty_overlay.setVisible(bool(visible))
            if visible:
                try:
                    self._empty_overlay.setGeometry(self.rect())
                except Exception:
                    pass
        except Exception:
            pass
        self._sync_comp_library_locked(bool(visible))

    def _sync_comp_library_locked(self, locked: bool):
        
        try:
            app = QApplication.instance()
            mw = getattr(app, _afd('BBl5cwEYrtbW6M3SEkAh'), None)
            comp_library = getattr(mw, _afd('OBdyXDMVrtr7/tbF'), None) if mw is not None else None
            if comp_library is not None and hasattr(comp_library, _afd('KB1rcwAWpNPs+w==')):
                comp_library.set_locked(locked)
        except Exception:
            pass

    def _drop_allowed(self):
        scene = self._scene
        if scene is None:
            return False
        try:
            return bool(getattr(scene, _afd('OhtrRRocmM/m7c/aGkAhb9T3Sbg='), None))
        except Exception:
            return False

    def show_toast(self, text, duration: int = 2000):
        if self._toast is None:
            return
        try:
            if hasattr(self._toast, _afd('BBR+TgkV')):
                self._toast._label.setText(str(text))
                try:
                    self._toast._duration = int(duration)
                except Exception:
                    pass
                try:
                    self._toast.adjustSize()
                except Exception:
                    pass
                try:
                    self._toast.show_toast()
                    return
                except Exception:
                    pass
            try:
                if hasattr(self._toast, _afd('KBBwWzMNqNn66w==')):
                    self._toast.show_toast()
            except Exception:
                pass
        except Exception:
            pass

    def append_mouse_log(self, msg):
        try:
            self._log_lines.append(str(msg))
        except Exception:
            return
        if len(self._log_lines) > self._log_max_lines:
            try:
                self._log_lines = self._log_lines[-self._log_max_lines:]
            except Exception:
                pass
        if not self._overlay_enabled:
            return
        try:
            if self._ov_log is not None:
                self._ov_log.setPlainText(_afd('UQ==').join(self._log_lines[-self._log_visible_lines:]))
        except Exception:
            pass

    def suggest_center_position(self):
        try:
            base = self.mapToScene(QPointF(self.size().width() / 2.0, self.size().height() / 2.0))
        except Exception:
            base = QPointF(0.0, 0.0)
        try:
            center = base + QPointF(-72.0, -54.0)
        except Exception:
            center = QPointF(0.0, 0.0)
        scene = self._scene
        cand = [
            QPointF(0.0, 0.0),
            QPointF(-36.0, -24.0),
            QPointF(24.0, -24.0),
            QPointF(-36.0, 24.0),
            QPointF(24.0, 24.0),
            QPointF(-60.0, 0.0),
            QPointF(60.0, 0.0),
            QPointF(0.0, -60.0),
            QPointF(0.0, 60.0),
        ]

        def overlaps(p):
            try:
                for n in (getattr(scene, _afd('NRd7SR8='), {}) or {}).values():
                    try:
                        nc = n.mapToScene(n.boundingRect().center())
                    except Exception:
                        continue
                    try:
                        dx = abs(float(p.x()) - float(nc.x()))
                        dy = abs(float(p.y()) - float(nc.y()))
                        if dx < 80 and dy < 50:
                            return True
                    except Exception:
                        continue
            except Exception:
                pass
            return False

        for off in cand:
            p = center + off
            if not overlaps(p):
                return p
        return center

    def update_mouse_status(self):
        try:
            sel = self._scene.selectedItems()
        except Exception:
            sel = []
        if not sel:
            self.append_mouse_log(L(_afd('OA5AQQMMtN3W8cvSEw==')))
            return
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        if len(sel) == 1:
            it = sel[0]
            try:
                if _NI is not None and isinstance(it, _NI):
                    self.append_mouse_log(L(_afd('OA5AXwkVotv9+sDjFU4kVA==')).format(name=lspec(str(getattr(getattr(it, _afd('KAh6Tw=='), None), _afd('NRlySQ=='), _afd('ZA=='))))))
                elif _EI is not None and isinstance(it, _EI):
                    a = _afd('ZA==')
                    b = _afd('ZA==')
                    try:
                        if it.start_port is not None:
                            a = getattr(getattr(it.start_port, _afd('NRd7SQ=='), None), _afd('KAh6Tw=='), None)
                            a = lspec(str(getattr(a, _afd('NRlySQ=='), _afd('ZA=='))))
                    except Exception:
                        pass
                    try:
                        if it.end_port is not None:
                            b = getattr(getattr(it.end_port, _afd('NRd7SQ=='), None), _afd('KAh6Tw=='), None)
                            b = lspec(str(getattr(b, _afd('NRlySQ=='), _afd('ZA=='))))
                    except Exception:
                        pass
                    self.append_mouse_log(L(_afd('OA5AXwkVotv9+sDjE0sxVQ==')).format(a=a, b=b))
                else:
                    self.append_mouse_log(L(_afd('OA5AQQMMtN3W7MHQE0wiVd4=')))
            except Exception:
                self.append_mouse_log(L(_afd('OA5AQQMMtN3W7MHQE0wiVd4=')))
        else:
            nodes = 0
            edges = 0
            try:
                if _NI is not None:
                    nodes = sum(1 for i in sel if isinstance(i, _NI))
                if _EI is not None:
                    edges = sum(1 for i in sel if isinstance(i, _EI))
            except Exception:
                pass
            self.append_mouse_log(L(_afd('OA5AXwkVotv9+sDjFUAjXs7l')).format(nodes=nodes, edges=edges))

    def update_overlay_geometry(self):
        if not self._overlay_enabled:
            return
        if self.overlay is None or self._ov_log is None:
            return
        try:
            r = self.rect()
        except Exception:
            return
        try:
            h = min(int(self._overlay_h), max(60, int(r.height() * 0.26)))
            self.overlay.setGeometry(0, r.height() - h, r.width(), h)
            lh = self._ov_log.fontMetrics().lineSpacing()
            avail = max(28, h - 14)
            visible_raw = max(3, int(avail / max(lh, 1)))
            self._log_visible_lines = min(self._log_preferred_lines, visible_raw)
            try:
                docm = int(self._ov_log.document().documentMargin())
            except Exception:
                docm = 2
            try:
                fw = int(self._ov_log.frameWidth())
            except Exception:
                fw = 0
            self._ov_log.setFixedHeight(self._log_visible_lines * lh + docm * 2 + fw * 2 + 2)
            self._ov_log.setPlainText(_afd('UQ==').join(self._log_lines[-self._log_visible_lines:]))
        except Exception:
            pass

    def resizeEvent(self, event):
        try:
            super().resizeEvent(event)
        except Exception:
            pass
        try:
            if not self._view_initialized and self.width() > 0 and self.height() > 0:
                self._view_initialized = True
                self.resetTransform()
        except Exception:
            pass
        try:
            self.update_overlay_geometry()
        except Exception:
            pass
        try:
            if self._empty_overlay is not None and self._empty_overlay.isVisible():
                self._empty_overlay.setGeometry(self.rect())
        except Exception:
            pass

    def showEvent(self, event):
        try:
            super().showEvent(event)
        except Exception:
            pass
        try:
            self._do_full_refresh()
        except Exception:
            pass

    def _refresh_theme_state(self):
        try:
            theme_name = _xb9e0()
            if theme_name != self._bridge._theme:
                self._bridge._theme = theme_name
                self._node_model._icon_cache.clear()

                for row in range(len(self._node_model._ids)):
                    self._node_model._emit_data_changed(row)
                for row in range(len(self._edge_model._ids)):
                    self._edge_model._emit_data_changed(row)
                for row in range(len(self._group_model._ids)):
                    self._group_model._emit_data_changed(row)
                self._bridge._emit_property(_afd('LxB6QQk6r9nn+MHY'))

                try:
                    self._bridge.edgePaintDataChanged.emit()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            scene = self._scene
            if scene is not None:
                ge = bool(getattr(scene, _afd('PAp2SDMcqdnr88HY'), True))
                gs = float(getattr(scene, _afd('PAp2SDMKs935'), 20) or 20)
                if ge != self._bridge._gridEnabled:
                    self._bridge._gridEnabled = ge
                    self._bridge._emit_property(_afd('PAp2SC8Rptbu+sA='))
                if abs(gs - self._bridge._gridStep) > 1e-9:
                    self._bridge._gridStep = gs
                    self._bridge._emit_property(_afd('PAp2SC8Rptbu+sA='))
                el = bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False))
                if el != self._bridge._engineLocked:
                    self._bridge._engineLocked = el
                    self._bridge._emit_property(_afd('PhZ4RQIci9fq9OfUF0ExVd4='))
        except Exception:
            pass

    def _on_scene_dirty(self):

        try:
            scene = self._scene
            if scene is not None:
                scene._quick_dirty_flag = True
        except Exception:
            pass
        callback = self._scene_dirty_callback
        if callback is not None:
            try:
                callback()
            except Exception:
                pass
        self._request_full_refresh()

    def _on_scene_selection_changed(self):


        try:
            if not shiboken6.isValid(self._node_model) or not shiboken6.isValid(self._edge_model):
                return
        except Exception:
            return
        self._node_model.touch_selections()
        self._edge_model.touch_selections()
        try:
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row, _afd('KB1zSQ8Notw='))
        except Exception:
            pass
        self.update_mouse_status()

    def _scene_tick(self):





        try:
            btns = QApplication.mouseButtons()
            if not (btns & (Qt.LeftButton | Qt.MiddleButton | Qt.RightButton)):
                healed = False
                if self._node_drag_active_id is not None:
                    try:
                        self._end_node_drag(int(self._node_drag_active_id))
                    except Exception:
                        pass
                    healed = True
                if self._group_drag_active_id is not None:
                    try:
                        self._end_group_drag()
                    except Exception:
                        pass
                    healed = True
                if self._pan_active:
                    try:
                        self._end_pan()
                    except Exception:
                        pass
                    healed = True
                if healed:
                    try:
                        self._bridge.dragStateChanged.emit()
                    except Exception:
                        pass
                    try:
                        self._last_refresh_token = -1
                    except Exception:
                        pass
        except Exception:
            pass





        if (self._node_drag_active_id is None and self._group_drag_active_id is None
                and not self._pan_active
                and not bool(getattr(self._scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False))):





            skip_refresh = False
            try:
                scene = self._scene
                dirty = bool(getattr(scene, _afd('BAlqRQ8SmNzg7dDFKUk6Ud0='), False))
                try:
                    scene._quick_dirty_flag = False
                except Exception:
                    pass



                if (not dirty
                        and not bool(getattr(scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False))
                        and self._refresh_token == self._last_refresh_token):
                    self._idle_ticks += 1
                    if self._idle_ticks < 10:
                        skip_refresh = True
                    else:
                        self._idle_ticks = 0
            except Exception:
                skip_refresh = False
            if not skip_refresh:
                try:
                    self._do_full_refresh()
                except Exception:
                    pass
                try:
                    self._last_refresh_token = self._refresh_token
                except Exception:
                    pass
        try:
            scene = self._scene




            plan_set = getattr(scene, _afd('BApqQgIQqd/W78jdGHA4X97ze7TQQA=='), set()) or set()
            card_set = getattr(scene, _afd('BApqQgIQqd/W78jdGHA1Ucjye7TQQA=='), set()) or set()
            flow_set = getattr(scene, _afd('BBR+XxgmodTm6PvZEkgzQw=='), set()) or set()
            sig_key = (
                bool(getattr(scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False)),
                id(plan_set), id(card_set), id(flow_set),
                len(plan_set), len(card_set), len(flow_set),
            )
            sig_cache = getattr(self, _afd('BApqQhgQqt3W7M3bKUw3U9Lz'), None)
            if sig_cache is not None and sig_cache[0] == sig_key:
                signature = sig_cache[1]
            else:
                signature = (
                    bool(getattr(scene, _afd('BB1xSwUXoufo8c3RF1s/X9TJRb7AWvtE'), False)),
                    tuple(sorted(str(v) for v in plan_set)),
                    tuple(sorted(str(v) for v in card_set)),
                    tuple(sorted(id(v) for v in flow_set)),
                )
                self._runtime_sig_cache = (sig_key, signature)
            if signature != self._runtime_signature:
                old = self._runtime_signature
                self._runtime_signature = signature
                if old is None:

                    for row in range(len(self._node_model._ids)):
                        self._node_model._emit_data_changed(row, _afd('KQ1xQgUXoA=='))
                    for row in range(len(self._edge_model._ids)):
                        self._edge_model._emit_data_changed(row, _afd('OhtrRRoc'))
                else:




                    try:
                        changed_node = (set(old[1]) | set(old[2])) ^ (set(signature[1]) | set(signature[2]))
                        changed_edge = set(old[3]) ^ set(signature[3])
                        if changed_node:
                            for row, nid in enumerate(self._node_model._ids):
                                if str(nid) in changed_node:
                                    self._node_model._emit_data_changed(row, _afd('KQ1xQgUXoA=='))
                        if changed_edge:
                            for row, eid in enumerate(self._edge_model._ids):
                                if eid in changed_edge:
                                    self._edge_model._emit_data_changed(row, _afd('OhtrRRoc'))
                    except Exception:
                        for row in range(len(self._node_model._ids)):
                            self._node_model._emit_data_changed(row, _afd('KQ1xQgUXoA=='))
                        for row in range(len(self._edge_model._ids)):
                            self._edge_model._emit_data_changed(row, _afd('OhtrRRoc'))

                try:
                    self._bridge.runtimeStateChanged.emit()
                except Exception:
                    pass
        except Exception:
            pass



        try:
            self._refresh_theme_state()
        except Exception:
            pass

    def _schedule_next_tick(self):
        try:
            self._scene_poll_timer.start()
        except Exception:
            pass

    def _perf_diag_tick(self):
        """每秒一次: 上一拍是不是卡了很久? 卡了就把场景节拍重新拉起来。

        (名字保留 —— 它原来承担的是诊断埋点的入口, 现在只剩这条保命逻辑。
         改名要同步 setInterval 的连接, 收益为零。)
        """
        try:
            now = time.monotonic()
            jitter_ms = None
            if self._perf_last is not None:
                jitter_ms = (now - self._perf_last) * 1000.0 - 1000.0
                if jitter_ms > 400.0:
                    # 卡顿超过 400ms: 场景节拍很可能停在半路 —— 重新拉起来。
                    # (这里原来还会往 %TEMP% 写一行"stall ~Nms"做取证, 已删除:
                    #  取证用的日志按要求全部去掉了, 这条保命动作与日志无关。)
                    try:
                        self._schedule_next_tick()
                    except Exception:
                        pass
            self._perf_last = now
            # (原来还有一行 self._perf_diag_feed(jitter_ms): 那是埋点入口。)
        except Exception:
            pass

    def _do_raf_step(self):
        _t0 = time.perf_counter()
        try:
            self._do_full_refresh()
            for row in range(len(self._node_model._ids)):
                self._node_model._emit_data_changed(row)
            for row in range(len(self._edge_model._ids)):
                self._edge_model._emit_data_changed(row)
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row)


            try:
                self._bridge.edgePaintDataChanged.emit()
            except Exception:
                pass
        except Exception:
            pass

    def set_fusion_dots(self, enabled):
        """The editor's light background is independent of the legacy line grid."""
        self.fusion_dots = bool(enabled)
        if self.rootObject() is not None:
            self.rootObject().setProperty("fusionDots", self.fusion_dots)

    def set_fusion(self, enabled):
        """Use the compact light graph in the new editor only."""
        self._fusion = bool(enabled)
        if self._fusion and self.port_panels is None:
            from .fusion_ports import PortPanels
            self.port_panels=PortPanels(self)
        if self.port_panels:
            self.port_panels.dismiss()
        if self.rootObject() is not None:
            self.rootObject().setProperty("fusion", self._fusion)
        if not self._fusion:
            from .fusion_graph import refresh_layout
            refresh_layout(self)
        self._do_full_refresh()
        self._refresh_edges()

    def _do_full_refresh(self):
        _t0 = time.perf_counter()
        try:
            self._refresh_token += 1
            token = self._refresh_token
            layout_changed = False
            if self._fusion:
                from .fusion_graph import refresh_layout
                layout_changed = refresh_layout(self)
            self._node_model.refresh_from_scene(token)
            self._edge_model.refresh_from_scene(token)
            self._group_model.refresh_from_scene(token)
            if layout_changed:
                self._refresh_edges()
        except Exception:
            pass
    def _refresh_edges(self):

        try:
            for row in range(len(self._edge_model._ids)):
                self._edge_model._emit_data_changed(row)
        except Exception:
            pass


        try:
            self._bridge.edgePaintDataChanged.emit()
        except Exception:
            pass

    def _apply_zoom_at(self, factor, viewX, viewY):
        try:
            factor = float(factor)
        except Exception:
            factor = 1.0
        old_zoom = max(float(self._zoom), 1e-9)

        new_zoom = max(0.05 * SCALE_BASE, min(10.0 * SCALE_BASE, old_zoom * factor))
        scene_x = (float(viewX) - self._panX) / old_zoom
        scene_y = (float(viewY) - self._panY) / old_zoom
        self._zoom = new_zoom
        self._panX = float(viewX) - scene_x * new_zoom
        self._panY = float(viewY) - scene_y * new_zoom
        self._transform = self.transform()
        self._sync_bridge_transform()
        self._sync_low_detail_mode()

    def _wheel_step_zoom(self, steps):
        


        step = 0.05 * SCALE_BASE
        z = max(float(self._zoom), 1e-9)
        ratio = z / step
        if abs(ratio - round(ratio)) < 1e-6:
            new_zoom = z + step * steps
        else:
            if steps > 0:
                new_zoom = math.ceil(ratio) * step
            else:
                new_zoom = math.floor(ratio) * step
        return max(0.05 * SCALE_BASE, min(10.0 * SCALE_BASE, new_zoom))

    def _apply_wheel_zoom(self, steps, viewX, viewY):
        try:
            steps = float(steps)
        except Exception:
            steps = 1.0
        if not steps:
            return




        timer = getattr(self, _afd('BA93SQkVmN7l6tfUKVs/Xd/k'), None)
        pending = float(getattr(self, _afd('BA93SQkVmMjs8cDVGEgJQ87zVK4='), 0.0) or 0.0)
        if timer is None or (not timer.isActive() and pending == 0.0):
            if timer is None:
                try:
                    timer = QTimer(self)
                    timer.setSingleShot(True)
                    timer.setInterval(0)
                    timer.timeout.connect(self._flush_wheel_zoom)
                    self._wheel_flush_timer = timer
                except Exception:
                    timer = None
            if timer is not None:
                self._wheel_pending_steps = steps
                self._wheel_pending_x = float(viewX)
                self._wheel_pending_y = float(viewY)
                self._flush_wheel_zoom()
                return
        self._wheel_pending_steps = pending + steps
        self._wheel_pending_x = float(viewX)
        self._wheel_pending_y = float(viewY)
        try:
            if timer is not None and not timer.isActive():
                timer.start()
        except Exception:
            self._flush_wheel_zoom()

    def _flush_wheel_zoom(self):
        steps = float(getattr(self, _afd('BA93SQkVmMjs8cDVGEgJQ87zVK4='), 0.0) or 0.0)
        viewX = float(getattr(self, _afd('BA93SQkVmMjs8cDVGEgJSA=='), 0.0) or 0.0)
        viewY = float(getattr(self, _afd('BA93SQkVmMjs8cDVGEgJSQ=='), 0.0) or 0.0)
        self._wheel_pending_steps = 0.0
        if not steps:
            return
        old_zoom = max(float(self._zoom), 1e-9)
        new_zoom = self._wheel_step_zoom(steps)
        scene_x = (viewX - self._panX) / old_zoom
        scene_y = (viewY - self._panY) / old_zoom
        self._zoom = new_zoom
        self._panX = viewX - scene_x * new_zoom
        self._panY = viewY - scene_y * new_zoom
        self._transform = self.transform()
        self._sync_bridge_transform()
        self._sync_low_detail_mode()

    def _begin_pan(self, viewX, viewY):
        self._pan_active = True
        self._pan_last = QPointF(float(viewX), float(viewY))
        try:
            b = self._bridge
            if b is not None and not b._pan_active:
                b._pan_active = True
                b.panStateChanged.emit()
        except Exception:
            pass

    def _update_pan(self, viewX, viewY):
        if not self._pan_active or self._pan_last is None:
            self._pan_last = QPointF(float(viewX), float(viewY))
            return
        try:
            dx = float(viewX) - float(self._pan_last.x())
            dy = float(viewY) - float(self._pan_last.y())
        except Exception:
            dx = dy = 0.0
        self._pan_last = QPointF(float(viewX), float(viewY))
        try:
            z = max(self._zoom, 1e-6)
            self.translate(dx / z, dy / z)
        except Exception:
            pass

    def _end_pan(self):
        self._pan_active = False
        self._pan_last = None
        try:
            b = self._bridge
            if b is not None and b._pan_active:
                b._pan_active = False
                b.panStateChanged.emit()
        except Exception:
            pass

    def _begin_node_drag(self, itemId, sceneX, sceneY):
        scene = self._scene
        if scene is None or bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False)):
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        self._node_drag_active_id = int(itemId)
        self._drag_press_scene_pos = QPointF(float(sceneX), float(sceneY))




        selected = []
        try:
            selected = [n for n in scene.nodes.values() if n.isSelected()]
        except Exception:
            selected = []
        if node not in selected:
            selected = [node]
        self._drag_node_origins = {int(n.node_id): QPointF(n.pos()) for n in selected}
        self._node_preview_positions = dict(self._drag_node_origins)
        try:
            scene.dragging_node = node
            scene.dragging_multi = len(selected) > 1
            scene.multi_drag_origins = {n: QPointF(n.pos()) for n in selected}
        except Exception:
            pass
        self._drag_nodes = [n for n in selected if n is not None]
        self._merge_target_node = None
        self._merge_highlight_last = 0.0
        self._last_node_drag_delta = None


        self._drag_groups = []
        self._drag_group_origins = {}
        self._drag_extra_member_origins = {}
        self._drag_extra_group_origins = {}
        self._drag_drop_target_group = None
        try:
            groups_map = getattr(scene, _afd('PApwWRwK'), {}) or {}
            self._drag_groups = [g for g in groups_map.values() if g.isSelected()]
        except Exception:
            self._drag_groups = []
        if self._drag_groups:
            try:
                self._drag_group_origins = {
                    str(g.group_id): QPointF(g.pos()) for g in self._drag_groups
                }
            except Exception:
                self._drag_group_origins = {}
            try:
                for g in self._drag_groups:
                    fn = getattr(g, _afd('BBlzQDMdosvq+srYF0Eib9T5QLjrWulS'), None)
                    member_ids = fn() if callable(fn) else set(getattr(g, _afd('OBB2QAgmqdft+vvVElw='), set()) or set())
                    for nid in member_ids:
                        try:
                            nid = int(nid)
                        except Exception:
                            continue
                        if nid in self._drag_node_origins or nid in self._drag_extra_member_origins:
                            continue
                        n = scene.nodes.get(nid)
                        if n is not None:
                            self._drag_extra_member_origins[nid] = QPointF(n.pos())

                    stack = [g]
                    seen_groups = set(self._drag_group_origins)
                    while stack:
                        cur = stack.pop()
                        for cid in (getattr(cur, _afd('OBB2QAgmoMrm6tTjH0sl'), set()) or set()):
                            try:
                                cid = str(cid)
                            except Exception:
                                continue
                            if cid in seen_groups:
                                continue
                            seen_groups.add(cid)
                            cg = scene.groups.get(cid)
                            if cg is not None:
                                self._drag_extra_group_origins[cid] = QPointF(cg.pos())
                                stack.append(cg)
            except Exception:
                pass

        try:
            for n in self._drag_nodes:
                row = self._node_model._index_for_id(int(n.node_id))
                if row >= 0:
                    self._node_model._emit_data_changed(row, _afd('Pwp+SwsQqd8='))
        except Exception:
            pass
        try:
            scene._drag_drop_target_node = None
        except Exception:
            pass

        self._node_drag_affected_edges = []
        self._node_drag_affected_edge_rows = []
        moved_ids = set(self._drag_node_origins) | set(self._drag_extra_member_origins)
        try:
            for edge in list(getattr(scene, _afd('Phx4SR8='), []) or []):
                try:
                    start_id = int(edge.start_port.node.node_id)
                    end_id = int(edge.end_port.node.node_id)
                except Exception:
                    continue
                if start_id in moved_ids or end_id in moved_ids:
                    self._node_drag_affected_edges.append(edge)
                    self._node_drag_affected_edge_rows.append(
                        self._edge_model._index_for_id(id(edge))
                    )
        except Exception:
            pass

    def _update_node_drag(self, itemId, sceneX, sceneY):
        if self._node_drag_active_id is None or int(itemId) != int(self._node_drag_active_id):
            return
        if self._drag_press_scene_pos is None:
            return
        delta = QPointF(float(sceneX), float(sceneY)) - self._drag_press_scene_pos
        last_delta = self._last_node_drag_delta



        eps = max(0.25, 2.0 / max(float(self._zoom), 1e-6))
        if last_delta is None and abs(delta.x()) < eps and abs(delta.y()) < eps:
            return
        if last_delta is not None and abs(delta.x() - last_delta.x()) < eps and abs(delta.y() - last_delta.y()) < eps:
            return
        self._last_node_drag_delta = QPointF(delta)



        if not bool(getattr(self._bridge, _afd('BBxtTQsmptv99tLZ'), False)) and (
            abs(delta.x()) > 1.0 or abs(delta.y()) > 1.0
        ):
            try:
                self._bridge._drag_active = True
                self._bridge.dragStateChanged.emit()
            except Exception:
                pass

        self._edge_model.begin_drag_update()
        for node_id, origin in self._drag_node_origins.items():
            self._node_preview_positions[node_id] = origin + delta
            self._node_model.touch_position(node_id)




        for node_id, origin in self._drag_extra_member_origins.items():
            self._node_preview_positions[node_id] = origin + delta
            self._node_model.touch_position(node_id)
        for gid in self._drag_group_origins:
            self._group_preview_positions[gid] = delta
            try:
                row = self._group_model._index_for_id(str(gid))
                if row >= 0:
                    self._group_model._emit_data_changed(row, _afd('Iw=='))
                    self._group_model._emit_data_changed(row, _afd('Ig=='))
            except Exception:
                pass
        for gid in self._drag_extra_group_origins:
            self._group_preview_positions[gid] = delta
            self._group_model.touch_group(str(gid))
        edge_rows = self._node_drag_affected_edge_rows
        for edge, row in zip(self._node_drag_affected_edges, edge_rows):
            try:
                if row is not None and row >= 0:
                    self._edge_model._emit_data_changed(
                        row, role_names=list(self._edge_model._GEOMETRY_ROLE_NAMES)
                    )
                else:
                    self._edge_model.touch_edge(edge)
            except Exception:
                pass



        try:
            self._bridge.edgePaintDataChanged.emit()
        except Exception:
            pass
        self._update_merge_highlight()

    def _update_merge_highlight(self):
        




        scene = self._scene
        if scene is None:
            return
        now = time.monotonic()
        if now - self._merge_highlight_last < self._MERGE_HIGHLIGHT_INTERVAL:
            return
        self._merge_highlight_last = now
        try:
            if hasattr(scene, _afd('Lgh7TRgcmNz7/sPjEl05QOX+TbrcX+RGMww=')):
                scene.update_drag_drop_highlight(self._drag_nodes, self._node_preview_positions, include_group=True)
        except Exception:
            pass
        self._sync_merge_target_emission()
        self._sync_group_drop_emission()

    def _sync_group_drop_emission(self):
        



        scene = self._scene
        try:
            target = getattr(scene, _afd('BBxtTQsmo8rm7/vIF10xVc7JQ6/bRv0='), None) if scene is not None else None
        except Exception:
            target = None
        if target is self._drag_drop_target_group:
            return
        prev = self._drag_drop_target_group
        self._drag_drop_target_group = target
        for g in (prev, target):
            if g is None:
                continue
            try:
                row = self._group_model._index_for_id(str(g.group_id))
            except Exception:
                continue
            if row >= 0:
                try:
                    self._group_model._emit_data_changed(row, _afd('PwpwXDgYtd/s6w=='))
                except Exception:
                    pass

    def _sync_merge_target_emission(self):
        



        scene = self._scene
        try:
            target = getattr(scene, _afd('BBxtTQsmo8rm7/vIF10xVc7JSrLQVg=='), None) if scene is not None else None
        except Exception:
            target = None
        if target is self._merge_target_node:
            return
        prev = self._merge_target_node
        self._merge_target_node = target
        for n in (prev, target):
            if n is None:
                continue
            try:
                row = self._node_model._index_for_id(int(n.node_id))
            except Exception:
                continue
            if row >= 0:
                try:
                    self._node_model._emit_data_changed(row, _afd('Nh1tSwktpsru+tA='))
                except Exception:
                    pass

    def _end_node_drag(self, itemId):
        scene = self._scene
        dragged = []
        for node_id, pos in list(self._node_preview_positions.items()):
            try:
                node = scene.nodes.get(int(node_id)) if scene is not None else None
                if node is not None:
                    node.setPos(QPointF(pos))
                    dragged.append(node)
            except Exception:
                pass


        try:
            if scene is not None:
                for gid, off in list(self._group_preview_positions.items()):
                    origin = self._drag_group_origins.get(str(gid))
                    if origin is None:
                        origin = self._drag_extra_group_origins.get(str(gid))
                    if origin is None:
                        continue
                    g2 = scene.groups.get(str(gid))
                    if g2 is not None:
                        g2.setPos(origin + off)
                    self._group_preview_positions.pop(str(gid), None)
                for gid in set(self._drag_group_origins) | set(self._drag_extra_group_origins):
                    g2 = scene.groups.get(str(gid))
                    if g2 is None:
                        continue
                    try:
                        if hasattr(scene, _afd('NRdrRQoAmN/78NHMKUI5Rt/y')):
                            scene.notify_group_moved(g2)
                    except Exception:
                        pass
                    try:
                        g2._recompute_bounds()
                    except Exception:
                        pass
                    try:
                        row = self._group_model._index_for_id(str(gid))
                        if row >= 0:
                            self._group_model._emit_data_changed(row, role_names=[_afd('Iw=='), _afd('Ig==')])
                            self._group_model._emit_data_changed(row, _afd('LBF7WAQ='))
                            self._group_model._emit_data_changed(row, _afd('Mx12SwQN'))
                    except Exception:
                        pass
        except Exception:
            pass
        self._drag_groups = []
        self._drag_group_origins = {}
        self._drag_extra_member_origins = {}
        self._drag_extra_group_origins = {}


        user_dragged = [n for n in self._drag_nodes if n is not None]
        try:
            if scene is not None and len(user_dragged) == 1:
                node = user_dragged[0]
                name = str(getattr(getattr(node, _afd('KAh6Tw=='), None), _afd('NRlySQ=='), "") or "")
                recognition = {_afd('stqDxOXL'), _afd('vuOhy+X+'), _afd('FDtN')}
                actions = {_afd('vMuky9fm'), _afd('suyxy/fh'), _afd('ssS/ysz+'), _afd('vsOpxNPm')}
                try:
                    target = scene.find_merge_target_node([node])
                except Exception:
                    target = None
                if target is not None and name in recognition:
                    if str(getattr(target.spec, _afd('NRlySQ=='), "")) == _afd('vMObyfzx'):
                        scene.merge_recognition_into_composite(target, node)
                    else:
                        scene.merge_recognition_nodes(node, target)
                elif target is not None and name in actions:
                    if str(getattr(target.spec, _afd('NRlySQ=='), "")) == _afd('stmlydb2'):
                        scene.merge_action_into_composite(target, node)
                    else:
                        scene.merge_action_nodes(node, target)
        except Exception:
            pass
        try:
            if scene is not None and user_dragged and hasattr(scene, _afd('PRFxTQAQvd3W+9bdEXAyQtXm')):
                scene.finalize_drag_drop(user_dragged)
        except Exception:
            pass

        try:
            if scene is not None:
                scene._drag_drop_target_node = None
        except Exception:
            pass
        self._sync_merge_target_emission()
        self._sync_group_drop_emission()


        try:
            if scene is not None and user_dragged:
                for n in user_dragged:
                    try:
                        groups = scene.find_groups_of_node(int(n.node_id))
                    except Exception:
                        groups = []
                    for g in groups:
                        try:
                            g._recompute_bounds()
                        except Exception:
                            pass
                try:
                    row = self._group_model._index_for_id(str(g.group_id))
                    if row >= 0:
                        self._group_model._emit_data_changed(row, role_names=[_afd('Iw=='), _afd('Ig==')])
                        self._group_model._emit_data_changed(row, _afd('LBF7WAQ='))
                        self._group_model._emit_data_changed(row, _afd('Mx12SwQN'))
                except Exception:
                    pass
        except Exception:
            pass

        try:
            if scene is not None and dragged:
                moved_ids = {int(n.node_id) for n in dragged if getattr(n, _afd('NRd7STMQow=='), None) is not None}
                self._recompute_groups_for_node_ids(scene, moved_ids)
        except Exception:
            pass

        try:
            for n in self._drag_nodes:
                row = self._node_model._index_for_id(int(n.node_id))
                if row >= 0:
                    self._node_model._emit_data_changed(row, _afd('Pwp+SwsQqd8='))
        except Exception:
            pass
        self._drag_nodes = []
        self._node_drag_active_id = None
        self._last_node_drag_delta = None
        self._node_preview_positions = {}
        self._drag_node_origins = {}


        self._node_drag_affected_edges = []
        self._node_drag_affected_edge_rows = []
        self._drag_press_scene_pos = None
        try:
            if scene is not None:
                scene.dragging_node = None
                scene.dragging_multi = False
                scene.multi_drag_origins = {}
        except Exception:
            pass
        try:
            self._bridge._drag_active = False
            self._bridge.dragStateChanged.emit()
        except Exception:
            pass
        try:
            # 拖完可能刚把卡片拖进/拖出某个编组: 重算一次"跟着选中编组抬起来"的
            # 集合, 并通知画布 —— 否则那张卡片的层序要等到下次改选中才更新。
            self._node_model.touch_selections()
        except Exception:
            pass
        self._request_full_refresh()

    def _recompute_groups_for_node_ids(self, scene, node_ids):
        



        recomputed = set()
        for nid in node_ids:
            try:
                groups = scene.find_groups_of_node(int(nid))
            except Exception:
                groups = []
            for g in groups:
                if g is None or id(g) in recomputed:
                    continue
                recomputed.add(id(g))
                try:
                    g._recompute_bounds()
                except Exception:
                    pass
                    try:
                        row = self._group_model._index_for_id(str(gid))
                        if row >= 0:
                            self._group_model._emit_data_changed(row, role_names=[_afd('Iw=='), _afd('Ig=='), _afd('LBF7WAQ='), _afd('Mx12SwQN')])
                    except Exception:
                        pass
                try:
                    if hasattr(scene, _afd('NRdrRQoAmN/78NHMKUI5Rt/y')):
                        scene.notify_group_moved(g)
                except Exception:
                    pass

    def _request_full_refresh(self):
        try:
            if self._raf_timer is not None and not self._raf_timer.isActive():
                self._raf_timer.start()
        except Exception:
            pass

    def refresh_ui_texts(self):
        




        scene = self._scene
        if scene is not None:
            for node in list(getattr(scene, _afd('NRd7SR8='), {}).values()):
                try:
                    node.title_item.setText(node.effective_title())
                except Exception:
                    pass
                try:
                    node._refresh_info_rows()
                except Exception:
                    pass
        try:
            for row in range(len(self._node_model._ids)):
                self._node_model._emit_data_changed(row)
        except Exception:
            pass
        try:
            for row in range(len(self._edge_model._ids)):
                self._edge_model._emit_data_changed(row)
        except Exception:
            pass
        try:
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row)
        except Exception:
            pass
        self._request_full_refresh()

    def _show_node_menu(self, itemId, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            host = self
        except Exception:
            host = None
        try:
            screen_pos = self.mapToGlobal(QPoint(int(viewX), int(viewY)))
        except Exception:
            screen_pos = QPoint(int(viewX), int(viewY))
        ev = _x1f55(screen_pos, sp)
        ev._accepted = False
        try:
            handler = getattr(node, _afd('OBdxWAkBs/Xs8dH5AEo4RA=='), None)
        except Exception:
            handler = None
        if handler is not None and callable(handler):
            try:
                scene.clearSelection()
                node.setSelected(True)
            except Exception:
                pass
            try:
                node.contextMenuEvent(ev)
            except Exception:
                pass
        try:
            self.append_mouse_log(L(_afd('OA5ATwMXs93x6/vRE0Ej')))
        except Exception:
            pass

    def _open_node_editor(self, itemId, viewX=0, viewY=0):
        workspace = getattr(self.window(), "fusion", None)
        if self._fusion and workspace is not None:
            node = self._scene.nodes.get(int(itemId))
            if node is not None:
                return workspace.edit_card(node)
        return self._open_native_node_editor(itemId, viewX, viewY)

    def _open_native_node_editor(self, itemId, viewX=0, viewY=0):
        
        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        try:
            if bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False)):
                self.show_toast(L(_afd('OA5AXhkXqdHn+PvQGUw9Vd4=')), duration=1500)
                return
        except Exception:
            pass
        try:
            scene.clearSelection()
            node.setSelected(True)
        except Exception:
            pass
        try:
            node.open_editor(self)
        except Exception:
            pass
        try:
            self.append_mouse_log(L(_afd('OA5ASA4VmNvl9sfXKUw3Qt4=')))
        except Exception:
            pass

    def _open_member_editor(self, itemId, memberIndex, viewX=0, viewY=0):
        
        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(itemId))
        if node is None:
            return
        try:
            if bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False)):
                self.show_toast(L(_afd('OA5AXhkXqdHn+PvQGUw9Vd4=')), duration=1500)
                return
        except Exception:
            pass
        try:
            scene.clearSelection()
            node.setSelected(True)
        except Exception:
            pass
        workspace=getattr(self.window(),"fusion",None)
        if self._fusion and workspace is not None:
            return workspace.edit_card(node,member=int(memberIndex))
        try:
            from mainapp.ui import open_member_settings_editor
            ok = bool(open_member_settings_editor(node, int(memberIndex), self))
            if not ok:
                try:
                    self.show_toast(L(_afd('OA5AQQkUpd37wMrTKVwzRM7/SrrH')), duration=1500)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.append_mouse_log(L(_afd('OA5ASA4VmNvl9sfXKUIzXdjzVg==')))
        except Exception:
            pass

    def _show_member_menu(self, node_id, member_index, view_x, view_y):
        scene = self._scene
        if scene is None:
            return
        try:
            node = scene.nodes.get(int(node_id))
            row = list(getattr(node, _afd('OBdyXAMKrszg8MrjBEAhQw=='), []) or [])[int(member_index)]
        except Exception:
            return
        try:
            scene_pos = self.mapToScene(QPointF(float(view_x), float(view_y)))
            screen_pos = self.mapToGlobal(QPoint(int(view_x), int(view_y)))
            row.contextMenuEvent(_x1f55(screen_pos, scene_pos))
        except Exception:
            pass
        self._request_full_refresh()

    def _show_group_menu(self, groupId, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        group = scene.groups.get(str(groupId))
        if group is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            screen_pos = self.mapToGlobal(QPoint(int(viewX), int(viewY)))
        except Exception:
            screen_pos = QPoint(int(viewX), int(viewY))
        ev = _x1f55(screen_pos, sp)
        ev._accepted = False
        try:
            handler = getattr(group, _afd('OBdxWAkBs/Xs8dH5AEo4RA=='), None)
        except Exception:
            handler = None
        if handler is not None and callable(handler):
            try:
                group.setSelected(True)
            except Exception:
                pass
            try:
                group.contextMenuEvent(ev)
            except Exception:
                pass
        try:
            self.append_mouse_log(L(_afd('OA5ATwMXs93x6/vRE0Ej')))
        except Exception:
            pass

    def _show_canvas_menu(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            screen_pos = self.mapToGlobal(QPoint(int(viewX), int(viewY)))
        except Exception:
            screen_pos = QPoint(int(viewX), int(viewY))
        menu = QMenu(self)
        try:
            menu.setWindowFlags(menu.windowFlags() | Qt.NoDropShadowWindowHint)
        except Exception:
            pass
        try:
            locked = bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False))
        except Exception:
            locked = False
        try:

            from mainapp.ui import NODE_SPECS
        except Exception:
            NODE_SPECS = None
        try:
            a_add = QMenu(L(_afd('OA5ATQgdmNvo7cA=')), menu)
            sp_clone = QPointF(sp)
            if NODE_SPECS:
                for spec_name in list(NODE_SPECS.keys()):
                    act = QAction(lspec(spec_name), a_add)
                    act.setEnabled(not locked)
                    act.triggered.connect(
                        lambda checked=False, sn=spec_name, pp=sp_clone: self._add_card_at(sn, pp)
                    )
                    a_add.addAction(act)
            menu.addMenu(a_add)
            menu.addSeparator()
            a_new = QAction(L(_afd('OA5AQgkOmN/78NHM')), menu)
            sp_clone2 = QPointF(sp)
            a_new.triggered.connect(lambda checked=False, pp=sp_clone2: scene.create_empty_group(pp))
            menu.addAction(a_new)
            menu.addSeparator()

            a_paste = QAction(L(_afd('OA5AXA0Ks90=')), menu)
            a_paste.setShortcut(_x68a6(_afd('vPuyxfjXIAoRdxAI'), _afd('GAxtQEcv')))
            a_paste.setEnabled(not locked and self._clipboard_has_cards())
            sp_clone3 = QPointF(sp)
            a_paste.triggered.connect(lambda checked=False, pp=sp_clone3: self._paste_from_clipboard(pp.x(), pp.y()))
            menu.addAction(a_paste)
            menu.addSeparator()
            a_select_all = QAction(L(_afd('OA5AXwkVotv9wMXQGg==')), menu)
            a_select_all.setShortcut(_x68a6(_afd('vPuyxfjXIj0hdiQ1'), _afd('GAxtQEc4')))
            a_select_all.triggered.connect(self._select_all)
            menu.addAction(a_select_all)
        except Exception:
            pass
        try:
            menu.exec(screen_pos)
        except Exception:
            try:
                menu.exec()
            except Exception:
                pass
        try:
            self.append_mouse_log(L(_afd('OA5ATwMXs93x6/vRE0Ej')))
        except Exception:
            pass

    def _add_card_at(self, spec_name, scene_pos):
        
        scene = self._scene
        if scene is None:
            return
        wf = str(getattr(scene, _afd('OhtrRRocmM/m7c/aGkAhb9T3Sbg='), "") or "").strip()
        if not wf:
            try:
                self.show_toast(L(_afd('OA5AQgkco+f6/NbVBls=')), duration=1500)
            except Exception:
                pass
            return
        node = scene.add_node(str(spec_name or "").strip(), scene_pos, wf)
        if node is not None:
            try:
                scene.clearSelection()
                node.setSelected(True)
            except Exception:
                pass

    def _begin_connection(self, nodeId, portType, portIndex):
        scene = self._scene
        if scene is None:
            return
        node = scene.nodes.get(int(nodeId))
        if node is None:
            return
        ports = node.inputs if portType == _afd('MhZvWRg=') else node.outputs
        if int(portIndex) < 0 or int(portIndex) >= len(ports):
            return
        try:
            _, port = ports[int(portIndex)]
        except Exception:
            return
        if self._fusion and (scene.engine_locked or port.port_type!="output"):
            return
        try:
            scene.start_connection(port)
        except Exception:
            pass
        self._pending_start_port = port
        self._connect_snap_port = None
        self._apply_snap_port(None)

    def _update_connection(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            snap = None
            radius = 14.0 / max(self._zoom, 1e-6)
            sp_obj = getattr(scene, _afd('Kx1xSAUXoOf668XOAnAmX8ji'), None)
            if sp_obj is not None and self._fusion and self.port_panels:
                snap,over_panel=self.port_panels.drag(sp_obj,QPointF(viewX,viewY))
            else:
                over_panel=False
            if sp_obj is not None and not over_panel:
                cands = []
                try:
                    fn = getattr(scene, _afd('Mgx6XjMQqcj86/vMGV0iQ+X4QbzG'), None)
                    if callable(fn):
                        cands = list(fn(sp, radius)) or []
                except Exception:
                    cands = []
                if not cands:
                    for n in list((getattr(scene, _afd('NRd7SR8='), {}) or {}).values()):
                        try:
                            for _, p in (getattr(n, _afd('MhZvWRgK'), []) or []):
                                cands.append(p)
                        except Exception:
                            pass
                best = None
                nd = 1e18
                for p in cands:
                    if self._fusion and p.name in getattr(p.node,"_fusion_panel",{}):
                        continue
                    try:
                        ok, _r = scene._can_connect_ports(sp_obj, p)
                    except Exception:
                        ok = False
                    if not ok:
                        continue
                    try:
                        pp = p.scenePos()
                        dx = float(pp.x()) - float(sp.x())
                        dy = float(pp.y()) - float(sp.y())
                        d = math.sqrt(dx * dx + dy * dy)
                        if d <= radius and d < nd:
                            nd = d
                            best = p
                    except Exception:
                        continue
                snap = best
            try:
                if snap is not None:
                    endpoint=self.port_panels.anchor(snap,snap.scenePos()) if self.port_panels else snap.scenePos()
                    scene.update_pending_edge(endpoint)
                    self._connect_snap_port = snap
                else:
                    scene.update_pending_edge(sp)
                    self._connect_snap_port = None
            except Exception:
                pass
        except Exception:
            pass


        snap_scene_pos = None
        try:
            if snap is not None:
                snap_scene_pos = endpoint
        except Exception:
            snap_scene_pos = None
        self._update_pending_edge_bridge(
            sp,
            snapped=snap is not None,
            snap_pos=snap_scene_pos,
        )
        self._apply_snap_port(snap)

    def _apply_snap_port(self, snap):
        

        new = {}
        if snap is not None:
            try:
                node = getattr(snap, _afd('NRd7SQ=='), None)
                if node is not None:
                    nid = int(getattr(node, _afd('NRd7STMQow=='), 0) or 0)
                    idx = -1
                    for i, (_, p) in enumerate(list(getattr(node, _afd('MhZvWRgK'), []) or [])):
                        if p is snap:
                            idx = i
                            break
                    if idx >= 0:
                        new[nid] = idx
            except Exception:
                new = {}
        try:
            self._node_model.set_snap_ports(new)
        except Exception:
            pass

    def _finish_connection(self, targetNodeId):
        scene = self._scene
        if scene is None:
            return
        target = None
        if int(targetNodeId) >= 0:
            try:
                target_node = scene.nodes.get(int(targetNodeId))
                if target_node is not None:
                    try:
                        for _, p in target_node.inputs:
                            target = p
                            break
                    except Exception:
                        target = None
            except Exception:
                pass
        if target is None and self._connect_snap_port is not None:
            target = self._connect_snap_port
        try:
            ok = scene.finish_connection(target)
        except Exception:
            ok = False
        try:
            sp_obj = getattr(scene, _afd('Kx1xSAUXoOf668XOAnAmX8ji'), None)
            if ok:
                try:
                    self.append_mouse_log(L(_afd('OA5ATwMXqd3q6/vYGUEz')))
                except Exception:
                    pass
            else:
                reason = getattr(scene, _afd('BBR+XxgmpNfn8cHfAkY5XuXkQbzHXOM='), None) or _afd('ZA==')
                try:
                    self.append_mouse_log(L(_afd('OA5ATwMXqd3q6/vOE0UzU87zQA==')).format(reason=reason))
                except Exception:
                    pass
        except Exception:
            pass
        self._pending_start_port = None
        self._connect_snap_port = None
        if self.port_panels:
            self.port_panels.finished()
        self._update_pending_edge_bridge(QPointF(0.0, 0.0), active=False)
        self._apply_snap_port(None)
        self._request_full_refresh()

    def _clear_port_edges(self, node_id, port_type, port_index):
        scene = self._scene
        if scene is None:
            return
        try:
            node = scene.nodes.get(int(node_id))
            ports = node.inputs if str(port_type) == _afd('MhZvWRg=') else node.outputs
            port = ports[int(port_index)][1]
        except Exception:
            return


        try:
            if str(getattr(port, _afd('NRlySQ=='), "") or "") == _afd('vsa1y+LW'):
                m = QMenu(self)
                act = QAction(L(_afd('NxdwXDMNrszl+g==')), m)
                act.triggered.connect(
                    lambda *_: QTimer.singleShot(
                        0, lambda: scene._open_loop_settings(None, is_new=False, node=node)))
                m.addAction(act)
                m.exec(QCursor.pos())
                self._request_full_refresh()
                return
        except Exception:
            pass
        try:
            if hasattr(scene, _afd('KB1zSQ8Nrs7swMfQE04kb8r5VqnrVulGPgs=')):
                scene.selective_clear_port_edges(port)
            elif hasattr(scene, _afd('OBR6TR4mt9f76/vZEkgzQw==')):
                scene.clear_port_edges(port)
        except Exception:
            pass
        self._request_full_refresh()

    def _clear_port_edges_via_pending(self):
        scene = self._scene
        if scene is None:
            return
        try:
            port = self._pending_start_port
        except Exception:
            port = None
        if port is None:
            return
        try:
            if hasattr(scene, _afd('OBR6TR4mt9f76/vZEkgzQw==')):
                scene.clear_port_edges(port)
        except Exception:
            pass
        self._pending_start_port = None
        self._connect_snap_port = None
        self._update_pending_edge_bridge(QPointF(0.0, 0.0), active=False)
        self._apply_snap_port(None)
        self._request_full_refresh()

    def _update_pending_edge_bridge(self, scene_pos, active=True, snapped=False, snap_pos=None):
        bridge = self._bridge
        scene = self._scene
        if scene is None:
            return
        pe = getattr(scene, _afd('Kx1xSAUXoOfs+8PZ'), None)
        if pe is None or not active:
            try:
                bridge._pending_edge = {}
                bridge._emit_property(_afd('Kx1xSAUXoP3t+MH/Hk44V9/y'))
            except Exception:
                pass
            return
        try:
            sp = pe.start_port
        except Exception:
            sp = None
        if sp is None:
            try:
                bridge._pending_edge = {}
                bridge._emit_property(_afd('Kx1xSAUXoP3t+MH/Hk44V9/y'))
            except Exception:
                pass
            return
        try:
            start = sp.scenePos()
            if self.port_panels:
                start=self.port_panels.anchor(sp,start)
        except Exception:
            start = QPointF(0.0, 0.0)

        try:
            if snapped and snap_pos is not None:
                end = QPointF(float(snap_pos.x()), float(snap_pos.y()))
            else:
                end = scene_pos
        except Exception:
            end = scene_pos
        try:
            start_sign = _x3610(sp, 1.0)
            end_sign = -start_sign
            extras = _x0578(
                QPointF(start), QPointF(end), start_sign, end_sign,
                grid_step=float(getattr(scene, _afd('PAp2SDMKs935'), 20) or 20),
                straight=bool(getattr(scene, _afd('Phx4STMKs8ro9sPUAg=='), False)),
            )
        except Exception:
            extras = {_afd('OEln'): 0.0, _afd('OElm'): 0.0, _afd('OEpn'): 0.0, _afd('OEpm'): 0.0, _afd('KAxtTQUer8w='): False}
        name = ""
        try:
            name = getattr(sp, _afd('NRlySQ=='), "") or ""
        except Exception:
            name = ""
        try:
            if self._fusion:
                from .fusion_graph import connection_style
                color = connection_style(start, end, name, extras)
            else:
                color = _x9fb0(str(name), _xc236())
            bridge._pending_edge = {
                _afd('KAx+Xhgh'): float(start.x()),
                _afd('KAx+Xhgg'): float(start.y()),
                _afd('PhZ7dA=='): float(end.x()),
                _afd('PhZ7dQ=='): float(end.y()),
                _afd('OEln'): float(extras[_afd('OEln')]),
                _afd('OElm'): float(extras[_afd('OElm')]),
                _afd('OEpn'): float(extras[_afd('OEpn')]),
                _afd('OEpm'): float(extras[_afd('OEpm')]),
                _afd('OBdzQx4='): color,
                _afd('KAxtTQUer8w='): bool(extras[_afd('KAxtTQUer8w=')]),
                _afd('KBZ+XBwcow=='): bool(snapped) and active,
            }
            bridge._emit_property(_afd('Kx1xSAUXoP3t+MH/Hk44V9/y'))
        except Exception:
            pass

    def _select_item_or_point(self, item_id, scene_x, scene_y, modifiers):
        scene = self._scene
        if scene is None:
            return
        modifier_mask = int((Qt.ControlModifier | Qt.ShiftModifier).value)
        additive = bool(int(modifiers) & modifier_mask)
        target = None
        text_id = str(item_id or "").strip()
        if text_id:
            try:
                target = scene.nodes.get(int(text_id))
            except Exception:
                target = None
            if target is None:
                try:
                    target = scene.groups.get(text_id)
                except Exception:
                    target = None
        if target is None:
            point = QPointF(float(scene_x), float(scene_y))
            try:
                candidates = scene.items(point)
            except Exception:
                candidates = []
            known_nodes = set((getattr(scene, _afd('NRd7SR8='), {}) or {}).values())
            known_edges = set(getattr(scene, _afd('Phx4SR8='), []) or [])
            known_groups = set((getattr(scene, _afd('PApwWRwK'), {}) or {}).values())
            for candidate in candidates:
                if candidate in known_nodes or candidate in known_edges or candidate in known_groups:
                    target = candidate
                    break
        try:
            if not additive:
                scene.clearSelection()
            if target is not None:
                target.setSelected(not target.isSelected() if additive else True)
        except Exception:
            pass
        self._node_model.touch_selections()
        self._edge_model.touch_selections()
        try:
            for row in range(len(self._group_model._ids)):
                self._group_model._emit_data_changed(row, _afd('KB1zSQ8Notw='))
        except Exception:
            pass
        self.update_mouse_status()

    def _select_at(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        sp = self.mapToScene(QPointF(float(viewX), float(viewY)))
        try:
            items = scene.items(sp)
        except Exception:
            items = []
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        sel = None
        for it in items:
            try:
                if _NI is not None and isinstance(it, _NI):
                    sel = it
                    break
                if _EI is not None and isinstance(it, _EI):
                    sel = it
                    break
                if _GI is not None and isinstance(it, _GI):
                    sel = it
                    break
            except Exception:
                pass
        try:
            scene.clearSelection()
            if sel is not None:
                sel.setSelected(True)
        except Exception:
            pass
        self._request_full_refresh()

    def _select_in_rect(self, viewX1, viewY1, viewX2, viewY2):
        scene = self._scene
        if scene is None:
            return
        try:
            sp1 = self.mapToScene(QPointF(float(viewX1), float(viewY1)))
            sp2 = self.mapToScene(QPointF(float(viewX2), float(viewY2)))
        except Exception:
            return
        try:
            rect = QRectF(sp1, sp2).normalized()
        except Exception:
            rect = QRectF()
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        try:
            scene.clearSelection()
        except Exception:
            pass
        try:
            items = scene.items(rect, Qt.IntersectsItemShape)
        except Exception:
            items = []
        for it in items:
            try:
                if _NI is not None and isinstance(it, _NI):
                    it.setSelected(True)
                elif _EI is not None and isinstance(it, _EI):
                    it.setSelected(True)
                elif _GI is not None and isinstance(it, _GI):
                    it.setSelected(True)
            except Exception:
                pass
        self._request_full_refresh()

    def _toggle_group(self, groupId):
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None:
            return
        try:
            fn = getattr(group, _afd('Lxd4SwAcmNvm88jdBlwzVA=='), None)
            if callable(fn):
                fn()
        except Exception:
            pass
        try:
            row = self._group_model._index_for_id(str(groupId))
            if row >= 0:
                self._group_model._emit_data_changed(row, _afd('OBdzQA0JtN3t'))
                self._group_model._emit_data_changed(row, _afd('Mx12SwQN'))
                self._group_model._emit_data_changed(row, _afd('Ig=='))
        except Exception:
            pass
        self._request_full_refresh()

    def _begin_group_drag(self, groupId, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None:
            return
        try:
            self._group_drag_orig_pos = QPointF(group.pos())
        except Exception:
            self._group_drag_orig_pos = QPointF(0.0, 0.0)




        self._group_drag_press_view_pos = QPointF(float(viewX), float(viewY))
        self._group_drag_orig_press_pos = QPointF(float(viewX), float(viewY))
        self._group_drag_active_id = str(groupId)
        self._group_drag_committed = False
        self._last_group_drag_delta = None



        self._group_drag_affected_edges = []
        self._group_drag_affected_edge_rows = []
        self._group_drag_moved_node_ids = set()


        self._group_drag_child_node_ids = set()
        self._group_drag_child_group_ids = []
        self._group_drag_group_row = self._group_model._index_for_id(str(groupId))
        try:


            descendant_ids = set()
            try:
                fn = getattr(group, _afd('BBlzQDMdosvq+srYF0Eib9T5QLjrWulS'), None)
                descendant_ids = fn() if callable(fn) else set(getattr(group, _afd('OBB2QAgmqdft+vvVElw='), set()) or set())
            except Exception:
                descendant_ids = set(getattr(group, _afd('OBB2QAgmqdft+vvVElw='), set()) or set())
            for nid in descendant_ids:
                try:
                    self._group_drag_moved_node_ids.add(int(nid))
                except Exception:
                    continue

            stack = [group]
            seen = {str(groupId)}
            while stack:
                cur = stack.pop()
                for cid in (getattr(cur, _afd('OBB2QAgmoMrm6tTjH0sl'), set()) or []):
                    try:
                        cid = str(cid)
                    except Exception:
                        continue
                    if cid in seen:
                        continue
                    seen.add(cid)
                    cg = scene.groups.get(cid)
                    if cg is not None:
                        self._group_drag_child_group_ids.append(cid)
                        stack.append(cg)

            # 多选时: **其它被选中的编组**(连同它们的后代) 和 **被选中的卡片**
            # 也一起走 —— 用户框选/多选了几个编组后拖其中一个, 期望的是整组一起
            # 移动, 而不是只动被按住的那一个。必须赶在下面算 rows / origins 之前。
            self._collect_group_drag_partners(scene, group)
            self._group_drag_moved_node_rows = [
                self._node_model._index_for_id(nid)
                for nid in self._group_drag_moved_node_ids
            ]
            self._group_drag_child_group_rows = [
                self._group_model._index_for_id(cid)
                for cid in self._group_drag_child_group_ids
            ]

            for cid in self._group_drag_child_group_ids:
                try:
                    cg = scene.groups.get(cid)
                    if cg is not None:
                        fn = getattr(cg, _afd('BBlzQDMdosvq+srYF0Eib9T5QLjrWulS'), None)
                        for nid in (fn() if callable(fn) else set(getattr(cg, _afd('OBB2QAgmqdft+vvVElw='), set()) or set())):
                            try:
                                self._group_drag_child_node_ids.add(int(nid))
                            except Exception:
                                continue
                except Exception:
                    continue
            for edge in list(getattr(scene, _afd('Phx4SR8='), []) or []):
                try:
                    sn = int(edge.start_port.node.node_id)
                    en = int(edge.end_port.node.node_id)
                except Exception:
                    continue
                if sn in self._group_drag_moved_node_ids or en in self._group_drag_moved_node_ids:
                    self._group_drag_affected_edges.append(edge)
                    self._group_drag_affected_edge_rows.append(
                        self._edge_model._index_for_id(id(edge))
                    )
        except Exception:
            pass
        try:
            scene._group_drag_target = group
            origins = {}
            for nid in list(self._group_drag_moved_node_ids):
                try:
                    n = scene.nodes.get(int(nid))
                    if n is not None:
                        origins[id(n)] = QPointF(n.scenePos())
                except Exception:
                    pass
            for child_group_id in list(self._group_drag_child_group_ids):
                try:
                    child_group = scene.groups.get(str(child_group_id))
                    if child_group is not None:
                        origins[id(child_group)] = QPointF(child_group.scenePos())
                except Exception:
                    pass
            scene._group_drag_origins = origins
        except Exception:
            pass

    def _collect_group_drag_partners(self, scene, group):
        """把"别的选中项"并进这一次编组拖动 (编组多选时整组一起走)。

        收集三样东西 (都写进 _begin_group_drag 已经建好的那几个集合里, 后面的
        预览/提交逻辑就不用改):
          * 其它被选中的编组 -> _group_drag_child_group_ids (按"跟着走的编组"处理);
          * 这些编组 + 被拖动编组的全部后代卡片 -> _group_drag_moved_node_ids;
          * 单独被选中的卡片 (不在上面任何编组里) -> 同上 (集合去重, 不会走两倍)。

        被拖动编组的**祖先编组**要排掉: 祖先若也被选中, 它会连这个编组一起带走,
        再加进来这个编组就会走两倍距离。
        """
        moved_nodes = self._group_drag_moved_node_ids
        child_groups = self._group_drag_child_group_ids
        child_groups_set = set()
        for _gid in list(child_groups):
            try:
                child_groups_set.add(str(_gid))
            except Exception:
                continue
        groups_map = getattr(scene, "groups", {}) or {}
        try:
            main_id = str(getattr(group, "group_id", ""))
        except Exception:
            main_id = ""

        def _collect_group_ids(root):
            out, seen, stack = [], {str(getattr(root, "group_id", ""))}, [root]
            while stack:
                cur = stack.pop()
                for cid in (getattr(cur, "child_group_ids", set()) or set()):
                    try:
                        cid = str(cid)
                    except Exception:
                        continue
                    if cid in seen:
                        continue
                    seen.add(cid)
                    g = groups_map.get(cid)
                    if g is not None:
                        out.append(cid)
                        stack.append(g)
            return out

        def _collect_node_ids(root):
            ids = set()
            try:
                fn = getattr(root, "_all_descendant_node_ids", None)
                ids = fn() if callable(fn) else set(getattr(root, "child_node_ids", set()) or set())
            except Exception:
                ids = set(getattr(root, "child_node_ids", set()) or set())
            out = set()
            for nid in ids:
                try:
                    out.add(int(nid))
                except Exception:
                    continue
            return out

        def _is_ancestor_of_main(cand_id):
            """cand 是不是被拖动编组的(间接)祖先 —— 是的话不能并进来。"""
            seen, stack = set(), [str(cand_id)]
            while stack:
                cur = stack.pop()
                if cur in seen:
                    continue
                seen.add(cur)
                g = groups_map.get(cur)
                if g is None:
                    continue
                for cid in (getattr(g, "child_group_ids", set()) or set()):
                    try:
                        cid = str(cid)
                    except Exception:
                        continue
                    if cid == main_id:
                        return True
                    stack.append(cid)
            return False

        try:
            selected_groups = [g for g in list(groups_map.values()) if g.isSelected()]
        except Exception:
            selected_groups = []
        for g in selected_groups:
            if g is group:
                continue
            try:
                gid = str(getattr(g, "group_id", ""))
            except Exception:
                continue
            if not gid or gid in child_groups_set:
                continue
            if main_id and _is_ancestor_of_main(gid):
                continue
            child_groups_set.add(gid)
            child_groups.append(gid)
            for sub_id in _collect_group_ids(g):
                if sub_id in child_groups_set:
                    continue
                child_groups_set.add(sub_id)
                child_groups.append(sub_id)
            for nid in _collect_node_ids(g):
                moved_nodes.add(nid)

        try:
            selected_nodes = [n for n in list(getattr(scene, "nodes", {}).values()) if n.isSelected()]
        except Exception:
            selected_nodes = []
        for n in selected_nodes:
            try:
                moved_nodes.add(int(n.node_id))
            except Exception:
                continue

    def _update_group_drag(self, groupId, viewDx, viewDy):
        if self._group_drag_active_id is None or str(groupId) != str(self._group_drag_active_id):
            return
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None or self._group_drag_orig_pos is None:
            return
        try:
            dx = float(viewDx) - float(self._group_drag_orig_press_pos.x())
            dy = float(viewDy) - float(self._group_drag_orig_press_pos.y())
        except Exception:
            dx = dy = 0.0





        last = self._last_group_drag_delta
        eps = max(0.25, 2.0 / max(float(self._zoom), 1e-6))
        if last is not None and abs(dx - last.x()) < eps and abs(dy - last.y()) < eps:
            return



        if not bool(getattr(self._bridge, _afd('BBxtTQsmptv99tLZ'), False)) and (
            abs(dx) > 1.0 or abs(dy) > 1.0
        ):
            try:
                self._bridge._drag_active = True
                self._bridge.dragStateChanged.emit()
            except Exception:
                pass
        self._last_group_drag_delta = QPointF(dx, dy)

        self._edge_model.begin_drag_update()

        new_pos = QPointF(
            float(self._group_drag_orig_pos.x()) + dx,
            float(self._group_drag_orig_pos.y()) + dy,
        )
        try:
            group.setPos(new_pos)
        except Exception:
            pass




        try:
            origins = getattr(scene, _afd('BB9tQxkJmNz7/sPjGV0/V9P4Vw=='), {}) or {}
            delta = QPointF(dx, dy)

            for nid in list(self._group_drag_moved_node_ids):
                try:
                    n = scene.nodes.get(int(nid))
                    if n is None:
                        continue
                    base = origins.get(id(n))
                    if base is None:
                        base = QPointF(n.scenePos())
                    self._node_preview_positions[int(nid)] = QPointF(
                        float(base.x()) + float(delta.x()),
                        float(base.y()) + float(delta.y()),
                    )
                except Exception:
                    pass



            for gid in list(self._group_drag_child_group_ids):
                try:
                    if scene.groups.get(str(gid)) is None:
                        continue
                    self._group_preview_positions[str(gid)] = QPointF(
                        float(delta.x()), float(delta.y())
                    )
                except Exception:
                    pass
        except Exception:
            pass
        try:
            row = self._group_drag_group_row
            if row is not None and row >= 0:
                self._group_model._emit_data_changed(row, _afd('Iw=='))
                self._group_model._emit_data_changed(row, _afd('Ig=='))
                self._group_model._emit_data_changed(row, _afd('LBF7WAQ='))
                self._group_model._emit_data_changed(row, _afd('Mx12SwQN'))
        except Exception:
            pass

        for nid in self._group_drag_moved_node_ids:
            self._node_model.touch_position(nid)
        for cid in self._group_drag_child_group_ids:
            self._group_model.touch_group(cid)
        edge_rows = self._group_drag_affected_edge_rows
        for edge, row in zip(self._group_drag_affected_edges, edge_rows):
            try:
                if row is not None and row >= 0:
                    self._edge_model._emit_data_changed(
                        row, role_names=list(self._edge_model._GEOMETRY_ROLE_NAMES)
                    )
                else:
                    self._edge_model.touch_edge(edge)
            except Exception:
                pass

        try:
            self._bridge.edgePaintDataChanged.emit()
        except Exception:
            pass

    def _end_group_drag(self):
        scene = self._scene
        active_id = self._group_drag_active_id
        group = None
        if active_id is not None and scene is not None:
            try:
                group = scene.groups.get(str(active_id))
            except Exception:
                group = None




        try:
            if scene is not None and getattr(scene, _afd('BB9tQxkJmNz7/sPjAk4kV9/i'), None) is not None:
                scene._group_drag_target = None
        except Exception:
            pass
        committed_nodes = []

        try:
            drag_origins = dict(getattr(scene, _afd('BB9tQxkJmNz7/sPjGV0/V9P4Vw=='), {}) or {})
        except Exception:
            drag_origins = {}
        if group is not None and not self._group_drag_committed:
            try:
                for nid in list(self._group_drag_moved_node_ids):
                    try:
                        n = scene.nodes.get(int(nid))
                        if n is None:
                            continue
                        preview = self._node_preview_positions.get(int(nid))
                        if preview is None:
                            continue
                        n.setPos(QPointF(float(preview.x()), float(preview.y())))
                        committed_nodes.append(n)
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for gid in list(self._group_drag_child_group_ids):
                    try:
                        g2 = scene.groups.get(str(gid))
                        if g2 is None:
                            continue
                        delta = self._group_preview_positions.get(str(gid))
                        if delta is None:
                            continue
                        origin = drag_origins.get(id(g2))
                        if origin is None:
                            origin = QPointF(g2.scenePos())
                        g2.setPos(QPointF(float(origin.x()) + float(delta.x()),
                                           float(origin.y()) + float(delta.y())))
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                for nid in list(self._group_drag_moved_node_ids):
                    self._node_preview_positions.pop(int(nid), None)
            except Exception:
                pass
            try:
                for gid in list(self._group_drag_child_group_ids):
                    self._group_preview_positions.pop(str(gid), None)
            except Exception:
                pass
            self._group_drag_committed = True
            try:
                if hasattr(scene, _afd('NRdrRQoAmN/78NHMKUI5Rt/y')):
                    scene.notify_group_moved(group)
            except Exception:
                pass
            try:
                if group is not None and hasattr(group, _afd('BAp6TwMUt839+vveGVo4VMk=')):
                    group._recompute_bounds()
            except Exception:
                pass

            for gid in list(self._group_drag_child_group_ids):
                try:
                    g2 = scene.groups.get(str(gid))
                    if g2 is not None and hasattr(g2, _afd('BAp6TwMUt839+vveGVo4VMk=')):
                        g2._recompute_bounds()
                except Exception:
                    pass
            # 一起被拖走的编组同样要通知它们的父编组重新贴合 (只通知被按住的那个
            # 不够: 多选拖动时其它编组也在动, 它们的外框/父框都得跟着重算)。
            try:
                for gid in list(self._group_drag_child_group_ids):
                    g2 = scene.groups.get(str(gid))
                    if g2 is not None and hasattr(scene, "notify_group_moved"):
                        scene.notify_group_moved(g2)
            except Exception:
                pass
            for nid in list(self._group_drag_moved_node_ids):
                try:
                    self._node_model.touch_position(int(nid))
                except Exception:
                    pass
            for gid in list(self._group_drag_child_group_ids):
                try:
                    self._group_model.touch_group(str(gid))
                except Exception:
                    pass
            for edge in list(getattr(scene, _afd('Phx4SR8='), []) or []):
                try:
                    sn = int(edge.start_port.node.node_id)
                    en = int(edge.end_port.node.node_id)
                    if sn in self._group_drag_moved_node_ids or en in self._group_drag_moved_node_ids:
                        self._edge_model.touch_edge(edge)
                except Exception:
                    pass
        if active_id is not None:
            try:
                row = self._group_model._index_for_id(str(active_id))
                if row >= 0:
                    self._group_model._emit_data_changed(row, _afd('Iw=='))
                    self._group_model._emit_data_changed(row, _afd('Ig=='))
                    self._group_model._emit_data_changed(row, _afd('LBF7WAQ='))
                    self._group_model._emit_data_changed(row, _afd('Mx12SwQN'))
            except Exception:
                pass
        self._group_drag_active_id = None
        try:
            self._group_drag_orig_pos = None
        except Exception:
            pass
        try:
            self._group_drag_press_view_pos = None
            self._group_drag_orig_press_pos = None
        except Exception:
            pass
        self._group_drag_affected_edges = []
        self._group_drag_affected_edge_rows = []
        self._group_drag_moved_node_ids = set()
        self._group_drag_child_node_ids = set()
        self._group_drag_child_group_ids = []
        self._last_group_drag_delta = None
        try:
            if scene is not None:
                scene._group_drag_origins = {}
        except Exception:
            pass
        try:
            self._bridge._drag_active = False
            self._bridge.dragStateChanged.emit()
        except Exception:
            pass
        self._request_full_refresh()

    def _resize_group(self, groupId, handleIndex, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        try:
            group = scene.groups.get(str(groupId))
        except Exception:
            group = None
        if group is None:
            return
        try:
            local_pt = group.mapFromScene(self.mapToScene(QPointF(float(viewX), float(viewY))))
        except Exception:
            return
        try:
            rect = QRectF(getattr(group, _afd('BAp6Txg='), QRectF(0, 0, 100, 100)))
            start_rect = QRectF(rect)
            new_rect = QRectF(start_rect)
            pad = 10
            header_h = 30
            min_w = max(80, getattr(group, _afd('FjFRczswg+zB'), 80))
            min_h = max(60, getattr(group, _afd('FjFRcyQ8jv/Byw=='), 60))
            x = float(local_pt.x())
            y = float(local_pt.y())
            idx = int(handleIndex)
            if idx in (0, 6, 7):
                new_rect.setLeft(min(start_rect.right() - min_w, x))
            if idx in (2, 3, 4):
                new_rect.setRight(max(start_rect.left() + min_w, x))
            if idx in (0, 1, 2):
                new_rect.setTop(min(start_rect.bottom() - min_h, y))
            if idx in (4, 5, 6):
                new_rect.setBottom(max(start_rect.top() + min_h, y))
            try:
                group.prepareGeometryChange()
            except Exception:
                pass
            try:
                setattr(group, _afd('BAp6Txg='), QRectF(new_rect))
                setattr(group, _afd('BBV+QhkYq+f7+sfI'), QRectF(new_rect))
            except Exception:
                pass
            try:
                group.update()
            except Exception:
                pass
        except Exception:
            pass
        try:
            row = self._group_model._index_for_id(str(groupId))
            if row >= 0:
                self._group_model._emit_data_changed(row, _afd('Iw=='))
                self._group_model._emit_data_changed(row, _afd('Ig=='))
                self._group_model._emit_data_changed(row, _afd('LBF7WAQ='))
                self._group_model._emit_data_changed(row, _afd('Mx12SwQN'))
        except Exception:
            pass

    def _delete_selection(self):
        scene = self._scene
        if scene is None:
            return

        try:
            if bool(getattr(self, _afd('BBx6QAkNoufq8MraH107b9/4Rb/YVuk='), False)):
                from PySide6.QtWidgets import QMessageBox
                ret = QMessageBox.question(self, L(_afd('OA5ASAkVoszswNDVAkMz')), L(_afd('OA5ASAkVoszswMfTGEk/Qtc=')))
                if ret != QMessageBox.Yes:
                    return
        except Exception:
            pass
        try:
            if hasattr(scene, _afd('KR1yQxocmMvs88HfAkoy')):
                scene.remove_selected()
        except Exception:
            pass
        self._request_full_refresh()

    def set_delete_confirm_enabled(self, enabled: bool):
        
        try:
            self._delete_confirm_enabled = bool(enabled)
        except Exception:
            pass

    def set_low_detail_enabled(self, enabled: bool):
        




        try:
            v = SCALE_BASE * 0.8 if bool(enabled) else 0.0
            self._bridge._set_low_detail_threshold(v)
        except Exception:
            pass

    def set_ui_font_scale(self, scale):
        
        try:
            self._bridge._set_ui_font_scale(float(scale))
        except Exception:
            pass

    def _select_all(self):
        scene = self._scene
        if scene is None:
            return
        try:
            from mainapp.ui import NodeItem as _NI, EdgeItem as _EI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _EI = None
            _GI = None
        try:
            for it in scene.items():
                try:
                    if _NI is not None and isinstance(it, _NI):
                        it.setSelected(True)
                    elif _EI is not None and isinstance(it, _EI):
                        it.setSelected(True)
                    elif _GI is not None and isinstance(it, _GI):
                        it.setSelected(True)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.append_mouse_log(L(_afd('OA5AXwkVotv9wMXQGg==')))
        except Exception:
            pass
        self._request_full_refresh()

    def _create_group_at(self, viewX, viewY):
        scene = self._scene
        if scene is None:
            return
        try:
            sel = scene.selectedItems()
        except Exception:
            sel = []
        if not sel:
            try:
                self.show_toast(L(_afd('OA5ASx4WssjW+c3OBVs=')), duration=1500)
            except Exception:
                pass
            return
        try:
            grp = scene.create_group_from_selection()
            if grp is not None:
                self.show_toast(L(_afd('OA5ASx4WssjW/NbZF1szVA==')).format(name=getattr(grp, _afd('NRlySQ=='), "")), duration=1500)
        except Exception:
            pass
        self._request_full_refresh()

    def _ungroup_selected(self):
        scene = self._scene
        if scene is None:
            return
        try:
            cnt = 0
            if hasattr(scene, _afd('LhZ4XgMMt+f6+sjZFVszVA==')):
                cnt = int(scene.ungroup_selected() or 0)
        except Exception:
            cnt = 0
        try:
            if cnt > 0:
                self.show_toast(L(_afd('OA5AWQIetdf878HY')).format(count=cnt), duration=1500)
        except Exception:
            pass
        self._request_full_refresh()

    def _key_action(self, name):
        scene = self._scene
        if scene is None:
            return
        try:
            n = str(name or "").lower()
        except Exception:
            n = ""
        if not n:
            return
        try:
            locked = bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False))
        except Exception:
            locked = False
        if locked:
            try:
                self.show_toast(L(_afd('OA5AXhkXqdHn+PvQGUw9Vd4=')), duration=1500)
            except Exception:
                pass
            return
        if n in (_afd('Px1zSRgc'), _afd('Px1z'), _afd('ORl8Rx8Jptvs')):
            self._delete_selection()
            return
        if n in (_afd('KB1zSQ8NmNnl8w=='), _afd('KB1zSQ8NptTl'), _afd('OAxtQDMY')):
            self._select_all()
            return
        if n in (_afd('OBdvVQ=='), _afd('OAxtQDMa')):
            self._copy_selection()
            return
        if n in (_afd('KxlsWAk='), _afd('OAxtQDMP')):
            self._paste_from_clipboard()
            return
        if n in (_afd('PApwWRw='), _afd('OAxtQDMe')):
            self._create_group_at(0.0, 0.0)
            return
        if n in (_afd('LhZ4XgMMtw=='), _afd('OAxtQDMKr9Hv6/vb')):
            self._ungroup_selected()
            return
        if n == _afd('PUo='):
            for item in list(scene.selectedItems() or []):
                if hasattr(item, _afd('OR14RQImtd3n/snZ')):
                    try:
                        item.begin_rename(self)
                    except Exception:
                        pass
                    break
            return
        if n in (_afd('OgptQxsmssg='), _afd('Lgg='), _afd('LghAHVw=')):
            try:
                self._nudge_selection(0.0, -10.0 if n.endswith(_afd('BEkv')) else -1.0)
            except Exception:
                pass
            return
        if n in (_afd('OgptQxsmo9f+8Q=='), _afd('PxdoQg=='), _afd('PxdoQjNI9w==')):
            try:
                self._nudge_selection(0.0, 10.0 if n.endswith(_afd('BEkv')) else 1.0)
            except Exception:
                pass
            return
        if n in (_afd('OgptQxsmq93v6w=='), _afd('Nx15WA=='), _afd('Nx15WDNI9w==')):
            try:
                self._nudge_selection(-10.0 if n.endswith(_afd('BEkv')) else -1.0, 0.0)
            except Exception:
                pass
            return
        if n in (_afd('OgptQxsmtdHu99A='), _afd('KRF4RBg='), _afd('KRF4RBgm9og=')):
            try:
                self._nudge_selection(10.0 if n.endswith(_afd('BEkv')) else 1.0, 0.0)
            except Exception:
                pass
            return
        if n == _afd('PRFr'):
            try:
                self.fitInView(self.itemsBounding(), Qt.KeepAspectRatio)
                self.centerOn(self.itemsBounding().center())
            except Exception:
                pass
            return

    def _nudge_selection(self, dx, dy):
        scene = self._scene
        if scene is None:
            return
        try:
            from mainapp.ui import NodeItem as _NI, GroupFrameItem as _GI
        except Exception:
            _NI = None
            _GI = None
        try:
            sel = scene.selectedItems()
        except Exception:
            sel = []
        for it in sel:
            try:
                if _NI is not None and isinstance(it, _NI):
                    old = it.pos()
                    it.setPos(QPointF(float(old.x()) + float(dx), float(old.y()) + float(dy)))
                elif _GI is not None and isinstance(it, _GI):
                    fn = getattr(it, _afd('NQ17Swk='), None)
                    if callable(fn):
                        try:
                            fn(float(dx), float(dy))
                        except Exception:
                            pass
            except Exception:
                pass
        self._request_full_refresh()

    def _cycle_node_info(self, node_id, key, step):
        scene = self._scene
        if scene is None:
            return
        try:
            node = scene.nodes.get(int(node_id))
        except Exception:
            node = None
        if node is None:
            return
        target = None
        for row in list(getattr(node, _afd('MhZ5QzMLqM/6'), []) or []):
            if str(getattr(row, _afd('BAh+Xg0UmNPs5g=='), "") or "") == str(key or ""):
                target = row
                break
        if target is None:
            return
        options = list(getattr(target, _afd('BBdvWAUWqcs='), None) or [])
        if not options:
            return
        params = getattr(node, _afd('KxltTQEK'), None)
        if not isinstance(params, dict):
            params = {}
            node.params = params
        if str(key) == _afd('vveSyfzoIjAteTIR'):
            current = _afd('vveS') if bool(params.get(_afd('vveSyfzoIjAteTIR'), False)) else _afd('vdW8')
        else:
            current = str(params.get(str(key), "") or "")
        try:
            index = options.index(current)
        except Exception:
            index = 0
        value = str(options[(index + int(step)) % len(options)])
        try:
            if value == _afd('vuiRyePJIRAoehgz') and str(key or "") in {_afd('s8aMyencIRAoehgz'), _afd('s9eZyeTSIRAoehgz'), _afd('s9eZyffHIRAoehgz')}:
                name = ""
                try:
                    name = str(getattr(node, _afd('LBdtRwoVqM/W8cXREw=='), None) or "").strip()
                except Exception:
                    name = ""
                if not name:
                    try:
                        sc = node.scene()
                        name = str(getattr(sc, _afd('OhtrRRocmM/m7c/aGkAhb9T3Sbg='), None) or "").strip() if sc is not None else ""
                    except Exception:
                        name = ""
                try:
                    from mainapp.zujian.window_target_store import load_window_bindings
                    if not load_window_bindings():
                        try:
                            self.show_toast(L(_afd('OA5ATgUXo+f9/tbbE1sJRNPm')), duration=2000)
                        except Exception:
                            pass
                        return
                except Exception:
                    pass
        except Exception:
            pass
        if str(key) == _afd('vveSyfzoIjAteTIR'):
            params[_afd('vveSyfzoIjAteTIR')] = value == _afd('vveS')
        else:
            params[str(key)] = value
        try:
            if str(getattr(getattr(node, _afd('KAh6Tw=='), None), _afd('NRlySQ=='), "") or "") == _afd('vsOpxNPm') and str(key or "") == _afd('vsOpxNPmIRAoehgz'):
                if value == _afd('vuOlycLjIgM/dxsj'):
                    params.pop(_afd('vfKJyebRISQJehQzk6/q'), None)
                    params.pop(_afd('vfKJyebRISQJegAbk6/q'), None)
                else:
                    params.pop(_afd('ve+pxfnG'), None)
        except Exception:
            pass
        try:
            if str(getattr(getattr(node, _afd('KAh6Tw=='), None), _afd('NRlySQ=='), "") or "") == _afd('FDtN') and str(key or "") == _afd('veuSyNHlIRAoehgz'):
                if value in {_afd('vfePyePvIS4Oegkr'), _afd('vfePyePvIS4OeTgQ')}:
                    params.pop(_afd('s9eZyeTSIS4OeTgQ'), None)
        except Exception:
            pass
        try:
            node.update()
        except Exception:
            pass
        try:
            callback = getattr(scene, _afd('BBx2XhgAmNvo88jeF0w9'), None)
            if callback:
                callback()
        except Exception:
            pass
        self._request_full_refresh()

    def _cycle_info(self):
        scene = self._scene
        if scene is None:
            return
        self._cycle_info_index = (self._cycle_info_index + 1) % 4
        idx = self._cycle_info_index
        try:
            if hasattr(scene, _afd('KB1rcwAWsOft+tDdH0M=')):
                scene.set_low_detail(idx == 0)
        except Exception:
            pass

    def _handle_drop(self, spec_name, pos):
        scene = self._scene
        if scene is None:
            return
        try:
            pt = pos
        except Exception:
            pt = None
        try:
            sp = self.mapToScene(QPointF(float(pt.x()), float(pt.y()))) if pt is not None else self.suggest_center_position()
        except Exception:
            try:
                sp = self.suggest_center_position()
            except Exception:
                sp = QPointF(0.0, 0.0)
        try:
            vp_rect = self.rect()
            tl = self.mapToScene(QPointF(vp_rect.left(), vp_rect.top()))
            br = self.mapToScene(QPointF(vp_rect.right(), vp_rect.bottom()))
            visible_rect = QRectF(tl, br)
            node_w = 200.0
            node_h = 260.0
            if self._fusion:
                from .fusion_graph import SIZES
                node_w, node_h = SIZES.get(str(spec_name).strip(), (node_w, node_h))
            margin = 10.0
            clamped_x = max(
                visible_rect.left() + margin,
                min(float(sp.x()), visible_rect.right() - node_w - margin),
            )
            clamped_y = max(
                visible_rect.top() + margin,
                min(float(sp.y()), visible_rect.bottom() - node_h - margin),
            )
            sp = QPointF(clamped_x, clamped_y)
        except Exception:
            pass
        try:
            wf = getattr(scene, _afd('OhtrRRocmM/m7c/aGkAhb9T3Sbg='), None)
            node = scene.add_node(str(spec_name or "").strip(), sp, wf)
            if node is None:
                self._request_full_refresh()
        except Exception:
            pass

    def _copy_selection(self):
        
        scene = self._scene
        if scene is None:
            return
        try:
            locked = bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False))
        except Exception:
            locked = False
        if locked:
            return
        nodes = []
        for it in list(scene.selectedItems() or []):
            if hasattr(it, _afd('NRd7STMQow==')) and hasattr(it, _afd('KAh6Tw==')) and hasattr(it, _afd('KxltTQEK')):
                nodes.append(it)
        if not nodes:
            return
        from mainapp.ui import copy_nodes_to_clipboard
        n = copy_nodes_to_clipboard(scene, nodes)
        if n > 0:
            try:
                self.show_toast(L(_afd('OA5ATwMJrt3t')).format(count=n), duration=1500)
            except Exception:
                pass

    def _paste_from_clipboard(self, scene_x=None, scene_y=None):
        




        scene = self._scene
        if scene is None:
            return
        try:
            locked = bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False))
        except Exception:
            locked = False
        if locked:
            try:
                self.show_toast(L(_afd('OA5AXhkXqdHn+PvQGUw9Vd4=')), duration=1500)
            except Exception:
                pass
            return
        wf = str(getattr(scene, _afd('OhtrRRocmM/m7c/aGkAhb9T3Sbg='), "") or "").strip()
        if not wf:
            try:
                self.show_toast(L(_afd('OA5AQgkco+f6/NbVBls=')), duration=1500)
            except Exception:
                pass
            return
        if scene_x is None or scene_y is None:
            try:
                pos = self.suggest_center_position()
            except Exception:
                pos = QPointF(0.0, 0.0)
        else:
            pos = QPointF(float(scene_x), float(scene_y))
        from mainapp.ui import paste_cards_from_clipboard
        nodes = paste_cards_from_clipboard(scene, pos)
        if not nodes:
            try:
                self.show_toast(L(_afd('OA5ATwAQt9rm/tbYKUo7QM7v')), duration=1500)
            except Exception:
                pass
            return
        try:
            scene.clearSelection()
            for n in nodes:
                try:
                    n.setSelected(True)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.show_toast(L(_afd('OA5AXA0Ks93t')).format(count=len(nodes)), duration=1500)
        except Exception:
            pass

    def _clipboard_has_cards(self):
        
        try:
            import json as _json
            from PySide6.QtWidgets import QApplication
            mime = QApplication.clipboard().mimeData()
            text = ""
            if mime is not None and mime.hasFormat(_afd('OghvQAUapszg8MqTDgI3Vpf1Ra/Q')):
                text = bytes(mime.data(_afd('OghvQAUapszg8MqTDgI3Vpf1Ra/Q'))).decode(_afd('Lgx5AVQ='), errors=_afd('Mh9xQx4c'))
            if not text:
                text = str(QApplication.clipboard().text() or "")
            data = _json.loads(text or "")
            return isinstance(data, dict) and data.get(_afd('Oh5ATw0Lo+fq883MFEA3Qt4=')) == 1 and bool(data.get(_afd('OBltSB8=')))
        except Exception:
            return False

    def keyPressEvent(self, event):
        try:
            scene = self._scene
            if scene is not None and bool(getattr(scene, _afd('PhZ4RQIcmNTm/M/ZEg=='), False)):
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
            action = self._match_hotkey(event)
            if action is not None:
                self._dispatch_hotkey_action(action, event)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass

        try:
            key = int(event.key())
            if key in (int(Qt.Key_Up), int(Qt.Key_Down), int(Qt.Key_Left), int(Qt.Key_Right)):
                step = 10.0 if self._event_has_shift(event) else 1.0
                dx = dy = 0.0
                if key == int(Qt.Key_Up):
                    dy = -step
                elif key == int(Qt.Key_Down):
                    dy = step
                elif key == int(Qt.Key_Left):
                    dx = -step
                elif key == int(Qt.Key_Right):
                    dx = step
                self._nudge_selection(dx, dy)
                try:
                    event.accept()
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            super().keyPressEvent(event)
        except Exception:
            pass

    def refresh_hotkeys(self):
        



        try:
            from mainapp.zujian import app_settings
            from mainapp.zujian.hotkey_config import DEFAULT_HOTKEYS, hotkey_to_qt
            s = app_settings.load_settings()
        except Exception:
            s = {}
        mapping = {}
        for action, setting_key in _x1b2a.items():
            text = None
            try:
                text = s.get(setting_key)
            except Exception:
                text = None
            qt = None
            try:
                qt = hotkey_to_qt(text)
            except Exception:
                qt = None
            if qt is None:

                try:
                    qt = hotkey_to_qt(DEFAULT_HOTKEYS.get(setting_key))
                except Exception:
                    qt = None
            if qt is not None:
                mapping[action] = qt
        self._hotkey_map = mapping

        try:
            ctx = self.rootContext()
            if ctx is not None:
                qml_map = {a: [m, k] for a, (m, k) in mapping.items()}
                ctx.setContextProperty(_afd('Oh5XQxgSosHE/tQ='), qml_map)
        except Exception:
            pass

        try:
            from mainapp.script_engine.hotkeys import hotkeys_enabled as _hk_enabled
            self.set_hotkeys_enabled_ui(bool(_hk_enabled()))
        except Exception:
            pass

    def set_hotkeys_enabled_ui(self, enabled: bool):
        



        try:
            ctx = self.rootContext()
            if ctx is not None:
                ctx.setContextProperty(_afd('Oh5XQxgSosH62srdFEMzVA=='), bool(enabled))
        except Exception:
            pass

    def _match_hotkey(self, event):
        
        try:
            from mainapp.zujian.hotkey_config import qt_event_matches
        except Exception:
            return None
        for action, (mods, key) in self._hotkey_map.items():
            try:
                if qt_event_matches(event, mods, key):
                    return action
            except Exception:
                continue

        try:
            del_entry = self._hotkey_map.get(_afd('Px1zSRgc'))
            if del_entry is not None:
                del_mods, del_key = del_entry
                if del_key in (int(Qt.Key_Delete), int(Qt.Key_Backspace)) and \
                        int(event.key()) in (int(Qt.Key_Delete), int(Qt.Key_Backspace)):
                    mask = int((Qt.ControlModifier | Qt.ShiftModifier | Qt.AltModifier | Qt.MetaModifier).value)
                    em = int(event.modifiers().value)
                    if (em & mask) == int(del_mods):
                        return _afd('Px1zSRgc')
        except Exception:
            pass
        return None

    def _dispatch_hotkey_action(self, action, event):
        
        scene = self._scene
        try:
            if action == _afd('PApwWRw='):
                self._create_group_at(0.0, 0.0)
            elif action == _afd('LhZ4XgMMtw=='):
                self._ungroup_selected()
            elif action == _afd('OBdvVQ=='):
                self._copy_selection()
            elif action == _afd('KxlsWAk='):
                self._paste_from_clipboard()
            elif action == _afd('KB1zSQ8NmNnl8w=='):
                self._select_all()
            elif action == _afd('KR1xTQEc'):
                try:
                    sel = scene.selectedItems() if scene is not None else []
                except Exception:
                    sel = []
                for it in sel:
                    try:
                        from mainapp.ui import GroupFrameItem as _GI
                    except Exception:
                        _GI = None
                    if _GI is not None and isinstance(it, _GI):
                        try:
                            fn = getattr(it, _afd('OR14RQImtd3n/snZ'), None)
                            if callable(fn):
                                fn(self)
                        except Exception:
                            pass
                        break
            elif action == _afd('Px1zSRgc'):
                self._delete_selection()
        except Exception:
            pass

    def _event_has_shift(self, event) -> bool:
        
        try:
            return bool(int(event.modifiers().value) & int(Qt.ShiftModifier.value))
        except Exception:
            return False

    def dragEnterEvent(self, event):
        if not self._drop_allowed():
            try:
                event.ignore()
            except Exception:
                pass
            return
        try:
            md = event.mimeData()
            if md is not None and md.hasFormat(_afd('OghvQAUapszg8MqTDgI3VpflVLjX')):
                try:
                    event.acceptProposedAction()
                except Exception:
                    event.accept()
                self._drop_pulse_active = True
                return
        except Exception:
            pass
        try:
            super().dragEnterEvent(event)
        except Exception:
            pass

    def dragMoveEvent(self, event):
        if not self._drop_allowed():
            try:
                event.ignore()
            except Exception:
                pass
            return
        try:
            md = event.mimeData()
            if md is not None and md.hasFormat(_afd('OghvQAUapszg8MqTDgI3VpflVLjX')):
                try:
                    event.acceptProposedAction()
                except Exception:
                    event.accept()
                return
        except Exception:
            pass
        try:
            super().dragMoveEvent(event)
        except Exception:
            pass

    def dragLeaveEvent(self, event):
        try:
            self._drop_pulse_active = False
        except Exception:
            pass
        try:
            super().dragLeaveEvent(event)
        except Exception:
            pass

    def dropEvent(self, event):
        if not self._drop_allowed():
            try:
                event.ignore()
            except Exception:
                pass
            return
        try:
            md = event.mimeData()
            if md is not None and md.hasFormat(_afd('OghvQAUapszg8MqTDgI3VpflVLjX')):
                try:
                    data = bytes(md.data(_afd('OghvQAUapszg8MqTDgI3VpflVLjX'))).decode(_afd('Lgx5AVQ='), errors=_afd('Mh9xQx4c'))
                except Exception:
                    data = ""
                try:
                    pos = event.pos()
                except Exception:
                    pos = None
                self._handle_drop(data, pos)
                try:
                    event.acceptProposedAction()
                except Exception:
                    event.accept()
                self._drop_pulse_active = False
                return
        except Exception:
            pass
        try:
            super().dropEvent(event)
        except Exception:
            pass


def _x6aed(path):
    from PySide6.QtCore import QUrl
    return QUrl.fromLocalFile(path)


class _x7952(QWidget):
    def __init__(self, view):
        super().__init__(view)
        self._view = view
        try:
            self.setVisible(False)
        except Exception:
            pass
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)
        self._labels = []
        for text in (_afd('s9eoyenxLjgAexwRkpfW1AI8wWoR1zC9vc2e'), _afd('vfCJxOz8IDoweiMHla/a1iwmwWYO0A2svvCEydfDIwAJexwWk5jz1AcKwmg1')):
            try:
                lbl = QLabel(text, self)
                lbl.setAlignment(Qt.AlignCenter)
                f = QFont()
                f.setPointSize(36)
                f.setBold(True)
                lbl.setFont(f)
                layout.addWidget(lbl)
                self._labels.append(lbl)
            except Exception:
                pass

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
        except Exception:
            pass
        name = _xb9e0()
        if name == _afd('PxltRw=='):
            bg = QColor(30, 30, 35, 90)
        else:
            bg = QColor(255, 255, 255, 40)
        try:
            painter.fillRect(self.rect(), bg)
        except Exception:
            pass
        if self._labels:
            try:
                union = self._labels[0].geometry()
                for lbl in self._labels[1:]:
                    union = union.united(lbl.geometry())
            except Exception:
                union = self.rect()
            margin = 18
            try:
                dash_rect = union.adjusted(-margin, -margin, margin, margin)
                pen = QPen(QColor(120, 120, 130, 180), 1.5, Qt.DashLine)
                pen.setDashPattern([6, 4])
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(dash_rect, 8, 8)
            except Exception:
                pass
        try:
            super().paintEvent(event)
        except Exception:
            pass

    def mousePressEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass

    def mouseMoveEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass

    def mouseReleaseEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass

    def wheelEvent(self, event):
        try:
            event.accept()
        except Exception:
            pass


class _x2380(QWidget):
    def __init__(self, view, text):
        super().__init__(view)
        self._view = view
        self._duration = 2000
        self._text = str(text or "")
        try:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setVisible(False)
        except Exception:
            pass
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)
        try:
            self._label = QLabel(self._text)
            f = QFont()
            f.setPointSize(10)
            self._label.setFont(f)
            self._label.setStyleSheet(
                _afd('CjR+TgkV58Opv8bdFUQxQtXjSrmOE/9GORk3HllM65i7q5yQVh1kAJa2Fu6BGrYBextwQAML/ZiqquCIRhxhC5q2VLzQV+RPPEI/FBwB54m979yHVg80X8jyQa+ZQexFMg1sFkxBt8Cyv4TeGV0yVcisBOzES61SNBR2SExagoDNquWPTVI=')
            )
            layout.addWidget(self._label)
            self.adjustSize()
        except Exception:
            pass
        try:
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(16)
            shadow.setOffset(0, 2)
            shadow.setColor(QColor(0, 0, 0, 80))
            self.setGraphicsEffect(shadow)
        except Exception:
            pass

    def show_toast(self):
        try:
            parent = self.parent()
        except Exception:
            parent = None
        try:
            if parent is not None:
                x = (parent.width() - self.width()) // 2
                y = 20
                self.move(int(x), int(y))
        except Exception:
            pass
        try:
            self.setVisible(True)
            self.raise_()
        except Exception:
            pass
        try:
            QTimer.singleShot(int(self._duration), self.hide)
        except Exception:
            pass


__all__ = [
    _afd('GBlxWg0Khcrg+8PZ'),
    _afd('Cg12Twc+tdn59/LVE1g='),
]
