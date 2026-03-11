"""问答链路追踪服务。"""

from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import AnswerSource, ChatMessage, ChatSession, RetrievalRecord
from app.schemas.chat import AnswerSourceItem

# 定义模块日志对象，用于记录追踪写入失败信息。
logger = logging.getLogger(__name__)

# 定义默认 Prompt 版本，供第一阶段观测统一复用。
DEFAULT_PROMPT_VERSION = "rag_prompt_v1"


class ChatTraceRecorder:
    """负责将问答链路观测数据写入数据库。"""

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal):
        """初始化追踪记录器。"""
        # 保存数据库会话工厂，便于测试时替换。
        self._session_factory = session_factory
        # 创建数据库会话，供当前问答链路复用。
        self._session = session_factory()
        # 缓存当前会话记录，便于复用主键。
        self._chat_session: ChatSession | None = None
        # 缓存当前用户消息记录。
        self._user_message: ChatMessage | None = None
        # 缓存当前回答消息记录。
        self._assistant_message: ChatMessage | None = None
        # 缓存当前检索记录。
        self._retrieval_record: RetrievalRecord | None = None

    def ensure_chat_session(self, *, knowledge_base_id: int, question: str) -> ChatSession | None:
        """确保当前链路存在可写入的会话记录。"""
        # 已存在会话记录时直接复用，避免重复插入。
        if self._chat_session is not None:
            return self._chat_session

        # 根据问题内容生成会话标题，便于后续排查。
        session_title = build_chat_session_title(question=question)
        chat_session = ChatSession(
            knowledge_base_id=knowledge_base_id,
            title=session_title,
            status="active",
            metadata_json={"source": "phase1_observability"},
        )
        if not self._safe_persist(chat_session):
            return None
        self._chat_session = chat_session
        return chat_session

    def record_user_message(
        self,
        *,
        knowledge_base_id: int,
        question: str,
        top_k: int,
        requested_provider: str,
        requested_model_name: str | None,
    ) -> ChatMessage | None:
        """记录用户问题消息。"""
        # 确保当前链路存在会话记录。
        chat_session = self.ensure_chat_session(knowledge_base_id=knowledge_base_id, question=question)
        if chat_session is None:
            return None

        # 写入用户问题消息，保留请求参数快照。
        user_message = ChatMessage(
            chat_session_id=chat_session.id,
            knowledge_base_id=knowledge_base_id,
            role="user",
            content=question,
            answer_status="submitted",
            metadata_json={
                "top_k": top_k,
                "requested_provider": requested_provider,
                "requested_model_name": requested_model_name,
            },
        )
        if not self._safe_persist(user_message):
            return None
        self._user_message = user_message
        return user_message

    def record_retrieval(
        self,
        *,
        knowledge_base_id: int,
        retrieval_trace: dict,
    ) -> RetrievalRecord | None:
        """记录检索链路数据。"""
        # 无用户消息时无法建立外键，直接跳过。
        if self._user_message is None:
            return None

        # 写入检索记录，并保存命中切片快照。
        retrieval_record = RetrievalRecord(
            chat_message_id=self._user_message.id,
            knowledge_base_id=knowledge_base_id,
            retrieval_query=str(retrieval_trace.get("retrieval_query") or ""),
            retrieval_mode=str(retrieval_trace.get("retrieval_mode") or "similarity"),
            top_k=int(retrieval_trace.get("top_k") or 4),
            provider=retrieval_trace.get("provider"),
            model_name=retrieval_trace.get("model_name"),
            retrieved_chunk_count=int(retrieval_trace.get("retrieved_chunk_count") or 0),
            latency_ms=int(retrieval_trace.get("latency_ms") or 0),
            error_message=retrieval_trace.get("error_message"),
            metadata_json={
                "retrieved_chunks": retrieval_trace.get("retrieved_chunks", []),
                "active_index_version": retrieval_trace.get("active_index_version"),
                "index_task_id": retrieval_trace.get("index_task_id"),
            },
        )
        if not self._safe_persist(retrieval_record):
            return None
        self._retrieval_record = retrieval_record
        return retrieval_record

    def record_assistant_message(
        self,
        *,
        knowledge_base_id: int,
        answer_text: str,
        provider: str | None,
        model_name: str | None,
        answer_status: str,
        latency_ms: int,
        error_message: str | None = None,
        retrieved_count: int = 0,
    ) -> ChatMessage | None:
        """记录回答消息。"""
        # 无会话记录时无法建立外键，直接跳过。
        if self._chat_session is None:
            return None

        # 写入助手回答消息，保存当前阶段的最小观测字段。
        assistant_message = ChatMessage(
            chat_session_id=self._chat_session.id,
            knowledge_base_id=knowledge_base_id,
            role="assistant",
            content=answer_text,
            provider=provider,
            model_name=model_name,
            prompt_version=DEFAULT_PROMPT_VERSION,
            answer_status=answer_status,
            latency_ms=latency_ms,
            error_message=error_message,
            metadata_json={
                "retrieved_count": retrieved_count,
                "retrieval_record_id": self._retrieval_record.id if self._retrieval_record is not None else None,
            },
        )
        if not self._safe_persist(assistant_message):
            return None
        self._assistant_message = assistant_message
        return assistant_message

    def record_answer_sources(
        self,
        *,
        source_items: list[AnswerSourceItem],
        retrieved_chunks: list[dict],
    ) -> None:
        """记录回答引用来源。"""
        # 无回答消息时无需继续写入来源记录。
        if self._assistant_message is None:
            return

        # 将引用来源逐条落表，保持前端展示顺序稳定。
        for source_order, source_item in enumerate(source_items, start=1):
            matched_chunk = next(
                (
                    retrieved_chunk
                    for retrieved_chunk in retrieved_chunks
                    if str(retrieved_chunk.get("document_title")) == source_item.document_title
                    and int(retrieved_chunk.get("page_no") or 0) == source_item.page_no
                    and str(retrieved_chunk.get("snippet") or "")[:50] in source_item.snippet
                ),
                None,
            )
            answer_source = AnswerSource(
                chat_message_id=self._assistant_message.id,
                retrieval_record_id=self._retrieval_record.id if self._retrieval_record is not None else None,
                document_id=matched_chunk.get("document_id") if matched_chunk is not None else None,
                document_chunk_id=matched_chunk.get("document_chunk_id") if matched_chunk is not None else None,
                source_order=source_order,
                source_label=f"{source_item.document_title} · 第 {source_item.page_no} 页",
                snippet=source_item.snippet,
                score=float(matched_chunk.get("score") or 0.0) if matched_chunk is not None else None,
                metadata_json={
                    "document_title": source_item.document_title,
                    "page_no": source_item.page_no,
                },
            )
            self._safe_persist(answer_source)

    def close(self) -> None:
        """关闭追踪记录器。"""
        # 关闭数据库会话，避免连接泄漏。
        self._session.close()

    def _safe_persist(self, model_instance) -> bool:
        """安全写入单条记录。"""
        try:
            # 将记录加入当前会话并提交，确保可立即获得主键。
            self._session.add(model_instance)
            self._session.commit()
            self._session.refresh(model_instance)
            return True
        except Exception as exc:  # noqa: BLE001
            # 写入失败时回滚事务，并记录警告日志，不阻塞主链路。
            self._session.rollback()
            logger.warning("问答链路追踪写入失败: %s", exc)
            return False


def build_chat_session_title(*, question: str, max_length: int = 32) -> str:
    """根据问题内容生成会话标题。"""
    # 先去除首尾空白，避免标题出现无意义空格。
    normalized_question = question.strip()
    if not normalized_question:
        return "未命名问答会话"
    # 长问题截断后追加省略号，保证标题可读。
    if len(normalized_question) > max_length:
        return f"{normalized_question[:max_length].rstrip()}..."
    return normalized_question
