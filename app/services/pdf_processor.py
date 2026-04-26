"""PDF processing service for text extraction and chunking."""

import asyncio
import io
import logging
from typing import List, Optional

import pdfplumber
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from app.utils.helpers import generate_id

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Process PDF files: extract text and create chunks."""

    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
    ):
        """
        Initialize PDF processor.

        Args:
            chunk_size: Size of text chunks (default from settings)
            chunk_overlap: Overlap between chunks (default from settings)
        """
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    async def extract_text(self, pdf_bytes: bytes) -> str:
        """
        Extract all text from PDF bytes.

        Args:
            pdf_bytes: PDF file as bytes

        Returns:
            Extracted text as string
        """
        try:
            # Run PDF extraction in thread pool to avoid blocking
            def _extract():
                text_parts = []
                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    logger.info(f"Processing PDF with {len(pdf.pages)} pages")
                    for page_num, page in enumerate(pdf.pages, 1):
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(f"[Page {page_num}]\n{page_text}")
                return "\n\n".join(text_parts)

            full_text = await asyncio.to_thread(_extract)
            logger.info(f"Extracted {len(full_text)} characters from PDF")

            return full_text

        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            raise RuntimeError(f"Failed to extract PDF text: {e}")

    async def extract_text_by_page(self, pdf_bytes: bytes) -> List[dict]:
        """
        Extract text from each page separately.

        Args:
            pdf_bytes: PDF file as bytes

        Returns:
            List of dicts with page number and text
        """
        try:
            def _extract_pages():
                pages = []
                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    for page_num, page in enumerate(pdf.pages, 1):
                        page_text = page.extract_text() or ""
                        pages.append({
                            "page_number": page_num,
                            "text": page_text,
                            "char_count": len(page_text),
                        })
                return pages

            return await asyncio.to_thread(_extract_pages)

        except Exception as e:
            logger.error(f"PDF page extraction error: {e}")
            raise RuntimeError(f"Failed to extract PDF pages: {e}")

    async def create_chunks(
        self,
        text: str,
        document_id: str,
        filename: str,
    ) -> List[dict]:
        """
        Split text into chunks with metadata.

        Args:
            text: Full document text
            document_id: Unique document identifier
            filename: Original filename

        Returns:
            List of chunk dictionaries with text and metadata
        """
        try:
            # Split text into chunks
            chunks = self.text_splitter.split_text(text)
            logger.info(f"Created {len(chunks)} chunks from text")

            # Add metadata to each chunk
            chunk_documents = []
            for idx, chunk_text in enumerate(chunks):
                chunk_doc = {
                    "id": f"{document_id}_chunk_{idx}",
                    "text": chunk_text,
                    "metadata": {
                        "document_id": document_id,
                        "filename": filename,
                        "chunk_index": idx,
                        "total_chunks": len(chunks),
                        "char_count": len(chunk_text),
                    },
                }
                chunk_documents.append(chunk_doc)

            return chunk_documents

        except Exception as e:
            logger.error(f"Chunking error: {e}")
            raise RuntimeError(f"Failed to create chunks: {e}")

    async def process_pdf(
        self,
        pdf_bytes: bytes,
        filename: str,
        document_id: Optional[str] = None,
    ) -> dict:
        """
        Full PDF processing pipeline: extract text and create chunks.

        Args:
            pdf_bytes: PDF file as bytes
            filename: Original filename
            document_id: Optional document ID (generated if not provided)

        Returns:
            Dict with document info and chunks
        """
        try:
            doc_id = document_id or generate_id("doc")

            # Extract text
            text = await self.extract_text(pdf_bytes)

            if not text.strip():
                raise ValueError("PDF contains no extractable text")

            # Create chunks
            chunks = await self.create_chunks(text, doc_id, filename)

            return {
                "document_id": doc_id,
                "filename": filename,
                "full_text": text,
                "chunks": chunks,
                "num_chunks": len(chunks),
                "total_chars": len(text),
            }

        except Exception as e:
            logger.error(f"PDF processing error: {e}")
            raise


# Default processor instance
pdf_processor = PDFProcessor()
