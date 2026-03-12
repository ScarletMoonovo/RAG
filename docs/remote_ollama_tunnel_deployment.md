# 云端业务系统接入本地 GPU 模型节点部署方案

## 1. 方案背景

当云服务器没有 `GPU`，但本地有一台可运行 `Ollama` 的计算机时，推荐采用“云端部署业务系统，本地部署模型服务”的分离式架构：

1. 云服务器部署 `Next.js`、`FastAPI`、`PostgreSQL + PGVector`
2. 本地 GPU 计算机部署 `Ollama`
3. 云服务器通过安全隧道访问本地 `Ollama`

该方案的核心目标是：

1. 云服务器不承担大模型推理
2. 本地 GPU 机器专门负责 `LLM` 与 `Embedding`
3. 业务系统仍然统一部署在线上

## 2. 总体架构

```text
用户浏览器
    |
    v
云服务器
  ├─ Next.js
  ├─ FastAPI
  ├─ PostgreSQL
  └─ PGVector
    |
    | 通过安全隧道访问 Ollama API
    v
本地 GPU 机器
  └─ Ollama
       ├─ qwen3:8b
       └─ qwen3-embedding:4b
```

RAG 主链路如下：

1. 用户请求先到云端前后端
2. 云端后端在 `PostgreSQL + PGVector` 中完成检索
3. 云端后端把问题和上下文发送到本地 `Ollama`
4. 本地 `Ollama` 返回生成结果
5. 云端后端再把结果流式返回给前端

## 3. 方案选择建议

### 3.1 首选方案：Tailscale

`Tailscale` 适合当前项目，原因如下：

1. 不需要暴露公网端口
2. 不需要手动处理复杂 NAT 穿透
3. 云服务器和本地 GPU 机器可以直接组成私网
4. 维护成本明显低于自建反向代理

推荐场景：

1. 个人项目或小团队项目
2. 云服务器数量不多
3. 需要快速落地稳定方案

### 3.2 备选方案：frp

`frp` 更适合自控型部署，特点如下：

1. 云服务器部署 `frps`
2. 本地 GPU 机器部署 `frpc`
3. 由本地主动把 `Ollama` 端口反向映射到云端

推荐场景：

1. 希望完全掌控穿透链路
2. 能接受更高的运维复杂度
3. 对网络方案有较强自定义需求

## 4. 推荐实施方案：Tailscale

### 4.1 本地 GPU 机器准备 Ollama

先在本地 GPU 机器上确认 `Ollama` 正常运行，并且模型已经拉取：

```bash
ollama list
```

建议至少准备：

```bash
ollama pull qwen3:8b
ollama pull qwen3-embedding:4b
```

### 4.2 调整 Ollama 监听地址

默认情况下，`Ollama` 通常只监听本机回环地址。为了让云服务器通过私网隧道访问，需要把监听地址改为：

```text
0.0.0.0:11434
```

#### Linux systemd

```bash
sudo systemctl edit ollama.service
```

写入：

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```

然后重载并重启：

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

#### macOS

```bash
launchctl setenv OLLAMA_HOST "0.0.0.0:11434"
```

然后重启 `Ollama.app`。

### 4.3 在两台机器安装 Tailscale

两台机器都安装并登录同一个 `tailnet`：

1. 云服务器安装 `Tailscale`
2. 本地 GPU 机器安装 `Tailscale`
3. 使用同一组织或同一账号登录

安装完成后，可以在两台机器分别查看私网地址：

```bash
tailscale ip -4
```

### 4.4 验证云服务器到本地 Ollama 的连通性

假设本地 GPU 机器的 `Tailscale IP` 为：

```text
100.x.y.z
```

在云服务器上执行：

```bash
curl http://100.x.y.z:11434/api/tags
```

如果能返回模型列表，说明链路可用。

如果开启了 `MagicDNS`，推荐直接使用机器名：

```bash
curl http://gpu-node.your-tailnet.ts.net:11434/api/tags
```

### 4.5 修改项目配置

在云服务器上的后端环境变量中配置：

```env
OLLAMA_BASE_URL=http://100.x.y.z:11434
DEFAULT_CHAT_PROVIDER=ollama
DEFAULT_EMBED_PROVIDER=ollama
OLLAMA_CHAT_MODEL=qwen3:8b
OLLAMA_EMBED_MODEL=qwen3-embedding:4b
OLLAMA_TIMEOUT_SECONDS=180
```

如果使用 `MagicDNS`：

```env
OLLAMA_BASE_URL=http://gpu-node.your-tailnet.ts.net:11434
```

然后重启后端服务。

### 4.6 项目验证

在云服务器上优先做这几步检查：

1. 检查后端健康状态
2. 检查 `Ollama` 模型接口是否连通
3. 检查问答接口是否正常返回

建议执行：

```bash
curl http://127.0.0.1:8000/api/v1/health
curl http://100.x.y.z:11434/api/tags
```

如果后端已部署完成，也可以直接调用问答接口验证。

## 5. 备选实施方案：frp

### 5.1 方案结构

`frp` 的基本结构如下：

1. 云服务器部署 `frps`
2. 本地 GPU 机器部署 `frpc`
3. 本地 `11434` 通过反向隧道映射到云服务器指定端口
4. 云端后端通过映射后的端口访问本地 `Ollama`

### 5.2 实施思路

推荐映射关系如下：

1. 本地 `Ollama` 实际监听：`127.0.0.1:11434` 或 `0.0.0.0:11434`
2. `frpc` 将其转发到云服务器端口，例如 `511434`
3. 云端后端配置：

```env
OLLAMA_BASE_URL=http://127.0.0.1:511434
```

这样可以避免把模型服务直接暴露到公网。

### 5.3 风险与注意事项

使用 `frp` 时需要重点控制：

1. `frps` 的监听端口
2. `frp` 鉴权配置
3. 云服务器安全组放行策略
4. 是否允许公网直接访问映射端口

如果没有额外安全措施，不建议直接把映射端口开放给公网。

## 6. 安全建议

无论采用 `Tailscale` 还是 `frp`，都建议遵循以下原则：

1. 不要把 `Ollama 11434` 直接裸露到公网
2. 尽量只允许云服务器访问模型节点
3. 保持本地 GPU 机器有稳定的休眠、重启和掉线策略
4. 把云 API 作为备用 Provider，避免本地节点故障时整体不可用

## 7. 可用性建议

本方案的核心风险在于本地 GPU 节点是单点。建议至少做到：

1. 本地 GPU 机器禁止自动休眠
2. 保证 `Ollama` 开机自启
3. 后端保留云 API 兜底通道
4. 对 `Ollama` 连通性和超时进行监控

推荐的故障切换思路：

1. 默认走本地 `Ollama`
2. 本地模型不可用时切换到云 API
3. Embedding 模型切换时触发重建索引

## 8. 最终建议

针对当前项目，推荐顺序如下：

1. 优先使用 `Tailscale`
2. 后端通过 `OLLAMA_BASE_URL` 指向本地 GPU 节点
3. 云服务器继续只部署业务系统和数据库
4. 保留云 API 作为备用 Provider

如果后续需要更强的可用性，再进一步演进为：

1. 专用 GPU 推理服务器
2. 多模型节点
3. 模型服务负载均衡
