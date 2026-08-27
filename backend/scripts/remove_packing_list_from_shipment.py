from backend.db import ChatStore

shipment_id = "KWE-2026-001235"
doc_type = "PACKING_LIST"

s = ChatStore()
with s._connect() as conn:
    before = conn.execute(
        "SELECT id, document_type, document_name FROM documents WHERE shipment_id = ?",
        (shipment_id,),
    ).fetchall()
    print("Before:", before)

    conn.execute(
        "DELETE FROM documents WHERE shipment_id = ? AND document_type = ?",
        (shipment_id, doc_type),
    )
    print("Deleted rows (total_changes):", conn.total_changes)

    after = conn.execute(
        "SELECT id, document_type, document_name FROM documents WHERE shipment_id = ?",
        (shipment_id,),
    ).fetchall()
    print("After:", after)
