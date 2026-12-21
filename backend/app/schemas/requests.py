from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10_000)
    thread_id: str | None = Field(default=None, max_length=200)
    enable_web_search: bool = False


class AddTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200_000)
    source: str = Field(default="Pasted text", min_length=1, max_length=500)
