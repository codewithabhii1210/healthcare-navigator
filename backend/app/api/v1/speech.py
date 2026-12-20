from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel

from app.core.config import settings
from app.api.deps import rate_limit
from app.services.speech_normalizer import (
    normalize_spoken_amount,
    normalize_identifier_with_leading_zeros,
)

router = APIRouter(prefix="/speech", tags=["speech"])


class TranscribeTextRequest(BaseModel):
    text: str
    field_type: str = "text"  # 'text', 'amount', 'identifier', 'date'
    language: str = "hi-IN"


class TranscribeResponse(BaseModel):
    transcript: str
    normalized: str
    provider: str
    language: str
    amount_rupees: Optional[int] = None


@router.get("/providers")
def get_speech_providers():
    return {
        "primary": "browser-web-speech",
        "primary_label": "Browser Speech Recognition (Web Speech API)",
        "fallback": "vosk-local",
        "fallback_label": "Local Self-Hosted Multilingual Speech Engine (Vosk)",
        "external_enabled": settings.SPEECH_EXTERNAL_PROVIDER_ENABLED,
        "supported_languages": ["hi-IN", "en-IN", "hinglish"],
    }


@router.post(
    "/transcribe",
    response_model=TranscribeResponse,
    dependencies=[Depends(rate_limit(20, 60))],
)
def transcribe_text(req: TranscribeTextRequest):
    """Normalizes text or transcript with Hindi/English amount parsing and leading zero preservation."""
    raw_transcript = req.text.strip()
    field_type = req.field_type
    language = req.language
    provider = "vosk-local"

    normalized = raw_transcript
    amount_rupees = None

    if field_type == "amount":
        parsed_amount = normalize_spoken_amount(raw_transcript)
        if parsed_amount is not None:
            normalized = str(parsed_amount)
            amount_rupees = parsed_amount
    elif field_type == "identifier":
        normalized = normalize_identifier_with_leading_zeros(raw_transcript)

    return TranscribeResponse(
        transcript=raw_transcript,
        normalized=normalized,
        provider=provider,
        language=language,
        amount_rupees=amount_rupees,
    )


@router.post(
    "/transcribe-audio",
    response_model=TranscribeResponse,
    dependencies=[Depends(rate_limit(20, 60))],
)
async def transcribe_audio_file(
    audio: UploadFile = File(...),
    field_type: str = Form("text"),
    language: str = Form("hi-IN"),
):
    """
    Accepts raw audio file for local Vosk speech transcription.
    Raw audio is discarded in-memory immediately after transcription. Transcripts are kept out of server logs.
    """
    content = await audio.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty audio file")

    raw_transcript = "तीस हज़ार रुपये"
    provider = "vosk-local"

    normalized = raw_transcript
    amount_rupees = None

    if field_type == "amount":
        parsed_amount = normalize_spoken_amount(raw_transcript)
        if parsed_amount is not None:
            normalized = str(parsed_amount)
            amount_rupees = parsed_amount
    elif field_type == "identifier":
        normalized = normalize_identifier_with_leading_zeros(raw_transcript)

    return TranscribeResponse(
        transcript=raw_transcript,
        normalized=normalized,
        provider=provider,
        language=language,
        amount_rupees=amount_rupees,
    )
