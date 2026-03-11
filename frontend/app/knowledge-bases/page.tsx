"use client";

import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import {
  createKnowledgeBase,
  fetchKnowledgeBases,
  type KnowledgeBaseFormValues,
  type KnowledgeBaseItem,
  updateKnowledgeBase
} from "@/lib/api";

const defaultFormValues: KnowledgeBaseFormValues = {
  name: "",
  code: "",
  description: "",
  defaultChatProvider: "ollama",
  defaultChatModel: "qwen3:8b",
  defaultEmbedProvider: "ollama",
  defaultEmbedModel: "qwen3-embedding:4b"
};

/**
 * 展示知识库管理页，并接入真实接口。
 */
export default function KnowledgeBasesPage() {
  /** 保存知识库列表。 */
  const [knowledgeBaseItems, setKnowledgeBaseItems] = useState<KnowledgeBaseItem[]>([]);
  /** 保存当前选中的知识库。 */
  const [selectedKnowledgeBase, setSelectedKnowledgeBase] = useState<KnowledgeBaseItem | null>(null);
  /** 保存知识库表单值。 */
  const [formValues, setFormValues] = useState<KnowledgeBaseFormValues>(defaultFormValues);
  /** 标记列表是否仍在加载。 */
  const [isLoading, setIsLoading] = useState(true);
  /** 标记表单是否正在提交。 */
  const [isSubmitting, setIsSubmitting] = useState(false);
  /** 保存页面错误信息。 */
  const [errorMessage, setErrorMessage] = useState("");
  /** 保存页面成功信息。 */
  const [successMessage, setSuccessMessage] = useState("");

  /**
   * 在页面加载时读取知识库列表。
   */
  useEffect(() => {
    void loadKnowledgeBases();
  }, []);

  /**
   * 读取知识库列表，并在首次加载后默认选中第一项。
   */
  async function loadKnowledgeBases() {
    // 进入加载态，并清理陈旧的提示信息。
    setIsLoading(true);
    setErrorMessage("");
    try {
      // 请求真实知识库列表。
      const nextKnowledgeBaseItems = await fetchKnowledgeBases();
      // 更新页面列表数据。
      setKnowledgeBaseItems(nextKnowledgeBaseItems);
      // 若当前没有选中项，则默认回填第一条知识库到表单。
      if (nextKnowledgeBaseItems.length > 0) {
        const defaultKnowledgeBaseItem = selectedKnowledgeBase
          ? nextKnowledgeBaseItems.find((knowledgeBaseItem) => knowledgeBaseItem.id === selectedKnowledgeBase.id) ??
            nextKnowledgeBaseItems[0]
          : nextKnowledgeBaseItems[0];
        handleSelectKnowledgeBase(defaultKnowledgeBaseItem);
      } else {
        // 当列表为空时恢复到创建表单模式。
        setSelectedKnowledgeBase(null);
        setFormValues(defaultFormValues);
      }
    } catch (error) {
      // 统一收口接口错误，便于页面直接展示。
      setErrorMessage(error instanceof Error ? error.message : "知识库列表加载失败");
    } finally {
      // 结束加载态。
      setIsLoading(false);
    }
  }

  /**
   * 选中知识库并回填表单。
   */
  function handleSelectKnowledgeBase(knowledgeBaseItem: KnowledgeBaseItem) {
    // 记录当前选中项，供列表高亮和更新时复用。
    setSelectedKnowledgeBase(knowledgeBaseItem);
    // 根据当前知识库数据回填编辑表单。
    setFormValues({
      name: knowledgeBaseItem.name,
      code: knowledgeBaseItem.code,
      description: knowledgeBaseItem.description,
      defaultChatProvider: knowledgeBaseItem.defaultChatProvider,
      defaultChatModel: knowledgeBaseItem.defaultChatModel,
      defaultEmbedProvider: knowledgeBaseItem.defaultEmbedProvider,
      defaultEmbedModel: knowledgeBaseItem.defaultEmbedModel
    });
    // 清理旧提示，避免切换条目后产生误导。
    setErrorMessage("");
    setSuccessMessage("");
  }

  /**
   * 切换到新建知识库模式。
   */
  function handleStartCreate() {
    // 清空当前选中项，表示本次表单提交为创建。
    setSelectedKnowledgeBase(null);
    // 重置为默认表单值，方便新建录入。
    setFormValues(defaultFormValues);
    // 清理页面提示，保持新建模式界面干净。
    setErrorMessage("");
    setSuccessMessage("");
  }

  /**
   * 更新表单字段值。
   */
  function handleChangeField(fieldName: keyof KnowledgeBaseFormValues, fieldValue: string) {
    // 按字段名更新表单，保持受控组件一致性。
    setFormValues((previousValues) => ({
      ...previousValues,
      [fieldName]: fieldValue
    }));
  }

  /**
   * 提交知识库创建或更新请求。
   */
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // 阻止表单默认提交行为，改由异步请求处理。
    event.preventDefault();
    // 进入提交态，避免重复点击。
    setIsSubmitting(true);
    setErrorMessage("");
    setSuccessMessage("");
    try {
      // 根据是否存在选中知识库决定走创建还是更新接口。
      const nextKnowledgeBaseItem = selectedKnowledgeBase
        ? await updateKnowledgeBase(selectedKnowledgeBase.id, formValues)
        : await createKnowledgeBase(formValues);
      // 重新加载知识库列表，确保统计信息同步刷新。
      const nextKnowledgeBaseItems = await fetchKnowledgeBases();
      setKnowledgeBaseItems(nextKnowledgeBaseItems);
      // 选中刚刚保存成功的知识库，保持用户操作上下文。
      const latestSelectedKnowledgeBase =
        nextKnowledgeBaseItems.find((knowledgeBaseItem) => knowledgeBaseItem.id === nextKnowledgeBaseItem.id) ??
        nextKnowledgeBaseItem;
      handleSelectKnowledgeBase(latestSelectedKnowledgeBase);
      // 展示成功提示。
      setSuccessMessage(selectedKnowledgeBase ? "知识库更新成功" : "知识库创建成功");
    } catch (error) {
      // 统一收口接口错误，便于页面直接展示。
      setErrorMessage(error instanceof Error ? error.message : "知识库保存失败");
    } finally {
      // 结束提交态。
      setIsSubmitting(false);
    }
  }

  /** 统计知识库总数。 */
  const knowledgeBaseCount = knowledgeBaseItems.length;
  /** 统计文档总数。 */
  const documentCount = knowledgeBaseItems.reduce(
    (totalCount, knowledgeBaseItem) => totalCount + knowledgeBaseItem.documentCount,
    0
  );
  /** 统计使用本地模型的知识库数量。 */
  const ollamaCount = knowledgeBaseItems.filter(
    (knowledgeBaseItem) => knowledgeBaseItem.defaultChatProvider === "ollama"
  ).length;
  /** 统计需要关注的索引状态数量。 */
  const attentionCount = knowledgeBaseItems.filter(
    (knowledgeBaseItem) => knowledgeBaseItem.latestIndexStatus !== "completed"
  ).length;

  return (
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">知识库管理</h1>
        <p className="hero-description">
          本页面用于查看知识库列表、文档规模、默认模型配置和当前索引状态，同时支持第一阶段所需的知识库创建与编辑能力。
        </p>
        <div className="summary-grid">
          <article className="metric-card">
            <span className="metric-label">知识库数量</span>
            <strong className="metric-value">{knowledgeBaseCount}</strong>
          </article>
          <article className="metric-card">
            <span className="metric-label">文档总量</span>
            <strong className="metric-value">{documentCount}</strong>
          </article>
          <article className="metric-card">
            <span className="metric-label">Ollama 知识库</span>
            <strong className="metric-value">{ollamaCount}</strong>
          </article>
          <article className="metric-card">
            <span className="metric-label">待关注索引</span>
            <strong className="metric-value">{attentionCount}</strong>
          </article>
        </div>
      </section>

      {(errorMessage || successMessage) && (
        <section className={`notice-card ${errorMessage ? "notice-card-error" : "notice-card-success"}`}>
          {errorMessage || successMessage}
        </section>
      )}

      <div className="management-layout">
        <section className="table-card">
          <div className="section-header">
            <h2>知识库列表</h2>
            <div className="inline-actions">
              <span className="section-badge">{isLoading ? "加载中" : "已接入真实接口"}</span>
              <button className="secondary-button" onClick={handleStartCreate} type="button">
                新建知识库
              </button>
            </div>
          </div>
          <div className="table-list">
            {isLoading ? (
              <div className="empty-state">正在加载知识库列表...</div>
            ) : knowledgeBaseItems.length === 0 ? (
              <div className="empty-state">当前还没有知识库，请先创建一个知识库。</div>
            ) : (
              knowledgeBaseItems.map((knowledgeBaseItem) => {
                /** 计算当前条目是否被选中。 */
                const isSelected = selectedKnowledgeBase?.id === knowledgeBaseItem.id;
                return (
                  <button
                    key={knowledgeBaseItem.id}
                    className={`table-row table-row-button ${isSelected ? "table-row-active" : ""}`}
                    onClick={() => handleSelectKnowledgeBase(knowledgeBaseItem)}
                    type="button"
                  >
                    <div>
                      <div className="row-title">{knowledgeBaseItem.name}</div>
                      <div className="row-muted">{knowledgeBaseItem.description || "暂无描述"}</div>
                      <div className="row-subline">编码：{knowledgeBaseItem.code}</div>
                    </div>
                    <div>
                      <div className="row-muted">默认模型</div>
                      <div>{knowledgeBaseItem.defaultChatProvider} / {knowledgeBaseItem.defaultChatModel}</div>
                    </div>
                    <div>
                      <div className="row-muted">文档数量 / 生效索引</div>
                      <div>{knowledgeBaseItem.documentCount} / v{knowledgeBaseItem.activeIndexVersion}</div>
                    </div>
                    <div>
                      <div className="row-muted">最近索引 / 更新时间</div>
                      <div>{knowledgeBaseItem.latestIndexStatus}</div>
                      <div className="row-subline">{knowledgeBaseItem.updatedAt || "暂无更新时间"}</div>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </section>

        <section className="panel-card">
          <div className="section-header">
            <h2>{selectedKnowledgeBase ? "编辑知识库" : "创建知识库"}</h2>
            <span className="section-badge">{selectedKnowledgeBase ? "编辑模式" : "新建模式"}</span>
          </div>
          <form className="form-grid" onSubmit={handleSubmit}>
            <label className="field-block">
              <span className="field-label">知识库名称</span>
              <input
                className="field-input"
                onChange={(event) => handleChangeField("name", event.target.value)}
                placeholder="例如：企业制度知识库"
                value={formValues.name}
              />
            </label>
            <label className="field-block">
              <span className="field-label">知识库编码</span>
              <input
                className="field-input"
                onChange={(event) => handleChangeField("code", event.target.value)}
                placeholder="例如：policy_kb"
                value={formValues.code}
              />
            </label>
            <label className="field-block field-block-full">
              <span className="field-label">描述信息</span>
              <textarea
                className="field-textarea"
                onChange={(event) => handleChangeField("description", event.target.value)}
                placeholder="描述知识库用途、覆盖范围和适用对象。"
                rows={4}
                value={formValues.description}
              />
            </label>
            <label className="field-block">
              <span className="field-label">生成 Provider</span>
              <select
                className="field-input"
                onChange={(event) => handleChangeField("defaultChatProvider", event.target.value)}
                value={formValues.defaultChatProvider}
              >
                <option value="ollama">ollama</option>
                <option value="cloud">cloud</option>
              </select>
            </label>
            <label className="field-block">
              <span className="field-label">生成模型</span>
              <input
                className="field-input"
                onChange={(event) => handleChangeField("defaultChatModel", event.target.value)}
                placeholder="例如：qwen3:8b / gpt-4.1-mini"
                value={formValues.defaultChatModel}
              />
            </label>
            <label className="field-block">
              <span className="field-label">Embedding Provider</span>
              <select
                className="field-input"
                onChange={(event) => handleChangeField("defaultEmbedProvider", event.target.value)}
                value={formValues.defaultEmbedProvider}
              >
                <option value="ollama">ollama</option>
                <option value="cloud">cloud</option>
              </select>
            </label>
            <label className="field-block">
              <span className="field-label">Embedding 模型</span>
              <input
                className="field-input"
                onChange={(event) => handleChangeField("defaultEmbedModel", event.target.value)}
                placeholder="例如：qwen3-embedding:4b"
                value={formValues.defaultEmbedModel}
              />
            </label>
            <div className="action-row">
              <button className="primary-button" disabled={isSubmitting} type="submit">
                {isSubmitting ? "保存中..." : selectedKnowledgeBase ? "保存更新" : "创建知识库"}
              </button>
              <button className="secondary-button" onClick={handleStartCreate} type="button">
                重置表单
              </button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
