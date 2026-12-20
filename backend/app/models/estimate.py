from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Estimate(Base):
    __tablename__ = "estimates"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(64), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    room_category = Column(String(32), default="general", nullable=False)
    status = Column(String(32), default="draft", nullable=False)  # 'draft', 'accepted', 'archived'
    estimate_version = Column(Integer, default=1, nullable=False)

    gross_paise = Column(Integer, nullable=False)
    scheme_benefit_paise = Column(Integer, default=0, nullable=False)
    net_out_of_pocket_paise = Column(Integer, nullable=False)

    breakdown = Column(JSON, default=dict, nullable=False)
    # breakdown structure:
    # {
    #   "consultations_paise": 100000,
    #   "diagnostics_paise": 2400000,
    #   "procedure_paise": 0,
    #   "room_paise": 0,
    #   "medicines_paise": 200000,
    #   "followup_paise": 100000,
    #   "package_included": true
    # }

    ml_predicted_paise = Column(Integer, nullable=True)
    ml_baseline_paise = Column(Integer, nullable=True)
    ml_used = Column(Boolean, default=False, nullable=False)
    evidence_quality = Column(String(32), default="indicative", nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="estimates")
    service = relationship("Service", back_populates="estimates")
    facility = relationship("Facility", back_populates="estimates")


class Plan(Base):
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), default="active", nullable=False)  # 'active', 'completed', 'archived'
    accepted_estimate_id = Column(Integer, ForeignKey("estimates.id", ondelete="SET NULL"), nullable=True)

    budget_paise = Column(Integer, nullable=False)
    actual_expenses_paise = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="plans")
    facility = relationship("Facility")
    service = relationship("Service")
    tasks = relationship("PlanTask", back_populates="plan", cascade="all, delete-orphan")
    bill_audits = relationship("BillAudit", back_populates="plan", cascade="all, delete-orphan")


class PlanTask(Base):
    __tablename__ = "plan_tasks"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="CASCADE"), nullable=False, index=True)
    title_en = Column(String(255), nullable=False)
    title_hi = Column(String(255), nullable=False)
    task_type = Column(String(32), nullable=False)  # 'consultation', 'test', 'admission', 'followup', 'medicine', 'reminder'
    scheduled_date = Column(String(32), nullable=True)  # YYYY-MM-DD
    reminder_time = Column(String(32), nullable=True)  # ISO timestamp
    reminder_sent = Column(Boolean, default=False, nullable=False)
    status = Column(String(32), default="pending", nullable=False)  # 'pending', 'completed', 'cancelled'
    notes = Column(Text, nullable=True)
    estimated_paise = Column(Integer, default=0, nullable=False)
    actual_paise = Column(Integer, default=0, nullable=False)

    plan = relationship("Plan", back_populates="tasks")
