from backend.db import ChatStore
from backend.data.mock_logistics import seed_additional_shipment_with_packing

store = ChatStore()
seed_additional_shipment_with_packing(store)

# show documents for the new shipment
shipment_id = "KWE-2026-001235"
with store._connect() as conn:
    rows = conn.execute(
        "SELECT id, document_type, document_name FROM documents WHERE shipment_id = ? ORDER BY created_at ASC",
        (shipment_id,),
    ).fetchall()
    print('Inserted documents for', shipment_id)
    for r in rows:
        print(r['id'], r['document_type'], '-', r['document_name'])
