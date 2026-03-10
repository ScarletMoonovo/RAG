# 基础设施目录

本目录存放第一阶段本地开发所需的基础设施配置。

## 当前已提供的内容

1. [docker-compose.yml](/Users/zhaoyucheng/Desktop/Project/RAG/infra/docker-compose.yml)
2. [01-init-pgvector.sql](/Users/zhaoyucheng/Desktop/Project/RAG/infra/postgres/init/01-init-pgvector.sql)

## 本地启动

在仓库根目录执行：

```bash
docker compose -f infra/docker-compose.yml up -d
```

查看容器状态：

```bash
docker compose -f infra/docker-compose.yml ps
```

停止容器：

```bash
docker compose -f infra/docker-compose.yml down
```

如需连带清理数据卷：

```bash
docker compose -f infra/docker-compose.yml down -v
```

## 默认数据库配置

1. `POSTGRES_DB=rag`
2. `POSTGRES_USER=rag_user`
3. `POSTGRES_PASSWORD=rag_password`
4. `POSTGRES_PORT=5432`

这些默认值已经与 [backend/.env.example](/Users/zhaoyucheng/Desktop/Project/RAG/backend/.env.example) 对齐。

## 初始化说明

容器首次启动时会自动执行 [01-init-pgvector.sql](/Users/zhaoyucheng/Desktop/Project/RAG/infra/postgres/init/01-init-pgvector.sql)，确保 `vector` 扩展可用。数据库表结构仍需通过 Alembic 迁移创建。

## 常见问题

如果 `docker compose` 长时间无响应，或 `docker info` / `curl --unix-socket ~/.docker/run/docker.sock http://localhost/_ping` 无法返回结果，通常说明 Docker Desktop 进程已启动，但 Docker 引擎尚未就绪。此时应先在 Docker Desktop 界面确认状态正常，必要时重启 Docker Desktop 后再执行 Compose 和 Alembic 迁移。
