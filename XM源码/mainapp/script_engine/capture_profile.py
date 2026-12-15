"""Resolve a workflow capture default without changing the source graph or local bindings.

All stored points, crop bounds and recognition rectangles use physical client coordinates.
Only an image presented to a user is translated to a local origin.
"""
from collections.abc import Mapping
from copy import deepcopy

VISION = ("图片","OCR","颜色")
TARGET_KEYS = ("hwnd","pid","title","class_name","process_path")
WINDOW_MODES = ("工作流","独立窗口","原设置")
REGION_MODES = ("跟随捕获","自定义区域","按点取色","使用上一步结果")


def rectangle(value, bounds=None):
    if isinstance(value,str):
        try:
            value=[int(n) for n in value.replace("，",",").split(",")]
        except ValueError:
            value=None
    if (not isinstance(value,(tuple,list)) or len(value)!=4 or
            any(type(v) is not int or v<0 or v>16384 for v in value) or not min(value[2:])):
        raise ValueError("请指定有效的 X、Y、宽度、高度。")
    x,y,w,h=value
    if bounds:
        l,t,r,b=bounds
        if x<l or y<t or x+w>l+r or y+h>t+b:
            raise ValueError("识别范围超出捕获区域，请选择跟随捕获或在选区内重新框选。")
    return tuple(value)


def normalize(entry):
    if (not isinstance(entry,Mapping) or any(type(entry.get(k)) is not int or
            not 0<entry[k]<(1<<63) for k in ("hwnd","pid")) or
            any(not isinstance(entry.get(k),str) or len(entry[k])>4096
                for k in ("title","class_name","process_path"))):
        raise ValueError("目标窗口信息无效，请重新绑定。")
    data=entry.get("xm_capture")
    if not isinstance(data,Mapping):
        raise ValueError("请为窗口指定捕获设置。")
    size,dpi=data.get("size"),data.get("dpi")
    if (not isinstance(size,(list,tuple)) or len(size)!=2
            or not all(type(n) is int and 0<n<=16384 for n in size)
            or size[0]*size[1]>16777216 or type(dpi) is not int or not 0<dpi<=1920):
        raise ValueError("请重新获取窗口尺寸与 DPI。")
    backend=data.get("preferred","")
    if backend not in ("","WGC","PrintWindow"):
        raise ValueError("不支持此采集方式。")
    rect=rectangle(data.get("region"),(0,0,*size))
    target={k:entry[k] for k in TARGET_KEYS}
    target["xm_capture"]=dict(size=list(size),dpi=dpi,preferred=backend,region=list(rect))
    return target


def window_mode(params):
    if "窗口来源" in params:
        return params["窗口来源"]
    if params.get("绑定目标窗口"):
        return "独立窗口"
    if params.get("识别范围坐标系")=="屏幕" or params.get("图片范围坐标系")=="屏幕":
        return "原设置"
    return "工作流"


def target(params,settings):
    mode=window_mode(params)
    if mode=="独立窗口":
        value=params.get("目标窗口")
        if not isinstance(value,Mapping):
            if "窗口来源" in params:
                raise ValueError("请指定卡片独立窗口。")
            return None
        return normalize(value) if "xm_capture" in value else None
    if mode=="工作流":
        value=settings.get("capture_default")
        if value is not None:
            return normalize(value)
    elif mode!="原设置":
        raise ValueError("窗口来源无效。")
    return None


def scope(kind, params):
    if kind=="OCR" and params.get("使用传入参数"):
        return "使用上一步结果"
    if "范围来源" in params:
        return params["范围来源"]
    if str(params.get("识别范围") or "").strip():
        return "自定义区域"
    if kind=="颜色" and (params.get("坐标") or params.get("识别坐标")):
        return "按点取色"
    return "跟随捕获"


def check_points(value,bounds):
    for pair in str(value or "").replace("丨","|").replace("｜","|").split("|"):
        if not pair.strip():
            continue
        try:
            x,y=(int(n) for n in pair.replace("，",",").split(","))
            rectangle((x,y,1,1),bounds)
        except (TypeError,ValueError):
            raise ValueError("取色点无效或超出捕获区域，请重新取色。") from None


def resolve(kind, params, settings):
    """Return effective card parameters for execution and offline checks.

    Unversioned workflows without a capture default retain classic behavior. Input
    devices only opt in explicitly so an existing screen action is never retargeted.
    """
    if kind in ("组合","顺序"):
        kinds,rows=params.get("成员"),params.get("成员设置")
        if not isinstance(kinds,list) or not isinstance(rows,list) or len(kinds)!=len(rows):
            return params
        effective=[resolve(k,row,settings) if k in (*VISION,"鼠标","键盘") and isinstance(row,Mapping) else row
                   for k,row in zip(kinds,rows)]
        if any(a is not b for a,b in zip(effective,rows)):
            return {**params,"成员设置":effective}
        return params
    if kind not in VISION and not (kind in ("鼠标","键盘") and "窗口来源" in params):
        return params
    entry=target(params,settings)
    if entry is None:
        if params.get("窗口来源")=="工作流" or params.get("范围来源")=="跟随捕获":
            raise ValueError("工作流尚未绑定窗口，请先选择窗口或更换范围来源。")
        return params
    p=deepcopy(dict(params))
    p.update(绑定目标窗口=True,目标窗口=entry)
    if kind not in VISION:
        return p
    bounds=entry["xm_capture"]["region"]
    which=scope(kind,p)
    if which=="按点取色" and kind=="颜色":
        check_points(p.get("坐标",p.get("识别坐标")),bounds)
        p.pop("识别范围",None)
    elif which=="使用上一步结果" and kind=="OCR" and p.get("使用传入参数"):
        pass
    elif which in ("自定义区域","跟随捕获"):
        if which=="自定义区域" and p.get("识别范围坐标系")=="屏幕":
            raise ValueError("原范围为屏幕坐标，请重新框选窗口内的识别区域。")
        area=rectangle(p.get("识别范围"),bounds) if which=="自定义区域" else bounds
        p["识别范围"]=",".join(map(str,area))
        if kind=="图片":
            p["识别范围坐标系"]="客户区"
    else:
        raise ValueError("范围来源与卡片类型不匹配。")
    return p


def guard_window(params, hwnd):
    """A stale binding must never fall back to a full screen grab or another process."""
    item=params.get("目标窗口")
    if not params.get("绑定目标窗口") or not isinstance(item,Mapping) or "xm_capture" not in item:
        return
    from .framehub import Unavailable
    from .services.shared import window_source
    checked=normalize(item)
    if not hwnd or hwnd!=checked["hwnd"]:
        raise Unavailable("原窗口已关闭或被替换，请重新绑定。")
    conf=checked["xm_capture"]
    try:
        window_source(checked,expected_size=conf["size"],expected_dpi=conf["dpi"])
    except (ValueError,OSError) as exc:
        raise Unavailable(str(exc)) from exc
