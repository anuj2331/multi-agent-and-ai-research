import asyncio
import re
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from app.auth import require_user
from app.config import get_settings
from app.database.auth_store import (
    authenticate_user,
    get_user_profile,
    hash_password,
    register_user,
    revoke_token,
)

router = APIRouter()
protected_router = APIRouter(dependencies=[Depends(require_user)])
MAX_AVATAR_BYTES = 5_000_000
IMAGE_SIGNATURES = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/webp": (b"RIFF",),
    "image/gif": (b"GIF87a", b"GIF89a"),
}


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    image_url: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


def _image_type(content: bytes, content_type: str | None) -> str | None:
    if content_type not in IMAGE_SIGNATURES:
        return None
    if content_type == "image/webp":
        return (
            content_type
            if content.startswith(b"RIFF") and content[8:12] == b"WEBP"
            else None
        )
    signatures = IMAGE_SIGNATURES[content_type]
    return (
        content_type
        if any(content.startswith(signature) for signature in signatures)
        else None
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(
    username: Annotated[str, Form(min_length=2, max_length=50)],
    email: Annotated[str, Form(min_length=3, max_length=254)],
    password: Annotated[str, Form(min_length=8, max_length=128)],
    image: Annotated[UploadFile, File()],
) -> dict[str, Any]:
    normalized_username = username.strip()
    normalized_email = email.strip().lower()
    if len(normalized_username) < 2:
        raise HTTPException(status_code=422, detail="Username must contain at least 2 characters.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized_email):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")

    content = await image.read(MAX_AVATAR_BYTES + 1)
    await image.close()
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=413, detail="Profile images must be 5 MB or smaller.")
    image_type = _image_type(content, image.content_type)
    if image_type is None:
        raise HTTPException(status_code=415, detail="Choose a valid PNG, JPEG, WEBP, or GIF image.")

    password_hash = await asyncio.to_thread(hash_password, password)
    result = await register_user(
        get_settings(),
        normalized_username,
        normalized_email,
        password_hash,
        content,
        image_type,
    )
    if result is None:
        raise HTTPException(
            status_code=409,
            detail=(
                "That email or username is already registered. Log in with the existing "
                "account, or choose a different email and username."
            ),
        )
    token, user = result
    return {"access_token": token, "user": user}


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest) -> dict[str, Any]:
    result = await authenticate_user(
        get_settings(), payload.email.strip().lower(), payload.password
    )
    if result is None:
        raise HTTPException(
            status_code=401,
            detail=(
                "Email or password is incorrect. Check your credentials, or create an "
                "account if you have not registered yet."
            ),
        )
    token, user = result
    return {"access_token": token, "user": user}


@protected_router.get("/me", response_model=UserResponse)
async def current_user(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return await get_user_profile(get_settings(), user["id"])


@protected_router.post("/logout", status_code=204)
async def logout(request: Request) -> None:
    authorization = request.headers.get("authorization", "")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        await revoke_token(get_settings(), token.strip())


router.include_router(protected_router)
