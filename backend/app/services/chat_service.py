"""问答服务。"""

import asyncio
import json

from app.core.config import settings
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
        yield _format_sse(event_name=stage_event["event"], data=stage_event["data"])
        await asyncio.sleep(0.35)

    # 定义演示回答分片，模拟流式输出效果。
    answer_chunks = [
        "根据当前演示知识库内容，",
        "试用期员工的请假流程需要先提交申请，",
        "再由直属上级和人力资源共同确认。",
    ]
    for answer_chunk in answer_chunks:
        yield _format_sse(event_name="chunk", data={"content": answer_chunk})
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
    yield _format_sse(event_name="completed", data=completed_payload)


def _format_sse(event_name: str, data: dict) -> str:
    """将数据格式化为 SSE 事件文本。"""
    # 序列化事件体，确保前端能按 JSON 解析。
    serialized_data = json.dumps(data, ensure_ascii=False)
    return f"event: {event_name}\ndata: {serialized_data}\n\n"


def _resolve_chat_model_name(provider_name: str, model_name: str | None) -> str:
    """根据 Provider 解析最终使用的模型名称。"""
    # 如果请求显式指定模型，则直接使用。
    if model_name:
        return model_name
    # 云端 Provider 优先使用云模型配置，未配置时回退到本地默认模型。
    if provider_name == "cloud":
        return settings.cloud_chat_model or settings.ollama_chat_model
    return settings.ollama_chat_model
