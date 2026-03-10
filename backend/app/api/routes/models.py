"""模型运行时路由。"""

from fastapi import APIRouter, Query

from app.core.responses import ApiResponse, success_response
from app.schemas.model_provider import ModelRuntimePayload
from app.services.model_provider_service import build_model_runtime_payload

# 定义模型运行时路由对象。
router = APIRouter()


@router.get("/runtime", response_model=ApiResponse[ModelRuntimePayload])
def get_model_runtime(
    chat_provider_name: str | None = Query(default=None, alias="chat_provider_name"),
    chat_model_name: str | None = Query(default=None, alias="chat_model_name"),
    embedding_provider_name: str | None = Query(default=None, alias="embedding_provider_name"),
    embedding_model_name: str | None = Query(default=None, alias="embedding_model_name"),
    current_embedding_provider_name: str | None = Query(default=None, alias="current_embedding_provider_name"),
    current_embedding_model_name: str | None = Query(default=None, alias="current_embedding_model_name"),
) -> ApiResponse[ModelRuntimePayload]:
    """返回当前模型运行时配置。"""
    # 根据请求参数解析当前模型运行时和重建索引提示。
    runtime_payload = build_model_runtime_payload(
        chat_provider_name=chat_provider_name,
        chat_model_name=chat_model_name,
        embedding_provider_name=embedding_provider_name,
        embedding_model_name=embedding_model_name,
        current_embedding_provider_name=current_embedding_provider_name,
        current_embedding_model_name=current_embedding_model_name,
    )
    return success_response(data=runtime_payload)
