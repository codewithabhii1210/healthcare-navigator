"""
Local Vosk speech engine helper.

Loads a Vosk model from disk when one is installed and transcribes raw PCM WAV
audio for real. Never fabricates transcripts: callers must handle the
"model not installed" case explicitly.
"""

import glob
import io
import os
import threading
import wave
from typing import Optional

_model = None
_model_searched = False
_lock = threading.Lock()

# Typical browser capture format; Vosk wants 16-bit PCM WAV.
SUPPORTED_RATES = (8000, 16000, 32000, 44100, 48000)


def find_model_dir() -> Optional[str]:
    """Locate an installed Vosk model directory."""
    candidates = []

    env_path = os.environ.get("VOSK_MODEL_PATH", "").strip()
    if env_path:
        candidates.append(env_path)

    # backend/models/* (project convention) — also check repo-root models/
    here = os.path.dirname(os.path.abspath(__file__))  # backend/app/services
    backend_dir = os.path.dirname(os.path.dirname(here))  # backend/
    root_dir = os.path.dirname(backend_dir)  # repo root
    candidates.extend(sorted(glob.glob(os.path.join(backend_dir, "models", "*"))))
    candidates.extend(sorted(glob.glob(os.path.join(backend_dir, "model", "*"))))
    candidates.extend(sorted(glob.glob(os.path.join(root_dir, "models", "*"))))

    for path in candidates:
        if path and os.path.isdir(path) and os.path.isdir(os.path.join(path, "am")):
            return path
    return None


def get_model():
    """Return the cached Vosk model, or None when no model is installed."""
    global _model, _model_searched
    with _lock:
        if _model is not None:
            return _model
        if _model_searched:
            return None
        _model_searched = True
        model_dir = find_model_dir()
        if not model_dir:
            import logging

            logging.warning(
                "vosk_engine: no model dir found (VOSK_MODEL_PATH=%r)",
                os.environ.get("VOSK_MODEL_PATH"),
            )
            return None
        try:
            from vosk import Model, SetLogLevel

            SetLogLevel(-1)
            _model = Model(model_dir)
            return _model
        except Exception as exc:
            import logging

            logging.warning("vosk_engine: model load failed from %s: %s", model_dir, exc)
            _model = None
            return None


def transcribe_pcm_wav(content: bytes, model) -> str:
    """
    Transcribe a PCM WAV byte blob with the given Vosk model.

    Raises:
        ValueError: when the bytes are not a readable PCM WAV file, or the
                    sample rate is unsupported.
    """
    from vosk import KaldiRecognizer

    try:
        with wave.open(io.BytesIO(content), "rb") as wav:
            rate = wav.getframerate()
            channels = wav.getnchannels()
            sampwidth = wav.getsampwidth()
    except (wave.Error, EOFError) as exc:
        raise ValueError("not_a_wav_file") from exc

    if sampwidth != 2:
        raise ValueError("not_16bit_pcm")
    if rate not in SUPPORTED_RATES:
        raise ValueError("unsupported_sample_rate")
    if channels not in (1, 2):
        raise ValueError("unsupported_channels")

    recognizer = KaldiRecognizer(model, rate)
    recognizer.SetWords(False)

    try:
        with wave.open(io.BytesIO(content), "rb") as wav:
            while True:
                data = wav.readframes(4000)
                if not data:
                    break
                recognizer.AcceptWaveform(data)
    except Exception as exc:
        raise ValueError("audio_read_failed") from exc

    import json

    result = json.loads(recognizer.FinalResult())
    return (result.get("text") or "").strip()
