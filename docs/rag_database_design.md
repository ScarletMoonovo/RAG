# RAG 知识库问答系统数据库设计文档

## 1. 文档说明

本文档用于定义 RAG 知识库问答系统的数据库设计方案，重点包括：

1. 数据库选型与设计原则。
2. 核心数据实体与表关系。
3. 表结构、字段说明、索引与约束设计。
4. 向量数据与业务数据的映射方式。
5. 分库分表、归档与后续演进建议。

本文档默认采用以下主方案：

1. 关系型数据库：PostgreSQL
2. 向量扩展：PGVector
3. 缓存：Redis
4. 文件存储：对象存储或本地文件系统

## 2. 设计目标

### 2.1 业务目标

1. 支撑知识库、文档、切片、问答会话、引用来源、评估结果等核心数据存储。
2. 支撑标准 RAG 流程下的索引、检索、生成和追踪。
3. 支撑答案引用追溯、问题回放和质量评估。

### 2.2 技术目标

1. 关系清晰，便于后续 ORM 建模和迁移脚本生成。
2. 兼顾业务查询与向量检索的协同效率。
3. 支持后续多租户、权限过滤、索引版本管理和数据归档。

### 2.3 设计原则

1. 主键统一：默认使用 `bigserial` 或 `uuid`，本文档以 `bigserial` 为主。
2. 命名统一：后端字段统一使用下划线命名法。
3. 元数据外置：稳定字段显式建列，扩展字段放 `jsonb`。
4. 状态可追踪：导入、索引、评估等任务均保留状态机字段。
5. 逻辑删除优先：核心业务对象优先使用 `deleted_at` 做软删除。
6. 可回溯：所有切片、向量、回答都必须能反查到原始文档。

## 3. 数据库总体划分

数据库分为四类数据域：

1. 业务主数据：知识库、文档、用户会话、消息。
2. 索引数据：文档切片、向量索引、索引任务。
3. 问答追踪数据：问答日志、引用来源、检索快照。
4. 评估与运维数据：评估数据集、评估执行结果、审计日志。

## 4. 实体关系设计

### 4.1 核心 ER 图

```mermaid
erDiagram
    knowledge_base ||--o{ document : contains
    document ||--o{ document_chunk : splits
    document ||--o{ ingestion_task : imports
    document ||--o{ index_task : indexes
    index_task ||--o{ chunk_embedding : creates
    document_chunk ||--o{ chunk_embedding : maps

    knowledge_base ||--o{ chat_session : owns
    chat_session ||--o{ chat_message : contains
    chat_message ||--o{ retrieval_record : triggers
    retrieval_record ||--o{ retrieval_hit : returns
    chat_message ||--o{ answer_source : cites

    evaluation_dataset ||--o{ evaluation_case : contains
    evaluation_run ||--o{ evaluation_result : outputs
    evaluation_case ||--o{ evaluation_result : verifies
```

### 4.2 核心关系说明

1. 一个知识库下可以有多篇文档。
2. 一篇文档会被切分为多个切片。
3. 一个切片通常对应一条向量记录。
4. 一次用户提问会形成一条用户消息，并关联一次检索记录。
5. 一条回答消息可关联多条引用来源。
6. 评估运行和具体样例结果分离存储，便于重复执行与横向对比。

## 5. 表设计总览

建议核心表如下：

1. `knowledge_base`
2. `knowledge_base_member`
3. `document`
4. `document_version`
5. `document_chunk`
6. `ingestion_task`
7. `index_task`
8. `chunk_embedding`
9. `chat_session`
10. `chat_message`
11. `retrieval_record`
12. `retrieval_hit`
13. `answer_source`
14. `evaluation_dataset`
15. `evaluation_case`
16. `evaluation_run`
17. `evaluation_result`
18. `audit_log`

## 6. 核心表详细设计

### 6.1 knowledge_base

用途：

1. 存储知识库基础信息。
2. 作为文档、会话、权限的顶层归属对象。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 知识库主键 |
| name | varchar(128) | not null | 知识库名称 |
| code | varchar(64) | unique | 知识库编码 |
| description | text | null | 知识库描述 |
| owner_id | bigint | null | 创建人或所有者 |
| status | varchar(32) | not null | 状态，建议值：active、disabled |
| visibility | varchar(32) | not null | 可见性，建议值：private、team、public |
| default_chat_provider | varchar(32) | not null default 'ollama' | 默认生成模型 Provider |
| default_chat_model | varchar(128) | not null default 'qwen3:8b' | 默认生成模型名称 |
| default_embed_provider | varchar(32) | not null default 'ollama' | 默认 Embedding Provider |
| default_embed_model | varchar(128) | not null default 'qwen3-embedding:4b' | 默认 Embedding 模型名称 |
| active_index_version | integer | null | 当前生效索引版本 |
| metadata | jsonb | not null default '{}' | 扩展元数据 |
| created_at | timestamptz | not null | 创建时间 |
| updated_at | timestamptz | not null | 更新时间 |
| deleted_at | timestamptz | null | 软删除时间 |

索引建议：

1. `uk_knowledge_base_code(code)`
2. `idx_knowledge_base_owner_id(owner_id)`
3. `idx_knowledge_base_status(status)`

### 6.2 knowledge_base_member

用途：

1. 存储知识库成员和角色信息。
2. 为检索权限过滤提供基础数据。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| knowledge_base_id | bigint | FK | 知识库 ID |
| user_id | bigint | not null | 用户 ID |
| role | varchar(32) | not null | 角色，建议值：owner、admin、editor、viewer |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(knowledge_base_id, user_id)`

### 6.3 document

用途：

1. 存储原始文档主记录。
2. 关联原始文件路径、解析状态和文档归属。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 文档主键 |
| knowledge_base_id | bigint | FK not null | 所属知识库 |
| title | varchar(255) | not null | 文档标题 |
| source_type | varchar(32) | not null | 来源类型，file、url、manual |
| source_uri | text | null | 文件路径或 URL |
| mime_type | varchar(128) | null | MIME 类型 |
| file_hash | varchar(128) | null | 文件哈希 |
| file_size | bigint | null | 文件大小 |
| language | varchar(32) | null | 文档语言 |
| parse_status | varchar(32) | not null | 解析状态 |
| latest_version_no | integer | not null default 1 | 当前最新版本号 |
| metadata | jsonb | not null default '{}' | 扩展元数据 |
| created_by | bigint | null | 创建人 |
| created_at | timestamptz | not null | 创建时间 |
| updated_at | timestamptz | not null | 更新时间 |
| deleted_at | timestamptz | null | 软删除时间 |

索引建议：

1. `idx_document_knowledge_base_id(knowledge_base_id)`
2. `idx_document_parse_status(parse_status)`
3. `idx_document_file_hash(file_hash)`
4. `idx_document_created_at(created_at desc)`

### 6.4 document_version

用途：

1. 保存文档版本信息。
2. 支撑重建索引、回滚和变更追溯。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| document_id | bigint | FK not null | 文档 ID |
| version_no | integer | not null | 版本号 |
| content_hash | varchar(128) | not null | 内容哈希 |
| storage_uri | text | not null | 版本文件路径 |
| parser_name | varchar(64) | null | 解析器名称 |
| parser_version | varchar(32) | null | 解析器版本 |
| status | varchar(32) | not null | 版本状态 |
| metadata | jsonb | not null default '{}' | 扩展元数据 |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(document_id, version_no)`

### 6.5 document_chunk

用途：

1. 存储切片文本和切片级元数据。
2. 作为业务层与向量层之间的桥接实体。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 切片主键 |
| knowledge_base_id | bigint | FK not null | 所属知识库 |
| document_id | bigint | FK not null | 所属文档 |
| document_version_id | bigint | FK not null | 所属文档版本 |
| chunk_no | integer | not null | 切片序号 |
| chunk_type | varchar(32) | not null | 切片类型，text、table、code |
| title | varchar(255) | null | 小节标题 |
| page_no | integer | null | 页码 |
| token_count | integer | null | token 数量 |
| char_count | integer | null | 字符数 |
| content | text | not null | 切片正文 |
| content_preview | varchar(500) | null | 切片预览 |
| start_offset | integer | null | 起始偏移 |
| end_offset | integer | null | 结束偏移 |
| metadata | jsonb | not null default '{}' | 扩展元数据 |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(document_version_id, chunk_no)`

索引建议：

1. `idx_document_chunk_document_id(document_id)`
2. `idx_document_chunk_kb_id(knowledge_base_id)`
3. `idx_document_chunk_page_no(page_no)`
4. `gin_document_chunk_metadata(metadata jsonb_path_ops)`

### 6.6 ingestion_task

用途：

1. 跟踪文档导入任务生命周期。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| knowledge_base_id | bigint | FK not null | 知识库 ID |
| document_id | bigint | FK null | 文档 ID |
| task_type | varchar(32) | not null | upload、url_import、reimport |
| status | varchar(32) | not null | pending、processing、completed、failed |
| source_uri | text | null | 导入来源 |
| error_message | text | null | 错误信息 |
| started_at | timestamptz | null | 开始时间 |
| finished_at | timestamptz | null | 结束时间 |
| created_by | bigint | null | 操作人 |
| created_at | timestamptz | not null | 创建时间 |

索引建议：

1. `idx_ingestion_task_kb_status(knowledge_base_id, status)`
2. `idx_ingestion_task_created_at(created_at desc)`

### 6.7 index_task

用途：

1. 跟踪索引构建、重建和删除任务。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| knowledge_base_id | bigint | FK not null | 知识库 ID |
| document_id | bigint | FK null | 文档 ID |
| document_version_id | bigint | FK null | 文档版本 ID |
| task_type | varchar(32) | not null | build、rebuild、delete |
| index_version | integer | not null | 索引版本号 |
| embedding_provider | varchar(32) | not null | Embedding Provider，ollama、cloud |
| embedding_model | varchar(128) | not null | Embedding 模型名称 |
| embedding_dimension | integer | not null | 向量维度 |
| chunk_size | integer | not null | 切片大小 |
| chunk_overlap | integer | not null | 切片重叠 |
| status | varchar(32) | not null | pending、processing、completed、failed |
| total_chunks | integer | null | 总切片数 |
| success_chunks | integer | null | 成功切片数 |
| error_message | text | null | 错误信息 |
| started_at | timestamptz | null | 开始时间 |
| finished_at | timestamptz | null | 结束时间 |
| created_by | bigint | null | 操作人 |
| created_at | timestamptz | not null | 创建时间 |

索引建议：

1. `idx_index_task_document_id(document_id)`
2. `idx_index_task_status(status)`
3. `idx_index_task_created_at(created_at desc)`

### 6.8 chunk_embedding

用途：

1. 存储切片向量与检索元数据。
2. 作为 PGVector 中的主检索表。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| knowledge_base_id | bigint | not null | 知识库 ID |
| document_id | bigint | not null | 文档 ID |
| document_version_id | bigint | not null | 文档版本 ID |
| chunk_id | bigint | not null | 切片 ID |
| index_task_id | bigint | not null | 索引任务 ID |
| embedding_provider | varchar(32) | not null | Embedding Provider |
| embedding_model | varchar(128) | not null | Embedding 模型 |
| embedding_dimension | integer | not null | 向量维度 |
| embedding | vector(1024) | not null | 向量字段，维度按实际模型调整 |
| permission_scope | varchar(128) | null | 权限范围 |
| tags | jsonb | not null default '[]' | 标签集合 |
| metadata | jsonb | not null default '{}' | 检索过滤元数据 |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(index_task_id, chunk_id)`

索引建议：

1. `idx_chunk_embedding_kb_id(knowledge_base_id)`
2. `idx_chunk_embedding_document_id(document_id)`
3. `gin_chunk_embedding_metadata(metadata jsonb_path_ops)`
4. 向量索引：
   `create index idx_chunk_embedding_vector on chunk_embedding using ivfflat (embedding vector_cosine_ops) with (lists = 100);`

说明：

1. `vector(1024)` 仅为示例，实际维度必须与 Embedding 模型保持一致。
2. 当模型切换导致维度变化时，建议按模型或索引版本拆表，避免混用。
3. 不同 Embedding Provider 或不同 Embedding 模型生成的向量不得混用在同一生效索引中。

### 6.9 chat_session

用途：

1. 存储用户会话。
2. 作为多轮问答的聚合对象。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| knowledge_base_id | bigint | FK not null | 知识库 ID |
| user_id | bigint | not null | 用户 ID |
| title | varchar(255) | null | 会话标题 |
| session_status | varchar(32) | not null | active、archived |
| last_message_at | timestamptz | null | 最后活跃时间 |
| created_at | timestamptz | not null | 创建时间 |
| updated_at | timestamptz | not null | 更新时间 |

索引建议：

1. `idx_chat_session_user_id(user_id)`
2. `idx_chat_session_kb_id(knowledge_base_id)`
3. `idx_chat_session_last_message_at(last_message_at desc)`

### 6.10 chat_message

用途：

1. 存储用户消息和助手回答。
2. 记录检索问题、Prompt 版本和模型信息。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| session_id | bigint | FK not null | 会话 ID |
| role | varchar(16) | not null | user、assistant、system |
| content | text | not null | 消息内容 |
| message_type | varchar(32) | not null | question、answer、notice |
| parent_message_id | bigint | null | 父消息 ID |
| retrieval_query | text | null | 实际用于检索的问题 |
| prompt_template_version | varchar(32) | null | Prompt 版本 |
| model_provider | varchar(32) | null | 生成模型 Provider，ollama、cloud |
| model_name | varchar(128) | null | 生成模型 |
| stream_mode | varchar(16) | null | 响应模式，stream、sync |
| stage_status | varchar(32) | null | 最终阶段状态，retrieving、generating、completed、failed |
| input_tokens | integer | null | 输入 token |
| output_tokens | integer | null | 输出 token |
| latency_ms | integer | null | 生成耗时 |
| answer_status | varchar(32) | null | success、no_evidence、failed |
| extra_payload | jsonb | not null default '{}' | 扩展结果 |
| created_at | timestamptz | not null | 创建时间 |

索引建议：

1. `idx_chat_message_session_id(session_id, created_at)`
2. `idx_chat_message_parent_id(parent_message_id)`
3. `idx_chat_message_role(role)`

### 6.11 retrieval_record

用途：

1. 记录一次问答对应的一次检索行为。
2. 保存检索配置和整体结果摘要。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| message_id | bigint | FK not null | 用户问题消息 ID |
| knowledge_base_id | bigint | FK not null | 知识库 ID |
| retrieval_mode | varchar(32) | not null | similarity、mmr、hybrid |
| query_text | text | not null | 原始问题 |
| rewritten_query | text | null | 改写后的问题 |
| embed_provider | varchar(32) | null | 本次检索使用的 Embedding Provider |
| embed_model | varchar(128) | null | 本次检索使用的 Embedding 模型 |
| top_k | integer | not null | 召回数量 |
| filter_payload | jsonb | not null default '{}' | 过滤条件 |
| total_hits | integer | not null default 0 | 命中数 |
| latency_ms | integer | null | 检索耗时 |
| created_at | timestamptz | not null | 创建时间 |

索引建议：

1. `idx_retrieval_record_message_id(message_id)`
2. `idx_retrieval_record_kb_id(knowledge_base_id)`
3. `idx_retrieval_record_created_at(created_at desc)`

### 6.12 retrieval_hit

用途：

1. 记录一次检索中每个命中的切片结果。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| retrieval_record_id | bigint | FK not null | 检索记录 ID |
| chunk_id | bigint | FK not null | 切片 ID |
| rank_no | integer | not null | 排名 |
| score | numeric(10,6) | null | 相似度得分 |
| rerank_score | numeric(10,6) | null | 重排得分 |
| selected_for_answer | boolean | not null default true | 是否用于答案生成 |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(retrieval_record_id, rank_no)`

### 6.13 answer_source

用途：

1. 存储回答中引用的来源切片。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| answer_message_id | bigint | FK not null | 回答消息 ID |
| chunk_id | bigint | FK not null | 切片 ID |
| source_rank | integer | not null | 引用顺序 |
| citation_label | varchar(64) | null | 引用标签，例如 [1] |
| snippet | text | null | 前端展示片段 |
| page_no | integer | null | 页码 |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(answer_message_id, source_rank)`

### 6.14 evaluation_dataset

用途：

1. 存储评估数据集定义。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| knowledge_base_id | bigint | FK not null | 知识库 ID |
| name | varchar(128) | not null | 数据集名称 |
| description | text | null | 描述 |
| version_no | integer | not null | 版本号 |
| created_by | bigint | null | 创建人 |
| created_at | timestamptz | not null | 创建时间 |

### 6.15 evaluation_case

用途：

1. 存储单条评估样例。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| dataset_id | bigint | FK not null | 数据集 ID |
| question | text | not null | 测试问题 |
| expected_answer | text | null | 期望答案 |
| expected_source_chunk_ids | jsonb | not null default '[]' | 期望来源切片 |
| tags | jsonb | not null default '[]' | 标签 |
| created_at | timestamptz | not null | 创建时间 |

### 6.16 evaluation_run

用途：

1. 存储一次评估执行任务。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| dataset_id | bigint | FK not null | 数据集 ID |
| run_name | varchar(128) | not null | 执行名称 |
| target_index_version | integer | null | 目标索引版本 |
| target_model_name | varchar(128) | null | 目标模型 |
| status | varchar(32) | not null | pending、running、completed、failed |
| summary_metrics | jsonb | not null default '{}' | 汇总指标 |
| started_at | timestamptz | null | 开始时间 |
| finished_at | timestamptz | null | 结束时间 |
| created_by | bigint | null | 创建人 |
| created_at | timestamptz | not null | 创建时间 |

### 6.17 evaluation_result

用途：

1. 存储一次评估运行中每条样例的结果。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| run_id | bigint | FK not null | 评估运行 ID |
| case_id | bigint | FK not null | 样例 ID |
| answer_text | text | null | 回答结果 |
| retrieved_chunk_ids | jsonb | not null default '[]' | 实际召回切片 |
| cited_chunk_ids | jsonb | not null default '[]' | 实际引用切片 |
| metrics | jsonb | not null default '{}' | 单条指标 |
| created_at | timestamptz | not null | 创建时间 |

约束建议：

1. `unique(run_id, case_id)`

### 6.18 audit_log

用途：

1. 记录关键管理操作和敏感数据访问操作。

字段设计：

| 字段名 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | bigserial | PK | 主键 |
| user_id | bigint | null | 操作人 |
| action | varchar(64) | not null | 操作类型 |
| target_type | varchar(64) | not null | 目标类型 |
| target_id | varchar(64) | not null | 目标 ID |
| request_id | varchar(64) | null | 请求链路 ID |
| detail | jsonb | not null default '{}' | 详细信息 |
| created_at | timestamptz | not null | 创建时间 |

索引建议：

1. `idx_audit_log_user_id(user_id)`
2. `idx_audit_log_target(target_type, target_id)`
3. `idx_audit_log_created_at(created_at desc)`

## 7. 关键约束与一致性设计

### 7.1 外键策略

建议：

1. 核心表之间使用外键约束，确保数据一致性。
2. 高吞吐日志类表可视情况降低强外键依赖，改为应用层保证。

### 7.2 删除策略

建议：

1. `knowledge_base`、`document`、`chat_session` 使用软删除。
2. `document_chunk`、`chunk_embedding` 在索引重建时按版本淘汰，而不是直接物理覆盖。
3. `audit_log`、`evaluation_result` 原则上不删除，只归档。
4. Embedding 模型或 Embedding Provider 发生切换时，必须生成新的 `index_task` 和新的 `index_version`。

### 7.3 事务策略

建议：

1. 文档主记录创建与导入任务创建放在同一事务中。
2. 切片写入与向量写入分阶段提交，避免单事务过大。
3. 问答消息、检索记录、引用来源建议最终一致，不强求单事务全包。

## 8. 索引设计建议

### 8.1 常规索引

优先为以下查询路径建立索引：

1. 按知识库查询文档列表。
2. 按文档查询版本和切片。
3. 按会话查询消息记录。
4. 按消息查询检索记录和引用来源。
5. 按状态查询导入任务、索引任务、评估任务。

### 8.2 JSONB 索引

适用场景：

1. 标签过滤
2. 权限范围过滤
3. 动态元数据查询

建议：

1. 高频过滤字段优先拆成显式列。
2. 低频扩展字段保留在 `jsonb` 中，并通过 GIN 索引支持查询。

### 8.3 向量索引

建议：

1. 使用 `ivfflat` 或 `hnsw`，根据 PostgreSQL/PGVector 版本选择。
2. 数据量较小时可以先不建复杂向量索引，降低维护成本。
3. 向量索引建立前应先完成数据导入，再做 `analyze`。

## 9. 数据分层与归档策略

### 9.1 热数据

1. 活跃知识库
2. 最近会话
3. 当前索引版本

### 9.2 温数据

1. 历史会话
2. 历史文档版本
3. 最近评估结果

### 9.3 冷数据

1. 旧索引版本
2. 归档日志
3. 长期保留评估报告

归档建议：

1. 历史会话和日志按月份归档。
2. 历史索引版本可转移至独立归档表或低频存储。

## 10. 分区与扩展建议

### 10.1 分区建议

以下表在数据量增长后可以优先考虑分区：

1. `chat_message`
2. `retrieval_record`
3. `retrieval_hit`
4. `audit_log`
5. `evaluation_result`

分区维度建议：

1. 按时间分区
2. 按知识库分区

### 10.2 多租户扩展

如果后续引入多租户，建议：

1. 主要业务表增加 `tenant_id`
2. 所有查询默认带 `tenant_id`
3. 向量表 metadata 中同步保留 `tenant_id`

## 11. PostgreSQL + PGVector DDL 示例

以下为简化示例，用于指导建表，不代表最终生产脚本。

```sql
create extension if not exists vector;

create table knowledge_base (
    id bigserial primary key,
    name varchar(128) not null,
    code varchar(64) unique,
    description text,
    owner_id bigint,
    status varchar(32) not null,
    visibility varchar(32) not null,
    default_chat_provider varchar(32) not null default 'ollama',
    default_chat_model varchar(128) not null default 'qwen3:8b',
    default_embed_provider varchar(32) not null default 'ollama',
    default_embed_model varchar(128) not null default 'qwen3-embedding:4b',
    active_index_version integer,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    deleted_at timestamptz
);

create table document (
    id bigserial primary key,
    knowledge_base_id bigint not null references knowledge_base(id),
    title varchar(255) not null,
    source_type varchar(32) not null,
    source_uri text,
    mime_type varchar(128),
    file_hash varchar(128),
    file_size bigint,
    language varchar(32),
    parse_status varchar(32) not null,
    latest_version_no integer not null default 1,
    metadata jsonb not null default '{}'::jsonb,
    created_by bigint,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    deleted_at timestamptz
);

create table document_chunk (
    id bigserial primary key,
    knowledge_base_id bigint not null references knowledge_base(id),
    document_id bigint not null references document(id),
    document_version_id bigint not null,
    chunk_no integer not null,
    chunk_type varchar(32) not null,
    title varchar(255),
    page_no integer,
    token_count integer,
    char_count integer,
    content text not null,
    content_preview varchar(500),
    start_offset integer,
    end_offset integer,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    unique(document_version_id, chunk_no)
);

create table chunk_embedding (
    id bigserial primary key,
    knowledge_base_id bigint not null references knowledge_base(id),
    document_id bigint not null references document(id),
    document_version_id bigint not null,
    chunk_id bigint not null references document_chunk(id),
    index_task_id bigint not null,
    embedding_provider varchar(32) not null,
    embedding_model varchar(128) not null,
    embedding_dimension integer not null,
    embedding vector(1024) not null,
    permission_scope varchar(128),
    tags jsonb not null default '[]'::jsonb,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index idx_document_kb_id on document(knowledge_base_id);
create index idx_document_chunk_document_id on document_chunk(document_id);
create index idx_chunk_embedding_kb_id on chunk_embedding(knowledge_base_id);
create index idx_chunk_embedding_metadata on chunk_embedding using gin(metadata jsonb_path_ops);
create index idx_chunk_embedding_vector
on chunk_embedding
using ivfflat (embedding vector_cosine_ops)
with (lists = 100);
```

## 12. 推荐演进路径

### 12.1 MVP 阶段

保留最小核心表：

1. `knowledge_base`
2. `document`
3. `document_chunk`
4. `index_task`
5. `chunk_embedding`
6. `chat_session`
7. `chat_message`
8. `retrieval_record`
9. `answer_source`

### 12.2 增强阶段

增加：

1. `document_version`
2. `ingestion_task`
3. `retrieval_hit`
4. `knowledge_base_member`
5. `evaluation_*`

### 12.3 生产阶段

增强：

1. 分区
2. 归档
3. 多租户字段
4. 独立审计体系

## 13. 结论

本数据库设计方案遵循一个核心思路：将“业务主数据”和“向量检索数据”拆开建模，但通过稳定的主键、版本号和 metadata 建立清晰映射关系。

这样设计的好处是：

1. 业务表结构清晰，便于权限、审计和后台管理。
2. 向量表可独立优化，便于后续迁移到 Milvus 等专业向量库。
3. 问答结果、引用来源、检索记录可完整回放，便于调优和评估。

如果你继续往下做，下一步最合适的是我直接基于这份文档给你生成：

1. PostgreSQL 建表 SQL 初版
2. SQLAlchemy 模型定义
3. Alembic 初始化迁移脚本设计
