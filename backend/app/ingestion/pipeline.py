from uuid import uuid4
from datetime import datetime, timezone

from langchain_chroma import Chroma

from app.ingestion.chunking import split_text


def ingest_text(vector_store: Chroma, text: str, source: str) -> tuple[str, int]:
    chunks = split_text(text)
    if not chunks:
        return "", 0

    document_id = str(uuid4())
    vector_store.add_texts(
        chunks,
        metadatas=[
            {
                "document_id": document_id,
                "source": source,
                "chunk_index": index,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            for index in range(len(chunks))
        ],
        ids=[f"{document_id}:{index}" for index in range(len(chunks))],
    )
    return document_id, len(chunks)


def list_documents(vector_store: Chroma) -> list[dict[str, str | int]]:
    stored = vector_store.get(include=["metadatas"])
    grouped: dict[str, dict[str, str | int]] = {}
    for metadata in stored["metadatas"] or []:
        if not metadata:
            continue
        document_id = str(metadata.get("document_id", ""))
        if not document_id:
            continue
        item = grouped.setdefault(
            document_id,
            {
                "document_id": document_id,
                "source": str(metadata.get("source", "Unknown source")),
                "chunks": 0,
                "created_at": str(metadata.get("created_at", "")),
            },
        )
        item["chunks"] = int(item["chunks"]) + 1
    return sorted(grouped.values(), key=lambda item: str(item["source"]).casefold())


def delete_document(vector_store: Chroma, document_id: str) -> bool:
    stored = vector_store.get(where={"document_id": document_id}, include=["metadatas"])
    ids = stored["ids"]
    if not ids:
        return False
    vector_store.delete(ids=ids)
    return True
