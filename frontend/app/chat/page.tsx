"use client";

import { startTransition, useState } from "react";

import { SourceList } from "@/components/chat/source-list";
import { StatusTimeline } from "@/components/chat/status-timeline";
import { sourceItems } from "@/lib/mock-data";

type StageKey = "retrieving" | "context_ready" | "generating" | "completed";

/**
 * 展示流式问答页面骨架，并模拟第一阶段所需的状态提示体验。
 */
export default function ChatPage() {
  /** 记录当前问题内容。 */
  const [questionText, setQuestionText] = useState("试用期员工请假需要经过哪些审批环节？");
  /** 记录当前流式回答内容。 */
  const [streamedAnswer, setStreamedAnswer] = useState("");
  /** 记录当前阶段键值。 */
  const [activeStageKey, setActiveStageKey] = useState<StageKey>("retrieving");
  /** 标记是否正在模拟问答。 */
  const [isStreaming, setIsStreaming] = useState(false);

  /** 构造阶段展示项。 */
  const stageItems = [
    { key: "retrieving", label: "正在检索知识库" },
    { key: "context_ready", label: "正在整理上下文" },
    { key: "generating", label: "正在生成回答" },
    { key: "completed", label: "回答完成" }
  ].map((stageItem) => {
    /** 计算当前阶段是否激活。 */
    const isActive = stageItem.key === activeStageKey;
    /** 计算当前阶段是否已完成。 */
    const isCompleted = ["retrieving", "context_ready", "generating", "completed"].indexOf(stageItem.key) <
      ["retrieving", "context_ready", "generating", "completed"].indexOf(activeStageKey) || activeStageKey === "completed";
    return {
      ...stageItem,
      active: isActive,
      completed: isCompleted
    };
  });

  /**
   * 模拟流式问答过程，后续会替换为真实 SSE 消费逻辑。
   */
  const handleStartDemo = async () => {
    // 重置当前状态，确保每次演示都从初始阶段开始。
    setIsStreaming(true);
    setStreamedAnswer("");
    setActiveStageKey("retrieving");

    // 顺序推进状态提示，模拟检索和生成过程。
    await wait(400);
    startTransition(() => setActiveStageKey("context_ready"));
    await wait(450);
    startTransition(() => setActiveStageKey("generating"));

    // 按分片写入回答，模拟流式 token 输出。
    const answerChunks = [
      "根据当前演示知识库内容，",
      "试用期员工请假需要先提交请假申请，",
      "再由直属上级与人力资源共同确认，",
      "审批完成后方可生效。"
    ];
    for (const answerChunk of answerChunks) {
      await wait(220);
      startTransition(() => setStreamedAnswer((previousValue) => `${previousValue}${answerChunk}`));
    }

    // 在输出结束后切换到完成状态。
    startTransition(() => setActiveStageKey("completed"));
    setIsStreaming(false);
  };

  return (
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">流式问答工作台</h1>
        <p className="hero-description">
          本页面用于承载第一阶段的流式问答展示，重点验证阶段状态提示、回答增量渲染和引用来源展示结构。
        </p>
      </section>

      <div className="chat-layout">
        <section className="panel-card chat-card">
          <div className="section-header">
            <h2>问答演示</h2>
            <span className="section-badge">{isStreaming ? "流式进行中" : "可演示"}</span>
          </div>
          <p className="chat-question">问题：{questionText}</p>
          <div className="stream-box">{streamedAnswer || "点击下方按钮，开始模拟流式问答输出。"}</div>
          <div className="action-row">
            <button className="primary-button" onClick={handleStartDemo} type="button">
              开始流式演示
            </button>
            <button
              className="secondary-button"
              onClick={() => setQuestionText("员工入职资料需要在什么时间节点前完成提交？")}
              type="button"
            >
              切换问题
            </button>
          </div>
        </section>

        <div className="page-stack">
          <StatusTimeline items={stageItems} />
          <SourceList sources={[...sourceItems]} />
        </div>
      </div>
    </div>
  );
}

/**
 * 提供简单的等待工具函数，方便模拟异步问答过程。
 */
function wait(durationMs: number) {
  return new Promise<void>((resolve) => {
    window.setTimeout(resolve, durationMs);
  });
}
