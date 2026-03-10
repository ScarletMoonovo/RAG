"""问答服务。"""

import asyncio

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.streaming import format_sse_event
from app.schemas.chat import AnswerSourceItem, ChatRequest, ChatResponse
from app.services.model_providers.factory import get_chat_provider


async def create_demo_answer(payload: ChatRequest) -> ChatResponse:
    """构造当前阶段的非流式演示回答。"""
    # 解析最终 Provider 名称。
    resolved_provider = payload.provider or settings.default_chat_provider
    # 解析最终模型名称。
    resolved_model_name = _resolve_chat_model_name(provider_name=resolved_provider, model_name=payload.model_name)
    # 获取对应 Provider 实例。
    chat_provider = get_chat_provider(provider_name=resolved_provider)
    # 构造提示词，后续会替换为真实 RAG Prompt。
    prompt_text = f"请根据知识库回答问题：{payload.question}"
    # 调用 Provider 生成演示文本。
    answer_text = await chat_provider.stream_text(prompt=prompt_text, model_name=resolved_model_name)
    # 构造演示来源列表。
    source_items = [
        AnswerSourceItem(
            document_title="员工手册（2026 版）",
            page_no=12,
            snippet="试用期员工的请假审批需要遵循直属上级与人力资源双重确认流程。",
        )
    ]
    return ChatResponse(
        answer=answer_text,
        stage_status="completed",
        provider=resolved_provider,
        model_name=resolved_model_name,
        sources=source_items,
    )


async def stream_demo_answer(payload: ChatRequest):
    """以 SSE 格式输出演示问答流。"""
    try:
        # 解析最终 Provider 名称。
        resolved_provider = payload.provider or settings.default_chat_provider
        # 解析最终模型名称。
        resolved_model_name = _resolve_chat_model_name(provider_name=resolved_provider, model_name=payload.model_name)
        # 构造阶段事件列表，便于前端展示清晰的状态提示。
        stage_events = [
            {"event": "status", "data": {"stage": "retrieving", "message": "正在检索知识库"}},
            {"event": "status", "data": {"stage": "context_ready", "message": "正在整理上下文"}},
            {"event": "status", "data": {"stage": "generating", "message": "正在生成回答"}},
        ]
        # 按顺序推送阶段事件。
        for stage_event in stage_events:
            yield format_sse_event(event_name=stage_event["event"], data=stage_event["data"])
            await asyncio.sleep(0.35)

        # 定义演示回答分片，模拟流式输出效果。
        answer_chunks = [
            "根据当前演示知识库内容，",
            "试用期员工的请假流程需要先提交申请，",
            "再由直属上级和人力资源共同确认。",
        ]
        for answer_chunk in answer_chunks:
            yield format_sse_event(event_name="chunk", data={"content": answer_chunk})
            await asyncio.sleep(0.2)

        # 构造最终完成事件，便于前端统一收尾。
        completed_payload = {
            "stage": "completed",
            "provider": resolved_provider,
            "model_name": resolved_model_name,
            "sources": [
                {
                    "document_title": "员工手册（2026 版）",
                    "page_no": 12,
                    "snippet": "试用期员工的请假审批需要遵循直属上级与人力资源双重确认流程。",
                }
            ],
        }
        yield format_sse_event(event_name="completed", data=completed_payload)
    except Exception as exc:  # noqa: BLE001
        # 在流式输出中主动返回错误事件，避免前端无提示挂起。
        yield format_sse_event(
            event_name="error",
            data={"stage": "failed", "message": f"流式回答失败: {exc}"},
        )


def _resolve_chat_model_name(provider_name: str, model_name: str | None) -> str:
    """根据 Provider 解析最终使用的模型名称。"""
    # 如果请求显式指定模型，则直接使用。
    if model_name:
        return model_name
    # 云端 Provider 优先使用云模型配置，未配置时回退到本地默认模型。
    if provider_name == "cloud":
        return settings.cloud_chat_model or settings.ollama_chat_model
    # 当 Provider 为 ollama 时，直接使用本地默认模型。
    if provider_name == "ollama":
        return settings.ollama_chat_model
    # 拒绝未知 Provider，避免后续链路使用错误配置。
    raise AppException(
        "不支持的生成模型 Provider",
        code="unsupported_chat_provider",
        status_code=400,
        data={"provider": provider_name},
    )
