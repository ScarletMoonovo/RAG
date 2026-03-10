"""流式响应工具定义。"""

import json
from collections.abc import AsyncGenerator
from typing import Any

from fastapi.responses import StreamingResponse

# 定义 SSE 媒体类型，便于前端按事件流消费。
SSE_MEDIA_TYPE = "text/event-stream"


def format_sse_event(event_name: str, data: dict[str, Any]) -> str:
    """将数据格式化为 SSE 文本。"""
    # 将事件体序列化为 JSON，避免中文被转义。
    serialized_data = json.dumps(data, ensure_ascii=False)
    return f"event: {event_name}\ndata: {serialized_data}\n\n"


def create_sse_response(event_stream: AsyncGenerator[str, None]) -> StreamingResponse:
    """构造统一的 SSE 流式响应对象。"""
    # 定义基础响应头，关闭代理缓冲并明确禁用缓存。
    response_headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    # 返回标准 SSE 响应对象，供路由层直接复用。
    return StreamingResponse(event_stream, media_type=SSE_MEDIA_TYPE, headers=response_headers)
