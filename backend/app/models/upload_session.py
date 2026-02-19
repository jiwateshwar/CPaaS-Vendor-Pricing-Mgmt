import uuid
from sqlalchemy import Column, String, JSON, DateTime, Text, Integer, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta

from ..database import Base


class UploadSession(Base):
    __tablename__ = "upload_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    raw_rows = Column(JSON, nullable=False)           # Parsed Excel rows
    country_issues = Column(JSON, nullable=True)       # Rows with unresolved countries
    missing_countries = Column(JSON, nullable=True)    # Previously quoted countries not in new upload
    resolved_rows = Column(JSON, nullable=True)        # After all resolutions
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    status = Column(
        String(30),
        default="pending",
        nullable=False,
        index=True
    )
    # Status flow: pending -> resolving_countries -> resolving_missing -> confirmed -> completed / failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(
        DateTime,
        default=lambda: datetime.utcnow() + timedelta(hours=2),
        nullable=False,
    )

    vendor = relationship("Vendor", foreign_keys=[vendor_id])

    def __repr__(self):
        return f"<UploadSession(id={self.id}, status={self.status})>"
