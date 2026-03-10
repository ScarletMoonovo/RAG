"""文档数据结构。"""

from pydantic import BaseModel, Field


class DocumentItem(BaseModel):
    """定义文档列表项结构。"""

    # 定义文档主键。
    id: int = Field(description="文档编号")
    # 定义所属知识库编号。
    knowledge_base_id: int = Field(description="知识库编号")
    # 定义文档标题。
    title: str = Field(description="文档标题")
    # 定义解析状态。
    parse_status: str = Field(description="解析状态")
    # 定义索引状态。
    index_status: str = Field(description="索引状态")
    # 定义文档切片数量。
    chunk_count: int = Field(description="切片数量")
    # 定义最近更新时间。
    updated_at: str = Field(description="更新时间")
    # 定义文档来源类型。
    source_type: str = Field(description="来源类型")
    # 定义文档来源地址。
    source_uri: str | None = Field(default=None, description="来源地址")
    # 定义当前索引版本。
    active_index_version: int | None = Field(default=None, description="当前索引版本")


class DocumentListResponse(BaseModel):
    """定义文档列表响应结构。"""

    # 定义文档列表数据。
    items: list[DocumentItem] = Field(description="文档列表")


class IndexTaskItem(BaseModel):
    """定义索引任务结构。"""

    # 定义索引任务主键。
    id: int = Field(description="索引任务主键")
    # 定义索引任务状态。
    status: str = Field(description="索引任务状态")
    # 定义索引版本。
    index_version: int = Field(description="索引版本")
    # 定义向量 Provider。
    embedding_provider: str = Field(description="向量 Provider")
    # 定义向量模型名称。
    embedding_model: str = Field(description="向量模型名称")
    # 定义切片数量。
    chunk_count: int = Field(description="切片数量")
    # 定义错误信息。
    error_message: str | None = Field(default=None, description="错误信息")


class DocumentUploadResponse(BaseModel):
    """定义文档上传响应结构。"""

    # 定义上传后的文档信息。
    document: DocumentItem = Field(description="文档信息")
    # 定义本次触发的索引任务。
    index_task: IndexTaskItem = Field(description="索引任务")
