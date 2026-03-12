import Link from "next/link";

import { documentItems, knowledgeBaseItems } from "@/lib/mock-data";

import styles from "./page.module.css";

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
    { label: "知识库数量", value: String(knowledgeBaseCount), note: "当前已纳入管理的知识域规模" },
    { label: "文档数量", value: String(documentCount), note: "可进入解析与索引流程的文档资产" },
    { label: "默认生成模型", value: "qwen3:8b", note: "对话工作台当前默认生成能力" },
    { label: "默认 Embedding", value: "qwen3-embedding:4b", note: "用于切片向量化的基础模型" }
  ];
  /** 定义首页核心能力入口。 */
  const capabilityItems = [
    {
      href: "/knowledge-bases",
      title: "知识库治理",
      description: "聚合知识库配置、模型策略和索引健康度，让后续运营动作有明确入口。"
    },
    {
      href: "/documents",
      title: "文档导入链路",
      description: "围绕上传、解析、切片与重建索引形成连续操作面板，减少状态跳转成本。"
    },
    {
      href: "/chat",
      title: "流式问答验证",
      description: "把检索阶段、上下文组织和最终生成结果放在同一个工作台中观测。"
    }
  ];
  /** 定义当前阶段的交付重点。 */
  const roadmapItems = [
    "接通真实文档切分与 PGVector 写入，替换当前骨架阶段的局部占位能力。",
    "补充异步任务跟踪、失败重试与索引回滚策略，降低后续联调风险。",
    "细化回答质量评估、来源引用可信度和模型 Provider 切换策略。"
  ];

  return (
    <div className={styles.pageStack}>
      <section className={`${styles.heroCard} ${styles.heroCardEmphasis}`}>
        <div className={styles.heroSplit}>
          <div>
            <span className={styles.sectionKicker}>工程总览</span>
            <h1 className={`${styles.heroTitle} ${styles.heroTitleXl}`}>把 RAG 最小可用链路压缩进一个可操作工作台</h1>
            <p className={styles.heroDescription}>
              当前仓库已经从纯文档状态推进到前后端项目骨架阶段，默认采用 Next.js、FastAPI、PostgreSQL + PGVector
              与 Ollama/云 API 双 Provider 模型架构。页面优化的重点不只是“更好看”，而是让知识库治理、文档导入与问答验证的上下文更清晰。
            </p>
            <div className={styles.actionRow}>
              <Link className={styles.primaryButton} href="/chat">
                进入问答工作台
              </Link>
              <Link className={styles.secondaryButton} href="/knowledge-bases">
                查看知识库配置
              </Link>
            </div>
          </div>
          <article className={styles.highlightCard}>
            <span className={styles.highlightLabel}>阶段目标</span>
            <strong className={styles.highlightTitle}>先完成可运行闭环，再做治理增强</strong>
            <p className={styles.highlightDescription}>
              现阶段优先保证“文档进入系统后可以被检索并回答”，因此界面设计采用偏编辑化、偏操作台的结构，而不是展示型大屏。
            </p>
            <div className={styles.highlightMetrics}>
              <div>
                <span className={styles.rowMuted}>当前重点</span>
                <strong>索引链路与真实联调</strong>
              </div>
              <div>
                <span className={styles.rowMuted}>交互原则</span>
                <strong>状态清晰、操作连续、反馈即时</strong>
              </div>
            </div>
          </article>
        </div>
        <div className={styles.heroGrid}>
          {metricItems.map((metricItem) => (
            <article key={metricItem.label} className={styles.metricCard}>
              <span className={styles.metricLabel}>{metricItem.label}</span>
              <strong className={styles.metricValue}>{metricItem.value}</strong>
              <p className={styles.metricNote}>{metricItem.note}</p>
            </article>
          ))}
        </div>
      </section>

      <section className={`${styles.cardGrid} ${styles.cardGrid3}`}>
        {capabilityItems.map((capabilityItem) => (
          <Link key={capabilityItem.href} className={`${styles.infoCard} ${styles.infoCardLink}`} href={capabilityItem.href}>
            <span className={styles.sectionKicker}>能力模块</span>
            <h2>{capabilityItem.title}</h2>
            <p>{capabilityItem.description}</p>
          </Link>
        ))}
      </section>

      <section className={styles.panelCard}>
        <div className={styles.sectionHeader}>
          <h2>近期推进重点</h2>
          <span className={styles.sectionBadge}>Phase 1</span>
        </div>
        <div className={styles.roadmapList}>
          {roadmapItems.map((roadmapItem) => (
            <article key={roadmapItem} className={styles.roadmapItem}>
              <span className={styles.roadmapIndex} />
              <p>{roadmapItem}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
