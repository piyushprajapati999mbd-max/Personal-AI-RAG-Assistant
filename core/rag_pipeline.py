"""End-to-end RAG pipeline with optional General AI fallback for out-of-PDF topics."""

from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

from config.settings import settings
from core.document_processor import DocumentProcessor
from core.llm_service import NOT_FOUND_MESSAGE, GeminiLLMService
from core.vector_store import VectorStoreManager
from utils.logger import get_logger

logger = get_logger(__name__)

BROAD_QUERY_KEYWORDS = (
    "summarize",
    "summary",
    "overview",
    "key concepts",
    "key points",
    "main concepts",
    "main topics",
    "important questions",
    "important topics",
    "highlights",
    "exam notes",
    "revision notes",
    "chapter-wise",
    "chapter wise",
    "mcq",
    "multiple choice",
    "2-mark",
    "5-mark",
    "10-mark",
    "2 mark",
    "5 mark",
    "10 mark",
    "explain this pdf",
    "explain this document",
    "what is this document about",
    "what is this pdf about",
    "is pdf mein kya",
    "is document mein kya",
)


class RAGPipeline:
    """Coordinates PDF ingestion, FAISS vector storage, RAG Q&A, and General AI mode."""

    def __init__(self) -> None:
        self.processor = DocumentProcessor()
        self.vector_store = VectorStoreManager()
        self.llm = GeminiLLMService()

    def ingest_uploaded_file(self, uploaded_file: Any) -> Dict[str, Any]:
        """Save an uploaded Streamlit PDF, extract chunks, and index them in FAISS."""
        filename = Path(uploaded_file.name).name
        save_path = settings.upload_dir / filename

        with open(save_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        chunks = self.processor.process_pdf(save_path, original_filename=filename)
        chunk_count = self.vector_store.add_documents(filename, chunks)

        return {
            "filename": filename,
            "chunks": chunk_count,
        }

    def delete_document(self, filename: str) -> None:
        """Delete a PDF from both the FAISS vector store and local uploads folder."""
        self.vector_store.delete_document(filename)
        file_path = settings.upload_dir / filename
        if file_path.exists():
            file_path.unlink()

    def clear_all_documents(self) -> None:
        """Clear the entire FAISS index and delete all uploaded PDFs."""
        self.vector_store.clear_all()
        for pdf_file in settings.upload_dir.glob("*.pdf"):
            pdf_file.unlink()

    def get_indexed_documents(self) -> Dict[str, int]:
        """Return all indexed PDF filenames and their chunk counts."""
        return self.vector_store.list_documents()

    @staticmethod
    def _is_broad_document_query(question: str, search_query: str) -> bool:
        """Detect document-wide tasks like summary, exam notes, MCQs, or key concepts."""
        combined = f"{question} {search_query}".lower()
        return any(keyword in combined for keyword in BROAD_QUERY_KEYWORDS)

    def ask(
        self,
        question: str,
        chat_history: List[Dict[str, str]],
        allow_general_ai: bool = True,
    ) -> Dict[str, Any]:
        """Answer using uploaded PDFs first; optionally fall back to General AI."""
        has_docs = bool(self.get_indexed_documents())

        if not has_docs:
            if allow_general_ai:
                answer = self.llm.generate_general_answer(
                    question=question,
                    chat_history=chat_history,
                )
                return {"answer": answer, "sources": [], "mode": "general"}
            return {
                "answer": (
                    "No documents are currently indexed. Please upload and process "
                    "at least one PDF from My Documents first."
                ),
                "sources": [],
                "mode": "none",
            }

        search_query = self.llm.rewrite_query_for_search(question)
        logger.info("Search query for FAISS: %s", search_query)

        if self._is_broad_document_query(question, search_query):
            results = self.vector_store.get_representative_chunks(max_chunks=12)
        else:
            results = self.vector_store.similarity_search(search_query)

        if not results:
            if allow_general_ai:
                answer = self.llm.generate_general_answer(
                    question=question,
                    chat_history=chat_history,
                )
                return {"answer": answer, "sources": [], "mode": "general"}
            return {"answer": NOT_FOUND_MESSAGE, "sources": [], "mode": "none"}

        context_parts: List[str] = []
        source_pages: Dict[str, set] = defaultdict(set)

        for doc, _score in results:
            source = str(doc.metadata.get("source", "Unknown PDF"))
            page = doc.metadata.get("page", "?")
            context_parts.append(f"\n{doc.page_content}")
            source_pages[source].add(page)

        context_text = "\n\n---\n\n".join(context_parts)

        answer = self.llm.generate_answer(
            question=question,
            context=context_text,
            chat_history=chat_history,
        )

        if NOT_FOUND_MESSAGE.lower() in answer.lower():
            if allow_general_ai:
                general_answer = self.llm.generate_general_answer(
                    question=question,
                    chat_history=chat_history,
                )
                return {"answer": general_answer, "sources": [], "mode": "general"}
            return {"answer": answer, "sources": [], "mode": "none"}

        formatted_sources = [
            {
                "source": source,
                "pages": sorted(pages, key=lambda p: (isinstance(p, str), p)),
            }
            for source, pages in sorted(source_pages.items())
        ]

        return {
            "answer": answer,
            "sources": formatted_sources,
            "mode": "pdf",
        }