"use client";

import { useEffect, useRef } from "react";
import { AnswerCard } from "@/components/AnswerCard";
import { ChatMessage } from "@/lib/types";

type MessageListProps = {
  messages: ChatMessage[];
};

export function MessageList({ messages }: MessageListProps) {
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="message-list" ref={scrollRef}>
        <div className="empty-state">
          <div>
            <h2>开始一次化学识别</h2>
            <p>上传结构图、分子式题图或输入化学问题，结果会保存到当前会话。</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="message-list" ref={scrollRef}>
      {messages.map((message) => {
        const showAnswerCard = message.role === "assistant" && !!message.modelResult && !message.isStreaming;

        return (
          <article className={`message-row ${message.role}`} key={message.id}>
            <div className="message-bubble">
              <div className="message-meta">
                {message.role === "user" ? "你" : message.modelName ?? "ChemChat"}
              </div>
              {showAnswerCard ? (
                <AnswerCard
                  latencyMs={message.latencyMs}
                  result={message.modelResult}
                  tokenUsage={message.tokenUsage}
                />
              ) : (
                <div className="message-text">
                  {message.content}
                  {message.isStreaming ? <span className="stream-caret" /> : null}
                </div>
              )}
              {message.error ? <div className="error-text">模型调用异常：{message.error}</div> : null}
              {message.imagePreviewUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img alt="上传的化学图片预览" className="preview-image" src={message.imagePreviewUrl} />
              ) : null}
            </div>
          </article>
        );
      })}
      <div ref={bottomRef} />
    </div>
  );
}
