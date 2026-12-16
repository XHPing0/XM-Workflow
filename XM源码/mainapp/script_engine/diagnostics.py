"""Stable, non-sensitive descriptions shared by live, playback and MCP views."""
from uuid import uuid4


# The legacy engine has untyped errors. Only classify their category, never copy text.
ERRORS = {
    "XM_RELEASE": ("输入释放失败", "请确认按键与鼠标状态，停止相关任务并检查输入设备。"),
    "XM_COORD": ("坐标转换失败", "请核对目标窗口、显示缩放和客户区范围。"),
    "XM_CAPTURE": ("画面采集失败", "检查绑定窗口、捕获范围与窗口可见性。"),
    "XM_OCR": ("文字识别失败", "核对 OCR 引擎与样本，在视觉工作台复测。"),
    "XM_IMAGE": ("图片识别失败", "请检查模板文件和识别引擎。"),
    "XM_COLOR": ("颜色识别失败", "请检查取色点和捕获区域。"),
    "XM_INPUT": ("输入执行失败", "请检查目标窗口及操作设备状态。"),
    "XM_NODE": ("卡片执行失败", "定位卡片，检查运行条件与参数。"),
}


def failure(exc, kind):
    code = getattr(exc, "diagnostic_code", None)
    if not isinstance(code, str) or code not in ERRORS:
        code = {"OCR":"XM_OCR", "图片":"XM_IMAGE", "颜色":"XM_COLOR",
                "键盘":"XM_INPUT", "鼠标":"XM_INPUT"}.get(kind, "XM_NODE")
        text = exc.args[0] if exc.args and isinstance(exc.args[0], str) else ""
        for category, words in (
            ("XM_RELEASE", ("按键释放", "鼠标释放", "抬键", "释放按键", "释放鼠标")),
            ("XM_COORD", ("坐标转换",)),
            ("XM_CAPTURE", ("截图", "取帧", "采集", "捕获", "画面不可用", "有效画面")),
            ("XM_OCR", ("OCR", "文字识别")),
            ("XM_COLOR", ("取色", "颜色识别")),
            ("XM_IMAGE", ("图片识别", "模板匹配")),
        ):
            if any(word in text for word in words):
                code = category
                break
    reason, advice = ERRORS[code]
    data = dict(code=code, severity="error", reason=reason, advice=advice, incident_id=uuid4().hex)
    index = getattr(exc, "member_index", None)
    if type(index) is int and 1 <= index <= 32:
        data["member_index"] = index
    return data


def describe(details):
    if details.get("code") == "XM_FALLBACK":
        return f"已切换备用方式　{details.get('primary', '')} → {details.get('secondary', '')}"
    reason, advice = ERRORS.get(details.get("code"), ERRORS["XM_NODE"])
    member = details.get("member_index")
    label = f"成员 #{member}　" if member else ""
    return f"{details.get('code', '')}　{label}{reason}　{advice}"
