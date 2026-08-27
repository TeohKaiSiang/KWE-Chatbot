from __future__ import annotations

import math
import os
import re
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


APPROVED_STATUSES = {"AUTO_APPROVED", "MANUALLY_APPROVED"}


class DocumentFacts(BaseModel):
    shipment_id: Optional[str] = None
    po_number: Optional[str] = None
    invoice_number: Optional[str] = None
    awb_number: Optional[str] = None
    bl_number: Optional[str] = None
    container_number: Optional[str] = None

    shipper: Optional[str] = None
    consignee: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None

    quantity: Optional[float] = None
    quantity_unit: Optional[str] = None
    gross_weight_kg: Optional[float] = Field(default=None, ge=0)
    net_weight_kg: Optional[float] = Field(default=None, ge=0)

    invoice_value: Optional[float] = Field(default=None, ge=0)
    currency: Optional[str] = None


class DocumentFactExtractor:
    """Use Gemini only for structured field extraction.

    The final consistency decision is deterministic and rule-based in
    ``compare_document_facts`` below.
    """

    def __init__(self):
        from langchain_google_genai import ChatGoogleGenerativeAI

        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")
        model = ChatGoogleGenerativeAI(model=model_name, temperature=0)
        self.model = model.with_structured_output(
            schema=DocumentFacts.model_json_schema(),
            method="json_schema",
        )

    def extract(self, text: str) -> DocumentFacts:
        prompt = f"""
You are extracting comparable logistics fields from ONE shipping document.

Rules:
- Extract only values explicitly present in the document.
- Never infer or invent a value.
- Convert gross/net weight to kilograms when the unit is clearly stated.
  1 metric tonne = 1000 kg; 1 lb = 0.45359237 kg.
- Keep quantity as the numeric cargo/package/item quantity stated by the document.
- quantity_unit should be a short unit such as PCS, PACKAGES, CARTONS, PALLETS, etc.
- invoice_value is the document's total commercial/invoice value, not freight-only cost.
- currency should be a three-letter code such as USD, MYR, JPY when visible.
- AWB means Air Waybill. B/L means Bill of Lading.
- Return null for fields that are not clearly present.

Document text:
{text[:18000]}
"""
        result = self.model.invoke(prompt)
        return DocumentFacts(**result)


def _norm_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()
    return re.sub(r"\s+", " ", value) or None


def _norm_ref(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = re.sub(r"[^A-Z0-9]", "", value.upper())
    return cleaned or None


def _norm_unit(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    unit = re.sub(r"[^A-Z]", "", value.upper())
    aliases = {
        "PC": "PCS",
        "PIECE": "PCS",
        "PIECES": "PCS",
        "PKG": "PACKAGES",
        "PACKAGE": "PACKAGES",
        "PACKAGES": "PACKAGES",
        "CTN": "CARTONS",
        "CARTON": "CARTONS",
        "CARTONS": "CARTONS",
        "PLT": "PALLETS",
        "PALLET": "PALLETS",
        "PALLETS": "PALLETS",
    }
    return aliases.get(unit, unit or None)


def _numeric_close(a: float, b: float, *, abs_tol: float, rel_tol: float) -> bool:
    return math.isclose(a, b, abs_tol=abs_tol, rel_tol=rel_tol)


def compare_document_facts(document_rows: list[dict]) -> dict:
    """Compare extracted facts using deterministic rules.

    ``document_rows`` must contain document metadata plus a ``facts`` dict.
    A field is comparable only when at least two approved documents provide it.
    """

    field_specs = {
        "gross_weight_kg": ("numeric", {"abs_tol": 1.0, "rel_tol": 0.01}),
        "net_weight_kg": ("numeric", {"abs_tol": 1.0, "rel_tol": 0.01}),
        "shipper": ("text", {}),
        "consignee": ("text", {}),
        "origin": ("text", {}),
        "destination": ("text", {}),
        "shipment_id": ("reference", {}),
        "po_number": ("reference", {}),
        "invoice_number": ("reference", {}),
        "awb_number": ("reference", {}),
        "bl_number": ("reference", {}),
        "container_number": ("reference", {}),
    }

    discrepancies: list[dict] = []
    consistent_fields: list[dict] = []
    skipped_fields: list[dict] = []

    def evidence_for(field: str) -> list[dict]:
        rows = []
        for doc in document_rows:
            value = (doc.get("facts") or {}).get(field)
            if value is not None and value != "":
                rows.append(
                    {
                        "document_id": doc["document_id"],
                        "document_type": doc["document_type"],
                        "document_name": doc["document_name"],
                        "value": value,
                    }
                )
        return rows

    for field, (kind, options) in field_specs.items():
        evidence = evidence_for(field)
        if len(evidence) < 2:
            skipped_fields.append({"field": field, "reason": "LESS_THAN_TWO_VALUES"})
            continue

        if kind == "numeric":
            base = float(evidence[0]["value"])
            same = all(
                _numeric_close(
                    base,
                    float(item["value"]),
                    abs_tol=options["abs_tol"],
                    rel_tol=options["rel_tol"],
                )
                for item in evidence[1:]
            )
        elif kind == "reference":
            normalized = [_norm_ref(str(item["value"])) for item in evidence]
            same = len(set(normalized)) == 1
        else:
            normalized = [_norm_text(str(item["value"])) for item in evidence]
            same = len(set(normalized)) == 1

        target = consistent_fields if same else discrepancies
        target.append({"field": field, "values": evidence})

    # Quantity is comparable only when the units agree.
    quantity_evidence = []
    for doc in document_rows:
        facts = doc.get("facts") or {}
        quantity = facts.get("quantity")
        if quantity is None:
            continue
        quantity_evidence.append(
            {
                "document_id": doc["document_id"],
                "document_type": doc["document_type"],
                "document_name": doc["document_name"],
                "value": quantity,
                "unit": facts.get("quantity_unit"),
                "normalized_unit": _norm_unit(facts.get("quantity_unit")),
            }
        )

    if len(quantity_evidence) >= 2:
        units = {item["normalized_unit"] for item in quantity_evidence}
        if None in units or len(units) != 1:
            skipped_fields.append({
                "field": "quantity",
                "reason": "INCOMPATIBLE_OR_MISSING_UNITS",
                "values": quantity_evidence,
            })
        else:
            base = float(quantity_evidence[0]["value"])
            same = all(
                _numeric_close(base, float(item["value"]), abs_tol=0.0, rel_tol=0.0)
                for item in quantity_evidence[1:]
            )
            target = consistent_fields if same else discrepancies
            target.append({"field": "quantity", "values": quantity_evidence})
    else:
        skipped_fields.append({"field": "quantity", "reason": "LESS_THAN_TWO_VALUES"})

    # Invoice value is comparable only within the same currency.
    invoice_evidence = []
    for doc in document_rows:
        facts = doc.get("facts") or {}
        value = facts.get("invoice_value")
        if value is None:
            continue
        currency = (facts.get("currency") or "").upper() or None
        invoice_evidence.append(
            {
                "document_id": doc["document_id"],
                "document_type": doc["document_type"],
                "document_name": doc["document_name"],
                "value": value,
                "currency": currency,
            }
        )

    if len(invoice_evidence) >= 2:
        currencies = {item["currency"] for item in invoice_evidence}
        if None in currencies or len(currencies) != 1:
            skipped_fields.append({
                "field": "invoice_value",
                "reason": "INCOMPATIBLE_OR_MISSING_CURRENCIES",
                "values": invoice_evidence,
            })
        else:
            base = float(invoice_evidence[0]["value"])
            same = all(
                _numeric_close(base, float(item["value"]), abs_tol=0.01, rel_tol=0.0001)
                for item in invoice_evidence[1:]
            )
            target = consistent_fields if same else discrepancies
            target.append({"field": "invoice_value", "values": invoice_evidence})
    else:
        skipped_fields.append({"field": "invoice_value", "reason": "LESS_THAN_TWO_VALUES"})

    comparable_count = len(discrepancies) + len(consistent_fields)
    if comparable_count == 0:
        status = "INSUFFICIENT_DATA"
    elif discrepancies:
        status = "DISCREPANCY_FOUND"
    else:
        status = "CONSISTENT"

    return {
        "status": status,
        "comparable_fields": comparable_count,
        "discrepancy_count": len(discrepancies),
        "discrepancies": discrepancies,
        "consistent_fields": consistent_fields,
        "skipped_fields": skipped_fields,
    }


class DocumentConsistencyChecker:
    def __init__(self, store, document_ingestion, extractor: DocumentFactExtractor | None = None):
        self.store = store
        self.document_ingestion = document_ingestion
        self.extractor = extractor or DocumentFactExtractor()

    def _get_facts(self, document) -> dict:
        cached = self.store.get_document_facts(document.id)
        if cached is not None:
            return cached

        if not document.file_path:
            return {}

        text = self.document_ingestion.extract_pdf_text(document.file_path)
        if not text.strip():
            return {}

        facts = self.extractor.extract(text).model_dump()
        self.store.save_document_facts(document.id, facts)
        return facts

    def check(self, shipment_id: str, *, refresh: bool = False) -> dict | None:
        shipment = self.store.get_shipment(shipment_id)
        if not shipment:
            return None

        approved_docs = [
            doc
            for doc in self.store.get_shipment_documents(shipment_id)
            if doc.status in APPROVED_STATUSES and doc.file_path
        ]

        if len(approved_docs) < 2:
            return {
                "shipment_id": shipment_id,
                "status": "INSUFFICIENT_DATA",
                "message": "At least two approved PDF documents are required for a consistency check.",
                "documents_checked": len(approved_docs),
                "documents": [
                    {
                        "document_id": doc.id,
                        "document_type": doc.document_type,
                        "document_name": doc.document_name,
                    }
                    for doc in approved_docs
                ],
                "comparable_fields": 0,
                "discrepancy_count": 0,
                "discrepancies": [],
                "consistent_fields": [],
                "skipped_fields": [],
            }

        rows = []
        extraction_errors = []
        for doc in approved_docs:
            try:
                if refresh:
                    # Re-extract and overwrite the cached structured facts.
                    text = self.document_ingestion.extract_pdf_text(doc.file_path)
                    facts_model = self.extractor.extract(text)
                    facts = facts_model.model_dump()
                    self.store.save_document_facts(doc.id, facts)
                else:
                    facts = self._get_facts(doc)
                rows.append(
                    {
                        "document_id": doc.id,
                        "document_type": doc.document_type,
                        "document_name": doc.document_name,
                        "facts": facts,
                    }
                )
            except Exception as exc:
                extraction_errors.append(
                    {
                        "document_id": doc.id,
                        "document_name": doc.document_name,
                        "error": str(exc),
                    }
                )

        result = compare_document_facts(rows)
        result.update(
            {
                "shipment_id": shipment_id,
                "documents_checked": len(rows),
                "documents": rows,
                "extraction_errors": extraction_errors,
            }
        )
        return result
