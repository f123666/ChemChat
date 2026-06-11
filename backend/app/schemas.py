import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing_extensions import Literal


class UserOut(BaseModel):
    id: uuid.UUID
    username: str

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=6, max_length=72)
    email: EmailStr | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SessionCreate(BaseModel):
    title: str = "新的化学识别对话"


class SessionOut(BaseModel):
    id: uuid.UUID
    title: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FileOut(BaseModel):
    id: uuid.UUID
    url: str
    original_name: str
    mime_type: str
    size_bytes: int


class MessageOut(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    content: str | None
    assets: list[Any]
    model_name: str | None
    model_result: dict[str, Any]
    token_usage: dict[str, Any]
    latency_ms: int | None
    error: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatSendRequest(BaseModel):
    session_id: uuid.UUID
    text: str = ""
    file_ids: list[uuid.UUID] = Field(default_factory=list)
    response_mode: Literal["model", "rag"] = "model"


class ChatSendResponse(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut


class AgenticReservedRequest(ChatSendRequest):
    mode: str = "agentic_cost_saving"


class RagSearchRequest(BaseModel):
    text: str = ""
    molecular_formula: str | None = None
    smiles: str | None = None
    keywords: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=10)


class RagHitOut(BaseModel):
    score: float
    article_title: str
    pdf_path: str | None = None
    pdf_url: str | None = None
    page_number: int | None = None
    figure_id: str
    image_path: str
    image_url: str | None = None
    caption: str
    molecule_description: str
    source_md_path: str
    source_line_start: int | None = None
    source_line_end: int | None = None
    match_reasons: list[str] = Field(default_factory=list)


class RagSearchResponse(BaseModel):
    enabled: bool = True
    query: dict[str, Any]
    hits: list[RagHitOut] = Field(default_factory=list)
    retrieval_latency_ms: int = 0
    index_name: str
    embedding_model: str
    reranker_model: str | None = None
    fallback_used: bool = False


class RagIngestResponse(BaseModel):
    job_id: str
    documents: int
    figures: int
    chunks: int
    status: str
    index_name: str
