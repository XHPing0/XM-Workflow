"""Shared image and OCR primitives. No capture, UI, path resolution or input dispatch."""
from __future__ import annotations

from . import telemetry
from .cancellation import CancelledError
from .framehub import Unavailable


def valid_frame(image, width, height):
    return (image is not None and not image.isNull() and
            (image.width(), image.height()) == (width, height))


def local_rect(bounds, rect):
    """Translate a checked absolute rectangle into the supplied sample's local pixels."""
    left, top, width, height = bounds
    x, y, w, h = rect
    x, y = x - left, y - top
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
        raise Unavailable("识别区域越过画面边界，请检查客户区坐标和缩放。")
    return x, y, w, h


def match_geometry(origin, rect):
    """Translate a match once. Odd widths and heights round towards the top left."""
    x, y, w, h = map(int, rect)
    x, y = x + origin[0], y + origin[1]
    if w <= 0 or h <= 0:
        raise Unavailable("图片识别目标框尺寸无效。")
    return (x, y, w, h), (x + w // 2, y + h // 2)


def _rgba(image):
    import numpy as np
    from PySide6.QtGui import QImage
    if image is None or image.isNull():
        raise Unavailable("图像为空，无法读取原始像素。")
    rgba = image.convertToFormat(QImage.Format_RGBA8888)
    if rgba.isNull():
        raise Unavailable("图片像素转换失败。")
    # Keep the QImage alive until all views into constBits have been consumed.
    view = np.ndarray((rgba.height(), rgba.width(), 4), np.uint8, buffer=rgba.constBits(),
                      strides=(rgba.bytesPerLine(), 4, 1))
    return rgba, view


def image_bgr(image):
    import cv2
    _owner, rgba = _rgba(image)
    return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR)


def template_data(image):
    """Identical RGB values and transparency masks for a draft and a reloaded PNG."""
    import cv2
    import numpy as np
    _owner, pixels = _rgba(image)
    bgr = cv2.cvtColor(pixels, cv2.COLOR_RGBA2BGR)
    mask = None
    if image.hasAlphaChannel():
        alpha = pixels[:, :, 3]
        if int(alpha.min()) < 250:
            mask = np.where(alpha >= 100, 255, 0).astype(np.uint8)
            keep = mask != 0
            if not keep.any():
                raise Unavailable("图片模板完全透明，请重新选取。")
            bgr[~keep] = bgr[keep].mean(axis=0).astype(np.uint8)
    return {"gray": cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), "bgr": bgr, "mask": mask}


def validated_hits(result, engine="图片"):
    if not isinstance(result, dict) or result.get("error") or not isinstance(result.get("hits"), list):
        raise Unavailable(f"{engine}识别失败，请检查素材、模型和识别参数。")
    hits = result["hits"]
    best = result.get("best_hit")
    if not hits and best is not None:
        raise Unavailable(f"{engine}识别结果矛盾。")
    for item in hits + ([best] if best is not None else []):
        try:
            match_geometry((0,0), item["rect"])
        except (TypeError, KeyError, ValueError, OverflowError) as exc:
            raise Unavailable(f"{engine}识别目标框无效。") from exc
    return hits


def match_templates(image, templates, matcher, *, precise=False, index=None, token=None):
    try:
        if precise:
            from . import color_match
            options = {"check": token.throw_if_cancelled} if token is not None else {}
            result = telemetry.call("inference_ms", color_match.match, image, templates, **options)
        else:
            result = telemetry.call("inference_ms", matcher, image, templates, index=index)
    except (CancelledError, Unavailable):
        raise
    except Exception as exc:
        raise Unavailable("图片识别异常，请检查模板或模型。") from exc
    hits = validated_hits(result)
    best = result.get("best_hit")
    if hits and best is None:
        result = {**result, "best_hit": hits[0]}
    return result


def infer_ocr(engine, pixels, token=None):
    """Use detection after direct reading fails or finds no text. Empty text is valid."""
    if not callable(engine):
        raise Unavailable("OCR 文字识别引擎不可用。")
    if pixels is None:
        raise Unavailable("OCR 画面转换失败。")
    failed = False
    for direct in (True, False):
        if token is not None:
            token.throw_if_cancelled()
        try:
            options = {"use_det": False} if direct else {}
            result = telemetry.call("inference_ms", engine, pixels, **options)
            lines = result.txts
            text = "\n".join(str(t) for t in lines if str(t).strip()) if lines is not None else ""
        except CancelledError:
            raise
        except Exception as exc:
            if not direct:
                raise Unavailable("OCR 推理失败，请检查识别引擎。") from exc
            failed = True
            continue
        if direct and not text:
            continue
        if token is not None:
            token.throw_if_cancelled()
        if not direct and failed:
            telemetry.fallback("ocr", "recognize", "detect")
        return result, text
