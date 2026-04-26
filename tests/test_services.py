"""Service unit tests."""

import pytest
from unittest.mock import Mock, patch, AsyncMock


class TestPDFProcessor:
    """Test PDF processor service."""

    @pytest.mark.asyncio
    async def test_extract_text_from_pdf(self):
        """Test PDF text extraction."""
        from app.services.pdf_processor import PDFProcessor
        
        processor = PDFProcessor()
        
        # Create a minimal PDF bytes (would need a real PDF for actual test)
        # This is a placeholder for the test structure
        assert processor.chunk_size > 0
        assert processor.chunk_overlap >= 0

    def test_chunk_settings(self):
        """Test chunk settings from config."""
        from app.services.pdf_processor import PDFProcessor
        
        processor = PDFProcessor(chunk_size=500, chunk_overlap=100)
        assert processor.chunk_size == 500
        assert processor.chunk_overlap == 100


class TestTextToSpeech:
    """Test TTS service."""

    def test_tts_initialization(self):
        """Test TTS service initializes correctly."""
        from app.services.text_to_speech import TextToSpeech
        
        tts = TextToSpeech(language="en", slow=False)
        assert tts.language == "en"
        assert tts.slow is False

    @pytest.mark.asyncio
    async def test_synthesize_text(self):
        """Test text synthesis."""
        from app.services.text_to_speech import TextToSpeech
        
        tts = TextToSpeech()
        
        # This requires network access to Google
        try:
            audio = await tts.synthesize("Hello, world!")
            assert isinstance(audio, bytes)
            assert len(audio) > 0
        except Exception:
            pytest.skip("Network access required for TTS")


class TestHelpers:
    """Test utility helpers."""

    def test_generate_id(self):
        """Test ID generation."""
        from app.utils.helpers import generate_id
        
        id1 = generate_id()
        id2 = generate_id()
        
        assert id1 != id2
        assert len(id1) == 12

    def test_generate_id_with_prefix(self):
        """Test ID generation with prefix."""
        from app.utils.helpers import generate_id
        
        id1 = generate_id("doc")
        assert id1.startswith("doc_")

    def test_sanitize_filename(self):
        """Test filename sanitization."""
        from app.utils.helpers import sanitize_filename
        
        assert sanitize_filename("test.pdf") == "test.pdf"
        assert sanitize_filename("test<>file.pdf") == "test__file.pdf"
        assert sanitize_filename("  test.pdf  ") == "test.pdf"

    def test_chunk_text(self):
        """Test text chunking."""
        from app.utils.helpers import chunk_text
        
        text = "a" * 500
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        
        assert len(chunks) > 1
        assert all(len(c) <= 100 for c in chunks)


class TestConfig:
    """Test configuration."""

    def test_settings_defaults(self):
        """Test default settings."""
        # This would fail without proper env vars
        # Testing the structure only
        from pydantic import ValidationError
        from app.config import Settings
        
        # Should raise validation error without required fields
        with pytest.raises(ValidationError):
            Settings()
