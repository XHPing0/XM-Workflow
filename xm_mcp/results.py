"""Typed stdio results for guarded operations."""
import json
from mcp.types import CallToolResult, TextContent


def response(data, *, error=False):
    return CallToolResult(isError=error,structuredContent=data,
                          content=[TextContent(type="text",text=json.dumps(data,ensure_ascii=False))])


def failure(exc):
    message = str(exc)
    try:
        raw = json.loads(message)
        if isinstance(raw,dict) and raw.get("code"):
            return response(raw,error=True)
    except ValueError:
        pass
    code,tip = "INVALID_ARGUMENT","核对工具参数和工作流校验结果"
    if isinstance(exc,TimeoutError):
        code,tip = "TIMEOUT","检查编辑器和任务状态后再试"
    elif "不支持的编辑器操作" in message:
        code,tip = "UNSUPPORTED_VERSION","请保存工作，退出旧编辑器，启动与 MCP 同版本的便携版后重新连接"
    elif isinstance(exc,PermissionError) or any(x in message for x in ("允许观察","授权","暂停 MCP","权限")):
        code,tip = "PERMISSION_DENIED","请在编辑器核对本次授权"
    elif "REVISION_CONFLICT" in message or "版本已变化" in message:
        code,tip = "REVISION_CONFLICT","重新读取版本与引用后再预览"
    elif "已过期" in message or "当前绑定" in message or "重新截图" in message:
        code,tip = "FRAME_UNAVAILABLE","检查绑定窗口并获取新的授权帧"
    elif "取消" in message:
        code,tip = "CANCELLED","操作已取消"
    elif "SESSION_MISMATCH" in message:
        code,tip = "SESSION_MISMATCH","请核对本次运行会话"
    elif isinstance(exc,(FileNotFoundError,ConnectionError)) or "不存在" in message:
        code,tip = "NOT_FOUND","检查编辑器连接、对象及工作流目录"
    return response(dict(code=code,message=message[:1000],retryable=code=="TIMEOUT",next_action=tip),error=True)


def page(items,cursor,limit):
    if type(cursor)!=int or cursor<0 or type(limit)!=int or not 1<=limit<=200:
        raise ValueError("cursor 从 0 开始，limit 应为 1 至 200")
    return items[cursor:cursor+limit],cursor+limit if cursor+limit<len(items) else None
