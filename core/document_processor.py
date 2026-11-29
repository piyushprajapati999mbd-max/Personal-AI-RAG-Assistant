"""PDF text extraction and semantic chunking module."""

from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from config.settings import settings
from utils.exceptions import DocumentProcessingError
from utils.logger import get_logger

logger = get_logger(__name__)


class DocumentProcessor:
    """Extracts text from PDF files and splits it into metadata-rich chunks."""

    def __init__(
        self,
        chunk_size: int = settings.chunk_size,
        chunk_overlap: int = settings.chunk_overlap,
    ) -> None:
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def process_pdf(self, file_path: Path, original_filename: str) -> List[Document]:
        """Extract text from a PDF and return LangChain Document chunks."""
        logger.info("Processing PDF: %s", original_filename)

        try:
            reader = PdfReader(str(file_path))
        except Exception as exc:
            raise DocumentProcessingError(
                f"Could not open '{original_filename}'. Ensure it is a valid, unencrypted PDF."
            ) from exc

        if reader.is_encrypted:
            raise DocumentProcessingError(
                f"'{original_filename}' is password-protected. Please upload an unlocked PDF."
            )

        page_documents: List[Document] = []
        for page_index, page in enumerate(reader.pages, start=1):
            try:
                text = (page.extract_text() or "").strip()
            except Exception as exc:
                logger.warning(
                    "Skipping unreadable page %d in '%s': %s",
                    page_index,
                    original_filename,
                    exc,
                )
                continue

            if text:
                page_documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "source": original_filename,
                            "page": page_index,
                        },
                    )
                )

        if not page_documents:
            raise DocumentProcessingError(
                f"No extractable text found in '{original_filename}'. "
                "Scanned/image-only PDFs are not supported without OCR."
            )

        chunks = self.text_splitter.split_documents(page_documents)
        logger.info(
            "Extracted %d pages and created %d chunks for '%s'.",
            len(page_documents),
            len(chunks),
            original_filename,
        )
        return chunks