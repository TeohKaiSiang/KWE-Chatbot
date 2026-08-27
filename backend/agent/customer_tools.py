from __future__ import annotations

import json

from langchain.tools import tool


CUSTOMER_DOCUMENT_TYPES = {
    "PURCHASE_ORDER",
    "COMMERCIAL_INVOICE",
    "PACKING_LIST",
    "SHIPPING_INSTRUCTION",
    "CERTIFICATE_OF_ORIGIN",
}


def build_customer_tools(logistics_tools):
    """Build the restricted tool set exposed to customer-facing chat."""

    service = logistics_tools.service

    @tool
    def find_shipment(query: str) -> str:
        """
        Find a shipment using a KWE shipment ID or a customer-facing
        reference such as PO, invoice, AWB or B/L.

        Returns only customer-safe shipment information. Internal KWE,
        Customs and government document records are intentionally omitted.
        """
        result = service.find_shipment(query)
        if not result:
            return json.dumps({
                "success": False,
                "error": f"No shipment found for reference: {query}",
            })

        shipment = result["shipment"]
        public_reference_types = {
            "PO_NUMBER",
            "INVOICE_NUMBER",
            "BOOKING_NUMBER",
            "AWB_NUMBER",
            "BL_NUMBER",
            "CONTAINER_NUMBER",
        }
        references = [
            ref for ref in result.get("references", [])
            if ref.get("type") in public_reference_types
        ]

        safe = {
            "success": True,
            "data": {
                "shipment": {
                    "id": shipment["id"],
                    "customer_name": shipment["customer_name"],
                    "transport_mode": shipment["transport_mode"],
                    "shipment_direction": shipment["shipment_direction"],
                    "origin": shipment["origin"],
                    "destination": shipment["destination"],
                    "status": shipment["status"],
                },
                "references": references,
            },
        }
        return json.dumps(safe, ensure_ascii=False)

    @tool
    def get_customer_documents(shipment_id: str) -> str:
        """Return only customer-provided documents for a shipment."""
        return json.dumps(
            logistics_tools.get_customer_documents(shipment_id),
            ensure_ascii=False,
        )

    @tool
    def check_customer_action_required(shipment_id: str) -> str:
        """
        Check whether common customer-supplied shipment documents are
        missing. This does not expose internal KWE, Customs or government
        documents and does not replace the worker compliance check.
        """
        shipment = service.store.get_shipment(shipment_id)
        if not shipment:
            return json.dumps({
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            })

        documents = service.store.get_shipment_documents(shipment_id)
        available = {
            d.document_type
            for d in documents
            if d.status in {"AUTO_APPROVED", "MANUALLY_APPROVED"}
        }

        required_customer = {
            "COMMERCIAL_INVOICE",
            "PACKING_LIST",
        }

        # Export operations commonly need shipping instructions from the
        # customer/exporter in this demo workflow.
        if shipment.shipment_direction == "EXPORT":
            required_customer.add("SHIPPING_INSTRUCTION")

        missing = sorted(required_customer - available)

        return json.dumps({
            "success": True,
            "data": {
                "shipment_id": shipment_id,
                "required_customer_documents": sorted(required_customer),
                "available_customer_document_types": sorted(
                    CUSTOMER_DOCUMENT_TYPES & available
                ),
                "missing_customer_documents": missing,
                "action_required": bool(missing),
            },
        }, ensure_ascii=False)

    return [
        find_shipment,
        get_customer_documents,
        check_customer_action_required,
    ]
