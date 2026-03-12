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

import styles from "./page.module.css";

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
  /** 定义当前页面的治理提示。 */
  const governanceTips = [
    "优先统一知识库命名与编码规范，避免后续导入链路出现歧义。",
    "把默认生成模型和向量模型显式展示出来，便于排查检索效果波动。",
    "将索引状态与更新时间放在列表第一屏，降低运营人员的观察成本。"
  ];

  return (
    <div className={styles.pageStack}>
      <section className={`${styles.heroCard} ${styles.heroCardEmphasis}`}>
        <div className={styles.heroSplit}>
          <div>
            <span className={styles.sectionKicker}>治理中心</span>
            <h1 className={styles.heroTitle}>知识库管理</h1>
            <p className={styles.heroDescription}>
              本页面用于查看知识库列表、文档规模、默认模型配置和当前索引状态，同时支持第一阶段所需的知识库创建与编辑能力。
            </p>
          </div>
          <article className={styles.highlightCard}>
            <span className={styles.highlightLabel}>设计目标</span>
            <strong className={styles.highlightTitle}>先看健康度，再进入编辑动作</strong>
            <p className={styles.highlightDescription}>
              这页的主要任务不是展示字段，而是帮助你快速判断哪个知识库需要关注、哪个配置会影响问答效果。
            </p>
          </article>
        </div>
        <div className={styles.summaryGrid}>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>知识库数量</span>
            <strong className={styles.metricValue}>{knowledgeBaseCount}</strong>
            <p className={styles.metricNote}>当前已建立的知识域数量。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>文档总量</span>
            <strong className={styles.metricValue}>{documentCount}</strong>
            <p className={styles.metricNote}>所有知识库累计纳管的文档数。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>Ollama 知识库</span>
            <strong className={styles.metricValue}>{ollamaCount}</strong>
            <p className={styles.metricNote}>采用本地模型 Provider 的知识库数量。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>待关注索引</span>
            <strong className={styles.metricValue}>{attentionCount}</strong>
            <p className={styles.metricNote}>最近索引状态未完成的知识库数量。</p>
          </article>
        </div>
      </section>

      <section className={`${styles.cardGrid} ${styles.cardGrid3}`}>
        {governanceTips.map((governanceTip) => (
          <article key={governanceTip} className={styles.infoCard}>
            <span className={styles.sectionKicker}>治理提示</span>
            <p>{governanceTip}</p>
          </article>
        ))}
      </section>

      {(errorMessage || successMessage) && (
        <section className={`${styles.noticeCard} ${errorMessage ? styles.noticeCardError : styles.noticeCardSuccess}`}>
          {errorMessage || successMessage}
        </section>
      )}

      <div className={styles.managementLayout}>
        <section className={styles.tableCard}>
          <div className={styles.sectionHeader}>
            <h2>知识库列表</h2>
            <div className={styles.inlineActions}>
              <span className={styles.sectionBadge}>{isLoading ? "加载中" : "已接入真实接口"}</span>
              <button className={styles.secondaryButton} onClick={handleStartCreate} type="button">
                新建知识库
              </button>
            </div>
          </div>
          <div className={styles.tableList}>
            {isLoading ? (
              <div className={styles.emptyState}>正在加载知识库列表...</div>
            ) : knowledgeBaseItems.length === 0 ? (
              <div className={styles.emptyState}>当前还没有知识库，请先创建一个知识库。</div>
            ) : (
              knowledgeBaseItems.map((knowledgeBaseItem) => {
                /** 计算当前条目是否被选中。 */
                const isSelected = selectedKnowledgeBase?.id === knowledgeBaseItem.id;
                return (
                  <button
                    key={knowledgeBaseItem.id}
                    className={`${styles.tableRow} ${styles.tableRowButton} ${isSelected ? styles.tableRowActive : ""}`}
                    onClick={() => handleSelectKnowledgeBase(knowledgeBaseItem)}
                    type="button"
                  >
                    <div>
                      <div className={styles.rowTitle}>{knowledgeBaseItem.name}</div>
                      <div className={styles.rowMuted}>{knowledgeBaseItem.description || "暂无描述"}</div>
                      <div className={styles.rowSubline}>编码：{knowledgeBaseItem.code}</div>
                    </div>
                    <div>
                      <div className={styles.rowMuted}>默认模型</div>
                      <div>{knowledgeBaseItem.defaultChatProvider} / {knowledgeBaseItem.defaultChatModel}</div>
                    </div>
                    <div>
                      <div className={styles.rowMuted}>文档数量 / 生效索引</div>
                      <div>{knowledgeBaseItem.documentCount} / v{knowledgeBaseItem.activeIndexVersion}</div>
                    </div>
                    <div>
                      <div className={styles.rowMuted}>最近索引 / 更新时间</div>
                      <div>{knowledgeBaseItem.latestIndexStatus}</div>
                      <div className={styles.rowSubline}>{knowledgeBaseItem.updatedAt || "暂无更新时间"}</div>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </section>

        <section className={styles.panelCard}>
          <div className={styles.sectionHeader}>
            <h2>{selectedKnowledgeBase ? "编辑知识库" : "创建知识库"}</h2>
            <span className={styles.sectionBadge}>{selectedKnowledgeBase ? "编辑模式" : "新建模式"}</span>
          </div>
          <form className={styles.formGrid} onSubmit={handleSubmit}>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>知识库名称</span>
              <input
                className={styles.fieldInput}
                onChange={(event) => handleChangeField("name", event.target.value)}
                placeholder="例如：企业制度知识库"
                value={formValues.name}
              />
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>知识库编码</span>
              <input
                className={styles.fieldInput}
                onChange={(event) => handleChangeField("code", event.target.value)}
                placeholder="例如：policy_kb"
                value={formValues.code}
              />
            </label>
            <label className={`${styles.fieldBlock} ${styles.fieldBlockFull}`}>
              <span className={styles.fieldLabel}>描述信息</span>
              <textarea
                className={styles.fieldTextarea}
                onChange={(event) => handleChangeField("description", event.target.value)}
                placeholder="描述知识库用途、覆盖范围和适用对象。"
                rows={4}
                value={formValues.description}
              />
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>生成 Provider</span>
              <select
                className={styles.fieldInput}
                onChange={(event) => handleChangeField("defaultChatProvider", event.target.value)}
                value={formValues.defaultChatProvider}
              >
                <option value="ollama">ollama</option>
                <option value="cloud">cloud</option>
              </select>
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>生成模型</span>
              <input
                className={styles.fieldInput}
                onChange={(event) => handleChangeField("defaultChatModel", event.target.value)}
                placeholder="例如：qwen3:8b / gpt-4.1-mini"
                value={formValues.defaultChatModel}
              />
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>Embedding Provider</span>
              <select
                className={styles.fieldInput}
                onChange={(event) => handleChangeField("defaultEmbedProvider", event.target.value)}
                value={formValues.defaultEmbedProvider}
              >
                <option value="ollama">ollama</option>
                <option value="cloud">cloud</option>
              </select>
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>Embedding 模型</span>
              <input
                className={styles.fieldInput}
                onChange={(event) => handleChangeField("defaultEmbedModel", event.target.value)}
                placeholder="例如：qwen3-embedding:4b"
                value={formValues.defaultEmbedModel}
              />
            </label>
            <div className={styles.actionRow}>
              <button className={styles.primaryButton} disabled={isSubmitting} type="submit">
                {isSubmitting ? "保存中..." : selectedKnowledgeBase ? "保存更新" : "创建知识库"}
              </button>
              <button className={styles.secondaryButton} onClick={handleStartCreate} type="button">
                重置表单
              </button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
