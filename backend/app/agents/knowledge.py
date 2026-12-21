from langchain_chroma import Chroma

from app.research.state import ResearchState, add_trace
from app.retrieval.retriever import retrieve_documents


async def run_knowledge_agent(state: ResearchState, vector_store: Chroma) -> dict:
    sources = await retrieve_documents(
        vector_store,
        state["query"],
        fallback_query=state["question"],
        limit=10,
    )
    summary = f"Found {len(sources)} relevant knowledge-base passage(s)."
    return {
        "document_sources": sources,
        "trace": add_trace(state, "Knowledge", "complete", summary),
    }
