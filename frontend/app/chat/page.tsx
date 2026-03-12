"use client";

import type { FormEvent } from "react";
import { useEffect, useMemo, useRef, useState } from "react";

import { SourceList } from "@/components/chat/source-list";
import { StatusTimeline } from "@/components/chat/status-timeline";
import {
  fetchKnowledgeBases,
  streamChatAnswer,
  type AnswerSourceItem,
  type ChatCompletedEvent,
  type KnowledgeBaseItem
} from "@/lib/api";

import styles from "./page.module.css";

type StageKey = "retrieving" | "context_ready" | "generating" | "completed" | "failed";

/**
 * 展示真实流式问答页面。
 */
export default function ChatPage() {
  /** 保存知识库列表。 */
  const [knowledgeBaseItems, setKnowledgeBaseItems] = useState<KnowledgeBaseItem[]>([]);
  /** 保存当前选中的知识库编号。 */
  const [selectedKnowledgeBaseId, setSelectedKnowledgeBaseId] = useState<number | null>(null);
  /** 保存当前问题内容。 */
  const [questionText, setQuestionText] = useState("试用期员工请假需要经过哪些审批环节？");
  /** 保存当前使用的 Provider。 */
  const [providerName, setProviderName] = useState("ollama");
  /** 保存当前使用的模型名称。 */
  const [modelName, setModelName] = useState("qwen3:8b");
  /** 保存当前检索条数。 */
  const [topKValue, setTopKValue] = useState(4);
  /** 保存当前流式回答内容。 */
  const [streamedAnswer, setStreamedAnswer] = useState("");
  /** 保存当前激活阶段。 */
  const [activeStageKey, setActiveStageKey] = useState<StageKey>("retrieving");
  /** 保存当前阶段说明。 */
  const [stageMessage, setStageMessage] = useState("等待开始问答");
  /** 保存引用来源列表。 */
  const [sourceItems, setSourceItems] = useState<AnswerSourceItem[]>([]);
  /** 标记是否正在流式输出。 */
  const [isStreaming, setIsStreaming] = useState(false);
  /** 标记页面是否正在初始化。 */
  const [isLoading, setIsLoading] = useState(true);
  /** 保存最近一次命中数量。 */
  const [retrievedCount, setRetrievedCount] = useState(0);
  /** 保存最近一次完成事件。 */
  const [completedPayload, setCompletedPayload] = useState<ChatCompletedEvent | null>(null);
  /** 保存页面错误信息。 */
  const [errorMessage, setErrorMessage] = useState("");
  /** 保存当前流式控制器。 */
  const abortControllerRef = useRef<AbortController | null>(null);

  /**
   * 在页面加载时读取知识库列表。
   */
  useEffect(() => {
    void loadKnowledgeBases();
    return () => {
      // 在页面卸载时主动终止未完成的流式请求。
      abortControllerRef.current?.abort();
    };
  }, []);

  /**
   * 当知识库切换时同步默认模型配置。
   */
  useEffect(() => {
    if (selectedKnowledgeBaseId === null) {
      return;
    }
    // 根据当前知识库配置同步 Provider 与模型，便于直接发起问答。
    const selectedKnowledgeBase = knowledgeBaseItems.find(
      (knowledgeBaseItem) => knowledgeBaseItem.id === selectedKnowledgeBaseId
    );
    if (!selectedKnowledgeBase) {
      return;
    }
    setProviderName(selectedKnowledgeBase.defaultChatProvider);
    setModelName(selectedKnowledgeBase.defaultChatModel);
  }, [knowledgeBaseItems, selectedKnowledgeBaseId]);

  /**
   * 加载知识库列表并初始化默认选择。
   */
  async function loadKnowledgeBases() {
    // 进入初始化加载态。
    setIsLoading(true);
    setErrorMessage("");
    try {
      // 请求知识库列表，供问答页切换上下文使用。
      const nextKnowledgeBaseItems = await fetchKnowledgeBases();
      setKnowledgeBaseItems(nextKnowledgeBaseItems);
      setSelectedKnowledgeBaseId(nextKnowledgeBaseItems[0]?.id ?? null);
    } catch (error) {
      // 统一收口接口错误，便于页面直接提示。
      setErrorMessage(error instanceof Error ? error.message : "知识库列表加载失败");
    } finally {
      // 结束初始化加载态。
      setIsLoading(false);
    }
  }

  /**
   * 发起真实流式问答请求。
   */
  async function handleSubmitQuestion(event: FormEvent<HTMLFormElement>) {
    // 阻止表单默认提交行为，改由异步流处理。
    event.preventDefault();
    if (selectedKnowledgeBaseId === null) {
      setErrorMessage("当前没有可用知识库，请先创建知识库或检查接口状态");
      return;
    }
    // 若已有未完成的流式请求，先主动终止旧请求。
    abortControllerRef.current?.abort();
    /** 保存本次流式请求控制器。 */
    const nextAbortController = new AbortController();
    abortControllerRef.current = nextAbortController;

    // 重置当前页面状态，确保每次问答从干净状态开始。
    setIsStreaming(true);
    setErrorMessage("");
    setStreamedAnswer("");
    setSourceItems([]);
    setRetrievedCount(0);
    setCompletedPayload(null);
    setActiveStageKey("retrieving");
    setStageMessage("正在检索知识库");

    try {
      // 调用真实 SSE 接口，并消费状态、分片和完成事件。
      await streamChatAnswer(
        {
          knowledgeBaseId: selectedKnowledgeBaseId,
          question: questionText,
          provider: providerName,
          modelName,
          topK: topKValue
        },
        {
          onStatus: (statusEvent) => {
            // 根据后端阶段事件更新当前时间线和状态文案。
            setActiveStageKey(normalizeStageKey(statusEvent.stage));
            setStageMessage(statusEvent.message);
          },
          onChunk: (chunkContent) => {
            // 将回答分片按顺序拼接到当前输出区域。
            setStreamedAnswer((previousValue) => `${previousValue}${chunkContent}`);
          },
          onCompleted: (completedEvent) => {
            // 在完成事件到达后，补齐最终状态、来源和命中信息。
            setActiveStageKey("completed");
            setStageMessage("回答完成");
            setRetrievedCount(completedEvent.retrievedCount);
            setSourceItems(completedEvent.sources);
            setCompletedPayload(completedEvent);
            if (completedEvent.answer) {
              setStreamedAnswer(completedEvent.answer);
            }
          },
          onError: (streamErrorEvent) => {
            // 当后端主动返回错误事件时，转入失败态并展示错误说明。
            setActiveStageKey("failed");
            setStageMessage("回答失败");
            setErrorMessage(streamErrorEvent.message);
          }
        },
        nextAbortController.signal
      );
    } catch (error) {
      // 对用户主动停止的场景做单独提示，避免误判为系统异常。
      if (error instanceof DOMException && error.name === "AbortError") {
        setStageMessage("已停止当前回答");
      } else {
        setActiveStageKey("failed");
        setStageMessage("回答失败");
        setErrorMessage(error instanceof Error ? error.message : "流式问答失败");
      }
    } finally {
      // 无论成功与否都结束流式状态，并释放控制器引用。
      setIsStreaming(false);
      abortControllerRef.current = null;
    }
  }

  /**
   * 停止当前流式输出。
   */
  function handleStopStreaming() {
    // 主动中断当前流式请求，供用户及时停止输出。
    abortControllerRef.current?.abort();
    setIsStreaming(false);
  }

  /**
   * 切换预置问题。
   */
  function handleUseExampleQuestion(nextQuestionText: string) {
    // 直接替换输入框问题内容，方便演示不同问答场景。
    setQuestionText(nextQuestionText);
  }

  /** 计算当前选中的知识库对象。 */
  const selectedKnowledgeBase =
    knowledgeBaseItems.find((knowledgeBaseItem) => knowledgeBaseItem.id === selectedKnowledgeBaseId) ?? null;
  /** 定义预置问题列表。 */
  const exampleQuestions = [
    "试用期员工请假需要经过哪些审批环节？",
    "员工入职资料需要在什么时间节点前完成提交？",
    "采购审批流程中，金额超过 10 万时需要谁审批？"
  ];
  /** 定义工作台使用原则。 */
  const workspaceTips = [
    "先明确当前知识库与模型，再发起提问，避免把效果问题误判为检索问题。",
    "将阶段时间线和引用来源固定在右侧，便于在长回答时保持全局感知。",
    "把最终模型、命中切片和阶段说明显式展示，方便追踪回答质量。"
  ];
  /** 定义阶段顺序。 */
  const stageOrder: StageKey[] = ["retrieving", "context_ready", "generating", "completed", "failed"];
  /** 构造阶段展示项。 */
  const stageItems = useMemo(() => {
    return [
      { key: "retrieving", label: "正在检索知识库" },
      { key: "context_ready", label: "正在整理上下文" },
      { key: "generating", label: "正在生成回答" },
      { key: "completed", label: "回答完成" },
      { key: "failed", label: "回答失败" }
    ].map((stageItem) => {
      /** 计算当前阶段索引。 */
      const currentStageIndex = stageOrder.indexOf(activeStageKey);
      /** 计算条目阶段索引。 */
      const itemStageIndex = stageOrder.indexOf(stageItem.key as StageKey);
      /** 计算当前阶段是否激活。 */
      const isActive = stageItem.key === activeStageKey;
      /** 计算当前阶段是否已完成。 */
      const isCompleted = activeStageKey !== "failed" && itemStageIndex < currentStageIndex;
      return {
        ...stageItem,
        active: isActive,
        completed: isCompleted
      };
    });
  }, [activeStageKey]);

  return (
    <div className={styles.pageStack}>
      <section className={`${styles.heroCard} ${styles.heroCardEmphasis}`}>
        <div className={styles.heroSplit}>
          <div>
            <span className={styles.sectionKicker}>验证工作台</span>
            <h1 className={styles.heroTitle}>流式问答工作台</h1>
            <p className={styles.heroDescription}>
              本页面已切到真实问答接口，支持知识库切换、阶段状态提示、回答增量渲染和引用来源展示，不再依赖本地模拟数据。
            </p>
          </div>
          <article className={styles.highlightCard}>
            <span className={styles.highlightLabel}>界面策略</span>
            <strong className={styles.highlightTitle}>把状态与内容同时留在用户视线里</strong>
            <p className={styles.highlightDescription}>
              问答页最容易出现的问题是“只看到回答，看不到链路”。因此这里把配置、阶段、来源与输出拆成稳定区块，减少认知跳转。
            </p>
          </article>
        </div>
      </section>

      <section className={`${styles.cardGrid} ${styles.cardGrid3}`}>
        {workspaceTips.map((workspaceTip) => (
          <article key={workspaceTip} className={styles.infoCard}>
            <span className={styles.sectionKicker}>使用原则</span>
            <p>{workspaceTip}</p>
          </article>
        ))}
      </section>

      <section className={`${styles.heroCard} ${styles.heroCardSubtle}`}>
        <div className={styles.summaryGrid}>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>当前知识库</span>
            <strong className={`${styles.metricValue} ${styles.metricValueSm}`}>{selectedKnowledgeBase?.name ?? "--"}</strong>
            <p className={styles.metricNote}>决定检索上下文与默认模型配置。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>阶段说明</span>
            <strong className={`${styles.metricValue} ${styles.metricValueSm}`}>{stageMessage}</strong>
            <p className={styles.metricNote}>根据后端事件实时同步当前执行阶段。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>命中切片</span>
            <strong className={styles.metricValue}>{retrievedCount}</strong>
            <p className={styles.metricNote}>完成事件返回的当前回答检索命中数量。</p>
          </article>
          <article className={styles.metricCard}>
            <span className={styles.metricLabel}>最终模型</span>
            <strong className={`${styles.metricValue} ${styles.metricValueSm}`}>
              {completedPayload ? `${completedPayload.provider} / ${completedPayload.modelName}` : "--"}
            </strong>
            <p className={styles.metricNote}>用于本轮最终回答生成的实际模型。</p>
          </article>
        </div>
      </section>

      {errorMessage && <section className={`${styles.noticeCard} ${styles.noticeCardError}`}>{errorMessage}</section>}

      <div className={styles.chatLayout}>
        <section className={`${styles.panelCard} ${styles.chatCard}`}>
          <div className={styles.sectionHeader}>
            <h2>提问配置</h2>
            <span className={styles.sectionBadge}>{isStreaming ? "流式进行中" : isLoading ? "初始化中" : "真实 SSE"}</span>
          </div>
          <form className={styles.formGrid} onSubmit={handleSubmitQuestion}>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>知识库</span>
              <select
                className={styles.fieldInput}
                disabled={isLoading || isStreaming}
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
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>Provider</span>
              <select
                className={styles.fieldInput}
                disabled={isStreaming}
                onChange={(event) => setProviderName(event.target.value)}
                value={providerName}
              >
                <option value="ollama">ollama</option>
                <option value="cloud">cloud</option>
              </select>
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>生成模型</span>
              <input
                className={styles.fieldInput}
                disabled={isStreaming}
                onChange={(event) => setModelName(event.target.value)}
                placeholder="例如：qwen3:8b"
                value={modelName}
              />
            </label>
            <label className={styles.fieldBlock}>
              <span className={styles.fieldLabel}>Top K</span>
              <input
                className={styles.fieldInput}
                disabled={isStreaming}
                max={10}
                min={1}
                onChange={(event) => setTopKValue(Number(event.target.value) || 4)}
                type="number"
                value={topKValue}
              />
            </label>
            <label className={`${styles.fieldBlock} ${styles.fieldBlockFull}`}>
              <span className={styles.fieldLabel}>问题内容</span>
              <textarea
                className={styles.fieldTextarea}
                disabled={isStreaming}
                onChange={(event) => setQuestionText(event.target.value)}
                rows={5}
                value={questionText}
              />
            </label>
            <div className={`${styles.exampleChipList} ${styles.fieldBlockFull}`}>
              {exampleQuestions.map((exampleQuestion) => (
                <button
                  key={exampleQuestion}
                  className={`${styles.secondaryButton} ${styles.exampleChip}`}
                  disabled={isStreaming}
                  onClick={() => handleUseExampleQuestion(exampleQuestion)}
                  type="button"
                >
                  {exampleQuestion}
                </button>
              ))}
            </div>
            <div className={`${styles.actionRow} ${styles.fieldBlockFull}`}>
              <button className={styles.primaryButton} disabled={isStreaming || isLoading} type="submit">
                {isStreaming ? "回答中..." : "开始提问"}
              </button>
              <button
                className={styles.secondaryButton}
                disabled={!isStreaming}
                onClick={handleStopStreaming}
                type="button"
              >
                停止回答
              </button>
            </div>
          </form>
          <div className={styles.streamBox}>
            <div className={styles.streamBoxHeader}>
              <span className={styles.sectionKicker}>实时输出</span>
              <span className={styles.rowMuted}>{isStreaming ? "正在持续接收模型分片" : "等待新的问答请求"}</span>
            </div>
            <div>{streamedAnswer || "提交问题后，这里会实时显示模型输出内容。"}</div>
          </div>
        </section>

        <div className={styles.pageStack}>
          <StatusTimeline items={stageItems} />
          <SourceList sources={sourceItems} />
        </div>
      </div>
    </div>
  );
}

/**
 * 将后端阶段名称收敛为前端阶段键。
 */
function normalizeStageKey(stageValue: string): StageKey {
  // 对后端传回的阶段名做兜底转换，避免前端时间线异常。
  if (
    stageValue === "retrieving" ||
    stageValue === "context_ready" ||
    stageValue === "generating" ||
    stageValue === "completed" ||
    stageValue === "failed"
  ) {
    return stageValue;
  }
  return "failed";
}
