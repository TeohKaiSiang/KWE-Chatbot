from __future__ import annotations

import json

from langchain.tools import tool


def build_agent_tools(
    logistics_tools,
    knowledge_base,
):

    @tool
    def find_shipment(query: str) -> str:
        """
        Find a shipment using a KWE shipment ID or related
        reference such as PO, invoice, AWB, B/L, customs
        declaration number, or permit number.
        """

        result = logistics_tools.find_shipment(
            query
        )

        return json.dumps(result)

    @tool
    def check_missing_documents(
        shipment_id: str,
    ) -> str:
        """
        Check whether a shipment is missing required
        logistics documents.
        """

        result = (
            logistics_tools.check_missing_documents(
                shipment_id
            )
        )

        return json.dumps(result)

    @tool
    def get_customer_documents(
        shipment_id: str,
    ) -> str:
        """
        Retrieve customer-provided documents for a shipment.
        """

        return json.dumps(
            logistics_tools.get_customer_documents(
                shipment_id
            )
        )

    @tool
    def get_kwe_documents(
        shipment_id: str,
    ) -> str:
        """
        Retrieve documents produced or maintained by KWE.
        """

        return json.dumps(
            logistics_tools.get_kwe_documents(
                shipment_id
            )
        )

    @tool
    def get_customs_documents(
        shipment_id: str,
    ) -> str:
        """
        Retrieve Royal Malaysian Customs related documents.
        """

        return json.dumps(
            logistics_tools.get_customs_documents(
                shipment_id
            )
        )

    @tool
    def get_government_documents(
        shipment_id: str,
    ) -> str:
        """
        Retrieve documents from Malaysian government
        agencies other than Customs.
        """

        return json.dumps(
            logistics_tools.get_government_documents(
                shipment_id
            )
        )

    @tool
    def get_carrier_documents(
        shipment_id: str,
    ) -> str:
        """
        Retrieve airline, shipping line, or other carrier
        documents for a shipment.
        """

        return json.dumps(
            logistics_tools.get_carrier_documents(
                shipment_id
            )
        )

    @tool
    def search_knowledge(
        query: str,
    ) -> str:
        """
        Search SOP, Customs, regulatory, and logistics knowledge.
        Returns the supporting source metadata together with the text.
        """
        results = knowledge_base.search(
            query=query,
            top_k=5,
        )

        if not results:
            return "No relevant logistics knowledge was found."

        simplified = []

        for result in results:
            simplified.append(
                {
                    "text": result.get("text"),
                    "source": result.get("source"),
                    "filename": result.get("filename"),
                    "page": result.get("page"),
                    "score": result.get("score"),
                }
            )

        return json.dumps(
            simplified,
            ensure_ascii=False,
        )

    @tool
    def search_shipment_documents(
        shipment_id: str,
        query: str,
        document_type: str = "",
    ) -> str:
        """
        Search uploaded and approved documents belonging to a shipment.
        Returns relevant text together with source file and page metadata.
        """

        results = knowledge_base.search_shipment_documents(
            shipment_id=shipment_id,
            query=query,
            document_type=(
                document_type if document_type else None
            ),
            top_k=5,
        )

        if not results:
            return "No matching shipment documents were found."

        simplified = []

        for result in results:
            simplified.append(
                {
                    "text": result.get("text"),
                    "source": result.get("source"),
                    "page": result.get("page"),
                    "shipment_id": result.get("shipment_id"),
                    "document_type": result.get("document_type"),
                    "source_type": result.get("source_type"),
                    "score": result.get("score"),
                }
            )

        return json.dumps(
            simplified,
            ensure_ascii=False,
        )

    return [
        find_shipment,
        check_missing_documents,
        get_customer_documents,
        get_kwe_documents,
        get_customs_documents,
        get_government_documents,
        get_carrier_documents,
        search_knowledge,
        search_shipment_documents,
    ]