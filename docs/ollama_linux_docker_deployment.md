# Ollama Linux Docker 部署说明

## 1. 适用场景

本文档用于说明后续将本项目部署到 `Linux` 服务器时，如何通过 `Docker` 方式部署 `Ollama`，并与当前 RAG 系统对接。

当前项目第一阶段在本地开发环境中更推荐：

1. `PostgreSQL + PGVector` 使用 Docker
2. `Ollama` 在桌面端直接安装

但在后续 `Linux` 服务器部署场景下，`Ollama` 使用 Docker 容器会更适合统一运维、统一卷管理和后续服务编排。

## 2. 总体建议

### 2.1 推荐部署方式

在 Linux 服务器上，建议采用以下分层部署方式：

1. `Nginx` 或网关层
2. `frontend` 前端服务
3. `backend` FastAPI 服务
4. `PostgreSQL + PGVector`
5. `Ollama`

### 2.2 网络关系

后端服务通过 `OLLAMA_BASE_URL` 访问 `Ollama`：

```text
backend -> http://ollama:11434
```

如果不是放在同一个 Docker 网络中，也可以写成：

```text
backend -> http://<服务器IP>:11434
```

## 3. 镜像与端口

### 3.1 官方镜像

建议使用官方镜像：

```text
ollama/ollama
```

### 3.2 默认端口

`Ollama` 默认服务端口为：

```text
11434
```

### 3.3 模型目录

容器内模型默认保存在：

```text
/root/.ollama
```

因此必须挂载数据卷，否则容器重建后模型会丢失。

## 4. CPU 部署方式

如果服务器没有 GPU，可以先使用 CPU 方式部署：

```bash
docker run -d \
  --name ollama \
  -p 11434:11434 \
  -v ollama:/root/.ollama \
  --restart unless-stopped \
  ollama/ollama
```

适用场景：

1. 开发环境
2. 测试环境
3. 低并发演示环境
4. 暂时没有 GPU 的服务器

注意：

1. CPU 跑大模型会比较慢
2. 如果生产环境并发较高，不建议长期依赖纯 CPU 方案

## 5. NVIDIA GPU 部署方式

如果服务器具备 `NVIDIA GPU`，建议使用 GPU 部署。

### 5.1 前置条件

需要先在 Linux 服务器上安装：

1. `NVIDIA Driver`
2. `NVIDIA Container Toolkit`

### 5.2 启动命令

```bash
docker run -d \
  --name ollama \
  --gpus=all \
  -p 11434:11434 \
  -v ollama:/root/.ollama \
  --restart unless-stopped \
  ollama/ollama
```

适用场景：

1. 正式环境
2. 需要更快推理速度
3. 模型规模较大
4. 多用户并发访问

## 6. AMD GPU 部署方式

如果服务器使用 `AMD GPU`，可以使用 `rocm` 标签：

```bash
docker run -d \
  --name ollama \
  --device /dev/kfd \
  --device /dev/dri \
  -p 11434:11434 \
  -v ollama:/root/.ollama \
  --restart unless-stopped \
  ollama/ollama:rocm
```

注意：

1. 该方案依赖宿主机 ROCm 环境
2. 不同显卡型号兼容性需要单独验证

## 7. 模型初始化

容器启动后，需要先拉取项目默认模型：

```bash
docker exec -it ollama ollama pull qwen3:8b
docker exec -it ollama ollama pull qwen3-embedding:4b
```

如需查看当前模型：

```bash
docker exec -it ollama ollama list
```

## 8. 健康检查与验证

### 8.1 API 探活

```bash
curl http://localhost:11434/api/tags
```

### 8.2 容器状态检查

```bash
docker ps
docker logs -f ollama
```

### 8.3 模型列表检查

```bash
docker exec -it ollama ollama list
```

## 9. 与本项目对接

### 9.1 后端环境变量

如果 `backend` 与 `ollama` 在同一 Docker 网络中，建议这样配置：

```env
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_CHAT_MODEL=qwen3:8b
OLLAMA_EMBED_MODEL=qwen3-embedding:4b
DEFAULT_CHAT_PROVIDER=ollama
DEFAULT_EMBED_PROVIDER=ollama
```

如果 `backend` 不在 Docker 中，而 `Ollama` 在服务器 Docker 中，则可以写成：

```env
OLLAMA_BASE_URL=http://127.0.0.1:11434
```

### 9.2 项目验证

部署完成后，可以执行本项目验证脚本：

```bash
cd backend
conda run -n rag python scripts/run_phase1_validation.py
```

注意：

1. 当前验证脚本对 `Ollama` 连通性是检查项
2. 如果 `Ollama` 未启动，会出现 `warn`
3. 其余链路当前仍可通过模拟 Provider 跑通验证

## 10. 推荐的 Compose 方向

后续上 Linux 服务器时，建议将 `Ollama` 纳入统一 `docker compose` 编排。推荐结构如下：

```text
services:
  postgres
  ollama
  backend
  frontend
```

这样有几个好处：

1. 网络地址稳定
2. 环境变量清晰
3. 更方便做统一重启与运维
4. 更容易接入后续监控体系

## 11. 风险与注意事项

### 11.1 磁盘占用

模型文件体积较大，必须提前规划数据卷和磁盘空间。

### 11.2 首次启动较慢

第一次 `pull` 模型耗时较长，部署脚本里最好区分“初始化”和“正式启动”。

### 11.3 端口暴露

不建议直接把 `11434` 暴露到公网。

更稳妥的做法是：

1. 仅内网访问
2. 只允许 `backend` 所在网络访问
3. 必要时通过反向代理和鉴权做保护

### 11.4 模型切换

生成模型切换可以直接生效，但 `Embedding` 模型切换后必须重建索引。

## 12. 当前建议结论

对于这个项目：

1. 本地开发：优先直接安装 `Ollama`
2. Linux 服务器：建议改为 Docker 部署 `Ollama`
3. 正式部署：建议将 `Ollama` 纳入统一 Compose 或容器编排体系
