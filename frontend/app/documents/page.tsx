"use client";

import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import {
  fetchDocuments,
  fetchKnowledgeBases,
  reindexDocument,
  type DocumentItem,
  type IndexTaskItem,
  type KnowledgeBaseItem,
  uploadDocument
} from "@/lib/api";

import styles from "./page.module.css";

/**
 * 展示文档管理页，并接入上传与重建索引能力。
 */
export default function DocumentsPage() {
  /** 保存知识库列表。 */
  const [knowledgeBaseItems, setKnowledgeBaseItems] = useState<KnowledgeBaseItem[]>([]);
  /** 保存当前选中的知识库编号。 */
  const [selectedKnowledgeBaseId, setSelectedKnowledgeBaseId] = useState<number | null>(null);
  /** 保存文档列表。 */
  const [documentItems, setDocumentItems] = useState<DocumentItem[]>([]);
  /** 保存当前待上传文件。 */
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  /** 标记页面是否正在加载。 */
  const [isLoading, setIsLoading] = useState(true);
  /** 标记上传动作是否正在执行。 */
  const [isUploading, setIsUploading] = useState(false);
  /** 保存当前正在重建索引的文档编号。 */
  const [reindexingDocumentId, setReindexingDocumentId] = useState<number | null>(null);
  /** 保存最近一次索引任务结果。 */
  const [lastIndexTask, setLastIndexTask] = useState<IndexTaskItem | null>(null);
  /** 保存页面错误信息。 */
  const [errorMessage, setErrorMessage] = useState("");
  /** 保存页面成功信息。 */
  const [successMessage, setSuccessMessage] = useState("");

  /**
   * 在页面加载时先拉取知识库列表。
   */
  useEffect(() => {
    /** 读取地址栏中的知识库编号。 */
    const knowledgeBaseIdFromQuery = getKnowledgeBaseIdFromQuery();
    void loadKnowledgeBaseOptions(knowledgeBaseIdFromQuery);
  }, []);

  /**
   * 当知识库切换时重新拉取文档列表。
   */
  useEffect(() => {
    if (selectedKnowledgeBaseId === null) {
      return;
    }
    void loadDocuments(selectedKnowledgeBaseId);
  }, [selectedKnowledgeBaseId]);

  /**
   * 拉取知识库列表并初始化当前选择。
   */
  async function loadKnowledgeBaseOptions(knowledgeBaseIdFromQuery: number | null) {
    // 进入加载态，并清理旧提示。
    setIsLoading(true);
    setErrorMessage("");
    try {
      // 请求知识库列表，供筛选器和统计卡片复用。
      const nextKnowledgeBaseItems = await fetchKnowledgeBases();
      setKnowledgeBaseItems(nextKnowledgeBaseItems);
      // 优先读取地址栏参数，其次默认选择第一条知识库。
      const hasMatchedKnowledgeBase = nextKnowledgeBaseItems.some(
        (knowledgeBaseItem) => knowledgeBaseIdFromQuery !== null && knowledgeBaseItem.id === knowledgeBaseIdFromQuery
      );
      const defaultKnowledgeBaseId = knowledgeBaseIdFromQuery !== null && hasMatchedKnowledgeBase
        ? knowledgeBaseIdFromQuery
        : nextKnowledgeBaseItems[0]?.id ?? null;
      setSelectedKnowledgeBaseId(defaultKnowledgeBaseId);
    } catch (error) {
      // 统一收口接口错误，便于页面展示。
      setErrorMessage(error instanceof Error ? error.message : "知识库列表加载失败");
      setIsLoading(false);
    }
  }

  /**
   * 拉取当前知识库的文档列表。
   */
  async function loadDocuments(knowledgeBaseId: number) {
    // 进入加载态，并清理旧消息。
    setIsLoading(true);
    setErrorMessage("");
    try {
      // 按知识库编号请求真实文档列表。
      const nextDocumentItems = await fetchDocuments(knowledgeBaseId);
      setDocumentItems(nextDocumentItems);
    } catch (error) {
      // 统一收口接口错误，便于页面展示。
      setErrorMessage(error instanceof Error ? error.message : "文档列表加载失败");
    } finally {
      // 结束加载态。
      setIsLoading(false);
    }
  }

  /**
   * 执行文档上传和索引构建。
   */
  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    // 阻止表单默认提交行为，改为异步上传。
    event.preventDefault();
    // 在未选中文件或知识库时直接提示。
    if (selectedKnowledgeBaseId === null || selectedFile === null) {
      setErrorMessage("请先选择知识库并选择要上传的文档");
      return;
    }
    // 进入上传态，并清理旧提示。
    setIsUploading(true);
    setErrorMessage("");
    setSuccessMessage("");
    setLastIndexTask(null);
    try {
      // 调用上传接口，并同步拿到本次索引任务结果。
      const uploadResult = await uploadDocument(selectedKnowledgeBaseId, selectedFile);
      setLastIndexTask(uploadResult.indexTask);
      // 上传完成后刷新文档列表，保持页面状态一致。
      await loadDocuments(selectedKnowledgeBaseId);
      // 清空文件选择器对应状态。
      setSelectedFile(null);
      setSuccessMessage("文档上传完成，并已触发索引重建");
    } catch (error) {
      // 统一收口接口错误，便于页面展示。
      setErrorMessage(error instanceof Error ? error.message : "文档上传失败");
    } finally {
      // 结束上传态。
      setIsUploading(false);
    }
  }

  /**
   * 执行整库重建索引。
   */
  async function handleReindex(documentId: number) {
    // 进入重建态，并清理旧提示。
    setReindexingDocumentId(documentId);
    setErrorMessage("");
    setSuccessMessage("");
    setLastIndexTask(null);
    try {
      // 触发文档所属知识库索引重建，并记录任务结果。
      const indexTaskItem = await reindexDocument(documentId);
      setLastIndexTask(indexTaskItem);
      // 重建完成后刷新文档列表，确保状态同步。
      if (selectedKnowledgeBaseId !== null) {
        await loadDocuments(selectedKnowledgeBaseId);
      }
      setSuccessMessage("索引重建已完成");
    } catch (error) {
      // 统一收口接口错误，便于页面展示。
      setErrorMessage(error instanceof Error ? error.message : "索引重建失败");
    } finally {
      // 结束重建态。
      setReindexingDocumentId(null);
    }
  }

  /** 计算当前选中的知识库对象。 */
  const selectedKnowledgeBase =
    knowledgeBaseItems.find((knowledgeBaseItem) => knowledgeBaseItem.id === selectedKnowledgeBaseId) ?? null;
  /** 统计当前知识库下文档数量。 */
  const documentCount = documentItems.length;
  /** 统计当前知识库下已索引文档数量。 */
  const indexedDocumentCount = documentItems.filter((documentItem) => documentItem.indexStatus === "completed").length;
  /** 统计当前知识库下切片总数。 */
  const chunkCount = documentItems.reduce((totalCount, documentItem) => totalCount + documentItem.chunkCount, 0);
  /** 定义文档导入链路的操作说明。 */
  const pipelineTips = [
    "先选择知识库再上传文档，避免导入入口与目标上下文脱节。",
    "把最近索引任务结果单独抬升到列表上方，便于追踪失败原因。",
    "将解析状态、索引状态和重建动作放在同一行，减少排查来回切换。"
  ];

  return (
    <div className={styles.pageStack}>
      <section className={`${styles.heroCard} ${styles.heroCardEmphasis}`}>
        <div className={styles.heroSplit}>
          <div>
            <span className={styles.sectionKicker}>导入链路</span>
            <h1 className={styles.heroTitle}>文档管理</h1>
            <p className={styles.heroDescription}>
              本页面用于查看指定知识库的文档状态、执行上传和触发索引重建，并展示最近一次任务的状态与失败原因。
            </p>
          </div>
          <article className={styles.highlightCard}>
            <span className={styles.highlightLabel}>观察重点</span>
            <strong className={styles.highlightTitle}>导入成功不等于可检索</strong>
            <p className={styles.highlightDescription}>
              这页要帮助你区分上传、解析、索引三个阶段，避免把单纯的文件上传误判为知识已经进入可检索状态。
            </p>
          </article>
        </div>
        <div className={styles.summaryGrid}>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>当前知识库</span>
            <strong className={`${styles.metricValue} ${styles.metricValueSm}`}>{selectedKnowledgeBase?.name ?? "--"}</strong>
            <p className={styles.metricNote}>当前筛选上下文决定文档列表与上传目标。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>文档数量</span>
            <strong className={styles.metricValue}>{documentCount}</strong>
            <p className={styles.metricNote}>当前知识库下已收录的文档总数。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>已索引文档</span>
            <strong className={styles.metricValue}>{indexedDocumentCount}</strong>
            <p className={styles.metricNote}>索引状态已完成，可被检索的文档数。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>切片总数</span>
            <strong className={styles.metricValue}>{chunkCount}</strong>
            <p className={styles.metricNote}>当前知识库累计产生的切片规模。</p>
          </article>
        </div>
      </section>

      <section className={`${styles.cardGrid} ${styles.cardGrid3}`}>
        {pipelineTips.map((pipelineTip) => (
          <article key={pipelineTip} className={styles.infoCard}>
            <span className={styles.sectionKicker}>流程优化</span>
            <p>{pipelineTip}</p>
          </article>
        ))}
      </section>

      {(errorMessage || successMessage) && (
        <section className={`${styles.noticeCard} ${errorMessage ? styles.noticeCardError : styles.noticeCardSuccess}`}>
          {errorMessage || successMessage}
        </section>
      )}

      {lastIndexTask && (
        <section className={styles.panelCard}>
          <div className={styles.sectionHeader}>
            <h2>最近索引任务</h2>
            <span className={styles.sectionBadge}>{lastIndexTask.status}</span>
          </div>
          <div className={styles.infoGrid}>
            <div className={styles.infoItem}>
              <span className={styles.rowMuted}>索引版本</span>
              <strong>v{lastIndexTask.indexVersion}</strong>
            </div>
            <div className={styles.infoItem}>
              <span className={styles.rowMuted}>向量模型</span>
              <strong>{lastIndexTask.embeddingProvider} / {lastIndexTask.embeddingModel}</strong>
            </div>
            <div className={styles.infoItem}>
              <span className={styles.rowMuted}>切片数量</span>
              <strong>{lastIndexTask.chunkCount}</strong>
            </div>
            <div className={styles.infoItem}>
              <span className={styles.rowMuted}>失败原因</span>
              <strong>{lastIndexTask.errorMessage ?? "无"}</strong>
            </div>
          </div>
        </section>
      )}

      <div className={styles.managementLayout}>
        <section className={styles.panelCard}>
          <div className={styles.sectionHeader}>
            <h2>上传与筛选</h2>
            <span className={styles.sectionBadge}>{isLoading ? "加载中" : "真实接口"}</span>
          </div>
          <div className={styles.formGrid}>
            <label className={`${styles.fieldBlock} ${styles.fieldBlockFull}`}>
              <span className={styles.fieldLabel}>目标知识库</span>
              <select
                className={styles.fieldInput}
                onChange={(event) => setSelectedKnowledgeBaseId(Number(event.target.value))}
                value={selectedKnowledgeBaseId ?? ""}
              >
                {knowledgeBaseItems.map((knowledgeBaseItem) => (
                  <option key={knowledgeBaseItem.id} value={knowledgeBaseItem.id}>
                    {knowledgeBaseItem.name}
                  </option>
                ))}
              </select>
            </label>
            <form className={`${styles.uploadForm} ${styles.fieldBlockFull}`} onSubmit={handleUpload}>
              <label className={`${styles.fieldBlock} ${styles.fieldBlockFull}`}>
                <span className={styles.fieldLabel}>上传文档</span>
                <input
                  className={styles.fieldInput}
                  onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                  type="file"
                />
              </label>
              <div className={styles.actionRow}>
                <button className={styles.primaryButton} disabled={isUploading} type="submit">
                  {isUploading ? "上传中..." : "上传并重建索引"}
                </button>
              </div>
            </form>
          </div>
        </section>

        <section className={styles.tableCard}>
          <div className={styles.sectionHeader}>
            <h2>文档列表</h2>
            <span className={styles.sectionBadge}>
              {selectedKnowledgeBase ? `${selectedKnowledgeBase.defaultEmbedProvider} / ${selectedKnowledgeBase.defaultEmbedModel}` : "未选择知识库"}
            </span>
          </div>
          <div className={styles.tableList}>
            {isLoading ? (
              <div className={styles.emptyState}>正在加载文档列表...</div>
            ) : documentItems.length === 0 ? (
              <div className={styles.emptyState}>当前知识库还没有文档，请先上传文档。</div>
            ) : (
              documentItems.map((documentItem) => (
                <div key={documentItem.id} className={`${styles.tableRow} ${styles.tableRowDocument}`}>
                  <div>
                    <div className={styles.rowTitle}>{documentItem.title}</div>
                    <div className={styles.rowMuted}>来源：{documentItem.sourceType}</div>
                    <div className={styles.rowSubline}>{documentItem.sourceUri ?? "本地上传文件"}</div>
                  </div>
                  <div>
                    <div className={styles.rowMuted}>解析状态</div>
                    <span
                      className={`${styles.statusChip} ${
                        isSuccessStatus(documentItem.parseStatus) ? styles.statusChipSuccess : styles.statusChipWarning
                      }`}
                    >
                      {documentItem.parseStatus}
                    </span>
                  </div>
                  <div>
                    <div className={styles.rowMuted}>索引状态</div>
                    <span
                      className={`${styles.statusChip} ${
                        isSuccessStatus(documentItem.indexStatus) ? styles.statusChipSuccess : styles.statusChipWarning
                      }`}
                    >
                      {documentItem.indexStatus}
                    </span>
                  </div>
                  <div>
                    <div className={styles.rowMuted}>切片数量 / 生效索引</div>
                    <div>{documentItem.chunkCount} / v{documentItem.activeIndexVersion ?? 0}</div>
                    <div className={styles.rowSubline}>{documentItem.updatedAt || "暂无更新时间"}</div>
                  </div>
                  <div className={styles.rowActionPanel}>
                    <button
                      className={styles.secondaryButton}
                      disabled={reindexingDocumentId === documentItem.id}
                      onClick={() => handleReindex(documentItem.id)}
                      type="button"
                    >
                      {reindexingDocumentId === documentItem.id ? "重建中..." : "重建索引"}
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

/**
 * 根据状态返回统一标签样式。
 */
function isSuccessStatus(statusText: string) {
  // 将成功状态映射为绿色标签，其他状态映射为警告标签。
  return statusText === "completed" || statusText === "parsed";
}

/**
 * 从地址栏读取知识库编号参数。
 */
function getKnowledgeBaseIdFromQuery() {
  // 在浏览器环境读取查询参数，避免静态预渲染阶段访问路由 Hook。
  const searchParams = new URLSearchParams(window.location.search);
  /** 保存解析后的编号。 */
  const knowledgeBaseId = Number(searchParams.get("knowledgeBaseId"));
  if (Number.isNaN(knowledgeBaseId)) {
    return null;
  }
  return knowledgeBaseId;
}
