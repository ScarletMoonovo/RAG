"""文档导入与索引辅助逻辑测试。"""

from pathlib import Path

from app.models import Document
from app.services.indexing_service import _resolve_embedding_dimension, _split_documents_into_chunks
from app.services.ingestion_service import clean_document_text


def test_clean_document_text() -> None:
    """验证文档文本清洗逻辑。"""
    # 构造包含多种换行和空白字符的原始文本。
    raw_text = " 第一行 \r\n\r\n\r\n 第二行 \n   \n第三行  "
    # 执行文本清洗。
    cleaned_text = clean_document_text(raw_text)
    # 断言清洗后的文本格式符合预期。
    assert cleaned_text == "第一行\n\n第二行\n\n第三行"


def test_split_documents_into_chunks(tmp_path: Path) -> None:
    """验证文档切片逻辑会产出有序切片。"""
    # 在临时目录创建文本文件，模拟已上传文档。
    document_path = tmp_path / "sample.txt"
    document_path.write_text("这是第一段。\n\n这是第二段。" * 80, encoding="utf-8")
    # 构造文档模型对象，供切片逻辑读取内容。
    document = Document(
        id=1,
        knowledge_base_id=1,
        title="示例文档",
        source_type="file",
        source_uri=str(document_path),
        mime_type="text/plain",
        file_hash="hash",
        file_size=document_path.stat().st_size,
        language="zh",
        parse_status="completed",
        latest_version_no=1,
        metadata_json={},
    )

    # 执行切片逻辑。
    chunk_records = _split_documents_into_chunks(
        documents=[document],
        knowledge_base_id=1,
        index_version=3,
    )

    # 断言切片数量大于 1，且切片顺序从 1 递增。
    assert len(chunk_records) > 1
    assert chunk_records[0].chunk_no == 1
    assert chunk_records[-1].index_version == 3
    assert chunk_records[0].content


def test_resolve_embedding_dimension() -> None:
    """验证向量维度解析逻辑。"""
    # 构造等维度向量列表。
    embeddings = [[0.1, 0.2, 0.3], [0.3, 0.2, 0.1]]
    # 断言维度计算结果正确。
    assert _resolve_embedding_dimension(embeddings) == 3
