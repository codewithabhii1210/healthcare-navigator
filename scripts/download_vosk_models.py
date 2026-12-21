#!/usr/bin/env python3
"""
Download the local Vosk speech models used by the /speech/transcribe-audio fallback.

Models (free, from alphacephei.com — the official Vosk model registry):
  - vosk-model-small-hi-0.22     (Hindi, ~40 MB)
  - vosk-model-small-en-in-0.4   (Indian English, ~40 MB)

They are unpacked into backend/models/ where the API looks for them.
Run:  python scripts/download_vosk_models.py
"""

import io
import os
import sys
import zipfile
import urllib.request

MODELS = [
    "vosk-model-small-hi-0.22",
    "vosk-model-small-en-in-0.4",
]
BASE_URL = "https://alphacephei.com/vosk/models/{}.zip"
BACKEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
MODELS_DIR = os.path.join(BACKEND_DIR, "models")


def download(model_name: str) -> bool:
    dest = os.path.join(MODELS_DIR, model_name)
    if os.path.isdir(dest) and os.path.isdir(os.path.join(dest, "am")):
        print(f"[skip] {model_name} already installed")
        return True

    url = BASE_URL.format(model_name)
    print(f"[get ] {url}")
    try:
        with urllib.request.urlopen(url, timeout=120) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            chunks = []
            read = 0
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                chunks.append(chunk)
                read += len(chunk)
                if total:
                    pct = read * 100 // total
                    print(f"\r       {read // 1048576} MB / {total // 1048576} MB ({pct}%)", end="")
            data = b"".join(chunks)
        print(f"\n[zip ] unpacking {model_name} ...")
        os.makedirs(MODELS_DIR, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            zf.extractall(MODELS_DIR)
        ok = os.path.isdir(os.path.join(dest, "am"))
        print(f"[ ok ] {model_name}" if ok else "[fail] model folder missing after unpack")
        return ok
    except Exception as exc:
        print(f"\n[fail] {model_name}: {exc}")
        return False


def main() -> int:
    print("Vosk local speech model installer (offline-capable fallback engine)")
    results = [download(m) for m in MODELS]
    if all(results):
        print("\nAll models installed. Restart the backend to pick them up.")
        return 0
    print(
        "\nSome models failed to download. The API will keep returning an honest "
        "503 for audio transcription until a model is present — transcripts are "
        "never fabricated."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
