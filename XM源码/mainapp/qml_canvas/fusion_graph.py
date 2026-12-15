"""View-only node geometry. The engine, .af coordinates and port identities stay native."""
from base64 import b64encode
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QRectF

# Logical graph units, 0.8 screen pixels per unit at 100%. The hit box includes the caption.
TILE = 108
CAPTION = 36
WIDTH = 156
ICONS = {
    "启停": ("play", "#32d7a0"), "图片": ("image", "#627aff"),
    "颜色": ("palette", "#e67577"), "OCR": ("ocr", "#4181ef"),
    "场景": ("stack", "#8a60de"), "变化": ("scan-motion", "#4488db"),
    "鼠标": ("mouse", "#4385ff"), "键盘": ("keyboard", "#308daf"),
    "延迟": ("clock", "#c77c37"), "稳定": ("stable", "#19a58a"),
    "调用": ("workflow", "#7060ed"), "返回": ("stop", "#586479"),
    "进度": ("flag", "#2da989"), "中转": ("route-nodes", "#9961da"),
    "系统": ("settings", "#5e738e"), "录制": ("film", "#dc6178"),
    "组合": ("layers", "#8b70ff"), "顺序": ("sequence", "#6071e4"),
}
SIZES = {name: (WIDTH, TILE + CAPTION) for name in ICONS}
PRIMARY = {"入口", "启动", "正则", "负则", "出口"}
COLORS = {"负则": "#99a6bc", "参数": "#9467dc", "条件": "#ca8236", "循环": "#2da27e",
          "超时": "#c88237", "采集失败": "#d86570", "失败": "#d86570", "未知画面": "#99a6bc"}
FLOW = "#7283ff"


@lru_cache(maxsize=32)
def glyph(kind):
    """One shared SVG texture per type, with bespoke two-tone primary symbols."""
    from ..xm_control.fusion_style import _PATH
    name, color = ICONS.get(kind, ("box", "#72809a"))
    special = {
        "启停": '<path fill="#3bdca8" stroke="none" d="M5 4Q5 2 7 3L21 11Q22.6 12 21 13L7 21Q5 22 5 20Z"/>',
        "图片": ('<defs><linearGradient id="sky" x1="0%" y1="100%" x2="95%" y2="0%">'
               '<stop stop-color="#4686ff"/><stop offset="1" stop-color="#a474ff"/></linearGradient></defs>'
               '<path stroke="url(#sky)" d="M2 18L8 9Q9 7.5 10 9L14 15L16 12Q17 10.8 18 12L22 18Q23 20 21 20H3Q1 20 2 18Z"/>'
               '<circle cx="17" cy="5" r="2.8" stroke="#9770ff"/>'),
        "鼠标": ('<path d="M5 10V9A7 7 0 0 1 12 2V10Z" fill="#a9cbff" stroke="none"/>'
               '<rect x="5" y="2" width="14" height="20" rx="7"/><path d="M12 2V10H5"/>'),
        "返回": '<rect x="5" y="5" width="14" height="14" rx="3"/>',
    }
    inner = special.get(kind) or f'<path d="{_PATH[name]}"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="144" height="144">'
           f'<g fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" '
           f'stroke-linejoin="round">{inner}</g></svg>')
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode("ascii")


def connection_style(start, end, name, extras):
    """Keep the preview and the dropped edge tangent to the same port."""
    if not extras["straight"] and end.x() > start.x():
        handle = min(200, (end.x() - start.x()) * 0.5)
        extras.update(c1x=start.x() + handle, c1y=start.y(),
                      c2x=end.x() - handle, c2y=end.y())
    return COLORS.get(name.split(" ")[-1], FLOW)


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


def caption(node):
    return str(getattr(node,"_display_name",None) or node.effective_title() or node.spec.name)


def panel_ports(node):
    """The branch strip is display-only. Native keys and indices remain authoritative."""
    if node.spec.name not in ("组合","顺序","场景") and max(len(node.inputs),len(node.outputs))<=4:
        return {}
    p=node.params
    kinds=p.get("成员") or []
    labels=p.get("成员显示") or []
    candidates=p.get("candidates") or []
    branches={}
    if node.spec.name=="场景":
        from ..script_engine.scenes import definitions
        try:
            local=definitions(node.scene().workflow_settings)
        except (TypeError,ValueError,AttributeError):
            local={}
        for i,entry in enumerate(candidates):
            if isinstance(entry,dict):
                key=entry.get("scene_id","")
                name=entry.get("label") or local.get(str(key),{}).get("name") or key
                branches["场景·"+str(entry.get("branch_id",""))]=(i,str(name) or f"分支 {i+1}")
    result={}
    for name,_ in node.inputs+node.outputs:
        if name in PRIMARY:
            continue
        prefix,_,role=name.partition(" ")
        index=-1
        title=caption(node)
        glyph=node.spec.name
        if prefix.startswith("#") and prefix[1:].isdecimal():
            index=int(prefix[1:])-1
            if 0<=index<len(kinds):
                glyph=str(kinds[index])
                title=str((labels[index] if index<len(labels) else "") or glyph)
        elif name in branches:
            index,title=branches[name]
            role="分支"
        elif node.spec.name=="场景" and name!="循环":
            title,role=name,"分支"
        result[name]=(index,title,glyph,role or name)
    return result


def wire_label(edge):
    labels=[]
    for port in (edge.start_port,edge.end_port):
        if not port or not port.node.isVisible():
            continue
        info=getattr(port.node,"_fusion_panel",{}).get(port.name)
        if info:
            i,title,kind,role=info
            labels.append(f"#{i+1} {title}" if i>=0 and kind!="场景" else title if role=="分支" else role)
    return " → ".join(t[:14] for t in labels)


def port_data(name, port):
    links = port.edges
    negative = name == "入口" and links and all(e.start_port.name == "负则" for e in links)
    tone = "负则" if negative else name.split(" ")[-1]
    return dict(primary=name in PRIMARY or port.node.spec.name == "中转", raw=name,
                panel=name in getattr(port.node,"_fusion_panel",{}),
                folded=bool(links and all(bundled(e) for e in links)),
                color=COLORS.get(tone, FLOW))


def _summary(kind, params):
    if kind == "图片":
        if params.get("识别引擎") == "YOLO模型" or params.get("截图模式") == "YOLO模型":
            return f"YOLO · 置信度 {params.get('YOLO置信度', 25)}%"
        templates = params.get("图片列表")
        if not isinstance(templates, list) or not templates or not isinstance(templates[0], dict):
            return "未设置模板"
        suffix = str(templates[0].get("name") or "").rpartition("-")[2]
        similarity = min(100, int(suffix)) if suffix.isdecimal() and len(suffix) < 5 else 100
        return f"{len(templates)} 张模板 · 相似度 {similarity}%"
    if kind in ("组合", "顺序"):
        members = params.get("成员") or []
        return f"{len(members)} 个成员" if isinstance(members, list) else ""
    if kind == "延迟" and params.get("延迟模式", "固定延迟") == "固定延迟":
        return f"等待 {params.get('时长', 0)} ms"
    keys = {
        "启停": ("启停控制",), "鼠标": ("按键", "执行方式"), "键盘": ("执行方式", "按键"),
        "OCR": ("操作模式", "判断模式", "识别文本"), "颜色": ("取色模式", "颜色"),
        "延迟": ("延迟模式", "时长", "目标时间"), "返回": ("result",), "变化": ("侦测类型",),
        "稳定": ("mode", "timeout_ms"), "调用": ("workflow_id",),
        "进度": ("key", "checkpoint_id"), "系统": ("操作",), "中转": ("参数类型",),
    }
    return " · ".join(str(params[k])[:80] for k in keys.get(kind, ()) if params.get(k) not in (None, ""))


def _face(node):
    kind, p = node.spec.name, node.params
    return dict(kind=kind, title=caption(node),
                panelCount=sum(n in node._fusion_panel for n,_ in node.inputs+node.outputs),
                branchCount=sum(name.startswith("场景·") for name,_ in node.outputs),
                detail=_summary(kind, p), breakpoint=bool(p.get("调试断点")),
                disabled=not node.isEnabled(), outcome=getattr(node, "_xm_outcome", ""))


def _slots(ports, height):
    """Anchor flow at the centre. Leave handle-sized gaps for auxiliary data ports."""
    mid = height / 2
    if len(ports) == 1:
        return [mid]
    if [name for name, _ in ports[:2]] == ["正则","负则"] and len(ports) <= 4:
        rest = iter((mid - 43, mid + 43))
        return [mid - 21 if name == "正则" else mid + 21 if name == "负则" else next(rest)
                for name, _ in ports]
    if len(ports) <= 4 and ports and ports[0][0] in ("入口", "出口"):
        return [mid, mid - 24, mid + 25, mid - 44][:len(ports)]
    step = min(28, (height - 24) / max(1, len(ports) - 1))
    return [mid + (i - (len(ports)-1)/2) * step for i in range(len(ports))]


def _place_ports(node, size):
    for direction, ports in enumerate((node.inputs, node.outputs)):
        main=[pair for pair in ports if pair[0] not in node._fusion_panel]
        slots=iter(_slots(main,TILE) if size else ())
        for name,port in ports:
            if not size:
                if hasattr(port, "_fusion_original"):
                    port.setPos(port._fusion_original)
                    del port._fusion_original
                continue
            if not hasattr(port, "_fusion_original"):
                port._fusion_original = port.pos()
            if name in node._fusion_panel:
                port.setPos(WIDTH/2+(direction-.5)*120,-32)
            else:
                port.setPos(WIDTH/2+(direction-.5)*TILE,next(slots))


def _face_size(node):
    return WIDTH, TILE+CAPTION


def placement_rect(node):
    return QRectF(0, 0, *_face_size(node)).adjusted(0,-52 if panel_ports(node) else 0,0,0)


def refresh_layout(view):
    """Apply only view geometry. Neither .af coordinates nor wires are rewritten."""
    dirty = set()
    for node in view._scene.nodes.values():
        size = _face_size(node) if view._fusion else None
        if not size and not getattr(node, "_fusion_rect", None):
            continue
        ports = node.inputs + node.outputs
        node._fusion_panel = panel_ports(node) if size else {}
        # The native editor can rebuild port objects or reset their positions
        # when parameters change. Track both, and only touch Qt on a change.
        state = (size, [(id(p), p.pos(), tuple(map(id, p.edges))) for _, p in ports])
        if state != getattr(node, "_fusion_state", None):
            node.prepareGeometryChange()
            node._fusion_rect = QRectF(0, 0, *size) if size else None
            _place_ports(node, size)
            view._scene._input_port_bins_ready = False
            node._fusion_state = (size, [(id(p), p.pos(), tuple(map(id, p.edges))) for _, p in ports])
            dirty.update(e for _, p in ports for e in p.edges)
        node._fusion_visual = _face(node) if size else {}
    for edge in dirty:
        edge.update_path()
        edge._af_geom = None
    panels=getattr(view,"port_panels",None)
    if panels:
        panels.check()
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
        node(1, "启停", "开始", 0, 163, {"启停控制": "直接启动"}),
        node(2, "图片", "识别领取按钮", 332, 163, {
            "识别范围": "0,0,1920,1080", "识别引擎": "模板匹配",
            "参数传出": True, "传出结果图片中心位置": True,
            "图片列表": [{"name": "领取-90", "file_base": "领取", "subfolder": "单张截图",
                        "saved_path": str(Path(template_path).absolute())}]}),
        node(3, "鼠标", "点击领取", 736, 0, {
            "执行方式": "单击", "按键": "左键", "使用传入参数": True}),
        node(4, "返回", "结束流程", 736, 326, {"result": "无奖励", "values": {}})
    ], edges=[
        wire(1, "启动", 2), wire(2, "正则", 3), wire(2, "参数", 3, "参数"), wire(2, "负则", 4)
    ], groups=[], settings={"contract": {"results": ["无奖励"]}})


def position_sample(window):
    """Frame the test fixture in the unobscured canvas."""
    window.scene.clearSelection()
    window.scene.nodes[2].setSelected(True)
    window.fusion.editor.refresh()
    window.fusion.editor.fit()
