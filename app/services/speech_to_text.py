"""Speech-to-Text service using OpenAI Whisper (local)."""

import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Optional

import whisper

from app.config import settings

logger = logging.getLogger(__name__)


class SpeechToText:
    """Speech-to-Text using OpenAI Whisper (runs locally)."""

    _instance: Optional["SpeechToText"] = None
    _model = None
    _initialized: bool = False

    def __new__(cls):
        """Singleton pattern to load model only once."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _ensure_model_loaded(self):
        """Lazy load the Whisper model on first use."""
        if not SpeechToText._initialized:
            logger.info(f"Loading Whisper model: {settings.whisper_model}")
            SpeechToText._model = whisper.load_model(settings.whisper_model)
            SpeechToText._initialized = True
            logger.info("Whisper model loaded successfully")

    @property
    def model(self):
        """Get the loaded Whisper model (lazy initialization)."""
        self._ensure_model_loaded()
        return SpeechToText._model

    async def transcribe_audio(
        self,
        audio_data: bytes,
        language: str = "en",
    ) -> dict:
        """
        Transcribe audio bytes to text.

        Args:
            audio_data: Raw audio bytes
            language: Language code (default: "en")

        Returns:
            dict with 'text', 'language', and 'segments'
        """
        tmp_path = None
        try:
            # Save audio to temporary file (Whisper requires file path)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_file.write(audio_data)
                tmp_path = tmp_file.name

            logger.info(f"Transcribing audio file: {tmp_path}")

            # Transcribe with Whisper (run in thread pool to avoid blocking)
            result = await asyncio.to_thread(
                self.model.transcribe,
                tmp_path,
                language=language,
                task="transcribe",
                fp16=False,  # Use FP32 for CPU compatibility
            )

            logger.info(f"Transcription complete: {result['text'][:100]}...")

            return {
                "text": result["text"].strip(),
                "language": result.get("language", language),
                "segments": result.get("segments", []),
            }

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise RuntimeError(f"Failed to transcribe audio: {e}")
        finally:
            # Clean up temporary file
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)

    async def transcribe_file(self, file_path: str, language: str = "en") -> dict:
        """
        Transcribe audio from file path.

        Args:
            file_path: Path to audio file
            language: Language code (default: "en")

        Returns:
            dict with 'text', 'language', and 'segments'
        """
        try:
            logger.info(f"Transcribing file: {file_path}")

            # Run in thread pool to avoid blocking event loop
            result = await asyncio.to_thread(
                self.model.transcribe,
                file_path,
                language=language,
                task="transcribe",
                fp16=False,
            )

            return {
                "text": result["text"].strip(),
                "language": result.get("language", language),
                "segments": result.get("segments", []),
            }

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise RuntimeError(f"Failed to transcribe file: {e}")


# Singleton instance
stt_service = SpeechToText()
