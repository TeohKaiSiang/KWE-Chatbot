from fastapi import APIRouter, HTTPException


def create_customer_shipment_router(logistics_service):
    router = APIRouter(
        prefix="/api/customer/shipments",
        tags=["Customer - Shipments"],
    )

    def resolve(reference: str):
        result = logistics_service.find_shipment(reference)
        if not result:
            raise HTTPException(status_code=404, detail="Shipment not found")
        return result

    @router.get("/{reference}/status")
    def get_status(reference: str):
        result = resolve(reference)
        shipment = result["shipment"]
        return {
            "success": True,
            "data": {
                "shipment_id": shipment["id"],
                "customer_name": shipment["customer_name"],
                "transport_mode": shipment["transport_mode"],
                "shipment_direction": shipment["shipment_direction"],
                "origin": shipment["origin"],
                "destination": shipment["destination"],
                "status": shipment["status"],
            },
        }

    @router.get("/{reference}/documents")
    def get_documents(reference: str):
        result = resolve(reference)
        shipment_id = result["shipment"]["id"]
        documents = logistics_service.get_customer_documents(shipment_id)
        return {"success": True, "data": documents}

    @router.get("/{reference}/action-required")
    def action_required(reference: str):
        result = resolve(reference)
        shipment_id = result["shipment"]["id"]
        documents = logistics_service.store.get_shipment_documents(shipment_id)
        available = {
            d.document_type
            for d in documents
            if d.status in {"AUTO_APPROVED", "MANUALLY_APPROVED"}
        }
        required = {"COMMERCIAL_INVOICE", "PACKING_LIST"}
        if result["shipment"]["shipment_direction"] == "EXPORT":
            required.add("SHIPPING_INSTRUCTION")
        missing = sorted(required - available)
        return {
            "success": True,
            "data": {
                "shipment_id": shipment_id,
                "missing_customer_documents": missing,
                "action_required": bool(missing),
            },
        }

    return router
