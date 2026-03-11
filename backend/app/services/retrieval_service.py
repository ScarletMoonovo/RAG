"""知识库检索服务。"""

from __future__ import annotations

import asyncio
from time import perf_counter
from typing import Any

from langchain_core.documents import Document as LangChainDocument
from langchain_core.retrievers import BaseRetriever
from pydantic import ConfigDict, PrivateAttr
from sqlalchemy import select

from app.core.exceptions import AppException
from app.db.session import SessionLocal
from app.models import ChunkEmbedding, Document, DocumentChunk, IndexTask, KnowledgeBase
from app.schemas.chat import AnswerSourceItem
from app.services.model_provider_service import resolve_embedding_runtime
from app.services.model_providers.factory import get_embedding_provider


class KnowledgeBaseChunkRetriever(BaseRetriever):
    """基于现有 PGVector 表结构的知识库检索器。"""

    # 定义目标知识库编号。
    knowledge_base_id: int
    # 定义返回结果数量。
    top_k: int = 4
    # 定义相似度搜索类型。
    search_type: str = "cosine"

    # 允许在 Retriever 中持有复杂对象。
    model_config = ConfigDict(arbitrary_types_allowed=True)
    # 定义查询缓存，避免同一问题在同一次请求中重复检索。
    _query_cache: dict[str, list[LangChainDocument]] = PrivateAttr(default_factory=dict)
    # 定义最近一次检索追踪数据，便于问答服务记录观测信息。
    _last_retrieval_trace: dict[str, Any] = PrivateAttr(default_factory=dict)

    def _get_relevant_documents(self, query: str) -> list[LangChainDocument]:
        """同步检索相关文档。"""
        # 记录检索开始时间，便于计算检索耗时。
        retrieval_started_at = perf_counter()
        # 同一请求中如已检索过相同问题，直接复用缓存结果。
        cached_documents = self._query_cache.get(query)
        if cached_documents is not None:
            self._last_retrieval_trace = {
                "retrieval_query": query,
                "retrieval_mode": self.search_type,
                "top_k": self.top_k,
                "provider": self._last_retrieval_trace.get("provider"),
                "model_name": self._last_retrieval_trace.get("model_name"),
                "retrieved_chunk_count": len(cached_documents),
                "latency_ms": self._last_retrieval_trace.get("latency_ms", 0),
                "error_message": None,
                "retrieved_chunks": build_retrieved_chunk_snapshots(cached_documents),
            }
            return cached_documents

        # 创建数据库会话，查询当前知识库的生效索引和切片数据。
        session = SessionLocal()
        try:
            knowledge_base = session.get(KnowledgeBase, self.knowledge_base_id)
            if knowledge_base is None or knowledge_base.deleted_at is not None:
                raise AppException(
                    "知识库不存在",
                    code="knowledge_base_not_found",
                    status_code=404,
                    data={"knowledge_base_id": self.knowledge_base_id},
                )
            if knowledge_base.active_index_version is None:
                raise AppException(
                    "知识库尚未建立可检索索引",
                    code="knowledge_base_not_indexed",
                    status_code=400,
                    data={"knowledge_base_id": self.knowledge_base_id},
                )

            # 读取当前生效索引任务，确保查询向量使用与索引一致的 Embedding 模型。
            index_task_statement = (
                select(IndexTask)
                .where(
                    IndexTask.knowledge_base_id == self.knowledge_base_id,
                    IndexTask.index_version == knowledge_base.active_index_version,
                )
                .limit(1)
            )
            active_index_task = session.execute(index_task_statement).scalar_one_or_none()
            if active_index_task is None:
                raise AppException(
                    "知识库缺少生效索引任务，无法检索",
                    code="active_index_task_not_found",
                    status_code=500,
                    data={"knowledge_base_id": self.knowledge_base_id},
                )

            # 解析向量运行时，保证查询向量与索引向量来自同一模型。
            embedding_runtime = resolve_embedding_runtime(
                provider_name=active_index_task.embedding_provider,
                model_name=active_index_task.embedding_model,
            )
            embedding_provider = get_embedding_provider(provider_name=embedding_runtime.provider_name)
            query_embedding = asyncio.run(
                embedding_provider.embed_query(
                    text=query,
                    model_name=embedding_runtime.model_name,
                )
            )

            # 根据检索类型构造排序表达式，当前默认采用余弦距离。
            distance_expression = ChunkEmbedding.embedding.cosine_distance(query_embedding)
            if self.search_type == "l2":
                distance_expression = ChunkEmbedding.embedding.l2_distance(query_embedding)

            # 联表查询生效索引版本下的文档切片与相似度。
            retrieval_statement = (
                select(
                    DocumentChunk,
                    Document,
                    distance_expression.label("distance"),
                )
                .join(Document, Document.id == DocumentChunk.document_id)
                .join(ChunkEmbedding, ChunkEmbedding.document_chunk_id == DocumentChunk.id)
                .where(
                    DocumentChunk.knowledge_base_id == self.knowledge_base_id,
                    DocumentChunk.index_version == knowledge_base.active_index_version,
                    ChunkEmbedding.index_task_id == active_index_task.id,
                )
                .order_by(distance_expression.asc())
                .limit(self.top_k)
            )
            rows = session.execute(retrieval_statement).all()

            # 将数据库结果映射为 LangChain Document，供下游 Chain 复用。
            retrieved_documents = [
                LangChainDocument(
                    page_content=chunk.content,
                    metadata={
                        "document_id": document.id,
                        "document_chunk_id": chunk.id,
                        "document_title": document.title,
                        "page_no": chunk.page_no,
                        "score": max(0.0, 1 - float(distance or 0.0)),
                    },
                )
                for chunk, document, distance in rows
            ]
            # 记录最近一次检索的结构化追踪信息，供后续落库。
            self._last_retrieval_trace = {
                "retrieval_query": query,
                "retrieval_mode": self.search_type,
                "top_k": self.top_k,
                "provider": embedding_runtime.provider_name,
                "model_name": embedding_runtime.model_name,
                "retrieved_chunk_count": len(retrieved_documents),
                "latency_ms": int((perf_counter() - retrieval_started_at) * 1000),
                "error_message": None,
                "retrieved_chunks": build_retrieved_chunk_snapshots(retrieved_documents),
                "active_index_version": knowledge_base.active_index_version,
                "index_task_id": active_index_task.id,
            }
            self._query_cache[query] = retrieved_documents
            return retrieved_documents
        except Exception as exc:  # noqa: BLE001
            # 在检索失败时保留追踪信息，便于上层记录失败原因。
            self._last_retrieval_trace = {
                "retrieval_query": query,
                "retrieval_mode": self.search_type,
                "top_k": self.top_k,
                "provider": None,
                "model_name": None,
                "retrieved_chunk_count": 0,
                "latency_ms": int((perf_counter() - retrieval_started_at) * 1000),
                "error_message": str(exc),
                "retrieved_chunks": [],
            }
            raise
        finally:
            # 确保数据库会话及时关闭，避免连接泄漏。
            session.close()

    def get_last_retrieval_trace(self) -> dict[str, Any]:
        """返回最近一次检索追踪信息。"""
        # 返回追踪字典副本，避免调用方误改内部状态。
        return dict(self._last_retrieval_trace)


def build_answer_sources(documents: list[LangChainDocument]) -> list[AnswerSourceItem]:
    """将检索文档转换为前端引用来源结构。"""
    # 将检索结果按顺序映射为来源卡片。
    return [
        AnswerSourceItem(
            document_title=str(document.metadata.get("document_title", "未知文档")),
            page_no=int(document.metadata.get("page_no") or 0),
            snippet=document.page_content[:200],
        )
        for document in documents
    ]


def build_retrieved_chunk_snapshots(documents: list[LangChainDocument]) -> list[dict[str, Any]]:
    """将检索命中结果转换为结构化快照。"""
    # 将命中切片收敛为简要字段，避免元数据过大。
    return [
        {
            "document_id": document.metadata.get("document_id"),
            "document_chunk_id": document.metadata.get("document_chunk_id"),
            "document_title": str(document.metadata.get("document_title", "未知文档")),
            "page_no": int(document.metadata.get("page_no") or 0),
            "score": float(document.metadata.get("score") or 0.0),
            "snippet": document.page_content[:200],
        }
        for document in documents
    ]
