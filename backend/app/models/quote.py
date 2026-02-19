from sqlalchemy import (
    Column, Integer, String, Boolean, Date, DateTime, Text,
    ForeignKey, Numeric, UniqueConstraint
)
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database import Base


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True)
    country_id = Column(Integer, ForeignKey("countries.id", ondelete="CASCADE"), nullable=False, index=True)
    use_case_id = Column(Integer, ForeignKey("use_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    quote_date = Column(Date, nullable=False, index=True)
    setup_fee = Column(Numeric(20, 6), default=0, nullable=False)
    monthly_fee = Column(Numeric(20, 6), default=0, nullable=False)
    mt_fee = Column(Numeric(20, 6), default=0, nullable=False)
    mo_fee = Column(Numeric(20, 6), default=0, nullable=False)
    remarks = Column(Text, nullable=True)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    vendor = relationship("Vendor", back_populates="quotes")
    country = relationship("Country", back_populates="quotes")
    use_case = relationship("UseCase", back_populates="quotes")

    def __repr__(self):
        return f"<Quote(id={self.id}, vendor_id={self.vendor_id}, country_id={self.country_id})>"

    @property
    def total_annual_cost(self):
        return (
            float(self.setup_fee)
            + float(self.monthly_fee) * 12
            + 1_000_000 * float(self.mt_fee)
            + 1_000_000 * float(self.mo_fee)
        )
