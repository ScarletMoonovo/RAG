"""Ollama Provider 实现。"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import AppException
from app.services.model_providers.base import ChatModelProvider, EmbeddingProvider, ProviderConfigurationStatus


class OllamaChatProvider(ChatModelProvider):
    """定义 Ollama 生成模型 Provider。"""

    @property
    def provider_name(self) -> str:
        """返回当前 Provider 名称。"""
        return "ollama"

    def get_default_model_name(self) -> str | None:
        """返回默认生成模型名称。"""
        # 直接读取全局配置中的 Ollama 默认模型。
        return settings.ollama_chat_model

    def get_configuration_status(self) -> ProviderConfigurationStatus:
        """返回当前 Provider 的配置状态。"""
        # 判断 Ollama 基础地址是否已配置。
        configured = bool(settings.ollama_base_url.strip())
        # 生成当前 Provider 的说明信息。
        message = "Ollama 已配置" if configured else "OLLAMA_BASE_URL 未配置"
        return ProviderConfigurationStatus(
            provider_name=self.provider_name,
            capability="chat",
            configured=configured,
            default_model_name=self.get_default_model_name(),
            message=message,
        )

    async def generate_text(self, prompt: str, model_name: str) -> str:
        """调用 Ollama 生成文本。"""
        # 校验当前 Provider 配置，避免空地址直接发请求。
        self._ensure_provider_configured()
        # 构造请求体，关闭流式和 thinking 模式以返回直接答案。
        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "think": False,
        }
        # 调用 Ollama 生成接口。
        response_payload = await _post_ollama_json(path="/api/generate", payload=payload)
        # 解析生成文本字段。
        generated_text = str(response_payload.get("response", "")).strip()
        if not generated_text:
            raise AppException(
                "Ollama 未返回有效回答内容",
                code="ollama_empty_response",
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
                "Ollama Provider 未完成配置",
                code="ollama_provider_not_configured",
                status_code=400,
                data={"message": status.message},
            )


class OllamaEmbeddingProvider(EmbeddingProvider):
    """定义 Ollama Embedding Provider。"""

    @property
    def provider_name(self) -> str:
        """返回当前 Provider 名称。"""
        return "ollama"

    def get_default_model_name(self) -> str | None:
        """返回默认向量模型名称。"""
        # 直接读取全局配置中的 Ollama 默认向量模型。
        return settings.ollama_embed_model

    def get_configuration_status(self) -> ProviderConfigurationStatus:
        """返回当前 Provider 的配置状态。"""
        # 判断 Ollama 基础地址是否已配置。
        configured = bool(settings.ollama_base_url.strip())
        # 生成当前 Provider 的说明信息。
        message = "Ollama 已配置" if configured else "OLLAMA_BASE_URL 未配置"
        return ProviderConfigurationStatus(
            provider_name=self.provider_name,
            capability="embedding",
            configured=configured,
            default_model_name=self.get_default_model_name(),
            message=message,
        )

    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """调用 Ollama 批量生成向量。"""
        # 校验当前 Provider 配置，避免空地址直接发请求。
        self._ensure_provider_configured()
        # 构造请求体并调用向量接口。
        payload = {"model": model_name, "input": texts}
        response_payload = await _post_ollama_json(path="/api/embed", payload=payload)
        # 解析返回的向量数组。
        embeddings = response_payload.get("embeddings")
        if not isinstance(embeddings, list):
            raise AppException(
                "Ollama 未返回有效向量数据",
                code="ollama_invalid_embedding_response",
                status_code=502,
                data={"model_name": model_name},
            )
        return [[float(value) for value in embedding] for embedding in embeddings]

    async def embed_query(self, text: str, model_name: str) -> list[float]:
        """调用 Ollama 生成单条查询向量。"""
        # 复用批量向量接口，统一处理返回结构。
        embeddings = await self.embed_documents(texts=[text], model_name=model_name)
        return embeddings[0]

    def _ensure_provider_configured(self) -> None:
        """确保当前 Provider 已完成配置。"""
        # 读取配置状态，未配置时直接抛出业务异常。
        status = self.get_configuration_status()
        if not status.configured:
            raise AppException(
                "Ollama Provider 未完成配置",
                code="ollama_provider_not_configured",
                status_code=400,
                data={"message": status.message},
            )


async def _post_ollama_json(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    """向 Ollama 发送 JSON 请求并返回结果。"""
    # 统一拼接请求地址，避免不同调用方重复处理路径。
    request_url = f"{settings.ollama_base_url.rstrip('/')}{path}"
    try:
        # 关闭环境变量代理继承，避免本地 Ollama 请求误走系统代理。
        async with httpx.AsyncClient(
            timeout=settings.ollama_timeout_seconds,
            trust_env=False,
        ) as client:
            response = await client.post(request_url, json=payload)
        # 对非 2xx 状态码主动抛出异常。
        response.raise_for_status()
        # 解析 JSON 响应体。
        return response.json()
    except httpx.HTTPStatusError as exc:
        # 透传 Ollama 返回的状态码和响应文本，便于排查模型或服务异常。
        raise AppException(
            "Ollama 请求失败",
            code="ollama_http_error",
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
            "无法连接到 Ollama 服务",
            code="ollama_connection_error",
            status_code=502,
            data={"url": request_url, "error": str(exc)},
        ) from exc
