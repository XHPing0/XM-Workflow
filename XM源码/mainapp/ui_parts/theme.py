"""编辑器主题、字体和共用图标控件。"""
import os
from PySide6.QtCore import QByteArray, QEvent, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QKeySequence, QPainter, QPalette, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QPushButton, QStyle, QStyleOptionButton, QStyleOptionToolButton, QStylePainter, QToolButton,
)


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
    __module__ = "mainapp.ui"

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
    _afd('VLLkCQ=='),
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
    _afd('XLrxCmA='),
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

_x44f0 = (_afd('fbr1EHs5kucCMrzFUpBD'), _afd('1W04iqnlFBrz+141'), _afd('fbr1EHs5kucCMrzFUpBDqK0K'), _afd('YLr4BVIrk+ZWQaY='), _afd('frziDTQZnO8FMqbuUdV5yw=='), _afd('Y7zjEHcv3ckXfMX3e5tZqKsA'), _afd('Z7b4M2Erk9gfMqjNeYdFqLAmmA=='))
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
        keywords = (_afd('SbL+B30='), _afd('2UgTi6/b'), _afd('WLb/'), _afd('Q7L4EQ=='), _afd('XrziDQ=='), _afd('QLr4BXIrk+Y='), _afd('WLL4'), _afd('1W04haX5FDrn'))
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
    _afd('XbzyF3gvovEZZYDW'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOKkQiV41KEFcYTIf90apsB22J03aJYEQ7/3FnFi0LBEMsiVKNwIqJ4qndF+OJkFXra0Qmc+j+4dd9iGYZNN9dpjgskxdZwPHaT/BmAiwKNEMMXXbodF451undQtf5QLQO60EHs/k+VUMpbQaJpB7dUvmNMmcJgDXu60EHs/k+VULNnUe4FCqJx+0/ByKNdeRuS0TSp2jeACesXAJ9dnuc9txJ10e8BEBfOhTCFqzaFHMtSJK8QKuNpsz4FsfclWH6DgBSo='),
    _afd('XbzyF3gvou0ZdYzH'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xHIMWRdsIKv9V00YpuLdpdSvG5XCg6nPUeMoGZOLgbuthwh49hNclWQLLiCjQuwKM7INSEK8dCpcph3oN/apYeWPPyXzYHzLNWINTSN8cIp8Z/gdw3ctcODfHbUTR7z+lEMMqaJtpNtsRsgsskJA=='),
    _afd('XbzyF3gvougbc4LB'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337RUMpyZOMMIqI8qlckrJ9VbAP2jQDQimOgRepGZOMQaqtgxiYBhKNVFDu/mA2Ai3eVLMKiSNMAKucwvw5NxN8VEAvOkTCZqz69EMtSKItgbpsBjw5NyOsVEAfG5XCgplPMVfoCEeY0Xqsl134VhOpQTDfGnVzpy36EEL8eWNMMIp8Z/gdw3ctcODfHbUyxky6FHJcuSVscaqMl605J9JtgNDu+5EWItww=='),
    _afd('XbzyF3gvou4VYA=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xBMtDMLZkZqMs1wIwiKNdYEOO2UjR70LNWIK2Te8cKuthz0Y1jK9pYHeHAVXV43bNWIsWUOsQKutVxi59sJMsaUaf+QnB338xHJsWRbMFCvNpsz4Eze4MCELerQFly3bBEet2GNcsW+Jk3mZ0nJ9UnCPOnV3xy365ILpXFbp0K7MVhvIVjK88CBfG5XChlmr9KPZbSfcs='),
    _afd('XbzyF3gvouIZforW'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xHJsWRdsAKvdpsz4Eze4MCELerQFl7zqFAfsiSNMAKvtZ2kI9tKNdYHuG2UjR63bFWIsWXNMRGu9hwkI9tKNdYHuG2UjR63bFWIcuVOsVmucFjwIlhNclWQLLiCjQuwKM7KsuROsQYps0vwp1wONhUDPzxXCgplPMVfoCEeY0Xqsl734hhOpQTDfGuTCFo3fNLMNSKKNcK7pEvnYBhYZYJU7b4Fmlo0r9KPZbSfcs='),
    _afd('XbzyF3gvouUTfoTd'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsJWaH1DnFqnvlLMNSWONVJ8cVhwI9hOoVXEuS0TSp2jeACesXAJ9dnucpjyct3dsVEBvOnTCNo0r9KPYKaJtpZ/p99'),
    _afd('XbzyF3gvovIPYZHBdw=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOKkQiV41KEFcYTIf90apsB22J03aJYEQ7/3FnFi0LBEMsiVKNwIqJ4qndF+OJkFXra0Qmc+j+4dd9iGYZNN9dpjgskxdZwPHaT/BmAiwKNEMMXXbodF451undQtf5QLQO60EHs/k+VUMpbQaJpB7dUvmNMmcJgDXu60EHs/k+VULNnHc4dJ5J1jksV+OMZYEvP1GylozLNUMpeZOMcEvtpsz4Eze4MCELerQFl7z6FCZNeKKdcFtsQzkMkrOpNXEp6nUDR7yq9BRNeUONoUtIgihdVjfspIfee2UyYiz69FMMqaJoVL/JBjlYBhV8ZdHuS2UyYCz7FUPduYapRe4NgnzJ8OLNdcXOK4VDR707dUPduYapRe4NgnzJ8OK8FEBPOnVDp+sbBOMtScONoUtIgihdVjfspIfeKuQiIm0LBYJMWVNMMIp8Z/gdw3ctcODfHbVTp83bBAPNHoLNUbsNpsz4FsfclWH6DgBSo='),
    _afd('XbzyF3gvouoTa4fLe4dO'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337RUMpyZOM0IqI8qlckrJ9VbBPG2CnEjmukCL8ecONVY8MVhw59sJMsaUaf+QnB338xBPNCEK8UEvZBz34hhNclWQLLiCjQuwKM7I9WEK8UEvZBz34hhNclWQLLiCjQuwKM7I9eKL9UbuNZ2mY1tL9VFDu/mA2Ai3eVLMKiVL9UbuNZ2mY1tL9VFDu/mA2Ai3eVLMKiTNMAKucttxNV6ONhUDPzxXChljvcRLA=='),
    _afd('XbzyF3gvouwZZ5bB'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xHIMWRe8AKvdhz0Y1jK9dfEObgV3V/3bRWIsWUOsQHuchjwctuL5ZfEOa2UjR63bBWJ8iRYNcFtsQzkMkrOpNXEp6nUDR/i7RUPduYNZIUtNcwh9p9'),
    _afd('XbzyF3gvouIZf5XLaZxe7Q=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337VUMpyZOMMIqI8qlckrJ9VbAPG2CnEjmukCL8ecONVY8MVhwJN2ONhUDKHzAWBqhbxUK8eEY8gIsdpjhtQnbp9XEuKmQDQimOgRepGZOM0IqIo7zJ9yNMJIH+2qTXN0wa4FZIKa'),
    _afd('XbzyF3gvovITY5DBdJZP'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xDMt3ILtgY/slz05J9JocLRLu2BilosLBGMtzILtgY/slz05J9JocLRLu2BilosLBDMt3ILtgY/slz05J9JtgNDu+5EWItww=='),
    _afd('XbzyF3gvovMTcYrWfg=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsJWaH1DnFqnvlLMNSWONVJ8cVhwI9hOoVXEuS0TSp20uZILobNaJZG7dggiYBhK8VIELDvXzZ7z6NWYNiGKdcK7pEvnYBhYZYJU7b4Fmlo0r9KPZbSfcs='),
    _afd('XbzyF3gvouIec4vDfw=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xAMt3IN8YKu9hw0Y5hNclWQLLiCjQuwKM7IcWVK50Tqtd9zc0ibp9KVO60LyVy3bBAftaJKdgZpcth3oN/apYeWPPyXzYHz7BWI9bMN8wIp8Z/3tp9JtgZRrSo'),
    _afd('U7z4FmYlkd4Be4vAdYJ16pEtlQ=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337RUMpyZOMMEvdpjhtQnbp9XEuKmQDQimOgRepGZOM0IqIo7zJ9yNMJIH+2qEnU+laESL8fpL9UT4Mlz05J9JocLRLu2BilosLBCPNCEK8cEvZlw0Y5jKtdaEOK2Vjp43bFUPduYapRe4NgnzJ8OK8RECPOnUTp4kaxHPNGEK9se6ctjwp1zOsdKAPOiTCZqya9EftSKLtgbpsxh3oN/NZBUDPzlFHN0'),
    _afd('U7z4FmYlkd4Ed4bLaJE='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsJWaH1DnFqnvlLMNSWONVJ8cVhwI9hOoVXEuS0TSp20uZILobNaJZG7dggiYBhK8VIELDvXzZ7z6NWYNiGKdcK7pEvnYBhYZYJU7b4Fmlo0r9KPZbSfcs='),
    _afd('U7z4FmYlkd4EZ4s='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGP6mTCx/3bFfMNuYapRe4NgnzJ8OK8dKCL+uQiBnxaFCaMeEfJxG5MVhitskZ9VFDu+5BSp20vIAdds='),
    _afd('U7z4FmYlkd4FZorU'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/kB3c+3flLMN2GOowXqsBh0coqfoMCDfGuQDQimOgRepGZOM0IqIo7zJ9yNMVIELX/Dnh33/oQdZiGNcsWp4s1loM='),
    _afd('U7z4FmYlkd4Gc4bPe5JP'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xDMtzILdgZps0PwIRjI5tHB/OlTCEw365ILpXFbp0K7MVhvIhjI4FSXOS2UTp/3bZbIcuRTMwIp8Z/gdw3ctcODfHbUyZqzLNYJ7OWKtsfqtd9zZIkJMtFQ6XxXA=='),
    _afd('U7z4FmYlkd4PfYnL'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xDMt3yLJQbps1jwJN2OsdKAPOnQiVkyKxHPNDsI9cFtsQzkMkrOpNXEp6nVzR+07QeIMuRW8QEvdhy34hjKtdaEOK2Uy1qy/dEMMqaJoVL/JBjlYBhV8ZTEOKgFCYrzK9DMtSKL9UaqMhjwJByNMJKAf2jKiV/365ILpXFbp0K7MVhvIRjK85EBZugTCELzK9DMtSKL9UaqMhjwJ12OsZSRv6kQDt0wfMTcZGEYsgIsNZ20506J9VSHua0QmMjmfUeL8eTONVC7ZEkmcl+OMBIEKHuXzZ707NUPduYNZIUtJsqg94vf9cJSO60UyZo3eIPL8eVKNcK+sVhwJN3ONcMWb/6XzYxnOIVd4vQZ9cFtsRsgsskJA=='),
    _afd('U7z4FmYlkd4Fd5HQc5tN+w=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xAMt3MItcFtsQgmM8gdpJKU6urQCV807RUMobdJ9cSqtgxzJ9yNMBIELX/Dnh33/oXcYbBdIFXqtgwhc8scZJXEr35DHFo0r9KYoTQctVOtdoOx51yLJ9fEvyoXncjj+Iad8XHYsgIucptxJ9jeY5XEuKgQDQ4wKNHPNKGOpND5JR+08YieZQPXqfrQDQ5ifMZeYCZOJtF5p1h3oN/apYeWPPyXzYHzLZWI9PMK9cFtsRsloN/NYQcV+0='),
    _afd('RLHJDHE9'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xNMVIEKDiEHshmKwae4vBeZRatdoxnsgtftVKQ6fkDX8v0O0ffIDOdZxEtdoxnsgtftVUDKP3FnxqmbxUX9SWOsJcuchh3oN/apYeWPPyXzYHyqFHII2VKtcFtsRsloN/NYQcV+0='),
    _afd('RLHJDWQvkw=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOKkQiV41KEFcYTIf90apsB72J03aJYEQ7/3FnFi0LBEMsiVKNwIqJ4qndF+OJkFXra0Qmc+j+4dd9iGYZNN9dpjgskxdZwPHaT/BmAiwKNEMMXXbodF451undQtf5QLQO60EHs/k+VUMpbQaJpB7dUvmNMmcJgDXu60EHs/k+VULNnUe4FCqJx+0/BwOsACBr+kQiYizLEAI9XFKNUYqMhjwZ1yN8VKApujAyZqz6FGMtWEK9gYpco505J9JocLRLu2BilosLJWI9TMK80Ip8Z/3tp9JtgZRrSo'),
    _afd('RLHJEXU8mA=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOO4VDRnza9OO8eaJpIK/Ioin84ldYUHDfHiEHUkju0XZoCMK8cKucpq0c4ge5sPGOO4WiRj3fUEc4vXdpRe7dBuwI9jN8ZYGfG2BH0mkbxUfIrKf9cK+4wxntYmJ9URVrTrQDQ5ifMZeYCJbZxO/JB+049hOoQeQrz9BzkmlO8TcYTUJ9dY540tlZ9jaYMYX7jzT3gjk+QcfYzKJ9dY540tlZ99JocLRLu2BilosLRWJo2VKJkYqMo1wIkiKNdYEOO2UjR70LNWIK2Re8cKuthz0Y1jK9pYHeHAVHV43bNWIsWUOsQKutVxi59sJMsaUaf+QnB338xBMtHSLJ0buK5305J9JocLRLu2BilosLlWINXSN8NCsI5105J9JtgNDu+5BSp20vIAdds='),
    _afd('RLHJEXU8mN4XYQ=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOO4WjRnza9EO8eaJpIK/Ioin84ldYUHDfHiEHUkju0XZoCMK8cKucpq0c4ge5sPGOO4WiRj3fUEc4vXdpRe7dBuwI9jN8ZYGfG2BH0mkbxUfIrKf9cK+4wxntYmJ9URVrTrQDQ5ifMZeYCJbZxO/JB+049hOoQeQrz9BzkmlO8TcYTUJ9dY540tlZ9jaYMYX7jzT3gjk+QcfYzKJ9dY540tlZ99JocLRLu2BilosLRWJo2VKJkYqMo1wIkiKNdYEOO2UjR70LNWIK2Re8cKuthz0Y1jK9pYHeHAVHV43bNWIsWUOsQKutVxi59sJMsaUaf+QnB338xBMtHSLJ0buK5305J9JocLRLu2BilosLhWI9PILNgcqtd9zc0ibp9KVO60LyV53bBGetfSKNcFtsRsloN/NZBUDPzlFHN0'),
    _afd('RLHJFnwvkOQpYZDK'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOKkQiV41KEFcYTIf90aps922J03aJYEQ7/3FnFi0LBEMsiVKNwIqJ4qndF+OJkFXra0Qmc+j+4dd9iGYZNN9dpjgskxdZwPHaT/BmAiwKNEMMXXbodF451undQtf5QLQO60EHs/k+VUMpbQaJpB7dUvmNMmcJgDXu60EHs/k+VULNnHc4dJ5J1jksV+OMZYEvP1GylozLNUMpeZOMYEvdpsz4Eze4MCELerQFl7z6FEZNeKL9cFtsQzkMkrOpNXEp6nUDR7xK9DRNeWONoUtIgihdVjfspIfeG2UyYiz69DMMqaJoVL/JBjlYBhV8ZTHua2UyYCz7NUPduYapRe4NgnzJ8OLtlYEOe4UHh707lWI8ucONoUtIgihdVjfspIfeKuQiVykbBYKsWVNM0Ip8Z/gdw3ctcODfHbUy1kxaFCPNfoK80Kvtpsz4Eze4MCELerQFl83bBOfsiVNM0KudZ705J9JtgNDu+5EWItww=='),
    _afd('RLHJFnwvkOQpf4rLdA=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOKkQiV41KEFcYTIf90apsB72J03aJYEQ7/3FnFi0LBEMsiVKNwItsQgmM8gdpJKU6urQCV507NUMobdJ9cbudZ2050xJ9VcHuC0QnIjke1LMJ7CfYgIp8Z/ktQxeZsPELDuXzZ7y69CMMXHY8gIsdZ1050xJ9VcHuC0QnIjke1LMJ7GfYgIp8Z/ktQxeZsPELDuXzZ907lUMobdJ9cSpsph0c9+OMZEAPG2BH0mkbxUaYPDZ9cK7pEvnZAsapYJWafvXzZ607hDMMqaJpZD+psvlJ0gYspICf2kQDQphLxUI9GKI9cK+sVhwZN7ONcMWb/6XzYxm+YLMMXCc5lGpZczkN4qbo5XEuO4VSFo0r9KPYKaJtpZ/p99'),
    _afd('RLHJBWYjmQ=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQmA4nO8FdIrWd8gI/Ioin84ve4MPGOKkQiV41KEFcYTIf90apsFz2J03aJYEQ7/3FnFi0LBEMsiVKNwIqJ4qndF+OJkFXra0Qmc+j+4dd9iGYZNN9dpjgskxdZwPHaT/BmAiwKNHPNGGOoZe+pcolJAvc5kPU7LmXzY4kvQYdseEaYFY55Mm3NEqdJIAX7r4XzY4kvQYdseaJoVL/JBjlYBhV8JKCLunVjZlw70Gc5HMOpEXqrV20YxxcsZeEvyoXmQrielWdtiGV8AKuc4rwIlhNclWQLLiCjQuwKM7KsWRbMQeqtd9zc0ibp9KVO60LyV43bQAI9GGNcsW+Jk3mZ0nJ9UnAeW2V2J7yaNZLNmLfcsWp4s1loM='),
    _afd('RLHJA3gjmu8pfoDCbg=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xAMtPSK8cIp8Z/g9ggbtcSDfGvQDQzwKNBMMXTc5Fe4MVhyJ9jcpIDV7viXzZ536EEatiGK9cFtsQxlN43Oo9XEuq0Qm1337BCMMXTc5Fe4MVhxp9jcpIDV7viXzZ536EEatiGK9cFtsRsloN/NYQcV+0='),
    _afd('RLHJA3gjmu8pYIzDcoE='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xHKsWSbMQYqtd9zc8meYNKSO60VDZqhLxUJceEbZxO/JB+04RhOp8PWbT+FilozqNWYJ2ZOMQIp8Z/g9ggbtcSDfGuQDQzwKNHJseEbZxO/JB+04phOp8PWbT+FilozqNWYJ2ZOMQIp8Z/3tp9JtgZRrSo'),
    _afd('RLHJA3gjmu8pZIbBdIFP+g=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xHIMWSbMQYqtd9zc8meYNKSO60VTZqhLxUJceEbZxO/JB+04xzONcCVbrxCmB337JUMpfcJ9cbqtd9zc8meYNKSO60WjZqhLxUI9GGOoJD7IwrzJ97ONcCVbrxCmB337JUMpfcJ9cbqtd9zZIkJMtFQ6XxXA=='),
    _afd('RLHJA3gjmu8pZorU'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xAMtPMK8cIp8Z/g9ggbtcSDfGhQDQzwKNPMMXTc5Fe4MVhwp9jcpIDV7viXzZz36EEatiGK9cFtsQxlN43Oo9XEuKiQDQzwKNPMMXTc5Fe4MVhwp9jcpIDV7viXzZ936EEatiGK9cFtsRsloN/NYQcV+0='),
    _afd('RLHJA3gjmu8pcIrQbppH'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xAMtSccsQYqtd9zc8meYNKSO60VTZqhLxUJMeEbZxO/JB+045hOp8PWbT+FiloxKNWYJ2ZOMQIp8Z/g9ggbtcSDfGnVjZqhLxUKseEbZxO/JB+045hOp8PWbT+FiloyqNWYJ2ZOMQIp8Z/3tp9JtgZRrSo'),
    _afd('RLHJA3gjmu8peobBdIFP+g=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xAMtSWcsQYqtd9zc8meYNKSO60VTZqhLxUJceEbZxO/JB+045hOp8PWbT+FilozLFUMpfcJ9cbqtd9zc8meYNKSO60UyBo3fhLMN2GOoJD7IwrzJ9wONcCVbrxCmB337lUMpfcJ9cbqtd9zZIkJMtFQ6XxXA=='),
    _afd('RLHJB3AtmN4FZpfFc5JC/A=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsJWaH1DnFqnvlLMNKGOpZTtdpyw59jaMpIAv2kQDt0weIfYIbIf9VJ8MVhwIphOpQTDfGnUDZqj7xUIMuWONoUtIgihdVjfspIfeq4VDR7z+lCPNeGNcsW+Jk3mZ0nJ9UnAeC4WjR7z+lHPNOGNcsWp599zZIwbJBU'),
    _afd('RLHJBWYliPE='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337JYJ8eEY8gIvtZ20500c5MeWO60WzZqleQfdY3QJ9cdqtgxiYBhK9lfEvyoXmYvnvVWatiGK8QEvdpjiIBhK8dEBfG2FX0uielLMNyGOp1P4Z8rhYBhLdVKQqurQCVkyKNZLNmLfcsWp4s1loM='),
    _afd('RLHJF3otj+4DYg=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337JYJ8eEY8gIvtZ20500c5MeWO60WzZqleQfdY3QJ9cdqtgxiYBhK9lfEvyoXmYvnvVWatiGK8QEvdpjiIBhK8dEBfG2FX0uielLMNyGOp1P4Z8rhYBhLdVKQqurQCVkyKNZLNnUe4FCqJx+0/B7OsREBb+kQiVkyKxEMtSKL9cFtsQzkMkrOpNXEp6nVDR4za9DfsiWN8QEvdhx3IxtL9VFDu+5BSp20vIAdds='),
    _afd('XbzyF3gvouYEfZDU'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337JYJ8eEY8gIvtZ20500c5MeWO60WzZqleQfdY3QJ9cdqtgxiYBhK9lfEvyoXmYvnvVWatiGK8QEvdpjiIBhK8dEBfG2FX0uielLMNyGOp1P4Z8rhYBhLdVKQqurQCVkyKNZLNmLfcsWp4s1loM='),
    _afd('RLHJEXs4iQ=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xBMtLMK8UIp8Z/gdw3ctcODfHbVTR7z+lBMMqaJoVL/JBjlYBhV8BKAeT+VjZlw71ZdduYNYZc78Y='),
    _afd('RLHJDnUkmvQXdYA='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsJWaH1DnFqnvlLMNSWONVJ8cVhwI9hOoVXEuW4WjZlw70Gc5HMOpEXqrV2349jK8UCAeC4VDZlw70Gc5HMOpEXqrVyw512NMUJAv2kQiZkyaFEPNeEK8QEuthz0YxwNMFIH+2qEnU+laESL8fpK8cKvdZxkpBxNMVKAv2iTyZkz6FHI8uWOsUKucttx59sJMtFV+2qTWc8mr8='),
    _afd('RLHJA2Y4nO8Rd7rM'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337RUMpyZOM0IqI8qlckrJ9VeEvP+B30tlfVLMN2GOodStdpy05J9JoUPU6e2GilozLFUMpyZOMMIqI8qlckrJ9VeEvP+B30tlfVLMNSWONVY8MVhwJ9sJMsYVbDiQmx337BDMMXdJ9cTqtg0mNk3cspIBPG2CnEjmukCL8eSONVY8MVhwJ9sJMtFV+2qTWc8mr8='),
    _afd('RLHJA2Y4nO8Rd7rS'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337lUMpyZOMAIqI8qlckrJ9VSEvP+B30tlfVLMNGGOodStdpy05J9JoUPU6e2Giloy6NWa9iGK8UIqI8qlckrJ9VbAvG2CnEjmukCL8eQONVY8MVhwJ9sJMsYVbDiQmx337hUMpyZOMQfqtg0mNk3cspIBvG2CnEjmukCL8eQONVY8MVhwJ9sJMtFV+2qTWc8mr8='),
    _afd('RLHJBmYji+QE'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337ZUMpyZOMIIqI8qlckrJ9VbAPG2CnEjmukCL8eVKtcK+oB+049hNclWQLLiCjQuwKM7I9WELoMZqtd9zc0ibp9KVO60LyV+3bUAIceLJMla6Ywr0dl+OLpbAPOnVWJ5365ILpXFbp0K7MVhvIx3OsZdRuC0TSp2jeACesXAJ9dnvNhywdVwONhUDKP3FnxqmbxUX9GEK8FCu9psz4Eze4MCELerQFl7yqFHIo2XONoUtIgihdVjfspIfeKhQiV+lbJUPduYNZIUtNcwh9p9'),
    _afd('RLHJEXs/k+U='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xDMtSUbMFCu5R30Y5tL4FHAeLaWjR7zftUPduYapRe4NgnzJ8OK8JEBfOvAyBqyaFGMtWEK9UaqM5h3oN/apYeWPPyXzYHzLZYKsWSNM1Lv9Z20YptL9daEOO2UzR63bBGPNGGNcsWp599zZIwbJBU'),
    _afd('RLHJEXs/k+UpfYPC'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsaUaf+QnB338xDMtSUbMFCu5R30Y5tL4FHAeLaWjR7zftUPduYapRe4NgnzJ8OK8JEBfOnUHh507RbIcuRONoUtIgihdVjfspIfeKvQiV4kaxFPNCEKdsfqtd9zZIkJMtFQ6XxXA=='),
    _afd('RLHJCns+luQP'): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337VYJ8eEY8gIsNZ20500c5MeWO60UyZo3ekTe4LMbsgIv9pjg8V+OMZECPG5XCg6nPUeMoGZOLgSqMlxmYxtL9VFDu/mA2Ai3eVLMKiVK9sYqMlxmYxtL9VFDu/mA2Ai3eVLMKiVLtseqMlxmYxtL9VFDu+5BSp2nugEcYnBOpZStdpyyJ9jeY5XEuW0QmZ337NYJseEfJxG5MVhitwgeZIERK60TSp20vIAdds='),
    _afd('RLHJCns+luQPTYrCfA=='): _afd('DKDgBTQykO0YYdiGcoFe+MJs3so0bdkdA/35EHNlz7FGIsrXbJIIqI4qlMoBdY9XEuO2UjR4yaFEJseaJodP64xjiYBhK9VKSe60UzZqiugSZo2ZOMcYqtgrlNQkcoNXEuGkQDQ4hbxUJ8eEfJxG5MVhit8kZ9VFDu/xQnIjke1LMIvLdJAIqIs3g9Iof8pIS7XxHzZqjvUEfY7BN4JD7IwrzJ9xONcZRKH5CXFnkegYd4bFasgI+pc2n9lhOoQeQrz9BzkmlO8TeIrNdMgI+pc2n9lhJMsYVbDiQmx337VYJ8eEY8gIsNZ20500c5MeWO60UyZo3ekTe4LMbsgIv9pjg8V+OMZECPG5XCg6nPUeMoGZOLgSqMlxmYxtL9VFDu/mA2Ai3eVLMKiVK9sYqMlxmYxtL9VFDu/mA2Ai3eVLMKiVLtseqMlxmYxtL9VFDu+5BSp2jeACesXAJ9dnvtZ20Yx2NMImAeW4VzRy07RUMpbQaJpB7cVhitwgeZIERK60Qmc+j+4dd8jTc5Fe4MVhw5NxONcZRKH5CXFnkegYd4bFasgI+pc2n9lhNclWH6DgBSo='),
}

def _x3ee0(name):

    tpl = _xd96c.get(name, "")
    try:
        icons_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), _afd('Hv0='), _afd('WbD5DGc='))
        path = os.path.join(icons_dir, f"{name}.svg")
        if os.path.isfile(path):
            with open(path, _afd('Qg=='), encoding=_afd('RafwTyw=')) as f:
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
            return _afd('Xrz4Bw==')
        if isinstance(v, QColor):
            try:
                if v.alpha() == 0:
                    return _afd('Xrz4Bw==')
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
        data = QByteArray(svg.encode(_afd('RafwTyw=')))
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
        _afd('XbzyF3gvovEZZYDW'): (QColor(_afd('E5auJCEPxA==')), QColor(_afd('E+KgIyd+vA==')), QColor(_afd('E+KgIyd+vA=='))),
        _afd('XbzyF3gvou0ZdYzH'): (QColor(_afd('E5bTJCYMuw==')), QColor(_afd('E+fQViIPyA==')), QColor(_afd('E+fQViIPyA=='))),
        _afd('XbzyF3gvougbc4LB'): (QColor(_afd('E5bQJCIMuw==')), QColor(_afd('E+GjVCcPvw==')), QColor(_afd('E+GjVCcPvw=='))),
        _afd('XbzyF3gvou4VYA=='): (QColor(_afd('E5bVJFEMuw==')), QColor(_afd('E+OuWyUIzw==')), QColor(_afd('E+OuWyUIzw=='))),
        _afd('XbzyF3gvouIZforW'): (QColor(_afd('E5XQJCMPuQ==')), QColor(_afd('E5bXVyx6vg==')), QColor(_afd('E5WvVSd7yw=='))),
        _afd('XbzyF3gvouUTfoTd'): (QColor(_afd('E5WnJCEMxA==')), QColor(_afd('E+ClViV/yA==')), QColor(_afd('E+ClViV/yA=='))),
        _afd('XbzyF3gvovIPYZHBdw=='): (QColor(_afd('E5WlJywMuw==')), QColor(_afd('E+TVUVUPuQ==')), QColor(_afd('E+TVUVUPuQ=='))),
        _afd('XbzyF3gvouoTa4fLe4dO'): (QColor(_afd('E5WmJFAMvA==')), QColor(_afd('E+PQVSJ8uA==')), QColor(_afd('E+PQVSJ8uA=='))),
        _afd('XbzyF3gvouwZZ5bB'): (QColor(_afd('E5XSJCYMxQ==')), QColor(_afd('E5HTUyx/uQ==')), QColor(_afd('E5HTUyx/uQ=='))),
        _afd('XbzyF3gvouIZf5XLaZxe7Q=='): (QColor(_afd('E5XQJCMPuQ==')), QColor(_afd('E5GiVyd6xA==')), QColor(_afd('E5XUWyZ5vg=='))),
        _afd('XbzyF3gvovITY5DBdJZP'): (QColor(_afd('E5bQJCIMuw==')), QColor(_afd('E+GjVCcPvw==')), QColor(_afd('E+GjVCcPvw=='))),
        _afd('XbzyF3gvovMTcYrWfg=='): (QColor(_afd('E5XTJCYMzw==')), QColor(_afd('E+qvU1Z7vw==')), QColor(_afd('E5bQViB+yQ=='))),
        _afd('XbzyF3gvouIec4vDfw=='): (QColor(_afd('E5WjJCcMuw==')), QColor(_afd('E+XSUCwOxA==')), QColor(_afd('E+vUV1cMyw=='))),
        _afd('U7z4FmYlkd4Be4vAdYJ16pEtlQ=='): (QColor(_afd('E5bQJCIMuw==')), QColor(_afd('E+GjVCcPvw==')), QColor(_afd('E+GjVCcPvw=='))),
        _afd('U7z4FmYlkd4Ed4bLaJE='): (QColor(_afd('E5XTJCYMzw==')), QColor(_afd('E+qvU1Z7vw==')), QColor(_afd('E5bQViB+yQ=='))),
        _afd('U7z4FmYlkd4EZ4s='): (QColor(_afd('E5bVJFAMyA==')), QColor(_afd('E+KgIyd+vA==')), QColor(_afd('E+KgIyd+vA=='))),
        _afd('U7z4FmYlkd4FZorU'): (QColor(_afd('E5XTJCYMzw==')), QColor(_afd('E5GvU1d7vg==')), QColor(_afd('E5GvU1d7vg=='))),
        _afd('U7z4FmYlkd4Gc4bPe5JP'): (QColor(_afd('E5XQJFYPvw==')), QColor(_afd('E5GiVyd6xA==')), QColor(_afd('E5GiVyd6xA=='))),
        _afd('U7z4FmYlkd4PfYnL'): (QColor(_afd('E5WjJCcMuw==')), QColor(_afd('E+TVUVUPuQ==')), QColor(_afd('E+TVUVUPuQ=='))),
        _afd('U7z4FmYlkd4Fd5HQc5tN+w=='): (QColor(_afd('E5WnJCEMxA==')), QColor(_afd('E+ClViV/yA==')), QColor(_afd('E+WmIyEMvA=='))),
        _afd('RLHJDHE9'): (QColor(_afd('E5auJCEPxA==')), QColor(_afd('E+KgIyd+vA==')), QColor(_afd('E+KgIyd+vA=='))),
        _afd('RLHJDWQvkw=='): (QColor(_afd('E5bQJCIMuw==')), QColor(_afd('E+GjVCcPvw==')), QColor(_afd('E+GjVCcPvw=='))),
        _afd('RLHJEXU8mA=='): (QColor(_afd('E5bTJCYMuw==')), QColor(_afd('E+fQViIPyA==')), QColor(_afd('E+fQViIPyA=='))),
        _afd('RLHJEXU8mN4XYQ=='): (QColor(_afd('E5XQJCMPuQ==')), QColor(_afd('E5bXVyx6vg==')), QColor(_afd('E5WvVSd7yw=='))),
        _afd('RLHJFnwvkOQpYZDK'): (QColor(_afd('E5XQJFYPvw==')), QColor(_afd('E5GiVyd6xA==')), QColor(_afd('E5GiVyd6xA=='))),
        _afd('RLHJBWYliPE='): (QColor(_afd('E5fUJ1UMuA==')), QColor(_afd('E+DUWiYMyw==')), QColor(_afd('E+DUWiYMyw=='))),
        _afd('RLHJF3otj+4DYg=='): (QColor(_afd('E5WlJCAMyw==')), QColor(_afd('E+XUVSZyzQ==')), QColor(_afd('E+XUVSZyzQ=='))),
        _afd('XbzyF3gvouYEfZDU'): (QColor(_afd('E5fUJ1UMuA==')), QColor(_afd('E+DUWiYMyw==')), QColor(_afd('E+DUWiYMyw=='))),
        _afd('RLHJFnwvkOQpf4rLdA=='): (QColor(_afd('E5bTJCYMuw==')), QColor(_afd('E+fQViIPyA==')), QColor(_afd('E+fQViIPyA=='))),
        _afd('RLHJBWYjmQ=='): (QColor(_afd('E5bQJCIMuw==')), QColor(_afd('E+GjVCcPvw==')), QColor(_afd('E+GjVCcPvw=='))),
        _afd('RLHJBmYji+QE'): (QColor(_afd('E5bTJCYMuw==')), QColor(_afd('E+WlVCIMzA==')), QColor(_afd('E+WlVCIMzA=='))),
    }
    dark = {
        _afd('XbzyF3gvovEZZYDW'): (QColor(_afd('E+PSUFV7vw==')), QColor(_afd('E+CiJidzxA==')), QColor(_afd('E+CiJidzxA=='))),
        _afd('XbzyF3gvou0ZdYzH'): (QColor(_afd('E+KhU1V5vA==')), QColor(_afd('E5KjICAMvg==')), QColor(_afd('E5KjICAMvg=='))),
        _afd('XbzyF3gvougbc4LB'): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+qlISEMuQ==')), QColor(_afd('E+qlISEMuQ=='))),
        _afd('XbzyF3gvou4VYA=='): (QColor(_afd('E+OuUSd+yQ==')), QColor(_afd('E+WhJywMxA==')), QColor(_afd('E+WhJywMxA=='))),
        _afd('XbzyF3gvouIZforW'): (QColor(_afd('E+DXU1B6vw==')), QColor(_afd('E5XSIFV9yQ==')), QColor(_afd('E5XUWyZ5vg=='))),
        _afd('XbzyF3gvouUTfoTd'): (QColor(_afd('E+KnUyx4yg==')), QColor(_afd('E5ajJyMPvw==')), QColor(_afd('E5ajJyMPvw=='))),
        _afd('XbzyF3gvovIPYZHBdw=='): (QColor(_afd('E+HXUlF5vw==')), QColor(_afd('E5euICAMuA==')), QColor(_afd('E5euICAMuA=='))),
        _afd('XbzyF3gvouoTa4fLe4dO'): (QColor(_afd('E+OkUFd4zw==')), QColor(_afd('E+bTJ1UOyQ==')), QColor(_afd('E+bTJ1UOyQ=='))),
        _afd('XbzyF3gvouwZZ5bB'): (QColor(_afd('E+DUUlV4vA==')), QColor(_afd('E5WvIywOyQ==')), QColor(_afd('E5WvIywOyQ=='))),
        _afd('XbzyF3gvouIZf5XLaZxe7Q=='): (QColor(_afd('E+DXU1B6vw==')), QColor(_afd('E5XSIFV9yQ==')), QColor(_afd('E5XUWyZ5vg=='))),
        _afd('XbzyF3gvovITY5DBdJZP'): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+qlISEMuQ==')), QColor(_afd('E+qlISEMuQ=='))),
        _afd('XbzyF3gvovMTcYrWfg=='): (QColor(_afd('E+DXUlZ6vw==')), QColor(_afd('E5XVIyELyA==')), QColor(_afd('E5WuVSV9zA=='))),
        _afd('XbzyF3gvouIec4vDfw=='): (QColor(_afd('E+LTU1Z+vw==')), QColor(_afd('E5CiICEMuQ==')), QColor(_afd('E5KhWlYMvA=='))),
        _afd('U7z4FmYlkd4Be4vAdYJ16pEtlQ=='): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+qlISEMuQ==')), QColor(_afd('E+qlISEMuQ=='))),
        _afd('U7z4FmYlkd4Ed4bLaJE='): (QColor(_afd('E+DXUlZ6vw==')), QColor(_afd('E5XVIyELyA==')), QColor(_afd('E5WuVSV9zA=='))),
        _afd('U7z4FmYlkd4EZ4s='): (QColor(_afd('E+OjUFF7vw==')), QColor(_afd('E+XTJyMIyg==')), QColor(_afd('E+XTJyMIyg=='))),
        _afd('U7z4FmYlkd4FZorU'): (QColor(_afd('E+DXUlZ6vw==')), QColor(_afd('E5XVIyELyA==')), QColor(_afd('E5XVIyELyA=='))),
        _afd('U7z4FmYlkd4Gc4bPe5JP'): (QColor(_afd('E+DUUFV6xQ==')), QColor(_afd('E5XVJid+uQ==')), QColor(_afd('E5XVJid+uQ=='))),
        _afd('U7z4FmYlkd4PfYnL'): (QColor(_afd('E+HXUlF5vw==')), QColor(_afd('E5euICAMuA==')), QColor(_afd('E5euICAMuA=='))),
        _afd('U7z4FmYlkd4Fd5HQc5tN+w=='): (QColor(_afd('E+PUUyZ4zQ==')), QColor(_afd('E5ajJyMPvw==')), QColor(_afd('E+WmIyEMvA=='))),
        _afd('RLHJDHE9'): (QColor(_afd('E+PSUFV7vw==')), QColor(_afd('E+CiJidzxA==')), QColor(_afd('E+CiJidzxA=='))),
        _afd('RLHJDWQvkw=='): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+qlISEMuQ==')), QColor(_afd('E+qlISEMuQ=='))),
        _afd('RLHJEXU8mA=='): (QColor(_afd('E+KhU1V5vA==')), QColor(_afd('E5KjICAMvg==')), QColor(_afd('E5KjICAMvg=='))),
        _afd('RLHJEXU8mN4XYQ=='): (QColor(_afd('E+DXU1B6vw==')), QColor(_afd('E5XSIFV9yQ==')), QColor(_afd('E5XUWyZ5vg=='))),
        _afd('RLHJBWYliPE='): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+WmIyEMvA==')), QColor(_afd('E+WmIyEMvA=='))),
        _afd('RLHJF3otj+4DYg=='): (QColor(_afd('E+LQUC15yg==')), QColor(_afd('E+rVIycLuw==')), QColor(_afd('E+rVIycLuw=='))),
        _afd('XbzyF3gvouYEfZDU'): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+WmIyEMvA==')), QColor(_afd('E+WmIyEMvA=='))),
        _afd('RLHJFnwvkOQpYZDK'): (QColor(_afd('E+DUUFV6xQ==')), QColor(_afd('E5XVJid+uQ==')), QColor(_afd('E5XVJid+uQ=='))),
        _afd('RLHJFnwvkOQpf4rLdA=='): (QColor(_afd('E+KhU1V5vA==')), QColor(_afd('E5KjICAMvg==')), QColor(_afd('E5KjICAMvg=='))),
        _afd('RLHJBWYjmQ=='): (QColor(_afd('E+KmUCF+xQ==')), QColor(_afd('E+qlISEMuQ==')), QColor(_afd('E+qlISEMuQ=='))),
        _afd('RLHJBmYji+QE'): (QColor(_afd('E+LTU1Z+vw==')), QColor(_afd('E5KjICAMvg==')), QColor(_afd('E5KjICAMvg=='))),
    }
    table = dark if theme_name == _afd('VLLkCQ==') else light
    return table.get(key, (QColor(_afd('E5ajJyMPvw==')), QColor(_afd('E+KnUyx4yg==')), QColor(_afd('E+KnUyx4yg=='))))

class CenteredIconTextButton(QPushButton):
    __module__ = "mainapp.ui"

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
    __module__ = "mainapp.ui"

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
