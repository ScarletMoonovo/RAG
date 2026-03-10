"""问答与流式输出路由。"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import create_demo_answer, stream_demo_answer

# 定义问答路由对象。
router = APIRouter()


@router.post("/query", response_model=ChatResponse)
async def query_chat(payload: ChatRequest) -> ChatResponse:
    """返回非流式问答结果。"""
    # 生成当前阶段的演示回答结果。
    chat_response = await create_demo_answer(payload=payload)
    return chat_response


@router.post("/query-stream")
async def query_chat_stream(payload: ChatRequest) -> StreamingResponse:
    """返回 SSE 形式的流式问答结果。"""
    # 定义流式媒体类型，便于前端按事件流消费。
    media_type = "text/event-stream"
    # 构造流式响应对象。
    response = StreamingResponse(stream_demo_answer(payload=payload), media_type=media_type)
    return response
