"""Custom exception classes for the Personal AI RAG Assistant."""


class RAGBaseError(Exception):
    """Base exception for all application-specific errors."""


class ConfigurationError(RAGBaseError):
    """Raised when required configuration or API keys are missing or invalid."""


class DocumentProcessingError(RAGBaseError):
    """Raised when PDF reading, text extraction, or chunking fails."""


class VectorStoreError(RAGBaseError):
    """Raised when FAISS index creation, loading, searching, or deletion fails."""


class LLMServiceError(RAGBaseError):
    """Raised when the Google Gemini API call fails or returns an invalid response."""