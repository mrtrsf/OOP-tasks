"""Small authentication helpers. Passwords are stored as PBKDF2 hashes, never as text."""
from __future__ import annotations

import hashlib
import hmac
import os

ITERATIONS = 310_000
SALT_BYTES = 16


def hash_password(password: str, salt: bytes | None = None) -> tuple[bytes, bytes]:
    """Return (salt, PBKDF2-HMAC-SHA256 hash) for a password."""
    if len(password) < 8:
        raise ValueError("Пароль має містити щонайменше 8 символів.")
    actual_salt = salt or os.urandom(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), actual_salt, ITERATIONS)
    return actual_salt, digest


def verify_password(password: str, salt: bytes, expected_hash: bytes) -> bool:
    """Compare a supplied password with a stored hash in constant time."""
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return hmac.compare_digest(actual, expected_hash)
