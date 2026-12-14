# -*- coding: utf-8 -*-
"""YOLO 角色图标: 用小地图上「用户自己训练好的 YOLO 模型里某个类」找角色。

为什么要有这一条通道
====================
模板匹配那条路 (pathfinder_core.make_icon_matcher) 的全部前提是"图标长得每次都
一样": 同一张模板、同一个尺寸、同一个色调。现场有两大类情况它天生吃力:

  * 图标本身只有十几像素 (Albion 那类): 带掩膜的相关会退化成比亮度, 只能退到
    「按颜色找色斑」;
  * 图标会换皮 (节日主题 / 阵营色 / 等级框): 模板一过期, 认到的就是"轮廓像"
    的别的东西 —— 分数还很高, 位置直接跳走。

YOLO 走的完全是另一条路: 用户在小地图上框出角色图标、训练一个模型 (「YOLO工场」),
推理时**按学到的外观特征**给出框。所以这里只做三件事:

  1. 把模型名解析成 onnx 路径 (委托 yolo_dataset.resolve_model_reference,
     与「图片识别」卡完全同一条解析链, 打包进产物的模型也走它);
  2. 在一次定位节拍里跑一次推理, 挑出**目标类**里分数最高的那个框;
  3. 把框心换成"图标在帧内的坐标", 剩下的交给引擎 —— 与模板通道返回的 xy 同义。

**这一层不认识 Qt、不认识窗口、不认识地图**: 它只吃一个 BGR ndarray, 吐一个
(框, 分数)。离线自检因此可以直接喂合成帧。

产物兼容
========
模型引用是一串字符串 (模型名 / onnx 路径), 存在「寻路设定」里:
    yolo_icon_model / yolo_icon_conf / yolo_icon_class
老卡片没有这三个键 -> model 为空 -> 这条通道整个不启用, 行为与以前**一模一样**。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

# 「寻路设定」里的三个键 (与 pathfinder_playback.DEFAULTS 同名)
KEY_MODEL = "yolo_icon_model"
KEY_CONF = "yolo_icon_conf"
KEY_CLASS = "yolo_icon_class"

# 「卡片参数」里允许的别名: 面板写的是前者, 手改卡片的人写后者也认。
ALIASES = {
    "YOLO图标模型": KEY_MODEL,
    "YOLO图标置信度": KEY_CONF,
    "YOLO图标类别": KEY_CLASS,
}

# 一个"够用"的默认置信度: 角色图标是用户自己标出来专门训练的类, 分数普遍偏高;
# 但阈值也不能太高, 否则半透明小地图/图标被任务标记压住时会整段丢帧。
DEFAULT_CONF = 0.35

# 相对上一拍位置的搜索窗 (像素)。小地图里角色图标相对帧心的偏移变化很慢,
# 有一拍的位置就够开个小窗 —— 640 的输入尺寸下, 一整帧会被缩得很小, 小图标
# 在整帧推断里容易漏; 开窗以后按原分辨率推断, 召回与速度都更好。
TRACK_RADIUS = 48


def conf_of(st: Optional[Dict[str, Any]]) -> float:
    """置信度 (0~1)。非法/缺失一律退回默认值。"""
    try:
        raw = (st or {}).get(KEY_CONF, None)
        if raw in (None, ""):
            return DEFAULT_CONF
        v = float(raw)
    except Exception:
        return DEFAULT_CONF
    if v > 1.0:                      # 有人按百分数填 (35)
        v = v / 100.0
    return max(0.01, min(0.99, v))


def model_of(st: Optional[Dict[str, Any]]) -> str:
    try:
        return str((st or {}).get(KEY_MODEL, "") or "").strip()
    except Exception:
        return ""


def class_of(st: Optional[Dict[str, Any]]) -> str:
    try:
        return str((st or {}).get(KEY_CLASS, "") or "").strip()
    except Exception:
        return ""


def normalize_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """卡片参数 -> 归一化之后的三个键 (只回有值的项)。

    与 settings_from_params 的分工: 那边把整个「寻路设定」并进引擎设定, 这边
    负责**别名**(手改卡片的人可能写「YOLO图标模型」)与百分数置信度。
    """
    out: Dict[str, Any] = {}
    src = params if isinstance(params, dict) else {}
    st = src.get("寻路设定")
    st = st if isinstance(st, dict) else {}

    def _pick(key: str) -> Any:
        for alias, canon in ALIASES.items():
            if canon != key:
                continue
            if alias in src and src.get(alias) not in (None, ""):
                return src.get(alias)
        if key in src and src.get(key) not in (None, ""):
            return src.get(key)
        if key in st and st.get(key) not in (None, ""):
            return st.get(key)
        return None

    m = _pick(KEY_MODEL)
    if m:
        out[KEY_MODEL] = str(m).strip()
    c = _pick(KEY_CLASS)
    if c:
        out[KEY_CLASS] = str(c).strip()
    raw_conf = _pick(KEY_CONF)
    if raw_conf not in (None, ""):
        out[KEY_CONF] = conf_of({KEY_CONF: raw_conf})
    return out


def model_classes(model_ref: str) -> List[str]:
    """模型里有哪些类 —— 界面上的下拉要它。

    两条路, 按可信度:
      1. 模型目录里的 model.json (训练时写下的 classes) —— 不加载网络, 最快;
      2. 加载 onnx 探一次输出头的通道数 (类别序数 0..n-1) —— 只有名字没有含义,
         但足够让界面列出来; 真正的名字只在第 1 条路上有。
    """
    if not model_ref:
        return []
    try:
        from mainapp.zujian import yolo_dataset as yd
        meta = yd.load_model_meta(model_ref) or {}
        raw = meta.get("classes") or []
        if isinstance(raw, dict):
            try:
                raw = [raw[k] for k in sorted(raw.keys(), key=lambda x: int(x))]
            except Exception:
                raw = list(raw.values())
        if isinstance(raw, (list, tuple)):
            names = [str(c) for c in raw if str(c).strip()]
            if names:
                return names
    except Exception:
        pass
    try:
        from mainapp.zujian import yolo_dataset as yd
        from mainapp.zujian import yolo_runtime as yr
        onnx = yd.resolve_model_reference(str(model_ref))
        if not onnx:
            return []
        net = yr.get_net(onnx)
        if net is None:
            return []
        n = int(net.num_classes() or 0)
        if n <= 0:
            n = len(list(getattr(net, "class_names", []) or []))
        return ["#%d" % i for i in range(max(0, n))]
    except Exception:
        return []


class YoloIconFinder:
    """一次推理 = 一个框 (或 None)。线程内使用, 不做跨线程共享。"""

    def __init__(self, model_ref: str, conf: float = DEFAULT_CONF,
                 class_name: str = "", log=None):
        self.model_ref = str(model_ref or "").strip()
        self.conf = float(conf)
        self.class_name = str(class_name or "").strip()
        self.log = log or (lambda _m: None)
        self.net = None
        self.onnx = ""
        self.error = ""
        self.ready = False
        self.class_ids: Optional[List[int]] = None
        self._load()

    # ------------------------------------------------------------------
    def _load(self) -> None:
        if not self.model_ref:
            self.error = "no_model"
            return
        try:
            from mainapp.zujian import yolo_dataset as yd
            from mainapp.zujian import yolo_runtime as yr
        except Exception as exc:
            self.error = "yolo_module_unavailable: %r" % (exc,)
            return
        try:
            self.onnx = str(yd.resolve_model_reference(self.model_ref) or "")
        except Exception as exc:
            self.onnx = ""
            self.error = "resolve_failed: %r" % (exc,)
        if not self.onnx:
            self.error = "model_not_found: %s" % self.model_ref
            return
        try:
            self.net = yr.get_net(self.onnx)
        except Exception as exc:
            self.net = None
            self.error = "load_failed: %r" % (exc,)
        if self.net is None:
            self.error = self.error or ("load_failed: %s" % self.onnx)
            return
        names = [str(n) for n in (getattr(self.net, "class_names", []) or [])]
        if self.class_name:
            ids = [i for i, n in enumerate(names) if n == self.class_name]
            if not ids:
                self.error = ("class_not_in_model: %s (模型里的类: %s)"
                              % (self.class_name, ", ".join(names) or "无"))
                return
            self.class_ids = ids
        self.ready = True
        try:
            self.log("YOLO 图标通道: 模型 %s (后端 %s%s)"
                     % (self.model_ref,
                        getattr(self.net, "backend_name", "") or "?",
                        (", 只认类「%s」" % self.class_name)
                        if self.class_name else ", 全部类"))
        except Exception:
            pass

    # ------------------------------------------------------------------
    def describe(self) -> str:
        if self.ready:
            return ("YOLO %s / %s / 置信度 %.0f%%"
                    % (self.model_ref, self.class_name or "全部类",
                       self.conf * 100.0))
        return "YOLO 不可用: %s" % (self.error or "未知原因")

    # ------------------------------------------------------------------
    def find(self, frame_bgr, prior_xy=None,
             radius: int = TRACK_RADIUS) -> Optional[Tuple[float, float, float, float, float]]:
        """在一帧小地图里找角色图标 -> (cx, cy, score, w, h); 没有就 None。

        prior_xy 给了就只在那附近开窗推断 (更快、小目标召回更好); 窗里没有就
        **不再扫全帧** —— 全帧那一次留给调用方 (它才掌握"丢失多久了"的节拍),
        这里每次都扫全帧会把定位节拍拖垮 (整帧 640 推断在 CPU 上几十毫秒)。
        """
        if not self.ready or self.net is None or frame_bgr is None:
            return None
        try:
            import numpy as _np
        except Exception:
            return None
        try:
            h, w = int(frame_bgr.shape[0]), int(frame_bgr.shape[1])
        except Exception:
            return None
        if h <= 1 or w <= 1:
            return None
        ox = oy = 0
        patch = frame_bgr
        if prior_xy is not None:
            try:
                px, py = float(prior_xy[0]), float(prior_xy[1])
                r = max(8, int(radius))
                x0 = max(0, int(px) - r)
                y0 = max(0, int(py) - r)
                x1 = min(w, int(px) + r)
                y1 = min(h, int(py) + r)
                if x1 - x0 >= 8 and y1 - y0 >= 8:
                    patch = frame_bgr[y0:y1, x0:x1]
                    ox, oy = x0, y0
            except Exception:
                patch, ox, oy = frame_bgr, 0, 0
        try:
            patch = _np.ascontiguousarray(patch)
        except Exception:
            return None
        try:
            dets = self.net.detect(patch, conf_thres=float(self.conf),
                                   iou_thres=0.45,
                                   class_ids=self.class_ids, max_det=64)
        except Exception as exc:
            self.error = "inference_failed: %r" % (exc,)
            return None
        if not dets:
            return None
        best = None
        for d in dets:
            try:
                sc = float(d.conf)
            except Exception:
                continue
            if best is None or sc > best[0]:
                best = (sc, float(d.cx), float(d.cy), float(d.w), float(d.h))
        if best is None:
            return None
        sc, cx, cy, bw, bh = best
        return (cx + ox, cy + oy, sc, bw, bh)


def make_icon_finder(model_ref: str, conf: float = DEFAULT_CONF,
                     class_name: str = "", log=None) -> Optional[YoloIconFinder]:
    """工厂: 不可用 (没模型/加载失败) 时返回 None —— 调用方据此退回模板通道。"""
    if not str(model_ref or "").strip():
        return None
    try:
        f = YoloIconFinder(model_ref, conf=conf, class_name=class_name, log=log)
    except Exception as exc:
        try:
            (log or (lambda _m: None))("YOLO 图标通道建立失败: %r" % (exc,))
        except Exception:
            pass
        return None
    if not f.ready:
        try:
            (log or (lambda _m: None))("YOLO 图标通道未启用: %s" % (f.error or "",))
        except Exception:
            pass
        return None
    return f
