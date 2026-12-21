#!/usr/bin/env python3
"""
Install Hindi (hin) + English (eng) Tesseract language data into backend/tessdata.

The UB-Mannheim Windows installer only ships English by default. This script
downloads the free tessdata_fast Hindi model from the official tesseract-ocr
repo and copies the locally installed eng data alongside it, so the document
upload OCR can read Hindi prescriptions without needing admin rights on
C:\\Program Files.

Run:  python scripts/install_tesseract_langs.py
"""

import os
import shutil
import sys
import urllib.request

HIN_URL = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/hin.traineddata"
BACKEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
TESSDATA_DIR = os.path.join(BACKEND_DIR, "tessdata")

ENG_SOURCES = [
    r"C:\Program Files\Tesseract-OCR\tessdata\eng.traineddata",
    r"C:\Program Files (x86)\Tesseract-OCR\tessdata\eng.traineddata",
]


def main() -> int:
    os.makedirs(TESSDATA_DIR, exist_ok=True)
    ok = True

    # 1. Hindi language data (download)
    hin_dest = os.path.join(TESSDATA_DIR, "hin.traineddata")
    if os.path.isfile(hin_dest) and os.path.getsize(hin_dest) > 1_000_000:
        print(f"[skip] hin.traineddata already present ({os.path.getsize(hin_dest)} bytes)")
    else:
        print(f"[get ] {HIN_URL}")
        try:
            urllib.request.urlretrieve(HIN_URL, hin_dest)
            size = os.path.getsize(hin_dest)
            if size < 1_000_000:
                raise RuntimeError(f"download too small ({size} bytes)")
            print(f"[ ok ] hin.traineddata ({size // 1048576} MB)")
        except Exception as exc:
            print(f"[fail] hin download: {exc}")
            ok = False

    # 2. English language data (copy from local install so both live together)
    eng_dest = os.path.join(TESSDATA_DIR, "eng.traineddata")
    if os.path.isfile(eng_dest) and os.path.getsize(eng_dest) > 1_000_000:
        print("[skip] eng.traineddata already present")
    else:
        copied = False
        for src in ENG_SOURCES:
            if os.path.isfile(src):
                shutil.copy2(src, eng_dest)
                print(f"[ ok ] eng.traineddata copied from {src}")
                copied = True
                break
        if not copied:
            print("[warn] local eng.traineddata not found — Hindi-only OCR will still work")
    # osd (orientation) is optional
    for src in ENG_SOURCES:
        osd_src = os.path.join(os.path.dirname(src), "osd.traineddata")
        osd_dest = os.path.join(TESSDATA_DIR, "osd.traineddata")
        if os.path.isfile(osd_src) and not os.path.isfile(osd_dest):
            shutil.copy2(osd_src, osd_dest)
            print("[ ok ] osd.traineddata copied")
            break

    print(f"\nTessdata ready at: {TESSDATA_DIR}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
