import { documentItems, knowledgeBaseItems } from "@/lib/mock-data";

/**
 * 展示项目首页概览，帮助开发阶段快速理解当前骨架覆盖范围。
 */
export default function HomePage() {
  /** 统计当前演示知识库数量。 */
  const knowledgeBaseCount = knowledgeBaseItems.length;
  /** 统计当前演示文档数量。 */
  const documentCount = documentItems.length;
  /** 定义首页指标卡片。 */
  const metricItems = [
    { label: "知识库数量", value: String(knowledgeBaseCount) },
    { label: "文档数量", value: String(documentCount) },
    { label: "默认生成模型", value: "qwen3:8b" },
    { label: "默认 Embedding", value: "qwen3-embedding:4b" }
  ];

  return (
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">第一阶段工程骨架已初始化</h1>
        <p className="hero-description">
          当前仓库已经从纯文档状态推进到前后端项目骨架阶段，默认采用 Next.js、FastAPI、PostgreSQL + PGVector 与
          Ollama/云 API 双 Provider 模型架构。后续开发将围绕文档导入、向量索引、标准 RAG 与流式问答持续推进。
        </p>
        <div className="hero-grid">
          {metricItems.map((metricItem) => (
            <article key={metricItem.label} className="metric-card">
              <span className="metric-label">{metricItem.label}</span>
              <strong className="metric-value">{metricItem.value}</strong>
            </article>
          ))}
        </div>
      </section>

      <section className="card-grid">
        <article className="info-card">
          <h2>当前已具备</h2>
          <p>后端基础接口、前端页面骨架、模型 Provider 抽象、流式问答状态演示结构。</p>
        </article>
        <article className="info-card">
          <h2>下一步重点</h2>
          <p>数据库迁移、文档切分、PGVector 写入、真实 RAG 检索链路与前后端联调。</p>
        </article>
      </section>
    </div>
  );
}
