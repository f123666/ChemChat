"use client";

import { ClipboardEvent, FormEvent, KeyboardEvent, useEffect, useState } from "react";
import { SendHorizontal } from "lucide-react";
import { ImageUploader } from "@/components/ImageUploader";

type MessageInputProps = {
  disabled?: boolean;
  onSend: (text: string, file: File | null, responseMode: "model" | "rag") => Promise<void> | void;
};

const DEFAULT_PROMPT = "请识别图片中的化学结构，并给出可能的分子式、SMILES 和简要依据。";

function fileFromClipboard(event: ClipboardEvent<HTMLTextAreaElement>) {
  const items = Array.from(event.clipboardData.items);
  const imageItem = items.find((item) => item.kind === "file" && item.type.startsWith("image/"));
  const blob = imageItem?.getAsFile();

  if (!blob) {
    return null;
  }

  const extension = blob.type.split("/")[1] || "png";
  return new File([blob], `pasted-screenshot-${Date.now()}.${extension}`, {
    type: blob.type,
  });
}

export function MessageInput({ disabled = false, onSend }: MessageInputProps) {
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [pasteHint, setPasteHint] = useState("");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [responseMode, setResponseMode] = useState<"model" | "rag">("model");

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null);
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);

  async function submit() {
    const normalized = text.trim();

    if ((!normalized && !file) || disabled) {
      return;
    }

    await onSend(normalized || DEFAULT_PROMPT, file, responseMode);
    setText("");
    setFile(null);
    setPasteHint("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await submit();
  }

  function handlePaste(event: ClipboardEvent<HTMLTextAreaElement>) {
    const pastedFile = fileFromClipboard(event);

    if (!pastedFile) {
      return;
    }

    event.preventDefault();
    setFile(pastedFile);
    setPasteHint("已从剪贴板粘贴截图，发送后会自动上传识别。");
  }

  async function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter") {
      return;
    }

    if (event.shiftKey) {
      return;
    }

    event.preventDefault();
    await submit();
  }

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <div className="composer-inner">
        <textarea
          aria-label="输入化学问题"
          disabled={disabled}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          placeholder="可以输入问题，也可以直接 Ctrl+V 粘贴截图或上传结构图。Enter 发送，Shift+Enter 换行。"
          rows={3}
          value={text}
        />
        {pasteHint ? <div className="composer-hint">{pasteHint}</div> : null}
        {previewUrl ? (
          <div className="composer-preview">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img alt="粘贴或上传的图片预览" className="composer-preview-image" src={previewUrl} />
          </div>
        ) : null}
        <div className="mode-toggle" aria-label="回答模式">
          <button
            aria-pressed={responseMode === "model"}
            className={`mode-chip ${responseMode === "model" ? "active" : ""}`}
            disabled={disabled}
            onClick={() => setResponseMode("model")}
            type="button"
          >
            模型回答
          </button>
          <button
            aria-pressed={responseMode === "rag"}
            className={`mode-chip ${responseMode === "rag" ? "active" : ""}`}
            disabled={disabled}
            onClick={() => setResponseMode("rag")}
            type="button"
          >
            RAG 回答
          </button>
          <span className="mode-hint">
            {responseMode === "model" ? "直接返回模型识别结果" : "先检索 benchmark 文献，再返回带来源的解释"}
          </span>
        </div>
        <div className="composer-actions">
          <ImageUploader disabled={disabled} file={file} onChange={setFile} />
          <button className="primary-button" disabled={disabled} type="submit">
            <SendHorizontal size={18} />
            {disabled ? "处理中" : "发送"}
          </button>
        </div>
      </div>
    </form>
  );
}
