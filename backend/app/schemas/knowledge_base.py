"""知识库数据结构。"""

from pydantic import BaseModel, Field


class KnowledgeBaseItem(BaseModel):
    """定义知识库列表项结构。"""

    # 定义知识库主键。
    id: int = Field(description="知识库编号")
    # 定义知识库名称。
    name: str = Field(description="知识库名称")
    # 定义描述信息。
    description: str = Field(description="知识库描述")
    # 定义默认生成 Provider。
    default_chat_provider: str = Field(description="默认生成模型 Provider")
    # 定义默认生成模型。
    default_chat_model: str = Field(description="默认生成模型")
    # 定义当前索引状态。
    active_index_version: int = Field(description="生效中的索引版本")


class KnowledgeBaseListResponse(BaseModel):
    """定义知识库列表响应结构。"""

    # 定义知识库列表数据。
    items: list[KnowledgeBaseItem] = Field(description="知识库列表")
