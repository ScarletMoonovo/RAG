/**
 * 定义前端演示所需的静态数据，后续会逐步替换为真实接口结果。
 */

/** 定义知识库演示数据。 */
export const knowledgeBaseItems = [
  {
    id: 1,
    name: "企业制度知识库",
    description: "用于沉淀制度、流程与常见规范文档。",
    provider: "ollama",
    modelName: "qwen3:8b",
    activeIndexVersion: 1
  },
  {
    id: 2,
    name: "技术文档知识库",
    description: "用于沉淀接口文档、架构说明与运维手册。",
    provider: "cloud",
    modelName: "gpt-4.1-mini",
    activeIndexVersion: 2
  }
] as const;

/** 定义文档演示数据。 */
export const documentItems = [
  {
    id: 1,
    title: "员工手册（2026 版）",
    knowledgeBaseName: "企业制度知识库",
    parseStatus: "已解析",
    indexStatus: "已索引",
    chunkCount: 42,
    updatedAt: "2026-03-10 15:00"
  },
  {
    id: 2,
    title: "采购审批流程说明",
    knowledgeBaseName: "企业制度知识库",
    parseStatus: "已解析",
    indexStatus: "索引中",
    chunkCount: 18,
    updatedAt: "2026-03-10 14:30"
  },
  {
    id: 3,
    title: "RAG 系统部署手册",
    knowledgeBaseName: "技术文档知识库",
    parseStatus: "已解析",
    indexStatus: "已索引",
    chunkCount: 27,
    updatedAt: "2026-03-10 13:40"
  }
] as const;

/** 定义引用来源演示数据。 */
export const sourceItems = [
  {
    documentTitle: "员工手册（2026 版）",
    pageNo: 12,
    snippet: "试用期员工的请假审批需要遵循直属上级与人力资源双重确认流程。"
  }
] as const;
