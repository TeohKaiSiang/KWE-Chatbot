# KWE AI Logistics Assistant

An AI-powered logistics document intelligence and shipment assistant
prototype built with **FastAPI, Vue 3, Gemini, LangChain, SQLite,
PostgreSQL/pgvector, RAG, document classification, and Docker**.

The prototype is designed around a shipment-centric workflow: users can
search shipments using related references, ask natural-language
questions, retrieve shipment documents, check missing documents, upload
PDFs for AI classification, and route uncertain classifications to human
review.

## 1. Current Implementation Status

### Implemented

-   Customer and KWE staff interfaces
-   Separate `/customer` and `/staff` frontend entry points
-   Real staff registration/login/logout using bearer access tokens
-   `/login` and `/register` connected to backend authentication
-   Role-separated customer and worker API routes
-   Streaming chatbot responses using Server-Sent Events (SSE)
-   Persistent chat sessions and message history
-   Shipment lookup using shipment ID or related references
-   Shipment/document relationship storage
-   Customer, KWE, customs, government, and carrier document retrieval
-   Missing-document/completeness checking
-   PDF upload and text extraction
-   AI document classification and structured metadata/reference
    extraction
-   Automatic shipment matching from extracted references
-   Confidence-based automatic approval
-   Human-in-the-loop document review for uncertain or unmatched uploads
-   Manual document approve/reject workflow
-   RAG knowledge retrieval
-   RAG retrieval over uploaded shipment documents
-   PostgreSQL + pgvector vector store
-   Mock/simulated logistics data for the prototype
-   Docker Compose deployment
-   Persistent Docker volumes for chat data, uploaded PDFs, and pgvector
    data
-   Basic backend/frontend automated tests
-   Persistent audit trail for key staff shipment/document/review actions
-   Activity Log UI with action, status, and shipment filters
-   Cross-document consistency checking with cached structured facts and deterministic comparison rules
-   Staff Consistency Check page with discrepancy evidence by document

### Partially Implemented

-   **Entity/reference resolution:** related shipment references and
    extracted document references are supported, but advanced
    fuzzy/entity matching is not implemented.
-   **Confidence scoring:** document-classification confidence is
    implemented, but broader confidence scoring for shipment/entity
    resolution is not.
-   **Shipment-status reasoning:** shipment status can be retrieved and
    discussed by the agent, but a dedicated multi-source status
    reasoning engine is not implemented.
-   **Evidence/explainability:** RAG results contain source metadata and
    the agent can use retrieved evidence, but a complete end-user
    citation/evidence UI is not implemented.
-   **Access control:** worker routes now require an authenticated `WORKER` account. Customer and worker tool sets remain separated. This is prototype-level RBAC, not enterprise SSO/production authorization.

### Not Yet Implemented

-   Customer authentication (customer portal is still public in the prototype)
-   Enterprise RBAC/SSO and granular per-data-source permissions
-   Per-data-source authorization
-   Production document access controls
-   OCR for scanned/image-only PDFs
-   Real KWE enterprise-system integration
-   Real customs/government integrations
-   Real carrier APIs
-   Production monitoring and security controls

The main Phase 1 functional features in the proposal are now represented in the prototype. Remaining items are primarily advanced-prototype or production concerns such as enterprise security, OCR, deeper agent-level tracing, and real external integrations.

## 2. Architecture

``` text
                ┌─────────────────────────┐
                │      Vue 3 Frontend     │
                │                         │
                │ /customer   /staff      │
                │ /login      /register   │
                └────────────┬────────────┘
                             │ REST + SSE
                             ▼
                ┌─────────────────────────┐
                │    FastAPI Backend      │
                │                         │
                │ Customer APIs           │
                │ Worker APIs             │
                │ Session APIs            │
                │ Document APIs           │
                │ Review APIs             │
                └───────┬─────────┬───────┘
                                │         │
                    ┌───────────┘               └────────────┐
                    ▼                                  ▼
          ┌──────────────────┐               ┌──────────────────┐
          │ Agent / Gemini   │               │ Logistics Service│
          │ LangChain tools  │               │ + Mock Data      │
          └────────┬─────────┘               └────────┬─────────┘
                   │                                  │
             ┌─────┴─────┐                            ▼
             ▼           ▼                    ┌──────────────┐
       ┌──────────┐ ┌────────────┐             │    SQLite    │
       │   RAG    │ │ Document   │             │ shipment +  │
       │Retriever │ │Classifier  │             │ chat data   │
       └────┬─────┘ └────────────┘             └──────────────┘
            ▼
       ┌──────────────┐
       │ PostgreSQL + │
       │   pgvector   │
       └──────────────┘
```

## 3. Main Workflows

### Staff Chat

1.  Staff opens `/staff`.
2.  A message is sent to the worker streaming API.
3.  The worker agent decides which controlled logistics/RAG tools are
    required.
4.  Tool results are returned to the LLM.
5.  The response is streamed back to the Vue frontend.
6.  Chat messages are stored under the staff session.

### Customer Chat

The customer interface uses a restricted customer agent. It can answer
customer-facing shipment/status/document questions without exposing the
complete worker tool set.

### Shipment Search and Reference Resolution

A shipment can be found using its primary KWE shipment ID or a stored
related reference. Supported reference data includes values such as:

-   Purchase order
-   Invoice
-   AWB
-   Bill of Lading
-   Customs declaration
-   Permit
-   Other stored shipment references

### Automatic PDF Upload

The staff Upload page sends PDFs to:

``` text
POST /api/worker/documents/auto-upload
```

For each PDF:

1.  Save the PDF.
2.  Extract readable text.
3.  Classify the document using Gemini.
4.  Extract logistics references/metadata.
5.  Check classification confidence.
6.  Attempt to resolve the PDF to an existing shipment.
7.  If confidence is sufficient and a shipment is found, ingest the
    document into RAG and mark it `AUTO_APPROVED`.
8.  Otherwise, mark it `NEEDS_REVIEW`.

The frontend supports selecting multiple PDFs and processes them through
the existing single-file backend endpoint.

### Human Review

Documents can enter review for reasons such as:

``` text
LOW_CLASSIFICATION_CONFIDENCE
SHIPMENT_NOT_FOUND
```

Staff can open **Document Review**, inspect the PDF, and approve or
reject the classification. Approved documents can then be associated
with the correct shipment and ingested.

### Missing-Document Check

The backend determines the expected documents using shipment transport
mode and shipment direction, compares them with approved documents, and
returns:

``` text
required_documents
available_documents
missing_documents
complete
```

### Cross-Document Consistency Check

Staff can run a consistency check for a shipment or linked reference from the **Consistency Check** page. The backend:

1. Resolves the entered reference to the primary shipment ID.
2. Loads approved PDFs for the shipment.
3. Extracts comparable structured facts with Gemini and caches them in SQLite.
4. Uses deterministic rules to compare weights, quantity, shipper/consignee, origin/destination, invoice value/currency, and shipment/document references.
5. Returns `CONSISTENT`, `DISCREPANCY_FOUND`, or `INSUFFICIENT_DATA`.
6. Shows document-level evidence for each conflicting field.

The comparison decision itself is rule-based; Gemini is used only to convert unstructured PDF text into structured facts. A refresh option re-extracts the facts when required.

## 4. RAG

The RAG pipeline is:

``` text
Document
   ↓
Text extraction
   ↓
Chunking
   ↓
Gemini embeddings
   ↓
PostgreSQL + pgvector
   ↓
Semantic retrieval
   ↓
Relevant context
   ↓
Gemini / Agent
   ↓
Answer
```

The knowledge base is intended for approved logistics knowledge such as
SOPs, customs/documentation guidance, internal procedures, and other
controlled reference material.

Uploaded shipment PDFs can also be ingested and retrieved as
shipment-specific context.

## 5. Technology Stack

### Frontend

-   Vue 3
-   Vite
-   SweetAlert2
-   Marked
-   DOMPurify
-   Nginx in Docker

### Backend

-   Python
-   FastAPI
-   Uvicorn
-   Pydantic
-   python-multipart

### AI / Agent

-   Gemini
-   LangChain
-   `langchain-google-genai`

### RAG

-   Gemini embeddings
-   `langchain-postgres`
-   PostgreSQL
-   pgvector
-   `pypdf`

### Persistence

-   SQLite for application/chat/shipment/document metadata
-   PostgreSQL + pgvector for vector embeddings
-   Docker volumes for persistent database and uploaded-file storage

## 6. Project Structure

``` text
Kintetsu Assistant/
├── backend/
│   ├── agent/
│   │   ├── customer_agent.py
│   │   ├── customer_tools.py
│   │   ├── langchain_agent.py
│   │   └── tools.py
│   ├── api/
│   │   ├── customer/
│   │   ├── worker/
│   │   ├── sessions.py
│   │   └── system.py
│   ├── data/
│   │   └── mock_logistics.py
│   ├── documents/
│   │   ├── classifier.py
│   │   └── consistency.py
│   ├── logistics/
│   │   ├── compliance.py
│   │   ├── service.py
│   │   └── tools.py
│   ├── rag/
│   │   ├── document_ingestion.py
│   │   └── knowledge_base.py
│   ├── uploads/
│   ├── db.py
│   └── main.py
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── style.css
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

## 7. Frontend URLs

When running through Docker:

  URL                                Purpose
  ---------------------------------- -----------------------
  `http://localhost:8080/customer`   Customer chatbot
  `http://localhost:8080/staff`      KWE staff workspace
  `http://localhost:8080/login`      Staff login UI
  `http://localhost:8080/register`   Staff registration UI

> **Authentication:** `/login` and `/register` now call the FastAPI authentication API. Staff passwords are stored as PBKDF2-SHA256 hashes and worker APIs require a Bearer token. The customer portal remains unauthenticated in this prototype.

The staff sidebar provides access to:

-   Assistant
-   Upload
-   Shipments
-   Consistency Check
-   Document Review

## 8. Important API Endpoints

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Create a KWE staff account |
| POST | `/api/auth/login` | Sign in and receive a Bearer token |
| GET | `/api/auth/me` | Get current authenticated user |
| POST | `/api/auth/logout` | Revoke the current token |

Worker endpoints under `/api/worker/*` require:

```text
Authorization: Bearer <access_token>
```

### System

  Method   Endpoint    Purpose
  -------- ----------- ----------------------
  GET      `/health`   Backend health check

### Customer

  -------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                                Purpose
  ----------------------- ------------------------------------------------------- -----------------------
  POST                    `/api/customer/chat/stream`                             Stream customer-agent
                                                                                  response

  GET                     `/api/customer/shipments/{reference}/status`            Shipment status

  GET                     `/api/customer/shipments/{reference}/documents`         Customer-visible
                                                                                  documents

  GET                     `/api/customer/shipments/{reference}/action-required`   Required customer
                                                                                  action

  POST                    `/api/customer/sessions`                                Create customer chat
                                                                                  session

  GET                     `/api/customer/sessions`                                List customer sessions
  -------------------------------------------------------------------------------------------------------

### Worker

  ------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                               Purpose
  ----------------------- ------------------------------------------------------ -----------------------
  POST                    `/api/worker/chat/stream`                              Stream worker-agent
                                                                                 response

  GET                     `/api/worker/shipments/search/{query}`                 Search by
                                                                                 shipment/reference

  GET                     `/api/worker/shipments/{shipment_id}`                  Shipment details

  GET                     `/api/worker/shipments/{shipment_id}/document-check`   Missing-document check

  POST                    `/api/worker/documents/upload`                         Upload a manually
                                                                                 described PDF

  POST                    `/api/worker/documents/auto-upload`                    AI classify/match
                                                                                 uploaded PDF

  GET                     `/api/worker/documents`                                List documents

  GET                     `/api/worker/documents/{document_id}/file`             View PDF

  GET                     `/api/worker/review`                                   Review queue

  POST                    `/api/worker/review/{document_id}/approve`             Approve reviewed
                                                                                 document

  POST                    `/api/worker/review/{document_id}/reject`              Reject reviewed
                                                                                 document

  GET                     `/api/worker/activity`                                 Query staff audit/activity logs

  GET                     `/api/worker/rag/knowledge-search`                     Search knowledge RAG

  GET                     `/api/worker/rag/shipment-search`                      Search
                                                                                 shipment-document RAG
  ------------------------------------------------------------------------------------------------------

FastAPI Swagger documentation is available at:

``` text
http://localhost:8000/docs
```

## 9. Environment Setup

Copy `.env.example` to `.env`.

Windows PowerShell:

``` powershell
Copy-Item .env.example .env
```

macOS/Linux:

``` bash
cp .env.example .env
```

Set your Gemini API key:

``` env
GEMINI_API_KEY=your_gemini_api_key
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
DOCUMENT_CONFIDENCE_THRESHOLD=0.85
```

Do not commit your real API key.

The Gemini embedding integration requires `GOOGLE_API_KEY` or
`GEMINI_API_KEY` to be available inside the backend container.

## 10. Run with Docker

From the project root:

``` bash
docker compose up --build
```

Services:

``` text
Frontend:  http://localhost:8080
Backend:   http://localhost:8000
Swagger:   http://localhost:8000/docs
pgvector:  localhost:5432
```

To rebuild from a clean state:

``` bash
docker compose down
docker compose build --no-cache
docker compose up
```

To stop the project:

``` bash
docker compose down
```

To also delete persistent volumes:

``` bash
docker compose down -v
```

> `docker compose down -v` deletes persisted chat data,
> uploaded-document volume data, and pgvector data.

## 11. Run Locally Without Docker

The project is configured primarily for Docker because the default
vector database hostname in Compose is `pgvector`.

Install backend dependencies:

``` bash
pip install -r requirements.txt
```

For local execution, provide a PostgreSQL/pgvector connection string
that is reachable from the host machine, for example:

``` env
POSTGRES_VECTOR_URL=postgresql+psycopg://kwe:kwe123@localhost:5432/kwe_ai
```

Then run:

``` bash
uvicorn backend.main:app --reload --port 8000
```

Frontend:

``` bash
cd frontend
npm install
npm run dev
```

Vite normally runs on:

``` text
http://localhost:5173
```

## 12. Testing

Backend tests:

``` bash
pytest
```

Frontend streaming parser tests:

``` bash
cd frontend
npm test
```

The existing tests should be treated as a baseline. Because the project
has evolved from the original chatbot assignment into the KWE logistics
prototype, tests should continue to be updated alongside the newer
worker/customer, document-review, classification, and RAG APIs.

Recommended additional tests:

-   Shipment lookup by every supported reference type
-   Missing-document rules by transport mode/direction
-   Successful automatic document classification
-   Low-confidence `NEEDS_REVIEW`
-   Shipment-not-found `NEEDS_REVIEW`
-   Manual approve/reject
-   RAG retrieval scoped to a shipment
-   Customer tool restrictions
-   Multi-file frontend upload behavior
-   Cross-document consistency rules (matching and conflicting values)
-   Consistency API with cached and refreshed extraction
-   Customer authentication and enterprise RBAC/SSO

## 13. Audit Trail / Activity Log

The prototype now persists operational audit records in SQLite for important staff actions, including:

- Shipment searches
- Document uploads and AI auto-classification outcomes
- Missing-document/completeness checks
- Document consistency checks
- Manual document approvals and rejections

Audit records include the action, status, shipment/document identifiers where available, useful result details, timestamp, and latency for selected checks.

Staff can review these records from **Activity Log** in the sidebar or through:

```text
GET /api/worker/activity
```

Supported query filters include `action`, `status`, `shipment_id`, `document_id`, and `limit`.

The current audit trail focuses on operational staff actions. A deeper production-grade agent trace capturing every internal LLM/tool step, authenticated user identity, request correlation IDs, tamper resistance, and retention policy would still be future work.

## 14. Prototype Limitations and Next Steps

### Highest-priority functional work

1.  **Authentication hardening and enterprise RBAC**
    -   Staff authentication and WORKER route authorization are implemented.
    -   Add customer accounts, token expiry/refresh, password reset, admin account management, enterprise SSO, and granular permissions.
    -   Enforce customer/staff permissions server-side.
2.  **OCR**
    -   Add OCR fallback for scanned PDFs where normal PDF text
        extraction returns no readable text.

### Advanced / production work

-   Stronger entity resolution and fuzzy matching
-   Multi-source shipment-status reasoning
-   Real KWE systems
-   Customs/government connectors
-   Carrier APIs
-   Secure secrets management
-   Production monitoring
-   Data-source authorization
-   Document-level permissions
-   Security/compliance hardening

## 15. Proposal Alignment Summary

The current prototype already demonstrates the core concept of combining
**RAG, agentic AI, document intelligence, and shipment/reference
resolution** in a conversational logistics assistant.

It covers most of the proposed **Phase 1** scope:

-   Shipment lookup --- implemented
-   Document ingestion --- implemented
-   Document metadata extraction --- implemented
-   RAG knowledge base --- implemented
-   AI chatbot --- implemented
-   Agent tool calling --- implemented
-   Shipment/document relationships --- implemented
-   Missing-document detection --- implemented
-   Basic document consistency checking --- implemented

Phase 2 has also started through confidence-based document classification and the human-review workflow. Advanced entity resolution, multi-source shipment-status reasoning, audit trails, and enterprise security remain incomplete.

Production integrations and enterprise security controls are
intentionally outside the current prototype.


## Shipment Workspace UI

The staff frontend consolidates shipment operations into one **Shipments** workspace. Staff search a shipment or linked reference once, then use:

- **Overview** — shipment status, route, mode, direction, and related references.
- **Documents** — documents linked to the resolved shipment.
- **Checks** — document completeness and document consistency results.

The completeness and consistency backend APIs remain separate; only the frontend workflow is consolidated. This avoids requiring staff to enter the same shipment reference on multiple pages.

The staff sidebar is now:

- Assistant
- Upload
- Shipments
- Document Review
- Activity Log
