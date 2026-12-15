"""Typed card editors used by the main inspector and by composite member rows."""
from copy import copy,deepcopy
import json
import re
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget,QFileDialog,QSizePolicy
from mainapp.script_engine import contracts,stability,scenes
from .fusion_fields import action,fixed,compact
from .fusion_kit import select,text,row_layout,MUTED,RED,ellipsis
from .fusion_vision_fields import window_fields,FRONT,DRIVERS
from .fusion_pick import picker


def sub(form,key):
    branch=copy(form)
    branch.p=form.p.get(key,{}) or {}
    branch.prefix=form.prefix+key+"."
    def edit(values,*,remove=(),rebuild=False):
        data=deepcopy(form.panel.params().get(key,{}) or {})
        data.update(deepcopy(values))
        for field in remove:
            data.pop(field,None)
        return form.edit({key:data},rebuild=rebuild)
    branch.edit=edit
    return branch


def optional(f,key,title,hint=""):
    f.line(key,title,hint=hint,change=lambda raw:f.edit({key:raw.strip()}) if raw.strip() else f.edit({},remove=(key,)))


def entry(f,key,label,*,picture=False,directory=False,sound=False):
    f.line(key,label,hint="选择文件夹" if directory else "选择本地文件")
    def choose():
        where=str(f.panel.editor.controls.root)
        if directory:
            path=QFileDialog.getExistingDirectory(f.panel,label,where)
        else:
            ext="图片 (*.png *.jpg *.bmp)" if picture else "音频 (*.mp3 *.wav *.ogg *.flac)" if sound else "所有文件 (*)"
            path,_=QFileDialog.getOpenFileName(f.panel,label,where,ext)
        if path:
            f.edit({key:path},rebuild=True)
    f.add(action(f.body,"选择文件夹" if directory else "选择文件",choose,"folder","plain"))


def workspace(f,page,title):
    if f.panel.member is not None:
        return
    def go():
        if f.panel.current() and f.panel.finish():
            f.panel.shell.open(page,node=f.panel.node)
    control=action(f.body,title,go,"arrow-up-right","outline")
    f.controls["workspace"]=control
    f.add(control)


def legacy_window(f):
    bound=bool(f.p.get("绑定目标窗口"))
    entry=f.p.get("目标窗口") or {}
    name=entry.get("title") if bound and isinstance(entry,dict) else ""
    if name:
        f.hint("独立窗口 · "+name)
    def choose():
        def receive(frame,source):
            f.edit({"绑定目标窗口":True,"目标窗口":source.native()},rebuild=True)
        if f.panel.finish():
            f.panel.shell.open("window",receiver=receive,confirm_text="用于此卡片")
    buttons=[("更换窗口" if bound else "指定独立窗口",choose,"monitor")]
    if bound:
        buttons.append(("取消指定",lambda:f.edit({"绑定目标窗口":False},remove=("目标窗口",),rebuild=True),"","plain"))
    f.buttons(*buttons)


def extras(f,kind):
    if kind in contracts.BINDABLE and f.panel.member is None:
        f.group("变量绑定")
        def bind(key,raw):
            data=dict(f.panel.params().get("bindings",{}))
            if raw.strip():
                try:
                    scenes.identifier(raw.strip(),"变量名")
                except ValueError as exc:
                    f.panel.message(str(exc))
                    return False
                data[key]=raw.strip()
            else:
                data.pop(key,None)
            return f.edit({"bindings":data}) if data else f.edit({},remove=("bindings",))
        for name in contracts.BINDABLE[kind]:
            f.line("bindings."+name,name,value=f.p.get("bindings",{}).get(name,""),hint="变量名，留空用固定值",
                   change=lambda v,key=name:bind(key,v))
    if kind in ("返回","中转","延迟","系统","启停") or f.panel.member is not None:
        return
    f.group("循环设置")
    f.flag("循环设置","配置循环",value=bool(f.p.get("循环设置")),
           change=lambda on:f.edit({"循环设置":{"方式":"次数","值":1,"强制":False}},rebuild=True) if on else
                               f.edit({},remove=("循环设置",),rebuild=True))
    if f.p.get("循环设置"):
        loop=sub(f,"循环设置")
        loop.choice("方式","次数 时长",rebuild=True)
        count=loop.p.get("方式","次数")=="次数"
        loop.number("值",1,999999 if count else 86400,1,"上限",suffix=" 次" if count else " 秒")
        loop.flag("强制","强制循环")
        nodes=[("无","")]+[(f"#{n.node_id} · {n._display_name or n.spec.name}",str(n.node_id))
                              for n in f.panel.host.scene.nodes.values() if n.spec.name in ("图片","OCR","颜色","组合")]
        end=loop.p.get("终止") or {}
        def stop(key):
            if key:
                return loop.edit({"终止":{"启用":True,"节点":key,"名称":dict((n,t) for t,n in nodes)[key]}})
            return loop.edit({},remove=("终止",))
        f.choice("终止",nodes,"终止条件",value=str(end.get("节点","")) if end.get("启用") else "",change=stop)


def wait_fields(f):
    f.choice("mode",[(v,k) for k,v in stability.MODES.items()],"等待方式",rebuild=True)
    if f.p.get("mode") in ("visible","gone_then_stable") or f.p.get("target_node"):
        nodes=[("选择识别卡",0)]+[(f"#{n.node_id} · {n._display_name or n.spec.name}",n.node_id)
                for n in f.panel.host.scene.nodes.values() if n.spec.name in ("图片","颜色","OCR")]
        f.choice("target_node",nodes,"目标卡片",change=lambda i:f.edit({"target_node":i}) if i else f.edit({},remove=("target_node",)))
    for key,label in (("region","检测区域"),("ignore","忽略区域")):
        data=f.p.get(key) or []
        values=[data] if key=="region" and data else data
        raw=" | ".join(",".join(map(str,v)) for v in values)
        def area(value,k=key):
            try:
                result=[]
                for group in re.split("[|丨｜]",value.strip()) if value.strip() else []:
                    parts=[int(n) for n in group.replace("，",",").split(",")]
                    stability._box(parts,"区域")
                    result.append(parts)
                if k=="region" and len(result)!=1:
                    raise ValueError()
            except (ValueError,TypeError):
                f.panel.message("请填写 X,Y,宽,高，多个忽略区域用 | 分开")
                return False
            return f.edit({k:result[0] if k=="region" else result})
        f.line(key,label,value=raw,hint="X,Y,宽,高",change=area)
        picker(f,key,"框选检测区域" if key=="region" else "添加忽略区域")
    for key,label in (("confirm_frames","连续确认"),("interval_ms","采样间隔"),("timeout_ms","超时"),
                      ("hold_ms","保持时长"),("pixel_threshold","像素阈值")):
        f.number(key,*stability.RANGES[key],label,suffix=" ms" if key.endswith("_ms") else "")
    f.number("change_threshold",.0001,1,.05,"变化比例",real=True)
    f.number("stable_threshold",.0001,.9999,.02,"稳定比例",real=True)
    f.choice("识别模式",FRONT)


def device(f,kind):
    mouse=kind=="鼠标"
    if mouse:
        f.choice("执行方式","单击 双击 按住 松开 移动 左右视角 上下视角",rebuild=True)
        mode=f.p.get("执行方式","单击")
        if mode in ("上下视角","左右视角"):
            f.number("平移像素",-20000,20000,0)
            f.number("抖动像素",0,20000,0)
            f.choice("转动模式","平滑移动 闪现")
            f.number("平移速度",1,1000,60)
            f.flag("按住左键")
            f.flag("按住右键")
        else:
            if mode!="移动":
                f.choice("按键","左键 右键 中键 前进键 后退键 上滚轮 下滚轮 Ctrl+左键 Ctrl+右键 Shift+左键 Shift+右键 Alt+左键 Alt+右键")
            f.flag("使用传入参数","使用上一步坐标",rebuild=True)
            if not f.p.get("使用传入参数"):
                f.line("移动坐标",hint="X,Y")
                picker(f,"移动坐标","从画面取点","point")
            f.choice("移动方式","闪现 平滑",rebuild=True)
            if f.p.get("移动方式")=="平滑":
                f.number("移动平滑度",1,1000,60)
                f.flag("随机轨迹")
    else:
        f.choice("按键类型","单一按键 组合按键 输入文本",rebuild=True)
        if f.p.get("按键类型")=="输入文本":
            f.flag("使用传入参数","使用上一步文本",rebuild=True)
            if not f.p.get("使用传入参数"):
                f.line("文本","输入内容",multiline=True,stack=True)
        else:
            f.line("按键",hint="Ctrl+C" if f.p.get("按键类型")=="组合按键" else "例如 F")
            f.choice("执行方式","单击 双击 按住 松开")
    f.choice("输入模式",FRONT,rebuild=True)
    if f.p.get("输入模式")=="后台模式":
        f.choice("后台注入模式",list(zip(("顶层窗口","子窗口","同步","激活","原始输入","两种方式"),
                                             ("top","child","sync","active","raw","both"))),"后台方式")
    else:
        f.choice("注入模型",DRIVERS,"输入方式")
    window_fields(f)
    if mouse:
        workspace(f,"properties","查看坐标与动作预览")
    f.group("高级设置")
    for key,title in ((("延迟" if mouse else "延迟ms"),"动作延迟"),("延迟抖动ms","延迟抖动"),
                      ("长按时长" if mouse else "执行时长","按键时长"),("GCD时长","公共间隔")):
        f.number(key,0,500 if key=="延迟抖动ms" else 1000000000 if mouse else 10000000,0,title,
                 string=not mouse,suffix=" ms")
    if mouse:
        for axis in "XY":
            for what in ("最小值","最大值"):
                f.number(axis+"轴偏移"+what,-1000000000,1000000000,0,axis+" 偏移"+what)
    f.group("动作后等待")
    def wait(on):
        if not on:
            return f.edit({},remove=("post_wait",),rebuild=True)
        default=f.panel.host.scene.workflow_settings.get("capture_default") or {}
        region=default.get("xm_capture",{}).get("region")
        return f.edit({"post_wait":{"region":region or [0,0,320,240]}},rebuild=True)
    f.flag("post_wait","等待画面稳定",value=bool(f.p.get("post_wait")),change=wait)
    if f.p.get("post_wait"):
        wait_fields(sub(f,"post_wait"))


def trigger(f):
    f.choice("启停控制","直接启动 热键控制",rebuild=True)
    if f.p.get("启停控制")=="热键控制":
        f.choice("启停模式","点击 按住")
        f.choice("启停热键","左键 右键 中键 前侧键 后侧键 键盘单键 键盘组合键",rebuild=True)
        if f.p.get("启停热键") in ("键盘单键","键盘组合键"):
            f.line("启停按键",hint="例如 F8 或 Ctrl+F8")
    else:
        f.hint("从这里开始执行。点击顶部的运行按钮启动工作流。")


def delay(f):
    def mode(value):
        return f.edit({"延迟模式":value,"使用传入参数":value=="参数延迟"},rebuild=True)
    f.choice("延迟模式","固定延迟 随机延迟 指定时间 参数延迟",change=mode)
    which=f.p.get("延迟模式","固定延迟")
    if which=="指定时间":
        f.line("目标时间",hint="HH:mm:ss")
    elif which=="随机延迟":
        f.number("抖动最小值",0,1000000000,0,"最短等待",suffix=" ms")
        f.number("抖动最大值",0,1000000000,0,"最长等待",suffix=" ms")
    elif which=="参数延迟":
        f.number("备用时长",0,1000000000,0,suffix=" ms")
        f.hint("使用上一步传入的时长，未传入时使用备用时长。")
    else:
        f.number("时长",0,1000000000,0,"等待时长",suffix=" ms")


def relay(f):
    choices={"范围":["范围重塑"],"坐标":["坐标偏移"],"文本":["文本前缀","文本后缀","时间转换"],"数值":["算式计算"]}
    def select_kind(value):
        return f.edit({"传入参数类型":value,"数据处理方式":choices[value][0]},rebuild=True)
    f.choice("传入参数类型",list(choices),"参数类型",change=select_kind)
    options=choices.get(f.p.get("传入参数类型","范围"),["范围重塑"])
    f.choice("数据处理方式",options,"处理方式",rebuild=True)
    mode=f.p.get("数据处理方式",options[0])
    if mode=="坐标偏移":
        for axis in "XY":
            f.number(axis+"轴偏移",-1000000000,1000000000,0,string=True)
    elif mode=="范围重塑":
        f.choice("范围重塑方式","范围上移 范围下移 范围左移 范围右移 宽度减少 宽度增加 高度减少 高度增加","调整方向")
        f.number("处理值",-1000000000,1000000000,0,"调整值",string=True)
    elif mode=="算式计算":
        f.line("计算算式",hint="例如 (x+10)/2")
    elif mode=="时间转换":
        f.choice("时间规则","倒计时 正常时间")
    else:
        f.line(mode)


def system(f):
    f.choice("操作类型","打开程序 结束进程 关机 重启 构建计时器 语音播报",rebuild=True)
    mode=f.p.get("操作类型","打开程序")
    if mode=="打开程序":
        entry(f,"程序路径","程序路径")
    elif mode=="结束进程":
        f.line("结束程序","进程名",hint="程序的完整文件名")
    elif mode=="语音播报":
        entry(f,"音频文件","音频文件",sound=True)
    elif mode=="构建计时器":
        f.choice("计时方式","倒计时 正计时")
        f.number("计时时长",1,86400,60,suffix=" 秒")
        f.flag("到时连出",rebuild=True)
        if f.p.get("到时连出"):
            f.number("连出秒",1,86400,1,"连出时间",suffix=" 秒")
        f.flag("提示音播报",rebuild=True)
        if f.p.get("提示音播报"):
            entry(f,"提示音文件","提示音文件",sound=True)
            f.number("提示音提前秒",1,3600,1,"提前播报",suffix=" 秒")
        f.group("高级设置")
        f.choice("屏幕位置","正中 自定义位置",rebuild=True)
        if f.p.get("屏幕位置")=="自定义位置":
            for axis in "XY":
                f.number("位置"+axis,0,99999,0)
        f.number("大小宽",80,4000,280,"宽度")
        f.number("大小高",40,2000,110,"高度")
        f.choice("字体粗细","常规 加粗")
        for k in ("字体颜色","背景颜色","边框颜色"):
            f.line(k,hint="例如 #FFFFFF")
        f.number("背景透明度",0,100,80,suffix=" %")
        f.number("边框粗细",0,20,1)
    else:
        f.hint("工作流运行到该卡片时会执行"+mode+"。",RED)


def tracking(f):
    f.choice("侦测模式","变化侦测 方向侦测",rebuild=True)
    direction=f.p.get("侦测模式")=="方向侦测"
    f.choice("侦测类型","图片 颜色 文字 YOLO",rebuild=True)
    kind=f.p.get("侦测类型","图片")
    f.line("识别范围",hint="X,Y,宽,高")
    picker(f,"识别范围","框选识别范围")
    if direction:
        f.choice("判定方向","向左 向右 向上 向下",default="向右")
        f.number("最小位移px",0,200,4,"最小位移",suffix=" px")
    else:
        f.choice("目标状态","新状态 目标消失 出现",rebuild=True)
    state=f.p.get("目标状态","新状态")
    for key in ("基础条件","目标条件"):
        if key=="基础条件" and (direction or state in ("出现","目标出现")) or key=="目标条件" and state=="目标消失":
            continue
        f.group(key,True)
        b=sub(f,key)
        if kind=="文字":
            b.choice("判断模式","包含 等于 大于 小于 大于等于 小于等于","判断方式")
            b.line("识别文本")
        elif kind=="颜色":
            b.line("色值",hint="#FFFFFF")
            picker(b,"色值","从画面取色","color")
            for color in "RGB":
                b.number(color+"容差",0,255,0)
        elif kind=="图片":
            templates(b)
        else:
            b.line("YOLO模型","模型名称")
            b.line("YOLO目标类别","目标类别",value="，".join(b.p.get("YOLO目标类别",[])),
                   change=lambda raw,part=b:part.edit({"YOLO目标类别":split_names(raw)}))
            b.number("YOLO置信度",5,90,25,"置信度",suffix=" %")
        b.flag("反向判断")
    f.group("高级设置")
    f.choice("识别模式",FRONT)
    legacy_window(f)
    f.line("批量截图范围","截图范围",hint="X,Y,宽,高")
    picker(f,"批量截图范围","框选截图范围")
    f.choice("轮询间隔ms",[(str(n)+" ms",n) for n in (50,100,200,500)],"检测间隔",200)
    f.number("确认帧数",1,10,3)
    f.choice("超时模式","无限 限时",rebuild=True)
    if f.p.get("超时模式")=="限时":
        f.number("超时秒数",1,36000,60,"超时",suffix=" 秒")
    f.flag("输出中心坐标")


def split_names(value):
    return [s.strip() for s in re.split("[,，]",value) if s.strip()]


def templates(f):
    from . import frames
    from .fusion_capture import load_frame
    items=f.p.get("图片列表") or []
    def add():
        try:
            frame=load_frame(f.panel)
            if not frame:
                return
            template=frames.save_template(f.panel.editor.controls.root,*frames.crop_template(frame,frame.rect,"条件模板"))
            f.edit({"图片列表":[*items,template["template"]]},rebuild=True)
        except (ValueError,OSError,RuntimeError) as exc:
            f.panel.message(str(exc))
    for i,item in enumerate(items):
        def adjust(value,index=i):
            latest=deepcopy(f.panel.params().get(f.prefix[:-1],{}).get("图片列表") or [])
            latest[index]["name"]=f.panel.parts(latest[index])[0]+f"-{value}"
            return f.edit({"图片列表":latest})
        name,threshold=f.panel.parts(item)
        f.hint(name)
        f.number("相似度"+str(i),1,100,90,"相似度",suffix=" %",value=threshold,change=adjust)
        f.add(action(f.body,"移除模板",lambda n=i:f.edit({"图片列表":items[:n]+items[n+1:]},rebuild=True),"minus","plain"))
    f.add(action(f.body,"导入模板",add,"image"))
    picker(f,"图片列表","截取模板")


def recording(f):
    from mainapp.script_engine.services.pathfinding import PARAM_KIND,CARD_KIND,is_pathfinding_card
    path=is_pathfinding_card(f.p)
    f.choice(PARAM_KIND,["键鼠录制",CARD_KIND],"录制类型",value=CARD_KIND if path else "键鼠录制",rebuild=True)
    f.line("录制数据名","录制名称")
    if path:
        workspace(f,"routes","编辑地图与路线")
    else:
        workspace(f,"actions","编辑录制与回放")
    legacy_window(f)
    f.group("高级设置")
    if not path:
        conf=sub(f,"录制配置")
        conf.choice("mode",["键盘 + 鼠标","仅键盘","仅鼠标"],"录制模式")
        def scope(value):
            return conf.edit({"scope":value,"coord":"相对窗口" if value=="绑定窗口" else "相对屏幕"},rebuild=True)
        conf.choice("scope","绑定窗口 屏幕全局","录制范围",change=scope)
        conf.hint("坐标模式 · "+("相对窗口" if conf.p.get("scope","绑定窗口")=="绑定窗口" else "相对屏幕"))
        def input_mode(value):
            data=deepcopy(f.panel.params().get("录制配置") or {})
            data["inject_mode"]=value
            return f.edit({"录制配置":data,"注入模型":value})
        conf.choice("inject_mode",DRIVERS,"输入方式",f.p.get("注入模型","普通键鼠"),change=input_mode)
        conf.number("interval_ms",0,10000,10,"采样间隔",suffix=" ms")
        for key,label,d in (("filter_move","过滤移动",False),("record_wheel","记录滚轮",True),
                            ("record_mod","记录组合键",True),("auto_pause_focuslost","失焦暂停",True),
                            ("beep","提示音",True),("hide_on_record","录制时隐藏",True)):
            conf.flag(key,label,d)
        return
    entry(f,"寻路录制路径","路线文件")
    entry(f,"寻路大地图路径","大地图",picture=True)
    entry(f,"寻路图标模板","图标模板",picture=True)
    entry(f,"寻路图标360目录","图标目录",directory=True)
    arrows=sub(f,"寻路图标四向")
    for angle in (0,90,180,270):
        arrows.line(str(angle),str(angle)+"° 图标")
    f.group("录制与按键")
    cfg=sub(f,"寻路录制配置")
    cfg.flag("follow_window","跟随窗口")
    cfg.choice("capture_shape",[("圆形","circle"),("矩形","rect")],"采集形状")
    cfg.flag("mini_transparent","半透明小地图",True)
    cfg.choice("fps",[(str(n),n) for n in (5,10,15)],"每秒帧数",10)
    picker(cfg,"offset","框选小地图")
    for key in ("region","rect","offset","nav_disc"):
        def coords(raw,field=key):
            if not raw.strip():
                return cfg.edit({},remove=(field,))
            try:
                value=json.loads(raw)
                if field=="offset":
                    if not isinstance(value,list) or any(type(i) is not int for i in value):
                        raise ValueError()
                elif not isinstance(value,dict):
                    raise ValueError()
            except ValueError:
                f.panel.message("请检查坐标格式")
                return False
            return cfg.edit({field:value})
        cfg.line(key,{"region":"采集区域","rect":"小地图区域","offset":"相对偏移","nav_disc":"导航盘参数"}[key],
                 value=json.dumps(cfg.p[key],ensure_ascii=False) if key in cfg.p else "",change=coords,
                 hint="[X,Y,宽,高]" if key=="offset" else "由地图工具设置")
    keys=sub(f,"寻路按键配置")
    for key,default in zip(("前","后","左","右","加速"),("W","S","A","D","SHIFT")):
        keys.line(key,key+"键",default)
    keys.flag("自动加速")
    navigation(f)


def navigation(f):
    f.group("移动与转向")
    opts=sub(f,"寻路设定")
    opts.choice("move_mode",[("3D（转镜头 + 前进键）","3d"),("2D（点哪走哪）","2d")],"移动方式","3d",rebuild=True)
    if opts.p.get("move_mode","3d")=="2d":
        opts.choice("steer_2d",[("点击游戏画面","click"),("按住左键","hold"),("只移动指针","cursor"),("键盘八向","keys8")],"引导方式","click")
        opts.number("aim2d_frac",-1000000,1000000,1,"鼠标距离比例",real=True)
        opts.number("click_hold_s",-1000000,1000000,0.06,"单击按住时长",real=True)
        opts.number("click_every_s",-1000000,1000000,0,"定时点击间隔",real=True)
        opts.flag("click_stop_on_finish","收车时踩停",True)
    else:
        opts.choice("turn_mode",[("转向键","keys"),("鼠标转向","mouse")],"转向方式","mouse")
        opts.number("turn_dead_zone_deg",-1000000,1000000,3,"转向死区",real=True)
        opts.number("turn_rate_deg_s",-1000000,1000000,180,"转向速率先验",real=True)
        opts.flag("turn_invert","左右反转",False)
        opts.number("mouse_deg_per_px",-1000000,1000000,0.3,"鼠标灵敏度",real=True)
        opts.number("mouse_max_deg",-1000000,1000000,90,"单次移动上限",real=True)
        opts.choice("pan_mode",[("不按住","none"),("按住右键转向","rmb"),("按住左键转向","lmb"),("按住中键转向","mmb")],"视角旋转键","none")
    f.group("到达判定")
    opts=sub(f,"寻路设定")
    opts.number("fwd_duty",-1000000,1000000,1,"前进占空比",real=True)
    opts.number("arrive_radius_px",-1000000,1000000,3,"收尾半径",real=True)
    opts.number("arrive_touch_px",-1000000,1000000,1,"「贴上」容差",real=True)
    opts.number("l1_min_px",-1000000,1000000,10,"前视距离下限",real=True)
    opts.number("l1_max_px",-1000000,1000000,100,"前视距离上限",real=True)
    f.group("加速设置")
    opts=sub(f,"寻路设定")
    opts.choice("sprint_mode",[("按住加速","hold"),("单击切换","toggle")],"加速方式","toggle")
    opts.number("sprint_tap_s",-1000000,1000000,0.08,"单击按住时长",real=True)
    opts.flag("sprint_enable","启用自动加速",False)
    opts.number("sprint_hold_s",-1000000,1000000,1.2,"单次加速时长",real=True)
    opts.number("sprint_gap_s",-1000000,1000000,0.8,"加速间隔",real=True)
    opts.number("sprint_expire_ratio",-1000000,1000000,1.1,"时效判定比值",real=True)
    opts.number("sprint_max_err_deg",-1000000,1000000,35,"急转弯不加速",real=True)
    f.group("脱困设置")
    opts=sub(f,"寻路设定")
    opts.flag("stuck_enable","启用自动脱困",True)
    opts.number("stuck_time_s",-1000000,1000000,6,"卡死判定时长",real=True)
    opts.number("stuck_radius_px",-1000000,1000000,1,"位移判定半径",real=True)
    opts.number("backup_s",-1000000,1000000,1,"后退时长",real=True)
    opts.number("max_recoveries",-1000000,1000000,6,"脱困次数上限")
    f.group("路径规划")
    opts=sub(f,"寻路设定")
    opts.number("clearance_px",-1000000,1000000,4,"贴身余量")
    opts.flag("use_road","优先走道路",True)
    opts.number("road_cost",-1000000,1000000,0.1,"路上代价",real=True)
    opts.number("off_cost",-1000000,1000000,3,"路外代价",real=True)
    opts.flag("via_points","依次经过所有目标点",False)
    opts.number("deviate_replan_px",-1000000,1000000,34,"偏离重规划距离",real=True)
    opts.choice("replan_mode",[("仅一次","once"),("卡住时绕行","recovery"),("偏离时重算","deviation")],"重新规划时机","once")
    f.group("定位参数")
    opts=sub(f,"寻路设定")
    opts.number("control_hz",-1000000,1000000,30,"控制频率")
    opts.number("locate_hz",-1000000,1000000,15,"定位频率")
    opts.number("locate_min_score",-1000000,1000000,0.35,"定位最低分数",real=True)
    opts.choice("mini_transparent",[("自动（跟录制时的勾选）","auto"),("开（底层会透出来）","on"),("关（实心小地图）","off")],"小地图是半透明的","auto")
    opts.number("locate_relax_frac",-1000000,1000000,0.5,"冷启动放宽比例",real=True)
    opts.number("locate_relax_need",-1000000,1000000,5,"放宽需连续几拍")
    opts.number("locate_relax_agree_px",-1000000,1000000,18,"重复定位半径",real=True)
    opts.number("locate_lost_frames",-1000000,1000000,3,"丢失后转全图搜索")
    opts.flag("map_rotates","小地图随角色旋转",False)
    opts.flag("adopt_scale","按匹配结果修正比例",False)
    opts.number("icon_lost_stop_s",-1000000,1000000,1,"图标丢失等待",real=True)
    opts.number("locate_lost_stop_s",-1000000,1000000,1,"位置丢失等待",real=True)
    opts.number("locate_coast_s",-1000000,1000000,2,"盲走上限",real=True)


def members(f,kind):
    from mainapp.script_engine import combination
    p=f.p
    group=kind=="组合"
    names=p.get("成员",[])
    total=len(names)
    if group:
        def mode(value):
            data={"operator":value}
            if value=="sequence":
                data.update(hold_ms=0,confirm_frames=1)
            return f.edit(data,rebuild=True)
        f.choice("operator",[(label,k) for k,label in combination.OPERATORS.items()],"判断方式",change=mode)
    def change(index,offset=0,addition=""):
        if addition and total>=32:
            return f.panel.message("最多可包含 32 张卡片")
        order=list(range(total))
        if addition:
            order.append(None)
        elif offset:
            order[index],order[index+offset]=order[index+offset],order[index]
        else:
            order.pop(index)
        values={}
        for key,default in (("成员",addition),("成员设置",{}),("成员ID",""),("成员显示",""),
                            ("成员批注",""),("negate",False)):
            if key=="negate" and not group:
                continue
            items=deepcopy(f.panel.params().get(key) or [])[:total]
            while len(items)<total:
                items.append(f.panel.host.scene.generate_card_id() if key=="成员ID" else deepcopy(default))
            if addition:
                items.append(f.panel.host.scene.generate_card_id() if key=="成员ID" else default)
            elif offset:
                items[index],items[index+offset]=items[index+offset],items[index]
            else:
                items.pop(index)
            values[key]=items
        if group and p.get("min_hits",1)>len(values["成员"]):
            values["min_hits"]=max(1,len(values["成员"]))
        return f.edit(values,rebuild=True,member_order=order)
    for i,name in enumerate(names):
        row=QWidget(f.body)
        box=row_layout(row,3)
        label=f.panel.editor.library.labels.get(name,(name,""))[0]
        display=(p.get("成员显示",[])+[""]*total)[i]
        title=action(row,f"{i+1} · {display or label}",lambda index=i:f.panel.show_member(index),"","nav")
        box.addWidget(title,1)
        for glyph,tip,step,enabled in (("up","上移",-1,i>0),("chevron-down","下移",1,i+1<total),
                                       ("minus","移除",0,total>1)):
            b=action(row,"",lambda idx=i,n=step:change(idx,n),glyph,"plain",tip)
            b.setEnabled(enabled)
            f.controls[f"成员{i}.{step}"]=b
            box.addWidget(fixed(b,28))
        f.add(row)
    options=("图片","OCR","颜色","变化") if group else ("鼠标","键盘","延迟","系统")
    new=compact(select(f.body,[(f.panel.editor.library.labels.get(k,(k,""))[0],k) for k in options]))
    new.setAccessibleName("添加的卡片类型")
    f.buttons(new,("添加成员",lambda:change(0,addition=new.currentData()),"plus"))
    f.group("高级设置")
    if group:
        keys=[("interval_ms","检测间隔"),("timeout_ms","总超时")]
        if p.get("operator")=="at_least":
            f.number("min_hits",1,max(1,total),1,"至少命中")
        if p.get("operator")=="sequence":
            keys.append(("sequence_window_ms","顺序时限"))
        else:
            keys.extend((("confirm_frames","连续确认"),("hold_ms","保持时长")))
        for key,label in keys:
            f.number(key,*combination.RANGES[key],label,suffix=" ms" if key.endswith("_ms") else "")
        for i in range(total):
            def negate(value,index=i):
                flags=(list(f.panel.params().get("negate") or [])+[False]*total)[:total]
                flags[index]=value
                return f.edit({"negate":flags})
            f.flag("negate."+str(i),f"成员 {i+1} 取反",value=(p.get("negate",[])+[False]*total)[i],change=negate)
    for i in range(total):
        for key,label in (("成员显示","名称"),("成员批注","批注")):
            def update(value,index=i,k=key):
                items=(list(f.panel.params().get(k) or [])+[""]*total)[:total]
                items[index]=value
                return f.edit({k:items},rebuild=k=="成员显示")
            f.line(key+str(i),f"{i+1} · {label}",value=(list(p.get(key) or [])+[""]*total)[i],change=update)


def scenes_card(f):
    items=f.p.get("candidates",[])
    f.hint(f"当前有 {len(items)} 个候选场景，按优先级判断。")
    workspace(f,"scenes","编辑候选场景与识别条件")
    for i,row in enumerate(items):
        label=row.get("label") or row.get("scene_id") or str(i+1)
        f.group(f"{i+1} · {label}")
        b=copy(f)
        b.p=row
        b.prefix=f"candidates.{i}."
        def edit(values,*,rebuild=False,index=i):
            updated=deepcopy(f.panel.params()["candidates"])
            updated[index].update(values)
            if not any(r.get("enabled",True) for r in updated):
                f.panel.message("请至少保留一个启用的候选场景")
                f.panel.render()
                return False
            return f.edit({"candidates":updated},rebuild=rebuild)
        b.edit=edit
        b.flag("enabled","参与判断",True)
        b.line("label","分支名称")
        for key,label in (("priority","优先级"),("confirm_frames","确认帧数"),("hold_ms","保持时长")):
            b.number(key,*scenes.BRANCH[key],label)
    f.group("高级设置")
    for key,label in (("poll_ms","检测间隔"),("timeout_ms","超时"),("cooldown_ms","再触发间隔")):
        f.number(key,*scenes.LIMITS[key],label,suffix=" ms")
    f.choice("on_no_match",[("继续等待","wait"),("走未知画面","unknown")],"未匹配")
    f.choice("识别模式",FRONT)
    legacy_window(f)


def calls(f):
    key=f.p.get("workflow_id") or ""
    f.hint("调用目标 · "+(key or "尚未指定"))
    workspace(f,"subflows","选择子工作流与参数映射")
    f.group("高级设置")
    for key,label in (("timeout_ms","超时"),("retries","失败重试"),("retry_delay_ms","重试间隔")):
        f.number(key,*contracts.CALL_RANGES[key],label,suffix=" ms" if key.endswith("_ms") else " 次")
    if f.p.get("revision"):
        f.hint("锁定版本 · "+str(f.p["revision"])[:12])
    for key,label in (("inputs","传入参数"),("outputs","接收变量")):
        if f.p.get(key):
            f.group(label)
            expressions(f,key,{})


def expressions(f,key,specs):
    from mainapp.zujian.interface_editor import parse,show,TYPE_LABELS
    stored=f.p.get(key,{})
    for name in dict.fromkeys([*specs,*stored]):
        kind=specs.get(name,{}).get("type","string" if key=="outputs" else "value")
        def update(raw,k=name,t=kind):
            values=deepcopy(f.panel.params().get(key,{}))
            if not raw:
                values.pop(k,None)
            else:
                try:
                    values[k]=parse(raw,t,expression=key!="outputs")
                except (TypeError,ValueError) as exc:
                    f.panel.message(str(exc))
                    return False
            return f.edit({key:values})
        f.line(key+"."+name,name,value=show(stored[name]) if name in stored else "",change=update,
               hint=TYPE_LABELS.get(kind,"值"),stack=len(name)>8)


def returns(f):
    try:
        signature=contracts.contract(f.panel.host.scene.workflow_settings)
        specs=contracts.schema(signature,"outputs")
    except ValueError as exc:
        f.hint(str(exc),RED)
        signature,specs={},{}
    if signature.get("results"):
        f.choice("result",signature["results"],"业务结果")
    else:
        optional(f,"result","业务结果","按入口声明填写")
    if specs or f.p.get("values"):
        f.group("返回字段",True)
        expressions(f,"values",specs)
    else:
        f.hint("在工作流接口声明输出字段后，可在此填写返回值。")


def progress(f):
    f.line("key","进度名称",hint="例如 完成次数")
    f.choice("operation",[("累加","increment"),("设置","set"),("记录检查点","checkpoint")],"记录方式",rebuild=True)
    if f.p.get("operation")!="checkpoint":
        f.number("amount",0 if f.p.get("operation")=="set" else 1,2147483647,1,"数量")
    optional(f,"checkpoint_id","检查点")
    optional(f,"require_scene","验证场景")


def build(form,kind):
    if kind in ("键盘","鼠标"):
        device(form,kind)
    elif kind in ("组合","顺序"):
        members(form,kind)
    elif kind=="稳定":
        wait_fields(form)
        form.group("高级设置")
        legacy_window(form)
    else:
        fn={"启停":trigger,"中转":relay,"延迟":delay,"变化":tracking,"系统":system,
            "场景":scenes_card,"录制":recording,"返回":returns,"调用":calls,"进度":progress}.get(kind)
        if fn:
            fn(form)
        else:
            form.hint("此卡片类型暂不支持编辑",RED)
    extras(form,kind)
