from backend.db import ChatStore


def test_add_and_filter_audit_logs(tmp_path):
    store = ChatStore(str(tmp_path / "audit.db"))
    store.add_audit_log(
        actor_user_id="USER-001",
        actor_name="Eugene Teoh",
        actor_email="eugene@example.com",
        action="DOCUMENT_COMPLETENESS_CHECK",
        shipment_id="KWE-TEST-001",
        status="MISSING_DOCUMENTS",
        details={"missing_documents": ["PACKING_LIST"]},
        latency_ms=12,
    )
    store.add_audit_log(
        action="DOCUMENT_REVIEW_APPROVE",
        shipment_id="KWE-TEST-001",
        document_id="DOC-1",
        status="MANUALLY_APPROVED",
    )

    logs = store.get_audit_logs(shipment_id="KWE-TEST-001")
    assert len(logs) == 2
    assert logs[0]["action"] == "DOCUMENT_REVIEW_APPROVE"

    filtered = store.get_audit_logs(action="DOCUMENT_COMPLETENESS_CHECK")
    assert len(filtered) == 1
    assert filtered[0]["details"]["missing_documents"] == ["PACKING_LIST"]
    assert filtered[0]["latency_ms"] == 12
    assert filtered[0]["actor_user_id"] == "USER-001"
    assert filtered[0]["actor_name"] == "Eugene Teoh"
    assert filtered[0]["actor_email"] == "eugene@example.com"
