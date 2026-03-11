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
