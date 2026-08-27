"""Temporary backward-compatible routes.

These endpoints are intentionally hidden from Swagger. They allow the current
frontend to keep working while it is migrated to /api/worker/* and
/api/sessions/*.
"""
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .chat_common import ChatStreamRequest, build_chat_stream_response


class SessionResponse(BaseModel):
    session_id: str


def create_legacy_router(store, worker_agent, title_generator=None):
    router = APIRouter(include_in_schema=False)

    @router.post("/session", response_model=SessionResponse)
    def create_session():
        return SessionResponse(session_id=store.create_session(role="WORKER"))

    @router.get("/sessions")
    def get_sessions():
        return {"sessions": store.get_sessions(role="WORKER")}

    @router.get("/session/default", response_model=SessionResponse)
    def default_session():
        return SessionResponse(session_id=store.get_or_create_default_session(role="WORKER"))

    @router.get("/session/{session_id}/history")
    def get_history(session_id: str):
        if not store.session_exists(session_id, role="WORKER"):
            raise HTTPException(status_code=404, detail="session not found")
        history = store.get_history(session_id)
        return {
            "session_id": session_id,
            "messages": [
                {"role": m.role, "content": m.content, "created_at": m.created_at}
                for m in history
            ],
        }

    @router.delete("/session/{session_id}")
    def delete_session(session_id: str):
        if not store.session_exists(session_id, role="WORKER"):
            raise HTTPException(status_code=404, detail="session not found")
        store.delete_session(session_id, role="WORKER")
        return {"success": True, "session_id": session_id}

    @router.post("/api/agent/chat/stream")
    def legacy_worker_chat_stream(req: ChatStreamRequest):
        return build_chat_stream_response(
            req=req,
            store=store,
            agent=worker_agent,
            session_role="WORKER",
            title_generator=title_generator,
        )

    return router
