"use client";

import { FlaskConical, LogOut, Plus } from "lucide-react";
import { ChatSession } from "@/lib/types";

type SessionSidebarProps = {
  sessions: ChatSession[];
  activeSessionId: string | null;
  disabled?: boolean;
  onNewSession: () => void;
  onSelectSession: (sessionId: string) => void;
  onLogout: () => void;
};

export function SessionSidebar({
  sessions,
  activeSessionId,
  disabled = false,
  onNewSession,
  onSelectSession,
  onLogout,
}: SessionSidebarProps) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">
          <FlaskConical size={19} />
        </span>
        <span>ChemChat</span>
      </div>
      <button className="primary-button" disabled={disabled} onClick={onNewSession} type="button">
        <Plus size={18} />
        新建对话
      </button>
      <div className="session-list">
        {sessions.map((session) => (
          <button
            className={`session-item ${session.id === activeSessionId ? "active" : ""}`}
            disabled={disabled}
            key={session.id}
            onClick={() => onSelectSession(session.id)}
            type="button"
          >
            <span className="session-title">{session.title}</span>
            <span className="session-time">{session.updatedAt}</span>
          </button>
        ))}
      </div>
      <button className="secondary-button" onClick={onLogout} style={{ marginTop: "auto" }} type="button">
        <LogOut size={18} />
        退出登录
      </button>
    </aside>
  );
}
