from fastapi import APIRouter, Query
from typing import Optional


def create_worker_activity_router(store):
    router = APIRouter(
        prefix="/api/worker/activity",
        tags=["Worker - Activity Log"],
    )

    @router.get("")
    def get_activity_logs(
        action: Optional[str] = None,
        status: Optional[str] = None,
        shipment_id: Optional[str] = None,
        document_id: Optional[str] = None,
        limit: int = Query(100, ge=1, le=500),
    ):
        logs = store.get_audit_logs(
            action=action,
            status=status,
            shipment_id=shipment_id,
            document_id=document_id,
            limit=limit,
        )
        return {"success": True, "count": len(logs), "logs": logs}

    return router
