"""Presentation helpers for the optional compact graph. The .af schema stays unchanged."""
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QUrl

from ..xm_control.frames import safe_template


# Nominal 100% uses 0.8 screen pixels per graph unit. The graph remains in
# scene coordinates, including for native hit testing and group rectangles.
SIZES = {"启停": (190, 90), "图片": (424, 252), "鼠标": (275, 114), "返回": (275, 114)}
PRIMARY = {"入口", "启动", "正则", "负则", "出口"}
COLORS = {"负则": "#90939f", "参数": "#9261df", "条件": "#c08432", "循环": "#36a46f"}


def connection_style(start, end, name, extras):
    """Keep the preview and the dropped edge tangent to the same port."""
    if not extras["straight"] and end.x() > start.x():
        handle = min(150, (end.x() - start.x()) * 0.58)
        extras.update(c1x=start.x() + handle, c1y=start.y(),
                      c2x=end.x() - handle, c2y=end.y())
    return COLORS.get(name, "#5363ff")


def bundled(edge):
    """Only fold position data when the very same endpoints share a success flow."""
    start, end = edge.start_port, edge.end_port
    if start.name != "参数" or end.name != "参数":
        return False
    if not (getattr(start.node, "_fusion_rect", None) and getattr(end.node, "_fusion_rect", None)):
        return False
    if start.node.spec.name != "图片" or end.node.spec.name != "鼠标":
        return False
    return any(link.end_port.node is end.node and link.end_port.name == "入口" and link.isVisible()
               for name, out in start.node.outputs if name == "正则" for link in out.edges)


def port_data(name, port):
    links = port.edges
    negative = name == "入口" and links and all(e.start_port.name == "负则" for e in links)
    return dict(primary=name in PRIMARY, raw=name,
                folded=bool(links and all(bundled(e) for e in links)),
                color=COLORS.get("负则" if negative else name, "#5363ff"))


def _face(node, root):
    kind, params = node.spec.name, node.params
    card_id = str(node.card_id or "")
    number = card_id[1:] if card_id.startswith("C") else card_id
    number = f"#{int(number):02d}" if number.isdecimal() and len(number) < 12 else card_id
    data = dict(kind=kind, title=node._display_name or kind, detail="", templateUrl="",
                breakpoint=bool(params.get("调试断点")),
                number=number or f"#{node.node_id:02d}")
    if kind == "图片":
        templates = params.get("图片列表")
        if not isinstance(templates, list):
            templates = []
        template = templates[0] if templates else {}
        if not isinstance(template, dict):
            template = {}
        name = str(template.get("name") or "")
        suffix = name.rpartition("-")[2].strip() if "-" in name else ""
        similarity = min(100, int(suffix)) if suffix.isdecimal() and len(suffix) < 5 else 100
        data["detail"] = f"相似度  {similarity}%" if template else "未设置图片"
        if len(templates) > 1:
            data["detail"] += f"    1 / {len(templates)}"
        if root and template:
            key = (Path(root), str(template.get("saved_path") or ""))
            if getattr(node, "_fusion_template_key", None) != key:
                node._fusion_template_key = key
                try:
                    path = safe_template(*key)
                    node._fusion_template_url = QUrl.fromLocalFile(str(path)).toString()
                except (OSError, ValueError):
                    node._fusion_template_url = ""
            data["templateUrl"] = node._fusion_template_url
    elif kind == "鼠标":
        data["detail"] = str(params.get("按键") or "") + str(params.get("执行方式") or "")
    elif kind == "返回":
        data["detail"] = str(params.get("result") or "")
    return data


def _place_ports(node, size):
    for direction, ports in enumerate((node.inputs, node.outputs)):
        extra = 0
        for name, port in ports:
            if not size:
                if hasattr(port, "_fusion_original"):
                    port.setPos(port._fusion_original)
                    del port._fusion_original
                continue
            if not hasattr(port, "_fusion_original"):
                port._fusion_original = port.pos()
            width, height = size
            if name in PRIMARY:
                y = {"正则": 90, "负则": 183}.get(name, height / 2)
            else:
                # Auxiliary inputs stay separated from the main flow and from
                # one another even on the short mouse card.
                y = (height - 16, 16, height - 36, 36)[extra]
                extra += 1
            port.setPos(direction * width, y)


def _face_size(node):
    if len(node.inputs) <= 4 and len(node.outputs) <= 4:
        return SIZES.get(node.spec.name)
    return None


def placement_rect(node):
    """Reserve space before the first paint, including during a multi-card paste."""
    rect = node.boundingRect()
    if hasattr(node, "_fusion_fits"):
        return rect
    size = _face_size(node)
    # Reload checks neighbours before all of them have switched to Fusion.
    # Leave room for both footprints (e.g. the native mouse card is taller).
    return rect.united(QRectF(0, 0, *size)) if size else rect


def _fits_existing_layout(scene, node, size):
    """Do not enlarge cards over their neighbours in an existing compact .af."""
    box = node.mapRectToScene(QRectF(0, 0, *size))
    for group in scene.find_groups_of_node(node.node_id):
        if not group.sceneBoundingRect().contains(box):
            return False
    for other in scene.items(box, Qt.IntersectsItemBoundingRect):
        if other is not node and isinstance(other, type(node)) and other.sceneBoundingRect().intersects(box):
            return False
    return True


def refresh_layout(view):
    """Apply only view geometry. Neither .af coordinates nor wires are rewritten."""
    root = getattr(getattr(view.window(), "_xm_controls", None), "root", None)
    nodes = view._scene.nodes.values()
    dirty = set()
    for node in nodes:
        size = _face_size(node) if view._fusion else None
        if size:
            # Decide once on insertion. Dragging a card across another one
            # must not change the card under the pointer.
            if not hasattr(node, "_fusion_fits"):
                node._fusion_fits = _fits_existing_layout(view._scene, node, size)
            if not node._fusion_fits:
                size = None
        elif hasattr(node, "_fusion_fits"):
            del node._fusion_fits
        if not size and not getattr(node, "_fusion_rect", None):
            continue
        ports = node.inputs + node.outputs
        # The native editor can rebuild port objects or reset their positions
        # when parameters change. Track both, and only touch Qt on a change.
        state = (size, [(id(p), p.pos(), tuple(map(id, p.edges))) for _, p in ports])
        if state != getattr(node, "_fusion_state", None):
            node.prepareGeometryChange()
            node._fusion_rect = QRectF(0, 0, *size) if size else None
            _place_ports(node, size)
            node._fusion_state = (size, [(id(p), p.pos(), tuple(map(id, p.edges))) for _, p in ports])
            dirty.update(e for _, p in ports for e in p.edges)
        node._fusion_visual = _face(node, root) if size else {}
    for edge in dirty:
        edge.update_path()
        edge._af_geom = None
    return bool(dirty)


def sample_graph(template_path, name="每日奖励领取"):
    """Test fixture for a disposable review library. Never registered as a user workflow."""
    def node(n, kind, title, x, y, params):
        return dict(id=n, type=kind, display_name=title, workflow=name, card_id=f"C{n:03d}",
                    x=x, y=y, params=params, annotation="")

    def wire(start, out_port, end, in_port="入口"):
        return {"from": dict(node=start, port=out_port), "to": dict(node=end, port=in_port),
                "params": {}}

    return dict(nodes=[
        node(1, "启停", "开始", 0, 261, {"启停控制": "直接启动"}),
        node(2, "图片", "识别领取按钮", 280, 179, {
            "识别范围": "0,0,1920,1080", "识别引擎": "模板匹配",
            "参数传出": True, "传出结果图片中心位置": True,
            "图片列表": [{"name": "领取-90", "file_base": "领取", "subfolder": "单张截图",
                        "saved_path": str(Path(template_path).absolute())}]}),
        node(3, "鼠标", "点击领取", 880, 0, {
            "执行方式": "单击", "按键": "左键", "使用传入参数": True}),
        node(4, "返回", "结束", 880, 464, {"result": "无奖励", "values": {}})
    ], edges=[
        wire(1, "启动", 2), wire(2, "正则", 3), wire(2, "参数", 3, "参数"), wire(2, "负则", 4)
    ], groups=[], settings={"contract": {"results": ["无奖励"]}})


def position_sample(window):
    """Frame the test fixture at nominal 100% in the 1672 x 941 reference window."""
    view = window.view
    window.scene.clearSelection()
    window.scene.nodes[2].setSelected(True)
    window.set_zoom_percent(100)
    view._do_full_refresh()
    offset = view.mapTo(window, QPoint())
    view.centerOn(QPointF((offset.x() + view.width() / 2 - 335) / view._zoom,
                          (offset.y() + view.height() / 2 - 254) / view._zoom))
    view._refresh_edges()
