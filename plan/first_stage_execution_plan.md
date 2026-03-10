# 第一阶段执行计划

## 1. 计划目标

第一阶段将基于 `Next.js/React + FastAPI + PostgreSQL/PGVector + Ollama/云 API` 交付一个可演示、可扩展的标准 RAG MVP，覆盖前后端、数据层、索引链路和流式问答主链路。整体采用“先基础骨架与抽象层，再打通索引与问答主链路，最后完成前端流式交互、阶段状态提示与验证”的方式，确保系统从第一版就具备后续切换模型供应商的扩展能力。

## 2. 范围说明

### 2.1 本阶段纳入范围

1. `Next.js/React` 前端
2. `FastAPI` 后端
3. `PostgreSQL + PGVector` 数据层
4. `Ollama + 云 API` 双 Provider 模型接入
5. 知识库管理页
6. 文档管理页
7. 文档导入与索引
8. 标准 RAG 问答
9. 流式输出
10. 阶段状态提示
11. 引用来源展示
12. 最小日志与冒烟测试

### 2.2 本阶段暂不纳入范围

1. 多租户权限体系
2. LangSmith 接入
3. 重排序
4. 混合检索
5. 复杂对话增强
6. 自动评估平台
7. 生产级微服务拆分

## 3. 默认技术方案

### 3.1 前端

1. `Next.js + React`

### 3.2 后端

1. `FastAPI`
2. `LangChain`

### 3.3 数据层

1. `PostgreSQL + PGVector`
2. `Redis` 作为可选缓存组件

### 3.4 模型层

1. 采用 `Ollama + 云 API` 双 Provider 架构
2. 默认生成模型：`qwen3:8b`
3. 默认 Embedding 模型：`qwen3-embedding:4b`
4. 生成模型支持动态切换
5. Embedding 模型切换后必须重建索引

## 4. 执行步骤

- [x] 初始化 `backend/` 与 `frontend/` 项目骨架，补齐 `README.md`、`.gitignore`、环境变量模板、conda 开发约定，并明确本地依赖为 `PostgreSQL + PGVector + Ollama`，同时预留云 API 配置项
- [x] 建立数据库与迁移基础，优先落地 `knowledge_base`、`document`、`document_chunk`、`index_task`、`chunk_embedding`、`chat_session`、`chat_message`、`retrieval_record`、`answer_source` 等 MVP 核心表，并补充知识库级默认模型与索引版本字段
- [x] 搭建后端基础服务，在 `backend/app/` 中完成配置模块、数据库连接、统一响应结构、异常处理、健康检查和流式响应接口基础能力
- [x] 实现模型抽象层，拆分 `ChatModelProvider` 与 `EmbeddingProvider` 接口，并提供 `Ollama` 与云 API 两套实现，默认模型配置为 `qwen3:8b` 和 `qwen3-embedding:4b`，同时支持生成模型动态切换与 Embedding 模型切换后重建索引
- [x] 实现文档导入与索引链路，完成文件上传、文本清洗、`RecursiveCharacterTextSplitter` 切分、向量生成、PGVector 写入、索引任务状态跟踪和失败信息记录，并确保 Embedding Provider 与索引版本强绑定
- [ ] 实现标准 RAG 问答链路，基于 `as_retriever()`、`create_stuff_documents_chain`、`create_retrieval_chain` 打通检索与生成，并支持在请求级或知识库级选择 `Ollama` 或云端生成模型
- [ ] 开发前端知识库管理页与文档管理页，支持知识库列表、创建编辑、文档上传、文档状态查看、索引重建触发、模型配置查看和失败原因展示
- [ ] 开发前端问答页，完成流式消息渲染、引用来源展开、知识库切换，以及 `正在检索知识库`、`正在整理上下文`、`正在生成回答`、`回答完成/失败` 的阶段状态提示
- [ ] 增加最小可观测能力，记录 `provider`、`model_name`、`question`、`retrieval_query`、`retrieved_chunks`、`prompt_version`、`answer_status`、`latency_ms`、`error_message`，确保可区分检索故障、Provider 故障和流式传输故障
- [ ] 编写并执行验证项，包括数据库迁移检查、Ollama 连接测试、云 API 连接测试、索引链路冒烟测试、流式问答联调测试，以及“无命中返回依据不足”“Ollama 不可用时切换云 API”“Embedding 模型切换后需重建索引”“流式中断提示”等边界场景验证

## 5. 交付结果

第一阶段完成后，应至少交付以下内容：

1. 可运行的前后端项目骨架
2. 可用的数据库迁移与核心表结构
3. 可执行的文档导入与索引链路
4. 可执行的标准 RAG 问答链路
5. 可展示的流式问答前端页面
6. 可追溯的引用来源与最小日志链路
7. 可复现的本地启动和验证流程

## 6. 风险提示

1. 本地 `Ollama` 模型不可用会影响默认问答链路，需要保留云 API 兜底能力
2. Embedding 模型切换若未重建索引，会直接导致检索质量异常
3. 流式接口与最终结构化响应若字段不一致，会增加前后端联调成本
4. 文档清洗和切分策略不合理，会直接影响 RAG 问答质量

## 7. 当前结论

当前第一阶段方案已经定版，可直接作为后续项目骨架初始化与开发实施的依据。
