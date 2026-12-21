from langchain_chroma import Chroma

from app.config import Settings
from app.retrieval.embeddings import create_embeddings


def create_vector_store(settings: Settings) -> Chroma:
    return Chroma(
        collection_name="research_knowledge",
        embedding_function=create_embeddings(settings),
        persist_directory=settings.chroma_directory,
    )
