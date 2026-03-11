"use client";

/**
 * 定义前端统一接口响应结构。
 */
type ApiResponse<TData> = {
  code: string;
  message: string;
  data: TData;
};

/**
 * 定义知识库列表响应结构。
 */
type KnowledgeBaseListResponse = {
  items: BackendKnowledgeBaseItem[];
};

/**
 * 定义后端知识库项结构。
 */
type BackendKnowledgeBaseItem = {
  id: number;
  name: string;
  code: string;
  description: string;
  status: string;
  default_chat_provider: string;
  default_chat_model: string;
  default_embed_provider: string;
  default_embed_model: string;
  active_index_version: number;
  document_count: number;
  latest_index_status: string;
  updated_at: string;
};

/**
 * 定义前端知识库项结构。
 */
export type KnowledgeBaseItem = {
  id: number;
  name: string;
  code: string;
  description: string;
  status: string;
  defaultChatProvider: string;
  defaultChatModel: string;
  defaultEmbedProvider: string;
  defaultEmbedModel: string;
  activeIndexVersion: number;
  documentCount: number;
  latestIndexStatus: string;
  updatedAt: string;
};

/**
 * 定义知识库表单结构。
 */
export type KnowledgeBaseFormValues = {
  name: string;
  code: string;
  description: string;
  defaultChatProvider: string;
  defaultChatModel: string;
  defaultEmbedProvider: string;
  defaultEmbedModel: string;
};

/**
 * 定义后端文档列表响应结构。
 */
type DocumentListResponse = {
  items: BackendDocumentItem[];
};

/**
 * 定义后端文档项结构。
 */
type BackendDocumentItem = {
  id: number;
  knowledge_base_id: number;
  title: string;
  parse_status: string;
  index_status: string;
  chunk_count: number;
  updated_at: string;
  source_type: string;
  source_uri: string | null;
  active_index_version: number | null;
};

/**
 * 定义前端文档项结构。
 */
export type DocumentItem = {
  id: number;
  knowledgeBaseId: number;
  title: string;
  parseStatus: string;
  indexStatus: string;
  chunkCount: number;
  updatedAt: string;
  sourceType: string;
  sourceUri: string | null;
  activeIndexVersion: number | null;
};

/**
 * 定义后端索引任务结构。
 */
type BackendIndexTaskItem = {
  id: number;
  status: string;
  index_version: number;
  embedding_provider: string;
  embedding_model: string;
  chunk_count: number;
  error_message: string | null;
};

/**
 * 定义前端索引任务结构。
 */
export type IndexTaskItem = {
  id: number;
  status: string;
  indexVersion: number;
  embeddingProvider: string;
  embeddingModel: string;
  chunkCount: number;
  errorMessage: string | null;
};

/**
 * 定义后端文档上传响应结构。
 */
type BackendDocumentUploadResponse = {
  document: BackendDocumentItem;
  index_task: BackendIndexTaskItem;
};

/**
 * 定义前端文档上传响应结构。
 */
export type DocumentUploadResponse = {
  document: DocumentItem;
  indexTask: IndexTaskItem;
};

/**
 * 定义前端引用来源结构。
 */
export type AnswerSourceItem = {
  documentTitle: string;
  pageNo: number;
  snippet: string;
};

/**
 * 定义问答请求结构。
 */
export type ChatRequestPayload = {
  knowledgeBaseId: number;
  question: string;
  provider: string;
  modelName?: string;
  topK: number;
};

/**
 * 定义阶段状态事件结构。
 */
export type ChatStatusEvent = {
  stage: string;
  message: string;
};

/**
 * 定义完成事件结构。
 */
export type ChatCompletedEvent = {
  stage: string;
  provider: string;
  modelName: string;
  retrievedCount: number;
  sources: AnswerSourceItem[];
  answer?: string;
};

/**
 * 定义错误事件结构。
 */
export type ChatErrorEvent = {
  stage: string;
  message: string;
};

/**
 * 定义流式问答回调结构。
 */
type StreamChatHandlers = {
  onStatus?: (event: ChatStatusEvent) => void;
  onChunk?: (content: string) => void;
  onCompleted?: (event: ChatCompletedEvent) => void;
  onError?: (event: ChatErrorEvent) => void;
};

/**
 * 返回当前 API 基础地址。
 */
function getApiBaseUrl() {
  // 优先读取本地环境变量，未配置时回退到开发默认值。
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";
}

/**
 * 发送统一接口请求。
 */
async function requestJson<TData>(path: string, init?: RequestInit): Promise<TData> {
  // 拼接请求地址，统一收敛接口前缀。
  const requestUrl = `${getApiBaseUrl()}${path}`;
  // 发送请求并等待后端响应。
  const response = await fetch(requestUrl, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });
  // 尝试读取统一响应体，便于后续做错误提示。
  const responsePayload = (await response.json()) as ApiResponse<TData> | { message?: string };
  if (!response.ok) {
    // 当后端返回错误状态时，优先展示业务错误消息。
    const errorMessage = "message" in responsePayload && responsePayload.message ? responsePayload.message : "请求失败";
    throw new Error(errorMessage);
  }
  return (responsePayload as ApiResponse<TData>).data;
}

/**
 * 获取知识库列表。
 */
export async function fetchKnowledgeBases(): Promise<KnowledgeBaseItem[]> {
  // 请求知识库列表接口，并将响应字段映射为前端命名。
  const responsePayload = await requestJson<KnowledgeBaseListResponse>("/knowledge-bases");
  return responsePayload.items.map(mapKnowledgeBaseItem);
}

/**
 * 创建知识库。
 */
export async function createKnowledgeBase(payload: KnowledgeBaseFormValues): Promise<KnowledgeBaseItem> {
  // 按后端约定组织下划线命名的请求体。
  const requestBody = JSON.stringify({
    name: payload.name,
    code: payload.code,
    description: payload.description,
    default_chat_provider: payload.defaultChatProvider,
    default_chat_model: payload.defaultChatModel,
    default_embed_provider: payload.defaultEmbedProvider,
    default_embed_model: payload.defaultEmbedModel
  });
  const responsePayload = await requestJson<BackendKnowledgeBaseItem>("/knowledge-bases", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: requestBody
  });
  return mapKnowledgeBaseItem(responsePayload);
}

/**
 * 更新知识库。
 */
export async function updateKnowledgeBase(
  knowledgeBaseId: number,
  payload: KnowledgeBaseFormValues
): Promise<KnowledgeBaseItem> {
  // 按后端约定组织下划线命名的请求体。
  const requestBody = JSON.stringify({
    name: payload.name,
    code: payload.code,
    description: payload.description,
    default_chat_provider: payload.defaultChatProvider,
    default_chat_model: payload.defaultChatModel,
    default_embed_provider: payload.defaultEmbedProvider,
    default_embed_model: payload.defaultEmbedModel
  });
  const responsePayload = await requestJson<BackendKnowledgeBaseItem>(`/knowledge-bases/${knowledgeBaseId}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json"
    },
    body: requestBody
  });
  return mapKnowledgeBaseItem(responsePayload);
}

/**
 * 获取指定知识库的文档列表。
 */
export async function fetchDocuments(knowledgeBaseId: number): Promise<DocumentItem[]> {
  // 使用知识库编号查询文档列表，并做字段命名转换。
  const responsePayload = await requestJson<DocumentListResponse>(`/documents?knowledge_base_id=${knowledgeBaseId}`);
  return responsePayload.items.map(mapDocumentItem);
}

/**
 * 上传文档并触发索引。
 */
export async function uploadDocument(
  knowledgeBaseId: number,
  file: File
): Promise<DocumentUploadResponse> {
  // 构造表单数据，沿用后端上传接口约定。
  const formData = new FormData();
  formData.append("knowledge_base_id", String(knowledgeBaseId));
  formData.append("file", file);
  const responsePayload = await requestJson<BackendDocumentUploadResponse>("/documents/upload", {
    method: "POST",
    body: formData
  });
  return {
    document: mapDocumentItem(responsePayload.document),
    indexTask: mapIndexTaskItem(responsePayload.index_task)
  };
}

/**
 * 触发文档所属知识库重建索引。
 */
export async function reindexDocument(documentId: number): Promise<IndexTaskItem> {
  // 调用重建索引接口，并将索引任务字段映射为前端命名。
  const responsePayload = await requestJson<BackendIndexTaskItem>(`/documents/${documentId}/reindex`, {
    method: "POST"
  });
  return mapIndexTaskItem(responsePayload);
}

/**
 * 执行流式问答请求。
 */
export async function streamChatAnswer(
  payload: ChatRequestPayload,
  handlers: StreamChatHandlers,
  signal?: AbortSignal
): Promise<void> {
  // 按后端接口约定组织问答请求体。
  const requestBody = JSON.stringify({
    knowledge_base_id: payload.knowledgeBaseId,
    question: payload.question,
    provider: payload.provider,
    model_name: payload.modelName,
    top_k: payload.topK
  });
  // 发送流式问答请求，并声明期望接收 SSE 响应。
  const response = await fetch(`${getApiBaseUrl()}/chat/query-stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream"
    },
    body: requestBody,
    cache: "no-store",
    signal
  });
  if (!response.ok) {
    // 当流式接口直接返回错误状态码时，尽量读取错误文本。
    const errorText = await response.text();
    throw new Error(errorText || "流式问答请求失败");
  }
  if (response.body === null) {
    // 当浏览器未返回可读流时，直接抛出错误避免页面假死。
    throw new Error("当前环境不支持流式响应读取");
  }

  // 逐块读取 SSE 响应体。
  const reader = response.body.getReader();
  /** 保存流式文本解码器。 */
  const decoder = new TextDecoder("utf-8");
  /** 保存尚未解析完成的缓冲文本。 */
  let pendingText = "";

  while (true) {
    // 读取下一个响应块。
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    // 将当前块拼接到缓冲区，并按事件分隔符拆分。
    pendingText += decoder.decode(value, { stream: true });
    const eventBlocks = pendingText.split("\n\n");
    pendingText = eventBlocks.pop() ?? "";
    for (const eventBlock of eventBlocks) {
      // 对每个完整事件块执行解析和分发。
      const parsedEvent = parseSseEvent(eventBlock);
      if (parsedEvent === null) {
        continue;
      }
      dispatchSseEvent(parsedEvent.eventName, parsedEvent.data, handlers);
    }
  }

  // 在流结束时尝试解析最后残留的事件块。
  if (pendingText.trim()) {
    const parsedEvent = parseSseEvent(pendingText);
    if (parsedEvent !== null) {
      dispatchSseEvent(parsedEvent.eventName, parsedEvent.data, handlers);
    }
  }
}

/**
 * 将后端知识库项映射为前端结构。
 */
function mapKnowledgeBaseItem(item: BackendKnowledgeBaseItem): KnowledgeBaseItem {
  // 将后端下划线字段映射为前端小驼峰字段。
  return {
    id: item.id,
    name: item.name,
    code: item.code,
    description: item.description,
    status: item.status,
    defaultChatProvider: item.default_chat_provider,
    defaultChatModel: item.default_chat_model,
    defaultEmbedProvider: item.default_embed_provider,
    defaultEmbedModel: item.default_embed_model,
    activeIndexVersion: item.active_index_version,
    documentCount: item.document_count,
    latestIndexStatus: item.latest_index_status,
    updatedAt: item.updated_at
  };
}

/**
 * 将后端文档项映射为前端结构。
 */
function mapDocumentItem(item: BackendDocumentItem): DocumentItem {
  // 将后端下划线字段映射为前端小驼峰字段。
  return {
    id: item.id,
    knowledgeBaseId: item.knowledge_base_id,
    title: item.title,
    parseStatus: item.parse_status,
    indexStatus: item.index_status,
    chunkCount: item.chunk_count,
    updatedAt: item.updated_at,
    sourceType: item.source_type,
    sourceUri: item.source_uri,
    activeIndexVersion: item.active_index_version
  };
}

/**
 * 将后端索引任务映射为前端结构。
 */
function mapIndexTaskItem(item: BackendIndexTaskItem): IndexTaskItem {
  // 将后端下划线字段映射为前端小驼峰字段。
  return {
    id: item.id,
    status: item.status,
    indexVersion: item.index_version,
    embeddingProvider: item.embedding_provider,
    embeddingModel: item.embedding_model,
    chunkCount: item.chunk_count,
    errorMessage: item.error_message
  };
}

/**
 * 解析单个 SSE 事件块。
 */
function parseSseEvent(eventBlock: string): { eventName: string; data: unknown } | null {
  // 逐行拆分事件块，提取事件名和数据体。
  const eventLines = eventBlock.split("\n");
  /** 保存事件名称。 */
  let eventName = "";
  /** 保存事件数据文本。 */
  let dataText = "";
  for (const eventLine of eventLines) {
    if (eventLine.startsWith("event:")) {
      eventName = eventLine.slice("event:".length).trim();
    }
    if (eventLine.startsWith("data:")) {
      dataText = eventLine.slice("data:".length).trim();
    }
  }
  if (!eventName || !dataText) {
    return null;
  }
  return {
    eventName,
    data: JSON.parse(dataText)
  };
}

/**
 * 分发 SSE 事件到前端回调。
 */
function dispatchSseEvent(eventName: string, data: unknown, handlers: StreamChatHandlers) {
  // 按事件类型调用对应回调，统一收口前端消费逻辑。
  if (eventName === "status") {
    handlers.onStatus?.(data as ChatStatusEvent);
    return;
  }
  if (eventName === "chunk") {
    const chunkPayload = data as { content?: string };
    handlers.onChunk?.(chunkPayload.content ?? "");
    return;
  }
  if (eventName === "completed") {
    const completedPayload = data as {
      stage: string;
      provider: string;
      model_name: string;
      retrieved_count: number;
      sources: Array<{ document_title: string; page_no: number; snippet: string }>;
      answer?: string;
    };
    handlers.onCompleted?.({
      stage: completedPayload.stage,
      provider: completedPayload.provider,
      modelName: completedPayload.model_name,
      retrievedCount: completedPayload.retrieved_count,
      sources: completedPayload.sources.map((sourceItem) => ({
        documentTitle: sourceItem.document_title,
        pageNo: sourceItem.page_no,
        snippet: sourceItem.snippet
      })),
      answer: completedPayload.answer
    });
    return;
  }
  if (eventName === "error") {
    handlers.onError?.(data as ChatErrorEvent);
  }
}
