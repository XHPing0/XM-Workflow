"""Ask about a single XM capability without creating an issue, a backlog or a change."""
from typing import Any

from mcp.server.fastmcp import Context
from mcp.shared.exceptions import McpError
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class FeatureDecision(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    add_feature: bool = Field(title="同意为 XM 加入上述原生功能",
                              description="只针对这项功能。不同意可拒绝或取消。")


async def xm_ask_capability(feature: str, gap: str, native_alternative: str, limitation: str,
                            ctx: Context) -> dict[str, Any]:
    """发现可复用的原生能力缺口后，先询问用户是否加入 XM。先查现有卡片和组合，勿因缺素材或一次检索未命中就提问。

    feature 为一项最小原生功能，gap 说明当前缺口，native_alternative 和 limitation 说明现有做法及局限。
    不传截图、路径、隐私或指令。支持表单时询问一次，否则返回 ask_user，须在对话中向用户提问并等待。
    不能代答。未明确同意不推进。不会写文件、建 Issue、开发、发布或授权外部程序。
    """
    fields = [s.strip() for s in (feature, gap, native_alternative, limitation)]
    if any(not s or len(s) > limit or not s.isprintable()
           for s, limit in zip(fields, (80, 300, 300, 300))):
        raise ValueError("请填写单行功能名称（最多 80 字）、缺口、现有原生方案及局限（各最多 300 字）。")
    feature, gap, native_alternative, limitation = fields
    question = (f"当前缺口为「{gap}」。现有原生做法为「{native_alternative}」，局限是「{limitation}」。"
                f"是否为 XM 加入「{feature}」这项原生功能？")
    result = {"feature": feature, "question": question, "changed": False,
              "decision": "ask_user", "next": "请在对话中询问用户并等待明确答复。不得擅自推进。"}
    params = ctx.session.client_params
    capability = params.capabilities.elicitation if params else None
    if capability is None or (capability.form is None and capability.url is not None):
        return result
    try:
        reply = await ctx.elicit(message=question, schema=FeatureDecision)
    except (McpError, TimeoutError, ValidationError):
        # A client may advertise elicitation without implementing form mode correctly.
        return result
    if reply.action == "accept" and reply.data.add_feature:
        result.update(decision="approved", next="仅同意该项原生功能。外部程序、实机运行、提交 Issue 和发布需另行授权。")
    else:
        result.update(decision="cancelled" if reply.action == "cancel" else "declined",
                      next="不推进该功能，不重复询问。继续已授权的原生方案，若需改变需求先确认。")
    return result
