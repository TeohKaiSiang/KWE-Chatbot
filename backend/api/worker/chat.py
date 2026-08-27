from fastapi import APIRouter, HTTPException

from ..chat_common import ChatStreamRequest, build_chat_stream_response


def create_worker_chat_router(store, worker_agent, title_generator=None):
    router = APIRouter(
        prefix="/api/worker/chat",
        tags=["Worker - Chat"],
    )

    @router.post("")
    def worker_chat(req: ChatStreamRequest):
        if not req.message.strip():
            raise HTTPException(status_code=400, detail="message must not be empty")
        history = []
        if req.session_id:
            if not store.session_exists(req.session_id, role="WORKER"):
                raise HTTPException(status_code=404, detail="session not found")
            history = store.to_llm_messages(req.session_id, limit=20)
        return {
            "success": True,
            "answer": worker_agent.chat(req.message, history=history),
        }

    @router.post("/stream")
    def worker_chat_stream(req: ChatStreamRequest):
        return build_chat_stream_response(
            req=req,
            store=store,
            agent=worker_agent,
            session_role="WORKER",
            title_generator=title_generator,
        )

    return router
