"""PDF upload and management endpoints."""

import logging
import time

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import (
    DocumentInfo,
    DocumentListResponse,
    PDFUploadResponse,
    QueryRequest,
    QueryResponse,
)
from app.services.pdf_processor import pdf_processor
from app.services.rag_engine import rag_engine
from app.services.storage import storage_service
from app.utils.helpers import generate_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pdf", tags=["PDF Documents"])


@router.post("/upload", response_model=PDFUploadResponse)
async def upload_pdf(
    file: UploadFile = File(..., description="PDF file to upload"),
):
    """
    Upload a PDF file, process it, and index for search.

    Steps:
    1. Upload to Supabase storage
    2. Extract text from PDF
    3. Split into chunks
    4. Create embeddings and index in Qdrant
    """
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed",
        )

    try:
        start_time = time.time()

        # Read file content
        pdf_bytes = await file.read()
        logger.info(f"Received PDF: {file.filename} ({len(pdf_bytes)} bytes)")

        # Generate document ID
        document_id = generate_id("doc")

        # Upload to Supabase storage
        storage_result = await storage_service.upload_pdf(
            pdf_bytes=pdf_bytes,
            filename=file.filename,
            document_id=document_id,
        )

        # Process PDF (extract text and create chunks)
        process_result = await pdf_processor.process_pdf(
            pdf_bytes=pdf_bytes,
            filename=file.filename,
            document_id=document_id,
        )

        # Index chunks in Qdrant
        num_indexed = await rag_engine.index_chunks(process_result["chunks"])

        elapsed = time.time() - start_time
        logger.info(f"PDF processed in {elapsed:.2f}s: {num_indexed} chunks indexed")

        return PDFUploadResponse(
            success=True,
            message=f"PDF uploaded and indexed successfully in {elapsed:.2f}s",
            document_id=document_id,
            filename=file.filename,
            num_chunks=num_indexed,
            storage_url=storage_result.get("public_url"),
        )

    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query the indexed documents with a text question.
    """
    try:
        start_time = time.time()

        # Run RAG query
        result = await rag_engine.query(
            question=request.query,
            top_k=request.top_k,
        )

        elapsed = (time.time() - start_time) * 1000  # ms

        return QueryResponse(
            success=True,
            query=request.query,
            answer=result["answer"],
            sources=result["sources"],
            processing_time_ms=round(elapsed, 2),
        )

    except Exception as e:
        logger.error(f"Query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document and its indexed chunks.
    """
    try:
        # Delete from Qdrant
        await rag_engine.delete_document(document_id)

        # Note: Storage deletion would need the storage path
        # For now, we just delete from vector DB

        return {
            "success": True,
            "message": f"Document {document_id} deleted from index",
        }

    except Exception as e:
        logger.error(f"Delete error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats():
    """
    Get statistics about indexed documents.
    """
    try:
        info = await rag_engine.get_collection_info()
        return {
            "collection": info.get("name"),
            "total_chunks": info.get("points_count", 0),
            "status": info.get("status", "unknown"),
        }

    except Exception as e:
        logger.error(f"Stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
