from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChatSession, SessionMemory, User


def default_structured_memory() -> dict:
    return {
        "molecules": [],
        "open_questions": [],
    }


class MemoryManager:
    def get_or_create_memory(self, db: Session, session: ChatSession, current_user: User) -> SessionMemory:
        memory = db.scalar(
            select(SessionMemory).where(
                SessionMemory.session_id == session.id,
                SessionMemory.user_id == current_user.id,
            )
        )
        if memory:
            return memory

        memory = SessionMemory(
            session_id=session.id,
            user_id=current_user.id,
            summary="",
            structured_memory=default_structured_memory(),
            token_count=0,
            version=1,
        )
        db.add(memory)
        db.flush()
        return memory
