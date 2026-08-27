from __future__ import annotations

import os
from typing import Literal, Optional

from pydantic import BaseModel, Field

from langchain_google_genai import ChatGoogleGenerativeAI


class DocumentClassification(BaseModel):
    document_type: Literal[
        "COMMERCIAL_INVOICE",
        "PACKING_LIST",
        "PURCHASE_ORDER",
        "AIR_WAYBILL",
        "HOUSE_AIR_WAYBILL",
        "BILL_OF_LADING",
        "HOUSE_BILL_OF_LADING",
        "BOOKING_CONFIRMATION",
        "SHIPPING_INSTRUCTION",
        "CUSTOMS_FORM_K1_IMPORT",
        "CUSTOMS_FORM_K2_EXPORT",
        "CUSTOMS_FORM_K8",
        "CUSTOMS_RELEASE",
        "DELIVERY_ORDER",
        "ARRIVAL_NOTICE",
        "CERTIFICATE_OF_ORIGIN",
        "EXPORT_PERMIT",
        "IMPORT_PERMIT",
        "PHYTOSANITARY_CERTIFICATE",
        "FOOD_HEALTH_CERTIFICATE",
        "UNKNOWN",
    ]

    source_type: Literal[
        "CUSTOMER",
        "KWE",
        "KWE_3PL",
        "KWE_CUSTOMS",
        "CARRIER",
        "CUSTOMS_RMCD",
        "GOVERNMENT_MITI",
        "GOVERNMENT_MAQIS",
        "GOVERNMENT_MOH",
        "EXPORTER",
        "UNKNOWN",
    ]

    shipment_id: Optional[str] = None

    po_number: Optional[str] = None
    invoice_number: Optional[str] = None
    awb_number: Optional[str] = None
    bl_number: Optional[str] = None
    container_number: Optional[str] = None
    customs_declaration_number: Optional[str] = None
    permit_number: Optional[str] = None

    confidence: float = Field(
        ge=0,
        le=1,
        description="Confidence between 0 and 1",
    )


class DocumentClassifier:
    def __init__(self):
        model_name = os.environ.get(
            "GEMINI_MODEL",
            "gemini-3.6-flash",
        )

        model = ChatGoogleGenerativeAI(
            model=model_name,
            temperature=0,
        )

        self.model = model.with_structured_output(
            schema=DocumentClassification.model_json_schema(),
            method="json_schema",
        )

    def classify(
        self,
        text: str,
    ) -> DocumentClassification:

        prompt = f"""
You are classifying a logistics/shipping document.

Determine:

1. document_type
2. source_type
3. shipment references appearing inside the document

Important rules:

- Extract only references explicitly visible in the document.
- Do not invent shipment IDs.
- AWB means Air Waybill.
- B/L means Bill of Lading.
- K1 is normally an import customs declaration.
- K2 is normally an export customs declaration.
- If you cannot determine a value, return null.
- Use UNKNOWN when document type or source cannot be determined.

Document text:

{text[:15000]}
"""

        result = self.model.invoke(prompt)

        return DocumentClassification(**result)