"""云 API Provider 演示实现。"""

from app.services.model_providers.base import ChatModelProvider, EmbeddingProvider


class CloudChatProvider(ChatModelProvider):
    """定义云 API 生成模型 Provider。"""

    async def stream_text(self, prompt: str, model_name: str) -> str:
        """返回用于演示的云 API 生成结果。"""
        # 根据提示词构造云端 Provider 的演示回答。
        response_text = f"【Cloud:{model_name}】已根据提示词生成演示回答：{prompt[:80]}"
        return response_text


class CloudEmbeddingProvider(EmbeddingProvider):
    """定义云 API Embedding Provider。"""

    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """返回用于演示的云端向量结果。"""
        # 生成固定长度的演示向量，后续替换为真实云 API 调用。
        embeddings = [[0.3, 0.2, 0.1] for _ in texts]
        return embeddings
