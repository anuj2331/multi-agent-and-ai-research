from contextlib import asynccontextmanager
from asyncio import to_thread

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, chat, documents, health
from app.config import get_settings
from app.database.auth_store import initialize_auth_store
from app.database.document_store import initialize_document_store
from app.database.thread_store import initialize_thread_store
from app.llm import create_chat_model
from app.ingestion.pipeline import rehydrate_document_store
from app.research.assistant import ResearchAssistant
from app.retrieval.vectorstore import create_vector_store

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_auth_store(settings)
    await initialize_thread_store(settings)
    await initialize_document_store(settings)
    vector_store = create_vector_store(settings)
    await to_thread(rehydrate_document_store, vector_store, settings)
    model = create_chat_model(settings)
    app.state.vector_store = vector_store
    app.state.model = model
    app.state.settings = settings
    app.state.research_assistant = ResearchAssistant(model, vector_store, settings)
    yield


app = FastAPI(
    title="Multi-Agent Research Assistant API",
    description="AI research and decision support using LangGraph orchestration, LangChain providers and retrieval components, ChromaDB, and PostgreSQL.",
    version="0.3.0",
    lifespan=lifespan,
)


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "status": "ok",
        "message": "Fieldnotes API is running",
        "health": "/api/health",
        "docs": "/docs",
    }


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_origin_regex=settings.allowed_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(chat.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
