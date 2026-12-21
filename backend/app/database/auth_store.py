import asyncio
import base64
import hashlib
import hmac
import secrets
from typing import Any
from uuid import uuid4

from psycopg import AsyncConnection
from psycopg.rows import dict_row

from app.config import Settings

PASSWORD_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def _session_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
    return token, token_hash


def _public_user(row: dict[str, Any]) -> dict[str, str]:
    image = bytes(row["avatar"])
    encoded_image = base64.b64encode(image).decode("ascii")
    return {
        "id": str(row["id"]),
        "username": row["username"],
        "email": row["email"],
        "image_url": f"data:{row['avatar_type']};base64,{encoded_image}",
    }


async def initialize_auth_store(settings: Settings) -> None:
    async with await AsyncConnection.connect(settings.database_url) as connection:
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS app_users (
                id UUID PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                email VARCHAR(254) NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                avatar BYTEA NOT NULL,
                avatar_type VARCHAR(30) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS app_sessions (
                token_hash CHAR(64) PRIMARY KEY,
                user_id UUID NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
                expires_at TIMESTAMPTZ NOT NULL
            )
            """
        )


async def register_user(
    settings: Settings,
    username: str,
    email: str,
    password_hash: str,
    avatar: bytes,
    avatar_type: str,
) -> tuple[str, dict[str, str]] | None:
    user_id = uuid4()
    token, token_hash = _session_token()
    async with await AsyncConnection.connect(
        settings.database_url, row_factory=dict_row
    ) as connection:
        cursor = await connection.execute(
            """
            INSERT INTO app_users (id, username, email, password_hash, avatar, avatar_type)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            RETURNING id, username, email, avatar, avatar_type
            """,
            (user_id, username, email, password_hash, avatar, avatar_type),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        await connection.execute(
            """
            INSERT INTO app_sessions (token_hash, user_id, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '7 days')
            """,
            (token_hash, user_id),
        )
    return token, _public_user(row)


async def authenticate_user(
    settings: Settings, email: str, password: str
) -> tuple[str, dict[str, str]] | None:
    async with await AsyncConnection.connect(
        settings.database_url, row_factory=dict_row
    ) as connection:
        cursor = await connection.execute(
            """
            SELECT id, username, email, password_hash, avatar, avatar_type
            FROM app_users WHERE email = %s
            """,
            (email,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        valid_password = await asyncio.to_thread(
            verify_password, password, row["password_hash"]
        )
        if not valid_password:
            return None

        token, token_hash = _session_token()
        await connection.execute(
            """
            INSERT INTO app_sessions (token_hash, user_id, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '7 days')
            """,
            (token_hash, row["id"]),
        )
    return token, _public_user(row)


async def get_user_for_token(settings: Settings, token: str) -> dict[str, str] | None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    async with await AsyncConnection.connect(
        settings.database_url, row_factory=dict_row
    ) as connection:
        cursor = await connection.execute(
            """
            SELECT u.id, u.username, u.email
            FROM app_sessions AS s
            JOIN app_users AS u ON u.id = s.user_id
            WHERE s.token_hash = %s AND s.expires_at > NOW()
            """,
            (token_hash,),
        )
        row = await cursor.fetchone()
    if row is None:
        return None
    return {
        "id": str(row["id"]),
        "username": row["username"],
        "email": row["email"],
    }


async def get_user_profile(settings: Settings, user_id: str) -> dict[str, str]:
    async with await AsyncConnection.connect(
        settings.database_url, row_factory=dict_row
    ) as connection:
        cursor = await connection.execute(
            """
            SELECT id, username, email, avatar, avatar_type
            FROM app_users WHERE id = %s
            """,
            (user_id,),
        )
        row = await cursor.fetchone()
    if row is None:
        raise LookupError("Authenticated user no longer exists.")
    return _public_user(row)


async def revoke_token(settings: Settings, token: str) -> None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    async with await AsyncConnection.connect(settings.database_url) as connection:
        await connection.execute(
            "DELETE FROM app_sessions WHERE token_hash = %s", (token_hash,)
        )
