from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal


class QuoteBase(BaseModel):
    quote_date: date
    setup_fee: Decimal = Field(default=Decimal("0"), ge=0)
    monthly_fee: Decimal = Field(default=Decimal("0"), ge=0)
    mt_fee: Decimal = Field(default=Decimal("0"), ge=0)
    mo_fee: Decimal = Field(default=Decimal("0"), ge=0)
    remarks: Optional[str] = None
    active: bool = True


class QuoteCreate(QuoteBase):
    vendor_id: int
    country_id: int
    use_case_id: int


class QuoteResponse(QuoteBase):
    id: int
    vendor_id: int
    country_id: int
    use_case_id: int
    created_at: datetime
    vendor_name: Optional[str] = None
    country_name: Optional[str] = None
    use_case_name: Optional[str] = None
    total_annual_cost: Optional[float] = None

    model_config = {"from_attributes": True}


# ─── Upload Session Schemas ───────────────────────────────────────────────────

class ParsedRow(BaseModel):
    row_index: int
    raw_date: Optional[str] = None
    vendor_name: Optional[str] = None
    country_name: Optional[str] = None
    use_case: Optional[str] = None
    setup_fee: float = 0.0
    monthly_fee: float = 0.0
    mt_fee: float = 0.0
    mo_fee: float = 0.0
    remarks: Optional[str] = None
    # Resolution flags
    vendor_id: Optional[int] = None
    country_id: Optional[int] = None
    country_resolved: bool = False
    vendor_resolved: bool = False


class CountryResolution(BaseModel):
    raw_name: str
    country_id: int


class MissingCountryDecision(BaseModel):
    vendor_id: int
    country_id: int
    use_case_id: int
    carry_forward: bool  # True = use previous pricing, False = mark inactive


class ResolveCountriesRequest(BaseModel):
    session_id: str
    resolutions: List[CountryResolution]
    vendor_id: Optional[int] = None  # If vendor was not detected from Excel


class ConfirmUploadRequest(BaseModel):
    session_id: str
    missing_country_decisions: List[MissingCountryDecision] = []


class UploadIssue(BaseModel):
    raw_name: str
    suggestions: List[Dict[str, Any]]


class QuoteUploadSessionResponse(BaseModel):
    session_id: str
    status: str
    total_rows: int
    resolved_rows: int
    country_issues: List[UploadIssue] = []
    missing_countries: List[Dict[str, Any]] = []
    vendor_detected: Optional[Dict[str, Any]] = None
    vendor_options: List[Dict[str, Any]] = []
    message: str


class AnalysisRequest(BaseModel):
    country_ids: List[int] = Field(..., min_length=1)
    use_case_ids: List[int] = Field(..., min_length=1)
    vendor_ids: List[int] = Field(..., min_length=1)
