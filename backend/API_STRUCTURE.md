# KWE AI Logistics Assistant API Structure

## Customer

### Customer - Chat
- `POST /api/customer/chat/stream`

### Customer - Sessions
- `POST /api/customer/sessions`
- `GET /api/customer/sessions`
- `GET /api/customer/sessions/default`
- `GET /api/customer/sessions/{session_id}/history`
- `DELETE /api/customer/sessions/{session_id}`

### Customer - Shipments
- Customer-safe shipment lookup/status endpoints.

Customer sessions are stored with `role=CUSTOMER` and cannot be reused by Worker endpoints.

## Worker

### Worker - Chat
- `POST /api/worker/chat`
- `POST /api/worker/chat/stream`

### Worker - Sessions
- `POST /api/worker/sessions`
- `GET /api/worker/sessions`
- `GET /api/worker/sessions/default`
- `GET /api/worker/sessions/{session_id}/history`
- `DELETE /api/worker/sessions/{session_id}`

### Worker - Shipments
- Full internal shipment/document-completeness endpoints.

### Worker - Documents / Review / RAG
- Upload and auto-classification
- Review/approve/reject
- Knowledge RAG and shipment-document RAG

Worker sessions are stored with `role=WORKER` and cannot be reused by Customer endpoints.

## Session migration
Existing databases created before role separation automatically receive a `sessions.role` column. Existing sessions default to `WORKER` to preserve the legacy internal-chat behavior.

## Legacy compatibility
Old `/session*`, `/sessions`, and `/api/agent/chat/stream` routes remain hidden from Swagger temporarily and are treated as Worker-only routes.
