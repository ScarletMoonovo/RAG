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

  return (
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">文档管理</h1>
        <p className="hero-description">
          本页面用于查看指定知识库的文档状态、执行上传和触发索引重建，并展示最近一次任务的状态与失败原因。
        </p>
        <div className="summary-grid">
          <article className="metric-card">
            <span className="metric-label">当前知识库</span>
            <strong className="metric-value metric-value-sm">{selectedKnowledgeBase?.name ?? "--"}</strong>
          </article>
          <article className="metric-card">
            <span className="metric-label">文档数量</span>
            <strong className="metric-value">{documentCount}</strong>
          </article>
          <article className="metric-card">
            <span className="metric-label">已索引文档</span>
            <strong className="metric-value">{indexedDocumentCount}</strong>
          </article>
          <article className="metric-card">
            <span className="metric-label">切片总数</span>
            <strong className="metric-value">{chunkCount}</strong>
          </article>
        </div>
      </section>

      {(errorMessage || successMessage) && (
        <section className={`notice-card ${errorMessage ? "notice-card-error" : "notice-card-success"}`}>
          {errorMessage || successMessage}
        </section>
      )}

      {lastIndexTask && (
        <section className="panel-card">
          <div className="section-header">
            <h2>最近索引任务</h2>
            <span className="section-badge">{lastIndexTask.status}</span>
          </div>
          <div className="info-grid">
            <div className="info-item">
              <span className="row-muted">索引版本</span>
              <strong>v{lastIndexTask.indexVersion}</strong>
            </div>
            <div className="info-item">
              <span className="row-muted">向量模型</span>
              <strong>{lastIndexTask.embeddingProvider} / {lastIndexTask.embeddingModel}</strong>
            </div>
            <div className="info-item">
              <span className="row-muted">切片数量</span>
              <strong>{lastIndexTask.chunkCount}</strong>
            </div>
            <div className="info-item">
              <span className="row-muted">失败原因</span>
              <strong>{lastIndexTask.errorMessage ?? "无"}</strong>
            </div>
          </div>
        </section>
      )}

      <div className="management-layout">
        <section className="panel-card">
          <div className="section-header">
            <h2>上传与筛选</h2>
            <span className="section-badge">{isLoading ? "加载中" : "真实接口"}</span>
          </div>
          <div className="form-grid">
            <label className="field-block field-block-full">
              <span className="field-label">目标知识库</span>
              <select
                className="field-input"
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
            <form className="upload-form field-block-full" onSubmit={handleUpload}>
              <label className="field-block field-block-full">
                <span className="field-label">上传文档</span>
                <input
                  className="field-input"
                  onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                  type="file"
                />
              </label>
              <div className="action-row">
                <button className="primary-button" disabled={isUploading} type="submit">
                  {isUploading ? "上传中..." : "上传并重建索引"}
                </button>
              </div>
            </form>
          </div>
        </section>

        <section className="table-card">
          <div className="section-header">
            <h2>文档列表</h2>
            <span className="section-badge">
              {selectedKnowledgeBase ? `${selectedKnowledgeBase.defaultEmbedProvider} / ${selectedKnowledgeBase.defaultEmbedModel}` : "未选择知识库"}
            </span>
          </div>
          <div className="table-list">
            {isLoading ? (
              <div className="empty-state">正在加载文档列表...</div>
            ) : documentItems.length === 0 ? (
              <div className="empty-state">当前知识库还没有文档，请先上传文档。</div>
            ) : (
              documentItems.map((documentItem) => (
                <div key={documentItem.id} className="table-row table-row-document">
                  <div>
                    <div className="row-title">{documentItem.title}</div>
                    <div className="row-muted">来源：{documentItem.sourceType}</div>
                    <div className="row-subline">{documentItem.sourceUri ?? "本地上传文件"}</div>
                  </div>
                  <div>
                    <div className="row-muted">解析状态</div>
                    <span className={`status-chip ${getStatusChipClassName(documentItem.parseStatus)}`}>
                      {documentItem.parseStatus}
                    </span>
                  </div>
                  <div>
                    <div className="row-muted">索引状态</div>
                    <span className={`status-chip ${getStatusChipClassName(documentItem.indexStatus)}`}>
                      {documentItem.indexStatus}
                    </span>
                  </div>
                  <div>
                    <div className="row-muted">切片数量 / 生效索引</div>
                    <div>{documentItem.chunkCount} / v{documentItem.activeIndexVersion ?? 0}</div>
                    <div className="row-subline">{documentItem.updatedAt || "暂无更新时间"}</div>
                  </div>
                  <div className="row-action-panel">
                    <button
                      className="secondary-button"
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
function getStatusChipClassName(statusText: string) {
  // 将成功状态映射为绿色标签，其他状态映射为警告标签。
  return statusText === "completed" || statusText === "parsed" ? "status-chip-success" : "status-chip-warning";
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
