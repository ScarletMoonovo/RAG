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
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">流式问答工作台</h1>
        <p className="hero-description">
          本页面已切到真实问答接口，支持知识库切换、阶段状态提示、回答增量渲染和引用来源展示，不再依赖本地模拟数据。
        </p>
      </section>

      {errorMessage && <section className="notice-card notice-card-error">{errorMessage}</section>}

      <div className="chat-layout">
        <section className="panel-card chat-card">
          <div className="section-header">
            <h2>提问配置</h2>
            <span className="section-badge">{isStreaming ? "流式进行中" : isLoading ? "初始化中" : "真实 SSE"}</span>
          </div>
          <form className="form-grid" onSubmit={handleSubmitQuestion}>
            <label className="field-block">
              <span className="field-label">知识库</span>
              <select
                className="field-input"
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
            <label className="field-block">
              <span className="field-label">Provider</span>
              <select
                className="field-input"
                disabled={isStreaming}
                onChange={(event) => setProviderName(event.target.value)}
                value={providerName}
              >
                <option value="ollama">ollama</option>
                <option value="cloud">cloud</option>
              </select>
            </label>
            <label className="field-block">
              <span className="field-label">生成模型</span>
              <input
                className="field-input"
                disabled={isStreaming}
                onChange={(event) => setModelName(event.target.value)}
                placeholder="例如：qwen3:8b"
                value={modelName}
              />
            </label>
            <label className="field-block">
              <span className="field-label">Top K</span>
              <input
                className="field-input"
                disabled={isStreaming}
                max={10}
                min={1}
                onChange={(event) => setTopKValue(Number(event.target.value) || 4)}
                type="number"
                value={topKValue}
              />
            </label>
            <label className="field-block field-block-full">
              <span className="field-label">问题内容</span>
              <textarea
                className="field-textarea"
                disabled={isStreaming}
                onChange={(event) => setQuestionText(event.target.value)}
                rows={5}
                value={questionText}
              />
            </label>
            <div className="example-chip-list field-block-full">
              {exampleQuestions.map((exampleQuestion) => (
                <button
                  key={exampleQuestion}
                  className="secondary-button example-chip"
                  disabled={isStreaming}
                  onClick={() => handleUseExampleQuestion(exampleQuestion)}
                  type="button"
                >
                  {exampleQuestion}
                </button>
              ))}
            </div>
            <div className="action-row field-block-full">
              <button className="primary-button" disabled={isStreaming || isLoading} type="submit">
                {isStreaming ? "回答中..." : "开始提问"}
              </button>
              <button
                className="secondary-button"
                disabled={!isStreaming}
                onClick={handleStopStreaming}
                type="button"
              >
                停止回答
              </button>
            </div>
          </form>

          <div className="chat-meta-grid">
            <article className="info-item">
              <span className="row-muted">当前知识库</span>
              <strong>{selectedKnowledgeBase?.name ?? "--"}</strong>
            </article>
            <article className="info-item">
              <span className="row-muted">阶段说明</span>
              <strong>{stageMessage}</strong>
            </article>
            <article className="info-item">
              <span className="row-muted">命中切片</span>
              <strong>{retrievedCount}</strong>
            </article>
            <article className="info-item">
              <span className="row-muted">最终模型</span>
              <strong>{completedPayload ? `${completedPayload.provider} / ${completedPayload.modelName}` : "--"}</strong>
            </article>
          </div>

          <div className="stream-box">{streamedAnswer || "提交问题后，这里会实时显示模型输出内容。"}</div>
        </section>

        <div className="page-stack">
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
