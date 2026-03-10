# RAG 知识库问答系统项目文档

## 1. 项目概述

本项目目标是建设一个面向企业知识库场景的 RAG（Retrieval-Augmented Generation，检索增强生成）问答系统。系统通过导入业务文档、建立向量索引、执行相关内容检索，并将检索结果作为上下文提供给大语言模型，从而输出尽量准确、可追溯、可解释的答案。

本方案参考 LangChain 官方文档中的标准化 RAG 流程进行设计，核心遵循三段式链路：

1. 索引（Indexing）
2. 检索（Retrieval）
3. 生成（Generation）

项目初期聚焦“知识库问答”这一单一主场景，不将目标扩展到通用 Agent、多工具调用、复杂工作流自动化，以控制复杂度并提高首版交付成功率。

## 2. 项目目标与范围

### 2.1 项目目标

1. 支持导入常见知识库文档，例如 PDF、Word、Markdown、HTML、TXT。
2. 支持将文档切分、向量化并写入向量数据库。
3. 支持用户基于自然语言提问，系统返回带来源依据的答案。
4. 支持多轮对话场景下的上下文问答。
5. 支持基础评估能力，包括召回质量、答案质量、引用质量。
6. 支持后续平滑扩展到重排序、查询改写、混合检索、权限过滤等能力。

### 2.2 非目标

1. 首版不追求支持所有文档格式和超复杂版式解析。
2. 首版不将系统设计为通用智能体平台。
3. 首版不引入过多在线学习、自主反思、自主任务规划等复杂机制。
4. 首版不优先处理超大规模分布式数据治理问题。

## 3. 典型使用场景

1. 企业内部制度、流程、产品说明、FAQ 的统一问答。
2. 团队技术文档、接口文档、运维手册问答。
3. 教育培训材料、课程资料、标准规范文件问答。
4. 客服知识库辅助问答。

## 4. 总体架构设计

### 4.1 架构原则

1. 模块解耦：文档解析、索引构建、检索、生成、评估独立分层。
2. 可替换性：Loader、Splitter、Embedding、Vector Store、LLM 均可替换。
3. 可观测性：保留检索结果、Prompt、答案、来源文档、耗时等日志。
4. 可演进性：先实现标准 RAG，再逐步增加高级优化。

### 4.2 系统架构图

```mermaid
flowchart LR
    A["知识源<br/>PDF / Word / Markdown / HTML / TXT"] --> B["文档加载与清洗"]
    B --> C["文本切分"]
    C --> D["向量化 Embeddings"]
    D --> E["向量库 / 索引存储"]

    U["用户问题"] --> Q["查询预处理"]
    Q --> R["Retriever 检索"]
    E --> R
    R --> S["上下文组装"]
    S --> G["LLM 生成答案"]
    G --> O["答案 + 引用来源"]

    H["会话历史"] --> Q
    H --> S
```

## 5. 基于 LangChain 官方流程的标准化设计

LangChain 官方文档将 RAG 分为“索引”和“检索 + 生成”两个大阶段。结合工程实现，本项目进一步细化为以下三条流水线。

### 5.1 索引流水线（Indexing Pipeline）

标准流程：

1. Document Loaders 加载原始文档。
2. Text Splitters 将长文档切分为适合检索的片段。
3. Embeddings 将片段编码为向量。
4. Vector Store 写入向量数据库，形成可检索索引。

推荐组件：

1. Loader：`PyPDFLoader`、`UnstructuredWordDocumentLoader`、`TextLoader`、`WebBaseLoader`
2. Splitter：`RecursiveCharacterTextSplitter`
3. Embedding：OpenAI / BGE / Instructor / E5 等兼容模型
4. Vector Store：Chroma、PGVector、Milvus、FAISS

实施要求：

1. 每个切片必须保留 `source`、`doc_id`、`chunk_id`、`title`、`page`、`tags`、`created_at` 等元数据。
2. 切片大小与重叠要可配置，推荐首版从 `chunk_size=800~1200`、`chunk_overlap=100~200` 起步。
3. 索引任务应支持增量更新、重建、删除和版本管理。
4. 文档清洗阶段要去除无效空白、重复页眉页脚、乱码和明显噪声。

### 5.2 检索流水线（Retrieval Pipeline）

标准流程：

1. 接收用户问题。
2. 执行查询预处理，例如清洗、改写、补全上下文。
3. 通过 `VectorStore.as_retriever()` 生成 Retriever。
4. 根据相似度、MMR 或过滤条件检索候选文档片段。
5. 将检索结果传入生成链。

推荐策略：

1. 基础检索：`search_type="similarity"`
2. 多样性检索：`search_type="mmr"`
3. 条件过滤：按知识库、标签、部门、权限、时间范围做 metadata filter
4. TopK：首版推荐 `k=4~6`

工程建议：

1. 先实现纯向量检索，确保链路稳定。
2. 当召回不稳定时，再增加查询改写和重排序。
3. 当知识库包含结构化字段时，应将 metadata filter 作为一等能力。
4. 当问题命中失败时，必须允许系统返回“知识库中未找到足够依据”，而不是强行生成。

### 5.3 生成流水线（Generation Pipeline）

标准流程：

1. 将用户问题与检索结果一起组装进 Prompt。
2. 通过 LLM 基于上下文生成答案。
3. 返回答案，同时附带来源片段或来源文档。

LangChain 官方推荐的链式组织方式：

1. 使用 `create_stuff_documents_chain` 负责将检索文档拼装进 Prompt。
2. 使用 `create_retrieval_chain` 负责把 Retriever 与文档链组装为完整 RAG 链。

生成阶段要求：

1. Prompt 明确约束模型“只基于检索内容回答”。
2. 若依据不足，模型必须明确说明不知道或未检索到足够证据。
3. 返回结果应包含 `answer`、`sources`、`retrieved_chunks`、`latency` 等结构化字段。
4. 优先输出“结论 + 依据来源 + 必要补充说明”的格式。

### 5.4 对话式 RAG（Conversational RAG）

对于多轮问答，LangChain 官方实践强调将“会话历史理解”与“文档检索”解耦。

推荐方案：

1. 使用 `create_history_aware_retriever` 根据历史对话重写当前问题。
2. 使用 `RunnableWithMessageHistory` 管理会话级消息历史。
3. 在生成阶段只注入必要历史，避免历史噪声污染当前答案。

设计原则：

1. 历史用于帮助检索，不等于把所有历史都塞给模型。
2. 应区分“当前问题”与“补全后的检索问题”。
3. 会话历史需要按 `session_id` 隔离存储。

### 5.5 引用与可追溯性

LangChain 官方文档中提到，RAG 场景可以将原始 source documents 一并保存在链路状态中，以便后续输出引用信息与元数据。

本项目要求：

1. 每个答案默认返回引用来源。
2. 引用最少包含文档名、页码或片段编号、原文片段摘要。
3. 后端保留完整检索上下文，前端只展示必要引用信息。
4. 评估答案时，引用准确率应作为核心指标之一。

## 6. 推荐技术选型

### 6.1 推荐主方案

后端推荐：

1. Python 3.11+
2. FastAPI
3. LangChain
4. LangSmith（可选，用于链路调试与评估）
5. PostgreSQL + PGVector
6. Redis（可选，用于缓存与会话态管理）

前端推荐：

1. Next.js + React
2. 知识库管理页
3. 文档管理页
4. 对话式问答界面
5. 流式回答展示与阶段状态提示
6. 引用来源展开查看能力

模型层推荐：

1. 采用双 Provider 架构，同时支持本地 `Ollama` 与云 API。
2. 第一阶段默认走 `Ollama`，默认生成模型推荐 `qwen3:8b`。
3. 第一阶段默认 Embedding 模型推荐 `qwen3-embedding:4b`。
4. 生成模型允许动态切换。
5. Embedding 模型允许切换，但切换后必须重建索引。
6. 云 API 可作为高质量模式或本地模型故障时的备用通道。

### 6.2 向量数据库对比

#### 方案 A：Chroma

优点：

1. 本地开发成本低。
2. 上手快，适合 MVP。

缺点：

1. 大规模生产能力一般。
2. 多租户与复杂运维能力有限。

适用场景：

1. 原型验证
2. 单机开发

#### 方案 B：PGVector

优点：

1. 与 PostgreSQL 生态兼容好。
2. 结构化数据和向量数据可统一管理。
3. 运维门槛较低，适合业务系统集成。

缺点：

1. 超大规模检索性能不如专业向量数据库。

适用场景：

1. 中小规模生产系统
2. 业务系统快速集成

#### 方案 C：Milvus

优点：

1. 专业向量检索能力更强。
2. 适合大规模数据量和高并发。

缺点：

1. 运维复杂度更高。
2. 初期接入成本更大。

适用场景：

1. 大规模知识库
2. 高并发生产环境

推荐结论：

1. 第一阶段直接使用 PostgreSQL + PGVector 作为主方案。
2. 若目标是企业级长期建设，优先考虑 PGVector。
3. 当文档量和检索压力显著上升后，再评估迁移到 Milvus。

## 7. 项目目录结构建议

```text
RAG/
├── docs/
│   └── rag_project_document.md
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── ingestion/
│   │   │   ├── retrieval/
│   │   │   ├── generation/
│   │   │   └── evaluation/
│   │   ├── repositories/
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
├── data/
│   ├── raw/
│   ├── processed/
│   └── embeddings/
├── scripts/
└── README.md
```

## 8. 核心模块设计

### 8.1 文档导入模块

职责：

1. 接收上传文件或外部链接。
2. 解析文档内容并提取元数据。
3. 执行清洗、切分和入库。

输出：

1. 原始文档记录
2. 文档切片记录
3. 向量索引记录

### 8.2 检索服务模块

职责：

1. 接收用户问题。
2. 生成检索问题。
3. 执行向量检索与过滤。
4. 返回候选片段。

### 8.3 生成服务模块

职责：

1. 构建 Prompt。
2. 调用 LLM 生成答案。
3. 组装引用来源。
4. 输出结构化结果。

### 8.4 会话管理模块

职责：

1. 管理多轮对话上下文。
2. 保存会话历史与问题链路。
3. 支持基于历史的问题改写。

### 8.5 评估与监控模块

职责：

1. 记录问答日志、检索结果、Prompt 和耗时。
2. 统计召回率、命中率、答案满意度、引用准确率。
3. 支持人工抽检与回归测试。

## 9. 核心数据模型建议

### 9.1 knowledge_base

字段建议：

1. `id`
2. `name`
3. `description`
4. `owner`
5. `status`
6. `default_chat_provider`
7. `default_chat_model`
8. `default_embed_provider`
9. `default_embed_model`
10. `active_index_version`
11. `created_at`
12. `updated_at`

### 9.2 document

字段建议：

1. `id`
2. `knowledge_base_id`
3. `title`
4. `source_type`
5. `source_path`
6. `file_hash`
7. `status`
8. `metadata`
9. `created_at`
10. `updated_at`

### 9.3 document_chunk

字段建议：

1. `id`
2. `knowledge_base_id`
3. `document_id`
4. `document_version_id`
5. `chunk_index`
6. `content`
7. `token_count`
8. `page`
9. `metadata`
10. `embedding_id`
11. `created_at`

### 9.4 chat_session

字段建议：

1. `id`
2. `user_id`
3. `knowledge_base_id`
4. `title`
5. `created_at`
6. `updated_at`

### 9.5 chat_message

字段建议：

1. `id`
2. `session_id`
3. `role`
4. `content`
5. `retrieval_query`
6. `model_provider`
7. `model_name`
8. `stream_mode`
9. `stage_status`
10. `answer_payload`
11. `created_at`

## 10. 接口设计建议

### 10.1 知识库管理接口

1. `POST /api/knowledge-bases`
2. `GET /api/knowledge-bases`
3. `GET /api/knowledge-bases/{id}`
4. `PUT /api/knowledge-bases/{id}`
5. `DELETE /api/knowledge-bases/{id}`

### 10.2 文档导入接口

1. `POST /api/documents/upload`
2. `POST /api/documents/import-url`
3. `GET /api/documents`
4. `GET /api/documents/{id}`
5. `POST /api/documents/{id}/reindex`
6. `DELETE /api/documents/{id}`

### 10.3 问答接口

1. `POST /api/chat/query`
2. `POST /api/chat/query-stream`
3. `GET /api/chat/sessions/{id}`
4. `GET /api/chat/sessions/{id}/messages`

### 10.4 评估接口

1. `POST /api/evaluations/run`
2. `GET /api/evaluations/reports/{id}`

## 11. 标准 RAG 链路实现建议

### 11.1 首版推荐链路

```text
文档加载 -> 文本切分 -> 向量化 -> 向量库存储
用户提问 -> Retriever 检索 -> Prompt 组装 -> LLM 生成 -> 返回答案和引用
```

### 11.2 LangChain 组件映射

1. 加载：Document Loader
2. 切分：`RecursiveCharacterTextSplitter`
3. 向量库：`VectorStore`
4. 检索器：`vector_store.as_retriever()`
5. 文档拼装链：`create_stuff_documents_chain`
6. 检索链：`create_retrieval_chain`
7. 对话检索：`create_history_aware_retriever`
8. 会话历史：`RunnableWithMessageHistory`

### 11.3 推荐 Prompt 原则

1. 限制模型仅根据提供上下文作答。
2. 明确要求输出引用来源。
3. 当证据不足时禁止编造答案。
4. 对于制度、规范类问答，优先引用原文表达。

示例 Prompt 结构：

```text
你是企业知识库问答助手。

请严格基于提供的知识库上下文回答问题。
如果上下文中没有足够依据，请明确回答“未在知识库中检索到足够依据”。
回答时请给出简洁结论，并列出对应来源。

问题：
{input}

上下文：
{context}
```

## 12. 质量评估指标

### 12.1 检索侧指标

1. Recall@K
2. Precision@K
3. MRR
4. 命中率
5. 首条命中率

### 12.2 生成侧指标

1. 答案准确率
2. 答案完整性
3. 幻觉率
4. 引用准确率
5. 用户满意度

### 12.3 工程侧指标

1. 平均响应时延
2. P95 响应时延
3. 文档导入耗时
4. 索引构建耗时
5. 错误率

## 13. 安全与权限设计

1. 不同知识库应支持租户隔离。
2. 检索阶段必须支持 metadata 权限过滤。
3. 文档原文与切片内容应记录访问审计日志。
4. 敏感知识库建议做字段级脱敏与专用模型配置。

## 14. 项目里程碑建议

### 14.1 第一阶段：MVP

目标：

1. 完成 `Next.js/React + FastAPI + PostgreSQL/PGVector` 的前后端一体化 MVP。
2. 完成单知识库文档上传、切分、向量化、问答闭环。
3. 支持知识库管理页与独立文档管理页。
4. 支持流式问答展示与阶段状态提示。
5. 支持答案引用来源展示。
6. 支持 `Ollama + 云 API` 双 Provider 模型接入，默认走 `Ollama`。
7. 支持基础日志与错误处理。

### 14.2 第二阶段：增强版

目标：

1. 增加多知识库管理。
2. 增加多轮对话与 history-aware retrieval。
3. 增加 metadata filter。
4. 增加基础评估报表。

### 14.3 第三阶段：生产化

目标：

1. 增加重排序、混合检索、查询改写。
2. 增加权限体系、缓存、监控告警。
3. 增加批量导入、增量索引和灰度发布能力。

## 15. 风险与优化建议

### 15.1 常见风险

1. 文档切分不合理导致召回效果差。
2. 解析质量差导致知识缺失。
3. 检索结果不足时模型产生幻觉。
4. 会话历史过长导致上下文污染。
5. 缺乏评估集导致优化无从验证。

### 15.2 优化建议

1. 先建立小规模标准测试集，再做参数调优。
2. 优先优化数据清洗和切分策略，而不是一开始就频繁更换模型。
3. 对问答结果保留检索上下文，便于定位是“召回问题”还是“生成问题”。
4. 为不同类型文档建立不同切分策略，例如制度类、FAQ 类、接口类。
5. 当标准 RAG 达到瓶颈后，再引入重排序、混合检索和图谱增强。

## 16. 推荐实施路径

### 16.1 第一优先级

1. 初始化前后端项目与基础目录结构。
2. 接入 LangChain 基础组件与双 Provider 模型抽象层。
3. 完成文档上传、切分、向量化、检索、生成闭环。
4. 完成知识库管理页、文档管理页和问答页。
5. 支持流式回答与阶段状态提示。
6. 返回带来源的答案。

### 16.2 第二优先级

1. 增加会话历史。
2. 实现 history-aware retrieval。
3. 增加评估集与自动评估脚本。

### 16.3 第三优先级

1. 加入重排序。
2. 加入权限过滤。
3. 加入可观测平台和线上监控。

## 17. LangChain 官方参考点

以下内容与本方案直接对应：

1. RAG 总体流程：LangChain 官方 RAG 文档
2. Retrieval Pipeline：LangChain 官方 Retrieval 文档
3. Knowledge Base / VectorStore Retriever：`as_retriever` 官方示例
4. 对话式检索：history-aware retrieval 相关能力
5. 源文档保留：返回 source documents 的官方思路

参考链接：

1. https://docs.langchain.com/oss/python/langchain/rag
2. https://docs.langchain.com/oss/python/langchain/retrieval
3. https://docs.langchain.com/oss/python/langchain/knowledge-base

## 18. 结论

本项目应以 LangChain 官方推荐的标准 RAG 实现路径为主线，先完成“索引 -> 检索 -> 生成”的标准闭环，再逐步增强多轮对话、引用可追溯、权限过滤和质量评估能力。

从工程实践看，最关键的成功因素并不是模型本身，而是以下三点：

1. 文档清洗与切分质量
2. 检索策略与元数据设计
3. 可观测、可评估、可迭代的工程闭环

如果后续你要继续推进，我建议下一步直接进入“项目骨架初始化 + MVP 目录生成 + 后端基础接口搭建”，这样这份文档就能立刻转化为可执行工程。
