import json
import uuid
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession, SessionMemory, User
from app.services.memory_manager import MemoryManager


@dataclass
class ContextPackage:
    system_prompt: str
    memory_summary: str
    structured_memory: dict[str, Any]
    recent_messages: list[dict[str, Any]]
    current_query: str
    final_prompt: str
    context_token_estimate: int

    def to_log_payload(self) -> dict[str, Any]:
        return asdict(self)


def estimate_text_tokens(text: str | None) -> int:
    if not text:
        return 0
    chinese_chars = sum(1 for char in text if "\u4e00" <= char <= "\u9fff")
    other_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + other_chars / 4) + 1


class ContextManager:
    def __init__(self, recent_limit: int = 8, max_recent_tokens: int = 2500) -> None:
        self.recent_limit = recent_limit
        self.max_recent_tokens = max_recent_tokens
        self.memory_manager = MemoryManager()

    def build_context(
        self,
        db: Session,
        session: ChatSession,
        current_user: User,
        current_text: str,
        current_message_id: uuid.UUID | None = None,
    ) -> ContextPackage:
        memory = self.memory_manager.get_or_create_memory(db, session, current_user)
        recent_messages = self._load_recent_messages(db, session, current_message_id)
        trimmed_messages = self._trim_recent_messages(recent_messages)
        final_prompt = self._build_final_prompt(memory, trimmed_messages, current_text)

        return ContextPackage(
            system_prompt=self._system_prompt(),
            memory_summary=memory.summary,
            structured_memory=memory.structured_memory or {},
            recent_messages=trimmed_messages,
            current_query=current_text,
            final_prompt=final_prompt,
            context_token_estimate=estimate_text_tokens(final_prompt),
        )

    def _load_recent_messages(
        self,
        db: Session,
        session: ChatSession,
        current_message_id: uuid.UUID | None,
    ) -> list[dict[str, Any]]:
        query = select(ChatMessage).where(ChatMessage.session_id == session.id)
        if current_message_id:
            query = query.where(ChatMessage.id != current_message_id)

        rows = db.scalars(query.order_by(desc(ChatMessage.created_at)).limit(self.recent_limit)).all()
        messages = list(reversed(rows))
        return [self._message_to_context(item) for item in messages]

    def _trim_recent_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        selected: list[dict[str, Any]] = []
        used_tokens = 0

        for message in reversed(messages):
            message_tokens = estimate_text_tokens(message.get("content")) + estimate_text_tokens(
                json.dumps(message.get("model_result") or {}, ensure_ascii=False)
            )
            if selected and used_tokens + message_tokens > self.max_recent_tokens:
                break
            selected.append(message)
            used_tokens += message_tokens

        return list(reversed(selected))

    def _message_to_context(self, message: ChatMessage) -> dict[str, Any]:
        model_result = message.model_result or {}
        assets = message.assets or []
        compact_result = {
            key: model_result.get(key)
            for key in ("molecular_formula", "smiles", "answer", "confidence")
            if model_result.get(key) is not None
        }
        return {
            "id": str(message.id),
            "role": message.role,
            "content": message.content or "",
            "has_image": bool(assets),
            "model_name": message.model_name,
            "model_result": compact_result,
            "created_at": message.created_at.isoformat() if message.created_at else None,
        }

    def _build_final_prompt(
        self,
        memory: SessionMemory,
        recent_messages: list[dict[str, Any]],
        current_text: str,
    ) -> str:
        recent_text = "\n".join(
            [
                f"{item['role']}: {item['content']}\nmodel_result: {json.dumps(item['model_result'], ensure_ascii=False)}"
                for item in recent_messages
            ]
        )
        structured_memory = json.dumps(memory.structured_memory or {}, ensure_ascii=False, indent=2)

        return (
            f"{self._system_prompt()}\n\n"
            f"【会话摘要】\n{memory.summary or '暂无摘要。'}\n\n"
            f"【结构化记忆】\n{structured_memory}\n\n"
            f"【最近对话】\n{recent_text or '暂无最近对话。'}\n\n"
            f"【当前用户问题】\n{current_text or '请识别当前图片中的化学结构。'}\n\n"
            "请结合当前图片、会话摘要、结构化记忆和最近对话回答。"
            "如果用户使用“刚才”“上一个分子”等指代，请优先从会话上下文中解析。"
            "请只输出 JSON，字段包括 molecular_formula, smiles, answer, reasoning_summary, confidence。"
        )

    def _system_prompt(self) -> str:
        return "你是 ChemChat，一个专注于化学分子结构识别、分子式推断、SMILES 解析和科学问答的助手。"
