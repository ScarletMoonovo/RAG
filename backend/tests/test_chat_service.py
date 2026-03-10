"""问答服务测试。"""

from langchain_core.documents import Document as LangChainDocument

from app.schemas.chat import ChatRequest
from app.services.chat_service import run_rag_query


class _FakeChain:
    """模拟 Retrieval Chain。"""

    def invoke(self, payload):  # noqa: ANN001
        return {
            "answer": f"基于知识库的回答：{payload['input']}",
            "context": [
                LangChainDocument(
                    page_content="这里是命中的知识片段。",
                    metadata={"document_title": "测试文档", "page_no": 2},
                )
            ],
        }


def test_run_rag_query_no_context(monkeypatch) -> None:
    """验证无检索结果时会返回依据不足提示。"""
    # 将 Retriever 的 invoke 方法替换为无结果返回。
    monkeypatch.setattr(
        "app.services.chat_service.KnowledgeBaseChunkRetriever.invoke",
        lambda self, query: [],  # noqa: ARG005
    )

    payload = ChatRequest(knowledge_base_id=1, question="不存在的问题", provider="ollama")
    response = _run_async(run_rag_query(payload))

    assert response.stage_status == "no_context"
    assert response.retrieved_count == 0
    assert response.sources == []


def test_run_rag_query_completed(monkeypatch) -> None:
    """验证命中上下文时会返回回答和引用来源。"""
    # 将 Retriever 的 invoke 方法替换为固定命中文档。
    monkeypatch.setattr(
        "app.services.chat_service.KnowledgeBaseChunkRetriever.invoke",
        lambda self, query: [  # noqa: ARG005
            LangChainDocument(
                page_content="这里是命中的知识片段。",
                metadata={"document_title": "测试文档", "page_no": 2},
            )
        ],
    )
    # 将 Retrieval Chain 构造器替换为固定返回结果。
    monkeypatch.setattr(
        "app.services.chat_service._build_rag_chain",
        lambda retriever, chat_runtime: _FakeChain(),  # noqa: ARG005
    )

    payload = ChatRequest(knowledge_base_id=1, question="请总结流程", provider="ollama")
    response = _run_async(run_rag_query(payload))

    assert response.stage_status == "completed"
    assert response.retrieved_count == 1
    assert response.sources[0].document_title == "测试文档"
    assert "基于知识库的回答" in response.answer


def _run_async(awaitable):
    """在同步测试中执行异步任务。"""
    import asyncio

    return asyncio.run(awaitable)
