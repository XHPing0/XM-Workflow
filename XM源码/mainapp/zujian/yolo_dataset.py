
























from __future__ import annotations
import base64 as _afb
_afk = b'\xc56\x94\x9e\xa0\xbf!\x896;\xd0\xe8\xe7\xdd\x05\xed\x9d\xcbX=\xa2\xe5\xf7\x0f'
_afc = {}
def _afd(_aft):
    _afv = _afc.get(_aft)
    if _afv is None:
        _afv = _afc[_aft] = bytes(
            _afx ^ _afk[_afi % len(_afk)]
            for _afi, _afx in enumerate(_afb.b64decode(_aft))).decode("utf-8")
    return _afv


import datetime
import json
import os
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple


IMAGE_EXTS = (_afd('61zk+Q=='), _afd('61zk+8c='), _afd('60b6+Q=='), _afd('61T57g=='), _afd('60Hx/NA='))


def _x67d3(name: str) -> str:
    
    safe = os.path.basename(str(name or "").strip())
    if safe in ("", _afd('6w=='), _afd('6xg=')):
        return ""
    return safe[:120]


def yolo_root() -> str:
    
    try:
        from mainapp.zujian.app_settings import settings_folder
        base = os.path.join(settings_folder(), _afd('hHB8GQpaqyHTt0YNUHjhUAEt7bw='))
    except Exception:
        base = os.path.join(os.path.expanduser(_afd('uw==')), _afd('gVn3683aT/1F'), _afd('hHB8GQpaqyHTt0YNUHjhUAEt7bw='))
    root = os.path.join(base, _afd('nHnY0UgRjG6NuA=='))
    try:
        os.makedirs(root, exist_ok=True)
    except Exception:
        pass
    return root


def datasets_root() -> str:
    p = os.path.join(yolo_root(), _afd('oVfg/9PaVfo='))
    try:
        os.makedirs(p, exist_ok=True)
    except Exception:
        pass
    return p


def models_root() -> str:
    p = os.path.join(yolo_root(), _afd('qFnw+8zM'))
    try:
        os.makedirs(p, exist_ok=True)
    except Exception:
        pass
    return p


def models_index_file() -> str:
    
    return os.path.join(yolo_root(), _afd('qFnw+8zMfuBYX7WQybd2gvM='))


def _x34ff(path: str) -> str:
    
    p = str(path or "").strip().strip(_afd('5w==')).strip()
    if not p:
        return ""
    try:
        p = os.path.normpath(os.path.abspath(os.path.expanduser(p)))
    except Exception:
        return ""
    if not p or p == os.path.abspath(os.sep):
        return ""
    return p


def load_model_dirs_raw() -> List[str]:
    





    try:
        with open(models_index_file(), _afd('tw=='), encoding=_afd('sELys5g=')) as f:
            data = json.load(f)
        raw = data.get(_afd('oV/m7Q=='))
    except Exception:
        return []
    out: List[str] = []
    if not isinstance(raw, list):
        return out
    for d in raw:
        p = _x34ff(d)
        if p and p not in out:
            out.append(p)
    return out


def load_model_dirs() -> List[str]:
    
    return [d for d in load_model_dirs_raw()
            if os.path.isfile(os.path.join(d, _afd('qFnw+8yRTudYQw==')))]


def save_model_dirs(dirs: List[str]) -> bool:
    clean: List[str] = []
    for d in (dirs or []):
        p = _x34ff(d)
        if p and p not in clean:
            clean.append(p)
    try:
        Path(models_index_file()).write_text(
            json.dumps({_afd('oV/m7Q=='): clean}, ensure_ascii=False, indent=2),
            encoding=_afd('sELys5g='))
        return True
    except Exception:
        return False


def add_model_dir(path: str) -> bool:
    



    p = _x34ff(path)
    if not p:
        return False
    root = os.path.normpath(models_root())
    if p == root or p.startswith(root + os.sep):
        return True
    dirs = load_model_dirs_raw()
    if p not in dirs:
        dirs.append(p)
    return save_model_dirs(dirs)


def remove_model_dir(path: str) -> bool:
    


    p = _x34ff(path)
    if not p:
        return False
    dirs = [d for d in load_model_dirs_raw() if _x34ff(d) != p]
    return save_model_dirs(dirs)


def sanitize_name(name: str, default: str = _afd('oVfg/9PaVQ==')) -> str:
    
    s = re.sub(_afd('nmrIsZqVHqsKBay0lYFrsemWcw=='), _afd('mg=='), str(name or "").strip())
    s = s.strip(_afd('5Rg='))
    if not s or s in (_afd('6w=='), _afd('6xg=')):
        return default
    return s[:40]


def unique_dir(base_dir: str, name: str) -> str:
    
    safe = sanitize_name(name)
    b = os.path.normpath(base_dir)
    cand = os.path.normpath(os.path.join(b, safe))
    n = 2
    while os.path.exists(cand):
        cand = os.path.normpath(os.path.join(b, _afd('vku55d0=').format(safe, n)))
        n += 1
        if n > 999:
            break
    if not cand.startswith(os.path.normpath(base_dir) + os.sep):
        raise ValueError(_afd('rFji/8zWRalSUqLIibxoiA=='))
    return cand


def list_datasets() -> List[str]:
    
    root = datasets_root()
    b = os.path.normpath(root)
    out: List[Tuple[float, str]] = []
    try:
        for name in os.listdir(root):
            d = os.path.normpath(os.path.join(b, os.path.basename(name)))
            if not d.startswith(os.path.normpath(root) + os.sep):
                continue
            if os.path.isdir(d) and os.path.isfile(os.path.join(d, _afd('plr17dPaUqdcSL+G'))):
                try:
                    out.append((os.path.getmtime(d), name))
                except Exception:
                    out.append((0.0, name))
    except Exception:
        return []
    out.sort(reverse=True)
    return [n for _t, n in out]


class YoloDataset:
    

    def __init__(self, name: str):
        safe = sanitize_name(name)
        root = datasets_root()
        d = os.path.normpath(os.path.join(root, safe))
        if not d.startswith(os.path.normpath(root) + os.sep):
            raise ValueError(_afd('rFji/8zWRalSWqSJlLhxzfOqNVg='))
        self.name = safe
        self.dir = d
        self.images_dir = os.path.join(d, _afd('rFv1+cXM'))
        self.labels_dir = os.path.join(d, _afd('qVf2+8zM'))
        self.pretrain_dir = os.path.join(d, _afd('tUTx6tLeSOc='))
        self.final_dir = os.path.join(d, _afd('o1/6/8w='))
        self.runs_dir = os.path.join(d, _afd('t0P67Q=='))
        self.cfg_dir = os.path.join(d, _afd('60/78s/gQu9R'))
        for sub_name in (_afd('rFv1+cXM'), _afd('qVf2+8zM'), _afd('tUTx6tLeSOc='), _afd('o1/6/8w='), _afd('t0P67Q=='), _afd('60/78s/gQu9R')):
            sub = os.path.normpath(os.path.join(root, safe, sub_name))
            if not sub.startswith(os.path.normpath(root) + os.sep):
                raise ValueError(_afd('rFji/8zWRalSWqSJlLhxzfGqIVLXkQ=='))
            try:
                os.makedirs(sub, exist_ok=True)
            except Exception:
                pass



    @property
    def classes_file(self) -> str:
        return os.path.join(self.dir, _afd('plr17dPaUqdcSL+G'))

    def load_classes(self) -> List[str]:
        try:
            with open(self.classes_file, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                data = json.load(f)
            classes = data.get(_afd('plr17dPaUg=='))
            if isinstance(classes, list):
                return [str(c) for c in classes]
        except Exception:
            pass
        return []

    def save_classes(self, classes: List[str]) -> bool:
        kept = [str(c).strip() for c in classes if str(c).strip()]

        old_colors = {}
        try:
            with open(self.classes_file, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                data = json.load(f)
            raw = data.get(_afd('pln48dLM'))
            if isinstance(raw, dict):
                old_colors = {str(k): v for k, v in raw.items()}
        except Exception:
            old_colors = {}
        colors = {k: v for k, v in old_colors.items() if k in set(kept)}
        data = {_afd('plr17dPaUg=='): kept, _afd('pln48dLM'): colors}
        p = os.path.normpath(os.path.join(self.dir, _afd('plr17dPaUqdcSL+G')))
        if not p.startswith(os.path.normpath(self.dir) + os.sep):
            return False
        try:
            Path(p).write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding=_afd('sELys5g='))
            return True
        except Exception:
            return False

    def load_class_colors(self) -> Dict[str, str]:
        
        try:
            with open(self.classes_file, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                data = json.load(f)
            raw = data.get(_afd('pln48dLM'))
            if isinstance(raw, dict):
                return {str(k): str(v) for k, v in raw.items()}
        except Exception:
            pass
        return {}

    def save_class_colors(self, colors: Dict[str, str]) -> bool:
        
        classes = self.load_classes()
        known = set(classes)
        clean = {}
        for k, v in (colors or {}).items():
            k = str(k).strip()
            if k in known and str(v).strip():
                clean[k] = str(v).strip()
        p = os.path.normpath(os.path.join(self.dir, _afd('plr17dPaUqdcSL+G')))
        if not p.startswith(os.path.normpath(self.dir) + os.sep):
            return False
        data = {_afd('plr17dPaUg=='): classes, _afd('pln48dLM'): clean}
        try:
            Path(p).write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding=_afd('sELys5g='))
            return True
        except Exception:
            return False

    def class_counts(self) -> Dict[str, int]:
        
        classes = self.load_classes()
        counts = {c: 0 for c in classes}
        for img in self.list_images():
            for cls_id, *_rest in self.read_labels(img):
                if 0 <= cls_id < len(classes):
                    counts[classes[cls_id]] += 1
        return counts



    def list_images(self) -> List[str]:
        
        try:
            names = [n for n in os.listdir(self.images_dir)
                     if os.path.basename(n) == n and n.lower().endswith(IMAGE_EXTS)]
        except Exception:
            return []
        return sorted(names)

    def image_path(self, name: str) -> str:
        safe = _x67d3(name)
        if not safe:
            return ""
        return os.path.join(self.images_dir, safe)

    def label_path(self, name: str) -> str:
        safe = _x67d3(name)
        if not safe:
            return ""
        return os.path.join(self.labels_dir, os.path.splitext(safe)[0] + _afd('60Ls6g=='))

    def has_label(self, name: str) -> bool:
        p = self.label_path(name)
        return bool(p) and os.path.isfile(p)

    def read_labels(self, name: str) -> List[Tuple[int, float, float, float, float]]:
        
        path = self.label_path(name)
        boxes: List[Tuple[int, float, float, float, float]] = []
        if not path:
            return boxes
        try:
            with open(path, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                for line in f:
                    parts = line.split()
                    if len(parts) < 5:
                        continue
                    try:
                        cls_id = int(float(parts[0]))
                        cls_id2, cx, cy, w, h = cls_id, *map(float, parts[1:5])
                    except Exception:
                        continue
                    boxes.append((cls_id2, cx, cy, w, h))
        except Exception:
            return []
        return boxes

    def write_labels(self, name: str,
                     boxes: List[Tuple[int, float, float, float, float]]) -> bool:
        
        safe = _x67d3(name)
        if not safe:
            return False
        b = os.path.normpath(self.labels_dir)
        p = os.path.normpath(os.path.join(b, os.path.splitext(safe)[0] + _afd('60Ls6g==')))
        if not p.startswith(os.path.normpath(self.labels_dir) + os.sep):
            return False
        lines = []
        for cls_id, cx, cy, w, h in boxes:
            cx = min(1.0, max(0.0, float(cx)))
            cy = min(1.0, max(0.0, float(cy)))
            w = min(1.0, max(0.0, float(w)))
            h = min(1.0, max(0.0, float(h)))
            lines.append(_afd('vku05ZqRF+9LG6vSyetjkL2wYhOUg4ovvgy6qMbC').format(
                int(cls_id), cx, cy, w, h))
        try:
            Path(p).write_text(_afd('zw==').join(lines) + (_afd('zw==') if lines else ""),
                               encoding=_afd('sELys5g='))
            return True
        except Exception:
            return False

    def delete_image(self, name: str) -> None:
        safe = _x67d3(name)
        if not safe:
            return
        for sub, leaf in ((_afd('rFv1+cXM'), safe),
                          (_afd('qVf2+8zM'), os.path.splitext(safe)[0] + _afd('60Ls6g=='))):
            b = os.path.normpath(self.dir)
            p = os.path.normpath(os.path.join(b, sub, leaf))
            if not p.startswith(os.path.normpath(self.dir) + os.sep):
                continue
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except Exception:
                pass

    def add_image_file(self, src_path: str) -> Optional[str]:
        


        src = str(src_path or "")
        if not os.path.isfile(src):
            return None
        ext = os.path.splitext(src)[1].lower()
        if ext not in IMAGE_EXTS:
            ext = _afd('61zk+Q==')
        stamp = datetime.datetime.now().strftime(_afd('4G+x84Xbfqx+Hp3NtA=='))
        name = _x67d3(stamp + ext)
        n = 1
        while name and os.path.exists(self.image_path(name)):
            name = _x67d3(_afd('vkvL5ZqPEu1LQK0=').format(stamp, n, ext))
            n += 1
        if not name:
            return None
        b = os.path.normpath(self.images_dir)
        dest = os.path.normpath(os.path.join(b, name))
        if not dest.startswith(os.path.normpath(self.images_dir) + os.sep):
            return None
        try:
            shutil.copyfile(src, dest)
            return name
        except Exception:
            return None

    def add_image_qimage(self, qimage, quality: int = 95) -> Optional[str]:
        
        stamp = datetime.datetime.now().strftime(_afd('4G+x84Xbfqx+Hp3NtA=='))
        b = os.path.normpath(self.images_dir)
        stem = _x67d3(stamp)
        name = stem + _afd('61zk+Q==')
        n = 1
        while name and os.path.exists(os.path.join(b, name)):
            name = _afd('vkvL5ZqPEu1LFbqYgA==').format(stem, n)
            n += 1
        dest = os.path.normpath(os.path.join(b, name))
        if not dest.startswith(os.path.normpath(self.images_dir) + os.sep):
            return None
        try:
            ok = qimage.save(dest, _afd('j2bT'), quality)
        except Exception:
            ok = False
        if not ok:
            name = _x67d3(os.path.splitext(name)[0] + _afd('60b6+Q=='))
            dest = os.path.normpath(os.path.join(b, name))
            if not dest.startswith(os.path.normpath(self.images_dir) + os.sep):
                return None
            try:
                ok = bool(name) and qimage.save(dest, _afd('lXjT'))
            except Exception:
                ok = False
        return name if ok else None

    def stats(self) -> Dict[str, int]:
        images = self.list_images()
        labeled = sum(1 for n in images if self.has_label(n))
        boxes = 0
        for n in images:
            boxes += len(self.read_labels(n))
        return {_afd('rFv1+cXM'): len(images), _afd('qVf2+8zaRQ=='): labeled, _afd('p1ns+9M='): boxes,
                _afd('plr17dPaUg=='): len(self.load_classes())}



    @property
    def sample_file(self) -> str:
        return os.path.join(self.dir, _afd('tlf57szaD+NFVL4='))

    def load_sample(self) -> List[str]:
        try:
            with open(self.sample_file, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                data = json.load(f)
            imgs = data.get(_afd('rFv1+cXM'))
            if isinstance(imgs, list):
                known = set(self.list_images())
                return [_x67d3(n) for n in imgs if _x67d3(n) in known]
        except Exception:
            pass
        return []

    def sample_target(self) -> int:
        



        try:
            with open(self.sample_file, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                data = json.load(f)
            n = int(data.get(_afd('sVfm+cXL')) or 0)
            return n if 0 < n <= 500 else 0
        except Exception:
            return 0

    def save_sample(self, images: List[str], target: int = 0) -> bool:
        safe = [_x67d3(n) for n in images if _x67d3(n)]
        p = os.path.normpath(os.path.join(self.dir, _afd('tlf57szaD+NFVL4=')))
        if not p.startswith(os.path.normpath(self.dir) + os.sep):
            return False
        payload: Dict[str, object] = {_afd('rFv1+cXM'): safe}
        try:
            t = int(target or 0)
        except Exception:
            t = 0
        if 0 < t <= 500:
            payload[_afd('sVfm+cXL')] = t
        try:
            Path(p).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding=_afd('sELys5g='))
            return True
        except Exception:
            return False

    def make_sample(self, k: int = 5, reset: bool = False) -> List[str]:
        




        import random
        rng = random.SystemRandom()
        images = self.list_images()
        want = max(0, int(k))
        if reset:
            pool = list(images)
            rng.shuffle(pool)
            return pool[:want] if want else []
        existing = list(self.load_sample())
        pool = [n for n in images if n not in set(existing)]
        need = max(0, want - len(existing))
        if need > 0 and pool:
            rng.shuffle(pool)
            existing += pool[:need]
        return existing



    def _write_split_list(self, stage: str, filename: str, items: List[str]) -> str:
        
        b = os.path.normpath(self.dir)
        p = os.path.normpath(os.path.join(b, stage, os.path.basename(filename)))
        if not p.startswith(os.path.normpath(self.dir) + os.sep):
            raise ValueError(_afd('tkb499SfTeBFT/CNlL5knfi4eFnDkZZ8oEK0+snN'))
        text = "".join(n.replace(_afd('mQ=='), _afd('6g==')) + _afd('zw==') for n in items)
        Path(p).write_text(text, encoding=_afd('sELys5g='))
        return p

    def _write_yaml_file(self, stage: str, train_txt: str, val_txt: str) -> str:
        b = os.path.normpath(self.dir)
        yaml_path = os.path.normpath(os.path.join(b, stage, _afd('oVfg/47GQORa')))
        if not yaml_path.startswith(os.path.normpath(self.dir) + os.sep):
            raise ValueError(_afd('vFf58oDPQP1eG7WbhLx1iO7rPFzWhIRqsRbw99I='))
        classes = self.load_classes()
        lines = [_afd('5hZzChGfeMZ6dDhGSjq+bnh8/dg+X9fnQpxxFAhYtRbQs0A='),
                 _afd('tVfg9pqfWvQ=').format(self.dir.replace(_afd('mQ=='), _afd('6g=='))),
                 _afd('sUT1986FAfJL').format(train_txt.replace(_afd('mQ=='), _afd('6g=='))),
                 _afd('s1f4pIDEXA==').format(val_txt.replace(_afd('mQ=='), _afd('6g=='))),
                 _afd('q1WuvtvC').format(len(classes)),
                 _afd('q1f5+9OF')]
        for i, c in enumerate(classes):
            lines.append(_afd('5Rbv45qfWvQ=').format(i, json.dumps(c, ensure_ascii=False)))
        Path(yaml_path).write_text(_afd('zw==').join(lines) + _afd('zw=='), encoding=_afd('sELys5g='))
        return yaml_path

    def _make_stage_weights_dir(self, stage: str) -> None:
        b = os.path.normpath(self.dir)
        w = os.path.normpath(os.path.join(b, stage, _afd('slP9+cjLUg==')))
        if not w.startswith(os.path.normpath(self.dir) + os.sep):
            raise ValueError(_afd('slP9+cjLUqlSUqLIgq5mjO2uKx3GhINutlPgvsTWUw=='))
        try:
            os.makedirs(w, exist_ok=True)
        except Exception:
            pass

    def prepare_pretrain(self) -> Optional[str]:
        
        names = [n for n in self.load_sample() if self.has_label(n)]
        if not names:
            return None
        self._make_stage_weights_dir(_afd('tUTx6tLeSOc='))
        train_txt = self._write_split_list(_afd('tUTx6tLeSOc='), _afd('sUT1986RVfFC'),
                                           [self.image_path(n) for n in names])
        val_txt = self._write_split_list(_afd('tUTx6tLeSOc='), _afd('s1f4sNTHVQ=='),
                                         [self.image_path(n) for n in names])
        return self._write_yaml_file(_afd('tUTx6tLeSOc='), train_txt, val_txt)

    def prepare_final(self, val_ratio: float = 0.15) -> Optional[Dict[str, object]]:
        
        images = [n for n in self.list_images() if self.has_label(n)]
        if len(images) < 2:
            return None
        import random
        random.SystemRandom().shuffle(images)
        n_val = max(1, min(len(images) - 1,
                           int(round(len(images) * float(val_ratio)))))
        val_names = images[:n_val]
        train_names = images[n_val:]
        if not train_names:
            train_names, val_names = val_names, train_names
        self._make_stage_weights_dir(_afd('o1/6/8w='))
        train_txt = self._write_split_list(_afd('o1/6/8w='), _afd('sUT1986RVfFC'),
                                           [self.image_path(n) for n in train_names])
        val_txt = self._write_split_list(_afd('o1/6/8w='), _afd('s1f4sNTHVQ=='),
                                         [self.image_path(n) for n in val_names])
        yaml_path = self._write_yaml_file(_afd('o1/6/8w='), train_txt, val_txt)
        return {_afd('vFf58g=='): yaml_path, _afd('sUT1984='): len(train_names), _afd('s1f4'): len(val_names)}



    def pretrain_onnx(self) -> str:
        return os.path.join(self.pretrain_dir, _afd('slP9+cjLUg=='), _afd('tUTx6tLeSOcYVL6Gnw=='))

    def pretrain_pt(self) -> str:
        return os.path.join(self.pretrain_dir, _afd('slP9+cjLUg=='), _afd('tUTx6tLeSOcYS6Q='))

    def final_onnx(self) -> str:
        return os.path.join(self.final_dir, _afd('slP9+cjLUg=='), _afd('p1Pn6o7QT+dO'))

    def final_pt(self) -> str:
        return os.path.join(self.final_dir, _afd('slP9+cjLUg=='), _afd('p1Pn6o7PVQ=='))



    def delete_self(self) -> bool:
        root = datasets_root()
        d = os.path.normpath(os.path.join(root, sanitize_name(self.name)))
        if not d.startswith(os.path.normpath(root) + os.sep) or not os.path.isdir(d):
            return False
        try:
            shutil.rmtree(d, ignore_errors=True)
            return True
        except Exception:
            return False





_x392a = {_afd('rFv1+cXM'), _afd('qVf2+8zM'), _afd('plf39sU='), _afd('mmnk58PeQuFTZI8='), _afd('61H96g==')}


def _x63a8(d: str) -> str:
    
    p = os.path.join(str(d), _afd('qFnw+8yRTudYQw=='))
    if os.path.isfile(p):
        return p
    try:
        names = sorted(n for n in os.listdir(d) if str(n).lower().endswith(_afd('61n68Ng=')))
    except Exception:
        return ""
    for n in names:
        cand = os.path.join(str(d), n)
        if os.path.isfile(cand):
            return cand
    return ""


def scan_model_dirs(limit: int = 3000) -> List[str]:
    



    try:
        root = os.path.normpath(yolo_root())
    except Exception:
        return []
    out: List[str] = []
    seen: set = set()
    visited = 0
    try:
        for base, dirs, files in os.walk(root):
            visited += 1
            if visited > int(limit):
                break
            try:
                dirs[:] = [d for d in dirs if d not in _x392a]
            except Exception:
                pass
            nb = os.path.normpath(base)
            if nb != root and not nb.startswith(root + os.sep):
                continue
            low_files = {str(f).lower() for f in files}
            if _afd('qFnw+8yRTudYQw==') not in low_files:
                continue
            key = nb.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(nb)
    except Exception:
        return out
    return out


def autoregister_trained_models(limit: int = 3000) -> int:
    




    try:
        root_low = os.path.normpath(models_root()).lower()
    except Exception:
        return 0
    known = set()
    try:
        known = {os.path.normpath(d).lower() for d in load_model_dirs()}
    except Exception:
        known = set()
    added = 0
    for d in scan_model_dirs(limit=limit):
        dd = os.path.normpath(d)
        low = dd.lower()
        if low == root_low or low.startswith(root_low + os.sep):
            continue
        if low in known:
            continue
        try:
            if add_model_dir(dd):
                known.add(low)
                added += 1
        except Exception:
            continue
    return added


def import_model_path(path: str) -> Optional[Dict[str, object]]:
    




    p = _x34ff(path)
    if not p:
        return None
    base_dir = ""
    onnx = ""
    if os.path.isdir(p):
        base_dir = p
        onnx = _x63a8(p)
    elif os.path.isfile(p) and p.lower().endswith(_afd('61n68Ng=')):
        base_dir = os.path.dirname(p)
        onnx = p
    if not onnx or not os.path.isfile(onnx):
        return None
    target = os.path.normpath(onnx)
    if os.path.basename(target) == _afd('qFnw+8yRTudYQw=='):
        add_model_dir(base_dir)
    else:
        stem = os.path.splitext(os.path.basename(target))[0]
        try:
            meta = load_model_meta(target) or {}
        except Exception:
            meta = {}
        if not isinstance(meta, dict):
            meta = {}
        if not (meta.get(_afd('plr17dPaUg==')) or []):

            try:
                from mainapp.zujian import yolo_runtime as _yr
                net = _yr.get_net(target)
                n = int(net.num_classes() or 0) if net is not None else 0
                if n > 0:
                    meta = dict(meta)
                    meta[_afd('plr17dPaUg==')] = [_afd('plr17dPgWvQ=').format(i) for i in range(n)]
                    meta[_afd('rFjk69TgUuBMXg==')] = int(getattr(net, _afd('rFjk69TgUuBMXg=='), 0) or 640)
            except Exception:
                pass
        reg = register_model(target, meta, name=stem)
        if not reg:
            return None
        target = str(reg.get(_afd('qlj65g==')) or target)
    want = os.path.normpath(target).lower()
    for m in list_models(include_scanned=True):
        try:
            if os.path.normpath(str(m.get(_afd('qlj65g==')) or "")).lower() == want:
                return m
        except Exception:
            continue
    return None


def list_models(*, include_scanned: bool = False) -> List[Dict[str, object]]:
    



    root = models_root()
    b = os.path.normpath(root)
    out: List[Tuple[float, Dict[str, object]]] = []
    seen: set = set()

    def _add_dir(d: str, external: bool) -> None:
        dd = os.path.normpath(d)
        onnx = os.path.join(dd, _afd('qFnw+8yRTudYQw=='))
        if not os.path.isfile(onnx):
            return
        key = os.path.normpath(onnx).lower()
        if key in seen:
            return
        seen.add(key)
        meta = load_model_meta(dd)
        try:
            ts = os.path.getmtime(onnx)
        except Exception:
            ts = 0.0
        out.append((ts, {_afd('q1f5+w=='): os.path.basename(dd), _afd('oV/m'): dd, _afd('qlj65g=='): onnx,
                         _afd('qFPg/w=='): meta, _afd('oE7g+9LRQOU='): bool(external)}))

    try:
        for name in os.listdir(root):
            d = os.path.normpath(os.path.join(b, os.path.basename(name)))
            if not d.startswith(os.path.normpath(root) + os.sep) or not os.path.isdir(d):
                continue
            _add_dir(d, False)
    except Exception:
        pass
    for d in load_model_dirs():
        _add_dir(d, True)
    if include_scanned:

        root_low = b.lower()
        for d in scan_model_dirs():
            dd = os.path.normpath(d)
            dlow = dd.lower()
            external = not (dlow == root_low
                            or dlow.startswith(root_low + os.sep))
            _add_dir(dd, external)
    out.sort(reverse=True)
    return [m for _t, m in out]


def model_meta_path(name: str) -> str:
    sub = sanitize_name(name)
    leaf = os.path.basename(_afd('qFnw+8yRS/pZVQ=='))
    b = os.path.normpath(models_root())
    p = os.path.normpath(os.path.join(b, os.path.basename(sub), leaf))
    if not p.startswith(os.path.normpath(models_root()) + os.sep):
        raise ValueError(_afd('rFji/8zWRalbVLSNi/1rjPCu'))
    return p


def load_model_meta(name_or_path: str) -> Dict[str, object]:
    



    p = str(name_or_path or "")
    cands: List[str] = []
    if os.path.isfile(p):
        if p.lower().endswith(_afd('61zn8c4=')):
            cands.append(p)
        elif p.lower().endswith(_afd('61n68Ng=')):
            cands.append(os.path.join(os.path.dirname(p),
                                      os.path.basename(p)[:-5] + _afd('61zn8c4=')))
            cands.append(os.path.join(os.path.dirname(p), _afd('qFnw+8yRS/pZVQ==')))
        elif p.lower().endswith(_afd('60bg')):


            cands.append(os.path.join(os.path.dirname(p),
                                      os.path.basename(p)[:-3] + _afd('61zn8c4=')))
        else:
            return {}
    elif os.path.isdir(p):
        cands.append(os.path.join(p, _afd('qFnw+8yRS/pZVQ==')))
    else:
        try:
            cands.append(model_meta_path(p))
        except ValueError:
            return {}

        try:
            sub = sanitize_name(p)
            for d in load_model_dirs():
                if os.path.basename(d) == sub:
                    cands.append(os.path.join(d, _afd('qFnw+8yRS/pZVQ==')))
        except Exception:
            pass
    root = models_root()
    for c in cands:
        if not os.path.isfile(c):
            continue
        if not os.path.isabs(c) and \
                not os.path.normpath(c).startswith(os.path.normpath(root) + os.sep):
            continue
        try:
            with open(c, _afd('tw=='), encoding=_afd('sELys5g=')) as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            continue
    return {}


def register_model(src_onnx: str, meta: Dict[str, object],
                   name: Optional[str] = None,
                   dest_dir: str = "") -> Optional[Dict[str, object]]:
    



    src = str(src_onnx or "")
    if not os.path.isfile(src):
        return None
    base_name = sanitize_name(str(name or meta.get(_afd('q1f5+w==')) or _afd('vFn48f/STu1TVw==')))
    root = os.path.normpath(models_root())
    dest = _x34ff(dest_dir) or root

    try:
        os.makedirs(dest, exist_ok=True)
    except Exception:
        dest = root
    if not os.path.isdir(dest):
        dest = root
    try:
        dd = unique_dir(dest, base_name)
    except Exception:
        dd = unique_dir(root, base_name)
    if not os.path.normpath(dd).startswith(os.path.normpath(dest) + os.sep):
        return None
    try:
        os.makedirs(dd, exist_ok=True)
        dest_onnx = os.path.normpath(os.path.join(dd, _afd('qFnw+8yRTudYQw==')))
        meta_json = os.path.normpath(os.path.join(dd, _afd('qFnw+8yRS/pZVQ==')))
        if not dest_onnx.startswith(os.path.normpath(dd) + os.sep) or \
                not meta_json.startswith(os.path.normpath(dd) + os.sep):
            return None
        shutil.copyfile(src, dest_onnx)
        final_meta = dict(meta)
        final_meta[_afd('q1f5+w==')] = os.path.basename(dd)
        final_meta[_afd('o1/4+w==')] = _afd('qFnw+8yRTudYQw==')
        final_meta[_afd('pkTx/9TaRQ==')] = datetime.datetime.now().strftime(_afd('4G+5u82SBO0WHpjSwpA/yM4='))
        final_meta[_afd('plr17dPaUg==')] = [str(c) for c in (meta.get(_afd('plr17dPaUg==')) or [])]
        try:
            final_meta[_afd('rFjk69TgUuBMXg==')] = int(meta.get(_afd('rFjk69TgUuBMXg==')) or 640)
        except Exception:
            final_meta[_afd('rFjk69TgUuBMXg==')] = 640
        Path(meta_json).write_text(
            json.dumps(final_meta, ensure_ascii=False, indent=2), encoding=_afd('sELys5g='))
        external = not (os.path.normpath(dd) == root
                        or os.path.normpath(dd).startswith(root + os.sep))
        if external:
            add_model_dir(dd)
        return {_afd('q1f5+w=='): final_meta[_afd('q1f5+w==')], _afd('oV/m'): dd, _afd('qlj65g=='): dest_onnx,
                _afd('qFPg/w=='): final_meta, _afd('oE7g+9LRQOU='): external}
    except Exception:
        return None


def delete_model(name: str) -> bool:
    
    sub = sanitize_name(name)
    root = models_root()
    d = os.path.normpath(os.path.join(root, sub))
    if d.startswith(os.path.normpath(root) + os.sep) and os.path.isdir(d):
        try:
            shutil.rmtree(d, ignore_errors=True)
            return True
        except Exception:
            return False
    for ext in load_model_dirs():
        if os.path.basename(ext) == sub:
            return remove_model_dir(ext)
    return False


def write_stage_meta(onnx_path: str, meta: Dict[str, object]) -> bool:
    


    src = os.path.normpath(str(onnx_path or ""))
    if not src.lower().endswith(_afd('61n68Ng=')) or not os.path.isfile(src):
        return False
    base = os.path.dirname(src)
    stem = os.path.basename(src)[:-5]
    safe = os.path.basename(stem + _afd('61zn8c4='))
    if safe in ("", _afd('6w=='), _afd('6xg=')):
        return False
    b = os.path.normpath(base)
    p = os.path.normpath(os.path.join(b, safe))
    if not p.startswith(os.path.normpath(base) + os.sep):
        return False
    try:
        Path(p).write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                           encoding=_afd('sELys5g='))
        return True
    except Exception:
        return False


def resolve_model_reference(ref: str, script_dir: str = "") -> Optional[str]:
    




    ref = str(ref or "").strip()
    if not ref:
        return None
    if os.path.isfile(ref):
        return ref

    for m in list_models():
        if str(m.get(_afd('q1f5+w=='))) == ref:
            return str(m.get(_afd('qlj65g==')))

    if script_dir:
        sb = os.path.normpath(script_dir)
        for rel in (ref, os.path.join(_afd('nHnY0UYXgGyosA=='), ref),
                    os.path.join(_afd('nHnY0UYXgGyosA=='), ref, _afd('qFnw+8yRTudYQw=='))):
            cand = os.path.normpath(os.path.join(sb, rel))
            if cand.startswith(sb + os.sep) and os.path.isfile(cand):
                return cand

    if os.path.basename(ref) == ref:
        want = ref if ref.lower().endswith(_afd('61n68Ng=')) else ref + _afd('61n68Ng=')
        b = os.path.normpath(models_root())
        for base, _dirs, files in os.walk(b):
            p = os.path.normpath(os.path.join(base, want))
            if want in files and p.startswith(b + os.sep):
                return p







    yolo_dir = ""
    if script_dir:
        try:
            yolo_dir = os.path.normpath(
                os.path.join(os.path.normpath(str(script_dir)), _afd('nHnY0UYXgGyosA==')))
        except Exception:
            yolo_dir = ""
    if yolo_dir:


        names: List[str] = []
        try:
            parent = os.path.basename(os.path.dirname(ref))
            if parent:
                names.append(parent)
            stem = os.path.splitext(os.path.basename(ref))[0]
            if stem and stem != ref:
                names.append(stem)
        except Exception:
            names = []
        for name in names:
            if not name or name in (_afd('6w=='), _afd('6xg=')):
                continue
            try:
                cand = os.path.normpath(os.path.join(yolo_dir, name, _afd('qFnw+8yRTudYQw==')))
                if cand.startswith(yolo_dir + os.sep) and os.path.isfile(cand):
                    return cand
            except Exception:
                continue



        try:
            found = []
            for name in sorted(os.listdir(yolo_dir)):
                cand = os.path.normpath(os.path.join(yolo_dir, name, _afd('qFnw+8yRTudYQw==')))
                if cand.startswith(yolo_dir + os.sep) and os.path.isfile(cand):
                    found.append(cand)
            if len(found) == 1:
                return found[0]
        except Exception:
            pass
    return None
