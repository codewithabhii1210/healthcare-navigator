from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class PriceRecord(Base):
    __tablename__ = "price_records"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    price_type = Column(String(32), default="cash_indicative", nullable=False)  # 'package', 'itemised', 'cash_indicative', 'scheme_reimbursement'
    room_category = Column(String(32), default="general", nullable=False)  # 'general', 'semi_private', 'private', 'icu', 'any'
    lower_paise = Column(Integer, nullable=False)
    typical_paise = Column(Integer, nullable=False)
    upper_paise = Column(Integer, nullable=False)
    inclusions = Column(JSON, default=list, nullable=False)
    exclusions = Column(JSON, default=list, nullable=False)
    possible_extras = Column(JSON, default=list, nullable=False)
    evidence_quality = Column(String(32), default="indicative", nullable=False)  # 'verified', 'high', 'moderate', 'indicative', 'sparse'
    sample_count = Column(Integer, default=1, nullable=False)
    source_id = Column(Integer, ForeignKey("source_register.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    facility = relationship("Facility", back_populates="price_records")
    service = relationship("Service", back_populates="price_records")
    source = relationship("SourceRegister", back_populates="price_records")


class Scheme(Base):
    __tablename__ = "schemes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, index=True, nullable=False)
    name_en = Column(String(255), nullable=False)
    name_hi = Column(String(255), nullable=False)
    scheme_type = Column(String(32), default="government", nullable=False)  # 'government', 'private_insurance'
    official_portal_url = Column(String(512), nullable=False)
    effective_from = Column(String(32), nullable=True)
    effective_to = Column(String(32), nullable=True)
    rules = Column(JSON, default=dict, nullable=False)
    # rules structure:
    # {
    #   "max_annual_cap_paise": 50000000, # ₹5,00,000
    #   "copay_percent": 0,
    #   "deductible_paise": 0,
    #   "covered_categories": ["procedure", "treatment", "package"],
    #   "excluded_items": ["comfort_items", "special_implants"],
    #   "network_tier_required": true
    # }
    source_id = Column(Integer, ForeignKey("source_register.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    source = relationship("SourceRegister", back_populates="schemes")
