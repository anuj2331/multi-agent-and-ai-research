from uuid import uuid4
from datetime import datetime, timezone

from langchain_chroma import Chroma

from app.ingestion.chunking import split_text
from app.config import Settings
from app.database.document_store import _connect


def ingest_text(vector_store: Chroma, text: str, source: str, settings: Settings) -> tuple[str, int]:
    chunks = split_text(text)
    if not chunks:
        return "", 0

    document_id = str(uuid4())
    created_at = datetime.now(timezone.utc)
    with _connect(settings) as connection:
        connection.execute(
            "INSERT INTO app_documents (id, source, created_at) VALUES (%s, %s, %s)",
            (document_id, source, created_at),
        )
        chunk_rows = []
        for index, chunk in enumerate(chunks):
            chunk_id = f"{document_id}:{index}"
            chunk_rows.append((chunk_id, document_id, index, chunk, source, created_at))
        connection.executemany(
            """
            INSERT INTO app_document_chunks
                (id, document_id, chunk_index, content, source, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            chunk_rows,
        )

    vector_store.add_texts(
        chunks,
        metadatas=[
            {
                "document_id": document_id,
                "source": source,
                "chunk_index": index,
                "created_at": created_at.isoformat(),
            }
            for index in range(len(chunks))
        ],
        ids=[f"{document_id}:{index}" for index in range(len(chunks))],
    )
    return document_id, len(chunks)


def list_documents(vector_store: Chroma, settings: Settings) -> list[dict[str, str | int]]:
    del vector_store
    grouped: dict[str, dict[str, str | int]] = {}
    with _connect(settings) as connection:
        rows = connection.execute(
            """
            SELECT d.id, d.source, d.created_at, COUNT(c.id) AS chunk_count
            FROM app_documents d
            LEFT JOIN app_document_chunks c ON c.document_id = d.id
            GROUP BY d.id, d.source, d.created_at
            ORDER BY d.source
            """
        ).fetchall()
    for document_id, source, created_at, chunk_count in rows:
        grouped[str(document_id)] = {
            "document_id": str(document_id),
            "source": source,
            "chunks": int(chunk_count),
            "created_at": str(created_at),
        }
    return sorted(grouped.values(), key=lambda item: str(item["source"]).casefold())


def delete_document(vector_store: Chroma, document_id: str, settings: Settings) -> bool:
    with _connect(settings) as connection:
        row = connection.execute(
            "SELECT id FROM app_documents WHERE id = %s",
            (document_id,),
        ).fetchone()
    if row is None:
        return False
    vector_store.delete(where={"document_id": document_id})
    with _connect(settings) as connection:
        connection.execute("DELETE FROM app_documents WHERE id = %s", (document_id,))
    return True


def rehydrate_document_store(vector_store: Chroma, settings: Settings) -> int:
    with _connect(settings) as connection:
        rows = connection.execute(
            """
            SELECT id, document_id, chunk_index, content, source, created_at
            FROM app_document_chunks
            ORDER BY created_at, document_id, chunk_index
            """
        ).fetchall()
    if not rows:
        return 0
    existing = vector_store.get(include=["metadatas"])
    existing_ids = set(existing["ids"] or [])
    missing = [row for row in rows if str(row[0]) not in existing_ids]
    if missing:
        vector_store.add_texts(
            [row[3] for row in missing],
            metadatas=[
                {
                    "document_id": str(row[1]),
                    "source": row[4],
                    "chunk_index": row[2],
                    "created_at": str(row[5]),
                }
                for row in missing
            ],
            ids=[str(row[0]) for row in missing],
        )
    return len(missing)
