from langchain_huggingface import HuggingFaceEmbeddings

from app.config import Settings


def create_embeddings(settings: Settings) -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"token": settings.hf_token},
        encode_kwargs={"normalize_embeddings": True},
    )
