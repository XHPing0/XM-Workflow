from __future__ import annotations
import base64 as _afb
_afk = b'\xaf\x8fU\xf2\x93\xa8\xa0\xa7J\xdeG\xb1\x80K\xf75\x171R\xbf\x08c o'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
from types import MappingProxyType
from typing import Any, List, Mapping

from mainapp.script_engine.models import NodeType

from .base import (
    ActionOutcome,
    NodeExecutionError,
    ResourceMissingError,
    RuntimeEnvironment,
    acquire_resources,
    make_action_packet,
)


CARD_KIND = '3D寻路录制'
PARAM_KIND = '录制类型'
PARAM_NAME = '录制数据名'
PARAM_NAME_ALT = '录制名称'
PARAM_ROUTE = '寻路录制路径'
PARAM_CFG = '寻路录制配置'
PARAM_ICON = '寻路图标模板'
PARAM_CARD_DIR = '录制目录'

ROUTE_EXT = '.pfz'


def is_pathfinding_card(params: Mapping[str, Any]) -> bool:
    """卡片参数是不是「3D寻路录制」卡。

    执行侧靠它把「3D寻路录制」卡与键鼠录制卡分流: 前者走**回放引擎**
    (mainapp/zujian/pathfinder_playback.py: 实时小地图定位 + 寻路 + 键鼠注入),
    后者走 .jslz 事件流回放。分流错了就会掉进录制文件解析里, 报一个
    牛头不对马嘴的错 —— 现场看到的就是'点运行就说不认识这个文件'。
    """
    try:
        kind = str(params.get(PARAM_KIND, "") or "").strip()
    except Exception:
        kind = ""
    if kind:
        return kind == CARD_KIND
    try:
        return bool(str(params.get(PARAM_ROUTE, "") or "").strip())
    except Exception:
        return False

# ══════════════════════════════════════════════════════════════════════════
# 执行侧落地: 「3D寻路录制」卡在脚本执行链里怎么跑
# ══════════════════════════════════════════════════════════════════════════
# 卡片参数 -> 引擎设定 -> 抓实时小地图 -> 引擎跑闭环 -> 键鼠注入。
# 界面侧 (卡片编辑器的「⑤ 回放测试」页) 走的是同一套引擎、同一个注入通道,
# 区别只有一个: 那边由 QTimer 驱动 (抓帧必须留在界面线程), 这边是在工作
# 线程里阻塞着跑完 —— 好让脚本引擎能取消、能等、能按结果分支。

_CAPTURE_CFG = "寻路录制配置"
_ROUTE_PATH_KEYS = (PARAM_ROUTE, "寻路大地图路径")
_ICON360_KEY = "寻路图标360目录"
_INJECT_KEY = "注入模型"
_INPUT_MODE_KEY = "输入模式"


def _capture_geometry(params: Mapping[str, Any]):
    """卡片参数里的捕捉器 -> (来源, x, y, w, h)。

    两个来源按可信度排:
      1. offset —— 相对**游戏客户区**的偏移。录制时那个悬浮框存下来的就是它,
         换窗口位置、换台机器都跟着走, 所以优先用它;
      2. rect   —— 绝对屏幕坐标 (老卡片只有这个)。
    两个都没有就返回 None: 宁可明确报错, 也不要随手抓一块屏幕去匹配 ——
    匹配不上时用户只会看到'它一动不动', 完全联想不到是捕捉器丢了。
    """
    try:
        cfg = params.get(_CAPTURE_CFG)
    except Exception:
        cfg = None
    if not isinstance(cfg, Mapping):
        return None
    off = cfg.get("offset")
    if isinstance(off, (list, tuple)) and len(off) == 4:
        try:
            x, y, w, h = (int(v) for v in off)
            if w >= 24 and h >= 24:
                return ("offset", x, y, w, h)
        except Exception:
            pass
    rc = cfg.get("rect")
    if isinstance(rc, Mapping):
        try:
            x = int(rc.get("x", 0) or 0)
            y = int(rc.get("y", 0) or 0)
            w = int(rc.get("w", 0) or 0)
            h = int(rc.get("h", 0) or 0)
            if w >= 24 and h >= 24:
                return ("rect", x, y, w, h)
        except Exception:
            pass
    return None


def _screen_rect(hwnd: int, geom):
    """(来源, x, y, w, h) -> 屏幕物理坐标 QRect (抓屏兜底那条路要用)。"""
    try:
        from PySide6.QtCore import QRect
    except Exception:
        return None
    kind, x, y, w, h = geom
    if kind == "offset" and int(hwnd or 0) > 0:
        try:
            from mainapp.quseqi.fangdaqi import _get_client_rect_screen
            cr = _get_client_rect_screen(int(hwnd))
            if cr is None or cr.isEmpty():
                return None
            return QRect(int(cr.x()) + int(x), int(cr.y()) + int(y), int(w), int(h))
        except Exception:
            return None
    return QRect(int(x), int(y), int(w), int(h))


def _make_grabber(hwnd: int, geom, shape: str = "rect"):
    """造一个'抓一帧实时小地图 -> BGR 数组'的回调 (与编辑器同一条抓帧链)。

    shape 决定要不要**把圆外那一圈真的切掉** —— 与编辑器侧同一条规矩, 见
    pathfinder_core.frame_for_match。不切的话, 圆形捕捉器下模板里有约 21.5%
    的像素是圆形小地图外面的 3D 画面, 地图上根本不存在, 匹配必然滑位。
    """
    def _grab():
        img = None
        kind, x, y, w, h = geom
        if int(hwnd or 0) > 0 and kind == "offset":
            # 首选 WGC 客户区抓帧: 与录制时逐帧写进大地图的是同一条接口,
            # 后台/被遮挡也能抓到 (GDI 那条在独占全屏时只会给黑图)。
            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                img = capture_client_region(int(hwnd), int(x), int(y), int(w), int(h))
            except Exception:
                img = None
        try:
            _empty = img is None or bool(img.isNull())
        except Exception:
            _empty = True
        if _empty:
            rect = _screen_rect(hwnd, geom)
            if rect is None:
                return None
            try:
                from mainapp.quseqi.fangdaqi import _grab_region_image
                img = _grab_region_image(rect)
            except Exception:
                img = None
        try:
            if img is None or img.isNull():
                return None
        except Exception:
            return None
        try:
            from mainapp.zujian import pathfinder_core as core
            bgr = core.qimage_to_bgr(img)
            if bgr is None:
                return None
            return core.frame_for_match(bgr, shape)
        except Exception:
            return None
    return _grab


def run_pathfinding_recording(params: Mapping[str, Any],
                              env: RuntimeEnvironment,
                              token=None) -> ActionOutcome:
    """跑一次「3D寻路录制」卡 (阻塞, 可取消)。

    流程与「⑤ 回放测试」页完全一致 —— 载入 .pfz -> 挂上角色图标模板 ->
    连抓几帧定起点 -> 引擎按设定闭环控制 -> 按键注入; 差别只在驱动方式
    (这里是同步循环)。
    """
    from mainapp.zujian import pathfinder_core as core
    from mainapp.zujian import pathfinder_playback as pb
    from mainapp.zujian import pathfinder_playback_panel as PP
    from mainapp.zujian.lang_table import t as _L

    path = ""
    for _k in _ROUTE_PATH_KEYS:
        try:
            path = str(params.get(_k) or "").strip()
        except Exception:
            path = ""
        if path:
            break
    if not path or not os.path.isfile(path):
        raise ResourceMissingError(_L('pf_exec_no_route'))
    try:
        rd = core.RecData.load(path)
    except Exception:
        rd = None
    if rd is None:
        raise ResourceMissingError(_L('pf_exec_bad_route') % os.path.basename(path))

    try:
        st = pb.settings_from_params(dict(params))
    except Exception as exc:
        raise NodeExecutionError(_L('pf_exec_bad_settings') % (exc,))
    try:
        _d360 = str(params.get(_ICON360_KEY) or "").strip()
        if _d360:
            st["icon360_dir"] = _d360
    except Exception:
        pass
    # 角色图标模板是**朝向的唯一来源**: 缺了它引擎不报错, 只会安静地退化成
    # 开环前进 —— 路线照走、朝向永远不校正。三处按可信度找, 与编辑器一致。
    try:
        _icon = pb.load_icon_png(path, dict(params))
    except Exception:
        _icon = None
    if _icon:
        try:
            rd.play_icon_png = bytes(_icon)
        except Exception:
            pass
    # 四个朝向各抠一张时, 位置/朝向还要靠**实测形状** (图标随朝向变形那种游戏):
    # 少了这一段, 脚本执行链会退回单模板刚体旋转, 与编辑器里跑出来的结果不一样。
    try:
        _quads = pb.load_icon_quads(path, dict(params))
        if len(_quads) >= 2:
            rd.play_icon_quads = [(float(d), bytes(p)) for d, p in _quads]
    except Exception:
        pass

    hwnd = 0
    try:
        hwnd = int(env.bound_hwnd() or 0)
    except Exception:
        hwnd = 0
    geom = _capture_geometry(params)
    if geom is None:
        raise ResourceMissingError(_L('pf_exec_no_capture'))
    # 形状**以 .pfz 里记的为准** (地图就是按它拼的), 卡片参数只是兜底。
    _shape = "rect"
    try:
        _cfg = params.get(_CAPTURE_CFG)
        _fb = (str((_cfg or {}).get("capture_shape") or "rect")
               if isinstance(_cfg, Mapping) else "rect")
        _shape = core.capture_shape_of(rd, _fb)
    except Exception:
        _shape = "rect"
    grab = _make_grabber(hwnd, geom, _shape)

    # 2D 引导还要知道"游戏客户区长什么样": 引擎用宽度做落点钳制 (HUD 那一圈
    # 不能点), 注入层用左上角把客户区坐标换成屏幕绝对坐标。与编辑器侧同一条。
    try:
        from mainapp.zujian.pathfinder_playback_panel import client_view_rect
        view_rect = client_view_rect(hwnd)
    except Exception:
        view_rect = (0, 0, 0, 0)
    sink_spec = {
        "input_mode": str(params.get(_INPUT_MODE_KEY) or "前台模式"),
        "inject_mode": str(params.get(_INJECT_KEY) or "普通键鼠"),
        "hwnd": hwnd,
        "pan_mode": str(st.get("pan_mode") or "none"),
        "view_rect": view_rect,
    }

    logs: List[str] = []

    def _log(m):
        s = str(m or "")
        if not s:
            return
        logs.append(s)
        if len(logs) > 400:
            del logs[:200]

    # 与录制卡抢同一套资源: 两张卡同时按键盘 = 游戏里两个人都站不住。
    lease = acquire_resources(env, ("foreground", "keyboard", "mouse"),
                              token=token, timeout=10.0)
    try:
        res = PP.run_playback_blocking(
            rd, st, sink_spec, grab, log=_log, token=token,
            max_seconds=float(st.get("max_runtime_s") or 0.0))
    finally:
        try:
            lease.release()
        except Exception:
            pass

    tel = res.get("telemetry") or {}
    if not res.get("ok"):
        raise NodeExecutionError(_L('pf_exec_start_fail')
                                  % (str(res.get("message") or ""),))
    if str(res.get("state") or "") == pb.STATE_FAILED:
        raise NodeExecutionError(_L('pf_exec_failed')
                                  % (str(res.get("message") or ""),))

    details = {
        "路线文件": os.path.basename(path),
        "结束状态": str(res.get("state") or ""),
        "结束原因": str(res.get("message") or ""),
        "用时秒": round(float(res.get("elapsed") or 0.0), 2),
        "控制帧数": int(res.get("frames") or 0),
        "已到达": bool(tel.get("reached")),
        "终点距离": round(float(tel.get("dg") or 0.0), 1),
        "进度": round(float(tel.get("progress") or 0.0), 3),
        "日志": logs[-40:],
    }
    return ActionOutcome(
        make_action_packet(metadata={"节点类型": NodeType.RECORDING,
                                     "路线文件": os.path.basename(path)}),
        MappingProxyType(details))

