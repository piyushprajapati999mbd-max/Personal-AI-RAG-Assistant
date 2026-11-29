"""Hugging Face Sentence Transformers embedding service."""

from langchain_huggingface import HuggingFaceEmbeddings

from config.settings import settings
from utils.exceptions import VectorStoreError
from utils.logger import get_logger

logger = get_logger(__name__)


def get_embedding_model() -> HuggingFaceEmbeddings:
    """Initialize and return the Hugging Face embedding model."""
    try:
        logger.info("Loading embedding model: %s", settings.embedding_model)
        return HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    except Exception as exc:
        raise VectorStoreError(
            f"Failed to load Hugging Face embedding model '{settings.embedding_model}': {exc}"
        ) from exc