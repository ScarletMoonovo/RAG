"""问答数据结构。"""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """定义问答请求结构。"""

    # 定义知识库编号。
    knowledge_base_id: int = Field(default=1, description="知识库编号")
    # 定义用户提问内容。
    question: str = Field(description="用户问题")
    # 定义生成模型 Provider。
    provider: str = Field(default="ollama", description="生成模型 Provider")
    # 定义生成模型名称。
    model_name: str | None = Field(default=None, description="生成模型名称")
    # 定义检索返回数量。
    top_k: int = Field(default=4, description="检索返回数量")


class AnswerSourceItem(BaseModel):
    """定义回答引用来源结构。"""

    # 定义来源文档标题。
    document_title: str = Field(description="文档标题")
    # 定义页码信息。
    page_no: int = Field(description="页码")
    # 定义展示片段。
    snippet: str = Field(description="引用片段")


class ChatResponse(BaseModel):
    """定义问答响应结构。"""

    # 定义回答正文。
    answer: str = Field(description="回答内容")
    # 定义当前阶段状态。
    stage_status: str = Field(description="阶段状态")
    # 定义使用的 Provider。
    provider: str = Field(description="模型 Provider")
    # 定义使用的模型名称。
    model_name: str = Field(description="模型名称")
    # 定义命中的切片数量。
    retrieved_count: int = Field(description="命中切片数量")
    # 定义引用来源列表。
    sources: list[AnswerSourceItem] = Field(description="引用来源")
