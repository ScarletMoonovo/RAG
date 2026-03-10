"""模型 Provider 抽象定义。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True)
class ProviderConfigurationStatus:
    """定义 Provider 配置状态。"""

    # 定义 Provider 名称，便于前端和日志展示。
    provider_name: str
    # 定义能力类型，区分 chat 与 embedding。
    capability: str
    # 定义当前 Provider 是否完成配置。
    configured: bool
    # 定义默认模型名称，便于展示默认运行时。
    default_model_name: str | None
    # 定义配置状态说明，便于排障。
    message: str


class ChatModelProvider(ABC):
    """定义生成模型 Provider 的统一接口。"""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """返回 Provider 名称。"""

    @abstractmethod
    def get_default_model_name(self) -> str | None:
        """返回当前 Provider 的默认模型名称。"""

    @abstractmethod
    def get_configuration_status(self) -> ProviderConfigurationStatus:
        """返回当前 Provider 的配置状态。"""

    @abstractmethod
    async def generate_text(self, prompt: str, model_name: str) -> str:
        """按统一接口返回非流式文本结果。"""


class EmbeddingProvider(ABC):
    """定义 Embedding Provider 的统一接口。"""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """返回 Provider 名称。"""

    @abstractmethod
    def get_default_model_name(self) -> str | None:
        """返回当前 Provider 的默认向量模型名称。"""

    @abstractmethod
    def get_configuration_status(self) -> ProviderConfigurationStatus:
        """返回当前 Provider 的配置状态。"""

    @abstractmethod
    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """按统一接口返回文本向量。"""

    @abstractmethod
    async def embed_query(self, text: str, model_name: str) -> list[float]:
        """按统一接口返回单条查询向量。"""
