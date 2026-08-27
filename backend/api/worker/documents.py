from __future__ import annotations

import uuid
from pathlib import Path
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
def create_worker_document_router(
    *,
    store,
    logistics_service,
    document_ingestion,
    document_classifier,
    project_root: Path,
    upload_dir: Path,
    confidence_threshold: float,
):
    router = APIRouter(
        prefix="/api/worker/documents",
        tags=["Worker - Documents"],
    )

    def audit(action, *, shipment_id=None, document_id=None, status="SUCCESS", details=None):
        store.add_audit_log(
            action=action,
            actor_role="WORKER",
            entity_type="DOCUMENT",
            entity_id=document_id,
            shipment_id=shipment_id,
            document_id=document_id,
            status=status,
            details=details,
        )

    def save_upload(file: UploadFile) -> tuple[str, Path, str]:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is missing")
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        upload_dir.mkdir(parents=True, exist_ok=True)
        document_id = str(uuid.uuid4())
        file_path = upload_dir / f"{document_id}_{file.filename}"
        stored_file_path = str(file_path.relative_to(project_root))
        return document_id, file_path, stored_file_path

    @router.get("")
    def get_documents():
        documents = store.get_all_documents()
        results = []
        for document in documents:
            path = Path(document.file_path) if document.file_path else None
            if path and not path.is_absolute():
                path = project_root / path
            results.append({
                "id": document.id,
                "shipment_id": document.shipment_id,
                "document_type": document.document_type,
                "document_name": document.document_name,
                "source_type": document.source_type,
                "file_path": document.file_path,
                "file_exists": bool(path and path.exists()),
                "status": document.status,
                "classification_confidence": document.classification_confidence,
                "review_reason": document.review_reason,
            })
        return {"success": True, "count": len(results), "documents": results}

    @router.get("/{document_id}/file")
    def get_document_file(document_id: str):
        document = store.get_document(document_id)
        if not document or not document.file_path:
            raise HTTPException(status_code=404, detail="Document file not found")

        file_path = Path(document.file_path)
        if not file_path.is_absolute():
            file_path = project_root / file_path
        try:
            file_path = file_path.resolve()
            file_path.relative_to(project_root.resolve())
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Document file not found") from exc
        if not file_path.is_file():
            raise HTTPException(status_code=404, detail="Document file not found")

        return FileResponse(file_path, media_type="application/pdf", content_disposition_type="inline")

    @router.post("/upload")
    async def upload_document(
        shipment_id: str = Form(...),
        document_type: str = Form(...),
        source_type: str = Form(...),
        file: UploadFile = File(...),
    ):
        if not store.get_shipment(shipment_id):
            raise HTTPException(status_code=404, detail="Shipment not found")

        document_id, file_path, stored_file_path = save_upload(file)
        file_path.write_bytes(await file.read())

        try:
            chunk_count = document_ingestion.ingest_pdf(
                file_path=stored_file_path,
                shipment_id=shipment_id,
                document_type=document_type,
                source_type=source_type,
            )
            store.add_document(
                document_id=document_id,
                shipment_id=shipment_id,
                document_type=document_type,
                document_name=file.filename,
                source_type=source_type,
                file_path=stored_file_path,
                status="AUTO_APPROVED",
            )
        except Exception as exc:
            if file_path.exists():
                file_path.unlink()
            raise HTTPException(status_code=500, detail=str(exc))

        audit(
            "DOCUMENT_UPLOAD",
            shipment_id=shipment_id,
            document_id=document_id,
            status="AUTO_APPROVED",
            details={"filename": file.filename, "document_type": document_type, "source_type": source_type},
        )
        return {
            "success": True,
            "document_id": document_id,
            "shipment_id": shipment_id,
            "document_type": document_type,
            "source_type": source_type,
            "filename": file.filename,
            "file_path": stored_file_path,
            "chunks_ingested": chunk_count,
        }

    @router.post("/auto-upload")
    async def auto_upload_document(file: UploadFile = File(...)):
        document_id, file_path, stored_file_path = save_upload(file)
        file_path.write_bytes(await file.read())

        try:
            text = document_ingestion.extract_pdf_text(stored_file_path)
            if not text.strip():
                raise HTTPException(status_code=400, detail="No readable text was found in the PDF.")

            classification = document_classifier.classify(text)

            if classification.confidence < confidence_threshold:
                store.add_document(
                    document_id=document_id,
                    shipment_id=None,
                    document_type=classification.document_type,
                    document_name=file.filename,
                    source_type=classification.source_type,
                    file_path=stored_file_path,
                    status="NEEDS_REVIEW",
                    classification_confidence=classification.confidence,
                    review_reason="LOW_CLASSIFICATION_CONFIDENCE",
                )
                audit(
                    "DOCUMENT_AUTO_UPLOAD",
                    document_id=document_id,
                    status="NEEDS_REVIEW",
                    details={"filename": file.filename, "reason": "LOW_CLASSIFICATION_CONFIDENCE", "confidence": classification.confidence},
                )
                return {
                    "success": True,
                    "status": "NEEDS_REVIEW",
                    "reason": "LOW_CLASSIFICATION_CONFIDENCE",
                    "document_id": document_id,
                    "filename": file.filename,
                    "classification": classification.model_dump(),
                    "threshold": confidence_threshold,
                }

            shipment_result = logistics_service.resolve_shipment_from_classification(classification)
            if not shipment_result:
                store.add_document(
                    document_id=document_id,
                    shipment_id=None,
                    document_type=classification.document_type,
                    document_name=file.filename,
                    source_type=classification.source_type,
                    file_path=stored_file_path,
                    status="NEEDS_REVIEW",
                    classification_confidence=classification.confidence,
                    review_reason="SHIPMENT_NOT_FOUND",
                )
                audit(
                    "DOCUMENT_AUTO_UPLOAD",
                    document_id=document_id,
                    status="NEEDS_REVIEW",
                    details={"filename": file.filename, "reason": "SHIPMENT_NOT_FOUND", "confidence": classification.confidence},
                )
                return {
                    "success": True,
                    "status": "NEEDS_REVIEW",
                    "reason": "SHIPMENT_NOT_FOUND",
                    "document_id": document_id,
                    "filename": file.filename,
                    "classification": classification.model_dump(),
                }

            shipment_id = shipment_result["shipment"]["id"]
            chunk_count = document_ingestion.ingest_pdf(
                file_path=stored_file_path,
                shipment_id=shipment_id,
                document_type=classification.document_type,
                source_type=classification.source_type,
            )
            store.add_document(
                document_id=document_id,
                shipment_id=shipment_id,
                document_type=classification.document_type,
                document_name=file.filename,
                source_type=classification.source_type,
                file_path=stored_file_path,
                status="AUTO_APPROVED",
                classification_confidence=classification.confidence,
                review_reason=None,
            )

            audit(
                "DOCUMENT_AUTO_UPLOAD",
                shipment_id=shipment_id,
                document_id=document_id,
                status="AUTO_APPROVED",
                details={"filename": file.filename, "document_type": classification.document_type, "confidence": classification.confidence},
            )
            return {
                "success": True,
                "status": "AUTO_APPROVED",
                "document_id": document_id,
                "shipment_id": shipment_id,
                "filename": file.filename,
                "classification": classification.model_dump(),
                "chunks_ingested": chunk_count,
            }
        except HTTPException:
            raise
        except Exception as exc:
            if file_path.exists():
                file_path.unlink()
            raise HTTPException(status_code=500, detail=str(exc))

    return router
