"""知识库数据结构。"""

from pydantic import BaseModel, Field


class KnowledgeBaseItem(BaseModel):
    """定义知识库列表项结构。"""

    # 定义知识库主键。
    id: int = Field(description="知识库编号")
    # 定义知识库名称。
    name: str = Field(description="知识库名称")
    # 定义知识库编码。
    code: str = Field(description="知识库编码")
    # 定义描述信息。
    description: str = Field(description="知识库描述")
    # 定义知识库状态。
    status: str = Field(description="知识库状态")
    # 定义默认生成 Provider。
    default_chat_provider: str = Field(description="默认生成模型 Provider")
    # 定义默认生成模型。
    default_chat_model: str = Field(description="默认生成模型")
    # 定义默认向量 Provider。
    default_embed_provider: str = Field(description="默认向量模型 Provider")
    # 定义默认向量模型。
    default_embed_model: str = Field(description="默认向量模型")
    # 定义当前索引状态。
    active_index_version: int = Field(description="生效中的索引版本")
    # 定义文档数量。
    document_count: int = Field(description="文档数量")
    # 定义最近索引状态。
    latest_index_status: str = Field(description="最近索引状态")
    # 定义最近更新时间。
    updated_at: str = Field(description="最近更新时间")


class KnowledgeBaseListResponse(BaseModel):
    """定义知识库列表响应结构。"""

    # 定义知识库列表数据。
    items: list[KnowledgeBaseItem] = Field(description="知识库列表")


class KnowledgeBaseUpsertRequest(BaseModel):
    """定义知识库创建与更新结构。"""

    # 定义知识库名称。
    name: str = Field(min_length=1, max_length=128, description="知识库名称")
    # 定义知识库编码。
    code: str = Field(min_length=1, max_length=64, description="知识库编码")
    # 定义知识库描述。
    description: str = Field(default="", max_length=2000, description="知识库描述")
    # 定义默认生成 Provider。
    default_chat_provider: str = Field(default="ollama", min_length=1, max_length=32, description="默认生成模型 Provider")
    # 定义默认生成模型。
    default_chat_model: str = Field(default="qwen3:8b", min_length=1, max_length=128, description="默认生成模型")
    # 定义默认向量 Provider。
    default_embed_provider: str = Field(default="ollama", min_length=1, max_length=32, description="默认向量模型 Provider")
    # 定义默认向量模型。
    default_embed_model: str = Field(
        default="qwen3-embedding:4b",
        min_length=1,
        max_length=128,
        description="默认向量模型",
    )
