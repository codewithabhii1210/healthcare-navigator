from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    case_id = Column(String(64), nullable=True, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(32), nullable=False)  # 'prescription', 'lab_report', 'bill', 'other'
    file_path = Column(String(512), nullable=False)
    extracted_text = Column(Text, nullable=True)
    extracted_fields = Column(JSON, default=dict, nullable=False)
    # structure:
    # {
    #   "tests": [{"name": "Complete Blood Count", "page": 1, "snippet": "CBC ...", "confirmed": false}],
    #   "medicines": [{"name": "Paracetamol 650mg", "page": 1, "snippet": "Tab Dolo ...", "confirmed": false}],
    #   "followup_date": {"date": "2026-12-30", "snippet": "Review after 10 days", "confirmed": false}
    # }
    summary = Column(JSON, default=dict, nullable=False)
    # structure:
    # {
    #   "reported_facts": ["Patient has osteoarthritis right knee"],
    #   "questions_to_ask": ["Ask doctor about robotic vs manual knee replacement"]
    # }
    status = Column(String(32), default="uploaded", nullable=False)  # 'uploaded', 'extracted', 'confirmed', 'failed'
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="documents")


class BillAudit(Base):
    __tablename__ = "bill_audits"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    raw_bill_number = Column(String(128), nullable=True)
    bill_date = Column(String(32), nullable=True)
    total_claimed_paise = Column(Integer, nullable=False)
    total_approved_paise = Column(Integer, default=0, nullable=False)
    status = Column(String(32), default="review", nullable=False)  # 'review', 'reconciled', 'disputed'
    flags = Column(JSON, default=list, nullable=False)
    audit_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    plan = relationship("Plan", back_populates="bill_audits")
    items = relationship("BillItem", back_populates="bill_audit", cascade="all, delete-orphan")


class BillItem(Base):
    __tablename__ = "bill_items"

    id = Column(Integer, primary_key=True, index=True)
    bill_audit_id = Column(Integer, ForeignKey("bill_audits.id", ondelete="CASCADE"), nullable=False, index=True)
    item_name = Column(String(255), nullable=False)
    item_date = Column(String(32), nullable=True)  # allows legitimate repeat on different dates
    quantity = Column(Float, default=1.0, nullable=False)
    rate_paise = Column(Integer, nullable=False)
    total_paise = Column(Integer, nullable=False)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="SET NULL"), nullable=True)

    flag_type = Column(String(64), nullable=True)  # 'duplicate', 'arithmetic_error', 'unusual_rate', 'unexpected_item'
    flag_explanation = Column(Text, nullable=True)
    question_for_desk = Column(Text, nullable=True)
    is_approved = Column(Boolean, default=False, nullable=False)
    is_dismissed = Column(Boolean, default=False, nullable=False)

    bill_audit = relationship("BillAudit", back_populates="items")
