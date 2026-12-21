from typing import Literal

from pydantic import BaseModel, Field


class AgentEvent(BaseModel):
    agent: str
    status: str
    summary: str


class SourceDocument(BaseModel):
    source: str
    content: str
    kind: str = "document"
    url: str | None = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    sources: list[SourceDocument] = Field(default_factory=list)
    trace: list[AgentEvent] = Field(default_factory=list)


class ChatResponse(BaseModel):
    thread_id: str
    answer: str
    sources: list[SourceDocument]
    trace: list[AgentEvent]


class AddDocumentResponse(BaseModel):
    document_id: str
    source: str
    chunks_added: int


class DocumentSummary(BaseModel):
    document_id: str
    source: str
    chunks: int
    created_at: str


class ThreadResponse(BaseModel):
    thread_id: str
    question: str | None = None
    answer: str | None = None
    messages: list[ChatMessage] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    model: str
