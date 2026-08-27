from typing import Optional

from ..db import ChatStore

from .compliance import get_required_documents

class LogisticsService:
    def __init__(self, store: ChatStore):
        self.store = store

    def find_shipment(self, query: str) -> Optional[dict]:
        """
        Find a shipment either by its main shipment ID
        or by one of its related reference values.
        """

        # First try the primary shipment ID
        shipment = self.store.get_shipment(query)

        # If not found, try related reference IDs
        if not shipment:
            shipment = self.store.find_shipment_by_reference(query)

        if not shipment:
            return None

        return self.get_shipment_summary(shipment.id)

    def check_missing_documents(
        self,
        shipment_id: str,
    ) -> dict | None:

        shipment = self.store.get_shipment(
            shipment_id
        )

        if not shipment:
            return None

        documents = (
            self.store.get_shipment_documents(
                shipment_id
            )
        )

        APPROVED_STATUSES = {
            "AUTO_APPROVED",
            "MANUALLY_APPROVED",
        }

        existing_types = {
            document.document_type
            for document in documents
            if document.status in APPROVED_STATUSES
        }

        required_types = get_required_documents(
            shipment.transport_mode,
            shipment.shipment_direction,
        )

        missing_types = (
            required_types - existing_types
        )

        return {
            "shipment_id": shipment.id,
            "transport_mode":
                shipment.transport_mode,
            "shipment_direction":
                shipment.shipment_direction,

            "required_documents":
                sorted(required_types),

            "available_documents":
                sorted(existing_types),

            "missing_documents":
                sorted(missing_types),

            "complete":
                len(missing_types) == 0,
        }

    def get_shipment_summary(self, shipment_id: str) -> Optional[dict]:
        shipment = self.store.get_shipment(shipment_id)

        if not shipment:
            return None

        references = self.store.get_shipment_references(shipment_id)
        documents = self.store.get_shipment_documents(shipment_id)

        return {
            "shipment": {
                "id": shipment.id,
                "customer_name": shipment.customer_name,
                "transport_mode": shipment.transport_mode,
                "shipment_direction": shipment.shipment_direction,
                "origin": shipment.origin,
                "destination": shipment.destination,
                "status": shipment.status,
            },
            "references": [
                {
                    "type": ref.reference_type,
                    "value": ref.reference_value,
                }
                for ref in references
            ],
            "documents": [
                {
                    "id": doc.id,
                    "type": doc.document_type,
                    "name": doc.document_name,
                    "source": doc.source_type,
                    "status": doc.status,
                }
                for doc in documents
            ],
        }

    def get_documents_by_source(
        self,
        shipment_id: str,
        source_prefix: str,
    ) -> dict | None:
        shipment = self.store.get_shipment(shipment_id)

        if not shipment:
            return None

        documents = self.store.get_shipment_documents(shipment_id)

        filtered_documents = [
            document
            for document in documents
            if document.source_type.upper().startswith(source_prefix.upper())
        ]

        return {
            "shipment_id": shipment.id,
            "source": source_prefix,
            "documents": [
                {
                    "id": document.id,
                    "type": document.document_type,
                    "name": document.document_name,
                    "source": document.source_type,
                    "status": document.status,
                }
                for document in filtered_documents
            ],
            "count": len(filtered_documents),
        }

    def get_customer_documents(
        self,
        shipment_id: str,
    ) -> dict | None:
        return self.get_documents_by_source(
            shipment_id,
            "CUSTOMER",
        )


    def get_kwe_documents(
        self,
        shipment_id: str,
    ) -> dict | None:
        return self.get_documents_by_source(
            shipment_id,
            "KWE",
        )


    def get_customs_documents(
        self,
        shipment_id: str,
    ) -> dict | None:
        return self.get_documents_by_source(
            shipment_id,
            "CUSTOMS",
        )


    def get_government_documents(
        self,
        shipment_id: str,
    ) -> dict | None:
        return self.get_documents_by_source(
            shipment_id,
            "GOVERNMENT",
        )


    def get_carrier_documents(
        self,
        shipment_id: str,
    ) -> dict | None:
        return self.get_documents_by_source(
            shipment_id,
            "CARRIER",
        )

    def resolve_shipment_from_classification(
        self,
        classification,
    ) -> dict | None:

        candidates = [
            classification.shipment_id,
            classification.awb_number,
            classification.bl_number,
            classification.po_number,
            classification.invoice_number,
            classification.customs_declaration_number,
            classification.permit_number,
        ]

        for candidate in candidates:
            if not candidate:
                continue

            result = self.find_shipment(
                candidate
            )

            if result:
                return result

        return None