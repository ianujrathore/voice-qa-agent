"""Pydantic schemas for request/response validation."""

from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, Field


def _utc_now() -> datetime:
    """Get current UTC time."""
    return datetime.now(timezone.utc)


# Health Check
class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str
    timestamp: datetime = Field(default_factory=_utc_now)
    services: dict = Field(default_factory=dict)


# PDF Upload
class PDFUploadResponse(BaseModel):
    """Response after successful PDF upload and processing."""

    success: bool = True
    message: str
    document_id: str
    filename: str
    num_chunks: int
    storage_url: Optional[str] = None


# Document Info
class DocumentInfo(BaseModel):
    """Information about a stored document."""

    document_id: str
    filename: str
    uploaded_at: datetime
    num_chunks: int
    storage_url: Optional[str] = None


class DocumentListResponse(BaseModel):
    """List of all documents."""

    documents: List[DocumentInfo]
    total_count: int


# Query
class QueryRequest(BaseModel):
    """Text query request."""

    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class QueryResponse(BaseModel):
    """Response to a text or voice query."""

    success: bool = True
    query: str
    answer: str
    sources: List[dict] = Field(default_factory=list)
    processing_time_ms: float


# Voice Query
class VoiceQueryResponse(BaseModel):
    """Response to a voice query with audio."""

    success: bool = True
    transcribed_text: str
    answer: str
    audio_url: str
    sources: List[dict] = Field(default_factory=list)
    processing_time_ms: float
