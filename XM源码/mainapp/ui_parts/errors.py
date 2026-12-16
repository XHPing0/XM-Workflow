"""编译和运行时错误的格式化与去重。"""
import re
from .theme import _afd


_xcceb = re.compile(_afd('XrzyBzRtwqktTML5McoDr8d50Zp8Mqw0F469XT1twt0FOYjRaYEK6p0fgpZrNNxVGf/KET8tkvUqYc6MNN4Vodw='))
_xd541 = re.compile(_afd('bvC+PnBh1A=='))

def _x3ab5(scene, node_id: str) -> str:

    if scene is None or not node_id:
        return ""
    try:
        nodes = getattr(scene, _afd('XrzyB2c='), None)
        if not nodes:
            return ""
        node = nodes.get(node_id)
        if node is None:
            try:
                node = nodes.get(int(node_id))
            except (TypeError, ValueError):
                pass
        if node is None:
            return ""
        return str(getattr(node, _afd('U7LkBksjmQ=='), "") or "").strip()
    except Exception:
        return ""

def _x4736(issue, scene=None) -> str:

    code = str(getattr(issue, _afd('U7zyBw=='), "") or "")
    nid = str(getattr(issue, _afd('XrzyB0sjmQ=='), "") or "")
    port = str(getattr(issue, _afd('QLzkFksknOwT'), "") or "")
    cid = _x3ab5(scene, nid)
    formatter = _xd116.get(code)
    if formatter is not None:
        try:
            text = formatter(nid, cid, port, issue)
            if text:
                return text
        except Exception:
            pass
    raw = str(getattr(issue, _afd('XbblEXUtmA=='), "") or "")
    id_label = f"卡片 ID: {cid}" if cid else (f"卡片编号 {nid}" if nid else "")
    if id_label:
        return f"工作流有问题（{id_label}）：{raw}"
    return f"工作流有问题：{raw}"

def _id_label(nid: str, cid: str) -> str:

    if cid:
        return f"卡片 ID: {cid}"
    if nid:
        return f"卡片编号 {nid}"
    return ""

def _runtime_error_dedup_key(event, script_name: str = "",
                             message: str = "") -> tuple:

    sid = str(getattr(event, _afd('Q7blEX0lk94fdg=='), "") or "")
    if not sid:
        try:
            details = getattr(event, _afd('VLbiA30mjg=='), None) or {}
            sid = str(details.get(_afd('Q7blEX0lk94fdg=='), "") or "")
        except Exception:
            sid = ""
    name = str(script_name or getattr(event, _afd('Q7DkC2Q+ou8Xf4A='), "") or "")
    msg = str(message or getattr(event, _afd('XbblEXUtmA=='), "") or "")
    return (name, sid, msg)

def _x559c(event, scene=None) -> str:

    msg = str(getattr(event, _afd('XbblEXUtmA=='), "") or _afd('1loxirXGGAbM+3E9'))
    cid = str(getattr(event, _afd('U7LkBksjmQ=='), "") or "")
    nid = str(getattr(event, _afd('XrzyB0sjmQ=='), "") or "")
    port = str(getattr(event, _afd('Wb3mF2AVje4EZg=='), "") or "")

    if not cid and nid:
        cid = _x3ab5(scene, nid)
    label = _id_label(nid, cid)
    if label and port:
        return f"出错位置：{label}（入口：{port}）\n原因：{msg}"
    if label:
        return f"出错位置：{label}\n原因：{msg}"
    return f"出错原因：{msg}"

def _x5171(nid: str, cid: str, port: str, _issue) -> str:
    label = _id_label(nid, cid) or _afd('Dw==')
    if port:
        m = _xd541.match(port)
        if m:
            idx = int(m.group(1))
            return (
                f"出错位置：组合/顺序卡片 {label} → 第 {idx} 个成员\n"
                f"原因：该成员勾选了「使用传入参数」但是没有参数数据源，"
                f"请把成员参数端口（{port}）连上一条参数线"
            )
        return (
            f"出错位置：{label}\n"
            f"原因：该卡片勾选了「使用传入参数」但是没有参数数据源，"
            f"请把「{port}」端口连上一条参数线"
        )
    return (
        f"出错位置：{label}\n"
        f"原因：该卡片勾选了「使用传入参数」但是没有参数数据源"
    )

def _x4b61(nid: str, cid: str, port: str, issue) -> str:
    raw = str(getattr(issue, _afd('XbblEXUtmA=='), "") or "")
    allowed_items: list[str] = []
    m = re.search(_afd('Ub/6DWMvmbsqYc/4Qd1x1qQerJZqRqo='), raw)
    if m:

        for item in re.findall(_afd('F/vNPDMX1qhRbrmGMq501Noe2pQfOA=='), m.group(1)):
            allowed_items.append(item[0] or item[1])
    label = _id_label(nid, cid) or _afd('Dw==')
    container = ""
    if _afd('2XIsh67F') in raw:
        container = _afd('2XIsh67F')
    elif _afd('12gSh4TC') in raw:
        container = _afd('12gSh4TC')
    if allowed_items and container:
        allowed_str = _afd('01MX').join(allowed_items)
        return (
            f"出错位置：{container}卡片 {label}\n"
            f"原因：有不允许的成员类型（允许的类型：{allowed_str}）"
        )
    return f"出错位置：组合/顺序卡片 {label}，原因：有不允许的成员类型"

_x9643 = {
    _afd('Wb3i'): _afd('1kYihIH6'),
    _afd('Vrr4C2Av'): _afd('1k8fi43aGhvy9HAU/1i9'),
    _afd('Xrz4T3ovmuACe5PBOpxE/A=='): _afd('2U4IiqDVGxTC9HAU'),
    _afd('UfP4DXpnk+QRc5HNbJAK4ZY3'): _afd('2U4IiqDVGxTC9HAU'),
    _afd('Xrz4T3ovmuACe5PB'): _afd('2U4IiqDVGxTG'),
}

def _x4d46(nid: str, cid: str, port: str, issue) -> str:
    raw = str(getattr(issue, _afd('XbblEXUtmA=='), "") or "")
    m = _xcceb.match(raw)
    label = _id_label(nid, cid) or _afd('Dw==')
    if m:
        _nid, field, requirement, value = m.groups()
        zh_req = _x9643.get(requirement.strip(), requirement)
        return (
            f"出错位置：{label}\n"
            f"原因：字段「{field}」必须是 {zh_req}，"
            f"当前值是 {value}，请重新设置"
        )
    return f"出错位置：{label}，原因：数字参数设置有问题（{raw}）"

_xd116 = {
    _afd('Wb3gA3gjmd4FfITUaZ1F/A=='): lambda nid, cid, port, i: (
        _afd('1WQzhqnWGzT39HAU/HiEblj/FAHM/0vo1WsujajGGxbW9FYx8kq6YFnPHgHY8ljd2VQbhIL6Gwjl91kk/GOtbEP1FDvO8lj/1GsWhLjr')
    ),
    _afd('Wb3gA3gjmd4YfYHBRZxO'): lambda nid, cid, port, i: (
        _afd('1WQzhqnWGzT3+2Io/GmjbXXiFjTE/UvQ1WMHh4DlGTn29Vky/3qdZ0TPGRL0/3/K1l0fhIjDFBbY+0c8/W+ubXXiFjTE/2fk2VQbirvf')
    ),
    _afd('VKbmDn0pnPUTTYvLfpB14Zw='): lambda nid, cid, port, i: (
        f"工作流里有两张卡片的编号重复（编号：{_id_label(nid, cid) or '?'}），请重新打开文件"
    ),
    _afd('XbrlEX0kmt4YfYHBRYFT+J0='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：缺少类型信息，无法识别"
    ),
    _afd('Rb39DHs9k94YfYHBRYFT+J0='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：类型不在支持列表中"
    ),
    _afd('XbrlEX0kmt4FZoTWbqpE55wm'): lambda nid, cid, port, i: (
        _afd('1WQzhqnWGzT39l0J/UmQbUjSEj3P/2fF1VIKgZTHGAzX9Wwj9UmmYFf0Fwr4/33K1GsWhqzgGBH492Mp8kq6YFnP')
    ),
    _afd('Xab6Fn06keQpYZHFaIF15pcnlM4='): lambda nid, cid, port, i: (
        _afd('1WQzhqnWGzT3+2Io/GmjbVzZFQXp+Xfm1UM5h5XWHgH792gF/XytZ0TPFDLp8nTX1GwLhYHTGTn29l0O9UmmYFf0FDXj/Hnj1XcMhqnTGhvy')
    ),
    _afd('XbL6BHs4kOQSTYDAfZA='): lambda nid, cid, port, i: (
        _afd('1k8fhqzKGxzX+lo6/U+Vbm3zFzDt/FfW1W8ZhIjDFS7Z/Vko8lqdbXDjGCTn8kjz1k43iqvUGjvJ93Uq83Knbm7zGQLd/HnP')
    ),
    _afd('VKbmDn0pnPUTTYDAfZA='): lambda nid, cid, port, i: (
        f"存在重复的连线（{port or '?'}），已自动忽略"
    ),
    _afd('Rb39DHs9k94FfZDWeZB15pcnlA=='): lambda nid, cid, port, i: (
        f"有一条连线的起点找不到对应卡片（编号：{_id_label(nid, cid) or '?'}），请检查工作流"
    ),
    _afd('Rb39DHs9k94Cc5fDf4F15pcnlA=='): lambda nid, cid, port, i: (
        f"有一条连线的终点找不到对应卡片（编号：{_id_label(nid, cid) or '?'}），请检查工作流"
    ),
    _afd('Rb39DHs9k94FfZDWeZB1+JcxhQ=='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：没有名为「{port}」的输出端口，连线无效"
    ),
    _afd('Rb39DHs9k94Cc5fDf4F1+JcxhQ=='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：没有名为「{port}」的输入端口，连线无效"
    ),
    _afd('QLzkFksjk+IZf5XFbpxI5J0='): lambda nid, cid, port, i: (
        _afd('1k8fhqzKGxzX+lo6/U+VbEDnFhbs/W3u13g5h5vpGjDN93sv/k2nbX3/FBP69Uvi1G0dh7LIGwv89GsD/32cb0L8FC/P/3jo1kYmha71Gw/T93kM/k+sbEDDGQj09Uvj328airv9GyL29HoB')
    ),
    _afd('XbrlEX0kmt4Gc5fFd6pP7J8m'): _x5171,
    _afd('Xab6Fn0Vju4DYIbBRZFL/Jk='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：「{port}」端口只能连一个参数数据源，请只保留一条"
    ),
    _afd('XrzJEWArj/UpcYrKbodF5Kcmldom'): lambda nid, cid, port, i: (
        _afd('01Mah4TlGADq8WUp/3iLb3HEFifH+Xfm1UM5h57iHgH79U4L/3qJbUfGGBz48kj01VQshqzKGxzX9GsD/32cb0L8HgHP/2fM1VsPh6PvGTzq9FAl/GKKbkvWFC3s/33C')
    ),
    _afd('U7z4FmYlkd4Va4bIfw=='): lambda nid, cid, port, i: (
        _afd('1l0xh5z8GzT391gG/H26bELFFxD4/0nA1105jajGGDbT9lg4/ECrbETZFQXD/Wze2GQHhqzBGA/N92Q4/k2nbEDIFyDm9Uvx2HwhhLfKGx7T9GsD/32cb0L8FyXs/2fM1k8fhZrl')
    ),
    _afd('VLLiA0sphOIadw=='): lambda nid, cid, port, i: (
        _afd('1VwUhIH6FT7o9V8b/0iIbnDTFQfF/FrR1W08hZrlEj3t+koT/FaqbmfmFDLB/GLa2GwIhJrv')
    ),
    _afd('RaDzEUs6nPMXf7rTc4FC5403rs0saIM='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：勾选了「使用传入参数」，但卡片本身没有参数输入端口可连，请取消勾选"
    ),
    _afd('Wb3gA3gjmd4bd4jGf4dZ'): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：成员数据格式异常"
    ),
    _afd('Wb3gA3gjmd4bd4jGf4d1+503hdQtfYQ='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：成员设置数据格式异常"
    ),
    _afd('Vb7mFm0VkOQbcIDWaQ=='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片必须至少添加一个成员才能运行"
    ),
    _afd('Xbb7AHE4ou0TfILQcqpH4YsukMkgcg=='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片成员数量与设置数量不一致"
    ),
    _afd('Wb3gA3gjmd4bd4jGf4d1/JE3ndg='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片里有成员名称为空"
    ),
    _afd('Rb39DHs9k94bd4jGf4d1/IEzlA=='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片里有成员类型无法识别"
    ),
    _afd('Wb3gA3gjmd4bd4jGf4d1+503hdQtfYQ1Vb3iEG0='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：组合/顺序卡片里有成员设置格式异常"
    ),
    _afd('Wb3gA3gjmd4bd4jGf4d1/IEzlOIldYU1U7z4FnUjk+QE'): _x4b61,
    _afd('Wb3gA3gjmd4Ec4vAdZh17J0vkMQcaJYEV7Y='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：延迟卡片「最小值」必须小于等于「最大值」，请调整"
    ),
    _afd('Wb3gA3gjmd4Sd4nFY6pH55wm'): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：延迟卡片延迟模式设置异常"
    ),
    _afd('Wb3gA3gjmd4Ed4nFY6pa6YoinM4='): lambda nid, cid, port, i: (
        f"出错位置：{_id_label(nid, cid) or '?'}，原因：中转卡片参数设置异常"
    ),
    _afd('Wb3gA3gjmd4ffJH7apRY6ZU='): _x4d46,
}
