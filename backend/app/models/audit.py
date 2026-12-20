from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, JSON, DateTime, ForeignKey
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(64), nullable=False)  # 'create', 'update', 'delete', 'publish', 'verify', 'revoke'
    entity_type = Column(String(64), nullable=False)  # 'facility', 'price', 'scheme', 'consent', 'bill'
    entity_id = Column(String(64), nullable=True)
    changes = Column(JSON, default=dict, nullable=False)
    ip_address = Column(String(64), nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False)
