from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel


class SessionResponse(BaseModel):
    session_id: str
    role: str


def create_role_session_router(*, store, role: str, prefix: str, tag: str):
    role = role.upper()
    router = APIRouter(prefix=prefix, tags=[tag])

    def require_session(session_id: str) -> None:
        if not store.session_exists(session_id, role=role):
            raise HTTPException(
                status_code=404,
                detail=f"{role.lower()} session not found",
            )

    @router.post("", response_model=SessionResponse)
    def create_session():
        return SessionResponse(
            session_id=store.create_session(role=role),
            role=role,
        )

    @router.get("")
    def get_sessions():
        return {
            "role": role,
            "sessions": store.get_sessions(role=role),
        }

    @router.get("/default", response_model=SessionResponse)
    def default_session():
        return SessionResponse(
            session_id=store.get_or_create_default_session(role=role),
            role=role,
        )

    @router.get("/{session_id}/history")
    def get_history(session_id: str):
        require_session(session_id)
        history = store.get_history(session_id)
        return {
            "session_id": session_id,
            "role": role,
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at,
                }
                for m in history
            ],
        }

    @router.delete("/{session_id}")
    def delete_session(session_id: str):
        require_session(session_id)
        store.delete_session(session_id, role=role)
        return {
            "success": True,
            "session_id": session_id,
            "role": role,
        }

    return router
