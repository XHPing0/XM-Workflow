"""Live property panel. The document remains authoritative, including for MCP."""
from copy import deepcopy

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPainterPath, QPixmap, QUndoCommand
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QSlider

from mainapp.zujian.canvas_undo import history, refresh
from .frames import safe_template
from .fusion_style import ACCENT, MUTED, binding, button, font, icon, mcp_text, shadow


class PropertyChange(QUndoCommand):
    """Modify one native field. Refuse to overwrite edits made in another editor."""
    def __init__(self, scene, node, field, value):
        super().__init__("调整" + field)
        self.scene, self.node, self.field = scene, node, field
        self.before = (field in node.params, deepcopy(node.params.get(field)))
        self.after = (True, value)
        self.card_ids = set()

    def matches(self, expected):
        return (not self.scene.engine_locked and self.scene.nodes.get(self.node.node_id) is self.node
                and (self.field in self.node.params, self.node.params.get(self.field)) == expected)

    def prepare(self):
        if not self.matches(self.after):
            raise ValueError("卡片已被其他操作修改，无法覆盖当前内容。")

    def can_redo(self):
        return self.matches(self.before)

    def apply(self, state):
        if state[0]:
            self.node.params[self.field] = deepcopy(state[1])
        else:
            self.node.params.pop(self.field, None)
        self.node._refresh_info_rows()
        refresh(self.scene)

    def undo(self):
        self.apply(self.before)

    def redo(self):
        self.apply(self.after)


class TemplateButton(QPushButton):
    def __init__(self, parent):
        super().__init__(parent)
        self.picture = QPixmap()
        self.setToolTip("编辑图片素材")
        self.setAccessibleName("编辑图片素材")
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(self.rect(), 11, 11)
        p.setClipPath(path)
        p.fillRect(self.rect(), "#f1f3f8")
        if not self.picture.isNull():
            pix = self.picture.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.drawPixmap((self.width()-pix.width())//2, (self.height()-pix.height())//2, pix)
        else:
            p.setPen(MUTED)
            p.setFont(font(17))
            p.drawText(self.rect(), Qt.AlignCenter, "选择图片素材")
        p.end()


class Inspector(QFrame):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor, self.host = editor, editor.host
        self.node, self.key = None, None
        self.setObjectName("xmInspector")
        self.setStyleSheet("""
          #xmInspector {background:white;border:1px solid #e0e3eb;border-radius:18px;}
          #xmInspector QLabel {background:transparent;border:0;color:#141722;padding:0;}
          #xmInspector QPushButton {background:transparent; color:#151723; border:0;
              border-radius:10px; padding:0; margin:0;}
          #xmInspector QPushButton[kind="field"] {background:#f5f6f9;border:1px solid #d3d8e4;
              text-align:left;padding-left:16px;padding-right:35px;}
          #xmInspector QPushButton[kind="advanced"] {text-align:left;}
          #xmInspector QPushButton[kind="test"] {border:1px solid #d1d6e2;}
          #xmInspector QPushButton:hover {background:#ebeeff;}
          #xmInspector QLabel[tag="true"] {background:#f3f4f8;color:#555a6b;border-radius:8px;}
          #xmInspector QLabel#line {background:#e3e6ef;}
          #xmInspector QSlider {background:transparent;}
          #xmInspector QSlider::groove:horizontal {height:7px;background:#e9ebf0;border-radius:3px;}
          #xmInspector QSlider::sub-page:horizontal {background:#5665ff;border-radius:3px;}
          #xmInspector QSlider::handle:horizontal {width:24px;background:white;border:1px solid #d1d4de;
              border-radius:12px;margin:-9px 0;}
          #xmInspector QPushButton#reverse {background:#d5d7de;border-radius:14px;}
          #xmInspector QPushButton#reverse:checked {background:#5263ff;}
        """)
        shadow(self)
        self.items = []

        def put(widget, x, y, width, height, size=19, bold=False):
            widget.setParent(self)
            self.items.append((widget, x, y, width, height, size, bold))
            return widget

        def label(text, *args):
            return put(QLabel(text), *args)

        def action(text, fn, kind, *args, glyph=""):
            return put(button(text, fn, glyph, kind=kind), *args)

        label("卡片属性", 22, 12, 215, 39, 22, True)
        self.expand = action("", self.detail, "plain", 310, 9, 44, 42, glyph="arrow-up-right")
        self.expand.setToolTip("展开卡片与上下游连线")
        self.expand.setAccessibleName("展开卡片")
        self.badge = label("", 22, 64, 44, 44)
        self.badge.setAlignment(Qt.AlignCenter)
        self.badge.setStyleSheet("QLabel{background:#e4e8ff;border-radius:10px;}")
        self.title = label("", 80, 59, 273, 35, 21, True)
        self.kind = label("", 80, 98, 98, 30, 17)
        self.number = label("", 187, 98, 58, 30, 17)
        for badge in (self.kind, self.number):
            badge.setProperty("tag", True)
            badge.setAlignment(Qt.AlignCenter)
        offset = len(self.items)
        self.preview = put(TemplateButton(self), 22, 146, 335, 127)
        self.preview.clicked.connect(self.edit)
        label("识别引擎", 22, 289, 168, 32)
        self.engine = action("", self.edit, "field", 22, 324, 335, 41)
        label("识别范围", 22, 377, 168, 32)
        self.region = action("", self.edit, "field", 22, 411, 335, 41, glyph="crop")
        for y in (334, 421):
            arrow = label("", 323, y, 22, 22)
            arrow.setPixmap(icon("chevron-down", MUTED, 19).pixmap(19))
            arrow.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.caption = label("相似度", 22, 468, 222, 36)
        self.percent = label("", 265, 468, 92, 36)
        self.percent.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.slider = put(QSlider(Qt.Horizontal), 22, 507, 335, 34)
        self.slider.setRange(0, 100)
        self.slider_node = None
        self.slider.setTracking(False)
        self.slider.setAccessibleName("首张模板相似度")
        self.slider.sliderMoved.connect(lambda v: self.percent.setText(f"{v}%"))
        self.slider.valueChanged.connect(self.adjust)
        label("反向判断", 22, 553, 160, 35)
        self.reverse = action("", self.toggle, "plain", 304, 556, 53, 29)
        self.reverse.setObjectName("reverse")
        self.reverse.setAccessibleName("反向判断")
        self.reverse.setCheckable(True)
        self.knob = QLabel(self.reverse)

        self.knob.setAttribute(Qt.WA_TransparentForMouseEvents)
        for y in (604, 659):
            label("", 22, y, 335, 1).setObjectName("line")
        self.advanced = action(" 高级设置", self.native, "advanced", 22, 610, 335, 44, glyph="chevron-down")
        self.test = action("  单卡测试", self.single, "test", 22, 678, 335, 44, glyph="crosshair")
        self.image_controls = [row[0] for row in self.items[offset:]]
        self.summary = label("", 22, 149, 335, 340)
        self.summary.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        self.other = action(" 编辑卡片属性", self.edit, "test", 22, 501, 335, 46, glyph="settings")
        label("", 22, 755, 335, 1).setObjectName("line")
        self.bound = action("", lambda: self.host.fusion.open("window"), "status", 15, 766, 111, 46, 17)
        self.mcp = action("", lambda: editor.navigate("mcp"), "status", 132, 766, 188, 46, 17)
        self.title.setTextFormat(Qt.PlainText)
        self.hide()

    def resizeEvent(self, event):
        sx, sy = self.width()/377, min(1.25, self.height()/835)
        for w, x, y, width, height, px, bold in self.items:
            w.setGeometry(round(x*sx), round(y*sy), round(width*sx), max(1, round(height*sy)))
            w.setFont(font(max(14, px*min(sx, sy+.10)), bold))
        self.position_knob()
        self.key = None

    def position_knob(self):
        size = min(24, self.reverse.height()-4)
        self.reverse.setStyleSheet(f"QPushButton#reverse{{border-radius:{self.reverse.height()//2}px;}}")
        self.knob.setStyleSheet(f"QLabel{{background:white;border-radius:{size//2}px;}}")
        self.knob.setGeometry(self.reverse.width()-size-3 if self.reverse.isChecked() else 3,
                              (self.reverse.height()-size)//2, size, size)

    def current(self):
        n = self.node
        return (n is not None and not self.host.scene.engine_locked and n.isSelected()
                and self.host.scene.nodes.get(n.node_id) is n)

    def change(self, field, value):
        if self.current() and value != self.node.params.get(field):
            scene = self.host.scene
            history(scene).stack().push(PropertyChange(scene, self.node, field, value))
        self.key = None
        self.editor.refresh()

    def toggle(self):
        self.change("反向判断", self.reverse.isChecked())

    @staticmethod
    def parts(template):
        name = str(template.get("name") or template.get("file_base") or "图片")
        base, sep, suffix = name.rpartition("-")
        if sep and suffix.strip().isdecimal() and len(suffix.strip()) <= 4:
            return base, min(100, int(suffix))
        return name, 100

    def adjust(self, value):
        if not self.current() or self.node is not self.slider_node:
            return
        items = deepcopy(self.node.params.get("图片列表") or [])
        if items and isinstance(items[0], dict):
            items[0]["name"] = f"{self.parts(items[0])[0]}-{value}"
            self.change("图片列表", items)

    def native(self):
        if self.current():
            self.host.fusion.native_edit(self.node)
            self.key = None
            self.editor.refresh()

    def detail(self):
        if self.current():
            self.host.fusion.open("detail", node=self.node)

    def edit(self):
        if self.current():
            self.host.fusion.edit_card(self.node)
            self.key = None
            self.editor.refresh()

    def single(self):
        from .fusion_tools import open_recognition
        if self.current():
            open_recognition(self.editor.controls, self.node)
            self.key = None
            self.editor.refresh()

    @staticmethod
    def status(widget, text, ready):
        if text != widget.text():
            widget.setText(text)
            color = "#169954" if ready else "#858da2"
            widget.setStyleSheet(f'QPushButton{{color:{color};}}')

    def display(self, node, title, glyph):
        self.status(self.bound, "●  已绑定" if binding(self.host) else "●  未绑定", bool(binding(self.host)))
        state = mcp_text(self.editor.controls)
        self.status(self.mcp, "●  "+state, "已连接" in state)
        p = node.params
        templates = p.get("图片列表") or []
        template = templates[0] if isinstance(templates, list) and templates and isinstance(templates[0], dict) else {}
        image = node.spec.name == "图片"
        locked = bool(self.host.scene.engine_locked)
        key = (id(node), node._display_name, locked, str(template.get("saved_path")), str(template.get("name")),
               len(templates), str(p.get("识别范围")), p.get("识别引擎"), p.get("反向判断"),
               None if image else tuple((k, str(v)) for k, v in p.items() if isinstance(v, (str, int, float))))
        if self.key == key:
            return
        self.key, self.node = key, node
        self.expand.setVisible(image)
        self.badge.setPixmap(icon(glyph, ACCENT, 27).pixmap(27))
        name = node._display_name or title
        self.title.setToolTip(name)
        self.title.setText(self.title.fontMetrics().elidedText(name, Qt.ElideRight, max(160, self.title.width())))
        self.kind.setText(title)
        self.number.setText(f"#{node.node_id:02d}")
        for control in self.image_controls:
            control.setVisible(image)
            control.setEnabled(not locked)
        self.summary.setVisible(not image)
        self.other.setVisible(not image)
        self.other.setEnabled(not locked)
        if not image:
            self.summary.setText("\n\n".join(f"{k}    {v[:45]}" for k, v in key[-1] if v)[:260])
            return
        try:
            path = safe_template(self.editor.controls.root, str(template.get("saved_path") or ""))
            self.preview.picture = QPixmap(str(path))
        except (OSError, ValueError):
            self.preview.picture = QPixmap()
        self.preview.update()
        self.engine.setText(str(p.get("识别引擎") or "模板匹配"))
        area = str(p.get("识别范围") or "")
        self.region.setToolTip(area or "在识别设置中指定范围")
        self.region.setText("  " + self.region.fontMetrics().elidedText(area or "未设置", Qt.ElideRight,
                                                                        max(130, self.region.width()-82)))
        self.caption.setText("相似度" if len(templates) <= 1 else f"相似度  ·  1 / {len(templates)}")
        value = self.parts(template)[1]
        self.slider_node = node
        self.slider.blockSignals(True)
        self.slider.setValue(value)
        self.slider.blockSignals(False)
        self.slider.setEnabled(bool(template) and not locked and self.engine.text() == "模板匹配")
        self.percent.setText(f"{value}%" if template else "—")
        self.reverse.setChecked(bool(p.get("反向判断")))
        self.position_knob()
