from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, Float, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Specialty(Base):
    __tablename__ = "specialties"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, index=True, nullable=False)
    name_en = Column(String(128), nullable=False)
    name_hi = Column(String(128), nullable=False)
    description_en = Column(Text, nullable=True)
    description_hi = Column(Text, nullable=True)
    keywords = Column(JSON, default=list, nullable=False)  # bilingual search tokens

    services = relationship("Service", back_populates="specialty")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, index=True, nullable=False)
    specialty_id = Column(Integer, ForeignKey("specialties.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(32), nullable=False)  # 'consultation', 'test', 'procedure', 'treatment', 'package'
    name_en = Column(String(255), nullable=False)
    name_hi = Column(String(255), nullable=False)
    description_en = Column(Text, nullable=True)
    description_hi = Column(Text, nullable=True)

    specialty = relationship("Specialty", back_populates="services")
    price_records = relationship("PriceRecord", back_populates="service")
    estimates = relationship("Estimate", back_populates="service")


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    facility_type = Column(String(32), nullable=False)  # 'hospital', 'clinic', 'diagnostic_center'
    address = Column(Text, nullable=False)
    locality = Column(String(128), nullable=True, index=True)
    city = Column(String(128), default="Bhopal", nullable=False, index=True)
    pincode = Column(String(16), nullable=True, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    phone = Column(String(64), nullable=True)
    emergency_capable = Column(Boolean, default=False, nullable=False, index=True)
    capabilities = Column(JSON, default=list, nullable=False)  # ['icu', 'trauma', 'mri', 'ot', '24x7_pharmacy']
    affiliations = Column(JSON, default=list, nullable=False)  # ['cghs', 'pmjay', 'private_insurance']
    source_id = Column(Integer, ForeignKey("source_register.id", ondelete="SET NULL"), nullable=True)
    verified = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    source = relationship("SourceRegister", back_populates="facilities")
    doctors = relationship("Doctor", back_populates="facility", cascade="all, delete-orphan")
    price_records = relationship("PriceRecord", back_populates="facility", cascade="all, delete-orphan")
    estimates = relationship("Estimate", back_populates="facility")


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    facility_id = Column(Integer, ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(128), nullable=False)
    qualifications = Column(String(255), nullable=True)
    specialties = Column(JSON, default=list, nullable=False)
    registration_number = Column(String(64), nullable=True)
    experience_years = Column(Integer, nullable=True)
    consultation_fee_paise = Column(Integer, nullable=True)
    verified = Column(Boolean, default=True, nullable=False)
    source_id = Column(Integer, ForeignKey("source_register.id", ondelete="SET NULL"), nullable=True)

    facility = relationship("Facility", back_populates="doctors")
