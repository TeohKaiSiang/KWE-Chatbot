from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional


class DocumentApprovalRequest(BaseModel):
    shipment_id: str
    document_type: str
    source_type: str


class DocumentRejectRequest(BaseModel):
    reason: Optional[str] = None


def create_worker_review_router(store, document_ingestion):
    router = APIRouter(
        prefix="/api/worker/review",
        tags=["Worker - Review"],
    )

    @router.get("")
    def get_documents_for_review():
        documents = store.get_documents_needing_review()
        return {
            "success": True,
            "count": len(documents),
            "documents": [
                {
                    "id": d.id,
                    "shipment_id": d.shipment_id,
                    "document_type": d.document_type,
                    "document_name": d.document_name,
                    "source_type": d.source_type,
                    "status": d.status,
                    "confidence": d.classification_confidence,
                    "review_reason": d.review_reason,
                    "file_path": d.file_path,
                }
                for d in documents
            ],
        }

    @router.post("/{document_id}/approve")
    def approve_document(document_id: str, req: DocumentApprovalRequest):
        document = store.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        if document.status != "NEEDS_REVIEW":
            raise HTTPException(status_code=400, detail="Document is not waiting for review")
        if not store.get_shipment(req.shipment_id):
            raise HTTPException(status_code=404, detail="Shipment not found")
        if not document.file_path:
            raise HTTPException(status_code=400, detail="Document file path is missing")

        chunk_count = document_ingestion.ingest_pdf(
            file_path=document.file_path,
            shipment_id=req.shipment_id,
            document_type=req.document_type,
            source_type=req.source_type,
        )
        store.update_document_review(
            document_id=document_id,
            shipment_id=req.shipment_id,
            document_type=req.document_type,
            source_type=req.source_type,
            status="MANUALLY_APPROVED",
        )
        store.add_audit_log(
            action="DOCUMENT_REVIEW_APPROVE",
            actor_role="WORKER",
            entity_type="DOCUMENT",
            entity_id=document_id,
            shipment_id=req.shipment_id,
            document_id=document_id,
            status="MANUALLY_APPROVED",
            details={"document_type": req.document_type, "source_type": req.source_type},
        )
        return {
            "success": True,
            "document_id": document_id,
            "shipment_id": req.shipment_id,
            "document_type": req.document_type,
            "source_type": req.source_type,
            "status": "MANUALLY_APPROVED",
            "chunks_ingested": chunk_count,
        }

    @router.post("/{document_id}/reject")
    def reject_document(document_id: str, req: DocumentRejectRequest):
        document = store.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        if document.status != "NEEDS_REVIEW":
            raise HTTPException(
                status_code=400,
                detail="Only documents waiting for review can be rejected",
            )
        store.reject_document(document_id=document_id, reason=req.reason)
        store.add_audit_log(
            action="DOCUMENT_REVIEW_REJECT",
            actor_role="WORKER",
            entity_type="DOCUMENT",
            entity_id=document_id,
            document_id=document_id,
            status="REJECTED",
            details={"reason": req.reason},
        )
        return {
            "success": True,
            "document_id": document_id,
            "status": "REJECTED",
            "reason": req.reason,
        }

    return router
