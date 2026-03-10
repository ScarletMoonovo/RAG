"""云 API Provider 实现。"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import AppException
from app.services.model_providers.base import ChatModelProvider, EmbeddingProvider, ProviderConfigurationStatus


class CloudChatProvider(ChatModelProvider):
    """定义云 API 生成模型 Provider。"""

    @property
    def provider_name(self) -> str:
        """返回当前 Provider 名称。"""
        return "cloud"

    def get_default_model_name(self) -> str | None:
        """返回默认生成模型名称。"""
        # 直接读取云端默认生成模型配置。
        return settings.cloud_chat_model or None

    def get_configuration_status(self) -> ProviderConfigurationStatus:
        """返回当前 Provider 的配置状态。"""
        # 逐项校验云端基础配置是否完整。
        missing_fields = []
        if not settings.cloud_api_base_url.strip():
            missing_fields.append("CLOUD_API_BASE_URL")
        if not settings.cloud_api_key.strip():
            missing_fields.append("CLOUD_API_KEY")
        # 组合配置状态说明，便于前端或日志展示。
        configured = not missing_fields
        if configured:
            message = "云 API Provider 已配置"
        else:
            message = f"缺少配置项: {', '.join(missing_fields)}"
        return ProviderConfigurationStatus(
            provider_name=self.provider_name,
            capability="chat",
            configured=configured,
            default_model_name=self.get_default_model_name(),
            message=message,
        )

    async def generate_text(self, prompt: str, model_name: str) -> str:
        """调用云端 OpenAI 兼容接口生成文本。"""
        # 校验当前 Provider 配置，避免空配置直接发请求。
        self._ensure_provider_configured()
        # 构造 OpenAI 兼容消息体。
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }
        # 调用云端 Chat Completions 接口。
        response_payload = await _post_cloud_json(path="/chat/completions", payload=payload)
        # 解析生成结果内容。
        choices = response_payload.get("choices", [])
        if not choices:
            raise AppException(
                "云 API 未返回有效回答内容",
                code="cloud_empty_response",
                status_code=502,
                data={"model_name": model_name},
            )
        message_payload = choices[0].get("message", {})
        generated_text = str(message_payload.get("content", "")).strip()
        if not generated_text:
            raise AppException(
                "云 API 未返回有效回答内容",
                code="cloud_empty_response",
                status_code=502,
                data={"model_name": model_name},
            )
        return generated_text

    def _ensure_provider_configured(self) -> None:
        """确保当前 Provider 已完成配置。"""
        # 读取配置状态，未配置时直接抛出业务异常。
        status = self.get_configuration_status()
        if not status.configured:
            raise AppException(
                "云 API Provider 未完成配置",
                code="cloud_provider_not_configured",
                status_code=400,
                data={"message": status.message},
            )


class CloudEmbeddingProvider(EmbeddingProvider):
    """定义云 API Embedding Provider。"""

    @property
    def provider_name(self) -> str:
        """返回当前 Provider 名称。"""
        return "cloud"

    def get_default_model_name(self) -> str | None:
        """返回默认向量模型名称。"""
        # 直接读取云端默认向量模型配置。
        return settings.cloud_embed_model or None

    def get_configuration_status(self) -> ProviderConfigurationStatus:
        """返回当前 Provider 的配置状态。"""
        # 逐项校验云端基础配置是否完整。
        missing_fields = []
        if not settings.cloud_api_base_url.strip():
            missing_fields.append("CLOUD_API_BASE_URL")
        if not settings.cloud_api_key.strip():
            missing_fields.append("CLOUD_API_KEY")
        # 组合配置状态说明，便于前端或日志展示。
        configured = not missing_fields
        if configured:
            message = "云 API Provider 已配置"
        else:
            message = f"缺少配置项: {', '.join(missing_fields)}"
        return ProviderConfigurationStatus(
            provider_name=self.provider_name,
            capability="embedding",
            configured=configured,
            default_model_name=self.get_default_model_name(),
            message=message,
        )

    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """调用云端 OpenAI 兼容接口生成向量。"""
        # 校验当前 Provider 配置，避免空配置直接发请求。
        self._ensure_provider_configured()
        # 构造向量请求体。
        payload = {"model": model_name, "input": texts}
        # 调用云端 Embeddings 接口。
        response_payload = await _post_cloud_json(path="/embeddings", payload=payload)
        # 解析返回的数据数组。
        data_items = response_payload.get("data", [])
        if not isinstance(data_items, list):
            raise AppException(
                "云 API 未返回有效向量数据",
                code="cloud_invalid_embedding_response",
                status_code=502,
                data={"model_name": model_name},
            )
        return [[float(value) for value in data_item["embedding"]] for data_item in data_items]

    async def embed_query(self, text: str, model_name: str) -> list[float]:
        """调用云端生成单条查询向量。"""
        # 复用批量向量接口，统一处理返回结构。
        embeddings = await self.embed_documents(texts=[text], model_name=model_name)
        return embeddings[0]

    def _ensure_provider_configured(self) -> None:
        """确保当前 Provider 已完成配置。"""
        # 读取配置状态，未配置时直接抛出业务异常。
        status = self.get_configuration_status()
        if not status.configured:
            raise AppException(
                "云 API Provider 未完成配置",
                code="cloud_provider_not_configured",
                status_code=400,
                data={"message": status.message},
            )


async def _post_cloud_json(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    """向云端 OpenAI 兼容接口发送 JSON 请求。"""
    # 统一拼接请求地址，支持用户直接配置到 /v1。
    request_url = f"{settings.cloud_api_base_url.rstrip('/')}{path}"
    # 构造请求头，附带 Bearer 鉴权。
    request_headers = {
        "Authorization": f"Bearer {settings.cloud_api_key}",
        "Content-Type": "application/json",
    }
    try:
        # 创建异步客户端并发送请求。
        async with httpx.AsyncClient(timeout=settings.cloud_api_timeout_seconds) as client:
            response = await client.post(request_url, json=payload, headers=request_headers)
        # 对非 2xx 状态码主动抛出异常。
        response.raise_for_status()
        # 解析 JSON 响应体。
        return response.json()
    except httpx.HTTPStatusError as exc:
        # 透传云端返回的状态码和响应文本，便于排查鉴权或模型错误。
        raise AppException(
            "云 API 请求失败",
            code="cloud_http_error",
            status_code=502,
            data={
                "status_code": exc.response.status_code,
                "response_text": exc.response.text,
                "url": request_url,
            },
        ) from exc
    except httpx.HTTPError as exc:
        # 处理网络层异常，如连接失败或超时。
        raise AppException(
            "无法连接到云 API 服务",
            code="cloud_connection_error",
            status_code=502,
            data={"url": request_url, "error": str(exc)},
        ) from exc
