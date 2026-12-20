from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class SourceRegister(Base):
    __tablename__ = "source_register"

    id = Column(Integer, primary_key=True, index=True)
    source_key = Column(String(64), unique=True, index=True, nullable=False)
    source_name = Column(String(255), nullable=False)
    source_url = Column(String(512), nullable=False)
    license = Column(String(128), nullable=False)  # 'ODbL', 'NDSAP', 'Official Publication', 'Provider Public Tariff'
    geographic_scope = Column(String(128), default="Bhopal, MP", nullable=False)
    retrieval_time = Column(DateTime(timezone=True), nullable=True)
    effective_from = Column(String(32), nullable=True)
    effective_to = Column(String(32), nullable=True)
    refresh_schedule = Column(String(64), default="Weekly", nullable=False)
    limitations = Column(Text, nullable=False)
    record_count = Column(Integer, default=0, nullable=False)
    last_sync_status = Column(String(32), default="never", nullable=False)  # 'success', 'failed', 'never', 'syncing'
    last_error = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    facilities = relationship("Facility", back_populates="source")
    price_records = relationship("PriceRecord", back_populates="source")
    schemes = relationship("Scheme", back_populates="source")
