from psycopg import Connection

from app.config import Settings


async def initialize_document_store(settings: Settings) -> None:
    from psycopg import AsyncConnection

    async with await AsyncConnection.connect(settings.database_url) as connection:
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS app_documents (
                id UUID PRIMARY KEY,
                source TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS app_document_chunks (
                id TEXT PRIMARY KEY,
                document_id UUID NOT NULL REFERENCES app_documents(id) ON DELETE CASCADE,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL
            )
            """
        )


def _connect(settings: Settings) -> Connection:
    return Connection.connect(settings.database_url)

