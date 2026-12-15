"""Check packet shapes on XM data edges after field and compiler validation."""
from graphlib import TopologicalSorter

from xm_mcp.knowledge import rule


def _endpoint(end):
    return end["node"], end["port"]


def _card(node, port):
    params = node["params"]
    if port.startswith("#"):
        i = int(port.split()[0][1:]) - 1
        return params["成员"][i], params["成员设置"][i]
    return node["type"], params


def _relay(fields, params, where, errors):
    # XM retains unrelated fields. Time conversion adds metadata, numeric
    # conversion preserves TextValue, and resizing fails on *any* point.
    operation = params["数据处理方式"]
    if operation in ("坐标偏移", "范围重塑"):
        if "RectValue" not in fields and "PointValue" not in fields:
            errors.append(f"{where} {operation}缺少坐标或矩形")
        if (operation == "范围重塑" and "PointValue" in fields
                and params.get("范围重塑方式", "").startswith(("宽度", "高度"))):
            errors.append(f"{where} 调整宽高时请只传矩形，不能同时传入坐标点")
    elif "TextValue" not in fields:
        errors.append(f"{where} {operation}需要上游 OCR 开启传输结果文本")
    elif operation == "时间转换":
        return fields + ("time_conversion",)
    return fields


def _consume(kind, params, fields, where, errors, warnings):
    if not params.get("使用传入参数"):
        warnings.append(f"{where} 已连接参数线但未开启使用传入参数，请确认是否保留连线")
    elif kind == "OCR" and fields.count("RectValue") != 1:
        errors.append(f"{where} OCR 需要恰好一个矩形，当前有 {fields.count('RectValue')} 个")
    elif kind == "延迟" and "time_conversion" not in fields:
        errors.append(f"{where} 参数延迟缺少时间转换，请将 OCR 结果文本经时间转换中转后传入")
    elif kind == "鼠标":
        if params.get("执行方式") in ("左右视角", "上下视角"):
            warnings.append(f"{where} 视角操作不会使用传入坐标")
        elif "PointValue" not in fields:
            if params.get("移动坐标"):
                warnings.append(f"{where} 缺少中心坐标，将使用手填坐标")
            else:
                errors.append(f"{where} 鼠标需要上游传出中心坐标")
    elif kind == "键盘":
        if params.get("按键类型") != "输入文本":
            warnings.append(f"{where} 键盘只有输入文本模式会使用传入文本")
        elif "TextValue" not in fields:
            if params.get("文本"):
                warnings.append(f"{where} 缺少传入文本，将使用手填文本")
            else:
                errors.append(f"{where} 键盘输入需要上游 OCR 开启传输结果文本")


def check_parameters(graph: dict) -> tuple[list[str], list[str]]:
    """Walk compiled data edges in dependency order, tracking each member port."""
    errors, warnings = [], []
    inputs = {_endpoint(e["to"]): _endpoint(e["from"]) for e in graph["edges"]
              if e["to"]["port"].endswith("参数")}
    if not inputs:
        return errors, warnings
    nodes = {n["id"]: n for n in graph["nodes"]}
    flags = rule("parameters")["producer_flags"]
    sources = set(inputs.values())
    packets = {}
    # The compiler has already ruled out cycles and duplicate input sources.
    order = TopologicalSorter({dest: [src] for dest, src in inputs.items()})
    for key in order.static_order():
        node_id, port = key
        kind, params = _card(nodes[node_id], port)
        where = f"节点 {node_id}（{kind}，{port}）"
        incoming = packets.get(inputs.get(key))
        if kind == "中转":
            if key not in inputs:
                errors.append(f"{where} 中转缺少上游参数线")
            elif incoming:
                packets[key] = _relay(incoming, params, where, errors)
            continue
        if incoming:
            _consume(kind, params, incoming, where, errors, warnings)
        if key in sources:
            if kind not in flags:
                warnings.append(f"{where} 无法确定容器普通参数口的内容，请核对成员编号")
                continue
            fields = tuple(v["type"] for k, v in flags[kind].items() if params.get(k))
            if (kind != "变化" and not params.get("参数传出")) or not fields:
                hint = "方向侦测请开启输出中心坐标" if kind == "变化" else "请开启参数传出并选择要传输的字段"
                errors.append(f"{where} {hint}")
            else:
                packets[key] = fields
    return errors, warnings
