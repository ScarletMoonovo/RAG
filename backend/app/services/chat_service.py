"""问答服务。"""

from __future__ import annotations

import asyncio
from typing import Any

from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.documents import Document as LangChainDocument
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.prompt_values import PromptValue
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import RunnableLambda

from app.core.streaming import format_sse_event
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.model_provider_service import resolve_chat_runtime
from app.services.model_providers.factory import get_chat_provider
from app.services.retrieval_service import KnowledgeBaseChunkRetriever, build_answer_sources

# 定义 RAG 问答提示词模板，明确要求基于上下文回答。
RAG_PROMPT_TEMPLATE = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "你是企业知识库问答助手。请严格基于给定上下文回答问题。"
            "如果上下文不足以支持回答，请明确说明“依据不足”，不要编造事实。",
        ),
        (
            "human",
            "问题：{input}\n\n可用上下文：\n{context}",
        ),
    ]
)


async def run_rag_query(payload: ChatRequest) -> ChatResponse:
    """执行标准 RAG 问答链路。"""
    # 解析当前请求的生成模型运行时。
    chat_runtime = resolve_chat_runtime(provider_name=payload.provider, model_name=payload.model_name)
    # 构造知识库检索器，后续交给 LangChain Retrieval Chain 使用。
    retriever = KnowledgeBaseChunkRetriever(
        knowledge_base_id=payload.knowledge_base_id,
        top_k=payload.top_k,
    )

    # 先进行一次检索，便于无命中时直接返回依据不足提示，同时复用缓存避免重复查询。
    retrieved_documents = await asyncio.to_thread(retriever.invoke, payload.question)
    if not retrieved_documents:
        return ChatResponse(
            answer="未在知识库中检索到相关内容，当前无法给出可靠答案。",
            stage_status="no_context",
            provider=chat_runtime.provider_name,
            model_name=chat_runtime.model_name,
            retrieved_count=0,
            sources=[],
        )

    # 基于 Retriever 和 LLM Runnable 组装标准 Retrieval Chain。
    rag_chain = _build_rag_chain(retriever=retriever, chat_runtime=chat_runtime)
    chain_result = await asyncio.to_thread(rag_chain.invoke, {"input": payload.question})

    # 读取 Retrieval Chain 输出，提取答案和上下文。
    answer_text = str(chain_result.get("answer", "")).strip()
    context_documents = list(chain_result.get("context", []))
    source_items = build_answer_sources(context_documents)
    return ChatResponse(
        answer=answer_text,
        stage_status="completed",
        provider=chat_runtime.provider_name,
        model_name=chat_runtime.model_name,
        retrieved_count=len(context_documents),
        sources=source_items,
    )


async def stream_rag_answer(payload: ChatRequest):
    """以 SSE 格式输出标准 RAG 问答流。"""
    try:
        # 推送检索阶段事件，便于前端展示阶段状态。
        yield format_sse_event(
            event_name="status",
            data={"stage": "retrieving", "message": "正在检索知识库"},
        )
        chat_response = await run_rag_query(payload)
        if chat_response.stage_status == "no_context":
            # 无命中时直接返回完成事件，避免前端长时间等待。
            yield format_sse_event(
                event_name="completed",
                data={
                    "stage": "completed",
                    "provider": chat_response.provider,
                    "model_name": chat_response.model_name,
                    "retrieved_count": chat_response.retrieved_count,
                    "sources": [source.model_dump() for source in chat_response.sources],
                    "answer": chat_response.answer,
                },
            )
            return

        # 推送上下文整理阶段事件。
        yield format_sse_event(
            event_name="status",
            data={"stage": "context_ready", "message": "正在整理上下文"},
        )
        # 推送回答生成阶段事件。
        yield format_sse_event(
            event_name="status",
            data={"stage": "generating", "message": "正在生成回答"},
        )

        # 将最终回答拆分为多个片段，模拟流式输出体验。
        for answer_chunk in _split_answer_into_chunks(chat_response.answer):
            yield format_sse_event(event_name="chunk", data={"content": answer_chunk})
            await asyncio.sleep(0.03)

        # 构造完成事件，便于前端统一收尾。
        yield format_sse_event(
            event_name="completed",
            data={
                "stage": "completed",
                "provider": chat_response.provider,
                "model_name": chat_response.model_name,
                "retrieved_count": chat_response.retrieved_count,
                "sources": [source.model_dump() for source in chat_response.sources],
            },
        )
    except Exception as exc:  # noqa: BLE001
        # 在流式输出中主动返回错误事件，避免前端无提示挂起。
        yield format_sse_event(
            event_name="error",
            data={"stage": "failed", "message": f"流式回答失败: {exc}"},
        )


def _build_rag_chain(*, retriever: BaseRetriever, chat_runtime) -> Any:
    """构造标准 Retrieval Chain。"""
    # 使用 RunnableLambda 将自定义 Provider 包装为 LangChain 可执行对象。
    llm_runnable = RunnableLambda(
        lambda prompt_input: _invoke_chat_model(
            prompt_input=prompt_input,
            provider_name=chat_runtime.provider_name,
            model_name=chat_runtime.model_name,
        )
    )
    # 组装标准 Stuff Documents Chain。
    combine_docs_chain = create_stuff_documents_chain(llm_runnable, RAG_PROMPT_TEMPLATE)
    # 组装标准 Retrieval Chain。
    return create_retrieval_chain(retriever, combine_docs_chain)


def _invoke_chat_model(*, prompt_input: PromptValue | str | Any, provider_name: str, model_name: str) -> str:
    """调用当前 Provider 生成最终回答文本。"""
    # 将 PromptValue 或消息列表统一转成纯文本提示词。
    prompt_text = _normalize_prompt_input(prompt_input)
    # 获取生成模型 Provider，并执行同步包装调用。
    chat_provider = get_chat_provider(provider_name=provider_name)
    return asyncio.run(chat_provider.generate_text(prompt=prompt_text, model_name=model_name))


def _normalize_prompt_input(prompt_input: PromptValue | str | Any) -> str:
    """将 LangChain Prompt 输入统一转换为文本。"""
    # PromptValue 优先调用官方 to_string 方法。
    if isinstance(prompt_input, PromptValue):
        return prompt_input.to_string()
    # 字符串输入可直接透传。
    if isinstance(prompt_input, str):
        return prompt_input
    # 消息序列等其他输入统一转成字符串，避免调用失败。
    return str(prompt_input)


def _split_answer_into_chunks(answer_text: str, chunk_size: int = 24) -> list[str]:
    """将回答文本拆分为流式片段。"""
    # 对空回答做兜底处理，避免前端无内容可渲染。
    if not answer_text:
        return ["未生成有效回答。"]
    return [answer_text[index : index + chunk_size] for index in range(0, len(answer_text), chunk_size)]
