from typing import Optional

from fastapi import APIRouter


def create_worker_rag_router(knowledge_base):
    router = APIRouter(
        prefix="/api/worker/rag",
        tags=["Worker - RAG"],
    )

    @router.get("/knowledge-search")
    def knowledge_search(query: str, top_k: int = 5):
        return {
            "success": True,
            "query": query,
            "results": knowledge_base.search(query=query, top_k=top_k),
        }

    @router.get("/shipment-search")
    def shipment_search(
        shipment_id: str,
        query: str,
        document_type: Optional[str] = None,
        top_k: int = 5,
    ):
        return {
            "success": True,
            "shipment_id": shipment_id,
            "document_type": document_type,
            "query": query,
            "results": knowledge_base.search_shipment_documents(
                shipment_id=shipment_id,
                query=query,
                document_type=document_type,
                top_k=top_k,
            ),
        }

    @router.post("/ingest-knowledge")
    def ingest_knowledge():
        count = knowledge_base.load_directory("backend/knowledge")
        return {"success": True, "chunks_ingested": count}

    return router
