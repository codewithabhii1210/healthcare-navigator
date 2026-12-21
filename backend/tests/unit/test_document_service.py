import io

import pytest
from PIL import Image, ImageDraw, ImageFont

from app.services.document_service import (
    OcrUnavailableError,
    extract_text_from_image,
    find_tesseract,
    parse_clinical_entities_with_provenance,
)


ENGLISH_PAGES = [
    {
        "page": 1,
        "text": (
            "Rx Prescription\nTotal Knee Replacement (TKR) advised\n"
            "Tab Dolo 650mg - BD x 5 days\nCBC test - follow up after 7 days"
        ),
    }
]

HINDI_PAGES = [
    {
        "page": 1,
        "text": (
            "नुस्खा (पर्चा)\nघुटने का ऑपरेशन (TKR) सलाह दी गई\n"
            "टैब डोलो 650mg - दिन में दो बार\nसीबीसी जांच - 7 दिन बाद फॉलो-अप"
        ),
    }
]


def test_english_prescription_entity_parsing():
    fields = parse_clinical_entities_with_provenance(ENGLISH_PAGES)
    assert any(t["name"] == "Complete Blood Count (CBC)" for t in fields["tests"])
    assert any("Dolo" in m["name"] for m in fields["medicines"])
    assert fields["followup_date"] is not None
    assert fields["followup_date"]["days_after"] == 7
    assert any(s["code"] == "ORTHO-TKR" for s in fields["recommended_services"])


def test_hindi_prescription_entity_parsing():
    """Hindi prescriptions must parse with the same rigor as English ones."""
    fields = parse_clinical_entities_with_provenance(HINDI_PAGES)
    assert any(t["name"] == "Complete Blood Count (CBC)" for t in fields["tests"])
    assert any("डोलो" in m["name"] for m in fields["medicines"])
    assert fields["followup_date"] is not None
    assert fields["followup_date"]["days_after"] == 7
    assert any(s["code"] == "ORTHO-TKR" for s in fields["recommended_services"])


def test_extracted_fields_keep_page_provenance():
    fields = parse_clinical_entities_with_provenance(HINDI_PAGES)
    for test in fields["tests"]:
        assert test["page"] == 1
        assert test["snippet"]
        assert test["confirmed"] is False


def test_image_ocr_never_fabricates_text(monkeypatch, tmp_path):
    """Without a Tesseract binary the API must fail honestly, never invent text."""
    monkeypatch.setattr(
        "app.services.document_service.find_tesseract", lambda: None
    )
    img_path = tmp_path / "rx.png"
    Image.new("RGB", (100, 50), "white").save(img_path)
    with pytest.raises(OcrUnavailableError) as exc:
        extract_text_from_image(str(img_path))
    assert "never faked" in str(exc.value)


@pytest.mark.skipif(find_tesseract() is None, reason="Tesseract not installed on host")
def test_real_ocr_reads_english_prescription(tmp_path):
    """When Tesseract is installed, image OCR must return the REAL printed text."""
    img = Image.new("RGB", (760, 220), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 30)
    except OSError:
        font = ImageFont.load_default()
    lines = [
        "Rx Prescription",
        "Total Knee Replacement (TKR) advised",
        "Tab Dolo 650mg - BD x 5 days",
        "CBC test - follow up after 7 days",
    ]
    y = 15
    for line in lines:
        draw.text((20, y), line, fill="black", font=font)
        y += 50
    img_path = tmp_path / "rx.png"
    img.save(img_path)

    pages = extract_text_from_image(str(img_path))
    text = pages[0]["text"]
    assert "Dolo" in text
    assert "CBC" in text

    fields = parse_clinical_entities_with_provenance(pages)
    assert any(t["name"] == "Complete Blood Count (CBC)" for t in fields["tests"])
    assert any("Dolo" in m["name"] for m in fields["medicines"])


def test_image_upload_returns_honest_503_without_ocr(client, monkeypatch, tmp_path):
    """The upload endpoint must surface OcrUnavailableError as a 503, not fake data."""
    monkeypatch.setattr(
        "app.api.v1.documents.extract_text_from_image",
        lambda *_a, **_k: (_ for _ in ()).throw(
            OcrUnavailableError("Image OCR (Tesseract, eng+hin) is not installed on this server.")
        ),
    )
    buf = io.BytesIO()
    Image.new("RGB", (60, 40), "white").save(buf, format="PNG")
    res = client.post(
        "/api/v1/documents/upload",
        files={"file": ("rx.png", buf.getvalue(), "image/png")},
        data={"file_type": "prescription"},
    )
    assert res.status_code == 503
    assert "not installed" in res.json()["detail"]
