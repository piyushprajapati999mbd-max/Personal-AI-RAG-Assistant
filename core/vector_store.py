"""FAISS vector database manager with per-document tracking and persistence."""

import json
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from config.settings import settings
from core.embeddings import get_embedding_model
from utils.exceptions import VectorStoreError
from utils.logger import get_logger

logger = get_logger(__name__)


class VectorStoreManager:
    """Manages FAISS index persistence, document registry, and similarity search."""

    def __init__(self) -> None:
        self.index_dir: Path = settings.faiss_index_dir
        self.registry_file: Path = settings.registry_file
        self.embeddings = get_embedding_model()
        self.vector_store: Optional[FAISS] = None
        self.registry: Dict[str, Dict[str, object]] = {}

        self._load_registry()
        self._load_index()

    def _load_registry(self) -> None:
        """Load the JSON registry mapping filenames to FAISS vector IDs."""
        if self.registry_file.exists():
            try:
                with open(self.registry_file, "r", encoding="utf-8") as f:
                    self.registry = json.load(f)
            except Exception as exc:
                logger.warning("Could not read doc_registry.json, resetting: %s", exc)
                self.registry = {}
        else:
            self.registry = {}

    def _save_registry(self) -> None:
        """Persist the document registry to disk."""
        try:
            with open(self.registry_file, "w", encoding="utf-8") as f:
                json.dump(self.registry, f, indent=2)
        except Exception as exc:
            raise VectorStoreError(f"Failed to save document registry: {exc}") from exc

    def _load_index(self) -> None:
        """Load an existing FAISS index from disk if available."""
        faiss_file = self.index_dir / "index.faiss"
        pkl_file = self.index_dir / "index.pkl"

        if faiss_file.exists() and pkl_file.exists():
            try:
                self.vector_store = FAISS.load_local(
                    str(self.index_dir),
                    self.embeddings,
                    allow_dangerous_deserialization=True,
                )
                logger.info("Loaded existing FAISS index from %s", self.index_dir)
            except Exception as exc:
                raise VectorStoreError(f"Failed to load FAISS index: {exc}") from exc
        else:
            self.vector_store = None

    def _save_index(self) -> None:
        """Persist the FAISS index to disk."""
        if self.vector_store is not None:
            try:
                self.vector_store.save_local(str(self.index_dir))
            except Exception as exc:
                raise VectorStoreError(f"Failed to save FAISS index: {exc}") from exc

    def add_documents(self, filename: str, chunks: List[Document]) -> int:
        """Add document chunks to FAISS and record their IDs in the registry."""
        if not chunks:
            return 0

        # If this PDF was already indexed, remove its old chunks first to avoid duplicates
        if filename in self.registry:
            self.delete_document(filename)

        ids = [str(uuid.uuid4()) for _ in chunks]

        try:
            if self.vector_store is None:
                self.vector_store = FAISS.from_documents(
                    documents=chunks,
                    embedding=self.embeddings,
                    ids=ids,
                )
            else:
                self.vector_store.add_documents(documents=chunks, ids=ids)

            self.registry[filename] = {
                "ids": ids,
                "chunk_count": len(chunks),
            }
            self._save_index()
            self._save_registry()
            logger.info("Indexed %d chunks for '%s'.", len(chunks), filename)
            return len(chunks)
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to index chunks for '{filename}': {exc}"
            ) from exc

    def delete_document(self, filename: str) -> bool:
        """Remove a specific PDF's vectors from FAISS and update the registry."""
        if filename not in self.registry:
            return False

        doc_info = self.registry[filename]
        ids_to_delete: List[str] = list(doc_info.get("ids", []))

        try:
            if self.vector_store is not None and ids_to_delete:
                self.vector_store.delete(ids_to_delete)

            del self.registry[filename]

            if not self.registry:
                self._remove_index_files()
                self.vector_store = None
            else:
                self._save_index()

            self._save_registry()
            logger.info("Deleted '%s' from vector store.", filename)
            return True
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to delete '{filename}' from FAISS: {exc}"
            ) from exc

    def clear_all(self) -> None:
        """Wipe the entire FAISS index and document registry."""
        try:
            self._remove_index_files()
            if self.registry_file.exists():
                self.registry_file.unlink()
            self.vector_store = None
            self.registry = {}
            logger.info("Cleared all vectors and document registry.")
        except Exception as exc:
            raise VectorStoreError(f"Failed to clear vector store: {exc}") from exc

    def _remove_index_files(self) -> None:
        """Delete local FAISS index files if they exist."""
        for name in ("index.faiss", "index.pkl"):
            path = self.index_dir / name
            if path.exists():
                path.unlink()

    def list_documents(self) -> Dict[str, int]:
        """Return a mapping of indexed PDF filenames to their chunk counts."""
        return {
            filename: int(info.get("chunk_count", 0))
            for filename, info in self.registry.items()
        }

    def similarity_search(
        self,
        query: str,
        k: int = settings.top_k_results,
    ) -> List[Tuple[Document, float]]:
        """Search FAISS for the top-k most relevant chunks within the distance threshold."""
        if self.vector_store is None or not self.registry:
            return []

        try:
            results = self.vector_store.similarity_search_with_score(query, k=k)
            # Filter out weak matches using L2 distance threshold
            filtered = [
                (doc, float(score))
                for doc, score in results
                if float(score) <= settings.max_l2_distance
            ]
            logger.info(
                "Retrieved %d/%d relevant chunks for query.", len(filtered), len(results)
            )
            return filtered
        except Exception as exc:
            raise VectorStoreError(f"Similarity search failed: {exc}") from exc

    def get_representative_chunks(
        self, max_chunks: int = 12
    ) -> List[Tuple[Document, float]]:
        """Return evenly sampled chunks across all indexed documents for broad queries."""
        if self.vector_store is None or not self.registry:
            return []

        all_ids: List[str] = []
        for info in self.registry.values():
            all_ids.extend(list(info.get("ids", [])))

        if not all_ids:
            return []

        # Sample evenly across the document if there are more chunks than max_chunks
        if len(all_ids) > max_chunks:
            step = len(all_ids) / max_chunks
            selected_ids = [all_ids[int(i * step)] for i in range(max_chunks)]
        else:
            selected_ids = all_ids

        chunks: List[Tuple[Document, float]] = []
        for doc_id in selected_ids:
            doc = self.vector_store.docstore.search(doc_id)
            if isinstance(doc, Document):
                chunks.append((doc, 0.0))

        logger.info("Fetched %d representative chunks for broad query.", len(chunks))
        return chunks