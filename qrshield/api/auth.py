"""Password hashing and bearer-token sessions (stdlib only)."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from . import db
from .errors import AppError

_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
_ITERATIONS = 390_000


def valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email)) and len(email) <= 254


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt_hex, digest_hex = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    db.create_session(token_hash(token), user_id)
    return token


def bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        return None
    return parts[1].strip()


def user_from_auth(authorization: str | None) -> dict | None:
    token = bearer_token(authorization)
    if not token:
        return None
    row = db.get_session_user(token_hash(token))
    if row is None:
        return None
    return {"id": int(row["id"]), "email": row["email"], "display_name": row["display_name"], "token": token}


def require_user(authorization: str | None) -> dict:
    user = user_from_auth(authorization)
    if user is None:
        raise AppError(401, "unauthorized", "Please log in to use this feature.")
    return user
