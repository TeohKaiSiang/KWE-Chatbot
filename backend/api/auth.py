from __future__ import annotations

import uuid
from pydantic import BaseModel, EmailStr, Field
from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import AuthUser, hash_password, new_access_token, token_hash, verify_password, security
from fastapi.security import HTTPAuthorizationCredentials


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def create_auth_router(store, get_current_user):
    router = APIRouter(prefix="/api/auth", tags=["Authentication"])

    @router.post("/register", status_code=201)
    def register(payload: RegisterRequest):
        email = payload.email.lower().strip()
        if store.get_user_by_email(email):
            raise HTTPException(status_code=409, detail="An account with this email already exists")
        user_id = str(uuid.uuid4())
        store.create_user(
            user_id=user_id,
            name=payload.name.strip(),
            email=email,
            password_hash=hash_password(payload.password),
            role="WORKER",
        )
        return {"success": True, "message": "Staff account created. Please sign in."}

    @router.post("/login")
    def login(payload: LoginRequest):
        email = payload.email.lower().strip()
        user = store.get_user_by_email(email)
        if not user or not user.get("is_active") or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        token = new_access_token()
        store.create_auth_token(user["id"], token_hash(token))
        store.add_audit_log(action="LOGIN", actor_role=user["role"], actor_user_id=user["id"], actor_name=user["name"], actor_email=user["email"], entity_type="USER", entity_id=user["id"], status="SUCCESS")
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]},
        }

    @router.get("/me")
    def me(user: AuthUser = Depends(get_current_user)):
        return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}

    @router.post("/logout")
    def logout(
        user: AuthUser = Depends(get_current_user),
        credentials: HTTPAuthorizationCredentials = Depends(security),
    ):
        store.revoke_auth_token(token_hash(credentials.credentials))
        store.add_audit_log(action="LOGOUT", actor_role=user.role, actor_user_id=user.id, actor_name=user.name, actor_email=user.email, entity_type="USER", entity_id=user.id, status="SUCCESS")
        return {"success": True}

    return router
