"""Immutable client-pixel samples. Only an explicitly cropped template can persist."""
from __future__ import annotations

from base64 import b64encode
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
import time
import re

from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen

from mainapp.script_engine import visual
from . import documents

LIFETIME = 600
CACHE_BYTES = 192 * 1024 * 1024
MAX_TEMPLATES = 16
MAX_TEMPLATE_PIXELS = 4096 * 2160


def box(rect, bounds):
    if rect is None:
        return list(bounds)
    if (not isinstance(rect, (list, tuple)) or len(rect) != 4
            or not all(type(n) is int and 0 <= n <= 16384 for n in rect)
            or not min(rect[2:]) or not QRect(*bounds).contains(QRect(*rect))):
        raise ValueError(f"矩形必须为客户区 [x,y,宽,高] 且完全位于 {bounds} 内。")
    return list(rect)


def png(image):
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    if image.isNull() or not image.save(buffer, "PNG"):
        raise ValueError("PNG 编码失败。")
    return bytes(buffer.data())


def preview(image, rect):
    # Keep even incompressible previews below the local JSON transport limit.
    small = image
    if image.width() > 1440 or image.height() > 900:
        small = image.scaled(1440, 900, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return {"png": b64encode(png(small)).decode("ascii"), "preview_size": [small.width(), small.height()],
            "preview_encoding": "png", "preview_scaled": list(rect[2:]) != [small.width(),small.height()],
            "source_size": [image.width(),image.height()],
            "rect": list(rect), "space": "client_px",
            "client_px_per_preview_px": [rect[2] / small.width(), rect[3] / small.height()]}


@dataclass(frozen=True)
class Frame:
    image: QImage
    rect: list
    source: str
    frame_id: str = field(default_factory=lambda: token_urlsafe(16))
    created: float = field(default_factory=time.monotonic)
    timestamp_ms: int = field(default_factory=lambda: time.time_ns() // 1_000_000)
    info: dict = field(default_factory=dict)

    def __post_init__(self):
        if len(self.rect) != 4 or not visual.valid_frame(self.image, *self.rect[2:]):
            raise ValueError("画面尺寸与记录不符，请刷新画面。")

    def metadata(self):
        data = dict(self.info)
        if data:
            data["age_ms"] = round(data["age_ms"] + (time.monotonic() - self.created) * 1000, 3)
        return data

    def crop(self, rect):
        local = visual.local_rect(self.rect, box(rect, self.rect))
        return self.image.copy(*local)

    def rgb(self, x, y):
        px, py, _, _ = visual.local_rect(self.rect, box([x, y, 1, 1], self.rect))
        return self.image.pixelColor(px, py).name().upper()

    def annotate(self, region=None, matches=(), points=()):
        image = self.image.copy()
        with QPainter(image) as painter:
            painter.translate(-self.rect[0], -self.rect[1])
            for rect, color in ([(region, "#FFC247")] if region else []) + [
                    (r, "#37E093") for r in matches]:
                painter.setPen(QPen(QColor(color), 2))
                painter.drawRect(QRect(*rect).adjusted(0, 0, -1, -1))
            for x, y, ok in points:
                painter.setPen(QPen(QColor("#37E093" if ok else "#FF4545"), 2))
                painter.drawEllipse(x - 5, y - 5, 10, 10)
                painter.drawLine(x - 8, y, x + 8, y)
                painter.drawLine(x, y - 8, x, y + 8)
        return preview(image, self.rect)


class FrameCache:
    def __init__(self):
        self.frames = {}

    def trim(self):
        while self.frames:
            oldest = next(iter(self.frames.values()))
            if (time.monotonic() - oldest.created < LIFETIME and len(self.frames) <= 12
                    and sum(f.image.sizeInBytes() for f in self.frames.values()) <= CACHE_BYTES):
                break
            self.frames.pop(oldest.frame_id)

    def add(self, frame):
        self.frames[frame.frame_id] = frame
        self.trim()

    def get(self, frame_id):
        self.trim()
        if frame_id not in self.frames:
            raise ValueError("画面已过期、被释放或不属于当前绑定，请重新截图。")
        return self.frames[frame_id]


def sample(frame, points):
    if not 1 <= len(points) <= 32 or any(not isinstance(p, list) or len(p) != 2 for p in points):
        raise ValueError("请提供 1 到 32 个客户区 [x,y] 取色点。")
    colors = [frame.rgb(*p) for p in points]
    return {"frame_id": frame.frame_id, "points": points, "colors": colors,
            "params": {"取色模式": "单点取色" if len(points) == 1 else "多点取色",
                       "颜色": "丨".join(colors), "坐标": "丨".join(f"{x},{y}" for x, y in points)}}


def compare(before, after, rect=None, tolerance=12):
    import cv2
    import numpy as np
    if type(tolerance) is not int or not 0 <= tolerance <= 255:
        raise ValueError("像素容差应在 0 至 255。")
    if rect is None and before.rect != after.rect:
        raise ValueError("画面范围不同，请指定共同区域。")
    region = box(rect, before.rect)
    a, b = before.crop(region), after.crop(region)

    def pixels(image):
        return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.width(), 4)

    # Both captures are opaque Format_RGB32; no alpha-based changes.
    delta = cv2.absdiff(pixels(a), pixels(b))[:, :, :3].max(axis=2)
    mask = delta > tolerance
    count = int(mask.sum())
    bounds = None
    if count:
        x, y, w, h = cv2.boundingRect(mask.astype(np.uint8))
        bounds = [x + region[0], y + region[1], w, h]
    marked = pixels(b).copy()
    marked[mask] = [66, 76, 255, 255]
    image = QImage(marked.data, region[2], region[3], marked.strides[0], QImage.Format_RGB32)
    return {**preview(image, region), "before_id": before.frame_id, "after_id": after.frame_id,
            "before": before.metadata(), "after": after.metadata(),
            "tolerance": tolerance, "changed_pixels": count, "changed_ratio": count / mask.size,
            "change_box": bounds, "max_delta": int(delta.max()), "changed": bool(count)}


def _store(root, create=False):
    directory = root / ".xm-assets"
    if not documents._regular(root, folder=True):
        raise ValueError("工作流库不存在。")
    if not documents._regular(directory, folder=True) and create:
        directory.mkdir()
    return directory


def _item(path, threshold):
    return {"name": f"{path.stem}-{threshold}", "file_base": path.stem,
            "subfolder": "单张截图", "saved_path": str(path)}


def templates(root, query="", limit=50):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("素材查询上限为 100。")
    folder = _store(root)
    items = []
    if folder.exists():
        for path in sorted(folder.glob("*.png")):
            if query.casefold() not in path.stem.casefold() or not documents._regular(path):
                continue
            if len(items) == limit:
                return {"templates": items, "truncated": True}
            items.append(_item(path, 90))
    return {"templates": items, "truncated": False}


def crop_template(frame, rect, name, threshold=90):
    if not isinstance(name, str) or not re.fullmatch(r"[\w一-鿿-]{1,48}", name):
        raise ValueError("素材名限 1 至 48 个汉字、字母、数字、横线或下划线。")
    documents.validate_name(name)
    if type(threshold) is not int or not 1 <= threshold <= 100:
        raise ValueError("相似度必须为 1 到 100 的整数。")
    image = frame.crop(rect)
    validate_template(image)
    raw = png(image)
    digest = sha256(raw).hexdigest()
    return {**preview(image, rect), "frame_id": frame.frame_id, "sha256": digest, "saved": False,
            "template_encoding":"png","lossless":True,
            "name": name, "threshold": threshold}, raw


def validate_template(image):
    if min(image.width(), image.height()) < 3 or image.width() * image.height() > MAX_TEMPLATE_PIXELS:
        raise ValueError(f"模板宽高至少 3 像素，最多 {MAX_TEMPLATE_PIXELS} 像素。")
    import numpy as np
    rgba=image.convertToFormat(QImage.Format_RGBA8888)
    pixels=np.frombuffer(rgba.constBits(),np.uint8).reshape(-1,4)
    if not np.any(pixels[:,:3]!=pixels[0,:3]):
        raise ValueError("纯色模板无法可靠定位，建议使用颜色卡或扩大范围。")


def save_template(root, result, raw):
    digest = result["sha256"]
    path = _store(root, True) / f"{result['name']}_{digest[:16]}.png"
    exists = documents._regular(path)
    if exists and sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("素材内容与摘要不符，拒绝覆盖。")
    if not exists:
        with path.open("xb") as out:
            out.write(raw)
    return {**result, "saved": True, "reused": exists, "template": _item(path, result["threshold"])}


def safe_template(root: Path, value: str):
    """Allow only regular local image files within managed XM image folders."""
    path = Path(value)
    if not path.is_absolute() or not path.is_relative_to(root) or ".." in path.parts:
        raise ValueError("仅可测试工作流库内的 XM 模板。")
    parts = path.relative_to(root).parts
    if not ((len(parts) == 2 and parts[0] == ".xm-assets") or
            (len(parts) >= 3 and parts[1] == "图片存储")):
        raise ValueError("模板应在 .xm-assets 或工作流的图片存储目录内。")
    if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".bmp") or any(
            ":" in part or part.rstrip(" .") != part for part in parts):
        raise ValueError("无效的图片路径。")
    current = root
    for part in parts[:-1]:
        current /= part
        if not documents._regular(current, folder=True):
            raise ValueError("找不到素材目录。")
    if not documents._regular(path) or path.stat().st_size > 40 * 1024 * 1024:
        raise ValueError("素材不存在或超过 40 MiB。")
    return path
