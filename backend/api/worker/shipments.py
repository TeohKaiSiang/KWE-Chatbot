from time import perf_counter
from fastapi import APIRouter


def create_worker_shipment_router(logistics_tools, consistency_checker=None, store=None):
    router = APIRouter(
        prefix="/api/worker/shipments",
        tags=["Worker - Shipments"],
    )

    def audit(action, *, shipment_id=None, status="SUCCESS", details=None, started=None):
        if store is None:
            return
        latency_ms = int((perf_counter() - started) * 1000) if started is not None else None
        store.add_audit_log(
            action=action,
            actor_role="WORKER",
            entity_type="SHIPMENT",
            entity_id=shipment_id,
            shipment_id=shipment_id,
            status=status,
            details=details,
            latency_ms=latency_ms,
        )

    @router.get("/search/{query}")
    def search_shipment(query: str):
        started = perf_counter()
        result = logistics_tools.find_shipment(query)
        shipment_id = ((result or {}).get("data") or {}).get("shipment", {}).get("id")
        audit("SHIPMENT_SEARCH", shipment_id=shipment_id, status="SUCCESS" if shipment_id else "NOT_FOUND", details={"query": query}, started=started)
        return result

    @router.get("/{shipment_id}")
    def get_shipment(shipment_id: str):
        return logistics_tools.get_shipment(shipment_id)

    @router.get("/{shipment_id}/document-check")
    def document_check(shipment_id: str):
        started = perf_counter()
        result = logistics_tools.check_missing_documents(shipment_id)
        data = (result or {}).get("data") or {}
        audit(
            "DOCUMENT_COMPLETENESS_CHECK",
            shipment_id=shipment_id,
            status="COMPLETE" if data.get("complete") else "MISSING_DOCUMENTS",
            details={"missing_documents": data.get("missing_documents", [])},
            started=started,
        )
        return result

    @router.get("/{shipment_id}/consistency-check")
    def consistency_check(shipment_id: str, refresh: bool = False):
        started = perf_counter()
        if consistency_checker is None:
            audit("DOCUMENT_CONSISTENCY_CHECK", shipment_id=shipment_id, status="ERROR", details={"error": "not configured"}, started=started)
            return {"success": False, "error": "Consistency checker is not configured."}

        result = consistency_checker.check(shipment_id, refresh=refresh)
        if result is None:
            audit("DOCUMENT_CONSISTENCY_CHECK", shipment_id=shipment_id, status="NOT_FOUND", started=started)
            return {"success": False, "error": f"Shipment {shipment_id} was not found."}

        audit(
            "DOCUMENT_CONSISTENCY_CHECK",
            shipment_id=shipment_id,
            status=result.get("status", "SUCCESS"),
            details={"discrepancy_count": len(result.get("discrepancies", [])), "refresh": refresh},
            started=started,
        )
        return {"success": True, "data": result}

    @router.get("/{shipment_id}/documents/customer")
    def customer_documents(shipment_id: str):
        return logistics_tools.get_customer_documents(shipment_id)

    @router.get("/{shipment_id}/documents/kwe")
    def kwe_documents(shipment_id: str):
        return logistics_tools.get_kwe_documents(shipment_id)

    @router.get("/{shipment_id}/documents/customs")
    def customs_documents(shipment_id: str):
        return logistics_tools.get_customs_documents(shipment_id)

    @router.get("/{shipment_id}/documents/government")
    def government_documents(shipment_id: str):
        return logistics_tools.get_government_documents(shipment_id)

    @router.get("/{shipment_id}/documents/carrier")
    def carrier_documents(shipment_id: str):
        return logistics_tools.get_carrier_documents(shipment_id)

    return router
