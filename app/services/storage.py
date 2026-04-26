"""Storage service using Supabase for PDF files."""

import asyncio
import logging
from typing import Optional

from supabase import create_client, Client

from app.config import settings
from app.utils.helpers import generate_id, sanitize_filename

logger = logging.getLogger(__name__)


class StorageService:
    """Supabase storage service for PDF files."""

    _instance: Optional["StorageService"] = None
    _client: Optional[Client] = None
    _initialized: bool = False

    def __new__(cls):
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _ensure_initialized(self):
        """Lazy initialization of Supabase client."""
        if StorageService._initialized:
            return
        
        logger.info("Initializing Supabase client")
        StorageService._client = create_client(
            settings.supabase_url,
            settings.supabase_key,
        )
        StorageService._initialized = True
        logger.info("Supabase client initialized")

    @property
    def client(self) -> Client:
        """Get Supabase client."""
        self._ensure_initialized()
        return StorageService._client

    @property
    def bucket(self) -> str:
        """Get storage bucket name."""
        return settings.supabase_bucket

    async def upload_pdf(
        self,
        pdf_bytes: bytes,
        filename: str,
        document_id: Optional[str] = None,
    ) -> dict:
        """
        Upload PDF to Supabase storage.

        Args:
            pdf_bytes: PDF file bytes
            filename: Original filename
            document_id: Optional document ID

        Returns:
            Dict with upload info
        """
        try:
            doc_id = document_id or generate_id("doc")
            safe_filename = sanitize_filename(filename)
            storage_path = f"{doc_id}/{safe_filename}"

            logger.info(f"Uploading PDF to: {storage_path}")

            # Upload to Supabase storage (run in thread pool)
            def _upload():
                self.client.storage.from_(self.bucket).upload(
                    path=storage_path,
                    file=pdf_bytes,
                    file_options={"content-type": "application/pdf"},
                )
                return self.client.storage.from_(self.bucket).get_public_url(
                    storage_path
                )

            public_url = await asyncio.to_thread(_upload)

            logger.info(f"PDF uploaded successfully: {public_url}")

            return {
                "document_id": doc_id,
                "filename": safe_filename,
                "storage_path": storage_path,
                "public_url": public_url,
                "size_bytes": len(pdf_bytes),
            }

        except Exception as e:
            logger.error(f"Upload error: {e}")
            raise RuntimeError(f"Failed to upload PDF: {e}")

    async def download_pdf(self, storage_path: str) -> bytes:
        """
        Download PDF from Supabase storage.

        Args:
            storage_path: Path in storage bucket

        Returns:
            PDF file bytes
        """
        try:
            logger.info(f"Downloading PDF from: {storage_path}")

            result = await asyncio.to_thread(
                self.client.storage.from_(self.bucket).download,
                storage_path,
            )

            logger.info(f"Downloaded {len(result)} bytes")
            return result

        except Exception as e:
            logger.error(f"Download error: {e}")
            raise RuntimeError(f"Failed to download PDF: {e}")

    async def delete_pdf(self, storage_path: str) -> bool:
        """
        Delete PDF from Supabase storage.

        Args:
            storage_path: Path in storage bucket

        Returns:
            True if deleted successfully
        """
        try:
            logger.info(f"Deleting PDF: {storage_path}")

            await asyncio.to_thread(
                self.client.storage.from_(self.bucket).remove,
                [storage_path],
            )

            logger.info("PDF deleted successfully")
            return True

        except Exception as e:
            logger.error(f"Delete error: {e}")
            raise RuntimeError(f"Failed to delete PDF: {e}")

    async def list_files(self, prefix: str = "") -> list:
        """
        List files in storage bucket.

        Args:
            prefix: Optional path prefix to filter

        Returns:
            List of file objects
        """
        try:
            result = await asyncio.to_thread(
                self.client.storage.from_(self.bucket).list,
                prefix,
            )
            return result

        except Exception as e:
            logger.error(f"List error: {e}")
            raise RuntimeError(f"Failed to list files: {e}")

    async def ensure_bucket_exists(self) -> bool:
        """
        Ensure the storage bucket exists.

        Returns:
            True if bucket exists or was created
        """
        try:
            # Try to list buckets
            buckets = self.client.storage.list_buckets()
            bucket_names = [b.name for b in buckets]

            if self.bucket not in bucket_names:
                logger.info(f"Creating bucket: {self.bucket}")
                self.client.storage.create_bucket(
                    self.bucket,
                    options={"public": True},
                )
                logger.info("Bucket created successfully")

            return True

        except Exception as e:
            logger.warning(f"Bucket check/create warning: {e}")
            return True  # May already exist


# Singleton instance
storage_service = StorageService()
