"""Voice Q&A endpoints."""

import base64
import io
import logging
import os
import tempfile
import time

from fastapi import APIRouter, File, HTTPException, UploadFile, Form
from fastapi.responses import StreamingResponse, JSONResponse

from app.services.rag_engine import rag_engine
from app.services.speech_to_text import stt_service
from app.services.text_to_speech import tts_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["Voice Q&A"])


@router.post("/query")
async def voice_query(
    audio: UploadFile = File(..., description="Audio file with the question"),
    language: str = Form(default="en", description="Language code"),
):
    """
    Process a voice query:
    1. Transcribe audio to text (Whisper)
    2. Search documents and generate answer (RAG)
    3. Convert answer to speech (gTTS)
    4. Return both text and audio response
    """
    try:
        start_time = time.time()

        # Read audio file
        audio_bytes = await audio.read()
        logger.info(f"Received audio: {len(audio_bytes)} bytes")

        # Save to temp file for Whisper
        with tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False
        ) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_path = tmp_file.name

        try:
            # Step 1: Transcribe audio to text
            transcription = await stt_service.transcribe_file(
                tmp_path, language=language
            )
            transcribed_text = transcription["text"]
            logger.info(f"Transcribed: {transcribed_text}")

            if not transcribed_text.strip():
                raise HTTPException(
                    status_code=400,
                    detail="Could not transcribe audio. Please speak clearly.",
                )

            # Step 2: Query RAG engine
            rag_result = await rag_engine.query(question=transcribed_text)
            answer = rag_result["answer"]
            sources = rag_result["sources"]

            # Step 3: Convert answer to speech
            audio_response = await tts_service.synthesize(answer, language=language)

            # Encode audio as base64 for JSON response
            audio_base64 = base64.b64encode(audio_response).decode("utf-8")

            elapsed = (time.time() - start_time) * 1000

            return JSONResponse(
                content={
                    "success": True,
                    "transcribed_text": transcribed_text,
                    "answer": answer,
                    "audio_base64": audio_base64,
                    "audio_content_type": "audio/mpeg",
                    "sources": sources,
                    "processing_time_ms": round(elapsed, 2),
                }
            )

        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Voice query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transcribe")
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file to transcribe"),
    language: str = Form(default="en", description="Language code"),
):
    """
    Transcribe audio to text only (no RAG query).
    """
    try:
        audio_bytes = await audio.read()

        # Save to temp file
        with tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False
        ) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_path = tmp_file.name

        try:
            result = await stt_service.transcribe_file(tmp_path, language=language)
            return {
                "success": True,
                "text": result["text"],
                "language": result["language"],
            }
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/synthesize")
async def synthesize_speech(
    text: str = Form(..., description="Text to convert to speech"),
    language: str = Form(default="en", description="Language code"),
):
    """
    Convert text to speech only.
    Returns audio as streaming response.
    """
    try:
        audio_bytes = await tts_service.synthesize(text, language=language)

        return StreamingResponse(
            io.BytesIO(audio_bytes),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "attachment; filename=speech.mp3",
            },
        )

    except Exception as e:
        logger.error(f"Synthesis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query-text-to-voice")
async def text_query_voice_response(
    query: str = Form(..., description="Text question"),
    language: str = Form(default="en", description="Language for response"),
):
    """
    Text query with voice response:
    1. Search documents (RAG)
    2. Generate answer
    3. Convert to speech
    """
    try:
        start_time = time.time()

        # Query RAG
        rag_result = await rag_engine.query(question=query)
        answer = rag_result["answer"]

        # Convert to speech
        audio_bytes = await tts_service.synthesize(answer, language=language)
        audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

        elapsed = (time.time() - start_time) * 1000

        return {
            "success": True,
            "query": query,
            "answer": answer,
            "audio_base64": audio_base64,
            "audio_content_type": "audio/mpeg",
            "sources": rag_result["sources"],
            "processing_time_ms": round(elapsed, 2),
        }

    except Exception as e:
        logger.error(f"Text-to-voice query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
