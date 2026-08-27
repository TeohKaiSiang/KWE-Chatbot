from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional


@dataclass
class Message:
    id: int
    session_id: str
    role: str  # "user" | "assistant"
    content: str
    created_at: str

@dataclass
class Shipment:
    id: str
    customer_name: str
    transport_mode: str
    shipment_direction: str
    origin: Optional[str]
    destination: Optional[str]
    status: str
    created_at: str


@dataclass
class ShipmentReference:
    id: int
    shipment_id: str
    reference_type: str
    reference_value: str
    created_at: str


@dataclass
class Document:
    id: str
    shipment_id: Optional[str]
    document_type: str
    document_name: str
    source_type: str
    file_path: Optional[str]
    status: str
    classification_confidence: Optional[float]
    review_reason: Optional[str]
    created_at: str

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT 'New Chat',
    role TEXT NOT NULL DEFAULT 'WORKER',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);

CREATE INDEX IF NOT EXISTS idx_messages_session
ON messages(session_id);


-- ============================================================
-- LOGISTICS TABLES
-- ============================================================

CREATE TABLE IF NOT EXISTS shipments (
    id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    transport_mode TEXT NOT NULL,
    shipment_direction TEXT NOT NULL DEFAULT 'IMPORT',
    origin TEXT,
    destination TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING',
    created_at TEXT NOT NULL
);


CREATE TABLE IF NOT EXISTS shipment_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    shipment_id TEXT NOT NULL,

    reference_type TEXT NOT NULL,
    reference_value TEXT NOT NULL,

    created_at TEXT NOT NULL,

    FOREIGN KEY(shipment_id)
        REFERENCES shipments(id)
        ON DELETE CASCADE,

    UNIQUE(reference_type, reference_value)
);


CREATE INDEX IF NOT EXISTS idx_shipment_references_shipment
ON shipment_references(shipment_id);


CREATE INDEX IF NOT EXISTS idx_shipment_references_value
ON shipment_references(reference_value);


CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    shipment_id TEXT,
    document_type TEXT NOT NULL,
    document_name TEXT NOT NULL,
    source_type TEXT NOT NULL,
    file_path TEXT,
    status TEXT NOT NULL DEFAULT 'AUTO_APPROVED',
    classification_confidence REAL,
    review_reason TEXT,
    created_at TEXT NOT NULL,

    FOREIGN KEY(shipment_id)
        REFERENCES shipments(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_documents_shipment
ON documents(shipment_id);


CREATE INDEX IF NOT EXISTS idx_documents_type
ON documents(document_type);


CREATE TABLE IF NOT EXISTS document_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    document_id TEXT NOT NULL,

    reference_type TEXT NOT NULL,
    reference_value TEXT NOT NULL,

    created_at TEXT NOT NULL,

    FOREIGN KEY(document_id)
        REFERENCES documents(id)
        ON DELETE CASCADE
);


CREATE INDEX IF NOT EXISTS idx_document_references_document
ON document_references(document_id);


CREATE INDEX IF NOT EXISTS idx_document_references_value
ON document_references(reference_value);

CREATE TABLE IF NOT EXISTS document_facts (
    document_id TEXT PRIMARY KEY,
    facts_json TEXT NOT NULL,
    extracted_at TEXT NOT NULL,
    FOREIGN KEY(document_id)
        REFERENCES documents(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'WORKER',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auth_tokens (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_auth_tokens_user ON auth_tokens(user_id);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_role TEXT NOT NULL DEFAULT 'WORKER',
    actor_user_id TEXT,
    actor_name TEXT,
    actor_email TEXT,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,
    shipment_id TEXT,
    document_id TEXT,
    session_id TEXT,
    status TEXT NOT NULL DEFAULT 'SUCCESS',
    details_json TEXT,
    latency_ms INTEGER,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at
ON audit_logs(created_at);

CREATE INDEX IF NOT EXISTS idx_audit_logs_action
ON audit_logs(action);

CREATE INDEX IF NOT EXISTS idx_audit_logs_shipment
ON audit_logs(shipment_id);

"""

class ChatStore:
    def __init__(self, db_path: str = "chat.db"):
        self.db_path = db_path

        if Path(db_path).parent != Path(""):
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        with self._connect() as conn:
            conn.executescript(SCHEMA)

            # Add title column to existing databases
            columns = conn.execute(
                "PRAGMA table_info(sessions)"
            ).fetchall()

            column_names = [column["name"] for column in columns]

            if "title" not in column_names:
                conn.execute(
                    """
                    ALTER TABLE sessions
                    ADD COLUMN title TEXT NOT NULL DEFAULT 'New Chat'
                    """
                )

            # Existing projects created sessions before customer/worker role
            # separation. Treat those legacy sessions as WORKER sessions.
            if "role" not in column_names:
                conn.execute(
                    """
                    ALTER TABLE sessions
                    ADD COLUMN role TEXT NOT NULL DEFAULT 'WORKER'
                    """
                )

            # ====================================================
            # DOCUMENT MIGRATIONS
            # ====================================================

            document_columns = conn.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()

            document_column_names = [
                column["name"]
                for column in document_columns
            ]

            if (
                "classification_confidence"
                not in document_column_names
            ):
                conn.execute(
                    """
                    ALTER TABLE documents
                    ADD COLUMN classification_confidence REAL
                    """
                )

            if "review_reason" not in document_column_names:
                conn.execute(
                    """
                    ALTER TABLE documents
                    ADD COLUMN review_reason TEXT
                    """
                )

            audit_columns = conn.execute("PRAGMA table_info(audit_logs)").fetchall()
            audit_column_names = [column["name"] for column in audit_columns]
            if "actor_user_id" not in audit_column_names:
                conn.execute("ALTER TABLE audit_logs ADD COLUMN actor_user_id TEXT")
            if "actor_name" not in audit_column_names:
                conn.execute("ALTER TABLE audit_logs ADD COLUMN actor_name TEXT")
            if "actor_email" not in audit_column_names:
                conn.execute("ALTER TABLE audit_logs ADD COLUMN actor_email TEXT")

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # -- authentication ---------------------------------------------------
    def create_user(self, user_id: str, name: str, email: str, password_hash: str, role: str = "WORKER") -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO users (id, name, email, password_hash, role, is_active, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (user_id, name, email.lower(), password_hash, role.upper(), datetime.now(timezone.utc).isoformat()),
            )

    def get_user_by_email(self, email: str) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
        return dict(row) if row else None

    def create_auth_token(self, user_id: str, token_hash: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO auth_tokens (token_hash, user_id, created_at) VALUES (?, ?, ?)",
                (token_hash, user_id, datetime.now(timezone.utc).isoformat()),
            )

    def get_user_by_token_hash(self, token_hash: str) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute(
                """SELECT u.* FROM users u JOIN auth_tokens t ON t.user_id = u.id WHERE t.token_hash = ?""",
                (token_hash,),
            ).fetchone()
        return dict(row) if row else None

    def revoke_auth_token(self, token_hash: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM auth_tokens WHERE token_hash = ?", (token_hash,))

    # -- sessions --------------------------------------------------------
    VALID_SESSION_ROLES = {"CUSTOMER", "WORKER"}

    @classmethod
    def _normalize_session_role(cls, role: str) -> str:
        normalized = role.strip().upper()
        if normalized not in cls.VALID_SESSION_ROLES:
            raise ValueError(f"invalid session role: {role}")
        return normalized

    def create_session(self, title: str = "New Chat", role: str = "WORKER") -> str:
        session_id = str(uuid.uuid4())
        role = self._normalize_session_role(role)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (id, title, role, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    session_id,
                    title,
                    role,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

        return session_id

    def session_exists(self, session_id: str, role: Optional[str] = None) -> bool:
        with self._connect() as conn:
            if role is None:
                row = conn.execute(
                    "SELECT 1 FROM sessions WHERE id = ?",
                    (session_id,),
                ).fetchone()
            else:
                role = self._normalize_session_role(role)
                row = conn.execute(
                    "SELECT 1 FROM sessions WHERE id = ? AND role = ?",
                    (session_id, role),
                ).fetchone()
        return row is not None

    def get_session_role(self, session_id: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT role FROM sessions WHERE id = ?",
                (session_id,),
            ).fetchone()
        return row["role"] if row else None

    def get_or_create_default_session(self, role: str = "WORKER") -> str:
        role = self._normalize_session_role(role)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id
                FROM sessions
                WHERE role = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (role,),
            ).fetchone()
        if row:
            return row["id"]
        return self.create_session(role=role)

    def get_sessions(self, role: Optional[str] = None) -> List[dict]:
        with self._connect() as conn:
            if role is None:
                rows = conn.execute(
                    """
                    SELECT id, title, role, created_at
                    FROM sessions
                    ORDER BY created_at DESC
                    """
                ).fetchall()
            else:
                role = self._normalize_session_role(role)
                rows = conn.execute(
                    """
                    SELECT id, title, role, created_at
                    FROM sessions
                    WHERE role = ?
                    ORDER BY created_at DESC
                    """,
                    (role,),
                ).fetchall()

        return [
            {
                "id": row["id"],
                "title": row["title"],
                "role": row["role"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def update_session_title(self, session_id: str, title: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                SET title = ?
                WHERE id = ?
                """,
                (title, session_id),
            )

    def delete_session(self, session_id: str, role: Optional[str] = None) -> None:
        if role is not None and not self.session_exists(session_id, role=role):
            raise ValueError("session does not belong to this role")

        with self._connect() as conn:
            conn.execute(
                "DELETE FROM messages WHERE session_id = ?",
                (session_id,),
            )
            conn.execute(
                "DELETE FROM sessions WHERE id = ?",
                (session_id,),
            )

    # -- messages ----------------------------------------------------------
    def add_message(self, session_id: str, role: str, content: str) -> int:
        if role not in ("user", "assistant"):
            raise ValueError(f"invalid role: {role}")
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (session_id, role, content, datetime.now(timezone.utc).isoformat()),
            )
            return cur.lastrowid

    def get_history(self, session_id: str, limit: Optional[int] = None) -> List[Message]:
        query = "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC"
        with self._connect() as conn:
            rows = conn.execute(query, (session_id,)).fetchall()
        messages = [
            Message(id=r["id"], session_id=r["session_id"], role=r["role"],
                    content=r["content"], created_at=r["created_at"])
            for r in rows
        ]
        if limit:
            messages = messages[-limit:]
        return messages

    def clear_session(self, session_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))

    def to_llm_messages(self, session_id: str, limit: Optional[int] = 20) -> List[dict]:
        """History formatted as an OpenAI-style messages list, so the LLM
        has the prior turns of context ('what did I ask before')."""
        return [{"role": m.role, "content": m.content} for m in self.get_history(session_id, limit=limit)]

    # -- shipments --------------------------------------------------------
    def create_shipment(
        self,
        shipment_id: str,
        customer_name: str,
        transport_mode: str,
        shipment_direction: str,
        origin: Optional[str] = None,
        destination: Optional[str] = None,
        status: str = "PENDING",
    ) -> None:

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO shipments (
                    id,
                    customer_name,
                    transport_mode,
                    shipment_direction,
                    origin,
                    destination,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    shipment_id,
                    customer_name,
                    transport_mode,
                    shipment_direction,
                    origin,
                    destination,
                    status,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )


    def get_shipment(self, shipment_id: str) -> Optional[Shipment]:

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM shipments
                WHERE id = ?
                """,
                (shipment_id,),
            ).fetchone()

        if not row:
            return None

        return Shipment(
            id=row["id"],
            customer_name=row["customer_name"],
            transport_mode=row["transport_mode"],
            shipment_direction=row["shipment_direction"],
            origin=row["origin"],
            destination=row["destination"],
            status=row["status"],
            created_at=row["created_at"],
        )


    def add_shipment_reference(
        self,
        shipment_id: str,
        reference_type: str,
        reference_value: str,
    ) -> int:

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO shipment_references (
                    shipment_id,
                    reference_type,
                    reference_value,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    shipment_id,
                    reference_type,
                    reference_value,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

            return cur.lastrowid


    def get_shipment_references(
        self,
        shipment_id: str,
    ) -> List[ShipmentReference]:

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM shipment_references
                WHERE shipment_id = ?
                ORDER BY id ASC
                """,
                (shipment_id,),
            ).fetchall()

        return [
            ShipmentReference(
                id=row["id"],
                shipment_id=row["shipment_id"],
                reference_type=row["reference_type"],
                reference_value=row["reference_value"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    # -- documents --------------------------------------------------------
    def add_document(
        self,
        document_id: str,
        shipment_id: Optional[str],
        document_type: str,
        document_name: str,
        source_type: str,
        file_path: Optional[str] = None,
        status: str = "AUTO_APPROVED",
        classification_confidence: Optional[float] = None,
        review_reason: Optional[str] = None,
    ) -> None:

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id,
                    shipment_id,
                    document_type,
                    document_name,
                    source_type,
                    file_path,
                    status,
                    classification_confidence,
                    review_reason,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    shipment_id,
                    document_type,
                    document_name,
                    source_type,
                    file_path,
                    status,
                    classification_confidence,
                    review_reason,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

    def get_document(
        self,
        document_id: str,
    ) -> Optional[Document]:

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM documents
                WHERE id = ?
                """,
                (document_id,),
            ).fetchone()

        if not row:
            return None

        return Document(
            id=row["id"],
            shipment_id=row["shipment_id"],
            document_type=row["document_type"],
            document_name=row["document_name"],
            source_type=row["source_type"],
            file_path=row["file_path"],
            status=row["status"],
            classification_confidence=row["classification_confidence"],
            review_reason=row["review_reason"],
            created_at=row["created_at"],
        )

    def update_document_review(
        self,
        document_id: str,
        shipment_id: str,
        document_type: str,
        source_type: str,
        status: str,
    ) -> None:

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE documents
                SET
                    shipment_id = ?,
                    document_type = ?,
                    source_type = ?,
                    status = ?,
                    review_reason = NULL
                WHERE id = ?
                """,
                (
                    shipment_id,
                    document_type,
                    source_type,
                    status,
                    document_id,
                ),
            )

    def get_documents_needing_review(
        self,
    ) -> list[Document]:

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM documents
                WHERE status = 'NEEDS_REVIEW'
                ORDER BY created_at ASC
                """
            ).fetchall()

        return [
            Document(
                id=row["id"],
                shipment_id=row["shipment_id"],
                document_type=row["document_type"],
                document_name=row["document_name"],
                source_type=row["source_type"],
                file_path=row["file_path"],
                status=row["status"],
                classification_confidence=row["classification_confidence"],
                review_reason=row["review_reason"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def reject_document(
        self,
        document_id: str,
        reason: str | None = None,
    ) -> None:

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE documents
                SET
                    status = 'REJECTED',
                    review_reason = ?
                WHERE id = ?
                """,
                (
                    reason,
                    document_id,
                ),
            )

    def get_shipment_documents(
        self,
        shipment_id: str,
    ) -> List[Document]:

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM documents
                WHERE shipment_id = ?
                ORDER BY created_at ASC
                """,
                (shipment_id,),
            ).fetchall()

        return [
            Document(
                id=row["id"],
                shipment_id=row["shipment_id"],
                document_type=row["document_type"],
                document_name=row["document_name"],
                source_type=row["source_type"],
                file_path=row["file_path"],
                status=row["status"],
                classification_confidence=row[
                    "classification_confidence"
                ],
                review_reason=row["review_reason"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def save_document_facts(
        self,
        document_id: str,
        facts: dict,
    ) -> None:
        """Cache structured fields extracted from an approved PDF."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO document_facts (document_id, facts_json, extracted_at)
                VALUES (?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    facts_json = excluded.facts_json,
                    extracted_at = excluded.extracted_at
                """,
                (
                    document_id,
                    json.dumps(facts),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

    def get_document_facts(
        self,
        document_id: str,
    ) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT facts_json
                FROM document_facts
                WHERE document_id = ?
                """,
                (document_id,),
            ).fetchone()

        if not row:
            return None
        return json.loads(row["facts_json"])

    def find_shipment_by_reference(
        self,
        reference_value: str,
    ) -> Optional[Shipment]:

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT s.*
                FROM shipments s
                INNER JOIN shipment_references sr
                    ON sr.shipment_id = s.id
                WHERE sr.reference_value = ?
                LIMIT 1
                """,
                (reference_value,),
            ).fetchone()

        if not row:
            return None

        return Shipment(
            id=row["id"],
            customer_name=row["customer_name"],
            transport_mode=row["transport_mode"],
            shipment_direction=row["shipment_direction"],
            origin=row["origin"],
            destination=row["destination"],
            status=row["status"],
            created_at=row["created_at"],
        )

    def get_all_documents(self) -> list[Document]:

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM documents
                WHERE file_path IS NOT NULL
                ORDER BY created_at ASC
                """
            ).fetchall()

        return [
            Document(
                id=row["id"],
                shipment_id=row["shipment_id"],
                document_type=row["document_type"],
                document_name=row["document_name"],
                source_type=row["source_type"],
                file_path=row["file_path"],
                status=row["status"],
                classification_confidence=row[
                    "classification_confidence"
                ],
                review_reason=row["review_reason"],
                created_at=row["created_at"],
            )
            for row in rows
        ]
    # -- audit logs -------------------------------------------------------
    def add_audit_log(
        self,
        *,
        action: str,
        actor_role: str = "WORKER",
        actor_user_id: Optional[str] = None,
        actor_name: Optional[str] = None,
        actor_email: Optional[str] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        shipment_id: Optional[str] = None,
        document_id: Optional[str] = None,
        session_id: Optional[str] = None,
        status: str = "SUCCESS",
        details: Optional[dict] = None,
        latency_ms: Optional[int] = None,
    ) -> int:
        if actor_user_id is None or actor_name is None or actor_email is None:
            try:
                from .auth import (
                    current_actor_user_id,
                    current_actor_name,
                    current_actor_email,
                    current_actor_role,
                )
                actor_user_id = actor_user_id or current_actor_user_id.get()
                actor_name = actor_name or current_actor_name.get()
                actor_email = actor_email or current_actor_email.get()
                actor_role = current_actor_role.get() or actor_role
            except Exception:
                pass
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO audit_logs (
                    actor_role, actor_user_id, actor_name, actor_email,
                    action, entity_type, entity_id, shipment_id,
                    document_id, session_id, status, details_json, latency_ms, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    actor_role, actor_user_id, actor_name, actor_email,
                    action, entity_type, entity_id, shipment_id,
                    document_id, session_id, status,
                    json.dumps(details or {}, ensure_ascii=False),
                    latency_ms, datetime.now(timezone.utc).isoformat(),
                ),
            )
            return cur.lastrowid

    def get_audit_logs(
        self,
        *,
        action: Optional[str] = None,
        status: Optional[str] = None,
        shipment_id: Optional[str] = None,
        document_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[dict]:
        clauses = []
        params = []
        if action:
            clauses.append("action = ?")
            params.append(action)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if shipment_id:
            clauses.append("shipment_id = ?")
            params.append(shipment_id)
        if document_id:
            clauses.append("document_id = ?")
            params.append(document_id)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        limit = max(1, min(int(limit), 500))
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM audit_logs
                {where}
                ORDER BY id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()

        results = []
        for row in rows:
            try:
                details = json.loads(row["details_json"] or "{}")
            except json.JSONDecodeError:
                details = {}
            results.append({
                "id": row["id"],
                "actor_role": row["actor_role"],
                "actor_user_id": row["actor_user_id"] if "actor_user_id" in row.keys() else None,
                "actor_name": row["actor_name"] if "actor_name" in row.keys() else None,
                "actor_email": row["actor_email"] if "actor_email" in row.keys() else None,
                "action": row["action"],
                "entity_type": row["entity_type"],
                "entity_id": row["entity_id"],
                "shipment_id": row["shipment_id"],
                "document_id": row["document_id"],
                "session_id": row["session_id"],
                "status": row["status"],
                "details": details,
                "latency_ms": row["latency_ms"],
                "created_at": row["created_at"],
            })
        return results

