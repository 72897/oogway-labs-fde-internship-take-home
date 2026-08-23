from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class SessionCreate(BaseModel):
    user_id: str = Field(default="demo-user", min_length=1, max_length=128)
    title: str = Field(default="New chat", max_length=240)


class SessionOut(BaseModel):
    id: str
    user_id: str
    title: str
    provider: str
    created_at: datetime | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    user_id: str = Field(default="demo-user", min_length=1, max_length=128)
    mode: Literal["answer", "ship30", "artifact_markdown", "artifact_html"] = "answer"


class Citation(BaseModel):
    title: str
    guest: str | None = None
    source_id: str
    chunk_index: int
    url: str | None = None
    excerpt: str
    score: float


class Artifact(BaseModel):
    type: Literal["markdown", "html"]
    title: str
    content: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    provider: str
    citations: list[Citation]
    artifact: Artifact | None = None


class HealthOut(BaseModel):
    ok: bool
    database: str
    provider: str
    model: str
    indexed_chunks: int
    warnings: list[str] = []
