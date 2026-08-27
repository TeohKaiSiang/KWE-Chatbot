from __future__ import annotations

import hashlib
import hmac
import secrets
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

current_actor_user_id: ContextVar[Optional[str]] = ContextVar("current_actor_user_id", default=None)
current_actor_name: ContextVar[Optional[str]] = ContextVar("current_actor_name", default=None)
current_actor_email: ContextVar[Optional[str]] = ContextVar("current_actor_email", default=None)
current_actor_role: ContextVar[Optional[str]] = ContextVar("current_actor_role", default=None)

security = HTTPBearer(auto_error=False)


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 210_000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = encoded.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 210_000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def new_access_token() -> str:
    return secrets.token_urlsafe(40)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass
class AuthUser:
    id: str
    name: str
    email: str
    role: str


def create_auth_dependencies(store):
    def get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(security),
    ) -> AuthUser:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        user = store.get_user_by_token_hash(token_hash(credentials.credentials))
        if not user or not user.get("is_active"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")
        current_actor_user_id.set(user["id"])
        current_actor_name.set(user["name"])
        current_actor_email.set(user["email"])
        current_actor_role.set(user["role"])
        return AuthUser(id=user["id"], name=user["name"], email=user["email"], role=user["role"])

    def require_worker(user: AuthUser = Depends(get_current_user)) -> AuthUser:
        if user.role != "WORKER":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="KWE staff access required")
        return user

    return get_current_user, require_worker
