"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Voice Q&A Agent"
    app_version: str = "1.0.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # Gemini API
    gemini_api_key: str

    # Qdrant
    qdrant_url: str
    qdrant_api_key: str
    qdrant_collection_name: str = "pdf_documents"

    # Supabase
    supabase_url: str
    supabase_key: str
    supabase_bucket: str = "pdf-documents"

    # Model Settings
    embedding_model: str = "gemini-embedding-2"
    embedding_dimension: int = 3072
    llm_model: str = "gemini-2.5-flash"

    # RAG Settings
    top_k_chunks: int = 5
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Whisper Settings
    whisper_model: str = "base"

    # Audio Settings
    max_audio_duration: int = 60
    sample_rate: int = 16000


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
