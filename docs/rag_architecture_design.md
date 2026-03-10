# RAG 知识库问答系统架构设计文档

## 1. 文档说明

本文档用于描述 RAG 知识库问答系统的整体架构设计，重点回答以下问题：

1. 系统由哪些核心模块组成。
2. 模块之间如何协作。
3. 数据如何流转、存储和被检索。
4. 系统如何满足可扩展性、可维护性和可观测性要求。

本文档是 [rag_project_document.md](/Users/zhaoyucheng/Desktop/Project/RAG/docs/rag_project_document.md) 的工程化落地版本，设计主线继续遵循 LangChain 官方标准 RAG 流程：

1. 索引（Indexing）
2. 检索（Retrieval）
3. 生成（Generation）

## 2. 架构目标

### 2.1 业务目标

1. 为用户提供基于知识库的自然语言问答能力。
2. 为答案提供可追溯的引用来源。
3. 支持文档导入、索引构建、问答、多轮对话和基础评估。

### 2.2 技术目标

1. 支持标准化 RAG 流程，避免首版过度耦合为复杂 Agent 系统。
2. 支持文档规模、模型供应商、向量数据库的平滑替换。
3. 支持从 MVP 向生产环境平滑演进。
4. 支持日志、监控、链路追踪和问题回放。

### 2.3 非功能目标

1. 可扩展：模块松耦合，便于替换 Embedding、向量库和 LLM。
2. 可观测：问答链路可追踪，支持故障定位。
3. 可维护：业务层、编排层、基础设施层职责清晰。
4. 可控：支持权限过滤、限流、缓存和审计。

## 3. 总体架构

### 3.1 逻辑架构图

```mermaid
flowchart TB
    subgraph Client["客户端层"]
        A["Next.js 知识库管理页"]
        B["Next.js 文档管理页"]
        C["Next.js 问答页"]
    end

    subgraph Gateway["接口层"]
        D["FastAPI API 网关"]
    end

    subgraph App["应用服务层"]
        E["知识库管理服务"]
        F["文档导入服务"]
        G["索引编排服务"]
        H["检索服务"]
        I["生成服务"]
        J["会话服务"]
        K["评估与观测服务"]
    end

    subgraph AI["AI 能力层"]
        L["Document Loaders"]
        M["Text Splitters"]
        N["EmbeddingProvider"]
        O["ChatModelProvider"]
        P["Retriever"]
        Q["RAG Chain / LangChain"]
        R["Ollama / Cloud API"]
    end

    subgraph Data["数据存储层"]
        S["PostgreSQL"]
        T["PGVector / Milvus"]
        U["Redis"]
        V["对象存储 / 本地文件"]
        W["日志与监控存储"]
    end

    A --> D
    B --> D
    C --> D
    D --> E
    D --> F
    D --> G
    D --> H
    D --> I
    D --> J
    D --> K

    F --> L
    G --> M
    G --> N
    H --> P
    I --> O
    I --> Q
    N --> R
    O --> R

    E --> S
    F --> V
    G --> T
    H --> T
    I --> S
    J --> S
    J --> U
    K --> W
```

### 3.2 分层说明

1. 客户端层：负责交互展示，包括知识库管理页、文档管理页、问答页、流式消息与阶段状态提示。
2. 接口层：统一提供 HTTP API、鉴权、限流、请求校验和错误封装。
3. 应用服务层：承载业务规则和流程编排，是系统的核心控制层。
4. AI 能力层：封装 LangChain 相关能力，包括加载、切分、检索、生成，以及 `Ollama` 和云 API 双 Provider 适配层。
5. 数据存储层：负责业务数据、向量数据、缓存数据、原始文件和观测数据存储。

## 4. 核心模块设计

### 4.1 知识库管理服务

职责：

1. 创建、更新、删除知识库。
2. 管理知识库基础信息、标签、权限范围和状态。
3. 为文档和会话提供归属上下文。

输入：

1. 知识库元数据
2. 用户权限信息

输出：

1. 知识库记录
2. 可用于检索过滤的 metadata

### 4.2 文档导入服务

职责：

1. 接收上传文件或导入链接。
2. 解析不同格式文档。
3. 提取正文和基础元数据。
4. 将原始文件写入对象存储或文件存储。

关键设计：

1. 导入与解析应异步化，避免阻塞主请求。
2. 导入任务状态应支持 `pending`、`processing`、`completed`、`failed`。
3. 同一文件建议基于 `file_hash` 做去重判断。

### 4.3 索引编排服务

职责：

1. 调用 Loader 读取文档内容。
2. 执行文本清洗和标准化处理。
3. 使用 Text Splitter 切分文档。
4. 调用 Embedding 模型生成向量。
5. 将切片和向量写入向量库。

关键设计：

1. 切片元数据必须与向量记录同步保存。
2. 索引任务应支持重试和幂等。
3. 应记录每次索引的版本号，便于回滚和重建。

### 4.4 检索服务

职责：

1. 接收用户问题。
2. 根据上下文生成检索查询。
3. 使用 Retriever 执行召回。
4. 对检索结果做过滤、排序和格式化。

关键设计：

1. 首版以向量检索为主，降低复杂度。
2. 后续可扩展重排序器、混合检索和查询改写器。
3. 检索服务必须输出原始候选结果，便于调试和评估。

### 4.5 生成服务

职责：

1. 组装 Prompt。
2. 通过 RAG Chain 调用大模型生成答案。
3. 组装结构化响应与来源信息。
4. 统一封装流式输出事件与阶段状态。

关键设计：

1. 生成服务不直接关心向量库细节，只接收检索结果。
2. Prompt 模板应版本化管理。
3. 生成模型允许按请求级或知识库级动态切换 Provider 与模型名称。
4. 生成失败时应输出可定位的错误类型，例如模型超时、上下文超长、供应商错误。

### 4.6 模型适配服务

职责：

1. 抽象 `ChatModelProvider` 与 `EmbeddingProvider` 统一接口。
2. 提供 `Ollama` 与云 API 两类具体实现。
3. 管理默认模型、备用模型和 Provider 级异常处理。

关键设计：

1. 默认聊天模型配置为 `qwen3:8b`，默认 Embedding 模型配置为 `qwen3-embedding:4b`。
2. 生成模型切换不影响现有索引。
3. Embedding 模型切换后必须创建新的 `index_version` 并重建索引。
4. 本地 `Ollama` 不可用时，生成链路可按配置切换到云 API。

### 4.7 会话服务

职责：

1. 管理 `session_id`、消息历史和上下文隔离。
2. 为多轮问答提供历史消息支持。
3. 支持基于历史的检索问题改写。

关键设计：

1. 会话历史存储在 PostgreSQL，热点会话可放 Redis 缓存。
2. 会话上下文注入要有限制，避免历史过长污染答案。
3. 历史应服务于检索，不应无节制拼接进生成 Prompt。

### 4.8 前端交互模块

职责：

1. 提供知识库管理页。
2. 提供独立文档管理页。
3. 提供支持流式问答的聊天页与引用来源展示。

关键设计：

1. 前端技术栈固定为 `Next.js + React`。
2. 问答页必须展示明确阶段状态，例如“正在检索知识库”“正在整理上下文”“正在生成回答”。
3. 流式事件与最终结构化结果字段要保持一致，避免前后端语义割裂。

### 4.9 评估与观测服务

职责：

1. 记录索引任务、问答请求、检索结果、生成结果和耗时。
2. 输出召回效果、回答准确率、引用准确率等指标。
3. 支持线上问题回放与离线评估。

关键设计：

1. 每次问答都应保留可复现的上下文快照。
2. 需要区分“检索问题”与“生成问题”。
3. 评估集应与业务场景强绑定，而不是只依赖通用 benchmark。

## 5. 核心技术架构决策

### 5.1 前端框架

选择：Next.js + React

原因：

1. 适合快速构建管理后台与聊天交互界面。
2. 对流式渲染、页面路由和组件化管理支持成熟。
3. 便于后续扩展服务端渲染、权限页面和静态资源管理。

### 5.2 后端框架

选择：FastAPI

原因：

1. Python 生态与 LangChain 集成自然。
2. 异步支持较好，适合文档导入和流式问答。
3. API 定义清晰，适合前后端联调和后续扩展。

### 5.3 RAG 编排框架

选择：LangChain

原因：

1. 与官方标准 RAG 流程高度对齐。
2. Loader、Splitter、Embedding、Retriever 抽象统一。
3. 支持 `create_retrieval_chain`、`create_stuff_documents_chain`、`create_history_aware_retriever` 等标准组件。

### 5.4 模型接入策略

选择：`Ollama + 云 API` 双 Provider 架构

原因：

1. 本地 `Ollama` 适合离线开发、低成本调试与本地演示。
2. 云 API 适合高质量生成、Provider 故障兜底与后续生产增强。
3. 从第一阶段开始抽象 Provider，有利于避免业务层与模型供应商耦合。

### 5.5 关系型存储

选择：PostgreSQL

原因：

1. 适合存储知识库、文档、会话、审计和评估数据。
2. 便于与 PGVector 协同构建业务与向量一体化架构。
3. 事务能力和运维成熟度较好。

### 5.6 向量存储

推荐：

1. MVP 阶段优先 PGVector
2. 大规模场景再评估 Milvus

原因：

1. PGVector 降低初期系统复杂度。
2. 向量和业务 metadata 可统一管理。
3. 后续若规模增长，可抽象 Repository 层平滑迁移。

## 6. 核心流程设计

### 6.1 文档导入与索引流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant API as API 服务
    participant Ingest as 文档导入服务
    participant File as 文件存储
    participant Index as 索引编排服务
    participant Embed as EmbeddingProvider
    participant Vector as 向量库
    participant DB as PostgreSQL

    User->>API: 上传文档
    API->>Ingest: 创建导入任务
    Ingest->>File: 保存原始文件
    Ingest->>DB: 保存文档记录
    Ingest->>Index: 触发索引任务
    Index->>File: 读取文档
    Index->>Index: 清洗与切分
    Index->>Embed: 生成向量
    Embed-->>Index: 返回 embeddings
    Index->>Vector: 写入向量索引
    Index->>DB: 更新切片和任务状态
    DB-->>API: 返回导入完成状态
```

关键说明：

1. 导入成功不等于索引完成，两者状态需要拆开管理。
2. 索引失败时必须保留错误原因和失败阶段。
3. 重建索引时建议保留旧版本，避免直接覆盖。

### 6.2 问答流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant API as API 服务
    participant Session as 会话服务
    participant Retrieve as 检索服务
    participant Vector as 向量库
    participant Generate as 生成服务
    participant Model as ChatModelProvider
    participant DB as PostgreSQL

    User->>API: 提交问题
    API->>Session: 读取会话历史
    Session-->>API: 返回历史消息
    API-->>User: 推送状态-正在检索知识库
    API->>Retrieve: 执行检索
    Retrieve->>Vector: similarity/MMR search
    Vector-->>Retrieve: 返回候选切片
    Retrieve-->>API: 返回检索结果
    API-->>User: 推送状态-正在整理上下文
    API->>Generate: 组装上下文并生成答案
    API-->>User: 推送状态-正在生成回答
    Generate->>Model: 调用 RAG Chain
    Model-->>Generate: 返回增量 token / 最终结果
    Generate-->>API: 返回 answer + sources + stage events
    API->>DB: 保存消息与链路日志
    API-->>User: 输出答案与引用
```

关键说明：

1. 检索与生成必须分阶段记录，便于定位问题来源。
2. 回答结果必须附带 source metadata。
3. 流式接口要同步推送阶段状态和最终引用来源。
4. 当召回为空时，应直接返回依据不足，而不是进入强生成。

### 6.3 多轮对话流程

```mermaid
flowchart LR
    A["用户新问题"] --> B["读取会话历史"]
    B --> C["问题改写<br/>create_history_aware_retriever"]
    C --> D["向量检索"]
    D --> E["上下文组装"]
    E --> F["LLM 生成"]
    F --> G["答案与来源返回"]
    G --> H["写入会话历史"]
```

关键说明：

1. 历史消息主要用于补全代词、省略和上下文承接。
2. 生成链输入应是“当前问题 + 检索上下文”，而不是把完整历史无差别塞入 Prompt。

## 7. 存储架构设计

### 7.1 PostgreSQL

存储内容：

1. 知识库元数据
2. 文档元数据
3. 文档切片记录
4. 会话和消息记录
5. 评估记录
6. 审计日志索引

作用：

1. 作为业务主存储。
2. 为检索和权限控制提供 metadata 基础。

### 7.2 向量库

存储内容：

1. 文档切片向量
2. 检索所需 metadata 副本

作用：

1. 为相似度检索提供基础能力。
2. 为 MMR、TopK、过滤检索提供支撑。

设计要点：

1. 向量记录中的 `chunk_id` 必须能回溯到业务数据库。
2. metadata 必须保留 `knowledge_base_id`、`document_id`、`page`、`tags`、`permission_scope` 等字段。

### 7.3 Redis

存储内容：

1. 热点会话历史缓存
2. 限流计数
3. 短期结果缓存

设计要点：

1. Redis 是加速组件，不应作为唯一真相来源。
2. 缓存 key 设计要带租户和知识库维度。

### 7.4 文件存储

存储内容：

1. 原始上传文件
2. 解析中间产物
3. 评估集样本文件

设计要点：

1. 文件路径和元数据必须可回溯。
2. 需要为原始文件和结构化文本建立关联。

## 8. 接口架构设计

### 8.1 对外接口分类

1. 管理接口：知识库、文档、索引任务管理。
2. 问答接口：同步问答、流式问答、多轮会话问答。
3. 观测接口：任务状态、问答日志、评估结果查询。

### 8.2 接口设计原则

1. 请求体与响应体统一结构化。
2. 问答响应必须包含 `answer`、`sources`、`trace_id`。
3. 索引相关接口必须返回任务状态与失败原因。
4. 流式接口与非流式接口保持字段语义一致。
5. 流式接口应支持状态事件，例如 `retrieving`、`context_ready`、`generating`、`completed`、`failed`。

### 8.3 统一响应结构建议

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "answer": "示例答案",
    "sources": [
      {
        "document_id": "doc_001",
        "document_title": "员工手册",
        "chunk_id": "chunk_010",
        "page": 12,
        "snippet": "示例引用片段"
      }
    ],
    "trace_id": "trace_xxx"
  }
}
```

## 9. 非功能架构设计

### 9.1 性能设计

1. 文档导入与索引采用异步任务。
2. 检索服务优先保证低延迟，生成服务允许更高耗时。
3. 热门问题可做答案缓存，但必须绑定索引版本。
4. Prompt 长度需控制，避免上下文无限膨胀。

### 9.2 可用性设计

1. 模型调用失败要支持重试、降级和错误分类。
2. 向量库异常时，接口应返回可识别的错误信息。
3. 索引任务失败不应影响已上线索引可用性。

### 9.3 安全设计

1. 所有问答请求都应带用户身份。
2. 检索必须执行权限过滤，避免跨知识库数据泄漏。
3. 文件上传要做类型校验、大小限制和病毒扫描预留。
4. 敏感日志中不得直接存储完整原文和完整 Prompt。

### 9.4 可观测性设计

需要采集：

1. 接口耗时
2. 检索耗时
3. 模型耗时
4. 检索命中数
5. Prompt token 数
6. Completion token 数
7. 错误码与异常栈
8. 引用来源数量

建议接入：

1. LangSmith 或等价链路调试平台
2. Prometheus + Grafana
3. 结构化日志系统

## 10. 扩展架构设计

### 10.1 检索增强扩展

后续可按顺序增加：

1. Query Rewrite
2. Reranker
3. Hybrid Search
4. Multi-Query Retrieval
5. Parent-Child Retrieval

设计原则：

1. 每个增强能力都应作为独立策略模块插拔。
2. 不在首版中一次性叠加过多检索优化，避免问题定位困难。

### 10.2 模型扩展

1. Embedding 模型与生成模型分离配置。
2. 模型供应商封装在统一 Adapter 层。
3. 支持按知识库或租户配置不同模型。
4. 生成模型允许动态替换，Embedding 模型切换后必须重建索引。

### 10.3 部署扩展

1. 单体部署适合 MVP。
2. 导入索引任务可逐步拆为独立 Worker。
3. 高并发场景下可将检索服务和生成服务横向扩容。

## 11. 部署架构建议

### 11.1 MVP 部署

```mermaid
flowchart LR
    A["Next.js 前端应用"] --> B["FastAPI 服务"]
    B --> C["PostgreSQL + PGVector"]
    B --> D["Redis"]
    B --> E["对象存储 / 本地文件"]
    B --> F["Ollama"]
    B --> G["Cloud LLM API"]
```

特点：

1. 部署简单，适合快速验证。
2. 业务存储和向量存储统一在 PostgreSQL 中。
3. 默认走 `Ollama`，云 API 作为可选高质量通道或故障兜底通道。
4. 本地开发阶段建议用 Docker Compose 启动 `PostgreSQL + PGVector`，并通过 Alembic 执行数据库迁移，避免仅有架构设计而缺少实际基础设施落地。

### 11.2 生产部署

```mermaid
flowchart TB
    A["前端"] --> B["API Gateway / Nginx"]
    B --> C["应用服务集群"]
    C --> D["异步 Worker 集群"]
    C --> E["Redis"]
    C --> F["PostgreSQL"]
    C --> G["Milvus / PGVector"]
    C --> H["对象存储"]
    C --> I["LLM 服务"]
    C --> J["监控与日志平台"]
    D --> G
    D --> H
    D --> F
```

特点：

1. 在线问答与离线索引解耦。
2. 应用层可横向扩容。
3. 更适合高并发与批量导入场景。

## 12. 风险与架构约束

### 12.1 风险

1. 文档解析质量不足会直接影响索引效果。
2. 切分策略不合适会导致召回偏差。
3. 检索与生成耦合过深会让排障成本过高。
4. 缺乏权限过滤会带来严重数据安全风险。
5. 没有评估闭环时，优化工作容易凭感觉进行。

### 12.2 架构约束

1. 首版必须优先保证链路清晰，而不是功能堆叠。
2. 所有增强能力都应建立在标准 RAG 可用的前提下。
3. 任何新优化都必须可观测、可回滚、可评估。

## 13. 建议的落地顺序

1. 先实现单体架构下的标准 RAG 闭环。
2. 再接入多轮对话和历史感知检索。
3. 再补齐评估、缓存、权限过滤和监控。
4. 最后根据数据规模和并发压力决定是否拆分 Worker 与独立向量库。

## 14. 结论

本架构方案的核心思想是“先建立标准、稳定、可观测的 RAG 主链路，再逐步增强能力”。对当前项目而言，最优路径不是一开始追求复杂，而是先把以下三件事做好：

1. 文档索引链路稳定
2. 检索与生成边界清晰
3. 答案引用和链路日志完整

只要这三点成立，后续无论是增加重排序、混合检索，还是切换模型和向量库，系统都具备良好的演进基础。
