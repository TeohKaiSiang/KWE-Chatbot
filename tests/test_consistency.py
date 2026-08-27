from backend.documents.consistency import compare_document_facts


def _doc(doc_id, doc_type, **facts):
    return {
        "document_id": doc_id,
        "document_type": doc_type,
        "document_name": f"{doc_id}.pdf",
        "facts": facts,
    }


def test_consistency_detects_weight_discrepancy():
    result = compare_document_facts([
        _doc("a", "COMMERCIAL_INVOICE", gross_weight_kg=2000, destination="Tokyo"),
        _doc("b", "PACKING_LIST", gross_weight_kg=2100, destination="Tokyo"),
    ])
    assert result["status"] == "DISCREPANCY_FOUND"
    assert any(item["field"] == "gross_weight_kg" for item in result["discrepancies"])
    assert any(item["field"] == "destination" for item in result["consistent_fields"])


def test_consistency_allows_small_weight_rounding():
    result = compare_document_facts([
        _doc("a", "COMMERCIAL_INVOICE", gross_weight_kg=2000),
        _doc("b", "PACKING_LIST", gross_weight_kg=2001),
    ])
    assert result["status"] == "CONSISTENT"


def test_quantity_requires_matching_units():
    result = compare_document_facts([
        _doc("a", "COMMERCIAL_INVOICE", quantity=10, quantity_unit="PCS"),
        _doc("b", "PACKING_LIST", quantity=10, quantity_unit="PACKAGES"),
    ])
    assert result["status"] == "INSUFFICIENT_DATA"
    quantity = next(item for item in result["skipped_fields"] if item["field"] == "quantity")
    assert quantity["reason"] == "INCOMPATIBLE_OR_MISSING_UNITS"
