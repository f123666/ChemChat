from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import get_settings
from app.database import Base, engine
from app.models import User


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


def ensure_default_user(db: Session) -> None:
    settings = get_settings()
    existing = db.scalar(select(User).where(User.username == settings.default_username))
    if existing:
        return

    user = User(
        username=settings.default_username,
        password_hash=hash_password(settings.default_password),
        role="user",
    )
    db.add(user)
    db.commit()
