from __future__ import annotations
import base64 as _afb
_afk = b'\xce\xda\x1d!r1\xadY\xe5\x8f\xdb\x00\xc5meV\x8f66\xbeB\niy'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import re
import threading
import time
from types import MappingProxyType
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from mainapp.script_engine.cancellation import CancellationToken
from mainapp.script_engine.models import NodeType
from mainapp.script_engine.values import (
    CoordinateSpace,
    ParameterPacket,
    PointValue,
    RectValue,
    TextValue,
)

from .base import (
    NodeExecutionError,
    RecognitionOutcome,
    ResourceMissingError,
    RuntimeEnvironment,
    coerce_packet_for_recognition,
    ensure_bool,
    ensure_str,
    make_action_packet,
)
from .capture import (
    WindowCapture,
    _import_color_test,
    _import_image_test,
    _import_ocr_test,
    parse_text_rect,
    to_rect,
)


_xe256 = re.compile(_afd('kIEtDEtQgD+kop1dvl4Ycg=='))
_xb651 = re.compile(_afd('kIEtDEtQgD+kop1dvlsYcg=='))


_x4584 = {_afd('K1eIxvCISNZzZ1Ky'), _afd('K36HxvCISNZzZ1Ky'), _afd('K36Hx96QSNZzZ1Ky')}
_xeaac = {_afd('K1OQxP2BS/FEameP'), _afd('K0qTxP2BS/FEameP')}


_xe681 = (_afd('4KpzRg=='), _afd('4LBtRg=='), _afd('4LBtRBU='), _afd('4LhwUQ=='))


def _x4277():
    return _import_color_test()


def _xa17a():
    return _import_image_test()


def _x31cb():
    return _import_ocr_test()


def _x10c1(token: Optional[CancellationToken]) -> None:
    if token is not None:
        token.throw_if_cancelled()


def _local_qimage_to_bgr(img) -> Any:
    try:
        import numpy as np
    except Exception:
        return None
    try:
        import cv2
    except Exception:
        return None
    if img is None:
        return None
    if hasattr(img, _afd('p6lTVB5d')) and img.isNull():
        return None
    try:
        from PySide6.QtGui import QImage as _QImage
        fmt_rgba = getattr(_QImage, _afd('iLVvTBNF8guizZo4/VVd'), None)
    except Exception:
        fmt_rgba = None
    q = img
    if fmt_rgba is not None:
        try:
            q = img.convertToFormat(fmt_rgba)
        except Exception:
            q = img
    try:
        w = int(q.width())
        h = int(q.height())
    except Exception:
        return None
    if w <= 0 or h <= 0:
        return None
    ptr = q.bits()
    if hasattr(ptr, _afd('vb9pUhtLyA==')):
        try:
            ptr.setsize(q.sizeInBytes())
        except Exception:
            try:
                ptr.setsize(int(h) * int(q.bytesPerLine()))
            except Exception:
                pass
    try:
        arr = np.frombuffer(ptr, dtype=np.uint8)
        bpl = int(q.bytesPerLine())
        if bpl <= 0:
            return None
        arr = arr.reshape((int(h), int(bpl // 4), 4))
        arr = arr[:, :int(w), :]
    except Exception:
        return None
    try:
        return cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
    except Exception:
        return None


def _xbdf1(img_test, ocr_test, img) -> Any:
    fn = getattr(img_test, _afd('kat0TBNWyAaR4IRioh8='), None) if img_test is not None else None
    if not callable(fn):
        fn = getattr(ocr_test, _afd('kat0TBNWyAaR4IRioh8='), None) if ocr_test is not None else None
    if not callable(fn):
        return _local_qimage_to_bgr(img)
    try:
        return fn(img)
    except Exception:
        return _local_qimage_to_bgr(img)


def _xc21c(params: Mapping[str, Any]) -> str:
    rec_mode = ensure_str(
        params.get(_afd('JnWbxOmPS/FEameP'), params.get(_afd('JnWbxPqaS/FEameP'), _afd('K1OQxP2BS/FEameP'))),
        default=_afd('K1OQxP2BS/FEameP'),
    )
    if rec_mode not in _xeaac:
        rec_mode = _afd('K1OQxP2BS/FEameP')
    return rec_mode


def _xa112(params: Mapping[str, Any]) -> str:
    











    try:
        mode = str(params.get(_afd('KFK3xOmPS/FEameP'), "") or "").strip()
    except Exception:
        mode = ""
    if mode == _afd('l5VRbpSZDLx7BA=='):
        return _afd('l5VRbpSZDLx7BA==')
    if mode in (_afd('K1eIxM6RS9FPakC+'), _afd('KFOkyPW+S9FPakC+')):

        return _afd('KHK8x++OSNVcZl6N')
    try:
        engine = str(params.get(_afd('JnWbxPqaSOVwaUiO'), "") or "").strip()
    except Exception:
        engine = ""
    return engine if engine in (_afd('KHK8x++OSNVcZl6N'), _afd('l5VRbpSZDLx7BA==')) else _afd('KHK8x++OSNVcZl6N')




_xadfb = (_afd('t7VxTi1cwj2Q475fsAMEIO5fWt8gZgw='), _afd('t7VxTi1cwj2A44RtrB4WP+FR'),
                       _afd('t7VxTi1cwj2A44Ruqhk6MOBDWNo='), _afd('t7VxTi1cwj2A44RsqgwBCelXX9Inbg=='))


def _x46a2(hwnd: int, client_xywh) -> Optional[Tuple[int, int, int, int]]:
    






    if int(hwnd or 0) <= 0 or client_xywh is None:
        return None
    try:
        _cx, _cy, cw, ch = (int(client_xywh[0]), int(client_xywh[1]),
                            int(client_xywh[2]), int(client_xywh[3]))
    except Exception:
        return None
    if cw <= 0 or ch <= 0:
        return None
    return 0, 0, cw, ch


def _yolo_match_region(params: Mapping[str, Any], env, region_img) -> dict:
    



    try:
        from mainapp.zujian import yolo_dataset as _yd
        from mainapp.zujian import yolo_runtime as _yr
    except Exception as exc:
        return {_afd('q6hvTgA='): _afd('t7VxTi1cwj2Q475fsAMEIO5fWt8gZgxD7v9v') % (exc,)}
    ref = ""
    try:
        ref = str(params.get(_afd('l5VRbpSZDLx7BA=='), "") or "").strip()
    except Exception:
        ref = ""
    if not ref:
        return {_afd('q6hvTgA='): _afd('t7VxTi1cwj2A44RtrB4WP+FR')}
    onnx = _yd.resolve_model_reference(ref, script_dir=str(getattr(env, _afd('vblvSAJF8j2M/Q=='), "") or ""))
    if not onnx:
        return {_afd('q6hvTgA='): _afd('t7VxTi1cwj2A44Ruqhk6MOBDWNp4KkwK') % ref}
    net = _yr.get_net(onnx)
    if net is None:
        return {_afd('q6hvTgA='): _afd('t7VxTi1cwj2A44RsqgwBCelXX9InblNZ66k=') % ref}
    conf = 0.25
    try:
        raw = params.get(_afd('l5VRbpWMA71aLj66Yw=='), None)
        if raw not in (None, ""):
            conf = max(0.01, min(0.99, float(raw) / 100.0))
    except Exception:
        conf = 0.25
    class_ids = None
    try:
        raw_classes = params.get(_afd('l5VRbpWqA79FCDyxfojt/Q=='), [])
        if isinstance(raw_classes, (list, tuple)) and raw_classes:
            names = {str(c) for c in raw_classes}
            ids = [i for i, n in enumerate(net.class_names) if str(n) in names]
            if not ids:
                # 勾的类一个都不在模型里 -> **明确报错, 不是"全部类"**。
                # 退成全部类的话, 用户勾了"敌人"却因为屏幕上有个"宝箱"而判命中,
                # 而卡片上完全看不出哪里不对。
                return {'error': 'yolo_class_not_in_model: %s (模型里的类: %s)'
                                 % (", ".join(sorted(names)),
                                    ", ".join(str(n) for n in net.class_names) or _afd('cw=='))}
            class_ids = ids
    except Exception:
        class_ids = None
    dets = _yr.detect_qimage(net, region_img, conf_thres=conf,
                             iou_thres=0.45, class_ids=class_ids)
    hits = []
    for d in dets:
        x, y, w, h = d.rect()
        hits.append({_afd('oLtwRA=='): str(d.cls_name), _afd('vblyUxc='): float(d.conf),
                     _afd('urJvRAFZwjWB'): float(conf), _afd('vL9+VQ=='): (x, y, w, h)})
    best = hits[0] if hits else None
    out = {_afd('rL9uVS1ZxC0='): best, _afd('rL9uVS1QwyA='): best, _afd('prNpUg=='): hits,
           _afd('t7VxTi1VyC2A7K9pqgMW'): [d.to_dict() for d in dets]}


    err = str(getattr(net, _afd('ortuVS1U3yuK/Q=='), "") or "")
    if err and not dets:
        out[_afd('q6hvTgA=')] = _afd('t7VxTi1Ywz+A/b5upgg6MO5fWtsmMElcvQ==') % err[:300]
    return out











_x4dda = 0.04
_xca72 = threading.Lock()
_x9ce7: Dict[str, float] = {}


def _x39b9(params: Mapping[str, Any], key: str, default: bool = True) -> bool:
    
    try:
        raw = params.get(key, None)
    except Exception:
        raw = None
    if raw is None:
        return bool(default)
    if isinstance(raw, str):
        text = raw.strip().lower()
        if not text:
            return bool(default)
        if text in (_afd('/g=='), _afd('qLtxUhc='), _afd('oLU='), _afd('obx7')):
            return False
        if text in (_afd('/w=='), _afd('uqhoRA=='), _afd('t79u'), _afd('obQ=')):
            return True
        return bool(default)
    try:
        return bool(raw)
    except Exception:
        return bool(default)


def _xeb14(params: Mapping[str, Any]) -> Optional[dict]:
    





    if not _x39b9(params, _afd('l5VRbpeAIrxcGj6PZYjv9g=='), True):
        return None
    return {
        _afd('rLVl'): _x39b9(params, _afd('l5VRbpSpE75BNTyxfojt/WmXsA=='), True),
        _afd('oLtwRA=='): _x39b9(params, _afd('l5VRbpSpE75BNTyxfoj12w=='), True),
        _afd('rbVzRw=='): _x39b9(params, _afd('l5VRbpSpE75BNTy9a4na92qMkA=='), True),
        _afd('r7Zx'): _x39b9(params, _afd('l5VRbpSpE75BNT6FbYTm/mitmFjijQ=='), True),
        _afd('oax4Ux5Q1A=='): True,
    }


def _x3e4c(img) -> Tuple[int, int]:
    
    try:
        return int(img.shape[1]), int(img.shape[0])
    except Exception:
        pass
    try:
        return int(img.width()), int(img.height())
    except Exception:
        return 0, 0


def _xad93(match_result) -> List[dict]:
    
    dets: List[dict] = []
    if not isinstance(match_result, dict):
        return dets
    raw = match_result.get(_afd('t7VxTi1VyC2A7K9pqgMW'))
    if isinstance(raw, list):
        dets = [d for d in raw if isinstance(d, dict)]
    if dets:
        return dets
    for h in (match_result.get(_afd('prNpUg==')) or []):
        if not isinstance(h, dict):
            continue
        try:
            x, y, w, hh = h.get(_afd('vL9+VQ=='), (0, 0, 0, 0))
            dets.append({
                _afd('rbZ8UgFuxD0='): 0,
                _afd('oLtwRA=='): str(h.get(_afd('oLtwRA=='), "") or ""),
                _afd('rbVzRw=='): float(h.get(_afd('vblyUxc='), 0.0) or 0.0),
                _afd('tus='): int(x), _afd('t+s='): int(y),
                _afd('tug='): int(x) + int(w), _afd('t+g='): int(y) + int(hh),
            })
        except Exception:
            continue
    return dets


def _publish_yolo_overlay(env, params: Mapping[str, Any], screen_rect,
                          region_img, match_result) -> None:
    




    try:
        opts = _xeb14(params)
    except Exception:
        opts = None
    if opts is None:
        return
    try:
        dets = _xad93(match_result)
    except Exception:
        dets = []
    if dets and not bool(opts.get(_afd('r7Zx'), True)):
        dets = dets[:1]
    if dets:
        now = time.monotonic()
        key = str(getattr(env, _afd('vb9uUhtewwaM6w=='), "") or "") or _afd('qr97QAdd2Q==')
        with _xca72:
            last = float(_x9ce7.get(key, 0.0) or 0.0)
            if (now - last) < _x4dda:
                return
            if len(_x9ce7) > 256:
                _x9ce7.clear()
            _x9ce7[key] = now
    try:
        img_w, img_h = _x3e4c(region_img)
        payload = {
            _afd('vL9+VQ=='): [int(screen_rect.x), int(screen_rect.y),
                     int(screen_rect.width), int(screen_rect.height)],
            _afd('p7d6fgU='): int(img_w),
            _afd('p7d6fho='): int(img_h),
            _afd('qr9pUg=='): dets,
            _afd('oappUg=='): opts,



            _afd('oL94RS1U1TqJ+qhpqgM='): str(_xc21c(params)) != _afd('K0qTxP2BS/FEameP'),
        }
    except Exception:
        return
    try:
        env.publish(_afd('t7VxTi1e2zyX47p5'), payload)
    except Exception:


        pass


def _xa53d(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    if int(hwnd or 0) <= 0:
        return None
    try:
        from mainapp.worker.shibiecesi import image_test
        fn = getattr(image_test, _afd('kb14VS1SwTCA4a9ftwgGItBFVcwnbwc='), None)
    except Exception:
        fn = None
    if not callable(fn):
        try:
            from mainapp.worker.shibiecesi import ocr_test
            fn = getattr(ocr_test, _afd('kb14VS1SwTCA4a9ftwgGItBFVcwnbwc='), None)
        except Exception:
            fn = None
    if not callable(fn):
        return None
    try:
        rect = fn(int(hwnd))
    except Exception:
        return None
    if rect is None:
        return None
    try:
        return (int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height()))
    except Exception:
        return None


def _x7f2c(params: Mapping[str, Any], env: RuntimeEnvironment) -> None:
    # 勾了「绑定目标窗口」但窗口不在 -> 直接抛错停下 (判定与文案统一在
    # services.base.ensure_bound_window, 键盘/鼠标卡共用同一份)。
    from mainapp.script_engine.services.base import ensure_bound_window
    ensure_bound_window(params, env)


def _x5a5b(env: RuntimeEnvironment) -> None:
    




    try:
        hwnd = env.bound_hwnd()
    except Exception:
        hwnd = 0
    if int(hwnd or 0) <= 0:
        return
    try:
        from mainapp.zujian.window_binding import ensure_window_visible_for_capture
    except Exception:
        return
    try:
        ensure_window_visible_for_capture(int(hwnd))
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════════════
# 侦测卡片: YOLO 目标类别
# ══════════════════════════════════════════════════════════════════════════
# 「侦测」原来的三类目标 (图片 / 颜色 / 文字) 之外再加一类: **YOLO 模型里的某个类**。
# 参数沿用「图片识别」卡那一套 (_afd('l5VRbpSZDLx7BA==') / _afd('l5VRbpWMA71aLj66Yw==') /
# _afd('l5VRbpWqA79FCDyxfojt/Q==')), 于是模型解析、置信度语义、打包收集三者完全一致 ——
# 用户在「YOLO工场」训好的那一个模型, 两张卡共用。
#
# 判据与「图片」那一路同构: 目标条件命中 = '目标', 基础条件命中 = '基础', 都不是 = '其他'。
# YOLO 只是把"怎么算命中"从模板匹配换成了一次推理。


def _yolo_norm_classes(raw) -> List[str]:
    """_afd('l5VRbpWqA79FCDyxfojt/Q==') 允许多种写法: 列表 / 中文逗号 / 英文逗号 / 顿号。"""
    out: List[str] = []
    if raw is None:
        return out
    try:
        if isinstance(raw, (list, tuple, set)):
            items = [str(x) for x in raw]
        else:
            text = str(raw)
            for ch in ('\uFF0C', ',', '\u3001', ';', '\uFF1B', '\n'):
                text = text.replace(ch, ' ')
            items = text.split()
    except Exception:
        return out
    for it in items:
        name = str(it).strip()
        if name and name not in out:
            out.append(name)
    return out


def _yolo_cond_hit(cond: Mapping[str, Any], region_img, env,
                   with_overlay: bool = False) -> Optional[dict]:
    """条件命中判据 -> 命中的话给那一条检测结果, 否则 None。

    用的是与「图片识别」卡同一个 _yolo_match_region —— 它不是脚本引擎的公共
    接口, 但把"解析模型 / 读元数据 / 换坐标"抄第二份的代价更大 (两处迟早不一致)。
    """
    try:
        params = cond if isinstance(cond, Mapping) else {}
        # ⚠ _yolo_match_region 吃的是 **QImage** (它内部走 qimage_to_bgr),
        # 而侦测这条路的 region_img 是 numpy BGR (与图片识别卡一致)。
        # 混着用时它不会抛错, 只会"一个目标都检测不到" —— 因为 numpy 数组走进
        # qimage_to_bgr 会返回 None, 然后 detect_qimage 直接给空列表。
        # 于是这里统一换一次, 保证两条路都走同一套预处理。
        img_in = region_img
        try:
            import numpy as _np
            if isinstance(region_img, _np.ndarray):
                from mainapp.zujian import pathfinder_core as _core
                _q = _core.bgr_to_qimage(region_img)
                if _q is not None:
                    img_in = _q
        except Exception:
            img_in = region_img
        res = _yolo_match_region(params, env, img_in)
        if not isinstance(res, dict) or res.get('error'):
            return None
        hits = res.get('hits') or []
        if with_overlay and isinstance(cond, dict):
            # 界面上的「叠加到目标窗口」对侦测卡同样有意义: 看不清它到底框到了
            # 什么的时候, 这是唯一能现场取证的东西。失败一律不影响判定。
            try:
                screen_rect = cond.get('_screen_rect')
                if screen_rect is not None:
                    _publish_yolo_overlay(env, params, screen_rect, region_img, res)
            except Exception:
                pass
        # 反向判断 (非) **不在这里**做: 它是对"命中"这个布尔量的加工, 归调用方
        # (_yolo_frame_cond_ok) 管 —— 混在这一层会让"反向"出现两套定义。
        if not hits:
            return None
        best = res.get('best_hit') or hits[0]
        return best if isinstance(best, dict) else None
    except Exception:
        return None


class RecognitionService:
    def __init__(self, *, capture: Optional[WindowCapture] = None) -> None:
        self._capture = capture or WindowCapture()
        self._ocr_engine_lock = threading.Lock()
        self._ocr_engine_instance: Optional[Any] = None
        self._ocr_legacy_engine: Optional[Any] = None
        self._template_cache_lock = threading.RLock()
        self._template_cache: Dict[Tuple[str, int, int], Any] = {}


        self._finger_cache_lock = threading.RLock()
        self._finger_cache: Dict[Tuple[str, int, int], Tuple[Any, int]] = {}



        self._node_index_lock = threading.RLock()
        self._node_index: Dict[str, Any] = {}




        self._change_lock = threading.RLock()
        self._change_state: Dict[str, Dict[str, Any]] = {}




        self._direction_lock = threading.RLock()
        self._direction_state: Dict[str, Dict[str, Any]] = {}

        # 侦测卡的 YOLO 通道: 最近一次命中框的中心 (给"输出中心坐标"用)。
        self._yolo_lock = threading.RLock()
        self._yolo_last_center: Optional[Tuple[int, int]] = None
        self._yolo_last_name: str = ""
        self._yolo_last_score: float = 0.0

    def _get_node_index(self, node_id: str):
        if not node_id:
            return None
        with self._node_index_lock:
            return self._node_index.get(str(node_id))

    def _set_node_index(self, node_id: str, index) -> None:
        if not node_id:
            return
        with self._node_index_lock:
            self._node_index[str(node_id)] = index

    def clear_node_index(self) -> None:
        with self._node_index_lock:
            self._node_index.clear()

    def clear_change_state(self) -> None:
        
        with self._change_lock:
            self._change_state.clear()
        with self._direction_lock:
            self._direction_state.clear()

    def preload_plan(self, plan, *, progress_callback=None) -> Dict[str, int]:
        loaded = 0
        failed = 0
        fingerprint_built = 0
        total = sum(
            len(getattr(node, _afd('vrtvQB9C'), {}).get(_afd('K0Gjxvu2SNFyZ3qo'), []) or [])
            for node in plan.iter_nodes()
            if str(getattr(node, _afd('oLV5RC1F1CmA'), "")) == NodeType.IMAGE
        )



        try:
            img_test = _xa17a()
        except Exception:
            img_test = None
        try:
            from mainapp.worker.shibiecesi.template_index import (
                TemplateIndex,
                build_index_for_node,
            )
        except Exception:
            TemplateIndex = None
            build_index_for_node = None

        def _emit(stage_done: int, stage_total: int, stage: str) -> None:
            if not callable(progress_callback):
                return
            try:
                if stage == _afd('orV8RQ=='):
                    cur = int(stage_done)
                    tot = max(1, int(stage_total))
                    progress_callback(int(cur * 50 / tot), 100)
                elif stage == _afd('qLNzRhdD3SuM4a8='):
                    cur = int(stage_done)
                    tot = max(1, int(stage_total))
                    progress_callback(50 + int(cur * 50 / tot), 100)
                elif stage == _afd('qrVzRA=='):
                    progress_callback(100, 100)
            except Exception:
                pass

            try:
                if stage == _afd('orV8RQ=='):
                    progress_callback.__self_stage__ = (_afd('orV8RQ=='), int(stage_done), int(stage_total))
                elif stage == _afd('qLNzRhdD3SuM4a8='):
                    progress_callback.__self_stage__ = (_afd('qLNzRhdD3SuM4a8='), int(stage_done), int(stage_total))
                elif stage == _afd('qrVzRA=='):
                    progress_callback.__self_stage__ = (_afd('qrVzRA=='), 1, 1)
            except Exception:
                pass

        image_nodes = []
        for node in plan.iter_nodes():
            nt = str(getattr(node, _afd('oLV5RC1F1CmA'), ""))
            if nt == NodeType.IMAGE:
                image_nodes.append((node, ""))
                continue
            if nt == NodeType.COMPOSITE:


                members = (getattr(node, _afd('vrtvQB9C'), {}) or {}).get(_afd('KFKNxOOp'), []) or []
                if isinstance(members, list):
                    for mi, mt in enumerate(members):
                        if str(mt or "") == NodeType.IMAGE:
                            image_nodes.append((node, int(mi) + 1))

        try:
            for node, member_idx in image_nodes:
                params = getattr(node, _afd('vrtvQB9C'), {})
                member_settings = None
                if member_idx:
                    raw_settings = params.get(_afd('KFKNxOOpRfdbaGau'), []) or []
                    if isinstance(raw_settings, list) and 0 < int(member_idx) <= len(raw_settings):
                        m = raw_settings[int(member_idx) - 1]
                        if isinstance(m, Mapping):
                            member_settings = dict(m)
                effective_params = member_settings if member_settings is not None else params
                templates, _attempted, missing = _x2d38(
                    effective_params, RuntimeEnvironment(
                        script_name=plan.script_name,
                        script_dir=plan.script_dir,
                    ), img_test, cache=self._template_cache,
                    cache_lock=self._template_cache_lock,
                )
                loaded += len(templates)
                failed += int(bool(missing))

                index_inputs: List[Dict[str, Any]] = []
                cache_hits = 0
                for t in templates:
                    if not isinstance(t, dict):
                        continue
                    gray = t.get(_afd('qah8WA=='), None)
                    name = t.get(_afd('oLtwRA=='), "")
                    threshold = t.get(_afd('urJvRAFZwjWB'), 1.0)
                    path = ""
                    mtime_ns = 0
                    size = 0
                    try:
                        for it in (effective_params.get(_afd('K0Gjxvu2SNFyZ3qo'), []) or []):
                            if not isinstance(it, dict):
                                continue
                            if str(it.get(_afd('oLtwRA=='), "") or "").split(_afd('4w=='), 1)[0].strip() == str(name or ""):
                                sp = str(it.get(_afd('vbtrRBZu3TiR5w=='), "") or "").strip()
                                if sp and os.path.exists(sp):
                                    path = sp
                                    try:
                                        st = os.stat(path)
                                        mtime_ns = int(st.st_mtime_ns)
                                        size = int(st.st_size)
                                    except Exception:
                                        pass
                                break
                    except Exception:
                        pass
                    index_inputs.append({
                        _afd('oLtwRA=='): name,
                        _afd('urJvRAFZwjWB'): threshold,
                        _afd('qah8WA=='): gray,
                        _afd('vrtpSQ=='): path,
                        _afd('o650TBduwyo='): mtime_ns,
                        _afd('vbNnRA=='): size,
                    })
                if (TemplateIndex is not None) and (build_index_for_node is not None) and index_inputs:
                    idx = TemplateIndex()
                    try:
                        build_index_for_node(
                            idx, index_inputs,
                            cache=self._finger_cache,
                            cache_lock=self._finger_cache_lock,
                        )
                    except Exception:
                        pass
                    try:
                        if len(idx) > 0:
                            base_id = str(getattr(node, _afd('p74='), "") or "")
                            full_id = f"{base_id}#{int(member_idx)}" if member_idx else base_id
                            self._set_node_index(full_id, idx)
                            fingerprint_built += 1
                    except Exception:
                        pass
                _emit(loaded + failed, max(1, total), _afd('orV8RQ=='))
        except Exception:
            failed += 1





        yolo_preloaded = 0
        yolo_backends = []
        try:
            warmed = set()
            for node, member_idx in image_nodes:
                params = getattr(node, _afd('vrtvQB9C'), {}) or {}
                if member_idx:
                    raw_settings = params.get(_afd('KFKNxOOpRfdbaGau'), []) or []
                    if isinstance(raw_settings, list) and 0 < int(member_idx) <= len(raw_settings):
                        m = raw_settings[int(member_idx) - 1]
                        if isinstance(m, Mapping):
                            params = dict(m)
                try:
                    if _xa112(params) != _afd('l5VRbpSZDLx7BA=='):
                        continue
                    ref = str(params.get(_afd('l5VRbpSZDLx7BA=='), "") or "").strip()
                    if not ref:
                        continue
                    from mainapp.zujian import yolo_dataset as _yd
                    from mainapp.zujian import yolo_runtime as _yr
                    onnx = _yd.resolve_model_reference(
                        ref, script_dir=str(getattr(plan, _afd('vblvSAJF8j2M/Q=='), "") or ""))
                    if not onnx or onnx in warmed:
                        continue
                    warmed.add(onnx)
                    warmed_net = _yr.warmup(onnx)
                    if warmed_net is not None:
                        yolo_preloaded += 1
                        try:
                            yolo_backends.append(
                                str(getattr(warmed_net, _afd('rLt+ShdfyQaL7rZl'), "") or ""))
                        except Exception:
                            pass
                except Exception:
                    continue
        except Exception:
            pass
        _emit(0, 1, _afd('qrVzRA=='))
        return {_afd('orV8RRdV'): loaded, _afd('qLt0TRdV'): failed,
                _afd('qLNzRhdD3SuM4a9fpxgMOvs='): int(fingerprint_built),
                _afd('t7VxTi1B3zyJ4LpkoAk='): int(yolo_preloaded),


                _afd('t7VxTi1TzDqO6rVk'): _afd('4g==').join(sorted({b for b in yolo_backends if b}))}

    def clear_template_cache(self) -> None:
        with self._template_cache_lock:
            self._template_cache.clear()

    def recognize(self, node_type: str, params: Mapping[str, Any],
                  env: RuntimeEnvironment, token: Optional[CancellationToken],
                  input_packet: Optional[ParameterPacket] = None,
                  *, node_id: str = "") -> RecognitionOutcome:
        packet = coerce_packet_for_recognition(input_packet)
        _x10c1(token)


        env = env.with_target_window(params)


        rec_mode = ensure_str(
            params.get(_afd('JnWbxPqaS/FEameP'), params.get(_afd('JnWbxOmPS/FEameP'), _afd('K1OQxP2BS/FEameP'))),
            default=_afd('K1OQxP2BS/FEameP'),
        )
        if rec_mode == _afd('K1OQxP2BS/FEameP'):
            _x5a5b(env)
        nt = str(node_type or "")
        if nt == NodeType.COLOR:
            return self._recognize_color(params, env, token, packet)
        if nt == NodeType.IMAGE:
            return self._recognize_image(params, env, token, packet, node_id=node_id)
        if nt == NodeType.CHANGE:
            return self._recognize_change(params, env, token, packet, node_id=node_id)
        if nt == NodeType.OCR:
            return self._recognize_ocr(params, env, token, packet)
        raise NodeExecutionError(f"recognition not supported for node type: {node_type!r}")

    def _recognize_color(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                         token: Optional[CancellationToken],
                         input_packet: ParameterPacket) -> RecognitionOutcome:
        rec_mode = ensure_str(params.get(_afd('JnWbxPqaS/FEameP'), _afd('K1OQxP2BS/FEameP')), default=_afd('K1OQxP2BS/FEameP'))
        if rec_mode not in _xeaac:
            rec_mode = _afd('K1OQxP2BS/FEameP')
        color_mode = ensure_str(params.get(_afd('K1WLyfuDS/FEameP'), _afd('K1eIxvCISNZzZ1Ky')), default=_afd('K1eIxvCISNZzZ1Ky'))
        if color_mode not in _x4584:
            color_mode = _afd('K1eIxvCISNZzZ1Ky')
        reverse = ensure_bool(params.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        base_tol = (
            _xa9d0(params.get(_afd('nD+zmJeGAw=='), 0)),
            _xa9d0(params.get(_afd('iT+zmJeGAw=='), 0)),
            _xa9d0(params.get(_afd('jD+zmJeGAw=='), 0)),
        )

        coords_text = ensure_str(params.get(_afd('K0eNx9K2'), params.get(_afd('JnWbxPqaSMR1aXuH'), "")), default="")
        colors_text = ensure_str(params.get(_afd('J3iByfuD'), params.get(_afd('JlOvxPKN'), "")), default="")

        coord_pairs = _parse_coords(coords_text)
        groups = _parse_color_groups(colors_text, color_mode)



        try:
            from mainapp.script_engine import coord_scale
            if coord_scale.is_active():
                coord_pairs = [coord_scale.scale_point(cx, cy) for cx, cy in coord_pairs]
        except Exception:
            pass





        range_text = ensure_str(params.get(_afd('JnWbxPqaRdVmakC0'), ""), default="")
        range_parsed = parse_text_rect(range_text)
        if range_parsed is not None:
            return self._recognize_color_range(range_parsed, groups, base_tol,
                                               reverse, rec_mode, env, token,
                                               coord_pairs, params)

        if not coord_pairs:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtuzjaK/b9pqwwRM/w='), _afd('o7tpQhpUyQaV4LJusR4='): [], _afd('vLtqfh9Q2TqN'): False})
        if not groups:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtuzjaJ4Klz'), _afd('o7tpQhpUyQaV4LJusR4='): [], _afd('vLtqfh9Q2TqN'): False})

        hwnd = env.bound_hwnd()
        per_point: List[Dict[str, Any]] = []
        raw_match = True

        n = max(len(coord_pairs), len(groups))
        for i in range(n):
            _x10c1(token)
            cx, cy = coord_pairs[i] if i < len(coord_pairs) else coord_pairs[-1]
            tokens = groups[i] if i < len(groups) else groups[-1]
            pt_ok, info = _x35f6(cx, cy, tokens, base_tol,
                                             rec_mode=rec_mode, hwnd=hwnd,
                                             capture=self._capture)
            per_point.append(info)
            raw_match = bool(raw_match and pt_ok)

        matched = (not raw_match) if reverse else raw_match

        out_fields: Dict[str, Any] = {}
        out_fields[_afd('o7tpQhpUyQaV4LJusR4=')] = tuple(
            (int(p[_afd('tg==')]), int(p[_afd('tw==')])) for p in per_point if p.get(_afd('obE='))
        )
        out_fields[_afd('vr9vfgJexDeR')] = tuple(per_point)


        point_space = CoordinateSpace.CLIENT if hwnd > 0 else CoordinateSpace.SCREEN
        if matched:
            try:
                first = per_point[0]
                cx = int(first.get(_afd('tg=='), 0))
                cy = int(first.get(_afd('tw=='), 0))
                if point_space == CoordinateSpace.CLIENT and rec_mode != _afd('K0qTxP2BS/FEameP'):
                    client_xywh = _xa53d(int(hwnd)) if hwnd > 0 else None
                    if client_xywh is None:
                        try:
                            c2 = self._capture.get_client_rect_screen(int(hwnd))
                            if c2 is not None:
                                client_xywh = (int(c2.x()), int(c2.y()),
                                               int(c2.width()), int(c2.height()))
                        except Exception:
                            client_xywh = None
                    if client_xywh is not None:
                        cx = int(cx) - int(client_xywh[0])
                        cy = int(cy) - int(client_xywh[1])
                out_fields[_afd('o7tpQhpUyQaV4LJusQ==')] = PointValue(point_space, cx, cy)
            except Exception:
                pass

        packet = make_action_packet(
            fields=out_fields,
            metadata={
                _afd('oLV5RC1F1CmA'): NodeType.COLOR,
                _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                _afd('rbVxTgBuwDaB6g=='): color_mode,
                _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
                _afd('urVxRABQwzqA'): base_tol,
                _afd('vrV0TwZu3imE7L4='): point_space,
            },
            source_node=NodeType.COLOR,
        )
        return RecognitionOutcome(bool(matched), packet,
                                  MappingProxyType({
                                      _afd('o7tpQhpUyQ=='): bool(matched),
                                      _afd('vLtqfh9Q2TqN'): bool(raw_match),
                                      _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
                                      _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                                      _afd('rbVxTgBuwDaB6g=='): color_mode,
                                      _afd('vrV0TwZu3imE7L4='): point_space,
                                      _afd('vr9vfgJexDeR'): tuple(per_point),
                                  }))

    def _recognize_color_range(self, rect: Tuple[int, int, int, int],
                                 groups: List[List[str]],
                                 base_tol: Tuple[int, int, int],
                                 reverse: bool, rec_mode: str,
                                 env: RuntimeEnvironment,
                                 token: Optional[CancellationToken],
                                 coord_pairs: List[Tuple[int, int]],
                                 params: Mapping[str, Any]) -> RecognitionOutcome:
        











        if not groups:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtuzjaJ4Klz'), _afd('o7tpQhpUyQaV4LJusR4='): [], _afd('vLtqfh9Q2TqN'): False})
        x, y, w, h = rect

        try:
            from mainapp.script_engine import coord_scale
            if coord_scale.is_active():
                x, y, w, h = coord_scale.scale_rect(x, y, w, h)
        except Exception:
            pass
        hwnd = env.bound_hwnd()
        client_xywh = _xa53d(int(hwnd)) if hwnd > 0 else None
        if hwnd > 0 and client_xywh is None:
            try:
                client_xywh = self._capture.get_client_rect_screen(int(hwnd))
                if client_xywh is not None:
                    client_xywh = (int(client_xywh.x()), int(client_xywh.y()),
                                   int(client_xywh.width()), int(client_xywh.height()))
            except Exception:
                client_xywh = None
        if hwnd > 0 and client_xywh is not None:
            cx0, cy0, _, _ = client_xywh
            screen_rect = to_rect(int(cx0) + int(x), int(cy0) + int(y), int(w), int(h),
                                  CoordinateSpace.SCREEN)
        else:
            _x7f2c(params, env)
            screen_rect = to_rect(int(x), int(y), int(w), int(h), CoordinateSpace.SCREEN)

        _x10c1(token)
        region_img = self._capture_region_image(rec_mode, int(hwnd), int(x), int(y),
                                                int(w), int(h), screen_rect)
        if region_img is None or getattr(region_img, _afd('p6lTVB5d'), lambda: True)():
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('rbttVQdDyAaD7rJsoAk=')})
        bgr = _local_qimage_to_bgr(region_img)
        if bgr is None:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('rbttVQdDyAaD7rJsoAk=')})


        rel_points: List[Tuple[int, int]] = []
        if coord_pairs:
            ax0, ay0 = coord_pairs[0]
            rel_points = [(int(cx) - int(ax0), int(cy) - int(ay0)) for cx, cy in coord_pairs]
        pattern_hit = _scan_range_pattern(bgr, rel_points, groups, base_tol)

        if pattern_hit is None and not rel_points:
            tokens = [tok for g in groups for tok in g]
            single = _scan_bgr_for_color(bgr, tokens, base_tol)
            if single is not None:
                px, py, rgb, norm = single
                pattern_hit = ((int(px), int(py)), [(int(px), int(py), rgb, norm)])
        raw_match = pattern_hit is not None
        matched = (not raw_match) if reverse else raw_match

        out_fields: Dict[str, Any] = {}
        point_space = CoordinateSpace.CLIENT if hwnd > 0 else CoordinateSpace.SCREEN
        per_point: List[Dict[str, Any]] = []
        if pattern_hit is not None:
            anchor, hits = pattern_hit
            for i, (px, py, rgb, norm) in enumerate(hits):

                rx = int(x) + int(px)
                ry = int(y) + int(py)
                sx = int(screen_rect.x) + int(px)
                sy = int(screen_rect.y) + int(py)
                per_point.append({
                    _afd('tg=='): int(rx), _afd('tw=='): int(ry), _afd('obE='): True,
                    _afd('o7tpQhpUyQaR4LBlqw=='): str(norm), _afd('q6JtRBFFyD0='): str(norm),
                    _afd('r7lpVBNd'): tuple(int(v) for v in rgb),
                    _afd('vLtzRhduwDaB6g=='): True,
                    _afd('r7R+SR1D'): bool(i == 0),
                })
            out_fields[_afd('o7tpQhpUyQaV4LJusR4=')] = tuple(
                (int(p[_afd('tg==')]), int(p[_afd('tw==')])) for p in per_point if p.get(_afd('obE='))
            )
            out_fields[_afd('vr9vfgJexDeR')] = tuple(per_point)
            if per_point:
                p0 = per_point[0]
                rx0, ry0 = int(p0[_afd('tg==')]), int(p0[_afd('tw==')])
                sx0 = int(screen_rect.x) + int(anchor[0])
                sy0 = int(screen_rect.y) + int(anchor[1])
                if point_space == CoordinateSpace.CLIENT:
                    out_fields[_afd('o7tpQhpUyQaV4LJusQ==')] = PointValue(point_space, int(rx0), int(ry0))
                else:
                    out_fields[_afd('o7tpQhpUyQaV4LJusQ==')] = PointValue(point_space, int(sx0), int(sy0))
        else:
            out_fields[_afd('o7tpQhpUyQaV4LJusR4=')] = ()
            out_fields[_afd('vr9vfgJexDeR')] = ({_afd('tg=='): 0, _afd('tw=='): 0, _afd('obE='): False, _afd('vLtzRhduwDaB6g=='): True},)

        packet = make_action_packet(
            fields=out_fields,
            metadata={
                _afd('oLV5RC1F1CmA'): NodeType.COLOR,
                _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                _afd('rbVxTgBuwDaB6g=='): _afd('JlaexOmFRfZjalOr'),
                _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
                _afd('urVxRABQwzqA'): base_tol,
                _afd('vrV0TwZu3imE7L4='): point_space,
                _afd('vLtzRhduwDaB6g=='): True,
            },
            source_node=NodeType.COLOR,
        )
        return RecognitionOutcome(bool(matched), packet,
                                  MappingProxyType({
                                      _afd('o7tpQhpUyQ=='): bool(matched),
                                      _afd('vLtqfh9Q2TqN'): bool(raw_match),
                                      _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
                                      _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                                      _afd('rbVxTgBuwDaB6g=='): _afd('JlaexOmFRfZjalOr'),
                                      _afd('vrV0TwZu3imE7L4='): point_space,
                                      _afd('vLtzRhduwDaB6g=='): True,
                                      _afd('vr9vfgJexDeR'): tuple(per_point),
                                  }))

    def _recognize_image(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                         token: Optional[CancellationToken],
                         input_packet: ParameterPacket,
                         *, node_id: str = "") -> RecognitionOutcome:
        rec_mode = _xc21c(params)

        engine = _xa112(params)
        reverse = ensure_bool(params.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        data_transfer = ensure_bool(params.get(_afd('K1Wfx+eBSeVFaly6'), False), default=False)
        transfer_rec_range = bool(data_transfer and ensure_bool(params.get(_afd('Kma9xPWLRfZjalOrLeHmsxSC'), False), default=False))
        transfer_result_rect = bool(data_transfer and ensure_bool(params.get(_afd('Kma9xPWLSuJ2aUWcIPbbsQax3jLB7/LN'), False), default=False))
        transfer_result_center = bool(data_transfer and ensure_bool(params.get(_afd('Kma9xPWLSuJ2aUWcIPbbsQax0gbv79b6KmeQxs+f'), False), default=False))
        rect_text = ensure_str(params.get(_afd('JnWbxPqaRdVmakC0'), ""), default="")

        hwnd = env.bound_hwnd()
        client_xywh = _xa53d(int(hwnd)) if hwnd > 0 else None
        if hwnd > 0 and client_xywh is None:
            try:
                client_xywh = self._capture.get_client_rect_screen(int(hwnd))
                if client_xywh is not None:
                    client_xywh = (int(client_xywh.x()), int(client_xywh.y()),
                                   int(client_xywh.width()), int(client_xywh.height()))
            except Exception:
                client_xywh = None

        rect_parsed = parse_text_rect(rect_text)
        rect_from_param = rect_parsed is not None
        if rect_parsed is None and engine == _afd('l5VRbpSZDLx7BA=='):




            rect_parsed = _x46a2(int(hwnd), client_xywh)
        if rect_parsed is None:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtu3zyG4LxurBkMOeFpRNshfg==')})
        x, y, w, h = rect_parsed



        if rect_from_param:
            try:
                from mainapp.script_engine import coord_scale
                if coord_scale.is_active():
                    x, y, w, h = coord_scale.scale_rect(x, y, w, h)
            except Exception:
                pass

        try:
            img_test = _xa17a()
        except NodeExecutionError:
            img_test = None
        if img_test is None:
            raise NodeExecutionError(_afd('p7d8Rhdu2TyW+/ttqgkQOuoWQ9AjfAgQort/TRcRyzaXr7JtpAoAdv1TVdElZAANp7Vz'))

        capture_window_client_image = getattr(img_test, _afd('kbl8UQZE3zy6+LJuoQISCexaX9ssfjYQo7t6RA=='), None)
        grab_region_image = getattr(img_test, _afd('kb1vQBBu3zyC5rRumgQIN+hT'), None)
        match_templates = getattr(img_test, _afd('kbd8VRFZ8i2A4qtspBkAJQ=='), None)
        get_client_rect_screen = getattr(img_test, _afd('kb14VS1SwTCA4a9ftwgGItBFVcwnbwc='), None)
        is_capture_full_window_image = getattr(img_test, _afd('kbNufhFQ3S2Q/b5foxgJOtBBX9AmZR4mp7d8Rhc='), None)
        client_to_window_offset = getattr(img_test, _afd('kblxSBdf2QaR4IR3rAMBOfhpWdgkeQwN'), None)
        qimage_to_bgr = getattr(img_test, _afd('kat0TBNWyAaR4IRioh8='), None)
        split_name_similarity = getattr(img_test, _afd('kaltTRtF8jeE4r5ftgQIP+NXRNc2cw=='), None)
        if not callable(match_templates):
            raise NodeExecutionError(_afd('p7d8Rhdu2TyW+/VfqAwRNedpQtsvegUYur9uARtCjSyL7q1hrAEENONT'))

        # 勾了「绑定目标窗口」但窗口解析不到 -> 先停下来, 并点名是哪张卡片。
        # **必须在所有分支之前**: 这条判定原来只挂在"没有客户区"那个 else 上,
        # 上面新加的 rect_space 归一分支会把它整条跳过 —— 于是"窗口没打开"被后面的
        # "模板没找到 / 识别范围超界"盖住, 用户看到的是一句指错方向的报错
        # (tools/recognition_bound_window_check.py 拦下的就是这个)。
        _x7f2c(params, env)

        # 识别范围那串 x,y,w,h 的坐标系 (屏幕 / 客户区) 过去只看"有没有绑定窗口",
        # 而框选器只在框选当时拿得到绑定窗口时才减客户区原点 —— "先框选、后绑定窗口"
        # 的卡片里就躺着一串屏幕坐标, 运行时被再加一次客户区原点, 抓到的画面整体偏一个
        # 窗口原点, 却一直报"未找到匹配图片"。统一用 rect_space 归一, 超界时明确报错。
        _space_used = ''
        _space_note = ''
        try:
            from mainapp.worker.capture import rect_space as _rs
        except Exception:
            _rs = None
        _norm = None
        if _rs is not None:
            _space = ''
            try:
                _space = str(params.get(_rs.PARAM_REC_SPACE, '') or '')
            except Exception:
                _space = ''
            _norm = _rs.normalize_to_screen(
                int(x), int(y), int(w), int(h),
                client_xywh=tuple(client_xywh) if client_xywh is not None else None,
                space=_space)
            if not _norm.get('ok'):
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {_afd('q6hvTgA='): _afd('vL9+ThVfxC2M4LVftwgGItBZQ8odZQ8mrbZ0RBxF'),
                                           'rect_error': str(_norm.get('reason') or ''),
                                           'rect_error_message': str(_norm.get('message') or '')})
            _sx, _sy, _sw, _sh = _norm['rect']
            _space_used = str(_norm.get('space') or '')
            _space_note = str(_norm.get('warning') or '')
            screen_rect = to_rect(int(_sx), int(_sy), int(_sw), int(_sh),
                                  CoordinateSpace.SCREEN)
        elif hwnd > 0 and client_xywh is not None:
            cx, cy, _, _ = client_xywh
            screen_rect = to_rect(int(cx) + int(x), int(cy) + int(y), int(w), int(h),
                                  CoordinateSpace.SCREEN)
        else:
            # 绑定校验 (勾了绑定但窗口不在就报错) 已经在上面无条件做过一次了,
            # 这里只兜底算屏幕坐标 —— 别再重复调用, 免得同一处判定有两个入口。
            screen_rect = to_rect(int(x), int(y), int(w), int(h), CoordinateSpace.SCREEN)

        templates: List[Any] = []
        attempted_paths: List[str] = []
        missing = False
        if engine != _afd('l5VRbpSZDLx7BA=='):
            templates, attempted_paths, missing = _x2d38(
                params, env, img_test, cache=self._template_cache,
                cache_lock=self._template_cache_lock,
            )
            if missing:
                raise ResourceMissingError(
                    _afd('p7d8RhcR2TyI/7dhsQgWduFZQp4kZRwXquA9VQBYyD3F') + _afd('7qY9').join(attempted_paths)
                )
            if not templates:
                raise ResourceMissingError(_afd('p7d8RhcR2TyI/7dhsQgWduFZQp4kZRwXquA9Tx0RxC2A4qggrANFsxSI0TfF7+HuJnu1'))

        # 前台模式抓的是桌面合成画面: 本软件自己的窗口 (编辑器 / 各卡片的设置窗) 压在上面
        # 就会被原样抓进来, 然后统一报"未找到匹配图片"。先判遮挡, 被自己挡住时改走目标
        # 窗口自身的抓法 (WGC, 与后台模式同一支); 没绑定窗口就明确报错, 不静默抓错画面。
        _occl_note = ''
        region_img = None
        if rec_mode != _afd('K0qTxP2BS/FEameP') or int(hwnd or 0) <= 0:
            try:
                from mainapp.worker.capture import occlusion as _occ
                _alt, _occl_info = _occ.capture_region_avoiding_self(
                    (int(screen_rect.x), int(screen_rect.y),
                     int(screen_rect.width), int(screen_rect.height)),
                    target_hwnd=int(hwnd or 0),
                    client_xywh=tuple(client_xywh) if client_xywh is not None else None)
            except Exception:
                _alt, _occl_info = None, {}
            try:
                _alt_null = bool(_alt is None or _alt.isNull())
            except Exception:
                _alt_null = True
            if not _alt_null:
                region_img = _alt
                _occl_note = ('注意: 识别范围被本软件窗口挡住 (%s), 已自动改用目标窗口自身抓图。'
                              % str(_occl_info.get('occluders') or ''))
            elif _occl_info.get('occluded'):
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {_afd('q6hvTgA='): _afd('vL9+ThVfxC2M4LVftwgGItBZQ8odZQ8mrbZ0RBxF'),
                                           'rect_error': 'self_occluded',
                                           'rect_error_message': ('识别范围被本软件自己的窗口挡住了: %s'
                                                                  % str(_occl_info.get('occluders') or ''))})
        if rec_mode == _afd('K0qTxP2BS/FEameP') and hwnd > 0:


            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                region_img = capture_client_region(int(hwnd), int(x), int(y), int(w), int(h))
            except Exception:
                region_img = None
            if (region_img is None
                    or getattr(region_img, _afd('p6lTVB5d'), lambda: True)()) \
                    and callable(capture_window_client_image):

                client_img = capture_window_client_image(int(hwnd))
                if client_img is not None and (not getattr(client_img, _afd('p6lTVB5d'), lambda: True)()):
                    off_x = off_y = 0
                    try:
                        if callable(is_full) and callable(client_to_window_offset) and \
                                is_full(int(hwnd), int(client_img.width()),
                                        int(client_img.height())):


                            off = client_to_window_offset(int(hwnd),
                                                          int(client_img.width()),
                                                          int(client_img.height())) or (0, 0)
                            off_x, off_y = int(off[0]), int(off[1])
                    except Exception:
                        pass
                    try:
                        from PySide6.QtCore import QRect as _QR
                    except Exception:
                        _QR = None
                    if _QR is not None:
                        try:
                            clip = _QR(0, 0, int(client_img.width()), int(client_img.height()))
                            want = _QR(int(x) + int(off_x), int(y) + int(off_y),
                                       int(w), int(h)).intersected(clip)
                            if want.isValid() and not want.isEmpty():
                                region_img = client_img.copy(want)
                        except Exception:
                            region_img = None
        if region_img is None and rec_mode == _afd('K0qTxP2BS/FEameP') and hwnd > 0 and client_xywh is not None:


            _cx0, _cy0, _cw0, _ch0 = client_xywh
            _ix0 = max(0, int(x))
            _iy0 = max(0, int(y))
            _ix1 = min(int(_cw0), int(x) + int(w))
            _iy1 = min(int(_ch0), int(y) + int(h))
            if int(_ix1) <= int(_ix0) or int(_iy1) <= int(_iy0):
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {_afd('q6hvTgA='): _afd('vL9+ThVfxC2M4LVftwgGItBZQ8odZQ8mrbZ0RBxF')})
        if region_img is None and callable(grab_region_image):
            try:
                from PySide6.QtCore import QRect as _QR
                qrect = _QR(int(screen_rect.x), int(screen_rect.y),
                            int(screen_rect.width), int(screen_rect.height))
            except Exception:
                qrect = None
            try:
                region_img = grab_region_image(qrect) if qrect is not None else None
            except Exception:
                region_img = None
        if region_img is None:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('rbttVQdDyAaD7rJsoAk=')})

        _x10c1(token)


        try:
            node_index = self._get_node_index(str(node_id or ""))
        except Exception:
            node_index = None


        try:
            from mainapp.script_engine import coord_scale
            if coord_scale.is_active():
                region_img = coord_scale.scale_qimage_to_author(region_img)
        except Exception:
            pass
        if engine == _afd('l5VRbpSZDLx7BA=='):
            match_result = _yolo_match_region(params, env, region_img)
        else:
            match_result = match_templates(region_img, templates, index=node_index)
        if engine == _afd('l5VRbpSZDLx7BA=='):




            _publish_yolo_overlay(env, params, screen_rect, region_img, match_result)
        _x10c1(token)
        if isinstance(match_result, dict) and match_result.get(_afd('q6hvTgA=')):
            err = str(match_result.get(_afd('q6hvTgA=')) or _afd('o7tpQhpuyziM475k'))



            if engine == _afd('l5VRbpSZDLx7BA==') and err.startswith(_xadfb):
                raise NodeExecutionError(_afd('p7d8RhcR3zyG4LxurBkMOeEWHucNRiZQ9Po=') + err)
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): err})

        best_hit = match_result.get(_afd('rL9uVS1ZxC0=')) if isinstance(match_result, dict) else None
        best_any = match_result.get(_afd('rL9uVS1QwyA=')) if isinstance(match_result, dict) else None
        hits = match_result.get(_afd('prNpUg==')) if isinstance(match_result, dict) else []
        if not isinstance(hits, list):
            hits = []
        raw_match = bool(hits)
        matched = (not raw_match) if reverse else raw_match

        out_fields: Dict[str, Any] = {}
        details: Dict[str, Any] = {
            _afd('o7tpQhpUyQ=='): bool(matched),
            _afd('vLtqfh9Q2TqN'): bool(raw_match),
            _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
            _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
            _afd('prNpfhFe2DeR'): len(hits),
            _afd('prNpfhxQwDyW'): [str(h.get(_afd('oLtwRA=='), "")) for h in hits if isinstance(h, dict)],
            _afd('qrtpQC1F3ziL/L1ltw=='): bool(data_transfer),
        }
        # 把"坐标系怎么解释的 / 有没有被本软件窗口挡住 / 为什么没命中"一并带出去,
        # 上层提示与日志才能说清问题 (旧行为: 一律显示"未找到匹配图片")。
        if _space_note:
            details['rect_space_note'] = str(_space_note)
        if _space_used:
            details['rect_space'] = str(_space_used)
        if _occl_note:
            details['self_occlusion_note'] = str(_occl_note)
        try:
            if isinstance(match_result, dict) and not raw_match:
                _why = str(match_result.get('no_hit_reason', '') or '')
                if _why:
                    details['no_hit_reason'] = _why
                if match_result.get('oversize_templates'):
                    details['oversize_templates'] = list(match_result.get('oversize_templates') or [])
                if match_result.get('region_size'):
                    details['region_size'] = tuple(match_result.get('region_size'))
        except Exception:
            pass

        yolo_all = match_result.get(_afd('t7VxTi1VyC2A7K9pqgMW')) \
            if isinstance(match_result, dict) else None
        if isinstance(yolo_all, list) and yolo_all:
            details[_afd('t7VxTi1VyC2A7K9pqgMW')] = yolo_all

        if best_hit is not None and isinstance(best_hit, dict):
            rx, ry, rw, rh = best_hit.get(_afd('vL9+VQ=='), (0, 0, 0, 0))
            try:
                rw_i = int(rw)
                rh_i = int(rh)
                rx_i = int(rx)
                ry_i = int(ry)
            except Exception:
                rw_i = rh_i = rx_i = ry_i = 0
            if rw_i > 0 and rh_i > 0:


                try:
                    from mainapp.script_engine import coord_scale
                    if coord_scale.is_active():
                        rx_i, ry_i, rw_i, rh_i = coord_scale.scale_rect(rx_i, ry_i, rw_i, rh_i)
                except Exception:
                    pass
                hit_rect_screen = to_rect(
                    int(screen_rect.x) + rx_i,
                    int(screen_rect.y) + ry_i,
                    rw_i,
                    rh_i,
                    CoordinateSpace.SCREEN,
                )
                center = PointValue(
                    CoordinateSpace.SCREEN,
                    int(screen_rect.x) + rx_i + rw_i // 2,
                    int(screen_rect.y) + ry_i + rh_i // 2,
                )


                hit_rect_out = hit_rect_screen
                center_out = center
                workspace_screen_rect = screen_rect
                if hwnd > 0 and client_xywh is not None:
                    cx, cy, _, _ = client_xywh
                    hit_rect_out = RectValue(
                        CoordinateSpace.CLIENT,
                        int(hit_rect_screen.x) - cx,
                        int(hit_rect_screen.y) - cy,
                        int(hit_rect_screen.width),
                        int(hit_rect_screen.height),
                    )
                    center_out = PointValue(
                        CoordinateSpace.CLIENT,
                        int(center.x) - cx,
                        int(center.y) - cy,
                    )
                    workspace_screen_rect = RectValue(
                        CoordinateSpace.CLIENT,
                        int(screen_rect.x) - cx,
                        int(screen_rect.y) - cy,
                        int(screen_rect.width),
                        int(screen_rect.height),
                    )
                details.update({
                    _afd('o7tpQhpUyQaM4rpnoDIXM+xC'): hit_rect_out,
                    _afd('o7tpQhpUyQaM4rpnoDIGM+FCU8w='): center_out,
                    # 「正则点击」统一取这个键 (执行侧只认它, 不认具体是哪一类识别)
                    'matched_result_center': center_out,
                    _afd('o7tpQhpUyQaM4rpnoDIWNeBEUw=='): float(best_hit.get(_afd('vblyUxc='), 0.0) or 0.0),
                    _afd('o7tpQhpUyQaM4rpnoDIRPv1TRdYtZg0='): float(best_hit.get(_afd('urJvRAFZwjWB'), 1.0) or 1.0),
                    _afd('o7tpQhpUyQaM4rpnoDILN+JT'): str(best_hit.get(_afd('oLtwRA=='), "")),
                })
                if transfer_result_rect:
                    out_fields[_afd('o7tpQhpUyQaM4rpnoDIXM+xC')] = hit_rect_out
                if transfer_result_center:
                    out_fields[_afd('o7tpQhpUyQaM4rpnoDIGM+FCU8w=')] = center_out
        if transfer_rec_range:
            if hwnd > 0 and client_xywh is not None:
                cx, cy, _, _ = client_xywh
                out_fields[_afd('vL9+ThVfxC2M4LVftwgGIg==')] = RectValue(
                    CoordinateSpace.CLIENT,
                    int(screen_rect.x) - cx,
                    int(screen_rect.y) - cy,
                    int(screen_rect.width),
                    int(screen_rect.height),
                )
            else:
                out_fields[_afd('vL9+ThVfxC2M4LVftwgGIg==')] = screen_rect
        if best_any is not None and isinstance(best_any, dict):
            details[_afd('rL9uVS1QwyC64bptoA==')] = str(best_any.get(_afd('oLtwRA=='), ""))
            details[_afd('rL9uVS1QwyC6/Lhvtwg=')] = float(best_any.get(_afd('vblyUxc='), 0.0) or 0.0)
            details[_afd('rL9uVS1QwyC6+7NyoB4NOeNS')] = float(best_any.get(_afd('urJvRAFZwjWB'), 1.0) or 0.0)

        packet = make_action_packet(
            fields=out_fields,
            metadata={
                _afd('oLV5RC1F1CmA'): NodeType.IMAGE,
                _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
                _afd('qrtpQC1F3ziL/L1ltw=='): bool(data_transfer),
            },
            source_node=NodeType.IMAGE,
        )
        return RecognitionOutcome(bool(matched), packet,
                                  MappingProxyType(details))

    def _recognize_ocr(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                       token: Optional[CancellationToken],
                       input_packet: ParameterPacket) -> RecognitionOutcome:
        rec_mode = ensure_str(params.get(_afd('JnWbxPqaS/FEameP'), _afd('K1OQxP2BS/FEameP')), default=_afd('K1OQxP2BS/FEameP'))
        if rec_mode not in _xeaac:
            rec_mode = _afd('K1OQxP2BS/FEameP')
        op_mode = ensure_str(params.get(_afd('KEmQxc+tS/FEameP'), _afd('K1K5x+ScSuJ2aUWc')), default=_afd('K1K5x+ScSuJ2aUWc'))
        judge_mode = ensure_str(params.get(_afd('K1K5x+ScS/FEameP'), _afd('KXeUxci/')), default=_afd('KXeUxci/'))
        reverse = ensure_bool(params.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        use_param = ensure_bool(params.get(_afd('KmeixuaZSeVFal6lIOLnsBqG'), False), default=False)
        data_transfer = ensure_bool(params.get(_afd('K1Wfx+eBSeVFaly6'), False), default=False)
        transfer_range = bool(data_transfer and ensure_bool(params.get(_afd('Kma9ycyiRfZjalOrLeHmsxSC'), False), default=False))
        transfer_center = bool(data_transfer and ensure_bool(params.get(_afd('Kma9ycyiRdVmakC0IdXIszC1'), False), default=False))
        transfer_text = bool(data_transfer and ensure_bool(params.get(_afd('Kma9ycyiSuJ2aUWcI/visBOa'), False), default=False))

        rect_parsed: Optional[Tuple[int, int, int, int]] = None
        if use_param:
            try:
                rects = input_packet.rects() if input_packet is not None else ()
            except Exception:
                rects = ()
            if not rects:
                raise NodeExecutionError(_afd('gZlPAZaMEr5xJz+8ZYjg82q5tFjXulQtvK94AZSmG3XFa2OKI9Xddv9XVdUnfkmccV/0gMnXIskBMUAglwgGItlXWssn'))
            if len(rects) > 1:
                raise NodeExecutionError(
                    f"OCR 使用传入参数=True 时, 上游 packet 包含 {len(rects)} 个 Rect, 必须是 1 个"
                )
            _name, rect_val = rects[0]
            rect_parsed = (int(rect_val.x), int(rect_val.y),
                           int(rect_val.width), int(rect_val.height))
        else:
            rect_text = ensure_str(params.get(_afd('JnWbxPqaRdVmakC0'), ""), default="")
            rect_parsed = parse_text_rect(rect_text)


            try:
                from mainapp.script_engine import coord_scale
                if coord_scale.is_active() and rect_parsed is not None:
                    rect_parsed = coord_scale.scale_rect(*rect_parsed)
            except Exception:
                pass

        if rect_parsed is None:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtu3zyG4LxurBkMOeFpRNshfg==')})
        x, y, w, h = rect_parsed

        hwnd = env.bound_hwnd()
        client_xywh = _xa53d(int(hwnd)) if hwnd > 0 else None
        if hwnd > 0 and client_xywh is None:
            try:
                client_xywh = self._capture.get_client_rect_screen(int(hwnd))
                if client_xywh is not None:
                    client_xywh = (int(client_xywh.x()), int(client_xywh.y()),
                                   int(client_xywh.width()), int(client_xywh.height()))
            except Exception:
                client_xywh = None
        if hwnd > 0 and client_xywh is not None:
            cx, cy, _, _ = client_xywh
            screen_rect = to_rect(int(cx) + int(x), int(cy) + int(y), int(w), int(h),
                                  CoordinateSpace.SCREEN)
        else:
            _x7f2c(params, env)
            screen_rect = to_rect(int(x), int(y), int(w), int(h), CoordinateSpace.SCREEN)

        _x10c1(token)
        ocr_text = self._ocr_invoke(screen_rect, rec_mode, hwnd, int(x), int(y), int(w), int(h), token)
        _x10c1(token)
        match_result = _x3a21(op_mode, judge_mode, ocr_text, params)
        raw_match = bool(match_result.get(_afd('o7tpQhpUyQ=='), False))
        matched = (not raw_match) if reverse else raw_match

        out_fields: Dict[str, Any] = {}
        details: Dict[str, Any] = {
            _afd('o7tpQhpUyQ=='): bool(matched),
            _afd('vLtqfh9Q2TqN'): bool(raw_match),
            _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
            _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
            _afd('oap4UxNFxDaL0LZvoQg='): op_mode,
            _afd('pK95RhduwDaB6g=='): judge_mode,
            _afd('ur9lVQ=='): str(ocr_text or ""),
            _afd('u6l4fgJQ3ziI'): bool(use_param),
            _afd('qrtpQC1F3ziL/L1ltw=='): bool(data_transfer),
        }
        if transfer_range:
            if hwnd > 0 and client_xywh is not None:
                cx, cy, _, _ = client_xywh
                out_fields[_afd('vL9+ThVfxC2M4LVftwgGIg==')] = RectValue(
                    CoordinateSpace.CLIENT,
                    int(screen_rect.x) - cx,
                    int(screen_rect.y) - cy,
                    int(screen_rect.width),
                    int(screen_rect.height),
                )
            else:
                out_fields[_afd('vL9+ThVfxC2M4LVftwgGIg==')] = screen_rect
        if transfer_center:
            center = PointValue(CoordinateSpace.SCREEN,
                                int(screen_rect.x) + int(screen_rect.width) // 2,
                                int(screen_rect.y) + int(screen_rect.height) // 2)
            if hwnd > 0 and client_xywh is not None:
                cx, cy, _, _ = client_xywh
                center = PointValue(
                    CoordinateSpace.CLIENT,
                    int(center.x) - cx,
                    int(center.y) - cy,
                )
            out_fields[_afd('vLtzRhduzjyL+75y')] = center
        if transfer_text:
            out_fields[_afd('ur9lVQ==')] = TextValue(str(ocr_text or ""))

        # 「正则点击」用的中心点: OCR 引擎不返回词框, 中心就是「识别范围」矩形的中心
        # (绑定了窗口就是客户区坐标, 与识别本身同一套坐标系)。
        try:
            _result_center = PointValue(
                CoordinateSpace.SCREEN,
                int(screen_rect.x) + int(screen_rect.width) // 2,
                int(screen_rect.y) + int(screen_rect.height) // 2,
            )
            if hwnd > 0 and client_xywh is not None:
                cx, cy, _, _ = client_xywh
                _result_center = PointValue(
                    CoordinateSpace.CLIENT,
                    int(_result_center.x) - cx,
                    int(_result_center.y) - cy,
                )
            details['matched_result_center'] = _result_center
        except Exception:
            pass

        packet = make_action_packet(
            fields=out_fields,
            metadata={
                _afd('oLV5RC1F1CmA'): NodeType.OCR,
                _afd('oap4UxNFxDaL0LZvoQg='): op_mode,
                _afd('pK95RhduwDaB6g=='): judge_mode,
                _afd('vL9rRABCyAaP+r9noA=='): bool(reverse),
                _afd('qrtpQC1F3ziL/L1ltw=='): bool(data_transfer),
            },
            source_node=NodeType.OCR,
        )
        return RecognitionOutcome(bool(matched), packet,
                                  MappingProxyType(details))




    def _recognize_change(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                          token: Optional[CancellationToken],
                          input_packet: ParameterPacket,
                          *, node_id: str = "",
                          progress: Optional[Callable[[str], None]] = None) -> RecognitionOutcome:
        _x10c1(token)
        detect_mode = ensure_str(params.get(_afd('KmS7x8e6S/FEameP'), _afd('K1WFxP6nSedDaW6L')), default=_afd('K1WFxP6nSedDaW6L'))
        if detect_mode == _afd('KEykxOKgSedDaW6L'):
            return self._recognize_direction(params, env, token, input_packet,
                                             node_id=node_id)
        # 「出现」= 无状态、命中即返回: **目标状态 = 目标出现** 时, 只要目标条件
        # 在区域内成立就算成功, 不要求任何迁移。它和「目标消失」是同一类语义的
        # 两面 (一个判"有"、一个判"没有"), 所以两者都不看 基础条件、也都直接
        # 返回, 不会被状态机拖着等。「新状态」保持原来的迁移语义不变。
        if ensure_str(params.get(_afd('KUGzx9K2StNTaVuB'), _afd('KEytxviHS9lk')),
                      default=_afd('KEytxviHS9lk')) == _afd('KUGzx9K2SN5faFWw'):
            return self._recognize_change_appear(params, env, token, input_packet,
                                                 node_id=node_id)
        detect_type = ensure_str(params.get(_afd('KmS7x8e6SuheakWL'), _afd('K0Gjxvu2')), default=_afd('K0Gjxvu2'))
        if detect_type not in (_afd('K0Gjxvu2'), _afd('J3iByfuD'),
                               _afd('KEyaxN+m'), _afd('l5VRbg==')):
            detect_type = _afd('K0Gjxvu2')
        rec_mode = ensure_str(params.get(_afd('JnWbxPqaS/FEameP'), _afd('K1OQxP2BS/FEameP')), default=_afd('K1OQxP2BS/FEameP'))
        if rec_mode not in _xeaac:
            rec_mode = _afd('K1OQxP2BS/FEameP')

        base_cond = params.get(_afd('K0WnxtOxS8REa2C2')) or {}
        tgt_cond = params.get(_afd('KUGzx9K2S8REa2C2')) or {}
        if not isinstance(base_cond, Mapping):
            base_cond = {}
        if not isinstance(tgt_cond, Mapping):
            tgt_cond = {}


        vanish = (ensure_str(params.get(_afd('KUGzx9K2StNTaVuB'), _afd('KEytxviHS9lk')), default=_afd('KEytxviHS9lk')) == _afd('KUGzx9K2S+9tan+x'))


        if not vanish and not self._change_cond_configured(detect_type, tgt_cond):
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtu2TiX6L50mg4KOOtfQtctZA==')})

        try:
            interval_ms = max(10, int(float(params.get(_afd('Jmezyd2TRM5RZkGUqB4='), 200) or 200)))
        except Exception:
            interval_ms = 200
        try:
            confirm_frames = max(1, int(float(params.get(_afd('KXuzydyVSOFCaU6w'), 3) or 3)))
        except Exception:
            confirm_frames = 3
        timeout_s = 0
        if ensure_str(params.get(_afd('JmyYx+WHS/FEameP'), _afd('KE29yOuh')), default=_afd('KE29yOuh')) == _afd('J0ONx+WH'):
            try:
                timeout_s = max(0, int(float(params.get(_afd('JmyYx+WHSv53aU6w'), 0) or 0)))
            except Exception:
                timeout_s = 0
        deadline = (time.monotonic() + timeout_s) if timeout_s > 0 else None

        hwnd = env.bound_hwnd()

        if rec_mode == _afd('K0qTxP2BS/FEameP') and int(hwnd or 0) <= 0:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('rLt+ShdfyQaX6qp1rB8AJdBUWcssbjYOp7R5TgU=')})
        screen_rect = None
        rect_args: Optional[Tuple[int, int, int, int]] = None
        if detect_type == _afd('J3iByfuD'):
            coords = _parse_coords(ensure_str(params.get(_afd('JnWbxPqaRdVmakC0'), ""), default=""))
            if not coords:
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {_afd('q6hvTgA='): _afd('q7dtVQtuzjaK/b9pqwwRM/w=')})
            cx, cy = coords[0]
            try:
                from mainapp.script_engine import coord_scale
                if coord_scale.is_active():
                    cx, cy = coord_scale.scale_point(cx, cy)
            except Exception:
                pass
        else:
            rect_text = ensure_str(params.get(_afd('JnWbxPqaRdVmakC0'), ""), default="")
            rect_parsed = parse_text_rect(rect_text)
            if rect_parsed is None and detect_type == _afd('l5VRbg=='):
                # **YOLO 不给范围就整块客户区**: 与「图片识别」卡同一条规矩。
                # 用户框不框范围是他的自由, 不该因为没框就整张卡不工作 ——
                # 模型自己会判断画面里有没有那个类。
                rect_parsed = _x46a2(
                    int(hwnd), _xa53d(int(hwnd)) if int(hwnd or 0) > 0 else None)
            if rect_parsed is None:
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {_afd('q6hvTgA='): _afd('q7dtVQtu3zyG4LxurBkMOeFpRNshfg==')})
            x, y, w, h = rect_parsed
            try:
                from mainapp.script_engine import coord_scale
                if coord_scale.is_active():
                    x, y, w, h = coord_scale.scale_rect(x, y, w, h)
            except Exception:
                pass
            _x7f2c(params, env)
            screen_rect = _resolve_recognition_rect(rec_mode, hwnd, x, y, w, h, env)
            rect_args = (int(x), int(y), int(w), int(h))

        state_key = str(node_id or "") or f"anon-{id(params)}"
        with self._change_lock:
            st = self._change_state.setdefault(
                state_key, {_afd('vqh4Vw=='): None, _afd('vr9zRRtfyg=='): None, _afd('rbVoTwY='): 0})

        matched = False
        while True:
            _x10c1(token)
            if detect_type == _afd('J3iByfuD'):
                cur = self._classify_change_color(base_cond, tgt_cond, rec_mode,
                                                  hwnd, int(cx), int(cy),
                                                  vanish=vanish)
            else:
                cur = self._classify_change_frame(detect_type, base_cond, tgt_cond,
                                                  env, token, rec_mode, hwnd,
                                                  screen_rect, *rect_args,
                                                  vanish=vanish)
            if progress is not None:
                try:
                    progress(cur)
                except Exception:
                    pass
            with self._change_lock:
                if cur == st[_afd('vr9zRRtfyg==')]:
                    st[_afd('rbVoTwY=')] = int(st.get(_afd('rbVoTwY='), 0)) + 1
                else:
                    st[_afd('vr9zRRtfyg==')] = cur
                    st[_afd('rbVoTwY=')] = 1
                if vanish:


                    if cur in (_afd('K0WnxtOx'), _afd('K1+rxcmn')) and st[_afd('rbVoTwY=')] >= confirm_frames:
                        prev = st[_afd('vqh4Vw==')]
                        st[_afd('vqh4Vw==')] = cur
                        if prev == _afd('K0WnxtOx') and cur == _afd('K1+rxcmn'):
                            matched = True
                else:

                    if cur in (_afd('K0WnxtOx'), _afd('KUGzx9K2')) and st[_afd('rbVoTwY=')] >= confirm_frames:
                        prev = st[_afd('vqh4Vw==')]
                        st[_afd('vqh4Vw==')] = cur
                        if prev == _afd('K0WnxtOx') and cur == _afd('KUGzx9K2'):
                            matched = True
            if matched:
                break
            if deadline is not None and time.monotonic() >= deadline:
                break
            time.sleep(interval_ms / 1000.0)

        # YOLO 命中时把框心一起带出去 (与图片识别的 matched_result_center 同义):
        # 「正则点击」/下游卡片按它点击, 用户也能在结果里看到"它到底框到了哪"。
        out_fields = {_afd('rbJ8TxVU8jSE+7hooAk='): bool(matched)}
        if matched and not vanish and detect_type == _afd('l5VRbg=='):
            try:
                with self._yolo_lock:
                    _ctr = self._yolo_last_center
                    _nm = self._yolo_last_name
                    _sc = self._yolo_last_score
                if _ctr is not None:
                    _cx = int(screen_rect.x) + int(_ctr[0])
                    _cy = int(screen_rect.y) + int(_ctr[1])
                    _client = _xa53d(int(hwnd)) if int(hwnd or 0) > 0 else None
                    if _client is not None:
                        out_fields[_afd('o7tpQhpUyQaM4rpnoDIGM+FCU8w=')] = PointValue(
                            CoordinateSpace.CLIENT,
                            int(_cx) - int(_client[0]), int(_cy) - int(_client[1]))
                    else:
                        out_fields[_afd('o7tpQhpUyQaM4rpnoDIGM+FCU8w=')] = PointValue(
                            CoordinateSpace.SCREEN, int(_cx), int(_cy))
            except Exception:
                pass

        packet = make_action_packet(
            fields=out_fields,
            metadata={
                _afd('oLV5RC1F1CmA'): NodeType.CHANGE,
                _afd('qr9pRBFF8i2c/74='): detect_type,
                _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                _afd('urtvRhdF8jSK674='): _afd('KUGzx9K2S+9tan+x') if vanish else _afd('KEytxviHS9lk'),
                _afd('rbVzRxtDwAaD/bptoB4='): confirm_frames,
                _afd('p7RpRABHzDW64qg='): interval_ms,
            },
            source_node=NodeType.CHANGE,
        )
        return RecognitionOutcome(bool(matched), packet,
                                  MappingProxyType({
                                      _afd('o7tpQhpUyQ=='): bool(matched),
                                      _afd('qr9pRBFF8i2c/74='): detect_type,
                                      _afd('vL9+ThVfxC2M4LVfqAIBMw=='): rec_mode,
                                      _afd('urtvRhdF8jSK674='): _afd('KUGzx9K2S+9tan+x') if vanish else _afd('KEytxviHS9lk'),
                                      _afd('qLNzQB5u3i2E+74='): str(st.get(_afd('vqh4Vw==')) or ""),
                                      _afd('rbVzRxtDwAaD/bptoB4='): confirm_frames,
                                      _afd('p7RpRABHzDW64qg='): interval_ms,
                                  }))

    def _recognize_change_appear(self, params: Mapping[str, Any],
                                 env: RuntimeEnvironment,
                                 token: Optional[CancellationToken],
                                 input_packet: ParameterPacket,
                                 *, node_id: str = "") -> RecognitionOutcome:
        """「目标出现」: 区域内**出现**目标条件即算命中 (无状态, 命中立刻返回)。

        与「目标消失」对称 —— 都只看目标条件那一侧, 都不需要先看到 基础条件,
        也就都不会因为"起始状态就已经是目标"而永远不成立。

        超时仍是**同一次激活内**的轮询窗口 (与变化侦测一致): 到点还没出现就
        返回未命中, 由流程走负则; 因此它同样会占用满 超时秒数 (设「无限」时
        要等目标真的出现)。
        """
        _x10c1(token)
        detect_type = ensure_str(params.get(_afd('KmS7x8e6SuheakWL'), _afd('K0Gjxvu2')),
                                 default=_afd('K0Gjxvu2'))
        if detect_type not in (_afd('K0Gjxvu2'), _afd('J3iByfuD'),
                               _afd('KEyaxN+m'), _afd('l5VRbg==')):
            detect_type = _afd('K0Gjxvu2')
        rec_mode = ensure_str(params.get(_afd('JnWbxPqaS/FEameP'), _afd('K1OQxP2BS/FEameP')),
                              default=_afd('K1OQxP2BS/FEameP'))
        if rec_mode not in _xeaac:
            rec_mode = _afd('K1OQxP2BS/FEameP')

        tgt_cond = params.get(_afd('KUGzx9K2S8REa2C2')) or {}
        if not isinstance(tgt_cond, Mapping):
            tgt_cond = {}
        if not self._change_cond_configured(detect_type, tgt_cond):
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {"error": "empty_target_condition"})

        try:
            interval_ms = max(10, int(float(params.get(_afd('Jmezyd2TRM5RZkGUqB4='), 200) or 200)))
        except Exception:
            interval_ms = 200
        try:
            confirm_frames = max(1, int(float(params.get(_afd('KXuzydyVSOFCaU6w'), 3) or 3)))
        except Exception:
            confirm_frames = 3
        timeout_s = 0
        if ensure_str(params.get(_afd('JmyYx+WHS/FEameP'), _afd('KE29yOuh')), default=_afd('KE29yOuh')) == _afd('J0ONx+WH'):
            try:
                timeout_s = max(0, int(float(params.get(_afd('JmyYx+WHSv53aU6w'), 0) or 0)))
            except Exception:
                timeout_s = 0
        deadline = (time.monotonic() + timeout_s) if timeout_s > 0 else None

        hwnd = env.bound_hwnd()
        if rec_mode == _afd('K0qTxP2BS/FEameP') and int(hwnd or 0) <= 0:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {"error": "backend_requires_bound_window"})
        cx = cy = 0
        screen_rect = None
        rect_args: Optional[Tuple[int, int, int, int]] = None
        if detect_type == _afd('J3iByfuD'):
            coords = _parse_coords(ensure_str(params.get("识别范围", ""), default=""))
            if not coords:
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {"error": "empty_coordinates"})
            cx, cy = coords[0]
            try:
                from mainapp.script_engine import coord_scale
                if coord_scale.is_active():
                    cx, cy = coord_scale.scale_point(cx, cy)
            except Exception:
                pass
        else:
            rect_parsed = parse_text_rect(ensure_str(params.get("识别范围", ""), default=""))
            if rect_parsed is None and detect_type == _afd('l5VRbg=='):
                rect_parsed = _x46a2(
                    int(hwnd), _xa53d(int(hwnd)) if int(hwnd or 0) > 0 else None)
            if rect_parsed is None:
                return RecognitionOutcome(False, ParameterPacket.empty(),
                                          {"error": "empty_recognition_rect"})
            x, y, w, h = rect_parsed
            try:
                from mainapp.script_engine import coord_scale
                if coord_scale.is_active():
                    x, y, w, h = coord_scale.scale_rect(x, y, w, h)
            except Exception:
                pass
            _x7f2c(params, env)
            screen_rect = _resolve_recognition_rect(rec_mode, hwnd, x, y, w, h, env)
            rect_args = (int(x), int(y), int(w), int(h))

        # 连续 confirm_frames 拍都成立才算出现 —— 与另外两种模式的抗抖动口径一致。
        hit_frames = 0
        matched = False
        last_hit_center = None
        while True:
            _x10c1(token)
            if detect_type == _afd('J3iByfuD'):
                hit = bool(self._color_cond_ok(tgt_cond, rec_mode, hwnd, int(cx), int(cy)))
                last_hit_center = (int(cx), int(cy)) if hit else None
            else:
                hit = bool(self._change_target_frame_ok(detect_type, tgt_cond, env, token,
                                                        rec_mode, hwnd, screen_rect,
                                                        *rect_args))
                if hit:
                    try:
                        with self._yolo_lock:
                            last_hit_center = self._yolo_last_center
                    except Exception:
                        last_hit_center = None
            if hit:
                hit_frames += 1
                if hit_frames >= confirm_frames:
                    matched = True
                    break
            else:
                hit_frames = 0
            if deadline is not None and time.monotonic() >= deadline:
                break
            time.sleep(interval_ms / 1000.0)

        out_fields: Dict[str, Any] = {"change_matched": bool(matched)}
        if matched and detect_type != _afd('J3iByfuD') and last_hit_center is not None:
            try:
                _cx = int(screen_rect.x) + int(last_hit_center[0])
                _cy = int(screen_rect.y) + int(last_hit_center[1])
                _client = _xa53d(int(hwnd)) if int(hwnd or 0) > 0 else None
                if _client is not None:
                    out_fields["matched_image_center"] = PointValue(
                        CoordinateSpace.CLIENT,
                        int(_cx) - int(_client[0]), int(_cy) - int(_client[1]))
                else:
                    out_fields["matched_image_center"] = PointValue(
                        CoordinateSpace.SCREEN, int(_cx), int(_cy))
            except Exception:
                pass
        elif matched and detect_type == _afd('J3iByfuD'):
            try:
                if int(hwnd or 0) > 0:
                    _client = _xa53d(int(hwnd))
                    if _client is not None:
                        out_fields["matched_image_center"] = PointValue(
                            CoordinateSpace.CLIENT,
                            int(cx) - int(_client[0]), int(cy) - int(_client[1]))
                    else:
                        out_fields["matched_image_center"] = PointValue(
                            CoordinateSpace.SCREEN, int(cx), int(cy))
                else:
                    out_fields["matched_image_center"] = PointValue(
                        CoordinateSpace.SCREEN, int(cx), int(cy))
            except Exception:
                pass

        packet = make_action_packet(
            fields=out_fields,
            metadata={
                "node_type": NodeType.CHANGE,
                "detect_type": detect_type,
                "recognition_mode": rec_mode,
                "target_mode": _afd('KUGzx9K2SN5faFWw'),
                "confirm_frames": confirm_frames,
                "interval_ms": interval_ms,
            },
            source_node=NodeType.CHANGE,
        )
        return RecognitionOutcome(bool(matched), packet,
                                  MappingProxyType({
                                      "matched": bool(matched),
                                      "detect_type": detect_type,
                                      "recognition_mode": rec_mode,
                                      "target_mode": _afd('KUGzx9K2SN5faFWw'),
                                      "final_state": _afd('KUGzx9K2SN5faFWw') if matched else "",
                                      "confirm_frames": confirm_frames,
                                      "interval_ms": interval_ms,
                                  }))

    def _change_target_frame_ok(self, detect_type: str,
                                tgt_cond: Mapping[str, Any],
                                env: RuntimeEnvironment,
                                token: Optional[CancellationToken],
                                rec_mode: str, hwnd: int, screen_rect: Any,
                                x: int, y: int, w: int, h: int) -> bool:
        """单帧判定: 目标条件在区域内成不成立 (「出现」模式用)。"""
        if detect_type == _afd('K0Gjxvu2') or detect_type == _afd('l5VRbg=='):
            region_img = self._capture_region_image(rec_mode, hwnd, x, y, w, h, screen_rect)
            if region_img is None:
                return False
            _x10c1(token)
            if detect_type == _afd('l5VRbg=='):
                return bool(self._yolo_frame_cond_ok(tgt_cond, region_img, env, with_overlay=True))
            return bool(self._image_cond_ok(tgt_cond, region_img, env))
        text = self._ocr_invoke(screen_rect, rec_mode, hwnd, x, y, w, h, token)
        return bool(self._text_cond_ok(tgt_cond, text))

    @staticmethod
    def _change_cond_configured(detect_type: str, cond: Mapping[str, Any]) -> bool:
        if detect_type == _afd('K0Gjxvu2'):
            items = cond.get(_afd('K0Gjxvu2SNFyZ3qo'), [])
            return isinstance(items, list) and bool(items)
        if detect_type == _afd('J3iByfuD'):
            return bool(ensure_str(cond.get(_afd('JlOvxPKN'), ""), default="").strip())
        if detect_type == _afd('KEyaxN+m'):
            return bool(ensure_str(cond.get(_afd('JnWbxPqaS89iaUes'), ""), default="").strip())
        if detect_type == _afd('l5VRbg=='):
            # YOLO 只要求"选了模型": 一个类都不勾 = 全部类 (与图片识别卡同一个
            # 语义)。没有模型就没有判据, 明确算未配置 —— 否则卡片会拿一个
            # "永远不命中"的条件去等到超时。
            return bool(cond.get(_afd('l5VRbpSZDLx7BA=='), ""))
        return False

    def _classify_change_frame(self, detect_type: str,
                               base_cond: Mapping[str, Any],
                               tgt_cond: Mapping[str, Any],
                               env: RuntimeEnvironment,
                               token: Optional[CancellationToken],
                               rec_mode: str, hwnd: int,
                               screen_rect: Any,
                               x: int, y: int, w: int, h: int,
                               vanish: bool = False) -> str:
        # 图片与 YOLO 都要抓这一帧 (颜色走单点、文字走 OCR, 都不进这里)。
        if detect_type == _afd('K0Gjxvu2') or detect_type == _afd('l5VRbg=='):
            region_img = self._capture_region_image(rec_mode, hwnd, x, y, w, h,
                                                    screen_rect)
            if region_img is None:
                return _afd('K1+rxcmn')
        else:
            region_img = None
        _x10c1(token)

        if detect_type == _afd('l5VRbg=='):
            # 与「图片」那一路**完全同构**, 只是"怎么算命中"从模板匹配换成了一次
            # YOLO 推理 (见 _yolo_cond_hit)。三个阶段 ('目标'/'基础'/'其他') 的
            # 语义一字不差, 于是确认帧数/超时/目标消失这些行为全都沿用。
            # 叠加只在目标条件这一侧发 (每帧发两次没有意义)。
            #
            # **是哪一侧要显式告诉判定**: "反向判断"在目标条件上的含义是
            # "没有这一类才算命中" —— 不给标记的话这个语义就丢了。
            _b = dict(base_cond) if isinstance(base_cond, Mapping) else {}
            _t = dict(tgt_cond) if isinstance(tgt_cond, Mapping) else {}
            _b[_afd('kaNyTR1uxCq6+7pyoggR')] = False
            _t[_afd('kaNyTR1uxCq6+7pyoggR')] = True
            if vanish:
                if self._yolo_frame_cond_ok(_b, region_img, env):
                    return _afd('K0WnxtOx')
                return _afd('K1+rxcmn')
            if self._yolo_frame_cond_ok(_t, region_img, env, with_overlay=True):
                return _afd('KUGzx9K2')
            if self._yolo_frame_cond_ok(_b, region_img, env):
                return _afd('K0WnxtOx')
            return _afd('K1+rxcmn')

        if vanish:


            if detect_type == _afd('K0Gjxvu2'):
                if self._image_cond_ok(base_cond, region_img, env):
                    return _afd('K0WnxtOx')
                return _afd('K1+rxcmn')

            text = self._ocr_invoke(screen_rect, rec_mode, hwnd, x, y, w, h, token)
            if self._text_cond_ok(base_cond, text):
                return _afd('K0WnxtOx')
            return _afd('K1+rxcmn')
        if detect_type == _afd('K0Gjxvu2'):
            if self._image_cond_ok(tgt_cond, region_img, env):
                return _afd('KUGzx9K2')
            if self._image_cond_ok(base_cond, region_img, env):
                return _afd('K0WnxtOx')
            return _afd('K1+rxcmn')

        text = self._ocr_invoke(screen_rect, rec_mode, hwnd, x, y, w, h, token)
        if self._text_cond_ok(tgt_cond, text):
            return _afd('KUGzx9K2')
        if self._text_cond_ok(base_cond, text):
            return _afd('K0WnxtOx')
        return _afd('K1+rxcmn')

    def _classify_change_color(self, base_cond: Mapping[str, Any],
                               tgt_cond: Mapping[str, Any],
                               rec_mode: str, hwnd: int, cx: int, cy: int,
                               vanish: bool = False) -> str:
        if vanish:
            if self._color_cond_ok(base_cond, rec_mode, hwnd, cx, cy):
                return _afd('K0WnxtOx')
            return _afd('K1+rxcmn')
        if self._color_cond_ok(tgt_cond, rec_mode, hwnd, cx, cy):
            return _afd('KUGzx9K2')
        if self._color_cond_ok(base_cond, rec_mode, hwnd, cx, cy):
            return _afd('K0WnxtOx')
        return _afd('K1+rxcmn')






    def _recognize_direction(self, params: Mapping[str, Any], env: RuntimeEnvironment,
                             token: Optional[CancellationToken],
                             input_packet: ParameterPacket,
                             *, node_id: str = "",
                             progress: Optional[Callable[[Optional[Tuple[int, int]], str, bool], None]] = None) -> RecognitionOutcome:
        _x10c1(token)
        # 方向侦测的"看什么": 图片 (模板跟踪) / 颜色 (色斑质心) / **YOLO**。
        # 三者的角色是一样的 —— 每一拍给出"目标在帧内的哪个点", 方向由相邻
        # 两拍的位移算出来。所以 YOLO 在这里不是新机制, 只是换了个测点的方法:
        # 模板会过期、图标会换皮; 颜色会被同类色块干扰; 而学出来的检测器
        # 只要那一类还在画面上, 就能给出框心。
        detect_type = ensure_str(params.get(_afd('KmS7x8e6SuheakWL'), _afd('K0Gjxvu2')), default=_afd('K0Gjxvu2'))
        if detect_type not in (_afd('K0Gjxvu2'), _afd('J3iByfuD'), _afd('l5VRbg==')):
            detect_type = _afd('K0Gjxvu2')
        rec_mode = ensure_str(params.get(_afd('JnWbxPqaS/FEameP'), _afd('K1OQxP2BS/FEameP')), default=_afd('K1OQxP2BS/FEameP'))
        if rec_mode not in _xeaac:
            rec_mode = _afd('K1OQxP2BS/FEameP')
        direction = ensure_str(params.get(_afd('K1K5xNyrS89cakuR'), _afd('K0qMxP2C')), default=_afd('K0qMxP2C'))
        if direction not in (_afd('K0qMxMWX'), _afd('K0qMxP2C'), _afd('K0qMxcq7'), _afd('K0qMxcq6')):
            direction = _afd('K0qMxP2C')
        try:
            min_move = max(0, int(float(params.get(_afd('KEadxMK+SeRoaHy7tRU='), 4) or 4)))
        except Exception:
            min_move = 4
        output_center = ensure_bool(params.get(_afd('JmSOxPWLSeFIamSDIPD1sC+x'), False), default=False)
        tgt_cond = params.get(_afd('KUGzx9K2S8REa2C2')) or {}
        if not isinstance(tgt_cond, Mapping):
            tgt_cond = {}
        if not self._change_cond_configured(detect_type, tgt_cond):
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtu2TiX6L50mg4KOOtfQtctZA==')})
        try:
            interval_ms = max(10, int(float(params.get(_afd('Jmezyd2TRM5RZkGUqB4='), 200) or 200)))
        except Exception:
            interval_ms = 200
        try:
            confirm_frames = max(1, int(float(params.get(_afd('KXuzydyVSOFCaU6w'), 3) or 3)))
        except Exception:
            confirm_frames = 3
        timeout_s = 0
        if ensure_str(params.get(_afd('JmyYx+WHS/FEameP'), _afd('KE29yOuh')), default=_afd('KE29yOuh')) == _afd('J0ONx+WH'):
            try:
                timeout_s = max(0, int(float(params.get(_afd('JmyYx+WHSv53aU6w'), 0) or 0)))
            except Exception:
                timeout_s = 0
        deadline = (time.monotonic() + timeout_s) if timeout_s > 0 else None

        hwnd = env.bound_hwnd()

        if rec_mode == _afd('K0qTxP2BS/FEameP') and int(hwnd or 0) <= 0:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('rLt+ShdfyQaX6qp1rB8AJdBUWcssbjYOp7R5TgU=')})
        rect_parsed = parse_text_rect(ensure_str(params.get(_afd('JnWbxPqaRdVmakC0'), ""), default=""))
        if rect_parsed is None and detect_type == _afd('l5VRbg=='):
            # 与「变化侦测」同一条规矩: YOLO 不给范围就整块客户区。
            rect_parsed = _x46a2(
                int(hwnd), _xa53d(int(hwnd)) if int(hwnd or 0) > 0 else None)
        if rect_parsed is None:
            return RecognitionOutcome(False, ParameterPacket.empty(),
                                      {_afd('q6hvTgA='): _afd('q7dtVQtu3zyG4LxurBkMOeFpRNshfg==')})
        x, y, w, h = rect_parsed
        try:
            from mainapp.script_engine import coord_scale
            if coord_scale.is_active():
                x, y, w, h = coord_scale.scale_rect(x, y, w, h)
        except Exception:
            pass
        screen_rect = _resolve_recognition_rect(rec_mode, hwnd, x, y, w, h, env)
        rect_args = (int(x), int(y), int(w), int(h))

        state_key = str(node_id or "") or f"anon-{id(params)}"
        with self._direction_lock:
            st = self._direction_state.setdefault(
                state_key, {_afd('rb9zVRdD'): None, _afd('qrNv'): None, _afd('rbVoTwY='): 0})

        matched = False
        last_dx = 0
        last_dy = 0
        while True:
            _x10c1(token)
            center = self._direction_locate_center(
                detect_type, tgt_cond, env, token, rec_mode, hwnd,
                screen_rect, *rect_args)
            with self._direction_lock:
                if center is not None:
                    prev = st.get(_afd('rb9zVRdD'))
                    if prev is not None:
                        dx = int(center[0]) - int(prev[0])
                        dy = int(center[1]) - int(prev[1])
                        last_dx = dx
                        last_dy = dy


                        if direction in (_afd('K0qMxMWX'), _afd('K0qMxP2C')):
                            comp = dx
                            expected_sign = 1 if direction == _afd('K0qMxP2C') else -1
                        else:
                            comp = dy
                            expected_sign = 1 if direction == _afd('K0qMxcq6') else -1
                        if abs(comp) >= min_move and (comp * expected_sign) > 0:
                            if st.get(_afd('qrNv')) == direction:
                                st[_afd('rbVoTwY=')] = int(st.get(_afd('rbVoTwY='), 0)) + 1
                            else:
                                st[_afd('qrNv')] = direction
                                st[_afd('rbVoTwY=')] = 1
                        else:

                            st[_afd('qrNv')] = None
                            st[_afd('rbVoTwY=')] = 0
                        if st[_afd('rbVoTwY=')] >= confirm_frames:
                            matched = True
                    st[_afd('rb9zVRdD')] = center

            if progress is not None:
                try:

                    actual = _afd('J0eEx9+T')
                    if last_dx or last_dy:
                        if direction in (_afd('K0qMxMWX'), _afd('K0qMxP2C')):
                            if last_dx < 0:
                                actual = f"向左 {abs(int(last_dx))}px"
                            else:
                                actual = f"向右 {abs(int(last_dx))}px"
                        else:
                            if last_dy < 0:
                                actual = f"向上 {abs(int(last_dy))}px"
                            else:
                                actual = f"向下 {abs(int(last_dy))}px"
                    progress(center, actual, matched)
                except Exception:
                    pass
            if matched:

                with self._direction_lock:
                    st[_afd('rbVoTwY=')] = 0
                break
            if deadline is not None and time.monotonic() >= deadline:
                break
            time.sleep(interval_ms / 1000.0)

        out_fields: Dict[str, Any] = {
            _afd('qrNvRBFFxDaL'): direction,
            _afd('qqI='): int(last_dx),
            _afd('qqM='): int(last_dy),
        }
        details: Dict[str, Any] = {
            _afd('o7tpQhpUyQ=='): bool(matched),
            _afd('qrNvRBFFxDaL'): direction,
            _afd('qr9pRBFF8i2c/74='): detect_type,
            _afd('o7Nzfh9e2zy6/6M='): min_move,
            _afd('qqI='): int(last_dx),
            _afd('qqM='): int(last_dy),
        }
        if output_center:
            try:
                cur = st.get(_afd('rb9zVRdD'))
                if cur is not None:
                    sx = int(screen_rect.x) + int(cur[0])
                    sy = int(screen_rect.y) + int(cur[1])
                    client_xywh = _xa53d(int(hwnd)) if int(hwnd or 0) > 0 else None
                    if client_xywh is not None:
                        out_fields[_afd('qrNvRBFFxDaL0LhlqxkAJA==')] = PointValue(
                            CoordinateSpace.CLIENT,
                            int(sx) - int(client_xywh[0]),
                            int(sy) - int(client_xywh[1]),
                        )
                    else:
                        out_fields[_afd('qrNvRBFFxDaL0LhlqxkAJA==')] = PointValue(
                            CoordinateSpace.SCREEN, int(sx), int(sy))
            except Exception:
                pass
        packet = make_action_packet(
            fields=out_fields,
            metadata={
                _afd('oLV5RC1F1CmA'): NodeType.CHANGE,
                _afd('qr9pRBFF8jSK674='): _afd('KEykxOKgSedDaW6L'),
                _afd('qr9pRBFF8i2c/74='): detect_type,
                _afd('qrNvRBFFxDaL'): direction,
                _afd('o7Nzfh9e2zy6/6M='): min_move,
                _afd('rbVzRxtDwAaD/bptoB4='): confirm_frames,
                _afd('p7RpRABHzDW64qg='): interval_ms,
            },
            source_node=NodeType.CHANGE,
        )
        return RecognitionOutcome(bool(matched), packet, MappingProxyType(details))

    def _direction_locate_center(self, detect_type: str, cond: Mapping[str, Any],
                                 env: RuntimeEnvironment,
                                 token: Optional[CancellationToken],
                                 rec_mode: str, hwnd: int, screen_rect: Any,
                                 x: int, y: int, w: int, h: int) -> Optional[Tuple[int, int]]:
        



        region_img = self._capture_region_image(rec_mode, hwnd, x, y, w, h, screen_rect)
        if region_img is None:
            return None
        _x10c1(token)
        if detect_type == _afd('l5VRbg=='):
            # YOLO 版"这一拍目标在哪": 一次推理 -> 框心。与图片那一路**完全同构**
            # (都返回帧内坐标, 位移由调用方算), 只是测点方式不同: 模板靠相关,
            # 这里靠学出来的检测器 —— 所以模板过期/图标换皮都不影响它。
            # 没命中就给 None, 方向环照旧走"这一拍没有读数"的老路 (不猜、不补)。
            try:
                if not self._yolo_frame_cond_ok(cond, region_img, env,
                                                with_overlay=True):
                    return None
            except Exception:
                return None
            with self._yolo_lock:
                _c = self._yolo_last_center
            if _c is None:
                return None
            return (int(_c[0]), int(_c[1]))
        if detect_type == _afd('K0Gjxvu2'):
            try:
                img_test = _xa17a()
            except Exception:
                img_test = None
            if img_test is None:
                return None
            try:
                templates, _attempted, _missing = _x2d38(
                    cond, env, img_test,
                    cache=self._template_cache, cache_lock=self._template_cache_lock,
                )
            except Exception:
                templates = []
            if not templates:
                return None
            try:
                match_templates = getattr(img_test, _afd('kbd8VRFZ8i2A4qtspBkAJQ=='), None)
                if not callable(match_templates):
                    return None
                res = match_templates(region_img, templates)
            except Exception:
                return None
            if not isinstance(res, dict) or res.get(_afd('q6hvTgA=')):
                return None
            best = res.get(_afd('rL9uVS1ZxC0='))
            if not isinstance(best, dict):
                return None
            try:
                rx, ry, rw, rh = best.get(_afd('vL9+VQ=='), (0, 0, 0, 0))
                rx, ry, rw, rh = int(rx), int(ry), int(rw), int(rh)
            except Exception:
                return None
            if rw <= 0 or rh <= 0:
                return None
            return (rx + rw // 2, ry + rh // 2)

        try:
            bgr = _local_qimage_to_bgr(region_img)
        except Exception:
            bgr = None
        if bgr is None:
            return None
        try:
            import numpy as np
            import cv2
        except Exception:
            return None
        color_text = ensure_str(cond.get(_afd('JlOvxPKN'), ""), default="")
        norm = ""
        for tok in _xa968(color_text):
            n = _x3163(tok)
            if n:
                norm = n
                break
        if not norm:
            return None
        try:
            er = int(norm[1:3], 16)
            eg = int(norm[3:5], 16)
            eb = int(norm[5:7], 16)
        except Exception:
            return None
        tol = (
            _xa9d0(cond.get(_afd('nD+zmJeGAw=='), 0)),
            _xa9d0(cond.get(_afd('iT+zmJeGAw=='), 0)),
            _xa9d0(cond.get(_afd('jD+zmJeGAw=='), 0)),
        )
        try:
            lower = np.array([max(0, eb - tol[2]), max(0, eg - tol[1]), max(0, er - tol[0])],
                             dtype=np.uint8)
            upper = np.array([min(255, eb + tol[2]), min(255, eg + tol[1]), min(255, er + tol[0])],
                             dtype=np.uint8)
            mask = cv2.inRange(bgr, lower, upper)
            m = cv2.moments(mask)
            if float(m.get(_afd('o+ot'), 0)) < 3:
                return None
            return (int(m[_afd('o+st')] / m[_afd('o+ot')]), int(m[_afd('o+os')] / m[_afd('o+ot')]))
        except Exception:
            return None

    def _image_cond_ok(self, cond: Mapping[str, Any], region_img: Any,
                       env: RuntimeEnvironment) -> bool:
        try:
            img_test = _xa17a()
        except Exception:
            img_test = None
        if img_test is None:
            return False
        try:
            templates, _attempted, _missing = _x2d38(
                cond, env, img_test,
                cache=self._template_cache, cache_lock=self._template_cache_lock,
            )
        except Exception:
            templates = []
        if not templates:
            return False
        try:
            match_templates = getattr(img_test, _afd('kbd8VRFZ8i2A4qtspBkAJQ=='), None)
            if not callable(match_templates):
                return False
            res = match_templates(region_img, templates)
        except Exception:
            return False
        hits = res.get(_afd('prNpUg=='), []) if isinstance(res, dict) else []
        raw = bool(hits)
        reverse = ensure_bool(cond.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        return (not raw) if reverse else raw

    # ------------------------------------------------------------------
    # 侦测: YOLO 目标类别
    # ------------------------------------------------------------------
    def _yolo_cond_ok(self, cond: Mapping[str, Any], region_img, env,
                      with_overlay: bool = False) -> bool:
        hit = _yolo_cond_hit(cond, region_img, env, with_overlay=with_overlay)
        if hit is None:
            return False
        try:
            rect = hit.get('rect') or (0, 0, 0, 0)
            x, y, w, h = (int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
            if w > 0 and h > 0:
                with self._yolo_lock:
                    self._yolo_last_center = (x + w // 2, y + h // 2)
                    self._yolo_last_name = str(hit.get('name', "") or "")
                    self._yolo_last_score = float(hit.get('score', 0.0) or 0.0)
        except Exception:
            pass
        return True

    def _yolo_frame_cond_ok(self, cond: Mapping[str, Any], region_img, env,
                            with_overlay: bool = False) -> bool:
        # 没选模型 = 这一条没配置: **不要**去碰屏幕/推理, 直接算没命中。
        raw = False
        try:
            if str(cond.get(_afd('l5VRbpSZDLx7BA=='), "") or "").strip():
                raw = self._yolo_cond_ok(cond, region_img, env,
                                         with_overlay=with_overlay)
        except Exception:
            raw = False
        reverse = ensure_bool(cond.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        if reverse and bool(cond.get(_afd('kaNyTR1uxCq6+7pyoggR'), False)):
            return not raw
        return raw

    def _text_cond_ok(self, cond: Mapping[str, Any], text: str) -> bool:
        judge = ensure_str(cond.get(_afd('K1K5x+ScS/FEameP'), _afd('K1aYxOKa')), default=_afd('K1aYxOKa'))
        if judge not in (_afd('K1aYxOKa'), _afd('KXeUxci/'), _afd('K366xci/'), _afd('K2qSxci/'), _afd('K366xci/SvRsa2GO'), _afd('K2qSxci/SvRsa2GO')):
            judge = _afd('K1aYxOKa')
        try:
            res = _x3a21(_afd('K1K5x+ScSuJ2aUWc'), judge, text, cond)
        except Exception:
            res = {}
        raw = bool(res.get(_afd('o7tpQhpUyQ=='), False))
        reverse = ensure_bool(cond.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        return (not raw) if reverse else raw

    def _color_cond_ok(self, cond: Mapping[str, Any], rec_mode: str,
                       hwnd: int, cx: int, cy: int) -> bool:
        color_text = ensure_str(cond.get(_afd('JlOvxPKN'), ""), default="")
        groups = _parse_color_groups(color_text, _afd('K1eIxvCISNZzZ1Ky'))
        if not groups or not groups[0]:
            return False
        tol = (
            _xa9d0(cond.get(_afd('nD+zmJeGAw=='), 0)),
            _xa9d0(cond.get(_afd('iT+zmJeGAw=='), 0)),
            _xa9d0(cond.get(_afd('jD+zmJeGAw=='), 0)),
        )
        try:
            pt_ok, _info = _x35f6(int(cx), int(cy), groups[0], tol,
                                              rec_mode=rec_mode, hwnd=hwnd,
                                              capture=self._capture)
        except Exception:
            pt_ok = False
        reverse = ensure_bool(cond.get(_afd('K1WQxOKgSNFBaU2t'), False), default=False)
        return (not pt_ok) if reverse else pt_ok

    def _capture_region_image(self, rec_mode: str, hwnd: int,
                              x: int, y: int, w: int, h: int,
                              screen_rect: Any) -> Any:
        region_img = None
        if rec_mode == _afd('K0qTxP2BS/FEameP') and int(hwnd) > 0:
            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                region_img = capture_client_region(int(hwnd), int(x), int(y), int(w), int(h))
            except Exception:
                region_img = None
            if region_img is None or (hasattr(region_img, _afd('p6lTVB5d')) and region_img.isNull()):
                try:
                    img_test = _xa17a()
                    cap = getattr(img_test, _afd('kbl8UQZE3zy6+LJuoQISCexaX9ssfjYQo7t6RA=='), None)
                    if callable(cap):
                        client_img = cap(int(hwnd))
                        if client_img is not None and (not getattr(client_img, _afd('p6lTVB5d'), lambda: True)()):
                            off_x = off_y = 0
                            try:
                                is_full = getattr(img_test, _afd('kbNufhFQ3S2Q/b5foxgJOtBBX9AmZR4mp7d8Rhc='), None)
                                offset_fn = getattr(img_test, _afd('kblxSBdf2QaR4IR3rAMBOfhpWdgkeQwN'), None)
                                if callable(is_full) and callable(offset_fn):
                                    if is_full(int(hwnd), int(client_img.width()),
                                               int(client_img.height())):
                                        off = offset_fn(int(hwnd), int(client_img.width()),
                                                        int(client_img.height())) or (0, 0)
                                        off_x, off_y = int(off[0]), int(off[1])
                            except Exception:
                                pass
                            try:
                                from PySide6.QtCore import QRect as _QR
                            except Exception:
                                _QR = None
                            if _QR is not None:
                                clip = _QR(0, 0, int(client_img.width()), int(client_img.height()))
                                want = _QR(int(x) + int(off_x), int(y) + int(off_y),
                                           int(w), int(h)).intersected(clip)
                                if want.isValid() and not want.isEmpty():
                                    region_img = client_img.copy(want)
                except Exception:
                    region_img = None
        if region_img is None and screen_rect is not None:
            try:
                img_test = _xa17a()
                grab = getattr(img_test, _afd('kb1vQBBu3zyC5rRumgQIN+hT'), None)
                if callable(grab):
                    from PySide6.QtCore import QRect as _QR
                    qrect = _QR(int(screen_rect.x), int(screen_rect.y),
                                int(screen_rect.width), int(screen_rect.height))
                    region_img = grab(qrect)
            except Exception:
                region_img = None
        return region_img

    def _ocr_invoke(self, screen_rect: RectValue, rec_mode: str, hwnd: int,
                    local_x: int, local_y: int, local_w: int, local_h: int,
                    token: Optional[CancellationToken]) -> str:
        engine = self._acquire_ocr_engine()
        if engine is None:
            return ""
        _x10c1(token)

        region_img: Any = None
        if rec_mode == _afd('K0qTxP2BS/FEameP') and int(hwnd) > 0:

            try:
                from mainapp.worker.capture.wgc_capture import capture_client_region
                region_img = capture_client_region(int(hwnd), int(local_x), int(local_y),
                                                   int(local_w), int(local_h))
            except Exception:
                region_img = None
            if (region_img is None
                    or getattr(region_img, _afd('p6lTVB5d'), lambda: True)()):

                try:
                    client_img = self._capture.capture_window_client(int(hwnd))
                except Exception:
                    client_img = None
                if client_img is not None and (not getattr(client_img, _afd('p6lTVB5d'), lambda: True)()):
                    off_x = off_y = 0
                    try:
                        ocr_mod = _x31cb()
                    except Exception:
                        ocr_mod = None
                    img_test_mod = None
                    try:
                        img_test_mod = _xa17a()
                    except Exception:
                        img_test_mod = None
                    is_full = None
                    offset_fn = None
                    if img_test_mod is not None:
                        is_full = getattr(img_test_mod, _afd('kbNufhFQ3S2Q/b5foxgJOtBBX9AmZR4mp7d8Rhc='), None)
                        offset_fn = getattr(img_test_mod, _afd('kblxSBdf2QaR4IR3rAMBOfhpWdgkeQwN'), None)
                    if ocr_mod is not None:
                        is_full = is_full or getattr(ocr_mod, _afd('kbNufhFQ3S2Q/b5foxgJOtBBX9AmZR4mp7d8Rhc='), None)
                        offset_fn = offset_fn or getattr(ocr_mod, _afd('kblxSBdf2QaR4IR3rAMBOfhpWdgkeQwN'), None)
                    try:
                        if callable(is_full) and callable(offset_fn) and \
                                is_full(int(hwnd), int(client_img.width()), int(client_img.height())):


                            off = offset_fn(int(hwnd), int(client_img.width()),
                                            int(client_img.height())) or (0, 0)
                            off_x, off_y = int(off[0]), int(off[1])
                    except Exception:
                        pass
                    try:
                        from PySide6.QtCore import QRect as _QR
                    except Exception:
                        _QR = None
                    if _QR is not None:
                        try:
                            clip = _QR(0, 0, int(client_img.width()), int(client_img.height()))
                            fx = int(local_x) + int(off_x)
                            fy = int(local_y) + int(off_y)
                            want = _QR(int(fx), int(fy),
                                       int(local_w), int(local_h)).intersected(clip)
                            if want.isValid() and not want.isEmpty():
                                region_img = client_img.copy(want)
                        except Exception:
                            region_img = None
        if region_img is None:
            try:
                region_img = self._capture.capture_screen_region(
                    int(screen_rect.x), int(screen_rect.y),
                    int(screen_rect.width), int(screen_rect.height),
                )
            except Exception:
                region_img = None
        if region_img is None or getattr(region_img, _afd('p6lTVB5d'), lambda: True)():
            return ""

        try:
            from mainapp.script_engine import coord_scale
            if coord_scale.is_active():
                region_img = coord_scale.scale_qimage_to_author(region_img)
        except Exception:
            pass
        _x10c1(token)

        try:
            img_test_mod = _xa17a()
        except Exception:
            img_test_mod = None
        try:
            ocr_mod = _x31cb()
        except Exception:
            ocr_mod = None
        bgr = _xbdf1(img_test_mod, ocr_mod, region_img)
        if bgr is None:
            return ""
        _x10c1(token)

        try:
            res = engine(bgr, use_det=False)
        except Exception:
            res = None
        if res is None or not getattr(res, _afd('uqJpUg=='), None):
            try:
                res = engine(bgr)
            except Exception:
                res = None
        if res is None:
            return ""
        txts = getattr(res, _afd('uqJpUg=='), None)
        if not txts:
            return ""
        try:
            return _afd('xA==').join(str(t) for t in list(txts) if str(t).strip())
        except Exception:
            return ""

    def _acquire_ocr_engine(self) -> Any:
        engine = self._ocr_engine_instance
        if engine is not None:
            return engine
        engine = self._borrow_global_ocr_engine()
        if engine is not None:
            self._ocr_engine_instance = engine
            return engine
        with self._ocr_engine_lock:
            engine = self._ocr_engine_instance
            if engine is not None:
                return engine
            engine = self._borrow_global_ocr_engine()
            if engine is not None:
                self._ocr_engine_instance = engine
                return engine
            loader = None
            try:
                from mainapp.zujian.ocr_recognition import (
                    _load_ocr_engine_unsafe as _loader,
                )
            except Exception:
                _loader = None
            if _loader is None:
                return None
            try:
                engine = _loader()
            except Exception:
                engine = None
            if engine is not None:
                self._ocr_engine_instance = engine
        return engine

    @staticmethod
    def _borrow_global_ocr_engine() -> Any:
        try:
            from mainapp.zujian import ocr_recognition as _ocr_mod
        except Exception:
            return None
        try:
            engine = getattr(_ocr_mod, _afd('kZ1RbjBw4QaqzIlfgCMiH8Fz'), None)
        except Exception:
            engine = None
        return engine

    def release(self) -> None:
        with self._ocr_engine_lock:
            self._ocr_legacy_engine = None
            self._ocr_engine_instance = None


def _xa9d0(value: Any) -> int:
    try:
        return max(0, min(255, int(value or 0)))
    except Exception:
        return 0


def _parse_coords(text: str) -> List[Tuple[int, int]]:
    raw = str(text or "").strip()
    if not raw:
        return []
    raw = raw.replace(_afd('IWaR'), _afd('4g=='))
    try:
        items = [p.strip() for p in re.split(_afd('kqk3epaJBSW406gq'), raw) if p.strip()]
    except Exception:
        items = [raw]
    coords: List[Tuple[int, int]] = []
    for it in items:
        m = re.search(_afd('5vcifRYahAWWpfdctkdNe7BqUpVr'), str(it))
        if not m:
            continue
        try:
            x = int(m.group(1))
            y = int(m.group(2))
        except Exception:
            continue
        coords.append((x, y))
    return coords


def _parse_color_groups(text: str, mode: str) -> List[List[str]]:
    raw = str(text or "").strip()
    if not raw:
        return []
    if mode == _afd('K36Hx96QSNZzZ1Ky'):
        try:
            groups = [g.strip() for g in re.split(_afd('kqk3xcqZ8SrP'), raw) if g.strip()]
        except Exception:
            groups = []
        out: List[List[str]] = []
        for g in groups:
            tokens = _xa968(g)
            out.append(tokens)
        return out
    if mode == _afd('K36HxvCISNZzZ1Ky'):
        items = [p.strip() for p in raw.split(_afd('KmK1')) if p.strip()]
        return [[t] for t in items]
    return [_xa968(raw)]


def _xa968(text: str) -> List[str]:
    s = str(text or "").strip()
    if not s:
        return []
    s = s.replace(_afd('IWaR'), _afd('4g=='))
    parts: List[str] = []
    for chunk in [c.strip() for c in s.split(_afd('4g==')) if c.strip()]:
        if re.fullmatch(_afd('kqk3Ak0ZkmO+v/Y5pEADF6Jwa8VxdxUi/vckQF9X7HSj0qA2uEQ5JaUbas1oUVlU97swRzMc6wSeuaZctkc='), chunk):
            parts.append(chunk)
            continue
        try:
            sub_parts = [p.strip() for p in chunk.split(_afd('4w==')) if p.strip()]
        except Exception:
            sub_parts = [chunk.strip()] if chunk.strip() else []
        parts.extend(sub_parts)
    return [p for p in parts if str(p).strip()]


def _x3163(text: str) -> str:
    s = str(text or "").strip()
    if not s:
        return ""
    if _afd('4w==') in s:
        try:
            left, right = s.split(_afd('4w=='), 1)
            right = right.strip()
        except Exception:
            left, right = s, ""
        if _xb651.match(right or ""):
            base = left.strip()
            return _x3163(base)
        return _x3163(s)
    if s.startswith(_afd('7Q==')):
        s2 = s[1:]
    else:
        s2 = s
    if not (_xe256.match(s2) or _xb651.match(s2)):
        return ""
    try:
        if len(s2) == 3:
            r = int(s2[0] * 2, 16)
            g = int(s2[1] * 2, 16)
            b = int(s2[2] * 2, 16)
        else:
            r = int(s2[0:2], 16)
            g = int(s2[2:4], 16)
            b = int(s2[4:6], 16)
        return f"#{int(r):02X}{int(g):02X}{int(b):02X}"
    except Exception:
        return ""


def _parse_tol_hex(text: str) -> Optional[Tuple[int, int, int]]:
    s = str(text or "").strip()
    if s.startswith(_afd('7Q==')):
        s = s[1:]
    if not _xb651.match(s or ""):
        return None
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except Exception:
        return None


def _x35f6(cx: int, cy: int, tokens: List[str],
                       base_tol: Tuple[int, int, int],
                       *, rec_mode: str, hwnd: int,
                       capture: WindowCapture) -> Tuple[bool, Dict[str, Any]]:
    info: Dict[str, Any] = {
        _afd('tg=='): int(cx),
        _afd('tw=='): int(cy),
        _afd('obE='): False,
        _afd('o7tpQhpUyQaR4LBlqw=='): "",
        _afd('q6JtRBFFyD0='): "",
        _afd('r7lpVBNd'): None,
        _afd('qrN7Rw=='): None,
        _afd('urVx'): base_tol,
    }
    actual_rgb = _grab_pixel_color(int(cx), int(cy), rec_mode=rec_mode, hwnd=hwnd,
                                   capture=capture)
    if actual_rgb is None:
        info[_afd('r7lpVBNd')] = None
        return False, info
    ar, ag, ab = actual_rgb
    info[_afd('r7lpVBNd')] = (int(ar), int(ag), int(ab))

    ok_any = False
    candidates: List[Dict[str, Any]] = []
    for tok in tokens or []:
        try:
            if _afd('4w==') in str(tok):
                base, tol_hex = str(tok).split(_afd('4w=='), 1)
                base = base.strip()
                tol_hex = tol_hex.strip()
            else:
                base, tol_hex = str(tok), ""
        except Exception:
            base, tol_hex = str(tok), ""
        norm = _x3163(base)
        tol = base_tol
        if tol_hex:
            parsed = _parse_tol_hex(tol_hex)
            if parsed is not None and parsed != (0, 0, 0):
                tol = parsed
        info_local: Dict[str, Any] = {
            _afd('vLtq'): str(tok),
            _afd('oLVvTA=='): norm,
            _afd('urVx'): tol,
            _afd('obE='): False,
        }
        if not norm:
            candidates.append(info_local)
            continue
        try:
            er = int(norm[1:3], 16)
            eg = int(norm[3:5], 16)
            eb = int(norm[5:7], 16)
        except Exception:
            candidates.append(info_local)
            continue
        dr = abs(int(ar) - er)
        dg = abs(int(ag) - eg)
        db = abs(int(ab) - eb)
        ok = (dr <= tol[0]) and (dg <= tol[1]) and (db <= tol[2])
        info_local.update({_afd('obE='): bool(ok), _afd('qqg='): dr, _afd('qr0='): dg, _afd('qrg='): db})
        if ok:
            ok_any = True
            info_local[_afd('o7tpQhpUyQ==')] = True
        candidates.append(info_local)

    if ok_any:
        info[_afd('obE=')] = True
        chosen = next((c for c in candidates if c.get(_afd('obE='))), None)
        if chosen is not None:
            info[_afd('o7tpQhpUyQaR4LBlqw==')] = str(chosen.get(_afd('vLtq'), ""))
            info[_afd('q6JtRBFFyD0=')] = str(chosen.get(_afd('oLVvTA=='), ""))
            info[_afd('qrN7Rw==')] = (int(chosen.get(_afd('qqg='), 0) or 0),
                            int(chosen.get(_afd('qr0='), 0) or 0),
                            int(chosen.get(_afd('qrg='), 0) or 0))
    else:
        valid = [c for c in candidates if c.get(_afd('oLVvTA=='))]
        chosen = valid[0] if valid else (candidates[0] if candidates else None)
        if chosen is not None:
            info[_afd('o7tpQhpUyQaR4LBlqw==')] = str(chosen.get(_afd('vLtq'), ""))
            info[_afd('q6JtRBFFyD0=')] = str(chosen.get(_afd('oLVvTA=='), ""))
            if all(k in chosen for k in (_afd('qqg='), _afd('qr0='), _afd('qrg='))):
                info[_afd('qrN7Rw==')] = (int(chosen.get(_afd('qqg='), 0) or 0),
                                int(chosen.get(_afd('qr0='), 0) or 0),
                                int(chosen.get(_afd('qrg='), 0) or 0))
    return ok_any, info


def _grab_pixel_color(cx: int, cy: int, *, rec_mode: str, hwnd: int,
                      capture: WindowCapture) -> Optional[Tuple[int, int, int]]:
    try:
        if rec_mode == _afd('K0qTxP2BS/FEameP') and hwnd > 0:
            client_img = capture.capture_window_client(int(hwnd))
            if client_img is not None and (not getattr(client_img, _afd('p6lTVB5d'), lambda: True)()):
                try:
                    off_x = off_y = 0
                    try:
                        from mainapp.worker.shibiecesi import image_test
                        is_full = getattr(image_test, _afd('kbNufhFQ3S2Q/b5foxgJOtBBX9AmZR4mp7d8Rhc='), None)
                        offset_fn = getattr(image_test, _afd('kblxSBdf2QaR4IR3rAMBOfhpWdgkeQwN'), None)
                        if callable(is_full) and callable(offset_fn):
                            if is_full(int(hwnd), int(client_img.width()),
                                       int(client_img.height())):


                                off = offset_fn(int(hwnd), int(client_img.width()),
                                                int(client_img.height())) or (0, 0)
                                off_x, off_y = int(off[0]), int(off[1])
                    except Exception:
                        pass
                    fx = int(cx) + int(off_x)
                    fy = int(cy) + int(off_y)
                    if 0 <= fx < int(client_img.width()) and 0 <= fy < int(client_img.height()):
                        c = client_img.pixelColor(int(fx), int(fy))
                        return (int(c.red()), int(c.green()), int(c.blue()))
                except Exception:
                    pass
            client_xywh = capture.get_client_rect_screen(int(hwnd))
            if client_xywh is not None:
                try:
                    sx = int(client_xywh.x()) + int(cx)
                    sy = int(client_xywh.y()) + int(cy)
                except Exception:
                    sx = int(cx)
                    sy = int(cy)
                try:
                    img = capture.capture_screen_region(int(sx), int(sy), 1, 1)
                except Exception:
                    img = None
                if img is not None and (not getattr(img, _afd('p6lTVB5d'), lambda: True)()):
                    c = img.pixelColor(0, 0)
                    return (int(c.red()), int(c.green()), int(c.blue()))
            return None


        grab_x = int(cx)
        grab_y = int(cy)
        if int(hwnd or 0) > 0:
            try:
                client_xywh = capture.get_client_rect_screen(int(hwnd))
            except Exception:
                client_xywh = None
            if client_xywh is not None:
                try:
                    grab_x = int(client_xywh.x()) + int(cx)
                    grab_y = int(client_xywh.y()) + int(cy)
                except Exception:
                    pass
        try:
            img = capture.capture_screen_region(int(grab_x), int(grab_y), 1, 1)
        except Exception:
            img = None
        if img is not None and (not getattr(img, _afd('p6lTVB5d'), lambda: True)()):
            c = img.pixelColor(0, 0)
            return (int(c.red()), int(c.green()), int(c.blue()))
        return None
    except Exception:
        return None


def _scan_range_pattern(bgr, rel_points, groups, base_tol):
    











    try:
        import numpy as np
    except Exception:
        return None
    try:
        H = int(bgr.shape[0])
        W = int(bgr.shape[1])
    except Exception:
        return None
    if H <= 0 or W <= 0:
        return None
    n = len(rel_points)
    if n <= 0:
        return None


    parsed: List[List[Tuple[int, int, int, Tuple[int, int, int], str]]] = []
    for g in groups:
        plist = []
        for tok in (g if isinstance(g, (list, tuple)) else [g]):
            try:
                if _afd('4w==') in str(tok):
                    base, tol_hex = str(tok).split(_afd('4w=='), 1)
                    base = base.strip()
                    tol_hex = tol_hex.strip()
                else:
                    base, tol_hex = str(tok), ""
            except Exception:
                base, tol_hex = str(tok), ""
            norm = _x3163(base)
            tol = base_tol
            if tol_hex:
                t = _parse_tol_hex(tol_hex)
                if t is not None and t != (0, 0, 0):
                    tol = t
            if not norm:
                continue
            try:
                er = int(norm[1:3], 16)
                eg = int(norm[3:5], 16)
                eb = int(norm[5:7], 16)
            except Exception:
                continue
            plist.append((er, eg, eb, tol, norm))
        parsed.append(plist)
    if not any(parsed):
        return None

    r = bgr[:, :, 2].astype(np.int16)
    g = bgr[:, :, 1].astype(np.int16)
    b = bgr[:, :, 0].astype(np.int16)
    mask_cache: Dict[Any, Any] = {}

    def _color_mask(er, eg, eb, tol):
        key = (er, eg, eb, tol)
        m = mask_cache.get(key)
        if m is None:
            m = ((np.abs(r - er) <= int(tol[0]))
                 & (np.abs(g - eg) <= int(tol[1]))
                 & (np.abs(b - eb) <= int(tol[2])))
            mask_cache[key] = m
        return m


    point_masks = []
    for gi in range(n):
        plist = parsed[gi] if gi < len(parsed) else parsed[-1]
        if not plist:
            return None
        M = None
        for (er, eg, eb, tol, _norm) in plist:
            mm = _color_mask(er, eg, eb, tol)
            M = mm if M is None else (M | mm)
        point_masks.append(M)



    valid = np.ones((H, W), dtype=bool)
    for i, (dx, dy) in enumerate(rel_points):
        M = point_masks[i]
        S = np.zeros((H, W), dtype=bool)
        if dy >= 0:
            src_y0, dst_y0, hh = dy, 0, H - dy
        else:
            src_y0, dst_y0, hh = 0, -dy, H + dy
        if dx >= 0:
            src_x0, dst_x0, ww = dx, 0, W - dx
        else:
            src_x0, dst_x0, ww = 0, -dx, W + dx
        if hh > 0 and ww > 0:
            S[dst_y0:dst_y0 + hh, dst_x0:dst_x0 + ww] = M[src_y0:src_y0 + hh, src_x0:src_x0 + ww]
        valid &= S
        if not valid.any():
            return None

    idx = np.argwhere(valid)
    if idx.size == 0:
        return None
    ay = int(idx[0][0])
    ax = int(idx[0][1])
    hits = []
    for i, (dx, dy) in enumerate(rel_points):
        px = ax + dx
        py = ay + dy
        rgb = (int(r[py, px]), int(g[py, px]), int(b[py, px]))
        plist = parsed[i] if i < len(parsed) else parsed[-1]
        norm = ""
        for (er, eg, eb, tol, n0) in plist:
            if (abs(int(r[py, px]) - er) <= int(tol[0])
                    and abs(int(g[py, px]) - eg) <= int(tol[1])
                    and abs(int(b[py, px]) - eb) <= int(tol[2])):
                norm = n0
                break
        hits.append((px, py, rgb, norm))
    return ((ax, ay), hits)


def _scan_bgr_for_color(bgr, tokens, base_tol):
    




    try:
        import numpy as np
    except Exception:
        return None
    try:
        h = int(bgr.shape[0])
        wch = int(bgr.shape[1])
    except Exception:
        return None
    if h <= 0 or wch <= 0:
        return None
    specs = []
    for tok in tokens or []:
        try:
            if _afd('4w==') in str(tok):
                base, tol_hex = str(tok).split(_afd('4w=='), 1)
                base = base.strip()
                tol_hex = tol_hex.strip()
            else:
                base, tol_hex = str(tok), ""
        except Exception:
            base, tol_hex = str(tok), ""
        norm = _x3163(base)
        tol = base_tol
        if tol_hex:
            parsed = _parse_tol_hex(tol_hex)
            if parsed is not None and parsed != (0, 0, 0):
                tol = parsed
        if not norm:
            continue
        try:
            er = int(norm[1:3], 16)
            eg = int(norm[3:5], 16)
            eb = int(norm[5:7], 16)
        except Exception:
            continue
        specs.append((er, eg, eb, tol, norm))
    if not specs:
        return None
    try:
        r = bgr[:, :, 2].astype(np.int16)
        g = bgr[:, :, 1].astype(np.int16)
        b = bgr[:, :, 0].astype(np.int16)
    except Exception:
        return None
    for er, eg, eb, tol, norm in specs:
        try:
            m = ((np.abs(r - er) <= int(tol[0]))
                 & (np.abs(g - eg) <= int(tol[1]))
                 & (np.abs(b - eb) <= int(tol[2])))
            idx = np.argwhere(m)
        except Exception:
            continue
        if idx.size > 0:
            py = int(idx[0][0])
            px = int(idx[0][1])
            return (px, py, (int(r[py, px]), int(g[py, px]), int(b[py, px])), norm)
    return None


def _candidate_template_paths(script_dir: str, card_folder: str, subfolder: str,
                               file_base: str) -> List[str]:
    out: List[str] = []
    if not (script_dir and card_folder and subfolder and file_base):
        return out
    if subfolder not in (_afd('K1eIxM6RS9FPakC+'), _afd('KFOkyPW+S9FPakC+')):
        return out
    base_dir = os.path.join(script_dir, _afd('K0Gjxvu2SPR9almo'), card_folder, subfolder)
    root, ext = os.path.splitext(file_base)
    names: List[str] = []
    if ext:
        names.append(file_base)
        if root:
            for e in _xe681:
                if e.lower() != ext.lower():
                    names.append(root + e)
    else:
        names.append(file_base + _afd('4KpzRg=='))
        for e in _xe681[1:]:
            names.append(file_base + e)
    for nm in names:
        out.append(os.path.join(base_dir, nm))
    return out


def _x2d38(params: Mapping[str, Any], env: RuntimeEnvironment,
                           img_test, *, cache: Optional[Dict[Tuple[str, int, int], Any]] = None,
                           cache_lock: Optional[threading.RLock] = None) -> Tuple[List[Dict[str, Any]], List[str], bool]:
    try:
        import cv2
    except Exception:
        return [], [], True

    raw = params.get(_afd('K0Gjxvu2SNFyZ3qo'), [])
    items: List[Dict[str, Any]] = []
    if isinstance(raw, list):
        for it in raw:
            if isinstance(it, dict):
                items.append(it)
    if not items:
        return [], [], False

    card_folder = str(params.get(_afd('K0Gjxvu2SPR9almoIMD1sBmx0gX0783A'), "") or "").strip()
    script_dir = str(env.script_dir or "").strip()
    split_name = getattr(img_test, _afd('kaltTRtF8jeE4r5ftgQIP+NXRNc2cw=='), None)
    qimage_to_bgr = getattr(img_test, _afd('kat0TBNWyAaR4IRioh8='), None)
    if not callable(split_name):
        split_name = lambda s: (str(s).strip(), 100)
    if not callable(qimage_to_bgr):
        qimage_to_bgr = _local_qimage_to_bgr

    from PySide6.QtGui import QPixmap, QImage

    out: List[Dict[str, Any]] = []
    attempted: List[str] = []
    missing = False
    for it in items:
        if not isinstance(it, dict):
            continue
        name = str(it.get(_afd('oLtwRA=='), "") or "").strip()
        base, sim = split_name(name)
        if not base:
            base = name
        file_base = str(it.get(_afd('qLNxRC1TzCqA'), "") or "").strip() or base
        subfolder = str(it.get(_afd('va9/Rx1dyTyX'), "") or "").strip()
        if subfolder not in (_afd('K1eIxM6RS9FPakC+'), _afd('KFOkyPW+S9FPakC+')):
            subfolder = _afd('K1eIxM6RS9FPakC+')
        saved_path = str(it.get(_afd('vbtrRBZu3TiR5w=='), "") or "").strip()
        path = ""
        if saved_path:
            attempted.append(saved_path)
            if os.path.exists(saved_path):
                path = saved_path
        if not path:
            for cand in _candidate_template_paths(script_dir, card_folder, subfolder, file_base):
                attempted.append(cand)
                if os.path.exists(cand):
                    path = cand
                    break
        if path and cache is not None:
            try:
                stat = os.stat(path)
                key = (os.path.abspath(path), int(stat.st_mtime_ns), int(stat.st_size))
                if cache_lock is not None:
                    with cache_lock:
                        cached_gray = cache.get(key)
                else:
                    cached_gray = cache.get(key)
                if cached_gray is not None:
                    try:
                        threshold = float(max(0, min(100, int(sim)))) / 100.0
                    except Exception:
                        threshold = 1.0


                    if isinstance(cached_gray, tuple) and len(cached_gray) == 3:
                        _cached_gray, _cached_bgr, _cached_mask = cached_gray
                    elif isinstance(cached_gray, tuple) and len(cached_gray) == 2:
                        _cached_gray, _cached_bgr = cached_gray
                        _cached_mask = None
                    else:
                        _cached_gray, _cached_bgr, _cached_mask = cached_gray, None, None
                    out.append({_afd('oLtwRA=='): base, _afd('urJvRAFZwjWB'): threshold,
                                _afd('qah8WA=='): _cached_gray, _afd('rL1v'): _cached_bgr, _afd('o7tuSg=='): _cached_mask})
                    continue
            except OSError:
                key = None
        else:
            key = None
        img: Any = None
        if path:
            try:
                pm = QPixmap(path)
                if not pm.isNull():
                    img = pm.toImage()
            except Exception:
                img = None
        if img is None or (hasattr(img, _afd('p6lTVB5d')) and img.isNull()):
            pixmap = it.get(_afd('vrNlTBNB'))
            if isinstance(pixmap, QPixmap) and not pixmap.isNull():
                try:
                    img = pixmap.toImage()
                except Exception:
                    img = None
        if img is None or (hasattr(img, _afd('p6lTVB5d')) and img.isNull()):
            missing = True
            continue
        try:
            bgr = qimage_to_bgr(img)
        except Exception:
            bgr = None
        if bgr is None:
            missing = True
            continue
        try:
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        except Exception:
            missing = True
            continue

        mask = None
        try:
            if hasattr(img, _afd('prtuYB5BxTim57puqwgJ')) and img.hasAlphaChannel():
                a_img = img.convertToFormat(QImage.Format_ARGB32)
                _w = int(a_img.width())
                _h = int(a_img.height())
                if _w > 0 and _h > 0:
                    _ptr = a_img.bits()
                    if hasattr(_ptr, _afd('vb9pUhtLyA==')):
                        try:
                            _ptr.setsize(a_img.sizeInBytes())
                        except Exception:
                            pass
                    import numpy as _np
                    _arr = _np.frombuffer(_ptr, dtype=_np.uint8).reshape(
                        (int(_h), int(a_img.bytesPerLine() // 4), 4))[:, :_w, :]
                    _alpha = _arr[:, :, 3]
                    if int(_alpha.min()) < 250:
                        mask = _np.where(_alpha >= 100, 255, 0).astype(_np.uint8)
        except Exception:
            mask = None
        try:
            threshold = float(max(0, min(100, int(sim)))) / 100.0
        except Exception:
            threshold = 1.0





        if mask is not None:
            try:
                import numpy as _np
                _keep = mask > 0
                if bool(_keep.any()):
                    _mean = bgr[_keep].mean(axis=0).astype(_np.uint8)
                    bgr = bgr.copy()
                    bgr[~_keep] = _mean
                    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            except Exception:
                pass
        if cache is not None and key is not None:
            if cache_lock is not None:
                with cache_lock:
                    cache[key] = (gray, bgr, mask)
            else:
                cache[key] = (gray, bgr, mask)

        out.append({_afd('oLtwRA=='): base, _afd('urJvRAFZwjWB'): threshold,
                    _afd('qah8WA=='): gray, _afd('rL1v'): bgr, _afd('o7tuSg=='): mask})
    if not out and items:
        missing = True
    return out, attempted, missing


def _resolve_recognition_rect(rec_mode: str, hwnd: int,
                              x: int, y: int, w: int, h: int,
                              env: RuntimeEnvironment) -> RectValue:
    client_xywh: Optional[Tuple[int, int, int, int]] = None
    if hwnd > 0:
        try:
            from mainapp.worker.shibiecesi import image_test as it_mod
            fn = getattr(it_mod, _afd('kb14VS1SwTCA4a9ftwgGItBFVcwnbwc='), None)
            if callable(fn):
                r = fn(int(hwnd))
                if r is not None:
                    client_xywh = (int(r.x()), int(r.y()), int(r.width()), int(r.height()))
        except Exception:
            client_xywh = None
        if client_xywh is None:
            try:
                env_capture = getattr(env, _afd('kbl8UQZE3zw='), None)
            except Exception:
                env_capture = None
            try:
                rect = env_capture.get_client_rect_screen(int(hwnd)) if env_capture is not None else None
            except Exception:
                rect = None
            if rect is not None:
                try:
                    client_xywh = (int(rect.x()), int(rect.y()),
                                   int(rect.width()), int(rect.height()))
                except Exception:
                    client_xywh = None
    if hwnd > 0 and client_xywh is not None:
        cx, cy, _, _ = client_xywh
        try:
            return to_rect(int(cx) + int(x), int(cy) + int(y), int(w), int(h),
                           CoordinateSpace.SCREEN)
        except Exception:
            pass
    return to_rect(int(x), int(y), int(w), int(h), CoordinateSpace.SCREEN)


def _x3a21(op_mode: str, judge_mode: str, ocr_text: str,
                params: Mapping[str, Any]) -> Dict[str, Any]:
    text = str(ocr_text or "")
    target_raw = str(
        params.get(_afd('JnWbxPqaS89iaUes'),
                   params.get(_afd('K1akyPe8S89iaUes'), params.get(_afd('KEaCx+6qS89iaUes'), ""))) or ""
    )
    op = str(op_mode or _afd('K1K5x+ScSuJ2aUWc'))
    judge = str(judge_mode or _afd('KXeUxci/'))

    if op == _afd('KFWNxP2nS89iaUes'):
        return {_afd('o7tpQhpUyQ=='): True, _afd('ur9lVQ=='): text}

    if op == _afd('K1K5x+ScSuJ2aUWc'):
        if judge in (_afd('K1aYxOKa'),):
            ok = target_raw in text
        elif judge == _afd('KXeUxci/'):
            ok = (text.strip() == target_raw.strip())
        elif judge == _afd('K366xci/'):
            try:
                ok = float(text.strip()) > float(target_raw.strip())
            except Exception:
                ok = False
        elif judge == _afd('K2qSxci/'):
            try:
                ok = float(text.strip()) < float(target_raw.strip())
            except Exception:
                ok = False
        elif judge == _afd('K366xci/SvRsa2GO'):
            try:
                ok = float(text.strip()) >= float(target_raw.strip())
            except Exception:
                ok = False
        elif judge == _afd('K2qSxci/SvRsa2GO'):
            try:
                ok = float(text.strip()) <= float(target_raw.strip())
            except Exception:
                ok = False
        else:
            ok = False
        return {_afd('o7tpQhpUyQ=='): bool(ok), _afd('ur9lVQ=='): text, _afd('pK95Rhc='): judge,
                _afd('q6JtRBFFyD0='): target_raw}

    return {_afd('o7tpQhpUyQ=='): False, _afd('ur9lVQ=='): text}
