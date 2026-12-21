from typing import Any

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.config import Settings
from app.research.state import ChatTurn


async def initialize_thread_store(settings: Settings) -> None:
    async with await AsyncConnection.connect(settings.database_url) as connection:
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_threads (
                thread_id TEXT PRIMARY KEY,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                messages JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )


async def get_thread(settings: Settings, thread_id: str) -> dict[str, Any] | None:
    async with await AsyncConnection.connect(
        settings.database_url, row_factory=dict_row
    ) as connection:
        cursor = await connection.execute(
            """
            SELECT thread_id, question, answer, messages
            FROM chat_threads
            WHERE thread_id = %s
            """,
            (thread_id,),
        )
        return await cursor.fetchone()


async def save_thread(
    settings: Settings,
    thread_id: str,
    question: str,
    answer: str,
    messages: list[ChatTurn],
) -> None:
    async with await AsyncConnection.connect(settings.database_url) as connection:
        await connection.execute(
            """
            INSERT INTO chat_threads (thread_id, question, answer, messages)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (thread_id) DO UPDATE SET
                question = EXCLUDED.question,
                answer = EXCLUDED.answer,
                messages = EXCLUDED.messages,
                updated_at = NOW()
            """,
            (thread_id, question, answer, Jsonb(messages)),
        )
