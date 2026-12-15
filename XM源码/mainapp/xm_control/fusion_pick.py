"""Share the original-pixel editor between property fields and window-specific tools."""
from copy import deepcopy
from dataclasses import replace
from PySide6.QtCore import QTimer

from mainapp.script_engine import capture_profile as profiles, stability
from . import frames
from .fusion_capture import local_source
from .fusion_fields import action


def coordinates(value,length):
    try:
        if isinstance(value,str):
            value=value.replace("，",",").split(",")
        if len(value)==length:
            return tuple(map(int,value))
    except (ValueError,TypeError):
        pass
    return ()


def choose(shell,params,kind,title,receive,*,mode="area",initial=(),limit=(),bind=True):
    """No binding or parameter is written until the very last confirmation."""
    def open_sample(source,frame=None,fresh=False):
        data={}
        if bind and (fresh or not params.get("绑定目标窗口") and params.get("窗口来源")!="工作流"):
            if kind in ("鼠标","键盘","图片","OCR","颜色") and not fresh and shell.host.scene.workflow_settings.get("capture_default"):
                data={"窗口来源":"工作流","绑定目标窗口":False}
            else:
                data={"绑定目标窗口":True,"目标窗口":source.native()}
                if kind in ("鼠标","键盘","图片","OCR","颜色"):
                    data["窗口来源"]="独立窗口"
        area=source.region or (0,0,*source.size)
        if limit:
            area=profiles.rectangle(limit,area)
        def use(sample,value):
            return receive(sample,value,source,data)
        point=mode in ("point","color")
        return shell.open("pixels",frame=frame,source=replace(source,region=tuple(area)),bounds=area,title=title,
                          mode=mode,region=() if point else coordinates(initial,4),
                          point=coordinates(initial,2) if point else (),accept=use,
                          apply_text="选取并绑定" if data.get("目标窗口") else "选取并跟随" if data else "确认选取")
    source=local_source(shell,params)
    if source:
        return open_sample(source)
    owner=shell.pages.currentWidget()
    def selected(frame,source):
        # WindowPage returns to the original editor before the nested picker is shown.
        def open_next():
            if owner is shell.pages.currentWidget():
                try:
                    open_sample(source,frame,True)
                except (ValueError,TypeError,KeyError,OSError) as exc:
                    shell.message(str(exc))
        QTimer.singleShot(0,owner,open_next)
    return shell.open("window",receiver=selected,confirm_text="下一步")


def edit_value(panel,values,key,sample,value,source):
    if key in ("region","ignore"):
        region=list(value) if key=="region" else values.get("region")
        masks=list(values.get("ignore") or [])
        if key=="ignore":
            masks.append(list(value))
        stability.area(region,masks)
        return {key:region if key=="region" else masks}
    if key=="色值":
        return {key:sample.rgb(*value)}
    if key=="图片列表":
        items=deepcopy(values.get(key) or [])
        if len(items)>=frames.MAX_TEMPLATES:
            raise ValueError(f"最多添加 {frames.MAX_TEMPLATES} 张模板")
        desc,raw=frames.crop_template(sample,value,"条件模板")
        item=frames.save_template(panel.editor.controls.root,desc,raw)["template"]
        items.append(dict(item,client_rect=list(value)))
        return {key:items}
    if key=="offset":
        x,y,w,h=value
        if min(w,h)<24:
            raise ValueError("小地图宽高至少需要 24 像素")
        screen=source.validate()["client_rect"]
        rect=dict(x=screen[0]+x,y=screen[1]+y,w=w,h=h)
        return dict(offset=list(value),rect=rect,region=rect,follow_window=True)
    out={key:",".join(map(str,value))}
    if key=="图片范围":
        out["图片范围坐标系"]="客户区"
    return out


def pick_field(form,key,title,mode="area"):
    panel=form.panel
    if not panel.current() or not panel.finish():
        return
    params=deepcopy(panel.params())
    branch=form.prefix.rstrip(".")
    current=(params.get(branch) or {}) if branch else params
    member,node=panel.member,panel.node
    def receive(sample,value,source,binding):
        if (not panel.current() or panel.node is not node or panel.member!=member or panel.params()!=params):
            raise ValueError("卡片或成员已变更，请重新打开")
        edits=edit_value(panel,current,key,sample,value,source)
        if branch:
            edits={branch:{**current,**edits}}
        return panel.change({**binding,**edits},rebuild=True)
    try:
        limit=current.get("region") if key=="ignore" else ()
        if key=="ignore" and not limit:
            raise ValueError("请先框选检测区域，再添加忽略区域")
        initial=current.get(key) if key not in ("ignore","图片列表","色值") else ()
        return choose(panel.shell,params,panel.card_type,title,receive,mode=mode,initial=initial,
                      limit=limit,bind=key not in ("图片列表","色值"))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        panel.message(str(exc))


def picker(form,key,title,mode="area"):
    glyph={"point":"crosshair","color":"pipette"}.get(mode,"crop")
    button=action(form.body,title,lambda:pick_field(form,key,title,mode),glyph,"outline",
                  "在原图中选取，可用方向键微调。确认后才写入卡片。")
    form.controls[form.prefix+key+".pick"]=button
    return form.add(button)
