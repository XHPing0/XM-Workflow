# -*- coding: utf-8 -*-
"""运行管理 —— 顶部工具栏「运行管理」按钮背后的那一整套东西。

三块东西挤在一个文件里, 因为它们共用同一份"外观参数":

  1. **配置** (DEFAULT_CONFIG / normalize_config / load_config / save_config)
     布局 / 样式 / 设置三段参数, 存进「软件设置.ini」的「运行管理」一行 (JSON)。
     这一段是纯逻辑, 不碰窗口, 可以在没有界面的情况下自检
     (见 tools/run_manager_check.py)。

  2. **悬浮控件** (RunManagerOverlay) —— 无边框 / 置顶 / 不抢焦点的苹果风小面板:
     顶上一条总控 (全部运行 / 全部停止), 底下每个脚本一行
     (状态点 / 脚本名 / 状态 / 已跑多久 / 启停圆钮)。
     主程序最小化到托盘之后它仍然挂在桌面上 —— 于是"只看这一块就知道现在
     在跑什么、跑了多久、谁挂了"。

  3. **设置窗口** (RunManagerSettingsDialog) —— 与「构建计时器」的设置窗口同一套做法:
     改一个参数, 面板立刻跟着变; 位置既能填数字, 也能直接把面板拖到地方。

为什么"预览就是真身"
====================
计时器那边是"真身 TimerOverlayWindow + 预览 TimerBuilderWindow"两份窗口, 因为
计时器的真身只在脚本跑的时候才存在。运行管理不一样: 它平时就该开着, 再开一个
长得一模一样的预览窗口只会让人分不清哪个是真的。所以设置窗口直接把**真身**切进
"编辑中"模式 —— 面板上多一条提示、可拖动摆位、参数一改立刻重画; 关闭设置窗口时
再按「显示控件」决定它留着还是收起来。

样式取向
========
苹果风不是"画一堆图标", 而是这几件事: 大圆角 + 半透明底 + 一层很淡的描边 +
一层柔和投影; 字重只有常规和半粗两档; 颜色只有"主色 / 次要色 / 强调色"三种;
运行中的行用强调色的极淡底衬出来; 圆钮悬停才亮。这里就按这套来。
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from PySide6.QtCore import (QAbstractAnimation, QEasingCurve, QEvent, QPoint, QPointF,
                              QRect, QRectF, Qt, QTimer, QVariantAnimation)
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QGuiApplication, QImage, QPainter,
                           QPen, QPixmap, QRegion)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mainapp.zujian.lang_table import t as L


# ══════════════════════════════════════════════════════════════════════════
# 一、配置
# ══════════════════════════════════════════════════════════════════════════

#: 「软件设置.ini」里存这一整套参数的那一行 (值是 JSON, 单行)
CONFIG_KEY = "运行管理"

THEMES = ("跟随软件", "亮色", "暗色")

SCOPES = ("全部脚本", "仅活动脚本")

#: 当前配置结构版本。改出厂观感时 +1, 并在 _UPGRADES 里写清"从哪一版升上来要怎么改"
#: —— 老 ini 读出来才不会卡在旧的排版上。
CONFIG_VERSION = 6

#: {目标版本: {键: (旧出厂值, 新出厂值)}}
#: 升级只动**还是出厂值**的那些项; 用户自己调过的一律原样保留。
_UPGRADES = {
    # v1 -> v2: 字号偏小、行距偏挤 (现场反馈"字太小")
    2: {
        "宽度": (276, 300),
        "最大高度": (460, 500),
        "行高": (34, 38),
        "字体大小": (13, 15),
    },
    # v2 -> v3: 把现场最终调顺的那一套定为出厂值
    3: {
        "宽度": (300, 315),
        "不透明度": (92, 90),
        "阴影大小": (30, 10),
        "刷新间隔": (1000, 50),
        "启动时显示": (False, True),
    },
    # v3 -> v4: 每列高度 38 -> 40
    4: {
        "行高": (38, 40),
    },
    # v4 -> v5: 折叠功能整个删掉, 红绿灯回来了
    5: {},
    # v5 -> v6: 三个默认值按现场要求收一收 —— 面板别自己冒出来 (启动时显示 /
    # 自动弹出默认不再勾选), 正文字号 15 -> 14。
    6: {
        "启动时显示": (True, False),
        "自动弹出": (True, False),
        "字体大小": (15, 14),
    },
}
#: 已经删掉的配置键 —— 老 ini 里读出来直接丢弃。
#: 「屏幕位置」(九宫格 + 自定义位置) 整个删掉了: 位置只记用户拖出来的那一个,
#: 首次出现就摆在屏幕正中。老 ini 里的这一行不再参与任何计算。
_DROPPED_KEYS = ("红绿灯旧键", "折叠启动", "空闲自动收起", "屏幕位置")

DEFAULT_CONFIG: Dict[str, Any] = {
    "版本": CONFIG_VERSION,

    # ── 布局 ──────────────────────────────────────────────────────────
    # 位置只有一个来源: 用户把面板拖到哪儿就记哪儿。
    # 「位置已保存」为假 = 从没摆过 -> 首次出现放在屏幕正中 (见 resolve_position)。
    "位置已保存": False,
    "位置X": 0,
    "位置Y": 0,
    "宽度": 315,
    "最大高度": 500,
    "圆角": 16,
    "行高": 40,

    # ── 样式 ──────────────────────────────────────────────────────────
    "主题": "跟随软件",
    "背景色": "#1C1C1E",
    "文字色": "#FFFFFF",
    "强调色": "#0A84FF",
    # 「全部运行 / 全部停止」那一条分段控件的底色。原来写死 #787880 + 56 的
    # 半透明 (不跟随主题, 深浅色都用它), 现在交给用户选; 默认值就是它,
    # 所以没动过这项的人看到的还是原样。透明度仍固定 56 —— 那是"压一层淡色"
    # 的设计, 不是用户要调的参数。
    "总控背景色": "#787880",
    # 鼠标移到「全部运行 / 全部停止」上时那半块高亮的颜色 (按下去用同一个色,
    # 只是再深一点)。原来只有 :pressed 才上底色, 悬停完全没反馈。
    # 透明度跟着主题走 (深色 60 / 浅色 210), 那是"压一层淡色"的设计。
    "总控悬停色": "#FFFFFF",
    "不透明度": 90,
    "字体大小": 14,
    "红绿灯": True,
    "状态点": True,
    "状态文字": True,
    "运行耗时": True,
    "总控按钮": True,
    "投影": True,
    "阴影大小": 10,
    # 内描边: 面板里侧再画一圈边框 (开关 / 颜色 / 粗细都由用户定)。
    # 面板本来就有一根随主题走的 1px 发丝边, 这一圈是**额外**的 —— 想要卡片感
    # 就描粗一点, 不想要就关掉 (默认关, 不改变出厂外观)。
    "内描边": False,
    "描边颜色": "#FFFFFF",
    "描边粗细": 1,

    # ── 设置 ──────────────────────────────────────────────────────────
    "显示控件": True,
    "启动时显示": False,
    "自动弹出": False,
    "置顶显示": True,
    "锁定": False,
    # 锁定的加强版: 勾上之后整块面板"点不进去" (鼠标穿透到下面的窗口),
    # 只有热键能解锁 —— 给"摆好就不想被误点"的场景用。
    "锁定后不可交互": False,
    "显示范围": "全部脚本",
    # 下限就是 50ms: 面板是"看着跑"的东西, 一秒一跳太钝 (实测单次刷新 0.2~0.7ms)
    "刷新间隔": 50,
}

_THEME_ALIASES = {
    "跟随": "跟随软件", "自动": "跟随软件", "auto": "跟随软件", "跟随软件": "跟随软件",
    "亮": "亮色", "浅色": "亮色", "light": "亮色", "亮色": "亮色",
    "暗": "暗色", "深色": "暗色", "dark": "暗色", "暗色": "暗色",
}

_SCOPE_ALIASES = {
    "全部": "全部脚本", "所有": "全部脚本", "全部脚本": "全部脚本", "all": "全部脚本",
    "活动": "仅活动脚本", "仅活动": "仅活动脚本", "仅活动脚本": "仅活动脚本", "active": "仅活动脚本",
}


def _as_int(value: Any, default: int, lo: int, hi: int) -> int:
    """把配置里读出来的东西捏成 [lo, hi] 里的整数 (脏值一律退回默认)。"""
    if value is None or isinstance(value, bool):
        return int(default)
    try:
        if isinstance(value, str):
            s = value.strip()
            if not s:
                return int(default)
            v = int(float(s))
        else:
            v = int(float(value))
    except Exception:
        return int(default)
    return max(int(lo), min(int(hi), int(v)))


def _as_bool(value: Any, default: bool) -> bool:
    if value is None:
        return bool(default)
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in ("1", "true", "yes", "on", "真", "是", "开"):
        return True
    if s in ("0", "false", "no", "off", "假", "否", "关", ""):
        return False
    return bool(default)


def _as_color(value: Any, default: str) -> str:
    try:
        c = QColor(str(value or ""))
        if c.isValid():
            return c.name()
    except Exception:
        pass
    return str(default)


def normalize_config(raw: Any) -> Dict[str, Any]:
    """任意输入 -> 一份完整、能直接用的配置。

    只做"形状"上的修正 (缺键补默认 / 类型不对退回默认 / 数值夹到合法区间),
    不做主题推导 —— 好不好看是绘制阶段的事。
    """
    cfg: Dict[str, Any] = dict(DEFAULT_CONFIG)
    if isinstance(raw, Mapping):
        src = dict(raw)
    elif isinstance(raw, str) and raw.strip():
        src = {}
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                src = parsed
        except Exception:
            src = {}
    else:
        src = {}

    for key, value in src.items():
        if isinstance(key, str) and key in cfg:
            cfg[key] = value
    for key in _DROPPED_KEYS:
        cfg.pop(key, None)

    # 老版本升上来: 只抬"还是出厂值"的那些, 用户调过的不动
    try:
        src_version = _as_int(src.get("版本"), 1, 1, 999) if src else CONFIG_VERSION
    except Exception:
        src_version = 1
    # 逐级升: 后一级要拿"上一级升完之后的值"去比, 不能一直拿原始 ini 值 ——
    # 否则 v1 的用户走完 276->300 就停住, 永远到不了 315。
    migrated: Dict[str, Any] = {}
    for step in sorted(_UPGRADES):
        if src_version >= int(step):
            continue
        for key, (old, new) in _UPGRADES[step].items():
            if key not in src:
                continue
            cur = migrated.get(key, src.get(key))
            if isinstance(old, bool):
                hit = (_as_bool(cur, old) == old)
            else:
                hit = (_as_int(cur, old, -99999, 99999) == old)
            if hit:
                cfg[key] = new
                migrated[key] = new
            else:
                migrated[key] = cur

    # v6 的额外一步: 「屏幕位置」整项删掉了, 但它留下的信息还有用 ——
    # 老 ini 里写着「自定义位置」的人 = 确实拖动过面板, 那对坐标就是他要的位置,
    # 直接认下来; 写着九宫格的人从没摆过 -> 保持「位置已保存」为假, 首次出现
    # 按屏幕正中算 (这正是现场要的"删掉位置选项, 默认记住我拖的位置")。
    if src_version < 6 and "位置已保存" not in src:
        if str(src.get("屏幕位置", "") or "").strip() == "自定义位置":
            cfg["位置已保存"] = True

    cfg["主题"] = _THEME_ALIASES.get(str(cfg.get("主题", "") or "").strip(), "跟随软件")
    cfg["显示范围"] = _SCOPE_ALIASES.get(str(cfg.get("显示范围", "") or "").strip(), "全部脚本")

    cfg["位置X"] = _as_int(cfg.get("位置X"), 0, -20000, 20000)
    cfg["位置Y"] = _as_int(cfg.get("位置Y"), 0, -20000, 20000)
    cfg["宽度"] = _as_int(cfg.get("宽度"), 315, 220, 760)
    cfg["最大高度"] = _as_int(cfg.get("最大高度"), 500, 140, 1600)
    cfg["圆角"] = _as_int(cfg.get("圆角"), 16, 0, 30)
    cfg["行高"] = _as_int(cfg.get("行高"), 40, 26, 72)
    cfg["不透明度"] = _as_int(cfg.get("不透明度"), 90, 20, 100)
    cfg["字体大小"] = _as_int(cfg.get("字体大小"), 14, 10, 30)
    cfg["阴影大小"] = _as_int(cfg.get("阴影大小"), 10, 0, 60)
    # 上限 8px: 再宽就不像"描边"而像"画框"了, 而且内描边是往面板里长的,
    # 太粗会压到内容边距上。
    cfg["描边粗细"] = _as_int(cfg.get("描边粗细"), 1, 1, 8)
    # 下限放到 1ms: 现场要拿它验证"折叠动画的顿挫是不是刷新率造成的"。
    # 平时没必要 —— 面板是"看着跑"的东西, 16ms (一帧) 已经到顶, 再快只是白烧 CPU。
    cfg["刷新间隔"] = _as_int(cfg.get("刷新间隔"), 50, 1, 10000)

    cfg["背景色"] = _as_color(cfg.get("背景色"), DEFAULT_CONFIG["背景色"])
    cfg["文字色"] = _as_color(cfg.get("文字色"), DEFAULT_CONFIG["文字色"])
    cfg["强调色"] = _as_color(cfg.get("强调色"), DEFAULT_CONFIG["强调色"])
    cfg["描边颜色"] = _as_color(cfg.get("描边颜色"), DEFAULT_CONFIG["描边颜色"])
    cfg["总控背景色"] = _as_color(cfg.get("总控背景色"), DEFAULT_CONFIG["总控背景色"])
    cfg["总控悬停色"] = _as_color(cfg.get("总控悬停色"), DEFAULT_CONFIG["总控悬停色"])

    for key in ("红绿灯", "状态点", "状态文字", "运行耗时", "总控按钮", "投影",
                "内描边", "显示控件", "启动时显示", "自动弹出", "置顶显示", "锁定",
                "锁定后不可交互", "位置已保存"):
        cfg[key] = _as_bool(cfg.get(key), DEFAULT_CONFIG[key])

    cfg["版本"] = CONFIG_VERSION
    return cfg


def config_from_json(text: Any) -> Dict[str, Any]:
    return normalize_config(text)


def config_to_json(cfg: Mapping[str, Any]) -> str:
    """序列化成 ini 里那一行能放下的单行 JSON (键顺序固定, 方便肉眼比对)。"""
    data = normalize_config(cfg)
    ordered = {k: data[k] for k in DEFAULT_CONFIG}
    return json.dumps(ordered, ensure_ascii=False, separators=(",", ":"))


def load_config() -> Dict[str, Any]:
    """读配置; 顺手把老版本升一次级并落盘 (否则每次启动都要重新推一遍)。"""
    raw = ""
    try:
        from mainapp.zujian import app_settings
        raw = app_settings.load_settings().get(CONFIG_KEY, "")
    except Exception:
        raw = ""
    cfg = normalize_config(raw)
    try:
        old_version = 0
        if isinstance(raw, str) and raw.strip():
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                old_version = _as_int(parsed.get("版本"), 1, 1, 999)
        elif isinstance(raw, Mapping):
            old_version = _as_int(raw.get("版本"), 1, 1, 999)
        if old_version and old_version < CONFIG_VERSION:
            save_config(cfg)
    except Exception:
        pass
    return cfg


def save_config(cfg: Mapping[str, Any]) -> bool:
    try:
        from mainapp.zujian import app_settings
        values = app_settings.load_settings()
        values[CONFIG_KEY] = config_to_json(cfg)
        app_settings.save_settings(values)
        return True
    except Exception:
        return False


# ══════════════════════════════════════════════════════════════════════════
# 二、几何 / 颜色 / 字体小工具
# ══════════════════════════════════════════════════════════════════════════

#: 面板四周留出来画投影的空白 (窗口尺寸 = 面板尺寸 + 2 × 这个值)
SHADOW_MARGIN = 20

HEADER_H = 40
SEG_H = 36
FOOTER_H = 24
PANEL_PAD = 10
ROW_GAP = 2
EMPTY_H = 46
#: 面板上下边距 + 各段之间的间距 (只在算"列表最多能有多高"时用; 最终高度由 layout 定)
PANEL_CHROME_H = 34

# 运行状态 -> (文案键, 颜色)。颜色取 macOS 系统色。
STATE_STYLE: Dict[str, Tuple[str, str]] = {
    "running": ("rm_state_running", "#30D158"),
    "starting": ("rm_state_starting", "#0A84FF"),
    "stopping": ("rm_state_stopping", "#FF9F0A"),
    "finalizing": ("rm_state_finalizing", "#FF9F0A"),
    "armed": ("rm_state_armed", "#FF9F0A"),
    "completed": ("rm_state_completed", "#30D158"),
    "stopped": ("rm_state_stopped", "#8E8E93"),
    "failed": ("rm_state_failed", "#FF453A"),
    "idle": ("rm_state_idle", "#8E8E93"),
}
#: 这些状态算"活动的" (会出现在「仅活动脚本」范围里)
ACTIVE_STATES = ("running", "starting", "stopping", "finalizing", "armed")
#: 这些状态需要动图 (状态点呼吸)
LIVE_STATES = ("running", "starting", "finalizing")


def state_label(state_key: str) -> str:
    key = STATE_STYLE.get(str(state_key or ""), STATE_STYLE["idle"])[0]
    return L(key)


def state_color(state_key: str) -> QColor:
    return QColor(STATE_STYLE.get(str(state_key or ""), STATE_STYLE["idle"])[1])


def is_active_state(state_key: str) -> bool:
    return str(state_key or "") in ACTIVE_STATES


def rgba(color: Any, alpha: int) -> str:
    """QColor/字符串 -> QSS 能吃的 rgba()。

    注意 alpha 必须是 0~255 的整数: Qt 样式表解析器**不认** 0.0~1.0 的小数。
    """
    try:
        c = QColor(color)
    except Exception:
        c = QColor("#000000")
    if not c.isValid():
        c = QColor("#000000")
    a = max(0, min(255, int(alpha)))
    return "rgba(%d,%d,%d,%d)" % (c.red(), c.green(), c.blue(), a)


def blend(fg: Any, bg: Any, ratio: float) -> QColor:
    """把 fg 按 ratio 压到 bg 上 (用来从背景色推"行悬停色"这种中间色)。"""
    try:
        f = QColor(fg)
        b = QColor(bg)
        r = max(0.0, min(1.0, float(ratio)))
        return QColor(
            int(f.red() * r + b.red() * (1 - r)),
            int(f.green() * r + b.green() * (1 - r)),
            int(f.blue() * r + b.blue() * (1 - r)),
        )
    except Exception:
        return QColor("#000000")


def ui_font(size_px: int, bold: bool = False) -> QFont:
    """界面字体: 拉丁字母走 Segoe UI Variable (最接近 SF 的一档), 中文回落雅黑。"""
    f = QFont()
    try:
        f.setFamilies([
            "SF Pro Display", "SF Pro Text",
            "Segoe UI Variable Display", "Segoe UI Variable Text", "Segoe UI",
            "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC",
        ])
    except Exception:
        try:
            f.setFamily("Segoe UI")
        except Exception:
            pass
    try:
        f.setPixelSize(max(8, int(size_px)))
    except Exception:
        pass
    try:
        f.setBold(bool(bold))
    except Exception:
        pass
    return f


def screen_rect() -> QRect:
    """所有屏幕拼起来的总区域 (与计时器悬浮窗同一套算法)。"""
    try:
        screens = QGuiApplication.screens()
        if screens:
            geo = screens[0].geometry()
            for s in screens[1:]:
                geo = geo.united(s.geometry())
            if geo.width() > 0 and geo.height() > 0:
                return geo
    except Exception:
        pass
    try:
        app = QApplication.instance()
        if app is not None:
            scr = app.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                if g.width() > 0:
                    return g
    except Exception:
        pass
    return QRect(0, 0, 1920, 1080)


def clamp_point(x: int, y: int, w: int, h: int) -> Tuple[int, int]:
    """把窗口左上角夹回可见区域 —— 换显示器 / 改分辨率后不留一个拖不回来的窗口。"""
    geo = screen_rect()
    try:
        x = max(geo.x(), min(int(x), geo.x() + max(0, geo.width() - int(w))))
        y = max(geo.y(), min(int(y), geo.y() + max(0, geo.height() - int(h))))
    except Exception:
        pass
    return int(x), int(y)


def shadow_margin(cfg: Mapping[str, Any]) -> int:
    """面板四周留给投影的空白 —— 跟着「阴影大小」走。

    留窄了投影会被窗口边缘切掉 (看上去像方角), 留宽了窗口占的地方又虚胖。
    经验值: 模糊半径的一半 + 偏移量 (8) + 一点余量。
    """
    try:
        blur = int(normalize_config(cfg).get("阴影大小", 30))
    except Exception:
        blur = 30
    if blur <= 0:
        return 8
    return max(10, min(56, int(blur * 0.5) + 12))


def resolve_position(cfg: Mapping[str, Any], win_w: int, win_h: int,
                     margin: Optional[int] = None) -> Tuple[int, int]:
    """配置 -> 窗口左上角。

    只有两种情况 (九宫格与「精确坐标」两个设置项已经删掉了):

      * 用户摆过面板 (「位置已保存」) -> 就用存下来的那对坐标。存的是**窗口**
        坐标, 与拖动时写回的值同一套, 不然存一次就跑偏一次。
      * 从没摆过 -> 首次出现摆在**屏幕正中**。

    两种都过一遍 clamp: 换显示器 / 改分辨率之后不会留下一个拖不回来的窗口。
    (margin 参数保留: 调用方按"投影留白"算窗口大小时要对齐同一套口径。)
    """
    data = normalize_config(cfg)
    if bool(data.get("位置已保存", False)):
        return clamp_point(data["位置X"], data["位置Y"], win_w, win_h)
    geo = screen_rect()
    return clamp_point(geo.x() + (geo.width() - int(win_w)) // 2,
                       geo.y() + (geo.height() - int(win_h)) // 2,
                       win_w, win_h)


def app_is_dark() -> bool:
    """软件当前是不是暗色 (与各卡片设置窗口同一套判定)。"""
    try:
        app = QApplication.instance()
        ss = (app.styleSheet() if app is not None else "") or ""
        if "#2a2a2a" in ss or "dark" in ss.lower():
            return True
        if "#f7f8fa" in ss:
            return False
    except Exception:
        pass
    try:
        app = QApplication.instance()
        if app is not None:
            pal = app.palette()
            c = pal.color(pal.Window)
            return c.lightness() < 128
    except Exception:
        pass
    return True


def theme_colors(cfg: Mapping[str, Any]) -> Dict[str, Any]:
    """配置 -> 一组画界面要用的颜色。

    苹果的那套灰阶: 底 (背景色)、次要文字 (同色但很淡)、分隔线 (极淡)、
    行悬停 (极淡的白或黑)。全都从"背景色 + 文字色"两个锚点推出来,
    所以用户换一个底色整套跟着走, 不会出现"深底配浅灰字看不见"。
    """
    data = normalize_config(cfg)
    mode = str(data.get("主题"))
    dark = app_is_dark() if mode == "跟随软件" else (mode == "暗色")

    bg = QColor(data["背景色"])
    text = QColor(data["文字色"])
    accent = QColor(data["强调色"])
    if not dark:
        # 亮色主题: 出厂那套 (深底白字) 在浅色软件里太跳, 换成一套浅色出厂值。
        #
        # **必须成对换**: 单独换一个就是现场那个 bug —— 用户把底色改成灰
        # (#7C7C80)、字留着出厂白, 这里却把"还是出厂白"的文字色悄悄换成
        # #1D1D1F, 于是"我明明设的是 ffffff, 显示出来却是黑的"。
        # 判据: 两个**都还是出厂值**才整体换; 任意一个被用户动过, 一律照用户
        # 设的来 —— 用户选了颜色就该生效, 不再猜"他是不是没改过"。
        factory = (bg.name().upper() == DEFAULT_CONFIG["背景色"].upper()
                   and text.name().upper() == DEFAULT_CONFIG["文字色"].upper())
        if factory:
            bg = QColor("#FBFBFD")
            text = QColor("#1D1D1F")
    alpha = int(round(255 * data["不透明度"] / 100.0))

    return {
        "dark": bool(dark),
        "bg": bg,
        "bg_qss": rgba(bg, alpha),
        "border": rgba(QColor("#FFFFFF") if dark else QColor("#000000"), 30),
        "text": text,
        "text_qss": text.name(),
        "dim": rgba(text, 140),
        "dimmer": rgba(text, 96),
        "accent": accent,
        "accent_qss": accent.name(),
        "row_hover": rgba(QColor("#FFFFFF") if dark else QColor("#000000"), 18 if dark else 12),
        "row_active": rgba(accent, 40),
        "row_active_hover": rgba(accent, 58),
        # 内描边: 用户指定的颜色, 不跟主题推导 (他选了什么就是什么)
        "stroke": QColor(data["描边颜色"]),
        # 总控底色: 颜色由用户选, 透明度固定 (压一层淡色的设计, 见 DEFAULT_CONFIG)
        "seg_bg": rgba(QColor(data.get("总控背景色") or "#787880"), 56),
        # 悬停 / 按下那半块高亮: 颜色由用户选, 透明度跟主题 (深色要淡、浅色要实),
        # 按下比悬停再深一档 —— 不给另一项配置, 但按下去得有"咬合"的反馈。
        "seg_thumb": rgba(QColor(data.get("总控悬停色") or "#FFFFFF"), 60 if dark else 210),
        "seg_thumb_press": rgba(QColor(data.get("总控悬停色") or "#FFFFFF"),
                                min(255, (60 if dark else 210) + 48)),
        "seg_text": rgba(text, 178),
        "dot_track": rgba(QColor("#FFFFFF") if dark else QColor("#000000"), 30),
        "shadow": QColor(0, 0, 0, 150 if dark else 90),
    }

# ══════════════════════════════════════════════════════════════════════════
# 三、小组件
# ══════════════════════════════════════════════════════════════════════════


def make_shadow_pixmap(w: int, h: int, radius: int, blur: int,
                       color: Any, offset_y: int, pad: int) -> QPixmap:
    """把"一块圆角矩形的投影"糊成一张位图 —— **只在尺寸变化时做一次**。

    为什么不用 QGraphicsDropShadowEffect
    ------------------------------------
    它是"活的": 面板每重画一次, 它就重新模糊一遍。实测 (8 行脚本):
        有它: 单次刷新 4.7ms      没它: 0.7ms
    而面板是常驻的、还在按 50ms~1s 刷新, 于是整个界面都跟着顿 (折叠/展开时
    尤其明显, 因为那一下正好还要重排)。
    改成缓存位图之后, 每帧只是把一张现成的 pixmap 贴上去, 几乎不要钱。

    模糊的实现: 先按 1/k 缩小画一遍圆角矩形, 再平滑放大回来。一次降采样 +
    平滑放大约等于半径 k 的模糊, 全程在 Qt 的 C++ 里做, 几十微秒。
    """
    W = max(1, int(w) + pad * 2)
    H = max(1, int(h) + pad * 2)
    pm = QPixmap(W, H)
    pm.fill(Qt.transparent)
    if blur <= 0 or w <= 0 or h <= 0 or W < 3 or H < 3:
        return pm

    # 1) 先把"圆角矩形"画成一张图 (投影色的实心形状)
    src = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    src.fill(Qt.transparent)
    try:
        p = QPainter(src)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(
                QRectF(pad, pad + offset_y, w, h),
                max(0.0, float(radius)), max(0.0, float(radius)))
        finally:
            p.end()
    except Exception:
        return pm

    # 2) 模糊。优先用 opencv 的真高斯 —— 之前用"降采样再放大"凑, 衰减是三角的,
    #    看着又硬又假 (现场: "现在的阴影很丑, 没有之前的好")。
    #    sigma 取 blur/3 左右, 视觉扩散范围 ≈ 2σ, 与 Qt 那个 blurRadius 大致对得上。
    sigma = max(0.8, float(blur) / 3.0)
    out = None
    try:
        import cv2
        import numpy as np
        buf = src.constBits()
        try:
            arr = np.frombuffer(buf, dtype=np.uint8, count=W * H * 4).reshape(H, W, 4)
        except TypeError:
            arr = np.frombuffer(bytes(buf), dtype=np.uint8,
                                count=W * H * 4).reshape(H, W, 4)
        blurred = cv2.GaussianBlur(arr, (0, 0), sigmaX=sigma, sigmaY=sigma,
                                   borderType=cv2.BORDER_CONSTANT)
        out = QImage(blurred.tobytes(), W, H, W * 4,
                     QImage.Format_ARGB32_Premultiplied).copy()
    except Exception:
        out = None
    if out is None:
        # 退化路径: 两遍"缩小 -> 平滑放大", 比一遍柔和得多
        try:
            k = max(2, min(24, int(round(sigma * 2))))
            small = src.scaled(max(3, W // k), max(3, H // k),
                               Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            out = small.scaled(W, H, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        except Exception:
            out = src

    try:
        p2 = QPainter(pm)
        try:
            p2.drawImage(0, 0, out)
        finally:
            p2.end()
    except Exception:
        pass
    return pm


def rgba_to_color(color: Any, alpha: int) -> QColor:
    """QColor -> 带透明度的副本 (画半透明字形/描边用)。"""
    try:
        c = QColor(color)
    except Exception:
        c = QColor("#FFFFFF")
    if not c.isValid():
        c = QColor("#FFFFFF")
    c.setAlpha(max(0, min(255, int(alpha))))
    return c


class _StatusDot(QWidget):
    """状态点: 实心圆 + 一层很淡的光晕; 运行中会慢慢呼吸。"""

    def __init__(self, parent: Optional[QWidget] = None, diameter: int = 9) -> None:
        super().__init__(parent)
        self._d = int(diameter)
        self._color = QColor("#8E8E93")
        self._glow = False
        self._phase = 0.0
        # 只留 2px 内边距: 光晕够画就行 —— 留太多会让左边的点在视觉上比
        # 右边的圆钮更靠里, 整行看着歪 (现场一眼就看出来了)。
        self.setFixedSize(self._d + 4, self._d + 4)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._pulse = QTimer(self)
        self._pulse.setInterval(80)
        self._pulse.timeout.connect(self._on_pulse)

    def set_state(self, color: QColor, glow: bool, pulse: bool = False) -> None:
        self._color = QColor(color)
        self._glow = bool(glow)
        try:
            if pulse and not self._pulse.isActive():
                self._pulse.start()
            elif not pulse and self._pulse.isActive():
                self._pulse.stop()
                self._phase = 0.0
        except Exception:
            pass
        self.update()

    def _on_pulse(self) -> None:
        self._phase += 0.14
        if self._phase > 6.28318:
            self._phase -= 6.28318
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        try:
            import math
            p.setRenderHint(QPainter.Antialiasing, True)
            cx = self.width() / 2.0
            cy = self.height() / 2.0
            r = self._d / 2.0
            c = QColor(self._color)
            if self._glow:
                wave = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(self._phase))
                for i in (3, 2, 1):
                    g = QColor(c)
                    g.setAlpha(max(4, int(46 * wave / i)))
                    p.setPen(Qt.NoPen)
                    p.setBrush(g)
                    rr = r + i * 0.8
                    p.drawEllipse(int(cx - rr), int(cy - rr), int(rr * 2), int(rr * 2))
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))
        finally:
            p.end()


class _TrafficDot(QWidget):
    """macOS 那三颗小圆点之一 (悬停整组才显字形)。"""

    #: 直径 (含边距)。18px 比 macOS 原版略大 —— 现场要"再大一点"。
    DIAMETER = 18

    def __init__(self, color: str, glyph: str, parent=None,
                 diameter: Optional[int] = None) -> None:
        super().__init__(parent)
        self._color = QColor(color)
        self._glyph = str(glyph)
        self._hover_group = False
        self._hover_self = False
        self.on_clicked = None
        self._d = int(diameter or self.DIAMETER)
        self.setFixedSize(self._d, self._d)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def set_group_hover(self, on: bool) -> None:
        self._hover_group = bool(on)
        self.update()

    def enterEvent(self, event):
        self._hover_self = True
        self.update()
        return super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_self = False
        self.update()
        return super().leaveEvent(event)

    def mousePressEvent(self, event):
        # 吃掉按下: 不然这一次点击会被悬浮窗解释成"从空白处拖窗口"。
        if event.button() == Qt.LeftButton:
            event.accept()
            return
        event.ignore()

    def mouseReleaseEvent(self, event):
        try:
            if event.button() == Qt.LeftButton and self.rect().contains(
                    event.position().toPoint()):
                if callable(self.on_clicked):
                    self.on_clicked()
        except Exception:
            pass
        if event.button() == Qt.LeftButton:
            event.accept()
            return
        event.ignore()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            # 直径留 2px 边距, 免得抗锯齿被裁掉一圈
            r = max(4.0, (self._d - 2) / 2.0)
            cx, cy = self.width() / 2.0, self.height() / 2.0
            c = QColor(self._color)
            if not (self._hover_group or self._hover_self):
                c = blend(c, QColor("#3A3A3C"), 0.74)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawEllipse(QRectF(cx - r, cy - r, r * 2.0, r * 2.0))
            if self._hover_group or self._hover_self:
                pen = QPen(QColor(0, 0, 0, 165))
                pen.setWidthF(max(1.3, self._d * 0.10))
                pen.setCapStyle(Qt.RoundCap)
                p.setPen(pen)
                g = self._glyph
                # 一律用**浮点坐标**画: 整数化会把 7.0 变成 6/7, 字形就偏半像素
                d = max(2.6, self._d * 0.19)
                if g == "x":
                    p.drawLine(QPointF(cx - d, cy - d), QPointF(cx + d, cy + d))
                    p.drawLine(QPointF(cx + d, cy - d), QPointF(cx - d, cy + d))
                elif g == "-":
                    p.drawLine(QPointF(cx - d, cy), QPointF(cx + d, cy))
                else:
                    p.drawLine(QPointF(cx - d, cy), QPointF(cx + d, cy))
                    p.drawLine(QPointF(cx, cy - d), QPointF(cx, cy + d))
        finally:
            p.end()


class _TrafficLights(QWidget):
    """标题栏左上角那颗红点 —— 点一下收起控件。

    黄 / 绿两颗去掉了 (现场: 只留红色)。以后再想要回来的话, 照 dot_close 的
    样子再造一颗、接到 panel.on_setup / panel.on_activate_main 就行 ——
    那两个回调一直留着。
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.dot_close = _TrafficDot("#FF5F57", "x", self)
        lay.addWidget(self.dot_close)
        self.setFixedWidth(_TrafficDot.DIAMETER)
        self.setAttribute(Qt.WA_Hover, True)

    def enterEvent(self, event):
        self.dot_close.set_group_hover(True)
        return super().enterEvent(event)

    def leaveEvent(self, event):
        self.dot_close.set_group_hover(False)
        return super().leaveEvent(event)


class _LockBadge(QWidget):
    """锁定后标题栏右边出现的小锁 —— 不提示的话用户只会觉得"拖不动了"。"""

    def __init__(self, parent: Optional[QWidget] = None, size: int = 18) -> None:
        super().__init__(parent)
        self._size = int(size)
        self._color = QColor("#8E8E93")
        self._on = False
        self.setFixedSize(self._size, self._size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def set_on(self, on: bool, color: Any = None) -> None:
        self._on = bool(on)
        if color is not None:
            self._color = QColor(color)
        self.setVisible(self._on)
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._on:
            return
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            c = self._color
            pen = QPen(c)
            pen.setWidthF(1.4)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            s = float(self._size)
            w = s * 0.52
            h = s * 0.42
            x = (s - w) / 2.0
            y = s * 0.50
            p.drawRoundedRect(QRectF(x, y, w, h), 1.6, 1.6)
            p.drawArc(QRectF(x + w * 0.18, y - h * 0.62, w * 0.64, h * 1.1),
                      0, 180 * 16)
        finally:
            p.end()


class _RoundAction(QWidget):
    """行尾那颗圆钮: 苹果风的播放/停止。悬停才亮, 按下会缩一点。"""

    def __init__(self, parent: Optional[QWidget] = None, size: int = 24) -> None:
        super().__init__(parent)
        self._size = int(size)
        self._mode = "play"
        self._accent = QColor("#0A84FF")
        self._fg = QColor("#FFFFFF")
        self._bg = QColor("#1C1C1E")
        self._dim = True
        self._hover = False
        self._down = False
        self._enabled = True
        self.on_clicked: Optional[Callable[[], Any]] = None
        self.setFixedSize(self._size, self._size)
        self.setAttribute(Qt.WA_Hover, True)
        self.setCursor(Qt.PointingHandCursor)

    def set_look(self, mode: str, accent: Any, fg: Any, bg: Any, dim: bool) -> None:
        m = str(mode)
        self._mode = m if m in ("stop", "chevron_up", "chevron_down") else "play"
        self._accent = QColor(accent)
        self._fg = QColor(fg)
        self._bg = QColor(bg)
        self._dim = bool(dim)
        self.update()

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()
        return super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self._down = False
        self.update()
        return super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._down = True
            self.update()
            # **必须吃掉这一次按下**: QWidget 默认是 ignore, 事件会冒泡到父窗口,
            # 而运行管理悬浮窗把"没被子控件吃掉的按下"一律当成"拖窗口" —— 现场
            # 就是"点一下播放钮, 鼠标一动整个面板跟着跑"。
            event.accept()
            return
        event.ignore()

    def mouseReleaseEvent(self, event) -> None:
        was = self._down
        self._down = False
        self.update()
        try:
            if was and event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
                if callable(self.on_clicked):
                    self.on_clicked()
        except Exception:
            pass
        if event.button() == Qt.LeftButton:
            event.accept()
            return
        event.ignore()

    def _draw_glyph(self, p: QPainter, box: QRect) -> None:
        """把播放三角 / 停止方块画在圆心。

        注意用 **QRectF** 算中心: QRect 的中心是整数 (22 宽的矩形中心是 10),
        再配 int() 截断, 画出来的方块会比圆偏 1px (现场说的"不在圆形中心")。
        """
        from PySide6.QtCore import QPointF
        c = QRectF(box).center()
        cx = c.x()
        cy = c.y()
        if self._mode in ("chevron_up", "chevron_down"):
            pen = QPen(rgba_to_color(self._fg, 220 if self._hover else 165))
            pen.setWidthF(2.0)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            w = max(3.5, box.width() * 0.22)
            h = max(2.0, box.height() * 0.13)
            if self._mode == "chevron_up":
                h = -h
            p.drawPolyline([QPointF(cx - w, cy - h), QPointF(cx, cy + h), QPointF(cx + w, cy - h)])
            return
        if self._mode == "stop":
            side = max(6.0, box.width() * 0.34)
            p.drawRoundedRect(
                QRectF(cx - side / 2.0, cy - side / 2.0, side, side), 1.6, 1.6)
        else:
            from PySide6.QtGui import QPolygonF
            h = max(4.0, box.height() * 0.25)
            w = h * 0.86
            poly = QPolygonF([
                QPointF(cx - w * 0.5, cy - h),
                QPointF(cx + w * 0.95, cy),
                QPointF(cx - w * 0.5, cy + h),
            ])
            p.drawPolygon(poly)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing, True)
            pad = 1.0 if self._down else 0.0
            box = self.rect().adjusted(int(pad), int(pad), -int(pad), -int(pad))
            if self._mode in ("chevron_up", "chevron_down"):
                self._draw_glyph(p, box)
                return
            running = (self._mode == "stop")
            if running:
                body = QColor(self._accent)
                if self._down:
                    body = body.darker(112)
                elif self._hover:
                    body = body.lighter(108)
                p.setPen(Qt.NoPen)
                p.setBrush(body)
                p.drawEllipse(box)
                p.setBrush(QColor(self._fg))
                self._draw_glyph(p, box)
                return
            if self._hover:
                body = QColor(self._accent)
                if self._down:
                    body = body.darker(112)
                p.setPen(Qt.NoPen)
                p.setBrush(body)
                p.drawEllipse(box)
                p.setBrush(QColor(self._fg))
            else:
                pen = QPen(rgba_to_color(self._fg, 165))
                pen.setWidthF(1.2)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(box.adjusted(1, 1, -1, -1))
                p.setPen(Qt.NoPen)
                p.setBrush(rgba_to_color(self._fg, 200))
            self._draw_glyph(p, box)
        finally:
            p.end()


class _ScriptRow(QFrame):
    """一个脚本一行: 状态点 · 名字 · 状态 · 耗时 · 圆钮。"""

    def __init__(self, name: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("RMRow")
        self.script_name = str(name)
        self._info: Dict[str, Any] = {}
        self._cfg: Dict[str, Any] = dict(DEFAULT_CONFIG)
        self._colors: Dict[str, Any] = theme_colors(DEFAULT_CONFIG)
        self.on_toggle: Optional[Callable[[str], Any]] = None

        # 左右留白按"视觉边距"配平: 状态点自带 2px 内边距 (9+4=13 宽),
        # 圆钮没有内边距 -> 左边 8+2=10、右边 10, 两头一样齐。
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 0, 10, 0)
        lay.setSpacing(7)
        self.dot = _StatusDot(self, 9)
        self.name_lab = QLabel(self.script_name, self)
        self.name_lab.setObjectName("RMName")
        # **必须能被压缩**: 脚本名一长, 名字标签的 sizeHint 会把整行顶宽 ——
        # 行比列表口还宽, 右边那颗启停圆钮就被裁在口子外面, 点都点不到。
        # 这里让名字让位 (Ignored + 最小宽度), 超出的部分在 _elide_name 里打省略号,
        # 完整名字挂在 tooltip 上。
        self.name_lab.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.name_lab.setMinimumWidth(28)
        # 盯住**标签自己**的尺寸变化: 整行没动、只有名字那一格被 layout 重新分宽度
        # 的时候, 行的 resizeEvent 是不响的 (试过, 名字会一直停在很早以前算的
        # "a…" 上)。
        self.name_lab.installEventFilter(self)
        self.state_lab = QLabel("", self)
        self.state_lab.setObjectName("RMState")
        self.time_lab = QLabel("", self)
        self.time_lab.setObjectName("RMTime")
        self.time_lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.btn = _RoundAction(self, 22)
        self.btn.on_clicked = self._on_click
        lay.addWidget(self.dot, 0, Qt.AlignVCenter)
        lay.addWidget(self.name_lab, 1, Qt.AlignVCenter)
        lay.addWidget(self.state_lab, 0, Qt.AlignVCenter)
        lay.addWidget(self.time_lab, 0, Qt.AlignVCenter)
        lay.addWidget(self.btn, 0, Qt.AlignVCenter)

    def _on_click(self) -> None:
        cb = self.on_toggle
        if callable(cb):
            try:
                cb(self.script_name)
            except Exception:
                pass

    def apply_config(self, cfg: Mapping[str, Any], colors: Mapping[str, Any], radius: int) -> None:
        self._cfg = dict(cfg)
        self._colors = dict(colors)
        hover = colors.get("row_hover")
        if bool(self._info.get("active")):
            qss = (
                "#RMRow { background: %s; border-radius: %dpx; }"
                "#RMRow:hover { background: %s; }"
                % (colors.get("row_active"), radius, colors.get("row_active_hover"))
            )
            self.btn.set_look("stop", colors.get("accent"), "#FFFFFF", colors.get("bg"), True)
        else:
            qss = (
                "#RMRow { background: transparent; border-radius: %dpx; }"
                "#RMRow:hover { background: %s; }" % (radius, hover)
            )
            self.btn.set_look("play", colors.get("accent"), colors.get("text"),
                              colors.get("bg"), bool(colors.get("dark")))
        self.setStyleSheet(qss)
        base = int(cfg.get("字体大小", 15))
        self.name_lab.setFont(ui_font(base, bold=False))
        self.name_lab.setStyleSheet(
            "QLabel { color: %s; background: transparent; }" % colors.get("text_qss"))
        small = max(9, base - 2)
        self.state_lab.setFont(ui_font(small))
        self.state_lab.setStyleSheet(
            "QLabel { color: %s; background: transparent; }" % colors.get("dim"))
        self.time_lab.setFont(ui_font(small))
        self.time_lab.setStyleSheet(
            "QLabel { color: %s; background: transparent; }" % colors.get("dimmer"))
        # 状态 / 耗时两列**定宽右对齐**: 不定宽的话, 有耗时的那行会把状态文字往
        # 左推 (现场截图: 第一行"未运行"比后两行靠左 25px), 一列字全对不齐。
        state_w, time_w = column_widths(small)
        self.state_lab.setFixedWidth(state_w)
        self.state_lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.time_lab.setFixedWidth(time_w)
        self.time_lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.state_lab.setVisible(bool(cfg.get("状态文字", True)))
        self.time_lab.setVisible(bool(cfg.get("运行耗时", True)))
        self.dot.setVisible(bool(cfg.get("状态点", True)))
        try:
            self.setFixedHeight(int(cfg.get("行高", 34)))
        except Exception:
            pass
        self._elide_name()
        self.refresh_look()

    def _elide_name(self) -> None:
        """把脚本名按当前宽度截成 "前几个字…"。"""
        try:
            w = int(self.name_lab.width()) - 2
            if w <= 0:
                return
            txt = QFontMetrics(self.name_lab.font()).elidedText(
                self.script_name, Qt.ElideRight, w)
            if self.name_lab.text() != txt:
                self.name_lab.setText(txt)
        except Exception:
            pass

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._elide_name()

    def eventFilter(self, obj, event):
        if obj is self.name_lab and event.type() == QEvent.Resize:
            self._elide_name()
        return super().eventFilter(obj, event)

    def update_info(self, info: Mapping[str, Any]) -> None:
        before = (str(self._info.get("state", "")), bool(self._info.get("active")))
        self._info = dict(info or {})
        after = (str(self._info.get("state", "")), bool(self._info.get("active")))
        if before != after:
            self.apply_config(self._cfg, self._colors, max(6, int(self._cfg.get("圆角", 16)) - 8))
        self.refresh_look()

    def refresh_look(self) -> None:
        """按当前状态重画这一行。

        刷新间隔最低可以到 50ms —— 每一拍都无脑 setText 的话, 一堆 QLabel 会
        一直在重排。这里只在**显示的文字真的变了**才写回去。
        """
        key = str(self._info.get("state", "idle"))
        label = state_label(key)
        if self.state_lab.text() != label:
            self.state_lab.setText(label)
        elapsed = float(self._info.get("elapsed", 0.0) or 0.0)
        if (is_active_state(key) or key == "completed") and elapsed > 0:
            shown = _fmt_elapsed(elapsed)
        else:
            shown = ""
        if self.time_lab.text() != shown:
            self.time_lab.setText(shown)
        self.dot.set_state(state_color(key), glow=bool(self._info.get("active")),
                           pulse=(key in LIVE_STATES))
        try:
            tip = "%s | %s%s" % (
                self.script_name,
                state_label(key),
                ("  " + _fmt_elapsed(elapsed)) if elapsed > 0 else "",
            )
            self.setToolTip(tip)
        except Exception:
            pass


_COLUMN_W_CACHE: Dict[int, Tuple[int, int]] = {}


def column_widths(font_px: int) -> Tuple[int, int]:
    """「状态」「耗时」两列该留多宽 (按字号缓存)。

    两列都定宽右对齐, 每一行的状态文字才会落在同一个 x 上 —— 不然"有耗时的
    那行"会把状态文字顶到左边去, 看着就是一列字参差不齐。
    """
    key = int(font_px)
    hit = _COLUMN_W_CACHE.get(key)
    if hit is not None:
        return hit
    try:
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(ui_font(key))
        state_w = 0
        for item in STATE_STYLE.values():
            try:
                state_w = max(state_w, fm.horizontalAdvance(L(item[0])))
            except Exception:
                continue
        time_w = fm.horizontalAdvance("00:00:00")
    except Exception:
        state_w, time_w = 48, 44
    state_w = max(28, int(state_w) + 6)
    time_w = max(30, int(time_w) + 6)
    _COLUMN_W_CACHE[key] = (state_w, time_w)
    return state_w, time_w


def _fmt_elapsed(seconds: float) -> str:
    """秒 -> mm:ss / h:mm:ss (与计时器悬浮窗同一套写法)。"""
    try:
        s = max(0, int(round(float(seconds))))
    except Exception:
        s = 0
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h > 0:
        return "%d:%02d:%02d" % (h, m, sec)
    return "%02d:%02d" % (m, sec)


class _ArrowComboBox(QComboBox):
    """自绘小三角的下拉框 (与各卡片设置窗口同款)。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._arrow_color: Optional[QColor] = None

    def set_arrow_color(self, color: Optional[QColor]) -> None:
        self._arrow_color = QColor(color) if color is not None else None
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        try:
            from PySide6.QtGui import QPalette, QPolygon
            from PySide6.QtWidgets import QStyle, QStyleOptionComboBox
            opt = QStyleOptionComboBox()
            try:
                self.initStyleOption(opt)
            except Exception:
                pass
            r = self.style().subControlRect(
                QStyle.CC_ComboBox, opt, QStyle.SC_ComboBoxArrow, self)
            if not r.isValid():
                return
            c = self._arrow_color
            if c is None:
                c = self.palette().color(QPalette.ButtonText)
            p = QPainter(self)
            try:
                p.setRenderHint(QPainter.Antialiasing, True)
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                size = max(1, min(int(r.width()), int(r.height())))
                half = max(3, int(size * 0.24))
                height = max(2, int(size * 0.16))
                cx = int(r.center().x())
                cy = int(r.center().y())
                p.drawPolygon(QPolygon([
                    QPoint(cx - half, cy - max(1, height // 2)),
                    QPoint(cx + half, cy - max(1, height // 2)),
                    QPoint(cx, cy + height),
                ]))
            finally:
                p.end()
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════════════════
# 四、面板本体
# ══════════════════════════════════════════════════════════════════════════


class RunManagerPanel(QFrame):
    """运行管理面板 (纯外观 + 回调, 不认识脚本引擎)。

    宿主 (RunManagerOverlay) 负责位置、拖动、把引擎状态喂进来。
    这样面板本身可以单独摆进任何窗口当预览用。
    """

    def __init__(self, config: Mapping[str, Any], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("RMPanel")
        self._cfg: Dict[str, Any] = normalize_config(config)
        self._colors: Dict[str, Any] = theme_colors(self._cfg)
        self._rows: Dict[str, _ScriptRow] = {}
        self._order: List[str] = []
        #: 宿主最近一次灌进来的**真实**行 (预览态下也照记, 退出预览用它回填)
        self._real_rows: List[Dict[str, Any]] = []
        self._preview = False
        self._demo: Dict[str, Dict[str, Any]] = {}

        self.on_toggle: Optional[Callable[[str], Any]] = None
        self.on_start_all: Optional[Callable[[], Any]] = None
        self.on_stop_all: Optional[Callable[[], Any]] = None
        self.on_close: Optional[Callable[[], Any]] = None
        self.on_activate_main: Optional[Callable[[], Any]] = None
        self.on_setup: Optional[Callable[[], Any]] = None

        self._build()
        self.apply_config(self._cfg)

    # ── 搭建 (只做一次) ───────────────────────────────────────────────
    def _build(self) -> None:
        # 里面所有东西先装进一个**定高**容器, 面板再把这个容器按折叠程度裁掉。
        # 直接压缩面板高度会去挤里面的控件 (现场截图里"全部运行"被压成一条),
        # 裁切则只会让下面露不出来 —— 卷帘门的观感才对。
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self._content = QWidget(self)
        self._content.setObjectName("RMContent")
        # 只给竖直方向的对齐: 水平方向让 layout 自己铺满"内容矩形"。
        # (面板是带 1px 描边的 QFrame, 写着 AlignLeft 又自己 setFixedWidth 的话,
        #  整块内容会从描边里侧起步、往右挪 1px —— 标题跟着偏, 一眼看得出。)
        outer.addWidget(self._content, 0, Qt.AlignTop)
        self._content_full_h = 0

        root = QVBoxLayout(self._content)
        root.setContentsMargins(PANEL_PAD, PANEL_PAD - 4, PANEL_PAD, PANEL_PAD - 2)
        root.setSpacing(6)

        # 标题栏 —— 左边红绿灯, 中间标题**正中**, 右边一块等宽占位放小锁。
        # (左右两边宽度必须相等, 标题才真的在正中; 小锁隐藏时也占位。)
        self.header = QWidget(self)
        self.header.setObjectName("RMHeader")
        head = QHBoxLayout(self.header)
        head.setContentsMargins(2, 0, 2, 0)
        head.setSpacing(6)
        self.lights = _TrafficLights(self.header)
        # 关掉「显示红绿灯」时**也占着位置**: 左边少了 58px 而右边占位还在,
        # 标题就会被顶得偏左 —— 用户明确要求标题居中, 这里不能让它跑。
        try:
            _lsp = self.lights.sizePolicy()
            _lsp.setRetainSizeWhenHidden(True)
            self.lights.setSizePolicy(_lsp)
        except Exception:
            pass
        head.addWidget(self.lights, 0, Qt.AlignVCenter)

        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(0)
        self.title_lab = QLabel(L("rm_title"), self.header)
        self.title_lab.setObjectName("RMTitle")
        self.title_lab.setAlignment(Qt.AlignCenter)
        # 副标题 ("全部闲置 / N 个在跑") 已按现场要求整行撤掉 —— 标题下面不再挂字。
        # 文案键 rm_sub_fmt / rm_sub_idle 仍留在语言表里 (老版本回滚不会缺键)。
        title_box.addWidget(self.title_lab)
        head.addLayout(title_box, 1)

        right_box = QWidget(self.header)
        right_box.setFixedWidth(self.lights.width())
        rb = QHBoxLayout(right_box)
        rb.setContentsMargins(0, 0, 0, 0)
        rb.setSpacing(0)
        rb.addStretch(1)
        self.lock_badge = _LockBadge(right_box, 18)
        self.lock_badge.setVisible(False)
        try:
            _sp = self.lock_badge.sizePolicy()
            _sp.setRetainSizeWhenHidden(True)
            self.lock_badge.setSizePolicy(_sp)
        except Exception:
            pass
        rb.addWidget(self.lock_badge, 0, Qt.AlignVCenter)
        head.addWidget(right_box, 0, Qt.AlignVCenter)
        root.addWidget(self.header, 0)

        # 总控 (分段控件)
        self.segment = QFrame(self)
        self.segment.setObjectName("RMSeg")
        # 内边距 2 + 块间距 0: 两颗按钮各占**正好一半**, 按下去那块背景就是
        # 半块 (原来留 3px 缝, 看着像浮在里面的小胶囊, 现场说"没占满一半")。
        seg = QHBoxLayout(self.segment)
        seg.setContentsMargins(2, 2, 2, 2)
        seg.setSpacing(0)
        self.btn_start_all = QPushButton(L("rm_start_all"), self.segment)
        self.btn_stop_all = QPushButton(L("rm_stop_all"), self.segment)
        for b in (self.btn_start_all, self.btn_stop_all):
            b.setObjectName("RMSegBtn")
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            seg.addWidget(b, 1)
        self.segment.setFixedHeight(SEG_H - 4)
        root.addWidget(self.segment, 0)

        # 列表
        # 打开鼠标跟踪: 面板空白处的"没按键的移动"也要送上来 (冒泡给悬浮窗),
        # 好让悬浮窗那条"左键其实已经松了"的自愈判定跑得起来。
        try:
            self.setMouseTracking(True)
        except Exception:
            pass
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("RMScroll")
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.rows_host = QWidget(self.scroll)
        self.rows_host.setObjectName("RMRows")
        self.rows_lay = QVBoxLayout(self.rows_host)
        self.rows_lay.setContentsMargins(0, 0, 0, 0)
        self.rows_lay.setSpacing(ROW_GAP)
        self.rows_lay.addStretch(1)
        self.scroll.setWidget(self.rows_host)
        root.addWidget(self.scroll, 0)

        self.empty_lab = QLabel(L("rm_empty"), self)
        self.empty_lab.setObjectName("RMEmpty")
        self.empty_lab.setAlignment(Qt.AlignCenter)
        root.addWidget(self.empty_lab, 0)

        self.footer_lab = QLabel("", self)
        self.footer_lab.setObjectName("RMFooter")
        root.addWidget(self.footer_lab, 0)

        # 交互
        self.lights.dot_close.on_clicked = self._emit_close
        self.lights.dot_close.setToolTip(L("rm_tip_close"))
        self.btn_start_all.clicked.connect(self._emit_start_all)
        self.btn_stop_all.clicked.connect(self._emit_stop_all)
        self.header.installEventFilter(self)

    # ── 宿主回调 ─────────────────────────────────────────────────────
    def _emit_close(self) -> None:
        if callable(self.on_close):
            self.on_close()

    def _emit_activate_main(self) -> None:
        if callable(self.on_activate_main):
            self.on_activate_main()

    def _emit_setup(self) -> None:
        if callable(self.on_setup):
            self.on_setup()

    def _emit_start_all(self) -> None:
        if callable(self.on_start_all):
            self.on_start_all()

    def _emit_stop_all(self) -> None:
        if callable(self.on_stop_all):
            self.on_stop_all()

    # ── 预览模式 ─────────────────────────────────────────────────────
    def set_preview(self, on: bool, demo_rows: Optional[Sequence[Mapping[str, Any]]] = None) -> None:
        self._preview = bool(on)
        self._demo = {}
        if self._preview:
            for item in (demo_rows or []):
                try:
                    name = str(item.get("name") or "")
                    if name:
                        self._demo[name] = dict(item)
                except Exception:
                    continue
        # 预览时**不加**「· 编辑中」: 用户要的就是标题一直叫「运行管理」
        try:
            self.title_lab.setText(L("rm_title"))
        except Exception:
            pass
        # 演示数据也要"喂一遍": 光记在 _demo 里没人去读, 预览就始终是空的。
        # 退出预览则相反: 拿刚记下的**真实数据立刻回填** —— 不能等宿主下一拍,
        # 它可能因为去重缓存整拍跳过, 面板就会一直空着 (现场那个 bug)。
        if self._preview:
            self._apply_rows([dict(v) for v in self._demo.values()])
        else:
            self._apply_rows(list(self._real_rows))

    @property
    def preview(self) -> bool:
        return bool(self._preview)

    # ── 外观 ─────────────────────────────────────────────────────────
    def apply_config(self, config: Mapping[str, Any]) -> None:
        self._cfg = normalize_config(config)
        self._colors = theme_colors(self._cfg)

        radius = int(self._cfg["圆角"])
        font = int(self._cfg["字体大小"])
        colors = self._colors

        self.setStyleSheet(
            "#RMPanel {"
            " background: %s;"
            " border: 1px solid %s;"
            " border-radius: %dpx;"
            " }"
            "#RMContent, #RMHeader, #RMRows, #RMScroll,"
            " #RMScroll > QWidget > QWidget { background: transparent; }"
            "#RMTitle { color: %s; background: transparent; }"
            "#RMSub, #RMFooter, #RMEmpty { color: %s; background: transparent; }"
            "#RMSeg { background: %s; border-radius: 9px; border: none; }"
            "#RMSegBtn {"
            " color: %s; background: transparent; border: none;"
            " border-radius: 7px; padding: 3px 8px;"
            " }"
            "#RMSegBtn:hover { background: %s; color: %s; }"
            "#RMSegBtn:pressed { background: %s; color: %s; }"
            "QScrollBar:vertical { background: transparent; width: 7px; margin: 0; }"
            "QScrollBar::handle:vertical { background: %s; min-height: 26px; border-radius: 3px; }"
            "QScrollBar::handle:vertical:hover { background: %s; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
            % (
                colors["bg_qss"], colors["border"], radius,
                colors["text_qss"], colors["dim"],
                colors["seg_bg"],
                colors["seg_text"],
                colors["seg_thumb"], colors["text_qss"],
                colors["seg_thumb_press"], colors["text_qss"],
                colors["dot_track"], colors["dim"],
            )
        )

        # 字号分档: 标题 = 总控按钮 > 正文(行名) > 副标题/状态 > 页脚。
        # 「字体大小」这一项说的就是**正文**那一档。
        self.title_lab.setFont(ui_font(font + 3, bold=True))
        small = max(10, font - 2)
        self.footer_lab.setFont(ui_font(max(9, font - 3)))
        self.empty_lab.setFont(ui_font(small))
        for b in (self.btn_start_all, self.btn_stop_all):
            # 「全部运行 / 全部停止」与**标题同一档** (现场要求: 原来按正文-2 算,
            # 比标题小 5px, 看着像次级控件; 它们是面板上最大的两个动作)。
            # 只跟字号走, 不加粗 —— 加粗仍然只留给标题, 层级不会被拉平。
            b.setFont(ui_font(font + 3))
        # 总控那一条的高度**跟着「每行高度」走** (现场要求)。
        self.segment.setVisible(bool(self._cfg.get("总控按钮", True)))
        self.lights.setVisible(bool(self._cfg.get("红绿灯", True)))
        self.lock_badge.set_on(bool(self._cfg.get("锁定", False)), colors["dim"])

        # 投影: 交给宿主 (RunManagerOverlay) 用缓存位图画 —— 见 shadow_spec()
        try:
            if self.graphicsEffect() is not None:
                self.setGraphicsEffect(None)
        except Exception:
            pass

        try:
            self.setFixedWidth(int(self._cfg["宽度"]))
        except Exception:
            pass

        for row in list(self._rows.values()):
            row.apply_config(self._cfg, colors, max(6, radius - 8))
        self._geom_key = None
        self._refresh_geometry()
        # 内描边是自己画的 (不是 QSS), 改了参数得让这块重画一次
        self.update()

    # ── 绘制 ─────────────────────────────────────────────────────────
    def paintEvent(self, event) -> None:
        """面板底 + 用户要的「内描边」。

        * 先让 QFrame 按样式表把底和那根 1px 发丝边画完, 再往上面加描边;
        * 描边只能往**里**长: QSS 的 border 是居中画的, 想加粗就得压到面板
          内里去, 往外长会被无边框窗口的边缘切掉, 面板尺寸也不该跟着变;
        * 所以整圈往里让开 1px (发丝边占的那一圈) 再加半个笔宽, 圆角与面板
          一致 —— 视觉上就是"贴着面板内侧又描了一圈"。
        """
        super().paintEvent(event)
        if not bool(self._cfg.get("内描边", False)):
            return
        try:
            width = max(1, int(self._cfg.get("描边粗细", 1)))
            color = self._colors.get("stroke")
            if not isinstance(color, QColor):
                color = QColor(str(color or "#FFFFFF"))
            p = QPainter(self)
            try:
                p.setRenderHint(QPainter.Antialiasing, True)
                pen = QPen(color)
                pen.setWidth(int(width))
                try:
                    pen.setJoinStyle(Qt.RoundJoin)
                except Exception:
                    pass
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                half = float(width) / 2.0
                # 让开 QSS 那根 1px 发丝边, 描边整圈落在它里侧
                inset = 1.0 + half
                rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
                if rect.width() <= 1.0 or rect.height() <= 1.0:
                    return
                # **圆角必须跟着缩**: 往里让了 inset, 圆角半径也要减掉同一个数,
                # 两条弧才同心 —— 间距沿整圈处处相等, 四角跟窗口的角对得上。
                # 照抄面板的圆角值 (不减 inset) 就是"看着像个方一点的框":
                # 角上的间距会比边上大 √2 倍, 描边的四角明显往外张。
                radius = max(0.0, float(max(0, int(self._cfg.get("圆角", 0)))) - inset)
                radius = min(radius, min(rect.width(), rect.height()) / 2.0)
                p.drawRoundedRect(rect, radius, radius)
            finally:
                p.end()
        except Exception:
            pass

    # ── 数据 ─────────────────────────────────────────────────────────
    def set_rows(self, rows: Sequence[Mapping[str, Any]]) -> None:
        """喂进脚本状态。名字集合不变时只改文字 (不重建控件, 免得闪)。"""
        data: List[Dict[str, Any]] = []
        for item in (rows or []):
            if isinstance(item, Mapping):
                data.append(dict(item))
        # 预览态也要把**真实数据**记下来: 退出预览时面板得立刻把它们摆回来。
        # 不记的后果就是现场那个 bug —— 预览期间宿主灌进来的真实行被丢掉,
        # 而宿主的去重缓存认为"这一拍已经灌过了", 于是退出预览后面板一直空着,
        # 直到某个脚本状态变了才补上 ("要手动运行一次脚本才刷出来")。
        self._real_rows = data
        if self._preview and self._demo:
            data = [dict(v) for v in self._demo.values()]
        self._apply_rows(data)

    def _apply_rows(self, data: Sequence[Mapping[str, Any]]) -> None:
        """把一批行真正铺到界面上 —— 演示数据与真实数据走的都是这一条。

        单独拆出来是因为它**不碰 _real_rows**: 预览时喂演示数据不能把刚记下的
        真实行覆盖掉, 否则退出预览就没东西可回填了。
        """
        wanted = [str(it.get("name") or "") for it in data]
        if wanted != self._order:
            self._rebuild_rows(wanted)
        for item in data:
            row = self._rows.get(str(item.get("name") or ""))
            if row is not None:
                row.update_info(item)
        self._update_summary()
        self._refresh_geometry()

    def _rebuild_rows(self, names: Sequence[str]) -> None:
        for row in list(self._rows.values()):
            try:
                self.rows_lay.removeWidget(row)
                row.setParent(None)
                row.deleteLater()
            except Exception:
                pass
        self._rows = {}
        self._order = [str(n) for n in names]
        for name in self._order:
            row = _ScriptRow(name, self.rows_host)
            row.on_toggle = self._on_row_toggle
            row.apply_config(self._cfg, self._colors, max(6, int(self._cfg["圆角"]) - 8))
            self.rows_lay.insertWidget(self.rows_lay.count() - 1, row)
            self._rows[name] = row

    def _on_row_toggle(self, name: str) -> None:
        if self._preview:
            # 预览里点一下只改演示数据的样子, 绝不真的去启停脚本
            demo = self._demo.get(str(name))
            if isinstance(demo, dict):
                active = not bool(demo.get("active"))
                demo["active"] = active
                demo["state"] = "running" if active else "idle"
                demo["elapsed"] = demo.get("elapsed", 0.0) if active else 0.0
                row = self._rows.get(str(name))
                if row is not None:
                    row.update_info(demo)
                self._update_summary()
            return
        cb = self.on_toggle
        if callable(cb):
            cb(str(name))

    def _update_summary(self) -> None:
        total = len(self._order)
        running = 0
        for row in self._rows.values():
            if is_active_state(row._info.get("state")):
                running += 1
        # 只在**文字真的变了**才写: 刷新间隔最低 50ms, 每拍都 setText 会让
        # QLabel 一直标脏、一直重画 (叠加投影时就是肉眼可见的顿)。
        footer = L("rm_footer_fmt").format(total=total, running=running) if total else ""
        if self.footer_lab.text() != footer:
            self.footer_lab.setText(footer)
        # 空态那行显不显由 apply_fold 定 (跟着折叠程度走), 这里不插手

    def retranslate(self) -> None:
        """换语言: 面板上所有"查表来的文字"重刷一遍 (不动布局, 不重建控件)。

        这块面板是**常驻桌面**的真身 —— 用户在主界面切了语言, 它得当场跟着变。
        原来这些字都是建的时候查一次表就 setText 了, 面板一挂上去就再没查过,
        只能靠"关掉运行管理再打开"才刷新 (现场报的就是这个)。
        """
        for widget, key in ((self.title_lab, "rm_title"),
                            (self.btn_start_all, "rm_start_all"),
                            (self.btn_stop_all, "rm_stop_all"),
                            (self.empty_lab, "rm_empty")):
            try:
                widget.setText(L(key))
            except Exception:
                pass
        try:
            self.lights.dot_close.setToolTip(L("rm_tip_close"))
        except Exception:
            pass
        for row in list(self._rows.values()):
            try:
                # 行里的状态文字 / tooltip 也是查表的 (refresh_look 只管"变了才写")
                row.refresh_look()
            except Exception:
                pass
        self._update_summary()          # 页脚: 共 N 个脚本 · M 个在跑

    def shadow_spec(self) -> Dict[str, Any]:
        """投影参数 (宿主拿去生成缓存位图)。

        面板自己**不画**投影 —— QGraphicsDropShadowEffect 是活的, 面板每重画
        一次它就重模糊一次 (实测把单次刷新从 0.7ms 拖到 4.7ms), 常驻控件扛不住。
        """
        cfg = self._cfg
        try:
            blur = int(cfg.get("阴影大小", 30))
        except Exception:
            blur = 30
        if not bool(cfg.get("投影", True)):
            blur = 0
        return {
            "on": blur > 0,
            "blur": blur,
            "radius": int(cfg.get("圆角", 16)),
            "offset_y": int(max(2, min(18, blur // 4 + 2))) if blur > 0 else 0,
            "color": self._colors.get("shadow"),
        }

    # ── 尺寸 ─────────────────────────────────────────────────────────
    def head_height(self) -> int:
        """标题栏高度跟着字号走。

        副标题撤掉之后这里只剩一行标题, 所以按"一行字 + 上下留白"算 ——
        原来那个 2.7 倍 (还有预览时额外加的 16px) 是给两行留的, 留着会空一大条。
        """
        font = int(self._cfg["字体大小"])
        return max(30, int(font * 1.6) + 12)

    def _seg_height(self) -> int:
        """总控那一条的高度 —— **跟着「每行高度」走** (现场要求)。"""
        cfg = self._cfg
        if not bool(cfg.get("总控按钮", True)):
            return 0
        return max(22, int(cfg["行高"])) + 4

    def _rows_full_height(self) -> int:
        """列表区"完全展开"时该有多高 (按最大高度封顶)。"""
        cfg = self._cfg
        row_h = int(cfg["行高"])
        count = len(self._order)
        if not count:
            return 0
        full = int(count * (row_h + ROW_GAP))
        chrome = PANEL_CHROME_H + self.head_height() + self._seg_height() + FOOTER_H
        floor = row_h + ROW_GAP
        return max(floor, min(full, max(floor, int(cfg["最大高度"]) - chrome)))

    def _layout_children(self) -> int:
        """把每一块按配置摆好, 返回内容总高。

        面板最底下永远是页脚 + 内边距 (纯背景), 圆角不会被某个子控件切方
        (子控件只按父控件的**矩形**裁剪, 不按圆角)。
        """
        cfg = self._cfg
        row_h = int(cfg["行高"])
        try:
            self.setFixedWidth(int(cfg["宽度"]))
        except Exception:
            pass
        self.header.setFixedHeight(self.head_height())
        seg_h = self._seg_height()
        self.segment.setFixedHeight(int(seg_h))
        self.segment.setVisible(seg_h > 0)
        for b in (self.btn_start_all, self.btn_stop_all):
            try:
                b.setMinimumHeight(max(0, int(seg_h) - 6))
                b.setMaximumHeight(16777215)
            except Exception:
                pass

        count = len(self._order)
        rows_h = self._rows_full_height()
        empty_h = 0 if count else EMPTY_H
        try:
            self.rows_host.setMinimumHeight(int(count * (row_h + ROW_GAP)))
        except Exception:
            pass
        foot_h = FOOTER_H if self.footer_lab.text() else 0
        self.footer_lab.setFixedHeight(int(foot_h))
        self.footer_lab.setVisible(foot_h > 0)

        self.scroll.setFixedHeight(int(rows_h))
        self.scroll.setVisible(rows_h > 0)
        self.empty_lab.setFixedHeight(int(empty_h))
        self.empty_lab.setVisible(empty_h > 0)
        self._content_full_h = int(self._content_total())
        return int(self._content_full_h)

    def _content_total(self) -> int:
        """让 layout 报一次内容总高。"""
        total = 0
        try:
            lay = self._content.layout()
            if lay is not None:
                lay.invalidate()
                lay.activate()
                total = int(lay.totalSizeHint().height())
        except Exception:
            total = 0
        if total <= 0:
            total = (PANEL_CHROME_H + self.head_height() + self._seg_height()
                     + self._rows_full_height() + (0 if self._order else EMPTY_H))
        return int(total)

    def _refresh_geometry(self) -> None:
        """按配置重算尺寸 —— 把子控件摆好, 面板高度 = layout 报出来的内容总高。

        高度**不手算**: 手算那版漏了 layout 自己的间距和边距, 列表比面板高出一截,
        最后一行和页脚叠在一起。这里只决定"各段多高", 总数交给 layout。
        """
        cfg = self._cfg
        key = (int(cfg["宽度"]), int(cfg["行高"]), len(self._order),
               bool(self._preview), bool(cfg.get("总控按钮", True)),
               str(self.footer_lab.text() or ""), int(cfg["字体大小"]),
               int(cfg["最大高度"]))
        if key == getattr(self, "_geom_key", None):
            return
        self._geom_key = key
        self._layout_children()
        total = self._content_total()
        try:
            self._content.setFixedHeight(int(total))
            self.setFixedHeight(int(total))
        except Exception:
            pass



# ══════════════════════════════════════════════════════════════════════════
# 五、悬浮控件 (真身)
# ══════════════════════════════════════════════════════════════════════════


class RunManagerOverlay(QWidget):
    """运行管理悬浮控件 —— 无边框 / 置顶 / 不抢焦点 / 可拖动。

    拖动: 标题栏和面板空白处都能拖 (按钮/行上的按下会被子控件吃掉, 不会误拖)。
    位置: 拖完回调 on_position_changed(x, y), 宿主写回配置。
    """

    def __init__(self, config: Mapping[str, Any], parent: Optional[QWidget] = None, *, panel_class=RunManagerPanel) -> None:
        super().__init__(parent)
        self._cfg = normalize_config(config)
        self._dragging = False
        self._drag_offset: Optional[QPoint] = None
        self._drag_filter_on = False
        self._preview = False
        self._moved = False
        self._shadow_pm = None
        self._shadow_key = None
        self._click_through = False

        self.on_toggle: Optional[Callable[[str], Any]] = None
        self.on_start_all: Optional[Callable[[], Any]] = None
        self.on_stop_all: Optional[Callable[[], Any]] = None
        self.on_close: Optional[Callable[[], Any]] = None
        self.on_activate_main: Optional[Callable[[], Any]] = None
        self.on_setup: Optional[Callable[[], Any]] = None
        self.on_position_changed: Optional[Callable[[int, int], Any]] = None

        try:
            self.setWindowFlags(
                Qt.FramelessWindowHint
                | Qt.WindowStaysOnTopHint
                | Qt.Tool
                | Qt.WindowDoesNotAcceptFocus
            )
        except Exception:
            pass
        try:
            self.setAttribute(Qt.WA_TranslucentBackground, True)
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.setAttribute(Qt.WA_DeleteOnClose, False)
        except Exception:
            pass
        self.setWindowTitle(L("rm_title"))
        self.setMouseTracking(True)

        self._margin = shadow_margin(self._cfg)
        root = QVBoxLayout(self)
        root.setContentsMargins(self._margin, self._margin, self._margin, self._margin)
        root.setSpacing(0)
        # 关键: 默认约束 (SetDefaultConstraint) 会让 layout 反过来给窗口设最小尺寸 ——
        # 折叠动画期间面板是"展开"的, 窗口就会被这个最小尺寸夹住, 动画看着像没跑。
        try:
            from PySide6.QtWidgets import QLayout
            root.setSizeConstraint(QLayout.SetNoConstraint)
        except Exception:
            pass
        self.panel = panel_class(self._cfg, self)
        self.panel.on_toggle = self._relay_toggle
        self.panel.on_start_all = self._relay_start_all
        self.panel.on_stop_all = self._relay_stop_all
        self.panel.on_close = self._relay_close
        self.panel.on_activate_main = self._relay_activate
        self.panel.on_setup = self._relay_setup
        # **必须钉在左上角**: 折叠动画期间窗口故意留着"完全展开"那么大, 不加
        # 对齐的话 layout 会把面板竖直居中 —— 面板往下飘、投影还留在顶上, 看上去
        # 就是"一大团影子罩着一块小面板"(现场截图正是这个)。
        root.addWidget(self.panel, 0, Qt.AlignTop | Qt.AlignLeft)

        self._resize_to_panel()
        x, y = resolve_position(self._cfg, self.width(), self.height(), self._margin)
        self.move(x, y)
        # 配置里本来就锁着 + 勾了"不可交互" -> 一建出来就该是穿透的
        # (不然得等第一次 apply_config 才生效, 中间这段时间面板是能被点的)
        self._apply_click_through()

    # ── 转发 ─────────────────────────────────────────────────────────
    def _relay_toggle(self, name: str) -> None:
        if callable(self.on_toggle):
            self.on_toggle(str(name))

    def _relay_start_all(self) -> None:
        if callable(self.on_start_all):
            self.on_start_all()

    def _relay_stop_all(self) -> None:
        if callable(self.on_stop_all):
            self.on_stop_all()

    def _relay_close(self) -> None:
        if callable(self.on_close):
            self.on_close()

    def _relay_activate(self) -> None:
        if callable(self.on_activate_main):
            self.on_activate_main()

    def _relay_setup(self) -> None:
        if callable(self.on_setup):
            self.on_setup()

    # ── 对外 ─────────────────────────────────────────────────────────
    def apply_config(self, config: Mapping[str, Any], keep_position: bool = True) -> None:
        old = (int(self.x()), int(self.y())) if keep_position else None
        # 下面要动两次窗口标志 (置顶 / 鼠标穿透), 而"改标志"在有些合成路径上会把
        # 窗口先藏起来。先记一下现在是不是显示着, 末尾补一次 show() 兜底。
        try:
            was_visible = bool(self.isVisible())
        except Exception:
            was_visible = False
        # 留白是跟着「阴影大小」走的: 先挪窗口左上角补偿掉差值, 面板在屏幕上才不跳
        old_margin = int(getattr(self, "_margin", SHADOW_MARGIN))
        self._cfg = normalize_config(config)
        new_margin = shadow_margin(self._cfg)
        self._margin = new_margin
        self.panel.apply_config(self._cfg)
        try:
            lay = self.layout()
            if lay is not None:
                lay.setContentsMargins(new_margin, new_margin, new_margin, new_margin)
        except Exception:
            pass
        try:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, bool(self._cfg.get("置顶显示", True)))
        except Exception:
            pass
        self._resize_to_panel()
        vw, vh = self._visible_size()
        if old is not None:
            x, y = old[0] + (old_margin - new_margin), old[1] + (old_margin - new_margin)
            x, y = clamp_point(x, y, vw, vh)
        else:
            x, y = resolve_position(self._cfg, vw, vh, new_margin)
        self.move(x, y)
        # 窗口标志要在尺寸/位置都摆好之后再动: 改标志会让窗口先隐藏, 得自己再
        # show() 回来 (见 _apply_click_through)。
        self._apply_click_through()
        try:
            if was_visible and not self.isVisible():
                self.show()
                self.raise_()
        except Exception:
            pass
        try:
            self.update()
        except Exception:
            pass

    def set_rows(self, rows: Sequence[Mapping[str, Any]]) -> None:
        before = self._visible_size()
        self.panel.set_rows(rows)
        self._resize_to_panel()
        if self._visible_size() != before:
            self._reposition_after_resize()

    def set_preview(self, on: bool, demo_rows: Optional[Sequence[Mapping[str, Any]]] = None) -> None:
        self._preview = bool(on)
        self.panel.set_preview(on, demo_rows)
        self._resize_to_panel()
        self._reposition_after_resize()

    def retranslate(self) -> None:
        """换语言: 面板文字 + 本窗口标题 (宿主换语言时会调到这里)。"""
        try:
            self.setWindowTitle(L("rm_title"))
        except Exception:
            pass
        try:
            self.panel.retranslate()
        except Exception:
            pass

    def _reposition_after_resize(self) -> None:
        """面板尺寸变了之后重新摆一次窗口。

        * 用户摆过 (**位置已保存**) -> 左上角不动, 只把它夹回可见区域
          (面板往下长, 不该自己往上/往左右跑)。
        * 还没摆过 -> 重新居一次中。首次出现要"在屏幕正中", 而"正中"是**当下
          这块面板**的正中: 面板是从上往下长的, 只按刚建出来那一小条算, 行一多
          中心就跑到屏幕下半去了 (现场看到的就是"没在中间")。
        """
        if self._dragging:
            return
        try:
            vw, vh = self._visible_size()
            if bool(self._cfg.get("位置已保存", False)):
                x, y = clamp_point(self.x(), self.y(), vw, vh)
            else:
                x, y = resolve_position(self._cfg, vw, vh, self._margin)
            self.move(x, y)
        except Exception:
            pass

    @property
    def preview(self) -> bool:
        return bool(self._preview)

    def _visible_size(self) -> Tuple[int, int]:
        """面板 + 四周投影留白 —— 也就是窗口该有多大。"""
        margin = int(getattr(self, "_margin", SHADOW_MARGIN))
        return (int(self.panel.width()) + margin * 2,
                int(self.panel.height()) + margin * 2)

    def _sync_window(self) -> None:
        """窗口尺寸 = 面板 + 四周投影留白。

        (半透明无边框窗口每改一次尺寸/区域, 系统层面就可能留下一块没被重画的
        旧内容, 所以只在"内容真的变了"时才动它 —— 见 _resize_to_panel 的守卫。)
        """
        try:
            w, h = self._visible_size()
            if (w, h) != (int(self.width()), int(self.height())):
                self.setFixedSize(int(w), int(h))
        except Exception:
            pass
        try:
            if not self.mask().isEmpty():
                self.clearMask()
        except Exception:
            pass

    def nativeEvent(self, eventType, message):
        """点在"面板之外那一圈透明区"时告诉系统: 这儿没窗口, 点到下面去。

        这是遮罩 (SetWindowRgn) 的替代品 —— 一样不吃鼠标, 但**不改窗口区域**,
        因此不会在屏幕上留下没被重画的旧内容。
        """
        try:
            if str(eventType) in ("windows_generic_MSG", "windows_dispatcher_MSG"):
                import ctypes
                from ctypes import wintypes
                msg = wintypes.MSG.from_address(int(message))
                if int(msg.message) == 0x0084:            # WM_NCHITTEST
                    x = ctypes.c_short(int(msg.lParam) & 0xFFFF).value
                    y = ctypes.c_short((int(msg.lParam) >> 16) & 0xFFFF).value
                    try:
                        dpr = float(self.devicePixelRatioF()) or 1.0
                    except Exception:
                        dpr = 1.0
                    lx = x / dpr - int(self.x())
                    ly = y / dpr - int(self.y())
                    vw, vh = self._visible_size()
                    if ly < 0 or ly > vh or lx < 0 or lx > vw:
                        return True, -1                   # HTTRANSPARENT
        except Exception:
            pass
        return super().nativeEvent(eventType, message)

    def _resize_to_panel(self) -> None:
        self._sync_window()
        self._rebuild_shadow()

    def _rebuild_shadow(self) -> None:
        """面板尺寸 / 阴影参数一变就重糊一次位图 (平时只是贴图, 不重算)。"""
        try:
            spec = self.panel.shadow_spec()
            margin = int(getattr(self, "_margin", SHADOW_MARGIN))
            key = (int(self.panel.width()), int(self.panel.height()), margin,
                   int(spec["blur"]), int(spec["radius"]), int(spec["offset_y"]),
                   str(spec["color"].name()) + str(spec["color"].alpha()))
            if key == getattr(self, "_shadow_key", None):
                return
            self._shadow_key = key
            if not spec["on"]:
                self._shadow_pm = None
            else:
                self._shadow_pm = make_shadow_pixmap(
                    int(self.panel.width()), int(self.panel.height()),
                    int(spec["radius"]), int(spec["blur"]),
                    spec["color"], int(spec["offset_y"]), margin)
            self.update()
        except Exception:
            self._shadow_pm = None

    def paintEvent(self, event) -> None:
        """贴投影。

        缓存那张位图是按"某一次的面板尺寸"糊好的。尺寸对得上就直接贴; 对不上
        (折叠动画中间那几帧) 就**三段拉伸**: 上下两条模糊带原样搬, 中间那段沿
        y 是均匀的, 取 1 像素高拉长即可 —— 结果和重新糊一遍等价, 但不用每次
        11ms 的高斯 (实测重新糊一次 11.6ms, 逐帧重糊动画自己就卡了)。
        """
        pm = getattr(self, "_shadow_pm", None)
        if pm is not None and not pm.isNull():
            p = QPainter(self)
            try:
                # **先无条件把这块刷成全透明**。面板缩小腾出来的那片区域必须真的
                # 被擦掉: 半透明窗口在部分驱动/合成路径下不会自动清, 表现就是
                # 折叠/展开完还剩一层面板残影 (现场反馈的"残留痕迹")。
                # 靠 Qt 自己清是"通常可以", 这里是"一定可以"。
                try:
                    p.setCompositionMode(QPainter.CompositionMode_Source)
                    p.fillRect(self.rect(), Qt.transparent)
                    p.setCompositionMode(QPainter.CompositionMode_SourceOver)
                except Exception:
                    try:
                        p.eraseRect(self.rect())
                    except Exception:
                        pass
                # 投影尺寸跟**面板**走: 折叠动画期间窗口故意留着大的, 投影得跟着
                # 面板一起缩, 否则会看到一大团影子罩着一块小面板。
                margin = int(getattr(self, "_margin", SHADOW_MARGIN))
                W = int(self.panel.width()) + margin * 2
                H = int(self.panel.height()) + margin * 2
                if pm.width() == W and pm.height() == H:
                    p.drawPixmap(0, 0, pm)
                else:
                    spec = self.panel.shadow_spec()
                    margin = int(getattr(self, "_margin", SHADOW_MARGIN))
                    top = int(margin + max(0, int(spec["offset_y"])) + int(spec["radius"]))
                    bot = int(margin + int(spec["radius"]))
                    top = max(1, min(pm.height() - 2, top))
                    bot = max(1, min(pm.height() - top - 1, bot))
                    mid_h = H - top - bot
                    if mid_h <= 0 or W != pm.width():
                        p.drawPixmap(QRect(0, 0, W, H), pm,
                                     QRect(0, 0, pm.width(), pm.height()))
                    else:
                        p.drawPixmap(QRect(0, 0, W, top), pm,
                                     QRect(0, 0, pm.width(), top))
                        p.drawPixmap(QRect(0, top, W, mid_h), pm,
                                     QRect(0, top, pm.width(), 1))
                        p.drawPixmap(QRect(0, H - bot, W, bot), pm,
                                     QRect(0, pm.height() - bot, pm.width(), bot))
            finally:
                p.end()
        return super().paintEvent(event)

    def is_locked(self) -> bool:
        return bool(self._cfg.get("锁定", False))

    def is_click_through(self) -> bool:
        """锁定 + 「锁定后不可交互」= 这块面板彻底不吃鼠标。"""
        return (bool(self._cfg.get("锁定", False))
                and bool(self._cfg.get("锁定后不可交互", False)))

    def _apply_click_through(self) -> None:
        """按当前锁定状态决定这块窗口吃不吃鼠标。

        「锁定后不可交互」用 Qt.WindowTransparentForInput 实现 (Windows 上是
        WS_EX_TRANSPARENT): 鼠标事件直接落到下面的窗口, 面板连行按钮都点不动 ——
        正是"摆好就不想被误点"要的效果。代价是**只能靠热键或设置窗口解锁**,
        所以它跟「锁定」是分开的两个勾。

        注意: 改窗口标志会让窗口先隐藏, 改完必须自己再 show() 一次, 否则用户
        看到的是"勾上之后面板不见了"。
        """
        want = self.is_click_through()
        if bool(want) == bool(self._click_through):
            return
        try:
            was_visible = bool(self.isVisible())
        except Exception:
            was_visible = False
        try:
            self.setWindowFlag(Qt.WindowTransparentForInput, bool(want))
        except Exception:
            return
        self._click_through = bool(want)
        if was_visible:
            try:
                self.show()
                self.raise_()
            except Exception:
                pass

    def set_locked(self, on: bool) -> None:
        """锁上就拖不动 (面板位置固定); 解锁恢复。配置由宿主写回。"""
        self._cfg["锁定"] = bool(on)
        try:
            self.panel._cfg["锁定"] = bool(on)
        except Exception:
            pass
        try:
            self.panel.lock_badge.set_on(bool(on), self.panel._colors.get("dim"))
        except Exception:
            pass
        self._apply_click_through()
        if self._dragging:
            self._dragging = False
            self._drag_offset = None
            self._drag_filter_off()
            try:
                self.unsetCursor()
            except Exception:
                pass

    def current_position(self) -> Tuple[int, int]:
        """当前窗口左上角 (设置窗口打开时拿它填/记位置)。"""
        return (int(self.x()), int(self.y()))

    def _notify_position(self) -> None:
        # 拖过一次就不再是"首次出现": 之后面板长高也不许再自动回正中。
        # (宿主会把坐标写回配置; 这里先自己记上, 免得拖完正好赶上一拍刷新。)
        try:
            self._cfg["位置已保存"] = True
        except Exception:
            pass
        if callable(self.on_position_changed):
            try:
                self.on_position_changed(int(self.x()), int(self.y()))
            except Exception:
                pass

    # ── 拖动 ─────────────────────────────────────────────────────────
    def _press_on_interactive_child(self, pos: QPoint) -> bool:
        """按下点是不是落在"自己处理点击"的子控件上?

        子控件万一没把事件吃掉 (Qt 默认 ignore 就会冒泡上来), 这里再兜一道:
        按在按钮/下拉框/输入框上, 绝不解释成"拖窗口"。
        """
        try:
            w = self.childAt(QPoint(int(pos.x()), int(pos.y())))
        except Exception:
            return False
        while w is not None and w is not self:
            if isinstance(w, (_RoundAction, _TrafficDot, _StatusDot, _TrafficLights,
                              QPushButton, QCheckBox, QComboBox, QLineEdit, QSpinBox)):
                return True
            try:
                w = w.parentWidget()
            except Exception:
                return False
        return False

    def _end_drag(self, notify: bool = True) -> None:
        """收手: 清掉拖动状态 (释放事件丢了也能靠它兜住)。"""
        if not self._dragging:
            return
        self._dragging = False
        self._drag_offset = None
        self._drag_filter_off()
        try:
            self.unsetCursor()
        except Exception:
            pass
        if notify and self._moved:
            self._moved = False
            self._notify_position()

    def _drag_filter_on_(self) -> None:
        """拖动期间盯着**整条事件流**: 释放事件落到本进程任何一个控件上都要收手。

        为什么不能只靠自己的 mouseReleaseEvent: 释放可能被别的控件吃掉 (比如那一行
        的圆钮现在会 accept), 也可能那一行正好被重建掉了 —— 事件根本送不到本窗口,
        _dragging 就永远是 True, 于是鼠标一动窗口就跟着跑 (现场那个"左键像一直按着")。
        """
        try:
            app = QApplication.instance()
            if app is not None and not self._drag_filter_on:
                app.installEventFilter(self)
                self._drag_filter_on = True
        except Exception:
            pass

    def _drag_filter_off(self) -> None:
        try:
            app = QApplication.instance()
            if app is not None and self._drag_filter_on:
                app.removeEventFilter(self)
        except Exception:
            pass
        self._drag_filter_on = False

    def eventFilter(self, obj, event) -> bool:
        if self._dragging:
            try:
                if event.type() == QEvent.MouseButtonRelease:
                    try:
                        if event.button() == Qt.LeftButton:
                            self._end_drag()
                    except Exception:
                        self._end_drag()
            except Exception:
                pass
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event) -> None:
        try:
            if (event.button() == Qt.LeftButton and not self.is_locked()
                    and not self._press_on_interactive_child(event.position().toPoint())):
                self._dragging = True
                self._drag_offset = event.globalPosition().toPoint() - self.pos()
                self.setCursor(Qt.ClosedHandCursor)
                self._drag_filter_on_()
        except Exception:
            pass
        return super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        # 自愈: 还挂着"正在拖", 但左键其实早就松了 —— 说明那一次释放没送到本窗口
        # (被别的控件吃掉 / 那一行正好被重建掉了)。不收手的话, 之后只要鼠标在面板上
        # 动一下, 窗口就一直跟着跑, 看起来就像"左键一直按着"。现场报的就是这个。
        if self._dragging and not (event.buttons() & Qt.LeftButton):
            self._end_drag()
        if self._dragging and self._drag_offset is not None:
            try:
                g = event.globalPosition().toPoint()
                x, y = clamp_point(g.x() - self._drag_offset.x(),
                                   g.y() - self._drag_offset.y(),
                                   self.width(), self.height())
                self.move(x, y)
                self._moved = True
            except Exception:
                pass
        return super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._end_drag()
        return super().mouseReleaseEvent(event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        try:
            self._resize_to_panel()
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════════════════
# 六、设置窗口
# ══════════════════════════════════════════════════════════════════════════


#: 取色窗口里的常用色 (4 × 8): 前两行中性色 (深 -> 浅), 后两行系统色。
COLOR_SWATCHES = (
    "#000000", "#1C1C1E", "#2C2C2E", "#3A3A3C", "#48484A", "#636366", "#8E8E93", "#AEAEB2",
    "#C7C7CC", "#D1D1D6", "#E5E5EA", "#F2F2F7", "#FFFFFF", "#1D1D1F", "#FBFBFD", "#7C7C80",
    "#FF453A", "#FF9F0A", "#FFD60A", "#30D158", "#40C8E0", "#0A84FF", "#5E5CE6", "#BF5AF2",
    "#FF375F", "#32D74B", "#64D2FF", "#FF6B22", "#AC8E68", "#A2845E", "#98989D", "#5AC8FA",
)


def normalize_hex(value: Any) -> str:
    """任意输入 -> 合法的 #RRGGBB; 不合法返回空串。"""
    text = str(value or "").strip()
    if text and not text.startswith("#"):
        text = "#" + text
    try:
        c = QColor(text)
        if c.isValid():
            return c.name()
    except Exception:
        pass
    return ""


_QT_TRANSLATOR = None


def _ensure_qt_translator():
    """给 Qt 自己的对话框 (QColorDialog / QMessageBox ...) 挂上中文翻译。

    软件里其它地方弹的 Qt 内置窗口一直是英文的 —— 因为没人装过 QTranslator。
    这里best-effort 装一次: PySide6 没带翻译文件就什么都不做, 不影响功能。
    """
    global _QT_TRANSLATOR
    if _QT_TRANSLATOR is not None:
        return _QT_TRANSLATOR or None
    _QT_TRANSLATOR = False
    try:
        from PySide6.QtCore import QLibraryInfo, QTranslator
        app = QApplication.instance()
        if app is None:
            return None
        lang = "zh_CN"
        try:
            from mainapp.zujian.lang_table import current_lang
            lang = str(current_lang() or "zh_CN")
        except Exception:
            pass
        path = QLibraryInfo.path(QLibraryInfo.TranslationsPath)
        for name in ("qtbase_%s" % lang, "qt_%s" % lang, "qtbase_zh_CN"):
            tr = QTranslator(app)
            try:
                if tr.load(name, path):
                    app.installTranslator(tr)
                    _QT_TRANSLATOR = tr
                    return tr
            except Exception:
                continue
    except Exception:
        pass
    return None


class _ColorDialog(QDialog):
    """自己的取色窗口。

    Qt 自带的 QColorDialog 在 Windows 上默认走**系统**取色器, 界面全是英文,
    跟软件语言对不上 (现场反馈的就是这个)。这里给一排常用色 + 十六进制输入,
    整块界面都是我们自己的字; 真要调细节再点「更多颜色…」开 Qt 那个。
    """

    def __init__(self, current: Any = "#000000", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        value = normalize_hex(current) or "#000000"
        self._value = value
        self._chosen = ""

        self.setWindowTitle(L("rm_pick_color"))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(6)
        self._swatch_buttons = {}
        for i, color in enumerate(COLOR_SWATCHES):
            btn = QPushButton()
            btn.setFixedSize(26, 26)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setToolTip(color)
            btn.clicked.connect(lambda _=False, c=color: self._set_value(c))
            grid.addWidget(btn, i // 8, i % 8)
            self._swatch_buttons[color.upper()] = btn
        root.addLayout(grid)

        hex_row = QHBoxLayout()
        hex_row.setContentsMargins(0, 0, 0, 0)
        hex_row.setSpacing(8)
        hex_row.addWidget(QLabel(L("rm_hex_label")), 0)
        self.hex_edit = QLineEdit(value)
        self.hex_edit.setMaxLength(9)
        self.hex_edit.textChanged.connect(self._on_hex_changed)
        hex_row.addWidget(self.hex_edit, 1)
        self.preview = QLabel()
        self.preview.setFixedSize(46, 26)
        hex_row.addWidget(self.preview, 0)
        root.addLayout(hex_row)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)
        self.btn_more = QPushButton(L("rm_more_colors"))
        self.btn_more.clicked.connect(self._on_more)
        btn_row.addWidget(self.btn_more, 0)
        btn_row.addStretch(1)
        self.btn_ok = QPushButton(L("rm_ok"))
        self.btn_ok.setFixedWidth(76)
        self.btn_cancel = QPushButton(L("rm_cancel"))
        self.btn_cancel.setFixedWidth(76)
        btn_row.addWidget(self.btn_ok, 0)
        btn_row.addWidget(self.btn_cancel, 0)
        root.addLayout(btn_row)
        self.setLayout(root)

        self.btn_ok.clicked.connect(self._on_ok)
        self.btn_cancel.clicked.connect(self.reject)
        self._refresh_swatches()

    # ── 内部 ─────────────────────────────────────────────────────────
    def _set_value(self, color: str) -> None:
        hex_name = normalize_hex(color)
        if not hex_name:
            return
        self._value = hex_name
        if self.hex_edit.text().upper() != hex_name.upper():
            self.hex_edit.blockSignals(True)
            self.hex_edit.setText(hex_name)
            self.hex_edit.blockSignals(False)
        self._refresh_swatches()

    def _on_hex_changed(self, text: str) -> None:
        hex_name = normalize_hex(text)
        if hex_name:
            self._value = hex_name
        self._refresh_swatches()

    def _refresh_swatches(self) -> None:
        current = str(self._value or "").upper()
        for color, btn in self._swatch_buttons.items():
            ring = "2px solid #0A84FF" if color == current else "1px solid rgba(128,128,128,120)"
            btn.setStyleSheet(
                "QPushButton { background: %s; border: %s; border-radius: 6px; }"
                "QPushButton:hover { border: 2px solid rgba(128,128,128,200); }" % (color, ring))
        ok = bool(normalize_hex(self._value))
        try:
            self.preview.setStyleSheet(
                "QLabel { background: %s; border: 1px solid rgba(128,128,128,140);"
                " border-radius: 6px; }" % (self._value if ok else "#000000"))
            self.btn_ok.setEnabled(ok)
        except Exception:
            pass

    def _on_more(self) -> None:
        _ensure_qt_translator()
        try:
            c = QColorDialog.getColor(
                QColor(self._value), self, L("rm_more_colors"),
                QColorDialog.DontUseNativeDialog)
        except Exception:
            return
        if c.isValid():
            self._set_value(c.name())

    def _on_ok(self) -> None:
        hex_name = normalize_hex(self._value)
        if not hex_name:
            return
        self._chosen = hex_name
        self.accept()

    def value(self) -> str:
        return str(self._chosen or "")


def pick_color(current: Any = "#000000", parent: Optional[QWidget] = None) -> str:
    """弹一次自己的取色窗口; 用户取消返回空串。"""
    try:
        dlg = _ColorDialog(current, parent)
    except Exception:
        return ""
    try:
        if dlg.exec() != QDialog.Accepted:
            return ""
        return dlg.value()
    except Exception:
        return ""


def _style_color_button(btn: QPushButton, color_hex: str) -> None:
    try:
        c = QColor(str(color_hex or ""))
        if not c.isValid():
            c = QColor("#000000")
        fg = "#ffffff" if c.lightness() < 140 else "#1d1d1f"
        btn.setStyleSheet(
            "QPushButton { background: %s; color: %s;"
            " border: 1px solid #9aa3b2; border-radius: 4px; padding: 2px 8px; }"
            "QPushButton:hover { border: 1px solid %s; }" % (c.name(), fg, fg)
        )
    except Exception:
        pass


def _theme_key(name: str) -> str:
    return {"跟随软件": "rm_theme_auto", "亮色": "rm_theme_light",
            "暗色": "rm_theme_dark"}.get(str(name), "rm_theme_auto")


def _scope_key(name: str) -> str:
    return {"全部脚本": "rm_scope_all", "仅活动脚本": "rm_scope_active"}.get(
        str(name), "rm_scope_all")


class RunManagerSettingsDialog(QDialog):
    """「运行管理」设置窗口 —— 布局 / 样式 / 设置 三段。

    与卡片设置窗口同一套骨架: QGroupBox 分节 + QFormLayout 排字段 + 底部
    「恢复默认 / 应用 / 关闭」; 未保存就关闭会先问一句 (dialog_behavior)。
    """

    PREVIEW_DEMO = (
        {"name": "示例 · 自动打怪", "state": "running", "active": True, "elapsed": 128.0},
        {"name": "示例 · 每日任务", "state": "armed", "active": True, "elapsed": 0.0},
        {"name": "示例 · 采集路线", "state": "idle", "active": False, "elapsed": 0.0},
    )

    def __init__(self, parent: Optional[QWidget] = None,
                 overlay: Optional[RunManagerOverlay] = None,
                 config: Optional[Mapping[str, Any]] = None,
                 on_apply: Optional[Callable[[Dict[str, Any]], Any]] = None,
                 on_preview: Optional[Callable[[Dict[str, Any]], Any]] = None) -> None:
        super().__init__(parent)
        self._overlay = overlay
        self._cfg = normalize_config(config)
        self._saved_cfg = dict(self._cfg)
        self._on_apply = on_apply
        self._on_preview = on_preview
        self._loading = False
        self._closing = False
        self._pos_x: Optional[int] = None
        self._pos_y: Optional[int] = None
        #: 这次开窗里用户**真的拖过**面板没有 —— 只有拖过才把"位置已保存"写进配置
        self._pos_dragged = False
        #: [(控件, 文案键, 种类)] —— 换语言时要重刷的文字都登记在这儿。
        #: QFormLayout 的行标签是它自己造的 QLabel、下拉框条目与 tooltip 也一样,
        #: 建完就找不回来, 所以必须在建的时候留一份引用。
        self._i18n: List[Tuple[Any, str, str]] = []

        self.setWindowTitle(L("rm_settings_title"))
        try:
            self.setWindowFlags(Qt.Dialog)
        except Exception:
            pass

        root = QVBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # 三段塞进滚动区: 三组字段摊开来接近 950px, 小屏笔记本 (768) 上会被切掉
        self.scroll = QScrollArea()
        self.scroll.setObjectName("RMSettingsScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("RMSettingsHost")
        col = QVBoxLayout(host)
        col.setContentsMargins(0, 0, 6, 0)
        col.setSpacing(10)
        col.addWidget(self._build_layout_group())
        col.addWidget(self._build_style_group())
        col.addWidget(self._build_behavior_group())
        col.addStretch(1)
        self.scroll.setWidget(host)
        root.addWidget(self.scroll, 1)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)
        # 只给**最小**宽度: 中文四个字正合适, 英文 "Restore defaults" 要 110px 上下,
        # 写死宽度会把它切掉 (换语言的当场就能看出来)。宽度随文案自己长。
        self.btn_show = self._track(QPushButton(L("rm_show_now")), "rm_show_now")
        self.btn_show.setMinimumWidth(96)
        self.btn_reset = self._track(QPushButton(L("rm_reset")), "rm_reset")
        self.btn_reset.setMinimumWidth(84)
        btn_row.addWidget(self.btn_show, 0)
        btn_row.addWidget(self.btn_reset, 0)
        btn_row.addStretch(1)
        self.btn_apply = self._track(QPushButton(L("rm_apply")), "rm_apply")
        self.btn_apply.setMinimumWidth(72)
        self.btn_close = self._track(QPushButton(L("rm_close")), "rm_close")
        self.btn_close.setMinimumWidth(72)
        btn_row.addWidget(self.btn_apply, 0)
        btn_row.addWidget(self.btn_close, 0)
        root.addLayout(btn_row)

        self.setLayout(root)

        self.btn_apply.clicked.connect(self._on_apply_clicked)
        self.btn_close.clicked.connect(self.close)
        self.btn_reset.clicked.connect(self._on_reset)
        self.btn_show.clicked.connect(self._on_show_now)

        self._load_into_widgets()
        self._apply_theme_now()

        try:
            self.setFixedWidth(560)
        except Exception:
            pass
        # 别比屏幕还高: 按可用高度封顶, 超出的部分在滚动区里滚
        try:
            scr = self.screen()
            avail = int(scr.availableGeometry().height()) - 80 if scr is not None else 0
            if avail > 320:
                self.setMaximumHeight(avail)
        except Exception:
            pass

        try:
            from mainapp.zujian.dialog_behavior import setup_dialog_behavior
            # global_save=False: 关窗时"还没应用"那个提示里点「应用」,**只**应用
            # 这里的运行管理参数。默认那条路会一路向上找到主窗口的 on_save ——
            # 那是"保存当前工作流", 没选中脚本时就弹出「请先选择脚本」, 用户看到的
            # 是"我明明点了应用, 它却让我先选脚本"。
            setup_dialog_behavior(self, self._on_apply_clicked, global_save=False)
        except Exception:
            pass

        # 打开时把真身切进"编辑中": 用户改哪个参数, 桌面上那块面板立刻变
        try:
            if self._overlay is not None:
                self._overlay.on_position_changed = self._on_overlay_moved
                self._overlay.set_preview(True, self.PREVIEW_DEMO)
                self._pos_x, self._pos_y = self._overlay.current_position()
        except Exception:
            pass

    # ── 多语言 ───────────────────────────────────────────────────────
    def _track(self, widget, key: str, kind: str = "text"):
        """登记一个"文字是查表来的"控件 (kind: text / tip), 换语言时统一重刷。"""
        try:
            self._i18n.append((widget, str(key), str(kind)))
        except Exception:
            pass
        return widget

    def _row(self, form, key: str, widget):
        """加一行「多语言标签 + 控件」, 标签登记进 _i18n。"""
        form.addRow(self._track(QLabel(L(key)), key), widget)
        return widget

    def retranslate(self) -> None:
        """换语言: 把窗口里的文字重刷一遍。

        不重建控件 (重建会把滚动位置弹回顶部、正在编辑的控件也要重新回填),
        只按登记表逐个 setText —— 打开着的设置窗口当场就换成新语言。
        """
        try:
            self.setWindowTitle(L("rm_settings_title"))
        except Exception:
            pass
        for widget, key, kind in list(self._i18n):
            try:
                if kind == "tip":
                    widget.setToolTip(L(key))
                else:
                    widget.setText(L(key))
            except Exception:
                continue
        # 下拉框的条目也是查表来的: 按 data 记住选中项, 整条重铺一遍
        for combo, names, key_fn in ((getattr(self, "theme_combo", None), THEMES, _theme_key),
                                     (getattr(self, "scope_combo", None), SCOPES, _scope_key)):
            if combo is None:
                continue
            try:
                cur = combo.currentData()
                combo.blockSignals(True)        # 别把重铺当成用户改了参数
                combo.clear()
                for name in names:
                    combo.addItem(L(key_fn(name)), name)
                combo.setCurrentIndex(max(0, combo.findData(cur)))
            except Exception:
                pass
            finally:
                try:
                    combo.blockSignals(False)
                except Exception:
                    pass

    # ── 三段界面 ─────────────────────────────────────────────────────
    def _build_layout_group(self) -> QGroupBox:
        group = self._track(QGroupBox(L("rm_group_layout")), "rm_group_layout")
        form = QFormLayout()
        form.setContentsMargins(8, 8, 8, 8)
        form.setSpacing(8)

        # 「显示位置」整行已删 (现场要求: 那行长说明文字不要显示)。
        # 位置本身照旧 —— 面板拖到哪儿就记哪儿, 从没拖过就摆屏幕正中;
        # 拖动是直接拖面板, 本来也不需要一行字来解释。
        # 文案键 rm_position / rm_position_tip 仍留在语言表里 (老配置/老版本
        # 回滚时不会缺键), 只是界面上不再用它。

        self.width_spin = QSpinBox()
        self.width_spin.setRange(200, 720)
        self.width_spin.setSuffix(" px")
        self.width_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_width", self.width_spin)

        self.max_h_spin = QSpinBox()
        self.max_h_spin.setRange(140, 1600)
        self.max_h_spin.setSuffix(" px")
        self.max_h_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_max_height", self.max_h_spin)

        self.radius_spin = QSpinBox()
        self.radius_spin.setRange(0, 30)
        self.radius_spin.setSuffix(" px")
        self.radius_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_radius", self.radius_spin)

        self.row_h_spin = QSpinBox()
        self.row_h_spin.setRange(24, 64)
        self.row_h_spin.setSuffix(" px")
        self.row_h_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_row_height", self.row_h_spin)

        group.setLayout(form)
        return group

    def _build_style_group(self) -> QGroupBox:
        group = self._track(QGroupBox(L("rm_group_style")), "rm_group_style")
        form = QFormLayout()
        form.setContentsMargins(8, 8, 8, 8)
        form.setSpacing(8)

        self.theme_combo = _ArrowComboBox()
        for name in THEMES:
            self.theme_combo.addItem(L(_theme_key(name)), name)
        self.theme_combo.currentIndexChanged.connect(self._on_any_changed)
        self._row(form, "rm_theme", self.theme_combo)

        self.bg_btn = self._make_color_button("#1C1C1E")
        self.bg_btn.clicked.connect(lambda: self._pick_color("bg"))
        self._row(form, "rm_bg_color", self.bg_btn)

        self.fg_btn = self._make_color_button("#FFFFFF")
        self.fg_btn.clicked.connect(lambda: self._pick_color("fg"))
        self._row(form, "rm_text_color", self.fg_btn)

        self.accent_btn = self._make_color_button("#0A84FF")
        self.accent_btn.clicked.connect(lambda: self._pick_color("accent"))
        self._row(form, "rm_accent_color", self.accent_btn)

        # 「全部运行 / 全部停止」那条的底色 (面板上的分段控件)
        self.seg_bg_btn = self._make_color_button("#787880")
        self.seg_bg_btn.setToolTip(L("rm_seg_bg_tip"))
        self._track(self.seg_bg_btn, "rm_seg_bg_tip", "tip")
        self.seg_bg_btn.clicked.connect(lambda: self._pick_color("seg"))
        self._row(form, "rm_seg_bg", self.seg_bg_btn)

        # 鼠标移上去 / 按下去时那半块高亮的颜色
        self.seg_hover_btn = self._make_color_button("#FFFFFF")
        self.seg_hover_btn.setToolTip(L("rm_seg_hover_tip"))
        self._track(self.seg_hover_btn, "rm_seg_hover_tip", "tip")
        self.seg_hover_btn.clicked.connect(lambda: self._pick_color("seghover"))
        self._row(form, "rm_seg_hover", self.seg_hover_btn)

        self.alpha_spin = QSpinBox()
        self.alpha_spin.setRange(20, 100)
        self.alpha_spin.setSuffix(" %")
        self.alpha_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_opacity", self.alpha_spin)

        self.font_spin = QSpinBox()
        self.font_spin.setRange(9, 22)
        self.font_spin.setSuffix(" px")
        self.font_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_font_size", self.font_spin)

        # 内描边: 一行管开关 + 粗细, 一行管颜色 (与「投影」那行的排版一致)。
        # 关掉时粗细那一栏留着不动 —— 下次勾上还是上次的数值, 不用重调。
        stroke_row = QHBoxLayout()
        stroke_row.setContentsMargins(0, 0, 0, 0)
        stroke_row.setSpacing(6)
        self.chk_stroke = QCheckBox(L("rm_stroke"))
        self.chk_stroke.setToolTip(L("rm_stroke_tip"))
        self._track(self.chk_stroke, "rm_stroke")
        self._track(self.chk_stroke, "rm_stroke_tip", "tip")
        self.chk_stroke.toggled.connect(self._on_any_changed)
        self.stroke_spin = QSpinBox()
        self.stroke_spin.setRange(1, 8)
        self.stroke_spin.setSuffix(" px")
        self.stroke_spin.setToolTip(L("rm_stroke_tip"))
        self._track(self.stroke_spin, "rm_stroke_tip", "tip")
        self.stroke_spin.valueChanged.connect(self._on_any_changed)
        stroke_row.addWidget(self.chk_stroke, 0)
        stroke_row.addWidget(self.stroke_spin, 1)
        self._row(form, "rm_stroke_width", stroke_row)

        self.stroke_btn = self._make_color_button("#FFFFFF")
        self.stroke_btn.clicked.connect(lambda: self._pick_color("stroke"))
        self._row(form, "rm_stroke_color", self.stroke_btn)

        shadow_row = QHBoxLayout()
        shadow_row.setContentsMargins(0, 0, 0, 0)
        shadow_row.setSpacing(6)
        self.shadow_spin = QSpinBox()
        self.shadow_spin.setRange(0, 60)
        self.shadow_spin.setSuffix(" px")
        self.shadow_spin.setToolTip(L("rm_shadow_tip"))
        self._track(self.shadow_spin, "rm_shadow_tip", "tip")
        self.shadow_spin.valueChanged.connect(self._on_any_changed)
        self.chk_shadow = QCheckBox(L("rm_show_shadow"))
        self._track(self.chk_shadow, "rm_show_shadow")
        self.chk_shadow.toggled.connect(self._on_any_changed)
        shadow_row.addWidget(self.chk_shadow, 0)
        shadow_row.addWidget(self.shadow_spin, 1)
        self._row(form, "rm_shadow", shadow_row)

        checks = QWidget()
        grid = QGridLayout(checks)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.chk_lights = self._track(QCheckBox(L("rm_show_lights")), "rm_show_lights")
        self.chk_dot = self._track(QCheckBox(L("rm_show_dot")), "rm_show_dot")
        self.chk_state = self._track(QCheckBox(L("rm_show_state")), "rm_show_state")
        self.chk_time = self._track(QCheckBox(L("rm_show_time")), "rm_show_time")
        self.chk_global = self._track(QCheckBox(L("rm_show_global")), "rm_show_global")
        for i, chk in enumerate((self.chk_lights, self.chk_dot, self.chk_state,
                                 self.chk_time, self.chk_global)):
            chk.toggled.connect(self._on_any_changed)
            grid.addWidget(chk, i // 2, i % 2)
        self._row(form, "rm_show_parts", checks)

        group.setLayout(form)
        return group

    def _build_behavior_group(self) -> QGroupBox:
        group = self._track(QGroupBox(L("rm_group_behavior")), "rm_group_behavior")
        form = QFormLayout()
        form.setContentsMargins(8, 8, 8, 8)
        form.setSpacing(8)

        self.scope_combo = _ArrowComboBox()
        for name in SCOPES:
            self.scope_combo.addItem(L(_scope_key(name)), name)
        self.scope_combo.currentIndexChanged.connect(self._on_any_changed)
        self._row(form, "rm_scope", self.scope_combo)

        self.refresh_spin = QSpinBox()
        # 下限 1ms 是给"排查刷新率"用的 (见 rm_refresh_tip): 正常用 16~1000ms。
        self.refresh_spin.setRange(1, 10000)
        self.refresh_spin.setSingleStep(50)
        self.refresh_spin.setSuffix(" ms")
        self.refresh_spin.setToolTip(L("rm_refresh_tip"))
        self._track(self.refresh_spin, "rm_refresh_tip", "tip")
        self.refresh_spin.valueChanged.connect(self._on_any_changed)
        self._row(form, "rm_refresh", self.refresh_spin)

        checks = QWidget()
        box = QVBoxLayout(checks)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)
        self.chk_visible = self._track(QCheckBox(L("rm_show_widget")), "rm_show_widget")
        self.chk_on_start = self._track(QCheckBox(L("rm_show_on_start")), "rm_show_on_start")
        self.chk_auto_popup = self._track(QCheckBox(L("rm_auto_popup")), "rm_auto_popup")
        self.chk_top = self._track(QCheckBox(L("rm_always_on_top")), "rm_always_on_top")
        self.chk_locked = self._track(QCheckBox(L("rm_locked")), "rm_locked")
        # 「锁定」的加强版: 锁定只是拖不动, 这个连点都点不进去 (鼠标穿透)。
        self.chk_locked_no_input = self._track(
            QCheckBox(L("rm_locked_no_input")), "rm_locked_no_input")
        self.chk_locked_no_input.setToolTip(L("rm_locked_no_input_tip"))
        self._track(self.chk_locked_no_input, "rm_locked_no_input_tip", "tip")
        for chk in (self.chk_visible, self.chk_on_start, self.chk_auto_popup,
                    self.chk_top, self.chk_locked, self.chk_locked_no_input):
            chk.toggled.connect(self._on_any_changed)
            box.addWidget(chk)
        form.addRow("", checks)

        group.setLayout(form)
        return group

    # ── 颜色按钮 ─────────────────────────────────────────────────────
    def _make_color_button(self, initial: str) -> QPushButton:
        btn = QPushButton(str(initial))
        btn.setFixedWidth(120)
        btn.setCursor(Qt.PointingHandCursor)
        _style_color_button(btn, initial)
        return btn

    def _pick_color(self, which: str) -> None:
        current = {"bg": self._cfg["背景色"], "fg": self._cfg["文字色"],
                   "accent": self._cfg["强调色"],
                   "stroke": self._cfg["描边颜色"],
                   "seg": self._cfg["总控背景色"],
                   "seghover": self._cfg["总控悬停色"]}.get(which, "#000000")
        name = pick_color(current, self)
        if not name:
            return
        if which == "bg":
            self._cfg["背景色"] = name
            _style_color_button(self.bg_btn, name)
            self.bg_btn.setText(name)
        elif which == "fg":
            self._cfg["文字色"] = name
            _style_color_button(self.fg_btn, name)
            self.fg_btn.setText(name)
        elif which == "stroke":
            self._cfg["描边颜色"] = name
            _style_color_button(self.stroke_btn, name)
            self.stroke_btn.setText(name)
        elif which == "seg":
            self._cfg["总控背景色"] = name
            _style_color_button(self.seg_bg_btn, name)
            self.seg_bg_btn.setText(name)
        elif which == "seghover":
            self._cfg["总控悬停色"] = name
            _style_color_button(self.seg_hover_btn, name)
            self.seg_hover_btn.setText(name)
        else:
            self._cfg["强调色"] = name
            _style_color_button(self.accent_btn, name)
            self.accent_btn.setText(name)
        self._on_any_changed()

    # ── 读写 ─────────────────────────────────────────────────────────
    def _load_into_widgets(self) -> None:
        self._loading = True
        try:
            cfg = self._cfg
            self.width_spin.setValue(int(cfg["宽度"]))
            self.max_h_spin.setValue(int(cfg["最大高度"]))
            self.radius_spin.setValue(int(cfg["圆角"]))
            self.row_h_spin.setValue(int(cfg["行高"]))
            idx = self.theme_combo.findData(cfg["主题"])
            self.theme_combo.setCurrentIndex(max(0, idx))
            self.alpha_spin.setValue(int(cfg["不透明度"]))
            self.font_spin.setValue(int(cfg["字体大小"]))
            for btn, color in ((self.bg_btn, cfg["背景色"]),
                               (self.fg_btn, cfg["文字色"]),
                               (self.accent_btn, cfg["强调色"]),
                               (self.stroke_btn, cfg["描边颜色"]),
                               (self.seg_bg_btn, cfg["总控背景色"]),
                               (self.seg_hover_btn, cfg["总控悬停色"])):
                _style_color_button(btn, color)
                btn.setText(color)
            self.chk_lights.setChecked(bool(cfg["红绿灯"]))
            self.chk_dot.setChecked(bool(cfg["状态点"]))
            self.chk_state.setChecked(bool(cfg["状态文字"]))
            self.chk_time.setChecked(bool(cfg["运行耗时"]))
            self.chk_global.setChecked(bool(cfg["总控按钮"]))
            self.chk_shadow.setChecked(bool(cfg["投影"]))
            self.shadow_spin.setValue(int(cfg["阴影大小"]))
            self.chk_stroke.setChecked(bool(cfg["内描边"]))
            self.stroke_spin.setValue(int(cfg["描边粗细"]))
            idx = self.scope_combo.findData(cfg["显示范围"])
            self.scope_combo.setCurrentIndex(max(0, idx))
            self.refresh_spin.setValue(int(cfg["刷新间隔"]))
            self.chk_visible.setChecked(bool(cfg["显示控件"]))
            self.chk_on_start.setChecked(bool(cfg["启动时显示"]))
            self.chk_auto_popup.setChecked(bool(cfg["自动弹出"]))
            self.chk_top.setChecked(bool(cfg["置顶显示"]))
            self.chk_locked.setChecked(bool(cfg["锁定"]))
            self.chk_locked_no_input.setChecked(bool(cfg["锁定后不可交互"]))
        finally:
            self._loading = False

    def _collect(self) -> Dict[str, Any]:
        cfg = dict(self._cfg)
        # 位置: 只有**这次真的拖动过**才写回坐标并记成"已保存"。
        # 没拖过就不动它 —— 首次使用时面板是临时摆在屏幕正中的, 那个坐标不该
        # 被当成"用户摆好的位置"钉下来 (否则改一次字号, 位置就永久定死在正中)。
        if self._pos_dragged and self._pos_x is not None and self._pos_y is not None:
            cfg["位置X"] = int(self._pos_x)
            cfg["位置Y"] = int(self._pos_y)
            cfg["位置已保存"] = True
        cfg["宽度"] = int(self.width_spin.value())
        cfg["最大高度"] = int(self.max_h_spin.value())
        cfg["圆角"] = int(self.radius_spin.value())
        cfg["行高"] = int(self.row_h_spin.value())
        try:
            cfg["主题"] = str(self.theme_combo.currentData() or "跟随软件")
        except Exception:
            pass
        cfg["不透明度"] = int(self.alpha_spin.value())
        cfg["字体大小"] = int(self.font_spin.value())
        cfg["红绿灯"] = bool(self.chk_lights.isChecked())
        cfg["状态点"] = bool(self.chk_dot.isChecked())
        cfg["状态文字"] = bool(self.chk_state.isChecked())
        cfg["运行耗时"] = bool(self.chk_time.isChecked())
        cfg["总控按钮"] = bool(self.chk_global.isChecked())
        cfg["投影"] = bool(self.chk_shadow.isChecked())
        cfg["阴影大小"] = int(self.shadow_spin.value())
        cfg["内描边"] = bool(self.chk_stroke.isChecked())
        cfg["描边粗细"] = int(self.stroke_spin.value())
        try:
            cfg["显示范围"] = str(self.scope_combo.currentData() or "全部脚本")
        except Exception:
            pass
        cfg["刷新间隔"] = int(self.refresh_spin.value())
        cfg["显示控件"] = bool(self.chk_visible.isChecked())
        cfg["启动时显示"] = bool(self.chk_on_start.isChecked())
        cfg["自动弹出"] = bool(self.chk_auto_popup.isChecked())
        cfg["置顶显示"] = bool(self.chk_top.isChecked())
        cfg["锁定"] = bool(self.chk_locked.isChecked())
        cfg["锁定后不可交互"] = bool(self.chk_locked_no_input.isChecked())
        return normalize_config(cfg)

    # ── 改动 ─────────────────────────────────────────────────────────
    def _on_any_changed(self, *_args) -> None:
        if self._loading or self._closing:
            return
        self._push_preview()
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _on_overlay_moved(self, x: int, y: int) -> None:
        """用户在预览里把面板拖到了别处 —— 这就是"记住我的位置"的来源。"""
        self._pos_x = int(x)
        self._pos_y = int(y)
        self._pos_dragged = True
        try:
            from mainapp.zujian.dialog_behavior import mark_dirty
            mark_dirty(self)
        except Exception:
            pass

    def _push_preview(self) -> None:
        cfg = self._collect()
        self._cfg = cfg
        if self._overlay is not None:
            try:
                self._overlay.apply_config(cfg, keep_position=True)
            except Exception:
                pass
        if callable(self._on_preview):
            try:
                self._on_preview(dict(cfg))
            except Exception:
                pass

    # ── 应用 / 重置 / 关闭 ───────────────────────────────────────────
    def _on_apply_clicked(self) -> bool:
        cfg = self._collect()
        if callable(self._on_apply):
            try:
                if self._on_apply(dict(cfg)) is False:
                    return False
            except Exception:
                return False
        self._saved_cfg = dict(cfg)
        self._cfg = dict(cfg)
        try:
            from mainapp.zujian.dialog_behavior import mark_clean
            mark_clean(self)
        except Exception:
            pass
        return True

    def _on_show_now(self) -> None:
        """「立即显示控件」—— 把配置先落盘并显示出来 (等价于点应用后不再编辑)。"""
        cfg = self._collect()
        cfg["显示控件"] = True
        self.chk_visible.setChecked(True)
        if callable(self._on_apply):
            try:
                self._on_apply(dict(normalize_config(cfg)))
            except Exception:
                pass
        self._saved_cfg = dict(normalize_config(cfg))
        self._cfg = dict(self._saved_cfg)
        try:
            from mainapp.zujian.dialog_behavior import mark_clean
            mark_clean(self)
        except Exception:
            pass

    def _on_reset(self) -> None:
        # 位置不在"恢复默认"的范围里: 它是用户拖出来的, 不是一项样式参数。
        keep_x, keep_y = self._pos_x, self._pos_y
        keep_dragged = self._pos_dragged
        self._cfg = dict(DEFAULT_CONFIG)
        self._load_into_widgets()
        self._pos_x, self._pos_y = keep_x, keep_y
        self._pos_dragged = keep_dragged
        self._on_any_changed()

    def restore_preview(self) -> None:
        """关闭设置窗口: 真身退出编辑态, 并按**已保存**的配置回正。"""
        self._closing = True
        try:
            if self._overlay is not None:
                self._overlay.on_position_changed = None
                self._overlay.set_preview(False)
                try:
                    self._overlay.apply_config(self._saved_cfg, keep_position=True)
                except Exception:
                    pass
        finally:
            self._closing = False

    def closeEvent(self, event) -> None:
        self.restore_preview()
        return super().closeEvent(event)

    def keyPressEvent(self, event) -> None:
        try:
            if event.key() == Qt.Key_Escape:
                self.close()
                return
        except Exception:
            pass
        return super().keyPressEvent(event)

    # ── 主题 ─────────────────────────────────────────────────────────
    def _apply_theme_now(self) -> None:
        dark = app_is_dark()
        if dark:
            text, field_bg, border, hover, focus = (
                "#dddddd", "#2a2a2a", "#6a6a6a", "#5a4d3d", "#ffb450")
            arrow = QColor(221, 221, 221)
        else:
            text, field_bg, border, hover, focus = (
                "#232629", "#ffffff", "#bfc5ce", "#eaf3ff", "#60a5fa")
            arrow = QColor(0x89, 0x89, 0x8A)
        ss = (
            "QGroupBox { border: 1px solid %(border)s; border-radius: 5px; margin-top: 10px; }"
            "QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left;"
            " left: 8px; padding: 0 5px; color: %(text)s; }"
            "QLabel, QCheckBox { color: %(text)s; background: transparent; }"
            "QComboBox, QSpinBox, QLineEdit {"
            " background: %(field_bg)s; color: %(text)s;"
            " border: 1px solid %(border)s; border-radius: 3px;"
            " padding: 2px 8px; min-height: 22px; }"
            "QComboBox:hover, QSpinBox:hover { border: 1px solid %(focus)s; }"
            "QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right;"
            " width: 22px; border-left: 1px solid %(border)s; background: transparent; }"
            "QComboBox::down-arrow { image: none; }"
            "QComboBox QAbstractItemView { background: %(field_bg)s; color: %(text)s;"
            " border: 1px solid %(border)s; outline: 0; }"
            "QComboBox QAbstractItemView::item { padding: 4px 10px; }"
            "QComboBox QAbstractItemView::item:hover { background: %(hover)s; }"
            "QComboBox QAbstractItemView::item:selected { background: %(hover)s; }"
            "QScrollArea#RMSettingsScroll, QWidget#RMSettingsHost { background: transparent;"
            " border: none; }"
            % {"text": text, "field_bg": field_bg, "border": border, "hover": hover, "focus": focus}
        )
        try:
            self.setStyleSheet(ss)
        except Exception:
            pass
        try:
            for cb in self.findChildren(_ArrowComboBox):
                cb.set_arrow_color(arrow)
        except Exception:
            pass

    def showEvent(self, event) -> None:
        try:
            self._apply_theme_now()
        except Exception:
            pass
        return super().showEvent(event)


# ══════════════════════════════════════════════════════════════════════════
# 七、对外入口 (给 ui.py 用)
# ══════════════════════════════════════════════════════════════════════════


def build_demo_rows() -> List[Dict[str, Any]]:
    """设置窗口里那块预览用的演示数据 (真脚本一个都没有时也不至于空着)。"""
    return [dict(x) for x in RunManagerSettingsDialog.PREVIEW_DEMO]


def open_settings(host: Optional[QWidget] = None,
                  overlay: Optional[RunManagerOverlay] = None,
                  config: Optional[Mapping[str, Any]] = None,
                  on_apply: Optional[Callable[[Dict[str, Any]], Any]] = None,
                  on_preview: Optional[Callable[[Dict[str, Any]], Any]] = None
                  ) -> RunManagerSettingsDialog:
    """打开设置窗口 (位置默认贴主窗口右上角, 与卡片设置窗口一致)。"""
    dlg = RunManagerSettingsDialog(parent=host, overlay=overlay,
                                   config=config, on_apply=on_apply,
                                   on_preview=on_preview)
    try:
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    except Exception:
        pass
    try:
        from mainapp.zujian.dialog_behavior import position_editor_inside_view
        view = getattr(host, "view", None)
        if view is not None:
            position_editor_inside_view(view, dlg)
    except Exception:
        pass
    dlg.show()
    try:
        dlg.raise_()
    except Exception:
        pass
    return dlg
