from fastapi import APIRouter

from ..chat_common import ChatStreamRequest, build_chat_stream_response


def create_customer_chat_router(store, customer_agent, title_generator=None):
    router = APIRouter(
        prefix="/api/customer/chat",
        tags=["Customer - Chat"],
    )

    @router.post("/stream")
    def customer_chat_stream(req: ChatStreamRequest):
        return build_chat_stream_response(
            req=req,
            store=store,
            agent=customer_agent,
            session_role="CUSTOMER",
            title_generator=title_generator,
        )

    return router
