from __future__ import annotations

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document


# document_ingestion.py is:
# project_root/backend/rag/document_ingestion.py
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class DocumentIngestionService:
    def __init__(self, knowledge_base):
        self.knowledge_base = knowledge_base

    def _resolve_file_path(
        self,
        file_path: str,
    ) -> Path:
        """
        Convert a stored relative path into an absolute path.
        """

        path = Path(file_path)

        if path.is_absolute():
            return path

        return (PROJECT_ROOT / path).resolve()

    def ingest_pdf(
        self,
        file_path: str,
        shipment_id: str | None = None,
        document_type: str | None = None,
        source_type: str | None = None,
    ) -> int:

        resolved_path = self._resolve_file_path(
            file_path
        )

        if not resolved_path.exists():
            raise FileNotFoundError(
                f"Uploaded PDF does not exist: "
                f"{resolved_path}"
            )

        loader = PyPDFLoader(
            str(resolved_path)
        )

        pages = loader.load()

        documents = []

        for page in pages:
            metadata = dict(page.metadata)

            metadata["shipment_id"] = shipment_id
            metadata["document_type"] = document_type
            metadata["source_type"] = source_type
            metadata["rag_scope"] = "shipment"
            metadata["filename"] = Path(file_path).name

            # Keep a consistent stored source path
            metadata["file_path"] = file_path

            documents.append(
                Document(
                    page_content=page.page_content,
                    metadata=metadata,
                )
            )

        chunks = (
            self.knowledge_base.text_splitter
            .split_documents(documents)
        )

        self.knowledge_base.vector_store.add_documents(
            chunks
        )

        return len(chunks)

    def ingest_existing_documents(
        self,
        store,
    ) -> int:
        """
        Reload previously uploaded PDFs from SQLite
        into the in-memory vector store when FastAPI starts.
        """

        documents = store.get_all_documents()

        total_chunks = 0

        for document in documents:

            if not document.file_path:
                continue

            if not document.file_path.lower().endswith(
                ".pdf"
            ):
                continue

            resolved_path = self._resolve_file_path(
                document.file_path
            )

            # Important:
            # don't crash the entire API because one old/stale
            # database record points to a missing PDF.
            if not resolved_path.exists():
                print(
                    "Skipping missing uploaded document: "
                    f"{resolved_path}"
                )
                continue

            try:
                chunk_count = self.ingest_pdf(
                    file_path=document.file_path,
                    shipment_id=document.shipment_id,
                    document_type=document.document_type,
                    source_type=document.source_type,
                )

                total_chunks += chunk_count

                print(
                    f"Reloaded {document.document_name}: "
                    f"{chunk_count} chunks"
                )

            except Exception as exc:
                print(
                    "Failed to reload "
                    f"{document.document_name}: {exc}"
                )

        return total_chunks

    def extract_pdf_text(
        self,
        file_path: str,
    ) -> str:

        resolved_path = self._resolve_file_path(
            file_path
        )

        loader = PyPDFLoader(
            str(resolved_path)
        )

        pages = loader.load()

        return "\n".join(
            page.page_content
            for page in pages
        )