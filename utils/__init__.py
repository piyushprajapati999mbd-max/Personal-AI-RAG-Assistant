"""Utility package for logging and custom exception handling."""

from utils.exceptions import (
    ConfigurationError,
    DocumentProcessingError,
    LLMServiceError,
    RAGBaseError,
    VectorStoreError,
)
from utils.logger import get_logger

__all__ = [
    "RAGBaseError",
    "ConfigurationError",
    "DocumentProcessingError",
    "VectorStoreError",
    "LLMServiceError",
    "get_logger",
]