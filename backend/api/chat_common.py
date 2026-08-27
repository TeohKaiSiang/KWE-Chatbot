from __future__ import annotations

import json
from typing import Optional

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel


class ChatStreamRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


def build_chat_stream_response(
    *,
    req,
    store,
    agent,
    session_role: str,
    title_generator=None,
):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message must not be empty")

    session_role = session_role.upper()

    # A session can only be reused by the role that created it. This prevents
    # customer conversation history from being passed to the worker agent and
    # vice versa.
    if req.session_id:
        session_id = req.session_id
        if not store.session_exists(session_id, role=session_role):
            raise HTTPException(
                status_code=403,
                detail=f"session is not a {session_role.lower()} session",
            )
    else:
        session_id = store.create_session(role=session_role)

    # Read history BEFORE writing the current user message, otherwise the
    # current message would be sent to the agent twice.
    history = store.to_llm_messages(session_id, limit=20)
    store.add_message(session_id, "user", req.message)

    if not any(m["role"] == "user" for m in history) and title_generator:
        try:
            title = title_generator(req.message)
            if title and title.strip():
                store.update_session_title(session_id, title.strip())
                print(f"Session title updated: {session_id} -> {title.strip()}")
        except Exception as exc:
            print("Title generation failed:", repr(exc))

    def event_stream():
        assembled: list[str] = []

        yield (
            "event: session\n"
            f"data: {json.dumps({'session_id': session_id, 'role': session_role})}\n\n"
        )

        try:
            for token in agent.stream(message=req.message, history=history):
                assembled.append(token)
                yield (
                    "event: token\n"
                    f"data: {json.dumps({'token': token})}\n\n"
                )
        except Exception as exc:
            print("AGENT STREAM ERROR:", repr(exc))
            yield (
                "event: error\n"
                f"data: {json.dumps({'error': str(exc)})}\n\n"
            )
            return

        full_reply = "".join(assembled)
        if full_reply.strip():
            store.add_message(session_id, "assistant", full_reply)

        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
