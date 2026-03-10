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


class DocumentListResponse(BaseModel):
    """定义文档列表响应结构。"""

    # 定义文档列表数据。
    items: list[DocumentItem] = Field(description="文档列表")
