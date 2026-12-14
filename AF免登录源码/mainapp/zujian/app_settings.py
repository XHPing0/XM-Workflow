import base64 as _afb
_afk = b'xh"u\x7f\xd2A\xbf\x8a\x1cH\xf0qa\xed\xc4\xb6\x15\x0br1M\xf5\xe9'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv









import os

from PySide6.QtCore import QStandardPaths

from mainapp.zujian.hotkey_config import (
    DEFAULT_HOTKEYS,
    HOTKEY_SETTING_KEYS,
    normalize_hotkey_text,
)


KEY_ORDER = (
    _afd('nNCZnN1Kpxcr+fR/'), _afd('n9Wzk99upgU1'), _afd('n/OWksVt'),
    _afd('n8K1kPBxGQ=='), _afd('n8K1kPBxGA=='), _afd('n8K1kPBxpBE3'), _afd('n8K1kPBxqBQS'),
    _afd('kMaSkcJdphUd+cdTldxgIwu7'), _afd('nvCckttoph4m+PNGld5MIje6'), _afd('kNeynd5epyg8+v1xlORkITy97ee5'),

    _afd('kNeynd5epDYH9M9alOtFIAmI7t+p'), _afd('kNeynd5epgQZ+tVvl+59IxKv'), _afd('neCCnOZ2pQUG+uRRlsBDLBix'), _afd('n/yZkMdRpQIE+/N2metvLDG/7viZqH1unuWA'),
    _afd('ncuSnOBhpzAa++xK'), _afd('ndeJk/JlqCsk+dhflvVF'),
    # 「快捷键独占」= 命中热键时把按键从系统级钩子里吞掉, 不传给前台游戏
    # (默认开; 见 mainapp/script_engine/hotkeys.py 的 set_swallow_enabled)。
    '快捷键独占',

    _afd('nfO8k+tspAEg+8Zfl81MIiOl'), _afd('nfO8k+tsqD8V+fJW'), _afd('ndW3kPdkpBIS+cpYldxgIwu7'),
    _afd('ndW3kPdkpzAa++xKmP5e'), _afd('ndW3kPdkpBs7+8xWmeZHITy97eizqHR1'),

    _afd('nfiNkPV6pyg8+utwl/5IIi2h7eSB'), _afd('nfiNkPV6pyg89ep0luJA'), _afd('ndSik+NoqTgg+dhf'),

    _afd('ne2RnOh/phUd+cdTl/ZbIjmF7NaL'), _afd('ne2RnOh/phUd+cdTmc9dIAua4vK4q35A'), _afd('ne2RnOh/phUd+cdTmNp1LBix7viZqUh1'),

    _afd('kMePnddS'), _afd('n/2unOJwpBId+PVjlMVKIQaa'), _afd('n/yZkMdRpgIb+uhMmPZZLAGI'),

    _afd('n9S0ndBDpjEl+epzmdZCIQiR'),

    _afd('ISduOpp31lsxqqBH3oRTQA=='),

    # 运行管理悬浮控件的布局/样式/设置 (值是单行 JSON, 见 mainapp/zujian/run_manager.py)
    "运行管理",
    *HOTKEY_SETTING_KEYS,
)


# 主窗口**之外**的窗口会直接改 软件设置.ini 的那几项。
#
# 主窗口保存设置是从"启动时的内存快照" _collect_settings 拼的, 这几项不在它的
# 更新路径上 —— 不单独回读一遍, 关窗 (以及主界面那几个开关) 就会拿旧值把刚存
# 进去的值盖回去。现场表现: 「打包为EXE」的编译环境路径设好、打包也成功, 退出
# 软件再开又要重新设一次 (YOLO工场的套件路径同理)。
EXTERNAL_KEYS = ("编译环境路径", "YOLO套件路径")


DEFAULT_SETTINGS = {
    _afd('nNCZnN1Kpxcr+fR/'): _afd('nNKMnfZg'),
    _afd('n9Wzk99upgU1'): False,
    _afd('n/OWksVt'): False,
    _afd('n8K1kPBxGQ=='): 0,
    _afd('n8K1kPBxGA=='): 0,
    _afd('n8K1kPBxpBE3'): 1600,
    _afd('n8K1kPBxqBQS'): 900,
    _afd('kMaSkcJdphUd+cdTldxgIwu7'): True,
    _afd('nvCckttoph4m+PNGld5MIje6'): True,
    _afd('kNeynd5epyg8+v1xlORkITy97ee5'): True,

    _afd('kNeynd5epDYH9M9alOtFIAmI7t+p'): True,
    _afd('kNeynd5epgQZ+tVvl+59IxKv'): True,
    _afd('neCCnOZ2pQUG+uRRlsBDLBix'): False,
    _afd('n/yZkMdRpQIE+/N2metvLDG/7viZqH1unuWA'): True,

    _afd('ncuSnOBhpzAa++xK'): False,

    _afd('ndeJk/JlqCsk+dhflvVF'): True,
    '快捷键独占': True,

    _afd('nfO8k+tspAEg+8Zfl81MIiOl'): 1,
    _afd('nfO8k+tsqD8V+fJW'): _afd('SQ=='),
    _afd('ndW3kPdkpBIS+cpYldxgIwu7'): "",

    _afd('ndW3kPdkpzAa++xKmP5e'): True,
    _afd('ndW3kPdkpBs7+8xWmeZHITy97eizqHR1'): True,

    _afd('nfiNkPV6pyg8+utwl/5IIi2h7eSB'): True,
    _afd('nfiNkPV6pyg89ep0luJA'): True,
    _afd('ndSik+NoqTgg+dhf'): False,

    _afd('ne2RnOh/phUd+cdTl/ZbIjmF7NaL'): True,
    _afd('ne2RnOh/phUd+cdTmc9dIAua4vK4q35A'): False,
    _afd('ne2RnOh/phUd+cdTmNp1LBix7viZqUh1'): _afd('nvSikM9dpDMc+cBAl+h1Iy2N'),

    _afd('kMePnddS'): _afd('AgB9NjE='),
    _afd('n/2unOJwpBId+PVjlMVKIQaa'): _afd('nNCP'),
    _afd('n/yZkMdRpgIb+uhMmPZZLAGI'): 40,

    _afd('n9S0ndBDpjEl+epzmdZCIQiR'): "",

    _afd('ISduOpp31lsxqqBH3oRTQA=='): "",
    "运行管理": "",
    **DEFAULT_HOTKEYS,
}


_x12e5 = (_afd('n/S9'), _afd('DBpXEA=='), _afd('LBpXEA=='), _afd('SQ=='), _afd('nvCN'), _afd('ndSi'), _afd('FwY='), _afd('NyY='), _afd('ndSi'))
_x85c2 = (_afd('neml'), _afd('HglOBho='), _afd('PglOBho='), _afd('SA=='), _afd('nfiE'), _afd('ne2R'), _afd('Fw5E'), _afd('Ny5k'))

_DARK_THEME_VALUES = (_afd('nvK1nfZg'), _afd('nt+TnfZg'), _afd('HAlQHg=='), _afd('PAlQHg=='), _afd('PClwPg=='))

_x1e69 = (_afd('n8K1kPBxGQ=='), _afd('n8K1kPBxGA=='), _afd('n8K1kPBxpBE3'), _afd('n8K1kPBxqBQS'), _afd('nfO8k+tspAEg+8Zfl81MIiOl'), _afd('n/yZkMdRpgIb+uhMmPZZLAGI'))
_x1a3e = (
    _afd('n9Wzk99upgU1'), _afd('n/OWksVt'), _afd('kMaSkcJdphUd+cdTldxgIwu7'), _afd('nvCckttoph4m+PNGld5MIje6'), _afd('kNeynd5epyg8+v1xlORkITy97ee5'),
    _afd('kNeynd5epDYH9M9alOtFIAmI7t+p'), _afd('kNeynd5epgQZ+tVvl+59IxKv'), _afd('neCCnOZ2pQUG+uRRlsBDLBix'), _afd('n/yZkMdRpQIE+/N2metvLDG/7viZqH1unuWA'),
    _afd('ncuSnOBhpzAa++xK'), _afd('ndeJk/JlqCsk+dhflvVF'), '快捷键独占',
    _afd('ndW3kPdkpzAa++xKmP5e'), _afd('ndW3kPdkpBs7+8xWmeZHITy97eizqHR1'),
    _afd('nfiNkPV6pyg8+utwl/5IIi2h7eSB'), _afd('nfiNkPV6pyg89ep0luJA'), _afd('ndSik+NoqTgg+dhf'),
    _afd('ne2RnOh/phUd+cdTl/ZbIjmF7NaL'), _afd('ne2RnOh/phUd+cdTmc9dIAua4vK4q35A'),
)
_x7e69 = set(HOTKEY_SETTING_KEYS)


def settings_folder():
    
    p = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    if p:
        return p
    home = os.path.expanduser(_afd('Bg=='))
    return os.path.join(home, _afd('PAdBABK3L8v5'))


def settings_path():
    return os.path.join(settings_folder(), _afd('OS7K8tU3yxdvkN4VxsQJeSrzvvM='), _afd('kNWNkcRkqRE0+/VeXwiDrQ=='))


def _x7613(val):
    if isinstance(val, bool):
        return val
    s = str(val).strip()
    if s in _x12e5:
        return True
    if s in _x85c2:
        return False
    try:
        return bool(float(s))
    except Exception:
        return False


def _x8e18(key, val):
    if key in _x1a3e:
        return _x7613(val)
    if key in _x1e69:
        try:
            return int(float(val))
        except Exception:
            return DEFAULT_SETTINGS[key]
    if key in _x7e69:

        norm = normalize_hotkey_text(val)
        return norm if norm else DEFAULT_SETTINGS[key]
    return str(val).strip()


def _fmt_value(key, val):
    if key in _x1a3e:
        return _afd('ndSi') if _x7613(val) else _afd('ne2R')
    if key in _x1e69:
        try:
            return str(int(float(val)))
        except Exception:
            return str(DEFAULT_SETTINGS[key])
    if key in _x7e69:
        norm = normalize_hotkey_text(val)
        return norm if norm else str(DEFAULT_SETTINGS[key])
    return str(val)


def load_settings():
    





    data = dict(DEFAULT_SETTINGS)
    path = settings_path()
    if not os.path.isfile(path):

        save_settings(data)
        return data
    lines = None
    try:
        with open(path, _afd('Cg=='), encoding=_afd('DRxEWEc=')) as f:
            lines = f.read().splitlines()
    except Exception:
        try:
            with open(path, _afd('Cg=='), encoding=_afd('HwpJ'), errors=_afd('EQ9MGg23')) as f:
                lines = f.read().splitlines()
        except Exception:
            lines = None
    if not lines:
        return data
    for line in lines:
        s = line.strip()
        if not s or s.startswith(_afd('Ww==')) or s.startswith(_afd('Qw==')):
            continue
        # 键名匹配必须取**最长**的那个, 不能撞上第一个就 break:
        # 「热键运行」是「热键运行管理显示 / 热键运行管理锁定」的前缀 —— 先匹配到
        # 短的, 剩下的 "管理显示：Ctrl+F10" 既不以 "：" 也不以 "=" 开头, 整行就被
        # 当成坏行丢掉。现场表现就是"软件设置里设了运行管理的显示 / 锁定热键,
        # 存不进去 (读回来永远是空), 按了没反应"。
        key = None
        for k in KEY_ORDER:
            if s.startswith(k) and (key is None or len(k) > len(key)):
                key = k
        if key is None:
            continue
        rest = s[len(key):].strip()
        if rest.startswith(_afd('l9S4')):
            val = rest[1:].strip()
        elif rest.startswith(_afd('Qg==')):
            val = rest[1:].strip()
        else:
            continue
        if not val:
            continue
        try:
            data[key] = _x8e18(key, val)
        except Exception:
            pass
    return data


def update_setting(key: str, value) -> bool:
    """读-改-写一项设置 (供主窗口之外的窗口使用)。

    save_settings 是**整表覆盖**: 调用方手里那份字典旧了, 就会连带把别人的
    设置一起写回旧值。所以这里先 load 再改再 save, 调用方不要自己拼字典。
    """
    try:
        s = load_settings()
        s[str(key)] = value
        save_settings(s)
        return True
    except Exception:
        return False


def save_settings(data):
    
    merged = dict(DEFAULT_SETTINGS)
    if isinstance(data, dict):
        for k in KEY_ORDER:
            if k in data:
                merged[k] = data[k]
    content = "".join(f"{k}：{_fmt_value(k, merged[k])}\n" for k in KEY_ORDER)
    folder = os.path.dirname(settings_path())
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        pass
    try:
        with open(settings_path(), _afd('Dw=='), encoding=_afd('DRxEWEc=')) as f:
            f.write(content)
    except Exception:
        try:
            with open(settings_path(), _afd('Dw=='), encoding=_afd('HwpJ'), errors=_afd('EQ9MGg23')) as f:
                f.write(content)
        except Exception:
            pass
