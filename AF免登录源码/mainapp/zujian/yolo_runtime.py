














from __future__ import annotations
import base64 as _afb
_afk = b'L\xcd\xc0\xb8\x17s\xea\x98e\xda(zk\x15\x18\xe8`\xf9m\x83xkw\xca'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import os
import threading
import time
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


_x58e2: Dict[str, Tuple[Tuple[int, int], _afd('FaKs11gdhOArv1w=')]] = {}
_x5d0d = threading.Lock()


class Detection:
    

    __slots__ = (_afd('L6Gz534X'), _afd('L6Gz53kSh/0='), _afd('L6Ku3g=='), _afd('NPw='), _afd('Nfw='), _afd('NP8='), _afd('Nf8='))

    def __init__(self, cls_id: int, cls_name: str, conf: float,
                 x1: float, y1: float, x2: float, y2: float):
        self.cls_id = int(cls_id)
        self.cls_name = str(cls_name)
        self.conf = float(conf)
        self.x1 = float(x1)
        self.y1 = float(y1)
        self.x2 = float(x2)
        self.y2 = float(y2)

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2.0

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2.0

    @property
    def w(self) -> float:
        return self.x2 - self.x1

    @property
    def h(self) -> float:
        return self.y2 - self.y1

    def rect(self) -> Tuple[int, int, int, int]:
        return (int(round(self.x1)), int(round(self.y1)),
                int(round(self.x2 - self.x1)), int(round(self.y2 - self.y1)))

    def to_dict(self) -> dict:
        return {_afd('L6Ghy2Qsg/w='): self.cls_id, _afd('Iqyt3Q=='): self.cls_name,
                _afd('L6Ku3g=='): round(self.conf, 4),
                _afd('NPw='): int(round(self.x1)), _afd('Nfw='): int(round(self.y1)),
                _afd('NP8='): int(round(self.x2)), _afd('Nf8='): int(round(self.y2)),
                _afd('L7U='): int(round(self.cx)), _afd('L7Q='): int(round(self.cy))}


def _x508c(onnx_path: str) -> dict:
    
    try:
        from mainapp.zujian.yolo_dataset import load_model_meta
        meta = load_model_meta(onnx_path)
        if meta:
            return meta
    except Exception:
        pass
    return {}


def _x4836(path: str) -> str:
    
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        n = ctypes.windll.kernel32.GetShortPathNameW(str(path), buf, 1024)
        if 0 < n < 1024:
            s = buf.value
            if s.isascii():
                return s
    except Exception:
        pass
    return ""


def _xe508(onnx_path: str):
    
    import shutil
    import tempfile
    try:
        return cv2.dnn.readNetFromONNX(onnx_path)
    except Exception as first_err:
        p = str(onnx_path)
        if p.isascii():
            raise first_err
        alias = _x4836(p)
        if alias and alias != p:
            try:
                return cv2.dnn.readNetFromONNX(alias)
            except Exception:
                pass

        data = None
        try:
            with open(p, _afd('Pq8=')) as f:
                data = f.read()
        except Exception:
            raise first_err
        from pathlib import Path
        for base in (_afd('D/ec6GUcjeoEt2wbH3Q='), tempfile.gettempdir()):
            b = os.path.normpath(base)
            leaf = _afd('LaufwXgfhccepwYVBXtg').format(abs(hash(p)) % 100000000)
            tmp = os.path.normpath(os.path.join(b, leaf))
            if not tmp.startswith(os.path.normpath(base) + os.sep):
                continue
            try:
                os.makedirs(b, exist_ok=True)
                Path(tmp).write_bytes(data)
            except Exception:
                continue
            try:
                return cv2.dnn.readNetFromONNX(tmp)
            except Exception:
                continue
        raise first_err



_x3fc5 = (640, 960, 1280, 512, 800, 1024, 416, 320)


def can_forward(net, size: int) -> bool:
    





    try:
        blob = cv2.dnn.blobFromImage(
            np.zeros((int(size), int(size), 3), dtype=np.uint8),
            1.0 / 255.0, (int(size), int(size)), swapRB=True, crop=False)
        net.setInput(blob)
        out = net.forward()
        if out is None:
            return False
        arr = np.asarray(out)
        return bool(arr.ndim >= 2 and arr.size > 0)
    except Exception:
        return False


def _probe_input_size(net) -> int:
    
    for size in _x3fc5:
        if can_forward(net, size):
            return int(size)
    return 640







_x43f0 = (_afd('GKiuy3gBmOwgok0ZHmFxhw6pH+wOAhOvPg=='), _afd('D5iE+VILj/sQrkEVBUVqhxaQCeYK'),
                       _afd('CKCs/W8Wie0Rs0cUO2d3ngmdCPE='), _afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE='))


def _xe933(path: str, providers=None):
    
    try:
        import onnxruntime as ort
    except Exception:
        return None, ""
    if providers is None:
        try:
            avail = list(ort.get_available_providers())
        except Exception:
            avail = []
        providers = [p for p in _x43f0 if p in avail]
        if not providers:
            providers = [_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')]
    try:
        opts = ort.SessionOptions()
        try:
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        except Exception:
            pass
        sess = ort.InferenceSession(str(path), opts, providers=list(providers))
        return sess, str(sess.get_inputs()[0].name or "")
    except Exception:
        return None, ""


def _xe0dd(sess, input_name: str, blob, repeat: int = 2) -> Optional[float]:
    
    if sess is None or not input_name:
        return None
    try:
        sess.run(None, {input_name: blob})
    except Exception:
        return None
    best: Optional[float] = None
    for _ in range(max(1, int(repeat))):
        t0 = time.perf_counter()
        try:
            sess.run(None, {input_name: blob})
        except Exception:
            return None
        dt = (time.perf_counter() - t0) * 1000.0
        best = dt if best is None else min(best, dt)
    return best


class YoloOnnxNet:
    







    def __init__(self, onnx_path: str, meta: Optional[dict] = None):
        self.path = os.path.abspath(str(onnx_path))
        self.net = None
        self._ort = None
        self._ort_input = ""
        self._ort_providers: List[str] = []
        self.backend_name = ""
        self._init_backend()
        m = dict(meta or {})
        if not m:
            m = _x508c(self.path)
        names = m.get(_afd('L6Ghy2QWmQ==')) or m.get(_afd('Iqyt3WQ=')) or []
        if isinstance(names, dict):
            names = [names[k] for k in sorted(names.keys(), key=lambda x: int(x))]
        self.class_names: List[str] = [str(n) for n in names]
        try:
            self.input_size = int(m.get(_afd('JaOwzWMsmfEfvw==')) or 0)
        except Exception:
            self.input_size = 0



        if self.input_size <= 0 or not self._can_forward(self.input_size):
            probed = self._probe_input_size()
            if probed:
                self.input_size = int(probed)
        self.provider_ms: Dict[str, float] = {}
        self._tune_provider_speed()
        self.last_error = ""
        self._lock = threading.Lock()

    def _tune_provider_speed(self) -> None:
        






        if self._ort is None or not self._ort_providers:
            return
        if all(str(p) == _afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=') for p in self._ort_providers):
            return
        size = int(self.input_size or 640)
        try:
            canvas = np.zeros((size, size, 3), dtype=np.uint8)
            blob = cv2.dnn.blobFromImage(canvas, 1.0 / 255.0, (size, size),
                                         swapRB=True, crop=False)
        except Exception:
            return
        gpu_label = _afd('YA==').join(self._ort_providers)
        t_gpu = _xe0dd(self._ort, self._ort_input, blob)
        if t_gpu is not None:
            self.provider_ms[gpu_label] = float(t_gpu)
        sess_cpu, name_cpu = _xe933(self.path,
                                              providers=[_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')])
        t_cpu = _xe0dd(sess_cpu, name_cpu, blob)
        if t_cpu is not None:
            self.provider_ms[_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')] = float(t_cpu)
        if t_gpu is None:

            if sess_cpu is not None:
                self._ort, self._ort_input = sess_cpu, name_cpu
                self._ort_providers = [_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')]
                self.backend_name = _afd('I6OuwGUGhOwMt01SKEVNrRicDvYMAhikHL+vzn4Xj+pM')
            return
        if t_cpu is not None and t_cpu < t_gpu * 0.9 and sess_cpu is not None:

            self._ort, self._ort_input = sess_cpu, name_cpu
            self._ort_providers = [_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')]
            self.backend_name = _afd('I6OuwGUGhOwMt01SKEVNrRicDvYMAhikHL+vzn4Xj+pM')



    def _init_backend(self) -> None:
        




        try:
            prefer = str(os.environ.get(_afd('DYuf4Vg/pccnm2sxLltc'), "") or "").strip().lower()
        except Exception:
            prefer = ""
        sess, name = (None, "")
        if prefer != _afd('L7vy'):
            sess, name = _xe933(self.path)
        if sess is not None:
            self._ort, self._ort_input = sess, name
            try:
                self._ort_providers = [str(p) for p in sess.get_providers()]
            except Exception:
                self._ort_providers = []
            self.backend_name = _afd('I6OuwGUGhOwMt01STmYx') % (_afd('YA==').join(self._ort_providers) or _afd('cw=='))
            return
        self._load_cv_backend()
        self.backend_name = _afd('I72l1nQFx/wLtA==')

    def _load_cv_backend(self) -> None:
        if self.net is not None:
            return
        self.net = _xe508(self.path)
        try:
            self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
            self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
        except Exception:
            pass

    def _degrade_backend(self, exc) -> None:
        




        try:
            self.last_error = str(exc)
        except Exception:
            pass
        providers = list(self._ort_providers)
        self._ort = None
        self._ort_input = ""
        self._ort_providers = []
        if any(p != _afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=') for p in providers):
            sess, name = _xe933(self.path, providers=[_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')])
            if sess is not None:
                self._ort, self._ort_input = sess, name
                self._ort_providers = [_afd('D52V/W8Wie0Rs0cUO2d3ngmdCPE=')]
                self.backend_name = _afd('I6OuwGUGhOwMt01SKEVNrRicDvYMAhikHL+vzn4Xj+pM')
                return
        self.backend_name = _afd('I72l1nQFx/wLtA==')

    def _forward_canvas(self, canvas: np.ndarray, size: int):
        
        blob = cv2.dnn.blobFromImage(canvas, 1.0 / 255.0,
                                     (int(size), int(size)), swapRB=True, crop=False)
        if self._ort is not None:
            try:
                return np.asarray(self._ort.run(None, {self._ort_input: blob})[0])
            except Exception as exc:
                self._degrade_backend(exc)
        self._load_cv_backend()
        self.net.setInput(blob)
        return self.net.forward()

    def _can_forward(self, size: int) -> bool:
        
        try:
            canvas = np.zeros((int(size), int(size), 3), dtype=np.uint8)
            arr = np.asarray(self._forward_canvas(canvas, int(size)))
            return bool(arr.ndim >= 2 and arr.size > 0)
        except Exception:
            return False

    def _probe_input_size(self) -> int:
        
        for size in _x3fc5:
            if self._can_forward(size):
                return int(size)
        return 640



    def num_classes(self) -> int:
        
        size = int(self.input_size or 640)
        try:
            out = np.asarray(self._forward_canvas(
                np.zeros((size, size, 3), dtype=np.uint8), size))
            if out.ndim == 3 and out.shape[1] > 4:
                return int(out.shape[1] - 4)
        except Exception:
            pass
        return max(1, len(self.class_names))




    def detect(self, bgr: np.ndarray, conf_thres: float = 0.25,
               iou_thres: float = 0.45, class_ids: Optional[List[int]] = None,
               max_det: int = 300) -> List[Detection]:
        
        if bgr is None or bgr.size == 0:
            return []
        size = int(self.input_size or 640)
        with self._lock:
            try:
                dets = self._detect_locked(bgr, size, float(conf_thres),
                                           float(iou_thres), class_ids,
                                           int(max_det))
                self.last_error = ""
                return dets
            except Exception as exc:
                self.last_error = str(exc)


            try:
                probed = int(self._probe_input_size() or 0)
            except Exception:
                probed = 0
            if probed and probed != size:
                self.input_size = probed
                try:
                    dets = self._detect_locked(bgr, probed, float(conf_thres),
                                               float(iou_thres), class_ids,
                                               int(max_det))
                    self.last_error = ""
                    return dets
                except Exception as exc:
                    self.last_error = str(exc)
            return []

    def _detect_locked(self, bgr, size, conf_thres, iou_thres,
                       class_ids, max_det) -> List[Detection]:
        img, ratio, (pad_x, pad_y) = _x481b(bgr, size)
        out = np.asarray(self._forward_canvas(img, size))
        preds = out if out.ndim == 2 else (out.reshape(1, -1, out.shape[-1])
                                           if out.ndim == 3 and out.shape[0] == 1
                                           else out.reshape(out.shape[0], -1,
                                                            out.shape[-1]))
        if preds.ndim == 2:
            preds = preds[np.newaxis, ...]

        # Normalize the head layout to "rows = candidates, columns = (cx, cy, w, h,
        # scores...)".
        #
        # The old rule was "transpose when rows < columns". That silently drops
        # detections when the model returns a **single** candidate: a strict YOLO
        # head outputs [1, 4+nc, N]; with N == 1 the stored matrix is [4+nc, 1],
        # and 4+nc > 1 means "no transpose" -- so the following code reads the 4+nc
        # numbers as if they were several 4-wide rows and throws everything away.
        # (Symptom on a real card would be "one target visible on screen, nothing
        # detected".)
        #
        # Decide by the attribute count instead: the axis whose length equals
        # 4 + number of classes is the attribute axis. Only fall back to the old
        # heuristic when no class list is available.
        _m = np.squeeze(preds, axis=0)
        _n_cls = len(self.class_names) if self.class_names else 0
        if _m.ndim == 1:
            rows = _m.reshape(1, -1)
        else:
            _c0, _c1 = int(_m.shape[0]), int(_m.shape[1])
            _n_attr = 4 + _n_cls
            if _n_cls and _c1 == _n_attr and _c0 != _n_attr:
                rows = _m
            elif _n_cls and _c0 == _n_attr and _c1 != _n_attr:
                rows = _m.T
            else:
                rows = _m.T if _c0 < _c1 else _m
        if rows.ndim == 1:
            rows = rows.reshape(1, -1)
        if rows.shape[1] <= 4:
            return []
        boxes_cxcywh = rows[:, :4]
        scores = rows[:, 4:]
        class_ids_arr = np.argmax(scores, axis=1)
        confs = np.max(scores, axis=1)
        keep = confs >= conf_thres
        # ⚠ 判"要不要按类过滤"必须用 **is not None**, 不能用真值判断:
        # 上游"按名字筛出来的类一个都不在模型里"时给的是**空列表**, 而空列表
        # 在 if 里是假 —— 于是过滤被整个跳过, 结果变成"全部类都算命中"。
        # 现场表现: 侦测卡只勾了一个类, 屏幕上出现**别的**类它也报"侦测到了"。
        if class_ids is not None:
            _allowed = [int(c) for c in class_ids]
            if not _allowed:
                return []
            keep &= np.isin(class_ids_arr, _allowed)
        idx = np.where(keep)[0]
        if idx.size == 0:
            return []
        boxes_cxcywh = boxes_cxcywh[idx]
        confs = confs[idx]
        class_ids_arr = class_ids_arr[idx]

        cx = (boxes_cxcywh[:, 0] - pad_x) / ratio
        cy = (boxes_cxcywh[:, 1] - pad_y) / ratio
        w = boxes_cxcywh[:, 2] / ratio
        h = boxes_cxcywh[:, 3] / ratio
        x1 = cx - w / 2.0
        y1 = cy - h / 2.0

        dets: List[Detection] = []
        for cid in np.unique(class_ids_arr):
            m = class_ids_arr == cid
            bx = np.stack([x1[m], y1[m], w[m], h[m]], axis=1)
            sc = confs[m]
            keep_idx = cv2.dnn.NMSBoxes(bx.tolist(), sc.tolist(),
                                        float(conf_thres), float(iou_thres))
            if keep_idx is None or len(keep_idx) == 0:
                continue
            for ki in np.array(keep_idx).reshape(-1):
                name = (self.class_names[int(cid)]
                        if 0 <= int(cid) < len(self.class_names)
                        else _afd('L6Ghy2QskeU=').format(int(cid)))
                dets.append(Detection(
                    int(cid), name, float(sc[ki]),
                    float(bx[ki][0]), float(bx[ki][1]),
                    float(bx[ki][0] + bx[ki][2]), float(bx[ki][1] + bx[ki][3])))
        dets.sort(key=lambda d: d.conf, reverse=True)
        return dets[:max_det]


def _x481b(img: np.ndarray, size: int):
    
    h, w = img.shape[:2]
    ratio = min(size / w, size / h)
    new_w, new_h = int(round(w * ratio)), int(round(h * ratio))
    resized = cv2.resize(img, (new_w, new_h),
                         interpolation=cv2.INTER_LINEAR if ratio > 1
                         else cv2.INTER_AREA)
    canvas = np.full((size, size, 3), 114, dtype=np.uint8)
    pad_x = (size - new_w) // 2
    pad_y = (size - new_h) // 2
    canvas[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized
    return canvas, ratio, (float(pad_x), float(pad_y))




def get_net(onnx_path: str, meta: Optional[dict] = None) -> Optional[YoloOnnxNet]:
    
    p = os.path.abspath(str(onnx_path or ""))
    if not p.lower().endswith(_afd('YqKu1m8=')) or not os.path.isfile(p):
        return None
    try:
        stat = os.stat(p)
        fp = (int(stat.st_mtime_ns), int(stat.st_size))
    except Exception:
        return None
    with _x5d0d:
        cached = _x58e2.get(p)
        if cached is not None and cached[0] == fp:
            return cached[1]
    try:
        net = YoloOnnxNet(p, meta=meta)
    except Exception:
        with _x5d0d:
            _x58e2.pop(p, None)
        return None
    with _x5d0d:
        _x58e2[p] = (fp, net)
    return net


def _x4c61(img) -> Optional[np.ndarray]:
    
    try:


        from PySide6.QtGui import QImage
    except Exception:
        return None
    try:
        src = img.convertToFormat(QImage.Format_RGB888)
        w, h = int(src.width()), int(src.height())
        if w <= 0 or h <= 0:
            return None
        bpl = int(src.bytesPerLine())
        buf = src.bits()
        arr = np.frombuffer(buf, dtype=np.uint8, count=bpl * h).reshape(h, bpl)
        if bpl != w * 3:
            arr = arr[:, :w * 3].reshape(h, w, 3)
        else:
            arr = arr.reshape(h, w, 3)
        return np.ascontiguousarray(arr[:, :, ::-1])
    except Exception:
        return None


def qimage_to_bgr(img) -> Optional[np.ndarray]:
    








    if img is None or getattr(img, _afd('Jb6OzXsf'), lambda: True)():
        return None
    try:
        from PySide6.QtGui import QImage
    except Exception:
        return None
    fmt = getattr(QImage, _afd('CqKy1XYHtdoiiBBCUw=='), None)
    if fmt is None:
        return _x4c61(img)
    try:
        src = img.convertToFormat(fmt)
        if src is None or src.isNull():
            return _x4c61(img)
    except Exception:
        return _x4c61(img)
    try:
        w, h = int(src.width()), int(src.height())
        if w <= 0 or h <= 0:
            return None
        bpl = int(src.bytesPerLine())
        buf = src.bits()
        try:
            buf.setsize(bpl * h)
        except Exception:
            pass
        arr = np.frombuffer(buf, dtype=np.uint8, count=bpl * h).reshape(h, bpl)
        if bpl != w * 3:
            arr = arr[:, :w * 3]
        return arr.reshape(h, w, 3).copy()
    except Exception:
        return _x4c61(img)



def detect_qimage(net: YoloOnnxNet, img, conf_thres: float = 0.25,
                  iou_thres: float = 0.45,
                  class_ids: Optional[List[int]] = None) -> List[Detection]:
    bgr = qimage_to_bgr(img)
    if bgr is None or net is None:
        return []
    return net.detect(bgr, conf_thres=conf_thres, iou_thres=iou_thres,
                      class_ids=class_ids)


def warmup(onnx_path: str, meta: Optional[dict] = None) -> Optional[YoloOnnxNet]:
    








    net = get_net(onnx_path, meta=meta)
    if net is None:
        return None
    try:
        size = int(getattr(net, _afd('JaOwzWMsmfEfvw=='), 0) or 640)
        side = max(64, min(int(size), 640))
        dummy = np.zeros((side, side, 3), dtype=np.uint8)
        net.detect(dummy, conf_thres=0.25, iou_thres=0.45,
                   class_ids=None, max_det=1)
    except Exception:
        pass
    return net


def _x54b7(path: str):
    
    try:
        import numpy as _np
        with open(str(path), _afd('Pq8=')) as f:
            data = f.read()
        arr = _np.frombuffer(data, dtype=_np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except Exception:
        return None


def detect_image_file(net: YoloOnnxNet, path: str,
                      conf_thres: float = 0.25, iou_thres: float = 0.45,
                      class_ids: Optional[List[int]] = None) -> List[Detection]:
    bgr = _x54b7(path)
    if bgr is None or net is None:
        return []
    return net.detect(bgr, conf_thres=conf_thres, iou_thres=iou_thres,
                      class_ids=class_ids)


def clear_cache() -> None:
    with _x5d0d:
        _x58e2.clear()
