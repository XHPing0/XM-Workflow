















from __future__ import annotations
import base64 as _afb
_afk = b'\x18l\xbb\xce\x06\x87i\xa7N\xcej\xa4\xf4\x02(\xe4\xd3\xcc7O\xd7 F\x88'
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
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


THUMB_SIZE = 32
TOPK_DEFAULT = 12
TOPK_MAX = 32
DHASH_HAMMING_MAX = 12
DHASH_HAMMING_STRICT = 6




DHASH_QUICK_HIT_HAMMING = 3



DHASH_QUICK_REJECT_HAMMING = 30



EARLY_STOP_HAMMING_GAP = 4


def compute_thumb(gray):
    
    try:
        import cv2
    except Exception:
        return None
    if gray is None:
        return None
    try:
        h, w = gray.shape[:2]
    except Exception:
        return None
    if h <= 0 or w <= 0:
        return None
    try:
        if int(h) == THUMB_SIZE and int(w) == THUMB_SIZE:
            return gray
        return cv2.resize(gray, (THUMB_SIZE, THUMB_SIZE), interpolation=cv2.INTER_AREA)
    except Exception:
        return None


def compute_dhash_from_thumb(thumb) -> int:
    
    if thumb is None:
        return 0
    try:
        h, w = thumb.shape[:2]
    except Exception:
        return 0
    if h < THUMB_SIZE or w < THUMB_SIZE:
        return 0
    bits = 0
    bit_pos = 0
    try:
        for ry in range(THUMB_SIZE):
            row = thumb[ry]
            for rx in range(THUMB_SIZE - 1):
                try:
                    a = int(row[rx])
                    b = int(row[rx + 1])
                except Exception:
                    a = 0
                    b = 0
                if a > b:
                    bits |= (1 << bit_pos)
                bit_pos += 1
    except Exception:
        return 0
    return int(bits) & ((1 << 64) - 1)


def compute_dhash(gray) -> int:
    
    thumb = compute_thumb(gray)
    if thumb is None:
        return 0
    return compute_dhash_from_thumb(thumb)


def hamming_distance(a: int, b: int) -> int:
    
    try:
        x = int(a) ^ int(b)
    except Exception:
        return 64
    c = 0
    try:
        c = bin(x).count(_afd('KQ=='))
    except Exception:
        c = 64
    return int(c)


class _x15cb:
    __slots__ = (_afd('dg3Wqw=='), _afd('bATJq3XvBssq'), _afd('fx7atw=='), _afd('bATOo2Q='), _afd('fATavW4='), _afd('aA3Ppg=='), _afd('dRjSo2PYB9Q='), _afd('awXBqw=='), _afd('dwc='))

    def __init__(self, name: str, threshold: float, gray, thumb, dhash: int,
                 path: str, mtime_ns: int, size: int, ok: bool):
        self.name = str(name or "")
        self.threshold = float(threshold)
        self.gray = gray
        self.thumb = thumb
        self.dhash = int(dhash)
        self.path = str(path or "")
        self.mtime_ns = int(mtime_ns)
        self.size = int(size)
        self.ok = bool(ok)


class TemplateIndex:
    

    def __init__(self):
        self._entries: List[_x15cb] = []
        self._lock = threading.RLock()
        self._stat_total = 0
        self._stat_cached = 0
        self._stat_failed = 0

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    @property
    def entries(self) -> List[_x15cb]:
        with self._lock:
            return list(self._entries)

    def stat(self) -> Dict[str, int]:
        with self._lock:
            return {
                _afd('bAPPr2o='): int(self._stat_total),
                _afd('ew3YpmPj'): int(self._stat_cached),
                _afd('fg3SomPj'): int(self._stat_failed),
                _afd('eQ/Pp3Di'): int(sum(1 for e in self._entries if e.ok)),
            }

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._stat_total = 0
            self._stat_cached = 0
            self._stat_failed = 0

    def add(self, name: str, threshold: float, gray,
            path: str = "", mtime_ns: int = 0, size: int = 0) -> _x15cb:
        with self._lock:
            if gray is None:
                self._stat_total += 1
                self._stat_failed += 1
                e = _x15cb(str(name or ""), float(threshold), None, None, 0,
                           str(path or ""), int(mtime_ns), int(size), False)
                self._entries.append(e)
                return e
            thumb = compute_thumb(gray)
            dh = compute_dhash_from_thumb(thumb) if thumb is not None else 0
            self._stat_total += 1
            e = _x15cb(str(name or ""), float(threshold), gray, thumb, int(dh),
                       str(path or ""), int(mtime_ns), int(size), True)
            self._entries.append(e)
            return e

    def replace_all(self, templates: Sequence[Dict[str, Any]]) -> None:
        
        with self._lock:
            self._entries.clear()
            self._stat_total = 0
            self._stat_cached = 0
            self._stat_failed = 0
        for it in templates or []:
            if not isinstance(it, dict):
                continue
            try:
                self.add(
                    str(it.get(_afd('dg3Wqw=='), "") or ""),
                    float(it.get(_afd('bATJq3XvBssq'), 1.0) or 1.0),
                    it.get(_afd('fx7atw=='), None),
                    str(it.get(_afd('aA3Ppg=='), "") or ""),
                    int(it.get(_afd('dRjSo2PYB9Q='), 0) or 0),
                    int(it.get(_afd('awXBqw=='), 0) or 0),
                )
            except Exception:
                self._stat_failed += 1

    def query_topk(self, region_gray, k: int = TOPK_DEFAULT) -> List[int]:
        
        with self._lock:
            entries = list(self._entries)
        if not entries:
            return []
        thumb = compute_thumb(region_gray)
        if thumb is None:
            return []
        qhash = compute_dhash_from_thumb(thumb)
        scored: List[Tuple[int, int]] = []
        for idx, e in enumerate(entries):
            if not e.ok:
                continue
            d = hamming_distance(qhash, e.dhash)
            scored.append((int(d), int(idx)))
        scored.sort(key=lambda x: (x[0], x[1]))
        try:
            kk = int(k)
        except Exception:
            kk = TOPK_DEFAULT
        if kk <= 0:
            kk = TOPK_DEFAULT
        kk = max(1, min(TOPK_MAX, kk))
        return [int(idx) for _, idx in scored[:kk]]

    def get_entry(self, idx: int) -> Optional[_x15cb]:
        with self._lock:
            if 0 <= int(idx) < len(self._entries):
                return self._entries[int(idx)]
        return None

    def to_template_dicts(self) -> List[Dict[str, Any]]:
        
        out: List[Dict[str, Any]] = []
        with self._lock:
            for e in self._entries:
                if not e.ok:
                    continue
                out.append({
                    _afd('dg3Wqw=='): e.name,
                    _afd('bATJq3XvBssq'): e.threshold,
                    _afd('fx7atw=='): e.gray,
                })
        return out


def build_index_for_node(
    index: TemplateIndex,
    templates: Sequence[Dict[str, Any]],
    cache: Optional[Dict[Tuple[str, int, int], Any]] = None,
    cache_lock: Optional[threading.RLock] = None,
    progress_callback: Optional[Any] = None,
) -> None:
    









    if index is None:
        return
    index.clear()
    items = list(templates or [])
    total = max(1, len(items))
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        try:
            name = str(it.get(_afd('dg3Wqw=='), "") or "")
            threshold = float(it.get(_afd('bATJq3XvBssq'), 1.0) or 1.0)
            gray = it.get(_afd('fx7atw=='), None)
            path = str(it.get(_afd('aA3Ppg=='), "") or "")
            mtime_ns = int(it.get(_afd('dRjSo2PYB9Q='), 0) or 0)
            size = int(it.get(_afd('awXBqw=='), 0) or 0)
        except Exception:
            continue
        thumb = None
        dh = 0
        try:
            cache_key = (os.path.abspath(path) if path else name, int(mtime_ns), int(size))
            if cache is not None and path:
                if cache_lock is not None:
                    with cache_lock:
                        hit = cache.get(cache_key)
                else:
                    hit = cache.get(cache_key) if cache is not None else None
                if isinstance(hit, tuple) and len(hit) >= 2:
                    try:
                        t_thumb, t_dh = hit[0], hit[1]
                    except Exception:
                        t_thumb, t_dh = None, 0
                    if t_thumb is not None:
                        thumb = t_thumb
                        dh = int(t_dh or 0)
        except Exception:
            thumb = None
            dh = 0
        if thumb is None and gray is not None:
            try:
                thumb = compute_thumb(gray)
                if thumb is not None:
                    dh = compute_dhash_from_thumb(thumb)
                    if cache is not None and path:
                        tup = (thumb, int(dh))
                        if cache_lock is not None:
                            with cache_lock:
                                cache[cache_key] = tup
                        else:
                            cache[cache_key] = tup
            except Exception:
                thumb = None
                dh = 0
        try:
            index.add(name, threshold, gray, path=path, mtime_ns=mtime_ns, size=size)
        except Exception:
            continue
        if callable(progress_callback):
            try:
                progress_callback(i + 1, total)
            except Exception:
                pass


__all__ = [
    _afd('TCTug0TYOu4Uiw=='),
    _afd('TCPrhVnDLOEPmybw'),
    _afd('TCPrhVnKKP8='),
    _afd('XCT6nU7YIeYDgyPqs11lpYs='),
    _afd('XCT6nU7YIeYDgyPqs117sIGFdBs='),
    _afd('XCT6nU7YOPIHjSH7vEt8u5uNegKebgE='),
    _afd('XCT6nU7YOPIHjSH7pkdioZCYaAeWbQvBVis='),
    _afd('XS3pgl/YOvMBnjXstU9lrZ2LaAiWcA=='),
    _afd('ewPWvnPzDPg6ph/Jlg=='),
    _afd('ewPWvnPzDPgqpgvXnA=='),
    _afd('ewPWvnPzDPgqpgvXnF1OlryhaDu/VSvq'),
    _afd('cA3Wo2/pDvgqpxnQlWxLgQ=='),
    _afd('TAnWvmrmHcIHoA7BjA=='),
    _afd('ehnSomLYAMkqqxL7km1au72jUyo='),
]
