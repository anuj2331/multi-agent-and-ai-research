import pytest

from app.api.auth import _image_type
from app.database.auth_store import hash_password, verify_password


@pytest.mark.parametrize(
    ("content", "content_type", "expected"),
    [
        (b"\x89PNG\r\n\x1a\nimage", "image/png", "image/png"),
        (b"\xff\xd8\xffimage", "image/jpeg", "image/jpeg"),
        (b"GIF89aimage", "image/gif", "image/gif"),
        (b"RIFF1234WEBPimage", "image/webp", "image/webp"),
        (b"<svg></svg>", "image/svg+xml", None),
        (b"not an image", "image/png", None),
    ],
)
def test_image_type_requires_matching_safe_image_format(
    content: bytes, content_type: str, expected: str | None
) -> None:
    assert _image_type(content, content_type) == expected


def test_password_hash_verifies_password_without_storing_plaintext() -> None:
    password = "test-password-123"
    encoded = hash_password(password)

    assert password not in encoded
    assert verify_password(password, encoded)
    assert not verify_password("incorrect-password", encoded)
    assert not verify_password(password, "invalid-hash")
