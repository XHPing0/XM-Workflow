









from __future__ import annotations
import base64 as _afb
_afk = b'\xa0\xb2\x16P\xd4\xae\x85?\xd5a*\xa1\x190\xa9a0\xa5\x97\x8d\xa3\xf0\x18h'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

from mainapp.script_engine import hotkeys as _hotkeys


MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000


_x587b = (_afd('4+ZEHA=='), _afd('8/pfFoA='), _afd('4f5C'), _afd('9/tY'))
_xa35a = {_afd('4+ZEHA=='): MOD_CONTROL, _afd('8/pfFoA='): MOD_SHIFT, _afd('4f5C'): MOD_ALT, _afd('9/tY'): MOD_WIN}
_xbfd4 = {
    _afd('4+ZEHA=='): int(Qt.ControlModifier.value),
    _afd('8/pfFoA='): int(Qt.ShiftModifier.value),
    _afd('4f5C'): int(Qt.AltModifier.value),
    _afd('9/tY'): int(Qt.MetaModifier.value),
}


_xbba9 = {str(k).upper(): str(v) for k, v in _hotkeys._KEY_ALIASES.items()}


_xc3ff: dict[str, int] = {}
for _i in range(1, 25):
    _xc3ff[f"F{_i}"] = int(getattr(Qt, f"Key_F{_i}"))
for _c in _afd('4fBVFJHownecK2HtVH7mMWH3xNn2pk8w+eg='):
    _xc3ff[_c] = int(getattr(Qt, f"Key_{_c}"))
for _d in _afd('kIMkY+CbswjtWA=='):
    _xc3ff[_d] = int(getattr(Qt, f"Key_{_d}"))
_xc3ff.update({
    _afd('9eI='): int(Qt.Key_Up),
    _afd('5P1BHg=='): int(Qt.Key_Down),
    _afd('7PdQBA=='): int(Qt.Key_Left),
    _afd('8vtRGIA='): int(Qt.Key_Right),
    _afd('5PdaFYDr'): int(Qt.Key_Delete),
    _afd('4vNVG4f+xHyQ'): int(Qt.Key_Backspace),
    _afd('8+JXE5E='): int(Qt.Key_Space),
    _afd('5fxCFYY='): int(Qt.Key_Return),
    _afd('9PNU'): int(Qt.Key_Tab),
    _afd('5eFV'): int(Qt.Key_Escape),
    _afd('6P1bFQ=='): int(Qt.Key_Home),
    _afd('5fxS'): int(Qt.Key_End),
    _afd('8PNRFYH+'): int(Qt.Key_PageUp),
    _afd('8PNRFZDh0nE='): int(Qt.Key_PageDown),
    _afd('6fxFFYb6'): int(Qt.Key_Insert),
    _afd('8PNDA5E='): int(Qt.Key_Pause),
    _afd('8OBfHoDx1nyHJG/v'): int(Qt.Key_Print),
    _afd('4/NGAw=='): int(Qt.Key_CapsLock),
    _afd('7udbD5jhxnQ='): int(Qt.Key_NumLock),
    _afd('8/FEH5ji2nOaImE='): int(Qt.Key_ScrollLock),
    _afd('4eJG'): int(Qt.Key_Menu),
    _afd('7ftYBYc='): int(Qt.Key_Minus),
    _afd('5eNDEZj9'): int(Qt.Key_Equal),
    _afd('7PdQBJb8xHyeJH4='): int(Qt.Key_BracketLeft),
    _afd('8vtRGIDs136WKm/1'): int(Qt.Key_BracketRight),
    _afd('4vNVG4fixGyd'): int(Qt.Key_Backslash),
    _afd('8/dbGZfhyXCb'): int(Qt.Key_Semicolon),
    _afd('4eJZA4D8ym+dJA=='): int(Qt.Key_Apostrophe),
    _afd('4/1bHZU='): int(Qt.Key_Comma),
    _afd('8PdEGZvq'): int(Qt.Key_Period),
    _afd('8/5XA5w='): int(Qt.Key_Slash),
    _afd('4vNVG4DnxnQ='): int(Qt.Key_QuoteLeft),
})


_xd4a8: dict[int, str] = {v: k for k, v in _xc3ff.items()}



HOTKEY_SETTING_KEYS = (
    _afd('RzG7uUAAYIJAhKIX/IwphJcu'), _afd('RzG7uUAAYIJAhKIX/6orhLE5'), _afd('RzG7uUAAYIJAhKIX/L8/h4Yt'), _afd('RzG7uUAAYKRLh74f'), _afd('RzG7uUAAYL5Jh4cD/Ks3h6Qb'),
    _afd('RzG7uUAAY4peiYU0/KAGhLE5'),

    _afd('RzG7uUAAbYBFiYst'), _afd('RzG7uUAAYL5Jh4cD'),
    _afd('RzG7uUAAYoNDhpEl'), _afd('RzG7uUAAbZh2hpEl'), _afd('RzG7uUAAYJtYhKIX'), _afd('RzG7uUAAYo1NiZ4V'), _afd('RzG7uUAAYLp9iKoo'), _afd('RzG7uUAAbLhYhLsc/KAk'), _afd('RzG7uUAAYLd1iLMF'),
)

DEFAULT_HOTKEYS = {
    _afd('RzG7uUAAYIJAhKIX/IwphJcu'): _afd('48ZkPP/97VazFQHnKA=='),
    _afd('RzG7uUAAYIJAhKIX/6orhLE5'): _afd('48ZkPP/97VazFQHnKw=='),
    _afd('RzG7uUAAYIJAhKIX/L8/h4Yt'): _afd('48ZkPP/97VazFQHnKg=='),
    _afd('RzG7uUAAYKRLh74f'): _afd('48ZkPP/97VazFQHnLQ=='),
    _afd('RzG7uUAAYL5Jh4cD/Ks3h6Qb'): _afd('48ZkPP/97VazFQHnLA=='),
    _afd('RzG7uUAAY4peiYU0/KAGhLE5'): _afd('5oM='),

    _afd('RzG7uUAAbYBFiYst'): "",
    _afd('RzG7uUAAYL5Jh4cD'): "",
    _afd('RzG7uUAAYoNDhpEl'): _afd('48ZkPP/p'),
    _afd('RzG7uUAAbZh2hpEl'): _afd('48ZkPP/97VazFQHm'),
    _afd('RzG7uUAAYJtYhKIX'): _afd('48ZkPP/t'),
    _afd('RzG7uUAAYo1NiZ4V'): _afd('48ZkPP/4'),
    _afd('RzG7uUAAYLp9iKoo'): _afd('48ZkPP/v'),
    _afd('RzG7uUAAbLhYhLsc/KAk'): _afd('5oA='),
    _afd('RzG7uUAAYLd1iLMF'): _afd('5Nd6NaDL'),
}


def _display_name(name: str) -> str:
    
    return _afd('gA==').join(w.capitalize() for w in name.split(_afd('/w==')))


def parse_hotkey(text):
    





    if not text:
        return None
    # 小键盘加号的名字里自带 '+': 直接切会剩下 'Num' (不是有效键名) -> 快捷键
    # 静默失效。先整体占位, 切完还原; 别名表里把 NUM+ 归到 NUM_ADD (vk 0x6B)。
    _raw = str(text)
    for _nm in ('Num+', 'NUM+'):
        if _nm in _raw:
            _raw = _raw.replace(_nm, '\x01numadd\x01')
    raw_parts = [str(p).strip().replace('\x01numadd\x01', 'Num+')
                 for p in _raw.split(_afd('iw==')) if str(p).strip()]
    if not raw_parts:
        return None
    mods: list[str] = []
    main = None
    for raw in raw_parts:
        p = _xbba9.get(raw.upper(), raw.upper())
        if p in _x587b:
            if p not in mods:
                mods.append(p)
        elif main is None:
            main = p
        else:
            return None
    if main is None:
        return None
    if main not in _hotkeys._VK_FROM_NAME:
        return None
    return tuple(mods + [main])


def normalize_hotkey_text(text):
    
    parts = parse_hotkey(text)
    if parts is None:
        return None
    return _afd('iw==').join(_display_name(p) for p in parts)


def format_hotkey_parts(parts) -> str:
    
    return _afd('iw==').join(_display_name(p) for p in parts)


def hotkey_to_win32(text):
    
    parts = parse_hotkey(text)
    if parts is None:
        return None
    mods = 0
    main = None
    for p in parts:
        m = _xa35a.get(p)
        if m is not None:
            mods |= m
        else:
            main = p
    if main is None:
        return None
    vk = _hotkeys._VK_FROM_NAME.get(main)
    if vk is None:
        return None
    return mods, int(vk)


def hotkey_to_qt(text):
    
    parts = parse_hotkey(text)
    if parts is None:
        return None
    mods = 0
    main = None
    for p in parts:
        m = _xbfd4.get(p)
        if m is not None:
            mods |= m
        else:
            main = p
    if main is None:
        return None
    key = _xc3ff.get(main)
    if key is None:
        return None
    return mods, key


def hotkey_to_qkeysequence(text):
    
    parts = parse_hotkey(text)
    if parts is None:
        return None
    display = _afd('iw==').join(_display_name(p) for p in parts)
    if _afd('9/tY') in parts:
        display = display.replace(_afd('99t4'), _afd('7ddiMQ=='))
    try:
        return QKeySequence(display)
    except Exception:
        return None


def is_valid_hotkey_text(text) -> bool:
    return parse_hotkey(text) is not None


def test_window_hotkey():
    







    try:
        from mainapp.script_engine.hotkeys import hotkeys_enabled
        if not hotkeys_enabled():
            return 0, 0, _afd('RTe+tWUuYIB+h6cW8KQHhIcXcggQGY/F')
    except Exception:
        pass
    try:
        from mainapp.zujian import app_settings
        text = app_settings.load_settings().get(_afd('RzG7uUAAY4peiYU0/KAGhLE5'))
        reg = hotkey_to_win32(text)
        if reg is not None:
            mods, vk = reg
            display = normalize_hotkey_text(text) or _afd('5oM=')
            return mods, vk, display
    except Exception:
        pass
    return 0, 0x70, _afd('5oM=')


def qt_event_matches(event, mods: int, key: int) -> bool:
    




    try:
        if int(event.key()) != int(key):
            return False
        em = int(event.modifiers().value)
        mask = int((Qt.ControlModifier | Qt.ShiftModifier | Qt.AltModifier | Qt.MetaModifier).value)
        return (em & mask) == int(mods)
    except Exception:
        return False


def qt_to_hotkey_text(key: int, mods: int):
    




    name = _xd4a8.get(int(key))
    if name is None:
        return None
    parts = []
    for mod_name, mod in ((_afd('4+ZEHA=='), Qt.ControlModifier), (_afd('8/pfFoA='), Qt.ShiftModifier),
                          (_afd('4f5C'), Qt.AltModifier), (_afd('9/tY'), Qt.MetaModifier)):
        if int(mods) & int(mod.value):
            parts.append(mod_name)
    return format_hotkey_parts(tuple(parts + [name]))


# ══════════════════════════════════════════════════════════════════════════
# 识别卡片快捷键 (颜色识别 / OCR 识别 / 图片识别)
# ══════════════════════════════════════════════════════════════════════════
# 这三张卡片的设置窗口里那几个按钮, 现在也能在「软件设置」里配全局快捷键。
#
# 与上面那批热键最大的不同: **它们只在对应卡片的设置窗口打开时生效**。
# 于是同一个按键可以被不同卡片重复使用 —— 现场要的就是这个:
#   用户把「取色」和图片卡片的「范围」都设成 F12, 那么
#     打开颜色卡片设置窗口 -> F12 进取色;
#     打开图片卡片设置窗口 -> F12 框选范围。
# 所以 CARD_HOTKEY_GROUPS 给每个键记一个"作用域":
#   ""                          = 全局热键 (上面那些, 任何时候都生效)
#   "color" / "ocr" / "image"   = 只在那张卡片的设置窗口打开时生效
# 冲突判定 (软件设置里的红框与「应用」拦截) 按作用域算:
#   同作用域内重键        -> 冲突 (同一个窗口里两个功能抢一个键);
#   跨卡片重键            -> 允许 (两张卡片的设置窗口不会同时打开);
#   全局键与任何卡片键重键 -> 冲突 (卡片开着时会同时触发)。
#
# 默认值一律为空 = 不注册任何钩子, 老 ini 读出来行为完全不变。

HK_CARD_COLOR_PICK = "卡片热键颜色取色"          # 取色 (单点取色)
HK_CARD_COLOR_RANGE = "卡片热键颜色截取范围"      # 截取范围 (多点取色)
HK_CARD_COLOR_GET = "卡片热键颜色获取"            # 获取 (多次取色)
HK_CARD_COLOR_START = "卡片热键颜色开始停止"      # 开始 / 停止
HK_CARD_COLOR_RECT = "卡片热键颜色框选范围"       # 框选范围
HK_CARD_OCR_RECT = "卡片热键OCR框选识别"          # 框选识别
HK_CARD_IMG_RANGE = "卡片热键图片范围"            # 范围
HK_CARD_IMG_SHOT = "卡片热键图片截图"             # 截图
HK_CARD_IMG_START = "卡片热键图片开始停止"        # 开始 / 停止

COLOR_CARD_HOTKEY_KEYS = (
    HK_CARD_COLOR_PICK, HK_CARD_COLOR_RANGE, HK_CARD_COLOR_GET,
    HK_CARD_COLOR_START, HK_CARD_COLOR_RECT,
)
OCR_CARD_HOTKEY_KEYS = (HK_CARD_OCR_RECT,)
IMAGE_CARD_HOTKEY_KEYS = (HK_CARD_IMG_RANGE, HK_CARD_IMG_SHOT, HK_CARD_IMG_START)
CARD_HOTKEY_KEYS = COLOR_CARD_HOTKEY_KEYS + OCR_CARD_HOTKEY_KEYS + IMAGE_CARD_HOTKEY_KEYS

CARD_HOTKEY_GROUPS = {}
for _hk in COLOR_CARD_HOTKEY_KEYS:
    CARD_HOTKEY_GROUPS[_hk] = "color"
for _hk in OCR_CARD_HOTKEY_KEYS:
    CARD_HOTKEY_GROUPS[_hk] = "ocr"
for _hk in IMAGE_CARD_HOTKEY_KEYS:
    CARD_HOTKEY_GROUPS[_hk] = "image"

# 挂到公开表上:
#   * app_settings.KEY_ORDER 带上它们 -> ini 里存得下 (load/save 都按 KEY_ORDER);
#   * DEFAULT_HOTKEYS 补空值 -> 软件设置里点「默认」能把这一项清回未设置。
HOTKEY_SETTING_KEYS = tuple(HOTKEY_SETTING_KEYS) + CARD_HOTKEY_KEYS
for _hk in CARD_HOTKEY_KEYS:
    DEFAULT_HOTKEYS.setdefault(_hk, "")


# ══════════════════════════════════════════════════════════════════════════
# 全局热键: 运行管理控件 (面板在桌面上, 主程序最小化时也要能按)
# ══════════════════════════════════════════════════════════════════════════
# 这四个是"面板自己"的开关, 与「热键运行 / 热键停止」(跑当前编辑中的那个脚本)
# 不是一回事: 它们管的是**所有脚本**和**面板本体**。
# 默认一律为空 = 不注册任何钩子, 老 ini 读出来行为完全不变;
# 想用的人去「软件设置 → 快捷键 → 全局快捷键」里自己设。
HK_RM_START_ALL = "热键全部运行"       # 全部运行 (运行管理面板上的左半边)
HK_RM_STOP_ALL = "热键全部停止"        # 全部停止 (右半边)
HK_RM_SHOW = "热键运行管理显示"        # 显示 / 隐藏运行管理控件
HK_RM_LOCK = "热键运行管理锁定"        # 锁定 / 解锁 (锁定后拖不动)

RM_HOTKEY_KEYS = (HK_RM_START_ALL, HK_RM_STOP_ALL, HK_RM_SHOW, HK_RM_LOCK)

HOTKEY_SETTING_KEYS = tuple(HOTKEY_SETTING_KEYS) + RM_HOTKEY_KEYS
for _hk in RM_HOTKEY_KEYS:
    DEFAULT_HOTKEYS.setdefault(_hk, "")


def hotkey_group(setting_key) -> str:
    """快捷键的作用域: "" = 全局; color / ocr / image = 只在那张卡片打开时生效。"""
    try:
        return str(CARD_HOTKEY_GROUPS.get(str(setting_key or ""), "") or "")
    except Exception:
        return ""


def find_hotkey_conflicts(values) -> set:
    """在一份 {设置键: 快捷键文本} 里找出**互相冲突**的设置键 (按作用域分组)。

    规则 (现场要的是"同一个键可以被不同卡片重复使用", 所以不能一比一查重):
      * 同一作用域内重键            -> 冲突 (同一个窗口里两个功能抢一个键);
      * 全局热键与任何卡片键重键    -> 冲突 (卡片开着的时候两个会同时触发);
      * 跨卡片重键 (color/ocr/image) -> 允许。

    返回: 冲突的设置键集合 (空集 = 没有冲突)。
    """
    try:
        items = list(dict(values or {}).items())
    except Exception:
        items = []
    by_text = {}
    for key, text in items:
        text = str(text or "").strip()
        if not text:
            continue
        by_text.setdefault(text, {}).setdefault(hotkey_group(key), []).append(str(key))
    conflicts = set()
    for scopes in by_text.values():
        for keys in scopes.values():
            if len(keys) > 1:
                # 同一作用域里两个功能抢一个键
                conflicts.update(keys)
        if "" in scopes and len(scopes) > 1:
            # 全局键与卡片键撞了: 卡片开着的时候两个会同时触发。
            # 两边一起标红 —— 改哪边由用户定。
            for keys in scopes.values():
                conflicts.update(keys)
    return conflicts

