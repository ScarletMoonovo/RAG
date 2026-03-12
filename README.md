# RAG 项目骨架

本仓库用于实现一个面向企业知识库场景的 RAG 问答系统。当前阶段已经完成项目文档沉淀，并初始化了第一阶段的前后端工程骨架，默认技术路线如下：

1. 前端：`Next.js + React`
2. 后端：`FastAPI + LangChain`
3. 数据层：`PostgreSQL + PGVector`
4. 模型层：`Ollama + 云 API` 双 Provider

## 目录结构

```text
RAG/
├── AGENTS.md
├── README.md
├── docs/
├── plan/
├── backend/
├── frontend/
└── infra/
```

## 第一阶段目标

第一阶段聚焦以下能力：

1. 知识库管理页
2. 文档管理页
3. 标准 RAG 问答链路
4. 流式问答展示与阶段状态提示
5. `Ollama + 云 API` 双 Provider 模型抽象

## 本地开发约定

### 后端环境

建议使用 conda 创建 Python 虚拟环境：

```bash
conda create -n rag python=3.11
conda activate rag
pip install -r backend/requirements.txt
```

建议先复制后端环境变量模板：

```bash
cp backend/.env.example backend/.env
```

### 前端环境

```bash
cd frontend
npm install
npm run dev
```

### 基础依赖

1. PostgreSQL 15+
2. PGVector 扩展
3. Ollama

如果本机没有现成的 PostgreSQL/PGVector，建议直接使用仓库内的 Docker Compose：

```bash
docker compose -f infra/docker-compose.yml up -d
```

数据库容器启动后，执行 Alembic 迁移：

```bash
cd backend
conda run -n rag alembic upgrade head
```

### 启动后端服务

完成环境变量准备、数据库启动和迁移后，可使用 `uvicorn` 启动 FastAPI 服务：

```bash
cd backend
conda run -n rag uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

如果你已经执行过 `conda activate rag`，也可以直接运行：

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端启动成功后，可通过以下地址验证：

1. 健康检查：`http://127.0.0.1:8000/api/v1/health`
2. Swagger 文档：`http://127.0.0.1:8000/docs`

如果默认使用本地 `Ollama`，建议先拉取模型：

```bash
ollama pull qwen3:8b
ollama pull qwen3-embedding:4b
```

如需检查数据库连通性：

```bash
conda run -n rag python -c "import sys; sys.path.insert(0, 'backend'); from app.db.session import check_database_connection; print(check_database_connection())"
```

如需执行第一阶段验证脚本：

```bash
cd backend
conda run -n rag python scripts/run_phase1_validation.py
```

## 环境变量

请参考以下示例文件：

1. [backend/.env.example](/Users/zhaoyucheng/Desktop/Project/RAG/backend/.env.example)
2. [frontend/.env.local.example](/Users/zhaoyucheng/Desktop/Project/RAG/frontend/.env.local.example)

## 部署补充文档

如果后续准备在 `Linux` 服务器上用 Docker 部署 `Ollama`，请参考：

1. [ollama_linux_docker_deployment.md](/Users/zhaoyucheng/Desktop/Project/RAG/docs/ollama_linux_docker_deployment.md)
2. [remote_ollama_tunnel_deployment.md](/Users/zhaoyucheng/Desktop/Project/RAG/docs/remote_ollama_tunnel_deployment.md)

## 当前状态

当前代码以“项目骨架初始化”为主，已经包含：

1. 后端基础应用结构
2. 前端页面骨架
3. 模型 Provider 抽象
4. 流式问答演示接口与页面结构

后续将继续补齐：

1. 数据库迁移
2. 文档导入与切分
3. PGVector 检索
4. 真实 RAG 链路

## 第一阶段基础设施说明

第一阶段默认依赖 `PostgreSQL + PGVector`。仓库现已提供本地开发用基础设施配置 [infra/docker-compose.yml](/Users/zhaoyucheng/Desktop/Project/RAG/infra/docker-compose.yml)。如果不先启动数据库容器并执行迁移，后端健康检查、文档导入和真实 RAG 检索链路都无法正常工作。
