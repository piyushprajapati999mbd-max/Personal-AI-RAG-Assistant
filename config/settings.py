"""Application configuration and environment variable management."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from utils.exceptions import ConfigurationError

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")


def _get_secret(key: str, default: str = "") -> str:
    """Read a configuration value from environment variables or Streamlit secrets."""
    value = os.getenv(key)
    if value:
        return value.strip()

    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass

    return default


@dataclass
class Settings:
    """Centralized application settings."""

    # API & Models
    gemini_api_key: str = field(default_factory=lambda: _get_secret("GEMINI_API_KEY"))
    gemini_model: str = field(
        default_factory=lambda: _get_secret("GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    embedding_model: str = field(
        default_factory=lambda: _get_secret(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        )
    )

    # Chunking
    chunk_size: int = field(
        default_factory=lambda: int(_get_secret("CHUNK_SIZE", "1000"))
    )
    chunk_overlap: int = field(
        default_factory=lambda: int(_get_secret("CHUNK_OVERLAP", "200"))
    )

    # Retrieval
    top_k_results: int = field(
        default_factory=lambda: int(_get_secret("TOP_K_RESULTS", "4"))
    )
    max_l2_distance: float = field(
        default_factory=lambda: float(_get_secret("MAX_L2_DISTANCE", "1.45"))
    )

    # Storage paths
    base_dir: Path = BASE_DIR
    upload_dir: Path = BASE_DIR / "data" / "uploads"
    faiss_index_dir: Path = BASE_DIR / "data" / "faiss_index"
    registry_file: Path = BASE_DIR / "data" / "faiss_index" / "doc_registry.json"

    def __post_init__(self) -> None:
        """Create required local storage directories if they do not exist."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.faiss_index_dir.mkdir(parents=True, exist_ok=True)

    def validate(self) -> None:
        """Validate critical configuration before running the RAG pipeline."""
        if (
            not self.gemini_api_key
            or self.gemini_api_key in {"your_gemini_api_key_here", "paste_your_actual_gemini_api_key_here"}
        ):
            raise ConfigurationError(
                "GEMINI_API_KEY is missing. Please add your valid key to the .env file "
                "(locally) or Streamlit Secrets (on Streamlit Community Cloud)."
            )
        if self.chunk_overlap >= self.chunk_size:
            raise ConfigurationError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE.")


settings = Settings()