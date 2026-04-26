"""Text-to-Speech service using gTTS (Google Text-to-Speech)."""

import asyncio
import io
import logging
import tempfile
from typing import Optional

from gtts import gTTS

logger = logging.getLogger(__name__)


class TextToSpeech:
    """Text-to-Speech using gTTS (free, unlimited)."""

    def __init__(self, language: str = "en", slow: bool = False):
        """
        Initialize TTS service.

        Args:
            language: Language code (default: "en")
            slow: Slow speech mode (default: False)
        """
        self.language = language
        self.slow = slow

    async def synthesize(
        self,
        text: str,
        language: Optional[str] = None,
        slow: Optional[bool] = None,
    ) -> bytes:
        """
        Convert text to speech audio bytes.

        Args:
            text: Text to convert to speech
            language: Override default language
            slow: Override slow mode

        Returns:
            Audio bytes (MP3 format)
        """
        try:
            lang = language or self.language
            is_slow = slow if slow is not None else self.slow

            logger.info(f"Synthesizing speech: {text[:100]}...")

            # Run gTTS in thread pool (it makes network requests)
            def _synthesize():
                tts = gTTS(text=text, lang=lang, slow=is_slow)
                audio_buffer = io.BytesIO()
                tts.write_to_fp(audio_buffer)
                audio_buffer.seek(0)
                return audio_buffer.read()

            audio_bytes = await asyncio.to_thread(_synthesize)
            logger.info(f"Generated audio: {len(audio_bytes)} bytes")

            return audio_bytes

        except Exception as e:
            logger.error(f"TTS error: {e}")
            raise RuntimeError(f"Failed to synthesize speech: {e}")

    async def synthesize_to_file(
        self,
        text: str,
        output_path: str,
        language: Optional[str] = None,
        slow: Optional[bool] = None,
    ) -> str:
        """
        Convert text to speech and save to file.

        Args:
            text: Text to convert
            output_path: Path to save audio file
            language: Override default language
            slow: Override slow mode

        Returns:
            Path to saved audio file
        """
        try:
            lang = language or self.language
            is_slow = slow if slow is not None else self.slow

            logger.info(f"Synthesizing to file: {output_path}")

            # Run in thread pool
            def _save():
                tts = gTTS(text=text, lang=lang, slow=is_slow)
                tts.save(output_path)

            await asyncio.to_thread(_save)

            logger.info(f"Audio saved to: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"TTS file error: {e}")
            raise RuntimeError(f"Failed to save speech: {e}")

    async def get_temp_audio_file(
        self,
        text: str,
        language: Optional[str] = None,
    ) -> str:
        """
        Create a temporary audio file.

        Args:
            text: Text to convert
            language: Language code

        Returns:
            Path to temporary audio file
        """
        with tempfile.NamedTemporaryFile(
            suffix=".mp3", delete=False, prefix="tts_"
        ) as tmp_file:
            output_path = tmp_file.name

        await self.synthesize_to_file(text, output_path, language)
        return output_path


# Default TTS instance
tts_service = TextToSpeech()
