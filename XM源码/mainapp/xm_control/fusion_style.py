"""Shared native controls, metrics and line icons for XM's light workspace."""
from functools import lru_cache

from PySide6.QtCore import Qt, QSize, QRectF
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QGraphicsDropShadowEffect
from .fusion_motion import Button

INK = "#191d29"
MUTED = "#5b6478"
ACCENT = "#4e5eff"
TINT = "#e5e8ff"
PAPER = "#f5f6fa"
BORDER = "#dfe3ec"
GREEN = "#189558"
RADIUS = 16
HEADER = 52


def score_text(score):
    # A displayed 100% must mean the underlying pixels actually matched.
    return "<100%" if .9995<=score<1 else f"{score:.1%}"


def font(px=18, bold=False):
    value = QFont()
    value.setFamilies(["Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI"])
    value.setPixelSize(round(px))
    value.setBold(bold)
    return value


def shadow(widget, blur=16, dy=3):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setColor(QColor(25, 40, 84, 23))
    effect.setOffset(0, dy)
    effect.setBlurRadius(blur)
    widget.setGraphicsEffect(effect)
    return effect


def binding(window):
    value = getattr(window, "_binding_status_txt", "")
    if not value or "未绑定" in value or "未选择" in value:
        return ""
    pattern = window._ui_text("status_window_bound_count")
    prefix, sep, suffix = pattern.partition("{count}")
    number = value.removeprefix(prefix).removesuffix(suffix).strip()
    return f"{number} 个窗口" if sep and number.isdecimal() and int(number) > 0 else ""


def mcp_text(controls):
    if not controls or not controls.listener.server.isListening():
        return "MCP 未连接"
    if not controls.enabled.isChecked():
        return "MCP 已暂停"
    if controls.external.isChecked():
        return "MCP 可运行"
    if controls.visual.isChecked():
        return "MCP 可观察"
    return "MCP 已连接" if controls.listener.clients else "MCP 已就绪"


# Paths use a 24-unit coordinate system. Keep outlines uniform at all DPIs.
_PATH = {
    "calendar":"M5 4h14q2 0 2 2v13q0 2-2 2H5q-2 0-2-2V6q0-2 2-2M3 10h18M8 2v5m8-5v5m-8 8h1m4 0h1",
    "bag":"M4 8h16l2 11q0 2-2 2H4q-2 0-2-2ZM8 8V5q0-3 4-3t4 3v3M3 13h18m-14-1v3m10-3v3",
    "home":"M3 11l9-8 9 8v10h-6v-7H9v7H3Z",
    "box-rect":"M4 4H20V20H4ZM3 3H5V5H3ZM19 3H21V5H19ZM3 19H5V21H3ZM19 19H21V21H19Z",
    "road":"M3 18a3 3 0 116 0 3 3 0 01-6 0M15 6a3 3 0 116 0 3 3 0 01-6 0M8 16l8-8",
    "eraser":"M3 14L14 3q1-1 2 0l5 5q1 1 0 2L11 20H7l-4-4q-1-1 0-2M8 9l8 8m-6 3h11",
    "pen":"M3 21l4-12 11-6 3 3-6 11zM3 21l8-8m0-2a1.5 1.5 0 103 0 1.5 1.5 0 00-3 0",
    "wall":"M4 3h16q1 0 1 2v14q0 2-1 2H4q-1 0-1-2V5q0-2 1-2M3 10l7-7m-7 14L17 3M7 21L21 7M14 21l7-7",
    "map-pin":"M20 10q0 5-8 12Q4 15 4 10a8 8 0 1116 0M9 10a3 3 0 116 0 3 3 0 01-6 0",
    "headphones":"M3 17v-6a9 9 0 0118 0v6M3 13h4v8H5a2 2 0 01-2-2zM21 13h-4v8h2a2 2 0 002-2z",
    "captions":"M3 4h18v16H3ZM7 9h3m3 0h4M7 14h7m3 0h.1",
    "grip":"M9 5h.1M15 5h.1M9 12h.1M15 12h.1M9 19h.1M15 19h.1",
    "step-in":"M5 2h6q1 0 1 2v12m-5-5 5 5 5-5M3 18v3h18v-3",
    "step-out":"M12 16V3M7 8l5-5 5 5M3 18v3h18v-3",
    "step-over":"M2 19v-5q0-6 6-6h13m-5-5 5 5-5 5",
    "terminal":"M3 5l7 7-7 7m10 0h8",
    "braces":"M9 3H7q-2 0-2 3v3q0 3-3 3 3 0 3 3v3q0 3 2 3h2M15 3h2q2 0 2 3v3q0 3 3 3-3 0-3 3v3q0 3-2 3h-2",
    "ocr":"M3 8V3h5m8 0h5v5M3 16v5h5m8 0h5v-5M7 9h10m-5 0v7",
    "back":"M21 12H3M11 4L3 12L11 20",
    "forward":"M3 12H21M13 4L21 12L13 20",
    "left":"M15 5L8 12L15 19",
    "more":"M4 11a1 1 0 1 0 .1 0M12 11a1 1 0 1 0 .1 0M20 11a1 1 0 1 0 .1 0",
    "star":"M12 2L15 8L22 9L17 14L18 21L12 18L6 21L7 14L2 9L9 8Z",
    "copy":"M8 7H21V21H8ZM16 7V3H3V17H8",
    "edit":"M4 16L17 3Q18 2 19 3L21 5Q22 6 21 7L8 20L3 21ZM15 5L19 9",
    "folder":"M2 6Q2 4 4 4H10L13 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18ZM2 10H22",
    "file":"M5 2H14L20 8V22H5ZM14 2V8H20",
    "trash":"M3 6H21M9 6V3H15V6M5 6L6 21H18L19 6M10 10V17M14 10V17",
    "check":"M4 12L9 17L20 6",
    "refresh":"M21 11A9 9 0 1 0 19 18M21 4V11H14",
    "pin":"M9 2H15L16 11L20 14H4L8 11ZM12 14V22",
    "locate":"M20 10C20 16 12 22 12 22S4 16 4 10A8 8 0 1 1 20 10ZM15 10a3 3 0 1 1-6 0a3 3 0 1 1 6 0Z",
    "map":"M2 6L9 3L15 6L22 3V18L15 21L9 18L2 21ZM9 3V18M15 6V21",
    "download":"M12 2V15M6 10L12 16L18 10M3 15V21H21V15",
    "upload":"M12 16V3M6 9L12 3L18 9M3 15V21H21V15",
    "volume":"M2 8H6L12 3V21L6 16H2ZM16 8Q20 12 16 16M19 5Q26 12 19 19",
    "eye":"M2 12Q12 -3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0a3 3 0 1 1 6 0Z",
    "filter":"M2 4H22L14 13V19L10 21V13Z",
    "panel-right":"M4 4h16q1 0 1 1v14q0 1-1 1H4q-1 0-1-1V5q0-1 1-1M14 4v16",
    "pipette":"M15 4l4 4M5 19l-2 2 1-4L15 6l3 3L7 20ZM17 6l3-3 1 1-3 3M12 5l7 7",
    "list":"M8 5H22M8 12H22M8 19H22M2 5H4M2 12H4M2 19H4",
    "lock":"M5 10H19V21H5ZM8 10V6A4 4 0 1 1 16 6V10M12 14V17",
    "help":"M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12ZM9 9C9 4 17 5 15 10Q12 12 12 14M12 17V17.2",
    "flag":"M5 22V3Q9 1 13 3T21 3V14Q17 16 13 14T5 14",
    "code":"M8 6L2 12L8 18M16 6L22 12L16 18M14 2L10 22",
    "circle":"M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12Z",
    "device":"M5 5H19V19H5ZM9 9H15V15H9ZM9 2V5M15 2V5M9 19V22M15 19V22M2 9H5M2 15H5M19 9H22M19 15H22",
    "chart":"M4 20V13H7V20ZM11 20V4H14V20ZM18 20V9H21V20Z",
    "table":"M2 4H22V20H2ZM2 9H22M9 9V20M2 15H22",
    "info":"M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12ZM12 11V17M12 7V7.3",
    "camera":"M2 7H7L9 4H15L17 7H22V20H2ZM16 13a4 4 0 1 1-8 0a4 4 0 1 1 8 0Z",
    "grid-2x2":"M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z",
    "scan":"M8 3H5Q3 3 3 5V8M16 3H19Q21 3 21 5V8M3 16V19Q3 21 5 21H8M16 21H19Q21 21 21 19V16",
    "mouse":"M20 9V15A8 8 0 0 1 4 15V9A8 8 0 0 1 20 9ZM12 1V11H20",
    "box":"M2 6.5L12 1L22 6.5V17.5L12 23L2 17.5ZM2 6.5L12 12L22 6.5M12 12V23",
    "app-window":"M4 3H20Q22 3 22 5V19Q22 21 20 21H4Q2 21 2 19V5Q2 3 4 3ZM2 8H22M6 5.5h.1M9 5.5h.1",
    "monitor-play":"M4 3H20Q22 3 22 5V17Q22 19 20 19H4Q2 19 2 17V5Q2 3 4 3ZM9 22H15M10 7L16 11L10 15Z",
    "history":"M3 4V10H9M3 10A9 9 0 1 1 4 17M12 7V12L16 14",
    "clock":"M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12ZM12 6V12L17 15",
    "settings":"M10 2H14L15 5L17 6L20 5L22 9L20 11V13L22 15L20 19L17 18L15 19L14 22H10L9 19L7 18L4 19L2 15L4 13V11L2 9L4 5L7 6L9 5ZM15.4 12a3.4 3.4 0 1 1-6.8 0a3.4 3.4 0 1 1 6.8 0Z",
    "panel-left-close":"M4 4V20M18 5L11 12L18 19",
    "panel-left-open":"M4 4V20M11 5L18 12L11 19",
    "search":"M17 10a7 7 0 1 1-14 0a7 7 0 1 1 14 0M15 15L22 22",
    "arrow-up-right":"M5 19L19 5M7 5H19V17",
    "bug":"M6 12A6 6 0 0 1 18 12V16A6 6 0 0 1 6 16ZM8 7L6 3M16 7L18 3M12 11V21M6 11L2 9M6 15H2M6 18L3 21M18 11L22 9M18 15H22M18 18L21 21",
    "chart-no-axes-combined":"M2 20L10 12L14 16L22 7M16 7H22V13M4 11V8M9 7V4M14 9V6",
    "triangle-alert":"M10.3 4Q12 1 13.7 4L22 18Q23.5 21 20 21H4Q.5 21 2 18ZM12 9V14M12 17V17.3",
    "mic":"M8 5A4 4 0 0 1 16 5V11A4 4 0 1 1 8 11ZM4 11A8 8 0 1 0 20 11M12 19V23",
    "zap":"M14 2L3 14H11L10 22L21 10H13Z",
    "shield-check":"M12 2L21 6V11Q21 19 12 22Q3 19 3 11V6ZM8 12L11 15L16 9",
    "chevrons-left":"M12 6L6 12L12 18M19 6L13 12L19 18",
    "chevrons-right":"M5 6L11 12L5 18M12 6L18 12L12 18",
    "up":"M5 15L12 8L19 15",
    "chevron-down":"M5 9L12 16L19 9",
    "chevron-right":"M9 5L16 12L9 19",
    "fast-forward":"M2 5L12 12L2 19ZM12 5L22 12L12 19Z",
    "image":"M5 3H19Q21 3 21 5V19Q21 21 19 21H5Q3 21 3 19V5Q3 3 5 3ZM3 16L8 11L12 15L16 12L21 17M15 7a1.5 1.5 0 1 1 0 .1",
    "crosshair":"M20 12A8 8 0 1 1 4 12A8 8 0 1 1 20 12ZM1 12H6M18 12H23M12 1V6M12 18V23",
    "skip-back":"M5 4V20M20 4L8 12L20 20Z",
    "skip-forward":"M19 4V20M4 4L16 12L4 20Z",
    "play":"M6 4L20 12L6 20Z",
    "pause":"M7 5H9V19H7ZM15 5H17V19H15Z",
    "stop":"M5 5H19V19H5Z",
    "plus":"M4 12H20M12 4V20",
    "minus":"M4 12H20",
    "sliders-horizontal":"M2 6H6M10 6H22M2 17H14M18 17H22M10 6a2 2 0 1 1-4 0a2 2 0 1 1 4 0ZM18 17a2 2 0 1 1-4 0a2 2 0 1 1 4 0Z",
    "film":"M2 4H22V20H2ZM7 4V20M17 4V20M2 9H7M2 15H7M17 9H22M17 15H22",
    "workflow":"M15 5a3 3 0 1 1-6 0a3 3 0 1 1 6 0ZM8 18a3 3 0 1 1-6 0a3 3 0 1 1 6 0ZM22 18a3 3 0 1 1-6 0a3 3 0 1 1 6 0ZM5 15V13Q5 11 7 11H17Q19 11 19 13V15M12 8V11",
    "circle-check":"M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12ZM7 12L11 16L17 9",
    "signal":"M3 21V18M9 21V14M15 21V9M21 21V4",
    "layers":"M2 7L12 2L22 7L12 12ZM2 12L12 17L22 12M2 17L12 22L22 17",
    "save":"M4 3H16L21 8V21H3V3ZM8 3V9H15V3M7 21V14H17V21",
    "undo":"M8 4L2 10L8 16M3 10H15C23 10 23 21 15 21H12",
    "redo":"M16 4L22 10L16 16M21 10H9C1 10 1 21 9 21H12",
    "toolbox":"M5 6H19Q22 6 22 9V19Q22 21 20 21H4Q2 21 2 19V9Q2 6 5 6ZM8 6V4Q8 2 10 2H14Q16 2 16 4V6M2 11Q12 15 22 11M12 12V15",
    "activity":"M1 12H6L10 3L14 21L18 12H23",
    "cloud":"M17 19H6A5 5 0 1 1 6 9A7 7 0 0 1 19 10Q24 12 22 16Q21 19 17 19",
    "palette":"M22 12Q22 16 17 16H14Q11 16 13 19Q15 23 10 22A10 10 0 1 1 22 12ZM7 12h1M10 7h1M15 7h1M18 11h1",
    "keyboard":"M4 5H20Q22 5 22 7V17Q22 19 20 19H4Q2 19 2 17V7Q2 5 4 5ZM6 10h.3M10 10h.3M14 10h.3M18 10h.3M8 15H16",
    "cursor":"M4 2L21 13L13 14L10 22Z",
    "hand":"M6 11V5A1.5 1.5 0 0 1 9 5V10V3A1.5 1.5 0 0 1 12 3V10V4A1.5 1.5 0 0 1 15 4V11V7A1.5 1.5 0 0 1 18 7V16Q18 22 12 22H10Q7 22 5 18L2 12Q2 9 6 13Z",
    "link":"M8 16L16 8M8 18a3 3 0 1 1-6 0a3 3 0 1 1 6 0ZM22 6a3 3 0 1 1-6 0a3 3 0 1 1 6 0Z",
    "note":"M3 3H21V16L16 21H3ZM7 8H17M7 12H15M15 21V15H21",
    "crop":"M6 2V16Q6 18 8 18H22M2 6H16Q18 6 18 8V22",
    "close":"M5 5L19 19M5 19L19 5",
    "maximize":"M5 5H19V19H5Z",
    "restore":"M4 8H16V20H4ZM8 8V4H20V16H16",
    "monitor":"M2 4H22V18H2ZM12 18V22M7 22H17",
    "list":"M8 5H21M8 12H21M8 19H21M3 5h.2M3 12h.2M3 19h.2",
    "sequence":"M10 3H21M10 11H21M10 19H21M3 4l2-1v5M2.5 14a2 2 0 0 1 4 0c0 1.6-4 3-4 5h4",
    "stack":"M4 3h10v10H4q-1 0-1-1V4q0-1 1-1ZM18 10h2q1 0 1 1v9q0 1-1 1h-9q-1 0-1-1v-3",
    "scan-motion":"M3 7V4q0-1 1-1h3M17 3h3q1 0 1 1v3M3 17v3q0 1 1 1h3M17 21h3q1 0 1-1v-3M3 12h4l3-5 4 10 3-5h4",
    "stable":"M5 3h14q2 0 2 2v11q0 2-2 2H5q-2 0-2-2V5q0-2 2-2M12 18v3m-4 0h8M8 10l3 3 5-6",
    "route-nodes":"M11 6h4M9 18h4M6 9v7q0 2 2 2h1M15 6h1q2 0 2 2v7M9 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M21 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
}
_PATH.update({"layout-grid":_PATH["grid-2x2"],"ocr":_PATH["scan"]+"M9 9H15M12 9V15",
              "cloud-check":_PATH["cloud"]+"M9 12L11 14L15 10"})


@lru_cache(maxsize=320)
def icon(name, color=INK, size=24):
    path = _PATH.get(name, _PATH["box"])
    fill = color if name in ("play", "pause", "stop", "fast-forward", "skip-back", "skip-forward") else "none"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{path}" stroke="{color}" fill="{fill}" stroke-width="1.65" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    s = round(size)
    surface = QPixmap(s * 2, s * 2)
    surface.fill(Qt.transparent)
    painter = QPainter(surface)
    QSvgRenderer(svg.encode()).render(painter, QRectF(0, 0, s * 2, s * 2))
    painter.end()
    surface.setDevicePixelRatio(2)
    return QIcon(surface)


def button(title, handler, glyph="", *, color=INK, size=22, tip="", kind="plain"):
    control = Button(title)
    control.setProperty("kind", kind)
    control.setCursor(Qt.PointingHandCursor)
    control.setAutoDefault(False)
    if glyph:
        control.setIcon(icon(glyph, color, size))
        control.setIconSize(QSize(size, size))
    if tip:
        control.setToolTip(tip)
        control.setAccessibleName(tip)
    elif title:
        control.setAccessibleName(title.strip())
    if handler:
        control.clicked.connect(lambda: handler())
    return control
