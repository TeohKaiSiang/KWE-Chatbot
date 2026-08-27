from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from .agent.customer_agent import CustomerLogisticsAgent
from .agent.langchain_agent import LangChainLogisticsAgent
from .api.auth import create_auth_router
from .auth import (
    create_auth_dependencies,
    token_hash,
    current_actor_user_id,
    current_actor_name,
    current_actor_email,
    current_actor_role,
)
from .api.customer.chat import create_customer_chat_router
from .api.customer.shipments import create_customer_shipment_router
from .api.legacy import create_legacy_router
from .api.sessions import create_role_session_router
from .api.system import create_system_router
from .api.worker.chat import create_worker_chat_router
from .api.worker.activity import create_worker_activity_router
from .api.worker.documents import create_worker_document_router
from .api.worker.rag import create_worker_rag_router
from .api.worker.review import create_worker_review_router
from .api.worker.shipments import create_worker_shipment_router
from .data.mock_logistics import seed_mock_logistics
from .db import ChatStore
from .documents.classifier import DocumentClassifier
from .documents.consistency import DocumentConsistencyChecker
from .logistics.service import LogisticsService
from .logistics.tools import LogisticsTools
from .rag.document_ingestion import DocumentIngestionService
from .rag.knowledge_base import KnowledgeBase


DB_PATH = os.environ.get("CHAT_DB_PATH", "chat.db")
DOCUMENT_CONFIDENCE_THRESHOLD = float(
    os.environ.get("DOCUMENT_CONFIDENCE_THRESHOLD", "0.85")
)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = PROJECT_ROOT / "backend" / "uploads"


class ActorContextMiddleware:
    """Bind an authenticated staff identity to the whole ASGI request.

    Worker endpoints still use the normal FastAPI auth dependency for access
    control. This middleware only makes the already-issued Bearer identity
    available to audit logging, including inside sync/threadpool endpoints.
    """

    def __init__(self, app, store: ChatStore):
        self.app = app
        self.store = store

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        actor_tokens = []
        try:
            path = scope.get("path", "")
            if path.startswith("/api/worker") or path.startswith("/api/agent"):
                headers = {
                    key.decode("latin-1").lower(): value.decode("latin-1")
                    for key, value in scope.get("headers", [])
                }
                authorization = headers.get("authorization", "")
                if authorization.lower().startswith("bearer "):
                    raw_token = authorization[7:].strip()
                    if raw_token:
                        user = self.store.get_user_by_token_hash(token_hash(raw_token))
                        if user and user.get("is_active"):
                            actor_tokens = [
                                (current_actor_user_id, current_actor_user_id.set(user["id"])),
                                (current_actor_name, current_actor_name.set(user["name"])),
                                (current_actor_email, current_actor_email.set(user["email"])),
                                (current_actor_role, current_actor_role.set(user["role"])),
                            ]

            await self.app(scope, receive, send)
        finally:
            for context_var, context_token in reversed(actor_tokens):
                context_var.reset(context_token)


app = FastAPI(
    title="KWE AI Logistics Assistant",
    version="2.0",
    description=(
        "Role-separated logistics assistant APIs for KWE customers and KWE "
        "workers, including agent streaming, document processing and RAG."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo only; restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Shared application services
# ---------------------------------------------------------------------------
store = ChatStore(DB_PATH)
get_current_user, require_worker = create_auth_dependencies(store)
app.add_middleware(ActorContextMiddleware, store=store)
seed_mock_logistics(store)

logistics_service = LogisticsService(store)
logistics_tools = LogisticsTools(logistics_service)

knowledge_base = KnowledgeBase()
knowledge_chunks = knowledge_base.load_directory("backend/knowledge")
print(f"Loaded {knowledge_chunks} knowledge chunks.")

document_ingestion = DocumentIngestionService(knowledge_base)
document_classifier = DocumentClassifier()
document_consistency_checker = DocumentConsistencyChecker(
    store=store,
    document_ingestion=document_ingestion,
)

# Worker gets the complete operational + RAG tool set.
worker_agent = LangChainLogisticsAgent(
    logistics_tools=logistics_tools,
    knowledge_base=knowledge_base,
)

# Customer gets a deliberately restricted tool set.
customer_agent = CustomerLogisticsAgent(
    logistics_tools=logistics_tools,
)

def generate_title(message: str) -> str:
    return worker_agent.generate_title(message)


# ---------------------------------------------------------------------------
# Organized API routers / Swagger subtopics
# ---------------------------------------------------------------------------
app.include_router(create_auth_router(store, get_current_user))
app.include_router(
    create_customer_chat_router(store, customer_agent, generate_title)
)
app.include_router(
    create_customer_shipment_router(logistics_service)
)
app.include_router(
    create_worker_chat_router(store, worker_agent, generate_title),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_worker_shipment_router(
        logistics_tools,
        consistency_checker=document_consistency_checker,
        store=store,
    ),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_worker_document_router(
        store=store,
        logistics_service=logistics_service,
        document_ingestion=document_ingestion,
        document_classifier=document_classifier,
        project_root=PROJECT_ROOT,
        upload_dir=UPLOAD_DIR,
        confidence_threshold=DOCUMENT_CONFIDENCE_THRESHOLD,
    ),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_worker_review_router(store, document_ingestion),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_worker_activity_router(store),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_worker_rag_router(knowledge_base),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_role_session_router(
        store=store,
        role="CUSTOMER",
        prefix="/api/customer/sessions",
        tag="Customer - Sessions",
    )
)
app.include_router(
    create_role_session_router(
        store=store,
        role="WORKER",
        prefix="/api/worker/sessions",
        tag="Worker - Sessions",
    ),
    dependencies=[Depends(require_worker)],
)
app.include_router(
    create_system_router(DB_PATH)
)

# Temporary hidden aliases so the current frontend keeps working while its
# URLs are migrated from /api/agent/chat/stream + /session*.
app.include_router(
    create_legacy_router(store, worker_agent, generate_title),
    dependencies=[Depends(require_worker)],
)
