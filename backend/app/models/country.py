from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from ..database import Base


class Country(Base):
    __tablename__ = "countries"

    id = Column(Integer, primary_key=True, index=True)
    normalized_name = Column(String(255), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    aliases = relationship("CountryAlias", back_populates="country", cascade="all, delete-orphan")
    quotes = relationship("Quote", back_populates="country", lazy="dynamic")

    def __repr__(self):
        return f"<Country(id={self.id}, normalized_name={self.normalized_name})>"


class CountryAlias(Base):
    __tablename__ = "country_aliases"

    id = Column(Integer, primary_key=True, index=True)
    alias_name = Column(String(255), unique=True, nullable=False, index=True)
    country_id = Column(Integer, ForeignKey("countries.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    country = relationship("Country", back_populates="aliases")

    def __repr__(self):
        return f"<CountryAlias(id={self.id}, alias={self.alias_name}, country_id={self.country_id})>"
