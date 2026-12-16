"""Run XM's recognition primitives against an immutable frame, with no action executor."""
from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtGui import QImage, QImageReader

from mainapp.script_engine.services import recognition as native
from .frames import MAX_TEMPLATES, MAX_TEMPLATE_PIXELS, box, safe_template


def _region(frame, params):
    text = params.get("识别范围")
    if not text:
        return None
    parsed = native.parse_text_rect(text)
    if parsed is None:
        raise ValueError("请指定 x,y,宽,高 四个整数。")
    return box(list(parsed), frame.rect)


class _Pixels:
    def __init__(self, frame):
        self.frame = frame

    def capture_screen_region(self, x, y, width, height):
        return self.frame.crop([x, y, width, height])


class _Colors(native.RecognitionService):
    def _capture_region_image(self, mode, hwnd, x, y, w, h, screen_rect):
        return self._capture.frame.crop([x, y, w, h])


def _colors(frame, params, region):
    from mainapp.script_engine import coord_scale
    if coord_scale.is_active():
        raise ValueError("当前引擎正在缩放原始坐标，请结束缩放回放后再测试颜色。")
    coords = native._parse_coords(params.get("坐标", ""))
    if len(coords) > 128 or len(params.get("颜色", "")) > 2048:
        raise ValueError("请减少取色点或颜色数量。")
    if not region:
        for x, y in coords:
            box([x, y, 1, 1], frame.rect)
    p = {**params, "识别模式": "前台模式", "绑定目标窗口": False}
    p.pop("目标窗口", None)
    # Intentionally bypass recognize(): its foreground handler may activate a real window.
    result = _Colors(capture=_Pixels(frame))._recognize_color(
        p, native.RuntimeEnvironment("取色测试", ""), None, native.ParameterPacket.empty())
    if result.details.get("error"):
        raise ValueError("取色错误 " + result.details["error"])
    points = list(result.details["per_point"])
    if any(point.get("actual") is None for point in points):
        raise ValueError("取色点不在画面内。")
    return {"raw_match": result.details["raw_match"], "points": points,
            "point": next(([p["x"], p["y"]] for p in points if p["ok"]), None)}


def _load_image(path):
    reader = QImageReader(str(path))
    size = reader.size()
    if not size.isValid() or size.width() * size.height() > MAX_TEMPLATE_PIXELS:
        raise ValueError("模板尺寸无效或过大。")
    img = reader.read()
    if img.isNull():
        raise ValueError("无法读取模板。")
    return _template_data(img)


def _template_data(img):
    import cv2
    import numpy as np
    bgr = native._local_qimage_to_bgr(img)
    mask = None
    if img.hasAlphaChannel():
        argb = img.convertToFormat(QImage.Format_ARGB32)
        alpha = np.frombuffer(argb.constBits(), np.uint8).reshape(img.height(), img.width(), 4)[:, :, 3]
        if int(alpha.min()) < 250:
            mask = np.where(alpha >= 100, 255, 0).astype(np.uint8)
            if not mask.any():
                raise ValueError("模板完全透明。")
            bgr[mask == 0] = bgr[mask > 0].mean(axis=0).astype(np.uint8)
    return {"gray": cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), "bgr": bgr, "mask": mask}


def _images(root, frame, params, region, cache, draft=None):
    from mainapp.worker.shibiecesi import image_test
    if "YOLO模型" in (params.get("截图模式"), params.get("识别引擎")):
        raise ValueError("单卡测试目前支持本地模板图片，YOLO 请通过已配置的实机工作流验证。")
    items = params.get("图片列表") or []
    # Overlay pending replacements and the optional new slot in the same order as Apply.
    draft = draft or {}
    count = len(items) + int(len(items) in draft)
    if not 1 <= count <= MAX_TEMPLATES:
        raise ValueError(f"请提供 1 到 {MAX_TEMPLATES} 张模板。")
    templates = []
    for i in range(count):
        if i in draft:
            from .frames import validate_template
            image, threshold = draft[i]
            validate_template(image)
            templates.append({**_template_data(image), "name":f"试测模板 {i+1}", "threshold":threshold/100.})
            continue
        item = items[i]
        path = safe_template(root, item.get("saved_path", ""))
        base, threshold = image_test._split_name_similarity(item.get("name"))
        if path not in cache:
            cache[path] = _load_image(path)
        templates.append({**cache[path], "name": base, "threshold": threshold / 100.0})
    precise=params.get("原图精确匹配") is True
    if precise:
        from mainapp.script_engine import color_match
        result=color_match.match(frame.crop(region),templates)
    else:
        result=image_test._match_templates(frame.crop(region),templates,index=None)
    result=_describe_matches(result,region)
    result["match_mode"]="native_color" if precise else "template"
    return result


def _describe_matches(result,region):
    if result.get("error"):
        raise ValueError("图片识别错误 " + str(result["error"]))

    def describe(item):
        if not item:
            return None
        info = {"name": str(item.get("name", "")), "score": float(item.get("score", 0)),
                "threshold": float(item.get("threshold", 1))}
        if item.get("rect") is not None:
            x, y, w, h = map(int, item["rect"])
            info.update(rect=[x + region[0], y + region[1], w, h],
                        center=[x + region[0] + w // 2, y + region[1] + h // 2])
        return info

    hits = result.get("hits") or []
    best = describe(result.get("best_hit") or (hits[0] if hits else None))
    return {"raw_match": bool(hits), "hit_count": len(hits), "hits": [describe(h) for h in hits[:32]],
            "best_hit": best, "best_candidate": describe(result.get("best_any")),
            "point": best.get("center") if best else None, "hit_rect": best.get("rect") if best else None}


class Probe:
    def __init__(self, root: Path, *, local_model_dir=None):
        # Model resolution is opt-in only on the local inspector, never via external requests.
        self.local_model_dir=local_model_dir
        self.root = root
        self.ocr = None

    def _text(self, frame, params, region):
        if self.ocr is None:
            from mainapp.zujian.ocr_recognition import _load_ocr_engine_unsafe
            self.ocr = _load_ocr_engine_unsafe()
        bgr = native._local_qimage_to_bgr(frame.crop(region))
        try:
            result = self.ocr(bgr, use_det=False)
        except Exception:
            result = None
        if not getattr(result, "txts", None):
            result = self.ocr(bgr)
        texts = getattr(result, "txts", None) or []
        text = "\n".join(str(t) for t in texts if str(t).strip())
        scores = getattr(result, "scores", None)
        match = native._x3a21(params.get("操作模式", "判断结果"), params.get("判断模式", "等于"), text, params)
        return {"text": text, "raw_match": bool(match["matched"]),
                "scores": [float(s) for s in scores] if scores is not None else [],
                "point": [region[0] + region[2] // 2, region[1] + region[3] // 2],
                "point_kind": "识别范围中心"}

    def test(self, frame, kind, params, *, annotate=True, cache=None, draft=None):
        started = time.monotonic()
        if params.get("使用传入参数"):
            raise ValueError("请先将上游传入的范围填入识别范围，并关闭使用传入参数。")
        if any(params.get(k) == "屏幕" for k in ("识别范围坐标系", "图片范围坐标系")):
            raise ValueError("单卡测试使用客户区物理坐标，请先转换屏幕坐标。")
        region = _region(frame, params)
        target=params.get("目标窗口")
        if params.get("绑定目标窗口") and isinstance(target,dict) and "xm_capture" in target:
            from mainapp.script_engine.capture_profile import normalize,rectangle,check_points
            area=normalize(target)["xm_capture"]["region"]
            if region:
                rectangle(region,area)
            elif kind=="颜色":
                check_points(params.get("坐标"),area)
        if kind == "颜色":
            data = _colors(frame, params, region)
        elif kind not in ("图片", "OCR") or not region:
            raise ValueError("仅支持颜色、模板图片或 OCR。图片与 OCR 需要识别范围。")
        elif kind == "图片":
            if self.local_model_dir is not None and native._xa112(params)=="YOLO模型":
                env=native.RuntimeEnvironment("图片测试",str(self.local_model_dir))
                data=_describe_matches(native._yolo_match_region(params,env,frame.crop(region)),region)
            else:
                data = _images(self.root, frame, params, region, cache if cache is not None else {},draft)
        else:
            data = self._text(frame, params, region)
        matched = bool(data["raw_match"]) != bool(params.get("反向判断", False))
        result = {**frame.metadata(), "frame_id": frame.frame_id, "card_type": kind, "matched": matched,
                  "region": region, "elapsed_ms": round((time.monotonic() - started) * 1000, 2),
                  "external_actions_executed": False, **data}
        if annotate:
            rects = [hit["rect"] for hit in data.get("hits", ()) if "rect" in hit]
            points = [(p["x"], p["y"], p["ok"]) for p in data.get("points", ())]
            if data.get("point") and kind != "颜色":
                points.append((*data["point"], matched))
            result.update(frame.annotate(region, rects, points))
        return result

    def benchmark(self, frames, kind, params, warmup, iterations, labels, cancel):
        from .performance import statistics
        if kind not in ("颜色", "OCR", "图片") or not 1 <= len(frames) <= 12:
            raise ValueError("基准测试只接受 1 到 12 张已授权的颜色、OCR 或模板样本。")
        if type(warmup) is not int or not 0 <= warmup <= 50 or type(iterations) is not int or not 1 <= iterations <= 1000:
            raise ValueError("预热应为 0 到 50 次，测试应为 1 到 1000 次。")
        if labels is not None and (len(labels) != len(frames) or not all(type(x) is bool for x in labels)):
            raise ValueError("expected 必须为与样本一一对应的布尔标签。")
        cache, values, hits, correct = {}, [], 0, 0
        for n in range(-warmup, iterations):
            if cancel.is_set():
                raise ValueError("已取消单卡基准。")
            i = n % len(frames)
            t = time.perf_counter_ns()
            result = self.test(frames[i], kind, params, annotate=False, cache=cache)
            if n >= 0:
                values.append((time.perf_counter_ns()-t)/1e6)
                hits += int(result["matched"])
                if labels is not None:
                    correct += int(result["matched"] == labels[i])
        return {"warmup": warmup, "iterations": iterations, "timings": statistics(values), "errors": 0,
                "external_actions_executed": False, "hit_rate": hits / iterations,
                "accuracy": correct / iterations if labels is not None else None,
                "labelled": labels is not None, "unit": "ms", "saved": False}

    def tune(self, frames, expected, kind, params, candidates=None):
        if (not 2 <= len(frames) <= 8 or len(expected) != len(frames)
                or any(type(v) is not bool for v in expected) or set(expected) != {True, False}
                or len(set(f.frame_id for f in frames)) != len(frames)):
            raise ValueError("请提供 2 至 8 张不同画面，并标注至少一次应命中和一次不应命中。")
        if kind == "OCR" and params.get("操作模式") == "提取文字":
            raise ValueError("OCR 范围调优需要判断结果及具体文本。")
        defaults = {"图片": [100, 98, 95, 90, 85, 80, 75, 70], "颜色": [0, 2, 4, 8, 12, 16, 24, 32, 48, 64],
                    "OCR": [2, 4, 8, 12]}
        values = defaults[kind] if candidates is None else candidates
        if not 1 <= len(values) <= 12 or any(type(v) is not int for v in values):
            raise ValueError("请指定 1 到 12 个整数候选值。")
        cache, trials = {}, []
        skipped = []
        started = time.monotonic()
        for value in [None, *dict.fromkeys(values)]:
            if time.monotonic() - started > 35:
                raise TimeoutError("调优超时，请缩小范围或减少样本。")
            patch = {}
            if value is not None:
                if kind == "图片":
                    from mainapp.worker.shibiecesi.image_test import _split_name_similarity
                    if len(params.get("图片列表", [])) != 1 or not 1 <= value <= 100:
                        raise ValueError("相似度调优仅支持一张模板，候选范围 1 至 100。")
                    item = params["图片列表"][0]
                    base, _ = _split_name_similarity(item.get("name", ""))
                    if not base:
                        raise ValueError("调优前请为图片列表项设置模板名称。")
                    patch = {"图片列表": [{**item, "name": f"{base}-{value}"}]}
                elif kind == "颜色":
                    if not 0 <= value <= 255 or "-" in params["颜色"]:
                        raise ValueError("容差应在 0 至 255，请移除色值内单独指定的容差。")
                    patch = {c + "容差": value for c in "RGB"}
                else:
                    if not -32 <= value <= 64:
                        raise ValueError("OCR 范围扩展应在 -32 到 64 像素之间。")
                    x, y, w, h = _region(frames[0], params)
                    rect = [x - value, y - value, w + value * 2, h + value * 2]
                    try:
                        for frame in frames:
                            box(rect, frame.rect)
                    except ValueError:
                        skipped.append(value)
                        continue
                    patch = {"识别范围": ",".join(map(str, rect))}
            actual = [self.test(f, kind, {**params, **patch}, annotate=False, cache=cache)["matched"] for f in frames]
            fp = sum(a and not e for a, e in zip(actual, expected))
            fn = sum(e and not a for a, e in zip(actual, expected))
            trials.append({"value": value, "changes": patch, "actual": actual, "false_positive": fp,
                           "false_negative": fn, "correct": len(actual) - fp - fn})
        # Ties keep the original. A suggestion never trades a new false positive for recall.
        baseline = trials[0]
        best = min((t for t in trials if t["false_positive"] <= baseline["false_positive"]),
                   key=lambda t: (-t["correct"], t["false_positive"]))
        return {"frame_ids": [f.frame_id for f in frames], "expected": expected, "trials": trials,
                "skipped_out_of_bounds": skipped, "recommended_changes": best["changes"],
                "passed_on_samples": best["correct"] == len(frames), "saved": False,
                "advice": "首项为原配置。请用新画面复验后按版本预览修改。"}
