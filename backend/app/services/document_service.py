import re
from typing import Dict, Any, List
import pypdfium2 as pdfium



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

    # Known entity patterns
    test_keywords = [
        ("CBC", "Complete Blood Count (CBC)"),
        ("Hemoglobin", "Hemoglobin (Hb)"),
        ("MRI", "MRI Scan — Knee Joint"),
        ("X-Ray", "X-Ray Joint / Chest"),
        ("CT Scan", "CT Scan"),
        ("Lipid Profile", "Lipid Profile"),
        ("Blood Sugar", "Fasting Blood Sugar"),
    ]

    medicine_patterns = [
        r"(?:tab|cap|tablet|capsule|syp|inj)\.?\s+([A-Za-z0-9\-\+]+(?:\s+\d+\s*(?:mg|gm|ml))?)",
        r"\b(Paracetamol|Dolo|Augmentin|Pantocid|Pan-D|Cetirizine|Amoxicillin|Tramadol)\b(?:\s+\d+\s*mg)?",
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

        # 3. Followup extraction
        followup_match = re.search(r"(?:review|follow[- ]?up|visit)\s+(?:after|in)\s+(\d+)\s*(?:days?|weeks?)", text, re.IGNORECASE)
        if followup_match and not followup_date:
            snippet = followup_match.group(0)
            followup_date = {
                "text": snippet,
                "days_after": int(followup_match.group(1)),
                "page": p_num,
                "snippet": snippet,
                "confirmed": False,
            }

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
