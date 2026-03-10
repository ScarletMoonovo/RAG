"""问答与流式输出路由。"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.core.responses import ApiResponse, success_response
from app.core.streaming import create_sse_response
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import run_rag_query, stream_rag_answer

# 定义问答路由对象。
router = APIRouter()


@router.post("/query", response_model=ApiResponse[ChatResponse])
async def query_chat(payload: ChatRequest) -> ApiResponse[ChatResponse]:
    """返回非流式问答结果。"""
    # 执行标准 RAG 问答链路。
    chat_response = await run_rag_query(payload=payload)
    return success_response(data=chat_response)


@router.post("/query-stream")
async def query_chat_stream(payload: ChatRequest) -> StreamingResponse:
    """返回 SSE 形式的流式问答结果。"""
    # 使用统一的 SSE 响应构造器，保持流式接口头信息一致。
    return create_sse_response(stream_rag_answer(payload=payload))
