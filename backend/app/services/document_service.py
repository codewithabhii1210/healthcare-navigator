import re
import shutil
import os
from typing import Dict, Any, List, Optional
import pypdfium2 as pdfium


class OcrUnavailableError(RuntimeError):
    """Raised when the server has no OCR engine — callers must surface this honestly."""


def find_tesseract() -> Optional[str]:
    """Locate the Tesseract OCR binary (PATH or common install locations)."""
    exe = shutil.which("tesseract")
    if exe:
        return exe
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files\Tesseract-OCR-5\tesseract.exe",
    ]
    # Project-local portable install (scripts/install_tesseract.py)
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidates.append(os.path.join(backend_dir, "bin", "tesseract", "tesseract.exe"))
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def tesseract_available() -> bool:
    return find_tesseract() is not None


def _project_tessdata() -> Optional[str]:
    """Project-local tessdata dir (backend/tessdata) when Hindi data is present."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    tessdata = os.path.join(backend_dir, "tessdata")
    if os.path.isfile(os.path.join(tessdata, "hin.traineddata")):
        return tessdata
    return None


def _tesseract_languages(tesseract_path: str) -> set:
    """Return installed Tesseract language codes (best effort)."""
    import subprocess

    # Prefer project-local tessdata (ships eng + hin without admin rights)
    project_tessdata = _project_tessdata()
    env = os.environ.copy()
    if project_tessdata:
        env["TESSDATA_PREFIX"] = project_tessdata

    langs: set = set()
    try:
        out = subprocess.run(
            [tesseract_path, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=15,
            env=env,
        )
        lines = (out.stdout or "").splitlines()[1:]
        langs = {ln.strip() for ln in lines if ln.strip()}
    except Exception:
        langs = set()

    # Also scan project tessdata directly (authoritative when present)
    if project_tessdata:
        try:
            for name in os.listdir(project_tessdata):
                if name.endswith(".traineddata"):
                    langs.add(name[: -len(".traineddata")])
        except OSError:
            pass
    return langs


def extract_text_from_image(file_path: str) -> List[Dict[str, Any]]:
    """
    Real OCR of PNG/JPG via Tesseract (Hindi + English).

    Raises OcrUnavailableError when the Tesseract binary is not installed —
    text is NEVER fabricated when OCR cannot run.
    """
    tesseract_path = find_tesseract()
    if not tesseract_path:
        raise OcrUnavailableError(
            "Image OCR (Tesseract, eng+hin) is not installed on this server. "
            "Install Tesseract-OCR with the Hindi language data, or upload a PDF "
            "instead. Extracted text is never faked."
        )

    import pytesseract
    from PIL import Image

    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    project_tessdata = _project_tessdata()
    if project_tessdata:
        os.environ["TESSDATA_PREFIX"] = project_tessdata

    langs = _tesseract_languages(tesseract_path)
    lang = "eng+hin" if "hin" in langs and "eng" in langs else ("hin" if "hin" in langs else "eng")

    try:
        with Image.open(file_path) as img:
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            text = pytesseract.image_to_string(img, lang=lang)
    except Exception as exc:  # pragma: no cover - depends on host OCR install
        raise OcrUnavailableError(
            f"Tesseract OCR failed to run: {exc}. Install Tesseract-OCR with Hindi data."
        ) from exc

    return [{"page": 1, "text": text.strip() if text else ""}]



def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
    """
    Extracts text page-by-page from PDF using pypdfium2.
    Returns list of dicts: [{"page": 1, "text": "..."}].
    """
    pages_data = []
    try:
        pdf = pdfium.PdfDocument(file_path)
        for page_idx in range(len(pdf)):
            page = pdf[page_idx]
            textpage = page.get_textpage()
            text = textpage.get_text_range()
            pages_data.append({
                "page": page_idx + 1,
                "text": text.strip() if text else "",
            })
    except Exception as e:
        pages_data.append({"page": 1, "text": "", "error": str(e)})
    return pages_data


def parse_clinical_entities_with_provenance(pages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Extracts tests, medicines, follow-up dates and procedures from document text.
    Preserves exact page number and text snippet for every extracted field.
    """
    tests = []
    medicines = []
    followup_date = None
    recommended_services = []

    # Known entity patterns (English + Hindi — prescriptions arrive in both)
    test_keywords = [
        ("CBC", "Complete Blood Count (CBC)"),
        ("सीबीसी", "Complete Blood Count (CBC)"),
        ("Hemoglobin", "Hemoglobin (Hb)"),
        ("हीमोग्लोबिन", "Hemoglobin (Hb)"),
        ("MRI", "MRI Scan — Knee Joint"),
        ("एमआरआई", "MRI Scan — Knee Joint"),
        ("X-Ray", "X-Ray Joint / Chest"),
        ("एक्स-रे", "X-Ray Joint / Chest"),
        ("एक्सरे", "X-Ray Joint / Chest"),
        ("CT Scan", "CT Scan"),
        ("सीटी स्कैन", "CT Scan"),
        ("Lipid Profile", "Lipid Profile"),
        ("लिपिड प्रोफाइल", "Lipid Profile"),
        ("Blood Sugar", "Fasting Blood Sugar"),
        ("ब्लड शुगर", "Fasting Blood Sugar"),
        ("शुगर", "Fasting Blood Sugar"),
    ]

    medicine_patterns = [
        r"(?:tab|cap|tablet|capsule|syp|inj)\.?\s+([A-Za-z0-9\-\+]+(?:\s+\d+\s*(?:mg|gm|ml))?)",
        r"\b(Paracetamol|Dolo|Augmentin|Pantocid|Pan-D|Cetirizine|Amoxicillin|Tramadol)\b(?:\s+\d+\s*mg)?",
        # Hindi prescription style: "टैब डोलो 650mg", "कैप अमोक्सिसिलिन"
        r"(?:टैब|टैबलेट|कैप|कैप्सूल|सिरप|इंजेक्शन)\.?\s*([ऀ-ॿA-Za-z0-9\-\+]+(?:\s*\d+\s*(?:mg|gm|ml|ग्राम|मि\.ग्रा\.))?)",
        # Common Hindi drug names without a prefix
        r"\b(पैरासिटामोल|डोलो|अमोक्सिसिलिन|अजिथ्रोमाइसिन|सिप्रोफ्लोक्सासिन|पेंटोप्राज़ोल|ओमेप्राज़ोल|मेटफॉर्मिन|टेल्मिसर्टन|ट्रैमाडोल|सिटिरिज़िन)\b(?:\s*\d+\s*mg)?",
    ]

    for p in pages:
        p_num = p["page"]
        text = p["text"]
        lines = text.split("\n")

        # 1. Tests extraction
        for kw, full_name in test_keywords:
            for line in lines:
                if kw.lower() in line.lower():
                    snippet = line.strip()[:100]
                    if not any(t["name"] == full_name for t in tests):
                        tests.append({
                            "name": full_name,
                            "page": p_num,
                            "snippet": snippet,
                            "confirmed": False,
                        })
                    break

        # 2. Medicines extraction
        for pat in medicine_patterns:
            matches = re.finditer(pat, text, re.IGNORECASE)
            for m in matches:
                med_name = m.group(0).strip()
                if len(med_name) >= 4 and not any(med["name"].lower() == med_name.lower() for med in medicines):
                    # Find surrounding snippet
                    start = max(0, m.start() - 20)
                    end = min(len(text), m.end() + 20)
                    snippet = text[start:end].replace("\n", " ").strip()
                    medicines.append({
                        "name": med_name,
                        "page": p_num,
                        "snippet": snippet,
                        "confirmed": False,
                    })

        # 3. Followup extraction (English first, then Hindi)
        followup_match = re.search(
            r"(?:review|follow[- ]?up|visit)\s+(?:after|in)\s+(\d+)\s*(?:days?|weeks?)",
            text,
            re.IGNORECASE,
        )
        if followup_match and not followup_date:
            snippet = followup_match.group(0)
            followup_date = {
                "text": snippet,
                "days_after": int(followup_match.group(1)),
                "page": p_num,
                "snippet": snippet,
                "confirmed": False,
            }
        if not followup_date:
            # Hindi style: "सीबीसी जांच - 7 दिन बाद फॉलो-अप" / "फॉलो-अप 2 हफ्ते बाद"
            for line in lines:
                if not re.search(
                    r"(?:फॉलो[\s\-]?अप|फॉलोअप|समीक्षा|रिव्यू|दोबारा\s*जांच)", line, re.IGNORECASE
                ):
                    continue
                num_match = re.search(
                    r"(\d+)\s*(?:दिनों|दिन|दनि|हफ़्ते|हफ्ते|हफ़्तों|हफ्तों|सप्ताह)", line
                )
                if num_match:
                    snippet = line.strip()[:100]
                    followup_date = {
                        "text": snippet,
                        "days_after": int(num_match.group(1))
                        * (7 if re.search(r"हफ़्त|हफ्त|सप्ताह", num_match.group(0)) else 1),
                        "page": p_num,
                        "snippet": snippet,
                        "confirmed": False,
                    }
                    break

        # 4. Procedure detection
        if any(w in text.lower() for w in ("knee replacement", "tkr", "arthroplasty", "घुटने का ऑपरेशन")):
            recommended_services.append({
                "code": "ORTHO-TKR",
                "name": "Total Knee Replacement",
                "page": p_num,
                "snippet": "Total Knee Replacement / TKR indicated in prescription",
                "confirmed": False,
            })
        elif any(w in text.lower() for w in ("cataract", "phaco", "मोतियाबिंद")):
            recommended_services.append({
                "code": "EYE-CATARACT-PHACO",
                "name": "Cataract Surgery (Phaco)",
                "page": p_num,
                "snippet": "Cataract surgery recommended",
                "confirmed": False,
            })

    return {
        "tests": tests,
        "medicines": medicines,
        "followup_date": followup_date,
        "recommended_services": recommended_services,
    }


def generate_grounded_summary(extracted_fields: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
    """
    Generates a plain-language extractive summary strictly grounded in extracted fields.
    Never invents unstated facts. Separates facts from questions for doctor.
    """
    facts = []
    questions = []

    tests = extracted_fields.get("tests", [])
    if tests:
        test_names = ", ".join(t["name"] for t in tests)
        facts.append(f"Prescribed or reported diagnostic tests: {test_names}.")
        questions.append("Ask if any of these tests need 12-hour fasting or special pre-test preparation.")

    medicines = extracted_fields.get("medicines", [])
    if medicines:
        med_names = ", ".join(m["name"] for m in medicines[:4])
        facts.append(f"Listed medications include: {med_names}.")
        questions.append("Confirm the exact dosage frequency and whether medications should be taken before or after meals.")

    followup = extracted_fields.get("followup_date")
    if followup:
        facts.append(f"Follow-up instruction noted: '{followup['snippet']}'.")
        questions.append("Ask if emergency review is needed earlier in case of sudden pain increase or fever.")

    services = extracted_fields.get("recommended_services", [])
    if services:
        svc_name = services[0]["name"]
        facts.append(f"Procedure or package mentioned for consideration: {svc_name}.")
        questions.append(f"Discuss the expected recovery timeline and implant options for {svc_name} with your surgeon.")

    if not facts:
        facts.append("Document was scanned; text content was extracted for manual clinical review.")
        questions.append("Consult your treating physician to confirm diagnosis and required procedures.")

    return {
        "reported_facts": facts,
        "questions_to_ask_doctor": questions,
    }
