import base64 as _afb
_afk = b'\x92\xeb\xee\xb3l\xf6\xe4\xb67$,\x9bs=V\x94\xe5%\xdf\xd0\x8b\xc6\xa3\xca'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv












from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mainapp.zujian import app_settings
from mainapp.zujian.hotkey_config import (
    DEFAULT_HOTKEYS,
    HK_CARD_COLOR_GET,
    HK_CARD_COLOR_PICK,
    HK_CARD_COLOR_RANGE,
    HK_CARD_COLOR_RECT,
    HK_CARD_COLOR_START,
    HK_CARD_IMG_RANGE,
    HK_CARD_IMG_SHOT,
    HK_CARD_IMG_START,
    HK_CARD_OCR_RECT,
    find_hotkey_conflicts,
    normalize_hotkey_text,
    qt_to_hotkey_text,
)
from mainapp.zujian.lang_table import LANG_CODES, LANG_LABELS, get_text


_xb53e = _afd('mLiLxxifitFEYEX6H1IxtJ4FvbHorcS4/Z6A11bWx9BRQkr9FQZ26e90k7Hpo8/pwY6axwWYg8VjTVj3Fh0tnsUF//Doqc+l4NHOkF2Q1o8EExeRUx12tIdEvLvstMy//I/UkxiEhdhEVE3pFlMir+8F//CrpMy49o6ciUyYi9hSHybmeWwQ5oRIuvPYo9e++4WJwC+XltIXXya7Ux129oRGtLf5qdak9tHOkAqQgtBRQheRUx12tIdKrbTutJnqo5uWkx+ZiN9TBA/4EVlj8dQe1fCr5oOo/ZmK1h7bltdTTVnoSR1u5J0e1a2Bl+W484aLkD+TkMJeSkvoMFwk8KFMqbnvo9Hq6cuM0g+dg8RYUUL/SR118tZD67a9/YOo/ZmK1h7MxNhYSkmgU0BcxaNXvr3u5eGl5p+B3iifkt9TQV67CB009YZOuKLks82uqMvN1lmT09NVHwz5HE8y8Zcf/77kqMbxspbk4iCXhtNbB3/+EEk/+4txtqTno4OxmMvOk0yVi9pYVha7UAs0o9cd7+uB5oPqso2B3Rjbl99NQRa7Qg8m7N4v//Cr5sWl/J/DxAmfg95DHgytQw1tnsUF//Dpp8Ch9ZmBxgKS3pZDVk31AE035oBLq+uBu6mb3oqM1gDVt8NVQ170Bk0C/ZFJuvDwzIPqssuN3ACZlowXBxX4Eg438t4v//Cr5sWl/J/DwAWMgYwXFR7rCwZctMUF/7bkqNfn5Y6H1ASC3pYBFBygeR12tMVHvrPgodGl54WKiUyCltdZV1z6AVg44N4votraisKo94fN4QOBqtdaQQzgU145+IpX5fCo98X4q9jZiEyUhdVcQ170BlMyrsVRrbHltdOr4I6Ax1fWmbxmaE35FlF1xopSm7X4pYOxsoiB3wOE3pYUHU/6QFwwr8VDsL7/69Cj6I7Uk13ElM4MBE76EFYx5opQsbSx5te484Wdww2EgdhDHwzmeWwa9YdAs/Pbp8SvwZ6MxwWCiNMXXwz4HFE55t8F/Onop5Cr9NDO1QOYkJtETVb+SR1nppVd5PDpp8Ch9ZmBxgKS3pZDVk31AE035oBLq+uru6mbwYic3ACapcRSRQzgU183945Crb/+qMfwsp+c0gKFlNdFQULvSB00+5dBuqKx5s2l/I7VkxH8teVUVkP3H3wk8YQF4fDakcqu9Y6ak1LWteFeQEv+Bx0ttIdEvLvstMy//I/UkxiEhdhEVE3pFlMir8VY1YHYpdGl/oes0h7MktNFUEX4ElF27+8F//CrpMKp+Yyc3BmYgIwXB0qqFQ4wot4v//Cr5tSj9p+GiUzH1MZPHya7Ux12+YRXuLnl/IP6qeHOk0zWhtlFQEnpSR04+4tA5Nqr5oPq8ISc1wmEycRWQEXuAAd2oZVd5Nr2zPKZ8ZmB3wC0hcQNHkT6HVk68d9TuqL/r8Cr/suVuUzWxJZVRU/wFE854YtB5fCopZep8I/YiGbWxJYXRkPpF1gkuZdEu7n+tZnqp5uWiGbWxJYXSUX1XlUz/YJNq+qr9ZO66tDkk0zWxNtWVkvyHQd2pZVd5Nr2zPKZ8ZmB3wC0hcQNHkT6HVk68d9TuqL/r8Cr/tGG3BqTlpZMBE76EFYx5opQsbSx5oCrq4nd0F7NxMs9dX/4AVI6+KdEreqxrsKk9oeLiRqTlsJeR033SU0k8ZZWurSrvYOo84iF1B6ZkdhTHgy4EgQ0p4YX5PD2zPKZ8ZmB3wC0hcQNTEPpGkc5+pFEs/DwzIPqssuM0g+dg8RYUUL/SR118tRD7La9/anqssvO2wmfg95DHgyqQ00ur+8F//Crq8K49YKAiUzG37wXBAy7EVIk8IBX5fDlqc2vqeHOk0zWhtlFQEnpXk838IxQrOqr89OyqeGTuT2lh8RYSEDZEk9sro1EsbTno5mi/ZmHyQOYkNdbBFeRUx12tIdEvLvstMy//I/Uk0+V0NVVQBqgeR12tMVHsKLvo9Hn4IqK2hmF3pYCVFSgeR12tMVItr6mscqu5oPUk1/GlM4MLgy7Ux079ZdCtr6x5pK66tDkzmant9VFS0D3MVwkrt9Nvr7vqsbw+oSc2haZisJWSBbzHEsz5sVe/7Lqpcit4ISb3QjMxJVWHU6oEA9ttJgvjoPotMym/qmPwVbMhdJTCUDyHVhs4oBXq7nop8/msrq90B6ZiNp1RV6hSU4j9shJtr7u/NWv4J+H0A2axM0XTEnyFFUirsUV5PDpp8Ch9ZmBxgKS3pZDVk31AE035oBLq+urpMy49o6ciUyYi9hSHwzmeWwF95dKs7zJp9HwqIqK10GGhdFSHlr+AUk/94RJ8/DalcC4/YeC8Q2E3oxEUU62A1wx8d9TuqL/r8Cr/suVkw6Xh91QVkPuHVlstJFXvr74tsK494WaiEyL7udkR170H1EU9Zcf5bHvoo6m+4WLiQSZlt9NS0LvElF6tLR2vKLkqs+I85nUiR+DhptbTUL+SVU55oxfsL7/p8/q6cuZ2giCjIwXFBe7EVw1/4JXsKXlopnq5pmP3R+GhcRSSligU1855oFAreqrqMyk99DOzmant9VFS0D3MVwkrt9Eu7SmtsKt99GG3B6fntlZUE33Xx0Hx4ZXsLznhMK4qNGdxg7blNdQQRbzHE8/7opLq7Hn5tjq8IqN2AuEi8NZQBa7B083+pZVvqLuqNfxspbk')


_xadf0 = _afd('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')


_xb21b = ((_afd('d1th'), _afd('d1th')), (_afd('dlND'), _afd('dlND')), (_afd('d09J'), _afd('d09J')))

_xb646 = ((_afd('osXbyw=='), _afd('osXb')), (_afd('o5M='), _afd('ow==')), (_afd('o8Xbyw=='), _afd('o8Xb')), (_afd('oJM='), _afd('oA==')))

_xb113 = ((_afd('oNs='), 20), (_afd('oN4='), 25), (_afd('pts='), 40), (_afd('p9s='), 50))


# ── 「关闭软件时」= 每次询问 / 直接退出软件 / 最小化到托盘 ──────────────
# 三个选择落在老版本就有的三个配置键上, ini 布局与老卡片完全不变:
#     每次询问     -> 关闭窗口时提示=开, 记住选择=关
#     直接退出软件 -> 关闭窗口时提示=关            (主窗口 closeEvent 直接走退出)
#     最小化到托盘 -> 关闭窗口时提示=开, 记住选择=开, 默认动作=最小化到托盘
# 于是老 ini 读出来行为不变; 关闭弹窗里勾的「记住我的选择」也会反过来
# 体现在这个下拉框上 (两边共用同一份配置)。
_CLOSE_ASK_KEY = _afd('d25dWvtbAxygwaM4largcmq1OHQx')
_CLOSE_REMEMBER_KEY = _afd('d25dWvtbAxygwaM4m5PmcFiqNlACIChj')
_CLOSE_ACTION_KEY = _afd('d25dWvtbAxygwaM4mobOfEuBOlojIh5W')
CLOSE_ACTION_ASK = _afd('dERhVcBXDBmVzbs1')
CLOSE_ACTION_EXIT = _afd('e2tuVutM')
CLOSE_ACTION_TRAY = _afd('dHduVtx5ATqhwaQrlbTOc369')

CLOSE_ACTION_ITEMS = (
    (_afd('8YeBwAmphdVDTUP1LFwl/w=='), CLOSE_ACTION_ASK),
    (_afd('8YeBwAmphdVDTUP1LFgu/ZE='), CLOSE_ACTION_EXIT),
    (_afd('8YeBwAmphdVDTUP1LEkk9Zw='), CLOSE_ACTION_TRAY),
)


def close_action_of(values) -> str:
    """配置 -> 下拉框当前值 (与主窗口的判定保持一致: 记住的选择优先)。"""
    try:
        v = dict(values or {})
    except Exception:
        v = {}
    if bool(v.get(_CLOSE_REMEMBER_KEY, False)):
        return CLOSE_ACTION_TRAY if str(v.get(_CLOSE_ACTION_KEY, CLOSE_ACTION_TRAY)) == CLOSE_ACTION_TRAY else CLOSE_ACTION_EXIT
    return CLOSE_ACTION_ASK if bool(v.get(_CLOSE_ASK_KEY, True)) else CLOSE_ACTION_EXIT


def close_action_values(action) -> dict:
    """下拉框选择 -> 三个底层配置键。"""
    a = str(action or "")
    if a == CLOSE_ACTION_TRAY:
        return {_CLOSE_ASK_KEY: True, _CLOSE_REMEMBER_KEY: True, _CLOSE_ACTION_KEY: CLOSE_ACTION_TRAY}
    if a == CLOSE_ACTION_EXIT:
        return {_CLOSE_ASK_KEY: False, _CLOSE_REMEMBER_KEY: True, _CLOSE_ACTION_KEY: CLOSE_ACTION_EXIT}
    return {_CLOSE_ASK_KEY: True, _CLOSE_REMEMBER_KEY: False, _CLOSE_ACTION_KEY: CLOSE_ACTION_TRAY}


def _x1d9f() -> bool:
    
    try:
        from mainapp.ui import current_theme
        return current_theme().name == _afd('9oqc2A==')
    except Exception:
        return False


class KeyCaptureButton(QPushButton):
    





    captured = Signal(str)

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._capturing = False
        self._conflict = False
        self._hotkey = normalize_hotkey_text(text) or ""
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumWidth(150)
        try:
            self.clicked.connect(self._on_clicked)
        except Exception:
            pass
        self._refresh_text()



    def hotkey_text(self) -> str:
        return self._hotkey

    def set_hotkey_text(self, text: str) -> None:
        norm = normalize_hotkey_text(text)
        self._hotkey = norm or ""
        self._refresh_text()

    def set_conflict(self, conflict: bool) -> None:
        self._conflict = bool(conflict)
        self._apply_style()



    def _on_clicked(self):
        if not self._capturing:
            self._capturing = True
            self._refresh_text()
            self._apply_style()
            try:
                self.setFocus()
            except Exception:
                pass

    def _finish_capture(self):
        self._capturing = False
        self._refresh_text()
        self._apply_style()

    def _refresh_text(self):
        if self._capturing:
            try:
                from mainapp.zujian.lang_table import get_text
                hint = get_text(_afd('6IOx8CI='), _afd('8YqexxmEgelfTULv'))
                try:
                    from mainapp.zujian import app_settings
                    lang = str(app_settings.load_settings().get(_afd('ekRDW8R2'), _afd('6IOx8CI=')) or _afd('6IOx8CI='))
                    hint = get_text(lang, _afd('8YqexxmEgelfTULv'))
                except Exception:
                    pass
                self.setText(hint)
            except Exception:
                self.setText(_afd('ekRZVeB/AiCHw7YfloL9cmiSNkQlJCNsssOrwA/WATmhwpoTWg=='))
        else:
            try:
                from mainapp.zujian.lang_table import get_text
                from mainapp.zujian import app_settings
                lang = str(app_settings.load_settings().get(_afd('ekRDW8R2'), _afd('6IOx8CI=')) or _afd('6IOx8CI='))
                unset = get_text(lang, _afd('+oCxxgKFgcI='))
            except Exception:
                unset = _afd('dHdEW8JIAwuZ')
            self.setText(self._hotkey or unset)

    def _apply_style(self):
        if self._capturing:
            css = _afd('8ISc1wmE3pYFVFS7AFI6/YEF/LXt8pf+ptDO0Q2Vj9FFS1n1Fwd2t4NAueLt9Jjq8YSC3B7MxJVVHR34Ql5t')
        elif self._conflict:
            css = _afd('8ISc1wmE3pYGVFS7AFI6/YEF/LXt8pf+ptDO0AOai8QNBA//EA9gptMe')
        else:
            css = ""
        try:
            if css:
                self.setStyleSheet(_afd('w7ubwAS0kcJDS0K7CA==') + css + _afd('spuP1wifitENBBjrCx1u5J0e/60='))
            else:
                self.setStyleSheet("")
        except Exception:
            pass

    def keyPressEvent(self, event):
        if not self._capturing:
            super().keyPressEvent(event)
            return
        try:
            key = int(event.key())
            mods = int(event.modifiers().value)
        except Exception:
            return
        if key == int(Qt.Key_Escape):

            self._finish_capture()
            return

        if key in (int(Qt.Key_Control), int(Qt.Key_Shift), int(Qt.Key_Alt), int(Qt.Key_Meta)):
            return
        text = qt_to_hotkey_text(key, mods)
        if text is None:
            return
        self._hotkey = text
        self._finish_capture()
        try:
            self.captured.emit(text)
        except Exception:
            pass

    def focusOutEvent(self, event):
        if self._capturing:

            self._finish_capture()
        super().focusOutEvent(event)


class SettingsDialog(QDialog):
    


    _REC_HOTKEY_NAMES = (
        (_afd('dWhDWvhYAQuiwaQtloHWcUKu'), _afd('+oCxwQmVu8VDRV7v')),
        (_afd('dWhDWvhYAQuiwaQtlafUcWS5'), _afd('+oCxwQmVu8ZWUV/+')),
        (_afd('dWhDWvhYAQuiwaQtlrLAclOt'), _afd('+oCxwQmVu9VWSk/+Hw==')),
        (_afd('dWhDWvhYAS2pwrgl'), _afd('+oCxwwCXnQ==')),
        (_afd('dWhDWvhYATerwoE5lqbIcnGb'), _afd('+oCxwwCXnelEUEPr')),
        (_afd('dWhDWvhYAgO8zIMOlq35cWS5'), _afd('+oCxxwmFkOlDS0v8H1g=')),
    )

    _MASTER_HOTKEY_NAMES = (
        (_afd('dWhDWvhYDAmnzI0X'), _afd('+oCxwRmY')),
        (_afd('dWhDWvhYATerwoE5'), _afd('+oCxwBiZlA==')),
        # 运行管理面板的四个开关 (面板常驻桌面, 主程序最小化时也要能按)
        ("热键全部运行", "hk_rm_start_all"),
        ("热键全部停止", "hk_rm_stop_all"),
        ("热键运行管理显示", "hk_rm_show"),
        ("热键运行管理锁定", "hk_rm_lock"),
    )
    _CANVAS_HOTKEY_NAMES = (
        (_afd('dWhDWvhYAwqhw5cf'), _afd('+oCx1B6ZkcY=')),
        (_afd('dWhDWvhYDBGUw5cf'), _afd('+oCxxgKRltlCVA==')),
        (_afd('dWhDWvhYARK6waQt'), _afd('+oCx0AOGnQ==')),
        (_afd('dWhDWvhYAwSvzJgv'), _afd('+oCxww2FkNM=')),
        (_afd('dWhDWvhYATOfzawS'), _afd('+oCxwAmagdVDe033Hw==')),
        (_afd('dWhDWvhYDTG6wb0mlq3b'), _afd('+oCxwQmYhdtS')),
        (_afd('dWhDWvhYAT6XzbU/'), _afd('+oCx1wmagcJS')),
    )

    # 识别卡片快捷键: **只在对应卡片的设置窗口打开时生效**, 所以同一个键可以在
    # 不同卡片上重复设置 (冲突判定按作用域分组, 见 hotkey_config.hotkey_group)。
    # 设置键常量直接用明文的, 免得这里再塞一堆 _afd。
    _COLOR_HOTKEY_NAMES = (
        (HK_CARD_COLOR_PICK, "hk_card_color_pick"),
        (HK_CARD_COLOR_RANGE, "hk_card_color_range"),
        (HK_CARD_COLOR_GET, "hk_card_color_get"),
        (HK_CARD_COLOR_START, "hk_card_color_start"),
        (HK_CARD_COLOR_RECT, "hk_card_color_rect"),
    )
    _OCR_HOTKEY_NAMES = (
        (HK_CARD_OCR_RECT, "hk_card_ocr_rect"),
    )
    _IMAGE_HOTKEY_NAMES = (
        (HK_CARD_IMG_RANGE, "hk_card_img_range"),
        (HK_CARD_IMG_SHOT, "hk_card_img_shot"),
        (HK_CARD_IMG_START, "hk_card_img_start"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._values = dict(app_settings.load_settings())
        self._lang = str(self._values.get(_afd('ekRDW8R2'), _afd('6IOx8CI=')) or _afd('6IOx8CI='))
        self.setWindowTitle(self._t(_afd('4Y6axwWYg8VoUEXvH1g=')))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass


        try:
            self.setAttribute(Qt.WA_StyledBackground, True)
        except Exception:
            pass
        self.resize(640, 720)

        self._capture_buttons: dict[str, KeyCaptureButton] = {}
        # 快捷键行的标题也要跟着显示当前键 (「取色（F12）」), 与卡片按钮同一套规则。
        self._hotkey_label_specs = []
        self._dirty = False
        self._is_dark = _x1d9f()
        self._apply_theme(self._is_dark)

        root = QVBoxLayout()
        root.setContentsMargins(18, 16, 18, 12)
        root.setSpacing(0)
        root.addLayout(self._build_header())
        root.addSpacing(14)
        root.addWidget(self._build_scroll_body(), 1)
        root.addSpacing(10)
        root.addLayout(self._build_footer())

        self.setLayout(root)
        self._refresh_conflicts()
        self._refresh_action_buttons()
        self._refresh_hotkey_labels()



    def _t(self, key: str) -> str:
        
        try:
            return get_text(self._lang, key)
        except Exception:
            return str(key or "")

    def _theme_display(self, zh_value):
        
        zh = str(zh_value or _afd('dlFAW+VE'))
        if zh == _afd('dlFAW+VE'):
            return self._t(_afd('+52xxwSTidNoSEX8G0k='))
        if zh == _afd('dHF5W+VE'):
            return self._t(_afd('+52xxwSTidNoQE3pGA=='))
        return zh

    def _theme_value(self, display_text):
        
        d = str(display_text or "")
        if d == self._t(_afd('+52xxwSTidNoSEX8G0k=')):
            return _afd('dlFAW+VE')
        if d == self._t(_afd('+52xxwSTidNoQE3pGA==')):
            return _afd('dHF5W+VE')
        return d

    def _apply_theme(self, is_dark: bool) -> None:
        
        self._is_dark = bool(is_dark)
        try:
            self.setStyleSheet(_xadf0 if self._is_dark else _xb53e)
        except Exception:
            pass

    def _theme_changed(self, values: dict) -> None:
        
        try:
            want_dark = str(values.get(_afd('dlNVWs5uAh6WwZAU'), "")).strip() in app_settings._DARK_THEME_VALUES
            if want_dark != self._is_dark:
                self._apply_theme(want_dark)
        except Exception:
            pass



    def _build_header(self):
        
        row = QVBoxLayout()
        row.setContentsMargins(2, 0, 2, 0)
        row.setSpacing(3)
        title = QLabel(self._t(_afd('4Y6axwWYg8VoUEXvH1g=')))
        title.setObjectName(_afd('wY6axwWYg8VjTVj3Fg=='))
        f = title.font()
        f.setPointSize(16)
        f.setBold(True)
        title.setFont(f)
        row.addWidget(title)
        sub = QLabel(self._t(_afd('4Y6axwWYg8VoV1n5B1Qi+IA=')))
        sub.setObjectName(_afd('woqJ1j+DhsJeUED+'))
        try:
            sub.setWordWrap(True)
        except Exception:
            pass
        row.addWidget(sub)
        return row

    def _build_scroll_body(self):
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        try:
            scroll.setFrameShape(QFrame.NoFrame)
        except Exception:
            pass
        content = QWidget()
        lay = QVBoxLayout(content)
        lay.setContentsMargins(2, 0, 10, 0)
        lay.setSpacing(0)


        lay.addWidget(self._section_title(_afd('4Y6N7AuTitNFRUA=')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        self.geo_check = QCheckBox()
        self.geo_check.setChecked(bool(self._values.get(_afd('ekVeV9F5AxygwaM4l4Dbc1iL'), True)))
        self.geo_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOEgdtSSU7+AWIx8Yo='), _afd('+5+L3jOEgdtSSU7+AWIx8Yp6u7X4pQ=='), self.geo_check)
        lay.addWidget(card)


        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7A2GlNNWVk31EFg=')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        self.theme_combo = QComboBox()
        self.theme_combo.addItems([self._t(_afd('+52xxwSTidNoSEX8G0k=')), self._t(_afd('+52xxwSTidNoQE3pGA=='))])
        try:
            self.theme_combo.setCurrentText(self._theme_display(str(self._values.get(_afd('dlNVWs5uAh6WwZAU'), _afd('dlFAW+VE')))))
        except Exception:
            pass
        self.theme_combo.currentIndexChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOCjNNaQQ=='), _afd('+5+L3jOCjNNaQXP/Fk41'), self.theme_combo)
        self.grid_check = QCheckBox()
        self.grid_check.setChecked(bool(self._values.get(_afd('dVZ/VcxKAwyI'), False)))
        self.grid_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jORlt9T'), _afd('+5+L3jORlt9Te0j+AF4='), self.grid_check)
        self.straight_check = QCheckBox()
        self.straight_check.setChecked(bool(self._values.get(_afd('dXBaVNZJ'), False)))
        self.straight_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOFkMRWTUvzBw=='), _afd('+5+L3jOFkMRWTUvzB2Iy8ZZG'), self.straight_check, last=True)
        lay.addWidget(card)




        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7B+ei8RDR1nvAA==')))
        lay.addSpacing(6)
        # 「快捷键独占」: 命中热键时把按键吞掉, 不传给前台游戏 (默认开, 见
        # mainapp/script_engine/hotkeys.py)。放在这一页最上面 —— 它管的是下面
        # 所有热键的"要不要独占"。
        card, card_lay = self._make_card()
        self.hotkey_exclusive_check = QCheckBox()
        self.hotkey_exclusive_check.setChecked(
            bool(self._values.get("快捷键独占", True)))
        self.hotkey_exclusive_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, "item_hotkey_exclusive",
                          "item_hotkey_exclusive_desc",
                          self.hotkey_exclusive_check, last=True)
        lay.addWidget(card)

        lay.addSpacing(10)
        card, card_lay = self._make_card()
        card_lay.addWidget(self._subgroup_title(_afd('4Z6M7AGXl8JSVnPzHEk98ZxW')))
        card_lay.addSpacing(2)
        for idx, (key, _name) in enumerate(self._MASTER_HOTKEY_NAMES):
            last = idx == len(self._MASTER_HOTKEY_NAMES) - 1
            self._hotkey_row(card_lay, key, self._t(_name), last=last)
        lay.addWidget(card)

        lay.addSpacing(10)
        card, card_lay = self._make_card()
        card_lay.addWidget(self._subgroup_title(_afd('4Z6M7A+XisBWV3PzHEk98ZxW')))
        card_lay.addSpacing(2)
        for idx, (key, _name) in enumerate(self._CANVAS_HOTKEY_NAMES):
            last = idx == len(self._CANVAS_HOTKEY_NAMES) - 1
            self._hotkey_row(card_lay, key, self._t(_name), last=last)
        lay.addWidget(card)


        # ── 识别卡片快捷键 ───────────────────────────────────────────────
        # 这三组键**只在对应卡片的设置窗口打开时生效** (绑定跟着窗口开/关走, 见
        # mainapp/zujian/card_hotkeys.py), 于是同一个键可以在不同卡片上重复设置:
        # 现场要的就是"取色"和图片卡片的"范围"都用 F12。
        lay.addSpacing(10)
        card, card_lay = self._make_card()
        card_lay.addWidget(self._subgroup_title("sub_card_hotkeys"))
        card_lay.addSpacing(2)
        for _group_title, _rows in (
            ("sub_card_hotkeys_color", self._COLOR_HOTKEY_NAMES),
            ("sub_card_hotkeys_ocr", self._OCR_HOTKEY_NAMES),
            ("sub_card_hotkeys_image", self._IMAGE_HOTKEY_NAMES),
        ):
            card_lay.addWidget(self._subgroup_title(_group_title))
            card_lay.addSpacing(2)
            for idx, (key, _name) in enumerate(_rows):
                last = idx == len(_rows) - 1
                self._hotkey_row(card_lay, key, self._t(_name), last=last)
        lay.addWidget(card)


        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7AqThcJCVkno')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        self.hardware_check = QCheckBox()
        self.hardware_check.setChecked(bool(self._values.get(_afd('dHNQVMhMAxebwJctl4L3cmSK'), True)))
        self.hardware_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOehcRTU03pFg=='), _afd('+5+L3jOehcRTU03pFmIy8ZZG'), self.hardware_check)
        self.flow_check = QCheckBox()
        self.flow_check.setChecked(bool(self._values.get(_afd('elR+W816AiGBwpkalrjfcW+NOUUD'), True)))
        self.flow_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOQiNlA'), _afd('+5+L3jOQiNlAe0j+AF4='), self.flow_check, last=True)
        lay.addWidget(card)


        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7B6Dig==')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        self.auto_save_check = QCheckBox()
        self.auto_save_check.setChecked(bool(self._values.get(_afd('elR+W816AT+6zKsxlrf+cFq4On0T'), True)))
        self.auto_save_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOXkcJYe1/6BVg='), _afd('+5+L3jOXkcJYe1/6BVgJ8IBWvA=='), self.auto_save_check)
        self.end_toast_check = QCheckBox()
        self.end_toast_check.setChecked(bool(self._values.get(_afd('elR+W816Aw2kwrEElbLGc0Gf'), True)))
        self.end_toast_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOTitJoUEP6AEk='), _afd('+5+L3jOTitJoUEP6AEkJ8IBWvA=='), self.end_toast_check)
        self.delete_confirm_check = QCheckBox()
        self.delete_confirm_check.setChecked(bool(self._values.get(_afd('d2NOWvVSAAy7woA6lJz4fEuB'), False)))
        self.delete_confirm_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOSgdpSUEnEEFI48oxXsg=='), _afd('+5+L3jOSgdpSUEnEEFI48oxXso/vo9Cp'), self.delete_confirm_check)
        self.low_detail_check = QCheckBox()
        self.low_detail_check.setChecked(bool(self._values.get(_afd('dX9VVtR1AAu5w5cdm7fUfGKPOlojIytNdGZM'), True)))
        self.low_detail_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOai8FoQEnvElQ6'), _afd('+5+L3jOai8FoQEnvElQ6y4FArLM='), self.low_detail_check)
        self.sound_check = QCheckBox()
        self.sound_check.setChecked(bool(self._values.get(_afd('d0heWvNFAjmnw4gh'), False)))
        self.sound_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOFi8NZQA=='), _afd('+5+L3jOFi8NZQHP/Fk41'), self.sound_check, last=True)
        lay.addWidget(card)


        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7B6Th9lFQEX1FA==')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        self.play_loops_spin = QSpinBox()
        self.play_loops_spin.setRange(1, 999)
        self.play_loops_spin.setValue(int(self._values.get(_afd('d3BwVfhIAQidw6I0lZH3cnCV'), 1) or 1))
        self.play_loops_spin.setFixedWidth(90)
        self.play_loops_spin.valueChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOGiNdOe0D0HE0l'), _afd('+5+L3jOGiNdOe0D0HE0ly4FArLM='), self.play_loops_spin)
        self.play_speed_combo = QComboBox()
        cur_speed = str(self._values.get(_afd('d3BwVfhIDTaowZY9'), _afd('ow==')) or _afd('ow=='))
        for text, val in _xb646:
            self.play_speed_combo.addItem(text, val)
        idx = max(0, [v for _, v in _xb646].index(cur_speed) if cur_speed in [v for _, v in _xb646] else 0)
        self.play_speed_combo.setCurrentIndex(idx)
        self.play_speed_combo.currentIndexChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOGiNdOe1/rFlgy'), _afd('+5+L3jOGiNdOe1/rFlgyy4FArLM='), self.play_speed_combo)

        rec_row = QHBoxLayout()
        rec_row.setContentsMargins(0, 0, 0, 0)
        rec_row.setSpacing(6)
        self.rec_dir_edit = QLineEdit(str(self._values.get(_afd('d1Z7VuRAARuvwa4zl4Dbc1iL'), "") or ""))
        self.rec_dir_edit.setPlaceholderText(self._t(_afd('+5+L3jOEgdVoQEXpLFkz54Y=')))
        self.rec_dir_edit.textChanged.connect(self._mark_dirty)
        rec_row.addWidget(self.rec_dir_edit, 1)
        browse_btn = QPushButton(self._t(_afd('8J+A7A6Ei8FEQQ==')))
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self._on_browse_rec_dir)
        rec_row.addWidget(browse_btn)
        self._setting_row(card_lay, _afd('+5+L3jOEgdVoQEXp'), _afd('+5+L3jOEgdVoQEXpLFkz54Y='), None, widget_layout=rec_row)
        self.rec_beep_check = QCheckBox()
        self.rec_beep_check.setChecked(bool(self._values.get(_afd('d1Z7VuRAAjmnw4ghmqLl'), True)))
        self.rec_beep_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOEgdVoRkn+Aw=='), _afd('+5+L3jOEgdVoRkn+A2Iy8ZZG'), self.rec_beep_check)
        self.rec_focus_check = QCheckBox()
        self.rec_focus_check.setChecked(bool(self._values.get(_afd('d1Z7VuRAARKGw6g9m7r8cW+NOUoJIyJW'), True)))
        self.rec_focus_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOEgdVoQkP4Bk4J5IRQrLU='), _afd('+5+L3jOEgdVoQkP4Bk4J5IRQrLXUosa58Q=='), self.rec_focus_check, last=True)
        lay.addWidget(card)


        lay.addSpacing(10)
        card, card_lay = self._make_card()
        card_lay.addWidget(self._subgroup_title(_afd('4Z6M7B6Th+lfS1jwFkQl')))
        card_lay.addSpacing(2)
        for idx, (key, _name) in enumerate(self._REC_HOTKEY_NAMES):
            last = idx == len(self._REC_HOTKEY_NAMES) - 1
            self._hotkey_row(card_lay, key, self._t(_name), last=last)
        lay.addWidget(card)


        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7B+ChcRDUVw=')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        # 「启动时检查更新」**不再出现在软件设置里**: 这一项由软件自己在启动时按
        # 内置策略决定, 不给用户改的机会 (用户反馈"不想在设置里看到它")。
        # 配置键 (app_settings 的「启动时检查更新」) 原样保留 —— _gather_values()
        # 是拿 self._values 起底的, 没有对应控件也不会把这一项写丢。
        self.preload_check = QCheckBox()
        self.preload_check.setChecked(bool(self._values.get(_afd('d3tBVuZeAiGBzY4flL77'), True)))
        self.preload_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOGltNbS03/'), _afd('+5+L3jOGltNbS03/LFkz54Y='), self.preload_check)
        self.autostart_check = QCheckBox()
        self.autostart_check.setChecked(bool(self._values.get(_afd('d1duVfBMDDGdwbw0'), False)))
        self.autostart_check.toggled.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOXkcJYV1j6AUk='), _afd('+5+L3jOXkcJYV1j6AUkJ8IBWvA=='), self.autostart_check)
        self.close_action_combo = QComboBox()
        for _name_key, _value in CLOSE_ACTION_ITEMS:
            self.close_action_combo.addItem(self._t(_name_key), _value)
        for _i in range(self.close_action_combo.count()):
            if str(self.close_action_combo.itemData(_i)) == close_action_of(self._values):
                self.close_action_combo.setCurrentIndex(_i)
                break
        self.close_action_combo.currentIndexChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOViNlEQXP6EEk/+4s='), _afd('+5+L3jOViNlEQXP6EEk/+4t6u7X4pQ=='), self.close_action_combo, last=True)
        lay.addWidget(card)


        lay.addSpacing(16)
        lay.addWidget(self._section_title(_afd('4Y6N7AWYkNNFQk34Fg==')))
        lay.addSpacing(6)
        card, card_lay = self._make_card()
        self.lang_combo = QComboBox()
        cur_lang = str(self._values.get(_afd('ekRDW8R2'), _afd('6IOx8CI=')) or _afd('6IOx8CI='))
        for code in LANG_CODES:
            self.lang_combo.addItem(LANG_LABELS.get(code, code), code)
        idx = max(0, LANG_CODES.index(cur_lang) if cur_lang in LANG_CODES else 0)
        self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.currentIndexChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOahdhQ'), _afd('+5+L3jOahdhQe0j+AF4='), self.lang_combo)
        self.font_combo = QComboBox()
        cur_font = str(self._values.get(_afd('dX5iWvFUARugwJEIlpnxcVWq'), _afd('dlND')) or _afd('dlND'))
        _font_disp_keys = {_afd('d1th'): _afd('+52x1QOYkOlESU33Hw=='), _afd('dlND'): _afd('+52x1QOYkOlaQUjyBlA='), _afd('d09J'): _afd('+52x1QOYkOlbRV78Fg==')}
        for text, val in _xb21b:
            dk = _font_disp_keys.get(text)
            self.font_combo.addItem(self._t(dk) if dk else text, val)
        idx = max(0, [v for _, v in _xb21b].index(cur_font) if cur_font in [v for _, v in _xb21b] else 0)
        self.font_combo.setCurrentIndex(idx)
        self.font_combo.currentIndexChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jOQi9hDe1/yCVg='), _afd('+5+L3jOQi9hDe1/yCVgJ8IBWvA=='), self.font_combo)
        self.grid_step_combo = QComboBox()
        cur_step = int(self._values.get(_afd('dX9VVtR1AwumwownmqrifFK4'), 40) or 40)
        for text, val in _xb113:
            self.grid_step_combo.addItem(text, val)
        idx = max(0, [v for _, v in _xb113].index(cur_step) if cur_step in [v for _, v in _xb113] else 0)
        self.grid_step_combo.setCurrentIndex(idx)
        self.grid_step_combo.currentIndexChanged.connect(self._mark_dirty)
        self._setting_row(card_lay, _afd('+5+L3jORlt9Te1/vFk0='), _afd('+5+L3jORlt9Te1/vFk0J8IBWvA=='), self.grid_step_combo, last=True)
        lay.addWidget(card)

        lay.addStretch(1)
        scroll.setWidget(content)
        return scroll

    def _build_footer(self):
        



        divider = QFrame()
        divider.setObjectName(_afd('0ISaxwOboN9BTUj+AQ=='))
        divider.setFixedHeight(1)
        row = QVBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        row.addWidget(divider)
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)
        btn_row.addStretch(1)
        reset_all_btn = QPushButton(self._t(_afd('8J+A7B6Tl9NDe033Hw==')))
        reset_all_btn.setToolTip(self._t(_afd('5oKe7B6Tl9NDe033Hw==')))
        self.close_btn = QPushButton(self._t(_afd('8J+A7A+ai8VS')))
        self.apply_btn = QPushButton(self._t(_afd('8J+A7A2GlNpO')))
        self.apply_btn.setDefault(True)

        btn_row.addWidget(reset_all_btn)
        btn_row.addWidget(self.apply_btn)
        btn_row.addWidget(self.close_btn)
        row.addLayout(btn_row)

        reset_all_btn.clicked.connect(self._on_reset_all)
        self.apply_btn.clicked.connect(self._on_apply)
        self.close_btn.clicked.connect(self.accept)
        return row



    def _section_title(self, key: str) -> QLabel:
        lab = QLabel(self._t(key))
        lab.setObjectName(_afd('wY6NxwWZiuJeUED+'))
        return lab

    def _subgroup_title(self, key: str) -> QLabel:
        lab = QLabel(self._t(key))
        lab.setObjectName(_afd('wZ6M1B6ZkcZjTVj3Fg=='))
        return lab

    def _make_card(self):
        
        card = QFrame()
        card.setObjectName(_afd('wY6axwWYg8V0RV7/'))
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 6, 14, 6)
        lay.setSpacing(0)
        return card, lay

    def _setting_row(self, card_lay, name_key: str, desc_key: str, widget,
                     last: bool = False, widget_layout=None):
        
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(1)
        name_lab = QLabel(self._t(name_key))
        name_lab.setObjectName(_afd('wISZ/Q2bgQ=='))
        left.addWidget(name_lab)
        if desc_key:
            desc_lab = QLabel(self._t(desc_key))
            desc_lab.setObjectName(_afd('wISZ9wmFhw=='))
            desc_lab.setWordWrap(True)
            left.addWidget(desc_lab)
        row.addLayout(left, 1)
        if widget is not None:
            row.addWidget(widget, 0, Qt.AlignVCenter)
        elif widget_layout is not None:
            row.addLayout(widget_layout)
        card_lay.addLayout(row)
        if not last:
            div = QFrame()
            div.setObjectName(_afd('wY6axwWYg8V0RV7/N1Qg/YFArQ=='))
            div.setFixedHeight(1)
            card_lay.addSpacing(8)
            card_lay.addWidget(div)
            card_lay.addSpacing(8)

    def _hotkey_row(self, card_lay, setting_key: str, name: str, last: bool = False):
        
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        lab = QLabel(name)
        lab.setObjectName(_afd('wISZ/Q2bgQ=='))
        row.addWidget(lab, 1)
        # 行标题也带上当前键: 「取色（单点取色）（F12）」。改完捕获框立刻跟着变,
        # 用的是**框里当前的值** (不一定是已保存的值), 所以能即时反馈。
        try:
            self._hotkey_label_specs.append((lab, str(name), str(setting_key)))
        except Exception:
            pass
        btn = self._make_capture_button(setting_key)
        row.addWidget(btn)
        default_btn = QPushButton(self._t(_afd('8J+A7AiTgtdCSFg=')))
        default_btn.setFixedWidth(52)
        default_btn.setToolTip(self._t(_afd('5oKe7B6Tl9NDe0P1Fg==')))
        default_btn.clicked.connect(lambda: self._on_reset_one(setting_key))
        row.addWidget(default_btn)
        card_lay.addLayout(row)
        if not last:
            div = QFrame()
            div.setObjectName(_afd('wY6axwWYg8V0RV7/N1Qg/YFArQ=='))
            div.setFixedHeight(1)
            card_lay.addSpacing(6)
            card_lay.addWidget(div)
            card_lay.addSpacing(6)

    def _make_capture_button(self, setting_key: str) -> KeyCaptureButton:
        btn = KeyCaptureButton(str(self._values.get(setting_key, "")))
        btn._setting_key = setting_key
        btn.captured.connect(self._on_captured)
        self._capture_buttons[setting_key] = btn
        return btn



    def _on_browse_rec_dir(self):
        
        try:
            start = str(self.rec_dir_edit.text() or "").strip()
            if not start:
                start = str(app_settings.settings_path() or "")
            d = QFileDialog.getExistingDirectory(self, self._t(_afd('+5+L3jOEgdVoQEXp')), start)
            if d:
                self.rec_dir_edit.setText(d)
        except Exception:
            pass

    def _mark_dirty(self):
        
        self._dirty = True
        self._refresh_action_buttons()

    def _refresh_action_buttons(self):
        try:
            self.apply_btn.setEnabled(self._dirty)
        except Exception:
            pass

    def _refresh_hotkey_labels(self):
        """快捷键行的标题 = 功能名 + 当前键 (「取色（单点取色）（F12）」)。

        没配就只显示功能名 (老样子)。键取自捕获框里的**当前值**, 所以改完马上
        就能看见, 不用等「应用」。
        """
        if not self._hotkey_label_specs:
            return
        try:
            from mainapp.zujian.card_hotkeys import hotkey_suffix_text
        except Exception:
            return
        values = {}
        for key, btn in self._capture_buttons.items():
            try:
                values[key] = str(btn.hotkey_text() or "")
            except Exception:
                values[key] = ""
        for lab, base, setting_key in tuple(self._hotkey_label_specs):
            try:
                lab.setText(hotkey_suffix_text(base, setting_key, values))
            except Exception:
                pass

    def _on_captured(self, text: str):
        self._mark_dirty()
        self._refresh_conflicts()
        self._refresh_hotkey_labels()

    def _on_reset_one(self, setting_key: str):
        btn = self._capture_buttons.get(setting_key)
        if btn is not None:
            btn.set_hotkey_text(
                DEFAULT_HOTKEYS.get(setting_key)
                or app_settings.DEFAULT_SETTINGS.get(setting_key, ""))
        self._mark_dirty()
        self._refresh_conflicts()
        self._refresh_hotkey_labels()

    def _on_reset_all(self):
        self._mark_dirty()
        for key, btn in self._capture_buttons.items():
            btn.set_hotkey_text(
                DEFAULT_HOTKEYS.get(key)
                or app_settings.DEFAULT_SETTINGS.get(key, ""))
        d = app_settings.DEFAULT_SETTINGS
        try:
            self.geo_check.setChecked(bool(d.get(_afd('ekVeV9F5AxygwaM4l4Dbc1iL'), True)))
            self.theme_combo.setCurrentText(self._theme_display(str(d.get(_afd('dlNVWs5uAh6WwZAU'), _afd('dlFAW+VE')))))
            self.grid_check.setChecked(bool(d.get(_afd('dVZ/VcxKAwyI'), False)))
            self.straight_check.setChecked(bool(d.get(_afd('dXBaVNZJ'), False)))
            self.hardware_check.setChecked(bool(d.get(_afd('dHNQVMhMAxebwJctl4L3cmSK'), True)))
            self.flow_check.setChecked(bool(d.get(_afd('elR+W816AiGBwpkalrjfcW+NOUUD'), True)))
            self.auto_save_check.setChecked(bool(d.get(_afd('elR+W816AT+6zKsxlrf+cFq4On0T'), True)))
            self.end_toast_check.setChecked(bool(d.get(_afd('elR+W816Aw2kwrEElbLGc0Gf'), True)))
            self.delete_confirm_check.setChecked(bool(d.get(_afd('d2NOWvVSAAy7woA6lJz4fEuB'), False)))
            self.low_detail_check.setChecked(bool(d.get(_afd('dX9VVtR1AAu5w5cdm7fUfGKPOlojIytNdGZM'), True)))
            self.sound_check.setChecked(bool(d.get(_afd('d0heWvNFAjmnw4gh'), False)))
            self.hotkey_exclusive_check.setChecked(bool(d.get("快捷键独占", True)))
            self.play_loops_spin.setValue(int(d.get(_afd('d3BwVfhIAQidw6I0lZH3cnCV'), 1)))
            for i in range(self.play_speed_combo.count()):
                if self.play_speed_combo.itemData(i) == str(d.get(_afd('d3BwVfhIDTaowZY9'), _afd('ow=='))):
                    self.play_speed_combo.setCurrentIndex(i)
                    break
            self.rec_dir_edit.setText("")
            self.rec_beep_check.setChecked(bool(d.get(_afd('d1Z7VuRAAjmnw4ghmqLl'), True)))
            self.rec_focus_check.setChecked(bool(d.get(_afd('d1Z7VuRAARKGw6g9m7r8cW+NOUoJIyJW'), True)))
            self.preload_check.setChecked(bool(d.get(_afd('d3tBVuZeAiGBzY4flL77'), True)))
            self.autostart_check.setChecked(bool(d.get(_afd('d1duVfBMDDGdwbw0'), False)))
            for _i in range(self.close_action_combo.count()):
                if str(self.close_action_combo.itemData(_i)) == close_action_of(d):
                    self.close_action_combo.setCurrentIndex(_i)
                    break
            for i in range(self.lang_combo.count()):
                if self.lang_combo.itemData(i) == str(d.get(_afd('ekRDW8R2'), _afd('6IOx8CI='))):
                    self.lang_combo.setCurrentIndex(i)
                    break
            for i in range(self.font_combo.count()):
                if self.font_combo.itemData(i) == str(d.get(_afd('dX5iWvFUARugwJEIlpnxcVWq'), _afd('dlND'))):
                    self.font_combo.setCurrentIndex(i)
                    break
            for i in range(self.grid_step_combo.count()):
                if int(self.grid_step_combo.itemData(i)) == int(d.get(_afd('dX9VVtR1AwumwownmqrifFK4'), 40)):
                    self.grid_step_combo.setCurrentIndex(i)
                    break
        except Exception:
            pass

        self._theme_changed(dict(d))
        self._refresh_conflicts()

    def _collect_hotkey_values(self) -> dict:
        values = {}
        for key, btn in self._capture_buttons.items():
            values[key] = btn.hotkey_text() or ""
        return values

    def _refresh_conflicts(self) -> bool:
        """重键判定 —— **按作用域分组**。

        识别卡片的快捷键只在对应卡片的设置窗口打开时生效, 所以同一个键可以被
        不同卡片重复使用 (用户要的就是这个: 取色和图片范围都设 F12)。
        判定规则:
          * 同一作用域内重键            -> 冲突;
          * 全局热键与任何卡片键重键    -> 冲突 (卡片开着时会同时触发);
          * 跨卡片重键 (color/ocr/image) -> 允许。
        """
        values = self._collect_hotkey_values()
        conflict_keys = find_hotkey_conflicts(values)
        conflict = bool(conflict_keys)
        for key, btn in self._capture_buttons.items():
            try:
                btn.set_conflict(key in conflict_keys)
            except Exception:
                pass
        return not conflict

    def _gather_values(self) -> dict:
        values = dict(self._values)
        try:
            values[_afd('dlNVWs5uAh6WwZAU')] = self._theme_value(str(self.theme_combo.currentText()))
        except Exception:
            pass
        for key, widget in (
            (_afd('dVZ/VcxKAwyI'), self.grid_check), (_afd('dXBaVNZJ'), self.straight_check),
            (_afd('ekVeV9F5AxygwaM4l4Dbc1iL'), self.geo_check),
            (_afd('dHNQVMhMAxebwJctl4L3cmSK'), self.hardware_check), (_afd('elR+W816AiGBwpkalrjfcW+NOUUD'), self.flow_check),
            (_afd('elR+W816AT+6zKsxlrf+cFq4On0T'), self.auto_save_check), (_afd('elR+W816Aw2kwrEElbLGc0Gf'), self.end_toast_check),
            (_afd('d2NOWvVSAAy7woA6lJz4fEuB'), self.delete_confirm_check), (_afd('dX9VVtR1AAu5w5cdm7fUfGKPOlojIytNdGZM'), self.low_detail_check),
            (_afd('d0heWvNFAjmnw4gh'), self.sound_check),
            ("快捷键独占", self.hotkey_exclusive_check),
            (_afd('d3tBVuZeAiGBzY4flL77'), self.preload_check),
            (_afd('d1duVfBMDDGdwbw0'), self.autostart_check),
            (_afd('d1Z7VuRAAjmnw4ghmqLl'), self.rec_beep_check), (_afd('d1Z7VuRAARKGw6g9m7r8cW+NOUoJIyJW'), self.rec_focus_check),
        ):
            try:
                values[key] = bool(widget.isChecked())
            except Exception:
                pass
        try:
            values.update(close_action_values(self.close_action_combo.currentData()))
        except Exception:
            pass
        try:
            values[_afd('d3BwVfhIAQidw6I0lZH3cnCV')] = int(self.play_loops_spin.value())
        except Exception:
            pass
        try:
            values[_afd('d3BwVfhIDTaowZY9')] = str(self.play_speed_combo.currentData() or _afd('ow=='))
        except Exception:
            pass
        try:
            values[_afd('d1Z7VuRAARuvwa4zl4Dbc1iL')] = str(self.rec_dir_edit.text() or "").strip()
        except Exception:
            pass
        try:
            values[_afd('ekRDW8R2')] = str(self.lang_combo.currentData() or _afd('6IOx8CI='))
        except Exception:
            pass
        try:
            values[_afd('dX5iWvFUARugwJEIlpnxcVWq')] = str(self.font_combo.currentData() or _afd('dlND'))
        except Exception:
            pass
        try:
            values[_afd('dX9VVtR1AwumwownmqrifFK4')] = int(self.grid_step_combo.currentData() or 40)
        except Exception:
            pass
        values.update(self._collect_hotkey_values())
        return values

    def _save_and_notify(self) -> bool:
        values = self._gather_values()
        try:
            app_settings.save_settings(values)
        except Exception:
            QMessageBox.warning(self, self._t(_afd('/5iJ7BiflA==')), self._t(_afd('5Yqc3TOFhcBSe0r6GlE=')))
            return False
        self._values = values
        self._dirty = False
        self._refresh_action_buttons()

        self._theme_changed(values)
        self._notify_apply(values)
        return True

    def _show_applied_toast(self) -> None:
        """点「应用」后的顶部提示 —— 与画布上「脚本已保存成功」**同一支控件、同一样式**。

        提示挂在设置对话框自己身上 (对话框是模态的, 挂在主窗口画布上会被它盖住,
        用户根本看不见)。
        """
        try:
            text = str(self._t('ui_settings_applied') or '')
        except Exception:
            text = '设置已保存并生效'
        try:
            from mainapp.ui import ToastNotification
        except Exception:
            return
        duration = 2000
        try:
            toast = getattr(self, '_apply_toast', None)
            if toast is None:
                toast = ToastNotification(self, text, duration, parent=self)
                self._apply_toast = toast
            else:
                toast._label.setText(text)
                toast._duration = duration
                toast.adjustSize()
            toast.show_toast()
        except Exception:
            pass

    def _on_apply(self):
        if not self._refresh_conflicts():
            QMessageBox.warning(self, self._t(_afd('/5iJ7BiflA==')), self._t(_afd('5Yqc3TOVi9hRSEX4Bw==')))
            return
        try:
            new_lang = str(self._gather_values().get(_afd('ekRDW8R2'), self._lang) or _afd('6IOx8CI='))
        except Exception:
            new_lang = self._lang
        lang_changed = new_lang != self._lang
        if self._save_and_notify():

            if lang_changed:
                self._lang = new_lang
                self._rebuild_ui()
            self._show_applied_toast()

    def _rebuild_ui(self):
        



        try:
            values = self._gather_values()
        except Exception:
            values = dict(self._values)
        root = self.layout()
        if root is None:
            return

        def _clear(lay):
            while lay.count():
                item = lay.takeAt(0)
                w = item.widget()
                if w is not None:
                    try:
                        w.deleteLater()
                    except Exception:
                        pass
                sub = item.layout()
                if sub is not None:
                    _clear(sub)

        try:
            _clear(root)
        except Exception:
            pass
        self._capture_buttons = {}
        self._hotkey_label_specs = []
        try:
            root.addLayout(self._build_header())
            root.addSpacing(14)
            root.addWidget(self._build_scroll_body(), 1)
            root.addSpacing(10)
            root.addLayout(self._build_footer())
        except Exception:
            pass
        try:
            self.setWindowTitle(self._t(_afd('4Y6axwWYg8VoUEXvH1g=')))
        except Exception:
            pass

        try:
            self.geo_check.setChecked(bool(values.get(_afd('ekVeV9F5AxygwaM4l4Dbc1iL'), True)))
            self.theme_combo.setCurrentText(self._theme_display(str(values.get(_afd('dlNVWs5uAh6WwZAU'), _afd('dlFAW+VE')))))
            self.grid_check.setChecked(bool(values.get(_afd('dVZ/VcxKAwyI'), False)))
            self.straight_check.setChecked(bool(values.get(_afd('dXBaVNZJ'), False)))
            self.hardware_check.setChecked(bool(values.get(_afd('dHNQVMhMAxebwJctl4L3cmSK'), True)))
            self.flow_check.setChecked(bool(values.get(_afd('elR+W816AiGBwpkalrjfcW+NOUUD'), True)))
            self.auto_save_check.setChecked(bool(values.get(_afd('elR+W816AT+6zKsxlrf+cFq4On0T'), True)))
            self.end_toast_check.setChecked(bool(values.get(_afd('elR+W816Aw2kwrEElbLGc0Gf'), True)))
            self.delete_confirm_check.setChecked(bool(values.get(_afd('d2NOWvVSAAy7woA6lJz4fEuB'), False)))
            self.low_detail_check.setChecked(bool(values.get(_afd('dX9VVtR1AAu5w5cdm7fUfGKPOlojIytNdGZM'), True)))
            self.sound_check.setChecked(bool(values.get(_afd('d0heWvNFAjmnw4gh'), False)))
            self.hotkey_exclusive_check.setChecked(bool(values.get("快捷键独占", True)))
            self.play_loops_spin.setValue(int(values.get(_afd('d3BwVfhIAQidw6I0lZH3cnCV'), 1) or 1))
            for i in range(self.play_speed_combo.count()):
                if self.play_speed_combo.itemData(i) == str(values.get(_afd('d3BwVfhIDTaowZY9'), _afd('ow=='))):
                    self.play_speed_combo.setCurrentIndex(i)
                    break
            self.rec_dir_edit.setText(str(values.get(_afd('d1Z7VuRAARuvwa4zl4Dbc1iL'), "") or ""))
            self.rec_beep_check.setChecked(bool(values.get(_afd('d1Z7VuRAAjmnw4ghmqLl'), True)))
            self.rec_focus_check.setChecked(bool(values.get(_afd('d1Z7VuRAARKGw6g9m7r8cW+NOUoJIyJW'), True)))
            self.preload_check.setChecked(bool(values.get(_afd('d3tBVuZeAiGBzY4flL77'), True)))
            self.autostart_check.setChecked(bool(values.get(_afd('d1duVfBMDDGdwbw0'), False)))
            for _i in range(self.close_action_combo.count()):
                if str(self.close_action_combo.itemData(_i)) == close_action_of(values):
                    self.close_action_combo.setCurrentIndex(_i)
                    break
            for i in range(self.lang_combo.count()):
                if self.lang_combo.itemData(i) == str(values.get(_afd('ekRDW8R2'), _afd('6IOx8CI='))):
                    self.lang_combo.setCurrentIndex(i)
                    break
            for i in range(self.font_combo.count()):
                if self.font_combo.itemData(i) == str(values.get(_afd('dX5iWvFUARugwJEIlpnxcVWq'), _afd('dlND'))):
                    self.font_combo.setCurrentIndex(i)
                    break
            for i in range(self.grid_step_combo.count()):
                if int(self.grid_step_combo.itemData(i)) == int(values.get(_afd('dX9VVtR1AwumwownmqrifFK4'), 40) or 40):
                    self.grid_step_combo.setCurrentIndex(i)
                    break
            for key, btn in self._capture_buttons.items():
                try:
                    btn.set_hotkey_text(str(values.get(key, "") or ""))
                except Exception:
                    pass
        except Exception:
            pass
        self._dirty = False
        self._refresh_conflicts()
        self._refresh_action_buttons()
        self._refresh_hotkey_labels()

    def _notify_apply(self, values: dict) -> None:
        
        try:
            p = self.parent()
            while p is not None:
                if hasattr(p, _afd('85ue3xWpl9lRUFv6AVgJ54BRq7nlodA=')):
                    p.apply_software_settings(values)
                    return
                p = getattr(p, _afd('4oqc1gKC'), lambda: None)()
        except Exception:
            pass
