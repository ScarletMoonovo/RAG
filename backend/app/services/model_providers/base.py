"""模型 Provider 抽象定义。"""

from abc import ABC, abstractmethod


class ChatModelProvider(ABC):
    """定义生成模型 Provider 的统一接口。"""

    @abstractmethod
    async def stream_text(self, prompt: str, model_name: str) -> str:
        """按统一接口返回生成结果。"""


class EmbeddingProvider(ABC):
    """定义 Embedding Provider 的统一接口。"""

    @abstractmethod
    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """按统一接口返回文本向量。"""
