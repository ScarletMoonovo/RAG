"""Ollama Provider 演示实现。"""

from app.services.model_providers.base import ChatModelProvider, EmbeddingProvider


class OllamaChatProvider(ChatModelProvider):
    """定义 Ollama 生成模型 Provider。"""

    async def stream_text(self, prompt: str, model_name: str) -> str:
        """返回用于演示的 Ollama 生成结果。"""
        # 根据提示词构造演示回答，后续会替换为真实模型调用。
        response_text = f"【Ollama:{model_name}】已根据提示词生成演示回答：{prompt[:80]}"
        return response_text


class OllamaEmbeddingProvider(EmbeddingProvider):
    """定义 Ollama Embedding Provider。"""

    async def embed_documents(self, texts: list[str], model_name: str) -> list[list[float]]:
        """返回用于演示的向量结果。"""
        # 生成固定长度的演示向量，便于后续替换为真实调用逻辑。
        embeddings = [[0.0, 0.1, 0.2] for _ in texts]
        return embeddings
