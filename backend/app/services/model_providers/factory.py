"""模型 Provider 工厂。"""

from app.core.config import settings
from app.services.model_providers.base import ChatModelProvider, EmbeddingProvider
from app.services.model_providers.cloud_provider import CloudChatProvider, CloudEmbeddingProvider
from app.services.model_providers.ollama_provider import OllamaChatProvider, OllamaEmbeddingProvider


def get_chat_provider(provider_name: str | None = None) -> ChatModelProvider:
    """根据名称返回生成模型 Provider。"""
    # 解析最终 Provider 名称，默认使用全局配置值。
    resolved_provider_name = provider_name or settings.default_chat_provider
    if resolved_provider_name == "cloud":
        return CloudChatProvider()
    return OllamaChatProvider()


def get_embedding_provider(provider_name: str | None = None) -> EmbeddingProvider:
    """根据名称返回 Embedding Provider。"""
    # 解析最终 Embedding Provider 名称，默认使用全局配置值。
    resolved_provider_name = provider_name or settings.default_embed_provider
    if resolved_provider_name == "cloud":
        return CloudEmbeddingProvider()
    return OllamaEmbeddingProvider()
