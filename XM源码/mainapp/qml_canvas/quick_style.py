"""Canvas palette, localized port titles and cached SVG icons."""
from __future__ import annotations

import re as _re
import base64
import os
from PySide6.QtGui import QColor
from mainapp.zujian.lang_table import port_title as lport
from typing import Optional


QML_DIR = os.path.dirname(os.path.abspath(__file__))
_RUNTIME_ROOT = os.path.abspath(os.path.join(QML_DIR, '..', '..'))
_ICON_DIRS = [
    os.path.join(_RUNTIME_ROOT, 'icons'),
    os.path.join(os.path.dirname(QML_DIR), 'icons'),
    os.path.join(QML_DIR, '..', '..', 'icons'),
]


def _icon_directory() -> Optional[str]:
    for cand in _ICON_DIRS:
        try:
            if os.path.isdir(cand):
                return cand
        except Exception:
            pass
    return None


def clamp(v, lo, hi):
    try:
        v = float(v)
    except Exception:
        return lo
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


def smooth_step(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _svg_uri(svg_text: str) -> str:
    b64 = base64.b64encode(svg_text.encode('utf-8')).decode('ascii')
    return 'data:image/svg+xml;base64,' + b64


SCALE_BASE = 0.8


def _theme_value(theme, *names, default=None):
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


def color_hex(c) -> str:
    if c is None:
        return '#000000'
    try:
        if isinstance(c, QColor):
            if not c.isValid():
                return '#000000'
            return c.name()
    except Exception:
        pass
    try:
        return str(c)
    except Exception:
        return '#000000'


def _current_theme():
    try:
        import sys as _sys
        mod = _sys.modules.get('mainapp.ui')
        if mod is not None and hasattr(mod, 'current_theme'):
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
        mod = _sys.modules.get('mainapp.ui')
        if mod is not None and hasattr(mod, '_semantic_color'):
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


def wire_color(start_port_name: str, fallback_hex: str = '#3B82F6') -> str:
    sc = None
    try:
        sc = _semantic_color(start_port_name)
    except Exception:
        sc = None
    if sc is not None:
        return color_hex(sc)
    return fallback_hex


def current_theme_name() -> str:
    t = _current_theme()
    nm = _theme_value(t, 'name', default='light')
    return str(nm or 'light')


def scene_background() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'scene_bg', default='#F4F6F9')
    return color_hex(bg)


def node_background() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'node_bg', default='#FFFFFF')
    return color_hex(bg)


def node_header() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'node_header', default='#E8ECF2')
    return color_hex(bg)


def node_border() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'node_border', default='#BFC5CE')
    return color_hex(bg)


def selection_border() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'selection_border', default='#3B82F6')
    return color_hex(bg)


def input_fill() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'input_port_fill', default='#EBEBEB')
    return color_hex(bg)


def output_fill() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'output_port_fill', default='#9EC5FF')
    return color_hex(bg)


def port_border() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'port_border', default='#B8C0CC')
    return color_hex(bg)


def text_color() -> str:
    t = _current_theme()
    bg = _theme_value(t, 'text_color', default='#1F2937')
    return color_hex(bg)


def icon_palette(key: str, theme_name: str):
    light = {
        'module_power': ('#E8F5E9', '#16A34A'),
        'module_logic': ('#EEF2FF', '#4F46E5'),
        'module_image': ('#EFF6FF', '#2563EB'),
        'module_ocr': ('#ECFEFF', '#0891B2'),
        'module_color': ('#FFF7ED', '#EA580C'),
        'module_delay': ('#F1F5F9', '#334155'),
        'module_system': ('#F3E8FF', '#7C3AED'),
        'module_keyboard': ('#F0FDFA', '#0F766E'),
        'module_mouse': ('#FDF2F8', '#BE185D'),
        'module_composite': ('#FFF7ED', '#B45309'),
        'module_sequence': ('#EFF6FF', '#2563EB'),
        'module_record': ('#FEF2F2', '#991B1B'),
        'module_change': ('#F5F3FF', '#6D28D9'),
        'control_window_bind': ('#EFF6FF', '#2563EB'),
        'control_record': ('#FEF2F2', '#991B1B'),
        'control_run': ('#ECFDF5', '#16A34A'),
        'control_stop': ('#FEF2F2', '#B91C1C'),
        'control_package': ('#FFFBEB', '#B45309'),
        'control_settings': ('#F1F5F9', '#334155'),
        'tb_new': ('#E8F5E9', '#16A34A'),
        'tb_open': ('#EFF6FF', '#2563EB'),
        'tb_save': ('#EEF2FF', '#4F46E5'),
        'tb_save_as': ('#FFF7ED', '#EA580C'),
        'tb_theme_sun': ('#FFFBEB', '#B45309'),
        'tb_group': ('#DBEAFE', '#3B82F6'),
        'tb_ungroup': ('#F3F4F6', '#6B7280'),
        'module_group': ('#DBEAFE', '#3B82F6'),
        'tb_theme_moon': ('#EEF2FF', '#4F46E5'),
        'tb_grid': ('#EFF6FF', '#2563EB'),
        'tb_driver': ('#EEF2FF', '#6366F1'),
    }
    dark = {
        'module_power': ('#0D2A1B', '#34D399'),
        'module_logic': ('#171A3A', '#A5B4FC'),
        'module_image': ('#102548', '#93C5FD'),
        'module_ocr': ('#083344', '#67E8F9'),
        'module_color': ('#3A1D0B', '#FDBA74'),
        'module_delay': ('#111827', '#E5E7EB'),
        'module_system': ('#2A0E3B', '#D8B4FE'),
        'module_keyboard': ('#022C22', '#5EEAD4'),
        'module_mouse': ('#3B0A2A', '#F9A8D4'),
        'module_composite': ('#3A1D0B', '#FDBA74'),
        'module_sequence': ('#102548', '#93C5FD'),
        'module_record': ('#3A0A0A', '#FCA5A5'),
        'module_change': ('#1E1B4B', '#C4B5FD'),
        'control_window_bind': ('#102548', '#93C5FD'),
        'control_record': ('#3A0A0A', '#FCA5A5'),
        'control_run': ('#0D2A1B', '#34D399'),
        'control_stop': ('#3A0A0A', '#FCA5A5'),
        'control_package': ('#3A1D0B', '#FDBA74'),
        'control_settings': ('#111827', '#E5E7EB'),
        'tb_new': ('#0D2A1B', '#34D399'),
        'tb_open': ('#102548', '#93C5FD'),
        'tb_save': ('#171A3A', '#A5B4FC'),
        'tb_save_as': ('#3A1D0B', '#FDBA74'),
        'tb_theme_sun': ('#3A1D0B', '#FDBA74'),
        'tb_group': ('#102548', '#93C5FD'),
        'tb_ungroup': ('#1F2937', '#9CA3AF'),
        'module_group': ('#102548', '#93C5FD'),
        'tb_theme_moon': ('#171A3A', '#A5B4FC'),
        'tb_grid': ('#102548', '#93C5FD'),
        'tb_driver': ('#171A3A', '#A5B4FC'),
    }
    if (theme_name or 'light') == 'dark':
        return dark.get(key, ('#111827', '#E5E7EB'))
    return light.get(key, ('#F1F5F9', '#334155'))


_SVG_TOKENS = _re.compile('\\{(bg|fg|accent|stroke)\\}')


def _tint_svg(template: str, fg: str, bg: str, accent: Optional[str] = None) -> str:
    if accent is None:
        accent = fg

    def _sub(m):
        key = m.group(1)
        if key == 'bg':
            return bg
        if key == 'fg':
            return fg
        if key == 'accent':
            return accent
        if key == 'stroke':
            return fg
        return m.group(0)

    try:
        return _SVG_TOKENS.sub(_sub, template)
    except Exception:
        return template


_svg_cache = {}


def _load_svg(name: str) -> str:
    cached = _svg_cache.get(name)
    if cached is not None:
        return cached
    icons_dir = _icon_directory()
    template = ""
    if icons_dir:
        path = os.path.join(icons_dir, name + '.svg')
        if os.path.isfile(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    template = f.read()
            except Exception:
                pass
    if not template:
        template = _ICON_FILES.get(name, "")
    _svg_cache[name] = template
    return template


_ICON_FILES = {
    'module_power': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g transform="translate(12 12) scale(0.85) translate(-12 -12)" fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v7"/><path d="M17.5 7a7.5 7.5 0 1 1-11 0"/></g></svg>',
    'module_logic': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5l7 7-7 7-7-7z"/></g></svg>',
    'module_image': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="6" width="10.5" height="10" rx="2"/><path d="M6.5 14l2.2-2.2 2.2 2.2 1.8-1.8 2.1 2.1"/></g></svg>',
    'module_ocr': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 5h7l3 3v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/><path d="M14 5v4h4"/></g></svg>',
    'module_color': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 5l5 5"/><path d="M13 6l-6.5 6.5a2.2 2.2 0 0 0 0 3.1l3 3a2.2 2.2 0 0 0 3.1 0L19 14"/></g></svg>',
    'module_delay': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7"/><path d="M12 8v4l2.6 1.7"/></g></svg>',
    'module_system': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="2.6"/></g></svg>',
    'module_keyboard': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="8" width="14" height="8" rx="2"/></g></svg>',
    'module_mouse': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5a5 5 0 0 1 5 5v5a5 5 0 0 1-10 0v-5a5 5 0 0 1 5-5z"/></g></svg>',
    'module_composite': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="6" width="10" height="8" rx="1.5"/><rect x="9" y="9" width="10" height="8" rx="1.5"/></g></svg>',
    'module_sequence': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 8l4-2v10"/><path d="M10 9l4-2v10"/><path d="M15 8l4-2v10"/></g></svg>',
    'module_record': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7"/></g><circle cx="12" cy="12" r="3" fill="{accent}"/></svg>',
    'module_change': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="1" width="22" height="22" rx="5" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8l-3 3 3 3"/><path d="M3 11h9"/><path d="M18 16l3-3-3-3"/><path d="M21 13h-9"/></g></svg>',
}


def icon_source(icon_key: str) -> str:
    if not icon_key:
        return ""
    theme_name = current_theme_name()
    palette = icon_palette(icon_key, theme_name)
    bg, fg = palette[0], palette[1]
    tpl = _load_svg(icon_key)
    if not tpl:
        return ""
    svg = _tint_svg(tpl, fg, bg, accent=fg)
    return _svg_uri(svg)


def node_icon_key(node) -> str:
    spec = getattr(node, 'spec', None)
    sn = str(getattr(spec, 'name', "") or "")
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
    return mapping.get(sn, "")
