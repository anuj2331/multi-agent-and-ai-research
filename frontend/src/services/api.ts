const configuredApiUrl = String(import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const API_URL = import.meta.env.PROD ? "/api" : configuredApiUrl;
const API_PREFIX =
  !API_URL
    ? "/api"
    : API_URL === "/api"
      ? API_URL
      : API_URL.endsWith("/api")
        ? API_URL
        : `${API_URL}/api`;
let accessTokenProvider: (() => Promise<string>) | null = null;

export function setAccessTokenProvider(provider: (() => Promise<string>) | null) {
  accessTokenProvider = provider;
}

export type AuthUser = {
  id: string;
  username: string;
  email: string;
  image_url: string;
};

export type AuthSession = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

export type Source = {
  source: string;
  content: string;
  kind: "document" | "web" | string;
  url?: string | null;
};

export type AgentStep = {
  agent: string;
  status: string;
  summary: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  trace?: AgentStep[];
};

export type ChatResult = {
  thread_id: string;
  answer: string;
  sources: Source[];
  trace: AgentStep[];
};

export type DocumentRecord = {
  document_id: string;
  source: string;
  chunks: number;
  created_at: string;
};

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

export function checkHealth() {
  return request<{ status: string; model: string }>("/health");
}

export function registerAccount(username: string, email: string, password: string, image: File) {
  const form = new FormData();
  form.append("username", username);
  form.append("email", email);
  form.append("password", password);
  form.append("image", image);
  return request<AuthSession>("/auth/register", { method: "POST", body: form });
}

export function loginAccount(email: string, password: string) {
  return request<AuthSession>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export function getCurrentUser() {
  return request<AuthUser>("/auth/me");
}

export function logoutAccount() {
  return request<void>("/auth/logout", { method: "POST" });
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (accessTokenProvider) {
    headers.set("Authorization", `Bearer ${await accessTokenProvider()}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_PREFIX}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(
      "Could not reach the API. The backend may be starting or network/CORS access may be blocked.",
      0,
    );
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message =
      typeof body?.detail === "string" ? body.detail : `Request failed (${response.status}).`;
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export function getThread(threadId: string) {
  return request<{
    thread_id: string;
    question: string | null;
    answer: string | null;
    messages: ChatMessage[];
  }>(`/threads/${encodeURIComponent(threadId)}`);
}

export function sendChat(question: string, threadId: string, enableWebSearch: boolean) {
  return request<ChatResult>("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      thread_id: threadId,
      enable_web_search: enableWebSearch,
    }),
  });
}

export function sendGeneralChat(question: string, threadId: string) {
  return request<ChatResult>("/general-chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, thread_id: threadId }),
  });
}

export function getDocuments() {
  return request<DocumentRecord[]>("/documents");
}

export function addText(text: string, source: string) {
  return request<{ document_id: string; source: string; chunks_added: number }>("/documents", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, source }),
  });
}

export function uploadDocument(file: File) {
  const form = new FormData();
  form.append("file", file);
  return request<{ document_id: string; source: string; chunks_added: number }>(
    "/documents/upload",
    { method: "POST", body: form },
  );
}

export function removeDocument(documentId: string) {
  return request<void>(`/documents/${encodeURIComponent(documentId)}`, { method: "DELETE" });
}
