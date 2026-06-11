import { AnswerResult, ChatMessage, ChatSession, UploadedAsset } from "@/lib/types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: {
    id: string;
    username: string;
  };
};

type BackendSession = {
  id: string;
  title: string;
  updated_at: string;
};

type BackendMessage = {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string | null;
  assets: UploadedAsset[];
  model_name: string | null;
  model_result: AnswerResult;
  token_usage: Record<string, number>;
  latency_ms: number | null;
  error: string | null;
  created_at: string;
};

type BackendChatResponse = {
  user_message: BackendMessage;
  assistant_message: BackendMessage;
};

type FileUploadResponse = UploadedAsset & {
  size_bytes: number;
};

function formatTime(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

function authHeaders(): Record<string, string> {
  const token = getStoredToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseError(response: Response, fallback: string) {
  const data = await response.json().catch(() => null);
  if (typeof data?.detail === "string") {
    return data.detail;
  }

  if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
    return data.detail[0].msg;
  }

  return fallback;
}

async function apiFetch<T>(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  for (const [key, value] of Object.entries(authHeaders())) {
    headers.set(key, value);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (response.status === 401) {
    clearAuth();
    throw new Error("登录已过期，请重新登录");
  }

  if (!response.ok) {
    throw new Error(await parseError(response, "请求失败，请稍后重试"));
  }

  return (await response.json()) as T;
}

function mapSession(session: BackendSession): ChatSession {
  return {
    id: session.id,
    title: session.title,
    updatedAt: formatTime(session.updated_at),
  };
}

export function toAssetUrl(url: string) {
  if (/^https?:\/\//.test(url)) {
    return url;
  }

  return `${API_BASE_URL}${url}`;
}

function mapMessage(message: BackendMessage): ChatMessage {
  const firstImage = message.assets?.[0]?.url;

  return {
    id: message.id,
    role: message.role,
    content: message.content ?? "",
    createdAt: message.created_at,
    assets: message.assets,
    imagePreviewUrl: firstImage ? toAssetUrl(firstImage) : undefined,
    modelName: message.model_name,
    modelResult: message.model_result,
    tokenUsage: message.token_usage,
    latencyMs: message.latency_ms ?? undefined,
    error: message.error,
  };
}

export async function login(username: string, password: string) {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ username, password }),
  });

  if (!response.ok) {
    throw new Error(await parseError(response, "登录失败，请检查账号或密码"));
  }

  return (await response.json()) as AuthResponse;
}

export async function register(payload: { username: string; password: string; email?: string }) {
  const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await parseError(response, "注册失败，请稍后重试"));
  }

  return (await response.json()) as AuthResponse;
}

export async function listSessions() {
  const sessions = await apiFetch<BackendSession[]>("/api/sessions");
  return sessions.map(mapSession);
}

export async function createSession(title = "新的化学识别对话") {
  const session = await apiFetch<BackendSession>("/api/sessions", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ title }),
  });

  return mapSession(session);
}

export async function listMessages(sessionId: string) {
  const messages = await apiFetch<BackendMessage[]>(`/api/sessions/${sessionId}/messages`);
  return messages.map(mapMessage);
}

export async function uploadFile(file: File) {
  const formData = new FormData();
  formData.append("file", file);

  return apiFetch<FileUploadResponse>("/api/files/upload", {
    method: "POST",
    body: formData,
  });
}

export async function sendChat(payload: {
  sessionId: string;
  text: string;
  fileIds?: string[];
  responseMode: "model" | "rag";
}) {
  const data = await apiFetch<BackendChatResponse>("/api/chat/send", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      session_id: payload.sessionId,
      text: payload.text,
      file_ids: payload.fileIds ?? [],
      response_mode: payload.responseMode,
    }),
  });

  return {
    userMessage: mapMessage(data.user_message),
    assistantMessage: mapMessage(data.assistant_message),
  };
}

export function getStoredToken() {
  if (typeof window === "undefined") {
    return null;
  }

  return window.localStorage.getItem("chemchat_token");
}

export function storeAuth(token: string, username: string) {
  window.localStorage.setItem("chemchat_token", token);
  window.localStorage.setItem("chemchat_username", username);
}

export function clearAuth() {
  window.localStorage.removeItem("chemchat_token");
  window.localStorage.removeItem("chemchat_username");
}
