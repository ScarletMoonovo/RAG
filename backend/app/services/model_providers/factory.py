"""模型 Provider 工厂。"""

from app.core.config import settings
from app.core.exceptions import AppException
from app.services.model_providers.base import ChatModelProvider, EmbeddingProvider
from app.services.model_providers.cloud_provider import CloudChatProvider, CloudEmbeddingProvider
from app.services.model_providers.ollama_provider import OllamaChatProvider, OllamaEmbeddingProvider


def get_chat_provider(provider_name: str | None = None) -> ChatModelProvider:
    """根据名称返回生成模型 Provider。"""
    # 解析最终 Provider 名称，默认使用全局配置值。
    resolved_provider_name = provider_name or settings.default_chat_provider
    if resolved_provider_name == "cloud":
        return CloudChatProvider()
    if resolved_provider_name == "ollama":
        return OllamaChatProvider()
    raise AppException(
        "不支持的生成模型 Provider",
        code="unsupported_chat_provider",
        status_code=400,
        data={"provider": resolved_provider_name},
    )


def get_embedding_provider(provider_name: str | None = None) -> EmbeddingProvider:
    """根据名称返回 Embedding Provider。"""
    # 解析最终 Embedding Provider 名称，默认使用全局配置值。
    resolved_provider_name = provider_name or settings.default_embed_provider
    if resolved_provider_name == "cloud":
        return CloudEmbeddingProvider()
    if resolved_provider_name == "ollama":
        return OllamaEmbeddingProvider()
    raise AppException(
        "不支持的向量模型 Provider",
        code="unsupported_embedding_provider",
        status_code=400,
        data={"provider": resolved_provider_name},
    )


def list_chat_providers() -> list[ChatModelProvider]:
    """返回全部生成模型 Provider 实例。"""
    # 固定输出当前阶段支持的全部生成模型 Provider。
    return [OllamaChatProvider(), CloudChatProvider()]


def list_embedding_providers() -> list[EmbeddingProvider]:
    """返回全部向量模型 Provider 实例。"""
    # 固定输出当前阶段支持的全部向量模型 Provider。
    return [OllamaEmbeddingProvider(), CloudEmbeddingProvider()]
