from __future__ import annotations

import hashlib
import os
from pathlib import Path

from langchain_core.documents import Document
from langchain_postgres import PGVector
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


class KnowledgeBase:
    def __init__(self):
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001"
        )

        connection = os.environ.get(
            "POSTGRES_VECTOR_URL"
        )

        if not connection:
            raise RuntimeError(
                "POSTGRES_VECTOR_URL is not configured."
            )

        self.vector_store = PGVector(
            embeddings=self.embeddings,
            collection_name="kwe_knowledge",
            connection=connection,
            use_jsonb=True,
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            add_start_index=True,
        )

        self.loaded = False

    def load_directory(
        self,
        directory: str,
    ) -> int:
        """
        Load all .txt files in the knowledge directory,
        split them, embed them, and add them to the vector store.
        """

        base_path = Path(directory)

        documents: list[Document] = []

        for file_path in base_path.rglob("*.txt"):

            text = file_path.read_text(
                encoding="utf-8"
            )

            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": str(file_path),
                        "filename": file_path.name,
                        "rag_scope": "knowledge",
                    },
                )
            )

        if not documents:
            return 0

        chunks = self.text_splitter.split_documents(
            documents
        )

        # Use deterministic IDs so repeated FastAPI/Docker restarts upsert
        # these chunks instead of creating duplicates in persistent PGVector.
        ids = []
        for chunk in chunks:
            source = str(chunk.metadata.get("source", ""))
            start_index = str(chunk.metadata.get("start_index", ""))
            raw_id = f"knowledge:{source}:{start_index}:{chunk.page_content}"
            ids.append(
                hashlib.sha256(raw_id.encode("utf-8")).hexdigest()
            )

        self.vector_store.add_documents(
            chunks,
            ids=ids,
        )

        self.loaded = True

        return len(chunks)

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:

        if not self.loaded:
            return []

        results = (
            self.vector_store.similarity_search_with_score(
                query,
                k=top_k,
                filter={"rag_scope": "knowledge"},
            )
        )

        return [
            {
                "text": document.page_content,
                "source": document.metadata.get(
                    "source"
                ),
                "filename": document.metadata.get(
                    "filename"
                ),
                "start_index": document.metadata.get(
                    "start_index"
                ),
                "score": float(score),
            }
            for document, score in results
        ]

    def search_shipment_documents(
        self,
        shipment_id: str,
        query: str,
        document_type: str | None = None,
        top_k: int = 5,
    ) -> list[dict]:
        
        filter_dict = {
            "rag_scope": "shipment",
            "shipment_id": shipment_id,
        }

        if document_type:
            filter_dict["document_type"] = document_type


        results = (
            self.vector_store.similarity_search_with_score(
                query,
                k=top_k,
                filter=filter_dict,
            )
        )

        return [
            {
                "text": document.page_content,
                "shipment_id": document.metadata.get(
                    "shipment_id"
                ),
                "document_type": document.metadata.get(
                    "document_type"
                ),
                "source_type": document.metadata.get(
                    "source_type"
                ),
                "source": document.metadata.get(
                    "source"
                ),
                "page": document.metadata.get(
                    "page"
                ),
                "score": float(score),
            }
            for document, score in results
        ]