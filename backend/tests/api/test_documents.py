import io


def test_document_upload_and_extraction(client):
    # Simulated medical prescription file
    file_content = b"%PDF-1.4 simulated prescription with Total Knee Replacement and Tab Dolo 650mg, CBC test."
    files = {"file": ("prescription.pdf", io.BytesIO(file_content), "application/pdf")}
    data = {"case_id": "CASE-DOC-1", "file_type": "prescription"}

    res = client.post("/api/v1/documents/upload", files=files, data=data)
    assert res.status_code == 200
    doc = res.json()
    assert doc["case_id"] == "CASE-DOC-1"
    assert "summary" in doc
    assert "reported_facts" in doc["summary"]
    assert "questions_to_ask_doctor" in doc["summary"]
    assert "extracted_fields" in doc
    doc_id = doc["id"]

    # Confirm extracted readings
    confirm_res = client.post(
        f"/api/v1/documents/{doc_id}/confirm",
        json={
            "confirmed_fields": doc["extracted_fields"],
            "confirmed_service_code": "ORTHO-TKR",
        },
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "confirmed"
    assert confirm_res.json()["confirmed_service_code"] == "ORTHO-TKR"


def test_document_upload_unsupported_format_fails(client):
    files = {"file": ("malicious.exe", io.BytesIO(b"executable code"), "application/x-dosexec")}
    res = client.post("/api/v1/documents/upload", files=files)
    assert res.status_code == 400
    assert "unsupported" in res.json()["detail"].lower()
