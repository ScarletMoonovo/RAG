"""文档导入服务。"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppException
from app.models import Document

# 定义当前阶段支持的文本类 MIME 类型。
SUPPORTED_TEXT_MIME_TYPES = {
    "text/plain",
    "text/markdown",
    "text/x-markdown",
    "application/json",
    "application/xml",
    "text/csv",
}

# 定义当前阶段允许的文本类扩展名。
SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".json", ".xml", ".csv"}


async def ingest_uploaded_document(
    session: Session,
    *,
    knowledge_base_id: int,
    upload_file: UploadFile,
) -> Document:
    """接收上传文件并写入文档主表。"""
    # 读取上传文件的原始字节内容。
    file_bytes = await upload_file.read()
    if not file_bytes:
        raise AppException(
            "上传文件内容为空",
            code="empty_upload_file",
            status_code=400,
        )

    # 解析文件后缀与 MIME 类型，校验当前阶段支持范围。
    file_suffix = Path(upload_file.filename or "").suffix.lower()
    mime_type = upload_file.content_type or "application/octet-stream"
    if not _is_supported_text_file(file_suffix=file_suffix, mime_type=mime_type):
        raise AppException(
            "当前阶段仅支持上传文本类文档",
            code="unsupported_document_type",
            status_code=400,
            data={"file_name": upload_file.filename, "mime_type": mime_type},
        )

    # 准备知识库级目录并生成唯一存储文件名。
    storage_directory = settings.document_upload_path / f"knowledge_base_{knowledge_base_id}"
    storage_directory.mkdir(parents=True, exist_ok=True)
    safe_stem = _sanitize_file_stem(upload_file.filename or "document")
    storage_filename = f"{safe_stem}_{uuid4().hex}{file_suffix or '.txt'}"
    storage_path = storage_directory / storage_filename

    # 将上传文件写入本地存储目录，便于后续索引重建重复读取。
    storage_path.write_bytes(file_bytes)

    # 计算文件哈希和大小，为去重和追踪提供基础信息。
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    file_size = len(file_bytes)

    # 创建文档主记录，初始状态标记为已解析待索引。
    document = Document(
        knowledge_base_id=knowledge_base_id,
        title=Path(upload_file.filename or storage_filename).stem,
        source_type="file",
        source_uri=str(storage_path),
        mime_type=mime_type,
        file_hash=file_hash,
        file_size=file_size,
        language="zh",
        parse_status="completed",
        latest_version_no=1,
        metadata_json={"original_file_name": upload_file.filename or storage_filename},
    )
    session.add(document)
    session.flush()
    return document


def read_document_text(document: Document) -> str:
    """读取文档文本内容。"""
    # 校验文档来源路径是否存在。
    if not document.source_uri:
        raise AppException(
            "文档缺少来源路径，无法读取内容",
            code="document_source_missing",
            status_code=400,
            data={"document_id": document.id},
        )
    document_path = Path(document.source_uri)
    if not document_path.exists():
        raise AppException(
            "文档源文件不存在",
            code="document_source_not_found",
            status_code=404,
            data={"document_id": document.id, "source_uri": document.source_uri},
        )

    # 读取文件原始字节并按 UTF-8 解码。
    file_bytes = document_path.read_bytes()
    try:
        raw_text = file_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AppException(
            "文档编码不是 UTF-8，当前阶段暂不支持解析",
            code="document_decode_error",
            status_code=400,
            data={"document_id": document.id, "source_uri": document.source_uri},
        ) from exc
    cleaned_text = clean_document_text(raw_text)
    if not cleaned_text:
        raise AppException(
            "文档内容清洗后为空，无法建立索引",
            code="empty_document_content",
            status_code=400,
            data={"document_id": document.id},
        )
    return cleaned_text


def clean_document_text(raw_text: str) -> str:
    """清洗文档文本内容。"""
    # 统一不同系统的换行符，便于后续切分稳定。
    normalized_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # 去除每行首尾多余空白字符，保持文本紧凑。
    stripped_lines = [line.strip() for line in normalized_text.split("\n")]
    # 合并连续空行，减少无效切片。
    compact_text = "\n".join(stripped_lines)
    compact_text = re.sub(r"\n{3,}", "\n\n", compact_text)
    return compact_text.strip()


def _is_supported_text_file(*, file_suffix: str, mime_type: str) -> bool:
    """判断当前文件是否属于受支持的文本类文件。"""
    # 后缀命中或 MIME 类型命中任一条件即可视为支持。
    return file_suffix in SUPPORTED_TEXT_SUFFIXES or mime_type in SUPPORTED_TEXT_MIME_TYPES


def _sanitize_file_stem(file_name: str) -> str:
    """将文件名主体清洗为安全字符串。"""
    # 取文件名主体并替换不安全字符，避免本地路径问题。
    safe_stem = Path(file_name).stem or "document"
    safe_stem = re.sub(r"[^0-9A-Za-z_\u4e00-\u9fa5-]+", "_", safe_stem)
    return safe_stem.strip("_") or "document"
