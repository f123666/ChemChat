"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  clearAuth,
  createSession,
  getStoredToken,
  listMessages,
  listSessions,
  sendChat,
  uploadFile,
} from "@/lib/api";
import { ChatMessage, ChatSession } from "@/lib/types";
import { MessageInput } from "@/components/MessageInput";
import { MessageList } from "@/components/MessageList";
import { SessionSidebar } from "@/components/SessionSidebar";

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function buildUserPreviewMessage(text: string, file: File | null): ChatMessage {
  return {
    id: `local-user-${crypto.randomUUID()}`,
    role: "user",
    content: text,
    createdAt: new Date().toISOString(),
    imagePreviewUrl: file ? URL.createObjectURL(file) : undefined,
  };
}

function buildAssistantPreviewMessage(modelName = "ChemChat"): ChatMessage {
  return {
    id: `local-assistant-${crypto.randomUUID()}`,
    role: "assistant",
    content: "",
    createdAt: new Date().toISOString(),
    modelName,
    isStreaming: true,
  };
}

async function animateAssistantMessage(
  sessionId: string,
  previewId: string,
  finalText: string,
  setMessagesBySession: React.Dispatch<React.SetStateAction<Record<string, ChatMessage[]>>>,
) {
  const step = Math.max(6, Math.ceil(finalText.length / 28));

  for (let index = step; index <= finalText.length; index += step) {
    const partial = finalText.slice(0, index);
    setMessagesBySession((current) => ({
      ...current,
      [sessionId]: (current[sessionId] ?? []).map((message) =>
        message.id === previewId ? { ...message, content: partial, isStreaming: true } : message,
      ),
    }));
    await sleep(18);
  }
}

export function ChatLayout() {
  const router = useRouter();
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messagesBySession, setMessagesBySession] = useState<Record<string, ChatMessage[]>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");
  const [isAuthorized, setIsAuthorized] = useState(false);

  useEffect(() => {
    if (!getStoredToken()) {
      router.replace("/login");
      return;
    }

    setIsAuthorized(true);
  }, [router]);

  useEffect(() => {
    if (!isAuthorized) {
      return;
    }

    async function initialize() {
      setIsLoading(true);
      setError("");

      try {
        const loadedSessions = await listSessions();
        if (loadedSessions.length === 0) {
          const created = await createSession();
          setSessions([created]);
          setMessagesBySession({ [created.id]: [] });
          setActiveSessionId(created.id);
          return;
        }

        const firstSession = loadedSessions[0];
        setSessions(loadedSessions);
        setActiveSessionId(firstSession.id);

        const messages = await listMessages(firstSession.id);
        setMessagesBySession({ [firstSession.id]: messages });
      } catch (err) {
        const message = err instanceof Error ? err.message : "初始化失败";
        setError(message);
        if (message.includes("登录")) {
          router.replace("/login");
        }
      } finally {
        setIsLoading(false);
      }
    }

    initialize();
  }, [isAuthorized, router]);

  const activeSession = useMemo(
    () => sessions.find((session) => session.id === activeSessionId) ?? null,
    [activeSessionId, sessions],
  );

  const activeMessages = activeSessionId ? messagesBySession[activeSessionId] ?? [] : [];

  async function handleNewSession() {
    setError("");
    try {
      const created = await createSession();
      setSessions((current) => [created, ...current]);
      setMessagesBySession((current) => ({ ...current, [created.id]: [] }));
      setActiveSessionId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "新建会话失败");
    }
  }

  async function handleSelectSession(sessionId: string) {
    setActiveSessionId(sessionId);
    if (!messagesBySession[sessionId]) {
      try {
        const messages = await listMessages(sessionId);
        setMessagesBySession((current) => ({ ...current, [sessionId]: messages }));
      } catch (err) {
        setError(err instanceof Error ? err.message : "加载消息失败");
      }
    }
  }

  function handleLogout() {
    clearAuth();
    router.replace("/login");
  }

  async function handleSend(text: string, file: File | null, responseMode: "model" | "rag") {
    setError("");
    setIsSending(true);

    try {
      let sessionId = activeSessionId;

      if (!sessionId) {
        const created = await createSession();
        setSessions((current) => [created, ...current]);
        setMessagesBySession((current) => ({ ...current, [created.id]: [] }));
        setActiveSessionId(created.id);
        sessionId = created.id;
      }

      const userPreview = buildUserPreviewMessage(text, file);
      const assistantPreview = buildAssistantPreviewMessage();
      const previewAssistantId = assistantPreview.id;

      setMessagesBySession((current) => ({
        ...current,
        [sessionId]: [...(current[sessionId] ?? []), userPreview, assistantPreview],
      }));

      const fileIds = file ? [(await uploadFile(file)).id] : [];
      const { userMessage, assistantMessage } = await sendChat({ sessionId, text, fileIds, responseMode });
      const assistantText =
        assistantMessage.modelResult?.answer ||
        assistantMessage.content ||
        "模型已返回结果，请查看结构化答案。";

      setMessagesBySession((current) => ({
        ...current,
        [sessionId]: (current[sessionId] ?? []).map((message) => {
          if (message.id === userPreview.id) {
            return userMessage;
          }

          if (message.id === previewAssistantId) {
            return {
              ...message,
              modelName: assistantMessage.modelName ?? "ChemChat",
              content: "",
              isStreaming: true,
            };
          }

          return message;
        }),
      }));

      await animateAssistantMessage(sessionId, previewAssistantId, assistantText, setMessagesBySession);

      setMessagesBySession((current) => ({
        ...current,
        [sessionId]: (current[sessionId] ?? []).map((message) =>
          message.id === previewAssistantId
            ? {
                ...assistantMessage,
                id: previewAssistantId,
                content: assistantText,
                isStreaming: false,
              }
            : message,
        ),
      }));

      setSessions(await listSessions());
    } catch (err) {
      setError(err instanceof Error ? err.message : "发送失败，请稍后重试");
    } finally {
      setIsSending(false);
    }
  }

  if (!isAuthorized) {
    return null;
  }

  return (
    <main className="chat-layout">
      <SessionSidebar
        activeSessionId={activeSessionId}
        disabled={isLoading || isSending}
        onLogout={handleLogout}
        onNewSession={handleNewSession}
        onSelectSession={handleSelectSession}
        sessions={sessions}
      />
      <section className="chat-main">
        <header className="chat-header">
          <div>
            <h1>{activeSession?.title ?? "化学分子式识别"}</h1>
            <p>左侧历史对话固定，右侧问答区域独立滚动，并自动跟随最新输出。</p>
          </div>
        </header>
        <div className="chat-body">
          {error ? <div className="inline-error">{error}</div> : null}
          {isLoading ? (
            <div className="message-list">
              <div className="empty-state">正在加载会话...</div>
            </div>
          ) : (
            <MessageList messages={activeMessages} />
          )}
        </div>
        <MessageInput disabled={isLoading || isSending} onSend={handleSend} />
      </section>
    </main>
  );
}
