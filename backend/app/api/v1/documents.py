import os
import uuid
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.api.deps import get_optional_current_user
from app.models.user import User
from app.models.document import Document
from app.services.document_service import (
    extract_text_from_pdf,
    extract_text_from_image,
    parse_clinical_entities_with_provenance,
    generate_grounded_summary,
    OcrUnavailableError,
)

router = APIRouter(prefix="/documents", tags=["documents"])


class ConfirmDocumentRequest(BaseModel):
    confirmed_fields: Dict[str, Any]
    confirmed_service_code: Optional[str] = None


@router.post("/upload")
async def upload_medical_document(
    file: UploadFile = File(...),
    case_id: Optional[str] = Form(None),
    file_type: str = Form("prescription"),  # 'prescription', 'lab_report', 'bill'
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    # Validate extension
    filename = file.filename or "uploaded_file"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in (".pdf", ".png", ".jpg", ".jpeg"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported format. Only PDF, PNG, and JPG files are accepted.",
        )

    # Validate file size
    content = await file.read()
    if len(content) > settings.UPLOAD_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds maximum allowed limit (10 MB).",
        )

    # Ensure uploads directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}{ext}"
    saved_path = os.path.join(settings.UPLOAD_DIR, unique_name)

    with open(saved_path, "wb") as f:
        f.write(content)

    # Text extraction & OCR — real engines only, never fabricated text
    pages = []
    if ext == ".pdf":
        pages = extract_text_from_pdf(saved_path)
    else:
        try:
            pages = extract_text_from_image(saved_path)
        except OcrUnavailableError as exc:
            if os.path.exists(saved_path):
                os.remove(saved_path)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

    all_text = "\n\n".join(p["text"] for p in pages if p.get("text"))

    # Entity parsing with provenance
    extracted_fields = parse_clinical_entities_with_provenance(pages)

    # Grounded AI summary
    summary = generate_grounded_summary(extracted_fields, all_text)

    # Persist document record
    doc = Document(
        user_id=current_user.id if current_user else None,
        case_id=case_id or f"CASE-{uuid.uuid4().hex[:8].upper()}",
        file_name=filename,
        file_type=file_type,
        file_path=saved_path,
        extracted_text=all_text,
        extracted_fields=extracted_fields,
        summary=summary,
        status="extracted",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return {
        "id": doc.id,
        "case_id": doc.case_id,
        "file_name": doc.file_name,
        "file_type": doc.file_type,
        "status": doc.status,
        "extracted_fields": doc.extracted_fields,
        "summary": doc.summary,
        "created_at": doc.created_at,
    }


@router.post("/{document_id}/confirm")
def confirm_extracted_fields(
    document_id: int,
    req: ConfirmDocumentRequest,
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.extracted_fields = req.confirmed_fields
    doc.status = "confirmed"
    db.commit()
    db.refresh(doc)

    return {
        "id": doc.id,
        "case_id": doc.case_id,
        "status": doc.status,
        "confirmed_fields": doc.extracted_fields,
        "confirmed_service_code": req.confirmed_service_code or "ORTHO-TKR",
        "message": "Clinical entities confirmed by user. Ready for provider discovery.",
    }


@router.get("/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": doc.id,
        "case_id": doc.case_id,
        "file_name": doc.file_name,
        "file_type": doc.file_type,
        "status": doc.status,
        "extracted_fields": doc.extracted_fields,
        "summary": doc.summary,
        "created_at": doc.created_at,
    }
