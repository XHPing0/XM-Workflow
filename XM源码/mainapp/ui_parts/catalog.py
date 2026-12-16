"""卡片类型、端口语义和卡片库拖放。"""
from PySide6.QtCore import QByteArray, QMimeData, QPoint, QSize, Qt
from PySide6.QtGui import QColor, QDrag, QFont, QPixmap
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget
from mainapp.zujian.lang_table import t as L
from .theme import CenteredIconTextButton, _x368a, _x430b, current_theme


class NodeSpec:
    __module__ = "mainapp.ui"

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

def _extra_flow(name):
    return (name in ("未知画面","超时","采集失败","失败","未验证") or
            str(name).startswith(("场景·","结果·")))

def _semantic_color(name):
    if name in ("失败","未验证"):
        return QColor("#d95b55")
    if str(name).startswith("结果·"):
        return QColor("#237dc3")
    if name == "未知画面":
        return QColor("#8c7ac2")
    if str(name).startswith("场景·"):
        return QColor("#2f9d92")
    if name in ("超时", "采集失败"):
        return QColor("#cb8b35" if name == "超时" else "#d95b55")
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
    "稳定": NodeSpec("稳定", ["入口", "循环"], ["出口", "超时", "采集失败"], {}),
    "场景": NodeSpec("场景", ["入口","循环"], ["未知画面","超时","采集失败"], {}),
    "调用": NodeSpec("调用", ["入口","循环"], ["出口","失败","超时"], {}),
    "返回": NodeSpec("返回", ["入口"], [], {}),
    "进度": NodeSpec("进度", ["入口","循环"], ["出口","未验证"], {}),
    '录制': NodeSpec('录制', ['入口', '条件', '循环'], ['出口'], {}),
    '系统': NodeSpec('系统', ['入口', '条件'], ['出口'], {}),
    '组合': NodeSpec('组合', ['入口', '参数', '循环'], ['正则', '负则', '参数', '条件'], {}),
    '顺序': NodeSpec('顺序', ['入口', '条件', '参数', '循环'], ['出口'], {}),
}

class ComponentLibraryWidget(QWidget):

    __module__ = "mainapp.ui"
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
            "等待画面稳定": "稳定",
            "多场景识别": "场景",
            "调用工作流": "调用",
            "返回工作流结果": "返回",
            "记录任务进度": "进度",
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
            "等待画面稳定",
            "多场景识别",
            "调用工作流",
            "返回工作流结果",
            "记录任务进度",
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
    __module__ = "mainapp.ui"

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
