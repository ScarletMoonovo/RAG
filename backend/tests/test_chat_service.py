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


class _FakeTraceRecorder:
    """模拟链路追踪记录器。"""

    def __init__(self):
        """初始化模拟记录器。"""
        # 记录用户消息写入调用。
        self.user_messages = []
        # 记录检索写入调用。
        self.retrieval_records = []
        # 记录回答消息写入调用。
        self.assistant_messages = []
        # 记录来源写入调用。
        self.answer_source_records = []
        # 标记是否已关闭。
        self.closed = False

    def record_user_message(self, **kwargs):
        """记录用户消息调用参数。"""
        self.user_messages.append(kwargs)
        return object()

    def record_retrieval(self, **kwargs):
        """记录检索调用参数。"""
        self.retrieval_records.append(kwargs)
        return object()

    def record_assistant_message(self, **kwargs):
        """记录回答消息调用参数。"""
        self.assistant_messages.append(kwargs)
        return object()

    def record_answer_sources(self, **kwargs):
        """记录引用来源调用参数。"""
        self.answer_source_records.append(kwargs)

    def close(self):
        """标记记录器已关闭。"""
        self.closed = True


def test_run_rag_query_no_context(monkeypatch) -> None:
    """验证无检索结果时会返回依据不足提示。"""
    # 创建模拟链路追踪记录器，便于断言观测写入。
    fake_trace_recorder = _FakeTraceRecorder()
    # 将 Retriever 的 invoke 方法替换为无结果返回。
    monkeypatch.setattr(
        "app.services.chat_service.KnowledgeBaseChunkRetriever.invoke",
        lambda self, query: [],  # noqa: ARG005
    )
    # 将 Retriever 追踪信息替换为固定结果。
    monkeypatch.setattr(
        "app.services.chat_service.KnowledgeBaseChunkRetriever.get_last_retrieval_trace",
        lambda self: {  # noqa: ARG005
            "retrieval_query": "不存在的问题",
            "retrieved_chunk_count": 0,
            "retrieved_chunks": [],
            "latency_ms": 12,
        },
    )
    # 将链路追踪记录器替换为测试桩对象。
    monkeypatch.setattr(
        "app.services.chat_service.ChatTraceRecorder",
        lambda: fake_trace_recorder,
    )

    payload = ChatRequest(knowledge_base_id=1, question="不存在的问题", provider="ollama")
    response = _run_async(run_rag_query(payload))

    assert response.stage_status == "no_context"
    assert response.retrieved_count == 0
    assert response.sources == []
    assert fake_trace_recorder.assistant_messages[0]["answer_status"] == "no_context"
    assert fake_trace_recorder.closed is True


def test_run_rag_query_completed(monkeypatch) -> None:
    """验证命中上下文时会返回回答和引用来源。"""
    # 创建模拟链路追踪记录器，便于断言观测写入。
    fake_trace_recorder = _FakeTraceRecorder()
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
    # 将 Retriever 追踪信息替换为固定结果。
    monkeypatch.setattr(
        "app.services.chat_service.KnowledgeBaseChunkRetriever.get_last_retrieval_trace",
        lambda self: {  # noqa: ARG005
            "retrieval_query": "请总结流程",
            "retrieved_chunk_count": 1,
            "retrieved_chunks": [
                {
                    "document_id": 1,
                    "document_chunk_id": 2,
                    "document_title": "测试文档",
                    "page_no": 2,
                    "score": 0.98,
                    "snippet": "这里是命中的知识片段。",
                }
            ],
            "latency_ms": 15,
            "provider": "ollama",
            "model_name": "qwen3-embedding:4b",
        },
    )
    # 将 Retrieval Chain 构造器替换为固定返回结果。
    monkeypatch.setattr(
        "app.services.chat_service._build_rag_chain",
        lambda retriever, chat_runtime: _FakeChain(),  # noqa: ARG005
    )
    # 将链路追踪记录器替换为测试桩对象。
    monkeypatch.setattr(
        "app.services.chat_service.ChatTraceRecorder",
        lambda: fake_trace_recorder,
    )

    payload = ChatRequest(knowledge_base_id=1, question="请总结流程", provider="ollama")
    response = _run_async(run_rag_query(payload))

    assert response.stage_status == "completed"
    assert response.retrieved_count == 1
    assert response.sources[0].document_title == "测试文档"
    assert "基于知识库的回答" in response.answer
    assert fake_trace_recorder.retrieval_records[0]["retrieval_trace"]["retrieved_chunk_count"] == 1
    assert fake_trace_recorder.assistant_messages[0]["answer_status"] == "completed"
    assert len(fake_trace_recorder.answer_source_records[0]["source_items"]) == 1


def test_run_rag_query_failed(monkeypatch) -> None:
    """验证链路异常时会记录失败状态。"""
    # 创建模拟链路追踪记录器，便于断言观测写入。
    fake_trace_recorder = _FakeTraceRecorder()
    # 将链路追踪记录器替换为测试桩对象。
    monkeypatch.setattr(
        "app.services.chat_service.ChatTraceRecorder",
        lambda: fake_trace_recorder,
    )

    payload = ChatRequest(knowledge_base_id=1, question="请总结流程", provider="unsupported-provider")

    try:
        _run_async(run_rag_query(payload))
    except Exception:  # noqa: BLE001
        pass

    assert fake_trace_recorder.user_messages[0]["question"] == "请总结流程"
    assert fake_trace_recorder.assistant_messages[0]["answer_status"] == "failed"
    assert fake_trace_recorder.closed is True


def _run_async(awaitable):
    """在同步测试中执行异步任务。"""
    import asyncio

    return asyncio.run(awaitable)
